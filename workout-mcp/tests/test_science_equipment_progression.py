"""WO-SCI-R04 / TC-8: equipment identity must survive analysis and prompt assembly."""
import json

import pytest

from backend.routine_review_ai04 import model_request
from backend.routine_review_ai04_projection import project
from backend.routine_review_analysis import analyze
from backend.routine_review_holdout import expand_recipe


@pytest.mark.parametrize('equipment, expected_series, signal, include_paper', [
    pytest.param(('one', 'two'), [('one', 1, 'collecting'), ('two', 1, 'collecting')],
                 'collecting', False, id='different-equipment'),
    pytest.param(('one', 'one'), [('one', 2, 'weight_up')],
                 'weight_up', True, id='same-equipment'),
])
def test_equipment_progression_in_model_request(equipment, expected_series, signal, include_paper):
    snapshot, profile = expand_recipe({
        'routine': 'PUSH B', 'goal': 'hypertrophy', 'priority': 'chest', 'weekly_plan': ['PUSH B'],
        'sessions': [[2, 12, 0, 'kg', 40, [12] * 3], [2, 2, 0, 'kg', 42, [8] * 3]],
    })
    # The registered bench has no equipment options. Configure only this synthetic snapshot.
    routine = next(r for r in snapshot['routines'] if r['id'] == 'PUSH B')
    routine['exercises'][1].update(slot_id='eq-slot', equipment_options=[
        {'id': 'one', 'label': 'A'}, {'id': 'two', 'label': 'B'},
    ])
    assert len(snapshot['records']) == 2
    for row, key in zip(snapshot['records'], equipment):
        row.update(slot_id='eq-slot', equipment_id=key)

    report = analyze(snapshot, profile, recommend=False)
    series = next(a['metrics']['series'] for a in report['axes'] if a['axis'] == 'progression')
    assert all(s['exercise'] == '벤치프레스' for s in series)
    assert sorted((s['equipment_id'], s['samples'], s['status']) for s in series) == expected_series

    request = model_request(project(snapshot, profile, report))
    wire = json.loads(request['messages'][-1]['content'])
    assert wire['axes']['progression']['signals'] == [signal]
    papers = {paper['evidence_id'] for paper in wire['science']}
    assert ('SCI-CTX-PROGRESSION' in papers) == include_paper
