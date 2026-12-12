# WO-LEDGER-01 · Development Task Ledger (설계 제안)

- 상태: Issue 기반 초기 파일럿, 제품/자동화 구현 승인 전 설계 검토
- 기준 main: `a411313c5914134827108cc02e2c865032bbf5ef`
- 설계/후속 작업: [Issue #15](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/15)
- 근거: [AGENTS](../../AGENTS.md), [역할](../AGENT_ROLES.md), [개발 워크플로우](../DEVELOPMENT_WORKFLOW.md), [리뷰 정책](../REVIEW_POLICY.md), [기존 BACKLOG](../../BACKLOG.md), [개발 하네스](../../dev-harness/README.md)
- 이 문서는 설계 제안이다. 기존 승인 명세, 제품 코드, 테스트/CI 관문, 운영 데이터, 병합 권한을 바꾸지 않는다.

## 1. 목표 및 불변 조건

새 GPT 세션과 Codex CLI가 긴 대화 이력 없이 같은 작업을 재개한다. 사용자는 진행 중, 다음 행동, 담당, 차단, 승인 대기, 백로그를 하나의 화면에서 확인한다. 작업 상태와 설계 명세는 역할이 다르다. Markdown 명세는 유지하고 최신 상태는 구조화된 원장에서 조회한다.

- SSOT는 목적별로 하나: 작업 의도와 링크는 GitHub Issue, 실제 PR/HEAD/merge는 GitHub PR, CI는 해당 HEAD의 run/attempt/job, 리뷰는 기존 정책 및 리뷰 검증기, 사용자 승인은 기존 승인 근거. 다른 DB·JSON·Projects는 독립 상태 저장소로 사용하지 않는다.
- AI 조회 JSON과 사람용 UI는 같은 원장과 동일한 조회 계약을 이용한다. 캐시/내보내기는 조회 결과이지 승인/사실의 원본이 아니다.
- GPT 웹은 설계와 의사결정, Codex CLI는 승인 범위 구현·테스트, Orca는 조사 위임(로컬 기능 검증 후), 신규 독립 리뷰어는 리뷰, 사용자는 별도 최종 승인. 녹색 CI, Issue 종료, 리뷰 권고, JSON 필드가 사용자 승인을 대신하지 않는다.
- 공개 저장소: 개인정보, 운동 기록 원문, 인증정보, 대화 원문, 환경 변수, 비밀, 로컬 절대 경로는 기록 금지. 입력·Issue·PR 내용은 신뢰되지 않은 데이터다. 임의 명령 실행 또는 토큰 노출 금지.
- 원장 장애가 기존 제품 작업을 자동 승인하거나 차단하지 않는다. 승인/검증 정보 부족 시 확인 필요로 표시하고, 기존 작업과 운영 안전 경계를 유지한다.

## 2. 작업 단위와 데이터 계약 v1

Issue 제목은 `[<task_id>] <title>`. Issue 본문에 정확히 하나의 `<!-- task-ledger-v1 -->` 바로 다음 fenced json 블록을 둔다. 제목, 생성/수정 시각, Issue 번호, URL은 GitHub 응답에서 가져온다. 동일 task_id를 중복 등록하지 않는다. 일반 버그/Dependabot PR은 원장으로 자동 편입하지 않는다.

| 필드 | 의미 및 검증 |
|---|---|
| schema_version | 정수 1. 모르는 버전은 오류 표시, 임의 해석 금지 |
| task_id | 안정적인 ID, 중복 금지, 변경하지 않음 |
| category | HARNESS / AI / WORKOUT 등 분류 |
| intent | 아래의 작업 의도/단계 힌트. 실제 상태는 증거와 대조 |
| next_actor | DESIGNER / IMPLEMENTER / INDEPENDENT_REVIEWER / USER / NONE |
| next_action | 한 문장의 실제 다음 행동. 승인 근거 대체 금지 |
| active_pr | 현재 후보 PR 번호 또는 null. 과거 후보는 related_prs |
| related_prs | 참고 PR 번호 배열. active_pr와 중복 금지 |
| parent_task | 상위 작업 ID 또는 null |
| dependencies | 선행 작업 ID 배열. 자기 참조/순환/누락 검출 |
| blocker | 차단 이유 또는 null |
| approval | 파일럿 값 NOT_VERIFIED. 실제 승인 검증은 기존 정책·증거 사용 |
| refs | 근거 URL 배열. 저장소/명세/PR을 구분해 읽음 |
| provenance | pilot_import 또는 검증된 이벤트 기반 갱신 출처 |
| note | 민감정보 없는 짧은 맥락. 실행 지시나 신뢰 근거 아님 |

원장 v1 파일럿 intent: BACKLOG, DEFERRED, DESIGNING, AWAITING_IMPLEMENTATION_APPROVAL, IMPLEMENTING, VERIFYING, REVIEW_PENDING, CHANGES_REQUESTED, AWAITING_MERGE, DONE, CANCELLED. 상태 이름은 작업 단계의 표현이며 직접 기록한 DONE을 완료로 믿지 않는다. 실제 모델/외부 비용 승인은 별도 종류의 사용자 승인으로 표시한다. 후보가 여러 개일 때 active_pr을 임의로 최신 번호로 정하지 않는다.

AI용 조회 응답은 위 원장 필드와 `observed_at`, `issue_updated_at`, `effective_phase`, `freshness`, `evidence`, `warnings`를 별도로 반환한다. 조회 실패·부분 실패는 UNKNOWN/STALE/NEEDS_VERIFICATION으로 구분하며 이전 성공을 새 HEAD에 승계하지 않는다. UI와 JSON에 동일한 불일치 경고를 표시한다. 사람이 확인할 설계 원문과 실행 증거는 링크로 제공하고 전체 대화를 가져오지 않는다.

## 3. 상태 결정 및 갱신

| 사건 | 기록 주체 | 규칙 |
|---|---|---|
| 아이디어 등록/설계 시작/설계 확정 | GPT 또는 사용자 | Issue 생성/명세 링크/다음 행동 갱신; 승인 전 구현 불가 |
| 사용자 구현 승인 | 기존 승인 경계 | 승인 범위·spec 기준 및 근거를 연결; 원장 자체는 승인 발급 불가 |
| 착수/체크포인트/중단 | Codex 실행 래퍼 | 작업 ID, attempt, 기준 SHA, 브랜치, 마지막 검증, 다음 행동, 미push 여부의 정제된 증거 |
| PR 생성·갱신/CI | GitHub 읽기/이벤트 | active PR 및 현재 HEAD를 재확인. 최신 base/HEAD에 맞는 필수 CI만 인정 |
| 독립 리뷰 | 새 독립 세션 + 기존 review gate | 검토 HEAD·finding ID·근거. 재리뷰마다 신규 세션, 기존 결함 원장 유지 |
| 사용자 수정 승인 | 사용자 | P0/P1 수정 요청과 범위 기록. 기존 명세 변경은 별도 |
| 사용자 병합/실제 main 반영 | 사용자 + GitHub | 승인과 merge 확인을 구분. merged만으로 새 작업/실제 모델 품질 완료 선언 금지 |

상태 전이 기본: BACKLOG/DEFERRED → DESIGNING → AWAITING_IMPLEMENTATION_APPROVAL → IMPLEMENTING → VERIFYING → REVIEW_PENDING → AWAITING_MERGE → DONE. 리뷰 결함 → CHANGES_REQUESTED → 사용자 수정 요청 → IMPLEMENTING. 확인 필요, 차단, stale은 단계와 별도 속성. 승인·HEAD·필수 증거가 일치하지 않으면 AWAITING_MERGE를 계산하지 않는다. 독립 리뷰와 사용자 승인 강제는 기존 하네스/실제 권한에 의존한다.

이벤트 기반 구현 시 GitHub delivery/run/attempt 또는 로컬 event_id로 멱등 처리하고, 오래된 이벤트로 최신 상태를 덮지 않는다. 요청된 상태 변경은 예상 revision/HEAD와 실제 최신 값 비교 후 적용하고 충돌 시 중단·재조회한다. GitHub Issue PATCH에 원자적 CAS가 없을 수 있으므로 단일 쓰기 작업/직렬화 또는 안전한 별도 방법을 먼저 검증한다. 여러 세션이 임의로 Issue JSON을 덮어쓰는 방식을 금지한다. 이벤트/코멘트는 최소 정제된 변경 이력만 기록한다. 승인·리뷰 작성자 및 권한은 실제 소스에서 읽고 공유 계정만으로 사용자/AI 분리를 증명한다고 주장하지 않는다.

## 4. 세션 연속성 (필수 동작)

- 새 GPT 세션: AGENTS 및 역할 정책 확인 → 원장 Issue 목록 및 해당 ID 읽기 → 현재 PR/CI/review 확인 → 해당 작업 명세·결정만 조회 → 현재 상태와 다음 질문을 제시. 여러 활성 작업 중 임의로 하나를 선택하거나 새로운 승인을 추론하지 않는다.
- Codex CLI: 시작 시 작업 ID 및 승인된 범위를 확인하고 체크포인트 생성. 파일 조사/외부 자료 조사는 검증된 Orca 하위 에이전트에 위임, 요약·근거만 전달. 메인 구현 에이전트는 직접 코드·테스트 작성 및 실행, 오류 수정과 PR 제출에 집중한다. 독립 리뷰와 최종 승인은 넘긴다.
- 작업 시작/중단/종료/실패/PR 제출마다 자동 체크포인트 기록. 주기적 heartbeat를 고려하되 지속 중인지 알 수 없는 경우 STALE/확인 필요로 표시. 로컬 unpushed 변경은 다른 기기에서 복원할 수 없으며, 안전한 브랜치 push 없이는 GitHub에 제품 코드가 존재한다고 주장하지 않는다. 다른 세션은 동일 worktree의 쓰기 충돌을 피하고 명시적으로 재개한다.
- 구현자가 보고서만 작성하도록 맡기지 않고 CLI 진입점·CI 또는 조정 엔진에서 필요한 이벤트를 기록한다. 실패 시 미기록 상태를 명시하고 재시도. 전체 채팅 전사 저장 금지.

## 5. UI 및 AI 인터페이스

MVP: GitHub Issues의 원본 레코드, 읽기 전용 필터 UI, JSON export. 사용자 화면은 진행 중/승인 대기/백로그·보류/완료, 검색, 분야·담당·차단 필터, 작업 상세(현재 PR, 다음 행동, 근거, 갱신 시각), 최신 조회/오류 표시. 자동 계산 및 GitHub Projects는 이후 같은 조회 결과의 투영으로 연결한다. 읽기 전용 화면에서 병합/승인/운영 호출 기능은 제공하지 않는다.

후속 CLI 설계(아직 구현되지 않음): `workctl status --json`, `workctl resume <task_id>`, `workctl start <task_id>`, `workctl checkpoint <task_id>`, `workctl reconcile`. API/CLI에서 같은 상태 조회 스키마. GPT 웹은 GitHub 연결로 Issue 및 증거를 직접 읽거나 검증된 MCP 조회를 사용한다. CLI는 사용자 Mac의 로컬 실행 환경에서 검증 필요.

## 6. 기존 자료 이전 파일럿

| ID | Issue | 의미 |
|---|---|---|
| WO-LEDGER-01 | #15 | 새 원장 설계 |
| WO-SCIENCE-01 | #16 | 최종 후보 #14; #12·13은 비교용 |
| IDEA-001 | #17 | Dev Workflow MCP 보류 |
| IDEA-002 | #18 | Hybrid Routing 구현 승인 대기 |
| IDEA-003 | #19 | 루틴 프리셋 보류 |
| IDEA-004 | #20 | 내장형 AI 상위 계획 |
| WO-AI04-LIVE | #21 | 실제 평가/Preview 별도 승인 대기; #10 오프라인 병합과 분리 |
| F-008 | #22 | 단위 미기재 기록 설계 후보 |
| F-009 | #23 | 여섯 축 추천 설계 후보 |

기존 BACKLOG 및 세부 명세를 지우지 않는다. 원장 완전 이전 시 각 기존 항목·후속 작업을 연결하고 누락/중복 검사 후 BACKLOG는 링크 인덱스로 전환하는 별도 검토가 필요하다. 위 9건은 전체 과거 작업의 완전한 목록이 아니라 초기 파일럿이다. 대기 상태/우선순위는 자동 승인하지 않는다.

## 7. Codex 구현 인수 기준(제안)

| ID | 관찰 가능한 결과 |
|---|---|
| AC-1 | 원장 파서가 정상 Issue 9건, 잘못된 JSON, 중복 ID, 잘못된 스키마, 링크 오류 및 비원장 Issue를 구분한다. |
| AC-2 | 같은 조회 결과의 AI JSON과 사람 UI에서 작업 수, 단계, 다음 담당·행동이 일치한다. 실패/부분 조회를 성공으로 표시하지 않는다. |
| AC-3 | PR HEAD 변경, 이전 HEAD 녹색 CI, 취소·실패·누락·재실행, 대체 PR, merge와 close 구분을 fixture로 검증한다. |
| AC-4 | 리뷰 결함 누락, 이전 HEAD 승인, 동일 계정/세션 검증 불가, 사용자 승인 부재의 경우 병합 가능으로 자동 판단하지 않는다. |
| AC-5 | 체크포인트 후 새 세션에서 작업 재개, 비정상 종료, 오래된 heartbeat, 로컬 미push, 중복/역순 이벤트·동시 갱신 충돌을 검증한다. |
| AC-6 | 업무 데이터/비밀 유출·임의 명령 실행·비인가 쓰기 0건; 읽기 전용 UI 및 최소 권한. |
| AC-7 | 기존 제품/테스트/CI/승인 경계를 보존하고 새 작업에만 적용한다. 실제 repo 쓰기·자동화 설정은 별도 승인. |

[TEST_POLICY](../TEST_POLICY.md)의 12개 범주와 네 기법, AC/TC, 테스트 전용 커밋, 독립 리뷰, CI 절차를 따른다. 위 표는 합의 전 후보이며 활성 tests/bindings manifest를 만든 것이 아니다. Codex는 설계 확정 후 사용자 구현 요청 범위에서 실제 RED/GREEN·회귀·PR을 제출한다. GitHub Projects 설정, 배포, 권한 변경, 기존 정책 전환, 운영 데이터 및 모델 호출은 별도 승인한다.
