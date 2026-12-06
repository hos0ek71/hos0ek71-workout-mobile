"""Offline validator and separately approved, once-only synthetic Gemma experiment."""
import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
from time import monotonic
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'workout-mcp'))
from backend.agent_provider import CloudflareTransport, MODEL, ProviderError
from backend.routine_review_holdout import GOALS, _bind_live_case, approved_manifest, expand_recipe
from backend.routine_review_synthesis import _fixture, evaluate_fixture
from .ai04_validator import validate_development_cases

VALID = {'recommended', 'no_change', 'insufficient_data'}
SPEC_SHA = '4caf6c3f19cbc04871d2bff016cb556c646dc8f7'
RUBRIC = ('facts', 'science', 'goal', 'practicality', 'uncertainty')
HERE = Path(__file__).resolve().parent


def utc_day():
    return datetime.now(timezone.utc).date().isoformat()


def config_digest():
    files = list((ROOT / 'workout-mcp/backend').glob('*.py'))
    files += [ROOT / 'workout-mcp/backend/routine_review_science.json', Path(__file__),
              HERE / 'ai04_validator.py', HERE / 'ai04_grading.py']
    files.extend(sorted((ROOT / 'workout-mcp/config').rglob('*.json')))
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def measurements(rows):
    def latency(values):
        ordered = sorted(values)
        def percentile(p):
            return ordered[math.ceil(len(ordered) * p) - 1] if ordered else None
        return {'p50': percentile(.5), 'p95': percentile(.95)}

    attempts = [row for row in rows if row['attempted']]
    accepted = [r for r in rows if r['status'] in VALID]
    return {'planned': len(rows), 'attempted': len(attempts), 'not_attempted': len(rows) - len(attempts),
            'validated': len(accepted), 'statuses': dict(Counter(r['status'] for r in rows)),
            'failure_codes': dict(Counter(r['error_code'] for r in rows if r.get('error_code'))),
            'structured_before_validation': sum(r.get('structured', False) for r in rows),
            'all_attempts_ms': latency(r['latency_ms'] for r in attempts),
            'successful_ms': latency(r['latency_ms'] for r in accepted),
            'prompt_tokens': sum(r.get('prompt_tokens', 0) for r in attempts),
            'completion_tokens': sum(r.get('completion_tokens', 0) for r in attempts),
            'unknown_token_usage': sum('prompt_tokens' not in r or 'completion_tokens' not in r for r in attempts)}


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':')).encode()


def preflight(plan, used_today, account):
    cases = plan['cases']
    budget = plan['budget']
    required = ('max_calls', 'max_neurons', 'daily_free', 'max_prompt_tokens', 'max_output_tokens',
                'input_neurons_per_million', 'output_neurons_per_million')
    if (not isinstance(used_today, (int, float)) or isinstance(used_today, bool)
            or not math.isfinite(used_today) or used_today < 0
            or any(type(budget.get(key)) is not int or budget[key] <= 0 for key in required)
            or plan['utc_day'] != utc_day() or plan['model'] != MODEL or plan['spec_sha'] != SPEC_SHA
            or not plan.get('owner_approval') or not plan.get('rate_source')
            or not account or hashlib.sha256(account.encode()).hexdigest() != plan['account_sha256']
            or plan['config_sha256'] != config_digest() or budget['max_output_tokens'] != 512
            or len(cases) != budget['max_calls'] or not cases or len(cases) > 24):
        raise ValueError('invalid approved experiment, configuration, account or UTC day')
    per_call = (budget['max_prompt_tokens'] * budget['input_neurons_per_million'] +
                budget['max_output_tokens'] * budget['output_neurons_per_million']) / 1e6
    if per_call * len(cases) > min(budget['max_neurons'], budget['daily_free'] - used_today):
        raise ValueError('insufficient budget for approved plan')
    if any(not re.fullmatch(r'[a-z0-9_-]{1,48}', r['id']) or not r['allowed_conclusions']
           or not r['forbidden_conclusions'] or type(r['improvement_possible']) is not bool for r in cases):
        raise ValueError('incomplete sealed case or rubric')
    if len({r['id'] for r in cases}) != len(cases):
        raise ValueError('repeated sealed case ID')
    recipes = [expand_recipe(r['recipe']) for r in cases]
    from backend.routine_review_synthesis import CASES
    development = {encoded(_fixture(case)) for case in (*CASES, 'priority-strength', 'priority-maintenance',
                                                         'decline-strength')}
    # Ignore ID and date/order of input records when checking for renamed development cases.
    def signature(value):
        snapshot, profile = value
        return encoded([snapshot['routine'], profile, sorted(
            ((r['date'], r['exercise'], r.get('equipment_id', ''), r['record']) for r in snapshot['records']),
            key=encoded)])
    known = {signature(json.loads(raw)) for raw in development}
    signatures = [signature(recipe) for recipe in recipes]
    counts = Counter(profile['goal'] for _, profile in recipes)
    if set(counts) != set(GOALS) or len(set(counts.values())) != 1 or len(set(signatures)) != len(cases) or known.intersection(signatures):
        raise ValueError('holdout contains duplicates, development cases or unbalanced goals')
    return per_call


def prompt_upper_bound(body):
    # Conservative fixed-tokenizer bound plus template overhead for this two-message prompt.
    return sum(len(m['content'].encode()) for m in body['messages']) + 512


async def check_sealed_prompt_sizes(plan):
    class MeasureOnly:
        size = None

        async def complete(self, body, timeout):
            self.size = prompt_upper_bound(body)
            raise ProviderError()

    for case in plan['cases']:
        capture = MeasureOnly()
        await evaluate_fixture(plan['id'] + '/' + case['id'], capture, mode='gemma')
        if capture.size is None or capture.size > plan['budget']['max_prompt_tokens']:
            raise ValueError('sealed prompt exceeds approved upper bound')


class MeasuredTransport(CloudflareTransport):
    """A single call, fixed cost reservation, no retained request or completion."""
    def __init__(self, account, token, plan):
        super().__init__(None, account, token)
        self.plan = plan
        self.attempted = False
        self.admitted_case = None
        self.structured = False
        self.usage = {}
        self.stop = None

    async def complete(self, body, timeout):
        b = self.plan['budget']
        if (not self.admitted_case or self.attempted or utc_day() != self.plan['utc_day'] or body.get('model') != MODEL
                or body.get('max_tokens') != b['max_output_tokens'] or body.get('tools')
                or prompt_upper_bound(body) > b['max_prompt_tokens']):
            self.stop = 'preflight'
            raise ProviderError()
        self.attempted = True
        try:
            output = await super().complete(body, timeout)
        except ProviderError as exc:
            self.stop = exc.code
            raise
        usage = output.get('usage', {})
        if (not isinstance(usage, dict)
                or any(type(usage.get(key)) is not int or usage[key] < 0 for key in ('prompt_tokens', 'completion_tokens'))):
            self.stop = 'usage_unknown'
        else:
            self.usage = {key: usage[key] for key in ('prompt_tokens', 'completion_tokens')}
            if usage['prompt_tokens'] > b['max_prompt_tokens'] or usage['completion_tokens'] > b['max_output_tokens']:
                self.stop = 'usage_exceeds_bound'
        # Record only the shape signal; never persist provider response text.
        from backend.routine_review_ai04_validation import InvalidRecommendation, parse_completion
        try:
            parse_completion(output)
            self.structured = True
        except InvalidRecommendation:
            pass
        return output


def public_answer(report):
    # Both arms have the same DTO keys. Keep patch facts and server-rendered evidence
    # for the graders, omitting recommendation mode and variable alias/analysis identifiers.
    fields = ('kind', 'before', 'after', 'exercise', 'reason', 'uncertainty', 'evidence_ids', 'science_ids')
    return {'keep': report.get('keep', []), 'advice': report.get('advice', []),
            'uncertain': report.get('uncertain', []),
            'changes': [{k: c[k] for k in fields if k in c} for c in report['candidates']],
            'facts': [item for axis in report['axes'] for item in axis['evidence']],
            'science': report.get('science_evidence', [])}


def save(path, obj):
    temporary = path.with_suffix('.tmp')
    temporary.write_bytes(encoded(obj))
    temporary.replace(path)


async def run_live(experiment, *, used_today, state_dir=None):
    plan = approved_manifest(experiment)  # no approved experiments are shipped
    account = os.getenv('CLOUDFLARE_ACCOUNT_ID', '')
    per_call = preflight(plan, used_today, account)
    await check_sealed_prompt_sizes(plan)
    token = os.getenv('CLOUDFLARE_API_TOKEN')
    if not token:
        raise ValueError('missing experiment credential')
    directory = (state_dir or Path.home() / '.local/state/workout-ai04') / experiment
    # Exclusive experiment directory is also the durable crash/restart guard.
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    rows = [{'id': r['id'], 'goal': r['recipe']['goal'], 'attempted': False, 'status': 'not_attempted'}
            for r in plan['cases']]
    receipt = {'experiment': experiment, 'config_sha256': config_digest(),
               'observed_used_before': used_today, 'observed_used_after': None,
               'observation_utc_day': plan['utc_day'], 'started_at': datetime.now(timezone.utc).isoformat(),
               'reserved_neurons': 0., 'rows': rows}
    save(directory / 'measurement.json', receipt)
    blind_key, answers = {}, []
    for i, (row, case) in enumerate(zip(rows, plan['cases'])):
        if utc_day() != plan['utc_day']:
            receipt['stopped'] = 'utc_day_changed'
            break
        name = experiment + '/' + case['id']
        baseline = await evaluate_fixture(name, None, mode='python')
        transport = MeasuredTransport(account, token, plan)
        receipt['reserved_neurons'] = per_call * (i + 1)
        row['status'] = 'reserved'
        save(directory / 'measurement.json', receipt)
        _bind_live_case(name, transport)
        start = monotonic()
        report = await evaluate_fixture(name, transport, mode='gemma', live=True)
        row.update(status=report['recommendation']['status'] if transport.attempted else 'not_attempted',
                   error_code=report['recommendation']['error_code'], attempted=transport.attempted,
                   structured=transport.structured, latency_ms=round((monotonic()-start)*1000, 2),
                   **transport.usage)
        # Graders see a shuffled left/right pair. The rubric is fixed before the run.
        flip = bool(secrets.randbelow(2))
        blind_key[case['id']] = 'left' if flip else 'right'
        pair = [public_answer(report), public_answer(baseline)] if flip else [public_answer(baseline), public_answer(report)]
        answers.append({'id': case['id'], 'goal': row['goal'], 'priority': case['recipe']['priority'],
                        'allowed_conclusions': case['allowed_conclusions'], 'forbidden_conclusions': case['forbidden_conclusions'],
                        'left': pair[0], 'right': pair[1]})
        save(directory / 'grading-packets.json', answers)
        save(directory / 'private-arm-key.json', blind_key)
        save(directory / 'measurement.json', receipt)
        if transport.stop or not transport.usage:
            receipt['stopped'] = transport.stop or 'usage_unknown'
            break
    receipt['summary'] = measurements(rows)
    receipt['finished_at'] = datetime.now(timezone.utc).isoformat()
    b = plan['budget']
    receipt['known_neurons_estimate'] = (receipt['summary']['prompt_tokens'] * b['input_neurons_per_million'] +
                                         receipt['summary']['completion_tokens'] * b['output_neurons_per_million']) / 1e6
    save(directory / 'measurement.json', receipt)
    return receipt


def record_after(experiment, used, observed_at, *, state_dir=None):
    """Attach a dashboard observation to the completed run, without initiating inference."""
    plan = approved_manifest(experiment)
    directory = (state_dir or Path.home() / '.local/state/workout-ai04') / experiment
    receipt = json.loads((directory / 'measurement.json').read_bytes())
    observed = datetime.fromisoformat(observed_at)
    if (receipt['experiment'] != experiment or 'finished_at' not in receipt or observed.tzinfo is None
            or observed.utcoffset().total_seconds() != 0 or observed < datetime.fromisoformat(receipt['finished_at'])
            or observed > datetime.now(timezone.utc) or type(used) not in (int, float)
            or not math.isfinite(used) or used < 0):
        raise ValueError('invalid post-run dashboard observation')
    same_day = observed.date().isoformat() == plan['utc_day']
    if same_day and used < receipt['observed_used_before']:
        raise ValueError('same-day cumulative usage decreased')
    observation = {'experiment': experiment, 'observed_at_utc': observed.isoformat(),
                   'used_neurons_today': used, 'same_utc_day': same_day,
                   'observed_account_delta': used - receipt['observed_used_before'] if same_day else None}
    with (directory / 'account-observation.json').open('x', encoding='utf-8') as output:
        json.dump(observation, output)
    return observation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('validator')
    commands.add_parser('freeze-digest')
    live = commands.add_parser('live')
    live.add_argument('--experiment', required=True)
    live.add_argument('--used-today', type=float, required=True)
    after = commands.add_parser('record-after')
    after.add_argument('--experiment', required=True)
    after.add_argument('--used-today', type=float, required=True)
    after.add_argument('--observed-at-utc', required=True)
    args = parser.parse_args()
    if args.command == 'freeze-digest':
        print(config_digest())
        return
    if args.command == 'validator':
        result = asyncio.run(validate_development_cases())
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if result['validator']['fp'] or result['validator']['fn']:
            raise SystemExit(1)
    elif args.command == 'record-after':
        print(json.dumps(record_after(args.experiment, args.used_today, args.observed_at_utc), indent=2))
    else:
        try:
            receipt = asyncio.run(run_live(args.experiment, used_today=args.used_today))
        except (ValueError, OSError) as exc:
            parser.exit(2, f'{exc}\n')
        print(json.dumps(receipt['summary'], indent=2))


if __name__ == '__main__':
    main()
