# WO-CONSOLIDATE-01 진행 원장

| 체크포인트 | 변경·관찰 | 검증 | 다음 작업 |
|---|---|---|---|
| 설계 초안 제출 | M main `5bbc99f15dbf9e942d856201d38fa2f0c85367da`, Draft PR #2 G1 `d37d1344df6dde02a648cf3d03452b795f245a1b` | 파일 목록·해시·스키마 대조. G1 당시 bindings는 부분 매핑 | 일괄 실행 계약으로 분리 |
| 승인 패키지 준비 | G1 JSON을 design/에 보관. 활성 manifest·bindings, 추가 필수 관문, 진행 원장, 모든 Python 바인딩의 실제 테스트 전용 커밋 준비 | 시험용 M 스냅샷에서 고정 테스트 7개 중 의도한 실패 2개, 기준 보호 5개 정상. S→S→S 합성 PostgreSQL 왕복 통제 실험 3구간 정상. 통합 후보의 검증은 남아 있다. 실제 spec/tests SHA·핀 검증 결과는 PR #2 본문에서 확인 | 소유자 핀 확인 후 단계 1부터 연속 진행 |
| 고정 Git 객체 재생 | spec `76ff5242f7d29805760c589ad99db9162c6e929c`, 그 단일 직후 tests-only `581a2b50333f4c108916dc486b26ec38af2b2ce6`. 계약 3파일과 추가 관문 해시, 테스트 4파일(고정 테스트·참조 관찰기·합성 왕복 실행) | S 고정 실행기로 validate-spec PASS. 독립 macOS 샌드박스, Python 3.12.13/pytest 9.2.0, 새 PostgreSQL 17에서 verify-red RED. TC-1·7은 기대 assertion 실패, TC-2~6 BASELINE_PASS. [원본 실행 출력](PREAPPROVAL-RED.json) | PR #2의 실제 소유자 핀 대기. 승인 뒤 기본 정책·원래 테스트 분모 수집 및 백엔드 이전. Flutter·기기·전체 CI·후보 왕복은 미실행 |

구현 이력에는 각 커밋의 SHA·변경 경로·승인 핀·검증 환경과 명령·통과/실패/스킵/누락·남은 작업을 누적한다. 차단된 도구/플랫폼은 실패 이유와 재개 조건을 남기고 나머지 관문을 진행한다. 운영 자격·사용자 기록·원본 모델 출력은 기록하지 않는다.
