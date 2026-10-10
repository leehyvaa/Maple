# 탐험 미니게임 코드리뷰 및 Maker 검증 — 2026-09-12

이번 세션의 네 미니게임 개편 코드, 전용 UI builder, 문구·규칙 데이터와 호출부를 검토했다. 수정이 필요한 문제 2건을 고쳤으며, 아래 범위의 재검증에서 미해결 오류는 발견하지 못했다. 다른 세션의 전투·차원 침략·상점 변경은 이 리뷰의 대상이 아니다.

## 발견 및 수정

| 우선순위 | 문제와 영향 | 수정 |
|---|---|---|
| P1 | 버튼 `KeyCode=Space` 설정만 있고 실제 키 입력 구독이 없어, 안내된 SPACE로 채광·자물쇠를 조작할 수 없었다. 네이티브 `ButtonComponent.KeyCode`는 버튼을 눌렀을 때 키 입력을 발생시키는 설정이다. | `ManualExplorationMiniGameTimingLogic.OnTimingKeyDown`이 `InputService.KeyDownEvent`를 받아 `Press()`로 전달한다. 버튼은 `KeyCode=None`, 판정 연결과 해제는 모두 `ButtonPressedEvent`로 통일했다. 활성 팝업·현재 활동·ACTIVE 단계에서만 받는다. |
| P2 | `LocaleAdventureData.csv`의 신규 정적 문구 10개가 실제 `?` 문자로 저장되어, UI에서 제목·잠금 핀·광맥·타격 설명 등이 깨졌다. Maker 텍스트에서도 `Eyebrow=?? ??`를 확인했다. | 해당 ko 값을 UTF-8 한국어로 복구했다. 채광 fallback 안내도 실제 효과인 채광 점수 설명으로 맞췄다. 재시작 뒤 10개 카탈로그 값과 실제 UI 텍스트를 확인했다. |

주요 수정 위치:

- `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMiniGameTimingLogic.mlua`: 팝업 활성 계층 검사와 SPACE key-down 구독.
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua`: 미니게임 버튼의 press 구독·해제.
- `tools/msw/builders/patch_exploration_minigames_ui.cjs`, `ui/ManualExplorationUI.ui`: 버튼 키 설정과 채광 안내.
- `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`: 손상된 ko 값 10개 복구.

## 확인한 동작

| 검사 | 결과 |
|---|---|
| Maker 빌드 | 수정 전·후 모두 Error 0, Warning 15, Info 696. Warning의 내용·위치 변화 없음. |
| 화면 진입 | `Navigate("OPEN_MANUAL")`, 활동 재진입은 `Navigate("RESUME_MANUAL")`. `TRANSITION_DONE` 및 최종 `MANUAL_DUNGEON / modalCount=1` 확인. |
| 실제 SPACE | `maker_keyboard_input` 후 `KEY_HELD phase=FEEDBACK completed=1`, `CHECK kind=MINING timeout=false`. 물리 키 경로가 판정에 연결됨. |
| 자물쇠 | 5회 처리와 마지막 평균 1건 확인. 무입력 5회는 0점. 시간 초과 1회+정밀 성공 4회는 80점. 같은 회차에 press 2회와 click을 보내도 판정은 1회만 증가. |
| 채광 | 4회 점수 59·99·99·98의 평균 내림 88점. 중복 press 무시. 별도 무입력 시 네 회차 모두 시간 초과로 종료. |
| 쇠창살 | 실제 연결된 UI 엔티티에 네이티브 touch 이벤트 전달. 암기 중 입력·잘못된 출발·다른 포인터 차단, 대각선 경로 이탈과 원위치 복구, 1→2→6→7→11→12 완료 후 100점 확인. |
| 화살 | 초기 예고 동안 피격 없음, 포인터 소유권·해제 확인. 통제된 화살 배치에서 빠른 드래그의 충돌 감지, 보호 중 재피격 차단, 보호 종료 후 재피격 확인. 6초 종료 시 2회 피격=60점. |
| 화면 이탈 | ACTIVE 도중 `Navigate("OPEN_PRODUCT_HOME")`. 완료 뒤 session=false, miniTimer=0, activityTimer=0, kind 빈 값, timingState=false. |
| UI 구조·도형 | 기존 엔티티 UUID 488개 유지. 미니게임 하위 347개 엔티티, Polygon 61개 모두 Maker `IsDrawable()=true`. 도형 유효성 검사이며 시각적 배치 품질 전체를 증명하지는 않는다. |
| 문구 | 복구한 10개 카탈로그 값의 `?` 부재와 UI의 `Eyebrow=탐험 기술` 확인. |
| 로컬 회귀 | timing 테스트 10개 통과(숨겨진 팝업 입력 거부 포함), hazard 테스트의 28개 검증 통과. 결과 1회 전송·활동 교체·오래된 결과 콜백의 새 타이머 보존도 검사. |
| 파일 검사 | `git diff --check` 통과. |

Maker 동작 시험은 열린 수동 탐험 화면에 **클라이언트 임시 활동 데이터**를 넣고 실제 활동 재진입 경로로 실행했다. 점수 결과는 서버 전송 직전에 테스트 감시 타이머가 차단했다. 따라서 실제 계정의 보상 지급·저장까지 이어지는 종단 시험은 수행하지 않았다. 드래그는 네이티브 UI 이벤트를 기존 연결 엔티티로 전달했으며, MCP 좌표 클릭이나 사람의 마우스 조작으로 검증했다고 주장하지 않는다. 시간·충돌 경계 일부는 테스트용 시계/화살 배치로 통제했다.

스크린샷의 작은 텍스트를 판독하지 않았고, 모든 execute_script 뒤 normal 로그에서 오류와 관찰값을 확인했다.

검증 로그: [exploration_minigame_maker_review_20260912.json](../../../../../Docs/Operations/ReviewEvidence/2026-09-12/exploration_minigame_maker_review_20260912.json)

## 문서 반영

- `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`: 실제 key-down / button-pressed 입력 계약 및 활성 팝업 조건.
- `Docs/StateMachine_Matrix.md`: 입력 이벤트와 팝업 가드, 화살의 1/60초 갱신 주기와 6초 라운드 구분.
- `Docs/Architecture_Guide.md`: 타이밍 게임의 팝업 활성 계층 검증.

기본 기획·반복 횟수·점수 및 보상 규칙은 유지했다. Archive와 .ai-bridge는 수정하지 않았다.
