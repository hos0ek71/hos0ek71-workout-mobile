"""Reference facts, missing prerequisites, valid changes and server-only invocation."""
import asyncio
from unittest.mock import patch

import pytest

from backend.agent_provider import CloudflareTransport
from backend.routine_review_analysis import analyze
from backend.routine_review_synthesis import _fixture, evaluate_fixture
from test_routine_ai04_contract import SyntheticTransport, rest, reply


def evaluate(case='priority', *changes):
    transport = SyntheticTransport(reply(*changes))
    report = asyncio.run(evaluate_fixture(case, transport, mode='gemma'))
    return report, transport.requests[0]


def cite(facts, key):
    return {field: facts[key][field] for field in ('id', 'value', 'unit')}


def test_decline_contains_actual_previous_and_latest_comparable_totals():
    _, projection = evaluate('decline-strength')
    facts = {f['id']: f for f in projection['facts']}
    window = facts.get('t2-e1-s1-comparison')
    assert window and window['value'] == [36, 36, 36, 27, 27, 27], 'AI04_COMPARISON'
    assert window['unit'] == 'total_reps_per_session'
    assert facts['t2-e1-s1-samples']['value'] == 6
    change = rest('SCI-REST-STRENGTH')
    change['facts'].append(cite(facts, window['id']))
    report, _ = evaluate('decline-strength', change)
    assert any(e['id'] == window['id'] for a in report['axes'] for e in a['evidence'])


def test_rejected_output_leaves_six_axis_observations_intact():
    expected = analyze(*_fixture('priority'), recommend=False)
    broken = rest('unpublished-study')
    result, _ = evaluate('priority', broken)
    assert result['recommendation']['status'] == 'validation_error'
    assert result['axes'] == expected['axes'], 'AI04_OBSERVATIONS_UNCHANGED'


def test_volume_increase_needs_relevant_observed_work_and_preserves_other_changes():
    _, projection = evaluate()
    facts = {f['id']: f for f in projection['facts']}
    volume_change = {**rest('SCI-ACSM-2026'), 'key': 'volume', 'priority': 2, 'kind': 'sets', 'after': 4,
                     'facts': [cite(facts, 't2-sets')]}
    result, _ = evaluate('priority', volume_change, rest())
    assert [c['kind'] for c in result['candidates']] == ['rest_seconds']
    assert result['findings']['defer']
    volume_change['facts'] += [cite(facts, 'volume-recent-chest-direct'), cite(facts, 't2-e1-s1-samples')]
    result, _ = evaluate('priority', volume_change, rest())
    assert [c['kind'] for c in result['candidates']] == ['rest_seconds', 'sets']


def test_empty_unknown_fixture_reports_insufficient_observations():
    report, _ = evaluate('unknown')
    assert report['recommendation']['status'] == 'insufficient_data', 'AI04_EMPTY_HISTORY'
    assert len(report['axes']) == 6 and not report['candidates']


def test_transport_provenance_cannot_be_promoted_by_a_client_label():
    model = CloudflareTransport(None, '0' * 32, 'synthetic')
    with patch.object(model, 'complete') as call:
        with pytest.raises(ValueError):
            asyncio.run(evaluate_fixture('priority', model, mode='gemma'))
        with pytest.raises(ValueError, match='unknown synthetic review case'):
            asyncio.run(evaluate_fixture('priority', model, mode='gemma', live=True))
        call.assert_not_called()


def test_registered_case_alone_cannot_open_live_transport(monkeypatch):
    from backend import routine_review_holdout

    monkeypatch.setattr(routine_review_holdout, 'resolve_registered', lambda case: _fixture('priority'))
    transport = CloudflareTransport(None, '0' * 32, 'synthetic')
    rejected = False
    with patch.object(transport, 'complete', autospec=True, return_value={}) as external:
        try:
            asyncio.run(evaluate_fixture('registered/case', transport, mode='gemma', live=True))
        except ValueError:
            rejected = True
        assert rejected and not external.called, 'AI04_LIVE_RESERVATION'


@pytest.mark.parametrize('mode,source', [('python', 'python'), ('analysis', 'none')])
def test_disabled_model_is_independent_of_configured_provider(mode, source):
    transport = CloudflareTransport(None, '0' * 32, 'synthetic')
    with patch.object(transport, 'complete') as external:
        try:
            report = asyncio.run(evaluate_fixture('priority', transport, mode=mode))
        except ValueError as exc:
            assert str(exc) != 'invalid_synthetic_transport', 'AI04_OFF_IS_INDEPENDENT'
            raise
        assert report['recommendation']['source'] == source
        external.assert_not_called()
