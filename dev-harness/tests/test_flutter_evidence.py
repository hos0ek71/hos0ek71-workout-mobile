"""Malformed or partial machine output must never close the Flutter gate."""
import pytest

from support import HARNESS


def events():
    return [
        {"type":"start"}, {"type":"suite","suite":{"id":0,"path":"/repo/test/a_test.dart"}},
        {"type":"testStart","test":{"id":1,"suiteID":0,"name":"saves a draft"}},
        {"type":"testDone","testID":1,"result":"success","skipped":False,"hidden":False},
        {"type":"done","success":True},
    ]


@pytest.mark.parametrize("fault", ["none","empty","skip","failed","missing","duplicate","truncated","after_done","exit"])
def test_machine_events_require_each_completed_case(fault):
    assert (HARNESS / "flutter_evidence.py").is_file(), "WO_DART_EVENTS"
    from flutter_evidence import completed
    rows = events()
    if fault == "none":
        assert completed(rows, 0) == {"test/a_test.dart::saves a draft"}
        return
    if fault == "empty":
        rows = [rows[0], rows[-1]]
    if fault == "skip":
        rows[3]["skipped"] = True
    if fault == "failed":
        rows[3]["result"] = "failure"
    if fault == "missing":
        rows.pop(3)
    if fault == "duplicate":
        rows.insert(4, rows[3])
    if fault == "truncated":
        rows.pop()
    if fault == "after_done":
        rows.append(rows[1])
    with pytest.raises(ValueError):
        completed(rows, int(fault == "exit"))
