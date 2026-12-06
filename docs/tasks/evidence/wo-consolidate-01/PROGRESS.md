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

### 자체 리뷰와 재개점

첫 구현 `e69e5ea32949630ccd36a008ee9a201a224e0c3c`에서 세 플랫폼 연결 및 구→신→구 합성 저장 0→1→2를 확인했다. Flutter 기준·후보 모두 24개 사례 완료, iOS 디버그 시뮬레이터 실행 파일을 확인했다. 첫 보안 CI는 JUnit 처리의 Bandit 검사에서 실패했다. JUnit 리더는 입력 크기와 DTD를 제한하고 회귀로 확인한다.

고정 S의 독립 체크아웃과 후보에서 pytest 관찰기를 각각 실행했다. S 313개 및 하위 135개, 후보 319개 및 하위 135개의 부모·하위 식별자가 일치했다. 시각으로 생성되는 exp·nbf와 반복되는 동일 입력은 시각 값 정규화와 동일 입력의 순번으로 식별한다. [고정 원본 회귀 목록](../../../../dev-harness/templates/workout-source-regression.json)을 후보 전체 실행에서 대조한다. 원격 증거에서 하위 결과 하나를 없애도 일치하던 문제를 재현해 독립 재생의 결과 비교에 하위 식별자·판정을 포함했다. 최종 SHA, 기기 작업 및 전체 수용 관문의 상태는 PR #2 본문에서 확인한다.

커밋 `3e40740a2e5e51c03b058a1790c8b46a9704ab90`의 Linux 하네스와 Flutter 회귀는 통과했다. 보안 CI가 회귀 목록의 합성 호스트형 파라미터를 발견했다. 읽을 수 있는 파라미터 허용 범위를 줄이고 같은 원본 실행에서 목록을 다시 생성했다. iPhone 시뮬레이터에서는 승인 버튼 탭이 하단 탐색 영역에 닿아 과거 날짜가 그대로 남는 RED를 확인했다. 기기 테스트는 요청 완료를 기다리고 실제 탭 가능한 버튼 중앙을 맞춘 뒤, 서버 재조회에서 저장 날짜와 반복수를 모두 확인한다. 각 기기 job은 별도의 호스트 HTTP 재조회 결과를 실행 SHA·attempt와 함께 보존한다. [기기 RED](https://github.com/hos0ek71/hos0ek71-workout-mobile/actions/runs/47656756062)
Android의 첫 실행은 APK 서명 확인을 통과한 뒤 호스팅 러너의 여유 공간이 0 MB가 되어 API 36 시스템 이미지 설치에서 종료됐다. 기기 테스트 전에 일회용 Linux 러너의 미사용 SDK 공간을 확보하도록 수정했다. [Android 첫 실행](https://github.com/hos0ek71/hos0ek71-workout-mobile/actions/runs/47656752799)

대상 저장소의 .gitignore만 수정해도 원본의 구직 프로젝트 전용 workflow를 요구하던 문제는 새 회귀에서 실패한 뒤 수정했다. 기본 보안·하네스 검사는 그대로 요구한다. 원본 Workout 72개 경로 모두 존재하고 목표 도구 정의 참조를 통합한 agent_public.py를 제외한 71개는 원본 blob과 일치한다. 대상 기준 129개 중 python/workout 밖에서 제거된 경로는 0개다. 공통 지침·이관 문서의 상대 파일 링크 검사에서 누락된 경로는 0개였다.

Android 공간 확보 후 에뮬레이터 부팅, APK 검사 및 어댑터 11개가 통과했다. 앱을 시작하기 전 toybox nc 보조 점검에서 빈 HTTP 본문이 jq로 전달되어 종료 코드 4가 발생했다. 기기 내 Flutter HTTP 클라이언트로 합성 상태·review·chat을 모두 검증하고, 앱과 같은 기본 주소(Android 10.0.2.2, iOS 127.0.0.1)로 저장 흐름을 실행한다. 호스트는 별도로 같은 확정 기록을 재조회한다. [Android 보조 점검 재현](https://github.com/hos0ek71/hos0ek71-workout-mobile/actions/runs/47657659112)

91ac50b의 iPhone 시뮬레이터는 완료했다. Android API 36 에뮬레이터에서는 APK 설치 및 Dart 테스트 시작 후 기기 자체가 adb 목록에서 사라졌다. 테스트 종료 코드 79를 확인한 뒤, 사라진 기기를 계속 대기하던 진단 단계만 취소했다. 메모리 부족 여부는 이 로그에서 확정할 수 없다. 같은 Android SDK 36으로 앱을 빌드하고 디버그 APK 서명을 검증한 뒤, 전용 API 30 에뮬레이터에서 같은 사용 흐름을 검증한다. 호스팅 러너에서 Gradle·에뮬레이터 메모리를 제한하고 기기 연결이 끊겨도 호스트 진단부터 남긴다. [API 36 실행 기록](https://github.com/hos0ek71/hos0ek71-workout-mobile/actions/runs/47658869603)

API 30 이미지도 호스트 Emulator 37.3.10에서 Dart 테스트 시작 37초 후 기기가 사라졌다. 종료 후 호스트 가용 메모리는 6.7 GiB, 디스크는 13 GiB였고 커널 OOM 기록은 관측되지 않았다. 원인은 미확정이다. CI 전용 에뮬레이터를 [Google 공식 아카이브](https://developer.android.com/studio/emulator_archive)의 35.6.11 및 게시된 SHA-256으로 고정하고, Android에서는 adb reverse 경유 loopback과 소프트웨어 그래픽으로 원래 Dart 검증을 실행한다. 실패 시 실시간으로 수집한 앱 로그를 남긴다. [37.3.10 실행](https://github.com/hos0ek71/hos0ek71-workout-mobile/actions/runs/47660837646)

### 독립 리뷰 후속 · WO-CONS-IR-01 / WO-CONS-IR-02

최초 리뷰 HEAD는 `02e8d686311f6666aeeecc9ae0c056b58fb97c50`이다. 승인된 명세와 테스트 핀은 동일하다. 다음 테스트는 `dev-harness/tests/test_consolidation_review_evidence.py`에 남겼다.

| 결함 | 재현과 수정 | 재검증 대상 |
|---|---|---|
| WO-CONS-IR-01 · P1 | `test_observer_only_change_is_bootstrap`에서 Flutter 관찰기 파일만 변경하면 후보 결과가 신뢰 관문을 통과하던 판정을 재현했다. CI는 일반 PR에서 기준 커밋의 관찰기를 실행한다. 기준에 관찰기가 없는 최초 PR #2는 승인한 최초 이력에서만 후보 관찰기로 실행하고, 자동 신뢰와 독립 승인을 분리한다. | 워크플로 또는 관찰기 변경 시 현재 증거가 정상이어도 자동 신뢰를 보류한다. |
| WO-CONS-IR-02 · P1 | Flutter의 성공·실패 두 경로에서 이벤트와 종료값이 누락됐으며, Python의 JUnit 판정을 바꿔도 원격·로컬 증거 비교가 같았다. Flutter 기준·후보 각각의 실행 ID, 커밋, 판정용 이벤트와 종료값을 남긴다. Python은 개별 JUnit 식별자와 판정을 보존하고 독립 실행과 대조한다. | 원격 Flutter ZIP의 출처·해시와 내부 핀을 대조하고 두 이벤트열에서 완료 목록을 다시 산출한다. 정상과 잘린 이벤트, 잘못된 요약·attempt·관찰기 SHA·중복 실행 ID를 검증한다. |

최초 실패 테스트 커밋은 `8053f81c6caa1a2a17eb9df21a79eb8e44b48df4`다. 원격 판독 회귀는 `b80557eb4124e8adb73b9173c71e3878f0a33e3a`에 추가했다. 실행별 증거와 최종 재리뷰 요청은 [PR #2](https://github.com/hos0ek71/hos0ek71-workout-mobile/pull/2)에 기록한다.
