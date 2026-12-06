# Workout 모바일 이관 범위와 검증 계약

사용자가 요청한 이관 범위는 iOS·Android용 Flutter 운동 기록 앱과 로컬 합성 개발 환경이다. 기기에서는 Flutter 위젯이 입력·탐색·표시를 맡고, 로컬 Python 서비스가 목표 계산, 점진적 과부하, 기록·루틴 검증 및 승인을 처리한다. 개발 서버의 수명 동안만 일회용 운동 기록을 보관한다. 계정·운영 저장소·배포 결정은 후속 작업이다.

## 기능 대응표

| 기존 앱의 기능 | 독립 저장소 구현 | 확인할 동작 |
|---|---|---|
| 웹·MCP에서 루틴 선택과 이력 조회 | `lib/features/workout/`과 `dev/server.py` | 기본 루틴, 휴식, 마지막 운동 날짜와 이력 없는 상태를 구분한다. 날짜별 운동 종목·목표·이전 수행값은 Python 결과를 사용한다. |
| 종목과 기구별 세트 입력 | `workout_screen.dart`, `workout_draft.dart` | 1~5세트, 중량·반복수·단위, 브랜드 옵션, 완료 체크·진행률·메모가 유지된다. 기구를 바꿨다가 돌아와도 각 옵션의 입력과 과거 수행값을 되찾을 수 있다. |
| 임시 저장·복원과 최종 저장 | `lib/features/workout/`, `python/workout/backend/` | 루틴·날짜별 초안의 revision을 전달한다. 검증 결과 미리보기 후 사용자가 승인할 때 확정하고, 응답 유실 시 같은 요청을 재시도한다. 다른 편집의 초안과 미리보기를 덮어쓰지 않는다. |
| MCP의 전체 루틴 변경·이전 버전 복원 | `lib/features/routines/` | 기존 웹에 없던 모바일 편집 화면은 기존 MCP 서비스의 전체 루틴 제안·경고·승인 계약을 사용한다. 복원 시 과거 구성을 새 버전으로 추가하며 기존 운동 기록을 유지한다. |
| 웹·MCP의 진행 상황 | `lib/features/progress/`, `python/workout/backend/progress.py` | Python 과부하 상태, 종목·기구별 날짜와 중량·반복수·운동량을 표시한다. 미기록·불완전한 값과 구간 경계를 보존한다. |
| PR #22의 루틴 종합 점검 | `lib/features/review/`, `python/workout/backend/routine_review_service.py` | 목표·우선 부위·주간 배치로 6축을 분석한다. 유지·개선·판단 보류의 근거를 읽고 후보를 고른 뒤 최종 미리보기에서 승인 또는 취소한다. |
| 선택형 채팅 패널 | `review_chat.dart`, `dev/fixtures.py` | 합성 예문의 도구 호출 계획은 고정되어 있다. 조회와 승인 처리는 Python 서비스에서 실행한다. 실제 모델 연결과 임의 자유 대화는 제공 범위 밖이다. |

원래의 웹 인증, MCP OAuth, 운영 DB, 실제 사용자 데이터, 외부 모델·배포·앱 서명은 이전 대상에서 제외한다. 합성 개발용 접근은 로컬 디버그 환경에 제한한다. [실행 및 기능별 검증 방법](../README.md)

## 필수 테스트 계약

Dart 단위·위젯 테스트는 `test/`, 실제 Python 서비스·임시 DB 통합 테스트는 `dev/tests/`, 기기에서 Flutter와 Python을 함께 구동하는 테스트는 `integration_test/workout_flow_test.dart`에 둔다. 12개 범주는 모두 적용된다.

| 범주 | 입력과 동작 → 관찰할 결과 | 검증 위치 |
|---|---|---|
| 정상 | 합성 환경을 확인한 뒤 루틴을 골라 저장하고 오늘 이력을 다시 조회 → 동일 날짜·종목·세트가 표시된다. | `test/app_test.dart`, `integration_test/` |
| 경계 | 작은 화면에서 키보드를 열고 긴 목록·1~5세트를 편집하거나 REST를 선택 → 마지막 입력·승인 버튼에 닿고 빈 루틴을 처리한다. | `test/workout_screen_test.dart`, iPhone·Android 기기 |
| 데이터 품질 | 미지정 중량·브랜드와 두 기구의 다른 이력 → 미측정 값을 0으로 그리지 않고 각 이력을 분리한다. | `test/progress_routines_test.dart`, `dev/tests/` |
| 잘못된 입력 | 잘못된 세트값이나 날짜·루틴이 다른 초안 → 확정이 진행되지 않고 오류를 표시한다. | `test/workout_draft_test.dart`, `dev/tests/` |
| 권한 | 임의 외부 주소·Origin으로 접근하거나 비활성 기능 요청 → 개발 통신 범위 밖의 요청을 거부한다. | `test/workout_repository_test.dart`, `dev/tests/` |
| 상태 전이 | 루틴 변경 또는 점검 후보를 미리보고 취소·승인 → 승인한 후보만 한 번 적용되고 기존 버전을 복원할 수 있다. | `test/review_test.dart`, `test/progress_routines_test.dart`, `dev/tests/` |
| 멱등성 | 동일 확인 토큰 재전송, 중복 저장 요청 → 이미 반영된 결과를 돌려주고 새 기록은 추가하지 않는다. | `test/workout_screen_test.dart`, `dev/tests/` |
| 동시성 | 빠른 입력, 이전 revision, 화면 이동 중 늦은 응답 → 현재 입력과 타 화면의 초안이 보존된다. | `test/workout_draft_test.dart`, `test/review_test.dart`, `dev/tests/` |
| 실패 복구 | 응답 유실·저장소 오류 후 재시도 → 오류가 표시되고 마지막 미전송 입력을 다시 저장할 수 있다. | `test/workout_repository_test.dart`, `test/workout_draft_test.dart`, `dev/tests/` |
| 기능 격리 | 점검·채팅 비활성화 또는 앱 일반 실행 → 선택 기능과 개발 전용 쓰기가 가려지고 승인 절차가 유지된다. | `test/review_test.dart`, `dev/tests/`, 릴리스 설정 검토 |
| 회귀 | Python 분석과 Flutter 표시를 비교하고 Android·iOS에서 빌드 → 기존 목표·기구 구분·기록 형식을 보존한다. | `python/workout/`, `test/`, `integration_test/` |
| 외부 서비스 | 합성 질문으로 조회·제안 실행 → 실제 모델·운영 DB 호출 없이 출처와 사용자 승인 단계를 확인한다. | `test/review_test.dart`, `dev/tests/` |

증거에는 테스트 실행 경로, 커밋, 기기, 통과·실패·스킵·미실행을 구분한다. 원본 프로젝트의 하네스는 Python 회귀 계약을 다룬다. 이 저장소의 Flutter·기기 검증은 Flutter 도구로 실행한다. [진행 기록](PROGRESS.md)
