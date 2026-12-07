"""Public inputs used to develop AI-04. Reproject them with the current model contract."""
from copy import deepcopy

from backend.routine_review_holdout import GOALS, expand_recipe
from backend.routine_review_synthesis import EXPERIMENT_CASES, _fixture


def protocol_recipe(goal, *, week=('PUSH B',)):
    return {'routine': 'PUSH B', 'goal': goal, 'priority': 'chest', 'weekly_plan': list(week),
            'sessions': [[2, 3, 0, 'kg', 35, [9, 8, 7]]]}


def development_inputs():
    """Include demos, protocol rehearsals, and public analysis/policy regression inputs."""
    for name in EXPERIMENT_CASES:
        yield _fixture(name)
    for goal in GOALS:
        for week in (('PUSH B',), ('PUSH B', 'PULL B')):
            yield expand_recipe(protocol_recipe(goal, week=week))
    parser_example = protocol_recipe('strength')
    parser_example['sessions'] = [[2, 10, 0, 'kg', 55, [6, 6, 5]]]
    yield expand_recipe(parser_example)
    # Two published R07 examples are excluded from independent quality measurement.
    for sessions in ([[2, 8, 0, 'kg', 40, [11, 9, 10]], [2, 3, 0, 'kg', 40, [10, 10, 11]]],
                     [[2, 8, 0, 'kg', 41, [12, 12, 12]], [2, 3, 0, 'kg', 45, [7, 7, 7]]]):
        yield expand_recipe({**protocol_recipe('hypertrophy'), 'sessions': sessions})

    # These perturbations also produced public mock model inputs in R01–R05.
    for count in (1, 2):
        snapshot, profile = _fixture('priority')
        for row in snapshot['records'][:count]:
            row['record'].update(weights=[45] * 3, reps=[6] * 3)
        yield snapshot, profile
    for week in ([], ['PUSH B', 'PUSH B'], ['PULL B']):
        snapshot, profile = _fixture('priority')
        yield snapshot, {**profile, 'weekly_plan': week}
    snapshot, profile = _fixture('priority')
    yield snapshot, {**profile, 'priority': 'legs'}

    snapshot, profile = _fixture('priority')
    snapshot['records'][0]['record']['reps'][0] -= 1
    yield snapshot, profile
    snapshot, profile = _fixture('priority')
    for row in snapshot['records']:
        row['record']['reps'] = [9] * 3
    yield snapshot, profile
    snapshot, profile = _fixture('priority')
    for i, row in enumerate(snapshot['records']):
        row['record']['weights'] = [50 - i] * 3
    yield snapshot, profile
    snapshot, profile = _fixture('priority')
    snapshot['records'][0]['record'].pop('unit')
    yield snapshot, profile
    snapshot, profile = _fixture('priority')
    snapshot['records'] = snapshot['records'][:2]
    for row, day in zip(snapshot['records'], ['2026-12-01', '2026-12-02']):
        row['date'] = day
    yield snapshot, profile

    snapshot, profile = _fixture('priority')
    routine = next(r for r in snapshot['routines'] if r['id'] == snapshot['routine'])
    routine['exercises'].reverse()
    yield snapshot, profile
    snapshot, profile = _fixture('priority')
    routine = next(r for r in snapshot['routines'] if r['id'] == snapshot['routine'])
    routine['exercises'][1]['equipment_options'] = [
        {'id': 'first', 'label': '합성 A'}, {'id': 'second', 'label': '합성 B'}]
    for second_dates in ((), (1,), (1, 3, 5)):
        variant = deepcopy(snapshot)
        for i, row in enumerate(variant['records']):
            row['equipment_id'] = 'second' if i in second_dates else 'first'
        yield variant, profile
    yield from bench_comparisons()


def bench_comparisons():
    """Single-exercise comparisons used to develop the progression metadata."""
    base, profile = _fixture('priority')
    routine = next(r for r in base['routines'] if r['id'] == base['routine'])
    routine['exercises'] = [next(ex for ex in routine['exercises'] if ex['name'] == '벤치프레스')]
    snapshot = deepcopy(base)
    snapshot['records'][0]['record'].update(weights=[45] * 3, reps=[6] * 3)
    yield snapshot, profile
    for count in (2, 5):
        yield {**base, 'records': base['records'][:count]}, profile
    yield {**base, 'today': '2027-02-01'}, profile
    snapshot = deepcopy(base)
    snapshot['records'][0]['record'].update(reps=[8], weights=[40])
    yield snapshot, profile
    snapshot = deepcopy(base)
    for row in snapshot['records']:
        row['record'].pop('unit')
    yield snapshot, profile
    mixed = deepcopy(base)
    routine = next(r for r in mixed['routines'] if r['id'] == mixed['routine'])
    bench, = routine['exercises']
    bench['equipment_options'] = [{'id': 'eq1', 'label': 'A'}, {'id': 'eq2', 'label': 'B'}]
    for row in mixed['records']:
        row['equipment_id'] = 'eq1'
    unknown = deepcopy(mixed['records'][0])
    unknown['record'].pop('unit')
    mixed['records'].append(unknown)
    yield mixed, profile
