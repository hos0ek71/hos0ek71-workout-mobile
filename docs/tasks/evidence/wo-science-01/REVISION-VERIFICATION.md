# WO-SCIENCE-01 독립 리뷰 수정 검증

기준 저장소는 hos0ek71/hos0ek71-workout-mobile이다. 기준 main은 `a411313c5914134827108cc02e2c865032bbf5ef`, 기존 [PR #12](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/12)의 명세는 `095754bac653dd3355f424590f34c775b9ff4b80`, 최초 테스트는 `e78461770d66465931bcb21014771c55b3117865`, 리뷰 HEAD는 `334f0304b4dddf16278d5153c122ec5ef11cbbfc`다. 정정 명세는 `0a47739ef9dc8554bc7d322369a2a95771255721`, 그 직후 테스트 전용 커밋은 `7d63a34bf70f19ae630a7eb15a0e23831ab0d97e`다. 새 제출의 HEAD·CI 실행 ID·독립 검토는 대체 Draft PR 본문에서 확인할 수 있다.

## 결함과 수정 근거

| 최초 발견 위치 | 수정 전 관측 | 수정 후 관측 |
|---|---|---|
| WO-SCI-R01 · P1 · #12의 문헌 선택 및 투영 | 하이로우 머신 브랜드가 둘이면 선택되고 기본 PUSH A의 바벨+머신만으로는 선택되지 않았다. 새 양성 등록 사례와 유형 조합 테스트가 모두 리뷰 HEAD에서 실패했다. | 선택한 루틴의 종목 이름을 서버 카탈로그에서 조회해 확인된 머신과 프리웨이트가 모두 있는지 판단한다. 근력·근비대에서 제공하고 유지에서는 제외한다. 브랜드·기구 ID와 타입은 별개다. 합성 모의 응답의 유지 소견에 인용된 연구가 사용자 결과와 블라인드 자료에 남는다. |
| WO-SCI-R02 · P2 · #12의 과부하 관련 연구 선택 | 벤치프레스 40kg 12/12/12 뒤 42kg 8/8/8을 성공했을 때와 42kg 6/6/6 적응 후 8/8/8 달성 시 분석 상태는 모두 weight_up이지만 요청에는 연구가 없었다. 동일한 13개 사례 중 나머지 11개는 기존 정책과 일치했다. | 기존 과부하 분석기가 사용하는 적격 상태 집합을 재사용한다. up/hold/down/stall/adapting/weight_up에서 문헌을 제공한다. 무기록·수집 중·오래된 기록·불완전 기록만으로는 제공하지 않는다. 비교 불가능한 단위와 다른 기구를 합쳐 증량을 만들지 않는다. |
| WO-SCI-R03 · P1 · #12의 테스트 이력 | 검토 HEAD의 최초 테스트 파일에 여섯 번째 함수를 추가했다. 기존 하네스는 테스트 실행 전 `test-only sources changed after RED`로 중단됐다. [원래 실패 실행](https://github.com/hos0ek71/hos0ek71-workout-mobile/actions/runs/47858383626) | 동일 main에서 새 명세와 최초 테스트를 잇달아 커밋했다. 승인된 TC-2의 브랜드 수 기대값 한 줄을 정정했다. 기존 5개 함수와 후속 여섯 번째 함수가 모두 실행된다. 여섯 번째 함수는 별도 파일로 이동했고 함수 소스 SHA-256은 양쪽 모두 `ff52fc16fb45281d45486e3d7597a680f6e25073b4599f2cd1c2fbedd3fbc80a`다. |

데이터 정의와 조회 구현은 `workout-mcp/backend/exercise_catalog.py`에 있다. `lookup_exercise()`는 주동근, 보조근, 동작과 기구 유형을 반환한다. 정해지지 않은 이름은 unknown이다. 기존 분석의 movement() 반환 형태와 현재 저장·승인 계약을 그대로 사용한다. 현재 19종목과 기존 별칭 150개의 주동근·보조근·동작 조회값을 비교했다. DB 스키마와 데이터 변경은 없다. [연구 조건 및 케이블 해석](SELECTION-AUDIT.md)

## 완료 기준과 관측값

아래의 최초 RED는 대체 브랜치에서 제품 구현 전 8개 노드를 실제로 실행한 결과다. 원 PR의 결함 전용 재현은 위 표에 따로 적었다. 함수 경로와 단언 표식은 [기계 판독 실행 연결](../../workout-science-catalog.bindings.json)에 있다.

| AC/TC | 실제 pytest 함수 | 확인한 값 또는 부작용 | 최초 → 수정 후 |
|---|---|---|---|
| 1 | test_catalog_integrity | 원 12편과 신규 14편의 DOI·ID 유일성, 필수 서지, 신규 단독 변경 권한 없음 | RED → GREEN |
| 2 | test_context_selection | 유지 전용 연구·기록에 따른 선택·중복·결정성, 같은 종목의 브랜드 1·2개 모두 비교 연구 제외 | RED → GREEN |
| 3 | test_blinded_citations | 유지·개선·보류 개별 인용과 화면/블라인드 DTO의 출처와 한계 일치 | RED → GREEN |
| 4 | test_change_authority | 배경 논문 단독 변경 보류, 적격 기존 휴식 근거와 함께 제안한 180초 변경만 허용 | RED → GREEN |
| 5 | test_unoffered_citation | 제공하지 않은 실제 연구 ID를 인용하면 invalid_evidence, 후보 0건 | RED → GREEN |
| 6 | test_registered_equipment_citation | 서버 소유 레시피 해시 확인, 기본 PUSH A 확장·분석·요청과 모의 응답 검증, 사용자 결과/블라인드 자료의 DOI·한계, 후보 0건 | RED → GREEN |
| 7 | test_equipment_goal_and_brand_matrix | 10개 운동 구성 × 3개 목표 × 5개 브랜드 변형에서 선택 결과·기구 유형·결정성 확인 | RED → GREEN |
| 8 | test_registered_progression_transitions | 단일 종목 13개 합성 기록의 실제 추세·목표·표본·모델 요청의 연구 ID를 함께 확인 | RED → GREEN |

- 동등 분할에는 머신·프리웨이트·케이블·맨몸·미확인, 운동 목표 3종, 기록의 비교 가능 여부를 사용했다. 경계는 브랜드 0/1/2개와 새 중량의 목표 하단 전후(6·7·8회)다. 순서 뒤집기와 동일 입력 반복으로 결과 불변성을 확인했다. 150개 조합은 고정 입력 전수로 실행되므로 난수 시드가 필요하지 않다.
- 추가 회귀 함수 `test_all_background_papers_reach_real_model_inputs_without_change_authority`는 실제 개발 입력에서 모든 신규 문헌 도달과 네 종류 변경 권한 부재를 확인한다. `test_different_equipment_cannot_form_a_weight_increase`는 실제 레시피에서 나온 두 기록을 다른 기구 슬롯으로 나눠 양쪽이 각각 1회 수집 중인지 확인한다. 기본 레시피로 생성할 수 없는 다중 브랜드 슬롯 조건은 별도 분석 경계에서 시험했다. 실제 기본 레시피의 머신·프리웨이트 동시 사용은 TC-6에서 전 경로를 통과한다.
- 고정한 8개 노드만 선택한 최초 실행은 8 failed, 수정 후 네 파일을 실행하면 추가 회귀 2개 포함 10 passed다. 이 묶음의 스킵은 0이다. 실제 Gemma 대신 모의 transport를 사용했다. Android·iOS 수동 워크플로, 실제 개인 자료, 모델 호출, 운영 전환은 이번 검증에 포함하지 않았다.

## 실험 입력 재계산

`python -m dev.ai04_eval freeze-digest`의 설정 지문은 `554b9819d35f0055086254960d1ee4127c5a63de576bd09a0d3afed003e61717`다. 기존 제출 지문은 `84bc587c5e39a150309d49246533463a867cc6e4c34d357bbae8da643c8c57e2`다. 기존 공개 입력 37개에 새로 공개한 PUSH A/B·PULL B 레시피 17개를 추가해 향후 독립 품질 실험에서 같은 입력을 재사용하지 않도록 했다. 실제 조립한 54개 요청은 모두 서로 달랐다. 해석용 연구는 사례당 1~10편, 전체 고유 연구는 14편이다. `prompt_upper_bound(model_request(project(...)))` 결과는 19,990~32,260이다. 이는 토크나이저 실측이나 실제 청구량이 아니다.

모의 검증기 31개 사례에서 정상 허용 13/13, 무효 거절 18/18이며 별도 정책 사례 8개에서 적격 허용 4/4, 부적격 허용 0/4였다. 모의 모바일 어댑터는 102개 및 서브테스트 8개, 기존 오프라인 실험 평가는 24개 및 서브테스트 19개, 보안 정책 단위 테스트는 6개 통과했다. 전체 Workout·Flutter·하네스·보안의 최종 실행은 PR의 실제 Actions 결과와 대조한다. 헤드별 집계와 스킵 유무는 PR 본문에 기록한다.
