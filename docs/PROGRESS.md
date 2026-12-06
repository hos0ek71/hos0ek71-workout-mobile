# Workout 모바일 이관 진행 기록

## 이전 출처

기존 앱을 조사한 기준은 `hos0ek71/my_skills`의 `e234ddcead98c3fa4c068074f992e6ccf3b6d2e9`다. 그 저장소에서 개발한 Flutter 후보 `d342b9fa3e6da93c9479e4beeb351446d6386874`를 독립 저장소로 옮겼다. 사용자가 승인한 대상은 새 비공개 Workout 저장소다. 첫 로컬 커밋은 `ae8755862bc8a4b2eed570c3ed07c5eb3edbbb7e`다. 이전 저장소의 Git 이력과 무관한 프로젝트는 옮기지 않는다.

원본 후보에서 Flutter 정적 분석과 단위·위젯 테스트 24개, 어댑터 pytest 10개, 기존 Workout pytest 314개와 하위 테스트 135개가 통과했다. 원본 저장소 기본 보안 검사도 종료 0을 확인했다. 이 결과의 경로와 커밋은 독립 저장소의 결과와 구분한다. [원본 Draft PR #25](https://github.com/hos0ek71/my_skills/pull/25)

## 독립 저장소의 검증

저장소 루트의 `lib/`, `android/`, `ios/`와 `pubspec.lock`이 앱 대상이다. `dev/`는 로컬 합성 어댑터, `python/workout/`은 그 어댑터가 재사용하는 기존 Python 기능과 회귀 검증에 사용한다. 원본 저장소가 없는 머신에서 이 경로들만으로 설치·실행·검증하는 것이 완료 기준이다. [기능 대응표와 테스트 계약](PORTING.md)

| 단계 | 검증 내용 |
|---|---|
| 프로젝트와 입력 화면 | `flutter pub get --enforce-lockfile`, `flutter analyze`, `flutter test --reporter expanded` |
| 운동 기록·루틴·점검 | `python -m dev.test_suite`로 격리 DB를 사용한 Python 회귀와 어댑터 검사를 실행한다. |
| 플랫폼별 빌드 | Android는 `flutter build apk --debug`, iOS는 macOS/Xcode에서 `flutter build ios --simulator --debug --no-codesign` |
| 기기 통합 | 새 합성 서버에 대해 `flutter test integration_test/workout_flow_test.dart -d <device-id>`로 저장·재조회를 확인한다. |
| 제출 | 독립 저장소의 Draft PR·검증 결과를 확인한 뒤 기존 PR #25를 병합 없이 닫는다. |

플랫폼별 실행 여부와 결과는 실제 검증 커밋 또는 CI 실행을 기준으로 판정한다. 독립 리뷰·사용자 SHA 승인·main 병합·배포는 별도 상태다.

### 독립 체크아웃의 첫 로컬 실행

2026-12-06에 새 저장소 루트에서 `flutter pub get --enforce-lockfile`가 완료됐다. 같은 루트에서 `flutter build apk --debug --no-pub`가 디버그 APK를 생성했고 `unzip -tqq build/app/outputs/flutter-apk/app-debug.apk`가 종료 0이었다. 이는 후보 파일을 옮긴 로컬 작업 트리에서 얻은 결과다. 이 시점에는 아직 해당 파일을 포함한 독립 저장소의 기능 커밋이 없었다.

같은 독립 체크아웃에서 `flutter analyze --no-pub`는 문제 0건, `flutter test --no-pub --reporter expanded`는 24개 통과였다. 해시 고정 의존성을 새 Python 3.12 가상환경에 설치하고 `python -m dev.test_suite`로 해당 앱이 사용하는 Python 도메인 회귀 및 어댑터를 실행했다. 98개와 하위 테스트 8개가 통과했고 실패·스킵은 없었다. 별도로 실행한 합성 서버에서는 6개 루틴 조회, 6축 점검과 후보 생성, 합성 채팅 응답을 확인했다.

브라우저 실행은 동일한 `lib/`와 `integration_test/`를 임시 Web 호스트에서 빌드하여 검증했다. Chromium·ChromeDriver 156.0.8078.79에서 실제 합성 서버에 기록 1건을 확정하는 통합 테스트 1개가 통과했고, Python 응답에서 반복수 `[13, 12, 11]`을 다시 읽었다. 320×568과 375×812 두 화면에서 실행 오류와 레이아웃 오류는 0건이었다. 브라우저 테스트가 사용한 것은 Chromium이며 iOS 시뮬레이터 및 Android 에뮬레이터의 기기 실행 결과는 별도 검증 대상이다.

독립 후보의 파일 129개에 대한 Gitleaks 디렉터리 검사에서 탐지 건수는 0이었다. 비교에 사용한 예전 PR의 iOS CI에서는 `d342b9f`에서 시뮬레이터용 앱 빌드 단계가 성공했다. 이 빌드는 원본 저장소에서 실행됐다. [원본 CI 실행](https://github.com/hos0ek71/my_skills/actions/runs/47622825187/job/145997520318)
