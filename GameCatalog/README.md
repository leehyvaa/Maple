# 게임 카탈로그

아이템 탭의 메소(`gold`)와 원정대 토큰은 각각 본부·상점 상단 재화 패널의 기존 아이콘을 사용합니다. `GrowthItemCatalogData`의 EXACT 행이 표시명/아이콘을 소유하며, 기존 그룹 D3vBO 업로드 PNG 원본을 `Assets/UI/ItemIcons/manifest.json`에서 연결하여 공개 검색 CDN에 없는 이미지도 캐시에서 표시합니다. 기본 재화의 사용자 표시명은 메소입니다.

프로젝트 루트의 `GameCatalog.cmd`를 더블클릭하면 현재 게임 데이터(CSV)로 HTML을 다시 만든 뒤 브라우저로 엽니다. CSV를 고친 뒤 다시 실행하면 바로 반영됩니다. `index.html`을 직접 열면 마지막으로 생성한 시점의 데이터가 보이며, 화면 오른쪽 위에 기준 시각이 표시됩니다.

| 탭 | 내용 | 원본 |
|---|---|---|
| 이벤트 | 기존 이벤트 일러스트 검토 화면(검토 메모·비교·내보내기 포함). 카드 그림은 인게임에 실제 연결된 그림을 따라가며 연결 상태를 배지로 표시 | `EventData`·`EventChoiceData`·Locale, 제단 규칙, 그림 연결은 `PresentationAssetData`의 `EVENT.<이벤트ID>.ILLUSTRATION`과 `ui/ManualExplorationUI.ui`의 `AltarPanel/Illustration` |
| 장비 | 무기·방어구·장신구를 장비 레벨별로 표시. 아이콘·능력치·옵션, 슬롯·레벨 공통 전투력과 실제 무기 사거리 | `EquipmentCatalogData`·`EquipmentVisualData`·`SkillPowerScoreData`·`WeaponReachRuleData` |
| 아이템 | 장비를 뺀 모든 아이템(재화·마나석·광석·채집물·던전 정수·스킬 성장 재료·스킬석·마법 각인·이용권, 탐험 중 한정 열쇠)을 종류별로 표시. 게임과 같은 이름·설명·아이콘, 게임에서 표시되는 경로, 아이템 ID를 참조하는 데이터 테이블. 획득·사용이 끝난 레거시 ID는 기본으로 숨김 | `ResourceLedgerData`(저장 가능한 전체 목록)·`GrowthItemCatalogData`·`PresentationAssetData`·Locale, 탐험 자원 표시 규칙은 `ManualExplorationPresentationCatalogLogic.GetRecoveredResourcePresentation` |
| 던전 지도 | 던전을 고르면 수동 탐험 지도처럼 반복 지형 배경 위에 노드와 통로를 그린다(출발점·보스·히든 보스 자리는 고정, 나머지 역할은 탐험마다 섞이므로 회색, "작성 기준 역할로 칠하기"로 데이터의 기본 자리 표시, 인게임 지도 창 크기 점선). 기본 목록은 출정 가능한 통합 던전 15개(73노드 원형, 노드 테두리로 안쪽·경계·바깥 구역과 각 구역의 원본 던전, 구역 경계 점선 원)이고 "출정 중지된 원본 던전 보기"로 구 던전 20개를 본다. 통합 던전 배경은 게임과 같이 테마 하급 그림을 쓴다. 배경 원본은 공개 CDN에 없어 로컬 `SourceAssets/MapBackdropTopDownAB_20260929/GameSelectedTerrain_20261001/manifest.json`의 PNG를 캐시에 복사한다 | `DungeonCatalogData`·`DungeonGraphData`·`DungeonGraphNodeData`·`DungeonNodeData`·`DungeonEdgeData`·`PresentationAssetData`(`MAP_REPEAT_BACKDROP`/`MAP_BACKDROP`) — `lib/dungeon-maps.mjs` |
| 던전 | 20개 던전의 라이벌 목표 전투력과 일반·정예·보스·히든·차원 보스·차원 침략자. 몬스터 이미지·능력치·드롭(아이콘)·보유 스킬(아이콘). 아래쪽에 어느 풀에도 배정되지 않은 예비 몬스터 | `DungeonCatalogData`·`Dungeon*PoolData`·`MonsterFullData`·`MonsterVisualData`·`MonsterDropData`·`MonsterSkillData`·`GrowthItemCatalogData`·`SnapshotMatchRuleData`·`SettlementRuleData`, 보정 규칙 표 |
| 스킬 | 고유 스킬(계열별 5단계)과 몬스터 스킬을 등급별로 표시. 아이콘·이름·설명·스킬석 드롭 | `UniqueSkillEvolutionData`·`MonsterSkillData` |
| 상점 | 게임 탭 순서(패키지·차원 상점·원정대 보급소·차원 결정 충전)대로 상품 표시. 이름·설명·지급 문구는 게임과 같은 로케일 키, 가격, 첫 구매 2배·월정액 혜택·보유 한도, 아이콘 연결 상태, 판매 안 하는 상품 | `ShopProductData`·`EntitlementProductData`·`CommerceRuleData`·`GrowthItemCatalogData`·`PresentationAssetData`·Locale, 규칙은 `MonetizationCatalogLogic`·`ShopUILogic` |
| 일일임무 | 활동 점수 보상 4단계, 일일임무(+점수), 같은 탭의 기타 퀘스트. 초기화 시각(KST), 하루 최대 점수 | `ObjectiveDefinitionData`·Locale, 규칙은 `ObjectiveCatalogLogic`·`QuestAchievementUILogic`·`UtcSchedulePolicyLogic` |
| 업적 | 계열별(레벨·클리어·영입·은퇴·승급·출석 등) 업적과 조건·보상·선택 보상·선행 조건 | `ObjectiveDefinitionData`·Locale |
| 경쟁 보상 | 챔피언스 리그(트랙별 단계·등수 → 보상 등급 → 메소·외형 토큰, 1위 칭호, 게임 화면이 실제로 보여 주는 문구), 연합전(개인 보상 = 총점 ÷ 제수, 연맹 해금·미션·출석, 경로 목표, 점수 규칙), 원정대 리그(경기 선택 상자·확률, 정규 시즌 순위 보상, 승점, 등급별 승격·강등, 진행권, 경기 점수 환산) | `ChampionsRewardData`·`ChampionsRewardTierData`·`ChampionsLeagueData`·`ChampionsRuleData`·`AllianceWarScoringData`·`AllianceRuleData`·`AllianceIdentityData`·`AllianceMissionData`·`LeagueTierData`·`LeagueRuleData`·`LeagueRewardChestData`·`LeagueSeasonRewardData`, 규칙은 `MonetizationCatalogLogic.LoadChampionsRewards`·`ChampionsLeagueCatalogLogic`·`HeadquartersChampionsPresenterLogic`·`AllianceWarDomainLogic`·`EndgameApplicationLogic.ClaimAllianceWar` |
| 사운드 | 화면별 배경음악(음악 상태 → 트랙·비중·볼륨, 그 상태로 가는 화면·이동 액션), 맵 기본 BGM, UI 효과음(화면 열기·클릭·알림·보상 연출)과 재생하는 코드 위치·UI 모션, 위젯 클릭음, 에셋 카탈로그 사운드. ▶ 버튼으로 바로 들을 수 있고 `게임 속 볼륨 비율로 듣기`를 켜면 게임 볼륨 배율대로 재생. 몬스터 공격·피격·사망 효과음은 몬스터 리소스에 딸린 소리라 제외 | `BGMTrackData`·`AudioCueData`·`UIMotionPresetData`·`PresentationAssetData`·`map/*.map`의 `SoundComponent`, 규칙은 `UIPresentationFeatureCatalogLogic.BuildBGMTracks`·`BGMStateLogic`·`AutoBattlerAdoptionCatalogLogic.BuildAudioCues`·`AudioCueLogic`·`UICompoundButtonStyleLogic` |

| BGM 후보 | 메인 화면·상점·던전별 음악 후보 35개(중복 제외 34곡). 곡명·사용 장소·원본 파일명·RUID 검색, 분류 선택, 재생·일시정지·정지·구간 이동·볼륨·반복 재생. 지역·버전 확인이 필요한 후보는 원래 주석을 표시 | `data/bgm-candidates.json` (제공 목록 기준 2026-10-02), `lib/bgm-candidates.mjs` |

- 필요 조건: Node.js 18 이상. 명령줄: `node GameCatalog/build.mjs [--open] [--offline]`
- 아이콘·몬스터 이미지·사운드는 MSW 공개 리소스 서버에서 `cache/`로 받아 둡니다. 인터넷이 되면 열 때마다 캐시 파일의 ETag·크기를 서버와 비교해(`cache/meta.json`) 같은 RUID로 다시 올린 이미지도 새로 받습니다. Maker에서 직접 가져온 이미지(`RootDesk/**/*.sprite`)는 `.sprite`에 기록된 버전으로 업로드 썸네일을 받고, 버전이 바뀌면 다시 받습니다. 인터넷이 없으면 캐시로 열고 최신 여부 확인만 건너뜁니다.
- 장비·던전·스킬 탭의 아이콘도 이벤트 탭처럼 인게임 연결 상태를 검사합니다. 게임 코드와 같은 규칙을 씁니다: 장비 `iconImageRuid = thumbnail://avatarItemRuid`, 몬스터 stand·move·hit·die RUID, 몬스터 스킬 아이콘 중복 금지, 드롭 아이템의 활성 `GrowthItemCatalogData` EXACT→가장 긴 PREFIX→FALLBACK 해석. 구형 각인 주문서 ID는 `engraving_scroll_chaos`로 해석하고, 스킬석은 `UI.SKILL_STONE.<grade>` 배경과 가르치는 스킬 아이콘을 조합합니다. RUID 없음·형식 오류·계약 위반·아이콘 중복·카탈로그 미등록(기본 아이콘)·이미지 로드 실패는 빨간 테두리와 배지로 표시하고, 탭 이름에 ⚠ 개수를 붙입니다. 각 탭의 `인게임 연결 문제만` 체크로 모아 봅니다.
- 상점·일일임무·업적 탭은 게임 화면 코드가 실제로 읽는 문구 키와 아이콘 규칙으로 표시합니다. 로케일에 없는 문구는 게임처럼 키 문자열 그대로(빨간색) 보여 주고, 게임이 카탈로그 전체를 거부하는 데이터 오류(원장에 없는 지급 아이템, 활동 점수 범위, 없는 선행 목표 등)는 경고로 올립니다. 판매 안 함·비활성 행은 게임에 보이지 않으므로 기본으로 숨깁니다.
- 새 효과 op·누락 문구처럼 해석하지 못한 데이터는 생성을 멈추지 않고 화면 상단 `데이터 경고`에 모읍니다.
- 경쟁 보상 탭은 게임 코드의 보상 규칙을 그대로 따라 계산합니다. 챔피언스 보상 재화가 게임이 거부하는 종류(원정대 토큰 등)이거나 등급별 보상 행이 빠지면, 연합전 지급 방식이 코드와 달라지면, 리그 등급 연결이 끊기면 경고로 올립니다. 원정대 리그는 일반 탐험 정산 외에 경기 선택 상자(`LeagueRewardChestData`, 활성 가중치별 확률)와 정규 시즌 순위 보상(`LeagueSeasonRewardData`)을 표시합니다. 첫 승급·다이아 우승 보상은 업적 탭을 참고합니다. 정상 리그 지급을 오류로 경고하지 않으며 보상 데이터와 지급 경로의 불일치는 계속 검사합니다.
- 이벤트 그림은 게임이 쓰는 RUID를 먼저 읽고, `assets/events/prompts.json`에서 같은 `ruid`로 등록된 PNG를 고해상도로 보여 줍니다. 연결이 없거나(미연결), 다른 이벤트 그림이 연결됐거나(불일치), 로컬 원본이 없는 RUID면 카드가 빨갛게 표시되고 이벤트 탭에 ⚠ 개수가 붙습니다. 새 그림을 업로드하면 `prompts.json`의 해당 항목 `ruid`도 함께 바꿉니다. PNG 픽셀이 실제 업로드본과 같은지는 비교하지 않습니다.
- 아이템 탭은 `GrowthItemCatalogData`에 없는 아이템이 드롭·보상·상점 화면에서 기본(FALLBACK) 아이콘·이름으로 보이는 경우와 로케일에 없는 이름 문구를 문제로 표시합니다.
- `BGM 후보`는 적용 전 미리듣기 목록입니다. RUID가 없는 6개 항목은 제외하고, 같은 RUID를 서로 다른 장소에서 쓰는 후보는 목록에 각각 남깁니다. 플레이어는 기존 사운드 탭과 하나를 공유하며, 탭을 바꾸면 재생을 멈춥니다. 후보 선택은 인게임 `BGMTrackData.csv`나 저장 데이터를 수정하지 않습니다. `GameCatalog/index.html#bgm-candidates`로 바로 열 수 있습니다.
- 사운드 파일은 아이콘과 같은 공개 리소스 서버에서 `cache/<RUID>.ogg`로 받아 두고 같은 방식으로 최신 여부를 확인합니다. 캐시에 없는 아이콘·사운드는 받기에 실패했더라도 실행할 때마다 다시 시도하므로 막 올린 리소스도 바로 보입니다. `cache/missing.json`은 마지막 실패만 기록해 오프라인 실행에서 받을 수 없는 항목을 표시하는 데 씁니다. 곡 길이·설명은 MSW 리소스 검색 API에서 받아 `cache/sound-meta.json`에 저장해 오프라인에서도 보여 줍니다. Ogg를 재생하는 브라우저(Chrome·Edge·Firefox)가 필요합니다. 게임이 BGM·효과음 카탈로그 전체를 거부하는 행 오류, 없는 효과음 키 재생, RUID 없는 동적 효과음을 `Play()`로 부르는 코드(소리 안 남)는 탭 상단 경고로 올립니다.
- 표시 수치는 작성된 데이터 값입니다. 던전별 정예 약화·히든/차원 보스 배율·테마 확률 보정은 카드의 안내 문구로 따로 보여 주며, 히든·차원 보스의 공통 등급 규칙은 계산하지 않습니다.
- 이 도구는 게임 데이터를 수정하지 않습니다. `index.html`·`events.html`·`cache/`는 생성물이라 Git에서 제외합니다.

- 그룹 `D3vBO`에 새로 등록한 아이템·상점 아이콘은 `Assets/UI/ItemIcons/manifest.json`의 RUID와 업로드 PNG 원본을 대조해 표시합니다. 차원결정 26번 선택본은 `SourceAssets/UI/Shop/DimensionCrystal/manifest.json`의 적용 원본을 사용합니다. 공개 검색 CDN에 등록되지 않은 그룹 에셋도 같은 원본을 캐시에 복사하며, 인게임 연결의 정본은 여전히 게임 CSV입니다.

폴더 구성: `build.mjs`(진입점), `lib/`(데이터 빌더), `templates/`(HTML 틀), `assets/events/`(이벤트 일러스트·프롬프트·아트 메모).

## 현재 게임 규칙을 따르는 표시

- 장비 전투력은 개별 `EquipmentCatalogData.powerScore`가 아니라 `SkillPowerScoreData`의 슬롯·레벨 공통 점수를 사용합니다(`SkillGrowthRuleCatalogLogic.GetEquipmentSlotLevelScore`). 사거리는 `WeaponReachRuleData`와 `reachMilliOverride`를 적용한 월드 단위로 표시합니다.
- 히든·차원 보스는 `bossSkillOrder`가 있는 현재 스킬 5개를 모든 던전 등급에서 지정 순서로 사용합니다. 스킬석 확률은 설명 문자열 대신 `SettlementRuleData.BOSS_TIER_SKILL_STONE_CHANCE_BP`로 계산합니다. 구형 등급 제한은 현재 순환 스킬에 적용하지 않습니다.
- 탐험 라이벌 목표는 던전 권장 전투력의 약함 90%·비슷함 100%·강함 110%입니다. 비슷함·강함 각 1팀의 다른 유저 소대 허용 오차는 `SnapshotMatchRuleData`를 따르며, 본인 계정은 제외합니다. 리그 AI 기준은 해당 등급 활성 던전의 평균 권장 전투력이고 시즌 동안 고정됩니다. 다이아는 등록 주력 3명을 가진 다른 다이아 유저를 우선합니다.
- 리그 진행권의 추가 충전 수량·횟수별 비용은 `TICKET_RECHARGE_AMOUNT`·`TICKET_RECHARGE_COST`·`TICKET_RECHARGE_COST_STEP`·`TICKET_RECHARGE_DAILY_LIMIT`을 읽습니다.
- 월드코인은 차원 결정 충전에 사용합니다. 스타터는 유료 차원 결정, 현재 월정액도 유료 차원 결정으로 구매합니다. 비활성 구형 월드코인 월정액은 영수증 호환용으로만 허용합니다(`MonetizationCatalogLogic.ValidateShopProductCurrency`).
- 이벤트 효과의 런타임 정본은 `EventChoiceData`의 효과 JSON입니다. `EventEffectData`는 별도 편집용 정규화 데이터로, 런타임을 대신하지 않습니다. 정예 드롭·피해·회복·면역·파밍 효과의 던전 틱 지속시간, 기습 전달, 일반 몬스터 기준 이벤트 스킬석 등급을 표시합니다. `promptLocaleKey`가 있는 이벤트는 첫 선택지와 게임이 생성하는 NO 선택지를 보여 주며 생명의 샘은 꽃 사건으로 분류하지 않습니다.
- 제단 비용·대기 틱과 버튼 미리보기는 `ExplorationNumericRuleData`를 함께 사용합니다. A+B 봉인 소환은 폐지된 호환 경로입니다. 실제 코드에 남은 문제 경고는 숨기지 않습니다.

회귀 검사: `node tools/msw/tests/ui/game_catalog_live_rules_regression.mjs`.

# 공용 상태 아이콘

스킬 탭에 `CombatStatusPresentationData`의 **공용 버프 · 디버프 아이콘** 16종을 그림별로 묶어 표시합니다. 각 카드는 공용 사용 여부·버프/디버프·사용 효과 목록·실제 게임 RUID를 제공합니다. 약화/피해량 감소, 취약/받는 피해량 증가는 각각 한 카드로 표시합니다. 기본 대체용 2종과 미사용 예비 그림은 일반 목록에서 숨깁니다. 공용 18종은 고유스킬의 공식 아이콘 화풍·테두리·배경·그림 크기를 참고해 개별 생성한 32×32 RGBA PNG입니다. 전용 생성 스킬 50종과 공용 18종 모두 큰 단일 사물/흰 인물·굵은 외곽선·단순 명암·최소 장식으로 내부 그림을 다시 제작했고 실제 32px로 검수합니다. 활성 원본 `Assets/UI/StatusIcons/manifest.json`을 사용하므로 그룹 이미지도 오프라인에서 표시됩니다.

스킬 전체 201종의 아이콘은 독립적인 정적 sprite입니다. 정상 공식 아이콘 151종은 유지하고 애니메이션 미리보기 50종은 `Assets/UI/SkillIcons/manifest.json`의 전용 D3vBO PNG로 교체했습니다. 해당 PNG도 오프라인 캐시에 그대로 복사합니다. 전체 스킬별 판정은 `Assets/UI/SkillIcons/audit.json`에 보관하며, 생성기 검증은 애니메이션 아이콘·크기 불일치·중복 RUID/PNG를 거부합니다.
