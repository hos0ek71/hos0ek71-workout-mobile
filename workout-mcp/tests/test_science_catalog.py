"""Exercise literature offered to Gemma and the approval boundary, entirely offline."""
import asyncio
import json
import sys
from pathlib import Path

from backend import routine_review_science as science
from backend.routine_review_ai04_projection import project
from backend.routine_review_analysis import analyze
from backend.routine_review_synthesis import _fixture, evaluate_fixture
from test_routine_ai04_contract import SyntheticTransport, reply, rest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from dev.ai04_packets import public_answer


def offered(snapshot, goal):
    profile = {**_fixture('priority')[1], 'goal': goal}
    return project(snapshot, profile, analyze(snapshot, profile, recommend=False)).model['science']


def simulate(payload, monkeypatch):
    monkeypatch.setenv('WORKOUT_ROUTINE_REVIEW_EXPERIMENT', 'ai04')
    monkeypatch.setenv('WORKOUT_REVIEW_PYTHON_RECOMMENDATIONS', 'off')
    monkeypatch.setenv('WORKOUT_REVIEW_GEMMA_RECOMMENDATIONS', 'on')
    transport = SyntheticTransport(payload)
    result = asyncio.run(evaluate_fixture('priority', transport))
    assert len(transport.requests) == 1
    return result, transport.requests[0]['science']


def test_catalog_integrity():
    path = Path(science.__file__).with_name('routine_review_science_context.json')
    assert path.is_file(), 'SCI_CATALOG_INTEGRITY'
    new = json.loads(path.read_text())
    original = [s for c in science.load_catalog() for s in [c, *c.get('supporting_sources', [])]]
    all_papers = original + new
    assert len({c['doi'].lower() for c in all_papers}) == len(all_papers)
    assert len({c['evidence_id'] for c in all_papers}) == len(all_papers)
    expected_pmids = set('41343037 41718594 30558493 35438660 34609100 38970765 34542869 26049792 38274324 37730925 28965198 33629972 24067121 36334240'.split())
    assert expected_pmids <= {c['pmid'] for c in new}
    for card in new:
        assert card['url'] == 'https://doi.org/' + card['doi']
        assert card['verification'] == 'https://pubmed.ncbi.nlm.nih.gov/' + card['pmid'] + '/'
        assert all(card[k] for k in ('year', 'authors', 'title', 'study_type', 'population',
                                     'finding', 'applicability', 'limitations', 'evidence_level',
                                     'knowledge_version', 'topics', 'axes', 'goals'))
        assert card['kinds'] == []


def test_context_selection():
    snapshot, _ = _fixture('priority')
    def ids(s, goal):
        return [c['evidence_id'] for c in offered(s, goal)]
    for goal in ('maintenance', 'strength', 'hypertrophy'):
        selected = ids(snapshot, goal)
        assert ('SCI-CTX-MAINT' in selected) == (goal == 'maintenance'), 'SCI_CONTEXT_SELECTION'
        assert len(selected) == len(set(selected)) and selected == ids(snapshot, goal)
    assert 'SCI-CTX-DELOAD-TRIAL' in ids(snapshot, 'strength')
    empty = {**snapshot, 'records': []}
    assert 'SCI-CTX-DELOAD-TRIAL' not in ids(empty, 'strength')
    assert 'SCI-CTX-RIR-OUTCOMES' not in ids(empty, 'strength')
    assert 'SCI-CTX-EQUIPMENT' not in ids(snapshot, 'strength')
    routine = next(r for r in snapshot['routines'] if r['id'] == snapshot['routine'])
    for count in (1, 2):
        routine['exercises'][0]['equipment_options'] = [
            {'id': str(i), 'label': str(i)} for i in range(count)]
        assert ('SCI-CTX-EQUIPMENT' in ids(snapshot, 'strength')) == (count == 2)


def test_blinded_citations(monkeypatch):
    mapping = {'keep': ('keep', 'SCI-CTX-FREQUENCY'), 'directions': ('advice', 'SCI-CTX-SELECTION'),
               'defer': ('uncertain', 'SCI-CTX-DELOAD-TRIAL')}
    payload = reply()
    for section, (_, study) in mapping.items():
        payload[section] = [{'reason': '조건을 함께 검토합니다.', 'uncertainty': '원인은 미확인입니다.',
                             'science': [study], 'facts': [{'id': 't2-rest', 'value': 150, 'unit': 's'}]}]
    result, wire = simulate(payload, monkeypatch)
    assert result['recommendation']['status'] == 'no_change', 'SCI_BLINDED_CITATIONS'
    assert not result['candidates']
    packet = public_answer(result)
    for section, (blind, study) in mapping.items():
        assert study in {c['evidence_id'] for c in wire}
        assert result['findings'][section][0]['science_ids'] == [study]
        assert any(n['science_ids'] == [study] for n in packet[blind])
        paper = next(c for c in result['science_evidence'] if c['evidence_id'] == study)
        copied = next(c for c in packet['science'] if c['evidence_id'] == study)
        for field in ('url', 'finding', 'limitations', 'population'):
            assert copied[field] == paper[field] and copied[field]


def test_change_authority(monkeypatch):
    study = 'SCI-CTX-ORDER'
    result, wire = simulate(reply(rest(study)), monkeypatch)
    assert result['recommendation']['status'] == 'insufficient_data', 'SCI_CHANGE_AUTHORITY'
    assert not result['candidates'] and result['withheld_changes']
    for card in wire:
        if card['evidence_id'].startswith('SCI-CTX-'):
            for kind in ('sets', 'reps', 'rest_seconds', 'position'):
                assert science.change_research(card, 'hypertrophy', kind, before=1, after=2) is None
    row = rest()
    row['science'].append(study)
    result, _ = simulate(reply(row), monkeypatch)
    assert [c['after'] for c in result['candidates']] == [180]
    assert result['candidates'][0]['validation']['research_by_id'][study] == 'context_only'


def test_unoffered_citation(monkeypatch):
    result, wire = simulate(reply(rest('SCI-CTX-MAINT')), monkeypatch)
    assert any(c['evidence_id'].startswith('SCI-CTX-') for c in wire), 'SCI_UNOFFERED_CITATION'
    assert 'SCI-CTX-MAINT' not in {c['evidence_id'] for c in wire}
    assert result['recommendation']['error_code'] == 'invalid_evidence'
    assert not result['candidates']


def test_all_background_papers_reach_real_model_inputs_without_change_authority():
    from dev.ai04_development import development_inputs
    from backend.routine_review_ai04 import model_request
    catalog = json.loads(Path(science.__file__).with_name('routine_review_science_context.json').read_text())
    by_id = {c['evidence_id']: c for c in catalog}
    reached = set()
    for snapshot, profile in development_inputs():
        projection = project(snapshot, profile, analyze(snapshot, profile, recommend=False))
        request = model_request(projection)
        for card in json.loads(request['messages'][-1]['content'])['science']:
            key = card['evidence_id']
            if key in by_id:
                reached.add(key)
                assert card['title'] == by_id[key]['title'] and card['year'] == by_id[key]['year']
                assert card['limitations'] == by_id[key]['limitations']
                assert profile['goal'] in by_id[key]['goals']
                for kind in ('sets', 'reps', 'rest_seconds', 'position'):
                    assert science.change_research(projection.papers[key], profile['goal'], kind,
                                                  before=2, after=1) is None
    assert reached == set(by_id)
