"""R07. Exercise the comparison gate through the registered recipe and response validator."""
import asyncio

import pytest

from backend.routine_review_holdout import expand_recipe
from backend.routine_review_synthesis import _fixture, evaluate_fixture
from test_ai04_evaluation_gates import assert_published_input, sealed
from test_ai04_review_evaluation_regression import reseal
from test_routine_ai04_contract import SyntheticTransport, reply, rest


@pytest.mark.parametrize('sessions,expected_pair', [
    ([[2, 8, 0, 'kg', 40, [11, 9, 10]], [2, 3, 0, 'kg', 40, [10, 10, 11]]], [30, 31]),
    ([[2, 8, 0, 'kg', 41, [12, 12, 12]], [2, 3, 0, 'kg', 45, [7, 7, 7]]], None),
], ids=['distinct-sessions-same-load', 'first-session-new-load'])
@pytest.mark.parametrize('kind,after,study', [
    ('rest_seconds', 180, 'SCI-REST-2024'),
    ('sets', 2, 'SCI-ACSM-2026'),
    ('reps', [7, 11], 'SCI-ACSM-2026'),
])
def test_change_eligibility_matches_the_projected_pair(sealed, sessions, expected_pair, kind, after, study):
    case = next(c for c in sealed['cases'] if c['recipe']['goal'] == 'hypertrophy')
    case['recipe']['sessions'] = sessions
    reseal(sealed)
    change = {**rest(study), 'kind': kind, 'after': after,
              'reason': '다음 세션에서 계획 목표를 조정한 뒤 같은 조건의 수행을 비교합니다.'}
    field = 'rest' if kind == 'rest_seconds' else kind
    comparison = 't2-e1-s1-comparison'

    # Model citations are based on the synthetic inputs, independently of validation's decision.
    before = {'rest': (150, 's'), 'sets': (3, 'sets'), 'reps': ([8, 12], 'reps')}
    value, unit = before[field]
    change['facts'] = [{'id': 't2-' + field, 'value': value, 'unit': unit},
                       {'id': 't2-e1-s1-samples', 'value': 2 if expected_pair else 1, 'unit': 'sessions'}]
    if expected_pair:
        change['facts'].append({'id': comparison, 'value': expected_pair, 'unit': 'total_reps_per_session'})
    position = {**rest('SCI-ORDER-2021'), 'key': 'order', 'priority': 2, 'kind': 'position', 'after': 1,
                'facts': [{'id': 't2-position', 'value': 2, 'unit': 'position'}],
                'reason': '우선 부위의 종목을 루틴 앞에 배치합니다.'}
    transport = SyntheticTransport(reply(change, position))
    result = asyncio.run(evaluate_fixture(f"{sealed['id']}/{case['id']}", transport, mode='gemma'))
    request, = transport.requests
    equipment, = request['targets'][1]['equipment']
    segment, = equipment['series']
    assert segment['trend_assessed'] is False
    assert segment['comparison_fact'] == (comparison if expected_pair else None)
    assert equipment['coverage'] == ('comparable' if expected_pair else 'insufficient')
    assert request['axes']['progression']['comparable'] is bool(expected_pair)
    assert result['recommendation']['status'] == 'recommended' and len(result['axes']) == 6
    assert 'token' not in result
    target_axis = request['axes']['targets']
    assert target_axis['comparable'] is bool(expected_pair)
    # The rest of the routine has no sessions for its own goals.
    assert target_axis['status'] == ('partial' if expected_pair else 'insufficient')
    if expected_pair:
        bench_limits = [line for line in result['uncertain'] if '벤치프레스' in line]
        assert any('추세' in line for line in bench_limits)
        assert [c['kind'] for c in result['candidates']] == [kind, 'position']
        accepted = result['candidates'][0]
        assert (accepted['before'], accepted['after']) == (value, after)
        assert comparison in accepted['validation']['server_evidence_ids']
        displayed, = [e for a in result['axes'] for e in a['evidence'] if e['id'] == comparison]
        assert (displayed['value'], displayed['unit']) == (expected_pair, 'total_reps_per_session')
        assert not result['withheld_changes']
    else:
        assert [c['kind'] for c in result['candidates']] == ['position']
        withheld, = result['withheld_changes']
        assert withheld['kind'] == kind and '비교' in withheld['withheld_reason']
        assert result['findings']['defer'][0]['reason'] == withheld['withheld_reason']
    assert_published_input(*expand_recipe(case['recipe']))


@pytest.mark.parametrize('second_dates,expected_coverage', [
    ((), 'none'), ((1,), 'insufficient'), ((1, 3, 5), 'comparable'),
])
def test_rest_for_shared_target_checks_each_equipment(monkeypatch, second_dates, expected_coverage):
    snapshot, profile = _fixture('priority')
    routine = next(r for r in snapshot['routines'] if r['id'] == snapshot['routine'])
    routine['exercises'][1]['equipment_options'] = [
        {'id': 'first', 'label': '합성 A'}, {'id': 'second', 'label': '합성 B'}]
    for i, record in enumerate(snapshot['records']):
        record['equipment_id'] = 'second' if i in second_dates else 'first'
    monkeypatch.setattr('backend.routine_review_synthesis._fixture', lambda _: (snapshot, profile))

    # The approved minimal rest proposal cites the plan and the paper. The
    # server must independently locate evidence for every option sharing it.
    transport = SyntheticTransport(reply(rest()))
    report = asyncio.run(evaluate_fixture('priority', transport, mode='gemma'))
    request, = transport.requests
    first, second = request['targets'][1]['equipment']
    assert (first['coverage'], second['coverage']) == ('comparable', expected_coverage)
    assert request['axes']['progression']['comparable']  # One good track alone is insufficient.
    if expected_coverage == 'comparable':
        accepted, = report['candidates']
        assert accepted['evidence_ids'] == ['t2-rest']
        assert set(accepted['validation']['server_evidence_ids']) == {
            't2-e1-s1-comparison', 't2-e2-s1-comparison'}
    else:
        assert report['recommendation']['status'] == 'insufficient_data'
        assert not report['candidates'] and len(report['withheld_changes']) == 1
    assert_published_input(snapshot, profile)
