"""Run old → candidate → old against a private, freshly initialized synthetic database."""

import argparse
from datetime import date, timedelta
import json
import os
from pathlib import Path
import subprocess
import sys

SOURCE_SHA = "e234ddcead98c3fa4c068074f992e6ccf3b6d2e9"
ISSUER = "https://roundtrip.invalid"
RESOURCE = "https://workout.invalid/mcp"


def git_sha(root):
    status = subprocess.check_output(["git", "-C", root, "status", "--porcelain", "-uall"], text=True)
    assert not status, "use a clean checkout for the compatibility test"
    return subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()


def run_revision(root, python, phase, data):
    # No credentials or remote configuration pass into either application.
    env = {k: os.environ[k] for k in ("PATH", "TMPDIR", "LANG") if k in os.environ}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([python, "-I", __file__, "--phase", phase], cwd=root / "workout-mcp",
                          env=env, input=json.dumps(data), text=True, stdout=subprocess.PIPE, check=True)
    return json.loads(proc.stdout)


def exercise_revision(phase, state):
    sys.path.insert(0, str(Path.cwd()))
    from fastapi.testclient import TestClient
    from mcp.server.auth.middleware.auth_context import auth_context_var
    from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
    from mcp.server.auth.provider import AccessToken
    from psycopg.conninfo import conninfo_to_dict
    from app import create_app
    from backend.neon_service import NeonWorkoutService
    from backend.postgres_store import PostgresWorkoutStore, owner_key

    dsn = state["dsn"]
    params = conninfo_to_dict(dsn)
    socket_dir = Path(params["host"])
    assert socket_dir.is_absolute() and (socket_dir / "workout-synthetic-cluster").is_file()
    assert params == {"host": str(socket_dir), "port": "5432", "dbname": "postgres",
                      "user": "tester", "passfile": str(socket_dir / "empty.pgpass")}
    assert not any(key.startswith("PG") for key in os.environ)
    client = TestClient(create_app(dsn, issuer=ISSUER, resource_url=RESOURCE), base_url="https://workout.invalid")
    try:
        discovery = client.get("/.well-known/oauth-protected-resource/mcp").json()
        assert discovery["resource"] == RESOURCE and discovery["authorization_servers"] == [ISSUER]
        assert client.post("/api/tool", json={"name": "open_workout"}).status_code == 401
    finally:
        client.close()
    token = AccessToken(token="fixture", client_id="fixture", scopes=[], subject="roundtrip", claims={"iss": ISSUER})
    auth_context_var.set(AuthenticatedUser(token))
    store = PostgresWorkoutStore(dsn)
    store.initialize()
    service = NeonWorkoutService(store)
    draft_id = "roundtrip"
    def record(day):
        return {"routine": "LEG", "date": day, "records": [{"name": "스쿼트", "sets": [
            {"weight": "40", "unit": "kg", "reps": "9"}]}]}
    if phase == "prepare":
        assert service.save_draft(draft_id, 0, {"memo": "synthetic"})["revision"] == 1
        state["old_token"] = service.prepare(record(state["day1"]))["token"]
    else:
        assert service.draft(draft_id) == {"id": draft_id, "revision": 1, "data": {"memo": "synthetic"}}
        old_receipt = service.commit(state["old_token"])
        assert old_receipt["state"] == "verified"
        if phase == "candidate":
            state["old_receipt"] = old_receipt
            assert service.commit(state["old_token"]) == old_receipt
            state["new_token"] = service.prepare(record(state["day2"]))["token"]
        else:
            assert old_receipt == state["old_receipt"]
            new_receipt = service.commit(state["new_token"])
            assert new_receipt["state"] == "verified" and service.commit(state["new_token"]) == new_receipt
            assert service.prepare(record(state["day2"]))["state"] == "duplicate"
    with store.connect() as connection:
        count = connection.execute("SELECT count(*) FROM workout_private_records WHERE owner=%s",
                                   (owner_key(),)).fetchone()[0]
    assert count == {"prepare": 0, "candidate": 1, "rollback": 2}[phase]
    assert store.current_routines()[0] == 0
    return state


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--head")
    parser.add_argument("--source-python", default=sys.executable)
    parser.add_argument("--phase", choices=("prepare", "candidate", "rollback"))
    args = parser.parse_args()
    if args.phase:
        print(json.dumps(exercise_revision(args.phase, json.load(sys.stdin))))
        return
    if not args.source or not args.candidate or not args.head:
        parser.error("--source, --candidate and --head are required")
    source, candidate = args.source.resolve(), args.candidate.resolve()
    assert git_sha(source) == SOURCE_SHA and git_sha(candidate) == args.head
    sys.path.insert(0, str(candidate))
    from dev.cluster import disposable_postgres

    with disposable_postgres() as dsn:
        day = date.today() - timedelta(days=1)
        state = {"dsn": dsn, "day1": (day - timedelta(days=1)).isoformat(), "day2": day.isoformat()}
        state = run_revision(source, args.source_python, "prepare", state)
        state = run_revision(candidate, sys.executable, "candidate", state)
        run_revision(source, args.source_python, "rollback", state)
    print("source -> candidate -> source passed, confirmed rows 0 -> 1 -> 2")


if __name__ == "__main__":
    main()
