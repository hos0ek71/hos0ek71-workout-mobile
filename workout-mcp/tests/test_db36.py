"""PR 36 independent counterexamples, on a disposable database only."""

from datetime import date
from itertools import permutations
import psycopg
from psycopg import sql
import pytest
from backend.routine_review_metrics import tracks
from backend.routine_review_analysis import analyze
from backend.routine_review_ai04_projection import project
from backend.session_history import latest
from test_workout_sessions import (
    db,
    setup,
    start,
    add,
    item,
    do,
    log,
    finish,
    rows,
    preview,
    confirm,
    hist,
    owner_key,
    apply_options,
    bench,
    save,
    Blocked,
    DAY,
    PUSH,
    BENCH,
    ReviewStore,
    PROFILE,
)


def test_db36_01_separated_login(db):
    setup(db)
    with getattr(db.store, 'runtime', db.store.connect)() as c:
        user, owner, admin = c.execute(
            """select current_user,pg_get_userbyid(relowner),rolsuper
          from pg_class,pg_roles where pg_class.oid::regclass='workout_private_sessions'::regclass
          and rolname=current_user"""
        ).fetchone()
        assert user != owner and not admin
        for table in (
            'records',
            'sessions',
            'drafts',
            'session_drafts',
            'set_records',
            'completion_receipts',
            'migration_versions',
            'confirmations',
        ):
            with pytest.raises(psycopg.errors.InsufficientPrivilege), c.transaction():
                c.execute(
                    sql.SQL('delete from {} where false').format(
                        sql.Identifier('workout_private_' + table)
                    )
                )
    from backend.postgres_store import PostgresWorkoutStore

    reopened = PostgresWorkoutStore(db.store.service_dsn)
    reopened.initialize()
    assert reopened.save('draft', 0, '{}')['revision'] == 1
    assert reopened.save('draft', 1, '{"v":1}')['revision'] == 2
    assert log(db, start(db), item())['revision'] == 1
    assert save(db, bench('2026-12-01'))['state'] == 'verified'
    from backend.write_boundary import identities, login
    from scripts.import_drive import apply

    with db.store.connect() as c:
        drive = identities(c)[4]
        with pytest.raises(Blocked):
            apply(c, [], owner_key())
    with psycopg.connect(login(db.store.dsn, drive)) as c:
        with pytest.raises(psycopg.errors.InsufficientPrivilege), c.transaction():
            c.execute("select wo_begin_draft('a',gen_random_uuid())")
        plan = [
            dict(
                date='2026-12-02',
                exercise=BENCH,
                routine=PUSH,
                memo='',
                record=dict(
                    name=BENCH,
                    weight='40',
                    reps=[10] * 3,
                    unit='kg',
                    bodyweight=False,
                    source='drive-import',
                ),
            )
        ]
        assert apply(c, plan, owner_key()) == (1, 0)
        assert apply(c, plan, owner_key()) == (0, 1)
    assert db.store.migrate('audit')['missing'] == 0
    db.store.migrate('pause')
    with db.store.connect() as c:
        c.execute(
            sql.SQL('grant insert on workout_private_records to {}').format(
                sql.Identifier(user)
            )
        )
    with pytest.raises(Blocked):
        db.store.migrate('resume')


@pytest.mark.parametrize(
    'damage',
    [
        'delete from workout_private_completion_receipts returning event_key',
        "update workout_private_completion_receipts set digest='invalid' returning event_key",
        "update workout_private_completion_receipts set received_at=received_at+interval '1 minute' returning event_key",
        "update workout_private_completion_receipts set result='{}' returning event_key",
    ],
)
def test_db36_02_damage_before_pause(db, damage):
    setup(db)
    s = finish(db, add(db, start(db, False), item()))
    do(db, confirm(db, preview(db, s, 0)), 'close')
    assert len(rows(db, damage)) == 1
    db.store.migrate('pause')
    with pytest.raises(Blocked):
        db.store.migrate('resume')
    assert rows(db, 'select mode from workout_private_migration_versions') == [
        ('paused',)
    ]


@pytest.mark.parametrize('set_no', [None, 1])
def test_db36_03_tampered_original(db, set_no):
    setup(db)
    s = finish(db, add(db, start(db, False), item()), set_no=set_no)
    apply_options(db)
    t = preview(db, s, 0, recover=True)
    rows(
        db,
        "update workout_private_completion_receipts set digest='bad' returning digest",
    )
    with pytest.raises(Blocked):
        confirm(db, t)
    with pytest.raises(Blocked):
        preview(db, s, 0, recover=True)
    assert not hist(db)['records']
    assert rows(
        db, 'select result from workout_private_confirmations where token=%s', t
    ) == [(None,)]


def test_db36_05_points_and_day(db, monkeypatch):
    setup(db, monkeypatch)
    for n, at in [(12, '08:00'), (8, '19:00')]:
        log(db, start(db), item(ns=[n] * 3, at=at))
    graph = db.progress(BENCH)['exercise']
    assert [r['total'] for r in graph['sessions']] == [36, 24]
    assert graph['latest']['total'] == 24 and graph['spark'] == [36]
    assert db.progress()['exercises'][BENCH]['spark'] == [36]


def snapshot(db):
    with db.store.connect() as c:
        return ReviewStore(db.store).snapshot(c, owner_key(), PUSH, as_of=DAY)


def series(data):
    target = next(
        e
        for r in data['routines']
        if r['id'] == PUSH
        for e in r['exercises']
        if e['name'] == BENCH
    )
    return tracks(
        target,
        PUSH,
        data['records'],
        date.fromisoformat(DAY),
        0,
        include_comparison=True,
    )[0]


def test_db36_06_unrelated_native(db):
    for i, n in enumerate([12] * 3 + [9] * 3):
        save(db, bench(f'2026-12-{i + 7:02d}', n))
    setup(db)
    before = series(snapshot(db))
    assert before[0]['status'] == 'down'
    log(db, start(db), item('OHP'))
    after = snapshot(db)
    assert series(after) == before
    p = project(after, PROFILE, analyze(after, PROFILE, recommend=False))
    assert p.model['axes']['progression']['samples'] == 1
    assert 'down' not in p.model['axes']['progression']['signals']
    assert not any(r['decline'] for r in p.model['daily_evidence']['t2'])


def test_db36_07_weight_step(db, monkeypatch):
    monkeypatch.setattr('backend.neon_service.today', lambda: DAY)
    setup(db, monkeypatch)
    log(db, start(db, '2026-12-11'), item(ns=[12] * 3))
    log(db, start(db), item(ns=[8] * 3, weight='42'))
    data = snapshot(db)
    p = project(data, PROFILE, analyze(data, PROFILE, recommend=False))
    assert hist(db)['status'] == 'weight_up'
    assert 'weight_up' in p.model['axes']['progression']['signals']
    assert db.progress(BENCH)['exercise']['status']['code'] == 'weight_up'


def test_db36_08_tie(db):
    setup(db)
    for day in ['2026-12-09', '2026-12-10', '2026-12-11']:
        log(db, start(db, day), item(ns=[12] * 3))
    log(db, start(db), item(ns=[12] * 3), item(ns=[13, 12, 11]))
    data = snapshot(db)
    for records in [data['records'], list(reversed(data['records']))]:
        sample = dict(data, records=records)
        (result,) = series(sample)
        assert result['recent_segment_totals'] == [36] * 4
        assert not result['three_at_top']
        assert not any(
            x['exercise'] == BENCH and x['kind'] == 'reps'
            for x in analyze(sample, PROFILE)['candidates']
        )


def test_db36_09_transitive_latest(db):
    setup(db)
    log(db, start(db), item(at='11:00'))
    log(db, start(db), item(at='12:00', order=1), item(ns=[9] * 3, order=2))
    h = hist(db)
    for perm in permutations(h['records']):
        result = latest(perm)
        assert result and result['total'] == 27
    goals = db.session('targets', routine=PUSH, day='2026-12-13')['targets']
    assert next(x for x in goals if x['name'] == BENCH)['sets'][0]['reps']


def test_db36_10_removed_routine(db):
    setup(db)
    s = add(db, start(db), item(at='11:00'), item('OHP', at='10:00'))
    config = [r for r in db.list_routines()['routines'] if r['id'] != PUSH]
    db.apply_routines(db.propose_routines(config)['token'])
    assert PUSH in db.browser_choices()['recovery_routines']
    s = do(
        db, s, 'date', day='2026-12-11', reconfirm=True, unknown=[s['items'][0]['id']]
    )
    confirm(db, preview(db, s, 0, 1, recover=True))
    assert hist(db)['latest']['performed_at'] is None
    assert hist(db, 'OHP')['latest']['performed_at'].startswith('2026-12-11T01:00')
