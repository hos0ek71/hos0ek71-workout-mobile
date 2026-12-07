"""AI04-R06. Server aliases for the private experiment receipt, including rejected bundles."""
import asyncio
import itertools
import json

import pytest

from test_ai04_evaluation_gates import offline_rehearsal, sealed
from test_routine_ai04_contract import SyntheticTransport, reply, rest
from backend.agent_provider import CloudflareTransport
from backend.routine_review_synthesis import evaluate_fixture
from dev import ai04_eval as evaluation


def completion(payload):
    content = payload if isinstance(payload, str) else json.dumps(payload)
    return {'choices': [{'finish_reason': 'stop', 'message': {'content': content}}],
            'usage': {'prompt_tokens': 100, 'completion_tokens': 10}}


@pytest.fixture(scope='module')
def model_body():
    transport = SyntheticTransport()
    asyncio.run(evaluate_fixture('priority', transport, mode='gemma'))
    return {'messages': [{'content': json.dumps(transport.requests[0])}]}


def trace(model_body, rows):
    before, _ = evaluation.precheck_summary(completion(reply(*rows)), model_body)
    assert before['structured']
    return before['changes']


def test_r06_empty_and_unreadable_are_distinct(model_body):
    assert trace(model_body, []) == []
    before, keys = evaluation.precheck_summary(completion('not-json'), model_body)
    assert before == {'structured': False, 'error': 'invalid_json', 'changes': []}
    assert keys == []


def test_r06_invalid_references_preserve_only_unambiguous_edges(model_body):
    secret = 'privateMarker'
    rows = [
        {'key': secret+'X', 'requires': []},
        {'key': secret+'X', 'requires': []},
        {'key': secret+'Y', 'requires': [secret+'X', secret+'Missing', {}, None, secret+'Y']},
        {'key': secret+'Z', 'requires': [secret+'Y', secret+'Y']},
        {'requires': []}, {'key': [], 'requires': secret}, {'key': secret+'Q'},
        None,
    ]
    entries = trace(model_body, rows)
    assert secret not in json.dumps(entries)
    assert [row['id'] for row in entries] == [f'change-{i}' for i in range(1, 9)]
    assert [row['requires'] for row in entries] == [[], [], ['change-3'], ['change-3'], [], [], [], []]
    assert [row['dependency_errors'] for row in entries] == [
        {'duplicate_key': 1}, {'duplicate_key': 1},
        {'ambiguous_reference': 1, 'unresolved_reference': 1, 'invalid_reference': 2, 'self_reference': 1},
        {'duplicate_reference': 1}, {'missing_key': 1}, {'invalid_key': 1, 'invalid_requires': 1},
        {'missing_requires': 1}, {'missing_key': 1, 'missing_requires': 1},
    ]


def test_r06_all_three_node_graphs_preserve_edges_and_cycles_under_every_permutation(model_body):
    # All 64 directed loop-free graphs on 3 nodes, in all 6 input orders. No RNG.
    names = ('privateA', 'privateB', 'privateC')
    possible = list(itertools.permutations(names, 2))
    for mask in range(1 << len(possible)):
        edges = {edge for i, edge in enumerate(possible) if mask & (1 << i)}
        for order in itertools.permutations(names):
            rows = [{'key': n, 'requires': sorted(b for a, b in edges if a == n)} for n in order]
            entries = trace(model_body, rows)
            label = {row['id']: name for name, row in zip(order, entries, strict=True)}
            actual = {(name, label[ref]) for name, row in zip(order, entries) for ref in row['requires']}
            assert len(label) == len(order) and actual == edges, (mask, order)
            for name, row in zip(order, entries):
                # A node in this graph can return to itself in exactly two or three edges.
                cyclic = any((name, a) in edges and ((a, name) in edges or
                             ((a, b) in edges and (b, name) in edges)) for a, b in possible)
                assert row['dependency_errors'] == ({'cycle': 1} if cyclic else {}), (mask, order, name)
            assert 'private' not in json.dumps(entries)


def proposals(goal):
    study = 'SCI-REST-2024' if goal == 'hypertrophy' else 'SCI-REST-STRENGTH'
    volume_study = 'SCI-MAINT-2011' if goal == 'maintenance' else 'SCI-ACSM-2026'
    pause = {**rest(study), 'key': 'privateRest'}
    sets = {**rest(volume_study), 'key': 'privateSets', 'kind': 'sets', 'after': 4, 'priority': 2,
            'facts': [{'id': 't2-sets', 'value': 3, 'unit': 'sets'}], 'requires': ['privateRest']}
    reps = {**rest(volume_study), 'key': 'privateReps', 'kind': 'reps', 'after': [8, 11],
            'priority': 3, 'facts': [{'id': 't2-reps', 'value': [8, 12], 'unit': 'reps'}],
            'requires': ['privateRest', 'privateSets']}
    move = {**rest('SCI-ORDER-2021'), 'key': 'privateMove', 'kind': 'position', 'after': 1,
            'priority': 4, 'facts': [{'id': 't2-position', 'value': 2, 'unit': 'position'}]}
    return [pause, sets, reps, move]


def submitted(scenario, goal):
    rows = proposals(goal)
    if scenario == 'unreadable':
        return 'privateMalformed'
    if scenario == 'independent':
        return reply(rows[3])
    if scenario == 'bad_science':
        rows[2]['science'] = ['privateUnknownScience']
    elif scenario == 'bad_fact':
        rows[2]['facts'][0]['value'] = [9, 11]
    elif scenario == 'cycle':
        rows[0]['requires'] = ['privateReps']
    elif scenario == 'duplicate':
        rows[3]['key'] = rows[0]['key']
    elif scenario == 'missing':
        del rows[0]['key']
    elif scenario == 'unresolved':
        rows[1]['requires'] = ['privateAbsent']
    return reply(*rows)


@pytest.mark.parametrize('reverse', [False, True])
@pytest.mark.parametrize('scenario,expected_error', [
    ('independent', None), ('partial', None), ('bad_science', 'invalid_evidence'),
    ('bad_fact', 'invalid_evidence'), ('cycle', 'invalid_dependency'),
    ('duplicate', 'invalid_change'), ('missing', 'invalid_schema'),
    ('unresolved', 'invalid_dependency'), ('unreadable', 'invalid_json'),
])
def test_r06_persisted_trace_matches_actual_validator_and_blind_packet(
        sealed, offline_rehearsal, monkeypatch, tmp_path, scenario, expected_error, reverse):
    def payload(goal):
        value = submitted(scenario, goal)
        if reverse and isinstance(value, dict):
            value['changes'].reverse()
        return value

    async def offline_completion(self, body, timeout):
        goal = json.loads(body['messages'][-1]['content'])['goal']
        return completion(payload(goal))

    monkeypatch.setattr(CloudflareTransport, 'complete', offline_completion)
    base = tmp_path / 'runs'
    asyncio.run(evaluation.run_live(sealed['id'], used_today=0, state_dir=base))
    folder = base / sealed['id']
    receipt = json.loads((folder / 'measurement.json').read_text())
    packets = json.loads((folder / 'grading-packets.json').read_text())
    arm_key = json.loads((folder / 'private-arm-key.json').read_text())
    assert 'private' not in json.dumps(receipt)
    assert 'private' not in json.dumps(packets) and 'dependency_errors' not in json.dumps(packets)
    for row, packet in zip(receipt['rows'], packets, strict=True):
        value = payload(row['goal'])
        # Same input through the validator with no experiment diagnostics.
        direct = asyncio.run(evaluate_fixture(sealed['id'] + '/' + row['id'],
                                              SyntheticTransport(value), mode='gemma'))
        assert row['error_code'] == direct['recommendation']['error_code'] == expected_error
        assert row['status'] == direct['recommendation']['status']
        assert packet[arm_key[row['id']]] == evaluation.public_answer(direct)
        pre, post = row['before_validation'], row['after_validation']
        if scenario == 'unreadable':
            assert not pre['structured'] and not pre['changes'] and not post['dispositions']
            continue
        entries = pre['changes']
        if scenario == 'bad_science':
            pause_index = next(i for i, e in enumerate(entries, 1) if e['kind'] == 'rest_seconds')
            sets = next(e for e in entries if e['kind'] == 'sets')
            assert sets.get('requires') == [f'change-{pause_index}'], 'R06: prerequisites lost after bundle rejection'
        assert [e['id'] for e in entries] == [f'change-{i}' for i in range(1, len(entries) + 1)]
        by_kind = {e['kind']: e for e in entries}
        if scenario in ('bad_science', 'bad_fact', 'partial'):
            assert by_kind['sets']['requires'] == [by_kind['rest_seconds']['id']]
            assert by_kind['reps']['requires'] == [by_kind['rest_seconds']['id'], by_kind['sets']['id']]
        if scenario == 'bad_science':
            assert by_kind['reps']['unverified_science'] == 1
        if scenario == 'unresolved':
            assert by_kind['sets']['dependency_errors'] == {'unresolved_reference': 1}
        if scenario == 'duplicate':
            assert by_kind['sets']['dependency_errors'] == {'ambiguous_reference': 1}
            assert not by_kind['sets']['requires']
        if scenario == 'missing':
            assert by_kind['rest_seconds']['dependency_errors'] == {'missing_key': 1}
        if scenario == 'cycle':
            assert all(by_kind[k]['dependency_errors'] == {'cycle': 1} for k in ('sets', 'reps', 'rest_seconds'))
        if expected_error:
            assert post['accepted'] == post['withheld'] == 0 and not direct['candidates']
            assert post['dispositions'] == ['bundle_rejected'] * len(entries)
        else:
            assert post['accepted'] == 1 and post['withheld'] == len(entries) - 1
            assert post['dispositions'] == [
                'accepted' if entry['kind'] == 'position' else 'withheld' for entry in entries]


def test_r06_two_accepted_changes_keep_the_same_prerequisite_in_both_views(model_body):
    pause, _, _, move = proposals('hypertrophy')
    pause['requires'] = [move['key']]
    value = reply(pause, move)  # Forward reference; display priority also differs.
    report = asyncio.run(evaluate_fixture('priority', SyntheticTransport(value), mode='gemma'))
    assert {c['id'] for c in report['candidates']} == {pause['key'], move['key']}
    before, keys = evaluation.precheck_summary(completion(value), model_body)
    assert evaluation.postcheck_summary(report, keys)['dispositions'] == ['accepted', 'accepted']
    first, second = before['changes']
    assert first['requires'] == [second['id']] and second['requires'] == []
    visible = {c['kind']: c for c in evaluation.public_answer(report)['changes']}
    assert visible['rest_seconds']['requires'] == [visible['position']['id']]


def test_r06_long_chain_two_disjoint_cycles_and_blocked_dependents(model_body):
    # Flat wire data can describe a path deeper than the Python call stack.
    rows = [{'key': str(i), 'requires': [str(i+1)]} for i in range(1100)]
    rows[-1]['requires'] = ['1098']
    rows.extend([{'key': 'x', 'requires': ['y']}, {'key': 'y', 'requires': ['x']}])
    result = trace(model_body, rows)
    assert {i for i, row in enumerate(result) if row['dependency_errors'].get('cycle')} == {
        1098, 1099, 1100, 1101}
    assert result[0]['requires'] == [result[1]['id']]
