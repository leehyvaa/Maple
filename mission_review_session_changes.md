# Mission: 이번 세션 전체 구현 및 문서 최신화 내용에 대한 종합 아키텍처·코드 무결성 리뷰

## 1. Context & Scope of Review
DevSpace를 통해 프로젝트의 실제 작업 트리와 이번 세션에서 수정한 코드 및 문서 전체를 심층 분석하고, 잠재적 버그, 레이스 컨디션, 아키텍처 위반 여부를 검토하여 발견된 문제점에 대한 구체적인 수정 방안을 제시하세요.

### 이번 세션에서 구현 및 수정된 4가지 핵심 영역
1. **강화 보스(Empowered Boss) 및 5개 던전 테마별 채집 이벤트/재료 시스템**:
   - `master/events.json` (5종 테마 채집 이벤트 및 `evt_treasure_key_cache` 등록)
   - `tools/msw/builders/lib/event_effect_ops.cjs` (`EMPOWER_BOSS` canonical op 추가)
   - `RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv` (테마 채집 재료 5종 등록)
   - `RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv` (14종 강화 보스 수치 규칙)
   - `RootDesk/MyDesk/Data/Catalogs/EventData.csv`, `EventChoiceData.csv`, `EventEffectData.csv`, `EventPoolData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`, `ContentLocaleKeys.csv`
   - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationBossDomainLogic.mlua` (`EmpowerMainBoss`: 최대 HP 1.5배 및 기존 잔여 체력 비례 스케일링, `empoweredBossDefeated` 기록 및 부록 12 보상 배율 적용)
   - `RootDesk/MyDesk/Exploration/Domain/DungeonEventLogic.mlua` (`EMPOWER_BOSS` Op 처리, 보스 생존·미강화 원샷 필터링)
   - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationActivityDomainLogic.mlua` (`BroadcastWorldNotification`, 2지선다 YES/GATHER/NO/PASS 분기 처리)
   - `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationActivityPresenterLogic.mlua` (`promptLocaleKey`, `isBinaryPrompt` 지원)
   - `tools/msw/builders/build_manual_exploration_ui.cjs`, `ui/ManualExplorationUI.ui`, `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua` (`PassButton` 추가, 2지선다 버튼 레이아웃 동적 전환 및 핸들러 바인딩)

2. **라이벌(Rival) 아바타 사전 로딩 & 렌더링 지연/누락 방지 (2단계 사전 로딩 & 원자적 렌더링 게이트)**:
   - `RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv` & `RootDesk/MyDesk/Expedition/Presentation/Catalog/ExpeditionPresentationRuleCatalogLogic.mlua` (`REPLAY_AVATAR_PRELOAD_TIMEOUT_SECONDS` = 1.8s)
   - `RootDesk/MyDesk/Character/UI/AvatarAppearanceUILogic.mlua` (`PreloadAppearancesDetailed` 상세 결과 콜백)
   - `RootDesk/MyDesk/Exploration/UI/ManualExplorationEncounterScenePresenterLogic.mlua` (1차 프리워밍: `RenderSquadEncounter`에서 `dto.encounter.memberAppearances` 전체 사전 로드)
   - `RootDesk/MyDesk/Replay/CombatReplayDirectorLogic.mlua` (`StartReplay`는 `BEGIN`만 발행 후 대기, `ContinueStartupAfterReady()`로 initial spawn drain 및 `INTRO` 분리)
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua` (2차 배치 프리로드 및 `AvatarGateResolved` 게이트, 1.8초 폴백 타임아웃)
   - `RootDesk/MyDesk/Replay/Presentation/ExpeditionReplaySpawnPresenterLogic.mlua` (개별 비동기 프리로드 제거 -> 동기 `Apply`로 전환, 개별 `avatar.Enable` 제거)
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatIntroPresenterLogic.mlua` (M01~M04 전체 동적 인트로 지원 및 매복 reveal 타이머 stale guard)

3. **전역 및 탐험 팝업 알림 큐(FIFO Queue) 시스템**:
   - `RootDesk/MyDesk/Shared/UIShell/NoticePopupLogic.mlua` (FIFO 큐, `NoticeQueue`, `CurrentNotice`, `IsShowing`, `IsTransitioning`, `MaxQueueSize=10`, 2단계 Semantic/Burst 중복 제거, 0.08초 알파 갭 전환 연출, single/two-button 지원, `ResetSession`)
   - `RootDesk/MyDesk/Shared/UIShell/UIScreenCoordinatorLogic.mlua` (`ResetConflictingUiSession(nextAction)`)
   - `RootDesk/MyDesk/Shared/UIShell/UIScreenSessionResetLogic.mlua` (`ResetCurrent(nextAction)` -> `_NoticePopupLogic:ResetSession(nextAction)`)
   - `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua` (`SupportPresentClosureWarningPopup`, `SupportPresentCollapseActivePopup`, `SupportPresentEarthquakePopup`에 `ShowNotice` + semantic `dedupKey`)
   - `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphRequestPresenterLogic.mlua` (`MANUAL_DUNGEON_TIMEOUT`에 `ShowNotice` + `resetPolicy = "KEEP_ONCE"`)

4. **기획 및 아키텍처 문서 최신화**:
   - `Docs/Architecture_Guide.md`
   - `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`
   - `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`
   - `Docs/GDD_Appendices/14_Monster_Event_Master_Data.md`
   - `Docs/GDD_Appendices/12_Progression_Economy_Master_Data.md`
   - `Docs/StateMachine_Matrix.md`

## 2. Review Instructions & Focus
다음 관점에서 정밀하게 검토해 주세요:
1. **아키텍처 및 경계 원칙 정합성**:
   - 단방향 흐름 준수 여부 (UI -> Application -> Domain -> Catalog).
   - `@ExecSpace("ClientOnly")` 및 `@ExecSpace("ServerOnly")` 분리의 정확성.
2. **비동기 타이머 / 상태 머신 동시성 안전성**:
   - 비동기 콜백 도중 세션 변경 시 stale callback 방어 (`SessionGeneration`, `replayGeneration`).
   - 팝업 큐 소비 도중 빠른 연타(Double-click), 콜백 내 재진입(Re-entrancy) 시 큐 상태 머신 고착 방지 여부.
   - 아바타 프리로드 타임아웃과 정상 로딩 완료 콜백 간의 원자적 단일 해결(`AvatarGateResolved`) 보장 여부.
3. **엣지 케이스 및 복구 경로**:
   - 보스 강화 시 이미 데미지를 입은 상태에서의 체력 비례 스케일링 계산 정확성.
   - 타임아웃 알림의 `KEEP_ONCE`와 일반 알림의 `DROP` 정책 작동의 정확성.
4. **발견된 문제점 및 개선점**:
   - 개선이 필요한 부분이 있다면 대상 파일, 원인, 수정 코드를 명확하고 구체적으로 제시해 주세요.
