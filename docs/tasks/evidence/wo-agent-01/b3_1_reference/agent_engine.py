"""Validate the full model response before permitting any Workout tool execution."""

import asyncio
import re
from time import monotonic

from .agent_provider import OPTIMIZED_TOOLS, ProviderError, strict_json
from .agent_public import goal_targets
from .agent_tools import BRAND_IDS, CHANGE, TARGET_KEYS, ClarificationNeeded, remaining
from .postgres_store import StaleAgentRoutine
from .routines import LIMITS
from .workbook import Blocked


REQUEST_SECONDS = 8
PROVIDER_SECONDS = 5
MAX_MESSAGE = 1000
SCHEMAS = {tool['function']['name']: tool['function']['parameters'] for tool in OPTIMIZED_TOOLS}
CHANGE_FIELDS = {
    'add_exercise': set(), 'replace_exercise': {'replacement'}, 'add_equipment': {'equipment'},
    'remove_exercise': set(), 'move_exercise': {'position'},
}
# Affirmative evidence for each proposed action within the declared A1 corpus.
CHANGE_EVIDENCE = {
    'add_exercise': r'추가|넣|포함',
    'replace_exercise': r'바꾸|바꿔|대신|대체|자리',
    'add_equipment': r'추가|넣|선택지|고를|후보',
    'remove_exercise': r'빼\s*줘|제거|제외',
    'move_exercise': r'옮기|옮겨|순서|배치',
    'update_targets': r'목표|휴식',
    'restore_previous': r'복원|되돌|돌아',
}
# Validate only the model-selected read against the scope expressed in the public request.
READ_EVIDENCE = {
    'open_workout': r'오늘[^.!?]*운동\s*루틴|루틴[^.!?]*마지막\s*(?:운동|으로\s*수행)',
    'list_routines': r'(?:전체|모든)\s*(?:운동\s*)?루틴|루틴\s*(?:전부|전체)',
    'get_routine': r'종목[^.!?]*?(?:있는지|구성|목록)|구성(?:을|이)?\s*(?:알려|보여|어떻게)',
    'get_progress': r'기록|진행\s*상황|정체|추세|늘(?:었|고)',
}
RANGES = {key: LIMITS['reps'] for key in ('rep_min', 'rep_max')}
RANGES.update(sets=LIMITS['sets'], position=(1, LIMITS['exercises_per_routine']),
              rest_seconds=LIMITS['rest_seconds'])
POSITIONS = ('첫', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열')


def _check_arguments(name, args):
    schema = SCHEMAS[name]
    if type(args) is not dict or args.keys() - schema['properties'].keys():
        raise ValueError
    for key, value in args.items():
        field = schema['properties'][key]
        if 'enum' in field and (type(value) is not str or value not in field['enum']):
            raise ValueError
        if key in RANGES and (type(value) is not int or not RANGES[key][0] <= value <= RANGES[key][1]):
            raise ValueError
    if not set(schema['required']) <= args.keys():
        raise ClarificationNeeded
    if name != CHANGE:
        return
    action = args['action']
    common = {'action', 'routine', 'exercise'}
    if action == 'restore_previous':
        required = allowed = {'action'}
    elif action == 'update_targets':
        required, allowed = common, common | TARGET_KEYS.keys()
        if not TARGET_KEYS.keys() & args.keys():
            raise ClarificationNeeded
    else:
        required = allowed = common | CHANGE_FIELDS[action]
    if args.keys() - allowed:
        raise ValueError
    if not required <= args.keys():
        raise ClarificationNeeded


def _calls(output, audit):
    [choice] = output['choices']
    message = choice['message']
    calls = message.get('tool_calls')
    audit['call_count'] = len(calls) if type(calls) is list else 0
    finish = choice.get('finish_reason')
    audit['finish_reason'] = finish if finish in ('tool_calls', 'length', 'stop', 'content_filter') else 'other'
    if finish not in ('tool_calls', 'stop') or bool(calls) != (finish == 'tool_calls'):
        raise ValueError
    if calls is None:
        calls = []
    if type(calls) is not list or len(calls) > 2:
        raise ValueError
    result = []
    missing = False
    for call in calls:
        name, raw = call['function']['name'], call['function']['arguments']
        if call['type'] != 'function' or name not in SCHEMAS or type(raw) is not str or len(raw) > 4096:
            raise ValueError
        args = strict_json(raw)
        try:
            _check_arguments(name, args)
        except ClarificationNeeded:
            missing = True
        result.append((name, args))
    if len(result) == 2 and (any(name != 'get_progress' for name, _ in result)
                             or result[0][1] == result[1][1]):
        raise ValueError
    if missing:
        raise ClarificationNeeded
    return result


def _ground_change(message, action):
    evidence = CHANGE_EVIDENCE.get(action)
    if evidence is None or not re.search(evidence, message):
        raise ClarificationNeeded
    if action == 'add_exercise' and (
        re.search(CHANGE_EVIDENCE['replace_exercise'], message) or any(brand in message for brand in BRAND_IDS)
    ):
        raise ClarificationNeeded
    if action == 'restore_previous' and not re.search(r'직전|바로\s*(?:이전|전)', message):
        raise ClarificationNeeded


def _ground(message, calls):
    """Verify evidence for every selected operation and its explicit targets and values."""
    for name, args in calls:
        if name == CHANGE:
            _ground_change(message, args['action'])
            if args['action'] == 'update_targets':
                supplied = {key: args[key] for key in TARGET_KEYS.keys() & args.keys()}
                if supplied != goal_targets(message):
                    raise ClarificationNeeded
        elif not re.search(READ_EVIDENCE[name], message):
            raise ClarificationNeeded
        for key, value in args.items():
            if key == 'action' or key in TARGET_KEYS:
                continue
            if isinstance(value, str):
                if value not in message:
                    raise ClarificationNeeded
                continue
            explicit = rf'(?<!\d){value}\s*번째'
            if re.search(explicit, message):
                continue
            if key == 'position' and value <= len(POSITIONS) and re.search(
                    rf'{POSITIONS[value - 1]}\s*번째', message):
                continue
            raise ClarificationNeeded
