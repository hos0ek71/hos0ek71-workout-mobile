# 기술 결정과 근거

프로젝트에서 확인한 결정을 기록한다. 새 결정은 적용 대상 SHA, 승인된 작업 명세, 선택 근거, 영향과 검증을 함께 적는다. 병합 전 제안은 별도 상태로 기록한다.

| ID | 상태와 선택 | 확인한 근거 |
|---|---|---|
| DEC-04 | 적용 · Workout 브라우저와 MCP는 계정별 PostgreSQL 서비스를 공유한다. | 같은 발급자와 사용자로 같은 owner를 계산한다. 초안 revision과 확인 토큰은 중복 저장 및 버전 충돌을 제어한다. [Workout 설계](../workout-mcp/README.md) · [PR #7](https://github.com/hos0ek71/my_skiils_private/pull/7) |
| DEC-06 | 적용 · 기본 PR 검사와 공개 전 이력 심화 검사를 분리한다. | Git Index와 작업 트리를 각각 확인하고 전체 이력·라이선스의 공개 판단을 따로 기록한다. 서비스 의존성은 해시 잠금 파일로 설치한다. [PR #18](https://github.com/hos0ek71/my_skiils_private/pull/18) |
| DEC-07 | 이번 변경 · 루트 `AGENTS.md`와 작업 명세를 두 AI 환경의 진입점으로 사용한다. | 작업 기준 SHA, 승인된 명세와 리뷰 대상 SHA를 맞추면 컨텍스트 차이를 찾을 수 있다. 기존 하위 지침과 모듈 문서는 위임 대상으로 유지한다. [공통 컨텍스트 사용법](../README.md#ai-공통-개발-컨텍스트) · [작업 명세](https://github.com/hos0ek71/my_skills/blob/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/docs/tasks/shared-agent-context.md) |

결정의 이유나 변경 시점을 확인할 수 없는 경우 확인할 자료와 미검증 범위를 적는다. 이미 동작하는 코드를 바꾸는 결정은 해당 작업 명세의 영향 범위와 회귀 테스트에 연결한다.

Flutter 루트를 유지하고 공통 서비스를 workout-mcp에 배치한 근거는 [WO-CONSOLIDATE-01](tasks/workout-consolidation.md)에 있다.
