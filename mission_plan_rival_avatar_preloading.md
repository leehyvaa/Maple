# Mission: 다른 탐험대(Rival) 전투 시 캐릭터 외형(Avatar) 사전 로딩 및 렌더링 지연/누락 해결 계획서 작성

## 1. Original Task (유저 요청)
"다른 탐험대랑 싸울때 다른 탐험대의 캐릭터가 전투 도중 늦게 로딩되거나 둘만 로딩되고 하나는 안보이는채로 싸우는 경우가 있어, 이거 미리 로딩해두고 바로 렌더링 하는 방법을 찾아봐"

## 2. Root Cause Analysis & Evidence Boundary (코드베이스 분석)
DevSpace를 통해 프로젝트의 다음 파일들을 상세히 분석하고 계획을 수립하세요:

### 2.1 현재 증상의 근본 원인 (Root Cause)
1. **개별 비동기 프리로드 (`ExpeditionReplaySpawnPresenterLogic.mlua`)**:
   - 전투 리플레이 시작 시 `spawn` 큐가 디스패치되면서 `ConfigureRivalAvatarSpawn`이 각 유닛(M01, M02, M03)마다 개별적으로 `_AvatarAppearanceUILogic:PreloadAppearance(appearance, callback)`을 호출함.
   - 각 아바타는 비동기 프리로드가 완료되기 전까지 `avatar.Enable = false` 상태로 유지되며, 리플레이 시간(Tick)은 이미 흘러가서 전투 애니메이션과 데미지 계산이 진행됨.
   - 캐시 히트 여부나 에셋 다운로드 속도 차이로 인해 1~2명만 먼저 렌더링되고, 늦게 끝난 캐릭터는 전투 도중에 불쑥 나타나거나(팝인 현상), 콜백이 지연되면 투명한 상태로 데미지를 주고받는 버그가 발생함.
2. **리플레이 재생 시작 게이트(Readiness Gate)의 부재**:
   - `CombatReplayDirectorLogic.mlua` / `ExpeditionCombatIntroPresenterLogic.mlua` / `ExpeditionCombatSessionOrchestratorLogic.mlua`에서 모든 유닛(아군 3명 + 라이벌 최대 4명)의 아바타 에셋이 완전히 준비되었는지 확인(All-Ready Gate)하지 않고 즉시 전투 인트로 및 큐 재생을 시작함.
3. **탐험/조우 단계에서의 사전 프리로드(Pre-warming) 누락**:
   - 맵 이동 시 같은 노드에 라이벌 소대가 있을 때 조우 팝업("다른 탐험 소대와 조우")이 뜨거나, 전투 페이로드가 클라이언트에 도달했을 때, 미리 라이벌의 `appearance` RUID들을 일괄 프리로드(`PreloadAppearances`)해두지 않아 전투 씬 진입 시점에야 비동기 로딩을 시작함.

### 2.2 관련 핵심 파일 목록
- **리플레이 스폰 및 외형 적용**:
  - `RootDesk/MyDesk/Replay/Presentation/ExpeditionReplaySpawnPresenterLogic.mlua` (`ConfigureRivalAvatarSpawn`, `ConfigurePartyAvatarSpawn`, `PrepareUnitAppearanceState`, `MarkUnitAppearanceReady`)
  - `RootDesk/MyDesk/Character/UI/AvatarAppearanceUILogic.mlua` (`PreloadAppearances`, `PreloadAppearance`, `Apply`, `CachedRuids`, `SessionGeneration`)
- **리플레이 오케스트레이션 및 인트로 연출**:
  - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua` (`StartCombatReplay`, `ReleaseCombatPresentation`, `ClearReplayAvatarState`)
  - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatIntroPresenterLogic.mlua` (`BeginCombatIntro`, `BeginRivalEntries`)
  - `RootDesk/MyDesk/Replay/CombatReplayDirectorLogic.mlua` (리플레이 틱 진행, 재생 시작/일시정지/재개)
- **탐험 단계 및 조우 연출**:
  - `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua` (노드/라이벌 마커 외형 적용)
  - `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationActivityPresenterLogic.mlua` (`ApplyAppearancesToActors`)
  - `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua` (조우 팝업 및 전투 개시 명령)
  - `RootDesk/MyDesk/Replay/ExpeditionReplayUnitViewLogic.mlua` (유닛 엔티티 참조 및 가시성)

## 3. Cognitive Profile & Requirements for the Plan
본 계획서는 바로 코드로 구현할 수 있도록 구체적이고 완결성 있게 작성되어야 합니다. 다음 항목들을 명확히 설계하세요:

1. **2단계 사전 로딩(Pre-warming & Pre-loading) 파이프라인 설계**:
   - **1단계 (탐험/조우 진입 시점)**: 라이벌 소대와 마주치거나 조우 결정 창(Encounter Popup)이 뜰 때 라이벌 소대원 전체의 외형 RUID 목록을 추출하여 백그라운드 프리로드하는 메커니즘.
   - **2단계 (전투 씬 초기화 시점)**: 전투 리플레이 데이터(`combat` payload / spawn cues)를 수신했을 때, 리플레이 시작 전 아군 + 라이벌 전체의 외형을 `_AvatarAppearanceUILogic:PreloadAppearances`로 일괄(Batch) 로딩하는 메커니즘.

2. **전투 리플레이 원자적 시작 게이트 (Atomic Replay Readiness Gate)**:
   - 모든 유닛(아군 3명 + 라이벌 전원)의 아바타 리소스 로딩이 완료되고 `_AvatarAppearanceUILogic:Apply`가 완료될 때까지 리플레이 틱 진행을 홀드(대기)하고, 모든 준비가 끝난 프레임에 동시에 표시(`Enable = true` 및 Intro Walk-in)하는 구조.
   - 네트워크 지연이나 에셋 누락 시 무한 대기를 방지하기 위한 타임아웃(예: 1.5초~2초 폴백) 및 누락 에셋 방어 처리.

3. **Session Generation & 비동기 취소(Stale Guard) 정밀화**:
   - 화면 전환, 원정 포기, 재진입 등 세션이 변경되었을 때 이전 프리로드 콜백이 엉뚱한 아바타에 적용되지 않도록 하는 `SessionGeneration` / `replayGeneration` 검증 로직.

4. **수정 및 추가할 파일 목록과 단계별 구현 가이드**:
   - 수정할 파일, 메서드, 데이터 흐름, 자체 검증(Verification) 체크리스트를 누락 없이 구체적으로 작성.
