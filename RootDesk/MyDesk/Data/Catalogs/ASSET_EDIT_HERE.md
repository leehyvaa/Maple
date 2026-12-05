# 에셋 편집 시작점

지도 노드의 보스 초상화는 `MonsterVisualData.csv`의 실제 보스 `standRuid`를 `thumbnail://`로 표시한다. 일반·히든·차원 모두 기존 84×84 칸에 원본 비율을 유지한다. `PresentationAssetData`의 `MAP.NODE.BOSS_PORTRAIT`·`MAP.NODE.HIDDEN_BOSS_PORTRAIT` 임시 공통 이미지는 이 런타임 경로에서 사용하지 않으며 호환 키로 남긴다. 별도 보스 아이콘을 등록할 필요 없이 실제 몬스터 외형을 수정하면 지도에도 반영된다.

재화 아이콘은 현재 게임 상단 재화 패널의 등록본을 공유한다. 원정대 토큰은 상점 `HeaderBar/TokenIcon`의 `cdb33c8958134b088627c56ba0731bbd`와 `SourceAssets/Home_Navigation_20260912/expedition_token.png`, 메소(`gold`)는 본부 `MesoIcon`의 `af1d69e034b449bfb12a736c42bb9c72`와 `SourceAssets/redesign/ui-parts-v1/assets/icons/icon-gold.png`를 사용한다. 두 파일은 기존 그룹 D3vBO 업로드 원본이며 `GrowthItemCatalogData`와 `Assets/UI/ItemIcons/manifest.json`을 같은 RUID/PNG에 맞춘다. 카탈로그는 이 원본을 캐시에 복사하여 공개 검색 CDN에 없는 그룹 아이콘도 표시한다. 이전 토큰 생성본은 manifest의 `generatedRuid`·`generatedPath`에만 보관한다.

상점 월드코인 가격 아이콘(2026-10-06)은 사용자 제공 주황색 W 로고를 바탕으로 만든 투명 PNG다. `SourceAssets/UI/Shop/WorldCoin/world_coin.png`·`manifest.json`에 원본과 등록 정보를 보관하며 그룹 D3vBO RUID는 `0335f12a189a45e49da9e71130beac06`이다. `PresentationAssetData`의 `UI.CURRENCY.WORLD_COIN`을 통해 상품 카드·확인창의 32×32 Simple 이미지에 표시한다. 가운데 피벗·Bilinear·Clamp를 사용하며 월드코인 가격 문구는 유지한다.

보스 스킬의 생성 원본 `master/boss_skills.json`도 승인된 `MonsterSkillData.csv`·`master/skill_icons.json`의 현재 아이콘/애니메이션 RUID와 일치해야 합니다. `apply_monster_skill_v2.cjs`가 이 45개 정의를 다시 합치므로 원본에 옛 아이콘을 남기면 밸런스·설명 재생성 때 승인된 아이콘이 되돌아갑니다. 현재 원본을 동기화했고 기존 D3vBO 아이콘은 유지합니다.

광석 표시명·공식 아이콘: `low_ore` = 하급 광석·`c130376b92de47fbb51719e7f2c3d733`, `high_ore` = 중급 광석·`df792d1e1b554727860cb6e050600b86`, `rare_resource` = 상급 광석·`ca85b65333024151a74355b0997ee0a9`. 내부 ID·표시 희귀도·수량·지급/소비 규칙은 유지한다. 인벤토리와 탐험 가방의 PC/mobile 카탈로그를 함께 변경하며, 이전 생성 PNG는 manifest의 `previousGeneratedAsset` 기록으로만 보관한다.

각성석은 공식 36×36 sprite로 교체했다. `awakening_stone_low`는 영웅(EPIC)·`6f3d797ca1234dd989128332adda6b2a`, `awakening_stone_mid`는 전설(LEGENDARY)·`d30b9d54d2a2457088d943c414e98da3`, `awakening_stone_high`는 궁극(ULTIMATE)·`1eeea5c318854f79aa5ccff84fc7d085`를 사용한다. 이름·표시 등급만 상향하며 기존 잠재력 상한 80·90·100과 저장 ID는 유지한다. manifest의 `official` 항목은 이전 생성 PNG를 표시 캐시에 사용하지 않는다.

아이템·상점 아이콘은 `Assets/UI/ItemIcons/manifest.json`의 PNG·프롬프트·그룹 `D3vBO` RUID를 정본으로 관리한다. `GrowthItemCatalogData`와 탐험 가방의 `PresentationAssetData`·`PresentationAssetVariantData`를 함께 갱신한다. 마나석 3종과 이용권 6종은 개별 EXACT 행을 사용하며 보물 열쇠는 `UI.REWARD_ITEM.TREASURE_KEY`로 희귀 자원과 분리한다. 원정대 이름 변경권은 기존 아이콘을 유지한다. 차원결정은 별도 선택 샘플 26번과 SourceAssets/UI/Shop/DimensionCrystal/manifest.json의 그룹 등록 RUID를 사용한다. 스킬석은 Assets/UI/SkillStones/manifest.json의 그룹 D3vBO 사각 비석형 배경 5종을 사용한다. 선택 원형은 SourceAssets/skill/green_tablet_samples/01_clean_beveled.png(1번)이며, 등급별 원본·등록 RUID·생성 프롬프트는 SourceAssets/skill/square_skill_stone_grades/에 있다. MonsterSkillData.grade에 따라 COMMON 회색·RARE 초록·EPIC 파랑·LEGENDARY 보라·ULTIMATE 금색을 선택하고, 안쪽 네모 테두리에 해당 스킬의 iconRuid를 전체 아이콘의 54% 크기인 흰 바탕으로 합성한다. 원본 네모 중심에 맞추는 위치 보정은 폭 -1%·높이 +1%이며 Assets/UI/SkillStones/manifest.json의 presentation과 SkillStoneIconPresentationLogic의 공용 값이 일치해야 한다. GrowthItemCatalogData.csv의 skill_stone. PREFIX는 일반 등급 폴백이며 실제 배경은 GrowthItemCatalogLogic.GetSkillStoneVisual과 UI.SKILL_STONE.<GRADE>로 조회한다. 창고·가방·보상·드롭 미리보기/연출·상점·스킬 관리, 결산 상세 팝업·마우스 올림 카드, 보스 처치 보상, 우편, 공지 보상, 미션 보상이 공용 SkillStoneIconPresentationLogic을 사용한다(2026-10-19 추가분 포함). 이름·저장 ID·스킬별 등급은 유지한다. GameCatalog/index.html의 아이템 탭은 5등급 카드와 스킬 선택으로 합성을 보여주며, SourceAssets/skill/square_skill_stone_grades/index.html은 큰 미리보기 및 84/64/36px 비교를 제공한다. UI 재생성 빌더는 patch_skill_stone_icons.cjs의 공용 레이어를 적용한다. 차원결정 파편은 `SourceAssets/ItemIconAB_20260929/B_codex/01_dimension_crystal_fragment.png`를 그룹 등록한 `b45fe7d3211b45098181611996872848`로 교체했으며 `GrowthItemCatalogData`·`LeagueRewardChestData`·`PresentationAssetData`·`PresentationAssetVariantData`가 같은 RUID를 쓴다. 숙련의 돌(녹색 에메랄드 컷)·마법각인 정제석(룬 결정 큐브)·시간가속기(회중시계)·전승 보조제(플라스크)·외형 변경권(가위와 빗)·이름 변경권(깃펜과 잉크병)은 `SourceAssets/sample/` 샘플 중 선택본으로 교체했고, 교체 전 PNG는 `SourceAssets/sample/_replaced_originals/`에 있다. Maker에서 104종 로드 성공·실패 0건, 상점 `OPEN_SHOP` 경로 및 전용 상품 아이콘 조회를 확인했다.

몬스터 스킬 v2 바위 장애물은 `PlacementCombatPresenterLogic:SpawnObstacle`에서 공식 sprite `7cb7abdeb4294018acb6c0565908a0a9`(128×124)를 사용한다. `SKILL_AREA`는 기존 몬스터 스킬의 검증된 hit/caster animationclip을 영역 크기에 맞춰 반복 표시하고 서버 만료 시각에 정리한다. 투사체형 v2 스킬은 해당 스킬의 caster clip을 비행 표시로 재사용한다.

자주 교체하는 실제 플레이 에셋의 logical key와 기본 RUID는 `PresentationAssetData.csv`에서 수정합니다. PC/모바일별 실제 해석 RUID는 `PresentationAssetVariantData.csv`에서 수정하며, 새 logical key를 추가할 때는 두 파일에 같은 key를 함께 추가합니다.

## 시작 대원 3명 고정 코디 (2026-10-19)

공식 [MSW 리소스 검색](https://maplestoryworlds-resourcesearch-new.nexon.com)의 avataritem 검색·상세·썸네일로 확인했다. 팔라딘은 남성 갈색 헤어, 썬콜·보우마스터는 여성 헤어와 여성 한벌옷을 사용한다. `Custom*Equip`에는 접두사 없는 RUID를 넣으며 세 코디 무기 모두 검색 분류가 `weapon`이므로 `oneHandRuid`에 연결한다.

`starterCostumeId`는 신규 계정의 시작 대원 생성에서만 저장한다. 기존 계정의 외형·스탯·보유 대원은 변경하지 않으며 시작 ID가 없어도 재지급하지 않는다. `AppearanceCodeLogic`은 이 선택 필드를 보존한다. 게임 내 무기 외형 스킨은 없다. 시작 대원도 장착 무기만 표시하고 무기가 없으면 맨손이며, `oneHandRuid`는 표에만 남은 호환 데이터로 표시에 쓰지 않는다(2026-10-20). 외형 변경권으로 새 외형을 확정하면 표식이 제거된다. 장갑 index 0은 미착용이며 저장/복원/편집기에서도 유지한다. 추가 헤어 3개는 풀 끝에 붙이고 `colorVariantOnly=true`로 기존 난수 생성 후보와 저장 인덱스를 보존한다.

참고 이미지와의 차이: 썬콜의 파랑 76%·보라 24% 혼합염색은 26.10 API에서 확인하지 못해 기본 파란 헤어를 쓴다. `결전! 블리자드!`는 조회한 전체 아바타 목록에 없어 망토 슬롯을 비운다. 미확인 RUID나 유사 망토를 대입하지 않는다.

## 가장 자주 하는 작업

| 작업 | 수정 파일 |
|---|---|
| Maker 전용 친구·더보기 시스템 아이콘 모형 | 원본은 `SourceAssets/UI/MakerSystemOverlay/system-overlay.svg`·`.png`, 재생성용 D3vBO 그룹 RUID·배치값은 Git 보관되는 `Docs/Assets/MakerSystemOverlayAssets.json`. `node tools/msw/builders/build_maker_system_overlay_ui.cjs`로 `MakerSystemOverlayUI` 재생성 후 Maker Refresh. 우상단 160×80, 위치 (0,-30), Maker Play에서만 표시하며 클릭을 받지 않음 |
| 화면 전환 중에도 유지되는 공통 배경 | `ui/CommonBackgroundUI.ui`의 `Background`를 UIBuilder로 수정. 본부 `HeadquartersUI/ScreenRoot/Window`의 패널 이미지 `0f4b90db8a87477e9c7a962b045f90eb`와 흰색 tint를 공유한다. 독립 그룹 order 0·상시 표시·입력 통과를 유지 |
| 현재 전투 스킬 효과·투사체·몬스터 애니메이션·클릭음 교체 | `PresentationAssetData.csv` |
| 제작소 화면·본부 제작소 버튼·전술장비 아이콘 | 전술장비 아이콘은 `TacticalGearData.csv`의 `iconImageRuid`(회복 마법진 `6ec5180c731649908b1214201b74d7cd`(2026-10-24, 초록 빛 마법진 공개 스프라이트)·힐링 포션 `13111d76481843aca7ef1c0b67e1a608`·연막탄 `0d30bb22bc684715849dfdf06a9e87f9`·정찰 마법진 `cf15cd1c198444188ecef2ecfc792271`·함정키트 `982bb952d7b94127b75c7b8ecc60b94f`, 메이플 아이템 스프라이트)와 `GrowthItemCatalogData.csv`의 같은 id 행이 함께 가진다. 제작소 화면(`ui/WorkshopUI.ui`, 2026-10-24부터 6줄)과 본부 `WorkshopButton`(문의하기 왼쪽)은 `node tools/msw/builders/build_workshop_ui.cjs`로 다시 만든다. 출발 화면 포션 칸·포션 선택창과 탐험 가방 [사용하기] 버튼은 그 뒤 `node tools/msw/builders/build_bag_potion_ui.cjs`로 만든다. 블루스카이 파츠는 `Docs/Assets/HomeBlueSoftVolumeAssets.json`, 제작소 망치 아이콘은 빌더의 `HAMMER_RUID`(`821e43a11068455a9fb823b7fa21ac60`), 재료 아이콘은 `GrowthItemCatalogData`의 `low_ore`·`high_ore`·`rare_resource`와 블루스카이 `icon-gold`에서 읽는다(2026-10-22). 2026-10-26부터 재료 2~4번 칸 아이콘은 레시피가 쓰는 재료(광석 또는 마력꽃)의 `GrowthItemCatalogData.iconImageRuid`로 실행 중에 바뀐다 |
| 마력꽃·마나 공명기 아이콘, 마나 정제소 화면·본부 입구 (2026-10-26) | 아이콘 6종은 `GrowthItemCatalogData.csv`의 `iconImageRuid`가 정본이다: 녹색 `db7ded7d5c134911affba948f52cd2fa`·푸른 `33a91d6fb70e4ea88435f0c14d3eeff6`·보랏빛 `50b741c1c60444ff94902fae8ababf7c` 마력꽃(공식 꽃 스프라이트 `6d4f7f18e5bd489da920f802ba4405f3` 재색), 하급 `103dea7eeb7c4414b017cc7470eb9f77`·중급 `e1010eb6ff034dfb99fac4751a91f9ce`·상급 `26acedf6d921489f8cf6002a0d9d64f2` 마나 공명기(공식 결정 장치 스프라이트 `e252cc73bbc240b5a073cd703b1ef781` 재색). PNG는 `Assets/UI/ItemIcons/<id>.png`, 기록은 `manifest.json`, 등록은 그룹 `D3vBO`. 정제소 화면(`ui/ManaRefineryUI.ui`)은 `node tools/msw/builders/build_mana_refinery_ui.cjs`로 다시 만든다(블루스카이 파츠, 마나석 아이콘은 `PresentationAssetData`의 `UI.REWARD_ITEM.*_MANA_STONE`, 업그레이드 시설 포인트는 `UI.FACILITY_UPGRADE.FACILITY_POINT`). 본부 HOME `TransferMarketButton`의 문구·아이콘(상급 공명기)은 `node tools/msw/builders/patch_mana_refinery_entry.cjs`로 적용하며, 옛 `patch_home_blue_soft_volume.cjs`를 다시 돌리면 아이콘이 `icon-market`으로 돌아가므로 그 뒤에 다시 실행한다 |
| UI·전투 리포트·규칙 도감·조언 SFX 교체 | `AudioCueData.csv`의 해당 `cueKey.ruid`; `UI_CLICK_DYNAMIC`은 `UICompoundButton.SoundRUID`를 정책에 주입하므로 빈 RUID를 유지하고 cue key와 concurrency/cooldown/occupancy 정책은 유지 |
| 몬스터 공격·피격·사망 SFX 교체 | `MonsterVisualData.csv`의 `attackSfxRuid`·`damageSfxRuid`·`dieSfxRuid`; `AudioCueData.csv`의 `COMBAT_MONSTER_*` 행은 동시 재생 정책만 소유 |
| 처치 일격·아군 피격 효과음 교체 | `AudioCueData.csv`의 `COMBAT_KILL_IMPACT.ruid`, `COMBAT_ALLY_HIT.ruid`. 처치 순간 폭발 이펙트는 기본 공격 타격 클립(`PlacementCombatEffectsPresenterLogic.BasicAttackVisual`)을 1.35배로 재사용한다 |
| PC와 다른 모바일 전용 이미지·효과 교체 | `PresentationAssetVariantData.csv`의 해당 `logicalAssetKey.mobileRuid`만 교체 |
| 메뉴 알림 주황색 점 변경 | `tools/msw/builders/patch_notification_badges.cjs`의 `DOT_SIZE`(14), `DOT_COLOR`(`#F28C28`)를 수정하고 UIBuilder를 실행. `HeadquartersUI`의 해당 버튼 아래 `NotificationBadge` 자식에 광택 없는 원을 `PolygonGUIRendererComponent`로 그려 버튼의 페이드·숨김을 상속하며 기존 `UI.NOTIFICATION_DOT` 이미지 키는 사용하지 않음. 단, 본부 HOME은 `patch_home_blue_soft_volume.cjs`가 그 PolygonGUI를 끄고 `ThemeDot` 이미지(지름 28.6, 부모 `NotificationBadge` 위치 (-14, -12))로 대체한다 — 본부 배지를 바꿀 때는 두 빌더를 함께 확인하고 부록 16을 따른다 |
| 보상 축포 반짝임 입자 교체 | `PresentationAssetData.csv`와 `PresentationAssetVariantData.csv`의 `UI.REWARD_SPARKLE`; `resourceType=sprite`, `rendererUsage=PARTICLE_SPRITE_RUID`. `ui/MotionOverlayGroup.ui`의 `SpriteRUID`는 비워 두고 `UIMotionOverlayPresenterLogic`이 런타임에 넣는다 — `.ui`에 박으면 씬 시작에 `RUID(...) is unavailable now` 경고가 난다 |
| 화면 상태별 BGM 후보 교체·추가 | `BGMTrackData.csv` (`trackId`, `stateKey`, `ruid`, `weight`, `volume`, `startSeconds`) |
| BGM 후보 미리듣기 목록 | `GameCatalog/data/bgm-candidates.json` → `GameCatalog.cmd`의 `BGM 후보` 탭. 제공된 RUID가 있는 35개 후보(중복 제외 34곡)를 분류·검색·재생하며, 실제 게임 BGM 설정과 저장 데이터에는 적용하지 않음 |
| 배치 보드 피해 숫자·MISS/BLOCK의 위치·상승·분산·크기·지속 시간 조정 | `ExpeditionPresentationRuleData.csv`의 `DAMAGE_TEXT_*` 행. 숫자 자릿수 간격은 `DAMAGE_DIGIT_GAP`. `DamageNumberPresenterLogic`이 기존 스킨·애니메이션을 재사용 |
| Soul Hero 원본 일반·치명타 숫자 이미지 교체 | 실제 PC/mobile 값은 `PresentationAssetVariantData.csv`의 `COMBAT.DAMAGE_DIGIT.NORMAL.0..9`·`COMBAT.DAMAGE_DIGIT.CRITICAL.0..9`; 공통 교체 시 `PresentationAssetData.csv` fallback도 동기화 |
| 원본 월드 대미지 스킨 부모 RUID 확인 | 실제 PC/mobile 값은 `PresentationAssetVariantData.csv`의 `COMBAT.DEFAULT_DAMAGE_SKIN`; `PresentationAssetData.csv`는 fallback (`WORLD_COMBAT_REFERENCE`; Screen UI는 위 숫자 Sprite를 직접 조립) |
| 성장·탐험 스킬 외형 계약 | `SkillVisualData.csv` |
| 몬스터 외형 | `MonsterVisualData.csv`. replay는 `stand/move/hit/die`만 사용하므로 `attackRuid` 열을 추가하지 않는다 |
| 몬스터별 애니메이션 기준 배속 | 스킬 시연 → 아트 보정 → 선택 몬스터 외형 / 배속 → 애니메이션 기준 배속. `CombatVisualPresetData.csv`의 `ACTOR:<monsterId>` payload에 `playRate`(0.1~5)를 저장한다. 누락은 1, 크림슨 발록 보스·엘리트의 초기값은 0.6. 실제 재생은 여기에 모든 몬스터 공통 배율 `UIPresentationRuleData`의 `COMBAT_MONSTER_CLIP_BASE_RATE`(0.5)가 곱해진다. 기존 위치·크기와 유저 DB는 유지하며 프로젝트 저장 후 Refresh·출시한다. 사용법: `Docs/Operations/Art_Simulator.md` |
| 캐릭터 본체·헤어·얼굴·옷 | `AvatarVisualData.csv` |
| 시작 대원 3명 고정 코디(팔라딘·썬콜·보우마스터) | `StarterAppearanceData.csv`의 `char-*` 3행. 본체 파츠는 `AvatarPartPoolData.csv`에 등록하고 `starterCostumeId`는 표식, `oneHandRuid`는 표시에 쓰지 않는 호환 데이터다(무기는 장착 무기만, 없으면 맨손). 신규 계정 최초 지급에만 적용하며 기존 계정은 보존한다. `preview-*`는 비교 전용으로 유지(2026-10-19) |
| 랜덤 생성 아바타 후보 | `AvatarPartPoolData.csv` |
| 캐시 날개 상품명·소유 상품 | `ShopProductData.csv` |
| 캐시 날개 실제 RUID | `PresentationAssetData.csv`의 `COSMETIC.<cosmeticId>` |
| 장비 외형과 인벤토리 아이콘 | `EquipmentVisualData.csv` |
| 에너지 아이콘 | 공용 `PresentationAssetData.csv`·`PresentationAssetVariantData.csv`의 `UI.RESOURCE.ENERGY`와 `ui/HeadquartersUI.ui`의 `EnergyIcon`에 RUID `46964fa55d514bc0a76cec36bacfa6f7`를 UIBuilder로 적용. 원본은 `SourceAssets/UI/Common/Currency/energy-icon.png`; Maker의 Import Image로 등록한 금빛 결정 번개 이미지 |
| 차원결정 아이콘 | 26번 샘플 `SourceAssets/t/26_tilt_mild.png`; 적용 원본·그룹 `D3vBO` RUID는 `SourceAssets/UI/Shop/DimensionCrystal/manifest.json`에 기록한다. `GrowthItemCatalogData.csv`의 `dimension_crystal.iconImageRuid`와 `LeagueRewardChestData`·`PresentationAssetData`·`PresentationAssetVariantData`가 공용 RUID를 사용한다. 적용 PNG는 `SourceAssets/UI/Shop/DimensionCrystal/dimension-crystal-icon-26.png`; 본부·상점 편집 미리보기의 `DimensionCrystalIcon`도 UIBuilder로 같은 RUID에 맞춘다 |
| 성장 아이템 아이콘 | `GrowthItemCatalogData.csv`. 숙련의 돌과 각성석의 전용 생성 아이콘은 유지합니다. 등급 하단 띠는 이미지에 굽지 않고 실제 아이템 그리드의 `GradeFrame`에 슬롯 자체의 PixelGUIRenderer로 현재 셀에 맞게 아래 두 모서리를 둥글게 다듬은 수평 하단 띠를 그립니다. 아래 ⅓은 등급색·알파 0.96을 유지하고 위 ⅔는 밝아지면서 기존 smoothstep 잔여 투명도를 제곱해 중간 부분을 더 흐릿하게 합니다. 완전히 투명해지는 끝 지점과 아래 ⅓의 진한 구간은 유지합니다. 중첩된 도형 자식 엔티티를 사용하지 않습니다. 좌우 2px·아래 5px 여백과 아래 두 모서리의 반지름 6px 곡선을 사용하며 셀 높이의 약 15.33%를 반올림한 띠를 사용하며 상점 전체·상세·툴팁·확인·보상 행·드래그·드롭 단일 표시는 제외합니다. 아이콘 원본 크기 맞춤과 분리하며 아이콘을 틴트하지 않습니다. 색상은 `ItemGradePresentationLogic`, 생성은 `item_grade_frame_policy.cjs`, 재료·소비 아이템 등급은 `visualGrade`가 소유합니다 |
| 현재 몬스터·장착 스킬 수치·쿨다운 | `MonsterSkillData.csv` |
| 일반 고유스킬 단계별 수치 | `UniqueSkillEvolutionData.csv` |
| 구형 직업 기본 스킬·명시 입력의 호환 타이밍 | `CombatSkillData.csv` (현재 장착 소대에 미장착 액티브를 추가하지 않음) |
| 현재 몬스터·장착 스킬 효과와 연계 | `MonsterSkillData.csv`의 `parametersJson` |
| 구형 기본 스킬의 효과 트리 | `CombatEffectData.csv` |
| 던전 노드 위치·연결·그래프 변형 | `DungeonNodeData.csv`, `DungeonEdgeData.csv`, `DungeonGraphData.csv`, `DungeonGraphNodeData.csv` |
| 던전 선택 화면의 던전별 UI 패널 배경 | `PresentationAssetData.csv`의 `DUNGEON.<dungeonId>.SELECT_BACKGROUND`; `resourceType=sprite`, `rendererUsage=IMAGE_RUID` |
| 수동 탐험 지도 화면의 던전별 배경 | `PresentationAssetData.csv`와 `PresentationAssetVariantData.csv`의 `DUNGEON.<dungeonId>.MAP_BACKDROP`; 선택적 `MAP_REPEAT_BACKDROP`는 노드 카메라와 함께 움직이는 반복 배경. 두 행을 같은 원본 RUID로 맞추고 PC·Mobile variant도 갱신. `resourceType=sprite`, `rendererUsage=IMAGE_RUID` |
| 수동 탐험 지도 어둠·소대 빛 | 흰색 그림(알파 = 어둠)을 그룹 `D3vBO`에 등록(Clamp): 어둠 칸 `fog_solid` `2218594ea57d449ab22d3b9047984e88`, 마칭 스퀘어 타일 `fog_one` `179c9fa58d65402980eff80609809f48`·`fog_edge` `266eff1eaa804f6a9d8cc6c177ce9349`·`fog_diag` `962dc7d6067a4e28a18e155b2395452e`·`fog_three` `4440a343025e42c69c2c7b7134248a4e`, 빛 구멍 `light_hole` `599d97b7d0d44da7bd002f1b3119af10`, 빛 번짐 `light_glow` `17ec6254213046aabd01caefab2c4b1a`. 원본·생성 스크립트는 `Assets/UI/MapFog/`(`generate_fog.py`, `manifest.json`). RUID는 `tools/msw/builders/patch_manual_exploration_fog.cjs`의 `ART`에서 `ManualExplorationUI`에 저작한다. 색·투명도는 그림이 아니라 `ManualStyleColorData.csv`의 `MAP_FOG_*`, 크기·반경은 `ManualPresentationRuleData.csv`의 `MAP_FOG_*`로 바꾼다 |
| 수동 탐험 지도 난투 먼지 | 그룹 `D3vBO`: 먼지 `dust_wide` `8597f9972f174ce3a609085504788d86`·`dust_puff` `1faefbcc13194e85a8bbaa991f0372c3`·`dust_tall` `39b66167796c4535966fb2ce4738c27a`(모래색 그림, Codex 이미지 생성 원본을 `prepare_dust.py`로 정리), 칼 섬광 `clash_x` `016a52e362f843deacbdc376c1e48dd7`(흰색, `generate_clash.py`). 원본·스크립트·`manifest.json`은 `Assets/UI/MapBrawl/`. RUID는 `tools/msw/builders/patch_manual_exploration_brawl.cjs`의 `ART`에서 `ManualExplorationUI`의 `BrawlLayer/BrawlPrefab`에 저작한다. 색은 `ManualStyleColorData.csv`의 `MAP_BRAWL_*`, 움직임은 `ManualPresentationRuleData.csv`의 `MAP_BRAWL_*` |
| 수동 탐험 지도 랜드마크·오아시스·차원문·토글 체크박스 | 그룹 `D3vBO` sprite(2026-10-19, Codex 이미지 생성 원본을 `process_assets.py`로 128×128 투명 PNG 정리): 보스 `map_landmark_boss_v3` `fe59c7135d184048a6c0bf248ef876ed`(2026-10-21 사용자 제공 `SourceAssets/boss2.png`로 교체), 제단 `map_landmark_altar_v2` `9ca41524d1f545aa82ebad0995a80b7b`(2026-10-20 사용자 제공 `SourceAssets/boss.png`·`SourceAssets/제단.png`로 교체, 이전 RUID와 원본은 `manifest.json`의 `previous`·`raw/previous/`), 휴식 오아시스 `map_rest_oasis` `8f1c07ae19e64b15ae13e6905e9c220e`, 열린 차원문 `map_portal_open` `53f05bf1a9b544d297d80f0124134542`, 닫힌 차원문 `map_portal_closed` `9c968449386a49a88867b6d9c9dc399d`, 체크박스 `map_toggle_check_off` `ab514d7b7b614689adeeaa243eca74ac`·`map_toggle_check_on` `514a65099dc642a0b61e749d04fed1a9`, 가장자리 화살표(오른쪽을 가리킴) `map_landmark_edge_arrow` `65cd0dcd660c4305a6bf279db02e547d`. 보물상자는 리그 보상 상자 닫힘 `b6913d1e5a794c1baaa72bc6d58dd749`를 재사용한다. 원본·프롬프트·스크립트·`manifest.json`은 `Assets/UI/MapLandmarks/`. 바꿀 때는 새 그림을 등록해 `manifest.json`의 RUID를 고친 뒤 `node tools/msw/builders/patch_manual_map_landmarks_ui.cjs`를 실행하면 `ManualExplorationUI`의 `LandmarkLayer/MarkerPrefab`·`LandmarkEdgeLayer/IndicatorPrefab`·`LandmarkToggles`·`NodePrefab/RestMark`·`TacticalSupplyBtn/Icon`이 다시 저작된다 |
| 수동 탐험 노드 전리품 주머니·전리품 창·대원 장비창 | 주머니 아이콘은 공용 리소스 sprite `288ed505d45844c3b717ec9072738b64`(검색어 "주머니")를 `tools/msw/builders/patch_node_loot_ui.cjs`의 `POUCH`에서 바꾸고 빌더를 다시 실행한다(`NodePrefab/LootMark`). 전리품 창·장비창 칸은 탐험가방 칸을 복제하므로 가방 스킨을 따른다 |
| 수동 탐험 위험 감지 해골 | 공용 보라 해골 sprite `b2b2128f78f74a839ba688a3592acd03`(이벤트 실패 연출 `UI.EVENT_FEEDBACK.SKULL`과 같은 그림, 새로 가져온 이미지 없음)를 `tools/msw/builders/patch_node_danger_ui.cjs`의 `SKULL`에서 바꾸고 빌더를 다시 실행한다(`NodePrefab/DangerMark/Skull1~3`) |
| 영혼석 아이콘(붉은·푸른·녹색) | `SoulStoneRecipeData.csv`의 `iconImageRuid`(공용 리소스 마정석 sprite, 2026-10-22. 새 이미지를 임포트하면 그룹 `D3vBO`에 등록). 제작소·창고·정비하기·각인 탭이 같은 값을 읽는다 |

| 수동 탐험 지도 화면의 던전별 배경 | `PresentationAssetData.csv`와 `PresentationAssetVariantData.csv`의 `DUNGEON.<dungeonId>.MAP_BACKDROP`; `resourceType=sprite`, `rendererUsage=IMAGE_RUID` |
| 전투 배경·테마 조명 | 던전별 `COMBAT_BACKDROP` 사용. 숲은 `A_claude/02_forest.png`(`cd4c79afc9174f04bd8c54215ce5ccc6`), 협곡은 모서리 낭떠러지·넓은 중앙 암반 배경 `Assets/Backgrounds/combat-canyon-20261006.png`(`becc6a6b19f04bfd9950a498b9da2fc0`), 용암은 검은 화산암·용암 균열 배경 `Assets/Backgrounds/combat-lava-20261006.png`(`839b97f3e817445d8daaa51b9801ec22`), 설원은 `Assets/Backgrounds/combat-snow-20261006.png`(`731ff485aa6b4b079296b20b803cb078`), 유적은 `Assets/Backgrounds/combat-ruins-20261006.png`(`f39f5781cc044b2f9c0faa50b0f05a0c`), 모두 D3vBO 그룹 등록. 현재 5테마 모두 전투 전용 배경을 사용하며 PC·모바일과 모든 등급이 같은 테마 이미지를 공유. 정확한 행이 없으면 같은 테마 DUN_LOW 행을 쓰고 COMBAT_BACKDROP가 없으면 기존 MAP_BACKDROP로 대체. 노드 탐험 배경은 별도 유지. 2026-10-13부터 배치·전투 화면은 패널 없이 이 배경이 화면 전체를 덮는다(원본 비율 유지·넘치는 가장자리는 잘림). 원본 비율은 `ExpeditionPresentationRuleData.csv`의 `COMBAT_BACKDROP_ASPECT_MILLI`(가로/세로×1000, 1536×1024 그림 = 1500)이고, 비율이 다른 그림은 `COMBAT_BACKDROP_ASPECT_MILLI_<RUID 대문자>` 행을 추가한다(숲 1620×971 = 1668). 그림을 교체해 비율이 바뀌면 이 행도 함께 고친다. 피격 흔들림 여유는 같은 표의 `COMBAT_ARENA_SHAKE_BLEED`. 색은 `ManualThemeColorData.csv`, 조명 UI는 `patch_dungeon_theme.cjs`로 수정. [테마별 전투 배경 이미지 갤러리](../../../../Docs/Assets/Combat_Background_Theme_Gallery.md)에서 현재 이미지·RUID·테마별 전투 연결 규칙 확인 |
| 던전 저체력 붉은 화면 | 가운데가 투명한 흰색 비네트 480×270 PNG, 그룹 `D3vBO` RUID `cee34171458d430ab7b3da27189d5c78`(Bilinear·Clamp). 원본과 생성 스크립트는 `SourceAssets/UI/LowHealthVignette/`(`make_vignette.cjs`의 INNER·OUTER·POWER로 가장자리 폭 조절). 색·투명도는 그림이 아니라 `UIPresentationRuleData`의 `LOW_HP_VIGNETTE_*`로 바꾸며, RUID는 `tools/msw/builders/lib/low_health_vignette_ui.cjs`에서 `PartyStatusHudUI`에 저작한다 |
| 식량부족 패퇴 조리개(시야 좁힘) | 흰색 512×512 PNG, 가장자리까지 불투명하고 가운데만 부드럽게 투명한 원(투명 안쪽 5%·불투명 바깥 13%), 그룹 `D3vBO` RUID `e821fed0e8da42159d20782123b2bd87`. 원본과 생성 스크립트는 `SourceAssets/UI/TunnelIris/`(`make_iris.py`의 INNER·OUTER). 비율을 바꾸면 `SupplyBlackoutOverlayLogic`의 `IrisInnerShare`·`IrisOuterShare`도 함께 바꾸고 다시 업로드한다. 색은 런타임에 검정으로 칠하며 RUID는 `tools/msw/builders/build_supply_blackout_ui.cjs`가 `IllustratedLoadingUI/SupplyBlackout/Iris`에 저작한다 |
| 던전 이벤트 결과 좋고 나쁨 연출 | 6개 이미지가 모두 `PresentationAssetData.csv`의 `UI.EVENT_FEEDBACK.*` 행에 있다. 새로 가져온 이미지는 없다.<br>• 성스러운 빛: `HOLY_GLOW`는 D3vBO `reward-flash` `e36c1c7a05d943a8a62a28e34268c34f`, `HOLY_RAYS`는 `reward-burst` `e7f3456c1436409692f11c1a3d3454ab`<br>• 금빛: `GOLD_GLOW`는 `reward-flash`, `GOLD_STAR`는 `reward-sparkle` `e9dc50f843f94c56bb68ee6efbf393ab`<br>• 저주: `SKULL_HAZE`는 `reward-flash`, `SKULL`은 MSW 공개 리소스로 보라 해골 스킬 애니메이션 `3c279d785875440a99e57cdfd5732882`의 정지 프레임 `b2b2128f78f74a839ba688a3592acd03`이다.<br>그림은 흰색 원본이고 색은 `tools/msw/builders/patch_event_outcome_fx_ui.cjs`(`MotionOverlayGroup/EventOutcomeFx`)에서 칠한다.<br>바꾸는 방법: RUID는 CSV 행만 바꾸면 런타임이 첫 재생 때 다시 적용한다. 빌더를 다시 실행하면 저작값도 맞춘다. 타이밍·투명도는 `EventOutcomeFeedbackPresenterLogic` 속성에서 바꾼다. |
| 자동 탐험 지도 진행 아이콘 | `ui/ManualExplorationUI.ui`의 `ScreenRoot/Window/AutoProgress/Icon`을 UIBuilder로 수정. 주황색 순환 화살표 RUID는 `dbf7486b22c1471ba0d68d59d3c637fc` (`sprite`, 그룹 `D3vBO` 등록). 투명 PNG 원본: `Assets/UI/AutoExploration/auto-cycle-orange.png`. `AUTO` 글자는 별도 Label이며 회전하지 않는다 |
| 수동 탐험 미니게임 장식 | `tools/msw/builders/patch_exploration_minigames_ui.cjs`가 `ui/ManualExplorationUI.ui`의 `MiniGamePopup` 아래 황동 프레임·다이얼·안전 경로·화살을 Polygon/Line/Sprite GUI로 구성. 채광은 팝업 그림·GameWell·큰 프레임을 숨겨 뒤의 UI.SCENE_* 배경과 발판을 노출하고 다른 미니게임에서는 창을 복원한다. 플레이어·커서·예고선·바늘 끝·범례는 게임 정보이므로 엔티티 수를 줄이기 위해 삭제하지 않는다. `patch_manual_exploration_entity_budget.cjs`는 시각 요소를 보존하고 안내 16개의 로케일 연결만 적용한다. 자물쇠의 헤더·범례 카드·하단 패널(2026-10-16부터 남색·은색·시안 테마, 공용 황동 프레임·리벳은 자물쇠 진행 중에만 숨김)은 `patch_lockpick_polish_ui.cjs`가 `LockPanel` 아래 작성하며, 런타임 색 띠는 `ManualExplorationLockPresenterLogic.DrawDial`이 실제 판정 각도로 그린다. 채광의 황동·청록 헤더·중앙 모서리와 940×204 하단 패널은 `patch_mining_polish_ui.cjs`가 `MiningPanel/Decor`·`Footer` 아래 작성한다. A안은 진행률·타격 횟수, 864×18 진행 막대, 480×88 내려치기 버튼을 배치하고 PC용 `ActionButton/MiningKeycap`으로 SPACE 안내를 통합한다. A/B 공용 그림자는 `OreArt/Shadow`(308×30, 불투명도 22%)로 옮겨 광물 단계 스프라이트 뒤에 표시하며, 광물 재생성 빌더는 이 자식을 보존한다. 채광 타이밍 게이지는 `patch_mining_orbit_ui.cjs`의 `applyBar`가 광물 아래 일자 막대 `MiningPanel/Bar`(프레임 600×40·트랙 568×22·구간 4개·바늘)를 1×1 PixelGUIRenderer로 작성하고 이전 ¼ 도넛 `MiningPanel/Arc`를 삭제한다(2026-10-15). 색은 `ManualExplorationMiningArtLogic.PaintBarChrome`·`DrawBarZone`이 실행 중에 칠하며, 막대 위치(A y=-172·B y=-158)는 `ManualExplorationMiningPresenterLogic.Begin`이 정한다. 캐릭터의 네 방향 이동은 유지하고 막대는 고정한다. 채굴 아바타의 곡괭이는 메이플 아바타 무기 `곡괭이`(`18a44a9f39a94633b56902492e5b7da6`, 두손무기)이며 `applyMinerPickaxe`가 `Miner/Avatar` 의상에 넣는다. 다른 곡괭이로 바꿀 때는 `swingT1`·`walk2` 프레임이 있는 아이템인지 확인한다(`Pickaxe` `54a842df…`처럼 그려지지 않는 아이템이 있다). 위치는 `ManualExplorationMiningPresenterLogic.PlaceStatus`와 함께 관리하며 공용 컨트롤 위치는 종료 시 복원한다. 비교용 B안(숯·주황 현판/눈금 레일/분할 하단)은 `patch_mining_variant_b_ui.cjs`가 같은 skin으로 `MiningPanel/DecorB`·`FooterB` 아래 숨김 상태로 작성하고 `MiningUIVariant = "B"`일 때만 켠다. 채광 광물은 `patch_mining_ore_sprites.cjs`가 등록된 PNG 4장을 `OreArt/Stage1~4`의 390×390 Simple·비율 유지 스프라이트로 적용한다. 원본·프롬프트·D3vBO 등록 RUID는 `output/imagegen/ore-break-stages-20261012/manifest.json` 및 같은 폴더에서 관리한다. `SetOreProgress`가 온전함(0%)→잔금(0% 초과~50% 미만)→큰 균열(50% 이상~100% 미만)→파편(100%)을 선택하고 완료·취소 시 1단계로 복원한다. 공용 패널 skin `2860136c06ab075439721c027de365af`과 진행 fill `de1380bc4dda462a81801d6c31f252ba`(공용 `ui_solid_strip_policy.cjs` 적용)을 사용하며 테마 배경 리소스는 아래 UI.SCENE_* 항목에서 따로 관리 |
| 실제 월드 맵 배경·타일·오브젝트·NPC·포털 | `map/map01.map`을 Maker 또는 MapBuilder로 수정; 먼저 아래 인벤토리 명령으로 대상 path와 RUID 확인 |
| 화면 테마 파츠(Blue Soft Volume) 교체 | `Docs/Assets/HomeBlueSoftVolumeAssets.json`의 등록 RUID와 해당 화면 빌더(`patch_home_blue_soft_volume.cjs`, `patch_remaining_blue_soft_volume.cjs`, `patch_member_detail_blue_soft_volume.cjs`, `patch_warehouse_blue_soft_volume.cjs`, `patch_maintenance_blue_soft_volume.cjs`, `patch_mailbox_blue_soft_volume.cjs`, `patch_settings_blue_soft.cjs`, `patch_scout_fullscreen_blue_soft.cjs`, 레이아웃 정렬 빌더 `patch_objectives_layout_blue_soft.cjs`(임무·업적)·`patch_maintenance_gallery_height.cjs`(정비 목록 높이)·`patch_warehouse_layout_blue_soft.cjs`(창고)·`patch_clinic_beds_blue_soft.cjs`(치료소 병상·대원 선택 버튼)·`patch_dispatch_layout_blue_soft.cjs`(탐험 출발)·`patch_ui_tour_toolbar.cjs`(UI 둘러보기 도구 버튼)·`patch_mailbox_layout_blue_soft.cjs`(우편함 하단 줄), 레거시 화면 입체 파츠 교체 `patch_auto_exploration_blue_soft.cjs`(자동탐험 설정, 전략 버튼은 `UI.BLUE_BUTTON_SAFE.SECONDARY/ACCENT`; `UI.AUTO_STRATEGY.*`는 공용 팝업의 던전 원본 스킨이라 바꾸지 않음)·`patch_combat_report_blue_soft.cjs`(전투 분석), `patch_league_entry_blue_soft.cjs`(리그 출전 편성), `patch_profile_layout_blue_soft.cjs`(원정대 이름·마크), `patch_dialog_participants_layout.cjs`(대화창 초상 위치, 좌표만), `patch_league_results_blue_soft.cjs`(리그 경기 결과·순위 전환), `patch_support_inquiry_blue_soft.cjs`(문의하기·문의함), `patch_magic_engraving_layout.cjs`(마법 각인 타일·헤더 배치), 공용 그룹인 `patch_skill_loadout_blue_soft.cjs`·`patch_skill_choice_blue_soft.cjs`는 실행 뒤 `complete_non_dungeon_blue_sky.cjs --shared-only`로 카탈로그 재생성)를 수정하고 UIBuilder로 `.ui`를 갱신. 선택 상태는 색 틴트가 아니라 전용 파츠 RUID로 표현하고, 원본 SVG/PNG는 `SourceAssets/redesign/ui-parts-v1/`에 보존하며 생성 스크립트는 `create_home_reference_surfaces.cjs`다 |
| 대원 상세 능력치 레이더의 격자·축선·값 윤곽선 색/두께 | `ExpeditionMaintenancePresenterLogic.RenderRadarStrips`(런타임 스프라이트). 선 이미지는 `PresentationAssetData.csv`의 `UI.SOLID_STRIP.RECT`(불투명 단색 사각형, `UI.HUB_SNAPSHOT.RESOURCE_27`과 같은 RUID)이며 색은 코드의 틴트로 정한다. 네이티브 Line/Polygon GUI 렌더러는 이 월드에서 그려지지 않으므로 그쪽을 고쳐도 화면이 바뀌지 않는다 |
| 대원 상세 별 등급·눈금 문구·하단 버튼 줄, 갤러리 카드 초상/이름, 교관 정보 패널 배치 | `node tools/msw/builders/patch_member_detail_feedback.cjs` |
| 짧은 사각 블루 버튼(9분할 안전 축소본) 교체 | `SourceAssets/redesign/ui-parts-v1/build-slice-safe-buttons.py`로 64×72 PNG(경계 28px)를 다시 만들고 그룹 `D3vBO`에 등록한 뒤 `HomeBlueSoftVolumeAssets.json`의 `button-*-safe`(원본 `replaces` 포함)와 `PresentationAssetData.csv`의 `UI.BLUE_BUTTON_SAFE.*` RUID를 함께 바꾼다. 사용처 전환·검사는 `node tools/msw/builders/migrate_slice_safe_buttons.cjs [--check]` |
| 새 대원 계약 연출 그림(봉투·찢김 띠·밀랍 봉인·계약서·초상 틀·등급 리본·도장·서명·손 안내·종이 조각·방사광·속도선 등 17종) 교체 | `SourceAssets/redesign/ui-parts-v1/assets/recruit/src/render_recruit.py`로 `recruit-*.png`를 다시 만들고 그룹 `D3vBO`에 등록한 뒤 `HomeBlueSoftVolumeAssets.json`의 `recruit-*` RUID를 바꾸고 `node tools/msw/builders/build_recruit_reveal_ui.cjs`를 실행한다. 17종 모두 Bilinear·Clamp·중앙 피벗이며 9분할이 없다. 소리 RUID는 `AudioCueData.csv`의 `RECRUIT_*` 행 |
| 아이템 획득 오버레이 그림(광채 띠·방사광·섬광·카드·카드 후광·리본·반짝임·광택) 교체 | `SourceAssets/redesign/ui-parts-v1/assets/reward/src/render_reward.py`로 `reward-*.png`를 다시 만들고 그룹 `D3vBO`에 등록한 뒤 `HomeBlueSoftVolumeAssets.json`의 `reward-*` RUID를 바꾸고 `node tools/msw/builders/build_reward_acquire_ui.cjs`를 실행한다. `reward-card`만 9분할 경계 48, 나머지는 Bilinear·중앙 피벗 |
| 선택 카드 금색 테두리(등급 띠 위 `SelectionRing`) 교체 | `SourceAssets/redesign/ui-parts-v1/assets/widgets/slot-selected.png`의 크림 바탕·광택을 가운데에서부터 지워 테두리만 남긴 `slot-selected-ring.png`를 그룹 `D3vBO`의 같은 RUID `bed90e4deda541af9e8d5c6c61dcbe8b`에 데이터 교체로 올리고 `HomeBlueSoftVolumeAssets.json`의 `slot-selected-ring` 버전을 바꾼다. `slot-selected`(`UI.BLUE_SOFT_CARD.SELECTED`)를 바꾸면 이 링도 같은 원본에서 다시 만든다. Bilinear·Clamp·중앙 피벗·9분할 없음, `ExpeditionMaintenanceUI`의 장비 선택창·창고 장비·성장 아이템 셀 템플릿이 사용 |
| 리그 경기 보물상자 그림(닫힘·열림) 교체 | 2026-10-12 선택 시안 5번(매끈한 금장·나무·파란 보석 방패)의 닫힘·열림 한 쌍. 원본·프롬프트는 `Assets/UI/LeagueChest/raw/`, 가공은 `Assets/UI/LeagueChest/process_assets.py`(열림 하단 정렬 후 공통 크롭, 400×368 투명 PNG), 등록 정보는 `Assets/UI/LeagueChest/manifest.json`. 그룹 `D3vBO` sprite: 닫힘 `league_chest_shield_closed` `b6913d1e5a794c1baaa72bc6d58dd749`, 열림 `league_chest_shield_open` `a43a20b4e5054562a3c46aae21c8b169`. `PresentationAssetData.csv`의 `UI.LEAGUE_CHEST.CLOSED`·`OPEN`을 바꾼 뒤 `node tools/msw/builders/patch_league_chest_opening_ui.cjs`를 실행하면 `LeagueMatchSettlementUI` 상자 3개가 다시 저작된다. 개봉 빛·광선은 새 이미지 없이 기존 `reward-flash`(`UI.LEAGUE_CHEST.GLOW`)·`reward-burst`(`UI.LEAGUE_CHEST.RAYS`)를 재사용한다. 연출 시간은 `UIPresentationRuleData`의 `LEAGUE_CHEST_*` |

## 던전 UI 스킨 (2026-10-02)

던전 진입부터 탐험 종료까지 쓰는 수동 탐험 HUD 부품이다. 숲·설원·유적·용암·협곡 테마별 14개와 공용 11개(손실 슬롯, 금·적·녹 칩, HP·위험 HP·식량 게이지, 이동 가능·미확인·보스 노드, 바탕 질감)를 합쳐 81개다. 모두 그룹 D3vBO에 `DE_UI_DungeonSkin_<THEME>_<ROLE>` 또는 `DE_UI_DungeonSkin_<ROLE>` 이름으로 등록했다.

- 원본: `Assets/UI/DungeonSkin/parts.mjs`(SVG 정의)를 `export.mjs`로 PNG(`<theme>/`, `generic/`)로 내보낸다. 모서리 금속판·풀 장식은 넣지 않고, 설원만 눈 덮인 테두리를 둔다.
- RUID 기록: `node Assets/UI/DungeonSkin/record-ruid.mjs UI.DUNGEON_SKIN.<THEME>.<ROLE>=<ruid> ...`로 `manifest.json`에 기록한다. 9분할 border는 `manifest.json`에 있는 값을 `asset_update_resource_storage_info`로 같이 등록한다. 등록할 때 `filter_mode=Bilinear`, `wrap_mode=Clamp`, 피벗 0.5를 쓰고, 질감 타일만 `Repeat`로 둔다.
- 카탈로그 반영: `node tools/msw/builders/generate_dungeon_ui_skin.cjs --publish`가 `PresentationAssetData.csv`·`PresentationAssetVariantData.csv`의 `UI.DUNGEON_SKIN.*` 행과 `DungeonUISkinCatalogLogic.mlua`(팔레트·역할·바인딩)를 생성한다. 부품이 빠진 테마는 ready 목록에서 제외되고 숲으로 대체된다.
- 바인딩 대상 경로를 바꾸려면 위 생성기의 `BINDINGS`를 수정한다. 런타임 동작은 부록 16 §6 "던전 UI 스킨"을 따른다.

## 광맥·일반 이벤트 장면 배경 (2026-10-05)

Maker Play 홈의 **배경 시연**에서 5변형×광맥/이벤트 구성을 비교한다. `tools/msw/builders/build_background_showcase.cjs`는 홈 진입 버튼과 독립 시연 UI를 생성하고 공용 `addLandscapeStages`를 사용한다. RUID 교체 뒤 실제 탐험 UI와 시연 UI를 각각 재생성한다. 화면 문구는 `LocaleOperationsData.csv`의 `ui.background_showcase.*`와 `LocalizedUIBindingData.csv`에서 관리한다.

`PresentationAssetData.csv`와 `PresentationAssetVariantData.csv`의 `UI.SCENE_<variant>.<slot>` 35키를 함께 수정한다. variant는 FOREST/LAVA/CANYON/SNOW_FOREST/RUINS의 5개이며 PC/mobile은 같은 sprite를 쓴다. SNOW/GLACIER는 광맥·소대·이벤트 모두 SNOW_FOREST를 사용하고 UNDERWATER는 CANYON으로 표시한다. 설원 B는 제거했다. 지도·배치 전투의 MAP_BACKDROP와 독립이다. 채광·소대 접근·일반 이벤트 진입은 현재 Run의 dungeonId를 우선해 장면을 다시 선택한다. 미니게임 테스트도 서버 미리보기 theme에 같은 장면을 사용하며 종료 시 이전 배경·발판 상태를 복원한다. 채광 타이밍 화면은 MiniGamePopup의 불투명 그림·GameWell을 숨겨 이 장면을 배경으로 노출한다. 다른 미니게임의 창은 런타임에서 복원하며 patchMiningBackdrop이 재생성 기본값을 유지한다.

배치는 `tools/msw/builders/patch_manual_activity_landscapes.cjs`가 소유한다. 숲·용암·설원 A의 기존 이미지·좌표·크기를 유지하고 설원 B를 시연 탭·실제 장면·카탈로그에서 제거했다. SNOW/GLACIER는 광맥·소대 접근·일반 이벤트 모두 SNOW_FOREST를 선택한다. 협곡은 양쪽 황갈색 암벽 사이의 하늘 공간과 오른쪽 목재 계단·밧줄·해골로 구성한다. 유적은 중앙 회녹색 성채의 전면·탑·층별 돌 띠, 양옆 바위 돌출부, 왼쪽 돌계단·목재 지지대, 오른쪽 아치로 구성한다. 협곡·유적의 8열×4줄 돌무더기 바닥을 제거하고 평평한 윗면 SURFACE 12개와 연속 암반 FLOOR 11개로 교체했다. 암반의 투명 측면은 개별 마스크로 잘라 접합부의 빈틈을 없애고 반전 경계를 맞춘다. 실제 원본 sprite는 투명 마스크 아래 Artwork이며 ApplyLandscapeSprite가 Ground 자식 이름의 슬롯을 읽어 FLOOR/SURFACE를 각각 조회한다. 지면은 장식보다 앞에서 그리며 광맥 y=-310·소대 y=-120과 이벤트/제단 숨김·복원 규칙을 유지한다. 발판은 UI 장식이며 물리 Foothold가 아니다. 이벤트 일러스트는 왼쪽 742×495 영역 전체를 채우며 중앙 (-276,-75)에 표시한다. RUID별 출처·현재 검증 범위는 `Docs/plan/Battle_Mining_Background_RUID_Catalog_20261005.md`를 따른다.

## 수동 탐험 반복 배경 (2026-10-01)

숲 `10_soft_patchwork`, 설원 `03_rock_pockets`, 유적 `05_marble_cells`, 협곡 `10_soft_terraces`, 화산 `06_solid_vents`를 각 테마의 LOW/MID/UP/TOP 던전에 적용한다. 협곡은 저장 호환 ID `UNDERWATER`, 화산은 `LAVA`를 사용하며 전체 20개 던전의 두 배경 슬롯과 PC·Mobile variant가 같은 선택본을 조회한다. 파일·RUID·D3vBO 그룹 등록 내역은 `SourceAssets/MapBackdropTopDownAB_20260929/GameSelectedTerrain_20261001/manifest.json`에 보존한다. `SELECT_BACKGROUND`는 별도 선택 화면 자산이다. `MAP_REPEAT_BACKDROP`가 없는 던전은 고정 배경을 유지한다. 9개 지형 sprite는 `patch_manual_terrain_backdrop.cjs`가 기존 `GraphClip` 아래 생성하며 전체 탐험 UI 빌더에서도 호출한다. 그림을 교체할 때 CSV 두 슬롯과 variant를 함께 바꾼다.

## 현재능력·잠재력 별 자산

그룹 D3vBO에 등록한 투명 생성 PNG를 `Assets/UI/AbilityStars/`에 보존한다. `ability-gold.png`는 금색 현재능력 sprite(`7102777f94964bd4802c8156f51fe615`), `potential-outline.png`는 잠재력 윤곽 sprite(`03dd6424b4bf4562a370392b38900db8`)다. `manifest.json`은 파일·RUID·그룹 소유권을 기록한다. 교체 시 `PresentationAssetData`의 `UI.CHARACTER_ABILITY.GOLD`·`OUTLINE`과 빌더의 초기 RUID를 함께 갱신한다.

한 별마다 바탕 윤곽·잠재력 밖의 짙은 실루엣 `Unavailable`·회청색 잠재력 윤곽·금색 현재능력 채움을 겹친다. `Unavailable`은 금색 별 sprite에 0.24 틴트를 곱하고 오른쪽 채움(FillOrigin=1)을 사용한다. `Potential`의 RGB 틴트는 (0.45,0.52,0.62)로 밝은 패널에서도 대비를 확보한다. 잠재력 밖 실루엣은 오른쪽 경계 보정을 사용하며 100 잠재력에서는 숨긴다. 기존 배치를 보존한 대비 갱신은 `node tools/msw/builders/author_character_ability_stars.cjs --contrast-only`로 적용한다. 두 sprite의 캔버스·별 위치·외곽 모양을 맞춰야 한다. 현재 PNG 폭은 1254px이며 별 그림의 좌측은 87px, 유효 폭은 1080px이다. 부분 별은 이 범위로 FillAmount를 보정해 투명 여백 때문에 1이 보이지 않거나 19에서 꽉 차는 현상을 막는다. 교체 시 manifest와 `CharacterAbilityStarPresenterLogic`의 `StarCanvasWidth`·`StarArtLeft`·`StarArtWidth`, 자산 미리보기 `Assets/UI/AbilityStars/index.html`을 함께 갱신한다. `SpriteGUIRendererComponent`는 Simple 바탕과 Horizontal Filled 자식을 사용하며 raycast를 끈다. 폭을 축소해 별 모양을 변형하지 않는다. 원본 UI·테마를 재생성한 다음 `node tools/msw/builders/author_character_ability_stars.cjs`를 실행하고 Maker Refresh로 반영한다.

## 원정대 관리 세부 스탯 아이콘 (2026-09-12)

`node tools/msw/builders/patch_maintenance_character_profile.cjs`가 캐릭터 탭 확대 배치와 아래 아이콘을 UIBuilder로 적용한다. `ui/ExpeditionMaintenanceUI.ui`의 `ScreenRoot/Window/CharacterTab/DetailPanel/DetailedStats/Row1..10/Icon`이 표시 위치다. 모두 공식 MSW 검색·상세 조회와 원본 이미지 확인을 마친 32×32 `sprite`이며, `ImageRUID`에 직접 적용한다. 2026-09-15부터 상세 배치는 `UIUX_Maintenance_Detail_Plan.html`의 C2를 따르므로 원본 UI 재생성 시 이전 전체 배치를 그대로 재적용하지 않는다. 아이콘 교체 범위만 반영한다. 교체 시 빌더의 `icons` 배열과 이 표를 함께 갱신한다.

| 행 | 세부 스탯 | RUID |
|---|---|---|
| 1 | 물리공격력 | `471169fe552a4ecb98802b42cacfb4d5` |
| 2 | 마법공격력 | `59184bbb6ff54f709613088271ef3248` |
| 3 | 물리방어력 | `f7b8fd9fe52f43d78e25ef9695eeb046` |
| 4 | 마법저항력 | `4f157bfbe39a499482ef4ef35f54684c` |
| 5 | 치명타 확률 | `871195d996f34cae92088b733097c70a` |
| 6 | 회피율 | `08818e83a57f4b379229632220e60fb4` |
| 7 | 화염 공격력 | `03c93bcb39454e75a31254f0381bfda9` |
| 8 | 빙결 공격력 | `16071c48ac6f47608f3c97146138afa5` |
| 9 | 바람 공격력 | `d2af27e7aaa54d37b417c9133168bee3` |
| 10 | 대지 공격력 | `45093c8b81af43fc81384a23bed84675` |

## 월드 맵 에셋을 한눈에 찾기

프로젝트 루트에서 `node tools/msw/inventory/asset_inventory.cjs map01 --summary`를 실행하면 MapBuilder가 현재 맵을 읽어 가장 많이 재사용된 에셋 10개와 다음 요약을 JSON으로 보여 줍니다. 특정 모델이나 RUID의 전체 사용처를 찾을 때는 `--summary`를 빼고 `--model=mapobject` 또는 `--ruid=<32자 RUID>`를 붙입니다.

- `tileMapMode`, 중력, 엔티티·foothold 수
- 반복 사용 중인 `modelId`와 배치 개수
- 모든 `SpriteRUID`, `TileSetRUID`, `TemplateRUID` 등의 사용 개수
- 각 RUID를 쓰는 대표 엔티티 path 3개

현재 `map01`은 MapleTile(`TileMapMode=0`)이며 루트·단색 Background·SpawnLocation만 남긴 UI용 맵입니다. 중력은 0이며 레이어·타일·발판·로프·NPC·포털은 제거했습니다. 전체 반복 인스턴스를 바꿀 때는 원본 모델을, 특정 한 곳만 바꿀 때는 출력된 엔티티 path의 인스턴스를 수정합니다. `.map` JSON을 직접 고치지 말고 Maker 또는 MapBuilder를 사용합니다.

## 스킬 하나를 한눈에 찾기

`node tools/msw/inventory/skill_inventory.cjs --summary`는 등급·종류별 개수와 무결성 문제만 짧게 출력합니다. `--id=skill_power_strike`처럼 안정 `skillId`를 넘기면 정의·표시명·등급·쿨다운·레거시 별칭·아바타 액션·효과/투사체 RUID·실시간 전투 타이밍과 효과 노드 수가 한 JSON에 나옵니다. 인자 없이 실행하면 모든 스킬을 출력합니다. `issues`가 비어 있지 않으면 Definition/Presentation/Visual 중 누락되거나 표시명이 어긋난 것이므로 새 스킬을 출시하지 않습니다.

공통 프레젠테이션 RUID만 교체할 때는 기존 `assetKey`/`logicalAssetKey`, `category`, `ownerId`, `slot`, `resourceType`, `rendererUsage`, `preloadGroup`을 유지합니다. PC/mobile 공통 교체는 `PresentationAssetVariantData.csv`의 두 RUID와 `PresentationAssetData.csv`의 fallback `ruid`를 함께 맞추고, 모바일만 다르게 쓸 때는 `mobileRuid`만 바꿉니다. 장비 무기는 `EquipmentVisualData.csv`가 유일한 외형 원본입니다. `avatarItemRuid`는 검증된 avataritem이어야 하고, `avatarSlot`은 실제 MSW category(`weapon`→`ONE_HANDED_WEAPON`, `twohandweapon`→`TWO_HANDED_WEAPON`)와 일치해야 하며, `iconImageRuid`는 `thumbnail://` + 같은 RUID입니다. CSV 열은 `templateId,legacyAlias,avatarItemRuid,avatarSlot,iconImageRuid,rendererContract,equipmentLevel` 여섯 개뿐이고 무기 행에도 액션 매핑 열은 없습니다. UI 아바타 기본 공격은 `AvatarMotionPresenterLogic:PlayBasicAttack`이 장착 무기의 템플릿 ID 키워드(SWORD·GREATSWORD·DAGGER·MACE·HAMMER·SPEAR·BOW·WAND·STAFF·ROD·FOCUS, 서버 사거리 규칙과 동일)로 동작을 고릅니다. 키워드가 없는 무기(예: `*_blade`)는 슬롯에 따라 한손/양손 휘두르기가 됩니다. 새 무기를 추가하면 templateId에 무기 종류 키워드를 넣어야 맞는 동작이 나옵니다. MSW Attack 프리셋은 무기와 관계없이 `alert`만 재생하므로 쓰지 않으며, 역할 기반 fallback도 쓰지 않습니다. 변경 후 Maker에서 Refresh하고 `DE-ASSET CATALOG_READY`, `DE-ASSET VARIANT_READY`, `DE-ASSET PRESENTATION_BOUND`, `DE-PH10 CONTENT_OK`, `DE-ARCH PROJECT_READY` 로그를 확인합니다.

## 무기 리소스 승인 표 (수리 계획 §11)

> ⚠️ `attackMotionProfile`·`testedAction` 두 열은 **과거 기록**입니다. 그 시절에는 프로젝트가 무기→스프라이트
> 액션 매핑을 직접 들고 있었지만 지금은 MSW가 소유하며, `EquipmentVisualData.csv`에 해당 열이 없고
> `audit_avatar_motion_contract.cjs`가 재도입을 실패로 잡습니다. 새 무기를 추가할 때 이 두 열은 채우지
> 않아도 되고, 어떤 코드도 읽지 않습니다. 살아 있는 열은 `templateId`·RUID·`category`·`slot`과 승인 상태입니다.

| templateId | gameName | officialResourceName | RUID | category | slot | attackMotionProfile (과거) | metadataApproved | visualApproved | testedAction (과거) |
|---|---|---|---|---|---|---|---|---|---|
| wp_rust_sword | 녹슨 철검 | Broken Sword | 26f4b8cab38042fd9faeeed5ab390814 | weapon | ONE_HANDED_WEAPON | ONE_HAND_SLASH | ✅ | 🟡 | swingO1 |
| wp_hunter_shortbow | 사냥꾼 단궁 | Beginner Bowman's Bow | 89836b97bcbc4cb4b7e7973c09933534 | twohandweapon | TWO_HANDED_WEAPON | BOW | ✅ | 🟡 | shoot1 |
| wp_ash_wand | 잿빛 완드 | Metal Wand | 83fb3aa0ec924e01bea17901b5320e26 | weapon | ONE_HANDED_WEAPON | MAGIC_ONE_HAND | ✅ | 🟡 | swingO2 |
| wp_scout_dagger | 길잡이 단검 | Iron Dagger | 11ccce1ca9224050897b2d59fe14a3bf | weapon | ONE_HANDED_WEAPON | ONE_HAND_STAB | ✅ | 🟡 | stabO1 |
| wp_guard_mace | 보초 철퇴 | Amaranthine Mace | 69a7b34c5cb24096815fe57c839577e0 | weapon | ONE_HANDED_WEAPON | ONE_HAND_BLUNT | ✅ | 🟡 | swingO1 |
| wp_spark_rod | 돌풍 막대 | VIP Wand | 1d639e715ef94d688825798897380609 | weapon | ONE_HANDED_WEAPON | MAGIC_ONE_HAND | ✅ | 🟡 | swingO2 |
| wp_frost_spear | 서리창 | Azure Spear | 9c1b15df931049939eed5ba862fb48ac | twohandweapon | TWO_HANDED_WEAPON | TWO_HAND_STAB | ✅ | 🟡 | stabT1 |
| wp_mercenary_greatsword | 용병 대검 | Two-handed Sword | ca497c7d10034021a40d64e880bae4ae | twohandweapon | TWO_HANDED_WEAPON | TWO_HAND_SLASH | ✅ | 🟡 | swingT1 |
| wp_runic_wand | 룬 완드 | Elemental Wand 1 | cacbebafaa7d41e18b6e65dae4e2a39a | weapon | ONE_HANDED_WEAPON | MAGIC_ONE_HAND | ✅ | 🟡 | swingO2 |
| wp_eagle_longbow | 매눈 장궁 | Battle Bow | 0b85f005a25241189d274e61c5df0cdd | twohandweapon | TWO_HANDED_WEAPON | BOW | ✅ | 🟡 | shoot1 |
| wp_flame_blade | 화염 장검 | Blazing Sword | b788d232966444309ab2aacbf18ccb4f | weapon | ONE_HANDED_WEAPON | ONE_HAND_SLASH | ✅ | 🟡 | swingO1 |
| wp_plague_staff | 대지 지팡이 | Skull Staff | 6b1ddc08dd1e49c0ac47cff7b5b3cc85 | weapon | ONE_HANDED_WEAPON | MAGIC_ONE_HAND | ✅ | 🟡 | swingO2 |
| wp_thunder_hammer | 질풍 망치 | 雷神之錘 | 5c301c88a8144e9a9a43f0b97f854ea7 | twohandweapon | TWO_HANDED_WEAPON | TWO_HAND_BLUNT | ✅ | 🟡 | swingT1 |
| wp_shadow_twinblade | 그림자 쌍검 | Raven's Wing | 43195cca18eb4ed594778f2ff7af205f | twohandweapon | TWO_HANDED_WEAPON | TWO_HAND_SLASH | ✅ | 🟡 | swingT1 |
| wp_guardian_blade | 수호자의 검 | Adventurer's Sword | ffda73c2f0ca4a6ca82434436663a001 | weapon | ONE_HANDED_WEAPON | ONE_HAND_SLASH | ✅ | 🟡 | swingO1 |
| wp_frost_archon_staff | 서리군주 지팡이 | Ice Flower | d528e056626a417cb48189d6730a5b03 | twohandweapon | TWO_HANDED_WEAPON | MAGIC_TWO_HAND | ✅ | 🟡 | swingO2 |
| wp_volcanic_greatsword | 화산심장 대검 | Flame Tongue | cb10a77628914be2b25270f649f781d3 | twohandweapon | TWO_HANDED_WEAPON | TWO_HAND_SLASH | ✅ | 🟡 | swingT1 |
| wp_tempest_longbow | 폭풍 장궁 | Override Longbow | 4001ccb061234b92ad15aea65a176a63 | twohandweapon | TWO_HANDED_WEAPON | BOW | ✅ | 🟡 | shoot1 |
| wp_worldroot_blade | 세계수 검 | 樹靈之劍 | 118c9207af9a4c52a5e601760420d586 | weapon | ONE_HANDED_WEAPON | ONE_HAND_SLASH | ✅ | 🟡 | swingO1 |
| wp_starfall_focus | 성락 핵 | AbsoLab Shining Rod | b2718453e1fc42279fabe73b74b8938e | weapon | ONE_HANDED_WEAPON | MAGIC_ONE_HAND | ✅ | 🟡 | swingO2 |

`metadataApproved=✅`는 2026-08-12 공식 검색/상세에서 존재·avataritem·category를 재확인했다는 뜻입니다. `visualApproved=🟡`는 실제 게임 화면의 최종 외형만 사용자 육안 승인을 기다린다는 뜻입니다. 의미가 약했던 역병/뇌광/쌍검/화산/폭풍/세계수 6종은 공식 이름과 category가 더 직접적인 후보로 교체했으며, 썸네일·장착 RUID·slot·profile도 함께 갱신했습니다.

전체 절차는 `Docs/Asset_Management_Guide.md`를 참고합니다.

수치·확률·비용·시간·저장 스키마를 바꾸려면 같은 폴더의 `DATA_EDIT_HERE.md`에서 도메인별 원본 CSV를 먼저 찾습니다.

아바타 후보 수와 보유 날개 이름은 서버의 `appearanceOptions` DTO로 자동 투영됩니다. 피부색·귀 모양·헤어·얼굴·얼굴 장식·눈 장식·귀걸이·모자·상의·한벌옷·하의·장갑·신발·망토 후보를 추가하거나 날개 상품을 교체할 때 `CharacterDetailUILogic.mlua`에 후보 수를 하드코딩하지 마세요. 일반 `cape`와 캐시 날개는 같은 Cape 슬롯을 사용하며 날개 선택 시 날개 RUID가 우선합니다. 외형 방문 기록은 날개의 목록 위치 대신 cosmetic ID를 사용하므로 후보 순서를 바꾸어도 같은 ID를 복원합니다. 해당 ID를 보유 목록에서 제거하면 방문 복원은 날개 없음으로 처리합니다.

### 배치 전투 표시 (2026-09-11 통합 기준)

현재 고유 스킬은 `UniqueSkillEvolutionData.csv`, 몬스터 스킬은 `MonsterSkillData.csv`의 `casterRuid`·`hitRuid`를 사용합니다. `PowerStrikeChargeEffect`와 `PowerStrikeEffect`는 액티브 연출 공간이며 `StartSkillEffects`가 아바타 Onetime 시작 신호에 맞춰 재생합니다. 이펙트는 자체 네이티브 종료 이벤트에서 숨기며 아바타 동작 종료만으로 끊지 않습니다. 패시브는 서버의 `UNIQUE_EFFECT` 신호를 받아 `PlayPassiveEffect`에서 별도로 복제·재사용하는 UI 스프라이트로 재생합니다. 마나 없이 발동하며 액티브·평타 모션을 바꾸지 않습니다. 상시 능력치는 `iconRuid` 아이콘을 유지합니다. 같은 시전자·스킬·대상의 반복 연출 간격은 0.75초, 동시 공간은 유닛당 최대 8쌍이며 사망·화면 종료에는 복제 노드와 구독을 해제합니다. `SkillSourceAnimationData.csv`는 과거 원본 스킬 호환 자료입니다. UI 노드 배치는 UIBuilder로 수정합니다.

보드 배우는 기존 아바타 외형과 몬스터 visual 자산을 재사용합니다. 육각 칸·배치 강조·경기장 배경은 `ExpeditionPresentationUI.ui`의 `SpriteGUIRendererComponent`로 Auto Battler 원본 스프라이트를 표시합니다. PixelGUI 생성 강조는 제거됐습니다. 자산·크기 기준은 `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md` §6.9를 따릅니다. 이전 횡스크롤 무대는 실행하지 않으며, 기존 피해 숫자 자산은 보드에서 재사용합니다. 스킬 투사체·타격 클립은 시전별 독립 보드 이펙트로 재생하고 충돌 시점에 피해 숫자·HP·사망을 반영합니다. 타격 이펙트는 배우 사망 후에도 마무리하며 화면 이탈 시 정리합니다.

56칸 보드의 드롭 아이콘은 `GridSurface/DropFx/IconTemplate`을 복제합니다. 템플릿은 `enable=true`, 스프라이트 알파 0, `RaycastTarget=false`로 작성합니다. 비활성 템플릿은 이번 Maker 실행에서 엔티티 조회·바인딩이 되지 않았습니다. 생성된 아이콘의 색상은 `UIFloatingIconFxLogic:PlayDrop`이 복원하며, `PlacementCombatPresenterLogic`은 배우 위·텍스트 아래에 드롭 레이어를 배치하고 화면 종료 시 복제본을 정리합니다. UI 구조 변경은 UIBuilder로 수행합니다.

보드의 몬스터 사망도 `MonsterVisualData.csv`의 `dieRuid`·`dieSfxRuid`를 재사용합니다. `BeginDeath`에서 드롭과 사망 클립을 시작하고, 짧게 유지한 뒤 렌더러 알파를 낮춥니다. 아군·라이벌은 `MapleAvatarBodyActionState.Dead` 기본 사망 동작을 사용하고 전체 아바타를 페이드합니다. 별도 사망 이미지나 보상 자산은 추가하지 않습니다. 유지·페이드 시간은 `PlacementCombatPresenterLogic:BeginDeath`에서 조절합니다.

### 가져온 재화 이미지 항목

차원결정은 26번 선택 이미지 `dimension-crystal-icon-26.png`를 그룹 `D3vBO`에 등록한 `993f0fd20a95418aae6b9bf894307dc2`을 사용한다. 등록 정보는 `SourceAssets/UI/Shop/DimensionCrystal/manifest.json`에서 관리한다. 이전 정면 `.sprite` 항목은 현재 차원결정 참조로 사용하지 않는다. 에너지의 기존 Maker Import 항목 `RootDesk/MyDesk/UIAssets/Currency/energy-icon.sprite`와 RUID `46964fa55d514bc0a76cec36bacfa6f7`은 별도 자산이다.

### 화면별 도움말 카드

스카우트·자동 탐험 2개 화면의 `ContextHelpButton`/`ContextHelpPanel`과 도감 본문 레이아웃은 `node tools/msw/builders/patch_context_help_ui.cjs`가 UIBuilder로 저작합니다. 기존 화면 빌더를 실행했다면 이 패치를 재적용합니다. 도움말은 소유 창의 자식이며 공통 스킨의 패널·버튼을 사용합니다. 문구는 `HelpTopicData` 및 `LocaleAdventureData`에서 수정합니다.

## 메인 메뉴 원정대 헤더

`tools/msw/builders/patch_expedition_header.cjs`가 `ui/HeadquartersUI.ui`의 `ExpeditionHeader`를 UIBuilder로 생성한다. 원정대 링은 96분할 PolygonGUI 바탕(반경 39)·경험치 부채꼴·중앙 덮개(반경 33)로 표시한다. 이전 원형 스프라이트 렌더러는 비활성이다. 채움은 #57D6C1, 빈 링은 #718299, 중앙은 #2D3F56이다. 숫자는 LevelRing/Value/Label 자식 TextGUI에 바인딩하여 도형보다 위에 그린다. 원정대 마크는 기존 `LeagueEmblemData.csv`와 프로필 선택을 따른다. 설정 아이콘은 42px 네모와 회전한 흰색 직사각형 세 개로 구성한다. 이름 너비는 최대 212px 안에서 조절하고 버튼을 그 오른쪽에 붙여 재화 HUD와 겹치지 않게 한다.

## 최초 실행·탐험 로딩

임무·업적 목록 게이지는 `tools/msw/builders/lib/objective_progress_bar.cjs`가 바탕과 Fill에 1×1 PixelGUIRendererComponent를 붙이고 `QuestAchievementUILogic.UpdateProgressBar`가 불투명 단색으로 그린다. 바탕은 #344150, 채움은 #57C4AF이며 448×16px 바탕 안쪽에 2px 여백을 둔다. 기존 SpriteGUIRenderer는 비활성화하여 원본 그림의 흐릿한 가장자리·슬라이스 테두리를 사용하지 않는다. 출정 전투력·능력치 7개, 정비 충성도·성장 확률 7개, 설정 음량 슬라이더 3개는 가장자리까지 불투명한 공용 사각형 RUID `de1380bc4dda462a81801d6c31f252ba`를 사용하며 `ui_progress_policy.cjs`가 프로젝트 UIBuilder 저장 시 재적용한다. 로딩바는 기존 그림을 유지하고 `IllustratedLoadingLogic.SetProgress`가 해당 RUID의 본체 x=100, 폭=1972(전체 2172) 기준으로 FillAmount를 보정한다.

테마 그림은 `Assets/Loading/`의 PNG와 manifest를 참조하고 `LoadingScreenData.csv`의 RUID를 교체한다. 월드 그룹 D3vBO의 리소스를 사용한다. 현재 고유 그림은 3종으로 원본(1672×941)과 PHONE/TABLET 축소본 6장을 보유한다. 축소본은 `SourceAssets/Selected_Loading_Resized/`에 있고 그룹 RUID는 manifest에 기록한다. 로딩 배경은 `phoneRuid`(960×540)·`tabletRuid`(1280×720)·원본 `ruid`(1672×941)를 화면 크기에 따라 3단계로 선택한다. 유효 가로폭은 min(ScreenWidth, ScreenHeight×16/9)이며 첫 선택은 1440px 이하 PHONE, 1440px 초과·1840px 미만 TABLET, 1840px 이상 ORIGINAL이다. 표시 중 0.2초마다 크기를 확인하고 약 0.3초 이상 안정된 뒤 PHONE→TABLET는 1560px 초과, TABLET→PHONE은 1320px 미만에서 교체한다. ORIGINAL 승급은 1880px 이상, ORIGINAL에서 축소본으로 전환은 1760px 미만이다(1320px 미만이면 PHONE으로 직접 전환). 새 이미지를 preload한 뒤 교체하며 실패하면 기존 이미지를 유지하고 2초 후 재시도한다. 세션·크기 변경으로 오래된 응답을 무효화하고 팁·진행률·최소 표시시간은 초기화하지 않는다. 사용자 선택 원본은 SourceAssets/party_10_forest.png, party_08_snow.png, party_10_ruins.png다. FOREST는 포레스트10, SNOW는 스노우8, RUINS는 루인10을 사용하고 LAVA·CANYON은 루인10 RUID를 임시 공유한다. 기존 5개 RUID는 사용 목록에서 제외했다. 배경에 팁·진행바를 굽지 않고 하단 약 18%에 별도 UI로 표시한다. RUID를 바꾸면 카탈로그 생성기의 기본값과 UI 빌더의 기본 숲 RUID도 함께 갱신한다. 로딩바·레이아웃은 `tools/msw/builders/build_illustrated_loading_ui.cjs`로 수정하며 bar preload RUID도 `IllustratedLoadingLogic`과 동기화한다. 생성 프롬프트는 `Assets/Loading/README.md`에 기록했다.

로딩 그림 교체 후 `node --test tools/msw/tests/tooling/loading_artwork_integrity.test.cjs`를 실행한다. manifest·카탈로그·SourceAssets 원본·UIBuilder로 조회한 실제 UI 참조를 비교하며, 원격 RUID 가용성과 Maker에서의 표시 상태는 별도로 확인한다.

### 숲 던전 테스트 몬스터 외형 (2026-09-09)

`MonsterVisualData.csv`는 역할별 변형을 포함해 149행입니다. `mon_forest_copper_drake`와 `mon_forest_copper_drake_elite`는 공식 카파 드레이크 팩 `mob/4130100.img`, `mon_forest_wild_kargo`는 공식 와일드카고 팩 `mob/6230100.img`의 stand/move/hit1/die1 애니메이션과 Damage/Die 사운드를 사용합니다. 2026-09-09 msw-search 검색·상세 응답에서 확인한 RUID입니다. 다른 숲 역할 변형은 기존 동일 종의 외형을 공유합니다. 외형을 바꿀 때 일반·엘리트 변형 행을 함께 확인합니다.

### 불·유적 테스트 몬스터 공식 리소스 (2026-09-09)

`mon_lava_*`·`mon_ruins_*` 23개 항목은 아래 공식 팩의 stand/move/hit1/die1 애니메이션을 사용합니다. 피아누스 팩에는 move가 없어 `moveRuid=standRuid`로 설정합니다. 공격·피격·사망 SFX는 해당 팩의 `_audio/Attack1`(없으면 Attack2)·Damage·Die를 사용하고, 없는 사운드 슬롯은 빈 값으로 둡니다. msw-search 검색·상세 응답으로 확인한 값만 사용합니다.

| 몬스터 | 공식 팩 ID |
|---|---|
| 파이어보어 | `mob/3210100.img` |
| 파이어스톤볼 | `mob/5200002.img` |
| 레드 드레이크 | `mob/6130100.img` |
| 파이어봄 | `mob/5100002.img` |
| 파이렛 | `mob/7140000.img` |
| 딥 버푼 | `mob/6400100.img` |
| 파이어독 | `mob/8140500.img` |
| 피아누스 | `mob/8510000.img` |
| 스톤볼 | `mob/3000000.img` |
| 다크 리티 | `mob/5300001.img` |
| 삼미호 | `mob/5100004.img` |
| 깨비 | `mob/5100105.img` |
| 쿨리 좀비 | `mob/5130107.img` |
| 엘리쟈 | `mob/8220000.img` |
| 크림슨 발록 | `mob/9300210.img` |
| 타나토스 | `mob/8170000.img` |

기존 파이어보어 행은 유지합니다. 승계하는 일반·엘리트 변형은 동일한 종의 RUID를 공유하므로 외형 수정 시 두 역할의 행을 함께 확인합니다.


### 메이플노트 클래식 무기 원본 카탈로그 (2026-09-09)

- `WeaponSourceData.csv`: 요청된 16분류의 무기 478개. 원본 아이템 ID·이름·분류·요구 레벨·요구 조건 JSON·능력치 표기 JSON·상세 조회 상태·출처 URL을 보존합니다.
- `WeaponSourceVisualData.csv`: 같은 `sourceItemId`로 연결되는 avataritem RUID·슬롯·아이콘·검색어·매칭 상태 478행입니다. 419행은 리소스를 확인했으며 59행은 `NOT_FOUND`입니다. 미확인 행의 RUID·아이콘·슬롯은 비워 둡니다.
- `WeaponSourceCatalogLogic`이 두 표의 PK·FK·레벨·JSON·RUID 형식을 검증하고 복사본을 조회합니다. `ProjectReadinessLogic`에 로딩 검증을 연결했습니다.
- 원본 수집 카탈로그 중 선별한 한손검 10종·스태프 10종·활 10종만 출시 풀에 등록했습니다. `EquipmentCatalogData`는 82종이며 기존 무기 20종은 호환용으로 보존하고 일반 드롭에서 제외합니다. 나머지 원본 무기는 자동으로 획득 풀에 합류하지 않습니다. 원본 공격속도 등급을 게임의 초 단위 공격 주기로 임의 변환하지 않습니다.
- 원본 목록의 레벨 `-`는 빈 셀, 상세 페이지가 제공되지 않는 14개는 `DETAIL_UNAVAILABLE`와 빈 JSON으로 보존합니다. 0 또는 추정 능력치로 대체하지 않습니다.
- 리소스 조회는 MSW 공식 `searchAvatarItems`와 전체 avataritem 목록 대조, `getResourcesBatch` 상세 확인으로 수행했습니다. 한글 공백 차이는 정규화하고, 영문으로만 등록된 레이븐·크림슨·스톰시어와 원본 ID로 영문을 확인한 항목 등 26개는 `TRANSLATED_NAME`으로 구분합니다. 동일 이름에 한손/두손 후보가 있으면 원본 무기 분류에 맞는 슬롯을 우선합니다.
- 추가·수정 후 `node tools/msw/audit_weapon_sources.cjs` 및 전체 데이터 감사를 실행합니다. 미확인 항목은 정확한 자산 확인 후 RUID·슬롯·아이콘·매칭 상태를 함께 갱신합니다.
- 분류별 수와 미확인 목록: `Archive/Operations/20260911/Weapon_Source_Import_20260909.md`.


## 원본 스킬트리 카탈로그 (2026-09-09)

- `SkillSourceData.csv`: 전사·도적·궁수·마법사·해적 12개 직업 분기, 스킬트리 357행. 원본 이름·ID·최대 레벨·레벨별 수치를 보존한다. 숫자 ID가 없는 원본 5행은 빈 ID와 안정적인 로컬 키를 사용한다.
- `SkillSourceVisualData.csv`: 스킬별 리소스 패키지·아이콘 RUID·이름/ID 일치 상태·애니메이션 확보 상태 357행.
- `SkillSourceAnimationData.csv`: 찾은 패키지의 모든 animationclip 역할/변형 694행, 고유 RUID 501개.
- `SkillSourceCatalogLogic`과 원본 3개 CSV는 과거 저장·리플레이 해석용 내부 호환 자료다. 현행 시연·선택·필수 시작 로드에서 제외한다. 시연과 보유 스킬의 정본은 `UniqueSkillEvolutionData` 일반 고유스킬 1~5차/50종와 `MonsterSkillData` 189종이다.
- 에너지 볼트 원본 ID `2001004`는 공식 리소스 검색에 패키지가 없어 기존 이름 대응 후보 `skill/200.img/skill/2001008`을 유지한다. `ball`(`d393500fd23f4537a2dd1f65089fc4a1`) → `hit/0` 순서로 재생하며 현대 리소스를 구버전 원본과 동일하다고 표시하지 않는다. 럭키 세븐 `effect`(`0ae88fa494e743158da6ddb81c0c55f2`)의 프레임 피벗 X가 약 104~111px인 점을 공식 리소스 상세로 확인했고, 재생 코드에서 원점을 보정한다. 원본 카탈로그·리소스 자체는 수정하지 않는다.
- 기존 `unique_first_job_*` 및 이전 고유 스킬은 캐릭터 로드 시 이미 획득한 스킬 목록으로 이관하고 이후 승급은 차수별 독립 추첨한다. 구형 일반 슬롯은 몬스터 스킬로 전환하며 레벨·숙련도·빈 슬롯을 유지한다. 기존 정의는 저장 해석용이며 신규 선택 목록에 포함하지 않는다. 전환 구현: `CharacterDomainLogic:BackfillCharacterSkills`, `SkillDefinitionCatalogLogic:ResolveRetiredSlotSkill`.
- 상세 결과와 재검토 대상: `Archive/Operations/20260911/Skill_Source_Import_20260909.md`. 데이터 회귀 검증: `node tools/msw/audit_skill_sources.cjs`.

- 탐험 발자국(속이 채워진 투명 이미지, D3vBO 그룹): `Assets/UI/Exploration/footprints.png`, 등록 RUID `e4aa3b7736c741fc851b058cc88248e2`. `patch_exploration_journal_ui.cjs`의 FootprintLayer 템플릿에서 사용합니다.
- 발자국은 노드별 배지와 방향별 간선 띠를 재사용하고, 여러 관측의 설명은 묶음 툴팁에 표시합니다. 툴팁의 스크롤/마스크/본문 경로는 `Window/TraceTooltip/Content/Text`입니다. 기존 화면에 이 하위 트리만 적용할 때는 `node tools/msw/builders/patch_exploration_journal_ui.cjs --footprints-only`를 사용합니다. 런타임 발자국 캔버스는 33×33, 받침은 24×32로 고정하며 짧은 간선은 한 개부터 배치합니다. 간선 길이에 따라 이미지를 축소하지 않습니다. 발자국 크기·반투명 받침만 갱신할 때는 `node tools/msw/builders/patch_exploration_journal_ui.cjs --appearance-only`를 사용합니다. 받침은 기존 9-slice RUID `2860136c06ab075439721c027de365af`를 사용하며 `FootprintLayer/BackdropLayer/Template`(24×32, 남색, 알파 0.78, raycast=false)에서 복제합니다. 기본 `patchJournal`은 전체 화면 생성용이므로 기존 최신 지도·헤더 배치를 덮어쓰는 용도로 실행하지 않습니다. 새 이미지나 RUID는 추가하지 않습니다.

- 원정대 이름 변경권(`expedition_rename_ticket`): `GrowthItemCatalogData.csv`의 `iconImageRuid`가 소모품 목록과 프로필 변경 비용 안내의 공통 아이콘이다. 기존 주문서 아이콘을 재사용한다.

## 본부 헤더 아이콘 (2026-09-12)

원본: `SourceAssets/Home_Navigation_20260912/`. 이벤트 `2532d84c76374be680b06a000df602c4`, 우편 `d78f512b28fe41408256606cd3b5b1cf`은 생성 이미지 등록본이며 설정 `9f77afb7bf01465aad58e2f554f0f82f`도 생성 이미지 등록본이다. 설정 원본은 `settings.png`이며 사각 받침 없이 투명 배경에 톱니바퀴만 표시한다. 적용은 `tools/msw/builders/patch_home_navigation_icons.cjs`에서 관리한다. 상단 이벤트→우편→설정, 하단 마지막 임무 배치를 유지한다.

그룹 월드이므로 생성 아이콘은 그룹 `D3vBO` 보관함 소유여야 한다. 개인 보관함 RUID는 이 월드에서 Unauthorized가 발생한다. 아이콘의 PreserveSprite는 None으로 원본의 바깥쪽 pivot이 UI 위치를 밀지 않게 한다.

### 차원 침략 표시

침략 몬스터 12종(invader_g1~g4_scout/raider/elite)은 `MonsterVisualData.csv`의 별도 리소스 팩을 사용합니다. 제타그레이·플라티안·메카티안 / 바나드그레이·뉴그레이 화이트·울트라그레이 / 뉴그레이 블랙·개조된 허세로이드·원로그레이 / 거대 거미·다크 와이번·검은 켄타우로스 계열입니다. 검증된 검색 결과는 `Docs/plan/invasion-assets.json`을 참조합니다. 스프라이트와 피격·사망 사운드는 해당 행에서 교체합니다. 보라색 노드 침식은 `ManualExplorationMapPresenterLogic`이 `Visual`·`Visited`·`Ready`·`Current` 네 상태 스프라이트에 `Color(0.66,0.28,0.90,1)`을 적용합니다. 파편 아이콘은 `GrowthItemCatalogData.csv`, `PresentationAssetData.csv`, `PresentationAssetVariantData.csv`의 `dimension_crystal_fragment` 매핑에서 관리합니다. 출현 보스 4종의 표시명은 스우·데미안·루시드·윌(`MonsterFullData.csv`·`LocaleAdventureData.csv`의 `monster.boss_dimensional_*`)이고 `MonsterVisualData.csv`도 각 보스 공식 팩의 클립을 사용합니다. `boss_dimensional_forest/snow/lava/ruins` ID는 저장 호환을 위해 유지하며, 출현 풀에 없는 예비 행 `boss_dimensional_underwater`만 `차원 침략자 · 하급` 표시명을 유지합니다.


원정대 지원 계약 (`CASH_MONTHLY_PASS`)의 상품 카드·구매 확인 아이콘은 `ShopUILogic.ProductIconRuid`에서 `UI.SHOP.MONTHLY_SUPPORT_CONTRACT`의 픽셀 아트 RUID `127ad098a02a433fa7a701383ca38454`를 공용으로 사용한다. 원본은 `Assets/UI/ItemIcons/shop_monthly.png`이며 그룹 `D3vBO` 등록본이다. 대원 정원 확장과 오로라 날개 상품도 전용 `UI.SHOP.ROSTER_SLOT`·`UI.SHOP.WING_AURORA_ANGEL` 아이콘을 사용한다. 세 상품 모두 카드·구매 확인창에서 기본 배율 1로 표시한다. 실제 날개 착용 외형과 월드샵 등록 썸네일은 변경하지 않는다.

### 크기별 종료·치료소 UI 자산 (2026-09-14)

L 화면은 텍스트 `<` 뒤로가기와 조건부 집 모양 홈 버튼을 사용한다. M 창의 X는 기존 공통 리소스 `07096261a9944312b01dee501fed7599`를 재사용한다. S 창에는 종료 아이콘을 추가하지 않는다. 종료 UI 재적용은 `tools/msw/builders/patch_ui_dismiss_policy.cjs`가 소유한다.

치료소 슬롯의 +는 텍스트이며, 카드·업그레이드 확인창은 기존 시설 테마를 재사용한다. 구성은 `patch_facility_clinic_ui.cjs`, 미니게임 테스트 화면은 `patch_minigame_test_ui.cjs`에서 관리한다. 하급·중급·상급 광석 창고 아이콘은 `GrowthItemCatalogData.csv.iconImageRuid`와 기존 `PresentationAssetData.csv` 매핑을 사용한다. 제거한 메인 안내 버튼을 UI 재생성 과정에서 다시 노출하지 않는다.

Maker 운영 제목바의 `UI 둘러보기`와 `UITourUI`는 `node tools/msw/builders/generate_ui_tour.cjs`로 관리한다. 기존 스킨·원본 UI를 재사용하며 신규 이미지 업로드는 없다. UI 파일·팝업 경로 변경 후 생성기를 실행하고 `node --test tools/msw/tests/ui/ui_tour.test.cjs`로 목록 누락·운영자 화면 제외·최신 메타데이터를 검사한다. 실제 표시와 입력 제거의 Maker 검증은 등록된 OPEN_UI_TOUR 전환 완료 후 `tools/msw/fixtures/ui_tour_client.lua`를 실행한다.

UI 둘러보기의 생성기는 전체 RootDesk Component 타입 목록도 갱신하므로 Component 추가 시 함께 실행한다. 기존 UI의 구조·컴포넌트·기본 문구를 바꿀 때도 카탈로그를 재생성하고 최신성 검사를 실행한다. PreviewHost는 UIScale·Scale을 모두 0.78로 유지한다. 실행/저장 후 축척·도구막대와의 경계는 구조 검사와 Maker 픽스처에서 확인한다.

본부 리그의 예시 열은 `sampleRows`로 원본 좌표·피벗과 54픽셀 행 간격을 유지한다. 열 템플릿 배치를 바꾸면 생성기를 다시 실행한다. Maker 픽스처는 최대 4개 상태씩 검사하므로 `TOUR_VERIFY_BATCH` 완료 후 같은 파일을 재실행하여 `TOUR_VERIFY_DONE`까지 확인한다.

본부 `LiveOpsButton/NotificationBadge`는 이벤트·공지 알림 점입니다. `NotificationBadgeLogic.EventBadgeRoot`에 UUID를 바인딩하고 목표 메뉴와 같은 `ThemeDot` 이미지·크기·부모 오프셋을 사용합니다. 재생성 시 `patch_notification_badges.cjs`의 `EventBadgeRoot`와 `patch_home_blue_soft_volume.cjs`의 ThemeDot 적용을 함께 유지합니다.

### 창고 카드·배지 리소스 (2026-09-14)

장비 카드 LevelBadge와 P/M 배경은 기존 d7982a45762a4fb2b74cdbecf65dff17을 재사용한다. 카드 레벨은 MotionContent 자식으로 아이콘보다 위에 표시한다. patch_warehouse_detail_and_back.cjs가 창고·정비 M 장비 카드 레벨과 상세 P/M·툴팁을 재생성한다. 문구는 CSV, 크기·배치·색상은 빌더와 뷰 로직이 소유한다.

### 전투 캐릭터 크기·시전 효과 정렬 (2026-09-14)

`GuardianAvatar`·`ScoutAvatar`·`MageAvatar`는 두 그룹 모두 크기 변경 전 원래 `RectSize`에서 70% 확대합니다. `AvatarStage`의 세 아바타는 350×500 → 595×850, `GridSurface`의 세 아바타는 72×94 → 122.4×159.8입니다. 부모 `UIScale`과 `PreserveAvatar`는 크기 변경 전 값으로 복원합니다. `PartyAvatar4/5`·`RivalAvatar1..5`는 원래 72×94로 복원하며, 기 모으기 `PowerStrikeChargeEffect`도 원래 160×148 크기로 복원합니다. 효과의 캐릭터 중앙 anchor·중앙 Pivot·상대 위치 `(0, 0)` 및 `PreserveSprite=None` 정렬은 유지합니다. 최대 MP는 `PlacementCombatManaLogic.MaxMp=3`입니다.


정비 A2/B/C2 및 외모 D2는 기존 아바타 외형·장비·스킬 RUID를 재사용한다. 캐릭터·교관 갤러리는 임무 UI의 패널 `c26a3cc43a2347979a54ad4d35292271`과 이름 띠 `2ea3f873108a4538849929efeb21df38`을 재사용한다. 2026-09-20부터 상세 탭·성장방침·외모 후보의 선택 표시는 `patch_member_detail_blue_soft_volume.cjs`가 적용하는 Blue Soft Volume 파츠가 소유한다 — 상세 탭·외모 카테고리 선택은 `36385d1c78824b3fb424cb06c9d79613`, 비선택은 `ec1990ab72944d96b7d52caa2424fe24`, 성장 능력치 선택은 `b109e42c22724497b5bb1c1eb1f02acd`, 외모 후보 카드 선택/비선택은 `4852d4d4985b4351baaed0b8c4e4e7f9`/`6b142026b5db472c9b6b73395cf6d120`이며 흰색 틴트다. 사각 블루/금색 버튼은 `ImageType.Sliced`와 공통 내부 높이·역배율 보정을 사용하고 녹색 버튼·외모 후보 카드 그림은 `ImageType.Simple`로 유지한다. 이전 `50426b5b1ee44bc5a1c10355b0e9ad03` 버튼과 청록 밑줄·골드 테두리 조합은 더 이상 상세 탭 선택에 쓰지 않는다. HTML 계획서는 배열 참고이며 별도 HTML 스타일을 이식하지 않는다. 외모 후보 수는 계속 서버 `appearanceOptions`를 사용한다.

## 일반 고유스킬 1~5차 (2026-09-30)

`UniqueSkillEvolutionData.csv`는 현재 일반 고유스킬 차수별 10종, 총 50행이다. 고유 레벨 상한은 Lv5이며 `SkillPowerScoreData`의 `UNIQUE_LEVEL` 1~5행을 사용한다. 5차(`_s5`)는 해당 행의 전용 이름·효과·설명을 사용하는 일반 고유스킬이며 이전 차수와 연결된 캐릭터 계통을 뜻하지 않는다. 기존 시전·타격 연출 리소스와 별도 아이콘은 재사용한다. 전승 상한 Lv4는 별도 `INHERITED_LEVEL`로 유지한다.

밸런스는 `parametersJson`, 이름은 `displayName`, 설명은 `descriptionTemplate`에서 편집한다. `{key}`는 그대로, `{key%}`는 BP÷100으로 출력한다. 상위 단계 행은 이전 기능을 포함한 누적 수치이며 별도 하위 핸들러를 실행하지 않는다. 계열/단계/정렬 순서와 50행 개수는 로더가 검증한다.

시전·타격 이펙트는 `casterRuid`/`hitRuid`, 실제 사용 이름은 `visualName`, 이펙트 출처는 `resourcePackId`, 대체 여부는 `visualStatus`에서 관리한다. 5단계의 시전·타격은 4단계 리소스를 재사용한다. `iconRuid`는 모든 단계가 서로 다른 공식 스킬 팩의 정적 `icon` 이미지를 사용하며, 아이콘의 독립 출처·RUID·PNG 해시는 `master/skill_icons.json`에서 관리한다.

# 몬스터 기본 스킬 연출 추가 (2026-09-18)

`MonsterSkillData`의 시전·타격은 `master/monster_skills.json`에서 수정 후 `node tools/msw/builders/generate_monster_skills.cjs --publish`로 반영한다. 현행 189종은 메이플 원본 animationclip 189개(MAPLE_ANIMATION)를 사용하며 아이콘 RUID와 분리한다. 애니메이션 출처·프레임 검증 자료는 `master/monster_skill_animations.json`이다. 시전·타격의 정지 sprite 및 스킬 간 동일 RUID·프레임 집합 중복을 금지한다. `iconRuid`는 이펙트와 분리한 정적 sprite이며, 고유 50단계까지 포함한 239개 전체에서 RUID·PNG 해시가 중복되지 않아야 한다. 아이콘 교체 시 `master/skill_icons.json`과 해당 정본의 `iconRuid`를 함께 변경한다. `MonsterVisualData.hitRuid`는 몬스터 피격 몸체이므로 타격 VFX로 사용하지 않는다.

수정된 목표는 몬스터가 쓰던 같은 스킬을 스킬북으로 습득하는 구조다. 최종 연출 검증은 같은 skillId의 몬스터 사용/플레이어 사용을 비교해 핵심 효과·주요 VFX를 연결하고 체형별 앵커/크기만 조정한다. 대체 클립 목록만 존재하는 상태를 동일 스킬의 양방향 시연 완료로 취급하지 않는다. 스킬 간 연계의 선행 상태와 후속 발동도 구분해 표현한다.

## 몬스터 스킬 전용 원화 등록 (2026-09-21)

미매칭 48종과 출처 보류 6종의 원화는 Assets/MonsterSkillVFX에 보존한다. 162 프레임 슬롯의 고유 PNG 137개를 그룹 D3vBO의 sprite/skill에 등록했고 실제 RUID는 manifest.json 및 README.md에 기록했다. 이 RUID는 단일 sprite이며 완성 animationclip이 아니다. 현재 MonsterSkillData에서는 이 정지 원화를 제거하고 메이플 원본 애니메이션을 사용한다. 원화는 제작 기록으로 보존한다. 상세 전용 패키지와 실제 결과 cue별 검수는 별도 남은 작업이다.

## 스킬 아이콘 검토

현행 고유 50단계와 몬스터 스킬 189종은 서로 다른 32×32 정적 sprite 239개를 사용한다. 정상 공식 아이콘 151개는 유지하고 애니메이션 미리보기 50개는 `Assets/UI/SkillIcons/manifest.json`의 전용 생성 PNG·그룹 D3vBO RUID로 교체했다. 전용 생성 50종과 공용 18종은 큰 단일 사물/흰 인물·굵은 외곽선·2~3단계 명암·최소 장식으로 다시 제작하며 실제 32px 검수를 거친다. 전체 스킬별 판정은 `Assets/UI/SkillIcons/audit.json`이다. `master/skill_icons.json`에는 스킬별 원본 팩·이름·RUID·PNG 해시가 기록되어 있다. `node tools/msw/builders/build_skill_icon_review.cjs`는 두 런타임 CSV와 출처 매핑, PNG 파일의 일치·중복을 검사하고 `output/skill-icon-review/index.html`을 생성한다. HTML에서 효과·아이콘 비교, 교체 표시·메모·검토 JSON 내보내기를 지원한다. 이 배정은 기존 `GetPresentation`/`GetSkillVisual` 반환값과 패시브 아이콘에 반영되며, 개별 게임 UI의 아이콘 슬롯 추가와는 별개다.

## 정비 스킬 슬롯과 툴팁

`patch_maintenance_skill_icons.cjs`가 `SkillBoxTemplate`의 80×80 바깥 슬롯과 72×72 `Inset`, 64×64 `Icon` 자식을 구성한다. `patch_member_detail_blue_soft_volume.cjs` 재실행 시에도 이 패치를 마지막에 적용한다. 6개 슬롯은 600×116 컨테이너 내부에 배치한다. 기존 유형색은 테두리, 원본 아이콘은 흰색 틴트로 표시한다. `SelectedSkill` 고정 설명 영역은 비활성이다. `ScreenRoot/SkillTooltip`은 폭 420px·알파 0.97의 어두운 배경과 `Title`·`Grade`·`Level`·`Description`·`IconFrame`·`Icon` 자식을 갖는다. 아이콘 테두리는 72px, 아이콘은 64px, 제목은 28px, 본문은 26px이다. 공용 `MonsterInfoTooltipPresenterLogic:Layout`이 빈 행을 접고 본문 높이를 측정한다. 모든 툴팁 렌더는 레이캐스트를 막지 않는다. `ShowSkillTooltip`이 본문 높이를 측정하고 `PositionSkillTooltip`이 부모 좌표계로 포인터 위치와 화면 경계를 변환한다. 등급·레벨·기본 효과 표기는 `LocaleHeadquartersData`의 `ui.maintenance.skill.*` 문구다. 일반 스킬 효과는 숙련도 Lv.1 기준임을 표시하고 에셋 출처·내부 시너지 ID를 노출하지 않는다.

### ??? ????

- ?? ??? 25?? ?? ??? ??? `GameCatalog/assets/events/images/`, ?? RUID? `prompts.json`? ????(?? `D3vBO`).
- ??? ??? `PresentationAssetData.csv`? `EVENT.<eventId>.ILLUSTRATION`???. `ManualExplorationEventPresentationSupportLogic.ApplyIllustration`? ?? ??? ??? ?? ???? ???? ?? ????? ?? ???? ????.
- UI ???? `patch_event_illustrations_ui.cjs`? ?????. ?? ?? ? ???? ????? RUID? ??? CSV? ?? ?????.

UI.DISPATCH_CHOICE.DISABLED는 잠긴 던전·비개방 변이 던전의 회색 버튼 표면이다. 선택/일반 버튼과 별도로 PresentationAssetData에서 관리한다. 2026-10-11부터 `button-secondary`를 회색으로 바꾼 사본(9분할 40px, `0cfff054…`)이다.

UI.DISPATCH_MEMBER_CARD.AVAILABLE/SELECTED는 탐험하기 대원 카드 전용 바탕이다. 본부 치료소·챔피언십 버튼 그림을 0.4배로 줄인 것과 그 금색판이며, 9분할 경계는 좌우·위 18, 아래 20이다. 원본 PNG는 `SourceAssets/redesign/ui-parts-v1/assets/dispatch/`에 있고 `python tools/msw/builders/generate_dispatch_card_parts.py`로 다시 만든다. 리그 출전 카드는 공용 UI.DISPATCH_ROSTER_CARD.*를 그대로 쓴다. 이 공용 키의 RUID는 HubThemeLogic·SlicedButtonPresentationLogic이 공용 버튼의 9분할 판정에 쓰므로 바꾸지 않는다.

## 기본 공격 이펙트 (2026-09-22)

보드의 원거리 기본 공격은 서버 `PROJECTILE` 수신과 연결된 아바타 Onetime 모션 종료를 모두 기다린 뒤 탄을 생성한다. `ReleaseBasicMotion`→`StartBasicFlight`가 발사를 담당하며, 발사 시점부터 아래 비행 시간을 센다. `heal` 시전보다 탄이 먼저 도착해 모션 종료 시 탄이 사라져 있던 문제를 방지한다.

마법탄의 `LocalScale`은 1배이며 발사 방향에 맞춰 `FlipX`를 설정한다. 표시 비행 시간은 `max(BasicProjectileMinSeconds=0.25초, 서버 비행 시간)`으로, 짧은 탄도 이동을 보여 준 뒤 확인된 피해·타격을 표시한다. 최소 시간은 리플레이 배속·일시정지를 따르는 클라이언트 값이며 서버 투사체 속도·명중 tick은 바꾸지 않는다.

현재 아바타 기본 공격 두 외형은 `PlacementCombatPresenterLogic:BasicAttackVisual()`에서 관리한다. 검격은 Power Strike effect `522793cef4ff4b79bdf73b9eda9386f8` / hit `dad03b3a528348bf98295b01edd621a4`, 마법탄은 Energy Bolt ball `d393500fd23f4537a2dd1f65089fc4a1` / hit `6beb8d728a7d4cca92eb7f4d2d9c45f9`를 사용한다. 모두 animationclip 원본 RUID이며 공식 상세 조회와 Maker 로드를 확인했다. 기존 SkillSourceAnimationData의 원본 행은 수정하지 않는다. 외형 변경은 이 매핑에서 하고 사거리·피해·투사체 속도는 변경하지 않는다. 범용 CSV 분리는 `Docs/plan/Combat_Projectile_Design.md`의 후속 단계다.

히든 5종·차원 4종은 각각 신규 5개 스킬을 사용한다(신규 45종). 구형 히든 스킬·책 25종은 별칭으로 해석한다. 보스 원안과 리소스 출처는 `Docs/plan/Boss_Skill_Expansion_20260929.md`를 참조하며, 병합본의 경제·전승·보유 호환은 이 문서의 현행 계약을 따른다.


### 차원 침략자 외형·스킬 연결 (2026-09-29)

차원 침략자 배역은 던전 등급 순으로 **하급 스우 → 중급 데미안 → 상급 루시드 → 최상급 윌**이다. 검은 마법사 세력으로 설정하며 전기·중력 / 마검·낙인 / 꿈·나비 / 거울·거미줄 테마를 사용한다. 기존 boss_dimensional_forest/snow/lava/ruins ID와 스킬 ID는 호환용으로 유지한다. 런타임 외형·표시 이름·스킬 테마를 연결했다. Maker 실제 재생은 미검증이다.

연결한 공식 팩은 스우 mob/8240099.img, 데미안 mob/8880120.img, 루시드 mob/8880150.img, 윌 mob/8880300.img다. MonsterVisualData는 팩의 실제 몸체 클립을 사용하고 상세는 `Docs/plan/Boss_Skill_Theme_RUID_20260929.json`의 dimensionalBosses에 기록한다. 데미안 팩은 die1이 없어 hit1 후 기존 사망 제거 경로를 사용한다. 차원 VFX 20개는 전기·마검·나비·거미줄/거울 테마로 재선정했고 히든 25개와 함께 runtime/출처 manifest를 동기화했다. 몸체를 스킬 VFX로 쓰지 않는다. API·대표 프레임만 확인했으며 전체 애니메이션·앵커·타격 시점은 Maker에서 검증해야 한다.

아이콘은 기존 정적 sprite 출처 검증을 유지한다. 신규 50종의 아이콘은 고유스킬 화풍의 D3vBO 전용 정적 sprite로 교체했으며 `skill_icons.cjs`는 애니메이션 아이콘·잘못된 크기·PNG 해시 및 RUID 중복을 거부한다. 옛 75종의 실행 정의와 연출 매핑은 제거했다. 생성기는 현행 189종과 기존 `parameters.replacesSkillIds` 교체표를 유지한다. 복원한 출현 종은 충돌 없는 새 ID로 연결하며, 기존 소유분의 정의·효과는 별도로 유지한다. 현행 스킬 간 시전 RUID·프레임 중복은 허용하지 않는다.

### 몬스터·스킬 병합 (2026-09-29)

2026-10-05 확정 로스터: 일반·정예 공용 50종·던전별 일반 보스 20종·테마 히든 5종·등급 차원 4종, 정식 79종입니다. 일반 출현 풀은 100행이며 정예와 다음 등급 일반이 같은 ID·스킬·기본 능력치를 공유합니다. 공용 스킬은 다음 등급 일반 항목을 기준으로 통일합니다. 일반 스킬은 하급 일반·중급 희귀·상급 영웅·최상급 전설이고 최상급 정예도 전설입니다. 침략 전용 일반·정예의 스킬 등급도 이 등급/역할 규칙을 따릅니다. 최상급 일반 보스는 자기 전설과 다른 무작위 전설 하나를 보유하며 추가 스킬은 HP 50% 이하부터 사용합니다. 히든·차원 보스는 일반~궁극 각 1개, 총 5개를 소유하고 난이도별로 3/4/4/5개를 사용합니다. 몬스터 궁극은 히든 5개·차원 4개만이며 캐릭터의 4차 승급 후 5단계 고유스킬 10종이 궁극입니다. 정예는 다음 등급 일반의 최종 스펙을 공유하고 주는 피해 50% 감소·받는 피해 50% 증가를 적용합니다. 기본 공격력·방어력 감소와 별도 정예 HP 약화는 폐기합니다. 전체 정의·외형 149행에는 침략 12종·저장 호환 58행이 포함되며, 스킬 189행(대표 144·전용 45) 중 호환 대표 62행은 획득 비활성입니다. 신규 38개 정의는 기존에 검증한 효과·아이콘·모션을 새 ID로 연결하고 기존 75개 교체 별칭과 이미 소유한 정예 전용 효과를 보존합니다. MonsterDropData는 678행이며 비활성 스킬의 드롭 확률은 0입니다.

### 던전 이벤트 창 스킨 (2026-09-29)

던전 안 이벤트 창은 로비의 하늘색 테마 대신 어두운 남회색 석판과 청동 테두리 스킨을 쓴다. 원본·RUID·9-slice 테두리는 `Assets/UI/DungeonEvent/manifest.json`이 정본이며 그룹 `D3vBO`에 등록했다. 적용은 `tools/msw/builders/patch_dungeon_event_window_ui.cjs`가 하고, 창 안의 이야기·선택지·확률 칩·판정 태그 배치는 `ManualExplorationEventPresentationSupportLogic.ApplyEventLayout`이 뷰마다 다시 맞춘다. 판정 태그의 개인/전체는 `HIGHEST`면 개인, `SUM`·`AVERAGE`면 전체다. 선택지 옆 확률 칩(`ContinueButton/Chance`·`PassButton/Chance`)은 `panel-inset`을 Simple로 그린다(2026-10-18). 120×88에서 Sliced(테두리 20)로 그리면 좌우 변이 갈색 띠로 번져 모자이크처럼 보였다.

던전 전투 진입·결과 연출(2026-10-13) 그림 5종은 `Assets/UI/BattleTransition/`에 원본·가공본을 두고 `manifest.json`이 그룹 `D3vBO` RUID의 정본이다: 교차한 검·방패 문장 `battle-emblem`, 금빛 승리 판 `victory-banner`, 무채색 패배 판 `defeat-banner`(문장·판은 Codex 이미지 생성 원본을 `process_assets.py`로 투명 여백 정리·축소), 빛 번짐 `light-burst`, 칼날 빛 `slash-streak`(둘 다 같은 스크립트가 직접 그림). 교체 시 같은 id로 다시 등록해 `manifest.json`의 RUID를 바꾸고 `node tools/msw/builders/build_battle_transition_ui.cjs`를 실행하면 `IllustratedLoadingUI/BattleTransition`에 반영되고 `BattleTransitionOverlayLogic` 속성이 다시 연결된다. 판 위 승리/패배 글자는 그림이 아니라 로케일 문구다. 소리는 `AudioCueData.csv`의 `BATTLE_INTRO_STING`·`BATTLE_RESULT_VICTORY`·`BATTLE_RESULT_DEFEAT` 행에서 바꾼다. `BATTLE_INTRO_SLASH`는 기존 ID 호환용으로 남겨 두며 현재 진입 연출에서는 재생하지 않는다.

2026-10-14 전투 사운드: `AudioCueLogic.BattleVictorySoundEnabled=true`로 승리음을 활성화했다. 일반 전투 배너·보스 승리 회고·보스 fallback은 `BATTLE_RESULT_VICTORY`(RUID `18316ad4461f4f4ea3c85f92ac69e2b0`)를 재생하며 기존 `VICTORY` cue도 같은 음원을 가리킨다. 사용자 제공 4초 WAV는 `Assets/Audio/BattleVictory/`에 원본과 등록용 OGG·manifest를 보관하고 그룹 `D3vBO`에 등록했다. 점유 시간은 4000ms이며 전투 외 `UI_REWARD_FANFARE`는 유지한다. `BattleIntroSoundEnabled=true`로 칼·방패 진입음을 활성화하고 `BATTLE_INTRO_STING`을 사용자 제공 3초 `sword-shield-original-refined.wav`(RUID `b1c44a5a98194b809e33ee7e55bf4135`)로 교체했다. 원본·등록용 OGG·manifest는 `Assets/Audio/BattleIntro/`에 보관하며, 이전 `BATTLE_INTRO_SLASH`를 겹쳐 재생하지 않는다. `BGMTrackData.MAPLE_COMBAT`은 `bc730b6f06c7434880ff08cd1d112634`로 교체했다. 일반 몬스터·다른 탐험대 배치와 실제 전투가 동일 `COMBAT` 상태를 사용하므로 시작 버튼 후에도 같은 재생 위치를 이어 간다. 보스 BGM 및 기존 RUID별 조절값·개인 음량 설정·계정 데이터는 유지한다.

2026-10-16 패배음 복원: 2026-10-13 전투 결과 배너 도입 때 일반 전투 패배가 `DEFEAT` 대신 `BATTLE_RESULT_DEFEAT`(RUID `9c5f07d0b623496fa8babf05dee4b941`)를 울리게 되어 소리가 달라졌다. `BATTLE_RESULT_DEFEAT`를 기존 `DEFEAT`와 같은 RUID `43d1aef974a9473aaf2efdb6edb18477`·점유 2448ms·볼륨 0.55로 되돌려, 일반 전투와 보스 전투 패배가 다시 같은 소리를 낸다. 재생 코드와 큐 이름은 바꾸지 않았다.

실시간 전투 분석 지표 아이콘(2026-10-13) 3종은 `Assets/UI/LiveAnalysis/`에 두고 `manifest.json`이 그룹 `D3vBO` RUID의 정본이다: 가한 피해=파란 칼, 받은 피해=파란 방패, 지원량=두꺼운 연두 +(원본 `SourceAssets/redesign/ui-parts-v1/assets/icons`, `process_icons.py`가 +를 연두로 재채색). RUID는 `tools/msw/builders/patch_party_status_live_analysis.cjs`의 `ICON`에 하드코딩되어 있으므로 교체 시 빌더 상수를 바꾸고 다시 실행한다.

### 노드 도착 팝업·탐험 포기 확인 창 스킨 (2026-10-09)

노드 도착 팝업(`NodeFunctionChoiceRoot`, "채굴할까요?" 등)과 탐험 포기 확인 창(`AbandonConfirmRoot`)도 검은 상자 대신 이벤트 창과 같은 청동 부품을 쓴다. 같은 `Assets/UI/DungeonEvent/manifest.json`의 `panel-window`·`panel-inset`·`illust-frame`·`divider`·`button-primary`·`button-secondary`를 `tools/msw/builders/patch_dungeon_choice_window_ui.cjs`가 적용한다(`build_manual_exploration_ui.cjs` 뒤에 실행, 재실행해도 결과 같음). 새 이미지는 임포트하지 않았다. 도착 팝업 왼쪽 `Window/Stage/Illustration`은 그곳과 어울리는 기존 이벤트 일러스트를 `PresentationAssetData`의 `EVENT.<eventId>.ILLUSTRATION` 키로 다시 쓴다: 몬스터·기습 `evt_predator_tracks`, 채광 `evt_collapsed_mine`, 유적 `evt_sealed_chest`, 휴식 `evt_forgotten_camp`. 매핑은 `ManualExplorationMapViewPolicyLogic.ApplyNodeFunctionChoiceLook`(`variant`별 소제목 키와 그림 키, `BuildNodeFunctionChoice`와 2026-10-11 휴식 도착 안내 `BuildRestArrivalNotice`가 함께 씀)이고, 키가 없거나 RUID가 비면 그림 칸(`Stage`)을 숨기고 질문만 보인다. 그림 오른쪽 금색 소제목은 `ui.manual.node_function_choice_kicker_*`(LocaleAdventureData)다.

### 생명의 샘 일러스트

`EVENT.evt_life_spring.ILLUSTRATION`은 D3vBO 그룹 리소스 저장소의 sprite `8825b7d8eeac4fb6bc27239a5f1884e7`을 사용한다. 원본은 `GameCatalog/assets/events/images/evt_life_spring.png`(1536×1024, 3:2), 생성 문구는 같은 폴더 상위 prompts.json에 보관한다. 기존 행운의 샘·낡은 제단의 어두운 과슈 화풍을 참고했다. 선택·결과 단계는 같은 일러스트를 유지하며 `TEMP_DAMAGE_TAKEN` HUD는 STATUS.VULNERABLE.ICON 그림을 공유하고 status.shared.temp_damage_taken.* 문구로 실제 효과를 설명한다. 이벤트 자체의 저주 문구는 LocaleAdventureData에 유지한다.

### 공용 버프·디버프 아이콘

`Assets/UI/StatusIcons`의 활성 원화는 공용 효과용 16종 + 기본 대체용 2종이며 D3vBO 그룹 sprite/skill 리소스를 사용한다. `icon_policy.json`이 활성 그림과 별칭을 결정하고 manifest.json은 실제 RUID와 퇴역한 업로드의 RUID 기록을 보관한다. 고유스킬 공식 아이콘의 테두리·밝은 내부 배경·그림 비율을 참고해 내장 imagegen으로 32×32 RGBA PNG 18종을 다시 제작했으며 바깥 모서리는 투명하다. 이전 수작업 SVG와 재생성 스크립트는 폐기했다. 미사용·중복 전용 PNG/SVG 23쌍은 활성 파일에서 제거했다. `apply_catalog.py`가 상태·자산·PC/mobile variant·로케일 카탈로그를 함께 맞춘다. 약화/피해량 감소, 취약/받는 피해량 증가는 그림만 공유하고 각 효과 판정을 유지한다. 전용 스킬 아이콘이 있으면 우선하며 HUD는 그림 전체를 틴트하지 않는다. `GameCatalog/index.html` 스킬 탭은 기본 대체용 2종을 숨기고 효과용 16종의 사용 효과를 표시한다.

보상·약탈 정산의 보급은 `UI.REWARD_ITEM.SUPPLY`에 연결한 기존 고기 sprite `8f60ea094565421192284c7b364382d5`를 사용한다. PC/Mobile 변형과 탐험 HUD `SupplyChip` 재생성도 이 키를 공유한다. 보급은 세션 보급 수치이며 저장 아이템 행을 추가하지 않는다. `RewardSummaryUILogic.BindResourceIcon`은 전용 자원 표시가 없는 재화와 `ITEM` 기본형을 `GrowthItemCatalogLogic`의 이름·아이콘으로 표시하며, 빈 매핑은 경고를 남긴다.

외모 변경 확장 카탈로그: 피부 22개·귀 모양 4개·귀걸이 98개·얼굴 장식 100개·눈 장식 100개를 사용한다. 2026-09-30 공식 전체 아바타 목록의 `ear-*` 4개를 Ear 슬롯으로 분리했다. 헤어·얼굴의 공식 색상 그룹을 완성하는 변형 419개는 기존 인덱스 뒤에 추가하고 `colorVariantOnly=true`로 신규 생성 추첨에서 제외한다. 머리(Head)는 엔진이 피부색에 맞춰 관리한다.


메인 에너지 충전 버튼: `Assets/UI/EnergyRecharge/manifest.json`의 `DE_UI_EnergyRecharge_WhitePlusCutout_64`, D3vBO RUID `1195d81029a34acda40032da9f4feab1`을 사용한다. 64×64 PNG의 흰 원은 불투명, 중앙 +와 원 바깥은 알파 0이다. 원본 도형은 같은 폴더의 `white-circle-plus-cutout.svg`에 보존한다. Bilinear·Clamp·중앙 pivot·border 0이며 40×40 버튼에서 Simple·비율 유지·흰색 틴트로 표시한다. + 텍스트는 비활성화하고 기존 버튼·터치 영역·클릭 연결은 유지한다. UIBuilder 저장 시 `home_energy_button.cjs`가 적용한다.

리그 진행권 충전 `LeagueRechargeButton`은 위 에너지 충전 PNG/RUID를 공유한다. 40×40 기준 크기에서 흰색 틴트·Simple·비율 유지로 표시하고 + 텍스트를 끈다. 위치는 리그 진행하기 글자와 같은 y 중심이며 기존 x·클릭 연결은 유지한다.

두 충전 버튼의 ColorTint 설정은 ColorMultiplier=1과 알파가 0보다 큰 선택색을 유지한다. 리그 버튼의 누락 필드가 0으로 직렬화돼 아이콘이 사라지던 설정을 공용 UIBuilder 및 원본 레이아웃 빌더에서 보정했다.

공개 아이템 표시 등급: `EquipmentVisualData.equipmentLevel`은 `EquipmentCatalogData.level`과 같아야 합니다. 서버 전용 장비 카탈로그를 클라이언트에서 조회하지 않고 이 공개 외형 값으로 장비 테두리 등급을 계산합니다. `generate_phase10_locale_visual_data.cjs`와 `item_grade_frames.test.cjs`가 두 값의 일치를 검사합니다. 새 아이템 표시 UI는 상점을 제외한 여러 아이템의 그리드일 때만 프로젝트 UIBuilder의 `item_grade_frame_policy.cjs` 대상에 등록하고, 표시 시 `ItemGradePresentationLogic.ApplyItemStripe`로 등급을 지정하며 빈 항목에는 빈 ID를 전달합니다.

충전 + 아이콘은 에너지·리그 모두 40×40 기준 크기와 동일한 ColorTint 상태를 사용한다. 비활성 상태도 불투명 흰색이며, 공용 눌림 피드백만 회색이다. 리그 충전 버튼은 ResizeTree의 가로 확장 대상에서 제외하고 균등 배율 (1,1,1)을 사용해 원형을 유지한다.

## 중앙 리소스 참조 보완 (2026-10-01)

기본 공격의 투사체/적중 및 근접 시전/적중은 PresentationAssetData의 COMBAT.BASIC_PROJECTILE.FLIGHT/HIT와 COMBAT.BASIC_MELEE.CAST/HIT를 사용한다. 바위 장애물은 COMBAT.OBSTACLE.ROCK, 추가 내비게이션 피부는 UI.NAV_BUTTON.PRESSED·UI.HUB_SKIN.SQUARE, 허브 스냅샷 원본은 UI.HUB_SNAPSHOT.RESOURCE_* 키로 관리한다. UI 투어의 클릭음은 UI.CLICK_PRIMARY다.

같은 owner+slot을 서로 다른 키로 중복 등록하면 카탈로그는 로드를 거부한다. 스냅샷 저작 도우미 presentation_asset_refs.cjs는 실제 등록된 RUID만 asset:<key>로 바꾸고 알 수 없는 값을 거부한다. 런타임은 새로 디코딩한 스냅샷만 해석하므로 원본 캐시를 변경하지 않는다. 새 이미지 업로드가 필요한 경우 기존 규칙대로 그룹 D3vBO의 리소스 저장소를 사용한다.

### 던전 테마 연결 (2026-09-29)

숲·설원·용암·유적·협곡의 기존 등록 그림 5종을 20개 던전에서 공용 사용한다. 통합 던전 15개(`DUN_NLOW_/NMID_/NUP_*`, 2026-10-24)도 자체 행 없이 같은 테마의 하급 행(`SELECT_BACKGROUND`·`MAP_BACKDROP`·`MAP_REPEAT_BACKDROP`·`COMBAT_BACKDROP`)으로 대체된다(`PresentationAssetCatalogLogic.FindRuid`). CANYON은 UNDERWATER, VOLCANO는 LAVA, GLACIER는 SNOW의 호환 별칭이다. 개별 던전 그림을 등록하면 그 행이 우선한다. `DungeonThemePresentationLogic`은 차원 보스의 실제 monsterId로 LOTUS/DAMIEN/LUCID/WILL 색을 선택하며 맵 그림은 유지한다. 새 그림·보스 애니메이션 추가는 테마 변경에 포함되지 않는다. BGM은 2026-09-30 사운드 작업에서 연결했다. Maker 표시 확인은 미완료다.

## 사운드 교체 (2026-09-30)

2026-10-01 효과음 변경: COMBAT_REPORT_READY(전투 보고서 준비), ADVICE_SHOW(안내 표시), UI_BACK(뒤로가기), UI_NOTICE_BANNER(알림), LOOT_PICKUP(전리품 획득)을 각각 짧은 차임·기본 클릭·기본 클릭·디지털 알림·아이템 획득으로 교체했다. 공식 상세의 길이에 맞춰 occupancyMs를 올림 보정했으며 기존 음량과 중복 재생 정책을 유지한다.

2026-10-03 버튼음 통일: `UIInteractionFeedbackLogic`이 닫기·뒤로 버튼에 내는 `UI_CLICK_BACK`과 탭 버튼의 `UI_TAB`도 `UI_BACK`·`UI_CLICK_PRIMARY`와 같은 기본 클릭 `972843e759204d3e9ad84e7d3fa94f83`(0.262초, 점유 262ms, 음량 0.3)을 쓴다. cue 키와 이름 기반 분류는 그대로이며 우선순위·쿨다운도 유지한다. 2026-10-04 재배정: HOME은 관리에 등록되어 있던 `8d329b0f7c38425ea3865dd805facea9`를 `MAPLE_HOME`으로 재생한다. 기존 홈의 ChuChu LobbyBGM(`6b68d1ba391643fab60cd5f726cad64c`, sound-216, 196초, 음량 0.25)은 `APPEARANCE_CHUCHU_LOBBY`·APPEARANCE 상태로 옮겼다. 관리·대원 상세·대화·소셜은 홈 곡을 공유하고, 외모 변경과 상점은 각각 자체 곡을 재생한다. 외모 변경에서 대원 상세·정비로 돌아오면 홈 곡으로 복귀하며, 설정·도감 등 오버레이는 현재 곡을 유지한다.

`BGMTrackData.startSeconds`는 최초 시작 및 반복 복귀 위치(초)다. EXPLORATION=16, NODE_DANGER=5이며 나머지는 0이다. 2026-10-04부터 THEME_FOREST/SNOW/LAVA/RUINS/CANYON 5행은 기존 협곡 음원(7586bf26fa90474fa04bf5d4204c30ce)을 0초부터 공유한다. trackId와 stateKey는 테마별로 유지하며 향후 각 행의 ruid·시작 위치를 개별 교체할 수 있다. `BGMStateLogic`은 0초 곡을 SoundService.PlayBGM으로 재생하고 SetBGMVolume으로 음량을 조절한다. 오프셋 곡은 상시 활성 `CommonBackgroundUI/BGMSpeaker`의 독립 SoundComponent(Bgm=false)를 사용한다. 음량 0에서 Play를 먼저 요청하고 클립 로드·재생 시작을 확인한 뒤 SetTimePosition으로 이동하여 현재 Master×BGM×트랙 음량을 복원한다. 서비스의 사전 로드만으로 컴포넌트 준비가 끝났다고 가정하지 않으며, 로드 확인 후 Play를 다시 호출하지 않는다. 오프셋 곡은 종료 감지 후 같은 절차로 지정 지점부터 반복한다. UI 참조가 늦으면 경로로 다시 연결하고, 15초 대기 실패 후에는 다음 동일 상태 요청으로 재시도할 수 있다. 대화·관리·소셜은 ApplyState에서 HOME으로 통합하여 화면 이동 중 위치와 진행 중인 페이드를 유지한다. 사운드 시연도 같은 시작 위치를 사용하며, 정지·선택 변경·세션 종료는 로딩과 반복을 취소한다.

`AudioCueData.csv`는 공통 UI·탐험·결과·평타·상태와 `SKILL_CAST:<skillId>`·`SKILL_HIT:<skillId>`·`SKILL_PROC:<skillId>`를 소유한다. MonsterSkillData 189개와 고유 스킬 단계 50개의 3개 phase(717행)가 등록되어 있고, 공통 cue 67행과 시연 전용 후보 50행을 더해 총 834행이다. 스킬 시각 RUID를 사운드에 넣지 않는다. 2026-09-30 음원 교정: 201개 스킬의 603개 phase cue는 168개 고유 음원을 사용한다. 실제 스킬 효과에 맞는 공식 원본 팩의 Use/Hit를 우선하고, 음원이 없거나 시각 팩의 의미가 다르면 같은 공격·속성의 검증된 음원을 지정한다. 난수·ID 해시 배정과 Loop/End의 타격음 전용은 사용하지 않는다. 회복·정화와 스택 발사도 해당 스킬 HIT/CAST를 우선한다. 사용/적중/발동 기본 음량은 0.32/0.36/0.48, 적중 우선순위는 60이다. `soundCategory`는 시연 세부 분류, `sourceLabel`은 실제 음원 출처 이름이며 재생 정책과 별개다. RUID별 공식 유형·초 단위 길이·원본 pack/path는 `Docs/Assets/AudioCueSources.json`에 기록한다. 음원을 교체하면 공식 API의 audioType/길이를 확인하고 occupancyMs를 길이(초×1000, 올림) 이상으로 조정한다. 동적 몬스터 음원은 MonsterVisualData의 3개 SFX 슬롯을 유지하며 COMBAT_MONSTER_* 점유 창은 3000ms이므로 더 긴 음원으로 교체할 때 정책도 조정한다.

`BGMTrackData.csv`는 외모 변경 APPEARANCE를 포함해 20개 상태/20행이다. EXPLORATION은 캐릭터 선택·탐험 로딩, NODE_DANGER는 침략/폐쇄 경고/보스 노드, THEME_*는 5테마 활동 장면, COMBAT/BOSS/COMBAT_LOTUS·DAMIEN·LUCID·WILL은 전투다. 배경 음악은 BGMStateLogic만 재생한다. 볼륨 설정의 master/bgm/sfx와 페이드 중 음소거를 유지한다. 프로젝트 음량과 별개로 Maker Edit > Preferences > 사운드의 배경음악·효과음 켜기가 해제되면 실제 출력은 무음이다. IsPlayBGM=true만으로 가청 출력을 판정하지 않는다. RUID 출처·용도·청취 체크는 `Docs/plan/Maple_Audio_RUID_Catalog_20260929.md`를 따른다.

2026-09-30 공통 효과음 재선정: 기존 승리음은 DEFEAT에 이관하고 VICTORY·UI_REWARD_FANFARE는 새 팡파르를 공유한다. COIN_PICKUP·LOOT_PICKUP, 상태 분류의 BUFF_APPLY·DEBUFF_APPLY·HEAL_BUFF, 버튼 분류의 나머지 9개 고정 cue를 교체했다. UI_CODEX_OPEN·UI_PANEL_SLIDE·UI_REPORT_OPEN은 유지한다. 각 cue의 sourceLabel과 occupancyMs는 새 공식 음원 설명·길이를 반영한다. 스킬별 603개 phase cue와 동적 RUID 슬롯은 그대로다.

같은 RUID를 쓰는 효과음은 cue ID·concurrencyGroup·동적 override가 달라도 최소 80ms 간격과 최대 3개 동시 점유를 공유한다. 수치는 `UIPresentationRuleData`의 `AUDIO_RUID_COOLDOWN_MS`·`AUDIO_RUID_MAX_VOICES`로 조절하며 기존 cue별 cooldown·그룹 한도도 계속 적용한다. 제한 초과 요청은 기존 소리를 끊지 않고 생략하고, 그룹 정리로 실제 중단하지 못한 공유 음원도 점유 종료까지 합산한다. RUID별 음량과 50% 기준값은 `SoundVolumeData`가 계속 소유한다.

전투 노드(NODE)에서는 AudioCueLogic이 UI_CLICK_PRIMARY·UI_CLICK·UI_CLICK_DYNAMIC·UI_HOVER를 요청 시점과 지연 재생 시점 모두 차단한다. 일반 버튼·캐릭터 선택·드래그·위젯 입력음이 전투 연출에 섞이지 않으며, 타격·스킬·보고서 열기 등 의미 효과음은 유지한다. 노드를 벗어나면 일반 입력음이 다시 적용된다. 일반 클릭 2개 cue는 공식 Universal Resource Collection의 Button Click SFX 972843e759204d3e9ad84e7d3fa94f83(0.261초, 점유 262ms; 메이플스토리 원본 BtMouseClick과의 동일성은 미확인)을 사용한다.

- 사운드 시연(2026-10-14): Maker 홈 → 시연 메뉴 → 사운드 시연은 `Navigate("OPEN_SOUND_SHOWCASE")`로 연다. 기존 효과음·스킬·몬스터·BGM 목록과 검색·재생·정지·반복·이전·다음에 음원별 0~100% 정수 슬라이더, ±1 버튼, 50% 복원, 음량 저장·저장 연결을 제공한다. `SoundVolumeData.csv`는 RUID별 `volumePercent`를 저장하며 누락값은 50이다. 50%는 기존 음량 그대로, 51%는 1.02배, 0%는 음소거이며 같은 RUID는 조절값을 공유한다. 기존 cue/track 기준 음량과 개인 master/bgm/sfx는 유지하고 `volumePercent / 50`을 추가로 곱한 뒤 최종 출력을 0~1로 제한한다. 초안은 미리 듣기에만 적용되며 선택·검색·화면 이동 중 유지한다. `StartSoundSimulator.cmd`(기존 `StartArtSimulator.cmd`와 같은 저장 도구)를 실행하고 저장하면 `SoundVolumeEditorLogic`의 Maker 전용 RPC → 고정 로컬 `/v1/sound-volumes` → `SoundVolumeData.csv` 원자 교체와 ACK를 거친 뒤 현재 게임 재생에도 반영된다. 저장한 CSV는 Refresh·재실행·배포 뒤에도 사용하며 공개 플레이에는 편집·HTTP 호출이 없다. 버전 충돌·저장 실패는 초안을 보존하고 저장 완료로 표시하지 않는다. 시연 중 일반 cue/BGM은 멈추고 홈 복귀 시 음악을 복원하며 종료 때는 재시작하지 않는다. 계정 데이터·개인 음량 설정·운영 DB는 변경하지 않는다.

2026-10-06 영입 성공 사운드 확정: 후보 03 오케스트라 팡파르(`612db5a626d04ae194a4de97b6846c52`, 약 3.187초)를 `RECRUIT_BURST`에 적용했다. 두근거림과 편지 찢기 A/B·완료 소리는 유지한다. `StartBurst`에서 박동과 남은 영입 소리를 정지하고, `ApplyRevealContract`에서 카드가 처음 보이는 프레임(t>0)에 모든 등급이 같은 팡파르를 한 번 재생한다. 카드 등장 뒤 펼침·별·서명·도장·반짝임·추가 보상 팡파르를 재생하지 않는다. 건너뛰기·감소 모션도 카드 표시 때 한 번이며, 카드 진행 중 정착 건너뛰기는 재생 중인 팡파르를 중단하거나 다시 재생하지 않는다. 화면 닫기·세션 종료는 영입 소리를 정리한다. 후보 10개의 시연 목록은 유지하며 `Docs/Assets/Recruit_Sound_Candidates_20261006.md`에서 볼 수 있다.

2026-10-15 곡괭이 사운드 후보(시연 전용): 사운드 시연 `공용 > 곡괭이` 탭(2026-10-16부터 `미니게임` 탭)에 후보 10개를 `AudioCueData.csv`의 `MINING_PICKAXE_PREVIEW_01~10`(분류 `MINING_PREVIEW`, 음량 0.55)으로 등록했다. 01~07은 내려찍는 순간의 타격음 후보(01 짧은 금속 내리치기 `d3108d8baab446d1a5f8668e5a3bedf9` 0.26초 추천), 08~10은 진행도 100%에서 광석이 부서지는 파괴음 후보(08 묵직한 파편 `87afe542b3a2443c9a52958628789644` 추천)다. 이름은 `LocaleGeneratedUIData.csv`의 `ui.sound.mining_candidate.NN`·탭 이름 `ui.sound.mining_candidates`, 원본 경로·길이는 `Docs/Assets/AudioCueSources.json`, 후보 목록은 `Docs/Assets/Mining_Pickaxe_Sound_Candidates_20261015.json`에 있다. 2026-10-15 최종 선택: 후보 01을 실제 타격음 `MINING_PICKAXE_HIT`(음량 0.45), 후보 10을 광석 파괴음 `MINING_ORE_BREAK`(음량 0.5)로 등록했다(분류 `COMBAT`, 그룹 `MINIGAME`). `ManualExplorationMiningPresenterLogic.PlayStrikeSounds`가 버튼을 누른 순간이 아니라 곡괭이가 내려찍히는 `StrikeImpactSeconds`(0.17초, `swingT1` 2프레임) 시점에 타격음을 재생하고, 진행도 100%를 채운 타격에서만 광석 파괴음을 함께 재생한다. 채광 타격은 더 이상 `UI_CLICK_PRIMARY`/`UI_NOTICE_BANNER`를 재생하지 않는다(자물쇠는 유지). 시연용 후보 10개는 비교용으로 남긴다.

2026-10-16 자물쇠·화살 사운드 후보(시연 전용): 사운드 시연 `효과음 > 미니게임` 탭(기존 `곡괭이` 탭 이름 변경, 같은 분류 `MINING_PREVIEW`)에 후보 30개를 `AudioCueData.csv`의 `MINIGAME_SOUND_PREVIEW_01~30`(음량 0.55)으로 등록했다. 용도별 5개씩: 01~05 자물쇠 초록 성공 찰칵(01 맑은 금속 클릭 `96b51917b88744599fde8ab50aaf37a3` 추천), 06~10 4번 성공 후 상자 열림(06 잠금 풀리고 삐걱 열림 `405e6cf9822c41c4865b941b296b0c81` 추천), 11~15 성공 알림(11 밝은 완료 알림 `796a7d6af19d4dff8d265bd4f768f21d` 추천), 16~20 실패 시 잠기는 소리(16 뚜껑 닫히며 걸쇠 잠김 `4ed1a941191b49729b888419063ce1d7` 추천), 21~25 화살 발사(21 작은 물체 날아감 `6897f591af3e4d45a1e702360fd654e1` 추천), 26~30 화살 맞음(26 짧은 둔탁한 타격 `ecff42bf15b345c3a569eaca2a6a5c93` 추천). 추천은 이름 끝 ★로 표시한다. 이름은 `LocaleGeneratedUIData.csv`의 `ui.sound.minigame_candidate.NN`, 원본 길이·설명은 `Docs/Assets/AudioCueSources.json`, 후보 목록은 `Docs/Assets/Minigame_Lock_Arrow_Sound_Candidates_20261016.json`에 있다. 게임에는 아래 선택분만 연결했다.

2026-10-16 자물쇠·화살 사운드 적용: 시연 후보 02·09·14·19·22·28을 `AudioCueData.csv`의 게임 cue로 등록했다. `LOCK_CLICK`(02 날카로운 짧은 클릭 `1c3585ad42db40659e3b5ff70bf6a682`, 초록 판정마다), `LOCK_CHEST_OPEN`(09 무거운 상자 긁힘 `c19e8f28190546d0bde2d70e9befa332`, 진행도 100%를 채운 순간), `LOCK_SUCCESS`(14 차임벨 `12b4d94aca704623ac7a62095ac8f621`, 실패하지 않은 자물쇠의 `Finish`), `LOCK_FAIL`(19 짧은 달그락 `103c75883a844cc4abb0663413a9c336`, 무입력 세 번 연속 실패), `ARROW_FIRE`(22 짧은 바람 가름 `6e1ff144b36649a681bad20b84b90625`, 경고 후 화살이 날아가는 순간), `ARROW_HIT`(28 강한 임팩트 `4a09e73ee43d467695cd9e2768ed8d11`, 피격). 상자 열림·성공은 서로 끊지 않도록 동시 재생 묶음을 `MINIGAME_CHEST`·`MINIGAME_RESULT`로 나눴다. 자물쇠 빨강 판정과 무입력 경고는 기존 `UI_NOTICE_BANNER`를 유지한다.

## 전투 버프·디버프·스택 아이콘 (2026-09-29)

`GameCatalog.cmd`의 스킬 탭과 같은 `MonsterSkillData.iconRuid`·`UniqueSkillEvolutionData.iconRuid`를 전투 상세와 대원/몬스터의 게이지 아래 상태 줄에 사용한다. 일반 상태 부여와 시간제 보너스는 원인 `skillId`가 있으면 상태 스냅샷에 보존한다. 원인 스킬이 없는 과거 기록과 공통 HUD는 아래 `PresentationAssetData`의 `STATUS.*.ICON`을 사용한다. PC/mobile variant도 함께 교체한다. `MANA_REGEN_STOP`은 MANA_SEAL, `V2_ROOT`는 SLOW 아이콘을 공유한다. 미등록 상태는 STATUS.DEFAULT.ICON을 사용한다. 아래 이미지는 기존 `master/skill_icons.json`에서 검증한 정적 sprite를 재사용한다.

| 상태 키 | 아이콘 원본 스킬 | RUID |
|---|---|---|
| `STUN` | D3vBO ?? ?? | `ca53dba648f34eef83cafed98c40e71c` |
| `SLOW` | D3vBO ?? ?? | `d3b9ac2ff352424a9d4e537e8ec77e8f` |
| `WEAKEN` | D3vBO ?? ?? | `d24ea6ee593b43e6ae329bcf754e309f` |
| `BLEED` | D3vBO ?? ?? | `f219aac9ef314c4da1642c4a741b763b` |
| `POISON` | D3vBO ?? ?? | `41332c4c06b24e3e906437c7cd5fa1b5` |
| `BURN` | D3vBO ?? ?? | `e7c11f6d22e4439cbec7c63528ac9c3d` |
| `VULNERABLE` | D3vBO ?? ?? | `6909d310212543499a91c4f91efdea89` |
| `MANA_SEAL` | D3vBO ?? ?? | `1e9dc3a1d4644779b09514f5c2a357d8` |
| `TEMP_DAMAGE_DONE` | D3vBO ?? ?? | `ecfd4725c3ea4cc6a0dd61e2241f5a44` |
| `TEMP_HEALING_DONE` | D3vBO ?? ?? | `d20237000c3544e7913e4b68e3dd9dc2` |
| `TEMP_DAMAGE_REDUCTION` | D3vBO ?? ?? | `e7dcca67baad41e8b3d5c7b04b9581d6` |
| `SHIELD` | D3vBO ?? ?? | `138c2adaa9244a5996a2f0a17483f58a` |
| `DEFAULT` | D3vBO ?? ?? | `2bc8c52001804e4fa13b983971a7c723` |

`CombatInspectionPresenterLogic`·`PartyStatusHudPresenterLogic`은 정사각 이미지 본체를 흰색 불투명·`ImageType.Simple`·`PreserveSprite.None`으로 슬롯 RectSize에 맞춰 표시하고 버프/디버프 색을 테두리에만 적용한다. 빌더에서 Icon을 기본 어두운 반투명 패널로 만들지 않는다. Icon은 가운데 앵커·피벗, LocalPosition=(0,0)을 사용한다. 원본 32×32 스킬 이미지의 모서리 피벗을 보존하는 AspectOnly는 파란 테두리 밖으로 그림을 이동시킬 수 있으므로 슬롯에 사용하지 않는다. `build_combat_inspection.cjs`는 `MonsterHPTemplate`에 5칸짜리 InspectionStrip을 작성하며 5개 초과 시 4개 아이콘과 +N을 표시한다. 아군 상태는 고정 HUD를 사용한다. 상태 슬롯은 36px이며 스택 숫자는 검은 배경의 흰색 24px로 실제 투영값을 표시한다. `lib/skill_icon_ui.cjs`가 전투·시연의 스택 배지와 쿨타임 오버레이를 공통 작성한다. 쿨타임은 Radial360 잔여 영역을 줄여 12시부터 시계 방향으로 아이콘을 드러낸다. 머리 위 줄은 가운데 앵커·하단 피벗을 쓰며 실제 슬롯 개수로 폭을 줄인다. 위치는 `WriteActorPosition`이 배우 전체 크기·피벗·확대·기울기와 스프라이트의 추가 배율·오프셋을 반영한 위쪽 경계에서 4px 띄운다. 아바타의 상단 1/3을 임의로 빼지 않으며 큰 모자·보스 확대·반전·회전에도 표시 영역과 겹치지 않도록 계산한다. HP 라벨의 -28px 오프셋을 보정하고 이동·정지 중 넉백에서도 상태 줄과 문구를 함께 갱신한다. 상세의 `Portrait/Monster`에도 흰색 불투명 Simple·원본 비율을 명시한다.

2026-10-01 환경 효과음 제거: 숲 새소리·바람·용암·이동 심장박동·보스 경고 5종을 AudioCueData와 재생 호출에서 삭제했다. 사운드 시연의 환경 분류 및 활동 중 8초 주기 재생을 제거했다. 탐험·위험 지역·보스·테마 배경음악은 유지한다.

2026-10-01 탐험 음악 전환: 캐릭터 선택과 MANUAL/AUTO 로딩 중에는 EXPLORATION을 유지한다. 로딩창 종료 시 현재 화면 음악을 다시 결정하며, 탐험 지도와 활동 장면은 던전의 THEME_FOREST/SNOW/LAVA/RUINS/CANYON을 사용한다. 같은 테마의 지도·활동 전환은 음악을 재시작하지 않는다. 기존 위험 노드(NODE_DANGER)·전투·결과 음악 전환은 유지한다.

## 장신구 귀고리 리소스 (2026-10-01)

장신구 17종은 메이플노트 클래식 공용 귀고리의 이름·원본 아이콘과 대응하는 MSW 공식 `earaccessory`를 사용합니다. `Docs/Assets/AccessorySources.json`에 구명칭·현재명·원본 아이템 ID/URL·공식 이름/RUID를 기록합니다. `EquipmentVisualData.avatarSlot=EAR_ACCESSORY`, `rendererContract=EQUIP_AND_ICON`, `iconImageRuid=thumbnail://<avatarItemRuid>`이며 머리/신발 임시 이미지는 사용하지 않습니다. 2026-10-21부터 장착한 장신구는 대원 아바타의 귀고리 슬롯(`earAccessoryRuid`)에 그려집니다(이전에는 `ICON_ONLY`로 외형 불변). 리소스를 바꿀 때 정본 표시명·다국어 이름·출처 기록도 같이 맞춥니다. 능력치 원본은 부록13 §2.4 및 `EquipmentCatalogData.optionsJson`입니다.

새 장비 분류를 추가할 때는 `PresentationAssetCatalogLogic`, 서버 `ContentValidatorLogic.ValidateEquipmentVisualMappings`, `generate_phase10_locale_visual_data.cjs`의 허용 슬롯을 같이 확인합니다. 하나라도 누락되면 시작 검증이 `EQUIPMENT_VISUAL_INVALID`로 실패해 전체 UI 로딩이 막힐 수 있습니다. `equipment_option_contract_regression.py`의 실제 CSV 기반 시작 검증이 귀고리 분류를 포함합니다.

원거리 일반 공격: `PresentationAssetData`의 `PROJECTILE.ARROW.DEFAULT` 화살 클립 `2ddccada5b02442897c557596d0cfdc6`(MSW 아이템 리소스 "활전용 화살", 44×16, 촉이 왼쪽)을 배치 전투 ARROW 기본 공격에도 사용한다. 2026-10-17 이전 값 `81c583edfd514e0d9aa255b20c429097`은 보라색 스킬 화살 이펙트였다. 화살은 원본 크기 그대로(세로 압축 없음) 쓰고, `FlipX=true` 뒤 비행 방향 각도로 회전한다. MAGIC 기본 공격은 에너지 볼트 `d393500fd23f4537a2dd1f65089fc4a1`을 사용한다. `PlacementCombatEffectsPresenterLogic.BasicAttackVisual`과 사전 로드 목록에서 두 종류를 구분하며, 스킬별 연출 데이터는 유지한다.

### ??? ??? ????

AudioCueData? 645??? ?? ???????? ??? 8?? ????. ? 8?? soundCategory? UI?REWARD?COMBAT? ???? sourceLabel? ?? ???? ???? ????. UI_ERROR? develop? 81122a7025f84ffbb31b3989476ba080? ?? ?? ??? ????. ? ??? ?? ??? ??? ??? ???? ???.


에셋 감사 정리: `UI.REWARD.UNKNOWN_ICON`은 기존 보상 대체 이미지를 공통 키로 관리한다. 맵의 기본 패널은 `UI.WARM_BYPASS.COMMON`, 기본 화살과 적중 이미지는 `PROJECTILE.ARROW.DEFAULT`·`COMBAT.BASIC_MELEE.HIT`을 사용한다. 리소스를 새로 등록하지 않고 기존 RUID를 카탈로그에서 조회한다. 던전 스킨 생성기는 기본 dry-run이며 `--check`는 읽기 전용, `--publish`는 검증된 생성물을 원자 반영한다.


2026-10-04 로딩바 보정 갱신: `IllustratedLoadingLogic.SetProgress`는 투명 여백을 포함한 최종 FillAmount를 계산한 다음 한 번만 쓴다. 보정 전 ratio를 렌더러에 먼저 쓰면 95%에서 본체가 약 99.6%로 보이는 중간값이 생기므로, `UI.LOADING.CHROME` 조회와 보정을 먼저 끝낸다. 다른 그림은 일반 ratio를 한 번만 쓰며 기존 진행률/레이아웃은 유지한다.


2026-10-04 호버 효과음 제거: `AudioCueData.UI_HOVER.enabled=false`로 버튼·슬라이더·터치 영역의 마우스 올림과 같은 cue를 쓰던 휠 피드백 소리를 비활성화한다. UITouchEnter/Exit 구독은 툴팁·포인터 상태 추적에 계속 사용하고 클릭·드래그·확정 효과음은 유지한다. 사운드 시연 목록도 기존 enabled 필터로 이 항목을 제외한다.

전술행동 매복·흔적 지우기 아이콘(2026-10-06): `Docs/Assets/HomeBlueSoftVolumeAssets.json`의 `icon-ambush`(바위 뒤 단검)·`icon-erase-tracks`(쓸려 사라지는 발자국)는 그룹 D3vBO에 등록한 투명 PNG다. 원본과 생성 프롬프트는 `SourceAssets/redesign/ui-parts-v1/assets/icons/icon-ambush.png`·`icon-erase-tracks.png` 및 같은 이름의 `-prompt.txt`에 둔다. `node tools/msw/builders/patch_tactical_menu_ui.cjs --icons-only`는 현재 버튼 위치·크기를 유지하고 두 이미지 참조만 갱신한다. 2026-10-25부터 흔적 지우기는 전술 메뉴 버튼이 아니라 보급품 오른쪽 토글이며, `icon-erase-tracks`는 그 토글의 `EraseTraceToggle/Icon`(40×40)에 쓴다(`patch_manual_erase_trace_ui.cjs`).

리그 등급 배지(2026-10-06): Docs/Assets/HomeBlueSoftVolumeAssets.json의 icon-league-bronze/silver/gold/platinum/diamond 5종은 그룹 D3vBO 투명 PNG다. 원본과 생성 프롬프트는 SourceAssets/redesign/ui-parts-v1/assets/icons/icon-league-<tier>.png 및 같은 이름의 -prompt.txt에 보관한다. node tools/msw/builders/patch_home_league_tier_badges.cjs는 현재 메인화면을 유지하면서 LeaguePanel/TierBadge와 제목 왼쪽 여백만 적용한다. 기본 본부·리그 패널·HOME 테마 빌더에서도 같은 함수를 호출한다. 본부 배지는 56×56, Simple/AspectOnly, Bilinear/Clamp, RaycastTarget=false이며 서버 tierId로 표시할 등급을 선택한다. 리그보상 카드도 같은 5종을 48×48로 재사용한다(`league_reward_card_ui.cjs`의 `applyLeagueRewardTierBadges`). 각 리그명 왼쪽에 배지를 두고 이름 150px, 보상 시작 240px로 배치한다.

운영자 개인 우편 선택 그리드는 기존 GrowthItem 아이콘·스킬석 바탕/스킬 삽입 아이콘·EquipmentVisualData 장비 아이콘과 `UI.RESOURCE.ENERGY`를 재사용한다. `patch_operator_mail_asset_grid.cjs`가 14열 가상 그리드와 선택 품목 아이콘을 작성한다.


에너지 충전창 아이콘: patch_energy_purchase_blue_sky.cjs의 RateRow와 Summary는 본부의 기존 차원결정 HUD·에너지 아이콘 RUID를 재사용한다. 새 이미지 등록은 없다. Simple·AspectOnly·RaycastTarget=false로 표시하며 DescText/GainText 숫자 바인딩도 같은 UIBuilder 쓰기에서 주입한다. 리그 선택은 일반 던전의 기존 UI.DISPATCH_ROSTER_CARD.AVAILABLE/SELECTED 파츠와 공용 대원 카드 표시기를 그대로 재사용한다.

시설 업그레이드 효과 아이콘(2026-10-09): `Assets/UI/FacilityUpgrade/manifest.json`의 time·discount·potential·slots·preference 5종(128×128, 하늘색 원형 배지+흰 글리프, Codex image_gen 원본은 `raw/`, 가공은 `process_assets.py`)을 D3vBO에 등록했다. `PresentationAssetData`의 `UI.FACILITY_UPGRADE.TIME`·`DISCOUNT`·`POTENTIAL`·`SLOTS`·`PREFERENCE`가 이 RUID를 가리킨다. 비용 타일은 새 이미지 없이 `UI.FACILITY_UPGRADE.MESO`(블루 소프트 icon-gold), `FACILITY_POINT`(시설 포인트 칩 아이콘), `EXPEDITION_LEVEL`(icon-expedition)과 기존 `UI.REWARD_ITEM.LOW_ORE`·`HIGH_ORE`·`RARE_RESOURCE`를 쓴다. 효과 아이콘은 40×40 Simple·비율 유지, 비용 아이콘은 slot-empty 틀(76×76) 안 56×56 Simple·PreserveSprite None(메이플 아이템 스프라이트 피벗 보존)이다. 그림을 바꿀 때는 같은 키의 RUID만 교체한다.

치료 즉시완료 S 비용 확인 팝업(2026-10-11, `FacilityDialog/CostConfirmPanel` 760×480)은 새 이미지 없이 기존 블루 소프트 파츠를 쓴다: 몸체 `panel-content`, 메소 행 `panel-row-safe`(=`UI.BLUE_PANEL_SAFE.ROW`, 600×64 Sliced), 행 아이콘 `UI.FACILITY_UPGRADE.MESO`(icon-gold 44×44 Simple·PreserveSprite None), [예] `button-accent-safe`, [아니오] `button-secondary-safe`, 닫기 `button-square`+`icon-close`. 저작은 `tools/msw/builders/lib/cost_confirm_panel_ui.cjs`(다른 화면도 쓰는 S 비용 확인 틀), 런타임 아이콘은 `PresentationAssetData`의 같은 키로 다시 칠한다.

오로라 날개 판매 보류(2026-10-06): `CASH_WING_AURORA`는 `enabled=false`로 카드·구매 확인 진입에서 제외하지만 `UI.SHOP.WING_AURORA_ANGEL`과 실제 착용 리소스는 보존한다.

공용 조사 보물상자: 리그 보상 상자(닫힘) `UI.LEAGUE_CHEST.CLOSED` `b6913d1e5a794c1baaa72bc6d58dd749`(400×368 캔버스, `Assets/UI/LeagueChest/manifest.json`)을 5개 테마에서 재사용합니다(2026-10-21, 이전 공식 나무 상자 `85c313c19a4e46d2995d0a4bdb95f580`에서 교체). `patch_manual_activity_landscapes.cjs`의 `patchSealedChestArtwork`가 manifest에서 RUID를 읽어 SealedChest/Artwork를 작성하며 전체 빌더도 같은 함수를 사용합니다. Simple·AspectOnly·RaycastTarget=false, 240×220.8, 하단 중앙 정렬입니다. 새 리소스 업로드는 없습니다.

### 본부 문의하기 아이콘 (2026-10-06)

만년필로 편지지에 글을 쓰는 문의 아이콘은 `Assets/UI/Support/contact-writing.png`와 같은 폴더의 `contact-writing.json`에 보관한다. 그룹 D3vBO 등록 RUID는 `6658594c498f4770ab58171772009d8f`다. `tools/msw/builders/lib/home_support_button.cjs`가 `SupportButton/ThemeIcon`에 적용하며 위쪽 챔피언십 버튼의 크기·가로 정렬을 참조한다. 기존 문의 버튼 UUID·문의 전송 경로·저장 데이터는 변경하지 않는다.


### 보급품 부족 경고 아이콘 (2026-10-07)

`Assets/UI/Exploration/supply-warning.png`는 ImageGen으로 새로 생성한 투명 배경의 노란 삼각형·검은 느낌표다. 그룹 `D3vBO`에 sprite/object로 등록했으며 RUID는 `1064c8e209184601affb9108e484b7d0`, 등록 정보는 같은 폴더의 `supply-warning.json`에 있다. `tools/msw/builders/lib/supply_warning_ui.cjs`가 식량 바 오른쪽 끝 안쪽의 `SupplyChip/SupplyWarning`(52×52, 2026-10-11 이전 `Icon/SupplyWarning`)과 툴팁 `SupplyChip/SupplyWarningTip`을 기본 숨김으로 생성한다. 런타임은 보급품 20 이하에서만 표시한다. Simple·AspectOnly·Bilinear·Clamp, 마우스 올림·탭으로 툴팁을 여는 `UITouchReceiveComponent`를 가진다.

최고 등급 드롭 빛 `UI.DROP_TOP_GRADE_GLOW`(2026-10-11)는 보스 승리 보상 Glow와 같은 부드러운 원형 빛 RUID `f784228cfe914c1d836a19bd25738655`를 재사용한다(`PresentationAssetData`·`PresentationAssetVariantData`, 둘 다 같은 RUID). `UIFloatingIconFxLogic.HighlightDrop`이 런타임에 노란색으로 칠하고 아이콘 크기의 `DropGlowScale`(2.4)배로 깐다. `.ui`에는 박지 않는다.


### 던전 시간 시계 (2026-10-07)

`Assets/UI/Exploration/dungeon-clock.png`는 ImageGen으로 생성한 투명 배경의 금빛 시계다. 그룹 D3vBO sprite/object RUID `903bc6ffc7b34ffc9182c3b2c9b4e99a`, 등록 정보는 `dungeon-clock.json`. `tools/msw/builders/lib/dungeon_clock_ui.cjs`가 `ClosureChip/Icon`(34×34)과 `PortStatusBadge/ClockIcon`(28×28)에 적용한다. Simple·AspectOnly·Bilinear·Clamp이며 입력을 받지 않는다. 포트 시계는 기본 숨김이고 실제 틱 카운트다운일 때만 켠다. 숫자와 서버 시간 계산은 유지하고 틱 글자만 생략한다.

2026-10-07 일반 대원 스킬 38개에 CAST/HIT/PROC 114행을 추가했다. 공식 원본 팩의 의미가 게임 효과와 맞는 Use/Hit 18개 음원을 상세 조회로 확인하고, 음원이 없거나 시각 원본이 다른 공격이면 기존 검증된 동일 공격·속성 음원을 명시 선택했다. 기존 668행의 값·키·정책은 보존했다. 추가 후 스킬 고유 음원은 186개다. API 유형·길이는 보관된 공식 응답으로 확인했다. owner3의 보관된 호스트 기록은 후보 출처 메타데이터를 읽기 전용으로 적용한 33개 회귀와 717회 디스패치이며, 합친 실제 체크아웃 메타데이터로 재검증해야 한다. Maker 실제 청취 검증은 수행하지 않았다.


재료·소모품의 투명 여백에 따른 표시 크기는 tools/msw/builders/generate_item_icon_fit.py로 ItemIconFitLogic.mlua에 생성한다. GrowthItemCatalogData의 재료/소모품에 연결된 ItemIcons manifest 원본을 알파 2 이상 경계로 측정하고, 중심 기준 최대 88%까지 작은 그림만 확대한다(최대 2.5배). PNG/RUID를 추가·교체했으면 이 생성기를 다시 실행한다. 원본 이미지와 운영 저장 ID/보유량은 변경하지 않는다.


차원결정 충전 상품 원화는 Assets/UI/Shop/CrystalPackages/manifest.json과 PNG 6종이 정본이며 그룹 D3vBO 등록본이다. 선택 경로는 SourceAssets/crystal/tier6_chest의 tier_1_a.png/tier_2_b.png/tier_3_a.png/tier_4_a.png/tier_5_a.png/tier_6_b.png이며, 적용 원본은 256×256 투명 PNG다. PresentationAssetData의 UI.SHOP.CRYSTAL_PACKAGE.* 키는 CHARGE 카드·확인창 전용이다. quantity 2/8/35/82/125/250의 그림은 천 위 두 개·그릇·두 개 주머니·네 개 주머니·흑요석 상자·앞쪽에 큰 결정이 쌓인 흑요석 상자로 대응한다. 보라빛 05 색감과 줄인 결정의 노란 테두리를 사용한다. 공용 dimension_crystal 및 기존 ShopProductData의 productId/worldProductId·수량·가격·영수증 키는 이 표시 교체에서 변경하지 않는다.

리그 상자 시안 5번 교체 검증(2026-10-12): Maker OPEN_LEAGUE_MATCH_SETTLEMENT 전환 완료 후 새 이미지 2종 로드, 3슬롯 닫힘/열림 RUID·계층 활성, 순차 개봉과 중앙 이동·보상 표시를 확인했다(CHEST5_CLOSED_PASS / CHEST5_OPEN_PASS / CHEST5_SEQUENCE_PASS). build Error 0 / Warning 0. 표시 사본만 사용했으며 지급·ACK·저장 명령은 실행하지 않았다. 최초 probe JSONEncode 타입 오류는 JSON 문자열 입력으로 보정했고 정상 진입 이후 오류는 없었다. 기존 STARTUP_SMOKE_WARN은 별도다. 선별 원본 로그와 교체 전 이미지는 시스템 임시 폴더 de-chest5-bHeHqZ에 보관한다.

### 사운드 시연 음량 저장

`SoundVolumeData.csv`는 RUID별 `volumePercent`를 저장하며 누락값은 50이다. 50%는 기존 음량 그대로, 51%는 1.02배, 0%는 음소거이며 같은 RUID는 조절값을 공유한다. 기존 cue/track 기준 음량과 개인 master/bgm/sfx는 유지하고 `volumePercent / 50`을 추가로 곱한 뒤 최종 출력을 0~1로 제한한다. `StartSoundSimulator.cmd` 또는 기존 아트 저장 도구 실행 → Maker 사운드 시연 → 음량 조절 → **음량 저장** 순서로 사용한다. 저장 연결 실패 시 도구를 실행한 뒤 **저장 연결**을 누른다. `SoundVolumeData.csv`와 `.userdataset`을 함께 배포하며 기존 `AudioCueData.volumeScale`·`BGMTrackData.volume`은 50% 기준값이다. 저장 전 변경은 시연에만 적용되고 성공 ACK 뒤 현재 게임·다음 실행에 적용된다. 기존 개인 음량이나 계정 DB는 바뀌지 않는다.

검증: Maker에서 사운드 1,158개(고유 RUID 533개)의 기본 조절값 50%, 클릭음 50→51% 출력 0.300→0.306, 공유 음원 3개 항목 동시 반영, BGM·스킬·몬스터 재실행 후 저장 음량 로드, 슬라이더 음소거·50% 복원 및 저장값 라벨 일치를 확인했다. 검증 후 전 항목은 50%이며 계정 음량은 유지했다. 관련 호스트 검사 54건 통과; 전체 구조 검사는 사운드와 무관한 탐험 스크립트 4개의 역할 등록 누락으로 별도 실패했다.

이벤트 일러스트 표시(2026-10-14): `ManualExplorationEventPresentationSupportLogic.ApplyIllustration`은 기존/기본 그림을 숨기고 비운 뒤 해당 RUID의 선로딩 성공 후 표시한다. 이벤트 변경·제단·Play 종료는 이전 로딩 요청을 무효화하며, 같은 이벤트의 선택→결과 전환에서는 준비된 그림을 재사용한다. 로딩 실패 시 이전 그림을 다시 보여 주지 않는다.

스킬석 드롭 합성(2026-10-15): `UIFloatingIconFxLogic.PlayDrop`의 이동용 바깥 복제본과 `HighlightDrop`의 광채는 `SpawnByEntity(..., includeChild=false)`로 만든다. 스킬 이미지와 흰 바탕은 회전하는 `Visual/SkillStoneSkillIcon` 아래 한 벌만 복제하여 낙하·회수·제거가 돌과 같은 계층을 따른다. 아이템·스킬 ID 및 지급 데이터는 변경하지 않는다.
