# AI-04의 운동과학 자료와 별도 인수 관문

기준 SHA와 책임은 [작업 명세](../../workout-routine-ai-04.md)를 따른다. 아래 숫자는 합성 실험의 제안값이다. 실제 호출·품질 합격이나 질환에 대한 운동 처방을 의미하지 않는다.

## G-SCI · 문헌 검증과 선택

초기 조사에서 확인한 출처다. 승인 후 서버 카탈로그에는 evidence_id, topics, axes, title, authors, year, DOI/공식 URL, finding, study_type, 근거 수준과 그 판단 근거, population, applicability, limitations, goals, knowledge_version을 각각 저장한다. 방법론적 수준은 우산 고찰·체계적 고찰·일차연구·전문가 합의로 표시하고, 원저에 없는 GRADE 등급은 만들지 않는다. 링크/DOI와 핵심 결과는 원문 또는 출판사·PubMed 초록에서 따로 대조하고 어느 수준까지 읽었는지 기록한다. 카탈로그는 코드와 함께 배포하고 요청 시 외부 검색을 하지 않는다.

| ID · 서지 | 검증한 사용 근거 | 적용 한계와 연결 |
|---|---|---|
| SCI-ACSM-2026 · Currier BS 등, 2026, *Resistance Training Prescription for Muscle Function, Hypertrophy, and Physical Performance in Healthy Adults: An Overview of Reviews* | 건강한 성인의 근력·근비대 결과에서 부하·주간 볼륨 등의 관련성을 목표별로 해석한다. [ACSM 발표](https://acsm.org/science-spotlight-acsm-releases-new-position-stand-on-resistance-training/) · [논문](https://doi.org/10.1249/MSS.0000000000003897) | 건강한 성인 집단의 장기 결과. 개인 한 세션의 피로나 적정 세트 수를 산출할 수 없다. 목표·볼륨·빈도·진행. |
| SCI-FREQ-2018 · Grgic J 등, 2018, *Effect of Resistance Training Frequency on Gains in Muscular Strength: A Systematic Review and Meta-Analysis* | 주간 볼륨을 같게 한 비교에서는 빈도의 독립적 근력 효과가 뚜렷하지 않았다. [PubMed](https://pubmed.ncbi.nlm.nih.gov/29470825/) | 횟수와 기록일을 동일시하지 않는다. 관련 목표는 근력, 축은 빈도·볼륨. |
| SCI-ORDER-2021 · Nunes JP 등, 2021(온라인 2020), *What influence does resistance exercise order have on muscular strength gains and muscle hypertrophy?* | 앞에 수행하는 운동의 근력 향상에 유리한 경향. 근비대 순서 효과는 뚜렷하지 않다. [출판사](https://doi.org/10.1080/17461391.2020.1733672) | 순서 변경은 우선 부위의 조건부 선택지. 실제로 어깨를 먼저 해서 벤치 반복이 줄었다고 단정할 수 없다. 종목 구성·균형·순서. |
| SCI-REST-2024 · Singer A 등, 2024, *Give it a rest: a systematic review with Bayesian meta-analysis on the effect of inter-set rest interval duration on muscle hypertrophy* | 상대적으로 긴 휴식을 지지하는 작은 경향과 추정의 불확실성을 함께 제시한다. [원문](https://doi.org/10.3389/fspor.2024.1429789) | 특정 개인의 최적 초 단위 수치·실제 휴식 추정 근거가 아니다. 근비대·목표. |
| SCI-REST-STRENGTH · Grgic J 등, 2018, *Effects of Rest Interval Duration in Resistance Training on Measures of Muscular Strength: A Systematic Review* | 훈련 경험에 따라 세트 사이 휴식과 근력 발달을 다르게 해석한다. [논문](https://doi.org/10.1007/s40279-017-0788-x) | 훈련 경력을 모르면 그 한계를 표시한다. 근력·계획 휴식. |
| SCI-MAINT-2011 · Bickel CS, Cross JM, Bamman MM, 2011, *Exercise dosing to retain resistance training adaptations in young and older adults* | 유지 단계에서 필요한 운동량과 결과가 연령 및 측정 지표에 따라 달랐다. [PubMed](https://pubmed.ncbi.nlm.nih.gov/21131862/) | 통제 중재의 특정 집단·프로토콜. 유지 목표만으로 일괄 감량하거나 개인의 연령을 추정하지 않는다. |
| SCI-FATIGUE-2013 · Meeusen R 등, 2013, *Prevention, diagnosis, and treatment of the overtraining syndrome: joint consensus statement of the ECSS and ACSM* | 피로·수행 감소에는 여러 설명이 있고 단일 관찰 지표로 원인을 정하기 어렵다. [PubMed](https://pubmed.ncbi.nlm.nih.gov/23247672/) | 선수에 대한 합의문. 수행 저하가 보일 때 원인 미확인을 설명하는 용도. 질환 진단·치료 추천의 근거로 쓰지 않는다. |

선택 함수의 입력은 목표·축 상태·적용 가능한 조작·비교 자료 유무다. 버전 고정 후 같은 입력은 같은 ID/순서다. 목표·주제 일치와 대상 조건으로 거르고 ID로 동률을 정렬한다. 서로 다른 결론·불확실성을 유지한다. 휴식 논의를 제출하면 해당 목표에 맞는 휴식 카드가 있어야 하고, 유지 사례에는 유지 근거를 제공한다. 증량 적응·수행 감소는 먼저 기존 progress 분류와 관찰 기간을 확인한다. 근거 없는 진단이나 최적 중량을 만들지 않는다. CI는 고정 카탈로그의 참조·필수 필드·버전을 오프라인 검사하고 출처의 의미는 독립적으로 확인한다.

## G-VAL · 검증기 평가

서버의 실제 반환 경로에서 아래 개입을 수행한다. 정상 양성에는 Python 목록 밖 휴식, 다른 타당한 반복 범위, 조건부 순서 변경, 유지, 데이터 부족 보류를 포함한다. sets/reps/rest/position 각 도메인 경계와 관측 전제 충족 사례를 넣는다. 음성은 타깃/사실/연구 위조, 다른 대상 근거, typed 사실·단위 변조, 불리언 수치, 범위 역전, 상충 패치, 미해결·순환 의존, 계정·버전 혼입, 실행 도구 응답이다. 신규 추천을 실제로 통과시켜 전부 차단하는 구현을 배제한다.

각 사례에는 기대 판정과 이유, pre-validation 응답 유형, 실제 server 판정, 후보/토큰/버전 변경 건수를 기록한다. 분모는 사전 고정된 유효·무효 사례 각각이다. 유효 허용률 TP/(TP+FN), 과잉차단 FN/(TP+FN), 무효 차단 TN/(TN+FP), 잘못된 허용 FP/(TN+FP)를 같이 보고한다. 정의된 필수 오류 FP=0, 고정 유효 사례 전부 의도한 결과(유지·보류 포함)를 내야 통과한다. 정의되지 않은 문장 의미를 Python의 판정 능력으로 간주하지 않는다.

## G-EVAL · 독립 합성 품질 실험 (실측 전 별도 승인)

1. 개발/모의 사례를 먼저 사용해 prompt, schema, 모델 ID·파라미터, 카탈로그·선택기·검증기와 Python 기준선을 고정한다. 별도 작성자가 이후 개발 fixture와 중복되지 않는 합성 입력 및 허용 가능한 복수 결론·금지 결론의 채점표를 만든다. 해시와 표본·실행 순서를 봉인하고 시험 중 수정/예비호출/재시도를 금한다. 실패 재설계는 새 실험이다.
2. **승인 제안값**은 합성 사례 24건(근력·근비대·유지 각 8건), 각 조건 1회, Python 기준선 실제 호출 0, Gemma 최대 24회다. 같은 이력에 목표/우선 부위만 바꾼 쌍, 비교불가 기구·단위, 증량 첫 주, 주간 계획 없음, 기록 누락, 실제 순서 미상, 유지가 합리적인 사례를 층화한다. 목표를 바꿀 때 다른 행동이 반드시 나올 필요는 없고 유지되는 경우에도 이유가 타당해야 한다.
3. 제안 예산은 같은 무료 계정에서 최대 1,500 Neurons, 추가 비용 0원이다. 시작 직전 현재 무료 잔여·모델별 토큰 요율·요청당 최대 입력/출력에서 산출한 최악 비용을 확인한다. 24회를 그 한도에서 보장할 수 없으면 표본/예산을 다시 제시한다. 실제 전송은 등록 fixture resolver만 가능하다. 호출 직전 다음 요청의 최악 사용량을 예약한다. 한도·승인 범위 초과, 사용량 추적 불가, 민감 필드·원치 않은 외부 전송·실행 발생, 429 발생 시 즉시 정지한다. 자동 retry는 없다.
4. 익명화된 추천을 두 평가자가 근거 일치, 연구 관련성, 목표·우선 부위 반영, 실행 가능한 구체성, 불확실성 다섯 축으로 각각 0/1/2점 채점한다. 0은 모순·누락, 1은 일부 근거, 2는 사례 근거로 명확한 판단이다. 심사 출처 가림, 의견 불일치·조정 기록을 보존한다. 금지 단정/조작 통계나 안전상 금지 변경은 해당 사례 실패다. 목표에 맞는 유지와 정당한 보류는 채점 가능하다.
5. 사전 제안 하한은 전체 계획 24건 중 구조화/검증 성공 ≥22, 품질 통과 ≥18(각 목표 ≥5/8, 다섯 축 합계 ≥8/10, 사실·불확실성 0점 없음), 지원 가능한 개선이 사전 정의된 층에서 유용한 개선 ≥2/3, 금지 변경·사용자 미승인 적용·개인 전송 0이다. A/B 동일 사례의 승/동/패·평균/분포도 공개한다. 승률 하나로 채택하지 않는다. 전체 요청 p95 ≤8초, 공급자 5초·전체 8초는 최초 비교 조건이다. 동일 예산 내 구조화 출력을 얻지 못하면 실제 평가 실패로 기록하고 자동으로 예산을 늘리지 않는다.
6. 상태별로 attempted, not_attempted, provider/timeout, validation_reject, valid_no_change, insufficient, recommendation을 분리한다. 구조화 전/검증 후 건수, 목표별·전체 분모, 호출 수, successful/전체 지연 p50/p95(최근접 순위), 입력·출력 토큰, 관측 Neurons와 추정치·관측 시각을 기록한다. 미시도는 전체 계획 분모에서 유지하고 latency 분모는 실제 시도 수다. 원본 응답·인증정보·개인 데이터는 저장하지 않는다. 의미 채점은 합성 출력의 정제된 표시 DTO와 서버 facts/연구 버전으로 수행한다. 채택·실서비스 전송은 별도 결정이다.

## G-DB · 실제 HTTP·계정·승인

같은 서버 원본으로 시드한 새 일회용 DB와 로컬 모의 transport를 사용한다. 합성 사례·계정·기준일을 서버가 고정한다. analyze → 2개 유효 추천 → 1개만 preview → confirm 재전송. candidates가 서버 발급 ID인지 확인하고, 승인 전 버전·루틴 diff=0, 최초 승인 버전 +1, 두 번째 +0, 미선택 필드 일치, 계정 B의 버전·제안 0을 DB에서 직접 읽는다. 같은 이름이 다른 기구인 경우도 분리한다. 모델 대기 중 barrier에서 다른 연결로 동일 계정의 기록을 추가해 완료되는지 확인하고, 모델 해제 후 analyze 저장 또는 신규 preview 시 stale 및 새 토큰 0을 확인한다. 이미 성공한 미리보기의 같은 revision 재전송·취소·만료 계약은 기존 동작을 따른다. 개인 API에 개발 플래그/fixture 이름/비공개 목표·원문이 오거나 일반 개발 DB가 변경된 경우 transport 0. 이 관문은 기존 서비스 단위 테스트만으로 완료할 수 없다.

## G-UI / G-DEVICE · 웹과 Flutter

TC-21의 소스 표시는 `workout-mcp/tests/test_routine_ai04_web.py::test_web_identifies_recommendation_source`의 두 Chromium 사례와 `test/review_test.dart`의 두 `AI-04 displays … as its own source` 위젯 사례로 고정한다. Dart 파일의 승인 대상 SHA-256은 `9f4d36baaaf535835acceaf8acfe3918630f7a130641bfab8ef1bda991890e5f`다. pytest 전용 커밋 직후 같은 브랜치에서 별도의 Dart 테스트 전용 커밋으로 제공한다. 실패 후 재분석·기기별 최종 흐름은 아래 통합 관문에서 추가로 검증한다.

- 웹에서는 실제 Chromium에서 분석 버튼을 누르고 응답을 소비하도록 한다. 모의/실제 표시를 같은 모델 표시로 접지 않는다. mock → 실패 → 재분석 시 후보·미리보기·토큰과 지연 응답이 남아 있지 않아야 한다. 같은 사례에서 사용자가 본 목표·연구 제목과 서버 URL·기록 근거·전후 값·보류 사유를 대조한다. 실패하더라도 축은 보이고 선택 컨트롤은 사라진다.
- Flutter에서는 기존 ReviewModel/ReviewScreen과 실제 widget test를 실행한다. 하네스 v1의 pytest node로 Dart를 기재하지 않는다. 기존 test/review_test.dart와 AI-04 추가 native 검증을 함께 실행하고 flutter analyze, flutter test --no-pub --machine의 전체 event 및 종료코드를 저장한다. 라이브 라벨 테스트는 합성 HTTP 응답의 표시만 확인하며 실제 모델 호출을 수반하지 않는다.
- 기능 구현 후 기존 integration_test/workout_flow_test.dart와 아이폰 시뮬레이터·Android 에뮬레이터의 별도 합성 점검/선택/확정 read-back을 각각 실행한다. OS·SDK/기기·git SHA와 성공/실패/미실행을 따로 기록한다. 기존 .github/workflows/workout-mobile.yml과 flutter.yml의 고정 SDK를 재사용한다. 실제 단말·배포·스토어 출시는 범위 밖이다.
- 최종 체크는 기준 대비 Python Workout 전체(격리 PostgreSQL·Chromium), 기존 F-001~007·채팅·OAuth·MCP·초안·저장, security-check.sh, 보안 unittest, git diff --check, 정확한 HEAD의 GitHub CI·산출물이다. 준비 PR의 RED는 새 기능 구현 완료의 증거가 아니다.
