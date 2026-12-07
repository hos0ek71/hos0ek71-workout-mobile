"""All public literature must be reachable without gaining change authority."""
import json
import sys
from pathlib import Path

from backend import routine_review_science as science
from backend.routine_review_ai04_projection import project
from backend.routine_review_analysis import analyze

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def test_all_background_papers_reach_real_model_inputs_without_change_authority():
    from dev.ai04_development import development_inputs
    from backend.routine_review_ai04 import model_request
    catalog = json.loads(Path(science.__file__).with_name('routine_review_science_context.json').read_text())
    by_id = {c['evidence_id']: c for c in catalog}
    reached = set()
    for snapshot, profile in development_inputs():
        projection = project(snapshot, profile, analyze(snapshot, profile, recommend=False))
        request = model_request(projection)
        for card in json.loads(request['messages'][-1]['content'])['science']:
            key = card['evidence_id']
            if key in by_id:
                reached.add(key)
                assert card['title'] == by_id[key]['title'] and card['year'] == by_id[key]['year']
                assert card['limitations'] == by_id[key]['limitations']
                assert profile['goal'] in by_id[key]['goals']
                for kind in ('sets', 'reps', 'rest_seconds', 'position'):
                    assert science.change_research(projection.papers[key], profile['goal'], kind,
                                                  before=2, after=1) is None
    assert reached == set(by_id)
