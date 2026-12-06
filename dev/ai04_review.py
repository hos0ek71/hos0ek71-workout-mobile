"""Server-owned, repeatable AI-04 demo. This adapter is used only by the local fixture server."""
import asyncio
import json
from time import monotonic

from psycopg.types.json import Jsonb

from backend.postgres_store import owner_key
from backend.routine_review_service import RoutineReviewService
from backend.routine_review_store import ReviewError, ReviewStore
from backend.routine_review_ai04 import recommendation_mode
from backend.routine_review_synthesis import _fixture, evaluate_fixture
from .store import SyntheticStore


GOAL_VARIANTS = ('priority', 'priority-strength', 'priority-maintenance')
DEMO_FIXTURES = ('priority', 'steady', 'unknown', 'decline-strength')


class DemoTransport:
    """Deterministic mock completion. Never reads local credentials or sends a request."""
    async def complete(self, body, timeout):
        data = json.loads(body['messages'][-1]['content'])
        facts = {f['id']: f for f in data['facts']}
        studies = {s['evidence_id'] for s in data['science']}
        response = {'keep': [], 'defer': [], 'directions': [], 'changes': []}

        def proposal(key, fact, kind, after, study, reason, limit):
            ref = facts.get(fact)
            if not ref or study not in studies:
                return
            response['changes'].append({
                'key': key, 'target': ref['target'], 'kind': kind, 'after': after,
                'priority': len(response['changes']) + 1,
                'facts': [{k: ref[k] for k in ('id', 'value', 'unit')}], 'science': [study],
                'reason': reason, 'uncertainty': limit, 'requires': []})

        if data['priority'] == 'chest' and data['goal'] != 'maintenance':
            study = 'SCI-REST-STRENGTH' if data['goal'] == 'strength' else 'SCI-REST-2024'
            proposal('rest', 't2-rest', 'rest_seconds', 180, study, '계획 휴식을 늘린 뒤 수행을 비교할 수 있습니다.',
                     '실제 휴식시간을 기록하지 않아 개인의 최적 휴식은 알 수 없습니다.')
            proposal('order', 't2-position', 'position', 1, 'SCI-ORDER-2021',
                     '가슴이 우선이면 해당 운동을 먼저 배치하는 선택지가 있습니다.',
                     '실제 수행 순서는 기록되지 않았습니다.')
        return {'choices': [{'finish_reason': 'stop', 'message': {
            'content': json.dumps(response, ensure_ascii=False)}}]}


def _storage_snapshot(name):
    snapshot, _ = _fixture(name)
    # The editor wire format represents load as text and requires bodyweight.
    # Both the seed and its integrity check derive these fields from the known fixture.
    for item in snapshot['records']:
        record = item['record']
        weights = [str(w) for w in record['weights']]
        record.update(weights=weights, weight=weights[0] if len(set(weights)) == 1 else None,
                      bodyweight=False)
    snapshot['records'].sort(key=lambda row: row['date'])
    return snapshot


def seed_review(service, name):
    if not isinstance(service.store, SyntheticStore) or name not in DEMO_FIXTURES:
        raise ValueError('AI-04 requires the disposable fixture store and a registered case')
    snapshot = _storage_snapshot(name)
    owner = owner_key()
    with service.store.connect() as conn:
        conn.execute('INSERT INTO workout_private_routines(owner, version, routines, note) VALUES (%s,%s,%s,%s)',
                     (owner, snapshot['base_version'], Jsonb(snapshot['routines']), 'AI-04 합성 시작 루틴'))
        for item in snapshot['records']:
            conn.execute('INSERT INTO workout_private_records(owner, workout_date, routine, exercise, memo, record) '
                         'VALUES (%s,%s,%s,%s,%s,%s)',
                         (owner, item['date'], item['routine'], item['exercise'], '',
                          Jsonb({**item['record'], 'text': 'AI-04 합성 기록'})))


class FixtureStore(ReviewStore):
    def __init__(self, workout, name):
        super().__init__(workout)
        self.expected = _storage_snapshot(name)
        self.owner = owner_key()

    def snapshot(self, connection, owner, routine):
        if owner != self.owner:
            raise ReviewError(404, 'review_unavailable')
        if routine != self.expected['routine']:
            raise ReviewError(400, 'invalid_review_routine')
        # Check the entire disposable record set. Later-dated edits must invalidate
        # this immutable fixture too, even though they are outside the analysis window.
        counts = connection.execute('SELECT (SELECT count(*) FROM workout_private_records WHERE owner=%s), '
                                    '(SELECT count(*) FROM workout_private_equipment_records WHERE owner=%s)',
                                    (owner, owner)).fetchone()
        observed = super().snapshot(connection, owner, routine, as_of=self.expected['today'])
        if counts != (len(self.expected['records']), 0) or observed != self.expected:
            raise ReviewError(409, 'stale_review')
        return observed


class FixtureAnalyzer:
    def __init__(self, name):
        self.cases = GOAL_VARIANTS if name == 'priority' else (name,)
        self.transport = DemoTransport()
        self.mode = recommendation_mode()
        self.profiles = []
        for case in self.cases:
            snapshot, profile = _fixture(case)
            self.profiles.append({'routine': snapshot['routine'], **profile})

    def run(self, routine, profile, deadline):
        requested = {**profile, 'weekly_plan': sorted(profile['weekly_plan'])}
        for registered, case in zip(self.profiles, self.cases, strict=True):
            if {**registered, 'weekly_plan': sorted(registered['weekly_plan'])} == {'routine': routine, **requested}:
                # Only the registered name reaches synthesis. Never project the DB snapshot,
                # client-supplied fields or live credentials through this UI adapter.
                task = evaluate_fixture(case, self.transport, mode=self.mode, deadline=deadline)
                remaining = deadline - monotonic()
                return asyncio.run(asyncio.wait_for(task, timeout=max(0, remaining)))
        raise ReviewError(400, 'unregistered_review_profile')


class FixtureReviewService(RoutineReviewService):
    recheck_before_store = True

    def __init__(self, service, name, analyzer):
        super().__init__(service, analyzer=analyzer)
        self.store = FixtureStore(service.store, name)

    def _analyze_snapshot(self, snapshot, profile, deadline):
        return self.analyzer.run(snapshot['routine'], profile, deadline)
