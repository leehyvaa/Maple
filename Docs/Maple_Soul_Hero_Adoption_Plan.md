# Maple Soul Hero 도입 계획서

- 작성일: 2026-08-24 / 최근 개정일: 2026-08-26
- 대상 레퍼런스: `C:\레퍼런스자료\추가월드 레퍼런스2\[Remake] Maple Soul Hero`
- 대상 프로젝트: `C:\DungeonExplorers`
- 문서 성격: 세부 실행 계획 및 부분 구현 현황
- 현재 상태: Soul Hero 대미지 숫자, 전체 Navigate Transition, 공용 Motion의 1차 프리셋(`SCREEN_ENTER/POP_IN/PRESS`)과 런타임 감소 모션 게이트·설정 저장, Focus OWNER_DIM, 화면 흔들림, 전투력 피드백은 구현했다. 2인 대화 연출은 재사용 가능한 opt-in 모듈로 보존하되 현재 콘텐츠의 `INTRO` 연결은 꺼 두어 단일 초상화 호환 경로를 사용한다. 몬스터 시각은 61행 감사 후 추가 없음으로 완료했고, 행동 분석은 승인 전 설계 게이트만 유지한다. Maker 빌드·Play·Navigate 로그 검증은 통과했다. 사용자 체감 승인과 PC/모바일 실기 승인은 남아 있다.
- 선행 계획:
  - `Archive/ChuChu_Burger_Adoption_Plan.md` — 구현 당시 기록이며 현재 코드를 우선한다.
  - `Docs/Maple_Auto_Battler_Adoption_Plan.md`
  - `Archive/Notice_Popup_Queue_Implementation_Plan.md` — 구현 당시 기록이며 현재 코드를 우선한다.

> 이 문서는 Maple Soul Hero 검토에서 채택한 3개 항목과 플레이 중 확인한 UI 연출을 현재 프로젝트 구조에 맞게 도입하기 위한 계획서다. 기존 계획서의 공통 기반을 재사용하며, 같은 역할의 매니저·UI 그룹·데이터 권위를 중복 생성하지 않는다.

---

## 0. 결론과 도입 범위

### 0.1 최종 도입 목록

| 번호 | 항목 | 결정 | 구현 원칙 |
|---:|---|---|---|
| 1 | 몬스터·보스 애니메이션 후보 라이브러리 | 적극 도입 | 레퍼런스의 모델·AI·수치를 복사하지 않고, 검증된 애니메이션 RUID만 현재 `MonsterVisualData` 체계에 선별 등록한다. |
| 2 | 전투력 증감 및 원인 피드백 | 도입 | 현재 서버 권위 전투력 계산 결과를 사용하고, 성공한 변경에 대해서만 비차단 토스트로 차이와 원인을 보여 준다. |
| 3 | 플레이어 행동 분석 이벤트 명세 | 조건부 도입 | 이벤트 분류·스키마는 문서로만 설계한다. 실제 분석 저장소·보존 정책이 승인되기 전에는 런타임 카탈로그·호출 포트·no-op sink도 만들지 않는다. |
| 4 | 화면 흔들림 | 도입 | 전투·대형 보상 같은 의미 있는 충격에만 제한하고 강도·중첩·쿨다운·감소 모드를 데이터로 통제한다. |
| 5 | 화면 전환 페이드 인·아웃 | 구현 완료·회귀 보호 | 같은 맵의 화면 전환은 현재 `UITransitionLogic`과 `TransitionGroup`을 유지한다. 이 계획에서는 새 전환 시스템을 만들지 않고 신규 Navigate 액션 등록·회귀 검증만 담당한다. |
| 6 | 대화 타자 출력과 화자 강조 | 적극 도입 | 현재 대화 시스템의 UTF-8 타자 출력과 즉시 완성 기능을 보존하면서 2인 초상화, 화자 전환 모션, 패널 클릭을 확장한다. |
| 7 | 버튼·팝업·소형 UI 모션 | 부분 구현·선택적 확장 | 현재 세 프리셋을 정본으로 삼고, 모든 UI에 일괄 적용하지 않는다. 위치 이동·닫기 모션은 실제 채택 화면에 필요한 것만 추가한다. |
| 8 | 전경 UI 집중과 배경 어둡게 처리 | 적극 도입 | `OpenExclusive()`의 단일 소유권을 보존한다. 1차 도입은 현재 소유 화면 내부의 Dim·관련 subtree만 제어하며, 숨겨진 이전 화면을 일반 정책으로 다시 살리지 않는다. |
| 9 | 전투 피해 숫자 스킨 | 구현 완료 | Soul Hero 기본 대미지 스킨의 일반·치명타 숫자 Sprite 20개를 Screen UI 전투 배우 위에 자릿수별로 조립하고, 좌우 분산·상승·축소·페이드한다. |

### 0.2 이번 계획에서 하지 않는 것

- Maple Soul Hero의 UI·스크립트·데이터 구조를 통째로 복사하지 않는다.
- 레퍼런스의 몬스터 능력치, AI, 스킬 수치, 모델 구성을 가져오지 않는다.
- 별도의 최상위 UI 상태 관리자, 대화 관리자, 토스트 관리자, 모달 큐를 추가하지 않는다.
- 모든 클릭에 화면 흔들림이나 과장된 스케일 모션을 적용하지 않는다.
- 분석 저장소가 정해지기 전에 플레이어별 이벤트를 영구 저장하지 않는다.
- Maple Auto Battler 계획에서 제외한 파티 상호작용 설명 UI와 오브젝트 풀을 다시 포함하지 않는다.
- Maple Duel 레퍼런스는 도입 대상에서 제외한다.
- 미참조 Wood Reference UI는 삭제하거나 새 시스템의 필수 의존성으로 만들지 않는다.

### 0.3 2026-08-26 현재 구현 정본

아래 표는 구현 전 감사 결과가 아니라 **현재 코드 정본**이다.

| 영역 | 현재 정본 | 유지 규칙 |
|---|---|---|
| 화면 전환 | `UITransitionLogic`, `UITransitionRouteData.csv`, `TransitionGroup`; 현재 등록 route 39개 | 재구현 금지. 신규 액션이 생길 때 route 행·검증만 추가한다. |
| 공용 모션 | `UIPresentationMotionLogic`의 `SCREEN_ENTER/POP_IN/PRESS`; 초상화·로컬 흔들림은 `UIPresentationWidgetMotionLogic`; `UIPresentationRuleData.csv` 29개 값 | 기존 키를 유지한다. `FADE_SLIDE`/`CLOSE_SOFT`/`EMPHASIS_POP` 무소비자 키를 추가하지 않는다. |
| 모션 취소·원복 | 대상별 generation·timer·원본 복원. 대상이 사라지면 `AbortMotionKey`가 Restore 없이 상태를 버린다 | 중복 구현하지 않는다. parent CanvasGroup alpha walk를 하지 않는다. |
| 감소 모션 | 운영실 설정 토글, `Resources.displaySettings`, `ClientDisplaySettingsPersistenceLogic`(`load-` bootstrap만), 런타임 게이트 | 새 설정 관리자를 만들지 않는다. 접근성 값을 `audioSettings`에 섞지 않는다. |
| 대화 | `DungeonDialogUILogic` UTF-8 타자, 즉시 완성, 선택형 좌·우 참여자, `DialogParticipantData`, `DialogScriptData.speakerSlot`, 패널 클릭=`Next()` | 타자 출력은 회귀 보호한다. 구 `Portrait`는 빈 슬롯의 LEFT fallback이다. 좌·우 행을 둘 다 `enabled=true`로 켤 때만 2인 모듈이 활성화된다. 현재 `INTRO` 두 행은 `false`다. `speakerSlot` 열은 기존 열 뒤에만 둔다. |
| 몬스터 표시 | `MonsterVisualData.csv` 61행, 감사 후 추가 없음. replay는 `stand/move/hit/die`만 | `attackRuid` 열을 추가하지 않는다. |
| 전투 피해 숫자 | `DamageNumberPresenterLogic`과 일반·치명타 숫자 logical key 20개 | 구현 완료 상태를 유지한다. |
| Focus | `UIScreenFocusPolicyData` EXACT 4행(`COMBAT_REPORT`/`RULE_CODEX`/`DIALOG`/`REWARD_SUMMARY`) → `OWNER_DIM`. `ApplyOwner(screen, rootPath)` | 숨긴 이전 owner를 다시 켜는 범용 정책을 만들지 않는다. |
| Shake | `ScreenShakeData` `HIT_CRITICAL`/`HIT_BOSS`/`UI_ERROR_LIGHT`. 전투는 보스 충격 우선, 그다음 치명타 | 일반 hit와 `UI_ERROR_LIGHT` 전면 연결을 하지 않는다. 같은 키 쿨다운·낮은 우선순위는 `MAX_OR_REPLACE`로 거부한다. |
| 전투력 mutation | `PowerChangeFeedbackLogic`이 pending generation을 교체하고 같은 `clientActionId`의 서버 snapshot before/after로 비차단 토스트 | 클라이언트가 전투력을 재계산하지 않는다. 편성은 소대 멤버만 합산한다. mutation 실패·Load 실패·디코드 실패·Bridge 없음은 Pending을 지운다. Notice FIFO를 막지 않는다. |
| Auto Battler 기반 | 전투 리포트·규칙 도감·상황 조언·Loading Tip·`AudioCueLogic` | 이미 존재하는 Presenter·Audio Cue·Transition 계약을 재사용한다. |
| Telemetry | 문서 게이트만. 런타임 `GameplayTelemetry`/`ANALYTICS.` 없음 | 승인 전 카탈로그·호출 포트·no-op sink를 만들지 않는다. |

---

## 1. 기존 계획과의 관계

### 1.1 중복 구현 방지표

| 기반 | 기존 소유 계획 | 이 계획에서 하는 일 |
|---|---|---|
| 화면 전환용 `TransitionGroup` | 현재 `UITransitionLogic` | 이미 구현된 페이드 상태·입력 차단·generation·timeout 복구를 그대로 사용한다. Soul Hero 전용 전환 계층은 만들지 않는다. |
| 공용 UI Motion Kit | 현재 `UIPresentationMotionLogic` | 기존 `SCREEN_ENTER/POP_IN/PRESS`를 보존하고 대화 초상화와 선택된 UI에 필요한 기능만 확장한다. |
| 리소스 후보·검증·메트릭 | ChuChu 기록 + 현재 Presentation Catalog | 몬스터 후보 선별은 공식 리소스 검색·상세 조회와 현재 `MonsterVisualData` 검증 흐름에 연결한다. 별도 런타임 메트릭 시스템은 만들지 않는다. |
| 데이터 기반 카탈로그·Projector·Presenter 분리 | 구현 완료된 Auto Battler 기반 | 연출 설정과 전투력 표시도 같은 책임 분리 원칙을 따르며, `AudioCueLogic`·Transition·공용 Fixture를 재사용한다. |
| 공용 알림 FIFO | 현재 Notice Popup Queue | 오류·중요 안내는 기존 모달 큐를 사용한다. 전투력 증감은 모달을 막지 않는 `ToastPresenterLogic`을 사용한다. |
| 화면 진입과 소유권 | 현재 `_UIScreenStateLogic` | 모든 최상위 진입은 `Navigate()`를 유지하고 `OpenExclusive()` 및 `CurrentLayer/CurrentScreen`을 우회하지 않는다. |
| 대화 실행 권위 | 현재 `DialogFlowLogic` 및 `DungeonDialogUILogic` | 새 대화 시스템을 만들지 않고 기존 노드·DTO·클라이언트 표시 계층을 확장한다. |

### 1.2 선행 계획 구현 상태를 다루는 규칙

ChuChu 기반은 구현 후 `Archive/`로 이동했고, Auto Battler 계획은 전투 리포트·규칙 도감·상황 조언·Loading Tip·중앙 Audio Cue까지 구현 완료됐다. 따라서 이 문서의 구현 시작점은 선행 계획서의 후보 이름이 아니라 현재 코드와 데이터다.

1. 선행 계획의 공용 기반이 이미 구현되었으면 그대로 확장한다.
2. Motion·감소 모션은 현재 공개 메서드와 프리셋 키를 유지한 채 확장한다.
3. Focus·Shake·Power Feedback과 2인 대화 opt-in 모듈은 구현됐다. 현재 콘텐츠는 2인 참여자 데이터를 활성화하지 않는다. 같은 역할의 매니저·카탈로그를 하나 더 만들지 않는다.
4. 동일 역할의 `Logic`, UI 그룹, 데이터셋이 둘 이상 생기려 하면 구현을 중단하고 소유권부터 통합한다.

Soul Hero에서 별도로 요청된 전투 피해 숫자는 이미 이식했다. 월드 전용 `DamageSkinService`를 Screen UI에 억지로 연결하지 않고, `COMBAT.DAMAGE_DIGIT.{NORMAL|CRITICAL}.{0..9}` logical key를 `PresentationAssetData`와 `PresentationAssetVariantData`에 함께 등록했다. `DamageNumberPresenterLogic`은 플랫폼 resolver가 반환한 원본 Sprite를 preload한 뒤 자릿수별로 복제하며, 부분 생성 실패 시 해당 시도의 clone을 모두 정리한 뒤에만 기존 단일 `DamageText`를 사용한다. `ExpeditionReplayCuePresenterLogic`은 cue 전달과 폴백 선택만 소유한다.

---

## 2. 현재 프로젝트 기준선과 레퍼런스에서 취할 부분

### 2.1 현재 프로젝트에서 보존할 장점

- 프로젝트는 `map01` 하나를 사용하는 `MapleTile(0)` 구조이며, 이번 도입 때문에 맵을 추가로 분리하지 않는다.
- 최상위 화면 전환은 `_UIScreenStateLogic:Navigate(action, payloadJson)`가 담당한다.
- `OpenExclusive()`는 모달 루트와 베이스 화면을 정리하고, `CurrentLayer`와 `CurrentScreen`으로 현재 소유자를 기록한다.
- `UITransitionLogic`은 `UITransitionRouteData.csv`의 현재 39개 route를 Fade Out → route dispatch → hold/load → Fade In으로 처리하고 generation·입력 차단·timeout 복구·완료 로그까지 소유한다.
- `UIPresentationMotionLogic`은 `SCREEN_ENTER`, `POP_IN`, `PRESS`를 제공하며 transform/alpha target을 분리하고, child `PRESS`는 scale만 바꾸며 `ClientDisplaySettingsLogic:IsReducedMotion()` 게이트를 사용한다. 대화 초상화 역할 모션과 로컬 패널 흔들림은 `UIPresentationWidgetMotionLogic`이 실행한다.
- 대화는 UTF-8 한글자 출력, 전체 문자열 보관, 출력 중 다음 입력 시 즉시 완성, 스페이스·엔터·패널 클릭 `Next()`를 지원한다.
- 2인 대화 표시는 `DialogParticipantData`의 좌·우 참여자와 `DialogScriptData.speakerSlot`이 권위다. 한 대화의 LEFT·RIGHT 행이 모두 활성일 때만 모듈이 켜지며 한쪽만 활성인 설정은 카탈로그가 거부한다. 현재 `INTRO`는 두 행이 모두 비활성이라 구 `Portrait`/`AvatarPortrait` LEFT fallback을 쓴다.
- 전투력 계산은 현재 프로젝트의 서버 권위 데이터와 `matchingPowerBreakdown`을 사용하고, 변경 요청은 `clientActionId/currentVersion` 및 서버 작성 snapshot cache 계약을 따른다.
- 공용 토스트, 팝업, 표시 이벤트 버스가 이미 있으므로 새 독립 표시 시스템을 만들 이유가 없다.
- `MonsterVisualData.csv`는 이미 61개 몬스터·보스 행과 `stand/move/hit/die`, 방향, renderer contract, 모델·SFX 열을 보유한다.
- Auto Battler 도입으로 `AudioCueLogic`, 전투 리포트, 규칙 도감, 상황 조언, Loading Tip이 구현됐으므로 새 연출은 이 기반을 우회하지 않는다.

### 2.2 Maple Soul Hero에서 취할 표현상의 장점

- 대화 화자와 청자의 크기·색·위치를 짧은 모션으로 교대하여 발화 주체를 즉시 알아볼 수 있다.
- 팝업 등장에 알파와 스케일을 함께 사용하고, 전투력 변화는 숫자만 갱신하지 않고 변화량을 별도 피드백으로 보여 준다.
- 몬스터·보스의 `stand/move/attack/hit/die` 후보가 넓어 전투 콘텐츠의 시각적 다양성을 빠르게 높일 수 있다.
- 행동 로그 호출 지점이 세분화되어 있어, 실제 저장 구현과 분리된 이벤트 명세의 참고가 된다.

### 2.3 그대로 복사하지 않을 부분

- 레퍼런스의 팝업은 일부가 `scale 0.5 → 1.0`처럼 과장되어 있고 프레임 타이머를 개별 UI가 소유한다. 현재 프로젝트에는 중앙 프리셋과 취소 가능한 트윈으로 재설계한다.
- 레퍼런스의 대화 타자 출력은 고정 간격과 전역 반복 타이머 의존이 크다. 현재 프로젝트의 UTF-8 안전 처리를 유지한다.
- 레퍼런스의 개별 `TweenScale/Position/Alpha` 컴포넌트를 UI마다 붙이지 않는다. 다수의 상시 `OnUpdate`와 누적 변형을 막기 위해 공용 Presenter가 원본 상태를 보관한다.
- 레퍼런스의 행동 로그는 호출 수에 비해 저장소 구현이 완결되지 않았다. 이벤트 이름만 많게 만드는 방식을 답습하지 않는다.

---

## 3. 목표 아키텍처

### 3.1 표시 흐름

```text
사용자 입력/게임 결과
        ↓
현재 데이터 권위와 화면 라우터
        ↓
의미 기반 표시 이벤트
        ↓
공용 Presenter
  ├─ 화면 페이드/포커스 딤
  ├─ UI Motion 프리셋
  ├─ 토스트/모달 큐
  ├─ 대화 초상화 연출
  └─ 카메라 흔들림
        ↓
UIBuilder로 구성된 기존 UI 루트
```

핵심은 게임 규칙 코드가 UI 엔티티 경로·UUID·트윈 수치를 직접 알지 않게 하는 것이다. 게임 규칙은 `POWER_CHANGED`, `BOSS_IMPACT`, `OPEN_MANAGEMENT` 같은 의미만 전달하고, 실제 표시 방식은 공용 Presenter와 데이터 카탈로그가 결정한다.

### 3.2 소유권 원칙

| 책임 | 단일 소유자 원칙 |
|---|---|
| 최상위 화면 진입 | `_UIScreenStateLogic:Navigate(...)` |
| 화면 계층과 복귀 | `UIScreenStateLogic` + `UIScreenOverlayOwnerLogic` + 각 화면의 명시적 return action/payload |
| 전체 화면 전환 | 현재 `UITransitionLogic` + `UITransitionRouteData.csv` |
| 비차단 짧은 피드백 | 현재 공용 Toast 계층 |
| 차단형 공지와 오류 | Notice Popup FIFO |
| 대화 진행 권위 | 현재 Dialog Flow 계층 |
| 모션 실행 | 현재 `UIPresentationMotionLogic` |
| 모션 시간·표시 규칙 | 현재 `UIPresentationRuleData.csv` + `UIPresentationRuleCatalogLogic` |
| 포커스 정책·흔들림 설정 | 신규 데이터 카탈로그. 단, 현재 화면 소유권과 GroupOrder를 변경하지 않는다. |
| UI·전투 SFX | 현재 `AudioCueLogic` |
| 전투력 계산 | 현재 서버 권위 캐릭터 데이터 계층 |
| 전투력 변화 표시 상관관계 | 신규 client-only `PowerChangeFeedbackLogic`; 계산은 하지 않고 before/after 서버 snapshot과 `clientActionId`만 결합한다. |
| 분석 이벤트 전송 | 현재 소유자 없음. 정책·저장소 승인 후에만 단일 Telemetry Port를 추가한다. |

### 3.3 데이터 정본

현재 코드와 충돌하지 않는 표만 남긴다. Motion은 `UIPresentationRuleData.csv`가 시간 값을 소유하므로 별도 `UIPresentationMotionData.csv`를 만들지 않는다.

| 데이터 | 핵심 필드 | 용도 |
|---|---|---|
| 기존 `UIPresentationRuleData.csv` | 기존 시간 키 + `UI_MOTION_PORTRAIT_SECONDS`/`UI_MOTION_TYPEWRITER_SECONDS` (현재 29개 값) | 기존 Motion Presenter의 조정값. 실제 소비자가 없는 범용 easing/origin 행은 만들지 않는다. |
| `UIScreenFocusPolicyData.csv` | `screenKey, mode, dimRootKey, foregroundRootKeys, dimAlphaBp, blockDimInput, enabled` | 현재 소유 화면 내부의 딤·관련 subtree 정책. runtime GroupOrder 변경 필드는 두지 않는다. |
| `ScreenShakeData.csv` | `shakeKey, intensity, durationMs, cooldownMs, priority, stackPolicy, mobileIntensityBp, reducedMotionBp, enabled` | 카메라 흔들림 제한과 중첩 정책 |
| `DialogParticipantData.csv` | `dialogId, slot, participantKey, displayNameKey, portraitType, portraitRuid, avatarAppearanceJson, enabled` | 대화별 좌·우 참여자 정의 |
| `DialogScriptData.csv` 확장 | 기존 필드 + `speakerSlot` | 각 대사에서 현재 화자 지정 |
| `GameplayTelemetryEventData.csv` | `eventId, schemaVersion, category, triggerPoint, sampleRateBp, retentionClass, allowedFieldsJson, enabled` | 승인 후에만 생성할 조건부 행동 분석 이벤트 허용 목록. 승인 전에는 이 문서의 명세표만 유지한다. |
| locale `ui.combat.power.*` | `feedback`/`unchanged`/`reason.*` | 전투력 토스트 문구. 별도 `PowerChangeReasonData` CSV는 만들지 않았다 |

모든 신규 런타임 CSV는 대응 `.userdataset`과 함께 추가하고 `DataSetManifestData`에 등록하며, 기본키·참조키·열거값·범위·중복을 `ContentValidatorLogic`에서 검증한다.

감소 모션은 CSV가 아니라 플레이어 `Resources`의 별도 versioned `displaySettings={schemaVersion=1,reducedMotion=false}`에 저장한다. `audioSettings`에 접근성 값을 섞지 않고, `PlayerClientSnapshotProjectorLogic`과 운영실 설정 화면을 통해 `ClientDisplaySettingsLogic`에 적용한다.

---

## 4. 공용 UI 연출 기반

### 4.1 모션 프리셋

| 프리셋 | 현재/권장 값 | 사용처 | 구현 상태와 주의 |
|---|---|---|---|
| `PRESS` | 현재 `0.94 → 1.00`, 110ms | 주요 버튼의 눌림 피드백 | 구현됨. target만 스케일하고 alpha는 건드리지 않도록 분리한다. 스크롤·반복 셀에는 적용하지 않는다. |
| `POP_IN` | 현재 `0.92 → 1.00`, alpha `0 → 원본`, 180ms | 튜토리얼 패널, 배지, 툴팁, 보상 칩 | 구현됨. alpha는 target 자체 또는 builder로 명시한 local CanvasGroup에만 적용하고 의미 있는 소형 UI에만 opt-in한다. |
| `SCREEN_ENTER` | 현재 `1.06 → 1.00`, alpha `0 → 원본`, 220ms | Navigate가 소유권을 넘긴 주요 화면 | 구현됨. `UITransitionLogic`이 진입 시 호출하므로 별도 중복 호출을 피한다. |
| `EMPHASIS_POP` | `0.96 → 1.02 → 1.00`, 140~180ms | 큰 보상, 중요한 선택 완료 | 실제 첫 소비 화면이 확정될 때만 추가한다. 고빈도 알림에는 사용하지 않는다. |
| `FADE_SLIDE` | alpha `0 → 1`, 8~24px 이동, 120~180ms | 토스트·보조 패널 중 선정된 대상 | 미구현. final position을 원본으로 복원할 수 있을 때만 추가한다. |
| `CLOSE_SOFT` | `1.00 → 0.98`, alpha `1 → 0`, 100~140ms | 닫기 지연이 허용된 팝업 | 미구현. 즉시 닫기·뒤로 가기 계약을 지연시키지 않는 화면에만 적용한다. |

### 4.2 위치와 원점 규칙

사용자가 지적한 “커진 상태의 위치도 자연스러워야 한다”는 스케일 값만으로 해결되지 않는다. 각 프리셋은 다음 원점 정책 중 하나를 갖는다.

- `CENTER`: 중앙에서 정착한다. 일반 팝업에 사용한다.
- `INVOKER`: 호출 버튼이 builder binding으로 명시된 경우에만 그 방향에서 최종 위치로 이동한다.
- `EDGE`: 사이드 패널이 연결된 화면 가장자리에서 들어온다.
- `CUSTOM`: UIBuilder가 주입한 앵커 엔티티를 기준으로 한다.

원점 정책을 범용 문자열로 먼저 데이터화하지 않는다. 실제 `FADE_SLIDE` 또는 대화 초상화 소비자가 생길 때 Presenter 인자로 명시하고, 호출 버튼이 없는 경우 `INVOKER`를 추측하지 않는다.

구현 시 시작 전 `scale`, `anchoredPosition`, `alpha`, `interactable`을 캡처하고 완료·취소·재진입에서 반드시 원본 상태로 복원한다. 프리셋을 연속 호출해도 위치와 크기가 누적되어 밀리지 않아야 한다.

### 4.3 실행 안전장치

- 대상별 generation token으로 이전 모션을 취소하고 마지막 요청만 완료 처리한다.
- 현재 구현된 scale/alpha 캡처·복원은 유지하고, position·tint·interactable을 변경하는 신규 프리셋만 해당 원본값을 추가 캡처한다.
- 한 UI에 Scale·Position·Alpha용 상시 `OnUpdate` 컴포넌트를 각각 붙이지 않는다.
- 비활성화되거나 제거된 엔티티는 안전하게 무시한다.
- 입력 차단이 필요한 열기·닫기 동안만 CanvasGroup의 상호작용을 막는다.
- PC와 모바일의 프레임률 차이에 관계없이 시간 기반으로 보간한다.
- 감소된 모션 설정에서는 지속 시간을 0 또는 최소값으로 줄이고 overshoot와 흔들림을 제거한다.
- Motion API는 transform target과 선택적 alpha target을 구분한다. child에 `PRESS/POP_IN`을 재생할 때 가장 가까운 상위 UIGroup을 암시적으로 찾아 alpha를 바꾸지 않는다.
- 기존 호출부 호환을 위해 `Play(target, presetKey)`는 유지하고, 별도 alpha root가 필요한 UI에만 `PlayWithAlphaTarget(transformTarget, alphaTarget, presetKey)` 같은 명시적 API를 추가한다. `SCREEN_ENTER`처럼 target 자체가 CanvasGroup을 가진 경우는 기존 호출로 처리한다.
- `UIPresentationMotionLogic:PresentCurrentScreen()`이 베이스 화면 경로표를 중복 소유하지 않도록 `UIScreenStateLogic`의 공용 root resolver로 통합한다. 절대 경로는 화면 상태 소유자 한 곳에서만 관리한다.

---

## 5. 기능별 상세 계획

## 5.1 몬스터·보스 애니메이션 후보 라이브러리

### 목표

현재 전투 데이터 권위와 AI는 그대로 두고, 테마에 맞는 몬스터·보스의 시각 후보를 빠르게 비교·선정할 수 있는 검증된 후보군을 만든다.

### 레퍼런스 조사 기준

- 레퍼런스 `MonsterData`에는 약 335개 행과 `stand/move/attack/hit/die` 슬롯이 있다.
- 확인된 고유 RUID 후보는 약 1,226개이며, 일부 행은 같은 클립을 재사용한다.
- 이 수치는 “즉시 사용 가능”을 뜻하지 않는다. 각 선택 후보의 리소스 종류, 썸네일, 동작, 이용 가능 여부를 공식 리소스 조회로 다시 검증한다.

### 도입 절차

1. 현재 `MonsterVisualData` 61행의 중복 RUID 세트, 비어 있는 상태·SFX, 던전 테마와 역할 중복을 먼저 감사한다.
2. 교체·추가 필요가 확인된 경우에만 런타임 외부 후보 감사표를 만든다. 후보 ID, 역할, 테마, 크기, 다섯 동작 RUID, 중복 여부, 검증 상태를 기록한다.
3. 던전 톤과 역할이 맞는 15~30개 후보만 1차 큐레이션한다.
4. `searchResources(..., resourceTypeFilter=["resource_pack"])`로 팩을 먼저 찾고 `getResource`/batch detail에서 element의 실제 `animationclip` 유형·크기·썸네일·방향을 확인한다.
5. 실제 공백·중복·테마 부적합을 해소할 일반 몬스터 0~4종과 보스 0~1종만 수직 슬라이스로 선택한다.
6. 현재 `MonsterVisualData.csv`가 소유하는 `stand/move/hit/die`만 연결한다. 레퍼런스의 `attack` RUID는 후보 감사표에는 보존하되, 현재 replay가 lunge + `move` 상태로 공격을 표현하므로 이 단계에서 `attackRuid` 열을 임의로 추가하지 않는다.
7. 실제 플레이에서 피격 판독성, 사망 잔상, 정렬 순서, 보스 실루엣을 확인한다. Screen UI replay이므로 월드 collider 변경 검증을 수용 기준으로 삼지 않는다.
8. 채택·보류·폐기 사유는 런타임 밖 후보 감사표에 남긴다. 별도 리소스 메트릭 시스템은 현재 공용 소비자가 생기기 전까지 추가하지 않는다.

### 완료 기준

- 선택된 모든 RUID가 공식 리소스 조회로 검증되어 있다.
- 애니메이션 교체가 몬스터 능력치·AI·판정 데이터를 변경하지 않는다.
- 실제 교체·추가가 필요한 수직 슬라이스에서 `stand/move/hit/die`가 정상 전환된다. 감사 결과 현재 61행으로 충분하면 “추가 없음”도 정상 완료다.
- 보스와 일반 몬스터가 크기·레이어·피격 판독성 면에서 구분된다.
- 사용하지 않은 후보가 런타임 메모리와 데이터 로딩 대상에 들어가지 않는다.

### 롤백

현재 `MonsterVisualData`에는 `enabled` 열이 없으므로 기존 행은 감사 전에 기록한 RUID 세트를 복원하고, 신규 행은 해당 행을 제거해 되돌린다. 전투 규칙에는 영향이 없어야 한다.

---

## 5.2 전투력 증감 및 원인 피드백

### 목표

장비·스킬·편성 변경 후 사용자가 “전투력이 얼마나, 왜 변했는지” 즉시 이해하게 한다.

### 표시 예시

```text
전투력 4,320  (+180)
원인: 장비 교체 · 공격력 증가
```

감소 시에는 음수와 감소 원인을, 변화가 없으면 “변화 없음”과 적용 결과를 구분한다. 색상만으로 증감을 전달하지 않고 `+/-` 기호와 문구를 함께 사용한다.

### 데이터 흐름

```text
서버 변경 요청
  → 유효성 검사와 데이터 반영 성공
  → REQUEST_RESULT(ok=true, clientActionId, currentVersion)
  → mutation이 무효화한 cache를 fresh Load로 다시 받음
  → 변경 전/후 서버 작성 matchingPowerBreakdown 비교
  → operation/clientActionId에서 reasonKey와 dedupeKey 결정
  → ToastPresenterLogic:ShowLocalized(...)
```

### 구현 규칙

- 클라이언트가 전투력을 재계산하지 않는다.
- 실패·거부·버전 불일치 요청에서는 성공 토스트를 띄우지 않는다.
- 변경 요청을 보낼 때 현재 서버 작성 snapshot의 `matchingPowerBreakdown`만 pending 상태에 복사하고, 성공한 `clientActionId`에 대해서만 `RequestLoadCached("power-feedback:" .. clientActionId, true)`로 후속 snapshot을 받는다.
- 같은 변경의 `REQUEST_RESULT`와 후속 `Load`는 `clientActionId`/파생 load action ID로 연결한다. 별도의 transaction ID를 새로 발명하지 않는다.
- 연속 변경은 pending generation을 교체하고 마지막 성공 결과만 표시한다. mutation 실패·fresh Load 실패·snapshot 디코드 실패·Bridge 없음은 Pending을 지운다. 서로 다른 사용자 행동을 임의로 하나의 delta로 합치지 않는다.
- 기본 채널은 비차단 토스트다. 오류·확인이 필요한 상황만 Notice Popup FIFO를 사용한다.
- 현재 공개 API인 `_ToastPresenterLogic:ShowLocalized(messageKey, args, severity, dedupeKey)`를 사용한다. `semanticKey` 같은 존재하지 않는 인자를 추가하지 않고 `dedupeKey="POWER_DELTA:" .. clientActionId`로 연결한다.
- 전투력 수식 자체는 변경하지 않고, 현재 `matchingPowerBreakdown`을 원인 설명에 활용한다.
- 원인 우선순위는 사용자 행동에 가장 가까운 항목을 첫 줄에 표시하고 세부 변화는 필요할 때만 확장한다.
- Toast 자체 표시를 기본으로 하고, 큰 상승에도 별도 화면 모션은 1차 구현에서 붙이지 않는다. 모션이 필요해지면 기존 `POP_IN`을 Toast 내부 target에 opt-in한다.

### 원인 키 후보

| `reasonKey` | 표시 의도 |
|---|---|
| `EQUIPMENT_CHANGED` | 장비 장착·교체·해제 |
| `SKILL_UPGRADED` | 스킬 레벨 또는 효과 변경 |
| `FORMATION_CHANGED` | 편성·배치 변경 |
| `CHARACTER_GROWTH` | 레벨·승급·성장 |
| `TEMPORARY_EFFECT` | 기간제 또는 런 한정 효과 |
| `MULTIPLE_CHANGES` | 한 번의 성공 operation에서 여러 breakdown 항목이 함께 변함 |

### 완료 기준

- 서버에서 확정된 변경에만 토스트가 나온다.
- 이전 값, 현재 값, 차이, 대표 원인이 일치한다.
- 연속 장비 교체나 편성 저장에서 토스트가 폭주하지 않는다.
- 모달 Notice 큐를 전투력 토스트가 막지 않는다.
- 감소·0 변화·다중 원인·버전 충돌이 각각 구분된다.

### 롤백

`PowerChangeFeedbackLogic`의 mutation 관찰과 Toast 호출만 비활성화하면 데이터 변경·snapshot 재조회·전투력 계산은 그대로 유지되어야 한다.

---

## 5.3 플레이어 행동 분석 이벤트 명세

### 도입 게이트

다음 조건을 모두 만족할 때만 실제 전송을 활성화한다.

- 분석 목적과 담당자가 정해져 있다.
- 저장소와 전송 실패 정책이 정해져 있다.
- 허용 필드, 보존 기간, 삭제 정책, 샘플링 비율이 승인되어 있다.
- 개인정보나 전체 플레이어 스냅샷을 수집하지 않는다는 검토가 끝났다.
- 운영 지표와 디버그 로그, GM 감사 로그의 경계가 문서화되어 있다.

조건을 만족하기 전에는 이 문서의 이벤트 명세와 승인 체크리스트만 유지한다. 런타임 호출 포트·카탈로그·no-op sink는 “아무 것도 보내지 않는다”는 사실을 위해 불필요한 코드와 호출 지점을 만들므로 추가하지 않는다.

### 1차 이벤트 후보

| 분류 | 이벤트 후보 | 허용 핵심 필드 예시 |
|---|---|---|
| 탐험 | `ANALYTICS.EXPEDITION_STARTED` | 난이도 키, 편성 유형, 콘텐츠 버전 |
| 탐험 | `ANALYTICS.EXPEDITION_SETTLED` | 결과 코드, 소요 구간, 보상 등급 |
| 탐험 | `ANALYTICS.EXPEDITION_ABANDONED` | 진행 구간, 표준화된 종료 사유 |
| 편성 | `ANALYTICS.FORMATION_SAVED` | 슬롯 수, before/after 전투력 구간, 결과 코드 |
| 장비 | `ANALYTICS.EQUIPMENT_CHANGED` | 부위, 교체 유형, 전투력 delta 구간 |
| 튜토리얼 | `ANALYTICS.TUTORIAL_STEP_COMPLETED` | 튜토리얼 키, 단계, 소요 구간 |
| 전투 | `ANALYTICS.FIRST_BOSS_REACHED` | 보스 키, 콘텐츠 버전, 성공 여부 |
| 리플레이 | `ANALYTICS.REPLAY_WATCHED` / `ANALYTICS.REPLAY_SKIPPED` | 리플레이 유형, 시청 구간 |
| UI | `ANALYTICS.SCREEN_ROUTE_FAILED` | 등록된 액션 키, 표준 오류 코드. 임의 payload는 기록하지 않는다. |

`ANALYTICS.` 접두사는 현재 gameplay activity/result code와 이름이 겹쳐 잘못 재사용되는 일을 막기 위한 문서상 namespace다. 승인 후 실제 저장소의 naming rule이 정해지면 그 규칙으로 한 번만 확정한다.

### 구현 규칙

- `eventId + schemaVersion`을 불변 식별자로 사용한다.
- `allowedFieldsJson` 허용 목록 밖의 필드는 전송 전에 제거한다.
- 이름, 채팅, 자유 입력, 전체 인벤토리, 전체 캐릭터 스냅샷은 기록하지 않는다.
- 고빈도 이벤트는 샘플링하거나 구간화하고, 매 프레임·매 클릭 이벤트를 기록하지 않는다.
- 이벤트마다 DataStorage 쓰기를 수행하지 않는다.
- 전송 실패가 게임 진행과 저장을 막아서는 안 된다.
- 디버그 `log()`와 제품 분석 이벤트를 같은 저장소·레벨로 섞지 않는다.
- 승인 후 구현 단계의 테스트에서만 fake sink로 스키마, 제거된 필드, 중복, 순서를 검증한다.
- 현재 `DungeonResultReportLogic`의 활동 기록, 운영 감사 로그, 일반 `log()`를 제품 분석 이벤트로 재사용하지 않는다.

### 완료 기준

- 실제 sink 활성화 전까지 플레이어 데이터가 영구 저장되지 않는다.
- 모든 활성 이벤트가 카탈로그의 허용 필드와 스키마 버전을 통과한다.
- 분석 기능을 꺼도 게임 기능과 저장 흐름이 동일하게 동작한다.
- 개인정보·자유 입력·전체 스냅샷이 전송되지 않는다.

### 롤백

승인 후 sink가 구현된 경우에만 adapter 비활성화와 데이터 행의 `enabled=false`로 전송을 완전히 중단한다. 승인 전에는 제거할 런타임 코드가 없어야 한다.

---

## 5.4 화면 흔들림 연출

### 사용 범위

| 의미 키 후보 | 사용 예 | 권장 성격 |
|---|---|---|
| `COMBAT.CRITICAL` | 치명타·약점 파괴 | 짧고 중간 강도 |
| `COMBAT.BOSS_IMPACT` | 보스 착지·대형 패턴 | 우선순위 높음, 제한적 사용 |
| `REWARD.MAJOR` | 큰 보상 확정 | 전투 흔들림보다 약하게 |
| `UI.ERROR_LIGHT` | 정말 중요한 실패 피드백 | 카메라 대신 로컬 패널 흔들림을 우선 고려 |

### MSW 적용 기준

- 월드 카메라 흔들림은 클라이언트에서 현재 카메라를 얻어 `CameraComponent:ShakeCamera(intensity, duration, targetUserId)`로 실행한다.
- 현재 카메라는 `_CameraService:GetCurrentCameraComponent()`를 사용하고 특정 플레이어 엔티티의 카메라를 가정하지 않는다.
- 이 API는 월드 카메라 연출용이다. 일반 버튼 오류나 팝업에는 카메라 전체가 아닌 별도의 로컬 UI 패널 흔들림 프리셋을 사용한다.

### 중첩 정책

- 기본은 `MAX_OR_REPLACE`: 동시에 들어온 요청을 단순 합산하지 않고 우선순위와 강도가 큰 요청만 유지한다.
- `cooldownMs` 안의 동일 키는 무시하거나 마지막 한 번으로 합친다.
- 강도와 지속 시간은 카탈로그 최대값으로 clamp한다.
- 모바일은 강도를 감쇠하고 감소된 모션 설정에서는 0 또는 최소값으로 만든다.
- 게임 규칙 코드가 임의의 숫자를 직접 넘기지 않고 의미 키만 발행한다.
- 전투 연결은 서버 simulation이나 damage 계산부가 아니라 현재 클라이언트 replay의 `ExpeditionReplayHitPresenterLogic`과 `ExpeditionReplayCueSupportLogic`에서 한다. 자동 시뮬레이션 결과의 모든 hit를 흔들지 않고, 보스의 비기본 스킬 `bossImpact`가 치명타보다 우선하는 의미 cue만 선별한다.
- 흔들림은 damage number·hit visual과 같은 cue generation 안에서 실행하고, SFX는 기존 `AudioCueLogic`을 계속 사용한다. 새 Feedback Logic이 음량이나 Sound RUID를 소유하지 않는다.
- 감소 모션은 새 설정 값을 만들지 않고 `ClientDisplaySettingsLogic:IsReducedMotion()`을 읽는다.

### 완료 기준

- 약한 타격 연타가 카메라를 계속 떨리게 하지 않는다.
- 보스 충격이 일반 타격보다 우선하며 중첩 폭주가 없다.
- UI 탐색과 일반 버튼 조작에는 월드 카메라 흔들림이 발생하지 않는다.
- 감소된 모션과 모바일 감쇠가 즉시 반영된다.

---

## 5.5 화면 전환 페이드 인·아웃

> **현재 구현 완료 영역:** `UITransitionLogic`이 Fade Out → route dispatch → loading/hold → Fade In, 입력 차단, generation 교체, timeout 복구, Loading Tip, `TRANSITION_DONE` 로그를 이미 제공한다. 아래 내용은 신규 구현 사양이 아니라 유지해야 할 회귀 계약이다.

### 구분해야 할 두 경로

1. **같은 맵 안의 UI 화면 전환**

   ChuChu 계획의 `TransitionGroup`과 CanvasGroup을 사용한다. MSW `ScreenTransitionService`에는 임의의 같은 맵 UI 화면을 위한 일반 `FadeIn()/FadeOut()` 호출이 없으므로 이를 대신 사용하지 않는다.

2. **향후 실제 맵 이동**

   MSW의 화면 전환 설정(`SetFadeInOutEnable`, `SetFadeInTime`, `SetFadeOutTime`) 또는 목적에 맞는 dissolve를 사용한다.

### 같은 맵 화면 전환 상태

```text
IDLE
  → FADING_OUT (입력 차단)
  → Navigate/대상 준비
  → 화면 소유권 확인
  → FADING_IN
  → IDLE (입력 복구)
```

### 적용 범위

- 베이스 화면 ↔ 주요 모달/콘텐츠 화면처럼 맥락이 크게 바뀔 때 사용한다.
- 탭 전환, 리스트 선택, 작은 팝업마다 전체 화면 페이드를 사용하지 않는다.
- 비동기 준비가 필요하면 최대 대기 시간과 취소 generation을 둔다.
- 빠른 연속 Navigate에서는 마지막 요청만 남기고 검은 화면에 고정되지 않게 한다.
- 페이드가 끝나기 전에는 대상 UI의 입력을 허용하지 않는다.

### 완료 기준

- 페이드 아웃 중 이전 화면 입력과 페이드 인 중 새 화면 입력이 차단된다.
- 화면 소유권 로그가 기대값이 아닐 때 페이드 인을 진행하지 않고 안전 복구한다.
- 연속 열기·닫기·뒤로 가기에도 alpha와 입력 상태가 원복된다.
- 모달 하나를 여는 데 불필요한 전체 화면 깜박임이 생기지 않는다.

---

## 5.6 대화 연출 강화

### 현재 기능을 보존하는 항목

- 현재 `DungeonDialogUILogic`의 UTF-8 글자 수·접두 문자열 처리
- 약 0.03초 간격의 한글자 출력
- 출력 도중 `Next()` 호출 시 전체 문장 즉시 표시
- 스페이스·엔터 입력을 `Priority2KeyboardRouterLogic`을 통해 `Next()`로 전달
- 선택지와 서버 권위 대화 진행

따라서 “스페이스바를 누르면 바로 전체가 나온다”는 기능은 새로 만들기보다 회귀 테스트 대상으로 유지한다.

### 추가할 UI 구조

현재 한 개의 `Portrait/AvatarPortrait` 슬롯을 다음 구조로 확장한다. 기존 속성명을 즉시 삭제하지 않고 마이그레이션 기간의 LEFT fallback binding으로 유지한다.

```text
DialogPanel
  ├─ LeftParticipant
  │   ├─ SpritePortrait
  │   └─ AvatarPortrait
  ├─ RightParticipant
  │   ├─ SpritePortrait
  │   └─ AvatarPortrait
  ├─ SpeakerText
  ├─ BodyText
  ├─ DialogAdvanceHitArea
  ├─ ChoiceList
  ├─ NextButton
  ├─ SkipButton
  └─ CloseButton
```

`.ui` 변경은 반드시 UIBuilder로 수행하고 UUID 바인딩을 자동 주입한다. 원시 JSON을 직접 수정하지 않는다.

### 화자·청자 표시 규칙

| 상태 | 색/알파 | 크기 | 위치 | 전환 |
|---|---|---|---|---|
| 말하는 쪽 | 원색 또는 흰색, alpha 1 | 기준 1.00, 필요 시 1.02 | 중앙 쪽·위쪽으로 소폭 | 140~180ms ease-out |
| 듣는 쪽 | 어두운 tint 후보 `#5C5C5C`, alpha 약 0.80 | 0.94~0.96 | 바깥쪽·아래쪽으로 소폭 | 140~180ms ease-out |
| 내레이션 | 양쪽 모두 중립 또는 감춤 | 기준값 | 원위치 | 짧은 fade |

색, 크기, 오프셋은 데이터 프리셋으로 조절한다. 화자가 바뀔 때 현재값에서 새 목표값으로 보간하며, 매 대사마다 transform을 곱해 누적하지 않는다.

### 입력 규칙

- 타자 출력 중 스페이스·엔터·Next 버튼·대화 패널 클릭: 현재 문장을 즉시 완성한다.
- 문장이 완성된 뒤 같은 입력: 다음 노드로 진행한다.
- 선택지가 표시된 동안 패널 클릭 영역은 선택지를 건너뛰지 않도록 비활성화하거나 이벤트 전파를 막는다.
- `Skip`은 현재 문장 완성과 구분되는 전체 대화 건너뛰기 기능으로 유지한다.
- 화면 전체가 아닌 `DialogPanel`의 명확한 hit area를 사용해 배경 UI 오작동을 막는다.

### 타자 출력 세부값

- 기본 간격은 현재 0.03초를 유지하고 사용자 설정 또는 표시 규칙 데이터로 조절 가능하게 한다.
- 쉼표·마침표·물음표 뒤 짧은 추가 지연은 선택 기능으로 두되, 즉시 완성 입력을 막지 않는다.
- 긴 문장, 한글 조합 문자, 숫자, 기호, 개행, 현지화 문자열을 회귀 테스트한다.
- 다음 노드로 이동하거나 UI가 닫히면 진행 중 타이머를 generation으로 폐기한다.

### 데이터 변경

- `DialogParticipantData`에서 `dialogId + LEFT/RIGHT` 참여자를 최대 두 명 정의한다. 현재 대화 노드들이 공유하는 `dialogId`를 사용하며, 매 `scriptId`마다 동일 참여자를 중복 저장하지 않는다.
- 2인 연출은 데이터 opt-in이다. 같은 `dialogId`의 LEFT와 RIGHT를 모두 `enabled=true`로 켜야 활성화되며, 한쪽만 켠 부분 설정은 `PARTICIPANT_PAIR_REQUIRED`로 거부한다. 둘 다 비활성이면 기존 단일 초상화 경로를 사용한다.
- `DialogScriptData`에는 `speakerSlot=LEFT/RIGHT/NONE`만 추가한다. 이 열은 기존 `nextScriptId`/`choiceJson`/`enabled` **뒤에** 붙인다. 중간에 끼우면 Maker가 위치 기반으로 옛 열을 읽어 `choiceJson`이 깨지고 카탈로그가 `LOAD_EXCEPTION`으로 거절한다.
- 서버 카탈로그는 중복 슬롯, 3명 이상, 존재하지 않는 화자 슬롯, 잘못된 portrait type을 거부한다.
- 클라이언트 DTO에는 현재 `dialogId`의 두 참여자와 해당 노드의 `speakerSlot`만 포함한다.
- `speakerSlot` 또는 참여자 행이 없는 기존 노드는 현재 `portraitRuid/portraitType/avatarAppearanceJson`을 LEFT 화자로 자동 해석한다. 모든 콘텐츠가 이관된 뒤에만 기존 열 제거를 별도 migration으로 검토한다.

### 완료 기준

- 화자 변경 때 양쪽 초상화의 색·크기·위치가 자연스럽게 교대한다.
- 스페이스·엔터·Next 버튼·패널 클릭이 동일한 `Next()` 의미를 유지한다.
- 출력 중 입력은 문장 완성만 하고 노드를 두 번 넘기지 않는다.
- 선택지 클릭과 패널 클릭이 충돌하지 않는다.
- 빠른 진행·Skip·닫기·재열기에서 타이머나 transform이 남지 않는다.
- 기존 단일 초상화 대화가 데이터 마이그레이션 전에도 깨지지 않는다.

---

## 5.7 버튼·팝업·UI 호출 애니메이션

### 버튼

- 모든 버튼은 우선 `ButtonComponent.Transition=ColorTint` 등 기본 상태 피드백을 일관되게 갖춘다.
- `PRESS`는 중요 버튼 또는 촉감이 필요한 버튼에만 opt-in으로 적용한다.
- 현재 child target 모션은 가장 가까운 CanvasGroup의 alpha까지 0에서 복원하므로, 확장 전에 transform target과 alpha target을 분리해 화면 전체가 번쩍이거나 사라지지 않게 한다.
- 길게 누르기, 연속 클릭, 드래그와 충돌하는 컨트롤에는 스케일 모션을 적용하지 않는다.
- 처리 중 버튼은 상호작용을 잠그고, 결과가 오면 성공/실패 의미 피드백을 별도로 표시한다.

### 작은 UI가 나타날 때

- 배지, 보상 칩, 새로 열린 툴팁처럼 사용자의 시선이 필요한 작은 UI에는 기존 `POP_IN`을 사용한다.
- 항상 존재하는 HUD 수치와 스크롤 리스트 셀에는 반복 적용하지 않는다.
- 같은 요소가 짧은 시간에 반복 갱신되면 모션을 합치거나 생략한다.

### UI가 없는 상태에서 큰 UI를 열 때

- 기존 `SCREEN_ENTER`를 사용해 현재 `1.06`에서 정상 크기 `1.00`으로 줄인다.
- 동시에 alpha `0 → 1`로 전환한다.
- 시작 위치는 최종 위치에서 8~24px 정도만 이동시키고 `CENTER/INVOKER/EDGE/CUSTOM` 원점 정책을 사용한다.
- 메뉴를 연 버튼이 명확하면 버튼 쪽에서 출발하고, 중앙 팝업이면 중심을 유지한다.
- 큰 상태의 pivot이 화면 모서리로 튀지 않도록 UIBuilder의 앵커·피벗을 함께 검토한다.

### 완료 기준

- 버튼을 빠르게 연타해도 크기가 누적되지 않는다.
- UI 등장 위치가 호출 위치와 시각적으로 연결된다.
- 팝업을 열고 닫는 중 입력이 뒤 UI로 새지 않는다.
- 같은 동작을 반복해도 최종 transform·alpha·interactable이 원본과 같다.

---

## 5.8 전경 UI 집중과 배경 딤 처리

### 목표

특정 UI가 가장 앞에 열리면 그 UI와 직접 관련된 정보만 정상 색으로 보이고, 관계없는 배경·HUD·다른 UI는 어둡게 하여 시선을 집중시킨다.

### 화면별 정책

| `mode` | 동작 | 사용처 |
|---|---|---|
| `EXCLUSIVE_DEFAULT` | 현재 `OpenExclusive()`처럼 이전 화면을 숨기고 현재 모달의 builder-authored Dim만 사용한다. | 모든 미등록 화면의 기본값 |
| `OWNER_DIM` | 현재 소유 화면의 Dim root를 활성화하고 Window/foreground root만 선명하게 둔다. | 일반 팝업·전투 리포트·규칙 도감 |
| `OWNER_CONTEXT_DIM` | 현재 소유 화면 내부에서 명시된 관련 subtree만 Dim 위에 남긴다. | 특정 패널과 같은 화면의 관련 HUD를 함께 보여 줄 때 |

### 계층 규칙

```text
관련 없는 배경·UI (입력 차단)
        ↓
Stretch Dimmer (어두운 색, raycast=true)
        ↓
명시된 관련 UI (대부분 입력 차단)
        ↓
현재 전경 UI (입력 가능)
```

- 배경 alpha를 낮춰 투명하게 만들지 않고 검은색/테마색 딤 오버레이를 사용한다.
- 관련 UI가 기존 그룹 안에 섞여 있으면 개별 위젯 색을 임시 변경하지 않고 UIBuilder로 관련 subtree를 정리한다.
- 관련 UI의 입력은 기본적으로 차단하고, 정책에서 허용한 경우만 유지한다.
- 화면마다 `foregroundRootKeys`를 명시하며 “현재 켜진 모든 UI” 같은 암시적 선택을 금지한다.
- `GroupOrder`와 display order는 UIBuilder 결과를 정본으로 삼고 Focus Presenter가 런타임에 재배열하지 않는다.
- `UIScreenOverlayOwnerLogic`의 이전 화면 기억·복귀 규칙을 유지한다.
- 현재 `OpenExclusive()`는 베이스와 다른 모달을 모두 숨긴다. 이 계획에서 숨긴 이전 owner를 다시 Enable하는 범용 `DIM_PREVIOUS_OWNER`는 구현하지 않는다. 그런 화면이 실제로 필요해지면 해당 Navigate route의 return action/payload와 입력 소유권을 별도 설계한다.
- 모든 최상위 진입은 계속 `Navigate()`를 사용한다. `Open()` 직접 호출로 딤과 소유권을 우회하지 않는다.

### 완료 기준

- 전경 UI와 관련 UI만 정상 밝기로 보인다.
- 딤 아래의 UI는 보이더라도 클릭·키 입력을 받지 않는다.
- 닫기·뒤로 가기 후 이전 화면 밝기, 입력, 소유권이 정확히 복구된다.
- 모달 중첩과 대화 오버레이에서도 딤이 두 겹으로 과도하게 쌓이지 않는다.
- 정책이 없는 `EXCLUSIVE_DEFAULT` 화면은 등록 전과 동일하게 동작한다.

---

## 6. 단계별 구현 순서

## Phase 0 — 2026-08-26 실제 코드·UI·데이터 소유권 재감사

### 작업

- [x] 현재 작업 트리의 사용자·친구 변경을 보존 대상으로 확인하고 특정 과거 commit을 구현 기준선에서 제거했다.
- [x] ChuChu와 Notice Queue는 `Archive/`의 구현 당시 기록, Auto Battler는 현재 구현 완료 계획으로 재판정했다.
- [x] `UIScreenStateLogic`, `UIScreenOverlayOwnerLogic`, `UITransitionLogic`, `ToastPresenterLogic`, Dialog 계층의 현재 공개 계약을 정리했다.
- [x] Motion/Transition/Reduced Motion/Monster Visual/Audio Cue의 기존 소유자를 확인해 중복 후보를 제거했다.
- [x] 미참조 Wood Reference UI는 위치·상태와 관계없이 이번 계획의 수정·삭제·의존 대상에서 제외했다.

### 종료 조건

- UI·데이터·표시 이벤트별 단일 소유자가 문서화되어 있다.
- 구현 시작 시점 UI 정본과 이번 계획의 변경 파일이 구분되어 있다.

## Phase 1 — 기존 Motion 보완과 Focus 기반

### 작업

- [x] 현재 `UIPresentationMotionLogic`과 `UITransitionLogic`/TransitionGroup 공용 기반이 구현돼 있다.
- [x] 대상별 generation 취소, timer 정리, 원본 scale/alpha 복원, 런타임 감소 모션 게이트가 구현돼 있다.
- [x] transform target과 optional alpha target을 분리하고, `PRESS`는 target-scale 전용, child `POP_IN`은 명시된 local CanvasGroup만 사용하게 한다.
- [x] 위치·tint·interactable을 실제로 변경하는 신규 모션에만 원본 상태 캡처·복원을 확장한다.
- [x] 시간과 수치 조정은 기존 `UIPresentationRuleData`를 확장하고 별도 범용 Motion 데이터셋은 만들지 않는다.
- [x] 현재 화면 root 해석을 `UIScreenStateLogic`의 단일 resolver로 모아 Motion Presenter의 중복 절대 경로표를 제거한다.
- [x] 기존 `ClientDisplaySettingsLogic`에 감소 모션 설정 UI를 연결하고, 플레이어 저장 데이터의 별도 `displaySettings` versioned object로 저장한다. `audioSettings`에 섞거나 새 Client Settings Logic을 만들지 않는다.
- [x] `UIScreenFocusPolicyData`와 Focus Presenter를 추가한다.
- [x] 기존 `OpenExclusive`의 `EXCLUSIVE_DEFAULT` 동작을 보존한 채 현재 owner 내부 `OWNER_DIM/OWNER_CONTEXT_DIM`만 opt-in 연결한다.

### 종료 조건

- 공용 테스트 UI에서 모든 모션 프리셋이 누적 오차 없이 반복된다.
- 정책이 없는 기존 화면의 소유권과 표시 방식이 바뀌지 않는다.

## Phase 2 — 버튼·팝업·화면 전환 연출

### 작업

- [x] 버튼을 중요도와 입력 유형별로 분류해 `PRESS` 적용 대상을 정한다.
- [x] 작은 배지·툴팁·보상 칩에만 `POP_IN`을 opt-in 적용한다.
- [x] Navigate 완료 후 주요 화면에 `SCREEN_ENTER + alpha`가 적용된다.
- [x] 등록된 모든 Navigate 액션을 Fade Out → route/소유권 변경 → Fade In 순서로 연결했다.
- [x] 선택 화면에만 `OWNER_DIM/OWNER_CONTEXT_DIM` 정책을 등록한다.

### 종료 조건

- 반복 열기·닫기·빠른 화면 이동에도 입력과 transform이 복구된다.
- PC와 모바일에서 애니메이션이 과장되거나 너무 느리지 않다.

## Phase 3 — 대화 연출 강화

### 작업

- [x] `DialogParticipantData(dialogId+slot)`와 `speakerSlot` 마이그레이션 규칙을 추가한다.
- [x] UIBuilder로 좌·우 Sprite/Avatar 초상화 슬롯과 패널 hit area를 추가한다.
- [x] 기존 단일 초상화 데이터의 호환 변환을 구현한다.
- [x] 화자·청자 tint/scale/position 전환을 공용 Motion Presenter에 연결한다.
- [x] 패널 클릭을 기존 `Next()`에 연결하고 선택지 표시 중 충돌을 차단한다.
- [x] 타자 출력·즉시 완성·Skip·닫기 타이머 회귀 테스트를 추가한다.

### 종료 조건

- 한글, 개행, 선택지, 빠른 연타, 단일 초상화 호환 테스트가 통과한다. 2인 모듈의 화자 교대는 fixture로 회귀 보호하고, 실제 콘텐츠 체감 승인은 해당 모듈을 opt-in하는 시점에 수행한다.

## Phase 4 — 화면 흔들림

### 작업

- [x] `ScreenShakeData`와 카탈로그 검증을 추가한다.
- [x] 클라이언트 전용 공용 Feedback Logic에서 현재 카메라를 조회한다.
- [x] 의미 키, 쿨다운, 우선순위, 중첩, clamp, 모바일 감쇠를 구현한다.
- [x] `ExpeditionReplayHitPresenterLogic`/`ExpeditionReplayCueSupportLogic`의 critical·boss cue에만 연결한다.
- [x] 기존 `ClientDisplaySettingsLogic:IsReducedMotion()`과 `AudioCueLogic` 계약을 재사용한다.
- [x] UI 오류는 먼저 로컬 패널 흔들림으로 구분한다.

### 종료 조건

- 연타·치명타·보스 충격이 겹쳐도 강도가 폭주하지 않는다.
- 감소된 모션에서 흔들림이 제거 또는 감쇠된다.

## Phase 5 — 몬스터·보스 애니메이션 수직 슬라이스

### 작업

- [x] 현재 `MonsterVisualData` 61행의 중복·테마·상태 공백을 먼저 감사한다.
- [x] 실제 교체·추가 필요가 있을 때만 후보 감사표에서 15~30개를 큐레이션한다.
- [x] 공식 리소스 조회로 모든 선택 후보를 검증한다.
- [x] 필요한 0~5종만 `MonsterVisualData`에서 교체·추가한다.
- [x] 전투 로직을 바꾸지 않고 표시 RUID와 상태 매핑만 연결한다.
- [ ] 피격·사망·정렬·크기·보스 판독성을 플레이테스트한다.

### 종료 조건

- 감사에서 교체·추가가 필요하면 수직 슬라이스가 전투 규칙 회귀 없이 시각적 다양성을 제공하고, 필요가 없으면 현재 61행의 유지 사유가 감사표에 남는다.

## Phase 6 — 전투력 증감·원인 피드백

### 작업

- [x] 전투력 변경을 일으키는 서버 mutation 지점을 목록화한다.
- [x] mutation dispatch 직전 서버 작성 snapshot의 before breakdown을 `clientActionId`에 연결한다.
- [x] 성공 `REQUEST_RESULT` 뒤 `power-feedback:<clientActionId>` fresh Load를 요청하고 after breakdown을 얻는다.
- [x] pending generation과 `clientActionId` 기반으로 stale·중복 응답을 버린다.
- [x] `ToastPresenterLogic:ShowLocalized(..., dedupeKey)`에 전투력 delta 표시를 연결한다.
- [ ] 실패·감소·0 변화·다중 원인·연속 변경을 검증한다.

### 종료 조건

- 표시 수치와 서버 권위 값이 일치하고 모달 알림 큐를 막지 않는다.

## Phase 7 — 행동 분석 승인 게이트

### 작업

- [x] 분석 목적·보존·허용 필드·샘플링 승인 여부를 확인한다.
- [x] 승인 전에는 이 문서의 이벤트 명세만 검토하고 런타임 카탈로그·포트·호출 지점을 만들지 않는다.
- [ ] 승인되면 그 시점의 별도 구현 계획에서 단일 Telemetry Port와 sink adapter를 설계한다.
- [ ] 승인 후에만 1차 이벤트를 연결하고 fake sink로 schema·redaction을 검증한다.
- [ ] `DungeonResultReportLogic` 활동 기록·운영 감사·일반 로그와 제품 분석의 경계를 다시 확인한다.

### 종료 조건

- 승인이 없으면 이 Phase는 “런타임 미도입”으로 완료된다. 승인이 생긴 뒤에만 허용된 최소 필드 전송을 별도 수용 기준으로 잡는다.

## Phase 8 — 통합·UI 보존·문서·런타임 검증

### 작업

- [x] 구현 시작 시점의 작업 트리와 UIBuilder 결과를 새 baseline으로 기록하고 사용자·친구 변경을 보존한다.
- [ ] PC 1920×1080과 모바일 9.6×5.4 기준에서 앵커·피벗·safe area를 검증한다.
- [ ] 감소된 모션, 빠른 연타, 중첩 모달, 뒤로 가기, 재접속을 검증한다.
- [x] 구현된 식별자로 GDD·Architecture Guide·데이터 편집 안내의 낡은 서술을 검색해 최신화한다.
- [x] 사용하지 않는 Wood Reference UI가 그대로 보존되었는지 확인한다.

### 종료 조건

- 정적 검사, Maker 빌드, 런타임 로그, 기능별 수용 기준, 사용자 체감 승인이 모두 끝난다.

---

## 7. 현재 UI 정본 보존 전략

### 7.1 현재 기준선

- 과거 `origin/feature/UI&UX` 병합 commit은 감사 이력일 뿐 이번 구현 baseline이 아니다.
- 구현 시작 시점의 `.ui` 엔티티 구조, 대응 UIBuilder, 자동 주입 binding을 현재 정본으로 취급한다.
- 현재 작업 트리의 추가 수정은 사용자 변경으로 간주하고 임의로 되돌리지 않는다.

### 7.2 적용 작업

- 변경 대상 `.ui`만 UIBuilder로 패치한다.
- 버튼별 모션 opt-in, 딤 관련 루트, 화면별 원점 앵커를 의미 단위로 연결한다.
- Toast/Popup/Dialog의 현재 공개 메서드에 Presenter를 연결하고, 새 최상위 진입은 반드시 기존 Navigate route로 등록한다.
- UUID 자동 바인딩을 재주입하고 빌드를 검증한다.
- PC·모바일 레이아웃을 튜닝한다.

### 7.3 충돌 방지 규칙

- 구현 시작 시점 `.ui`를 공용 기능 도입과 무관하게 대규모 재배치하지 않는다.
- 절대 경로는 `UIScreenStateLogic`의 canonical resolver 외에 중복하지 않고, UUID는 builder-injected binding 외에 하드코딩하지 않는다.
- 화면·버튼 연결은 semantic key와 builder-injected binding을 사용한다.
- 충돌이 생기면 어느 한쪽 파일을 통째로 선택하지 않고, UIBuilder 입력과 바인딩을 기준으로 의미 단위 해결한다.
- 현재 작업 트리의 기존 수정은 사용자/친구의 변경으로 간주하고 임의로 되돌리지 않는다.
- 미참조 Wood Reference UI는 삭제·이동·이름 변경하지 않는다.

---

## 8. 검증 계획

## 8.1 정적 검증

- [x] 새 최상위 화면 진입이 모두 `Navigate()`를 사용한다.
- [x] `.ui` 파일이 UIBuilder를 통해 생성·수정되었다.
- [x] 새 UI 그룹·매니저가 기존 소유자와 중복되지 않는다.
- [x] UI 절대 경로표는 `UIScreenStateLogic`의 canonical resolver 한 곳만 소유하고 다른 Presenter가 중복하지 않는다. UUID는 builder-injected binding 외에 하드코딩하지 않는다.
- [x] 이벤트 구독과 해제가 생명주기별로 짝을 이룬다.
- [x] 개별 UI마다 상시 `OnUpdate` 트윈 컴포넌트를 추가하지 않았다.
- [x] 모든 신규 데이터 기본키, 참조키, 범위, 열거값 검증이 있다.
- [x] 전투력과 몬스터 표시 변경이 게임 규칙 데이터 권위를 침범하지 않는다.

## 8.2 Maker 표준 검증 순서

구현 단계마다 다음 순서를 지킨다.

1. Maker Play 상태를 중지한다.
2. `refresh`로 변경을 반영한다.
3. build 로그를 확인한다.
4. Play를 시작한다.
5. 최상위 UI는 `_UIScreenStateLogic:Navigate(...)`로 진입한다.
6. `DE-UI TRANSITION_DONE action=... layer=... screen=...`을 기다린 뒤 `CurrentLayer/CurrentScreen` 소유권을 확인한다.
7. 실행 스크립트를 사용했다면 매번 normal 로그에서 내부 오류를 확인한다.
8. 기능별 상태는 로그로 검증하고, 스크린샷은 화면 대분류 변화 확인에만 사용한다.
9. normal 로그의 새 오류·경고를 확인한다.
10. Play를 중지한다.

`execute_script`의 반환 `ok`만으로 성공을 판정하지 않으며, 최상위 View의 `Open()`을 직접 호출하지 않는다.

## 8.3 기능별 테스트 행렬

| 영역 | 필수 테스트 |
|---|---|
| Motion | 빠른 연타, 열기 중 닫기, 닫기 중 재열기, 대상 제거(`AbortMotionKey`), transform 누적, 감소된 모션. `SoulHeroAdoptionFixtureLogic`이 `TestingFixtureRunnerLogic` 부트 경로에서 화자 교대·Abort를 검사한다 |
| Fade | 연속 Navigate, 실패한 route, 준비 timeout, 뒤로 가기, 입력 누수, alpha 복구 |
| Focus | 현재 owner 내부 관련 root만 전경 유지, Dim 클릭 차단, 모달 중첩, return action/payload 복귀, 딤 중복 |
| Dialog | 한글·기호·개행, 스페이스·엔터·패널 클릭, 선택지, Skip, 화자 교대, 단일 초상화 호환 |
| Shake | 일반 hit 무연결, 치명타와 보스 충격 경쟁, clamp, 같은 키 쿨다운, 낮은 우선순위 거부, 모바일·감소 모션. 부트 fixture가 `WouldAccept`와 `IsBossPatternImpact`를 검사한다 |
| Monster Visual | RUID 실제 유형, `stand/move/hit/die`, 피격·사망 전환, 크기·정렬, 전투 규칙 불변 |
| Power Feedback | 증가·감소·0은 `ConsumePendingDelta` 토스트 경로, 다중 원인, 서버 실패·버전 충돌·Load 실패·디코드 실패·Bridge 없음의 반환값과 Pending 삭제, stale fresh-load 폐기, pending generation 교체, 소대 합산. 부트 fixture가 이 게이트를 검사한다 |
| Telemetry | 미승인 시 런타임 파일·호출 지점 0개 확인. 승인 후 별도 구현에서 schemaVersion·allowlist·redaction·sampling 검증 |

## 8.4 사용자 체감 승인 항목

자동 검증만으로 확정하지 않고 실제 플레이 후 사용자가 승인해야 한다.

- [ ] 팝업 시작 크기 1.06~1.08이 과장되지 않았는가
- [ ] 화자·청자 크기 차이와 어두운 색이 충분히 명확한가
- [ ] 딤 투명도가 전경 집중과 배경 맥락 보존 사이에서 적절한가
- [ ] 페이드 시간이 조작을 느리게 만들지 않는가
- [ ] 카메라 흔들림이 피로하거나 멀미를 유발하지 않는가
- [ ] 버튼 모션 적용 빈도가 지나치지 않은가

---

## 9. 권장 기본값과 조정 게이트

| 항목 | 첫 구현 권장값 | 최종 확정 방식 |
|---|---|---|
| 화면 진입 `SCREEN_ENTER` | 현재 1.06 → 1.00, 220ms | 현행값을 baseline으로 PC·모바일 비교 |
| 소형 UI `POP_IN` | 현재 0.92 → 1.00, 180ms | 배지·보상 칩별 opt-in 확인 |
| 버튼 `PRESS` | 현재 0.94 → 1.00, 110ms | target-scale 전용 보완 후 고빈도 버튼 제외 |
| 화자/청자 스케일 | 1.00 / 0.95 | 두 초상화 레이아웃별 승인 |
| 청자 tint | `#5C5C5C` 후보, alpha 0.80 | 캐릭터 이미지 명도별 조정 |
| 화자 교대 | 160ms ease-out | 연속 대사에서 피로도 확인 |
| 화면 딤 | alpha 0.50~0.60 후보 | 화면별 Focus Policy로 조정 |
| 전체 화면 페이드 | 현재 out 160ms / in 180ms / quick 80ms | `UITransitionRouteData` preset과 로딩 모드별 회귀 확인 |
| 흔들림 | 데이터 키별 소수 값, 합산 금지 | 전투 수직 슬라이스 플레이테스트 |
| 감소된 모션 | overshoot·shake 제거, fade 최소화 | 접근성 설정으로 즉시 적용 |

숫자는 구현 시작점이며 기획 의도를 바꾸지 않는 범위의 튜닝 값이다. 큰 방향을 바꾸는 경우에는 별도 확인을 받는다.

---

## 10. 구현 시 문서 최신화 대상

이 계획의 구현 식별자가 바뀌면 아래 문서를 검색하고 현재 코드와 충돌하는 서술만 최신화한다. 본 절의 목록은 검색 대상이다.

- `Docs/GameDesignDocument.md`
- `Docs/GDD_Appendices/*.md`
- `Docs/Architecture_Guide.md`
- `Docs/StateMachine_Matrix.md`
- 데이터 폴더의 `DATA_EDIT_HERE.md`
- 데이터 폴더의 `ASSET_EDIT_HERE.md`
- `Docs/Operations/Runtime_UI_Verification.md`는 새 Navigate 액션 또는 검증 경로가 실제로 추가된 경우에만 갱신한다.

`Archive/`와 `.ai-bridge/`는 과거 기록이므로 수정하지 않는다.

---

## 11. 전체 완료 체크리스트

- [x] Phase 0 현재 코드·UI·데이터 소유권 감사 완료
- [x] 전체 Navigate Transition과 `SCREEN_ENTER/POP_IN/PRESS` 1차 Motion 구현 완료
- [x] Motion의 transform/alpha target 분리·position/tint/input 원복·root resolver 통합 완료
- [x] Focus 기반과 감소 모션 설정 UI·별도 `displaySettings` 저장 완료
- [x] Soul Hero 일반·치명타 대미지 숫자 Sprite 20개와 이동·축소·페이드 연출 이식 완료
- [x] 선정된 버튼·팝업·소형 UI의 opt-in Motion 적용 완료
- [x] 대화 2인 연출 모듈과 입력 확장 완료. 현재 콘텐츠 연결은 의도적으로 비활성
- [x] 화면 흔들림과 기존 감소 모션 게이트 연동 완료
- [x] 현재 몬스터 61행 감사와 필요한 0~5종 수직 슬라이스 완료
- [x] 전투력 증감·원인 토스트 완료
- [x] 행동 분석 저장소 게이트 판정 완료
- [x] 구현 시작 시점 UI 정본의 의미 바인딩 재검증 완료
- [ ] PC·모바일·접근성 테스트 완료
- [x] Maker build/play/normal log 검증 완료
- [x] 구현 영향 문서 최신화 완료
- [x] 미참조 Wood Reference UI 보존 확인
- [ ] 사용자 체감 승인 완료

---

## 12. 최종 수용 기준

이 계획은 다음 상태가 되었을 때 완료로 판정한다.

1. UI 모션이 눈에 띄되 조작을 지연시키거나 반복 피로를 만들지 않는다.
2. 현재 단일 초상화 대화에서 한글자 출력과 즉시 완성이 모든 입력 경로에서 일관된다. 2인 모듈을 opt-in한 콘텐츠에서는 화자와 청자가 즉시 구분된다.
3. 전경 UI가 열렸을 때 관련 정보만 선명하고 나머지는 입력까지 안전하게 차단된다.
4. 화면 흔들림은 전투 의미를 강화하지만 중첩·멀미·모바일 피로를 만들지 않는다.
5. 전투력 변화가 서버 권위 값과 원인까지 정확히 설명된다.
6. 몬스터 애니메이션 확장이 전투 규칙과 AI를 바꾸지 않는다.
7. 행동 분석은 저장소·정책 승인 전에는 런타임 호출 포트와 이벤트 카탈로그 자체를 만들지 않는다.
8. 기존 Navigate/Overlay/Toast/Notice/Dialog 소유권과 현재 ChuChu·Auto Battler·Notice 기반을 재사용한다.
9. 구현 시작 시점 UI 정본을 보존하면서 대규모 수동 충돌 해결 없이 의미 바인딩을 복구할 수 있다.
10. 사용하지 않는 Wood Reference UI는 삭제되지 않는다.

---

## 13. 개정 기록

### 2026-08-26 — 현재 코드 기준 재감사

- ChuChu·Notice 문서 경로를 `Archive/`로 교정하고 Auto Battler를 구현 완료 기반으로 반영했다.
- 구현 완료된 39-route Transition과 1차 Motion 프리셋을 신규 구축 범위에서 제외했다.
- Motion의 implicit parent CanvasGroup alpha 변경, 중복 화면 root 경로표, 감소 모션의 UI·저장 부재를 선행 보완 작업으로 추가했다.
- Focus는 현재 `OpenExclusive()` 계약과 충돌하지 않도록 current-owner 내부 딤으로 축소하고 범용 previous-owner 재활성화를 제외했다.
- 전투력 피드백을 mutation 응답 확장 방식에서 현행 `clientActionId + fresh server snapshot` 상관 방식으로 변경했다.
- 몬스터 도입을 “3~5종 무조건 추가”에서 현재 61행 감사 후 필요한 0~5종 교체·추가로 변경했다.

### 2026-08-26 — 구현 후 레거시 문서 동기화

- Focus·Shake·2인 대화 연출 모듈·감소 모션 저장·전투력 토스트를 당시 코드 정본으로 문서에 반영했다. 현재 콘텐츠의 2인 참여자 연결 여부는 아래 opt-in 변경 이력을 따른다. `Archive/`는 수정하지 않았다.
- 미승인 Telemetry는 no-op 런타임 코드조차 만들지 않는 문서 게이트로 정리했다.

### 2026-08-26 — 흔들림·전투력 게이트 수정

- 카메라 흔들림은 같은 키 쿨다운과 활성 키보다 낮은 우선순위를 거부한다. `bossImpact`는 보스 비기본 스킬만이며 보스 치명타는 `HIT_BOSS`를 유지한다.
- 전투력 토스트는 pending generation을 교체하고 mutation 실패·Load 실패·디코드 실패·Bridge 없음을 지우며, 빈 scope는 출정 소대만 합산한다. 원인 locale 6개는 리터럴 키로 조회한다.
- 초상화·로컬 흔들림은 `UIPresentationWidgetMotionLogic`으로 분리했다. `SoulHeroAdoptionFixtureLogic`은 `TestingFixtureRunnerLogic` 부트에서 자동 실행한다.

### 2026-08-26 — 2인 대화 연출 opt-in 모듈화

- `DialogParticipantData`의 `INTRO` LEFT·RIGHT 템플릿 행을 모두 비활성화하여 현재 콘텐츠는 단일 초상화 fallback을 사용한다.
- 좌·우가 모두 활성인 완전한 쌍만 2인 연출 모듈로 허용한다. 한쪽만 활성인 데이터는 `PARTICIPANT_PAIR_REQUIRED`로 거부하고, 클라이언트도 완전한 LEFT+RIGHT payload가 아니면 단일 초상화로 fail-closed한다.
- 대화 화면을 열거나 세션을 초기화할 때 참여자 슬롯을 먼저 숨겨 이전 2인 대화 포즈가 다음 단일 대화의 서버 응답 대기 중 노출되지 않게 했다.

### 2026-08-26 — 구현·Maker 검증

- Focus Presenter는 `ApplyOwner(screen, rootPath)`만 받고 `UIScreenStateLogic` resolver를 다시 호출하지 않는다.
- `DialogScriptData.speakerSlot`을 기존 열 뒤에 두어 Maker 위치 매핑이 `choiceJson`을 깨지 않게 고쳤다. 고립 Play에서 대화 카탈로그가 `CATALOGS_READY`로 기동하고 `OPEN_DIALOG`/`OPEN_RULE_CODEX`에서 `DE-FOCUS OWNER_DIM`이 남는다.
- Wood Reference UI 5파일은 삭제·의존 없이 유지한다. 사용자 체감 승인과 PC/모바일 실기 승인은 이 문서 8.4에 남긴다.
