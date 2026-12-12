# WO-DB-01 · B안 운동 세션 기반 기록 관리

**G1 설계 및 구현 승인 준비** · [작업 원장 #29](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/29) · [GitHub main 5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20](https://github.com/hos0ek71/hos0ek71-workout-mobile/tree/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20) · 2026-12-12

사용자가 세션 기반 구조, 한 세션에서 종목별 누적 승인, 아침·저녁 개별 표시와 당일 차이만으로 장기 하락을 판단하지 않는 원칙을 선택했다. 사용자 승인 범위는 G1 설계 수정·검증이다. 웹·Flutter 우선이며 제품 구현은 미승인이다. 운영 이전·병합은 승인되지 않았다. 이전 로컬 초안의 기준은 cdb675f8daf75a1c8523dbf8505849558cf5fea3이다. 그 이후 #25·#27 지침, #14 카탈로그, #28 Python 3.11 하한을 반영한다. 로컬 설계 브랜치 design/workout-db-foundation의 이전 체크아웃과 GitHub 기준을 구분한다.

[현행 구조와 목표 데이터 사전](evidence/wo-db-01/DATA-MODEL.md) · [테스트 계약 초안](evidence/wo-db-01/workout-database-foundation.tests.json) · [BACKLOG](../../BACKLOG.md)

## 1. 사용자 경험과 개발 순서

웹과 Flutter의 기본은 실시간 모드다. ‘운동 시작’을 누르면 서버가 세션 ID와 시작 시각, 서울 운동일을 만든다. 날짜와 시각을 매번 입력할 필요가 없다. 사용자는 중량·반복수를 입력하고 세트 또는 종목을 완료한다. 완료 동작의 시각과 입력 시각을 구분한다. 종목별 승인 성공 시 확정 저장 시각을 기록한다. ‘운동 끝내기’로 종료 시각을 남긴다. 앱을 끄거나 화면을 떠나면 미종료 상태를 유지한다. 종료를 잊어도 확정분은 곧바로 이력·운동량·일별 추세에 반영된다.

과거 운동 전용 ‘나중에 기록’ 모드에서만 실제 운동일을 선택하고 종목별 실제 수행 시각을 선택적으로 직접 지정한다. 운동일을 비우면 초안으로만 저장하고 확정 미리보기 직전에 운동일만 선택하도록 안내한다. 루틴이 바뀌어도 첫 승인 전까지 잘못 선택한 운동일을 정정할 수 있다. 이미 직접 지정한 시각은 다시 확인하거나 미상으로 남긴다. 시각을 비워 두면 미상이다. 서울 날짜·시각과 출처(실시간 완료/직접 지정/미상)를 미리보기에서 확인한다. 잘못된 날짜·시각은 거절한다. 오늘 이미 끝난 운동도 사후 입력이면 이 모드에서 별도 세션으로 기록한다. 실시간 모드에서 시각을 직접 덮어쓸 수 없다. 자동 저장·승인 버튼만으로 실시간 완료를 만들지 않는다.

화면은 한국 시간(Asia/Seoul), DB 시점은 UTC다. 이력에는 실제 수행과 입력·확정을 구분하고 실제 시각이 없으면 ‘시각 미상’으로 표시한다. 일괄 입력·이관 시 입력한 날이나 승인한 날로 원래 운동일을 바꾸지 않는다.

12월 12일 PUSH B의 벤치프레스를 아침과 저녁에 반복한다. 아래 시각은 합성 예시다.

| 세션 | 수행 | 세트 1 | 세트 2 | 승인 후 |
|---|---|---|---|---|
| S1 08시 | E1 | 35kg × 10 | 30kg × 9 | 620kg·회. 같은 세션에서 다른 종목을 승인해도 E1은 그대로 남는다. |
| S2 19시 | E2 | 30kg × 12 | 30kg × 10 | 660kg·회. 같은 토큰을 다시 보내도 E2는 하나다. |

두 세션을 닫으면 벤치프레스 기록 2건, 4세트, 41회, 외부 중량 합산 1,280kg·회, 운동일 1일이다. 실제 수행을 08:05와 19:05로 확인했으므로 최근 벤치프레스는 E2다. 이 예시의 혼합 중량을 동일 조건의 추세 근거로 쓰지 않는다.

| 단계 | 선행 조건과 작업 | 다음 단계로 넘어갈 근거 | 중단 및 복구 |
|---|---|---|---|
| 1 · 기본 설계 | 현행 7개 테이블·인증·분석의 책임을 목록화한다. 세션·수행·세트 구조, 계정 경계, 검증 기준을 결정한다. | 아래 결정 항목과 데이터 사전, 합성 사례에 합의하고 구현 범위와 테스트를 고정한다. | 명세의 선택지만 수정한다. 현재 단계다. |
| 2 · 기존 데이터 이전 | 먼저 격리 PostgreSQL에서 원본을 유지한 채 두 확정 기록 테이블을 새 조회 구조에 채운다. 기존 클라이언트와 신규 조회 경로를 교차 검증한다. | 호환 구간의 AC-1~8 및 AC-9~12 전환 선행 조건, 원본·파생 자료 대조표, 구버전 복귀 리허설, 독립 리뷰. 실제 운영 적용은 별도 승인 후 동일 절차로 검증한다. | 조회를 즉시 기존 경로로 돌리고 새 구조 채우기를 중단한다. 전환 중 새로 확정된 기록도 보존한다. |
| 3 · 기능별 확장 | 세션 쓰기·다중 승인을 격리 검증하고 AC-1~12를 충족한 뒤 승인된 기능이 필요한 시점에만 필드와 테이블을 추가한다. 세션 쓰기 이후에는 세션 지원 버전으로만 복귀한다. 각 기능에서 읽기 호환 → 새 쓰기 → 과거 자료 보완 → 결과 대조를 반복한다. | 기존 화면과 신규 화면에서 같은 계정·기록의 의미가 같다. 각각의 변경에 되돌리기 근거가 있다. | 해당 기능 진입과 신규 쓰기를 끄고 이전 버전의 읽기를 검증한다. |
| 4 · 출시 전 최적화 | 출시 범위·예상 사용자·기기·데이터량 확정 후 부하, 개인정보 수명, 복원, 모바일 인증과 비용을 검증한다. | 승인한 성능·복구 목표를 같은 합성 부하에서 충족하고 권한 위반·누락·중복 0건. | 기준 미달 항목과 영향 경로를 기록하고 직전 검증된 버전으로 복귀한다. |

## 2. 변경 전후와 저장 계약

| 항목 | 현재 및 v1 보존 범위 | B안 세션 경로 |
|---|---|---|
| 일반 / 기구 고유성 | owner+일자+이름 또는 owner+일자+슬롯+기구. 다른 루틴도 같은 키가 충돌할 수 있다. | owner+session_id 아래 수행 ID로 구분한다. 동일 중량·반복도 명시적으로 시작한 새 수행이면 별건이다. |
| 초안 / 승인 | 위젯 v1:루틴:날짜 및 임의 ID. 기존 기구 입력의 초안 연결과 일반 입력 계약 유지 | 별도 session_drafts(owner,session_id). 일반과 기구 모두 선택 수행·초안 revision을 고정한다. |
| 과거 조회 | 전체 JSONB, 일반/기구 경로별 날짜 정렬 | 세션과 개별 수행 → 세트 순번. 원본 키는 이관 중복 방지에만 쓴다. |
| 점검 | 날짜 기반 사전에서 명시적 동일 기구 사본을 합친다. | 이관 행만 종전 규칙으로 투영한 뒤 고유한 native 수행을 추가한다. |

원본 JSONB에 SQL 뷰를 씌우면 새 쓰기 충돌이 남는다. 앞 초안의 조회 사본은 이전 검증 단계에서만 사용한다. 원본·루틴·인증 일괄 교체도 제외한다. [데이터 사전과 ERD](evidence/wo-db-01/DATA-MODEL.md)에 키와 제약을 정의한다.

### 종목별 누적 승인

1. 서버가 인증에서 owner를 얻는다. 사용자가 새 운동을 열 때 한 번 만든 start_key를 재전송까지 보존한다. 같은 owner·키·시작 입력이면 기존 세션을 돌려주고 다른 입력이면 충돌한다. 재진입은 목록에서 기존 session_id를 선택한다. 같은 날 시작 버튼을 다시 명시적으로 누르면 새 키를 쓴다.
2. 처음에는 세션당 루틴 한 버전을 고정한다. 초안 입력마다 서버가 발급한 수행 ID를 유지한다. 같은 종목을 다시 하는 경우에만 별도 수행 추가로 ID를 새로 받는다. 초안 CAS 충돌은 새 내용을 자동 덮어쓰지 않고 재조회한다. 확정한 수행 ID를 초안 편집으로 교체할 수 없다.
3. 미리보기는 이번에 선택한 미확정 수행만 포함한다. 계정·발급 목적·세션·루틴 버전·세션 및 초안 revision·선택 ID/값(세트·종목 완료 출처와 시각·순번 포함)을 서버 토큰에 묶는다. 승인 전 확정 수행/세트 삽입 0건. 미리보기는 DB 잠금을 유지한 채 사용자 입력을 기다리지 않는다.
4. 승인 시 데이터 사전 DB30-06의 쓰기 경계와 기존 owner 트랜잭션 잠금 아래 같은 계정·목적의 토큰을 찾는다. 처리 완료면 만료·닫기 이후도 최초 결과를 그대로 반환한다. 미사용이면 기존 15분 경계(정각 포함), open, 현재 구성과 고정 버전, 두 revision, 선택 내용을 재검사한다. 실패는 쓰기 0건. 성공은 수행·세트 삽입, 선택분만 초안에서 제거, 두 revision 갱신, 토큰 결과를 함께 커밋한다. 선택 밖의 기구·미배정 값·메모·세트 ID를 보존한다.
5. 같은 토큰의 동시 승인은 최초 결과 1개다. 서로 다른 토큰이 같은 revision을 가리키면 먼저 성공한 하나만 반영한다. 두 번째는 갱신된 남은 초안에서 다시 미리보기 한다. 이미 저장한 ID는 다른 토큰으로 새로 만들 수 없다. 같은 ID에 다른 값은 충돌이다.
6. 종료는 저장과 별개다. 최소 한 수행이 있고 미확정 입력이 없는 open만 닫는다. 남은 입력은 승인하거나 명시적으로 정리한다. 빈 세션만 취소한다. 같은 종료 요청 재전송은 최초 닫기 결과를 유지한다. 닫기와 확정은 같은 잠금을 쓴다. 루틴 변경으로 일반 승인이 막히면 기존 확정분을 보존하고 아래 복구 또는 이동을 사용자가 선택한다. 자동 이식·삭제는 금지한다.

#### DB30-11 · 완료한 수행이 남은 상태에서 루틴이 바뀔 때

08:00에 v7에서 시작해 A를 승인하고 B를 08:20에 완료했다. v8의 08:30 세션으로 B를 옮기면 시작 전 수행이 되므로 이동을 거절한다. 웹·Flutter는 ‘원래 운동에 저장’을 제공한다. 사용자가 당시 루틴·기구·목표와 완료 시각을 확인하고 **새 복구 미리보기와 별도 승인**을 거치면 S1에 B를 원래 ID로 확정한다. v8에서 기구가 사라져도 v7 당시 유효한 입력은 복구할 수 있다. 새 루틴은 바뀌지 않고 S1을 닫을 수 있다. 거절·실패 시 초안을 유지한다.

복구 대상은 버전 전환 전에 서버에 남은 원래 유효 입력으로 제한한다. 일반 승인에서 현재 버전과 세션 버전 일치 조건을 유지한다. 복구는 원 스냅샷과 전환 전 입력, 복구 미리보기 시점의 현재 버전을 각각 대조하는 별도 목적이다. 이전 미사용 토큰을 재사용하지 않는다. 아직 수행하지 않은 입력 등 시간·매핑이 맞는 경우에는 TC-51의 기존 이동도 유지한다.

**DB30-16 · 완료 시각 미상과 이동**. 08:15의 완료 요청을 08:20에 지연 수신한 경우 실제 시각은 미상이다. 08:30에 시작한 운동으로 옮기려 하면 ‘이전 운동에서 완료한 기록입니다’와 원래 운동에 저장하는 선택지를 보여 준다. 세트 하나만 완료했어도 같은 규칙을 적용한다. 수신이 대상 시작보다 늦어도 완료 시각이 확인되지 않으면 이동을 보류한다. 완료 이벤트가 없는 정상 입력은 동의 후 기존 절차로 옮길 수 있다. 데이터 사전 DB30-16에서 두 상태를 구분한다.

#### DB30-12 · 완료 이벤트와 서버 수신 구분

세트·종목 완료를 누르면 앱이 대상별 중복 방지 키로 즉시 요청하고 서버가 받은 시각을 기록한다. 사용자는 시각을 입력하지 않는다. 지연 도착·오프라인 복원 등 실시간 근거가 없으면 실제 시각은 미상으로 남기고 중량과 반복은 보존한다. 완료 응답이 유실돼도 같은 키로 최초 결과를 확인한다. 다른 기기에서 승인·종료한 뒤에도 원래 결과만 보여 주고 최신 상태는 다시 조회한다. 상세 판정과 보존 키는 데이터 사전 DB30-12를 따른다.

예를 들어 초안에 A·B가 있고 revision이 3이라면 A 승인 후 4에는 B만 남는다. A의 응답을 받지 못해 재전송해도 revision은 4다. B 승인 후 5가 되며 종료 시 A·B를 재삽입하지 않는다.

### 플랫폼과 조회 경계

공통 구현은 `workout-mcp/backend/`에 둔다. 웹 `/app`·`/api/tool`, MCP `/mcp`, 점검 및 승인 API와 Flutter 개발 어댑터의 응답을 보존한다. [Flutter](../../lib/core/workout_repository.dart)는 현재 [로컬 합성 서버](../../dev/server.py)와 [일회용 저장소](../../dev/store.py)를 사용한다. 공개 모바일 인증·영구 저장·오프라인 동기화는 결정 전이다. 운영 전환 전에는 실제 요청을 처리하는 배포 SHA와 구 저장소 버전, 쓰기 주체를 확인한다. 저장소 통합 이력만으로 운영 서버의 버전을 확정할 수 없다.

- 웹 위젯과 Flutter는 명시적 신규/이어서 기록 선택, 종목별 승인, 남은 초안, 닫기, 세션별 이력을 제공한다. 화면 전환 직전 초안 저장에 실패하면 이동을 중단한다. 서버의 서울 운동일을 열린 세션에 고정하고 자정에 draft ID를 바꾸지 않는다.
- 기존 get_routine, prepare_save, commit_save의 필수 인자와 응답은 유지한다. 신규 동작은 별도 버전의 세션 시작/열기/초안/미리보기/종료/목록 계약으로 추가하고 commit은 기존 토큰 기반 확인을 재사용한다. 구 클라이언트의 요청을 임의의 열린 세션에 넣지 않는다. 신규 세션 조작은 웹·Flutter에 한정한다. 추가 MCP 도구·권한은 보류하고 기존 MCP 호출만 회귀 검증한다.
- v1 저장은 전환 후에도 날짜별 독립 호환 경로로 유지한다. 원래 키의 중복·충돌과 기존 토큰을 보존하고 동일 트랜잭션에서 이관 형태로 반영한다. native와 일자·종목 키가 겹쳐 후속 수행인지 재시도인지 구분할 수 없는 **신규 v1 쓰기**는 기존 오류 형식으로 세션 선택을 요구한다. 완료 토큰 재전송과 원래 v1 동일 행은 기존 결과 우선이다. 기록 유실 또는 자동 중복 허용을 피하기 위한 신규 상황의 계약 확장이다.
- 각 어댑터 → NeonWorkoutService → 공통 기록 조회/쓰기 인터페이스 → PostgreSQL. 합성 dev/server.py는 같은 인터페이스에 합성 actor·임시 저장소만 주입한다. 동일 응답의 일반·기구·세션 이력은 단일 읽기 스냅샷으로 얻는다. 기존 이름/슬롯 조회, 버전 복원, 점검·채팅·일반 MCP의 제안 승인 권한을 유지한다.

#### 합성 요청 예시와 관찰 지점

아래 이름은 어댑터 사이에서 합의할 논리 동작이다. 기존 공개 엔드포인트에는 새 필드를 강제하지 않는다. S1·E1 등은 설명용 별칭이다.

| 논리 동작 | 요청에서 확인할 값 | 성공 시 결과 또는 충돌 |
|---|---|---|
| start / resume | start_key, routine_id, 기록 방식(나중에 기록은 초안 단계에서 운동일 생략 가능) 또는 기존 session_id | 최초 시작에 S1, 서울 운동일, 실시간 시작 시각(사후 기록은 미상), 고정 버전, session_revision 0. 재시도는 자정을 지나도 같은 S1의 최초 시작 정보와 현재 상태 반환. |
| save_draft | S1, 직전 draft_revision, 편집 내용 | draft_revision 3, 서버가 확인한 E1·E2. 오래된 입력은 현재 revision으로 재조회한다. |
| preview | S1, session_revision 0, draft_revision 3, [E1] | E1의 세트·단위·메모 및 예상 반영 목록과 토큰 T1만 반환한다. |
| commit | T1 | S1, [E1], session_revision 1, draft_revision 4. E2는 초안에 남는다. |
| preview → commit | S1, 1, 4, [E2] → T2 | S1, [E2], session_revision 2, draft_revision 5. 이후 T1 재전송은 최초 응답이며 화면은 최신 revision을 다시 읽는다. |
| close | S1, session_revision 2, draft_revision 5 | 미확정 입력이 없으면 실시간 종료와 닫기 처리 시각 구분, closed, session_revision 3. 실패하면 입력 보존, 마지막 승인 재실행 없음. |
| history | 종목 또는 슬롯·기구, 날짜 범위, 선택 session_id | 날짜별 세션 목록, 실제 시각·순서 미상 표시, 세트 단위와 귀속을 함께 반환한다. |

빈 선택·중복 ID·세션 혼합은 미리보기 전에 거절한다. 새 계약에서 소유권 실패는 존재 여부를 숨긴다. 만료는 재미리보기, 오래된 revision은 새로고침, 날짜만으로 모호한 입력은 세션 선택으로 안내한다. 기존 v1 오류 응답 형식은 그대로 유지한다. 종료 시점의 AI 평가 장애가 저장 결과를 되돌리지 않도록 확정과 평가를 분리한다.

### 분석 입력과 시간의 의미

- 운동량은 승인된 수행을 한 번씩 포함한다. open의 확정분은 이력·운동량에 즉시 보이고 진행 중으로 표시한다. 종료 평가·완료 세션 수는 closed만, 운동일은 대상 부위의 확정 날짜 DISTINCT로 센다. 이관분은 날짜·운동량에 포함하되 실제 세션 수 미상으로 분리한다. 계획 횟수는 별도다. 초안·취소분은 전부 제외한다.
#### DB30-01 · 이관 호환성과 단위

판정 범위는 조회 대상 종목·슬롯·기구의 분석 이력이다. 같은 계정의 다른 운동을 저장해도 해당 이력의 분석 방식을 바꾸지 않는다.

| 입력 | 화면·목표·진행 | 점검·추천 |
|---|---|---|
| 이관분만 | 기존 날짜·동률·goal·progress 결과 보존. 미기재 45.36과 100lb의 30→31회는 기존 delta +1을 유지하되 단위는 미기재로 표시 | 기존 tracks의 미기재와 mass 분리 유지. 과거 비교 횟수는 관찰 수로만 표시하고 미상 세션 수를 확정하지 않는다 |
| native만 | 명시 kg/lb만 기존 환산으로 비교한다. 45.36kg과 100lb는 같은 중량이다. 미기재끼리는 같은 척도의 반복 관찰만 표시하며 맨몸·미기록·부분 누락도 분리한다 | 미기재는 중량·증량·하락 추천에 부적격. 확인된 단위 또는 별도 맨몸 기준만 사용 |
| 혼합 | 이관·신규를 모두 표시하고 출처와 비교 불가 사유를 붙인다. 이관만의 호환 결과는 별도 구간에 보존한다. 실제 최신을 모르면 후보를 표시하고 목표 변경을 보류한다 | 과거 경계 미상과 native 사이에는 delta·증량·PR·추세를 만들지 않는다. 신규 비교군만 독립 표본에 포함한다 |

기존 기록의 원문·배열·단위·숫자는 재저장하지 않는다. 보정은 F-008에 남긴다. 기존 점검의 완료 8주+이번 주와 선택 종목의 추가 과거 이력을 유지한다. 동일 루틴·날짜·명시 슬롯·기구의 이관 사본만 기구 원본 우선으로 해소한다. native 수행은 모두 보존한다. 이관만의 snapshot과 지문은 불변이다. 신규 지문에는 세션별 묶음·상태·시각·순번·비교 조건·정책을 정규화해 포함하고 기술 ID·백필 시각과 조회 순열은 제외한다.

#### DB30-03 · 무엇을 한 번으로 셀 것인가

승인된 수행 ID별로 한 번, 각 유효 세트와 반복은 모두 센다. 운동량은 단위·기구별로 원 중량×반복을 합산하며 미상은 별도 표시한다. 실제 세션은 확정 수행이 있는 native ID의 서로 다른 수(open/closed 구분), 운동일은 서울 운동일의 서로 다른 수다. 이관 부모는 실제 세션 수 미상이다. 장기 분석은 open과 closed 모두에서 비교 가능한 native 확정 수행을 서울 운동일로 묶는다.

같은 owner·종목·슬롯·기구·루틴 버전(v0 보관본 포함)·목표 세트 K·반복 범위·단위 분류·앞 K세트 환산 중량 벡터별로 나눈다. 목표 미완료·부분 누락은 비교에서 제외한다. 같은 비교군에서 서울 운동일 하나가 주는 표본은 세션 수와 무관하게 최대 하나다. 한 세션 안의 다른 기구·중량은 따로 표시하고 서로 증량으로 해석하지 않는다. 증량은 서로 다른 세션에서 중량 외 조건이 같고 선후가 확실한 경우에만 기존 상단→새 중량 하단 규칙을 적용한다.

| 같은 조건의 앞 K세트 총반복 | 30→36→24 | 36→27 | 장단점 |
|---|---:|---:|---|
| 첫 수행 | 30 | 36 | 재시도 영향이 작지만 순서 확인 필요 |
| **최고 수행 · 사용자 선택** | **36** | **36** | 실제 최고 성과를 보존하지만 시도가 많은 날에 유리 |
| 중앙값 | 30 | 31.5 | 이상값 영향이 작지만 실제 수행과 다를 수 있음 |
| 복수 수행일 제외 | 0표본 | 0표본 | 선택 편향을 피하나 정상 정보 손실 |

세션별 최고는 같은 세션·비교군 안의 최고 총반복이다. 일별 최고는 그날 같은 비교군의 세션별 최고 중 최대다. 두 값과 실제 최신, 총운동량, 운동일 수를 별도 필드로 반환한다. 일별 최고값은 비교 대상 한 수행의 앞 K세트 총반복 최대다. 세트별 최고를 조합하지 않는다. 같은 날 30→36→24이면 최근 24, 대표 36, 총 90이다. 저녁 다른 세션에서 27을 더하면 세션별 최고 [36,27], 최근 27, 일별 대표 36, 총 117이다. 최고 동점도 한 표본이며 시도 수를 병기한다. 동점 후보별 순서·상단 달성 결과가 다르면 그 판단만 보류한다. 승인 커밋마다 해당 일자의 대표를 재계산한다. 초안·종료·재전송은 추가 표본을 만들지 않는다.

신규 경로의 오늘 목표는 해당 서울 운동일 이전 이력에서 산출한 최초 목표를 계정·운동일·루틴 버전·종목/슬롯·기구별로 고정한다. 뒤늦게 과거 기록을 추가해도 이미 제시한 목표를 바꾸지 않는다. 당일 승인으로 목표를 다시 올리거나 내리지 않는다. 같은 날 새 세션·재접속에서도 유지하고 다음 운동일에 전일까지의 확정분을 반영한다. 자정을 넘긴 기존 세션은 시작 운동일의 목표를 유지한다.

일별 대표를 서울 운동일 순으로 정렬하고 기존 28일 공백·신선도, 최근 운동일 기준 42일 포함 경계, 4/6표본·중앙값·최소 5% 기준과 마지막 두 값 조건을 적용한다. 하락에는 서로 다른 비교 가능 운동일 6개 이상이 필요하다. 40kg에서 이틀에 각각 36/36/36, 27/27/27이면 2세션이든 6세션이든 [36,27]로 수집 중이다. 같은 배열을 서로 다른 6일에 수행하면 정상 down이다. 단순 횟수 기반 추천도 같은 일별 대표를 사용한다.

#### DB30-04 · 표시 순서와 실제 최신

화면의 세션 목록은 운동일·시작 시각·세션 ID, 내부는 실제 순번·performed_at·수행 ID로 안정 정렬한다(오름차순 미상 먼저, 최근 목록 역순, 세트는 항상 순번순). 표시 순서를 분석 입력의 선후로 쓰지 않는다.

- 실제 선후는 데이터 사전 DB30-13에 따라 서버에서 기록한 실시간 완료 또는 직접 지정한 수행 시각, 같은 세션 내 실제 순번, 또는 겹치지 않는 실제 시간 구간으로 증명한다. 절대 시각을 사용하고 자정이 지나도 운동일은 고정한다. 세션 시작만으로 다른 세션보다 먼저 수행했다고 추정하지 않는다. 서로 모순되거나 순환하는 입력은 거절한다.
- A 08시 시작·20시 수행, B 19시 시작·19:30 수행이면 최신은 A다. 시각 동률·누락·구간 중첩에서 다른 증거도 없으면 ‘최근 순서 미상’으로 표시한다. 지연 수신은 선후 근거에서 제외하고 명시적 실제 순번을 자동 시각보다 우선한다. 실제 순번과 양립하면 승인·종료를 허용한다. 계획·저장 시각·UUID·배열은 증거가 아니다. 최신이 유일하면 그 실제 수행을 보여 주고, 비교에 필요한 순서가 불명확하면 순서에 의존하는 차기 목표·개인기록(PR)·추세·추천을 보류한다. 같은 운동일 안의 선후 미상은 날짜가 확실한 일별 최대 계산을 막지 않는다. 실제 최신과 운동일 최고값은 별도 필드로 전달한다.

#### DB30-05 · Python에서 승인 후보까지

1. Python tracks와 여섯 축에서 비교군별 관찰 수, 독립 표본 수, 비교 가능 여부, 운동일 순서와 개별 수행 선후 확정 여부를 각각 구분하고, 장기 추세 가능 여부, 하락 허용 여부와 보류 이유를 계산한다. 하락 허용은 위 독립성·단위·운동일 순서·기간 조건과 실제 down을 모두 만족할 때만 참이다. 기존 이관 전용 화면의 추세를 신규 하락 근거로 승격하지 않는다.
2. select_science와 project는 같은 판정을 사용한다. 미충족 시 하락 신호와 하락 전용 문헌을 제외한다. 원 관찰은 화면에 남기고 model_request에서 관찰과 추세 사실 ID를 분리한다. 비교 배열에는 독립 대표값만 허용하며 장기 판단 불가 시 장기 배열을 생략한다. 유효한 단기 비교 쌍은 별도 근거로 유지한다. 모델에는 별칭과 허용 사실만 제공한다.
3. 기존 resolve → citations → assess_change → check_performance에서 서버가 발급한 대상·기구·비교군·근거 종류별 허용 변경과 인용 사실 ID·값·단위·문헌을 대조한다. 신규 세션용 합성 계약에서 reason은 서버가 허용한 구조화 사유 코드로 제한하고 설명·불확실성은 서버가 렌더링한다. 자유문이나 미등록 코드로 하락을 우회할 수 없도록 keep/directions/defer도 검사한다. 기존 합성 회귀와 응답 형식은 기존 검증 경로에 유지하고 신규 경로의 구형 응답 우회는 거부한다.
4. 하락 사유의 휴식·세트·반복 변경은 같은 대상의 검증된 하락 사실 인용이 필수다. 다른 사유도 그 사유만으로 변경 종류·방향을 지지해야 한다. 다른 기구의 down이나 문헌만으로 허용하지 않는다. 위조·형식 오류는 무효, 유효 형식의 근거 부족은 defer 및 의존 후보 제외다. 독립적인 정상 배치 후보는 유지한다. 미리보기에서 지문·권한·선택을 재검증하고 승인 전 적용 0건을 확인한다. 등록 합성 fixture와 모의 응답만 사용하며 실제 송신은 없다.
5. Python은 요청 지문에 연결한 근거 원본에서 인용 ID·값·단위·기간·대상·문헌과 비교 가능 운동일 수를 다시 확인한다. 모델이 보고한 표본 수나 충분성은 신뢰하지 않는다. proposed_value로 형식·범위·반복 하한≤상한을 검사하고 기준 루틴의 before와 after로 차이와 방향을 다시 구한다. 서버가 사유·대상별로 허용한 수치와 방향이 모두 맞아야 한다. 반복 범위는 양 끝의 변화를 각각 대조한다. 한쪽만 역방향이어도 보류한다. 무변경·형식 오류·위조는 무효다. 허용할 수치가 정의되지 않았거나 근거가 부족하면 보류한다. TC-68의 165초는 합성 허용값이며 보편적인 최적치로 간주하지 않는다.
6. **DB30-10 · 공유 목표**. 서버가 기준 루틴에서 변경 대상 슬롯의 모든 유효 기구와 각 기구의 관련 비교군을 확정한다. 모델의 인용 목록으로 대상을 좁힐 수 없다. 하락에 근거한 공통 휴식·세트·반복 변경은 모든 기구의 관련 비교군이 각각 하락 허용이고 그 근거를 모두 인용해야 한다. 하나라도 상승·미상·근거 부족·인용 누락이면 Python은 공유 후보를 생성하지 않고, 모의 응답 검증은 해당 변경과 의존 후보를 defer 처리한다. 미리보기에서도 같은 범위를 재확인한다. 모든 기구가 하락해도 기존 연구·방향·범위·권한 검사는 그대로 적용한다. 다른 독립 근거는 별도로 판단한다.

## 3. 데이터 이전 절차

1. **기준선** · GitHub 코드에서 확인한 구조와 승인된 대상의 실제 스키마, 마이그레이션 이력, 프런트·MCP·Drive 도구 등 모든 쓰기 주체를 대조한다. 운영 조회 전 권한과 범위부터 확정한다. 사전 점검은 합성 자료로 수행한다. 실제 이전 전 백업의 격리 복구와 원본별 합계 재현에 성공해야 한다.
2. **추가만 하는 변경** · 별도 관리 작업에서 버전·체크섬이 있는 변경 단위를 적용한다. 선행 버전, 이미 적용한 동일 체크섬, 동시 실행 잠금을 확인한다. 같은 버전 다른 정의는 중단한다. 앱 시작 시 기존 `initialize()`에서 장시간 백필하지 않는다. 점검 테이블 미설치 또는 점검 초기화 장애 시 기본 운동 경로를 유지한다.
3. **새 기록 보호** · 기존 읽기를 사용한 채 새 쓰기 지원 버전을 모든 작성자에 먼저 보급한다. 계정 잠금 → 승인 조건 확인 → 기존 확정 행 → 새 기술 부모·수행·세트 → 기존 토큰 결과를 같은 트랜잭션에서 처리한다. 어느 하나 실패하면 모두 취소한다. 이전 도구를 갱신할 수 없다면 실행을 멈추고 전환 전 해당 구간을 재대조한다. 이 조건이 불가능하면 새 조회 전환을 보류한다.
4. **과거 기록 채우기** · 소유자와 원본 종류별로 원래 기본키 순서의 작은 묶음을 처리한다. 묶음 커밋과 체크포인트를 한 트랜잭션에 둔다. 동일 원본 키의 동일 변환은 재사용한다. 값이 다르면 덮어쓰기를 막고 원인과 건수만 기록한다. 세트 수 불일치·잘못된 값은 원본을 남기고 해당 계정 전환을 보류한다. 단위 미상·미분류·버전 미상은 명시적인 정상 상태다.
5. **대조** · 날짜 커서 뒤로 들어온 과거 날짜 운동까지 양방향 키 차집합으로 재검사한다. 같은 읽기 스냅샷에서 원본 종류별·계정별·날짜별 행 수, 세트 수, 순서, 원 단위·중량·반복, 맨몸·미상 구분, 기구, 출처를 비교한다. 무게 합계만으로 합격시키지 않는다. 원래 일자·메모·표시 문자열·초안·버전·토큰 결과의 보존도 확인한다. 로그는 집계와 합성 반례만 허용한다.
6. **전환** · 원본이 있는 키의 누락, 원본 없는 행, 불일치, 미해결 오류가 모두 0인 계정만 새 읽기를 시험한다. 마지막 운동일, 이력, 오늘 목표, 추세, 여섯 축, 미리보기 결과 및 동일 계정에서 분석 전후 지문을 비교한다. 동시 저장은 동일 스냅샷 또는 짧은 계정 잠금 아래 마지막 대조와 전환을 직렬화한다. 데이터 조회 오류 시 기존 경로로 요청 전체를 재조회한다. 두 결과를 단순 합산하지 않는다.
7. **조회 단계의 복구** · 새 조회를 끄고 기존 읽기를 확인한 뒤 호환 쓰기를 해제한다. 전역 권한 차단 전 구버전에서 새 기록을 확정하고 초안을 갱신한 뒤 다시 신버전으로 진입하면 재대조가 끝날 때까지 기존 읽기를 유지한다. 이미 처리한 토큰은 최초 결과를 재사용한다. 이전 실패를 이유로 전환 이후 저장된 기록을 과거 백업으로 덮어쓰지 않는다. 원본 삭제·구형 쓰기 종료·물리 DB 이전은 각각 별도 승인과 복구 설계가 필요하다.

8. **세션 원본 전환** · 계정별로 모든 쓰기 주체(Drive 포함)의 모드 인식과 이관본 동기화, DB30-06의 전역 권한 차단 증명, 데이터 사전 DB30-15의 모든 자격을 충족한 이전 안정판 및 복원본을 확보한다. 잠금 안에서 마지막 대조와 mode/epoch 갱신을 한 번에 한다. [데이터 사전](evidence/wo-db-01/DATA-MODEL.md)의 역할 분리·기존 연결 배출을 완료하지 못하거나 구 서버의 직접 쓰기가 남으면 활성화하지 않는다. v1 미사용 토큰은 기존 조건과 충돌을 재검사하고 v2로 재해석하지 않는다. 이후 native 쓰기의 유일한 원본은 세션·수행·세트다. 기존 두 테이블에 두 번째 운동을 억지로 복제하지 않는다. 읽기는 이전 완료한 이관본과 native를 함께 사용하고 구 행을 중복 합산하지 않는다.
9. **전환 후 장애** · 새 쓰기와 시작을 일시 중단하고 이미 처리한 결과·미완료 초안·확정 행을 대조한다. 완료 영수증 재전송·원 세션 복구·운동일 정정 이력까지 검증한 DB30-15 적합판으로만 복구한다. 미충족 시 검증된 읽기만 허용하고 안전한 조회가 불가능하면 중단한다. 장애 시 구형 날짜 전용 조회로 자동 전환하지 않는다. 양방향 차이 0, 복구 후 동일 토큰 재시도·이력 검증 후에만 재개한다. 구 키로 표현할 수 없는 기록은 절대 제거·병합하지 않는다.
10. **안정화 이후** · 구 클라이언트 사용 종료, 외부 쓰기 0, 원문·메모·출처 독립 복구, 원본 FK 대체와 복구 리허설을 확인한 후 정리 여부를 별도 승인받는다. 이번 작업에는 삭제가 없다.

## 4. BACKLOG와 기능별 확장

| 근거와 현재 상태 | DB에 지금 남겨야 할 정보 | 해당 기능을 승인할 때 추가 검토 |
|---|---|---|
| [IDEA-003 · 프리셋](../proposals/workout-routine-presets.md) · [#19](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/19) 보류 | 전체 루틴 스냅샷, 버전 0, 루틴/슬롯/기구 ID, 제거된 선택지 이력과 초안 | 계정별 preset ID, 이름, 불변 revision과 저장 구성. A→B→A 전환은 기존 미리보기·승인 후 새 루틴 버전을 만든다. 동명이지만 다른 루틴의 초안 귀속부터 정한다. |
| [IDEA-004 · 버튼형 AI](../proposals/workout-embedded-ai-agents.md) · [#20](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/20), [F-009](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/23) | 확정 기록과 목표·기구·단위·관찰 기간의 구분. 현재 목표/우선 부위/계획은 점검 요청 입력이다. | 종목 목표와 주간 분석에 필요하면 목표 이력·유효기간·계획 세션을 추가한다. 운동 종료 평가는 닫힌 세션의 수행 목록을 사용하고 실제 시각·순서 미상은 제한으로 표시한다. 실제 휴식, RIR/RPE는 수집과 사용 목적을 먼저 합의한다. |
| [F-008](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/22) · 단위 미기재 | kg/lb 원값과 미기재 상태 보존. 보정 전후 분석을 분리한다. | 별도 승인 시 사용자 확인 기반 정정 이력과 재분석 정책. 현재 추천 허용 기준은 이 작업에서 바꾸지 않는다. |
| [#16 · 운동과학](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/16) | main의 Python 종목 분류와 JSON 연구 자료를 기준으로 한다. [#14](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/14)는 8969a76으로 병합됐다. #12·13은 비교용이다. | 종목 식별자, 별칭·주동근·보조근·동작·기구 유형의 버전 관리. 기구 유형과 브랜드·개별 장비 ID를 분리한다. 새 매핑은 #14의 별칭·유형과 1:1 대조한다. |
| [IDEA-002](../proposals/workout-hybrid-routing.md) · [#18](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/18), [AI-04 실험 #21](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/21) | 현재 승인 출처·계정·멱등성 유지. #10의 합성 추천은 병합됐다. | 라우팅 자체에는 신규 개인 데이터 테이블이 필요 없다. 합성 평가와 개인 자료를 분리한다. 장기 추천 이력 저장은 목적·삭제 주기·동의 범위부터 결정한다. |
| [개발 원장 #15](../proposals/development-task-ledger.md)·[IDEA-001 #17](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/17) | GitHub에서 개발 상태를 관리한다. | 운동 DB의 데이터 모델에서 제외한다. |

## 5. 완료 기준과 검증

| 불변 조건 / AC | 관측 조건 | 연결 사례 |
|---|---|---|
| I-1 / AC-1 | 동일 발급자·주체만 계정 공유. 타 계정 읽기·쓰기·토큰 효과 0 | TC-1, 2 |
| I-2 / AC-2 | 원본 키별 공통 기록 1건, 기구별 구분과 기존 충돌 판정 보존 | TC-3, 4, 5 |
| I-3 / AC-3 | 세트 순서와 수치·단위·누락 의미 보존. 변환 불가능한 행이 있으면 전환 중단 | TC-6, 7, 8, 9 |
| I-4 / AC-4 | 초안 revision, 승인·만료·재시도, 복원 이력 보존 | TC-10~13, 49 |
| I-5 / AC-5 | 기존 이력·목표·마지막 운동일·분석·선택 결과 일치 | TC-14~16, 47 |
| I-6 / AC-6 | 중단·재개·동시 쓰기 후 누락과 중복 0, 세션 쓰기 전 구버전 복귀 가능 | TC-17, 18, 19, 20 |
| I-7 / AC-7 | 격리 개발 환경과 보안 경계 보존, 개인 자료 외부 호출 0 | TC-21, 22 |
| I-8 / AC-8 | 신규 구조 적용 재실행과 점검 장애 격리 가능 | TC-23, 24 |
| I-9 / AC-9 | 세션·수행·세트 계정 FK 및 같은 날 복수 저장, 원본 미상 보존 | TC-25~29, 63~65, 67, 69~70, 73, 75, 77 |
| I-10 / AC-10 | 종목별 누적 승인·재시도·동시성·종료 | TC-30~35, 50~51, 63, 65~67, 69~78 |
| I-11 / AC-11 | 세션 이력·장기 판단·기구별 근거·시간 경계 분리 | TC-36~41, 48, 52~58, 61~70, 72~75, 77~78 |
| I-12 / AC-12 | 전환 전후 복구, 세 플랫폼·기존 요청 호환 | TC-42~46, 59~60, 63, 65, 69, 76 |

- **동등 분할** · TC-3~9 및 14에서 일반·기구·Drive 출처, 명시·미상 단위, 맨몸·미기록·혼합 중량과 손상 행을 구분한다.
- **경계값** · TC-8·10~12·15에서 목표 세트 1~5, 실제 저장 세트 1~20, 반복 1~500의 바로 전·경계·직후, 15분 전후, 서울 날짜 경계와 8주 바깥 이력을 확인한다. 현재 서버의 허용 범위가 과거 데이터의 삭제 기준이 되지 않게 한다.
- **속성 기반** · TC-6·7·17·19에 합성 입력 100개를 시드 12012로 생성한다. 동일 중량 단일값을 반복 배열로 펼친 결과, 원래 배열의 순서, 백필을 두 번 한 결과와 한 번 한 결과를 독립 기대표와 비교한다. 실패 시 시드·입력 번호·최소 합성 반례를 남긴다.
- **조합** · TC-1~5·18에서 소유자 2 × 일반/기구 A/기구 B 3 × 단위 kg/lb/미기재 3 × 신규/동일 재시도/다른 값 충돌 3 = 54조합을 전수 검사한다. 다른 값은 반복수 하나만 변경한다. Drive의 별도 입력 형식과 기구가 없는 행에는 가짜 장비 ID를 넣지 않는다. 모든 조합에서 다른 계정의 원본·파생 행 변경 0을 확인한다.

B안은 기존 8 AC와 24 TC의 원문과 기대를 보존한다. TC-3~5의 일자 키는 v1과 이관에 적용하고 TC-19의 구버전 왕복은 새 조회 단계에서 검증한다. TC-25 이후는 추가 계약이다. TC-42~46에서 native 전환 이후의 더 엄격한 복구 조건을 따로 검증한다. AC-9~12의 상세 입력·행위·결과·부작용은 [동일 테스트 계약](evidence/wo-db-01/workout-database-foundation.tests.json)의 해당 번호에 고정한다.

- 네 기법 모두 applicable. I-9~12 동등 분할은 v1/이관/native, 시작 재시도/다른 입력/새 운동, 실제 순서/미상, open/closed/cancelled, 같은/다른 owner다. 경계는 0·1·2 수행, 1회 재시도, 자정 직전·당일·직후, 종료 직전·직후, 서로 다른 날과 하루 안 6개 수행을 쓴다.
- TC-25·30~35·38의 추가 속성 검사는 seed 12013, 100개 합성 명령열(세션 1~3개, 수행 1~5개, 동일 전송 0~3회)을 사용한다. 승인 ID별 최초 성공만 독립 장부에 적어 최종 세트와 대조한다. 전송 복제와 조회 행 순열로 합계·세션 귀속·확정 결과가 달라지면 실패다. 시드·번호·최소 반례를 남긴다.
- TC-30~35 조합은 계정 본인/타인 × open/closed × 미처리 유효/만료/처리 완료 토큰 × 일치/오래된 초안 × 동일/다른 기구의 48조합이다. 다른 기구는 발급 당시와 다른 현재 초안 선택을 뜻하며 revision이 같아도 내용 불일치는 거절하는 음성 fixture다. 타인은 항상 차단, 본인의 완료 토큰은 최초 결과만 반환, 미처리는 전제 모두 충족 시 한 번만 쓴다. 경합은 두 순서를 각각 재생한다.

테스트 계약 초안의 12개 범주는 모두 적용한다. JSON의 RED 기대는 구현 시 검증할 분류다. 실제 결과는 미실행이다. [개발 절차](../DEVELOPMENT_WORKFLOW.md)에 따라 G1 문서는 활성 manifest 밖에서 관리한다. 구현 합의 후 실행 가능한 사례만 실제 pytest 노드·단언과 연결해 명세와 최초 테스트를 순서대로 고정한다. 기존 점검·기구·Drive 회귀를 보존한다.

### PR #30 결함 추적 · 최초 검토 8fd7474

기준 main 5dfb1d4의 파일은 workout-mcp 기준이다. 아래는 G2에서 관찰할 단언이다. 기존 12 AC와 46 TC는 유지한다. TC-25·36·37은 선후·독립성 전제를 명시했고 TC-43은 초안과 복구판을 명시했다. 기존 기대 결과 삭제는 없다.

| 결함과 이전 가정 → 수정 이유 | AC / TC | 기존 코드와 관찰할 값 |
|---|---|---|
| DB30-01 (DB-02) 일괄 단위 비교 → 경로별 호환 | 5·11 / 7·39·47~48 | backend/progress.py 44~62, routine_review_metrics.py 117~127, tests/test_progress.py 98~100. 원값·delta·비교군·모의 요청 |
| DB30-02 (DB-01) 접두사 분류 → 임의 ID 보존 | 4·10·12 / 27·44·49~51 | backend/service.py 92~102, postgres_store.py 99~141. 저장소별 행·revision·확정 ID |
| DB30-03 수행별 표본 → 서울 운동일 최고 | 11 / 36~37·52~54·62 | backend/progress.py 151~207, routine_review_metrics.py 125~148. 관찰 수·대표값·표본 수·중앙값 |
| DB30-04 시작 순서 → 실제 수행 증거 | 11 / 25·38·41·55~56·63~67 | backend/neon_service.py 68~87, progress.py 130~149. 최신·목표·PR·지문 |
| DB30-05 상태만 보류 → 사유와 후보 검증 | 11 / 36·39·57~58·68 | backend/routine_review_ai04_projection.py 147~167, routine_review_science.py 50~73, routine_review_ai04_validation.py 44~63·88~97·137~246. 요청 사실·문헌·보류·선택 가능 ID |
| DB30-06 앱의 모드 검사 → DB 권한 차단 | 6·12 / 18~20·42~44·59~60 | backend/postgres_store.py 271~324, scripts/import_drive.py 76~109. 실제 역할별 거부·원본과 파생 키·토큰 결과 |
| DB30-10 (최초 e78691f, P1) 한 기구 근거 → 공유 대상 전부 검증 | 11 / 61 | tests/test_routine_review_analysis.py 97~118, backend/routine_review_analysis.py 187~204, backend/routine_review_ai04_validation.py 137~198. 상반된 방향 양 순서에서 공유 후보 0, 전부 하락 시 정상 대조 |
| DB30-11 (9f1c0d0, P1) 새 세션으로 이동 불가 → 원 세션 전용 복구 | 9·10·11 / 33·51·70~71 | backend/postgres_store.py 271~324의 승인 잠금과 버전 검사 경계. 당시 ID·시각·버전 보존, 동시 이동 또는 복구 한 번 |
| DB30-12 (9f1c0d0, P1) 최초 수신만으로 실시간 판정 불가 → 전송 상태와 영수증 | 9·10·11 / 63·67·72~73 | backend/postgres_store.py 99~141의 변경 가능한 초안과 승인 결과를 구분. 최초 완료 근거·재전송 결과·변경 0건 |
| DB30-13 (58132fe, P1) 수신 표시값 역전 → 확인된 순번 우선 | 10·11 / 56·72·74 | backend/progress.py 183~207. 동률·미상·명시 순번 시 최신 후보, 승인·종료 결과 |
| DB30-14 (58132fe, P1) 버전 변경 뒤 최초 지정만 허용 → 첫 승인 전까지 정정 | 9·10·11 / 69·71·75 | backend/postgres_store.py 99~141·271~298. 원 지문과 정정 내역, 양 revision, 선행 승인 결과 |
| DB30-15 (58132fe, P1) 조회·초안·승인만 지원 → 모든 신규 상태 재현 요구 | 10·12 / 43·60·73·76 | backend/postgres_store.py 271~298, tests/compatibility_roundtrip.py. 영수증·복구 토큰 결과와 재개 차단 |
| DB30-16 (5e00113, P1) 시각 미상인 완료와 미완료 혼동 → 서버 원 영수증으로 이동 자격 검사 | 9·10·11 / 51·70·72·74·76~78 | backend/postgres_store.py 99~141·271~298. 이동 전후 원 ID·최초 수신·양 revision·복구 결과, 미완료 이동 1건 |

TC-43은 기존 복귀 검증에 DB30-15의 자격을 추가한다. TC-71·72는 버전 변경 뒤 날짜 정정과 독립 순번 조합을 TC-74·75로 확장한다.

TC-51의 유효 이동은 보존한다. 시간 역전으로 이동이 불가능할 때 새 복구 승인을 추가했다. 사용자 요청으로 TC-63·67·72~74·76~78에서 시간 인증과 초 단위 허용 경계를 제거했다. 서버 수신과 지연 표시를 사용하고 중복 방지·원본 복구·계정 격리를 보존한다.

기존 DB-03은 TC-51, DB-04는 TC-43으로 보완한다. DB30-07~09 및 IDEA-005는 제외한다. 5265952 이후 사용자 결정으로 TC-53은 이틀 6세션 down에서 2일 판단 보류로, TC-54는 open 제외에서 승인 즉시 반영으로 변경했다. 같은 날 재시도가 표본을 부풀리지 않고 종료 누락으로 기록이 빠지지 않게 한다. TC-36·37·52·55·57·61은 일별 대표와 실제 최신을 분리한다. TC-41·44·45는 기존 MCP 호환을 보존하고 신규 세션 조작을 웹·Flutter로 한정한다. TC-69는 날짜 없는 초안과 날짜 확정 경합을 다룬다. TC-62~67은 당일 목표 유지, 자동 완료·사후 직접 지정·미상, 과거 입력과 지연 재전송을 추가한다. TC-57·61에서 시각이 미상인 하루 6건은 1표본이라 보류한다. TC-66에서 날짜가 분명한 6일은 시각이 없어도 일별 비교를 허용한다.

TC-54는 seed 12013의 명령열에서 같은 조건의 수행을 복제·순열 변경해 최대값과 독립 수를 별도 장부와 비교한다. TC-57은 4개 부적격 조건 × 3변경 = 12개를 모두 검사하고 위조·의존·정상 대조를 별도로 둔다. TC-59는 구 서버와 Drive 역할 각각 기존/새 연결 × INSERT/UPDATE를 격리 DB에서 전수 검사한다. 권한·연결 오류가 아닌 단순 중복 키 실패는 통과가 아니다.

### 검증 관문과 출시 판단

- 합성 일회용 PostgreSQL·Chromium에서 `workout-mcp` 기준 `python -m pytest -q tests`, 루트의 `python -m dev.test_suite`, `./scripts/security-check.sh`, `python -m unittest discover -s security`, `git diff --check`를 실행한다. 구버전→후보→구버전의 기존 호환 시험에 세트·초안·토큰·버전 대조를 추가한다. 기존 [호환 시험](../../workout-mcp/tests/compatibility_roundtrip.py)의 행 수 확인만으로 신규 이전을 승인하지 않는다.
- 실제 GitHub Actions의 하네스·보안·Workout·Flutter 보존 사례와 `flutter analyze --no-pub`를 확인한다. Android·iOS 합성 기기 저장·재조회는 별도 관문으로 기록한다. 실제 외부 모델 실험과 개인 데이터 전송은 범위 밖이다.
- 출시 전에는 사용자당 기록 수와 동시 저장 수를 합의하고 작은 계정, 장기 계정, 편중 계정에 같은 워크로드를 재생한다. 최근 기록·주간 집계·점검·저장별 p50/p95, 읽은 행 수·실행 계획·잠금 대기·오류·저장 용량을 기존 경로와 비교한다. 느린 쿼리에만 인덱스를 추가하고 쓰기 비용을 재측정한다. 허용 지연·최대 중단 시간·복구 시점·비용 한도는 실측 전 확정한다. 보존/탈퇴 삭제, 백업 복구, 운영 권한과 장애 대응도 출시 관문으로 남긴다.

## 6. 구현 승인 전 확인과 인수인계

**사용자 결정 반영** · 날짜별 1회 제한을 신규 경로에서 해제한다. 세션 종료 일괄 승인 대신 종목마다 여러 번 승인한다. 그래프에는 당일 두 점을 유지한다. 기존 AC/TC의 v1 기대는 그대로 둔다. DB30-03은 사용자 선택에 따라 서울 운동일·동일 조건별 최고 총반복수를 확정 즉시 반영하고 오늘 목표는 유지한다. 날짜·시각 자동 기록과 웹·Flutter 우선 범위는 §1~2를 따른다. 최초 테스트 커밋·실행 매핑·제품 실행 증거는 아직 없다.

**제안 기본값** · 한 세션 한 루틴 버전, 여러 열린 세션은 명시적으로 선택, 미해결 초안이 있으면 종료 보류, 승인 후 수정은 새 기능으로 분리한다. 호환 키가 모호할 때는 v1 신규 저장을 막고 세션 선택을 안내한다. 사용자가 선택한 설계는 Python 구조화 근거와 Gemma 추천 사유 대조, DB 역할 분리와 허용된 저장 함수다. 검증은 모의 응답과 일회용 PostgreSQL로 한정한다. 제품·운영 적용은 승인되지 않았다.

**구현 순서** · G2에서 이 초안을 최신 main과 재대조하고 합의한 v2 요청·오류 예와 AC/TC를 확정한다. 실제 pytest 노드·단언은 그때 bindings에 연결하고 플랫폼 검증을 별도 관문으로 둔다. 명세 커밋 직후 테스트 전용 커밋에서 RED 또는 BASELINE_PASS를 기록한다. G3는 ① 현행 결과 고정·DDL 및 이관 리허설 ② 사본 조회·복귀 ③ 세션과 종목별 승인·동시성 ④ 웹·Flutter 연결과 기존 MCP 회귀 ⑤ AI 입력·추세 회귀 ⑥ 전환/장애 복구 모의 및 전체 CI 순서다. 권한·추론·운영 연결은 확장하지 않는다. G4는 분리된 독립 리뷰와 사용자 병합 판단이다.

**미확인** · 기존 데이터의 범위는 현재 PostgreSQL 자료로 제안한다. 미반영 Drive 원본과 SQLite 포함 여부, 실제 서버 버전·스키마·데이터량·권한·백업·다운타임·비용은 운영 승인 전 별도 확인한다. 이번 작업은 운영 DB 조회 없이 GitHub 소스와 로컬 초안만 대조했다. 제품·테스트 코드·DB·모델·배포·병합은 범위 밖이다. 기존 #12·13은 미병합 비교 후보로 재적용하지 않는다.

### 조사 근거와 인수인계

[AGENTS](../../AGENTS.md) · [역할](../AGENT_ROLES.md) · [워크플로우](../DEVELOPMENT_WORKFLOW.md) · [요구사항 INV-01~06·WO-01~03](../REQUIREMENTS.md) · [아키텍처](../ARCHITECTURE.md) · [기술 결정 DEC-04](../DECISIONS.md) · [테스트 정책](../TEST_POLICY.md) · [리뷰 정책](../REVIEW_POLICY.md) · [명세 양식](TEMPLATE.md) · [인수인계 양식](../CODEX_PROMPT_TEMPLATE.md). 기준 트리에서 별도 하위 AGENTS.md와 SKILL.md는 발견되지 않았다.

적용할 기존 계약은 [프로젝트 통합](workout-consolidation.md), [기구별 이력](workout-equipment-variants.md), [초안 동기화](workout-draft-routine-sync.md), [마지막 운동일](workout-routine-last-session.md), [루틴 점검](workout-routine-review.md), [합성 추천](workout-routine-ai-04.md)이다. 다음 구현 준비 시 최신 main과 운영 소스 차이를 다시 확인하고, G2 테스트 계약을 먼저 고정한다. 실제 승인 내역은 이 문서의 변경 이력과 후속 PR에 연결한다.

추가 적용 문서는 [운동과학 AC-8](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/docs/tasks/workout-science-catalog.md), [Python 전환](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/docs/tasks/workout-python311.md), [원장 규칙](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/docs/proposals/development-task-ledger.md)이다. 아래는 기준 SHA의 확인 위치이며 테스트 링크는 기존 소스 근거다.

| 영향 | GitHub 소스·행 | 확인 및 후속 검증 |
|---|---|---|
| 원본 키·owner | [postgres_store.py 28-97](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/postgres_store.py#L28-L97) | 일자 중복 검사를 v1에 한정하고 수행 ID를 추가한다. |
| 초안·저장 | [postgres_store.py 99-178](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/postgres_store.py#L99-L178) · [postgres_store.py 240-372](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/postgres_store.py#L240-L372) · [neon_service.py 109-142](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/neon_service.py#L109-L142) | 기구 초안 바인딩을 확인하고 native는 모든 선택에 적용한다. 기존 insert 대상과 전체 승인 payload를 구분한다. |
| 이력·목표 | [postgres_store.py 180-236](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/postgres_store.py#L180-L236) · [neon_service.py 49-87](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/neon_service.py#L49-L87) · [neon_service.py 223-263](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/neon_service.py#L223-L263) | 현재 일반은 날짜, 기구는 날짜·확정 시각을 쓴다. 날짜 동률과 이력 분기별 별도 연결을 점검한다. |
| 슬롯·버전 | [equipment.py 13-37](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/equipment.py#L13-L37) · [equipment_grouping.py 100-125](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/equipment_grouping.py#L100-L125) · [routines.py 73-100](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/routines.py#L73-L100) | 슬롯·기구 ID와 당시 계획을 보존한다. 그룹화·복원이 과거 수행 ID를 바꾸지 않는다. |
| 분석 입력 | [routine_review_store.py 72-111](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/routine_review_store.py#L72-L111) · [routine_review_metrics.py 32-71](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/routine_review_metrics.py#L32-L71) · [routine_review_metrics.py 95-148](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/routine_review_metrics.py#L95-L148) | 날짜 사전의 덮어쓰기를 이관 중복으로 한정한다. 버전 미상과 알려진 버전을 구분한다. |
| 분석 결과 | [routine_review_analysis.py 89-152](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/routine_review_analysis.py#L89-L152) · [progress.py 40-68](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/progress.py#L40-L68) · [progress.py 151-207](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/progress.py#L151-L207) · [routine_review_service.py 179-182](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/routine_review_service.py#L179-L182) | 세션과 날짜의 분모를 분리하고 비교일·표본·판정·지문을 함께 검증한다. |
| #14 통합 | [exercise_catalog.py 45-48](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/exercise_catalog.py#L45-L48) · [routine_review_science.py 35-85](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/routine_review_science.py#L35-L85) · [routine_review_ai04.py 70-95](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/routine_review_ai04.py#L70-L95) | 루틴에 머신과 프리웨이트가 함께 있어야 하는 조건을 브랜드 수로 대체하지 않는다. 기구 분리로 증량 신호가 달라지면 최종 문헌도 재확인한다. |
| 웹·MCP | [mcp_server.py 65-98](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/mcp_server.py#L65-L98) · [web.py 105-112](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/backend/web.py#L105-L112) · [widget.html 72-75](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/frontend/widget.html#L72-L75) · [widget.html 538-558](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/frontend/widget.html#L538-L558) | 동일 인증 경계에서 날짜 전환 전 초안을 저장하고 명시적인 세션 전환을 추가한다. |
| Flutter·합성 서버 | [workout_draft.dart 142-144](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/lib/features/workout/workout_draft.dart#L142-L144) · [workout_screen.dart 137-154](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/lib/features/workout/workout_screen.dart#L137-L154) · [server.py 160-190](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/dev/server.py#L160-L190) | 날짜 키와 기본일 결정 차이를 회귀로 보호한다. 합성 경로에는 실제 사용자 인증을 도입하지 않는다. |
| 누적 회귀 | [test_equipment.py 164-178](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/test_equipment.py#L164-L178) · [test_joined_equipment_dates.py 27-65](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/test_joined_equipment_dates.py#L27-L65) · [test_web.py 280-320](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/test_web.py#L280-L320) · [test_hosted_demo.py 107-120](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/test_hosted_demo.py#L107-L120) | 동시 확정·마지막 운동일·서울 자정·계정 분리 |
| 이전 재현 | [import_drive.py 76-107](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/scripts/import_drive.py#L76-L107) · [test_drive_import.py 59-74](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/test_drive_import.py#L59-L74) · [compatibility_roundtrip.py 65-90](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/compatibility_roundtrip.py#L65-L90) · [test_adapter.py 75-98](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/dev/tests/test_adapter.py#L75-L98) · [workout_flow_test.dart 85-99](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/integration_test/workout_flow_test.dart#L85-L99) | 재이관·응답 유실·신구 호환·합성 화면 확인 |
| 추세와 인용 | [test_progress.py 45-86](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/test_progress.py#L45-L86) · [test_routine_review_regressions.py 42-72](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/test_routine_review_regressions.py#L42-L72) · [test_science_equipment_progression.py 12-41](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/5dfb1d4d02d30e15dfb4f2e81eb8cc9d6ed90e20/workout-mcp/tests/test_science_equipment_progression.py#L12-L41) | 기간 경계, 증량·적응, 정상 대조군과 기구 분리 시 최종 문헌 제외 |
