# WO-ROUTINE-AI-04 · 운동과학 기반 Gemma 루틴 종합 점검

**상태는 구현 승인 대기다.** 대상은 `hos0ek71/hos0ek71-workout-mobile`, 작업 기준 main은 `3fbcb2215ca2c72ab1c8c0f2bd5f92846650331e`다. 최초 조사 기준 `70925990f5e9a7a5137017ec10a271aa95beff0c` 이후 PR #9가 병합되어 개발·리뷰 절차와 하네스 이력 선택 정책이 바뀌었다. Workout 제품 파일에는 변경이 없다. 목표는 같은 합성 기록을 보고 Gemma가 목표에 맞는 변경을 직접 만들고, 검증된 일부만 선택·승인할 수 있는지 확인하는 것이다.

## 기준과 승인

- [현재 분석 계약](workout-routine-review.md), [IDEA-004](../proposals/workout-embedded-ai-agents.md), [BACKLOG](../../BACKLOG.md), [개발 절차](../DEVELOPMENT_WORKFLOW.md), [하네스](../../dev-harness/README.md)가 기준이다. 루트 AGENTS, 역할, Codex 인수인계 양식, 요구사항, 구조, 결정, 테스트·리뷰 정책, 작업 양식, Workout README를 조회했다. 하위 AGENTS/SKILL은 기준 트리에 없다.
- [병합된 PR #9](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/9) 정책에 따라 사용자가 범위·기대 동작을 확인하고 구현을 요청하면 착수한다. CI는 최초 명세와 직후 Python 테스트 전용 커밋을 Git 이력에서 찾는다. PR 댓글에 승인 SHA를 요구하지 않는다. #3~7은 별개 의존성 PR이다. 승인 전 범위는 설계·테스트 준비와 합성 RED/기준 PASS다. 최종 PR 독립 리뷰에서 발견한 결함은 사용자에게 보고하고, 명시적 수정 요청이 있을 때 해당 결함을 수정한다.
- 승인 범위는 공통 Python 백엔드, 합성 개발 서버, 웹·Flutter UI, 오프라인 평가기·테스트다. 실제 추론은 별도 예산 승인 후에만 가능하다. 승인 이후 격리 구현·모의 검증·회귀를 한 PR에서 수행하고 최종 HEAD를 독립 리뷰에 전달한다. 코드/명세 변경 이력, 재현·미검증 항목을 남긴다.

## 사용 흐름과 변경 경계

1. 개인 웹 점검은 기존 인증·Neon·Python 추천 경로를 사용한다. 개인 API에 실험 환경변수나 `synthetic=true`를 붙여도 모델을 생성하거나 전송하지 않는다. 기존 채팅 전송 계약도 보존한다.
2. 개발자는 격리 개발 서버에서 AI-04 합성 세션을 연다. 서버가 허용한 fixture ID로 생성한 읽기 전용 원본·프로필과 전용 일회성 DB를 연결한다. 웹과 Flutter는 기존 루틴 점검 버튼을 누른다. 목표·우선 부위 선택은 사전 등록된 합성 변형을 선택한다. 일부 기록이나 목표만 실제 값으로 바꿔 전송할 수 없다.
3. Python·LangGraph가 계산한 여섯 축, 서버 발급 대상 별칭, 도메인 제약, 연구 카드를 LangChain 템플릿으로 묶는다. Gemma 응답 한 개를 검증해 사용 가능한 후보를 만들고 나머지 관찰·보류도 반환한다. 예를 들어 같은 6회 기록에서 Python 기준선은 반복 상한과 순서를 추천해도, Gemma는 근거와 한계를 붙여 계획 휴식을 150초에서 180초로 바꿔 다음 운동에서 관찰하자고 제안할 수 있다. 이 숫자는 계약 fixture의 예시다.
4. 사용자가 선택한 후보만 하나의 미리보기에 포함한다. 승인 전 쓰기는 분석 메타데이터·미리보기 토큰에 한정한다. 루틴 버전 변경은 기존 confirm에서만 일어난다. 실험에서 변경되는 것은 일회용 합성 계정의 루틴이다.

## 재사용할 코드와 분리할 책임

| 현재 코드 | 후속 구현 계약 |
|---|---|
| `workout-mcp/backend/routine_review_analysis.py`의 prepare, composition, volume, frequency, progression, targets, balance, assemble | 동일 그래프의 여섯 축·합류 1회 보존. targets에서 목표 관측과 target_change/keep 생성을 분리한다. balance의 배분 측정과 순서 제안, assemble의 자료 조립과 program_advice/후보 정렬도 분리한다. Python OFF 경로는 생성 함수를 호출한 뒤 결과만 버리는 방식으로 구현할 수 없다. |
| `routine_review_metrics.py`, `progress.py`, `routine_review_store.py` | 완료 4주 두 구간과 미완료 이번 주, 계획 세션과 실제 날짜, 직접·보조 세트를 분리한다. 과부하는 마지막 수행일 기준 기존 비교 구간·기구·단위·중량 구간·버전·비교 표본을 재사용한다. 주간 합계로 추세 표본을 대체하지 않는다. 분류 누락, 기록 없는 기구, 증량 적응, 미기록 실제 휴식·순서는 불확실성으로 남긴다. |
| `routine_review_synthesis.py`의 evaluate_fixture, _project, _resolve | 기존 합성 비교 계약은 실험 범위 밖에서 보존한다. AI-04에서는 후보 목록·완성된 이유·우선순위·후보 수가 포함된 축 요약을 전달하지 않는다. 원본 데이터에서 생성한 사실 전용 DTO와 검증된 새 모델 응답 계약을 쓴다. |
| `agent_provider.py` | CloudflareTransport.complete와 strict_json 재사용. 도구, DB, 승인 기능 없이 단일 completion. temperature 0, stream false, thinking off, 512 출력 토큰, timeout은 공급자 5초와 요청 잔여시간 중 작은 값, 전체 8초. 자동 재시도 0, tracing_context(enabled=False)·callbacks 비활성화 범위가 전체 그래프와 템플릿 호출을 감싼다. |
| `RoutineReviewService.analyze/_change/_preview`, ReviewStore, NeonWorkoutService | 원래 read-only 트랜잭션에서 snapshot을 가져온 뒤 종료한다. 분석·모델 대기 중 DB 연결/계정 잠금을 소유하지 않는다. 결과를 저장할 때 짧은 쓰기 트랜잭션에서 owner, 현재 버전, snapshot 지문, fixture 계약 버전을 재확인한다. 중간 기록 변경은 stale_review로 종료하고 후보·토큰을 만들지 않는다. 모델 지연 후 저장·미리보기에도 남은 deadline을 적용한다. |
| `_scope_candidates`, `_apply_selection`, 기존 analyze/preview/cancel, `POST /api/agent/confirm` | 모델 별칭과 분석 내부 추천 키를 서버 소유 exercise/기구·evidence·patch로 해석한 후 기존 scoped candidate ID를 발급한다. 클라이언트는 analysis_id, selected_ids, selection_revision만 보낸다. 기존 15분 TTL, stale, revision 충돌, 동일 재시도, 취소·동시 승인, 토큰 발급기능 review 및 owner 격리를 유지한다. 모델 응답에는 token·analysis_id·사용자 ID가 없다. |
| `dev/server.py`, 웹 `frontend/routine-review.js`, Flutter `lib/features/review/{review_model,review_screen}.dart` | 서버는 기존 FastAPI·서비스를 조립한다. 현재 개발 서버의 합성 인증·loopback·임시 PostgreSQL을 보존한다. 서버 등록 원본과 합성 DB 상태를 동일한 정규형/논리 날짜로 맞춘다. 현재 review_store는 서버 오늘 날짜를 쓰므로 테스트·실험의 기준일을 명시적으로 주입하거나 상대 날짜를 동일 기준에 고정한다. 클라이언트 입력값이나 DB가 합성처럼 보인다는 이유로 모델 원본을 구성하지 않는다. |

### 네 모드와 오류

AI-04 진입 스위치 제안은 서버의 `WORKOUT_ROUTINE_REVIEW_EXPERIMENT=ai04`다. **이 격리 범위 안에서만** `WORKOUT_REVIEW_PYTHON_RECOMMENDATIONS` 기본 off, `WORKOUT_REVIEW_GEMMA_RECOMMENDATIONS` 기본 on이다. 실제 Cloudflare 전송은 기본적으로 닫고 주입한 모의 transport로 개발한다. 실제 실험은 별도 CLI에서 계정·무료 한도·시간대·명세 지문·추론 승인까지 확인한 뒤 전용 transport를 구성한다. 개인 HTTP 및 일반 모바일 개발 DB를 실험 입력으로 승격할 수 없다.

| Python / Gemma | 응답 계약 |
|---|---|
| off/on | 기본 실험. 모의/실제 출처를 서버가 결정. 정상 변경 없음과 정보 부족을 구분. Python 생성·fallback 모두 0회. |
| on/off | 기존 로컬 추천과 동일한 후보·순서·근거. 모델 호출 0. |
| off/off | 여섯 축만 제공, 후보와 실행 토큰 0, 양쪽 생성기 0회. |
| on/on | 실험 구성 오류. 요청 처리 전 명시적으로 거절, 모델·추천·DB 쓰기 0. 비교 실험은 각각 별도 실행. |

응답은 기존 필드에 `recommendation={source,status,error_code}`와 검증된 출처·인용을 추가한다. source는 python, gemma_mock, gemma_live 또는 none. 기존 최상위 source는 로컬 분석 local, 모델 모드 model로 호환하고 UI는 두 필드의 허용 조합만 받는다. 상태는 recommended, no_change, insufficient_data, analysis_only, model_error, validation_error. 모의/실제는 서버가 transport 조립 때 결정한다. 429·공급자 timeout/잘림/서비스 오류와 잘못된 JSON·스키마·사실 불일치는 별도 코드로 표시한다. 실패 시 분석 여섯 축·그 한계는 유지하고 후보·미리보기·신규 토큰 0, 원문 메시지·비밀·raw 응답 노출 0이다.

## 사실 입력과 모델 응답

- 입력 상위 필드는 goal, priority, axes, targets, facts, science, limits, missing이다. axes에는 여섯 축별 기간, 단위, 표본 수, 비교 가능 여부와 facts 참조가 있다. facts는 측정/계획/파생을 구분한다. 목표·우선 부위와 기준 루틴 버전, 대상 별칭(t1...), 세트/반복/휴식/순서·동작 분류, 직접/보조 역할, 기구별 비교, 주간 배치, 허용 필드/범위는 이 구조로 제공한다. 날짜는 상대 구간, 종목·기구는 세션 한정 별칭만 전송한다. 원본 행, 실명·이메일·메모, 실제 계정의 목표·파생 지표·snapshot 지문·승인 토큰·기존 Python 추천 텍스트는 제외한다.
- 표본 fixture priority는 PUSH B의 벤치프레스(t2, 세트 3, 반복 8~12, 계획 휴식 150), 40 kg 12/12/12 여섯 주다. 동일 자료로 priority-strength/priority-maintenance를 둔다. decline-strength는 동일 중량의 비교 가능한 6회에서 총반복 중앙값 36→27, 계획 휴식 150, Python 기준선 권고 165초가 되도록 실제 기존 분석기로 확인한다. unknown은 기록 없음이다. 이들은 공개 개발 사례이며 독립 평가에서 재사용하지 않는다.
- 검증용 구조화 모델 예시는 아래와 같다. t2-rest는 서버가 이 fixture의 현재 계획 휴식에 발급한 사실 ID다. 사실 인용은 known ID + 정확한 typed value + unit이며 서버에서 다시 해석한다. 연구 ID도 해당 요청에 실제 제공된 버전의 카드여야 한다. 과거 관측 근거가 필요한 변경은 같은 대상의 비교 자료도 함께 확인한다. 모델이 만든 변경 키는 응답 안에서 의존성 연결에만 쓴다.

```json
{"keep":[],"directions":[],"defer":[],"changes":[{"key":"r1","target":"t2","kind":"rest_seconds","after":180,"priority":1,"facts":[{"id":"t2-rest","value":150,"unit":"s"}],"science":["SCI-REST-2024"],"reason":"다음 세션에서 계획 휴식을 조금 늘려 수행을 비교할 수 있습니다.","uncertainty":"실제 쉰 시간은 기록되지 않았습니다.","requires":[]}]}
```

- keep/directions/defer의 항목은 reason, facts, science, uncertainty를 사용한다. 우선순위는 changes의 유일한 양의 정수이며 서버에서 안정적으로 정렬한다. 사실·통계·문헌 제목·URL은 서버가 렌더링한다. 모델 서술은 제안으로 구분하고 텍스트만 표시한다. 임의 HTML·링크·가짜 수치 주장은 출처로 승격하지 않는다. 자유 서술의 인과 주장과 문헌 관련성은 별도 품질 심사로 검증한다.
- 유효 patch는 sets 정수 1~5, reps 정수 쌍 1~100 및 min≤max, rest_seconds 정수 15~600, position 같은 루틴 안 1~종목 수다. bool, NaN, 중복 JSON 키, 알 수 없는 필드·대상·기구, 다른 버전·계정, 중복/상충 필드·위치, 미해결/순환 의존, 원본과 다른 before·사실·단위는 차단한다. before/대상/ID는 서버에서 계산한다. 도메인 상한은 저장 한계다.
- 운동량을 늘리는 변경에는 현재 목표·비교 가능한 최근 수행·기구별 근거와 관련 볼륨 근거가 필요하다. 직접/보조 또는 계획/실제를 혼합하거나 공유 목표의 일부 기구만으로 일반화하면 해당 변경을 보류한다. 특정 세트 수 도달을 개인의 충분성 판정으로 고정하지 않는다. 실제 순서·휴식 미기록이면 인과 단정을 보류하고 조건부 계획 제안은 허용한다. 추가·삭제·교체·주간 배치는 directions로만 제시한다.
- 무결성 위반은 모델 추천 묶음 전체를 거절한다. 단순 정보 부족은 검증 가능한 관찰·보류를 표시하고 자격 없는 변경만 제외한다. 이미 발급된 후보의 선택 의존성은 서버에서 다시 검사한다. 정상 유지도 성공이다. 기존 Python 목록과 일치 여부는 검증 입력에 넣지 않는다.

## 사용자 화면과 별도 관문

클라이언트용 응답에는 분석 목표와 `science_evidence` 목록을 둔다. 각 연구 항목은 서버에서 찾은 `evidence_id, title, url, finding, limitations, knowledge_version`을 제공한다. 후보의 기존 `evidence_ids`는 화면에서 읽을 수 있는 축 근거에 연결하며, `science_ids`는 이 목록의 ID에 연결한다. 표시할 기록 값·단위와 변경 전 값은 서버가 계산한다. 권고·유지·판단 보류의 자유 서술은 별도 텍스트로 표시한다. 평가·구현 시 source, status, error_code 외에 이 연결도 대조한다. 클라이언트가 전달한 연구 URL이나 모델의 임의 링크를 출처로 사용하지 않는다.

웹과 Flutter가 목표, 여섯 축, 유지/개선/보류, 변경 전후, 관측·연구 근거와 한계, 모델 출처/실패를 같은 의미로 표시한다. 웹의 model/그 외 이분법과 Flutter의 local 전용 검사를 좁은 허용 조합으로 바꾼다. 모의와 실제의 표시 문구는 각각 ‘Gemma 모의 추천’, ‘Gemma 실제 추천’이다. 미지의 출처·실패·빈 후보·분석 변경 시 이전 선택/승인 UI를 치우고 이전 응답이 새 분석을 덮지 못하게 한다. 개인 경로의 기존 local DTO도 읽는다. 화면의 신뢰 가능한 출처 링크는 서버 카드의 공식 URL만 사용한다.

[연구·평가·기기 검증 관문](evidence/wo-routine-ai-04/ACCEPTANCE.md), [22개 시나리오와 적용 범주](workout-routine-ai-04.tests.json), [실제 pytest 연결](workout-routine-ai-04.bindings.json)이 이 명세의 일부다. TC의 Python 실행 부분과 다른 환경에서 확인할 결과는 각각 필수다. 승인 대상 문서·추가 관문은 명세 SHA에서 읽는다. Dart 테스트는 아래 별도 관문으로 고정하며 Python 프로필로 등록하지 않는다.

## 구현 순서와 완료 조건

1. 합성 경계·fixture 등록부·버전 있는 연구 카드와 결정적 선택을 먼저 구성한다. 로컬 분석의 기존 수치·표본·추천 회귀를 통과시킨다.
2. 여섯 축에서 후보 생성을 분리하고 서버가 발급한 사실 DTO와 transport를 연결한다. 모드·검증기 양성/음성 표본과 중단/무fallback 계약을 검증한다.
3. 합성 서버, 기존 미리보기·승인, 웹과 Flutter를 연결한다. 계정·버전·TTL·동시성, 모델 대기 중 잠금 해제, 실패·목표 전환 후 오래된 선택을 격리 환경에서 검증한다.
4. 전체 Workout pytest, 하네스/보안, Flutter 단위·위젯·기기, 기존 웹·MCP 계약을 재실행한다. 모의·실제 평가와 기기별 증거를 나눠 보고한다. 실제 평가 미승인 시 오프라인 구현 상태와 실제 추천 품질 미확인을 구분한다.

AC-1~9의 세부 완료 기준은 실행 계약의 requirements에 있다. 사용자 지시 없는 실제 추론·비용·운영/DB 변경·로그인 정책·전체 신규 루틴·채팅 기능·하네스 재구축·main 병합은 승인 범위 밖이다. 실패 시 실험 진입을 끄고 기존 개인 경로/데이터를 보존한다. 스키마 초안·모의 응답 또는 좋은 예시 하나를 제품 채택 근거로 쓰지 않는다.
