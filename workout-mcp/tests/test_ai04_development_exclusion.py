"""Public protocol rehearsals are development data, including after case/manifest renaming."""
import asyncio

import pytest

from backend.agent_provider import CloudflareTransport
from test_ai04_evaluation_gates import evaluation, sealed
from test_ai04_review_evaluation_regression import reseal


@pytest.mark.parametrize('additional_routine', [False, True])
def test_known_protocol_prompts_cannot_be_resealed_as_independent(
        sealed, tmp_path, monkeypatch, additional_routine):
    sealed['id'] = 'renamed-independent-manifest'
    for i, row in enumerate(sealed['cases']):
        row['id'] = f'independent-{i}'
        row['allowed_conclusions'] = ['다른 평가 설명']
        if additional_routine:
            row['recipe']['weekly_plan'] = ['PULL B', 'PUSH B']
    reseal(sealed)
    attempts = []

    async def forbidden(self, body, timeout):
        attempts.append(body['model'])
        pytest.fail('a published development input reached inference')

    monkeypatch.setattr(CloudflareTransport, 'complete', forbidden)
    with pytest.raises(ValueError, match='duplicat|development'):
        asyncio.run(evaluation.run_live(sealed['id'], used_today=0, state_dir=tmp_path / 'out'))
    assert not attempts and not (tmp_path / 'out').exists()
