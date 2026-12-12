"""Fixed, typed SQL entry points. No client-supplied SQL or identifiers."""

import os
from pathlib import Path
import psycopg
from psycopg import sql
from .workbook import Blocked

# Each statement is shared by the pre-cutover store and its restricted SQL function.
COMMANDS = {
    'stale': (
        'text text[]',
        "DELETE FROM workout_private_confirmations WHERE owner=%s AND result IS NULL AND payload->>'routine'=ANY(%s)",
    ),
    'apply': (
        'int text text',
        'UPDATE workout_private_routine_proposals SET applied_version=%s WHERE owner=%s AND token=%s',
    ),
    'routine': (
        'text int jsonb text',
        'INSERT INTO workout_private_routines (owner, version, routines, note) VALUES (%s,%s,%s,%s)',
    ),
    'proposal': (
        'text text int jsonb text jsonb',
        'INSERT INTO workout_private_routine_proposals (owner, token, base_version, routines, note, summary) VALUES (%s,%s,%s,%s,%s,%s)',
    ),
    'expire_proposals': (
        'text',
        "DELETE FROM workout_private_routine_proposals WHERE owner=%s AND applied_version IS NULL AND created_at < CURRENT_TIMESTAMP - INTERVAL '1 day'",
    ),
    'confirm': (
        'jsonb text text',
        'UPDATE workout_private_confirmations SET result=%s WHERE owner=%s AND token=%s',
    ),
    'ordinary': (
        'text date text text text jsonb',
        'INSERT INTO workout_private_records (owner, workout_date, exercise, routine, memo, record) VALUES (%s,%s,%s,%s,%s,%s)',
    ),
    'equipment': (
        'text date text text text text jsonb',
        'INSERT INTO workout_private_equipment_records (owner, workout_date, slot_id, equipment_id, routine, memo, record) VALUES (%s,%s,%s,%s,%s,%s,%s)',
    ),
    'preview': (
        'text text jsonb',
        'INSERT INTO workout_private_confirmations (owner, token, payload) VALUES (%s,%s,%s)',
    ),
    'save_draft': (
        'text text text int',
        'UPDATE workout_private_drafts SET revision=revision+1, data=%s WHERE owner=%s AND id=%s AND revision=%s RETURNING revision',
    ),
    'new_draft': (
        'text text text',
        'INSERT INTO workout_private_drafts (owner, id, revision, data) VALUES (%s, %s, 1, %s) ON CONFLICT (owner, id) DO NOTHING RETURNING revision',
    ),
    'finish': (
        'text timestamptz timestamptz text uuid',
        'update workout_private_sessions set status=%s,closed_at=%s,ended_at=%s where owner=%s and session_id=%s',
    ),
    'move': (
        'jsonb text uuid',
        'update workout_private_session_drafts set journal=%s where owner=%s and session_id=%s',
    ),
    'exercise': (
        'text uuid uuid text text text int timestamptz text timestamptz text jsonb jsonb text',
        'insert into workout_private_exercise_records (owner,session_id,record_id,exercise,slot_id,equipment_id,actual_order,performed_at,time_source,committed_at,memo,record,target,token) values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
    ),
    'receipt': (
        'text uuid uuid uuid int timestamptz boolean text jsonb',
        'insert into workout_private_completion_receipts (owner,original_session_id,event_key,record_id,set_no,received_at,delayed,digest,result) values(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
    ),
    'revise': (
        'date bigint text uuid',
        'update workout_private_sessions set workout_date=%s,revision=%s where owner=%s and session_id=%s',
    ),
    'edit': (
        'jsonb bigint jsonb text uuid',
        'update workout_private_session_drafts set items=%s,revision=%s,journal=%s where owner=%s and session_id=%s',
    ),
    'begin_draft': (
        'text uuid',
        'insert into workout_private_session_drafts(owner,session_id) values(%s,%s)',
    ),
    'start': (
        'text uuid uuid text date text text timestamptz int text jsonb',
        "insert into workout_private_sessions(owner,session_id,source_kind,start_key,start_digest,workout_date,routine_id, capture_mode,started_at,status,routine_version,baseline_ref,config) values(%s,%s,'native',%s,%s,%s,%s,%s,%s,'open',%s,%s,%s)",
    ),
    'target': (
        'text date text text jsonb',
        'insert into workout_private_daily_targets values(%s,%s,%s,%s,%s)',
    ),
    'selection': (
        'int jsonb jsonb text text',
        'UPDATE workout_private_routine_reviews SET revision=%s,last_command=%s,last_response=%s WHERE owner=%s AND id=%s',
    ),
    'cancel': (
        'text text',
        'DELETE FROM workout_private_routine_proposals WHERE owner=%s AND token=%s AND applied_version IS NULL',
    ),
    'review': (
        'text text text text jsonb',
        'INSERT INTO workout_private_routine_reviews (owner,id,routine,fingerprint,candidates) VALUES (%s,%s,%s,%s,%s)',
    ),
    'expire_reviews': (
        'text',
        "DELETE FROM workout_private_routine_reviews WHERE owner=%s AND expires_at < clock_timestamp() - interval '15 minutes'",
    ),
    'copy': (
        'text uuid uuid text text text timestamptz text jsonb',
        'insert into workout_private_exercise_records(owner,session_id,record_id,exercise,slot_id,equipment_id,committed_at,memo,record) values(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
    ),
    'parent': (
        'text uuid text date text text text text',
        "insert into workout_private_sessions(owner,session_id,source_kind,workout_date,routine_id,capture_mode,status,ordinary_exercise,native_slot,native_option) values(%s,%s,%s,%s,%s,'legacy','legacy_unknown',%s,%s,%s)",
    ),
    'sets': (
        'text uuid int numeric int text timestamptz',
        'insert into workout_private_set_records(owner,record_id,set_no,load,reps,unit_state,completed_at) values(%s,%s,%s,%s,%s,%s,%s)',
    ),
    'import_record': (
        'text date text text text jsonb',
        'INSERT INTO workout_private_records (owner, workout_date, exercise, routine, memo, record) VALUES (%s,%s,%s,%s,%s,%s)',
    ),
}

PREFIX = 'wo36_'
DRIVE = {'import_record', 'parent', 'copy', 'sets'}


def guard(condition):
    if not condition:
        raise Blocked('운동 DB 쓰기 권한 분리 확인이 필요합니다.')


def identities(c):
    schema, oid = c.execute(
        'select current_schema(),current_schema()::regnamespace::oid'
    ).fetchone()
    return schema, *(
        f'{PREFIX}{oid}_{suffix}' for suffix in ('owner', 'writer', 'app', 'drive')
    )


def write(c, name, args):
    types, statement = COMMANDS[name]
    if not c.info.user.startswith(PREFIX):
        return c.execute(statement, args)
    params = sql.SQL(',').join(
        sql.SQL('%s::{}').format(sql.SQL(t)) for t in types.split()
    )
    return c.execute(
        sql.SQL('select * from {}({})').format(sql.Identifier('wo_' + name), params),
        args,
    )


def disposable(c):
    # Only the isolated harness and the local Unix socket fixture can bootstrap roles.
    dsn = os.environ.get('WORKOUT_TEST_POSTGRES_DSN')
    if dsn:
        opts = psycopg.conninfo.conninfo_to_dict(dsn)
        if (
            c.info.host in ('127.0.0.1', 'localhost', '::1')
            and c.info.host == opts.get('host')
            and c.info.port == int(opts.get('port', 5432))
            and c.info.dbname == opts.get('dbname')
        ):
            return True
    return (
        c.info.host.startswith('/')
        and (Path(c.info.host) / 'workout-synthetic-cluster').is_file()
    )


def tables(c):
    return [
        r[0]
        for r in c.execute("""select relname from pg_class
        where relnamespace=current_schema()::regnamespace and relkind in ('r','v')
        and starts_with(relname,'workout_private_')""")
    ]


def function_body(types, statement):
    # Only package-owned command templates are compiled. Callers bind values separately.
    guard(statement.count('%s') == len(types.split()))
    for i in range(1, len(types.split()) + 1):
        statement = statement.replace('%s', '$' + str(i), 1)
    returning = 'returning revision' in statement.lower()
    body = sql.SQL("""BEGIN
        PERFORM pg_advisory_xact_lock_shared(87880002);
        IF (SELECT mode FROM workout_private_migration_versions WHERE version=1) IS DISTINCT FROM 'active'
        THEN RAISE EXCEPTION 'inactive'; END IF;
        {}{}; END""").format(
        sql.SQL('RETURN QUERY ' if returning else ''), sql.SQL(statement)
    )
    return body.as_string(), 'setof integer' if returning else 'void'


def install(c):
    guard(disposable(c))
    schema, owner, writer, app, drive = identities(c)

    def ddl(template, *names):
        c.execute(sql.SQL(template).format(*(sql.Identifier(x) for x in names)))

    for role in (owner, writer, app, drive):
        ddl('create role {} nologin noinherit', role)
        ddl('grant usage on schema {} to {}', schema, role)
    for role in (app, drive):
        ddl('alter role {} login', role)
    guard(
        not c.execute(
            "select has_schema_privilege(%s,current_schema(),'create') or has_schema_privilege(%s,current_schema(),'create')",
            (app, drive),
        ).fetchone()[0]
    )
    objects = tables(c)
    for table in objects:
        if table == 'workout_private_history':
            ddl('alter view {} owner to {}', table, owner)
        else:
            ddl('alter table {} owner to {}', table, owner)
        ddl('grant select on {} to {},{},{}', table, app, drive, writer)
    for name, (types, statement) in COMMANDS.items():
        words = statement.lower().split()
        table = words[1 if words[0] == 'update' else 2].split('(')[0]
        if table not in objects:
            guard(table == 'workout_private_routine_reviews')
            continue
        ddl(
            {
                'insert': 'grant insert on {} to {}',
                'update': 'grant update on {} to {}',
                'delete': 'grant delete on {} to {}',
            }[words[0]],
            table,
            writer,
        )
        body, returns = function_body(types, statement)
        fn = sql.SQL('{}({})').format(
            sql.Identifier('wo_' + name), sql.SQL(','.join(types.split()))
        )
        c.execute(
            sql.SQL(
                'create function {} returns {} language plpgsql security definer set search_path=pg_catalog,{},pg_temp as {}'
            ).format(fn, sql.SQL(returns), sql.Identifier(schema), sql.Literal(body))
        )
        c.execute(
            sql.SQL('alter function {} owner to {}').format(fn, sql.Identifier(writer))
        )
        c.execute(sql.SQL('revoke all on function {} from public').format(fn))
        for role in ([app] if name != 'import_record' else []) + (
            [drive] if name in DRIVE else []
        ):
            c.execute(
                sql.SQL('grant execute on function {} to {}').format(
                    fn, sql.Identifier(role)
                )
            )


def verify(c):
    schema, owner, writer, app, drive = identities(c)
    expected = {owner: False, writer: False, app: True, drive: True}
    roles = c.execute(
        """select rolname,rolcanlogin from pg_roles where rolname=any(%s)
        and not (rolsuper or rolcreaterole or rolcreatedb or rolbypassrls or rolreplication)
        and not has_schema_privilege(oid,current_schema(),'create')
        and not exists(select from pg_auth_members where member=pg_roles.oid or roleid=pg_roles.oid)""",
        (list(expected),),
    ).fetchall()
    guard(dict(roles) == expected)
    guard(
        not c.execute(
            """select 1 from pg_class t where t.relnamespace=current_schema()::regnamespace
        and t.relkind in ('r','v') and starts_with(t.relname,'workout_private_') and (
          pg_get_userbyid(relowner)<>%s or exists(select from aclexplode(t.relacl) a
            where a.grantee not in (t.relowner,%s::regrole) and a.privilege_type<>'SELECT')
          or exists(select from pg_attribute where attrelid=t.oid and attacl is not null)) limit 1""",
            (owner, writer),
        ).fetchone()
    )
    found = c.execute(
        """select proname,pg_get_userbyid(proowner),prosecdef,prosrc,proconfig,
        has_function_privilege(%s,p.oid,'execute'),has_function_privilege(%s,p.oid,'execute'),
        exists(select from aclexplode(p.proacl) where grantee not in (p.proowner,%s::regrole,%s::regrole))
        from pg_proc p where pronamespace=current_schema()::regnamespace and starts_with(proname,'wo_')""",
        (app, drive, app, drive),
    ).fetchall()
    names = set(COMMANDS)
    if 'workout_private_routine_reviews' not in tables(c):
        names -= {'review', 'expire_reviews', 'selection'}
    guard(len(found) == len(names) and {r[0][3:] for r in found} == names)
    path = c.execute(
        "select 'search_path=pg_catalog, '||quote_ident(current_schema())||', pg_temp'"
    ).fetchone()[0]
    for fn, principal, secured, source, config, allowed, importer, unexpected in found:
        name = fn[3:]
        guard(
            name in names
            and principal == writer
            and secured
            and source == function_body(*COMMANDS[name])[0]
            and config == [path]
            and not unexpected
            and allowed == (name != 'import_record')
            and importer == (name in DRIVE)
        )
    return app


def login(dsn, user):
    return psycopg.conninfo.make_conninfo(dsn, user=user, password='')


def attach(store, c):
    if not c.execute(
        "select to_regclass('workout_private_migration_versions')"
    ).fetchone()[0]:
        return False
    if c.execute(
        'select mode from workout_private_migration_versions where version=1'
    ).fetchone()[0] not in ('active', 'paused'):
        return False
    app = verify(c)
    dsn = store.dsn or os.environ['DATABASE_URL']
    if c.info.user == app:
        store.service_dsn = dsn
    else:
        guard(disposable(c))
        store.service_dsn = login(dsn, app)
    return True
