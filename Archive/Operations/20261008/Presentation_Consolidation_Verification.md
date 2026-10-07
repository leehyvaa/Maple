# 전투·공통 연출 통합 검증 (2026-09-20)

## 변경 범위

- `UIPresentationMotionLogic`은 `UIMotionLogic` 호환 호출부로 통합했다. 프리셋·원래 자세·타이머의 기준은 `UIMotionPresetCatalogLogic`과 `UIMotionRunnerSupportLogic`이다.
- 일반 전환은 현재 동시 cross-fade와 명시적 즉시 전환만 유지했다. 페이지·커튼 실행부, `TransitionGroup`, 미사용 프리셋·시간 규칙은 제거했다. 색 데이터셋은 비활성 호환 행만 유지한다.
- 구형 수평 전투의 actor·UI·dispatcher·타이머를 제거했다. 현재 배치 전투, 메이플 데미지 스킨, 재사용하는 몬스터 음향은 유지했다.
- 종료 연출 시작 뒤 늦은 cue는 무시한다. 전투 종료 후 전환 타이머 생성 실패는 같은 전환 함수를 즉시 실행한다.
- 화면 숨김·삭제·세대 교체·Reduced Motion 변경 때 모션을 정리한다. 전투 분석·도감·대화창의 배경 닫기 입력은 dim 연출 후에도 유지한다.

## 호스트 검증

다음은 실제 mLua 실행부를 Lua 하네스에서 검사한 결과이며 네이티브 렌더나 물리 입력 테스트를 뜻하지 않는다.

| 실행 | 결과 |
|---|---|
| `python -m unittest discover -s tools/msw/tests/exploration -p "combat_*presentation_regression.py"` | 26개 통과 |
| `python -m unittest discover -s tools/msw/tests/ui -p "*presentation_regression.py"` | 27개 통과 |
| `node tools/msw/audit_ui_motion_input.cjs` | UI 42개 파일 통과; 비상호작용 배너·스킬 카드 안내 2개 |
| `git diff --check` | 오류 없음; 기존 파일의 줄바꿈 안내 있음 |

UI 검사는 보상 즉시 정착·중복 수령 방지, 성장·시설 흐름, 모션 교체·타이머 실패·대상 삭제, 중복 전환·본부 복귀·데이터 준비와 Reduced Motion을 포함한다. 전투 검사는 충돌 대기열·사망·종료·부상·분실 표시 등의 기존 회귀와 종료 이후 cue 차단을 포함한다.

전체 테스트 실행기 목록 검사는 병행 작업의 미등록 `economy/market_pricing_regression.py` 때문에 중단되었다. 위 기능별 직접 실행 결과와 구분한다.

## Maker 검증

Maker MCP `refresh` 후 build 로그: 오류 0개, 경고 18개. 수정 후 새 Play에서 `PROJECT_READY`와 `STARTUP_CONTENT_OK`를 확인했다. 시작 시 발견한 프리셋 최소 행 수 불일치는 manifest를 현재 행 수에 맞춰 수정한 뒤 재검증했다.

화면은 모두 `Navigate`를 사용했다. 관리 화면 진입·본부 복귀, 도감 진입·복귀에서 `TRANSITION_DONE`과 `OWNER_INVARIANT_OK`를 확인했다. 도감 전환 완료 뒤 별도 스크립트 로그로 dim의 `visible=true`, `interactable=true`, `blocks=true`, `button=true`를 확인했다. 물리 클릭을 수행했다고 주장하지 않는다.

`START_MANUAL_REPLAY`에 표시 전용 합성 cue를 전달했다. `MISS`, 완전 흡수 `BLOCK`, 일반 피해, 치명타가 각각 `HIT_PRESENTED played=true`로 기록되었다. 회복 cue도 전달했으나 녹색 숫자의 실제 시각 품질은 이 검사로 판정하지 않는다. 몬스터의 `DE-DEATH BEGIN` → `FINISH` → `DE-OUTRO BEGIN` → `COMPLETE` → `COMBAT_STAGE_RELEASED` 순서와 수동 탐험 화면 복귀를 확인했다. 실제 보상 지급이나 전투 재계산은 실행하지 않았다.

새 Play의 해당 검사와 종료에서 normal 오류가 없었다. `Stop` 뒤 `COMBAT_STAGE_RELEASED reason=END_PLAY`를 확인했다. 스크린샷 판독, 소리 청취, 모바일 손가락 드래그, 동시 연출의 체감 강도는 확인하지 않았다.
