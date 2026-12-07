# 미래 개발 계획 (Backlog)

이 목록은 사용자가 나중에 검토하고 싶은 개발 아이디어를 보존한다. **등록은 구현 승인이 아니다.** 현재 요구사항·작업 명세·리뷰 정책을 변경하지 않는다. 이전 세션의 기억이 아니라 저장소의 문서와 고정된 참조를 사용한다.

| ID | 아이디어 | 상태 | 다음 단계 | 상세 제안 |
| --- | --- | --- | --- | --- |
| IDEA-001 | Dev Workflow MCP — 사용자 중심 AI 개발 자동화 | DEFERRED | 선행 [DH-01 테스트 명세 기반 하네스](docs/tasks/dev-harness-foundation.md) 구성·실행기 승인; Work 이벤트 자동화는 보류 | [제안서](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/proposals/dev-workflow-mcp.md) |
| IDEA-002 | Workout Hybrid Routing — 자체 의도 판단과 Gemma 결합 | DESIGNING | [B3-3 명세 초안](docs/tasks/workout-agent-hybrid-routing.md)의 직접 처리 범위·응답 계약·평가 기준 승인 대기 | [제안서](docs/proposals/workout-hybrid-routing.md) |
| IDEA-003 | Workout Routine Presets — 운동 프로그램 저장 및 전환 | DEFERRED | 버전 기반 저장과 루틴 ID·초안·이력 보존 설계 | [제안서](docs/proposals/workout-routine-presets.md) |
| IDEA-004 | Workout Embedded AI Agents — 운동 기능 내장형 분석·추천·실행 | 루틴 점검 병합 · AI-04 합성 추천 구현 검토 중 · 실제 품질 평가 별도 승인 대기 | [루틴 종합 점검 B안](docs/tasks/workout-routine-review.md) · [원본 PR #22](https://github.com/hos0ek71/my_skills/pull/22) · [AI-04 명세](docs/tasks/workout-routine-ai-04.md) · [PR #10](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/10) | [제안서](docs/proposals/workout-embedded-ai-agents.md) |

## 운영 방법

- 새 아이디어는 안정적인 ID를 부여하고 [제안서 양식](docs/proposals/TEMPLATE.md)으로 상세 문서를 작성한다. 완료된 항목도 삭제하지 않고 근거를 연결한다.
- 상태: IDEA(수집), DEFERRED(보류), DESIGNING(설계 논의), APPROVED(별도 작업 명세 승인), IN_PROGRESS(구현), IN_REVIEW(검토), DONE(승인된 완료 및 병합 확인), CANCELLED(취소). 상태 변경의 근거와 명세·PR 링크를 기록한다.
- 재개 시 [AGENTS.md](AGENTS.md) 및 관련 공통 문서와 최신 코드를 실제 조회한다. 제안서의 과거 SHA와 현재 상태를 구분한다. [작업 명세 양식](docs/tasks/TEMPLATE.md)에 따라 별도 작업을 확정하고 사용자 승인 전 구현하지 않는다.
- 개발 후 무엇을 왜 어떻게 만들었는지, 신규/수정 테스트의 목적·입력·기대값·실제 결과, 미검증 사항, 독립 리뷰를 사용자에게 설명한다.

새 세션 시작 예시: “AGENTS.md와 BACKLOG.md, IDEA-002 제안서를 읽고 최신 코드를 확인한 뒤 기존 논의를 이어서 설계해 줘. 아직 구현하지 마.”

## Workout 후속 검토

채팅 B3-2 실측 333회에서 기존 A를 유지했다. B3-3과 B3-4는 승인 대기다. 버튼형 기능은 루틴 점검의 실제 Gemma 합성 품질 비교와 보호 Preview 검증이 남았다. F-008 단위 미기재 기록, F-009 여섯 축 추천 활용, 운동과학 근거와 사용자 목표를 결합한 정책, 종목별 목표·운동 종료·주간 분석 버튼은 별도 설계 대상이다. [근거와 상태](docs/tasks/workout-consolidation.md#ai-기능과-후속-작업-원장)
