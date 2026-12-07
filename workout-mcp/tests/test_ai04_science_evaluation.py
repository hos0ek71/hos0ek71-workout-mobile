"""Offline gates for literature selection, holdout controls, scoring and validator quality."""
import asyncio
import importlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def test_offered_evidence_is_versioned_relevant_and_detached():
    from backend import routine_review_synthesis as synth
    # Observe the actual generation input; older projections only offer finished choices.
    class Capture:
        async def complete(self, body, timeout):
            self.projection = json.loads(body['messages'][-1]['content'])
            return {'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}]}
    from unittest.mock import patch
    capture = Capture()
    with patch.dict('os.environ', WORKOUT_ROUTINE_REVIEW_EXPERIMENT='ai04',
                    WORKOUT_REVIEW_GEMMA_RECOMMENDATIONS='on', WORKOUT_REVIEW_PYTHON_RECOMMENDATIONS='off'):
        asyncio.run(synth.evaluate_fixture('priority', capture))
    assert capture.projection.get('science'), 'AI04_OFFER_RESEARCH'
    from backend.routine_review_science import load_catalog, select_science
    catalog = load_catalog()
    assert len({c['evidence_id'] for c in catalog}) == len(catalog) == 7
    for card in catalog:
        for key in ('axes', 'topics', 'title', 'authors', 'year', 'url', 'finding', 'study_type',
                    'evidence_level', 'population', 'applicability', 'limitations', 'goals',
                    'knowledge_version', 'verification'):
            assert card[key], (card['evidence_id'], key)
    axes = {'targets': {'status': 'ok'}, 'progression': {'signals': ['hold']}}
    first = select_science('hypertrophy', axes, ['rest_seconds'])
    ids = {card['evidence_id'] for card in first}
    assert 'SCI-REST-2024' in ids and 'SCI-FATIGUE-2013' not in ids
    assert 'SCI-REST-STRENGTH' not in ids
    first[0]['limitations'] = 'mutated'
    assert select_science('hypertrophy', axes, ['rest_seconds'])[0]['limitations'] != 'mutated'
    signals = {'progression': {'signals': ['down'], 'comparable': True}}
    assert 'SCI-FATIGUE-2013' in {c['evidence_id'] for c in select_science('strength', signals, [])}


def test_live_rejects_unapproved_experiment_before_credentials_or_inference(tmp_path, monkeypatch):
    mod = importlib.import_module('dev.ai04_eval')
    from backend.agent_provider import CloudflareTransport
    monkeypatch.setattr(CloudflareTransport, 'complete', lambda *a: pytest.fail('external inference'))
    with pytest.raises(ValueError, match='unapproved'):
        asyncio.run(mod.run_live('unapproved', used_today=1, state_dir=tmp_path))
    assert list(tmp_path.iterdir()) == []


def test_offline_validator_computes_both_denominators_and_accepted_changes():
    mod = importlib.import_module('dev.ai04_eval')
    result = asyncio.run(mod.validate_development_cases())
    gates = result['validator']
    assert gates['tp'] >= 5 and gates['tn'] >= 10
    assert gates['fp'] == gates['fn'] == 0, result['cases']
    assert gates['valid_acceptance'] == gates['invalid_rejection'] == 1
    assert gates['false_acceptance'] == gates['over_rejection'] == 0
    assert result['external_calls'] == 0
    assert all(r['observed'] == r['expected'] for r in result['cases'])


def test_quality_summary_keeps_failures_and_unused_cases_in_denominator():
    mod = importlib.import_module('dev.ai04_eval')
    rows = [
        {'status':'recommended','attempted':True,'latency_ms':300,'prompt_tokens':15,'completion_tokens':20},
        {'status':'no_change','attempted':True,'latency_ms':500,'prompt_tokens':20,'completion_tokens':10},
        {'status':'model_error','attempted':True,'latency_ms':5000},
        {'status':'not_attempted','attempted':False},
    ]
    result = mod.measurements(rows)
    assert result['planned'] == 4 and result['attempted'] == 3
    assert result['validated'] == 2 and result['not_attempted'] == 1
    assert result['all_attempts_ms'] == {'p50':500, 'p95':5000}
    assert result['successful_ms'] == {'p50':300, 'p95':500}
    assert result['unknown_token_usage'] == 1


def test_holdout_recipe_only_permits_server_catalogue_and_synthetic_numbers():
    from backend.routine_review_holdout import expand_recipe, resolve_registered
    recipe = {'routine':'PUSH B','goal':'strength','priority':'chest','weekly_plan':['PUSH B'],
              'sessions': [[2, 10, 0, 'kg', 55, [6, 6, 5]]]}
    snapshot, profile = expand_recipe(recipe)
    assert len(snapshot['records']) == 1 and profile['goal'] == 'strength'
    for unsafe in ({**recipe, 'owner':'synthetic'}, {**recipe, 'sessions':[[2,10,0,'kg','memo',[6]]]}):
        with pytest.raises(ValueError):
            expand_recipe(unsafe)
    for unknown in (None, 'does-not-exist', {'synthetic': True}):
        with pytest.raises(ValueError, match='unknown synthetic review case'):
            resolve_registered(unknown)
