import 'package:flutter/foundation.dart';

import '../../core/workout_repository.dart';

List<Json> objects(dynamic value) =>
    value is List ? value.whereType<Json>().toList() : const [];
List<String> lines(dynamic value) =>
    value is List ? value.whereType<String>().toList() : const [];

const goalLabels = {
  'strength': '근력 향상',
  'hypertrophy': '근육 발달',
  'maintenance': '현재 수준 유지',
};
const priorityLabels = {
  'balanced': '전체 균형',
  'chest': '가슴',
  'shoulders': '어깨',
  'back': '등',
  'legs': '하체',
  'arms': '팔',
  'core': '코어',
};

class Recommendation {
  const Recommendation(this.label, this.status, this.message);
  final String label, status, message;

  factory Recommendation.read(Json report) {
    final source = report['source'], detail = report['recommendation'];
    if (!report.containsKey('recommendation') && source == 'local') {
      return const Recommendation('서버 분석', 'legacy', '');
    }
    if (detail is! Json) throw const FormatException('추천 출처 미확인');
    final label = switch ((source, detail['source'])) {
      ('model', 'gemma_mock') => 'Gemma 모의 추천',
      ('model', 'gemma_live') => 'Gemma 실제 추천',
      ('local', 'python') => 'Python 추천',
      ('local', 'none') => '서버 분석',
      _ => throw const FormatException('추천 출처 미확인'),
    };
    final status = detail['status'];
    if ((detail['source'] == 'none') != (status == 'analysis_only') ||
        (source != 'model' &&
            (status == 'model_error' || status == 'validation_error'))) {
      throw const FormatException('추천 상태 미확인');
    }
    final message = switch (status) {
      'recommended' => '',
      'analysis_only' => '추천을 끄고 여섯 항목만 분석했습니다.',
      'no_change' => '이번 점검에서 변경을 제안하지 않았습니다.',
      'insufficient_data' => '비교할 기록이 부족해 변경 판단을 보류했습니다.',
      'model_error' => switch (detail['error_code']) {
        'model_timeout' => '추천 생성 시간이 초과되었습니다.',
        'model_quota' => '모델 사용 한도에 도달했습니다.',
        'model_rate_limited' => '요청이 많아 추천을 받지 못했습니다.',
        'model_truncated' => '모델 응답이 중간에 끊겼습니다.',
        _ => '모델에서 추천을 받지 못했습니다.',
      },
      'validation_error' => switch (detail['error_code']) {
        'invalid_evidence' => '추천의 기록 또는 연구 근거를 확인할 수 없습니다.',
        'invalid_change' || 'invalid_dependency' => '제안한 변경이 적용 조건을 충족하지 않습니다.',
        _ => '추천 응답을 검증할 수 없습니다.',
      },
      _ => throw const FormatException('추천 상태 미확인'),
    };
    return Recommendation(label, status as String, message);
  }

  bool get canSelect => status == 'recommended' || status == 'legacy';
}

Future<Json> requestReview(
  WorkoutRepository repository,
  String path,
  Json arguments,
) async {
  final data = await repository.post(path, arguments);
  if (data['schema_version'] != 1) {
    throw const FormatException('지원하지 않는 서버 응답 버전');
  }
  return data;
}

class Proposal {
  Proposal.fromJson(Json json)
    : token = json['token'] as String,
      changes = lines(json['lines']),
      warnings = lines(json['warnings']) {
    if (!RegExp(r'^[0-9a-f]{32}$').hasMatch(token) || changes.isEmpty) {
      throw const FormatException('잘못된 미리보기 응답');
    }
  }
  final String token;
  final List<String> changes;
  final List<String> warnings;
}

enum ReviewAction { load, analyze, preview, apply, cancel }

class ReviewModel extends ChangeNotifier {
  ReviewModel(this.repository, {this.beforeApply, this.onApplied});
  final WorkoutRepository repository;
  final Future<bool> Function()? beforeApply;
  final VoidCallback? onApplied;

  bool reviewEnabled = false, chatEnabled = false, loaded = false;
  bool _disposed = false;
  ReviewAction? pending, retry;
  List<Json> routines = [];
  List<Json>? reviewProfiles;
  String? routine, goal;
  String priority = 'balanced', notice = '';
  final week = <String, int>{};
  final selected = <String>{};
  Json? report;
  Recommendation? recommendation;
  int revision = 0;
  Proposal? proposal;

  Future<void> _run(ReviewAction action, Future<void> Function() task) async {
    if (_disposed || pending != null || (retry != null && retry != action))
      return;
    pending = action;
    notice = '';
    notifyListeners();
    try {
      await task();
    } catch (error) {
      if (_disposed) return;
      final status = error is WorkoutApiException ? error.status : null;
      if ([404, 409, 410].contains(status)) {
        _clearReport();
        notice = '점검이 만료되었거나 루틴 또는 기록이 바뀌었습니다. 다시 분석해 주세요.';
      } else if (status == 400 || status == 422) {
        retry = null;
        notice = '입력한 조건이나 변경 조합을 확인해 주세요.';
      } else {
        if (action == ReviewAction.preview ||
            action == ReviewAction.apply ||
            action == ReviewAction.cancel)
          retry = action;
        notice = '결과를 확인하지 못했습니다. 같은 요청으로 다시 시도해 주세요.';
      }
    } finally {
      if (!_disposed) {
        pending = null;
        notifyListeners();
      }
    }
  }

  Future<void> load() => _run(ReviewAction.load, () async {
    final status = await repository.get('/dev/status');
    if (_disposed) return;
    reviewEnabled = status['synthetic'] == true && status['review'] == true;
    chatEnabled = status['synthetic'] == true && status['chat'] == 'synthetic';
    if (reviewEnabled) {
      final response = await repository.tool('open_workout');
      if (_disposed) return;
      routines = objects(response['routines'])
          .where((r) => r['id'] != 'REST')
          .toList();
      if (status.containsKey('review_profiles')) {
        reviewProfiles = objects(status['review_profiles'])
            .where(
              (p) =>
                  goalLabels.containsKey(p['goal']) &&
                  priorityLabels.containsKey(p['priority']) &&
                  p['weekly_plan'] is List &&
                  routines.any((r) => r['id'] == p['routine']),
            )
            .toList();
        routines = routines
            .where((r) => reviewProfiles!.any((p) => p['routine'] == r['id']))
            .toList();
      }
      routine = routines.isEmpty ? null : routines.first['id'] as String;
      if (reviewProfiles?.isNotEmpty == true)
        chooseProfile(reviewProfiles!.first);
    }
    loaded = true;
  });

  bool get canAnalyze =>
      loaded && reviewEnabled && goal != null && routine != null;
  int get totalDays => week.values.fold(0, (a, b) => a + b);

  void chooseProfile(Json profile) {
    routine = profile['routine'] as String;
    priority = profile['priority'] as String;
    goal = profile['goal'] as String;
    week.clear();
    for (final id in lines(profile['weekly_plan'])) {
      week[id] = (week[id] ?? 0) + 1;
    }
  }

  Future<void> analyze() async {
    if (!canAnalyze || report != null) return;
    if (totalDays > 7) {
      notice = '주간 루틴 계획을 7회 이내로 선택해 주세요.';
      notifyListeners();
      return;
    }
    await _run(ReviewAction.analyze, () async {
      final plan = await repository.tool('get_routine', {'routine': routine});
      if (_disposed) return;
      if (plan['routine'] != routine ||
          plan['source_verified'] != true ||
          objects(plan['exercises']).isEmpty) {
        notice = '종목과 확정 기록을 확인할 수 있는 루틴만 점검할 수 있습니다.';
        return;
      }
      final data = await requestReview(
        repository,
        '/api/routine-review/analyze',
        {
          'routine': routine,
          'profile': {
            'goal': goal,
            'priority': priority,
            'weekly_plan': [
              for (final day in week.entries)
                ...List.filled(day.value, day.key),
            ],
          },
        },
      );
      if (_disposed) return;
      if (data['analysis_id'] is! String ||
          data['selection_revision'] is! int ||
          data['axes'] is! List ||
          data['candidates'] is! List) {
        throw const FormatException('잘못된 점검 결과');
      }
      recommendation = Recommendation.read(data);
      report = recommendation!.canSelect
          ? data
          : {...data, 'candidates': <Json>[]};
      revision = data['selection_revision'] as int;
    });
  }

  void choose(String id, bool checked) {
    if (pending != null ||
        retry != null ||
        proposal != null ||
        recommendation?.canSelect != true ||
        !objects(report?['candidates']).any((c) => c['id'] == id))
      return;
    checked ? selected.add(id) : selected.remove(id);
    notifyListeners();
  }

  Future<void> preview() async {
    if (selected.isEmpty || report == null || proposal != null) return;
    await _run(ReviewAction.preview, () async {
      final data = await requestReview(
        repository,
        '/api/routine-review/preview',
        {
          'analysis_id': report!['analysis_id'],
          'selection_revision': revision,
          'selected_ids': selected.toList(),
        },
      );
      if (_disposed) return;
      if (data['state'] == 'unchanged') {
        _clearReport();
        notice = '선택한 내용은 이미 현재 루틴과 같습니다.';
      } else {
        if (data['state'] != 'awaiting_approval' ||
            data['selection_revision'] is! int) {
          throw const FormatException();
        }
        proposal = Proposal.fromJson(data['result'] as Json);
        revision = data['selection_revision'] as int;
        retry = null;
      }
    });
  }

  Future<void> cancel() async {
    if (proposal == null) return;
    await _run(ReviewAction.cancel, () async {
      final data = await requestReview(
        repository,
        '/api/routine-review/cancel',
        {'analysis_id': report!['analysis_id'], 'selection_revision': revision},
      );
      if (_disposed) return;
      if (data['state'] == 'applied') {
        _clearReport();
        notice = '이미 적용된 변경입니다.';
        onApplied?.call();
      } else {
        if (data['state'] != 'cancelled' ||
            data['selection_revision'] is! int) {
          throw const FormatException();
        }
        proposal = null;
        revision = data['selection_revision'] as int;
        retry = null;
        notice = '미리보기를 취소했습니다. 적용할 변경을 다시 선택하세요.';
      }
    });
  }

  Future<void> apply() async {
    if (proposal == null) return;
    await _run(ReviewAction.apply, () async {
      if (beforeApply != null && !await beforeApply!()) {
        notice = '운동 초안을 저장한 후 다시 적용해 주세요.';
        return;
      }
      if (_disposed) return;
      final response = await requestReview(repository, '/api/agent/confirm', {
        'proposal_token': proposal!.token,
      });
      if (_disposed) return;
      if (response['state'] != 'applied') throw const FormatException();
      _clearReport();
      notice = '선택한 변경을 적용했습니다.';
      onApplied?.call();
    });
  }

  void _clearReport() {
    report = null;
    recommendation = null;
    proposal = null;
    selected.clear();
    retry = null;
    revision = 0;
  }

  void restart() {
    if (pending != null || retry != null || proposal != null) return;
    _clearReport();
    notice = '';
    notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
