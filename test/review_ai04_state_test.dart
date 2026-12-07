import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:workout_mobile/core/workout_repository.dart';
import 'package:workout_mobile/features/review/review_model.dart';
import 'package:workout_mobile/features/review/review_screen.dart';

class _Experiment implements WorkoutRepository {
  Json result = {};
  Json? profile;
  final calls = <String>[];
  @override
  Future<Json> get(String path, [Map<String, String>? query]) async => {
    'synthetic': true,
    'review': true,
    'review_profiles': [
      {
        'routine': 'PUSH B',
        'goal': 'strength',
        'priority': 'chest',
        'weekly_plan': ['PUSH B', 'PULL B'],
      },
    ],
  };
  @override
  Future<Json> post(String path, Json body) async {
    calls.add(path);
    if (path == '/api/tool') {
      return {
        'structuredContent': body['name'] == 'open_workout'
            ? {
                'routines': [
                  {'id': 'PUSH A'},
                  {'id': 'PUSH B'},
                ],
              }
            : {
                'routine': body['arguments']['routine'],
                'source_verified': true,
                'exercises': [
                  {'name': '벤치프레스'},
                ],
              },
      };
    }
    if (path.endsWith('/analyze')) profile = body['profile'] as Json;
    return {'schema_version': 1, ...result};
  }
}

void main() {
  testWidgets('버튼을 누르면 목표, 연구 출처와 기록 근거, 변경 전후를 표시한다', (tester) async {
    final repo = _Experiment();
    repo.result = {
      'analysis_id': 'a',
      'source': 'model',
      'selection_revision': 0,
      'base_version': 2,
      'recommendation': {
        'source': 'gemma_mock',
        'status': 'recommended',
        'error_code': null,
      },
      'goal': 'strength',
      'priority': 'chest',
      'axes': [
        {
          'title': '운동 목표',
          'summary': '최근 6회 비교',
          'evidence': [
            {'id': 'fact', 'text': '계획 휴식 150초'},
          ],
        },
      ],
      'science_evidence': [
        {
          'evidence_id': 'study',
          'title': '휴식과 근력 연구',
          'url': 'https://doi.org/10.1007/s40279-017-0788-x',
          'finding': '집단별 휴식 연구',
          'limitations': '개인 최적값은 미확인',
        },
      ],
      'candidates': [
        {
          'id': 'choice',
          'kind': 'rest_seconds',
          'exercise': '벤치프레스',
          'before': 150,
          'after': 180,
          'reason': '다음 운동에서 관찰',
          'uncertainty': '실제 휴식 미기록',
          'validation': {
            'status': 'caution',
            'warnings': ['이 변경 수치는 개인별 최적값으로 검증되지 않았습니다.'],
            'server_evidence_ids': ['fact'],
          },
          'evidence_ids': ['fact'],
          'science_ids': ['study'],
        },
      ],
    };
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(body: ReviewScreen(repository: repo)),
      ),
    );
    await tester.pumpAndSettle();
    final analyze = find.text('분석하기');
    await tester.ensureVisible(analyze);
    await tester.tap(analyze);
    await tester.pumpAndSettle();
    expect(find.text('운동 목표 · 근력 향상 / 우선 부위 · 가슴'), findsOneWidget);
    final checkbox = find.widgetWithText(
      CheckboxListTile,
      '벤치프레스 · 계획 휴식 150초 → 180초',
    );
    expect(checkbox, findsOneWidget);
    expect(find.textContaining('서버가 대조한 기록 · 계획 휴식 150초'), findsOneWidget);
    expect(
      find.descendant(
        of: checkbox,
        matching: find.textContaining('개인별 최적값으로 검증되지 않았습니다'),
      ),
      findsOneWidget,
    );
    final citation = find.descendant(
      of: checkbox,
      matching: find.textContaining('휴식과 근력 연구'),
    );
    expect(citation, findsOneWidget);
    expect(
      find.descendant(
        of: checkbox,
        matching: find.textContaining('계획 휴식 150초'),
      ),
      findsWidgets,
    );
    await tester.ensureVisible(find.text('운동과학 근거'));
    await tester.tap(find.text('운동과학 근거'));
    await tester.pumpAndSettle();
    expect(find.text('개인 최적값은 미확인'), findsOneWidget);
    expect(
      find.text('https://doi.org/10.1007/s40279-017-0788-x'),
      findsOneWidget,
    );
  });
  test('registered profile supplies the request and a failed reanalysis cannot preview an old choice', () async {
    final repo = _Experiment();
    final model = ReviewModel(repo);
    addTearDown(model.dispose);
    await model.load();
    expect(model.routine, 'PUSH B');
    expect(model.goal, 'strength');
    repo.result = {
      'analysis_id': 'a',
      'source': 'model',
      'selection_revision': 0,
      'recommendation': {
        'source': 'gemma_mock',
        'status': 'recommended',
        'error_code': null,
      },
      'base_version': 0,
      'axes': [
        {'title': '운동 볼륨', 'summary': '기록 6회'},
      ],
      'candidates': [
        {'id': 'choice', 'kind': 'rest_seconds'},
      ],
    };
    await model.analyze();
    expect(repo.profile, {
      'goal': 'strength',
      'priority': 'chest',
      'weekly_plan': ['PUSH B', 'PULL B'],
    });
    model.choose('choice', true);
    expect(model.selected, {'choice'});
    model.restart();
    repo.result = {
      ...repo.result,
      'analysis_id': 'b',
      'recommendation': {
        'source': 'gemma_mock',
        'status': 'model_error',
        'error_code': 'model_timeout',
      },
    };
    await model.analyze();
    expect(model.report?['axes'], repo.result['axes']);
    expect(model.report?['candidates'], isEmpty);
    model.choose('choice', true);
    await model.preview();
    expect(model.selected, isEmpty);
    expect(
      repo.calls.where((p) => p.endsWith('/preview') || p.endsWith('/confirm')),
      isEmpty,
    );
  });
}
