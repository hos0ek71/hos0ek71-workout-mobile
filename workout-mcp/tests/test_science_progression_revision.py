"""Exercise recorded load transitions through the synthetic recipe and actual prompt builder."""
import json

from backend.routine_review_ai04 import model_request
from backend.routine_review_ai04_projection import project
from backend.routine_review_analysis import analyze
from backend.routine_review_holdout import expand_recipe


PAPER = 'SCI-CTX-PROGRESSION'


def bench(days_ago, load, reps, unit='kg'):
    return [2, days_ago, 0, unit, load, [reps] * 3]


def test_registered_progression_transitions():
    top = bench(12, 40, 12)
    below = bench(6, 42, 6)
    at_min = bench(2, 42, 8)
    # Ordered from oldest to newest. Each scenario gives the observations and the
    # expected analytical series separately from its literature-selection decision.
    examples = [
        ('lower bound at new weight', [top, at_min], ['weight_up'], ['weight_up'], True),
        ('below lower bound', [top, below], ['adapting'], ['adapting'], True),
        ('reaches lower bound after adapting', [top, below, at_min], ['weight_up'], ['weight_up'], True),
        ('one rep short at new weight', [top, bench(2, 42, 7)], ['adapting'], ['adapting'], True),
        ('same weight improves', [bench(d, 40, r) for d, r in ((12, 8), (8, 8), (4, 10), (2, 10))],
         ['up'], ['up'], True),
        ('same performance', [bench(d, 40, 9) for d in (12, 8, 4, 2)], ['hold'], ['hold'], True),
        ('performance decreases', [bench(d, 40, r) for d, r in ((18, 11), (15, 11), (12, 11),
                                                                  (9, 8), (6, 8), (3, 8))],
         ['down'], ['down'], True),
        ('no new best for 21 days', [bench(d, 40, 9) for d in (23, 16, 9, 2)], ['stall'], ['stall'], True),
        ('no sessions', [], [], [], False),
        ('single observation', [top], ['collecting'], ['collecting'], False),
        ('incomplete new session', [top, [2, 2, 0, 'kg', 42, [8, 8]]], ['incomplete'], [], False),
        ('stale completed session', [bench(32, 40, 12)], ['stale'], [], False),
        ('unknown scale vs kg', [bench(12, 40, 12, 'unspecified'), at_min],
         ['collecting', 'collecting'], ['collecting'], False),
    ]
    for label, sessions, statuses, signals, expected_paper in examples:
        snapshot, profile = expand_recipe({'routine': 'PUSH B', 'goal': 'hypertrophy', 'priority': 'chest',
                                           'weekly_plan': ['PUSH B'], 'sessions': sessions})
        report = analyze(snapshot, profile, recommend=False)
        metrics = next(axis['metrics'] for axis in report['axes'] if axis['axis'] == 'progression')
        series = metrics['series']
        assert all(item['exercise'] == '벤치프레스' for item in series), label
        assert sorted(item['status'] for item in series) == statuses, label
        if label == 'unknown scale vs kg':
            assert {(item['unit_class'], item['samples']) for item in series} == {('unspecified', 1), ('mass', 1)}
        body = model_request(project(snapshot, profile, report))
        wire = json.loads(body['messages'][-1]['content'])
        target = next(t for t in wire['targets'] if t['id'] == 't2')
        assert (target['sets'], target['reps']) == (3, [8, 12]), label
        assert wire['axes']['progression']['signals'] == signals, label
        literature = {paper['evidence_id'] for paper in wire['science']}
        assert (PAPER in literature) == expected_paper, f'SCI_WEIGHT_UP: {label}'


def test_different_equipment_cannot_form_a_weight_increase():
    # A real recipe supplies the two rows. The store-facing metric also accepts
    # configured equipment slots that are absent from the default synthetic catalog.
    from datetime import date

    from backend.routine_review_metrics import tracks

    snapshot, _ = expand_recipe({'routine': 'PUSH B', 'goal': 'hypertrophy', 'priority': 'chest',
                                 'weekly_plan': ['PUSH B'], 'sessions': [bench(12, 40, 12), bench(2, 42, 8)]})
    source = next(r for r in snapshot['routines'] if r['id'] == 'PUSH B')
    exercise = dict(source['exercises'][1], slot_id='eq-slot',
                    equipment_options=[{'id': 'one', 'label': 'A'}, {'id': 'two', 'label': 'B'}])
    rows = [dict(row, slot_id='eq-slot', equipment_id=key) for key, row in zip(('one', 'two'), snapshot['records'])]
    series, excluded, unassignable = tracks(exercise, 'PUSH B', rows, date.fromisoformat(snapshot['today']),
                                            snapshot['base_version'], include_comparison=True)
    assert not excluded and unassignable == 0
    assert [(s['equipment_id'], s['status'], s['comparable_samples']) for s in series] == [
        ('one', 'collecting', 1), ('two', 'collecting', 1)]
