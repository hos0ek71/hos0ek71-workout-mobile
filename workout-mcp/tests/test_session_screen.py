"""Exercise the normal browser module against a disposable database, without Clerk."""

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from test_workout_sessions import db, setup, make_app, ORIGIN


import pytest


@pytest.fixture
def screen(db):
    setup(db)
    events = []
    with (
        TestClient(make_app(db.store.dsn), base_url=ORIGIN) as client,
        sync_playwright() as pw,
    ):
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={'width': 390, 'height': 820})
        page.set_default_timeout(4000)

        def route(r):
            if r.request.url.endswith('/app'):
                html = client.get('/app').text
                shell = '<script>window.workoutWeb={ready:Promise.resolve(),sessionEpoch:()=>1,token:async()=>"web-a",endpoint:"/api/tool",setSessionVisibilityListener:()=>{}}</script>'
                html = (
                    html[: html.index('<script')]
                    + shell
                    + html[html.index('</head>') :]
                )
                r.fulfill(content_type='text/html', body=html)
            elif r.request.url.endswith('/api/tool'):
                request = r.request.post_data_json
                if request['name'] == 'workout_session':
                    events.append(request['arguments'])
                response = client.post(
                    '/api/tool', json=request, headers={'Authorization': 'Bearer web-a'}
                )
                r.fulfill(status=response.status_code, json=response.json())
            else:
                r.abort()

        page.route('**/*', route)
        page.goto(ORIGIN + '/app')
        yield page, events
        browser.close()


def test_session_screen(screen):
    page, events = screen
    page.get_by_text('어깨 · PUSH B', exact=False).first.click()
    page.get_by_text('운동 시작', exact=True).click()
    page.get_by_label('중량 1', exact=True).fill('40')
    page.get_by_label('반복 1', exact=True).fill('10')
    page.get_by_text('종목 완료', exact=True).click()
    page.get_by_role('button', name='저장 미리보기', exact=True).click()
    page.get_by_text('확정 저장', exact=True).click()
    page.get_by_text('운동 이력', exact=True).click()
    page.locator('#sessionEditor .sessions').get_by_text(
        '세션 1', exact=False
    ).wait_for()
    page.get_by_text('운동 끝내기', exact=True).click()
    page.get_by_text('운동을 마쳤습니다.', exact=True).wait_for()
    assert not any('performed_at' in e for e in events)
    assert [
        e['action']
        for e in events
        if e['action'] in ('start', 'complete', 'commit', 'close')
    ] == ['start', 'complete', 'commit', 'close']


def test_db36_04_switch_and_resume(screen):
    page, events = screen
    page.get_by_text('어깨 · PUSH B', exact=False).first.click()
    page.get_by_text('운동 시작', exact=True).click()
    page.get_by_label('중량 1', exact=True).fill('40')
    page.get_by_label('반복 1', exact=True).fill('10')
    page.get_by_label('종목', exact=True).select_option(index=1)
    page.get_by_text('운동 목록', exact=True).click()
    page.get_by_text('이어하기', exact=False).first.click()
    page.get_by_text('OHP · 40 × 10', exact=False).first.wait_for()
    assert len([x for x in events if x['action'] == 'edit']) == 1
    assert not any(x['action'] == 'commit' for x in events)


def test_db36_10_recover_from_selector(screen, db):
    from test_web import ISSUER
    from test_workout_sessions import account, add, start, item, PUSH, hist

    page, events = screen
    with account('a', ISSUER):
        add(db, start(db), item(at='11:00'))
        config = [r for r in db.list_routines()['routines'] if r['id'] != PUSH]
        db.apply_routines(db.propose_routines(config)['token'])
        page.reload()
        page.get_by_text('PUSH B · 이전 운동 복구').click()
        page.get_by_text('이어하기', exact=False).first.click()
        page.get_by_label('벤치프레스 시각 미상으로 변경').check()
        page.get_by_label('운동일', exact=True).fill('2026-12-11')
        page.once('dialog', lambda d: d.accept())
        page.get_by_text('운동일 확인', exact=True).click()
        page.get_by_text('원래 운동에 저장 미리보기', exact=True).click()
        page.get_by_text('확정 저장', exact=True).click()
        page.get_by_text('저장했습니다.', exact=True).wait_for()
        assert hist(db)['latest']['performed_at'] is None
        assert hist(db)['latest']['date'] == '2026-12-11'
