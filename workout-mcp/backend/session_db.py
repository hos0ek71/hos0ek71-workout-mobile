"""Authenticated session commands. All mutations share the account's v1 write lock."""

from datetime import datetime, timezone, date
from zoneinfo import ZoneInfo
from uuid import UUID, uuid4
from hashlib import sha256
import json
import re

import psycopg
from psycopg.types.json import Jsonb

from . import equipment, session_migration as migration
from .postgres_store import owner_key
from .workbook import Blocked

SEOUL = ZoneInfo('Asia/Seoul')
STALE = '운동 상태가 바뀌었습니다. 다시 열어 확인해 주세요.'


def now():
    return datetime.now(timezone.utc)


def iso(t):
    return t.astimezone(timezone.utc).isoformat() if t else None


def check(ok, message=STALE):
    if not ok:
        raise Blocked(message)


def digest(obj):
    return sha256(
        json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    ).hexdigest()


def day_value(day):
    check(date.fromisoformat(day).isoformat() == day, '운동일을 확인하세요.')
    return day


def specified(day, at):
    check(day and re.fullmatch(r'[0-9]{2}:[0-9]{2}', at), '운동일과 시각을 확인하세요.')
    return iso(datetime.fromisoformat(day + 'T' + at).replace(tzinfo=SEOUL))


def validate_order(rows):
    ordered = sorted(
        (r for r in rows if r.get('order') is not None), key=lambda r: r['order']
    )
    orders = [r['order'] for r in ordered]
    check(
        all(type(v) == int and v > 0 for v in orders)
        and len(set(orders)) == len(orders),
        '실제 수행 순서를 확인하세요.',
    )
    manual = [
        r['performed_at'] for r in ordered if r.get('time_source') == 'user_specified'
    ]
    check(manual == sorted(manual), '직접 입력한 시각과 순서가 일치하지 않습니다.')


class Commands:
    def __init__(self, service, c, owner, received, epoch):
        self.service, self.c, self.owner, self.received, self.epoch = (
            service,
            c,
            owner,
            received,
            epoch,
        )
        self.version, public = service.store._current_routines(c, owner)
        self.rules = service.store._exercise_rules(public)

    def one(self, query, *params):
        return self.c.execute(query, (self.owner, *params)).fetchone()

    def load(self, id):
        row = self.one(
            """select session_id,routine_id,workout_date,capture_mode,started_at,ended_at,status,s.revision,
            d.revision,items,journal,config,coalesce(routine_version,0)
            from workout_private_sessions s join workout_private_session_drafts d using(owner,session_id)
            where owner=%s and session_id=%s""",
            id,
        )
        check(row)
        (
            sid,
            routine,
            day,
            mode,
            a,
            b,
            state,
            rev,
            dr,
            items,
            journal,
            config,
            version,
        ) = row
        s = dict(
            id=str(sid),
            routine=routine,
            day=day.isoformat() if day else None,
            mode=mode,
            started_at=iso(a),
            ended_at=iso(b),
            state=state,
            revision=rev,
            draft_revision=dr,
            items=items,
            version=version,
        )
        if version != self.version and (dr or items):
            check(
                journal.get('snapshot')
                == digest([sid.hex, version, config, s['day'], dr, items]),
                '원래 초안을 확인할 수 없습니다.',
            )
        return s, journal, config

    def start(self, routine, start_key, mode='live', day=None, delayed=False):
        check(mode in ('live', 'retrospective') and type(delayed) == bool)
        live = mode == 'live'
        signature = digest([routine, mode, day])
        old = self.one(
            'select session_id,start_digest from workout_private_sessions where owner=%s and start_key=%s',
            start_key,
        )
        if old:
            check(old[1] == signature)
            return self.load(old[0])[0]
        check(
            not live or (day is None and not delayed),
            '지연된 운동은 과거 기록에서 운동일을 확인하세요.',
        )
        if live:
            day = self.received.astimezone(SEOUL).date().isoformat()
        elif day is not None:
            day_value(day)
        config = self.rules.get(routine)
        check(config, '운동할 루틴을 선택하세요.')
        sid = uuid4()
        self.c.execute(
            """insert into workout_private_sessions(owner,session_id,source_kind,start_key,start_digest,workout_date,routine_id,
            capture_mode,started_at,status,routine_version,baseline_ref,config)
            values(%s,%s,'native',%s,%s,%s,%s,%s,%s,'open',%s,%s,%s)""",
            (
                self.owner,
                sid,
                start_key,
                signature,
                day,
                routine,
                mode,
                self.received if live else None,
                self.version or None,
                None if self.version else digest(config),
                Jsonb(config),
            ),
        )
        self.c.execute(
            'insert into workout_private_session_drafts(owner,session_id) values(%s,%s)',
            (self.owner, sid),
        )
        return self.load(sid)[0]

    def save(self, s, journal, *, bump=False):
        validate_order(
            s['items']
            + [
                dict(order=o, performed_at=iso(at), time_source=source)
                for o, at, source in self.c.execute(
                    'select actual_order,performed_at,time_source from workout_private_exercise_records where owner=%s and session_id=%s',
                    (self.owner, s['id']),
                )
            ]
        )
        s['draft_revision'] += 1
        (config,) = self.one(
            'select config from workout_private_sessions where owner=%s and session_id=%s',
            s['id'],
        )
        journal['snapshot'] = digest(
            [
                UUID(s['id']).hex,
                s['version'],
                config,
                s['day'],
                s['draft_revision'],
                s['items'],
            ]
        )
        if bump:
            s['revision'] += 1
        self.c.execute(
            'update workout_private_session_drafts set items=%s,revision=%s,journal=%s where owner=%s and session_id=%s',
            (
                Jsonb(s['items']),
                s['draft_revision'],
                Jsonb(journal),
                self.owner,
                s['id'],
            ),
        )
        self.c.execute(
            'update workout_private_sessions set workout_date=%s,revision=%s where owner=%s and session_id=%s',
            (s['day'], s['revision'], self.owner, s['id']),
        )
        return s

    def item(self, s, config, x, old):
        check(isinstance(x, dict))
        prior = old.pop(x['id']) if 'id' in x else None
        if prior and x == prior:
            return prior
        check(not prior or not prior.get('receipts'))
        check(set(x) <= set('name memo sets slot_id equipment_id at order id'.split()))
        name = x['name']
        rule = config[name]
        options = equipment.option_map(rule)
        if options:
            check(
                not self.service.store.equipment_read_only
                and x.get('slot_id') == rule['slot_id']
                and x.get('equipment_id') in options,
                '사용한 기구를 선택하세요.',
            )
        else:
            check('slot_id' not in x and 'equipment_id' not in x)
        check(all(set(v) <= {'weight', 'unit', 'reps'} for v in x['sets']))
        check(not x.get('at') or s['mode'] == 'retrospective')
        at = specified(s['day'], x['at']) if x.get('at') else None
        data = self.service._normalize(
            dict(
                date=s['day'] or '2000-01-01',
                routine=s['routine'],
                records=[x],
                memo=x.get('memo', ''),
            ),
            dict(exercises=[(name,)], body=''),
        )
        record = data['records'][0]
        if options:
            record.update(
                slot_id=rule['slot_id'],
                equipment_id=x['equipment_id'],
                equipment_label=options[x['equipment_id']],
            )
        migration.expand(record)
        return dict(
            x,
            id=prior['id'] if prior else str(uuid4()),
            performed_at=at,
            time_source='user_specified' if at else 'unknown',
            memo=data['memo'],
            record=record,
            target={k: rule[k] for k in ('sets', 'reps_min', 'reps_max')},
        )

    def selection(self, s, selected):
        check(
            isinstance(selected, list)
            and selected
            and len(set(selected)) == len(selected)
        )
        items = {x['id']: x for x in s['items']}
        chosen = [items[k] for k in selected]
        for x in chosen:
            original = x.get('original', [s['id'], x['id']])
            receipts = {
                str(i): str(key)
                for i, key in self.c.execute(
                    """select set_no,event_key from workout_private_completion_receipts
                where owner=%s and original_session_id=%s and record_id=%s""",
                    (self.owner, *original),
                )
            }
            check(receipts == x.get('receipts', {}))
        return chosen

    def stamp(self, s, j, key, signature, record, delayed=False, set_no=None):
        check(s['mode'] == 'live' and type(delayed) == bool)
        (x,) = self.selection(s, [record])
        check('original' not in x)
        if set_no is not None:
            check(type(set_no) == int and 1 <= set_no <= len(x['sets']))
        n = set_no or 0
        receipts = x.setdefault('receipts', {})
        check('0' not in receipts and str(n) not in receipts)
        receipts[str(n)] = key
        value = None if delayed else iso(self.received)
        if n:
            x['sets'][n - 1]['completed_at'] = value
        else:
            x['received_at'] = iso(self.received)
            x['performed_at'] = value
            x['time_source'] = 'unknown' if delayed else 'live'
        check(not value or value >= s['started_at'])
        if not n and value:
            check(all((v.get('completed_at') or '') <= value for v in x['sets']))
        self.save(s, j)
        self.c.execute(
            """insert into workout_private_completion_receipts
            (owner,original_session_id,event_key,record_id,set_no,received_at,delayed,digest,result)
            values(%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                self.owner,
                s['id'],
                key,
                record,
                n,
                self.received,
                delayed,
                signature,
                Jsonb(s),
            ),
        )
        return s

    def preview(self, s, selected, recover=False):
        check(
            type(recover) == bool and recover == (self.version != s['version']),
            '루틴이 변경되었습니다. 원래 운동으로 저장할지 확인하세요.',
        )
        check(s['day'], '운동일을 선택하세요.')
        chosen = self.selection(s, selected)
        token = uuid4().hex
        p = dict(
            _session=True,
            id=s['id'],
            signature=digest(s),
            selected=selected,
            version=self.version,
            recover=recover,
            epoch=self.epoch,
        )
        self.c.execute(
            'insert into workout_private_confirmations(owner,token,payload) values(%s,%s,%s)',
            (self.owner, token, Jsonb(p)),
        )
        return dict(
            token=token, preview=chosen, day=s['day'], state='prepared', recover=recover
        )

    def commit(self, token):
        row = self.one(
            """select payload,result,created_at>=clock_timestamp()-interval '15 minutes'
             from workout_private_confirmations where owner=%s and token=%s for update""",
            token,
        )
        check(row and row[0].get('_session'))
        p, res, valid = row
        if res is not None:
            return res
        check(valid and p['version'] == self.version and p['epoch'] == self.epoch)
        s, j, config = self.load(p['id'])
        check(
            s['state'] == 'open'
            and digest(s) == p['signature']
            and p['recover'] == (self.version != s['version'])
        )
        for x in self.selection(s, p['selected']):
            check(
                not x.get('equipment_id') or not self.service.store.equipment_read_only
            )
            record = dict(
                x['record'],
                sets=x['sets'],
                received_at=x.get('received_at'),
                receipts=x.get('receipts', {}),
                original=x.get('original'),
            )
            self.c.execute(
                """insert into workout_private_exercise_records
                (owner,session_id,record_id,exercise,slot_id,equipment_id,actual_order,performed_at,time_source,committed_at,memo,record,target,token)
                values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    self.owner,
                    s['id'],
                    x['id'],
                    x['name'],
                    x.get('slot_id'),
                    x.get('equipment_id'),
                    x.get('order'),
                    x['performed_at'],
                    x['time_source'],
                    now(),
                    x['memo'],
                    Jsonb(record),
                    Jsonb(x['target']),
                    token,
                ),
            )
            migration.insert_sets(self.c, self.owner, x['id'], record, x['sets'])
            s['items'].remove(x)
        self.save(s, j, bump=True)
        self.c.execute(
            'update workout_private_confirmations set result=%s where owner=%s and token=%s',
            (Jsonb(s), self.owner, token),
        )
        return s

    def move(self, s, j, selected, target, target_revision, consent):
        dest, dj, rules = self.load(target)
        check(
            consent is True
            and s['version'] != self.version
            and dest['version'] == self.version
            and dest['state'] == 'open'
            and dest['day'] == s['day']
            and dest['mode'] == s['mode']
            and dest['draft_revision'] == target_revision
        )
        for x in self.selection(s, selected):
            rule = rules[x['name']]
            check(
                all(rule[k] == v for k, v in x['target'].items())
                and self.service.store._record_allowed(x['record'], rules)
            )
            for n in x.get('receipts', {}):
                at = (
                    x['sets'][int(n) - 1].get('completed_at')
                    if int(n)
                    else x['performed_at']
                )
                check(
                    at and at >= dest['started_at'],
                    '이전 운동에서 완료한 기록입니다. 원래 운동에 저장하세요.',
                )
            moved = dict(x, id=str(uuid4()))
            if x.get('receipts'):
                moved['original'] = x.get('original', [s['id'], x['id']])
            dest['items'].append(moved)
            s['items'].remove(x)
        self.save(dest, dj)
        return self.save(s, j)

    def change(self, action, id, revision, draft_revision, key=None, **data):
        s, j, config = self.load(id)
        if 'delayed' in data:
            check(
                action in ('complete', 'close', 'cancel')
                and type(data['delayed']) == bool
            )
        signature = digest(
            [
                action,
                id,
                revision,
                draft_revision,
                {k: v for k, v in data.items() if k != 'delayed'},
            ]
        )
        if action in ('edit', 'move', 'complete'):
            check(str(UUID(key)) == key)
            if action == 'complete':
                old = self.one(
                    'select digest,result from workout_private_completion_receipts where owner=%s and original_session_id=%s and event_key=%s',
                    id,
                    key,
                )
                if old:
                    check(old[0] == signature)
                    return old[1]
            elif key in j:
                check(j[key]['signature'] == signature)
                if action == 'move':
                    return j[key]['result']
                check(
                    s['draft_revision'] == j[key]['revision'] and s['state'] == 'open'
                )
                return s
        if action in ('close', 'cancel') and j.get('finished') == signature:
            return s
        check(
            s['state'] == 'open'
            and type(revision) == type(draft_revision) == int
            and (revision, draft_revision) == (s['revision'], s['draft_revision'])
        )
        if action == 'preview':
            return self.preview(s, **data)
        if action == 'move':
            result = self.move(s, j, **data)
            j[key] = dict(signature=signature, result=result)
            self.c.execute(
                'update workout_private_session_drafts set journal=%s where owner=%s and session_id=%s',
                (Jsonb(j), self.owner, id),
            )
            return result
        if action in ('close', 'cancel', 'date'):
            saved = self.one(
                'select 1 from workout_private_exercise_records where owner=%s and session_id=%s limit 1',
                id,
            )
            if action == 'date':
                check(
                    s['mode'] == 'retrospective'
                    and not saved
                    and set(data) <= {'day', 'reconfirm'}
                )
                day = day_value(data['day'])
                for x in s['items']:
                    if x.get('at'):
                        check(
                            data.get('reconfirm') is True,
                            '새 운동일의 시각을 다시 확인하세요.',
                        )
                        x['performed_at'] = specified(day, x['at'])
                j.setdefault('dates', []).append([s['day'], day, iso(self.received)])
                s['day'] = day
                return self.save(s, j, bump=True)
            check(
                not s['items'] and bool(saved) == (action == 'close'),
                '남은 초안을 확인하세요.',
            )
            check(set(data) <= {'delayed'} and type(data.get('delayed', False)) == bool)
            state = 'closed' if saved else 'cancelled'
            end = (
                self.received
                if s['mode'] == 'live' and not data.get('delayed')
                else None
            )
            if end:
                check(
                    not self.one(
                        'select 1 from workout_private_completion_receipts where owner=%s and original_session_id=%s and received_at>%s',
                        id,
                        end,
                    )
                )
            j['finished'] = signature
            self.save(s, j, bump=True)
            self.c.execute(
                'update workout_private_sessions set status=%s,closed_at=%s,ended_at=%s where owner=%s and session_id=%s',
                (state, now(), end, self.owner, id),
            )
            return self.load(id)[0]
        check(
            self.version == s['version'],
            '루틴이 바뀌었습니다. 원래 운동으로 저장해 주세요.',
        )
        if action == 'complete':
            return self.stamp(s, j, key, signature, **data)
        check(
            action == 'edit'
            and set(data) == {'items'}
            and isinstance(data['items'], list)
            and len(data['items']) <= 100
        )
        old = {x['id']: x for x in s['items']}
        s['items'] = [self.item(s, config, x, old) for x in data['items']]
        check(not any(x.get('receipts') for x in old.values()))
        j[key] = dict(signature=signature, revision=draft_revision + 1)
        return self.save(s, j)

    def run(self, action, data):
        if action == 'start':
            return self.start(**data)
        if action == 'resume':
            return self.load(**data)[0]
        if action == 'commit':
            return self.commit(**data)
        if action == 'list':
            return dict(
                version=self.version,
                sessions=[
                    self.load(row[0])[0]
                    for row in self.c.execute(
                        """select session_id from workout_private_sessions where owner=%s and status='open'
                order by workout_date desc,started_at desc,session_id desc""",
                        (self.owner,),
                    )
                ],
            )
        if action in ('history', 'targets'):
            from . import session_history

            return (
                session_history.history(self, **data)
                if action == 'history'
                else {'targets': session_history.targets(self, **data)}
            )
        return self.change(action, **data)


def dispatch(service, action, **data):
    received = now()
    owner = owner_key()
    try:
        with service.store.connect() as c:
            service.store._lock_workout(c, owner)
            mode, epoch = migration.state(c)
            check(mode == 'active', '운동 세션이 활성화되지 않았습니다.')
            return Commands(service, c, owner, received, epoch).run(action, data)
    except Blocked:
        raise
    except (
        psycopg.Error,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        OverflowError,
    ):
        raise Blocked(
            '운동을 처리하지 못했습니다. 입력과 최신 상태를 확인하세요.'
        ) from None
