import 'dart:math';

import 'package:material_ui/material_ui.dart';

import '../../core/workout_repository.dart';
import '../progress/progress_screen.dart';
import 'workout_draft.dart' show entries;

String _key() {
  final random = Random.secure();
  final chars = List.generate(32, (_) => random.nextInt(16).toRadixString(16));
  chars[12] = '4';
  chars[16] = (8 + random.nextInt(4)).toRadixString(16);
  final value = chars.join();
  return [
    value.substring(0, 8),
    value.substring(8, 12),
    value.substring(12, 16),
    value.substring(16, 20),
    value.substring(20),
  ].join('-');
}

String _time(String? value) => value == null
    ? '시각 미상'
    : DateTime.parse(value)
          .toUtc()
          .add(const Duration(hours: 9))
          .toIso8601String()
          .substring(11, 16);

class SessionScreen extends StatefulWidget {
  const SessionScreen({
    super.key,
    required this.repository,
    required this.routine,
  });
  final WorkoutRepository repository;
  final Json routine;
  @override
  State<SessionScreen> createState() => _SessionScreenState();
}

class _SessionScreenState extends State<SessionScreen> {
  List<Json> open = [], exercises = [], targets = [];
  Json? session, preview, retry;
  int version = 0, index = 0;
  bool busy = false, startAttempted = false, closeAttempted = false;
  String message = '',
      unit = '',
      equipment = '',
      startKey = _key(),
      editKey = _key();
  String? at;
  final selected = <String>{};
  final sets = <Json>[
    {'weight': '', 'reps': ''},
  ];
  String get routine => widget.routine['id'];
  Json get refs => {
    for (final field in ['id', 'revision', 'draft_revision'])
      field: session![field],
  };
  Future<Json> api(String action, [Json args = const {}]) =>
      widget.repository.tool('workout_session', {'action': action, ...args});

  @override
  void initState() {
    super.initState();
    run(menu);
  }

  Future<void> run(Future<void> Function() action) async {
    if (busy) return;
    setState(() {
      busy = true;
      message = '';
    });
    try {
      await action();
    } catch (e) {
      message = e.toString();
    } finally {
      if (mounted)
        setState(() {
          busy = false;
        });
    }
  }

  Future<void> menu() async {
    final list = await api('list');
    open = entries(list['sessions'])
        .where((s) => s['routine'] == routine)
        .toList();
    version = list['version'];
    session = null;
    preview = null;
    retry = null;
    startKey = _key();
    startAttempted = false;
  }

  void reset() {
    editKey = _key();
    at = null;
    sets
      ..clear()
      ..add({'weight': '', 'reps': ''});
  }

  void showSession(Json s) {
    session = s;
    preview = null;
    selected
      ..clear()
      ..addAll(entries(s['items']).map((x) => x['id'] as String));
  }

  Future<void> enter(Json s) async {
    if (s['version'] != version) {
      reset();
      showSession(s);
      return;
    }
    final plan = await widget.repository.tool('get_routine', {
      'routine': routine,
    });
    exercises = entries(plan['exercises']);
    targets = s['mode'] == 'live' && s['version'] == version
        ? entries(
            (await api('targets', {
              'routine': routine,
              'day': s['day'],
            }))['targets'],
          )
        : [];
    closeAttempted = false;
    index = 0;
    equipment = '';
    reset();
    showSession(s);
  }

  Future<void> start(bool past) async {
    final delayed = startAttempted;
    startAttempted = true;
    final s = await api('start', {
      if (!past) 'delayed': delayed,
      'routine': routine,
      'start_key': startKey,
      if (past) 'mode': 'retrospective',
    });
    await enter(s);
  }

  Future<void> complete(Json request) async {
    retry = {...request, 'delayed': true};
    await api('complete', request);
    retry = null;
    showSession(await api('resume', {'id': session!['id']}));
  }

  bool get dirty =>
      at != null || sets.any((row) => row['weight'] != '' || row['reps'] != '');
  Future<bool> flush() async {
    if (!dirty) return false;
    await save(false);
    return true;
  }

  Future<void> save(bool done) async {
    final ex = exercises[index];
    final x = {
      'name': ex['name'],
      if (at != null) 'at': at,
      if (equipment != '') ...{
        'equipment_id': equipment,
        'slot_id': ex['slot_id'],
      },
      'sets': [
        for (final row in sets) {...row, 'unit': unit},
      ],
    };
    final s = await api('edit', {
      ...refs,
      'items': [...session!['items'], x],
      'key': editKey,
    });
    showSession(s);
    reset();
    if (done && s['mode'] == 'live') {
      await complete({...refs, 'key': _key(), 'record': s['items'].last['id']});
    }
  }

  Future<void> date() async {
    await flush();
    if (!mounted) return;
    final picked = await showDatePicker(
      context: context,
      firstDate: DateTime(1900),
      lastDate: DateTime(2100),
    );
    if (picked == null || !mounted) return;
    final day = picked.toIso8601String().substring(0, 10);
    final unknown = <String>[];
    for (final x in entries(session!['items'])) {
      if (x['at'] == null) continue;
      if (!mounted) return;
      final keep = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          title: Text("${x['name']} · $day ${x['at']}"),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(c),
              child: const Text('취소'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(c, false),
              child: const Text('시각 미상으로 변경'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(c, true),
              child: const Text('시각 유지'),
            ),
          ],
        ),
      );
      if (keep == null) return;
      if (!keep) unknown.add(x['id']);
    }
    showSession(
      await api('date', {
        ...refs,
        'day': day,
        'reconfirm': true,
        'unknown': unknown,
      }),
    );
  }

  Future<bool> confirm(String title) async =>
      await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          title: Text(title),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(c, false),
              child: const Text('취소'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(c, true),
              child: const Text('확인'),
            ),
          ],
        ),
      ) ??
      false;
  Future<void> close(String action) async {
    if (await flush()) return;
    final delayed = closeAttempted;
    closeAttempted = true;
    await api(action, {...refs, 'delayed': delayed});
    if (mounted) Navigator.pop(context);
  }

  Widget button(
    String label,
    Future<void> Function() action, {
    bool primary = false,
  }) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: primary
        ? FilledButton(
            onPressed: busy ? null : () => run(action),
            child: Text(label),
          )
        : OutlinedButton(
            onPressed: busy ? null : () => run(action),
            child: Text(label),
          ),
  );

  List<Widget> choices() => [
    if (widget.routine['recovery'] != true) ...[
      button('운동 시작', () => start(false), primary: true),
      const Text('운동일과 시작 시각은 자동으로 기록됩니다.'),
    ],
    for (final s in open)
      button(
        "이어하기 · ${s['day'] ?? '날짜 미정'} · ${_time(s['started_at'])} · 초안 ${s['items'].length}개",
        () => enter(s),
      ),
    if (widget.routine['recovery'] != true) ...[
      button('과거 운동 입력', () => start(true)),
      OutlinedButton(
        onPressed: busy ? null : () => Navigator.pop(context, true),
        child: const Text('기존 날짜별 기록 열기'),
      ),
    ],
  ];
  Widget field(int i, String id, String label) => Expanded(
    child: TextField(
      key: ValueKey('$editKey-$i-$id'),
      keyboardType: TextInputType.numberWithOptions(decimal: id == 'weight'),
      decoration: InputDecoration(labelText: label),
      onChanged: (v) => setState(() => sets[i][id] = v),
    ),
  );

  List<Widget> editor() {
    final ex = exercises[index];
    final options = entries(ex['equipment_options'] ?? []);
    final goals = targets.where(
      (x) => x['name'] == ex['name'] && (x['equipment_id'] ?? '') == equipment,
    );
    return [
      const Divider(),
      DropdownButton<int>(
        value: index,
        isExpanded: true,
        items: [
          for (int i = 0; i < exercises.length; i++)
            DropdownMenuItem(value: i, child: Text(exercises[i]['name'])),
        ],
        onChanged: (v) => run(() async {
          await flush();
          index = v!;
          equipment = '';
          reset();
        }),
      ),
      Text(
        "${ex['count']}세트 × ${ex['low']}~${ex['high']}회 · 휴식 ${ex['rest']}초",
      ),
      if (options.isNotEmpty)
        DropdownButton<String>(
          isExpanded: true,
          value: equipment,
          items: [
            const DropdownMenuItem(value: '', child: Text('기구 선택')),
            for (final o in options)
              DropdownMenuItem(
                value: o['id'] as String,
                child: Text(o['label']),
              ),
          ],
          onChanged: (v) => run(() async {
            if (equipment != '') await flush();
            equipment = v!;
          }),
        ),
      if (goals.isNotEmpty)
        Text(
          '오늘 목표 · ' +
              entries(goals.first['sets'])
                  .map((g) => "${g['weight']}${g['unit'] ?? ''} × ${g['reps']}")
                  .join(' / '),
        ),
      DropdownButton<String>(
        value: unit,
        items: [
          for (final u in ['', 'kg', 'lb'])
            DropdownMenuItem(value: u, child: Text(u == '' ? '단위 미지정' : u)),
        ],
        onChanged: (v) => setState(() => unit = v!),
      ),
      for (int i = 0; i < sets.length; i++)
        Row(
          children: [
            Text('${i + 1}  '),
            field(i, 'weight', '중량'),
            const SizedBox(width: 12),
            field(i, 'reps', '반복'),
            if (i > 0 && i == sets.length - 1)
              IconButton(
                onPressed: () => setState(() => sets.removeLast()),
                icon: const Icon(Icons.remove),
              ),
          ],
        ),
      if (sets.length < 20)
        TextButton(
          onPressed: () => setState(() => sets.add({'weight': '', 'reps': ''})),
          child: const Text('＋ 세트 추가'),
        ),
      if (session!['mode'] != 'live' && session!['day'] == null)
        const Text('운동일을 선택하면 실제 시각도 입력할 수 있습니다.'),
      if (session!['mode'] != 'live' && session!['day'] != null)
        button(at ?? '실제 운동 시각 (선택)', () async {
          final t = await showTimePicker(
            context: context,
            initialTime: TimeOfDay.now(),
          );
          if (t != null)
            at =
                "${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}";
        }),
      button('종목 완료', () => save(true), primary: true),
      button('초안에 추가', () => save(false)),
      button('진행 그래프', () async {
        await Navigator.push(
          context,
          MaterialPageRoute(
            builder: (_) => ProgressDetailScreen(
              repository: widget.repository,
              label: ex['name'],
              lookup: equipment == ''
                  ? {'exercise': ex['name']}
                  : {'slot_id': ex['slot_id'], 'equipment_id': equipment},
            ),
          ),
        );
      }),
      button('운동 이력', () async {
        final h = await api('history', {'name': ex['name']});
        message =
            "운동일 ${h['days']}일 · ${h['sessions']}회 · ${h['sets']}세트 · ${h['reps']}회\n최근 ${h['latest']?['total'] ?? '순서 미상'} · 일별 최고 ${h['daily'].join(' / ')}";
      }),
    ];
  }

  String summary(Json x) =>
      "${x['name']} · " +
      entries(x['sets'])
          .map((v) => "${v['weight']}${v['unit']} × ${v['reps']}")
          .join(' / ') +
      ' · ' +
      _time(x['performed_at']);
  List<Widget> workout(Json s) {
    final recover = s['version'] != version;
    final items = entries(s['items']);
    if (retry != null)
      return [
        button('완료 요청 다시 확인', () => complete(retry!)),
        button('운동 목록', () async {
          await flush();
          await menu();
        }),
      ];
    if (preview != null)
      return [
        Text("${s['day']} · 저장 확인"),
        for (final x in entries(preview!['preview'])) Text(summary(x)),
        button('확정 저장', () async {
          await api('commit', {'token': preview!['token']});
          showSession(await api('resume', {'id': s['id']}));
          message = '저장했습니다.';
        }, primary: true),
        button('돌아가기', () async {
          preview = null;
        }),
      ];
    return [
      Text(
        "${s['day'] ?? '날짜 미정'} · ${s['mode'] == 'live' ? _time(s['started_at']) : '과거 운동'}",
      ),
      if (s['mode'] != 'live') button('운동일 선택', date),
      if (recover) const Text('루틴이 바뀌었습니다. 원래 운동에 남은 초안을 확인하세요.'),
      for (final x in items) ...[
        CheckboxListTile(
          value: selected.contains(x['id']),
          title: Text(summary(x)),
          onChanged: (v) => setState(() {
            if (v == true) {
              selected.add(x['id']);
            } else {
              selected.remove(x['id']);
            }
          }),
        ),
        if (!recover && s['mode'] == 'live' && x['receipts']?['0'] == null)
          button('지금 완료', () async {
            if (!await flush())
              await complete({...refs, 'record': x['id'], 'key': _key()});
          }),
      ],
      if (items.isNotEmpty)
        button(recover ? '원래 운동에 저장 미리보기' : '저장 미리보기', () async {
          if (await flush()) return;
          preview = await api('preview', {
            ...refs,
            'selected': selected.toList(),
            'recover': recover,
          });
        }, primary: true),
      if (recover)
        for (final target in open.where(
          (t) =>
              t['version'] == version &&
              t['mode'] == s['mode'] &&
              t['day'] == s['day'],
        ))
          button('${_time(target['started_at'])} 운동으로 이동', () async {
            if (!await confirm('선택한 초안을 현재 루틴으로 옮길까요?')) return;
            await api('move', {
              ...refs,
              'selected': selected.toList(),
              'key': _key(),
              'consent': true,
              'target': target['id'],
              'target_revision': target['draft_revision'],
            });
            await menu();
          }),
      if (!recover) ...editor(),
      if (items.isEmpty) ...[
        button('운동 끝내기', () => close('close')),
        button('빈 운동 취소', () => close('cancel')),
      ],
      button('운동 목록', () async {
        await flush();
        await menu();
      }),
    ];
  }

  @override
  Widget build(BuildContext context) => PopScope<bool>(
    canPop: !dirty && !busy,
    onPopInvokedWithResult: (popped, result) {
      if (!popped && dirty && !busy)
        run(() async {
          await flush();
          if (mounted) Navigator.pop(context);
        });
    },
    child: Scaffold(
      appBar: AppBar(title: Text(widget.routine['label'])),
      body: SafeArea(
        child: AbsorbPointer(
          absorbing: busy,
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              if (busy) const LinearProgressIndicator(),
              if (message.isNotEmpty) Text(message),
              ...session == null ? choices() : workout(session!),
            ],
          ),
        ),
      ),
    ),
  );
}
