# 게임 데이터 편집 시작점

라이브 카탈로그 읽기: `GameDataRepositoryLogic`은 `_DataService`의 현재 정본 표만 전달한다. RLS 전체 사본·last-good 전환·동기 revision·기준 카탈로그 fallback은 사용하지 않는다. typed/교차 참조 오류는 기능별 차단과 CATALOG_INVALID 경보로 처리하며 계정 원문·보상·영수증을 추정해 고치지 않는다. 저장 문자열 해석용 동결 codec ID·별칭 reader는 별도로 유지한다. 공개/서버 전용 구분은 원본 UserDataSet 메타데이터와 네이티브 DataService가 소유한다.

`ProjectReadinessLogic.IsReady`는 전체 출시 검사의 상태이고 `BootstrapReady`는 저장에 필수인3개 계약의 준비 상태다. `CatalogFeatureAvailabilityLogic`은 RPC의 실제 소유 기능과 혼합 bridge 예외를 구분해 관련 기능을 차단한다. 시장/상점 설정 오류가 정상 탐험·튜토리얼의 전역 로그인 거절 사유가 되어서는 안 된다. 잘못된 CSV를 계정별로 반복 파싱하거나 접속 재시도로 해결하지 않는다. 기능 의존성이 증명되지 않은 요청은 안전하게 제한하고 계정 원문을 유지한다.

CSV/메타데이터 수정 후 `node tools/msw/check_catalog_inputs.cjs --check`로 구문·선언·행수·PK·native 이름을 검사한다. `DataSetManifestData` 자기 선언은 MINIMUM이며 `minRows`를 현재 선언 행수로 함께 갱신한다. `python tools/msw/tests/storage/catalog_set_resilience_regression.py`는 실제 typed 카탈로그와 교차 참조를 검사하고, B3는 출시 기준 대비 ID 삭제·한도 축소·alias/schema 변경도 확인한다. 표를 복제하는 생성 단계는 없다. LocaleDataSet은 네이티브 LocalizationService가 소유한다. Maker 등록·실제 시작 시간·메모리 및 계정 호환성은 통합 후 별도로 검증한다.

`PersistenceCodecAliasData`의 기존 `(codecId, fingerprint)`는 출시된 저장 사전이다. 기존 codec의 행을 추가·삭제·재정렬해도 reader/writer는 `PersistenceCodecAliasCatalogLogic`의 출시 사전을 사용한다. 새 사전은 새 codec ID와 reader 호환 검증을 먼저 추가해야 한다. 새 정책 한도 감소 검사는 `RESILIENCE_SHADOW_ENABLED`에서 관측하고 `RESILIENCE_ENFORCE_ENABLED`에서 후보를 거부한다. 기존 경제 안전 검사와 원문 보호는 shadow 대상이 아니다.

시작 대원(2026-10-19): `CharacterTemplateData.csv`와 `CharacterGenerationRuleData.STARTER_BASE_ABILITY`는 기존 42 프리셋을 유지한다. 힘/민첩/지능/체력/감각/행운 순서로 전위 10/5/4/10/7/6, 정찰 5/10/4/6/11/6, 마법 4/5/11/6/9/7이다. `StarterAppearanceData.csv`는 신규 계정의 최초 3명에게만 적용한다. 기존 계정의 외형·스탯·성장분을 보정하거나 없는 대원을 다시 지급하지 않는다. 스카우트의 `SCOUT_*` 무작위 생성 규칙은 유지한다.

레벨업 스킬(2026-10-13): 무작위 몬스터 스킬 습득은 제거했다. 신규 레벨업은 교관 전승 판정만으로 스킬 습득 UI를 연다. `LevelGrowthData.generalSkillChance`, `SkillGradeRollData`, `SkillSystemRuleData`의 `OFFER_CANDIDATE_COUNT`·`FAIL_STREAK_*`·`FIRST_SKILL_GUARANTEE_*`·일반 추첨 seed 설정은 구형 데이터/도구 호환용으로 남으며 신규 레벨업에 적용되지 않는다. 값을 바꿔도 몬스터 스킬 레벨업 습득이 재활성화되지 않는다. 전승 확률·보조제·교관 스탯 보너스·승급 고유스킬은 유지한다. 이미 저장된 일반 후보·미결 전승·장착 스킬·숙련도·영수증은 보존한다.

무작위 레벨업 스킬에 의존하던 `BalanceTargetData`의 `FIRST_GENERAL_SKILL_LEVEL`·`LIFETIME_GENERAL_SKILL_OFFERS`는 기존 ID·범위를 보존하고 `hardGate=false`, `adjustmentPriority=RETIRED_RANDOM_LEVELUP_SKILL`로 퇴역 처리한다. 현재 합격 기준이나 튜닝 목표로 사용하지 않는다.

아이템의 descriptionKey 소개는 용도만 간결하게 적습니다. 비용·보호·적용 절차는 사용 화면에서 안내합니다. 정제석 비용은 Locale 설명에 숫자를 고정하지 않고 skillRules의 refineGoldCost/protectedRefineGoldCost를 표시하며, 각성석 사용 제한은 awakeningRules.potentialMin(포함)·potentialCap(미만)으로 선택창과 확인창을 구성합니다. 영웅은 80 미만, 전설은 80~89, 궁극은 90~99에만 사용할 수 있으며 맞는 등급이 없을 때 상위 돌을 대신 선택하지 않습니다. 원본은 SkillGradeEconomyData의 awakeningPotentialMin/Cap이며 기존 아이템 ID·요청 grade 키는 유지합니다. 각성은 잠재력과 기본 스탯 하나/어빌을 각각 1 올립니다. 각성 전용 확률표를 중복 저작하지 않고 GrowthPolicyData·SkillSystemRuleData의 기존 주력/보조/기본 가중치와 GrowthGradeData.instructorBonusPercent의 기대 증가량을 재사용합니다. 가상 계산에는 능력치 상한을 적용하지 않고 실제 25인 스탯만 제외합니다. 연출은 기존 레벨업 패널/그래프를 재사용하며 ui.character.growth.awakening_title/gain을 표시합니다. MonsterSkillData의 설명 수치는 숙련도 Lv.1 원본으로 유지합니다. 서버가 SkillMasteryRuleData와 전투 공용 스케일러로 Lv.10 미리보기를 계산하여 탐험 선택 응답의 monsterSkillMasteryPreviews로 전달하고, 던전 미리보기 스킬·스킬석은 이 성장 수치와 ui.monster_info.mastery_reference의 Lv.10 기준을 표시합니다. 숙련도와 무관한 제어 시간·상한·범위는 바꾸지 않습니다.

MonsterSkillData의 previewOmitPattern·previewCooldownPattern·previewCooldownFormat은 generate_monster_skills.cjs가 생성하는 표시용 원문 가공 규칙입니다. 설명 문구를 다듬을 때도 `%` 수치와 `재사용 N초` 형식은 보존합니다. `description`·`displayName`은 `master/monster_skills.json`과 해당 원본(`monster_skill_balance_v2.json`·`boss_skills.json`)을 함께 수정하고 생성기로 반영합니다. 표시용 `synergy`는 `S01 / ` 같은 내부 번호 없이 조합 이름만 저장합니다. 한국어 매칭 패턴은 여기에서 읽으며 서버 스케일러의 수치·원본 Lv.1 설명은 유지합니다. 표시 쿨타임은 LocaleAdventureData의 ui.monster_info.cooldown으로 지역화하여 숙련도 Lv.10 값만 별도 줄에 표시합니다. ui.skillstone.*는 LocaleCharacterData, league_tier_short.*는 LocaleHeadquartersData, ui.warehouse.*는 LocaleAdventureData에 둡니다.

공개 UserDataSet은 `ContentProto.Json.serveronly=false`와 상위 `UseService=0`, `UsePublish=1`을 함께 유지합니다. 2026-10-03 출시 로그에서 마크·돌연변이 공개 데이터 누락을 확인했고, 정상 공개 엔트리/공식 템플릿과 달랐던 8개 엔트리(CombatSpatialRuleData, ItemUseData, LeagueEmblemData, MutationDifficultyOptionData, MutationRotationData, MutationRuleData, SkillGradeEconomyData, SkillSlotUnlockData)의 `UseService`를 0으로 맞췄습니다. `dataset_generation_regression.cjs`가 공개 엔트리의 메타데이터 일치를 검사합니다. 배포 누락 해소는 Maker 반영·재게시 후 출시 로그로 확인해야 합니다.

`schemas/skill_effect_contract.json.unique`에는 behaviorKey별 고유 효과의 필수 필드·수치 범위·정수 조건 및 조건부 `constraints`를 둡니다. 수확 요구량≤중첩 상한 등은 `activationModes`와 실제 활성 플래그에 맞춰 검사하며, PASSIVE 단계의 미발동 수치는 정상으로 유지합니다. 전체 정의 검증은 `UniqueDefinitionError`/`validateUniqueParameters(..., activationMode)`를 사용하고 `UniqueError`는 호환용 필드 검증입니다. 실행 모듈에는 `ctx.state`/`event.state`를 전달하며 `unit.evolution`/`resolvingSkill`을 임시 교체하지 않습니다. 같은 behaviorKey를 재사용하는 새 스킬은 그 계약과 초기화/피격/사망/DOT/장판 등록을 함께 재사용합니다. 새 동작을 추가할 때는 계약과 `UniqueSkillLifecycleLogic.GetHandlers` 및 필요한 실행 단계 등록을 함께 추가합니다. `generate_skill_effect_schema.cjs --check`는 투영 최신성과 실제 고유스킬 50행을 검증합니다. 런타임 실패는 데이터셋·행·스킬 ID 및 `parameters.radius: RANGE` 같은 정확한 경로·이유를 남깁니다. 냉기 해제는 `CombatStatusLogic.RemoveOwnedInstance`를 사용하며 시전자 ID만으로 기절을 제거하지 않습니다.

효과 필드 계약은 `schemas/skill_effect_contract.json` 한 곳에서 수정합니다. `node tools/msw/builders/generate_skill_effect_schema.cjs --publish`로 게임용 `SkillEffectSchemaLogic.mlua`를 생성하고 기본 실행 또는 `--check`로 원본과 투영의 일치를 검사합니다. 생성된 mLua의 테이블을 직접 수정하지 않습니다. 생성기의 `validateContractSchema`가 계약 자체의 타입·유한 범위·정수 가능 범위·필드/조건/비교 참조·필수/허용 목록·종류/패시브 식별자와 오타 키워드를 먼저 검사합니다. 검증 실패는 투영을 쓰기 전에 중단합니다. activationModes는 고유 정의에서만 사용하며 조건·비교 필드는 선언된 숫자 필드를 가리켜야 합니다. STAT의 스탯 이름·bp·sec, DOT의 피해·기간, ARM/MARK/STACK의 종류별 필수·허용 값과 PULSE의 중첩 actions는 제작/런타임에서 같은 규칙으로 검사합니다. 예를 들어 HIT_BLOCK의 damageBp처럼 실행에서 쓰지 않는 종류별 필드는 거절합니다. `mlua_registry.cjs`는 토큰/테이블 구조로 등록을 읽어 따옴표 키·메서드 참조·콜백 인자 변경·리터럴 항목 추가를 허용하며 중복 키/계산된 동적 등록 키를 거절합니다. 스탯/쿨타임의 음수 보정은 허용하지만 음수 피해·기간, 잘못된 타입·열거·정수 개수·오타 필드는 거절합니다. 공용 실행기에 없는 새 연산을 추가할 때는 실행 등록과 이 계약을 함께 추가합니다. 고유스킬 동작의 재사용은 `GetCastSelectors`·`GetCastHandlers`·`GetBasicHandlers`·`GetScheduleHandlers`에 등록된 behaviorKey를 사용합니다.

스킬 효과 등록·수명 계약: 새 스킬은 기존 공통 연산을 조합해 정의합니다. 새 연산이 필요하면 `MonsterSkillV2EffectLogic.GetHandlers`에 실행 함수를 등록하고 기존 예약용 내부 연산을 직접 데이터에 넣지 않습니다. 생성기의 `skill_effect_contract.cjs`와 런타임 Catalog는 같은 실행 등록을 검사합니다. 대표 스킬은 원본·밸런스 기획·실행 등록의 식별자 일치로 검사하며 106개라는 개수 상한을 쓰지 않습니다. 일반 상태·스탯 보정·강화/표식의 수명은 `CombatStatusLogic`, 의미·방향은 `CombatStatusSemanticsLogic`을 재사용합니다. 고유스킬은 상태 연결/공격/예약 모듈을 통해 같은 관리자에 연결하고 별도의 해제·연장·행동 제한 판정을 추가하지 않습니다. 변경 후 `shared_skill_architecture_regression.py`·`skill_synergy_contract_regression.py`·`mlua_registry.test.cjs`와 생성기 검증을 함께 실행합니다. 관계 회귀 입력은 `unique_effect_validation_cases.json`, Maker 재사용 입력은 `skill_contract_relations_server.lua`·`skill_execution_context_server.lua`·`skill_offense_snapshot_server.lua`·`skill_origin_metadata_server.lua`·`skill_deferred_context_server.lua`·`skill_projectile_action_server.lua`·`skill_queue_failure_server.lua`입니다. `skill_effect_schema_contract.test.cjs`는 스키마 자체 오타/참조 회귀입니다. 예약 피해의 원본 스킬·행동 ID·선택 공격 수치는 `CaptureDeferredMetadata`로 기록하고 `BuildDeferredContext`로 복원합니다. 고유 모듈은 `CaptureDeferred`/`ForDeferred` 포트를 사용하며 몬스터 예약 큐도 같은 함수를 사용합니다. 새로운 주기 피해가 태그나 연출 ID를 직접 조립하지 않도록 합니다. 공격 수치는 `offenseSnapshot`으로 전달하고 시전자 수치를 임시 교체하지 않습니다. 몬스터 예약 피해는 기존 실시간 공격 수치를 유지하고 고유 효과는 기존 효과별 저장 범위를 유지합니다. 패시브 메타데이터는 발동한 패시브/강화의 스킬 정의를 사용합니다. 피해 계산 투영에 HP·ID·좌표 등 상태 필드를 추가하지 않습니다. 공격 수치 필드를 추가할 때는 `CombatDamageCalculationLogic.OffenseFields` 한 곳을 수정하면 저장(`CaptureOffense`)·적용(`BuildOffenseInput`) 양쪽에 반영됩니다. 행동·예약·주기 효과는 `CaptureSkillMetadata`로 원본 스킬의 ID·태그를 복사해 유지하고, 파생 피해는 `originSkill`의 태그로 성격 보정을 판정합니다. 원본 태그 없는 예약 행에 현재 행동의 태그를 대신 넣지 않습니다. 투사체 스킬 행동과 착탄 효과는 발사 시 복사하고 착탄 효과의 `actionSkill`을 전달합니다. 행동 판정은 `GetActionSkill`을 사용하고 현재 `resolvingSkill`을 교체하지 않습니다. `BindActionEffect`가 중첩 효과에도 원본 행동과 착탄 표시를 이어줍니다. 메타데이터 없는 기존 투사체는 빈 행동을 사용합니다. 반사의 평타 강화 검증 입력에도 실제 발사 스킬을 넣어야 합니다. 실패 투사체는 착탄 시작 전에 소비되며 오류 기록·전파 후 재시도하지 않습니다. 고유 이벤트/몬스터 예약 작업/고유 지속 장판은 공통 `RunQueuedItem`을 사용합니다. 오류 시 미시도 꼬리와 미래/새 자식 작업을 유지하며 실패한 일회성 항목은 소비합니다. 지속 장판은 피해 전에 다음 틱을 진행하여 실패 틱을 재시도하지 않고 남은 수명만 유지합니다. 구형 고유 피해도 `actionSkill`로 자체 행동을 전달합니다. 화상 전파는 기존 화상의 태그를 넘깁니다. 태그 회귀는 항상 false인 대체 함수가 아닌 실제 `SkillDefinitionCatalogLogic.HasNormalizedTag`를 실행합니다.

투사체·장판 계약: `monster_skill_v2_rules.cjs`의 매혹의 유도탄 규칙에 `homing:true`를 두며 원래 대상의 생존/이동을 따른다. 일반 탄의 착탄 칸 규칙은 보존한다. `launchOrigin`은 발사 시점 경로·거리, `areaKey`는 장판 보정의 정확한 소유권이다. 반사 미리보기는 실제 피해 보정을 공유하되 방어/강화 횟수를 소모하지 않는다. 격리는 외부 공격의 부가 디버프·온힛을 차단하고 기존 비치유 아군 보정은 유지한다. `POISON` DOT 태그는 독 종류로 묶는다. 생성 후 이동 대상·이동 시전자·겹친 장판·반사·격리 회귀도 실행한다.

전승·다중 시전자 검증: 공명은 궁극(`ULTIMATE` 등급, 2026-10-04부터 등급 기준)을 제외하고 5단계 재연은 전승 강화와 당시 약화·스킬 피해 보정을 보존합니다. 아군 피해 낙인의 수혜는 같은 원정대만 허용하며 반사는 스킬 피해 증가로 상한을 넘지 않습니다. 고유 디버프 집계는 중독·냉기 적용과 독 수확·중력장 생성 직후에도 갱신합니다. 바위에는 대상의 고유 상태를 상속하지 않습니다. `skill_synergy_contract_regression.py`는 이 전승·원정대·반사·적용 시점 조합도 검사합니다.

기본 재화의 표시명은 한국어 `메소`·영어 `Meso`다. 저장 ID `gold`·원장의 `GOLD`와 Resources.gold는 유지하고, 임무/업적 보상의 기존 `ui.p2.objectives.gold` 키도 값만 통일한다. `GrowthItemCatalogData`의 `gold` EXACT 행은 본부 상단 메소 아이콘을 사용하고 `storageCategory=NONE`으로 창고 재료에 추가하지 않는다. `quantitySource=WALLET`은 기존 표시 카탈로그의 허용 값이며 원장의 GOLD 저장 검증에서 제외되고, 실제 메소는 계속 Resources.gold 스칼라를 읽는다. 원정대 토큰 EXACT 행은 상점 상단의 기존 토큰 아이콘을 공유한다.

강화·흡수 실행 계약: `THIRD_BASIC`은 스킬별 항목을 갱신하므로 샤크와 옥토퍼스가 서로 덮어쓰지 않습니다. 같은 주 타격은 한 번만 횟수에 반영하고 부분 온힛 효율은 누적합니다. 철갑 뮤테는 실제로 막은 정수 피해량만 저장하며, 골렘의 시작 보호막은 명시적 파괴에도 즉시 한 번 반격하고 자연 만료에는 반격하지 않습니다.

시너지 실행 계약: 라이브 초→틱 환산은 `STEP_MS=50`이다. 부분 온힛 효율은 몬스터 패시브·고유스킬의 정수형 발동에 공통 누적하며 파생 피해로 재귀 발동하지 않는다. `monster_skill_v2_rules.cjs`의 `STAT.linkedDot=true`는 같은 시전의 DOT에 수명을 연결한다. 불타는엄니의 치유 감소는 화상 연장·만료·해제에 함께 따라간다. 디버프 종류에는 중력장 둔화·취약 및 중독의 피해량 감소·치유 감소도 포함한다. 약화는 계수·고정·스탯 추가 피해에 모두 적용하고 공명 5단계는 강화 위력을 재연한다. 생성 후 `skill_synergy_contract_regression.py`로 수명·온힛·타이밍 조합도 검사한다.

스킬 설명·실행 계약: `UniqueSkillEvolutionData.csv`의 쇠약독 3~5단계는 중첩당 **주는 피해량** 감소로 표시합니다. `master/monster_skill_balance_v2.json`의 설명과 `monster_skill_v2_rules.cjs`의 실행 수치로 `MonsterSkillData.csv`를 생성합니다. 암흑충각·멧돼지박치기는 1칸 밀치기, 암석결계봉쇄는 1칸 밀친 원래 칸에 최대 HP 10% 바위 0.5초 생성입니다. V2 DOT의 `debuffKind`는 화상 `BURN`·출혈 `BLEED`·기타 `DOT`를 구분하며 독을 화상/출혈 연장 대상으로 취급하지 않습니다. 해제는 기존 상태 순서를 유지하면서 V2 DOT 표식도 단일 후보로 포함합니다. 시간 연장은 최초 적용·종료 시각의 120%를 상한으로 사용합니다. 생성 후 `node tools/msw/builders/generate_monster_skills.cjs --check`와 스킬 설명 계약 회귀를 실행합니다.

미사용 재료 `MAT_HIDDEN_SEAL_FRAGMENT`·`MAT_SLIME_GEL`은 폐지했다. 히든 보스의 `seal_fragment` 드롭 행은 삭제하고, 성공 정산의 기본 아이템은 비워 둔다. 기존 보유분은 `retiredUnusedMaterials`, 탐험 가방 원본은 `retiredUnusedMaterialRows`로 보관하며 신규·구형 보상 지급에서도 다시 추가하지 않는다. 원본 ID는 저장 호환을 위해 LEGACY로만 유지한다.

스킬 파편은 폐지했다. `SkillGradeEconomyData`의 `fragmentId`는 호환 열 이름을 유지하되 `mastery_stone`으로 지정하고 `dismantleYield`는 일반/희귀/영웅/전설/궁극 1/2/4/8/16, `exchangeCost`는 모두 0이다. 스킬 거부·중복 스킬석에 같은 보상을 적용한다. `SkillProjectionDomainLogic.ConvertLegacyFragments`는 구형 파편을 하급/중급/상급당 숙련의 돌 2/4/8개로 변환하고 원본을 `legacySkillFragments`에 보관한다. 기존 교환 RPC는 `SKILL_FRAGMENT_RETIRED`로 거절하며 파편 아이템은 카탈로그에서 숨긴다.

현행 지급 함수는 `SkillProjectionDomainLogic.GetMasteryStoneYield`다. `fragmentId`·`exchangeCost`·`exchangeSkillId`는 호환 열이므로 파편 교환을 되살리는 값으로 편집하지 않는다. 클라이언트의 `fragmentExchangeRules`는 항상 빈 배열이며 교환 UI는 제거했다. 비활성 파편 행과 locale 키는 기존 ID 조회용으로 보존하고, 설명은 폐지 및 숙련의 돌 자동 변환만 안내한다. `tools/msw/translations`의 대응 입력·출력도 같은 문구를 사용한다.

마법각인 부여 주문서는 `engraving_scroll_chaos`(혼돈의 마법각인 주문서) 하나로 통일한다. `MonsterDropData.csv`의 기존 지정형·혼돈 드롭 판정은 확률과 수량을 유지하고 둘 다 혼돈 주문서를 지급한다. `sync_magic_engraving_distribution.cjs`도 같은 규칙을 생성한다. 구형 주문서는 `GrowthItemCatalogData`·`ItemUseData`에서 비활성화하고 `ResourceLedgerData`의 LEGACY 항목으로 남긴다. 기존 보유분과 탐험 가방은 수량 1:1로 합치며, 과거 우편·결산 지급도 혼돈으로 수령한다. 마법각인 정련석과 각인 옵션 풀은 유지한다.

### 무기 기본 옵션 계약 (2026-09-30)

무기 기본 옵션은 물리 또는 마법 공격력, 공격 간격, 최종 공격 사거리(칸), 치명타 확률, 공격 속성·비중만 사용합니다. 공격 방식과 물리/마법 구분은 무기 정보로 표시합니다. 출시·시작·호환 무기 50종 모두 `optionsJson=[]`이며, 6종 기본 스탯·방어·저항·회복·스킬 보정·탐험 유틸을 무기 고정 옵션에 넣지 않습니다. 각인 3칸은 별도이며 기존 무기 각인 풀과 효과를 유지합니다.

카탈로그 로더는 무기에 고정 옵션이 있으면 로드를 거부한다. 생성 경로에서도 무기 고정 옵션을 적용하지 않는다. 기존 보유 무기·방어구·장신구의 기본 보너스는 `ProjectCurrentItem`이 현재 정본으로 교체하고 각인·잠금·귀속·장착 및 시작 장비의 역할/스킬 메타데이터를 보존한다. `ExpeditionMaintenanceRosterPolicyLogic.WeaponStatLines`는 창고와 장비 선택 상세에 최종 사거리 한 줄과 무속성을 포함한 기본 정보만 제공한다. `rangeMilli` 등 월드 단위 호환 필드는 사용자 능력치로 노출하지 않는다.

이번 변경은 호환 무기 20종의 고정 옵션 27개를 제거한 것이다. 공격력·공격 간격·치명타·속성·사거리 값과 공개 레벨 점수는 유지한다. 아래 9월 27일 편차 수치는 당시 자료이며 이 변경 이후의 재밸런싱 검증 결과가 아니다.

### 아이템 총가치·스킬 실측 수치 보정 (2026-09-27, 진행 중)

장비 직접 편집 정본은 `EquipmentCatalogData.csv`다. **2026-10-02 현재 장비 평가는 수치 가치 70%·전투 기여도 30%**이며, 승인한 28종을 반영하고 이전 슬롯·레벨 목표·참조 전투를 고정해 재측정한다. 사거리·공격 간격·치명타·속성·레벨·ID·별칭·드롭은 보존한다. 범용 유틸·6종 스탯의 탐험 효과·테마 전용 활성 유틸/2는 수치 평가에 포함한다. 추 귀고리는 시작/최대 보급 +4, 옐로우 스퀘어는 힘 +1·채광 +4%다. 현재 승인안·영수증·결과는 `SimulationReports/equipment-current-audit/`를 따른다. 이전 `equipment_value_rebalance`의 수학 예산 단독 fitting이나 과거 `master/equipment.json`으로 새 CSV를 덮어쓰지 않는다. 스킬 단독70%·시너지30% 평가는 별도이며 내부 수학값·승점 pp·프론트 점수를 같은 값으로 취급하지 않는다.

보유 장비의 기본 효과는 `EquipmentCatalogLogic.ProjectCurrentItem`이 현재 정본으로 읽기 전용 투영한다. 저장된 예전 기본 `bonuses`/`powerScore`를 정본으로 삼지 않으며 각인·잠금·장착 식별자는 보존한다. 탐험 장신구는 탐험 효과의 추정 가치를 먼저 차감한 잔여 예산에만 `MAX_HP_FLAT`을 추가할 수 있다. 모든 탐험 장신구에 HP를 일괄 추가하거나 VIT로 탐험 효과까지 중복 강화하지 않는다.

**공개 표시 기준(2026-09-27 발행표 보존):** `SkillPowerScoreData.EQUIPMENT_<SLOT>_LEVEL`의 1~10행이 표시 정본이며 `EquipmentCatalogData.powerScore`·`EquipmentData.power`는 호환 캐시다. 같은 슬롯·레벨은 같은 점수를 더하고 슬롯별 기존 절대 차이를 유지한다. 2026-10-02 장비 수치 28종 변경은 이 점수표를 다시 발행하지 않았으므로 현재 70:30 실측 평균으로 교정된 값이라고 해석하지 않는다. 당시 72종 수학 검증과 최대 편차 약8.10%는 이전 기준의 이력이다. 추 귀고리는 현재 전투 HP 없이 보급 +4이며 장신구 Lv1 표시 점수 8을 유지한다. 개별 평가값을 노출하지 않으며 실제 부상과 내부 매칭 처리는 유지한다. 스킬 표시·성장 검증도 별도다.

내부 예산은 `전투 + 범용 유틸 + 적용테마 전용 유틸/2`로 계산하여 같은예약에 전용유틸2배를 허용한다. 빈도20% 할인은 더 이상 중복 적용하지 않는다. 이번에는테마6종 효과만 조정했고 나머지는 보존했다. 등반 부적은VIT를제거하고협곡이동보급−1·HP11로,불씨/서리부적은HP11로반영했다. 광부의부적채광1.54%·행운길의관HP7은유지했다. 최신 근거는 `SimulationReports/item-skill-balance-20260927/theme-display-round-06/`이며,이전5차표시/빈도정책은이력이다.

슬롯 스킬 실제 부분 반영은 `master/monster_skills.json`의 버섯 드롭킥 `coefficientBp` 11000→13243, 쇠약 포자 9500→6251이다. Lv1 설명을 같이 수정하고 공식 `generate_monster_skills.cjs --publish`로 `MonsterSkillData.csv`를 생성했다. 이어서 생성기 `--check`와 master manifest hash `--check`가 통과했다. 두 스킬을 공유하는 몬스터의 하급 전투 영향도 별도 측정했으며, 난이도 불변 또는 전체 성장률 달성으로 해석하지 않는다.

8차추가반영: `mon_fire_pyrope`의healBp5000/thresholdBp5500, `invader_g4_scout`의healBp3500/shieldBp1800/thresholdBp5000, `mon_thanatos`의coefficientBp20000, `invader_g4_elite`13000, `invader_g4_raider`/`mon_cyti`19000, `mon_blue_centaur`12000. 전체ID는`skill_monster_`접두사다.7종의설명과정본을같이바꾸고공식생성·master해시를갱신했다. 생성물만따로편집하지않는다. 두회복패시브의전투당1회/숙련도회복50%·보호막30%상한은유지한다. 전설평균과편차는개선됐으나전체스킬1.5배및프론트평균교정은미완료다. 공유몬스터의난도상승·포화표본·시너지미재현은 `SimulationReports/item-skill-balance-20260927/skill-grade-round-08/REPORT_KO.md`에분리해기록했다.

몬스터 패시브 선택 필드 `storeRateBp`/`storeCapBp`(미작성 기본값 2000/6000), `curseBp`/`curseSec`(1500/3초), `chaseSec`(3초)는 실제 효과에 연결되어 있다. 기존 상한을 유지하고 `parameters`와 Lv1 설명을 함께 바꾼다. `LOW_SLOW_RESIST`는 `thresholdBp`를 사용한다. 누적 고유 단계는 해당 행 한 번만 적용하며 하위 단계 효과를 추가 실행하지 않는다. 호스트 검증과 실제 Maker 검증은 별도로 기록한다.

### 문의 접수 (2026-09-20)

문의 문구는 `LocaleCoreExperienceData.csv`의 `ui.support.*`(발생 시점: `incident_label`, `incident_hint`(예시·정확도·생략 안내 통합), `incident_guide`(현재 숨김), `incident_empty`), RPC 호출 제한은 `RequestRateLimitData.csv`의 `RequestSubmitSupportInquiry/RequestListSupportInquiries/RequestReadSupportInquiry`, SUBMIT의 초당 2회/버스트 4회는 분할 전송용이며 새 문의 접수는 서버에서 30초 간격·계정당 일일 10건으로 제한한다. 전환은 `UITransitionRouteData.csv`의 `OPEN_SUPPORT/OPEN_SUPPORT_INBOX`에서 관리한다. 30일 보관·현재 접속 2시간/500묶음·통합 동의 후 보유 진단 전체 자동 분할 첨부(최대 420,000바이트)·기본 동의 해제·문의 담당자의 조회 역할을 바꿀 때는 `Docs/Operations/Support_Inquiries.md`와 UI 안내를 함께 변경한다.

### 운영 계정 조회 (2026-09-20)

운영 계정 조회 화면은 `patch_operations_admin_ui.cjs`가 한글 본문으로 작성한다. `accountinspect` 명령과 `ui.p2.admin2.*` 문구는 구 컨트롤·진단용으로만 남는다. 필수 권한은 `ACCOUNT_READ`, `isMutation=false`이며 ProfileCode와 선택적 구매 ID(최대 인자 2개)를 받는다. 구매 ID는 기존 영구 지급 영수증 한 건의 조회에만 쓴다. 조회에 지급/정산/계정 저장 동작을 추가하지 않는다. 조회 안내와 감사 저장 계약은 `Docs/Operations/Account_Inspection.md`에 있다.

### 폐지된 치료제 (2026-09-20)

`minor_remedy`·`major_remedy`는 신규 지급·판매·창고 표시·사용을 폐지했다. `ShopProductData`, `EntitlementProductData`, `GrowthItemCatalogData` 행은 비활성이고 퀘스트 보상에서도 제거했다. `ResourceLedgerData`의 두 ID는 구 저장 지갑·미수령 보상 호환용 `LEGACY` 항목으로만 유지하며 초기 지급·Maker 최소 지급·치료 효과는 없다. 기존 수량을 임의로 삭제하거나 ID를 재사용하지 않는다. 치료는 경상 귀환 회복 및 중상 치료소(무료 시간 치료 / 메소 즉시완료)를 사용한다.

몬스터 스킬 실행 형식 통합과 V1 중계 API 제거는 저장 데이터 이관이 아닙니다. `MonsterSkillExecutionPolicyLogic`이 구형 `parameters`와 V2 정의를 전투용 사본의 공통 실행 규칙으로 컴파일합니다. 189종의 기존 ID·`skill_stone.<ID>`·숙련도와 원본 CSV/JSON을 유지합니다. V1 클래스의 실행 코드는 없어도 구형 정의·동결 modifier 입력의 읽기 호환 처리는 유지합니다. 구형 정의를 정리한다는 이유로 보유 ID나 창고 키를 바꾸거나 신규 획득을 막지 마세요. 새 수치는 기존 정본/생성기 경로를 사용하며 실행 컴파일용 내부 연산을 CSV에 직접 작성하지 않습니다.

일반 슬롯용 몬스터 스킬 정본은 `master/monster_skills.json`이다. 이 파일은 `master/manifest.json`에 `generator-input`으로 등록되어 있으며, 전용 JSON Schema와 SHA-256도 감사 대상이다. 현재 제품 행 수는 189(대표 144 + 히든·차원 보스 전용 45)이지만 그 숫자는 상한이 아니다. 수정 후 `node tools/msw/builders/generate_monster_skills.cjs --check`로 `MonsterSkillData.csv`와 manifest 기대 수의 일치를 확인하고, 반영은 `--publish`다. 두 산출물은 완성 후 공통 staging/복원 경로로 함께 반영하며, 인수 없는 실행은 쓰지 않는다. `MonsterDropData.csv`는 직접 작성 정본이며 이 생성기는 읽고 스킬북 연결만 검사한다. `parameters`와 Lv1 설명을 함께 수정한다. 연출 변경은 `Docs/plan/Monster_Skill_Active_RUID_Mapping.json`의 원본 animationclip 메타데이터도 갱신해야 하며, 생성기는 정지 이미지·RUID 중복·동일 프레임 집합과 매핑 불일치를 거부한다. `acquisitionEnabled=false`는 신규 후보에서만 빠지고 보유 정의에서는 빠지지 않는다. `SkillCatalogData`는 구형 저장 ID 호환 정의로 유지한다. `SkillLegacyPoolData`의 과거 등급·순서는 결정적 이관용 동결 입력이며 현행 출현·획득 등급표가 아니다. 현재 종류·등급은 대상 ID의 현행 카탈로그에서 조회한다.

현재 고유스킬은 `UniqueSkillEvolutionData.csv`의 10종 × Lv1~5 = 50행이다(0~4승급). 신규 계열도 계열마다 Lv1~5를 모두 작성한다. 몬스터 스킬 등급은 `master/monster_skills.json`의 `grade`가 정본이며(2026-09-28 로스터 재구성으로 출현 역할 기준 재배정), 현재 1~5등급 수는 43·44·38·55·9종(189행, 히든·차원 보스 전용 45종은 등급별 9종씩, `acquisitionEnabled=false` 호환 62행)이다(2026-10-05). 4차 승급 후 5단계 고유스킬 10개는 런타임에서 ULTIMATE로 분류하고 이전 단계는 COMMON이다. `SkillGradeRollData.csv` 13행은 구형 등급표 호환용으로 보존하며 현행 레벨업에서 사용하지 않는다. 레벨업의 신규 스킬 후보는 교관 전승 성공 1개뿐이다. 교관 전수는 기존 규칙대로 1~4등급 몬스터 스킬과 고유스킬을 허용한다. 고유 전승은 일반 슬롯에서도 ID·전수 레벨·출처를 보존하며 몬스터 스킬로 바꾸지 않는다. 구 저장의 일반 선택 대기 후보만 1~4등급 몬스터 스킬로 정규화한다.

목표 기획은 `Docs/plan/Monster_Drop_Skills_and_Synergies_Proposal.md`를 따른다. **몬스터 사용 skillId = 스킬북 습득 대상 = 플레이어 장착 skillId**다. 신규 전투 명세의 `bookSkillId`가 같은 정의의 액티브/패시브 실행을 연결하며, 저장된 구형 run에는 이 필드를 소급 추가하지 않는다. 드롭 스킬 간 조건 연계(C01~C08)가 중심이고 S01~S14 능력치 궁합은 보조 후보다. 책 드롭·습득과 공통 정의 실행은 호스트에서 검증했으나 조건 연계와 Maker 실전투 검증은 미완료다. 사용자 명칭은 스킬북이나 내부 `SKILL_STONE` 식별자는 아직 이행하지 않았으므로 일괄 치환하지 않는다.

운영 수치나 콘텐츠를 바꿀 때는 먼저 이 폴더의 `.csv`를 수정합니다. `.mlua`에 ID별 `if`나 숫자를 추가하지 않습니다. 같은 이름의 `.userdataset`은 Maker가 데이터셋을 식별하는 메타데이터이므로, 기존 행을 고칠 때는 수정하지 않습니다.

전체 DB를 한눈에 보려면 프로젝트 루트에서 `node tools/msw/inventory/data_inventory.cjs --summary`를 실행합니다. category별 데이터셋, CSV 경로, PK, 실제/기준 행 수, `cardinalityMode`, `serverOnly`, 유지보수 설명과 LocaleDataSet 언어 목록이 JSON으로 출력됩니다. 열까지 보려면 `--summary`를 빼고, 예를 들어 시스템 표만 보려면 `--category=SYSTEM`, 한 표만 보려면 `--name=SkillCatalogData`를 붙입니다.

`DataSetManifestData.csv`에서 `MINIMUM`은 실제 행 수가 `minRows` 이상이면 되는 확장형 콘텐츠 표, `EXACT`는 실제 행 수가 정확히 `minRows`여야 하는 고정 규칙 표입니다. `EXACT` 표의 행을 의도적으로 추가·삭제할 때는 manifest의 `minRows`도 같은 변경에서 갱신합니다.

`UniqueSkillEvolutionData`·`MonsterSkillData`·`ItemUseData`는 콘텐츠 확장이 가능한 `EXACT` 표입니다. 현재 값 50·189·101(2026-10-26 마력꽃·공명기 6행 추가)은 상한이 아니라 현재 묶음의 기대 행 수입니다. 신규 고유 계열(5행)·몬스터 스킬·사용 아이템을 추가할 때 검증된 결과의 행 수로 `minRows`를 갱신하고, 기존 ID가 삭제되지 않았는지 별도로 확인합니다. `MonsterSkillData`의 행 수는 `generate_monster_skills.cjs --publish`가 정본으로부터 동기화합니다. 나머지 두 표는 직접 작성 표이므로 같은 변경에서 manifest 행을 수정합니다.

`MINIMUM` 표도 기획상 의도적인 삭제로 실제 행 수가 기존 하한보다 작아지면, 남은 유효 행을 확인한 뒤 해당 `minRows`와 `maintainerNote`를 함께 갱신합니다. 누락 데이터를 숨기기 위한 자동 하향 조정이나 더미 행 추가는 금지합니다. `ExplorationActionRuleData.csv`는 경계휴식의 전술행동 통합으로 `GUARDED_REST`·`WATCH_REST`를 제거한 현재 29행이며 하한도 29입니다. 선언 불일치는 플레이어 저장을 읽기 전 시작 검증을 차단합니다. `python -B tools/msw/tests/storage/content_manifest_startup_regression.py`는 실제 시작 검증 메서드에 전체 CSV를 전달하며 `core`·`storage`·전체 호스트 검사에 포함됩니다. Maker 데이터 반영·Play 검증은 별도입니다.

Maple Auto Battler 채택 데이터는 `HelpTopicData`, `ContextHelpBindingData`, `AudioCueData`, `LoadingTipData`, `ContextAdviceData` 다섯 표입니다. topic·context·cue·tip·advice key는 코드와 UI가 참조하는 안정 식별자이므로 교체하지 말고 새 행을 추가합니다. `ContextHelpBindingData`에는 실제 호출되는 context만 활성 행으로 둡니다. `AudioCueData`는 `cooldownMs`(재요청 제한)와 `occupancyMs`(동시 재생 점유)를 분리하며 빈 RUID는 `allowRuidOverride=true`인 동적 cue에서만 허용합니다. loop와 일회음도 같은 `concurrencyGroup` 한도를 공유하므로 RUID를 공유하는 행은 선점이 거부될 수 있습니다. 서로 다른 cue·그룹·동적 RUID override에도 `UIPresentationRuleData`의 `AUDIO_RUID_COOLDOWN_MS`(기본 80ms)·`AUDIO_RUID_MAX_VOICES`(기본 3개)를 공통 적용합니다. 점유 수는 `occupancyMs`가 끝나거나 음원이 실제로 중단될 때 해제하며, 일부 그룹 정리 뒤 남은 소리도 포함합니다. 기존 cue별 제한과 함께 적용하며 무음·거부 요청은 공통 재생 간격을 갱신하지 않습니다. `ContextAdviceData`의 `thresholdValue`, `sortOrder`, `returnAction`은 각각 조건 임계값·결정적 평가 순서·도감 닫기 복귀 action입니다. 본편 `TutorialStepData`와 별도이므로 조언 행을 바꿔도 튜토리얼 단계·지급 상태가 바뀌면 안 됩니다. `UITransitionRouteData.loadingMode`는 `NONE`, `DATA`, `SCENE`만 사용하며 실제 서버 진행률을 뜻하지 않습니다. locale key를 바꾸거나 추가하면 `ContentLocaleKeys.csv`를 갱신하고 locale 분할·UI binding 생성기를 다시 실행합니다.

### 스킬·탐험 사운드 편집 계약 (2026-09-30)

효과음의 단일 원본은 `AudioCueData.csv`다. 신규 MonsterSkillData.skillId 또는 UniqueSkillEvolutionData.stageSkillId를 추가할 때 `SKILL_CAST:<ID>`·`SKILL_HIT:<ID>`·`SKILL_PROC:<ID>`를 함께 등록한다. 현재 239개 ID(MonsterSkillData 189 + 고유 스킬 단계 50)/717개 phase cue이며, 공통 cue 67행과 사운드 시연 전용 후보 50행(`RECRUIT_PREVIEW` 10·`MINING_PREVIEW` 40)을 더해 총 834행이다. 소리만 교체할 때 전투 스킬 수치/시각 리소스를 바꾸지 않는다. 새 데이터셋이나 별도 SkillAudioData는 사용하지 않는다. 기존 cueKey와 `UI_CLICK_DYNAMIC`·`COMBAT_MONSTER_*`의 동적 RUID 계약을 유지한다.

2026-09-30 음원 교정: 201개 스킬의 603개 phase cue는 168개 고유 음원을 사용한다. 실제 스킬 효과에 맞는 공식 원본 팩의 Use/Hit를 우선하고, 음원이 없거나 시각 팩의 의미가 다르면 같은 공격·속성의 검증된 음원을 지정한다. 난수·ID 해시 배정과 Loop/End의 타격음 전용은 사용하지 않는다. 회복·정화와 스택 발사도 해당 스킬 HIT/CAST를 우선한다. 사용/적중/발동 기본 음량은 0.32/0.36/0.48, 적중 우선순위는 60이다. `soundCategory`는 시연 세부 분류, `sourceLabel`은 실제 음원 출처 이름이며 재생 정책과 별개다. RUID별 공식 유형·초 단위 길이·원본 pack/path는 `Docs/Assets/AudioCueSources.json`에 기록한다.

BGMTrackData의 20개 상태는 기존 화면 상태에 NODE_DANGER, 5개 THEME_*, BOSS와 4개 COMBAT_차원 보스 및 APPEARANCE를 더한 구성이다. HOME은 기존 관리 음악, APPEARANCE는 이전 홈의 ChuChu LobbyBGM을 사용한다. 페이드 시간은 `UIPresentationRuleData.BGM_FADE_SECONDS`로 조절한다. 효과음은 SFX 버스, 배경음은 BGM 버스이며 모두 master를 곱한다. 음원 존재·길이 검증 후 `game_audio_integration_regression.py`와 manifest 검증을 실행하고 Maker 청취는 별도로 진행한다. `BGMTrackData.startSeconds`는 최초 시작 및 반복 복귀 위치(초)다. EXPLORATION=16, NODE_DANGER=5, THEME_RUINS=10이며 나머지는 0이다. `BGMStateLogic`은 0초 곡과 오프셋 곡 모두 상시 활성 `CommonBackgroundUI/BGMSpeaker`의 독립 SoundComponent(Bgm=false)로 재생한다(2026-10-14). 스피커를 찾지 못한 0초 곡만 SoundService.PlayBGM으로 대체 재생한다. 던전 지도 위의 즉시 보상창은 RESULT 대신 던전 음악을 유지한다. 음량 0에서 Play를 먼저 요청하고 클립 로드·재생 시작을 확인한 뒤 SetTimePosition으로 이동하여 현재 Master×BGM×트랙 음량을 복원한다. 서비스의 사전 로드만으로 컴포넌트 준비가 끝났다고 가정하지 않으며, 로드 확인 후 Play를 다시 호출하지 않는다. 오프셋 곡은 종료 감지 후 같은 절차로 지정 지점부터 반복한다. UI 참조가 늦으면 경로로 다시 연결하고, 15초 대기 실패 후에는 다음 동일 상태 요청으로 재시도할 수 있다. 대화·관리·소셜은 ApplyState에서 HOME으로 통합하여 화면 이동 중 위치와 진행 중인 페이드를 유지한다. 사운드 시연도 같은 시작 위치를 사용하며, 정지·선택 변경·세션 종료는 로딩과 반복을 취소한다.

## 무엇을 어디서 바꾸나

| 바꾸려는 내용 | 주 원본 |
|---|---|
| 교관 등급·추가 스탯 확률·전승 스킬 후보 확률 | `GrowthGradeData.csv`: `minAbility`는 교관 등급 경계, `instructorBonusPercent`는 추가 스탯 확률, `inheritedBaseBp`는 전승 1·2등급 기준 확률(bp)이다. 전승 3·4등급은 `SkillSystemRuleData.csv`의 보정 배율을 적용하고 정수 내림한다. 2026-09-30 전승 기준 bp만 약 25% 올려 일반/숙련/명장/전설 563/788/1125/1501로 반영했고 추가 스탯 확률은 유지했다 |
| 전투 기본 배치 칸·공유 보스 배치 칸 | 공개 `CombatSpatialRuleData.csv`의 `PARTY_DEFAULT_CELL_1..5`·`MONSTER_DEFAULT_CELL_1..5`·`SHARED_BOSS_ANCHOR_CELL`·`SHARED_BOSS_SLOT1..3_CELL1..3`. EXACT 54행이며 기존 56칸 판의 범위·진영·중복을 검증한다. 클라이언트의 구 리플레이 fallback도 동일한 캐시를 읽는다. `WeaponReachRuleData`는 서버 전용 유지 |
| 각인 등급·옵션 개수 | `EngravingRuleData`·`EngravingOptionPoolData`의 EXACT 기대 행 수는 manifest에서 관리한다. 등급은 1..N 연속·전 행 활성·확률 합 10000, 옵션은 전 행 활성·WEAPON/ARMOR/ACCESSORY별 최소 1개다. 코드의 9·37·11/13/13 고정 검사는 제거했으며 현재 콘텐츠 개수와 확률은 그대로다. 상점 구매 확인창의 `확률표`(혼돈 주문서·정제석)는 이 두 표의 `probabilityBp`·`chaosWeight`를 서버에서 그대로 읽어 표시하므로 값을 바꾸면 공개 확률도 함께 바뀐다. 판매 중인 확률형 아이템의 확률 변경은 MSW 가이드상 월드 안과 커뮤니티에 사전 공지 대상이다. 등급 행이 10개, 옵션이 부위당 14개를 넘으면 `patch_shop_probability_disclosure.cjs`의 표 행 수도 늘려야 한다(`DE-SHOP ODDS_ROWS_OVERFLOW` 오류 로그) |
| 무한의탑 층(배치·추가 몬스터·능력치·보상)·층 규칙 | `InfiniteTowerFloorData.csv`(한 행 = 한 층, 1부터 연속; 층 추가는 끝에 행 추가, 기존 층 번호의 의미 변경 금지)·`InfiniteTowerRuleData.csv`(최소/최대 마리 수, 종류 수, 보스층 간격, 추가 몬스터 지연·간격, 시간 제한). 배치·추가 몬스터는 Maker 시연 메뉴 → 무한의탑 에디터로 고치는 것을 권장한다(저장 도구 `StartArtSimulator.cmd` 실행 필요, 서버가 층 규칙 검사 후 저장). 능력치(`statGradeOrder`·`statBp`)·보상(`보상ID:수량`)은 CSV 직접 수정. 마지막 추가 몬스터 등장 틱(지연 + (수−1)×간격)이 그 층 시간 제한보다 작아야 한다(`storage/infinite_tower_regression.py`가 검사) |
| 변이 개방 요일·난이도 점수·보상/보급/함정/회복/라이벌 효과 | `master/live_dungeon_catalog.json`의 `mutation` 및 `MutationRotationData.csv`·`MutationDifficultyOptionData.csv`·`MutationRuleData.csv`. 공개 세 표의 누락·중복·레벨 공백은 로드 거부. 던전·조우 표는 서버 전용 유지. 효과 키는 `SUPPLY_SHORTAGE_START_SUPPLY`·`SUPPLY_SHORTAGE_MAX_SUPPLY`·`TRAP_OVERLOAD_DAMAGE_BP`·`RECOVERY_REDUCTION_REST_HEAL_BP`·`RIVAL_BUFF_POWER_PERCENT`·`RIVAL_BUFF_MOBILITY_FLAT` |
| 캐릭터 이름·생성 확률·스탯·외형 후보 | `CharacterNamePoolData.csv`, `CharacterGenerationRuleData.csv`, `ScoutGenerationBandData.csv`, `AvatarPartCategoryData.csv`, `AvatarPartPoolData.csv` |
| 캐릭터 이름 금칙어·비교 방식 | `CharacterReservedNameData.csv` |
| 현역 대원 충성도(탐험 완료 +1, 최대 100점)·활동 기록·공적 기록 | `CharacterRelationshipRuleData.csv`. 교관 충성도·은퇴기록 충성도 보존 없음. 레벨·대화·효과 없음 |
| 탐험 편성 프리셋 슬롯 수·정원·완성 인원 | `SquadRuleData.csv` |
| 원정대 리그 등급 사다리·던전 등급·상대 출처·승격/플레이오프/강등 순위 | `LeagueTierData.csv`. `tierOrder`는 1부터 빈칸 없이 이어져야 하고 `nextTierId`/`prevTierId`는 실제 등급 ID만 가리켜야 한다. 어긋나면 `LEAGUE_TIER_ORDER_INVALID` / `LEAGUE_TIER_NEXT_MISSING`으로 리그 카탈로그 로드가 거부된다. 승격·플레이오프·강등 순위/슬롯은 0 이상의 정확히 표현 가능한 정수이며, 빈 셀만 기존처럼 0으로 읽는다. 손상 문자열·음수·소수는 `LEAGUE_TIER_INVALID`로 거절한다. 최상위 등급은 `nextTierId`를 비우고, 최하위 등급은 `prevTierId`를 비우며 `hasRelegation=false`로 둔다. 현재 기준은 `promoteDirectRank=2`(DIAMOND 0), `relegateFromRank=11`이다. `LeagueRuleData.PLAYOFF_ENABLED=0`인 동안 카탈로그는 `playoffFromRank`~`playoffToRank`만 비워 신규 플레이오프를 막으며, `playoffPromoteSlots`는 이미 진행 중인 구형 플레이오프의 승격 판정을 위해 유지한다. 1:1 시즌(2026-10-23) 열: `battleSize`(출전 인원 1~5, 현재 3·4·5·5·5), `roundsToWin`(이겨야 하는 판 수 1~2, 다이아만 2), `revealOpponents`(`true`/`false`만 허용, 플래티넘 이상 `false`). 범위 밖·빈 값이면 `LEAGUE_TIER_INVALID`다. 값은 새 시즌을 만들 때 시즌에 저장되므로 진행 중 시즌에는 적용되지 않는다 |
| 원정대 리그 팀 수·라운드 수·승점·진행권·성과 점수 계수 | `LeagueRuleData.csv`. 모든 값은 -9,007,199,254,740,991~9,007,199,254,740,991 범위의 유한 정수여야 하고 필수 `ruleKey`가 하나라도 빠지면 `LEAGUE_RULE_MISSING`으로 거부된다. `MATCH_TEAM_COUNT`는 양수이며, `TEAM_COUNT`는 반드시 `MATCH_TEAM_COUNT × 2`여야 한다(한 라운드를 두 매치로 쪼개기 때문). 어긋나면 `LEAGUE_RULE_INVALID` / `LEAGUE_TEAM_COUNT_NOT_SPLITTABLE`이다. `PLACEMENT_POINT_1`~`PLACEMENT_POINT_{MATCH_TEAM_COUNT}`가 모두 있어야 하며 `01` 같은 별칭은 누락된 `1`을 대신하지 않는다. 검증은 선언된 점수 행을 세므로 인원 값까지 반복하지 않는다. `PLAYOFF_ENABLED`는 0(승격 플레이오프 중지, 현재값) 또는 1만 허용하며 1로 바꾸면 `LeagueTierData`의 플레이오프 구간이 다시 적용된다. 1:1 시즌(2026-10-23) 행: `WIN_POINTS`(3)·`LOSS_POINTS`(0), `BATTLE_MAX_TICKS`(1200틱 = 60초, 시간 초과 시 잔여 HP 비율 판정), `DUEL_MATCH_REPEAT`(같은 상대와 연달아 붙는 횟수, 2), `DUEL_GHOST_CACHE_SECONDS`(다이아 상대 유저 소대를 서버 메모리에 재사용하는 초, 600; 0~86400, 0이면 매 경기 다시 읽음), `DUEL_COUNTDOWN_SECONDS`(전투 시작 전 카운트다운 초, 3; 0~10), `DIAMOND_ROSTER_MAX_BYTES`(다이아 공개 수비 기록 1건의 직렬화 상한 바이트, 98304; 1~262144. 판별 편성 3개·서로 다른 대원 최대 15명 실측 약 52KB). `TEAM_COUNT`는 짝수여야 한다. 행을 추가·삭제하면 `DataSetManifestData`의 `LeagueRuleData` EXACT 행 수(현재 44)도 함께 바꾼다 |
| 원정대 리그 상대 팀 이름 풀 | `LeagueTeamNameData.csv`. `sortOrder` 순서가 시드 기반 팀명 배정의 안정 기준이므로 기존 행 순서를 바꾸지 말고 뒤에 추가한다. 활성 행 수는 최소 `TEAM_COUNT - 1`(현재 11) 이상이어야 하며 부족하면 `LEAGUE_TEAM_NAME_POOL_TOO_SMALL`이다 |
| 원정대 리그 경기 보상 상자의 보상·확률 | `LeagueRewardChestData.csv`(서버 전용). 확률은 활성 행 `weight`의 비율이다(현재 합 10000 = 100%). 현재 토큰은 20개 16%·50개 10%·100개 4%이며 `TOKEN_300`은 비활성으로 신규 추첨에서 제외한다. `amount`·`weight`는 1 이상 정수, `rewardId`는 중복 불가, `labelKey`는 비울 수 없다. `itemId`는 자원 장부상 `GOLD`(메소) 또는 `WALLET`(차원 결정·파편 등) 품목만 된다. `expedition_token`도 허용하며 한 행의 `amount`는 최대 300이다(`LEAGUE_REWARD_CHEST_TOKEN_LIMIT`). 어기면 `LEAGUE_REWARD_CHEST_*` 코드로 상자 표 전체가 거부되고 상자가 나오지 않는다. 상자 개수는 `LeagueRuleData.csv`의 `REWARD_CHEST_COUNT`(1~3). 이미 정산된 경기의 상자 내용은 저장돼 있으므로 표를 바꿔도 소급되지 않는다. 리그 출전 편성의 `리그보상` 카드(2026-10-11)는 이 표의 활성 행과 아래 `LeagueSeasonRewardData.csv`를 그대로 읽어 확률(가중치 ÷ 합)·수량·아이콘을 공개하므로, 표만 고치면 카드도 따라 바뀐다. 카드 한 장에 경기 상자 칸 10개, 등급 5줄 × 순위 구간 5칸 × 아이템 4개까지 들어간다(`tools/msw/builders/lib/league_reward_card_ui.cjs`). 이를 넘기면 빌더 상수를 올리고 `rebuild_league_entry_lineup.cjs`를 다시 실행한다. 카드 문구는 `LocaleHeadquartersData.csv`의 `ui.league.reward.*` 5행 |
| 원정대 리그 정규 시즌 종료 순위 보상 (플레이오프 전 지급) | `LeagueSeasonRewardData.csv`(서버 전용). 모든 행은 `rewardKind=SEASON`이며 `tierId`·`minRank`~`maxRank` 구간별 보상이다. 같은 구간에 행을 여러 개 두면 아이템이 합쳐진다. 같은 등급 안에서 구간이 겹치면 `LEAGUE_SEASON_REWARD_RANK_OVERLAP`. **수치를 바꿀 때는 아래 등급의 1위·2~3위 보상이 위 등급 4~6위보다 적게 유지되게 한다**(아래 리그 파킹 방지, 기획서 §11.4). `itemId`는 메소·지갑·쌓이는 아이템(`engraving_scroll_chaos`, `engraving_refine_stone` 등)만 되고 `expedition_token`도 허용한다. 토큰은 같은 순위 구간의 합계가 최대 300이어야 하며 초과 시 `LEAGUE_SEASON_REWARD_TOKEN_LIMIT`으로 거부한다. `amount`는 1 이상 정수. 어기면 표 전체가 거부되어 시즌 보상이 나오지 않는다. 골드·플래티넘·다이아의 5개 순위 구간 모두 awakening_stone_low(영웅 각성석) 1개를 추가한다(67행). 기존 보상 수량은 유지한다. 이미 확정해 outbox에 저장한 보상·지급 영수증에는 소급되지 않는다. 보상표와 결산 미리보기/수령창의 4칸 저작은 patch_league_season_reward_capacity.cjs로 함께 갱신한다. 등급 첫 도달·다이아 우승 보상은 이 표가 아니라 `ObjectiveDefinitionData.csv`의 `ACH_LEAGUE_*` 업적(`LEAGUE_TIER_REACHED` 목표값 = 등급 순서, `LEAGUE_TOP_TIER_CHAMPION`)이다. 충전 가격은 `LeagueRuleData.csv`의 `TICKET_RECHARGE_COST`(1회차)·`TICKET_RECHARGE_COST_STEP`(회차당 증가)·`TICKET_RECHARGE_DAILY_LIMIT`·`TICKET_RECHARGE_AMOUNT` |
| 원정대 마크 목록·기본 개방 여부·활성 여부 | `LeagueEmblemData.csv`. **`sortOrder`는 `enabled=true` 행에서 1부터 빈칸 없이 이어져야 한다** — `LeagueEmblemCatalogLogic`이 비활성 행을 먼저 걸러낸 뒤 `sortOrder == index`를 검사하므로, 중간 행을 비활성화하고 번호를 그대로 두면 `LEAGUE_EMBLEM_ORDER_INVALID`로 카탈로그 전체가 로드에 실패한다. 비활성 행은 활성 행 뒤로 번호를 몰아 둔다. `emblemId`는 저장된 플레이어 보유 마크가 가리키는 영구 FK이므로 **번호가 아니라 원본 계열명에서 파생**한다(`EMB_UNIONMISSION` 등) — 번호를 쓰면 새 문장을 중간에 넣을 때 id가 밀려 플레이어의 마크가 다른 그림으로 바뀐다. 그림이 마크로 쓸 수 없다고 판정되면 행을 지우지 말고 `enabled=false`로 둔다(저장 FK 보존, 재검토 여지). 저장된 `emblemId`가 비활성 행을 가리키면 표시가 폴백 문장으로 대체되므로 깨지지 않는다. `spriteRuid`는 32자, `defaultUnlocked=false`는 이벤트 지급 전용이다. 기본 개방 행이 하나도 없으면 `LEAGUE_EMBLEM_NO_DEFAULT`, 활성 행이 없으면 `LEAGUE_EMBLEM_EMPTY`로 거부된다. 활성 수가 리그 팀 수(12) 아래로 내려가면 상대 팀 마크에 중복이 생긴다(시즌 생성은 실패하지 않는다). 표시 이름은 이 표가 아니라 `LocaleHeadquartersData.csv`의 `league_emblem.<소문자 emblemId>` key다. 행이 22개를 넘으면 `build_expedition_profile_ui.cjs`의 `SLOT_COUNT`도 같이 올려야 새 문장이 화면에 나온다 |
| 성장 방침·레벨·잠재력·스킬 선택 확률 | `GrowthPolicyData.csv`, `GrowthStatTagData.csv`, `LevelGrowthData.csv`(Lv1~50 50행, `requiredExp`는 그 레벨→다음 레벨 최종값·승급 배율 없음, 최고 행이 최대 레벨), `PotentialGrowthData.csv`(승급 잠재력 상승: `minPotential`~`maxPotentialExclusive` 구간의 `minGain`~`gain` 균등 무작위, `gain`은 최대값이며 구버전 코드 호환을 위해 열 이름을 유지. `minGain`이 비면 `gain` 고정. 최소 6행 유지. 2026-10-18 기본값 79 이하 1~3, 80~89 0~1, 90 이상 0), `SkillGradeRollData.csv`, `SkillPowerScoreData.csv`, `SkillSystemRuleData.csv` |
| 스킬 슬롯 승급 해금 차수·슬롯 성격 | `SkillSlotUnlockData.csv`. `minPromotion`이 해금 승급 차수, `slotCount`가 해금 후 슬롯 수(= 그 행이 여는 슬롯 번호), `activeAllowed`가 액티브 허용, `topAllowed`가 최상급 등급 허용입니다. `activeAllowed` 개수는 `SkillSystemRuleData.MAX_EQUIPPED_ACTIVE`와, `topAllowed` 개수는 `MAX_EQUIPPED_TOP`과 일치해야 하며 어긋나면 카탈로그가 `DE-DATA SKILL_GROWTH_RULE_INVALID`로 로드에 실패합니다 |
| 스킬 정의·표시·연출·구버전 ID | `SkillCatalogData.csv`, `SkillPresentationData.csv`, `SkillVisualData.csv`, `SkillAliasData.csv` |
| 슬롯 스킬 숙련도 곡선·배율 | `SkillMasteryRuleData.csv`. `requiredExp`는 **그 레벨에서 다음 레벨로** 가는 비용이고 최대 레벨 행은 `0`으로 상한을 표시합니다. `powerBp`는 피해·회복·보너스 스탯 같은 출력 필드를, `sensitiveBp`는 경감·저항·지속시간에 쓰이며 쿨타임에는 나눠서 적용합니다. 상한·돌 경험치·탐험 1회당 슬롯별 숙련도·교체 환급 비율은 `SkillSystemRuleData.csv`의 `MASTERY_MAX_LEVEL`·`MASTERY_STONE_EXP`·`MASTERY_RUN_SLOT_EXP`·`MASTERY_SWAP_REFUND_BP`입니다. `MASTERY_RUN_SLOT_EXP`는 슬롯 수로 나누지 않는 고정량이며, Lv7 도달 횟수는 `SkillMasteryRuleData` Lv1~6 `requiredExp` 합(1,910)을 이 값으로 나눈 값입니다 |
| 장비 각인 계승 비용 | `SkillSystemRuleData.csv`의 `ENGRAVING_INHERIT_GOLD_COST` (10,000 메소). 2026-10-22 영혼석 도입으로 계승은 종료됐다 |
| 빈 영혼석 제작 비용·아이콘 | `SoulStoneRecipeData.csv`(서버 전용, 2026-10-22). 1행 = 1색(`color`=RED·BLUE·GREEN, 영혼석 저장 키라 **삭제·재사용 금지**) |
| 영혼석 보유 상한·1회 제작 수량 | `SkillSystemRuleData.csv`의 `SOUL_STONE_CAPACITY`(60)·`SOUL_STONE_CRAFT_MAX_QUANTITY`(5) |
| 마법각인 정제 기본 비용 | `SkillSystemRuleData.csv`의 `ENGRAVING_REFINE_GOLD_COST` (현재 10,000메소) |
| 마법각인 정제 보호 비용 | `SkillSystemRuleData.csv`의 `ENGRAVING_PROTECTED_REFINE_GOLD_COST` (현재 총 50,000메소, 기본 비용 포함) |
| 장비 정의·외형·구버전 ID | `EquipmentCatalogData.csv`, `EquipmentVisualData.csv`, `EquipmentAliasData.csv` |
| 계수 자원(재화·소모품·재료·창고 아이템·메소) 정의·최초 수량·분류 | `ResourceLedgerData.csv` |
| 장비 판매 레벨별 보상·영수증 보존 수 | `EquipmentDismantleRewardData.csv`, `ResourceLedgerData.csv`, `InventoryOperationRuleData.csv` |
| 시설·치료·정찰·승급 작업 | `LifecycleFacilityData.csv`, `LifecycleJobData.csv` |
| 시설 화면 아바타 공개 대기·정찰 카운트다운 갱신 주기 | `FacilityPresentationRuleData.csv` |
| 제작소 전술장비(종류·등급·효과·제작 비용·아이콘) | `TacticalGearData.csv`(서버 전용, 2026-10-22). 1행 = 1종(`gearId`=인벤토리 stackable 키, **출시 후 삭제·재사용 금지**). 제작법은 같은 행의 `costGold`·`costLowOre`·`costHighOre`·`costRareResource`·`costLowBloom`·`costMidBloom`·`costHighBloom`(1개 기준, 2026-10-26부터 꽃 열은 `mana_bloom_green`·`mana_bloom_blue`·`mana_bloom_violet` 인벤토리 수량을 쓴다. 힐링 포션·회복 마법진·정찰 마법진은 꽃, 연막탄·함정 키트는 광석). `kind`는 `RECOVERY_CIRCLE`(회복 마법진, 2026-10-24 `HEAL_POTION`에서 이름 변경, `gearId` `tg_heal_potion_*` 유지)·`SMOKE_BOMB`(`useContext=COMBAT`)·`SCOUT_CIRCLE`·`TRAP_KIT`(`MAP`)·`HEALING_POTION`(`BAG`, 일반 아이템 힐링 포션 `healing_potion_1~3`)만 허용하며 어긋나면 표 전체가 거부된다. 힐·함정·힐링 포션은 `effectBp`(회복률/최대 피해)가 1 이상, 정찰은 `radius`·`durationActions`가 1 이상이어야 한다. 제작 중지는 `enabled=false`(보유분·사용 유지). 새 행은 `ResourceLedgerData.csv`(STACKABLE)·`GrowthItemCatalogData.csv`(kind `TACTICAL_GEAR`, 이름·설명 키 `ui.growthitem.<gearId>.name/.desc` → `LocaleCharacterData.csv`)에도 같은 id로 추가하고 규칙 도감을 다시 생성한다. 보유 상한·1회 제작 상한·출정 칸 수는 `ExplorationNumericRuleData.csv`의 `TACTICAL_GEAR_STACK_MAX`·`TACTICAL_GEAR_CRAFT_MAX_QUANTITY`·`TACTICAL_GEAR_SLOT_COUNT`. 힐링 포션 등급별 반입 상한은 `HEALING_POTION_CARRY_MAX`(5), AI 라이벌 시작 포션 수는 `RIVAL_HEALING_POTION_COUNT`(2). 힐링 포션 행은 `ResourceLedgerData.csv`에 `CONSUMABLE` 정산 분류로 있어야 가방에서 계정으로 돌아온다. 제작 요청 응답 대기 상한은 `UIPresentationRuleData.csv`의 `WORKSHOP_REQUEST_TIMEOUT_SECONDS`. 화면 문구는 `LocaleHeadquartersData.csv`의 `ui.facility.workshop.*`, 효과 한 줄 문구는 `LocaleAdventureData.csv`의 `ui.combat.tactical.effect.*`(수치는 표에서 채운다) |
| 자원 노드 추가 보상·마나 정제소 (2026-10-26) | `ExplorationNumericRuleData.csv`: 등급별 마력꽃 비율 `RESOURCE_NODE_BLOOM_G{1-4}_{GREEN,BLUE,VIOLET}_BP`(회수 단위 수 기준, 하급 5000/0/0·중급 2500/2500/0·상급 0/3000/1000·최상급 0/2500/2000), 공명기 확률 `RESOURCE_NODE_RESONATOR_CHANCE_BP`(100=1%), 일반 몬스터 스킬석 확률 `RESOURCE_NODE_SKILL_STONE_CHANCE_BP`(500=5%), 정제 주기 `MANA_REFINERY_PRODUCTION_INTERVAL_MS`(3600000), 칸당 상한 `MANA_REFINERY_SLOT_CAP_STONES`(12), 최대 칸 `MANA_REFINERY_MAX_SLOTS`(10). 마나석 판매가는 기존 `MANA_STONE_EXCHANGE_RATES`(`ManaStoneSettlementPolicyLogic`), 정제소 업그레이드 비용은 스카우트 시설과 같은 lifecycle 시설 행. 아이템 행은 `ResourceLedgerData.csv`(STACKABLE MATERIAL)·`GrowthItemCatalogData.csv`(꽃 `GATHERING_MATERIAL`, 공명기 `MATERIAL`)·`ItemUseData.csv`, 이름·설명은 `LocaleCharacterData.csv` `ui.growthitem.<id>.*`, 화면 문구는 `LocaleHeadquartersData.csv` `ui.facility.refinery.*`. 공명기 id(`mana_resonator_low/mid/high`)는 정제소 저장 칸에 들어가므로 **출시 후 삭제·재사용 금지**. 요청 한도는 `RequestRateLimitData.csv` `Request*ManaRefinery`/`Request*ManaResonator`/`RequestSellManaStones` |
| 전술장비 사용 규칙(함정 피해·자동 사용) | `ExplorationNumericRuleData.csv`(2026-10-22). 함정 피해 하한 `TACTICAL_TRAP_DAMAGE_FLOOR_BP`(2000)·민첩 1당 감소 `TACTICAL_TRAP_AGI_REDUCTION_BP_PER_POINT`(75)·HP 하한 `TACTICAL_TRAP_HP_FLOOR_BP`(100). 자동 사용: 힐 생존 평균 HP `TACTICAL_AUTO_HEAL_AVG_HP_BP`(4000)+패배 예측 창 `TACTICAL_AUTO_FORECAST_WINDOW_TICKS`(60), 연막 쓰러진 대원 수 `TACTICAL_AUTO_SMOKE_DEAD_MEMBERS`(2)·적 남은 HP `TACTICAL_AUTO_SMOKE_ENEMY_HP_BP`(2500), 정찰 파티 평균 HP `TACTICAL_AUTO_SCOUT_AVG_HP_BP`(5000), 함정 갈림길 연결 수 `TACTICAL_AUTO_TRAP_MIN_LINKS`(3). 검사 주기는 `CombatRuntime`의 `AI_DECISION_INTERVAL_MS`. 등급별 회복률·피해·반경·이동권은 `TacticalGearData.csv` 행에서 바꾼다. 전투 손패 문구는 `LocaleAdventureData.csv`의 `ui.combat.tactical.*`, 가방 칸 문구는 `ui.manual.tactical_gear.*` |
| 탐험가방 최대 칸·노드 전리품 | `ExplorationNumericRuleData.csv`의 `MANUAL_BAG_SLOT_LIMIT`(12, 2026-10-22, 로더 필수 행). 바꾸면 새로 시작하는 탐험부터 적용된다(진행 중 탐험은 시작 때의 규칙 버전으로 판정하지만 칸 수는 현재 값을 읽으므로, 줄이면 넘친 종류가 다음 가방 변경 때 노드로 간다). 전리품 창·장비창 문구는 `LocaleAdventureData.csv`의 `ui.manual.loot.*`·`ui.manual.equip.*`·`ui.manual.inventory.discard_body_node` |
| 맵 노드 파티 HUD 초상화·HP 슬롯 치수 | `PartyStatusHudPresentationRuleData.csv`. 마스크·아바타 값은 전투 리포트 대원 행 얼굴 크롭의 원본이기도 하다. 값을 바꾸면 `node tools/msw/builders/build_combat_report_member_row.cjs`를 다시 실행해 결산 행 프레이밍을 맞춘다 |
| 탐험 이벤트 효과 아이콘·툴팁 | `CombatStatusPresentationData.csv`의 그림·이름·설명과 `PartyStatusHudPresentationRuleData.csv`의 슬롯·툴팁 치수. 공통 효과는 기동력 아래, 개인 효과는 HP바 아래에 아이콘만 표시한다. 수치·남은 틱은 진행 DTO를 hover 툴팁으로 표시한다. 치수 변경 후 `node tools/msw/builders/patch_exploration_status_strip.cjs`를 실행한다 |
| 공용 버프·디버프 아이콘 | 공용 그림 16종 + 기본 대체용 2종. `Assets/UI/StatusIcons/icon_policy.json`의 별칭을 `apply_catalog.py`로 상태·자산·PC/mobile variant에 반영한다. 약화/피해량 감소, 취약/받는 피해량 증가는 그림만 공유한다. 고유스킬 화풍의 32×32 RGBA 원화·생성 문구·그룹 D3vBO RUID는 manifest.json. 상태 슬롯 8칸은 `patch_party_status_shared_icons.cjs`로 반영하며 HTML은 16개 그림별 사용 효과를 표시한다 |
| 공용 화면 settle/poll/replay/toast 시간·표시 행 수·빠른 실행량·대화 초상화/타자 간격 | `UIPresentationRuleData.csv` |
| 던전 지도 축소·랜드마크 토글 위치 | `UIPresentationRuleData.csv`의 `MAP_ZOOM_MIN_SCALE`(가장 작은 배율, 0.625=1/1.6), `MAP_ZOOM_WHEEL_STEP`(휠 한 칸 배율), `MAP_ZOOM_PINCH_RATE_SCALE`·`MAP_ZOOM_PINCH_STEP_LIMIT`(엔진 핀치 이벤트 보정), `MAP_LANDMARK_TOGGLE_AUTO_DROP`(라이브 자동 조작 버튼과 겹칠 때 토글 패널이 내려가는 거리) |
| 정비 진입 미리보기 | `UIPresentationRuleData.csv`의 `MAINTENANCE_PREVIEW_MAX_AGE_SECONDS`(이 나이 이내의 캐시 스냅샷만 미리보기 후보), `MAINTENANCE_PREVIEW_FALLBACK_SECONDS`(교체 후 발행한 새 조회가 이 시간 안에 오지 않을 때만 미리보기로 카드를 채움). 정비 진입은 화면 교체를 보류하지 않는다 |
| 정비·창고·상점 카드 순차 채움 | `UIPresentationRuleData.csv`의 `UI_PROGRESSIVE_FILL_CARDS_PER_FRAME`(프레임마다 왼쪽 위부터 미리 로딩하는 카드 수. 올리면 로딩이 빨리 끝나지만 그 프레임이 무거워짐), `UI_PROGRESSIVE_REVEAL_STAGGER_SECONDS`(로딩된 카드가 한 장씩 등장하는 간격), `UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS`(첫 카드부터 마지막 카드 등장까지 최대 시간. 카드가 많으면 간격을 줄임), `UI_PROGRESSIVE_REVEAL_WAIT_SECONDS`(정비 카드가 초상화 로딩을 기다리며 차례를 붙잡는 최대 시간), `UI_PROGRESSIVE_FILL_GRACE_SECONDS`(마지막 카드 뒤 늦게 생긴 그리드 셀도 순차 등장시키는 유예. 프레임마다 최대 한 간격만 세므로 긴 프레임 하나로 소진되지 않음). 카드 등장 모양은 `UIMotionPresetData.csv`의 `CARD_FILL_IN` |
| 탐험하기·리그 출전 편성 대원 카드 한 줄 수 | `UIPresentationRuleData.csv`의 `DISPATCH_MEMBER_GRID_COLUMNS`(정수 1~8, 기본 5). 두 화면이 같은 값을 쓴다(2026-10-11). 카드 폭은 목록 폭을 이 수로 나눠 자동으로 정해지므로 열 수만 바꾼다 |
| 소대 분석 스탯 막대 배율 (탐험하기·리그 출전 편성) | `UIPresentationRuleData.csv`의 `MEMBER_ANALYSIS_STAT_SCALE_MIN`(막대가 가득 차는 최소 값, 기본 40)·`MEMBER_ANALYSIS_STAT_SCALE_STEP`(가장 큰 합산 스탯 위의 이 배수로 배율을 올림, 기본 20). 표시 전용이며 전투에는 영향이 없다. 리그의 `/ 권장` 값은 데이터 행이 아니라 현재 등급 던전들의 `recommendedPower` 평균(`LeagueRivalRosterLogic.GradeAnchor`)이다 |
| 정비 갤러리 승급 줄([완료] 버튼·남은 시간) | `UIPresentationRuleData.csv`의 `MAINT_PROMOTION_COMPLETE_MIN_WIDTH`(버튼 최소 가로, 기본 160)·`MAINT_PROMOTION_COMPLETE_PADDING_X`(글자 좌우 여백, 기본 44)·`MAINT_PROMOTION_TIMER_GAP`(버튼과 남은 시간 사이, 기본 10). 버튼 폭은 글자 폭에 맞춰 자동 계산된다(2026-10-17) |
| 창고·장비 선택창 카드 등급 언더바 좌우 폭 | `UIPresentationRuleData.csv`의 `WAREHOUSE_ITEM_STRIPE_SIDE_TRIM`(창고 장비·성장 아이템 카드, 기본 2)·`EQUIPMENT_PICKER_STRIPE_SIDE_TRIM`(대원 상세 장비 선택창 카드, 기본 3). 한쪽마다 줄이는 UI 픽셀 수이며 0보다 커야 한다(필수 규칙). 이 두 화면의 띠는 카드 테두리의 넓은 둥근 모서리 밖으로 나오지 않도록 아래 모서리를 띠 높이의 절반 반경으로 둥글린다. 다른 화면의 언더바는 그대로다(2026-10-17) |
| 마우스 휠 한 칸 스크롤 양 | `UIPresentationRuleData.csv`의 `UI_WHEEL_SCROLL_STEP`(UI 단위, 기본 480). 모든 목록(RecycleScrollView·스크롤 레이아웃·그리드)에 공통 |
| 상점 휠 페이지 넘김 간격 | `UIPresentationRuleData.csv`의 `SHOP_WHEEL_PAGE_COOLDOWN_SECONDS`(휠 한 칸이 한 페이지를 넘긴 뒤 다음 넘김까지의 최소 간격) |
| 상점 한 페이지 최대 행 수 | `UIPresentationRuleData.csv`의 `SHOP_MAX_PRODUCT_ROWS`(세로로 긴 화면에서 늘어난 상품 패널에 담을 수 있는 최대 카드 행 수, 행당 2개. 시작 시 이 수만큼 카드를 만들어 두며 기본 6, 허용 3~8) |
| 임무 창 보상 아이콘 간격 | `UIPresentationRuleData.csv`의 `OBJECTIVE_REWARD_ICON_SPACING`(임무·업적 행 보상), `OBJECTIVE_MILESTONE_ICON_SPACING`·`OBJECTIVE_MILESTONE_ICON_ORIGIN_X`(활동 점수 구간 보상) |
| 전투 타격감(히트스톱·피격 넉백) | `UIPresentationRuleData.csv`의 `COMBAT_HIT_STOP_SECONDS`(치명타·보스 충격), `COMBAT_KILL_HIT_STOP_SECONDS`(처치 일격), `COMBAT_HIT_NUDGE_PIXELS`·`COMBAT_STRONG_HIT_NUDGE_PIXELS`(일반/강한 타격 밀림 거리), `COMBAT_HIT_NUDGE_SECONDS`(밀렸다 돌아오는 시간). 감소 모션이면 히트스톱·넉백 모두 끈다 |
| 전투 몬스터 애니메이션 공통 속도 | `UIPresentationRuleData.csv`의 `COMBAT_MONSTER_CLIP_BASE_RATE`(0.1~2, 기본 0.5). 전투의 모든 스프라이트 몬스터 클립(대기·이동·공격·피격·사망)에 곱하는 공통 배율이다. 몬스터별 `CombatVisualPresetData`의 `playRate`·공격 모션 배율·전투 배속과 곱해진다(2026-10-18 플레이테스트로 절반 속도) |
| 전투 몬스터 공격 모션 최대 재생 배율 | `UIPresentationRuleData.csv`의 `COMBAT_MONSTER_ATTACK_CLIP_MAX_RATE`(1~3, 기본 1.5). 스프라이트 몬스터의 평타 휘두르기는 1배보다 느려지지 않고 공격 간격이 짧아도 이 배율까지만 빨라진다. 아바타(캐릭터·라이벌)는 기존 최대 2배 규칙이다(2026-10-18) |
| 탈출 포트·중앙 게이트 대기 연출 | `UIPresentationRuleData.csv`의 `ESCAPE_WAIT_FADE_SECONDS`(검게 가라앉는 시간)·`ESCAPE_WAIT_CAPTION_DELAY_SECONDS`(문구가 나타나기까지)·`ESCAPE_WAIT_DOT_SECONDS`(점이 하나씩 늘어나는 간격)·`ESCAPE_WAIT_TIMEOUT_SECONDS`(대기 최대 시간)·`ESCAPE_WAIT_IDLE_GRACE_SECONDS`(정산 없이 응답이 끝났을 때 되돌리기 전 유예)·`ESCAPE_WAIT_CANCEL_FADE_SECONDS`(지도로 되돌아오는 시간)·`ESCAPE_RESULT_HOLD_SECONDS`(자동탐험·리그 자동탐험·자동 리플레이처럼 정산이 이미 정해진 채 끝난 탈출에서 검은 문구를 보여 주는 시간, 기본 4초). 문구는 `LocaleAdventureData.csv`의 `ui.manual.escape_wait`(점은 런타임에 붙임). 서버 정산 시간 자체를 줄이는 값은 아니다(2026-10-18) |
| 탐험 가방 반출 칸 자물쇠 설명 | `LocaleAdventureData.csv`의 `ui.manual.keep_slot_tooltip`(두 줄, 줄바꿈은 문자 그대로 `\n`). 자물쇠에 마우스를 올리거나 탭하면 뜨는 카드 문구다(2026-10-18) |
| live 자동 탐험 진행 간격 | `ExplorationNumericRuleData.csv`의 `LIVE_AUTO_STEP_INTERVAL_MS`(플레이어 행동 간 최소 대기 1250ms), `LIVE_AUTO_STEPS_PER_REQUEST`(요청당 최대 틱 스케줄러 행동 64회). NPC 행동에는 별도 실시간 대기를 붙이지 않는다 |
| LIVE 공유 보스 배속 | `ExpeditionPresentationRuleData.csv`의 `REPLAY_SPEED_SLOW/NORMAL/FAST`(0.5/1/2)를 클라이언트·서버가 함께 검증한다. 해당 Run의 모든 보스전·비교전 게이지·환경 시계에 적용하며 일반 기록 재생은 전략 시간을 소비하지 않는다. `RequestRateLimitData.csv`의 `RequestSharedBossPlaybackSpeed`는 고유 sortOrder 175·버스트 4회·초당 2회, 미응답 클라이언트는 최신 선택만 1초 간격 재시도한다. sortOrder는 모든 요청에서 고유해야 하며 중복이면 시작 정책 로드가 실패한다. RPC 추가 시 `DataSetManifestData.csv`의 해당 EXACT 행 수도 맞춘다. 배속 선택은 저장 데이터가 아니라 전투별 RAM 값이다 |
| 리그 경기 보물상자 개봉 연출 | `UIPresentationRuleData.csv`의 `LEAGUE_CHEST_ANTICIPATION_SECONDS`(상자마다 흔들림·빛 모음 시간), `LEAGUE_CHEST_OPEN_STAGGER_SECONDS`(상자 사이 개봉 간격, 좌측부터), `LEAGUE_CHEST_BURST_SECONDS`(폭발 섬광·열린 상자 팝 시간), `LEAGUE_CHEST_SHAKE_DEGREES`(폭발 직전 최대 흔들림 각도), `LEAGUE_CHEST_PICKED_GLOW_ALPHA`(연출 후 선택 상자 뒤 빛·광선 불투명도), `LEAGUE_CHEST_REWARD_DELAY_SECONDS`(세 상자가 모두 열린 뒤 미선택 카드 제거까지의 대기, 기본 2초), `LEAGUE_CHEST_FOCUS_SECONDS`(선택 카드 중앙 이동, 기본 0.45초; 완료 후 획득 보상 창). 상자 그림은 `PresentationAssetData.csv`의 `UI.LEAGUE_CHEST.*` |
| 리그 경기 최종 정산(점수 환산) 연출 | `UIPresentationRuleData.csv`의 `LEAGUE_SCORE_VANISH_STEP_SECONDS`(획득물 칸이 하나씩 사라지는 간격), `LEAGUE_SCORE_VANISH_FADE_SECONDS`(칸 하나가 떠오르며 사라지는 시간), `LEAGUE_SCORE_VANISH_MAX_SPAN_SECONDS`(칸이 많을 때 전체 소멸 시간 상한), `LEAGUE_SCORE_COUNT_MIN_SECONDS`(최종점수 카운트업 최소 시간). 리그 경기 자체의 무지급(점수·보물상자만) 규칙은 데이터가 아니라 `SettlementLogic.ApplyLeagueScoreOnlyRule`이며, 대원 경험치 지급 여부만 `SettlementLogic.LeagueScoreOnlyGrantsExperience`(기본 지급) 스위치로 바꾼다 |
| 화면 포커스 딤 정책(현재 owner만) | `UIScreenFocusPolicyData.csv`. 미등록 화면은 `OpenExclusive()` 기본값 |
| 카메라 흔들림 키·강도·쿨다운 | `ScreenShakeData.csv`. 같은 키는 `cooldownMs` 안이면 무시하고, 활성 흔들림보다 낮은 우선순위는 교체하지 않는다. 전투 리플레이는 처치 일격 `HIT_KILL`, 보스 충격 `HIT_BOSS`, 치명타 `HIT_CRITICAL` 순으로 고른다. `UI_ERROR_LIGHT`는 서버가 플레이어 조작을 거부했을 때 현재 화면 루트에 짧게 적용한다. 새 대원 계약 연출은 서류봉투를 다 찢을 때 보라(85~90) 구간이면 `RECRUIT_OPEN_RARE`, 향후 영웅 대원이면 `RECRUIT_OPEN_HERO`(폭발 때 한 번 더)를 연출 루트에 적용한다 |
| 선택형 대화 좌·우 참여자 | `DialogParticipantData.csv`. 같은 `dialogId`의 LEFT·RIGHT 행에 에셋을 채우고 둘 다 `enabled=true`로 켜야 2인 모듈이 활성화된다. 한쪽만 켜면 카탈로그가 거부한다. 현재 `INTRO` 두 행은 재사용 템플릿으로 남기되 둘 다 `false`다. 대사는 `DialogScriptData.speakerSlot`(기존 열 뒤에 추가. 중간에 끼우면 `nextScriptId`/`choiceJson`이 밀린다) |
| 계정 접근성 `displaySettings` | 플레이어 `Resources` 안의 versioned object. `audioSettings`에 섞지 않는다. 던전 지도 랜드마크 토글 `mapLandmarks`(보스 기본 켜짐, 보물상자·제단 기본 꺼짐; 기본값은 `ClientDisplaySettingsLogic`·`PlayerResourceSettingsDomainLogic`의 `NormalizeMapLandmarks`)도 여기에 저장된다 |
| 일반 최상위 화면 전환 | `UITransitionRouteData.csv` 등록 액션은 크기와 무관하게 로컬 순차 교체(`UIMotionPresetData.csv`의 `SCREEN_SWAP_OUT` 후 `SCREEN_SWAP_IN`) 우선. 리그 결산 두 단계(`LEAGUE_MATCH_SETTLEMENT`·`LEAGUE_STANDINGS_TRANSITION`)로 들어가거나 나가는 교체는 더 느린 `RESULT_SWAP_OUT`/`RESULT_SWAP_IN`을 쓴다(2026-10-18). 기존 preset/loadingMode는 호환 필드이며 전체 로딩 표시 조건이 아님 |
| 탐험 던전 선택↔대원 선택 책장 넘김 | `UIMotionPresetData.csv`의 `PAGE_TURN_OUT`·`PAGE_TURN_IN`(넘김음 `UI_PAGE_FLIP`). 탭 내용 등장 `TAB_CONTENT_IN`, 탭 밑줄 이동 `UNDERLINE_SLIDE`, 재화 증가 강조 `VALUE_PUNCH`도 같은 표 |
| 버튼 공통 눌림·클릭음 분류 | `UIInteractionFeedbackLogic`이 모든 `.ui` 버튼에 `PRESS` 모션과 이름 기반 cue(`UI_CLICK_BACK`/`UI_TAB`/`UI_CLICK_PRIMARY`)를 붙인다. 구매·장착·레벨업 성공음(`UI_PURCHASE`/`UI_EQUIP`/`UI_LEVEL_UP`)과 거부음(`UI_ERROR`)은 `AudioCueData.csv` 행으로 조절한다 |
| UI 모션 preset 수치(재생 채널·시간·easing·scale·alpha·offset·stagger·입력 차단·복원·SFX) | `UIMotionPresetData.csv`. 화면 진입·닫기·팝업·배너·스킬 카드·보상·화면 전환이 모두 이 표만 읽는다. `presetId`는 코드가 이름으로 참조하는 안정 식별자이므로 교체하지 말고 새 행을 추가한다. 새 preset의 시간은 빠름 약 0.12초(눌림·퇴장), 기본 약 0.2초(탭·수치 강조), 느림 약 0.3초(화면·페이지 전환 합계) 세 단계에 맞춰 화면마다 박자가 달라지지 않게 한다. `channels`는 `SCALE`/`SCALE_X`/`SCALE_Y`/`ALPHA`/`OFFSET`을 `|`로 잇고, `easeKind`는 `LINEAR`/`OUT_QUAD`/`IN_QUAD`/`OUT_CUBIC`/`IN_OUT_CUBIC`/`OUT_BACK`만 쓴다. 화이트리스트 밖 토큰·범위 밖 수치·중복 `presetId`는 `DE-DATA UI_MOTION_PRESET_CATALOG_INVALID`로 **카탈로그 전체 로드를 거부**하므로 한 행만 잘못 고쳐도 UI 모션이 통째로 죽는다 |
| 구형 페이지 전환 색 데이터 | `UIMotionColorData.csv`는 데이터셋 호환용으로만 남아 있으며 행은 비활성이다. 현재 모션 실행부에서는 읽지 않는다 |
| 규칙 도감 주제 | `HelpTopicData.csv`: 전투·기여도·탈출 규칙 3개와 스카우트·자동 탐험 규칙 2개로 총 5개. 문구는 `LocaleAdventureData.csv`의 `ui.autobattler.help.*` |
| 규칙 도감 게임 데이터(테마·던전·몬스터·장비·스킬·아이템·상태 효과·사건) | `RuleCodexEntryData.csv`는 **직접 고치지 않는다.** 원본 카탈로그(`ContentThemeData`·`DungeonCatalogData`·`MutationDungeonData`·`MutationRotationData`·`MonsterFullData`·`EquipmentCatalogData`·`SkillCatalogData`·`GrowthItemCatalogData`·`CombatStatusPresentationData`·`EventData`·`EventChoiceData`)를 고친 뒤 `node tools/msw/builders/generate_rule_codex_data.cjs --publish`로 다시 만든다(`--check`는 드리프트 검사, 매니페스트 행·자기 행 수도 함께 갱신). 라벨·값 문구는 `LocaleAdventureData.csv`의 `ui.autobattler.codex.*`. 드롭·사건 가중치·히든 보스 조건은 싣지 않는다 |
| 화면·결과·조언 → 도감 주제 연결 | `ContextHelpBindingData.csv`: 전투 리포트 1개와 스카우트·자동 탐험 도움말 2개로 총 3개 |
| UI·결과·조언·몬스터 SFX cue 정책 | `AudioCueData.csv` (RUID 교체는 `ASSET_EDIT_HERE.md`) |
| 새 대원 계약 연출 소리·문구·그래프 눈금 | 소리는 `AudioCueData.csv`의 도입 `RECRUIT_WHOOSH`, 착지 후 반복 `RECRUIT_HEARTBEAT`, 찢기 `RECRUIT_PAPER_TICK_A/B`·`RECRUIT_TEAR_DONE`, 카드 첫 표시 `RECRUIT_BURST`(03 오케스트라 팡파르 612db5a626d04ae194a4de97b6846c52, 3187ms, 기본 음량 0.55). 모든 등급의 카드 후반은 이 팡파르만 1회 재생한다. 펼침·별·서명·도장·반짝임·추가 보상음은 영입에서 호출하지 않는다. `RECRUIT_PREVIEW_01~10`은 Maker 시연 비교용이다. 문구는 `LocaleCharacterData.csv`의 `ui.recruit.*` 30행(계약서 입단 줄은 `ui.recruit.contract.join`, 원정대명이 이미 `ui.recruit.contract.noun`으로 끝나면 `ui.recruit.contract.join_named`, 이름이 없으면 `ui.recruit.contract.join_default`). 육각형 그래프 최소 눈금·올림 단위는 `UIPresentationRuleData.csv`의 `RECRUIT_RADAR_SCALE_MIN`·`RECRUIT_RADAR_SCALE_STEP`. 등급대 이름·색은 스카우트 잠재력 구간 순서(회색·초록·파랑·보라)를 따르고, 주황과 `ui.recruit.tier.hero`는 향후 영웅 대원 전용이다. 구간별 빛·흔들림·입자 세기는 `RecruitRevealIntroPresenterLogic.BandStyle`이 정한다 |
| 아이템 획득 오버레이 소리·문구 | `AudioCueData.csv`의 `REWARD_OVERLAY_OPEN`(열림)·`REWARD_ITEM_POP`(카드 등장), 최고 등급 EPIC 이상일 때 함께 나는 `UI_REWARD_FANFARE`. 제목·안내 문구는 `LocaleAdventureData.csv`의 `ui.reward_summary.acquire.title`·`.hint`. 닫힘 시간·대기열 수는 `RewardAcquireOverlayLogic`, 등장 시간·카드 수·축소 배율·줄당 장수·배치는 `RewardAcquireCardPresenterLogic` 속성(코드)이다 |
| 보스 사망·토벌 연출 | 보스 사망 유지·페이드·연쇄 폭발 간격·폭발 크기는 `UIPresentationRuleData.csv`의 `BOSS_DEATH_HOLD_SECONDS`·`BOSS_DEATH_FADE_SECONDS`·`BOSS_DEATH_BLAST_INTERVAL_SECONDS`·`BOSS_DEATH_BLAST_SCALE`, 마지막 대폭발 흔들림은 `ScreenShakeData.csv`의 `BOSS_DEATH`(중간 폭발은 `HIT_BOSS`), 폭발 소리는 `COMBAT_KILL_IMPACT`. 마지막 대폭발에 쏟아지는 전체 전리품 아이콘 최대 수는 `BOSS_DROP_MAX_ICONS`, 전리품을 보여 주는 보스 승리 마감 시간은 `BOSS_VICTORY_OUTRO_SECONDS`(줄당 아이콘 수·간격·연속 발사 수는 `PlacementBossDeathPresenterLogic` 속성). 토벌 연출의 조작 가능 시점은 `BOSS_VICTORY_INTERACTIVE_SECONDS`, 소리는 `UI_REWARD_FANFARE`·`REWARD_ITEM_POP`, 문구는 `LocaleAdventureData.csv`의 `ui.boss_victory.*` 10행(보상 줄 제목은 `ui.boss_victory.rewards`). 기여도 줄 수·막대 시간·칩 수는 `BossVictoryPresenterLogic` 속성(코드)이다. 새 `UIPresentationRuleData` 행은 `UIPresentationRuleCatalogLogic.RequiredRuleIds`에도 추가해야 카탈로그가 받아들인다 |
| 던전 지도 라이벌 리타이어 유령 | `UIPresentationRuleData.csv`의 `MAP_RIVAL_GHOST_HOLD_SECONDS`(플레이어에게 져 강제 리타이어한 라이벌 마커가 전투 사망과 같은 유령 상승을 보여 주는 시간, 동작 줄이기 설정에서는 0으로 건너뜀)·`MAP_RIVAL_GHOST_FADE_SECONDS`(그 뒤 마커가 사라지는 페이드 시간) |
| 던전 전투 진입·결과 연출(2026-10-13) | `UIPresentationRuleData.csv`의 `BATTLE_INTRO_SECONDS`(전투 확인 버튼부터 완전히 검어질 때까지 진입 연출 길이, 0.6~4), `BATTLE_INTRO_WAIT_LIMIT_SECONDS`(연출이 끝난 뒤 배치 응답·외형 사전 준비를 기다리는 상한; 응답이 없으면 지도로 복귀하고, 이미 응답했으면 사전 준비만 취소해 기존 배치 진입을 계속함), `DUNGEON_BATTLE_ENTER_COVER_SECONDS`·`DUNGEON_BATTLE_ENTER_REVEAL_SECONDS`(진입 검은 덮개 어두워짐·밝아짐), `DUNGEON_BATTLE_EXIT_COVER_SECONDS`·`DUNGEON_BATTLE_EXIT_REVEAL_SECONDS`(전투 종료 후 지도 복귀 덮개), `BATTLE_RESULT_DELAY_SECONDS`(일반 몬스터·탐험대 전투의 마지막 사망 뒤 배너까지 대기; 승리 시 이 시간의 절반에 드롭 흡수 시작, 현재 2초 대기/1초 뒤 시작), `BATTLE_RESULT_HOLD_SECONDS`(승리/패배 배너 유지 후 복귀 시작). 효과음은 `AudioCueData.csv`의 `BATTLE_INTRO_STING`·`BATTLE_INTRO_SLASH`·`BATTLE_RESULT_VICTORY`·`BATTLE_RESULT_DEFEAT`, 문구는 `LocaleAdventureData.csv`의 `ui.combat.transition.start`·`.victory`·`.defeat`. 보스 전투는 이 배너를 쓰지 않는다 |
| 자동탐험 전투 시작 대기(2026-10-16) | `ExpeditionPresentationRuleData.csv`의 `AUTO_BATTLE_START_HOLD_SECONDS`(기본 1, 0~5초). 자동탐험 전투에서 진입 검은 막이 완전히 걷힌 뒤 대원이 제자리에 서 있는 실제 시간이며, 그 뒤 기존 전투 소개(일반 0.3·기습 0.85·보스 0.9초)와 재생이 시작된다. 0이면 대기 없음. 수동 전투와 공유 보스 실시간 전투에는 쓰지 않는다. CSV는 BOM을 한 번만 두고 줄만 덧붙인다. |
| 실시간 전투 분석 패널(2026-10-13) | `UIPresentationRuleData.csv`의 `LIVE_ANALYSIS_SLIDE_SECONDS`(전투 중 [전투 분석] 패널이 왼쪽에서 밀려 나오거나 접히는 시간, 0.05~2), `LIVE_ANALYSIS_BAR_EASE_SECONDS`(점유율 막대가 최신 수치로 늘고 줄 때 따라가는 시간 상수, 0.02~2). 새 행은 `UIPresentationRuleCatalogLogic.RequiredRuleIds()`에도 있어야 한다. |
| 던전 저체력·보급품 부족 붉은 화면 | `UIPresentationRuleData.csv`의 `LOW_HP_VIGNETTE_WARN_BP`(5000, 평균 50% 미만)·`LOW_HP_VIGNETTE_CRITICAL_BP`(3000, 30% 미만), 단계별 투명도 `LOW_HP_VIGNETTE_WARN_ALPHA`·`LOW_HP_VIGNETTE_CRITICAL_ALPHA`, 위험 단계 맥박 `LOW_HP_VIGNETTE_PULSE_ALPHA`(0이면 끔)·`LOW_HP_VIGNETTE_PULSE_SECONDS`, 전환 속도 `LOW_HP_VIGNETTE_FADE_SECONDS`, 색 `LOW_HP_VIGNETTE_COLOR_R/G/B`. 새 행은 `UIPresentationRuleCatalogLogic.RequiredRuleIds`에도 추가해야 한다. 보급품은 절대 수량 20 미만 WARN·0 이하 CRITICAL(`LowHealthVignettePresenterLogic:Evaluate`)이며 체력 경고가 있으면 체력 단계를 유지하고 체력이 정상일 때만 보급품 단계를 사용한다. 기존 투명도·맥박을 재사용하며 중첩으로 단계를 높이지 않는다. 비네트 그림 RUID는 `tools/msw/builders/lib/low_health_vignette_ui.cjs` |
| 던전 식량 0 깜빡임·식량부족 패퇴 암전 | `UIPresentationRuleData.csv`의 `SUPPLY_BLINK_INTERVAL_SECONDS`(깜빡임 최소 간격)·`SUPPLY_BLINK_INTERVAL_JITTER_RATIO`(간격에 더할 무작위 비율 상한)·`SUPPLY_BLINK_SECONDS`(한 번 감았다 뜨는 시간)·`SUPPLY_BLINK_PEAK_ALPHA`(식량이 막 떨어졌을 때 가장 어두운 검정 투명도)·`SUPPLY_BLINK_PEAK_STEP_ALPHA`(굶은 행동마다 더할 투명도)·`SUPPLY_BLINK_DEPTH_STEPS`(더할 행동 수 상한), 패퇴 암전 `SUPPLY_BLACKOUT_SECONDS`(전체 어두워짐→가운데로 시야 좁힘→완전 암전까지)·`SUPPLY_BLACKOUT_DIM_ALPHA`(처음 고르게 어두워질 밝기, 시야가 좁아지는 동안 가운데 밝기)·`SUPPLY_BLACKOUT_DIM_SHARE`(전체 어두워짐에 쓰는 시간 비율)·`SUPPLY_BLACKOUT_FALL_SHARE`(남은 가운데가 검게 떨어지는 마지막 시간 비율)·`SUPPLY_BLACKOUT_TUNNEL_RADIUS`(시야가 다 좁아졌을 때 남는 원의 바깥 반지름 UI px)·패퇴할 식량 0 이동을 누른 순간 시작하는 예측 암전의 `SUPPLY_ROUT_PREDICT_GRACE_SECONDS`(패퇴 없이 결과가 끝났을 때 되돌리기 전 유예)·`SUPPLY_ROUT_PREDICT_TIMEOUT_SECONDS`(응답 대기 최대)·`SUPPLY_ROUT_PREDICT_CANCEL_FADE_SECONDS`(빗나갔을 때 시야를 다시 여는 시간)·`SUPPLY_BLACKOUT_HOLD_SECONDS`(검정 유지)·`SUPPLY_BLACKOUT_REVEAL_SECONDS`(정산 화면이 드러나는 시간). 새 행은 `UIPresentationRuleCatalogLogic.RequiredRuleIds`에도 추가해야 한다. 식량 0 깜빡임은 느낌만 주도록 투명도 합이 0.4를 넘지 않게 유지한다(`supply_blackout_regression.py`). 패퇴 판정 자체(굶은 행동 4회)는 `ExplorationNumericRuleData.csv`의 `MANUAL_EXHAUSTION_FORCE_ROUT_THRESHOLD`다 |
| 탐험 식량 게이지·식량 소진 안내 | 게이지가 줄고 차는 시간은 `UIPresentationRuleData.csv`의 `EXPLORATION_SUPPLY_GAUGE_SECONDS`(0이면 즉시). 휴식 노드의 식량 회복량은 `ExplorationNumericRuleData.csv`의 `MANUAL_REST_NODE_SUPPLY_GAIN`(2026-10-19부터 탐험대마다 휴식 노드 하나에서 한 번 적용). 휴식 도착 보급 팝업 문구는 `LocaleAdventureData.csv`의 `ui.manual.node_function_choice_rest_supply`, 전술행동 버튼 이름은 `ui.manual.tactical_supply`. 식량이 다 떨어졌을 때의 팝업 문구는 `LocaleAdventureData.csv`의 `ui.manual.175`이고, 팝업 모양은 던전 스킨(`DungeonUISkinLogic.ApplyNoticePopup`)이 정한다 |
| 최초 실행·탐험 진입 일러스트와 팁 | `LoadingScreenData.csv`, `LoadingTipData.csv`, `LocaleAdventureData.csv`의 `ui.loading.*`. 아래 로딩 편집 계약 참고 |
| 로딩 팁 회전 간격 | 없음. `IllustratedLoadingLogic`은 시작 시 한 팁을 선택해 회전하지 않으며, 구 전환 presenter와 함께 `UI_TRANSITION_TIP_ROTATE_SECONDS` 행도 `UIPresentationRuleData.csv`에서 제거됐다 |
| 상황형 조언 trigger·cooldown·복귀 action | `ContextAdviceData.csv`. 본편 `TutorialStepData`와 섞지 않는다 |
| 수동 탐험 사건·선택 결과·미니게임 문구 | `LocaleAdventureData.csv`의 `ui.manual.*`, `ui.minigame.*`. 색 구간 채광 안내·내려치기 버튼은 `ui.minigame.mining_instruction`·`ui.minigame.mining_action`을 사용한다. 기존 `ui.manual.117`·`.118`은 develop의 번역을 보존하며 현재 채광 화면에서는 참조하지 않는다. 준비·판정·타격·경로·회피 문구도 이 표에서 관리하며 Activity presenter와 MiniGame Timing/Hazard Logic에 한국어를 직접 두지 않는다 |
| 상태별 BGM 후보·가중치·음량·페이드 | `BGMTrackData.csv` |
| 메뉴 알림 주황색 점 parent/source 연결 | `NotificationBadgeData.csv` (`DOT` 고정, 시장 결과는 `MENU_SOCIAL`, 새 이벤트·공지는 `MENU_EVENT/EVENT_BOARD_NEW`). 크기·색·버튼 자식 배치는 `ASSET_EDIT_HERE.md` 참조. 이벤트·공지 확인은 접속 중 메모리에만 보관하며, 우편 배송 후 배지는 기존 저장 결과의 캐시 push로 갱신합니다. 배지용 DB 조회·저장은 추가하지 않습니다 |
| 온보딩 21단계·화면·강조 대상·성공 신호·완료 조건 | `TutorialStepData.csv` (온보딩 재시험은 단계가 아니라 운영자 계정 초기화의 TUTORIAL 범위). `title`·`body`는 `LocaleCoreExperienceData.csv`의 `ui.p2.common.tutorial.*` key다. `targetKey=NONE`은 숨은 단계(NAVIGATION 전용, 제목·본문 빈칸 허용)이며 expectedAction이 `OPEN_PRODUCT_HOME`이면 requiredScreen에서 잠시 뒤 자동으로 본부로 보낸다. `OBJECTIVES.CLAIM:<objectiveId>`·`MANAGEMENT.CARD:<characterId>`·`MANAGEMENT.DETAIL:<characterId>`·`LOADOUT.STONE:<skillId>`·`DISPATCH.DUNGEON:<dungeonId>`는 id를 붙이는 동적 대상이다. `MESSAGE:<고정 대상>`(예: `MOVE_NODE`의 `MESSAGE:MANUAL.NODE_ACTIONS` = 야영하기(2026-10-11 이전 노드 기능)·전술행동 버튼 합집합, 2026-10-10 이전 `MANUAL.JOURNAL`)은 강조·어둡게 하기 없이 메시지만 그 대상 바로 위(자리가 없으면 대상 위)에 띄우며 TARGET_CLICK과 함께 쓸 수 없다. `MANUAL.NODE_ACTIONS` 메시지는 2026-10-11부터 노드를 가리지 않도록 버튼 줄 윗변에서 아래로 야영하기 버튼·식량 바를 덮고, 지금 이동할 수 있는 연결 노드마다 금색 테두리를 그린다(노드 위치는 입장마다 달라 코드가 실제 지도에서 찾으므로 CSV에 좌표·경로를 적지 않는다). 마지막 단계 뒤 완료 안내 문구는 `ui.p2.common.tutorial.complete`(본문, `\n` 뒤 마지막 문장은 한 줄에 들어가도록 코드가 글자 크기를 줄인다)·`ui.p2.common.tutorial.complete.title`이다. `targetKey=CONFIRM`은 `completionMode=CONFIRM`과 짝인 가운데 확인 메시지(건너뛰기 대신 [확인], 누르면 다음 단계 저장 후 expectedAction 경로로 이동)이고, `FILM:<HelpOverlayData screenKey>`는 SIGNAL 전용으로 그 도움말 필름을 띄우며 expectedAction은 `HELP_READ:<screenKey>`다(둘 다 2026-10-11). requiredScreen은 `MEMBER_DETAIL|PRODUCT_HOME`처럼 `|`로 여러 화면을 쓸 수 있다. 첫 탐험 던전을 바꾸면 `SELECT_DUNGEON`의 targetKey와 expectedAction(`DISPATCH_DUNGEON_SELECTED:<dungeonId>`)을 함께 고친다. 첫 단계는 `ENTER_EXPEDITION`(신규 계정·계정 초기화 TUTORIAL 범위 초기값)이고, `EQUIP_SKILL_STONE`은 `SKILL_STONE_EQUIPPED` 신호로 완료한 뒤 `SKILL_SYNERGY`(CONFIRM, 확인 시 `OPEN_SCOUT`) → `SEND_FIRST_SCOUT`(대상 `SCOUT.SLOT_1_ACTION`, SIGNAL `SCOUT_STARTED`) → `FINISH_FIRST_SCOUT`(대상 `SCOUT.SLOT_1_INSTANT`, SIGNAL `SCOUT_RECRUITED`) → 마지막 `EXPLAIN_RECRUIT`(대상 `FILM:SCOUT:RECRUIT_INFO`, SIGNAL `HELP_READ:SCOUT:RECRUIT_INFO`)로 끝난다(2026-10-11). 폐지한 `RETURN_HOME_AFTER_EQUIP`·`VISIT_SCOUT` 저장은 `UIPresentationFeatureCatalogLogic.BuildTutorialCatalog` 별칭으로 `SKILL_SYNERGY`에서 재개하므로 별칭을 지우지 않는다. 두 스카우트 단계는 스카우트권·즉시완료권 보유에 기대므로 첫 탐험 업적의 `promotion_speed_ticket_free` 보상을 함께 유지하고, 버튼이 비활성이면 `TutorialFlowLogic.IsScoutLessonDone`이 단계를 건너뛴다. 첫 단계 id를 바꾸면 `PlayerResourceMigrationSupportLogic`·`OperatorCommandLogic`·`PlayerClientSnapshotProjectorLogic`의 초기 stepId도 함께 바꾼다. `MANAGEMENT.DETAIL:<characterId>`는 선택 전 카드, 선택 후 우측 상세 보기 버튼을 가리키며(id가 `FIRST`면 현재 정렬된 갤러리 첫 대원, `OPEN_MAGE_DETAIL`이 사용) 카드 재선택으로 상세 화면을 열지 않는다. 첫 탐험 보상 스킬석을 바꾸면 `CLAIM_FIRST_EXPEDITION`·`SELECT_SKILL_STONE`의 대상 id와 `CLOSE_OBJECTIVES`·`SELECT_SKILL_STONE` 문구를 함께 고친다(장착 대상은 직업과 무관한 목록 첫 대원) |
| 첫 진입 설명(스카우트·이적시장·치료소·던전 선택, 탐험 노드 종류별 첫 도착, 첫 패배) | `FeatureIntroCardData.csv`: `cardKey,screen,helpKey,enabled`. 카드 1개 = 1행이며 cardKey·screen은 각각 한 번만 쓴다. `helpKey`는 `HelpOverlayData.screenKey`로, 첫 진입 때 그 도움말 필름을 그대로 보여 준다(설명 문구는 HelpOverlayData 쪽에서 고친다). 여러 쪽 안내는 `helpKey`에 screenKey를 `|`로 잇는다(빈 칸 금지, 탭마다 한 쪽, 마지막 쪽을 읽어야 확인 저장, 다음 쪽 안내는 `ui.p2.common.help.next_hint`, 2026-10-11). 같은 하이라이트를 여러 쪽으로 넘기기보다 한 필름에 같은 대상 NOTE 여러 행을 두는 편을 쓴다. 예: `LEAGUE_WELCOME`=`PRODUCT_HOME:LEAGUE_WELCOME`은 본부 [리그 진행하기] 첫 누름에 `HeadquartersLeaguePresenterLogic`이 올리는 한 장짜리 필름이며(2026-10-15에 4쪽을 합침), 주제 문구는 `LocaleCoreExperienceData.csv`의 `ui.p2.common.help.league_welcome.page1~4.*`다. screen이 `화면:트리거`인 행은 화면 진입이 아니라 그 장면을 처음 볼 때 여는 필름이며, 트리거를 올리는 코드가 이름을 그대로 쓴다: `MANUAL_DUNGEON:NODE_RANDOM`·`:NODE_FARMING`·`:NODE_REST`·`:NODE_MONSTER`(노드 첫 도착, 노드 종류 묶음은 `ManualNodeGuideLogic.TriggerForNodeType`. 랜덤 노드는 2026-10-11부터 `NODE_RANDOM`이 추첨·`!` 표시를 설명하고, 고정 채광 자리가 사라져 `NODE_FARMING`은 구버전 진행 중 탐험에서만 뜬다. 노드 기능 버튼이 없어져 `NODE_FARMING`·`NODE_MONSTER`의 버튼 설명 행은 `enabled=false`), `:DUNGEON_TIME`(첫 노드 이동, 같은 파일), `:CHOICE_FARMING`·`:CHOICE_REST`·`:CHOICE_MONSTER`(노드 도착 팝업, `ManualExplorationNodeFunctionChoicePresenterLogic.ChoiceTutorialTrigger`. 휴식 노드는 2026-10-11부터 도착 즉시 정비하고 [확인] 하나뿐인 도착 안내를 띄우며, `CHOICE_REST`는 그 안내에서 뜬다. `HelpOverlayData`의 `MANUAL_DUNGEON:CHOICE_REST`는 [확인] ACTION·팝업 창 FRAME·보급품 게이지 FRAME 3행), `:NODE_EVENT`(이벤트 창, `ManualExplorationEventPresentationSupportLogic`), `:ENCOUNTER`(조우 선택창, `ManualExplorationEncounterScenePresenterLogic`), `:TACTICAL`(전술행동 메뉴, `ManualExplorationUILogic`), `:ERASE_TRACE`(보급품 오른쪽 흔적 지우기 토글 첫 누름, `ManualExplorationUILogic`, 2026-10-25), `NODE:PLACEMENT`(첫 전투 배치, `PlacementCombatPresenterLogic`), `REWARD_SUMMARY:PLUNDER`(경쟁 약탈 결과, `RewardSummaryUILogic`), `MANUAL_DUNGEON:FOOTPRINT`(발자국 표식 첫 hover, `ExplorationJournalPresenterLogic.ShowTooltip`)·`MANUAL_DUNGEON:RIVAL_SPOTTED`(다른 원정대 표식 첫 표시, `ManualExplorationMapPresenterLogic.RenderRivals`, 둘 다 2026-10-10), `MANUAL_DUNGEON:BOSS_SIGHTED`(던전 보스 노드 첫 표시, `ManualExplorationMapPresenterLogic.RaiseBossSighting`, 2026-10-11. 보스 설명은 `NODE_MONSTER` 필름에서 옮겼다), `MANUAL_DUNGEON:DEFEAT`(강제 리타이어가 아닌 첫 패배의 부상 안내가 사라진 뒤 부상·리타이어 설명, `ManualCombatOutcomePresenterLogic`, 2026-10-11), `MANUAL_DUNGEON:LOW_HP`(파티 평균 체력이 `UIPresentationRuleData.csv`의 `TUTORIAL_LOW_HP_AVERAGE_BP`(5000=50%) 미만)·`MANUAL_DUNGEON:SUPPLY_EMPTY`(보급품이 처음 0, 둘 다 `ManualNodeGuideLogic.ObserveVitalsPayload`, 2026-10-18), `DUNGEON_EXPEDITION:MUTATION`(던전 선택 변이 탭 첫 누름, `ExpeditionDispatchLifecycleSupportLogic`, 2026-10-18. 이전의 던전 선택 필름 변이 행은 `enabled=false`). 2026-10-18 `NODE_RESOURCE` 카드와 `NODE_RANDOM`·`NODE_FARMING`의 가방 행은 첫 전투 뒤 전리품 설명과 겹쳐 `enabled=false`. 트리거 이름을 바꾸면 그 코드도 고친다. 팝업이 읽히기 전에 닫히면 카드는 확인 표시 없이 대기열에서 빠지고 다음에 그 팝업이 뜰 때 다시 열린다. 계정별 확인 여부는 `tutorialState.seenCards[cardKey]`라 cardKey를 바꾸면 모든 계정에 다시 뜬다 |
| 도움말 필름(? 버튼 위치·강조 대상·설명, 첫 진입 설명 공용) | `HelpOverlayData.csv`: `screenKey,order,rowKind,targetPath,titleKey,bodyKey,enabled`. `rowKind`는 ANCHOR(? 버튼을 그 오른쪽에 둘 기준 엔티티), NATIVE_BUTTON(화면 자체 도움말 버튼이 있어 공용 버튼을 숨김), CALLOUT(강조 대상), ACTION(강조 대상이면서 필름 위에서도 누를 수 있는 버튼. 누르면 그 버튼이 동작하고 필름은 읽음으로 닫힌다. 필름당 하나, `|` 없이 버튼 하나), COVER(설명하지 않는 덮개: 이 엔티티가 보이는 동안 필름을 열지 않고 기다리며, 열린 필름도 닫는다. 던전 팝업 뒤의 지도 설명이 팝업 위에 뜨지 않게 한다. 제목·설명 키는 비운다), LIGHT(테두리·글 없이 밝게만 뚫는 구멍, 설명 자리를 쓰지 않음, 제목·설명 비움), FRAME(글 없는 테두리 하나, 제목·설명 비움), NOTE(구멍·테두리 없이 제목+설명과 화살표로 다른 구멍 안의 대상을 가리킴. 같은 targetPath의 NOTE가 2행 이상이면 그 대상 옆 빈자리에 `order` 순으로 위에서 아래로 한 열로 쌓인다, 2026-10-15), TAG(대상 바로 아래 한 줄 이름, 화살표·테두리 없음, 제목만 쓰고 bodyKey 비움). LIGHT~TAG는 2026-10-10 추가. 런타임 생성 대상(발자국·다른 원정대 표식)은 숨긴 저작 템플릿 경로를 쓰고 코드가 `FeatureIntroCardLogic:RaiseTriggerAt(trigger, 경로, 엔티티)`로 실제 엔티티를 잇는다(필름은 `DynamicTarget`으로 읽는다). 보이는 CALLOUT·ACTION을 `order` 순으로 최대 8개까지 **한 번에** 밝게 뚫고 옆에 제목·설명을 쓴다. 한 screenKey의 CALLOUT·ACTION은 8개 이하로 두고, 같은 screenKey 안의 `order`는 행 순서대로 커져야 한다. `targetPath`는 `/ui/...` 절대 경로이며 `|`로 여러 경로를 이으면 보이는 것들의 합집합 영역을 하나로 강조한다. 경로가 실제 `.ui`에 있는지는 `tools/msw/tests/tooling/tutorial_target_paths.test.cjs`가 검사한다(런타임 복제 칸 `Cell1` 등은 같은 부모의 `CellTemplate`, 런타임에 부모가 바뀌는 기동력 칩은 테스트의 재부착 목록으로 인정). 경로가 존재해도 코드가 항상 숨기는 대상(예: 2026-10-18 정리한 `CommandPanel/InventoryButton`·`ScoutRevealOverlay`, 지침 선택이 숨겨진 자동 탐험 `PrimaryGroup`·`BehaviorGroup`·`TokenGroup` 행은 `enabled=false`)은 강조되지 않으므로, 화면을 바꾸면 해당 행도 함께 고친다. `화면:트리거` 키는 첫 진입 카드 전용 필름이며 ? 버튼으로는 열리지 않는다. 문구는 `ui.p2.common.help.*`이며 규칙이 바뀌면 같은 작업에서 문구도 고친다 |
| 부상 결과·저항·승급 레벨 상한·은퇴 점수와 시설 포인트 | `InjuryOutcomeData.csv`, `CharacterLifecycleRuleData.csv`, `PromotionProgressionData.csv`(`promotion,levelCap,enabled`: 0~4승급 상한 Lv10/20/30/40/50. 경험치 배율 열 없음), `RetirementGrowthRuleData.csv`(`levelScoreMultiplier` 10·`promotionScoreMultiplier` 50), `RetirementRewardRuleData.csv`, `LifecycleFacilityData.csv`의 `facilityPointCost`·`requiredExpeditionLevel`(구간별 필요 원정대 레벨, 0=조건 없음) |
| 여러 도메인이 공유하는 UTC 일·주 단위 | `CalendarRuleData.csv` |
| 던전 목록·노드·연결·그래프 | `DungeonCatalogData.csv`, `DungeonNodeData.csv`, `DungeonEdgeData.csv`, `DungeonGraphData.csv`, `DungeonGraphNodeData.csv` |
| 통합 던전(2026-10-24) | 목록은 `master/live_dungeon_catalog.json`의 `merged` 배열(원본 두 개 `outerSourceDungeonId`·`innerSourceDungeonId`, `grade`·`recommendedPower`는 바깥 원본 값)을 고친 뒤 `generate_content_datasets.cjs --publish`로 `DungeonCatalogData.csv`에 반영한다. 원본 20행은 `dispatchable=false`(삭제·ID 재사용 금지). 그래프 `GRAPH_73_MERGED`(M01~M73, `depthBand` INNER/GATE/OUTER, `layoutKind=MERGED_RING`)는 `node tools/msw/builders/build_merged_dungeon_graph.cjs`(`--check`)로만 다시 만든다. 중간보스 조우는 `DungeonEncounterData.csv`의 `E_MID_BOSS`. 시간 수치는 `ExplorationNumericRuleData.csv`의 `MERGED_TICK_SCALE_BP`(15000)·`MERGED_PORT_OPEN_DIVISOR`(3)·`MERGED_REAR_ENTRY_DELAY_TICKS`(100)·`MERGED_ADVANCE_PARTY_COUNT`(5), 후발대 진입 분산 `MERGED_REAR_ENTRY_SPREAD_TICKS`(100, 진입 틱 앞뒤 절반씩)·진입 노드 최소 거리 `MERGED_REAR_SPAWN_MIN_DISTANCE`(2, 2026-10-25), 중간보스 순찰 반경 `MERGED_MID_BOSS_PATROL_RADIUS`(2)·추격 한계 `MERGED_MID_BOSS_CHASE_RADIUS`(3, 둘 다 자리 기준 링크, 2026-10-26). 이름 문구는 `LocaleAdventureData.csv`의 `dungeon.dun_nlow_*`·`dun_nmid_*`·`dun_nup_*`, 토글은 `ui.dispatch.wave.advance`/`rear`, 지도 표시는 `ui.manual.mid_boss_node`. 배경 그림은 별도 행 없이 테마 하급 행으로 대체된다. 검사는 `node tools/msw/audit_canonical_dungeon_content.cjs` |
| 던전 선택 화면의 지도 배경 RUID | `PresentationAssetData.csv`의 `DUNGEON.<dungeonId>.MAP_BACKDROP` (실제 노드 지도와 공유) |
| 수동 탐험 지도 화면의 던전별 배경 RUID | `PresentationAssetData.csv`와 `PresentationAssetVariantData.csv`의 `DUNGEON.<dungeonId>.MAP_BACKDROP` |
| 광맥·소대 조우·일반 이벤트의 테마 배경/장식/발판 | 두 프레젠테이션 CSV의 UI.SCENE_<variant>.<slot> 35키. FOREST/LAVA/CANYON/SNOW_FOREST/RUINS의 5변형. 설원 B 제거, 설원 이벤트도 A 사용. 숲·용암·설원 A를 보존하고 협곡·유적을 재구성했다. 연속 암반 11개+평평한 윗면 12개로 돌무더기 바닥을 교체했다. 지도 MAP_BACKDROP와 별도이며 배치는 ASSET_EDIT_HERE.md 참조 |
| 수동 탐험 행동·테마·난이도·런타임·결과 보고서 | `Exploration*Data.csv` 계열 (`ExplorationNumericRuleData.csv`의 `MANUAL_*`, `REPORT_*` 규칙 포함) |
| 던전 순차 개방 기준 기여도 | `ExplorationNumericRuleData.csv`의 `DUNGEON_UNLOCK_BOSS_CONTRIBUTION_BP`(현재 3000bp=30%, 허용 1~10000). 직전 던전 MAIN 보스 영수증의 내 원정대 `displayBp`가 이 값 이상이고 정상 탈출하면 다음 던전이 열린다. 개방 순서는 `DungeonCatalogData.csv`의 `gradeOrder`→`recommendedPower`→`dungeonId`(화면 정렬과 같음)로 계산하며 따로 적지 않는다. 2026-10-24부터 사슬은 `dispatchable=true` 행(통합 던전 15개)이고, 원본 20행의 기록은 안쪽 원본 처치 인정·바깥 원본 개방 승계로만 쓰인다. 같은 클리어 기록(그 던전 자체)은 일반 던전 자동탐험 허용 조건이기도 하다(2026-10-18, 리그 제외). 잠김 문구는 `LocaleAdventureData.csv`의 `ui.dispatch.locked`·`ui.dispatch.locked_error`, 자동탐험 클리어 필요 문구는 `ui.dispatch.auto_clear_required`, 도움말 필름 문구는 `LocaleCoreExperienceData.csv`의 `ui.p2.common.help.dungeon_expedition.unlock.*`(HelpOverlayData DUNGEON_EXPEDITION order 10 NOTE) |
| 자동 탐험 점수·지시·임계 구간·결정 튜닝 | `AutoDirectiveData.csv`(지시 ID·점수 프로필·목표·노드 점수), `AutoExplorationScalarRuleData.csv`(라이벌 패배 회복 목표 `CAMP_TARGET_HP_PERCENT`, 야영 폐지(2026-10-24) 뒤 읽지 않는 호환용 `CAMP_START_HP_PERCENT`/`_BOLD`·`CAMP_CLOSURE_MARGIN_TICKS`, 막힌 첫 칸 회피 `BLOCKED_HOP_AVOID_TURNS`, 흔적 조우 보정 `TRACE_WOUNDED_ATTACK_SCORE`·`TRACE_HEALTHY_RETREAT_SCORE`, 매복 대기 `PARTY_HUNT_RECHECK_TICKS`(2026-10-24 AI 대기 폐지로 읽지 않음, 행은 호환용), 균형 운용 보스 도전 전투력 `BALANCE_BOSS_STRONG_POWER_BP`(14000=권장 1.4배)·보스 재확인 간격 `BALANCE_BOSS_RECHECK_TICKS`, AI 기질(2026-10-24) `AI_BOLDNESS_ATTACK_SPAN`(조우 공격·후퇴 점수 폭 20)·`AI_RIVAL_ATTACK_BONUS`(AI끼리 조우 공격 +5)·`AI_BOLDNESS_RETREAT_HP_SPAN`(HP 복귀 기준 폭 20%p)·`AI_BOLDNESS_RECKLESS_MIN`(부상 탈출을 생략하는 대담함 85 이상)·`AI_BOLDNESS_RISK_SPAN`(몬스터 경로 위험 폭 50%), AI끼리 공격에 후퇴로 답한 소대가 빠져나갈 확률 `AI_MEETING_RETREAT_ESCAPE_BP`(7000) 포함. 행을 추가·삭제하면 `DataSetManifestData.csv`의 EXACT 행 수와 `AutoExplorationPolicyScalarSchemaSupportLogic` 필수 ID 목록을 같이 고친다), `AutoExplorationBandRuleData.csv`(이웃 노드 해골 0~3 → 경로 진입 위험 `DANGER_SKULL_ENTRY_RISK` 4/14/30/60 포함, 행 수를 바꾸면 매니페스트 EXACT와 `GetExpectedBandCounts`를 같이 고친다), `AutoExplorationScoreRuleData.csv`(조우 상황 보정 `ENCOUNTER_CONTEXT`, 생존 포트 점유 `SHELTER_HELD` 포함) |

`CAMP_TARGET_HP_PERCENT`(현재 95)은 패배 기록이 있는 활성 AI 라이벌의 회복 완료 기준에도 사용합니다. 라이벌은 평균 대신 각 대원의 HP를 검사하고, 대원별 목표는 이 기준과 `MANUAL_INJURY_LIGHT_HEAL_CAP_BP`·`MANUAL_INJURY_HEAVY_HEAL_CAP_BP`의 해당 회복 상한 중 작은 값이다(현재 정상 95%·경상 80%·중상 50%). 부상 없는 대원의 목표는 낮추지 않으며, 회복 중에는 파밍·추격과 기존 기능 대기보다 안전한 후퇴와 휴식 노드 진입 회복을 우선합니다(2026-10-24 야영 폐지로 WAIT 회복 없음). `CAMP_START_HP_PERCENT`·`CAMP_START_HP_PERCENT_BOLD`·`CAMP_CLOSURE_MARGIN_TICKS`는 야영 폐지 뒤 읽지 않는 호환용 행입니다. 별도 패배 회복 확률이나 새 행동권은 추가하지 않습니다.

지도 보스의 교전 배지 문구는 `LocaleAdventureData.csv`의 `ui.manual.boss.engaged`(KO `교전 중`, EN `In combat`)에서 관리하며 `ContentLocaleKeys.csv`에 같은 키를 등록합니다. 교전 여부는 서버 공유 보스 상태의 투영 값으로 결정하고 CSV에서 임의로 켜지 않습니다.
| 챔피언스·레거시 비동기 매칭 한도·밴드·기본 NPC 편성 | `SnapshotMatchRuleData.csv`(`DEFAULT_PROFILE_COMBAT_PERCENT` = 기본 NPC 프로필 생성 상대의 전투 스탯 보정 %, 표시 전투력은 목표값 유지; 일반 탐험·리그 V3 AI는 이 보정을 사용하지 않음), `SnapshotBandScaleData.csv`, `SnapshotBandSlotData.csv`, `SnapshotNpcMemberData.csv` |
| 탐험 리플레이 좌표·속도·타이밍·공통 popup/toast·HP 슬롯·몬스터 fallback 에셋·편성/선택 색상 | `ExpeditionPresentationRuleData.csv`, `ExpeditionUnitLayoutData.csv`, `ExpeditionPresentationColorData.csv` |
| 수동 탐험 화면 테마·선 굵기·색·캐릭터 좌표·미니게임 조작 판정·경로·연출 수치 | `ManualPresentationRuleData.csv`, `ManualThemeColorData.csv`, `ManualActorLayoutData.csv`, `ManualMiniGamePatternData.csv`, `ManualStyleColorData.csv` |
| 수동 탐험 지도 어둠·소대 빛(표시 전용) | `ManualPresentationRuleData.csv`의 `MAP_FOG_CELL_SIZE`(격자 칸, 경계 부드러움 폭)·`MAP_FOG_ROW_BLEED`(Solid 행·상하 띠의 위아래 겹침, 각 0.5 UI px; 소수점 이동 이음매 방지. 거의 불투명한 어둠에만 쓰며, 반투명한 소대 빛 그림자 띠는 겹치면 진한 줄이 생기므로 겹치지 않고 가장자리 피벗으로 원과 정확히 맞닿는다)·`MAP_FOG_SPARE_CELLS`(모양별로 화면 밖에 미리 켜 둔 예비 칸 수; 새 복제 칸은 첫 프레임에 안 그려지므로 걷는 중 깔리는 칸은 가장 오래된 예비분부터 꺼냄)·`MAP_FOG_EXPLORED_RADIUS`(지나온 노드·길 주변 공개 반경)·`MAP_FOG_CURRENT_RADIUS`(지금 노드 주변)·`MAP_FOG_LIGHT_RADIUS`(소대 빛)·`MAP_FOG_LIGHT_BREATH`/`_SECONDS`(빛 숨쉬기)·`MAP_FOG_WALK_STAMP_STEP`(이동 중 공개 간격)·`MAP_FOG_NODE_DIM_ALPHA`(지나온 노드 투명도)·`MAP_FOG_FAR_EXTENT`; 색은 `ManualStyleColorData.csv`의 `MAP_FOG_DARK`(미탐험)·`MAP_FOG_SHADOW`(빛 밖 탐험 지역)·`MAP_FOG_TORCH`(빛 번짐)·`EDGE_EXPLORED`(지나온 간선). 저장 데이터와 서버 공개 범위에는 영향 없음 |
| 수동 탐험 지도 난투 먼지(표시 전용) | `ManualPresentationRuleData.csv`의 `MAP_BRAWL_JIGGLE_HZ`(먼지 들썩임 속도)·`MAP_BRAWL_JIGGLE_PX`(밀치는 거리)·`MAP_BRAWL_PULSE`(부풂 비율)·`MAP_BRAWL_FLASH_SECONDS`(칼 섬광 간격)·`MAP_BRAWL_FLASH_X_SPREAD`/`_Y_MIN`/`_Y_SPREAD`(섬광이 뜨는 범위); 색은 `ManualStyleColorData.csv`의 `MAP_BRAWL_DUST`·`MAP_BRAWL_FLASH`. 표시 시간은 승리 소대 행동 정지 `MANUAL_RIVAL_COMBAT_ACTION_DELAY_TICKS`(ExplorationNumericRuleData)를 따른다. 저장 데이터에는 영향 없음 |
| 몬스터·조우·던전별 이벤트·히든 보스·함정 | `MonsterFullData.csv`, `DungeonMonsterPoolData.csv`, `MonsterEncounterPoolData.csv`, `MonsterDropData.csv`, `DungeonHiddenBossPoolData.csv`, `EventData.csv`, `EventChoiceData.csv`, `EventPoolData.csv`, `TrapData.csv` |
| 전투 시뮬레이션 한계·장비 투영·피해 공식·snapshot 기본 스탯·던전/월드 몬스터·월드 공격 기본값·단위 변환·역할 별칭 | `CombatRuntimeRuleData.csv`, `CombatRoleAliasData.csv` |
| 마나석 자동 환전 | `SettlementRuleData.csv`의 `MANA_STONE_EXCHANGE_RATES` (하급/중급/상급 100/1,000/10,000 메소). 보전율 적용 후 수량을 환전하고 cargo 영수증으로 환전 수량을 보존한다. 마나석은 경험치를 주지 않는다 |
| 상위 등급 마나석 추가 드롭 | `ExplorationNumericRuleData.csv`의 `MANA_STONE_GRADE_UP_DROP_CHANCE_BP` (현재 80bp, 허용 0~500bp). 일반 전투 마나석 묶음 드롭 확률은 `MANUAL_ITEM_BATTLE_MANA_DROP_CHANCE_BP` (현재 0 = 묶음 드롭 비활성, 몬스터 개별 드롭으로 대체). 값을 다시 켜면 하급/중급 몬스터 대상이며 보상 감쇠 전투는 제외 |
| 정산·활동 경험치 | `SettlementRuleData.csv`, `SettlementProgressionGradeData.csv`, `SettlementRewardData.csv` |
| 계수 자원·상점·entitlement 검증·월정액·보상 | `ResourceLedgerData.csv`, `ShopProductData.csv`, `EntitlementProductData.csv`, `EntitlementPolicyData.csv`, `CommerceRuleData.csv`, `ChampionsRewardData.csv` |
| 신규 계정 시작 메소 | `PlayerResourceRuleData.csv`의 `STARTING_GOLD`(현재 20000, 필수 행). 시작 대원 3명의 역할·고유스킬은 `StarterRosterData.csv`(`uniqueSkillId`는 `UniqueSkillEvolutionData`의 1차 stageSkillId만 허용, 잠재력 75는 sortOrder 첫 행) |
| 탐험 에너지(자연 회복 상한·회복 간격·출격 비용) | `PlayerResourceRuleData.csv`. `HIGH_ASCENSION_CORE_PITY_FAILURES`는 구 카탈로그 검증 호환값으로만 남고 실제 지급에는 사용하지 않음 |
| 밸런스 검증 목표 | `BalanceTargetData.csv`. `DAILY_NORMAL_REWARD_RUNS`는 자연 회복의 탐험 환산량(현재 24회분/일)이며 실제 완료 횟수나 일일 제한이 아님. 식별자는 유지하고 `unit=RUN_EQUIVALENTS_PER_DAY`로 구분. 다른 확률·성장·저축 목표는 실측값이 아니며 부록 08의 검증 조건 참고 |
| 기간 임무의 탐험 실적 | `ObjectiveDefinitionData.startUtcMs/endUtcMs`는 서버 결산 시각 기준 시작 포함·종료 제외. 이벤트 시작 전 평생 누적 횟수로 기간 목표를 채우지 않음. LiveOps 게시 일정 자체가 탐험 보상 배율을 만드는 것은 아님 |
| 연맹 규칙·임무·상점·전쟁 | `Alliance*Data.csv` 계열 |
| 챔피언십 일정·트랙 A/B·명단·매칭·라운드·점수·보상 | `Champions*Data.csv` 계열 |
| 이적시장 가격·시간·입찰·NPC 생성 | `MarketRuleData.csv`, `MarketNpcArchetypeData.csv` |
| 시스템 매물 스킬·레벨 | 신규 시스템 대원은 `skillSlots.slot1~5`가 모두 빈 문자열이고 `UniqueSkillEvolutionData`의 생성 가능한 후보에서 차수마다 고유스킬 1개를 독립 추첨한다. `PromotionProgressionData`의 이전 상한 +1 ~ 현재 상한과 archetype 레벨 범위를 교차해 생성하며, Lv11은 1~2차·Lv40은 1~4차다. 현행 생성 범위 Lv4~30은 유지한다. `skillCountMin/Max`는 0이며 구형 컬럼 `skillCandidateGrade`·`uniqueLevelByPromotionJson`과 `DAILY_SKILL_*` 규칙 키는 호환을 위해 남기되 신규 슬롯/획득 개수를 결정하지 않는다. 이미 저장된 매물(입찰 중인 구형 유저 방출 매물 포함)은 보유 스킬·숙련도를 유지한다. 2026-10-21부터 신규 매물은 시스템 대원뿐이다. |
| 이적시장 환불 일괄 수령 크기 | `PersistenceDomainData.csv`의 Resources `warnBytes=24576`는 묶음 목표, `maxBytes=30720`는 단건을 포함한 저장 차단 상한이다. 지급 로직의 실제 직렬화 크기로 나누며 시장 미수령 권리나 ACK 전 영수증을 지워 크기를 맞추지 않는다. |
| 이적시장 신규 입찰·영수증 예산 | 같은 Resources warnBytes 안에 신규 차감 의도를 넣어 결정/ACK 여유를 남긴다. 완료·ACK된 financialOps도 개수·바이트 FIFO 정리 대상이며 미완료 입찰·공유 ACK 대기 기록은 정리하지 않는다. 최대치를 올려 적체를 숨기거나 운영 기록을 수동 삭제하지 않는다. |
| 이적시장 대기·경매·페이지 정책 | 2026-10-21부터 유저 방출 매물이 없어 `USER_LISTING_MS=604800000`·`AUCTION_MS=86400000` 행은 코드가 읽지 않는다. 카탈로그 행 수와 매니페스트 최소 행 호환을 위해 지우지 말고 그대로 둔다(값을 바꿔도 효과 없음). `PUBLIC_LISTING_MAX_ROWS=24`는 서버 페이지의 최대 크기와 구형 응답 상한이며 시장 전체 매물 수 제한이 아니다. 현행 화면은 페이지당 6행을 요청한다. |
| 이적시장 방출 보상·신규 시작가 | `MarketRuleData.csv`의 `RELEASE_PAYOUT_*`가 `n = clamp(1000 + 5S, 1500, 200000)`을 정의한다. 시작가는 코드에서 정확히 `2n`으로 계산하며 별도 시작가 상수는 없다. `2 × RELEASE_PAYOUT_MAX <= BID_AMOUNT_MAX`를 유지한다. 방출 보상은 방출 시 지급하고, 시작가 `2n`은 시스템 매물에 적용한다. 기존 등록 가격은 재계산하지 않는다. |
| 이적시장 목록 열·짧은 출처·최소 입찰가·정책 문구 | `LocaleEconomyData.csv`의 `ui.market.column_*`, `ui.market.source_*_short`, `ui.market.minimum_bid`, `ui.market.policy_compact`와 `ContentLocaleKeys.csv` |
| 이적시장 입력·복구 안내 | 같은 두 표의 `ui.market.bid_range`, `ui.market.own_listing`, `ui.market.bid_limit`, `ui.market.invalid_bid`, `ui.market.request_retry` 6개 언어 문구. 금액 상한은 새 상수가 아니라 공개 DTO로 전달되는 기존 `MarketRuleData.BID_AMOUNT_MAX`를 사용한다. |
| 플레이어 저장 key·스키마·크기·보존 정책 | `PersistenceDomainData.csv`의 `warnBytes`/`maxBytes` (바이트) 및 필수 `lifecyclePolicy`. 현재 PlayerCore schema 2는 65536/131072, ActiveRun 163840/196608, Inventory 65536/131072, PendingJobs 49152/65536 |
| 탐험 기록 저장 별칭 | RunHistory의 `codecId`는 `RUN_HISTORY_ROWS_1`, 논리 schema 1·최근 20건·저장 경고/최대 24576/30720바이트다. 행 압축 형식은 기존 `RUN_HISTORY_TEXT_KEYS_1` 별칭 사전을 재사용한다. `PersistenceCodecAliasData.csv`의 해당 68행은 고정 사전이므로 기존 순서·속성 이름을 변경하지 않는다. 전체 별칭 매니페스트는 1207행 EXACT(쓰기 비활성 `ACTIVE_RUN_TEXT_KEYS_5` 268행 포함)이며 새 코덱 등록 시 선언도 함께 검증한다 |
| ActiveRun 저장 별칭 | 현재 `ACTIVE_RUN_TEXT_KEYS_4`는 254행이다. 기존 v3 213개 순서에 41개를 추가했으며 v2/v3의 원래 행·지문을 수정하지 않는다. v3는 CODEC_UPGRADE로 읽고 새 writer만 v4를 사용한다. 논리 schema·경고/차단 크기·보상·행동 단위는 변경하지 않는다. 같은 codecId의 사전을 바꾸면 기존 저장본을 거절하므로 필드 확장은 새 버전으로 도입한다 |
| 플레이어 자동 저장·서버 로드 재시도·클라이언트 로드 polling·자동 탐험 snapshot 보존 | `PersistenceRuntimePolicyData.csv` |
| 완료(수령·취소)된 시설 작업 보존 건수 | `PersistenceRuntimePolicyData.csv`의 `LIFECYCLE_FINISHED_JOB_HISTORY_MAX`(20, 1~1000). 진행 중·미수령 작업과 기록 이관 전 은퇴 작업은 값과 무관하게 지우지 않는다 |
| 계정당 교관 보유 한도 | `SkillSystemRuleData.csv`의 `RETIREMENT_INSTRUCTOR_CAPACITY`(20). 보유 교관 + 진행 중 은퇴 기준이며, 낮춰도 이미 보유한 교관은 지우지 않는다 |
| 공유·이적시장 저장소 이름, 이적시장 상태 key, payload/CAS/조회 안전 한도 | `SharedStoragePolicyData.csv` |
| 이적시장 저장 호환성 | 기존 `DungeonExplorersTransferMarket`·`market:v1` 주소는 유지한다. 큰 논리 상태는 코드의 `MARKET_PARTS_1` 물리 코덱으로 분할하고 원본 v1 백업을 보존한다. CSV에서 상태 key를 바꾸어 용량 문제를 피하지 않는다. 분할 후 롤백도 이 코덱 reader를 유지해야 한다. |
| RPC 함수별 제한·선언 Logic 매핑 | `RequestRateLimitData.csv` (functionName, logicName, maxCalls, refillPerSecond) |
| 이적시장 페이지 RPC 등록 | `RequestQueryTransferMarketPage`는 `GameRequestBridgeMarketLogic`의 조회 요청이다. 현재 `RequestRateLimitData`는 179행(2026-10-21 승급 성격 선택 RPC 제거 반영)이며 `DataSetManifestData.csv`의 EXACT도 179로 맞춘다. RPC를 추가·삭제하면 두 값을 같은 변경에서 고친다. |
| 튜토리얼 대상 재시도·타임아웃 | `UIPresentationRuleData.csv`의 `TUTORIAL_TARGET_RETRY_SECONDS`, `TUTORIAL_TARGET_TIMEOUT_SECONDS`. 첫 접속 시작 확인 실패·운영 스위치 미확인 시 재시도 간격은 `TUTORIAL_GRANT_RETRY_SECONDS` |
| 첫 안내 탐험 휴식 노드 거리 | `ExplorationNumericRuleData.csv`의 `TUTORIAL_REST_MAX_START_HOPS`(기본 2, 1~4). 튜토리얼이 `FINISH_FIRST_RUN`을 지나기 전 수동 탐험에서 휴식(PORT) 노드 하나를 시작 노드에서 이 칸 수 이내로 옮긴다. 옮긴 휴식 노드도 다른 휴식 노드와 `DUNGEON_RUNTIME_REST_MIN_GRAPH_DISTANCE` 간격을 최대한 유지한다(2026-10-20) |
| 던전 안 부상 대원 HP 회복 상한 | `ExplorationNumericRuleData.csv`의 `MANUAL_INJURY_LIGHT_HEAL_CAP_BP`(경상 8000=최대 HP 80%)·`MANUAL_INJURY_HEAVY_HEAL_CAP_BP`(중상 5000=50%). 휴식·야영·매복·이벤트 회복, 패배 후 HP 하한, 전투 중 회복 스킬·지속 회복에 적용하고 이미 높은 HP는 깎지 않는다. 생명의 샘 완전 회복만 예외. 필수 행이라 누락 시 카탈로그가 거부된다. 내 탐험대와 라이벌에 똑같이 적용하며, 회복할 수 없는 구간은 맵 좌측 패널·전투 체력바에 회색 빗금으로 그린다(빗금 색·간격은 `HpBarInjuryCapPresenterLogic` 코드) |
| 부상 대원 능력치 감소 | `CharacterLifecycleRuleData.csv`의 `lightInjuryPowerBp`(현재 10000=감소 없음, 2026-10-17 이전 9000)·`heavyInjuryPowerBp`(7000). 대원 스냅샷의 최대 HP·공격력·마법력·매칭 전투력에 곱한다. 경상은 던전 밖에서 자연 회복되어 계정에 남는 경우는 이전 저장뿐이며, 던전 안 부상 효과는 위 회복 상한만이다. `heavyInjuryPowerBp ≤ lightInjuryPowerBp ≤ probabilityScale`이어야 한다 |
| 패배 시 리타이어 조건 | 코드 정책(데이터 아님). 2026-10-17부터 시작한 탐험은 `combatDefeatPolicy.retireOnAnyInjury=true`로 고정되어, 부상(경상·중상) 대원이 한 명이라도 있는 상태에서 다시 패배하면 리타이어한다. 경험치·골드 보전율은 `MANUAL_FORCED_ROUT_RETAINED_REWARD_BP`(3000). 아이템은 코드 정책 `combatDefeatPolicy.failureCargoMode="TOP_SLOT"`(2026-10-17부터 시작한 탐험)으로 리타이어·보급 고갈·폐쇄 타임아웃 때 가방 맨 위 왼쪽 한 칸만 전량 반출한다. 보급 고갈의 경험치 비율은 `MANUAL_EXHAUSTION_RETAINED_REWARD_BP`(3000) |
| 탐험대 간 전투 보급 증감 | `ExplorationNumericRuleData.csv`의 `MANUAL_RIVAL_WIN_SUPPLY_GAIN`(50, 승자 최대 보급에서 멈춤)·`MANUAL_RIVAL_LOSS_SUPPLY_LOSS`(20, 0에서 멈춤). 2026-10-20부터 시작한 탐험의 `rivalPlunderPolicy`에 고정되고 그 전 탐험은 아래 `MANUAL_PLUNDER_SUPPLY_BP` 이전을 유지한다. 픽스처 `DomainFixtureData.csv`의 `PLUNDER_*` 기대값(`winnerSupplyGain`·`loserSupplyLoss`)도 같이 맞춘다 |
| 매복하기·정찰하기·흔적 지우며 이동 보급 소모 | `ExplorationNumericRuleData.csv`의 `MANUAL_TACTICAL_ACTION_SUPPLY_COST`(4). 흔적 지우며 이동은 이동 보급에 이 값을 더한다. 자동 탐험·AI의 `AMBUSH`에도 적용된다(`WAIT`·`REMOVE_TRACE` 명령은 2026-10-25 폐지, `MANUAL_WAIT_TRACE_REDUCTION`·`MANUAL_REMOVE_TRACE_*` 행은 읽지 않음). 도움말 문구(`LocaleCoreExperienceData.csv`의 `ui.p2.common.help.tactical.*.body`)에 숫자가 적혀 있으니 같이 고친다 |
| 탐험대 간 전투 약탈률 | `ExplorationNumericRuleData.csv`의 `MANUAL_PLUNDER_SUPPLY_BP`(10000, 승자 최대 보급 상한까지, 2026-10-20 이전에 시작한 탐험만)·`MANUAL_PLUNDER_ITEM_BP`(10000=운반 아이템 전부, 2026-10-17 이전 5000). 탐험 시작 시 `rivalPlunderPolicy`로 고정되어 진행 중 탐험은 이전 비율을 유지한다. 픽스처 `DomainFixtureData.csv`의 `PLUNDER_*` 기대 수량도 같이 맞춘다. 노드 전리품 규칙 탐험(2026-10-22~)은 두 비율을 쓰지 않는다(약탈 없음, 승패 고정 보급 `MANUAL_RIVAL_WIN_SUPPLY_GAIN`·`MANUAL_RIVAL_LOSS_SUPPLY_LOSS`만 적용) |
| 일반 전투 패배(몬스터·라이벌) 후퇴 칸 수 | `ExplorationNumericRuleData.csv`의 `MANUAL_DEFEAT_PUSHBACK_HOPS`(기본 2, 1~2). 탐험 시작 시 `combatDefeatPolicy.defeatPushbackHops`로 고정되어 진행 중 탐험에는 바뀐 값이 적용되지 않는다. 2는 보스 패배와 같은 2칸 후퇴(공유 보스 노드 제외, 경유 노드 발자국 포함), 1은 이전 1칸 규칙. 보스 패배는 이 값과 무관하게 2칸 우선. 리타이어되는 패배는 후퇴하지 않는다 |
| DATA route의 최소 전환 유지 시간 | `UIPresentationRuleData.csv`의 `UI_TRANSITION_DATA_HOLD_SECONDS` |
| UI 모션 틱 간격·배너/스킬 카드 유지 시간·숫자 카운트업 시간 | `UIPresentationRuleData.csv`의 `UI_MOTION_*` 행. 틱을 코드 리터럴로 두지 않으므로 저사양 대응은 이 값으로 조절한다 |
| UI 문구와 번역 | 도메인별 `Locale*Data.csv` 8개(key prefix로 파일 결정)와 `ContentLocaleKeys.csv` |
| 서버가 생성하는 우편·소대명·판정 문구 | `SystemTextData.csv` |
| RUID와 렌더러 계약 | `ASSET_EDIT_HERE.md` |

저장 항목 추가 시 `lifecyclePolicy`를 반드시 지정합니다(`PRESERVE`/`SELECTIVE`/`RESET`/`DRAIN`/`REVIEW`). 보존 여부가 미정이면 `REVIEW`로 두며, 정책 누락은 서버 준비 검증을 실패시킵니다. 분류만으로 리셋은 실행되지 않습니다. 상품 ID·저장 키·기존 codec alias는 출시 후 재사용하거나 재해석하지 않습니다. 유료 차원 결정의 과거 지급량은 현재 상품 CSV가 아니라 `PlayerCore.paidCrystalLedger` 및 `PaidCrystalV1:*` 영수증이 정본입니다. 자세한 이관·확장 규칙은 [저장 확장 계약](../../../../Docs/GDD_Appendices/02_DB_Table_Spec.md#43-영구-결제-증거와-저장-확장)를 참조합니다.

`SharedStoragePolicyData.csv`의 `MARKET_MAX_CAS_RETRIES`는 충돌 시 애플리케이션이 다시 시도할 운영값입니다. 반면 `MARKET_STORAGE_NAME`과 `MARKET_STATE_KEY`는 영구 데이터 주소 계약이므로 출시 후 단순 이름 교체처럼 바꾸면 안 됩니다. 새 주소로 데이터를 먼저 이관하고 같은 배포에서 값을 바꿉니다. MSW DataStorage 결과 코드 `1000002`(미존재), `2000000`(충돌)은 플랫폼 프로토콜 계약이라 이 CSV의 운영값으로 넣지 않습니다.

`PersistenceRuntimePolicyData.csv`는 플레이어 저장 payload 형식과 분리된 운영 정책입니다. `AUTOSAVE_*`와 `LOAD_RETRY_*`는 서버 저장·로드, `CLIENT_LOAD_POLL_*`은 서버가 클라이언트 DTO로 투영하는 최초 로드 polling, `AUTO_SNAPSHOT_*`은 자동 탐험 상세/요약 보존을 소유합니다. `schemaVersion`, DataStorage 결과 코드, 안정 저장 key는 이 표에서 바꾸지 않습니다.

신규 live 자동 탐험의 진행 체크포인트·전투 이력은 `ExplorationCheckpointStorageLogic`의 별도 키에 저장하며, `PendingJobs`에는 참조만 둡니다. 큰 정산 기록은 schemaVersion=3 manifest로 이 분할 본문을 참조합니다. 코드의 290000바이트 전투/단일 정산 기준과 청크당 280000바이트·최대 8개 한도를 도메인 CSV나 `AUTO_SNAPSHOT_*` 보존 일수로 바꿀 수는 없습니다. 키·버전·복원·정리는 [DB 명세](../../../../Docs/GDD_Appendices/02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트)를 따릅니다. 같은 시드의 재계산은 저장된 전투 복원의 대체 경로가 아닙니다.

수동 전환 버튼과 자동 진행 상태 문구는 `LocaleAdventureData.csv`의 `ui.auto.takeover`·`ui.auto.takeover_pending`·`ui.auto.live_running` 및 `ContentLocaleKeys.csv`가 소유합니다. 새 자동 진행의 요청·복구 간격은 현재 `LiveAutoExplorationUILogic`과 `LiveAutoExplorationApplicationLogic` 코드에 있으며, 기존 `UIPresentationRuleData`의 완료 리플레이 간격과 구분합니다.

상점 문구의 기존 예외인 개척 패키지(`CASH_STARTER_WEAPON`)는 일반 `shop.product.*` 대신 실제 `ShopUILogic.ProductCopy`의 `ui.shop.starter.*` 이름·지급 안내·구매 가능/구매 완료 설명을 함께 유지한다. 검사기는 양쪽 구매 상태 키를 모두 요구하며 다른 상품의 일반 키 규칙은 바꾸지 않는다.

## 계수 자원 원장 — 새 아이템 추가·상점 등록·복구

세는 자원은 전부 `ResourceLedgerData.csv` 한 표에 있습니다. 예전에는 지갑 재화 표와 창고 아이템 표가 따로 있었고 메소는 어느 표에도 없었기 때문에, 기능마다 "이 ID가 어느 통에 들어가는지"를 다시 판단해야 했고 틀려도 조용히 넘어갔습니다. 지금은 원장이 그 답을 소유하고, 기능은 ID와 수량만 씁니다.

두 열의 역할이 다릅니다.

- `store` — **물리 저장 위치**. `GOLD`(Resources의 단일 정수) / `WALLET`(Resources의 맵) / `STACKABLE`(Inventory의 맵) 셋뿐입니다. 세 통이 합쳐지지 않은 이유는 유료 재화가 2단계 결제를 쓰고, Inventory payload에는 장비 인스턴스가 같이 있어서 메소가 바뀔 때마다 다시 쓰면 안 되기 때문입니다.
- `category` — **의미 태그**. `CURRENCY`·`CONSUMABLE`·`TICKET`·`COSMETIC`·`MATERIAL`·`GROWTH_STONE`·`ENGRAVING`·`LEGACY`. 이 표를 사람이 훑을 때 정렬·필터하는 열이고, 창고 stackable 투영이 행마다 그대로 넘겨받습니다. 화면을 이 태그로 묶는 기능은 아직 없습니다 — 태그로 조회하는 코드가 생길 때 인덱스를 추가합니다. 값을 바꿔도 지급·소모 라우팅에는 영향이 없습니다(라우팅은 `store`만 봅니다). 예외 하나: `LEGACY`(단종, 옛 보유분 보존용) 행은 운영자 우편 첨부 선택 목록에서 빠집니다(2026-10-20). 행을 지우지 말고 `LEGACY`로 바꾸면 기존 보유량·회수는 유지된 채 새 우편 첨부 후보에서만 사라집니다.

새 아이템 하나를 추가하는 절차는 이렇습니다.

1. `ResourceLedgerData.csv`에 행을 추가합니다. `sortOrder`는 다른 행과 겹치지 않는 값, `store`는 위 셋 중 하나, `category`는 위 태그 중 하나, `maintainerNote`는 비워 둘 수 없습니다. `initialAmount`는 신규 계정 기본 보유량, `makerTestMinimum`은 Maker 테스트에서만 채워 주는 하한이고 `initialAmount`보다 작으면 로드가 실패합니다.
2. 여기까지가 **지급·소모가 동작하는 최소 조건**입니다. 코드는 손대지 않습니다 — `ResourceLedgerDomainLogic`이 `store`를 보고 라우팅합니다.

여기서 끝나는 건 "원장이 아는 아이템"까지입니다. **화면에 보이게** 하려면 두 가지가 더 필요합니다.

3. 창고·성장 화면에 이름·아이콘·설명을 띄우려면 `GrowthItemCatalogData.csv`에 행을 추가합니다. `quantitySource`는 원장의 `store`와 일치해야 합니다(`WALLET`↔`WALLET`, `STACKABLE`↔`STACKABLE`). 어긋나면 화면이 반대쪽 맵에서 잔량을 읽어 보유량 0으로 보이므로, `GrowthItemCatalogLogic`이 서버 로드에서 `GROWTH_ITEM_QUANTITY_SOURCE_MISMATCH`로 거부합니다. `titleKey`/`descriptionKey`에 적은 locale key도 함께 추가합니다(`Locale*Data.csv` + `ContentLocaleKeys.csv`).
4. 상점에 올릴 거라면 아래 상점 절차를 따릅니다. 상점 행에는 `shop.wallet.<itemId>` locale key가 **강제**입니다.

`DataSetManifestData.csv`는 손대지 않아도 됩니다. 이 표는 `MINIMUM` 모드라 행이 늘어나는 건 통과하고, 줄어들 때만 걸립니다. **행을 지울 때는** 그 하한(`minRows`)도 같이 내려야 게이트를 통과합니다 — 지우는 쪽에만 확인 절차가 붙는 게 의도입니다.

스킬석만 예외입니다. `skill_stone.<skillId>`는 스킬 마스터에서 생성되는 동적 ID 계열이라 원장에 스킬마다 행을 만들지 않습니다. 이 접두사는 `ResourceLedgerCatalogLogic.DynamicStackablePrefix`가 소유하고, `Contains`/`GetStore`가 행 없는 이 계열까지 답해 줍니다. 그래서 우편·상점 카탈로그의 FK 검증은 접두사를 따로 알 필요가 없고, 스킬석을 지급하는 상점 행도 그대로 통과합니다.

상점에 올리려면 `ShopProductData.csv`에 행을 추가합니다.

전승 보조제는 밸런스 재조정 전까지 상점 판매를 중지한다(2026-10-05). `CASH_INHERITANCE_BOOSTER`·`SUPPLY_INHERITANCE_BOOSTER`의 `enabled=false`로 차원결정·원정대 토큰 상점 목록과 신규 구매에서 제외한다. 재판매 시 두 행의 `enabled`를 다시 활성화한다. 상품 ID·가격 보관값·지급 정의와 기존 보유분의 사용 효과는 유지한다.

- `grantKind=ITEM`, `grantItemId=<원장 itemId>`. 상점은 그 ID가 재화인지 창고 아이템인지 몰라도 됩니다.
- `currencyKey`는 **가격을 받을** 재화(`dimension_crystal` / `expedition_token` / `world_coin`), `grantItemId`는 **지급할** 아이템입니다. 둘을 혼동하지 않습니다.
- `category`는 상점 탭(`PACKAGE` / `CASH` / `SUPPLY` / `CHARGE`)이고 `sortOrder`는 탭 안에서 유일해야 합니다.
- `SUPPLY` 탭은 원정대 토큰 상점입니다. `SUPPLY` 행은 반드시 `currencyKey=expedition_token`이고, 다른 탭 행은 `expedition_token`을 쓸 수 없습니다. 어기면 `SHOP_TOKEN_CATEGORY_INVALID`로 상점 로드가 거부됩니다. 원정대 토큰은 업적 단계 보상(100~10,000개)·일일 60점 보상(`ObjectiveDefinitionData` `DAILY_REWARD_60`)·리그 경기 선택 상자·정규 시즌 순위 보상과 운영자 우편으로 들어오며, `EquipmentDismantleRewardData`·`ChampionsRewardData`에 `expedition_token`을 넣으면 해당 로더가 거부합니다. 던전 이벤트 효과(`EventEffectData`)와 던전 정산은 로더 검사가 없으니 토큰을 넣지 않습니다(정산은 토큰을 항상 0으로 지급). 시설 강화 비용은 `LifecycleFacilityData.upgradeGold`(메소)입니다.
- locale key 4개가 필요합니다: `shop.product.<소문자 productId>.name` / `.description` / `.grant`, 그리고 지급 아이템 이름인 `shop.wallet.<소문자 grantItemId>`. 마지막 키는 `tools/msw/audit_localization.cjs`가 상점 행마다 강제하며 없으면 `LOCALE_SHOP_GRANT_KEY_MISSING:<grantItemId>`로 실패합니다. 접두사가 `wallet`인 건 과거 이름이 남은 것이고, 지금은 창고 아이템에도 같은 접두사를 씁니다 — 키 전체를 개칭하면 로케일 표와 키 레지스트리만 대량으로 흔들리고 검증 대상은 그대로여서 그대로 뒀습니다.
- `grantItemId`가 원장에 없으면 `MonetizationCatalogLogic`이 시작 시 로드를 거부합니다. 오타는 플레이어가 사서 아무것도 못 받는 대신 부팅에서 걸립니다.
- `MONTHLY`·`ROSTER_SLOT`·`COSMETIC`·`EXPEDITION_EMBLEM`은 세는 자원이 아니라 권리이므로 `grantItemId`를 비워 둡니다. `EXPEDITION_EMBLEM` entitlement는 공개 Bridge가 아니라 `CommerceApplicationLogic:ApplyTrustedEntitlement` 서버 전용 경계에서만 전달하며, 마지막 `cosmeticId` 자리에 `LeagueEmblemData.defaultUnlocked=false`인 활성 `emblemId`를 넣습니다. 지급은 `Resources`의 entitlement 중복 키와 `PlayerCore.ownedEmblemIds`를 한 UoW로 저장합니다.

유저에게 아이템을 복구해 줄 때는 우편을 씁니다.

테스트용 `WELCOME_MAIL`(원정대 지원 물자, 메소 1,000)은 제거했습니다. `GeneralMailTemplateData.csv`에 템플릿을 등록해도 로그인 시 자동 발송되지 않습니다. 로그인에서는 `MAILBOX_MAINTENANCE` 훅으로 우편함만 정리하며, 기존에 저장된 우편·배송 영수증은 유지합니다.

1. `GeneralMailTemplateData.csv`에 행을 추가하고 `attachmentJson`을 `{"items":{"<itemId>":<수량>, ...}}`로 씁니다. 통을 나눠 쓰지 않습니다 — 메소·재화·창고 아이템을 한 맵에 섞어도 원장이 각각 제 위치로 보냅니다.
2. 장비 인스턴스는 세는 자원이 아니므로 따로 씁니다: `{"equipment":[{"templateId":"<...>"}]}`. 한 첨부에 `items`와 `equipment`를 함께 둘 수 있습니다. `equipment`는 빠진 인덱스가 없는 배열이어야 하고 각 행의 `templateId`는 장비 카탈로그의 등록 ID 또는 호환 별칭이어야 합니다. 객체형·잘못된 행·없는 템플릿은 `MAIL_ATTACHMENT_EQUIPMENT_INVALID:<우편 templateId>:<오류 항목>`으로 로드를 거부합니다. 이미 보관된 우편도 실제 지급 전에 같은 검사를 적용해, 잘못된 첨부는 자산 지급과 수령 완료 기록을 남기지 않습니다.
3. 전체 대상은 운영자 화면의 전체 우편(내부 명령 `MAIL_GLOBAL <templateId> <campaignId> [audience] [contentJson]`), **한 사람 대상은 운영자 화면 계정 상세의 개인 보상**(품목·수량 선택 → 검토 → 승인 후 고정 우편 발송)입니다. 오프라인 유저도 큐에 들어가므로 접속을 기다릴 필요가 없고, 발송 작업 ID가 중복 발송 방지 키입니다. 검토 없이 템플릿을 바로 보내던 콘솔 명령 `mailuser`는 2026-10-10에 폐기했습니다.
4. 원장에 없는 ID를 적으면 `MailCatalogLogic`이 `MAIL_ATTACHMENT_ITEM_INVALID:<templateId>:<itemId>`로 카탈로그 로드를 거부합니다. 수량이 문자열·음수·소수인 경우도 같은 코드에 `<itemId>#amount` 형태로 걸립니다. 잘못 보낸 우편이 수령 단계에서만 실패하는 상황을 막습니다.

옛 `{"wallet":{...}}` / `{"stackables":{...}}` 형태도 계속 읽습니다. 이미 유저 우편함에 들어간 메일이 있기 때문입니다. 새로 작성할 때는 `items`만 씁니다.

신규 전체 우편은 등록할 때 템플릿의 제목·본문·보낸 이·첨부·보관 기간을 캠페인 사본에 고정합니다. 이후 CSV 수정이나 템플릿 비활성화는 이미 등록된 사본을 바꾸지 않으며, 발송 중단에는 캠페인 회수를 사용합니다. 운영 목록에서 기존 발송을 선택하면 이 고정 내용을 표시합니다. 과거 사본 없는 캠페인은 기존 템플릿을 계속 참조하므로 해당 템플릿의 내용을 변경할 때 구형 발송에 미치는 영향을 확인해야 합니다. `OperationsPolicyData.MAIL_CAMPAIGNS_MAX=64`는 활성 캠페인 수이며 회수 이력은 삭제하지 않습니다. 저장 크기 제한과 중복 지급 방지 기록은 유지합니다. 이력이 한도를 넘으면 이전 원문 보관 후 v2 루트와 불변 이력 페이지로 분할합니다. 분할 뒤 v1 전용 서버는 읽기·변경을 거절하므로 전체 우편 변경 재개 전 전 서버에 호환 코드를 배포하고 롤백에도 호환 reader/writer를 유지해야 합니다. 구버전 서버가 남은 동안 템플릿 변경은 보류합니다.

운영 화면은 템플릿 없이 제목·본문·첨부 아이템을 직접 작성할 수도 있습니다. 이때 템플릿은 `OPERATOR_GLOBAL_CUSTOM`이고 작성 내용은 등록 시점에 캠페인 사본으로만 저장됩니다(제목 1~160바이트, 본문 1200바이트 이하, 보낸 이 `mail.operator.sender`, 보관 기간 `OPS_MAIL_RETENTION_DAYS`). 첨부는 개인 보상과 같은 `MailAttachment` 검증을 쓰며 에너지·리그 입장권과 구형/유료 저장 별칭 아이템은 고를 수 없습니다. 수신 대상은 `ALL`(기본·행에 저장하지 않음)·`EXISTING`(등록 전에 만든 계정)·`NEW`(등록 이후 만든 계정)입니다. 계정 생성 시각이 없는 구형 계정은 기존 계정으로 봅니다. 명령 `mailendnew <campaignId>`(`MAIL_END_NEW`)는 신규 지급을 종료해 캠페인 행에 `newAccountsEndedAtUtcMs`를 기록합니다. 종료 이후 만든 계정만 받지 않고, 종료 전 계정(접속 전 포함)과 이미 배달·수령된 우편은 그대로입니다. 다시 열 수 없고, 회수된 캠페인은 종료할 수 없으며, 종료한 캠페인도 `MAIL_CAMPAIGNS_MAX` 활성 수에 계속 포함됩니다. 남은 미수령분까지 막으려면 발송 취소(회수)를 씁니다.

**배포 경계:** `audience`·`newAccountsEndedAtUtcMs`는 새 선택 필드라 구버전 서버도 레지스트리를 읽고 거절하지 않지만 의미는 모릅니다. 구버전이 남은 혼합 배포나 롤백 중에는 대상 제한 캠페인이 모든 계정에 배달되고 신규 지급 종료가 무시됩니다. 따라서 대상 제한 발송과 신규 지급 종료는 전 인스턴스 배포 완료 뒤에만 사용하고, 롤백 시에는 해당 캠페인을 회수로 정리합니다.

퀘스트·업적 보상(`ObjectiveDefinitionData.csv`의 `rewardJson`)도 같은 첨부 문법과 같은 검증을 씁니다. `{"items":{"<itemId>":<수량>}}`로 쓰고, 메소와 재화·창고 아이템을 한 맵에 섞어도 됩니다. 원장에 없는 ID나 문자열·음수·소수 수량은 `ObjectiveCatalogLogic`이 `OBJECTIVE_REWARD_ITEM_INVALID:<objectiveId>:<itemId>` (수량 오류는 `<itemId>#amount`)로 로드에서 거부합니다. 오타가 있으면 그 퀘스트가 COMPLETABLE까지 간 뒤 수령에서만 실패하는 대신 부팅에서 걸립니다.

장비·인벤토리는 아래 네 표의 역할을 섞지 않습니다.

| 표 | PK/FK | 사람이 수정하는 내용 |
|---|---|---|
| `EquipmentCatalogData.csv` | PK `templateId` | canonical 장비 정의, slot, 레벨, 전투 수치, `optionsJson`, 행별 기존 `legacyAlias` |
| `EquipmentAliasData.csv` | PK `alias`; FK `templateId` → `EquipmentCatalogData.templateId` | 구버전·호환 ID 및 신규 영입 무기 선택용 별칭을 canonical 장비로 연결 |
| `ResourceLedgerData.csv` | PK `itemId` | 모든 계수 자원의 종류, 물리 저장 위치(`store`), 의미 태그(`category`), 최초 수량, Maker 테스트 하한, 표시 순서 |
| `EquipmentDismantleRewardData.csv` | 복합 PK `(equipmentLevel, rewardId)`; FK `rewardId` → `ResourceLedgerData.itemId` | 장비 레벨별 판매 보상과 지급량 |

생성·신규 영입 무기는 기본 힘 ≥ 지능이면 `recruit_melee` → `wp_sword_1302000`, 지능 > 힘이면 `recruit_ranged` → `wp_staff_1382000`로 선택합니다. 공통 방어구는 `ar_recruit_mail`이며 모두 장비 Lv1입니다. `RoleStarterEquipmentData.csv`는 최초 시작 대원의 장신구 매핑도 유지하며, 생성 시 무기 선택은 역할보다 기본 스탯 규칙이 우선합니다.

장비 판매 보상의 `rewardId`는 `gold`만 허용하며 원장 `store=GOLD`여야 합니다. `EquipmentDismantleRewardData.csv`는 레벨 1~10마다 메소 가격을 한 행씩 관리합니다. 현재 1~7레벨은 1,000·1,500·2,000·3,000·4,500·7,000·10,000, 8~10레벨은 30,000·50,000·100,000메소입니다. 광석·자원 등 다른 보상 ID, 중복 키, 빠진 레벨, 양수 가격이 없는 행은 카탈로그 로드 시 거부됩니다. 데이터셋과 영수증의 기존 Dismantle 식별자는 호환을 위해 유지합니다.

`SquadRuleData.csv`는 일반 탐험 소대 슬롯 수·정원, 리그 3인 편성, 레거시 RAID/Champions 특수 소대 4인 편성 인원을 한 곳에서 소유합니다. 현재 정확히 6개 필수 행이며 `REGULAR_SQUAD_COUNT=1`입니다. `SquadRuleCatalogLogic`은 정수 범위·정렬 순서뿐 아니라 `REGULAR_MEMBER_REQUIRED = REGULAR_MEMBER_MAX`, `CHAMPIONS_SOURCE_MEMBER_REQUIRED = REGULAR_MEMBER_REQUIRED`, `SPECIAL_MEMBER_REQUIRED = CHAMPIONS_SOURCE_MEMBER_REQUIRED + 1`, `LEAGUE_MEMBER_REQUIRED = REGULAR_MEMBER_REQUIRED` 관계를 모두 통과한 뒤에만 게시합니다. 최초 로그인 대기 소대 ID도 같은 Catalog의 안정 ID 생성기를 사용하되 payload DTO는 상위 bootstrap이 소유합니다. 저장된 `squadId`는 외래키이므로 출시 후 접두사나 형식을 바꾸려면 migration을 먼저 구현합니다.

시설 화면 시계 갱신 `SCOUT_CLOCK_REFRESH_SECONDS`와 새 대원 계약 연출(스카우트·이적 도착 공용)의 아바타 대기 `SCOUT_REVEAL_SETTLE_SECONDS`는 client-safe `FacilityPresentationRuleData.csv`에서 조정합니다. 정찰 선호 해금 레벨·선호 순서·소요 시간·잠재력 구간·확률은 서버의 시설/정찰 Catalog가 소유하고 snapshot DTO로 투영하며, 밀리초·분·시간·basis-point 변환 단위도 같은 DTO 계약으로 전달합니다. 이 도메인 값을 화면 표에 복제하지 않습니다.

여러 화면에서 공통으로 관리할 로컬 연출값은 client-safe `UIPresentationRuleData.csv`에서 수정합니다. `DISPATCH_`, `AUTO_`, `HEADQUARTERS_`, `MAINTENANCE_`, `CHARACTER_` 접두사로 화면을 찾고 `value`만 허용 범위 안에서 바꿉니다. 소대 인원·입찰 증가율·은퇴 최소 레벨·미니게임 점수 상한·챔피언십 예선 수는 서버 Catalog가 DTO로 내리는 업무 규칙이므로 이 표에 같은 숫자를 추가하지 않습니다.

캐릭터 생성의 선택 확률 분모, 이름 중복 suffix 범위, 각 부위와 스카우트 생성 단계의 salt·seed offset은 `CharacterGenerationRuleData.csv`의 이름 붙은 행이 단독 소유합니다. `numberValue`는 반드시 `minValue`~`maxValue` 안의 정수여야 하고 `ruleKind`는 `BALANCE`, `OPERATIONAL`, `SCHEMA_LOCKED`, `COMPATIBILITY_LOCKED` 중 하나입니다. 잠긴 행은 `numberValue=minValue=maxValue`여야 합니다. 기존 캐릭터의 seed 재생 결과와 스카우트 결과를 보존해야 하므로 `COMPATIBILITY_LOCKED` 행을 출시 후 임의로 바꾸지 않습니다. 순서를 바꿔야 한다면 먼저 새 `DETERMINISTIC_GENERATION_VERSION`에 대응하는 versioned Strategy·호환 fingerprint와 저장 데이터 migration을 구현합니다. `CharacterGenerationCatalogLogic`은 현재 Strategy 버전 또는 fingerprint와 일치하지 않는 표를 준비 실패로 거부합니다. 변경 검토 시 `node tools/msw/character_generation_fingerprint.cjs`를 실행해 잠금 행과 Strategy 상수가 일치하는지 확인합니다.

`AvatarPartPoolData.csv`는 `category`, `sortOrder`, `ruid`, `presentationTag`, `outfitSetId`, `enabled`, `variantGroupId`, `colorHex`, `displayName`, `colorVariantOnly`를 소유합니다. `presentationTag`는 `MASCULINE`·`FEMININE`·`NEUTRAL`만 허용하며 현재 기존 행은 모두 `NEUTRAL`입니다. 외형을 확인한 뒤 이 열을 직접 바꾸면 신규 캐릭터 자동 생성에 반영됩니다. `outfitSetId`는 세트로 확인된 `cap`·`coat`·`glove`·`longcoat`·`pants`·`shoes`에 같은 대문자 snake-case ID를 적고, 불확실하면 비워 둡니다. 상의/한벌옷이 세트 기준점입니다. 대원기록의 수동 커스터마이즈는 `cap`·`coat`·`longcoat`·`pants`·`glove`·`shoes`·`cape`를 각각 독립 인덱스로 저장하므로 한 부위의 `sortOrder`를 재배열하면 저장 외형 의미가 달라집니다. 기존 행 순서는 유지하고 새 검증 RUID는 뒤에 추가합니다. 카테고리의 랜덤 생성 포함 여부와 캐시 전용 여부는 `AvatarPartCategoryData.csv`의 `generationEligible`, `cashOnly`에서 관리합니다. 기존 스타일의 추가 색상 변형은 `colorVariantOnly=true`로 표시해 신규 캐릭터 생성 추첨에서 제외하며 기존 시드 결과를 유지합니다. `variantGroupId`와 `colorHex`는 공식 검색의 스타일 그룹·대표 색이며 헤어·눈동자 색 페이지에 사용합니다. `displayName`은 공식 표시 이름입니다. 피부·장식·귀 모양도 각각 독립 인덱스로 저장합니다. 공식 검색의 `earaccessory`에는 `ear-*` 귀 본체가 섞여 있으므로 네이티브 Ear 슬롯용 `ear` 풀로 구분합니다.

연맹 ID 길이·1회 기부 상한은 `AllianceRuleData.csv`, 모든 도메인이 공유하는 UTC 일/주 단위는 `CalendarRuleData.csv`, 챔피언 원본 소대원 수·상대 스냅샷 조회 수·랭킹 최대 행 수는 `ChampionsRuleData.csv`에서 조정합니다. trusted entitlement·cosmetic ID 길이와 상속 부스터 확률 분모는 `EntitlementPolicyData.csv`가 소유합니다. 애플리케이션 코드에 같은 숫자를 다시 적지 마세요.

수동 탐험 숫자는 `ExplorationNumericRuleData.csv`에서 `MANUAL_`로 검색합니다. `MANUAL_ENCOUNTER_*`는 조우·협력·경쟁 소대 전투, `MANUAL_BOSS_*`와 `MANUAL_HIDDEN_BOSS_*`는 보스, `MANUAL_EVENT_*`는 이벤트, `MANUAL_NPC_*`는 생성·자동 행동, 나머지 `MANUAL_*`는 이동·보급·게이지·정산 기본값입니다. `REPORT_*`는 자동/수동 공통 결과 보고서 timeline·hint 상한과 임계값입니다. `ruleId`는 코드 계약이므로 바꾸지 말고 `value`만 `minValue`~`maxValue` 안에서 수정합니다. 필수 행 누락과 임계값 역전은 `ExplorationRuleCatalogLogic`이 시작 시 거부합니다.

매복하기는 `TACTICAL_AMBUSH_HP_HEAL_BP=500`으로 HP를 회복하고 `TACTICAL_AMBUSH_SENSE_FLAT=10`으로 현재 노드에서만 다른 탐험대와 감지를 비교할 때의 감지를 높입니다(2026-10-25부터 위험 해골·안개·몬스터 회피에는 미적용). 정찰하기는 `TACTICAL_RECON_SENSE_FLAT=10`으로 그 노드에 있는 동안 위험 해골 판정과 발자국 판독 감지를 높이며(발자국 판독 보너스는 2026-10-25 매복에서 옮김), 바꾸면 `LocaleCoreExperienceData.csv`의 `ui.p2.common.help.tactical.recon.body`와 `LocaleAdventureData.csv`의 `ui.manual.journal.action.recon`도 맞춥니다. 반복 사용은 중첩되지 않습니다. 매복 중 지도 노드의 내 소대 미니 아바타 불투명도는 `UIPresentationRuleData.csv`의 `MAP_AMBUSH_MARKER_ALPHA`(0.5, 0.1~1)로 편집합니다(2026-10-18). 이전 공격력·피해 감소 보정 행은 제거했으며 기습은 기존 일방 감지·공격 선택 판정으로 결정합니다. 감지 수치를 바꾸면 `LocaleAdventureData.csv`의 `ui.manual.journal.action.ambush`·`ambush_defend` 안내도 맞춥니다.

몬스터·이벤트 유지보수는 다음 소유권을 지킵니다.

- `DungeonMonsterPoolData.csv`: 던전별 일반/정예/일반 보스 후보와 가중치.
- `DungeonHiddenBossPoolData.csv`: 던전별 히든 보스 후보와 가중치. 후보 몬스터는 같은 테마의 `BOSS`여야 합니다.
- `MonsterDropData.csv`: 몬스터별 `BASE`/`HIDDEN` 아이템 드롭. 스킬석은 `itemKind=SKILL_STONE`, `itemTemplateId=skill_stone.<canonical skillId>`로 이 파일이 특정 스킬과 확률을 직접 소유합니다. 일반 던전 몬스터는 `BASE` 스킬석 행이 필요하고 히든 보스 후보는 `HIDDEN` 스킬석 행도 필요합니다. 확률은 basis point(`10000=100%`)이며 일반/정예 경험치는 드롭과 분리된 `MonsterFullData.experienceLOW/MID/HIGH/TOP`으로 설정합니다. 장비 확률·슬롯·레벨 분포는 여기로 옮기지 말고 `SettlementProgressionGradeData.csv`의 공통 장비 규칙을 유지합니다. 승급 정수(`MAT_*_ESSENCE*`)도 여기에 적지 않습니다(2026-09-28 BASE 정수 272행 삭제).
- 일반 보스 추가 스킬(2026-09-28): 저장 필드 없이 `(런 던전, 카탈로그 등급, 런 seed)`로 `BossSkillLoadoutPolicyLogic`이 결정합니다. `CombatRuntimeRuleData.BOSS_EXTRA_SKILL_GRADE_JSON`의 등급별 매핑(현재 하급→RARE·중급→EPIC·상급→LEGENDARY)으로 몬스터 액티브(침공 전용·해당 던전 보스 자신의 스킬 제외), 최상급은 `CombatRuntimeRuleData.BOSS_EXTRA_SKILL_TOP_POOL`. HP가 `BOSS_PHASE_TWO_HP_BP` 이하일 때만 사용합니다. 추가 스킬석 확률은 `SettlementRuleData.BOSS_EXTRA_SKILL_STONE_CHANCE_BP`(500)이며 `MonsterDropData`에 행을 두지 않습니다. `MonsterDropData` BASE 스킬석은 일반·정예 200bp, 보스 종류 800bp입니다(`tools/msw/builders/lib/monster_skill_drops.cjs`의 기준값과 동일).
- 히든·차원 보스 등급별 스킬(2026-09-28 설계, 2026-10-03 복원): 보스마다 `skill_monster_<monsterId>__<이름>` 5행을 COMMON~ULTIMATE 등급별 1개씩 `master/monster_skills.json`에 둡니다(보스 전용 45행 원안은 `master/boss_skills.json`). `parameters.bossSkillOrder` N은 등급 N과 같아야 하며 순환 순서입니다. 전투에서 쓰는 상한은 `CombatRuntimeRuleData.BOSS_TIER_SKILL_MAX_GRADE_1..4`(3/4/4/5, 이 표는 140행 EXACT; 소유 5개와 사용 상한을 구분), 처치 시 스킬별 스킬석 확률은 `SettlementRuleData.BOSS_TIER_SKILL_STONE_CHANCE_BP`(역할→던전 등급→스킬 등급 순 bp 배열)입니다. 이 보스들의 `MonsterDropData` SKILL_STONE 행은 이 경로로 대체됩니다. 레벨업의 무작위 몬스터 스킬 습득은 제거했으며, 이 스킬들의 기존 드롭·전승 자격 제한은 유지합니다.
- 승급 정수(보스 전용): `SettlementProgressionGradeData.bossEssenceItemsJson`이 등급별 테마→정수 아이템을 소유하고(TOP은 `{}`), `SettlementRuleData.BOSS_ESSENCE_DROP`이 `BOSS`·`HIDDEN_BOSS` 처치당 수량(현재 1개 확정)을 소유합니다. 필요 수량은 `LifecycleJobData.PROMOTE_1/2/3`의 3/5/7입니다.
- 승급 취소 금지: `LifecycleJobData.PROMOTE_0`~`PROMOTE_3`의 `refundRate`는 0입니다. 시작한 승급은 완료 수령까지 취소할 수 없으며, 서버 `FacilityJobDomainLogic.CancelJob`이 기존 작업 스냅샷의 환불률과 관계없이 거부합니다. 환불률을 바꿔도 승급 취소를 허용하지 않습니다.
- 장비 Lv 범위·테마 가중치: `SettlementProgressionGradeData.themeEquipmentLevelWeightsJson`(FOREST/RUINS/SNOW/LAVA/CANYON별, 합 10000). 범위는 하급1~3·중급4~6·상급7~8·최상급9~10이며 `equipmentLevelWeightsJson`은 숲 기준·테마 누락 대체값입니다. 출처별 최상단 Lv 배율은 `SettlementRuleData.EQUIPMENT_TOP_LEVEL_SOURCE_MULTIPLIER`(NORMAL 1/BOSS 2/HIDDEN_BOSS 3/DIMENSIONAL_BOSS 4), 테마 드롭 배율은 `THEME_DROP_RATE_BP`(10000~12000bp, 일반 장비 판정과 모든 스킬석 확률에 적용)입니다.
  - 숙련의 돌도 이 파일이 소유합니다: `entryId=mastery_stone`, `itemTemplateId=mastery_stone`, `itemKind=MATERIAL`. 일반·정예 몬스터는 `BASE` 800bp(8%)로 1개, 히든 보스는 `HIDDEN` 10000bp로 2~4개입니다. 등급 분화가 없으므로 행은 몬스터당 하나입니다.
- `EventPoolData.csv`: `dungeonId`별 공용/테마 이벤트 목록. 26개 일반·테마 이벤트의 던전별 참조 280개이며 A/B 봉인 이벤트는 포함하지 않습니다.
- 이벤트 선택지 확률은 `ExplorationNumericRuleData.csv`의 `EVENT_CHECK_BASE_BP=2000`, `EVENT_CHECK_RECOMMENDED_BP=7000`, `EVENT_CHECK_SOFT_CAP_BP=8000`, `EVENT_CHECK_CEILING_BP=9500`으로 조정합니다. 권장 스탯은 던전 등급·선택지 난이도·테마를 반영하며, 80% 이후에는 점근식으로 증가폭이 감소합니다. `EventChoiceData.csv`의 `stat`·`aggregation`은 실제 판정과 UI 안내에 함께 사용합니다(`HIGHEST` 최댓값, `AVERAGE` 및 기존 `SENSE_THREE_MEMBER` 평균, `SUM`/`TOTAL` 총합). 총합은 권장치에도 인원수를 곱합니다. 안내 문구는 `LocaleAdventureData.csv`의 `ui.manual.event.check.*`·`ui.manual.event.aggregate.*`에서 수정합니다.
- `EventData.csv`: A/B 봉인 행은 폐기했습니다. 제단은 무작위 이벤트 풀이 아닌 ALTAR 노드이며 `HiddenBossAltarDomainLogic`이 제물 선택을 생성합니다. 문구는 `LocaleAdventureData.csv`의 `event.altar.*`를 수정합니다.

- `EventEffectData.csv`: **선택지 효과의 작성 권위.** 한 행이 효과 하나입니다.
- `EventChoiceData.csv`의 `costJson`·`successJson`·`failureJson`·`majorFailureJson` 4열은 **생성 산출물이므로 직접 수정하지 않습니다.** 수정해도 다음 번 빌드에서 덮어쓰여집니다.
- `master/events.json`의 선택지에는 효과 배열을 두지 않습니다. 선택지의 식별자·판정 메타데이터만 유지하며 `generate_content_datasets.cjs`도 `EventEffectData.csv`에서 네 효과 열을 채웁니다. 함정의 `failure`·`major_failure`는 별도 원본이므로 그대로 둡니다.

### 이벤트 효과 수정 절차

보급품 ±, 아이템 지급, 원정대 생명력 감소, 버프 지급은 모두 `EventEffectData.csv` 한 곳에서 조정합니다.

1. `EventEffectData.csv`에서 해당 `choiceId` 행을 찾습니다. 값 수정은 셀 하나, 효과 추가는 행 하나입니다.
   - `phase`: `COST`(지불) · `SUCCESS` · `FAILURE` · `MAJOR_FAILURE`
   - `seq`: 같은 `choiceId`+`phase` 안의 적용 순서. 파일 전역에서 중복되지 않아야 합니다.
   - 예: 보급품 +25 → `op=SUPPLY_FLAT`, `value=25` / 초록석 4~6개 → `op=RESOURCE_RANGE`, `resourceId=low_ore`, `value=4`, `valueMax=6`
   - 기동력 +2를 100틱 유지: `op=MOBILITY_FLAT`, `value=2`, `count=100`. 이번 탐험 내내 +1: `value=1`, `count=0`. 두 열 모두 정수이며 `count`는 음수 불가입니다. 효과는 합산되며 만료 시 실제 감소량을 HUD에 표시합니다.
2. `node tools/msw/builders/build_event_effect_data.cjs --publish`로 JSON 열을 재생성합니다(인수 없이 실행하면 dry run).
3. `node tools/msw/audit_canonical_dungeon_content.cjs`로 op 이름·필수 파라미터·FK를 검사합니다.
4. Maker에서 `refresh` 후 밑드 로그를 확인합니다.

`DROP_SKILL_STONE`은 `rate`만 적고 `grade`는 비웁니다. 이벤트 스킬석 등급은 정산 때 해당 던전 일반 몬스터(`DungeonMonsterPoolData` NORMAL)의 스킬 등급(`MonsterSkillData.grade`)으로 정해집니다.

요정과의 만남은 기존 evt_fairy_ring/guard_ring 식별자를 유지합니다. master/events.json의 check는 int/PARTY_MAX/NORMAL(개인 최고 지능)이고, 성공·실패는 EventEffectData의 TIMED_COMBAT_STATUS/TEMP_DAMAGE_DONE으로 각각 +1200/-1200bp, duration_ticks=50을 부여합니다. 기존 흔적 제거·보급·희귀 자원·기동력 효과는 제거했습니다. 결과 문구는 LocaleAdventureData에서 성공·실패·지나가기를 구분합니다.

이벤트 장비(`ROLL_EQUIPMENT_DROP`, `ROLL_EQUIPMENT_DROP_KEEP_HIGHEST`)는 횟수만 이벤트 표에서 지정하고, 레벨은 `SettlementProgressionGradeData`의 던전 등급 범위·테마 가중치로 추첨합니다. 변이 던전은 선택한 `mutationDifficulty.monsterTier`를 기준으로 합니다. 봉인된 상자는 2개, 태엽 금고는 후보 3개 중 최고 장비 Lv 1개를 지급합니다.

보물상자는 `TreasureChestRewardData.skillStoneChanceBp=10000`으로 일반 몬스터 등급의 스킬석 1개를 확정 지급합니다. 별도 `bonusSkillStoneChanceBp`는 하급·중급·상급 800(8%), 최상급 0이며, 당첨 시 다음 등급 스킬석 1개를 **추가** 지급합니다. 기본 등급은 COMMON/RARE/EPIC/LEGENDARY, 추가 등급은 RARE/EPIC/LEGENDARY/없음입니다(ULTIMATE 제외). 해당 등급의 전체 획득 가능 몬스터 스킬 풀에서 고르며, 변이 던전은 선택한 몬스터 티어의 기반 던전을 사용합니다. 광석인 `resourcePrimaryUnits`는 모두 0, 마나석인 `resourceSecondaryUnits`는 48/19/40/10이며 기존 점수 보너스가 적용됩니다. 첫 채광·장애물 페널티 없음 기준 평균 가치의 하급 12회분 / 나머지 8회분을 목표로 반올림한 값입니다(환산 기준 400/2,350/5,000/12,000메소, 기본 지급 가치 4,800/19,000/40,000/100,000메소). `dimensionCrystalFragmentCount=10`은 점수와 무관한 고정 지급입니다. 희귀 자원·보급품·장비 추첨은 유지합니다. `RollSkillStoneGrade`의 92%/8%는 기존 미정산 상자 약속만 처리합니다. `skillStoneWeightsJson` 및 `BOSS_SKILL_GRADE_BOOST_DIVISOR`는 이 추첨에 사용하지 않습니다.
확률·배율(`rate`)은 `0.12 = 12%`처럼 소수로 적습니다 — 이 표는 basis point가 아니니 유의하세요.
허용 op 35종과 각각의 필수 열은 부록 14의 이벤트 효과 표에 정본이 있습니다. 열로 표현되지 않는 파라미터만 `extraJson`에 적습니다.
`WEIGHTED_REWARD`는 하위 효과 행이 `parentSeq`로 부모 `seq`를 가리키고 `weight`로 추첨 가중치를 가집니다.

라이브 던전 정의는 `master/live_dungeon_catalog.json`이다. 기존의 `master/dungeons.json`은 다른 ID 체계의 reference라 덮어쓰지 않는다. 히든 보스 후보는 던전 정본에 있고, 문구 문자열은 `LocaleAdventureData.csv`에만 있다. `build_dungeon_hidden_boss_data.cjs`는 읽기 전용 호환 검사로만 남았으며 CSV를 쓰지 않는다. `MonsterDropData.csv`도 그 스크립트나 스킬 생성기가 다시 계산해 덮지 않는다. 반영은 `node tools/msw/builders/generate_content_datasets.cjs --check` 이후의 명시적 `--publish`와 `node tools/msw/audit_canonical_dungeon_content.cjs`다.

제단은 이벤트 노드 할당량 1개를 교체합니다. 꽃 1개 또는 `resentment_crystal` 5개를 소모하고 15던전 틱 뒤 같은 노드에서 소환합니다. 결정은 다른 탐험대 승리당 1개이며 GrowthItemCatalogData·ResourceLedgerData·ItemUseData에 등록합니다. 꽃 ID의 협곡 값은 기존 `luminous_bloom_underwater`를 유지합니다. 과거 봉인 문구 키만 저장 표시 호환용으로 남습니다.

`resentment_crystal`은 현재 탐험의 던전 안에서만 사용하는 제물이며 정산 반출·계정 지급 대상이 아닙니다. 열쇠처럼 긴급 탈출 반출 슬롯에서도 제외합니다. ID와 카탈로그 행은 구 저장·진행 중 탐험을 읽기 위해 유지하고, `LocaleCharacterData`의 설명은 던전 외 반출 불가를 명시합니다. 이미 반출된 계정 수량은 Inventory 로드 시 0으로 정리하고 `dungeonOnlyItemCleanup`에 원본을 보관합니다. 이 정리를 Run의 `recoveredItems`에 적용하지 마세요.

`luminous_bloom_forest`·`luminous_bloom_lava`·`luminous_bloom_snow`·`luminous_bloom_ruins`·`luminous_bloom_underwater` 꽃 5종도 같은 던전 전용 규칙과 기존 계정 보유량 정리를 적용합니다. 채집 시 일반 보스 강화와 제단 소환은 유지하며, flower ID·카탈로그 enabled·보스 이벤트 연산은 변경하지 않습니다. 특히 협곡 꽃의 underwater ID는 저장 호환용으로 유지합니다. 설명은 채집 효과·제단 용도·던전 밖 반출 불가를 함께 적습니다.

수동 탐험의 화면 전용 값은 `Manual*Presentation*`, `ManualThemeColorData`, `ManualActorLayoutData`, `ManualMiniGamePatternData`, `ManualStyleColorData`에서 바꿉니다. 이동 애니메이션 공통 tick·walk/idle 재생률·복귀 시간은 중복 행을 만들지 않고 `ExpeditionPresentationRuleData.csv`를 재사용합니다. 포트 개방 틱·폐쇄 경고처럼 판정에 영향을 주는 값은 서버 `ExplorationNumericRuleData.csv`가 단독 소유하며, 클라이언트는 서버가 투영한 상태만 표시합니다.

채광은 색 구간(파랑·초록·노랑·빨강), 자물쇠는 초록 한 칸과 나머지 빨강(2026-10-15, 초록 폭은 `ZONE_GREEN_EDGE_PERCENT`를 함께 씀)을 맞혀 진행도를 채우고, 진행도 100%에 쓴 타격 수로 점수를 한 번 제출합니다. 색 구간 비율(`ZONE_BLUE_HALF_PERCENT`·`ZONE_GREEN_EDGE_PERCENT`·`ZONE_YELLOW_EDGE_PERCENT`)·색별 진행도(`ZONE_PROGRESS_*`)·0점 타격 수(`ZONE_MAX_HITS`)·피드백 시간(`ZONE_FEEDBACK_SECONDS`)·채광 게이지 값 범위·바늘 속도(`MINING_ARC_DEGREES`·`MINING_ARC_DEGREES_PER_SECOND`, 2026-10-15부터 광물 아래 일자 막대의 트랙 폭 568px에 선형으로 펼침)·자물쇠 링 두께(`LOCK_ZONE_STROKE_WIDTH` 60px; `MINING_ZONE_STROKE_WIDTH`는 이전 ¼ 도넛용이며 일자 막대에서는 쓰지 않음)·자물쇠 회전 속도(`LOCK_DEGREES_PER_SECOND`, 450°/s = 0.8초에 한 바퀴)·자물쇠 무입력 규칙(`LOCK_IDLE_TURNS` 2바퀴마다 진행도 `LOCK_IDLE_PROGRESS_PERCENT` 1%, `LOCK_IDLE_FAIL_STRIKES` 3회 연속이면 실패·상자 잠김 유지)와 바늘 앞 간격(`LOCK_ZONE_LEAD_DEGREES`)·준비 시간(`TIMING_READY_SECONDS`)·채광 무입력 시간(`MINING_CHECK_TIMEOUT_SECONDS`)·`SPIKE_TARGET_*` 중앙 판정·`SPIKE_SWEEP_SAMPLE_PIXELS` 샘플 간격·`ARROW_TELEGRAPH_SECONDS` 경고·`ARROW_INITIAL_STAGGER_SECONDS` 초기 간격(0.12, 2026-10-16 이전 0.18)·`ARROW_INVULNERABLE_SECONDS` 무적 시간·`ARROW_ARENA_*` 사방 발사 경계(2026-10-15 정사각형 공터: 가로·세로 모두 185)·`ARROW_PLAYER_BOUND_*` 캐릭터 이동 경계(가로·세로 모두 173, 2026-10-16 절반 크기 캐릭터 기준; `patch_arrow_dodge_ui.cjs`의 424×424 경기장과 함께 바꿈)·`ARROW_PLAYER_SPEED` 키보드 이동 속도(360 UI px/s)·`ARROW_PRESSURE_SPEED_GAIN` 후반 발사 속도 증가(0.6)·`ARROW_HIT_HALF_*` 화살촉 대 몸통의 허용 범위(6.5×9 반폭, 2026-10-16 이전 13×18) 등 클라이언트 조작 수치는 `ManualPresentationRuleData.csv`, 쇠창살 안전 경로와 화살 패턴은 `ManualMiniGamePatternData.csv`에서 관리합니다(화살 행 수 = 동시 화살 수, 현재 7행; 행을 늘리면 `ui/ManualExplorationUI.ui`의 `ArrowPanel/ArrowN`·`TelegraphN`도 `patch_arrow_dodge_layout_ui.cjs --density`처럼 함께 추가). `FARMING`·`TREASURE_CHEST`의 점수 상한은 서버 공개 DTO의 `ActiveActivity.displayUnits.minigameScoreMax`를 사용하고, 감각 보정과 단위는 같은 activity의 `senseModifierBp`·`displayUnits.basisPointsPerPercent`를 사용합니다. 서버 성공 임계값·보상 수식을 연출 표에 복제하지 않습니다. 안내와 평가 문구는 `LocaleAdventureData.csv`의 `ui.minigame.*`이며 새 키는 `ContentLocaleKeys.csv`에도 등록합니다. 수동 탐험에서 어느 미니게임을 직접 조작할지는 `ExplorationNumericRuleData.csv`의 `MANUAL_MINIGAME_AUTO_RESOLVE`(1이면 전부 서버 자동 판정)와 종류별 `MANUAL_MINIGAME_AUTO_MINING`·`_LOCKPICK`·`_ARROW_DODGE`·`_SPIKE_PATH`(1=자동, 0=조작)로 정합니다. 현재는 전체 스위치가 1이므로 네 종류 모두 인게임에서 자동 처리하며, 미니게임 시연에서만 직접 조작합니다(2026-10-14). 종류별 설정은 보존합니다.
자물쇠 색 띠의 두께는 `ManualPresentationRuleData.csv`의 `LOCK_ZONE_STROKE_WIDTH`(현재 60 UI 픽셀)로 바꾼다. 반지름 146의 다이얼에서 렌더링 두께만 바꾸며 색 구간 각도·점수에는 영향을 주지 않는다.

같은 표의 `BASIS_POINTS_FULL=10000`, `PERCENT_FULL=100`은 저장 payload와 계산 단위를 설명하는 고정 스키마 행입니다. `minValue=maxValue`로 잠겨 있으며 밸런스 조정 대상이 아닙니다. 확률을 바꿀 때는 이 두 행이 아니라 의미가 붙은 `*_BP`, `*_PERCENT`, `*_RATE` 행을 수정합니다.

## 안전하게 수정하는 규칙

- Locale CSV의 쉼표·따옴표·줄바꿈이 들어간 셀은 CSV 인용 규칙을 지킨다. 다중행 키를 삭제할 때는 논리 행 전체를 삭제하며 남은 번역 줄을 방치하지 않는다. 도메인 표는 `Key.localeCompare(..., "en")` 기준으로 정렬하고 문구 값은 보존한다.
- `LocalizedUIBindingData.csv`는 현재 UIBuilder 엔티티 경로와 맞춘다. 위젯을 이동하면 경로를 갱신하고, 실제로 제거된 위젯의 바인딩은 제거한다. 생성 문구 키 삭제 전에는 코드·UI·카탈로그 참조가 모두 없는지 확인한다. `support.discord.*` 문구는 `LocaleOperationsData.csv`가 소유한다.

1. `*Id`, `*Key`, `alias`는 저장 데이터와 다른 CSV가 참조하는 영구 식별자입니다. 출시 후 이름을 바꾸거나 다른 의미로 재사용하지 않습니다.
2. 화면에 보이는 이름은 `displayName`이나 해당 도메인의 `Locale*Data`를 고치고 ID는 유지합니다.
3. `sortOrder`가 있는 표는 같은 범위 안에서 중복 없이 1부터 이어지게 유지합니다.
4. `enabled`는 소문자 `true` 또는 `false`만 사용합니다.
5. `*Json` 열은 JSON 한 덩어리입니다. CSV 안의 큰따옴표는 `""`처럼 두 번 적습니다.
6. `min`/`max`, 확률 합, FK는 Catalog가 시작 시 검증합니다. 검증을 피하려고 manifest 최소 행 수를 낮추지 않습니다.
7. RUID는 규칙 표가 아니라 `*VisualData.csv`, `PresentationAssetData.csv`, SFX 전용 `AudioCueData.csv`, BGM 전용 `BGMTrackData.csv`, 플랫폼 슬롯 전용 `PresentationAssetVariantData.csv`에 둡니다.
8. 기존 호환 ID는 삭제하지 않고 `*AliasData.csv`에서 canonical ID로 연결합니다.
9. `.mlua`에는 한국어 문구를 직접 쓰지 않습니다. 클라이언트 화면 문구는 LocaleDataSet, 서버 DTO·우편 원문은 `SystemTextData.csv`에서 안정 key로 가져옵니다. 운영자 직접 지급 우편의 고정 제목·발신자는 `mail.operator.custom.title`·`mail.operator.sender` 로케일 키로 보관하고 `PresentationCopyCatalogLogic.MailText`가 받는 사람의 언어로 표시합니다. 기존 `OPERATOR_CUSTOM` 우편도 표시할 때만 같은 키를 사용하며 원본 우편과 운영자가 입력한 사유는 바꾸지 않습니다.
10. `Locale*Data.csv`의 자동 생성된 `en` 값은 한국어 fallback으로 시작할 수 있습니다. 화면에 바로 노출되는 행은 같은 변경에서 실제 영문을 채웁니다. key는 유지하고 Source는 항상 ko와 같은 한국어 원문으로 맞춥니다. 수동 탐험 사건 `ui.manual.176` 이후는 영문이 채워진 상태입니다.
11. 번역 행은 도메인별 8개 파일로 나뉘어 있고, 어느 파일에 들어갈지는 key prefix가 결정합니다(`ui.manual.` → `LocaleAdventureData`, `ui.shop.` → `LocaleEconomyData` 등). 직접 고르지 말고 `tools/msw/lib/locale_partition_contract.cjs`의 prefix 표를 먼저 확인합니다. 어느 규칙에도 안 맞는 key는 `LOCALE_ROUTE_UNOWNED`로, 잘못된 파일에 넣은 key는 `LOCALE_ROUTE_WRONG_FILE`로 차단됩니다.

## 새 데이터셋을 추가할 때

1. 의미가 한 책임인 CSV를 만들고 안정 PK를 정합니다.
2. 같은 basename의 `.userdataset`을 만들고 다른 모든 데이터셋과 겹치지 않는 UUID를 사용합니다.
3. `DataSetManifestData.csv`에 category, PK, 최소 행 수와 사람이 이해할 설명을 추가합니다.
4. manifest 자신의 `minRows`를 최종 manifest 행 수와 같게 갱신합니다.
5. 전용 `*CatalogLogic`에서 전체 행을 임시 table에 읽고 타입·PK·FK·범위를 모두 검증한 뒤 한 번에 cache를 교체합니다.
6. Catalog getter는 재귀 복사한 값을 반환하게 합니다.
7. `ProjectReadinessLogic`에 `EnsureLoaded()` gate를 연결합니다.
8. `Docs/Asset_Management_Guide.md` 또는 `Docs/GDD_Appendices/02_DB_Table_Spec.md`에 소유자와 교체 절차를 기록합니다.

## 변경 후 검증

프로젝트 루트에서 다음 정적 감사를 실행합니다.

```text
node tools/msw/audit_release.cjs
node tools/msw/inventory/data_inventory.cjs
node tools/msw/inventory/hardcode_inventory.cjs --summary
node tools/msw/inventory/hardcode_inventory.cjs --name=AutoExplorationLogic --all
```

첫 명령은 CSV 열 수, UserDataSet·LocaleDataSet UUID, manifest 등록·최소 행·PK 중복, 문구 key 누락·고아, 코드 내 한국어 리터럴, raw RUID, 클래스 순환과 계층 역참조를 함께 검사합니다. 두 번째 명령은 사람이 검토할 DB 인벤토리이고, 세 번째 명령은 데이터로 옮길 후보 숫자·ID·인라인 표를 우선순위로 보여 줍니다. 새 UI 문구를 대량 이관할 때만 `node tools/msw/builders/sync_ui_copy_catalog.cjs`를 실행하고 생성된 `Source`(한국어 원문)·`ko`·`en` 행을 검수합니다. UI를 재생성하거나 번역 연결을 추가한 뒤에는 `node tools/msw/builders/generate_localized_ui_bindings.cjs --publish` → `node tools/msw/audit_localization.cjs`를 실행합니다. 정적 키 라벨을 스크립트 번역문으로 덮어쓰지 않습니다. 이름·입력값·계정 코드는 번역하지 않으며 입력 안내는 PlaceHolder에 별도로 연결합니다. 그 다음 Maker에서 Stop → Refresh Workspace → Build Error 0 → Play → runtime Error 0과 `DE-ARCH PROJECT_READY`를 확인합니다.

전체 클래스 책임과 저장 흐름은 `Docs/Architecture_Guide.md`, 상세 에셋 교체는 `Docs/Asset_Management_Guide.md`, 저장 payload 계약은 `Docs/GDD_Appendices/02_DB_Table_Spec.md`를 봅니다.

### 배치 전투 공간 규칙 (2026-09-07)

현재 전투는 `PlacementCombatGridLogic`의 56칸 육각 보드와 미장착 1칸 + 장비 `rangeBonusCells` 사거리를 사용합니다. 기존 무기 reach·x축 스폰·후퇴 수치를 수정해도 배치 전투의 캐릭터 사거리나 위치는 바뀌지 않습니다. 기본 공격력·공격 주기·스킬·피해·회복·상태 수치는 기존 데이터가 계속 소유합니다. 몬스터의 한 칸 이동 간격은 `AI_DECISION_INTERVAL_MS`를 기준으로 감속을 반영합니다.

## 출시 보안 정책과 판매 종료 상품

RequestRateLimitData는 실제 서비스 Server RPC 선언과 functionName/logicName 집합이 일치해야 합니다. 새 RPC나 선언 Logic 이동·삭제 시 이 매핑과 DataSetManifestData의 EXACT 행 수를 함께 갱신합니다. 현재 표는 179행이며(2026-10-21 승급 성격 선택 `RequestCharacterMetaPersonality` 행 삭제·EXACT 180→179; 2026-10-12 접속 종료 알림 확인 `RequestAcknowledgeExplorationClosure`, `GameRequestBridgeExplorationLogic`, maxCalls=2/refillPerSecond=1, sortOrder 173 추가; 2026-10-10 우편함 낙찰 대원 받기 `RequestClaimMarketAcquisition`, `GameRequestBridgeMarketLogic`, maxCalls=3/refillPerSecond=0.2 추가; 같은 날 보상 칸 장비 툴팁의 읽기 전용 기본 성능 조회 `RequestGetEquipmentSpecs`, `GameRequestBridgeCharacterLogic`, maxCalls=4/refillPerSecond=1, sortOrder 172 추가) `RequestUseMasteryItem`은 `GameRequestBridgeCharacterLogic`, Maker 전용 미니게임 미리보기 `RequestCalculateMiniGameTest`는 `GameRequestBridgeSessionLogic` 소유입니다. 외모 후보 페이지 조회 `RequestCharacterAppearancePage`는 `GameRequestBridgeCharacterLogic` 소유, maxCalls=6/refillPerSecond=3입니다. 운영 화면의 조회·변경 RPC 19개(140~158)도 같은 표에 있습니다. `RequestExecuteOperatorForm`은 목록→상세→저장을 연속 사용할 수 있도록 maxCalls=4/refillPerSecond=1이며, 권한·감사·중복 요청 방지는 그대로 적용합니다. sortOrder는 행 수와 별개인 고유 값입니다. GetRequestBridgeLogicName은 CSV에서 읽으므로 별도 if 매핑을 추가하지 않습니다. native 등록과 서버 로컬 제한이 같은 표를 사용합니다. 공용 보스 리플레이 준비 RequestSharedBossReplayReady는 GameRequestBridgeExplorationLogic 소유, maxCalls=4/refillPerSecond=1입니다. 준비 요청도 소유자·입력·계정 FIFO 검증을 거치며 전투 결과를 변경하지 않습니다.
계정 외형 프리셋 저장 RPC RequestSaveAppearancePreset은 GameRequestBridgeCharacterLogic 소유이며 maxCalls=3/refillPerSecond=1이다. 외형 미리보기·프리셋 설명 문구는 LocaleCharacterData의 ui.character.appearance.* 및 ui.character.preset.* 키를 편집한다. ui.character.appearance.unchanged는 같은 외형의 유료 적용 차단 안내이며 무료 프리셋 저장은 막지 않는다. 프리셋은 Resources의 선택 필드로 저장하므로 별도 CSV 슬롯 데이터나 DataStorage 키를 추가하지 않는다.

외형 미리보기와 유료 거래 대기 상한은 OperationsPolicyData.csv의 UI_APPEARANCE_TIMEOUT_SECONDS(현재 8초)를 공유한다. LocaleCharacterData.csv의 ui.character.appearance.preview_retry·apply_retry·retry_apply는 미리보기 재불러오기와 동일 유료 요청 재확인 문구다. 유료 재확인 시 거래 ID와 외형은 변경하지 않는다. 같은 상한은 대원 정보 Snapshot 조회에도 적용하며 ui.character.appearance.snapshot_retry·retry_snapshot·after에서 대원 정보 재조회·변경 후 버튼을 번역한다. 프리셋 저장 응답은 현재 미리보기의 소스 revision만 안전하게 갱신하며 진행 중인 로딩은 다시 검증한다. ui.character.appearance.preset_changed는 변경된 소스 프리셋의 재불러오기·초기화 안내다. resourceDataVersion은 캐릭터 조회 DTO의 지갑 표시 비교용 메타데이터이며 저장 스키마나 CSV 열이 아니다. apply_retry·retry_apply는 일시적 구매/적용 거절에도 사용하며 같은 거래 ID를 유지한다. 늦은 대원 조회도 resourceDataVersion으로 변경권·차원 결정 수량의 신선도를 비교한다. 대상 대원이 사라진 외형 방문은 기존 CHARACTER_NOT_FOUND 안내(ui.character.053)를 사용하며 새 로케일 키나 저장 필드를 추가하지 않는다. 외형 방문 기록의 wingCosmeticId는 클라이언트 방문 상태이며 Resources 영구 저장 스키마나 CSV 열을 추가하지 않는다. 프리셋 저장 응답에서 소스 revision·존재·available이 유효하지 않으면 ui.character.appearance.preset_changed를 안내하고 유료 확정을 차단한다. 소스 슬롯 저장 시간 초과는 기존 ui.character.preset.retry를 사용하며 새 번역 키나 저장 열을 추가하지 않는다.

PersistenceRuntimePolicyData의 RPC_TOTAL_MAX_CALLS(기본 80)와 RPC_TOTAL_REFILL_PER_SECOND(기본 40)는 계정 총량 token bucket의 용량/초당 충전량입니다. 함수별 제한과 함께 적용됩니다. 표는 17행이며 수치 조정 후 정상 화면 전환·조회 burst가 막히지 않는지 Maker/Private Release에서 확인해야 합니다. 로컬 보안 검사는 node tools/msw/audit_security_hardening.cjs로 실행합니다.

WorldShop CHARGE 상품은 판매를 종료할 때 ShopProductData.csv의 enabled만 false로 전환하고 행과 productId·grantItemId·grantQuantity를 유지합니다. 서버는 disabled CHARGE 정의도 구매 이행용 인덱스에 남겨 지연/중복 결제 콜백을 처리합니다. 과거 SKU ID 재사용이나 지급 정의 변경은 금지하며 새 상품은 새 ID로 등록합니다. 기존 영수증의 실지급량은 현재 카탈로그 수량으로 재계산하지 않습니다.


탐험 가속권 및 개인 거점 장식은 폐지했다. 해당 상품·재화·장식 카탈로그·지급 규칙을 재생성하지 않는다. `AllianceShopData`는 판매 항목이 없어 헤더만 있으며 manifest 최소 행 수 0을 허용한다.

월정액의 자동 슬롯 추가 혜택 및 자동 탐험 시간 상·하한 규칙은 폐지했다. `PersistenceCodecAliasData`의 `autoSlotBonus` 두 항목은 이미 저장된 압축 키의 해석을 위한 고정 사전이므로 삭제·재번호화하지 않는다. 신규 혜택 계산 및 클라이언트 응답에는 이 필드를 생성하지 않는다.

## 현재능력·잠재력 별 표시

현재능력은 `character.ability`(기본 6스탯 합), 잠재력은 `character.potential`을 그대로 사용한다. 별 5개=100, 별 1개=20이며 10단위 내림을 하지 않는다. 별 자산은 `PresentationAssetData`의 `UI.CHARACTER_ABILITY.GOLD`·`OUTLINE`, 표시는 `LocaleCharacterData`의 `ui.character.rating.label`·`values`·`promotion`을 편집한다. `values`의 %s 두 개 순서는 현재능력·잠재력, `promotion`(%s차) 키는 남아 있으나 대원 표시에 쓰지 않는다(레벨 Lv1~50이 승급차수를 함축). 잠재력 밖은 오른쪽에서 짙은 실루엣으로 채우고 남은 성장 여지는 회청색 윤곽만 표시한다. 스탯·아이템·버프를 합산한 전투력을 이 별에 넣지 않는다. UI 재생성·테마 패치 뒤 `node tools/msw/builders/author_character_ability_stars.cjs`를 실행한다.

## 원정대 레벨 경험치 (임시 밸런스)

`SettlementRuleData.csv`의 `EXPEDITION_SETTLEMENT_XP=10`은 일반 수동·자동 탐험 결산 1회당 계정 XP다. 다음 레벨까지 필요한 XP는 Lv1~N이 `EXPEDITION_LEVEL_EARLY_XP`(jsonValue 정수 배열, 칸 번호=레벨, 현재 `[20,40,60,80,100,120,145,170,200]`)이고 그 뒤는 `EXPEDITION_LEVEL_XP_BASE(80) + EXPEDITION_LEVEL_XP_STEP(15) × 현재 레벨`이며, `EXPEDITION_LEVEL_SOFT_CAP(100)` 이상에서는 `EXPEDITION_LEVEL_POST_CAP_MULTIPLIER_BP(40000)`만큼 곱한다. 연습·취소·중복 결산은 제외하며 초과 XP는 이월한다. 캐릭터 경험치와 독립된 값이다. 이 행들만 바꾸면 지급량과 성장 속도를 조정할 수 있다. 필요 XP를 낮추면 이미 XP가 쌓인 계정은 다음 결산 때 여러 레벨을 한 번에 올리고 레벨마다 보상을 받는다(로드만으로는 오르지 않음). 배열은 빈칸 없는 1 이상 정수여야 하며 아니면 결산 카탈로그가 실패한다. `ui.expeditionheader.*` 문구는 `LocaleHeadquartersData.csv`가 소유한다.


### 월정액 구매·일일 지급·정산 정책 (2026-09-10)

- 상점 PACKAGE(패키지) 탭의 월정액(`CASH_MONTHLY_PASS`)은 30일 이용권이며 유료 차원결정 16개로만 구매한다(`currencyKey=paid_dimension_crystal`). 무료 차원결정으로는 살 수 없고, 유료분이 모자라면 `RESOURCE_LOW_paid_dimension_crystal`로 거절한다. 매일 지급되는 차원결정 2개는 무료 차원결정이다. 이전 800월드코인 상품(`H7TIPAQXX`)은 `CASH_MONTHLY_PASS_WORLD`(`enabled=false`) 행으로 남겨 판매하지 않고, 늦게 도착한 결제의 이행만 받는다. 서버 일반 entitlement 지급 경로는 월정액을 허용하지 않는다.
- 차원결정 유료/무료: `wallet.dimension_crystal`은 총량, `Resources.paidDimensionCrystal`은 그중 유료분이다. 무료 = 총량 − 유료. 일반 소비는 무료분부터 줄고(소비 뒤 유료분을 총량 이하로 맞춤), 유료 전용 상품만 유료분을 직접 차감한다. 유료분은 월드코인 결제 충전(첫 구매 보너스 포함)·운영자 권한 우편으로만 늘어난다. 그 밖의 지급은 모두 무료다. `paid_dimension_crystal`은 충전 외 상품 종류에 사용할 수 있으며 월정액·스타터와 앞으로 추가할 프리미엄 상품의 결제 통화다. 스타터는 차원결정을 지급하지 않는다.
- 월드코인 직접 판매는 CHARGE 탭의 기존 차원결정 충전 6개 상품만 허용한다. CHARGE 행은 `world_coin`·`ITEM`·`dimension_crystal` 조합이어야 한다. 숨긴 구버전 월정액(`CASH_MONTHLY_PASS_WORLD`, `H7TIPAQXX`)은 과거 결제 이행용으로만 남긴다. 그 밖의 월드코인 상품은 카탈로그 로드를 실패시킨다.
- 우편 첨부의 최상위 `paidDimensionCrystal`(0 이상 정수)은 운영자 보상·대량 우편처럼 FROZEN이면서 운영 작업 ID가 있거나, 수령 시 현재 서버 기록에서 활성 전체 캠페인임이 확인된 우편에서 유료로 지급한다. 승인 없는 개인 템플릿 우편은 같은 수량을 무료 차원결정으로 지급하고 `DE-MAIL PAID_CRYSTAL_AS_FREE` 경고를 남긴다. 기존 전체 우편의 기수령 잔액·영수증은 소급 변경하지 않는다.
- 리그 진행권(2026-10-10)은 ResourceLedger 항목이 아니라 League 도메인 `ticket.balance`이므로, 에너지처럼 운영자 개인 보상의 품목 그리드(`league_ticket`, `LEAGUE_TICKET`)에서만 첨부한다. 서버가 첨부 최상위 `leagueTicket`으로 쓰며, 우편 템플릿 CSV(`GeneralMailTemplateData.csv`)에 넣으면 카탈로그 로드가 `leagueTicket#operatorOnly`로 실패한다. 아이콘은 `PresentationAssetData`의 `UI.RESOURCE.LEAGUE_TICKET`이다.
- 운영자 보상 우편·대량 우편은 운영 화면의 "차원결정 구분" 체크(유료/무료)로 첨부의 차원결정을 서버 검토 시점에 다시 쓴다. 유료 체크 → 모든 차원결정을 `paidDimensionCrystal`로, 무료 체크 → `items.dimension_crystal`로 옮긴다. 개인 보상은 선택한 품목 또는 호환 템플릿에 차원결정이 들면 체크가 필수(`CRYSTAL_GRADE_REQUIRED`), 대량 우편은 `opsbulk prepare(-profiles) ... [PAID|FREE]` 여섯째 인자이며 비우면 템플릿 그대로 보낸다. 템플릿 CSV의 기재 방식은 기본값일 뿐이다.

- 구매 성공 시 `max(현재 시각, 기존 만료 시각) + 30일`로 만료를 연장한다. 한국 04:00(UTC 19:00)부터 다음 초기화까지의 게임일에 접속하면 하루 한 번 차원결정 2개를 자동 지급하며, 접속하지 않은 날은 적립하지 않는다. 구매 당일에도 같은 일일 지급 규칙을 적용한다. 연속 접속 중 날짜가 바뀌면 60초 이내 확인한다.
- `Resources.convenience.monthlyPass`에 `expiresAtUtcMs`와 `lastDailyGrantDay`를 저장한다. 일일 지급 표식과 재화는 하나의 원자 저장으로 확정한다. 월드샵 결제는 구매 ID별 영구 영수증과 만료 연장을 원자 저장한 뒤 성공 응답하므로 재전송으로 중복 연장하지 않는다.
- 일반 수동·자동 탐험 시작 시 `dungeonConvenience.mesoMultiplierBp`를 10000 또는 15000으로 고정한다. 정산 시 마석 환산분을 포함한 기본 메소 전체에 적용하고 소수점은 버린다. 연습전과 챔피언스 리그에는 적용하지 않는다. 기존 저장 정산은 재산출하지 않는다.
- 결산 하단에서 마석 환산 → 기본 메소 확정 → 작은 `x1.5` 표시 → 0.85초 추가 카운트업 → 기존 메소 아이콘의 상단 HUD 비행 → HUD 숫자 반영 순으로 재생한다. 비구독자는 배율 단계를 건너뛴다. 닫기 시 타이머와 연출을 취소한다.
- 현재 상품·경험치·보상 트랙으로서의 시즌패스는 제거했다. 과거 저장값은 읽을 때 제거하고 압축 저장 사전의 기존 슬롯은 하위 호환을 위해 유지한다. 월정액 보급품 증가 및 자동 슬롯 추가 혜택은 없다.

리그 진행권은 `LeagueRuleData.TICKET_MAX=10`으로 무료 일일 지급 상한, `TICKET_HOLD_MAX=20`으로 유료 구매 후 총 보유 상한을 분리한다. `TICKET_RECHARGE_AMOUNT=5` 묶음이 전부 들어갈 때만 구매한다(보유 15장 이하 구매 가능, 16~20장 구매 불가). 기존 초과 보유분은 일일 지급·저장·재접속·진입 실패 환불에서도 보존한다. 기존 일일 3회·차원결정 비용 1/2/3개·거래 영수증과 저장 키는 유지한다.

### 임무와 업적 편집 (2026-09-10)
동적 UI 문구 보존: `ExplorationJournalPresenterLogic.Copy`의 `ui.manual.journal.*`(action/trace/health 하위 키 포함), `MiniGameTestUILogic.Copy`의 `ui.minigame.test.*`(description/grade/theme 조합 포함), `RunHistoryPresenterLogic.Copy`의 `ui.runhistory.*`도 실제 참조다. 전체 키 리터럴 검색만으로 미사용 판정하지 않는다. 이들에서 삭제됐던 55개 키를 복원했으며 미니게임 그림의 안내·범례 16개는 `ui.minigame.visual.*`로 관리한다. 모두 `LocaleAdventureData.csv`와 `ContentLocaleKeys.csv`에 함께 등록하고 KO/EN 값을 유지한다.
`QuestAchievementUILogic.Copy`가 조합하는 `ui.p2.objectives.*` 상태·보상 문구도 `LocaleLiveServiceData.csv`와 `ContentLocaleKeys.csv`에 함께 유지한다. `achievements_summary`, `claim_all`, `claim_short`, `claim_success`, `claimed`, `completed`, `gold`, `in_progress`, `locked`, `points`, `reset_hint`, `retry`, `sort_hint`는 문자열 조합으로 참조되므로 전체 키 리터럴 검색에 없다는 이유로 삭제하지 않는다.
`ObjectiveDefinitionData.csv`의 목표값(`targetValue`와 `conditionsJson` 내부 targetValue를 함께), 보상(`rewardJson`, 권장 `{"items":{"gold":500}}`), 순서와 enabled를 편집한다. 제목/설명은 `LocaleLiveServiceData.csv`의 해당 title/description 키로 관리한다. 기존 objectiveId는 수령 상태의 식별자이므로 재사용하지 않는다.
2026-10-07 활성 업적 54개는 `rewardJson.items`에 `gold`와 `expedition_token`을 함께 넣는다(1단계 예: `{"items":{"gold":1000,"expedition_token":100}}`). 종류별 달성 순서 1~6단계 메소는 1,000·3,000·10,000·30,000·60,000·100,000, 토큰은 100·500·2,000·3,000·5,000·10,000개다. 7~9단계 메소는 150,000·250,000·500,000, 토큰은 각 10,000개다. 출석 7일은 3단계이며 리그 다이아 우승은 목표값 1이어도 리그의 마지막 5단계다. 비활성 행은 보상 단계를 세지 않는다. 첫 탐험 스킬석·리그 각인 재료는 제거하지 않는다. 이미 CLAIMED인 업적은 보상 변경으로 재지급하지 않으며 ID·기존 진행도·수령 기록과 일일 보상은 유지한다. 상세 구간은 `Docs/GDD_Appendices/12_Progression_Economy_Master_Data.md`의 업적 보상 표를 따른다.
일일임무는 kind=QUEST, cycle=DAY, parentObjectiveId=DAILY, activityPoints=10~20, rewardJson={}이다. 점수 보상은 factType=DAILY_POINTS, parentObjectiveId=DAILY_REWARDS, activityPoints=0이다. 업적은 kind=ACHIEVEMENT, cycle=NONE, activityPoints=0이다. 현재 투영은 단일 누적 조건을 사용하며 각 단계에 독립 ID를 둔다. 지원 누적은 LOGIN, DUNGEON_CLEAR, DUNGEON_ENTER, LEAGUE_ENTER, CHARACTER_RECRUIT, CHARACTER_RETIRE, CHARACTER_PROMOTE, EQUIPMENT_EQUIP이고 EXPEDITION_LEVEL은 현재 원정대 레벨이다.

`ObjectiveProgressLogic.IsCounterMilestone`은 단일 `AT_LEAST`, 비반복, 빈 dimensionKey/dimensionValue, 정의와 조건의 factType 일치에 한해 전체 누적값으로 진행도를 재계산한다. 필터·고유값·반복 조건은 이벤트별 진행도를 보존하며 전체 횟수로 덮어쓰거나 전체 카운터의 초기값으로 사용하지 않는다. 필터 업적의 과거 이벤트를 소급 복원하는 기능은 아니다.

첫 탐험 행 `ACH_FIRST_NORMAL_ESCAPE`(2026-10-02 개편)는 `eligibilityKey=FIRST_NORMAL_ESCAPE`, `rewardChoicesJson=[]`, `rewardJson={"items":{"skill_stone.skill_monster_mon_lava_fire_stone_ball":1,"gold":1000,"expedition_token":100,"promotion_speed_ticket_free":1}}`인 고정 보상이며(즉시완료권은 2026-10-10 추가로 튜토리얼 `FINISH_FIRST_SCOUT`에 쓰이며 기수령 계정에는 소급되지 않는다) 첫 STANDARD 정산이면 결과와 무관하게 자격을 만든다(연습 제외). 보상 스킬석은 온보딩의 장착 단계와 마법사 고유스킬 `불씨` 연계를 전제로 하므로 바꿀 때 `TutorialStepData`와 업적 설명 문구도 함께 고친다. 아래 선택형 규칙은 후보가 있는 업적에만 적용한다. 선택형 업적은 `rewardChoicesJson`에 `[{"choiceId":"skill_guard","itemId":"skill_stone.skill_guard","amount":1}, ...]`처럼 서버 허용 후보를 작성한다. 이 경우 `rewardJson`은 빈 보상을 사용하고, 일반 일괄 수령이 후보를 임의 선택하지 않는다. `eligibilityKey`가 있으면 단순 누적 카운터 대신 서버가 저장한 자격을 사용한다. 과거 미수령 offer·기수령 flag는 같은 계정 1회 권리로 이어받으므로 `ACH_FIRST_NORMAL_ESCAPE` ID를 변경하거나 중복 행을 만들지 않는다. 별도 첫 탈출 팝업을 만들지 않는다.
기본 일일임무: 출석 1회 10점, 탐험 시작 1/3/5회 각 20점, 리그 시작 3회 20점, 리그 시작 1회 10점, 캐릭터 영입 1회 20점(총 120점; 최종 보상 요구 100점). 점수 보상은 40/60/80/100점에 각각 메소 5,000 / 원정대 토큰 100개 / 마법각인 정제석 1개 / 차원 결정 1개. 초기화는 한국시간 매일 04:00(UTC 19:00)이다.

### 원정대 레벨업 에너지 (2026-09-10)

원정대 레벨 상승마다 현재 에너지에 100을 추가한다(30 → 130, 한 번에 두 레벨 상승 시 +200). 단 보유 상한 `ENERGY_HOLD_MAX=1000`을 넘는 부분은 지급하지 않는다(950에서 레벨업하면 1000). 같은 결산에서 레벨당 무료 스카우트권(`scout_ticket_free`) 1장과 무료 차원결정 1개(`dimension_crystal` 총량만 증가, `paidDimensionCrystal` 불변)도 지급한다(`SCOUT_TICKET_FREE_PER_LEVEL`·`DIMENSION_CRYSTAL_FREE_PER_LEVEL`, `ExpeditionProgressionDomainLogic.ApplyLevelItems`). 레벨업 안내 카드는 세 보상을 우편함식 아이콘 슬롯으로 보여 주고, `획득하기`를 누르면 확인 레벨을 저장한 뒤 공용 획득 연출(`RewardAcquireOverlayLogic`)을 재생한다. 지급은 결산 시점에 이미 끝났으므로 카드는 표시·확인만 한다. PlayerCore·Resources·결산 영수증을 같은 UoW로 저장하며 중복 결산·팝업 재확인으로는 추가 지급하지 않는다. ENERGY_MAX=100은 자연회복 상한이며 보유 상한은 `ENERGY_HOLD_MAX=1000`이다. 유료 충전은 `ENERGY_PURCHASE_AMOUNT`(묶음당 에너지)·`ENERGY_PURCHASE_CRYSTAL_COST`(묶음당 차원결정)로 조정한다. 구매창 문구는 `LocaleHeadquartersData.csv`의 `ui.headquarters.energy_purchase.*`다. 100 이상에서는 회복 시간을 누적하지 않고, 소비 후 100 미만이 된 시점부터 기존 6분당 1 회복을 재개한다. 저장·재접속·취소 환급은 초과분을 보존한다.

일일·주간 초기화 시각은 `UtcSchedulePolicyLogic`이 소유합니다: 일일 한국 04:00(UTC 19:00), 주간 월요일 한국 04:00(일요일 UTC 19:00). `CalendarRuleData.csv`는 24시간·7일의 길이만 정의하며 초기화 시각 조정용이 아닙니다. 출석과 월정액은 연속 접속 중에도 60초 주기로 확인합니다.

`LoadingScreenData.csv`: FOREST/LAVA/SNOW/RUINS/CANYON 테마별 원본 `ruid`, 이름 키, `phoneRuid`·`tabletRuid`를 관리한다. 로딩 배경은 `phoneRuid`(960×540)·`tabletRuid`(1280×720)·원본 `ruid`(1672×941)를 화면 크기에 따라 3단계로 선택한다. 유효 가로폭은 min(ScreenWidth, ScreenHeight×16/9)이며 첫 선택은 1440px 이하 PHONE, 1440px 초과·1840px 미만 TABLET, 1840px 이상 ORIGINAL이다. 표시 중 0.2초마다 크기를 확인하고 약 0.3초 이상 안정된 뒤 PHONE→TABLET는 1560px 초과, TABLET→PHONE은 1320px 미만에서 교체한다. ORIGINAL 승급은 1880px 이상, ORIGINAL에서 축소본으로 전환은 1760px 미만이다(1320px 미만이면 PHONE으로 직접 전환). 새 이미지를 preload한 뒤 교체하며 실패하면 기존 이미지를 유지하고 2초 후 재시도한다. 세션·크기 변경으로 오래된 응답을 무효화하고 팁·진행률·최소 표시시간은 초기화하지 않는다.  `LoadingTipData.csv`: `routeTag`는 COMMON 또는 테마 ID, `localeKey`는 `LocaleAdventureData.csv`의 ui.loading.*. 풀 선택이 먼저 50:50이고 내부는 균등 선택이므로 weight는 호환 열로 1을 유지한다. 현재 20개 팁(공용 `TIP_COMMON_1~10` 포함)은 수정·추가 가능하며 공용과 각 테마에는 최소 한 행을 유지한다. `tools/msw/builders/write_loading_catalogs.cjs`는 초기 콘텐츠 재생성용으로 수동 수정한 팁을 덮어쓰므로 주의한다.

로딩 재생성은 기본 dry-run이며 `--publish`를 명시할 때만 저장한다. 공유 번역의 `ui.loading.*` 이외 레코드는 원래 순서와 셀 표현을 보존하고, 공용 CSV 파서가 허용하는 마지막 빈 줄도 유지한다. 변경 후 `node --test tools/msw/tests/tooling/loading_catalog_generation.test.cjs tools/msw/tests/tooling/loading_artwork_integrity.test.cjs`로 재생성 멱등성과 에셋 연결을 확인한다.

협곡은 `themeId`/`routeTag`가 CANYON이어도 기존 `TIP_UNDERWATER_*` 및 `ui.loading.*.underwater*` 식별자를 호환용으로 유지한다. 각 `Locale*Data.csv`는 `Key.localeCompare(otherKey, "en")` 순으로 정렬하고 모든 활성 언어의 번역값을 채운다. 새 번역 키는 같은 변경에서 `ContentLocaleKeys.csv`에도 등록한다. 전체 키 목록의 정규 출력은 `generate_phase10_locale_visual_data.cjs`가 소유하지만, 정렬 오류·활성 언어의 빈 번역·등록 누락을 자동으로 고치지는 않고 먼저 거절한다. 입력과 키 집합을 맞춘 뒤 dry-run으로 변경 범위를 확인하고 게시한 후 `audit_phase10_data.cjs`로 검사한다. 이 감사는 `tooling` 및 전체 호스트 검사에도 등록되어 있다.

로컬라이제이션 열은 8개 표 모두 `Key,Source,Note,ko,en,zh-cn,zh-tw,ja,es` 순서다. 현재 6개 언어 모두 `LanguageOptionData.enabled=true`이며 등록된 5560개 키의 번역값이 채워져 있다. 빈 셀이 남으면 감사가 실패한다. 릴리즈 지원 언어 등록은 Maker에서 별도로 진행한다. 로딩·마법각인 재생성기는 Source를 한국어로 유지하고 기존 추가 언어의 번역을 보존한다. 이미 번역된 원문을 바꾸면 LOCALE_RETRANSLATION_REQUIRED로 중단하므로 원문과 번역을 함께 검토한다. 마법각인 생성기는 기존 상품의 가격·설명·worldProductId·순서를 유지하며 상품 설명과 기존 한국어 번역이 다르면 LOCALE_SOURCE_REVIEW_REQUIRED로 중단한다. 현재 주문서/정제석 가격은 각각 차원 결정 2/1개이고 정제석은 등급 상승 대신 옵션 수치를 재설정한다. 새 UI 문구 생성도 활성 언어의 번역 누락을 저장 전에 차단한다.

### 테마별 몬스터 약점 (2026-09-10)

순환 상성은 사용하지 않습니다. 숲=바람(WIND), 용암=얼음(ICE), 설원=화염(FIRE), 협곡=땅(EARTH), 유적=없음입니다. 해당 던전의 모든 일반·엘리트·일반 보스·히든 보스에 같은 약점을 적용합니다. 차원 침략자 보스는 테마에 관계없이 모든 속성 중립입니다. 몬스터 속성 기획에는 테마별 약점 하나만 존재하며 약점 외 속성은 중립입니다. 약점은 속성 피해 부분만 기존 배율 2배로 계산합니다(총 피해 100, 속성 비중 30%라면 130). 테마 공격은 용암=화염, 설원=얼음, 숲=땅, 협곡=바람입니다. 신규 run의 기본 공격에는 해당 테마 속성을 적용하고, 스킬북 효과는 몬스터·플레이어 공통 정의의 속성을 그대로 사용합니다. 기존 저장 run의 별도 패턴은 시작 당시 명세를 유지합니다.

`ContentThemeData.csv.weakElement`는 FIRE/ICE/WIND/EARTH 중 하나이며 RUINS는 빈 값입니다. `combatElement`는 공격 속성 필드이므로 약점 설정에 사용하지 않습니다. 등장 테마가 원본 몬스터 테마와 달라도 등장 테마가 우선합니다. 차원 침략자 보스 중립 규칙은 역할 판정으로 강제합니다.


### 플레이어 속성 계산 (2026-09-10)

플레이어는 화염·얼음·바람·땅의 속성 강화와 속성 저항만 사용합니다. 무기 속성이나 편성 위치로 방어 속성을 부여하지 않습니다. 동일 속성 반감, 자연·물 순환 상성, 빛·어둠 상성은 없습니다. 속성 강화는 해당 속성 피해에 반영하고, 상대의 해당 속성 저항은 속성 피해 부분에만 적용하며 최종 상한은 90%입니다. 몬스터는 별도로 등장 던전 테마의 약점 하나를 적용하고 유적·차원 침략자 보스는 중립입니다. 저장된 과거 방어 속성 값은 피해 배율에 사용하지 않습니다. 4대 속성이 아닌 과거 공격 속성 값은 속성 보정 없이 계산합니다.

협곡의 일반 출현 풀은 비행 여부와 무관한 동일 가중치이며 모든 비차원 몬스터에 회피 +500bp를 적용합니다. 명시적 던전 풀은 원본 테마가 다른 종을 재사용할 수 있으며 등장 던전의 공격 속성과 약점이 우선합니다. 기본 공격과 스킬의 DAMAGE 노드는 테마 공격 속성과 DUNGEON_THEME_ELEMENT_SHARE_BP를 사용합니다.


### 숲·불·유적 던전 테스트 로스터 (2026-09-09)

정식 일반 풀은 던전당 일반 2·정예 2·일반 보스 1종, 전체 100행(manifest EXACT 100)입니다. 테마별 공용 몬스터 10종에서 정예가 다음 등급 일반과 같은 ID·스킬·기본 능력치를 사용합니다. 일반 보스 20종은 던전별 서로 다르며 히든·차원은 별도 풀입니다. 기존 `DUNGEON_ROLE_STAT_BP_JSON`·정예 공격/방어 50% 약화를 유지합니다. 풀·마스터·외형·드롭·정렬된 로케일·스킬/아이콘/연출 매핑을 함께 수정하고 `generate_content_datasets.cjs --publish`와 `generate_monster_skills.cjs --publish`를 실행합니다. `dungeon_monster_roster.cjs`가 50/20/5/4·등급 전환·궁극 9개를 검증합니다. 풀에서 제외한 정의는 저장 호환으로 남기고 대표 스킬의 획득을 비활성화하며, 드롭 확률도 0으로 둡니다. 일반 후보 최소 종수 2와 전투 마릿수 3~4는 별개입니다.


### 메이플노트 클래식 무기 원본 카탈로그 (2026-09-09)

- `WeaponSourceData.csv`: 요청된 16분류의 무기 478개. 원본 아이템 ID·이름·분류·요구 레벨·요구 조건 JSON·능력치 표기 JSON·상세 조회 상태·출처 URL을 보존합니다.
- `WeaponSourceVisualData.csv`: 같은 `sourceItemId`로 연결되는 avataritem RUID·슬롯·아이콘·검색어·매칭 상태 478행입니다. 419행은 리소스를 확인했으며 59행은 `NOT_FOUND`입니다. 미확인 행의 RUID·아이콘·슬롯은 비워 둡니다.
- `WeaponSourceCatalogLogic`이 두 표의 PK·FK·레벨·JSON·RUID 형식을 검증하고 복사본을 조회합니다. `ProjectReadinessLogic`에 로딩 검증을 연결했습니다.
- 원본 478종 중 90제 이하 한손검 10종·스태프 10종·활 10종을 선별해 출시 무기로 등록했습니다. `EquipmentCatalogData`는 총 82종(출시 무기 30·기존 호환 무기 20·방어구 15·장신구 17)이며, 기존 무기는 `dropEnabled=false`로 일반 드롭에서 제외합니다. 나머지 원본은 자동 합류하지 않으며 원본 요구 레벨·공격속도 표기는 게임 내 장비 Lv·초 단위 공격 간격과 별개입니다.
- 원본 목록의 레벨 `-`는 빈 셀, 상세 페이지가 제공되지 않는 14개는 `DETAIL_UNAVAILABLE`와 빈 JSON으로 보존합니다. 0 또는 추정 능력치로 대체하지 않습니다.
- 리소스 조회는 MSW 공식 `searchAvatarItems`와 전체 avataritem 목록 대조, `getResourcesBatch` 상세 확인으로 수행했습니다. 한글 공백 차이는 정규화하고, 영문으로만 등록된 레이븐·크림슨·스톰시어와 원본 ID로 영문을 확인한 항목 등 26개는 `TRANSLATED_NAME`으로 구분합니다. 동일 이름에 한손/두손 후보가 있으면 원본 무기 분류에 맞는 슬롯을 우선합니다.
- 추가·수정 후 `node tools/msw/audit_weapon_sources.cjs` 및 전체 데이터 감사를 실행합니다. 미확인 항목은 정확한 자산 확인 후 RUID·슬롯·아이콘·매칭 상태를 함께 갱신합니다.
- 분류별 수와 미확인 목록: `Archive/Operations/20260911/Weapon_Source_Import_20260909.md`.


## 원본 스킬트리 카탈로그 (2026-09-09)

- `SkillSourceData.csv`: 전사·도적·궁수·마법사·해적 12개 직업 분기, 스킬트리 357행. 원본 이름·ID·최대 레벨·레벨별 수치를 보존한다. 숫자 ID가 없는 원본 5행은 빈 ID와 안정적인 로컬 키를 사용한다.
- `SkillSourceVisualData.csv`: 스킬별 리소스 패키지·아이콘 RUID·이름/ID 일치 상태·애니메이션 확보 상태 357행.
- `SkillSourceAnimationData.csv`: 찾은 패키지의 모든 animationclip 역할/변형 694행, 고유 RUID 501개.
- `SkillSourceCatalogLogic`과 원본 3개 CSV는 과거 저장·리플레이 해석용 내부 호환 자료다. 현행 시연·신규 선택 풀과는 분리하지만, 원본 스킬 ID·종류·레벨별 사실의 호환 검증은 시작 시 유지한다. 아이콘·클립·대체 연출표의 오류는 별도 `PRESENTATION` 제한으로 처리하며 게임 업무의 시작 조건으로 삼지 않는다. 시연과 보유 스킬의 정본은 `UniqueSkillEvolutionData`와 `MonsterSkillData`다. 현재 제품은 일반 고유스킬 1~5차 총 50종과 몬스터 스킬 189종이며, 로더는 그 개수를 상한으로 두지 않는다. 각 일반 고유스킬 행은 차수와 `behaviorKey` 필수 매개변수를 검사하고 `generationEnabled`로 해당 차수 신규 지급만 제한한다. 한 차수만 추가할 수 있다. 구형 이관 후보는 `SkillLegacyPoolData`에 고정되어 있어 계열이나 몬스터를 늘려도 같은 구형 입력의 결과가 바뀌지 않는다.
- 기존 `unique_first_job_*` 및 이전 고유 스킬은 캐릭터 로드 시 기존 획득 스킬 목록으로 이관하고 이후 승급은 차수별 독립 추첨한다. 구형 일반 슬롯은 몬스터 스킬로 전환하며 레벨·숙련도·빈 슬롯을 유지한다. 기존 정의는 저장 해석용이며 신규 선택 목록에 포함하지 않는다. 전환 구현: `CharacterDomainLogic:BackfillCharacterSkills`, `SkillDefinitionCatalogLogic:ResolveRetiredSlotSkill`.
- 상세 결과와 재검토 대상: `Archive/Operations/20260911/Skill_Source_Import_20260909.md`. 데이터 회귀 검증: `node tools/msw/audit_skill_sources.cjs`.

### 출시 무기 편집

`EquipmentCatalogData.csv`의 `dropEnabled`는 일반 드롭 포함 여부(필수 true/false), `rangeBonusCells`는 미장착 기본 1칸에 더하는 정수 칸 수(빈칸은 0), `sourceItemId`는 `WeaponSourceData`의 원본 ID입니다. 출시 검·스태프·활 30종은 각 무기군에서 장비 Lv별 1종씩이며 기존 무기 20종은 `enabled=true`, `dropEnabled=false`로 저장 호환성을 유지합니다.

2026-10-01 사거리 기준은 검 1칸·창 2칸·활 3칸·스태프 4칸입니다. `rangeBonusCells`는 각각 0·1·2·3입니다. 기존 호환 무기도 해당 종류에 같은 보너스를 사용하며, `EquipmentCatalogLogic:ProjectCurrentItem`이 보유 장비를 최신 카탈로그로 투영하므로 저장 데이터를 다시 발급할 필요가 없습니다. 스태프는 장비 등급과 관계없이 동일하며, 추후 출시할 창도 2칸을 사용합니다.

공격력은 검의 `damageType=physical`이면 AD, 스태프의 `damageType=magic`이면 AP입니다. `attackIntervalSec`는 초 단위이고 `rangeBonusCells`는 육각 칸 수입니다. 선정은 원본 요구 Lv90 이하로 제한합니다. 장비 Lv·점수·이름·외형을 수정하면 `EquipmentData`, `EquipmentVisualData`, 로케일과 `master/equipment.json`도 일치시켜야 합니다. `weapon_launch_regression.cjs`로 풀·확률·수치·점수 동기화를 검증합니다.

- 수동 탐험 하단 기록·발자국 툴팁 문구: `LocaleAdventureData.csv`의 `ui.manual.journal.*`. 감지·시기·부상 판정은 기존 `ExplorationTraceTierData.csv`를 따릅니다. 이동 방향은 감지 성공부터 추가 감각 조건 없이 간선 이미지 회전으로 표시하며, 기록·툴팁의 방향 문구는 사용하지 않습니다. 기존 등급 ID와 로케일 키는 호환용으로 유지합니다. 최근/오래됨 표현 경계는 `TRACE_RECENT_TICKS`의 20틱입니다.
- 복수 흔적 안내는 `ui.manual.journal.trace.multiple_parties`와 `ui.manual.journal.trace.multiple_passages`로 구분합니다. 서버가 발견된 유효 흔적의 서로 다른 출처를 확인했을 때만 전자를 쓰며, 각 흔적의 시기·당시 상태 문구를 이어 표시하고 방향은 간선 이미지로만 표시합니다. 새 로케일 키는 `ContentLocaleKeys.csv`에도 등록합니다. 일반 `REMOVE_TRACE`는 통과 구간의 양 끝에 현재 노드가 포함된 자기 흔적을 양 끝 보관 기록에서 즉시 제거하고 별도 `REMOVE_ALL_TRACES` 이벤트와 구분합니다. 끝점이 없는 구형 기록에만 현재 노드 저장 위치를 기준으로 적용합니다. 먼 구간과 상대 흔적은 보존하며 카탈로그 수명에 따른 자연 소멸은 유지합니다. 관측 표시의 존재·만료는 원본 흔적이 권위이며 역사적 체력·부상과 저장된 기록은 제거 때 재작성하지 않습니다.

### 발자국의 과거 체력·부상 정보

흔적 생성 시 `ExplorationJournalDomainLogic.CaptureCondition`이 `condition.health`(HEALTHY/WORN/EXHAUSTED/UNKNOWN)와 `condition.injuryEvidence`를 저장합니다. 기존 HP 집계의 대원별 HP 비율 평균으로 70% 초과/30% 초과/이하를 분류합니다. `DIRECTION_AGE_AND_INJURY`에서만 `knownFootprints`와 탐험 기록에 대략적인 과거 상태를 공개합니다. 전력·정확한 HP·대원 정보는 공개하지 않습니다. 부상 징후는 노드 표식의 `BloodDrop`과 툴팁에 표시하며 간선에는 표시하지 않습니다. 생성 당시 정보가 없는 기존 흔적은 상태 미상입니다. 문구는 `ui.manual.journal.health.*`와 `ui.manual.journal.injury`를 사용합니다.

### 원정대 이름 변경권
`ResourceLedgerData.csv`의 `expedition_rename_ticket`은 WALLET/COSMETIC 아이템이며 초기 수량과 Maker 최소 수량은 0이다. `GrowthItemCatalogData.csv`가 아이템명·설명·아이콘과 소모품 탭 표시를 정의한다. 캐릭터 개명용 `rename_token`과는 별개다. 최초 프로필 설정과 마크만 변경은 무료이며 이후 이름 변경에 1개 소비한다. 지급·판매 경로와 가격은 아직 지정하지 않았다.

### 차원 침략 데이터

Maker 테스트에서는 운영자 콘솔의 `invasion`(별칭 `invasionnext`, `invasion.next`)을 실행하면 다음 수동·자동 탐험 1회의 첫 진행 틱에 차원 침략이 확정 발생한다. 반복 입력은 1회 예약을 유지하며 진행 중인 탐험에는 적용하지 않는다. 출발 실패·중복 요청은 예약을 소모하지 않고, 다음 출발 성공 시 소모한 뒤 이후 탐험은 기본 확률로 돌아간다.

- 현재 생성 결과는 `MonsterFullData`·`MonsterVisualData` 각각 149행, `MonsterDropData` 678행입니다. `ExplorationNumericRuleData` 389행, `CombatRuntimeRuleData` 152행(정예 노드 `DUNGEON_ELITE_COUNT_MIN/MAX`=2/2, 부하 `DUNGEON_ELITE_MINION_COUNT_*`=0, 평상시 정예 피해 배율 `DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP_JSON`(구 스탯 약화 `DUNGEON_ELITE_DEBUFF_BP_JSON`은 빈 호환 규칙), 히든·차원 보스 던전별 배율 `HIDDEN_BOSS_DUNGEON_SCALE_BP_JSON`·`DIMENSIONAL_BOSS_DUNGEON_SCALE_BP_JSON`(문자열 JSON `{dungeonId: bp}`, 미기재 10000), 일반 보스 2페이즈 `BOSS_PHASE_TWO_HP_BP`=5000, 최상급 추가 스킬 풀 `BOSS_EXTRA_SKILL_TOP_POOL` 문자열=LEGENDARY 등급 일반·정예·일반 보스 액티브 24종 skillId 쉼표 목록(히든·차원 보스 스킬 금지, 로더가 거부), 히든·차원 보스 단계 상한 `BOSS_TIER_SKILL_MAX_GRADE_1..4`), `AutoExplorationScoreRuleData` 170행이며 `DataSetManifestData`와 함께 검사합니다. 공유 보스 슬롯·틱 환산·위협 전환·전투 제한·기본 능력치·기여도 가중치/최소 지분은 `SHARED_BOSS_*` 행입니다. 혼잡 비용은 기존 `MANUAL_CONGESTION_SUPPLY_LOSS`를 재사용합니다.

- 몬스터 원본: `master/monsters.json`의 invader_g1~g4_scout/raider/elite 각 등급 3종. 생성된 `MonsterFullData.csv`를 런타임이 읽습니다. 원본 HP·공격력에 INVASION_MONSTER_STAT_BP=15000을 한 번 적용합니다.
- `MonsterDropData.csv`: 침략 일반·엘리트는 BASE의 dimension_crystal_fragment MATERIAL 500bp, minQuantity=maxQuantity=등급별 3/5/10/15. boss_dimensional_*는 BASE dimension_crystal CURRENCY 10000bp·1개입니다. 이 전용 행들은 기존 스킬석·숙련의 돌 드롭 커버리지 예외이며 다른 드롭을 섞지 않습니다.
- `DungeonDimensionalBossPoolData.csv`: 던전 등급당 지정 보스 1종, 던전당 1행. 기존 보스 난이도 수치는 유지합니다.
- `ExplorationNumericRuleData.csv`: INVASION_CHANCE_BP=0(출시 검증 전 비활성, 설계값 500=탐험당 5%), TRIGGER_TICK_RANGE=20, EROSION_INTERVAL_TICKS=40, MONSTER_STAT_BP=15000, ELITE_CHANCE_BP=2000, FRAGMENT_EXCHANGE_COST=100(모두 INVASION_ 접두사). 자연 확산은 간격당 맵 전체 1칸이며 보스의 발자국은 즉시 침식됩니다. 침략 시 일반 보스는 처치 보상 없이 철수하고 중앙 탈출 포트가 열립니다. 휴식 포트 시각은 ExplorationGradeRuleData의 360/420/480/540틱을 유지합니다. 드롭 확률·수량은 MonsterDropData 단일 권위입니다. 안내·오류 문구는 LocaleAdventureData의 ui.manual.168과 ui.manual.invasion.*에서 관리합니다.
- `ResourceLedgerData.csv`의 `dimension_crystal_fragment`는 WALLET/MATERIAL입니다. `GrowthItemCatalogData.csv`는 `kind=DIMENSION_FRAGMENT`, `storageCategory=MATERIAL`, `quantitySource=WALLET`과 아이템명·아이콘·설명을 소유합니다. 창고 정책은 `dimension_crystal_fragment` 아이템 ID를 교환 슬롯으로 분류합니다. 비용은 `INVASION_FRAGMENT_EXCHANGE_COST=100`에서 읽으며 1회 결정 1개를 지급합니다. 일반 드롭의 행운·반복 처치 배율은 침략 전용 드롭에 적용하지 않습니다.
- 전용 일반·엘리트에도 등장 던전 테마의 약점·공격 속성을 적용합니다. 중립 및 원본 패턴 보존은 역할이 `DIMENSIONAL_BOSS`인 보스에게만 적용합니다.
- 신규 교환 RPC는 `RequestRateLimitData.csv`에 같은 함수명과 소유 로직을 등록하고 `DataSetManifestData` 행 수를 맞춰야 합니다. `RequestExchangeDimensionFragments`의 소유자는 `GameRequestBridgeCharacterLogic`이며 정책은 maxCalls=3/refillPerSecond=0.5입니다. Maker 시작 검사와 미니게임 미리보기 요청도 `GameRequestBridgeSessionLogic`에 등록합니다. `PersistenceRuntimePolicyCatalogLogic.LoadRequestRateLimitSpecs`는 GameRequestBridge 계열 소유자만 허용하므로 fixture 로직 이름을 직접 등록하지 않습니다. 검증 기록은 `Docs/plan/Dimensional_Invasion_20260912.md`를 따릅니다.

### 원정대 개척 패키지 등록

`ShopProductData.csv`의 `CASH_STARTER_WEAPON`은 `paid_dimension_crystal`, 가격 `60`(임시·확정 대기), `STARTER`, 수량 `1`, 1회 주문 최대 `1`이다. 지급은 Lv.7 무기 선택권 1개이며 차원결정은 지급하지 않는다. 현재 `enabled=false`로 판매 목록에서 숨기고 `worldProductId`는 비워 둔다. 월드샵 직접 판매 상품으로 등록하지 않는다. 서버는 유료분만 차감하고 영구 `PlayerCore.starterPackage` 구매 기록과 자원을 함께 저장한다. 같은 구매 ID는 중복 성공, 다른 ID의 재구매는 거절한다. 과거 월드코인 판매 기록이 없어 스타터의 구버전 결제 이행 행은 필요 없다.

인트로는 `DialogScriptData.csv`의 `dialogId=INTRO` 대화와 `LocaleCoreExperienceData.csv`의 `dialog.intro.*` 문구를 사용한다. 신규 계정 첫 접속 시 1회 자동 표시하며 메인 안내 버튼은 없다. 재생 확인은 운영자 콘솔에서 `intro`(별칭 `intro.play`, `introreset`)를 실행한다. 명령 정의는 `CommandDefinitionData.csv`; `invasion`·`leagueticket`과 같은 Maker 전용 권한 경로를 쓴다.

미니게임 테스트는 `LocaleAdventureData.csv`의 `ui.minigame.test.*` 문구를 사용합니다. UI 재생성은 기존 화면 빌더 뒤에 `node tools/msw/builders/patch_minigame_test_ui.cjs`를 실행합니다. 테스트는 기존 Exploration 등급·테마·미니게임 규칙을 서버에서 그대로 계산하므로 별도 난이도 공식을 추가하지 않습니다. 테스트 스탯은 플레이 중 입력하며 실제 저장 데이터에 기록하지 않습니다.

### 치료소·스카우트 시설 분리 (2026-09-14)

시설 관리 탭은 치료소로 대체한다. 치료소는 5개 고정 슬롯을 제공하며 빈 슬롯의 + → 대원 목록 → 선택 → 무료 등록·치료 시간 확인 → 확인 순서로 중상 치료를 등록한다. 슬롯별 치료 상태·남은 시간·완료 수령·취소를 제공하며 서버도 동시 5명과 중복 대원·슬롯 점유를 검증한다. 스카우트 확률·잠재력 구간·성장 선호는 스카우트 탭에 표시한다. 스카우트·치료소 각각 우측 하단 업그레이드 버튼을 제공하고 팝업에서 레벨과 보유/필요 재료 및 시설 포인트(Lv5→6부터)를 확인한 뒤 강화한다. 하급·중급·상급 광석은 창고 > 재료에 표시한다. 마나석 3종은 탐험 정산 시 메소로 환산하므로 창고에 표시하지 않으며, 기존 지갑 보유량은 로드 마이그레이션에서 보상 없이 0으로 정리한다. 승급은 1~4차 각각 3·6·9·12시간 대기하며(승급 중 대원은 정비·탐험대원 선택 화면에 '승급중'으로 표시), 승급을 시작하면 완료 수령 전까지 취소할 수 없으며 소모 재화는 환불하지 않는다. 시간가속기(원정대 토큰 상점 2,000토큰, 차원결정 상점 2개) 1개로 진행 중인 승급 또는 스카우트 1건을 즉시 완료한다. 시설 화면의 교관 해제는 제거한다. 승급 인장·초월 핵은 신규 지급·천장 보정·시설 표시를 폐지하고 과거 저장 필드만 호환용으로 보존한다. 승급은 메소와 던전 파밍 재료(MAT_*_ESSENCE 계열)를 사용한다.

### 치료소·스카우트 데이터 저작 계약

- `LifecycleFacilityData.csv`: 스카우트 레벨별 확률(`weightLow`·`weightMid`·`weightHigh`·`weightRare` 상대 가중치, 현재 행 합 1000. 열 수가 `ScoutGenerationBandData.csv` 구간 행 수와 같아야 하며 2026-10-04부터 85~90을 `weightRare` 하나가 맡는다)·슬롯·선호 보정, 시설 강화 재료와 치료소 비용·시간 배율. `LifecycleJobData.csv`: 치료 시작 비용·기간·환불과 승급 비용. UI 팝업은 서버 `facilityRules.facilityUpgrades`·`clinicRules`를 표시하며 가격표를 별도로 복제하지 않는다.
- 치료소 5슬롯은 `ClinicSlotPolicyLogic`과 `FacilityClinicUILogic`의 고정 계약이다. 시설 레벨로 슬롯 수를 바꾸는 데이터 설정은 없다. `clinicSlotIndex`는 PendingJobs 작업에 저장한다.
- `GrowthItemCatalogData.csv`의 `low_ore/high_ore/rare_resource`는 `category=MATERIAL`, `quantitySource=WALLET`이다. 창고 표시를 위해 Inventory에 같은 수량을 복제하지 않는다.
- `ShopProductData.csv`의 `CASH_PROMOTION_SPEED`·`SUPPLY_PROMOTION_SPEED`는 시간가속기 상품으로 활성화하며 차원결정 2개·원정대 토큰 2,000개에 각각 1개를 지급한다. `promotion_speed_ticket`은 시간가속기의 현행 저장 ID다. 승급 인장·초월 핵 필드는 과거 저장 호환용으로만 유지한다.
- 치료소 UI 저작은 `tools/msw/builders/patch_facility_clinic_ui.cjs`가 소유한다. 기존 `build_facility_management_ui.cjs` 마지막에서도 호출한다. 신규 문구는 `LocaleHeadquartersData.csv`의 `ui.facility.clinic.*`, 정적 연결은 `LocalizedUIBindingData.csv`에서 관리한다.
- 시설 업그레이드 확인창(2026-10-09)의 행 이름은 `ui.facility.clinic.row_slots`·`row_time`·`row_potential`(`%s`=잠재력 하한)·`row_preference`·`row_heal`·`row_instant`, 비용 타일은 `cost_need`·`cost_have`·`cost_current`(원정대 레벨 조건), 백분율 값은 `value_percent`(`%s%%`)다. 제목 `benefit_hint`·`cost_hint`와 `benefit_none`은 그대로 쓴다. 예전 한 줄 문장 키 `benefit_slots`·`benefit_time`·`benefit_potential`·`benefit_preference`·`benefit_heal`·`benefit_instant`는 화면에서 쓰지 않지만 기존 번역 보존을 위해 남겨 둔다. 여섯 언어 CSV와 `tools/msw/translations/HQ_source.json`·`LocaleHeadquartersData.json`을 함께 유지한다. 비용·효과 수치는 계속 서버 `facilityRules`에서 온다.
- 치료 즉시완료 S 비용 확인 팝업(2026-10-11)의 문구는 `ui.facility.clinic.instant_title`(제목)·`instant_owned`(`보유 메소`)·`instant_cost`(`소모 메소`)·`instant_question`(`메소를 소모해 치료를 즉시 완료할까요?`)·`instant_short`(메소 부족 경고)·`instant_reload`(견적 없음)·`instant_yes`·`instant_no`다. 예전 한 문단 키 `instant_details`(`%s` 비용·보유)는 화면에서 쓰지 않지만 기존 번역 보존을 위해 남겨 둔다. 금액은 서버 견적 `instantGoldCost`와 지갑 `gold`를 천 단위 쉼표로 그대로 표시하며, 문구 행만 바꿔도 가격·요청에는 영향이 없다. 새 키는 여섯 언어 CSV·`ContentLocaleKeys.csv`·번역 JSON 두 곳에 함께 둔다.

마나석 3종의 `GrowthItemCatalogData` 창고 표시 행은 제거했다. `ResourceLedgerData` 등의 키와 탐험 카고·환산 규칙은 정산 호환을 위해 유지한다. `PlayerResourceMigrationSupportLogic`이 기존 지갑 잔액만 보상 없이 0으로 정리하므로 창고 행을 재생성하지 않는다.

### 아이템 표시 등급 (2026-09-15)

`GrowthItemCatalogData.csv`의 모든 행은 `visualGrade`에 COMMON/RARE/EPIC/LEGENDARY/ULTIMATE 중 하나를 지정하고 `visualGradeReason`에 획득 구간·희귀도 근거를 기록한다. 빈 값·오타는 카탈로그 로드 오류다. 상세 배정은 `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`의 아이템 등급 하단 띠 표를 따른다. 스킬석 PREFIX 행의 값은 기본값이며 실제 스킬 등급이 우선한다. 장비는 템플릿 레벨 2단위, 마나석은 하급/중급/상급을 일반/희귀/영웅으로 `ItemGradePresentationLogic`에서 해석한다. 표시 등급 변경으로 능력치·드롭·가격·보관 위치는 바뀌지 않는다.

### 운영 관리 화면 문구

현재 운영 화면의 제목·버튼·표 머리글은 `patch_operations_admin_ui.cjs`가 한글 본문으로 넣는다. 재생성 뒤 `generate_localized_ui_bindings.cjs --publish`가 고정 제목·버튼·표 머리글을 LocaleDataSet 키로 연결하고 `IsLocalizationKey`와 `AllowAutomaticTranslation`을 켠다. 편집 값은 DYNAMIC으로 유지한다. 이벤트·예약 공지·기능·전체 우편은 `Content/Editor`의 `Label0`~`Label6`과 기존 `ui.p2.admin2.*` 문구를 사용하는 목록/편집기로 연다. 단계 안내와 최종 확인은 콘솔 이동 없이 같은 화면에서 실행하는 흐름을 설명한다. 일정 입력은 기존 분 단위 한국 시간이며 저장값은 계속 Unix UTC 밀리초다. 운영 읽기 상단 DataFreshness는 별도 초 단위 formatter와 `ui.p2.admin2.workspace.data_*` 문구를 사용해 성공 시각/상태와 원천 관찰을 구분한다. 감사 읽기 불가/이전 이력은 `ui.p2.admin2.audit_history_unavailable`/`audit_history_retained`, 초기화 설정의 일시 조회 실패는 `ui.p2.admin2.reset.reason_backup_transport_unavailable`이며 확정 비활성과 다른 문구다. 이 동적 문구는 LocaleOperationsData와 ContentLocaleKeys에 함께 등록한다. AUTO30초와 표시 캐시 한도는 UI 로직 소유이며 새 정책 CSV/저장 필드를 만들지 않는다. 예약 공지의 서버 전달 순서는 시작/종료/반복 간격/표시 시간/우선순위/본문이다. 우편 템플릿의 제목·본문·보낸 이·보관 기간은 운영 조회 응답에 포함되며, 전체 우편과 선택 계정 보상에서 템플릿을 골라 사용한다.

### 창고 장비 표시 데이터 (2026-09-14)

카드 레벨과 정렬은 보유 장비의 equipmentLevel(없으면 minLevel, 기본 1)을 사용한다. 같은 레벨은 templateId, 동일 종류는 개별 itemId 순서로 묶으며 별도 저장 필드는 추가하지 않는다. bonuses의 0은 상세에서 숨기고 미세한 비영 값은 표시한다. P/M 설명은 LocaleAdventureData.csv의 ui.warehouse.attack_physical_help / ui.warehouse.attack_magic_help이며 ContentLocaleKeys.csv에 등록한다. 번역별 박스 크기는 뷰에서 실측하므로 수동으로 지정하지 않는다.

## 일반 고유스킬 1~5차 (2026-09-30)

`UniqueSkillEvolutionData.csv`는 일반 고유스킬 차수별 10종, 총 50행이다. 고유 레벨 상한은 Lv5이며 `SkillPowerScoreData`의 `UNIQUE_LEVEL` 1~5행을 사용한다. 2026-09-27 stage 5(`_s5`)에 생명의 윤환·반격의 성채·천영난무·겁화의 연쇄·절대영도·천뢰의 그물·역병의 수확·황혼의 처형자·특이점 붕괴·인과의 재연을 반영했다. 효과 수치·중첩 조건·주기·설명은 같은 행의 `parametersJson`/`descriptionTemplate`에서 관리하며 기존 1~4단계는 보존했다. 시전·타격은 기존 리소스를, 아이콘은 기존 독립 Lv5 이미지를 사용한다. 전승 상한 Lv4는 별도 `INHERITED_LEVEL`로 유지한다. 설계와 실측 기록은 `Docs/plan/Item_Skill_Balance_Execution_20260927.md`를 따른다. 옛 4=5 수치의 전투 결과를 새 Lv5의 검증 근거로 재사용하지 않는다.

밸런스는 `parametersJson`, 이름은 `displayName`, 설명은 `descriptionTemplate`에서 편집한다. 5단계 설명도 본문만 작성하며 `{스킬명}: ` 접두사를 중복으로 넣지 않는다. `{key}`는 그대로, `{key%}`는 BP÷100으로 출력한다. 각 일반 고유스킬은 해당 차수 행에 정의된 효과만 한 번 실행하며 다른 차수의 스킬을 별도로 누적 실행하지 않는다. 이전 차수 스킬과의 획득 연결은 없다. 로더는 행별 차수·필수 매개변수·정렬 순서를 검증하며 동일 기술 키의 5차수 완성이나 총 50행을 요구하지 않는다. 한 차수의 일반 고유스킬 행만 추가할 수 있다. 후보 추가 시 `DataSetManifestData.csv`의 `UniqueSkillEvolutionData` EXACT 기대 행 수도 함께 갱신한다. 스카우트 본부 `스킬 확률표`(2026-10-07)는 단계별 `generationEnabled=true` 후보 수로 `각 N%`를, `PromotionProgressionData.levelCap`으로 레벨 구간을 자동 표시하므로 후보 추가·지급 중지·레벨 상한 변경은 유료 스카우트권 확률 변경이다. 반영 전 공지하고, 표는 단계당 아이콘 10칸까지라 한 단계 후보가 10개를 넘으면 `DE-SCOUT SKILL_ODDS_SLOTS_OVERFLOW`가 나므로 `tools/msw/builders/lib/scout_skill_odds_ui.cjs`의 `SLOTS`를 함께 늘린다.

2026-09-27 후속 실측으로 생명·점화·서리·독·전격의 5단계 효과를 다시 조정했다. 현재 수치는 CSV와 `SimulationReports/item-skill-balance-20260927/numeric-round-02/unique/`의 실제 반영 영수증을 따른다. 이전 5단계 최초 설계 보고서는 이력이며 현재 수치로 오해하지 않는다. 설명의 치환자는 같은 현재 수치를 자동 반영한다. 고유1~4단계는 이 재조정에서 변경하지 않았다.

선택적 `openingMp`는 기본 누락/0으로 기존 시작 MP 동작을 보존한다. 정수0~2만 허용하고 양수는 장착한 본래 고유의 액티브/혼합5단계에만 사용할 수 있다. 공용 최대 MP3은 변하지 않으며 전승 슬롯에서는 추가되지 않는다. 초기화 시 지정값을 한 번 설정하는 전투 내부 값이지 계정 재화나 저장 지갑 지급이 아니다. 효과가 없는0값과 독립 검증 후 실제 활성화된 값을 구분해 작업 계획서와 영수증을 확인한다.

현행 황혼의 처형자(`unique_v2_shadow_s5`)의 `openingMp=1`, 특이점 붕괴(`unique_v2_gravity_s5`)의 `openingMp=2`·`durationSec=1`은 유지한다. 2026-10-03 전체201개 별도20시드 검증(71.7분) 후 마지막99개 수치 변경을 실제 정본에 반영했다. Maker에서201개 수치·쿨타임·설명문 일치를 확인했다. 보정 피드백 측정151개±20% 이내/50개 밖은 수정 후 독립 합격이 아니다. 현재 피해/경감/표식 등의 실제 수치는 같은 CSV의 `parametersJson`과 치환자 설명을 따른다. 교체 전48시드 검증과 기존5차 수치 영수증을 현행 전체201개 검증으로 재사용하지 않는다. 적용 목록과 한계는 `SimulationReports/skill-iterative-audit/`다. 스킬 쿨타임은 이번 최초 정본의0.5–2배 안에서만 바꾸며 타수·중첩 조건·대상 수·범위·0 기능을 보존한다. 미반영 개발 후보를 현재 정본에 덮어쓰지 않는다.

같은 후속 작업에서 방어구14종의 방어·저항·상태 감소/회복 옵션을 조정하고, 탐험 가치 예약 후 남는 예산에만 감시자의 단안경HP20·행운길의 관HP10을 추가했다. 바람직조 외투와 보급 주머니는 변경하지 않았다. 기존 보유 장비는 `ProjectCurrentItem`의 읽기 전용 카탈로그 투영으로 현재 효과를 받으며 ID·각인·잠금·귀속은 보존한다. 표시 `powerScore`는 이번 효과 보정에서 바꾸지 않았다.

시전·타격 이펙트는 `casterRuid`/`hitRuid`, 실제 사용 이름은 `visualName`, 이펙트 출처는 `resourcePackId`, 대체 여부는 `visualStatus`에서 관리한다. 5단계의 시전·타격은 4단계 리소스를 재사용한다. `iconRuid`는 모든 단계가 서로 다른 공식 스킬 팩의 정적 `icon` 이미지를 사용하며, 아이콘의 독립 출처·RUID·PNG 해시는 `master/skill_icons.json`에서 관리한다.

### 라이브 저장·운영 계약 (2026-09-20)

- `SkillMasteryRuleData.masteryLevel`은 명시적 기본 키다. CSV 행 재정렬은 허용하며 1~상한의 중복·누락·소수 레벨을 거부한다.
- 이미 발행한 저장 별칭의 `aliasOrder`와 `propertyName` 연결, 장비·스킬 영구 ID는 재사용하지 않는다. 기존 사전에 별칭을 추가해도 지문이 바뀌므로 새 codecId가 필요하다. 선택 필드를 원래 이름으로 저장하는 방법도 있다. 신규 획득 중단과 기존 소유 데이터 해석은 구분한다.
- `OperationalFlagData`는 19개 스위치다. `ANALYTICS_CAPTURE_ENABLED`의 기본값은 켜짐이며, 일반 행동 분석 큐를 보낸다. 고객지원 전송이나 기존 원장 저장을 바꾸지 않는다. `MARKET_NEW_WORK_ENABLED`, `SHOP_NEW_PURCHASES_ENABLED`, `EQUIPMENT_MUTATIONS_ENABLED`, `REWARD_CLAIMS_ENABLED`는 서버 신규 요청의 개별 차단에 사용한다. 플레이어 관리의 조회는 `OPERATOR_PLAYER_DIRECTORY_ENABLED`, 개별 보상·회수·장착 해제·예약 실행은 각각 대응 플래그가 켜져 있을 때만 새 효과를 낸다. 운영자의 자기 계정 보상은 별도 스위치 없이 `OPERATOR_COMPENSATION_MAIL_ENABLED`와 같은 보상우편 경로로 처리하고, 다른 보상과 같은 감사 로그를 남긴다. CSV 기본값 변경으로 현재 운영 override를 덮을 수 없다. 2026-10-01 일반 우편 `GENERAL_MAIL_ENABLED`의 CSV 기본값을 `true`로 변경했다. 기존 운영 문서/구형 개별 키에 `false`가 있으면 운영 기능 설정에서 해당 값도 켜야 한다. 다른 스위치를 함께 바꾸거나 저장소를 초기화하지 않는다. 후속 요청으로 예약 공지 `GM_MESSAGE_ENABLED`와 운영 화면·보상/회수/예약 기능의 기본값도 켰다. `OPERATOR_ADMIN_ENABLED`는 운영 화면, `OPERATOR_CONSOLE_ENABLED`는 명령어 입력 도구만 제어한다. 두 운영 플래그는 clientSync=false이며 서버가 요청자별 권한을 계산한다. Maker도 명부와 설정을 따르며 콘솔 기본값은 Maker 사용을 위해 true다. `OperationalFlagLogic`·`OperatorCommandLogic`·`FeatureClientLogic`은 `Environment:IsMakerPlay()`가 false면 콘솔을 강제로 비활성화한다. 따라서 라이브의 저장 override=true로도 콘솔을 열거나 실행할 수 없다. 프로젝트 폴더 소유 여부로 권한을 부여하지 않는다. CommandDefinitionData.isPublishedBuildAllowed=false인 테스트 명령은 Maker Play에서만 후보 목록과 서버 실행을 허용한다. 일반 비게시 실행은 허용 근거가 아니다. 게시 거절 코드는 PUBLISHED_COMMAND_FORBIDDEN, 그 밖의 비Maker 거절 코드는 MAKER_COMMAND_FORBIDDEN이다. 운영 폼 fields는 문자열 키·원시 스칼라 값만 받으며 복합 값을 공지·저장용 문자열로 변환하지 않는다. 콘솔의 빈 따옴표 인자는 위치를 유지한 채 ARGUMENT_INVALID로 거절한다. 웰컴 샘플 공지 `GMMessageData.WELCOME`와 샘플 환영 이벤트 `LiveOpsEventData.WELCOME_2026`는 제거했다. 두 표의 최소 행 수는 0이며 공지 기능만 켜도 등록된 활성 공지가 없으면 배너가 표시되지 않는다. 카탈로그는 기존 저장의 `WELCOME` 공지 override를 무시하므로 샘플이 다시 표시되지 않는다. 제거된 샘플 식별자 `WELCOME`는 새 공지 등록에도 사용할 수 없다. 운영자가 등록한 다른 공지는 기존 예약·표시 경로를 사용한다.

치료·부상(2026-09-20): LifecycleJobData의 신규 치료 등록 비용은 0, 기본 시간 7200000ms. CharacterLifecycleRuleData의 clinicInstantBaseGold/clinicInstantMaxGold는 1000/50000이며 레벨 진행률((레벨-1)/(최대 레벨 50-1))로 clinicInstantStepGold(100)메소 단위 올림한다. 할인 후 최소 가격은 clinicInstantMinGold(100), 신규 배정 가능한 침대 수는 clinicOpenSlots(5, 물리 상한 5)다. 기존 작업의 침대 인덱스와 동결 가격은 유지한다. InjuryOutcomeData 전투 패배 5종은 injuryRiskBp=5000으로 같고, severeChanceBp(발생 조건부 중상 비율)는 일반 몬스터·라이벌 패배 3000, 보스·히든·차원 보스 패배 7000이다. 최종 분포는 일반 몬스터·라이벌 패배가 경상35%·중상15%·무부상50%, 보스·히든·차원 보스 패배가 경상15%·중상35%·무부상50%다. 기존 탐험 규칙·기존 치료 작업 스냅샷을 소급 덮어쓰지 않는다.

- 배치 전투 도입 문구는 `LocaleAdventureData.csv`의 `ui.combat.intro.*`, 노드 매복 표시 문구는 `ui.manual.ambush.active`를 사용합니다. `TACTICAL_AMBUSH_SENSE_FLAT`은 노드 헤더 수치에 자동 반영됩니다. 돋보기 칩은 `TACTICAL_RECON_SENSE_FLAT`만 `(23+10)`처럼 따로 보여 줍니다(2026-10-25). 보스 표시는 기존 SPAWN cue의 `boss` 필드를 사용하며 디버그 cue나 전투 판정을 추가하지 않습니다.

### 최종 정산 연출 시간 (2026-09-20)

RewardSummaryUILogic의 FINAL_SETTLEMENT는 전환 idle 후(최대 4초 대기) 창 내려오기 0.7초 → 카드 나눠 주기(0.07초 간격, 간격 합 최대 0.9초, 장당 0.26초) → 1초 정지 → [손실 카드 부서짐 0.62초 → 남은 카드 메우기 0.45초] → 마나석 0.6초 변환·메우기 → 기본·보너스 카운트 순서를 사용한다(2026-10-11, 이전 2026-10-10의 0.45초 표시 후 마나석 0.5초 일괄 변환을 대체). 안전 마감은 표시 시작부터 “이 영수증이 재생할 단계 시간 합 + 2초”다. 단계 시간과 파편 수 값은 `RewardSummaryUILogic` 속성(`EntranceSeconds`, `DealGapSeconds`, `DealSpanSeconds`, `CardFlipSeconds`, `DealtHoldSeconds`, `CrumbleSeconds`, `ReflowSeconds`, `ConvertFadeSeconds`, `CrumbleChipBudget`/`CrumbleChipsFloor`/`CrumbleChipsCeiling`)이며 표시 전용이다. UIPresentationRuleData의 기존 MANA_SETTLEMENT 행별 처리 간격·전송 대기·개수/시간 값은 이 경로의 대기 시간을 제어하지 않는다. 기본·보너스 단계 값은 StartMonthlyMesoBonus에 있다. 우측 상단 메소 패널로 코인이 날아가는 단계(StartMesoTransferToHud·StartHudGoldTicker)는 2026-10-15에 제거했으며, 공용 연출·다른 호출자의 카탈로그 사용은 유지한다.

최종 정산에는 우측 상단 재화 패널이 없고 메소는 창 중앙 금액 칸에만 표시한다. 보스 아이템을 포함한 목록은 확정 cargo를 사용하며 완료 후 재요청에도 기존 cargo 또는 같은 run의 RunHistory 요약을 응답한다. 드롭 재추첨·중복 지급·저장 스키마 의미 변경은 없다. 2026-10-11부터 새로 확정되는 cargo에는 선택 필드 `lostRows`(전량 보존 기준 회수량 − 실제 지급량을 자원·아이템 행으로, 손실 마나석 포함)가 손실이 있을 때만 붙는다. `SettlementLogic.BuildLostLootRows`가 지급과 같은 순수 계산(`BuildRecoveredWallet`, 휴대 가방 `BuildSettlementItems`, 결과 아이템 수량식)으로 만들며 추첨을 다시 하지 않는다. 지급·RunHistory 요약은 이 필드를 읽지 않고, 계산 실패 시 필드만 빠진다. 필드가 없는 기존·중복 수령 cargo는 손실 없음 연출로 표시한다. 휴대 가방 규칙이 아닌 구형 추첨 드롭 아이템의 손실은 목록에 넣지 않는다. 에너지·차원결정 카탈로그와 다른 화면의 재화 표시는 유지한다.

### 전투·공통 연출 정리 (2026-09-20)

`UIPresentationMotionLogic` 호환 API와 `UIMotionLogic`은 모두 `UIMotionPresetData.csv`를 사용한다. 별도 `UI_MOTION_SCREEN_ENTER_SECONDS`·`UI_MOTION_POP_IN_SECONDS`·`UI_MOTION_PRESS_SECONDS` 조정값은 제거했다. `UITransitionRouteData.csv`의 실행 스타일은 `CROSS_FADE`, 로딩 모드는 `NONE`으로 통일하며 일러스트 로딩은 별도 소유자이다. 미사용 페이지·커튼 프리셋 및 구형 fade/hold/tip 규칙은 제거했다.

### 진단 상세·경제 증거 연결 (2026-09-20)

저장 복구 안내(2026-10-20): ui.support.persistence_background를 LocaleCoreExperienceData와 ContentLocaleKeys에서 6개 언어로 관리한다. 미확정 보상의 자동 확인·경제 기능 제한을 비차단 토스트로 알린다. 기존 persistence_pending/retry/retry_checking은 호환용으로 유지하며 새 복구는 수동 확인 RPC를 보내지 않는다. 자동 확인 횟수/간격은 서버 코드가 소유한다.

튜토리얼 대기 정책(2026-10-19): `UIPresentationRuleData.TUTORIAL_TARGET_TIMEOUT_SECONDS`는 대상 탐색을 끝내는 상한(현재 10초)이다. 시작 확인과 응답 복구 조회는 코드에서 초기화 세대별 각각 3회로 제한한다. 안내 중지 때 진행·보상 플래그를 저장하지 않는다. 음량/화면 설정의 손상 보정은 CSV 기본값 변경이 아니며, 원본 물리 값을 같은 계정 원자 저장의 quarantine:presentation 키에 보관한다.

문의 format 3는 오류 코드, 요청/업무 ID, 처리 단계·시간, 화면/일부 탭, 빌드·콘텐츠·밸런스 버전을 선택 첨부한다. 2시간/500묶음/420,000바이트 제한과 통합 동의를 유지한다. 개별 요청 기록은 합치지 않으며 TIMEOUT 이후의 성공도 LATE_RESPONSE로 보존한다. 운영 조회의 선택 입력에 구매 ID 또는 `ref:요청ID`/`ref:업무ID`를 사용할 수 있다. RunHistory를 포함한 9개 도메인을 읽되 게임 상태 변경은 하지 않는다.

Resources의 선택 필드 `supportReceipts`는 상점/우편의 당시 처리 요약(최대 20건, JSON 3,500바이트)을 기존 저장에 동봉한다. 계정 마이그레이션·기본값 생성·별도 저장 호출은 추가하지 않는다. 누락된 과거 기록은 재구성하지 않는다. 이 보조 필드는 지급/중복 방지 판정에 사용하지 않는다. 저장 실패 시 기존 UoW와 함께 롤백된다. 상세 계약과 빌드 ID 생성 절차는 문의 운영 문서의 format 3 절을 따른다.

## 라이브 운영 명령 (2026-09-21)

`CommandDefinitionData.csv`에 accounts/opscase/opsbulk/opsrestrict/opsrole을 추가했다. handlerId·권한·게시 허용·인자 수는 서버 명령 계약이다. `opsrole` 대상은 UserId가 아니라 ProfileCode이며 SECURITY_ADMIN 권한이 필요하다. READ/SUPPORT/OPERATIONS/PLAYER_OPS/AUDITOR는 한 관리자로 지정하고, 첫 공동 SECURITY_ADMIN은 즉시 등록한다. 보안 관리자가 두 명 이상이면 다음 SECURITY_ADMIN과 활성 관리자 해임은 서로 다른 두 관리자가 7일 안에 같은 대상·역할 명령을 해야 확정된다. SECURITY_REVOKE는 관리자 직위만, REVOKE는 모든 역할을 해제하며 마지막 활성 관리자는 보호한다. REVOKE 대상이 아직 roster:v2에 없더라도 enabled=false 행을 저장해 이후 v1 권한 이관을 차단하고 남은 승인 요청을 취소한다. 새 차단 행도 OPS_ROSTER_MAX(현재 64개) 용량을 적용하며 차단 행을 자동 삭제하지 않는다. roster:v2가 있으면 이관 실패·철회 경합·용량 초과에서 v1 권한을 폴백으로 쓰지 않는다. roster:v2가 없는 상태의 v1 읽기 호환은 유지한다. 현재 manifest EXACT 행 수는 20이다(2026-10-21 `MAIL_END_NEW` 추가, `MAIL_GLOBAL` 최대 인자 4). helpKey는 `LocaleOperationsData.csv`와 `ContentLocaleKeys.csv`에 함께 등록한다. `tools/msw/liveops/update_catalogs.py`는 이번 5개 명령의 도움말과 행 수를 동기화한다. 보상 작업에 사용 중인 우편 템플릿은 대상 배달 완료 전에 변경하지 않는다.

현재 `MonsterDropData`는 678행이다. 일반·정예 BASE 스킬석은 2%, 일반 보스는 8%이며 기존 테마·기여도·행운 보정을 유지한다. 히든·차원 보스는 등급별 1개씩인 신규 5개 스킬 중 던전 등급 상한까지 지닌 스킬마다 `BOSS_TIER_SKILL_STONE_CHANCE_BP`(역할×던전 등급×스킬 등급)로 각각 판정한다. 궁극 등급 보스 스킬석은 최상급에서만 나온다(테마·기여도 보정 전 히든 7%·차원 10%). CSV의 신규 보스 스킬석 45행은 소유권·설명 자료이며 해당 정산에서 중복 추첨하지 않는다. 영수증 키는 서로 같은 등급인 스킬도 구별하도록 skillId를 포함한다. 내부 `SKILL_STONE` 분류는 유지하고, 제거한 75종의 보유 스킬·스킬북 ID는 현행 교체 대상으로 전환한다.

`SkillSourcePresentationFallbackData.csv`는 현재 172행×5열의 논리값과 순서를 유지하며 최소 인용(QUOTE_MINIMAL)으로 저장한다. 이 표의 모든 셀에는 쉼표·줄바꿈·따옴표가 없어 바깥따옴표가 필요 없다. 2026-10-21 Maker에서 전체 인용 CSV를 `GetCell()`로 읽으면 `"5"`·`"caster"`의 따옴표까지 값에 남아 카탈로그 검증과 편성 요청을 차단한 사례를 확인했다. 재생성 시 ID·RUID·수치·출처를 바꾸지 말고, 디스크 CSV 파서 검사와 실제 Maker 셀 값 확인을 구분한다.

CSV 형식 수정과 런타임 장애 격리는 별개다. `SkillSourceVisualData`·`SkillSourceAnimationData`의 검증 실패는 아이콘·클립에, `SkillSourcePresentationFallbackData`의 검증 실패는 대체 연출에만 영향을 준다. 잘못된 연출 행을 부분 게시하거나 반복해서 다시 읽지 않으며 `CATALOG_INVALID`의 `PRESENTATION` 경보를 남긴다. 이 세 표의 누락·오류만으로 편성·출정·정산·시장 요청을 막지 않는다. `SkillSourceData`의 원본 식별자·종류·레벨 사실과 경제 카탈로그의 검증은 계속 엄격하게 적용한다.

몬스터 시연 공개 정보: `MonsterSkillData.dropSummary`는 `generate_monster_skills.cjs`가 `MonsterDropData`의 스킬석 행만 읽어 생성하는 표시 전용 요약이며, 수량 단위는 `개`를 사용한다. 직접 편집하지 않는다. 공개 연출명 `visualName`에서는 `메이플 원본` 접미사를 제거하고 영문 속성 코드를 한국어 속성명으로 표시하며, 원본의 리소스 출처와 RUID는 유지한다. `visualName`은 플레이어에게 보이는 문구이고 `SkillSourcePresentationFallbackData.presentationReference`는 원본 리소스 출처이므로 문자열 일치를 요구하지 않는다. 예를 들어 타이머 보스의 `시간 정지`는 공유 원본 `라만차 스피어`와 기존 RUID를 유지한다. 공개 이름을 바꾸어 리소스를 선택하거나 두 이름을 맞추기 위해 라이브 연출을 교체하지 않는다. 실제 판정은 서버 전용 `MonsterDropData`가 소유한다. 클라이언트 `MonsterSkillCatalogLogic`은 서버 전용 `MonsterFullData`를 읽지 않으며 서버에서만 ID 완전성을 대조한다.

### 고유스킬 선택과 전승 (2026-09-21)

4차 승급의 5번 슬롯은 보유 일반 고유스킬 또는 몬스터 스킬을 장착한다. 고유스킬은 획득 목록에서 무료로 선택하며 `skillSlotMetadata.slot5.source=OWNED_UNIQUE`로 저장한다. 실제 교체는 숙련도 1·경험치 0으로 초기화하고 기존 환급을 유지한다. 동일 스킬의 재선택·재시도는 숙련도를 유지한다. 기존 5번 전승의 구형 ID도 `inheritedLevel`로 정확한 차수를 비교하며, 같은 실제 차수의 재선택은 기존 ID·출처 메타데이터·숙련도·버전을 그대로 두고 환급하지 않는다. `RequestEquipFifthSlotUniqueSkill`의 속도 제한과 `RequestRateLimitData` manifest 행 수를 함께 유지한다. `ownedSlotUniqueSkillIds`와 슬롯 숙련도를 전투·공개 스냅샷에 보존하며, 기존 고유 슬롯과 같은 스킬 중복 장착은 금지한다. 고유 슬롯을 나중에 바꾸는 방향도 `ValidateDedicatedSelection`으로 같은 제한을 적용한다. 5번의 구형 계통 ID는 `inheritedLevel`로 해석한 정확한 차수와 비교하며 다른 차수는 별개의 스킬이다.

일반 캐릭터는 계통 없이 일반 고유스킬 1차를 생성 시 동일 가중치로 얻고, 네 번의 승급 완료마다 해당 차수(2~5차) 후보에서 하나를 독립 추첨하여 획득 목록에 추가합니다. 기존 10개 묶음의 50종은 차수별 후보이며 앞으로 특정 차수에 스킬을 추가할 수 있습니다. 획득 내역은 `uniqueSkillsByStage.stage1`~`stage5`에 정확한 `stageSkillId`로 저장합니다. `uniqueSkillId`는 최초 1차 ID의 호환 필드, `uniqueSkillLevel`은 최고 획득 차수, `equippedUniqueSkillId`는 현재 장착 ID입니다. 고유 슬롯에는 실제 보유한 스킬 중 1개를 장착하고 승급 시 이전 선택을 유지합니다. 기존 계통에서 이미 얻은 스킬은 한 번 이관하여 보존하며 이후 승급부터 독립 추첨합니다. 저장·재접속·거래 이전·승급 수령 재시도에서 획득 목록을 다시 추첨하지 않습니다. 알 수 없는 ID·잘못된 차수·불연속 내역은 검증에서 거절합니다. 계통 고유스킬은 향후 영웅 캐릭터 전용 명칭으로, 영웅별 1~5차 스킬이 모두 정해지는 별도 기획입니다. 현재 일반 캐릭터는 영웅이 아니며 영웅 생성 기능은 이번 구현 범위가 아닙니다. `RETIREMENT_MIN_SKILL_LEVEL=1`: 은퇴 시 해금한 고유 또는 장착한 일반 중 1~4등급을 그대로 전승하며 5등급은 제외한다. `RequestEquipUniqueSkill` 속도 제한과 `DataSetManifestData` 행 수를 함께 유지한다. 전승 액티브/혼합은 기본 고유와 공유 MP 3을 사용하고 발동 가능한 항목을 순환한다.


## 활동 경험치 조정 (2026-09-22)

- 일반/정예 1마리: `MonsterFullData.csv`의 `experienceLOW/MID/HIGH/TOP`. 현재 던전 등급 기준 0~100,000,000 정수. `master/monsters.json`의 `experience_by_dungeon_grade`와 함께 수정합니다. 보스 행은 0이며 별도 티어 규칙을 씁니다.
- 채광 1단계: `SettlementProgressionGradeData.csv`의 `miningExpMin/miningExpMax` 및 `miningExpMaxBonusBp`(0~2000, 2000=최고 성적 1.2배). 기본 범위는 하급 30~50, 중급 110~180, 상급 320~520, 최상급 800~1300입니다.
- 보스: 같은 표의 `bossExpStandard/Empowered/Hidden/Dimensional`과 `SettlementRuleData.BOSS_EXP_RATE_BANDS`.
- `skillStoneExperience=0`은 사용하지 않는 호환 열입니다. `RESOURCE_EXP_WEIGHTS`·`EQUIPMENT_EXP_BY_LEVEL`은 비활성 폐기 규칙입니다. 자원·장비·스킬석은 경험치를 주지 않습니다.
- 누적 후 최종 탈출 보존율만큼 지급합니다. 수치는 초기 튜닝값이며 부록 12 §1.3과 시뮬레이터로 검증합니다.

### 비상 탈출 (2026-09-22, 2026-10-17 폐지)

2026-10-17부터 탈출 포트는 노드별 1회용이며 사용된 포트 뒤의 비상 탈출은 없다(서버가 `EMERGENCY_ESCAPE`를 `PORT_ALREADY_USED`로 거절, 버튼 문구 `LocaleAdventureData.csv`의 `ui.manual.port_used`, 거절 안내 `ui.manual.019`). 아래 보전율 행은 이전에 끝난 탐험의 정산 기록 호환을 위해 남긴다. `AutoExplorationScalarRuleData.EMERGENCY_ESCAPE_MIN_RISK`도 필수 키라 남아 있지만 AI가 더 이상 읽지 않는다.

`ExplorationNumericRuleData.MANUAL_ESCAPE_RETAINED_REWARD_BP=10000`은 경험치와 선택된 종류의 전량 보전을 뜻합니다. 아이템은 `ManualProgressionCargoSupportLogic`의 서버 가방 순서 상위 10종류만 회수합니다. 종류별 수량 차감률로 50%를 다시 적용하지 않습니다. 마나석도 선택된 종류만 환전되며 버리기는 경험치를 차감하지 않습니다.

제단은 소환 예약 시점부터 던전 종료까지 소모된 상태입니다. 다른 소대를 포함해 다시 올라가도 선택창·알림을 열지 않으며, 제단 사용 버튼도 표시하지 않습니다. 몬스터를 처치해도 재소환할 수 없습니다.

## 스킬 아이콘 검토

현행 고유 50단계와 몬스터 스킬 189종은 서로 다른 32×32 정적 sprite 239개를 사용한다. 정상 공식 아이콘 151개는 유지하고 애니메이션 미리보기 50개는 `Assets/UI/SkillIcons/manifest.json`의 전용 생성 PNG·그룹 D3vBO RUID로 교체했다. 전용 생성 50종과 공용 18종은 큰 단일 사물/흰 인물·굵은 외곽선·2~3단계 명암·최소 장식으로 다시 제작하며 실제 32px 검수를 거친다. 전체 스킬별 판정은 `Assets/UI/SkillIcons/audit.json`이다. `master/skill_icons.json`에는 스킬별 원본 팩·이름·RUID·PNG 해시가 기록되어 있다. `node tools/msw/builders/build_skill_icon_review.cjs`는 두 런타임 CSV와 출처 매핑, PNG 파일의 일치·중복을 검사하고 `output/skill-icon-review/index.html`을 생성한다. HTML에서 효과·아이콘 비교, 교체 표시·메모·검토 JSON 내보내기를 지원한다. 이 배정은 기존 `GetPresentation`/`GetSkillVisual` 반환값과 패시브 아이콘에 반영되며, 개별 게임 UI의 아이콘 슬롯 추가와는 별개다.

### 전투 기본값과 숙련 상한

`CombatRuntimeRuleData.csv`의 `MANA_*`는 마나 상한과 피해 이벤트별 획득량입니다. `*_GAIN_MILLI`는 마나 1당 1000 단위이며 기존 공격 1·피격 0.5를 유지합니다. `MONSTER_CONTROL_PADDING_SECONDS`, `MONSTER_EXECUTE_TARGET_HP_BP`, `MONSTER_HEAL_REDUCTION_SECONDS`, `MONSTER_*_DEFAULT_*`, `GHOST_WALK_DEFAULT_THRESHOLD_BP`, `MONSTER_MASTERY_*_CAP_BP`, `PLACEMENT_CHASE_SPEED_BP`는 각각 상태 제어 재적용 여유, 처형, 회복 감소, 미작성 스킬 기본값, 저체력 상태 임계, 숙련 상한, 추격 배율을 소유합니다. 런타임은 첫 조회 후 캐시합니다. `PlacementCombatManaLogic.MaxMp=3`은 과거 cue의 클라이언트 표시 호환값으로만 남습니다.

### 서버 시뮬레이션 실행 예산

`CombatRuntimeRuleData.csv`의 `SIMULATION_FRAME_BUDGET_MS=8`(허용 1~20ms)와 `SIMULATION_RESUME_DELAY_MS=1`(허용 1~16ms)은 실제 서버 실행 양보 정책입니다. 전투의 `STEP_MS`·최대 틱·배속·승패 계산은 바꾸지 않습니다. 요청은 최소 대기 뒤 다음 실제 서버 프레임을 확인해 재개하고, 프레임 콜백은 시간을 누적하고 단일 타이머 작업을 예약합니다. 실제 보스·NPC 계산은 기존 계정 업무 직렬화 안에서 같은 예산을 적용하며 양보하고, 남은 시간은 보존합니다. 8ms는 단일 원자적 단계까지 중단시키는 하드 상한이 아닙니다. 필수 키 목록과 `DataSetManifestData`의 EXACT 행 수(현재 152)를 함께 맞춰야 하며, 기존 계정 데이터에는 실행 예산 값을 저장하지 않습니다.

`SIMULATION_OFFER_GRACE_MS=250`(허용 16~1000ms)은 대기 작업에 배정한 실행 기회의 재개 여유입니다. 네이티브 wait가 모든 OnUpdate마다 재개된다고 가정하지 않습니다. 정상 재개 시 즉시 기회를 소비하고, 끝내 재개하지 않은 작업은 여유 시간이 지나면 회수하여 뒤 작업을 진행시킵니다. 이 값은 프레임 연산 예산이나 전투 틱 간격이 아닙니다.

### 챔피언스 생성 명단·점수·보관

현행 월간 챔피언십은 매월 1일 한국시간 05:00에 시작해 12일간 진행한다. `CHAMPIONS_BUSINESS_DATE_SHIFT_MS`는 UTC 기준 월 경계를 한국시간 05:00으로 맞추는 값이며 운영자 시작 시각을 지정하지 않는다. 등록 명단 9명·라운드 출전 3명은 현행 `Champions*Data` 규칙이다. 레거시 특수 소대 4인 규칙과 혼동하지 않는다. 기능 점검 미완료로 현재 프론트 접근 차단은 유지한다.

`ChampionsRuleData.csv`의 `PROCEDURAL_MEMBER_DEFAULT_*`는 제출 명단의 누락 필드, `PROCEDURAL_EMPTY_*`는 모집단이 비었을 때의 기본값입니다. `PROCEDURAL_*_BP`와 `PROCEDURAL_BASE_STAT_MIN`·`PROCEDURAL_POWER_STAT_DIVISOR`가 생성 대원의 역할별 능력치를 결정합니다. `STRATEGY_SCORE_MULTIPLIER_*`, `BOSS_STRATEGY_WIN_MODULUS`, `OTHER_STRATEGY_WIN_MODULUS`는 기존 점수·보스 승 판정, `COMPLETED_MATCH_KEEP_COUNT`는 완료 경기 보관 수를 소유합니다. `REPLAY_BUNDLE_KEEP_COUNT`는 리플레이 메타데이터의 기본 보관 수입니다. 실제 참가자별 최신 번들은 이 수를 넘더라도 보존하며 AI 참조는 보호하지 않습니다. 공동 번들은 모든 실제 참가자에게 더 최신 결과가 생긴 뒤 정리할 수 있습니다. 필수 규칙 누락은 로드 거부이며 `ROUND_PREP_MS`를 읽지 못하면 60초 기본값으로 진행하지 않습니다.

탐험 기본 이동력은 `HIDDEN_BOSS_DEFAULT_MOBILITY`(2026-10-26부터 통합 던전 중간보스와 자리 지키는 중앙 보스도 이 속도)·`DIMENSIONAL_BOSS_DEFAULT_MOBILITY`·`ALTAR_FALLBACK_BOSS_MOBILITY`, 중앙 보스의 감지·추격 반경(자리 기준 링크)은 `BOSS_GUARD_DETECT_RADIUS`(2)·`BOSS_GUARD_CHASE_RADIUS`(2), 제단 비용/대기 틱은 `ALTAR_CRYSTAL_OFFERING_COUNT`·`ALTAR_SUMMON_DELAY_TICKS`입니다. 채광 경험치 상한·자원 변화 보관·유적 확률·인접 감지·기록 체력 경계·자동 탐색 순위·진행 간격은 `MINING_EXPERIENCE_BONUS_CAP_BP`, `RESOURCE_DELTA_RETAINED`, `RUINS_FARMING_ENCOUNTER_CHANCE_PERCENT`, `ADJACENT_RIVAL_SENSE_DIFFERENCE_MIN`, `JOURNAL_*_PERCENT_MIN`, `FRONTIER_*`, `LIVE_AUTO_STEP_INTERVAL_MS`를 수정합니다. v1 저장본의 붕괴 180턴·경고 30/15턴은 저장 호환 상수이며 현행 v2 tick 설정과 별개입니다.

몬스터 처치 마나석은 `SettlementRuleData.csv`의 `MONSTER_MANA_DROP_BY_TIER`가 소유합니다. 몬스터 원본 등급과 던전 등급(정예 노드는 +1) 중 높은 등급의 표를 사용합니다. 채광 확률·기본 묶음은 `ExplorationNumericRuleData.csv`의 `MANA_DROP_ORE_G*`로 조정합니다. `*_CHANCE_BP`는 10000분율이며 보상 감쇠율을 곱한 뒤 기존 채광 salt로 추첨합니다. `MANA_DROP_NORMAL_G*`, `MANA_DROP_ELITE_G*` 및 `MANA_STONE_GRADE_UP_DROP_CHANCE_BP`는 이전 경로의 호환 데이터이며 현행 몬스터 등급 표를 조정하지 않습니다.

문의 보관·진단 버퍼·첨부/업로드·목록·재시도/처리 주기는 공개 `SupportPolicyData.csv` 41행에서 수정합니다. `SupportPolicyCatalogLogic`은 양쪽에서 한 번 검증·캐시하며 누락·범위 오류·페이지/대기열 관계 오류 시 전체 로드를 거부합니다. 전송 간격은 기존 30초, 일일 한도는 10건, 기록 보관은 30일입니다. `DAILY_LIMIT`은 기존 저장 카운터 스키마 상한 10 이내입니다. `RequestRateLimitData`의 RPC 제한과 별개이며, 저장 분할 크기/원자 저장 구조는 바꾸지 않습니다.

`OperationsPolicyData.csv`는 LiveOps 분석 전송/관측 보관, 카탈로그·운영 플래그 재조정, 활동/저널 처리, 전송 설정 캐시, 개인 우편 조회·영수증 보관, 진단 예산을 소유합니다(108행). `OperationsPolicyCatalogLogic`이 원자 검증하고 소비자가 캐시합니다. 기본값은 기존과 같고 새 DataStorage 설정은 없습니다. OPS_UI_COMMAND_TIMEOUT_SECONDS는 콘솔 명령 결과 대기와 최초 콘솔 권한 조회의 상한(현재 45초), OPS_UI_ACCOUNT_TIMEOUT_SECONDS는 계정 목록·상세·감사, 사건 목록/상세·일괄 작업 목록·감사 상세·경제 제한·작업/우편 상태 및 운영 화면 최초 권한 조회·새로고침의 상한(현재 30초)입니다. 업무 조회 시간 초과는 읽기 ID를 무효화하고 수동 재조회를 허용하며 마지막 목록·선택 계정·변경 요청 ID는 보존합니다. 만료된 응답을 적용하거나 변경 명령을 자동 재전송하지 않습니다. 권한 조회 시간 초과는 요청 ID를 무효화한 뒤 화면을 닫거나 본부로 돌아가며 자동 변경 재시도는 하지 않습니다. 운영 화면 최초 진입은 UIPresentationRuleData의 UI_TRANSITION_TIMEOUT_SECONDS(현재 5초) 전환 복구가 먼저 적용될 수 있으며, 권한 대기 중 복구는 본부로 돌아갑니다. 승인되지 않은 운영 화면을 표시하는 복구는 허용하지 않습니다. FLAG 검증 나이는 재조정 주기 이상, 우편 재조정은 polling 이상, 긴급 관측 전송은 정기 전송 이하이어야 합니다.

운영자 조회/작업 한도는 같은 표의 `OPS_*` 49개 규칙입니다. 필터/페이지 크기·검토 유효시간·회수 수량 상한·명부/승인 대기·감사 보관·문의 근거 조회·UI 요청 시간 제한을 조정합니다. 권한 이름과 저장 ID 형식은 바꾸지 않습니다. 구 frozen 우편의 누락 보관일 7은 저장 호환 해석에 남고 신규 템플릿 기본값은 `OPS_MAIL_RETENTION_DAYS`입니다.

- 리그 전투력 환산·라운드 생성 후보·경기/시즌 기록 보관: `LeagueRuleData`의 `ABILITY_POWER_SCALE`, `SCHEDULE_CANDIDATES_PER_ROUND`, `MATCH_HISTORY_RETAINED`, `SEASON_HISTORY_RETAINED`. 총 행 수는 위 `LeagueRuleData` 항목의 EXACT 값을 따르며 기존 값 10/24/8/6을 유지한다.

하드코딩 정리 후 수치 소유권(2026-09-29):

- `CombatSpatialRuleData.GRID_*_MILLIPX` 5행이 전투/리플레이 공통 좌표를 소유하며 총 54행 EXACT다. 값은 화면 픽셀의 1/1000 단위이고 56칸 저장 인덱스 형식은 고정이다.
- `CombatRuntimeRuleData.BASIC_*_BOX_*_MILLI`는 기본 판정 크기, `BOSS_EXTRA_SKILL_GRADE_JSON`은 던전 등급별 일반 보스 추가 스킬 등급을 소유한다. 치명타 기본값은 기존 `CombatFormulaData.DEFAULT_CRITICAL_DAMAGE_BP`를 재사용한다.
- `UniqueSkillEvolutionData.parametersJson`의 `allowFullHpRefresh/secondaryColdEnabled/markCapEnabled/pullEnabled`는 0/1 기능 값이다. 기존 3/4단계 활성화 결과를 그대로 옮겼다.
- `SkillGradeEconomyData.retirementLegacyLevel`과 `SkillSlotUnlockData`는 공개 데이터다. `SkillInheritanceCatalogLogic`이 UI/서버/전투의 허용 단계와 개방 슬롯을 원자 검증·캐시한다. 최상급 계승 불가(0)는 유지한다.
- `PlayerResourceRuleData.ENERGY_PER_LEVEL/ENERGY_PURCHASE_MAX_BUNDLES`는 100/1000이며, 레벨업 무료 보상 `SCOUT_TICKET_FREE_PER_LEVEL/DIMENSION_CRYSTAL_FREE_PER_LEVEL`은 1/1(필수 행, 0이면 미지급)이고 레벨업 카드 문구는 `LocaleHeadquartersData.csv`의 `ui.expeditionheader.003~006`이다. 구매 한도는 클라이언트 DTO에 투영한다. 비상탈출 보존 10종은 `ExplorationNumericRuleData.EMERGENCY_BAG_TYPE_LIMIT`이다.
- 정제 기본·보호 비용·마나석 환율·외형 상품 가격·이름 길이·동맹/정보 기록 보관·저장 크기 정책은 기존 카탈로그가 유일한 소유자다. 누락 시 옛 코드 기본값으로 처리하지 않는다.

던전 비개방 버튼 전용 문구는 LocaleAdventureData의 ui.dispatch.closed_day이며 한국어는 비개방 요일이다. 노드 수는 상세 패널에서만 표시한다.

히든 5종·차원 4종은 각각 신규 5개 스킬을 사용한다(신규 45종). 구형 히든 스킬·책 25종은 별칭으로 해석한다. 보스 원안과 리소스 출처는 `Docs/plan/Boss_Skill_Expansion_20260929.md`를 참조하며, 병합본의 경제·전승·보유 호환은 이 문서의 현행 계약을 따른다.

아이콘은 기존 정적 sprite 출처 검증을 유지한다. 신규 50종의 아이콘은 고유스킬 화풍의 D3vBO 전용 정적 sprite로 교체했으며 `skill_icons.cjs`는 애니메이션 아이콘·잘못된 크기·PNG 해시 및 RUID 중복을 거부한다. 옛 75종의 실행 정의와 연출 매핑은 제거했다. 생성기는 현행 189종과 기존 `parameters.replacesSkillIds` 교체표를 유지한다. 복원한 출현 종은 충돌 없는 새 ID로 연결하며, 기존 소유분의 정의·효과는 별도로 유지한다. 현행 스킬 간 시전 RUID·프레임 중복은 허용하지 않는다.

### 몬스터·스킬 병합 (2026-09-29)

2026-10-05 확정 로스터: 일반·정예 공용 50종·던전별 일반 보스 20종·테마 히든 5종·등급 차원 4종, 정식 79종입니다. 일반 출현 풀은 100행이며 정예와 다음 등급 일반이 같은 ID·스킬·기본 능력치를 공유합니다. 공용 스킬은 다음 등급 일반 항목을 기준으로 통일합니다. 일반 스킬은 하급 일반·중급 희귀·상급 영웅·최상급 전설이고 최상급 정예도 전설입니다. 침략 전용 일반·정예의 스킬 등급도 이 등급/역할 규칙을 따릅니다. 최상급 일반 보스는 자기 전설과 다른 무작위 전설 하나를 보유하며 추가 스킬은 HP 50% 이하부터 사용합니다. 히든·차원 보스는 일반~궁극 각 1개, 총 5개를 소유하고 난이도별로 3/4/4/5개를 사용합니다. 몬스터 궁극은 히든 5개·차원 4개만이며 캐릭터의 4차 승급 후 5단계 고유스킬 10종이 궁극입니다. 평상시 정예는 다음 등급 일반의 최종 스펙을 공유하며, 2026-10-17부터 던전별 주는 피해 배율로 권장 전투력 기준 소대의 평균 HP 손실 약 65%를 목표로 합니다. 받는 피해는 100%이며 침략 정예의 기존 50%/150% 보정은 유지합니다. 기본 공격력·방어력 감소와 별도 정예 HP 약화는 폐기합니다. 전체 정의·외형 149행에는 침략 12종·저장 호환 58행이 포함되며, 스킬 189행(대표 144·전용 45) 중 호환 대표 62행은 획득 비활성입니다. 신규 38개 정의는 기존에 검증한 효과·아이콘·모션을 새 ID로 연결하고 기존 75개 교체 별칭과 이미 소유한 정예 전용 효과를 보존합니다. MonsterDropData는 678행이며 비활성 스킬의 드롭 확률은 0입니다.

### 개발 단계의 옛 몬스터 스킬 교체

2026-09-29 사용자 결정: 기존 보유 스킬도 현행 기획으로 교체한다. 제거한 75종은 명시적 교체표의 현행 스킬에 연결한다. 2026-10-05 로스터와 궁극 범위에 따라 교체 대상의 현재 등급·종류·궁극 슬롯 규칙을 적용하며, 과거 일반 보스/호환 스킬의 궁극 등급은 전설로 조정한다. 이미 장착한 현행 스킬과 겹치면 교체 대상의 현재 등급·종류·궁극 구분에 맞는 미보유 스킬을 결정적으로 선택한다. `CharacterDomainLogic.MigrateRetiredSlotSkills`는 슬롯 메타데이터의 skillId만 교체해 숙련도·출처를 보존한다. `SkillProjectionDomainLogic.NormalizeSkillStoneStackables`는 옛 스킬북 수량을 현행 스킬북에 합산한다. `FacilityStatePolicyLogic.MigrateRetiredMonsterSkills`는 교관 전승과 진행 중 은퇴 선택을 전환하며, 미결 레벨업 후보도 기존 이관 경로에서 전환한다. 완료된 선택·은퇴 이력과 고유 스킬은 이 교체 대상이 아니다. 재접속 시 같은 데이터를 다시 교체하거나 스킬북을 중복 합산하지 않는다. 옛 ID 목록은 저장 데이터를 현행 ID로 바꾸는 표일 뿐, 옛 효과를 실행하는 스킬 정의가 아니다.

장비 최적화: `optimizedCharacterId`는 영구 대원 귀속이며 현재 장착자인 `boundCharacterId`와 독립적이다. 최적화된 장비는 무기·방어구는 현재 카탈로그의 주력 성능에만 +10%를 읽기 전용 투영한다. 장신구는 기존 옵션을 유지하고 optimizationMaxHpBp=1000을 투영하여 최종 최대 체력에 적용한다. 원본 CSV 수치를 미리 올리면 이중 강화가 되므로 수정하지 않는다. 최적화 RPC는 `RequestRateLimitData`와 `DataSetManifestData`에 함께 등록한다.

이벤트 시간제 효과(`RUN_MODIFIER`, `TIMED_COMBAT_STATUS`, `ELITE_DROP_RATE`, `ENVIRONMENT_DAMAGE_IMMUNITY`, `GRANT_FARM_PROFILE_RATE`)는 `EventEffectData.csv`의 `extraJson`에 `"duration_ticks":50`을 사용합니다. 전투 횟수·행동 횟수는 사용하지 않습니다. 전투 진입 시 유효한 전투 버프·디버프는 해당 전투 종료까지 시간 만료 없이 유지하며, 탐험 원장의 만료 틱을 연장하지 않아 만료 후 다음 전투에는 적용하지 않습니다. 정예 드롭 배율도 전투 진입 시 동결해 해당 전투의 처치 보상까지 적용합니다. 전투 스킬의 해제 판정은 기존 규칙을 따릅니다. 약화에는 `"magnitude_bp":1500`을 함께 적습니다. 기동력의 기존 `count`(100틱/0=탐험 동안)는 유지합니다. 주변·전체 공개와 `REVEAL_NEXT_NODE_TYPE`의 정예 최단 경로 공개는 실제 방문 처리 없이 어둠만 걷습니다. 바람막이 야영지 성공 보상은 `SUPPLY_FLAT` 50 하나입니다.

이벤트 연결: `ROLL_EQUIPMENT_DROP_KEEP_HIGHEST`는 매 호출을 별도 묶음으로 기록해 최고 레벨 1개만 지급합니다. `MOVE_ALONG_SELECTED_PATH`는 선택한 인접 경로의 실제 이동마다 행동·이동 보급 비용을 면제하며 성공한 이동에서만 차감합니다. 이벤트의 `COST`는 비용 합계가 부족하면 거부합니다. 공용 함정의 상태도 `TIMED_COMBAT_STATUS`·50틱이며 `master/events.json`과 `TrapData.csv`를 같이 갱신합니다. `TRAP_MAJOR_FAIL`은 런타임에서 유효한 부상 원인 `EVENT_MAJOR_FAILURE`로 변환됩니다.

### 일반 탐험과 원정대 리그 라이벌

일반 탐험 목표는 `SnapshotMatchRuleData`의 `DUNGEON_LOW/SIMILAR/HIGH_POWER_PERCENT`(97/107/117, 2026-10-11 라이벌 +10% 상향 전 88/97/106), DB 허용 오차는 `DUNGEON_USER_TOLERANCE_BP`(200=±2%)다. 약함 전부 AI, 비슷함·강함 각 1팀만 다른 계정 DB 소대를 우선 사용한다. `SnapshotBandScaleData`는 별도 챔피언스 호환 매칭용이며 일반 탐험 목표를 바꾸지 않는다.

리그 AI 기준은 `DungeonCatalogData`에서 활성인 같은 grade의 `recommendedPower` 평균이다. `LeagueTierData`의 `opponentPowerPercent`는 호환 열 100이며 기존 88/96/104/118/124% 생성 배율과 `MEMBER_POWER_VARIANCE_BP`는 V3 생성에서 사용하지 않는다. Diamond는 전용 등록 저장소의 현재 다이아 주력 3명 소대를 우선 사용한다. League의 저장 warn/max는 `PersistenceDomainData` 163840/196608 bytes다.

리그 한 경기의 고정 상대는 5팀이며 플레이어를 포함한 시작점은 6개다. `SupportBuildAutoDungeonLayout`과 수동 `ConfigureDungeonSession`은 던전 기본 그래프의 시작점이 6개와 다르면 6팀 그래프를 선택한다. `DungeonCatalogData`의 grade·theme·추천 전투력·출현 풀은 유지하므로, 최상급 일반 던전의 8팀 그래프를 6팀으로 수정할 필요는 없다. 자동 동결 로스터의 실제 개수는 출정 매칭으로 확정되며 `RIVAL_ROSTER_TARGET_COUNT`의 구형 보충값으로 덮어쓰지 않는다.

### 생명의 샘 조정

`master/events.json`의 evt_life_spring은 공용 가중치 8, rest/pass 선택지다. 효과 정본은 `EventEffectData.csv`의 해당 choiceId 행이다. `WEIGHTED_REWARD` 하위 weight 70은 PARTY_FULL_RECOVERY, weight 30은 최대 HP 30% 즉시 피해(ignore_damage_taken=true)와 TEMP_DAMAGE_TAKEN 2000bp/50틱이다. 부모 extraJson.outcomes는 {"70":"SUCCESS","30":"FAILURE"}이며 가중치를 바꾸면 이 키도 함께 고친다. 공개 확률은 설명 문구에 쓰지 않고(2026-10-11) 서버가 `DungeonEventLogic.GetWeightedSuccessChanceBp`로 SUCCESS 가중치 비율을 계산해 선택지 옆 확률 칩에 표시하므로 가중치만 바꾸면 칩이 따라 바뀐다. `event.life_spring.prompt`는 다른 이벤트처럼 짧은 상황 설명과 질문만 둔다. 같은 저주는 중첩되지 않고 만료 시각을 갱신한다. build_event_effect_data.cjs --publish로 생성 JSON을 갱신한다.

숙련도 환급 안내는 `SkillSystemRuleData.MASTERY_SWAP_REFUND_BP`·`MASTERY_STONE_EXP`와 `SkillMasteryRuleData`를 읽는다. 현재 5000 BP·100 EXP/돌이며 환급은 누적 경험치의 50%를 돌 개수로 내림한다. `ui.skillmastery.refund_notice`의 `{refundPercent}`·`{stoneExp}`, `refund_preview`·`refund_received`의 `{count}`를 유지한다. 환급률을 수정하면 안내와 예상 개수도 함께 바뀐다. 같은 실제 차수의 스킬 재선택(몬스터·고유 전승의 SkillAliasData 호환 ID 포함)은 환급 0·숙련도 유지, 중복 스킬북은 별도의 등급별 돌 보상이다. 구형 고유 전승 ID는 후보의 inheritedSkillLevel과 슬롯의 inheritedLevel로 해석한다. 같은 ID라도 차수가 다르면 교체·환급하며, 교관 후보와 전승 보조제 자격도 같은 실제 차수 기준으로 검사한다.

스킬 요청 무응답 대기는 OperationsPolicyData.UI_REQUEST_TIMEOUT_SECONDS(현재 12초)를 사용한다. LocaleCharacterData의 ui.skillchoice.retry_request·request_timeout은 같은 요청 수동 재확인 문구다. ContentLocaleKeys에도 등록한다. skillRules.schemaVersion 7의 skillAliases는 SkillDefinitionCatalogLogic이 검증한 slot/unique ID 맵의 조회 DTO이며 새 저장 필드나 CSV 열이 아니다.

공개 아이템 표시 등급: `EquipmentVisualData.equipmentLevel`은 `EquipmentCatalogData.level`과 같아야 합니다. 서버 전용 장비 카탈로그를 클라이언트에서 조회하지 않고 이 공개 외형 값으로 장비 테두리 등급을 계산합니다. `generate_phase10_locale_visual_data.cjs`와 `item_grade_frames.test.cjs`가 두 값의 일치를 검사합니다. 새 아이템 표시 UI는 상점을 제외한 여러 아이템의 그리드일 때만 프로젝트 UIBuilder의 `item_grade_frame_policy.cjs` 대상에 등록하고, 슬롯·그리드 영역의 하단 약 15.33%에 `GradeFrame`을 생성하고, 표시 시 `ItemGradePresentationLogic.ApplyItemStripe`로 등급을 지정하며 빈 항목에는 빈 ID를 전달합니다.

## 기타 감사에서 확인한 규칙표 소유권 (2026-10-01)

| 변경할 값 | 원본 규칙표 / 필수 키 |
|---|---|
| 자연 MP 회복·물리 추가 회피 상한 | CombatRuntimeRuleData: MANA_NATURAL_RECOVERY_GAIN_MILLI=300, PHYSICAL_DODGE_CAP_BP=3500 |
| 공격·투사체 속도 보정 하한 | CombatRuntimeRuleData: ATTACK_SPEED_MIN_RATE_BP=1000, PROJECTILE_SPEED_MIN_RATE_BP=1000 |
| 대상 수 미기재 쿨다운 효과·사거리 이동 보너스 | CombatRuntimeRuleData: DEFAULT_COOLDOWN_ALLY_TARGETS=3, MOVEMENT_RANGE_BONUS_MAX_MILLI=500, MOVEMENT_RANGE_BONUS_PER_CELL_BP=1000 |
| 장비 최적화 비율 | CombatRuntimeRuleData: EQUIPMENT_OPTIMIZATION_BONUS_BP=1000, EQUIPMENT_OPTIMIZATION_MAX_HP_BP=1000 |
| 상자·시즌 지급의 원정 토큰 상한 | LeagueRuleData: REWARD_CHEST_MAX_TOKEN_REWARD=300 |
| 이벤트 점유 정보·미기재 효과 기본 지속시간 | ExplorationNumericRuleData: EVENT_INTEL_DURATION_TICKS=50, EVENT_EFFECT_DEFAULT_DURATION_TICKS=50 |
| 미기재 이벤트 약화·감속 | ExplorationNumericRuleData: EVENT_WEAKEN_DEFAULT_BP=1500, EVENT_SLOW_DEFAULT_BP=3000 |
| 생성 상대 장비 비용 가중치 | SnapshotMatchRuleData: EQUIPMENT_SCORE_ERROR_WEIGHT=10, EQUIPMENT_MISSING_WEAPON_COST=4, EQUIPMENT_MISSING_ARMOR_COST=2, EQUIPMENT_MISSING_ACCESSORY_COST=1, EQUIPMENT_MAGIC_MISMATCH_COST=3, EQUIPMENT_RANGE_MISMATCH_COST=1 |
| 챔피언스 대기열 영수증 보관 | ChampionsRuleData: MATCH_QUEUE_RECEIPT_MAX=128 |
| 자동 탐험·리그·튜토리얼 요청 대기 | UIPresentationRuleData: AUTO_REQUEST_TIMEOUT_SECONDS=15, LEAGUE_REQUEST_TIMEOUT_SECONDS=10, TUTORIAL_GRANT_TIMEOUT_SECONDS=15 |
| 외형 선택 한 페이지 | UIPresentationRuleData: APPEARANCE_PAGE_SIZE=12; 기존 12개 UI 셀 범위를 넘기지 않는다 |

위 값은 기존 구현과 동일하다. CSV 행을 추가/삭제하면 DataSetManifestData의 선언 행수도 함께 바꾼다. 로더는 필수 키·형식·범위를 검증하고 부분 로드를 게시하지 않는다. 설정을 위해 DataStorage를 새로 조회하지 않는다. 문의 업로드 토큰의 유효 시간 검사는 기존 SupportPolicyData.UPLOAD_TTL_MS를 함께 사용한다.

고유 단계의 서버 권위는 서버 전용 PromotionProgressionData다. 공개 스킬 표의 클라이언트 조회를 위해 서버 전용 표를 공개로 바꾸지 않는다. 투어용 ui.ops.tour.* 문구는 LocaleOperationsData가 소유한다. `tour_locale_refs.cjs`는 명시 번역 seed 또는 `translateTitle`로 모든 활성 언어를 채우고, LocaleOperationsData와 ContentLocaleKeys의 전체 CSV를 영어 키 비교 순서로 정렬한다. 두 출력을 파싱·검증·준비한 뒤 게시하여 번역과 키 등록을 같은 저작 작업에 맞춘다. ContentLocaleKeys는 모든 로케일 표의 실제 키 합집합이며 LocalizedUIBindingData는 `uiPath`와 `textField`로 실제 UI Text/PlaceHolder에 연결한다. `textMode=STATIC`은 네이티브 키 저작 색인, `DYNAMIC`은 스크립트 초기값이다. UUID는 UIBuilder가 보존한다. 본부 미니게임 테스트 버튼은 `LocaleAdventureData`의 기존 `ui.minigame.test.title`을 STATIC으로 연결하며, 테마 재생성에서도 빈 문구로 지우지 않는다.

master/events.json의 pool_tail_event_ids는 기존 이벤트 풀 마지막 순서를 보존하는 저작 입력이다. 마스터 manifest에는 boss_skills·monster_skill_balance_v2 참조와 monster_skill_animations·skill_icons 생성 입력도 등록한다. Archive 자료와 런타임 CSV를 임의로 서로 덮어쓰지 않는다.

### 탐험·전투 테마 색상 (2026-09-29)

`ManualThemeColorData.csv`는 9행(DEFAULT/숲·LAVA·SNOW·RUINS·CANYON 및 LOTUS·DAMIEN·LUCID·WILL)이다. `matchPriority`는 작은 정수가 우선하며 중복을 허용하지 않는다. 차원 보스 행은 맵 접미사보다 먼저 일치하도록 음수 우선순위를 사용한다. `map`은 지도/전투 상세 패널, `badge`는 지도 이름 배지, `scene`은 활동/이벤트 장면과 전투 조명의 색이다. 전투 상세 패널은 어두운 글자를 위해 map 색을 흰색에 16% 혼합한다. 차원 보스 ID는 호환용이며 등급별 실제 배역은 스우/데미안/루시드/윌이다. 서버 능력치나 전투 RNG에는 영향을 주지 않는다.

2026-10-01 탐험 음악 전환: 캐릭터 선택과 MANUAL/AUTO 로딩 중에는 EXPLORATION을 유지한다. 로딩창 종료 시 현재 화면 음악을 다시 결정하며, 탐험 지도와 활동 장면은 던전의 THEME_FOREST/SNOW/LAVA/RUINS/CANYON을 사용한다. 같은 테마의 지도·활동 전환은 음악을 재시작하지 않는다. 기존 위험 노드(NODE_DANGER)·전투·결과 음악 전환은 유지한다.

## 장신구 아이콘 및 방어구 상세 (2026-10-01)

장신구 17종의 표시명과 이미지는 메이플노트 클래식 귀고리와 동일 이름의 MSW 공식 `earaccessory`로 교체했습니다. `EquipmentCatalogData.sourceItemId`·`displayName`, `LocaleCharacterData`, `EquipmentVisualData`를 함께 맞춥니다. 이름 변경 전후와 원본 URL·RUID는 `Docs/Assets/AccessorySources.json`이 추적합니다. 안정 ID·레벨·수치·고정 효과는 부록13 §2.3/§2.4와 같고, 이전 문단의 구명칭은 당시 이력입니다.

`ExpeditionMaintenanceRosterPolicyLogic.NonWeaponStatLines`가 창고와 장비 선택창의 방어구·장신구 상세를 공통 생성합니다. 무기용 AD/AP·사거리·공격 간격 대신 실제 방어·저항·능력치·탐험 효과를 표시하며, 적용 테마·파티 상한·중첩 규칙도 표시합니다. 기존 보유 장비도 `ProjectCurrentItem`이 현재 기본 효과만 투영하여 오래된 무기 필드가 합산되지 않게 하며 각인·잠금·귀속·장착 정보는 보존합니다.

### ??? ?? ??

EquipmentVisualData? 82? ??? EquipmentCatalogData.level? ??? equipmentLevel? ???. ?? ? 10?? ? ??? ?? ?? ???. ProjectCurrentItem? ?? ???? ?? ????? ???? ? ??? ???? ????. ?? ???? ???????? ??? ????.

### 챔피언십 공유 상태 갱신

UIPresentationRuleData의 CHAMPIONS_REFRESH_TICK_SECONDS(5)는 알림 반영 최소 간격, CHAMPIONS_REFRESH_FALLBACK_SECONDS(15)는 대기·경기 중 재확인 간격, CHAMPIONS_READ_TIMEOUT_SECONDS(30)는 응답 없는 조회 교체와 명령 결과 재확인 시간이다. 명령은 자동 재전송하지 않는다. TICK ≤ FALLBACK ≤ TIMEOUT을 지키며 TICK은 5초 이상이다. 대회 편성 마감·매치 인원·서버 경기 규칙은 이 UI 표로 바꾸지 않는다.

### 첫 하급 숲 난이도 (2026-10-03)

초록 이끼 숲 권장값은 `master/live_dungeon_catalog.json`과 생성된 `DungeonCatalogData.csv`의 `recommendedPower=1280`이다(기존1600 대비20% 감소). `CombatRuntimeRuleData.csv`의 `DUNGEON_MONSTER_STAT_BP_JSON`은 던전별 HP·물리/마법 공격력 생성 배율이며 현재 `{ "DUN_LOW_FOREST":8000 }`이다. 미기재 던전은10000, 허용1..10000이다. 일반·정예·모든 보스 역할에 한 번 적용하고 공유 보스 보정은 이어서 적용한다. 라이벌 목표 밴드의 현행 퍼센트는 위 "일반 탐험과 원정대 리그 라이벌" 절을 따른다. 런타임 규칙140행과 `DataSetManifestData`의 EXACT 행 수를 함께 유지한다. 새로 생성되는 적에 적용한다.

### 던전별 정예 피해 보정 (2026-10-16)

`CombatRuntimeRuleData.DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP_JSON`은 평상시 정예의 던전별 최종 주는 피해 BP를 관리합니다. JSON 형식은 `{dungeonId: bp}`, 범위는 정수 1..50000이며 미등록 던전은 10000입니다. 받는 피해는 10000(중립)이고, 기준 소대의 정예 2기 전투 평균 HP 손실 65%에 맞춥니다. 10000 초과는 강화 보정입니다. `CombatRuntimeCatalogLogic.ParseDungeonEliteDamageMultipliers`가 비정상 JSON·키·수치를 카탈로그 공개 전에 거부하고 캐시합니다. 기본 HP·공격·방어·저항·스킬·일반 몬스터 스펙은 바꾸지 않습니다. 침략 전용 정예만 기존 `DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP=5000`과 `DUNGEON_ELITE_ENTRY_DAMAGE_TAKEN_BP=15000`을 사용합니다. `DungeonCombatCatalogLogic`이 새 조우에 배율을 넣고 `HeadlessCombatUnitTargetLogic`과 `CombatFormulaLogic.ResolveDamage`는 저장된 값을 그대로 사용합니다. 구형 조우의 5000/15000 또는 필드 누락 시 10000 기본값을 보존하며 DB 마이그레이션은 없습니다. CSV는 152행 EXACT이며 DataSetManifestData와 필수 규칙 목록을 함께 변경합니다. 수치·측정 조건은 `SimulationReports/monster-balance-current/elite_damage_calibration.json`, 호환 회귀는 `elite_damage_balance_regression.py`를 참조합니다.

### 던전 테마 난이도 순서 (2026-10-03)

사용자 지정 순서는 FOREST → SNOW → LAVA → CANYON → RUINS다. `master/live_dungeon_catalog.json`의 일반 던전 권장값과 catalogOrder, 변이 던전 저작 배열, `ContentThemeData.sortOrder`, `monster_calibration.py.THEMES`를 함께 맞춘다. UNDERWATER는 협곡의 기존 저장 ID 접미사다. 라이벌 생성/유저 스냅샷 검색은 변경된 권장값을 사용한다.

`CombatRuntimeRuleData.DUNGEON_ROLE_STAT_BP_JSON`은 던전별 NORMAL/ELITE/BOSS/HIDDEN_BOSS/DIMENSIONAL_BOSS의 `{hpBp,attackBp}`를 관리한다(1..100000, `DungeonCombatCatalogLogic.ApplyDungeonRoleStats` 검증). 실제 생성 HP와 물리·마법 공격력에 곱하고 평상시 정예의 던전별 피해 배율과 보스 등급 보정은 별도로 적용한다. 이벤트 전투의 지정 풀은 NORMAL 보정을 적용한다. 공유 종과 스킬 저작 DB는 보존하며 여기서 던전별 스펙을 조정한다. 현재152행 EXACT다. 역할별 보정 도입 당시 등급별8시드 평균 HP·기본 DPS 순서를 확인했고 하급 숲의1280·80% 배율과 당시 최종 생성 스펙은 보존됐다. 이후 정예 등장 공격력 배율은7000에서5000으로 변경됐다. 상세 값/측정 범위는 부록14 §1.1을 따른다.

### 콘텐츠 소모 속도 보스 보정 (2026-10-03)

`DUNGEON_ROLE_STAT_BP_JSON`의 중급5던전 BOSS `hpBp/attackBp`는 직전 값×0.9, 상급5던전 BOSS는×0.6(정수 반올림)이다. NORMAL/ELITE/HIDDEN_BOSS/DIMENSIONAL_BOSS는 이번 보정으로 바꾸지 않았다. 공유 몬스터·스킬 정본과 XP·승급·에너지 표를 덮어쓰지 않는다.140행 EXACT, 정예 공격·방어5000bp, 하급 숲8000bp와 권장값1280을 유지한다. 변경10개의 실제 bp와 측정 범위는 `SimulationReports/content-pacing-current/monster_stat_changes.csv`·`README.md`를 따른다. 생성/재발행 작업 뒤에도 이 수동 보정 행이 보존됐는지 확인한다.


계정 초기화 운영 정책: `OPS_RESET_CASE_ID_MAX=80`, `OPS_RESET_KICK_DELAY_SECONDS=1.5`, `OPS_RESET_FLAG_WAIT_SECONDS=15`, `OPS_RESET_FLAG_POLL_SECONDS=0.2`, `OPS_UI_RESET_TIMEOUT_SECONDS=60`를 `OperationsPolicyData.csv`에서 관리한다. 사유는 기존 `OPS_REASON_MIN=4`·`OPS_REASON_MAX=180`의 정제 후 바이트 길이로 검증한다. LocaleOperationsData의 `ui.p2.admin2.reset.reason_too_short`의 두 `%s`는 한글만 쓸 때의 최소 글자 수(최소 바이트÷3 올림)와 영문·숫자만 쓸 때의 최소 글자 수다. `reason_profile_code_invalid`는 허용 문자와 최대 길이를 안내한다. `reviewing/review_countdown`의 `%s`는 정책 한도에서 경과 시간을 뺀 남은 응답 대기 초이며 초가 바뀔 때 본문/버튼을 갱신한다. `request_invalid`는 현재 입력이 유효하지만 서버가 요청을 검증하지 못한 경우, `preview_failed/preview_timeout`은 검토 실패/대기 종료 안내다. ContentLocaleKeys와 번역 원본도 함께 유지한다. 기존 값과 MSW 퇴장 저장 경계를 유지한다. 카탈로그는 다섯 키를 필수 검증하고 소수 초는 킥 지연·플래그 폴링 키에서만 추가 허용한다.

영입 UI의 `ui.recruit.*` 문구는 `LocaleCharacterData.csv`에 두며 `locale_partition_contract.cjs`의 Character 소유 규칙으로 검증한다. 다른 로케일 파일에 같은 namespace를 분산하지 않는다.

### 무료·유료 스카우트권

`CommerceRuleData.PAID_RANDOM_POLICY_RETRY_MS=30000`은 실패/무응답 재조회 최소 간격이고 `PAID_RANDOM_LOGIN_PRIORITY=45`는 초기화 이후·월정액 보상 이전의 조회 시작 순서다. 두 양수 키를 로더에서 필수 검증한다. 시간 갱신 UI도 같은 정책 판정을 사용하며 상점 응답은 스타터 무기 수령 뒤의 갱신을 포함해 공통 정책 투영을 거친다.

CASH_SCOUT_TICKET은 가격1·지급 scout_ticket이며 무료 차원결정으로 결제해도 유료권이다. SUPPLY_SCOUT_TICKET은 1000토큰·지급 scout_ticket_free다. 무료/유료를 나누는 ID는 scout_ticket, promotion_speed_ticket(시간가속기), inheritance_booster, engraving_scroll_chaos, engraving_refine_stone의 다섯 종류이며 무료 ID는 각 이름에 `_free`를 붙인다. 기존 ID는 유료/출처 미확인 재고다. 차원결정·유료 패키지·결제 보너스에는 기존 ID, 순수 플레이·토큰 상점 보상에는 무료 ID를 명시한다. 공용 지급 함수는 임의로 재분류하지 않으며 취소·환불도 원래 ID를 유지한다. 무료 ID를 현금/차원결정 상품 또는 EntitlementProductData에 연결하면 MonetizationCatalogLogic이 거절한다. 무료 지갑 ID는 ResourceLedgerData와 토큰 상품을 통해 등록한다.

신규 계정의 스카우트 무료권 기본값은2·유료권0이며 나머지 무료 소모품 기본값은0이다. 기존 저장분을 무료로 변환하지 않는다. MonsterDropData·LeagueSeasonRewardData·ObjectiveDefinitionData의 대상 신규 보상은 무료 ID를 사용한다. 드롭 생성기 sync_magic_engraving_distribution.cjs도 무료 ID를 유지한다. GrowthItemCatalogData·ItemUseData(각인)·RuleCodexEntryData와 번역 키를 함께 등록한다. ui.scout.*·ui.random.* 문구는 LocaleEconomyData 소유다. 무료분 우선 사용 후 서버 API `ArePaidRandomItemsRestricted == true`가 확인된 유저만 네 확률 소모품(스카우트권·혼돈 주문서·정제석·전승 보조제)의 유료분 구매·사용을 제한한다. false·조회 중·nil·오류에는 제한하지 않으며 Maker nil도 같다. 시간가속기는 자체 제한하지 않고 두 잔액과 무료 우선 소비를 유지한다. 회귀는 random_consumable_origin_regression.py·scout_regional_claim_regression.py·promotion_accelerator_deadline_regression.py, Maker 확인용 fixture는 random_consumable_origin_server.lua를 사용한다. 최신 변경은 코드 검증 범위다.

지역 정책 행동 알림: API true가 확인된 유저가 제한 대상 유료 소비·구매 버튼을 누를 때만 `ui.random.restricted`를 기존 공용 알림 팝업으로 표시한다. 조회 중·nil·실패는 제한으로 해석하지 않으며 `ui.random.policy_unavailable`은 현행 제한 팝업 경로에서 사용하지 않는 호환 문구다. 서버 정책·무료 우선 지급/소비 규칙은 문구 변경과 독립적으로 유지한다.

보유 수량 표시 키: `ui.random.total_count`는 일반/미확인 유저의 합계, `ui.random.counts`는 true 확인 유저의 무료·유료 구분, `ui.random.consume_one`은 사용 화면 재료 아이콘 옆 ×1 소모 문구다. 스카우트 툴팁은 true 확인 유저에게만, 차원결정 툴팁은 모든 유저에게 표시한다.


스카우트 확인 문구(2026-10-04): `LocaleEconomyData.csv`의 `ui.scout.confirm.*` 7개 키는 시작/즉시완료 질문, 권 이름, 1장 소모, 예/아니오를 구성한다. `ui.scout.instant_action`은 빨간 즉시완료 버튼 문구다. 빈 슬롯은 `LocaleHeadquartersData.csv`의 `ui.facility.071`, 탐색 중 안내는 `ui.facility.078`이며 남은 시간 줄바꿈은 렌더러가 추가한다. 아이콘은 기존 스카우트 상단 두 권 칩의 ImageRUID를 공유한다. 새 로케일 키는 `ContentLocaleKeys.csv`에도 등록한다.


### 소모품 무료/유료 ID와 일반 표시 이름 (2026-10-04)

저장 쌍 5종은 `scout_ticket`, `promotion_speed_ticket`(시간가속기), `inheritance_booster`, `engraving_scroll_chaos`, `engraving_refine_stone`와 각 `_free` ID다. GrowthItemCatalogData의 무료 행은 기본 행의 titleKey/descriptionKey를 공유한다. 일반 이름·설명·지급 라벨에 무료/유료 접두사를 넣지 않는다. LocaleEconomyData의 `ui.random.*.free_name`, `shop.wallet.*_free`, `entitlement.*_free` 키는 저장 ID 호환용으로 유지하지만 값은 일반 품목명이며, 상점 ShopProductData의 displayName/description/grantLabel과 KO 로케일도 같은 정책을 따른다. RuleCodexEntryData의 통합 ITEM 투영은 이 원본에서 이름·설명만 갱신한다. 일반 이름만 바꾸는 작업은 지급/차감/환불 ID를 바꾸지 않는다. 시간가속기 통합은 별도 명시된 변경으로 구 스카우트 즉시완료권을 출처별로 합산한다. API true 사용자 전용 무료/유료 수량·정책 설명 키는 유지한다.

스카우트 상세 수량 두 줄은 `ui.random.tooltip_paid`·`ui.random.tooltip_free`(LocaleEconomyData)의 `{n}` 형식을 쓴다. `ui.crystal.tooltip_paid/free`는 차원결정 전용이므로 권 툴팁에서 재사용하지 않는다.

## 시간가속기 통합 (2026-10-04)

시간가속기는 승급·스카우트 즉시완료권을 통합한 품목이다. 저장 ID는 기존 `promotion_speed_ticket`·`promotion_speed_ticket_free`를 유지한다. Resources 로드 마이그레이션은 구 `scout_instant_ticket`·`scout_instant_ticket_free`를 출처별로 1:1 합산하고 구 잔액을 0으로 만든다. 음수·소수·범위 초과 합산은 변경 전에 거절하며 재로드 시 중복 지급하지 않는다. 구 우편·지급 ID는 StorageId로 같은 출처의 시간가속기에 연결한다. 기존 영수증과 저장·복구 경계는 유지한다. 스카우트 DTO·칩·확인 팝업·승급 비용은 공용 재고에서 사용 1회당 1개를 소모한다. 아이콘은 기존 승급권 `77f6bf5cb7824eca90e471183794947c`다. 차원결정 2개 또는 원정대 토큰 2,000개에 시간가속기 1개를 판매하며, 토큰 스카우트권 1,000개·외형 변경권 결정 10개/토큰 5,000개·정원 확장 결정 5개가 현행 가격이다.


발자국 시간 설정(2026-10-05): ExplorationNumericRuleData의 TRACE_BASE_TICKS=30, TRACE_MIN_TICKS=20, EXHAUSTED_TRACE_BONUS_TICKS=10, TRACE_RECENT_TICKS=20을 사용한다. TRACE_LEGACY_TURN_TICKS=10은 기존 ExplorationActionRuleData/ExplorationThemeRuleData의 traceBonusTurns와 TRACE_DURATION_FLAT 선언을 틱으로 환산하는 호환 단위다. CSV의 기존 1/2 값은 각각 10/20틱이며 기존 TURN 키를 틱 시간으로 직접 사용하지 않는다. 새 원본은 createdTick/expiresTick, 표시 나이는 ageTicks이며 행동 턴은 기록·판정용으로만 유지한다. AutoExplorationScalarRuleData의 INTEL_STALE_AGE_MIN=21도 틱 단위다.

스킬 설명의 TRACE_DURATION_FLAT는 서버 전용 ExplorationRuleCatalogLogic을 클라이언트에서 호출하지 않는다. 클라이언트가 읽는 ExpeditionPresentationRuleData의 TRACE_LEGACY_UNIT_TICKS=10으로 환산해 틱 단위를 붙인다. 서버의 TRACE_LEGACY_TURN_TICKS와 같은 환산 단위를 유지하며 회귀 검사에서 두 행의 일치를 확인한다.

### 배경·영입 시연 번역 보완

`LocaleGeneratedUIData.csv`의 `ui.sound.recruit_candidates`·`ui.sound.recruit_candidate.01~10`과 `LocaleOperationsData.csv`의 `ui.background_showcase.*` 11개 문구는 ko/en 원문을 유지하며 zh-cn·zh-tw·ja·es를 보완한다. 총 22키를 `ContentLocaleKeys.csv`에 등록하고 같은 이름의 `tools/msw/translations/*.json`에도 보관한다. 문구 품질 검토는 이 22키를 대상으로 한다. 운영 연결·초기화 화면 5개 표시와 보스 보상 제목의 기존 번역 키 연결 누락은 `LocalizedUIBindingData.csv`의 DYNAMIC 행으로 복구한다. `generate_localized_ui_bindings.cjs`가 런타임 표시와 초기값을 같은 키로 맞춘다.

Discord 연결 화면의 ui.p2.admin2.connection.collector_tab·discord_tab·discord.* 문구 17개는 LocaleOperationsData와 ContentLocaleKeys에서 관리한다. ConnectionPage의 두 탭은 LocalizedUIBindingData에 연결하며, 비밀 웹훅은 CSV/UI 자산에 넣지 않는다.


운영 계정 접속 조회: RequestOperatorPlayerPresence는 GameRequestBridgeFeatureLogic 소유이며 maxCalls=4/refillPerSecond=0.5다. OperationsPolicyData의 OPS_PRESENCE_REFRESH_SECONDS=30, OPS_PRESENCE_TIMEOUT_SECONDS=8, OPS_PRESENCE_INSTANCE_LIMIT=256, OPS_PRESENCE_PENDING_LIMIT=16, OPS_PRESENCE_TARGET_LIMIT=100을 검증한다. 대상 수는 OPS_PAGE_SIZE와 TARGET_LIMIT 중 작은 값 이내이며 화면은 현재 다섯 행만 요청한다. 갱신 간격은 대기 상한+2초보다 커야 한다. 접속 결과는 DB에 저장하지 않고 MSW 네이티브 인스턴스/유저 조회로 관측한다. LocaleOperationsData의 ui.p2.admin2.account_presenter.presence_online/presence_offline은 여섯 언어의 접속 중/미접속 표기이며 기존 presence_unconfirmed와 함께 쓴다. 실패/응답 누락은 미확인으로 남기며 계정 목록 스캔·세션 소유권에는 사용하지 않는다.

전투 기본 시작 배치: CombatSpatialRuleData의 MONSTER_DEFAULT_CELL_1~5는 23·31·39·15·47이다. 일반 몬스터와 라이벌이 오른쪽 한 열에서 시작하며 배치 미리보기·실제 서버 전투·셀 없는 구형 표시 fallback이 같은 공개 카탈로그를 사용한다.


에너지 충전창의 교환 비율은 차원결정/번개 아이콘과 ENERGY_PURCHASE_CRYSTAL_COST·ENERGY_PURCHASE_AMOUNT 숫자로 표시한다. 아래 요약 두 줄은 LocaleHeadquartersData의 ui.headquarters.energy_purchase.owned(`보유` 라벨, UI에 키로 직접 연결) → 재화 아이콘 → 코드가 쓰는 보유 수량과 초록 `+ 얻는 양`·빨강 `- 쓰는 양` 순서로 표시한다(2026-10-09; 이전 energy·cost 문장 키는 번역 보존용으로 남겨 두며 화면에서는 쓰지 않는다). 이 키의 여섯 언어 CSV와 tools/msw/translations/LocaleHeadquartersData.json의 네 언어 원본을 함께 유지한다. 구매 금액·보유 상한·재화 차감 정책은 변경하지 않는다.

### 날개 상품 판매 보류 (2026-10-06)

`ShopProductData.csv`의 `CASH_WING_AURORA.enabled=false`로 오로라 엔젤 날개를 상점 목록과 신규 구매에서 제외한다. 전승 보조제의 판매중지와 같은 카탈로그 규칙이다. 상품 ID·가격 16(보관값)·`WING_AURORA_ANGEL` 지급 정의와 이미 보유한 날개의 착용은 유지한다. 재판매할 때 해당 행의 `enabled`만 활성화한다.

상대 조우 후 도망 성공 알림은 LocaleAdventureData의 ui.manual.rival_fled(“적이 도망쳤습니다!”)로 편집합니다. 서버가 확인한 성공 응답에서만 표시하며 후퇴 목적지나 미감지 이동 방향을 공개하지 않습니다.

내가 [후퇴한다]를 눌렀을 때의 결과 알림은 LocaleAdventureData의 ui.manual.retreat_failed(“상대가 우리보다 더 빠릅니다! 후퇴할 수 없으니 전투에 돌입합니다!”, 확인을 누르면 전투개시 연출)와 ui.manual.retreat_succeeded(“후퇴에 성공했습니다!”)로 편집합니다(2026-10-18).

이벤트 선택지가 매복 전투로 이어질 때의 알림 제목은 LocaleAdventureData의 ui.manual.event.ambush_title(“몬스터의 매복에 당했습니다!”)로 편집합니다. 제목 아래 문장은 그 이벤트의 실패 문장(수레 수색 ui.manual.231, 흔적 추적 ui.manual.238)을 그대로 씁니다. 확인을 누르면 전투개시 연출 뒤 배치 화면으로 이동합니다.

운영 공지 게시 저장 계약: `SharedStorageLogic.InitializeLiveOpsDocument`는 예약 공지/이벤트 일정 문서만 최초 생성하며 신선한 readback으로 ACK 유실을 확인한다. 크레딧 거절과 문서 부재가 모두 확인된 현재 요청만 해당 초기화 선출 값을 해제한다. 불명확한 과거 실패를 자동 해제하지 않는다. `LiveOpsOverrideSupportLogic.Load`는 stale 상태를 유지하고 쓰기에서 차단한다. `LiveOpsRuntimeCatalogSupportLogic.MutateOverride`는 저장 ACK와 이후 목록/인스턴스 갱신을 구분하며 갱신 실패에도 저장 성공·revision을 보존하고 재갱신을 예약한다. `schemaVersion`은 공지 ID로 사용할 수 없다. 저장 완료·갱신 지연 결과는 운영자 화면에서 별도 다국어 안내로 표시한다.

### 공유 보스 복구 안내 (2026-10-07)

공유 보스 복구 안내는 `LocaleAdventureData.csv`의 `ui.manual.boss_recovery.retry`·`ui.manual.boss_recovery.message`에서 편집한다. 기존 버튼을 재사용하는 6개 언어 문구이며 `ContentLocaleKeys.csv`에도 등록한다. 이 문구 추가는 침략 발생률·보상·저장 데이터 정책을 변경하지 않는다.

### 몬스터 노드 진입 기습 (2026-10-07)

`ExplorationNumericRuleData.MANUAL_MONSTER_ARRIVAL_AMBUSH_CHANCE_BP`는 2026-10-19부터 쓰지 않는다(롤백 대비로 행·값 2000 유지). 지금은 수동 몬스터 진입이 기본 기습이고, 회피 조건은 같은 표의 `MANUAL_MONSTER_EVADE_REFERENCE_MEMBERS`(3, 권장 전투력을 나눌 평균 소대 인원)·`MANUAL_MONSTER_EVADE_REFERENCE_STAT_SHARE_BP`(6000, 평균 대원 전투력 중 기본 스탯 몫)·`MANUAL_MONSTER_EVADE_SENSE_BP`(18000, 최고 감각이 평균 스탯의 180% 이상이면 흔적 회피)·`MANUAL_MONSTER_EVADE_MOBILITY_BP`(15000, 소대 기동력이 평균 소대 기동력의 150% 이상이면 속도 회피)가 정한다. 평균 스탯 = 권장 전투력 ÷ 인원 × 몫 ÷ 52(`SkillPowerScoreData` STAT_POINT MAIN+VIT+MINOR×4). 회피 문구는 `ui.manual.monster_evade_sense`·`ui.manual.monster_evade_mobility`, 버튼은 `ui.manual.node_function_choice_fight`·`ui.manual.node_function_choice_evade`(6개 언어·번역 원본·ContentLocaleKeys 함께 유지). 이전 규칙: 수동 플레이어의 사용 가능한 몬스터 노드 진입 기습 확률 2000 BP(20%), 범위 0~10000. 판정은 서버에서 진입마다 한 번 수행하며 자동·NPC와 쿨타임·사용 중 노드는 제외한다. 팝업/확인 문구는 `LocaleAdventureData`의 `ui.manual.monster_ambush`·`ui.manual.node_function_choice_confirm`이며(2026-10-21부터 회피 불가 기습은 이 확인창을 생략하고 자동 확인이 실패했을 때만 대체로 표시) 6개 언어·번역 원본·ContentLocaleKeys를 함께 유지한다. `nodeFunctionAmbush`는 기존 Run 소대의 선택적 표시값이며 저장 키·스키마 버전·구버전 데이터 초기화를 추가하지 않는다.

위험 감지 해골(2026-10-24)은 `ExplorationNumericRuleData`의 `DANGER_SENSE_*` 행이 정한다. 정확도 등급은 최고 감각 ÷ 평균 대원 스탯(위 `MANUAL_MONSTER_EVADE_REFERENCE_*`와 같은 역산)으로 `DANGER_SENSE_CERTAIN/CLEAR/VAGUE_RATIO_BP`(20000/15000/10000) 경계를 쓰고, 등급별 오판 확률은 `DANGER_SENSE_CERTAIN/CLEAR/VAGUE/POOR_ERROR_BP`(300/1500/3500/5500), POOR 오판 중 2개 차이 몫은 `DANGER_SENSE_POOR_WIDE_SHARE_BP`(5000)다. 싸움 세기는 권장 전투력의 `DANGER_SENSE_NORMAL_POWER_BP`(7500)·`DANGER_SENSE_ELITE_POWER_BP`(11000), 소대 힘의 체력 하한은 `DANGER_SENSE_HP_FLOOR_BP`(4000), 해골 경계는 `DANGER_SENSE_ONE/TWO/THREE_SKULL_BP`(6000/9000/12000), 랜덤 노드 범위는 `DANGER_SENSE_RANDOM_MIN/MAX`(1/2), 사건 노드는 `DANGER_SENSE_EVENT_SKULLS`(1), 전체 끄기는 `DANGER_SENSE_ENABLED`(1)다. 지도 표시 간격·여백·등급별 투명도는 `ManualPresentationRuleData`의 `DANGER_MARK_SKULL_SPACING`(22)·`DANGER_MARK_PLATE_PADDING`(6)·`DANGER_MARK_ALPHA_CERTAIN/CLEAR/VAGUE/POOR`(1/0.92/0.72/0.55)다. 응답 전용 판정이라 저장 키·스키마는 없다. AI 소대의 이웃 노드 위험 판단도 같은 행을 쓴다(2026-10-24). AI 소대끼리 충돌할 때의 옛 고정 확률 `MANUAL_NPC_COOPERATION_BASE_BP`·`MANUAL_NPC_NEUTRAL_SPLIT_DIVISOR`는 2026-10-24부터 읽지 않는다(로더 필수 행이라 삭제 금지).

지진 구역(2026-10-24)은 `ExplorationNumericRuleData`의 `MANUAL_EARTHQUAKE_ZONE_*` 행이 정한다. `ZONE_ARC_DEGREES`(90)는 맵 중심에서 시드 방향으로 펼친 부채꼴 폭, `ZONE_WARNING_TICKS`(70)는 붉은 경고가 이어지는 던전 틱, `ZONE_DRAIN_INTERVAL_TICKS`(10)·`ZONE_DRAIN_BP`(1000)는 경고 구역에 머문 탐험대가 그 틱마다 대원별 최대 HP 몇 bp를 잃는지, `ZONE_MAX_COUNT`(2)는 한 런에서 무너지는 구역 수 상한(0이면 지진 이벤트가 풀에서 빠진다)이다. 붕괴한 노드는 런 끝까지 닫힌다. 노드 색은 `ManualStyleColorData`의 `NODE_QUAKE_WARNING`(경고 빨강)·`NODE_QUAKE_CLOSED`(붕괴 회색)를 바꾼다. 기존 `MANUAL_EARTHQUAKE_DURATION_TICKS`·`MANUAL_EARTHQUAKE_CLOSE_COUNT`는 2026-10-24 이전 저장분의 임시 간선 폐쇄 복원에만 남아 새 지진에는 쓰이지 않는다(행 삭제 금지, 로더 필수 행).


보급품 부족의 노란 경고 아이콘은 붉은 화면과 별도로 실제 수량 **20 이하**에서 표시한다(`ManualExplorationUILogic:UpdateExplorationHudLayout`). 20 초과 또는 정보 없음이면 숨기며 최대 보급품 대비 비율을 사용하지 않는다. 경고 그림·등록 정보는 `ASSET_EDIT_HERE.md`의 보급품 부족 경고 아이콘 항목을 따른다.


### 일일 탐험·리그 시작 횟수 (2026-10-07)

`GameplayFactOutboxLogic:EnlistExplorationAttempt`가 기존 수동·자동 출발 UoW에 GameplayFactOutbox·QuestProgress·AchievementProgress를 추가한다. `StageExplorationAttempt`는 새 run/job ID별 DUNGEON_ENTER 1회와 리그 소대의 LEAGUE_ENTER 1회를 적재하고 기존 PrepareDrain으로 즉시 투영한다. 입장 전 예약·등록은 세지 않으며 연습·실패·재전송·인계·결산은 추가 횟수를 만들지 않는다. 출발 시각의 게임 날짜에 귀속되고, 출발 비용·헤더·횟수·영수증은 기존 periodic/leave flush와 같은 단위로 지연 저장한다. 실패는 기존 UoW 롤백을 사용한다. 일일임무 ID·활동도·보상은 유지한다. QuestProgress의 선택 필드 dailyAttemptRevision=1로 기존 당일 DUNGEON_CLEAR 실적을 DUNGEON_ENTER로 한 번 계승하고, 바뀐 임무의 기존 달성·수령은 선택 필드 grandfatheredDailyCompletion으로 유지한다. 기존 조건별 값도 지우지 않는다. 다음 게임일에는 기존 일일 행·facts 초기화가 이 계승을 만료하며 새 리그 횟수로 계산한다. 업적·주간·기간 임무의 DUNGEON_CLEAR는 결산 기준을 유지한다.


`SkillGradeEconomyData.lowerGrade`는 등록된 등급 또는 종료값(빈 문자열)이어야 합니다. `SkillEconomyCatalogLogic.EnsureLoaded_ParseGradeEconomy`는 자기 참조와 여러 등급의 순환도 카탈로그 로드 전에 거부합니다. `SettlementRewardPolicyLogic.SelectDroppedSkillId`는 정산 폴백에서 재방문을 막고 순환 진단을 남깁니다. 정상 하위 등급 체인·기존 저장 ID/동결 보상은 바꾸지 않습니다.

### 사운드 시연 음량 저장

`SoundVolumeData.csv`는 RUID별 `volumePercent`를 저장하며 누락값은 50이다. 50%는 기존 음량 그대로, 51%는 1.02배, 0%는 음소거이며 같은 RUID는 조절값을 공유한다. 기존 cue/track 기준 음량과 개인 master/bgm/sfx는 유지하고 `volumePercent / 50`을 추가로 곱한 뒤 최종 출력을 0~1로 제한한다. `StartSoundSimulator.cmd` 또는 기존 아트 저장 도구 실행 → Maker 사운드 시연 → 음량 조절 → **음량 저장** 순서로 사용한다. 저장 연결 실패 시 도구를 실행한 뒤 **저장 연결**을 누른다. `SoundVolumeData.csv`와 `.userdataset`을 함께 배포하며 기존 `AudioCueData.volumeScale`·`BGMTrackData.volume`은 50% 기준값이다. 저장 전 변경은 시연에만 적용되고 성공 ACK 뒤 현재 게임·다음 실행에 적용된다. 기존 개인 음량이나 계정 DB는 바뀌지 않는다.

2026-10-20 영역 격리 안내: `LocaleCoreExperienceData`/`ContentLocaleKeys`에 `ui.support.domain_unavailable`을 추가했다. 데이터 검증 실패로 해당 기능이 제한될 때 사용하며 자동 재시도나 재확인 버튼을 요구하지 않는다. 가격/보상 테이블 변경과는 별도 배포 단위다.

### 출시 보유 카탈로그 호환성 (2026-10-20)

상세 전투·성장·장비 정의 466행의 `ReleasedOwnedDefinitionData`와 생성기는 이번 후보에서 제거했다. 현재 카탈로그만 콘텐츠 실행·획득·표시의 정의를 제공한다. 저장 압축 키의 해석에 필요한 `PersistenceCodecAliasData` 및 `PersistenceCodecAliasCatalogLogic`의 동결 7사전은 유지하므로 기존 alias 위치를 삭제·재번호화하지 않는다. 현재 정의가 없는 저장 ID나 축소된 한도 밖 값은 원문과 보유권을 유지하고 해당 영역을 unavailable로 처리한다. 삭제된 정의를 과거 효과·한도·가격·드롭으로 보충하거나 계정값을 임의 보정하지 않는다.

전용 owned 재해석 플래그·복구 로직과 전체 native RLS 사본/전환 생성기는 제거했다. 현재 표를 편집한 뒤 canonical 카탈로그 검증과 저장 원문 보존, 정상 current ID의 읽기→변경→저장→재로드, 실제 a23 코덱 왕복을 각각 검증한다. 동결 코덱 해석은 기능 플래그 OFF에서도 유지하며 DataStorage 키·계정 필드는 추가하지 않는다.

시장 주기 정책: `MARKET_SETTLEMENT_INTERVAL_SECONDS`는 기본90초이며90~600초를 허용합니다. `MARKET_SETTLEMENT_SLOW_INTERVAL_SECONDS`는 기본180초이며 기본값 이상인 기본 주기의 정수배여야 합니다. `OperationsPolicyCatalogLogic.ParseRules`가 이 계약을 검사합니다. 운영 중에는 기능 설정의 `RESILIENCE_MARKET_SLOW_POLL_ENABLED`(기본false)로 두 카탈로그 값을 선택하며, 숫자 입력이나 새 DB poll은 추가하지 않습니다. 주기 정산의 별도 서버 예산은90초당 최대1회 조회·무변경 저장0입니다. OperationalFlagData EXACT40, OperationsPolicyData MINIMUM109, DataSetManifestData self MINIMUM205를 함께 유지합니다. 새 플래그는 기존 계정/시장 데이터를 변환하지 않습니다.
