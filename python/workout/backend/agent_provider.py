"""Strict tool-call JSON parsing for the synthetic planner."""
import json


def _unique_pairs(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError('duplicate JSON key')
        values[key] = value
    return values


def _reject_constant(_value):
    raise ValueError('non-finite JSON number')


def strict_json(value):
    return json.loads(value, object_pairs_hook=_unique_pairs, parse_constant=_reject_constant)


class ProviderError(Exception):
    def __init__(self, code='agent_unavailable'):
        super().__init__(code)
        self.code = code
