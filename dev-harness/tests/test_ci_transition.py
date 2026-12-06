"""Exercise the migration branch of the Actions step without GitHub credentials."""

import os
from pathlib import Path
import subprocess
import textwrap

import pytest


@pytest.mark.parametrize(
    "number, manifests, allowed",
    [
        ("9", ["docs/tasks/workout-test-intent-review.tests.json"], True),
        ("10", ["docs/tasks/workout-test-intent-review.tests.json"], False),
        ("9", ["docs/tasks/workout-test-intent-review.tests.json", "docs/tasks/extra.tests.json"], False),
    ],
)
def test_transition_checks_pr_and_exact_contract_set(tmp_path, number, manifests, allowed):
    workflow = Path(__file__).resolve().parents[2] / ".github/workflows/dev-gate.yml"
    lines = workflow.read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.lstrip().startswith('if [[ "$planner"'))
    end = next(i for i in range(start, len(lines)) if lines[i] == "          else")
    transition = textwrap.dedent("\n".join(lines[start:end] + ["          fi"]))
    # The fixture supplies changed Git paths. Observe which plans the real shell accepts.
    helpers = """
        set -eu
        git() { if [ "$3" = diff ]; then printf '%s\\n' "$MANIFESTS"; fi; return 0; }
        jq() { echo selected; }
    """
    env = dict(os.environ, PR_NUMBER=number, MANIFESTS="\n".join(manifests),
               planner="4a90cf97ffb9f391001dcbe4354b4ae32b08c06f", HEAD_SHA="fixture",
               INTEGRATION_BASE="fixture", GITHUB_STEP_SUMMARY=str(tmp_path / "summary"))
    result = subprocess.run(["bash", "-c", helpers + "\n" + transition], env=env, cwd=tmp_path,
                            capture_output=True, text=True)
    assert (result.returncode == 0) == allowed, "transition must replay only the intended PR and task"
    assert (tmp_path / "plan.json").exists() == allowed
