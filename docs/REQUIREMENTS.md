# 프로젝트 요구사항

[PR #18](https://github.com/hos0ek71/my_skiils_private/pull/18)이 병합된 보관 저장소의 main 커밋 `e5cf58c`를 기준으로 작성했다. 작업별로 승인된 명세의 기준 SHA와 검토 대상의 코드·테스트를 함께 읽는다. 상세 도구 목록, 파일 형식과 필드는 아래의 원본 계약을 따른다.

## 공통 불변 조건

| ID | 확인할 조건 |
|---|---|
| INV-01 | 기존 운영·사용자 데이터와 Run, SQLite, HTML, CSV, Neon DB, Notion 자료를 보존한다. 테스트는 합성과 격리 환경에서 실행한다. |
| INV-02 | 기존 MCP 도구 이름·입출력·권한과 웹 API 계약 및 저장 형식을 유지한다. 승인된 계약 변경은 명세와 회귀 테스트에 기록한다. |
| INV-03 | 운영 배포, 운영 데이터 변경, main 병합, 공개 전환 및 Git 이력 재작성은 사용자 승인을 받는다. |
| INV-04 | 테스트, 접근 및 산출물은 실행 결과와 증거를 기록한다. 실패, 범위상 미실행, 접근 불가와 성공을 구분한다. |
| INV-05 | 승인된 범위에서 구현하고 새 유료 API 의존성을 추가하지 않는다. |
| INV-06 | 개인정보, 실제 운영 식별자, 인증정보와 원본 사용자 자료를 공유 컨텍스트·PR·검증 출력에서 제외한다. |

## Workout 공통 서비스

| ID | 동작과 유지할 조건 |
|---|---|
| WO-01 | ChatGPT 위젯과 브라우저 앱에서 루틴, 최근 기록과 목표를 보여 준다. MCP OAuth와 웹용 Clerk 세션 인증을 통해 동일 발급자·사용자의 데이터에 대해 같은 계정으로 접근한다. 다른 계정의 기록과 확인 토큰을 사용할 수 없어야 한다. |
| WO-02 | 초안 revision으로 동시 편집을 구분한다. 확정 저장은 미리보기와 만료되는 확인 토큰을 사용한다. 같은 토큰을 다시 보내도 기록이 중복되지 않는다. |
| WO-03 | 루틴 변경은 조회 → 제안 → 사용자 확인 후 적용 순서를 따른다. 루틴 버전과 기존 운동 기록을 보존한다. |

근거는 [Workout 계약과 데이터 모델](../workout-mcp/README.md), [Neon 저장소](../workout-mcp/backend/postgres_store.py), [계정 분리 테스트](../workout-mcp/tests/test_hosted_demo.py)에 있다.

## 검증 기준

Python 전체, 인증, 계정 격리 및 브라우저는 일회용 PostgreSQL과 Chromium에서 검증한다. 모바일 어댑터는 자체 Unix 소켓 클러스터에서 실행한다. Flutter는 정적 분석, 단위·위젯 사례별 비교, Android·iOS 빌드 및 합성 기기 저장·재조회를 검증한다. 보안 검사는 `./scripts/security-check.sh`와 `python -m unittest discover -s security`를 사용한다. 명령·수용 기준은 [통합 명세](tasks/workout-consolidation.md)와 [승인된 관문](tasks/evidence/wo-consolidate-01/acceptance.json)에 있다.

## 현재 플랫폼 적용 범위

기존 INV/WO 식별자와 계약은 보존한다. Run, HTML, Notion 등 이전 저장소의 다른 프로젝트 자료를 이 저장소의 신규 제품 기능으로 해석하지 않는다. [통합 명세](tasks/workout-consolidation.md)에서 승인된 공통 서비스는 웹앱·MCP 및 Flutter 합성 개발 어댑터가 재사용한다. Flutter는 현재 디버그 전용이며 공개 모바일 인증·영구 데이터 정책은 별도 설계 대상이다. 운영 진입점에 합성 인증·임시 DB 우회 경로를 노출하지 않는다. 개인 루틴 점검의 Python/LangGraph 결과와 사용자의 명시적 선택·미리보기·승인 계약을 유지하고, Gemma의 실제 합성 실험 및 개인 지표 외부 전송은 별도의 승인 범위다. [루틴 점검 명세](tasks/workout-routine-review.md) · [후속 계획](../BACKLOG.md).
