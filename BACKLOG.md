# 미래 개발 계획 (Backlog) · 근거 인덱스

등록은 구현 승인이 아니다. 최신 진행 단계와 다음 행동은 [GitHub Issues](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues?q=is%3Aissue)에서 확인한다. 이 파일은 과거 제안과 근거를 찾기 위한 인덱스이며 상태를 중복 갱신하지 않는다. [경량 원장 및 파일럿 이전 규칙](docs/proposals/development-task-ledger.md).

| ID | 아이디어 | 원장 | 상세 제안·근거 |
| --- | --- | --- | --- |
| IDEA-001 | Dev Workflow MCP — 사용자 중심 AI 개발 자동화 | [#17](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/17) | [제안서](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/proposals/dev-workflow-mcp.md) · [DH-01](docs/tasks/dev-harness-foundation.md) |
| IDEA-002 | Workout Hybrid Routing — 자체 의도 판단과 Gemma 결합 | [#18](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/18) | [제안서](docs/proposals/workout-hybrid-routing.md) · [B3-3 명세](docs/tasks/workout-agent-hybrid-routing.md) |
| IDEA-003 | Workout Routine Presets — 운동 프로그램 저장 및 전환 | [#19](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/19) | [제안서](docs/proposals/workout-routine-presets.md) |
| IDEA-004 | Workout Embedded AI Agents — 운동 기능 내장형 분석·추천·실행 | [#20](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/20) | [제안서](docs/proposals/workout-embedded-ai-agents.md) · [루틴 점검](docs/tasks/workout-routine-review.md) · [원본 PR #22](https://github.com/hos0ek71/my_skills/pull/22) · [AI-04 명세](docs/tasks/workout-routine-ai-04.md) · [PR #10](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/10) |
| WO-LEDGER-01 | 개발 작업 원장 | [#15](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/15) | [경량화 설계](docs/proposals/development-task-ledger.md) |
| WO-SCIENCE-01 | 운동과학 문헌 선택 개선 | [#16](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/16) | [후보 PR #14](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/14) |
| WO-AI04-LIVE | 실제 Gemma 추천 품질 평가·보호 Preview 검증 | [#21](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/21) | [AI-04 명세](docs/tasks/workout-routine-ai-04.md) · [평가](docs/tasks/evidence/wo-routine-ai-04/EVALUATION.md) |
| F-008 | 단위 미기재 운동 기록 | [#22](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/22) | [후속 작업 원장](docs/tasks/workout-consolidation.md#ai-기능과-후속-작업-원장) |
| F-009 | 여섯 축 추천 활용 | [#23](https://github.com/hos0ek71/hos0ek71-workout-mobile/issues/23) | [후속 작업 원장](docs/tasks/workout-consolidation.md#ai-기능과-후속-작업-원장) |

## 아직 개별 Issue로 등록되지 않은 후보/과거 결정

- 채팅 B3-2 실측 333회에서 기존 A 유지 결정. B3-3 및 B3-4는 관련 IDEA-002에서 범위와 별도 승인 여부를 확인한다.
- 운동과학 근거와 사용자 목표를 결합한 정책, 종목별 목표·운동 종료·주간 분석 버튼은 별도 설계 후보이며 아직 개별 Issue를 생성하지 않았다. [근거와 상태](docs/tasks/workout-consolidation.md#ai-기능과-후속-작업-원장)
- 예전 BACKLOG의 상태/다음 단계는 [기준 main의 원문](https://github.com/hos0ek71/hos0ek71-workout-mobile/blob/cdb675f8daf75a1c8523dbf8505849558cf5fea3/BACKLOG.md)에 보존되어 있다. 실제 현재 상태를 대신하지 않는다.

## 운영 방법

- 새로운 아이디어는 기존 ID와 Issue 중복을 확인하고 필요하면 [제안서 양식](docs/proposals/TEMPLATE.md)으로 상세 배경을 기록한다. 완료·보류 자료를 삭제하지 않는다.
- 재개 시 [AGENTS.md](AGENTS.md), 해당 Issue와 관련 명세·최신 코드·PR을 읽는다. [작업 명세 양식](docs/tasks/TEMPLATE.md)과 기존 사용자 승인·검증 정책을 유지한다.
- 개발 후 무엇을 왜 어떻게 만들었는지, 실제 테스트/미검증·독립 리뷰 증거를 PR로 연결하고 사용자 승인 범위를 지킨다.
