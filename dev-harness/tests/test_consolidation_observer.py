"""Exercise the real pytest observer with two unittest subtests in fresh processes."""

import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def test_subtest_evidence_tracks_success_and_failure(tmp_path):
    observer = ROOT / "dev-harness/pytest_observer.py"
    if not observer.exists():
        # The bootstrap test-only commit predates the target runner.
        observer = Path(__file__).parent / "fixtures/consolidation_reference_observer.py"
    for should_fail in (False, True):
        folder = tmp_path / ("failure" if should_fail else "success")
        folder.mkdir()
        test = folder / "test_sample.py"
        test.write_text(
            "import unittest\n"
            "class WorkoutExample(unittest.TestCase):\n"
            "    def test_sets(self):\n"
            "        for number in (1, 2):\n"
            "            with self.subTest(number=number):\n"
            f"                self.assertTrue(number != 2 or not {should_fail})\n"
        )
        output = folder / "result.json"
        request = folder / "request.json"
        request.write_text(json.dumps({"root": str(folder), "out": str(output), "markers": {},
                                      "argv": ["--rootdir", str(folder), "-q", str(test)]}))
        run = subprocess.run([sys.executable, "-I", str(observer), str(request)],
                             cwd=folder, capture_output=True, timeout=45)
        assert run.returncode == int(should_fail)
        events = json.loads(output.read_text())
        parent = "test_sample.py::WorkoutExample::test_sets"
        assert events["nodes"] == [parent]
        rows = events.get("subtests", [])
        assert len(rows) == 2, "WO_SUBTEST_OBSERVATION"
        assert not events["invalid"]
        assert {row["nodeid"] for row in rows} == {parent}
        ids = {row["id"] for row in rows}
        assert len(ids) == 2 and all(re.fullmatch(r"[0-9a-f]{64}", value) for value in ids)
        assert sorted(row["outcome"] for row in rows) == (
            ["failed", "passed"] if should_fail else ["passed", "passed"])
        if not should_fail:
            success_ids = ids
        else:
            assert ids == success_ids
