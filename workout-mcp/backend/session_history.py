"""Keep chronological evidence separate from display ordering and daily samples."""

from collections import defaultdict
from datetime import date, datetime, timedelta
from psycopg.types.json import Jsonb

from .write_boundary import write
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
    if session_key(a) == session_key(b) and a['order'] and b['order']:
        return a['order'] < b['order']
    end = interval(a)[1]
    return bool(end and end < interval(b)[0])


def session_key(row):
    return row.get('session', row.get('session_group'))


def latest(rows):
    """A unique sink in an acyclic partial order is reachable from every other item."""
    if not rows:
        return None
    from graphlib import TopologicalSorter, CycleError

    edges = {i: set() for i in range(len(rows))}
    bounds = [interval(r) for r in rows]
    for i, a in enumerate(rows):
        for j in range(i):
            b = rows[j]
            if session_key(a) == session_key(b) and a['order'] and b['order']:
                early, late = (i, j) if a['order'] < b['order'] else (j, i)
                edges[early].add(late)
            elif bounds[i][1] and bounds[i][1] < bounds[j][0]:
                edges[i].add(j)
            elif bounds[j][1] and bounds[j][1] < bounds[i][0]:
                edges[j].add(i)
    sinks = [i for i, out in edges.items() if not out]
    if len(sinks) != 1:
        return None
    try:
        TopologicalSorter(edges).prepare()
    except CycleError:
        return None
    return rows[sinks[0]]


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
        [
            (n, sorted(entries, key=lambda r: digest(r['record'])))
            for _, (n, entries) in sorted(days.items())
        ]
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
                assessment=a['status']
                if status == a['status']['code']
                else dict(
                    code=status, label='단위 미지정', detail='중량 단위 확인 필요'
                ),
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
            if old and session_key(old) != session_key(chosen) and before(old, chosen):
                pair = progress.analyze(
                    ref['exercise'],
                    [old, chosen],
                    t['sets'],
                    t['reps_min'],
                    t['reps_max'],
                    as_of,
                )
                if pair['status']['code'] == 'weight_up':
                    current.update(status='weight_up', assessment=pair['status'])
    return dict(
        current,
        groups=groups,
        equipment_id=ref['equipment_id'],
        target=t,
        version=ref['version'],
    )


def comparison_key(r):
    rec = r['record']
    unit = 'bodyweight' if rec.get('bodyweight') else rec.get('unit') or 'unspecified'
    return (
        r['routine'],
        r['slot_id'],
        r['equipment_id'],
        r['version'],
        digest(r['target']),
        'mass' if unit in ('kg', 'lb') else unit,
    )


def graph(report, rows, day):
    # Detail retains every observation. Only daily samples feed the status and spark.
    if not rows:
        return report
    points = report.get('sessions', []).copy()
    groups = defaultdict(list)
    labels = {}
    recent = latest(rows)
    legacy = report['latest']
    last_day = max(r['date'] for r in rows)
    if legacy and legacy['date'] >= last_day:
        recent = None
    if not legacy or legacy['date'] <= last_day:
        report['latest'] = None
    segments = {}
    for r in sorted(rows, key=lambda x: (x['date'], x['performed_at'] or '')):
        key = comparison_key(r)
        groups[key].append(r)
        t = r['target']
        args = (t['sets'], t['reps_min'], t['reps_max'])
        detail = progress.analyze(r['exercise'], [r], *args, day, detail=True)
        label = '세션 ' + str(labels.setdefault(r['session'], len(labels) + 1))
        label += ' · ' + (
            datetime.fromisoformat(r['performed_at'])
            .astimezone(SEOUL)
            .strftime('%H:%M')
            if r['performed_at']
            else '시각 미상'
        )
        sample = progress.Session(r['date'], r['record'], *args)
        point = detail['sessions'][0]
        if point['segment'] is not None:
            point['segment'] = segments.setdefault(
                (key, sample.key), -1 - len(segments)
            )
        if key[-1] == 'unspecified':
            for data in (point, detail['latest']):
                data.update(volume=None, e1rm=None)
        if r is recent:
            report.update(latest=detail['latest'], kind=detail['kind'])
            recent_point = point
        point['session_label'] = label
        points.append(point)
    if 'sessions' in report:
        report['sessions'] = sorted(points, key=lambda x: x['date'])
    if legacy and legacy['date'] > last_day:
        return report
    analysis = track(rows, day) if len(groups) == 1 else {}
    report['spark'] = analysis.get('daily', [])[-progress.SPARK_POINTS :]
    report['status'] = analysis.get('assessment') or dict(
        code=analysis.get('status', 'collecting'),
        label='비교 보류',
        detail='비교 가능한 조건을 확인하세요.',
    )
    if report['status']['code'] == 'weight_up' and recent:
        recent_point['event'] = 'weight_up'
    return report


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
        tracks[comparison_key(r)].append(r)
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
    write(cmd.c, 'target', (*args, Jsonb(result)))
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
