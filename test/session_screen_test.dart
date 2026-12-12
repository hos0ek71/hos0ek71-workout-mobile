import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:workout_mobile/core/workout_repository.dart';
import 'package:workout_mobile/features/workout/workout_screen.dart';

class Sessions implements WorkoutRepository {
  final events = <Json>[];
  @override
  Future<Json> get(String path, [Map<String, String>? query]) =>
      throw UnimplementedError();
  @override
  Future<Json> post(String path, Json body) async {
    final Json args = body['arguments'];
    final action = args['action'];
    if (action != null) events.add(args);
    final session = {
      'id': 's',
      'day': '2026-12-12',
      'mode': 'live',
      'routine': 'PUSH B',
      'items': [],
      'revision': 0,
      'draft_revision': 0,
      'version': 0,
      'state': 'open',
    };
    return {
      'structuredContent': switch (body['name']) {
        'open_workout' => {
          'session_enabled': true,
          'date': '2026-12-12',
          'routines': [
            {'id': 'PUSH B', 'label': '어깨'},
          ],
        },
        'get_routine' => {
          'exercises': [
            {'name': 'OHP', 'count': 3, 'low': 6, 'high': 12, 'rest': 150},
            {'name': '벤치프레스', 'count': 3, 'low': 8, 'high': 12, 'rest': 150},
          ],
        },
        _ => switch (action) {
          'list' => {'sessions': [], 'version': 0},
          'targets' => {'targets': []},
          'history' => {'records': [], 'days': 0},
          'edit' => {
            ...session,
            'items': [
              <String, dynamic>{...(args['items'] as List).last, 'id': 'a'},
            ],
            'draft_revision': 1,
          },
          _ => session,
        },
      },
    };
  }
}

void main() {
  testWidgets('실시간 시작과 완료에 사용자 시각을 보내지 않는다', (tester) async {
    final api = Sessions();
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(body: WorkoutScreen(repository: api)),
      ),
    );
    Future<void> tap(String label) async {
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text(label).first);
      await tester.tap(find.text(label).first);
      await tester.pumpAndSettle();
    }

    await tap('어깨');
    await tap('운동 시작');
    final start = api.events.firstWhere((e) => e['action'] == 'start');
    expect(start.containsKey('day'), isFalse);
    expect(start['start_key'], isNotEmpty);
    await tester.enterText(find.byType(TextField).at(0), '40');
    await tester.enterText(find.byType(TextField).at(1), '10');
    await tap('종목 완료');
    final end = api.events.firstWhere((e) => e['action'] == 'complete');
    expect(end['record'], 'a');
    expect(end.containsKey('performed_at'), isFalse);
    expect(end['key'], isNotEmpty);
  });

  testWidgets('DB36-04 종목 전환 전에 서버 초안 저장', (tester) async {
    final api = Sessions();
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(body: WorkoutScreen(repository: api)),
      ),
    );
    await tester.pumpAndSettle();
    for (final label in ['어깨', '운동 시작']) {
      await tester.tap(find.text(label));
      await tester.pumpAndSettle();
    }
    await tester.enterText(find.byType(TextField).first, '40');
    await tester.enterText(find.byType(TextField).at(1), '10');
    await tester.tap(find.byType(DropdownButton<int>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('벤치프레스').last);
    await tester.pumpAndSettle();
    final edits = api.events.where((x) => x['action'] == 'edit');
    expect(edits, hasLength(1));
    expect(edits.single['items'][0]['sets'][0]['reps'], '10');
    expect(api.events.any((x) => x['action'] == 'commit'), isFalse);
  });
}
