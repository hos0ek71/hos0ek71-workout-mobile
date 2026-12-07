"""Review recommendations use only the latest server result and its cited evidence."""
from playwright.sync_api import expect

from test_agent_web import browser_page, chromium, hosted, open_pull_b, tls


def test_after_model_error_axes_survive_but_stale_choice_and_preview_do_not(hosted, browser_page):
    with hosted(enabled=False, review_enabled=True) as server:
        page = browser_page(server, 393)
        calls = []
        def respond(route):
            response = route.fetch()
            assert response.ok
            report = response.json()
            report['source'] = 'model'
            report['goal'] = 'strength'
            report['priority'] = 'chest'
            report['axes'][0]['evidence'].append({'id': 'aggregate', 'text': '같은 조건의 수행 값'})
            report['recommendation'] = {'source': 'gemma_mock', 'status': 'recommended', 'error_code': None}
            report['science_evidence'] = [{'evidence_id': 'ref', 'title': '검증된 휴식 연구',
                'url': 'https://doi.org/10.3389/fspor.2024.1429789', 'finding': '합성 연구 설명',
                'limitations': '실제 휴식 미기록', 'knowledge_version': 'syn1'}]
            report['candidates'] = [{'id': 'c', 'kind': 'rest_seconds', 'exercise': '하이로우',
                'reason': '계획 휴식 조정', 'uncertainty': '실제 휴식 미기록', 'before': 150,
                'validation': {'status': 'caution', 'warnings': ['이 변경 수치는 개인별 최적값으로 검증되지 않았습니다.'],
                               'server_evidence_ids': ['aggregate']},
                'after': 180, 'evidence_ids': [], 'science_ids': ['ref']}]
            if calls:
                report['recommendation'].update(status='model_error', error_code='model_timeout')
            calls.append(route.request.url)
            route.fulfill(response=response, json=report)
        page.route('**/api/routine-review/analyze', respond)
        open_pull_b(page)
        page.get_by_role('button', name='이 루틴 점검하기').click()
        region = page.get_by_role('region', name='PULL B 루틴 점검')
        region.get_by_label('운동 목표', exact=True).select_option('strength')
        region.get_by_role('button', name='분석하기').click()
        expect(region.get_by_role('link', name='검증된 휴식 연구').first).to_have_attribute(
            'href', 'https://doi.org/10.3389/fspor.2024.1429789')
        expect(region.get_by_text('이 변경 수치는 개인별 최적값으로 검증되지 않았습니다.', exact=False)).to_be_visible()
        expect(region.get_by_text('서버가 대조한 기록 · 같은 조건의 수행 값', exact=True)).to_be_visible()
        region.get_by_role('checkbox').check()
        expect(region.get_by_role('button', name='선택한 변경 미리보기')).to_be_enabled()
        region.get_by_role('button', name='조건 다시 선택').click()
        region.get_by_role('button', name='분석하기').click()
        expect(region.get_by_text('추천 생성 시간이 초과되었습니다.')).to_be_visible()
        expect(region.get_by_text('운동 볼륨', exact=True)).to_be_visible()
        expect(region.get_by_role('checkbox')).to_have_count(0)
        expect(region.get_by_role('button', name='선택한 변경 미리보기')).to_be_hidden()
        assert len(calls) == 2 and not server.rows()['proposals']
