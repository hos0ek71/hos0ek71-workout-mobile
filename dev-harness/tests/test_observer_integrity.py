import pytest
from support import api


def test_junit_reader_rejects_document_type(tmp_path):
    gate = api("test_gate", 7)
    assert hasattr(gate, "junit_cases"), "WO_JUNIT_INPUT"
    xml = tmp_path / "result.xml"
    xml.write_text("<!DOCTYPE testsuite><testsuite/>")
    with pytest.raises(ValueError):
        gate.junit_cases(xml)


@pytest.mark.parametrize("ids", [[], ["a", "a"], ["b"]])
def test_recorded_subtest_cannot_disappear_or_repeat(ids):
    gate = api("test_gate", 7)
    assert hasattr(gate, "covers_subtests"), "WO_SUBTEST_COVERAGE"
    rows = [dict(nodeid="suite::test", id=value, outcome="passed") for value in ids]
    assert not gate.covers_subtests({"suite::test": ["a"]}, rows)


def test_independent_replay_compares_subtest_outcomes():
    gate = api("review_gate", 7)
    run = dict(id="run1", sha="a"*40, profile="workout", collection=False, exit_code=0,
               status="PASS", outcomes={"suite::test": "PASS"}, collected=["suite::test"],
               junit_cases=1, junit_outcomes={"suite::test": ["passed"]})
    row = dict(nodeid="suite::test", id="a"*64, outcome="passed")
    observed = gate.run_evidence({"runs": [dict(run, subtests=[row])]})
    missing = gate.run_evidence({"runs": [dict(run, subtests=[])]})
    assert missing != observed, "WO_SUBTEST_ARTIFACT"


def test_evidence_hides_host_shaped_parameters():
    gate = api("test_gate", 7)
    label = "example.invalid"
    assert label not in gate.safe_node("tests/test_preview.py::test_host[" + label + "]")


def test_workout_ignore_file_uses_workout_repository_checks():
    gate = api("test_gate", 7)
    workflows = gate.required_workflows([".gitignore"])
    assert set(workflows) == {"dev-gate.yml", "security.yml"}
