"""AI04-R01/R02. Study designs, clinical outcomes and app transfer rules stay distinct."""
from backend import routine_review_science as science


def test_r01_source_doses_and_review_guidance_have_different_meanings():
    cards = science.load_catalog()
    entries = [s for c in cards for s in [c, *c.get('supporting_sources', [])]]
    by_doi = {s['doi'].lower(): s for s in entries}
    assert {'10.47206/ijsc.v1i1.81', '10.1519/jsc.0000000000003558',
            '10.1152/japplphysiol.00284.2026'} <= by_doi.keys()
    assert len({s['evidence_id'] for s in entries}) == len(entries)
    for s in entries:
        assert all(s.get(k) for k in ('knowledge_version', 'policy_version', 'population',
                                      'study_type', 'observation', 'limitations', 'policy_use'))
        assert 'numeric_guidance' in s
    guidance = by_doi['10.47206/ijsc.v1i1.81']['numeric_guidance']
    assert guidance['amount'] == 20 and guidance['unit'] == 'percent'
    assert guidance['denominator'] == 'previous_muscle_group_set_volume'
    assert guidance['period'] == 'training_cycle' and guidance['role'] == 'advisory'
    for doi in ('10.1519/jsc.0000000000003558', '10.1152/japplphysiol.00284.2026'):
        assert by_doi[doi]['numeric_guidance'] is None
        assert by_doi[doi]['observation']['weeks'] == 8


def test_r02_maintenance_rest_requires_an_explicit_limited_transfer():
    axes = {'targets': {'status': 'ok'}, 'progression': {'signals': ['hold']}}
    cards = {c['evidence_id']: c for c in science.select_science('maintenance', axes, ['rest_seconds', 'sets'])}
    assert 'SCI-REST-STRENGTH' in cards
    rest, volume = cards['SCI-REST-STRENGTH'], cards['SCI-MAINT-2011']
    assert 'maintenance' not in rest['goals']  # original study measured strength development
    assert rest['transfer_limitations']['maintenance']
    assert science.change_research(rest, 'maintenance', 'rest_seconds', before=150, after=180) == 'indirect'
    assert science.change_research(rest, 'maintenance', 'rest_seconds', before=150, after=120) is None
    assert science.change_research(volume, 'maintenance', 'rest_seconds', before=150, after=180) is None
    assert science.change_research(rest, 'strength', 'rest_seconds', before=150, after=180) == 'direct'


def test_r02_cited_topic_must_support_requested_operation():
    cards = {c['evidence_id']: c for c in science.load_catalog()}
    assert cards['SCI-ORDER-2021'].get('policy_version')
    def grade(name, kind, before, after):
        return science.change_research(cards[name], 'hypertrophy', kind, before=before, after=after)
    assert grade('SCI-ACSM-2026', 'sets', 3, 4) == 'direct'
    assert grade('SCI-ACSM-2026', 'reps', [8, 12], [8, 13]) == 'direct'
    assert grade('SCI-ORDER-2021', 'position', 2, 1) == 'direct'
    assert grade('SCI-ORDER-2021', 'reps', [8, 12], [8, 13]) is None
    assert grade('SCI-REST-2024', 'position', 2, 1) is None
