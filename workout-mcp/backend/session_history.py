"""Keep chronological evidence separate from display ordering and daily samples."""

from collections import defaultdict
from datetime import date, datetime, timedelta
from psycopg.types.json import Jsonb

from . import progress
from .session_db import day_value, iso, digest, check, SEOUL
from .service import goal


def observations(c, owner, names=None):
    rows = c.execute(
        """select session_id,record_id,workout_date,routine,exercise,record,source_kind,status,
        started_at,ended_at,performed_at,time_source,actual_order,confirmed_at,version,target,slot_id,equipment_id
        from workout_private_history where owner=%s and (%s::text[] is null or exercise=any(%s))
        order by workout_date,started_at nulls first,session_id,actual_order nulls first,performed_at nulls first,record_id""",
        (owner, names, names),
    )
    for (
        sid,
        rid,
        day,
        routine,
        name,
        record,
        source,
        state,
        start,
        end,
        at,
        origin,
        order,
        stored,
        version,
        target,
        slot,
        option,
    ) in rows:
        yield dict(
            id=str(rid),
            session=str(sid),
            date=day.isoformat(),
            routine=routine,
            exercise=name,
            record=record,
            source=source,
            state=state,
            started_at=iso(start),
            ended_at=iso(end),
            performed_at=iso(at),
            time_source=origin,
            order=order,
            received_at=record.get('received_at') if source == 'native' else None,
            committed_at=iso(stored),
            version=version,
            target=target,
            slot_id=slot,
            equipment_id=option,
            sets=record.get('sets')
            or [
                dict(weight=w, reps=n, unit=record.get('unit'))
                for w, n in zip(
                    record.get('weights')
                    or [record.get('weight')] * len(record['reps']),
                    record['reps'],
                )
            ],
            total=sum(record['reps']),
        )


def interval(r):
    if r['performed_at']:
        return (r['performed_at'],) * 2
    if r['started_at']:
        return r['started_at'], r['ended_at']
    start = datetime.fromisoformat(r['date']).replace(tzinfo=SEOUL)
    return iso(start), iso(start + timedelta(days=1, microseconds=-1))


def before(a, b):
    if a['session'] == b['session'] and a['order'] and b['order']:
        return a['order'] < b['order']
    end = interval(a)[1]
    return bool(end and end < interval(b)[0])


def latest(rows):
    if not rows:
        return None
    candidate = rows[0]
    for row in rows[1:]:
        if before(candidate, row):
            candidate = row
    if all(r is candidate or before(r, candidate) for r in rows):
        return candidate
    return None


def daily_groups(rows, target):
    groups = defaultdict(dict)
    for row in rows:
        rec = row['record']
        sample = progress.Session(
            row['date'], rec, target['sets'], target['reps_min'], target['reps_max']
        )
        if not sample.complete or sample.kind == 'partial':
            continue
        key = sample.key
        best = groups[key].get(row['date'])
        if not best or best[0] < sample.total:
            groups[key][row['date']] = (sample.total, [row])
        elif best[0] == sample.total:
            best[1].append(row)
    return [
        [(n, entries) for _, (n, entries) in sorted(days.items())]
        for days in groups.values()
    ]


def track(rows, as_of):
    ref = rows[0]
    t = ref['target']
    blocks = daily_groups(rows, t)
    chosen = latest(rows)
    # Tied latest attempts may be indistinguishable for this comparison.
    if not chosen:
        last_day = max(r['date'] for r in rows)
        tied = [r for r in rows if r['date'] == last_day]
        if (
            len({digest((r['record']['weights'], r['record']['reps'])) for r in tied})
            == 1
        ):
            chosen = tied[0]
    groups = []
    for block in blocks:
        series = [entries[0] for _, entries in block]
        a = progress.analyze(
            ref['exercise'],
            series,
            t['sets'],
            t['reps_min'],
            t['reps_max'],
            as_of,
            detail=True,
        )
        status = a['status']['code']
        if not ref['record'].get('unit') and not ref['record'].get('bodyweight'):
            status = 'collecting'
        groups.append(
            dict(
                daily=[n for n, _ in block],
                status=status,
                delta=a['latest']['delta'],
                last=series[-1]['date'],
            )
        )
    groups.sort(key=lambda g: g['last'])
    current = (
        groups[-1].copy() if groups else dict(daily=[], status='incomplete', delta=None)
    )
    if len(groups) > 1:
        if groups[-1]['last'] == groups[-2]['last']:
            current = dict(daily=[], status='collecting', delta=None)
        elif (
            chosen
            and chosen['record'].get('unit')
            and chosen['date'] == current['last']
        ):
            earlier = [r for r in rows if r['date'] < chosen['date']]
            old = latest(earlier)
            if old and old['session'] != chosen['session'] and before(old, chosen):
                pair = progress.analyze(
                    ref['exercise'],
                    [old, chosen],
                    t['sets'],
                    t['reps_min'],
                    t['reps_max'],
                    as_of,
                )
                if pair['status']['code'] == 'weight_up':
                    current['status'] = 'weight_up'
    return dict(
        current,
        groups=groups,
        equipment_id=ref['equipment_id'],
        target=t,
        version=ref['version'],
    )


def history(cmd, name):
    rows = list(observations(cmd.c, cmd.owner, [name]))
    sessions = set()
    best = {}
    volume = defaultdict(float)
    tracks = defaultdict(list)
    for r in rows:
        rec = r['record']
        unit = (
            'bodyweight' if rec.get('bodyweight') else rec.get('unit') or 'unspecified'
        )
        for v in r['sets']:
            if v.get('weight') is not None:
                volume[(r['equipment_id'], unit)] += float(v['weight']) * int(v['reps'])
        if r['source'] != 'native':
            continue
        sessions.add(r['session'])
        t = r['target']
        key = (
            r['routine'],
            r['slot_id'],
            r['equipment_id'],
            r['version'],
            digest(t),
            'mass' if unit in ('kg', 'lb') else unit,
        )
        tracks[key].append(r)
        if len(r['sets']) >= t['sets']:
            total = sum(rec['reps'][: t['sets']])
            best[r['session']] = max(best.get(r['session'], 0), total)
    groups = [track(v, cmd.received.astimezone(SEOUL).date()) for v in tracks.values()]
    current = groups[0] if len(groups) == 1 else {}
    return dict(
        records=rows,
        sessions=len(sessions),
        days=len({r['date'] for r in rows}),
        sets=sum(len(r['sets']) for r in rows),
        reps=sum(r['total'] for r in rows),
        latest=latest(rows),
        session_best=best,
        tracks=groups,
        volume=next(iter(volume.values())) if len(volume) == 1 else None,
        volumes=[
            dict(equipment_id=e, unit=u, volume=v) for (e, u), v in volume.items()
        ],
        daily=current.get('daily', []),
        status=current.get('status', 'collecting'),
    )


def targets(cmd, routine, day):
    rules = cmd.rules[routine]
    version = str(cmd.version) if cmd.version else digest(rules)
    args = (cmd.owner, day_value(day), routine, version)
    old = cmd.c.execute(
        'select targets from workout_private_daily_targets where owner=%s and workout_date=%s and routine=%s and version=%s',
        args,
    ).fetchone()
    if old:
        return old[0]
    rows = [r for r in observations(cmd.c, cmd.owner, list(rules)) if r['date'] < day]
    result = []
    for name, t in rules.items():
        for opt in t.get('equipment_options') or [{}]:
            records = [
                r
                for r in rows
                if r['exercise'] == name and r['equipment_id'] == opt.get('id')
            ]
            native = [r for r in records if r['source'] == 'native']
            recent = latest(records)
            if native and (not recent or recent['version'] != version):
                recent = None
            values = goal(
                recent['record'] if recent else None,
                t['sets'],
                t['reps_min'],
                t['reps_max'],
            )
            result.append(dict(name=name, equipment_id=opt.get('id'), sets=values))
    cmd.c.execute(
        'insert into workout_private_daily_targets values(%s,%s,%s,%s,%s)',
        (*args, Jsonb(result)),
    )
    return result


def review_rows(c, owner, routine, day, start, names):
    """Anonymize the grouping, preserving multiple identical sessions."""
    groups = defaultdict(list)
    for r in observations(c, owner):
        if r['source'] != 'native' or r['date'] > day.isoformat():
            continue
        if r['date'] < start.isoformat() and (
            r['routine'] != routine or r['exercise'] not in names
        ):
            continue
        item = {
            k: r[k]
            for k in (
                'date',
                'routine',
                'exercise',
                'slot_id',
                'equipment_id',
                'state',
                'order',
                'started_at',
                'ended_at',
                'performed_at',
                'time_source',
                'target',
                'version',
            )
        }
        item['record'] = {
            k: r['record'][k] for k in ('weights', 'reps', 'unit', 'bodyweight')
        }
        item['routine_version'] = int(r['version']) if r['version'].isdigit() else 0
        groups[r['session']].append(item)
    canonical = sorted(
        [sorted(items, key=digest) for items in groups.values()], key=digest
    )
    return [
        dict(x, session_group=i) for i, entries in enumerate(canonical) for x in entries
    ]
