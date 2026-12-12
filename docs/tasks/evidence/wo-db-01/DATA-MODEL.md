# WO-DB-01 · 데이터 사전과 이전 대응표

[설계 초안](../../workout-database-foundation.md) · 기준 `5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20` · G1. 아래 현행 구조는 GitHub 소스의 DDL과 읽기·쓰기 경로를 기준으로 재구성했다. 운영 인스턴스의 실제 설치 상태는 미확인이다.

## 현행 저장 책임

표의 이름에는 공통으로 `workout_private_`가 붙는다. 모든 키에서 계정 범위가 우선한다. 서버가 인증한 issuer와 subject의 JSON 배열을 UTF-8로 직렬화하고 SHA-256으로 계산한 `owner`를 사용한다. 이메일·닉네임·클라이언트가 보낸 owner로 연결하지 않는다. 향후 모바일 발급자가 달라지면 별도 인증된 계정 연결 절차가 필요하다.

| 테이블과 현재 기본키 | 주요 값과 관찰한 계약 | 단계 2의 처리 |
|---|---|---|
| drafts (owner, id) | 위젯은 v1:루틴:날짜를 쓰지만 API는 임의 문자열 허용, revision 정수, data TEXT. 선택·미선택 기구별 초안, 미배정 값, 제거 종목과 세트 ID가 남을 수 있다. | 행과 문자열 원본을 보존한다. 충돌 시 오래된 쓰기를 거부한다. 미확정 값은 분석 행으로 옮기지 않는다. |
| records (owner, workout_date, exercise) | routine·memo·record JSONB. 일반 종목의 중복은 저장한 record 전체로 비교한다. 이름이 같은 종목은 다른 루틴이라도 같은 날 같은 키를 쓴다. | 일반 원본 한 행에 조회용 기록 한 행. 기구 미지정과 Drive 출처, 과거 JSON에 포함된 명시적 장비 정보도 보존한다. |
| equipment_records (owner, workout_date, slot_id, equipment_id) | routine·memo·record JSONB·confirmed_at. 중복은 weights, reps, unit, bodyweight를 비교한다. 표시명과 라벨이 바뀌어도 같은 기구 이력을 찾는다. | 같은 슬롯의 A/B는 각각 별개다. 날짜가 같을 때의 선택 기준인 confirmed_at을 보존한다. 이 값은 실제 운동 시각과 구분한다. |
| confirmations (owner, token) | payload·result JSONB, created_at. 완료 결과 우선 재사용, 미처리는 생성 시각과 현재 루틴 및 관련 초안 검증 | 원래 행과 TTL을 계속 사용한다. 처리된 요청의 재전송은 새 확정 행을 만들지 않는다. |
| routines (owner, version) | 루틴 전체 JSONB·note·created_at. 최대 버전이 현재 프로그램이다. 기본 v0은 파일에만 있다. | 모든 양수 버전의 구성과 순서를 보존하고 v0 파일의 리비전과 내용을 별도 기준으로 고정한다. 기본값 변경으로 과거 설정을 추측하지 않는다. |
| routine_proposals (owner, token) | base_version·routines·note·summary·applied_version·created_at. 일반 MCP와 채팅/점검의 발급 권한을 구분한다. | 기존 출처 플래그와 적용 여부, 만료, 승인·취소, 이전 승인 결과를 보존한다. 기능 미상인 과거 미적용 에이전트 토큰은 재활성화하지 않는다. |
| routine_reviews (owner, id) · 점검 활성 시 | routine·fingerprint·expires_at·candidates·revision·last_command·last_response. 만료된 분석과 아직 살아 있는 제안의 취소 창을 구분한다. | 단기 선택·응답 재전송 상태를 유지한다. 목표와 추천 전체를 영구 프로필로 전환하지 않는다. 점검 스키마가 없는 환경도 지원한다. |

근거는 [기본 저장소](../../../../workout-mcp/backend/postgres_store.py), [점검 저장소](../../../../workout-mcp/backend/routine_review_store.py), [점검 재시도·취소](../../../../workout-mcp/backend/routine_review_service.py), [기본 루틴](../../../../workout-mcp/config/routines.json), [Drive 이전 코드](../../../../workout-mcp/scripts/import_drive.py)에 있다. 레거시 [로컬 서비스](../../../../workout-mcp/backend/service.py)의 SQLite drafts·confirmations는 별도 저장소다. Flutter 개발용 임시 PostgreSQL도 실제 이전 대상에서 제외한다.

## B안 전체 관계

물리 접두사는 기존과 같은 `workout_private_`를 제안한다. 아래는 논리명이다. owner는 모든 개인 PK와 FK의 첫 열이며 사용자 테이블은 만들지 않는다. 실선은 B안에서 강제할 관계, 점선은 기존 JSON·애플리케이션에서 검증하는 관계 또는 미래 참조다. owner는 인증 범위를 나타낸다.

```mermaid
erDiagram
    OWNER_SCOPE ||..o{ WORKOUT_SESSIONS : owns
    OWNER_SCOPE ||..o{ ROUTINES : versions
    ROUTINES o|..o{ WORKOUT_SESSIONS : snapshot
    RECORDS o|..o| WORKOUT_SESSIONS : ordinary_source
    EQUIPMENT_RECORDS o|..o| WORKOUT_SESSIONS : equipment_source
    WORKOUT_SESSIONS ||--o{ EXERCISE_RECORDS : contains
    EXERCISE_RECORDS ||--|{ SET_RECORDS : sets
    WORKOUT_SESSIONS ||--o| SESSION_DRAFTS : session_draft
    WORKOUT_SESSIONS ||--o{ COMPLETION_RECEIPTS : original_event
    OWNER_SCOPE ||..o{ DAILY_TARGETS : freezes
    OWNER_SCOPE ||..o{ DRAFTS : legacy
    WORKOUT_SESSIONS o|..o{ CONFIRMATIONS : previews
    CONFIRMATIONS o|..o{ EXERCISE_RECORDS : committed_batch
    ROUTINE_REVIEWS o|..o{ ROUTINE_PROPOSALS : selection
    ROUTINE_PROPOSALS o|..o| ROUTINES : applied
    EXERCISE_CATALOG o|..o{ EXERCISE_RECORDS : optional_identity
    EXERCISE_CATALOG ||..o{ MUSCLE_ROLES : classification
    EQUIPMENT_OPTIONS o|..o{ EXERCISE_RECORDS : snapshot
    OWNER_SCOPE ||..o{ GOAL_REVISIONS : future
```

### 1. workout_sessions · 날짜가 같은 운동을 구별하는 부모

| 필드 | 제약 및 쓰기 책임 |
|---|---|
| owner text, session_id uuid | 복합 PK. 서버가 ID를 생성한다. 날짜·루틴은 UNIQUE가 아니다. |
| source_kind, start_key uuid, start_digest | native / ordinary / equipment. native만 시작 요청 키와 정규화한 시작 입력 지문 필수. 부분 UNIQUE(owner,start_key). 클라이언트가 재전송까지 유지하는 키는 인증 수단이 아니다. 같은 키의 다른 입력은 충돌이다. |
| workout_date date, routine_id text | 루틴 필수. 운동일은 확정 수행 없는 retrospective 초안과 그 취소본만 NULL 허용. 실시간 시작 시 서버가 started_at을 Asia/Seoul로 변환해 자동 생성한다. 일괄 입력은 확인된 원 운동일을 사용한다. 자정 통과 시 자동 분할하지 않는다. 이관 행은 원래 일자와 루틴 문자열을 유지한다. |
| capture_mode | live(기본) / retrospective(과거 기록 전용) / legacy. 직접 지정은 retrospective에서만, 자동 완료는 live에서만 허용한다. 시작 지문에 방식과 사후 지정 운동일을 포함한다. 사후·이관은 실제 시작·종료 NULL. |
| started_at, ended_at, closed_at timestamptz | 실시간 시작·종료 동작에서 자동 기록한다. 과거 일괄 입력·이관 등 실제 시점 미상은 각각 NULL. 둘 다 알면 종료 ≥ 시작. 닫기 처리 시각 closed_at은 서버 감사용이다. 실제 시각을 저장 시각으로 채우지 않는다. |
| status, revision bigint | native는 open → closed 또는 빈 세션만 cancelled. revision ≥ 0, 상태·시각 변경과 새 확정 묶음마다 한 번 증가. closed·cancelled는 쓰기 금지. 이관 행은 legacy_unknown 고정이며 실제 세션 수에서 제외한다. |
| routine_version bigint, baseline_ref text | 양수는 (owner,routine_version) → routines(owner,version) FK, 삭제 제한. v0은 FK 열 NULL과 불변 기본 구성본 참조(파일 SHA와 보관본)로만 표시. 신규는 둘 중 정확히 하나, 과거 불명은 둘 다 NULL. routine_id가 해당 구성에 있는지 서버가 검증한다. |
| ordinary_exercise / native_slot, native_option text | ordinary는 앞 열만, equipment는 뒤 두 열만, native는 모두 NULL인 CHECK. 원본 키별 부분 UNIQUE(owner,workout_date,ordinary_exercise) 및 UNIQUE(owner,workout_date,native_slot,native_option). 동일 열 집합을 각각 기존 두 PK에 복합 FK로 연결한다. NULL 허용 MATCH SIMPLE, 삭제 전파 금지. |

기존 일반·기구 **물리 행마다** 기술적 부모 하나와 수행 하나를 만든다. 같은 날짜·루틴이나 토큰에 함께 등장했다는 이유로 묶지 않는다. 승인 payload에는 이미 저장돼 건너뛴 행도 들어갈 수 있다. 재실행 때 원본 키로 기존 부모를 찾고 같은 ID를 재사용한다. 이관 부모당 수행 하나는 해당 부모 ID를 수행 ID로 재사용하고 저장 계층에서 강제한다. 기술 부모 수를 실제 세션 수로 반환하지 않는다. 이관 부모에 새 운동을 추가하지 않는다.

### 2. exercise_records · 승인된 한 번의 종목 수행

| 필드 | 제약 및 의미 |
|---|---|
| owner text, record_id uuid, session_id uuid | PK(owner,record_id), FK(owner,session_id) → workout_sessions. native의 record_id는 초안에서 서버가 발급한 수행 ID다. 세션 이동 금지. 같은 종목의 별도 수행은 새 ID다. |
| exercise_id text NULL, exercise_name text NOT NULL | 확인된 안정 ID만 사용한다. 현재 명칭·별칭·legacy_name은 매핑 근거이며 미해결 시 ID는 NULL이다. 표시명 원문과 당시 분류 버전은 별도 보존한다. 이름에 UNIQUE 금지. |
| slot_id, equipment_id, equipment_label text NULL | 당시 루틴 위치와 선택지를 구분한다. 신규 기구 선택 시 슬롯 필수, 당시 버전의 허용 목록과 대조. 브랜드·기구 유형은 키가 아니다. 과거 미지정/제거된 선택지도 유지한다. |
| performed_at timestamptz NULL | 실시간 종목 완료 또는 직접 지정한 실제 시점. 직접 지정은 해당 서울 운동일 안의 유효한 시각만 허용한다. 시각 미지정 사후 입력·이관은 NULL. 시작·종료가 있으면 그 구간 안이어야 한다. 실제 순번과 시각이 역전되면 해당 쓰기나 종료를 거절한다. 승인 후 불변. |
| entered_at timestamptz NULL, time_source | 최초 입력 이벤트와 수행 근거(live_completion / user_specified / unknown)를 구분한다. 이관 입력 시각 미상은 NULL. 앞 두 출처는 performed_at 필수, unknown이면 NULL. |
| actual_order integer NULL, planned_order integer NULL | 실제 순서는 사용자가 확인한 양의 순번만 저장한다. 실제값이 있을 때만 UNIQUE(owner,session_id,actual_order). 계획은 버전 스냅샷 기준이다. 승인 순서와 화면 배열로 실제 순번을 추측하지 않는다. |
| batch_id uuid, committed_at timestamptz, payload_digest | 신규 승인 성공 시 서버가 확정 저장 시각과 batch_id를 정해 결과와 수행에 함께 기록한다. 여러 종목이 같은 묶음일 수 있다. 토큰 원문은 수행에 두지 않는다. 원본 기구의 confirmed_at은 보존하고 일반 과거 행의 미상은 NULL이다. |
| origin, memo, bodyweight, raw_ref | drive-import 등 원출처 및 메모, 맨몸 true/false/미상 보존. 기존 JSONB·표시 문자열·원본 셀은 부모의 원본 FK로 읽어 복제 최소화. 새 기록은 메모와 표시에 필요한 원값을 보존한다. 삭제 전 원본 의존 속성을 별도 무손실 이관한다. |

### 3. set_records · 종목 안에서 순번으로 식별

| 필드 | 값과 제약 |
|---|---|
| owner, record_id, set_no | 복합 PK. 앞 두 열은 부모를 참조한다. set_no는 1부터 누락 없이 원래 배열 순서를 따른다. 세트별 편집 중인 초안 ID와 구분한다. |
| entered_at, completed_at timestamptz NULL | 세트의 최초 입력과 실시간 세트 완료를 따로 기록한다. 일괄 입력·이관 시 실제 완료는 NULL. 종목 완료만 있으면 세트 완료를 역산하지 않는다. |
| unit_state | kg / lb / unspecified 필수. 원 단위를 각 세트에 전달하고 미기재를 kg으로 바꾸지 않는다. v1 호환 입력은 한 수행 안에서 같은 단위만 허용한다. |
| reps | 원본 반복수 정수. 배열 순서·길이를 기준으로 행을 생성한다. |
| load | 원래 단위의 음이 아닌 numeric 또는 NULL. 0, 수치 미기록, 맨몸을 구분하고 원문 표시는 원본에서 유지한다. |
| 집계 | 세트 수와 연속성은 트랜잭션 내부 및 이전 대조에서 확인한다. 저장된 원본에 없는 추가 세트를 생성하지 않는다. |

예를 들어 원문 `weights=["35","30","30"]`, `reps=[10,9,8]`, unit=kg이면 순서대로 (1,35,10), (2,30,9), (3,30,8)이다. 과거 단일 `weight="35"`와 반복 세 개라면 35를 세 번 대응시킨다. weights가 존재하지만 길이가 달라 해석이 불가능한 행은 세트를 잘라내지 않고 대조 오류로 남긴다. 원본의 미기재 단위는 변환하지 않는다. [진행 분석](../../../../workout-mcp/backend/progress.py)과 [점검 비교군](../../../../workout-mcp/backend/routine_review_metrics.py)의 기존 처리 결과를 각 경로별로 검사한다.

세트의 식별자는 (owner,record_id,set_no)로 충분하다. FK 삭제 제한, set_no ≥ 1, reps 필수, load는 유한값만 허용한다. 신규 입력의 범위는 기존 검증기를 따른다. 과거 범위 밖 값은 삭제하지 않고 변환 문제 여부를 분리한다. 수행 1건의 세트 1개 이상·연속성, 기대 개수는 확정 트랜잭션 내 검증한다. 부분 실패 시 빈 수행이 남지 않는다.

### 자동 시각과 분석 경계 · DB30-03/04

- 모든 시점은 UTC로 저장·교환하고 화면만 Asia/Seoul로 변환한다. workout_date는 날짜형으로 고정한다. 승인·종료 처리 시각을 누락된 실제 시각에 복사하지 않는다. 이관 작업 시각은 관리 이력에만 남긴다.
- 서버는 시작 키, 원 세션별 완료 영수증 키, 승인 토큰, 종료 결과로 최초 성공을 식별한다. 자동 시각은 서버가 부여하며 재시도 입력 지문에서 새로 생성하지 않는다. 동일 이벤트 재전송은 소유권과 내용 확인 후 최초 시각을 보존한다. 다른 입력은 충돌이다. 값 편집·자동 저장·앱 복귀로 완료 시각을 덮어쓰지 않는다. 완료 시각과 출처를 임의의 클라이언트 필드로 바꾸지 못하도록 서버 초안과 대조한다.
- 날짜 없는 사후 초안은 초안 목록에서만 복원한다. 오늘 날짜를 채우거나 목표·이력·분석·토큰을 생성하지 않는다. 최초 승인 전 날짜 지정·수정은 owner 잠금과 세션·초안 revision CAS로 양쪽 revision을 올리고 미리보기를 무효화한다. 기존 직접 지정 시각은 새 날짜에 자동 이식하지 않고 재확인한다. 시작 지문은 최초 요청 그대로 유지한다. 미리보기 토큰에 운동일과 모드를 고정하고 승인 시 재검사한다. 첫 확정 후 날짜는 불변이다.
- 실시간 완료 동작에서만 live_completion을 부여한다. 지연·오프라인 복구로 즉시성을 확인할 수 없고 최초 성공도 없으면 unknown이다. 사후 입력은 미리보기부터 실제 운동일 필수, 종목 시각은 선택이다. 사용자가 서울 현지 시각을 지정한 경우에만 user_specified로 UTC 변환한다. 날짜만 알면 자정으로 채우지 않는다. 명시적 수정은 승인 전 초안 CAS와 새 미리보기가 필요하다. 이관 원본을 정정하지 않는다.
- 실제로 확인한 시각끼리만 시작 ≤ 세트 완료 ≤ 해당 종목 완료 ≤ 종료를 검사한다. 일부만 있으면 존재하는 경계만 적용한다. 저장·표시 순서로 빈칸을 채우지 않는다. 종목 완료 이벤트가 없으면 마지막 입력이나 세트 시각으로 종목 완료를 추측하지 않는다.
- native 승인 후 같은 비교군·서울 운동일별로 한 수행의 앞 K세트 총반복 최대를 구한다. 세션별 최고도 별도로 반환한다. 열린 세션도 포함하며 종료는 표본을 추가하지 않는다. 일별 추세, 실제 최신, 모든 수행의 운동량을 별도로 조회한다. 당일 목표는 그 운동일 전의 이력을 사용한다.

신규 오늘 목표 스냅샷은 서버 전용 workout_private_daily_targets에 (owner, workout_date, version_key, target_key) PK로 저장하는 설계다. version_key는 양수 루틴 버전 또는 v0 불변 구성본 참조를 태그로 구분한 NOT NULL 키다. target_key는 루틴 ID와 종목/슬롯·기구와 미지정 상태를 충돌 없이 구분하는 정규 키다. 세션 ID·시도 중량은 넣지 않는다. 같은 계정의 첫 목표 요청에서 이전 운동일 이력으로 산출한 목표 또는 근거 부족 상태와 기준 시각을 한 번만 저장하고 경합 시 승자 값을 반환한다. 기존 v1 및 이력 조회에는 쓰기가 없다. 목표 생성도 허용된 서버 함수와 계정 잠금·버전 검사를 거친다. 확정 수행 수·운동량에는 포함하지 않는다.

### 세션이 추가돼도 살아야 하는 참조

- 전체 소유자 키를 포함하는 복합 FK를 사용한다. 수행의 세션, 세트의 수행, 양수 루틴 버전은 ON DELETE RESTRICT로 유지한다. 기존 JSON 내부의 슬롯·기구·종목 참조는 SQL FK처럼 표시하지 않고 버전별 서비스 검증으로 처리한다.
- 원본 키 재사용은 소유자·출처·네이티브 키·내용 대조가 모두 일치할 때만 허용한다. 기존 행이 변경되면 백필을 중지하고 재대조한다. source_kind와 원본 키를 고정하고 초안·세션 ID를 토큰 대용으로 사용하지 않는다.
- 실제 순번은 세션 전체에서 유일하다. B를 먼저 승인하고 A를 나중에 승인해도 실제 순서가 A→B라면 2, 1을 그대로 허용한다. 승인을 위해 최종 세션 순번의 연속성을 강제하지 않는다.
- 향후 공통 카탈로그는 (catalog_version,exercise_id), 근육 연결은 (catalog_version,exercise_id,muscle_id,role), 사용자 목표는 (owner,goal_revision)을 키 후보로 둔다. 목표 이력이 도입되기 전에는 당시 목표 세트·반복·휴식이 확정 루틴 버전에서 복원 가능한 경우에만 사용한다. 별도 장비 테이블로 바뀌더라도 과거 슬롯과 선택지 ID를 재사용하지 않는다.

### 4. 기존 저장소 확장과 관리 상태

**DB30-02 · 두 저장 경로**. 기존 get_draft/save_draft는 workout_private_drafts(owner,id)만 읽고 쓴다. v1, 임의 문자열, `v2:<UUID>` 모두 기존 검증과 재시도 규칙을 유지한다. 운영상 해당 ID 존재 여부는 미확인이다. 접두사 예약은 기존 입력을 가리고 같은 테이블의 구분 열 추가는 기존 PK와 쿼리를 바꿔야 한다. 별도 테이블의 DDL과 조회 비용을 감수해 둘을 격리한다.

| workout_private_session_drafts | 제약과 동작 |
|---|---|
| owner text, session_id uuid | 복합 PK이자 workout_sessions의 두 열을 참조하는 FK, 삭제 제한. 인증 owner의 native open만 편집. 세션 API에서만 접근하며 기존 ID fallback 없음 |
| revision bigint, data jsonb | 시작 시 빈 객체와 0. owner 잠금과 revision CAS로 변경당 +1. 수행별 임시 키→서버 ID, 기구별 값·미배정·메모·세트 ID·입력/완료 이벤트 키와 시각·출처·실제 순번 포함 |
| 재시도 정보 | 마지막 편집의 기준 revision·정규화 지문·발급 ID를 함께 저장. 일반 편집은 직후 동일 재전송만 같은 결과. 완료 이벤트는 DB30-12 별도 적용. 확정·이동 후 낡은 편집은 거절. 사용한 키와 확정 ID를 재발급하지 않는다 |

- 기존 confirmations PK와 만료 유지. 신규 payload에 형식·목적·세션과 두 revision·루틴 참조·선택 ID와 값(입력·세트 및 종목 완료 시각·근거·순번 포함)·batch_id·epoch를 고정한다. 결과에 저장 ID와 두 revision을 담는다. 성공 시 선택분만 제거하고 닫힌 초안은 읽기 전용이다. 완료 토큰은 소유권·목적 확인 후 원 결과만 돌려준다.
- **DB-03** 버전 변경 시 사용자 확인 후 같은 owner 잠금에서 양쪽 open 상태·revision·새 버전·종목/기구 매핑을 검사한다. 대상 세션은 명시적으로 선택하거나 start_key로 생성한다. 이동 요청 키와 입력 지문·결과를 원 초안에 보존한다. 같은 운동일·기록 방식이며 실제 시간 경계가 맞고 원래 목표 조건도 보존되는 대상에만 새 수행 ID로 원래 시각·출처와 값 복사, 원본 선택분 제거, 양쪽 초안 revision 증가와 영수증 기록을 한 트랜잭션으로 처리한다. 동일 요청은 완료 결과 우선, 다른 입력은 충돌. 동의 없음·제거 기구·충돌·실패 시 양쪽 불변. 잔여 입력이 없을 때만 원 세션을 종료하거나 빈 세션을 취소한다.
- 기존 루틴 제안 토큰은 여전히 기록 확정과 분리한다. 신규 세션 변경으로 과거 점검 지문이 달라지면 새 미리보기는 stale 검증, 이미 발급된 동일 요청은 원래 TTL·취소·적용 계약을 따른다.
- 관리 전용 migration_versions(version PK,checksum,applied_at), migration_progress(owner,source_kind PK 조합,버전,커서,상태,대조 건수) 및 계정별 단일 쓰기 모드(owner PK,mode,epoch)를 제안한다. 모드 갱신과 쓰기는 같은 owner 잠금 아래 수행한다. 관리 로그는 오류 종류·합계만 남긴다.

### DB30-11 · 원 세션 복구

- 루틴 적용·복원 등 버전 교체와 초안 작업은 같은 owner 잠금에서 직렬화한다. 교체 직전에 기존 open 세션의 서버 초안에 미확정 수행별 불변 복구 기준(원 버전 참조·당시 목표·세트·기구·ID·완료 근거를 포함한 값 지문과 revision)을 보존한다. 교체와 함께 커밋하고 이후 버전 교체로 갱신하지 않는다. 이전 세션에서는 새 수행·값 편집·신규 완료를 금지하고 원본 기준과 일치하는 잔여 항목만 복구·이동 또는 명시적 정리한다. 이전 완료의 동일 재전송은 읽기만 한다.
- 날짜 미지정 사후 초안은 예외로 TC-69의 잠금·CAS 아래 실제 운동일만 한 번 지정하고 원본 지문과 별개로 고정한다. 날짜 미정 상태에서는 복구 승인도 금지한다.
- 별도 목적 recover_original 토큰은 owner·원 세션·운동일·불변 기준·선택 ID와 값·원 버전(v0 포함)·현재 버전·양 revision·epoch를 고정한다. 인증·목적 확인 후 처리 완료면 원 결과 우선. 미사용이면 기존 TTL·잠금·쓰기 경계·open·두 revision·현재 버전 불변·원 버전 당시 유효성·원래 시각 경계와 미확정 상태를 모두 검사한다. 현재 버전이 또 바뀌면 새 복구 미리보기만 허용한다. 일반 토큰·타인·바뀐 값·전환 후 추가한 ID로는 복구할 수 없다.
- 명시 승인 시 원 세션·원 수행 ID에 원래 근거·시각·값을 유지하고 committed_at만 새 승인 시점으로 둔다. 일반 확정과 같은 원자적 처리와 일별 집계를 사용한다. 이동과 복구는 동일 잠금 아래 선택분과 복구 자격을 함께 소비한다. 선행 성공만 유효하고 실패하면 토큰·초안·기록 모두 롤백한다. 남은 다른 수행은 새 revision으로 재검토한다.

### DB30-12 · 실시간 근거와 완료 영수증

1. 서버가 인증된 live 입력 화면에서 미리 짧은 서명 증표(owner·원 세션·수행·세트 또는 종목·종류·nonce·UTC 발급 시각·만료)를 발급한다. 앱은 활성 화면에서 자동 갱신하고 완료 클릭 당시 보유한 증표만 이벤트 키·대상·입력 지문·기준 revision과 함께 고정한다. 클릭 뒤 발급·교체하거나 오프라인 큐에 새 증표를 붙이지 않는다. 일괄 입력에는 발급하지 않는다. 단말 시계는 근거가 아니다.
2. 최초 요청에 한해 서명과 귀속을 검사하고 서버 발급부터 서버 최초 수신까지 0~5초 포함(합성 경계 제안), 즉시 전송이며 재시도·복원 표시가 없을 때만 live_completion이다. 위조·다른 대상은 거절한다. 누락·만료·음수·지연 재전송은 unknown이다. 10:00 클릭의 원 증표는 10:05에 만료됐고, 10:05 클릭 직전 발급한 증표는 유효하다. 증표는 실제 운동 자체를 증명하지 않으며 정상 앱의 완료 동작을 짧은 구간으로 한정한다.
3. 실시간 완료는 서버 수신 시점을 자동 완료 표시값으로, [발급, 수신]을 오차 범위로 저장한다. 사용자가 지정한 시각은 지정 정밀도 범위로 취급한다. 미상은 실제값과 범위가 NULL이다. 표시값은 정확한 클릭 순간으로 단정하지 않는다. A 상한 < B 하한일 때만 시각으로 A가 먼저임을 판정한다. 겹치거나 경계가 같으면 독립된 실제 순번 등 다른 증거가 필요하다. 세트·종목 근거 범위와 출처는 초안·미리보기·확정·신규 분석 지문에 보존한다. nonce와 이벤트 키는 분석에서 제외한다.
4. workout_private_completion_receipts의 PK는 (owner, original_session_id, event_key), 원 세션에 복합 FK와 삭제 제한을 둔다. 종류·원 수행/세트 ID·불변 요청 지문(원 증표 포함, 전송 회차와 재시도 표시는 제외)·최초 수신·출처·완료값과 범위·결과 revision을 저장한다. (owner, 원 세션, 원 수행, 종류, 세트 식별자)의 유일성(종목은 예약된 비NULL 식별자)을 강제해 대상별 최초 완료만 허용하고 다른 키로 완료를 재기록하지 않는다. 원 세션과 같은 수명으로 유지하며 초안 선택분 제거·이동·복구·종료에 의해 지우지 않는다. 이동된 완료 항목은 원 영수증 참조를 승계하며 새 ID에서도 재완료를 차단한다. 승인·종료 후 재시도는 이동 전 키를 그대로 사용한다.
5. 계정·목적·원 세션 소유권 확인 및 owner 잠금 후 **영수증을 먼저 조회**한다. 동일 지문은 증표 만료·버전 변경·승인·종료 후에도 최초 결과만 반환하고 다른 지문은 거절한다. 없으면 현재 open·버전·revision·미확정 대상과 증표를 검사한다. 완료 근거·초안 CAS·영수증 삽입은 한 트랜잭션이다. 실패하면 전부 취소한다. 이미 승인·이동된 대상에 뒤늦게 도착한 최초 요청은 새 결과를 만들지 않는다. 직접 쓰기는 금지하고 전용 서버 함수만 사용한다.

### DB30-06 · PostgreSQL 쓰기 경계

공통 DB 전체에서 구 쓰기 권한을 먼저 끊고, 이후 계정별 전환을 진행한다. 아직 전환하지 않은 계정도 새 서버의 호환 API로 쓴다. 기존 앱은 mode를 무시할 수 있고 단순 CHECK는 다른 테이블과 토큰의 동시 반영을 보장하지 않는다. 트리거 방식은 모든 관련 테이블과 관리 경로에서 예외를 유지해야 한다. 역할 분리와 전용 저장 함수로 쓰기 지점을 제한한다. 검증 대상은 일회용 PostgreSQL뿐이다. 아래는 합성 환경의 목표 권한이며 실제 권한은 미확인이다.

| 주체 | 전환 준비 중 | 차단 이후 |
|---|---|---|
| 구 웹·MCP·재배포·배치·Drive 및 연결 풀 | 기존 원본 직접 DML, 초기화 DDL·소유권·상속·PUBLIC·기본 권한·기존 함수 실행권까지 조사 | 기존 로그인과 풀을 격리하고 직접 DML·DDL·함수 실행·역할 전환 권한 없음 |
| 신규 웹·MCP·점검·정리 작업 | 별도 로그인·풀, 호환 쓰기 | 허용된 저장 함수만 EXECUTE. 원본 두 종류·양쪽 초안·토큰·루틴·제안·점검·세션·수행·세트·일별 목표·완료 영수증·모드 직접 변경 불가 |
| 신규 Drive | 별도 로그인, 기존 계정 선택 유지 | 전용 이관 함수만 실행, 충돌 검사와 원본·파생 동시 반영 |
| 관리·백필·복구 | 분리된 관리 주체만 DDL과 진행 상태, 원본 읽기와 파생 채우기 | 전환 시 백필 쓰기 회수, 복구는 검증된 세션 지원판만. 합성 Flutter는 별도 임시 DB |

1. 테이블 소유자는 로그인 불가, 함수 소유자는 최소 권한의 별도 NOLOGIN 역할. SECURITY DEFINER는 신뢰 스키마로 search_path 고정, 객체명 한정, PUBLIC 실행 회수. 구 자격으로 새 역할을 얻지 못하도록 분리한다. 서버 시작 DDL도 관리로 이관한다. 공유 자격·소유자·우회 권한을 분리할 수 없으면 중단한다.
2. 구 요청 유입과 재접속을 막고 로그인·상속 권한 회수 후 풀과 기존 백엔드를 배출하거나 종료한다. 미완료 쓰기·prepared transaction·예약 작업을 확인해 커밋분 대조 또는 롤백을 끝낸다. 기존 연결·준비문·새 연결·지연 재시도의 차단 증명이 없으면 전환 금지. 마지막 대조 전에 구 쓰기 가능 구간을 닫는다.
3. 새 함수는 동일 owner 잠금 획득 후 최신 mode/epoch를 읽는다. 전환은 같은 잠금에서 최종 양방향 대조와 epoch 증가를 함께 커밋한다. 오래된 스냅샷은 재시작한다. 선행 승인은 대조에 포함하고 후행 stale 요청은 쓰기 없이 재조회한다. 완료 토큰은 재실행하지 않는다. 기존 epoch 없는 v1 토큰은 호환 함수에서만 현재 모드·기존 조건·충돌을 다시 검사한다. 신규 v1 쓰기는 원본과 이관본·토큰 결과를 함께, native는 세션 경로만 커밋한다.
4. 차단 후에도 구 API는 지원 서버로만 연결한다. native 시작·초안 포함 첫 신규 쓰기 전에는 전환을 취소하고 재대조 후 원본 읽기로 복귀할 수 있다. 한 계정이라도 신규 쓰기가 있으면 전역 구 권한 복원 금지. 이후 장애에서 세션 지원 복구판이 없으면 쓰기를 멈춘다.

### 5. 단계별 운영 상태와 읽기 기준

이전 도구에는 작업 버전·체크섬과 계정/원본별 완료 위치, 결과 건수, 오류 분류, 현재 조회 허용 상태가 필요하다. 서버 전용 관리 영역에 두고 실행 이력의 공개 출력에는 계정 키·메모·토큰을 제외한다. 상태는 원본 읽기 → 채우는 중 → 대조 완료 → 신규 읽기 순서다. 세션 쓰기 활성화 전만 원본 복귀가 가능하다. 이후에는 세션 지원 버전으로 복구한다. 중단된 묶음은 동일 키로 재시작한다.

| 기능 | 지켜야 할 읽기 기준 |
|---|---|
| 지난 기록·오늘 목표 | 일반 이력은 기존 계정·종목명, 기구 이력은 계정·슬롯·기구 키 순으로 조회한다. 현재 루틴 하나로 과거 이력을 잘라내지 않는다. |
| 마지막 운동일 | 서울 기준 오늘 이하의 일반·기구·신규 세션 확정 수행을 루틴별로 합친다. 일반 행 중 drive-import는 제외한다. 미저장 초안과 미래 날짜도 제외한다. |
| 루틴 점검 | 최근 완료 8주와 이번 주 자료에 선택 루틴의 과거 비교 이력을 더한다. 원본 두 행이 동일 루틴·날짜·명시된 슬롯·기구를 공유하면 점검에서는 기구 원본을 우선한다. 기구 미지정 행은 별개다. 물리 행은 모두 보존한다. |
| 목표와 계획 | 주간 계획 횟수와 실제 운동일은 각각 세션·날짜 단위다. 계획 순서를 실제 수행 순서로 추정하지 않는다. 계획 세트 1~5와 일반 기록 입력 1~20세트도 구분한다. |
| 승인 | 기록 저장과 루틴 제안은 별도 토큰이다. 계정별 잠금과 버전 검사, 같은 선택 재시도, 취소와 승인 경합 처리, 이미 적용된 결과 재사용을 유지한다. 원본 확인 토큰 TTL을 다시 시작하지 않는다. |

필수 인덱스는 PK·UNIQUE와 수행의 (owner, session_id, record_id)다. 추가 후보는 세션의 (owner, workout_date DESC, started_at DESC, session_id), 수행의 (owner, exercise_id)와 (owner, slot_id, equipment_id)다. 여러 주 집계에 쓰는 (owner, workout_date)와 최근 이력 정렬용 인덱스의 추가는 실행 계획으로 판정한다. 도입 전에 같은 데이터로 기존 SQL과 후보의 결과·지연·쓰기 비용을 비교한다.

## 후속 기능이 요구하는 관계

아래는 확장 시 참조할 논리 모델이다. 세션·수행·세트는 이번 기본 설계에 포함한다. 종목·목표의 DB 관리 시점은 기능별 확장 단계로 분리한다.

| 도입 계기 | 데이터 단위와 관계 | 이전 자료 처리 |
|---|---|---|
| 종목 분류를 DB에서 관리할 때 | 공통 exercise_id에 버전별 대표명·동작·기구 유형, 주동근/보조근 목록과 확인된 별칭을 연결한다. 개인 별칭과 사용자 정의 종목은 owner 범위를 갖는다. 개별 장비는 owner·slot_id·equipment_id로 조회한다. | 과거 이름은 표시에 남기고, 연결이 불명확하면 exercise_id를 비운다. 머신 2개를 프리웨이트와 머신의 혼합으로 해석하지 않는다. |
| 목표·주간 계획을 기억할 때 | 계정별 목표 revision과 유효기간, 우선 부위, 주간 계획 항목의 루틴·빈도, 확정 여부를 분리한다. 계획에 요일이 있는 경우에만 날짜 배치를 계산한다. | 과거 점검 요청을 현재 목표로 자동 저장하지 않는다. 활성 기간 중복과 계획 미입력·0회의 의미를 구분한다. |
| 이름 있는 프리셋을 저장할 때 | owner·preset_id별 표시명과 불변 preset_revision 구성본을 관리한다. 활성화는 기존 routine version을 추가하고 저장본 버전과 연결한다. | v0과 기존 모든 버전의 복원 계약을 유지한다. 저장본 이름 변경이 과거 운동의 귀속을 바꾸지 않는다. |
| 운동 후 평가와 과학 근거 이력을 재현할 때 | 분석 기준일, 입력 근거의 버전·관찰 기간, 추천 정책 버전과 공개 문헌 ID를 참조한다. 보관 승인이 난 최소 항목만 계정별로 저장한다. | 기존 단기 승인 상태는 별도로 만료시킨다. 원본 모델 응답과 실제 계정 자료를 실험 로그에 복제하지 않는다. |

## 관련 회귀 근거

[기구 분리와 동시 확정](../../../../workout-mcp/tests/test_equipment.py) · [마지막 운동일](../../../../workout-mcp/tests/test_joined_equipment_dates.py) · [Drive 충돌](../../../../workout-mcp/tests/test_drive_import.py) · [중량 배열과 추세](../../../../workout-mcp/tests/test_progress.py) · [점검의 표본 및 재전송](../../../../workout-mcp/tests/test_routine_review_regressions.py) · [승인 경합](../../../../workout-mcp/tests/test_routine_review_selection.py) · [계정 분리](../../../../workout-mcp/tests/test_hosted_demo.py)
