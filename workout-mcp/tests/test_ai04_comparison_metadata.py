"""R05 regression checks on the progression evidence delivered to the model."""
from copy import deepcopy

import pytest

from backend.routine_review_synthesis import _fixture
from test_ai04_fact_provenance import capture


def bench_fixture():
    snapshot, profile = _fixture('priority')
    routine = next(r for r in snapshot['routines'] if r['id'] == snapshot['routine'])
    bench = next(ex for ex in routine['exercises'] if ex['name'] == '벤치프레스')
    routine['exercises'] = [bench]
    return snapshot, profile, bench


@pytest.mark.parametrize('scenario,n,signal,coverage,trend,values', [
    ('new_load', 1, 'adapting', 'insufficient', False, []),
    ('two_same_load', 2, 'collecting', 'comparable', False, [36, 36]),
    ('five_same_load', 5, 'stall', 'comparable', True, [36] * 4),
    ('incomplete', 0, 'incomplete', 'not_comparable', False, []),
    ('stale', 6, 'stale', 'not_comparable', False, []),
    ('unknown_unit', 6, 'stall', 'not_comparable', False, []),
])
def test_r05_transport_distinguishes_session_pair_from_assessed_trend(
        monkeypatch, scenario, n, signal, coverage, trend, values):
    snapshot, profile, _ = bench_fixture()
    if scenario == 'new_load':
        snapshot['records'][0]['record'].update(weights=[45] * 3, reps=[6] * 3)
    elif scenario == 'two_same_load':
        snapshot['records'] = snapshot['records'][:2]
    elif scenario == 'five_same_load':
        snapshot['records'] = snapshot['records'][:5]
    elif scenario == 'incomplete':
        snapshot['records'][0]['record'].update(reps=[8], weights=[40])
    elif scenario == 'stale':
        snapshot['today'] = '2027-02-01'
    elif scenario == 'unknown_unit':
        for record in snapshot['records']:
            record['record'].pop('unit')
    request, facts = capture(monkeypatch, snapshot, profile)
    axis = request['axes']['progression']
    eq, = request['targets'][0]['equipment']
    row, = eq['series']
    assert facts[row['id'] + '-samples']['value'] == n
    assert facts[row['id'] + '-status']['value'] == signal
    assert eq['coverage'] == coverage
    eligible = coverage != 'not_comparable'
    assert row['eligible_observation'] is eligible
    assert (axis['samples'], axis['eligible_samples']) == (n, n if eligible else 0)
    assert axis['status'] == ('ok' if values else 'insufficient')
    assert axis['comparable'] is bool(values)
    assert request['missing']['units_or_history'] is (not values)
    assert row.get('trend_assessed') is trend
    if values:
        assert facts[row['comparison_fact']]['value'] == values
    else:
        assert row['comparison_fact'] is None
    assert axis['signals'] == ([signal] if eligible else [])
    assert axis['assessed_trend_series'] == int(trend)


def test_r05_transport_keeps_partial_equipment_and_empty_option_visible(monkeypatch):
    snapshot, profile, bench = bench_fixture()
    bench['equipment_options'] = [{'id': 'eq1', 'label': 'A'}, {'id': 'eq2', 'label': 'B'}]
    for record in snapshot['records']:
        record['equipment_id'] = 'eq1'
    unknown = deepcopy(snapshot['records'][0])
    unknown['record'].pop('unit')
    snapshot['records'].append(unknown)
    request, facts = capture(monkeypatch, snapshot, profile)
    first, empty = request['targets'][0]['equipment']
    assert (first['coverage'], empty['coverage']) == ('partial', 'none')
    assert empty['series'] == []
    known, unknown = first['series']
    assert facts[known['comparison_fact']]['value'] == [36] * 6
    assert known.get('trend_assessed') is True
    assert unknown['comparison_fact'] is None and unknown.get('trend_assessed') is False
    axis = request['axes']['progression']
    assert (axis['samples'], axis['eligible_samples']) == (7, 6)
    assert (axis['status'], axis['comparable'], axis.get('assessed_trend_series')) == ('partial', True, 1)
    assert request['missing']['units_or_history'] is True
