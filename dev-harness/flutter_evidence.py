"""Run Flutter with fresh stdout and compare each completed case to the reference checkout."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4


def completed(events, exit_code):
    suites, active, closed, cases = {}, {}, set(), set()
    started = ended = False
    for event in events:
        kind = event["type"]
        if ended or (not started and kind != "start"):
            raise ValueError("unexpected event outside the test run")
        if kind == "start":
            if started:
                raise ValueError("duplicate start")
            started = True
        elif kind == "suite":
            suite = event["suite"]
            path = re.search(r"(?:^|/)((?:integration_test|test)/[^:]+\.dart)$", suite["path"])
            if not path or suite["id"] in suites:
                raise ValueError("unknown or duplicate suite")
            suites[suite["id"]] = path[1]
        elif kind == "testStart":
            test = event["test"]
            if test["id"] in active or test["suiteID"] not in suites:
                raise ValueError("unknown suite or duplicate test")
            active[test["id"]] = (suites[test["suiteID"]], test["name"])
        elif kind == "testDone":
            index = event["testID"]
            if index not in active or index in closed or event["result"] != "success" or event["skipped"]:
                raise ValueError("failed, skipped or duplicate test")
            closed.add(index)
            path, name = active[index]
            if event["hidden"] and name.startswith("loading "):
                continue
            identity = path + "::" + name
            if event["hidden"] or identity in cases:
                raise ValueError("unexpected hidden or duplicate case")
            cases.add(identity)
        elif kind == "error":
            raise ValueError("runner reported an error")
        elif kind == "done":
            ended = event["success"] is True
            if not ended:
                raise ValueError("runner did not succeed")
    if exit_code or not ended or not cases or set(active) != closed:
        raise ValueError("incomplete Flutter run")
    return cases


def machine_rows(output):
    for line in output.splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        if isinstance(value, list):
            if not value or any(item.get("event") != "test.startedProcess" for item in value):
                raise ValueError("unrecognized Flutter tool message")
            continue
        yield value


def public_event(event):
    """Keep the machine fields used for adjudication, excluding logs, stacks and local paths."""
    kind = event["type"]
    if kind == "suite":
        suite = event["suite"]
        path = re.search(r"(?:^|/)((?:integration_test|test)/[^:]+\.dart)$", suite["path"])
        if not path:
            raise ValueError("unrecognized suite path")
        return {"type": kind, "suite": {"id": suite["id"], "path": path[1]}}
    if kind == "testStart":
        test = event["test"]
        name = test["name"]
        if name.startswith("loading "):
            name = "loading " + Path(name[8:]).name
        return {"type": kind, "test": {"id": test["id"], "suiteID": test["suiteID"], "name": name}}
    fields = {
        "testDone": ("testID", "result", "skipped", "hidden"),
        "error": ("testID",),
        "done": ("success",),
    }
    # Runner auxiliary events carry no adjudication fields. Retain their order
    # so even a print after the terminal event is detected during replay.
    return {"type": kind, **{key: event[key] for key in fields.get(kind, ())}}


def execute(root, sha):
    subprocess.run(["flutter", "pub", "get", "--enforce-lockfile"], cwd=root, check=True)
    proc = subprocess.run(["flutter", "test", "--machine", "--no-pub", "test"],
                          cwd=root, stdout=subprocess.PIPE, timeout=600, text=True)
    run = {"id": uuid4().hex, "sha": sha, "events": [], "exit_code": proc.returncode,
           "stream_complete": False}
    try:
        for row in machine_rows(proc.stdout):
            run["events"].append(public_event(row))
        run["stream_complete"] = True
    except (KeyError, TypeError, ValueError):
        pass  # Preserve the observed prefix and the real exit code for a failed job.
    return run


def replay(record, reference, candidate):
    """Derive the completed case sets again from the two recorded executions."""
    runs = record["runs"]
    if set(runs) != {"reference", "candidate"}:
        raise ValueError("missing Flutter process")
    case_sets = []
    seen = set()
    for role, sha in (("reference", reference), ("candidate", candidate)):
        run = runs[role]
        if (run["sha"] != sha or record[role] != sha or run["stream_complete"] is not True
                or not run["id"] or run["id"] in seen or type(run["exit_code"]) is not int):
            raise ValueError("mismatched Flutter execution")
        seen.add(run["id"])
        case_sets.append(completed(run["events"], run["exit_code"]))
    old, new = case_sets
    if old - new:
        raise ValueError(f"{len(old-new)} previously passing cases missing")
    return sorted(old), sorted(new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--policy-sha")
    args = parser.parse_args()
    if args.reference.resolve() == args.candidate.resolve():
        parser.error("provide two separate checkouts")
    record = {"execution_id": uuid4().hex, "runs": {}, "policy_sha": args.policy_sha,
              "ci_run_id": os.environ.get("GITHUB_RUN_ID"),
              "ci_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT")}
    try:
        for role, root in (("reference", args.reference), ("candidate", args.candidate)):
            sha = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
            record[role] = sha
            record["runs"][role] = execute(root, sha)
        record["baseline"], record["completed"] = replay(record, record["reference"], record["candidate"])
    finally:
        with args.output.open("x") as file:
            json.dump(record, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
