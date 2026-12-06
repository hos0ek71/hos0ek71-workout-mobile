# WO-CONSOLIDATE-01 · Workout 통합 실행 명세

**한 번의 사용자 승인으로 격리 개발부터 최종 통합 PR 제출까지 진행한다.** 대상은 기존 Draft PR #2와 같은 브랜치다. 승인은 아래 명세 SHA와 직후 테스트 전용 SHA를 묶어서 받는다. 진행 중에는 같은 PR에 검증된 커밋과 증거를 쌓고, 전체 자체 리뷰와 결함 수정 뒤 최종 HEAD에서 독립 리뷰를 요청한다.

## 기준·지침·적용 범위

| 대상 | 확정 기준 |
|---|---|
| 소스 S | [hos0ek71/my_skills, e234ddcead98c3fa4c068074f992e6ccf3b6d2e9](https://github.com/hos0ek71/my_skills/tree/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9). 원본 코드·기존 정책·이력의 읽기 기준 |
| 대상 M | [hos0ek71/hos0ek71-workout-mobile, 5bbc99f15dbf9e942d856201d38fa2f0c85367da](https://github.com/hos0ek71/hos0ek71-workout-mobile/tree/5bbc99f15dbf9e942d856201d38fa2f0c85367da). PR #2 → main, 브랜치 design/wo-consolidate-01. 조사 기준 이후 두 main의 변경 0건 |
| 기존 G1 | [설계 커밋 d37d1344](https://github.com/hos0ek71/hos0ek71-workout-mobile/tree/d37d1344df6dde02a648cf3d03452b795f245a1b/docs/tasks). 대상에 열린 PR은 이 통합 PR이다. 이전 G1의 단계별 승인 순서는 이번 일괄 실행 절차로 대체한다. |
| 조회한 공통 지침 | S AGENTS.md, docs/AGENT_ROLES.md·REQUIREMENTS.md·ARCHITECTURE.md·DECISIONS.md·REVIEW_POLICY.md·TEST_POLICY.md, docs/tasks/TEMPLATE.md, BACKLOG.md, dev-harness/README.md, workout-mcp/README.md, DH-01 명세·실행 계약과 루틴 점검 명세. M의 README·PORTING·PROGRESS, 적용할 추가 AGENTS/SKILL 없음. |
| 근거 | [파일별 이전 대장](evidence/wo-consolidate-01/MIGRATION-INVENTORY.md), [원본 하네스](https://github.com/hos0ek71/my_skills/tree/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/dev-harness), [M 기기 검증 기록](../PROGRESS.md). S 28개 Python 모듈 중 M과 동일 12, 차이 8, S 단독 8. |
| 승인 제외 | 신규 로그인·인증 정책, 운영 DB 선정·교체·변경, 실제 사용자 데이터 이전, 신규 AI·실제 Gemma 호출, 유료 서비스, 운영 서버 전환·Vercel 배포, 원본 S 삭제, main 병합, 스토어 출시. 실제 운영 설정·기기 가용량은 미확인. |

### 승인 범위와 재개 절차

1. PR 소유자가 GitHub PR #2에 **독립된 한 줄 댓글** `dh-spec-v1 workout-consolidation <spec SHA> <tests SHA>`를 남긴다. 실제 SHA와 링크는 PR 본문의 인수인계 표에 기록한다. 이 한 건이 통합 구현 승인 및 CI 입력 고정이다. 사용자 메시지의 포괄적인 방향 지시, 구현 계정이 대신 남긴 댓글, 후보 코드는 소유자 승인 증거가 될 수 없다.
2. 시작·재개 시 원격 base/head, 소유자가 남긴 댓글 원문/ID/author_association, 두 Git 객체의 부모 관계, 세 승인 파일과 아래 추가 관문 목록의 해시를 대조한다. 명세→테스트 전용→구현 순서를 보존한다. 재개 시 같은 승인과 핀이 유효하면 다시 묻지 않는다.
3. 개발 도중 발견한 버그는 고정 테스트를 유지하고 별도 회귀 파일에 실패 재현→수정→재검증을 기록한다. 승인된 기대값을 낮추거나 누적 필수 사례를 제거할 권한을 포함하지 않는다. 승인 제외 작업 또는 실질적인 계약 변경이 필요할 때만 해당 경로를 보류하고 가능한 다른 작업을 계속한다.
4. [진행 원장](evidence/wo-consolidate-01/PROGRESS.md)에 단계·변경 파일·검증한 SHA·명령/분모/결과·열린 결함·다음 작업을 누적한다. 자기 SHA는 해당 커밋 뒤의 증거 커밋 또는 PR 본문에서 기록한다. 재개자는 마지막 체크포인트를 fetch하고 작업 트리와 비교한다. 원격 PR 본문에 검증 HEAD와 증거 커밋을 구별한다.

## 실행 순서

| 순서 | 범위 | 자체 검증과 복구 |
|---|---|---|
| 1 | 원본 정책·스키마·기존 회귀 기준을 고정하고 Python/Flutter 잠금·합성 DB·Chromium 환경을 준비 | 양 기준에서 원래 테스트를 수집/실행해 분모를 보관. 환경 문제는 개별 관문에 남긴다. 기본 개발 환경이 준비되면 2번에 진입한다. |
| 2 | 운영용 workout-mcp를 M에 통합하고 M의 8개 차이를 기능별로 반영. 일회용 DB/fixture 경계는 dev/에 둔다 | 고정 테스트, 구/신 결과·실제 import 위치·잠금 비교. 검증 후 **M의 중복 도메인 코드만** 정리. 원본 S를 건드리지 않는다. |
| 3 | 웹·MCP 인증 어댑터, Flutter debug 어댑터를 공통 서비스에 연결 | 실제 합성 HTTP·MCP·DB read-back, 충돌/토큰/소유권·기구/루틴, UI 승인 및 중복 방지. 기존 사용 경로에서 검사한다. |
| 4 | 작업 명세·검증 자료·BACKLOG와 AI 미해결 원장 이관 | 컴포넌트가 읽는 fixture는 오프라인으로 공급. 개인자료 제외. 문서 출처와 누적 finding을 기존 SHA·PR에 연결한다. |
| 5 | 대상용 Development Harness·Python/Dart 관찰·CI 구현 | 검증기 추가 전에 통제된 실패 테스트를 작성. 고정 S 정책과 비교해 부트스트랩 증거를 남긴다. 앞 단계의 작업을 소급 승인하지 않는다. |
| 6 | Python·보안·브라우저·MCP·Flutter·양 기기·구버전 왕복 전수 검증 | 모든 필수 관문에서 동일한 후보 SHA와 실제 실행 결과를 기록한다. 환경 차단과 실제 실패를 구분한다. |
| 7 | 자체 리뷰, 발견한 결함 수정과 영향 범위 재검증 | P0/P1 원장을 유지해 재현 커밋·수정·검증을 연결. P2/P3와 미실행도 구분해 남긴다. |
| 8 | 이 PR을 최종 통합 PR로 갱신하고 독립 리뷰 요청 | 마지막 제품/증거 HEAD 구분, CI run/attempt와 원격 diff 확인. 필수 미검증이 남으면 Draft/NEEDS_VERIFICATION 및 사유를 명시한다. 병합은 별도 사용자 결정이다. |

환경 복구는 실패한 도구·장치에 국한해 재시도한다. 각 단계별 재승인, 중간 병합 또는 독립 승인은 전제 조건이 아니다. 세 플랫폼의 계산이 갈라지거나 발급 기능·계정 경계가 달라지면 해당 변경을 수정하고 재검증한다. G/H 운영 전환과 원본 정리는 별도 권한으로 남긴다.

## 권장 구조와 소유권

| 선택지 | 이점 | 변경 비용과 판단 |
|---|---|---|
| 루트에 backend/web/mobile/mcp를 새로 분리 | 플랫폼별 디렉터리 경계가 선명하다. | Flutter 도구·네이티브 프로젝트·위젯 상대경로, Vercel 프로젝트 루트, 테스트 경로를 동시에 바꾼다. 첫 통합에서 얻는 이점이 작다. |
| Flutter 루트와 M의 python/workout을 그대로 사용 | M의 현재 부트스트랩이 가깝다. | S의 배포 Root Directory, pytest 경로와 하네스 workout 프로필, 상위 docs를 찾는 테스트를 옮겨야 한다. |
| **권장 · Flutter 루트 + workout-mcp/ 서버 패키지** | Flutter와 운영 백엔드가 각자 기존 상대 구조를 보존한다. FastAPI 조립·기본 루틴·웹 자원·기존 pytest 경로를 재사용한다. | M의 개발 import/의존성 설치·CI 경로와 fixture 경로를 한 번 전환한다. dev 비교 검증을 마친 뒤 부분 사본을 정리한다. |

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

## 승인 계약과 완료 판정

실행 task stem은 `workout-consolidation`이다. 승인할 내용은 다음 세 부분의 **교집합**이다.

- [v1 실행 계약](workout-consolidation.tests.json)과 [실행 매핑](workout-consolidation.bindings.json)은 원본 스키마로 검사한다. 필수 Python TC 7개 모두 실제 pytest 노드가 있으며, 승인 명세 바로 다음 테스트 전용 커밋에 정의한다. 고정 테스트의 입력과 assertion·소스는 이후 구현에서 유지한다.
- [전체 인수 관문](evidence/wo-consolidate-01/acceptance.json)은 별도로 고정하는 필수 실행/증거 목록이다. Flutter, Android·iOS, 격리 호환 리허설 및 GitHub 검증까지 포함한다. 각 항목의 작업 디렉터리·명령·입력·합격 조건·설계 TC 대응을 따른다. 모든 required 관문 증거와 자체 리뷰 결과가 있어야 최종 검증을 완료 처리한다. pytest GREEN만으로 완료할 수 없다.
- [G1 설계 사례](evidence/wo-consolidate-01/design/design-cases.json)와 [과거 부분 매핑](evidence/wo-consolidate-01/design/design-bindings.json)은 문서 자료다. 활성 manifest 검색 범위 밖에 둔다. 설계 TC-1~18은 인수 관문에 전부 남기고, TC-17은 합성 환경에서만 실행한다. TC-19/20의 실제 운영 변경·원본 삭제는 이번에 실행하지 않는다. 이관할 S의 DH-01 이력도 원본 SHA로 연결하거나 증거 경로에 둔다. 다른 저장소의 과거 계약을 M의 활성 계약으로 자동 등록하지 않는다.

아래 TC 번호는 실행 계약의 번호다. 이전 대장의 TC 번호와 acceptance.json의 design_cases는 G1 설계 사례 번호를 뜻한다.

| 실행 TC | AC | 고정 노드 이름 | 기대 결과 | 테스트 전용 커밋의 기대 관찰 |
|---|---|---|---|---|
| TC-1 | AC-1 | `test_mobile_loads_the_single_server_domain` | 네 모듈은 모두 workout-mcp/backend 파일이며 기존 python/workout/backend 제품 사본이 없다 | RED · WO_SINGLE_DOMAIN |
| TC-2 | AC-1 | `test_mixed_weight_goal_and_history_use_distinct_wire_types` | 혼합 중량 대표값 null, 정수 반복 이력, 문자열 목표 10/9/7, 총반복 24 | BASELINE_PASS |
| TC-3 | AC-2 | `test_development_cluster_rejects_inherited_routing` | PG 설정 거부, 클러스터 진입 0 | BASELINE_PASS |
| TC-4 | AC-2 | `test_private_chat_does_not_consult_provider_or_executor` | needs_clarification, 공급자와 실행기 호출 0 | BASELINE_PASS |
| TC-5 | AC-2 | `test_same_revision_retry_and_owner_isolation_in_postgres` | 같은 요청 v1 복구, 충돌로 변경 0, 두 번째 계정 v0 | BASELINE_PASS |
| TC-6 | AC-1, AC-2 | `test_local_review_computes_six_axes_with_no_history` | 6개 서로 다른 축과 로컬 결과, 수행 변경 후보 0 | BASELINE_PASS |
| TC-7 | AC-3 | `test_subtest_evidence_tracks_success_and_failure` | 두 독립 사례 ID, 성공 2건 또는 성공/실패 각 1건, 재실행 ID 안정 | RED · WO_SUBTEST_OBSERVATION |

초안과 실제 DB를 검증하는 TC-5는 원본 하네스의 격리 TCP 계약을 따른다. 임시 클러스터를 새로 만든 실행자만 DSN을 공급한다. 테스트 안에서 연결 수단만 주입하며 실제 SQL·트랜잭션·owner 계산을 수행한다. 개발 서버의 소켓 제한은 TC-3 및 mobile-api 관문에서 별도로 검증한다. TC-7은 원본 관찰기를 실제 실행한 결과와 후보 구현의 결과를 같은 fixture로 비교한다. 테스트 전용 커밋이 사용하는 비교용 원본은 S의 dev-harness/pytest_observer.py 바이트 그대로다. 공개된 테스트용 두 subTest의 식별자는 서로 다르고 두 번의 실행에서 안정적이어야 한다. 실제 입력값은 결과에 남기지 않는다.

### 명령의 입력·신뢰 기준

`{source}`는 S SHA의 독립적인 깨끗한 체크아웃, `{base}`는 M의 기준 SHA, `{spec}`·`{tests}`는 소유자 핀, `{head}`는 검증 대상 커밋이다. `{artifacts}`는 실행별 새 임시 디렉터리, `{source_python}`은 S 잠금으로 설치한 인터프리터, 두 device 값은 각 플랫폼의 실제 device ID, `{run_id}`는 조회한 Actions 실행이다. 실행자에서 이 값을 검증한 후 인자로 전달한다. Android/iOS 통합 전에 기존 M workflow의 기기 기동·로컬 서버 상태 확인과 별도 임시 DB 준비를 사용한다. SDK·호스팅 비용이 발생하면 실행하지 않고 그 관문을 미실행으로 기록한다.

1. 부트스트랩 때는 M의 base에 검증기가 없다. S의 고정 Git 객체에서 추출한 스키마·실행기와 기존 tests-only/승인 바이트/누적 매핑 검사로 명세와 최초 RED를 독립 재생한다. Mac OS 샌드박스 또는 기존 오프라인 일회용 Linux 컨테이너를 사용한다. 제품과 무관한 S 프로필은 S에서 보존한다. M에는 Workout 전용 보안 workflow를 두고 원본 보안 스캐너를 전부 실행한다. 타 서비스 프로필을 거짓 PASS로 등록하지 않는다.
2. 도입 시 S 실행기에는 원본 저장소 및 PR #23 도입 시각이 고정되어 있다. M에서는 올바른 저장소·현재 PR·소유자 핀을 검증하고 PR #2에 과거 예외로 NOT_APPLICABLE을 부여하지 않는다. 후보 코드·PR 본문에 적힌 SHA는 승인 핀의 출처로 사용하지 않는다.
3. 원본 정책과 대상 정책의 파일별 차이·사유, S/M 원래 nodeid와 하위 결과, JUnit/Flutter 이벤트·종료값·소스 SHA·run/attempt·아티팩트 digest를 최종 독립 리뷰에서 대조할 수 있게 보존한다. S의 subtest INCOMPLETE, Android 연결 실패와 iOS 미완료도 기준 이력에 남긴다.
4. 새로운 Dart 관찰기는 실제 고정 SDK의 testStart/testDone/error/done 이벤트와 process 종료를 대조해야 한다. 정상, 실패, skip, 테스트 누락, 중복 결과, 잘린 스트림과 이전 실행 재사용을 통제 입력으로 먼저 검증한다. 오프라인 fixture로 실제 기기 성공을 대신할 수 없다. 기기 수집/실행이 불가능하면 해당 관문은 NEEDS_VERIFICATION이다.
5. CI는 PR 저장소·base/head·실제 checkout 또는 merge의 부모, workflow·job·최근 attempt·GitHub 산출물 digest를 결부한다. 독립 재생과 다른 결과는 조사하고 미검증으로 표시한다. 후보가 도입한 검증기의 성공은 BOOTSTRAP 증거로 분리한다. 최종 승인 판단은 구현과 분리된 리뷰어에게 남긴다.

### 합성 회귀·호환성 및 보안

원본 Workout 테스트 24개 파일과 M 모바일 Python 부분집합 9개, dev/tests, Flutter 단위/위젯 6파일 및 기기 시나리오를 기준으로 수집한다. 기구·기록·점진 과부하·초안 revision·동시성·루틴 버전·복원, 확인 응답 유실/만료/중복 승인, 승인 기능별 토큰, 웹·MCP·계정 인증을 기존 테스트와 DB 부작용으로 확인한다. 외부 호출은 합성 대역, 개인 점검은 서버 내부로 유지한다. 구/신/구 왕복 테스트는 별도 프로세스에서 같은 임시 DB로 이미 발급한 제안 중 기록 저장 토큰을 확인하고 idempotency·버전·주소 계약을 검증한다. 루틴 제안 토큰의 계약은 DB·HTTP 회귀에서 추가 검증한다. 스키마 비호환·데이터 유실·계정 경계 이상이 있으면 적용 후보를 보류한다. F-008/F-009와 미승인 AI 계획은 백로그에서 유지한다.

## 기존 검증에서 출발할 기준

| 출처 | 실제로 남은 증거 | 통합에서 다시 확인할 조건 |
|---|---|---|
| S의 운영 코드 | 루틴 점검 결함 수정 후 Workout 313개와 하위 테스트 135개 통과가 기록되어 있다. [#22 CI](https://github.com/hos0ek71/my_skills/actions/runs/47612288185) · [F-001~009 원장](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/tasks/evidence/wo-agent-01/PR22-ROUTINE-REVIEW-FIXES.md) | 같은 사례를 포함해 기존 24개 파일 전체를 격리 PostgreSQL·Chromium에서 재실행. 수치의 합만으로 회귀 보존을 판정하지 않는다. |
| 미병합 S #25 | 이 후보는 모바일 wire 계약이 추가되어 로컬 314개·하위 135개, 어댑터 10개, Flutter 24개라는 진행 기록이 있다. 별도 Workout/보안 CI 결과도 있다. [제품 검사](https://github.com/hos0ek71/my_skills/actions/runs/47622825189) | S main의 결과, #25 후보, 독립 저장소 M의 결과를 각각 보존. wire 테스트와 개발 어댑터 관련 유효 변경은 M 경로에서 확인한다. |
| S #25 하네스 | 로컬 verify-green은 pytest 자체 성공에도 unittest 하위 결과 수집이 불완전해 **INCOMPLETE**. 원격 Development harness는 현재 PR·소유자 계약 핀이 필요하여 **NEEDS_VERIFICATION**, 실행 증거 산출물 없음. [원격 관문](https://github.com/hos0ek71/my_skills/actions/runs/47622825195/job/145997520345) · [로컬 기록](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5bbc99f15dbf9e942d856201d38fa2f0c85367da/docs/PROGRESS.md) | G1 설계 TC-2·13에서 두 원인을 각각 재현한다. subtest가 정상·실패·누락된 fixture에서 관찰 결과와 전체 분모를 검증하고, M 소유자가 정확한 핀을 지정한 PR #2에서 원격 재생한다. |
| M 독립 커밋 a4d778b114caa091c46667a535ba3a170a53bbf0 | 새 복제에서 Flutter 분석 문제 0·단위/위젯 24개, Python 98개·하위 8개, Android debug APK 빌드·무결성·서명 검증. 별도 로컬 Chromium 통합에서 합성 기록 [13,12,11]을 재조회했다. [검증 기록](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5bbc99f15dbf9e942d856201d38fa2f0c85367da/docs/PROGRESS.md) | 통합 HEAD에서 유효한 기존 테스트와 wire 응답을 보존한다. 증거에는 원래 실행한 커밋/작업 트리와 환경을 붙인다. |
| 네이티브·원격 | S 후보 Android는 에뮬레이터 부팅·APK 설치 후 연결 종료, 원인 미확정. iOS 시뮬레이터 빌드 단계는 성공했으나 해당 job은 취소됐다. M #1의 원격 체크 및 M Actions 실행 이력은 조사 시 0건. M에는 수동 기기 workflow가 있다. [Android](https://github.com/hos0ek71/my_skills/actions/runs/47622825187/job/145997520110) · [iOS](https://github.com/hos0ek71/my_skills/actions/runs/47622825187/job/145997520318) · [M #1](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/1) | G1 설계 TC-14·15에서 각 빌드와 기기 테스트를 별도 판정한다. 독립 저장소 양쪽 기기의 E2E 및 실물 단말은 미검증이다. |

## AI 기능과 후속 작업 원장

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

## 추가 관문과 설계 자료 고정

아래 파일은 명세 SHA에서 읽고, 구현 HEAD에서 같은 SHA-256임을 확인한다. 진행 원장은 누적 증거 문서로 별도 관리한다.

| 고정 경로 (docs/tasks 기준) | SHA-256 |
|---|---|
| `evidence/wo-consolidate-01/acceptance.json` | `25b972a2af53955c4d1b075539136a08c195b426f3b005e1eda9f5ba5c503bd2` |
| `evidence/wo-consolidate-01/MIGRATION-INVENTORY.md` | `496abe406a9db91de7655bfcea723d1cf507e53991d6304f67b97e972aaa60f0` |
| `evidence/wo-consolidate-01/design/design-cases.json` | `7aa3c88fc79ef5b5535abc62c0b3dc495d407211bfc377c4b73cd809c6cdd186` |
| `evidence/wo-consolidate-01/design/design-bindings.json` | `e0802b4952c17e98a5bdefca420c36d7bd522b8cf07b07433e0d3abaf4bb8d3c` |
