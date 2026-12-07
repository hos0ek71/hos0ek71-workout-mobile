"""Exercise the sealed live-run controls without making any HTTP request."""
import asyncio
from copy import deepcopy
from datetime import datetime, timezone
from functools import cache
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from dev import ai04_eval as evaluation
from dev.ai04_development import development_inputs, protocol_recipe
from dev.ai04_grading import grade, score
from backend import routine_review_holdout as registry
from backend.agent_provider import CloudflareTransport, ProviderError
from backend.routine_review_synthesis import EXPERIMENT_CASES, _fixture


@cache
def public_fingerprints():
    return frozenset(evaluation.prompt_fingerprint(*pair) for pair in development_inputs())


def assert_published_input(snapshot, profile):
    assert evaluation.prompt_fingerprint(snapshot, profile) in public_fingerprints(), (
        'Register this public regression input in the development corpus before using it in evaluation.')


@pytest.fixture
def sealed(tmp_path, monkeypatch):
    # Development-only seam for testing the runner; none of these cases are the real quality holdout.
    account = 'a' * 32
    case_data = []
    for i, goal in enumerate(registry.GOALS):
        case_data.append({'id': f'case-{i}', 'recipe': protocol_recipe(goal),
                          'allowed_conclusions':['유지', '추가 관찰'], 'forbidden_conclusions':['원인 단정'],
                          'improvement_possible': True})
    plan = {'id':'offline-protocol', 'spec_sha': evaluation.SPEC_SHA, 'model':evaluation.MODEL,
            'utc_day':evaluation.utc_day(), 'account_sha256':hashlib.sha256(account.encode()).hexdigest(),
            'owner_approval':'offline fixture only', 'rate_source':'test coefficients only',
            'config_sha256':evaluation.config_digest(), 'cases':case_data,
            'quality_gates':{'validated':3, 'quality_pass':2,'per_goal':1},
            'budget':{'max_calls':3, 'max_neurons':100, 'daily_free':1000,
                      'max_prompt_tokens':100000, 'max_output_tokens':512,
                      'input_neurons_per_million':2, 'output_neurons_per_million':3}}
    catalog = tmp_path / 'registry'
    catalog.mkdir()
    raw = json.dumps(plan).encode()
    (catalog / (plan['id'] + '.json')).write_bytes(raw)
    (catalog / 'approved.json').write_text(json.dumps({plan['id']:hashlib.sha256(raw).hexdigest()}))
    monkeypatch.setattr(registry, 'DIRECTORY', catalog)
    monkeypatch.setenv('CLOUDFLARE_ACCOUNT_ID', account)
    monkeypatch.setenv('CLOUDFLARE_API_TOKEN', 'offline-synthetic')
    return plan


@pytest.fixture
def offline_rehearsal(monkeypatch):
    # The runner state machine needs a disjoint corpus in its mock universe. Real
    # registrations must reject these same published rehearsals; exercise that separately.
    monkeypatch.setattr(evaluation, 'development_inputs', lambda: (_fixture(case) for case in EXPERIMENT_CASES))

    async def no_network(*args, **kwargs):
        pytest.fail('offline protocol test attempted an external model call')
    monkeypatch.setattr(CloudflareTransport, 'complete', no_network)


def test_preflight_stops_changed_configuration_day_budget_and_duplicate_cases(sealed, offline_rehearsal):
    account = 'a' * 32
    assert evaluation.preflight(sealed, 123, account) > 0
    for field, value in [('utc_day','2000-01-01'), ('spec_sha','f'*40), ('model','other'),
                         ('config_sha256','d'*64), ('account_sha256','b'*64)]:
        with pytest.raises(ValueError):
            evaluation.preflight({**sealed, field:value}, 0, account)
    with pytest.raises(ValueError, match='insufficient budget'):
        evaluation.preflight(sealed, sealed['budget']['daily_free'], account)
    with pytest.raises(ValueError):
        evaluation.preflight({**sealed,'cases':[sealed['cases'][0]]*3}, 0, account)


def test_changed_sealed_file_prevents_loading(sealed):
    (registry.DIRECTORY / (sealed['id'] + '.json')).write_bytes(b'{}')
    with pytest.raises(ValueError, match='sealed manifest mismatch'):
        registry.approved_manifest(sealed['id'])


@pytest.mark.parametrize('stop', ['quota','missing_usage','complete'])
def test_one_shot_run_keeps_all_cases_and_records_post_usage(sealed, offline_rehearsal, tmp_path, monkeypatch, stop):
    calls = []

    async def synthetic_completion(self, body, timeout):
        calls.append(1)
        assert body['model'] == evaluation.MODEL and 0 < timeout <= 5 and 'tools' not in body
        if stop == 'quota':
            raise ProviderError('agent_quota_exhausted')
        content = json.dumps({'keep':[],'directions':[],'defer':[],'changes':[]})
        result = {'choices':[{'finish_reason':'stop', 'message':{'content':content}}]}
        if stop != 'missing_usage':
            result['usage'] = {'prompt_tokens':123, 'completion_tokens':22}
        return result

    monkeypatch.setattr(CloudflareTransport, 'complete', synthetic_completion)
    experiments = tmp_path/'results'
    kwargs = {'used_today':23, 'state_dir':experiments}
    report = asyncio.run(evaluation.run_live(sealed['id'], **kwargs))
    assert len(calls) == (3 if stop == 'complete' else 1)
    assert report['summary']['planned'] == 3 and report['summary']['attempted'] == len(calls)
    assert report['summary']['not_attempted'] == 3 - len(calls)
    assert report['summary']['unknown_token_usage'] == int(stop != 'complete')
    assert report['observed_used_after'] is None
    assert report['reserved_neurons'] > 0
    with pytest.raises(FileExistsError):
        asyncio.run(evaluation.run_live(sealed['id'], **kwargs))
    directory = experiments / sealed['id']
    assert 'offline-synthetic' not in (directory/'measurement.json').read_text()
    at = datetime.now(timezone.utc).isoformat()
    observation = evaluation.record_after(sealed['id'], 25, at, state_dir=experiments)
    assert observation['observed_account_delta'] == 2
    assert len(calls) == report['summary']['attempted']
    with pytest.raises(FileExistsError):
        evaluation.record_after(sealed['id'], 27, at, state_dir=experiments)


def test_two_rater_blind_scoring_rejects_disagreement_and_all_keep(sealed):
    ratings = {'scores':dict.fromkeys(evaluation.RUBRIC, 2), 'forbidden':False, 'useful_improvement':False}
    reviews = [{'rater':label, 'cases':{c['id']:{side:deepcopy(ratings) for side in ('left','right')}
                                         for c in sealed['cases']}} for label in ('one','two')]
    receipt = {'experiment':sealed['id'], 'rows':[{'id':c['id'],'attempted':True,'latency_ms':100,
                   'status':'no_change','prompt_tokens':1,'completion_tokens':2} for c in sealed['cases']]}
    keys = {c['id']:'right' for c in sealed['cases']}
    result = score(sealed, receipt, keys, reviews, {})
    assert not result['model_quality_gate'] and result['quality_pass'] == 3 and result['useful_improvement'] == 0
    assert result['comparisons'] == {'tie':3}
    reviews[1]['cases']['case-0']['right']['scores']['facts'] = 0
    with pytest.raises(ValueError, match='adjudication'):
        score(sealed, receipt, keys, reviews, {})
    result = score(sealed, receipt, keys, reviews, {
        'case-0': {'right':{'rating':reviews[1]['cases']['case-0']['right'], 'reason':'사실 불일치'}}})
    assert result['quality_pass'] == 2 and result['comparisons']['loss'] == 1
    with pytest.raises(ValueError, match='two independent'):
        score(sealed, receipt, keys, [reviews[0], reviews[0]], {})
    with pytest.raises(ValueError):
        grade({**ratings, 'scores':dict.fromkeys(evaluation.RUBRIC, True)})
