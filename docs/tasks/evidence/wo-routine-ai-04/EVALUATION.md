# AI-04 합성 추천 평가

## 오프라인 평가

저장소 루트에서 Workout 의존성을 설치한 Python으로 실행한다.

```sh
python -m dev.ai04_eval validator
(cd workout-mcp && python -m pytest -q tests/test_ai04_science_evaluation.py tests/test_ai04_evaluation_gates.py)
```

실제 합성 분석 → LangChain 프롬프트 → 모의 completion → 실제 응답 검증기를 통과한 개발용 31건의 결과다. DB나 승인 서비스를 호출하지 않는 평가다. 승인/저장 부작용은 별도 G-DB에서 확인한다.

| 사전 분류 | 수 | 관측 |
|---|---:|---|
| 정상 변경 | 10 | 새로운 휴식, 기존과 다른 휴식, 세트·반복·휴식·순서 각각의 상·하한 10건 모두 의도한 변경 생성 |
| 유지·보류 | 3 | 정상 유지, 기록 없음, 볼륨 근거 부족이 있는 증가 제안에서 각각 의도한 상태와 후보 0건 |
| 무효 | 18 | 타깃·기록/논문 위조, 다른 운동의 사실, 값/단위 변조, 금지값/필드, 충돌·의존·계정/버전·도구 출력을 각각 거절 |
| 결과 | 31 | TP 13, FN 0, TN 18, FP 0. 유효 허용률과 무효 차단률 각각 100%. 과잉 차단·잘못된 허용 각각 0%. 외부 호출 0회 |

극단값을 포함한 양성 사례는 검증기가 저장 가능한 값을 처리하는지 확인한다. 극단값의 처방 타당성은 별개다. CLI의 행별 결과에는 입력 분류·기대 상태·실제 상태·오류 코드·후보 및 응답 토큰 발급 개수·모의 호출 수가 있다.

## PR #10 독립 리뷰 결함 재검증

기준 main `3fbcb221`, 승인 명세 `4caf6c3f`, 수정 전 `09f55342`, 재현 테스트 커밋 `b811181d`다. 최초 명세, 22개 시나리오, 49개 실행 연결과 최초 테스트는 보존한다. 각 사례는 합성 입력으로 실행한다. [연구별 출처 및 적용 한계](SCIENCE-POLICY.md)와 [최종 HEAD·CI·독립 리뷰 기록](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/10)을 함께 참조한다.

| 결함 | 수정 전 재현 → 기대 결과 | 대표 회귀 테스트 (workout-mcp/tests/) |
|---|---|---|
| R01 | 첫 45kg 기록에 세트 3→4 허용 → 증가안만 보류, 다른 적격 변경 유지. 실제 비교 기록과 부위 운동량 근거를 갖춘 독립 제안 허용. 주간 계획 미입력은 예상 주간 세트 미산출. | test_ai04_policy_regressions.py의 `test_r01_first_heavier_session_has_no_comparison_and_only_that_change_is_withheld`, `test_r01_muscle_weekly_volume_and_exercise_sets_have_distinct_denominators` |
| R02 | 유지 용량 논문만으로 휴식 150→180초 허용 → 해당 제안 보류. 제한적으로 전용 가능한 휴식 연구는 사용 조건과 주의 표시. 가짜 연구 ID는 묶음 거절. | 같은 파일의 `test_r02_maintenance_dose_paper_cannot_justify_rest_but_preserves_order_and_axes`, test_ai04_research_applicability.py의 `test_r02_maintenance_rest_requires_an_explicit_limited_transfer` |
| R03 | 주간 계획 입력 순서를 바꾼 6개 사례가 실제 요청 3개로 중복 → 공통 프롬프트 조립 경로에서 개발 자료 및 독립 자료와 비교해 추론 전에 중지. 목표·우선 부위·실제 종목 순서·수행 차이는 보존. | test_ai04_review_evaluation_regression.py의 `test_r03_six_recipes_three_wire_inputs_stop_without_inference`, `test_r03_digest_matches_runtime_preserves_order_goal_and_history` |
| R04 | 반대되는 불확실성을 적어도 채점 내용 동일 → 항목별 인용·한계·의존·보류 사유와 연결된 서버 자료를 보존. 기준선의 미제공 필드는 null. 정제한 사전 제안과 사후 채택·보류·거절은 채점 자료와 분리. | 같은 파일의 `test_r04_item_uncertainty_reasons_and_individual_citations_survive_blinding`, `test_r04_private_trace_links_each_submitted_change_to_its_disposition` |
| R05 | 증량 상태·표본 수·집계도 직접 관측으로 전송 → 모의 transport가 받은 45kg/6회는 observed, 설정 3세트는 planned, 적응·비교 표본 1과 집계는 derived. 실제 수행 집계와 계획 집계의 기초 자료도 표시. | test_ai04_fact_provenance.py의 `test_r05_new_load_separates_recorded_sets_plan_and_interpretation`, `test_r05_calculated_frequency_volume_and_plan_have_separate_bases` |

재현 테스트 커밋에서 Python 정책 사례 16개 중 12개, 문헌 사례 3개, 평가기 사례 7개 중 6개, 출처 사례 2개, Chromium 및 Flutter의 주의 표시가 수정 전 기대 동작을 충족하지 못했다. 기존에 통과하던 사례도 유지했다. 이후 자체 리뷰에서는 혼합 인용의 주제, 운동일이 전혀 없는 기간, 모델 응답의 제안 순서와 서버 판정 연결, 채점자용 출처 가림, 화면의 서버 확인 근거도 검증했다.

수정한 오프라인 검증기는 최초 31개 사례와 별도로, 실제 후보 선택 자격을 검증하는 8개 사례를 보고한다. 4개 적격 제안을 모두 허용했고 4개 부적격 제안을 모두 보류했다. 같은 고정 표본에서 잘못된 허용과 과잉 차단은 각각 0건이다. 신규 루틴에 대한 유효성, 실제 모델 품질 및 Android·iOS 기기 검증은 이 수치로 판단할 수 없다.

카탈로그 7건은 `workout-mcp/backend/routine_review_science.json`에 있다. [승인 근거와 출처](ACCEPTANCE.md)의 원문/서지 정보를 대조했다. PubMed·출판사 초록 또는 원문 확인 범위는 카드별 verification에 기록했다. 연구 등급은 연구 설계의 설명이다. 가중치를 이용해 특정 개인의 최적 세트나 휴식을 계산하지 않는다. 2024년 휴식 메타분석은 이미 긴 휴식의 추가 연장 효과가 불확실하다고 보고한다. 그러므로 150→180초는 새로운 값을 표현할 수 있는지 확인하는 예다. [Singer 등 원문](https://doi.org/10.3389/fspor.2024.1429789)

### 재리뷰에서 남은 P1 세 건

재리뷰 대상은 `c4e662b0`이다. 제품 코드 수정 전에 모의 전송 및 저장 키 테스트 14건의 실패를 [첫 테스트 커밋](https://github.com/hos0ek71/hos0ek71-workout-mobile/commit/4faaba31ba228d1914434a1f55916df40c1f520e)에 기록했다. 같은 날의 충돌 기록을 역순으로 배치한 6건이 추론에 도달하는 사례도 [두 번째 테스트 커밋](https://github.com/hos0ek71/hos0ek71-workout-mobile/commit/0538f2833bb23a0c869d57cb3b7f58cc5f1e380b)에서 재현했다. 두 실험 모두 모의 전송을 사용했다.

| 결함 | 재현 입력과 수정 후 관찰 기준 | 영구 회귀 파일 |
|---|---|---|
| R01 | 한 합성 계정에서 같은 날 같은 벤치프레스 35kg 기록을 두 번 입력하면 분석 전에 레시피를 거절한다. 반복수·중량·단위가 달라도 같은 저장 키다. 다른 날짜, 다른 종목, 같은 날의 서로 다른 기구와 기구 미지정 기록은 각각 보존한다. | `workout-mcp/tests/test_ai04_synthetic_record_identity.py` |
| R03 | 공개된 세 목표의 개발 사례를 새 이름과 채점 설명으로 다시 등록하면 실제 모델 입력의 지문이 일치해 첫 호출과 예산 예약 전에 중단한다. 같은 저장 키의 충돌 행을 역순으로 등록하면 레시피 자체가 거절된다. 독립 자료를 임의로 대체하거나 표본을 줄이지 않는다. | `test_ai04_development_exclusion.py`, `test_ai04_synthetic_record_identity.py`, `test_ai04_review_evaluation_regression.py` |
| R05 | 새 중량을 한 번 수행한 경우 비교값이 없다. 같은 조건의 기록이 두 번이면 두 수행을 비교할 수 있고 장기 추세는 미판정이다. 모델에 전달하는 축과 기구의 비교 상태, 누락 설명, 구간별 추세 판정을 실제 비교값에 연결한다. | `workout-mcp/tests/test_ai04_comparison_metadata.py` |

개발 레시피의 입력 지문은 현재 모델 설정으로 다시 계산한다. 공개된 프로토콜 리허설은 예산·중단·채점 절차를 모의 환경에서 확인하는 데 사용하고, 실제 독립 실험의 표본에서는 제외한다. 최종 HEAD별 전체 회귀·CI 결과와 구현에서 분리한 재리뷰 기록은 [PR #10](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/10)에 보관한다.

### R07 · 사용자에게 제시하는 변경의 수행 근거

수정 전 `28359112`에서 모델에는 실제 비교값을 전달하면서 서버는 기존 과부하 분석기의 상태로 휴식 변경을 판정했다. 40kg 벤치프레스의 다른 두 운동일에서 총반복 30·31회가 확인된 경우에는 휴식 150→180초가 보류됐고, 41kg 이후 45kg 첫 회차는 같은 중량의 비교쌍이 없어도 허용됐다. 세트 수 또는 반복 범위를 낮추는 변경에서도 같은 역전이 재현됐다.

검증기는 모델 요청을 조립한 서버의 기구·구간별 비교값을 그대로 사용한다. 공유 목표는 해당 종목의 모든 기구에서 비교할 수 있어야 한다. 다른 종목의 기록 부족은 해당 종목의 변경 자격에 영향을 주지 않는다. 적용 가능한 경우 서버가 사용한 비교값을 후보의 근거로 표시하고, 장기 추세 미판정은 별도 안내한다. 운동량 증가에는 기존 수행 인용·볼륨·연구 조건도 적용한다. 검증 기록의 버전은 `ai04.policy.3`이다.

영구 회귀는 `workout-mcp/tests/test_ai04_rest_comparison.py`에 있다. [첫 재현 커밋](https://github.com/hos0ek71/hos0ek71-workout-mobile/commit/47012467323e9c4bb3c9d81d74b97897b0df6af1)에서는 위 두 조건과 세 변경 종류의 조합 6건 및 두 기구 모두에 비교값이 있는 양성 사례가 기능 단언에서 실패했다. 두 번째 기구에 한 기록만 있는 사례는 보류 판정을 통과했지만 신규 공개 입력의 개발 목록 등록이 누락되어 실패했다. 두 번째 기구에 기록이 없는 사례는 처음부터 통과했다. [추가 재현 커밋](https://github.com/hos0ek71/hos0ek71-workout-mobile/commit/54c08629fed4bd9d581ff5a7c7704d6f677496f3)에서는 동일한 역전이 모델 입력의 운동 목표 축에도 나타남을 확인했다. 최종 검증은 후보·보류 사유·실제 표시 근거·독립적인 순서 변경 보존 및 개발 사례의 평가 배제까지 확인한다.

## 독립 품질 평가 준비

현재 등록된 실측 실험은 0건이다. 모의 검사 통과로 추천 품질을 평가하거나 유료 전송을 열 수 없다. 먼저 아래 값을 저장한 뒤 독립 작성자가 개발 fixture와 구별되는 사례·채점표를 작성한다.

```sh
python -m dev.ai04_eval freeze-digest
```

별도 승인 시 저장소 소유자가 검토한 `workout-mcp/backend/routine_review_holdouts/<experiment>.json`의 SHA-256을 같은 디렉터리 `approved.json`에 실험 ID로 등록한다. CLI는 임의의 파일 경로·prompt·사용자 스냅샷을 입력받지 않는다. 레지스트리와 manifest는 실험 승인 후 리뷰된 Git 변경으로 제공한다. 별도 독립 holdout 데이터 및 예산을 봉인하기 전에는 실제 실행이 차단된다.

| Manifest 필드 | 의미 |
|---|---|
| id, owner_approval, spec_sha, config_sha256, utc_day, model | 실험 ID·승인 근거(원문 참조)·명세 SHA·고정 코드/지식/검증기 해시·승인 UTC 날짜·모델 |
| account_sha256, rate_source | 무료 계정 ID의 SHA-256, 실험 당일 확인한 공식 토큰 요율 출처와 확인일. 인증정보는 저장하지 않는다. |
| budget | max_calls, max_neurons, daily_free, max_prompt_tokens, max_output_tokens(512), input_neurons_per_million, output_neurons_per_million. 정수이며 실험 전에 동결한다. |
| cases | 고정 순서 배열. id, recipe, allowed_conclusions(복수 허용 결론), forbidden_conclusions, improvement_possible. 목표별 수는 균등하며 등록한 레시피만 허용한다. |
| recipe | routine, goal, priority, weekly_plan은 서버 enum. sessions의 한 행은 [카탈로그 종목 순번(1부터), 기준일로부터 며칠 전, 기구 순번(0은 미지정), 단위(kg/lb/unspecified), 중량, 세트별 반복 배열]. 임의 이름·계정·메모·개인 기록 DTO는 받을 수 없다. |
| quality_gates | validated, quality_pass, per_goal. [제안 표본·합격선](ACCEPTANCE.md)을 실험 전 별도 승인한다. |

사전에 모든 합성 prompt의 UTF-8 바이트와 고정 템플릿 여유분을 이용해 보수적으로 입력 토큰 상한을 점검한다. 개별·전체 최악비용이 무료 잔여량/승인 한도를 넘으면 요청 0회로 종료한다. 모의 입력이라도 승인한 날짜·계정·코드 해시가 바뀌면 다시 확인한다. 24건·최대 1,500 Neurons는 승인 후보이며, 이 예산에서 전부 실행 가능하다고 가정할 수 없다. 예상보다 큰 입력은 실험 전에 조건 조정이 필요하다.

다음은 승인된 단일 실험의 명령 형식이다. 계정과 인증용 토큰은 기존 Cloudflare 어댑터와 같은 로컬 환경변수로 전달한다. CLI가 지정하는 실제 전송 기준은 요청당 최대 1회, timeout 5초, 전체 요청 8초다.

```sh
python -m dev.ai04_eval live --experiment APPROVED_ID --used-today OBSERVED_NEURONS
python -m dev.ai04_eval record-after --experiment APPROVED_ID --used-today OBSERVED_NEURONS --observed-at-utc OBSERVED_UTC_ISO8601
```

실험 디렉터리는 로컬 `~/.local/state/workout-ai04/<experiment>/`에 독점 생성된다. 호출 전에 해당 회차의 최대 사용량을 예약하고, UTC 날짜/사례에 결합한 일회 권한을 소비한다. 기존 디렉터리로는 재개·재실행할 수 없다. 장애·429·사용량 누락 시 중단하고 나머지를 not_attempted로 남긴다. 비정상 종료 때 reserved가 남을 수 있어 실제 시도 여부가 확실해질 때까지 동일 실험을 재시도하지 않는다. 실험 중 같은 무료 계정의 다른 추론은 분리해야 전체 계정 대시보드 차이를 해석할 수 있다.

measurement.json에는 계획/시도·미시도, 결과 상태, 오류 유형, 검증 전 구조화 여부, 토큰, 예상 Neurons, 전체/성공 p50·p95, 시간 범위를 저장한다. 원문 응답·인증정보는 저장하지 않는다. account-observation.json은 수동 새로고침한 사후 계정 사용량과 UTC 시각을 별개로 보존한다. 날짜가 바뀌었으면 전후 사용량 차이를 계산하지 않는다. 관측이 없으면 사용량 추정치를 실제 계정 관측값으로 취급하지 않는다.

## 두 평가자의 채점

두 사람에게 grading-packets.json을 제공한다. 개인 식별 정보나 출처 라벨이 없는 합성 응답 좌/우에 대해, 운동 관측 근거와 연구 인용, 사용자 목표, 구체성, 불확실성의 다섯 축을 각각 0/1/2로 채점한다. 두 팔의 내용 자체는 서로 다를 수 있다. 각자는 별도의 rater 값을 가진 파일을 만들고, 쌍별 정답 매핑 파일 private-arm-key.json은 채점자에게 주지 않는다.

각 평가 파일은 아래 형태다. cases에는 제공된 모든 쌍에 대해 left, right 둘 다 기록한다. 불일치가 생긴 쪽만 조정 파일에 `{사례ID: {left 또는 right: {reason, rating}}}` 형식으로 근거와 최종 판정을 기록한다. 일치한 경우 조정 파일은 빈 객체다.

```json
{"rater":"rater-A","cases":{"EXAMPLE":{"left":{"scores":{"facts":2,"science":1,"goal":2,"practicality":2,"uncertainty":2},"forbidden":false,"useful_improvement":true},"right":{"scores":{"facts":2,"science":1,"goal":2,"practicality":2,"uncertainty":2},"forbidden":false,"useful_improvement":true}}}}
```

```sh
python -m dev.ai04_grading APPROVED_ID EXPERIMENT_DIRECTORY RATER_A_JSON RATER_B_JSON ADJUDICATIONS_JSON
```

채점 결과는 전체 계획 분모·목표별 통과 건수, 금지 결론 수, 개선 가능 층의 유용한 변경 비율, 쌍별 승/무/패·미비교 수와 팔별 점수를 포함한다. 운영 데이터 허용·활성화는 이 도구가 결정하지 않는다. 독립 사례·실제 모델 품질과 두 평가자의 운동과학적 판단은 아직 미검증이다.
