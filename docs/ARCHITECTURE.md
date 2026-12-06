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

## 공통 계산·추천과 클라이언트 책임

| 현재 경로 | 책임 |
|---|---|
| [Flutter Repository](../lib/core/workout_repository.dart)와 lib/features/ | 화면 상태, 개발 API 요청, 서버 결과 표시 및 사용자 확인 |
| [dev/server.py](../dev/server.py) · [dev/store.py](../dev/store.py) | 로컬 합성 어댑터, 일회용 소켓 DB, 합성 actor. 운영과 별개 조립 |
| [neon_service.py](../workout-mcp/backend/neon_service.py) · [progress.py](../workout-mcp/backend/progress.py) | 공통 운동 목표·이력·점진적 과부하·저장/루틴 검증 |
| [routine_review_analysis.py](../workout-mcp/backend/routine_review_analysis.py) · [routine_review_service.py](../workout-mcp/backend/routine_review_service.py) | Python/LangGraph 여섯 축 분석, 근거와 후보 생성, 선택·미리보기 및 기존 승인 연결 |
| [routine_review_synthesis.py](../workout-mcp/backend/routine_review_synthesis.py) | 이름이 정해진 합성 사례에서만 LangChain/Gemma 후보 선택·강조 축 평가. 개인 점검 HTTP 경로는 이 모듈을 사용하지 않음 |
| [AI-04 추천](../workout-mcp/backend/routine_review_ai04.py) · [합성 개발 서버](../dev/ai04_review.py) | 등록된 합성 사례의 여섯 축·목표·문헌을 입력으로 새 추천을 생성한다. 검증된 변경을 기존 분석 ID·선택 미리보기·승인에 연결한다. 모의 UI와 별도 승인 실측의 전송 경계를 분리한다. |

도메인 로직을 플랫폼별로 복제하지 않는다. 실제 모델 호출은 기본 개인 점검과 구분하며, 실제 운영/Preview 전환과 출시·모바일 인증은 별도 승인한다. 기능의 단계·평가 기준은 [작업 명세](tasks/workout-routine-review.md)와 [BACKLOG](../BACKLOG.md)를 따른다.
