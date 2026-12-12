"""WO-DB-01. A new private schema for each synthetic PostgreSQL scenario."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from contextvars import copy_context
from datetime import date, datetime, timedelta, timezone
from itertools import product
import json
import os
import random
from uuid import uuid4

import httpx
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
import pytest

from backend import routines
from backend.neon_service import NeonWorkoutService
from backend.postgres_store import PostgresWorkoutStore, owner_key
from backend.routine_review_service import RoutineReviewService, _fingerprint
from backend.routine_review_store import ReviewStore
from backend.service import today
from backend.workbook import Blocked
from test_consolidation_contract import account
from test_equipment import apply_options, draft_for, SLOT, LIFE, NAUTILUS
from test_routine_review_selection import candidates, PROFILE
from test_web import make_app, ORIGIN

BENCH = '벤치프레스'
DAY = '2026-12-12'
PUSH = 'PUSH B'
UTC = timezone.utc


def parallel(*jobs):
    with ThreadPoolExecutor(len(jobs)) as pool:
        futures = [pool.submit(copy_context().run, job) for job in jobs]
        return [f.exception() or f.result() for f in futures]


@pytest.fixture
def db():
    dsn = os.environ['WORKOUT_TEST_POSTGRES_DSN']
    schema = 'sessions_' + uuid4().hex
    with psycopg.connect(dsn) as c:
        c.execute(sql.SQL('create schema {}').format(sql.Identifier(schema)))
    try:
        store = PostgresWorkoutStore(
            psycopg.conninfo.make_conninfo(dsn, options='-csearch_path=' + schema)
        )
        store.initialize()
        with account('a', 'synthetic'):
            yield NeonWorkoutService(store)
    finally:
        with psycopg.connect(dsn) as c:
            c.execute(sql.SQL('drop schema {} cascade').format(sql.Identifier(schema)))


def rows(db, query, *args):
    with db.store.connect() as c:
        return c.execute(query, args).fetchall()


def install(db):
    # The schema must be installed by a separate admin operation, never on normal app startup.
    if hasattr(db.store, 'install_history'):
        db.store.install_history()
    assert rows(db, "select to_regclass('workout_private_sessions') is not null") == [
        (True,)
    ], 'SESSION_SCHEMA'
    from backend import session_db

    return session_db


def bench(day=DAY, n=10):
    return dict(
        date=day,
        routine=PUSH,
        records=[
            dict(
                name=BENCH,
                sets=[dict(weight='40', reps=str(n), unit='kg') for _ in range(3)],
            )
        ],
    )


def save(db, payload):
    return db.commit(db.prepare(payload)['token'])


def test_limits(db):
    for n in (0, 1, 5, 6):
        data = db.list_routines()['routines']
        next(r for r in data if r['exercises'])['exercises'][0]['sets'] = n
        with pytest.raises(Blocked) if n in (0, 6) else nullcontext():
            routines.validate(data)
    for length, reps in product([0, 1, 20, 21], [0, 1, 500, 501]):
        p = bench(n=reps)
        rec = p['records'][0]
        rec['sets'] = rec['sets'][:1] * length
        if 1 <= length <= 20 and 1 <= reps <= 500:
            assert db.prepare(p)['state'] == 'prepared'
        else:
            with pytest.raises(Blocked):
                db.prepare(p)
    assert rows(db, 'select count(*) from workout_private_confirmations') == [(4,)]
    assert rows(db, 'select count(*) from workout_private_records') == [(0,)]


def test_draft_cas(db):
    key = 'v1:PULL B:' + DAY
    data = dict(equipment_drafts={LIFE: [1], NAUTILUS: [2]}, unassigned=[3])
    for i in range(4):
        assert db.save_draft(key, i, dict(data, memo=str(i)))['revision'] == i + 1
    with pytest.raises(Blocked):
        db.save_draft(key, 3, {'memo': 'stale'})
    assert db.draft(key)['data'] == dict(data, memo='3')


def test_token_clock(db, monkeypatch):
    with db.store.connect() as c:
        monkeypatch.setattr(db.store, 'connect', lambda: nullcontext(c))
        for i, age in enumerate((899.999, 900, 900.001)):
            token = db.prepare(bench(f'2026-10-0{i + 1}'))['token']
            c.execute(
                "update workout_private_confirmations set created_at=current_timestamp-%s*interval '1 second' where token=%s",
                (age, token),
            )
            if age > 900:
                with pytest.raises(Blocked):
                    db.commit(token)
            else:
                first = db.commit(token)
                c.execute(
                    "update workout_private_confirmations set created_at=current_timestamp-interval '1 day'"
                )
                assert db.commit(token) == first
        assert c.execute('select count(*) from workout_private_records').fetchone() == (
            2,
        )


def test_versions(db):
    def propose(rest, **opts):
        data = db.list_routines()['routines']
        next(r for r in data if r['exercises'])['exercises'][0]['rest_seconds'] = rest
        return db.propose_routines(data, **opts)['token']

    stale = propose(130)
    agent = propose(135, expected_version=0, agent_source='review')
    with pytest.raises(Blocked):
        db.apply_routines(agent)
    with pytest.raises(Blocked):
        db.confirm_agent_proposal(agent, active_sources={'chat'})
    for i in (1, 2):
        assert db.apply_routines(propose(120 + i))['version'] == i
    with pytest.raises(Blocked):
        db.apply_routines(stale)
    original = [db.list_routines(i)['routines'] for i in range(3)]
    restore = db.propose_routines(db.list_routines(1)['restore_routines'])['token']
    assert db.apply_routines(restore)['version'] == 3
    assert db.apply_routines(restore)['already_applied']
    assert db.list_routines()['routines'] == original[1]
    assert [db.list_routines(i)['routines'] for i in range(3)] == original


def test_approval_order(db):
    review = RoutineReviewService(db, analyzer=candidates)
    review.initialize()
    for cancel_first in (True, False):
        result = review.analyze(PUSH, PROFILE)
        aid = result['analysis_id']
        pick = next(c['id'] for c in result['candidates'] if c['kind'] == 'position')
        preview = review.preview(aid, [pick], 0)
        token = preview['result']['token']

        def approve():
            return db.confirm_agent_proposal(token, active_sources={'review'})

        if cancel_first:
            assert review.cancel(aid, 1)['state'] == 'cancelled'
            with pytest.raises(Blocked):
                approve()
        else:
            assert approve()['version'] == 1
            assert review.cancel(aid, 1)['state'] == 'applied'
        assert db.store.current_routines()[0] == int(not cancel_first)


def raw(db, day, rec, name=BENCH, owner=None):
    with db.store.connect() as c:
        c.execute(
            'insert into workout_private_records values(%s,%s,%s,%s,%s,%s)',
            (
                owner or owner_key(),
                day,
                name,
                PUSH,
                'private memo',
                Jsonb({'name': name, 'unit': '', 'bodyweight': False, **rec}),
            ),
        )


def counts(db):
    return tuple(
        rows(
            db,
            sql.SQL('select count(*) from {} where owner=%s').format(
                sql.Identifier('workout_private_' + table)
            ),
            owner_key(),
        )[0][0]
        for table in ('sessions', 'exercise_records', 'set_records')
    )


def test_schema(db):
    assert not rows(db, "select to_regclass('workout_private_sessions')")[0][0]
    if hasattr(db.store, 'install_history'):
        assert parallel(db.store.install_history, db.store.install_history) == [
            None,
            None,
        ]
    install(db)
    assert rows(db, 'select count(*) from workout_private_migration_versions') == [(1,)]
    assert save(db, bench())['state'] == 'verified'
    apply_options(db)
    assert db.store.current_routines()[0] == 1
    assert not rows(db, "select to_regclass('workout_private_routine_reviews')")[0][0]
    db.store.migrate('backfill')
    assert db.store.migrate('audit')['review'] == 'absent'
    rows(
        db,
        "update workout_private_migration_versions set checksum='changed' returning version",
    )
    with pytest.raises(Blocked):
        db.store.install_history()
    assert counts(db) == (1, 1, 3)


def test_keys(db):
    install(db)
    db.store.migrate('backfill')
    save(db, bench())
    assert db.prepare(bench())['state'] == 'duplicate'
    with pytest.raises(Blocked):
        db.prepare(bench(n=9))
    assert counts(db) == (1, 1, 3)
    save(
        db,
        dict(
            date=DAY,
            routine='PULL B',
            records=[dict(name='하이로우', sets=[dict(weight='50', reps='9')])],
        ),
    )
    apply_options(db)
    for option in (LIFE, NAUTILUS):
        p = draft_for(db, option, 35, day=DAY)
        tokens = [db.prepare(p)['token'] for _ in range(2)]
        results = parallel(*(lambda t=t: db.commit(t) for t in tokens))
        assert all(r['state'] == 'verified' for r in results)
        assert db.prepare(p)['state'] == 'duplicate'
    assert counts(db) == (4, 4, 6)
    assert len(db.store.equipment_history([SLOT])) == 2
    with db.store.connect() as c:
        snapshot = ReviewStore(db.store).snapshot(c, owner_key(), 'PULL B', as_of=DAY)
    high = [r for r in snapshot['records'] if r['exercise'] == '하이로우']
    assert len(high) == 3 and {r['date'] for r in high} == {DAY}
    for who, kind, variant, repeat in product(
        [0, 1], ['plain', LIFE, NAUTILUS], ['new', 'same', 'changed'], range(3)
    ):
        with account(str(who), 'keys'):
            day = f'2026-11-0{repeat + 1}'
            if db.store.current_routines()[0] == 0:
                apply_options(db)
            p = bench(day) if kind == 'plain' else draft_for(db, kind, 35, day=day)
            if variant == 'new':
                assert save(db, p)['state'] == 'verified'
            elif variant == 'same':
                assert db.prepare(p)['state'] == 'duplicate'
            else:
                if kind == 'plain':
                    p = bench(day, 11)
                else:
                    p = draft_for(db, kind, 35, day=day)
                    p = db.normalize(p)
                    p['records'][0]['reps'][0] += 1
                with pytest.raises(Blocked):
                    if kind == 'plain':
                        db.prepare(p)
                    else:
                        db.store.prepare(p, 1)
    assert counts(db) == (4, 4, 6)


def test_sets(db):
    rng = random.Random(12012)
    expected = []
    for i in range(100):
        day = date(2026, 1, 1) + timedelta(days=i)
        w = rng.choice(['0', '35.00', '100', None])
        weights = ['35', '30', '30'] if i == 0 else [w] * 3
        unit = ('kg', 'lb', '')[i % 3]
        rec = dict(reps=[10, 9, 8], unit=unit, bodyweight=w == '0')
        rec.update(weights=weights) if i % 2 == 0 else rec.update(weight=w)
        raw(db, day, rec)
        expected.extend(
            (n, None if x is None else float(x), r, unit or 'unspecified')
            for n, (x, r) in enumerate(zip(weights, rec['reps']), 1)
        )
    before = rows(db, 'select * from workout_private_records order by workout_date')
    install(db)
    for _ in range(2):
        db.store.migrate('backfill')
        assert counts(db) == (100, 100, 300)
        assert (
            rows(
                db,
                'select set_no,load,reps,unit_state from workout_private_set_records join workout_private_exercise_records using(owner,record_id) join workout_private_sessions using(owner,session_id) order by workout_date,set_no',
            )
            == expected
        )
    assert before == rows(
        db, 'select * from workout_private_records order by workout_date'
    )
    assert rows(
        db,
        'select distinct performed_at,actual_order,routine_version,status from workout_private_exercise_records join workout_private_sessions using(owner,session_id)',
    ) == [(None, None, None, 'legacy_unknown')]


def test_corrupt(db, capsys):
    raw(db, DAY, dict(reps=[9] * 3, weights=['30', '20'], source='secret-source'))
    install(db)
    with pytest.raises(Blocked) as failure:
        db.store.migrate('backfill')
    assert counts(db) == (0, 0, 0)
    audit = db.store.migrate('audit')
    assert audit['missing'] == 1
    with pytest.raises(Blocked):
        db.store.migrate('read')
    public = json.dumps(audit) + str(failure.value) + str(capsys.readouterr())
    assert not any(v in public for v in ['secret-source', 'private memo', owner_key()])


def test_readback(db):
    day = date.fromisoformat(today())
    for days, n in zip((64, 54, 48, 41, 34, 27), (12, 12, 12, 9, 9, 9)):
        save(db, bench((day - timedelta(days=days)).isoformat(), n))
    apply_options(db)
    opts = draft_for(db, LIFE, 35, day=(day - timedelta(days=1)).isoformat())
    save(db, opts)
    raw(
        db,
        day - timedelta(days=2),
        dict(reps=[9], weight='30', slot_id=SLOT, equipment_id=LIFE),
        '하이로우',
    )
    raw(db, day, dict(reps=[10], weight='35', source='drive-import'), 'OHP')
    raw(db, day + timedelta(days=1), dict(reps=[10], weight='35'), 'OHP')
    with db.store.connect() as c:
        c.execute(
            "insert into workout_private_records select owner,workout_date,'하이로우',routine,memo,jsonb_set(record,'{weights}','[42]') from workout_private_equipment_records"
        )
    review = RoutineReviewService(db)
    review.initialize()

    def observe():
        with db.store.connect() as c:
            snapshot = ReviewStore(db.store).snapshot(c, owner_key(), 'PULL B')
        assert len([r for r in snapshot['records'] if r['routine'] == 'PULL B']) == 1
        report = review.analyze(PUSH, PROFILE)
        return (
            _fingerprint(snapshot),
            db.routine(PUSH),
            db.progress(BENCH),
            report['axes'],
            db.store.last_workout_dates([PUSH, 'PULL B'], day),
        )

    before = observe()
    assert before[2]['exercise']['status']['code'] == 'down'
    assert max(before[-1].values()) == day - timedelta(days=1)
    install(db)
    db.store.migrate('backfill')
    db.store.migrate('read')
    assert observe() == before
    assert db.store.last_workout_dates([PUSH], day + timedelta(days=1))[
        PUSH
    ] == day + timedelta(days=1)


def test_batch(db):
    for n in range(1, 6):
        save(db, bench(f'2026-11-0{n}'))
    install(db)
    with db.store.connect() as c:
        c.execute(
            "alter table workout_private_sessions add constraint stop check(workout_date<>'2026-11-04')"
        )
    with pytest.raises(Blocked):
        db.store.migrate('backfill', size=2)
    assert counts(db) == (2, 2, 6)
    with db.store.connect() as c:
        c.execute('alter table workout_private_sessions drop constraint stop')
    db.store.migrate('backfill', size=2)
    assert counts(db) == (5, 5, 15)
    db.store.migrate('read')
    first = save(db, bench('2026-10-01'))
    db.store.migrate('rollback')
    db.save_draft('arbitrary', 0, {'memo': 'kept'})
    save(db, bench('2026-09-01'))
    db.store.migrate('backfill')
    db.store.migrate('read')
    assert db.draft('arbitrary')['revision'] == 1
    assert counts(db) == (7, 7, 21) and len(db.store.history([BENCH])[BENCH]) == 7
    assert first['state'] == 'verified'
    rows(db, 'update workout_private_set_records set reps=99 returning reps')
    assert db.store.migrate('audit')['different'] > 0
    with pytest.raises(Blocked):
        db.store.migrate('read')


def test_atomic(db):
    apply_options(db)
    p = draft_for(db, LIFE, 35)
    name = next(
        x['name'] for x in db.routine('PULL B')['exercises'] if x['name'] != '하이로우'
    )
    p['records'].insert(0, dict(name=name, sets=[dict(weight='40', reps='8')]))
    install(db)
    db.store.migrate('backfill')
    token = db.prepare(p)['token']
    with db.store.connect() as c:
        c.execute(
            'alter table workout_private_set_records add constraint stop check(reps<>9)'
        )
    with pytest.raises(Blocked):
        db.commit(token)
    assert counts(db) == (0, 0, 0)
    for t in ('records', 'equipment_records'):
        assert rows(
            db,
            sql.SQL('select count(*) from {}').format(
                sql.Identifier('workout_private_' + t)
            ),
        ) == [(0,)]
    assert rows(
        db, 'select result from workout_private_confirmations where token=%s', token
    ) == [(None,)]
    with db.store.connect() as c:
        c.execute('alter table workout_private_set_records drop constraint stop')
    assert db.commit(token) == db.commit(token)
    assert counts(db) == (2, 2, 2)


def setup(db, monkeypatch=None):
    mod = install(db)
    db.store.migrate('backfill')
    db.store.migrate('read')
    db.store.migrate('activate')
    if monkeypatch:
        clock = [datetime(2026, 12, 11, 23, tzinfo=UTC)]
        monkeypatch.setattr(mod, 'now', lambda: clock[0])
        return clock


def start(db, day=DAY, key=None, routine=PUSH):
    return db.session(
        'start',
        routine=routine,
        start_key=key or str(uuid4()),
        **({'day': day, 'mode': 'retrospective'} if day is not False else {}),
    )


def do(db, s, action, **kw):
    return db.session(
        action,
        id=s['id'],
        revision=s['revision'],
        draft_revision=s['draft_revision'],
        **kw,
    )


def item(name=BENCH, ns=(10, 10, 10), weight='40', unit='kg', **kw):
    return dict(
        name=name, sets=[dict(weight=weight, unit=unit, reps=str(n)) for n in ns], **kw
    )


def add(db, s, *items):
    return do(db, s, 'edit', items=list(items), key=str(uuid4()))


def preview(db, s, *indices, recover=False):
    return do(
        db,
        s,
        'preview',
        selected=[s['items'][i]['id'] for i in indices],
        recover=recover,
    )['token']


def confirm(db, token):
    return db.session('commit', token=token)


def log(db, s, *items):
    s = add(db, s, *items)
    return confirm(db, preview(db, s, *range(len(items))))


def hist(db, name=BENCH):
    return db.session('history', name=name)


def test_ownership(db):
    setup(db)
    s = add(db, start(db), item())
    token = preview(db, s, 0)
    for k in ['v1:PUSH B:' + DAY, 'arbitrary', 'v2:' + s['id']]:
        db.save_draft(k, 0, {'memo': 'old'})
        assert db.draft(k)['revision'] == 1
    for issuer, subject in [('other', 'a'), ('synthetic', 'b')]:
        with account(subject, issuer):
            assert not hist(db)['records']
            assert db.draft('v2:' + s['id'])['revision'] == 0
            for call in [
                lambda: db.session('resume', id=s['id']),
                lambda: confirm(db, token),
                lambda: add(db, s, item()),
            ]:
                with pytest.raises(Blocked):
                    call()
    assert db.session('resume', id=s['id'])['items'] == s['items']
    confirm(db, token)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        rows(
            db,
            "insert into workout_private_set_records(owner,record_id,set_no,reps,unit_state) values('foreign',%s,1,1,'kg') returning set_no",
            s['items'][0]['id'],
        )


def test_twice(db):
    setup(db)
    k = str(uuid4())
    s = start(db, key=k)
    assert start(db, key=k)['id'] == s['id']
    with pytest.raises(Blocked):
        start(db, key=k, routine='PULL B')
    a = item(ns=[10, 9], at='08:05')
    a['sets'][0]['weight'] = '35'
    a['sets'][1]['weight'] = '30'
    for v, x in [(s, a), (start(db), item(ns=[12, 10], weight='30', at='19:05'))]:
        do(db, log(db, v, x), 'close')
    h = hist(db)
    assert (
        h['sessions'],
        h['days'],
        h['sets'],
        h['reps'],
        h['volume'],
        h['latest']['total'],
    ) == (2, 1, 4, 41, 1280, 22)


def test_integrity(db):
    setup(db)
    s = start(db)
    for inputs in [
        (item(ns=[]),),
        (item(order=0),),
        (item(order=1), item(order=1)),
        (item(order=-1),),
    ]:
        with pytest.raises(Blocked):
            log(db, s, *inputs)
    log(db, s, item(), item())
    assert counts(db) == (1, 2, 6)
    assert rows(
        db, 'select distinct actual_order from workout_private_exercise_records'
    ) == [(None,)]
    for value in [0, 2, 5]:
        with pytest.raises(psycopg.Error):
            rows(
                db,
                'update workout_private_set_records set set_no=%s where set_no=1 returning set_no',
                value,
            )


def test_partial(db):
    setup(db)
    s = start(db)
    for _ in range(2):
        s = add(db, s, item())
    s = add(db, s, item(), item('OHP', memo='left'))
    t = preview(db, s, 0)
    a = confirm(db, t)
    assert a['draft_revision'] == 4 and a['items'][0]['memo'] == 'left'
    for action in ['close', 'cancel']:
        with pytest.raises(Blocked):
            do(db, a, action)
    b = confirm(db, preview(db, a, 0))
    assert b['draft_revision'] == 5
    closed = do(db, b, 'close')
    assert do(db, b, 'close') == closed
    with pytest.raises(Blocked):
        add(db, closed, item())
    rows(
        db,
        "update workout_private_confirmations set created_at=now()-interval '1 day' returning token",
    )
    assert confirm(db, t) == a
    assert counts(db) == (1, 2, 6)
    assert do(db, start(db), 'cancel')['state'] == 'cancelled'


def test_races(db):
    setup(db)
    s = start(db)
    key = str(uuid4())
    edit = lambda: do(db, s, 'edit', items=[item(), item('OHP')], key=key)
    a = edit()
    assert edit() == a
    with pytest.raises(Blocked):
        add(db, s, item())
    t = preview(db, a, 0)
    b = add(db, a, item(ns=[11] * 3))
    with pytest.raises(Blocked):
        confirm(db, t)
    apply_options(db)
    for own, opened, case, fresh, match in product(
        [True, False],
        [True, False],
        ['valid', 'expired', 'done'],
        [True, False],
        [True, False],
    ):
        x = add(
            db,
            start(db, routine='PULL B'),
            item('하이로우', slot_id=SLOT, equipment_id=LIFE),
        )
        u = preview(db, x, 0)
        prior = confirm(db, u) if case == 'done' else None
        if not opened:
            rows(
                db,
                "update workout_private_sessions set status='closed',closed_at=now() where session_id=%s returning status",
                x['id'],
            )
        if case == 'expired':
            rows(
                db,
                "update workout_private_confirmations set created_at=now()-interval '1 day' where token=%s returning token",
                u,
            )
        if not fresh:
            rows(
                db,
                'update workout_private_session_drafts set revision=revision+1 where session_id=%s returning revision',
                x['id'],
            )
        if not match and not prior:
            rows(
                db,
                "update workout_private_session_drafts set items=jsonb_set(items,'{0,equipment_id}',to_jsonb(%s::text)) where session_id=%s returning revision",
                NAUTILUS,
                x['id'],
            )
        before = counts(db)
        with nullcontext() if own else account('other', 'synthetic'):
            if own and prior:
                assert confirm(db, u) == prior
            elif own and opened and case == 'valid' and fresh and match:
                assert not confirm(db, u)['items']
                continue
            else:
                with pytest.raises(Blocked):
                    confirm(db, u)
        assert counts(db) == before
    for same, other in [(True, False), (False, True), (False, False)]:
        s = add(db, start(db), item(), item('OHP'))
        t = preview(db, s, 0)
        u = t if same else preview(db, s, int(other))
        out = parallel(lambda: confirm(db, t), lambda: confirm(db, u))
        if same:
            assert out[0] == out[1] and isinstance(out[0], dict)
        else:
            assert sum(isinstance(o, Blocked) for o in out) == 1
        current = db.session('resume', id=s['id'])
        with pytest.raises(Blocked):
            add(db, current, s['items'][0], s['items'][1])
    assert len(hist(db)['records']) + len(hist(db, 'OHP')['records']) == 3


def test_rollback(db):
    setup(db)
    s = log(db, start(db), item())
    s = add(db, s, item('OHP'), item(ns=[9]))
    t = preview(db, s, 0, 1)
    with db.store.connect() as c:
        c.execute(
            'alter table workout_private_set_records add constraint stop check(reps<>9)'
        )
    with pytest.raises(Blocked):
        confirm(db, t)
    assert counts(db) == (1, 1, 3) and db.session('resume', id=s['id']) == s
    with db.store.connect() as c:
        c.execute('alter table workout_private_set_records drop constraint stop')
    confirm(db, t)
    assert counts(db) == (1, 3, 7)


def finish(db, s, *, key=None, delayed=False, set_no=None):
    return do(
        db,
        s,
        'complete',
        record=s['items'][0]['id'],
        key=key or str(uuid4()),
        delayed=delayed,
        set_no=set_no,
    )


def test_clock(db, monkeypatch):
    clock = setup(db, monkeypatch)
    clock[0] = datetime(2026, 12, 12, 14, 59, tzinfo=UTC)
    s = add(db, start(db, False), item())
    assert s['day'] == DAY and s['started_at'].startswith('2026-12-12T14:59')
    s = finish(db, s, set_no=1)
    key = str(uuid4())
    clock[0] += timedelta(minutes=1)
    done, again = parallel(
        lambda: finish(db, s, key=key), lambda: finish(db, s, key=key)
    )
    assert done == again and isinstance(done, dict)
    with pytest.raises(Blocked):
        finish(db, done)
    with account('other', 'synthetic'), pytest.raises(Blocked):
        finish(db, s, key=key)
    clock[0] += timedelta(minutes=1)
    stored = confirm(db, preview(db, done, 0))
    closed = do(db, stored, 'close')
    assert closed['day'] == DAY and closed['ended_at'].startswith('2026-12-12T15:01')
    assert finish(db, s, key=key, delayed=True) == done
    with pytest.raises(Blocked):
        finish(db, s, key=key, set_no=2)
    rec = hist(db)['latest']
    assert rec['performed_at'].startswith('2026-12-12T15:00')
    assert rec['committed_at'].startswith('2026-12-12T15:01')
    assert rec['sets'][0]['completed_at'].startswith('2026-12-12T14:59')
    with pytest.raises(Blocked):
        do(
            db,
            s,
            'complete',
            record=s['items'][0]['id'],
            key=str(uuid4()),
            performed_at='fake',
        )
    late = finish(db, add(db, start(db, False), item()), delayed=True)
    assert late['items'][0]['performed_at'] is None
    confirm(db, preview(db, late, 0))
    blank = add(db, start(db, None), item())
    with pytest.raises(Blocked):
        preview(db, blank, 0)
    dated = do(db, blank, 'date', day='2026-12-10')
    with pytest.raises(Blocked):
        do(db, blank, 'date', day=DAY)
    with pytest.raises(Blocked):
        add(db, dated, item(at='25:00'))
    entered = add(db, dated, item(at='00:20'), item('OHP'))
    confirm(db, preview(db, entered, 0, 1))
    assert hist(db, 'OHP')['records'][0]['performed_at'] is None
    assert any(
        r['time_source'] == 'user_specified'
        and r['performed_at'].startswith('2026-12-09T15:20')
        for r in hist(db)['records']
    )


def test_ordering(db, monkeypatch):
    clock = setup(db, monkeypatch)
    a = add(db, start(db, False), item(ns=[12]))
    clock[0] += timedelta(hours=11, minutes=30)
    b = finish(db, add(db, start(db, False), item(ns=[8])))
    clock[0] += timedelta(minutes=30)
    a = finish(db, a)
    confirm(db, preview(db, a, 0))
    confirm(db, preview(db, b, 0))
    assert hist(db)['latest']['total'] == 12
    s = add(db, start(db), item('OHP', order=2), item('OHP', order=1))
    first_id = s['items'][0]['id']
    s = confirm(db, preview(db, s, 0))
    confirm(db, preview(db, s, 0))
    assert hist(db, 'OHP')['latest']['id'] == first_id
    log(db, start(db), item(at='20:00'))
    assert hist(db)['latest'] is None
    assert hist(db)['records'] == hist(db)['records']
    with pytest.raises(Blocked):
        log(db, start(db), item(order=1, at='11:00'), item(order=2, at='10:00'))


def test_history(db, monkeypatch):
    setup(db, monkeypatch)
    goal = lambda: db.session('targets', routine=PUSH, day=DAY)
    before = goal()
    s = log(
        db,
        start(db),
        item(at='08:00'),
        item(ns=[12] * 3, at='08:30'),
        item(ns=[8] * 3, at='08:40'),
    )
    log(db, start(db), item(ns=[9] * 3, at='19:00'))
    h = hist(db)
    assert (h['sessions'], h['days'], h['sets'], h['reps'], h['volume']) == (
        2,
        1,
        12,
        117,
        4680,
    )
    assert h['latest']['total'] == 27 and sorted(h['session_best'].values()) == [27, 36]
    assert h['daily'] == [36] and goal() == before
    do(db, s, 'close')
    for i in range(1, 6):
        n = 9 if i < 3 else 12
        log(db, start(db, f'2026-12-{12 - i:02d}'), item(ns=[n] * 3))
    assert goal() == before
    assert hist(db)['daily'] == [36, 36, 36, 27, 27, 36]
    for i, n in enumerate([12, 12, 12, 9, 9, 9]):
        day = f'2026-12-{7 + i:02d}'
        log(db, start(db, day), item('OHP', ns=[n] * 3))
        if i == 4:
            assert hist(db, 'OHP')['status'] != 'down'
    assert hist(db, 'OHP')['status'] == 'down'
    assert hist(db, 'OHP')['latest']['total'] == 27
    for day, n in [('2026-12-11', 12), (DAY, 9)]:
        log(db, start(db, day), *[item('케이블 사레레', ns=[n] * 3) for _ in range(3)])
    two = hist(db, '케이블 사레레')
    assert (two['sessions'], two['days'], two['sets'], two['reps'], two['volume']) == (
        2,
        2,
        18,
        189,
        7560,
    )
    assert two['daily'] == [36, 27] and two['status'] == 'collecting'
    rng = random.Random(12013)
    for i in range(100):
        reps = [rng.randint(8, 12) for _ in range(rng.randint(1, 5))]
        s = add(db, start(db), *[item('케이블 푸시다운', ns=[n] * 3) for n in reps])
        token = preview(db, s, *range(len(reps)))
        first = confirm(db, token)
        for _ in range(rng.randrange(4)):
            assert confirm(db, token) == first, i
        assert (
            max(hist(db, '케이블 푸시다운')['session_best'][s['id']], 0)
            == max(reps) * 3
        ), i
    assert len(hist(db, '케이블 푸시다운')['daily']) == 1


def test_equipment(db, monkeypatch):
    apply_options(db)
    setup(db, monkeypatch)

    def row(opt, w):
        return item(
            '하이로우',
            ns=[12 if w == '40' else 8] * 3,
            weight=w,
            slot_id=SLOT,
            equipment_id=opt,
        )

    log(db, start(db, '2026-12-11', routine='PULL B'), row(LIFE, '40'))
    s = start(db, routine='PULL B')
    log(db, s, row(NAUTILUS, '42'), row(LIFE, '42'), row(LIFE, '42'))
    h = hist(db, '하이로우')
    assert len(h['records']) == 4 and h['sets'] == 12
    assert {g['equipment_id']: g['status'] for g in h['tracks']} == {
        NAUTILUS: 'collecting',
        LIFE: 'weight_up',
    }
    assert len(h['tracks']) == 2
    log(
        db,
        start(db, '2026-12-11'),
        item(weight='45.36'),
        item('OHP', weight='45.36', unit=''),
    )
    log(
        db,
        start(db),
        item(ns=[11, 10, 10], weight='100', unit='lb'),
        item('OHP', weight='100', unit='lb'),
    )
    assert hist(db)['tracks'][0]['delta'] == 1
    assert all(t['delta'] is None for t in hist(db, 'OHP')['tracks'])


def test_compat(db):
    p = bench('2026-12-10')
    p['records'][0]['sets'] = [dict(weight='45.36', reps='10')] * 3
    first = save(db, p)
    p = bench('2026-12-11')
    p['records'][0]['sets'] = [
        dict(weight='100', unit='lb', reps=str(n)) for n in (11, 10, 10)
    ]
    token = db.prepare(p)['token']
    result = db.commit(token)
    assert db.progress(BENCH)['exercise']['latest']['delta'] == 1
    setup(db)
    assert db.commit(token) == result
    assert db.progress(BENCH)['exercise']['latest']['delta'] == 1
    assert first['state'] == 'verified'
    pending = db.prepare(bench())['token']
    log(db, start(db), item())
    with pytest.raises(Blocked):
        db.commit(pending)
    with pytest.raises(Blocked):
        db.prepare(bench())
    assert save(db, bench('2026-12-09'))['state'] == 'verified'
    assert hist(db)['daily'] == [30]
    assert 'private memo' not in json.dumps(db.open())


def test_move(db, monkeypatch):
    clock = setup(db, monkeypatch)
    source = log(db, start(db, False), item())
    source = add(db, source, item('OHP'), item())
    clock[0] += timedelta(minutes=20)
    source = finish(db, source, delayed=True)
    old = preview(db, source, 0)
    past = add(db, start(db, '2026-12-11'), item(at='00:20'))
    apply_options(db)
    with pytest.raises(Blocked):
        confirm(db, old)
    clock[0] += timedelta(minutes=10)
    target = start(db, False)

    def move(indices, consent=True, key=None):
        return do(
            db,
            source,
            'move',
            selected=[source['items'][i]['id'] for i in indices],
            target=target['id'],
            target_revision=target['draft_revision'],
            consent=consent,
            key=key or str(uuid4()),
        )

    for ids, consent in [([0], True), ([0, 1], True), ([1], False)]:
        with pytest.raises(Blocked):
            move(ids, consent)
        assert db.session('resume', id=source['id']) == source
    recover = preview(db, source, 0, recover=True)
    key = str(uuid4())
    moved = move([1], key=key)
    assert move([1], key=key) == moved
    with pytest.raises(Blocked):
        confirm(db, recover)
    current = db.session('resume', id=source['id'])
    assert len(current['items']) == 1
    restored = confirm(db, preview(db, current, 0, recover=True))
    assert hist(db, 'OHP')['records'][0]['id'] == source['items'][0]['id']
    assert hist(db, 'OHP')['records'][0]['performed_at'] is None
    do(db, restored, 'close')
    stale = preview(db, past, 0, recover=True)
    corrected = do(db, past, 'date', day=DAY, reconfirm=True)
    with pytest.raises(Blocked):
        confirm(db, stale)
    final = confirm(db, preview(db, corrected, 0, recover=True))
    assert final['day'] == DAY
    with pytest.raises(Blocked):
        do(db, final, 'date', day='2026-12-11')
    assert any(
        r['performed_at'] and r['performed_at'].startswith('2026-12-11T15:20')
        for r in hist(db)['records']
    )


def test_web(db):
    setup(db)

    async def check():
        app = make_app(db.store.dsn)
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url=ORIGIN
            ) as client:

                async def call(action, **kw):
                    res = await client.post(
                        '/api/tool',
                        headers={'Authorization': 'Bearer web-a'},
                        json={
                            'name': 'workout_session',
                            'arguments': dict(action=action, **kw),
                        },
                    )
                    return res.json()['structuredContent']

                s = await call('start', routine=PUSH, start_key=str(uuid4()))
                assert (await call('resume', id=s['id'])) == s
                a = await call(
                    'edit',
                    id=s['id'],
                    revision=0,
                    draft_revision=0,
                    items=[item(), item('OHP')],
                    key=str(uuid4()),
                )
                for _ in range(2):
                    p = await call(
                        'preview',
                        id=a['id'],
                        revision=a['revision'],
                        draft_revision=a['draft_revision'],
                        selected=[a['items'][0]['id']],
                    )
                    a = await call('commit', token=p['token'])
                assert (
                    not a['items']
                    and (await call('history', name=BENCH))['sessions'] == 1
                )

    asyncio.run(check())


def test_cutover(db):
    install(db)
    save(db, bench('2026-12-01'))
    db.store.migrate('backfill')
    db.store.migrate('read')
    token = db.prepare(bench('2026-10-01'))['token']
    with db.store.connect() as old:
        old.autocommit = True
        schema = old.execute('select current_schema()').fetchone()[0]
        role = sql.Identifier('old_' + uuid4().hex)
        old.execute(sql.SQL('create role {} nologin').format(role))
        try:
            old.execute(
                sql.SQL('grant usage on schema {} to {}').format(
                    sql.Identifier(schema), role
                )
            )
            old.execute(
                sql.SQL(
                    'grant insert,update,select on workout_private_records to {}'
                ).format(role)
            )
            old.execute(sql.SQL('set role {}').format(role))
            old.execute(
                "prepare stale as update workout_private_records set memo='changed'"
            )
            with pytest.raises(Blocked):
                db.store.migrate('activate')
            with db.store.connect() as admin:
                admin.execute(
                    sql.SQL('revoke all on workout_private_records from {}').format(
                        role
                    )
                )
            out = parallel(
                lambda: db.store.migrate('activate'), lambda: db.commit(token)
            )
            assert not isinstance(out[0], Exception)
            if isinstance(out[1], Blocked):
                token = db.prepare(bench('2026-10-01'))['token']
            assert db.commit(token)['state'] == 'verified'
            assert counts(db) == (2, 2, 6)
            for conn in (old, db.store.connect()):
                with conn:
                    conn.autocommit = True
                    conn.execute(sql.SQL('set role {}').format(role))
                    for cmd in [
                        'insert into workout_private_records select * from workout_private_records',
                        "update workout_private_equipment_records set memo='changed'",
                        'delete from workout_private_confirmations',
                    ] + (['execute stale'] if conn == old else []):
                        with pytest.raises(psycopg.errors.InsufficientPrivilege):
                            conn.execute(cmd)
        finally:
            with db.store.connect() as admin:
                admin.execute(sql.SQL('drop owned by {}').format(role))
                admin.execute(sql.SQL('drop role {}').format(role))
    assert db.store.migrate('audit')['different'] == 0


def test_recovery(db, monkeypatch):
    clock = setup(db, monkeypatch)
    s = add(db, start(db, False), item())
    k = str(uuid4())
    done = finish(db, s, key=k)
    t = preview(db, done, 0)
    result = confirm(db, t)
    do(db, result, 'close')
    past = add(db, start(db, None), item())
    apply_options(db)
    past = do(db, past, 'date', day=DAY)
    recover = preview(db, past, 0, recover=True)
    with pytest.raises(Blocked):
        db.store.migrate('rollback')
    db.store.migrate('pause')
    with pytest.raises(Blocked):
        start(db)
    with db.store.connect() as c:
        c.execute('alter table workout_private_completion_receipts rename to missing')
    with pytest.raises(Blocked):
        db.store.migrate('resume')
    with db.store.connect() as c:
        c.execute('alter table missing rename to workout_private_completion_receipts')
    db.store.migrate('resume')
    clock[0] += timedelta(days=1)
    assert finish(db, s, key=k, delayed=True) == done
    assert confirm(db, t) == result
    with pytest.raises(Blocked):
        confirm(db, recover)
    new = preview(db, past, 0, recover=True)
    assert confirm(db, new) == confirm(db, new)
    assert counts(db) == (2, 2, 6)


def test_recommendations(db):
    setup(db)
    from backend.routine_review_analysis import analyze
    from backend.routine_review_ai04_projection import project
    from backend.routine_review_ai04_validation import resolve, InvalidRecommendation
    from test_routine_ai04_contract import reply, rest

    for num in [1, 2, 6]:
        with account(str(num), 'trend'):
            for i, n in enumerate([12, 12, 12, 9, 9, 9]):
                day = f'2026-12-{12 - (5 - i) * num // 6:02d}'
                log(db, start(db, day), item(ns=[n] * 3))
            with db.store.connect() as c:
                snap = ReviewStore(db.store).snapshot(c, owner_key(), PUSH, as_of=DAY)
            report = analyze(snap, PROFILE, recommend=False)
            p = project(snap, PROFILE, report)
            evidence = p.model['daily_evidence']['t2'][0]
            assert evidence['days'] == num and evidence['observations'] == 6
            assert evidence['decline'] == (num == 6)
            assert evidence.get('trend') == ([36] * 3 + [27] * 3 if num == 6 else None)

            def candidates(**kw):
                change = dict(rest(), reason='decline', uncertainty='', after=165)
                change['facts'].append(
                    dict(id=evidence['fact'], value=num, unit='days')
                )
                change.update(kw)
                out = {
                    'choices': [
                        dict(
                            finish_reason='stop',
                            message=dict(content=json.dumps(reply(change))),
                        )
                    ]
                }
                return resolve(out, p, report)[1]['candidates']

            assert bool(candidates()) == (num == 6)
            for n in (135, 180):
                assert not candidates(after=n)
            for values in [
                dict(after='165'),
                dict(after=150),
                dict(reason='거짓 하락'),
                dict(facts=[dict(id=evidence['fact'], value=9, unit='days')]),
            ]:
                with pytest.raises(InvalidRecommendation):
                    candidates(**values)
            assert db.store.current_routines()[0] == 0
