"""Regressions from the independent WO-CONSOLIDATE-01 review."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from support import HARNESS, NODE, Project, stage
from test_flutter_evidence import events


def test_observer_only_change_is_bootstrap(monkeypatch, tmp_path):
    import review_gate as gate

    project = Project(tmp_path)
    monkeypatch.setattr(gate, "diff_paths", lambda *args: ["dev-harness/flutter_evidence.py"])
    pull = {"head": {"sha": project.head}, "base": {"sha": project.base, "ref": "main"},
            "state": "open", "user": {"login": "author"}}
    monkeypatch.setattr(gate, "api", lambda path: pull if path.startswith("pulls/") else
                        {"commit": {"sha": project.base}, "protected": False})
    monkeypatch.setattr(gate, "flat_pages", lambda *args: [])
    monkeypatch.setattr(gate, "verify_tests", lambda *args: {"status": "GREEN", "runs": []})
    # Successful jobs and well-formed artifacts still cannot confer trust on a changed observer.
    monkeypatch.setattr(gate, "check_runs", lambda *args: True)
    monkeypatch.setattr(gate, "verified_artifact", lambda *args: {"id": 1})
    monkeypatch.setattr(gate, "verified_flutter", lambda *args: {"id": 2})
    result = gate.verify(2, tests=project.tests, **project.args())
    assert result["bootstrap_or_changed_workflow"] is True
    assert result["checks_ok"] is False


def test_junit_outcomes_survive_red_and_green_replay(tmp_path):
    result = stage(Project(tmp_path), "verify-green")
    assert result["status"] == "GREEN"
    for run in result["runs"]:
        if run["collection"]:
            continue
        expected = "failure" if run["outcomes"][NODE] == "RED" else "passed"
        assert run.get("junit_outcomes", {}).get(NODE) == [expected]
        assert sum(map(len, run["junit_outcomes"].values())) == run["junit_cases"]


def test_independent_replay_detects_altered_junit_case():
    import review_gate
    run = dict(id="one", sha="a"*40, profile="workout", collection=False, exit_code=0,
               status="PASS", outcomes={NODE: "PASS"}, collected=[NODE], junit_cases=1,
               junit_outcomes={NODE: ["passed"]})
    changed = copy.deepcopy(run)
    changed["junit_outcomes"][NODE] = ["failure"]
    assert review_gate.run_evidence({"runs": [run]}) != review_gate.run_evidence({"runs": [changed]})


@pytest.mark.parametrize("exit_code", [0, 1])
def test_flutter_artifact_retains_replayable_events_and_exit(tmp_path, exit_code):
    from flutter_evidence import completed
    from support import commit, git

    ref, candidate = tmp_path / "reference", tmp_path / "candidate"
    for index, root in enumerate((ref, candidate)):
        root.mkdir()
        git(root, "init", "-q")
        rows = events()
        rows[1]["suite"]["path"] = str(root / "test/a_test.dart")
        rows.insert(3, {"type": "print", "message": "redacted-log-marker"})
        if index and exit_code:
            rows.insert(-1, {"type": "error", "testID": 1, "error": "redacted-log-marker"})
            rows[-1]["success"] = False
        (root / "events").write_text("\n".join(map(json.dumps, rows)))
        (root / "exit-code").write_text(str(exit_code if index else 0))
        commit(root, "fixture")
    flutter = tmp_path / "flutter"
    flutter.write_text('#!/bin/sh\nif [ "$1" = test ]; then cat events; exit "$(cat exit-code)"; fi\n')
    flutter.chmod(0o755)
    out = tmp_path / "result.json"
    # Keep the Git binary already selected by the isolated runner.
    git_dir = Path(shutil.which("git")).parent
    tool_path = os.pathsep.join((str(tmp_path), str(git_dir), os.defpath))
    result = subprocess.run([sys.executable, str(HARNESS / "flutter_evidence.py"),
                             "--reference", str(ref), "--candidate", str(candidate), "--output", str(out)],
                            env=dict(os.environ, PATH=tool_path),
                            capture_output=True)
    assert (result.returncode == 0) == (exit_code == 0)
    assert out.is_file()
    body = out.read_text()
    artifact = json.loads(body)
    assert "runs" in artifact and set(artifact["runs"]) == {"reference", "candidate"}
    for key, expected in (("reference", 0), ("candidate", exit_code)):
        run = artifact["runs"][key]
        assert run["exit_code"] == expected
        assert run["sha"] == artifact[key]
        if not expected:
            assert completed(run["events"], run["exit_code"]) == {"test/a_test.dart::saves a draft"}
        else:
            assert any(event["type"] == "error" for event in run["events"])
    assert "redacted-log-marker" not in body and str(tmp_path) not in body


@pytest.mark.parametrize("fault", ["none", "truncated", "summary", "attempt", "observer", "same-id"])
def test_flutter_review_checks_remote_processes(monkeypatch, fault):
    import review_gate as gate

    assert hasattr(gate, "verified_flutter"), "review must replay the authenticated Flutter artifact"
    base, head = "b" * 40, "a" * 40
    case = "test/a_test.dart::saves a draft"
    record = dict(reference=base, candidate=head, baseline=[case], completed=[case],
                  ci_run_id="31", ci_run_attempt="2", policy_sha=base,
                  runs={role: dict(id=role, sha=sha, events=events(), exit_code=0, stream_complete=True)
                        for role, sha in (("reference", base), ("candidate", head))})
    if fault == "truncated":
        record["runs"]["candidate"]["events"].pop()
    if fault == "summary":
        record["completed"] = []
    if fault == "attempt":
        record["ci_run_attempt"] = "1"
    if fault == "observer":
        record["policy_sha"] = head
    if fault == "same-id":
        record["runs"]["candidate"]["id"] = "reference"
    meta = dict(id=77, run_id=31, attempt=2, digest="fixture")
    monkeypatch.setattr(gate, "artifact_record", lambda *args: (record, meta))
    found = gate.verified_flutter({"id": 31, "run_attempt": 2}, base, head, base)
    assert found == (meta if fault == "none" else None)
