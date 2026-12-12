"""Validate model-created suggestions against this one server projection."""
import re
from graphlib import CycleError, TopologicalSorter

from .agent_provider import strict_json
from .routine_review_ai04_projection import KINDS, has_comparison_for_each_option
from .routine_review_science import change_research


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
    if 'daily_evidence' in projection.model:
        require(target and row['reason'] in ('decline','priority') and row['uncertainty']=='','invalid_evidence')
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


def volume_context(target, kind, after, projection, checked):
    """Single proposed edit. Four-week recorded totals and a weekly plan have separate units."""
    muscle = target['muscle']
    volumes = {}
    for period in ('previous', 'recent'):
        days = projection.facts[f'frequency-{period}-days']['value']
        evidence_id = f'volume-{period}-{muscle}-direct'
        entry = projection.facts.get(evidence_id)
        # Missing historical coverage cannot establish a zero-dose baseline.
        volumes[period] = entry['value'] if entry and days else None
        if volumes[period] is not None:
            checked['server_evidence_ids'].append(evidence_id)
    checked['observed_four_week_direct_sets'] = volumes
    if volumes['recent'] is None:
        checked['warnings'].append('최근 완료 4주 직접 세트의 관찰 근거가 부족해 진행 중인 주의 기록만 사용합니다.')

    sessions = target['planned_sessions']
    plan = projection.model['axes']['volume']['planned_weekly']
    checked['weekly_direct_sets'] = None
    if sessions is None or plan is None:
        checked['warnings'].append('주간 계획이 없어 이 변경의 부위별 주당 직접 세트를 계산할 수 없습니다.')
        return
    before = plan['direct_sets'][muscle]
    extra_sets = after - target['before']['sets'] if kind == 'sets' else 0
    estimate = before + sessions * extra_sets
    checked['weekly_direct_sets'] = {'before': before, 'after': estimate, 'muscle': muscle,
                                     'routine_sessions': sessions, 'scope': 'this_change_only'}
    if not sessions:
        checked['warnings'].append('선택한 루틴은 입력된 주간 계획에 없어 계획상 주당 직접 세트 변화가 없습니다.')
    if estimate > before and volumes['recent'] is not None and estimate * 4 > volumes['recent']:
        checked['warnings'].append(
            f"이 변경만 적용하면 해당 부위의 계획은 주당 직접 {before}→{estimate}세트입니다. "
            f"최근 완료 4주에 기록된 직접 {volumes['recent']}세트의 주평균을 넘습니다. "
            "기록 누락과 수행·회복 반응을 함께 확인하세요.")
    if kind == 'reps':
        checked['warnings'].append('계획 반복 범위 조정으로 실제 달성 반복수나 주당 직접 세트 수가 늘었다고 판단할 수 없습니다.')


def check_performance(equipment, checked, *, required_citations=None):
    """Check the same server-owned comparison pairs that were sent to the model."""
    if not has_comparison_for_each_option(equipment):
        return '관련 기구별로 같은 단위·중량·목표 세트에서 비교할 수행 기록이 부족합니다.'
    for option in equipment:
        for series in option['series']:
            comparison = series['comparison_fact']
            # Volume increases also need the model to cite each relevant series.
            if required_citations is not None and required_citations.isdisjoint(
                    (comparison, series['id'] + '-samples', series['id'] + '-reps')):
                return '변경 대상의 각 기구에 대해 같은 조건의 실제 수행 근거를 인용해야 합니다.'
            checked['server_evidence_ids'].append(comparison)
            if not series['trend_assessed']:
                limit = '현재 중량에서 관찰된 수행을 비교할 수 있으나 장기 추세 또는 수행 하락을 단정할 수 없습니다.'
                if limit not in checked['warnings']:
                    checked['warnings'].append(limit)
    return None


def assess_change(target, kind, after, refs, projection):
    before = target['before'][kind]
    goal = projection.model['goal']
    papers = [projection.papers[key] for key in refs['science_ids']]
    matches = [(card, change_research(card, goal, kind, before=before, after=after)) for card in papers]
    direct = any(match == 'direct' for _, match in matches)
    indirect = [card for card, match in matches if match == 'indirect']
    checked = {'status': 'pass', 'policy_version': 'ai04.policy.3', 'server_evidence_ids': [],
               'research_support': 'direct' if direct else 'indirect' if indirect else None,
               'research_by_id': {card['evidence_id']: level or 'context_only' for card, level in matches},
               'warnings': []}
    reason = None
    if not direct and not indirect:
        reason = '인용한 연구에서 이 목표·변경 종류·방향에 적용할 근거를 찾을 수 없습니다.'
    else:
        checked['warnings'].extend(card['transfer_limitations'][goal] for card in indirect)
        for card, level in matches:
            if not level:
                checked['warnings'].append(f"‘{card['title']}’은 이 변경에 대한 연구 근거로 사용할 수 없습니다.")
    increases = ((kind == 'sets' and after > before) or
                 (kind == 'reps' and any(new > old for new, old in zip(after, before))))
    if not reason and increases:
        muscle = target['muscle']
        cited_recorded_volume = any(
            f'volume-{period}-{muscle}-direct' in refs['evidence_ids']
            and projection.facts[f'frequency-{period}-days']['value'] > 0
            for period in ('recent', 'current_week'))
        if not muscle or not cited_recorded_volume:
            reason = '운동량을 늘리려면 운동일이 실제 기록된 기간의 해당 부위 직접 세트 근거가 필요합니다.'
        elif not any(match and 'volume' in card['topics'] for card, match in matches):
            reason = '운동량을 늘리려면 이 변경에 적용되는 운동량 연구를 인용해야 합니다.'
        else:
            reason = check_performance(target['equipment'], checked, required_citations=set(refs['evidence_ids']))
            if not reason:
                volume_context(target, kind, after, projection, checked)
    elif not reason and kind == 'position':
        if not target['muscle']:
            reason = '분류되지 않은 운동의 배치 근거를 먼저 확인해야 합니다.'
    elif not reason:
        reason = check_performance(target['equipment'], checked)
    if kind == 'rest_seconds' and not reason:
        checked['warnings'].append('인용 연구는 휴식 조정의 배경입니다. 제안한 초 단위 값은 개인의 최적 휴식으로 검증되지 않았습니다.')
    checked['status'] = 'defer' if reason else 'caution' if checked['warnings'] else 'pass'
    return checked, reason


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
        candidates[key]['validation'], reason = assess_change(target, kind, after, refs, projection)
        if 'daily_evidence' in projection.model:
            scope=projection.model['daily_evidence'][target_id]
            covered={g['equipment'] for g in scope}=={o['id'] for o in target['equipment']}
            if row['reason']=='decline':
                valid=covered and bool(scope) and all(g['decline'] and g['fact'] in refs['evidence_ids'] for g in scope)
                valid=valid and kind=='rest_seconds' and after==before+15 and target_id+'-rest' in refs['evidence_ids']
                candidates[key]['reason']='동일 조건의 운동일별 수행 하락을 확인했습니다.'
            else:
                valid=kind=='position' and after<before and target['muscle']==projection.model['priority'] and target_id+'-position' in refs['evidence_ids']
                candidates[key]['reason']='우선 부위의 운동을 앞에 배치합니다.'
            if not valid:
                reason='비교 가능한 운동일이나 변경 근거가 부족합니다.'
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
            c['validation']['status'] = 'defer'
            findings['defer'].append({'reason': withheld[key], 'uncertainty': c['uncertainty'],
                                      'evidence_ids': c['evidence_ids'], 'science_ids': c['science_ids']})
    selected = sorted((c for k, c in candidates.items() if k not in withheld), key=lambda c: c['priority'])
    displayed = selected + [item for group in findings.values() for item in group]
    cited_facts_by_server = {key for c in candidates.values() for key in c['validation']['server_evidence_ids']}
    cited_studies = {key for row in displayed for key in row['science_ids']}
    cited_facts = {key for row in displayed for key in row['evidence_ids']}
    if selected:
        status = 'recommended'
    elif withheld or (not findings['keep'] and not findings['directions'] and
                      (findings['defer'] or not projection.model['axes']['progression']['samples'])):
        status = 'insufficient_data'
    else:
        status = 'no_change'
    return status, {**report, 'axes': projection.display_axes(report['axes'], cited_facts | cited_facts_by_server),
                    'candidates': selected, 'findings': findings,
                    'withheld_changes': [{**c, 'withheld_reason': withheld[k]}
                                         for k, c in candidates.items() if k in withheld],
                    'keep': [n['reason'] for n in findings['keep']],
                    'advice': [n['reason'] for n in findings['directions']],
                    'uncertain': report['uncertain'] + [n['reason'] for n in findings['defer']],
                    'science_evidence': [p for key, p in projection.papers.items() if key in cited_studies]}
