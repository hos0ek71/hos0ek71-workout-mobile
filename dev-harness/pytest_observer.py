"""Private subprocess adapter. Export identifiers and outcomes, never assertion values."""

from collections import Counter
import hashlib
import re
import json
import sys
from pathlib import Path

import pytest
from _pytest.subtests import SubtestReport


class Observer:
    def __init__(self, markers):
        self.markers = markers
        self.nodes = []
        self.phases = {}
        self.invalid = False
        self.matched = {}
        self.subtests = []
        self.occurrences = Counter()

    def pytest_collection_finish(self, session):
        self.nodes = [t.nodeid for t in session.items]
        for item in session.items:
            item.user_properties.append(("dh_node", item.nodeid))

    def pytest_deselected(self, items):
        self.invalid = True

    def pytest_collectreport(self, report):
        if report.failed or report.skipped:
            self.invalid = True

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        outcome = yield
        rep = outcome.get_result()
        if not hasattr(rep, "wasxfail") and rep.failed and call.when == "call" and call.excinfo is not None:
            exc = call.excinfo.value
            if isinstance(exc, AssertionError):
                message = str(exc).splitlines()
                if message and message[0] in self.markers.get(item.nodeid, []):
                    rep.dh_marker = message[0]

    def pytest_runtest_logreport(self, report):
        if isinstance(report, SubtestReport):
            context = report.context
            # Expiry/not-before are generated from the clock in the OAuth regression corpus.
            params = {key: re.sub(r"('(exp|nbf)': )-?\d+", r"\1<clock>", value)
                      for key, value in context.kwargs.items()}
            identity = json.dumps([report.nodeid, context.msg, params], sort_keys=True)
            ordinal = self.occurrences[identity]
            self.occurrences[identity] += 1
            digest = hashlib.sha256(f"{identity}:{ordinal}".encode()).hexdigest()
            self.subtests.append({"nodeid": report.nodeid, "id": digest, "outcome": report.outcome})
            return
        status = report.outcome
        if hasattr(report, "wasxfail"):
            status = "xpass" if report.passed else "xfail"
        elif hasattr(report, "dh_marker"):
            status = "expected_assertion"
            self.matched[report.nodeid] = report.dh_marker
        phases = self.phases.setdefault(report.nodeid, {})
        if report.when in phases:
            self.invalid = True
        phases[report.when] = status


if __name__ == "__main__":
    config = json.loads(Path(sys.argv[1]).read_text())
    observer = Observer(config["markers"])
    sys.path[:0] = [str(Path.cwd()), config["root"]]
    rc = pytest.main(config["argv"], plugins=[observer])
    Path(config["out"]).write_text(
        json.dumps(
            dict(
                nodes=observer.nodes,
                phases=observer.phases,
                subtests=observer.subtests,
                invalid=observer.invalid,
                matched=observer.matched,
            )
        )
    )
    sys.exit(rc)
