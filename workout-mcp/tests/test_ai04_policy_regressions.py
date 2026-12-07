"""AI04-R01/R02. Exercise the real synthesis/validation path using server-owned synthetic records."""
import asyncio
from unittest.mock import patch

import pytest

from backend.routine_review_analysis import analyze
from backend.routine_review_synthesis import _fixture, evaluate_fixture
from test_ai04_evaluation_gates import assert_published_input
from test_routine_ai04_contract import SyntheticTransport, reply, rest


def assess(snapshot, profile, make_changes):
    """Build the intervention from the exact server evidence sent to the offline model double."""
    class Intervention(SyntheticTransport):
        async def complete(self, body, timeout):
            import json
            request = json.loads(body['messages'][-1]['content'])
            rows = make_changes(request)
            self.payload = reply(*rows)
            return await super().complete(body, timeout)

    transport = Intervention()
    with patch('backend.routine_review_synthesis._fixture', return_value=(snapshot, profile)):
        result = asyncio.run(evaluate_fixture('priority', transport, mode='gemma'))
    assert len(transport.requests) == 1
    assert_published_input(snapshot, profile)
    return result


def fields(request, *ids):
    facts = {row['id']: row for row in request['facts']}
    return [{field: facts[key][field] for field in ('id', 'value', 'unit')} for key in ids]


def volume(request, *, kind='sets', after=4, series='t2-e1-s1', fact='samples'):
    return {**rest('SCI-ACSM-2026'), 'key': 'load', 'kind': kind, 'after': after,
            'facts': fields(request, 't2-' + kind, 'volume-recent-chest-direct', series + '-' + fact)}


def order(request):
    return {**rest('SCI-ORDER-2021'), 'key': 'order', 'kind': 'position', 'after': 1,
            'priority': 2, 'facts': fields(request, 't2-position')}


def test_r01_first_heavier_session_has_no_comparison_and_only_that_change_is_withheld():
    snapshot, profile = _fixture('priority')
    snapshot['records'][0]['record'].update(weights=[45] * 3, reps=[6] * 3)
    result = assess(snapshot, profile, lambda req: [volume(req), order(req)])
    assert [row['kind'] for row in result['candidates']] == ['position'], 'R01_SINGLE_NEW_LOAD'
    progress = next(a for a in result['axes'] if a['axis'] == 'progression')['metrics']['series'][0]
    assert (progress['status'], progress['comparable_samples']) == ('adapting', 1)
    assert len(result['axes']) == 6 and result['findings']['defer'][0]['reason']


@pytest.mark.parametrize('kind,after', [('sets', 4), ('reps', [7, 14])])
def test_r01_performance_proof_can_allow_a_novel_proposal_without_improvement_or_rep_ceiling(kind, after):
    snapshot, profile = _fixture('priority')
    for row in snapshot['records']:
        row['record']['reps'] = [9] * 3
    assert all((c['kind'], c['after']) != (kind, after) for c in analyze(snapshot, profile)['candidates'])
    report = assess(snapshot, profile, lambda req: [volume(req, kind=kind, after=after, fact='comparison')])
    candidate, = report['candidates']
    assert (candidate['kind'], candidate['after']) == (kind, after)


@pytest.mark.parametrize('n', [1, 2])
def test_r01_second_same_load_observation_enables_comparison_not_a_new_scientific_cutoff(n):
    snapshot, profile = _fixture('priority')
    for row in snapshot['records'][:n]:
        row['record'].update(weights=[45] * 3, reps=[6] * 3)
    report = assess(snapshot, profile, lambda req: [volume(req)])
    assert bool(report['candidates']) == (n == 2), 'R01_IDENTIFIABLE_PAIR'
    if n == 2:
        checked = report['candidates'][0]['validation']
        assert checked['status'] == 'caution' and checked['warnings']
        assert 't2-e1-s1-comparison' in checked['server_evidence_ids']


@pytest.mark.parametrize('defect', ['unknown_unit', 'other_equipment', 'different_loads'])
def test_r01_no_pooling_separate_tracks_to_manufacture_a_comparison(defect):
    snapshot, profile = _fixture('priority')
    selected = next(r for r in snapshot['routines'] if r['id'] == snapshot['routine'])
    if defect == 'other_equipment':
        selected['exercises'][1]['equipment_options'] = [
            {'id': 'first', 'label': '합성 A'}, {'id': 'second', 'label': '합성 B'}]
        for row in snapshot['records']:
            row['equipment_id'] = 'first'
    elif defect == 'different_loads':
        for i, row in enumerate(snapshot['records']):
            row['record']['weights'] = [50 - i] * 3
    else:
        snapshot['records'][0]['record'].pop('unit')
    report = assess(snapshot, profile, lambda req: [volume(req)])
    assert not report['candidates'] and report['recommendation']['status'] == 'insufficient_data'


@pytest.mark.parametrize('weekly,expected', [([], None), (['PUSH B','PUSH B'], (10, 14)),
                                            (['PULL B'], (0, 0))])
def test_r01_muscle_weekly_volume_and_exercise_sets_have_distinct_denominators(weekly, expected):
    snapshot, profile = _fixture('priority')
    profile['weekly_plan'] = weekly
    # Exercise 3→5 per session; twice a week means 4 more *planned* direct chest sets.
    report = assess(snapshot, profile, lambda req: [volume(req, after=5, fact='comparison')])
    candidate, = report['candidates']
    checked = candidate.get('validation', {})
    assert 'weekly_direct_sets' in checked, 'R01_VOLUME_CONTEXT'
    estimate = checked['weekly_direct_sets']
    if expected is None:
        assert estimate is None
    else:
        assert (estimate['before'], estimate['after']) == expected
    assert candidate['before'] == 3 and candidate['after'] == 5
    assert checked['status'] in ('pass', 'caution')
    if weekly == ['PUSH B', 'PUSH B']:
        assert checked['status'] == 'caution' and checked['warnings']


def test_r01_rep_range_does_not_add_muscle_sets_or_imply_achieved_repetitions():
    snapshot, profile = _fixture('priority')
    result = assess(snapshot, profile, lambda req: [volume(req, kind='reps', after=[8, 15])])
    candidate, = result['candidates']
    estimate = candidate.get('validation', {}).get('weekly_direct_sets')
    assert estimate and estimate['before'] == estimate['after'] == 5, 'R01_REP_RANGE_IS_NOT_EXTRA_SETS'


def test_r02_maintenance_dose_paper_cannot_justify_rest_but_preserves_order_and_axes():
    snapshot, profile = _fixture('priority-maintenance')
    result = assess(snapshot, profile, lambda req: [rest('SCI-MAINT-2011'), order(req)])
    assert [c['kind'] for c in result['candidates']] == ['position'], 'R02_IRRELEVANT_PAPER'
    assert len(result['axes']) == 6 and result['findings']['defer'][0]['reason']


@pytest.mark.parametrize('goal,study,level', [('strength', 'SCI-REST-STRENGTH', 'direct'),
                                               ('maintenance', 'SCI-REST-STRENGTH', 'indirect')])
def test_r02_same_rest_change_requires_relevant_study_and_documents_transfer_limits(goal, study, level):
    snapshot, profile = _fixture('priority')
    profile['goal'] = goal
    result = assess(snapshot, profile, lambda req: [rest(study)])
    assert [c['after'] for c in result['candidates']] == [180], 'R02_APPLICABLE_CITATION'
    checked = result['candidates'][0].get('validation', {})
    assert checked.get('research_support') == level, 'R02_TRANSFER_LIMITS'
    if level == 'indirect':
        assert checked['status'] == 'caution' and checked['warnings']


def test_r02_unavailable_paper_is_integrity_error_while_unmatched_direction_is_local_defer():
    snapshot, profile = _fixture('priority-maintenance')
    bad_id = assess(snapshot, profile, lambda req: [rest('fabricated-study'), order(req)])
    assert bad_id['recommendation']['status'] == 'validation_error' and not bad_id['candidates']
    opposite = {**rest('SCI-REST-STRENGTH'), 'after': 60}
    report = assess(snapshot, profile, lambda req: [opposite, order(req)])
    assert [c['kind'] for c in report['candidates']] == ['position'], 'R02_DIRECTIONAL_TRANSFER'


def test_r02_mixed_citations_preserve_which_study_supports_the_change():
    snapshot, profile = _fixture('priority')
    proposal = {**rest(), 'science': ['SCI-REST-2024', 'SCI-ORDER-2021']}
    result = assess(snapshot, profile, lambda req: [proposal])
    candidate, = result['candidates']
    assert candidate['science_ids'] == proposal['science']
    assert candidate['validation'].get('research_by_id') == {
        'SCI-REST-2024': 'direct', 'SCI-ORDER-2021': 'context_only'}, 'R02_MIXED_SUPPORT'
    assert candidate['validation']['warnings']


def test_r01_no_workout_days_is_not_an_observed_zero_dose_but_current_records_can_ground_it():
    snapshot, profile = _fixture('priority')
    snapshot['records'] = snapshot['records'][:2]
    for row, day in zip(snapshot['records'], ['2026-12-01', '2026-12-02']):
        row['date'] = day
    def proposal(req, volume_reference):
        change = volume(req)
        change['facts'] = fields(req, 't2-sets', 't2-e1-s1-samples', volume_reference)
        return [change]
    unobserved = assess(snapshot, profile, lambda req: proposal(req, 'volume-recent-chest-direct'))
    assert not unobserved['candidates'] and unobserved['findings']['defer'], 'R01_NO_HISTORY_IS_NOT_ZERO'
    observed = assess(snapshot, profile, lambda req: proposal(req, 'volume-current_week-chest-direct'))
    candidate, = observed['candidates']
    assert candidate['validation']['observed_four_week_direct_sets']['recent'] is None
    assert candidate['validation']['warnings'], 'R01_PARTIAL_CURRENT_WEEK'
