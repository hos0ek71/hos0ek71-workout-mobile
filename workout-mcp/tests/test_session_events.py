"""Additional regressions for delayed first delivery and compatibility writes."""

from datetime import timedelta
from uuid import uuid4
import pytest
import psycopg
from test_workout_sessions import (
    db,
    setup,
    item,
    start,
    add,
    do,
    finish,
    hist,
    preview,
    confirm,
    rows,
    Blocked,
    owner_key,
    DAY,
    PUSH,
    BENCH,
)


def test_delayed_start_and_end(db, monkeypatch):
    clock = setup(db, monkeypatch)
    with pytest.raises(Blocked):
        db.session('start', routine=PUSH, start_key=str(uuid4()), delayed=True)
    s = add(db, start(db, False), item())
    key = str(uuid4())
    clock[0] += timedelta(minutes=12)
    done = finish(db, s, key=key, delayed=True)
    assert finish(db, s, key=key) == done
    clock[0] += timedelta(minutes=16)
    saved = confirm(db, preview(db, done, 0))
    closed = do(db, saved, 'close', delayed=True)
    assert closed['ended_at'] is None
    r = hist(db)['records'][0]
    assert r['performed_at'] is None and r['time_source'] == 'unknown'
    assert r['received_at'] != r['committed_at'] and r['received_at'].endswith(
        '23:12:00+00:00'
    )
    assert rows(db, 'select closed_at is not null from workout_private_sessions') == [
        (True,)
    ]


def test_receipt_failure_is_atomic(db, monkeypatch):
    clock = setup(db, monkeypatch)
    s = add(db, start(db, False), item())
    key = str(uuid4())
    with db.store.connect() as c:
        c.execute(
            'alter table workout_private_completion_receipts add constraint stop check(delayed)'
        )
    with pytest.raises(Blocked):
        finish(db, s, key=key)
    assert db.session('resume', id=s['id']) == s
    clock[0] += timedelta(seconds=95)
    assert finish(db, s, key=key, delayed=True)['items'][0]['performed_at'] is None
    assert rows(db, 'select count(*) from workout_private_completion_receipts') == [
        (1,)
    ]


def test_direct_legacy_write_must_not_create_an_invisible_record(db):
    setup(db)
    with pytest.raises(psycopg.Error):
        with db.store.connect() as c:
            c.execute(
                "insert into workout_private_records values(%s,%s,%s,%s,'','{}')",
                (owner_key(), DAY, BENCH, PUSH),
            )
    assert rows(db, 'select count(*) from workout_private_records') == [(0,)]


def test_real_order_beats_inverted_receipt_order(db, monkeypatch):
    clock = setup(db, monkeypatch)
    s = add(db, start(db, False), item(order=2), item(order=1))
    a, b = s['items']
    for row in [a, b]:
        s = do(db, s, 'complete', record=row['id'], key=str(uuid4()))
        clock[0] += timedelta(minutes=2)
    s = confirm(db, preview(db, s, 1, 0))
    do(db, s, 'close')
    assert hist(db)['latest']['id'] == a['id']


def test_frozen_draft_protects_recovery_from_value_change(db):
    from test_equipment import apply_options

    setup(db)
    s = add(db, start(db), item())
    apply_options(db)
    rows(
        db,
        "update workout_private_session_drafts set items=jsonb_set(items,'{0,sets,0,reps}','99') returning revision",
    )
    with pytest.raises(Blocked):
        preview(db, s, 0, recover=True)
    assert rows(db, 'select count(*) from workout_private_exercise_records') == [(0,)]


def test_moved_unfinished_record_can_be_completed(db, monkeypatch):
    from test_equipment import apply_options

    setup(db, monkeypatch)
    s = add(db, start(db, False), item())
    apply_options(db)
    dest = start(db, False)
    do(
        db,
        s,
        'move',
        selected=[s['items'][0]['id']],
        target=dest['id'],
        target_revision=0,
        consent=True,
        key=str(uuid4()),
    )
    moved = db.session('resume', id=dest['id'])
    done = finish(db, moved)
    confirm(db, preview(db, done, 0))
    assert hist(db)['latest']['time_source'] == 'live'
