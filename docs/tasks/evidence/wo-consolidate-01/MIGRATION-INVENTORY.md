# WO-CONSOLIDATE-01 이전 대장 · 일괄 통합 범위

S는 [my_skills @ e234ddce](https://github.com/hos0ek71/my_skills/tree/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9), M은 [hos0ek71-workout-mobile @ 5bbc99f1](https://github.com/hos0ek71/hos0ek71-workout-mobile/tree/5bbc99f15dbf9e942d856201d38fa2f0c85367da)다. 양쪽 기준 변경은 0건이다. 표의 목적지는 **향후 M의 경로**이며 G1에서는 파일 목록과 Git 추적 바이트만 조사했다. 각 검증 방법은 후속 실행 조건이다. 이 대장의 TC 번호는 [G1 설계 사례](design/design-cases.json)를 뜻한다. [현재 실행 명세](../../workout-consolidation.md)와 [필수 관문 대응표](acceptance.json)가 일괄 통합의 검증 기준이다. B~F는 대장의 기술적 영향 범위, G/H는 별도 승인할 미래 작업을 뜻한다.

## Python, 웹 및 테스트 대조

S의 workout-mcp 전체를 M의 python/workout 동일 상대경로와 비교했다. 뒤의 해시표는 Git 파일의 실제 내용에 SHA-256을 적용한 결과다. backend/*.py 28개 중 동일 12, 변경 8, S 단독 8. tests/*.py 24개 중 동일 8, 변경 1, S 단독 15. 기본 루틴 JSON은 동일, 의존성 입력과 잠금 파일 4개는 모두 다르다.

| 원본 경로 | 대상 경로 | 이전 방식 | 보존할 계약 | 영향 범위 | 검증 방법 |
|---|---|---|---|---|---|
| `S/workout-mcp/.gitignore` | `workout-mcp/.gitignore` | 이전 · S 단독 | 앱 조립·기본 루틴·배포/제외 목록·사용 설명 | 서버 배포 단위 | TC-3/4/17 상대경로·설정 대조 |
| `S/workout-mcp/.vercelignore` | `workout-mcp/.vercelignore` | 이전 · S 단독 | 앱 조립·기본 루틴·배포/제외 목록·사용 설명 | 서버 배포 단위 | TC-3/4/17 상대경로·설정 대조 |
| `S/workout-mcp/README.md` | `workout-mcp/README.md` | 이전 · S 단독 | 앱 조립·기본 루틴·배포/제외 목록·사용 설명 | 서버 배포 단위 | TC-3/4/17 상대경로·설정 대조 |
| `S/workout-mcp/app.py` | `workout-mcp/app.py` | 이전 · S 단독 | 앱 조립·기본 루틴·배포/제외 목록·사용 설명 | 서버 배포 단위 | TC-3/4/17 상대경로·설정 대조 |
| `S/workout-mcp/backend/__init__.py`<br>`M/python/workout/backend/__init__.py` | `workout-mcp/backend/__init__.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/agent_contract.py`<br>`M/python/workout/backend/agent_contract.py` | `workout-mcp/backend/agent_contract.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/agent_engine.py`<br>`M/python/workout/backend/agent_engine.py` | `workout-mcp/backend/agent_engine.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/agent_preview.py` | `workout-mcp/backend/agent_preview.py` | 이전 · S 단독 | 격리 Preview 구성·호스트 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/agent_provider.py`<br>`M/python/workout/backend/agent_provider.py` | `workout-mcp/backend/agent_provider.py` | 통합 · 차이 검토 | S의 CloudflareTransport/CloudflareProvider·모델 설정·엄격 JSON 복원. M은 오류·파싱만 포함. fixture는 dev에서 주입 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/agent_public.py`<br>`M/python/workout/backend/agent_public.py` | `workout-mcp/backend/agent_public.py` | 통합 · 차이 검토 | M의 enum 직접 import(agent_contract) 검토·보존. 공개 정본 이외 전송 차단과 S의 실제 공급자 경로 회귀 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/agent_routes.py`<br>`M/python/workout/backend/agent_routes.py` | `workout-mcp/backend/agent_routes.py` | 통합 · 차이 검토 | S의 인증·chat/confirm 처리·source별 승인 복원. M의 축약 JSON 판독·상태 매핑은 계약 대조 후 공용 사용 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/agent_tools.py`<br>`M/python/workout/backend/agent_tools.py` | `workout-mcp/backend/agent_tools.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/demo.py` | `workout-mcp/backend/demo.py` | 이전 · S 단독 | 합성 워크북 생성 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/entry.py` | `workout-mcp/backend/entry.py` | 이전 · S 단독 | 레거시 데모/Drive 진입 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/equipment.py`<br>`M/python/workout/backend/equipment.py` | `workout-mcp/backend/equipment.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/equipment_grouping.py`<br>`M/python/workout/backend/equipment_grouping.py` | `workout-mcp/backend/equipment_grouping.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/mcp_server.py` | `workout-mcp/backend/mcp_server.py` | 이전 · S 단독 | FastMCP 도구·위젯 URI·메타데이터 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/neon_service.py`<br>`M/python/workout/backend/neon_service.py` | `workout-mcp/backend/neon_service.py` | 통합 · 차이 검토 | 두 버전의 draft_store 생성자 차이 조정. store를 명시적으로 주입하고 S의 hosted/레거시 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/oauth.py` | `workout-mcp/backend/oauth.py` | 이전 · S 단독 | OAuth issuer·resource·scope 분리 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/postgres_store.py`<br>`M/python/workout/backend/postgres_store.py` | `workout-mcp/backend/postgres_store.py` | 통합 · 차이 검토 | S의 SQL·잠금·owner 유지. M의 connect() 전용 DSN/표식/PG* 검증은 dev 전용 연결 팩토리로 이전 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/preview.py` | `workout-mcp/backend/preview.py` | 이전 · S 단독 | 127.0.0.1 레거시 데모 웹 서버, Drive 모드 차단 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/progress.py`<br>`M/python/workout/backend/progress.py` | `workout-mcp/backend/progress.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/routine_review_analysis.py`<br>`M/python/workout/backend/routine_review_analysis.py` | `workout-mcp/backend/routine_review_analysis.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/routine_review_metrics.py`<br>`M/python/workout/backend/routine_review_metrics.py` | `workout-mcp/backend/routine_review_metrics.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/routine_review_routes.py`<br>`M/python/workout/backend/routine_review_routes.py` | `workout-mcp/backend/routine_review_routes.py` | 통합 · 차이 검토 | M의 요청 DTO를 유지하고 S의 인증·기한·503·실제 라우트 재사용. dev 앱은 별도 조립 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/routine_review_service.py`<br>`M/python/workout/backend/routine_review_service.py` | `workout-mcp/backend/routine_review_service.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/routine_review_store.py`<br>`M/python/workout/backend/routine_review_store.py` | `workout-mcp/backend/routine_review_store.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/routine_review_synthesis.py` | `workout-mcp/backend/routine_review_synthesis.py` | 이전 · S 단독 | 합성 전용 LangChain·Gemma 경로 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/routines.py`<br>`M/python/workout/backend/routines.py` | `workout-mcp/backend/routines.py` | 통합 · 동일 사본 | S 도메인 함수 및 현재 호출자 보존 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/service.py`<br>`M/python/workout/backend/service.py` | `workout-mcp/backend/service.py` | 통합 · 차이 검토 | S의 SQLite/Drive/LocalRepo, draft 및 저장 계약 보존. M에서 경량화한 공통 정규화·오늘 목표는 같은 소스 한 곳을 호출 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/web.py` | `workout-mcp/backend/web.py` | 이전 · S 단독 | Clerk 브라우저 세션·/app와 /api/tool 허용 목록 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/backend/workbook.py`<br>`M/python/workout/backend/workbook.py` | `workout-mcp/backend/workbook.py` | 통합 · 차이 검토 | S의 Workbook XML 읽기·쓰기와 매크로 보존 회귀. M은 Blocked/num만 남긴 축약본 | 공통 서비스 및 플랫폼 어댑터 | TC-3~14 해당 계약과 해당 모듈 기존 회귀 |
| `S/workout-mcp/config/routines.json`<br>`M/python/workout/config/routines.json` | `workout-mcp/config/routines.json` | 통합 · 동일 사본 | 앱 조립·기본 루틴·배포/제외 목록·사용 설명 | 서버 배포 단위 | TC-3/4/17 상대경로·설정 대조 |
| `S/workout-mcp/docs/legacy-drive.md` | `workout-mcp/docs/legacy-drive.md` | 이전 · S 단독 | 레거시 소스와 dry-run/격리 이관 | 보존용 도구 | TC-13 합성 사본으로 회귀 |
| `S/workout-mcp/frontend/agent-chat.css` | `workout-mcp/frontend/agent-chat.css` | 이전 · S 단독 | PWA/위젯 정적 경로·Clerk·선택 승인 | 웹·MCP | TC-7/10/13 브라우저·MCP |
| `S/workout-mcp/frontend/agent-chat.js` | `workout-mcp/frontend/agent-chat.js` | 이전 · S 단독 | PWA/위젯 정적 경로·Clerk·선택 승인 | 웹·MCP | TC-7/10/13 브라우저·MCP |
| `S/workout-mcp/frontend/apple-touch-icon.png` | `workout-mcp/frontend/apple-touch-icon.png` | 이전 · S 단독 | PWA/위젯 정적 경로·Clerk·선택 승인 | 웹·MCP | TC-7/10/13 브라우저·MCP |
| `S/workout-mcp/frontend/icon-512.png` | `workout-mcp/frontend/icon-512.png` | 이전 · S 단독 | PWA/위젯 정적 경로·Clerk·선택 승인 | 웹·MCP | TC-7/10/13 브라우저·MCP |
| `S/workout-mcp/frontend/routine-review.css` | `workout-mcp/frontend/routine-review.css` | 이전 · S 단독 | PWA/위젯 정적 경로·Clerk·선택 승인 | 웹·MCP | TC-7/10/13 브라우저·MCP |
| `S/workout-mcp/frontend/routine-review.js` | `workout-mcp/frontend/routine-review.js` | 이전 · S 단독 | PWA/위젯 정적 경로·Clerk·선택 승인 | 웹·MCP | TC-7/10/13 브라우저·MCP |
| `S/workout-mcp/frontend/web-auth.js` | `workout-mcp/frontend/web-auth.js` | 이전 · S 단독 | PWA/위젯 정적 경로·Clerk·선택 승인 | 웹·MCP | TC-7/10/13 브라우저·MCP |
| `S/workout-mcp/frontend/widget.html` | `workout-mcp/frontend/widget.html` | 이전 · S 단독 | PWA/위젯 정적 경로·Clerk·선택 승인 | 웹·MCP | TC-7/10/13 브라우저·MCP |
| `S/workout-mcp/requirements-test.in`<br>`M/python/workout/requirements-test.in` | `workout-mcp/requirements-test.in` | 통합 · 차이 검토 | 환경별 직접/전이 의존성·해시 | 설치·빌드·배포 | TC-4/16 고정 해시 설치·감사 |
| `S/workout-mcp/requirements-test.txt`<br>`M/python/workout/requirements-test.txt` | `workout-mcp/requirements-test.txt` | 통합 · 차이 검토 | 환경별 직접/전이 의존성·해시 | 설치·빌드·배포 | TC-4/16 고정 해시 설치·감사 |
| `S/workout-mcp/requirements.in`<br>`M/python/workout/requirements.in` | `workout-mcp/requirements.in` | 통합 · 차이 검토 | 환경별 직접/전이 의존성·해시 | 설치·빌드·배포 | TC-4/16 고정 해시 설치·감사 |
| `S/workout-mcp/requirements.txt`<br>`M/python/workout/requirements.txt` | `workout-mcp/requirements.txt` | 통합 · 차이 검토 | 환경별 직접/전이 의존성·해시 | 설치·빌드·배포 | TC-4/16 고정 해시 설치·감사 |
| `S/workout-mcp/scripts/import_drive.py` | `workout-mcp/scripts/import_drive.py` | 이전 · S 단독 | 레거시 소스와 dry-run/격리 이관 | 보존용 도구 | TC-13 합성 사본으로 회귀 |
| `S/workout-mcp/tests/test_agent.py` | `workout-mcp/tests/test_agent.py` | 이전 · S 단독 | 공개 입력·도구·승인 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_agent_preview.py` | `workout-mcp/tests/test_agent_preview.py` | 이전 · S 단독 | Preview 환경 격리 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_agent_tool_structure.py` | `workout-mcp/tests/test_agent_tool_structure.py` | 이전 · S 단독 | 프로필 A·공통 검증 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_agent_web.py` | `workout-mcp/tests/test_agent_web.py` | 이전 · S 단독 | 채팅 UI·브라우저 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_drive_import.py` | `workout-mcp/tests/test_drive_import.py` | 이전 · S 단독 | 격리 이관 계획 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_equipment.py`<br>`M/python/workout/tests/test_equipment.py` | `workout-mcp/tests/test_equipment.py` | 통합 · 동일 사본 | 기구별 기록·토큰 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_equipment_grouping.py`<br>`M/python/workout/tests/test_equipment_grouping.py` | `workout-mcp/tests/test_equipment_grouping.py` | 통합 · 동일 사본 | 별칭·그룹 복원 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_hosted_demo.py` | `workout-mcp/tests/test_hosted_demo.py` | 이전 · S 단독 | 인증·인스턴스 간 보존 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_joined_equipment_dates.py`<br>`M/python/workout/tests/test_joined_equipment_dates.py` | `workout-mcp/tests/test_joined_equipment_dates.py` | 통합 · 동일 사본 | 일반/기구 이력 날짜 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_mcp.py` | `workout-mcp/tests/test_mcp.py` | 이전 · S 단독 | MCP UI·초안 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_neon_rules.py` | `workout-mcp/tests/test_neon_rules.py` | 이전 · S 단독 | 정규화·버전 경합 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_oauth.py` | `workout-mcp/tests/test_oauth.py` | 이전 · S 단독 | OAuth 발급자·대상 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_progress.py`<br>`M/python/workout/tests/test_progress.py` | `workout-mcp/tests/test_progress.py` | 통합 · 동일 사본 | 동일 조건 수행 추세 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_routine_review_analysis.py`<br>`M/python/workout/tests/test_routine_review_analysis.py` | `workout-mcp/tests/test_routine_review_analysis.py` | 통합 · 동일 사본 | 여섯 축·표본 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_routine_review_holdout.py`<br>`M/python/workout/tests/test_routine_review_holdout.py` | `workout-mcp/tests/test_routine_review_holdout.py` | 통합 · 동일 사본 | 독립 합성 사례 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_routine_review_http.py` | `workout-mcp/tests/test_routine_review_http.py` | 이전 · S 단독 | 점검 API·기능별 토큰 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_routine_review_model.py` | `workout-mcp/tests/test_routine_review_model.py` | 이전 · S 단독 | 합성 전송·실패 복구 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_routine_review_regressions.py`<br>`M/python/workout/tests/test_routine_review_regressions.py` | `workout-mcp/tests/test_routine_review_regressions.py` | 통합 · 동일 사본 | PR22 누적 재현 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_routine_review_selection.py`<br>`M/python/workout/tests/test_routine_review_selection.py` | `workout-mcp/tests/test_routine_review_selection.py` | 통합 · 동일 사본 | 선택·재시도·취소 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_routine_review_web.py` | `workout-mcp/tests/test_routine_review_web.py` | 이전 · S 단독 | 393px·선택 적용 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_routines.py`<br>`M/python/workout/tests/test_routines.py` | `workout-mcp/tests/test_routines.py` | 통합 · 차이 검토 | 루틴 버전·MCP 공개 범위 · S의 RoutineToolsTest.test_routine_tools_are_visible_to_the_model 포함. M에서 빠진 MCP 도구 메타데이터 assertion 복원 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_service.py` | `workout-mcp/tests/test_service.py` | 이전 · S 단독 | 저장·초안·레거시 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_ui.py` | `workout-mcp/tests/test_ui.py` | 이전 · S 단독 | 운동 입력 위젯 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/tests/test_web.py` | `workout-mcp/tests/test_web.py` | 이전 · S 단독 | 세션·PWA·도구 응답 | 누적 회귀 | TC-13 전체 nodeid·파라미터·assertion 대조 |
| `S/workout-mcp/vercel.json` | `workout-mcp/vercel.json` | 이전 · S 단독 | 앱 조립·기본 루틴·배포/제외 목록·사용 설명 | 서버 배포 단위 | TC-3/4/17 상대경로·설정 대조 |

### 원본 바이트 대조표

| 비교 경로 | S SHA-256 | M SHA-256 | 판정 |
|---|---|---|---|
| `.gitignore` | `c24c0356a78ddfc925ef3eab554625d769e26f02aced3e4be8b389f93a5178ab` | — | M에 없음 |
| `.vercelignore` | `ccc0119b2b14c5945cbe3d6c60bf6a4b6c558b8e949547df4e4a8af28ffc3389` | — | M에 없음 |
| `README.md` | `6f9d36575835fd075dc0b8b85b9fafa3dedf751996c69012438c7c152fde9b7a` | — | M에 없음 |
| `app.py` | `9c82f027319087fe50b32b542acfae1c9b941d9ebb23e10455516e2a3387b2d8` | — | M에 없음 |
| `backend/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 동일 |
| `backend/agent_contract.py` | `73b64582e286a0149a484d73d73e19bcdf6f6f040d6fe789650591607ec9e7b7` | `73b64582e286a0149a484d73d73e19bcdf6f6f040d6fe789650591607ec9e7b7` | 동일 |
| `backend/agent_engine.py` | `6217d032f0ee86c3e3e3e1002220bbdbf35f3612ad8ad7d6deb96df14359df98` | `6217d032f0ee86c3e3e3e1002220bbdbf35f3612ad8ad7d6deb96df14359df98` | 동일 |
| `backend/agent_preview.py` | `705a5dc4cec31a9e1fe75e9666695b4328ca4f6ce7cc27dfca24adc0ee5e1402` | — | M에 없음 |
| `backend/agent_provider.py` | `16ecb24e3452d8d9208b67b1f6616fabb6c1cb767cc1d00c0f14917fb2c95201` | `de639ac16b95dd868014b2a4d703b723cba88338ad02d34e21026d23ab4c01d6` | 수정 |
| `backend/agent_public.py` | `2fe3d70a4f31e6351da0885a0f4daa59ad92bfdc6b82ac4a2828dc82ecc8daf2` | `2cffab913989af6eb45321a9d55528d69ff171c2ee1d116a1c20926c9e806f12` | 수정 |
| `backend/agent_routes.py` | `a9705aed7fb355d7f63ae79216acfdef1db2433b454910fbe4058c731d543bc3` | `e2f4eeb9d948152d3b0601071f1a55ff2d7d7dd4864c4a58ea7a6d277f43c640` | 수정 |
| `backend/agent_tools.py` | `5077b19d10cc39ac4a90876617f7db5cc38fa1a83e0cb220a00e354544683032` | `5077b19d10cc39ac4a90876617f7db5cc38fa1a83e0cb220a00e354544683032` | 동일 |
| `backend/demo.py` | `fe9e5540c4f29fa945a05e9e76c3a263a3f156966ff0413b6b5eec054d2ac1f0` | — | M에 없음 |
| `backend/entry.py` | `9299441293060e38da40cfdbabfa16b3e51b3fd5ef6fc0fe607fe776e4a767cc` | — | M에 없음 |
| `backend/equipment.py` | `39eedd73a9465344b1abc099b3463bd28cb2c58456cf01311e36132c1d12865d` | `39eedd73a9465344b1abc099b3463bd28cb2c58456cf01311e36132c1d12865d` | 동일 |
| `backend/equipment_grouping.py` | `8c38b3bf4257d5511b6feca3eadd50412a2969187b2e115b988756e1722da04b` | `8c38b3bf4257d5511b6feca3eadd50412a2969187b2e115b988756e1722da04b` | 동일 |
| `backend/mcp_server.py` | `840860d637016f0dbbf60fa3ab8ae68c25437d14ee6a4ca4ea1e82667ea71ec3` | — | M에 없음 |
| `backend/neon_service.py` | `b536a0891d54cff5385c0bd4d0bcae6bdb1570c6a925fa55ccbf857df5a2bd3a` | `5a9d8e130ab751ff42733d91dba80a19e16e4cb8c422be0323039b98bbb59d6a` | 수정 |
| `backend/oauth.py` | `8343b78b7af989540ff9e61b0c2761bf47b2385f9fe55b07065eb04f4ec02096` | — | M에 없음 |
| `backend/postgres_store.py` | `cbdda0bd7ac8058d476a13c582c320b8c4d18fc81198afa62daa66388623919f` | `0e4020ff01ef586435a067d34658a5da0ad7cdbf9bdef56db0d50e625c60ed44` | 수정 |
| `backend/preview.py` | `fdbf53647fba823ff7a1cccafeb17b52b019ac350afb10cc540e5eaafab92d90` | — | M에 없음 |
| `backend/progress.py` | `9e4e8e5bd72efa5c16feed9de5681c58eebc3a301c282b04ba85a7900aed93e2` | `9e4e8e5bd72efa5c16feed9de5681c58eebc3a301c282b04ba85a7900aed93e2` | 동일 |
| `backend/routine_review_analysis.py` | `3f9ebfcfb7abe2c67fc05aec6a9afb337d2148326aad48ed2bb49dcd83bb2d6a` | `3f9ebfcfb7abe2c67fc05aec6a9afb337d2148326aad48ed2bb49dcd83bb2d6a` | 동일 |
| `backend/routine_review_metrics.py` | `51c9574d1e9bf832ab7364207d02f91e28b2d15bc243bba8fe13c00787c3bbb6` | `51c9574d1e9bf832ab7364207d02f91e28b2d15bc243bba8fe13c00787c3bbb6` | 동일 |
| `backend/routine_review_routes.py` | `f12c91de7ac6c4afbcc52d40cf3b8416401753be3682e0c1b2d610732e861dd2` | `2af043d5738344a701cb67552913d7313aaf76ce4bf6fdcdbcb406e38fd7265e` | 수정 |
| `backend/routine_review_service.py` | `4ea4182162561b8ecbe65d629bf9f6bc00b194918035725811013cc65c0a4d86` | `4ea4182162561b8ecbe65d629bf9f6bc00b194918035725811013cc65c0a4d86` | 동일 |
| `backend/routine_review_store.py` | `2a636ac284456bb1b115f74b876d3007ad384d85c450c05656424e8639ed40de` | `2a636ac284456bb1b115f74b876d3007ad384d85c450c05656424e8639ed40de` | 동일 |
| `backend/routine_review_synthesis.py` | `9cac2916fd4938012668489c17cf5fd4a7ed790504880dd8f998d64869ff2702` | — | M에 없음 |
| `backend/routines.py` | `915f21fcdce6a9ba99ff69995c7516b67b977a195adcb66b9eb7f6c9d18616d4` | `915f21fcdce6a9ba99ff69995c7516b67b977a195adcb66b9eb7f6c9d18616d4` | 동일 |
| `backend/service.py` | `aae1f9a7b68066b87276625e6ce510d62b3db46808f0341621cd23b45fc980bd` | `d7df6f4eecf97d145537c3abee449cfe57a56a23c0b5c0d1e8d133ec994816f9` | 수정 |
| `backend/web.py` | `e58a94f6341a01279af97cd8b4480d7cb88d463c4f8074797e1a2b1c0465d539` | — | M에 없음 |
| `backend/workbook.py` | `7b5651a12ce6a37c35c4e26d84a291015e0d0bd5a50b22ee37a2301444a3e069` | `29c71f096bf90e6c97a05bafac6c64b9c09b9a6e555ad5366555b35e198608e6` | 수정 |
| `config/routines.json` | `0dccd02cda959d98902205030da89732a1578c0ffb9134c988e937bed66ec5f1` | `0dccd02cda959d98902205030da89732a1578c0ffb9134c988e937bed66ec5f1` | 동일 |
| `docs/legacy-drive.md` | `e66cf0c9f6a36f7b9a868221de7c1d610ef57c8dbf96defe7d0ac4d724903d47` | — | M에 없음 |
| `frontend/agent-chat.css` | `4b9c59d5fea99692fe198455925846519433e8205bb9f85b46c86d832e84a8ec` | — | M에 없음 |
| `frontend/agent-chat.js` | `8c6f3f9b94aae4fb2dfd4636f04c04ef3ec4c03d6c38915eb7c82a3b1dbe520f` | — | M에 없음 |
| `frontend/apple-touch-icon.png` | `bdba299530f900662214371c1c65a8f5e3a878952b3905fedc73fc7bef2047cc` | — | M에 없음 |
| `frontend/icon-512.png` | `937073a891ae3a973e31188c6a5950f122bb8bb52713084ba522a81c5f656918` | — | M에 없음 |
| `frontend/routine-review.css` | `9ea8f488408f7c96e7f06a2ee27678854410123048ef9a20697d448655ea91b6` | — | M에 없음 |
| `frontend/routine-review.js` | `5c7fb5873d62473f8e6a50ff492eacc39ad522cb61d958975f2251bcdaa0c91e` | — | M에 없음 |
| `frontend/web-auth.js` | `95544f25e5547e86313c0c77bbe648611a503b28db769799e8f8e28d8a187f2b` | — | M에 없음 |
| `frontend/widget.html` | `ec0e123724bab156043ed8a2e61eedd305200f04d757876660fae42f2f3d2175` | — | M에 없음 |
| `requirements-test.in` | `b3a5763e08a76816612abbd8654d3ffd46356e3b9068159ed0a6c179f848b8d8` | `543a97dbbb696f6cc90304e2b2a3140e70ec7bb2b9545949c612578e789e0b39` | 수정 |
| `requirements-test.txt` | `06ff5cd953fae5dc50c603c6c3ac58a4be8240228b1e66c0033e7d35ee0acaf8` | `e28aaa2adb921553b44a0286cce6ac668c6090f071bdf153ca7ed9f6c354c481` | 수정 |
| `requirements.in` | `5e0230685097358cb1814b34dbc926f66c403db121fdf9b3b744a92702484ff2` | `5cb3771cf7826fe1d3b193c52e4d9480bab6b14b0eb9e0637816e6c95a8f17b1` | 수정 |
| `requirements.txt` | `fb7513b21f4d7e98cd51f77d49ed7176fa39f300c75418a51397c95f018dcbd6` | `aba667d8da5c7c8f8be2f0be11a568e4ea360cc660c9cf2437e2500ce8f9439d` | 수정 |
| `scripts/import_drive.py` | `083821300c8b776c13e4d7c37c383fb9488ef635edb3b71184e02945c435d8cb` | — | M에 없음 |
| `tests/test_agent.py` | `c93be2e0155c5e8de7af023b998e6416883b45c5341fa989fb9300b53b63aa8c` | — | M에 없음 |
| `tests/test_agent_preview.py` | `1e036028f7f158dc564f4cb05bdef114ebeb0e0a6bde7fecf04bfdd869d1e3dd` | — | M에 없음 |
| `tests/test_agent_tool_structure.py` | `b90b53d6be08041430b52c2e6f4f6cdd3fc3a8463a77eaa6cc7330a0370dcbb7` | — | M에 없음 |
| `tests/test_agent_web.py` | `231494df026f2abd64e0e152a68a75828ddfb4fdd505a879db9a457a32e85ef7` | — | M에 없음 |
| `tests/test_drive_import.py` | `ca7316f9aa1624a84e809210d543aa80bf2d6f43445b4d003f0c10dfca4737dd` | — | M에 없음 |
| `tests/test_equipment.py` | `5d0abeb3f64cebd212dac1ee1117522ba811b5d5403ea511d83f6170ecbd47e6` | `5d0abeb3f64cebd212dac1ee1117522ba811b5d5403ea511d83f6170ecbd47e6` | 동일 |
| `tests/test_equipment_grouping.py` | `f824b8200b5b1cf99409d90b46a0eb56dd6344b6b5336bc9071a3d869a3f40d6` | `f824b8200b5b1cf99409d90b46a0eb56dd6344b6b5336bc9071a3d869a3f40d6` | 동일 |
| `tests/test_hosted_demo.py` | `49b141c69edf54d29c367d03e1166cb85e056aba5b1528aa296063482c540a99` | — | M에 없음 |
| `tests/test_joined_equipment_dates.py` | `db38ee788c265c9a3b961e661214e1cf3bfe802bda87729ce3bd32b1b81632e0` | `db38ee788c265c9a3b961e661214e1cf3bfe802bda87729ce3bd32b1b81632e0` | 동일 |
| `tests/test_mcp.py` | `4fb32dfbb12546f722e7d58a8c3c39c9e1cf4f4179fac00617875e7e7637877e` | — | M에 없음 |
| `tests/test_neon_rules.py` | `cd4aa1c223ff1bdc8a067605184a9d29d9d0eceae2d7f30a9e5fe6c0e9a67020` | — | M에 없음 |
| `tests/test_oauth.py` | `83857f9de686656b65685376be46a35d0ed1827542891ed62c39cd2d18230b5f` | — | M에 없음 |
| `tests/test_progress.py` | `18b72c2934f7b537d4a619091443cd29b3977fcbc4f8a91f7412ff5b27107753` | `18b72c2934f7b537d4a619091443cd29b3977fcbc4f8a91f7412ff5b27107753` | 동일 |
| `tests/test_routine_review_analysis.py` | `f01477305647dc1f7ceebb6b41f764f6815fdc6a2dfdca83c7b58a03b18963cb` | `f01477305647dc1f7ceebb6b41f764f6815fdc6a2dfdca83c7b58a03b18963cb` | 동일 |
| `tests/test_routine_review_holdout.py` | `83126bbdc8b46d4f244927e352f57f44094453026eadf4f23a972a826d2406b5` | `83126bbdc8b46d4f244927e352f57f44094453026eadf4f23a972a826d2406b5` | 동일 |
| `tests/test_routine_review_http.py` | `63873c5d67ce7b08a2abd95afa91fe3468ca6367384881b0c55ddcd1a8727823` | — | M에 없음 |
| `tests/test_routine_review_model.py` | `71561f834d085746cb6bb519846101e1ed553eca58bb24a0e9fad4af4c29c702` | — | M에 없음 |
| `tests/test_routine_review_regressions.py` | `947d2f7c8a3740e183cd0512900397183e9522679575602617c5538208eb2ad7` | `947d2f7c8a3740e183cd0512900397183e9522679575602617c5538208eb2ad7` | 동일 |
| `tests/test_routine_review_selection.py` | `cbfe1e1a4296f4461ba850f706736443760df83c69c1592cef9c94a41dc728a7` | `cbfe1e1a4296f4461ba850f706736443760df83c69c1592cef9c94a41dc728a7` | 동일 |
| `tests/test_routine_review_web.py` | `4249657b83b635f82a90a882e17b5339af67a45c48c03885cfeb8cc8403d7003` | — | M에 없음 |
| `tests/test_routines.py` | `0b4879b8a06b871191c5952a49e854b1772029afd655041bb97599d60d2058a6` | `038a9f3bf6c1598c733458618bba64dea41d7483ce75ef75a4d0cc6757529a65` | 수정 |
| `tests/test_service.py` | `3acf441944cfc469d4c52024eff7a50d5f7f1aeac022e5fc01df15d56b52a0af` | — | M에 없음 |
| `tests/test_ui.py` | `96bf87aa619fa3bf11444ca4c5791634b96efd05b208d8d1d509a689ff3344e3` | — | M에 없음 |
| `tests/test_web.py` | `a93d24e0d5dfe0f90479883d0d709af7d6be035156a295e02cf5ffe07b08e285` | — | M에 없음 |
| `vercel.json` | `20cd8b1642efff94c866c7fddefd9ec74f486931da92906c8eb0c177db0a0f18` | — | M에 없음 |
| `docs/tasks/evidence/wo-agent-01/cases.json` ↔ `fixtures/cases.json` | `ceb1b746612b0a749bbdefd7238c92ca91737299e2e44bfbcdf7bf553981c914` | `ceb1b746612b0a749bbdefd7238c92ca91737299e2e44bfbcdf7bf553981c914` | 동일 |
| `docs/tasks/evidence/wo-agent-01/holdout.json` ↔ `fixtures/holdout.json` | `9ae5968398ba1595f07359f5f12792e7e9e4118639632472ce2a713009b3bfff` | `9ae5968398ba1595f07359f5f12792e7e9e4118639632472ce2a713009b3bfff` | 동일 |

### 의존성 기준

운영 입력은 lxml, google-auth[requests], mcp, fastapi, psycopg[binary], PyJWT[crypto], starlette, langgraph, langchain-core를 선언한다. 운영 테스트에는 pytest와 Playwright가 있다. 모바일 Python 입력은 fastapi·langgraph·langsmith·mcp·psycopg[binary]·uvicorn 버전을 직접 고정하고 테스트 입력은 pytest다. 잠금 파일의 플랫폼/Python 마커와 extras까지 보존해 비교한다. uvicorn과 fixture 실행 의존성이 전이 설치에 우연히 의존하지 않도록 dev 입력으로 명시한다. C에서 호환되는 하나의 공통 버전 집합과 모드별 잠금을 생성하고 Python 3.10/3.12 설치, 격리 import·감사·Chromium을 확인한다. Flutter pubspec.lock은 독립 유지한다.

## 대상 저장소의 Flutter와 개발 전용 파일

아래 표는 대상 저장소에서 위 비교에 들지 않은 추적 파일까지 포함한다. 플랫폼 생성 파일도 원래 경로와 빌드 시스템을 유지한다. fixtures 두 파일의 실제 해시는 위에 있다.

| 원본 경로 | 대상 경로 | 이전 방식 | 보존할 계약 | 영향 범위 | 검증 방법 |
|---|---|---|---|---|---|
| `M/.github/workflows/workout-mobile.yml` | `.github/workflows/workout-mobile.yml` | 통합 · 자동 PR 검증 추가 | 기기별 manual job, SDK·러너 고정 | 모바일 및 개발 | TC-2/14~16 |
| `M/.gitignore` | `.gitignore` | 참조 유지 | Flutter 루트 설치·기술 기록·잠금·빌드 경로 | 모바일 및 개발 | TC-1/14/18 문서·경로 대조 |
| `M/.metadata` | `.metadata` | 참조 유지 | Flutter 루트 설치·기술 기록·잠금·빌드 경로 | 모바일 및 개발 | TC-1/14/18 문서·경로 대조 |
| `M/README.md` | `README.md` | 참조 유지 | Flutter 루트 설치·기술 기록·잠금·빌드 경로 | 모바일 및 개발 | TC-1/14/18 문서·경로 대조 |
| `M/android/.gitignore` | `android/.gitignore` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/build.gradle.kts` | `android/app/build.gradle.kts` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/debug/AndroidManifest.xml` | `android/app/src/debug/AndroidManifest.xml` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/debug/res/xml/workout_debug_network.xml` | `android/app/src/debug/res/xml/workout_debug_network.xml` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/AndroidManifest.xml` | `android/app/src/main/AndroidManifest.xml` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/kotlin/dev/workout/mobile/MainActivity.kt` | `android/app/src/main/kotlin/dev/workout/mobile/MainActivity.kt` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/drawable-v21/launch_background.xml` | `android/app/src/main/res/drawable-v21/launch_background.xml` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/drawable/launch_background.xml` | `android/app/src/main/res/drawable/launch_background.xml` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/mipmap-hdpi/ic_launcher.png` | `android/app/src/main/res/mipmap-hdpi/ic_launcher.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/mipmap-mdpi/ic_launcher.png` | `android/app/src/main/res/mipmap-mdpi/ic_launcher.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/mipmap-xhdpi/ic_launcher.png` | `android/app/src/main/res/mipmap-xhdpi/ic_launcher.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png` | `android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png` | `android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/values-night/styles.xml` | `android/app/src/main/res/values-night/styles.xml` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/main/res/values/styles.xml` | `android/app/src/main/res/values/styles.xml` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/app/src/profile/AndroidManifest.xml` | `android/app/src/profile/AndroidManifest.xml` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/build.gradle.kts` | `android/build.gradle.kts` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/gradle.properties` | `android/gradle.properties` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/gradle/wrapper/gradle-wrapper.properties` | `android/gradle/wrapper/gradle-wrapper.properties` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/android/settings.gradle.kts` | `android/settings.gradle.kts` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/dev/__init__.py` | `dev/__init__.py` | 통합 · 업무 코드 import/fixture 경로만 교체 | 개발 모듈·합성 동작 회귀 | 모바일 및 개발 | TC-5/6/8/9/14/15 |
| `M/dev/cluster.py` | `dev/cluster.py` | 통합 · 업무 코드 import/fixture 경로만 교체 | private Unix socket·일회용 DB·정리 | 모바일 및 개발 | TC-5/6/8/9/14/15 |
| `M/dev/fixtures.py` | `dev/fixtures.py` | 통합 · 업무 코드 import/fixture 경로만 교체 | 합성 사용자/고정 채팅 계획·테스트 자료 | 모바일 및 개발 | TC-5/6/8/9/14/15 |
| `M/dev/server.py` | `dev/server.py` | 통합 · 업무 코드 import/fixture 경로만 교체 | 로컬 전용 FastAPI·서버소유 기능 플래그·추가 버전 선행조건 | 모바일 및 개발 | TC-5/6/8/9/14/15 |
| `M/dev/test_suite.py` | `dev/test_suite.py` | 통합 · 업무 코드 import/fixture 경로만 교체 | 일회용 DB 기동·테스트 roots | 모바일 및 개발 | TC-5/6/8/9/14/15 |
| `M/dev/tests/test_adapter.py` | `dev/tests/test_adapter.py` | 통합 · 업무 코드 import/fixture 경로만 교체 | 개발 모듈·합성 동작 회귀 | 모바일 및 개발 | TC-5/6/8/9/14/15 |
| `M/dev/tests/test_wire_contract.py` | `dev/tests/test_wire_contract.py` | 통합 · 업무 코드 import/fixture 경로만 교체 | 초안 문자열·확정 이력·목표 wire 타입 | 모바일 및 개발 | TC-5/6/8/9/14/15 |
| `M/docs/PORTING.md` | `docs/PORTING.md` | 참조 유지 | Flutter 루트 설치·기술 기록·잠금·빌드 경로 | 모바일 및 개발 | TC-1/14/18 문서·경로 대조 |
| `M/docs/PROGRESS.md` | `docs/PROGRESS.md` | 참조 유지 | Flutter 루트 설치·기술 기록·잠금·빌드 경로 | 모바일 및 개발 | TC-1/14/18 문서·경로 대조 |
| `M/integration_test/workout_flow_test.dart` | `integration_test/workout_flow_test.dart` | 참조 유지 | Dart test 이름·assertion·기기별 실행 보존 | 모바일 및 개발 | TC-14/15 실제 Flutter runner |
| `M/ios/.gitignore` | `ios/.gitignore` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Flutter/AppFrameworkInfo.plist` | `ios/Flutter/AppFrameworkInfo.plist` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Flutter/Debug.xcconfig` | `ios/Flutter/Debug.xcconfig` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Flutter/Release.xcconfig` | `ios/Flutter/Release.xcconfig` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner.xcodeproj/project.pbxproj` | `ios/Runner.xcodeproj/project.pbxproj` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner.xcodeproj/project.xcworkspace/contents.xcworkspacedata` | `ios/Runner.xcodeproj/project.xcworkspace/contents.xcworkspacedata` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist` | `ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings` | `ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme` | `ios/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner.xcworkspace/contents.xcworkspacedata` | `ios/Runner.xcworkspace/contents.xcworkspacedata` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist` | `ios/Runner.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings` | `ios/Runner.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/AppDelegate.swift` | `ios/Runner/AppDelegate.swift` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@1x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@1x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@2x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@2x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@3x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@3x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@1x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@1x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@2x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@2x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@3x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@3x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@1x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@1x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@2x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@2x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@3x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@3x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@2x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@2x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@3x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@3x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@1x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@1x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@2x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@2x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-83.5x83.5@2x.png` | `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-83.5x83.5@2x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/LaunchImage.imageset/Contents.json` | `ios/Runner/Assets.xcassets/LaunchImage.imageset/Contents.json` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage.png` | `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@2x.png` | `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@2x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@3x.png` | `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@3x.png` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Assets.xcassets/LaunchImage.imageset/README.md` | `ios/Runner/Assets.xcassets/LaunchImage.imageset/README.md` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Base.lproj/LaunchScreen.storyboard` | `ios/Runner/Base.lproj/LaunchScreen.storyboard` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Base.lproj/Main.storyboard` | `ios/Runner/Base.lproj/Main.storyboard` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Info.plist` | `ios/Runner/Info.plist` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/Runner-Bridging-Header.h` | `ios/Runner/Runner-Bridging-Header.h` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/Runner/SceneDelegate.swift` | `ios/Runner/SceneDelegate.swift` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/ios/RunnerTests/RunnerTests.swift` | `ios/RunnerTests/RunnerTests.swift` | 참조 유지 | native 설정·ID·아이콘·빌드 진입점 | 모바일 및 개발 | TC-14/15 debug 빌드와 기기 재조회 |
| `M/lib/core/workout_repository.dart` | `lib/core/workout_repository.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/progress/progress_chart.dart` | `lib/features/progress/progress_chart.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/progress/progress_screen.dart` | `lib/features/progress/progress_screen.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/review/review_chat.dart` | `lib/features/review/review_chat.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/review/review_model.dart` | `lib/features/review/review_model.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/review/review_screen.dart` | `lib/features/review/review_screen.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/routines/routine_editor.dart` | `lib/features/routines/routine_editor.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/routines/routines_screen.dart` | `lib/features/routines/routines_screen.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/workout/workout_draft.dart` | `lib/features/workout/workout_draft.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/features/workout/workout_screen.dart` | `lib/features/workout/workout_screen.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/lib/main.dart` | `lib/main.dart` | 참조 유지 | Flutter 화면/입력 상태·Repository 전송 경계 | 모바일 및 개발 | TC-7~15 화면/서버 비교 |
| `M/pubspec.lock` | `pubspec.lock` | 참조 유지 | Flutter 루트 설치·기술 기록·잠금·빌드 경로 | 모바일 및 개발 | TC-1/14/18 문서·경로 대조 |
| `M/pubspec.yaml` | `pubspec.yaml` | 참조 유지 | Flutter 루트 설치·기술 기록·잠금·빌드 경로 | 모바일 및 개발 | TC-1/14/18 문서·경로 대조 |
| `M/python/workout/fixtures/cases.json` | `docs/tasks/evidence/wo-agent-01/cases.json` | 중복 제거 · dev 플래너의 파일 경로 교체 | 기존 정답·공개 문구·순서 동결 | 모바일 및 개발 | SHA-256 일치 및 TC-12 |
| `M/python/workout/fixtures/holdout.json` | `docs/tasks/evidence/wo-agent-01/holdout.json` | 중복 제거 · dev 플래너의 파일 경로 교체 | 기존 정답·공개 문구·순서 동결 | 모바일 및 개발 | SHA-256 일치 및 TC-12 |
| `M/test/app_test.dart` | `test/app_test.dart` | 참조 유지 | Dart test 이름·assertion·기기별 실행 보존 | 모바일 및 개발 | TC-14/15 실제 Flutter runner |
| `M/test/progress_routines_test.dart` | `test/progress_routines_test.dart` | 참조 유지 | Dart test 이름·assertion·기기별 실행 보존 | 모바일 및 개발 | TC-14/15 실제 Flutter runner |
| `M/test/review_test.dart` | `test/review_test.dart` | 참조 유지 | Dart test 이름·assertion·기기별 실행 보존 | 모바일 및 개발 | TC-14/15 실제 Flutter runner |
| `M/test/workout_draft_test.dart` | `test/workout_draft_test.dart` | 참조 유지 | Dart test 이름·assertion·기기별 실행 보존 | 모바일 및 개발 | TC-14/15 실제 Flutter runner |
| `M/test/workout_repository_test.dart` | `test/workout_repository_test.dart` | 참조 유지 | Dart test 이름·assertion·기기별 실행 보존 | 모바일 및 개발 | TC-14/15 실제 Flutter runner |
| `M/test/workout_screen_test.dart` | `test/workout_screen_test.dart` | 참조 유지 | Dart test 이름·assertion·기기별 실행 보존 | 모바일 및 개발 | TC-14/15 실제 Flutter runner |

## 문서·근거·공용 정책 및 CI

변경 가능한 운영 키, 실제 이력, 원본 운동 파일, 개인 메모, 사용자 식별자, 토큰, 환경 파일은 대상에 넣지 않는다. 아래 근거 행의 기본 처리는 S의 고정 SHA에 대한 참조다. 실행 의존 fixture/평가기만 합성 여부와 경로 검토 후 같은 상대 위치에 복사한다. 캡처·로그·PR 원문은 권한을 상속하지 않는다. 비공개 저장소라도 실데이터가 섞인 blob은 옮기지 않고 정제한 요약과 출처만 둔다.

| 원본 경로 | 대상 경로 | 이전 방식 | 보존할 계약 | 영향 범위 | 검증 방법 |
|---|---|---|---|---|---|
| `S/docs/proposals/workout-embedded-ai-agents.md` | `docs/proposals/workout-embedded-ai-agents.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/proposals/workout-hybrid-routing.md` | `docs/proposals/workout-hybrid-routing.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/proposals/workout-routine-presets.md` | `docs/proposals/workout-routine-presets.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/A2-WEB-UI.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/B-PREVIEW.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/B1-REVIEW-FIXES.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/B2-CLOUD-VERIFICATION.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/B2-READINESS.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/B3-1-GEMMA-DIAGNOSIS.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/B3-2-TOOL-STRUCTURE.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/EVALUATION.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/ISOLATED-BACKEND.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/P1-01.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/P1-02.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/PR22-ROUTINE-REVIEW-FIXES.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/REEVALUATION.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/RESULTS.md` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-offline-http.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/agent-error.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/applied-draft-preserved.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/brand-results.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/latest-routine.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/panel-1280-dark.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/panel-1280-light.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/panel-393-dark.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/panel-393-light.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/a2-screens/routine-preview.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b-offline-http.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b-preview-label-mock.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b1-review-offline-http.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b2-live-http.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b2-offline-http.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b2-screens/live-analysis-1280.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b2-screens/live-applied-1280-readback.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b2-screens/live-approval-before-1280.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b2-screens/live-routine-393-followup.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b2-screens/preview-workout-1280.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b2-screens/preview-workout-393.png` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b3-1-live-diagnosis.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b3-1-offline-diagnosis.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b3-2-holdout.json` | `docs/tasks/evidence/wo-agent-01/b3-2-holdout.json` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/b3-2-live-phase1-summary.json` | `docs/tasks/evidence/wo-agent-01/b3-2-live-phase1-summary.json` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/b3-2-live-phase1.jsonl` | `docs/tasks/evidence/wo-agent-01/b3-2-live-phase1.jsonl` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/b3-2-live-phase2-summary.json` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b3-2-live-phase2.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/b3_2_evaluator.py` | `docs/tasks/evidence/wo-agent-01/b3_2_evaluator.py` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/b3_2_plan.py` | `docs/tasks/evidence/wo-agent-01/b3_2_plan.py` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/b3_diagnostic.py` | `docs/tasks/evidence/wo-agent-01/b3_diagnostic.py` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/cases.json` | `docs/tasks/evidence/wo-agent-01/cases.json` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/holdout.json` | `docs/tasks/evidence/wo-agent-01/holdout.json` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/isolated-http-evidence.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/isolated_http.py` | `docs/tasks/evidence/wo-agent-01/isolated_http.py` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/p1-01-http-evidence.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/p1-02-http-evidence.jsonl` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/probe.py` | `docs/tasks/evidence/wo-agent-01/probe.py` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/reevaluation-evidence.json` | `M 문서의 S 고정 링크` | 참조 유지 | 기존 SHA·환경·분모·실패·상태 | 테스트·문서·BACKLOG | TC-18 출처 및 접근 범위 |
| `S/docs/tasks/evidence/wo-agent-01/test_b3_2_evaluator.py` | `docs/tasks/evidence/wo-agent-01/test_b3_2_evaluator.py` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/test_b3_diagnostic.py` | `docs/tasks/evidence/wo-agent-01/test_b3_diagnostic.py` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/evidence/wo-agent-01/test_probe.py` | `docs/tasks/evidence/wo-agent-01/test_probe.py` | 통합 · 합성 입력/평가 의존성 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-agent-cloud-verification.md` | `docs/tasks/workout-agent-cloud-verification.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-agent-gemma-diagnosis.md` | `docs/tasks/workout-agent-gemma-diagnosis.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-agent-hybrid-routing.md` | `docs/tasks/workout-agent-hybrid-routing.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-agent-live-preview.md` | `docs/tasks/workout-agent-live-preview.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-agent-tool-structure.md` | `docs/tasks/workout-agent-tool-structure.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-agent-web-ui.md` | `docs/tasks/workout-agent-web-ui.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-draft-routine-sync.md` | `docs/tasks/workout-draft-routine-sync.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-equipment-variants.md` | `docs/tasks/workout-equipment-variants.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-gemini-agent-isolated-backend.md` | `docs/tasks/workout-gemini-agent-isolated-backend.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-gemini-agent.md` | `docs/tasks/workout-gemini-agent.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-production-source-recovery.md` | `docs/tasks/workout-production-source-recovery.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-routine-last-session.md` | `docs/tasks/workout-routine-last-session.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |
| `S/docs/tasks/workout-routine-review.md` | `docs/tasks/workout-routine-review.md` | 이전 · 출처 SHA 유지 | 명세/제안의 승인 상태·고정 입력과 점수 기준 | 테스트·문서·BACKLOG | TC-12/13/18 기존 경로·동결 정답과 import |

평가기에서 읽는 추가 JSONL/JSON은 경로별로 확인한다. 파일 접근이 필요한 회귀 fixture는 합성 검토 후 원래 상대 경로·SHA로 제공한다. 링크만으로 offline 테스트가 깨지면 C/F를 완료할 수 없다. 과거 전체 보고서 원문과 실제 측정치를 새 측정 결과로 재생성하지 않는다.

| `S/AGENTS.md` | `AGENTS.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/BACKLOG.md` | `BACKLOG.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/README.md` | `README.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/SECURITY.md` | `SECURITY.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/.gitignore` | `.gitignore` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/.env.example` | `환경 변수 이름·용도만 새 문서에 기록` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/.github/dependabot.yml` | `.github/dependabot.yml` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/.github/pull_request_template.md` | `.github/pull_request_template.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/.github/workflows/dev-gate.yml` | `.github/workflows/dev-gate.yml` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/.github/workflows/security.yml` | `.github/workflows/security.yml` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/.github/workflows/public-release-audit.yml` | `.github/workflows/public-release-audit.yml` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/scripts/security-check.sh` | `scripts/security-check.sh` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/AGENT_ROLES.md` | `docs/AGENT_ROLES.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/REQUIREMENTS.md` | `docs/REQUIREMENTS.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/ARCHITECTURE.md` | `docs/ARCHITECTURE.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/DECISIONS.md` | `docs/DECISIONS.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/REVIEW_POLICY.md` | `docs/REVIEW_POLICY.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/TEST_POLICY.md` | `docs/TEST_POLICY.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/tasks/TEMPLATE.md` | `docs/tasks/TEMPLATE.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/proposals/TEMPLATE.md` | `docs/proposals/TEMPLATE.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/tasks/dev-harness-foundation.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/tasks/dev-harness-foundation.tests.json` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/tasks/dev-harness-foundation.bindings.json` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/proposals/dev-workflow-mcp.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/tasks/root-readme-navigation.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/tasks/project-readme-standardization.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/tasks/shared-agent-context.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/README.md` | `dev-harness/README.md` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/ci_check.py` | `dev-harness/ci_check.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/ci_plan.py` | `dev-harness/ci_plan.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/cli.py` | `dev-harness/cli.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/pytest_observer.py` | `dev-harness/pytest_observer.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/report.py` | `dev-harness/report.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/review_gate.py` | `dev-harness/review_gate.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/spec_validator.py` | `dev-harness/spec_validator.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/templates/task.tests.example.json` | `dev-harness/templates/task.tests.example.json` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/templates/task.tests.schema.json` | `dev-harness/templates/task.tests.schema.json` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/test_gate.py` | `dev-harness/test_gate.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/support.py` | `dev-harness/tests/support.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_cli.py` | `dev-harness/tests/test_cli.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_evidence_boundaries.py` | `dev-harness/tests/test_evidence_boundaries.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_gate_edges.py` | `dev-harness/tests/test_gate_edges.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_report.py` | `dev-harness/tests/test_report.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_review_fixes.py` | `dev-harness/tests/test_review_fixes.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_review_gate.py` | `dev-harness/tests/test_review_gate.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_review_history.py` | `dev-harness/tests/test_review_history.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_spec_validator.py` | `dev-harness/tests/test_spec_validator.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/dev-harness/tests/test_test_gate.py` | `dev-harness/tests/test_test_gate.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/AUDIT_REPORT.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/FINDINGS.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/HISTORY_CLEANUP_PLAN.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/LICENSE_AUDIT.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/PUBLIC_RELEASE_CHECKLIST.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/REMEDIATION.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/TOOL_COMPARISON.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/gitleaks.toml` | `security/gitleaks.toml` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/install-linux-scanners.sh` | `security/install-linux-scanners.sh` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/privacy_gate.py` | `security/privacy_gate.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/requirements.txt` | `security/requirements.txt` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/semgrep-rules.lock.json` | `security/semgrep-rules.lock.json` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/semgrep.yml` | `security/semgrep.yml` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/semgrep_inputs.py` | `security/semgrep_inputs.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/test_launcher.mjs` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/test_privacy_gate.py` | `security/test_privacy_gate.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/test_semgrep_inputs.py` | `security/test_semgrep_inputs.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/test_truffle_review.py` | `security/test_truffle_review.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/security/truffle_review.py` | `security/truffle_review.py` | 통합 · Workout 적용분, S 원본 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |
| `S/docs/tasks/evidence/dh-01/PR23-REVIEW-FIXES.md` | `S 고정 링크` | 참조 유지 | 정책·고정 실행기·검사 강도·이력 / 타 프로젝트 원본 보존 | B·E·H | TC-2/13/16/18/20 |

S의 .github/workflows/job-* 및 job-serch/**, plugins/**, resume-forme/**의 검사·하위 지침은 S 소유다. S의 dev-harness/test_gate.py, spec_validator.py, test_gate_edges.py에서 workout 프로필을 사용한다. security/semgrep_inputs.py, security/FINDINGS.md·REMEDIATION.md, scripts/security-check.sh, dev-gate/security/public-release-audit workflows, Dependabot 및 루트 README·요구사항·구조·결정에서 Workout 경로를 찾았다. H에서 Git 추적 파일의 대소문자·별칭·동적 경로·과거 TC 매핑까지 재조사하고, historical 링크와 실행 경로를 구별한다. 다른 모듈의 CI·누적 테스트는 S에서 계속 실행한다.

## 테스트 비교 모집단

위 표에서 S의 24개 Python 테스트 파일은 전부 동일 상대 경로 workout-mcp/tests로 대응한다. M의 9개 부분 사본은 동일 8개와 축약된 test_routines.py 1개다. 다음 수치는 AST에서 읽은 정의 개수로 파라미터 확장·서브테스트를 포함한 실행 횟수와 별개다. B/F에서는 독립 환경에서 collect와 실제 실행으로 각 ID·파라미터·하위 결과를 대조한다.

| 파일 | S 정의 | M 부분 사본 정의 | 대상에서 요구하는 보존 범위 |
|---|---:|---:|---|
| `test_agent.py` | 29 | — | 공개 입력·도구·승인 |
| `test_agent_preview.py` | 11 | — | Preview 환경 격리 |
| `test_agent_tool_structure.py` | 4 | — | 프로필 A·공통 검증 |
| `test_agent_web.py` | 15 | — | 채팅 UI·브라우저 |
| `test_drive_import.py` | 5 | — | 격리 이관 계획 |
| `test_equipment.py` | 8 | 8 | 기구별 기록·토큰 |
| `test_equipment_grouping.py` | 7 | 7 | 별칭·그룹 복원 |
| `test_hosted_demo.py` | 1 | — | 인증·인스턴스 간 보존 |
| `test_joined_equipment_dates.py` | 1 | 1 | 일반/기구 이력 날짜 |
| `test_mcp.py` | 1 | — | MCP UI·초안 |
| `test_neon_rules.py` | 11 | — | 정규화·버전 경합 |
| `test_oauth.py` | 2 | — | OAuth 발급자·대상 |
| `test_progress.py` | 14 | 14 | 동일 조건 수행 추세 |
| `test_routine_review_analysis.py` | 22 | 22 | 여섯 축·표본 |
| `test_routine_review_holdout.py` | 4 | 4 | 독립 합성 사례 |
| `test_routine_review_http.py` | 5 | — | 점검 API·기능별 토큰 |
| `test_routine_review_model.py` | 1 | — | 합성 전송·실패 복구 |
| `test_routine_review_regressions.py` | 6 | 6 | PR22 누적 재현 |
| `test_routine_review_selection.py` | 13 | 13 | 선택·재시도·취소 |
| `test_routine_review_web.py` | 6 | — | 393px·선택 적용 |
| `test_routines.py` | 7 | 6 | 루틴 버전·MCP 공개 범위 |
| `test_service.py` | 10 | — | 저장·초안·레거시 |
| `test_ui.py` | 19 | — | 운동 입력 위젯 |
| `test_web.py` | 12 | — | 세션·PWA·도구 응답 |

M의 dev/tests 2파일, Dart test/ 6파일 및 integration_test/ 1파일은 Python 원본 회귀에 더한다. S #25의 미병합 test_mobile_wire_contract.py와 M dev/tests/test_wire_contract.py의 시나리오를 연결하고, 다른 fixture·HTTP 경계까지 양쪽에서 증명한 뒤에만 대체 승인한다. S 공용 security/·dev-harness/tests 및 타 프로젝트 테스트는 원본 저장소에 전부 유지한다. 제품 회귀를 제거하거나 같은 이름/테스트 개수만으로 대체하는 계획은 없다.

## GitHub 작업·검증 근거 색인

기존 PR·diff·리뷰 스레드·Actions는 S의 과거 원장으로 보존한다. M의 BACKLOG와 이관 명세에서 해당 PR URL과 불변 커밋을 함께 연결한다. 코드·문서의 병합 상태만 표시하며 각 PR의 기획 아이디어나 성능 실험의 합격 여부는 [작업 명세](../../workout-consolidation.md)와 개별 보고서에서 구분한다.

| 출처 | 기능 또는 작업 | 상태 | PR 최종 HEAD | 병합 커밋 |
|---|---|---|---|---|
| [S #6](https://github.com/hos0ek71/my_skills/pull/6) | 루틴 변경 후 운동 임시 기록 동기화 오류 수정 | 병합 | `7bcb1a77b999499c6d061eaefa5750132357dce8` | `1ec0666105c43b15fade5dea7fc122dbe7633704` |
| [S #8](https://github.com/hos0ek71/my_skills/pull/8) | 운동 종목별 점진적 과부하 분석을 복원 | 병합 | `f10f7a793ece56e5173802e37ec5d1a6e8802aa5` | `384df940fab8dddfdfb7ce783efb9dc242571d13` |
| [S #9](https://github.com/hos0ek71/my_skills/pull/9) | 루틴 선택 화면에 마지막 운동 날짜를 표시 | 병합 | `46783e611710337ac3034ad2fafc5567f6128372` | `a42a2b3f1281f0f8ba0810e06010311278fc6e93` |
| [S #10](https://github.com/hos0ek71/my_skills/pull/10) | 같은 운동의 기구별 초안과 기록을 분리 | 병합 | `c1c2f0d65beebdcb01d7cd904709c08a42f9fd3b` | `9c42b42e89a5babd0bcb662b65877188b87e5553` |
| [S #11](https://github.com/hos0ek71/my_skills/pull/11) | A1 격리 Workout 에이전트 백엔드 독립 리뷰 | 병합 | `1ba184005c95f0c7d685ccd0fc1b8770f68f76d1` | `26a72e7b1f1243dae114006ef53c69950d1ea720` |
| [S #12](https://github.com/hos0ek71/my_skills/pull/12) | 미래 개발 계획과 AI 재개 지침 추가 | 병합 | `aeeac7bc8942e3d798518261866942c9470daaa6` | `ee88ba3009fb20f2ae4bf97fdd42d5f7045b4801` |
| [S #13](https://github.com/hos0ek71/my_skills/pull/13) | 운동 웹앱 AI 채팅 인터페이스 연동 | 병합 | `616b411b61c5f6d671d48288bdf0454b79a476d8` | `6a6fc9941e4818c79c839f84356e37179d12851c` |
| [S #14](https://github.com/hos0ek71/my_skills/pull/14) | 운동 프로그램 프리셋 미래 계획 등록 | 병합 | `59fe079531ba663374ef451a594c0148a73e0b44` | `8de4e5de3b12a1e120f92bf778f6a109de780e9c` |
| [S #15](https://github.com/hos0ek71/my_skills/pull/15) | Workout Preview에 Gemma 연결 경로 추가 | 병합 | `a6d0b520edc5ceb8890be3680fa2b0711930f82f` | `5f2278a694482f582daee61f5c98aa218a1bf84e` |
| [S #16](https://github.com/hos0ek71/my_skills/pull/16) | Workout Gemma 클라우드 사전 확인과 회귀 근거 기록 | 병합 | `6a54c893586e2df264ab9c1869d7aa85cf004b51` | `9b5109114b6b7a1238a095563de3f0097a174113` |
| [S #17](https://github.com/hos0ek71/my_skills/pull/17) | Gemma 실패 원인 진단과 격리 재현 | 병합 | `ed7e810d146ea34a4864ae770f14dcd4eb1ff5f9` | `4032342c995a11e1d67210d404704372c32c90ba` |
| [S #18](https://github.com/hos0ek71/my_skills/pull/18) | Workout AI 도구 공통 검증과 B3-2 비교 실측 | 병합 | `fe78cbf060ab28965751f894e4b949722222c5d6` | `69874d814cceca7d8890fb0c71ecedd0341a412f` |
| [S #19](https://github.com/hos0ek71/my_skills/pull/19) | Workout AI 2차 A/D 실측과 복원 설명 채택 판정 | 병합 | `40d7e1f3b364a8ab509895f463cdc98a557c8064` | `b7674de245d2e409ba0b2b025bb737865a715151` |
| [S #20](https://github.com/hos0ek71/my_skills/pull/20) | Workout 하이브리드 라우팅 작업 명세 초안 | 병합 | `250e4e007f4c30aed6942953d496259a14cb9447` | `30fad41213161c1423c699efc0e4ad24055cdc1d` |
| [S #21](https://github.com/hos0ek71/my_skills/pull/21) | 운동 기능 내장형 AI 에이전트 미래 계획 등록 | 병합 | `f4d27cb5824aab326220ba92f5566d435f364a2f` | `fc81bc8ae3338ed2cadba5c473cebd97f5a98b44` |
| [S #22](https://github.com/hos0ek71/my_skills/pull/22) | 운동 루틴 종합 점검과 선택 적용 추가 | 병합 | `a28c5e2267ee3d87a033b5016c426f141ca473c3` | `4ce39dec25c0ee0059577c21c1cc0ffa96adcf49` |
| [S #23](https://github.com/hos0ek71/my_skills/pull/23) | 승인 테스트와 누적 회귀를 검증하는 개발 하네스 | 병합 | `c7cc2ccf981326b04772e9b21eeac73043431f42` | `e234ddcead98c3fa4c068074f992e6ccf3b6d2e9` |
| [S #24](https://github.com/hos0ek71/my_skills/pull/24) | AI 역할 및 책임 문서 분리 | 병합 | `bd4cd82f5eb953b58d2c3f990aea3ddc5ec1e0b8` | `0016c44fb617192aea665ab5b381f1ad82d94dde` |
| [S #25](https://github.com/hos0ek71/my_skills/pull/25) | Workout 기록과 루틴 점검을 Flutter 모바일 앱으로 이관 | 종료·미병합 | `d342b9fa3e6da93c9479e4beeb351446d6386874` | — |
| [M #1](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/1) | Flutter 독립 저장소 이관 | 병합 | `fcff98d4694922b901e4481ae98a2ecd66d92ad4` | `5bbc99f15dbf9e942d856201d38fa2f0c85367da` |

S #8의 복원 계보에는 [Issue #7](https://github.com/hos0ek71/my_skills/issues/7)과 당시 복원한 Workout 트리도 포함된다. S #25의 승인/매핑이나 미완료 관문을 M #1의 승인/검증 실적으로 옮기지 않는다. 자료마다 원래 저장소·실행/작성 SHA·유효한 실행 범위를 붙인다. 원본 링크가 접근 불가하면 상태를 기록한다. 이동한 명세의 S 상대 링크가 M의 다른 문서·PR을 가리키는 경우, 원본 SHA 기반 링크와 대상의 새 경로를 각각 표시한다.

| 원본 경로 | 대상 경로 | 이전 방식 | 보존할 계약 | 영향 범위 | 검증 방법 |
|---|---|---|---|---|---|
| `S/docs/tasks/agent-roles.md` | M 개발 정책의 S 고정 링크 | 참조 유지 | 명세 작성·승인·구현·리뷰·병합 주체 분리 | B/E | TC-2/18 |
| `S/docs/tasks/future-development-backlog.md` | M BACKLOG의 S 고정 링크 | 참조 유지 | 제안 등록과 구현 승인 분리 | E | TC-18 |
| `S/docs/tasks/repository-migration-references.md` | S 고정 링크 | 참조 유지 | 기존 저장소 이름 변경의 과거 근거 | E/H | TC-18/20 |
| `S/docs/README_TEMPLATE.md` | M README 정리 시 S 고정 링크 | 참조 유지 | 공통 양식 및 타 프로젝트 설명 | E/H | TC-1/20 |
