import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:workout_mobile/core/workout_repository.dart';
import 'package:workout_mobile/features/workout/workout_screen.dart';
import 'package:workout_mobile/main.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('새 합성 서버에서 운동 선택, 미리보기, 확정 저장, 이력 조회', (tester) async {
    final android = defaultTargetPlatform == TargetPlatform.android;
    const configured = String.fromEnvironment('WORKOUT_DEV_URL');
    final endpoint = configured.isEmpty
        ? Uri.http(android ? '10.0.2.2:8765' : '127.0.0.1:8765')
        : Uri.parse(configured);
    final client = http.Client();
    addTearDown(client.close);
    final repository = LocalWorkoutRepository(base: endpoint, client: client);
    final status = await repository.get('/dev/status');
    expect(status['synthetic'], isTrue);
    expect(status['review'], isTrue);
    expect(status['chat'], 'synthetic');
    final choice = await repository.tool('open_workout');
    final plan = await repository.tool('get_routine', {'routine': 'PUSH A'});
    final today = choice['date'];
    final exercise = plan['exercises'].first['name'] as String;
    expect(
      plan['exercises'].first['history']['date'],
      isNot(today),
      reason: '이 테스트는 새 합성 서버에서 한 번 실행합니다.',
    );

    await tester.pumpWidget(WorkoutApp(repository: repository));
    await tester.pumpAndSettle();
    await tester.tap(find.text(plan['label'] as String));
    await tester.pumpAndSettle();
    await tester.tap(find.text('기존 날짜별 기록 열기'));
    await tester.pumpAndSettle();
    final checkbox = find.byWidgetPredicate(
      (w) => w is Checkbox && w.semanticLabel == '$exercise 완료',
    );
    await tester.ensureVisible(checkbox);
    await tester.tap(checkbox);
    await tester.pumpAndSettle();

    final editor = find.byType(WorkoutScreen);
    final list = find.descendant(of: editor, matching: find.byType(ListView));
    Future<void> waitForEditor() async {
      final blocker = find.ancestor(
        of: list,
        matching: find.byWidgetPredicate(
          (w) => w is AbsorbPointer && w.absorbing,
        ),
      );
      final deadline = DateTime.now().add(const Duration(seconds: 20));
      await tester.pump();
      while (blocker.evaluate().isNotEmpty &&
          DateTime.now().isBefore(deadline)) {
        await tester.pump(const Duration(milliseconds: 100));
      }
      expect(blocker, findsNothing, reason: '운동 요청이 완료되어야 합니다.');
    }

    Future<void> press(String label) async {
      await waitForEditor();
      final button = find.widgetWithText(FilledButton, label);
      if (button.evaluate().isEmpty) {
        await tester.scrollUntilVisible(
          button,
          350,
          scrollable: find
              .descendant(of: list, matching: find.byType(Scrollable))
              .first,
          maxScrolls: 120,
        );
      }
      await Scrollable.ensureVisible(tester.element(button), alignment: 0.5);
      await tester.pumpAndSettle();
      expect(button.hitTestable(), findsOneWidget, reason: label);
      await tester.tap(button.hitTestable());
      await waitForEditor();
    }

    await press('저장 검증 및 미리보기');
    final before = await repository.tool('get_routine', {'routine': 'PUSH A'});
    expect(before['exercises'].first['history']['date'], isNot(today));
    await press('확인 · 운동 기록 저장');
    final after = await repository.tool('get_routine', {'routine': 'PUSH A'});
    expect(after['exercises'].first['history']['date'], today);
    final expectedReps = (plan['exercises'].first['goal'] as List)
        .map((s) => int.parse(s['reps'] as String))
        .toList();
    expect(after['exercises'].first['history']['reps'], expectedReps);
    await tester.tap(find.text('진행'));
    await tester.pumpAndSettle();
    expect(find.text(exercise), findsWidgets);
  });
}
