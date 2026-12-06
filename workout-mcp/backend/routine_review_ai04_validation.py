"""Validate model-created suggestions against this one server projection."""
import re
from graphlib import CycleError, TopologicalSorter

from .agent_provider import strict_json
from .routine_review_ai04_projection import KINDS


class InvalidRecommendation(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def require(condition, code='invalid_schema'):
    if not condition:
        raise InvalidRecommendation(code)


def exact_fields(value, names):
    require(type(value) is dict and value.keys() == set(names.split()))


def identifiers(value, *, nonempty=False):
    require(type(value) is list and (not nonempty or value))
    require(all(type(key) is str and key for key in value) and len(value) == len(set(value)))
    return value


def text_field(value, *, allow_empty=False):
    require(type(value) is str and len(value) <= 1000 and (allow_empty or value.strip()))
    return value.strip()


def same_value(observed, supplied):
    if type(observed) is not type(supplied):
        return False
    if isinstance(observed, list):
        return len(observed) == len(supplied) and all(same_value(a, b) for a, b in zip(observed, supplied))
    return observed == supplied


def citations(row, projection, *, target=None, required=True):
    references = row['facts']
    require(type(references) is list and (not required or references), 'invalid_evidence')
    evidence = []
    for ref in references:
        exact_fields(ref, 'id value unit')
        key = ref['id']
        require(type(key) is str and key in projection.facts and key not in evidence, 'invalid_evidence')
        fact = projection.facts[key]
        require(fact['unit'] == ref['unit'] and same_value(fact['value'], ref['value']), 'invalid_evidence')
        require(not target or not fact.get('target') or fact['target'] == target, 'invalid_evidence')
        evidence.append(key)
    if target:
        require(any(projection.facts[k].get('target') == target for k in evidence), 'invalid_evidence')
    studies = identifiers(row['science'], nonempty=required)
    require(set(studies) <= projection.papers.keys(), 'invalid_evidence')
    return {'reason': text_field(row['reason']), 'uncertainty': text_field(row['uncertainty'], allow_empty=True),
            'evidence_ids': evidence, 'science_ids': studies}


def parse_completion(output):
    try:
        choices = output['choices']
        require(type(choices) is list and len(choices) == 1)
        choice = choices[0]
        if choice.get('finish_reason') == 'length':
            raise InvalidRecommendation('model_truncated')
        require(choice.get('finish_reason') == 'stop')
        message = choice['message']
        require(type(message) is dict and not message.get('tool_calls') and not message.get('function_call'))
        require(message.get('role', 'assistant') == 'assistant')
        content = message['content']
        require(type(content) is str)
        try:
            result = strict_json(content)
        except (ValueError, RecursionError):
            raise InvalidRecommendation('invalid_json') from None
        exact_fields(result, 'keep directions defer changes')
        require(all(type(section) is list for section in result.values()))
        return result
    except (KeyError, TypeError, AttributeError):
        raise InvalidRecommendation('invalid_schema') from None


def proposed_value(kind, value, projection):
    low, high = projection.model['limits'][kind]
    if kind == 'reps':
        require(type(value) is list and len(value) == 2, 'invalid_change')
        require(all(type(rep) is int for rep in value) and low <= value[0] <= value[1] <= high,
                'invalid_change')
    else:
        require(type(value) is int and low <= value <= high, 'invalid_change')
    return value


def insufficient_reason(target, kind, after, refs, projection):
    # Clinical quality is graded separately. Only identifiable missing prerequisites
    # withhold a structurally valid change from the selectable set.
    if kind == 'position':
        if not target['muscle']:
            return '분류되지 않은 운동의 배치 근거를 먼저 확인해야 합니다.'
        return None
    tracks = target['tracks']
    if any(status != 'comparable' or not segments for status, segments in tracks):
        return '관련 기구별로 비교할 수 있는 수행 기록이 부족합니다.'
    before = target['before'][kind]
    increases_volume = (kind == 'sets' and after > before or
                        kind == 'reps' and any(new > old for new, old in zip(after, before)))
    if increases_volume:
        evidence = set(refs['evidence_ids'])
        all_segments = [s for _, series in tracks for s in series]
        if not all(any(key.startswith(s + '-') for key in evidence) for s in all_segments):
            return '운동량을 늘리려면 같은 기구와 조건에서 관찰한 수행 근거가 필요합니다.'
        muscle = target['muscle']
        if (f'volume-recent-{muscle}-direct' not in evidence or
                not any('volume' in projection.papers[p]['axes'] for p in refs['science_ids'])):
            return '운동량을 늘리려면 해당 부위의 관찰된 직접 세트와 관련 연구 근거가 필요합니다.'
    return None


def resolve(output, projection, report):
    result = parse_completion(output)
    findings = {}
    for section in ('keep', 'directions', 'defer'):
        findings[section] = []
        for note in result[section]:
            exact_fields(note, 'reason uncertainty facts science')
            findings[section].append(citations(note, projection, required=section != 'defer'))

    candidates, dependencies, withheld, priorities, fields = {}, {}, {}, set(), set()
    for row in result['changes']:
        exact_fields(row, 'key target kind after priority facts science reason uncertainty requires')
        key, target_id, kind, priority = (row[k] for k in ('key', 'target', 'kind', 'priority'))
        require(type(key) is str and re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]{0,47}', key)
                and key not in candidates, 'invalid_change')
        require(type(target_id) is str and target_id in projection.targets and kind in KINDS, 'invalid_change')
        require(type(priority) is int and priority > 0 and priority not in priorities, 'invalid_change')
        # The existing service accepts at most one order mutation per selected routine.
        field = (None if kind == 'position' else target_id, kind)
        require(field not in fields, 'invalid_change')
        fields.add(field)
        priorities.add(priority)
        target = projection.targets[target_id]
        before = target['before'][kind]
        after = proposed_value(kind, row['after'], projection)
        require(before != after, 'invalid_change')
        refs = citations(row, projection, target=target_id)
        dependencies[key] = identifiers(row['requires'])
        candidates[key] = {'id': key, 'kind': kind, 'exercise': target['name'], 'before': before,
                           'after': after, 'priority': priority, 'requires': dependencies[key], **refs}
        reason = insufficient_reason(target, kind, after, refs, projection)
        if reason:
            withheld[key] = reason

    require(all(set(deps) <= candidates.keys() for deps in dependencies.values()), 'invalid_dependency')
    try:
        order = tuple(TopologicalSorter(dependencies).static_order())
    except CycleError:
        raise InvalidRecommendation('invalid_dependency') from None
    for key in order:
        if any(parent in withheld for parent in dependencies[key]):
            withheld[key] = '이 변경에 필요한 선행 변경의 근거가 부족합니다.'
        if key in withheld:
            c = candidates[key]
            findings['defer'].append({'reason': withheld[key], 'uncertainty': c['uncertainty'],
                                      'evidence_ids': c['evidence_ids'], 'science_ids': c['science_ids']})
    selected = sorted((c for k, c in candidates.items() if k not in withheld), key=lambda c: c['priority'])
    displayed = selected + [item for group in findings.values() for item in group]
    cited_studies = {key for row in displayed for key in row['science_ids']}
    cited_facts = {key for row in displayed for key in row['evidence_ids']}
    if selected:
        status = 'recommended'
    elif withheld or (not findings['keep'] and not findings['directions'] and
                      (findings['defer'] or not projection.model['axes']['progression']['samples'])):
        status = 'insufficient_data'
    else:
        status = 'no_change'
    return status, {**report, 'axes': projection.display_axes(report['axes'], cited_facts),
                    'candidates': selected, 'findings': findings,
                    'keep': [n['reason'] for n in findings['keep']],
                    'advice': [n['reason'] for n in findings['directions']],
                    'uncertain': report['uncertain'] + [n['reason'] for n in findings['defer']],
                    'science_evidence': [p for key, p in projection.papers.items() if key in cited_studies]}
