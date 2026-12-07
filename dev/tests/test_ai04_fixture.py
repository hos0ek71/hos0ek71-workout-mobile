"""Synthetic UI → generated proposals → the existing account-scoped confirmation store."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from psycopg.types.json import Jsonb

from dev.server import make_app, synthetic_actor
from backend.postgres_store import owner_key
from dev.tests.test_adapter import local_client, post


def counts(app):
    with synthetic_actor(), app.state.service.store.connect() as conn:
        owner = owner_key()
        version, routines = app.state.service.store._current_routines(conn, owner)
        proposals = conn.execute('SELECT count(*) FROM workout_private_routine_proposals WHERE owner=%s',
                                 (owner,)).fetchone()[0]
        analyses = conn.execute('SELECT count(*) FROM workout_private_routine_reviews WHERE owner=%s',
                                (owner,)).fetchone()[0]
        bench = next(r for r in next(r for r in routines if r['id'] == 'PUSH B')['exercises']
                     if r['name'] == '벤치프레스')
        return version, proposals, analyses, bench['rest_seconds']


def request(client):
    preset = client.get('/dev/status').json()['review_profiles'][0].copy()
    routine = preset.pop('routine')
    return {'routine': routine, 'profile': preset}


def test_fixture_subset_approval_and_replay(monkeypatch):
    monkeypatch.setenv('WORKOUT_ROUTINE_REVIEW_EXPERIMENT', 'ai04')
    api = make_app(review=True)
    with local_client(api) as client:
        page = client.get('/app')
        assert page.status_code == 200 and 'routine-review.js' in page.text and 'clerk.browser' not in page.text
        payload = request(client)
        version, proposals, analyses, initial_rest = counts(api)
        report = post(client, 'routine-review/analyze', payload)
        assert report['recommendation']['source'] == 'gemma_mock'
        assert len(report['axes']) == 6
        changes = {row['kind']: row for row in report['candidates']}
        assert set(changes) == {'rest_seconds', 'position'}
        assert counts(api) == (version, proposals, analyses + 1, initial_rest)
        selected = {'analysis_id': report['analysis_id'], 'selection_revision': 0,
                    'selected_ids': [changes['rest_seconds']['id']]}
        preview = post(client, 'routine-review/preview', selected)
        assert preview == post(client, 'routine-review/preview', selected)
        assert counts(api) == (version, proposals + 1, analyses + 1, initial_rest)
        confirmation = {'proposal_token': preview['result']['token']}
        assert not post(client, 'agent/confirm', confirmation)['already_applied']
        assert post(client, 'agent/confirm', confirmation)['already_applied']
        assert counts(api) == (version + 1, proposals + 1, analyses + 1, 180)
        with synthetic_actor():
            plan = api.state.service.routine('PUSH B')
            assert plan['exercises'][1]['name'] == '벤치프레스'
        assert client.post('/api/routine-review/analyze', json=payload).status_code == 409


def test_modified_fixture_never_sends_and_inflight_change_is_stale(monkeypatch):
    monkeypatch.setenv('WORKOUT_ROUTINE_REVIEW_EXPERIMENT', 'ai04')
    api = make_app(review=True)
    entered, release = Event(), Event()
    with local_client(api) as client:
        payload = request(client)
        runner = api.state.review.analyzer
        original = runner.transport.complete
        calls = []

        async def block(body, timeout):
            calls.append(1)
            entered.set()
            assert release.wait(3)
            return await original(body, timeout)

        monkeypatch.setattr(runner.transport, 'complete', block)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(client.post, '/api/routine-review/analyze', json=payload)
            try:
                assert entered.wait(3)
                with synthetic_actor(), api.state.service.store.connect() as conn:
                    conn.execute("SET LOCAL lock_timeout='500ms'")
                    owner = owner_key()
                    api.state.service.store._lock_workout(conn, owner)
                    conn.execute('INSERT INTO workout_private_records '
                                 '(owner, workout_date, routine, exercise, memo, record) '
                                 'VALUES (%s,%s,%s,%s,%s,%s)', (owner, '2026-12-03', 'PUSH B',
                                 '벤치프레스', '합성 메모', Jsonb({'reps': [12], 'unit': 'kg'})))
            finally:
                release.set()
            assert future.result().status_code == 409
        assert client.post('/api/routine-review/analyze', json=payload).status_code == 409
        assert calls == [1] and counts(api)[1:3] == (0, 0)


def test_failure_preserves_observations_without_proposal(monkeypatch):
    from backend.agent_provider import ProviderError
    monkeypatch.setenv('WORKOUT_ROUTINE_REVIEW_EXPERIMENT', 'ai04')
    api = make_app(review=True)
    with local_client(api) as client:
        payload = request(client)

        async def reject(body, timeout):
            raise ProviderError('agent_quota_exhausted')

        monkeypatch.setattr(api.state.review.analyzer.transport, 'complete', reject)
        result = post(client, 'routine-review/analyze', payload)
        assert result['recommendation']['status'] == 'model_error'
        assert len(result['axes']) == 6 and not result['candidates']
        assert not counts(api)[1]
        altered = {'routine': payload['routine'], 'profile': {**payload['profile'], 'priority': 'arms'}}
        assert client.post('/api/routine-review/analyze', json=altered).status_code == 400
