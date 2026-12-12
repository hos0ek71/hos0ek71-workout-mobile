"""Explicit, offline schema administration and transactional v1 projection."""

from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path
from uuid import uuid4
import psycopg
from psycopg.types.json import Jsonb
from psycopg import sql
from .workbook import Blocked

DDL = Path(__file__).with_name('session_schema.sql')
INVALID = '기록 대조 실패. 전환을 중단했습니다.'
LOCK = 87880002


def require(condition):
    if not condition:
        raise Blocked(INVALID)


def state(c, *, write=False):
    if write:
        c.execute('select pg_advisory_xact_lock_shared(%s)', (LOCK,))
    if not c.execute(
        "select to_regclass('workout_private_migration_versions')"
    ).fetchone()[0]:
        return 'legacy', 0
    row = c.execute(
        'select mode,epoch from workout_private_migration_versions where version=1'
    ).fetchone()
    require(row and row[0] != 'paused')
    return row


def install(store):
    ddl = DDL.read_bytes()
    checksum = sha256(ddl).hexdigest()
    with store.connect() as c:
        c.execute('select pg_advisory_xact_lock(%s)', (LOCK,))
        if c.execute(
            "select to_regclass('workout_private_migration_versions')"
        ).fetchone()[0]:
            require(
                c.execute(
                    'select checksum from workout_private_migration_versions where version=1'
                ).fetchone()
                == (checksum,)
            )
            return
        c.execute(ddl.decode())
        c.execute(
            'insert into workout_private_migration_versions(version,checksum) values(1,%s)',
            (checksum,),
        )


def expand(record):
    reps = record.get('reps')
    require(type(reps) == list and 1 <= len(reps) <= 20)
    weights = record.get('weights', [record.get('weight')] * len(reps))
    unit = record.get('unit') or 'unspecified'
    require(
        unit in ('kg', 'lb', 'unspecified')
        and type(weights) == list
        and len(weights) == len(reps)
    )
    result = []
    for i, (weight, n) in enumerate(zip(weights, reps), 1):
        require(type(n) == int and 1 <= n <= 500)
        try:
            load = None if weight is None else Decimal(str(weight))
        except InvalidOperation:
            raise Blocked(INVALID) from None
        require(load is None or (load.is_finite() and load >= 0))
        result.append((i, load, n, unit))
    return result


def insert_sets(c, owner, rid, record, items=None):
    with c.cursor() as cur:
        cur.executemany(
            'insert into workout_private_set_records(owner,record_id,set_no,load,reps,unit_state,completed_at) values(%s,%s,%s,%s,%s,%s,%s)',
            [
                (
                    owner,
                    rid,
                    i,
                    w,
                    r,
                    u,
                    items[i - 1].get('completed_at') if items else None,
                )
                for i, w, r, u in expand(record)
            ],
        )


SOURCES = """select owner,workout_date,exercise,null::text as slot_id,null::text as equipment_id,routine,memo,record,null::timestamptz as confirmed_at
from workout_private_records union all
select owner,workout_date,record->>'name',slot_id,equipment_id,routine,memo,record,confirmed_at from workout_private_equipment_records"""


def pending(c, owner=None, size=None):
    return c.execute(
        sql.SQL("""select r.* from ({}) r
        where (%s::text is null or r.owner=%s) and not exists
        (select 1 from workout_private_sessions s where s.owner=r.owner and s.workout_date=r.workout_date and
         ((r.slot_id is null and s.ordinary_exercise=r.exercise) or (s.native_slot=r.slot_id and s.native_option=r.equipment_id)))
        order by r.owner,r.workout_date,r.exercise,r.slot_id,r.equipment_id limit %s""").format(
            sql.SQL(SOURCES)
        ),
        (owner, owner, size),
    ).fetchall()


def project(c, rows):
    for owner, day, name, slot, option, routine, memo, rec, at in rows:
        rid = uuid4()
        require(
            rec.get('name') == name
            and (
                slot is None
                or (rec.get('slot_id', slot), rec.get('equipment_id', option))
                == (slot, option)
            )
        )
        c.execute(
            """insert into workout_private_sessions(owner,session_id,source_kind,workout_date,routine_id,capture_mode,status,ordinary_exercise,native_slot,native_option)
            values(%s,%s,%s,%s,%s,'legacy','legacy_unknown',%s,%s,%s)""",
            (
                owner,
                rid,
                'equipment' if slot else 'ordinary',
                day,
                routine,
                None if slot else name,
                slot,
                option,
            ),
        )
        c.execute(
            """insert into workout_private_exercise_records(owner,session_id,record_id,exercise,slot_id,equipment_id,committed_at,memo,record)
            values(%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (owner, rid, rid, name, slot, option, at, memo, Jsonb(rec)),
        )
        insert_sets(c, owner, rid, rec)


def mirror(c, owner):
    if state(c, write=True)[0] != 'legacy':
        project(c, pending(c, owner))


def audit(c):
    sources = {tuple(r[:5]): r[5:] for r in c.execute(SOURCES)}
    sets = {}
    for owner, rid, *row in c.execute(
        'select owner,record_id,set_no,load,reps,unit_state from workout_private_set_records order by set_no'
    ):
        sets.setdefault((owner, rid), []).append(tuple(row))
    different = extra = 0
    for owner, day, name, slot, option, routine, memo, rec, at, rid, kind in c.execute(
        """select owner,workout_date,exercise,slot_id,equipment_id,routine_id,memo,record,committed_at,record_id,source_kind
           from workout_private_exercise_records join workout_private_sessions using(owner,session_id)"""
    ):
        if kind != 'native':
            old = sources.pop((owner, day, name, slot, option), None)
            if old is None:
                extra += 1
            elif old != (routine, memo, rec, at):
                different += 1
        if sets.get((owner, rid)) != expand(rec):
            different += 1
    review = c.execute(
        "select to_regclass('workout_private_routine_reviews')"
    ).fetchone()[0]
    return dict(
        missing=len(sources),
        different=different,
        extra=extra,
        review='present' if review else 'absent',
    )


def verify_boundary(c):
    # Any additional grant could belong to a legacy pool, including inherited grants.
    require(
        not c.execute("""select 1 from pg_class t cross join lateral aclexplode(t.relacl) a
        where t.relnamespace=current_schema()::regnamespace and t.relname like 'workout_private_%'
        and a.grantee<>t.relowner and a.privilege_type in ('INSERT','UPDATE','DELETE','TRUNCATE','TRIGGER') limit 1""").fetchone()
    )
    require(
        not c.execute(
            'select 1 from pg_prepared_xacts where database=current_database()'
        ).fetchone()
    )
    require(
        c.execute('select checksum from workout_private_migration_versions').fetchall()
        == [(sha256(DDL.read_bytes()).hexdigest(),)]
    )
    for table in [
        'sessions',
        'session_drafts',
        'exercise_records',
        'set_records',
        'daily_targets',
        'completion_receipts',
        'confirmations',
        'routines',
    ]:
        require(
            c.execute(
                'select to_regclass(%s)', ('workout_private_' + table,)
            ).fetchone()[0]
        )


def digest(c):
    h = sha256()
    for (
        name,
    ) in c.execute("""select tablename from pg_tables where schemaname=current_schema()
       and tablename like 'workout_private_%' and tablename<>'workout_private_migration_versions' order by tablename""").fetchall():
        h.update(name.encode())
        for (value,) in c.execute(
            sql.SQL('select to_jsonb(t)::text from {} t order by 1').format(
                sql.Identifier(name)
            )
        ):
            h.update(value.encode())
    return h.hexdigest()


def migrate(store, action, *, size=200):
    require(type(size) == int and size > 0)
    try:
        while True:
            with store.connect() as c:
                c.execute('select pg_advisory_xact_lock(%s)', (LOCK,))
                mode, previous = c.execute(
                    'select mode,recovery_digest from workout_private_migration_versions where version=1 for update'
                ).fetchone()
                if action == 'audit':
                    return audit(c)
                if action == 'backfill':
                    require(mode in ('legacy', 'mirror'))
                    rows = pending(c, size=size)
                    project(c, rows)
                    c.execute(
                        "update workout_private_migration_versions set mode='mirror'"
                    )
                    if len(rows) < size:
                        return
                    continue
                expected, target = {
                    'read': (('mirror', 'read'), 'read'),
                    'activate': (('read',), 'active'),
                    'pause': (('active',), 'paused'),
                    'resume': (('paused',), 'active'),
                    'rollback': (('active', 'read', 'mirror'), 'legacy'),
                }[action]
                require(mode in expected)
                if target == 'legacy':
                    require(
                        not c.execute(
                            "select 1 from workout_private_sessions where source_kind='native' limit 1"
                        ).fetchone()
                    )
                if target in ('read', 'active'):
                    c.execute(
                        'lock table workout_private_records,workout_private_equipment_records in share mode'
                    )
                    result = audit(c)
                    require(
                        not any(result[k] for k in ['different', 'missing', 'extra'])
                    )
                if target == 'active':
                    verify_boundary(c)
                if action == 'resume':
                    require(previous == digest(c))
                c.execute(
                    'update workout_private_migration_versions set mode=%s,epoch=epoch+1,recovery_digest=%s',
                    (target, digest(c) if action == 'pause' else None),
                )
                return
    except (psycopg.Error, KeyError, TypeError, ValueError):
        raise Blocked(INVALID) from None


def reading(c):
    return state(c)[0] in ('read', 'active')


def read_query(c, query, params):
    """Use only the projected v1 segment for legacy algorithms."""
    if reading(c):
        query = query.replace(
            'workout_private_records',
            "(select * from workout_private_history where source_kind='ordinary') as ordinary_rows",
        ).replace(
            'workout_private_equipment_records',
            "(select * from workout_private_history where source_kind='equipment') as equipment_rows",
        )
    return c.execute(query, params)
