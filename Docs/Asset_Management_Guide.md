# 에셋·콘텐츠 카탈로그 유지보수 가이드

이 문서는 AI 도움 없이 스킬을 추가하고, 장비·아바타·몬스터 RUID를 교체하고, 던전 노드 지도를 수정하기 위한 작업 기준입니다.

런타임 데이터 위치는 `RootDesk/MyDesk/Data/Catalogs/`입니다. CSV 직접 소유 항목은 해당 CSV를 수정하고, 생성 대상은 `master/manifest.json`의 `generator-input`과 생성기를 먼저 확인해 원본과 출력을 함께 갱신합니다. `reference`로 선언된 master 문서는 런타임 원본이 아닙니다. `.userdataset`은 데이터셋 이름, UUID, 공개 범위를 보관하는 메타데이터이므로 단순 행 추가·수정 때는 건드리지 않습니다.

## 1. 먼저 기억할 네 가지 원칙

1. ID는 표시명이 아니라 영구 키입니다. 출시 후 `skillId`, `templateId`, `monsterId`, `dungeonId`, `graphId`, `nodeId`, `assetKey`를 바꾸지 않습니다.
2. RUID는 소문자 32자리 16진수입니다. `avatarItemRuid`, 효과, 애니메이션에는 순수 RUID를 넣고, 아이콘에만 `thumbnail://` 접두사를 사용합니다.
3. 게임 수치와 화면 에셋의 소유 파일을 구분합니다. 수치를 비주얼 파일에 복사하거나 RUID를 게임 규칙 파일에 넣지 않습니다.
4. CSV 편집 후에는 정적 감사, Maker Refresh, 빌드 로그, Play 로그 순서로 확인합니다.

## 2. 단일 진실 원천과 참조 관계

| 콘텐츠 | 게임 규칙의 원본 | 비주얼·클라이언트 원본 | 키와 FK |
|---|---|---|---|
| 성장·탐험 스킬 | `SkillCatalogData.csv`, 호환 별칭은 `SkillAliasData.csv` | `SkillPresentationData.csv`, `SkillVisualData.csv` | 표현·비주얼·별칭의 `skillId` → 카탈로그 `skillId` |
| 실시간 전투 스킬 | `CombatSkillData.csv`, `CombatEffectData.csv` | `PresentationAssetData.csv`의 logical/default 행 + `PresentationAssetVariantData.csv`의 PC/mobile RUID | 효과 트리 `skillId` → 전투 스킬 `skillId` |
| 장비 | `EquipmentCatalogData.csv`, `EquipmentAliasData.csv` | `EquipmentVisualData.csv` | `templateId` 1:1, 호환 `alias` → `templateId` |
| 몬스터 | `master/monsters.json` → 생성된 `MonsterFullData.csv` | `MonsterVisualData.csv` | `monsterId` 1:1, `localeKey` 일치 |
| 시작 캐릭터 외형 | `StarterRosterData.csv` | `AvatarVisualData.csv` | `scoutTemplateId` → `templateId` |
| 랜덤 캐릭터 외형 | `AvatarPartCategoryData.csv`, `AvatarPartPoolData.csv` | 각 풀 행의 `ruid` | `category` 1:N |
| 공통 UI·전투 연출·캐시 외형 | - | `PresentationAssetData.csv` + `PresentationAssetVariantData.csv` | `assetKey`/`logicalAssetKey` 1:1, `(category, ownerId, slot)` 유일 |
| 화면 상태별 BGM | - | `BGMTrackData.csv` | `trackId` PK, `stateKey`별 복수 후보 |
| 던전 | `generate_content_datasets.cjs` + 테마 규칙 → `DungeonCatalogData.csv` | 노드 지도는 아래 그래프 데이터셋과 `ui/ManualExplorationUI.ui` | `nodeMapId` → `graphId` |
| 플레이어 영속성 도메인 | `PersistenceDomainData.csv` | - | `domainKey` PK, `componentType` → 플레이어 저장 컴포넌트 |
| 연맹 규칙·임무·상점·아이덴티티·전쟁 | `AllianceRuleData.csv` 외 5개 연맹 데이터셋 | 아이덴티티 비주얼을 붙일 때는 `PresentationAssetData.csv` | 영구 `missionId`/`itemId`/`objectiveId`, 상점 grant key → `ResourceLedgerData`(store=WALLET) |

`SkillData.csv`와 `EquipmentData.csv`는 이전 ID와 로케일 호환성을 확인하기 위한 레거시 기준표입니다. 새 게임 규칙의 원본으로 사용하지 않습니다. 현재 런타임 규칙은 `SkillCatalogData.csv`와 `EquipmentCatalogData.csv`가 소유합니다. 장비의 대표 저장 호환 ID는 카탈로그의 `legacyAlias`이며, 이미 배포된 다른 ID는 `EquipmentAliasData.csv`에서 보존합니다.

연맹 콘텐츠도 같은 분리 원칙을 따릅니다. 인원 제한, 임무 점수, 상점 비용·지급, 아이덴티티 해금 조건, 전쟁 목표·점수는 `Alliance*.csv` 여섯 파일이 소유합니다. 엠블럼·회관 배경 같은 실제 RUID를 추가할 때는 규칙 행에 RUID를 섞지 말고 `PresentationAssetData.csv`에 안정 `assetKey`를 만들고 `ownerId`로 연맹 `itemId`를 연결한 뒤, 같은 키의 PC/mobile RUID를 `PresentationAssetVariantData.csv`에 등록합니다. 따라서 밸런스 변경은 연맹 데이터셋만, 그림 교체는 표현 에셋 데이터셋만 수정하면 됩니다.

`generate_content_datasets.cjs`는 `master/monsters.json`, `master/events.json`, `master/dungeon_monster_pools.json`을 입력으로 사용하고 던전·이벤트·함정·편성 CSV 등을 함께 생성합니다. 기본 실행은 검토 모드이며 적용은 지원되는 `--publish` 경로를 사용합니다. 변경 시 master/manifest의 해시와 생성 출력 일치를 검증합니다. 몬스터 비주얼은 `MonsterVisualData.csv`가 별도로 소유하므로 정의·비주얼·드롭·번역의 연결도 함께 확인합니다.

`WeaponSourceData`·`WeaponSourceVisualData`의 478종과 `SkillSourceData` 계열의 357종은 원본 자료 카탈로그입니다. 자료에 등록됐다는 이유로 출시 장비·장착 스킬이 되지 않습니다. 출시 검·스태프 20종의 `dropEnabled`, `rangeBonusCells`, `attackIntervalSec`는 `EquipmentCatalogData`가 소유하며 세부 기준은 부록 13을 따릅니다.

## 3. 가장 빠른 RUID 교체

### 공통 UI·전투 연출

`PresentationAssetData.csv`에서 대상 `assetKey`를 찾고, 실제 플랫폼 해석값은 같은 키의
`PresentationAssetVariantData.csv`에서 교체합니다.

- PC와 모바일을 함께 바꿀 때는 `pcRuid`와 `mobileRuid`를 함께 바꾸고, fallback 문서성을 위해 `PresentationAssetData.ruid`도 같은 기본값으로 동기화합니다.
- 모바일만 바꿀 때는 `mobileRuid`만 교체합니다.
- 단순 교체라면 `assetKey`/`logicalAssetKey`, `category`, `ownerId`, `slot`, `resourceType`, `rendererUsage`, `replaceScope`, `preloadGroup`은 유지합니다.
- 새 logical key는 두 CSV에 같은 키를 한 변경으로 추가합니다. Variant 행이 남아 있으면 base의 `ruid`만 바꿔도 런타임 결과가 바뀌지 않습니다.

허용되는 렌더러 계약은 다음과 같습니다.

| `resourceType` | `rendererUsage` | 용도 |
|---|---|---|
| `effect` | `SOUND_SERVICE` | 클릭음 등 사운드 효과 |
| `sprite` | `IMAGE_RUID` | 정적 UI 이미지 |
| `sprite` | `PARTICLE_SPRITE_RUID` | `UISpriteParticleComponent.SpriteRUID`에 넣는 파티클 텍스처 |
| `animationclip` | `IMAGE_RUID` | UI에서 재생하는 애니메이션 |
| `background` | `BACKGROUND_TEMPLATE` | 현재 맵 `BackgroundComponent:ChangeBackgroundByTemplateRUID()`에 적용하는 배경 template |
| `damage_skin` | `DATA_REF` | 데미지 스킨 데이터 참조 |
| `avataritem` | `AVATAR_CAPE` | 캐시 날개·등 장식 |

`assetKey`는 반드시 `CATEGORY.`로 시작해야 하며, 같은 `(category, ownerId, slot)` 조합을 두 번 등록할 수 없습니다.

두 sprite 계약은 대입 방식이 다릅니다. `IMAGE_RUID`은 `DataRef()`로 감싸 렌더러의 `ImageRUID`에 넣고,
`PARTICLE_SPRITE_RUID`은 순수 32자리 문자열을 `SpriteRUID`에 그대로 넣습니다. `SpriteRUID`의 타입은
`string`이므로 `DataRef()`로 감싸면 조용히 어긋납니다. 계약 열을 보고 어느 쪽인지 판단합니다.

### 파티클 텍스처는 `.ui`에 authored하지 않습니다

`UISpriteParticleComponent`는 엔티티가 **인스턴스화되는 동안** `SpriteRUID`를 해석합니다. 엔티티가
아직 enable되기도 전이라, `.ui`에 RUID를 박아 두면 월드가 스트리밍되는 중에 로드 요청이 나가고
클라이언트가 `RUID(...) is unavailable now`를 남깁니다. 그래서 `.ui`의 `SpriteRUID`는 빈 문자열,
`PlayOnEnable`은 `false`로 저작하고, 소유 presenter가 첫 재생 시점에 카탈로그에서 RUID를 받아
대입한 뒤 명시적으로 `Play()`를 부릅니다. 현재 이 방식을 쓰는 자산은 `UI.REWARD_SPARKLE`
(`ui/MotionOverlayGroup.ui`의 `/RewardBurst/Sparkle`, 소유자 `UIMotionOverlayPresenterLogic`)입니다.

새 파티클을 추가할 때도 같은 순서를 지킵니다 — RUID는 `PresentationAssetData.csv`에
`PARTICLE_SPRITE_RUID` 계약으로 등록하고, `.ui`에는 넣지 않습니다. 코드 상수로 박는 것도 금지입니다.

### 화면 타이밍·표시 개수

아바타 공개 대기, 자동탐험 poll/replay 간격, HQ toast 시간, 캐릭터 상세·랭킹·타임라인 표시 행 수처럼 화면에만 의미가 있는 값은 `UIPresentationRuleData.csv`에서 `ruleId`를 찾아 `value`만 수정합니다. `minValue`/`maxValue`, `integerOnly`, `enabled`는 검증 계약이므로 의미를 확인하지 않고 완화하지 않습니다. 시설 정찰 화면 전용 두 값은 `FacilityPresentationRuleData.csv`, 수동탐험 연출은 `ManualPresentationRuleData.csv`, 전투 리플레이 배치·연출은 `ExpeditionPresentationRuleData.csv`가 각각 소유합니다.

신규 live 자동 진행의 요청 간격·실패 복구는 위 완료 리플레이 설정과 별개입니다. 현재 `LiveAutoExplorationUILogic`의 다음 행동 요청은 응답 후 1.25초, 복구 조회는 2/4/8초 뒤 최대 3회이며 서버의 최소 행동 간격은 `LiveAutoExplorationApplicationLogic`의 1000ms입니다. 이 값은 현재 코드가 소유하므로 기존 poll/replay CSV 값을 바꿔도 변경되지 않습니다.

UI 모션의 재생 감각(진입·닫기·팝업·배너·스킬 카드·보상·화면 전환)은 `UIPresentationRuleData.csv`가 아니라 `UIMotionPresetData.csv`에서 해당 `presetId` 행의 `durationSeconds`·`delaySeconds`·`easeKind`·`from/to` 값을 고칩니다. `presetId`는 코드가 이름으로 참조하므로 교체하지 말고 행을 추가하고, `channels`·`easeKind`는 화이트리스트 밖 값을 쓰면 카탈로그 전체 로드가 거부됩니다. 공용 틱 간격과 배너·카드 유지 시간만 `UIPresentationRuleData.csv`의 `UI_MOTION_*` 행이 소유합니다. `UIMotionRunnerSupportLogic:Ease`의 곡선 계수는 조절값이 아니라 곡선 정의이므로 CSV로 열지 않습니다(`Docs/Hardcode_Tuning_Exceptions.md` 참조).

소대 인원, 입찰 증가율, 은퇴 가능 레벨, 미니게임 점수 상한은 서버 규칙입니다. 화면 값을 바꾸려는 목적으로 UI presentation 표에 같은 숫자를 추가하지 말고, 각각 `SquadRuleData.csv`, `MarketRuleData.csv`, `SkillSystemRuleData.csv`, `ExplorationNumericRuleData.csv`의 기존 행을 수정합니다. 서버 projector가 내려 주는 DTO가 모든 화면에 동일하게 반영합니다.

### 장비

`EquipmentVisualData.csv`에서 `templateId`를 찾아 다음 세 값을 함께 확인합니다.

장비 ID는 세 층으로 관리합니다.

- `templateId`: 영구 canonical ID입니다. 출시 후 이름을 바꾸거나 재사용하지 않습니다.
- `EquipmentCatalogData.csv`의 `legacyAlias`: 레거시 기준표 및 비주얼 데이터와 일치하는 대표 저장 호환 ID입니다. 현재 무기 `EQ_W_*`, 방어구 `EQ_A_*`, 액세서리 `EQ_X_*`를 사용합니다.
- `EquipmentAliasData.csv`의 `alias`: 이전 버전에서 이미 저장했을 수 있는 보조 호환 ID입니다. 현재 액세서리 `EQ_C_*`를 canonical `ac_*`에 연결합니다. `aliasKind=RECRUIT_GRANT`의 `recruit_melee`·`recruit_ranged`는 생성·신규 영입 무기 선택용이며 각각 Lv1 검 `wp_sword_1302000`·Lv1 나무 스태프 `wp_staff_1382000`를 가리킵니다.

별칭을 정리한다는 이유로 기존 행을 삭제하거나 다른 장비에 재사용하면 저장 데이터가 다른 아이템으로 해석될 수 있습니다. 새 호환 ID가 필요하면 `EquipmentAliasData.csv`에 행을 추가하고 `aliasKind`에 추가 이유를 기록합니다. 대표 ID를 조회하는 `LegacyAlias`는 항상 카탈로그의 `legacyAlias`만 반환하며, 보조 별칭은 입력 해석에만 사용됩니다.

- `avatarItemRuid`: 순수 32자리 avataritem RUID
- `avatarSlot`: 실제 avataritem 카테고리에 대응하는 대문자 슬롯
- `iconImageRuid`: 반드시 `thumbnail://` + `avatarItemRuid`

`EquipmentVisualData.csv`의 열은 `templateId,legacyAlias,avatarItemRuid,avatarSlot,iconImageRuid,rendererContract,equipmentLevel` 일곱 개뿐입니다. 과거에 있던 `attackMotionProfile` 열은 제거됐습니다 — 무기→기본공격 액션 매핑은 MSW가 소유하며 프로젝트 데이터가 중복해서 들지 않습니다.

허용 슬롯은 `BODY`, `CAP`, `CAPE`, `COAT`, `EAR_ACCESSORY`, `EYE_ACCESSORY`, `FACE_ACCESSORY`, `FACE`, `GLOVE`, `HAIR`, `LONGCOAT`, `ONE_HANDED_WEAPON`, `PANTS`, `SHOES`, `SUB_WEAPON`, `TWO_HANDED_WEAPON`입니다.

`rendererContract`의 의미는 다음과 같습니다.

- `EQUIP_AND_ICON`: 인벤토리 아이콘으로 표시하고, 장착한 대원의 아바타에도 그립니다. 무기는 반드시 이 계약입니다. 2026-10-21부터 방어구(`COAT`/`LONGCOAT`)·장신구(`EAR_ACCESSORY`)도 이 계약이며 대원 고유 외형의 해당 슬롯을 덮어씁니다(`AvatarEquipmentAppearanceLogic.ApplyEquipmentTemplates`: 방어구→장신구→무기 순). 해제하면 저장된 기본 외형이 다시 보입니다(2026-10-10~10-20에는 무기만 덮었습니다).
- `ICON_ONLY`: 아이콘만 사용하고 아바타 합성에서 제외합니다. 현재 이 계약을 쓰는 행은 없습니다.

RUID만 보고 슬롯을 추측하면 `[LEA-3005] InvalidArgument`가 발생할 수 있습니다. Maker의 아바타 아이템 정보에서 카테고리를 확인한 후 슬롯을 입력합니다. 한손·양손 무기, 상의+하의·한벌옷은 동시에 표시할 수 없습니다.

무기 외형의 단일 원본은 `EquipmentVisualData.csv`입니다. 게임플레이 무기와 표시 avataritem은 1:1입니다. MSW의 `MapleAvatarBodyActionState.Attack` 프리셋은 무기와 관계없이 `alert` 루프만 재생합니다(2026-10-03 Maker 실측: 맨손·한손검·완드·양손검·창·활 모두 `alert`, 무기를 반영하는 것은 Stand/Walk의 stand1·2/walk1·2뿐). 그래서 UI 아바타 기본 공격 `AvatarMotionPresenterLogic:PlayBasicAttack`은 장착 무기 코스튬을 `ResolveEquippedWeaponType`(무기 RUID → 템플릿 → `CombatSpatialCatalogLogic:ResolveWeaponType`)으로 분류하고 `GetWeaponAttackActions`의 스프라이트 액션을 `PlayCustomAction` → `ActionStateChangedEvent`(바디) Onetime으로 재생합니다. 무기→액션 표는 이 메서드 한 곳에만 있고 CSV에 별도 열을 두지 않습니다. `attackMotionProfile` 열과 `AvatarAttackActionResolverLogic`은 계속 쓰지 않습니다. 무기 스킬은 `PlaySkillAction`으로 같은 무기 동작을, 시전형(`heal`)은 카탈로그 자세를 씁니다. 역할 기반(`SCOUT→shoot1` 등) fallback도 쓰지 않습니다. 회귀 검사는 `node tools/msw/audit_avatar_motion_contract.cjs`입니다.

### 원본 무기·스킬 수집 자료의 사용 경계

`WeaponSourceData`·`WeaponSourceVisualData`, `SkillSourceData`·`SkillSourceVisualData`·`SkillSourceAnimationData`는 원본 수치와 리소스 후보를 보관하는 참고 카탈로그다. 실제 출시 장비·전투 스킬의 정의 및 표시 계약은 각각 `EquipmentCatalogData`·`EquipmentVisualData`, `SkillCatalogData`·`SkillVisualData`가 소유한다. 참고 행을 추가하는 것만으로 게임에 자동 출시하지 않는다.

- 원본 숫자 ID가 없으면 임의 ID를 만들지 않는다. 누락 레벨 수치도 추측해 채우지 않는다. 안정 로컬 키와 출처·상태를 유지한다.
- 이름 일치·ID 일치·이름 변경·미확인·패키지 내 클립 없음은 서로 다른 상태다. 비슷한 이름이나 현대 MSW 리소스가 있다는 이유만으로 구버전 스킬과 같은 효과·모션이라고 확정하지 않는다.
- 무기 미확정 RUID와 스킬 미확인/클립 없음 후보는 재검토 대상으로 남긴다. 현재 상태는 원본 CSV에서 확인하고, `audit_weapon_sources.cjs`·`audit_skill_sources.cjs`와 실제 리소스 로드로 변경분을 검증한다. 이전 로드 통과는 새 RUID의 실행 증거가 아니다.
- 최초 출처·후보 대조·누락 목록은 [무기 수집 이력](../Archive/Operations/20260911/Weapon_Source_Import_20260909.md)과 [스킬 수집 이력](../Archive/Operations/20260911/Skill_Source_Import_20260909.md)에 보존한다. 이력의 행 수·판정은 당시 기록이며 최신 후보 상태는 카탈로그를 따른다.

### 시작 캐릭터 아바타

신규 계정에 최초 지급하는 시작 대원 3명의 외형은 `StarterAppearanceData.csv`가 소유한다(2026-10-19). 본체 파츠는 `AvatarPartPoolData.csv`에 있어야 하며 `starterCostumeId`는 코디 표식이고 `oneHandRuid`는 표시에 쓰지 않는 호환 데이터다. 게임 내 무기 외형 스킨은 없으며 시작 대원도 장착 무기만, 무기가 없으면 맨손으로 표시한다(2026-10-20). 필수 행이나 파츠가 없으면 신규 계정 생성을 중단하고 불완전한 계정을 저장하지 않는다. 기존 계정의 저장 외형·스탯·보유 대원은 변경하지 않는다. 서버·클라이언트 모두 읽으므로 `serveronly=false`이고, 스킬 시연의 `외형:` 버튼이 같은 표로 미리보기를 보여 준다.

`AvatarVisualData.csv`는 시작 캐릭터 및 이전 저장 데이터의 기본 얼굴·헤어·의상 폴백입니다. `templateId`는 `StarterRosterData.csv`의 `scoutTemplateId`와 일치해야 합니다.

- `bodyRuid`, `hairRuid`, `faceRuid`, `shoesRuid`는 필수입니다.
- `coatRuid`와 `pantsRuid`를 함께 쓰거나 `longcoatRuid` 하나를 씁니다. 두 방식은 섞지 않습니다.
- 무기 RUID와 기본 공격 액션 필드는 이 파일에 두지 않습니다. 무기는 `EquipmentVisualData.csv`가 소유합니다.

실제 보유 캐릭터의 랜덤 외형은 저장 스냅샷의 appearance가 우선하고 이 파일은 폴백으로만 사용됩니다.

### 랜덤 생성 아바타 부위

새 후보 RUID는 `AvatarPartPoolData.csv`에 추가합니다. 열은 `category`, `sortOrder`, `ruid`, `presentationTag`, `outfitSetId`, `enabled`이며, `category`는 `AvatarPartCategoryData.csv`에 선언된 값만 사용하고 같은 카테고리 안에서 `sortOrder`를 중복하지 않습니다. `presentationTag`는 `MASCULINE`, `FEMININE`, `NEUTRAL` 중 하나를 적습니다. 기존 행은 모두 `NEUTRAL`이므로 실제 아이템을 보며 이 열만 바꾸면 됩니다. 랜덤 생성 포함 여부와 캐시 전용 여부는 후보마다 반복 입력하지 않고 카테고리 표의 `generationEligible`, `cashOnly`에서 관리합니다.

세트로 확인한 `cap`, `coat`, `glove`, `longcoat`, `pants`, `shoes`에는 같은 대문자 snake-case `outfitSetId`를 적습니다. 상의 또는 한벌옷이 세트 기준점이며 같은 ID의 나머지 부위를 우선 조합합니다. 세트 근거가 불확실하면 빈 값으로 두십시오. 현재 원본 풀은 RUID만 있어 자동 판별하지 않았습니다.

`AvatarPartCategoryData.csv`가 각 부위의 정책을 소유합니다.

- `appearanceField`: 저장 스냅샷에 기록할 필드
- `generationEligible`: 랜덤 생성 대상 여부
- `cashOnly`: 캐시 전용 여부
- `minimumEnabledCount`: 활성 후보 최소 수
- `optionalChanceRuleId`: 부위가 생략될 확률 규칙
- `exclusiveGroup`: 한벌옷/상의·하의, 한손/양손처럼 동시 사용을 막는 그룹

랜덤 선택 순서를 바꾸는 부위별 `*_SALT`·`*_SEED_OFFSET`, 액세서리 확률 분모와 outfit seed stride는 `CharacterGenerationRuleData.csv`에서 한눈에 확인할 수 있습니다. 이 값은 기존 seed의 외형을 재현하는 호환 계약이므로 일반 에셋 교체 때는 수정하지 않습니다. 외형 후보를 교체할 때는 풀의 기존 `sortOrder`와 RUID를 유지하거나 의도적인 migration을 준비하고, 새 후보는 끝 순서에 추가합니다. RUID는 소문자 16진 32자여야 하며 Catalog가 시작 시 검사합니다.

날개·등 장식인 `cape`는 현재 `cashOnly=true`, `generationEligible=false`입니다. 풀에 날개를 추가해도 일반 캐릭터 생성에는 섞이지 않습니다. 캐시 상품은 `PresentationAssetData.csv`의 `COSMETIC` 행과 소유권 로직을 통해 적용합니다.

### 몬스터

`MonsterVisualData.csv`에서 `monsterId` 행의 에셋을 관리합니다. 각 몬스터는 **modelId(리소스 팩 ID)** 중심으로 관리하며, 스프라이트·애니메이션·사운드가 하나의 팩에서 파생됩니다.

| 컬럼 | 설명 |
|---|---|
| `modelId` | 공식 MapleStory 리소스 팩 ID (예: `mob/0210100.img`). 해당 몬스터의 모든 에셋이 이 팩에 포함됩니다. **필수** |
| `standRuid`, `moveRuid`, `hitRuid`, `dieRuid` | 애니메이션 클립 RUID. modelId 팩에서 추출한 값입니다. |
| `attackSfxRuid` | 공격 사운드 RUID (`_audio/Attack1`). 팩에 없으면 비워둡니다. |
| `damageSfxRuid` | 피격 사운드 RUID (`_audio/Damage`). 팩에 없으면 비워둡니다. |
| `dieSfxRuid` | 사망 사운드 RUID (`_audio/Die`). 팩에 없으면 비워둡니다. |
| `authoredFacing` | 원본 리소스가 바라보는 방향: `LEFT` 또는 `RIGHT` |
| `rendererContract` | `ANIMATIONCLIP_DIRECT` 고정 |
| `localeKey` | 같은 `monsterId`의 `MonsterFullData.csv` 값과 같아야 합니다 |

**에셋 교체 절차**: 새 몬스터로 교체할 때 `modelId`를 먼저 정하고, 해당 팩의 `getResource` 결과에서 각 상태별 RUID와 사운드 RUID를 추출해 채웁니다.

몬스터 수치, 속성, AI 효과는 `MonsterFullData.csv`가 소유합니다. 비주얼을 바꾸면서 이 수치를 복사하거나 새로 만들지 않습니다.

## 4. 성장·탐험 스킬 추가 체크리스트

추가 전후에 `node tools/msw/inventory/skill_inventory.cjs --id=<skillId>`를 실행하면 한 스킬의 정의·표시·별칭·RUID·실시간 전투 연결을 한곳에서 확인할 수 있습니다. 전체 목록은 `--id` 없이 실행합니다.

성장 화면, 스킬석, 자동 탐험 판단에 쓰는 스킬은 아래 순서로 추가합니다.

1. `SkillCatalogData.csv`에 한 행을 추가합니다.
   - `skillId`: 영구 canonical ID
   - `sortOrder`: 같은 `skillClass` 안에서 유일
   - `skillClass`: `SLOT` 또는 `UNIQUE`
   - `grade`: 슬롯 스킬은 `COMMON`/`RARE`/`EPIC`/`LEGENDARY`/`ULTIMATE`, 고유 스킬은 `COMMON`/`RARE` (고유는 희소성 표기이며 성능차 없음)
   - `tagsJson`: 빈 배열 금지. 성장 방침은 이 태그로 스킬 그룹을 찾습니다.
   - `requirementsJson`, `effectsJson`: 올바른 JSON. `effectsJson`에는 최소 한 개의 `op`가 필요합니다.
   - `legacyAlias`: `SLOT`은 유일한 호환 ID가 필수입니다. 기존 ID는 재사용하지 않습니다.
   - `UNIQUE` 스킬의 이전 저장 ID가 필요하면 코드에 조건문을 추가하지 말고 `SkillAliasData.csv`에 `alias`, canonical `skillId`, `skillClass=UNIQUE`, `enabled=true` 행을 추가합니다. `SK_UNIQUE_nn`도 이 파일에서 관리합니다.
2. `SkillPresentationData.csv`에 같은 `skillId`를 추가합니다.
   - `displayName`은 카탈로그와 동일하게 유지합니다.
   - `SLOT`의 `legacyAlias`도 카탈로그와 같아야 합니다.
   - `enabled=true`로 둡니다.
3. `SkillVisualData.csv`에 같은 `skillId`를 추가합니다.
   - `stateKey`: 상태 키, 보통 대문자 `ATTACK`
   - `bodyActionStateName`: MSW 기본 몸 동작 이름, 보통 소문자 `attack`
   - `coreActionCandidate`: 실제 액션 ID
   - `effectRuid`, `projectileRuid`: 순수 32자리 RUID
   - `rendererContract=PLAIN_RUID`
4. 드롭·교환 대상으로 쓸 등급이면 `SkillGradeEconomyData.csv`의 기존 등급 규칙이 의도와 맞는지 확인합니다.
5. 전투력 환산을 바꾸려면 `SkillPowerScoreData.csv`를 수정합니다.
   - `sourceKind=STAT_POINT`는 스탯 1점의 환산 점수입니다.
   - `sourceKind=SLOT_GRADE`는 슬롯 스킬 등급별 점수입니다.
   - `INHERITED_LEVEL`, `UNIQUE_LEVEL`의 `sourceKey`는 1부터 빈 단계 없이 유지합니다.
6. 성장 제안 확률은 `SkillGradeRollData.csv`에서 승급 단계별 가중치를 수정합니다. 같은 `promotion`의 `weight` 합은 정확히 100이어야 합니다.
7. 실패 누적 보너스, 최초 스킬 보장, 제안 수, 계승 레벨 계수는 `SkillSystemRuleData.csv`에서 수정합니다. 코드에 확률 분기나 레벨별 표를 추가하지 않습니다.
8. 아래 검증 절차를 실행합니다.

모든 canonical 스킬에는 표현 행과 비주얼 행이 정확히 하나씩 있어야 합니다. 패시브나 고유 스킬도 UI 표시를 위해 비주얼 행을 둡니다. 같은 연출을 재사용하는 것은 허용되지만 행 자체를 생략하면 검증에 실패합니다.

`SkillAliasData.csv`의 `alias`는 영구 호환 키입니다. 이미 배포된 별칭을 다른 스킬로 재지정하지 않습니다. `skillId`는 반드시 카탈로그에 존재해야 하고 `skillClass`도 대상의 `SLOT`/`UNIQUE` 분류와 같아야 합니다. 조회 이름 공간은 `skillClass`별로 분리되어 있어 기존 `skill_guard` 같은 SLOT canonical ID를 UNIQUE 저장 호환 별칭으로도 해석할 수 있습니다. 새 콘텐츠에는 이런 교차 분류 중복을 만들지 않는 편이 좋습니다. 같은 분류 안의 중복, 잘못된 FK, 잘못된 boolean은 시작 시 카탈로그 검증에서 거부됩니다.

## 5. 실시간 전투 스킬 추가 체크리스트

전투 리플레이의 타격, 투사체, 상태 효과를 추가하는 경우 성장 스킬 카탈로그와 섞지 않습니다.

1. `CombatSkillData.csv`에 스킬의 타이밍과 대상 규칙을 추가합니다.
2. `CombatEffectData.csv`에 같은 `skillId`의 효과 트리를 추가합니다.
   - `(skillId, nodeId)`가 유일해야 합니다.
   - `parentNodeId`는 같은 스킬의 기존 노드를 가리킵니다.
   - 투사체를 쓰면 `projectileKind`를 기록합니다.
3. 새 연출 키가 필요하면 `PresentationAssetData.csv`에 `SKILL` 또는 `PROJECTILE` 행을 추가하고 `PresentationAssetVariantData.csv`에 같은 logical key의 PC/mobile 행을 추가합니다.
4. 소비 코드가 새 `ownerId`/`slot`을 조회하는지 확인합니다. 기존 키의 RUID만 바꾸는 작업은 코드 수정이 필요 없습니다.

## 6. 던전 노드 지도 수정 순서

이 프로젝트의 수동 탐험 노드 지도는 월드 좌표의 `.map`이 아니라 UI 그래프입니다. `DungeonNodeData.csv`의 `x`, `y`는 `ui/ManualExplorationUI.ui` 안에서 쓰는 지도 좌표입니다.

### 기존 노드의 위치·종류를 바꿀 때

1. `DungeonNodeData.csv`를 수정합니다.
   - `nodeId`는 유지합니다.
   - `presentationOrder`는 전체 노드에서 1부터 끊김 없이 유일해야 합니다.
   - `presentationKey`는 영숫자, `_`, `-`만 사용하며 UI 엔티티 이름과 일치해야 합니다.
   - `deterministicSalt`는 노드마다 유일하게 유지합니다. 기존 실행의 결정성을 위해 출시 후 임의 변경하지 않습니다.
   - `START`는 연속된 `startSlot`, `BOSS`는 정확히 하나, `hiddenBossAnchor=true`도 정확히 하나여야 합니다.
2. 연결을 바꾸려면 `DungeonEdgeData.csv`를 수정합니다.
   - `fromNodeId`, `toNodeId`는 존재하는 노드만 참조합니다.
   - 자기 연결과 같은 무방향 노드 쌍의 중복은 금지됩니다.
   - `presentationOrder`는 1부터 끊김 없이 유일해야 합니다.
   - `presentationKey`는 `ManualExplorationUI`의 간선 엔티티 이름과 일치해야 합니다.
3. 각 시작점에서 보스까지 경로가 남아 있는지 확인합니다. 카탈로그가 도달 불가능 그래프를 거부합니다.

### 그래프 변형을 추가하거나 교체할 때

1. 기반 노드와 간선을 먼저 `DungeonNodeData.csv`, `DungeonEdgeData.csv`에 준비합니다.
2. `DungeonGraphData.csv`에 `graphId`, 파티 수, 보스 노드, 최대 파티 임계값을 추가합니다.
3. `DungeonGraphNodeData.csv`에 `(graphId, nodeId)` 멤버십을 추가합니다.
   - `isStart=true` 행의 `startOrder`는 1부터 `partyCount`까지 끊김이 없어야 합니다.
   - 나머지는 `startOrder=0`입니다.
4. `DungeonCatalogData.csv`의 `nodeMapId`를 새 `graphId`로 지정하고 `nodeCount`를 실제 활성 노드 수와 맞춥니다.
5. 테마 환경 효과가 필요하면 `DungeonEnvironmentRuleData.csv`를 수정합니다.
6. 노드나 간선의 `presentationKey`를 새로 만들었다면 `ui/ManualExplorationUI.ui`에도 같은 이름의 엔티티가 필요합니다. `.ui` JSON을 직접 편집하지 말고 UIBuilder 또는 Maker를 사용합니다. 그림만 교체할 때는 엔티티 이름을 유지하면 데이터 FK를 건드리지 않아도 됩니다.

실행 중인 탐험은 시작 시점의 그래프 스냅샷을 보관합니다. 그래프 교체는 새 탐험부터 적용되고 기존 실행을 중간에 다시 배선하지 않습니다.

실제 월드 맵의 배경·타일·오브젝트를 교체하는 작업은 별도입니다. 그 경우 `map/*.map`과 `RootDesk/MyDesk/Models/`를 MapBuilder/ModelBuilder로 수정합니다. 월드 좌표는 1 unit = 100 px이며 UI 노드 좌표와 혼용하면 안 됩니다.

### 실제 월드 맵 에셋 인벤토리

맵 파일에서 RUID를 눈으로 일일이 찾지 않습니다. 프로젝트 루트에서 아래 명령을 실행합니다.

```text
node tools/msw/inventory/asset_inventory.cjs map01 --summary
```

이 도구는 공식 MapBuilder로 `.map`을 읽고 모델별 배치 수, 모든 RUID 필드, 사용 개수, 대표 엔티티 path를 출력합니다. 현재 `map01`은 MapleTile(`TileMapMode=0`)이므로 움직이는 엔티티의 Body는 `RigidbodyComponent`여야 합니다. 같은 모델의 모든 배치를 교체하려면 `RootDesk/MyDesk/Models/`의 canonical 모델을 ModelBuilder로 수정하고, 한 배치만 바꾸려면 출력된 path를 MapBuilder로 patch합니다. `TileMapMode` 자체 전환은 파일 편집이 아니라 Maker Hierarchy의 Switch 메뉴에서 수행합니다.

## 7. Manifest와 데이터셋 메타데이터

`DataSetManifestData.csv`는 필수 데이터셋, 최소 행 수, 기본 키를 선언하는 검사 목록입니다.

- 기존 데이터셋에 행을 추가할 때는 일반적으로 manifest 수정이 필요 없습니다.
- 행을 삭제해 현재 수가 `minRows`보다 작아지면 검증이 실패합니다. 의도하지 않은 삭제를 통과시키려고 `minRows`를 낮추지 않습니다.
- 콘텐츠 운영상 최소 수가 늘었다면 `minRows`를 올립니다.
- 새 데이터셋을 만들었다면 manifest에 한 행을 추가하고 `primaryKey`를 선언합니다. 복합 키는 `graphId,nodeId`처럼 쉼표로 적습니다.
- manifest 자체 행의 `minRows`는 최종 manifest 행 수와 맞춥니다.

`audit_release.cjs`는 모든 CSV의 열 수, UserDataSet 이름·UUID 중복, manifest 미등록 데이터셋, 최소 행 수, PK 빈 값·중복과 manifest 자체 행 수를 자동 검사합니다. 새 표를 추가한 뒤 이 검사를 통과하지 못하면 Maker에 반영하기 전에 구조부터 바로잡습니다.

새 데이터셋은 `.csv`만 복사해서 만들지 않습니다. Maker에서 UserDataSet을 만들거나 공식 데이터셋 작성 절차로 새 UUID의 `.userdataset`을 생성한 뒤, wrapper의 `name`과 CSV 파일명을 일치시킵니다. 클라이언트가 직접 읽어야 하는 표현 데이터만 `serveronly=false`로 둡니다.

### 영속성 도메인 수정

저장 key의 순서·소유 컴포넌트·schema·검증·용량 한도는 `PersistenceDomainData.csv` 한 곳에서 관리합니다. `PersistenceDomainRegistryLogic.mlua`에 디스크립터를 직접 추가하지 않습니다.

- `domainKey`는 출시 후 이름을 바꾸거나 다른 의미로 재사용하지 않습니다.
- `sortOrder`는 1부터 전체 행 수까지 중복이나 빈 번호 없이 유지합니다.
- `componentType`은 `script.XxxComponent` 형식이며 실제 플레이어 엔티티에 부착된 payload 컴포넌트를 가리켜야 합니다.
- `legacy`, `validate`, `enabled`는 반드시 소문자 `true` 또는 `false`만 입력합니다.
- `warnBytes < maxBytes <= DATASTORAGE_SET_MAX_BYTES`를 유지합니다. 현재 플랫폼 set 상한은 300000바이트이며 도메인별 제한은 `PersistenceDomainData.csv`가 소유합니다. 분리된 전투 기록·자동 체크포인트는 별도 키와 더 작은 청크 한도를 사용하므로 도메인 CSV의 크기를 올려 우회하지 않습니다. 정확한 경계는 [DB 명세](GDD_Appendices/02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트)를 따릅니다.
- 기존 8개 key를 비활성화하거나 삭제하려면 저장 migration을 먼저 설계해야 합니다. 레지스트리는 실수로 빠진 기존 key를 시작 시 거부합니다.

새 도메인을 추가할 때는 저장 컴포넌트·migration·`ValidatePayload`, 플레이어 모델 부착, 레지스트리 행, manifest 행 수를 함께 반영하고 Maker Play에서 hydrate와 save를 모두 확인합니다. 상세 열 계약은 `Docs/GDD_Appendices/02_DB_Table_Spec.md`를 따릅니다.

### 벤더드 UI 위젯 킷 (`Shared/UIShell/Widgets/`)

`RootDesk/MyDesk/Shared/UIShell/Widgets/`의 클래스는 **외부 레퍼런스에서 가져온 위젯 킷**입니다.
출처는 커밋 `0c8cb219`(레퍼런스 게임 기능 가져오기)와 `4668dfd9`(오토배틀러 레퍼런스 추가)이며,
`package_adoption_manifest.json`이 패키지 아카이브 해시와 로컬 패치를 선언합니다.

- **이 폴더의 클래스는 프로젝트 도메인 클래스를 참조하지 않습니다.** 게이트가
  `ROLE_DEPENDENCY:COMPONENT->UISHELL` 등으로 잡습니다. 위젯이 프로젝트 기능을 필요로 하면
  **직접 호출하지 말고 이벤트로 밖에 알리고 소비자가 처리**합니다.
- 적용 예: 클릭음. `UICompoundButton`은 `_AudioCueLogic`을 부르지 않고
  `UIWidgetSoundCueEvent`를 로컬 플레이어에 발행하며, SFX 버스 소유자(`AudioCueLogic`)가
  `@EventSender("LocalPlayer")` 핸들러로 구독해 재생을 결정합니다.
- 원본 갱신(레퍼런스에서 다시 가져오기) 시 로컬 패치는 위 이벤트 발행 1건과
  `UICompoundButtonStyleLogic`의 RUID 리터럴 면제(`auditExemptions.ruidLiteralFiles`)뿐입니다.
  새 로컬 패치를 넣으면 이 목록에 한 줄로 남깁니다.
- 스타일 프리셋의 `SoundRUID`는 이 폴더에서 유일하게 허용된 RUID 리터럴 위치입니다.
  다른 RUID는 데이터 표에서 읽습니다.

## 8. 변경 후 검증

프로젝트 루트에서 정적 감사를 실행합니다.

```text
node tools/msw/audit_release.cjs
```

그 다음 Maker에서 다음 순서로 확인합니다.

1. Play 중이면 Stop
2. Refresh
3. Build 로그 확인
4. Play
5. Runtime 로그 확인

정상 기준 로그는 다음과 같습니다.

- `DE-ASSET CATALOG_READY side=SERVER`
- `DE-ASSET CATALOG_READY side=CLIENT`
- `DE-ASSET PRESENTATION_BOUND`
- `DE-PH10 CONTENT_OK`
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`

다음 로그가 나오면 출시하지 않습니다.

- `DE-ASSET CATALOG_INVALID`: RUID 형식, renderer 계약, 중복 키, 누락된 비주얼 행 확인
- `SKILL_*_MISSING`/`SKILL_*_DRIFT`: 세 스킬 파일의 `skillId`, 표시명, 별칭 확인
- `MONSTER_VISUAL_*`: 몬스터 1:1 매핑, 네 animationclip RUID, `modelId`, 사운드 RUID, `localeKey` 확인
- `EQUIPMENT_VISUAL_*`: `templateId`, `avatarSlot`, `thumbnail://` 아이콘 확인
- `DUNGEON_GRAPH_*`: 그래프 멤버십, 시작점 수, 보스 도달성, `nodeCount` 확인
- `DATASET_MANIFEST_CARDINALITY_INVALID`: manifest의 `cardinalityMode`가 누락됐거나 `MINIMUM`/`EXACT`가 아님
- `ROW_COUNT_BELOW_MINIMUM`: manifest 최소 행 수보다 실제 데이터가 적음
- `ROW_COUNT_NOT_EXACT`: `EXACT` 표의 실제 행 수가 manifest의 `minRows`와 다름

콘텐츠 후보를 계속 추가하는 표는 `MINIMUM`, 행 추가·삭제가 고정 규칙 변경인 표는 `EXACT`로 관리합니다. `EXACT` 표의 행을 바꾸면 `DataSetManifestData.csv`의 `minRows`도 같은 변경에서 갱신합니다.

## 9. 수정 범위를 빠르게 결정하는 표

| 원하는 변경 | 수정할 곳 |
|---|---|
| 버튼 클릭음·공통 선택 이미지 | 논리/default는 `PresentationAssetData.csv`, 실제 PC/mobile RUID는 `PresentationAssetVariantData.csv` |
| 화면 상태별 BGM 후보·가중치·볼륨 | `BGMTrackData.csv` |
| 던전 선택 화면의 던전별 배경 sprite | `PresentationAssetData.csv`의 `DUNGEON.<dungeonId>.SELECT_BACKGROUND` |
| 성장 스킬 수치·조건·효과 | `SkillCatalogData.csv` |
| 이전 저장용 스킬 ID 별칭 | `SkillAliasData.csv` |
| 성장 스킬 이름 | `SkillCatalogData.csv` + `SkillPresentationData.csv` 동일하게 |
| 성장 스킬 이펙트·동작 | `SkillVisualData.csv` |
| 전투 스킬 타이밍 | `CombatSkillData.csv` |
| 전투 스킬 효과 트리 | `CombatEffectData.csv` |
| 장비 수치 | `EquipmentCatalogData.csv` |
| 장비 저장 ID 호환성 | 대표 ID는 `EquipmentCatalogData.csv`, 추가 별칭은 `EquipmentAliasData.csv` |
| 장비 착용 외형·아이콘 | `EquipmentVisualData.csv` |
| 시작 캐릭터 기본 외형 | `AvatarVisualData.csv` |
| 랜덤 생성 외형 후보 | `AvatarPartPoolData.csv` |
| 랜덤 생성 부위 정책 | `AvatarPartCategoryData.csv` |
| 몬스터 수치·행동 효과 | `master/monsters.json` → 생성된 `MonsterFullData.csv` |
| 몬스터 modelId·애니메이션·사운드 | `MonsterVisualData.csv` |
| 던전 목록·테마·권장 전투력 | `generate_content_datasets.cjs`·테마 규칙과 생성된 `DungeonCatalogData.csv` |
| 던전별 몬스터 후보 | `master/dungeon_monster_pools.json` → `DungeonMonsterPoolData.csv` |
| 노드 위치·종류 | `DungeonNodeData.csv` |
| 노드 연결 | `DungeonEdgeData.csv` |
| 소/중/대 그래프 멤버십 | `DungeonGraphData.csv` + `DungeonGraphNodeData.csv` |
| 노드 지도 그림·선 스타일 | `ui/ManualExplorationUI.ui`를 UIBuilder/Maker로 수정 |
| 실제 월드 맵 RUID·모델 사용처 찾기 | 요약은 `node tools/msw/inventory/asset_inventory.cjs map01 --summary`, 전체·필터 조회는 `--summary` 없이 `--model=`/`--ruid=` 사용 |
| 실제 월드 맵 배경·타일·오브젝트 교체 | 인벤토리의 entity path를 확인한 뒤 Maker/MapBuilder, 반복 모델 전체는 ModelBuilder |
| 저장 도메인 순서·schema·용량 한도 | `PersistenceDomainData.csv` |
| 스킬 전투력 환산 | `SkillPowerScoreData.csv` |
| 승급별 스킬 등급 등장 확률 | `SkillGradeRollData.csv` |
| 스킬 실패 보정·최초 보장·계승 계수 | `SkillSystemRuleData.csv` |
| 치료소 시간·비용·시설 업그레이드 계수 | `LifecycleFacilityData.csv` |
| 정찰·치료·승급 작업 시간·비용·즉시완료권 | `LifecycleJobData.csv` |
| 소비 아이템의 실제 효과 | `ResourceLedgerData.csv`의 `effectKind`, `effectValue` |
| 원정대장–대원 충성도(탐험 완료 +1, 최대 100점)·활동 기록·공적 기록 규칙 | `CharacterRelationshipRuleData.csv` |
| 연맹 규칙·임무·상점·전쟁 | `Alliance*Data.csv` 계열 |
| 이적시장 시간·가격·입찰 규칙 | `MarketRuleData.csv` |
| 자동 탐험 판단·경로·보상·위험 점수 | `AutoExplorationScalarRuleData.csv`, `AutoExplorationBandRuleData.csv`, `AutoExplorationScoreRuleData.csv` |
| 부상 원인별 확률·저항·기록 제한 | `InjuryOutcomeData.csv`, `CharacterLifecycleRuleData.csv` |
| 승급 차수별 레벨 상한 | `PromotionProgressionData.csv` |
| 은퇴 성장 점수·시설 포인트 | `RetirementGrowthRuleData.csv`, `RetirementRewardRuleData.csv` |
