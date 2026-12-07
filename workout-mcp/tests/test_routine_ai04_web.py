"""Browser acceptance gate for synthetic response provenance. No external model."""
import pytest
from playwright.sync_api import expect

from test_agent_web import browser_page, chromium, hosted, open_pull_b, tls


@pytest.mark.parametrize('source,label', [('gemma_mock', 'Gemma 모의 추천'),
                                          ('gemma_live', 'Gemma 실제 추천')])
def test_web_identifies_recommendation_source(hosted, browser_page, source, label):
    with hosted(enabled=False, review_enabled=True) as server:
        page = browser_page(server, 393)

        def override_response(route):
            original = route.fetch()
            assert original.ok
            report = original.json()
            report.update(source='model', recommendation={
                'source': source, 'status': 'no_change', 'error_code': None},
                candidates=[])
            route.fulfill(response=original, json=report)

        page.route('**/api/routine-review/analyze', override_response)
        open_pull_b(page)
        page.get_by_role('button', name='이 루틴 점검하기').click()
        region = page.get_by_role('region', name='PULL B 루틴 점검')
        region.get_by_label('운동 목표', exact=True).select_option('strength')
        region.get_by_role('button', name='분석하기').click()
        expect(region.get_by_role('heading', name='점검 결과')).to_be_visible()
        expect(region).to_contain_text(label, timeout=1500)
        expect(region.get_by_role('button', name='선택한 변경 미리보기')).to_be_hidden()
        assert not server.rows()['proposals']
