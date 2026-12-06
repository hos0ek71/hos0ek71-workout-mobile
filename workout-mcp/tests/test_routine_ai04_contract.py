"""AI-04 acceptance checks at the synthetic evaluator boundary, entirely offline."""
import asyncio
import json
import os
from copy import deepcopy
from unittest.mock import patch
from uuid import uuid4

import httpx
import pytest

from backend import routine_review_analysis as analysis
from backend.agent_provider import ProviderError
from backend.routine_review_synthesis import _fixture, evaluate_fixture


def reply(*changes):
    return {'keep': [], 'directions': [], 'defer': [], 'changes': list(changes)}


def rest(study='SCI-REST-2024'):
    return {'key': 'r1', 'target': 't2', 'kind': 'rest_seconds', 'after': 180,
            'priority': 1, 'facts': [{'id': 't2-rest', 'value': 150, 'unit': 's'}],
            'science': [study], 'reason': '계획 휴식을 늘린 뒤 수행을 비교할 수 있습니다.',
            'uncertainty': '실제 휴식은 관찰하지 않았습니다.', 'requires': []}


class SyntheticTransport:
    def __init__(self, payload=None, failure=None, finish='stop'):
        self.payload = reply() if payload is None else payload
        self.failure = failure
        self.finish = finish
        self.requests = []

    async def complete(self, body, timeout):
        assert 0 < timeout <= 5
        assert not body.get('tools')
        self.requests.append(json.loads(body['messages'][-1]['content']))
        if self.failure:
            raise self.failure
        content = self.payload if isinstance(self.payload, str) else json.dumps(self.payload)
        return {'choices': [{'finish_reason': self.finish, 'message': {'content': content}}]}


@pytest.fixture(autouse=True)
def experimental(monkeypatch):
    monkeypatch.setenv('WORKOUT_ROUTINE_REVIEW_EXPERIMENT', 'ai04')
    monkeypatch.delenv('WORKOUT_REVIEW_PYTHON_RECOMMENDATIONS', raising=False)
    monkeypatch.delenv('WORKOUT_REVIEW_GEMMA_RECOMMENDATIONS', raising=False)


def modes(monkeypatch, python, gemma):
    monkeypatch.setenv('WORKOUT_REVIEW_PYTHON_RECOMMENDATIONS', python)
    monkeypatch.setenv('WORKOUT_REVIEW_GEMMA_RECOMMENDATIONS', gemma)


def run(case, transport):
    return asyncio.run(evaluate_fixture(case, transport))


def header(report):
    return report.get('recommendation', {})


def changes(report):
    return [(c['kind'], c['before'], c['after']) for c in report['candidates']]


def complete_axes(report):
    return {a['axis'] for a in report['axes']} == set(analysis.AXES)


def test_goal_projection():
    cases = {'priority': 'hypertrophy', 'priority-strength': 'strength',
             'priority-maintenance': 'maintenance'}
    projections = []
    for case, goal in cases.items():
        transport = SyntheticTransport()
        run(case, transport)
        data, = transport.requests
        assert set(data) == {'goal', 'priority', 'axes', 'targets', 'facts', 'science',
                             'limits', 'missing'}, 'AI04_GOAL'
        assert (data['goal'], data['priority']) == (goal, 'chest')
        assert set(data['axes']) == set(analysis.AXES)
        projections.append(data)
    assert all(p['facts'] == projections[0]['facts'] for p in projections)
    assert all(p['targets'] == projections[0]['targets'] for p in projections)


def test_generates_novel_change():
    baseline = analysis.analyze(*_fixture('priority'))
    assert ('rest_seconds', 150, 180) not in changes(baseline)
    result = run('priority', SyntheticTransport(reply(rest())))
    assert changes(result) == [('rest_seconds', 150, 180)], 'AI04_NOVEL'
    assert result['candidates'][0]['exercise'] == '벤치프레스'
    assert header(result)['status'] == 'recommended' and result['source'] == 'model'


def test_alternative_rest():
    try:
        snapshot, profile = _fixture('decline-strength')
    except ValueError as exc:
        if str(exc) != 'unknown synthetic review case':
            raise
        assert False, 'AI04_REST'
    assert ('rest_seconds', 150, 165) in changes(analysis.analyze(snapshot, profile))
    result = run('decline-strength', SyntheticTransport(reply(rest('SCI-REST-STRENGTH'))))
    assert changes(result) == [('rest_seconds', 150, 180)]


def test_goal_specific_science():
    selected = []
    for case in ('priority', 'priority', 'priority-maintenance'):
        transport = SyntheticTransport()
        run(case, transport)
        data, = transport.requests
        assert 'science' in data, 'AI04_SCIENCE'
        cards = {card['evidence_id']: card for card in data['science']}
        assert len(cards) == len(data['science'])
        assert all(card['limitations'] and card['knowledge_version'] for card in cards.values())
        selected.append(data['science'])
    assert selected[0] == selected[1]
    assert 'SCI-REST-2024' in {c['evidence_id'] for c in selected[0]}
    assert 'SCI-MAINT-2011' in {c['evidence_id'] for c in selected[2]}


@pytest.mark.parametrize('field', ['fact', 'study', 'value', 'unit'])
def test_falsified_evidence(field):
    change = rest()
    if field == 'fact':
        change['facts'][0]['id'] = 'fabricated-fact'
    elif field == 'study':
        change['science'] = ['fabricated-study']
    elif field == 'value':
        change['facts'][0]['value'] = 151
    else:
        change['facts'][0]['unit'] = 'kg'
    result = run('priority', SyntheticTransport(reply(change)))
    assert header(result).get('status') == 'validation_error', 'AI04_FACT'
    assert not result['candidates'] and complete_axes(result)


def test_insufficient_history():
    payload = reply()
    payload['defer'] = [{'reason': '기록이 없어 실제 운동 순서와 수행 변화를 판단할 수 없습니다.',
                         'facts': [], 'science': [], 'uncertainty': '관찰 자료 부족'}]
    result = run('unknown', SyntheticTransport(payload))
    assert header(result).get('status') == 'insufficient_data', 'AI04_INSUFFICIENT'
    assert not result['candidates'] and complete_axes(result)
    assert result['uncertain']


@pytest.mark.parametrize('fault', ['target', 'sets', 'reps', 'bool', 'position', 'kind',
                                   'duplicate', 'conflict', 'dependency', 'cycle'])
def test_rejects_invalid_changes(fault):
    row = rest()
    items = [row]
    if fault in ('duplicate', 'conflict'):
        other = deepcopy(row)
        other.update(key='r2', priority=2, after=180 if fault == 'duplicate' else 195)
        items.append(other)
    elif fault == 'dependency':
        row['requires'] = ['missing']
    elif fault == 'cycle':
        row['requires'] = ['r1']
    else:
        row.update({'target': {'target': 'other-user-exercise'},
                    'sets': {'kind': 'sets', 'after': 6},
                    'reps': {'kind': 'reps', 'after': [15, 8]},
                    'bool': {'kind': 'sets', 'after': True},
                    'position': {'kind': 'position', 'after': 999},
                    'kind': {'kind': 'remove_exercise'}}[fault])
    report = run('priority', SyntheticTransport(reply(*items)))
    assert header(report).get('status') == 'validation_error', 'AI04_INVALID'
    assert complete_axes(report) and not report['candidates']


def test_gemma_mode_skips_python(monkeypatch):
    modes(monkeypatch, 'off', 'on')
    provider = SyntheticTransport(reply(rest()))
    with patch.object(analysis, 'target_change', wraps=analysis.target_change) as target, \
         patch.object(analysis, 'program_advice', wraps=analysis.program_advice) as advice:
        result = run('priority', provider)
    assert target.call_count == 0 and advice.call_count == 0, 'AI04_NO_PYTHON'
    assert len(provider.requests) == 1 and changes(result) == [('rest_seconds', 150, 180)]
    assert not {'choices', 'candidates', 'recommendations'}.intersection(provider.requests[0])


def test_python_only(monkeypatch):
    modes(monkeypatch, 'on', 'off')
    expected = analysis.analyze(*_fixture('priority'))
    provider = SyntheticTransport()
    result = run('priority', provider)
    assert not provider.requests, 'AI04_PYTHON_ONLY'
    assert result['candidates'] == expected['candidates']
    assert result['keep'] == expected['keep'] and result['axes'] == expected['axes']
    assert header(result)['source'] == 'python'


def test_analysis_only(monkeypatch):
    modes(monkeypatch, 'off', 'off')
    provider = SyntheticTransport()
    with patch.object(analysis, 'target_change', wraps=analysis.target_change) as target, \
         patch.object(analysis, 'program_advice', wraps=analysis.program_advice) as advice:
        result = run('priority', provider)
    assert not provider.requests and not target.called and not advice.called, 'AI04_ANALYSIS_ONLY'
    assert header(result)['status'] == 'analysis_only' and complete_axes(result)
    assert not result['candidates']


def test_conflicting_modes(monkeypatch):
    modes(monkeypatch, 'on', 'on')
    provider = SyntheticTransport()
    try:
        run('priority', provider)
    except ValueError as exc:
        assert str(exc) == 'conflicting_recommendation_modes'
    assert not provider.requests, 'AI04_CONFLICT'
    with pytest.raises(ValueError, match='^conflicting_recommendation_modes$'):
        run('priority', provider)


def test_no_change_success():
    result = run('priority', SyntheticTransport(reply()))
    assert header(result).get('status') == 'no_change', 'AI04_NO_CHANGE'
    assert header(result)['source'] == 'gemma_mock' and not header(result).get('error_code')
    assert result['candidates'] == [] and complete_axes(result)


@pytest.mark.parametrize('issue', ['quota', 'timeout', 'truncated', 'json', 'schema', 'duplicate_key'])
def test_model_failures(issue):
    providers = {
        'quota': SyntheticTransport(failure=ProviderError('agent_quota_exhausted')),
        'timeout': SyntheticTransport(failure=asyncio.TimeoutError()),
        'truncated': SyntheticTransport(payload='{"changes":', finish='length'),
        'json': SyntheticTransport(payload='{'),
        'schema': SyntheticTransport(payload={'choices': []}),
        'duplicate_key': SyntheticTransport(payload='{"changes":[],"changes":[],"keep":[],"directions":[],"defer":[]}'),
    }
    provider = providers[issue]
    result = run('priority', provider)
    expected = 'model_error' if issue in ('quota', 'timeout', 'truncated') else 'validation_error'
    assert header(result).get('status') == expected, 'AI04_FAILURE'
    assert header(result)['error_code'] and not result['candidates'] and complete_axes(result)
    assert len(provider.requests) == 1 and 'token' not in result


def test_server_source_envelope():
    result = run('priority', SyntheticTransport(reply(rest())))
    assert (result['source'], header(result).get('source')) == ('model', 'gemma_mock'), 'AI04_SOURCE'
    assert header(result)['status'] == 'recommended'
    candidate, = result['candidates']
    facts = {item['id'] for axis in result['axes'] for item in axis['evidence']}
    assert candidate['id'] and candidate['evidence_ids']
    assert set(candidate['evidence_ids']) <= facts
    assert candidate['science_ids'] == ['SCI-REST-2024']
    paper, = [p for p in result['science_evidence'] if p['evidence_id'] == 'SCI-REST-2024']
    assert paper['url'].endswith('10.3389/fspor.2024.1429789')
    assert paper['title'] and paper['limitations'] and paper['knowledge_version']


def test_only_registered_fixtures_can_call_transport():
    provider = SyntheticTransport()
    untrusted = ({'synthetic': True, 'goal': 'private-fixture'},
                 'unregistered-private-fixture')
    for value in untrusted:
        with pytest.raises(ValueError):
            run(value, provider)
    assert not provider.requests


@pytest.mark.skipif(not os.getenv('WORKOUT_TEST_POSTGRES_DSN'), reason='requires disposable PostgreSQL')
def test_personal_route_keeps_goal_and_derived_values_local(monkeypatch):
    from backend.agent_provider import CloudflareTransport
    from test_routine_review_http import ORIGIN, isolated_app

    async def check():
        api = isolated_app(True)
        headers = {'authorization': 'Bearer web-' + uuid4().hex}
        request = {'routine': 'PUSH A', 'profile': {'goal': 'strength', 'priority': 'balanced'}}
        async with api.router.lifespan_context(api):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api),
                                         base_url=ORIGIN, headers=headers) as client:
                response = await client.post('/api/routine-review/analyze', json=request)
                assert response.status_code == 200 and response.json()['source'] == 'local'
                assert len(response.json()['axes']) == 6
                flagged = await client.post('/api/routine-review/analyze',
                                            json={**request, 'synthetic': True})
                assert flagged.status_code == 400

    modes(monkeypatch, 'off', 'on')
    with patch.object(CloudflareTransport, 'complete', autospec=True) as external:
        asyncio.run(check())
    external.assert_not_called()
