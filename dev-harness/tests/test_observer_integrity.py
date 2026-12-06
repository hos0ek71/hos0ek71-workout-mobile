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
