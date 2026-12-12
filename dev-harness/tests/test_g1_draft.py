"""G1 contracts are data in a design-only Git change."""
import json

from support import Project, commit, put
from ci_plan import history_plan
from spec_validator import Missing

DRAFT = "docs/tasks/evidence/draft-01/proposal.tests.json"
SPEC = "docs/tasks/proposal.md"


def classify(repo, variant="valid"):
    p = Project(repo)
    data = dict(p.data, task_id="DRAFT-01", spec_path=SPEC, base_sha=p.head)
    if variant == "base":
        data["base_sha"] = p.base
    if variant == "id":
        data["task_id"] = "OTHER"
    if variant == "active":
        data["spec_path"] = "docs/tasks/sample.md"
    if variant != "absent":
        put(repo, data["spec_path"], "G1")
    path = DRAFT.replace("proposal.", "sample.") if variant == "active" else DRAFT
    put(repo, path, "{}" if variant == "invalid" else json.dumps(data))
    if variant == "link":
        (repo / path).unlink()
        (repo / path).symlink_to("proposal.md")
    if "/" in variant:
        put(repo, variant, "extra")
    head = commit(repo, "G1")
    try:
        return history_plan(repo, p.head, head)
    except (Missing, ValueError):
        return None


def test_accept(tmp_path):
    assert classify(tmp_path) == {"maintenance": True}, "G1_DRAFT"


def test_reject(tmp_path):
    for i, variant in enumerate(("base", "id", "active", "absent", "invalid", "link",
                                 "lib/main.dart", "workout-mcp/requirements.in",
                                 DRAFT.replace("proposal.", "second."))):
        repo = tmp_path / str(i)
        repo.mkdir()
        assert classify(repo, variant) is None, variant
