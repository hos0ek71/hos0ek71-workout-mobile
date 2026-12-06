# WO-CONSOLIDATE-01 진행 원장

| 체크포인트 | 변경·관찰 | 검증 | 다음 작업 |
|---|---|---|---|
| 설계 초안 제출 | M main `5bbc99f15dbf9e942d856201d38fa2f0c85367da`, Draft PR #2 G1 `d37d1344df6dde02a648cf3d03452b795f245a1b` | 파일 목록·해시·스키마 대조. G1 당시 bindings는 부분 매핑 | 일괄 실행 계약으로 분리 |
| 승인 패키지 준비 | G1 JSON을 design/에 보관. 활성 manifest·bindings, 추가 필수 관문, 진행 원장, 모든 Python 바인딩의 실제 테스트 전용 커밋 준비 | 시험용 M 스냅샷에서 고정 테스트 7개 중 의도한 실패 2개, 기준 보호 5개 정상. S→S→S 합성 PostgreSQL 왕복 통제 실험 3구간 정상. 통합 후보의 검증은 남아 있다. 실제 spec/tests SHA·핀 검증 결과는 PR #2 본문에서 확인 | 소유자 핀 확인 후 단계 1부터 연속 진행 |
| 고정 Git 객체 재생 | spec `76ff5242f7d29805760c589ad99db9162c6e929c`, 그 단일 직후 tests-only `581a2b50333f4c108916dc486b26ec38af2b2ce6`. 계약 3파일과 추가 관문 해시, 테스트 4파일(고정 테스트·참조 관찰기·합성 왕복 실행) | S 고정 실행기로 validate-spec PASS. 독립 macOS 샌드박스, Python 3.12.13/pytest 9.2.0, 새 PostgreSQL 17에서 verify-red RED. TC-1·7은 기대 assertion 실패, TC-2~6 BASELINE_PASS. [원본 실행 출력](PREAPPROVAL-RED.json) | PR #2의 실제 소유자 핀 대기. 승인 뒤 기본 정책·원래 테스트 분모 수집 및 백엔드 이전. Flutter·기기·전체 CI·후보 왕복은 미실행 |

구현 이력에는 각 커밋의 SHA·변경 경로·승인 핀·검증 환경과 명령·통과/실패/스킵/누락·남은 작업을 누적한다. 차단된 도구/플랫폼은 실패 이유와 재개 조건을 남기고 나머지 관문을 진행한다. 운영 자격·사용자 기록·원본 모델 출력은 기록하지 않는다.

## 일괄 구현

[소유자 승인 댓글](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/2#issuecomment-7458171548)의 두 SHA와 Git 부모, 네 추가 관문 해시를 확인했다. Flutter 루트와 dev API를 유지하면서 서비스·웹·MCP 및 원본 회귀를 workout-mcp로 통합했다. 로컬 어댑터의 요청 크기 상수는 운영 웹의 같은 값(150000)을 참조한다. 합성 연결에서는 연결할 때마다 전용 소켓·마커·환경을 검사한다. 원본 회귀 313/135, 모바일 기준 98/8, 통합 Workout 319/135, 모바일 소켓 회귀 99/8이 각각 통과했다.

B3-1의 오프라인 진단은 과거 검증기의 실제 행 번호를 검사한다. 원본과 후보 모두 현재 엔진에서 12개 실패를 재현했다. 당시 커밋 589a457의 동일 진단은 9개·하위 14개 통과했다. 증거 디렉터리의 b3_1_reference/agent_engine.py는 그 커밋의 첫 줄부터 _clarification 직전까지의 고정 원문이다. B3-1 진단만 이 조각으로 당시 판정을 재생한다. 현재 제품의 검증은 공통 backend와 B3-2 회귀에서 실행한다. 전체 오프라인 평가기 24개·하위 19개 통과.

하네스는 원본 스키마·고정 테스트·소유자 핀 검증을 계승한다. WO_SUBTEST_OBSERVATION 및 잘린 Flutter 결과 등 9건, JUnit 입력 경계 및 하위 기록 누락 등 4건의 실패를 확인하고 수정했다. 후보가 도입한 정책은 BOOTSTRAP으로 분류한다. [기준 정책](https://github.com/hos0ek71/my_skills/tree/e234ddcead98c3fa4c068074f992e6ccf3b6d2e9/dev-harness)과 PR 실행별 체크아웃·결과·실패 및 재개 상태를 대조한다. 최종 실행 SHA와 원격 증거는 같은 PR 본문에 기록한다.
