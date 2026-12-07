# Workout 모바일

Workout의 iOS·Android용 Flutter 앱이다. 루틴을 선택하고 기구별로 세트를 입력한 뒤 미리보기에서 운동 기록을 확정한다. 개발 서버는 매번 합성 운동 이력으로 시작한다. 앱과 Python 도메인 코드, 테스트가 이 저장소 안에 있다.

| 화면 | 사용할 수 있는 기능 |
|---|---|
| 기록 | 마지막 운동 날짜, 이전 기록과 오늘 목표, 세트·기구 입력, 초안 저장·복원, 미리보기와 최종 저장 |
| 진행 | 기구별 과부하 판정, 중량·반복수·운동량 추이, 최근 세션 |
| 루틴 | 루틴 조회·편집, 변경 제안과 승인, 버전 이력과 이전 구성 복원 |
| 점검 | 목표·우선 부위·주간 계획에 대한 Python의 여섯 축 분석, 변경 후보 선택·승인·취소 |
| AI 채팅 | 합성 예문에 대한 고정 호출 계획과 Python 도구 실행 결과 |

## 설치

아래 명령은 저장소 루트에서 실행한다. Flutter stable **3.50.2**와 SDK에 포함된 Dart **3.14.2**, Python **3.12**, PostgreSQL 서버 도구(`pg_config`, `initdb`, `pg_ctl`)가 필요하다. Android 디버그 빌드에서는 JDK 21, Android SDK 36, Build Tools 36.0.0, NDK 28.2.13676358을 사용한다. iPhone 시뮬레이터에는 macOS와 Xcode가 필요하다.

준비된 Codex 클라우드에서는 `. /workspace/.toolchains/workout-mobile-env.sh`로 Flutter와 Android 도구 경로를 설정한다. Python 가상환경은 `. /workspace/.venvs/workout-mobile/bin/activate`로 연다. 새 머신에서 고정 버전을 설치할 때는 다음 명령을 사용한다.

```sh
git clone --depth 1 --branch 3.50.2 https://github.com/flutter/flutter.git "$HOME/flutter-3.50.2"
test "$(git -C "$HOME/flutter-3.50.2" rev-parse HEAD)" = 7ba05ddf9b7af365a5d690bd7c42718d74a17a75
export PATH="$HOME/flutter-3.50.2/bin:$PATH"
flutter --version
flutter doctor -v
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes -r workout-mcp/requirements.txt -r workout-mcp/requirements-test.txt
flutter pub get --enforce-lockfile
```

Mac에서 iPhone 시뮬레이터 테스트를 실행하기 전에 이 프로젝트용 SDK에 아래 명령을 한 번 실행한다. 기기 CI도 같은 명령을 사용한다. 다음 Flutter 실행에서 테스트 도구가 다시 빌드되며, 앱을 열기 전에 디버그 연결 주소를 읽을 준비를 마친다. [Flutter 공식 수정 #193142](https://github.com/flutter/flutter/pull/193142)

```sh
bash scripts/prepare-ios-simulator-sdk.sh "$HOME/flutter-3.50.2"
```

## 실행

1. 첫 번째 터미널에서 Python 가상환경을 활성화하고 다음을 실행한다.

   ```sh
   python -m dev.server --review --chat
   ```

   어댑터는 `127.0.0.1:8765`에만 바인딩한다. 일반 사용자 권한으로 전용 Unix 소켓에 임시 PostgreSQL을 띄우고 정상 종료 시 삭제한다. 앱을 다시 열면 실행 중인 서버에서 초안을 복원할 수 있다. `--review`는 루틴 점검, `--chat`은 합성 채팅을 활성화한다.

2. 두 번째 터미널에서 어댑터 상태를 확인하고 기기를 선택한다.

   ```sh
   curl -fsS http://127.0.0.1:8765/dev/status
   flutter pub get --enforce-lockfile
   flutter devices
   flutter run --debug -d <device-id>
   ```

   상태 응답에서 `synthetic`이 `true`인지 확인한다. 앱은 Android 에뮬레이터에서 `http://10.0.2.2:8765`, iPhone 시뮬레이터에서 `http://127.0.0.1:8765`를 사용한다. 서버 포트를 바꾸면 `--port`와 앱의 `--dart-define=WORKOUT_DEV_URL=...`에 같은 포트를 지정한다. 합성 연결은 디버그 모드에서만 활성화된다.

3. ‘가슴 · PUSH A’에서 첫 종목의 세트를 입력하고 완료를 선택한다. ‘저장 검증 및 미리보기’에서 기록을 확인하고 ‘확인 · 운동 기록 저장’을 누른다. ‘진행’에서 저장한 기록을 볼 수 있다.

### 운동과학 기반 루틴 점검을 합성 기록으로 확인하기

설치 단계의 Python 가상환경에서 `python -m dev.server --review-ai04`를 실행하고 브라우저에서 `http://127.0.0.1:8765/app`을 연다. **PUSH B → 이 루틴 점검하기 → 분석하기**를 선택한다. Flutter에서는 같은 개발 서버에 연결한 후 점검 화면을 연다. 기본 사례의 ‘Gemma 모의 추천’에는 벤치프레스 계획 휴식과 종목 순서 두 가지가 표시된다. 휴식만 선택해 미리보기에서 150초 → 180초를 확인하고 승인하면 순서는 유지된다. 이는 사용 흐름을 재현하는 모의 응답이다.

기본 실험 설정은 Python 추천 off, Gemma 추천 on이다. 환경변수 `WORKOUT_REVIEW_PYTHON_RECOMMENDATIONS`와 `WORKOUT_REVIEW_GEMMA_RECOMMENDATIONS`를 `on/off` 또는 `off/off`로 지정하면 각각 기존 Python 추천이나 분석만 확인할 수 있다. `--review-ai04 unknown`은 기록 부족 사례를 연다. 확정 기록이나 루틴을 편집한 뒤에는 서버를 다시 시작해 원래 합성 사례로 돌아간다. 개인 인증·운영 DB·외부 추론은 이 데모에 연결되지 않는다. [기능 명세](docs/tasks/workout-routine-ai-04.md) · [연구 출처 및 평가 기준](docs/tasks/evidence/wo-routine-ai-04/ACCEPTANCE.md)

## 검증

```sh
flutter analyze --no-pub
flutter test --no-pub --reporter expanded
python -m dev.test_suite
flutter build apk --debug --no-pub
```

Python 테스트 명령은 독립된 임시 DB를 만들어 도메인 회귀 테스트와 HTTP 어댑터 테스트를 실행한다. Dart 단위·위젯 테스트는 화면 상태와 네트워크 실패·재시도를 검사한다. 기기에서 실제 서비스를 검증할 때는 매번 새 합성 어댑터를 실행하고 다음 명령을 사용한다.

```sh
flutter test --no-pub -d <device-id> integration_test/workout_flow_test.dart
# macOS의 iPhone 시뮬레이터용 앱 빌드
flutter build ios --simulator --debug --no-codesign --no-pub
```

기기 검증용 GitHub Actions는 수동 실행 방식이다. 플랫폼별 검증 결과, 기존 서비스와의 대응 관계, 합성 채팅의 범위는 아래 문서에 있다.

- [기능 대응표와 테스트 계약](docs/PORTING.md)
- [검증 결과와 남은 항목](docs/PROGRESS.md)

### 브라우저에서 화면 확인

합성 어댑터를 실행한 상태에서 저장소 루트의 앱과 잠금 파일을 임시 Web 프로젝트에 복사한다. Flutter 앱을 디버그 모드로 실행하며 새 Web 프로젝트는 임시 디렉터리에만 둔다.

```sh
app_root="$PWD"
preview_dir=$(mktemp -d)
flutter create --platforms=web --project-name workout_mobile --no-pub "$preview_dir"
cp -R "$app_root/lib/." "$preview_dir/lib/"
cp "$app_root/pubspec.yaml" "$app_root/pubspec.lock" "$preview_dir/"
cd "$preview_dir"
flutter pub get --enforce-lockfile
flutter run --debug -d chrome --dart-define=WORKOUT_DEV_URL=http://127.0.0.1:8765
```

## 공통 백엔드와 검증

웹과 MCP의 운영 조립은 [workout-mcp](workout-mcp/README.md)에 있다. Flutter 개발 어댑터가 같은 Python 서비스를 전용 임시 DB로 실행한다. [개발 지침](AGENTS.md) · [통합 명세](docs/tasks/workout-consolidation.md) · [후속 기능](BACKLOG.md)

## AI 공통 개발 컨텍스트

새 ChatGPT/Codex 세션은 [AGENTS.md](AGENTS.md)에서 시작한다. [개발 워크플로우](docs/DEVELOPMENT_WORKFLOW.md)는 기능·테스트 논의부터 한 번의 구현 승인과 최종 독립 리뷰까지의 절차다. [역할과 책임](docs/AGENT_ROLES.md) · [작업 명세 양식](docs/tasks/TEMPLATE.md) · [Codex 프롬프트 양식](docs/CODEX_PROMPT_TEMPLATE.md) · [테스트 정책](docs/TEST_POLICY.md) · [리뷰 정책](docs/REVIEW_POLICY.md) · [Development Harness 실행](dev-harness/README.md).

자동 검증기는 Git 이력에서 최초 명세와 테스트를 찾고 실행 결과를 검사한다. 최종 독립 리뷰에서 합의한 기능과 테스트 본문을 대조한다. 문서만 읽거나 테스트가 녹색인 것만으로 사용자의 병합 권한 또는 독립 리뷰가 생기지는 않는다.
