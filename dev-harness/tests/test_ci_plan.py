"""Exercise planning against real Git objects. GitHub supplies only PR metadata."""

import pytest

from support import Project, commit, git, put
import ci_plan
import review_gate
from spec_validator import Missing


def decide(monkeypatch, repo, base, head, integration=None):
    def metadata(path, pages=False):
        if path == "pulls/2":
            return {"merged_at": "2026-01-01"}
        if path == "pulls/9":
            return {"base": {"sha": base}, "head": {"sha": head}, "created_at": "2026-02-01"}
        # A PR does not need an owner comment.
        if path.startswith("issues/9/comments"):
            return [[]]
        pytest.fail(f"unexpected GitHub request: {path}")

    monkeypatch.setattr(ci_plan, "api", metadata)
    monkeypatch.setattr(review_gate, "api", metadata)
    try:
        return ci_plan.plan(repo, 9, base, head, integration)
    except Missing as exc:
        return {"error": str(exc)}


def test_discovers_original_tests_without_comments(tmp_path, monkeypatch):
    p = Project(tmp_path)
    actual = decide(monkeypatch, tmp_path, p.base, p.head)
    assert actual == dict(task="sample", base=p.base, spec=p.spec, tests=p.tests, head=p.head), "DISCOVER_TESTS"


def maintenance_history(repo, **files):
    git(repo, "init", "-q")
    put(repo, "README.md", "original")
    base = commit(repo, "base")
    for path, content in files.items():
        put(repo, path, content)
    return base, commit(repo, "change")


def test_dependency_only_has_no_feature_contract(tmp_path, monkeypatch):
    base, head = maintenance_history(tmp_path, **{"workout-mcp/requirements.in": "mcp>=2"})
    assert decide(monkeypatch, tmp_path, base, head) == {"maintenance": True}, "DEPENDENCY_SCOPE"


def test_product_without_contract_requires_verification(tmp_path, monkeypatch):
    base, head = maintenance_history(tmp_path, **{"security/requirements.txt": "pkg", "lib/main.dart": "changed"})
    result = decide(monkeypatch, tmp_path, base, head)
    assert "feature test contract required" in result.get("error", ""), "MISSING_FEATURE_CONTRACT"


def test_changed_manifest_never_uses_replacement_as_original(tmp_path, monkeypatch):
    p = Project(tmp_path)
    put(tmp_path, "docs/tasks/sample.tests.json", "{}")
    head = commit(tmp_path, "replace contract")
    result = decide(monkeypatch, tmp_path, p.base, head)
    # Planning may reject it immediately, or replay must compare against the original.
    assert "error" in result or result.get("spec") == p.spec


def test_existing_contract_change_is_not_document_only(tmp_path, monkeypatch):
    p = Project(tmp_path)
    put(tmp_path, "docs/tasks/sample.md", "relaxed requirements")
    head = commit(tmp_path, "change existing spec")
    assert decide(monkeypatch, tmp_path, p.head, head).get("error")


def test_old_pr_base_and_advanced_main_do_not_mix_contracts(tmp_path, monkeypatch):
    p = Project(tmp_path)
    git(tmp_path, "checkout", "-q", "-b", "main-update", p.base)
    put(tmp_path, "docs/tasks/unrelated.tests.json", "{}")
    integration = commit(tmp_path, "another PR")
    assert decide(monkeypatch, tmp_path, p.base, p.head, integration).get("spec") == p.spec
