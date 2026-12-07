# 기술 결정과 근거

프로젝트에서 확인한 결정을 기록한다. 새 결정은 적용 대상 SHA, 승인된 작업 명세, 선택 근거, 영향과 검증을 함께 적는다. 병합 전 제안은 별도 상태로 기록한다.

| ID | 상태와 선택 | 확인한 근거 |
|---|---|---|
| DEC-04 | 적용 · Workout 브라우저와 MCP는 계정별 PostgreSQL 서비스를 공유한다. | 같은 발급자와 사용자로 같은 owner를 계산한다. 초안 revision과 확인 토큰은 중복 저장 및 버전 충돌을 제어한다. [Workout 설계](../workout-mcp/README.md) · [PR #7](https://github.com/hos0ek71/my_skiils_private/pull/7) |
| DEC-06 | 적용 · 기본 PR 검사와 공개 전 이력 심화 검사를 분리한다. | Git Index와 작업 트리를 각각 확인하고 전체 이력·라이선스의 공개 판단을 따로 기록한다. 서비스 의존성은 해시 잠금 파일로 설치한다. [PR #18](https://github.com/hos0ek71/my_skiils_private/pull/18) |
| DEC-07 | 적용 · 루트 `AGENTS.md`와 작업 명세를 두 AI 환경의 진입점으로 사용한다. | 작업 기준 SHA, 승인된 명세와 리뷰 대상 SHA를 맞추면 컨텍스트 차이를 찾을 수 있다. 기존 하위 지침과 모듈 문서는 위임 대상으로 유지한다. [공통 컨텍스트 사용법](../README.md#ai-공통-개발-컨텍스트) · [작업 명세](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/tasks/shared-agent-context.md) |

결정의 이유나 변경 시점을 확인할 수 없는 경우 확인할 자료와 미검증 범위를 적는다. 이미 동작하는 코드를 바꾸는 결정은 해당 작업 명세의 영향 범위와 회귀 테스트에 연결한다.

Flutter 루트를 유지하고 공통 서비스를 workout-mcp에 배치한 근거는 [WO-CONSOLIDATE-01](tasks/workout-consolidation.md)에 있다.

[WO-ROUTINE-AI-04](tasks/workout-routine-ai-04.md)는 서버 등록 합성 운동 자료로 직접 추천 생성을 평가한다. Python은 관측값·출처와 실행 조건을 검증하고, 기록·연구·사용자 목표를 결합한 추천의 품질은 별도 평가한다. 모델 실패 시 여섯 축과 실패 상태만 제공한다. 개인 계정의 외부 전송 및 실험 예산은 이 결정으로 승인되지 않는다.

## 개발 절차 보완

[WO-DEV-WORKFLOW-01](tasks/workout-development-workflow.md)의 제안은 기존 개발 정책을 한 곳에서 찾도록 하고 한 기능/통합 작업의 승인 범위를 일괄 처리하는 문서 정리다. 승인 핀·테스트 우선 개발·최종 독립 리뷰·P0/P1 수정·별도 병합 승인 정책을 약화하지 않는다. 이 절차를 도입한 PR은 #8이다.

후속 [WO-TEST-REVIEW-01](tasks/workout-test-intent-review.md)은 PR 댓글을 요구한 절차를 폐기한다. 사용자는 논의한 범위를 한 번 확정하고, 독립 리뷰어는 최종 PR에서 명세와 최초 테스트의 실제 검증 내용을 대조한다.

[테스트 설계 보완](TEST_POLICY.md#21-불변-조건과-네-가지-테스트-설계-기법) (병합 후 새 승인 작업에 적용, 기준 `3fbcb2215ca2c72ab1c8c0f2bd5f92846650331e`): 반복되는 동일 원인 결함을 줄이기 위해 기존 12개 범주에 더해 불변 조건과 동등 분할·경계값·속성 기반·조합 기법을 설계·자체 검증·독립 리뷰에서 검토한다. PR #10의 중복 표본·평가 입력·상태 분류 문제는 동기의 예시이며 기존 승인 명세는 보존한다. 문서·양식만 변경하고 실행기·JSON 스키마·의존성·제품 코드와 승인 경계는 유지한다.
