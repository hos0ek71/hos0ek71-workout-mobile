"""Choose replay inputs from the PR's Git history using the trusted base policy."""

import json
import sys

from review_gate import api
from spec_validator import (Missing, ancestor, blob, check_manifest, contract_at,
                            decode, git, manifests, valid_sha)


DEPENDENCY_FILES = {
    "security/requirements.txt",
    "workout-mcp/requirements.in",
    "workout-mcp/requirements.txt",
    "workout-mcp/requirements-test.in",
    "workout-mcp/requirements-test.txt",
}


def design_only(repo, fork, head, changed, contract_docs):
    """Allow a single schema-checked G1 draft alongside unprotected Markdown."""
    if contract_docs.intersection(changed):
        return False
    other = [path for path in changed if not path.endswith(".md")]
    if len(other) != 1:
        return False
    path = other[0]
    if not path.startswith("docs/tasks/evidence/") or not path.endswith(".tests.json"):
        return False
    draft = decode(blob(repo, head, path))
    check_manifest(draft)
    spec = draft["spec_path"]
    name = spec.removeprefix("docs/tasks/").removesuffix(".md")
    expected = f"docs/tasks/evidence/{draft['task_id'].lower()}/{name}.tests.json"
    return (path == expected and draft["base_sha"] == fork and spec not in contract_docs
            and bool(blob(repo, head, spec).strip()))


def maintenance_paths(repo, fork, head):
    # A deletion has no HEAD blob. Check both modes, including type changes.
    raw = git(repo, "diff", "--raw", "-z", "--no-renames", "--ignore-submodules=none",
              fork, head, "--")
    items = iter(raw.split(b"\0")[:-1])
    paths = []
    for header in items:
        modes = header[1:].split()[:2]
        if any(mode not in (b"000000", b"100644", b"100755") for mode in modes):
            raise Missing("nonregular file in maintenance change")
        paths.append(next(items).decode())
    return paths


def history_plan(repo, integration, head):
    fork = git(repo, "merge-base", integration, head).decode().strip()
    before = set(manifests(repo, fork))
    after = set(manifests(repo, head))
    added = after - before
    if not added:
        changed = maintenance_paths(repo, fork, head)
        protected = before | set(manifests(repo, integration))
        contract_docs = {path.removesuffix(".tests.json") + ".md" for path in protected}
        if changed and all(
            path in DEPENDENCY_FILES or (path.endswith(".md") and path not in contract_docs)
            for path in changed
        ):
            return {"maintenance": True}
        if design_only(repo, fork, head, changed, contract_docs):
            return {"maintenance": True}
        raise Missing("feature test contract required for this change")
    if len(added) != 1:
        raise Missing("expected one new feature test contract")

    path = added.pop()
    task = path.rsplit("/", 1)[-1].removesuffix(".tests.json")
    branch = f"{fork}..{head}"
    introductions = git(
        repo, "log", "--first-parent", "--diff-filter=A", "--format=%H", branch, "--", path
    ).decode().splitlines()
    if len(introductions) != 1:
        raise Missing("expected one original spec commit on the PR branch")
    spec = introductions[0]
    commits = git(repo, "rev-list", "--reverse", "--first-parent", f"{spec}..{head}").decode().splitlines()
    if not commits:
        raise Missing("test-only commit following the spec is missing")
    tests = commits[0]
    parents = git(repo, "show", "-s", "--format=%P", tests).decode().strip().split()
    if parents != [spec]:
        raise Missing("test-only commit must directly follow the spec")
    base = contract_at(repo, spec, task).manifest["base_sha"]
    ancestor(repo, base, fork)
    return dict(task=task, base=base, spec=spec, tests=tests, head=head)


def plan(repo, pr, base, head, integration_base=None):
    pull = api(f"pulls/{pr}")
    if (pull["base"]["sha"], pull["head"]["sha"]) != (base, head):
        raise Missing("stale workflow")
    introduction = api("pulls/2").get("merged_at")
    if pr != 2 and introduction and pull["created_at"] < introduction:
        return {"legacy": True}
    return history_plan(repo, integration_base or base, head)


if __name__ == "__main__":
    try:
        repo, pr, base, head, integration_base = sys.argv[1:]
        if not (valid_sha(base) and valid_sha(head) and valid_sha(integration_base) and int(pr) > 0):
            raise Missing("invalid pull request revision")
        print(json.dumps(plan(repo, int(pr), base, head, integration_base)))
    except (ValueError, Missing) as exc:
        sys.exit(f"NEEDS_VERIFICATION: {exc}")
