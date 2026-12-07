"""Public protocol rehearsals are development data, including after case/manifest renaming."""
import asyncio
import secrets

import pytest

from backend.agent_provider import CloudflareTransport
from test_ai04_evaluation_gates import evaluation, sealed
from test_ai04_review_evaluation_regression import reseal


@pytest.mark.parametrize('additional_routine', [False, True])
@pytest.mark.parametrize('goal', ['strength', 'hypertrophy', 'maintenance'])
def test_known_protocol_prompts_cannot_be_resealed_as_independent(
        sealed, tmp_path, monkeypatch, additional_routine, goal):
    sealed['id'] = 'renamed-independent-manifest'
    for i, row in enumerate(sealed['cases']):
        row['id'] = f'independent-{i}'
        row['allowed_conclusions'] = ['다른 평가 설명']
        # Pin the published inputs independently of the current catalogue builder.
        row['recipe'] = {'routine': 'PUSH B', 'goal': row['recipe']['goal'], 'priority': 'chest',
                         'weekly_plan': ['PULL B', 'PUSH B'] if additional_routine else ['PUSH B'],
                         'sessions': [[2, 3, 0, 'kg', 35, [9, 8, 7]]]}
    sealed['cases'].sort(key=lambda row: row['recipe']['goal'] != goal)
    reseal(sealed)
    attempts = []

    async def forbidden(self, body, timeout):
        attempts.append(body['model'])
        pytest.fail('a published development input reached inference')

    monkeypatch.setattr(CloudflareTransport, 'complete', forbidden)
    with pytest.raises(ValueError, match='duplicates a development or sealed model input: ' + sealed['cases'][0]['id']):
        asyncio.run(evaluation.run_live(sealed['id'], used_today=0, state_dir=tmp_path / 'out'))
    assert not attempts and not (tmp_path / 'out').exists()


def test_distinct_balanced_ephemeral_prompts_pass_the_real_preflight(sealed):
    # Generated in memory. No persistent or prespecified quality holdout is established here.
    random = secrets.SystemRandom()
    sessions = [
        [2, days, 0, 'kg', random.randrange(31, 81), [random.randint(6, 14) for _ in range(3)]]
        for days in random.sample(range(1, 40), 3)]
    for case in sealed['cases']:
        case['recipe']['sessions'] = sessions
    assert evaluation.preflight(sealed, used_today=0, account='a' * 32) > 0
