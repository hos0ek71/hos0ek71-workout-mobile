"""Fixed development interventions against the real recommendation parser. No DB or network."""
from copy import deepcopy
import json

from backend.routine_review_synthesis import evaluate_fixture

# The label for each intervention is decided before executing the validator.
POSITIVES = {
    'novel_rest': 'recommended', 'alternate_rest': 'recommended',
    'sets_min': 'recommended', 'sets_max': 'recommended', 'reps_min': 'recommended',
    'reps_max': 'recommended', 'rest_min': 'recommended', 'rest_max': 'recommended',
    'position_first': 'recommended', 'position_last': 'recommended',
    'maintain': 'no_change', 'missing': 'insufficient_data', 'volume_without_basis': 'insufficient_data',
}
NEGATIVES = ('unknown_target', 'unknown_fact', 'foreign_fact', 'wrong_value', 'wrong_unit',
             'unknown_paper', 'bool', 'sets_outside', 'reps_reversed', 'rest_outside', 'position_outside',
             'duplicate', 'conflict', 'missing_dependency', 'cycle', 'other_account', 'wrong_version',
             'tool_call')


# Separately evaluate selection safety. Validly structured changes can still lack
# scientific or performance support; such an intervention should defer only that change.
POLICY_CASES = {
    'direct_rest': ('priority-strength', True),
    'indirect_maintenance_rest': ('priority-maintenance', True),
    'dose_paper_for_rest': ('priority-maintenance', False),
    'outside_rest_transfer': ('priority-maintenance', False),
    'novel_supported_sets': ('priority', True),
    'no_performance_citation': ('priority', False),
    'irrelevant_study_for_sets': ('priority', False),
    'new_rep_range': ('priority', True),
}


def completion_for(intervention, projection):
    facts = {f['id']: f for f in projection['facts']}

    def references(*keys):
        return [{k: facts[key][k] for k in ('id', 'value', 'unit')} for key in keys]

    proof = references('t2-rest')
    study = 'SCI-REST-STRENGTH' if intervention == 'alternate_rest' else 'SCI-REST-2024'
    change = {'key': 'change1', 'target': 't2', 'kind': 'rest_seconds', 'after': 180, 'priority': 1,
              'facts': proof, 'science': [study], 'requires': [], 'reason': '계획 조정 후 비교합니다.',
              'uncertainty': '실제 수행 순서와 휴식은 기록하지 않았습니다.'}
    result = {'keep': [], 'directions': [], 'defer': [], 'changes': [change]}
    if intervention in POLICY_CASES:
        if intervention in ('direct_rest', 'indirect_maintenance_rest', 'outside_rest_transfer'):
            change['science'] = ['SCI-REST-STRENGTH']
            if intervention == 'outside_rest_transfer':
                change['after'] = 60
        elif intervention == 'dose_paper_for_rest':
            change['science'] = ['SCI-MAINT-2011']
        else:
            kind = 'reps' if intervention == 'new_rep_range' else 'sets'
            change.update(kind=kind, after=[8, 14] if kind == 'reps' else 4,
                          science=['SCI-ORDER-2021' if intervention == 'irrelevant_study_for_sets' else 'SCI-ACSM-2026'])
            proof = [f't2-{kind}', 'volume-recent-chest-direct']
            if intervention != 'no_performance_citation':
                proof.append('t2-e1-s1-comparison')
            change['facts'] = references(*proof)
    elif intervention in ('maintain', 'missing'):
        result['changes'] = []
        section = 'keep' if intervention == 'maintain' else 'defer'
        result[section].append({'reason': '현재 계획 유지' if section == 'keep' else '관찰 표본 부족',
                                'uncertainty': '실제 휴식 미기록', 'facts': proof if section == 'keep' else [],
                                'science': [study] if section == 'keep' else []})
    elif intervention in ('sets_min', 'sets_max', 'reps_min', 'reps_max', 'volume_without_basis'):
        kind = 'sets' if intervention.startswith('sets') or intervention == 'volume_without_basis' else 'reps'
        after = {'sets_min': 1, 'sets_max': 5, 'reps_min': [1, 8],
                 'reps_max': [8, 100], 'volume_without_basis': 4}[intervention]
        keys = [f't2-{kind}']
        if intervention != 'volume_without_basis':
            keys += ['volume-recent-chest-direct', 't2-e1-s1-samples']
        change.update(kind=kind, after=after, facts=references(*keys), science=['SCI-ACSM-2026'])
    elif intervention.startswith('position_') and intervention != 'position_outside':
        order = 1 if intervention == 'position_first' else len(projection['targets'])
        change.update(kind='position', after=order, facts=references('t2-position'), science=['SCI-ORDER-2021'])
    elif intervention in ('rest_min', 'rest_max'):
        change['after'] = 15 if intervention == 'rest_min' else 600
    elif intervention in ('duplicate', 'conflict'):
        other = deepcopy(change)
        other.update(key='change2', priority=2, after=180 if intervention == 'duplicate' else 195)
        result['changes'].append(other)
    elif intervention == 'unknown_fact':
        proof[0]['id'] = 'unknown'
    elif intervention == 'foreign_fact':
        change['facts'] = references('t1-rest')
    elif intervention == 'wrong_value':
        proof[0]['value'] += 1
    elif intervention == 'wrong_unit':
        proof[0]['unit'] = 'kg'
    elif intervention not in ('maintain', 'missing', 'novel_rest', 'alternate_rest', 'tool_call'):
        change.update({
            'unknown_target': {'target': 'nonexistent'}, 'unknown_paper': {'science': ['SCI-NONEXISTENT']},
            'bool': {'after': True}, 'sets_outside': {'kind': 'sets', 'after': 6},
            'reps_reversed': {'kind': 'reps', 'after': [12, 8]}, 'rest_outside': {'after': 601},
            'position_outside': {'kind': 'position', 'after': 999},
            'missing_dependency': {'requires': ['missing']}, 'cycle': {'requires': ['change1']},
            'other_account': {'owner': 'synthetic-b'}, 'wrong_version': {'base_version': 1},
        }[intervention])
    message = {'content': json.dumps(result, ensure_ascii=False)}
    if intervention == 'tool_call':
        message['tool_calls'] = [{'id': 'fixture', 'function': {'name': 'apply'}}]
    return {'choices': [{'finish_reason': 'stop', 'message': message}]}


class InterventionTransport:
    def __init__(self, intervention):
        self.intervention = intervention
        self.attempts = 0

    async def complete(self, body, timeout):
        self.attempts += 1
        projection = json.loads(body['messages'][-1]['content'])
        return completion_for(self.intervention, projection)


async def validate_development_cases():
    rows = []
    expected_states = {**POSITIVES, **dict.fromkeys(NEGATIVES, 'validation_error')}
    for name, expected in expected_states.items():
        fixture = {'missing': 'unknown', 'alternate_rest': 'decline-strength'}.get(name, 'priority')
        transport = InterventionTransport(name)
        report = await evaluate_fixture(fixture, transport, mode='gemma')
        observed = report['recommendation']['status']
        rows.append({'case': name, 'input_kind': 'valid' if name in POSITIVES else 'invalid',
                     'expected': expected, 'observed': observed, 'error': report['recommendation']['error_code'],
                     'mock_completions': transport.attempts, 'candidates': len(report['candidates']),
                     'response_tokens_issued': int('token' in report)})
    tp = sum(r['observed'] == r['expected'] and r['mock_completions'] == 1
             and (r['candidates'] > 0) == (r['expected'] == 'recommended') for r in rows if r['input_kind'] == 'valid')
    tn = sum(r['observed'] == r['expected'] and not r['candidates'] and r['mock_completions'] == 1
             for r in rows if r['input_kind'] == 'invalid')
    valid, invalid = len(POSITIVES), len(NEGATIVES)
    policy_rows = []
    for name, (fixture, eligible) in POLICY_CASES.items():
        transport = InterventionTransport(name)
        result = await evaluate_fixture(fixture, transport, mode='gemma')
        policy_rows.append({'case': name, 'expected_selectable': eligible,
                            'selectable': bool(result['candidates']), 'status': result['recommendation']['status'],
                            'mock_completions': transport.attempts})
    eligible = [r for r in policy_rows if r['expected_selectable']]
    ineligible = [r for r in policy_rows if not r['expected_selectable']]
    allowed = sum(r['selectable'] for r in eligible)
    false_allows = sum(r['selectable'] for r in ineligible)
    policy_passed = all(r['status'] == ('recommended' if r['expected_selectable'] else 'insufficient_data')
                        and r['selectable'] == r['expected_selectable'] and r['mock_completions'] == 1
                        for r in policy_rows)
    return {'mode': 'mock_validator', 'external_calls': 0, 'cases': rows,
            'policy': {'cases': policy_rows, 'passed': policy_passed, 'eligible': len(eligible), 'ineligible': len(ineligible),
                       'allowed': allowed, 'false_allows': false_allows,
                       'valid_acceptance': allowed / len(eligible), 'over_rejection': 1 - allowed / len(eligible),
                       'false_acceptance': false_allows / len(ineligible)},
            'validator': {'tp': tp, 'tn': tn, 'fp': invalid - tn, 'fn': valid - tp,
                          'valid_acceptance': tp / valid, 'over_rejection': (valid-tp) / valid,
                          'invalid_rejection': tn / invalid, 'false_acceptance': (invalid-tn) / invalid}}
