"""Build provider facts only from the registered synthetic fixture's local analysis."""

from dataclasses import dataclass
from datetime import date

from . import routine_review_metrics as metrics
from .exercise_catalog import lookup_exercise
from .routine_review_science import select_science
from .routines import LIMITS


KINDS = ('sets', 'reps', 'rest_seconds', 'position')
FIELD_UNITS = {'sets': 'sets', 'reps': 'reps', 'rest_seconds': 's', 'position': 'position'}
FIELD_LABELS = {'sets': '세트 수', 'reps': '목표 반복 범위', 'rest_seconds': '계획 휴식', 'position': '계획 순서'}
UNIT_LABELS = {'sets': '세트', 'reps': '회', 's': '초', 'position': '번째',
               'days': '일', 'exercises': '종목', 'sessions': '회 기록',
               'total_reps_per_day': '회 (일별 최고 총반복)',
               'total_reps_per_session': '회 (세션별 총반복)'}


@dataclass
class Projection:
    model: dict
    facts: dict
    targets: dict
    papers: dict
    evidence_text: dict

    def display_axes(self, axes, cited):
        result = []
        for axis in axes:
            added = [{**self.facts[key], 'text': self.evidence_text[key]} for key in self.model['axes'][axis['axis']]['facts']
                     if key in cited]
            result.append({**axis, 'evidence': axis['evidence'] + added,
                           'evidence_ids': axis['evidence_ids'] + [e['id'] for e in added]})
        return result


def _comparison_coverage(rows, source_state):
    if not rows:
        return source_state  # No records, or records excluded before a series could be built.
    comparisons = sum(row['comparison_fact'] is not None for row in rows)
    if comparisons == len(rows):
        return 'comparable'
    if comparisons:
        return 'partial'
    return 'insufficient' if all(row['eligible_observation'] for row in rows) else 'not_comparable'


def has_comparison_for_each_option(equipment):
    return bool(equipment) and all(option['coverage'] == 'comparable' for option in equipment)


def project(snapshot, profile, report):
    """Model sees aliases; the reverse map and UI evidence stay in the server."""
    today = date.fromisoformat(snapshot['today'])
    results = {a['axis']: a for a in report['axes']}
    axes = {key: {'status': a['status'], 'period': 'current_plan',
                  'samples': 0, 'unit': 'exercises', 'comparable': a['status'] == 'ok',
                  'facts': []} for key, a in results.items()}
    values = {k: a['metrics'] for k, a in results.items()}
    facts, targets, evidence_text = {}, {}, {}
    wire_targets = []
    daily=any('session_group' in r for r in snapshot['records'])
    evidence={}

    def fact(axis, key, value, unit, origin, *, basis='workout_records', target=None, caption, display=None):
        item = {'id': key, 'axis': axis, 'origin': origin, 'basis': basis, 'value': value, 'unit': unit}
        if target:
            item['target'] = target
        facts[key] = item
        axes[axis]['facts'].append(key)
        if display is None:
            display = ', '.join(map(str, value)) if type(value) is list else str(value)
        evidence_text[key] = f"{caption} · {display} {UNIT_LABELS.get(unit, '')}".strip()

    def days_ago(value):
        return (today - date.fromisoformat(value)).days

    weekly_plan = profile.get('weekly_plan')
    composition_scope = 'weekly_plan' if weekly_plan else 'saved_routines'
    config = values['composition']
    axes['composition']['samples'] = config['total']
    for field in ('mapped', 'total'):
        fact('composition', f'composition-{field}', config[field], 'exercises', 'derived', basis=composition_scope,
             caption='주동근 분류 완료 종목 수' if field == 'mapped' else '범위 내 전체 종목 수')
    axes['composition']['patterns'] = config['patterns']
    axes['composition']['scope'] = composition_scope
    record_aggregate = {'origin': 'derived', 'basis': 'workout_records'}
    plan_aggregate = {'origin': 'derived', 'basis': 'weekly_plan'}
    axes['composition']['origins'] = {'patterns': {'origin': 'derived', 'basis': composition_scope}}
    axes['frequency']['origins'] = {'by_muscle': record_aggregate, 'planned_sessions': plan_aggregate}
    axes['volume']['origins'] = {'planned_weekly': plan_aggregate, 'selected_routine_sessions': plan_aggregate}
    planned_sessions = weekly_plan.count(snapshot['routine']) if weekly_plan else None
    axes['volume']['selected_routine_sessions'] = planned_sessions
    period_labels = {'previous': '이전 완료 4주', 'recent': '최근 완료 4주', 'current_week': '진행 중인 주'}
    for axis in ('volume', 'frequency', 'balance'):
        axes[axis].update(period='relative_days_before_today',
                          samples=values['frequency']['recent']['recorded_days'], unit='recorded_days')
    windows = {}
    for window, label in period_labels.items():
        volume = values['volume'][window]
        freq = values['frequency'][window]
        windows[window] = [days_ago(volume['start']), days_ago(volume['end'])]
        fact('frequency', f'frequency-{window}-days', freq['recorded_days'], 'days',
             'derived', caption=f'{label} · 운동한 날짜 수')
        for muscle, title in metrics.MUSCLES.items():
            for field, name, suffix in [('direct_sets', '직접', 'direct'), ('assisting_sets', '보조', 'assisting')]:
                if volume[field][muscle] or (window == 'recent' and suffix == 'direct'):
                    fact('volume', f'volume-{window}-{muscle}-{suffix}', volume[field][muscle],
                         'sets', 'derived', caption=f'{label} · {title} {name} 세트')
        axes['frequency'].setdefault('by_muscle', {})[window] = {
            k: freq[k] for k in ('days_by_muscle', 'direct_days_by_muscle', 'intervals_days')}
    axes['volume']['week_ranges'] = axes['frequency']['week_ranges'] = windows
    axes['volume']['planned_weekly'] = values['volume']['planned_weekly']
    axes['frequency']['planned_sessions'] = values['frequency']['planned_sessions_by_muscle']
    fact('balance', 'balance-recent-direct', values['balance']['observed_direct_sets'], 'sets',
         'derived', caption='최근 완료 4주 · 전체 직접 세트')
    series = values['progression']['series']
    if daily:
        # Legacy results remain visible, but cannot count as verified workout days.
        series = [s for s in series if s.get('daily')]
    coverage = values['progression']['coverage']
    valid_signals = set()
    eligible_samples = 0
    exercises = next(r['exercises'] for r in snapshot['routines'] if r['id'] == snapshot['routine'])
    axes['targets']['samples'] = len(exercises)
    for number, ex in enumerate(exercises, 1):
        alias = f't{number}'
        metadata = lookup_exercise(ex['name'])
        evidence[alias]=[]
        before = {'sets': ex['sets'], 'reps': [ex['reps_min'], ex['reps_max']],
                  'rest_seconds': ex['rest_seconds'], 'position': number}
        equipment = []
        for index, option in enumerate(ex.get('equipment_options') or [{'id': None}], 1):
            equip = f'{alias}-e{index}'
            state = next(c['status'] for c in coverage if c['exercise'] == ex['name']
                         and c['equipment_id'] == option['id'])
            rows = []
            for i, s in enumerate((s for s in series if s['exercise'] == ex['name'] and
                                   s['equipment_id'] == option['id']), 1):
                segment = f'{equip}-s{i}'
                for suffix, field, unit, origin, label in [
                    ('status', 'status', 'trend', 'derived', '수행 추세'),
                    ('samples', 'comparable_samples', 'days' if daily else 'sessions', 'derived', '같은 조건 표본'),
                    ('reps', 'last_reps', 'reps', 'observed', '일별 최고 수행의 세트별 반복' if daily else '최근 세트별 반복'),
                    ('load', 'last_load', 'load_display', 'observed', '최근 중량'),
                ]:
                    if suffix == 'load' and s['kind'] == 'unweighted':
                        continue
                    fact('progression', f'{segment}-{suffix}', s[field], unit, origin, target=alias,
                         caption=f"{ex['name']} · {s['equipment'] or '기본'} · {s['last_date']} · {label}",
                         display=s['label'] if suffix == 'status' else None)
                totals = s['recent_segment_totals']
                if daily:
                    key=segment+'-days'
                    n=s['comparable_samples']
                    fact('progression',key,n,'days','derived',target=alias,caption=ex['name']+' · 비교 운동일')
                    decline=n>=6 and s['status']=='down' and s['unit_class']!='unspecified'
                    data=dict(fact=key,days=n,observations=s['observations'],decline=decline,equipment=equip,
                              comparable=n>=2,trend_eligible=n>=6)
                    if n>=6:data['trend']=totals
                    else:totals=totals[-2:]
                    evidence[alias].append(data)
                assessed = s['status'] in ('up', 'down', 'hold', 'stall')
                eligible = (s['kind'] in ('weighted', 'bodyweight') and s['unit_class'] != 'unspecified'
                            and (assessed or s['status'] in ('adapting', 'collecting', 'weight_up')))
                if eligible:
                    valid_signals.add(s['status'])
                    eligible_samples += s['comparable_samples']
                comparison_id = None
                if eligible and len(totals) >= 2:
                    # Keep the same samples as progress for a classified trend. A pair
                    # is two actual observations and does not by itself establish a trend.
                    sample = totals[-4:] if assessed and len(totals) < 6 else totals
                    comparison_id = f'{segment}-comparison'
                    fact('progression', comparison_id, sample,
                         'total_reps_per_day' if daily else 'total_reps_per_session', 'derived', target=alias,
                         caption=f"{ex['name']} · 같은 중량·목표 세트 비교 구간의 {'일별 최고' if daily else '세션별'} 총반복")
                rows.append({'id': segment, 'unit_class': s['unit_class'], 'kind': s['kind'],
                             'eligible_observation': eligible, 'comparison_fact': comparison_id,
                             'trend_assessed': comparison_id is not None and assessed,
                             'window_days_ago': [days_ago(s['window_start']), days_ago(s['last_date'])],
                             'routine_version_known': s['version_known']})
            equipment.append({'id': equip, 'coverage': _comparison_coverage(rows, state), 'series': rows})
        for kind, old in before.items():
            key = 'rest' if kind == 'rest_seconds' else kind
            fact('targets', f'{alias}-{key}', old, FIELD_UNITS[kind], 'planned', basis='routine_targets', target=alias,
                 caption=f"{ex['name']} · {FIELD_LABELS[kind]}")
        wire_targets.append({'id': alias, 'base_version': snapshot['base_version'], **before,
                             'primary': metadata.primary, 'assisting': list(metadata.assisting),
                             'movement': metadata.pattern, 'equipment_type': metadata.equipment_type,
                             'equipment': equipment})
        targets[alias] = {'name': ex['name'], 'before': before, 'equipment': equipment, 'muscle': metadata.primary,
                          'planned_sessions': planned_sessions}
    options = [eq for t in wire_targets for eq in t['equipment']]
    comparable = any(eq['coverage'] in ('comparable', 'partial') for eq in options)
    comparable_targets = sum(has_comparison_for_each_option(t['equipment']) for t in wire_targets)
    complete = bool(wire_targets) and comparable_targets == len(wire_targets)
    axes['targets'].update(
        comparable=bool(comparable_targets),
        status='ok' if complete else 'partial' if comparable_targets else 'insufficient',
        origins={'comparable': record_aggregate, 'status': record_aggregate},
    )
    axes['progression'].update(
        period='relative_to_last_session', unit='within_segment_sessions',
        samples=sum(s['comparable_samples'] for s in series), eligible_samples=eligible_samples,
        signals=sorted(valid_signals), comparable=comparable,
        status='ok' if complete else 'partial' if comparable else 'insufficient',
        assessed_trend_series=sum(row['trend_assessed'] for eq in options for row in eq['series']),
        origins={key: record_aggregate for key in ('signals', 'samples', 'eligible_samples',
                                                    'comparable', 'status', 'assessed_trend_series')},
    )
    limits = {kind: list(LIMITS[kind]) for kind in KINDS if kind != 'position'}
    limits['position'] = [1, len(exercises)]
    selected = select_science(profile['goal'], axes, KINDS, targets=wire_targets)
    papers = {p['evidence_id']: p for p in selected}
    # Send the research and its limits once. The server resolves the complete
    # bibliographic record for each cited ID in both the UI and grading packet.
    context_fields = ('evidence_id', 'title', 'year', 'study_type', 'population', 'finding', 'applicability',
                      'limitations', 'knowledge_version', 'kinds')
    wire_science = [{k: paper[k] for k in context_fields} if 'selection_context' in paper else paper
                    for paper in selected]
    missing = {'actual_rest': True, 'actual_sequence': True, 'weekly_plan': not profile.get('weekly_plan'),
               'units_or_history': not complete}
    model = {'goal': profile['goal'], 'priority': profile['priority'], 'axes': axes,
             'targets': wire_targets, 'facts': list(facts.values()), 'limits': limits,
             'science': wire_science, 'missing': missing}
    if daily:
        model['daily_evidence']=evidence
        model['reason_codes']=['decline','priority']
        axes['progression']['unit']='comparable_days'
    return Projection(model, facts, targets, papers, evidence_text)
