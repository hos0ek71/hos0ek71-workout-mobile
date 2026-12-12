"""Machine/free-weight literature selection through the synthetic review pipeline."""
import asyncio
import hashlib
import json
import sys
from pathlib import Path

from backend import routine_review_holdout as registry
from backend.routine_review_ai04_projection import project
from backend.routine_review_analysis import analyze
from backend.routine_review_synthesis import evaluate_fixture
from test_routine_ai04_contract import SyntheticTransport, reply

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from dev.ai04_packets import public_answer


STUDY = 'SCI-CTX-EQUIPMENT'
URL = 'https://doi.org/10.23736/S0022-4707.21.12929-9'
RECIPE = {'routine': 'PUSH A', 'goal': 'hypertrophy', 'priority': 'chest',
          'weekly_plan': ['PUSH A'], 'sessions': []}


def test_registered_equipment_citation(monkeypatch, tmp_path):
    # Only the server registry changes directory. The evaluator resolves the case
    # normally, including SHA verification and expanding the unmodified default routine.
    experiment = 'offline-equipment'
    case = 'mixed-modalities'
    manifest = json.dumps({'id': experiment, 'cases': [{'id': case, 'recipe': RECIPE}]}).encode()
    (tmp_path / (experiment + '.json')).write_bytes(manifest)
    (tmp_path / 'approved.json').write_text(json.dumps({experiment: hashlib.sha256(manifest).hexdigest()}))
    monkeypatch.setattr(registry, 'DIRECTORY', tmp_path)
    payload = reply()
    payload['keep'] = [{'reason': '두 운동 방식을 모두 사용하고 있습니다.',
                        'uncertainty': '개인에게 더 적합한 방식은 확인되지 않았습니다.',
                        'facts': [{'id': 't1-sets', 'value': 3, 'unit': 'sets'}],
                        'science': [STUDY]}]
    transport = SyntheticTransport(payload)
    result = asyncio.run(evaluate_fixture(experiment + '/' + case, transport, mode='gemma'))
    assert len(transport.requests) == 1
    papers = {c['evidence_id']: c for c in transport.requests[0]['science']}
    assert STUDY in papers, 'SCI_REGISTERED_EQUIPMENT'
    assert result['recommendation']['status'] == 'no_change'
    assert result['findings']['keep'][0]['science_ids'] == [STUDY]
    assert not result['candidates']
    blind = public_answer(result)
    assert any(note['science_ids'] == [STUDY] for note in blind['keep'])
    for cards in (result['science_evidence'], blind['science']):
        cited = next(card for card in cards if card['evidence_id'] == STUDY)
        assert cited['url'] == URL
        assert cited['limitations'] == papers[STUDY]['limitations']


def test_equipment_goal_and_brand_matrix():
    barbell, machine = '바벨 인클라인 벤치프레스', '체스트프레스'
    cases = [
        ((barbell, machine), ('free_weight', 'machine'), True),
        (('너틸러스 하이로우', '라이프 피트니스 하이로우'), ('machine', 'machine'), False),
        ((barbell,), ('free_weight',), False),
        ((machine,), ('machine',), False),
        (('풀업', '딥스'), ('bodyweight', 'bodyweight'), False),
        (('케이블 로우', barbell), ('cable', 'free_weight'), False),
        ((machine, '케이블 사레레'), ('machine', 'cable'), False),
        (('나만의 바벨 인클라인 벤치프레스', machine), ('unknown', 'machine'), False),
        (('벤치프레스', 'OHP'), ('unknown', 'unknown'), False),
        (('하이로우',), ('machine',), False),
    ]
    brands = [{'id': 'life-fitness', 'label': '라이프 피트니스'},
              {'id': 'nautilus', 'label': '너틸러스'}]
    for names, expected_types, mixed in cases:
        for goal in ('hypertrophy', 'strength', 'maintenance'):
            snapshot, profile = registry.expand_recipe({**RECIPE, 'goal': goal})
            routine = next(row for row in snapshot['routines'] if row['id'] == snapshot['routine'])
            template = routine['exercises'][0]
            # Other stored routines retain their machines and barbell exercises.
            routine['exercises'] = [{**template, 'name': name} for name in names]
            for options in ([], brands[:1], brands, list(reversed(brands)), brands):
                routine['exercises'][0]['equipment_options'] = options
                analysis = analyze(snapshot, profile, recommend=False)
                model = project(snapshot, profile, analysis).model
                selected = [card['evidence_id'] for card in model['science']]
                assert (STUDY in selected) == (mixed and goal != 'maintenance'), 'SCI_EQUIPMENT_MATRIX'
                assert tuple(target['equipment_type'] for target in model['targets']) == expected_types
                if not options:
                    initial = selected
                else:
                    assert selected == initial
