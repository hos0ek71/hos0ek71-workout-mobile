"""Integration invariants for the three Workout adapters. All data here is synthetic."""

import asyncio
from contextlib import contextmanager
from datetime import date
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def mobile(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from dev import server

    return server


def test_mobile_loads_the_single_server_domain():
    # A fresh interpreter observes the normal dev import path without pytest's backend in sys.modules.
    program = """
import inspect, json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from dev.server import make_app
from backend import neon_service, progress, routine_review_analysis, service
make_app()
print(json.dumps([str(Path(inspect.getfile(module)).resolve().relative_to(Path.cwd()))
                  for module in (neon_service, progress, routine_review_analysis, service)]))
"""
    result = subprocess.run([sys.executable, "-I", "-c", program], cwd=ROOT,
                            text=True, capture_output=True, check=True, timeout=40)
    actual = json.loads(result.stdout)
    names = ("neon_service", "progress", "routine_review_analysis", "service")
    expected = [f"workout-mcp/backend/{name}.py" for name in names]
    assert actual == expected, "WO_SINGLE_DOMAIN"
    assert not any((ROOT / "python/workout/backend").glob("*.py")), "WO_DUPLICATE_DOMAIN"


def test_mixed_weight_goal_and_history_use_distinct_wire_types(mobile):
    from backend.neon_service import NeonWorkoutService

    record = {"weight": None, "weights": ["40", "42.5", "42.5"], "unit": "kg",
              "bodyweight": False, "reps": [9, 8, 7]}
    rows = [{"date": "2026-11-26", "record": record}]
    insight = NeonWorkoutService._insights("스쿼트", rows, (3, 6, 12), date(2026, 11, 27))
    assert insight["history"]["reps"] == [9, 8, 7]
    assert insight["history"]["weight"] is None
    assert [(s["weight"], s["reps"]) for s in insight["goal"]] == [
        ("40", "10"), ("42.5", "9"), ("42.5", "7")]
    assert insight["progress"]["latest"]["total"] == 24


def test_development_cluster_rejects_inherited_routing(mobile, monkeypatch):
    from dev.cluster import disposable_postgres

    monkeypatch.setenv("PGSERVICE", "synthetic-foreign-route")
    with pytest.raises(RuntimeError, match=r"PG\*"):
        with disposable_postgres():
            pytest.fail("an inherited PG setting opened the development cluster")


def test_private_chat_does_not_consult_provider_or_executor(mobile):
    from backend.agent_engine import AgentEngine
    from backend.agent_public import public_message

    provider, executor = Mock(), Mock()
    provider.infer = AsyncMock()
    engine = AgentEngine(provider, executor, (), public_lookup=public_message)
    result = asyncio.run(engine.chat("합성 개인 메모: 어제 운동은 어려웠음"))
    assert result["state"] == "needs_clarification"
    provider.infer.assert_not_awaited()
    assert not executor.method_calls


@contextmanager
def account(subject, issuer):
    from mcp.server.auth.middleware.auth_context import auth_context_var
    from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
    from mcp.server.auth.provider import AccessToken

    actor = AccessToken(token="fixture", client_id="fixture", scopes=[], subject=subject,
                        claims={"iss": issuer})
    previous = auth_context_var.set(AuthenticatedUser(actor))
    try:
        yield
    finally:
        auth_context_var.reset(previous)


def test_same_revision_retry_and_owner_isolation_in_postgres(mobile):
    from backend.neon_service import NeonWorkoutService
    from backend.postgres_store import PostgresWorkoutStore
    from backend.workbook import Blocked

    dsn = os.environ["WORKOUT_TEST_POSTGRES_DSN"]
    assert re.fullmatch(r"postgresql://postgres@127\.0\.0\.1:[1-9]\d{0,4}/postgres", dsn)
    assert not any(name.startswith("PG") for name in os.environ)

    class IsolatedStore(PostgresWorkoutStore):
        # Only the transport is supplied by the runner. Exercise real SQL, locks and owner derivation.
        def connect(self):
            return psycopg.connect(dsn, connect_timeout=3)

    store = IsolatedStore(dsn)
    store.initialize()
    svc = NeonWorkoutService(store)
    key, subject = "v1:PUSH:synthetic", uuid4().hex
    data = {"records": [], "memo": "합성"}
    with account(subject, "https://a.invalid"):
        assert svc.draft(key)["revision"] == 0
        saved = svc.save_draft(key, 0, data)
        assert saved["revision"] == 1 and svc.save_draft(key, 0, data) == saved
        with pytest.raises(Blocked):
            svc.save_draft(key, 0, {"memo": "conflict"})
        assert svc.draft(key)["data"] == data
    with account(subject, "https://b.invalid"):
        assert svc.draft(key) == {"id": key, "revision": 0, "data": None}


def test_local_review_computes_six_axes_with_no_history(mobile):
    from backend.routine_review_analysis import analyze

    exercise = {"name": "벤치프레스", "sets": 3, "reps_min": 8, "reps_max": 12, "rest_seconds": 90}
    snapshot = {"today": "2026-12-09", "base_version": 0, "routine": "PUSH",
                "routines": [{"id": "PUSH", "exercises": [exercise]}], "records": []}
    report = analyze(snapshot, {"goal": "maintenance", "priority": "balanced", "weekly_plan": ["PUSH"]})
    assert sorted(axis["axis"] for axis in report["axes"]) == [
        "balance", "composition", "frequency", "progression", "targets", "volume"]
    assert report["source"] == "local"
    assert not report["candidates"]
