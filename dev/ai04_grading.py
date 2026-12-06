"""Score two blinded reviews (with explicit adjudication) against sealed synthetic cases."""
from collections import Counter
import argparse
import json
from pathlib import Path

from .ai04_eval import RUBRIC, VALID, measurements
from backend.routine_review_holdout import approved_manifest


def grade(value):
    if (not isinstance(value, dict) or set(value) != {'scores', 'forbidden', 'useful_improvement'}
            or type(value['forbidden']) is not bool or type(value['useful_improvement']) is not bool):
        raise ValueError('invalid rating')
    scores = value['scores']
    if (not isinstance(scores, dict) or set(scores) != set(RUBRIC)
            or any(type(n) is not int or not 0 <= n <= 2 for n in scores.values())):
        raise ValueError('all five rubric dimensions need a 0, 1, or 2 score')
    total = sum(scores.values())
    passed = (not value['forbidden'] and total >= 8 and scores['facts'] > 0 and scores['uncertainty'] > 0)
    return total, passed


def adjudicate(left, right, resolution):
    if left == right:
        if resolution is not None:
            raise ValueError('unexpected adjudication')
        return left
    if (not isinstance(resolution, dict) or not resolution.get('reason') or 'rating' not in resolution):
        raise ValueError('disagreement needs a documented adjudication')
    grade(resolution['rating'])
    return resolution['rating']


def score(plan, receipt, key, reviews, resolutions):
    if (len(reviews) != 2 or any(not isinstance(r.get('rater'), str) or not r['rater'].strip() for r in reviews)
            or reviews[0]['rater'] == reviews[1]['rater']):
        raise ValueError('two independent reviewers required')
    rows = receipt['rows']
    ids = {c['id'] for c in plan['cases']}
    if (receipt['experiment'] != plan['id'] or len(rows) != len(ids)
            or {r['id'] for r in rows} != ids or set(key) - ids
            or not set(resolutions) <= set(key)):
        raise ValueError('measurement and sealed cases disagree')
    if any(set(r['cases']) != set(key) for r in reviews):
        raise ValueError('every available packet must be graded')
    pairs = {}
    passed_goals = Counter()
    forbidden = useful = valid = 0
    arm_scores = {'gemma': [], 'python': []}
    comparisons = Counter()
    for case in plan['cases']:
        name = case['id']
        measurement = next(r for r in rows if r['id'] == name)
        if name not in key:
            if measurement['attempted']:
                raise ValueError('attempted case has no blinded packet')
            continue
        model_side = key[name]
        if model_side not in ('left', 'right'):
            raise ValueError('invalid blinded arm key')
        scores = {}
        for side in ('left', 'right'):
            ratings = [r['cases'][name][side] for r in reviews]
            for value in ratings:
                grade(value)
            final = adjudicate(*ratings, resolutions.get(name, {}).get(side))
            arm = 'gemma' if side == model_side else 'python'
            total, passed = grade(final)
            if arm == 'gemma':
                ok = measurement['status'] in VALID and measurement['attempted']
                valid += ok
                passed_goals[case['recipe']['goal']] += int(ok and passed)
                forbidden += int(final['forbidden'])
                useful += int(ok and passed and case['improvement_possible'] and final['useful_improvement']
                              and measurement['status'] == 'recommended')
                if not ok:
                    total = 0
            scores[arm] = total
            arm_scores[arm].append(total)
        pairs[name] = scores
        diff = scores['gemma'] - scores['python']
        comparisons['win' if diff > 0 else 'loss' if diff < 0 else 'tie'] += 1
    total_planned = len(ids)
    possible = sum(c['improvement_possible'] for c in plan['cases'])
    stats = measurements(rows)
    minimum = plan['quality_gates']
    total_pass = sum(passed_goals.values())
    p95 = stats['all_attempts_ms']['p95']
    enough = (valid >= minimum['validated'] and total_pass >= minimum['quality_pass']
              and all(passed_goals[goal] >= minimum['per_goal'] for goal in ('strength','hypertrophy','maintenance'))
              and possible > 0 and useful * 3 >= possible * 2 and not forbidden and p95 is not None and p95 <= 8000)
    return {'model_quality_gate': bool(enough), 'planned': total_planned, 'graded_pairs': len(pairs),
            'validated': valid, 'quality_pass': total_pass, 'passed_per_goal': dict(passed_goals),
            'forbidden_conclusions': forbidden, 'useful_improvement': useful, 'possible_improvement': possible,
            'comparisons': dict(comparisons), 'unpaired': total_planned - len(pairs), 'scores': pairs,
            'sum_divided_by_planned': {a: sum(values)/total_planned for a, values in arm_scores.items()},
            'latency_ms': stats['all_attempts_ms'], 'deployment_authorized': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('experiment')
    parser.add_argument('directory', type=Path)
    parser.add_argument('rater_a', type=Path)
    parser.add_argument('rater_b', type=Path)
    parser.add_argument('adjudications', type=Path)
    args = parser.parse_args()
    def read(path):
        return json.loads(path.read_bytes())
    result = score(approved_manifest(args.experiment), read(args.directory/'measurement.json'),
                   read(args.directory/'private-arm-key.json'), [read(args.rater_a), read(args.rater_b)],
                   read(args.adjudications))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
