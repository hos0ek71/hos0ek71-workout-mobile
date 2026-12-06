# WO-CONSOLIDATE-01 · Workout 저장소 통합과 공통 백엔드

**G1 설계 초안 · 사용자 승인 대기.** Workout 전용 저장소에 Flutter, 개인 웹앱, ChatGPT MCP를 두고 운동 목표·분석·루틴 변경의 기준을 Python 서비스 하나에서 관리한다. 이번 산출물은 [파일별 대장](evidence/wo-consolidate-01/MIGRATION-INVENTORY.md), [AC/TC 계약](workout-consolidation.tests.json), [불완전한 실행 매핑 초안](workout-consolidation.bindings.json)과 이 명세다. G1 문서 검사는 제품 테스트 실행 증거와 구분한다.

## 기준과 조사 결과

| 항목 | 조사 기준과 증거 |
|---|---|
| 원본 S | [hos0ek71/my_skills @ e234ddcead98c3fa4c068074f992e6ccf3b6d2e9](https://github.com/hos0ek71/my_skills/tree/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9). 제시한 SHA와 동일. 열린 PR 0. |
| 대상 M | [hos0ek71/hos0ek71-workout-mobile @ 5bbc99f15dbf9e942d856201d38fa2f0c85367da](https://github.com/hos0ek71/hos0ek71-workout-mobile/tree/5bbc99f15dbf9e942d856201d38fa2f0c85367da). 제시한 SHA와 동일. 열린 PR 0. JSON의 단일 base_sha는 구현이 이뤄질 M의 조사 기준이다. 하위 작업 시작 시 최신 기준과 차이를 다시 승인한다. |
| 개발 상태 | [S #22](https://github.com/hos0ek71/my_skills/pull/22) 루틴 점검 병합, [S #23](https://github.com/hos0ek71/my_skills/pull/23) 하네스 병합, [S #24](https://github.com/hos0ek71/my_skills/pull/24) 역할 문서 병합. [S #25](https://github.com/hos0ek71/my_skills/pull/25)는 d342b9fa3e6da93c9479e4beeb351446d6386874에서 병합 없이 종료. 독립 저장소의 [M #1](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/1)은 fcff98d4694922b901e4481ae98a2ecd66d92ad4에서 위 M main으로 병합. |
| 조회한 지침 | S 루트 AGENTS.md, BACKLOG.md, docs/AGENT_ROLES.md·REQUIREMENTS.md·ARCHITECTURE.md·DECISIONS.md·REVIEW_POLICY.md·TEST_POLICY.md, docs/tasks/TEMPLATE.md, dev-harness/README.md, workout-mcp/README.md, Workout 작업 명세·제안서·증거. 파일별 위치는 대장에 기록했다. S의 docs·dev-harness·workout-mcp에 적용되는 별도 하위 AGENTS/SKILL은 없으며 M 트리에도 없다. |
| 모바일 근거 | M의 README, docs/PORTING.md·PROGRESS.md, lib, python/workout, dev, test, integration_test, 네이티브 프로젝트와 Actions를 검토했다. [M 진행 기록](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5bbc99f15dbf9e942d856201d38fa2f0c85367da/docs/PROGRESS.md) |
| 승인 상태 | 제품 책임자가 승인한 것은 설계 조사와 네 파일의 작성이다. 이 작업의 승인 spec SHA·테스트 전용 SHA·독립 리뷰·병합 승인은 미정이다. |

S의 FastAPI 앱은 개인 웹 세션과 MCP OAuth를 구분한 뒤 같은 NeonWorkoutService에 연결한다. M은 Flutter 화면과 로컬 전용 어댑터에 필요한 Python 일부를 복사했다. 두 복사본을 계속 유지하면 과부하 기준 하나를 바꿔도 세 화면의 결과가 달라질 수 있다. 반대로 단순 덮어쓰기는 M의 임시 DB 격리나 S의 인증·웹·레거시 기능을 잃게 한다.

- S의 backend Python 모듈 28개 중 M과 동일한 파일은 12개, 변경된 파일은 8개, S에만 있는 파일은 8개다. 변경 8개에 대해 양방향 diff를 검토했다. 특히 M의 postgres_store.connect는 실제 DB 연결을 의도적으로 제한했고, agent_provider와 agent_routes는 운영 동작을 제거한 축약본이다.
- S의 Workout 테스트 24파일 전부를 보존한다. M의 Python 부분집합은 9파일이고 그중 test_routines.py에 S의 MCP 도구 노출 검사가 빠져 있다. M의 dev/tests와 Dart/widget/기기 테스트는 이 24파일과 별도로 유지한다.
- 코드로 확인한 계약과 운영 대시보드의 현재 상태를 구분한다. 실제 Vercel 프로젝트 설정·도메인·배포 ID, Clerk 구성, 운영 DB 상태·내용, 저장소 보호 규칙, 사용 가능 CI 러너/비용과 물리 기기는 이번 조사에서 확인하지 않았다.

관련 원본 요구사항은 WO-01(웹·MCP의 계정 및 이력 접근), WO-02(초안·기록 승인), WO-03(루틴 버전과 승인)이다. Flutter는 같은 owner 계산과 서비스 결과가 보존되는지 합성 어댑터에서 검증한다.

## 권장 구조와 소유권

| 선택지 | 이점 | 변경 비용과 판단 |
|---|---|---|
| 루트에 backend/web/mobile/mcp를 새로 분리 | 플랫폼별 디렉터리 경계가 선명하다. | Flutter 도구·네이티브 프로젝트·위젯 상대경로, Vercel 프로젝트 루트, 테스트 경로를 동시에 바꾼다. 첫 통합에서 얻는 이점이 작다. |
| Flutter 루트와 M의 python/workout을 그대로 사용 | M의 현재 부트스트랩이 가깝다. | S의 배포 Root Directory, pytest 경로와 하네스 workout 프로필, 상위 docs를 찾는 테스트를 옮겨야 한다. |
| **권장 · Flutter 루트 + workout-mcp/ 서버 패키지** | Flutter와 운영 백엔드가 각자 기존 상대 구조를 보존한다. FastAPI 조립·기본 루틴·웹 자원·기존 pytest 경로를 재사용한다. | M의 개발 import/의존성 설치·CI 경로와 fixture 경로를 한 번 전환한다. dev 비교 검증을 마친 뒤 부분 사본을 제거하는 별도의 승인 지점을 둔다. |

~~~text
hos0ek71-workout-mobile/
  lib/  test/  integration_test/  android/  ios/  pubspec.{yaml,lock}  # Flutter 루트
  workout-mcp/
    app.py  vercel.json  .vercelignore  requirements*.{in,txt}
    backend/        # 기존 서비스·저장소와 HTTP/MCP 어댑터
    frontend/       # 웹앱 및 MCP가 사용하는 위젯·인증 JS·아이콘
    config/  scripts/  docs/  tests/
  dev/              # 합성 전용 프로세스, 임시 PG, 고정 모델, 어댑터 테스트
  dev-harness/  security/  scripts/  .github/workflows/
  AGENTS.md  BACKLOG.md  docs/{tasks,proposals}/
~~~

S의 서버 디렉터리 이름을 유지해도 세 플랫폼의 도메인은 한 벌이다. 모노레포 전환은 소스 소유권의 변경이며 별도 서버 인스턴스나 DB 생성을 의미하지 않는다. C~F 동안 **S는 운영 기준, M은 검증 후보**다. 해당 기간 S의 Workout 긴급 수정은 SHA·영향 테스트와 함께 M에 반영하고, 양쪽 변경이 겹치면 파일별 대장을 갱신한다. G 승인 전 최종 차이를 다시 대조하며 G 전환 이후 Workout 신규 개발은 M을 기준으로 한다. 일반 제품 정책과 다른 프로젝트의 기준 저장소는 S에 유지한다.

## 공통 서비스와 실행 경계

| 책임 | 공통 구현과 호출 규칙 |
|---|---|
| 조회·오늘 목표·기록 저장 | NeonWorkoutService.open/routine/prepare/commit이 서버 기준 운동일·이력·기구·세트에 맞는 결과를 만든다. service.goal, equipment, equipment_grouping과 routines를 한 벌만 사용한다. 클라이언트는 단위와 서버 표시값을 렌더링한다. |
| 진행 분석·버전 | progress.analyze를 사용한다. 일반 이력, 명시한 slot_id/equipment_id, 미지정 기구 이력을 구분한다. 실제 루틴 버전 스냅샷과 복원 요청을 검증한다. 웹과 Flutter에 주간 빈도나 점진적 과부하 산식을 복제하지 않는다. |
| 승인·상태 | 초안 revision, 기록 저장 확인 토큰, 일반 루틴 제안, agent 제안, 점검 selection_revision은 서로 다른 목적이다. owner별 잠금·DB 트랜잭션·만료·기준 버전과 중복 승인 검사를 공유한다. review의 TransactionStore는 같은 열린 연결을 사용한다. 신규 서비스가 확인을 자동 실행하지 않는다. |
| 개인 점검·채팅 | routine_review_analysis/metrics의 여섯 축과 단일 합류, RoutineReviewService의 선택→미리보기→기존 승인, chat 엔진의 서버 소유 도구 계약을 보존한다. 개인 점검의 모델 호출 0회. routine_review_synthesis의 LangChain·Gemma 경로는 승인된 이름의 합성 사례에 한정한다. |
| 운영 조립 | app.py → SessionTokenVerifier 또는 OAuthTokenVerifier → 인증된 actor → NeonWorkoutService(PostgresWorkoutStore). jwks/issuer/audience·resource·origin·scope와 발급 채널을 기존대로 검증한다. owner는 기존 issuer와 subject 조합으로 계산한다. 요청 본문의 사용자 ID를 신뢰하지 않는다. 앱이 요구하는 작업 권한은 별도 승인 전 확대하지 않는다. |
| 개발 조립 | dev.server → disposable_postgres → 합성 actor·동일 서비스. M 전용 connect 검사를 dev 전용 Store/연결 팩토리에 보존한다. 기본 저장소의 SQL·잠금·계정 계산은 상속 또는 명시 주입으로 공유하고, 검증된 DSN만 사용한다. fixture 경로에 운영 DB fallback이 없어야 한다. |
| 클라이언트 책임 | Dart WorkoutRepository와 웹 fetch/MCP 위젯 브리지는 플랫폼별 요청·화면 상태·사용자 확인을 담당한다. 서버가 반환한 목표/추천/이력만 표시한다. 모바일은 공개 일반 사용자를 위한 별도 권한·인증 설계가 승인될 때까지 디버그 경로만 검증한다. |

C에서 먼저 대조할 호출 지점은 M의 `dev/server.py`·`dev/test_suite.py`의 `python/workout` import 경로, `dev/fixtures.py`의 공개 사례 경로, S의 `app.create_app` 조립이다. 실제 운영 서비스와 개발 서비스의 DB 접속 방법은 각 조립 지점에서 결정한다. `owner_for(issuer, subject)`에 들어가는 두 값과 기존 직렬화·SHA-256을 보존한다. 같은 subject라도 issuer가 다르면 다른 계정이다. 모바일의 합성 actor는 이 계산을 검증하기 위한 입력으로만 사용한다.

**개발 격리 불변 조건.** dev CLI는 loopback에만 바인딩하고 proxy 헤더를 신뢰하지 않는다. 현재 제한인 실제 peer·Host·Origin, Dart debug 모드/허용 주소, Android debug 전용 cleartext를 유지한다. 임시 PG는 전용 Unix 소켓, listen_addresses 공백, 표식 파일, 빈 passfile, tester/postgres 전용 연결과 상속 PG 설정 거절, 종료 시 정리를 유지한다. 운영 진입점에서 dev 모듈을 import하거나 플래그 하나로 synthetic_actor를 활성화할 수 없어야 한다. dev/와 fixture는 운영 배포 루트 밖에 둔다. 운영 배포물의 import 목록·라우트와 미인증 요청 결과도 검증한다. 업무 데이터 포맷과 SQL은 동일하게 유지하며 새 저장 방식·새 인증 공급자 선정은 보류한다.

**의존성과 자료.** 운영·개발의 requirements.in 및 해시 잠금을 양방향 대조하고 공통 버전에 맞춘 뒤 모드별 설치를 검증한다. Python 3.10/3.12 마커, lxml의 매크로 보존, google-auth의 레거시 경로, PyJWT crypto, psycopg binary, LangChain/LangGraph, uvicorn과 Playwright를 누락하지 않는다. S의 Drive/SQLite/데모 계약과 scripts/import_drive.py는 합성 파일·격리 DB로 검증한다. 코드·합성 fixture만 이전하며 실사용 워크북, SQLite, 기록, 메모, DSN·토큰·비밀·운영 환경변수 값은 반입하지 않는다.

## 플랫폼 API 결정

| 경로 | 현재 실제 계약 | 통합 결정 |
|---|---|---|
| 개인 웹 → FastAPI | GET /app와 PWA 정적 자원, POST /api/tool의 {name, arguments}, 결과는 structuredContent. Clerk 세션 Bearer·issuer·유효기간·azp/origin 검사. 일반 허용은 open_workout, get_routine, get_draft, save_draft, prepare_save, commit_save, 서비스 지원 시 get_progress다. 잘못된 이름은 400, 인증은 401/403, 업무 오류는 기존 state:error 응답. | 경로·허용 목록·HTTP/JSON·토큰 목적을 보존한다. Flutter의 세 편집 도구를 개인 웹 API에 일괄 추가하지 않는다. |
| Flutter debug → 합성 FastAPI | 기동 시 GET /dev/status의 synthetic=true 확인. POST /api/tool의 같은 봉투와 추가 list_routines/propose_routine_change/apply_routine_change. dev는 선택적 expected_version을 먼저 확인하고 일반 제안으로 발급한다. 엄격한 모바일 오류 처리와 로컬 플래너 표시가 있다. | 기존 디버그 어댑터를 독립 유지한다. 현재 단일 합성 사용자용 asyncio.Lock은 운영 다중 인스턴스 보장이 아니다. 미래 모바일 쓰기 API는 현재 버전 비교와 발급을 동일 계정의 DB 경계에서 원자적으로 처리하되 일반 제안을 agent 채널로 잘못 분류하지 않는다. |
| ChatGPT → /mcp | FastMCP Streamable HTTP, OAuth 보호 리소스 메타데이터, ui://workout/v1.html, 도구 이름·입력·앱 전용 visibility와 읽기/파괴/멱등 annotation. 서비스 메서드를 직접 호출한다. | 웹 HTTP를 경유하지 않는다. 웹 세션과 OAuth 자격은 교환하지 않는다. 같은 issuer/subject가 같은 데이터에 도달하는 기존 규칙만 공유한다. |
| 점검 및 채팅 → FastAPI | POST /api/routine-review/{analyze,preview,cancel}, /api/agent/{chat,confirm}. schema_version=1, ID·선택·revision·토큰 검증, 기능별 플래그·호스트·Origin·no-store. dev의 합성 채팅에는 mode=synthetic가 붙는다. | UI별로 같은 점검 서비스를 호출한다. 채팅은 공개 입력만, confirm은 토큰 발급 기능의 활성 상태를 확인한다. MCP에 없는 점검 도구를 이번 작업에서 추가하지 않는다. |
| 향후 Flutter 운영 | 현 구현은 LocalWorkoutRepository, debug 전용 주소, synthetic 상태 확인을 전제로 한다. 일반 사용자 로그인·권한 계약은 미정이다. | **이번 통합에서는 모바일 /v1 REST 구축을 보류**한다. 같은 요청/응답은 재사용하고 차이는 Repository에서 어댑트한다. 공개 인증·지원 앱 버전·호환 기간과 루틴 편집 권한이 정해지면 별도 모바일 인증 어댑터와 /api/mobile/v1 등 버전 경로를 비교 승인한다. 그때도 도메인·DB 구현은 동일하다. |

각 채널은 서버가 이미 제공하는 기능만 노출한다. 아래 시퀀스의 S/DB에서 화면으로 향하는 응답 화살표는 전송 어댑터를 거친 응답을 줄여 표시했다. Flutter 표기는 현재 디버그 합성 연결을 뜻한다.

### 1. 운동 루틴 조회

~~~mermaid
sequenceDiagram
  actor U as 사용자
  participant C as 웹·Flutter·MCP
  participant A as 채널별 인증 어댑터
  participant S as NeonWorkoutService
  participant D as 계정별 저장소
  U->>C: 루틴 화면 열기
  C->>A: 웹/개발 tool 또는 MCP open_workout, get_routine
  A->>S: 검증한 actor로 open(), routine(id)
  S->>D: 해당 계정의 버전·기구·확정 이력 조회
  D-->>S: 현재 루틴과 최근 기록
  S-->>C: 오늘 목표·최근 일자·기구별 이력
~~~

예를 들어 합성 LEG에 최근 기록이 없으면 history는 null이다. M의 wire 계약에서 합성 스쿼트를 40/42.5/42.5kg으로 9/8/7회 저장하면 history.weight는 null, history.weights는 문자열 배열, history.reps는 정수 배열 [9, 8, 7]이다. 같은 요청에서 목표 반복은 문자열 배열 `["10", "9", "7"]`로 온다. 플랫폼이 이 값을 재계산하지 않도록 이 사례를 세 채널의 공통 기준으로 둔다.

### 2. 운동 기록 입력 및 초안 저장

~~~mermaid
sequenceDiagram
  participant C as 플랫폼 입력 화면
  participant A as 인증 어댑터
  participant S as 공통 초안 서비스
  participant D as 저장소
  C->>A: get_draft(id), save_draft(id,revision,data)
  A->>S: 동일 owner의 초안만 전달
  S->>D: revision 일치 확인 후 초안 쓰기
  alt 저장 성공 또는 동일 요청 재전송
    D-->>C: 서버 revision
  else 다른 편집과 충돌
    D-->>C: 기존 충돌 계약
    C->>A: 최신 초안 읽기, 현재 입력 보존
  end
~~~

### 3. 기록 검증 및 사용자 승인

~~~mermaid
sequenceDiagram
  actor U as 사용자
  participant C as 웹·Flutter·MCP UI
  participant S as 인증된 공통 서비스
  participant D as 저장소
  C->>S: prepare_save(payload)
  S->>D: 계정·기구·루틴 버전·관련 초안 검증, 확인 토큰
  S-->>C: prepared와 preview, 또는 기존 duplicate
  U->>C: 미리보기 확인 후 저장
  C->>S: commit_save(token)
  S->>D: 잠금 안에서 소유·TTL·현재 루틴 허용 종목·관련 초안 확인 후 쓰기
  D-->>C: verified / 이미 처리한 동일 결과
~~~

### 4. 운동 진행 상황 조회

~~~mermaid
sequenceDiagram
  participant C as 웹·Flutter·MCP
  participant A as 인증 어댑터
  participant S as 공통 서비스
  participant D as 기록 저장소
  C->>A: get_progress(exercise) 또는 slot_id와 equipment_id
  A->>S: progress(조회 조건)
  S->>D: owner와 기구가 일치하는 확정 이력
  S->>S: progress.analyze 동일 중량·목표 세트·기간
  S-->>C: 상태·표본·근거·차트 데이터
~~~

### 5. AI 루틴 점검 및 선택 적용

~~~mermaid
sequenceDiagram
  actor U as 사용자
  participant C as 웹·Flutter 점검 화면
  participant R as 인증된 RoutineReviewService
  participant G as Python과 LangGraph
  participant S as 공통 승인 서비스·DB
  C->>R: analyze(routine,profile)
  R->>G: owner별 기록과 현재 루틴 스냅샷
  G-->>C: 6축·보류 이유·후보·analysis_id
  U->>C: 변경할 항목 선택
  C->>R: preview(analysis_id,selected_ids,selection_revision)
  R->>S: 신규 시 지문/버전 확인, 선택한 변경만 제안
  S-->>C: 변경 전후와 proposal_token
  alt 명시적 승인
    C->>S: POST /api/agent/confirm
    S-->>C: 적용한 버전, 재승인 시 같은 결과
  else 취소
    C->>R: cancel(analysis_id,selection_revision)
    R-->>C: 해당 선택의 취소 또는 경합 결과
  end
~~~

## 단계와 승인 관문

각 단계는 독립 변경·증거 단위다. 본 G1에 대한 동의는 실제 외부 연결·병합·운영·삭제 승인으로 전파되지 않는다. H는 S에서 별도의 명세와 PR을 갖는다.

| 단계 | 진입 조건 | 범위·완료 기준 | 후속 필수 검증 | 실패 시 복구 | 승인 지점 |
|---|---|---|---|---|---|
| A 기준 확정 | 두 고정 main과 GitHub 접근 | 네 파일, SHA-256 대장, 책임·API·TC를 사용자와 합의. 하위 spec을 고정할 순서 결정 | TC-1, AC↔TC·스키마 및 경로 정합성 | 문서만 수정하고 재검토 | G1 아키텍처·단계·제외 범위 |
| B 하네스 부트스트랩 | A 승인 | B1 신뢰 기준과 Python 정책을 먼저 이식. B2 Dart/서브테스트 관찰과 모바일 CI의 증거 정책을 별도 PR에서 검증. 두 결과가 있어야 다중 플랫폼 GREEN 판정 가능 | TC-2/13/16, 알려진 실패 fixture와 독립 검사 | 부트스트랩이 자신을 승인하지 못하게 두고 정책 PR을 재검토 | 대상 정책·권한·하위 계약 핀·각 PR 병합 |
| C 공통 백엔드 통합 | B의 신뢰 기준·누적 기준 및 C 명세 승인 | 기존 위치에 S의 운영 코드·테스트를 추가, M의 안전 장치 병합. 동일 파일·수정 파일은 대장으로 추적. 신규 서비스는 격리 환경에서만 연결 | TC-3~6/8~13, 잠금·정규화·버전·모델 모의 검사 | 기존 S 배포 유지. 후보만 되돌리고 각 차이 재검증 | 통합 diff·의존성·M 중복 사본 제거 시점 |
| D 클라이언트 연결 | C 통합 후보 | Flutter debug·웹·MCP를 같은 서비스에 연결. 편집 추가 3도구는 dev 어댑터에 한정. 클라이언트 상태·기존 URL 유지 | TC-5~15. 동일/다른 합성 actor와 서버 read-back | 어댑터 변경 원복·입력/초안 보존 테스트 | 플랫폼 계약, 하위 구현·독립 리뷰 |
| E 계획·근거 이전 | A 대장 고정, C/D 상호 의존 fixture 먼저 제공 | S SHA·PR·테스트 원장과 계획 상태를 보존, M에서 작업별 링크를 재개 가능. 공용 문서는 양쪽에 역할별 유지 | TC-1/12/13/18, 경로·해시·개인정보 검토 | 원본 SHA 참조 복구, 논란 있는 자료는 링크 유지 | 전송할 합성 자료·정책/백로그 소유권 |
| F 전체 검증 | B~E 결과와 핀 확정 | 후보 HEAD에서 Python·Dart·기기·보안·회귀 전부 및 독립 리뷰. 미검증 필수 항목은 차단 | TC-2~16/18과 TC-17 격리 리허설. 양 플랫폼의 실제 실행 및 근거 | 발견 항목을 같은 ID로 재현·수정하고 영향 범위 전체 재실행 | P0/P1 해소·같은 최종 HEAD의 독립 리뷰/사용자 병합 |
| G 운영 전환 | F 종료, 실제 프로젝트/주소 소유와 원복 아티팩트 확인 | 기존 웹/MCP 주소·Clerk·DB와 동일한 배포 대상으로 M의 패키지를 전환. 모바일 공개 로그인·스토어는 별도 | TC-17/19, 승인된 무변경 상태 확인 | 미리 고정한 이전 배포·Git 연결로 원복, DB 되감기 없이 동일 확정·초안 확인 | **사용자의 별도 운영 변경 승인** |
| H S 정리 | G 관찰·롤백 가능성 확인, 사용자와 보존 기간 합의 | 원본을 고정 참조로 남기고 승인 목록만 정리. 다른 프로젝트 하네스/공용 문서·보안 검사 유지 | TC-20, S 영향 전체와 이전 SHA 찾기·revert 연습 | 정리 PR revert, 이력과 이전 배포 보존 | **삭제 경로별 별도 승인**, S 병합 승인 |

**G 운영 절차.** 전환 전 담당자와 이전·후보 배포 ID, 안정 도메인, Vercel Git 연결/Root Directory·install/build 설정, 보호 Preview, 방화벽·AI 플래그, Clerk issuer/JWKS·승인 origin·MCP resource/audience, DB 대상의 동일성만 비식별 체크리스트에 기록한다. 실제 값·인증정보는 기존 관리 시스템에 둔다. 같은 프로젝트와 기존 도메인을 유지할 수 있는지 먼저 확인한다. G 승인 전 운영 Git 연동의 자동 배포 트리거도 바꾸지 않는다. 동일 설정/스키마에서 읽기·쓰기 호환성을 합성 자료로 리허설하고, 구버전이 신버전에서 발급한 유효 토큰을 처리하는지 확인한다. 호환이 깨지면 전환을 보류하거나 유효 기한과 양방향 호환 절차를 재승인받는다. 소스 기준 변경을 DB 복사 또는 신규 issuer 발급과 결합하지 않는다.

**중단·롤백 기준.** /app·MCP discovery/연결 실패, 인증 경계 이상, 본인 초안·버전·기록 불일치, 중복 적용, 무단 외부 송신 또는 이전 배포 재지정 불가 중 하나라도 확인하면 중단한다. 승인받은 담당자가 이전 아티팩트로 트래픽을 되돌리고 추후 자동 배포의 소스 연결도 원복한다. 승인된 점검 계정/관측치로 재확인하고 원인을 기록한다. 롤백은 새로 저장된 기록을 지우지 않는다. 기능 추가, DB 스키마의 비호환 변경과 운영 DB를 테스트 대상으로 하는 검증은 분리한다. 원본을 지우기 전에 구 소스와 잠금 파일로 기존 빌드를 재현할 수 있어야 한다.

## 기존 검증에서 출발할 기준

| 출처 | 실제로 남은 증거 | 통합에서 다시 확인할 조건 |
|---|---|---|
| S의 운영 코드 | 루틴 점검 결함 수정 후 Workout 313개와 하위 테스트 135개 통과가 기록되어 있다. [#22 CI](https://github.com/hos0ek71/my_skills/actions/runs/47612288185) · [F-001~009 원장](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/tasks/evidence/wo-agent-01/PR22-ROUTINE-REVIEW-FIXES.md) | 같은 사례를 포함해 기존 24개 파일 전체를 격리 PostgreSQL·Chromium에서 재실행. 수치의 합만으로 회귀 보존을 판정하지 않는다. |
| 미병합 S #25 | 이 후보는 모바일 wire 계약이 추가되어 로컬 314개·하위 135개, 어댑터 10개, Flutter 24개라는 진행 기록이 있다. 별도 Workout/보안 CI 결과도 있다. [제품 검사](https://github.com/hos0ek71/my_skills/actions/runs/47622825189) | S main의 결과, #25 후보, 독립 저장소 M의 결과를 각각 보존. wire 테스트와 개발 어댑터 관련 유효 변경은 M 경로에서 확인한다. |
| S #25 하네스 | 로컬 verify-green은 pytest 자체 성공에도 unittest 하위 결과 수집이 불완전해 **INCOMPLETE**. 원격 Development harness는 현재 PR·소유자 계약 핀이 필요하여 **NEEDS_VERIFICATION**, 실행 증거 산출물 없음. [원격 관문](https://github.com/hos0ek71/my_skills/actions/runs/47622825195/job/145997520345) · [로컬 기록](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5bbc99f15dbf9e942d856201d38fa2f0c85367da/docs/PROGRESS.md) | TC-2·13에서 두 원인을 각각 재현한다. subtest가 정상·실패·누락된 fixture에서 관찰 결과와 전체 분모를 검증하고, M 소유자가 정확한 핀을 지정한 새 PR에서 원격 재생한다. |
| M 독립 커밋 a4d778b114caa091c46667a535ba3a170a53bbf0 | 새 복제에서 Flutter 분석 문제 0·단위/위젯 24개, Python 98개·하위 8개, Android debug APK 빌드·무결성·서명 검증. 별도 로컬 Chromium 통합에서 합성 기록 [13,12,11]을 재조회했다. [검증 기록](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5bbc99f15dbf9e942d856201d38fa2f0c85367da/docs/PROGRESS.md) | 통합 HEAD에서 유효한 기존 테스트와 wire 응답을 보존한다. 증거에는 원래 실행한 커밋/작업 트리와 환경을 붙인다. |
| 네이티브·원격 | S 후보 Android는 에뮬레이터 부팅·APK 설치 후 연결 종료, 원인 미확정. iOS 시뮬레이터 빌드 단계는 성공했으나 해당 job은 취소됐다. M #1의 원격 체크 및 M Actions 실행 이력은 조사 시 0건. M에는 수동 기기 workflow가 있다. [Android](https://github.com/hos0ek71/my_skills/actions/runs/47622825187/job/145997520110) · [iOS](https://github.com/hos0ek71/my_skills/actions/runs/47622825187/job/145997520318) · [M #1](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/1) | TC-14·15에서 각 빌드와 기기 테스트를 별도 판정한다. 독립 저장소 양쪽 기기의 E2E 및 실물 단말은 미검증이다. |

## B단계 · 하네스 신뢰와 다중 플랫폼 검증

**B1. 신뢰 기준 만들기.** M에는 승인 정책, 하네스 코드, 자동 PR 관문이 없다. S의 AGENTS·역할·요구사항·구조·결정·리뷰·테스트 정책, 작업 양식, 스키마·실행기와 보안 검사의 고정본을 대장에 따라 가져오고 Workout에 필요한 정책만 M에 맞춘다. S의 공통 지침과 타 프로젝트 프로필은 원래 저장소에서 계속 사용한다. [S 하네스 계약](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/dev-harness/README.md) · [S 작업 양식](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/tasks/TEMPLATE.md)

- S 실행기의 `review_gate.REPOSITORY`에는 원본 저장소가 고정되어 있고 `ci_plan`은 `pulls/23`의 병합 시각을 조회한다. workflow 이름·이벤트·허용 프로필 루트·Docker 입력·보안 검사 경로도 S에 맞춰져 있다. M의 신뢰된 저장소 ID·부트스트랩 PR·도입 시각·CI 경로·필수 job을 M용으로 고정한다. PR 작성자가 주는 환경변수로 신뢰 대상을 바꿀 수 없도록 한다.
- 최초 M에는 실행기가 없으므로 S의 고정 Git 객체·스키마·자가 테스트·정책 해시와 도입 diff를 별도 체크아웃에서 대조한다. HEAD 실행 결과에는 부트스트랩임을 표시한다. 독립 검토자가 정상/누락/위조 증거 사례를 재생해 어떤 정책과 체크를 신뢰할지 확인하고, 소유자가 해당 도입 SHA와 병합을 승인한 뒤에만 다음 PR의 기준으로 쓴다. S #23의 예외를 M의 일반 PR에 적용하지 않는다.
- 이후 소유자 핀 `dh-spec-v1 <task> <spec SHA> <tests SHA>`, 승인 base·spec·테스트 전용 커밋·후보 HEAD의 조상 관계와 diff를 확인한다. 신뢰된 통합 base의 실행기로 테스트를 재생한다. 새 동작은 같은 입력·고정 assertion에서 의도한 RED 후 GREEN, 기존 동작은 BASELINE_PASS 후 GREEN이다. 수집 실패·의존성 오류는 RED 증거에서 제외한다.
- GitHub API에서 저장소·PR·리뷰 권한·reviewed commit·workflow 경로/이벤트, 현재 base/head, 시험 merge의 두 부모, 정확한 run ID·attempt·job ID/결론과 산출물 SHA-256을 확인한다. 로컬 독립 재생 결과와 실제 산출물의 checkout SHA·케이스 목록·관찰·종료 코드를 대조한다. 만료/부족한 자료는 NEEDS_VERIFICATION, 누락/충돌·실패는 해당 관문 비통과로 분류한다.
- P0/P1은 finding ID·재현 사례·해결 SHA를 추적하며 재검증 후에 닫는다. P2/P3는 별도 원장에 둔다. 같은 GitHub 계정으로 작업한 경우 독립 세션 여부는 사람이 확인한다. 후보가 수정한 workflow/검사 정책은 별도 정책 리뷰를 거친다. 자동 판정으로 사용자 병합 승인을 대체하지 않는다.

B1 시점에는 M에 `workout-mcp/tests`가 없다. B1의 완료 조건은 S/M의 고정 기준에서 각각 독립 수집한 회귀 목록과 검증기 자체의 부트스트랩 증거다. B에서 S의 잠금·테스트가 필요한 fixture는 고정 S 스냅샷을 준비해 격리 실행하며 C에서 대상 경로가 생기면 M HEAD 전수 실행으로 연결한다. 빈 프로필을 자동 PASS 처리하거나 B1을 제품 통합 완료로 기록하지 않는다.

**B2. Flutter와 하위 테스트를 검증할 러너.** 기존 schema v1의 `workout`은 pytest 프로필이고 `documents`는 diff 검사다. Dart, 기기 실행, 운영 확인을 이름만 바꾼 pytest로 등록할 수 없다. B2에서 증거 형식·TC 매핑·위협 경계·운영 수동 관문의 처리 방법을 먼저 승인하고, 실제 새 러너와 실패 fixture가 검증된 이후 해당 계약을 고정한다. 수동 운영 승인은 별도 서명/승인 기록으로 유지한다.

| 실행 종류 | 수집·오류 판정 | 이전 및 이후 비교 |
|---|---|---|
| Python·unittest subtests | 양 기준에서 모듈·파라미터·nodeid를 수집. setup/call/teardown과 하위 사례 ID·상태, JUnit·프로세스 결과를 비교. 하위 하나의 실패·누락을 포함한 통제 fixture로 거짓 GREEN을 검출한다. | S의 고정 24파일 전체, M의 9파일 및 dev/tests를 출발점으로 삼는다. 같은 테스트의 중복 사본만 하나로 합치고 누적 재현은 계속 실행한다. |
| Dart 단위·위젯 | 고정 SDK에서 실제 `flutter test --machine` 실행. 파일·그룹·전체 사례명과 variant를 승인된 키로 매핑하고 suite/testStart/testDone·종료 및 실패/skip을 직접 관찰한다. 빈 수집·필수 누락·중복 식별·불완전 실행·재사용 로그는 차단한다. | M의 test/ 6파일 기준 목록과 HEAD 전수 비교. 새/변경 사례는 하위 명세에 등록. 교체는 구 ID→신 ID·입력·assertion·부작용·독립 동등성 승인 후 허용한다. |
| 실제 플랫폼 실행 | Android emulator 또는 iOS simulator가 같은 후보 Flutter 앱으로 해당 합성 서버에 연결한 뒤 기록 승인·read-back까지 완료한다. 증거에 플랫폼·OS·장치 종류·SDK·테스트 ID·종료 코드와 서버 결과를 남긴다. 한쪽 기기 결과로 다른 쪽을 채울 수 없다. | 단위 테스트·브라우저·단순 빌드와 별개 결과. 하드웨어 단말이 필요한 출시 검증에서는 실물 종류를 별도 기록하며 현재 수집된 증거는 없다. |
| 실행 격리 | 신뢰된 base/핀으로 SDK·이미지·잠금을 준비하고, 후보 검증은 비밀 없는 일회용 실행기에서 한다. Python은 기존 오프라인 격리와 Chromium을 유지한다. 네이티브 job은 테스트 프로세스와 로컬 합성 서버에 필요한 연결만 허용하는 검증 환경을 사용한다. | 기존 S 하네스용 일회용 loopback TCP PostgreSQL과 M dev 전용 Unix 소켓 PG는 별도 fixture. 두 DSN 허용 범위를 합치지 않는다. 기기·무료 러너 부족은 미실행으로 남긴다. |

## F단계 · 실행 명령과 판정

아래는 승인 후 실행할 절차다. 이번 G1에서 제품·기기 테스트와 CI를 새로 실행한 결과는 없다. 실패·필수 skip·미수집·미실행·접근 불가를 각각 기록하고 필수 항목이 비어 있으면 F를 완료 처리하지 않는다.

| 대상 | 실행 명령·조건과 관찰 |
|---|---|
| Python 전체 | `cd workout-mcp && python -m pytest -q tests`. 일회용 PostgreSQL/Chromium에서 웹 브라우저, MCP 도구 메타데이터·권한, 초안/승인·계정 간 DB 부작용, 기존 진행·기구·채팅·점검·F-001~007 전수 실행. `docs/tasks/evidence/wo-agent-01/test_b3_2_evaluator.py`·`test_b3_diagnostic.py`·`test_probe.py`의 격리 오프라인 평가기 회귀도 명시적으로 실행한다. 별도로 M 루트 `python -m dev.test_suite`의 dev 어댑터·wire 범위와 합성 서버 수명/격리를 유지한다. |
| 의존성·보안 | 환경별 해시 잠금으로 새로 설치·지원 버전 import·`python -m pip check`. M에 승인 이식한 `./scripts/security-check.sh`, `python -m unittest discover -s security`, `git diff --check`, base의 스캐너·규칙·잠금 감사. 예시 파일에도 실값이 없는지 검사. H에서는 S의 기존 경로와 타 프로젝트 CI까지 재검증한다. |
| Flutter 루트 | `flutter pub get --enforce-lockfile`, `flutter analyze --no-pub`, `flutter test --no-pub --machine`. 날짜·미측정·단위·기구, 320/375px 화면, 승인·충돌·응답 유실 후 상태, 기존 사이드이펙트를 확인한다. |
| 빌드 | Android는 `flutter build apk --debug --no-pub` 후 APK 무결성·서명·package/activity 확인. iOS는 고정 macOS·Xcode에서 `flutter build ios --simulator --debug --no-codesign`과 생성 번들 확인. 기존 Android JDK 21/API 36, iOS 최소 버전·bundle ID, debug 전용 네트워크 설정과 Flutter 핀을 보존한다. |
| 두 기기 | 각 플랫폼에서 합성 서버 기동→기기에서 상태 확인→`flutter test integration_test/workout_flow_test.dart -d <device-id>`→Python에서 결과 재조회. Android의 로컬 호스트 연결/로그, iOS simulator 네트워크·테스트 종료를 각각 수집한다. 정상 종료·서버 확인을 함께 요구한다. |
| 자동 CI | M의 현재 workflow_dispatch를 수동 재현 경로로 유지하고, B에서 PR 자동 검증을 추가 설계한다. 잠금 설치·하네스, 보안·Python/브라우저, Flutter 분석/위젯, 플랫폼 빌드·기기 결과를 분리해 동일 HEAD 및 최신 통합 base에 연결한다. macOS/KVM·무료 할당량이 부족하면 승인된 격리 러너에서 신원/커밋을 확인할 수 있는 실행을 마련하거나 F를 보류한다. 수동 스크린샷이나 이전 PR 녹색 체크만으로 통과시키지 않는다. |

## E단계 · AI 기능과 후속 작업 원장

M의 BACKLOG에는 원래 ID·S 명세 SHA·PR·마지막 확인 근거·상태·후속 결정과 미검증 환경을 함께 남긴다. S의 BACKLOG는 IDEA-004를 IN_REVIEW로 표시하지만 #22는 이미 병합되었다. 구현 완료와 남은 평가를 두 줄로 나눠 이 차이를 보존한다. [S BACKLOG](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/BACKLOG.md)

| 기능 | 확인한 상태 및 이전할 근거 | 다음 단계와 승인 경계 |
|---|---|---|
| 개인 채팅 A1/A2/B1 | [#11](https://github.com/hos0ek71/my_skills/pull/11) 도구·승인, [#13](https://github.com/hos0ek71/my_skills/pull/13) 채팅 UI, [#15](https://github.com/hos0ek71/my_skills/pull/15) 클라우드 연동 병합. 채팅 API·서버 소유 5개 도구·인증을 한 벌로 이전. | 지원되는 공개 문구·제한 인자와 요청당 최대 1회/재시도 없음 계약 유지. M의 FixturePlanner는 합성 테스트용으로만 보존. |
| 채팅 B2·B3-1·B3-2 | [#16](https://github.com/hos0ek71/my_skills/pull/16) Preview 명확 42/48, 목표 44/48 미달. [#17](https://github.com/hos0ek71/my_skills/pull/17) 실패 진단 실측 84회. [#18](https://github.com/hos0ek71/my_skills/pull/18)·[#19](https://github.com/hos0ek71/my_skills/pull/19) 도구 구조 실험 141+192=333회, D 미채택. 기본 A(open_workout, list_routines, get_routine, get_progress, propose_routine_change)와 Python 공통 검증 유지. | 합성 cases·holdout, 평가기·manifest·실패 자료를 목적별 이전/고정 참조한다. 이미 완료한 실험을 다시 실행하지 않는다. |
| IDEA-002 · B3-3/4 | [#20](https://github.com/hos0ek71/my_skills/pull/20) 및 [B3-3 설계](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/tasks/workout-agent-hybrid-routing.md). BACKLOG의 DESIGNING. Python 직접/제한 도구/전체 도구/확인 분기는 미승인. B3-4 Preview 재평가도 미완료. | 두 작업을 독립 후보로 유지. 후보/직접 경로 평가·개인정보 경계, B2 성능/안전 기준과 격리 Preview를 별도로 승인. |
| IDEA-004 · 버튼형 루틴 종합 점검 | [#21](https://github.com/hos0ek71/my_skills/pull/21) 제안, [#22](https://github.com/hos0ek71/my_skills/pull/22) B안 구현 병합. 기존 승인 명세 `13a258adfaf4089c09f793d28844fdff14422afe`. 종목 구성·볼륨·빈도·과부하·운동 목표·균형을 Python/LangGraph로 분석. 사용자가 선택한 세트·반복 범위·계획 휴식·같은 루틴 순서만 미리보기 후 적용. | F-001~007 회귀를 전체 보존. 합성 LangChain/Gemma 경로와 오류 대역은 구현되어 있으나 실제 추천 품질·비용 및 보호 Preview는 미검증. [루틴 점검 명세](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/tasks/workout-routine-review.md) |
| F-008·F-009 (P2 OPEN) | 70일 전 단위 없는 기록으로 최근 같은 단위 6회에 대한 후보가 사라지는 사례, 여섯 축을 종합 추천 정책에 충분히 사용하는지에 대한 과제. [결함별 근거](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/tasks/evidence/wo-agent-01/PR22-ROUTINE-REVIEW-FIXES.md) | 현행 판단을 합성 회귀로 보호하고 정책 변경은 별도 설계·승인. 이전 완료를 위한 추가 추천 정책으로 만들지 않는다. |
| 운동과학 근거·운동 목표·Gemma 비교 | 사용자 제안에 따른 **후속 설계 항목**. 이번에 고정한 S/M에서 별도 승인된 운동과학 정책·실제 추천 평가 성적은 확인되지 않았다. | 인구집단·근거 출처/수준·적용 조건·금기·불충분 판단, 표본/기구/목표 일치와 사용자 선택을 정의. 같은 합성 시나리오에서 Python 기준선과 Gemma 추가안의 정확성·근거 충실도·유용성·안전·지연·비용을 비교하도록 별도 설계한다. 실제 개인 기록·목표·파생 통계·외부 tracing 전송은 미승인. |
| IDEA-003와 기타 버튼 | [프리셋](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/proposals/workout-routine-presets.md) DEFERRED. [기능 내장형 제안](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/proposals/workout-embedded-ai-agents.md)의 오늘 운동 추천·종목별 다음 목표·운동 종료 후 평가·주간 분석/일정 추천은 후속 후보. | 프리셋의 루틴 ID·버전/초안/기록 보존, 각 버튼의 위치·목적·개인정보·승인 범위를 독립 결정. 사용자에게 보이는 버튼과 운영 적용은 별도 작업이다. |

## 완료 기준과 테스트 계약

적용할 원본 계약은 INV-01~06, WO-01~03, SE-01~02 및 기술 결정 중 Workout·보안·공통 개발 절차다. 이번 작업에서 승인할 G1 산출물은 기준 두 개, 파일별 이전 대장, API·검증·복구 설계와 AC/TC 초안이다. 다음 표는 **향후 단계별 인수 조건**이다. AC-9/10은 각각 G/H를 별도 승인해 착수할 때 적용한다. 배포나 삭제를 수행해야 A~F의 구현 PR을 닫을 수 있다는 의미는 없다. [원본 요구사항](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/REQUIREMENTS.md) · [원본 테스트 정책](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/TEST_POLICY.md)

| AC | 관찰 가능한 완료 조건 | 필수 TC |
|---|---|---|
| AC-1 | 양 저장소의 불변 기준·파일 지문·이력·이전/참조 처리와 승인 경계를 재현할 수 있다. | TC-1 |
| AC-2 | 대상 저장소가 신뢰된 정책·러너·승인 핀과 Python/Dart 실제 실행 증거로 누적 테스트 누락을 검출한다. | TC-2, TC-13, TC-16 |
| AC-3 | 운영과 합성 어댑터가 단일 Workout 도메인 코드와 호환 가능한 잠금 파일을 사용한다. | TC-3, TC-4 |
| AC-4 | 합성 계정·고정 채팅 플래너·임시 DB가 개발 경계에 머물고 실제 세션·OAuth 사용자와 저장소가 격리된다. | TC-5, TC-6, TC-15 |
| AC-5 | 웹·모바일·MCP의 루틴 조회·오늘 목표·초안·기록 승인·복원 계약과 계정별 데이터가 보존된다. | TC-6, TC-7, TC-8, TC-9, TC-10, TC-15 |
| AC-6 | 기구별 진행, 여섯 축 분석, 선택 반영, 기존 채팅 및 개인정보 정책이 보존된다. | TC-10, TC-11, TC-12 |
| AC-7 | 두 저장소의 기존 회귀 및 Android/iOS 빌드·기기 검증이 동일 후보 SHA에서 재현되고 실제 CI와 연결된다. | TC-2, TC-4, TC-13, TC-14, TC-15, TC-16 |
| AC-8 | 프로젝트 문서·승인과 AI 실험 근거·미승인 계획·미해결 결함을 원래 출처와 상태로 추적한다. | TC-1, TC-18 |
| AC-9 | 운영 주소·인증·DB 계약의 가역적 전환은 독립 리뷰와 별도 승인 뒤에만 가능하다. | TC-17, TC-19 |
| AC-10 | 원본 정리는 롤백 가능 기간·승인·타 프로젝트 회귀 검증 뒤 독립적으로 수행한다. | TC-20 |

| TC | 단계 | 실행 위치 또는 증거 후보 | 합격 시 관찰할 결과 | G1 매핑 |
|---|---|---|---|---|
| TC-1 | A/E | 두 고정 Git tree·대장 및 문서 검사 | 워크아웃 모듈·테스트·증거·공통 참조 누락 0, 변경 8개 Python 모듈 처리 결정 추적 | 후속 매핑 필요 |
| TC-2 | B1 | dev-harness/tests 정책·핀/관찰 fixture | 정상 핀만 검토 가능, 누락/불일치/열린 P1은 차단 또는 NEEDS_VERIFICATION | 후속 매핑 필요 |
| TC-3 | C/D | 합성 어댑터·플랫폼 서비스 동등성 | 같은 정책 버전·이력의 수치/근거 일치, 동일 도메인 파일 한 벌, 별도 계산기 0 | 후속 매핑 필요 |
| TC-4 | C | 잠금 설치와 import·환경별 CI | 모드별 해시 해결, 운영에서 웹/MCP/합성평가 import 가능, dev 서버 작동, 구성 간 의존성 충돌 0 | 후속 매핑 필요 |
| TC-5 | C/D | dev/tests/test_adapter.py·격리용 DB·배포 패키지 검사 | dev는 지정한 자체 소켓만 연결, 실패 시 외부 fallback 0, 운영에 /dev/status와 합성 actor 없음 | 후속 매핑 필요 |
| TC-6 | C/D | pytest 기존 일부 + HTTP/DB 다계정 | 정상 채널만 본인 행 접근, 잘못된 채널/타인 토큰 차단, 공개 웹 허용 도구 확대 0 | S의 기존 함수 일부만 연결 |
| TC-7 | D | dev/tests/test_wire_contract.py·기존 UI/MCP | 휴식 종목 0개, 미기록은 null, 확정 reps는 정수, 입력·목표의 기존 표시 타입 일치 | 후속 매핑 필요 |
| TC-8 | C/D | pytest 기존 일부 + PostgreSQL·기구 초안 | A는 v1, 동일 재전송 v1, B 충돌로 A의 초안·기구별 입력 보존 | S의 기존 함수 일부만 연결 |
| TC-9 | C/D | pytest 기존 일부 + PostgreSQL·UI read-back | prepared까지 확정 0, 승인 후 verified, 중복 증가 0, 만료·다른 owner 차단 | S의 기존 함수 일부만 연결 |
| TC-10 | C/D | pytest 기존 일부 + review HTTP·경합·복원 | 복원은 이력을 보존해 새 버전으로 반영. 점검에서는 올바른 선택 1회만 v1, stale 차단, 이전 취소에 타 제안 결과 반환 0 | S의 기존 함수 일부만 연결 |
| TC-11 | C/D | pytest 기존 일부 + 모바일 표시 | 비교창·분모·표시 일치, 1/3 충분, 세션과 실제 운동일 분리, 혼합 기구에 근거 없는 변경 없음 | S의 기존 함수 일부만 연결 |
| TC-12 | C/D | pytest 기존 일부 + 합성 모델·채팅 HTTP | 개인 점검·비공개 입력 외부 전송 0, 정상 모델 경로 규정 횟수, 실패시 신규 실행/적용 0 | S의 기존 함수 일부만 연결 |
| TC-13 | B2/F | pytest 관찰기·unittest subtest·두 기준 수집 | 필수 스킵/누락/빈 수집/불완전 subtest는 비통과, 동등성을 승인한 대체만 허용 | 후속 매핑 필요 |
| TC-14 | D/F | Dart test/·Python UI/MCP·플랫폼 빌드 | 분석 오류·필수 실패/스킵 0, 빌드 각각 성공, 화면 회귀·MCP 메타데이터 유지 | 후속 매핑 필요 |
| TC-15 | D/F | integration_test/workout_flow_test.dart 양 기기 독립 실행 | 두 플랫폼에서 실제 실행 종료 0, 동일 확정 데이터. 빌드만 성공 또는 연결 중단은 미완료 | 후속 매핑 필요 |
| TC-16 | B/F | 보안 검사·Actions 메타데이터와 Dart 증거 러너 | 기본 감사 성공, 거짓/누락/스킵/중복 증거 차단. 신규 Flutter 필수 검사는 신뢰된 프로필에서만 수용 | 후속 매핑 필요 |
| TC-17 | F/G | 격리된 전환·롤백 리허설 기록 | 주소/issuer/resource/토큰·버전·초안 연속성 보존, 장애시 이전 아티팩트 복구 가능 | 후속 매핑 필요 |
| TC-18 | E | S/M 문서·합성 코퍼스 및 BACKLOG 대조 | 병합·승인 대기·실험/기기 미검증 분리, 계획과 과거 실패 누락 0 | 후속 매핑 필요 |
| TC-19 | G | 운영 승인 원장·전환/원복 증거 | 승인 전 변경 0, 전환시 장애 임계 조건과 롤백 담당·경로 기록 | 후속 매핑 필요 |
| TC-20 | H | S 정리 목록·공용 하네스·타 프로젝트 CI | 원본 정리 승인 전 파일 제거 0, 타 프로젝트 필수 테스트 누락 0, revert로 복원 가능 | 후속 매핑 필요 |

각 TC의 사전조건, 입력, 실행, 응답·DB 부작용, 필수 여부, 테스트 유형 및 RED/기준 동작의 기대값은 [기계 판독 계약](workout-consolidation.tests.json)에 있다. 모든 TC의 현재 실행 상태는 **G1 미실행**이다. 과거 PASS와 위 표의 G1 매핑은 새 승인 기준의 PASS로 승계되지 않는다.

| 테스트 정책 범주 | 적용 이유 | 연결된 필수 TC |
|---|---|---|
| normal | 적용 · 세 플랫폼의 조회·저장·승인 경로 | TC-1, TC-3, TC-7, TC-14, TC-15 |
| boundary | 적용 · 날짜·비교 표본·기한·화면 크기 경계 | TC-7, TC-9, TC-11 |
| data_quality | 적용 · 미기재 값, 서로 다른 기구, 불완전한 기록 | TC-7, TC-11, TC-18 |
| invalid_input | 적용 · 허용 목록·버전·잘못된 요청·검증 입력 | TC-2, TC-6, TC-12, TC-16 |
| authorization | 적용 · issuer+subject 및 토큰 목적·기능 활성 상태 | TC-2, TC-5, TC-6, TC-10, TC-16, TC-19, TC-20 |
| state_transition | 적용 · 초안→미리보기→승인·취소·복원 | TC-8, TC-10, TC-15, TC-19 |
| idempotency | 적용 · 응답 유실 뒤 동일 저장·적용 재전송 | TC-8, TC-9 |
| concurrency | 적용 · 같은 revision, 동시에 승인·취소 | TC-8, TC-10 |
| failure_recovery | 적용 · 모델/DB·CI 장애, 전환·복구 | TC-9, TC-12, TC-13, TC-17, TC-19 |
| feature_isolation | 적용 · 개발·운영/웹·MCP·모바일/기능 경계 | TC-3, TC-5, TC-6, TC-12, TC-20 |
| regression | 적용 · 양쪽 회귀·누적 finding·분모 보존 | TC-1, TC-2, TC-3, TC-4, TC-11, TC-13, TC-14, TC-16, TC-18, TC-20 |
| external_services | 적용 · Clerk·Vercel·GitHub·모델 경계를 모의/메타데이터로 검증, 실제 변경은 별도 승인 | TC-4, TC-5, TC-12, TC-15, TC-17 |

### 실행 가능한 계약으로 전환하는 방법

- [bindings 초안](workout-consolidation.bindings.json)은 S의 실제 pytest 함수 10개를 6개 TC에만 연결했다. 이들은 **기존 일부 입력·assertion의 출처**이고 M의 현재 실행 매핑은 아니다. 예컨대 TC-8의 기존 SQLite 초안 노드는 PostgreSQL의 소유권·재전송·기구 보존까지 단독 입증하지 않는다. M의 동일한 이름이나 수동 체크를 실행 증거로 등록하지 않았다.
- 남은 14개 TC 및 이미 부분 연결된 6개의 관찰 공백은 B 단계가 끝난 뒤 각 하위 작업의 테스트 계약에서 완성한다. 기기/수동/문서 검증을 위한 실행기·승인 경계가 마련되기 전에는 v1의 필수 pytest 매핑이 완성될 수 없다. 현재 `tests.json`은 S 스키마 v1과 필드·참조를 맞춘 **설계 계약**, `bindings.json`은 `check_bindings`의 전체 필수 매핑 검사에서 거절되어야 하는 초안이다. 전체 gate 승인·실행은 대기 상태다.
- B1(Workout 하네스 도입), B2(Dart/하위 사례 검증기), C, D, E, F, G, H에는 각각 당시 base와 승인 spec SHA를 고정하는 하위 작업을 권장한다. B1은 독립 부트스트랩 절차, B2는 B1의 신뢰 정책으로 후보 러너를 검증한다. B2가 승인되기 전 Dart 결과를 하네스 GREEN으로 승격하지 않는다. future mapping과 기존 이식 대상은 계속 구분한다.
- 하위 단계별 승인 전, 담당자가 기대값을 바꾸지 않고 실제 테스트 경로·정확한 케이스명·입력·기대 assertion을 고정한다. 신규 제품 동작은 테스트 먼저 작성하고 고정 테스트 전용 SHA에서 의도한 실패를 확인한 뒤 구현한다. `baseline_protection`은 앞으로 관찰해야 할 기준이다. 전제 없는 baseline, 로컬/CI 결과 불일치, 필수 테스트 skip은 원인과 미검증 상태를 남긴다. 승인 계약 변경은 이유와 전후 SHA, 독립 검토와 사용자 결정을 기록한다.
- 대장의 각 기존 테스트는 원본/대상 경로와 검증 범위를 연결한다. G1에서 삭제·대체로 승인된 회귀 사례는 0개이며 `replacements`는 비어 있다. 이관 중 pytest nodeid가 바뀌면 각 파라미터·하위 사례를 확인한 뒤 이전 ID와 검증된 새 ID, 동등성 근거를 승인 계약에 기록한다. 문서 diff 검사만으로 행동 assertion이 통과할 수 없다.

## G1 자체 검토 기록

두 GitHub main은 최초 제시한 SHA와 일치했다. 대장의 S Workout 파일 72개와 M 추적 파일 129개를 다시 열거하고 양쪽 Python 사본의 SHA-256을 재대조했다. 5개 시퀀스, A~H 단계, 10개 AC·20개 TC·12개 범주와 연결된 테스트 기대값을 Markdown/JSON 간 대조했다. S 고정본의 `check_manifest`를 실제 실행해 통과를 확인했다. 부분 bindings에 대한 같은 고정본의 `check_bindings` 실행 결과는 설계대로 `missing or unknown case bindings`였다. 연결한 10개 함수는 S 소스에서 선언을 직접 확인했다. 이 확인은 pytest 수집이나 실행 결과가 아니다. 상대 파일 링크·고정 GitHub 파일 경로와 네 산출물의 공백도 확인했다.

## 미결정 사항과 책임

설계 담당자는 GitHub의 고정 근거로 구조와 AC/TC를 작성하고, Codex CLI는 승인된 하위 작업만 테스트 우선으로 구현한다. 구현 세션의 자체 리뷰와 별도 세션의 독립 리뷰를 구분하며 최종 병합·운영·원본 제거는 사용자가 결정한다.

| 결정 시점 | 사용자에게 필요한 결정 | 확인에 쓸 자료 |
|---|---|---|
| 지금 G1 | M을 목표 SSOT로 지정하고 Flutter 루트와 기존 서버 패키지를 유지하는 구조, B 선행, S/M 간 계약, A~H의 분리 승인에 동의할지 | 이 명세·대장의 양방향 diff·테스트 계약. 적용 대상 브랜치는 M의 main을 기준으로 한 향후 작업 브랜치이며 이름과 승인 SHA는 미정 |
| B 착수·병합 전 | M 신뢰 정책 및 독립 검토자·핀 지정 책임, 비용 없는 플랫폼 러너, 미검증 결과 처리 기준 | B1/B2 하위 명세, PR 정책 diff·재생 가능한 정상/실패 증거. 자동화가 없는 시점은 수동 독립 확인 |
| C~F | 모드별 잠금·fixture 경로·합성 어댑터 경계, 기존 M 부분 사본 정리 시점, 승인 가능한 테스트 대체와 기기 검증 | 같은 합성 입력의 구/신 결과·앱 HTTP/DB 상태·해시·원격 CI. P0/P1과 미충족 요구 해소 후 개별 병합 승인 |
| G | 기존 프로젝트/도메인 재사용 방식, 운영 변경 담당·승인 시각과 관찰 기간, 구 배포 보존·롤백 가능 여부 | 현재 배포·Clerk/Neon·권한의 비식별 확인, 격리 리허설, go/no-go 및 되돌릴 담당자. 모바일 공개 인증·스토어 출시는 이 결정과 별개 |
| H | 원본 경로별 제거 여부·일자 및 공통 파일 소유권 | 보존 기간 만료·롤백 가능성·타 프로젝트 전체 검사·원본 고정 링크. S 유지 또는 일부만 정리하는 선택 가능 |

**주요 위험과 의존성.** 서로 다른 버전의 도메인이 살아남으면 세 화면의 추천이 달라진다(TC-3). 개발 소켓 제약이나 토큰 발급 채널을 합치면 실제 데이터가 노출될 수 있다(TC-5/6/10). 배포 Root Directory·웹 자원·MCP resource 또는 issuer 변경은 기존 로그인·토큰을 끊을 수 있다(TC-14/17). 증거 파일만 링크로 남겨 오프라인 pytest 의존성을 깨뜨리는 경우 TC-1/12/13에서 즉시 확인한다. 동일 SDK/잠금으로 빌드할 수 없는 러너와 기기 연결 장애는 TC-14/15의 미완료로 남긴다. 각 단계는 문제가 발생한 경로로만 범위를 한정해 재검증한다.

**범위 밖.** 신규 로그인/회원가입, Clerk 교체·공개 모바일 인증 확정, 신규 DB·영구 로컬 저장 선정, 실제 데이터 이관·운영 DB 변경, 신규 추천·Gemma 실호출·개인 지표 외부 전송, 유료 서비스와 앱 서명·스토어 출시, 저장소 공개, Vercel 운영 배포, 기존 코드 제거·main 병합은 이번 G1에서 수행할 수 없다. 정책 소유자와 저장소 주소는 코드에서 확인했고 운영 자격·환경변수의 실제 값은 열람하지 않았다.

**승인 기록.** 현 상태는 G1 설계 초안 제출이다. 사용자 G1 승인 및 확정 SHA, 테스트 전용 커밋, 구현 HEAD, CI 실행, 독립 리뷰, 운영 전환·정리 승인은 아직 없다.
