"""Independent evaluation rows use the same session identities as the workout store."""
import asyncio
from copy import deepcopy

import pytest

from backend import routine_review_holdout as registry
from backend.routine_review_synthesis import evaluate_fixture
from test_ai04_evaluation_gates import sealed
from test_ai04_review_evaluation_regression import reseal
from test_routine_ai04_contract import SyntheticTransport


def recipe(sessions):
    return {'routine': 'PUSH B', 'goal': 'strength', 'priority': 'chest',
            'weekly_plan': [], 'sessions': sessions}


@pytest.mark.parametrize('other,reversed_rows', [
    ([2, 3, 0, 'kg', 35, [10, 10, 10]], False),
    ([2, 3, 0, 'kg', 35, [8, 8, 8]], False),
    ([2, 3, 0, 'kg', 35, [8, 8, 8]], True),
    ([2, 3, 0, 'lb', 65, [12]], False),
])
def test_same_workout_identity_cannot_supply_two_comparison_samples(sealed, other, reversed_rows):
    first = [2, 3, 0, 'kg', 35, [10, 10, 10]]
    rows = [other, first] if reversed_rows else [first, other]
    sealed['cases'][0]['recipe'] = recipe(rows)
    reseal(sealed)
    transport = SyntheticTransport()
    with pytest.raises(ValueError, match='duplicate synthetic record'):
        asyncio.run(evaluate_fixture(sealed['id'] + '/' + sealed['cases'][0]['id'], transport, mode='gemma'))
    assert transport.requests == []


def test_same_day_distinct_equipment_unspecified_exercise_and_other_dates_are_distinct(monkeypatch):
    catalog = deepcopy(registry.to_public(registry.default_internal()))
    routine = next(r for r in catalog if r['id'] == 'PUSH B')
    bench = routine['exercises'][1]
    bench.update(slot_id='bench-slot', equipment_options=[
        {'id': 'flat', 'label': 'A'}, {'id': 'smith', 'label': 'B'}])
    monkeypatch.setattr(registry, 'to_public', lambda _: catalog)
    rows = [[2, 3, option, 'kg', 35, [10, 10, 10]] for option in (0, 1, 2)]
    rows += [[1, 3, 0, 'kg', 35, [10]], [2, 4, 1, 'kg', 35, [10]]]
    snapshot, _ = registry.expand_recipe(recipe(rows))
    records = snapshot['records']
    assert len(records) == 5
    assert [(r.get('slot_id'), r.get('equipment_id')) for r in records[:3]] == [
        (None, None), ('bench-slot', 'flat'), ('bench-slot', 'smith')]
    with pytest.raises(ValueError, match='duplicate synthetic record'):
        registry.expand_recipe(recipe([*rows, [2, 3, 1, 'lb', 70, [8, 8, 8]]]))
