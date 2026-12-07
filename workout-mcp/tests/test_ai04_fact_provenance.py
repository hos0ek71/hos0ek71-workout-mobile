"""R05. Inspect the actual public model request, using the server-owned fixture path."""
import asyncio
from copy import deepcopy

from backend.routine_review_analysis import analyze
from backend.routine_review_synthesis import _fixture, evaluate_fixture
from test_ai04_evaluation_gates import assert_published_input
from test_routine_ai04_contract import SyntheticTransport


def capture(monkeypatch, snapshot, profile):
    monkeypatch.setattr('backend.routine_review_synthesis._fixture', lambda _: (snapshot, profile))
    original = deepcopy((snapshot, profile))
    report = analyze(snapshot, profile, recommend=False)
    transport = SyntheticTransport()
    result = asyncio.run(evaluate_fixture('priority', transport, mode='gemma'))
    assert (snapshot, profile) == original
    assert result['axes'] == report['axes']
    request, = transport.requests
    assert_published_input(snapshot, profile)
    return request, {fact['id']: fact for fact in request['facts']}


def test_r05_new_load_separates_recorded_sets_plan_and_interpretation(monkeypatch):
    snapshot, profile = _fixture('priority')
    snapshot['records'][0]['record'].update(weights=[45] * 3, reps=[6] * 3)
    request, facts = capture(monkeypatch, snapshot, profile)
    expected = {
        't2-e1-s1-load': ('45 kg', 'observed'), 't2-e1-s1-reps': ([6, 6, 6], 'observed'),
        't2-sets': (3, 'planned'), 't2-reps': ([8, 12], 'planned'),
        't2-rest': (150, 'planned'), 't2-position': (2, 'planned'),
        't2-e1-s1-status': ('adapting', 'derived'), 't2-e1-s1-samples': (1, 'derived'),
    }
    assert {key: (facts[key]['value'], facts[key]['origin']) for key in expected} == expected
    assert 't2-e1-s1-comparison' not in facts
    exercise = next(row for row in request['targets'] if row['id'] == 't2')
    assert exercise['equipment'][0]['series'][0].get('comparison_fact') is None
    assert request['axes']['progression']['comparable'] is False
    assert request['missing']['actual_rest'] and request['missing']['actual_sequence']


def test_r05_calculated_frequency_volume_and_plan_have_separate_bases(monkeypatch):
    snapshot, profile = _fixture('priority')
    request, facts = capture(monkeypatch, snapshot, profile)
    for key in ('volume-recent-chest-direct', 'frequency-recent-days', 'balance-recent-direct',
                't2-e1-s1-comparison'):
        assert facts[key]['origin'] == 'derived', key
        assert facts[key]['basis'] == 'workout_records', key
    assert facts['composition-total']['origin'] == 'derived'
    assert facts['composition-total']['basis'] == 'weekly_plan'
    meta = request['axes']['frequency']
    assert meta['origins']['by_muscle'] == {'origin': 'derived', 'basis': 'workout_records'}
    assert meta['origins']['planned_sessions']['basis'] == 'weekly_plan'
    assert meta['by_muscle']['recent']['intervals_days']['chest']
    assert request['axes']['volume'].get('selected_routine_sessions') == 1
    assert request['axes']['progression']['comparable'] is True
    series = request['targets'][1]['equipment'][0]['series'][0]
    assert series.get('comparison_fact') == 't2-e1-s1-comparison'
    profile['weekly_plan'] = []
    absent, facts = capture(monkeypatch, snapshot, profile)
    assert facts['composition-total']['basis'] == 'saved_routines'
    assert absent['axes']['volume']['planned_weekly'] is None
    assert absent['axes']['volume'].get('selected_routine_sessions') is None
    assert absent['axes']['frequency']['planned_sessions'] is None
