"""Reviewed, server-owned synthetic evaluation recipes. Never accept a client data file."""
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from weakref import WeakKeyDictionary

from .routines import default_internal, to_public

# Populated only after the frozen model configuration, independently authored cases,
# and an owner-approved experiment. Repository review pins each manifest's bytes.
DIRECTORY = Path(__file__).with_name('routine_review_holdouts')
GOALS = ('strength', 'hypertrophy', 'maintenance')
PRIORITIES = ('balanced', 'chest', 'shoulders', 'back', 'legs', 'arms', 'core')
_reserved_cases = WeakKeyDictionary()


def _bind_live_case(case, transport):
    """CLI-only handoff, after it has durably reserved the approved worst-case spend."""
    if transport in _reserved_cases or transport.attempted:
        raise ValueError('live transport already used')
    _reserved_cases[transport] = case


def check_live_transport(case, transport):
    if not isinstance(case, str) or _reserved_cases.pop(transport, None) != case:
        raise ValueError('live call requires a matching one-use budget reservation')
    transport.admitted_case = case


def approved_manifest(experiment):
    registry = json.loads((DIRECTORY / 'approved.json').read_bytes())
    digest = registry.get(experiment) if isinstance(experiment, str) else None
    if not digest:
        raise ValueError('unapproved experiment')
    raw = (DIRECTORY / (experiment + '.json')).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('sealed manifest mismatch')
    result = json.loads(raw)
    if result.get('id') != experiment:
        raise ValueError('incorrect experiment identity')
    return result


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('invalid synthetic recipe number')
    return value


def expand_recipe(recipe):
    """Only catalog indices, enums and bounded synthetic set values enter the snapshot."""
    if not isinstance(recipe, dict) or set(recipe) != {'routine', 'goal', 'priority', 'weekly_plan', 'sessions'}:
        raise ValueError('invalid synthetic recipe fields')
    routines = to_public(default_internal())
    plans = {r['id']: r['exercises'] for r in routines if r['exercises']}
    routine, goal, priority = recipe['routine'], recipe['goal'], recipe['priority']
    week, sessions = recipe['weekly_plan'], recipe['sessions']
    if (type(routine) is not str or routine not in plans or goal not in GOALS or priority not in PRIORITIES
            or not isinstance(week, list) or len(week) > 7 or any(type(r) is not str or r not in plans for r in week)
            or not isinstance(sessions, list) or len(sessions) > 128):
        raise ValueError('invalid synthetic context')
    as_of = date(2026, 12, 2)
    records = []
    identities = set()
    for row in sessions:
        if not isinstance(row, list) or len(row) != 6:
            raise ValueError('invalid synthetic session')
        target, days_ago, option, unit, weight, reps = row
        exercise = plans[routine][integer(target, 1, len(plans[routine])) - 1]
        options = exercise.get('equipment_options', [])
        integer(option, 0, len(options))
        if unit not in ('kg', 'lb', 'unspecified') or not isinstance(reps, list) or not 1 <= len(reps) <= 12:
            raise ValueError('invalid synthetic session values')
        weight = integer(weight, 0, 500)
        record = {'weights': [weight] * len(reps), 'reps': [integer(n, 1, 100) for n in reps]}
        if unit != 'unspecified':
            record['unit'] = unit
        day = as_of - timedelta(days=integer(days_ago, 0, 365))
        item = {'routine': routine, 'routine_version': 2, 'exercise': exercise['name'],
                'date': day.isoformat(), 'record': record}
        # Each recipe represents one owner and routine. Match the two workout
        # store keys so distinct payloads cannot count as independent sessions.
        if option:
            item.update(slot_id=exercise['slot_id'], equipment_id=options[option - 1]['id'])
            identity = (day, item['slot_id'], item['equipment_id'])
        else:
            identity = (day, item['exercise'])
        if identity in identities:
            raise ValueError('duplicate synthetic record')
        identities.add(identity)
        records.append(item)
    return ({'routine': routine, 'today': as_of.isoformat(), 'base_version': 2,
             'routines': routines, 'records': records},
            {'goal': goal, 'priority': priority, 'weekly_plan': list(week)})


def resolve_registered(case):
    if isinstance(case, str) and case.count('/') == 1:
        experiment, case_id = case.split('/')
        try:
            manifest = approved_manifest(experiment)
        except ValueError as error:
            if str(error) != 'unapproved experiment':
                raise
        else:
            for row in manifest['cases']:
                if row['id'] == case_id:
                    return expand_recipe(row['recipe'])
    raise ValueError('unknown synthetic review case')
