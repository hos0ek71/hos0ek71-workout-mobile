"""Run Flutter with fresh stdout and compare each completed case to the reference checkout."""
import argparse
import json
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


def execute(root):
    subprocess.run(["flutter", "pub", "get", "--enforce-lockfile"], cwd=root, check=True)
    run = subprocess.run(["flutter", "test", "--machine", "--no-pub", "test"],
                         cwd=root, stdout=subprocess.PIPE, timeout=600, text=True)
    return completed(machine_rows(run.stdout), run.returncode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.reference.resolve() == args.candidate.resolve():
        parser.error("provide two separate checkouts")
    old = execute(args.reference)
    new = execute(args.candidate)
    if old - new:
        raise ValueError(f"{len(old-new)} previously passing cases missing")
    refs = [subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
            for root in (args.reference, args.candidate)]
    with args.output.open("x") as file:
        json.dump({"execution_id": uuid4().hex, "reference": refs[0], "candidate": refs[1],
                   "baseline": sorted(old), "completed": sorted(new)}, file, indent=2)
