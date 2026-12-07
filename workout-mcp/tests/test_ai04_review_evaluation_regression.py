"""WO-ROUTINE-AI-04 independent findings R03/R04. All transports are offline."""
import asyncio
from copy import deepcopy
import hashlib
import json

import pytest

from test_ai04_evaluation_gates import offline_rehearsal, sealed
from test_routine_ai04_contract import SyntheticTransport, reply, rest
from dev import ai04_eval as evaluation
from backend import routine_review_holdout as registry
from backend.agent_provider import CloudflareTransport
from backend.routine_review_synthesis import _fixture, evaluate_fixture


def reseal(plan):
    raw = json.dumps(plan).encode()
    (registry.DIRECTORY / (plan['id'] + '.json')).write_bytes(raw)
    (registry.DIRECTORY / 'approved.json').write_text(json.dumps({
        plan['id']: hashlib.sha256(raw).hexdigest()}))


def test_r03_six_recipes_three_wire_inputs_stop_without_inference(sealed, offline_rehearsal, monkeypatch, tmp_path):
    for case in sealed['cases']:
        case['recipe']['weekly_plan'] = ['PUSH B', 'PULL B']
    extras = deepcopy(sealed['cases'])
    for case in extras:
        case['id'] += '-permuted'
        case['allowed_conclusions'].append('합성 사례 설명')
        case['recipe']['weekly_plan'].reverse()
    sealed['cases'] += extras
    sealed['budget']['max_calls'] = 6
    reseal(sealed)

    # Establish equality at the actual provider boundary, independently of preflight.
    inputs = []
    for row in sealed['cases']:
        capture = SyntheticTransport()
        asyncio.run(evaluate_fixture(sealed['id'] + '/' + row['id'], capture, mode='gemma'))
        inputs.append(evaluation.encoded(capture.requests[0]))
    assert len(set(inputs)) == 3
    async def forbidden(*args, **kwargs):
        pytest.fail('external transport must remain untouched')
    monkeypatch.setattr(CloudflareTransport, 'complete', forbidden)
    with pytest.raises(ValueError, match='duplicat.*permuted'):
        asyncio.run(evaluation.run_live(sealed['id'], used_today=0, state_dir=tmp_path/'results'))
    assert not (tmp_path/'results').exists()


def test_r03_renamed_development_case_rejected(sealed, offline_rehearsal):
    # "unknown" has no records and no weekly plan; case ID and grader rubric vary.
    row = next(c for c in sealed['cases'] if c['recipe']['goal'] == 'hypertrophy')
    row['id'] = 'renamed'
    row['recipe'].update(sessions=[], weekly_plan=[], priority='balanced')
    with pytest.raises(ValueError, match='duplicat.*renamed'):
        evaluation.preflight(sealed, 0, 'a'*32)


def test_r03_digest_matches_runtime_preserves_order_goal_and_history():
    class Capture(SyntheticTransport):
        async def complete(self, body, timeout):
            self.digest = hashlib.sha256(evaluation.encoded(body)).hexdigest()
            return await super().complete(body, timeout)
    capture = Capture()
    asyncio.run(evaluate_fixture('priority', capture, mode='gemma'))
    fingerprint = getattr(evaluation, 'prompt_fingerprint', None)
    assert callable(fingerprint), 'R03: fingerprint of the final, production-built provider body'
    snapshot, profile = _fixture('priority')
    assert fingerprint(snapshot, profile) == capture.digest == fingerprint(deepcopy(snapshot), deepcopy(profile))
    assert len({fingerprint(snapshot, {**profile, 'goal': goal}) for goal in registry.GOALS}) == 3
    assert fingerprint(snapshot, {**profile, 'priority': 'legs'}) != capture.digest
    newer = deepcopy(snapshot)
    newer['records'][0]['record']['reps'][0] -= 1
    assert fingerprint(newer, profile) != capture.digest
    other = deepcopy(snapshot)
    selected = next(r for r in other['routines'] if r['id'] == snapshot['routine'])
    selected['exercises'].reverse()
    assert fingerprint(other, profile) != capture.digest


def note(reason, uncertainty, fact, study):
    return {'reason': reason, 'uncertainty': uncertainty, 'facts': [fact], 'science': [study]}


def packet_for(payload):
    return evaluation.public_answer(asyncio.run(evaluate_fixture(
        'priority', SyntheticTransport(payload), mode='gemma')))


def test_r04_item_uncertainty_reasons_and_individual_citations_survive_blinding():
    patch = rest()
    fact = patch['facts'][0]
    payload = reply(patch)
    for i, field in enumerate(('keep', 'directions', 'defer')):
        payload[field] = [note(f'근거 요약 {i}', f'한계 {i}', fact, 'SCI-REST-2024')]
    result = packet_for(payload)
    different = deepcopy(payload)
    different['keep'][0]['uncertainty'] = '다른 해석도 가능합니다.'
    assert result != packet_for(different), 'R04: opposite qualifications must remain distinguishable'
    different['keep'][0]['reason'] = '같은 변경을 지지하는 별도의 이유'
    assert packet_for(different)['keep'][0]['reason'] == different['keep'][0]['reason']
    for i, group in enumerate(('keep', 'advice', 'uncertain')):
        row = next(row for row in result[group] if row['reason'] == f'근거 요약 {i}')
        assert row['uncertainty'] == f'한계 {i}'
        assert row['evidence_ids'] == ['t2-rest'] and row['science_ids'] == ['SCI-REST-2024']
    record = next(r for r in result['facts'] if r['id'] == 't2-rest')
    assert (record['value'], record['unit']) == (150, 's')
    paper = next(p for p in result['science'] if p['evidence_id'] == 'SCI-REST-2024')
    assert paper['finding'] and paper['limitations']
    assert not any(label in evaluation.encoded(result).decode()
                   for label in ('"source"', 'gemma_mock', 'gemma_live'))


def test_r04_withheld_change_keeps_its_original_and_server_reason_and_dependency():
    missing = {**rest('SCI-ACSM-2026'), 'kind':'sets', 'after':4, 'key':'sets',
               'facts':[{'id':'t2-sets','unit':'sets','value':3}]}
    dependent = {**rest(), 'priority':2, 'requires':['sets']}
    result = packet_for(reply(missing, dependent))
    assert result['changes'] == []
    withheld = result.get('withheld_changes', [])
    assert len(withheld) == 2, 'R04: two proposed edits and their reasons are separately observable'
    parent, child = withheld
    assert parent['reason'] == missing['reason'] and parent['withheld_reason']
    assert (parent['before'], parent['after']) == (3, 4)
    assert child['requires'] == [parent['id']] and child['withheld_reason'] != parent['withheld_reason']


def test_r04_baseline_has_same_shape_and_marks_absent_provenance():
    baseline = evaluation.public_answer(asyncio.run(evaluate_fixture('priority', None, mode='python')))
    assert baseline.keys() == packet_for(reply()).keys()
    row = baseline['changes'][0]
    assert row.get('science_ids', 'absent') is None and row.get('uncertainty', 'absent') is None
    assert row['evidence_ids'] and row['reason']
    assert all(type(x) is dict and x['science_ids'] is None for x in baseline['uncertain'])


def test_r04_integrity_rejection_keeps_only_bounded_precheck_diagnostics(sealed, offline_rehearsal, monkeypatch, tmp_path):
    secret_marker = 'SHOULD-NOT-BE-STORED-RAW'
    change = rest(secret_marker)
    change['reason'] = secret_marker
    change['requires'] = [secret_marker]
    change['facts'][0]['value'] = secret_marker
    async def local_response(self, body, timeout):
        return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(reply(change))}}],
                'usage':{'prompt_tokens':100,'completion_tokens':10}}
    monkeypatch.setattr(CloudflareTransport, 'complete', local_response)
    receipt = asyncio.run(evaluation.run_live(sealed['id'], used_today=0, state_dir=tmp_path/'results'))
    for row in receipt['rows']:
        assert row['status'] == 'validation_error'
        before = row.get('before_validation', {})
        assert before.get('changes'), 'R04: structured, sanitized proposals survive whole-output rejection'
        audit = before['changes'][0]
        assert audit['kind'] == 'rest_seconds' and audit['after'] == 180 and audit['target'] == 't2'
        assert audit['unverified_science'] == 1 and audit['unverified_facts'] == 1
        assert row['after_validation']['accepted'] == 0
    assert not any(secret_marker in path.read_text() for path in (tmp_path/'results').rglob('*.json'))


def test_r04_private_trace_links_each_submitted_change_to_its_disposition(sealed, offline_rehearsal, monkeypatch, tmp_path):
    async def local_response(self, body, timeout):
        dto = json.loads(body['messages'][-1]['content'])
        study = 'SCI-REST-2024' if dto['goal'] == 'hypertrophy' else 'SCI-REST-STRENGTH'
        # Case has one comparable observation. Order can be offered; rest is withheld.
        hold = {**rest(study), 'key':'model_suggested_rest', 'priority':2}
        move = {**rest('SCI-ORDER-2021'), 'key':'model_suggested_order', 'kind':'position',
                'after':1, 'priority':1, 'facts':[{'id':'t2-position','unit':'position','value':2}]}
        return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(reply(hold, move))}}],
                'usage':{'prompt_tokens':100,'completion_tokens':10}}
    monkeypatch.setattr(CloudflareTransport, 'complete', local_response)
    receipt = asyncio.run(evaluation.run_live(sealed['id'], used_today=0, state_dir=tmp_path/'results'))
    for row in receipt['rows']:
        assert row['after_validation']['accepted'] == row['after_validation']['withheld'] == 1
        assert row['before_validation']['changes'][0]['kind'] == 'rest_seconds'
        assert row['after_validation'].get('dispositions') == ['withheld','accepted']
    packet = (tmp_path/'results'/sealed['id']/'grading-packets.json').read_text()
    assert 'model_suggested' not in packet and 'before_validation' not in packet


def test_r04_blind_free_text_keeps_reason_when_author_names_its_engine():
    payload = reply(rest())
    payload['changes'][0]['reason'] = 'Gemma가 제시한 조건부 조정입니다.'
    note_field = note('PYTHON 기준선에서도 확인할 수 있습니다.', '젬마의 확신은 낮습니다.',
                      payload['changes'][0]['facts'][0], 'SCI-REST-2024')
    payload['keep'] = [note_field]
    packet = packet_for(payload)
    assert '조건부 조정' in packet['changes'][0]['reason'] and '확신은 낮습니다' in packet['keep'][0]['uncertainty']
    text = evaluation.encoded(packet).decode().lower()
    assert not any(name in text for name in ('gemma', 'python', '젬마'))
