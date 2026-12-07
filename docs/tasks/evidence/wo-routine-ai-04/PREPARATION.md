# AI-04 · 구현 전 실행 기록

2026-12-07 KST · 제품 구현 승인 대기. [기능 명세](../../workout-routine-ai-04.md), [시나리오별 입력·기대값](../../workout-routine-ai-04.tests.json), [함수와 assertion](../../workout-routine-ai-04.bindings.json), [추가 검증](ACCEPTANCE.md).

| Git 대상 | SHA |
|---|---|
| main · PR #9 병합 포함 | `3fbcb2215ca2c72ab1c8c0f2bd5f92846650331e` |
| 최초 명세 | `4caf6c3f19cbc04871d2bff016cb556c646dc8f7` |
| 최초 Python·Chromium 테스트 | `fdd773d23e52f269fe138e2bf30ff897c065c9f1` |
| Flutter 테스트를 포함한 검증 대상 | `84c44a1e4123cf78ff41cc25bc567639d566bc3c` |

## 실행 결과

새로 초기화한 loopback PostgreSQL, Python 3.12 가상환경, Chromium, 기준 CI의 Flutter 3.50.2 SDK를 사용했다. 외부 모델 호출 0회. `dev-harness/cli.py validate-spec`은 PASS, `verify-red`는 RED다. 49개 pytest 노드를 수집해 31개가 지정한 assertion에서 실패했고 18개가 현재 동작을 확인했다. 예상하지 않은 실패, 수집 오류, 스킵은 0개다. RED는 향후 구현이 바꿔야 할 결과다. 기존 세션 6개의 최근 3개 총반복이 36에서 27로 줄어드는 별도 합성 예에서 기존 분석기의 down·계획 휴식 150→165초도 확인했다.

| TC | 관측된 pytest 수 | 실제 결과 | 실패 식별자 |
|---|---:|---|---|
| TC-01 | 2 | BASELINE_PASS | — |
| TC-02 | 1 | RED | AI04_GOAL |
| TC-03 | 1 | RED | AI04_NOVEL |
| TC-04 | 1 | RED | AI04_REST |
| TC-05 | 1 | RED | AI04_SCIENCE |
| TC-06 | 4 | RED | AI04_FACT |
| TC-07 | 1 | RED | AI04_INSUFFICIENT |
| TC-08 | 1 | BASELINE_PASS | — |
| TC-09 | 2 | BASELINE_PASS | — |
| TC-10 | 10 | RED | AI04_INVALID |
| TC-11 | 1 | RED | AI04_NO_PYTHON |
| TC-12 | 1 | RED | AI04_PYTHON_ONLY |
| TC-13 | 1 | RED | AI04_ANALYSIS_ONLY |
| TC-14 | 1 | RED | AI04_CONFLICT |
| TC-15 | 1 | RED | AI04_NO_CHANGE |
| TC-16 | 6 | RED | AI04_FAILURE |
| TC-17 | 1 | BASELINE_PASS | — |
| TC-18 | 2 | BASELINE_PASS | — |
| TC-19 | 3 | BASELINE_PASS | — |
| TC-20 | 4 | BASELINE_PASS | — |
| TC-21 | 1 | RED | AI04_SOURCE |
| TC-22 | 3 | BASELINE_PASS | — |

- 웹의 모의 및 실제 출처 표시를 테스트한 별도 Chromium 2건 모두 요구 라벨 assertion에서 실패했다. 현재 화면은 모델 출처를 하나의 ‘모델 종합’으로 표시한다.
- `flutter test --no-pub --machine`에서는 기존 24건 통과, 신규 2건은 해당 출처 라벨을 찾지 못해 실패했다. `flutter analyze --no-pub` 통과. 두 UI 테스트의 ‘실제’는 서버 DTO의 출처 표시를 재현한 합성 응답이다.
- 보안 unittest 6건 통과. 기본 PATH로 처음 실행한 보안 스크립트는 Python/스캐너를 찾지 못했다. Workout 가상환경과 스캐너를 PATH에 포함한 뒤 기본 모드의 필수 검사를 모두 통과했다. 전체 Git 이력, 확장 Semgrep 및 Cisco/TruffleHog 스냅샷은 기본 모드 제외다.
- 이 단계의 실행 대상은 계약 기준과 화면 출처다. 전체 Python 제품 회귀의 최종 GREEN, 모델이 생성한 변경의 실제 DB 적용, 격리 Android/iOS 통합과 실제 추천 품질은 후속 검증이다. 운영 계정 자료나 개인정보는 사용하지 않았다.

## 재현

`WORKOUT_TEST_POSTGRES_DSN`은 새로 초기화한 일회용 PostgreSQL에만 지정한다. 단계별 Git 대상은 위 표를 사용한다. 저장소 루트에서 다음 명령을 실행할 수 있다.

```sh
python dev-harness/cli.py validate-spec --repo . --task workout-routine-ai-04 --base 3fbcb2215ca2c72ab1c8c0f2bd5f92846650331e --spec 4caf6c3f19cbc04871d2bff016cb556c646dc8f7 --head 84c44a1e4123cf78ff41cc25bc567639d566bc3c
python dev-harness/cli.py verify-red --repo . --task workout-routine-ai-04 --base 3fbcb2215ca2c72ab1c8c0f2bd5f92846650331e --spec 4caf6c3f19cbc04871d2bff016cb556c646dc8f7 --tests fdd773d23e52f269fe138e2bf30ff897c065c9f1 --head 84c44a1e4123cf78ff41cc25bc567639d566bc3c
(cd workout-mcp && python -m pytest -q tests/test_routine_ai04_web.py)
flutter pub get --offline
flutter test --no-pub --machine
flutter analyze --no-pub
python -m unittest discover -s security
./scripts/security-check.sh
```

다음 단계는 사용자의 구현 요청이다. 현재 main 정책에 따라 PR 댓글의 승인 SHA는 필요하지 않다. 이후 실측을 진행하려면 별도로 합성 평가 예산과 중단 조건을 확정한다.
