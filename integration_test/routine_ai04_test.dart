import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:workout_mobile/core/workout_repository.dart';
import 'package:workout_mobile/features/review/review_screen.dart';
import 'package:workout_mobile/main.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('합성 루틴 점검에서 휴식만 선택하고 확정 전후 저장값을 확인한다', (tester) async {
    const base = String.fromEnvironment(
      'WORKOUT_DEV_URL',
      defaultValue: 'http://127.0.0.1:8766',
    );
    final client = http.Client();
    addTearDown(client.close);
    final repository = LocalWorkoutRepository(
      base: Uri.parse(base),
      client: client,
    );
    final capability = await repository.get('/dev/status');
    expect(capability['synthetic'], true);
    expect(capability['review_profiles'], isNotEmpty);
    final before = await repository.tool('list_routines');
    final expected = jsonDecode(jsonEncode(before['routines'])) as List;
    final routine = expected.singleWhere((r) => r['id'] == 'PUSH B');
    final bench = routine['exercises'].singleWhere((e) => e['name'] == '벤치프레스');
    expect(bench['rest_seconds'], 150);
    bench['rest_seconds'] = 180;

    await tester.pumpWidget(WorkoutApp(repository: repository));
    await tester.pumpAndSettle();
    await tester.tap(find.text('점검'));
    await tester.pumpAndSettle();

    final review = find.byType(ReviewScreen);
    final list = find
        .descendant(of: review, matching: find.byType(Scrollable))
        .first;
    Future<void> reveal(Finder target) async {
      final scroll = tester.state<ScrollableState>(list).position;
      scroll.jumpTo(scroll.minScrollExtent);
      await tester.pump();
      await tester.scrollUntilVisible(
        target,
        260,
        scrollable: list,
        maxScrolls: 80,
      );
      await tester.ensureVisible(target);
      await tester.pumpAndSettle();
    }

    final analyze = find.text('분석하기');
    await reveal(analyze);
    await tester.tap(analyze);
    await tester.pumpAndSettle();
    await reveal(find.textContaining('Gemma 모의 추천'));
    final rest = find.widgetWithText(
      CheckboxListTile,
      '벤치프레스 · 계획 휴식 150초 → 180초',
    );
    await reveal(rest);
    await tester.tap(rest);
    await tester.pumpAndSettle();
    final preview = find.text('선택한 변경 미리보기');
    await reveal(preview);
    await tester.tap(preview);
    await tester.pumpAndSettle();
    final apply = find.text('이 변경 적용');
    await reveal(apply);
    final pending = await repository.tool('list_routines');
    expect(pending['version'], before['version']);
    expect(pending['routines'], before['routines']);
    await tester.tap(apply);
    await tester.pumpAndSettle();
    final saved = await repository.tool('list_routines');
    expect(saved['version'], (before['version'] as int) + 1);
    expect(saved['routines'], expected, reason: '선택한 휴식 외의 종목 순서와 모든 값 보존');
  });
}
