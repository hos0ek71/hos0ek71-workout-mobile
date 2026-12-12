"""DB30-09-P1-01/02: maintenance must protect both trees and the integration base."""
import json

import pytest

from support import Project, commit, git, put
from ci_plan import history_plan
from spec_validator import Missing


def history(repo, mode="regular", activated="other", draft=True):
    p = Project(repo)
    spec = "docs/tasks/proposal.md"
    git(repo, "checkout", "-qb", "integration")
    put(repo, f"docs/tasks/{activated}.tests.json", "{}")
    integration = commit(repo, "activate")
    git(repo, "checkout", "-q", "--detach", p.head)
    put(repo, spec, "Design")
    if draft:
        data = dict(p.data, task_id="DRAFT-01", spec_path=spec, base_sha=p.head)
        put(repo, "docs/tasks/evidence/draft-01/proposal.tests.json", json.dumps(data))
    if mode == "symlink":
        (repo / "extra.md").symlink_to(spec)
    elif mode == "gitlink":
        git(repo, "init", "-q", "extra.md")
        put(repo / "extra.md", "data", "fixture")
        commit(repo / "extra.md", "nested")
    else:
        put(repo, "extra.md", "notes")
    return history_plan(repo, integration, commit(repo, "proposal"))


@pytest.mark.parametrize("draft", [True, False])
@pytest.mark.parametrize("mode", ["symlink", "gitlink"])
def test_nonregular_markdown(tmp_path, mode, draft):
    with pytest.raises(Missing):
        history(tmp_path, mode, draft=draft)


@pytest.mark.parametrize("draft", [True, False])
def test_newly_active_spec(tmp_path, draft):
    with pytest.raises(Missing):
        history(tmp_path, activated="proposal", draft=draft)


def test_unrelated_integration_contract(tmp_path):
    assert history(tmp_path) == {"maintenance": True}
