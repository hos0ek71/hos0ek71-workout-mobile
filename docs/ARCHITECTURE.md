# Workout 시스템 구조

## Workout MCP와 웹앱

| 모듈 | 책임 |
|---|---|
| [`app.py`](../workout-mcp/app.py) | Vercel용 FastAPI 진입점. OAuth 보호 자원 메타데이터, Streamable HTTP MCP와 브라우저 라우트의 대상을 구성한다. |
| [`backend/oauth.py`](../workout-mcp/backend/oauth.py), [`backend/web.py`](../workout-mcp/backend/web.py) | MCP 액세스 토큰과 Clerk 브라우저 세션 토큰을 각각 검증한다. 웹은 `/app`과 `/api/tool`을 제공한다. |
| [`backend/mcp_server.py`](../workout-mcp/backend/mcp_server.py), [`frontend/widget.html`](../workout-mcp/frontend/widget.html) | MCP 도구와 위젯 UI. 웹 로그인 셸이 동일 UI에 연결된다. 위젯 전용 실행과 모델에서 호출하는 루틴 변경의 범위를 구분한다. |
| [`backend/neon_service.py`](../workout-mcp/backend/neon_service.py), [`backend/postgres_store.py`](../workout-mcp/backend/postgres_store.py) | 사용자별 초안·기록·저장 확인과 루틴 상태를 PostgreSQL에 저장한다. 발급자와 사용자 식별자로 owner를 일관되게 계산한다. |
| [`scripts/import_drive.py`](../workout-mcp/scripts/import_drive.py) | 레거시 Drive 엑셀 기록을 승인된 계정으로 이관하는 별도 운영 도구다. |

두 인증 채널은 동일한 운동 서비스와 owner 경계를 사용한다. 기록 저장은 초안 → 미리보기 → 확인이며, 루틴 변경은 별도의 버전과 제안 토큰을 사용한다. 합성 미리보기와 격리 SQL 테스트를 운영 연결과 구분한다. [Workout 상세 구조와 테스트](../workout-mcp/README.md)

## Flutter와 합성 개발 서버

Flutter 앱은 루트의 lib 및 각 네이티브 디렉터리에 있다. [개발 서버](../dev/server.py)는 합성 사용자와 전용 소켓 저장소를 공통 서비스에 주입한다. 배포 진입점은 dev 패키지를 불러오지 않는다. [플랫폼별 API 및 시퀀스](tasks/workout-consolidation.md)
