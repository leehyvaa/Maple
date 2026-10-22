# DungeonExplorers 아키텍처·확장 가이드

탐험 상태 복구(2026-10-21): `ManualExplorationRequestViewPolicyLogic`은 STATE_INVALID·PARTY_STATE_INVALID 및 포트/보스 상태 거절을 행동 재전송 없이 `ManualRunDetail` 권위 조회로 전환한다. 미니게임 완료·전투 재생 확인·보스 준비 거절은 각 전용 복구가 먼저 처리한다. 진행 중이면 지도·대기 전투/활동을 최신화하고, FINISHED_UNCLAIMED는 기존 정산으로, CLAIMED/NONE은 본부로 보낸다(새 출정은 최초 진입에서만 만든다). 구형 저장 상태 `ACTIVE`는 기존처럼 렌더한다. 실패한 조회·잘못된 응답·조회 시간 초과는 `RECOVERY_REQUIRED`에서 자동 요청을 끝낸다. `ManualExplorationMapGraphRequestPresenterLogic`의 확인/취소 안내는 재조회 또는 본부 복귀만 수행하며 포기·새 출정·보상 지급을 실행하지 않는다. 응답 ID·팝업 소유권 토큰/Run 참조로 늦은 결과와 지난 방문 콜백을 배제한다. 서버 `PlayerRunStateSupportLogic.SupportApplyManualCommand`는 소유권·버전·미확인 전투 검사를 유지하고, 이미 종료된 플레이어 소대의 미완료 상위 정산 전이만 기존 finalizer로 완결한다(`stopReason=SETTLEMENT`, 같은 clientActionId 재시도는 기존 응답). 저장 스키마·영수증·포탈 이용 규칙은 바꾸지 않는다.

정비 카드 UI 이관의 저장 순서(2026-10-08): `applyMaintenanceGalleryReveal`은 자식을 새 `MotionContent` 아래로 옮긴 뒤 프로젝트 UIBuilder의 `orderParentsBeforeChildren`으로 해당 하위 트리의 부모가 먼저 직렬화되게 한다. 자식이 먼저 기록되면 Maker가 빈 부모를 만들고 뒤의 실제 부모를 별도로 붙여, 같은 이름의 카드 컨테이너가 둘로 갈라질 수 있다. 순서 보정은 엔티티 UUID·컴포넌트·좌표·활성 상태·형제 표시 순서를 보존하고 대상 밖 엔티티의 직렬화 위치도 유지한다.

이미 잘못 가져온 Maker 계층은 순서 보정 후 일반 Refresh만으로 자식이 복구되지 않은 사례가 있었다. 저장 파일과 원본/ItemEntity를 대조하고 전체 재가져오기 후 네이티브 자식·풀 카드·Navigate 재진입까지 확인한다. 이번 최종 검증은 사용자 Reimport All 이후 원본 자식 6개와 표시 카드 12장의 진입·재진입을 통과했다. 세부 근거와 빈 교관 목록 검증 한계는 `Docs/Operations/Runtime_UI_Verification.md`에 기록한다.

교관 조회 작업량(2026-10-08): `MaintenanceInstructorLayoutLogic.BuildEntries`는 필터 처리에서 읽은 교관 등급의 정렬 순위를 해당 호출 안에서만 재사용한다. 배정 대원 6칸은 각 칸의 기존 처리 시점에 `ExpeditionMaintenanceRosterPolicyLogic.HasInstructorAssignedTo`로 배정 존재를 검사하고, 이를 위해 전체 교관 ID 목록을 만들거나 정렬하지 않는다. 메타데이터 제외·동률 ID 순서·선택·버튼 상태·칸 사이에 변경된 배정의 반영을 유지하며 서버 요청·DB 호출·저장 형식·연출 시간은 바꾸지 않는다.

정비 첫 초기화(2026-10-08): `MaintenanceDetailLayoutLogic.CancelMemberReveal`은 숨긴 카드·원본 템플릿의 `MotionContent`에 `CanvasGroupComponent`가 아직 없으면 생성한 뒤 투명도를 초기화한다. 기존 컴포넌트와 카드 공개 순서는 유지한다.

추가 화면 작업량 최적화(2026-10-08): `UIScreenRegistryLogic.ResolveModalRootPath`는 전체 맵 복사 대신 현재 등록 항목을 직접 조회하며, 외부에 제공하는 `GetModalRootMap`은 여전히 분리된 사본이다. `ExpeditionMaintenanceRosterPolicyLogic.BuildEquipmentGrid`는 호출마다 착용자 역인덱스를 한 번 만들고 같은 착용자의 이름을 한 번만 해석한다. 장착·해제·이름/언어 변경을 다음 호출에 반영하며 서버 데이터나 장기 캐시를 추가하지 않는다. `WarehousePresentationLogic.BrowseRows`는 현재 필터 결과가 기존 비교 규칙(등급/레벨·동률의 입력 순번)을 이미 만족할 때만 재정렬을 생략한다. 무기 장비는 분류에 무기 계열, 정렬에 레벨을 사용하므로 쓰이지 않는 등급 계산을 생략한다. 매 호출 새 목록과 순위를 만들며 원본 행·수량·ID는 수정하지 않는다. `UITransitionLogic`의 배치 계산 순서와 횟수는 유지한다.

화면 전환의 클라이언트 작업량(2026-10-08): `SlicedButtonPresentationLogic.NormalizeVisible`은 화면 별칭과 중첩 루트를 모아 최상위 루트부터 렌더러를 한 번씩 보정한다. 방문 집합은 매 호출 새로 만들어 동적 셀·문구의 다음 보정을 생략하지 않는다. `ManualExplorationMapPresenterLogic`은 노드·간선의 표시 필드를 스칼라 사본으로 비교해 변경된 항목만 갱신한다. 누락된 공개 키는 즉시 숨기고 캐시를 비우며, 입력 잠금은 캐시 적중과 별도로 반영한다. 테마·언어·스킨 준비·좌표·보스 HP/교전/정체 변경과 엔티티 교체는 재렌더 대상이다. `PlacementCombatPresenterLogic.Find`는 유효한 동일 경로 엔티티만 재사용하며 누락·삭제·이동은 재조회하고 세션 종료 시 해제한다. 모두 비동기 저장과 무관한 클라이언트 메모리이며 DB 호출·저장 형식·전투 판정·전환 시간·등장 연출은 유지한다.

직렬화 수정 검증(2026-10-08): 빈 Lua 테이블을 거부하는 MSW 동작을 반영한 JSON 포트에서 수정 전 신규/구형 교관 오퍼 저장과 마지막 구형 아이템 정리의 실패를 재현했고, 수정 후 추가 회귀 3건을 포함한 관련 회귀 78건이 통과했다(독립 습득 13·던전 전용 아이템 16·기존 몬스터 스킬 20·계정 이관 3·부트스트랩 18·인벤토리 영수증 8). 합성 schema 1/2 사본의 저장 형식 재로드·원본 백업·기존 영수증/진행 작업·확장 필드 보존과 재실행 무변경을 확인했다. 이번 수정에는 Maker를 사용하지 않았으며 새 빌드/Play·실제 출시 계정 사본·운영 DataStorage 저장 검증은 미확인이다. 아래 초기 Maker 결과를 이번 직렬화 수정의 검증 근거로 사용하지 않는다.

레벨업 스킬 처리(2026-10-13): `GrowthLogic`의 몬스터 스킬 추첨·연속 실패 보정·Lv3 최초 보장과 `SkillSelectionPolicyLogic.BuildLevelUpCandidates`를 제거했다. 신규 오퍼는 교관 전승 성공 시에만 원래 offerId의 `SKILL_CHOICE`와 `skillAcquisitionSource=INHERITED`를 기록하며, 전승이 없으면 스탯 처리 후 `RESOLVED`가 된다. 전승 확률·보조제·승급 고유스킬은 유지한다. `SkillChoiceUI`의 기존 습득·장착·교체·거절 동선은 신규 레벨업에서 전승 전용으로 사용한다. `SplitInheritedSkillOffers`는 이미 저장된 구형 일반·전승 혼합 오퍼의 권리를 보존하는 로드 호환 경로로만 남는다. 정산 큐의 확정 응답→재조회→다음 성장 처리, 캐릭터·인벤토리 UoW와 업무 영수증은 유지한다. `good_player_model.py`도 레벨업의 자동 몬스터 스킬 전투력 증가를 제거했으며, 스킬석 사용·교관 배정은 이 모델의 미추정 범위다.

호스트 검증(2026-10-13): 관련 자동 검사 78개와 `ContentValidatorLogic.ValidateBalanceTargets`가 통과했다. Characters schema 1/2 및 `CHARACTERS_TEXT_KEYS_2`/`CHARACTERS_TEXT_KEYS_3` 사본의 로드·저장 형식 재로드, 미결 일반/전승 선택·완료 기록·진행 중 작업·영수증 보존을 확인했다. 운영 계정이나 DB를 초기화하지 않았다.

Maker 후속 검증(2026-10-13): map01에서 Refresh·Play 후 최종 build Error 0/Warning 0, normal Error 0을 확인했다. 12:47:53의 `INHERITANCE_ONLY_NO_TEACHER_PASS cases=44`는 승급 0~4·대표 레벨·기존 실패 횟수 조합에서 일반 스킬/최초 보장 없이 스탯 증가만 처리함을 증명한다. `INHERITANCE_ONLY_TEACHER_PASS`는 실제 카탈로그 확률의 전승 성공·실패 및 보조제 분기를, `INHERITANCE_ONLY_EQUIP_RELOAD_PASS`는 전승 오퍼의 코덱 왕복·장착·중복 요청·출처/레벨 메타데이터를 확인했다. `INHERITANCE_ONLY_LEGACY_PASS cases=4`는 schema 1/2 × 텍스트 키 코덱 2/3의 분리 사본에서 기존 후보 둘·원본 결과·완료 기록·영수증·진행 작업을 보존하고 두 획득권을 순서대로 처리했다. `INHERITANCE_ONLY_SERVER_PASS accountUnchanged=true storageWrites=0`을 확인했으며, 운영 DataStorage 저장·재접속을 실행한 결과로 해석하지 않는다.

클라이언트는 `Navigate(OPEN_MANAGEMENT → OPEN_LEVEL_UP_SUMMARY/OPEN_SKILL_CHOICE)`의 전환 완료·소유권을 확인하고 실제 `ButtonClickEvent`를 사용했다. 서버에서 생성한 전승 표시 사본으로 요약 → 동일 팝업의 전승 1개 → 장착 슬롯 3개 → 뒤로를 확인했다. 전승 없는 표시 사본은 계속 버튼 후 선택 화면을 건너뛰었고, 구형 후보 둘은 첫 후보 거절 후 두 번째 후보로 넘어갔다. `INHERITANCE_UI_SUMMARY_TO_SKILL_PASS`·`INHERITANCE_UI_NO_SKILL_PASS`·`INHERITANCE_UI_LEGACY_PASS`가 근거이며 실제 계정 장착/성장 명령은 제출하지 않았다. 임시 큐 상태를 복원하고 12:53:31 `INHERITANCE_FINAL_PASS home=true choiceHidden=true queueRestored=true` 후 Stop했다. 초기 동시 실행/긴 직접 실행의 시작 로그는 완료 근거에서 제외했으며, 서버 회귀 입력은 일회 타이머 안에서 끝까지 실행하도록 갱신했다. 재사용 입력은 `tools/msw/fixtures/independent_level_up_skill_server.lua`, 원본 로그·일회성 UI 입력은 시스템 임시 폴더 `de-inheritance-maker-uxawppy4`에 보관한다. 기존 `STARTUP_SMOKE_WARN` 성능 경고는 별도 항목이며 출시 기기 성능 검증은 하지 않았다.

분리는 미결 기록에만 적용한다. 구형 일반 후보 둘의 택일 권리와 완료 기록을 보존하고 `skillChoiceSplitOriginalResult`에 분리 직전 결과를 보관한다. `skillChoiceSplitVersion=1`·`inheritedOfferId`·자식의 `parentOfferId`가 원본 관계를 기록한다. 재실행은 다시 분리하지 않으며 미지원 버전·자식 ID 충돌은 원본을 보존하고 실패한다. 기존 Characters schema 1/2·저장 키·텍스트 키 코덱 2/3은 유지한다. 구버전 서버도 분리된 표준 오퍼를 읽을 수 있으며 롤백 시 원본으로 자동 합치지 않는다. 전승 오퍼의 빈 `generalSkillCandidates`는 저장에서 생략하며 기존 reader의 `or {}`로 빈 목록을 해석한다. 원본 백업과 일반 후보·전승 획득권은 유지한다.

초기 구현 검증 범위: 신규 독립 습득 회귀 11건·기존 몬스터 스킬/전승 20건·정산 큐 응답 8건·성장/정산 저장 실패 10건·스킬 아이콘 호버 6건(55건)이 통과했다. 출시 형식을 재현한 합성 Characters schema 1/2 사본에서 일반 후보 보존·전승 분리·원본 결과·기존 영수증/진행 작업 보존·JSON 및 실제 텍스트 키 코덱 2/3 왕복·첫 습득 후 재로드·중복 요청을 확인했다. UI 검사는 실제 화면/큐 메서드와 명시적인 네트워크·렌더 포트를 사용했으며 두 번째 화면 재진입과 늦은 응답 격리를 확인했다. 운영 DB에는 검사 입력을 쓰지 않았다.

초기 구현 당시 Maker에서는 변경 반영 빌드 Error 0, UI 부팅과 일반 후보 수 1까지만 확인했다. 이후 일반 스킬의 신규 레벨업 습득은 폐지했으며, 구형 혼합 오퍼의 두 획득권과 신규 전승 UI는 위 2026-10-13 후속 검증으로 확인했다. 게시 환경의 실제 저장·재접속 및 구버전 서버와의 동시 실행은 이번에도 미확인이다. 당시 전역 dependency ratchet은 기존 순환·역할·저장 호출 목록 문제로 5개 검사 실패가 남았으며, 해당 네 스크립트 변경을 제외한 그래프와 비교한 신규 순환 없음·변경 클래스 역할 위반 없음 판정은 별도 근거다. 이번 Maker 스킬 검증을 전체 프로젝트 배포 준비 완료 판정으로 확대하지 않는다.

미사용 재료 `MAT_HIDDEN_SEAL_FRAGMENT`·`MAT_SLIME_GEL`은 드롭·정산·활성 카탈로그에서 제거했다. `PlayerInventorySupportLogic.ArchiveRetiredUnusedMaterials`가 보유량을 복구용 `retiredUnusedMaterials`에 보관하고 활성 잔액을 0으로 만든다. `ManualProgressionCargoSupportLogic`은 구형 가방의 해당 행을 `retiredUnusedMaterialRows`로 보관하고 표시·적재에서 제외한다. 구형 보상은 기존 지급 영수증을 처리하되 폐지 재료를 재지급하지 않는다.

스킬 파편은 폐지했다. `SkillGradeEconomyData`의 `fragmentId`는 호환 열 이름을 유지하되 `mastery_stone`으로 지정하고 `dismantleYield`는 일반/희귀/영웅/전설/궁극 1/2/4/8/16, `exchangeCost`는 모두 0이다. 스킬 거부·중복 스킬석에 같은 보상을 적용한다. `SkillProjectionDomainLogic.ConvertLegacyFragments`는 구형 파편을 하급/중급/상급당 숙련의 돌 2/4/8개로 변환하고 원본을 `legacySkillFragments`에 보관한다. 기존 교환 RPC는 `SKILL_FRAGMENT_RETIRED`로 거절하며 파편 아이템은 카탈로그에서 숨긴다.

2026-10-19 정리: 창고의 스킬 파편 교환 후보·슬롯·액션·진단과 미사용 DTO 필드를 제거했다. `BuildClientRuleSnapshot.fragmentExchangeRules`는 구형 클라이언트용 빈 배열로만 유지한다. 교환 Application은 계정 조회·UoW 없이 폐지 응답을 반환한다. 현재 지급 함수는 `GetMasteryStoneYield`, 스킬 거부 보상은 `rewardItemId`·`masteryStoneAmount`를 우선 사용한다. 저장된 선택 결과의 `fragment*` 별칭, `reject-fragment:` 영수증 접두사, `DUPLICATE_TO_FRAGMENT` 응답 코드와 구형 아이템 ID·코덱 별칭은 기존 저장·재시도·구형 클라이언트 호환을 위해 유지한다. 폐지된 locale 키도 호환용으로 유지하되 폐지 안내로 바꾸며, 현행 화면과 시연 안내는 숙련의 돌 규칙을 따른다. 동결된 과거 밸런스 스냅샷과 이를 재현하는 도구의 교환 지원은 과거 입력 재현용이며 현행 게임 기능이 아니다.

각인 부여 주문서 효과는 혼돈 한 종류이며 재고는 유료/출처 미확인 `engraving_scroll_chaos`와 무료 `engraving_scroll_chaos_free`로 분리한다. 기존 지정·등급별 주문서는 등록 ID를 호환용으로 남기고 표시·사용을 비활성화한다. `PlayerInventorySupportLogic.ConsolidateEngravingScrolls`가 로그인 이관에서 수량을 1:1 합산하고 원본 수량은 `legacyEngravingScrolls`에 보관한다. 과거 우편·정산 지급도 기존 영수증 확인 후 혼돈 ID로 적립한다. 탐험 가방은 `ManualProgressionCargoSupportLogic.EnsureRecoveredItems`에서 수량·순서를 합치며 이전 행과 드롭 영수증을 보존한다. 기존 지정 주문서 API는 `ENGRAVING_SCROLL_RETIRED`로 거절하고 혼돈 prepare/choice 경로만 사용한다. 몬스터 드롭의 기존 두 주문서 판정은 확률·수량을 유지한 채 모두 혼돈 주문서를 지급한다. 정제석·각인 옵션 37종 풀은 유지한다.

각인 직접 적용의 호환 RPC `RequestApplyChaosEngraving`은 완료된 `appliedOps` 요청의 재전송에만 무변경 성공을 반환한다. 신규 요청은 `ENGRAVING_CHOICE_REQUIRED`로 거절하며 주문서·장비·버전을 변경하지 않는다. 신규 혼돈은 `PrepareChaosEngraving` → `ResolveChaosEngraving`에서 후보를 추첨하고 사용자가 유지/적용을 선택한다. 혼돈에 티어 하락 방지를 적용하지 않으며 보호 정제만 기존 티어 이상을 보장한다.

각인 소켓과 혼돈 후보 비교의 제목·상세 수치는 `MagicEngravingPresenterLogic.FormatOptionValue`를 함께 사용한다. 비율 옵션의 저장값 500은 양쪽 모두 `+5.0%`로 표시하며 상세 줄에 내부 BP 값을 노출하지 않는다. 고정 능력치는 정수로 표시한다. 표시 변환은 장비·보류 후보 원본을 수정하지 않으며 확률·차감·저장 형식에 영향을 주지 않는다.

## 라이브 콘텐츠 확장 경계 (2026-09-23)

`MutationCatalogLogic.OnBeginPlay`는 양쪽에서 실행하며 클라이언트는 `EnsurePublicLoaded`, 서버는 `EnsureLoaded`를 호출한다. 공개 `MutationRotationData`·`MutationDifficultyOptionData`·`MutationRuleData`는 `_DataService`로 원자 검증·로드하고, 던전·조우 표는 서버 전용 repository를 유지한다. 공개 표 누락·중복·필수 옵션/규칙 누락·레벨 공백은 준비 실패이며 일정 fallback 없이 변이 던전이 닫힌다. 서버 입장은 비공개 표까지 준비됐는지 다시 검사한다. 점수·배율·보급/라이벌/회복 효과의 정본은 `master/live_dungeon_catalog.json`과 생성 CSV이며 호스트 회귀는 실제 CSV를 주입한다. 합성 던전·합성 조우 풀은 생성하지 않는다.

던전 추가는 `master/live_dungeon_catalog.json`에 지원된 등급·그래프를 재사용해 행을 넣는다. `master/dungeons.json`은 옛 reference라 생성기가 읽지 않는다. 몬스터와 대표 일반 스킬은 1:1이고 개수 리터럴로 막지 않는다. 일반 고유스킬은 `stageSkillId`가 획득·장착·전승 식별자이고 `behaviorKey`가 전투 분기다. `familyId`는 기존 기술 키이며 각 행은 독립 후보이므로 동일 키의 5차수 완성이 필요하지 않다. 구형 이관은 `SkillCompatibilityCatalogLogic`과 `SkillLegacyPoolData`의 고정 후보만 사용한다. ALIAS는 대상 행이 있어야 하며 순환과 분류 불일치는 거절한다. 저장된 dungeonId를 카탈로그가 모르면 `ConfigureDungeonSession`이 원본 run을 유지한 채 `CONTENT_REFERENCE_UNRESOLVED`를 반환한다. 목록에 없는 비어 있지 않은 스킬 ID는 `CONTENT_REFERENCE_UNRESOLVED`로 로드를 멈추고 앞 대원을 저장하지 않는다. 소모품 사용은 `ItemUseCatalogLogic`이 기존 정책을 가리키고, 숙련의 돌과 같은 MASTERY는 `UseMasteryItem`이 요청한 itemId만 차감한다. 장비 옵션은 `EquipmentOptionContractLogic`이 전투·탐험 소비 계약을 로딩 때 검사한다. `STATUS_DURATION_REDUCTION_RATE`는 전체 상태이상 지속시간 감소이므로 value만 필수이며 status를 요구하지 않는다. `ENVIRONMENT_DAMAGE_RATE`의 theme은 선택값으로, 생략하면 모든 환경에 적용하고 지정하면 알려진 테마인지 검사한다. 진행 중 탐험의 자동→수동 인계는 저장된 시작 버전을 유지하고, 버전이 없으면 `LEGACY_UNKNOWN`이다. 미지원 `patchPolicyId`와 nil이 아닌 비문자열 policy는 배치 버전 유무와 무관하게 `MigrateToCurrent`가 저장 전에 거절한다. 구형 `nodeLayoutVersion` 부재와 빈/`LEGACY_UNKNOWN` 정책의 `layoutRecoveryRequired` 이관은 유지한다. 이 절의 검증은 호스트 회귀이며 Maker 빌드·배포 검증이 아니다.

## 문의 접수 경계 (2026-09-20)

클라이언트 진단은 2시간·500개 묶음의 메모리 버퍼를 사용하고, 동의한 첨부의 모든 보유 묶음을 분할 전송한다. 서버 지급·거래 증거는 `OperatorAccountInspectionLogic`가 기존 영수증/계정 저장본에서 읽어 `SERVER_PERSISTED`로 구분한다. `accountinspect <ProfileCode> [purchaseId]`의 선택 인자는 `PaidCrystalReceiptStorageLogic`를 통해 영구 지급 영수증 한 건만 추가 대조한다. 클라이언트 첨부는 서버 증거로 취급하지 않는다. 상점/우편 지급 요약은 Resources.supportReceipts에 기존 원자 저장과 함께 보관한다. 선택 인자의 ref: 접두사는 요청/업무 식별자 검색이다.

`SupportInquiryUILogic` → `GameRequestBridgeSupportInquiryLogic` → `SupportInquiryApplicationLogic` → `SupportInquiryStorageLogic`가 문의를 처리한다. `SUBMIT/LIST/READ`는 기존 호출자·입력·속도·준비 상태·권한 검증을 유지하는 브리지별 문의 전용 FIFO(활성 1건, 대기 최대 8건·100,000바이트)를 사용한다. 문의 DB/HTTP 대기 중 게임 업무 FIFO나 `RunAccountOperation`을 점유하지 않으며, 게임 요청의 권한·작업 ID·응답 시간 상태를 덮어쓰지 않는다. 문의 예외는 게임 저장을 차단하지 않는다. `SupportDiagnosticLogic`의 현재 접속 메모리 기록은 문의 처리와 게임 기록 수집·이용에 동의한 뒤 전송 시 자동 첨부하며 `SupportInquiryPolicyLogic`가 서버에서도 필드를 제한한다. 발생 시점 문자열과 선택적 `clientCapturedAtUtcMs`는 UI에서 최초 전송 시 동결하고 Policy 검증 후 저장·알림·통합 기록에 전달한다. HTML 시간 필터는 PC에서만 수행한다. 계정 조회는 `OPEN_OPERATIONS_ADMIN` 운영 화면의 계정 표·상세로 넘긴다. 문의 접수 성공 UI는 동결된 제출 분류와 서버 문의 번호로 완료 안내를 준비한다. 제출 요청 상태는 문의함 조회와 분리한다. 전송을 시작할 때 문의 번호·본문과 MSW 네이티브 사용자/프로필 소유권을 고정하며, 화면을 닫아도 같은 계정의 분할 전송은 계속된다. 응답 불명확 시 원 제출/조각 ID·동결 본문을 보존하고 제한된 상태 조회만 수행하며 재제출하지 않는다. 상태·목록 소비자 예외는 원 요청 발행과 정리를 막지 않고, 완료 카드 표시 실패는 확정 receipt를 보존한다.  확정된 간격·일일 한도 거절은 입력을 유지한 채 전송 잠금을 해제한다. 확인된 사용자/프로필 변경 또는 월드 종료 때 개인 전송 상태를 정리한다. 숨겨진 화면의 성공은 현재 화면을 바꾸지 않고 같은 계정의 안전한 `PRODUCT_HOME`에서 완료 카드를 표시한다. 현재 작성 화면이 전환 없이 대기 중인 경우에만 `OPEN_PRODUCT_HOME` 완료 뒤 공통 완료 카드를 표시한다. `NoticePopupLogic`의 공통 큐와 확인 동작을 재사용하며, `NoticeQueuePolicyLogic`는 선택적 title/confirmText를 보존한다. 접수 안내 카드는 기존 팝업 패널과 배타적으로 표시한다. 문의 담당 역할과 개인정보 처리 범위는 `Docs/Operations/Support_Inquiries.md`를 따른다.
`WorkshopUILogic`(UI) → `GameRequestBridgeWorkshopLogic`(BRIDGE) → `WorkshopApplicationLogic`(APPLICATION) → `TacticalGearCatalogLogic`(CATALOG)·`WorkshopPresentationLogic`(PRESENTATION)·`ResourceLedgerSupportLogic`가 제작소를 처리한다(2026-10-22). 제작은 Resources+Inventory 두 도메인을 `PersistenceUnitOfWorkLogic` 하나로 묶어 차감·지급·저장하며, 재시도는 같은 clientActionId의 인벤토리 지급 영수증으로 무변경 응답한다. 읽기 `GetWorkshop`은 저장 도메인을 쓰지 않는다. 화면은 `UIScreenRouteLogic`의 `OPEN_WORKSHOP`·`UIScreenCoordinatorLogic`의 `WORKSHOP` 등록·`UIScreenDismissCatalogLogic`의 M 항목으로 연결된다.
전술장비 사용(2026-10-22)은 `TacticalLoadoutUILogic`(출발·리그 출전 칸, 호스트 `DISPATCH`/`LEAGUE`별 선택)·`TacticalBagUILogic`(탐험 가방 특수 칸)·`TacticalHandUILogic`(전투 손패)이 요청만 보내고, 서버는 `PlayerRunStateComponent.UseTacticalGearInBattle` → `TacticalGearCombatDomainLogic`(라이브·공유 보스 사용, 후퇴 이동권, 기여도 정산)과 `USE_TACTICAL_GEAR` → `TacticalGearRunDomainLogic`(로드아웃·정찰·함정·투영)으로 처리한다. 자동 진행은 `TacticalGearAutoLogic`이 규칙을 만들고, 전투 엔진은 `Combat/Domain/CombatTacticalAutoRuleLogic`으로 `encounter.tacticalAutoRules`만 읽는다(엔진은 탐험 도메인에 의존하지 않음). 라이브 전투 명령은 다음 미계산 틱에 적용되므로 효과량·대상·틱은 모두 서버가 정한다.

문의는 계정당 30초 간격, 한국 시간 자정 기준 하루 10건으로 제한한다. 성공 접수 수와 마지막 접수 시각은 문의 저장소의 계정별 할당량 키에 문의·첨부와 원자 저장하며 재접속에도 유지한다. 중복 재확인은 횟수를 늘리지 않는다. 간격/일일 한도 거절은 원문을 유지하고 입력·동의·발송 잠금을 해제하며 각각 `ui.support.rate_limited`/`ui.support.daily_limited`를 표시한다. 응답 유실은 동일 문의 번호와 동결 원문을 유지한다.

## 전술행동·변이 난이도 경계 (2026-09-18)

변이 설정의 정본은 `MutationDifficultyPolicyLogic`의 v1 DTO다. 클라이언트 입력은 `ValidateConfig`로 알려진 선택지와 타입을 검사하고, 저장 데이터 복구는 `NormalizeConfig`/`NormalizeConfigMap`으로 5개 정규 테마와 독립된 설정만 보존한다. 별칭 충돌 시 정규 테마 키가 우선한다. `RequestSetMutationConfig`는 요청 레이트 카탈로그에 등록된 서버 요청이며, `ManualExplorationApplicationLogic`이 Resources 단일 aggregate의 UoW를 소유한다. 동일 설정은 저장·dataVersion 증가를 생략하고, 저장 실패는 payload/cache까지 이전 상태로 복원한다. 이 응답의 version은 0이고 ActiveRun version을 갱신하지 않는다.

수동·자동 진입은 사전 검사와 실제 변경 직전에 `ResolveEntryConfig`를 호출해 KST 04시 개방 여부와 일반 던전의 변이 설정 주입을 검사한다. 설정이 없는 변이 진입은 해당 테마의 저장 설정, 그마저 없으면 상급 기본 설정을 고정한다. 기존 요청 영수증은 요일이 바뀌어도 중복 출발·에너지 차감 없이 반환한다. 자동 탐험의 legacy directive에는 전략 DTO를 임의로 만들지 않으며, 전략 유무와 무관하게 동일 난이도를 frozen environment에 보존한다.

`BuildEnvironmentMutation`이 수동·자동의 환경 스냅샷을 함께 만든다. 커스텀 공격 배율은 구형 weekly 공격 배율을 활성화하지 않는다. 선택한 몬스터 등급은 풀 ID와 전투의 gradeOrder에 함께 적용하고, 마법 저항은 실제 전투의 `resist`로 전달한다. 드롭 점수 보너스는 실제 가방 생성 경로의 확률에 적용하며 수량을 늘리는 방식으로 대체하지 않는다. 회복 저하는 휴식 노드에만 적용하고, 구형 weekly 저장 런의 회복 계약은 별도로 유지한다.

매복의 회복량과 `TACTICAL_AMBUSH_SENSE_FLAT=10`은 `ExplorationNumericRuleData`가 소유한다. `ApplyAmbush`는 `ambushNodeId`를 기록하고 주변 감지·흔적 정보를 갱신한다. `ExplorationRunQueryLogic:GetBestSense`는 해당 노드에서만 감지 +10을 더하며 대원 원본 스탯은 바꾸지 않는다. 구형 저장의 `ambushBuff=true`도 이동 전까지 감지 자세로 읽으며 전투 공방 보정은 부여하지 않는다. 회복 실패 시 매복을 적용하지 않고, HP 계획 fingerprint는 매복 노드와 현재 위치를 포함한다. 매복은 같은 노드의 전투 후에도 유지되고 이동 시 해제된다. 기습은 기존 일방 감지·공격 선택 판정과 `ambushBonusBp` 경로로만 적용한다. NPC 명령 정규화는 `REMOVE_TRACE`를 과거 이동 목표로 덮어쓰지 않는다. 관련 host 회귀는 `tactical_action_ambush_regression.py`, `mutation_entry_contract_regression.py`, `mutation_gameplay_regression.py`이며, Maker 빌드·엔진 렌더·실서비스 저장 검증과 구분한다.

`SkillCompatibilityCatalogLogic.ReadLegacyPool`은 규칙별 후보·중복 순서·실제 배정 행 수를 함께 관리한다. `sortOrder`가 1부터 그 행 수까지 연속인지 확인한 뒤 반환하며 빈 순서는 전체 로드를 거절한다. 희소 배열의 `#` 값에 기대어 고정 후보를 누락시키지 않는다. 검증 실패 시 이관 후보 캐시는 공개하지 않고 정상 표의 기존 후보·순서·선택 해시와 저장 형식은 유지한다.

## 패시브 효과와 표현의 분리 (2026-09-21)

`MonsterSkillV2PassiveLogic` 및 `UniqueSkillEvolutionCombatLogic`은 실제 효과 적용 후 `CombatManaStateLogic:PushPassiveCue`로 `UNIQUE_EFFECT`를 발행한다(`PlacementCombatManaLogic`은 호환 위임). 같은 시전자·스킬·대상·발동 종류의 같은 틱 신호만 중복 제거하고 이후 틱의 고속 발동은 제한하지 않는다. MP·행동 대기열·효과 계산은 바꾸지 않는다. 상시 능력치의 첫 틱, 실제 회복·보호막, 평타 발동 효과, 저체력 조건 진입에 신호를 보완했다. `HeadlessCombatResultLogic:IsPresentationOnlyCue`는 긴 전투에서 이 신호보다 피해·사망·종료를 우선한다.

`MonsterSkillV2CombatLogic.Initialize`는 `MonsterSkillV2PassiveLogic.InitializePassives`에서 저장된 modifier의 분리 사본을 만들고 `MonsterSkillExecutionPolicyLogic.NormalizePassiveRule`로 실행 규칙을 구성한다. 활성 스킬은 `CombatSkillCatalogLogic.BuildHeadlessEffect`에서 `NormalizeActiveRule`로 컴파일하고, 숙련도 보정 뒤 같은 규칙을 다시 구성한다. 이미 V2인 정의는 기존 중첩 규칙을 그대로 사용해 실행 규칙을 중복 보관하지 않는다. `MonsterSkillCombatLogic`·`MonsterSkillPassiveLogic`은 메서드·상태·수명주기가 없는 Maker 메타데이터 호환용 빈 타입만 남긴다. 운영 전투·공유 보스 합류·검증용 fixture는 V2 소유자를 직접 호출한다. 구형 저장 입력의 호환성은 빈 타입이 아니라 `MonsterSkillExecutionPolicyLogic`의 정규화와 V2의 공통 실행이 책임진다. 저장된 스킬 ID·창고 아이템 키·수량·숙련도·카탈로그 원본·저장 codec은 변경하지 않고 새 이관/저장 요청도 추가하지 않는다. 컴파일한 `executionRule`과 패시브 `rule`은 전투용 사본에만 존재한다.

스킬 코드 정리(2026-10-15): V2 전투 소유자의 공통 연산 중계 메서드를 제거하고 피해·치유·상태·대상 선택은 `CombatSkillPrimitiveLogic`, 거리·사거리는 `CombatSkillRangePolicyLogic`을 직접 사용한다. `CombatSkillCatalogLogic`의 미사용 별도 피해 계산기, 고유스킬 단일 인스턴스 중계, 미사용 경제 조회·표시 함수까지 메서드 34개를 제거했다. 숙련도 창의 미사용 `rowContainer` 바인딩은 스크립트와 생성기에서 함께 제거했으며 UI 엔티티·배치는 유지한다. 각인 옵션은 슬롯별 풀만 캐시하며 주문서 ID 중복 검증은 로드 중 지역 집합으로 유지한다. 로그인·요청·검증 경로 어디에서도 호출하지 않던 궁극 슬롯 자동 재배치 함수 3개를 제거했으며, 기존 저장 필드 `ultimateSlotMigration`의 읽기·재저장과 실제로 사용 중인 스킬 ID·스킬석·파편 이관은 보존한다. 구형 획득 풀·등급 추첨·검증 fixture 진입점과 고유스킬 컨텍스트 전달은 호환·검증·의존성 분리 목적이 있어 유지한다. 검증 범위는 호스트 회귀이며 Maker·게시 환경 검증과 구분한다.

이번 정리의 호스트 검증은 Python 회귀 379건·스킬 스키마 검사 11건을 통과했다. 변경 전 전투 결과 885건과 raw JSON·packed 저장 형식의 스킬 189종 보유·창고·숙련도·미결 선택·처리 이력 재로드를 확인했다. 삭제 메서드의 잔존 호출과 새 순환 의존성은 없다. 실제 운영 DB와 Maker는 실행하지 않았다. 후속 구조 정리에서 미니게임 표현 클래스 4개의 역할 등록을 보완했고, 직접 참조 및 전체 소유자 전달을 포함한 순환 묶음 5개를 해소했다. 타이머 보스 검사 실패는 공개 `visualName`과 공유 리소스의 출처 이름을 같은 값으로 가정한 검사 오류였다. 공개 문구 `시간 정지`, 원본 참조 `라만차 스피어`, RUID와 판정 데이터는 유지하고, 공개 이름 변경이 실제 리소스 바인딩을 바꾸지 않는 회귀로 교정했다. 전체 릴리즈 감사와 Maker·게시 환경 검증 완료를 뜻하지 않는다.

구조 정리(2026-10-15): `ExplorationSettlementServiceLogic.ProcessPendingReplayDeletes`가 리플레이 보관 한도 정리를 직접 소유하고, 보상 단계 지원 로직은 정산 서비스로 돌아가지 않는다. 우편의 `LoadFrozenPayload`·`StageFrozenPayload`는 수신 적용자인 `PersonalMailDeliveryLogic`이 소유하며 운영 발송 로직은 이를 호출한다. 읽기 yield 뒤 작업 사본 생성, 수신자 검증, 영수증·대기열 ACK·저장·알림 순서는 유지한다. `ManualExplorationRequestViewPolicyLogic.FormatAutoRequestError`는 자동 탐험과 관전 화면이 공유하며 기존 번역 키를 그대로 반환한다. 미니게임 부품 조회·세션 캐시는 `ManualExplorationMiniGameMotionLogic.FindPart`에 두고, 자물쇠 `DrawDial`은 Timing에서 판정 설정을 인자로 받는다. 하위 표현기가 Timing을 역참조하지 않는다. `UIScreenStateLogic`은 기존 `ManualRewardUnderlay` 변경 직후 `BGMStateLogic.SetRewardUnderlay`로 값을 전달하고, BGM은 화면 소유자를 조회하지 않는다. 이 전달은 음악을 시작하지 않으며 기존 전환·페이드 시점에서만 재생한다. 저장 키·버전·코덱·업무 ID·DB API 호출 지점과 연출 리소스·좌표·판정·재생 시간은 변경하지 않았다.

후속 검증 범위: 846개 역할 등록과 아키텍처 계약 검사, 순환 0개·상호 참조 0개 검사를 통과했다. Python 회귀 295건과 아카이브 재시도 12개 시나리오가 통과했으며, 변경 전 미니게임 golden과 화면/BGM·자동 탐험·우편·리플레이 보관을 포함한다. UI 최적화 Node 회귀 3건도 통과했다. 부품 캐시는 기존 Timing 종료 시점에 표현 복원을 마친 뒤 `ClearPartCache`로 해제하고, BGM 상태 전달은 화면 상태 발행 전에 완료되는지 검증한다. 직접 DB API 호출 지점은 수정 전후 116개로 동일하다. 기존 전역 검사의 별도 미해결 항목인 역할 방향 2건(`SkillEquipmentApplicationLogic→GrowthApplicationLogic`, `SupportCaseReplayLogic→ExplorationSettlementServiceLogic`)과 저장 호출 목록 110개 대비 현행 116개 차이는 이번 소유권 이동으로 생긴 것이 아니며, 상한을 올려 통과 처리하지 않는다. 전체 `audit_release --code-only`에는 이 외에도 기존 데이터셋·현지화·생성기·길이 예산 등의 실패가 남아 있으므로 전체 릴리즈 통과로 보고하지 않는다. 운영 DB 접근과 Maker 실행은 하지 않았다.

`PlacementCombatEffectsPresenterLogic:PlayPassiveEffect`는 몬스터/진화 카탈로그의 원본 클립을 독립 UI 스프라이트 공간에서 재생한다. `AcquireSkillEffectLayer`는 액티브·패시브가 각각 살아 있는 공간을 확보하도록 하며 0.75초 간격 또는 8쌍 제한으로 실제 신호를 버리지 않는다. 정상 종료 이벤트 또는 8초 복구 제한 뒤 완료된 공간을 재사용한다. `PresentIndependentSkill`은 몸 동작 대기 전에 액티브 이펙트와 기존 impact job을 시작한다. `PASSIVE_START`는 상시 스킬 아이콘을 유지한다. `ReleasePassiveEffects`는 사망·Stop에서 대상에게 재부착된 액티브/패시브 복제 노드까지 파괴한다. 시연도 같은 경로를 사용하되 `PassivePreview`로 발동 조건만 재현한다. 회귀 검사는 `tools/msw/tests/ui/passive_presentation_regression.py`에 있다.

## 전투 상세·스택 표시 경계 (2026-09-29)

내부 갱신 최적화(2026-10-13): `CombatInspectionPresenterLogic.Apply`는 상태와 발동 연출을 즉시 반영하고, `CombatReplayDirectorLogic`이 시작·틱·건너뛰기의 cue 묶음 끝에서 `Flush`한다. `Refresh`는 스탯·스킬·효과 목록·선택·언어·효과 만료가 바뀔 때만 구조를 갱신하며, `RefreshValues`는 HP/MP·쿨타임·툴팁의 남은 시간을 갱신한다. 선택·페이지·hover·END는 즉시 반영하고 정지한 동일 틱에는 반복 렌더를 하지 않는다. 투사체 충돌 뒤 지연 적용되는 결과는 `PlacementCombatPresenterLogic.BuildPresenterContext`의 `ApplyCue` 포트가 같은 프레임에 Flush한다. 기존 이동·타격·피해·시전 카드·스택 투사체의 재생 주기와 지속 시간은 유지한다. 재생 교체/종료는 누적 sequence 인덱스와 미처리 갱신을 해제하고, Flush 뒤에도 재생 세대를 확인한다.

`CombatInspectionProjectionLogic`은 서버 유닛을 공개 스탯·상태·보유 스킬 목록으로 복사한다. 스킬은 ID와 쿨타임 종료 틱(`readyTick`), 실제 사용 시 보정된 총 틱(`durationTicks`)을 복사하며 고유 스킬 상태의 쿨타임도 포함한다. 남은 시간은 매 틱 전송하지 않고 클라이언트 재생 틱에서 계산한다. SPAWN에 시작 snapshot을 싣고 승패 평가 시점에 변경된 유닛만 `INSPECTION`으로 발행한다. HP/MP는 기존 cue를 사용하고 AI/RNG/계정 내부 값은 공개하지 않는다. 이동속도(`v2MoveSpeedBp`)는 실제 이동(`PlacementCombatGridLogic.Approach`)과 같은 실효값, 즉 스탯 보정에서 가장 강한 둔화(`statuses.SLOW`·`evolutionSlowBp`)를 뺀 값으로 투영한다. 투영은 유닛을 바꾸지 않아야 하므로 `CombatStatusLogic.State`를 호출하지 않고 `statuses` 별칭을 읽는다(2026-10-03 플레이테스트 "이동속도 갱신 없음"). `STACK_PROC`는 실제 효과 발동 분기에서 고유 발동 ID와 전후 스택을 기록한다. 두 cue는 연출 예산에 포함하여 DAMAGE/DEATH/END 예약 공간을 보존한다. 판정·난수·시뮬레이션 버전은 변경하지 않는다.

`CombatInspectionPresenterLogic`은 아군 스킬 줄(`HudSkills`, 2026-10-13부터 전투 분석 패널 행 아래), 오른쪽 클릭 선택 상세, 유닛 게이지 아래 상태 아이콘(2026-10-18부터 캐릭터도 머리 위가 아닌 HP/마나 바 아래, 배치는 `CombatVisualPresetLogic.LayoutHud`)과 툴팁, 스킬 시전 카드 연결(`OnSkillCast`)을 소유한다. `PlacementCombatPresenterLogic`의 Begin/Spawn/ApplyCue/OnUpdate/Stop에 연결하며 서버 명령이나 별도 Navigate 화면을 만들지 않는다. 보드 왼쪽 PartySkills 패널은 2026-10-03에 제거했다. 전투 화면에는 2026-10-13부터 좌측 상단 아군 초상화·체력 카드(`PlayerPartyRoot`)를 표시하지 않는다(`PartyStatusHudUILogic.EnterManualReplay`와 `ExpeditionPresentationUILogic.PrepareReplayOwner`가 숨기고, 탐험 지도의 `PresentManual`이 다시 켠다). 아군 캐릭터의 액티브 스킬(패시브 몬스터 스킬·패시브 고유 단계 제외, `IsActiveSkill`) 최대 6개와 실제 쿨타임은 실시간 전투 분석 패널의 각 대원 행 아래 `LiveAnalysis/Panel/Row{n}/Skills/Skill{1..6}`(40px, 가로 한 줄)에 표시한다. 행은 `PartyStatusHudSinkLogic:LiveAnalysisSkillRow(unitId)`로 받으며, 이 포트는 `CombatLiveAnalysisUILogic`이 등록한 클로저로 그 전투의 지역 파티 슬롯(`RegisterMember`) 행을 돌려준다. 분석 행이 없는 아군은 숨긴 HUD 카드도 켜지 않는다. 상대 탐험대 캐릭터의 스킬은 기존대로 `PartyStatusHudUI`의 `RivalPartyRoot/Member{n}/Skills/Skill{1..6}`(42px, 3열·2행)에 표시하고, 유닛→초상화 매핑은 HP·상태 cue와 같은 `PartyStatusHudSinkLogic:MapReplayUnit`(UI 소유자 `MANUAL_REPLAY`일 때만)을 쓴다. 스킬 줄 수에 맞춰 상대 HUD `StatusStrip`을 아래로 내리며, 대원 버프·디버프는 HUD 상태 줄(STATUS/SHIELD cue)로만 표시하고 대원 머리 위에는 아이콘을 만들지 않는다. HUD·분석 패널 스킬 아이콘의 hover 툴팁은 보드 툴팁 대신 HUD의 `BossSkillTooltip`을 써서 카드 아래에 가려지지 않게 한다. 확정된 액티브 시전(`MANA_SKILL`, 몬스터 스킬 `WINDUP`/연속이 아닌 `ATTACK`, `suppressAudio` cue 제외)은 `OnSkillCast`가 표시 정보를 만들어 leaf 프레젠터 `CombatSkillCastFeedPresenterLogic`에 넘긴다. 이 프레젠터는 보드 `Inspection/CastFeedParty`(왼쪽)·`CastFeedEnemy`(오른쪽, 보스·선택 상세가 열리면 그 왼쪽으로 492 이동)의 카드 5장씩을 재사용해 0.22초 측면 진입 → 2.2초까지 56px 상승·알파 감소, 새 카드 진입 시 기존 카드를 92px씩 밀어 올린다. 시간은 실제 프레임 시간이며 일시정지에는 멈추고, 동작 줄이기 설정에서는 이동 없이 페이드만 한다. 같은 시전 키(유닛·스킬·틱)는 한 번만 표시하고 스킵(`ClearSkillCasts`)·전투 정지에서 비운다. 몬스터·상대의 머리 위 효과, 별도 소대 상태 HUD와 스킬 시연은 기존 경로를 유지한다. 원인 skillId가 있는 상태는 스킬 카탈로그 아이콘을 사용하며, 상태 ID만 있는 기록은 STATUS.*.ICON을 사용한다. 아이콘은 Simple·흰색·불투명으로 렌더링하고 버프는 빨간 테두리·상승 화살표, 디버프는 파란 테두리·하락 화살표로 구별한다. 스탯 행은 서버 투영의 현재 값과 전투 시작 대비 부호 있는 변화량(예: `130 (+25)`, `StatDelta`)을 표시하며 이로운 변화는 빨간 수치, 해로운 변화는 파란 수치다. 행의 `Direction` 화살표는 이 월드에서 그려지지 않는 PolygonGUIRenderer라 변화량 문자가 방향 표시를 맡는다. 회복 감소·약화는 증가가 해로운 변화이며, 동일 값·비교 데이터 부재는 기본 글자색과 숨긴 화살표로 복원한다. 정사각 스킬 아이콘은 PreserveSprite.None·LocalPosition=(0,0)으로 원본 모서리 피벗을 무시하고 슬롯 중심의 RectSize를 채운다. PC 좌클릭·모바일 첫 터치는 InputService의 ScreenTouchEvent(TouchId=1)와 배우 UI 사각형 판정으로 대상을 선택하며, 기존 UITouchUp 탭과 KeyDownEvent(Mouse1) 우클릭도 지원한다. 준비 화면과 전투 중 모두 활성화하며 모달·화면 전환·스킬 창·시작 요청 중에는 선택하지 않는다. 별도 보드 버튼으로 0.5/1/2배속을 선택하고 준비 중 선택한 속도는 전투 시작 및 같은 클라이언트 세션의 다음 전투에도 유지한다. 상세 패널은 480×740이며 캐릭터와 몬스터 모두 스탯을 두 열의 행으로 표시한다. 스탯 10개씩, 보유 스킬 6개씩, 효과 12개씩 페이지를 나누고 상대 머리 위 효과 줄은 4개+초과 개수로 제한한다. 오른쪽에는 보스·일반 몬스터·라이벌을 클릭한 뒤에만 선택 상세를 표시하며, 닫으면 숨긴다. 기존 Boss 패널은 자동으로 열거나 복원하지 않는다. 스킬 아이콘의 시계 방향 쿨타임은 재생 틱에 따라 움직여 일시정지·배속을 따른다. 머리 위 슬롯은 36px이며 중첩 숫자는 실제 아이콘 우측 하단의 검은 배지(가로 1/2·세로 1/3, 면적 1/6)에 흰색으로 표시한다. `skill_icon_ui.cjs.fitStackBadge`는 숫자와 배지 사각형을 일치시키고 여백 0·중앙 정렬·BestFit·영역 밖 잘림으로 아이콘을 가리지 않게 한다. 공용 툴팁은 폭 420px, 본문 26px이며 내용에 맞춰 높이를 줄인다. 스택 투사체는 최대 8개, 별도 UI 엔티티로 생성하여 배우 모션과 피해 FIFO를 바꾸지 않는다. 스킵은 INSPECTION·MP를 포함한 최종 상태를 적용하고 발동 연출은 생략한다. 상세 계약·로컬 증거는 `Docs/plan/Combat_Inspection_Status_Plan_20260929.md`에 기록한다.

## 보유 스킬 UI 연결 (2026-09-15)

`SkillLoadoutUILogic` / `SkillLoadoutUI`는 `OPEN_CHARACTER_SKILLS` Navigate 경로로 여는 보유 스킬 창이다. `UIScreenCoordinatorLogic`은 부모 세션을 유지하고 `UITransitionLogic`은 부모 화면 전환 없이 자식 창을 연다. 배치 화면은 `activeRun.run.memberIds[unitIndex]`로 실제 출전 대원을 해석하며, 본부에서는 선택 대원 ID를 사용한다. 진입은 `MANAGEMENT`, `MEMBER_DETAIL`, 배치 준비 중인 `NODE`에서 허용하며, 현재 본부 버튼은 대원 상세 개요 탭의 스킬 영역 하단에 있다. `BuildCharacterSkillEntries`를 재사용해 일반 슬롯 5개와 고유 스킬을 표시한다. 스킬석 변경은 기존 `RequestUseSkillStone` → `SkillEquipmentApplicationLogic.UseSkillStone` → `PersistenceUnitOfWorkLogic` 경로를 사용하며, 재고와 Characters의 예상 버전을 함께 전달한다. 완료 영수증을 먼저 확인하고 새 요청의 Characters 버전 불일치는 소비 전에 거절한다. 고유 슬롯 교체는 `MANAGEMENT`와 `MEMBER_DETAIL`에서만 `RequestEquipUniqueSkill`로 보내며, `NODE`와 출전·시설 작업 잠금은 막는다. 새 저장 키나 무료 일반 슬롯 변경 RPC는 추가하지 않는다. 스냅샷 조회·변경 응답은 `clientActionId`로 현재 창의 요청과 일치할 때만 반영한다. 부모 화면 이탈·전투 준비 종료·세션 종료 시 창을 닫는다.


R011 UI 경로 보완: 대원 상세의 장비 판매 확인은 숨겨진 `EquipmentTab`을 켜지 않고 기존 `NoticePopupLogic`의 공통 확인/취소 창을 사용한다. 대원·장비 선택 변경 또는 화면 세션 종료는 확인 소유권을 무효화한다. `SkillLoadoutUI`는 M 하위창으로 닫기 카탈로그에 등록되며 ESC는 부모의 Back보다 먼저 기존 X 닫기 콜백을 호출한다. 홈 탐험 슬롯 정리는 각 명령 성공 후 최신 `DISPATCH_OVERVIEW`의 상태·버전으로 남은 ACK/포기/정산 단계를 선택하고, 최초 run/job ID만 최대 6단계 내 정리한다. 이미 슬롯이 비면 추가 포기를 보내지 않는다. 연맹 출전은 방문 소유 요청 ID로 응답을 한 번만 수락하며 성공 시 목적을 초기화한 뒤 등록된 `OPEN_PRODUCT_HOME`으로 돌아간다. 실패는 목적과 편성을 유지한다.

R009 실패 경계 보완: 일반 고유스킬 카탈로그는 생성 및 네 번의 승급으로 도달하는 1~5차 각각에 신규 지급 후보가 최소 1개 있는지 확인한 뒤 캐시를 공개한다. 특정 계열의 5차수 완성이나 차수별 고정 개수는 요구하지 않으며 신규 지급 제외 행도 기존 보유 해석용으로 유지한다. 승급 시작은 수령과 같은 다음 차수 계산으로 후보 사용 가능 여부를 확인하고, 비어 있으면 작업 생성·비용 차감 전에 거절한다. 현재 정상 CSV는 변경하지 않는다. 계정 로드의 저장 접근 전 readiness 검사에서 발생한 예외는 기존 CATALOG_NOT_READY 제한·지터 재시도를 사용하여 IsLoading을 해제한다. 저장 결과가 불확실한 BOOTSTRAP_EXCEPTION의 UnsafeSession 정책과 성공 hydrate 이후 RequestReady 활성화 순서는 바꾸지 않는다.

## 개발용 UI 둘러보기 경계

`UITourUILogic`은 Maker 전용 클라이언트 도구다. `UIScreenRouteLogic`의 OPEN_UI_TOUR와 `UIScreenRegistryLogic`의 UI_TOUR 수명주기로 진입/정리하며 이전·다음 버튼의 이벤트를 소유한다. 본부 진입 버튼은 HeadquartersLifecycleSupportLogic, 다섯 항목의 메뉴 연결과 Maker Play·비배포 조건은 ShowcaseMenuUILogic이 소유한다. 시연은 OPERATOR_ADMIN_ENABLED와 독립적으로 열리며, 운영 관리 화면에는 기존 운영 권한 검사를 유지한다. 실제 화면 루트의 자식을 비대화형 PreviewHost로 복제하고, 생성된 `UITourCatalogLogic`의 원본 활성 상태·입력 제거 목록·조건부 패널 경로를 적용한다. 실제 뷰의 Open·서버 요청·게임 데이터 저장은 호출하지 않는다. 그룹을 처음 복제할 때 `Show`가 끝나지 않아 `Busy`가 남는 경우가 있어, 20초가 지난 잠금은 `TOUR_STALE_BUSY` 경고와 함께 미리보기를 비우고 다시 그린다. 치료소 화면의 FacilityPanel·JobPanel 페이지에서는 기본 착지 패널인 Clinic을 숨겨 실제 화면처럼 보여 준다. 목록 생성과 누락 검사는 `tools/msw/builders/generate_ui_tour.cjs`, 구조·원본 보존·순환 검사는 `tools/msw/tests/ui/ui_tour*`, Maker 입력은 `tools/msw/fixtures/ui_tour_client.lua`가 담당한다.

동적 UI의 경로가 정적 노드 목록과 달라도 `ScriptTypes`의 프로젝트 Component 타입 목록과 `GetChildComponentsByTypeName`으로 스크립트를 제거한다. 예시 자식 텍스트 준비와 셀 복제는 두 번의 순회로 분리한다. `LoadGroup`은 구성이 끝난 뒤에만 GroupKey를 확정하고 실패 시 부분 복제와 캐시를 정리한다. 새 Component 추가 시에도 UI 둘러보기 생성기와 카탈로그 최신성 검사를 실행한다. Maker 전용 `ShowcaseMenuUI`는 미리보기 대상에서 제외하며, 일반 UI 변경 후에도 카탈로그를 재생성해 기존 노드·입력 제거 목록을 맞춘다. `SHOWCASE_MENU`의 BGM은 `HOME` 상태를 사용한다.

`listHosts`는 가상화 목록·리사이클러·템플릿 부모를 기록한다. 해당 호스트의 정적 카탈로그에 없는 직접 자식은 복제본에서 제거하여 기존 라이브 셀과 예시 셀이 중첩되지 않게 한다. 목록 밖의 아바타 내부 자식은 제거하지 않는다. `entryDefaults`는 중간 컨테이너의 대표 하위 창을 지정하며 예시 셀 복제 실패는 전체 그룹 캐시를 무효화한다.

`PrepareVisit`은 실제 presenter의 표시 조합도 적용한다. 교관 갤러리에서는 대원 목록·요약·필터·정렬을, 빈 대원 목록에서는 카드·선택 요약을 숨긴다. 스카우트·영입 연출에서는 Clinic을 숨기고 ScoutFocusPanel을 표시한다. 다음 방문은 authored 활성 상태를 복원하므로 이 숨김 상태가 남지 않는다. `BGMStateLogic.StateByScreen.UI_TOUR`는 HOME을 사용한다.

`IndexTree`는 예시 셀 복제 전에 정적 자식의 authored Enable을 복원하되 복제 루트는 비활성으로 유지한다. `sampleRows`는 본부 리그의 6개 열 템플릿에 원본 좌표·피벗·54픽셀 행 간격과 예시 문구를 기록한다. `PopulateExamples`는 이 열들을 같은 행으로 배치하고 순위에는 행 번호를 표시한다. Maker 픽스처는 실행 컨텍스트 안에서 4개 상태씩 검사하며 새 복제 트리마다 입력·스크립트 제거를 확인한다. 마지막에 이전·다음 순환을 검사하고 완료 로그를 남긴다.

## 개발용 배경 시연 (2026-10-05)

`BackgroundShowcaseUILogic`은 홈의 `BackgroundShowcaseButton` → `Navigate("OPEN_BACKGROUND_SHOWCASE")` → `BACKGROUND_SHOWCASE`로 진입한다. Maker Play이면서 비배포 환경에서만 허용한다. 독립 `BackgroundShowcaseUI`에서 배경 5종과 광맥·이벤트를 선택하며, 공용 `ManualExplorationMapPresenterLogic:ApplyActivityLandscape`와 빌더의 `addLandscapeStages`를 사용한다. 광맥 3개 또는 이벤트 예시 이미지만 표시하고 실제 탐험 상태·저장·보상에는 접근하지 않는다. 화면 이탈은 등록된 `ResetSession`으로 정리하며 다시 열면 숲·광맥으로 초기화한다. BGM은 HOME 상태를 따른다. 재생성: `node tools/msw/builders/build_background_showcase.cjs`.

## 개발용 스킬 시연 경계 (2026-09-16)

스킬 상태의 초기화·쓰기·만료는 `CombatStatusLogic`이 소유한다. 순수 `CombatStatusSemanticsLogic`이 단일 `ChannelFields`와 읽기 전용 `Peek`를 소유하며, `CombatStatusLogic.Peek`는 기존 호출 호환용 위임을 유지한다. `CombatInspectionProjectionLogic`은 `CombatStatusSemanticsLogic.Peek`로 상태·보너스·ARM·MARK를 직접 조회하므로 빈/sparse 스냅샷을 초기화하거나 별칭을 다시 연결하지 않는다. 방어력 강탈과 구형 MP 스킬의 메타데이터 쓰기도 공통 `Bucket`의 실제 행을 사용한다. 저장 키·기존 행·소유자·만료 및 보상 영수증은 이 구조 정리 때문에 변경하지 않는다. `State`는 JSON에서 빈 `channels` 또는 `owned`만 생략된 구형/정산 사본을 읽을 때 해당 컨테이너만 보충하며, 기존 효과·별칭·소유 행·`instanceSequence`는 보존한다. `HeadlessCombatActionLogic.StepUnitsAdvanceUnit`도 생략된 빈 `cooldownUntil`만 스킬 선택·선딜 실행 전에 보충하며 기존 쿨타임 종료 틱은 덮어쓰지 않는다.

지속 장판의 스탯 적용은 `MonsterSkillV2SpatialLogic.AreaTick`이 별도 상태 적용 컨텍스트에 장판 만료 틱을 전달하고, `CombatSkillPrimitiveLogic.Stat`이 같은 장판·증감분·만료 시각의 기존 행을 재사용한다. 매 틱 동일 상태를 교체하거나 `STATUS_ADD`를 반복 게시하지 않는다. 이탈은 그 장판의 증감분만 복원하고 `STATUS_EXPIRE`로 표시도 종료하며 재진입·해제 이후 다음 장판 틱에는 다시 적용한다. 장판 자체의 피해·아군 쿨다운 처리·표적 범위·배속은 유지하며 다른 상태와 기존 진행 전투의 행을 삭제하지 않는다. 회귀는 `monster_skill_v2_effect_regression.py`의 장판 상태 동일성·cue 수·이탈·재진입·해제·만료 검사다.

2026-10-05 현재 소스: `MonsterSkillCatalogLogic`은 `MonsterSkillData` 189행을 서버 정의와 클라이언트 시연에 제공한다. `GetMonsterIds`는 bossSkillOrder가 있는 히든 5종·차원 4종에 신규 5개만 반환하며 `DungeonCombatCatalogLogic:BuildCanonicalMonsterSkills`가 전투 목록을 구성한다. 2026-10-03부터 이 5개는 일반~궁극 등급별 1개(bossSkillOrder N = 등급 N)이고, 히든·차원 조우는 `BossSkillLoadoutPolicyLogic.ApplyToEncounter`가 `ResolveTierSkills`로 던전 등급 상한 3/4/4/5까지의 스킬만 슬롯 순서로 `bossSkillIds`에 넣어 `HeadlessCombatUnitTargetLogic.BuildBossTierLoadout`이 사용한다. 신규 일반 보스는 대표 스킬과 런별 추가 스킬을 공통 실행 경로로 사용하며, 추가 스킬은 HP 50% 이하부터 활성화한다. 최상급의 두 스킬은 모두 전설이다. 대표 144개 중 호환 62개는 신규 획득에서 제외하고 이전 히든 25개 ID는 previousSkillId 별칭으로 해석한다. `PlayerInventorySupportLogic`은 구형 스킬북을 소비해 동일 canonical 스킬을 학습시킨다. 수동 탐험 재개 시 구형 히든 ID만 새 풀로 옮기고 HP·상태는 보존한다. 보스는 `PlacementCombatManaLogic`과 `HeadlessCombatActionLogic`의 커서로 준비된 스킬을 순환한다. 2026-09-29 당시 로컬 회귀는 96개였다. 현재 20개 던전의 구성·스킬 로드와 9보스의 소유·사용 상한을 Maker 서버에서 확인했다. 상세: [보스 확장](plan/Boss_Skill_Expansion_20260929.md).

목표 경계: 몬스터 대표 스킬 참조 → 공통 skillId/효과 실행 → 처치 보상의 같은 스킬북 → 대원 습득·장착 → 동일 실행 경로로 연결한다. 신규 던전 몬스터 전투는 `bookSkillId`로 이 경로를 사용하며, 이전에 저장된 run은 원래 패턴을 유지한다. 몬스터/플레이어의 스탯·AI 선택과 표현 앵커는 분리하되 핵심 효과를 별도 버전으로 복제하지 않는다. 상태 기반 연계와 후속 스킬 선택 조건은 서버 전투가 판정한다. 시연은 몬스터/플레이어/연계 비교를 제공하되 실제 보유·저장은 변경하지 않는다. 조건 연계 통합·별도 전투 명세·실계정 Maker 검증은 [수정 기획 §8](plan/Monster_Drop_Skills_and_Synergies_Proposal.md)의 필수 미완료 작업이다.

`SkillShowcaseUILogic`은 Maker 전용 아트 시뮬레이터입니다. 기존 고유·몬스터 스킬 목록을 유지하고, 장착 무기와 공격속도, 중앙 캐릭터 주위의 최대 6마리 개별 몬스터 배치, 정지/공격 모드를 제공합니다. `SkillShowcaseArtEditorLogic`은 검색 가능한 선택기·입력 검증·초안·저장 요청 세대를 소유하며 `SkillShowcaseSceneLogic`은 시연 액터와 전투 표현의 수명을 소유합니다. 전투 판정·장비 보유·보상 데이터는 수정하지 않습니다.

`CombatVisualPresetData`는 출시되는 시각 보정 정본입니다. 몬스터 몸체 프리셋의 선택 필드 `playRate`는 원본 애니메이션 대비 0.1~5 범위의 기준 배율이며, 아트 보정의 선택 몬스터 항목에서 입력하거나 ±0.05로 조절합니다. 시연 프레임도 던전과 같은 `ApplyMotionPlaybackRate`를 호출하므로 대기·공격을 같은 기준으로 미리 볼 수 있습니다. 구형 5필드 프리셋은 1배속으로 읽고, 구형 편집기가 필드 없이 기존 행을 다시 저장하면 이미 저장된 배율은 유지합니다. 공격 주기·스킬 효과 속도·유저 저장 스키마는 변경하지 않습니다. 몸체, HP, 상태 아이콘, 피해 숫자, 스킬 문구, 시전·적중·투사체·장판을 캐릭터/몬스터/무기/스킬/공용 리소스 단위로 저장합니다. `CombatVisualPresetLogic`의 좌표·크기 계산을 던전과 시연에서 공유합니다. 편집 초안은 Maker 시연 안에서만 보이고, 저장 확인 후 프로젝트 값이 됩니다. `SkillShowcasePresetBridgeLogic`은 Maker에서만 고정된 루프백 저장 도구를 호출하며 파일 버전 충돌·원자 저장 실패를 UI에 알립니다. 저장값은 Workspace Refresh 후 출시되며 출시 게임은 CSV를 직접 읽습니다. 사용법과 검증 절차는 [아트 시뮬레이터](Operations/Art_Simulator.md)에 있습니다.

전투 준비 화면은 리플레이 프레임 갱신이 없으므로 `PlacementCombatPresenterLogic.PreparePlacement`가 몬스터 생성 후 `ApplyMotionPlaybackRate(record, 1, 1)`로 저장된 대기 배속을 한 번 적용한다. 이전 전투의 속도·일시정지 상태를 준비 화면에 가져오지 않으며 캐릭터 배속은 변경하지 않는다. 전투 시작 뒤에는 기존 프레임 갱신 경로가 계속 배속·히트스톱을 소유한다.

프리셋의 스칼라 복사 규칙은 `CombatVisualPresetCatalogLogic.CopyPreset`·`CopyPresetMap`이 소유하며 조회·초안·저장 페이로드에서 공유한다. 구형 행의 선택 필드 부재를 보존하고 편집 사본이 저장값을 직접 변경하지 않게 한다. 로컬 `preset-store.cjs`는 한 번 읽은 파일 바이트에서 보정값과 revision을 함께 만든다. 중복 키·예상 밖 열·행이 없는 파일은 정상 초기값으로 취급하거나 다시 저장하지 않고 오류로 반환한다. 실제 카탈로그 검사는 현재 조정값의 보존을 확인하고, 저장 회귀 입력은 임시 프로젝트에 고정하여 정상적인 배속 조정 때문에 테스트가 실패하지 않게 한다.

`PlacementCombatPresenterLogic:ShowCue`는 최초 호출에도 `Timers`를 확보한다. 문구 숨김 콜백은 전투 Generation, 타이머 ID, 유닛 record가 모두 동일할 때만 실행하여 재시전·전투 교체 후 새 문구에 영향을 주지 않는다. `UpdateSkillEffectLifetime`은 캐릭터 동작과 독립적으로 이펙트 수명을 관리하며 정상 네이티브 종료 시 감시를 해제하고 이벤트 누락 시 8초에 정리한다. 회귀 검사는 `tools/msw/tests/ui/combat_effect_lifetime_regression.py`의 실제 mLua 메서드 검사 7개로 수행한다.

보드 투사체·타격·장판의 객체 수명은 `PlacementCombatEffectsPresenterLogic.CreateImpactEffect` / `ReleaseImpactEffect` / `ClearImpactEffects`가 공유한다. 동시 재생은 생략하지 않고 완료된 유휴 스프라이트만 최대 32개 재사용한다. 회전·좌표·크기·색·반전·배속·프레임 범위를 매 대여 때 복원하며, 완료 콜백은 대여 토큰으로 이전 재생과 구분한다. 반환 시 이전 impact job의 객체 참조도 해제하고 종료·전투 교체 시 활성/유휴 객체와 구독을 모두 파괴한다. 완료된 일반 스킬 impact job도 기본 공격처럼 1초 뒤 목록에서 제거한다. 배우 부착 액티브/패시브는 기존 별도 풀을 유지하되 `ObserveSkillEffect`가 재시전 토큰과 전투 Generation으로 늦은 완료를 거절한다. 호스트 회귀 `combat_impact_pool_regression.py`는 재사용·동시 재생·변형 복원·일시정지·종료·지연 콜백·전투 교체를 검사한다. 실제 렌더링·FPS·리소스 로드는 Maker에서 검증하지 않았다. 서버 효과·저장 형식·DB 호출은 변경하지 않는다.

## 현재 적용: 일반 고유스킬 획득 (2026-09-30)

일반 캐릭터는 계통 없이 일반 고유스킬 1차를 생성 시 동일 가중치로 얻고, 네 번의 승급 완료마다 해당 차수(2~5차) 후보에서 하나를 독립 추첨하여 획득 목록에 추가합니다. 기존 10개 묶음의 50종은 차수별 후보이며 앞으로 특정 차수에 스킬을 추가할 수 있습니다. 획득 내역은 `uniqueSkillsByStage.stage1`~`stage5`에 정확한 `stageSkillId`로 저장합니다. `uniqueSkillId`는 최초 1차 ID의 호환 필드, `uniqueSkillLevel`은 최고 획득 차수, `equippedUniqueSkillId`는 현재 장착 ID입니다. 고유 슬롯에는 실제 보유한 스킬 중 1개를 장착하고 승급 시 이전 선택을 유지합니다. 기존 계통에서 이미 얻은 스킬은 한 번 이관하여 보존하며 이후 승급부터 독립 추첨합니다. 저장·재접속·거래 이전·승급 수령 재시도에서 획득 목록을 다시 추첨하지 않습니다. 알 수 없는 ID·잘못된 차수·불연속 내역은 검증에서 거절합니다. `UniqueSkillEvolutionData.csv`와 기존 코드 이름은 호환을 위해 유지합니다. `familyId`는 기존 ID·효과 자료의 기술 키이며 일반 캐릭터의 계통이 아닙니다. 획득·장착·전승의 영구 식별자는 `stageSkillId`, 전투 분기는 `behaviorKey`입니다. 로더는 각 행을 검사하며 동일 기술 키에 1~5차가 모두 있어야 한다는 조건은 없습니다. `generationEnabled`는 행별 신규 후보만 제어하고 기존 보유 정의는 유지합니다. 신규 후보가 비어 있으면 해당 승급 완료를 거절하고 저장하지 않습니다. 계통 고유스킬은 향후 영웅 캐릭터 전용 명칭으로, 영웅별 1~5차 스킬이 모두 정해지는 별도 기획입니다. 현재 일반 캐릭터는 영웅이 아니며 영웅 생성 기능은 이번 구현 범위가 아닙니다.

일반 슬롯 신규 스킬은 몬스터의 현행 189종 중 획득 활성 행을 사용하며, 옛 75종을 보유한 데이터도 현행 스킬로 교체합니다. 레벨업에서 무작위 몬스터 스킬을 배우는 기능은 제거했습니다(2026-10-13). 신규 레벨업은 배정된 교관의 전승 판정에 성공할 때만 기존 스킬 습득·장착·교체·거절 UI를 엽니다. 몬스터 처치 스킬석과 교관 전승, 생성·승급의 고유스킬 획득은 유지합니다. 궁극은 `ULTIMATE` 등급으로만 정하며 액티브·패시브와 관계없이 5번 슬롯에만 장착하고 전승에서 제외합니다. 일반~전설 등급은 1~4번 슬롯에서 액티브·패시브 슬롯 규칙을 따르며, 5번 슬롯은 궁극·추가 보유 고유스킬·전승 스킬·일반~전설 액티브/패시브를 모두 받는 공용 슬롯입니다. 교관은 1~4등급 몬스터 스킬과 고유스킬을 전수할 수 있고, 고유 전승의 ID·레벨·출처는 보존합니다. 이미 배운 스킬과 업데이트 전에 확정된 미결 선택권은 유지합니다. 획득 경로와 호환 범위는 부록 12 §1.5를 따릅니다.


이 문서는 기능을 추가하거나 기존 코드를 고칠 때 지켜야 할 클래스 책임, 의존성 방향, 저장 경계와 데이터 소유권을 설명합니다. 에셋·스킬·던전 콘텐츠 편집 절차는 [Asset_Management_Guide.md](Asset_Management_Guide.md)를 함께 봅니다.

## 1. 한 방향으로만 흐르는 구조

프로젝트는 상위 흐름이 하위 역할을 호출하는 단방향 구조를 사용합니다.

```text
UI / GameRequestBridge
        |
        v
Application Service ---------------> Snapshot Projector / Presentation DTO
        |
        +-----------> Domain / Policy / Rules
        |                    |
        |                    v
        |                 Catalog
        |
        +-----------> PersistenceUnitOfWork
        |                    |
        |                    v
        |              Aggregate Components
        |
        +-----------> Storage Port -> MSW DataStorageService

Catalog / Repository -> UserDataSet(_DataService)
```

화살표 반대 방향의 참조는 금지합니다. Domain은 Application·UI·Storage를 모르고, Catalog는 소비자를 모르며, Storage는 저장하는 상태의 업무 의미를 모릅니다. 두 Application Service가 서로 호출하지도 않습니다. 여러 업무를 묶어야 하면 상위 요청 경계에서 각각의 Domain helper를 조합하거나 전용 Application Service 하나가 전체 유스케이스를 소유합니다.

MSW의 `extends Logic`/`extends Component`는 엔진 생명주기 계약입니다. 업무 클래스 사이의 재사용은 상속보다 작은 서비스와 명시적 DTO 조합을 사용합니다.

## 2. 역할별 책임

| 역할과 접미사 | 해야 하는 일 | 하면 안 되는 일 | 대표 예시 |
|---|---|---|---|
| `*UILogic` | 입력, 화면 상태, DTO 렌더링, Bridge 요청 | `_DataService`, 저장, 재화·보상 판정 | `ExpeditionMaintenanceUILogic` |
| `*BridgeComponent` | Client 요청을 Server 유스케이스에 전달하고 결과 DTO 동기화 | 업무 규칙 복제, Client 값 신뢰 | `GameRequestBridgeComponent` |
| `*ApplicationLogic` | 권한·load gate·유스케이스 순서, UoW, saga와 보상 경계 | 다른 Application 호출, 직접 `Save*`/`MarkDomainDirty` | `GrowthApplicationLogic` |
| `*DomainLogic` 또는 도메인 서비스 | 디코딩된 aggregate의 순수 판정·변경 | Entity 조회, UI, Application, Storage, 직접 저장 | `CharacterMetaDomainLogic` |
| `*PolicyLogic`/`*RulesLogic` | 교체 가능한 판정 전략과 계산식 | 저장·RPC·화면 제어 | `PersonalityPolicyLogic` |
| `*CatalogLogic` | 정적 UserDataSet 원자 로드, 스키마·FK·범위 검증, 방어적 조회 | UI나 Application 호출, mutable 원본 노출 | `SkillDefinitionCatalogLogic` |
| `*RepositoryLogic` | 여러 정적 정의를 조회하기 좋은 형태로 투영 | 플레이어 상태 변경 | `CombatDefinitionRepositoryLogic` |
| `*RegistryLogic` | 안정 key와 descriptor의 정렬·검증 | 실제 도메인 mutation | `PersistenceDomainRegistryLogic` |
| `*StorageLogic` | raw payload load, CAS, opaque token, 직렬화 | Domain 생성·정규화·명령 실행 | `TransferMarketStorageLogic` |
| `*DataComponent` | 한 플레이어 aggregate와 migration/validation | 화면·전역 업무 오케스트레이션 | `CharacterDataComponent` |
| `*ProjectorLogic`/Presenter | 내부 상태에서 최소 공개 DTO 생성 | 권위 상태 변경 | `PlayerClientSnapshotProjectorLogic` |
| 호환 Facade | 기존 공개 메서드를 새 Domain/Application으로 위임 | 새 규칙·새 저장 경계 축적 | `CharacterMetaLogic` |

정비 캐릭터 스탯은 `PlayerClientSnapshotProjectorLogic.SupportProjectCharacterRoster`가 `combatDetails[characterId].practicalStats/derivedStats`로 공개한다. 기존 `BuildCombatantSnapshot` 결과에 `HeadlessCombatUnitTargetLogic.BuildPartyUnitDerivedCombatStats`를 적용하므로 UI가 전투 계산식을 복제하지 않는다. `combatDetails.radarScaleMax`는 같은 응답의 대원들에게 적용하는 공통 눈금이다. `ExpeditionMaintenanceRosterPolicyLogic.BuildMainView`가 선택 대원의 값을 전달하고 `ExpeditionMaintenancePresenterLogic.ApplyCharacterProfile`은 클라이언트의 육각형 꼭짓점·숫자·아이콘 행을 갱신한다. 저장 데이터나 전투 규칙은 변경하지 않는다.

`PlayerClientSnapshotProjectorLogic.BuildJson`과 `BuildScreenDataJson(RESOURCE_HUD)`의 현재 에너지는 `PlayerResourceComponent.CreateWorkingCopy`에 기존 `PlayerResourceSupportLogic.SupportRefreshEnergy` 계산을 적용하여 투영한다. 조회가 aggregate의 payload나 dirty 세대를 변경하지 않는다. 실제 업무 명령의 재화 갱신·저장 경계는 그대로 유지하며, 조회 응답을 맞추려고 별도 저장을 추가하지 않는다.

### Support 분리 원칙

자동 탐험의 `AutoExplorationSimulationLogic.ResolveAutoStop`은 현재 run의 파티를 다시 조회한다. 노드가 `USER_CHOICE`를 반환한 직후 탈진/환경 처리로 파티가 종료되었다면 추가 탈출 명령을 보내지 않으며, 해당 단계의 기존 cargo 반영은 유지한다. 조우 후 도착 결과도 이 경계에서 먼저 처리한 뒤 실패 여부를 판정한다. 정상 장애물 판정 결과인 `OBSTACLE_FAILED`는 재도전 횟수를 기록하고 진행하며, HP·약탈·복구 등 실제 오류는 그대로 실패로 반환한다. 미확인 전투 선택은 live·simulation 진입점 모두 `ExplorationCheckpointCodecLogic.PendingBattle` 한 구현을 사용한다. 저장된 전투 행과 ACK 순서는 유지한다.

요정과의 만남(evt_fairy_ring)은 개인 최고 지능과 기존 NORMAL 확률 곡선으로 대화를 판정한다. EventEffectData의 TIMED_COMBAT_STATUS가 소대에 TEMP_DAMAGE_DONE +1200/-1200bp를 50 던전 틱 부여하며, 물리·마법 피해 계수에 적용하고 기존 만료·저장·전투 진입 고정 규칙을 따른다. ManualExplorationActivityPresenterLogic이 성공·실패·지나가기 문구를 구분하고 LocaleAdventureData를 사용한다. 이전 보급·흔적·자원·기동력 보상은 제거했다.

이벤트 장비는 ManualProgressionCargoSupportLogic.AppendPendingEventEquipment에서 봉인된 상자 2회와 태엽 금고의 3회 중 최고 Lv 1개를 독립 처리한다. ResolveEventEquipmentGrade가 변이 던전의 선택한 monsterTier를 등급으로 정규화하여 일반 던전과 같은 SettlementProgressionGradeData 레벨 범위·테마 가중치를 적용한다. 수동·자동·구형 정산이 같은 helper를 사용하며 기존 보류 보상·재시도 난수와 저장 경계는 유지한다.

가방의 8개 자원 어휘와 기본 순서는 `ManualProgressionCargoSupportLogic.GetOrderedResourceIds`가 소유한다. 이 읽기 전용 getter는 서버 cargo 처리와 클라이언트 결산 검증 양쪽에서 로컬 실행되므로 `ServerOnly`로 제한하지 않는다. `ManualRewardSummaryDomainLogic`의 같은 이름 공개 getter는 이 목록을 위임받으며 호출자마다 새 테이블을 반환한다. 가방 정렬·비상 탈출 필터가 상위 보상 요약 로직을 역참조하지 않는다. 기존 자원 ID·순서·사용자 cargoOrder·수량 및 정산 계약은 유지한다.

`RecycleScrollView`·`ScrollBar`의 역할과 `ScrollLogic`의 실효 지원 계약은 UISHELL이다. 이 세 소유자는 클라이언트 목록 렌더링·스크롤/드래그 좌표만 담당하며 권위 있는 게임 상태·저장 업무를 소유하지 않는다. 일반 PRESENTATION→COMPONENT 허용표나 위젯 구현을 이 분류 때문에 바꾸지 않는다.

공용 위젯의 셀 갱신은 실제 생성한 `ScrollItem`을 `RecycleScrollView.UpdateCell`에 전달하고, 페이지 클릭은 `UICenteredPagination`이 각 `UIPaginationItem`에 `SetClickHandler(index, 콜백)`으로 꽂은 콜백이 페이지 번호를 `UIPagination.OnPaginationItemClick(pageNumber)`에 전달한다. 항목은 부모 타입을 모른다(2026-09-27 순환 해소). 중첩 대화상자도 같은 방식이다. 각인 계승 창(`EngravingInheritanceUILogic`)은 소유 화면 `MagicEngravingUILogic`이 `Install(itemsProvider, openHandler, submitHandler)`로 꽂은 콜백으로만 인벤토리를 읽고 요청을 맡기며, 소유 화면의 이름·속성을 참조하지 않는다. 드롭다운 기본 텍스트 갱신은 레거시/현행 텍스트 렌더러를 모두 받으므로 두 네이티브 타입의 공통 기반 `Component`를 사용한다. 기존 콜백과 페이지/셀 인덱스 의미는 유지한다.

`*SupportLogic`으로 파일을 나누거나 `sessionKey` 뒤에 전체 view를 등록하는 것만으로는 캡슐화가 되지 않는다. 새 분리는 소유 상태와 정리 책임을 함께 옮기고, 호출자에게는 필요한 DTO·선택 결과·완료 콜백만 전달한다. 기존 전체 view 계약은 아직 남아 있으며 결합 감사 대상이다. 한 줄 pass-through를 늘려 줄 예산을 맞추지 않는다.

### 공용 UI 프레젠테이션 계층

런타임 앵커 변경은 `AlignmentOption`과 `AnchorsMin/AnchorsMax`를 함께 설정한 뒤 Pivot·anchoredPosition·RectSize를 적용한다. `UIViewportLayoutLogic`·`UILargeScreenLayoutLogic`의 헤더/닫기/창 배치, `UIPopupDimLayoutLogic`의 Dim, `UITourUILogic`의 복제 행이 이 계약을 따른다. enum 값만 Center로 바뀌어도 실제 앵커가 TopLeft에 남는 Maker 재현을 확인했다. `PartyStatusHudUILogic.ApplyExplorationLayout`은 이동력 칩·카드의 원래 앵커 벡터도 저장하고 탐험/리플레이 전환에서 복원한다.

본부 최초 배치 확정은 `UILargeScreenLayoutLogic.FreezeInProgress`로 중복 진입을 막는다. 확정 본체는 pcall 안에서 실행하고 실패해도 플래그를 해제한다(2026-10-15). 프리웜의 네이티브 글자 폭 측정이 확정 뒤 재개되면 `CenterHomeNavigation`이 `LayoutFrozen`을 다시 확인하여 늦은 좌표 쓰기를 버린다. 일반 배치도 확정 진행 중에는 시작하지 않으며 진행 중이던 작업은 재개 후 본부 확정 상태를 확인한다. 저장·계정 잠금과 무관한 클라이언트 표시 순서 제어다.

본부의 설정 버튼·개발 상태 문구 좌표는 `UILargeScreenLayoutLogic.PrepareHomeChrome`이 확정하고, `HeadquartersSettingsSupportLogic.LayoutChrome`은 가시성만 제어한다. 최초 배치 고정 뒤 화면 복귀에서 좌표를 다시 쓰지 않는다. `CenterHomeNavigation`은 `GetLocalizedText()`로 실제 표시 문구의 폭을 측정하여 하단 아이콘을 배치한다. 네이티브 번역 키 문자열의 길이는 배치에 사용하지 않는다.

배치 준비 순서: `UILargeScreenLayoutLogic.PrepareViewport`가 최초 로딩 중 숨겨진 L 화면의 본문과 제목까지 미리 배치한다. 화면 공개 전 FreezeSessionLayout이 최초 기기 수치를 확정하고 이후 화면별 geometry polling을 멈춘다. 확정 뒤 기기 수치가 바뀌어 안정되면 WatchViewport가 한 번 재확정한다. 실제 화면 진입은 `UITransitionLogic`이 라우트 실행 직후 `PrepareCurrentLayout`을 호출해 창 배율 → 콘텐츠 폭 → 헤더 순서로 계산한 후 페이드를 시작한다. 같은 루트의 탭 전환·즉시 진입도 준비를 거친다. 정비·외모 데이터 렌더 및 창고 배치 완료 시에는 같은 호출로 외부 초기화가 바꾼 값을 해당 처리 안에서 보정한다. 프레임마다 전체 콘텐츠를 재배치하지 않는다.

`SlicedButtonPresentationLogic`은 사각 블루 버튼 4종의 9분할 표시만 소유한다. 런타임 탭 스킨 교체는 `SkinRuid(entity, assetKey)`로 짧은 표면에 안전 축소본 키를 돌려준다. 최초 로딩의 화면 공개 직전에 UILargeScreenLayoutLogic.FreezeSessionLayout이 배치를 확정한다. UIViewportLayoutLogic.GetSafeSize는 PC에서 실제 화면 양 끝을 ScreenToLocalUIPosition으로 변환한 전체 UI 영역을, 모바일에서만 엔진 안전 영역을 반환한다. 물리 픽셀 크기를 UI 단위로 사용하지 않는다. 본부·L 화면·본문 폭·로딩 하단은 이 공통 영역을 사용하므로 PC에서는 안전 영역에 따른 추가 전체 축소를 하지 않는다. LayoutFrozen과 FixedMetrics는 최초 전체 화면(PC)/안전 영역(모바일) 수치로 확정되며 이후 화면별 해상도/geometry polling은 하지 않는다. 2026-10-09부터 UILargeScreenLayoutLogic.WatchViewport가 0.25초마다 실제 기기 수치(UIViewportLayoutLogic.MeasureViewport)만 재고, 새 값이 0.5초 이상 유지되고 화면 전환이 없을 때 한 번 UIViewportLayoutLogic.CommitViewport로 다시 확정한다(창 모드·전체 화면 전환, 폴더블, 분할 화면). 재확정은 본부의 확정된 내부 배치를 그대로 두고 블록 배율만 min(1, 새 안전 영역/최초 안전 영역)으로 바꾸며, 배경·로딩 덮개를 실제 화면에 다시 맞추고, 본부 외 화면의 profile.fixedFactor를 새 안전 폭 비율로 환산한 뒤 현재 L 화면만 PrepareCurrentLayout으로 다시 배치한다(DE-UI VIEWPORT_RECOMMIT·VIEWPORT_RELAYOUT). 다른 화면은 다음 진입 때 새 수치로 배치된다. 화면별 본문 배율은 profile.fixedFactor로 고정한다. 본부 버튼은 숨겨진 상태에서도 SlicedButtonPresentationLogic.FreezeRoot로 글꼴·패딩·아이콘 위치/크기·9분할 배율을 한 번 확정하고 BestFit/SizeFit을 끈다. 본부 복귀는 배치·아이콘 재측정·크기 복원/재보정을 수행하지 않는다. 화면 전환 중 TransitionRetainedRoot에 포함된 이전 화면 버튼은 IsTransitionRetained로 9분할 크기·배율·글꼴 보정을 유지한다. RestoreAll은 해당 보정 상태를 보존하며, 전환 완료·취소로 보존 루트가 해제된 뒤 일반 복원·재보정이 가능해진다. 항목 데이터와 가시성, 일반 화면 전환은 기존 경로를 유지한다. `HubThemeLogic`은 테마 적용 전 보정을 복원하고 공용 그룹 이름을 설치한다. `UILargeScreenLayoutLogic.PrepareCurrentLayout`은 복원 → 창/본문/크롬/상세 배치 → 가시 버튼 보정을 수행한다. 내부 높이는 최소 156, 폭은 81이며(9분할 안전 축소본 `UI.BLUE_BUTTON_SAFE.*`는 72·57) 역배율·글꼴/패딩·직접 자식 보정으로 표시 크기와 클릭 범위를 보존한다. `UIProgressiveFillLogic.FillJob/Flush`도 같은 복원/보정 순서를 따른다. 매 프레임 트리를 순회하지 않으며 게임 데이터·이벤트 바인딩은 변경하지 않는다.

`UIViewportLayoutLogic.PlaceChrome`은 중첩된 부모의 anchor/pivot/scale을 계산해 동일한 Safe Area 좌표에 헤더 요소를 배치한다. 상위 `UILargeScreenLayoutLogic`과 로딩 배치가 이 공통 함수를 사용하며 viewport가 상위 화면 배치를 역호출하지 않는다. `UISafeContentLayoutLogic.PrepareCurrent(screen)`은 상위에서 결정한 화면 키를 받아 콘텐츠를 배치한다. `PrepareScreenTitle`은 L 제목의 글꼴·크기·중앙 위치와 우측 보조 정보를 소유한다. 우측 보조 정보·재화 칩·시설 헤더 칩(`PlaceFacilityHeaderChips`)은 게시 클라이언트의 친구·메뉴 시스템 버튼 예약 폭(`SystemMenuReserve`) 왼쪽에서 끝나고, M 창은 `PrepareChrome`의 `FitModalBelowSystemMenu`가 그 버튼 띠 아래로 내린다. `PrepareHomeChrome`은 왼쪽에 원정대 프로필, 중앙에 자원 3종, 오른쪽에 이벤트→우편함→설정를 배치한다. 우편함·갤러리 대원 수·외모 헤더는 본문 재배치에서 제외하여 두 레이아웃 작성자가 충돌하지 않게 한다. 시설 제목 작성은 `FacilityClinicUILogic.Render`의 OpenMode 분기로 스카우트/치료소를 구분한다.

`DungeonDialogUILogic`은 인트로 예약 시 기존 프레젠테이션 버스로 `DIALOG/INTRO_QUEUED`를 알린다. `TutorialFlowLogic.OnTutorialSignal`이 자신의 안내 오버레이만 즉시 숨기며, 진행 상태는 변경하지 않는다. 대화 로직에서 튜토리얼 뷰로 향하는 직접 호출은 없다.

`TutorialRequestRecoveryLogic`은 시작 ACK와 진행 저장의 원래 ID·세대·보낸 값을 보존한다. 무응답은 쓰기 재전송 사유가 아니며 metadata 결과 확인 1회와 시작 ACK 확인 후 snapshot 조회 1회 이내로 처리한다. 명시적인 일시적 사전 거절만 같은 ID로 총 3회 이내 재시도한다. `UIRequestWaitLogic`이 2초에 선택 안내를 숨기고 10초에 표시 대기를 정리하되, 미확정 업무는 보존한다. 늦은 응답으로 화면을 강제로 열지 않으며 자연스러운 다음 이동에서 확인된 안내를 이어간다. target 탐색도 최대 10초이며 native 타이머 등록 실패에는 프레임 시계를 쓴다. 이 클라이언트 분리는 tutorialState 형식·지급 세대·서버 영수증을 변경하지 않는다.

`ManualRequestRecoveryLogic`은 기존 수동 탐험의 명시적 view context에서 요청 ID·runId·방문 세대를 읽고 표시 대기와 명령 소유권을 분리한다. 2초 뒤 예측 암전/로딩 가림을 해제해 가방·도움말·닫기를 허용하지만 미확정 명령은 다시 보내지 않는다. 10초 뒤 같은 요청의 metadata 확인 1회와 확정 뒤 상세 run 조회 1회 이내로 정산하며, 단순 읽기 실패는 최대 2회 읽기만 허용한다. 다른 run의 snapshot은 적용하지 않고, 화면 이탈 후 응답으로 탐험 화면이나 보상 연출을 다시 열지 않는다. 정상 응답은 기존 전투/보상 presenter로 전달하며 정상 경로의 추가 DB 조회는 없다.
수동 요청의 실제 정책 해독·화면 적용·Navigate가 예외를 내면 같은 방문의 원 owner만 복구한다. 이미 성공한 응답은 확정 상태를 유지하고 mutation을 다시 보내지 않으며, 기존 상세 조회 예산을 늘리지 않는다. 화면을 떠났거나 후속 요청이 소유권을 넘겨받았으면 이전 owner가 화면을 되찾지 않는다. 표시 해제는 요청 시계·닫기/가방/도움말 상태를 먼저 정리하고 암전·로딩 취소를 개별 보호한다. 확인 후 상세 응답이 해독되지 않아도 원 확정 명령을 지우거나 새 명령을 만들지 않는다.

`AutoRequestRecoveryLogic`·`LiveAutoRequestRecoveryLogic`도 표시 대기 2초/10초와 원거래 소유권을 분리한다. 화면을 닫거나 다시 열어도 원 requestId·jobId와 조회 예산을 유지하고, 결과 불명인 시작·수령·종료·수동 전환 명령을 재전송하지 않는다. 자동 탐험 ACK의 명시적인 사전 거절만 같은 ID로 총 3회 이내 전송한다. 일반 자동 탐험의 기존 GetAuto에는 구형 작업 정리·공유 조회가 있으므로 복구에는 `RequestObserveAutoExploration`을 사용한다. 실시간 탐험도 AUTO_LOAD의 진행 보정 대신 `RequestObserveLiveAuto`를 사용한다. 두 관측 경로 모두 이미 로드된 메모리를 읽으며, 실시간 projection은 사본을 받아 시뮬레이션·보정·DB 호출을 하지 않는다. 원 응답/metadata/저장 확정 증거를 받은 뒤 같은 job의 현재 상태만 적용하며, 종료의 정확한 성공 증거는 추가 조회 없이 처리한다.
일반 자동 탐험은 성공 payload 해독 예외를 기존 무효 payload 처리에 포함한다. 요청 owner가 완료된 뒤 실제 응답의 렌더링·화면 전달이 실패해도 같은 방문·같은 owner의 확인 상태와 이미 쓴 조회 횟수를 복원한다. 새 시작·수령을 만들지 않으며 단순 읽기는 기존 최대 2회, 변경 확정 뒤에는 기존 한 번의 pure 관측만 사용한다. 2초 표시 정리는 닫기 버튼을 먼저 활성화한 뒤 로딩 취소·상태 문구를 보호한다. 실제 정상 GetAuto 응답은 기존 한 번의 조회만 사용한다.

실시간 보상 화면의 진입·복귀 실패는 실제 보상 확인·도움말 대기와 구분한다. 누락된 진입·복귀는 2초 뒤 표시 대기를 해제하고, outcome 복귀 요청은 최대 1회이며 10초 뒤 대기를 정리한다. 이는 전투를 보지 않았는데 ACK하거나 보상을 다시 지급하는 처리가 아니다. host 회귀와 별개로 Maker에서 UI 소유권·2초 입력 응답·혼합 버전 및 실제 저장 호환 검증이 필요하다.

`UniqueSkillEvolutionCatalogLogic`·`MonsterSkillCatalogLogic`의 로드 실패는 데이터셋·행·필드·사유를 남긴다. 모든 기존 거절 조건과 boolean 반환을 유지하며 전체 로드 성공 전에 캐시를 발행하지 않는다. 양쪽 실행 공간에서 사용하는 카탈로그이므로 실패 로그는 로컬 `log_error`로 남긴다.

CheckBox·RadioButton·Switch·Toggle의 일반/Style 위젯은 `SetStyleByStruct`/`SetStyleStruct` 입력에 각각의 기존 StyleStruct 타입을 사용한다. getter 반환 타입과 일치하며 nil 방어와 필드 적용 동작은 유지한다.

상점의 네 상품 탭은 342×88 터치 영역을 사용한다. 치료소의 다섯 슬롯은 실행/취소 버튼을 슬롯 내부 하단 x=-64/+64, y=-132에 112×88씩 가로 배치하고 16 간격을 유지한다. `patch_facility_action_touch.cjs.applyClinicActionTouch`와 `patch_remaining_ui_qa.cjs`가 같은 좌표·크기를 유지한다. 패키지 탭 패치는 `generate_priority1_view_bindings.cjs`의 정본 `Resolve()` 생성 경로를 재사용하며 뷰 역참조를 다시 주입하지 않는다.

`HeadlessCombatEffectLogic`은 효과 종류의 디스패치와 기존 호출 진입점을 유지한다. `ResolveDamageKindModifiers`의 계산은 `CombatDamageCalculationLogic`, `ApplyDamageKindHitResult`의 HP·보호막·마나·기여도 반영은 `HeadlessCombatDamageResolutionLogic`에 직접 위임한다. 계산 경로를 무관한 적용 로직의 존재 여부로 선택하거나 오래된 대체 알고리즘을 실행하지 않는다. 발사 시 공격 스냅샷·일반/고정 피해 약화·고유 방어 판정은 같은 정본 계산을 사용하며 기존 메서드 인자·ServerOnly 계약과 현재 정상 경로의 RNG·피해 반영 순서는 유지한다.

`HeadlessCombatEffectLogic.TickStatuses`는 상태 키를 정렬한 뒤 주기 피해와 만료 cue를 생성한다. 테이블 삽입 순서·저장 복원·Lua 해시 순서가 달라도 동시 상태효과의 `statusId`/`remainingHp` 및 만료 순서가 일치한다. 피해량·주기·만료 경계와 MP 지급 조건은 기존 계약을 유지한다.

`UIViewportLayoutLogic.FitLoadingChrome`은 로딩바·트랙·안내·퍼센트·팁을 안전 영역 하단에 배치한다. 바 중심은 하단 +24+50×배율, Rail 높이는 210×배율이다. 원본 바의 투명 여백 대신 실제 발광 띠 위치를 기준으로 한다. 뷰포트와 부모 배율·위치가 같으면 재계산하지 않으며, `IllustratedLoadingLogic.SetProgress`는 이를 요청한 뒤 FillAmount만 변경한다. 배경 그림의 전체 화면 덮기와 하단 정보의 Safe Area 배치는 별도 계산이다.

초기 로딩 가림막·geometry key·안정화 시간은 `UIViewportLayoutLogic.CoverInitialLoadingLayout/AdvanceInitialLoadingLayout/StopLoadingLayout`이 소유한다. `IllustratedLoadingLogic`은 자산 준비·이미지 교체 대기·해상도 안정 정보를 전달하고 reveal/cancel에서 이 수명을 종료한다. 뷰포트 변경 시 배치보다 먼저 가림막을 적용하지만 상위 로딩의 Mode/Revealing/_T를 역참조하지 않는다. 30초 시간 초과·최소 표시 시간과 최종 fade는 로딩 흐름에 남는다.

Rail은 ViewportBackdrop의 공통 단색 스프라이트를 Sliced로 재사용한다. `IllustratedLoadingLogic.TickStartupWarmup`은 초기 로딩 중 숨겨진 L 화면 이미지와 스냅샷 대원 외형을 비동기 준비하며, UIWarmReady가 된 뒤 로딩을 해제한다. 트리 수집은 프레임당 64개로 제한하고 RUID는 중복 제거한다. 기존 렌더러 자산 중 PreloadAsync가 거절하는 4종은 제외한다. `TickDispatchCardWarmup`은 탐험 대원 선택의 첫 뷰포트와 버퍼 행에 필요한 실제 재사용 셀을 프레임당 한 장씩 생성하고 보유 대원 외형을 적용한다. 마지막 셀 준비 후 한 프레임을 넘긴 뒤 UIWarmReady를 설정한다. 서버 응답은 실제 화면 데이터 경로를 유지한다.

`UILargeScreenLayoutLogic.CurrentLayoutKey`는 뷰포트·현재 화면·창 geometry를 비교한다. 키가 같은 idle 틱에는 화면 덮기만 확인하고 본문/헤더 전체 재배치를 생략한다. `ContentLayoutPasses`는 실제 준비 횟수 검증용이다. `UISafeContentLayoutLogic`의 0.2초 중복 타이머를 제거했으며 `GraphHost` 하위 이동 좌표는 ResizeTree가 건드리지 않는다. 이전에는 지도 카메라가 쓴 오프셋을 공통 보정이 다시 확대하여 이동 중 좌표 충돌을 일으킬 수 있었다.

전체 화면 배경은 화면 비율과 무관하게 실제 화면 가장자리까지 덮는다. 단색·로딩 그림·원정 배경은 `UIViewportLayoutLogic.CoverScreen`이 덮고, L 창은 `LargeScreenSurface` + `EnsureCoverage`가 덮는다. 채광·조우의 활동 배경은 `ManualExplorationMapPresenterLogic.FitActivityLandscape`가 마스크를 `CoverScreen`으로 덮은 뒤 테마 그림을 균일 배율로 확대해 잘라 낸다(cover). 발판은 배율을 보정해 광석·대원 발 위치에 맞춘다. 장면 중 해상도가 바뀌면 `RefitActivityLandscape`가 `ViewportKey` 변화를 보고 다시 맞춘다(2026-10-15). L 창 안의 창 단위 Dim(정비 대원 상세 `DetailDim`, 창고 캐릭터 선택 `WarehousePickerDim`)도 1920 창 크기로 두지 않는다. 표시할 때 `CoverScreen`(여유 64)으로 덮고, L 배치(`Apply`)와 `EnsureCoverage` 때는 `UILargeScreenLayoutLogic.MatchScreenDims`가 `LargeScreenSurface`와 같은 물리 화면 크기로 다시 맞춘다. 이전에는 16:9보다 넓은 화면과 모바일 노치 띠에서 창 좌우가 어두워지지 않았다(2026-10-16). 새 전체 화면 배경도 고정 1920×1080으로 두지 말고 이 중 하나를 사용한다.

반복 배경의 `GraphClip/TerrainLayer`도 `UIScreenShellPortsLogic`의 `ownsEntityLayout` 포트로 공통 `ResizeTree`에서 제외한다. `CommandPanel/EscapeButton`과 `GraphClip/LandmarkEdgeLayer`의 표시 자식도 각 지도 로직이 위치·크기를 소유하며, 클립과 `LandmarkEdgeLayer` 자체는 공통 배치가 크기를 조절한다. 타일의 위치·크기 캐시는 `ManualExplorationMapPresenterLogic`만 소유한다. `prepare.MANUAL_DUNGEON`·`prepare.AUTO_REPLAY`·`prepare.MINIGAME_TEST_RUN`은 공통 본문/헤더 배치 뒤 `ManualExplorationUILogic.RefreshMapLayout`을 호출한다(2026-10-21). 이 메서드는 `RefreshTerrainLayout`으로 이동 없이 마지막 `TerrainFocus`의 배경을 즉시 다시 채우고, `PlaceEscapeUnderPartyRail`과 랜드마크 `RefreshLayout`으로 탈출 버튼·토글·가장자리 표시를 갱신한다. 토글은 공통 배치가 계산한 가로 위치를 유지하고 자동 탐험의 세로 하강량만 적용·복원한다. `ApplyTerrainCamera`는 캐시뿐 아니라 각 실제 타일의 양쪽 변도 검사한다. 호스트 회귀는 실제 포트 등록과 공통 재배치를 연결해 해상도 변경·동일 해상도 재진입 120회 및 외부 크기 변경 복구를 확인한다. Maker/출시 클라이언트 화면 검증은 별도이며, 이번 수정의 Maker 검증은 Maker 실행 후 재개한다.

`ExpeditionProfileUILogic.Open`은 Dim과 Window의 실제 형제 인덱스를 1·2로 복원한다. Maker 가져오기 순서가 달라도 확대된 Dim이 편집창 앞을 덮지 않는다.

콘텐츠별 무응답 복구: `UIScreenRequestSessionLogic`은 자동 복구 조회를 2회로 제한한다. 각인·임무·출정은 정상 snapshot으로만 변경 입력을 다시 허용하며 누락/잘못된 성공 payload도 권위 확인으로 간주하지 않는다. 상한 뒤 오류를 표시하고 화면 재진입으로 재조회한다. 자동 탐험은 불확실 작업을 보존한 채 조회 반복을 멈추고 명시적 새로고침을 기다린다. 상점·치료소·스카우트는 상한 뒤 원래 요청 ID/상품·수량/대원·작업을 유지하는 명시적 재확인만 허용한다. 우편은 무응답 뒤 조회 1회로 현재 목록을 확인하고 추가 무응답이면 분류 탭/재진입 재조회를 기다린다. 리그 진행권 충전은 중복 차감 없이 최대 2회 조회로 확인하며 실패가 지속되면 오류를 표시한다. 프로필 Get/Set과 에너지 구매는 자동 변경 재전송 없이 확인 버튼을 다시 열고 최초 ID 및 이름·마크/수량을 재사용한다. 미확정 프로필/에너지 변경은 화면 닫기에도 유지하며, 정상 상관 응답은 숨은 화면에서도 소유권을 정리한다. 대화 무응답은 기존 취소/`CLOSE_OVERLAY` 경로로 방문을 종료한다. 성장 정산의 지속 조회 실패나 확정 실패 응답은 `StopUnconfirmedRecovery`로 방문/완료 콜백을 취소하고 원래 복귀 화면으로 이동한다. 미해결 성장 오퍼·보상/ACK를 완료로 처리하거나 저장 값을 비우지 않는다. 실제 권위 확인 전 저장/변경 차단과 기존 서버 직렬화·영수증 계약은 유지한다. 본부 진행권 충전의 오류 문구는 facade의 `PopulateHeadquartersNavigationCommands`가 설치한 `context.FormatErrorMessage`를 사용한다. League presenter는 navigation support를 직접 참조하지 않고 기존 확인 뒤 전송·pending 요청 ID와 문구 키를 유지한다. 운영 자산의 시간 초과는 원래 actionId를 가진 `UIPresentationEvent`의 `OPERATOR_ASSET_TIMEOUT`으로 게시하며, Workspace의 LocalPlayer 구독자는 현재 InFlight·TimedOut 의도와 actionId가 일치할 때만 표시를 갱신한다. payload·필터·미확정 의도·권위 영수증은 이 표시 경계에서 초기화하지 않는다.

`ExpeditionPresentationSupportLogic.SupportApplyManualSettlement`는 새 종료 리포트마다 `SettlementShown=false`와 정산 받기 문구를 준비한다. ClaimResult는 성공·실패 모두 clientActionId를 보낸다. 성공 route에서 자동 claim을 한 번 시작하고 `ManualSettlementRequestRecoveryLogic`이 화면을 닫은 뒤에도 원 run·요청 ID를 보존한다. 2초에는 가림과 입력 대기를 해제하고, 추가 8초 안에 본부 복귀가 가능하며 미수령 기록을 삭제하지 않는다. 시간 초과 뒤 확인 버튼은 본부로 이동하고 claim을 재전송하지 않는다. 원 요청 metadata 또는 저장 확정 뒤 `RequestObserveManualClaim`으로 현재 메모리의 완료 영수증을 한 번 읽는다. 같은 화면·run·요청이 여전히 유효할 때만 보상 화면에 적용한다. ClaimResult 성공 콜백은 기존 RESULT를 다시 렌더링하지 않는다. 필요한 보상/리그 처리를 유지하고 성장 큐에 `navigateWhenEmpty=true`를 전달하여 빈 큐도 복귀한다.

`UISafeContentLayoutLogic`은 L 화면의 본문 가로 배치를 담당한다. 화면별 본문 기준 폭과 루트 목록을 사용해 전체 화면(PC)/안전 영역(모바일) 너비에서 좌우 디자인 여백 24 UI 단위를 뺀 공간에 맞추고, 부모 배율을 반영한다. 글꼴·아바타 배율을 바꾸지 않고 영역 너비·가로 오프셋·GridView 열 수를 변경한다. 단 프로필의 `fitGrids`에 이름이 있는 GridView(MANAGEMENT의 `RosterGrid` — 캐릭터·교관 갤러리)는 `FitFixedColumnGrid`가 저작 열 수(5)와 내부 여백을 유지하고 셀 크기를 `(폭 − 좌우 여백 − 간격×(열−1))/열`로 바꾸며 카드 비율을 유지한 채 템플릿·풀 셀의 UIScale로 그림을 맞춘다(2026-10-13, 이전에는 남는 폭으로 열을 6개로 늘리고 나머지를 좌우 균등 여백으로 나눠 카드가 패널 왼쪽 끝에서 떨어져 시작했다). 창고 서브트리는 공통 배치에서 제외되므로 `prepare.MANAGEMENT` 레이아웃 포트가 해상도 변경 뒤 `WarehousePresentationLogic.ApplyWarehouseGeometry`로 10열 격자를 다시 맞춘다. 원래 값과 마지막 적용값을 보관해 재진입 누적 확대를 방지하고 외부 뷰의 레이아웃 갱신을 반영한다. 배경 전체 덮기는 `UILargeScreenLayoutLogic`, Dim은 `UIPopupDimLayoutLogic`의 책임이다.

전환 유지 화면의 geometry는 재측정하지 않는다. `UILargeScreenLayoutLogic.PrepareCurrentLayout`·`Apply`와 `UISafeContentLayoutLogic.Layout`·`ResizeTree`는 `SlicedButtonPresentationLogic.IsTransitionRetained`로 해당 트리를 제외한다. 유지 목록 내부에 새 상세 팝업이 들어오는 경우에는 해당 팝업의 `prepare.<screen>` 포트만 실행하고 공유 창·본문·헤더를 재배치하지 않는다. `UITransitionLogic.RequestPopup`의 동일 루트 재진입은 `TransitionRetainedRoot`를 먼저 해제하여 최종 배치가 복원 → 측정 → 재보정 순서로 실행되게 한다. `SlicedButtonPresentationLogic.RestoreEntity`는 중첩 자식의 보정을 먼저 복원하므로 전체 상태 테이블 순서와 무관하게 배율·오프셋을 되돌린다.

`UIPopupDimLayoutLogic`은 공용 경고창 및 각 화면의 Dim 40개에 중앙 기준 최소 7680×4320 크기를 적용한다. 활성화된 Dim의 실제 크기를 확인해 Maker의 기존 레이아웃 캐시나 초기화 이후에도 충분한 덮기 영역을 유지한다. 창의 크기·표시 상태·투명도·닫기 이벤트는 변경하지 않는다.

`UILargeScreenLayoutLogic`은 본부 외 L사이즈 화면의 전체 화면 표면과 전체 화면(PC)/안전 영역(모바일) 배치를 소유한다. 닫기 카탈로그의 L 목록과 탐험·외형 변경 화면을 대상으로 하며, 전환 페이드 시작 전에 기존 창 렌더러·최상위 Dim 대신 `LargeScreenSurface`와 선택적 `LargeScreenHeader`를 표시한다. 화면/뷰포트 변경을 감지해 다시 배치한다. 같은 시설·캐릭터 루트를 M으로 쓰는 SCOUT/CHARACTER_META에서는 표면을 숨기고 창·Dim을 복원한다. 정비와 창고는 MANAGEMENT의 동일 배치를 사용한다. `GetLayoutScreen`은 MEMBER_DETAIL의 공유 부모도 MANAGEMENT로 해석하므로 `UISafeContentLayoutLogic`은 뒤의 갤러리 폭과 GridView 열 수를 원래 값으로 되돌리지 않는다. `MaintenanceDetailLayoutLogic.PrepareDetailGeometry`는 CharacterTab·GrowthTab·MemberChrome에만 부모 배율의 역수를 적용하여 상세의 1720×900 M 크기를 유지한다. 공유 Window의 L 배율과 목록 배치는 상세 열기·탭 전환·닫기 때문에 바뀌지 않는다.

`UIViewportLayoutLogic`은 본부·로딩의 화면 좌표 보정을 소유한다. `FitHome`은 PC에서는 전체 UI 화면 영역, 모바일에서는 안전 영역 중앙과 전체 안전 영역 폭을 사용하여 1920×1080 콘텐츠를 최대 배율 1로 맞춘다. 메인 Dim은 제거하고 창 배경 렌더러를 비활성화하며, 공통 배경과 상단 바가 화면 전체를 채운다. 각 팝업은 자기 Dim을 유지한다. 로딩의 `FitDesign`은 실제 화면 중앙·양쪽 안전 경계를 기준으로 한다. 공통 단색 배경·로딩 그림·불투명 가림막은 안전 영역 밖까지 화면 전체를 덮는다. 최초 로딩 중 해상도와 안전 영역을 보정하고, 공개 직전 FixedMetrics로 고정한다. 세션 중 크기 변경이나 본부 진입 애니메이션을 근거로 재배치하지 않는다. 로딩 시작 전 `IllustratedLoadingLogic.Begin`에서도 보정을 요청한다.

`ItemGradePresentationLogic`은 아이템 등급을 해석하고 명시적으로 작성된 그리드 GradeFrame만 갱신한다. 등급 하단 띠는 여러 아이템을 나열하는 그리드에서만 표시한다. 대상은 창고 장비·성장 아이템 목록, 장비 선택창, 탐험 가방, 마법 각인 장비·주문서 선택 그리드, 우편의 실제 아이템 첨부 그리드다. 상점 전체·상세 패널·툴팁·구매 확인·장착 슬롯·보상 행·드래그·드롭 연출·이름 변경권 단일 표시는 테두리를 만들지 않는다. `item_grade_frame_policy.cjs`는 4개 UI의 14개 그리드 원본 셀에만 `GradeFrame`을 생성하고 구형 단일 아이콘 GradeSlot과 LineGUIRenderer를 제거한다. 등급 띠는 셀의 좌우에 2 UI 픽셀·아래쪽에 5 UI 픽셀 여백을 두고 셀 높이의 약 15.33%(정수 픽셀 반올림)를 차지하는 하단 띠다. 이전 6 UI 픽셀 여백에서 1 UI 픽셀 아래로 내리며 아래 두 모서리는 반지름 6 UI 픽셀(띠 높이의 절반 이하)의 곡선과 1픽셀 투명도 보정으로 매끄럽게 처리한다. 위쪽 윤곽은 수평이다. 아래 ⅓은 등급색·알파 0.96을 유지하고, 위 ⅔는 기존 smoothstep 잔여 투명도를 제곱하여 중간 부분을 더 흐릿하게 처리하며 최대 70% 흰색 쪽으로 밝아진다. 맨 위 행은 완전히 투명하며 위쪽·좌우 외곽 테두리는 없다. 2026-09-15 커밋 62b675e6의 색·그라데이션을 가져오되 과거 다각형 윤곽은 사용하지 않는다. 렌더 캔버스는 UI 픽셀당 한 픽셀(축별 최대 256픽셀)이고 같은 등급·크기는 다시 그리지 않는다. 비활성 템플릿에 중첩 도형 자식이 누락되는 문제를 피하도록 렌더러를 테두리 엔티티에 직접 붙인다. 창고 MotionContent에서는 아이콘보다 앞·레벨/E/수량 배지보다 뒤에 표시한다. 아이콘의 원본 크기 맞춤과 분리하여 그리드 셀 크기를 따른다. 입력은 CanvasGroup.BlocksRaycasts=false로 통과시키며 원본 아이콘 색·선택 배경·배지 위치는 유지한다. 빈 셀·아이템 없는 서비스·우편 화폐와 알 수 없는 첨부는 숨긴다. 소모품·재료·스킬석 상세 패널은 왼쪽 목록 패널과 세로 중심 -105·높이 760 UI 픽셀을 공유한다. 제목·아이콘·설명은 상단을 기준으로, 사용 버튼은 하단 16 UI 픽셀 여백을 기준으로 배치한다. 사용 버튼은 ImageType.Sliced를 유지하며 SlicedButtonPresentationLogic이 내부 높이를 최소 156 UI 단위로 확보하고 역배율로 표시 크기를 유지한다. 글꼴 크기·패딩·자식 아이콘도 보정하여 모서리와 중앙 광택이 짧은 높이에 압축되지 않게 한다. `warehouse_detail_layout.cjs`가 UI 재생성에 적용하고 `ApplyGrowthItemDetailCard`도 목록 높이를 따라 정렬한다. 등급 팔레트는 HTML 카탈로그와 같은 일반 회색 #727272, 희귀 청록 #26986A, 영웅 파랑 #347ECC, 전설 보라 #904ECB, 궁극 금색 #C69B2E다. 장비의 공개 템플릿 레벨·스킬석의 스킬 등급·성장 아이템 visualGrade로 해석하며 서버 게임 수치와 거래는 바꾸지 않는다. `GetGradeFrame`은 셀·MotionContent·아이콘에서 해당 셀의 테두리를 찾으며 단일 아이템을 위한 영역은 생성하지 않는다. 장비 조회는 서버 전용 EquipmentCatalogLogic 대신 EquipmentVisualData.equipmentLevel을 사용한다. MailboxUILogic.BuildAttachmentRows의 itemId·kind·equipmentLevel은 클라이언트 표시 메타데이터이며 ApplyAttachmentCell은 공개 카탈로그에서 확인한 아이템만 꾸민다. 화폐·미확인 ID·빈 셀은 이전 테두리를 지운다.

UIScreenDismissLogic은 크기별 종료 입력을 소유한다. L 좌상단 뒤로가기와 ESC는 UIScreenHistoryLogic.Visits의 직전 방문을 복원한다. 방문에는 화면·내부 단계·선택값을 저장한다. 정비 갤러리·창고의 대원/아이템 선택은 예외로 저장·복원하지 않고 진입마다 비운다. 다른 화면의 선택 복원은 유지한다. 일반 이동으로 같은 화면을 다시 열어도 별도 항목을 push한다. RouteImmediate는 세션 정리 전에 현재 선택을 저장하며 내부 L 단계 변경에도 체크포인트를 남긴다. 로딩 임시 단계와 M·S 팝업, 탐험 정산 RESULT는 기록하지 않는다. RESULT는 준비 화면 이력을 비우는 경계이며 뒤로가기·홈·화면 수준 ESC를 제공하지 않는다. 정산 후 던전 선택의 뒤로가기는 HOME을 복원한다. UIScreenHistoryStateLogic은 화면별 표시·선택 복원만 담당하며 이전 목적지를 지정하지 않는다. 화면별 capture/open/apply 본문은 조립 지점 부품(`UIScreenHistoryHubAdaptersLogic`·`UIScreenHistoryExpeditionAdaptersLogic`)이 `RegisterHistoryPort`로 등록하고, 셸은 화면 이름을 모른 채 등록된 어댑터만 부른다. 다시 열 route는 어댑터가 `{action, payload, after}`로 돌려주고 조립 지점의 RESTORE_L_HISTORY 핸들러가 실행한다. RESTORE_L_HISTORY는 정식 Navigate 액션으로 화면 소유권을 전환하고 필요한 조회·선택 복원이 끝난 뒤 한 항목을 pop한다. 복원 중 연속 뒤로가기·홈 입력은 차단한다. HOME 위 방문 깊이가 2 이상이면 홈 버튼을 표시하고 OPEN_PRODUCT_HOME 완료 시 기록을 초기화한다. 탐험 진행(MANUAL_DUNGEON·AUTO_REPLAY)·전투 재생(NODE·COMBAT)은 준비 화면 기록을 비우는 경계이며 화면 수준 ESC 종료를 허용하지 않는다. M은 우상단 X·바깥 클릭, S는 바깥 클릭으로 닫고 ESC는 최상위 팝업부터 처리한다. M·S의 기존 취소/닫기 ButtonClickEvent는 확인·구매·정산 ACK를 대신 실행하지 않는다. 버튼 연결은 OnBeginPlay에서 등록하고 OnEndPlay에서 해제하며 홈 버튼은 ResolveHomeButtons에서 지연 연결한다.

최상위 화면 진입은 `UIScreenStateLogic:Navigate()`를 사용하고, 실제 교체는 `UIScreenCoordinatorLogic:RouteImmediate()`가 담당한다. 등록된 일반 화면은 크기 L·M·S와 무관하게 `UITransitionLogic`의 `PREPARING → CROSS_FADING`을 거친다. 이전 루트를 보존한 채 RouteImmediate를 실행하고, 한 타이머가 이전 화면을 `SCREEN_SWAP_OUT`으로 먼저 물리고, `SCREEN_SWAP_IN`의 delay 뒤 새 화면의 알파·크기를 복원하는 순차 교체를 구동한다. 시간은 `SCREEN_SWAP_OUT`·`SCREEN_SWAP_IN` 프리셋을 사용한다. 전환 중에는 두 화면의 입력을 잠그고 완료·취소 시 이전 루트와 입력 상태를 정리한다. `TransitionGroup` 준비 화면이나 확대 모션을 사용하지 않는다. 기존 본부 배경 보존 규칙과 완료·취소·타임아웃 처리는 유지한다. 본부를 배경으로 유지한 M 창에서 OPEN_PRODUCT_HOME으로 닫을 때는 RouteImmediate를 퇴장 알파 0 이후로 미룬다. 따라서 세션 정리 콜백이 루트를 끄거나 본부 데이터를 갱신해도 닫는 도중 창을 다시 켜지 않는다.

사용자 진행 실패 복구: 일반 전환 준비·프레임 콜백의 예외는 복구 경계에서 처리해 입력 잠금과 전환 자원을 해제합니다. 권한/읽기 게이트 자체의 시작·조회가 실패하면 대상 화면의 준비 완료로 해석하지 않고 기존 복구 액션 또는 본부로 돌아갑니다. 정상적인 대기·중립 셸·늦은 응답의 요청 식별 규칙은 유지합니다. 진단 콜백이나 모션 취소 실패 때문에 복구가 다시 멈추지 않으며, 즉시 전리품·탐험 복귀도 임시 표시 모드를 정리합니다. 서버 계정의 잘못된 데이터나 불확실한 로드는 별도의 저장/요청 차단을 유지합니다.

전체 일러스트는 별도 `IllustratedLoadingLogic`/`IllustratedLoadingUI`가 소유한다. 최초 본부 진입은 5개 테마 중 무작위 선택하고 본부 자원 데이터 완료를 기다린다. 최초 실행은 일러스트 표시 후 최소 4초를 유지한다. 준비가 4초 안에 끝나면 현재 진행률에서 4초 시점의 100%까지 보간한다. 미완료 상태에서는 3.2초에 80%에 도달한 뒤 99% 미만으로 점차 느리게 진행하며, 4초 이후 준비가 끝나면 약 0.45초 동안 100%까지 채운다. 본부 데이터·이미지 및 기존 화면 전환 완료를 확인한 뒤에만 마무리하며, 최초 실행 완료 후 0.25초 동안 검은 전환막을 덮고, 완전히 검어진 상태에서 일러스트를 숨긴 다음 0.25초 동안 검은 전환막을 걷어 메인화면을 드러낸다. 탐험 출발은 기존 0.25초 페이드아웃을 유지한다. 수동 탐험은 파견 확정 시 생성한 `loadingTicket`을 뷰까지 전달하고 초기 데이터/시작 요청 체인이 IDLE에 도달하면 준비 완료한다. 리그 수동 진입도 시작 응답에서 생성한 `loadingTicket`을 같은 경로로 전달한다. 자동 탐험은 전략 확정 후 서버 출발 요청부터 표시하고 성공 응답의 `OPEN_AUTO_REPLAY` 또는 live 관전 `OPEN_MANUAL` 내비게이션을 최소 대기 이후에 실행한다. `RoutedAction`으로 실제 소유한 목적지를 기억하므로 live 관전 진입을 다른 화면 이동으로 오인해 로딩을 중단하지 않는다. 일러스트 로딩은 요청 대기(`UIRequestWaitLogic`)의 2초 표시 해제·10초 마감에 등록하지 않으며 자체 최소 유지와 시간 초과만 따른다. 진행 콜백 예외는 `LOADING_CALLBACK_ERROR`로 가림을 끝내고 대기 중인 목적지로 이동한다(2026-10-21). 던전 선택·전략 선택·기존 탐험 조회·전투 재생 전환에는 새 일러스트를 띄우지 않는다.

탐험은 이미지와 바의 preload 성공 이후 최소 4초 동안 표시한다. 요청 완료와 일반 화면 전환 완료도 모두 기다린 후 진행률 100%와 0.25초 페이드로 닫는다. 진행률은 다운로드 바이트 비율이 아니라 최소 대기와 준비 완료를 결합한 연출 값이며, 준비 전 100%가 되지 않는다. 테마별 팁과 공용 팁을 먼저 50:50으로 선택한 뒤 해당 목록에서 균등 선택한다. 요청 티켓과 세대 번호로 오래된 완료·프리로드 콜백을 무시한다. 화면 이탈·세션 종료·리소스 실패·30초 제한 시 입력 차단을 해제한다. 대기 중 자동 탐험 결과가 이미 있다면 제한/리소스 실패 복구에서도 해당 내비게이션을 잃지 않는다.

`UITransitionStatusLogic:IsIdle()`은 STANDARD·STYLE·ILLUSTRATED 소유자를 모두 포함한다. `IsBusy(owner)`는 일러스트가 자기 자신을 기다리는 교착 없이 일반 페이드 완료를 확인하는 데 사용한다. 기존 스타일/검은 화면 presenter는 호환 코드로 남지만 등록된 일반 Navigate는 그 경로에 진입하지 않는다. 완료 증거는 일반 전환의 `TRANSITION_DONE`과 일러스트의 `DE-LOADING REVEAL/END`를 함께 확인한다.

전환 데이터에 없거나 비활성인 등록 액션(`OPEN_MEMBER_DETAIL`, `OPEN_APPEARANCE` 등)은 즉시 실행한다. 이 경로도 `UITransitionLogic.FinishImmediate`를 거쳐 `OpenExclusive`의 진입 준비 상태를 해제하고 현재 루트의 저장된 알파(없으면 1)와 입력을 복원한다. 명시적 즉시 전리품·도감·탐험 복귀도 같은 완료 처리를 공유한다. 외모 변경 진입(`OPEN_APPEARANCE`)과 외모 변경에서의 `RESTORE_L_HISTORY` 뒤로가기는 던전 전환과 같은 검은 덮개(`IllustratedLoadingLogic.BeginCoveredRoute`)를 쓴다(2026-10-17). `APPEARANCE_COVER_SECONDS`(0.3초) 동안 검게 덮고, 덮인 상태에서 라우트·데이터 조회·히스토리 복원·레이아웃 재정렬을 마친 뒤 도착 화면의 `coverReady.<화면>` 포트(`UIScreenShellPortsLogic`)가 참이 되면 `APPEARANCE_REVEAL_SECONDS`(0.3초) 동안 걷는다. 덮개가 라우트를 실행한 뒤에는 `UITransitionStatusLogic.IsSwapSettled`가 참이 되어 정비 조회와 히스토리 적용이 덮개 아래에서 진행되고, 입력 차단은 계속 `IsIdle`을 따른다. 정비하기·대원 상세를 보이는 상태에서 다시 세우다 유지된 본부 화면이 잠깐 비치던 문제 때문이다. 포트가 끝내 참이 되지 않아도 덮개의 6초 제한이 화면을 연다. 상세 창이 열린 상태의 정비 렌더는 목록 패스를 건너뛰므로 dim 아래에 보이는 목록 헤더의 대원 수(`MaintenanceDetailLayoutLogic.RenderGalleryCount`)는 상세 렌더에서도 갱신한다. 화면 소유권 불변식과 `TRANSITION_DONE ... immediate=true`를 남기며 미등록 액션은 완료로 기록하지 않는다. 리그 결산 두 화면에서 본부로 복귀하는 `OPEN_PRODUCT_HOME`은 먼저 `IllustratedLoadingLogic.BeginCoveredReturn`으로 기존 전체 화면 `StartupBlackout`을 덮는다. RETURN 모드의 RoutePending은 완전히 검게 렌더된 다음 갱신에서 재발행하는 Navigate 한 번만 이 즉시 경로로 통과시킨다. 내부 메인 복원 후 최소 2회 갱신·0.15초를 대기하고 검은 막을 걷으며 입력은 ILLUSTRATED 소유권으로 차단한다. 기존 시작/던전 일러스트 로딩과 정산 ACK·성장 처리는 변경하지 않는다.

공용 프레젠테이션 기능은 다음 경계를 따른다.

- `UIPresentationMotionLogic`: `SCREEN_ENTER`/`POP_IN`/`PRESS`를 소유한다. `PresentRoot(rootPath)`는 호출자가 결정한 루트만 받아 `UIScreenStateLogic`을 역참조하지 않는다. 모달 `SCREEN_ENTER`는 `OpenExclusive()`가 대상 root를 활성화하기 전에 초기 alpha 0과 scale 1.06을 선적용하고, 전환 reveal 단계에서 원래 alpha·scale로 복원한다. 따라서 완성 화면이 먼저 렌더된 뒤 투명해지는 중간 프레임을 허용하지 않는다. `POP_IN` 대상도 자체 `CanvasGroup`에서 초기 alpha와 시작 scale을 함께 적용한다. 대화 초상화 역할·로컬 패널 흔들림은 `UIPresentationWidgetMotionLogic`(SUPPORT)이 실행하고 MotionLogic은 같은 공개 API로만 위임한다. transform target과 alpha target을 분리하고, child `PRESS`는 scale만 바꾸며 parent CanvasGroup alpha를 암시적으로 걷지 않는다. 실행 중 대상이 사라지면 `AbortMotionKey`가 타이머와 원본 상태를 버리고 죽은 엔티티에 Restore하지 않는다.
- `UIMotionLogic` + `UIMotionPresetCatalogLogic` + `UIMotionPresetData`: 범용 UI 모션의 **단일 공개 진입점**이다. 화면은 `Play(entity, presetId)` 한 줄이면 되고, 수치를 바꿔야 하면 `PlayTuned(entity, presetId, overrides)`로 그 호출만 재조정한다. 모든 preset(재생 채널·duration·delay·easing·from/to scale·from/to alpha·offset·stagger·입력 차단·복원 여부·SFX cue)은 `UIMotionPresetData.csv`가 소유하므로 운영자가 코드를 건드리지 않고 감각을 조절한다. 카탈로그는 채널·easing 화이트리스트와 수치 범위를 fail-closed 검증하고, 코드가 이름으로 참조하는 preset이 하나라도 없으면 전체 publish를 거부한다. `overrides`도 병합 후 같은 검증을 다시 통과해야 한다. 부착형 사용은 `UIMotionComponent`가 담당하며 `.ui` 엔티티에 컴포넌트 하나만 붙이면 진입·닫기 모션이 붙는다. 실제 프레임 적용은 `UIMotionRunnerSupportLogic`, 다단·반복·카운트업은 `UIMotionSequenceSupportLogic`, 화면 순차 교체(`SCREEN_SWAP_OUT` 후 `SCREEN_SWAP_IN`)는 `UITransitionLogic`, 배너·스킬 카드·보상 폭죽 오버레이는 `UIMotionOverlayPresenterLogic`이 각각 소유한다. 폭죽 파티클의 텍스처는 `.ui`에 authored하지 않는다 — `UISpriteParticleComponent`는 엔티티 인스턴스화 중에 `SpriteRUID`를 해석하므로 authored RUID는 월드 스트리밍 중에 요청되어 `RUID(...) is unavailable now`를 남긴다. `.ui`는 `SpriteRUID=""`·`PlayOnEnable=false`로 두고 presenter가 첫 재생 때 `UI.REWARD_SPARKLE`을 대입한 뒤 `Play()`를 부르며, 유지 시간이 파티클 수명보다 짧게 조절되어도 다음 폭죽이 죽지 않도록 숨길 때 `Stop()`으로 emitter를 정지시킨다. `UIMotionComponent`는 `.ui` 엔티티에 붙는 컴포넌트이지만 게임플레이 use case가 아니라 셸 모션을 구동하므로 `class_roles.csv` 역할은 `UIScreenKeyboardInputComponent`와 같은 `UISHELL`이다. `UIPresentationMotionLogic`은 호환 호출부이며 `UIMotionLogic`으로 위임한다. 두 API의 `SCREEN_ENTER`·`POP_IN`·`PRESS`는 같은 프리셋과 `UIMotionRunnerSupportLogic`의 캡처·타이머를 공유한다. 준비 프레임은 원래 자세를 한 번만 캡처하며, 재호출·화면 숨김·대상 삭제·세션 종료 때 정리한다. Reduced Motion 전환이나 타이머 생성 실패는 최종 상태와 입력을 정착시킨다.
- Runner의 두 가지 계약이 겹침 사고를 막는다. (1) `Capture`는 preset이 선언한 **채널만** 기록하고 `Restore`도 그 채널만 되돌리므로, 모션 중에 일어난 무관한 레이아웃 변경을 덮어쓰지 않는다. (2) alpha는 `alphaBase`(현재 alpha가 0이면 1로 대체)에 곱해 적용하므로, 앞선 hide가 alpha 0으로 세워 둔 대상이 이후 모든 fade를 0에 고정하는 상태를 만들지 않는다. `restoreOnFinish=false` preset이 의도적으로 남긴 변위는 `Pending` 원장에 남고 다음 `Cancel`·`Hide` 시 해제한다. `reducedMotion`이면 타이머 없이 종료 상태로 즉시 정착한다. 틱 간격은 `UIPresentationRuleData`의 `UI_MOTION_TICK_SECONDS`가 소유한다.
- `BGMStateLogic` + `BGMTrackData`: 화면 액션을 의미 상태로 변환하고 상태별 복수 MSW 음원, 가중치, 최근 곡 중복 방지와 순차 페이드를 관리한다. 저장된 Master/BGM 설정이 준비되기 전에는 첫 재생을 보류하고, 빠른 연속 route에서도 현재 fade 출력에서 다음 전환을 이어 간다.
- `AudioCueLogic` + `AudioCueData`: UI·결과·조언·몬스터 전투 SFX를 의미 cue key로 재생하고 priority, concurrency group, max voices, cooldown, 실제 점유 시간(`occupancyMs`), cue volume을 중앙 적용한다. 일회음과 owner 기반 loop는 같은 그룹 한도·우선순위를 사용하며 shared RUID를 파괴적으로 중단해야 하는 교체는 거부한다. 서로 다른 cue·그룹·동적 override도 최종 RUID가 같으면 `UIPresentationRuleData.AUDIO_RUID_COOLDOWN_MS`(80ms)·`AUDIO_RUID_MAX_VOICES`(3개)를 공유한다. 무음·제한 초과 요청은 기존 소리의 선점 전에 거부하고, 실제 재생만 공통 간격을 갱신한다. 그룹 소유권과 RUID별 재생 점유를 분리해 `StopGroups`에서 다른 그룹 보호로 남긴 소리도 만료·실제 중단까지 합산한다. `UICompoundButton`의 동적 클릭음도 이 경로를 사용한다. 그 밖의 `.ui` 버튼은 `UIInteractionFeedbackLogic`(UISHELL)이 부팅 때와 화면 전환 뒤 재스캔으로 한 번씩만 배선해 `PRESS` 모션과 이름 기반 cue(`UI_CLICK_BACK`·`UI_TAB`·`UI_CLICK_PRIMARY`)를 붙인다. 전면 캐처(`Backdrop`·`Dim` 등 이름이나 900×600 초과 크기)와 미니게임 버튼은 제외한다. 같은 Logic이 `REQUEST_RESULT`를 구독해 구매·장착·레벨업 성공음을 내고, 배경 읽기가 아닌 플레이어 조작이 거부되면 `UI_ERROR`와 현재 화면 루트의 `UI_ERROR_LIGHT`를 적용한다. 방출 견적(`MarketReleaseQuote`)은 읽기로 취급해 흔들지 않고, 거부 사유를 견적 팝업 본문에 보여 준다(2026-10-09). 최종 음량은 BGM=`MasterVolume × BGMVolume × track.volume × volumePercent / 50`, SFX=`MasterVolume × SFXVolume × cue.volumeScale × volumePercent / 50`(0~1 제한)이고 세 사용자 설정은 `Resources.audioSettings`에 저장한다.

- `BGMStateLogic` + `BGMTrackData`: 화면 액션을 의미 상태로 변환하고 상태별 복수 MSW 음원, 가중치, 최근 곡 중복 방지와 순차 페이드를 관리한다. 카탈로그와 저장된 Master/BGM 설정이 모두 준비될 때까지 첫 재생을 보류하며, 화면 진입·설정 수신·카탈로그 로드 순서가 달라도 마지막 음악 요청을 유지한다. 또한 빠른 연속 route에서도 현재 fade 출력에서 다음 전환을 이어 간다. `BGMTrackData.startSeconds`는 최초 시작 및 반복 복귀 위치(초)다. EXPLORATION=16, NODE_DANGER=5이며 나머지는 0이다. 2026-10-04부터 THEME_FOREST/SNOW/LAVA/RUINS/CANYON 5행은 기존 협곡 음원(7586bf26fa90474fa04bf5d4204c30ce)을 0초부터 공유한다. trackId와 stateKey는 테마별로 유지하며 향후 각 행의 ruid·시작 위치를 개별 교체할 수 있다. `BGMStateLogic`은 0초 곡과 오프셋 곡 모두 상시 활성 `CommonBackgroundUI/BGMSpeaker`의 독립 SoundComponent(Bgm=false)로 재생한다(2026-10-14: SoundService.PlayBGM으로 곡을 교체하면 새 곡이 늦게 들려 상점·전투·보스·던전 진입 BGM이 지연됐다). 0초 곡은 Loop=true로 처음부터 반복하고, 스피커 시작 시 맵에 배치된 엔진 BGM 채널은 StopBGM으로 끈다. 스피커를 아직 찾지 못한 0초 곡만 SoundService.PlayBGM/SetBGMVolume으로 대체 재생한다(`PlaybackBackend`). 음량 0에서 Play를 먼저 요청하고 클립 로드·재생 시작을 확인한 뒤 SetTimePosition으로 이동하여 현재 Master×BGM×트랙 음량을 복원한다. 서비스의 사전 로드만으로 컴포넌트 준비가 끝났다고 가정하지 않으며, 로드 확인 후 Play를 다시 호출하지 않는다. 오프셋 곡은 종료 감지 후 같은 절차로 지정 지점부터 반복한다. UI 참조가 늦으면 경로로 다시 연결하고, 15초 대기 실패 후에는 다음 동일 상태 요청으로 재시도할 수 있다. 대화·관리·소셜은 ApplyState에서 HOME으로 통합하여 화면 이동 중 위치와 진행 중인 페이드를 유지한다. 던전 지도 위에 뜬 즉시 보상창(`REWARD_SUMMARY` + `UIScreenStateLogic.ManualRewardUnderlay`)은 RESULT 대신 `MANUAL_DUNGEON`과 같은 던전 음악을 유지한다(2026-10-14, 채광 보상에서 던전 BGM이 끊기던 문제). 최종 정산·정산 대기는 계속 RESULT다. 사운드 시연도 같은 시작 위치를 사용하며, 정지·선택 변경·세션 종료는 로딩과 반복을 취소한다.
- 사운드 연결(2026-09-30): `UIAudioFeedbackLogic`은 /ui의 기존/추가 컨트롤에 입력음을 연결하고 종료 때 구독을 해제한다. `AudioCueLogic`은 설정 소유자가 확정한 LOADED·LOCAL_CHANGED(loaded=true)만 음량에 반영하고 SERVER_LOADED·SAVE_FAILED 알림으로 재생 준비 상태를 끄지 않는다. 같은 프레임 UI 요청을 우선순위 하나로 합치며 `StopGroups`는 다른 그룹의 shared RUID를 보호한다. `GameAudioPresentationLogic`은 ApplyCue의 착탄 대기 통과 뒤 평타·스킬·상태 및 STACK_PROC 발사/착탄음을 연결한다. AudioCueData.csv는 전체 782행(2026-10-07 정적 조회, 비활성 행 포함)(239개 스킬 × CAST/HIT/PROC 717행, 스킬 고유 음원 186개 포함)이며 원본 Use/Hit와 의미가 맞는 대체음을 명시 배정한다. 회복·정화 및 스택 발사도 스킬 HIT/CAST를 우선한다. `soundCategory`·`sourceLabel`은 청음 필터와 출처 표시에만 사용한다. BGMTrackData는 외모 변경 APPEARANCE를 포함한 20개 상태다. HOME은 기존 관리 곡, APPEARANCE는 이전 홈의 ChuChu LobbyBGM을 재생하고 외모 변경에서 대원 상세로 복귀하면 홈 음악으로 돌아온다. 기존 `BGMStateLogic`만 음악을 재생하며 같은 RUID 전환은 재시작하지 않는다. 탐험은 노드 위험/활동 테마, 보스는 실제 monsterId의 LOTUS/DAMIEN/LUCID/WILL 상태를 사용한다. pause/skip/전투 Stop에서 전투음을 정리하고 서버 요청 결과·새 우편·공지에는 중복 방지 피드백을 낸다. 호스트 회귀와 Maker 청취 검증은 구별한다.
- 전투 노드 입력음(2026-09-30): 전투 노드(NODE)에서는 AudioCueLogic이 UI_CLICK_PRIMARY·UI_CLICK·UI_CLICK_DYNAMIC·UI_HOVER를 요청 시점과 지연 재생 시점 모두 차단한다. 일반 버튼·캐릭터 선택·드래그·위젯 입력음이 전투 연출에 섞이지 않으며, 타격·스킬·보고서 열기 등 의미 효과음은 유지한다. 노드를 벗어나면 일반 입력음이 다시 적용된다. 일반 클릭 2개 cue는 공식 Universal Resource Collection의 Button Click SFX 972843e759204d3e9ad84e7d3fa94f83(0.261초, 점유 262ms; 메이플스토리 원본 BtMouseClick과의 동일성은 미확인)을 사용한다.
- 사운드 시연(2026-10-14): Maker 홈 → 시연 메뉴 → 사운드 시연은 `Navigate("OPEN_SOUND_SHOWCASE")`로 연다. 기존 효과음·스킬·몬스터·BGM 목록과 검색·재생·정지·반복·이전·다음에 음원별 0~100% 정수 슬라이더, ±1 버튼, 50% 복원, 음량 저장·저장 연결을 제공한다. `SoundVolumeData.csv`는 RUID별 `volumePercent`를 저장하며 누락값은 50이다. 50%는 기존 음량 그대로, 51%는 1.02배, 0%는 음소거이며 같은 RUID는 조절값을 공유한다. 기존 cue/track 기준 음량과 개인 master/bgm/sfx는 유지하고 `volumePercent / 50`을 추가로 곱한 뒤 최종 출력을 0~1로 제한한다. 초안은 미리 듣기에만 적용되며 선택·검색·화면 이동 중 유지한다. `StartSoundSimulator.cmd`(기존 `StartArtSimulator.cmd`와 같은 저장 도구)를 실행하고 저장하면 `SoundVolumeEditorLogic`의 Maker 전용 RPC → 고정 로컬 `/v1/sound-volumes` → `SoundVolumeData.csv` 원자 교체와 ACK를 거친 뒤 현재 게임 재생에도 반영된다. 저장한 CSV는 Refresh·재실행·배포 뒤에도 사용하며 공개 플레이에는 편집·HTTP 호출이 없다. 버전 충돌·저장 실패는 초안을 보존하고 저장 완료로 표시하지 않는다. 시연 중 일반 cue/BGM은 멈추고 홈 복귀 시 음악을 복원하며 종료 때는 재시작하지 않는다. 계정 데이터·개인 음량 설정·운영 DB는 변경하지 않는다.

2026-10-06 영입 성공 사운드 확정: 후보 03 오케스트라 팡파르(`612db5a626d04ae194a4de97b6846c52`, 약 3.187초)를 `RECRUIT_BURST`에 적용했다. 두근거림과 편지 찢기 A/B·완료 소리는 유지한다. `StartBurst`에서 박동과 남은 영입 소리를 정지하고, `ApplyRevealContract`에서 카드가 처음 보이는 프레임(t>0)에 모든 등급이 같은 팡파르를 한 번 재생한다. 카드 등장 뒤 펼침·별·서명·도장·반짝임·추가 보상 팡파르를 재생하지 않는다. 건너뛰기·감소 모션도 카드 표시 때 한 번이며, 카드 진행 중 정착 건너뛰기는 재생 중인 팡파르를 중단하거나 다시 재생하지 않는다. 화면 닫기·세션 종료는 영입 소리를 정리한다. 후보 10개의 시연 목록은 유지하며 `Docs/Assets/Recruit_Sound_Candidates_20261006.md`에서 볼 수 있다.
2026-10-15 곡괭이 사운드 후보(시연 전용): 사운드 시연 `공용 > 곡괭이` 탭(2026-10-16부터 `미니게임` 탭)에 후보 10개를 `AudioCueData.csv`의 `MINING_PICKAXE_PREVIEW_01~10`(분류 `MINING_PREVIEW`, 음량 0.55)으로 등록했다. 01~07은 내려찍는 순간의 타격음 후보(01 짧은 금속 내리치기 `d3108d8baab446d1a5f8668e5a3bedf9` 0.26초 추천), 08~10은 진행도 100%에서 광석이 부서지는 파괴음 후보(08 묵직한 파편 `87afe542b3a2443c9a52958628789644` 추천)다. 이름은 `LocaleGeneratedUIData.csv`의 `ui.sound.mining_candidate.NN`·탭 이름 `ui.sound.mining_candidates`, 원본 경로·길이는 `Docs/Assets/AudioCueSources.json`, 후보 목록은 `Docs/Assets/Mining_Pickaxe_Sound_Candidates_20261015.json`에 있다. 2026-10-15 최종 선택: 후보 01을 실제 타격음 `MINING_PICKAXE_HIT`(음량 0.45), 후보 10을 광석 파괴음 `MINING_ORE_BREAK`(음량 0.5)로 등록했다(분류 `COMBAT`, 그룹 `MINIGAME`). `ManualExplorationMiningPresenterLogic.PlayStrikeSounds`가 버튼을 누른 순간이 아니라 곡괭이가 내려찍히는 `StrikeImpactSeconds`(0.17초, `swingT1` 2프레임) 시점에 타격음을 재생하고, 진행도 100%를 채운 타격에서만 광석 파괴음을 함께 재생한다. 채광 타격은 더 이상 `UI_CLICK_PRIMARY`/`UI_NOTICE_BANNER`를 재생하지 않는다(자물쇠는 유지). 시연용 후보 10개는 비교용으로 남긴다.

2026-10-16 자물쇠·화살 사운드 후보(시연 전용): 사운드 시연 `효과음 > 미니게임` 탭(기존 `곡괭이` 탭 이름 변경, 같은 분류 `MINING_PREVIEW`)에 후보 30개를 `AudioCueData.csv`의 `MINIGAME_SOUND_PREVIEW_01~30`(음량 0.55)으로 등록했다. 용도별 5개씩: 01~05 자물쇠 초록 성공 찰칵(01 맑은 금속 클릭 `96b51917b88744599fde8ab50aaf37a3` 추천), 06~10 4번 성공 후 상자 열림(06 잠금 풀리고 삐걱 열림 `405e6cf9822c41c4865b941b296b0c81` 추천), 11~15 성공 알림(11 밝은 완료 알림 `796a7d6af19d4dff8d265bd4f768f21d` 추천), 16~20 실패 시 잠기는 소리(16 뚜껑 닫히며 걸쇠 잠김 `4ed1a941191b49729b888419063ce1d7` 추천), 21~25 화살 발사(21 작은 물체 날아감 `6897f591af3e4d45a1e702360fd654e1` 추천), 26~30 화살 맞음(26 짧은 둔탁한 타격 `ecff42bf15b345c3a569eaca2a6a5c93` 추천). 추천은 이름 끝 ★로 표시한다. 이름은 `LocaleGeneratedUIData.csv`의 `ui.sound.minigame_candidate.NN`, 원본 길이·설명은 `Docs/Assets/AudioCueSources.json`, 후보 목록은 `Docs/Assets/Minigame_Lock_Arrow_Sound_Candidates_20261016.json`에 있다. 게임에는 아래 선택분만 연결했다.

2026-10-16 자물쇠·화살 사운드 적용: 시연 후보 02·09·14·19·22·28을 `AudioCueData.csv`의 게임 cue로 등록했다. `LOCK_CLICK`(02 날카로운 짧은 클릭 `1c3585ad42db40659e3b5ff70bf6a682`, 초록 판정마다), `LOCK_CHEST_OPEN`(09 무거운 상자 긁힘 `c19e8f28190546d0bde2d70e9befa332`, 진행도 100%를 채운 순간), `LOCK_SUCCESS`(14 차임벨 `12b4d94aca704623ac7a62095ac8f621`, 실패하지 않은 자물쇠의 `Finish`), `LOCK_FAIL`(19 짧은 달그락 `103c75883a844cc4abb0663413a9c336`, 무입력 세 번 연속 실패), `ARROW_FIRE`(22 짧은 바람 가름 `6e1ff144b36649a681bad20b84b90625`, 경고 후 화살이 날아가는 순간), `ARROW_HIT`(28 강한 임팩트 `4a09e73ee43d467695cd9e2768ed8d11`, 피격). 상자 열림·성공은 서로 끊지 않도록 동시 재생 묶음을 `MINIGAME_CHEST`·`MINIGAME_RESULT`로 나눴다. 자물쇠 빨강 판정과 무입력 경고는 기존 `UI_NOTICE_BANNER`를 유지한다.
- `IllustratedLoadingLogic` + `LoadingScreenData` + `LoadingTipData`: 최초 실행·확정 탐험 진입만 일러스트를 표시한다. 테마 RUID와 이름 키, 공용/테마별 팁은 데이터로 분리한다. 로딩 배경은 `phoneRuid`(960×540)·`tabletRuid`(1280×720)·원본 `ruid`(1672×941)를 화면 크기에 따라 3단계로 선택한다. 유효 가로폭은 min(ScreenWidth, ScreenHeight×16/9)이며 첫 선택은 1440px 이하 PHONE, 1440px 초과·1840px 미만 TABLET, 1840px 이상 ORIGINAL이다. 표시 중 0.2초마다 크기를 확인하고 약 0.3초 이상 안정된 뒤 PHONE→TABLET는 1560px 초과, TABLET→PHONE은 1320px 미만에서 교체한다. ORIGINAL 승급은 1880px 이상, ORIGINAL에서 축소본으로 전환은 1760px 미만이다(1320px 미만이면 PHONE으로 직접 전환). 새 이미지를 preload한 뒤 교체하며 실패하면 기존 이미지를 유지하고 2초 후 재시도한다. 세션·크기 변경으로 오래된 응답을 무효화하고 팁·진행률·최소 표시시간은 초기화하지 않는다. `UITransitionRouteData`의 기존 preset/loadingMode는 호환 필드이며 일반 화면은 크기와 관계없이 로컬 페이드가 우선한다.
- `AudioSettingsApplicationLogic`: 서버의 `Resources.audioSettings` 읽기·쓰기만 소유한다. 클라이언트 bootstrap 상관관계와 재시도는 `ClientAudioSettingsPersistenceLogic`, 화면 렌더링은 `HeadquartersSettingsSupportLogic`으로 분리한다.
- `DisplaySettingsApplicationLogic`: 서버의 `Resources.displaySettings`(`schemaVersion`, `reducedMotion`, 2026-10-20부터 지도 랜드마크 토글 `mapLandmarks={BOSS,TREASURE,ALTAR}`) 읽기·쓰기만 소유한다. `mapLandmarks`가 없는 저장은 보스 켜짐·나머지 꺼짐으로 읽고, 토글을 바꾸기 전에는 쓰지 않는다. 지도 토글 상태는 `ClientDisplaySettingsLogic.GetMapLandmarks/SetMapLandmarkShown`이 소유하고 `ManualExplorationLandmarkPresenterLogic`은 읽고 바꾸기만 한다. 접근성 값은 `audioSettings`에 섞지 않는다. 클라이언트 적용은 `ClientDisplaySettingsLogic`, debounce 저장은 `ClientDisplaySettingsPersistenceLogic`, 설정 토글 렌더링은 `HeadquartersSettingsSupportLogic`이 담당한다.
- `UIScreenFocusPresenterLogic` + `UIScreenFocusPolicyData`: `ApplyOwner(screen, rootPath)`만 받는다. 현재 owner 화면 내부 Dim만 opt-in 제어하며, 숨긴 이전 owner를 다시 켜는 범용 정책은 없다(M 창이 직전 화면을 숨기지 않고 남기는 것은 `OpenExclusive`의 M 창 underlay가 소유한다). `COMBAT_REPORT`·`RULE_CODEX`·`DIALOG`·`REWARD_SUMMARY`만 `OWNER_DIM` 행이 있다. **Dim의 실제 적용은 프레젠터가 직접 alpha를 쓰지 않고 `_UIMotionLogic:Spotlight(dimEntity, policy.dimAlphaBp / 10000, policy.blockDimInput)`에 위임한다.** 프레젠터는 정책 해석과 경로 결정만 소유하고, 어둡기·입력 봉인·페이드 인은 모션 모듈이 소유하므로 dim이 스냅으로 켜지지 않는다. `Spotlight`는 두 불투명 채널 중 **정확히 하나만** 정책 alpha를 나르게 한다. `CanvasGroup`이 있으면 sprite alpha는 1로 두고 group이 alpha를 애니메이션하며, 없으면 애니메이션할 대상이 없으므로 sprite가 직접 그 alpha를 든다. 두 채널이 함께 곱해져 요청보다 어두워지는 경로는 없다. 그래서 페이드가 가능한 네 모달의 `ScreenRoot/Dim`에는 authored `.ui`에 `CanvasGroupComponent`(`GroupAlpha=1`)가 들어 있다 — 런타임 `AddComponent`로 만들지 않는다.
- `ScreenShakePresenterLogic` + `ScreenShakeData`: 의미 키 카메라 흔들림만 실행한다. 같은 키는 `cooldownMs` 안이면 거부하고, 활성 흔들림보다 우선순위가 낮으면 교체하지 않는다. 전투 연결은 replay hit presenter에서 처치 일격(`HIT_KILL`), 보스 충격, 치명타 순으로 고른다. 같은 presenter의 `PresentImpactWeight`가 착탄마다 공격자 반대 방향 넉백(`PlacementCombatPresenterLogic.StartHitNudge`, 이동 중인 배우는 위치 기록에 합산)을 주고, 강한 타격엔 대상·공격자에 히트스톱(`record.hitStop` 동안 renderer `PlayRate=0`), 아군 피격엔 `COMBAT_ALLY_HIT`, 처치엔 `COMBAT_KILL_IMPACT`와 타격 이펙트 확대 폭발을 더한다. 수치는 `UIPresentationRuleData`의 `COMBAT_*` 행이 소유하고 감소 모션이면 넉백·히트스톱을 끈다. `UI_ERROR_LIGHT`는 `UIInteractionFeedbackLogic`이 거부된 플레이어 조작에만 연결한다.
- `DialogCatalogLogic` + `DialogParticipantData` + `DialogScriptData.speakerSlot`: 선택형 2인 대화 모듈의 좌·우 참여자와 현재 화자 슬롯을 소유한다. 같은 `dialogId`의 LEFT·RIGHT가 모두 활성일 때만 모듈이 켜지고, 한쪽만 활성인 데이터는 거부한다. 현재 `INTRO` 두 행은 비활성이며 `DungeonDialogUILogic`은 구 `Portrait`를 LEFT 단일 초상화 fallback으로 쓴다. 패널 hit area는 `Next()`와 같다.

신규 계정은 환영 안내인 대화를 자동 재생하지 않고 기존 튜토리얼로 바로 진행한다. `DungeonDialogUILogic.QueueFirstLoginIntro`는 저장된 `Resources.introPending` 값과 무관하게 자동 대기와 튜토리얼 차단을 해제한다. 해당 저장 필드는 호환성을 위해 유지하며 자동 대화 때문에 추가 저장하지 않는다. 메인 `GuideButton`은 없다. 운영자 콘솔의 Maker 전용 `intro`(별칭 `intro.play`, `introreset`)는 명시적인 점검용 재생만 지원하며 튜토리얼 진행·지급 세대·캐릭터를 초기화하지 않는다.

- `PowerChangeFeedbackLogic`: 서버 작성 snapshot의 matching power만 before/after로 비교해 비차단 토스트를 띄운다. pending generation을 교체하고 마지막 성공만 표시한다. mutation 실패·버전 충돌·Bridge 없음·fresh Load 실패·snapshot 디코드 실패는 Pending을 지운다. 편성은 소대 멤버만 합산한다. 클라이언트가 전투력을 재계산하지 않으며 Notice FIFO를 막지 않는다.
- `HeadquartersUILogic`은 기존 UI UUID·공개 콜백을 보존하는 화면 facade다. 아래 부품들은 본체를 이름·타입으로 모르며, 본체가 `BuildHeadquartersContext`로 만든 컨텍스트(리터럴 키 getter/setter·고정 핸들·명령 콜백)를 `Install`로 받아 `sessionKey`로 꺼내 쓴다(순환 해소 P4). 내부 화면 전환·상태 문구·런 히스토리는 `HeadquartersNavigationSupportLogic`, 언어·오디오·감소 모션 설정은 `HeadquartersSettingsSupportLogic`, 버튼 수명과 연결 해제는 `HeadquartersLifecycleSupportLogic`, 챔피언십 상태 문구 조립은 `HeadquartersChampionsPresenterLogic`, HOME 리그 순위표 렌더링과 진입·충전 액션은 `HeadquartersLeaguePresenterLogic`이 각각 소유한다. 뒤로가기 방문 기록은 `UIScreenHistoryLogic`이 모든 L 화면에 걸쳐 공통으로 소유한다.
- **원정대 리그(`RootDesk/MyDesk/League/`)는 챔피언십과 분리된 독립 도메인이다.** `ChampionsMatchDomainLogic`/`ChampionsLeagueLogic`을 확장하지 않는다 — 콘텐츠 설계(상시 승강제 12팀 30라운드 vs 운영 일정 12일 토너먼트)와 역할 의존이 다르므로 한 도메인으로 묶으면 두 시스템이 서로의 규칙을 끌어온다. 계층은 `LeagueCatalogLogic`(CATALOG) → `LeagueTeamDomainLogic`·`LeagueScheduleDomainLogic`·`LeagueMatchDomainLogic`·`LeagueSeasonDomainLogic`·`LeaguePromotionDomainLogic`(DOMAIN) → `LeagueTicketPolicyLogic`·`LeagueDungeonSelectionPolicyLogic`(POLICY) → `LeagueApplicationLogic`(APPLICATION)이고, 계정 영구 상태는 `PlayerLeagueComponent`(`League` 저장 도메인), 클라이언트 기본 DTO와 수동/자동 성과 요약은 `LeagueProjectionSupportLogic`, 결산 DTO와 순위 변동 투영은 `LeagueSettlementProjectionSupportLogic`이 소유한다. 클라이언트 진입 표면은 `GameRequestBridgeLeagueLogic`과 `LeagueEntryUILogic`이고, 미확인 경기 정산 표시는 `LeagueSettlementFlowLogic` → `LeagueMatchSettlementUILogic` → (정규 시즌·플레이오프) `LeagueStandingsTransitionUILogic`이 소유한다. HOME의 `HeadquartersLeaguePresenterLogic`은 pending settlement를 자동으로 열지 않고, 사용자가 `OPEN_LEAGUE_ENTRY`로 명시 진입했을 때만 entry snapshot의 `settlement.available`을 보고 flow를 재개하며 returnAction=OPEN_LEAGUE_ENTRY를 기록한다. 자동 탐험의 리그 ACK 완료 콜백은 `SHOW_AUTO_SETTLEMENT`에 기존 job과 `returnHomeAfterAutoAck/continueAfterLeagueAck`를 넘긴다. 비동기 공용 결산 화면 진입의 ResetSession/ShowSettlement 이후에만 자동 job ACK를 시작하여 오래된 PendingLeagueData로 리그를 다시 여는 일을 막는다. 잡 ACK 저장 성공 뒤 성장 큐와 본부 복귀가 이어지며 잡 완료/미수령 기록을 클라이언트에서 삭제하지 않는다. ACK 완료 뒤 단계별 보상 presenter와 호출자 콜백 또는 `returnAction`으로 화면 소유권을 넘긴다. `RegisterStage`는 실패 시 확인 입력을 복구하는 포트다. 연출 예외는 단일 완료 경로로 정리하며, 후속 콜백 예외나 완료 뒤 10초간 결산 화면 잔류는 본부 복귀로 해소한다. 순위 변동 또는 플레이오프 ROUND 표가 있으면 2단계로 이어지고, 둘 다 없으면 1단계에서 ACK한다. 다음 화면 전환 전에 결과 화면을 먼저 닫지 않으며, 완료 콜백과 복귀 액션이 모두 없으면 OPEN_LEAGUE_ENTRY로 돌아간다. Flow는 두 결산 화면의 전역 인스턴스를 직접 호출하지 않는다.
- **리그는 진행 스택을 새로 만들지 않고 기존 탐험 스택 둘 중 하나를 고르되, 편성 소유권은 일반 탐험과 분리한다.** 계정의 일반 탐험은 정규 `squad-01` 하나만 유지하고, 리그 출전 3명은 `SquadDataComponent.specialFormations.LEAGUE`에 별도 저장되어 dispatch ID `squad-league`로만 해석된다. `SquadDataComponent:ResolveDispatchSquad()`가 정규/리그 dispatch DTO를 한 경계에서 반환하므로 manual/auto 탐험의 기존 자격·스냅샷·lock 규칙은 재사용하되 리그가 정규 소대를 덮어쓰지 않는다. 출전 편성 화면의 자동진행 토글이 pendingMatch의 `progressMode`(`MANUAL`/`AUTO`)를 확정하고, 리그는 그 모드에 맞는 화면으로 넘긴다 — `MANUAL`은 `BeginMatch`가 pendingMatch를 저장한 뒤 같은 `RequestStartLeagueMatch`의 후속 단계에서 `ManualExplorationApplicationLogic:StartRun`으로 `squad-league` ActiveRun을 만들고 `OPEN_MANUAL`, `AUTO`는 run을 만들지 않고 `OPEN_AUTO`로 보내 `FacilityJobApplicationLogic`이 `squad-league` 잡·에너지·리플레이를 소유하게 한다. 리그 전용 시뮬레이터나 리그 전용 수동 진행을 새로 만들지 않은 이유는 그것이 두 탐험 스택의 규칙(에너지·정산·리플레이·스냅샷 공개)을 복제하기 때문이다. 최초 정산 훅은 양쪽 claim 경계에 하나씩 둔다: `GameRequestBridgeExplorationLogic`의 `RequestClaimResult`가 `SettleMatch`, `RequestClaimAutoExploration`이 `SettleAutoMatch`를 부르고, 두 진입은 `LeagueApplicationLogic:ResolveSettlementTarget`에서 pendingMatch의 모드와 대조되므로 반대쪽 claim은 채점하지 않는다. 성과 점수 정규화는 `LeagueProjectionSupportLogic`의 `BuildRunSummary`(저장된 수동 CLAIMED run의 기존 공개 투영과 COMPLETE settlement cargo)와 `BuildAutoRunSummary`(자동 잡의 `result.settlement`·`result.report`)가 각각 담당하고, 그 뒤 라운드 해소는 `ApplyMatchSettlement` 하나를 공유한다. 완료된 수동 claim 뒤 누락된 리그 반영은 `GetEntryOptions`가 같은 정산 검증을 거쳐 복구한다. 정상 완료 헤더를 보존한 자동 job의 일반 ACK도 `FacilityJobApplicationLogic:AcknowledgeAutoExploration`에서 정확히 일치하는 열린 AUTO entry에 기존 `SettleAutoMatch` 검증을 적용한다. 결산 실패는 완료 job과 ACK 영수증을 보존하고, 성공 또는 이미 RAM에 결산됐으나 미확인인 같은 job은 League와 PendingJobs 변경을 한 원자 저장으로 확정한다. 완료 ACK 중복·MANUAL entry·무관한 terminal은 재채점하지 않는다. 이 ACK 보완은 정상 헤더 경로만 경제 독립 정적검토에서 조건부 수용됐다. 만료 cleanup이 squad/member snapshot을 제거한 뒤 job mismatch가 무시되어 미결산 job을 삭제할 수 있는 경계는 미해결이며 성장 담당이 보완 검토 중이다. 호스트 fixture와 Maker·실제 저장·재접속·RPC 검증은 NOT_RUN이다.
- **원정대 레벨·경험치**: `PlayerCoreDataComponent.expeditionProgression`의 `level/xp/acknowledgedLevel`을 `ExpeditionProgressionDomainLogic`이 계산한다. 선택 필드가 없는 기존 계정은 Lv1·0 XP·확인 레벨 1로 읽는다. `ExplorationSettlementServiceLogic`은 완료된 수동/자동 결산의 XP 영수증과 PlayerCore를 기존 보상 UoW에 함께 포함한다. `PlayerClientSnapshotProjectorLogic:BuildExpeditionHeader(owner)`는 계정 상태를 공개 DTO로 읽어 전체 스냅샷과 RESOURCE_HUD에 `expedition`을 포함한다(`PlayerDBManagerComponent:BuildExpeditionHeader()`는 호환용 위임). 스냅샷 캐시 비교·저장은 `PlayerDBManagerComponent`가 소유하고 프로젝터는 캐시 키(`BuildClientProjectionSignature(owner)` 등)와 JSON만 만든다. 전체 스냅샷 캐시 키에 PlayerCore 버전을 포함해 이름·마크·XP 변경 시 무효화한다. ActiveRun이 `EPHEMERAL_RUN_V1` 헤더이면 프로젝터는 빈 캐시 서명을 반환하여 전체·부트스트랩 JSON을 요청마다 새로 만든다. 탐험 RAM의 노드·보급·전투 요약과 버전 증가 없는 시계 진행은 저장 aggregate 버전만으로 캐시할 수 없기 때문이다. 영속 탐험은 기존 aggregate 버전 캐시를 유지한다. `ExpeditionHeaderUILogic`은 이 DTO만 표시한다. `PostSettlementGrowthQueueLogic`이 캐릭터 성장 큐 종료 후 `SHOW_EXPEDITION_LEVEL_UP` Navigate로 공용 안내 팝업을 표시하며 확인 시 인증·정수 검증·요청 제한을 적용한 `RequestAcknowledgeExpeditionLevel`로 단조 증가하는 확인 레벨만 저장한다. 클라이언트는 XP나 레벨을 지급할 수 없다.
- **원정대 이름·마크는 리그가 아니라 계정 프로필이 소유한다.** 소유 경계는 `PlayerCoreDataComponent`(저장) → `ExpeditionProfileDomainLogic`(DOMAIN: 트림·길이·금칙어·보유 검증·표시 폴백) → `ExpeditionProfileApplicationLogic`(APPLICATION: 최초 무료 설정 / 이후 이름 변경권 소비, PlayerCore+Resources 원자 UoW commit) → `GameRequestBridgeProfileLogic`(BRIDGE) → `ExpeditionProfileUILogic`(UI)이고, 마크 카탈로그는 `LeagueEmblemCatalogLogic`(CATALOG, `serveronly=false`)이다. UI는 제출 중 `Submitting`과 `ConfirmButton.Enable=false`를 함께 적용하고, Get/Set 응답의 `envelope.clientActionId`가 현재 `PendingRequestId`와 정확히 일치할 때만 상태를 갱신한다. 이벤트 전용 마크는 공개 Client RPC가 아니라 서버의 trusted `EXPEDITION_EMBLEM` entitlement 경계에서만 지급하며, `Resources`의 entitlement 멱등 기록과 `PlayerCore.ownedEmblemIds`를 하나의 UnitOfWork로 원자 저장한다. 리그 저장 도메인에 두지 않은 이유는 이 값이 리그 전용이 아니라는 것이다 — 친구·랭킹·우편·이적시장·DIAMOND 고스트가 모두 같은 값을 읽으므로, 리그가 소유하면 소셜 기능이 리그 도메인을 역참조해야 한다. 리그 쪽은 `LeagueApplicationLogic:ResolveProfile()`로 live 프로필을 읽어 순위표 행에 실을 뿐 복사하지 않는다.
- **공개 스냅샷의 익명 경계는 `AsyncSnapshotLogic:Publish`의 명시적 프로젝션이다.** 팀 단위 identity(`expeditionName`/`emblemId`)는 의도적으로 이 경계를 넘고 대원 개인 식별자는 `ProjectPublicCombatant`가 계속 익명화한다. **Publish는 화이트리스트 방식이므로 `source`에만 담고 반환 테이블에 이름을 쓰지 않은 필드는 오류 없이 조용히 사라진다** — 스냅샷에 새 필드를 실을 때는 반드시 반환 테이블도 함께 고친다.
- 리그 한 경기는 **모드 확정 단계 + 기존 탐험 스택 단계 + 정산 훅**이다. `BeginMatch`는 새 경기에서만 진행권 소모·던전 배정·리그 전용 `squad-league`·`progressMode`를 pendingMatch에 기록한다. 수동은 시작 전에 ActiveRun 슬롯을 검사하고, 그 뒤 별도 `StartRun` 단계가 실패하거나 `payloadJson.run`이 없으면 `AbortMatch`가 진행권을 환불하고 pendingMatch를 해제한다. 자동은 ActiveRun을 만들지 않는다. 열린 pendingMatch의 시작 재요청은 진행권·run을 변경하지 않고 `LEAGUE_MATCH_ALREADY_OPEN`으로 거절한다. entry 조회는 자동 재개 RPC를 보내지 않는다. 같은 접속의 진행은 기존 RAM run/job에서 처리하고, ACTIVE 진행 유실은 몰수하며 완료 정산의 복구·확인은 별도로 유지한다. 신규 진입은 단일 트랜잭션이 아니라 후속 시작 실패 시 보상을 갖는 2단계 경계다.
- `CombatReportProjectorLogic` + `CombatReportUILogic`: 서버 전투 결과를 읽기 전용 표시 모델로 변환하고 독립 `CombatReportUI.ui`에 렌더한다. `HeadlessCombatEffectLogic`은 유효 회복을 시전자 내부 `healingDone`, 실제 보호막 흡수를 보호막 제공자 `protectionDone`에 귀속하며, 공개 `partyStates`에서는 전자를 `healing`으로 내보낸다. 리포트는 가한 피해·받은 피해·지원량 3개 통계를 수치와 파티 내 점유율로 표시한다. 대원 행 왼쪽은 전투 결과 `appearance` 초상화와 그 아래 작은 `displayName`이다. 초상화는 맵 노드 파티 HUD와 같은 얼굴 크롭이며, `PortraitMask`(Mask) 안에 더 큰 `Avatar`를 두고 `PreserveAvatar=None`으로 잘라 낸다. 크롭 치수는 `PartyStatusHudPresentationRuleData.csv`의 마스크·아바타 값을 행 폭에 맞춰 축소해 `build_combat_report_member_row.cjs`가 저작하므로 두 화면의 프레이밍이 갈라지지 않는다. 행에 대원 현재 체력은 표시하지 않는다. 지원량은 `healing + protectionDone`이고, 지원 막대는 회복(초록)·보호막(파랑) 구간을 파티 전체 지원량이라는 같은 분모로 누적하며 행 텍스트에는 지원 총량·총점유율과 회복·보호막 수치만 표시한다. UI는 전투 원수치나 보스 기여도를 새로 계산하지 않는다. 출정 명단·우편·보상 요약·전투 리포트 대원 행·규칙 도감 주제 목록은 `RecycleScrollView`를 쓰고, 상점 페이지 번호는 `UICenteredPagination`(페이지당 상품 6개)을 쓴다. 던전 노드 graph는 RecycleScrollView를 쓰지 않는다. `AutoBattlerPresentationFixtureLogic` 역할은 `FIXTURE`다.
- `AutoBattlerAdoptionCatalogLogic`, `RuleCodexUILogic`, `ContextAdviceLogic`: 도움말·문맥 binding·로딩 팁·SFX·조언 데이터를 클라이언트 카탈로그로 읽는다. 규칙 도감과 전투 리포트는 각각 `OPEN_RULE_CODEX`, `OPEN_COMBAT_REPORT` Navigate 소유권을 사용한다. 규칙 도감의 일반 진입점은 설정 창 [도감 열기](`RuleCodexUILogic.OpenFromSettings`, `returnAction=OPEN_SETTINGS`)다. `RuleCodexCatalogLogic.GetSections()`가 `HelpTopicData` 규칙 주제와 클라이언트 데이터셋 `RuleCodexEntryData`(서버 전용 몬스터·장비·스킬 카탈로그에서 표시용 열만 `tools/msw/builders/generate_rule_codex_data.cjs`로 생성)를 9개 분류로 묶고, `RuleCodexUILogic`이 분류 머리줄 접기/펴기 목록과 본문 조합(스킬·장비 효과 문구는 `SkillDescriptionPresenterLogic` 재사용)을 맡는다. `ManualExplorationUI` 원정 포기 버튼 오른쪽 [도움말]은 2026-10-02부터 규칙 도감 대신 `HelpOverlayLogic:Toggle()`로 한 화면 도움말 오버레이를 연다(`RESUME_MANUAL` 복귀 경로는 호환용). 던전 노드 그래프는 서버 snapshot의 authored `nodeLayout` 좌표를 별도 축소 없이 사용해 develop 기준 간격을 보존한다. `GraphClip`의 사각 `MaskComponent`가 노드·간선·경쟁 소대·파티 마커를 `MapPanel` 안에서만 렌더링하고, `ApplyMapCamera()`는 현재 소대 좌표의 반대 방향으로 그래프 레이어를 이동해 진행 위치를 프레임 중앙에 유지한다. 선택적 `MAP_REPEAT_BACKDROP`가 있는 던전은 같은 카메라 좌표를 `ManualExplorationMapPresenterLogic.ApplyTerrainCamera()`에도 전달하며, 클립 아래 9개의 정사각 배경 타일을 감싸서 재배치한다. 배경 선택은 프레젠테이션 CSV가 소유하고, 반복 행이 없으면 고정 배경을 유지한다. 전투 리포트에는 상시 도감 버튼을 두지 않고 결과에 따른 상황 조언의 자세히 보기만 도감으로 연결한다. 전투 리포트 진입 버튼은 전투 직후 `RewardSummaryUI` 하단이 소유하고, report 닫기는 보존한 확정 보상 payload로 같은 결산창을 다시 검증·복원한다. 조언은 본편 튜토리얼 상태를 변경하지 않는다.
- `RuleCodexUILogic.ContextPanels`: 스카우트·자동 탐험 2개 화면의 창 자식 안내 카드를 `ContextHelpBindingData`로 연결한다. `HelpOverlayLogic:HasScreen(key)`가 참인 화면(SCOUT은 인라인 버튼을 숨기고 공용 ? 버튼, AUTO_EXPLORATION은 기존 버튼이 NATIVE_BUTTON으로 남아 누르면 오버레이)은 도움말 오버레이가 인라인 카드를 대신한다. `HelpTopicData`는 전투 수치·기여도·탈출 규칙 3개와 화면별 규칙 2개로 총 5개이며 binding은 전투 리포트를 포함해 3개다. 안내 열기·닫기는 화면 소유권을 바꾸지 않아 기존 선택을 보존하고 화면 전환 시 닫힌다.
- **광맥·이벤트 테마 장면**: ManualExplorationMapPresenterLogic.ApplyActivityLandscape가 FOREST/LAVA/CANYON/SNOW_FOREST/RUINS 중 하나를 활성화한다. 두 프레젠테이션 CSV의 UI.SCENE_<variant>.<slot> 35키와 공용 addLandscapeStages를 사용한다. 숲·용암·설원 A의 기존 이미지·좌표·크기를 유지하고 설원 B를 시연 탭·실제 장면·카탈로그에서 제거했다. SNOW/GLACIER는 광맥·소대 접근·일반 이벤트 모두 SNOW_FOREST를 선택한다. 협곡은 양쪽 황갈색 암벽 사이의 하늘 공간과 오른쪽 목재 계단·밧줄·해골로 구성한다. 유적은 중앙 회녹색 성채의 전면·탑·층별 돌 띠, 양옆 바위 돌출부, 왼쪽 돌계단·목재 지지대, 오른쪽 아치로 구성한다. 협곡·유적의 8열×4줄 돌무더기 바닥을 제거하고 평평한 윗면 SURFACE 12개와 연속 암반 FLOOR 11개로 교체했다. 암반의 투명 측면은 개별 마스크로 잘라 접합부의 빈틈을 없애고 반전 경계를 맞춘다. 실제 원본 sprite는 투명 마스크 아래 Artwork이며 ApplyLandscapeSprite가 Ground 자식 이름의 슬롯을 읽어 FLOOR/SURFACE를 각각 조회한다. 지면은 장식보다 앞에서 그리며 광맥 y=-310·소대 y=-120과 이벤트/제단 숨김·복원 규칙을 유지한다. 발판은 UI 장식이며 물리 Foothold가 아니다. 채광·소대 접근 진입은 PrepareActivityLandscape에서 현재 Run.dungeonId(없으면 선택한 던전)의 장면을 재선택·활성화하고 발 위치에 발판을 맞춘다. 일반 이벤트·결과의 ApplyEventLayout도 테마를 재선택하며 제단은 숨긴다. MiniGameTestUILogic.StartPractice는 서버 미리보기 theme을 사용하고 종료 시 이전 배경 활성 상태·발판 높이를 복원한다. 채광 타이밍·결과 화면은 ActivityPresenter.ApplyMiniGameBackdrop이 MiniGamePopup의 그림을 투명하게 하고 GameWell·큰 테두리 장식을 숨겨 같은 UI.SCENE_* 배경·발판을 노출한다. 입력 수신·제목·게이지·점수·버튼은 유지하고 다른 미니게임에서는 창을 복원한다. 상세/검증은 Docs/plan/Battle_Mining_Background_RUID_Catalog_20261005.md를 따른다.
- `PresentationAssetVariantCatalogLogic` + `PresentationAssetVariantData`: 클라이언트 플랫폼은 `_ApplicationService:IsMobilePlatform()`으로 판별한다. 양쪽 실행 공간에서 쓰는 `Resolve`와 초기화 로그는 `IsClient()`로 보호하며 서버 조회는 PC 슬롯을 사용한다. 하나의 logical asset key에 PC/mobile RUID 슬롯을 분리하고, 모바일 문제가 있는 키만 데이터에서 교체한다. 공용 상태 그림은 효과용 16종 + 기본 대체용 2종이며 STATUS.*.ICON의 기본 RUID와 두 기기 variant를 함께 갱신한다. 고유스킬 화풍의 32×32 RGBA PNG·둥근 테두리·밝은 내부 배경을 사용하고 바깥 모서리는 투명하게 처리한다. 중심 그림은 큰 단일 사물 또는 흰 인물·굵은 외곽선·2~3단계 명암으로 구성하며 주변 효과를 1~2개 이하로 제한해 32px에서도 구분한다. 상태 행은 같은 iconAssetKey를 공유할 수 있으나 효과 ID와 판정은 독립이다. `icon_policy.json`과 manifest는 활성 원화·생성 문구·별칭·퇴역 RUID를 관리하며 게임 카탈로그는 그림별 사용 효과를 묶어 표시한다. 스킬 아이콘 정본 `master/skill_icons.json`은 전체 고유/몬스터 스킬의 독립 정적 sprite를 소유하며, `Assets/UI/SkillIcons`의 전용 생성 원화도 검사한다. 애니메이션 미리보기는 아이콘으로 허용하지 않는다. `PartyStatusHudSinkLogic.BindReplayUnit` 포트는 공유 보스 SPAWN의 참여 ID를 관찰자 소대의 초상화 슬롯에 연결한다.
- `NotificationBadgeLogic` + `NotificationBadgeData`: 기존 rate-limited tracked 요약과 서버 캐시 push를 본부의 관리·탐험·우편함·목표·이벤트 5개 메뉴에 주황색 점으로 투영한다. `NotificationBadgeProjectionLogic`은 general mail/market mail/objective/auto/facility를 집계한다. 이적시장 결과는 MARKET 탭에서 읽으므로 일반 우편과 함께 `MENU_SOCIAL`에 합산한다. 최신 request ID와 우편·게시판의 접속 내 revision을 확인하여 오래된 응답이 새 알림을 지우지 않게 한다. badge graph는 DOT-only·부모 존재·순환 없음 계약으로 검증하고 같은 source는 overwrite한다.
- 우편 배송·수령·철회의 기존 저장 성공 뒤 `NotificationBadgeProjectionLogic.PushMail`이 hydrated mailbox의 미수령 건수만 수신자에게 보낸다. 중복 건수는 재전송하지 않으며 push 수신은 추가 요약 요청·시장 조회·배송 큐 조회·DB 저장을 하지 않는다. 저장 실패 전 사본은 보내지 않고, 저장된 우편의 공유 큐 ACK만 실패한 경우에도 배지는 갱신한다. 기존 `MAIL_POLL_SECONDS=5`·`MAIL_RECONCILE_SECONDS=30`과 저장/ACK 경계는 유지한다.
- `LiveOpsEventLogic.BuildBoardPayload`는 검증 완료한 runtime event/message 캐시에서 공개 이벤트와 활성 공지 행을 만들고 기존 1초 이벤트 시계에서 변경분만 push한다. 운영 캐시의 `CATALOG_RECONCILE_SECONDS=300`·기존 revision 알림 갱신이 DB 조회를 소유하며 배지 전용 조회·저장 타이머는 없다. `MENU_EVENT/EVENT_BOARD_NEW`는 새 ID 또는 내용·공개 일정 fingerprint가 달라진 항목을 표시한다. Preview→Active 전환·동일 내용 재전송은 확인한 항목을 다시 새 항목으로 세지 않는다.
- `LiveOpsEventBoardUILogic`은 이벤트·공지 목록을 성공적으로 표시한 행만 `BOARD_VIEWED`로 확인한다. 표시할 검증된 캐시가 없는 진입·조회 실패와 이전 방문의 늦은 응답은 확인 처리하지 않는다. 닫힌 동안 받은 최신 행을 보관하고 다시 열 때 먼저 표시하므로 오래된 GetLiveOps 캐시 응답이 최신 목록을 덮지 않는다. 열린 게시판은 push 행을 그대로 표시하여 추가 GetLiveOps 요청을 만들지 않는다. 확인 fingerprint는 사용자가 선택한 접속 중 메모리 보관이며 계정 payload·새 DB 키에 쓰지 않는다. 재접속하면 현재 공개 항목을 다시 확인해야 한다.
- 배지 검증은 `notification_badge_cache_regression.py` 12건과 우편 조회 주기·ACK/저장 실패 5건, 기존 우편 사본 8건·캠페인 13건을 통과했다. 배지 전용 경로의 DB 호출을 금지하고 기존 300초 운영 갱신과 우편 재확인 호출 수를 비교한다. Maker에서는 메모리 검증 입력으로 이벤트 점 켜짐→Navigate 게시판 표시·공지 본문→점 해제→열린 게시판 갱신→닫힌 게시판 재알림과 수신자 대상 우편 count RPC·늦은 응답 거절을 확인했다. 검증용 캐시·플래그·우편 데이터는 복원했다. 게시 환경의 신규 배송 저장을 추가 실행한 결과와는 구분한다.
- `TutorialFlowLogic` + `TutorialStepData`: 21단계 `FLOW_MAIN`이 시작 즉시 첫 탐험부터 첫 탐험 업적 스킬석을 정비 목록 첫 번째 대원에게 장착하고, 시너지 확인 메시지(`SKILL_SYNERGY`, CONFIRM → `OPEN_SCOUT`) 뒤 스카우트 탭에서 첫 스카우트를 보내(`SEND_FIRST_SCOUT`, 신호 `SCOUT_STARTED`) 즉시 완료하고(`FINISH_FIRST_SCOUT`, 신호 `SCOUT_RECRUITED`) 영입 계약서 필름을 읽을(`EXPLAIN_RECRUIT`, `FILM:SCOUT:RECRUIT_INFO`, 신호 `HELP_READ:SCOUT:RECRUIT_INFO`) 때까지 화면·대상 key·성공 신호·locale key 문구를 데이터로 읽는다(2026-10-11). CONFIRM 단계는 `TutorialFlowLogic.ShowConfirm/Confirm`(가운데 패널·전체 dimmer·`ConfirmButton`), FILM 단계는 `ShowFilm`이 `HelpOverlayLogic.OpenHelp`에 화면을 넘기고 `HelpOverlayLogic.Close`의 읽음(TAP/ACTION) 신호로 끝난다. requiredScreen의 `|` 목록은 `TutorialFlowLogic.IsOnRequiredScreen`과 카탈로그 검증이 함께 해석하며, 폐지된 `RETURN_HOME_AFTER_EQUIP`·`VISIT_SCOUT` 저장은 카탈로그 별칭으로 `SKILL_SYNERGY`에서 재개한다. `SCOUT.SLOT_1_ACTION`·`SCOUT.SLOT_1_INSTANT`는 스카우트권 확인창(`FacilityDialog/ScoutPanel/Confirm`)이 열려 있으면 그 [예] 버튼으로 해석되고, `TutorialFlowLogic.IsScoutLessonDone`이 슬롯 상태·버튼 비활성(티켓 없음 등)에 따라 해당 단계를 건너뛴다. `MOVE_NODE`의 기준 대상은 `MESSAGE:MANUAL.NODE_ACTIONS`(`Action1Button`·`Action2Button` 합집합)이고, 이 MESSAGE 패널만 버튼 줄 윗변에서 아래로 야영하기 버튼(2026-10-11 이전 노드 기능 버튼)·식량 바를 덮는다(2026-10-11, 노드를 가리지 않도록). 다른 MESSAGE 패널은 대상 바로 위에 놓는다. 2026-10-11부터 `MOVE_NODE`는 `ManualExplorationMapPresenterLogic.MoveTargetNodes`(렌더된 `NodeVisuals`의 이동 가능 노드)를 읽어 `TutorialFlowLogic.FrameMoveTargets`가 노드마다 복제한 강조 막대로 테두리를 그리고, 대상이 없으면 retry한다. 마지막 단계 뒤 완료 안내는 `UpdateClosingGuidance`가 영입 연출이 닫힌 화면의 ? 버튼을 강조하는 확인 패널로 한 번 띄우며(세션 상태만, 저장 없음), 그동안 `OnboardingPresentationGateLogic.HelpButtonSpotlight`가 `HelpOverlayLogic.ShouldShowButton`의 튜토리얼 숨김을 해제한다. `DISPATCH.MEMBER_LIST`는 보이는 대원 카드(`MemberScroll` ViewPort의 `Item<n>`) 합집합으로 잰다(`TutorialFlowLogic.MeasureTarget`). `UIPresentationFeatureCatalogLogic.IsAllowedTutorialTarget`은 고정 대상과 `OBJECTIVES.CLAIM:`·`MANAGEMENT.CARD:`·`MANAGEMENT.DETAIL:`·`LOADOUT.STONE:`·`DISPATCH.DUNGEON:` 접두 대상, 강조 없이 메시지만 고정 대상에 붙이는 `MESSAGE:<고정 대상>`(TARGET_CLICK 불가, `TutorialFlowLogic.PlaceGuidance`가 배치)을 허용하고, `NONE` 대상은 NAVIGATION 전용 숨은 단계로만 허용하며, expectedAction이 `OPEN_PRODUCT_HOME`인 숨은 단계는 `TutorialFlowLogic.ScheduleReturnHome`이 직접 본부로 복귀시킨다. 동적 대상은 `QuestAchievementUILogic.FindClaimButton`, `MaintenanceDetailLayoutLogic.FindCardEntity`, `SkillLoadoutUILogic.FindTutorialTarget/FindStoneButton`이 보이는 엔티티를 돌려준다. `MANAGEMENT.DETAIL:<characterId>`는 해당 대원을 선택하기 전에는 카드, 선택 뒤에는 우측 퀵 패널의 상세 보기 버튼으로 강조·클릭 바인딩을 옮긴다. id 자리에 `FIRST`를 쓰면 현재 정렬된 갤러리의 첫 대원(`MaintenanceDetailLayoutLogic.Members[1]`)을 가리킨다(2026-10-09, `OPEN_MAGE_DETAIL`). 성공 신호로 `QuestAchievementUILogic`의 `OBJECTIVE_CLAIMED:<id>`와 `SkillLoadoutUILogic`의 `SKILL_STONE_EQUIPPED`가 추가됐다. navigation 단계가 완료되면 다음 단계의 화면 소유권과 비동기 UI target을 데이터의 retry/timeout 규칙으로 재확인하며, 10초 대기 기준을 넘기면 TARGET_WAITING 진단만 남기고 현재 단계를 계속 기다린다. 대상 누락으로 완료·건너뛰기 상태를 저장하지 않는다. 비활성 행은 catalog에서 제외되고 completion mode별 expected action, 중복 step, 순서를 fail-closed 검증한다. 저장·초기 지급은 `GameRequestBridgeTutorialLogic`의 rate-limited tracked request와 `TutorialProgressSupportLogic`을 거치며, 서버가 `grantGeneration`과 step order를 함께 검사해 초기화 전 요청·역행 저장·terminal 회귀를 거부한다. 본부 HUD의 generic `Load`도 같은 세대의 낮은 step order를 `LOAD_STALE_IGNORED`로 거부한다. TARGET_CLICK 완료는 flow·step·grantGeneration의 pending record를 한 번만 소비하며, 클릭 교체·Advance·Skip·reset·End/Begin은 ClearAdvance로 이전 소유권을 해제한다. 예약 실패 0도 같은 완료 경로를 사용한다. 네 조각 dimmer는 alpha 0.32를 사용한다. 2026-10-09부터 표시할 때마다 overlay root를 `UIViewportLayoutLogic.CoverScreen`으로 실제 화면 전체(모바일 안전 영역 밖의 노치·홈 바 띠 포함)에 맞춘다. 대상 영역은 도움말 필름과 같은 `HelpOverlayLogic.LocalRect`(UIGroup까지의 변환 사슬 계산, 불가하면 world corner)로 overlay local 좌표에서 구한다. 메시지 패널은 `TutorialFlowLogic.SafeRect`(TutorialGroup 루트 = 모바일 안전 영역) 안에 놓는다. stretch root의 저장 `RectSize`가 남아 있어도 화면 크기는 `HelpOverlayLogic.SpaceSize`로 읽는다. 크기를 아직 계산하지 못한 프레임에는 dimmer·highlight를 먼저 숨겨 중앙에 기본 10×10 highlight 점이 남지 않게 하고 target retry로 재시도한다. `SkipButton`은 `MessagePanel`의 오른쪽 아래 자식이며 패널 배경 Sprite는 `RaycastTarget=false`라 건너뛰기 버튼만 입력을 받는다. 완료·건너뛰기·현재 step·지급 세대·확인한 첫 진입 카드(`seenCards`)는 Resources aggregate의 `tutorialState`에 저장한다. 온보딩 시작 확인은 아이템을 지급하지 않는다(시작 메소 20,000은 `AccountInitializationLogic`이 `STARTING_GOLD`로 지급). 시작 확인이 실패하면(예: 서버가 운영 스위치를 아직 읽지 않아 `FEATURE_DISABLED`) `UIPresentationRuleData.TUTORIAL_GRANT_RETRY_SECONDS` 뒤 다시 요청한다. 운영 플래그 스냅샷(`GetPriority2Features`)은 `verified`(서버 첫 읽기 완료 여부)를 함께 내려 `FeatureClientLogic.Verified`에 둔다. 첫 로그인 소개 대화는 자동 실행하지 않으며 기존 introPending도 안내 탐험을 가로막지 않는다. 운영자 intro 재생은 확인되지 않은 DIALOG 스냅샷을 기다리고 같은 간격으로 `HeadquartersUILogic.RefreshFeatures()`를 다시 부른다. 서버는 튜토리얼이 `FINISH_FIRST_RUN`을 지나기 전의 수동 탐험(`PlayerRunStateSupportLogic.SupportIsGuidedFirstRun`)에서 `DungeonExplorationRulesLogic.PlaceRestNearStart`로 PORT 하나를 시작 노드에서 `ExplorationNumericRuleData.TUTORIAL_REST_MAX_START_HOPS` 이내의 이동 가능 노드와 맞바꾸고(먼 거리 우선, 히든 보스 기준점 제외), 바뀐 고정 레이아웃으로 지문을 다시 계산한다(`metadata.tutorialRestNodeId`).
- `OnboardingPresentationGateLogic`: 전환 idle·인트로 대화·로딩 일러스트·시작 블랙아웃을 한곳에서 판정해 튜토리얼·첫 진입 카드·도움말 오버레이가 같은 조건으로 대기한다. 데이터 문구가 `ui.`로 시작하면 locale key로 해석한다.
- `FeatureIntroCardLogic` + `FeatureIntroCardData`(PRESENTATION): 화면당 첫 진입 안내 1개의 확인 상태·트리거·저장만 소유한다(2026-10-06). 각 행의 `helpKey`가 `HelpOverlayData` 화면 키를 가리키며, 첫 진입 안내는 그 화면의 도움말 필름을 그대로 보여 준다. UI를 직접 부르지 않고 `PendingCardKeys()`(화면 카드 먼저, 트리거 카드는 올린 순서)·`HelpKeyOf()`(여러 쪽 카드는 지금 쪽의 필름, 2026-10-11)·`HasNextPage()`와 호출자용 `IsCardUnseen()`·`CardStatus()`만 내놓으며(본부 리그 환영 필름은 `HeadquartersLeaguePresenterLogic`이 이 두 질의와 `RaiseTrigger`/`WithdrawCard`로 진입 시점을 정한다), `HelpOverlayLogic`(UI)이 매 프레임 이를 읽어 필름 상태가 `READY`인 첫 카드를 연다. 확인 상태는 Load 스냅샷의 `tutorialState.seenCards`로 받고, 필름을 탭하거나 ACTION 버튼을 눌러 닫았을 때만 `GameRequestBridgeTutorialLogic.RequestMarkIntroCardSeen` → `TutorialProgressSupportLogic.MarkIntroCardSeen`으로 멱등 저장한다(결과 Action `TutorialIntroCard`). 화면 이동이나 설명하던 팝업이 사라져 닫히면 다시 열린다(단 2.5초 이상 떠 있었으면 본 것으로 처리, 2026-10-12). 저장은 서버 확인 전까지 `UnconfirmedSeen`에 두고 `OnUpdate`가 간격·무응답 재전송을 맡는다(요청 큐가 rate limit 초과분을 응답 없이 버리기 때문). 화면이 안정된 뒤 3초 동안 가리킬 대상이 하나도 보이지 않으면 트리거 카드는 확인 표시 없이 대기열에서 빠지고(`WithdrawCard`), 화면 카드는 이번 접속에서만 건너뛴다(`SkipForSession`). 팝업 뒤에서 기다리는 동안(`COVERED`)은 이 시간을 세지 않는다. 안내가 열렸거나 열릴 예정이면 `IsBlockingTutorial()`이 강제 튜토리얼을 대기시킨다. `screen`이 `SCREEN:TRIGGER`인 행은 화면 진입이 아니라 `RaiseTrigger`로 열리고, 그 장면이 읽히기 전에 닫히면 소유자가 `WithdrawTrigger`로 내린다. 탐험 지도는 `MANUAL_MAP/NODE_RENDERED` 프레젠테이션 이벤트만 보내고, `ManualNodeGuideLogic`이 노드 종류별 트리거·첫 이동의 `DUNGEON_TIME` 트리거와 튜토리얼 이동 신호(`MANUAL_PARTY_MOVED`)로 바꾼다. 도착 팝업(`ManualExplorationNodeFunctionChoicePresenterLogic`), 이벤트 창(`ManualExplorationEventPresentationSupportLogic`), 조우(`ManualExplorationEncounterScenePresenterLogic`), 전술행동(`ManualExplorationUILogic`), 전투 배치(`PlacementCombatPresenterLogic`), 약탈 결산(`RewardSummaryUILogic`), 발자국 첫 hover(`ExplorationJournalPresenterLogic.ShowTooltip` → `FOOTPRINT`)·다른 원정대 첫 표시(`ManualExplorationMapPresenterLogic.RenderRivals` → `RIVAL_SPOTTED`, 2026-10-10)·던전 보스 노드 첫 표시(`ManualExplorationMapPresenterLogic.RaiseBossSighting` → `BOSS_SIGHTED`, 2026-10-11)는 각자 자기 장면의 트리거만 올리고 내린다. 필름이나 카탈로그를 직접 부르지 않는다(2026-10-09). 런타임에 생기는 표식(발자국 첫 호버, 다른 원정대 첫 발견)은 `RaiseTriggerAt(trigger, 템플릿 경로, 엔티티)`로 대상 엔티티를 함께 넘기고, `HelpOverlayLogic.ResolvePath`가 `FeatureIntroCardLogic:DynamicTarget(path)`로 읽는다(2026-10-10, PRESENTATION→UI 의존 없음). 새 카드는 `seenCards`에 키만 늘리며 저장 형식을 바꾸지 않는다. `ui/FeatureIntroCardUI.ui`는 숨긴 `CardRoot`만 남은 퇴역 화면이다.
- `HelpOverlayLogic` + `HelpOverlayData`(`ui/HelpOverlayUI.ui`): 화면별 ? 버튼 기준점(ANCHOR)·기존 버튼(NATIVE_BUTTON)·강조 대상(CALLOUT)·누르게 하는 대상(ACTION)·덮개(COVER)와 2026-10-10 추가된 밝은 구멍(LIGHT, 설명 자리 미사용)·글 없는 테두리(FRAME)·다른 구멍 안을 가리키는 글(NOTE)·대상 아래 한 줄 이름(TAG)을 읽는다. 이웃 테두리 구멍은 `HolePaddings`로 마주 보는 여백을 간격의 절반으로 줄이고, 런타임 생성 대상은 숨긴 저작 템플릿 경로를 키로 `FeatureIntroCardLogic:DynamicTarget(path)`에서 실제 엔티티를 찾는다(등록이 없으면 숨긴 템플릿이라 그 행은 건너뛴다). `FilmState`는 공지 팝업이나 COVER 대상이 보이면 `COVERED`(열지 않고 기다림, 열린 필름은 `GONE`으로 닫음), 보이는 대상이 있으면 `READY`, 없으면 `MISSING`이다. ACTION 필름은 전체 화면 `Dim` 대신 구멍 둘레 네 조각(`Catch*`)이 탭을 받아 그 버튼을 누를 수 있게 두고, 누르면 버튼 클릭 hook이 `ACTION`(읽음)으로 닫는다. 글 상자와 닫기 안내는 도움말 UIGroup 루트(모바일 안전 영역) 안에 놓는다(2026-10-09). 한 화면 안의 보이는 대상(최대 8개)을 검은 반투명 필름에서 한꺼번에 밝게 뚫고 금색 테두리를 두르며, 각 제목·설명을 팝업 없이 필름 위 대상 옆에 직접 쓰고 화살표로 잇는다. 탭하면 닫힌다(2026-10-06, 단계 넘김 폐지). 필름은 구멍 둘레를 각진 단색 타일 48개(`Shade/TileN`)로 덮는다. 설명은 다른 설명과 40px, 다른 강조 대상과 18px, 자기 대상과 10px 이상 떨어진 자리를 아래·오른쪽·위·왼쪽 × 세 거리 × 세 정렬 × 두 폭(420/330) 순으로 찾는다. 화면의 15% 이상인 큰 대상은 자기 대상 안에 먼저 쓰고 글 뒤에 필름 띠를 깐다. 빈자리가 없으면 겹침이 가장 적은 자리에 두고 `DE-HELP LABEL_CROWDED`를 남긴다. `targetPath`의 `|` 다중 경로는 보이는 대상들의 합집합 영역으로 강조한다. ? 버튼은 같은 필름을 다시 보는 기능이며 첫 진입 상태를 바꾸지 않는다. 화면 소유권을 바꾸지 않는 비소유 레이어이며 화면 변경·전환 시작 시 닫힌다.

`CombatReportUI.ui`와 `RuleCodexUI.ui`는 각각 canvas `GroupOrder` 28·29의 독립 모달 파일이며 공용 오버레이와 파일을 공유하지 않는다. `MotionOverlayGroup.ui`는 authored order 34의 독립 공용 오버레이다. `TransitionGroup.ui`와 구형 전환 스타일/오버레이 실행부는 제거했으며 현행 전환은 `UITransitionLogic`의 순차 화면 교체와 `UITransitionStatusLogic`을 사용한다. `TutorialGroup.ui`는 스킬 장착 단계가 `SkillLoadoutUI`(39) 위에 보이도록 GroupOrder 40이며, `FeatureIntroCardUI.ui`(43, 2026-10-06부터 숨긴 퇴역 루트)·`HelpOverlayUI.ui`(44)가 그 위에 있다. 공지 팝업·토스트는 `UIPresentationOverlayOrderLogic.EnsureGlobalOrder()`가 게임 화면보다 앞에 유지한다. Maker Play에서는 클릭을 받지 않는 `MakerSystemOverlayUI` 친구·더보기 이미지가 그 위에 유지되며, 출시 환경에서는 기본 숨김이다. 기존 `NotificationBadgeGroup.ui`는 자식이 없는 비활성 루트로 남기고 알림 점은 본부 버튼이 소유한다. `MotionOverlayGroup`은 `UIMotionOverlayPresenterLogic`이 소유하는 얇은 알림 배너(`Banner/Bar`), 스킬 사용 카드(`SkillCard/{Frame,Portrait,Name}`), 보상 폭죽(`RewardBurst`)만 담는다. 토스트 큐와 수명·중복 정책이 다르므로 `ToastGroup`을 재사용하지 않고 별도 루트를 둔다. 기본 배지는 14×14 무광 주황색(`#F28C28`) PolygonGUI 원이며 숫자 Text 컴포넌트를 갖지 않는다. 본부의 관리·탐험·우편·목표·이벤트 버튼은 동일한 28.6×28.6 `ThemeDot` 이미지 자식과 우상단 (-14, -12) 부모 오프셋을 사용하며 기본 PolygonGUI 렌더러를 끈다. 크기·색상은 `tools/msw/builders/patch_notification_badges.cjs`가 관리하며 반사광·그라데이션·그림자를 사용하지 않는다. 각 점은 `HeadquartersUI.ui`의 해당 버튼 아래 `NotificationBadge` 자식이며 오른쪽 위 8px 안쪽에 고정한다. 버튼·상위 화면의 Enable, CanvasGroup 페이드와 렌더 순서를 상속하므로 화면 전환·탭 변경 때 함께 사라지고 복귀 때 함께 나타난다. `NotificationBadgeLogic`은 알림 건수만 갱신하며 별도 전환 타이머나 월드 좌표 추적을 사용하지 않는다. 세 그룹은 기존 content(최대 27), popup(50), toast(60) 계층 사이에서 동작한다. `RewardAcquireUI.ui`(43)는 아이템 획득 공통 오버레이이며 `RewardAcquireOverlayLogic`(UISHELL)이 큐·입력·수명을, `RewardAcquireCardPresenterLogic`(PRESENTATION)이 카드 구성과 매 프레임 연출을 맡는다. `RecruitRevealUI.ui`(43)는 새 대원 계약 연출이며 `RecruitRevealUILogic`(UI)이 소유하고 도입부는 `RecruitRevealIntroPresenterLogic`, 계약서·정보 패널은 `RecruitRevealContentPresenterLogic`(둘 다 PRESENTATION)이 그린다. 계약 연출은 획득 오버레이가 열려 있거나, 첫 진입 안내 카드·도움말 오버레이가 화면을 차지하는 동안(공용 `OnboardingPresentationGateLogic`의 `IsIntroBlocking`·`HelpOpen`, 카드·도움말 소유자는 직접 참조하지 않음) 기다리고, 획득 오버레이는 계약 연출을 참조하지 않는다(의존 순환 방지). 둘 다 열 때 형제 순서를 올린 뒤 `EnsureGlobalOrder()`를 다시 불러 공지 팝업·토스트가 그 위에 남는다. 호출부(우편함·임무/업적·던전 즉시 정산·상점·리그 상자)는 지급이 확정된 항목만 `Show`/`ShowDelayed`로 넘기며 오버레이는 지급하지 않는다. 카드 구성 실패는 false로 반환하고 프레임·입력 예외는 active/가림 루트를 먼저 해제한 뒤 정리를 시도한다. 다음 보상 큐는 유지하며 지급·영수증을 재처리하지 않는다. 계약 연출은 스카우트 수령 성공 뒤 `FacilityManagementUILogic.ShowScoutReveal`이, 이적시장 낙찰 대원은 우편함 MARKET 탭에서 받기를 누르면 서버 `TransferMarketApplicationLogic.ClaimMarketAcquisition`(`SyncEntitlementsClaiming`)이 가져오기를 저장·ACK한 뒤(2026-10-10) `RecruitArrivalPresentationLogic.PushArrivals`(서버→소유자 클라이언트 `DeliverArrivals`)로 넘긴다. 뒤로 가기는 `UIScreenDismissLogic.Back`이 화면 처리 전에 `back.overlay` 포트(계약 연출 → 획득 오버레이 순)를 먼저 물어 열린 오버레이만 닫는다. Wood Reference UI는 이 계층 도입 대상에서 제외하고 유지한다.

`FeatureIntroCardLogic`의 읽음 저장은 카드마다 최초 ID를 보존한다. 정상 ACK에는 추가 조회가 없고, 응답 유실·SAVE_FAILED에는 원 요청 metadata를 한 번 구독하며 새 ID로 다시 저장하지 않는다. 정확한 `RequestMarkIntroCardSeen` 저장 확정 또는 서버 seenCards=true로만 완료 처리한다. 명시적인 일시 admission 거절만 같은 ID로 총3회 이내 전송한다. 공통 UIWait가 2초/10초 지연을 관측하지만 로컬에서 닫은 카드·후속 화면 이동은 멈추지 않는다. 선행 저장이 미확정이면 다음 카드 저장은 메모리에서 보류하며, 기존 `tutorialState.seenCards`와 구버전 저장 형식은 유지한다.

`DungeonDialogUILogic`의 Start/Next/Choice는 동일 방문의 요청 ID로 응답을 대조하고 공통 2초 deadline에 대화 overlay를 닫는다. 현재 `DialogFlowLogic.AdvanceForUser`는 transient 노드만 바꾸며 선택지 보상을 지급하지 않는다. 따라서 자동 재전송이나 계정 재조회 없이 대화 방문을 종료하며, Cancel 전송 예외도 로컬 복귀를 막지 않는다. 서버의 기존 INTRO 표시 기록은 저장 복구 경계에 남고 임의로 되돌리지 않는다. 운영자 INTRO 재생의 feature flag 미확인도 2초 뒤 안내 대기를 해제하여 튜토리얼을 계속 진행한다. 새 방문·종료 뒤 이전 callback은 현재 대화를 닫지 못한다.

`ManualRuntimeRecoveryLogic`은 deferred `MANUAL_DISPATCH`가 이미 확정한 원 runtime의 활성화만 담당한다. 정상 publish에는 새 DB 호출과 복구 기록이 없다. publish false/예외에는 원 header 문자열·draft/token·인증된 요청 ID를 RAM에 보존하고 기존 business continuation 스케줄러로 재개한다. 이미 공개된 같은 runtime의 진행은 되돌리지 않는다. 리그 입장은 원 pendingMatch의 started 표시까지 끝낸 뒤 `MANUAL_RUNTIME` 완료를 전달한다. 완료 metadata는 원 subscriber와 이후 read-only 확인에서 읽을 수 있고 다른 진행 중 요청의 staged 결과를 덮지 않는다. header/token/owner 불일치는 자동 재생성을 중단하고 범위를 제한한다. 추가 계정 저장/차감/ID/영수증 형식은 없으며 ROLLFORWARD·RECHECK OFF는 보존한 후처리의 실행만 멈춘다.

`AutoRuntimeRecoveryLogic`은 `AUTO_DISPATCH`의 PendingJobs/Resources deferred commit 뒤 런타임 활성화만 재개한다. 원 job/token/session·장비 예약과 해당 job의 header를 보존하며, 다른 PendingJobs 행이나 이미 진행한 runtime을 되돌리지 않는다. 새 job·seed·에너지 차감·보상 계산을 반복하지 않고, 정상과 일반 runtime 복구의 추가 계정 Get/Set은0이다. 원문/owner가 바뀌면 해당 업무를 requiresRepair로 남긴다. 완성 후 원 표준/연습 출정의 metadata와 `AUTO_RUNTIME` 알림만 전달하고 UI는 같은 ID의 현재 상태를 읽는다. optional 공개 snapshot은 정상처럼1회만 시도한다. 이 복구는 저장 형식이나 기존 RAM-only 종료 손실 정책을 바꾸지 않는다.

### 리그 충전의 저장 경계

`LeagueApplicationLogic:RechargeTicket`은 기존 `PersistenceUnitOfWorkLogic`에 `League`와 `Resources`를 함께 참여시킵니다. 진행권 증가·일일 충전 횟수·재화 차감·기존 지급 영수증을 한 번에 저장하고, 실패 시 두 aggregate의 payload/cache를 함께 복원합니다. 같은 충전 action의 영수증 검사는 한도 판정보다 먼저 수행하므로 재요청이 무료 추가 지급이나 거짓 한도 오류를 만들지 않습니다. `PlayerLeagueComponent:PushSeasonHistory`의 최근 기록 보존은 저장 key의 문자열 순서가 아니라 시즌 번호의 숫자 순서를 사용합니다.

### 리그 경기 정산의 식별·복원 경계

`LeagueApplicationLogic:SettleMatch`는 바깥 ActiveRun 상태와 run이 모두 CLAIMED이고 `run.settlement.state == COMPLETE`이며 cargo가 존재할 때만 pendingMatch의 최초 진입 action·소대·던전·대원 순서를 대조해 정산합니다. 점수 입력은 저장된 run의 기존 `BuildClientRun` 투영과 완료된 settlement cargo입니다. 축약된 중복 claim 응답에 cargo가 없어도 최초 정산과 같은 자원·토큰 점수를 사용하며, 클라이언트에 private settlement를 추가 공개하지 않습니다. `SettleAutoMatch`는 완료 job의 같은 계약과 시작 시각·이미 반영된 job ID를 확인합니다. 재접속 시 압축된 job에서 대원 정보가 사라졌으면 서버 `dispatchStorageKey` 아카이브로 복구하며 현재 편성을 대신 사용하지 않습니다.

`ApplyMatchSettlement`는 순위·진행 중 경기 해제·결산 대기 상태를 `PlayerLeagueComponent:Store`로 반영합니다. 수동 claim 저장 뒤 League dirty 상태가 저장되기 전에 종료되어 이전 pendingMatch와 CLAIMED run을 다시 불러오면, 명시적 리그 입장의 `GetEntryOptions`가 `EnsureSeason` 전에 같은 `SettleMatch` 검증으로 결산 대기를 복구합니다. 보상 지급·진행권 소비·새 run 생성은 반복하지 않습니다. HOME의 `GetSnapshot`은 이 복구를 실행하지 않으며 열린 경기의 `BeginMatch` 거절 조건도 유지합니다. `AcknowledgeSettlement`는 League UoW 저장 성공 후 ACK를 반환하며, 실패 시 결산 대기 상태를 복원합니다. claim과 리그 입장에는 별도 동기 저장을 추가하지 않습니다. 다만 새 수동 탐험의 `StartRun`은 사전 검증 후 `PreserveClaimedRunBeforeDispatch`로 이전 CLAIMED run에 연결된 미확인 리그 정산을 복구·저장한 뒤 새 run을 만듭니다. 이미 메모리에서 복구된 pendingSettlement도 `lastSettledRunId`가 현재 완료 run과 일치하면 먼저 저장합니다. 이 저장이 실패하면 새 run을 만들지 않고 완료 run과 결산 대기를 유지합니다. 네이티브 저장 결과가 불확실한 경우에는 기존 계정 차단과 재접속 재로드 규칙을 따릅니다. 보상과 리그 상태 전체를 단일 트랜잭션으로 묶은 것은 아니며, 실제 프로세스 종료·재접속 검증은 별도로 필요합니다. `BeginMatch`/`AbortMatch`의 2단계 진입 계약도 유지합니다.

## 3. 적용된 디자인 패턴

- **Application Service**: 한 사용자 행동의 순서와 실패 계약을 한곳에 둡니다.
- **Unit of Work**: 여러 플레이어 도메인의 mutation을 `PersistenceUnitOfWorkLogic`으로 묶습니다. 일반 commit은 변경된 참여 key만 `SaveDomainsAtomicAndWait`로 저장하고, 유료 영수증은 기존 전용 원자 저장을 사용합니다. `atomic`·`saveAll` 옵션은 없습니다. 독립 dirty 자동 저장의 Batch 경계는 유지합니다. 실패 시 참여자의 `RestorePayload`로 메모리를 복원하며, 저장 결과가 불확실하면 기존 SaveCoordinator가 후속 저장을 차단합니다. 메모리 rollback만으로 서버 저장 취소를 보장하지 않습니다. 은퇴 공적 기록 쪽 키처럼 도메인이 아닌 보조 키는 `commitOptions.archiveWrites`(`{key, raw}` 목록)로 넘기며, `SaveDomainsWithArchiveAndWait` → `PersistenceHooksLogic.SaveArchive` → `PlayerSaveCoordinatorComponent.SaveArchiveAndWait`가 변경 도메인과 같은 원자 트랜잭션에 추가한다. 변경 도메인 없이, 또는 유료·운영 영수증·`forceSave`·`deferKeys`와 함께 쓰면 `PERSISTENCE_ARCHIVE_COMMIT_INVALID`로 거절하고, 코디네이터는 도메인 키·묶음 앵커와 겹치거나 100자·저장 한도를 넘는 키를 `ARCHIVE_WRITE_REJECTED`로 거절한다. 크레딧 최적화로 `Commit`은 `commitOptions.deferKeys`를 받아 해당 변경 키를 dirty로만 표시하고, 10분 주기 dirty flush(`PERIODIC_5M_SERIALIZED`, `AUTOSAVE_INTERVAL_SECONDS=600`, 비트랜잭션 `BatchSetByInfoAndWait`) 또는 `UserLeave` flush가 영속화합니다. 사용처는 수동·자동 출정(헤더·입장비·잠금 전부), draft 없는 세션 내 수동·자동 정산, 퀘스트/업적 fact drain·append, 부스터 없는 레벨업입니다. 유료 영수증·운영 영수증·부스터·상점·우편·거래·장비 조작 commit은 defer하지 않습니다. 퇴장 시 이탈 정리(`EPHEMERAL_LEAVE_ABANDON`)도 defer해 남은 dirty 도메인과 함께 `USER_LEAVE` 원자 저장 한 번으로 씁니다(두 번째 저장이 퇴장 중 끊겨 앞선 보상이 사라지는 것을 막음). MSW 서버 비정상 종료로 퇴장 저장이 실행되지 못하면 마지막 저장 이후 최대 10분의 해당 변경이 비용과 함께 사라질 수 있으며 중복 지급은 생기지 않습니다. 30초 탐험 체크포인트 타이머는 제거했습니다.
- **Repository/Catalog**: 운영 데이터는 typed UserDataSet이 소유하며 Catalog가 원자적으로 검증해 게시합니다.
- **Ports and Adapters**: 공유 이적시장·연맹·시즌 Storage는 raw state와 CAS token만 처리합니다. 업무 명령과 재시도 판단은 Application/Domain에 남습니다.
- **시장 대원 생성·이전**: `TransferMarketLogic.BuildDailyCharacter`만 신규 시스템 대원의 스킬 구성을 결정한다. 이전 레벨 상한 +1부터 현재 상한까지 생성하고, 고유스킬은 각 차수의 `RollGeneralUniqueSkill`로 하나씩 추첨하며 일반스킬 슬롯 5개는 비운다. 구형 방출 매물의 낙찰·영입 `SanitizeTransferCharacter`에는 이 생성 규칙을 적용하지 않아 기존 획득 목록·장착 선택·일반스킬 슬롯·숙련도·전승 정보를 보존한다. 2026-10-21부터 방출 대원은 시장에 올리지 않으므로 신규 매물은 이 함수가 만든 시스템 대원뿐이다. 저장 스키마·ID·입찰 중 스냅샷은 변경하지 않는다.
- **Infrastructure Policy Catalog**: GlobalDataStorage 이름·상태 key·CAS 한도는 `SharedStoragePolicyData` 한 곳에서 관리하고 `SharedStoragePolicyCatalogLogic`이 엄격히 검증합니다. `TransferMarketStorageLogic`은 이 정책만 아래 방향으로 읽으며 `MarketCatalogLogic`이나 시장 Domain을 참조하지 않습니다. 저장소 이름 또는 `MARKET_STATE_KEY` 변경은 기존 데이터 이관을 동반해야 하고, DataStorage 결과 코드 `1000002`/`2000000`은 운영값이 아닌 MSW 프로토콜 계약이므로 코드에 유지합니다.
- **Strategy/Policy**: 성격, 성장 방침, 탐험 규칙 같은 교체 가능한 계산을 Policy/Rules로 분리합니다.
- **Versioned Deterministic Strategy**: `DeterministicRandomLogic`의 `LegacyCharacter*V1`은 저장 seed를 다시 같은 결과로 만드는 불변 알고리즘 계약입니다. 캐릭터 Catalog는 알고리즘 계수를 복제하지 않고 이 Strategy에 위임하며, 부위별 salt·offset·확률 분모는 범위와 `ruleKind`를 가진 `CharacterGenerationRuleData`가 소유합니다. `COMPATIBILITY_LOCKED` 행은 min=value=max와 V1 fingerprint를 모두 통과해야 합니다. 계수를 조정값처럼 CSV로 옮기거나 기존 V1을 수정하지 않고, 변경 시 새 버전 메서드·fingerprint와 migration을 함께 추가합니다.
- **Projector**: UI는 aggregate 전체가 아니라 화면용 DTO만 받습니다. Entity, Component, function은 DTO에 넣지 않습니다.
- **Observer/Event Bus**: Bridge와 캐릭터 메타 응답은 `UIPresentationEventBusLogic`의 `REQUEST_RESULT`/`CHARACTER_META_RESULT` topic으로 발행합니다. 화면은 전역 sequence를 polling하지 않고 topic/operation을 구독하며, 수동 탐험처럼 동시 요청 가능성이 있는 흐름은 `clientActionId`, 탐험 시작 경로는 `requestContext`까지 확인합니다. `audit_release.cjs`가 UI의 `ResultSequence`/`ClientSequence` 재도입을 차단합니다.
  `REQUEST_RESULT`의 바깥 JSON 봉투는 동일 action·payload 문자열에 대해 마지막 한 건만 해석해 재사용합니다. 각 구독자에게는 중첩 `requestContext`까지 복사한 별도 table을 돌려주고, 큰 `payloadJson`은 불변 문자열로 유지합니다. 요청 ID 검증·topic 필터·내부 payload 해석은 기존 화면의 책임이며, `OnEndPlay`에서 캐시를 해제합니다.
  `OperatorWorkspaceUILogic.OnWorkspaceResult`는 운영 작업 8종의 action과 비어 있지 않은 대기 요청 ID를 먼저 확인하고, 봉투의 `clientActionId`까지 일치할 때만 내부 본문을 해석합니다. 따라서 `GetDispatchData` 등 다른 화면의 응답이나 오래된 운영 응답을 중복 해석하지 않습니다. 본문이 없는 실패 응답은 서버 오류 코드로 처리하며, 성공 응답의 잘못된 본문은 기존 `RESULT_PAYLOAD_INVALID` 진단을 유지합니다. `tools/msw/tests/ui/operator_workspace_result_regression.py`의 로컬 Lua 회귀 7개로 필터·오류 처리·정상 운영 응답을 검증했으며 Maker 빌드/Play 검증과 구분합니다.
- **Client polling policy (F5)**: 서버 상태 조회는 **topic/이벤트 우선**입니다. `_TimerService:SetTimerRepeat`으로 서버 요청(`_GameRequest*`·Bridge `Request*`)을 반복 발신하는 경우만 “서버 요청 폴링”으로 간주하며, `tools/msw/polling_allowlist.csv`에 `className,method,reason,note`로 등록해야 합니다. 감사기(`POLLING_UNREGISTERED` / `POLLING_ALLOWLIST_STALE`)는 `SetTimerRepeat(self.<method>, …)` 콜백이 (최대 5단계 추적으로) 서버 요청에 도달하는지 검사합니다. **클라이언트 내부 애니메이션·연출·카운트다운 표시용 타이머는 폴링 규칙 대상이 아닙니다.** 등록된 허용 예: `ManualExplorationUILogic.Poll`(요청 타임아웃 복구용 `RequestLoadCached`). 자동 탐험은 예약 완료 시각·카운트다운 및 이에 따른 조회 타이머를 제거했으며 `AutoExplorationUILogic.Poll`은 리플레이 재생만 갱신한다.
- **Facade**: 큰 기존 API를 한 번에 깨지 않고 얇은 호환 표면으로 유지합니다. 새 코드는 Facade가 아니라 명시적인 Domain/Application을 호출합니다.
- **Presentation Facade**: `.ui` UUID와 기존 공개 메서드는 `*UILogic`에 유지하되, facade가 바인딩 context를 만들어 Formation/Motion/Cue leaf presenter로 전달합니다. leaf는 facade 전역을 참조하지 않으며 데이터 조정값은 client-safe typed catalog에서 읽습니다.
- **MiniGame Test Boundary**: `MiniGameTestUILogic`은 Maker HOME의 테스트 선택·스탯 설정·결과를 소유한다. `OPEN_MINIGAME_TEST`와 `START_MINIGAME_TEST`는 각각 `MINIGAME_TEST`(새 M 창)와 `MINIGAME_TEST_RUN`(기존 수동 UI)으로 라우팅한다. 클라이언트는 `GameRequestBridgeSessionLogic.RequestCalculateMiniGameTest`를 호출하며, 서버는 소유 Bridge·bounded envelope·정수 경계·계정 FIFO·함수별/총량 rate limit을 통과한 Maker 플레이 요청만 `TestingFixtureRunnerLogic.BuildMiniGameTestPreview`의 ServerOnly 계산으로 전달한다(2026-10-11: Maker 테스트 계정은 운영자 명부에 없어 `FEATURE_ADMIN` 검사가 모든 요청을 조용히 버려 미리보기가 시간 초과됐다. 읽기 전용 합성 계산이므로 `IsMakerPlay`·`IsPublishedPlay` 검사로 대체하고 거부 시 `DE-MINIGAME_TEST REJECTED`를 남긴다). 중립 3인 스냅샷에는 실제 ResolveMiniGameEnvelope를 적용한다. 결과는 같은 플레이어의 `GameRequestBridgeComponent` 클라이언트 수신함으로 돌아오며 UI는 request ID가 일치하는 응답만 소비한다. 현재 화면 검사로 늦은 응답을 무시한다. 테스트 완료는 Controller에서 로컬 결과로 분기하고 SendCommand도 차단한다. 화면 이탈은 기존 ResetSession으로 타이머를 정리하고 임시로 숨긴 UI 상태를 복원한다.
- **Run 재개 검증**: `PlayerRunStateComponent`의 직렬화·재수화는 준비 표식도 보존하므로, `ManualExplorationRunDomainLogic.EnsureGraphSchema`는 `runtimeGraphSchemaReady`와 현재 노드 기능 규칙 v3를 함께 확인합니다. 구버전은 `EnsureNodeFunctionCooldownSchema`에서 고정 활동 토큰/전투 키와 점유자를 대조하고, 미지원 버전은 기존 수동 명령의 `RECOVERY_REQUIRED`로 전달합니다. `ApplyCommand`는 정규화 이후 다른 검증이 실패해도 원본 Run에 사본을 게시하지 않습니다.
  자동 탐험의 `CreateFrozenSession`도 동결 메타데이터 적용 후 `EnsureGraphSchema`의 반환을 확인합니다. 스키마 거절은 `RECOVERY_REQUIRED`로 반환하여 부분 Run을 성공 세션으로 노출하지 않으며 첫 행동을 차단합니다. 현행 출정은 작은 Ephemeral 헤더·비용·대원 제한 commit 성공 후 초기 세션을 Player Entity RAM에 게시합니다. 진행 체크포인트 writer는 제거되었습니다.
  현재 `LiveAutoExplorationApplicationLogic.Execute`의 `AUTO_LOAD`는 같은 접속의 권위 RAM을 조회합니다. 진행 중 헤더에 대응하는 RAM이 없으면 `EPHEMERAL_RUN_NOT_AVAILABLE`로 실패하며 집계 초기화·재시뮬레이션·빈 데이터 저장을 실행하지 않습니다. durable terminal/settlement는 기존 정산 복구 경로로 처리합니다. 제거된 `Initialize`·`LoadSession`을 현재 진행 경로로 해석하지 않습니다.
  분할 본문을 읽는 `ExplorationCheckpointStorageLogic.Load`는 재조립 이후 Payload/TextKey 코덱과 JSON 해석의 예외를 `CHECKPOINT_INVALID`로 변환합니다. 명시적 코덱 거절 코드는 유지하며, 실패 때문에 원본 청크·참조를 삭제하거나 부분 후보를 게시하지 않습니다. 같은 반환 계약을 사용하는 `AutoSnapshotRetentionLogic.LoadArchive`도 실패한 상세 본문 대신 기존 nil 결과를 반환하고 manifest를 보존합니다.

- **Manual Presentation Boundary**: `ManualExplorationUILogic`은 요청·화면 생명주기만 조정하고 RequestViewPolicy, MapViewPolicy, MapPresenter, ActivityPresenter에 위임합니다. 이 지도·활동 leaf들은 facade를 역참조하지 않으며 `ManualExplorationPresentationCatalogLogic`의 방어적 DTO만 읽습니다. 자물쇠의 60px 색 띠·황동/청록 UI는 `ManualExplorationLockPresenterLogic`이 소유합니다. `PrepareRing`은 픽셀별 각도를 캐시하고 `DrawDial`은 시도 사이에만 원형 거리로 색을 갱신합니다. 2026-10-15부터 `ManualExplorationMiniGameTimingLogic.ClassifyZone`은 `LOCKPICK`에서 `ZONE_GREEN_EDGE_PERCENT` 안쪽만 `GREEN`, 나머지는 `RED`로 판정하고(파랑 한 번 개방·노랑 없음), `PlaceZone`도 자물쇠는 초록 폭 기준으로 바늘 앞 간격을 잡으며, `DrawDial`은 같은 경계로 초록 한 칸만 칠합니다. 회전 속도는 `LOCK_DEGREES_PER_SECOND` 450°/s(0.8초에 한 바퀴, 2026-10-16)입니다. 무입력 만료는 `Expire`가 처리하며, 채광은 기존처럼 빨강 1회로 판정하고 자물쇠는 `LOCK_IDLE_TURNS`(2) 바퀴마다 `round.idleStrikes`를 올리고 진행도 `LOCK_IDLE_PROGRESS_PERCENT`(1%, 올림)를 더한 채 계속 진행하며, `Judge`가 실제 입력에서 연속 횟수를 0으로 되돌립니다(2026-10-16). `LOCK_IDLE_FAIL_STRIKES`(3)회 연속이면 `round.failed`로 표시해 `Finish`가 실패 점수 -1을 넘기고, 컨트롤러는 상자 개방 연출 없이 `token:LOCKPICK:FAIL`을 제출합니다. 서버(`TreasureChestUnlockSupportLogic`·`ManualExplorationActivityDomainLogic`)는 `FAIL`을 받으면 열쇠·상자·단계를 그대로 두고 점유만 해제해 재시도할 수 있게 합니다. 자물쇠가 열려 있는 동안 `ManualExplorationLockPresenterLogic.ApplyChrome`이 공용 황동 프레임·리벳·헤더 선을 숨기고 공용 글자·버튼·진행 막대를 남색·시안 테마로 바꾸며, 이 테마는 결과 화면까지 유지되어 완료 순간 금색 프레임·리벳이 다시 나타나지 않으며(2026-10-16), 다음 미니게임을 여는 `ManualExplorationMiniGameControllerLogic.OpenMiniGame`이 `RestoreChrome`으로 원래 표시·색을 되돌립니다. 화살 회피도 같은 방식으로 `ManualExplorationArrowPresenterLogic`이 2배 경기장·측면 카드 배치와 황동 프레임 숨김을 결과 화면까지 유지하고, `OpenMiniGame`의 `RestoreLayout`이 되돌립니다. 정적 다이얼·잠금 장식은 기존 `ManualExplorationMiningArtLogic.Rasterize`를 재사용하며, 완료·취소·재도전 시 공유 컨트롤 위치·글자 크기를 복원합니다. 미니게임은 기존 facade 호환 입력 표면을 `ManualExplorationMiniGameControllerLogic`에 유지하고, 반복 타이밍 판정은 `ManualExplorationMiniGameTimingLogic`, 쇠창살·화살 상태와 충돌은 `ManualExplorationMiniGameHazardLogic`, 좌표 투영·순수 이동 계산은 `ManualExplorationMiniGameMotionLogic`이 소유합니다. 표현 클래스들은 이 캐시를 사용하며 `Timing`을 역참조하지 않고, 자물쇠 `DrawDial(round, tuning)`은 판정 설정을 호출자로부터 받습니다. 공용 팝업 루트도 `Motion.FindPart("")`로 조회합니다. 화살 회피는 `AimArrow`에서 사방의 출발점과 조준 속도를 경고 시점에 고정하고 `StepArrow`가 화살촉 원점의 상대 이동만 검사합니다. `ArrowKeyDirection`은 활성 라운드 타이머 안에서 방향키·WASD를 읽고 드래그와 같은 경계·충돌 규칙을 적용합니다. `ManualExplorationArrowPresenterLogic`은 `patch_arrow_dodge_ui.cjs`의 424×424 정사각형 공터·화살 픽셀 표현을 준비하고(2026-10-15 대나무 기둥·잎·금색 구분선 제거), `ApplyRepresentativeAvatar`가 매 라운드 `Player/Avatar`의 `DefaultEquipUserId`를 로컬 계정으로 지정해 대표 아바타 외형을 표시한다. 커스텀 장비 덮어쓰기는 없고 `UseCustomEquipOnly=false`이며, 외형 크기는 기존 Player 이동 원점·몸통 충돌 범위를 바꾸지 않는다. Presenter는 하단 시간·점수·입력 안내를 배치하며 `Timing.Cancel`에서 공유 좌표와 글자 크기를 복원합니다. 타이밍 게임은 activity token·현재 kind·화면 session·팝업의 실제 활성 계층을, 위험 게임은 현재 state identity·kind·화면 session을 확인하며, 채광·자물쇠는 진행도 420을 채우는 데 사용한 타격 수로 계산한 최종 점수 한 건만 서버 경계로 제출합니다. 채광의 단일 아바타·곡괭이·광물 아래 고정 일자 게이지(2026-10-15)·하단 상태 배치는 `ManualExplorationMiningPresenterLogic`이 소유한다. `PlaceStatus`는 A안의 진행률·타격 횟수, 864×18 진행 막대, 480×88 내려치기 버튼을 배치한다. `patch_mining_polish_ui.cjs`는 `MiningPanel`의 황동·청록 장식과 공용 `ActionButton/MiningKeycap`을 작성한다. A안은 중복 입력 안내를 숨기고 PC에서만 버튼 안에 SPACE 키를 표시하며, 모바일에서는 버튼 문구를 중앙에 둔다. `Begin`은 `_UILogic:SetSiblingIndex`로 진행 막대를 하단 패널 앞으로 옮기고 `Cancel`은 원래 형제 순서를 복원한다. `Remember`/`Cancel`은 텍스트 Padding과 키 표시·광택의 활성 상태도 복원한다. `MiningUIVariant`("A" 기본/"B")는 `Begin`마다 읽어 `ApplyChrome`이 A의 `Decor`·`Footer`와 B의 `DecorB`·`FooterB`(`patch_mining_variant_b_ui.cjs`) 중 한 벌만 켜고, B는 공용 헤더 장식을 숨기며 `Tint`로 공용 컨트롤 색을 바꾼 뒤 `Cancel`에서 원래 색을 되돌린다. Maker 전용 전환 버튼은 `MiniGameTestUILogic.ToggleMiningVariant`가 값을 바꾸고 `StartPractice`로 재시작하며, `RefreshMiningVariantButton`이 채광 실행에서만 버튼을 보이고 현재 안을 표시한다. Timing의 `Sample`이 바늘과 곡괭이를 동일한 `round.angle`로 함께 갱신해 한 프레임 지연 없이 왕복시킵니다. 2026-10-15부터 게이지는 `MiningPanel/Bar`의 일자 막대(프레임 600×40·트랙 568×22)이며 광물 아래 A안 y=-172·B안 y=-158에 고정되고 캐릭터 이동을 따라가지 않습니다. 판정 값 `round.angle`(-45~45)과 색 구간 중심·반폭은 그대로 쓰고, 화면 x는 `값 / MINING_ARC_DEGREES × 트랙 폭`으로 선형 변환합니다(`TrackWidth`). 색 구간은 1×1 PixelGUIRenderer를 늘린 사각형이라 3% 파랑 구간도 판정과 같은 폭으로 그립니다. 곡괭이는 `ManualExplorationMiningPresenterLogic.Pose`가 아바타 몸체에 `ActionStateChangedEvent`로 재생하는 메이플 기본 동작입니다(2026-10-15): 대기 `swingT1` 0프레임 고정, 타격 `swingT1` 1회(`StrikePlayRate` 2.7), 이동 `walk2`. 무기는 `patch_mining_orbit_ui.cjs`의 `applyMinerPickaxe`가 `Miner/Avatar`의 `CustomTwoHandedWeaponEquip`에 `곡괭이`를 넣고 이전 도형 곡괭이(`Miner/Pickaxe`)를 삭제합니다. A안의 `FeedbackText`는 막대에 자리를 내주고 광물 위 y=168로 옮깁니다. `Remember`/`Cancel`은 막대의 위치·표시 상태를 복원합니다. 이동 중에는 게이지를 숨기고 `MOVING` 도착 분기에서 `Activate` 직후 `Sample`을 호출해 입력 개방과 같은 프레임에 복원합니다. 입력 시 그 각도에서 타격을 시작하고, 타격 피드백 뒤 `MOVING` 0.48초 동안 네 대각 위치를 시계 방향으로 순회합니다. 완료·취소·재도전 시 공유 컨트롤의 이전 위치·크기·표시 상태와 안내 글자 크기 범위를 복구합니다. `ManualExplorationMiningArtLogic.Prepare`는 공용 `OreArt/Shadow`를 광물 단계와 같은 부모의 첫 형제로 배치해 이미지 뒤에 그리며, 그림자는 높이 30px·불투명도 22%로 제한한다. `ManualExplorationMiningArtLogic`은 등록된 광물 PNG 4장을 사전 로드하고 `SetOreProgress`로 진행도 0%·0% 초과~50% 미만·50% 이상~100% 미만·100%에 온전함·잔금·큰 균열·파편 중 한 장만 표시합니다. 파편은 마지막 타격 피드백 동안 유지하고 완료·취소·재시작 시 온전한 모습으로 초기화합니다. 채광 화면의 편집용 선·다각형(그림자 등)은 PixelGUIRenderer 자식으로 세션당 한 번 그리고, 일자 게이지는 `PaintBarChrome`·`DrawBarZone`이 단색 픽셀의 색·위치·폭만 갱신합니다(같은 색은 다시 칠하지 않음). 색 구간은 타격마다 무작위로 재배치합니다. 완료 권위는 Controller가 소유하며 Timing/Hazard는 시작할 때 받은 점수 콜백만 호출합니다. Controller의 콜백은 활동 token·종류·세션과 1회 소비를 확인하고, Hazard도 재진입 전에 콜백을 비웁니다. 하위 두 엔진에서 Controller 전역으로 돌아가는 직접 호출은 없습니다. 점수 계수·목표 범위·충돌 허용 영역·화살 경고와 무적 시간은 `ManualPresentationRuleData`에서 읽어 실행 로직별로 캐시합니다. Catalog는 수동 탐험 전용 5개 client-safe 표를 원자 검증하고, 공통 motion은 `ExpeditionPresentationRuleCatalogLogic`에 아래 방향으로 위임합니다. 포트 개방·침략·침식 상태는 서버 projector가 제공하므로 클라이언트 표현 계층이 도메인 기본값을 다시 소유하지 않습니다. 반복 렌더는 DTO를 먼저 전부 만들지 않고 graph/fog/edge와 rival/trace/encounter의 **raw dirty signature**를 먼저 비교하며, 변한 부분만 DTO 생성·렌더합니다. 엔티티 경로와 화살표는 화면 open 시 캐시하고 close 시 비워 tick마다 `GetEntityByPath`를 반복하지 않습니다.
- **Server Authoritative Viewer Intel & Privacy Boundary**: 수동 탐험과 Champions/PvP 계열 탐험 정보는 서버 권위 상태인 `party.rivalIntelByPartyId`에 viewer-scoped로 저장되며 클라이언트 투영 및 해당 POV 리플레이 아카이브는 오직 viewer에게 인지·승인된 known node 위치만 노출합니다. 상대 파티의 실제 미감지 위치, 숨겨진 raw 이동 trace, 미발견 노드 유형은 해당 경계 밖으로 전송되지 않으며, 거리 2 이상 이탈 시 근접 감지 상태는 즉시 소멸합니다. **일반 자동 탐험 완료 리플레이는 별도의 전지적 spectator 예외**로, 모든 노드가 공개된 요약 맵에서 라이벌의 `startOrder` 기반 시작 위치와 서버가 스크럽한 이동/행동 행을 재생합니다. 플레이어 쪽은 기존 replay player party에 보존된 자기 squad snapshot에서 외형을 클라이언트가 transient `memberHud`로 재구성하고, 같은 보존 party에서 `maxSupply`·`exhaustionCount`를 읽고, 새 아카이브의 `resourceSnapshot`에서 행동 시점 보급품·기동력과 순서 있는 증감 내역을 읽어 chip을 재구성합니다. 해당 필드가 없는 기존 아카이브만 player `AUTO_DECISION.supply`와 최종 party 기동력을 사용합니다(라이벌 쪽 자원은 아카이브에서 스크럽되어 0으로 남습니다). 서버가 각 player trace row에 비식별 `memberHpSummary`를 보존해 자동 리플레이 맵의 3인 HUD와 이동 마커를 수동 탐험과 같은 투영 경로로 갱신합니다. 관측자 화면은 완료된 아카이브를 재생하므로 폐쇄 경고·침략·보급 고갈·지진·월드 공지처럼 진행 중 런을 전제한 공지는 admit하지 않습니다. 이 예외에서도 라이벌 `AUTO_DECISION`의 후보 점수·전술 텔레메트리와 방문/발견 상태는 아카이브에서 제거합니다.
- **Manual Immediate Reward Summary**: 전투 승리, 최종 채굴 및 보스 토벌 전리품 지급은 도메인에서 before/after 순증분 후보만 만들고, `ManualExplorationApplicationLogic`이 같은 요청의 UnitOfWork commit 성공을 확인한 뒤에만 `schemaVersion=1` 공개 계약으로 승격합니다. Client는 응답의 `sourceActionId`가 소유 중인 `clientActionId`와 일치할 때만 단회 handoff에 저장하며, 전투 replay 종료 또는 채굴/보스 처치 완료 뒤 `RewardSummaryUI`를 거쳐 기존 수동 탐험 세션으로 복귀합니다. 저장 실패·중복 응답·불일치·미지원 source는 팝업을 만들지 않습니다.
- **Facility Presentation Boundary**: `FacilityManagementUILogic`은 입력·화면 생명주기를 유지하고 문자열 구성은 `FacilityManagementPresentationPolicyLogic`에 위임합니다. 이 client-only leaf는 facade를 역참조하지 않고 서버 snapshot DTO만 포맷하며, facade의 countdown refresh와 새 대원 계약 연출(`RecruitRevealUILogic`)의 아바타 settle(`SCOUT_REVEAL_SETTLE_SECONDS`)은 `FacilityPresentationRuleCatalogLogic`의 검증된 값만 읽습니다. 스카우트 결과 표시는 facade가 그리지 않고 공용 계약 연출에 넘깁니다. 정찰 선호 해금·순서·소요 시간·잠재력 구간·확률과 표시 단위는 서버의 기존 시설/정찰 Catalog가 snapshot DTO로 투영하므로, UI가 도메인 숫자를 다시 소유하거나 server-only Catalog를 직접 참조하지 않습니다.
- **Shared UI Presentation Boundary**: 여러 화면에서 사람이 조정할 로컬 settle/poll/replay/toast 시간, 표시 행 수, 빠른 기부량, 대화 초상화·타자 간격은 client-safe `UIPresentationRuleData`(현재 CSV 49행; manifest는 최소 14행을 검증)를 `UIPresentationRuleCatalogLogic`이 원자 검증해 제공합니다. 소대 cardinality, 시장 입찰 규칙, 은퇴 최소 스킬 레벨, 미니게임 점수 상한, 챔피언십 예선 수는 각각의 server-only Catalog가 DTO로 투영하며 공용 UI 표에 복제하지 않습니다. 실시간 단위 변환은 도메인 밸런스가 아닌 `PresentationUnitConversionLogic`의 측정 계약입니다.
- **Saga + Outbox**: 개인 재화와 GlobalDataStorage를 동시에 바꾸는 이적시장·연맹 작업은 reserve/commit/ack 또는 compensate 순서를 사용합니다. 시장 입찰은 Resources에 차감과 거래 내용 지문을 먼저 원자 저장하고, 서버 발급 ID의 전역 입찰 결정 → 로컬 COMMITTED/COMPENSATED 저장 → 전역 ACK 순서로 복구합니다. 저장 결과가 불확실하면 즉시 환불하지 않습니다. 방출은 2026-10-21부터 전역 시장을 쓰지 않는 계정 단독 UoW이며(이적 보상금 영수증으로 재시도 무중복), 구형 방출 outbox 행은 게시 없이 로컬 ACK만 합니다. 입찰 차감 전 후보 상태의 저장 가능 형식을 검사하고 확인한 전역 marketVersion과 대상 listingVersion을 의도에 저장합니다. 새 의도는 대상 매물이 그대로라면 다른 매물·우편 변경 뒤에도 재시도할 수 있고, listingVersion이 없는 기존 의도는 전역 버전 비교를 유지합니다. 기존 결정 조회가 버전 비교보다 먼저이며 버전 역행·불확실 응답은 환불 근거로 사용하지 않습니다. 방출 복구는 성공적으로 로드되고 저장 중이 아닌 계정의 outbox와 자기 RELEASE_PENDING 예약을 한 번의 CAS로 대조해 활성화 또는 예약·인덱스 제거를 수행합니다. 시장은 기존 주소의 논리 aggregate를 유지하되 큰 상태를 MARKET_PARTS_1 조각과 작은 CAS head로 저장합니다. 최초 전환은 원본 v1 백업과 모든 조각의 저장 확인 후 CAS로 게시하며, 구형 writer는 새 물리 schema를 거절합니다. 롤백도 새 reader를 유지해야 합니다. 경쟁 입찰 환불은 시장 우편의 명시적 수령으로 지급하고, 기존 지급 영수증은 재지급 없이 ACK를 복구합니다. `SyncEntitlementsClaiming`은 Resources의 warnBytes/maxBytes와 실제 지급 직렬화 결과로 묶음을 정하고 `SyncEntitlementBatch`의 지급 저장→공유 ACK를 순차 완료합니다. ACK가 불확실하면 다음 묶음을 시작하지 않고 이미 지급된 권리와 남은 권리를 분리해 응답합니다. `ProjectAfterEntitlements`는 확인된 snapshot과 이번 지급 ID를 사용해 조회·수령 후 불필요한 REFRESH를 없애고, 로컬 영수증 정리 뒤에도 받은 우편을 다시 만들지 않습니다. `RemoveForMarket`는 공용 lastActionId를 중복 방출 증거로 쓰지 않으며, 방출 애플리케이션도 실제 대원 제거를 확인한 뒤 보상·outbox를 만듭니다. 확정 CAS 충돌은 해당 시도가 새로 쓴 조각만 회수하고 불확실한 결과의 조각·원본 백업은 유지합니다.

시장 거래의 경계 규칙은 공통 함수가 소유합니다. `PendingBids`가 신규 업무 차단·재시도·초기화의 미완료 판정을 통일하고, `SupportCanEvictFinancialReceipt`가 개수·바이트 정리의 같은 지급/ACK 조건을 사용합니다. 신규 차감은 정상 watermark 안에 넣어 결정·ACK 저장 여유를 확보합니다. 유저 방출 매물의 공개 경로(`PublishRelease`·타인 조회의 outbox 복구)는 2026-10-21에 제거했습니다. REFRESH의 `RetireLegacyUserListings`가 구형 예약과 무입찰 유저 매물을 권리 없이 닫아 기존 보관 경로로 넘기고, 입찰이 성립한 구형 경매는 마감까지 정상 정산합니다. MARKET 초기화는 미완료 입찰을 정산한 뒤 백업·계정 변경·공유 정리를 수행합니다. staging 부분 성공분과 확정 CAS 충돌의 미게시 조각은 같은 정리 경로를 사용하며, 불확실한 결과를 삭제나 환불의 증거로 삼지 않습니다.

- **연맹 기부 완료 재시도**: 공유 기부의 `operationFingerprints`는 개인 `financialOps`의 완료 영수증보다 오래 유지됩니다. `SupportDonateAlliance`는 개인 영수증이 없는 요청에 대해 이미 읽은 공유 지문을 차감 전에 대조하며, 같은 연맹·멤버·금액의 완료 요청은 추가 저장·차감 없이 중복 성공으로 반환합니다. 지문이 다르면 거절합니다. 개인 `DEBITED`가 남은 경우에는 공유 중복 확인 후 개인 `COMMITTED`를 저장하는 기존 복구를 계속합니다.
- 연맹 기부 화면의 2초 비차단 표시와 10초 표시 정리는 `HeadquartersAlliancePresenterLogic.TrackAllianceWait`가 등록한 공통 UI 대기 소유자가 맡습니다. `DonateAlliance`는 보조 native 타이머 등록을 기다리지 않고 원래 ID·금액으로 요청을 한 번 전송합니다. 표시가 해제돼도 미확정 ID는 보존하며, 기존 타이머 해제 실패가 `FinishDonation`의 확정 결과 처리를 막지 않습니다. 이 표시 정리는 서버의 재화·영수증 보호를 해제하지 않습니다.
- 연맹 응답은 `HeadquartersAlliancePresenterLogic.ConsumeResponse`가 원 ID·방문을 대조한 뒤 해독합니다. 재시도 가능·개인 저장 미확정 응답은 `responseObserved` 완료로 소비하지 않으므로 뒤늦은 `ALLIANCE_FINANCIAL` 업무 완료 증거를 수락합니다. 해독 실패는 원 기부 금액·ID를 보존하고, 확정 결과의 화면 적용 예외는 확정된 업무를 되돌리지 않습니다. 두 경우 모두 현재 방문의 기존 최대 2회 pure 조회 예산만 사용하며 정상 응답은 추가 조회 0입니다. 플래그 OFF는 추가 조회를 중단하고 표시 정리와 늦은 응답의 방문 검증은 유지합니다.
- **연맹 대항전 보상 재시도**: 공유 `personalClaims`는 개인 저장 실패의 복구를 위해 같은 참가자의 확정 보상을 다시 반환합니다. 개인 지급의 `alliance-war:<allianceId>:W<week>` 영수증은 현재 게임주 동안 `SupportIsPinnedReceipt`가 건수·바이트 정리에서 보호하여 재시도에 재화를 더 지급하지 않습니다. 공개 수령 요청은 서버의 현재 주만 선택하므로 지난주 영수증은 일반 정리 대상으로 돌아갑니다. 공유 수령 표식만으로 개인 지급을 생략하지 않으며, 개인 저장 실패의 rollback·재로드 경계는 유지합니다.
- **Registry**: 영속 도메인 key·컴포넌트·스키마·크기·`lifecyclePolicy`는 `PersistenceDomainData.csv`에서 관리합니다. 보존 정책이 없거나 잘못된 도메인은 등록을 거부합니다. `SELECTIVE`/`REVIEW`는 전체 삭제 허가가 아니며, 실제 리셋 실행기는 아직 없습니다.
- **영구 결제 원장**: `PlayerCore` schema 2의 `paidCrystalLedger`가 초회 보너스를 포함한 누적 실지급량과 상품별 `benefitEpoch` 수령 상태를 보존합니다. `PaidCrystalLedgerLogic`은 이관·검증을, `PaidCrystalReceiptStorageLogic`은 건별 `PaidCrystalV1:*` 조회를 담당합니다. 새 영수증은 `Resources.appliedOps`에 넣지 않습니다. `Resources`·`PlayerCore` 묶음 1개와 영수증·운영 이력의 물리 3개 키가 같은 `TransactSetByInfoAndWait`로 저장됩니다. 기존 영수증은 재화 원장 정리 전에 고정 `legacyReceipts`로 이관하고, 복구할 수 없는 과거 기록은 `LEGACY_PARTIAL`로 표시합니다.
  - 구형 영수증에 이미 기록된 `ownerProfileCode`·`purchaseId`가 저장된 Core 신원·기존 작업 키와 충돌하면 이관을 거절하고 원문과 해당 경제 영역을 보존합니다. 두 필드가 없던 정상 구형 형식의 기존 보충은 유지하지만, 명시적인 신원 충돌을 덮어써 유효한 영수증으로 만들지 않습니다. 새 키·금액 계산·현재 상품표 조회는 추가하지 않습니다.
- **저장 전 검증과 실패 격리**: bootstrap은 모든 도메인의 hydrate/의미 검증 및 최종 인코딩 후에만 크기·20-key 제한을 검사하고 커밋합니다. 성공한 BatchGet의 `Value=nil`·`KeyInfo.Version="*0"` 행은 네이티브 부재 응답으로 처리하며, 저장된 빈 문자열·손상·부분 계정은 계속 차단합니다. 일반 저장도 스키마/의미 검증을 거칩니다. `WriteInProgress`가 계정 내 중첩 저장을 거부합니다. 원자 저장 결과가 불확실하면 원 payload·영수증을 보존하고 해당 물리 키·의존 업무의 후속 쓰기를 차단하며, 독립 영역은 계속 진행할 수 있습니다. `BlockUnsafeSaves`를 강퇴나 수동 재접속 요구와 동일시하지 않습니다. 원 저장의 확인과 업무 후처리를 완료한 뒤 barrier를 해제합니다. 보존·이관·향후 리셋 범위는 [부록 02 §4.3~4.7](GDD_Appendices/02_DB_Table_Spec.md#43-영구-결제-증거와-저장-확장), 장애 대응은 [런북](Operations/Release_Runbook.md#저장-장애)을 따릅니다.
- **검토된 단일 값 저장**: 최종 키가 하나이고 영수증이 없을 때만 `CanUseSingleKeyBatch`가 League의 LEAGUE_SETTLEMENT_ACK, Resources의 AUDIO_SETTINGS/DISPLAY_SETTINGS/MUTATION_CONFIG와 legacy PendingJobs의 SCOUT_PREFERENCE/AUTO_STEP/AUTO_ACK_REPLAY/AUTO_TAKEOVER 및 legacy ActiveRun의 MANUAL_COMMAND를 한 키 Batch로 선택합니다. 경제 이력 changeCount=0과 운영 영수증 없음도 필수입니다. Stage3 `EPHEMERAL_RUN_V1` 일반 진행·ACK·전환 예약은 이 저장 최적화를 사용하지 않고 Player Entity RAM에서 0-write로 처리합니다. 실제 같은 접속 인계만 PendingJobs 작은 헤더 제거·ActiveRun 작은 헤더·Characters(+필요 참가 제한)의 원자 commit을 유지합니다. 다른 이유·키·복수 참여자·유료 저장은 Transact를 유지합니다. 단일 값도 전체 ACK·저장 세대 대조·불확실 결과 차단과 UoW 메모리 복원을 거치며, 클라이언트는 저장 모드를 선택하지 않습니다. 미지급 시즌 보상 outbox가 없는 League 중복 ACK는 Store/commit 없이 현재 상태와 duplicate=true, seasonRewards 빈 목록을 반환한다. outbox가 남아 있으면 기존 보상 UoW를 재시도하며 Resources/Inventory 등이 합류하는 저장은 Transact를 유지한다. 영수증 없는 ACK 저장이 1000005 및 빈 성공 키 목록으로 명시 거절되면 UoW를 원복하고 재확인을 허용한다. 시간 초과·성공 키 누락/부분·모순 응답은 불확실 저장 차단을 유지한다.
- **AUTO_TAKEOVER 후처리 복구**: `EphemeralTakeoverRecoveryLogic`은 기존 run component에 준비된 manual draft/token과 원 auto runtime을 보존하고, UoW에는 원 operation/run/header의 primitive metadata만 전달한다. 공통 `PersistenceWritePipelineLogic`/`PersistenceRecoverySupportLogic`은 native 계정 쓰기가 확정된 뒤 같은 runtime을 한 번 게시하고 auto RAM을 제거해야 관련 barrier를 해제한다. UNKNOWN에서 draft 폐기나 takeover 예약 취소를 하지 않으며, 확정 후 publish/remove 예외의 재실행에는 DB I/O와 재계산이 없다. source/run/token 불일치는 해당 run 수리 필요로 보존하고 polling을 중지한다. 정상 계정 저장 형식·키·바이트와 호출 수는 바꾸지 않는다.
- **live 진행 저장(제거됨)**: 과거 `InlineSessionWritesEnabled` 등 `liveCheckpoint` inline/journal/분할 writer(`LiveExplorationCheckpointStorageLogic`)는 코드에서 삭제되었습니다. 이제 리그(`squad-league`)를 포함한 모든 탐험이 `EPHEMERAL_RUN_V1` 작은 헤더만 durable하게 남기고 진행 본문은 Player Entity RAM이 권위입니다. 로그인 시 알려진 미완료 ACTIVE/RUNNING 중 정산·draft·미지원 저장 형식이 없는 판만 기존 이탈 정책으로 정리합니다. 구형 terminal·기수령·정산 참조·알 수 없는 형식은 원문과 잠금을 보존하고, 검증된 동결 정산만 `LegacyTerminalMigrationLogic`이 원문 사본과 함께 이관합니다. 변환할 수 없는 구형 기록은 계정을 읽기 전용으로 두지 않고, 원문 사본(`quarantine:terminal:<copyId>:<domain>`)을 같은 원자 저장에 남긴 뒤 그 기록만 정리합니다(ActiveRun은 라이브와 같은 `LEGACY_RUN_DISCARD` NONE 헤더, PendingJobs는 해당 AUTO 작업만 제거). 확정 후 SEV2 `LEGACY_TERMINAL_QUARANTINED`로 운영 보상 대상을 알립니다. 알 수 없는(미래) storageModel과 레코드 단위 손상만 격리합니다. 정리 시 계정 키 `legacy-terminal-quarantine-index`(최대 64건)에 사본 포인터를 같은 원자 저장으로 남기며, 색인을 읽거나 쓸 수 없으면 정리하지 않고 격리합니다. 변환기 예외(`LEGACY_TERMINAL_PLAN_EXCEPTION`)와 draft 조회 실패도 정리·로그인 실패가 아니라 격리합니다. 변환한 영역이 쓰기 집합에서 빠지거나 로그인 transaction이 키 한도(20)를 넘으면 메모리를 원문으로 되돌려 격리하고, 로그인 후 범위 복구가 변환합니다. `ExplorationJournalStorageLogic`/codec은 정상 완료 아카이브 압축(`AutoSnapshotRetentionLogic`)에만 남습니다.
- **저장 크레딧 관측**: `DiagnosticLogLogic`은 실제 네이티브 호출·페이지의 키별 바이트, 시도/완료/오류, 추정 크레딧과 지연을 제한된 메모리 버킷에 기록합니다. 유료 영수증을 포함한 최종 값으로 계산하고 관측 예외는 업무 I/O에 영향을 주지 않습니다. `ReportStorageMetrics` 누적 로그 또는 `StorageMetricsSnapshot` JSON은 `tools/msw/storage_credit_report.cjs`로 오프라인 분석합니다. 인스턴스/세대별 최신 완전 덤프를 선택하고 Get/Set/Delete/ListSorted 예산을 섞지 않으며, `--users`는 운영자가 입력한 월드 접속자 수의 시나리오입니다. 실제 잔액·운영 합격·정확한 p95/p99를 추정 로그만으로 주장하지 않습니다. 1000005는 공용 어댑터와 상위 재시도 경계에서 즉시 재시도를 중단하되 일반 충돌 복구는 유지합니다.
- **관측 지연과 활동 분리**: 저장 로그의 7구간 지연 히스토그램은 `latencyByEpoch`에서 인스턴스·세대별 완료된 native 시도(실패 포함)의 p50/p95/p99 구간으로 분석합니다. 정확한 백분위나 클라이언트 응답 시간은 아닙니다. `Activity/Observation`은 계정 대기/작업, payload 수집, 로그인 전체/훅, live 세션 캐시·stale 대체값 관측이며 `activityByEpoch`로 분리합니다. native 호출·바이트·크레딧·예산에 더하지 않고, 중첩된 상위 작업과 하위 I/O 시간도 합산하지 않습니다. 공용 저장 초기화 선출의 IncreaseAndWait, 복구 graph 읽기·복사·검증·manifest·Maker 격리 rehearsal의 I/O도 실제 호출 전후에 관측합니다. 자체 계정 세션 소유권 기능은 제거되어 실행·저장 I/O가 없습니다. 이 관측 때문에 호출을 추가하지 않습니다. IncreaseAndWait는 Set 그룹의 작은 정수 모델이며 실제 과금 확인과 구분합니다. 지원 메서드별 overflow 13개를 포함하여 기존 기본 128개 버킷 안에서 지역/계정별 token 및 `pcall`로 격리합니다.
- **ActiveRun 무손실 저장 사전**: 일반 진행의 내부 writer는 `ACTIVE_RUN_TEXT_KEYS_4`이며 기존 v3 213개와 v2 197개의 원래 사전·지문을 읽기 호환으로 보존합니다. v4의 254개 별칭에 `EnableActiveRunPacked8191Writes=true`의 무손실 압축을 적용하되, 실제 4000바이트 단위 크레딧 구간이 낮아질 때만 packed 포장을 저장합니다. 검증된 JSON 원문의 중복 재직렬화도 생략합니다. 논리 schema·보상·행동 단위·기록·크기 상한은 유지합니다. 상세 스키마와 호환·롤백 조건은 [부록 02 §2.1](GDD_Appendices/02_DB_Table_Spec.md#21-영속성-도메인-레지스트리-유지보수) 및 [탐험 저장 형식](GDD_Appendices/02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트)을 따릅니다.
- **계정 저장 묶음**: `PersistenceAccountLayoutLogic`은 13개 논리 도메인을 10개 권위 루트로 매핑합니다. PlayerCore+Resources와 QuestProgress+AchievementProgress+GameplayFactOutbox만 묶고 PendingJobs는 독립 저장합니다. 부분 원자 저장이 QuestProgress·AchievementProgress·GameplayFactOutbox 중 하나를 선택하면 나머지 dirty 사실 도메인도 같은 저장에 합류합니다. 그 밖의 미선택 멤버는 마지막 성공 저장본을 유지하며 ACK는 실제 선택한 논리 세대에만 반영합니다. bootstrap·운영 조회·원본 보관이 같은 reader를 사용하고, 손상된 묶음에서 구형 잔존 키로 돌아가지 않습니다. 관대한 읽기 플래그 ON에서는 현재 쓰기 한도만 넘은 기존 멤버를 고정 280000바이트 wire/해제 상한 안에서 해독하고, bootstrap은 해당 영역·물리 키·업무 의존 영역을 읽기 전용으로 보호합니다. OFF이면 기존 묶음 격리로 돌아가며 쓰기 한도는 어느 상태에서도 완화하지 않습니다. 로그인은 기존 13주소 일괄 조회를 유지합니다. 자세한 형식·배포·롤백 계약은 [부록 02](GDD_Appendices/02_DB_Table_Spec.md#계정-저장-묶음-2026-09-24)를 따릅니다.
- **계정 저장 크기 감소**: `EnableAccountPacked8191Writes=true`는 Inventory·Characters·AchievementProgress·PendingJobs의 기존 wire를 같은 Packed8191 엔진으로 압축합니다. 도메인별 codec ID와 내부 schema를 검증하며 키·registry·UoW·영수증 경계는 그대로 유지합니다. 새 포장이 더 적은 크레딧을 쓸 때만 선택하고, flag를 꺼도 Reader는 유지합니다.
- **불변 기록의 구조 사전**: `EnableRecordShapeWrites=true`는 전투·의사결정 기록에 `PersistenceRecordShapeCodecLogic`을 적용합니다. 같은 속성 집합·긴 반복 문자열을 본문 내부에서 공유하며, 원문 JSON 토큰을 사용해 빈 구조·null·숫자 정밀도와 모든 이벤트를 보존합니다. 크기·깊이·노드·사전·참조 검증 뒤 원래 JSON을 공용 Reader로 돌려주므로 재접속·인계·보관·운영 복구는 기존 검증 경로를 유지합니다. AI/RNG 재계산이나 기록 생략은 없습니다.
- **Persistence Policy**: 자동 저장, 서버 load retry, 클라이언트 load polling, 자동 탐험 snapshot 보존은 `PersistenceRuntimePolicyData.csv`를 `PersistenceRuntimePolicyCatalogLogic`이 검증합니다. 클라이언트는 serverOnly 표를 직접 읽지 않고 `GameRequestBridgeComponent`가 받은 retry DTO만 사용합니다. 로그인 bootstrap write는 1회, 선택적 run-lock reconcile은 1회, dirty autosave는 1회 저장 호출(재화 순증감은 이력 동봉 Transact, 나머지는 Batch)을 현재 상한으로 두며 `PersistenceBootstrapWriteBatchLogic`의 7개 storage-write fixture와 실제 저장 경로 카운터가 회귀를 감시합니다. clean login/timer tick의 0회 write는 정상입니다. `PlayerRunStateComponent:EncodeData`는 런타임에 조립된 리플레이/정산/결과 리포트(`START_RUN`, `MANUAL_COMMAND`, `SETTLEMENT_COMPLETE`, `META_MANUAL_REPORT`)를 저장할 때 `_MasterDataValueLogic:CopyJsonSafe`를 통과시켜 MSW JSON 직렬화 불가 타입(`LuaTableToJsonType.UnknownType`) 누출을 방지합니다.
- **Squad Cardinality Policy**: 일반 탐험 소대 슬롯은 1개이고 정규/리그 편성은 각각 3명, RAID/Champions 특수 편성은 4명입니다. 이 수치는 `SquadRuleData.csv`의 `REGULAR_SQUAD_COUNT`, `REGULAR_MEMBER_*`, `LEAGUE_MEMBER_REQUIRED`, `CHAMPIONS_SOURCE_MEMBER_REQUIRED`, `SPECIAL_MEMBER_REQUIRED`가 단독 소유하고 `SquadRuleCatalogLogic`이 정확한 6행·타입·상호 관계를 원자 검증합니다. `SquadDataComponent`, `SpecialFormationRulesLogic`, 최초 로그인 bootstrap은 이 하위 Catalog만 읽으며 Catalog는 이 소비자나 UI·Storage를 역참조하지 않습니다. Catalog는 대기 소대의 안정 ID만 생성하고, 저장 payload DTO와 schema/version은 상위 Aggregate·bootstrap이 계속 소유합니다. 클라이언트는 server-only Catalog를 직접 호출하지 않고 `PlayerClientSnapshotProjectorLogic.squadRules`의 방어적 DTO만 읽으며, DTO가 없거나 잘못되면 로스터 정책은 인원 수 `0`과 `INCOMPLETE`로 닫힙니다.
- **Shared UIShell Notice Queue Architecture**: 공용 `PopupGroup`은 단일 활성 슬롯 overwrite 방식에서 `NoticePopupLogic`이 소유하는 **FIFO 큐(Queue) 상태 머신**으로 관리됩니다. 대기열은 최대 10개(Cap)를 허용하며, `dedupKey` 기반 2단계 중복 제거(Semantic Key 및 0.25초 Burst Key)를 적용합니다. 알림 전환 시 0.08초 알파 갭과 입력 잠금을 거쳐 자연스러운 닫힘/열림을 연출하며, 화면 전환(`UIScreenCoordinatorLogic:ResetConflictingUiSession`) 시 일반 알림은 `DROP`, 세션 종료 안내(예: 타임아웃 강제 퇴각)는 `KEEP_ONCE` 정책으로 1회 보존됩니다. 매칭 전투력 증감은 이 큐에 넣지 않고 `PowerChangeFeedbackLogic`이 `ToastPresenterLogic`으로 띄웁니다. 전환 연출과 네이티브 타이머 해제 실패는 완료 소유권과 분리합니다. 타이머 생성 예외·0 반환은 같은 `notice/generation/outcome` 완료를 즉시 한 번 소비하며, 팝업을 먼저 숨긴 뒤 원 콜백을 실행합니다. 늦거나 중복된 타이머 콜백은 다음 알림이나 ACK를 다시 실행하지 않습니다.
- 공용 오버레이 형제 순서는 하위 `UIPresentationOverlayOrderLogic`이 소유합니다. State·Notice·Toast에서 일반 화면 < Popup < Toast를 요청하며, Maker Play의 활성 `MakerSystemOverlayUI`만 그 위에 예약합니다. `MakerSystemOverlayLogic`은 시작 시 Maker/출시 실행 여부만 검사하며 구체 화면 컨트롤러·큐·서버 데이터를 역참조하지 않습니다. 순서 보정은 다른 화면들의 상대 순서·활성 상태·입력 정책을 변경하지 않습니다. Maker가 GroupOrder를 정규화하므로 작성 검사도 절대 번호 대신 이 관계를 검증합니다.
- **배치 준비 경계**: 수동 몬스터·공유 보스 전투 입장 시 `PlayerRunStateSupportLogic`이 `manual.preparedCombat`에 준비 상태와 스폰 미리보기를 저장합니다. `START_COMBAT` 명령에서 최종 배치를 검증하고 기존 전투 계산·정산 경로를 실행합니다. UI는 `START_MANUAL_REPLAY` Navigate 경로에서 `preparation` 미리보기를 구분하며, 전투 시작 버튼 전에는 Director 시계를 시작하지 않습니다. 배치 입력은 `PlacementCombatDragLogic`이 `SelectButton`의 UITouchDown/Drag/Up/EndDrag로 처리합니다. 잡은 위치와 단일 포인터를 보존하고, 보드 로컬 좌표와 캐시한 56칸 육각형으로 목적지를 판정합니다. 드래그 중에는 표시만 이동하며 놓을 때 빈칸 이동 또는 두 대원의 자리 교환을 로컬에서 원자 확정합니다. 기존 셀 탭도 같은 PlaceUnit 경로를 사용합니다. 짧은 탭은 기존 스킬 정보 창을 유지하며 드래그 뒤에는 열지 않습니다. 들기 0.1초·착지/교환 0.2초는 UI 시간으로 진행하고 Reduced Motion에서는 확대·상승 없이 정착합니다. 화면 전환·Stop·시작 요청에서 잡기/착지 상태, 크기, 형제 순서와 표식을 복구하고 OnEndPlay에서 입력 연결을 해제합니다.
- **탐험 내 시작 배치 기억**: 성공한 START_COMBAT의 시작 셀만 해당 Run의 party.lastPlacementByCharacterId에 대원 ID별로 보관합니다. BuildCurrentBattleSnapshots와 ResolveRememberedPartyCells가 다음 일반 전투 입력을 복원하고, 공유 보스 BuildPreparationReplay는 분리 draft의 참가자에만 적용합니다. 유효한 기억을 먼저 확보한 뒤 누락·중복·금지 셀을 보정합니다. 전투 종료 위치나 시작 전 드래그는 기억하지 않으며 새 Run으로 이월하지 않습니다. Stage3에서는 기존 Entity RAM 게시 경로를 사용하고 새 영구 저장 키를 만들지 않습니다.
- **배치 전투 재생 경계**: `PlacementCombatGridLogic`은 56칸·무기별 사거리·아군·몬스터 공통 경로 탐색을 소유합니다. `PlacementCombatManaLogic`은 아군과 실제 라이벌 대원의 MP 초기화·피해 이벤트별 충전·최대 MP 소모·고유 스킬 실행 지점을 소유합니다. 일반 고유스킬은 `UniqueSkillEvolutionCombatLogic`을 통해 기존 서버 피해·상태·정산 계산에 연결합니다. 클라이언트의 `PlacementCombatEffectsPresenterLogic.PresentIndependentSkill`은 시전 cue에서 카탈로그의 원본 이펙트와 각 impact job을 즉시 시작합니다. `PlayManaSkill`은 몸 동작만 재생하며 몸의 Onetime 시작·종료가 효과 발생 횟수를 제한하지 않습니다. 몸 동작은 게임 시간 초당 2회까지 시작하고 기존 일회 동작의 완료를 보호합니다. 서버 고유 스킬은 단계별 피해·회복·상태 효과를 실제 적용합니다. 고유 슬롯과 일반 슬롯의 전승 고유 중 액티브/혼합이 하나라도 있으면 공유 `MaxMp`는 3, 몬스터 마나 스킬까지 모두 없으면 0이며 파생 타격은 공격자 MP를 생성하지 않습니다. 일반 공격은 `WINDUP`/`ATTACK` 쌍을 한 번만 재생합니다. `RequestMotion`은 재생 중인 동작을 보호하고 다음 동작 하나만 보관하며 스킬을 우선합니다. 아바타는 `ActionStateChangedEvent`의 Onetime → 반복 프리셋 복귀, 몬스터는 `SpriteGUIAnimPlayerEndEvent`로 종료를 판정합니다. 종료 신호가 없는 반복 프리셋은 0.9초, 일회 재생의 신호 누락은 3초 후 보호를 해제합니다. 몬스터 공격은 Onetime으로 재생하고 같은 걷기·대기 상태의 RUID를 재할당하지 않습니다. 동작·이동·스킬 투사체·충돌 대기는 동일한 리플레이 배속을 적용하며 일시정지 중에는 진행을 멈춥니다. 사망·전투 종료 시 예약 동작과 이벤트 연결을 해제합니다. 문구 숨김 타이머는 애니메이션을 변경하지 않으며, 연속 걷기 요청은 동작을 강제 초기화하지 않습니다. `ExpeditionCombatSessionOrchestratorLogic`은 `PlacementCombatPresenterLogic`으로만 cue를 보내며, 기존 횡스크롤 무대 생성·인트로·이동 타이머는 주석 처리한 경로로 보존합니다. 신규 전투의 리플레이 버전은 `placement-hex-56-rival-loadout-v13`입니다. 클라이언트 `BeginCombatReplay`는 v13과 기존 v11·v12의 저장 cue를 재생하고 지원 목록 밖의 버전은 결과만 표시하며, 어느 경로도 전투 재계산이나 보상 재지급을 하지 않습니다. 현재 전투에는 즉시 END를 주입하지 않습니다. `CURRENT_REPLAY` 진단은 설치된 화면 컨텍스트의 `GetCombatPresentationKind`로 전투 종류를 읽습니다. 서버 버전을 읽어 수동/자동 및 몬스터/보스/라이벌 재생 분기를 확인하는 회귀 테스트로 버전 불일치를 감시합니다. 시전자 노드 `PowerStrikeChargeEffect`는 독립 효과 공간의 복제 원본이며 시전마다 완료된 공간을 재사용하거나 새 공간을 확보합니다. 기 모으기는 공간별 클립과 종료 이벤트를 사용하므로 재시전이 이전 클립을 덮어쓰지 않습니다. 타격 이펙트는 보드 부모에 독립 생성하여 네이티브 종료 이벤트 또는 4초 보호 제한으로 정리하며, 배우 사망이나 모션 종료로 취소하지 않습니다. 이펙트는 발 기준 하단 앵커를 사용하고 시전자 이펙트 Y는 모든 차수에서 발 기준 0px이며, 아바타 타격 Y는 35%, 몬스터 타격 Y는 50%로 배치합니다. 럭키 세븐의 시전자 클립은 원본 외부 피벗을 80px 보정하고 캐릭터 크기에 비례한 NativeSize의 1.6배로 확대하고 바라보는 방향으로 캐릭터 높이의 40%만큼 이동해 앞쪽에 재생합니다. 에너지 볼트는 원본 ball 클립을 리플레이 시간 0.3초 이동한 뒤 타격 이펙트와 확정 결과를 함께 표시합니다. 시전별 투사체는 재시전·시전자 사망에도 유지하고 화면 이탈 시 정리합니다. 다음 공격 없이도 이펙트가 종료되며 전투 종료 시 이펙트 이벤트 연결을 해제합니다. 전투 보드의 모든 아군·라이벌 아바타는 `PlacementCombatPresenterLogic:Spawn`에서 `RectSize = Vector2(122.4, 159.8)`을 적용하며, `ExpeditionPresentationUILogic:RefreshPlacementBoard`에서도 같은 크기를 유지합니다.


- **전투 드롭 연출 경계**: 서버 `CombatDropCueDomainLogic.Attach`는 기존 보상 판정 결과를 DEATH cue의 선택적 `drops`에 연결합니다. 전투 RNG·보상 지급을 변경하지 않습니다. 클라이언트 `PlacementCombatPresenterLogic`은 아이콘을 사전 준비하고 공통 `UIFloatingIconFxLogic.PlayDrop`으로 사망 동작 시작에 사망 위치에서 띄웁니다. 서버는 드롭 행에 표시 전용 `topGrade`(그 던전 몬스터 풀 BASE 드롭표의 최고 등급과 같은 아이템, `CombatDropCueDomainLogic.TopDropGradeOrder`가 던전·등급별 캐시)를 붙이고, 클라이언트는 `UIFloatingIconFxLogic.HighlightDrop`으로 노란 빛을 겹칩니다(2026-10-11). 이 필드는 지급·수량·RNG와 무관하며 저장된 리플레이에 없으면 빛 없이 재생합니다. `BeginDeath`는 HP 0과 시각적 퇴장을 분리하며 중복 DEATH를 무시합니다. 일반 몬스터는 기존 die 클립을 Onetime으로 재생하고 0.18초 뒤 0.17초 동안 페이드합니다. 보스는 SPAWN.boss 식별을 보존해 0.35초 유지 + 0.25초 페이드를 적용하며 사망 재생 배속은 최대 1.5배(최소 0.4초)입니다. 표시용 아바타는 기본 Dead 동작을 1초 유지한 뒤 0.35초 동안 페이드합니다. 사망은 리플레이 시간으로 병렬 진행하고 마지막 사망 종료까지 END 콜백을 보류합니다. 건너뛰기·화면 이탈은 사망 대기를 해제하며 다음 Spawn은 기본 모션·색상을 복구합니다.
- **승패 마감·손실 피드백**: `PlacementCombatPresenterLogic.BeginOutro`는 보스전·침공·음향 생략 전투에서 일반 승리 0.4초·보스 승리 0.6초·패배 1.1초의 결과 표식과 마감음을 한 번 재생합니다(일반 몬스터·탐험대 전투는 아래 "던전 전투 연출" 항목). 마감 배속은 최대 1.5배이며 일시정지를 따르고, 건너뛰기는 대기·음향 없이 완료합니다. 이 경로의 후속 전환은 기존 2초 대기를 추가하지 않습니다. 서버 `ManualExplorationProjectionPolicyLogic.ProjectClientCombatDefeat`는 확정된 대원별 부상 이름·심각도·이번 전투 발생 여부만 공개하고 추첨값은 노출하지 않습니다. `ManualCombatOutcomePresenterLogic`은 패배 리플레이와 맵 복귀에서 부상 여부와 후퇴/패퇴 상태를 안내합니다. 검증된 RIVAL/LOSS 보상 요약은 보상 팝업 대신 맵 복귀로 연결하며, 전투 리플레이를 거치지 않은 요약만 전환 완료 후 기존 가방 위치에서 별도 아이콘과 큰 빨간 음수 수량이 1.25초 동안 상승·페이드합니다. 실제 남은 스택은 변경하지 않으며 실행·행동 식별자로 중복 재생을 막습니다. 완전 패퇴도 손실 연출 후 정산으로 이동합니다. 탐험 로그는 확정된 부상과 손실 아이템을 개별 줄로 보존합니다. `StageCommand`는 배치 미리보기·미확정 유한 결과를 패배로 예약하지 않는다. LIVE 로스터는 승패 확인 대기로만 보관하고 `BeginOutro`가 소비한 END를 `ResolveReplayOutcome`으로 확정한다. 승리·미확정 종료는 예약을 폐기하며 확정 패배만 `ArmReturn`으로 해제한다. LIVE 패배의 부상은 맵 복귀 후 최신 확정 투영에서 읽는다.
- **던전 전투 연출(2026-10-13)**: 몬스터 전투 확인·기습 확인·탐험대 조우 [전투 개시]를 누르면 `ManualExplorationUILogic.BeginBattleIntro`가 `BattleTransitionOverlayLogic`(UISHELL, `IllustratedLoadingUI/BattleTransition`)의 진입 연출(칼날 빛·문장·검은 셔터, `BATTLE_INTRO_SECONDS`)을 요청과 동시에 시작한다. 누르는 순간 전투를 알 수 없는 이벤트 선택지(실패 시 서버가 매복 전투를 여는 `START_MONSTER_ENCOUNTER`·`START_ELITE_ENCOUNTER`)는 2026-10-15부터 응답에 MONSTER/RIVAL 전투 준비가 실려 오면 `ManualExplorationRequestViewPolicyLogic`이 `battleIntroSource`를 세우고 `ManualExplorationMapGraphRequestPresenterLogic.SupportPresentCommandResult`가 같은 연출을 그 자리에서 시작한다. 단 `EVENT_CHOICE`는 정책이 `eventAmbush`(서버 `lastEventResult`, 없으면 진행 중 이벤트 ID)를 함께 실어 `SupportPresentEventAmbush`가 `NoticePopupLogic` 매복 알림을 먼저 띄우고, 확인 콜백 `SupportBeginEventAmbushBattle`이 연출 시작 뒤 `SupportPresentCommandBranch`의 REPLAY 경로로 배치 이동을 보낸다(대기 중에는 `GetTemp().EventAmbushPending`이 입력 잠금 복구를 막는다). 대상 명령은 `EVENT_CHOICE`·`NODE_FUNCTION_CHOICE`·`ENCOUNTER_CHOICE`·`MOVE_PARTY`, 이미 누름으로 시작된 연출은 다시 시작하지 않고 보스·배치 재시도·재생 확인은 제외. 배치 경로 `START_MANUAL_REPLAY`는 `UITransitionLogic.Request` → `AcceptRoute`가 연출 뒤에 보류하고, 화면이 완전히 검어지고 아래의 외형 준비가 끝나면 `IllustratedLoadingLogic.BeginCoveredRoute(out=0)`에 넘겨 검은 화면에서 이동·배치·공개한다(전투 BGM은 이 이동에서 시작). 연출 중에는 지도/조우 화면을 끄지 않고 검은 화면에서 `covered` 훅으로 정리하며, 요청이 거절되거나 `BATTLE_INTRO_WAIT_LIMIT_SECONDS` 안에 배치가 오지 않으면 연출을 걷고 원래 화면으로 돌아간다. 그 밖의 던전 전투 진입·결산 진입·복귀는 `UITransitionLogic.ResolveDungeonCover`가 흰 배경이 비치던 교차 페이드 대신 검은 덮개(`DUNGEON_BATTLE_ENTER/EXIT_*`)로 보낸다. 보스가 아닌 일반 몬스터·탐험대 전투는 마지막 사망 뒤 `BATTLE_RESULT_DELAY_SECONDS` 동안 대기한다. 승리한 경우 대기 시간의 절반(기본 1초)에 `UpdateVictoryPickup`이 바닥의 기존 아이콘을 가장 가까운 생존 아군에게 낮은 포물선(높이 28~60 UI px)으로 가속 이동시키고 0.65초 안에 도착·제거한다. 공통 `UIFloatingIconFxLogic.BeginDropPickup/UpdateDropPickup`은 종료 시계를 공유해 일시정지·최대 1.5배 마감 배속을 따르며 보상 지급에는 관여하지 않는다. 패배와 모든 보스 전투는 흡수 대상에서 제외한다. 대기 뒤 `ShowResult`로 승리/패배 배너를 띄우고 패배 효과음만 재생하며, `BATTLE_RESULT_HOLD_SECONDS` 뒤 `ExpeditionCombatSessionOrchestratorLogic.BeginExitCover`가 판을 둔 채 천천히 검게 덮은 뒤 판을 해제하고 지도로 복귀한다(자동 탐험도 같은 덮개). 탐험대 전투는 진 쪽 마지막 대원이 쓰러질 때 `PlacementCombatPresenterLogic.ShowRivalScatter`가 서버가 확정한 약탈 요약(`ManualRewardSummaryHandoffLogic.PeekStaged`)의 아이템을 드롭 모션으로 흩뿌리고, 리플레이를 거친 MONSTER/RIVAL 요약과 이벤트 선택지가 전투로 이어진 EVENT 요약(선택부터 전투 종료까지의 창이지만 전투를 여는 선택지는 벌칙만 있어 전투 드롭만 담긴다, 2026-10-15)은 `PresentStaged`가 아이템 목록 팝업·가방 손실 아이콘 없이 지도로 복귀한다(탐험 로그가 목록을 보존). 패배 후퇴는 순간이동 대신 지도 공개가 끝난 뒤 걸어간다. 내 탐험대는 투영 `combatDefeat.latest.from/via/destination`(응답 전용)으로 `SupportAnimatePartyPath`가 경로를 따라 걷고, 공개 전에는 카메라를 전투 노드에 둔다. 밀려난 경쟁 탐험대는 명령 결과 `rivalRetreat`(응답 전용)로 전투 노드에 고정했다가 첫 후퇴 노드까지 걸어간 뒤 사라진다. 리타이어 유령과 보스 승리 회고는 바뀌지 않는다.

- **전투 진입 외형 준비(2026-10-15)**: `PlacementCombatPresenterLogic.OnBeginPlay`가 `BattleTransitionOverlayLogic.InstallPreparationPorts`에 준비·프레임 진행·취소 콜백을 설치한다. `AcceptRoute`에 도착한 전투 payload의 아바타 RUID를 기존 `AvatarAppearanceUILogic.PreloadAppearancesDetailed`로 먼저 읽고, 진입 연출의 `OnUpdate`마다 숨긴 실제 보드 아바타를 최대 2명씩 적용한다. 누락된 아바타 풀 슬롯만 기존 템플릿으로 복제하며 화면·전투·HUD는 시작하지 않는다. `DescribeActor`·`ResolveActorEntity`를 실제 `Spawn`과 공유하여 아군·라이벌·공유 보스의 로컬/원격 슬롯을 일치시키고, 진입 시 `IsApplied`가 중복 costume 쓰기를 생략한다. 일반 재생은 맨 앞의 연속 SPAWN만, 배치 준비 payload는 기존 준비 경로와 같은 SPAWN 집합만 대상으로 삼는다. 활성/준비/보이는 보드에는 적용하지 않으며 세대 교체·종료·route 교체는 늦은 preload 완료를 무효화한다. 칼날·문장·셔터의 기존 시간표와 공개 페이드는 유지한다. 준비가 늦으면 기존 검은 화면에서 `BATTLE_INTRO_WAIT_LIMIT_SECONDS` 안에서 기다리며, 실패·상한 도달 시 준비만 취소하고 이미 받은 전투 경로를 계속 실행한다. 동작 줄이기와 연출을 거치지 않는 경로, 전투 중 후속 SPAWN은 기존 처리를 유지한다. 저장 형식·DB·서버 전투 시계는 변경하지 않는다. 호스트 회귀 `battle_avatar_warmup_regression.py`는 프레임별 적용/복제 수와 재사용·취소·실패를 검증하며, 비활성 부모 아래 네이티브 조립 시점과 실제 프레임 개선은 Maker 검증 범위다.
- **실시간 전투 분석(2026-10-13)**: `CombatLiveAnalysisUILogic`(UI, `PartyStatusHudUI/ScreenRoot/LiveAnalysis`)은 표시 전용이다. PRESENTATION→UI 의존을 만들지 않도록 화면이 `OnBeginPlay`에서 `_PartyStatusHudSinkLogic:RegisterLiveAnalysisHandlers`로 클로저를 등록하고, `PlacementCombatPresenterLogic`은 sink의 `BeginLiveAnalysis`(`BeginWithCompletion`, 준비 보드 제외)·`RegisterLiveAnalysisMember`(지역 파티 3슬롯 `Spawn`)·`ApplyLiveAnalysisCue`(화면에 적용되는 모든 cue)·`EndLiveAnalysis`(보드 리셋)만 호출한다. `CombatInspectionPresenterLogic.HudSkills`는 sink의 `LiveAnalysisSkillRow`로 대원 행 아래 스킬 줄을 받는다(2026-10-13, 토글은 사라진 좌측 상단 초상화 자리 y=-24). 누적은 서버 집계 규칙(DAMAGE amount → 가한/받은 피해, HEAL amount → 회복, DAMAGE absorbed → SHIELD_ADD 스택 순서대로 제공자, 남은 흡수는 대상의 마나 가드, DoT `STATUS_TICK`은 제외)을 따르고 END에서 `replay.partyStates`로 맞춘다. 저장·서버 요청이 없다.
- **스킬 충돌 표시 경계**: 서버 cue·판정·저장 형식은 유지합니다. `MANA_SKILL`의 시전자·tick으로 결과를 연결하고 대상별 FIFO에서 피해·회복·최대 HP·회피·사망의 순서를 보존합니다. 네이티브 모션 시작 후 투사체 도착(직접 타격은 시작 시점)에 타격 이펙트·피격 반응·숫자·HP를 함께 적용합니다. 연타의 확정 피해는 모두 소비하고 대상마다 타격 클립은 한 번 재생합니다. 시작 신호 누락이나 대기 모션 압축 시 리플레이 시간 0.9초 후 충돌 연출을 시작합니다. `END`는 대기 결과 소진과 사망 연출 완료 후 승패 마감을 시작하며, 완료 콜백은 마감 표시가 끝난 뒤 한 번 전달합니다. 건너뛰기는 기존 대기 결과와 남은 피해·회복·최대 HP·사망을 순서대로 반영하며, 화면 종료는 대기열과 독립 이펙트를 폐기합니다.
- **Combat Replay Damage Number Boundary**: 서버의 피해·HP가 유일한 권위입니다. 배치 보드의 `PartyHP/MonsterHP`는 HP를, `PartyCue/MonsterCue`는 스킬명·보조 안내 및 부유 텍스트 템플릿을 제공합니다. 일반 공격 문구는 생략하며 회복은 `DamageNumberPresenterLogic.PlayHealAt`이 별도 녹색 +숫자로 생성합니다. `PlayFloatingText`는 MISS/BLOCK과 회복의 상승·축소·페이드 및 보드 소유 정리를 공유하며 기존 피해 숫자 스킨을 변경하지 않습니다. 피해는 `DamageNumberPresenterLogic.PlayAt`으로 기존 일반·치명타 숫자 Sprite와 상승·축소·페이드 곡선을 재사용합니다. 회피는 `MISS`, 무적 차단·완전 흡수는 `BLOCK`이며 부분 흡수는 실제 HP 피해를 표시합니다. 짧은 대상 색상 반응은 공격 모션을 끊지 않고, 몬스터 피격음은 기존 AudioCue 동시 발음·쿨다운 제한을 따릅니다. 일반 피격에 화면 전체 흔들림은 없습니다. 치명타·보스 패턴은 `ScreenShakePresenterLogic.PlayLocalGated`가 공용 우선순위·쿨다운·모바일 감쇠·Reduced Motion 정책을 거쳐 GridSurface만 흔듭니다. 건너뛰기·MISS·BLOCK은 흔들지 않으며 Stop에서 보드 위치를 복원합니다. `RenderHealthTrail/UpdateHealthTrail`은 충돌 시 즉시 갱신된 실제 HP 뒤에 0.1초 유지 + 0.3초 감소 레이어를 표시하며 배속·일시정지를 따릅니다. 회복·최대 HP 변경·Reduced Motion은 즉시 정착하고, 슬롯별 복제 레이어는 Stop에서 제거합니다. 숫자는 배우와 별도 부모에 생성되어 사망 직후에도 마무리되며, 전투 종료 시 즉시 정리합니다. 지연 표시 타이머는 세대 번호와 종료 시 일괄 해제로 다음 전투에 누출되지 않습니다.
- **Manual Exploration Empowered Boss State**: 수동 탐험 중 테마별 채집 이벤트(`evt_luminous_bloom_*`)에서 [채집하기] 선택 시 발동 소대에게 테마 희귀 채집 재료를 지급하고, 던전 일반 보스를 `EMPOWERED` 상태(HP 1.5배 비례 스케일링, 공격력/마력 1.5배, 보상 1.25배)로 원자적 전이(`ManualExplorationBossDomainLogic:EmpowerMainBoss`)시키며, 던전 내 모든 소대에게 분노한 포효 월드 알림을 전파합니다. 원샷 필터링을 통해 보스가 생존하고 아직 강화되지 않은 상태에서만 이벤트가 출현합니다.
- **Shared Boss Combat Architecture (`SHARED_INCREMENTAL_V1`)**: 일반·히든·차원 침략자 보스는 `SharedBossEncounterDomainLogic`(보스 생애주기·참가 슬롯 3개 관리·공동 HP 권위·실측 기여도 분배), `SharedBossCombatPolicyLogic`(소대 간 휴전 및 효과 격리·보스 단일 어그로 결속·파티별 iFrame 분리·고정 보스의 대상 파티 사거리 확장 `RefreshAnchoredReach`), `SharedBossClockSupportLogic`(Run 단일 시계 50ms×20=1,000ms=1던전틱·외부 AI 진행 및 난입)으로 역할을 분리합니다. 공유 보스의 슬롯·전투 제한·기본 능력치·기여도 가중치와 최소 지분·위협 규칙은 `ExplorationNumericRuleData`에서 한 번 읽어 캐시하며, 시계는 기존 `CombatRuntimeRuleData.STEP_MS`와 `SHARED_BOSS_MS_PER_DUNGEON_TICK`을 사용합니다. 자신의 공유 보스전에 교전 중인 보스만 노드 이동 및 이동 게이지 충전을 동결하며, 비교전 히든 보스·차원 침략자는 기존 게이지·기동력·동률 순서에 따라 이동·침식·접촉 처리를 계속합니다. 실패한 던전 경계에서는 해당 경계 substep의 RAM 변경만 복원하고 이전 성공 substep을 보존합니다. 처치 시 실측 기여도에 따라 공통 풀과 보스별 영수증을 멱등 처리합니다.
- **Live Manual Combat (`LIVE_V1`, 2026-10-22)**: 새로 시작한 Run은 `manual.rules.manualCombatPacing="LIVE_V1"`을 기록하고, 플레이어의 수동 몬스터·엘리트·이벤트·라이벌 전투를 `RunBattle` 한 번으로 미리 계산하지 않는다. `START_COMBAT`은 `HeadlessCombatLogic:BeginLiveBattle`로 전투 상태와 등장 큐만 만들어 `manual.liveCombat`(RAM 전용, 클라 투영 없음)에 두고 LIVE 재생을 돌려준다. `PlayerRunStateComponent:UpdateLiveCombatFrame`이 공유 보스와 같은 직렬화 프레임 작업(`SHARED_BOSS_FRAME`) 안에서 벽시계만큼 `AdvanceBattleTo`로 진행하고, 커서 이후 큐만 `ReceiveSharedBossReplay`로 보낸다(전송 식별자는 공유 보스와 같은 `bossInstanceId`/`combatId` 필드에 라이브 스트림 id를 싣는다). 승패가 정해진 프레임에 분리 사본에서 `SupportCompleteLiveCombat`이 `FinishLiveBattle`(END·결과 조립) 후 기존 `SupportApplyManualCombatOutcome`(HP·패배·약탈·보상·드롭·저널)을 그대로 실행하고 성공 시에만 RAM Run을 교체한다. 전투 중 결정되지 않던 드롭은 END 큐의 `deathDrops`로, 보상 요약·패배 문구는 마지막 묶음으로 보낸다. 던전 시계는 전투 중 멈춘다(기존 재생과 동일). ACK는 결과 확정 전이면 `BATTLE_REPLAY_PENDING`으로 거절한다. 명령 없는 라이브 진행 결과는 `RunBattle`과 틱 단위로 같다(`tools/msw/tests/combat/live_manual_combat_parity_regression.py`). 이전 Run·자동 탐험·NPC 전투는 계속 `RunBattle`을 사용한다. 접속 종료 시에는 기존 ephemeral Run 포기 흐름을 그대로 따른다.
- **서버 시뮬레이션 분할 처리**: `HeadlessCombatLogic`이 서버 프레임마다 전체 시뮬레이션이 공유하는 8ms 연산 예산을 관리합니다. 요청에서 실행하는 일반 전투·자동 탐험·챔피언십은 완결된 전투 틱/탐험 행동/공유 보스 단계 사이에서 네이티브 `wait`로 양보하고 다음 실제 `OnUpdate` 이후 이어갑니다. 전투별 cue 예산과 임시 계산 상수는 대기 전에 해제하고 재개 때 다시 연결합니다. `RunBattle` 반환값·틱·RNG·보상·리플레이 형식과 기존 계정 업무 직렬화·RAM 원복·시즌 CAS 경계는 유지합니다. 네이티브 `PlayerRunStateComponent.OnUpdate`는 시간만 누적하고 계정당 단일 타이머 작업을 예약합니다. `ScheduleSharedBossFrame` → 기존 계정 업무 직렬화 → `UpdateSharedBossFrame`이 Run을 다시 검증하고 공유 시계와 NPC의 일반 전투도 완결된 틱 사이에서 양보합니다. 대기 중 프레임은 부분 변경된 Run을 읽지 않고 시간만 같은 프레임 누적에 더하며, 작업 완료 뒤에만 replay를 게시합니다. 요청 ingress가 이미 기다리는 사용자 명령을 표시했다면 다음 백그라운드 프레임 작업은 양보합니다. 새 delta가 50ms에 못 미쳐도 이미 수락한 부채는 처리할 수 있습니다. 예산은 원자적 단계 사이에서 검사하는 목표값이므로 무거운 단일 단계·초기화·결과 조립이 8ms를 넘을 수 있습니다. 스케줄러 상태는 저장하지 않고 기존 저장 버전·ID·영수증은 변경하지 않습니다.
- **분할 작업 공정성과 시계 재진입**: 대기한 시뮬레이션은 FIFO 순서로 다음 프레임의 실행 기회를 받습니다. 사용되지 않은 기회는 콜백 재개 여유(기본 250ms) 뒤 회수되어 취소된 요청이 뒤 작업을 막지 않습니다. `SharedBossClockSupportLogic.IsAdvancing`은 호출 중인 Run만 RAM에서 표시하며, 그 Run의 NPC 보스 합류는 참가만 확정하고 바깥 시계에 진행을 맡깁니다. 네이티브 프레임의 보스 자동 처리도 전투 전체 완료 루프를 호출하지 않습니다. 시계의 전체 배치 원복/재진입 보류는 새 delta를 수락하지 않았음을 반환하며 `PlayerRunStateComponent`가 해당 시간을 `pendingMs`에 한 번 되돌립니다. 이미 수락한 부분 단계의 부채는 중복 복구하지 않습니다. 월드 종료 뒤 새 계산은 거부하고 대기열·Run 표시를 정리합니다.
- **공유 보스 수동 참가 경계**: `TryJoinFromLegacy`는 수동 플레이어에게 `BOSS_PREPARATION_REQUIRED`와 `pendingSharedBoss`만 기록한다. `BuildPreparationReplay`는 분리된 Run 복사본에서 현재 보스·기존 참가자와 내 대원의 정지 미리보기를 구성한다. `SupportStartPreparedCombat`의 `START_COMBAT`에서만 실제 참가·확정 배치를 적용한다. 첫 입장과 난입 모두 동일하며 자동/NPC 참가 경로는 배치 대기를 생략한다. `BuildRosterReplay`는 과거 전투 큐 대신 현재 장면을 전달하고 `TakeReplayChunk`는 클라이언트 준비 확인 이후 새 큐·최종 END만 보낸다. `ReceiveSharedBossReplay`는 Run·보스·전투 ID가 맞는 LIVE 화면에만 전달한다. `AppendReplayCues`는 수용 여부를 반환하며 오케스트레이터는 수용된 청크의 승리 요약만 예약한다. 임시 Run 명령은 JSON 전송본을 역직렬화하지 않고 RAM 초안을 발행하여 빈 owned/events/chargeRoots를 보존한다. `UniqueSkillEffectPolicyLogic.States`는 구형 누락 컨테이너와 evolution 별칭을 복구하고 `BindRuntime`은 복사 후 실제 보스 유닛을 재연결한다.
- **공유 보스 재생·지도 관측**: `HeadlessCombatLogic`은 현재 v13 규칙을 기본값으로 두고 런타임에 `simRuleVersion`을 고정한다. 체크포인트·로스터도 이 버전을 유지하여 결과 전용 구형 분기로 빠지지 않는다. 준비 로스터는 LIVE가 아니며 `CombatReplayDirectorLogic`의 LIVE 커서는 현재 공유 틱에서 시작한다. 지도는 살아 있는 보스의 현재·직접 인접 노드만 공개한다. `SupportAnimatePartyMarker`는 이동 중 `presentationObservationNodeId`를 출발 노드로 유지하고 완료·취소 시 해제하여 목적지 보스의 순간 노출을 막는다. 2026-10-16부터 걷는 동안에는 노드뿐 아니라 간선도 출발 노드 기준(`BuildEdgeDTOs(manual, 출발, BuildMoveSet(출발))`)으로 그려, 처음 가는 목적지의 간선·이웃 노드는 도착한 뒤에만 나타난다(`SupportRender`도 같은 기준). 도착 시 `ManualExplorationMapPresenterLogic.ArmRevealFade`가 1초 안에 새로 켜지는 노드(CanvasGroup)·간선(색 알파)을 0.35초에 걸쳐 페이드인한다. 노드·간선·라이벌 풀은 복제 직후 엔티티를 꺼 둔다(`AcquireNode`/`AcquireEdge`/`AcquireRival`). MSW `Clone`은 템플릿에서 꺼져 있던 자식까지 켜므로, 그대로 두면 새 노드가 렌더되기 전 한순간 프리팹의 보스 마커(빈 흰 초상화와 HP 바)가 보스와 무관한 노드에 비쳤다(2026-10-17). 자동 진행의 `탐험 포기` 확인 팝업이 열려 있으면 걷기 타이머는 진행 시각을 밀며 서 있는 자세로 멈춘다. 이동 시작 시 그래프 좌표의 X 차이에 맞춰 지도 미니 아바타의 `AvatarGUIRendererComponent.FlipX`를 오른쪽=true·왼쪽=false로 설정한다. 수직 이동과 도착 대기에서는 직전 방향을 유지하고 이름·노드 라벨은 뒤집지 않는다. 수동·자동 관전 모두 같은 이동 경로를 사용한다. `HideCombatContextActions`는 교전 진행·틱 진행 버튼을 잠금 해제 이후에도 숨긴다. 실제 패배는 기존 `ChooseBossRetreatNode`·패배 커밋 경로의 두 연결 우선 후퇴를 사용하고 보스 잔여 HP를 보존한다.
- **공유 보스 토벌 연출 경계 (2026-10-05)**: `FinalizeDefeat`는 커밋이 성공한 뒤 소대별 화물 증가분(`ManualRewardSummaryDomainLogic.BuildCandidate("BOSS", 처치 전, 처치 후)`의 행)을 `settlementReceipt.rewardRows`에 남긴다. 지급은 기존 분배·실체화가 이미 끝냈고 이 행은 표시용이다. `TakeReplayChunk`는 terminal 청크에 영수증이 있을 때만 `BuildVictoryPresentation`의 `victory`(공개 소대명·기여도·보상 대상 여부·피해/방어/치유 비율, 받는 소대의 보상 행, 보스가 화면에 떨어뜨릴 전체 전리품으로 모든 소대 보상 행을 아이템별로 합친 `dropRows`)를 붙이며, 키 이름은 `CopyClientSafe` 제거 대상(seed·snapshot·trace·settlement)을 피한다. 클라이언트에서는 `ExpeditionCombatSessionOrchestratorLogic`(PRESENTATION)이 `BossVictoryOverlayLogic`(UISHELL)에 보관·표시를 맡기고, 그리기는 `BossVictoryPresenterLogic`, 보상 행 이름·아이콘은 결산 화면과 공유하는 `RewardRowPresenterLogic`(둘 다 PRESENTATION)이 한다. 보스 사망 연출은 `PlacementCombatPresenterLogic`의 사망 시계에 `PlacementBossDeathPresenterLogic`(PRESENTATION)이 연쇄 폭발·점멸·흔들림을 얹는다.
- **지도 보스 교전 표시**: `PlayerRunStateClientProjectionSupportLogic.IsBossEngagedForProjection`은 보스 종류별 공유 전투의 `ENGAGED` 상태와 활성 참가자를 확인해 `bossHealth`·`hiddenBossHealth`·`dimensionalInvader`에 `engaged` 불리언만 전달합니다. 공유 기록이 있으면 비활성 과거 참가자나 구형 세션 상태로 교전을 되살리지 않으며, 공유 기록이 없는 구형 Run만 기존 세션/배우 상태를 읽습니다. `ManualExplorationMapViewPolicyLogic.BuildNodeDTOs`는 현재/인접 여부로 보스 가시성을 정하고 `bossEngaged`를 생성합니다. `ManualExplorationMapGraphPresenterLogic`은 교전 상태만 바뀌어도 렌더를 갱신하고 `ManualExplorationMapPresenterLogic.ApplyBossNodeMarker`는 `CombatBadge`의 활성·문구를 갱신합니다.
- **지도 보스 이동 표시**: `CaptureBossObservation`은 이동/후퇴 명령의 이전 공개 스냅샷에서 보스 표시 DTO만 복사해 클라이언트 임시 `presentationBossObservation`에 보관합니다. 자동 재생도 위치 변경 전에 같은 관측을 보관합니다. `SupportAnimatePartyMarker`는 걷는 동안 이 관측을 사용하고 도착 시 해제하며, 화면 종료·타이머 정리에서도 해제합니다. `ReconcileBossMarkerMotion`은 종류·실제 monsterId가 같은 히든·차원보스의 이전/현재 노드가 모두 현재 관측 범위(`bossObservable`)일 때만 기존 `BossMarker` 전체를 이동시킵니다. 같은 스냅샷 재렌더는 이동을 재시작하지 않으며, 새 이동은 진행 중 위치에서 이어갑니다. 처치·비공개·화면 종료·풀 해제 시 타이머와 위치 오프셋을 복구합니다. 차원보스 active/defeated와 침략 상태도 렌더 캐시에 포함합니다. 서버 시뮬레이션·저장 스키마·키·영수증은 변경하지 않습니다. 호스트 회귀와 Maker 실행 검증은 구분하며, 이 변경의 Maker 검증은 Maker 실행 후 재개해야 합니다.
- **지도 보스 외형**: 환경 투영은 공유 전투에서 확정한 `monsterId`를 우선하고 기존 보스 배우의 ID를 대체 경로로 사용합니다. 첫 일반 보스 교전 전에는 `ProjectClientManual`이 전투 진입과 같은 던전 보스 풀의 첫 후보를 읽습니다. ID는 표시 DTO에만 추가하며 저장 원본·스키마를 바꾸지 않습니다. `BuildNodeDTOs`는 가시 보스에만 `bossMonsterId`를 붙이고 그래프 캐시는 보스 ID 변경도 반영합니다. `ApplyBossNodeMarker`는 `GetMonsterVisual`의 stand 썸네일을 84×84 기존 칸에 비율을 보존해 표시합니다. 전투 런타임·기여도 장부는 투영하지 않고, 이미지 누락 시 공통 슬라임이나 이전 보스 이미지를 표시하지 않습니다.

### 서버 요청과 경제 보안 경계

일반·히든 보스가 함께 교전해도 수동 입력 대기에는 두 전투를 모두 멈추며, 행동력 충전에 실제 사용한 던전 10틱은 두 전투에 각각 200단계로 반영한다. 늦게 참가한 보스전은 참가 이후 시간만 받고, 한쪽 토벌이 다른 전투를 멈추거나 던전 틱을 추가하지 않는다. `AdvanceAuthority`는 예외 발생 시 해당 호출 시작의 RAM 스냅샷으로 두 전투·던전 시간·정산을 함께 복원해 `SHARED_BOSS_CLOCK_FAILED`를 반환한다. 정상적인 오류 반환으로 끝난 기존 전이 실패는 수락한 단계와 재시도 정책을 유지한다. `AdvanceMapTick`은 기존 한 지도 틱 원복 경계를 사용한다. `AdvanceBattleTo`의 큐 예산·전투 상수와 공유 보스 전투 컨텍스트는 예외에서도 이전 바인딩으로 복귀한 뒤 오류를 전파한다. 새 저장 필드·버전·키는 추가하지 않는다. 동시 교전 회귀는 `tools/msw/tests/exploration/shared_boss_dual_clock_regression.py`에 둔다. Maker의 두 전투 정지·10틱 진행·예외 원복은 2026-10-13에 확인했으며 실제 범위는 [검증 기록](Operations/Runtime_UI_Verification.md#발자국공유-보스던전-공통-시계-maker-검증-2026-10-13)에 남겼다.

수동 지도 시간은 플레이어 행동 간격이 소유한다. `ManualExplorationRunDomainLogic.AdvanceDungeonTick`의 `SharedBossDungeonTickPort`를 `ExplorationDomainCompositionLogic`이 연결하고, `SharedBossClockSupportLogic.AdvanceMapTick`이 같은 던전 1틱 안에서 공유 전투 20단계와 환경·게이지를 진행한다. 이미 받아들인 LIVE 소수 시간은 다음 경계까지의 남은 단계에 반영한다. 전투가 먼저 끝나도 요청한 던전 경계는 완료하며, 실패 시 한 지도 틱 전체를 기존 RAM 원복 경계로 되돌린다. NPC 행동 선택은 수동 스케줄러에 맡기므로 `ResolveExternalRoutes`를 중복 호출하지 않는다. NPC의 `ResolveSharedAutoBoss`는 수동 Run에서 참가만 확정한다. `IsPlayerCombatActive`가 거짓인 수동 Run은 프레임 누적을 중단하고 다음 플레이어 행동이 시간 진행을 재개한다. 저장 키·버전·화물·영수증 형식은 변경하지 않는다.

플레이어 배치의 정지 판정은 `ExplorationRunQueryLogic.GetPlayerPreparationStopReason`이 기존 `preparedCombat`·`pendingSharedBoss`·미해결 노드/라이벌 전투로 계산한다. 서버 프레임, 공유 전투, 던전 틱, 외부 행동 및 수동 스케줄러가 같은 판정을 사용한다. 배치를 만든 권위 틱까지만 확정하고 나머지 `combatDebtMs`와 프레임 대기는 버리며, 이미 확정된 `subTickMs`·HP·RNG·보상은 유지한다. 시작 실패는 정지를 유지하고 성공 뒤 새 시간만 진행한다. 정지는 해당 Run에만 적용한다. `IsBossMovementLocked`는 준비 대상과 진행 중 교전의 이동·이동 게이지를 막으며, 별도 저장 잠금이나 새 스키마 필드를 만들지 않는다.

구형 저장에 이미 종료·이동된 보스의 참가 대기가 남아 있으면 `PlayerRunStateSupportLogic.SupportRecoverFinishedBossPreparation`이 복구한다. 대상이 `DEFEATED`·`EXPIRED`이거나 다른 노드·비활성 상태이고 미완료 정산·라운드 종료·이탈 전이가 없을 때만 해당 `pendingSharedBoss`·`preparedCombat`을 해제한다. 이미 참가한 전투·pendingBattle·다른 보스 대기·보유품·영수증은 보존한다. `OnUpdate`와 소유권·버전 검증을 마친 명령에서 기존 저장/업무 가드를 따르며, 영구 Run은 dirty 경계, `EPHEMERAL_RUN_V1`은 RAM 교체를 사용한다. 취소된 개시는 재생 없이 기존 `RESUME_MANUAL`로 복귀한다. 정상 플레이의 배치 중 보스 이동·다른 탐험대 토벌을 허용하는 규칙이 아니다.

`TryJoinFromLegacy`는 히든·차원 보스의 활성 상태와 현재 노드를 참가 시 다시 검사한다. 이동 충돌은 이미 열린 플레이어 배치·다른 보스 대기를 덮어쓰지 않는다. 두 이동형 보스 드라이버는 공유 모드에서 플레이어 준비 뒤에도 같은 노드의 NPC 참가를 끝까지 처리하고 `REPLAY` 표시 우선순위를 유지한다. 구형 단독 전투의 중단 순서는 보존한다. `FinalizeDefeatBody`는 차원 보스 스킬석까지 기존 가방 확정·영수증 원복 경계 안에서 지급하고 나서 승리 보상 내역을 만든다. 드롭·분배·중복 지급 키와 저장 형식은 유지한다. 호스트 회귀와 구형 형식 재로드로 코드 경계를 검증한다. 2026-10-13 Maker에서 일반·히든·차원 보스의 선참가·후참가·NPC 토벌과 중복 정산을 확인했다. 이동 충돌의 모든 순서와 스킬석 품목별 검증까지 포함한 전수 실행은 아니며, 실제 범위는 아래 배속 검증 기록을 따른다.

`PlacementCombatPresenterLogic`의 공유 보스 원격 대원 풀은 `sharedBossActorSlots[1..6]`에 현재 유닛 ID를 연결한다. `FinishDeath`에서 엔티티·HP·효과·HP 잔상 참조와 이동 작업을 정리한 뒤 반환한다. 페이드 중 재진입은 죽은 소유자만 조기 정리하며 생존 슬롯을 덮어쓰지 않는다. 같은 유닛의 중복 SPAWN은 무시한다. 이 소유권은 클라이언트 재생 메모리에만 존재한다.

공유 보스의 프레임 시계도 기존 `OperationInProgress`·`WriteInProgress` 경계를 따른다. 직접 참가한 LIVE 보스전 또는 자동 Run에서만 프레임의 소수 밀리초와 저장 업무 대기 시간을 Run ID에 묶인 RAM에서 누적하고, 같은 Run이 유지될 때만 전투 단계로 넘긴다. 저장 불가 프로필과 퇴장에서는 진행하지 않는다. `PlayerRunStateComponent.OnUpdate`는 바깥 aggregate 또는 Run이 `FINISHED_UNCLAIMED`·`CLAIMED`이거나 기존 `IsPlayerTerminalForSettlement`가 플레이어 종료를 판정하면 프레임 누적·복구 대기를 해제한다. 보관된 다른 소대의 `ENGAGED` 전투는 재개하지 않으며, 정산 결과·영수증·재생 보관본을 프레임 갱신으로 변경하지 않는다. 동시에 진행하는 보스전은 `bossInstanceId` 정렬 순서로 처리하고, 각 보스전 안의 동시 전멸은 `partyOrder` 순서로 후퇴를 처리한다. 안전 노드 점유가 보스 테이블의 해시 순서나 저장 재로드 순서에 좌우되지 않는다.

`CombatReplayDirectorLogic`은 LIVE 시작과 `SetSpeed`에서 현재 Run·보스·combat 및 단조 증가 요청 순서와 카탈로그 배속(0.5/1/2)을 `GameRequestBridgeExplorationLogic.RequestSharedBossPlaybackSpeed`로 전송한다. 서버는 기존 인증·호출 제한·계정 큐 뒤 활성 참가를 재검증하고 `PlayerRunStateComponent._T.sharedBossPlaybackSpeed`와 이미 예약된 같은 Run의 프레임 작업 배율을 함께 갱신한다. 예약 이후 배속을 바꿔도 다음 delta부터 새 배율을 사용하고 기존 누적 시간은 다시 환산하지 않는다. `OnUpdate`가 새 delta에만 배속을 곱하므로 이미 환산된 pendingMs·combatDebtMs·지도/자동 시뮬레이션 틱은 중복 배속하지 않는다. 일반·히든 보스와 이동·게이지·환경 경계가 단일 `AdvanceAuthority`를 공유한다. 미응답은 최신 선택만 1초 간격 재전송하고 같은 요청은 멱등 처리한다. 성공 시 replay-ready도 해제하며 기존 CHUNK의 speedControl ACK는 현재 요청만 완료하고 전투 진행 신호로 취급하지 않는다. 새 접속·구형 클라이언트는 1배속이며 기존 저장 형식·영수증은 유지한다. 회귀는 `tools/msw/tests/exploration/shared_boss_playback_speed_regression.py`에서 실제 mLua·CSV를 실행한다. 2026-10-13 Maker에서 LIVE RPC·버튼 이벤트·ACK와 실제 2배속 서버 프레임을 확인했다. 검증 중 발견한 RequestRateLimitData의 중복 sortOrder는 배속 행을 175로 바꿔 해결했다. [Maker 검증 기록](Operations/Runtime_UI_Verification.md#발자국공유-보스던전-공통-시계-maker-검증-2026-10-13)에 입력·결과·저장 범위를 구분했다.

`SharedBossClockSupportLogic.ResolveExternalRoutes`는 경계 시작 때 정렬한 행동 후보를 실행 직전에 현재 Run에서 다시 조회하고 게이지·동결·선택/전투 대기·교전/종료 상태를 재검사한다. 앞선 소대의 전투가 뒤 소대의 게이지를 소비하거나 동결하면 그 후보만 건너뛰고 정상 경계를 유지한다. 이동 보스도 실행 직전에 게이지를 재검사한다. `PrepareActionGauge`는 공유 시계의 `deferred`를 받으면 즉시 `ACTION_GAUGE_DEFERRED`를 반환하며 자체 틱 진행을 반복하지 않는다. 준비가 끝나지 않았거나 여전히 동결된 결과는 `ACTION_GAUGE_NOT_READY`로 구분하고 `ok=false/code=OK`를 반환하지 않는다. 실제 실행 실패의 경계 원복·재시도·복구 선택 정책은 유지한다.

공유 보스 참가의 `TryJoin/EnsureRuntime/AppendPartyUnits`는 스냅샷·전투 생성 실패를 전파하며, `TryJoin`의 RAM 원복은 기존 참가 소대와 역사적 기여도까지 보존한다. 실제 생성기가 invalid를 반환한 전투를 기본 능력치로 대체하지 않는다.

공유 보스의 전멸·시간 초과 처리와 시계 경계 원복은 `MasterDataValueLogic.CaptureTableState/RestoreTableState`의 같은 RAM 객체 보존 계약을 사용한다. 패배 처리 실패를 성공한 detach로 소비하지 않으며, terminal 전투의 미완료 전이는 추가 피해·RNG 진행 없이 재시도한다. 기존 저장 형식의 공유 LIVE 보스도 `MarkSharedBossReplayReady`가 동일 Run·보스·전투 ID를 확인해 수신을 시작한다. `EPHEMERAL_RUN_V1` 헤더에 대응하는 RAM이 없으면 저장 상태로 대체하지 않는다.

공유 보스 자동 관전의 `StartAutoReplay`·`FinalizeAutoReplays`·`PublishAutoReplay`는 같은 보스 도메인이 소유한다. 참가 시점 roster와 cue 위치만 기록하고, 종료 기록 게시는 `ExecuteTransition`의 HP·보상 commit과 함께 원복된다. `ReleaseUnobservedReplayCues`는 미완료 자동 관전 기록도 독자로 취급한다. 완성본은 기존 자동 전투 대기열과 ACK 경로를 따르며, 완료된 LIVE 패배 기록은 `ManualCombatOutcomePresenterLogic`이 현재 확정된 패배 정보로 처리한다. `ClearAutoReplayObservers`가 수동 인계·terminal 결과에서 RAM 커서를 제거한다. 진행 헤더·저장 체크포인트·영수증 형식은 유지한다.

- 공개 Server RPC는 등록된 GameRequestBridge Logic에서만 노출하며 실제 선언과 RequestRateLimitData 집합을 대조합니다. 선택형 업적의 `RequestClaimObjectiveChoice`도 같은 등록·소유권·요청 수명 규칙을 따릅니다. 진입 즉시 엔진 senderUserId와 실제 Player Entity/부착 Bridge 및 입력을 검증하고 계정별 FIFO(대기 최대 16개)를 거칩니다. 준비된 계정의 실행은 `RunAccountOperation`을 통과하며 운영 회수·복원·대기 작업 재개는 대상 계정 경계를 애플리케이션에서 한 번만 획득한다(요청자 경계 중복 획득 금지). 월정액·출석 타이머와 유료 구매 콜백도 이 계정 경계를 공유합니다. 외부 저장 대기와 롤백까지 점유하고 자동 저장은 점유 중 실행하지 않습니다. 로그인 훅은 RequestReady를 열기 전 bootstrap 구간에서 수행합니다.
- RequestRateLimitData의 functionName/logicName이 실제 선언의 단일 매핑입니다. bootstrap은 Room당 한 번 native 총량·함수별 제한을 등록하고 SecurityReady를 엽니다. 서버 로컬 token bucket도 같은 정책을 적용합니다. 데이터가 필요한 외부 요청은 LoadComplete·LoadSucceeded·RequestReady가 모두 참이어야 하며, Closing 상태에서는 새 계정 작업을 받지 않습니다.
- `GameRequestBridgeSupportLogic:RunRequest`는 대기열에서 꺼낸 Bridge의 소유권·유효성을 확인한 뒤 요청 ID를 초기화합니다. 저장 대기 중 로그아웃으로 Bridge가 제거되면 종료 후 해당 핸들에 다시 접근하지 않고 계정 대기열을 정리합니다. 업무 예외의 저장 차단 정책과 살아 있는 요청의 FIFO 순서는 유지합니다.
- `PlayerSaveCoordinatorComponent.RunAccountOperation`·`RunSerializedSave`의 예외 로그는 오류 코드·내부 작업 reason·오류 값의 타입만 남긴다. 계정/요청 데이터가 포함될 수 있는 예외 원문을 출력하거나 오류 객체의 `__tostring`을 실행하지 않는다. 예외 뒤 저장 차단·실패 반환·점유 해제는 그대로 유지한다.
- 2026-10-20 리그 상자 자동 복구: 최초 저장 확인 뒤에도 결과가 불명이면 제출 문자열·저널·변경 후 payload·세대를 유지하고 UoW는 원상 복구한다. RequestReady/LoadComplete는 유지하되 Resources·League 및 같은 물리 키의 모든 논리 구성원을 쓰기 차단한다. UoW 진입·직접 자원 적용·원자 저장·주기/퇴장 저장이 같은 보호 범위를 따른다. 독립 영역은 계속 저장하며 전체 입력 차단과 수동 재확인 요구는 해제한다. 서버 타이머가 최대 3회차만 확인한다(회차당 조회 최대 3회, 추가 IO 시작 예산 15초, 기존 2초 대기). credit 오류는 최소 60초 간격, 그 외는 최소 10초에서 늘린다. 이미 실행 중인 네이티브 AndWait를 취소한다는 보장은 없다. 데이터 충돌·잘못된 조회 결과는 추가 회차를 중지한다. 완전한 ACK 또는 같은 저널과 모든 제출 물리 값이 일치할 때만 저장 결과를 확정하고, 보호 도메인 세대 확인 뒤 메모리를 복구한다. 미저장은 기존 엄격한 판정 조건에서만 확정한다. 독립 도메인의 최신 값·진단 잔액은 유지한다. 퇴장은 타이머를 정리하고 보호 키를 제외한 저장을 UserLeave 안에서 끝낸다. 미확정 키는 오래된 RAM으로 덮어쓰지 않는다. 리그 저널 키는 이미 저장돼 있던 chest.grantOperationId를 사용한 opsjournal:<operationId>이며 계정 도메인 스키마/버전은 그대로다. 기존 DE_ACCOUNT_JOURNAL v1에 chestRecovery(거래·정산 ID·선택 슬롯)만 선택 필드로 추가한다. 새 로그인 훅은 새로 읽은 수령 상태·기존 지급 영수증과 이 저널을 대조하며 보상을 재계산/재지급하지 않는다. 반출된 저널이나 정리된 오래된 영수증 때문에 이미 선택한 상자를 다시 열지 않는다. 조회 실패를 미지급 증거로 취급하지 않으며, 모순된 영수증은 해당 물리 영역을 격리한다. 조회는 미확인 정산 상자가 있는 로그인에서만 1회이며 정상 계정의 quarantine 읽기를 추가하지 않는다. `PersistenceIncidentLogic`은 계정의 저장·로드를 실행하지 않는 진단 전송자다. 호출자가 소유한 사건 ID에 서버가 관찰한 로드 단계·NEW/RETURNING/UNKNOWN 판정·시도 횟수·준비 상태·예외 종류/발생 지점을 읽기 전용으로 덧붙인다. 이벤트가 제공한 프로필은 우선 보존하며, 유저 엔티티 조회나 부가 진단 접근이 실패해도 기본 사건을 보낸다. 부가 진단 실패는 DIAGNOSTICS_UNAVAILABLE로 구분한다. 작업·맵 이름은 100바이트 상한 안에서 UTF-8 문자 경계를 보존한다. 수집기 성공은 pcall 성공과 true ACK를 함께 요구하며, 예외 후 재시도 소진도 최종 실패로 기록한다. 화면 안내 실패와 전송을 분리하고 TERMINAL/UNRESOLVED는 진행 표본보다 우선하고 실패끼리는 접수 순서를 유지한다. 선두 실패의 첫 시도는 0.01초로 예약하며 새 실패가 기존 재시도 대기를 취소하지 않는다. 네이티브 `UserDisconnectEvent`와 `KickReason.WorldError`도 서버에서 관찰해 별도 사건 ID와 관련 초기화 사건 ID로 보낸다. 게임 런타임 시작 전 실패나 프로세스 종료 자체는 이 경로의 관측 범위가 아니다. `AccountMaintenanceOverlayLogic`은 초기화와 저장 복구의 표시 점유를 따로 관리한다. 한쪽 완료나 늦은 응답이 다른 안내를 해제하지 않는다. 상세 오류별 경계는 `Docs/Operations/Live_Release_Hardening.md`의 저장 장애 복구 절을 따른다.

표시 설정 오류 완화(2026-10-19): `PlayerResourceMigrationSupportLogic`은 알려진 형식의 `Resources.audioSettings`·`displaySettings` 손상에 한해 잘못된 음량/접근성 필드를 기본값 또는 범위 안의 값으로 보정한다. 정상 필드와 추가 필드는 유지하며, 현재 스키마의 경제 영수증 정리를 이 보정 때문에 실행하지 않는다. `AccountMigrationLogic`의 `quarantineKeys`를 받아 `PersistenceBootstrapWriteBatchLogic.AddQuarantineCopies`가 `quarantine:presentation:<GUID>:<physicalKey>`에 정확한 원문을 추가한다. 원문 사본과 보정 계정은 하나의 bootstrap 원자 저장이며 두 ACK가 모두 있어야 로드를 연다. Resources가 PlayerCore와 묶여 있으면 묶음 원문 전체를 보관한다. 복사할 원문이 없거나 키/크기 한도를 넘으면 덮어쓰지 않는다. 일반 계정은 사본을 추가하지 않고 정상 재로드도 다시 보정하지 않는다. 미래 스키마와 경제 데이터 손상은 이 완화 대상이 아니다.

튜토리얼 장애 격리(2026-10-19): `TutorialFlowLogic`의 시작 확인 전송과 응답 복구 Load는 초기화 세대별 각각 최대 3회다. 준비/일시 서비스/요청 압력 오류만 재시도하고 검증 거절·FEATURE_DISABLED·원인 불명 SAVE_FAILED는 재전송하지 않는다. UI 대상 탐색은 기존 10초 설정에서 경고만 남기고 계속 돌던 동작을 끝내고 해당 세션의 안내를 중지한다. `SuspendGuidance`는 안내·타이머·로컬 대기열만 정리하며 completed/skipped/rewardGranted를 성공으로 만들거나 저장하지 않는다. 계정 전체 입력을 막지 않으며 새 초기화 세대는 예산을 재설정한다. 조회 예산 소진 뒤에는 후속 정상 계정 snapshot의 시작 확인 완료가 있어야 안내를 재개한다. 이 변경은 계정 저장의 미확정 경제 거래를 해결한 것으로 확대하지 않는다.

실패 원인 전달: `AccountMigrationLogic`의 `failureDomain`·`detailCode`를 `FailLoadResult`까지 보존해 `LOAD_FAILURE_SCOPE`로 기록한다. 기존 generic 코드와 진단 호환성은 유지한다. 전체 도메인 격리나 모든 오류의 자동 복구가 구현된 상태는 아니다.
- 문자열 한 개 16 KiB, 요청 값 합산 예산 32 KiB, 노드 512개, 테이블 깊이 8을 입력 경계로 둡니다. 정수·유한수·dense array 검증은 용도별 서버 정책과 함께 적용하며, JSON 문자열은 파싱 전 길이·중첩을 제한합니다.
- 시장의 미해결 입찰 및 전역 ACK 전 로컬 기록, 환불 영수증은 일반 최근 이력 정리에서 제외합니다. 공개 DTO는 내부 financialOps/bidOperations 및 소유자 식별자를 포함하지 않아야 합니다.
- 운영자 권한은 ProfileCode 키의 단일 `roster:v2` 문서를 새 값으로 CAS하여 역할 변경·보안 관리자 수·대기 승인을 함께 직렬화하고 stale 저장 캐시를 거절합니다. 최초 제작자 식별자는 명부의 1회 자동 생성에만 쓰이며 문서 생성 뒤에는 권한 폴백이 아닙니다. 첫 공동 보안 관리자는 즉시 추가하고 이후 승격과 활성 보안 관리자 해임은 서로 다른 관리자 두 명의 7일 내 승인을 요구하며 마지막 보안 관리자 해임은 거절합니다. 기존 v1 사용자별 항목은 운영자 로그인 시 자동 이관합니다. roster:v2가 존재하면 이관 저장 실패·경합 중 철회·명부 용량 초과에서 옛 v1 권한으로 되돌아가지 않고 거절합니다. 아직 이관되지 않은 ProfileCode의 REVOKE도 새 명부에 enabled=false 행을 저장해 이후 v1 이관을 막습니다. 철회 시 남은 승인 요청을 취소하며, 새 철회 행도 OPS_ROSTER_MAX 용량을 적용합니다. roster:v2 자체가 없는 상태의 v1 읽기 호환만 유지합니다. 결제는 영구 영수증을 먼저 대조하며 판매 종료 CHARGE 상품의 정의를 별도 보존해 이미 성립한 구매를 이행합니다. 신규 판매 노출과 구매 이행 여부는 별도 카탈로그 인덱스가 소유합니다.
- WorldConfig의 PlayerEntityAuthorityCheck/ServiceAuthorityCheck/RestrictedPlayerEntitySync를 활성화했습니다. 이후 Maker 검증은 [병합 당시 기록](../Archive/Operations/20260911/Develop_UI_Merge_Verification_20260911.md)의 범위에 한정되며 Published 저장·실결제 성공을 뜻하지 않습니다. 현행 복구·검증 절차는 [런북](Operations/Release_Runbook.md#이적시장-미완료-거래-복구)과 [Private Release 매트릭스](Operations/Private_Release_Verification.md), 도입 근거는 [당시 보안 기록](../Archive/Operations/20260911/Security_Hardening_20260908.md)으로 구분합니다.

### Expedition과 Exploration 용어 경계

탐험 선택 프리셋: `SquadDataComponent`의 선택 필드 `dispatchPresets`에 `PRESET:1`~`PRESET:3`별 `memberIds`·`version`·`lastActionId`를 저장한다. 필드가 없는 기존 계정은 빈 슬롯으로 읽는다. 은퇴·방출의 `RemoveCharacterFromAllSquads`는 떠나는 대원이 든 프리셋을 통째로 삭제한다(3인 고정이라 일부만 빼지 않음, 2026-10-09). 그 전에 저장된 프리셋은 은퇴 대원을 가리킬 수 있다. 기존 인증·요청 제한·계정 직렬화가 적용된 `RequestSetSquad`는 `PRESET:` 키를 `SquadApplicationLogic.SaveDispatchPreset`으로 분기하고, `SaveDispatchPreset` 결과로 응답한다. 서버가 3인 중복·소유권·출정 가능 상태·슬롯 버전을 검사한 뒤 Squads 도메인의 UnitOfWork로 저장한다. 정규 소대·activeSquadId·출정 상태는 변경하지 않는다. 동일 구성 저장은 쓰기를 생략하며, 실패는 롤백한다. `PlayerClientSnapshotProjectorLogic`의 전체/탐험 응답에 프리셋을 포함한다. `ExpeditionDispatchRosterViewSupportLogic`은 같은 MEMBERS 화면에서 슬롯 선택·저장·불러오기를 담당하고 성공 응답 후에만 저장됨을 표시한다.

`Exploration`은 던전 그래프, 자동·수동 런 상태, 매칭, 탐험 규칙과 콘텐츠 카탈로그를 소유하는 서버 권위 도메인입니다. 해당 구현은 `Exploration/` 아래에 둡니다. `Expedition`은 파병·정비·본부 화면과 전투 진입 연출처럼 이 도메인의 결과를 사용자에게 보여 주고 조작하는 클라이언트 화면·프레젠테이션 어휘이며, `Expedition/UI/`와 `Expedition/Presentation/` 아래에 둡니다. Expedition 계층은 Bridge와 공개 DTO를 통해 Exploration을 소비할 수 있지만 탐험 런 규칙이나 권위 상태를 다시 소유하지 않습니다. 새 클래스는 이 책임 경계로 이름과 위치를 고르며, 기존 공개 클래스명은 대량 rename하지 않습니다.

### 등록된 Catalog에 책임을 모으는 규칙

MSW의 `@Logic`은 `.mlua`만 추가해서는 런타임에 등록되지 않습니다. Maker가 생성한 같은 이름의
`.codeblock`까지 존재하는 등록 경계를 먼저 확인하고, 독립 생명주기가 꼭 필요하지 않은 책임은 가장 가까운
등록 Catalog에 모읍니다. 미등록 Logic을 facade처럼 호출하거나, 같은 cache를 가진 wrapper를 하나 더 만드는
방식은 사용하지 않습니다.

#### `.mlua` 공개 표면과 Maker 등록 규칙

`.mlua` 수정은 먼저 **body-only 변경**과 **공개 표면 변경**으로 구분합니다.

- body-only 변경은 `@Logic`/`@Component`, `script ... extends ...`, property 선언, method 이름·매개변수·반환형·`@ExecSpace`를 그대로 두고 기존 method 내부 구현만 바꾸는 변경입니다. 기존 `.codeblock` identity와 호출 계약을 보존할 수 있지만, 작업 뒤에는 반드시 Maker Stop → Refresh Workspace → build/runtime 확인을 수행합니다.
- 공개 표면 변경은 property 또는 method의 추가·삭제·이름 변경, 타입·기본 선언 변경, method signature·`@ExecSpace`, script 이름·상속·종류 변경입니다. 단순 Play 재시작으로 끝내지 않고 Maker Refresh가 해당 `.mlua`를 다시 import해 `.codeblock`을 registry에 재등록하도록 한 뒤, singleton/Component 조회와 대표 `OnBeginPlay`·호출 로그까지 확인합니다.
- `.codeblock`은 Maker가 생성·등록하는 산출물입니다. 문제를 우회하려고 직접 만들거나 편집하거나 삭제하지 않습니다. 디스크에 `.mlua`/`.codeblock` 쌍이 있어도 active registry가 stale이면 `_LogicName`이 `nil`일 수 있으므로, 파일 존재만으로 등록 성공을 판정하지 않습니다.

공개 API를 유지한 대규모 데이터 이관은 body-only로 처리합니다. 예를 들어 `EquipmentCatalogLogic`은 기존 property와 method surface를 유지한 채 하드코딩 정의만 typed UserDataSet 로더로 교체했습니다. 반대로 새 query가 꼭 필요하면 호출부를 먼저 추가하지 말고 같은 변경에서 Maker 재등록과 런타임 positive log까지 완료합니다.

현재 최종 소유권은 다음과 같습니다. 왼쪽 명칭은 모두 제거된 과도기 미등록 명칭이며 새 코드에서 호출하지
않습니다.

| 제거된 과도기 명칭 | 최종 등록 소유자 | 응집 기준 |
|---|---|---|
| `InventoryCatalogLogic` | `InventoryOperationCatalogLogic` | 기본 stackable·인벤토리 연산 규칙·장비 판매 보상 |
| `RequestRateLimitCatalogLogic` | `PersistenceRuntimePolicyCatalogLogic` | 요청 제한·load/save/retry를 포함한 서버 런타임 정책 |
| `SettlementRewardCatalogLogic` | `ResourceEconomyCatalogLogic` | 지갑·보상 선택·정산 등급과 재화 지급 계산 |

호출 방향은 각각 `PlayerInventoryComponent → InventoryOperationCatalogLogic`, `PlayerBootstrapLogic →
PersistenceRuntimePolicyCatalogLogic`, `SettlementLogic → ResourceEconomyCatalogLogic`입니다. Catalog는 소비자를
모르고, 제거된 명칭으로 되돌아가는 alias나 흡수한 책임을 다시 분산하는 우회 호출을 두지 않습니다. 즉 상위 흐름은 하위
소유자를 알지만 하위 소유자는 상위 흐름을 모릅니다.

### 계수 자원 원장

세는 자원의 분류와 지급·소모 진입점은 `RootDesk/MyDesk/Economy/`가 소유합니다.

| 클래스 | 역할 | 책임 |
|---|---|---|
| `ResourceLedgerCatalogLogic` | CATALOG | `ResourceLedgerData` 로드·검증. `itemId → store`(물리 저장 위치) / `category`(의미 태그) 조회. 행이 없는 동적 계열(`skill_stone.<skillId>`) 접두사도 여기가 소유하며 `Contains`/`GetStore`가 그 계열까지 답한다 — 우편·상점 카탈로그의 FK 검증이 접두사 리터럴을 복제하지 않게 하려면 CATALOG에 있어야 한다(CATALOG는 DOMAIN을 호출할 수 없다) |
| `ResourceLedgerDomainLogic` | DOMAIN | 지급·소모의 단일 진입점. 호출부는 `itemId → 수량` 평면 맵만 넘기고 store를 모른다. 미등록 id는 `LEDGER_UNKNOWN_ITEM`으로 거부 |

기존 카탈로그(`ResourceEconomyCatalogLogic`, `InventoryOperationCatalogLogic`, `AllianceCatalogLogic`)는 삭제하지 않고
원장에 위임합니다 — 공개 surface를 유지하면 100여 개 호출 지점을 한 변경에서 손대지 않아도 됩니다.

도메인은 두 가지 적용 방식을 제공하며 쓰임이 다릅니다.

- `Grant` / `Spend` — 컴포넌트 핸들을 받아 store별 `*Once` writer로 **자체 영수증**을 남깁니다. 우편 수령과 시설 작업 비용·환불에 사용합니다.
  시설 시작은 보존된 lifecycle 영수증으로 먼저 중복을 막고, 신규 작업의 비용은 `lifecycle-job-cost:<jobId>`로 결합합니다. 시작 영수증과 재화 영수증의 정리 시점이 달라도 새 작업의 비용을 이전 요청의 영수증으로 생략하지 않습니다.
  시설 업그레이드도 보존된 완료 영수증을 차감 전에 확인하고, `facility-upgrade-cost:<facility>:<targetLevel>`로 비용을 해당 시설의 목표 레벨에 결합합니다. 스카우트·치료소의 시설 포인트는 같은 PendingJobs·Resources UoW 안에서 레벨 상승이 성공한 뒤에만 `retirementContributions.totalPoints`에서 빼며, 별도 포인트 영수증은 두지 않습니다. 1→5 구간 비용은 0이고 5→6부터 양수입니다. 기존 시설·최대 레벨 오류와 레벨/비용의 원자 저장 경계는 유지합니다.
  승급 작업(`PROMOTE`)은 시작 후 `RUNNING`·`READY` 모두 `FacilityJobDomainLogic.CancelJob`에서 `JOB_NOT_CANCELLABLE`로 거부하며 작업·재화·환불 영수증을 변경하지 않습니다. 기존 저장 작업의 환불률이 남아 있어도 취소할 수 없습니다. 과거에 이미 `CANCELLED`인 작업은 중복 응답만 반환하며 재지급하지 않습니다. 그 외 취소 가능한 시설 작업은 `CANCELLED` 상태로 재전송을 먼저 막고, 환불 영수증은 `lifecycle-job-refund:<jobId>`로 작업마다 구분해 다른 요청 대상의 환불을 누락하지 않습니다.
  `Spend`는 어떤 store도 쓰기 전에 전 store 지불 가능성을 먼저 증명해 부분 차감을 남기지 않습니다.
- `ApplyToPayloads` — raw payload table에 직접 더합니다. 상점 주문처럼 **이미 외부 영수증**(`shop-purchase:<actionId>`)을
  원자 트랜잭션 안에서 들고 있는 경로가 씁니다. 여기서 store별 영수증을 또 남기면 원장 normalizer가 나중에 정리해야 하는
  잉여가 됩니다.

`Resources`·`Inventory` 세 물리 저장소는 통합하지 않았습니다. 유료 재화는 2단계 결제(`BeginWalletDebit` + fingerprint)를
쓰고, Inventory payload는 장비 인스턴스를 함께 담아 메소가 바뀔 때마다 다시 쓰면 안 되기 때문입니다. 통합한 것은 분류와
API이며, 라우팅이 해법이고 이전이 아닙니다.

### ProjectReadiness의 basis-points convention gate

`ProjectReadinessLogic:EnsureReady()`는 Catalog·영속 도메인 registry·basis-points·콘텐츠 유효성 검증만 수행합니다. 전체 도메인 fixture와 자동 탐험/챔피언십 성능 시뮬레이션은 서버 시작 경로에서 실행하지 않습니다. Maker QA는 `_TestingFixtureRunnerLogic:RunReadinessDiagnostics()`를 명시 호출하며, 이 진입점은 readiness 성공 후 기존 `RunDomainFixtures()` 전체를 실행하고 published 환경에서는 거부합니다. 정상 시작과 QA 실행의 시간은 따로 측정합니다.

전체 콘텐츠 검증의 자동 호출은 ProjectReadinessLogic:EnsureReady()가 단독으로 소유한다. ContentValidatorLogic의 별도 OnBeginPlay 타이머를 제거해 시작 시 중복 검증을 없앴으며, 성공한 readiness는 캐시한다. 검증 실패는 계속 준비 완료를 차단하고, 명시적 ContentValidatorLogic:RunValidationSuite()는 최신 콘텐츠를 다시 검증한다.

Maker 경량 시작 검사(2026-10-07): 첫 클라이언트의 Load 성공 적용 이후 브리지 조립 지점의 결과 포트가 호출하는 GameRequestBridgeSessionLogic:RequestStartupSmokeAfterLoad(bridge)가 소유권·rate 정책을 검증하고 ServerOnly GameRequestBridgeMakerTestingSupportLogic:ScheduleStartupSmokeAfterLoad()를 서버당 한 번만 예약한다. 1초 후 SAFE(seed=1), 이어서 0.5초 간격으로 BOSS(seed=7)를 각 1회씩 실행한다(총 2회). 매번 새 테스트 대원 스냅샷(C001/C002/C003)을 사용한다. 동일 시드 재실행 비교는 자동 시작 검사에서 제외하고 기존 명시적 전체 QA에서 유지한다. 완료 로그는 samples=2 replayChecks=0이며, 실패 또는 1회 240ms 초과는 STARTUP_SMOKE_WARN으로 기록한다. 플레이어 저장·재화·보상을 변경하지 않고, 클라이언트와 서버 모두 Maker 환경을 확인하여 출시 환경에서는 실행하지 않는다. 세션 종료 시 대기 타이머를 해제한다. 이 검사는 전체 QA나 UI 검증을 대체하지 않는다. 2026-10-13 실측: 전투 상세 투영이 모든 NPC 전투의 매 틱마다 만들어져 BOSS 표본이 10초 서버 제한을 넘어 Play가 종료됐다. 재생되지 않는 전투의 투영 생략 후 Maker에서 SAFE 1,724ms·BOSS 3,329ms(`STARTUP_SMOKE_WARN`, 기준 240ms 초과는 남음)이다.


여러 도메인에 같은 단위 계약이 있어도 하위 Catalog가 서로를 참조해 검증하지 않습니다. 상위 composition
root인 `ProjectReadinessLogic`이 각 Catalog의 `EnsureLoaded()` 성공 후 다음 값을 한 번에 비교합니다.

- canonical: `_CombatDefinitionRepositoryLogic:GetCombatInteger("BASIS_POINTS")`
- consumers: Resource Settlement `BASIS_POINTS`, Exploration `BASIS_POINTS_FULL`, Champions League와 Snapshot Match의 `BASIS_POINTS_DENOMINATOR`

canonical이 0 이하이면 `BASIS_POINTS_CANONICAL_INVALID`, consumer가 다르면
`BASIS_POINTS_MISMATCH_<SOURCE>`로 readiness를 실패시킵니다. 이 검사는
`ProjectReadinessLogic → 각 Repository/Catalog` 방향의 상위 convention gate이며, 하위 Catalog끼리의
상호참조나 순환 의존을 만들지 않습니다. 새 공통 단위 계약도 같은 방식으로 상위 gate에 추가합니다.

### 기능 활성 설정 점검 (2026-10-01)

사용자 요청으로 `OperationalFlagData.GENERAL_MAIL_ENABLED.defaultValue`를 `true`로 변경했다. `OperationalFlagLogic.RefreshCatalog`는 공유 운영 문서의 값(또는 최초 문서 생성 전의 구형 개별 플래그 값)을 CSV보다 우선한다. 따라서 기존 DB에 저장된 `false`는 CSV 변경만으로 지워지지 않는다. 기존 월드의 활성화는 정상 운영 경로로 해당 값만 `true`로 변경하고 revision·실제 `IsFeatureEnabled` 결과를 확인해야 한다. 운영자의 이후 비활성 선택과 저장 조회 실패 시 차단은 유지한다.

초기 18개 운영 스위치와 카탈로그 CSV 207개의 비활성 행을 점검한 뒤 운영 화면 분리를 위해 `OPERATOR_ADMIN_ENABLED`를 추가해 현재 19개다. 아래는 후속 사용자 요청을 반영한 **현행 소스 기본값/데이터 상태**이며 게시 월드의 실시간 설정을 조회한 결과는 아니다.

| 항목 | 점검 결과 |
|---|---|
| 일반 게임 운영 스위치 | LIVEOPS·이벤트 보드·일반 우편·임무·대화·신규 시장 거래·상점 구매·장비 변경·보상 수령·분석 수집과 예약 공지 기능은 활성. 웰컴 샘플 공지 `WELCOME`와 샘플 환영 이벤트 `WELCOME_2026`는 제거했으며 공지를 작성하기 전에는 배너가 보이지 않는다 |
| 운영자 전용 스위치 | 운영 화면·플레이어 조회·보상 발송·자산/장비/장착 중 회수·예약 실행 기본값은 활성, 명령어 콘솔은 Maker 플레이에서 기본 활성이고 그 밖의 환경에서는 강제 비활성. Maker도 운영자 명부와 기능 설정을 따르며 모든 계정에 ALL 권한을 주거나 운영 스위치를 강제 허용하지 않는다 |
| 판매 중지 | 개척 패키지는 가격 확정 대기, 구버전 월드코인 월정액은 과거 결제 이행용이다. 치료제 상품 4종과 entitlement 2종은 폐지된 아이템이므로 활성화하지 않았다 |
| 폐기/호환 아이템 | 성장 카탈로그 62행·사용 카탈로그 60행은 스킬 조각·구형 각인 주문서·폐지 치료제/재료다. 현재 스킬석·혼돈 주문서와 치료소 경로는 별개로 활성이다. 구형 무기 20종의 일반 드롭 제외도 저장 호환용이다 |
| 개별 콘텐츠 | 구 임무/업적 4행은 현행 일일임무·단계 업적 체계와 분리된 비활성 행. 대화 좌·우 참여자 2행은 선택형 모듈이며 현재 단일 초상화 대화는 활성. 엠블럼 9종은 데이터에 기록된 표시 품질 사유로 제외, 리그 토큰 300개 상자 행은 신규 추첨 제외다 |
| 구현 내부 스위치 | ActiveRun V5 writer와 우선순위 큐 탐색/비교 스위치는 꺼져 있지만 기존 저장 writer·자동 탐색이 대신 실행된다. 페이지 넘김 구형 색상 1행·정산 구형 규칙 2행도 기능 전체를 끄는 스위치가 아니다 |
| 프로토타입 BM 정책 | `MonetizationPolicyData.enabledInPrototype=false` 4행은 유료 경쟁력 금지/외부 상품 결정 검증의 메타데이터다. 실제 월정액·에너지 구매의 활성 상태는 상품/서버 경로가 결정하며 이 값을 임의 활성화하면 검증 오류가 난다 |

현재 CSV를 읽은 운영 플래그 코드의 로컬 포트 검증에서 신규 기본 활성, 기존 비활성 override 우선, `SetValue`의 해당 플래그 CAS 변경·다른 값 보존·revision 증가, 이후 운영 비활성과 조회 실패 시 차단을 확인했다. 초기 Maker Play 시도에는 실행 컨텍스트가 없었으나 후속에 확보하여 실제 `SetValue("GENERAL_MAIL_ENABLED", "true")`가 성공했고 저장 revision 13·값 true·서버 활성 판정 true를 확인했다. 다른 일반 게임 플래그도 활성이고 `GM_MESSAGE_ENABLED`는 기존 override=false·실제 false다. `Navigate("OPEN_MAILBOX", "")` 전환 완료 뒤 `MODAL/MAILBOX`, `GetGeneralMail ok=true code=OK`, 저장 우편 6건·목록/동작 준비 true를 확인했다. MARKET 탭 전환 직후 이전 목록 0·목록/동작 준비 false와 거래 우편 조회 OK를 확인했다. 해당 확인 구간 새 오류는 없었고 빌드 오류 0이다. 보상 수령·새 우편 발송은 실행하지 않았으며 게시 월드의 별도 운영 설정은 미검증이다.

운영 화면·콘솔 분리(2026-10-01): `OperatorCommandLogic.CanOpenAdmin`은 `OPERATOR_ADMIN_ENABLED`와 운영자 읽기 권한을 확인하고, `CanOpenConsole`은 `Environment:IsMakerPlay()`와 별도 `OPERATOR_CONSOLE_ENABLED`, 요청자 운영자 읽기 권한을 확인한다. 서버 기능 응답은 현재 요청자의 `adminAuthorized`·`consoleAuthorized`만 전송하며 원본 운영 플래그는 공개하지 않는다. `FeatureClientLogic`은 세션 시작·종료에 두 권한을 비우고, 본부 운영 버튼과 운영 화면 진입은 admin 판정에만 의존한다. 일반 계정은 버튼·화면이 노출되지 않으며 직접 요청도 서버에서 거절한다. Maker의 기존 모든 계정 ALL 허용은 제거했고 운영자 명부의 역할·회수 범위·감사를 유지한다.

버튼 폼은 `ExecuteStructured → ExecuteAuthorizedTokens(..., false)`로 운영 화면 스위치를 검사하고, 명령 문자열은 `ExecuteTokens → ExecuteAuthorizedTokens(..., true)`로 콘솔 스위치를 검사한다. 두 경로의 계정 인증·명령 allowlist·업무 권한·감사는 공통이다. 텍스트 콘솔은 목록 조회·서버 실행·클라이언트 노출에서 Maker Play를 요구한다. CSV 기본값은 true지만 운영 플래그 판정과 실행 경계가 라이브/비Maker 환경을 먼저 차단하므로 라이브 override=true로도 사용할 수 없다. 라이브의 typed form 운영 업무는 이 환경 제한을 적용하지 않는다. 콘솔이 꺼지면 도구/카테고리의 콘솔 진입도 숨긴다. 콘솔을 열 때는 운영 화면용 GetOperatorCommands 대신 콘솔 전용 GetOperatorCandidates로 환경·설정·명부 권한을 다시 검사한다. 이전 후보와 요청을 비우고 권한 응답 대기 중에는 자동완성과 명령 실행을 보내지 않는다. 권한 거절 시 오버레이를 닫으며 요청 ID가 다른 응답은 무시한다. 콘솔의 AuthorizationReady는 이번 진입의 서버 승인 후에만 true가 되며, 거절·권한 철회·닫기 시작·세션 초기화 때 즉시 false로 바꾼다. 콘솔 권한·자동완성 조회와 운영 화면 최초 조회·새로고침의 표시 소유권은 공통 2초 비차단·10초 종료를 사용한다. 운영 화면은 같은 방문에서 선택적 조회를 최대 2회 이어가며, 원 요청의 늦은 응답은 현재 방문·native 사용자·요청 ID가 일치할 때만 처리한다. 역할 표시 예외는 조회·확인 예약과 분리하고, 확정 거절의 권한 해제는 감사 그리드 표시 정리보다 먼저 적용한다. 명령·자산 변경의 표시 소비자가 실패해도 같은 원 ID 확인은 유지하며, 콘솔의 보고서 표시 실패는 자동 수집과 이전 다음 명령을 먼저 중단한다. 최초 전환의 UI_TRANSITION_TIMEOUT_SECONDS(현재 5초) 또는 타이머 생성 실패 때 fadeGate.OPERATIONS_ADMIN.recover는 계정 자료를 포함하지 않는 확인 중 화면을 표시하고 원래 권한 요청을 계속 기다린다. 이 중립 화면 생성도 실패하면 기존 OPEN_PRODUCT_HOME 복구를 사용한다. 확인된 FORBIDDEN·FEATURE_DISABLED만 본부로 이동시킨다. 일반 콘텐츠 로딩의 복구는 기존 처리를 유지한다. 자동완성의 RATE_LIMITED 같은 일시 오류와 권한 거절은 구분한다. Maker 테스트 메뉴는 Maker Play에서만 표시하고 버튼·카테고리·히스토리 복원으로 TEST_TOOLS에 들어오는 경로도 같은 환경 검사를 적용한다. isPublishedBuildAllowed=false인 테스트 명령은 서버 실행과 후보 목록에서도 Maker Play를 요구한다. 비게시 환경이라는 이유만으로 허용하지 않으며 Maker가 아니면 MAKER_COMMAND_FORBIDDEN, 게시 환경이면 기존 PUBLISHED_COMMAND_FORBIDDEN을 반환한다. 튜토리얼 초기화·인트로·침략 예약·리그 진행권 테스트의 개별 실행 메서드도 같은 환경을 검사한다. ExecuteStructured의 fields는 문자열 키와 원시 스칼라 값만 받으며 객체·배열 값을 tostring으로 변환해 공지나 저장 내용에 넣지 않는다. 콘솔 Tokenize는 빈 따옴표 인자도 제자리에 유지해 ValidateArguments가 거절하며 뒤 인자를 앞자리로 옮기지 않는다. `GM_MESSAGE_ENABLED=true`는 공지 표시 기능을 준비할 뿐이며 활성 공지가 일정에 도달해야 배너를 표시한다. 기본 `WELCOME` 공지와 `WELCOME_2026` 이벤트는 제거했으며 기존 저장의 `WELCOME` 공지 override도 카탈로그에서 제외한다. 두 기본 목록은 빈 상태를 허용하고 운영자가 등록한 다른 공지는 그대로 표시한다. 임의 공지를 새로 발송하거나 보상·회수를 실행한 검증은 아니다.

운영 접근·공지 회귀 11건과 기존 typed form/RPC 회귀 18건을 통과했다. Maker에서 운영자 계정의 admin=true·console=false, 운영 화면/보상·회수·예약/공지 스위치 저장 성공·실제 활성, 콘솔 저장 후 비활성, 활성 공지 0건·배너 숨김을 확인했다. Navigate의 OPERATIONS_ADMIN 전환 완료와 GetOperatorCommands OK, 운영자 승인 및 계정 목록 1건 로드 완료를 확인했다. 콘솔 버튼의 숨김은 코드/클라이언트 회귀로 확인했고 해당 버튼의 별도 Maker 관찰은 실행 컨텍스트가 사라져 완료하지 못했다. 빌드 오류 0이며 게시 월드의 별도 DB·실제 다중 계정 로그인 검증과 구분한다.

명령어 콘솔 Maker 전용 후속(2026-10-01): 운영 접근·환경 회귀 12건과 관련 기존 운영 명령 회귀 3건을 통과했다. 게시 모드에서 운영 스위치를 true로 둔 입력도 `CONSOLE_MAKER_ONLY`로 거절하며, 비게시이지만 Maker가 아닌 환경도 차단한다. 실제 Maker에서 콘솔 운영 값 true 저장·Maker 환경 true·서버 활성 true·운영자 허용 true·미등록 계정 허용 false를 확인했다. 프로젝트 폴더의 보유 여부를 검사하는 접근 제어가 아니며 명부 권한을 계속 적용한다. 코드상 게시 차단 검증과 실제 게시 서버 실행은 구분한다.

운영 접근 재리뷰(2026-10-01): 콘솔 최초 조회가 운영 화면 권한을 사용하던 문제와 라이브의 Maker 테스트 메뉴 노출을 수정했다. 운영 접근·콘솔 회귀 14건, 도구 화면 회귀 2건, typed form/RPC 회귀 18건(총 34건)이 통과했다. 승인 대기 중 입력·자동완성 차단은 해당 회귀를 추가 실행해 확인했다. 새 Maker 세션에서 계정 LOAD_OK, OPEN_OPERATOR_COMMAND 전환 완료, 최초 GetOperatorCandidates OK를 확인했고 빌드 오류는 0이다. 앞선 세션의 고유 스킬 카탈로그 로드 오류는 다시 반영한 새 세션에서 재발하지 않았다. 후보 개수의 별도 클라이언트 상태 조회는 Play 종료로 실행되지 않았으며, 실제 게시 월드 실행은 미검증이다. 지연 응답 후속 리뷰에서는 최초 권한 조회 무응답, 거절 후 닫힘 전 요청, 닫기 시작 뒤 도착한 승인 문제를 재현해 수정했다. 운영 접근·콘솔 회귀는 19건으로 늘었으며 typed form/RPC 18건과 도구 화면 2건을 합쳐 39건을 확인했다(추가·변경된 3개 시나리오는 별도 재실행). Maker에서 OPERATIONS_ADMIN 전환·GetOperatorCommands OK·대기 요청 해제/나이 0, OPERATOR_COMMAND 전환·GetOperatorCandidates OK를 확인했고 빌드 오류는 0이다. 해당 회차의 무응답 시간 초과 Maker 상태 주입은 Play 종료로 실행되지 않아 로컬 회귀 검증과 구분했다. 후속 전환 리뷰에서는 공통 5초 복구가 권한 대기 운영 화면을 표시하던 문제를 수정했고 전환 회귀 9건·운영 접근 회귀 19건(총 28건)이 통과했다. Maker에서 정상 운영 화면 진입 후 권한 대기·복구 입력을 주입해 AUTH_GATE_RECOVER → PRODUCT_HOME 전환 완료, 대기 요청 해제·운영 화면 숨김을 확인했다. 정상 콘솔 진입에서 승인 true·후보 22건을 확인한 뒤 최초 권한 대기·제한시간 상태를 주입하여 AUTHORIZATION_TIMEOUT → CLOSE_OVERLAY 완료, 본부 소유권 복원·콘솔 visible=false/ready=false/대기 없음도 확인했다. 실제 네트워크 단절을 재현한 시험은 아니며 게시 월드는 미검증이다. 최종 빌드 오류 0이다. 서버 입력 후속 리뷰에서는 복합 폼 값의 객체 문자열 발행, 빈 따옴표 인자 소실, 비게시·비Maker 환경의 테스트 명령 허용을 재현해 수정했다. 폼/RPC 회귀 22건과 운영 접근 회귀 19건(총 41건)을 확인했다. Maker 작업 공간 새로고침은 완료했고 빌드 오류는 0이나, 최종 Play에서 실행 컨텍스트가 확보되지 않아 수정 후 서버 실행은 확인하지 못했다. 새로고침 전 옛 코드에서 관찰한 토큰 2개 결과는 수정 후 검증 근거로 사용하지 않는다.

명부 이관·철회 후속 리뷰: canonical 명부가 있는 경우 ImportLegacy 실패에서 v1 권한으로 돌아가던 폴백을 제거하고, 이관 전 REVOKE의 차단 행·미완 승인 취소·명부 용량 검사를 보완했다. 이관/경합/저장 실패/역할 축소/용량/마지막 관리자/구형 읽기 호환 회귀 10건, 기존 내보내기 권한 회귀 8건, 운영 접근 회귀 19건(총 37건)이 통과했다. Maker 서버에서는 저장소를 건드리지 않는 합성 문서로 철회 행 생성(save=true/enabled=false/active=false)과 EncodeDocument→DecodeDocument 뒤 유효 문서·차단 유지도 확인했다. 이전 서버 입력 수정도 같은 Maker에서 빈 인자 유지(count=3/emptySecond=true)와 복합 공지 입력 ARGUMENT_INVALID를 확인했다. 실제 운영자 명부·권한을 변경하거나 공지를 발송한 검증은 아니다.

### 챔피언십 아카이브와 LiveOps 갱신 비용

챔피언십 달력은 매월 1일 한국시간 05:00에 시작하는 12일 월간 일정이다. 기능 점검 미완료에 따른 프론트 진입 차단은 유지한다. 서버·저장 경로의 호스트 회귀 통과는 차단 해제 조건을 충족했다는 뜻이 아니다.

`ChampionsSeasonDomainLogic.ValidateSeasonForRepair`는 시즌뿐 아니라 경기·편성의 선언된 저장 버전을 검사하고, 미지원 형식은 원본을 보존하며 저장을 거절한다. `ChampionsMatchDomainLogic.CreateMatch`는 기존 경기 ID를 덮어쓰지 않으며, 생성 실패는 대기열 소비와 CAS 확정 전에 호출자에게 전달한다. 고정 로스터 누락은 해당 경기의 만료 처리로 격리한다.

`SharedBossCombatPolicyLogic.ResolveCommittedPartyWins`가 공유 보스의 확정 처치 영수증으로 참가자별 MAIN·HIDDEN·DIMENSIONAL 승리 사실을 읽는 공통 하위 정책이다. 챔피언십의 기존 `ChampionsSimulationDomainLogic.ResolveCommittedBossWins` 진입점은 이 정책에 위임하여 점수·다음 라운드 버프를 산출한다. 리그 수동 정산은 `LeagueProjectionSupportLogic.BuildOwnedRunSummary`에서 비공개 원본을 읽고, 자동 정산은 같은 정책을 사용하는 `DungeonResultReportLogic`의 완료 보고서를 소비한다. 화면의 공유 HP/처치 표시와 개인 점수 자격을 구분하며, 리그·챔피언십의 일정·편성·진행·저장 소유자는 서로 독립이다. 전리품 지급 자격과 처치 참여는 구분하고 구형 전투 모드의 판정은 유지한다. 클라이언트 리플레이 투영에서는 서버 권위인 `bossEncounters`를 제외하며 저장 아카이브와 공개 HP·전투 재생은 유지한다.

시즌의 리플레이 메타데이터 정리는 `ChampionsMatchDomainLogic.PruneReplayBundles`가 소유한다. 실제 참가자별 최신 번들을 보호하고 남는 기본 보관 수(`REPLAY_BUNDLE_KEEP_COUNT`)에 과거 이력을 채운다. 보호 번들이 기본 수보다 많으면 모두 유지하며 AI 참조는 보호하지 않는다. 공동 번들은 모든 실제 viewer의 최신 참조에서 벗어난 뒤 정리한다. 누락·잘못 연결된 기존 소유자 인덱스는 보존된 번들로 복구한다. 아카이브 본문 저장 형식과 viewer 공개 경계는 유지한다.

응답 복구는 `ChampionsRequestRecoveryLogic`과 `HeadquartersUILogic`의 명령 시작·조회 콜백이 소유한다. 프레젠터는 컨텍스트의 명령 시작 콜백을 사용하며 시각·요청 ID를 별도로 보관하지 않는다. 화면 종료는 표시 소유권만 해제하고 미확정 원 명령 ID를 보존한다. 전체 요청 metadata 또는 정확한 `CHAMPIONS_SEASON` 업무 완료 증거 뒤 pure 조회 한 번으로 표시를 갱신하며 원 명령을 재전송하지 않는다. 시즌 최초 생성은 실패할 수 있는 부재 조회를 마친 뒤 생성 카운터를 증가시킨다.

챔피언십 응답 해독·확정 후 버튼 렌더·투영 소비의 예외는 원 명령의 완료와 분리한다. `Finish`의 렌더 예외가 확정 projection 적용을 건너뛰지 않으며, `ApplyView` 실패는 비차단 CONTENT로 정리하고 의존 명령을 보호한다. 화면 복구에 쓰는 pure 조회는 기존 남은2회 예산만 사용한다. 이미 metadata1회+확정 조회1회를 사용했다면 새 조회를 만들지 않는다. 빠른 확정 응답 뒤 표시 실패에는 metadata를 다시 요청하지 않는다. 정상 추가 IO0이며, 현재 합성 시즌의 pure 조회당 Get3·Set0 모델에서 남은2회는 최대 추가 Get6·Set0이다. 실제 조각 수/크기·Maker 과금은 별도로 검증한다.

공유 쓰기 미확정은 `ChampionsCommandRecoveryLogic`이 기존 계정 업무 큐에 맡긴다. `ChampionsFrozenWriteStorageLogic`은 최초 조각 키·문자열·manifest·expected token을 유지한다. 확인된 동일 manifest는 완료이며, 아직 원 token인 CAS만 같은 조건과 같은 문자열로 재전송한다. 다른 writer의 갱신은 덮어쓰지 않고 등록·큐 영수증·원 라운드 plan 또는 아카이브 증거를 확인한다. 정상 경로 추가 DB 호출은 0이다. ACK 유실 후 이미 반영된 manifest의 호스트 추가 비용 모형은 Get 1·Set 0이며, 조각·리플레이 확인은 해당 키 수와 값 크기에 따라 달라진다. 실제 플랫폼 잔액이나 Maker 분당 비용을 이 모형으로 대신하지 않는다.

정상 CAS ACK 뒤 화면용 투영이나 응답 전송이 예외로 끝나도 공유 거래 증거는 보존한다. `RetainAcknowledgedRequest`는 실제 명령 종류와 원 RPC·요청 ID를 대조하고 상위 composition 포트로 기존 bounded metadata cache에 `CHAMPIONS_SHARED_CONFIRMED`를 남긴다. 이 코드는 공유 시즌 명령만 확정하며 별도 개인 보상 완료를 뜻하지 않는다. 전체 요청이 정상 반환한 경우에만 기존 `OK` metadata로 승격한다. metadata 저장 예외에는 원 증거를 유지하고 기존 조회에서 메모리 발행만 다시 시도한다. 클라이언트는 pure `ObserveSeason`으로 표시만 갱신하며 개인 보상·원 명령을 재실행하지 않는다. 정상 추가 DB 호출은 0이며 호스트 검증과 Maker 전송·시간 검증을 구분한다.

C1의 `ResilienceMakerFaultFixtureLogic`은 현행 `PersistenceRecoveryStepLogic.Resolve`를 독립 RAM 포트로 실행하는 서버 전용 검증 장치다. Maker·검증된 fault flag·Published 차단을 시작과 callback 사용 시점에 확인하며, 합성 상태가 native 저장소로 넘어가는 fallback을 설치하지 않는다. OFF/퇴장/종료는 fixture만 닫는다. 별도 ClientProbe sync 권한으로 Navigate 이후 실제 UIWait SDK의 2/10초 경계를 측정하되 경제 RPC는 호출하지 않는다. 이 fixture의 native capability 부재와 호스트 poison 통과를 전체 계정 Coordinator·RPC·C11 비용 또는 Maker 실측 완료로 확대하지 않는다. 실행 절차·NOT_RUN 경계는 Release_Runbook C1을 따른다.

`ChampionsRoundRecoveryLogic`과 `ChampionsFrozenReplayStorageLogic`은 최초 전투 결과·새 GUID 아카이브 문자열을 보존한다. 저장 후 점수 적용은 detached copy에서 완료한 뒤 시즌 작업 사본에 반영하므로 예외 뒤 점수를 재차 더하지 않는다. 부수 라운드 아카이브만 끝났고 원 사용자 명령은 manifest 제출 전에 확정 거절된 경우, 보관된 원 요청의 실패 metadata로 종결하며 성공 업무 이벤트를 보내지 않는다. 최초 생성 카운터 Increase의 ACK 자체가 불명인 경우에는 기존 영구 필드로 ticket 소유자를 증명할 수 없으므로 재발급·무조건 Set을 하지 않는다. 이 경우와 덮어쓴 후 필요한 영수증이 없어 결과를 증명할 수 없는 경우는 해당 업무 제한과 운영 확인이 남으며 자동 완료로 세지 않는다. 저장 schema·키 형식·기존 영수증은 변경하지 않는다.

`ChampionsSeasonRefreshLogic.ObserveSeason`은 응답의 `serverNowUtcMs`와 일정으로 다음 단계·다음 월 대회 시작 시각을 예약한다. 본부 화면은 시즌 응답을 받은 시각과 함께 `HeadquartersUILogic.SeasonObservation`에 남기기만 하고, 갱신 로직의 Tick이 새 관찰을 한 번씩 `ObserveSeasonAt`으로 반영한다(예약 시각은 응답 수신 시각 기준으로 동일). 매칭/경기가 없어도 해당 경계에서 기존 요청 소유권을 거쳐 다시 조회하고, 그 전의 유휴 상태나 다른 화면에서는 추가 조회하지 않는다. `HeadquartersChampionsPresenterLogic.BuildActionState`는 선택한 트랙·등록 트랙·대기열·제출 완료·라운드 만료를 함께 검사하며, 명령 응답 대기 중에는 실행 버튼을 잠근다. 등록 후 후보는 `playerRegistration.rosterCandidates`의 고정 명단 표시 정보로 구성하고, 구형 응답은 `rosterMemberIds`와 현재 이름으로 보완한다. 은퇴한 원본 대원도 대회 등록 명단에서는 누락하지 않는다. 두 추가 필드는 조회 DTO 전용이며 저장 스키마·키·기존 명단·영수증은 바꾸지 않는다.

2026-10-08 코드 검토: 신규 호스트 회귀 10개와 관련 경합·보상·요청 소유권·결산 전이 검사를 통과했다. 챔피언십 v5 저장본의 v6 보정·재로드와 리그 구형 필드·고정 보상·미지급 대기열 보존은 기존 합성 사본 회귀로 확인했다. 운영 DB나 실제 유저 사본에는 접근하지 않았고, 사용자 요청에 따라 Maker 빌드·런타임·실화면은 검증하지 않았다. 일괄 실행기는 기존 미등록 테스트로 시작하지 못해 관련 파일을 개별 실행했으며 전체 프로젝트 검사 통과를 뜻하지 않는다.

챔피언십은 최대 인원 1의 서로 다른 월드 인스턴스에서 공용 시즌을 읽고 CAS로 갱신한다. `ChampionsSeasonPartStorageLogic`이 시즌 최초 생성·manifest 갱신·저장 완료 알림을 소유한다. 최초 생성용 `DE_CHAMPIONS_INIT_V1`은 공용 게임 문서에만 적용한다. `ChampionsSeasonChangedEvent`는 시즌 ID만 담은 무효화 힌트이며, `ChampionsSeasonRefreshLogic`의 정상 알림 최소 5초·대기/경기 재확인 15초 주기는 유지한다. `ChampionsRequestRecoveryLogic`은 SDK 2초 비차단·10초 표시 해제와 원 명령 metadata 관측을 소유하고, 실패한 조회를 최대 2번만 pure observer로 복구한다. `ChampionsSeasonObservationLogic`은 계정 identity를 생성하지 않고 기존 shared season/parts를 읽어 owner DTO만 투영하며 시즌 진행·보상 지급·새 저장을 하지 않는다. 계정 저장 확정만으로 shared 명령을 해제하지 않는다. 정상 추가 DB는 0이며 등록 1개 합성 시즌의 actual storage adapter 호스트 측정은 pure 조회당 Get 3크레딧·Set 0(2,448B, root Get 1 + part BatchGet 2)이었다. 실제 시즌 비용은 조각 수·값 크기에 비례하고 Maker 실측은 별도다. 저장 계층은 UI를 참조하지 않으며 대회 참가자 Entity를 같은 인스턴스에서 찾지 않는다. 상세 저장·경합 계약은 TDD §18.3을 따른다.

첫 LiveOps 로딩이 실행 중이면 다른 `EnsureLoaded()` 호출은 그 로딩의 완료를 기다립니다. 0.05초의 대기는 스케줄러 양보이며 저장소를 재조회하지 않습니다. 로딩 중이라는 이유로 readiness를 실패시키지 않고, 원래 로딩 실패나 세션 종료는 실패로 전달합니다.

`ChampionsReplayArchiveStorageLogic`이 리플레이 키 사전 코덱·분할 저장·읽기 캐시를 소유합니다. `SharedEndgameStorageLogic`의 기존 저장/조회/삭제 API는 이 소유자로 위임하며, 조회 결과는 원래의 리플레이 table입니다. 원본 시뮬레이션의 `lastCombatReplay`는 유지하고, 아카이브 party에서만 `battleReplays`와 중복되는 사본을 제외합니다. 반복 필드명을 `CHAMPIONS_REPLAY_KEYS_1` 사전으로 저장하고 읽을 때 복원하므로 cue 값과 viewer별 공개 경계는 바뀌지 않습니다. `MasterDataValueLogic:CopyJsonSafe`는 직렬화할 수 없는 값과 빈 분기를 기존처럼 걸러내되, 유효한 boolean `false`는 객체 필드에서도 보존합니다.

공유 저장 정책의 값당 상한 안에서 UTF-8 조각 최대 19개와 manifest를 하나의 `TransactSetAndWait`로 저장하고 모든 성공 키를 확인합니다. 전체 아카이브 확정 전 라운드 `ApplyRound`를 호출하지 않습니다. 캐시는 직렬화 문자열에 대해 2 MiB와 기존 항목 수 상한을 함께 적용하는 FIFO이며, 조회자는 매번 분리된 table을 받습니다. 덮어쓰기·삭제·세션 종료는 캐시 세대를 갱신하여 이전 조회가 뒤늦게 캐시를 채우지 못하게 합니다. 포맷·한계·기존 데이터 호환은 [TDD §18.3](GDD_Appendices/18_Technical_Design_Document.md#183-챔피언십-아카이브-저장-계약)에 정의합니다.

조회 중 다른 인스턴스가 같은 아카이브를 덮어써 조각 누락·체크섬 불일치가 생기면, `LoadChampionshipReplay`는 manifest부터 전체 조회를 다시 시작합니다. 최초 시도 포함 최대 3회이며 정상 조회에는 추가 호출이 없습니다. 계속 불일치하면 실패를 유지하고 캐시에 넣지 않습니다.

`LiveOpsCatalogLogic`은 매 프레임 누적 후 5초마다 읽던 경로를 제거했습니다. 운영 변경의 CAS 성공 후 `LiveOpsRevisionChangedEvent`로 policy key·revision만 인스턴스에 알리고, 수신자는 0.1초 동안 알림을 합쳐 권위 저장소를 읽습니다. 알림 유실은 5분(300초) 주기 재조회로 복구합니다(크레딧 절감, 2026-09-28). 한 번에 조회 쌍 하나만 실행하고, revision이 같으면 재구성하지 않으며 달라지면 이미 읽은 두 문서로 후보를 검증합니다. 실패하면 마지막 정상 카탈로그를 유지합니다. 명시 `Reload`는 진행 중인 조회가 끝나기를 기다린 뒤 직접 새 조회·후보 적용을 마쳐야 성공을 반환합니다. 운영 명령은 이 적용 실패와 세션 종료도 실패로 전달하며, CAS 성공 방송은 로컬 갱신 대기 전에 보냅니다. 실행 중 들어온 알림은 후속 작업으로 보존합니다. 세션 종료 시 두 타이머와 대기 플래그를 해제하고 이전 세대의 응답을 버립니다. 2 MiB·19개·조회 3회는 메모리/원자 저장/경합 복구 계약, 30초·0.1초는 일관성 복구/알림 병합 계약이며 게임 밸런스 값이 아닙니다.

패턴은 이름을 붙이기 위한 장식이 아니라 실패 경계를 명확히 하기 위해 사용합니다. 한 메서드 안에서 UI, 데이터셋 로드, 업무 판정, 저장을 모두 처리하면 위 역할 중 하나로 분리합니다.

개인 우편도 배송 큐 CAS 성공 뒤 `LiveOpsRevisionChangedEvent`의 전용 policy key·수신자 힌트를 사용합니다. 이 힌트는 권위 배송 본문이 아니며 클라이언트에 보상·첨부를 전달하지 않습니다. 온라인 ingest는 플레이어의 계정 작업을 소유한 뒤 읽고, 미로드·종료·busy 계정은 무조회입니다. 정상 빈 큐는 30초마다 확인하고 알려진 배송 기한·처리 대기는 기존 5초 polling으로 재확인합니다. 원격 알림과 우편함 열기는 계정별 5초 한도로 합치며, 같은 서버에서 방금 확정한 신규 배송은 기존 즉시 ingest를 유지합니다. 읽는 동안 도착한 힌트와 조회 실패/stale은 빠른 후속 확인에 남깁니다. 알림 유실의 비활성 우편함 표시 지연은 최대 재확인 구간만큼 늘 수 있으므로 실제 인스턴스 알림·기한 UX는 별도 배포 검증 대상입니다. 일반 우편 활성 여부는 운영 플래그로 제어하고 수령/지급 영수증·경제 원자성은 유지합니다. 2026-10-01 사용자 요청으로 CSV 기본값을 활성으로 변경했습니다.

`MasterDataRepositoryLogic`은 기존 공개 API와 프로젝트 전체 준비도 검사를 위한 호환·조합 경계입니다. 새 기능 코드는 이 넓은 파사드를 참조하지 않고, 캐릭터 성장·시설은 `CharacterProgressionRepositoryLogic`/`SkillGrowthRuleCatalogLogic`, 캐릭터 부상·실전 상한은 `CharacterLifecycleCatalogLogic`, 자동탐험은 `AutoExplorationPolicyCatalogLogic`, 공용 UTC 단위는 `CalendarRuleCatalogLogic`, 전투 정의는 `CombatDefinitionRepositoryLogic`, 던전 콘텐츠는 `DungeonContentRepositoryLogic`, 던전 전투 조합은 `DungeonCombatCatalogLogic`, 값 복사·파싱은 `MasterDataValueLogic`에 직접 의존합니다. 이 원칙은 기능 코드가 필요하지 않은 데이터 영역까지 로드하게 만들거나 중앙 저장소의 fan-in이 다시 커지는 일을 막습니다.

`DungeonContentRepositoryLogic`은 `MonsterFullData`와 던전별 일반/정예/보스 풀뿐 아니라 `DungeonHiddenBossPoolData`(테마별 히든 보스 1종 및 기동력 `mobility`), `DungeonDimensionalBossPoolData`(등급별 차원 침략자 1종), `MonsterDropData`, `dungeonId` 기반 `EventPoolData`를 한 번에 검증·캐시합니다. 두 보스 풀은 키당 후보가 1개이므로 소비자는 추첨 없이 첫 행을 사용합니다. 히든 보스 각성 시 `ManualExplorationHiddenBossDomainLogic`이 기동력 기반 틱 충전, 인접 원정대 100% 인지/추격 및 무작위 순찰 이동을 담당합니다. 전투 조합은 `HIDDEN_BOSS`일 때 일반 `BOSS` 풀을 재사용하지 않고 해당 던전의 히든 풀을 조회하며, 동결된 `monsterId`를 우선 사용합니다. 일반 전투의 진행 보상은 `ManualProgressionCargoSupportLogic`이 장비·스킬석·각인 소비아이템을 회수 장부에 담고, `SettlementRewardSupportLogic`이 battle key와 실제 쓰러진 `monsterId`의 드롭 행을 중복 없이 처리합니다. 침략 전용 일반·엘리트는 전투 승패와 무관하게 처치한 개체의 파편을 `recoveredResources`에 적재하고, 차원 침략자 보스 결정 1개는 `ManualExplorationBossDomainLogic.ResolveDimensionalBossBattle`에서만 지급합니다. 각인 주문서·정제석은 `CONSUMABLE` 드롭으로 저자되며 정산 시 인벤토리 `stackables`로 합산됩니다. `DungeonExperienceLogic`이 실제 처치·채광 완료·보스 처치 확정 경계에서 소대 `dungeonExperience`에 경험치를 누적합니다. `SettlementLogic`은 전리품과 독립적으로 누적값에 최종 보존율을 적용하고 `cargo.experienceSettlement`에 내역을 고정합니다.

히든 보스의 이동 충돌은 `ManualExplorationNodeDomainLogic.SupportHandleHiddenBossNode`로 노드 진입과 같은 전투 식별자를 생성합니다. 플레이어는 기존 재생 대기 경로를 따르고 NPC는 `AutoExplorationCombatLogic.ResolveAutoMonsterBattle`로 실제 결과의 대원 HP·보스 잔여 HP·보상을 반영합니다. 기존 노드 전투·조우를 덮어쓰지 않으며, 처치 후 같은 이동의 추가 충돌 처리를 중단합니다. `StepHiddenBoss`는 전투 처리 오류를 `ok=false`와 기존 코드로 상위에 전달하고, NPC의 패배만으로 플레이어 탐험을 종료하지 않습니다.

예전 `OperationalRuleRepositoryLogic`/`RuntimeRuleData`처럼 서로 다른 도메인의 숫자와 자동탐험 지시문을 한 표에서 제공하는 범용 저장소는 제거했습니다. 자동탐험 trace·step·지시문은 자동탐험 카탈로그가, 수동탐험 boss·closure 값은 탐험 카탈로그가, 성장 가중치·상한은 성장 카탈로그가, 최대 레벨은 레벨 성장표가 각각 소유합니다. 소비자는 범용 문자열 조회 API가 아니라 해당 소유자의 명시적 query만 호출합니다.

`DungeonCombatCatalogLogic`은 selector/op 매핑과 결정론적 seed stride 같은 알고리즘 계약만 소유합니다. 운영자가 조정하는 기본 몬스터 수, 패턴 시간·회복·쿨다운, 등급 스케일, 방어·속도·사거리, 편성 위치, 상태 저항은 `CombatRuntimeRuleData.csv`가 소유하고 `CombatRuntimeCatalogLogic`이 원자적으로 검증합니다. 침략 시작·확산 간격·전용 몬스터 HP/공격력 1.5배·엘리트 편성 확률·파편 교환 비용은 `ExplorationNumericRuleData.csv`의 `INVASION_*` 규칙을 사용하며, 파편 드롭 확률과 등급 수량은 `MonsterDropData.csv`가 단독 소유합니다. 공통 basis point·반복 상한·기본 windup/recovery·근접 속도·기본 스탯은 기존 CombatDefinition/Runtime 규칙을 재사용하며, Dungeon catalog는 `_DataService`나 CSV를 직접 참조하지 않습니다. 몬스터 속성 기획은 `ContentThemeData.weakElement`의 테마별 약점 하나를 사용합니다. `DungeonCombatCatalogLogic.BuildThemeElementDefense`와 `HeadlessCombatUnitTargetLogic.AppendMonsterUnits`가 이를 적용하며, 유적·차원 침략자 보스와 약점 외 속성은 중립입니다.

캐릭터 생성도 같은 경계를 사용합니다. `CharacterGenerationCatalogLogic`은 이름·아바타 풀과 `CharacterGenerationRuleData`를 원자 검증하고, 확률·suffix modulus·부위별 salt/offset을 typed integer rule로 읽습니다. RUID가 소문자 16진 32자인지는 리소스 식별자 schema contract이므로 코드 validator에 남습니다. 대원 기록의 외형 카드 선택은 클라이언트가 RUID를 제출하지 않고 헤어·얼굴·피부·귀·3개 장식 및 7개 복장 부위의 인덱스와 `outfitMode`를 `RequestCharacterAppearancePartsPreview`로 보내며, 서버가 같은 Catalog로 17슬롯 외형을 조립해 반환합니다. 일반 망토와 보유 날개는 서버에서 같은 Cape 슬롯 우선순위를 해석하고, 최신 요청 ID만 프리로드·적용되며 이 읽기 경로는 저장 스냅샷 캐시를 무효화하지 않습니다. seed mixer의 소수·계수·modulus는 밸런스 DB가 아니라 `DeterministicRandomLogic.LegacyCharacter*V1`의 불변 알고리즘 계약이며 Catalog나 소비자를 역참조하지 않습니다. 외형 부품 굴림(2026-10-13): `CharacterAppearanceGenerationSupportLogic.SelectEntry`는 색상 변형 제외·스타일(일치/NEUTRAL) 후보 목록을 `CachedCandidates`에서 받아 쓴다. 목록은 카탈로그가 소유한 부품 목록 테이블별·스타일별로 한 번만 만들며(`self._T` 약한 키 캐시), 카탈로그를 다시 로드하면 새 테이블이 되고 같은 목록의 길이가 바뀌면 다시 만든다. 굴림 순서와 결과는 캐시 전과 같다(외형 13,500개 해시 동일, 생성 시간 69초→1초). 영입·NPC 라이벌 외형과 저장 데이터는 바뀌지 않는다.

현재 배치 전투의 일반 공격 사거리는 기본 1칸 + `EquipmentCatalogData.rangeBonusCells`로 검 1·창 2·활 3·스태프 4칸(등급 공통)이며, 일반 공격에서는 양 팀 접근과 `CombatColliderLogic`이 같은 `rangeCells`를 사용합니다. 스킬 접근은 `CombatSkillRangePolicyLogic.Reach`로 선택 중인 스킬 → 예약 스킬 → 일반 공격 순서의 사거리를 해석하며, `Approach`의 정지 조건과 `NextCell`의 경로 도착 조건에 같은 값을 사용합니다. 무기보다 사거리가 짧은 장착 스킬도 유효한 거리까지 계속 접근합니다. 기존 월드 단위 사거리·선호 거리는 호환 필드로 남고 새 보드 판정을 대신하지 않습니다. 무기 기본 옵션은 공격력(AD/AP 중 하나)·공격 간격·최종 사거리·치명타·속성/비중으로 제한하며 고정 추가 옵션은 카탈로그 로더에서 거부합니다. `EquipmentCatalogLogic.ProjectCurrentItem`은 무기·방어구·장신구의 옛 기본 보너스를 현재 정본으로 교체하고 각인과 소유 메타데이터를 보존합니다. `ExpeditionMaintenanceRosterPolicyLogic.WeaponStatLines`를 창고와 장비 선택 상세에서 공유해 최종 사거리를 한 번만 표시합니다. 방어구·장신구는 `NonWeaponStatLines`와 `ExplorationOptionLine`을 공유해 정본의 방어·저항·스탯·탐험 효과 및 적용 조건만 표시합니다. 장신구 17종의 공식 귀고리 이름·RUID·출처 대응은 `Docs/Assets/AccessorySources.json`, 실제 아이콘은 `EquipmentVisualData`의 `EAR_ACCESSORY`/`ICON_ONLY` 행이 소유합니다. 속성 약점 배율·개별 저항 상한·회피 상한·결정론적 피해 편차·snapshot 스탯 계수는 typed runtime catalog에서 읽습니다. `EquipmentCatalogLogic`과 `CombatFormulaLogic`은 수치 원본을 소유하지 않으며, 피해 편차의 `31`/`17`처럼 저장 replay를 결정하는 salt만 코드의 알고리즘 계약으로 유지합니다.

같은 기준으로 `SkillCatalogLogic`은 프로젝트 준비도와 여러 스킬 데이터 영역을 합치는 migration·projection 호환 기능만 제공합니다. 일반 호출자는 정의·alias·tag에 `SkillDefinitionCatalogLogic`, 등급 경제·각인·초기 장비에 `SkillEconomyCatalogLogic`, 성장 수치·슬롯·power rule에 `SkillGrowthRuleCatalogLogic`, 장착 판정에 `SkillLoadoutPolicyLogic`, 후보 추첨에 `SkillSelectionPolicyLogic`을 사용합니다.

각인 행 수는 `DataSetManifestData`가 소유하고 `SkillEconomyCatalogLogic`은 연속 rank·확률 합·슬롯별 유효 옵션을 검사한다. `SkillGradeEconomyData.lowerGrade`는 존재하는 등급 또는 빈 종료값이어야 하며 자기/다중 순환도 로드 전에 거부한다. `SettlementRewardPolicyLogic.SelectDroppedSkillId`은 방문 등급 집합으로 정산 폴백을 끝내고 순환은 `SETTLEMENT_SKILL_GRADE_CYCLE`로 진단한다. 정상 선택·기존 동결 보상·저장 ID는 유지한다. 기본 전투·공유 보스 배치 20개 칸은 공개 `CombatSpatialRuleData`가 소유한다. `CombatSpatialCatalogLogic.GetDeploymentRules`는 서버·클라이언트에서 캐시를 제공하며 기존 리플레이의 누락 cell fallback도 유지한다. 무기 도달거리와 전투 실행 API는 서버 전용이다.

챔피언스·레거시 비동기 상대 구성은 `AsyncSnapshotLogic`이 익명화·선택·스케일링 알고리즘을 담당하고, 운영자가 바꾸는 상대 수·사용자 상한·전투력 구간·7슬롯 밴드 순서·생성형 NPC 기본 능력치는 `SnapshotMatchCatalogLogic`이 네 typed UserDataSet에서 원자적으로 읽습니다. `AsyncSnapshotLogic`은 CSV 원본이나 `_DataService`를 직접 알지 않으며, Catalog는 자신을 소비하는 매칭 흐름을 참조하지 않습니다. 일반 탐험의 V3 생성·외부 소대 선정은 `RivalSquadGenerationLogic`·`DungeonRivalMatchingLogic`이 던전 권장 전투력을 기준으로 담당하며 기존 프로필 스케일링을 쓰지 않습니다.

## 4. 의존성 허용표

**정본은 [`tools/msw/role_dependencies.csv`](../tools/msw/role_dependencies.csv) 입니다.** 게이트(`audit_release.cjs`)가 그 파일을 읽어 `ROLE_DEPENDENCY`를 판정하므로, 표를 문서와 코드에 이중으로 두지 않습니다. 아래는 그 파일의 요약이고, 값이 다르면 CSV가 이깁니다.

역할은 클래스명 접미사가 아니라 [`tools/msw/class_roles.csv`](../tools/msw/class_roles.csv)의 선언에서 옵니다. 미등록 클래스는 `ROLE_UNREGISTERED`, CSV에 행이 없는 역할은 `ROLE_DEPENDENCY_UNDECLARED`로 게이트가 실패합니다.

| 호출자 역할 | 허용 요지 | 금지 요지 |
|---|---|---|
| `UTIL` | 동급 유틸리티만 | 그 외 전부 (최하위 계층) |
| `CODEC` | Catalog, Util | Domain 상태 |
| `LOADER` | Repository, Catalog, Codec, 동급 Loader, Util | 소비자 역참조, Validator(검증기가 Loader를 읽는 한 방향만) |
| `REPOSITORY` | Loader, Catalog, Codec, Registry, Util | 플레이어 상태 변경 |
| `CATALOG` | **Repository**, Loader, Codec, Registry, 자기 Support, Util | Application, UI, Bridge, Storage |
| `REGISTRY` | Catalog, Codec, 자기 Support, Util | 실제 도메인 mutation |
| `DOMAIN` / `POLICY` | 더 작은 Domain, Policy, Catalog, Repository, Registry, Codec, 자기 Support, Util | Application, UI, Bridge, Storage, Facade |
| `AGGREGATE` | 자신의 payload, Domain, Policy, Catalog, Storage, Support | 다른 aggregate의 저장 순서, UI |
| `STORAGE` | Catalog, Codec, Registry, 동급 Storage, Support | Domain, Application, UI, Bridge |
| `FACADE` | 자기 도메인의 Domain, Policy, Catalog, Repository, Aggregate, Storage, Support | UI, Bridge, Application, 타 도메인 Facade |
| `APPLICATION` | Domain, Policy, Catalog, UoW, Aggregate, Storage, Facade, Component, Presentation(응답 DTO) | 다른 Application(`APPLICATION_PEER`), UI |
| `COMPONENT` | Application 이하 전 계층, Presentation(자기 snapshot 투영), Validator(부팅 게이트) | UI, Bridge |
| `BRIDGE` | 해당 유스케이스의 Application, Facade, Catalog, Validator(부팅 게이트) | Domain·Storage 직접 접근, Catalog row 직접 해석 |
| `PRESENTATION` | Catalog, Repository, Domain, Policy, 동급 Presentation, UIShell, Bridge | 권위 상태 변경, Application, Facade |
| `UISHELL` | UI 화면, Presentation, Catalog, Bridge | Application, Domain, Storage |
| `UI` | Bridge, Presentation, UIShell, Catalog, Policy | `_DataService`, `_DataStorageService`, Domain mutation |
| `UI_COMPOSITION` | 모든 화면(UI·FIXTURE 포함), UIShell, Presentation, Bridge, 같은 역할의 부품 | 이 역할 밖의 누구도 부를 수 없음. 화면이 스스로 등록하지 않음. 루트 `UIScreenCoordinatorLogic`과 루트만 부르는 부품(`UIScreenRouteLogic`·`UIScreenShellPortsLogic`·`UIScreenHistory*AdaptersLogic`)이 가짐. 부품은 루트를 부르지 않음 |
| `BRIDGE_COMPOSITION` | Bridge, Component, Support, Catalog, Util | 누구도 이 역할을 부를 수 없음. `GameRequestBridgeClientCompositionLogic`만 가짐 |
| `EXPLORATION_COMPOSITION` | Domain, Support, Policy, Catalog, Util | 누구도 이 역할을 부를 수 없음. `ExplorationDomainCompositionLogic`만 가짐. 던전 틱→보스 출현→전투→던전 시계로 되돌아오는 재귀를 하위 서비스 포트(`NpcPartyStep`·`SummonCollision`·`SpawnCollision`·`SharedDropClaim`·`ExitForfeit`, 목록은 `tools/msw/ui_composition_ports.csv`)로 꽂아, 하위 도메인이 위 오케스트레이터 이름을 모르게 함 |
| `PERSISTENCE_COMPOSITION` | Component, Application, Support, Registry, Catalog, Util | 누구도 이 역할을 부를 수 없음. `PersistenceCompositionLogic`만 가짐. 애그리거트·`PlayerSaveCoordinatorComponent`·`PlayerDBManagerComponent`·`PersistenceUnitOfWorkLogic`·`ExplorationBattleReplayPersistenceLogic`는 위 계층(조정자 dirty 세대·저장 호출·상태 플래그, 계정 초기화·이관, 퇴장 정산, 운영자 디렉터리)을 이름으로 부르지 않고 최하위 포트 허브 `PersistenceHooksLogic`만 부름. `PlayerRunStateSupportLogic`·`PendingJobSupportLogic`은 컴포넌트 대신 각 컴포넌트의 `BuildSupportHandle()`이 만든 명시 핸들을 받음(대기 작업 핸들은 휘발 런타임 `_T`를 참조로 공유) |
| `COMBAT_COMPOSITION` | Combat Domain·Policy·Catalog·Registry·Codec·Support·Util | `CombatExecutionCompositionLogic`이 피해 실행·효과 실행·피해 후크·확정 이동 후크를 설치한다. 하위 클래스는 조립 지점을 부르지 않는다 |
| `LIVEOPS_COMPOSITION` | Storage·Facade | `AccountArchiveCompositionLogic`이 자동 아카이브의 허용된 계정 읽기 기능을 설치한다. 저장 워커는 운영자 유스케이스를 모른다 |
| `SUPPORT` | `tools/msw/support_contracts.csv`의 클래스별 실제 역할 | 계약 미등록·와일드카드 권한. 호출자와 피호출자 양쪽에 실제 역할 적용 |
| `VALIDATOR` | 검증 대상 전 계층 읽기(Component 제외) | 쓰기 전부, Component(Component가 부팅 게이트로 Validator를 부르는 한 방향만) |
| `FIXTURE` | 전 계층 | 프로덕션 경로에서 호출되는 것 |

이름만 바꿔 금지 참조를 숨기지 않습니다. 역할이 애매하면 “이 코드는 권위 상태를 바꾸는가?”, “실패하면 어떤 데이터까지 함께 되돌려야 하는가?”, “운영자가 코드 없이 바꿀 값인가?” 순서로 소유자를 정합니다.

> `ROLE_DEPENDENCY`는 2026-07-27부터 **실패**입니다. 규칙을 켰을 때 드러난 위반 20건은 기준선으로 덮지 않고 코드로 전부 해소했고(F1~F6 + 특수 편성 분리), 목록이 0이 된 시점에 승격했습니다. 경고로 두면 회귀를 막지 못합니다 — 실제로 `cf5d49c`가 역할 선언 85건을 조용히 되돌려 이 수치가 1 → 258이 되는 동안 게이트는 `ok=true`였습니다. 새 위반은 허용표에 행을 추가하거나 예산을 올려 통과시키지 말고, 실소유자로 직행시키거나 책임을 분리해 해소합니다.

### 역할↔폴더 규칙

**파일의 폴더는 그 클래스의 [`tools/msw/class_roles.csv`](../tools/msw/class_roles.csv) 역할과 일치합니다.**
정본 표는 [`tools/msw/role_folders.csv`](../tools/msw/role_folders.csv)이고, 의존 허용표와 같은 방식으로
게이트가 그 파일을 읽어 판정하므로 문서에 값을 이중으로 두지 않습니다. `allowedFolders`가 `*`인 역할은
정해진 폴더가 없다는 뜻입니다.

`RootDesk/MyDesk/Shared/` 하위는 이 검사의 **구조적 제외 범위**입니다. `Shared/`는 도메인이 아니며
2차 폴더(`Persistence` · `Storage` · `Audio` · `Presentation` 등)는 역할 레이어가 아니라 여러 도메인이
공유하는 영역입니다. 따라서 새 Shared 클래스가 추가될 때 클래스별 면제 행을 늘리지 않습니다.

예외는 둘뿐이고, 명시하지 않으면 다음 사람이 되돌립니다.

- **`SUPPORT`는 소유자 옆에 둡니다.** Support는 정의상 소유 클래스와 같은 자리이므로 여러 디렉터리에
  흩어진 것이 정상입니다(`allowedFolders=*`).
- **도메인 파일 수가 3개 이하면 루트 평면을 유지합니다.** 4개 이상일 때만 역할별 서브폴더로 나눕니다.
  `FACADE`는 도메인 루트, `COMPONENT`는 레이어가 아닌 스크립트 타입이라 둘 다 `*`입니다.

표로 표현할 수 없는 개별 예외는 [`tools/msw/role_folder_exemptions.csv`](../tools/msw/role_folder_exemptions.csv)에
클래스 단위로 두고 **사유를 같은 행에 적습니다**(`package_adoption_manifest.json`의 면제와 같은 형태).
예외로 인정되는 경우는 셋뿐입니다 — (1) 도메인이 클라이언트 기능 하나로 구성돼 레이어 분할이 과설계인 경우
(`Tutorial` · `Help`), (2) 도메인 파일이 3개 이하라 위 평면 유지 예외가 적용되는 경우(`Effects` 2개),
(3) **폴더가 이름과는 맞고 선언 역할과만 어긋나는 경우** — 이때는 배치가 아니라 이름이나 역할이 문제이므로
파일을 옮겨 지표를 맞추지 않고 개명 또는 역할 재판정으로 해소합니다. 지표를 맞추려는 이동은 금지입니다.

판정은 `ROLE_FOLDER_MISMATCH:<class>:role=<role>:folder=<leaf>`이고 **2026-08-28부터 실패**입니다.
처음에는 경고로 켜서 위반 47건을 측정했고, 이동 15건 + 역할 재판정 3건 + 표 별칭 3건 + 클래스 예외 11건
및 `Shared/` 구조적 제외로
**목록이 0이 된 뒤에** `ROLE_DEPENDENCY`와 같은 방식으로 승격했습니다. 0이 아닌 상태에서 승격하면
"이동으로 해소되지 않는 것"이 그대로 부채가 되므로 순서를 뒤집지 않습니다.

### 전체 소유자와 공통 계산의 경계 (2026-10-01)

공유 보스 tick의 저장 준비 상태는 기존 `PersistenceCompositionLogic.InstallPersistenceHooksLogicPorts`가 설치하는 `SaveCoordinatorState` 콜백의 `requestReady` 값으로 조회한다. 콜백은 호출 시점의 `PlayerDBManagerComponent.RequestReady`를 읽고 manager가 없으면 false를 반환한다. `PlayerRunStateComponent.OnUpdate`는 DBManager·SaveCoordinator를 역참조하지 않는다. 기존 Closing·resetBackupPreparing·OperationInProgress·WriteInProgress 중단 조건은 같은 콜백이 호출 시점에 돌려주는 `closing`·`resetBackupPreparing`·`operationInProgress`·`writeInProgress`로 그대로 판정한다. 별도 준비 캐시·새 포트·저장 필드·접속 수명 규칙을 추가하지 않는다. 등록 콜백의 실제 두 컴포넌트 출처는 `ui_composition_ports.csv`에서 감사한다.

수동 탐험·탐험 표현의 레지스트리는 화면 객체를 저장하지 않는다. 소유 화면이 `BuildFacadeContext`·`BuildPresentationContext`로 만든 리터럴 getter/setter·고정 핸들·명령 콜백을 `Install`하고, 부품은 `GetContext(sessionKey)`로 필요한 기능만 받는다. `RegisterView`·`GetRegisteredView`·`RegisteredViews`는 제거했다. 종료 시 레지스트리 엔트리를 지우고, 교체되는 Run·Snapshot·요청 상태는 getter가 최신 값을 읽는다. 본부 동맹·챔피언십은 `GetPresenterContext`, 파티 HUD는 `BuildPresentationContext`를 사용한다. `StrategyPlanSelectionLogic`은 화면이 아닌 selection 값만 받고, 시장 아웃박스는 `PendingJobComponent:BuildSupportHandle()`만 받는다.

클라이언트의 화면 간 복구·정산 조립은 `UIScreenCoordinatorLogic.InstallExplorationPresentationPorts`가 소유한다. `RegisterManualRecoveryPort`에는 Get/Begin/Complete 세 복구 콜백만, `RegisterSettlementClaimPort`에는 runId를 검사하는 pending claim 해제 콜백만 설치한다. 표현 context는 같은 recovery 포트 테이블을 재사용하여 화면과 root의 시작 순서가 달라도 설치 내용을 읽고, 기존 registry DTO의 `IsPendingSettlement`·`ShowSettlementFailure`로 Support가 보상 화면 소유자를 역참조하지 않게 한다. 해제 콜백이 없으면 pending 정산 화면 진입을 거절한다. 정산 화면의 세션 초기화는 월드 수명 조합 콜백을 지우지 않으며 기존 요청 ID/runId의 늦은 응답 차단과 2초 비차단·추가 8초 복귀 계약을 유지한다. 직접 참조 순환 해소와 등록 콜백을 합친 확장 그래프의 SCC는 구분해 감사한다.

공통 계산은 위 유스케이스를 모르는 소유자로 분리한다. 프리셋 검증은 `AppearancePresetPolicyLogic`, 편성 등급은 `SkillPlacementPolicyLogic`, 캐릭터 조회·표시 이름은 `CharacterRosterValuePolicyLogic`, 스냅샷 매칭은 `SnapshotMatchingPolicyLogic`, 탐험 보정·이동력은 `ExplorationModifierPolicyLogic`·`ExplorationMobilityPolicyLogic`이다. 인벤토리 기본값·시작 장비는 `InventoryDefaultDataDomainLogic`, 착용 귀속은 `InventoryEquipmentBindingPolicyLogic`, 생성 장비 선택은 `InventoryCreationEquipmentPolicyLogic`이 소유한다. 인벤토리 Support가 컴포넌트 전체를 받아 계산을 되부르지 않는다.

전투 좌표·거리·인접 칸은 `CombatGridGeometryLogic`, 개체 조회는 `CombatUnitLookupLogic`, 피해 계산은 `CombatDamageCalculationLogic`, 영향 조건·배율은 `MonsterSkillImpactPolicyLogic`, 사거리는 `CombatSkillRangePolicyLogic`으로 분리한다. `CombatSkillPrimitiveLogic`은 `DamageDispatch`·`OperationDispatch` 포트로 실제 타격·재귀 효과 실행을 요청한다. `CombatSkillEffectStateLogic`은 잠금·침식·종료 상태만 소유한다. 몬스터 효과·패시브 지원 이름은 `MonsterSkillExecutionPolicyLogic`에서 검사하고 작성 계약과 실제 실행 핸들러의 일치를 회귀로 확인한다.

이벤트 게시판 JSON·revision은 `LiveOpsBoardProjectionLogic`이 값 입력만으로 만들고, 준비 상태·운영 플래그 읽기는 `NotificationBadgeProjectionLogic:ReadBoardSnapshot()`이 담당한다. 한 스냅샷에서 UTC 시각을 한 번 읽어 이벤트와 공지에 함께 전달하며, 이벤트 상태는 `UtcSchedulePolicyLogic.ResolveStatusAt`으로 전달받은 시각에서 계산한다. 행을 만드는 중에는 현재 시각을 다시 읽지 않는다. 기존 `ResolveStatus`는 현재 시각을 한 번 읽어 같은 상태 계산을 호출한다. 자동 계정 보관과 운영자 내보내기는 동일한 `AccountExportReadLogic` 읽기 구현을 사용하되 운영자 권한 검사는 운영자 경로에 남긴다. 공유 보스의 외부 틱 실행도 `ExternalBossStep` 포트로 조립한다.

공용 버튼 표시의 그룹 목록은 `HubThemeLogic.ApplyShared`가 `SlicedButtonPresentationLogic.InstallSharedGroups`에 값으로 설치한다. 표시 로직은 그룹 이름만 복사해 보관하고 `NormalizeVisible`에서 사용하며 허브 로직을 역참조하지 않는다. 테마 적용 때 목록을 갱신하고 클라이언트 세션 종료 때 해제한다. 그룹 전달·복사·종료 해제와 버튼 크기 보정은 호스트 회귀로 확인했고, 직접·전체 소유자 전달 순환 검사는 0개를 유지한다. 해당 변경의 Maker 런타임 검증은 Play 진입 응답 이후 실행 컨텍스트가 계속 unavailable인 상태라 미확인이다. 재개 시 client 컨텍스트에서 공용 10개 그룹 설치와 `NormalizeVisible` 실행의 긍정 로그를 확인한다.

최종 수치와 검증 한계는 [의존 순환 정리 기록](plan/DungeonExplorers_Dependency_Cycle_Resolution_Plan_20260927.md#2026-10-01-추가-순환과-전체-소유자-결합-정리)에 남긴다. `dependency_cycle_ratchet.test.cjs`는 직접 참조와 전체 소유자 전달을 포함한 결합 그래프가 모두 비순환인지 검사한다. 이벤트·설치된 콜백을 합친 확장 그래프의 SCC는 별도 수치로 유지한다.

### 역할 의존 재검사와 책임 이동 (2026-10-01)

2026-10-01 검토 당시 소스로 검사한 `ROLE_DEPENDENCY` 35건을 코드와 실제 책임 등록에서 정리했다. 기존 역할의 호출 허용표는 넓히지 않았다. 직접 참조와 전체 소유자 전달을 합친 그래프에서 역할 의존 위반과 순환을 각각 검사한다. 이벤트·설치된 콜백의 실행 도달성은 기존 보조 그래프에 남긴다.

- `InventoryOperationCatalogLogic`은 소모품 호환 ID·폐기 재료 판정을, `InventoryEquipmentBindingPolicyLogic`은 raw 장비 소켓 정규화를 소유한다. `PlayerInventorySupportLogic`은 기존 API를 위임하고 하위 Catalog/Domain은 플레이어 컴포넌트 헬퍼를 호출하지 않는다.
- `SkillRulePresentationLogic`은 공개 스킬 호환 ID·전수 차수 비교·숙련도 환급 예상치와 문구를 소유한다. `SkillProjectionDomainLogic`에는 서버 규칙 DTO와 저장 이관을 남긴다. 탐험 버전 상수 소비는 `ExplorationRunVersionLogic`, raw 전투 드롭 cue 연결은 `CombatDropCueDomainLogic`을 사용한다.
- `LeagueApplicationSupportLogic`과 `DiamondLeagueRegistrationLogic`의 실효 계약은 COMPONENT다. 전달받은 플레이어 핸들로 기존 UoW 안의 공유 정산·등록·보존·보상 지급을 수행한다. 리그 도메인은 보상 큐와 계산만 소유한다. 리그 재시도 근거는 `PlayerLeagueComponent._T.leagueEntryContext`에 복사하며 Bridge의 취소 근거와 같은 입력을 사용한다.
- `ExplorationSettlementServiceLogic`은 수동/자동 정산, 아카이브, 사실 outbox와 기존 저장 순서를 소유한다. Application·로그인·퇴장·Persistence 포트가 이 공유 서비스에 도달하고 `ExplorationSettlementApplicationLogic`은 기존 Bridge API의 호환 위임을 유지한다. 실험용 `CombineAutoFactsEnabled` 설정의 소유자는 공유 서비스다.
- `NotificationBadgeProjectionLogic`은 저장 성공 뒤의 우편/게시판 push와 클라이언트 `UIPresentationEvent` 전달도 소유한다. 시장 배지는 `TransferMarketApplicationLogic`의 메모리 snapshot과 로드된 영수증으로 계산한다. `TransferMarketPeriodicLogic`의 서버별 기본90초(운영 `RESILIENCE_MARKET_SLOW_POLL_ENABLED` ON이면 카탈로그180초) REFRESH 또는 이 서버의 성공 CAS 뒤 변경된 사용자에게만 revision push한다. `BuildCountsJson`은 시장 DB를 읽지 않으며 실제 화면·입찰·수령은 fresh read를 유지한다. Bridge는 요청 인증과 호환 진입점만 유지하며 Application/컴포넌트가 Bridge 알림 구현을 역참조하지 않는다. 추가 저장·요약 조회를 넣지 않는다.
- `ServerApplicationCompositionLogic`의 SERVER_COMPOSITION 역할은 서버 시작 시 Bridge foundation·독립 운영 명령과 `PaidRandomPolicyLogic`의 완료를 대상 클라이언트 `CommerceShopPresentationLogic.NotifyPolicyChanged`에 연결하는 명시적 포트를 설치한다. 이 sole root의 역할 계약만 POLICY·PRESENTATION·STORAGE·COMPONENT 조립을 허용한다. STORAGE 연결은 `ResilienceReportLogic`의 기존 저장 관측 카운터 보고 포트로, COMPONENT 연결은 `GameRequestBridgeComponent`의 인증된 응답 관측과 `NotificationBadgeProjectionLogic`의 시장 스냅샷 배지 전달로 제한한다. 일반 정책의 직접 presentation 참조나 하위 역할의 root 참조는 허용하지 않는다. 등록된 policy→notification 콜백 간선도 확장 그래프에서 계속 관측한다. 다른 역할은 이 root를 참조할 수 없다. Bootstrap 이후 설치돼도 이미 존재하는 플레이어를 보완하며 퇴장 저장은 기존 `OnUserLeave → FlushOnLeave`에서 끝낸다. 대화·운영 조회의 transient 상태는 각 소유자의 네이티브 `UserLeaveEvent` handler가 해제한다.

- `PlayerBootstrapWorkflowSupportLogic.Activate`의 로그인 쓰기 횟수 검사는 비용 관측이다. 이미 ACK된 계정을 `LOGIN_WRITE_BUDGET_EXCEEDED` 때문에 로드 실패로 되돌리지 않는다. 기준 초과·관측 예외는 `WRITE_BUDGET_EXCEEDED` 이벤트로 보내며 보고 실패도 계정 준비 상태를 바꾸지 않는다. 실제 native 저장 오류와 quota1000005는 기존 저장 보호 경로를 따른다. ProfileCode가 아직 없는 초기화는 임의 주소를 만들지 않고 보호 상태에서 네이티브 값만 관찰한다. LIVE_RELOAD가 켜져 있고 기존 save 경계가 안전할 때 실제 ProfileCode로 원래 bootstrap을 한 번 재개한다.
- `OperationsPolicyCatalogLogic`은 검증한 진단 한도 두 값을 `DiagnosticLogLogic.InstallPolicy`로 복사 설치한다. 진단 로직은 카탈로그를 역참조하지 않으며 미설치 한도를 임의로 완화하지 않는다. Expedition의 정산 복구 호출은 화면 소유자가 설치한 context capability를 사용한다. 공용 feedback shell은 widget catalog의 component type descriptor로 중복 모션을 제외하고 widget 메서드를 호출하지 않는다.

2026-10-01 검증 이력과 당시 잔여 항목: 역할/직접·전체 소유자 전달 검사와 관련 호스트 회귀를 수행했다. 넓게 실행한 Stage3·저장 크레딧 통합 검사의 `GetTuning` 포트 누락, `SAVE_EXCEPTION`/`ATOMIC_COMMIT_UNCERTAIN` 불일치, 기존 저장 경로의 관측 누락은 수정 전 소스로도 대표 실패를 재현했으며 이 역할 정리의 통과 근거에 포함하지 않는다. 전체 릴리스 감사 통과를 주장하지 않는다. Maker는 빌드를 확인했지만 Play 응답 뒤 실행 컨텍스트 unavailable 또는 실행 긍정 로그 누락으로 서버 기능 검증은 아직 미완료다. 재개 조건은 server_main에서 신규 4개 소유자 등록·서버 포트 설치·호환 `AutoEnvelope` 호출·진단 한도 설치의 `DE-ROLE REVIEW_PASS` 로그를 확인하는 것이다.

보고 채널 `ResilienceReportLogic`은 `OnUpdate`에서 HTTP를 호출하지 않고 5초 간격으로 일회 타이머만 예약한다. 예약 실패는 제한된 메모리 큐를 보존하고 다음 간격에 다시 시도한다. `OnEndPlay`는 타이머 취소보다 먼저 producer 세대를 폐기하므로 취소 예외 뒤 늦게 호출된 콜백도 전송할 수 없다. 이 정리는 계정 저장이나 퇴장 저장을 수행하지 않는다.

UI 예외 자동 대처는 `UIRequestWaitLogic.RecordRecovery`의 고정 rule ID·횟수만 기존 60초 `ReportWindow`에 동봉한다. timing 64행은 그대로 보존하며 최대15개 서로 다른 recovery rule과 생략 관측1개를 같은 행의 독립 scalar pair로 묶는다. 전체 packet 검증·네이티브 송신자 인증·30초 제한을 통과한 뒤 서버 composition이 기존 메모리 카운터와 보고 큐로 전달한다. `REQUEST_EXCEPTION/CLIENT_REPORTED`의 `occurrenceCount`는 회복 처리 관측 횟수이며 저장 실패나 지급 여부의 증거가 아니다. collector는 회귀도 SEV2 이하로 표시하고 기존 요청 실패·대기 비율 분모/분자에 합치지 않는다. REPORTING과 COUNTERS는 독립적으로 적용하며 새 RPC·DB 호출·플래그는 없다. 현재 공통 SDK와 명시 연결한 owner만 계측했으며 51개 화면 전체 연결을 의미하지 않는다. 2026-10-22에 공통 셸 catch 8곳을 같은 경로로 추가 연결했다: 화면 전환 `UITransitionLogic`의 준비·즉시 표시·프레임·경로 실행(`UI.SHELL.PREPARE/IMMEDIATE/TICK/ROUTE`), 알림 팝업 콜백(`UI.NOTICE.CALLBACK`), 보상 획득 연출의 구성·프레임·입력(`UI.REWARD_FX.BUILD/FRAME/INPUT`). 서버 RPC 큐 외곽 catch(`GameRequestBridgeSupportLogic.RunQueuedRequest`)도 `REQUEST_EXCEPTION`·`RPC.APPLICATION.EXCEPTION`으로 기록한다. 계정 작업 내부 예외는 기존 `PERSIST.REQUEST.EXCEPTION`이 먼저 잡으므로 외곽 기록은 그 밖의 예외만 나타낸다. collector는 빌드별 첫 발생을 Discord로 알리며 발송 대상은 PUBLISHED 환경뿐이다.

`PersistenceRecoverySupportLogic.ScheduleWriteRecovery`의 예약은 메모리에서 한 번만 소비한다. 이미 소비되거나 교체된 콜백은 현재 타이머 ID와 복구 작업을 변경하지 않는다. 원래 쓰기가 미확정인 동안 같은 영역의 후속 저장을 막고, 확정 후 새 세대를 저장한 뒤 도착한 옛 콜백도 저장·재확인·중복 예약을 수행하지 않는다. 이 식별은 네이티브 타이머 콜백에만 적용되며 계정 접속 소유권이나 저장 키를 추가하지 않는다.

### 4.1 게이트가 쓰는 세 의존 그래프

`audit_release.cjs`는 목적이 다른 세 그래프를 따로 만듭니다. 하나로 합치면 판정이 섞여 잘못된 수정을 유도합니다.

| 그래프 | 구성 | 판정 | 성격 |
| --- | --- | --- | --- |
| **토큰 그래프** (`entry.deps`) | `.mlua` 원문의 `_클래스명`, 리터럴 컴포넌트 조회, 생성자·상속·구체 속성/인자/반환 타입 | `MUTUAL_DEPENDENCY`, `DEPENDENCY_SCC` (**실패**), `LAYER_DIRECTION` 계열 | 정적 참조 |
| **결합 그래프** (`couplingAdjacency`) | 토큰 그래프 + support self-injection 엣지 | `ROLE_DEPENDENCY` (**실패**) | 지식 결합 |
| **확장 그래프** (`augmentedAdjacency`) | 결합 그래프 + presentation topic 엣지(발행자→구독자) + 조립 지점 포트 엣지 | `AUGMENTED_MUTUAL_DEPENDENCY`, `AUGMENTED_DEPENDENCY_SCC` (경고) | 런타임 도달성 |

- **전체 소유자 전달 엣지**는 이름에 Support·Loader가 있는지와 무관하게 알려진 모든 클래스의 호출 인자를 검사합니다. 인자 전체가 `self` 또는 지역 별칭이면 피호출자→소유자의 역방향 간선을 추가합니다. `extractSelfInjectionSupportEdges`에는 문자열을 제거하지 않은 소스를 전달하며, 문자열·주석 속 이름은 코드로 해석하지 않습니다. 점 필드 대입과 테이블 생성자의 키는 지역 별칭을 바꾸지 않습니다. 별칭은 블록·함수 매개변수의 범위와 복수 대입의 우변 평가 순서를 따릅니다. 지역변수와 객체 필드가 섞인 복수 대입도 각 우변의 위치를 유지하며, 버려지는 추가 우변을 포함해 모든 우변의 호출을 기존 별칭으로 검사한 뒤 좌변을 갱신합니다. 복합 대입은 이전 별칭을 해제합니다. 초기값 없는 복수 선언도 모든 이름을 가리며, 같은 이름의 지역변수·매개변수는 전역 싱글턴보다 먼저 해석합니다. 조건부 경로는 가능한 소유자·피호출자를 보수적으로 합산합니다. 비교·산술 결과를 소유자 별칭으로 세지 않습니다. `self.Entity`·명시 컨텍스트 생성 결과·콜백은 전체 소유자 전달로 세지 않습니다. 이는 토큰·지역 별칭·기본 분기에 대한 정적 검사이며, 임의의 테이블 내부나 실행 중 데이터 흐름 전체를 추적하는 분석은 아닙니다.
- **topic 엣지**는 지식 결합이 **아닙니다**. 발행자는 구독자를 참조하지 않고, 그렇게 떼어놓는 것이 버스의 존재 이유입니다. 그래서 `ROLE_DEPENDENCY`에 넣지 않습니다 — 넣으면 UI 클래스를 하나도 참조하지 않는 클래스에 `SUPPORT->UI`가 찍히고, 함의된 수정(버스 제거)이 의도와 반대가 됩니다. 대신 허용되지 않은 역할 쌍을 건너는 topic 엣지는 `TOPIC_ROLE_CROSSING` 경고로 따로 보고하고, 순환 검출에는 그대로 반영합니다. 해소 방향은 구독자 이동 또는 topic 재지정입니다.
- 확장 그래프에는 이벤트 응답·후크·전투 재귀의 실행 왕복도 포함됩니다. 그 SCC를 곧바로 클래스 지식 의존으로 판정하지 않습니다. 전체 소유자 전달과 구체 타입 역참조는 제거하고, 설치된 실행 포트는 목록과 경고로 계속 노출합니다.
- **조립 지점 포트 엣지**(2026-09-27 의존 순환 해소 계획 D1): 조립 지점(`UI_COMPOSITION`)이 셸 서비스에 `_Service:Register<이름>Port("키", 콜백)`으로 꽂는 콜백은 토큰이 없어 그래프에 보이지 않습니다. 모든 등록은 [`tools/msw/ui_composition_ports.csv`](../tools/msw/ui_composition_ports.csv)에 서비스·키·구현 클래스로 남기고, 게이트가 그 행을 `서비스→구현` 엣지로 확장 그래프에 더합니다. 목록에 없는 등록(`PORT_REGISTRATION_UNLISTED`), 조립 지점이 아닌 클래스의 등록(`PORT_REGISTRAR_NOT_COMPOSITION`), 쓰이지 않는 행(`PORT_LIST_STALE`)은 실패입니다(`lib/audit_ports.cjs`).
  - 인스턴스 채널에 꽂는 `channel:Register<키>Port(콜백)`도 같은 목록으로 관리합니다. 키는 `Register`와 `Port` 사이 이름이고, 서비스는 그 키를 가진 유일한 행으로 정합니다. 등록자 역할은 `*_COMPOSITION`이어야 합니다.
  - **요청 브리지(순환 해소 P2).** 플레이어별 `GameRequestBridgeComponent`는 브리지 그래프의 **맨 아래 채널**입니다. RPC 수신·응답 캐시·디스패치 캐시(`ObserveDispatchResult`)·재시도 타이머만 소유하고, 위에 있는 Session·Support·Exploration 브리지의 이름을 모릅니다. 부트스트랩·캐시 miss·재시도의 Load 요청은 `Load` 포트, 결과 적용은 `Result` 포트, 일반 우편 변경 알림은 `MailChanged` 포트로만 부릅니다. 세 포트는 클라이언트 조립 지점 `GameRequestBridgeClientCompositionLogic`(`BRIDGE_COMPOSITION`)이 로컬 플레이어 컴포넌트를 찾은 첫 프레임에 한 번 꽂고(`DE-PH1 BRIDGE_PORTS_WIRED`), 그 전에 온 호출은 컴포넌트가 순서대로 보관했다가 재생합니다. RPC 수는 바뀌지 않습니다. Maker 시작 검사 요청은 `Result` 포트가 성공한 Load를 적용한 직후 부릅니다. StartAuto의 즉시 정산(`claimRequest`)은 `GameRequestBridgeExplorationLogic`이 같은 요청 안에서 응답 직전에 처리하고, 컴포넌트의 `SendApplicationResult`는 결과 전달만 합니다.
  - **UI 셸 서비스(순환 해소 P3).** `UIScreenDismissLogic`(`back.*`(획득 오버레이용 `back.overlay` 포함)·`back.<screen>`·`fallback.<screen>`·`busy.<screen>`·`special.<action>`·`home.<screen>`), `UIScreenHistoryStateLogic`(화면 키별 어댑터), `UITransitionLogic`(`dispatch`·`known`·`fadeGate.<screen>`·`routeObserved`), `UILargeScreenLayoutLogic`(`prepare.<screen>`), `UISafeContentLayoutLogic`·`IllustratedLoadingLogic`(`dispatchMemberRecycler`·`presentationSnapshotJson`), `UIScreenKeyboardRouterLogic`(포커스 컨텍스트 키)는 화면·시험 화면·조립 지점을 이름으로 부르지 않고 이 포트만 부릅니다. 포트 등록은 조립 지점 `OnBeginPlay` 한 곳에서 순서대로 하고, 등록 직후 `UIScreenShellPortsLogic:VerifyComplete`가 포트·어댑터가 가리키는 화면이 모두 생명주기 등록돼 있는지 확인합니다(`DE-UI COMPOSITION_COMPLETE`, 실패 시 `log_error DE-UI COMPOSITION_INCOMPLETE`). 같은 검사를 `tests/tooling/dependency_cycle_ratchet.test.cjs`가 정적으로 하고, `UISHELL` 클래스가 UI·FIXTURE·조립 지점을 참조하면 실패시킵니다. 시험 화면(MiniGameTest·SkillShowcase)의 이름은 조립 지점만 압니다.
- **같은 역할 안의 하위 순서**: 역할표는 DOMAIN→DOMAIN·UI→UI를 막지 못하므로 [`tools/msw/role_subranks.csv`](../tools/msw/role_subranks.csv)가 영역별 순위(0=최상위)를 둡니다. 같은 영역에서 순위가 큰 클래스가 작은 클래스를 부르면 `SUBRANK_DIRECTION` 경고입니다. 영역이 끝날 때 그 영역만 실패로 올립니다(래칫).
- 강한 순환·상호 참조 쌍과 DataStorage 호출 지점은 `tests/tooling/dependency_cycle_ratchet.test.cjs`가 `fixtures/dependency_cycle_baseline.json`·`fixtures/data_storage_call_sites.json`의 기록값과 같고 P0 상한 이하인지 검사합니다. 순환이 줄면 같은 변경에서 `probes/dependency_cycle_snapshot.cjs --write`로 조입니다. DataStorage P0 상한은 스냅샷 도구가 올리지 않으며, 사용자 승인으로 올릴 때만 사유를 `p0.note`에 남깁니다(2026-10-10 출시 기능 누적분 92→110 상향). 2026-10-15 은퇴 기록 쪽 읽기(`RetiredCareerArchiveStorageLogic:EnsureLoaded`, BatchGetAndWait)를 현재 목록에 추가했으며 사용자 승인으로 BatchGetAndWait P0 상한을 10→11(합계 110→111)로 올렸습니다. 이 STORAGE 로직은 Characters 집계를 이름으로 꺼내지 않고, 호출 Application의 `RetiredArchiveHandle(owner)`가 빌려주는 `{read=현재 Characters 데이터, cache=세션 캐시}`만 씁니다.

> `TOPIC_ORPHAN`은 오래도록 구조적으로 발화 불가능했습니다. 추출기가 발행측 topic과 구독측 topic을 한 집합에 담아 등록된 topic이 항상 “발행됨”으로 보였기 때문입니다. 지금은 `extractPublishedTopics` / `extractSubscribedTopics`로 갈라 `TOPIC_NO_PUBLISHER`(발행자 없음)와 `TOPIC_ORPHAN`(구독자 없음)을 따로 판정합니다. topic 이름은 문자열 리터럴 안에만 있으므로 두 추출기는 **raw text**를 훑습니다 — `stripMluaForScan`을 통과시키면 전부 지워져 0으로 보고됩니다.

## 5. 권위 mutation 표준 흐름

플레이어 데이터가 바뀌는 새 유스케이스는 다음 순서를 따릅니다.

1. Bridge가 `senderUserId`, operation ID와 최소 입력만 Application에 전달합니다.
2. Application이 load gate, 소유권, rate limit, 현재 상태를 검사합니다.
3. 변경될 모든 Aggregate Component를 선언해 UoW를 시작합니다.
4. Domain helper가 디코딩된 데이터만 판정·변경합니다.
5. UoW commit이 dirty 표시와 저장을 한 번에 처리합니다.
6. 실패하면 UoW snapshot으로 복원하고 안정적인 오류 code를 반환합니다.
7. Projector가 Client에 필요한 필드만 DTO로 만듭니다.

직접 `SaveAllAndWait`, `SaveDirtyAndWait`, `MarkDomainDirty`를 호출해 UoW를 우회하지 않습니다. 단일 aggregate 변경도 동일한 경계를 쓰면 이후 도메인이 추가되어도 호출부를 다시 설계할 필요가 없습니다.

재화 작업의 `ok=true`는 새 차감과 이미 처리된 요청을 모두 포함합니다. `SpendWalletOnce`의 `mutated=false`를 받은 이름·외형 변경은 해당 변경을 재적용하거나 그 변경을 위한 commit을 호출하지 않습니다. `characterMeta.appliedOps`에는 무료 성격 선택도 들어가 지갑 이력보다 먼저 정리될 수 있으므로, 남아 있는 지갑 영수증도 도메인 재적용을 막는 근거입니다. 새 변경은 기존 `Characters` + `Resources` UoW로 함께 저장하며 영수증 보관 한도나 저장 스키마는 바꾸지 않습니다. 응답 스냅샷의 기존 정규화·별도 정산 갱신은 이 no-op 보장과 구분합니다.

승급 수령은 레벨을 1 올리고 작업 ID로 식별되는 대기 레벨업 제안을 같은 수령 저장에 넣습니다. 클라이언트(`ExpeditionMaintenanceUILogic.BeginPromotionGrowth`)는 수령을 보낸 화면·방문에 응답이 도착하면 그 레벨업을 `_PostSettlementGrowthQueueLogic`으로 처리한 뒤 원래 화면을 다시 엽니다. 늦은 응답으로 다른 화면을 다시 열지 않습니다. 성격은 생성 시 고정되며 승급은 성격 후보를 만들지 않습니다(2026-10-21). 구버전 저장의 미결정 후보는 `AccountMigrationLogic.CloseUnresolvedPromotionChoices`가 다음 로그인에서 이전 성격으로 종결하고 기존 bootstrap 원자 저장에 참여합니다. 명시적 선택 완료본은 변경하지 않습니다. 이 복구를 일반 스냅샷 정규화나 코스메틱 저장에 넣지 않습니다. 외형 변경은 기존 성격 태그와 저장된 선택 기록을 그대로 보존합니다.

GlobalDataStorage가 섞이면 로컬 UoW만으로 원자성이 생기지 않습니다. 이 경우 operation ID와 상태 전이를 저장하고, reserve → external CAS → local commit → ack 순서 또는 명시적 보상 작업을 구현합니다.

## 6. 정적 DB와 하드코딩 기준

다음 값은 코드 상수가 아니라 `RootDesk/MyDesk/Data/Catalogs/*.csv`가 소유합니다.

- 콘텐츠 ID, 표시명, 정렬 순서와 활성 여부
- 확률, 가중치, 비용, 시간, 제한, 점수와 보상 계수
- 스킬·장비·던전·몬스터·아바타·상점·시설·연맹 정의
- 레거시 ID 별칭과 FK
- 에셋 RUID 및 renderer 계약
- UI 문구·번역, 서버가 생성하는 우편·소대명·판정 문구, 이름 금칙어

던전 선택 화면의 테마 배경은 `PresentationAssetData.csv`의 `DUNGEON.<dungeonId>.MAP_BACKDROP` sprite를 사용한다. `ExpeditionDispatchBackgroundSupportLogic`이 자신의 Entity 참조·기본 배경 캡처 상태를 소유하며, 뷰는 `ApplyDungeonSelectionBackground(dungeonId)`에 선택 ID만 전달한다. helper는 `PresentationAssetCatalogLogic`으로 조회하여 `DungeonStep/BackgroundClip/Artwork.SpriteGUIRendererComponent.ImageRUID`에 적용하고, 화면 이탈·등급 변경 시 `RestoreDefaultBackground()`로 기존 기본 패널 RUID를 복원한다. UUID·경로·부모 탐색 fallback과 누락 경고는 유지한다. 던전별 출현 정보는 `PlayerClientSnapshotProjectorLogic.BuildDispatchDungeonPreviews`가 서버 카탈로그에서 공개용 필드만 투영한다. `ExpeditionDispatchRosterViewSupportLogic`은 우측 상세·드롭 팝업·선택 소대의 장비 적용 능력치 합계를 그리며 전투 판정이나 보상 지급을 변경하지 않는다. 몬스터 미리보기(`BuildDispatchMonsterPreview`)는 보유 스킬 ID, 일반 보스 추가 스킬의 등급만(`BossSkillLoadoutPolicyLogic:ExtraSkillGrade`, 런별 실제 스킬은 비공개), 드롭 행을 싣는다. 스킬·아이템 정보 카드는 PRESENTATION `MonsterInfoTooltipPresenterLogic`이 채운다. 던전 내 보스 카드는 SPAWN cue의 공개 `bossDetail`(`HeadlessCombatLogic:BuildBossSpawnDetail`)을 `PartyStatusHudSinkLogic:PresentBossSpawn`/`ApplyBossHpCue` 포트로 받아 PRESENTATION `BossStatusCardPresenterLogic`이 그리며, 소유 여부는 `PartyStatusHudUILogic`이 판단한다.

정확한 배경 행이 없으면 `PresentationAssetCatalogLogic.FindRuid`가 같은 테마의 DUN_LOW 행으로 조회하며 MAP_BACKDROP에도 같은 규칙을 적용한다.

던전 UI 스킨은 클라이언트 전용 `@Logic` 두 개로 구성된다. `DungeonUISkinCatalogLogic`은 `generate_dungeon_ui_skin.cjs`가 생성하는 데이터 소유자로, 팔레트·역할 메타·ready 테마·엔티티 경로 바인딩을 제공한다. `DungeonUISkinLogic`은 현재 테마를 소유하고 `PresentationAssetCatalogLogic.GetRuid("UI.DUNGEON_SKIN.<THEME>.<ROLE>")`로 스프라이트를 적용한다. 수동 탐험 뷰는 `ApplyForDungeon(dungeonId)`만 호출한다. 재사용 셀과 레일 카드는 각 뷰의 `ApplySlot`·`RefreshSkin`·`ReskinInventory`가 다시 그린다. 스킨은 표시만 바꾸며 판정·저장에는 관여하지 않는다.

코드에 남겨도 되는 값은 구조적 불변식과 프로토콜 계약입니다. 예를 들어 `schemaVersion`, 안정 해시 알고리즘의 seed·modulus, 영속 ID 호환 길이, basis-point 계산 방식, DTO 필드명, 정확히 세 명을 요구하는 게임의 핵심 불변식은 코드 검증에 남길 수 있습니다. 다만 entitlement ID 허용 길이, 확률 분모처럼 운영 정책인 숫자는 이름 있는 dataset rule로 이동합니다.

Catalog 로더는 다음을 모두 검사한 뒤에만 cache를 교체합니다.

- 필수 열, 엄격한 integer/number/boolean/JSON 형식
- PK, 복합 key, `sortOrder` 중복과 연속성
- 범위, 확률 합, min/max 관계
- 다른 canonical dataset을 가리키는 FK
- manifest의 행 수 계약: `MINIMUM`은 실제 행 수가 `minRows` 이상, `EXACT`는 정확히 같아야 함

조회 메서드는 table을 재귀 복사해 반환합니다. 소비자가 catalog cache를 직접 바꿀 수 있게 하지 않습니다.

**ValidationResult 계약 (Catalog / Loader / Validator)** — CSV·dataset 검증 실패는 `return false`만으로 끝내지 않습니다. `_ValidationResultLogic:Fail(code, dataSet, row, column)` 또는 동일 시그니처의 `ValidationFail`/`FailCatalog` 래퍼를 호출해 `log_error`에 `dataSet`·`row`·`column`을 남깁니다. 반환 형태는 `{ ok = false, code, dataSet, row, column }`입니다. **Domain / Policy**의 순수 계산·런타임 predicate(`ValidateWallet` 등)는 `nil` 센티넬을 허용합니다.

`DataSetManifestData.cardinalityMode`는 확장 가능한 콘텐츠 표에는 `MINIMUM`, 행의 추가·삭제 자체가 schema/운영 계약인 고정 규칙 표에는 `EXACT`를 사용합니다. `EXACT` 표의 행을 의도적으로 바꿀 때는 같은 변경에서 `minRows`도 함께 갱신합니다.

`MINIMUM` 표의 기획상 의도적인 삭제가 기존 하한을 넘으면 남은 유효 행을 확인하고 해당 `minRows`와 삭제 이유를 함께 갱신합니다. 전술행동 통합 후 `ExplorationActionRuleData`는 경계휴식 2행을 제거한 29행이며 하한도 29입니다. 런타임 검증 우회나 더미 행으로 수를 맞추지 않습니다. `content_manifest_startup_regression.py`가 실제 `ContentValidatorLogic.ValidateDataSetManifest`·`BuildIdSet`과 전체 CSV를 실행해 정상 선언 및 행 누락·중복 키·`EXACT` 불일치 거절을 검사합니다. 이 검사는 `core`·`storage`·전체 호스트 실행에 등록하며 Maker 검증을 대신하지 않습니다.

### `master/` JSON — CSV 위의 저작 소스

CSV 생성 공통 유틸리티 `tools/msw/builders/dataset_generation_support.cjs`는 따옴표 밖의 LF/CRLF만 레코드 경계로 해석하며, 셀 안의 줄바꿈·한글·쉼표·이스케이프 따옴표를 보존합니다. `serializeCsv`의 BOM·레코드 개행·마지막 개행 옵션은 유지합니다. 파일 끝의 빈 물리 행은 종전처럼 무시하므로, 단일 열의 빈 값 행은 `""`로 출력해 구분합니다. `node tools/msw/dataset_generation_regression.cjs`가 합성 경계 사례와 현재 CSV 전체의 값 왕복·결정적 출력을 검사하며 `audit_release.cjs`에 포함됩니다. 이 호스트 유틸리티 시험만으로 Maker의 여러 줄 셀 런타임 지원이나 전체 콘텐츠 생성기의 성공을 증명하지는 않습니다.

일부 콘텐츠 표는 손편집 CSV가 아니라 `master/*.json`에서 생성됩니다. 이 이중 소스는 **게이트가 두 쪽의 일치를 증명할 때만** 정당합니다. `master/manifest.json`이 정본 레지스터이고, 각 파일은 `schema`(대응 JSON Schema), `role`, `sha256`을 선언합니다.

| `role` | 의미 | 보장 |
|---|---|---|
| `generator-input` | `tools/msw/builders/generate_content_datasets.cjs`가 읽는 파일 (`monsters.json`, `events.json`, `dungeon_monster_pools.json`) | 재생성 결과가 커밋된 CSV와 **바이트 동일**. 다르면 `MASTER_CSV_DRIFT` 실패 |
| `reference` | GDD 부록이 인용하는 저작 기록 (나머지 8개) | 없음. **런타임 진실로 취급하지 않습니다** |

편집 절차: `master/*.json` 수정 → `node tools/msw/builders/generate_content_datasets.cjs --publish` → `node tools/msw/builders/refresh_master_manifest_hashes.cjs`(`sha256` 실측 재계산) → `node tools/msw/audit_release.cjs`. CSV를 직접 고치고 master를 방치하면 다음 재생성이 그 편집을 되돌립니다.

> 이 규칙이 없던 동안 `master/monsters.json`은 flat-combat 이관 한 세대만큼 뒤처졌고(32/32행의 `basic_attack`·`patterns` 불일치) 아무 검사도 그것을 알리지 않았습니다. `reference` 파일에는 이 보장이 없으므로 `master/skills.json`은 같은 이관 이전 상태이며, `MASTER_POSITIONAL_SELECTOR` 경고로 노출됩니다.

> **이중 소스는 생성기가 살아 있는 동안만 계약입니다.** 2026-08-27 실측에서 `master/monsters.json`이 다시 한 세대 뒤처져(32몬스터 창작 이름 세대 vs 커밋 CSV 61몬스터) 생성기가 locale key 부재로 예외 종료하고 있었고, 생성기가 죽어 있는 동안 `MASTER_CSV_DRIFT` 검증 자체가 불가능해 5개 표가 조용히 갈라졌습니다. 즉 **생성기 예외는 "도구 고장"이 아니라 계약 정지**입니다. 복구 도구는 `tools/msw/builders/resync_master_monsters.cjs`(커밋 CSV → `master/monsters.json` 역산, `--check` 지원)이고, 역산이 충실한지는 재생성 결과가 바이트 동일한지로 증명합니다 — 단 **바이트 동일은 변환의 정확성만 증명하고 방향(어느 쪽이 정본인가)은 증명하지 않습니다.** 방향의 근거는 "런타임이 CSV를 읽는다"는 사실입니다.

> **던전 후보는 명시적으로 저작합니다.** `DungeonMonsterPoolData`는 `master/dungeon_monster_pools.json`에서 1:1로 생성합니다. 2026-09-09 요청에 따라 하급~상급 숲·불·유적 9개 던전은 일반 2종·엘리트 2종의 단계별 테스트 로스터를 사용하며, 이전 등급 엘리트를 다음 등급 일반으로 쓰는 변형을 포함한 전용 몬스터 정의 33개(숲 10개, 불·유적 23개)를 `master/monsters.json`에 추가했습니다. 몬스터 역할은 정의에 고정되므로 기존 보스·다른 던전 ID를 재사용해 역할을 바꾸지 않습니다. 후보 종수 검증은 생성기·정적 감사·런타임 모두 `CombatRuntimeRuleData.DUNGEON_NORMAL_POOL_MIN_ROWS`(현재 2)를 따릅니다.

문구는 실행 공간에 따라 두 저장소로 나눕니다. 클라이언트 화면 문구는 Default 방식의 8개 `Locale*Data.csv`가 소유합니다. 정적 제목·버튼·안내는 컴포넌트의 `IsLocalizationKey=true`와 키 직접 연결로 표시하며 `AllowAutomaticTranslation=true`를 사용합니다. 수치·이름·상태 조합은 ClientOnly `PresentationCopyCatalogLogic`이 MSW `GetText`·`GetTextFormat`·`SmartFormat`으로 해석합니다. 언어 선택은 MSW `CurrentLocaleId`를 따르며 자체 언어 선택값을 두지 않습니다. 서버가 DTO·우편에 넣어야 하는 문구는 server-only `SystemTextData.csv`를 `SystemTextCatalogLogic`으로 읽습니다. 분할 대상과 key prefix 소유 규칙은 `tools/msw/lib/locale_partition_contract.cjs`가 단일 소유하며, key가 어느 파일에 들어갈지는 그 계약이 결정합니다(미매칭 key는 `LOCALE_ROUTE_UNOWNED`로 차단). 이름 금칙어는 `CharacterReservedNameData.csv`가 소유합니다. `.mlua`의 한국어 문자열 리터럴은 허용하지 않으며, release audit가 문구 key 누락과 사용되지 않는 고아 key도 막습니다.

로케일 열은 `ko,en,zh-cn,zh-tw,ja,es` 순서입니다. 현재 6개 언어가 모두 활성화되어 있으며 활성 로케일 키 5462개의 각 언어 번역값이 채워져 있습니다. `LanguageOptionData.enabled=false`인 준비 언어도 열 구조에는 포함하며 활성 언어에만 전체 번역을 요구합니다. 이 값은 MSW 릴리즈 설정을 대신하지 않습니다. `LocalizedUIBindingLogic`은 언어가 바뀌면 마지막 초기값과 같은 동적 문구만 갱신하고 편집된 값·이름·입력값은 보존합니다. 이름 경로의 Text/숫자 접미사도 자동번역에서 제외합니다. 로딩·마법각인 생성기는 Source를 한국어로 유지하고 기존 번역을 보존하며, 번역된 원문을 바꾸면 재번역 확인을 요구합니다. UI 연결 생성기는 임시 경로에서 UIBuilder 검증을 모두 마친 뒤 UI·연결 표·manifest를 함께 게시합니다.

운영자 직접 지급 우편은 고정 제목·발신자를 `mail.operator.custom.title`·`mail.operator.sender` 키로 동결합니다. ClientOnly `PresentationCopyCatalogLogic.MailText`가 우편 목록·상세·운영자 미리보기에서 현재 언어로 해석하며 기존 `OPERATOR_CUSTOM` 원문도 표시만 지역화합니다. 운영자 입력 사유·첨부·영수증은 유지합니다. 스킬 비교의 `previewOmitPattern`·`previewCooldownPattern`·`previewCooldownFormat`은 `generate_monster_skills.cjs`가 공개 `MonsterSkillData`에 생성하는 원문 가공 메타데이터입니다. 서버·클라이언트 코드에 한국어 패턴을 직접 두지 않으며 전투 수치·Lv.1 원본 설명은 바꾸지 않습니다.

각 번역 CSV의 `Key`는 `localeCompare(key, "en")` 순으로 정렬하며 모든 활성 언어의 번역값을 채웁니다. `ContentLocaleKeys`의 집합은 이 8개 표의 합집합과 정확히 같아야 합니다. `generate_phase10_locale_visual_data.cjs`는 잘못된 입력을 자동으로 숨기거나 누락 키를 보충하지 않으므로, 새 문구와 키 등록을 함께 수정한 뒤 dry-run·게시·`audit_phase10_data.cjs`를 실행합니다. 이 감사와 `locale_catalog_regression.cjs`는 release 감사뿐 아니라 `tooling`·전체 호스트 실행에도 포함합니다. 운영 화면의 현재 문구는 PageHost 빌더가 직접 넣습니다. 구 `Label0`~`Label6`용 빈 번역 키는 등록하지 않습니다.

상품 주문·재화 부족·대원 방출·스킬 장착/습득·성장방침 안내의 동적 값은 `ui.shop.008/009`, `ui.facility.046`, `ui.skillchoice.058/062`, `ui.maintenance.109`의 `{0}`·`{1}` 인수로 전달합니다. 번역문 앞뒤에 이름·수량을 다시 붙이지 않습니다. `.057/061/108`의 기존 앞 문구는 유지하며 해당 템플릿과 함께 검증합니다. 몬스터 스킬석 표기는 `스킬 이름: {0}`, `쿨타임 : {0}s`를 유지합니다. `localized_dynamic_copy_regression.py`는 실제 호출부와 6개 언어 CSV를 함께 실행해 값 중복·수량 단위·선택 개수 괄호를 검사합니다.

## 7. 기능 추가 위치를 고르는 법

### 새 스킬·장비·몬스터·아바타·던전

코드에 ID 분기문을 추가하기 전에 `Asset_Management_Guide.md`의 대응 카탈로그를 수정합니다. 새 CSV는 같은 이름의 `.userdataset`, 고유 UUID, 용도에 맞는 `cardinalityMode`를 지정한 `DataSetManifestData.csv` 행을 함께 추가합니다. RUID는 비주얼 데이터셋에만 둡니다.

### 새 플레이어 저장 도메인

1. payload를 소유할 `*DataComponent`에 schema, migration, validation을 구현합니다.
2. 플레이어 model에 Component를 부착합니다.
3. `PersistenceDomainData.csv`에 안정 `domainKey`, component type, 순서, 크기 한도와 명시적인 `lifecyclePolicy`를 추가합니다. 혼합 도메인은 보존할 하위 경로를 문서화하고, 아직 결정하지 않은 항목은 `REVIEW`로 둡니다.
4. mutation은 전용 Application + UoW를 통해서만 수행합니다.
5. 최초 계정, 구버전 migration, 중복 operation, 저장 실패 복원을 검증합니다.

### 새 화면

UIBuilder로 `.ui`를 만들고 `*UILogic`은 DTO 렌더링만 담당하게 합니다. 콘텐츠 표시명과 아이콘은 presentation catalog에서 조회합니다. 서버 mutation은 Bridge의 새 요청과 전용 Application 유스케이스로 연결합니다.

UI 에디터에서 만든 커스텀 그룹은 `UIGroupType.UIType`을 사용합니다. 미사용 기본 HUD `DefaultGroup`과 WoodReference 5종은 `ui/ReferenceUI.ui`의 일반 컨테이너로 통합하며, 이 파일에는 최상위 `ReferenceUI`만 UIGroup을 가집니다. 참고 UI는 DefaultShow=false와 시작 시 숨김 처리로 플레이에서 비활성 상태를 유지합니다. 그룹별 `GroupOrder`는 중복 없이 배정합니다. 독립 화면은 별도 `.ui`로 두되 숨김 상태에서 컨트롤러 생명주기가 멈추지 않도록 UIGroup 내부 컨트롤러가 아니라 항상 실행되는 UIShell `@Logic`이 자식 `ScreenRoot.Enable`을 관리합니다.

최상위 화면 진입은 `_UIScreenStateLogic:Navigate(...)`만 사용합니다. 모달 ID·루트 경로·세션 정리 콜백은 `UIScreenRegistryLogic`의 같은 등록 항목이 소유합니다. `UIScreenCoordinatorLogic:RegisterScreenLifecycles()`가 시작 시 등록하고, State의 `GetModalRootMap()`과 `UIScreenSessionResetLogic:TryResetCurrent()`가 이 정본을 사용합니다. 등록 누락은 전환을 중단하고 진단 로그를 남깁니다. 새 모달을 추가하면서 별도 닫기 목록을 만들지 않습니다. `CountEnabledModalRoots()`는 이 정본의 실제 `ScreenRoot.Enable` 상태를 세고, 기본 화면은 0개·독립 모달은 1개, 본부에서 연 SCOUT·MAILBOX는 입력이 잠긴 본부 배경을 포함해 2개라는 소유권 불변식을 `LogOwnershipInvariant()`로 기록합니다. 등록 경로가 사라지면 `SetEnabled()`가 `DE-UI ROOT_MISSING`을 남겨 조용한 표시 실패를 허용하지 않습니다. State는 OverlayOwner를 역참조하지 않고, OverlayOwner만 State의 공개 조회를 사용합니다.

~~`origin/feature/UI&UX`와 병합하기 전에는 해당 브랜치가 소유한 `AutoExplorationUI.ui`, `ExpeditionDispatchUI.ui`, `ManualExplorationUI.ui`의 대량 Builder 재직렬화를 피합니다.~~ **(2026-08-27 해제)** `feature/UI&UX`는 PR #1(`95105202`)로 `develop`에 병합되고 `feature/League`가 `f82216ef`로 그 `develop`을 흡수했으며, 원격 브랜치도 삭제됐습니다(`git fetch --prune` 확인). **이 제약은 더 이상 유효하지 않으므로 `.ui` 대량 재직렬화를 미룰 이유가 없습니다.** 세 그룹의 `UIType` 전환은 현재 `feature/League` 상태를 기준으로 UIBuilder를 실행해 적용합니다.

### 새 공유 시스템

Domain state machine, Application orchestration, Storage port를 각각 분리합니다. Storage API는 `Load/Get`, `Insert/CompareAndSwap`, opaque token처럼 업무 중립적인 용어를 사용합니다. Storage가 `CreateAlliance`, `ResolveAuction` 같은 도메인 메서드를 호출하면 역의존입니다.

## 8. 자동 구조 감사

작업 후 아래 명령을 프로젝트 루트에서 실행합니다.

```text
node tools/msw/audit_release.cjs
node tools/msw/inventory/architecture_inventory.cjs --summary
node tools/msw/inventory/hardcode_inventory.cjs --summary
node tools/msw/inventory/hardcode_inventory.cjs --name=SettlementLogic --all
node tools/msw/inventory/hardcode_inventory.cjs --layer=CATALOG --summary
```

첫 명령은 위반이 있으면 실패하는 release gate이며, 내부에서 회귀·감사 스크립트 **29종**(2026-09-11 통합 기준)을 실행합니다.
목록의 정본은 `audit_release.cjs`의 `regressionScripts`이고, 실측 목록은
`node tools/msw/audit_release.cjs`의 `gateScripts.wired`로 확인합니다 — 여기에 이름을 복제해 두면
스크립트가 늘 때마다 낡습니다.
`tools/msw` 루트의 게이트 진입점(`audit_*`, `*_regression`, `*_fingerprint`, `*_status`,
`*_completion`, `*_alignment`)이 이 목록에도 `deferredGateScripts`에도 없으면
`GATE_SCRIPT_UNWIRED`로 실패합니다 — 감사 스크립트를 추가하고 배선을 잊는 것을 게이트가 막습니다.
`deferredGateScripts`는 현재 **비어 있습니다**. 두 번째 명령은 모든 클래스의 역할, 파일, 줄·메서드 수, fan-in/fan-out, 직접 DataService/DataStorage 사용과 의존 대상 전체를 JSON으로 보여 줍니다. 세 번째 명령은 숫자를 라이브 튜닝, 구조, 검증, fixture, 결정론 알고리즘, 플랫폼·영속 프로토콜 계약으로 나누고, 2026-09-27부터는 표현(색상·UI 좌표·모션, `class_roles.csv`의 UI/UISHELL/PRESENTATION 역할), 플랫폼 계약(결과 코드·정수 한계·단위 변환), 문자열·바이트 형식, 공학 안전 한계도 따로 셉니다([Hardcode_Tuning_Exceptions](Hardcode_Tuning_Exceptions.md)). 운영 데이터로 옮겨야 하는 것은 `tuningNumberCandidates`입니다. **새 숫자 상수를 넣는 같은 변경에서** 반드시 ① 라이브 튜닝 ② 검증 계약 ③ 구조·프로토콜 계약 ④ 결정론·fixture ⑤ 표현 중 하나로 판정하고, ①은 typed CSV 소유자에 두며 ②~⑤는 코드에 둡니다(②~④는 코드 주석이나 계약 문서에 존치 이유를 남깁니다). 표현 역할 클래스라도 가격·보상·확률 같은 게임 값은 ①입니다. 사후 일괄 정리를 기본 흐름으로 삼지 않습니다. 인라인 table은 DTO와 authored lookup table을 사람이 구분해 검토합니다. `largestClasses`와 `highestCoupling`을 먼저 보고 새 책임이 다시 파사드나 중앙 저장소에 쌓이지 않았는지 확인합니다.

감사기는 다음 회귀를 실패로 처리합니다.

- 클래스 간 직접 상호참조
- Tarjan 분석에서 크기 2 이상인 순환 SCC
- Application → Application 직접 호출
- Catalog/Repository/Registry와 Domain/Policy/Rules의 상위 계층 역참조
- 호환 파사드 → 하위 모듈 방향을 거꾸로 만드는 하위 모듈의 파사드 역참조
- 역할별 줄 수·메서드 수 예산 초과로 God object가 다시 커지는 회귀
- Storage → Domain/Application/UI/Bridge 역참조
- Catalog/Repository/Registry/Validator/Policy 이외 클래스의 `_DataService` 직접 접근
- Storage/DBManager/SaveCoordinator 이외 클래스의 `_DataStorageService` 직접 접근
- UI의 `_DataService` 직접 접근과 method별 `ClientOnly` 누락
- `.mlua`의 한국어 문구 리터럴, Locale/SystemText key 누락과 고아 key
- Application의 UoW 우회 저장
- UserDataSet·LocaleDataSet pair/UUID/key, UI·RPC·RUID의 기존 릴리스 계약 위반
- `master/` 재생성 결과와 커밋된 CSV의 불일치, `master/manifest.json` 미등록 파일·해시 불일치·`role` 미선언 (`MASTER_*`)
- 튜닝 후보 숫자가 `audit_baseline.json`의 `tuningNumberCandidatesExFixture` 기준선을 초과하는 회귀 (`TUNING_CANDIDATE_REGRESSION`)
- 등록되지 않은 서버 요청 폴링 타이머 (`POLLING_UNREGISTERED`)와 허용목록에만 남은 고아 행 (`POLLING_ALLOWLIST_STALE`)
- `Dispatch*` 헬퍼를 거치지 않고 `Authorize*`를 인라인 호출하는 서버 RPC가 `tools/msw/rpc_direct_auth_allowlist.csv`에
  등록되어 있지 않은 경우 (`RPC_DIRECT_AUTH_UNREGISTERED`), 허용목록에만 남은 고아 행
  (`RPC_DIRECT_AUTH_ALLOWLIST_STALE`), 사유가 빈 행 (`..._REASON_EMPTY`). 인라인 인증은 **금지가 아니라
  등록 대상**이다 — 실패 envelope이 헬퍼와 다른 실제 분기(버전 echo, `messageKey`, 인증 후 2단계 실패,
  애플리케이션 호출 없음)일 때만 허용하고, 그 사유를 행에 적는다. 헬퍼로 충분한 RPC가 복붙으로
  인라인 형태를 쓰는 것을 막는 것이 목적이다.

현재 역할 예산은 UI 900줄/80메서드, 일반 Bridge 925줄/90메서드, Application 750줄/45메서드,
Domain 600줄/35메서드, Policy 750줄/65메서드, Catalog 850줄/45메서드입니다. 호환 API 표면 때문에
메서드 수가 많은 `ManualExplorationLogic`, `AutoExplorationLogic`, `SkillCatalogLogic`만 이름이 명시된 좁은
예외를 가지며 줄 수 예산은 더 낮게 유지합니다. 새 예외를 추가해 감사를 피하기보다 책임을 leaf
Policy/Presenter/Domain으로 먼저 분리합니다.

### 8.1 로그 티어 배정 규칙

모든 `log` 호출 지점은 **셋 중 하나의 티어에 명시적으로 배정**됩니다. 배정하지 않은 채 들어온
로그는 "가드가 없는 것"이 아니라 **티어가 없는 것**이며, 다음 사람이 비용을 다시 추정해야 합니다.

| 티어 | 정의 | 가드 |
|---|---|---|
| `ALWAYS` | 릴리스 빌드에도 남아야 하는 것 — `log_error` / `log_warning`, 계약 위반 보고 | **가드하지 않습니다** |
| `HOTPATH` | `OnUpdate` 또는 타이머 콜백에서 **도달 가능**하거나, 틱·cue·유닛·노드 단위 루프 **안** | 가드 필수 |
| `DIAGNOSTIC` | 플레이어에게 보이는 이벤트당 1회 (노드 도착, 커맨드, 결산) | 가드를 붙여 티어를 소스에 드러냅니다 |

가드 관용구는 실행 측에 따라 갈립니다. `ShouldLogHotPath`는 client 전용이므로 **서버 로직은
`not Environment:IsPublishedPlay()`** 를 씁니다.

```lua
if not Environment:IsPublishedPlay() then log("DE-X " .. tostring(v)) end   -- 서버
if _ClientDisplaySettingsLogic:ShouldLogHotPath() then log(...) end          -- 클라이언트
```

**형태 규칙 3개.**

1. `if guard then log(...) end` 형태여야 합니다. `log(guard and (...) or "")`는 문자열 결합이 그대로
   실행되므로 무의미합니다.
2. 여러 줄에 걸친 로그는 **가드를 첫 줄에 열고 마지막 줄에서 닫습니다.** 줄 수가 늘지 않아
   티어 주석이 `CLASS_LINE_BUDGET`을 새로 넘기는 일이 없습니다.
3. **픽스처 로그는 대상이 아닙니다.** `*FixtureLogic` / `Fixture/` / `TestingFixtureRunnerLogic`의
   로그는 결과 보고이므로 분류에서 제외합니다.

티어는 손으로 판정하지 않고 실측합니다. 분류기가 `self:` / `_Class:` 엣지로 호출 그래프를 만들어
`OnUpdate`·타이머 콜백에서의 **전이적 도달성**을 계산하므로, 메서드 이름으로 추정하지 않습니다
(로그 **줄 수**를 호출 **빈도**로 오독한 과거 판정이 그 실패 사례입니다).

```text
node tools/msw/inventory/log_tier_inventory.cjs --summary
node tools/msw/inventory/log_tier_inventory.cjs --tier=HOTPATH --unguarded
node tools/msw/inventory/log_tier_inventory.cjs --write   # 산출물 갱신
```

산출물은 `tools/msw/fixtures/log_tier_inventory.json`이고, `audit_release.cjs`는 핫패스 티어의
무가드 결합 로그를 **경고** `UNGUARDED_HOT_PATH_LOG:<파일>:<줄>:<메서드>`로 계상합니다. 실패
승격은 커버리지 작업이 끝난 뒤입니다 — 지금 실패로 올리면 선재 부채가 신규 회귀를 가립니다.

### 8.2 마일스톤 이름 규약과 기록된 예외

마일스톤 이름(`M1`·`M2`·`Priority1`·`Priority2`)은 **프로덕션 이름 계약이 아닙니다.**
`audit_release.cjs`의 `MILESTONE_PREFIX_PATH`(파일명 접두어)와 `MILESTONE_PREFIX_REFERENCE`(문자열
리터럴·주석)가 `.mlua`·`.userdataset`·`.localedataset`·`RootDesk/MyDesk/Data`의 `.csv`·`tools/msw`의
스크립트를 검사하고, `tools/msw/` 경로는 `isToolSource`로 제외합니다. 게이트가 잡지 못하는 자리에
남은 마일스톤 이름은 **의도적 보존이든 누락이든 구분되지 않으므로 아래처럼 결정을 문서에 남깁니다.**

- **`class_roles.csv`의 `note` 열에 남은 `Priority2`(29행)는 존치합니다.** 이 열은 클래스의 **출처
  기록**이고 이름 계약이 아닙니다 — 벤더드 위젯 킷의 출처를 남긴 것과 같은 성격입니다. 이 파일은
  `tools/msw` 아래의 `.csv`이므로 게이트의 검사 대상 목록(`RootDesk/MyDesk/Data`의 `.csv` +
  `tools/msw`의 `.cjs`/`.js`/`.mjs`)에 애초에 들어가지 않고, 들어간다 해도 `isToolSource`로
  제외됩니다. **즉 통과는 "괜찮다는 판정"이 아니라 "검사하지 않는다"는 뜻이며, 판정은 이 줄입니다.**
  프로덕션 식별자·경로·데이터 값에서 마일스톤 이름을 지우는 규약은 그대로 유지합니다.
- **서버 RPC 이름은 개명 대상에서 제외합니다.** RPC 이름은 rate limit 키·정책 매핑·클라이언트 호출
  표면이 함께 쓰는 계약이므로 클래스 개명과 같은 커밋에서 바꾸지 않습니다. 실제 보존 사례와 근거는
  [`GDD_Appendices/03_API_List.md`](GDD_Appendices/03_API_List.md)가 소유합니다.

정적 감사 통과만으로 런타임 성공을 주장하지 않습니다. 최종 순서는 Maker Stop → Refresh Workspace → Build Error 0 확인 → Play → runtime Error 0 및 `ProjectReady` 확인입니다. 화면 진입은 `UIScreenStateLogic:Navigate()`로 실행하고 전환 완료·소유권 로그 뒤에 상태를 확인합니다. 화면 내부 조작은 실제 버튼 바인딩과 동등한 경로를 사용합니다. screenshot은 사용자가 요청한 경우에만 보조 근거로 남기며, 작은 텍스트·선택 상태의 판정 근거로 사용하지 않습니다. 완료 판정의 정본 절차는 [`Operations/Release_Runbook.md`](Operations/Release_Runbook.md)이고, 지표 실측값은 [`Architecture_Audit_Report.md`](Architecture_Audit_Report.md)가 소유합니다. 이 문서는 **규칙**만 규정하며 숫자를 이중으로 두지 않습니다.

## 9. 리팩터링 체크리스트

- 클래스가 한 문장으로 설명되는 한 책임만 가지는가?
- 하위 클래스·Catalog·Storage가 자신을 사용하는 상위 흐름을 참조하지 않는가?
- 같은 규칙이나 ID가 두 파일에 복제되지 않았는가?
- 운영자가 바꿀 값을 코드 수정 없이 CSV에서 찾을 수 있는가?
- Catalog 조회가 mutable 내부 table을 노출하지 않는가?
- 두 도메인 이상을 바꾸는 작업이 UoW 또는 saga 경계 안에 있는가?
- DTO가 Entity/Component/function 또는 미공개 seed를 포함하지 않는가?
- operation ID 재시도가 이중 지급·이중 차감을 만들지 않는가?
- 새 파일과 key의 소유자, FK, 교체 절차가 문서에 기록됐는가?
- `.mlua` 변경을 body-only/공개 표면으로 분류했고, 공개 표면 변경은 Maker가 `.codeblock`을 재등록한 뒤 실제 singleton/Component 호출까지 확인했는가?
- `.codeblock`을 직접 만들거나 편집하거나 삭제하지 않았는가?
- 필러 주석은 다른 이유로 연 파일에서만 실제 의도 설명으로 고쳤는가? 잔고를 없애기 위한 일괄 치환은 하지 않았는가?
- 정적 감사와 실제 Maker build/play 검증을 모두 통과했는가?

### 9.1 절대 하지 말 것

이 8개는 취향이 아니라 **이 프로젝트에서 실제로 사고가 난 항목**입니다. 원문 기록은
[`Archive/Architecture_Remaining_Work_Plan_20260728.md`](../Archive/Architecture_Remaining_Work_Plan_20260728.md) §0.4에 있습니다.

1. **`.mlua` 전체 재작성 금지.** 부분 문자열 치환 또는 지정 메서드 블록 삭제만 합니다. 애노테이션·개행
   규약을 건드릴 수 없는 편집 수단을 씁니다. 사고가 났으면 `git checkout HEAD -- <파일>`로 되돌린 뒤
   재작업합니다. 기억에 의존해 다시 타이핑하지 않습니다.
2. **`.codeblock` 생성·편집·삭제 금지.** 등록 문제는 Maker Stop → Refresh로만 해결합니다.
   단 `.mlua`와 **쌍으로 하는 `git mv`는 허용**합니다(내용 미편집 경로 이동은 `EntryKey`를 보존).
   `.mlua`만 옮기면 고아 `.codeblock`이 남아 더 나쁩니다.
3. **`.ui` / `.model` / `.map` JSON 직접 편집 금지.** UIBuilder / ModelBuilder / MapBuilder를 경유합니다.
   `.ui`는 grep도 하지 않습니다 — `UIBuilder.load/read`를 씁니다.
4. **`Global/` · `Environment/` 수정 금지** (읽기 전용).
5. **기준선을 올려서 게이트를 통과시키지 않습니다.** `tools/msw/audit_baseline.json`의 값이 늘어나는
   커밋은 거부 대상입니다. `classBudgetOverrides`에 새 예외를 추가하는 것도 같습니다.
   **2026-09-27 승인 개정:** UI 파일 전체 엔티티 수는 기능 규모에 따라 늘 수 있으므로 실패 한도가 아니라 `uiReviewPolicy`의 참고 지표다. `UI_STRUCTURE_CONTRACT`로 부모/UUID/컴포넌트 계층·선언된 가상 목록/템플릿·확인된 퇴역 표면을 검사한다. 화면 소유권·종료/재진입 정리·입력·성능은 별도 근거를 요구하며, 정적 PASS가 전체 UI 수용을 뜻하지 않는다. 숫자만 줄이는 기능 삭제·파일 분리·런타임 이동은 개선으로 인정하지 않는다. 저장/크레딧/RPC/입력 타입 등 다른 보호 한도는 그대로다.
6. **줄 수를 맞추려고 `any s` Support 클래스를 새로 만들지 않습니다.** self-injection 부채가 정확히
   그렇게 생겼습니다.
7. **성능 최적화로 결정론을 깨지 않습니다.** `DeterministicRandomLogic.LegacyCharacter*V1`, hash/mixer
   계수, 시드 소비 순서는 replay 계약입니다. 루프 불변 호이스팅은 부수효과 없는 조회에만 적용합니다.
8. **커밋 입도는 "Phase 이름"이 아니라 "위험 종류"로 판단합니다.** `1커밋 1클래스`는 **공개 표면
   변경**(rename / 시그니처 변경)에만 적용합니다. 폴더 이동의 격리 대상은 *게이트 규칙의 조용한
   무력화*입니다. 폴더 이동과 로직 변경을 같은 커밋에 넣지 않습니다 — 등록 실패와 로직 버그를
   구분할 수 없게 됩니다.

### 9.2 일괄 치환·대량 커밋 사고에서 얻은 규칙

`52b312e`(208파일 단일 커밋)가 `return false` → `return self:FailCatalog(...)`를 기계적으로 일괄
치환해 서버 부팅을 막았습니다. 원인 분석 원문은
[`Archive/Boot_Failure_Recovery_Plan_20260726.md`](../Archive/Boot_Failure_Recovery_Plan_20260726.md)입니다.

1. **`return false`를 일괄 치환하지 않습니다.** `false`는 최소 네 가지 의미로 쓰입니다 —
   검증 실패 / predicate의 부정 답 / 파서의 정상 반환값 / 실패 헬퍼 자신의 종료값. 진단 코드를 붙일
   대상은 첫 번째뿐입니다. 치환 후 각 지점의 의미를 하나씩 읽어 확인합니다.
2. **실패 헬퍼(`Fail*`)가 자기 자신을 부르는지 항상 확인합니다.** mLua는 이것을 컴파일 에러로 잡지
   않고, 증상이 스택 오버플로가 아니라 **20초 타임아웃**으로 나타나 원인이 가려집니다.
3. **선언되지 않은 이름을 인자로 넘겨도 컴파일이 통과합니다** (nil 전역으로 읽힘). `GetTable` 조회를
   호출부로 끌어올리는 리팩터에서는 끌어올린 조회의 개수와 인자의 개수를 셉니다.
4. **대량 단일 커밋은 디버깅 수단을 스스로 없앱니다.** `git bisect`가 무력해지고 revert가 불가능해집니다.
   커밋 입도 규칙은 리뷰 편의가 아니라 **사고 복구 수단**입니다.
5. **기준선에 목표치를 적지 않고 실측을 적습니다.** `*Max = 0`은 "0을 지킨다"가 아니라 "다음 커밋부터
   게이트가 red"라는 뜻입니다. 감소는 값을 내리는 커밋으로 증명합니다.
6. **Play를 켜지 않은 커밋은 완료가 아닙니다.** 이 사고의 치명 결함 3건은 모두 Play 첫 화면에서 즉시
   드러났고, 게이트 통과 + 빌드 에러 0으로는 하나도 잡히지 않았습니다.
7. **폴더 정리에 재귀 삭제를 쓰지 않습니다.** 이동을 되돌리며 `Combat/Domain`을 빈 폴더로 **가정하고**
   `Remove-Item -Recurse`를 실행해 기존 전투 도메인 8쌍이 삭제됐습니다(`.mlua` 457 → 449).
   되돌리기는 `git mv` 역방향 또는 `git checkout`만 씁니다. 폴더가 비었는지는 **가정하지 않고**
   `git ls-files <경로>`와 실제 목록으로 확인하고, 파일은 `git rm`으로 하나씩 지운 뒤 빈 디렉터리만
   비재귀 삭제로 정리합니다.
   **복구가 됐던 이유는 그 8쌍이 커밋되어 있었기 때문입니다.** 미커밋 신규 파일에 같은 실수를 하면
   복구 수단이 없습니다 — 그래서 **폴더 정리는 이동 대상이 전부 커밋된 상태에서만 시작합니다.**
8. **폴더를 지우면 그 경로를 든 게이트 스크립트가 즉시 깨집니다.** 스크립트가 경로를 `readdirSync`로
   직접 걷는 경우(`audit_priority2_adoption.cjs`) 결과는 위반이 아니라 `ENOENT` 예외입니다. 경로
   갱신은 삭제와 **같은 커밋**에 넣고, 사라진 스캔 범위를 어디로 옮겼는지 주석에 적습니다.

### 9.3 생애 종료 teardown과 세션 리셋을 섞지 않습니다

`OnBeginPlay`에서 등록한 것을 `OnEndPlay`에서 해제하는 규칙(부록 19 §7)은 **생애 종료에만**
적용됩니다. 화면 라우팅마다 호출되는 세션 리셋(`ResetSession` 등)이 `OnEndPlay`를 재사용하면
엔티티가 살아 있는 동안 이벤트 구독이 해제되어, 이후 입력이 조용히 무반응이 됩니다.

- 세션 리셋은 **일시 상태(선택·필터·스크롤·타이머)** 만 초기화합니다.
- `ButtonClickEvent` 등 `OnBeginPlay`에서 1회 등록한 핸들러는 세션 리셋에서 **해제하지 않습니다**.
- 두 경로가 같은 정리 코드를 공유해야 한다면 "일시 상태 정리"와 "구독 해제"를 별 메서드로 나누고
  `OnEndPlay`만 후자를 호출합니다.
- 회귀 확인은 정적 감사로 불가능합니다. Play에서 라우팅을 왕복한 뒤 핸들러 생존 수를 프로브합니다.

> 실제 사고: `ResetSession`이 `OnEndPlay`를 호출해 라우팅 1회로 14개 UI의 `ButtonClickEvent`가
> 전량 해제됐고, 빌드 에러 0 · 게이트 `ok=true` · 런타임 Error 0이었습니다.

### 9.4 `any` 파라미터를 구체 타입으로 바꿀 때

**`any` → 구체 타입 전환은 대체로 안전합니다.** 예외는 하나입니다.

| 파라미터 타입 | 판정 | 근거 |
|---|---|---|
| `UserDataSet` | ⛔ **선언 불가** | `LEA 4002` 재현 확인 (단일 통제 시험) |
| 유저 `@Component` (`PlayerResourceComponent` / `CharacterDataComponent`) | ✅ 가능 | 빌드 Error 델타 0 실측 (2026-07-29) |
| 네이티브 컴포넌트 (`TextGUIRendererComponent`) | ✅ 가능 | 동일 |

`UserDataSet`은 `@Misc` / `---@sealed` 타입이라 유저 메서드 파라미터로 선언할 수 없습니다.
**`UserDataSet` 표면만 쓰는 파라미터는 `any`가 정답**이며 self-injection 부채로 세지 않습니다.

**과거 기록을 만나면:** `Archive/Architecture_Remaining_Work_Plan_20260728.md` §24는
"W7 `any` 제거 → 실패, 빌드 에러 34건, 달성 불가"로 끝납니다. **그 문장만 읽고 포기하지
마십시오.** 같은 문서 **§24.1이 범위를 스스로 정정**했습니다 — 입증된 것은 `UserDataSet`
하나뿐이고, `LEA 1103` ×4(`ClaimManual:34`)는 **변경 전 HEAD에 이미 있던 무관한 에러**였습니다.
§24를 인용할 때는 반드시 §24.1까지 읽습니다.

**전환 시 필수 절차 — 빌드 Error 델타를 실측합니다.** 게이트는 Maker 빌드를 돌리지 않으므로
게이트 통과만으로는 판정할 수 없습니다:

```
git stash → maker_refresh_workspace → maker_logs(kind="build")로 HEAD 기준 Error 수 기록
git stash pop → maker_refresh_workspace → 재측정 → 두 수를 비교
```

2026-07-29 실측: HEAD 368로그 / **Error 0** vs 변경후 368로그 / **Error 0** (전량 `Info`).

**게이트가 세는 것과 안 세는 것:** `selfInjectionWrite`(limit 0)는
`countSelfInjectionWrites(text, onlyAnyTyped=true)`를 쓰므로 **`any` 타입 파라미터만** 셉니다.
따라서 `local x = xIn` rebind로 게이트를 실제로 회피할 수 있는 것은 `any` 타입뿐이고,
`table` 타입 rebind는 rebind 유무와 무관하게 판정값이 0입니다. "table 타입 N건이 회피 중"은
**오판입니다**(2026-07-29 세션에서 실제로 저지른 오판). 수치를 주장하기 전에 자작 정규식이
아니라 게이트 자체 파서(`tools/msw/lib/audit_mlua_extract.cjs`의 `collectMethodBlocks` /
`parseParams` / `stripMluaForScan`)로 재검증합니다.

**호출 사슬 전체를 함께 통일합니다.** 중간 한 곳만 바꾸면 타입 불일치가 생깁니다. 예:
`characters`는 `SettlementLogic:ApplyCurrentStage` → `SupportApplyCurrentStage` →
`SupportGrantExperience` / `SupportApplyInjuries` / `HasBlockedSkillChoice`로 전파되므로
사슬 전체를 `CharacterDataComponent`로 맞춥니다. 호출부에 `---@type` 캐스트가 필요할 수 있습니다.

**`selfInjectionWriteRaw` 증가는 성공 신호입니다.** 판정값(`selfInjectionWrite`, limit 0)이
유지되면서 원시 지표가 오르면 숨어 있던 쓰기가 드러난 것이므로 되돌리지 않습니다
(2026-07-29: 702 → 707).


본부 배경 복귀: 스카우트·우편함·임무·이벤트·설정·원정대 프로필과 정비하기(대원 상세·외형 포함)·창고·상점은 `UIScreenStateLogic.OpenExclusive`의 keepHome 목록에 속하고, `IsMediumScreen`이 참인 모든 M 창도 같은 조건에 든다. 본부에서 열면 본부 루트를 켠 채 입력만 막는다. 닫기는 OPEN_PRODUCT_HOME에서 RestoreProductHomeUnderlay를 우선 호출한다. `UITransitionLogic.RequestPopup`은 `RESTORE_L_HISTORY`의 대기 방문이 `PRODUCT_HOME:HOME`일 때도 `deferHomeReturn`을 적용한다. 본부 루트의 Enable·투명도·배율을 건드리지 않고 전면 창만 숨긴 뒤 본부 입력을 복구한다. State가 입력 소유권을 복원한 뒤 Coordinator가 HeadquartersUILogic.Open("HOME")으로 새 조회 방문을 시작한다. 전면 창은 CROSS_FADING의 퇴장 알파가 0이 될 때까지 활성 상태·입력 잠금을 유지한다. 그 뒤 전환 모듈이 RouteImmediate를 실행하여 세션 정리와 본부 복귀를 완료하므로, 종료 콜백의 비활성화 후 루트를 다시 켜는 과정이 없다.

M 창 underlay: keepHome에 해당하지 않는 M 창도 직전 MODAL 화면을 막 아래에 남긴다. `OpenExclusive`가 `ResolveModalUnderlayPath`로 그 루트를 `ModalUnderlayRoot`/`ModalUnderlayPath`에 기록하고, 루트를 켠 채 `CanvasGroup.Interactable`만 끈다. 그 뒤 `RaiseModalAbove`가 M 그룹을 실제 sibling 순서에서 underlay 위로 올린다. M→M 이동과 같은 M 재진입은 기존 underlay를 이어받는다. 팝업 루트(S) 위에서 연 경우 `ManualRewardUnderlay`가 있으면 수동 탐험 맵을 넘겨받는다. BASE 화면과 본부(본부는 `ProductHomeUnderlay`)는 제외한다. `UITransitionLogic.RequestPopup`은 outgoing이 underlay이면 퇴장 페이드하지 않는다(`fade.keepHome`). 닫기 경로가 underlay 루트로 돌아가면 incoming을 캡처·투명화하지 않고, `OpenExclusive`도 `PrepareScreenEnter`와 끄고 다시 켜기를 생략한다(`HideModalRootsExcept`). `ReleaseCrossFade`는 underlay를 owner처럼 보이게 유지하되 입력만 잠근다. `HideModalRoots`·`RestoreProductHomeUnderlay`는 `ReleaseModalUnderlay`로 입력 상태를 되돌린다. `LogOwnershipInvariant`는 켜진 underlay를 기대 모달 수에 더한다. 정비하기와 대원 상세(`MEMBER_DETAIL`)는 같은 루트(`/ui/ExpeditionMaintenanceUI/ScreenRoot`)를 쓰므로, 둘 사이를 오갈 때(`sameRoot`)도 그 루트를 끄지 않고 `PrepareScreenEnter`를 생략한다. 예전에는 루트를 껐다 켜면서 입장 연출의 알파 0이 `FinishImmediate`까지 남았다. 그 사이 한 프레임이라도 지나면 본부가 비쳤고, 게임 시작 후 첫 열기에서는 `DetailDim`이 내용 패널 위에 남았다(2026-10-16).

L↔L 교차 페이드의 가림 유지: 본부를 남겨 둔 채 두 전면 창이 서로 바뀌면(예: 외형 변경 → 대원 상세, keepHome이 아닌 CROSS_FADE) 예전에는 나가는 창과 들어오는 창이 동시에 반투명해져 그 사이로 본부가 비쳤다. `UITransitionLogic.PreparePopup`은 `fade.outgoingPath`를 기록하고, 들어오는 창을 알파 0으로 만든 뒤 `ResolveLowerFadeSide`로 둘 중 아래에 그려지는 쪽(`/ui/<그룹>` 형제 순서, 같은 그룹이면 루트 순서)을 `fade.holdSide`로 정한다. `TickPopup`은 그 쪽을 불투명하게 유지하고 위쪽 창만 페이드한다(아래가 들어오는 창이면 처음부터 원래 알파, 아래가 나가는 창이면 퇴장 페이드를 생략). 판정할 수 없으면 `""`로 기존 동작을 유지하고, `LAYOUT_BEFORE_FADE` 로그에 `hold=`를 남긴다(2026-10-16).


스카우트 조회 성능: RequestGetLifecycle의 scoutOnly 요청은 기존 인증·작업 완료 갱신 경로를 유지하고 BuildScoutJson으로 lifecycle·facilityRules와 스카우트 티켓 2종 및 시설 강화 재료 잔액(`low_ore`, `high_ore`, `rare_resource`)을 반환한다. 시설 강화 메소 비용은 스냅샷의 `gold`와 비교한다. 전체 로스터·인벤토리·정적 콘텐츠를 조회 응답에 포함하지 않는다. UI는 scoutOnly 응답에서 영입 슬롯·확률·성장 선호·업그레이드 비용과 잔액을 갱신하며, 치료소 ALL 전환은 대원 기본 정보를 포함한 시설 조회를 다시 요청하고 뒤늦은 scoutOnly 응답을 무시한다. 보상 수령 등 변경 응답은 기존 전체 스냅샷 계약을 유지한다. 신규 스카우트 수령은 PendingJobSupportLogic → PlayerInventoryComponent.GrantRecruitWeapon → PlayerInventorySupportLogic.BuildRecruitWeaponGrant에서 기본 힘·지능으로 Lv1 검/스태프를 선택하고 공통 Lv1 방어구와 함께 지급·자동 장착하며, 기존 ClaimLifecycleJob 트랜잭션이 Characters·Inventory·PendingJobs를 함께 저장한다. 두 칸 부족이나 장비 지급 실패 시 합류가 확정되지 않도록 SCOUT 작업 복사본을 사용한다. 최초 생성의 BuildStarterEquipment도 ResolveCreationEquipment로 같은 무기·방어구 규칙을 사용하며, 역할별 시작 장신구를 유지한다. 기존 지급 영수증 키를 보존하고 추가 DB 조회·저장 호출은 만들지 않는다.


탐험 진입: HOME의 `탐험하기`는 `HeadquartersExplorationEntryLogic.BeginEntry`가 DISPATCH_OVERVIEW를 한 번 조회한다. 슬롯에 남은 세션 탐험이 있으면 자동으로 정리(대기 replay ACK / 완료 claim / 수동 `ABANDON_RUN` / 자동 ACK 또는 CANCEL)한 뒤 던전 선택을 열고, 없으면 곧바로 `OPEN_DUNGEON_EXPEDITION`으로 이동한다. 이어하기 팝업(`ExplorationEntryUI`)과 `진행중` 배지·`ResumeCard`는 제거되었다. Stage3 ACTIVE 판은 접속 종료/새 Entity에서 runtime을 복구하지 않고 로그인 hook이 작은 헤더와 참가 제한을 0보상·미환불로 정리한다. 정리 표식 `explorationClosure=DISCONNECT_ABANDON`은 private 진행을 노출하지 않고 미확인 종료 건만 안내한다. 확인 버튼은 `RequestAcknowledgeExplorationClosure` → `ExplorationClosureNoticeApplicationLogic`(판정·읽기 전용 DTO: `ExplorationClosureNoticePolicyLogic`) → 기존 UoW로 해당 수동·자동 종료 기록의 `acknowledged=true`를 저장하고, 성공 응답 후 던전 선택으로 연결한다. 같은 종료 건은 재접속·Maker 재실행 후에도 다시 안내하지 않는다. 자동 종료는 `noticeId`, 구형 자동 기록은 `dataVersion`, 수동 종료는 `runId`로 확인 대상을 묶어 늦은 응답이 새 종료 건을 지우지 못하게 한다. 기존 스키마·종료 기록·작업·정산 영수증은 유지하며 확인 필드가 없는 구형 기록은 미확인으로 읽는다. 저장 실패·시간 초과에는 미확인 상태로 남아 재시도한다. durable settlement draft/완료 결과는 이어하기가 아니라 정산 복구 대상으로 남는다. 시작 시 대기 전투를 자동으로 다시 열지 않으며 시작 라벨은 `탐험 계속하기`로 표시하지 않는다. legacy 취소는 기존 정리를 유지하고 Stage3 Ephemeral 취소는 전체 세션 본문이 없으므로 작은 헤더/runtime만 정리한다.

ExpeditionDispatchUILogic.SelectEntryStep는 기본 정규 소대를 내부 선택하며, 비어 있는 슬롯은 DUNGEON으로 진입한다. 별도 SQUADS 화면은 거치지 않는다. Back은 UIScreenDismissLogic을 통해 공통 방문 스택을 사용한다. 새 탐험은 던전 선택에서 한 번 뒤로가면 직전 HOME으로 돌아간다. MEMBERS에서 뒤로가면 방문 당시 던전·등급·페이지·자동 탐험 선택을 복원한다. 다른 L 패널을 거쳐 돌아올 때도 같은 기록을 사용한다. AutomaticExploration은 새 진입 시 false이며 던전 단계 체크박스가 소유한다. SetSquad 성공 후 수동은 StartManual, 자동은 StartAuto로 연결하고 MODE 엔티티·바인딩은 제거한다.

던전 목록: ExpeditionDispatchLifecycleSupportLogic.SupportSelectGrade는 Dungeon1Button~Dungeon5Button에 등급별 던전 5개를 한 페이지로 투영한다. 5개 버튼 모두 선택 콜백과 단일 선택 강조를 공유한다. 단일 페이지일 때 등급 버튼의 페이지 번호는 생략하며, UI 재생성 시 patch_dispatch_five_dungeons.cjs가 5줄 배치와 추가 버튼을 복원한다.

복귀 화면의 탐험 종료는 ManualCommand 응답의 currentVersion으로 ClaimResult를 요청하고, 종료·정산 뒤에는 서버 상태를 새로 조회한다. LocalizedUIBindingData는 `uiPath,localeKey,textMode,textField`를 기록한다. STATIC은 네이티브 키 저작 색인이고 DYNAMIC만 실행 시 초기값을 설정한다. `generate_localized_ui_bindings.cjs --publish`는 UIBuilder로 네이티브 속성을 적용하고 연결 표·manifest 최소 행 수를 함께 갱신한다.

자동 정산의 SupportFinalizeAutoSettleJob은 리플레이·리포트의 선택적 빈 분기를 CopyJsonSafe로 정규화한 후 PendingJobs에 인코딩한다. 대원 선택의 RefreshMemberSelectionState(false)는 스크롤 셀 초기화와 아바타 재적용 없이 선택 상태를 반영한다.

공용 목록 모션은 `_UIMotionLogic:Cascade(parent, options)`를 사용한다. `riseHeightRatio`를 양수로 지정하면 각 자식의 RectSize.y와 UIScale.y로 계산한 높이에 비례해 아래에서 올라온다. 예: `{ riseHeightRatio = 1 / 4 }`. 창고 목록은 이동 0.32초, `alphaDurationSeconds = 0.2`, 간격 0.035초를 사용한다. 탐험 대원 목록은 추가 Cascade 없이 최종 셀 배치로 표시한다. 창고 장비·아이템 목록은 시작 지연 상한을 지정하지 않고 `columns = GridView.FixedCount`, `rowStaggerSeconds = 0.035`를 전달한다. 시작 지연은 0부터 센 (행+열)×0.035초로 계산해 왼쪽 위에서 오른쪽 아래로 대각선 물결을 만든다. 8열×5행 40개 기준 마지막 시작은 0.385초, 이동 완료는 0.705초다. 페이드 시간이 생략되면 기존처럼 이동과 같은 시간을 쓰며, 지정 시 0초 초과·전체 지속 시간 이하로 검증한다. 시작 지연 상한은 목록의 각 카드에 적용한다. 지연·시간·페이드 옵션과 함께 재사용할 수 있으며, 셀의 CanvasGroupComponent가 투명도를 담당한다. 채널 추가도 UIMotionPresetCatalogLogic의 overrides 검증을 거친다.

가상 그리드는 Cascade의 `options.targets`에 표시 인덱스 순으로 정렬한 Entity 배열을 전달할 수 있다. 창고는 GrowthVisibleByIndex의 각 셀에서 MotionContent 자식을 모아 이 배열을 만들고, 렌더 완료 후 한 번 재생한다. GridView는 바깥 셀의 배치를 소유하고, MotionContent의 프레임·수량·아이콘·장비 레벨 배지가 함께 이동·페이드인한다. 창고의 분류·탭 이동과 닫기는 `ExpeditionMaintenanceGridPresenterLogic:SupportResetStorageMotion()`으로 진행 중 모션과 예약 타이머를 취소하고 즉시 처리한다. 탐험 대원 목록도 이탈 시 즉시 숨기며, 두 목록 모두 페이드아웃은 사용하지 않는다.

화면별 읽기 경계: GameRequestBridgeSessionLogic.RequestScreenData는 인증 후 GetResourceHud/GetEngravingData/GetDispatchData로 응답한다. 클라이언트 RequestCachedDispatch는 DISPATCH_OVERVIEW와 DISPATCH_MEMBERS를 분리해 요청 시작 기준 5초 동안 재사용하고, 같은 범위의 진행 중 요청에 합류한 방문에는 각자 요청 ID로 응답을 전달한다. 캐시 기한이 지나도 이미 합류한 요청의 응답 전달은 유지한다. 도메인 stamp 변경·캐릭터 메타 무효화·세션 종료로 캐시를 폐기하며, 변경 관측 이전에 시작된 응답은 다시 캐시하지 않는다. 부분 응답은 전체 Load 캐시에 저장하지 않고, GetDispatchData는 레거시 정적 스냅샷 병합도 건너뛴다. PlayerClientSnapshotProjectorLogic의 BuildScreenDataJson·BuildFacilityJson·BuildDispatchDataJson이 필요한 도메인만 투영한다. 일반 Load 계약과 변경 명령의 권위·버전 검증은 유지한다.

계정 외형 프리셋: CharacterMetaApplicationLogic.HandleSaveAppearancePreset는 인증·직렬화된 Character Bridge에서 서버 미리보기를 검증하고 AppearancePresetDomainLogic.Store로 Resources의 3슬롯을 갱신한다. UoW의 deferKeys={Resources}로 dirty만 표시하며 기존 주기·퇴장 저장이 보존한다. 조회·불러오기는 기존 캐릭터 스냅샷 캐시를 사용한다. AppearanceCodeLogic.DecodeSelection/IsSelectionValid는 구 11필드와 확장 16필드(기존 필드 뒤에 피부·눈 장식·얼굴 장식·귀걸이·귀 인덱스), 선택적 슬롯·revision 2필드 계약을 함께 수용한다. 프리셋 참조는 계정 저장 슬롯에서만 seed를 가져오며, 구 11필드 슬롯은 보존 RUID를 복원한다. 확장 슬롯의 피부·장식·귀도 계속 편집할 수 있다. GetEditableAppearance는 구 RUID 외형을 조회 DTO에서만 인덱스로 확장하며 원본 저장 외형을 바꾸지 않는다. 헤어·눈동자 색 페이지는 현재 스타일의 공식 variantGroupId와 선택 인덱스를 캐시 키에 포함한다. 오래된 덮어쓰기와 슬롯 참조는 PRESET_CHANGED로 거부한다. AppearancePresetPolicyLogic.IsSameLook는 장비 무기·seed·비활성 선택 메타데이터를 제외한 코스메틱 RUID와 날개 ID를 비교한다. 클라이언트는 준비된 미리보기와 저장 외형이 같으면 유료 버튼을 막고, 서버도 영수증 재확인 이후 같은 외형의 새 요청을 APPEARANCE_UNCHANGED로 거부해 차감하지 않는다. 프리셋 저장 응답은 resourceDataVersion을 포함하며 클라이언트 appearancePresetsVersion으로 슬롯 목록의 최신성을 별도 추적한다. 이 클라이언트 필드는 DB에 저장하지 않고 지갑 version을 대신하지 않는다. 자신의 소스 슬롯 덮어쓰기도 변경 후 미리보기를 재검증한다.

외형 확정의 비동기 경계: CharacterAppearanceSelectionSupportLogic은 InvalidatePreview로 새 요청·초기화·화면 이탈 시 적용 serial과 이전 로딩을 무효화한다. PreviewRequest는 대원·선택 코드·날개·요청 ID를 보존하고 CanApply는 현재 선택과 완료된 변경 후 미리보기의 일치를 확인한다. PendingApply는 구매/적용 단계의 외형과 거래 ID를 고정하며 화면 이탈에도 응답이 올 때까지 유지한다. 유료 요청의 표시 소유권은 2초 비차단·10초 종료를 따르고, 미확정 거래는 원 ID·선택 문자열을 보존한 채 메타데이터로 확인한다. 동일 유료 명령을 다시 전송하거나 새 GUID를 생성하지 않는다. operationApplied=true로 완료가 확인되면 새 Snapshot 읽기만 요청한다. CharacterMetaLogic.DispatchAppearanceResult와 인증 실패 응답은 Customize/PreviewAppearance의 성공·실패에 requestId를 포함한다. PurchaseShop의 clientActionId가 일치할 때만 고정 외형 적용으로 넘어가며, 종료된 화면에서는 변경권만 보유한다. 거래 완료의 중복 차감 방지는 기존 서버 UoW·지갑 영수증이 담당한다. VisitSerial은 UI 방문만 구분하며 플랫폼 계정 세션이나 소유권을 재구현하지 않는다. 이전 방문의 구매·적용 응답은 영수증 대기만 종결하고, 같은 대원을 다시 열어도 자동 적용·선택 초기화·뒤로가기를 하지 않는다. 대기 해제는 현재 화면의 입력 상태를 다시 계산한다. Snapshot도 requestId를 왕복하며 현재 SnapshotRequestId만 로딩을 종결한다. 대원 정보 조회 실패·10초 무응답은 표시 대기를 끝내고 이전 대원의 편집을 잠근 채 대원 정보 재조회 버튼을 제공한다. 프리셋 저장·확인 중 CanApply를 막고, 소스 슬롯 revision 변경 시 진행 중인 미리보기를 새 revision으로 재검증한다. APPEARANCE의 LOCALE_CHANGED는 RenderActionLabels만 호출하여 선택 코드·적용 외형·미리보기 준비 상태를 유지한다. 캐릭터 조회 DTO는 resourceDataVersion을 투영한다. ApplyWalletProjection은 구매 응답의 currentVersion 및 외형 응답의 resourceDataVersion으로 이전 지갑 표시를 갱신하며 더 최신 DTO의 수량을 되돌리지 않는다. 이탈한 방문의 구매도 변경권 보유 표시를 갱신하지만 자동 적용하지 않는다. DeferredPreview는 거래 대기 중 복원된 방문의 편집을 보관하고, 영수증 대기 종결 후 같은 방문·대원·선택일 때만 미리보기를 요청한다. 새 선택·초기화·이탈은 이 대기도 버린다. HasUnsavedSelection은 준비 상태와 별개로 저장 인덱스·의상 모드·날개·프리셋 참조를 비교하여 프리셋 교체 확인을 결정한다. HandleCustomizeParts는 operationApplied로 변경·영수증 완료와 후속 조회의 성공을 구분한다. 저장이 끝난 뒤 BuildSnapshot만 실패하면 기존 거래를 완료 실패로 잊지 않고 같은 ID로 재확인한다. 이후 일시적 실패도 이미 확인된 완료 상태를 덮어쓰지 않으며 새 차감을 생성하지 않는다. IsRetryablePaidFailure은 SAVE_FAILED·ATOMIC_COMMIT_UNCERTAIN·WRITE_UNCONFIRMED·REQUEST_EXCEPTION·PERSISTENCE_DOMAIN_UNAVAILABLE 응답에 구매/적용 거래를 보존하고 MarkPaidRetry로 원 ID의 메타데이터 확인을 예약한다. 재시도의 거절은 앞선 요청의 미완료를 증명하지 않는다. HandleCustomizeParts는 UoW Begin으로 저장 중 상태를 제외한 뒤 캐릭터 메타 또는 appearance: 지갑 영수증을 먼저 확인하고, 완료된 거래는 이후 대원 제거·탐험 잠금·프리셋 변경과 무관하게 재차 변경·차감 없이 응답한다. CharacterDetailUILogic.ApplyCharacterMetaResult도 resourceDataVersion을 비교하여 늦은 대원 조회가 최신 변경권·차원 결정 표시를 덮어쓰지 않도록 한다. AppearanceCharacterId는 외형 방문의 대상 대원 ID를 고정한다. 조회에서 대상이 사라져도 목록 인덱스로 다른 대원을 대신 선택하지 않으며, 방문 기록도 대상이 다르거나 없으면 편집 복원을 생략한다. 완료가 확인된 거래의 재확인은 유료 명령 대신 Snapshot 읽기로 진행한다. HasDeferredSelection이 같은 방문·대원·선택을 확인한 복원 초안은 이 조회로 초기화하지 않고, ReceiveApplySnapshot이 대기를 해제한 뒤 미리보기를 이어 간다. AcceptMetaRequest는 오래된 characterDataVersion의 Snapshot이 요청 대기를 소비하지 못하게 하므로 시간 초과·재조회 경로를 유지한다. 현재 모습 비교로 숨겨진 복원 초안도 HasUnsavedSelection과 VisitSerial로 보존하며 IsCurrentPreview 콜백이 활성인 경우 저장 외형만 다시 표시한다. 원래 확정한 방문의 일반 완료는 저장된 선택으로 초기화한다. AppearanceAdapter는 wingCosmeticId를 기록하고 새 보유 목록에서 ID로 위치를 다시 찾는다. ID가 사라졌으면 NONE으로 복원하며 ID가 없는 기존 방문 기록만 과거 인덱스를 사용한다. MaintenanceAppearanceLayoutLogic.ReceivePreset는 최신 슬롯 목록에서 현재 소스의 revision·존재·available을 검사한다. 자신의 슬롯 저장 성공은 기존 revision 갱신·미리보기 재검증을 유지하고, 충돌 응답이나 다른 슬롯 저장 응답에서 소스가 무효해졌으면 InvalidatePreview로 준비 상태와 오래된 로딩을 취소하여 구매·적용을 차단한다. 현재 소스 슬롯 덮어쓰기의 응답 시간 초과도 이전 미리보기를 무효화하고 다시 서버 검증을 받게 한다. 편집 인덱스는 유지하며 슬롯 재불러오기·초기화로 복구한다.

외형의 표시 시점 로딩: AvatarAppearanceUILogic.ApplyVisible은 부모의 EnabledInHierarchy를 확인하고 셀별 외형 서명과 요청 객체로 중복 및 재활용 응답을 차단한다. 0.01초 표시 요청 큐를 FlushVisibleQueue로 묶어 공통 RUID를 한 번만 사전 로딩하며, 큐 처리 전에 숨겨진 카드는 요청 원장에서 제거해 재진입을 허용한다. 화면 전환 ResetSession은 요청 원장을 초기화하며 성공한 RUID 캐시와 실제 적용 외형은 유지한다. PreloadAppearancesDetailed는 진행 중 RUID별 대기자를 공유하고 이전 화면 콜백만 무효화한다. IsApplied는 캐시의 엔티티 참조와 실제 CostumeManager 필드를 함께 검사하며, 재사용 시 해당 셀의 이전 요청도 취소한다. 월드 종료는 리소스·엔티티 캐시를 모두 해제한다. HeadquartersLifecycleSupportLogic은 HOME에서 0.35초 뒤 탐험 개요와 기본 배경, 정비 선택 대원·첫 4명·현재 소대 3명의 중복 제거 외형(최대 8명)만 준비한다. 전체 roster preload 게이트는 사용하지 않으며 멤버 후보 데이터·숨은 탭·목록 밖 카드는 필요할 때 준비한다. 정비는 동일 스냅샷/선택의 DTO·로스터·캐릭터 화면을 재사용하고 언어 변경 시 이를 무효화한다.


## 2026-09-08 구조 개선 계약

- 13개 저장 Component는 `RestorePayload`·`ReplaceData`·`CreateWorkingCopy`를 제공한다. `GetData()`는 공유 읽기 캐시를 반환하고, `CreateWorkingCopy()`는 저장 JSON에서 분리된 명령 사본을 만든다. 모든 호출자가 사본 경로로 전환된 것은 아니다. 현재 `ObjectiveProgressLogic.ApplyClaim`은 UoW 시작 전 공유 캐시에 주기 초기화·milestone 계산을 적용하므로 거절 뒤 캐시와 `PayloadJson`이 다를 수 있다. 이 계산은 저장된 facts·진행 rows·core와 현재 주기로 재구성하며, 실제 수령 상태·보상은 UoW 안에서 `Store`와 Commit으로 확정한다. `RestorePayload`는 JSON이 이전과 같아도 `CachedJson`·`CachedData`를 모두 무효화한다. Hydrate의 migration과 실패 rollback은 서로 다른 경계다.
- `PlayerGeneralMailComponent.NormalizeData`는 조회 캐시와 새 명령 사본에 같은 우편 호환 규칙을 적용한다. 배열 우편은 `mailId` 맵으로, 누락된 배송·수령 원장은 버전 맵으로, 구 MSW epoch 밀리초는 Unix 밀리초로 정규화한다. 조회·배송 한도·읽음·단일/일괄 수령이 같은 만료 기준과 우편 ID를 사용하며, 사본 생성은 저장 원문을 바꾸거나 읽기 캐시를 공유하지 않는다. 실패 rollback은 정규화 전 원문까지 그대로 복원한다.
- `GeneralMailLogic.CompactData`는 활성 우편과 welcome/global campaign 배송 증거를 보존한다. 수령·만료·철회된 화면 이력은 30일·최대 32건을 유지하며, GeneralMail 경고 바이트 한도를 넘으면 가장 오래된 terminal 본문부터 제거한다. 신규 템플릿·운영 보상 우편은 이 한도를 넘기면 저장 전에 `MAILBOX_STORAGE_LIMIT`로 거절한다. 이 정책은 우편 도메인 전체 리셋이 아니며 `PersistenceDomainData.lifecyclePolicy=REVIEW`를 바꾸지 않는다.
- `PersonalMailDeliveryLogic.Ingest`는 우편·배송 영수증의 로컬 저장 성공 후 전역 배송 큐를 ACK한다. 로컬 personal/frozen 배송 영수증은 공유 큐의 pending 목록에서 빠진 것이 확인된 뒤에만 정리한다. ACK가 유실된 배송은 로컬 영수증을 유지해 재지급을 막는다. `GeneralMailLogic.DeliverTemplate`는 기존 배송 영수증을 템플릿 조회·활성 검사보다 먼저 확인하므로, ACK 실패 뒤 템플릿이 비활성화·제거되거나 카탈로그 조회가 실패해도 이미 저장된 배송은 재생성 없이 ACK를 완료한다. `Queue`는 새 개인 우편을 전역 큐에 기록하기 전에 현재 템플릿 존재 여부와 활성 상태를 확인한다. 이미 큐에 들어간 배송은 이후 템플릿이 비활성화되어도 ACK·재시도 계약을 위해 유지한다. 신규 배송은 기존 템플릿 검증·우편함 한도·저장 바이트 한도를 적용하고 `GENERAL_MAIL_ENABLED` 게이트는 모든 호출에 유지한다.
- 시작 스탯(2026-10-19 병합 확정): `CharacterTemplateData`와 `STARTER_BASE_ABILITY`는 기존 합계 42 프리셋을 유지한다. 신규 계정도 같은 배분을 사용하며 기존 대원의 스탯·어빌·성장분을 다시 계산하는 로그인 이관은 없다.
- 시작 대원 외형(2026-10-19): 저장 도메인이 전부 없는 신규 계정의 `AccountInitializationLogic.BuildFirstLoginPayloads` → `CharacterDataSupportLogic.BuildStarterRoster`에서만 `StarterAppearanceData` 고정 외형과 `starterCostumeId` 표식을 만든다. 표식은 보존만 하며 `AvatarEquipmentAppearanceLogic`은 시작 대원도 장착 무기만 그린다(2026-10-20). `AccountMigrationLogic`은 기존 계정의 코디·스탯·보유 대원을 변경하지 않으며, 시작 ID가 없더라도 재지급하지 않는다. 이미 저장된 선택 필드도 제거하지 않는다. 기존 계정의 외형 변경권 지원은 별도 운영 지급이며 자동 우편 발송을 추가하지 않는다.

- DBManager는 로드·검증·저장 순서를 조정한다. 최초 계정/확장 payload 생성은 `AccountInitializationLogic`, 구버전 변환은 `AccountMigrationLogic`, 로그인 fact·우편 후처리는 각 Application이 `AccountLoginHookRegistryLogic:RegisterOrdered()`로 등록한다. 필수 훅은 `LOGIN_FACT`·`MAILBOX_MAINTENANCE`·`GLOBAL_MAIL`·`PERSONAL_MAIL`이다. `GeneralMailLogic.OnAccountLogin`은 우편함 정리만 수행하며 테스트용 `WELCOME_MAIL` 템플릿과 로그인 지원 우편 자동 발송은 제거했다. 기존에 저장된 우편·배송 영수증은 유지한다. Registry는 필수 등록을 확인하고 priority·ID 순서로 실행한다. `RunLogin(owner, canContinue)`는 실행 시작 전과 각 훅 완료 뒤에 호출자가 전달한 계속 실행 조건을 확인하며, Registry가 저장 Component나 개별 Application을 직접 참조하지 않는다.
- `GlobalMailCampaignLogic.DeliverActiveCampaigns`는 로그인 시 `LoadCampaignState`의 성공·최신 여부를 확인한 뒤 배송·철회를 반영한다. 공유 조회 실패·잘못된 스키마·`stale` 대체값은 개인 우편 원문을 유지하고 캠페인 정산만 보류하며, 후속 독립 훅과 `RequestReady`를 막지 않는다. 캠페인 수령과 일괄 수령은 기존 fresh registry 검증을 반드시 통과해야 하므로 철회된 보상을 지급하지 않는다. 일시 native 오류만 기존 우편 주기에서 재확인하고1000005는 최소60초 간격을 유지한다. 결정적인 공유 문서 손상은 별도 계정 폴링 대신 기존 서버 주기 검증에서 정상 상태가 확인된 뒤 재개한다. RECHECK OFF는 장애 복구 신규 시작을 멈추며 미수령/철회/지급 기록은 남긴다. 실제 NotFound와 GENERAL_MAIL_ENABLED OFF의 기존 의미는 유지한다. 접속 중 복구는 기존 account operation 안에서 미수령 철회를 저장하고, 확인 전 실패는 성공으로 발표하지 않는다. 기수령 보상은 회수하지 않는다. `MAIL.LOGIN.REGISTRY` 알림은 공유우편 확인 실패로 표시하고 계정 로그인 실패와 구분한다.
- `GlobalMailCampaignLogic.Register`는 기존 campaignId의 멱등 응답을 템플릿 조회보다 먼저 보존한다. 새 캠페인은 현재 활성 템플릿의 ID·제목·본문·보낸 이·첨부 JSON·보관 기간을 `templateSnapshot(schemaVersion=1)`에 고정하여 기존 v1 캠페인 행과 함께 CAS한다. CAS 재시도에서도 최초 사본을 유지한다. `GeneralMailLogic.TryDeliverTemplateSnapshot`은 이 사본으로 배송하므로 이후 템플릿 수정·비활성화·제거가 수신 내용을 바꾸지 않는다. 운영 목록의 기존 발송 상세도 같은 사본을 표시한다. 사본이 없는 기존 캠페인·개인 템플릿 우편은 종전 카탈로그 경로를 유지하며, 당시 발송 내용을 추정해 소급 변환하지 않는다.
- `MAIL_CAMPAIGNS_MAX=64`는 회수되지 않은 활성 캠페인만 센다. 회수된 행·ID·사본·추가 필드는 남겨 재등록 멱등성과 미수령 우편 회수를 보존한다. 저장 바이트 한도는 유지하며 초과 시 `PAYLOAD_TOO_LARGE`로 원문을 보존하고 거절한다. `ReconcileCampaigns`의 철회 판정은 우편 수 M·캠페인 수 C에 대해 O(M+C)다. 기존 배송 순서, `mail.mailId` 기준의 레거시 맵 호환, 기수령 보상과 다른 개인 우편, 영수증/이력 보관 규칙은 유지한다. 신규 가입자 포함 수신 범위와 개별 배송 시점 기준 보관 기간도 유지한다.
- 전역 우편 사본·활성 한도 검증(2026-10-13): 신규 회귀 12건과 기존 우편·저장·운영 폼 검사 총 166회 실행이 통과했다. 출시 v1 형식의 대표 입력은 `tools/msw/fixtures/global_mail_campaign_v1.json`이며 저장 후 재로드·진행 중 배송·기존 영수증을 검사한다. 수정 전 실제 reader/Register/Revoke 코드로 신형 문서를 다시 읽고 CAS한 뒤 신형 reader로 재로드하여 사본·구형 행·미지 필드 보존을 확인했다. Maker map01의 13:48:22 `GLOBAL_MAIL_SNAPSHOT_NATIVE_DELIVERY_PASS/POLICY_PASS/DONE`은 계정과 분리된 임시 엔티티에서 고정 보상·보관 기간·구형 템플릿 배송·재로드·중복 방지·회수·활성 건수·미지원 사본 거절을 확인한다. 13:49:40 `GLOBAL_MAIL_SNAPSHOT_UI_PASS`는 Navigate의 OPERATIONS_ADMIN 소유권 완료 뒤 분리된 DTO를 실제 SelectRow 핸들러에 전달해 등록 상세를 검사한 근거다. 초기 probe의 로직 이름 오타는 수정 후 재검사했으며 전체 로그 오류 0으로 해석하지 않는다. 검증용 DTO·임시 엔티티를 복구/제거하고 본부 복귀 후 Play를 종료했다. 전체 발송·공용 저장·운영 계정 지급은 실행하지 않았다.
- 우편·공지 추가 리뷰 수정(2026-10-13): `GeneralMailLogic.Claim/ClaimAll`은 현재 발송 기록의 활성 전체 우편만 캠페인 유료 지급으로 승인하고 `GrantAttachmentWithApproval`로 전달한다. `PAID_CRYSTAL_COMPENSATION_10`은 유료 10개로 지급되며 일반 개인 템플릿의 무료 전환·FROZEN 전용 energy/leagueTicket 제한은 유지한다. 기존 미수령 전체 우편에도 적용하지만 기수령 원장과 잔액은 소급 변경하지 않는다. `QueueFrozen` 확정 뒤에는 수신자 revision 힌트를 보내며, 힌트 예외가 확정 발송을 실패로 바꾸지 않는다.
- 전역 이력 용량: `BuildCampaignWrite/SaveCampaignState`는 한도 초과 시 이전 루트의 정확한 원문을 `history:<GUID>`에 보관·확인한 뒤 v2 루트를 CAS한다. 현재 활성 행은 루트에, 과거 이력은 불변 이전 루트 연결에 남는다. ID 멱등성·회수·추가 필드와 계정 영수증을 보존하며 실패/경합에서 이전 원문을 덮어쓰지 않는다. v1은 조회 시 변환하지 않는다. v2 전환 후 구버전은 읽기/등록/회수를 거절하므로 전체 우편 변경 재개 전 전 서버 호환 코드 배포, 롤백 시 호환 reader/writer 유지가 필요하다. 자세한 형식·복구 경계는 DB 명세 §4.6을 따른다.
- 저장/공지 경계: 캠페인의 배열·ID 중복·기본 필드 타입·revision과 연결 이력 페이지를 검증한다. `LiveOpsOverrideSupportLogic.DecodeStoredState`는 존재하는 빈 문자열을 손상으로 거절하고 실제 누락만 초기값으로 읽는다. `GMMessageScheduleLogic.SelectDueMessage`는 오래 기다린 공지부터 선택하며 동률에서 priority/ID를 적용한다. 선택한 공지만 다음 반복 시각을 갱신하고 이전 배너의 표시 시간까지 기다린다. 대기 중 종료·삭제된 공지는 제외한다. 깃발 게시판의 전체 목록 정책은 유지한다.
- 수정 검증: 관련 회귀 222건(신규 이력/지급/표시 14, 사본 12, 철회 23, 수령 사본 16, 저장 보존 8, 초기화 8, 저장 크레딧 30, 개인 ACK 44, 공지 저장 16, 일정 18, 운영 보상 18, 우편함 UI 15)이 통과했다. 현재 템플릿 250회 등록·회수, 페이지 실패/응답 유실/CAS 경합, 단건/일괄 유료 수령 실패 복원·재로드·중복 방지와 과거 무료 수령 표시 보존을 확인했다. 출시 v1 대표 입력에 과거 이력을 더한 사본의 정확한 원문 보관·74행 재로드와 수정 전 실제 reader/Register/Revoke의 v2 거절·쓰기 0을 확인했다. Maker map01 14:56:25~26 `MAIL_NOTICE_FIX_PAID/HISTORY/SCHEMA/SCHEDULE_PASS`는 임시 비플레이어의 지급/재로드, 순수 이력 쓰기 계산·원문 보존·검증·공지 선택 순서 근거다. 14:56:35 Navigate의 MAILBOX 전환 완료 뒤 14:56:54 `MAIL_NOTICE_FIX_UI_PASS`로 분리된 DTO의 실제 요약 이름(유료/무료 차원결정)·보상 카드 10개·아이콘을 확인했다. 실제 저장소 분할·실제 배너 발송·교차 인스턴스 힌트 전달·실제 계정 수령을 Maker에서 실행한 것은 아니다. 최종 build/normal Error 0, 14:58:05 `MAIL_NOTICE_FIX_CLEANUP absent=true`, 본부 복귀·Play 종료를 확인했다. 반복 회귀는 `global_mail_history_regression.py` 등과 `global_mail_snapshot_server.lua`에 유지하고 원시 로그·수정 전 소스·구버전 실험은 시스템 임시 폴더 `de-mail-notice-fix-9_gkctav`에 둔다.
- 통합 창고의 장비/창고 GridView DTO·가시 셀·선택 표시·이벤트 연결·예약 모션은 `ExpeditionMaintenanceGridPresenterLogic`이 소유한다. 화면 전체를 전달하지 않고 DTO·template Entity·선택 콜백을 전달한다. 탭과 대원 선택 상태 변경은 화면 소유자에 남는다.
- `EngravingInheritanceLogic`은 분리된 Inventory 초안에서 원본 소모·대상 각인 교체를 검증하고 Resources 메소 차감과 함께 UoW로 저장한다. `InheritEngraving`은 기존 화면 요청 세션을 사용한다. `StarterPackageLogic`은 신뢰된 WorldShop 영수증 경로에서 Resources 결정과 PlayerCore의 영구 `starterPackage` 권한을 원자 저장한다. 무기 수령은 별도 `ClaimStarterWeapon` 요청에서 Inventory와 PlayerCore 수령 플래그를 원자 저장한다.
- 마법각인은 방문마다 `UIScreenRequestSessionLogic`으로 요청 수명을 만들고 operation과 actionId가 모두 일치하는 응답 한 번만 소비한다. 12초 무응답이면 변경 요청을 재전송하지 않고 조회 복구 상태로 전환한다. 정상 `GetEngravingData` 스냅샷을 적용한 뒤에만 변경 입력을 다시 허용하며 자동 조회는 2회까지만 수행한다. 화면 이탈 시 세션·그리드 콜백·동적 버튼·하위 팝업을 정리한다. 이미 서버에 전송된 명령 취소를 의미하지 않는다.
- 배치 전투 재생 완료는 `PlacementCombatPresenterLogic:BeginWithCompletion()`의 콜백으로 전달한다. Presenter는 `ExpeditionCombatSessionOrchestratorLogic`을 직접 호출하지 않는다.
- `architecture_contract_regression.cjs`는 저장 소유권 우회, 화면 생명주기 등록 누락, 위 역참조의 재유입, Support 계약 누락을 실패로 판정하고 release 감사에 연결된다. 추출기는 Lua 긴 문자열·긴 주석·이스케이프를 구분한다.
- 전체 release 감사의 크기·의존성·UI·로케일 규칙은 완화하지 않는다. 검사 범위가 넓어져 드러난 기존 결합은 숨기지 않으며, 이 변경이 프로젝트 전체의 순환 제거를 뜻하지는 않는다.


### 2026-09-08 UI 통합 리뷰 보완

- `PlayerResourceComponent`의 자원·시장 지원 함수는 읽기 캐시 대신 `CreateWorkingCopy()`를 전달하고 `ApplySupportPayload()`에서만 결과를 게시한다. 실패·예외가 기존 읽기 참조를 오염시키지 않는다.
- `PlayerResourceSupportLogic:SupportNormalizeAppliedLedger()`는 중복 순서를 정리하고 가장 오래된 일반 영수증부터 제거한다. 최신 요청 영수증과 `marketAckPending`·trusted entitlement pin은 유지한다. 없는 legacy 순서도 재구성하며 같은 입력의 정규화 결과는 안정적이다.
- 연맹 상점의 alliance-shop: GRANTED 개인 영수증은 기존 marketAckPending=true로 공유 SHOP_ACK의 DELIVERED까지 보존한다. 남아 있는 legacy 표식 누락도 정리에서 제외하고 재전송에서 재지급 없이 보충한다. 공유 완료 뒤 SupportAcknowledgeAllianceShopGrant가 Resources UoW로 pin을 해제하며, 이미 정리된 완료 영수증은 no-op, 실패는 재시도 가능으로 반환한다. 새 상태·키·금융 버전·기능 활성화는 추가하지 않는다. 이미 소실된 과거 영수증과 구형 writer/caller의 전체 혼합 버전·롤백 경계는 확인하지 못했다.
- 길이·깊이·노드 수를 제한하는 `DecodeRequestJson`·`IsRequestEnvelope` 구현은 `RequestPayloadCodecLogic`이 소유한다. 공용 `CoreSchemaLogic`에는 일반 값·정수·배열 검증만 둔다. Endgame Application은 Bridge 지원 로직을 참조하지 않는다. RPC 진입점의 같은 검증 제한은 유지한다.
- 로그아웃 시 `PlayerBootstrapLogic`은 `GameRequestBridgeComponent`가 부착된 경우 `GameRequestBridgeSupportLogic:ReleaseRequestState(playerEntity)`로 해당 계정 대기 요청과 rate 상태를 정리한 뒤 저장한다.


### UI 통합 리뷰: 아카이브 체크섬 계산 (2026-09-08)

`ChampionsReplayArchiveStorageLogic.ComputeArchiveChecksum`은 기존 `HashV1(7919, bytes)`와 같은 결과를 세 바이트씩 계산한다. 문자열 API 호출과 반복 횟수를 줄이면서 manifest·분할 키·체크섬 값과 기존 아카이브 읽기 호환성을 유지한다. 세 바이트 접기의 중간값은 2^53 미만이므로 double에서도 정수 정밀도를 잃지 않는다. 전투 난수·공용 해시 함수는 바꾸지 않았다. Maker 비교 및 통합 결과는 `Archive/Operations/20260911/UI_Branch_Merge_Verification_20260908.md`를 따른다.

### 임무·업적 누적과 일일 활동 (2026-09-10)
2026-10-07 업적 보상 조정은 `ObjectiveDefinitionData.csv`의 활성 업적 54개 `rewardJson.items`에 기존 `gold`와 `expedition_token`을 함께 지정한다. 단계별 금액은 경제 부록의 보상 표를 따른다. 첫 탐험 스킬석과 리그 각인 재료도 같은 묶음에 유지한다. 기존 `ObjectiveProgressLogic` → `ResourceLedgerSupportLogic` → UoW 수령 경로를 사용하며 새 저장 형식·재화·마이그레이션은 추가하지 않는다. 업적 ID와 기수령 기록은 유지하고 CLAIMED 보상은 다시 지급하지 않는다. 저장 실패 시 재화와 수령 상태를 함께 복원한다.

`GameplayFactOutboxLogic`는 탐험 결산 및 캐릭터 영입·은퇴·승급 확정과 같은 저장 단위에 사실을 적재한다. 결산 재요청·연습 탐험·중복 생애주기 수령은 누적에서 제외한다. 장착과 현재 정비 UI의 맞교환 성공은 같은 `EQUIPMENT_EQUIP` 사실 1건을 발행하며 실패·중복은 발행하지 않는다. 호환 ID `DAILY_EQUIP`는 리그 시작 1회로 활동도 10점, `DAILY_CLEAR_10`은 리그 시작 3회로 20점을 산출한다. `DAILY_CLEAR_1/3/5`는 탐험 시작 횟수를 사용한다. 장착 사실과 비활성 온보딩은 유지한다. Drain은 발생 시각 순서로 사실을 적용하고 진행도와 outbox 영수증을 함께 defer한다. 자동 정산은 `CombineAutoFactsEnabled=true`에서 QuestProgress·AchievementProgress를 기존 정산 UoW에 추가하고 `PrepareDrain`으로 사실을 반영한다. draft 없는 세션 내 정산은 defer하며, draft 기반 정산은 원자 저장한다. 이후 부분 원자 저장이 세 사실 도메인 중 하나를 선택하면 나머지 dirty 사실 도메인도 포함해 진행과 ACK를 함께 확정한다. 참여자 누락은 변경 전에 거절하고 실패는 전체 UoW를 복원한다. 기능 비활성 사실은 pending에 남으며 다른 업무의 별도 Drain은 유지한다. `ObjectiveProgressLogic`는 평생 누적(`AchievementProgress.facts`)과 오늘 누적(`QuestProgress.facts`)을 분리하고 원정대 레벨은 PlayerCore에서 투영한다. 출석은 한국 04:00(UTC 19:00) 게임일별 한 번이며 로그인 훅과 연속 접속 중 60초 주기 확인이 같은 영수증 경로를 사용한다. 오늘 완료·기존 영수증 보정 분기를 유지하며, 새 출석 사실을 추가하기 전에는 기존 pending을 먼저 Drain한다. 목표 기능 재활성 시 새 Append의 용량 거절 때문에 기존 사실 처리가 막히는 것을 방지하고, 선행 Drain이 계정 로드 상태를 차단하면 새 사실 추가도 중단한다. 오래된 지연 사실은 오늘 임무에 반영하지 않는다. 각 보상은 진행 상태와 재화를 같은 UoW로 저장하며 모두 받기는 보상별 원자 처리 결과를 합산한다(부분 실패 시 성공한 보상 유지). UI 조회 응답은 requestId로 현재 요청과 대조한다.

### 원정대 레벨업 에너지 (2026-09-10)

원정대 레벨 상승마다 현재 에너지에 100을 추가한다(30 → 130, 한 번에 두 레벨 상승 시 +200). 단 보유 상한 `ENERGY_HOLD_MAX=1000`을 넘는 부분은 지급하지 않는다(950에서 레벨업하면 1000). 같은 결산에서 레벨당 무료 스카우트권(`scout_ticket_free`) 1장과 무료 차원결정 1개(`dimension_crystal` 총량만 증가, `paidDimensionCrystal` 불변)도 지급한다(`SCOUT_TICKET_FREE_PER_LEVEL`·`DIMENSION_CRYSTAL_FREE_PER_LEVEL`, `ExpeditionProgressionDomainLogic.ApplyLevelItems`). 레벨업 안내 카드는 세 보상을 우편함식 아이콘 슬롯으로 보여 주고, `획득하기`를 누르면 확인 레벨을 저장한 뒤 공용 획득 연출(`RewardAcquireOverlayLogic`)을 재생한다. 지급은 결산 시점에 이미 끝났으므로 카드는 표시·확인만 한다. PlayerCore·Resources·결산 영수증을 같은 UoW로 저장하며 중복 결산·팝업 재확인으로는 추가 지급하지 않는다. ENERGY_MAX=100은 자연회복 상한이며 보유 상한(1000)과 다르다. 100 이상에서는 회복 시간을 누적하지 않고, 소비 후 100 미만이 된 시점부터 기존 6분당 1 회복을 재개한다. 저장·재접속·취소 환급은 초과분을 보존한다.

### 게임 일일·주간 경계

`UtcSchedulePolicyLogic`이 모든 게임일 경계를 소유한다. 일일은 한국 04:00(UTC 19:00), 주간은 월요일 한국 04:00(일요일 UTC 19:00)이다. 임무·리그·월정액·출석·시장과 `CalendarRuleCatalogLogic`을 경유하는 연맹·탐험 주간 시드가 이를 공유한다. Calendar 어댑터는 기존 MSW epoch 날짜·주 번호를 유지하며, 공통 경계 시각은 Unix ms를 반환한다. `GetCycleStartInInputEpoch`는 시장의 기존 만료 시각 단위를 유지한다. 기존 UTC 자정 수령 기록은 다음 새 경계까지 인정하여 중복 지급을 방지한다. 연속 접속 출석과 월정액은 각 서버 타이머가 60초 주기로 확인하고 미접속일을 소급 지급하지 않는다. 이벤트 절대 일정, 원정대 지원 계약 (30일) 만료, 에너지 회복 및 경매의 경과 시간은 달력 경계와 별개다.

### 탐험 자원 증감 표시 (2026-09-10)

`ExplorationResourceDeltaDomainLogic`은 보급품의 실제 변경과 이벤트 기동력 효과를 서버에서 처리하고, 파티별 단조 증가 `resourceDeltaSequence` 및 최근 128건 `resourceDeltas`를 보관한다. `PlayerRunStateClientProjectionSupportLogic`은 본인 파티의 내역만 투영한다. 내역이 없는 경우 `resourceDeltas` 필드를 생략해 MSW JSON 변환의 빈 테이블 오류를 방지하며, 클라이언트는 누락을 빈 목록으로 취급한다. 같은 이유로 이벤트 공개 노드·함정 맵(`eventRevealedNodes`·`eventRevealedTraps`)도 `CopyJsonSafe`로 투영해 비어 있으면 생략한다. 2026-10-03 Maker에서 전투 패배 뒤 함정 맵이 없는 소대가 `{}`를 보내 런 상세 조회가 `LEA-3001 UnknownType`으로 실패하고 계정 저장이 `LOAD_TERMINAL`로 차단된 것을 재현했고, `manual_party_projection_json_regression.py`가 이를 막는다. 자동 trace의 `resourceSnapshot`은 직전 기록 이후 증감만 복사하며, `AutoSnapshotRetentionLogic`은 관측자와 다른 `partyId`의 자원 스냅샷을 제거한다.

`ManualExplorationMapGraphPresenterLogic.SupportRender`가 `ExplorationResourceDeltaPresenterLogic.Observe`로 전달한다. 최초 진입은 기준점만 저장하고, 이후 새 sequence만 큐에 넣어 0.18초 간격으로 생성한다. `ManualExplorationUI.ui`의 두 `DeltaTemplate`을 복제해 이동·축소·CanvasGroup 페이드를 적용하고 1.1초 후 제거한다. 화면 종료/재진입과 월드 종료에서 큐·복제 엔티티를 정리한다. 같은 렌더에서 `ObserveClock`이 던전 시계(`manual.elapsedTicks`, 구형은 `manual.turn`)의 직전 렌더 대비 증가분을 빨간 `-N`으로 띄운다(보급품 숫자 템플릿을 `ClosureChip` 아래에 복제, 2026-10-16, 수동·자동 공통). 런 변경·되감긴 스냅샷·`ClearMapGraph`·자동 복구 로드(`AUTO_LOAD`)는 기준점만 갱신하며, 화면이 잠시 꺼져도(전투) 기준점은 유지한다.

`MOBILITY_FLAT` 효과는 파티의 `mobilityEffects`에 저장한다. `ManualExplorationRunDomainLogic.AdvanceDungeonTick`은 게이지 충전 후 만료를 처리한다. 최종 기동력은 `ExplorationResourceDeltaDomainLogic.ResolveRunMobility`가 파티 스냅샷·테마의 기본식에 활성 효과 합과 동결된 변이 설정의 라이벌 기동력 +1을 더한 뒤 카탈로그 상하한으로 계산한다. 라이벌 보정은 플레이어 파티를 제외하며 플레이어 식별은 `playerPartyId` 또는 기존 `partyOrder[1]`을 사용한다. 효과 부여·만료의 `RefreshMobility`와 `ManualExplorationRunDomainLogic.EnsureRunSchema`가 이 계산을 공유하여 스키마 보정에서도 +1을 보존하고 중복 누적하지 않는다. 부여/만료는 상위 파티 로직을 역호출하지 않고 실제 변경량만 기록한다. 다음 Run 생성에는 효과를 복사하지 않는다.

### 계정 작업 경계와 UI 응답 복구 (2026-09-10)

운영 복원(2026-09-29)은 `OperatorOperationLogic.ReadRestoreReceipt`에서 대상 측 RECLAIM 영수증의 식별자·형식·자산 수량을 검증하고 실제 changes를 사용한다. PreviewRestore와 Restore가 이 경로를 공유하며, Restore는 `RunAccountOperation` 안에서 원본 BIND를 다시 조회하고 감사 저장 후에도 자산별 권한을 확인한다. INTENT의 오래된 장비 스냅샷을 복원 근거로 사용하지 않는다. 미확정 응답은 자동 재지급하지 않으며 자세한 범위는 `Docs/Operations/LiveOps_Console.md`를 따른다.

운영 예약은 `LiveOpsEventLogic`의 진단용 StatusById와 요청 시각의 상태 계산을 분리한다. `GMMessageScheduleLogic`은 이전 공지 정의의 값 사본과 NextAtById를 보관해 동일 공지의 반복 시각을 카탈로그 교체 후에도 유지한다. 새 정의/수정된 공지만 재예약하고 세션 종료 시 두 상태를 정리한다. 별도 저장 호출이나 계정별 공지 수신 이력은 추가하지 않는다.

`PlayerSaveCoordinatorComponent.RunAccountOperation`은 RPC 작업, 월정액·온라인 출석 타이머, 실제 구매 콜백에 같은 계정 소유권을 부여한다. `OperationInProgress`는 외부 저장 대기와 UoW 롤백까지 유지하며, 이 동안 주기 dirty 저장을 건너뛴다. `WriteInProgress`는 그 내부의 실제 저장 중첩을 막는다. 대기 요청은 최대 30초 기다리며, 주기 타이머는 혼잡 시 다음 주기에 확인한다. 예외로 메모리 상태가 불확실해지면 `BlockUnsafeSaves`로 격리한다.

`PlayerDBManagerComponent.RequestReady`는 hydrate 완료 플래그와 별개다. 필수 안전 훅과 실행 가능한 로그인 훅을 마친 뒤 독립 요청을 허용한다. `LOAD_RUN_LOCK_RECONCILE`의 미확정 저장은 최초 Characters 문자열과 기존 저널을 고정하고 Characters·ActiveRun·PendingJobs를 보호한다. 그 의존 훅만 미룬 채 다른 로그인 처리를 끝내며, 저장 확정 뒤에도 후처리 전까지 같은 영역 보호를 유지한다. `AccountLoginHookRegistryLogic.RunLoginWithProgress`는 동일 native owner의 메모리에 고정된 훅 순서·완료·보류·예외를 기록하여 완료한 지급·로그인 fact를 재실행하지 않는다. 예외가 난 훅도 무조건 재호출하지 않는다. 일반 `ResumeConfirmedWriteRecovery`는 준비 상태를 새로 만들지 않는다. `OPERATOR_ACCOUNT_RESET` 예약, 소유 Entity·Component 소멸, `Closing`, 또는 `LoadComplete`·`LoadSucceeded` 상실은 계속 실행과 준비 상태 개방을 막는다. `PlayerBootstrapLogic.OnUserLeave`는 `FlushOnLeave`로 `Closing`을 설정하고 신규 작업을 차단한다. 진행 중 작업·저장·bootstrap을 최대 30초 기다린 다음 남은 dirty 도메인을 다시 수집한다. 대기에서 깨어날 때 소유 Entity·Component 생존 여부를 다시 검사하며, Maker 종료로 파괴됐으면 저장 메서드를 호출하지 않고 LEAVE_ABORTED_ENTITY_DESTROYED와 실패를 반환한다. 제한 시간 초과와 최종 저장 실패는 명시적으로 오류 로그를 남긴다. 엔진이 종료 대기를 보장하지 않는 강제 종료까지 보장하는 계약은 아니다.

서버 bootstrap의 `FailLoad`는 `BATCH_GET_*`와 UserId 구주소 이관의 `LEGACY_BATCH_GET_*` 일시 읽기 오류에 같은 제한 재시도를 적용하며 다음 페이지 조회 오류도 포함한다. 일반 재시도는 시도 상한·비활성 대기 정책에서 멈춘다. `1000005`(크레딧 소진)는 보호 홈에서 별도 60→120→240→300초 간격과 최대 15초 jitter로 재확인한다. `RESILIENCE_RECHECK_ENABLED`와 `RESILIENCE_LIVE_RELOAD_ENABLED`가 모두 검증된 ON이어야 하며, OFF는 보호 상태를 보존한다. 구형 terminal 참조의 일시 읽기 실패도 같은 보호 경로의 10→30→60→300초 간격을 사용한다. 부분 계정·payload 해석 실패를 일시 읽기 재시도로 바꾸지 않으며, 제출된 쓰기의 미확정 결과는 최초 문자열의 별도 복구 경로에서 대조한다.

카탈로그 검증에서 확인한 MAIL 또는 OperationsPolicy 오류는 `PersistenceCompositionLogic`의 기존 메모리 상태 포트로 로그인 훅과 우편 poll에 전달한다. 잘못된 CSV를 여기서 다시 읽거나 정상 정책으로 추정하지 않는다. 우편 3훅만 보류하고 `OPERATOR_ACCOUNT_RESET` 등 필수 안전 훅은 건너뛰지 않는다. 고정 CSV 오류의 실제 해제는 정정 배포된 새 인스턴스의 검증이다. 현 인스턴스에는 자동 재검증이나 새 운영 refresh API가 없다. 검증 결과가 실제 정상 전환한 경우에만 기존 PersonalMail poll의 계정 직렬 경계가 같은 native owner의 미실행 우편 훅을 재개한다. 완료 훅·예외 훅·로그인 fact를 다시 실행하지 않으며, 새 타이머·정상 추가 Get/Set·저장 키는 없다. 공유 우편 수령의 fresh registry 검증과 원 실패 memo는 유지한다.

필수 RESET 인박스·job·receipt의 명시적 일시 읽기 실패는 `PreserveResetLoginFailure`가 같은 native owner의 activation과 hydrated 원문·세대를 메모리에 보관한다. 보호 홈에서는 경제 요청을 열지 않으며, 기존 sparse retry timer가 읽기 회복을 확인한 뒤 `FinishLoginHooks`로 미실행 RESET과 나머지 훅만 이어간다. 전체 bootstrap·run-lock 계산·완료한 지급을 다시 실행하지 않는다. OFF·Closing·다른 pending write·owner/component 교체·예상 밖 원문/세대 변화는 준비 상태 복귀를 막는다. `ApplyConfirmedWrite`가 frozen participant를 실제 설치·ACK 처리한 경우에만 해당 participant의 이전 witness를 대조해 갱신한다. 현재 값을 통째로 다시 캡처해 보호를 해제하지 않는다. inbox/job/receipt의 결정적 불일치와 원인 불명의 업무 예외는 원문·fence를 유지하고 경보를 남긴다. 승인된 초기화의 기존 실행·정산·kick 경계는 바꾸지 않는다.

RESET의 개인 변경 영수증을 확인한 후 공유 정리·감사·job 상태 저장에서 일시 오류가 나면, `BuildCompletionProof`가 원 receipt 문자열과 operationId·actor/target·scopes·resetEpoch를 메모리에 고정한다. 기존 sparse timer의 `ResumeCompletion`은 현재 권한·원문·세대를 다시 대조하고 같은 job의 `Finish`만 실행한다. `Execute`/`ApplyAccount`와 완료된 로그인 훅은 반복하지 않는다. 시장·우편은 현재 문서를 읽어 native CAS로 정리하며, 감사 기록은 같은 payload와 키를 사용한다. 이미 있는 감사는 receipt·세대·범위가 일치해야 완료 증거가 된다. 다이아 공개 종료는 기존 publication API의 frozen bytes를 사용하여 UNKNOWN이면 조회만 하고, 확정된 quota 거부만 관측한 이전 body에 CAS한다. body가 확인되면 인덱스만 완료한다. 원시 native code 없는 실패, receipt/권한/세대 충돌, legacy 불완전 metadata는 자동 정리를 반복하지 않고 fence와 원문을 유지한다. 정상 경로 추가 Get/Set·계정 스키마 변경은 없고, 장애 후 재개 비용은 호출/바이트별로 별도 집계한다.

서버 재시작으로 원 audit/publication bytes를 잃은 `EFFECT_COMMITTED_AUDIT_PENDING`/Diamond UNKNOWN은 저장된 일치 감사나 종료된 공개 body를 읽어 확인되는 후처리만 진행한다. 부재를 미전송으로 간주해 새 timestamp·version을 만들어 전송하지 않는다. 기존 receipt에 최초 전송 bytes가 없어 cold UNKNOWN의 모든 자동 완료를 보장하지 못하며, 증거 미확인은 보호 상태와 경보를 유지한다. 이는 새 durable schema를 추가하지 않은 현재 배포 경계다.

bootstrap 예외 진단(2026-10-08): `PlayerDBManagerComponent.LogBootstrapException`은 실패 단계와 오류 타입을 남기고, 게시 환경의 원본 오류 문자열은 출력하지 않는다. Maker Play에서만 제어 문자를 정리한 오류 내용을 최대 512바이트로 남긴다. `AccountMigrationLogic`은 실패 도메인 키를 기록한 뒤 기존 예외를 다시 전달해 로드 실패·저장 차단을 유지한다. 진단 상태는 `_T`에만 두며 계정 저장 형식과 DB 쓰기는 추가하지 않는다.

출정 조회는 `dispatchReadId`와 `dispatchReadScope`를 전송 전에 보관하고 응답 ID 및 `dispatchOverview` 범위가 모두 일치해야 적용한다. 재방문·종료 시 소유권을 비워 과거 응답을 무효화한다. 문맥 도움말은 화면 레지스트리가 늦게 준비되어도 재시도하며, 이미 연결한 컨텍스트에는 이벤트를 중복 연결하지 않는다.

`TransferMarketLogic.PruneUnbidSystemListings`는 종료된 `SYSTEM_DAILY` 중 입찰액·입찰자·판매자·개별 처리 영수증이 없는 행만 목록과 인덱스에서 제거한다. 추가로 `PlanRetiredListings`/`CompactRetiredState`는 이미 저장된 종료 매물 중 미수령 권리·미확인 입찰이 없는 행을 정리한다. `TransferMarketStorageLogic.ArchiveRetiredRecords`가 전역 listing 증거와 판매자별 operation 영수증을 보관한 다음 live CAS 목록을 줄인다. 보관 실패 시 삭제하지 않고, 미수령 권리는 만료시키지 않는다. 중복 출품과 release outbox 복구는 분리된 영수증을 조회한다.

### UI 리뷰 후속 성능·수명 계약 (2026-09-10)

`DiagnosticLogLogic`은 Maker의 선택적 상세 로그만 제어한다. ARCH(개별 등록 준비), APPEARANCE(무기 외형), SKILL(변화 없는 슬롯 보류), GRAPH(그래프 구성), UI(바인딩/스크롤 준비/헤더·자원 렌더)는 기본 비활성화다. 실행 컨텍스트에서 `ConfigureServer("APPEARANCE|SKILL")` 또는 `ConfigureClient("UI")`로 필요한 분야만 켠다. 분야별 최대 200회 출력하며 재설정하면 예산을 초기화한다. 빈 문자열로 끄며 게시 플레이에서는 상세 로그를 출력하지 않는다. 설정은 계정 저장이나 원격 RPC를 사용하지 않는다.

실제 PROJECT_READY, 저장·요청 실패, Warning/Error, 화면 전환 완료·소유권 검증, 실제 스킬 이동 로그는 이 스위치를 통과하지 않는다. 카탈로그 재검증 동작 및 기존 전투 고빈도 진단 설정도 유지한다. UI 바인더 생성기와 로그 감사기는 새 상세 가드를 인식한다.

`ObjectiveProgressLogic.ClaimAll`은 `ApplyClaim(..., false)`로 개별 성공분을 모으고 한 번의 UoW 저장으로 확정한다. 항목별 검증 실패는 해당 항목만 롤백하며 마지막 저장 실패는 묶음 전체를 롤백한다. 기존 부분 성공 응답을 유지한다.

`SkillEquipmentApplicationLogic.DismantleEquipment`는 인벤토리와 재화를 같은 UoW에 참여시킨다. 판매 Component가 완료된 동일 장비·action을 `duplicate=true`로 반환하면 보상 writer·추가 저장을 호출하지 않고 성공 결과를 반환한다. 인벤토리 영수증은 최근 판매 건수, 재화 영수증은 전체 일반 재화 작업 건수로 각각 정리되므로 두 영수증의 수명을 같다고 가정하지 않는다. 최초 판매의 보상 적용 실패·저장 실패는 양쪽 payload를 복원하며, 불확실한 native 저장은 기존 readiness 차단과 재접속 재로드 계약을 따른다.

`SkillEquipmentApplicationLogic.ApplyEngravingRefine`는 인벤토리의 정제 결과를 재설정 비용 차감보다 먼저 확인한다. 완료된 action이면 정제석·메소·대원 장비 버전을 변경하거나 추가 저장하지 않고 성공을 반환한다. 일반 재화 영수증이 정리되었거나 완료 ID에서 보호 옵션만 바뀌어도 비용을 새로 차감하지 않는다. 새 정제는 `GetRefineGoldCost(protectDowngrade)`로 기본 10,000메소 / 보호 총 50,000메소를 조회하며, 두 방식 모두 Resources를 UoW에 포함한다. 재설정 비용 부족은 UoW로 인벤토리를 복원하고, 저장 실패는 모든 참여 payload를 복원한다. 최초 정제·정제석 소비·선택한 재설정 비용·대원 장비 버전은 같은 원자 저장으로 확정한다.

### 테스트 실행과 판정 경계

`audit_release.cjs`가 UI·번역 감사를 한 번씩 실행한다. Priority1/2 감사는 전체 실행에서 `--skip-integration`을 받고, 단독 실행에서는 UI·번역 검사를 포함한다. Priority1의 JavaScript 경로 모형 비교는 `--algorithm-experiment`로 명시적으로 실행한다. 실제 경로 탐색 회귀 근거는 `TestingFixtureRunnerLogic.RunPathfindingFixture`의 게임 메서드 호출이다.

성격 선택·HP·부상·패배·약탈·명령 실패 처리·자동 정산의 행동 검사는 `optimization_regression.py`에서 실제 mLua 본문을 실행한다. 테스트 내부에서 결과를 직접 만드는 `AuditDualPendingClear`·`AuditAutoSettlementJobGate`와 해당 CSV 등록은 제거했다. 저장 호환성 fixture는 유지한다. 보고서 정규화 대상이 없으면 실행 건수 0, `skipped=1`, `NOT_RUN`으로 집계하며 전체 suite도 PASS가 될 수 없다.

보안·UI 호스트 검사는 `mlua_test_harness.py`의 공용 로더를 사용하고 별도의 실행 진입점을 갖는다. UI 검사를 import하거나 실행하는 과정에서 보안 시나리오를 실행하지 않는다. 전투 source pin은 전이적 스크립트와 그 코드에서 명시한 카탈로그를 추적한다. 동적으로 조합하는 표 이름을 추가하면 `dynamicCatalogs`에도 호출 근거와 함께 등록한다. 표시 언어 설정인 `LanguageOptionData`는 제외하지만 전투 코드·규칙 변경은 기존 런타임 증거를 무효화한다.

`GameRequestBridgeComponent.SendTrackedResult`/`SendLegacyResult`는 `ReceiveVersionedResult`에 `BuildSnapshotDomainStamp`를 동봉한다. 전체 Load 투영의 Characters/Squads/ActiveRun/Resources/Inventory/PendingJobs/PlayerCore 세대 및 로드 시도를 비교하고, 불명확한 응답은 보수적으로 캐시를 폐기한다. 캐시 TTL은 5초이며 클라이언트 적중으로 원래 만료 시각을 연장하지 않는다. 조회 이름이 아닌 실제 변경 도메인으로 판정한다.

각인·임무/업적은 공통 요청 세션의 ID·닫힘·조회 복구 계약을 사용한다. 출정 조회/편성은 `UIRequestWaitLogic`의2초 표시 해제·10초 관찰 만료와 원 명령 ID를 함께 사용하고 개요/대원 범위도 비교한다. 만료된 조회 ID는 화면을 다시 로딩 상태로 바꾸지 못한다. 응답 소비 예외는 해당 소유자만 정리하며 이미 시작한 후속 요청이나 확정 저장은 되돌리지 않는다. 변경 명령은 무응답만으로 자동 재전송하지 않는다.

`ChampionsReplayArchiveStorageLogic.SaveChampionshipReplay`는 manifest와 사용/미사용 조각을 최대 20개 키의 동일 원자 저장에 포함한다. 미사용 조각은 빈 값으로 대체해 동시 덮어쓰기와 안전하게 정리한다. 빈 키의 물리 삭제는 최종 삭제 경로가 담당한다.

### 객체 소유권·입력 불변식 보강 (2026-09-10)

`PersistenceUnitOfWorkLogic.Begin`은 도메인 이름만 신뢰하지 않는다. `PersistenceDomainRegistryLogic`의 descriptor에 선언된 componentType을 소유 Entity에서 조회하여 participant의 실제 target과 같아야 시작한다. 다른 계정 객체 또는 잘못 붙인 도메인 이름은 mutation 전에 거부한다. 테스트 더블도 `PersistenceDomainData.csv`의 동일 매핑과 실제 소유 객체를 제공해야 한다.

`CoreSchemaLogic.IsDenseArray`는 Lua의 `#table`을 연속성 증거로 사용하지 않는다. 유효한 양의 정수 키의 개수와 최댓값이 같아야 한다. 따라서 빈 배열과 false 원소는 허용하면서, 내부 인덱스가 빠진 배열은 테이블 생성 방식과 무관하게 거부한다. 우선순위 큐의 `Peek`도 false 데이터와 빈 큐(nil)를 구분한다.

활성 탐험 저장의 버전은 `CoreSchemaLogic.IsRequestInteger` 범위의 비음수 정수여야 하며, 중첩 manual/party 값의 형식을 검사한 뒤 접근한다. 저장 검증을 통과한 버전이 클라이언트 요청의 expectedVersion 범위 밖이 되는 불일치를 허용하지 않는다. 원장의 수량 및 메소·지갑 변경은 소수·비유한 값·잘못된 저장 종류·합산 범위 초과를 검증한다. 에너지 수치가 같아도 회복 예약 시각이 바뀌면 dataVersion을 갱신하여 화면 캐시가 이전 예약을 재사용하지 않는다.

카탈로그의 `MasterDataValueLogic.IsInteger`는 양·음의 무한대도 명시적으로 거부한다. CSV 숫자 변환이 오버플로되어도 유효한 초기 재화나 정렬 순서로 게시하지 않는다. `ResourceLedgerCatalogLogic.FindInvalidAttachmentEntry`는 공용 `CoreSchemaLogic.IsRequestInteger`와 비음수 조건으로 실제 지급 분류기와 같은 범위를 사용한다. 로딩 때 허용한 보상량을 수령 때만 거부하는 기준 불일치를 없애며, 프로토콜 최댓값을 카탈로그에 다시 복사하지 않는다. 지급량·밸런스 변경이 아니라 이미 존재하는 정수 프로토콜의 검증 경계를 맞춘 것이다.

`PartyStatusHudPresentationCatalogLogic.LoadStatuses`는 client/server 양쪽에서 초기화되므로 `ServerOnly`인 `MasterDataValueLogic.IsInteger`를 호출하지 않고 같은 유한 정수 조건을 Catalog 내부에서 직접 검사한다. 유효 정수의 표시 순서는 유지하며 NaN·양/음의 무한대·소수·nil은 거절한다. `EnsureLoaded`는 기존처럼 scalar·status 검증이 모두 성공한 뒤에만 두 catalog를 함께 게시한다. 전역 helper의 실행 공간·HUD 표현 데이터·저장/권한 계약은 변경하지 않는다.

### UI 조회 응답의 방문 소유권 (2026-09-10)

정비 화면은 기본 패널을 즉시 켜고 Load 요청 ID를 캐시 조회 호출 **전에** 기록한다. 조회는 화면 전환이 끝난 첫 프레임에 발행하고, 응답 payload도 전환 완료 뒤에 디코드·렌더한다. 캐시 미리보기는 새 응답이 `MAINTENANCE_PREVIEW_FALLBACK_SECONDS` 안에 오지 않을 때만 대신 렌더한다. reset/종료 시 미발행 조회와 보류 payload도 폐기한다. 동기 캐시 적중, 늦은 응답, 화면 재방문이 같은 요청 소유권을 사용한다. 본부의 편의·기록·시즌·자원·기능 조회는 operation별 최신 요청 ID와 요청한 화면을 함께 대조한다. 전역 Load는 본부 bootstrap 요청만 수용한다. 화면 reset/종료 시 방문별 ID를 비운다. 시즌 열기와 수동 새로고침은 `RefreshSeason` 하나로 발행·상관관계를 관리한다.

본부의 `GetLeague`와 리그 티켓 충전·챔피언스 등록/대기/라운드 제출도 요청 ID와 요청한 내부 화면을 함께 대조한다. 성공·실패 모두 첫 일치 응답에서 ID를 소비한다. 진행권 `+`는 상한·일일 한도로 비활성화하지 않고 `HeadquartersLeaguePresenterLogic.RechargeTicket`이 클릭 시 서버 투영의 구매 전 보유량·잔여 횟수를 검사해 `NoticePopupLogic`으로 이유를 안내한다. 기존 충전 요청 ID가 대기 중이면 재발행하지 않는다. 실제 서버 실패는 소유권을 검증한 응답에서 팝업으로 표시하며 서버는 구매 후 보유량이 TICKET_HOLD_MAX(20) 이하인지 확인하며 CommitRecharge는 TICKET_RECHARGE_AMOUNT(5) 전부를 더한다(9 → 14·15 → 20 허용). 클라이언트 maximum도 20, freeMaximum은 TICKET_MAX(10)를 투영한다. 무료 지급은 10장까지만 채우며 기존 초과분은 보존한다. Refund는 소비한 1장을 상한으로 자르지 않고 복원한다. 차감·일일 제한·영수증·저장 형식은 유지한다. 내부 탭을 떠나는 `Navigate`에서도 화면에 속한 조회·변경 ID를 폐기하므로, 같은 탭에 돌아온 후 이전 응답이 프로필 설정이나 자동 리플레이를 열지 못한다. 화면에 종속되지 않는 기능 조회는 내부 탭 전환 중에도 유지한다. `Open`은 화면 소유권을 확정한 다음 조회를 발행한다. 내부 화면에서 HOME으로 뒤로 가기·닫기를 할 때와 SCOUT·MAILBOX의 본부 배경을 복원할 때 모두 `Open("HOME")`으로 새 조회 방문을 시작한다. 배경 복원의 입력 소유권은 State가 먼저 복원하며, State가 구체적인 본부 UI를 역참조하지 않는다. 기능 조회는 HOME 열기가 소유하고, 일회성 버튼 연결 단계에서는 중복 발행하지 않는다.

정비의 `MarketReleaseQuote`와 `ReleaseCharacter`는 발행 전에 ID를 기록하고 첫 일치 응답만 적용한다. 열기·reset·닫기·종료는 이전 판매 버전, 진행 중 화면 동작, 판매/승급 확인 팝업을 비운다. 판매 확인을 취소하면 진행 중 견적의 UI 소유권을 무효화한다. 이는 서버에서 이미 처리 중인 변경 명령을 취소하거나 자동 재전송하는 계약이 아니다.

오디오·디스플레이 저장 실패 응답은 현재 요청 ID를 먼저 소비하고 재시도를 예약한다. 같은 실패 응답을 다시 받아도 재시도 예산을 중복 소비하지 않는다. `GameRequestBridgeComponent`의 Load 재시도는 `_T.loadRetries`에서 요청 ID별 타이머와 횟수를 관리한다. 완료된 요청의 타이머만 취소하고 다른 화면의 대기는 보존한다. 타이머 대기 중 중복 실패는 예산을 소비하지 않으며, 재시도를 예약하지 못하거나 한도를 소진하면 원래 ID의 실패를 UI에 전달한다. 콜백은 컴포넌트 속성 접근 전에 `isvalid`를 검사하고, 종료 시 모든 타이머와 이미 대기열에 들어간 콜백의 소유권을 해제한다. 도움말 reset은 문맥 팝업도 닫고, 파티 HUD 종료는 sink의 핸들러 참조도 해제한다. 같은 음량 상태의 재수신은 재생 중 SFX를 다시 갱신하지 않는다.

### 전투 계산·생성 도구·검사 범위 (2026-09-10)

`RivalEncounterPolicyLogic.IsDefeatRecoveryRequired`는 활성 AI 라이벌의 `lastCombatDefeat`와 대원별 `memberHpBp`를 읽어 회복 우선 여부를 판정합니다. `AutoExplorationDecisionLogic.BtDefeatRecovery`는 기존 긴급 생존 판단 뒤, 야영·지침·파밍·추격보다 먼저 실행합니다. 합법적인 라이벌 위치와 패배 지점을 회피하며 발견한 비전투 노드와 열린 연결로만 회복 경로를 찾습니다. `ManualExplorationSimulationDomainLogic`은 회복 중 기존 이동 목표·노드 기능 대기를 무효화하고, `AutoExplorationSimulationLogic`도 구형 도착/기능 대기를 회복보다 먼저 실행하지 않습니다. `ManualExplorationCommandDomainLogic.ApplyMovePartyCommand`는 회복 이동의 도착 기능을 자동 실행하지 않습니다. 조우 선택은 유효한 후퇴가 가능하면 점수·사냥 오버레이보다 회복 후퇴를 우선합니다. 기존 기록과 HP에서 상태를 파생하며 새 저장 스키마나 행동권을 추가하지 않습니다. 조우 상황을 만드는 `BuildEncounterSituation`은 `GetForcedShelterTarget`을 호출해 긴급 탈출·야영·포트 필요만 조회한다. 실제 행동은 `GetForcedSurvivalTarget`에서 `GetForcedSurvivalPrelude`의 긴급 판정 뒤 `BtDefeatRecovery`를 평가한다. 상황 조회가 패배 조우 선택을 다시 호출하던 순환을 제거했으며 저장 형식과 회복 우선순위는 유지한다(2026-10-03).

`PlacementCombatGridLogic`은 초기 배치와 실제 이동 때 이미 계산한 좌표를 재사용한다. 적 대상 수집은 거리 행을 한 번 조회하며 대상별 Distance 메서드 디스패치를 반복하지 않는다. 후보 순서·거리·경로 탐색·난수 소비와 배치 규칙은 유지한다. 호출 횟수 검사는 FPS 벤치마크와 구분한다.

`PlayerRunStateComponent.OnUpdate`의 공유 보스 진행은 `GetEphemeralRuntimeData`로 빌린 권위 RAM을 직접 갱신한다. 진행 결과 처리에서 이 본문 전체를 다시 복사하지 않으며, 외부 명령의 `CreateEphemeralRuntimeWorkingCopy`·`ReplaceEphemeralRuntimeData` 분리/게시 계약은 유지한다. 기존 저장형의 `ReplaceData`, 준비/복구 처리, 전체 원복 캡처, 연출 전송 커서와 단일 시간 경계도 유지한다.

`AutoExplorationPathfindingLogic.FindNearestEscapeRoute`는 탈출 후보가 둘 이상일 때 한 번의 `SupportRunDijkstraSearch`와 기존 `ReadRouteMetricsFromTable`로 비교하고, 선택된 후보의 전체 route만 기존 `BuildRoute`로 조립한다. 경로표는 호출 내부에서만 유효하며 지식·포트 개방·폐쇄 간선·위험도 변경 뒤 다음 호출에서 다시 계산한다. 후보가 없으면 검색하지 않고, 하나이면 기존 단일 목적지 검색을 사용한다. 이동 비용·도착 시간·보급 소모·동률 선택과 반환 형식은 유지한다. 원복/참조 분리와 재검색 회귀는 `dungeon_internal_optimization_regression.py`가 실제 게임 메서드로 검사한다.

`FindVisitedFrontierRoute`는 방문한 노드의 열린 연결만 너비 우선 탐색하여 미탐색 이웃을 가진 분기점과 첫 이동을 반환한다. `AutoExplorationDecisionLogic.BtExploreFrontier`는 인접 미방문 우선순위를 먼저 적용하고, 모두 방문한 경우 이 경로로 복귀한다. 탐색 중 Run·방문 기록·원본 인접 목록을 수정하지 않으며 별도 영속 상태를 추가하지 않는다. `AutoExplorationRouteTableSupportLogic.BuildMoveTowardChoice`는 기존 전략과 `AutoTreasureHunterStrategyLogic`의 동일한 경로 조회·이동 명령 생성을 통합한다. 두 정책은 공통 하위 계층에만 의존한다. 구형 `BtFindListedRival`·`BtHideAndReapproach`는 제거했으며 기존 전략 상태 필드는 보존한다. 회귀는 `auto_decision_cache_regression.py`의 탐색·이동 계약과 현행 추적/매복을 호출하는 일지·NPC 명령 검사에서 다룬다.

`write_loading_catalogs.cjs`는 기본 dry-run이며 `--publish`로만 원본을 갱신한다. 공용 CSV 파서로 여러 줄 번역을 보존하고 출력 다섯 파일을 모두 계획한 뒤 공용 staging/publish 트랜잭션으로 적용한다. LoadingScreenData와 manifest 자체의 정확한 행 수를 함께 등록한다. 이미지 생성 출처 manifest는 카탈로그 생성기의 수정 대상이 아니다.

2026-09-11 검토: 로딩 생성기는 공유 번역 파일에서 자신이 소유한 `ui.loading.*` 레코드만 갱신하고, 다른 문구의 행 순서·공백·인용부호·여러 줄 셀을 보존한다. 로딩 에셋 무결성 검사는 다섯 테마의 manifest·카탈로그 RUID, 원본/배포 PNG의 해시와 크기, UIBuilder로 읽은 실제 UI 컴포넌트의 이미지 참조를 대조한다. 이는 로컬 파일 간 일치 여부 검증이며 원격 리소스 접근이나 실제 표시 품질의 검증은 아니다.

고아 코드블록 검사는 RootDesk의 정확한 디렉터리 경계를 사용한다. 루트의 `.git`, `.builder-work`, `.ai-bridge` 개발 작업물은 제외하지만 RootDesk-backup 같은 형제 폴더와 다른 숨김 폴더의 실제 고아 파일은 계속 거부한다. 아키텍처 인벤토리는 extends 없는 Struct도 포함하고 주석 속 컴포넌트 이름을 의존성으로 세지 않는다. 릴리스 감사는 임시 파일을 만드는 `tools/msw/tests/*.test.cjs`를 라이브 데이터 생성기로 분류하지 않는다.

통합 호스트 검사는 `node tools/msw/tests/run_architecture_review.cjs`에 `--suite` 또는 `--file`로 실행 범위를 명시한다. 인자 없는 기본 실행은 안내만 출력하고 검사를 시작하지 않으며, `--lua-deps`만 지정해도 검사를 실행하지 않는다. 전체 검사는 `--suite all`로 명시적으로 선택한다. `--suite core`는 기존 핵심 분류의 넓은 호환 묶음, `--suite live`는 선택된 라이브 서비스 보호 검사, `--suite <기능>`은 해당 기능의 검사, `--file <등록된 경로>`는 개별 검사다. `--list`는 실행 없이 목록만 조회한다. 분류 기준과 개별 검사는 [테스트 안내](../tools/msw/tests/README.md), 실행 목록은 [test_catalog.json](../tools/msw/tests/test_catalog.json)에서 관리한다. 새 테스트의 분류 누락은 실행 전에 오류로 처리한다. lupa가 격리 설치되어 있으면 `--lua-deps <경로>`를 사용한다. mLua 동작 검사의 네이티브·저장 포트는 테스트 더블이며, Maker 빌드와 실제 Play 검증을 대체하지 않는다. Maker 스니펫은 자동 실행에서 제외하고 미실행 목록으로 표시한다. 당시 변경·재검토는 [구조 검토 이력](../Archive/Operations/20260911/Architecture_Review_20260910.md)에 보존한다. 현행 설계 부채는 [아키텍처 감사 보고서](Architecture_Audit_Report.md), 실기 미결은 [Private Release 매트릭스](Operations/Private_Release_Verification.md)에서 갱신한다.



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
- `SkillSourceCatalogLogic.EnsureLoaded`는 `SkillSourceData`의 원본 ID·종류·레벨별 사실을 엄격히 검증한다. 아이콘·클립 관계는 `EnsurePresentationResources`, 대체 연출은 `EnsurePresentationFallbacks`가 별도로 검증하며, 유효한 연출 사본만 게시한다. 연출표 누락·오류는 해당 아이콘·클립 또는 fallback을 사용하지 않고 한 번 판정한 결과를 유지한다. `ProjectReadinessLogic`은 이를 `CATALOG_INVALID`의 `PRESENTATION` 제한으로 보고하므로, 연출표만 잘못된 경우 편성·출정·정산·시장 요청을 차단하지 않는다. 원본 스킬 사실과 경제 카탈로그의 실패 차단은 유지한다. `Get`, `GetAll`, `GetAnimations`, `GetPresentationFallback`은 복사본을 반환하며 호출자가 연출값을 조정해도 다음 조회와 다른 소비자의 값은 바뀌지 않는다. `GetCombatRule`은 `unique_first_job_` 경계에서 다른 스킬 계열을 먼저 제외하고 구형 규칙만 Lv1~5로 환산한다. 기존 보유 ID·전투 규칙·저장 형식은 바꾸지 않으며 서버·클라이언트 조회가 가능하다.
- 기존 전투용 `SkillCatalogData` 57행과 분리된 참고 카탈로그다. 이름 또는 ID가 다른 리소스 후보는 자동으로 전투 스킬에 연결하지 않는다. 미확인 140행, 패키지 내 클립 없음 41행을 명시한다.
- 상세 결과와 재검토 대상: `Archive/Operations/20260911/Skill_Source_Import_20260909.md`. 데이터 회귀 검증: `node tools/msw/audit_skill_sources.cjs`.

은퇴 수령은 PendingJobs·Characters·Squads·Inventory·Resources·GameplayFactOutbox(은퇴 작업이면 GeneralMail도)를 같은 UoW에 포함합니다. 정리 뒤 `SellRetiredMemberGear`가 그 대원의 귀속 장비를 창고 것까지 판매하고 총합을 우편 1통으로 보냅니다(2026-10-10, 우편 불가 시 같은 키로 즉시 지급). 정상 은퇴는 전승 스킬이 있는 교관 1명과 `retirementContributions.totalPoints` 시설 포인트를 한 번만 만듭니다. 지갑 보상은 지급하지 않습니다. 완료 job의 중복 수령은 소대·장비 연결 정리를 재실행할 수 있지만 시설 포인트를 다시 주지 않습니다. `CLAIMED` 상태가 재지급을 막는 기준입니다. 저장 실패 시 전체 참여 payload가 복원되어 최초 수령 경로를 다시 실행합니다. 보상 룰을 읽지 못하면 은퇴·교관·포인트를 바꾸지 않습니다.

### 교관·은퇴기록의 충성도 폐기 (2026-09-11 재검토)

시설 저장 검증은 `FacilityStatePolicyLogic.GetValidationCode`가 소유한다. 공용 상태 헤더뿐 아니라 개별 작업·교관 및 성향 후보의 선언 버전을 검사하여 미지원 형식의 읽기·정규화·저장을 차단한다. 구형 무표기/0/1 형식의 전승·배정·작업·영수증은 보존하며, 실패를 신규/빈 상태로 바꾸지 않는다. 은퇴 버튼의 현재 기능 점검 차단은 유지한다.

`FacilityTrainingPolicyLogic.AssignInstructor`는 구형 미배정 교관의 누락된 `assignedCharacterId`를 빈 배정으로 읽는다. 저장 키·버전·보유 교관·작업·영수증을 이관하거나 초기화하지 않는다.

교관·은퇴 연결 검증(2026-10-09): 관련 회귀 본문 72건이 통과했다. 구형 누락 필드의 배정→저장→재로드·중복 요청·해제와 저장 실패 복원 후 재시도는 호스트 사본으로 확인했다. Maker의 실제 도메인 사본에서는 은퇴 시작·수령·교관 생성·중복 재지급 방지 및 교관 배정·성향·해제를 확인했다. Native UI는 등록 Navigate와 분리된 표시 DTO/합성 응답으로 보존 작업 재확인·실패 시 유지·교관 탭 복귀/자동 선택·배정 선택 창의 성공 후 닫기·성향 후보 표시를 검증했다. 최종 build Error0/Warning0, normal Error0이며 실제 계정 저장·재접속 왕복은 수행하지 않았다. 은퇴 기능 점검 차단을 유지한다. 세부 근거와 재사용 fixture는 [런타임 UI 검증](Operations/Runtime_UI_Verification.md)의 은퇴·교관 절을 따른다.

`SkillChoiceUILogic`은 은퇴 시작 응답의 작업 ID로 수령을 이어가고 교관 생성이 확인된 경우에만 새 교관을 선택한 정비 목록으로 복귀한다. `ExpeditionMaintenanceLifecycleSupportLogic`은 배정·해제·성향 요청의 ID와 대상을 고정하며, `MaintenanceInstructorLayoutLogic`이 실제 갤러리/선택 창 버튼의 대기·재확인 상태와 성향 후보를 표시한다. 성향 결과는 `CHARACTER_META_RESULT`의 payload `requestId`로 소유권을 확인한 뒤 기존 `RequestLoadCached(..., true)`로 갱신한다.

교관은 충성도가 없으며 은퇴기록에도 충성도를 남기지 않는다. `PreserveRetiredCareer`는 공적 기록만 보존하고, 기존 기록의 `loyalty`·`favorability`는 제거한다. `ClearRetiredLoyalty`는 은퇴 대기 스냅샷 생성·갱신 및 기록 정규화에 적용하며, 현역 원본은 은퇴 확정 전까지 보존한다. `NormalizeCharacterLoyalty`의 점수 이관은 현역에만 적용하고 은퇴 상태에는 필드를 재생성하지 않는다. `ClaimJob_HandleRetire`는 은퇴 확정 시 원본의 충성도를 제거하고, `FacilityStatePolicyLogic.NormalizeState`는 기존 교관·은퇴 보상 기록에 남은 필드를 정리한다. 현역 탐험 완료당 +1, 상한 100 및 기존 저장 코덱 별칭은 유지한다.

### 탐험일지 표시와 검증

발자국 풀의 경로 키(`EDGE_N27:N28_1` 등)는 관측 묶음·재사용·툴팁의 내부 식별자로 유지한다. 런타임 복제 엔티티 이름에는 경로 키를 넣지 않고 `MarkerSerial`로 발급한 `Footprint_1` 형식의 이름을 사용한다. 세션 초기화 시에도 순번을 되돌리지 않아 삭제 대기 중인 표식과 이름을 재사용하지 않는다. 이 분리는 노드 이동·전투 복귀의 `LEA-3021` 발자국 복제 실패를 막으며 서버 이동·흔적·탐험 기록 데이터는 변경하지 않는다.

2026-10-08 흔적 시간/표시 계약: createdTick/expiresTick은 run.elapsedTicks를 사용하며 AdvanceDungeonTick마다 원본과 파생 intel을 정리한다. 행동 턴과 독립이며 SharedBossClockSupportLogic의 RAM 경계 롤백은 원본·관측·intel의 테이블 참조까지 복원한다. 기본 30틱 및 10/20틱 보정, 최저 20틱과 0~20틱 freshness는 카탈로그가 소유한다. 발견한 통과 흔적은 모든 감지 등급에서 실제 from/to 방향을 투영하고 ageTicks·과거 상태만 기존 등급으로 제한한다. 구형 관측의 빈 방향은 동일 키의 살아 있는 원본에서 읽되 저장된 관측·과거 일지는 재작성하지 않는다. 정렬한 segment 끝점은 호환용이며 이미지 방향을 추정하는 데 쓰지 않는다. 방향은 간선 발자국 회전으로만 표시하고 기록·툴팁의 방향 문구는 생략한다. EraseOwnTraces는 저장 위치가 아니라 통과 구간의 from/to 끝점으로 현재 노드 연결 여부를 판정하여 자기 흔적만 양 끝 저장 위치에서 제거한다. 끝점이 없는 구형 기록에만 현재 노드 저장 위치를 적용한다. 먼 구간의 테이블 참조·확장 필드와 상대 기록은 유지하며 자연 만료와 전체 삭제 이벤트는 유지한다. UI는 33×33 발자국 캔버스로 원본 투명 여백을 보정하여 실제 그림이 24×32 받침의 약 80%를 채우게 한다. 간선 중심선 위(옆 오프셋 0)에 속이 채워진 발자국을 표시한다. FootprintLayout은 크기를 줄이지 않고 33×33 캔버스와 24×32 받침을 고정하며 짧은 구간은 한 개부터 배치한다. 기본 보폭 30과 방향별 최대 32개를 유지한다. 노드 그림·라벨의 실제 크기·배율과 테마 육각 토큰의 96px 캔버스 안 76×66 그림 범위를 사용한다. 회전된 받침과 노드에 2 단위 여백을 둔 분리축 검사로 겹치는 구간만 제외한다. 여러 간선의 살아 있는 내 흔적과 발견한 상대 흔적을 동시에 유지하며 구간 없는 흔적은 기록으로 보존한다. 받침은 FootprintLayer/BackdropLayer 아래 알파 0.24 남색 스프라이트로 복제해 모든 발자국 뒤에 그린다. 표식·받침·최초 발견 반짝임은 동일 배율과 카메라 이동·숨김·세션 해제를 공유한다. 구형 원본 키/턴 필드·과거 일지는 보존하고 최초 live 시각 환산만 수행한다.

`FootprintPositions` checks overlap only against node records in the versioned public `nodeLayout`; numeric `schemaVersion` metadata is excluded from coordinate lookup.

`ExplorationJournalDomainLogic` records player-visible command/combat outcomes and individually discovered footprints inside the ActiveRun transaction. `PlayerRunStateClientProjectionSupportLogic` projects the player's journal and a privacy-filtered, non-expired footprint list. `ExplorationJournalPresenterLogic` owns the virtualized bottom log, paired hover handlers, map-camera-following footprint pool, and one-shot glow. The client never reads raw `run.traces` or resolves hidden rival positions. Strength display remains deferred; historical health and injury evidence are disclosed only at `DIRECTION_AGE_AND_INJURY`.

2026-09-11 검토: 발자국 회전은 네이티브 `UIRotation` 계약에 맞춰 `Vector3(0, 0, angle)`로 적용한다. 일지 갱신이 지연 스크롤 적용 전에 연속 도착하면 대기 중인 목표 위치를 이어받아 최신 기록 추적과 과거 기록 열람 위치를 보존한다. 보상 표시 이름이 빈 문자열이면 `templateId`를 표시한다. 탐험일지의 세 클래스는 역할 레지스트리에 등록하며, `ExplorationJournalFixtureLogic.Run`은 시작 시 자동 실행하지 않고 명시적 `RunDomainFixtures`에서만 집계한다. `tools/msw/tests/exploration/exploration_journal_regression.py`와 충성도 회귀 검사는 공용 `run_architecture_review.cjs`에 포함한다. 호스트의 Lua 실행·네이티브 테스트 더블 검증은 Maker 빌드·실제 Play 검증과 구분한다.

이어하기의 기록 UI 초기화는 `ScrollLayoutGroupComponent.VerticalScrollBarDirection` 공개 속성을 사용한다. 로컬 네이티브 정의에 남아 있는 `VerticalDirection` 별칭은 런타임에서 사용하지 않는다. `Bind`는 필수 엔티티·컴포넌트를 확인하고 이벤트 연결까지 성공한 뒤에만 `Grid`를 준비 완료로 공개하며, 중간 실패의 연결은 다음 시도에서 `ClearBindings`로 해제한다. 기록 `Sequence`도 네이티브 갱신이 성공한 뒤 확정하여 같은 스냅샷의 재시도를 막지 않는다. `ManualExplorationMapGraphPresenterLogic.SupportRender`는 기록 렌더·제목 갱신만 보호 호출로 분리한다. 이 영역의 예외는 `DE-JOURNAL RENDER_FAILED`에 실행 ID와 원인을 남기되 지도·가방·HUD, 미완료 활동 재개와 로딩 완료 처리는 계속한다. 핵심 지도 오류를 성공으로 처리하거나 기존 팝업 입력 잠금을 강제로 해제하지 않는다. 기존 일지 회귀에 공개 속성만 허용하는 스크롤 대역과 실제 이어하기 응답·렌더·Poll 호출 사슬 검사를 포함한다.

### 발자국의 과거 체력·부상 정보

2026-10-08 AI 전술: `ManualExplorationPartyDomainLogic.ResolveArrivalTraceIntel`은 최고 해석 등급에서 생성 당시 `health/injuryEvidence`를 플레이어·라이벌의 관측에 동일하게 복사한다. `RivalEncounterPolicyLogic.GetObservedTraceEvidence`는 유효기간·등급을 확인하고 구형 누락 상태는 미상으로 반환한다. `AutoExplorationTacticsLogic`은 관측과 자기 흔적만 읽어 추적/이탈/흔적 제거→매복→제한 대기 의도를 만들고 `AutoExplorationDecisionLogic.BtFootprintTactics`가 기존 이동·명령 경로로 연결한다. 목록 밖 조우는 페르소나 점수를 사용하며 숨은 상대의 현재 위치·HP·전력은 흔적에 보충하지 않는다. NPC 목표 재사용은 라이벌 관측이 있으면 무효화한다. 선택 필드 `autoStrategyState.traceTactics`의 누락만 보충하고 기존 전략·대기 작업·영수증·저장 버전을 유지한다. 상세 동작은 부록 06 공통 흔적 전술을 따른다.

2026-09-17 통과·제거·묶음 표시 계약: `ManualExplorationPartyDomainLogic.AfterPartyRelocated`는 선택적 `recordTrace` 인수 없이 모든 실제 노드 변경에서 도착 흔적과 `ResolveDepartureTrace`를 처리합니다. 후퇴의 별도 중복 호출은 제거했습니다. 전투 패배의 2노드 후퇴(`ExplorationCombatDefeatDomainLogic.RelocateDefeatedParty`, 2026-10-11)는 `AutoExplorationPathfindingLogic.RankTwoHopRetreat`가 고른 `viaNodeId`를 거쳐 `AfterPartyRelocated`를 두 번 호출해 인접 구간마다 발자국을 남기고, 경유 노드의 `visited`는 원래 값으로 되돌립니다. `ReduceOwnTrace`는 현재 노드의 자기 흔적만 단축하고 `SyncTraceLifetime`으로 기존 관측·파생 라이벌 흔적 정보의 수명을 동기화합니다. `REMOVE_ALL_TRACES` 이벤트도 같은 동기화 경계를 거칩니다. `ExplorationJournalDomainLogic.ProjectFootprints`는 `BuildLiveTraceIndex`의 원본 존재·만료를 기준으로 필터링하며 과거 관측 내용은 유지합니다.

노드 해석은 `RememberTrace`로 개별 발견을 저장한 뒤 변화가 있을 때만 `AppendTraceDiscovery`로 묶음 기록을 추가합니다. 클라이언트는 노드당 배지 하나·방향별 간선 띠 하나에 공개 관측들을 묶고, 툴팁과 `BuildJournalRows`에서 모든 설명을 펼칩니다. 길이가 긴 툴팁은 네이티브 높이 측정·마스크·스크롤을 사용하고 기록은 측정한 폭으로 가상화 행을 나눕니다. 빈 목록은 네이티브 `JSONEncode({})`를 호출하지 않지만 표식 해제는 수행합니다. 그래프의 공개 노드·간선 변경도 서명에 포함합니다. 관련 회귀는 기존 `tools/msw/tests/exploration/exploration_journal_regression.py` 안에서 실행하며 엔진 컴파일·실제 렌더링과 구분합니다.

흔적 생성 시 `ExplorationJournalDomainLogic.CaptureCondition`이 `condition.health`(HEALTHY/WORN/EXHAUSTED/UNKNOWN)와 `condition.injuryEvidence`를 저장합니다. 기존 HP 집계의 대원별 HP 비율 평균으로 70% 초과/30% 초과/이하를 분류합니다. `DIRECTION_AGE_AND_INJURY`에서만 `knownFootprints`와 탐험 기록에 대략적인 과거 상태를 공개합니다. 전력·정확한 HP·대원 정보는 공개하지 않습니다. 부상 징후는 노드 표식의 `BloodDrop`과 툴팁에 표시하며 간선에는 표시하지 않습니다. 생성 당시 정보가 없는 기존 흔적은 상태 미상입니다. 문구는 `ui.manual.journal.health.*`와 `ui.manual.journal.injury`를 사용합니다.

### 차원 침략 권위 경계

침략 시작 시 `SharedBossEncounterDomainLogic.WithdrawMainBossForInvasion`이 기존 RAM 복구 경계에서 일반 보스를 철수시키고 중앙 게이트를 개방합니다. 미확정 MAIN 준비는 취소하고 진행 중 전투는 중립 END로 종료하며, 기존 처치·보상·영수증은 보존합니다. 침식 오버레이가 우선하고 미침식 원래 보스 노드는 `BOSS_GATE`가 됩니다. `invasionNextSpreadTick`은 환경의 선택 필드로 40틱마다 자연 확산 1칸을 제한합니다. 구형 Run에서는 현재 틱+40만 보충하며 기존 침식·진행 기록을 유지합니다. 저장 키·스키마 버전·콘텐츠 ID는 변경하지 않습니다. 수동 차원 보스 준비는 공유/구형 대기 상태 모두 시간을 정지시키며 소환 결과의 REPLAY를 상위 명령으로 전달합니다. 휴식 포트 개방 시각은 기존 값을 사용합니다.

`DimensionalInvasionDomainLogic`은 런별 시작 판정·모서리 생성·침식 시각·확산·실패 전리품 소실을 소유합니다. `ExplorationRunQueryLogic.GetNodeForRun`은 불변 frozenNodeLayout 위에 침식 MONSTER 기능을 투영하고, 보스 생존과 무관하게 침식을 유지합니다. `ManualExplorationDimensionalBossDomainLogic`은 기존 행동 게이지와 무작위 배회를 사용합니다. 전용 몬스터 드롭은 `MonsterDropData`의 고정 5%/등급 수량을 읽고 battle key 중복 처리를 차단합니다. 보스 결정은 `ResolveDimensionalBossBattle`에서 1회 지급합니다. `SettlementLogic.BuildRewardCargo`는 invasionCargoLost를 모든 자원·전리품의 0% 보존율로 적용합니다. `ResourceExchangeApplicationLogic`은 기존 요청 bridge와 PersistenceUnitOfWork를 통해 파편 100개 차감·결정 1개 지급과 중복 적용 기록을 같은 Resources UoW로 처리합니다. `RequestExchangeDimensionFragments`는 Character bridge 정책에 등록되어 소유권·요청 제한·계정 직렬화를 거칩니다. 저장 실패는 파편·결정·중복 적용 기록을 함께 복구하며, 중복 요청은 현재 자원 버전을 반환합니다. `ManualProgressionCargoSupportLogic.ValidateSummaryV4Contract`는 파편·결정 자원 행을 허용합니다. 침략 처치는 일반 장비 추첨용 `rewardEligibleMonsterKills`에 더하지 않으며, 신규 Run의 차원 보스 경험치는 공유 처치 영수증의 자격 파티에 `DungeonExperienceLogic.RecordBoss`로 적립합니다. `defeatedByPartyId`는 보상 조건이 아닙니다. 구형 저장분의 단일 처치 파티 서술은 그 런에만 남습니다. 일반 보스 기여도와 장비 보상 자격은 변경하지 않습니다.

`SettlementLogic.ComputeCargoExperience`는 신규 cargo를 생성할 때 `party.exitCause == "ABANDON_RUN"`이면 보스 처치 경험치를 포함한 캐릭터 탐험 경험치를 0으로 확정합니다. 보스 기여도·처치 소유권은 보존하며, 다른 종료 방식의 `invasionCargoLost`나 보존율 0에 이 포기 규칙을 적용하지 않습니다. `EnsureSettlement`는 이미 생성된 settlement cargo를 재시도 때 그대로 재사용하므로 저장된 경험치를 소급 재계산하지 않습니다. 별도 COMPLETE 정산 정책인 계정 원정대 XP에는 영향을 주지 않습니다.

차원 보스의 예약 이동은 `ApplyMoveAndResolveCollision → StepDimensionalBoss → SupportAdvanceDimensionalBossStep → AdvanceUntilStop`으로 진행합니다. 충돌 처리자는 `ResolveAutoMonsterBattle`의 정상 결과만 수용하고 전투·보상 처리 오류는 그대로 반환합니다. Step은 이를 실패로 변환하여 상위 진행이 `USER_CHOICE` 성공으로 덮어쓰지 않게 합니다. 직접 전달받은 Run 작업 사본을 이 메서드들이 되돌리지는 않으며, 상위 명령은 실패를 성공 결과로 게시하지 않습니다. 최초 침략 생성 시 `DimensionalInvasionDomainLogic.Advance`가 충돌을 직접 호출하는 경로는 이 예약 이동 경로와 별개입니다.

최초 생성 경로에서도 `DimensionalInvasionDomainLogic.Advance`는 충돌 실패의 코드를 결과 테이블로 반환합니다. `AdvanceDungeonTick`·`PrepareActionGauge` 및 세 행동 선택자는 실패를 정상 대기나 배우 선택으로 바꾸지 않습니다. 행동 선택의 실패 테이블은 `AdvanceUntilStop`과 `SimulateFrozenSnapshotStep`이 배우 객체 사용 전에 판별합니다. 별도 진입점인 `UpdateEnvironment`와 수동 facade도 결과를 전달하며, `SupportApplyCommandCore`는 게이지 준비·보스 대기 틱·환경 갱신 실패를 즉시 반환합니다. 기존 `ApplyCommand`의 복사 후 성공 시 교체 방식이 실패한 생성/전투/명령 변경의 게시를 막습니다. 자동 실행은 해당 단계의 실패를 기존 batch/live 상위 실패 경로로 전달하며 이 하위 메서드에서 Run 사본을 복구하지 않습니다.

소환 데이터 누락은 두 경계에서 다룹니다. 새 콘텐츠 로드는 차원 보스 풀의 테이블·던전별 행·몬스터 참조·등급·기동력을 검증하고 전체 성공 후 게시합니다. 동결 snapshot은 과거 던전 ID를 보존하므로 현재 카탈로그와 다를 수 있습니다. 그 ID의 풀이 없거나 소환 노드를 찾지 못하면 `DimensionalInvasionDomainLogic.Advance`가 상태 생성 전에 `INVASION_SPAWN_DATA_MISSING`을 반환하며, 기존 틱·명령 오류 경로가 이를 전달합니다. 누락 콘텐츠를 추측해 복원하거나 다른 풀로 대체하지 않습니다.

공유 전투의 지도 복귀는 `PlayerRunStateSupportLogic.SupportAcknowledgeBattleReplay`가 소유합니다. 서버 시계가 확정한 노드로 wrapper와 현재 노드 타입을 갱신하고, 공용 종료 판정을 만족하는 플레이어만 기존 수동 정산 finalizer로 보냅니다. 대기 정지점은 로컬 소대의 교전 여부를 따르며 다른 소대의 전투나 이전 패배 종류로 플레이어 입력을 막지 않습니다. `SharedBossEncounterDomainLogic.TakeReplayChunk`는 시뮬레이션의 terminal과 업무 확정을 구분하여 미확정 END를 보류합니다. 보상 실패는 공용 참조 보존 RAM 복구를 사용하며 재교전 위치만 갱신하고 HP·영수증은 유지합니다. 발생 확률 설정·영속 스키마·ID는 변경하지 않았고 Maker 검증은 별도입니다.

`PlayerRunStateComponent.PublishSharedBossReplay`는 동일 식별자의 기존 세션 RAM 리플레이에 전달된 cue·terminal·victory를 먼저 보관하고 클라이언트로 전송합니다. 전투 화면 재진입은 이 기록으로 완료 상태를 복구하고 presentation 오케스트레이터가 terminal BEGIN의 승리 요약을 예약합니다. 공유 도메인은 다른 소대의 다음 라운드가 열려도 이전 combat ID의 종료까지 전달하여 전투 사이의 메시지를 분리합니다. 영속 리플레이 저장이나 접속 종료 후 탐험 재개는 추가하지 않습니다.

2026-10-14 공유 보스 cue 한도 수정: 전투별 `cueBudget.streamed`는 유한 리플레이의 1,024개 상한과 LIVE 전달을 구분한다. 실제 시청 중인 보스전은 피해·상태·연출·합류 SPAWN·END를 누락하지 않는다. `ReleaseUnobservedReplayCues`는 구독자와 플레이어 교전이 없는 전달 큐만 정리하여 NPC 선행 전투·재도전의 과거 cue가 계속 쌓이지 않게 한다. 지연된 END나 화면 개시 대기를 가진 구독자는 보존한다. 이미 전달한 내용은 기존 세션 RAM 리플레이가 소유하며, HP·RNG·원장·영수증·저장 키·체크포인트 버전은 유지한다. 구형 checkpoint의 생략된 stream 표시는 실행 시 보충한다. 저장 실패 시 `ExplorationCheckpointStorageLogic`는 기존 실패 반환·미게시 조각 정리 정책을 유지하면서 native 코드·전체 바이트·요청/성공 조각 수 또는 ACK 검증 실패를 로그로 남긴다.

검증: 관련 호스트 회귀 119개 통과, 신규 회귀의 장기전·미관측 기록·늦은 합류 3개는 수정 전 소스로 실패한다. Maker에서는 합성 스트림 3,200개와 실제 전투 코드의 NPC 선행 공격→플레이어 합류→1,700틱 진행(전달 cue 2,151개)에서 drop/degrade 0을 확인했다. 실제 저장 경로의 `CopyJsonSafe`를 거친 체크포인트 재로드는 HP·RNG·기존 NPC 기여도를 보존했고, NPC 포트 이탈 뒤 토벌에서는 플레이어 100%·제외된 NPC 0%와 전달 큐 해제를 확인했다. 이 검증은 독립 메모리 Run이며 운영 유저 데이터는 변경하지 않는다. 별도 테스트 계정 임시 조각 2개로 493,888바이트 native 저장·로드·삭제가 통과했다. 운영 로그의 `CHECKPOINT_SAVE_FAILED`에는 native 원인이 없으므로 당시 실패 원인과 원래 NPC의 정확한 이탈 사유는 미확정이며, 재발 시 새 저장/기여도 로그로 확인한다.

침략으로 철수한 MAIN 전투(`EXPIRED`, runtime winner `CANCELLED`)는 기존 END 이후의 커서로 terminal 청크를 재요청해도 `TakeReplayChunk`가 `CANCELLED/INVASION`을 보충한다. 보스 HP가 남았다는 이유로 `MONSTER` 패배로 바꾸지 않으며 보상·기여도·기존 영수증은 변경하지 않는다.

`PlayerRunStateComponent.ReceiveSharedBossReplay`는 기존 Entity의 `UIPresentationEvent`에 `Topic=REPLAY_TRANSPORT`, `Action=CHUNK`, `{runId,replayJson}`을 실어 전송만 맡는다. `ExpeditionPresentationUILogic`의 기존 LocalPlayer 구독이 `ExpeditionCombatSessionOrchestratorLogic.ReceiveSharedBossReplay`로 전달하고, 오케스트레이터가 LIVE/복구 재생의 run·bossInstanceId·combatId를 확인한 뒤 원래 replayJson을 CHUNK로 게시한다. 저장 컴포넌트가 화면/재생 전역을 직접 호출하지 않으며 새 영속 필드·DB 호출·이벤트 타입은 추가하지 않는다.

### 차원 침략 1회 테스트 예약

`ExplorationTestOverrideLogic`은 Maker 명령 `invasion`의 예약을 `Resources.nextExplorationInvasion`에 원자 저장한다(필드 누락은 미예약). 수동 출발은 ActiveRun·Resources, 자동 출발은 PendingJobs·Resources 기존 UnitOfWork에서 예약을 소모하며 `environment.testForceInvasion`에 고정한다. 자동 탐험은 동결 `environmentSnapshot`에도 기록해 재시뮬레이션에 유지한다. `DimensionalInvasionDomainLogic.Advance`는 Maker에서 첫 틱부터 강제 발동을 허용하고 기존 보스 생성·침식 처리를 공유한다. 출시 환경은 예약 명령과 강제 플래그 모두 무시한다.

### 현재능력·잠재력 별 렌더링

`CharacterAbilityStarPresenterLogic`은 `character.ability`·`potential`을 읽는 ClientOnly 표시 소유자다. 별 5개 각각에 바탕 윤곽, 잠재력 밖의 짙은 실루엣 `Unavailable`, 잠재력 윤곽 `Potential`, 현재능력 금색 `Current`를 둔다. `Unavailable`은 오른쪽에서 잠재력 경계까지만 채우고(`FillOrigin=1`) 나머지 성장 여지의 내부는 비워 둔다. 잠재력 윤곽은 회청색 틴트로 밝은 패널에서도 구분한다. 한 별은 20이며 채움은 1단위 연속값으로 계산한다. 대원 관리 갤러리·빠른 정보·상세, 탐험·리그 선택 카드와 상세, 이적시장 목록·상세, 영입 결과가 같은 소유자를 사용한다. 출전 DTO는 `character`를 함께 전달하고 선택 갱신은 별 배열 유무와 관계없이 `AbilityRating`을 갱신한다. 비어 있는 셀·상세와 영입 로딩은 이전 별을 숨긴다. 새로운 저장 필드·전투력 계산·서버 성장 규칙은 추가하지 않는다.

`PresentationAssetData`의 `UI.CHARACTER_ABILITY.GOLD`·`OUTLINE`과 `Assets/UI/AbilityStars/manifest.json`이 D3vBO 생성 자산을 연결한다. UIBuilder 적용기는 `author_character_ability_stars.cjs`, 호스트 회귀는 `character_ability_stars_regression.py`다. 기존 승급 별은 숨기고 승급차수 라벨도 표시하지 않는다(`Lv.N` 1~50이 차수를 함축).

호스트 표시·자산 보정·잠재력 밖 오른쪽 채움 회귀 14건을 통과했다. 잠재력 90의 마지막 반쪽, 현재능력 43·잠재력 77의 부분 경계, 잠재력 100 재표시 시 짙은 영역 제거를 포함한다. 앞선 로케일 회귀 9건과 영입 준비·실패·늦은 콜백 회귀 1건도 통과했다. 5개 UI의 `AbilityRating` 15곳·`Unavailable` 75개는 builder 검증 오류 0이다. Maker Refresh 이후 빌드 오류 0·경고 71이며 `OPEN_MANAGEMENT`의 전환 완료와 소유권 `MODAL/MANAGEMENT`를 확인했다. 그러나 별 컴포넌트 관찰 직전에 Play가 종료되어 수정 후 실제 렌더 상태 검증은 미완료다. 재개 시 같은 Navigate 진입 완료 뒤 잠재력 90의 다섯 번째 `Unavailable` 오른쪽 채움과 실제 대원 표시를 확인한다. `growth_facility_presentation_regression.py` 전체 실행의 기존 5건 실패는 새 별 의존을 제외해도 동일하게 재현됐다(조회 소유권/Refresh 포트 3건, 화면 종료 정리 기대 2건). 이 테스트를 통과한 것으로 기록하지 않으며 이번 별 표시 범위에서 관련 게임 로직을 변경하지 않았다.

### 치료소·스카우트 시설 분리 (2026-09-14)

시설 관리 탭은 치료소로 대체한다. 치료소는 5개 고정 슬롯을 제공하며 빈 슬롯의 + → 대원 목록 → 선택 → 무료 등록·치료 시간 확인 → 확인 순서로 중상 치료를 등록한다. 슬롯별 치료 상태·남은 시간·완료 수령·취소를 제공하며 서버도 동시 5명과 중복 대원·슬롯 점유를 검증한다. 스카우트 확률·잠재력 구간·성장 선호는 스카우트 탭에 표시한다. 스카우트·치료소 각각 우측 하단 업그레이드 버튼을 제공하고 팝업에서 현재→다음 레벨 효과(스카우트: 슬롯·시간·고잠재 확률·성장 선호, 치료소: 치료 시간·즉시완료 할인)와 보유/필요 재료 및 시설 포인트(Lv5→6부터)·필요 원정대 레벨(Lv5→6부터 10·20·30·40·50)을 확인한 뒤 강화한다. 하급·중급·상급 광석은 창고 > 재료에 표시한다. 마나석 3종은 탐험 정산 시 메소로 환산하므로 창고에 표시하지 않으며, 기존 지갑 보유량은 로드 마이그레이션에서 보상 없이 0으로 정리한다. 승급은 1~4차 각각 3·6·9·12시간 대기하며(승급 중 대원은 정비·탐험대원 선택 화면에 '승급중'으로 표시), 승급을 시작하면 완료 수령 전까지 취소할 수 없으며 소모 재화는 환불하지 않는다. 시간가속기(원정대 토큰 상점 2,000토큰, 차원결정 상점 2개) 1개로 진행 중인 승급 또는 스카우트 1건을 즉시 완료한다. 시설 화면의 교관 해제는 제거한다. 승급 인장·초월 핵은 신규 지급·천장 보정·시설 표시를 폐지하고 과거 저장 필드만 호환용으로 보존한다. 승급은 메소와 던전 파밍 재료(MAT_*_ESSENCE 계열)를 사용한다.

성장·시설 표현은 서버 거래와 분리된다. `CharacterGrowthPresentationLogic`은 `PostSettlementGrowthQueueLogic`이 성장 확정 전후로 수집한 기본 스탯과 오퍼 레벨을 받아 아바타·숫자 릴·스프라이트 육각 그래프를 표시한다. 성장 큐는 `RequestLoadCached`와 `ResolveLevelUp` 호출 전에 각 요청 ID를 소유하고, 같은 `clientActionId`의 응답만 대기 상태와 스냅샷을 소비한다. `SkillChoiceUILogic`은 같은 화면의 오른쪽 영역만 기존 스킬 선택 경로로 전환하고 다른 모드 진입 시 원래 배치를 복구한다. 습득·거절·은퇴 응답은 제출 ID·작업·방문·대원·offer·화면이 모두 일치할 때만 소비하며, 닫기·새 방문·세션 종료는 기존 소유권을 무효화한다. 대기 중 중복 제출을 막고 실패 응답 뒤 입력을 복구한다. `FacilityProgressPresentationLogic`은 `FacilityManagementUILogic`이 요청 ID로 일치시킨 성공 응답의 전후 시설 레벨만 사용한다. 영입은 공개 세대 번호·준비 제한 시간으로 늦은 외형 콜백을 차단한다. `ExpeditionMaintenanceLifecycleSupportLogic`은 방출 견적의 이름과 성공 응답의 `releasePayout`을 보관하여 작별 확인 → 이적자금 안내를 표시하며 추가 지급 RPC를 보내지 않는다. 성장 큐의 `DecodeRecoverySnapshot`은 소유한 응답의 decoder 예외를 유한 복구 조회로 연결한다. 확정된 Snapshot 이후 요약 전달 예외는 `StopUnconfirmedRecovery`로 표시만 종료하며 성장/정산 명령을 재실행하지 않는다. 복귀 Navigate·안내 실패도 남은 owner 정리를 건너뛰지 않는다.

치료소 구현 소유권은 다음과 같다. `FacilityManagementUILogic`은 기존 SCOUT/ALL 모드와 조회·응답을 유지하며 `FacilityClinicUILogic`이 치료 슬롯·성장 선호 연결·시설 업그레이드 팝업을 표시한다. 두 부품(`FacilityClinicUILogic`, `FacilityManagementLifecycleSupportLogic`)은 화면 본체를 이름·타입으로 모르며, 본체가 `Install`로 넘긴 컨텍스트(엔티티·getter/setter·콜백)만 쓰고 표시 문구는 `FacilityManagementPresentationPolicyLogic`의 순수 함수를 쓴다(순환 해소 P4). 버튼 연결은 본체 `WireFacilityControls`가 소유한다. `ClinicSlotPolicyLogic`은 서버와 클라이언트가 공유하는 5슬롯 점유 정책이다. 치료 시작 Application은 지정 슬롯을 검사하고 비용과 `clinicSlotIndex`를 같은 UoW에 저장한다. 무료 치료 비용은 `{ schemaVersion = 1 }`로 생성해 네이티브 JSONEncode의 중첩 빈 테이블 오류를 피하며, 재화 원장은 이 메타데이터를 비용에서 제외한다. 선택창은 정비 카드 템플릿을 재사용한 5열 GridView로 경상·중상만 표시하고, BuildFacilityJson은 이 대원들의 renderAppearance를 함께 제공한다. 기존 시설·작업 패널은 숨겨진 호환 구조로 남으며 사용자 진입점은 치료소다. 팝업은 같은 화면 내부에서 열고, `UIScreenDismissLogic`이 바깥 화면 복귀보다 내부 팝업 닫기를 먼저 처리한다.

테스트 예약은 `ExplorationTestOverrideLogic`이 소유한다. `ArmInvasion`은 Resources의 1회 예약을 저장하고, `ConsumeInvasion`은 수동·자동 출발 UoW 안에서 예약을 해당 탐험의 고정 환경으로 옮긴다. `DimensionalInvasionDomainLogic`은 Maker에서만 첫 진행 틱 강제 발동을 적용한다. 출발 저장 실패의 예약 복원과 이미 진행 중인 탐험의 환경 불변성을 유지한다.

### 운영 관리 화면

운영 요청의 실패·지연 처리는 공통 요청 ID 시계(`AdvanceRequestTimeout`, 읽기 호환 어댑터 `AdvanceReadTimeout`)를 사용한다. 상세·감사의 명시 실패도 화면의 대기 표시와 페이지 이동 대기를 끝내며, 확정 권한 상실은 기존 계정 행을 지운다. 미리보기는 30초 만료 후 승인을 폐기하고 재검토를 허용한다. 미리보기·작업 상태·연결 설정 상태·경제 제한·내보내기의 중복 클릭은 진행 중 요청을 합쳐 DB 조회를 추가하지 않는다. 페이지 이탈은 해당 응답의 표시 소유권을 무효화한다. 계정 목록·상세의 진행 중 물리 요청 ID는 응답/만료까지 유지하여 재진입 중 중복 읽기를 막고, 권한 확인 중 지원 계정 딥링크는 유지한다. 운영 화면의 정식 빌더는 기존 `repairOperator`와 마지막 단계의 `applyDataFreshness`를 호출한다. freshness 추가 함수의 임시 사본 재생성·멱등성 검사는 기존 UUID/배치를 보존하며, 전체 과거 재생성 파이프라인의 엔티티 추가·변환 직렬화 차이까지 무변경으로 검증한 것은 아니다.

`OperatorAssetActionUILogic`의 요청 ID는 작업 종류·대상·서버 `previewId`에 묶인다. 같은 승인 재확인은 같은 ID를 유지하고 새 승인은 같은 대상이어도 새 ID를 발급한다. 자산 변경 응답이 45초 동안 없으면 `UNCONFIRMED`로 표시하지만 원요청·전송 내용을 유지하고 추가 자산 제출을 막는다. 폼·재개·취소는 45초 후 화면 대기를 해제하며 자동 재전송하지 않고, 늦은 결과의 상관 ID를 최대 16개 보관한다. 늦은 변경 결과는 제출 당시 페이지 버전이 달라졌으면 현재 화면을 바꾸지 않고 결과 기록과 안내만 갱신한다. 서버 계정 업무 예외도 이미 응답하지 않은 운영 요청에 `OPERATOR_RESULT_UNCONFIRMED`를 반환하며 기존 저장 차단·권한 검사·영수증을 유지한다. 이 예외 응답은 클라이언트 피드백 전용이며 저장되는 관찰 통계를 추가하지 않는다. 네이티브 Maker 실행·실운영 DB 검증은 이 코드 회귀 검사와 구분한다.

2026-10-02 조회 복구: `OperatorPlayerManagementUILogic`의 계정 목록·상세·감사와 `OperatorWorkspaceUILogic`의 사건 목록/상세·일괄 작업 목록·감사 상세·경제 제한·작업 상태·우편 전달 상태는 `OperatorWorkspaceViewSupportLogic.AdvanceReadTimeout`으로 요청 ID별 대기를 측정한다. `OPS_UI_ACCOUNT_TIMEOUT_SECONDS`(현재 30초)를 넘기면 읽기 ID를 무효화하고 수동 재조회를 허용한다. 기존 목록·선택 계정과 변경 요청 ID는 보존하며 자동 지급·회수·복원 재전송은 하지 않는다. 화면을 떠난 감사 상세 응답은 방문 번호와 페이지를 확인해 버린다. 계정 내보내기의 기존 15초 상한은 유지한다. [운영 작업 목록 점검](../Archive/Operations/20261008/Reviews/2026-10-02/Operations_Admin_Worklist_Audit.md)에 로컬 검사와 Maker 미검증 범위를 기록한다.

운영 조회 안정성: 운영 RPC 24개는 RunOperatorRequest → RunQueuedRequest의 계정 FIFO·요청 한도와 원래 상관 ID의 실패 응답을 유지한다. 계정 목록·선택 계정의 일반 상세만 열린 정식 운영 화면에서 약30초마다 AUTO로 갱신하며 읽기는 한 번에 하나다. 일반 진입·검색/정렬·분류·페이지 이동은 REUSE, 명시 새로고침은 FORCE다. 실패·부분·갱신 보류는 기존 행/페이지·성공 시각·세대를 유지한다. 다른 검색은 같은 정확한 검색의 공개 캐시만 복원하며, 방문/페이지 버전/검색/대상/분류/요청 ID가 다른 응답은 캐시 변경 전에 거절한다. 확정 권한 거절은 공개 캐시·선택·상세·승인을 모두 비우고, OPERATOR_AUTH_UNAVAILABLE는 이전 표시를 보존하되 서버 권한을 대신하지 않는다. 사건·감사·작업·카탈로그·초안·내보내기에는 새 주기 조회를 추가하지 않고 변경 작업을 자동 재전송하지 않는다.

`OPEN_OPERATIONS_ADMIN`은 `OperatorWorkspaceUILogic`의 왼쪽 업무 탐색과 오른쪽 작업 영역으로 연다. 운영자 화면 클래스는 `OperationsAdminUILogic` → `OperatorWorkspaceUILogic` → `OperatorPlayerManagementUILogic` → `OperatorWorkspaceViewSupportLogic` 한 방향으로만 부르며, 아래 클래스는 위 클래스가 `Install`로 넘긴 컨텍스트(getter·콜백)만 쓴다(순환 해소 P4). `ui-parts-v1`의 Blue Soft Volume 테마와 전용 작은 헤더를 쓰며 기본 페이지는 5행 계정 표다. 진입 시 `EnsureChromeOrder`가 사이드바·헤더 배경을 뒤로, 탐색·닫기 버튼과 확인 팝업을 앞으로 정렬해 Maker 재가져오기 순서에 따른 가림을 막는다. 계정/이력/템플릿/보상 작업은 `PageHost`, 이벤트/예약 공지/기능/전체 우편은 `OperationsAdminUILogic`의 목록·편집기 중 하나만 표시한다. 편집 확인은 고정된 typed fields를 `ExecuteOperatorForm`에 전달하며 일반 업무에서 콘솔로 이동하지 않는다. 전체 우편은 제목·본문·보관 기간을 확인한 템플릿과 발송 ID를 별도 전달한다. 예약 공지 순서는 시작/종료/간격/표시 시간/우선순위/본문이며, 새로고침은 권한과 운영 스냅샷을 다시 읽는다. 선택 계정 보상은 준비 결과의 작업 ID·revision으로 실행/일시 정지/상태 조회하고 작업 이력에서 재진입한다. 계정코드 정확 검색과 원정대명 포함 검색, 필터, 정렬, 이전/다음은 `OperatorPlayerDirectoryLogic.List`의 고정 `querySnapshotId`와 스캔 커서·완료 후 페이지 커서를 사용한다. 첫 스캔 중에는 `SCAN_IN_PROGRESS`와 SCAN 커서로 제한된 단계를 이어가며 실패를 확정 빈 결과로 표시하지 않는다. 처음 확인된 일부 행은 PARTIAL/성공 시각 미확인으로 표시할 수 있다. 정상 완료한 actor/query의 PAGE 스냅샷은 불변이며, 전체 갱신이 STALE/PARTIAL이거나 정상 스냅샷을 가진 LOADING 중이어도 같은 세대의 명시 REUSE PAGE로 이동할 수 있다. 실패한 FORCE/AUTO의 첫 페이지는 현재 뒤쪽 페이지를 덮어쓰지 않는다. 행을 누르면 `OperatorPlayerDetailLogic` 분류 표로 본문이 바뀌고, 첫 행을 자동으로 열지 않는다. `OperatorPlayerManagementUILogic`은 `SnapshotId`를 `SnapshotProfileCode`와 함께 저장하고, 요청 계정이 같을 때만 재사용한다. `SNAPSHOT_EXPIRED`는 이전 표시를 유지한 채 목록은 낡은 커서/이력을 비우고 첫 페이지 REUSE로, 상세는 빈 스냅샷으로 최대1회 복구한다. 재만료·폐기된 소유권은 반복 복구하지 않는다. 로컬 이전/다음도 각 배치의 요청 커서·스냅샷·메타데이터를 함께 복원한다. 화면 종료는 이전 응답 소유권을 버리며 물리 읽기는 응답/만료까지 합친다. 회수는 수량·사유를 적은 뒤 `PreviewOperatorAssetAction`의 영향 계산을 보여주고 `player-commit-` 형식의 고정 `clientActionId`로 확정한다. 미리보기 표는 속성 테이블이라 항목을 넣은 뒤 테이블 전체를 다시 저장한다. 감사 키가 비어 있으면 없는 기록으로 보고 새 회수 기록을 쓴다. 검토에 없던 탐험 종료나 장착 해제가 실행 직전에 필요해지면 `REVIEW_REQUIRED`로 되돌린다. 개인 보상 검토는 일반 우편 기능이 꺼져 있으면 `GENERAL_MAIL_DISABLED`로 승인을 만들지 않고 운영 설정 경로를 안내한다. 일반 우편 플래그는 Maker에서도 실제 설정을 따른다. 개인 보상은 ProfileCode로 수신자를 확인하고 운영 스냅샷의 `mailAssets` 아이콘 목록에서 선택한 품목·정수 수량을 서버 `MailAttachment`로 다시 구성한 뒤 미리보기에 고정하여 `QueueFrozen`으로 보낸다. 에너지는 운영 우편의 별도 `energy` 필드로 전달하고, 우편 수령·Resources 쓰기·CLAIMED 영수증의 기존 원자적 저장 경계에서 지급한다. 리그 진행권(2026-10-10)도 같은 방식으로 최상위 `leagueTicket` 필드로 전달하며, 그 수량이 든 우편을 수령할 때만 `GeneralMailLogic.Claim`/`ClaimAll`이 League 도메인을 같은 작업 단위에 넣어 `ticket.balance`에 더한다(보유 상한으로 깎지 않음). `ClaimAll`은 yield하는 캠페인 읽기 뒤의 우편함으로 League 포함을 정하고, 포함하지 않은 작업 단위에서 진행권 우편을 만나면 `MAIL_STATE_CHANGED`로 롤백한다. `PersonalMailDeliveryLogic.DeliverFrozen`은 같은 소유자의 `LoadFrozenPayload`(yield) 뒤에 작업 사본을 만들고 `StageFrozenPayload`(동기)로 쌓는다. 운영 발송의 `StageFrozen`도 이 수신 적용 경계를 재사용한다. 이전 스냅샷의 템플릿 경로와 전체·일괄 우편 템플릿은 계속 지원한다. Maker도 실제 운영 플래그와 명부의 업무별 권한을 따른다. 운영 화면과 보상·회수·예약 기능은 기본 활성이고 명령어 콘솔은 Maker 플레이의 운영자 계정에게만 허용한다. 라이브에서는 콘솔 설정과 관계없이 차단한다. 자산 복원은 작업·소유자·효과 종류가 일치하는 원 회수의 `RECLAIM` 영수증을 검증하고 그 영수증의 실제 회수 수량·장비 스냅샷으로 미리보기와 실행을 구성한다. 과거 미리보기의 INTENT 스냅샷은 복원값으로 사용하지 않는다. 복원 바인딩은 작업 ID를 고정할 뿐 완료 증거가 아니다. 미완료 복원은 같은 ID로 계정 작업 경계 안에서 재시도하고, `RESTORE` 영수증이 확인되면 자산은 다시 더하지 않고 결과 감사만 확인·보완한다. 영수증 조회 실패를 미완료로 간주하여 재지급하지 않는다. 장착·탐험·자동 탐험·보상과 탐험에 소모한 에너지는 복구하지 않는다. 운영자가 직접 회수한 에너지 수량은 원 RECLAIM 영수증을 근거로 기존 복원 경계에서 되돌릴 수 있다. 운영 이력은 실행 운영자의 `opsadm` 원장을 작업 단위로 읽고, 상세는 INTENT와 RESULT를 함께 보여 준다. 이벤트·공지·플래그·제한·즉시 공지는 `ExecuteOperatorForm`이 기존 명령 권한과 감사를 그대로 호출한다. 계정 내보내기는 페이지 요청을 1.1초 간격으로 제한하고 15초 무응답이면 읽기 대기를 해제해 현재 복사 내용을 유지한 채 재시도할 수 있다. 역할 변경 대상은 UserId가 아닌 ProfileCode 또는 self이며 활성 SECURITY_ADMIN 권한과 명부 검증을 요구한다. SECURITY_ADMIN·SECURITY_REVOKE 및 추가 승인 대기 결과를 화면에서 안내한다. 고급 콘솔과 테스트 도구는 도구 페이지에만 있다. 화면 작성의 단일 기준은 `tools/msw/builders/patch_operations_admin_ui.cjs`다. 구 계정/표 패치는 이 빌더로 위임한다. 진단용 `accountinspect`와 저장 키 범위는 `Docs/Operations/Account_Inspection.md`를 따른다. 도구 페이지의 `계정 초기화`는 `PageHost/ResetPage`(`OPS_ACCOUNT_RESET`)를 열고 `OperatorAccountResetUILogic`이 대상 ProfileCode·영역 체크박스·사유·ProfileCode 재입력 확인을 처리한다. 워크스페이스는 `SetVisible`/`Enter`로 한 방향만 호출하며, 진입·복원마다 체크와 승인을 비운다. 서버 측은 `OperatorAccountResetLogic`(작업·로그인 훅·백업·공유 정리)과 `OperatorAccountResetScopeLogic`(영역 해석·도메인 변환·시장 정리)이며, `OperatorOperationLogic`의 재개·취소와 `OperatorOperationRecoveryLogic`의 로그인 복구·힌트는 RESET 작업을 이 클래스로 넘긴다. 계약은 `Docs/Operations/LiveOps_Console.md` §계정 초기화.

`OperatorPlayerDirectoryLogic.List`는 공통 JSON 봉투 검증 뒤에도 필터 컨테이너·원소·필드 타입을 별도로 검증한다. 잘못된 필터는 조회를 시작하기 전에 `ARGUMENT_INVALID`로 반환하여 요청 큐의 예외 처리와 계정 저장 차단으로 번지지 않게 한다. 필터 생략·빈 배열과 정상 숫자/문자열 조건, 권한·페이지 커서 정책은 유지한다. 공통 요청 큐의 불확실 상태 저장 보호를 완화하지 않는다.

계정 표의 접속 상태는 저장 요약과 분리한 `RequestOperatorPlayerPresence` → `OperatorPlayerPresenceLogic`의 읽기 전용 조회다. 현재 보이는 다섯 행을 진입/페이지 변경 때 조회하고 응답 후 30초마다 갱신한다. 게시 환경에서는 MSW `GetWorldInstanceInfoPagesAsync`의 모든 페이지를 `MoveToNextPageAndWait`로 읽고 `OperatorPresenceEvent`를 모든 인스턴스에 보내 각 서버의 `UserService.GetUserByProfileCode` 관측을 모은다. 확인된 양성은 `ONLINE`, 목록 조회·전송·모든 대상 서버 응답이 성공한 음성만 `OFFLINE`, 실패나 응답 누락은 `UNCONFIRMED`다. 8초 대기·256개 인스턴스·동시 16개 요청 상한은 `OperationsPolicyData.OPS_PRESENCE_*`에서 검증한다. Maker에서는 출시 전용 API를 호출하지 않고 현재 인스턴스만 조회한다. 결과 전달 직전 ACCOUNT_READ·기능 플래그·동일 플레이어 엔티티를 다시 확인하며 방문/목록/표시 구간/요청 ID가 달라진 UI 응답은 폐기한다. DB 재스캔·접속 상태 저장·계정 세션 소유권·lease/TTL·서버 장애 판정은 추가하지 않으며 게임 변경 권한의 근거로 사용하지 않는다.

작업 단위 감사 목록은 `OperatorAccountAuditStorageLogic.List`가 태그의 전체 페이지를 확인한 뒤 INTENT·BIND·RESULT를 합쳐 필터링한다. 먼저 읽은 단계만으로 확정 행을 반환하지 않으며, 스캔 중에는 다음 커서를 유지한다. 작업 시각은 기존 규칙대로 INTENT 시각을 우선한다. 스캔 완료 후 결과는 최대 25행씩 반환하고, 남은 결과까지 모두 전달한 응답에서만 `enumerationComplete=true`와 빈 커서를 보낸다. 원본 단계별 조회는 기존 스트리밍 방식을 유지하며, 페이지 읽기 실패는 같은 커서로 재시도한다.

회수 결과의 복구는 `OperatorOperationLogic.CopyResult`가 작업·효과·대상·운영자가 일치하는 `RECLAIM` 영수증을 검증한 뒤 실제 회수 전후 값과 장비 스냅샷을 사용한다. 대상 저장 직후 중단되어 작업 본문에 이전 미리보기만 남아 있어도 그 값을 실제 결과로 복사하지 않는다. 감사 저장 뒤 작업 완료 저장만 실패한 경우에는 `EnsureReclaimAudit`가 기존 원장의 식별자와 실제 변경 내역을 대조해 같은 결과를 재사용한다. 기록 시각·JSON 키 순서 차이로 불변 원장을 다시 쓰지 않으며, 조회 실패나 다른 변경 내역은 성공으로 인정하지 않는다. 주기적 감사 재시도도 같은 경계를 사용하고 기존 원장은 덮어쓰지 않는다.

운영 회수의 로그인 복구와 인스턴스 간 힌트는 `PlayerDBManagerComponent.RequestReady`를 기준으로 실행 시점을 구분한다. 로그인 훅은 요청 개방 전에 처리하고, 온라인 힌트는 준비 완료·퇴장 전 대상의 `ExecuteOnline` → `RunAccountOperation` 경계로 전달한다. 저장 조정자는 준비 상태를 소유하지 않고 작업·쓰기·퇴장 상태를 관리한다. `OperatorAccountFieldCatalogLogic.AssetPolicy`는 메소·모든 저장 지갑 항목·적재 아이템·등록 스킬석·고유 장비·에너지의 회수를 허용한다. 과거 지갑 품목 금지 목록은 제거하며, 스킬석은 원장의 동적 접두사와 MonsterSkill/SkillDefinition 카탈로그로 확인한다. 수량 한도와 품목별 권한·실행 직전 보유량 검증은 유지한다.

우편 장비 첨부는 `MailCatalogLogic.FindInvalidEquipmentAttachment`가 연속 배열·행/ID 타입·장비 카탈로그 참조를 검사한다. 템플릿 후보 로드와 `GeneralMailLogic.GrantAttachment`가 같은 검사를 사용하며, 지급 경계의 실패는 `MAIL_ATTACHMENT_EQUIPMENT_INVALID`를 반환한다. 단건·일괄 수령은 기존 UoW로 자산과 수령 상태를 원복한다.

우편 응답의 `requestId`·`source`는 `GameRequestBridgeSupportLogic.StampMailboxResponse`가 JSON 객체를 검증한 뒤 없는 최상위 필드만 원문에 추가한다. MSW의 `JSONDecode`가 빈 `[]`·`{}`를 모두 빈 Lua 테이블로 반환하여 재인코딩 시 `LuaTableToJsonType.UnknownType`가 발생하므로 우편 본문 전체를 decode→encode하지 않는다. 일반 우편과 거래 우편의 조회·읽기·단건/일괄 수령 응답이 이 경계를 공유하고, 거래 우편 RPC의 별도 재인코딩도 제거했다. 실패의 빈 본문에는 상관 ID만 제공하여 원래 오류 코드를 유지한다. 잘못된 성공 JSON은 `MAILBOX_PAYLOAD_INVALID`, 기존 요청 ID·source 충돌은 `MAILBOX_RESPONSE_IDENTITY_INVALID`로 반환한다. 저장 JSON·배송 ACK·지급 영수증·계정 작업 보호와 일반 우편 활성 여부는 운영 플래그를 따르며 2026-10-01 CSV 기본값은 활성으로 변경했다.

`MailboxUILogic.ResetSession`은 방문별 요청 소유권과 함께 목록·선택·첨부를 비운다. 재진입·GENERAL/MARKET 전환 후 새 조회가 성공하기 전에는 읽음·수령을 허용하지 않는다. `CanSendMailboxAction`은 현재 방문·분류의 미완료 요청이 하나라도 있으면 읽음·단건/일괄 수령을 막고, `TrackMailboxRequest`의 재렌더는 버튼 컴포넌트를 비활성화한다. 선택 변경·언어 재렌더도 이 상태를 유지한다. 현재 요청의 실패 응답을 소비하면 기존 목록을 다시 렌더하여 읽음·수령 재시도를 복구하며 오류 문구를 유지한다. 이전 방문의 응답과 중복 응답은 계속 무시한다. 화면 종료·분류 변경은 이미 서버로 전달된 지급을 취소하지 않는다.

후속 우편 리뷰의 로컬 회귀는 UI 상태 9·JSON 응답 10·사본/수령 8·캠페인 회수 13·개인 배송 ACK 43건, 총 83건을 통과했다. 캠페인 회수 테스트는 실제 저장 의존성의 도메인 식별자를 로드하고, 저장 중에는 미완료 회수 표시를 유지하다 계정 작업을 확보한 뒤 회수·저장하는 현재 계약을 검사한다. 개인 배송 테스트는 없어진 `MaxMailboxEntries` 대신 운영 정책의 `MAILBOX_ENTRIES_MAX`로 용량을 제한하고 필수 캠페인 로직을 로드한다. 판정 기준을 낮추거나 제품의 우편 저장·지급 코드를 변경한 것이 아니다. 수정 후 Maker 빌드 오류 0은 확인했으나 Play 요청 뒤 실행 컨텍스트가 없어 새 UI 동작의 실제 화면 검증은 미완료다. Maker가 Play를 유지하는 환경에서 `Navigate("OPEN_MAILBOX", "")`의 전환 완료·화면 소유권을 확인한 뒤 탭 전환·실패 복구·연타 차단을 재검증한다.

우편 JSON 회귀 10건과 기존 사본·수령·저장 실패/재시도 회귀 8건을 통과했다. Maker에서 수정 전 비활성 일반 우편의 빈 배열 재인코딩 오류를 재현했고, 수정 후 빈 일반·거래 우편과 기존 저장 우편 6건의 변환·저장 원문 보존 및 실제 `DispatchRead` 호출의 pcall 성공·`accountReady=true`를 확인했다(응답의 `FEATURE_DISABLED`는 유지). 서버 검증에 사용한 빌드 오류 0·경고 68, 해당 실행 오류 0이다. `OPEN_MAILBOX` 전환 완료는 확인했지만 다른 Maker 작업의 화면 전환·Stop이 섞여 전환 이후 UI 내용 검증은 완료 근거로 쓰지 않았다. 실제 보상 수령·운영 우편 발송을 실행한 검증과 구분한다.

### 탐험 정산 기록 표시 (2026-09-14)

RunHistoryPresenterLogic은 OPEN_RUN_HISTORY → Headquarters REPORT 진입 후 GetRunHistory 응답을 최신순 목록과 스크롤 상세로 표시한다. RunHistoryComponent.ReplaceData는 기존 최대 20건 제한과 저장 코덱 기준 바이트 제한(도메인 경고선 warnBytes, 무효 시 maxBytes)을 함께 적용하며, 오래된 기록의 리플레이 삭제는 커밋 후로 예약한다. 정산 저장 실패 시 원본 payload와 삭제 예약도 원복한다. 서버 SettlementRewardSupportLogic.BuildHistorySummary가 기존 정산 기록 쓰기에 표시용 summary를 동봉하고, 클라이언트는 summary와 모든 reportFacts를 사용한다. 옛 기록은 summary가 없어도 표시하며 누락 정보를 생성하지 않는다. 신규 대원 이름은 저장 당시 이름으로 부상/레벨업 문구에 치환한다. 화면 구성은 patch_run_history_ui.cjs, 문구는 LocaleAdventureData의 ui.runhistory.*가 담당한다.

수동 재생 아카이브 조회는 `ExplorationSettlementServiceLogic.LoadManualReplay`가 소유한다. Bridge의 호출자 인증과 사용자별 저장 조회 뒤, 스키마·배치 지문이 정상이어도 본문 `runId`가 요청과 다르면 `MANUAL_REPLAY_ID_MISMATCH`로 게시를 거절한다. 배치 지문은 탐험 식별자를 포함하지 않으므로 이 결합은 응답 생성 경계에서 확인한다. 실패 조회로 정산·기록·저장 원문을 바꾸지는 않는다.

수동 재생 본문의 저장 표현은 `ExplorationSettlementServiceLogic.BuildCompactManualReplay`가 고른다. 선택 후에도 300,000바이트를 초과하는 기록은 `SaveLargeManualReplay`가 기존 불변 체크포인트 저장에 분할한 뒤 `MANUAL_REPLAY_CHECKPOINT_1` 소유 기록을 게시한다. 기존 본문 재사용, 불확실한 ACK 후 읽기 확인, 조각 실패 시 게시 금지와 기존 plain/packed 읽기 호환을 유지한다. 삭제 예약은 `DeleteManualReplayArchive`를 거쳐 조각 삭제 성공 뒤 소유 기록을 지운다. 평문 Packed8191과 `PersistenceRecordShapeCodecLogic.EncodePackedRecord`의 무손실 구조 사전 포장 중 작은 쪽을 쓰되, 구조 사전은 복원 결과가 원본과 같을 때만 채택한다. 복원은 코덱 Logic의 `DecodeManualReplay` 한 곳에서 수행하며 게임 조회와 운영 문의 조회가 같은 경로를 쓴다.

자동→수동 인계는 `PendingJobSupportLogic`이 만든 `auto:<guid>`를 `TakeOver`·`BuildRun`을 거쳐 그대로 유지한다. 수동 아카이브 조회도 이 접두사와 비어 있지 않은 단일 식별자를 허용하므로, 인계된 실행의 저장본과 정산 재시도의 기존 본문 확인에 같은 ID를 사용한다. 다른 콜론 접두사·빈 접미사·중첩 콜론은 거절하고 사용자별 저장 경계와 본문 ID 대조는 유지한다.

`SaveManualReplayArchive`는 저장 실패 결과를 받으면 같은 `runId`의 기존 본문을 `LoadManualReplay`로 확인한다. 선행 아카이브 저장 후 정산 commit이 실패한 재시도에서도, 읽기 검증을 통과한 기록은 재생 가능으로 유지한다. 조회 오류·해석 예외·스키마/실행 ID 불일치에는 원래 저장 오류를 반환한다. `ClaimManual`과 마지막 `UPDATE_HISTORY` 단계는 이 확인 결과를 함께 반영하고, 정산 commit 실패 시 두 aggregate의 변경을 기존 UoW로 복원한다.

`ClaimManual`은 소유자·실행 상태 검증을 통과한 비중복 정산에서, 새 퇴거 예약을 만들기 전에 기존 `pendingReplayDeletes`를 처리한다. 기록 화면을 열지 않아도 이미 저장된 퇴거가 정리되며, 예약 해제는 현재 정산의 RunHistory commit에 함께 포함된다. 삭제 실패는 해당 예약을 유지하고 예외는 정리 전 payload를 복원해 정산을 계속한다. 뒤의 정산 저장이 실패하면 UoW가 예약을 복원하므로, 이미 지운 본문은 다음 시도의 NotFound 멱등 처리로 정리한다. 새 퇴거 예약은 현재 commit 이후의 정산 또는 기존 기록 조회에서만 삭제한다. 장기 삭제 장애의 예약을 버리거나 저장 한도를 늘리지는 않는다.

RunHistory의 저장 형식은 `RUN_HISTORY_ROWS_1`이다. 공용 `PersistenceTextKeyCodecLogic`은 TEXT_KEYS_1의 68개 고정 별칭을 재사용하며, 반복 행 설명과 숫자 값을 분리한 rowFormat=1과 별칭만 적용한 rowFormat=0 중 작은 값을 저장한다. Registry는 저장 전에 인코딩하고 Hydrate 전에 디코딩한다. 기존 plain JSON은 `UNWRAPPED`, 기존 TEXT_KEYS_1 wrapper는 `CODEC_UPGRADE` 재작성 경로로 수용하며 둘 다 legacy sunset 집계에는 포함하지 않는다. 코덱은 PayloadJson에서 해석한 임시 테이블을 소유하고, 행 참조·논리 크기가 잘못된 저장본은 상태 반영·부트스트랩 저장 배치 진행 전에 거절한다. JSONEncode는 table 인자만 받으므로 행의 문자열·숫자·RAW 값은 임시 단일 필드 테이블을 직렬화한 뒤 값을 추출한다. 이 임시 컨테이너는 저장 스키마에 추가되지 않는다. Maker의 JSONEncode는 중첩된 빈 테이블에서 UnknownType 오류를 내므로, 코덱 테이블은 EncodeJsonTable로 순회하여 빈 테이블을 `{}`로 보존한다. 비어 있지 않은 순차 테이블은 배열로, 문자열 키 테이블은 객체로 쓰며 스칼라의 이스케이프·숫자 표기는 네이티브 JSONEncode에 맡긴다. 빈 배열과 빈 객체는 JSONDecode 뒤 Lua 빈 테이블로 합쳐지는 기존 논리 경계를 따른다. 최근 20건과 전체 summary/reportFacts 및 공개 투영의 논리 구조는 유지하며, 30720바이트 한도는 인코딩된 저장 값에 적용한다. 내용을 잘라내거나 초과 저장의 UoW 복원을 우회하지 않는다.

### 탐험 전투 확정과 자동→수동 전환

`LiveAutoExplorationApplicationLogic.AdvanceRuntimeStep`은 기존 자동 STEP의 job/session 복구 사본을 이용해 NPC 행동을 기존 틱·게이지 순서로 묶어 `Advance`하고 플레이어 행동에서만 다음 실행 시각을 1.25초 뒤로 설정한다. 단 도착 처리로 보스전에 합류한 단계는 대기를 시작하지 않고 같은 배치에서 보스전 replay까지 진행하며, 보스 노드 도착 처리가 남은 AUTO_STEP은 남은 대기를 기다리지 않는다(`IsBossArrivalPending`, 2026-10-16). 단, 합류를 기다리는 동안 NPC 단계가 그 보스 장면(`BossSceneSignature`: 메인 보스의 상태·라운드·활성 소대)을 바꾸면 `bossSceneChanged`로 배치를 끊고 한 걸음 간격을 둔다. 이 대기 표시 `runtime.holdBossArrival`은 체크포인트에 넣지 않는 RAM 전용 값이다. 플레이어 행동·조우/활동·미확인 replay·종료 경계 또는 `LIVE_AUTO_STEPS_PER_REQUEST`(64)에 도달하면 응답한다. `liveAutoStepDelaySeconds`는 남은 대기만 투영하므로 재조회·ACK·NPC-only 배치가 클라이언트 대기를 다시 시작하지 않는다. typed 실패·비정상 결과·예외에는 두 RAM 루트와 실패 응답 버전을 실행 전 값으로 복원한다. `SimulateFrozenSnapshotStep`은 pending 조우의 HP/약탈/복구 오류를 실패로 전파하고 성공한 조우의 이벤트·채집·전투 후속 처리를 `ResolveAutoStop`으로 연결한다. 상대 이동·종료·소실의 플레이어 도착은 수동 공통 `SupportResolvePostEncounterArrival`을 사용한다. 라이벌 전투 뒤 남은 `SQUAD_ENCOUNTER` 도착 보류는 `ARRIVAL_WINDOW`로 정규화하여 무한 WAIT를 막는다. 새로운 DB 호출·저장 키·저장 스키마·batch 주기는 없다.

`RivalEncounterPolicyLogic.CanCooperateWithParty`는 기존 동맹 pair key와 상태를 읽어 만료·거절 후 재협력 금지 규칙을 공유한다. AI의 불가능한 COOPERATE 후보와 수동 명령의 거짓 성공을 막고 기존 이력은 유지한다. 후퇴도 현재의 vacancy와 이미 게시된 pending 조우의 `retreatAvailable`을 모두 검사하여 공통 명령이 거절할 후보를 제외한다. `DungeonEventLogic.CreateActivity`는 서버에서 ClientOnly 번역을 호출하지 않고 기존 localeKey를 전달한다. 구버전 봉인 알림의 actor는 `party.partyId`로 대조한다. `StoreCarriedProgressionItems`와 보스 강화 이벤트의 재료 지급은 번역 문자열·추가 번역 키를 durable loot 행에 넣지 않는다. 클라이언트의 기존 templateId 조회로 이름을 표시하며, 기존 행을 합칠 때 이름과 영수증을 보존한다.

메모리 전투 상태의 준비·작업 복사·교체(`PrepareEphemeralRuntime`, `CreateEphemeralRuntimeWorkingCopy`, `ReplaceEphemeralRuntimeData`)와 자동 탐험의 메모리 초안·실패 복구 사본은 `MasterDataValueLogic.CopyValue`를 사용한다. 빈 `shieldStacks`·`statuses`·쿨다운 목록도 다음 전투 틱의 런타임 계약이므로 유지한다. 빈 분기를 생략하는 `CopyJsonSafe`는 저장·전송 DTO 경계에서만 사용한다. 기존에 생략된 보호막 목록은 `HeadlessCombatEffectLogic.TickShields`가 빈 목록으로 복구하며, 실제 보호막의 양·만료 시점은 변경하지 않는다.

`ExplorationBattleReplayPersistenceLogic`은 일반 전투 결과와 공개용 재생 기록을 서버 메모리에 함께 보관한다. ActiveRun을 영속화할 때 기록을 먼저 별도 저장하고 `pendingBattle` 참조와 HP·화물 변경을 같은 commit으로 확정한다. 재생 완료 ACK는 전투를 다시 실행하지 않으며, 이전 저장본이 참조하는 원문은 ACK가 포함된 ActiveRun 저장 확인 뒤 삭제한다. 미확인 상태에서는 행동·정산·취소를 차단한다. 재접속 bootstrap은 복구한 미확인 전투를 우선 열어 처음부터 재생한다.

Stage3 수동 전투의 같은 접속 상세 조회·응답 재시도는 `PlayerRunStateComponent._T.ephemeralBattleReplays`의 현재 runId·battleId와 권위 RAM 진행을 대조해 독립 복사본을 반환한다. `PlayerClientSnapshotProjectorLogic.BuildManualRunDetailJson`은 작은 durable header 대신 권위 진행의 `pendingBattle`을 사용하며, Ephemeral 상세 JSON은 버전 캐시를 우회해 ACK·재생 ID 변경·RAM 기록 부재를 매번 확인한다. RAM 진행이나 재생 기록이 없으면 상세 조회를 실패 처리하고 재생성·재시뮬레이션하지 않는다. 상세 JSON은 명령 응답(`ExplorationResultCodecLogic.Result`)과 같이 `CopyJsonSafe`로 빈 `{}` 가지를 지운 뒤 인코딩한다. MSW `JSONEncode`는 중첩된 빈 table을 `LEA-3001 UnknownType`으로 거부하고, 이 예외는 계정 작업 예외로 이어져 세션 저장을 막는다(2026-10-11 Maker 실측: 빈 `routedRivalNotices`. 모든 길이 막힌 때의 빈 `moveTargets` 등도 같은 경로). legacy 저장 경로의 반복 조회는 `_T.pendingBattleReplay`에 보관한 검증 성공 기록 한 개를 재사용한다. 계정 ProfileCode·runId·battleId·storageKey가 모두 같을 때만 적중하고 최초 응답을 포함해 독립 복사본을 반환한다. 조회/본문 검증 실패는 캐시에 남기지 않는다. `RestorePayload`는 같은 JSON으로 재수화할 때도 legacy 캐시를 비우며, 이미 진행 중인 읽기는 지워진 캐시를 다시 게시하지 않는다. 별도 만료 타이머·공용 캐시·저장 형식은 추가하지 않는다.

리그(`squad-league`)를 포함한 모든 Stage3 탐험은 항상 `EPHEMERAL_RUN_V1`을 쓴다. 출정 UoW는 비용·소유권과 `runId/dungeon/squad/memberIds/entry operation/version/mode/settlementId` 같은 작은 헤더만 durable하게 확정하고, 고정 입력·현재 노드·HP·보급·가방·XP·RNG·미확인 전투 replay는 Player Entity RAM이 권위다. 수동 일반 명령과 live `AUTO_STEP/AUTO_ACK_REPLAY/AUTO_LOAD`, 다른 계정 업무 저장은 이 진행 본문을 쓰지 않는다. ACTIVE 상태에서 접속이 끝나면 terminal fence를 먼저 확인한 뒤 남은 판은 미정산 보상 0·입장비 미환불로 작은 헤더/잠금을 정리하고 다음 로그인에 이어하지 않는다. 로그인 시 pre-ephemeral 미완료 ACTIVE/ACTIVE_WAITING_INPUT 또는 AUTO_EXPLORATION RUNNING 중 정산·draft·미지원 storageModel이 없는 판만 기존 이탈 정책으로 정리하고 해당 lock을 해제한다. terminal·CLAIMED·미확인 형식은 보존하며, 검증 가능한 동결 정산만 원문 사본을 남기는 `LegacyTerminalMigrationLogic`으로 이관한다. 변환할 수 없는 구형 terminal 기록은 원문 사본을 같은 transaction에 남기고 그 기록만 정리한 뒤 SEV2로 보고한다(미래 storageModel은 격리 유지). 이미 terminal인 판은 exact `manual-settlement-draft:<runId>` / `auto-settlement-draft:<jobId>`를 먼저 durable하게 보존한 뒤 기존 정산 UoW를 재시도한다. 정상 완료의 `auto-snapshot:*`/RunHistory/FactOutbox/보상 원자성은 기존 B/M/R 계약을 유지한다.

같은 접속의 `AUTO_TAKEOVER`는 미확인 전투 중 의사를 RAM에만 예약한다. ACK 뒤 미종료 상태에서 현재 RAM을 detached manual draft로 만들고 `PendingJobs` Ephemeral auto 헤더 제거 + `ActiveRun` Ephemeral manual 헤더 + `Characters` 잠금을 한 원자 commit으로 이동한 뒤, owner ACK 성공 후에만 RAM 소유 모드를 MANUAL로 publish한다. 전체 세션·가방·XP 본문은 이 commit에 쓰지 않으며 입장비를 다시 차감하지 않는다. 접속을 끊었다가 다시 들어온 뒤의 takeover/resume은 지원하지 않는다. 현재 Stage3 writer는 리그(`squad-league`)를 포함한 모든 소대를 대상으로 하며 legacy 저장 경로는 남지 않는다.

`PlayerRunStateComponent.BuildPersistenceData`는 호환 직렬화 경로에서 `run.manual.parties[*].lastCombatReplay.cues`만 복사본에서 제외한다. 승패·HP/MP·보상·RNG 결과와 준비 preview·미해결 라이벌 전투·별도 replay 원문은 보존한다. `SupportBuildManualCommandResult`는 `EPHEMERAL_RUN_V1` 명령에서 사용하지 않는 전체 본문 JSON을 생성하지 않으며, `ApplyManualCommand`가 성공한 변경 초안을 기존 `ReplaceEphemeralRuntimeData`로 게시한다. 공개 응답·리플레이는 기존 코드에서 JSON 정규화·크기 검증을 수행하고, 재생 준비 실패 시 명령 전 사본으로 복구한다. RAM의 빈 전투 컬렉션과 전체 cue는 유지한다. 구형 영속 형식의 명령은 기존 `EncodeData`·정규화·재로드 경계를 유지한다. 현행 Stage3 Ephemeral 진행 본문은 Entity RAM에 남으므로 일반 명령마다 이 본문을 ActiveRun에 저장하지 않는다. 기존 196608바이트 상한은 늘리지 않는다.

`ReconcileMemberIdentities`는 읽기 캐시에서 누락된 대원 이름과 실제 보정 가능 여부를 먼저 확인한다. 변경이 없으면 전체 탐험을 복사하거나 게시하지 않으며, 보정할 이름이 있을 때만 독립 사본에 적용한다. 이름 이외의 진행·보상·영수증·버전 및 구형 저장 필드는 보존한다.

지도 투영은 `PlayerRunStateComponent._T.clientGraphProjection`에 플레이어별 현재 run 한 개만 캐시한다. `ProjectClientRunManual` → `ProjectClientManualWithGraphCache` → `BuildClientGraphProjectionWithCache`가 그래프 입력과 공개 노드 집합을 이전의 독립 입력 사본과 정확히 비교한다. 같으면 공개 연결·간선·표시 순서 정보를 재사용한다. 노드 종류·자원 종류·랜덤 노드 준비 여부·침식·좌표는 매 응답에서 다시 계산하며, 값이 같은 공개 행만 재사용하고 바뀐 행·컨테이너는 새로 만든다. 이전 응답의 그래프를 수정하지 않는다. 내부 캐시 결과는 읽기 전용이고, 실제 클라이언트 전달은 기존 응답 코덱의 독립 JSON 경계를 따른다. 환경·보스 HP·이동 가능 목록은 계속 현재 상태로 투영한다. 저장 버전만으로 캐시를 적중시키지 않으며 상세 조회의 재생 ID/RAM 존재 검증도 생략하지 않는다. run 교체·해제·컴포넌트 종료 시 캐시를 비우며 저장 키·스키마·전송 형식·연출 시간은 변경하지 않는다. 회귀 입력과 변경 전 출력은 `exploration_projection_inputs.lua`·`exploration_projection_golden.json`, 검증은 `exploration_projection_optimization_regression.py`와 `manual_command_response_regression.py`가 소유한다. Maker 및 실기기 GC/FPS 측정과는 별개의 코드 검증이다.

일반 live 자동 탐험의 `Advance`는 현재 CSV의 `AUTO_MAX_STEPS`를 일괄 `SimulateWithFrozenSnapshot`과 같은 terminal boundary로 취급한다. 마지막 허용 step은 기존 보상 처리와 no-progress 검사를 거친 뒤 RAM에서 `finished=true`로 확정하며, 이미 상한에 도달한 세션은 simulation을 추가 실행하지 않고 종료한다. 미확인 replay가 있으면 `RUNNING`을 유지하고 마지막 `AUTO_ACK_REPLAY`로 모든 전투를 확인한 뒤에만 terminal 정산으로 진행한다. ACK는 진행 본문을 저장하지 않는다. `ClaimAuto`는 기존 `MaterializeDeferredCargo`와 `BuildFrozenSimulationResult`를 사용한다. cap 값·RNG·추첨·공유 라운드 budget·hard failure/no-progress 오류 계약을 변경하지 않는다.

현행 Stage3에서는 `SaveSession`·분할 체크포인트 writer로 진행을 기록하지 않는다. 완료 아카이브의 기존 누적·인라인·구간·중복 본문 decoder와 보관 정책은 유지하며, 구버전 형식과 reader-first/롤백 경계는 [부록 02](GDD_Appendices/02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트)를 따른다. 새 관전 기능 때문에 과거 완료 기록을 재작성하거나 저장 참조를 늘리지 않는다.

실시간 관전의 `nodePresentation`은 서버가 해결한 플레이어 활동의 sequence·공개 activity·eventResult·공개 채집 단계·확정 전리품 요약을 전송한다. 내부 시드와 활동 토큰은 기존 수동 projection에서 제외한다. `LiveAutoExplorationUILogic`은 이동·감상 중 후속 응답 적용을 대기시키며 수동 이벤트·채집 presenter와 공통 전리품 화면을 재사용한다. 늦은 폴링도 이벤트 결과를 최소 3초간 표시하고, 전리품은 실제 `REWARD_SUMMARY` 소유권을 기다린 뒤 표시 중 3초 후 기존 Confirm 경로로 복귀한다. 도움말·숨겨진 화면은 감상과 자동 확인을 대기한다. 채집의 함정→사이트 전환과 동작은 수동 controller와 같은 helper를 사용한다. `gatheringPhases`·`rewardSummaryCandidate`는 관전 RAM/응답용이며 `BuildFrozenSimulationResult`와 detached 수동 인계 초안에서 제외하여 신규 정보가 저장 본문을 늘리지 않는다.

조우는 공용 접근 연출과 선택지 표시를 마친 뒤 AI가 결정한다. 자동 관전 중 수동 선택 버튼·직접 명령은 차단하고, 인계 성공 후 같은 화면에서 다시 활성화한다. `ResumeLivePlayerActivity`는 미해결 조우와 전투 뒤 남은 활동 입력을 스케줄러 선택보다 먼저 완료한다. `ApplyAutomaticActivityCommand`는 EVENT_CHOICE·MINIGAME_COMPLETE·ENCOUNTER_CHOICE에 한해 기존 `SupportApplyCommandCore`의 검증·실행·환경 갱신을 사용하며, 기존 AUTO trace와 중복되는 입력 trace를 추가하지 않는다. combat/encounter→command 호출은 `ExplorationDomainCompositionLogic`이 설치한 명시적 포트로 연결하여 순환 의존성을 추가하지 않는다. 재생 DTO의 `replayNodeId`는 전투 결과가 후퇴 위치를 바꾸기 전 노드이며, 이전 전투 행에 노드가 없으면 빈 문자열을 반환하여 원문을 변경하지 않는다. 실패 복구 한도 뒤 명시적인 수동 전환 클릭은 같은 run을 재조회하고 완료 ACK를 보존하며 새 출정·재차감을 하지 않는다.

`ExplorationJournalDomainLogic`은 자동 플레이어의 기록·발자국도 허용하고 `LiveAutoExplorationApplicationLogic.Advance`가 공용 `RecordOutcome`으로 행동 결과를 기록한다. 이 관전 수정은 진행 저장 0·기존 헤더 인계·terminal 영수증·완료 아카이브 및 10분 batch 저장 정책을 변경하지 않는다. 2026-10-07 검토는 프로젝트 CoreVersion 26.10.0.0의 호스트 코드·Lua 회귀 검사 범위이며, 사용자 요청에 따라 Maker 빌드·플레이·렌더 및 운영 크레딧 실측은 수행하지 않았다.

자동·수동 표시 순서 검토(2026-10-08): `liveNodePresentation.partyBefore`·`partyAfter`와 채집 단계의 `partyAfter`는 서버 RAM에서만 보관하고 `ProjectClientPlayerParty`를 거친 공개 값만 응답한다. 클라이언트 `ApplyPresentationParty`는 권위 응답을 복제해 프롬프트/이벤트 결과/채집 완료 순서에 맞춰 표시한다. 신규 사본은 `BuildFrozenSimulationResult`와 detached 수동 인계 초안에서 제거하며, 마지막 장면 DTO는 terminal 준비가 사본을 제거하기 전에 확보한다. 마지막 후퇴 손실 요약도 terminal 응답에 포함한다. `session.liveEncounterChoice`는 이미 있는 이번 단계의 플레이어 AUTO_ENCOUNTER trace에서 행동·공개 상대 ID만 추출하며 저장 run에 필드를 추가하지 않는다. 일지의 기존 행은 `AUTO_ACTIVITY_CONTINUE` 대신 공통 `ENCOUNTER_CHOICE` 종류를 사용한다.

`LiveAutoExplorationUILogic`은 공개 경쟁 소대의 이전 위치를 공통 이동 연출에 넘긴다. 이벤트·조우 자동 선택은 기존 버튼 문구에 선택 표시를 붙이며 입력은 계속 차단한다. `ManualExplorationEncounterScenePresenterLogic`은 화면 숨김 시 접근 타이머를 유지하고 경과만 멈추며, 유실된 미완료 타이머는 재구성한다. 같은 세션/조우의 외형 로드 완료는 화면이 숨겨져 있어도 적용한다. 조우 완료 신호 대기는 기존 제한된 RAM 재조회 경로로 복구하고, 전리품 진입 시간 초과는 보류 결과를 해제하여 지도 복귀·수동 전환을 가능하게 한다. 오류로 정지한 지도에는 기존 닫기 버튼을 노출하며 정상 진행·수동 인계 뒤에는 다시 숨긴다. 새 DataStorage 호출·키·저장 버전·주기는 없다. 호스트 회귀는 임시 표시 데이터가 없는 구 형태와 새 형태의 terminal JSON 바이트 동일성, 진행 write 0, 인계 1회 commit을 확인한다. 관련 회귀 240건과 변경 스크립트의 호스트 Lua 메서드 변환 검사를 통과했다. 전체 `audit_release --code-only`는 작업본 전반의 구조·데이터·회귀 감사 실패가 있어 미통과이며, 이 범위를 전체 배포 승인으로 해석하지 않는다. Maker 화면·빌드와 운영 크레딧 실측은 사용자 요청으로 보류했다.

전투 후 요약 후보와 후퇴 손실 후보는 `session.liveBattleRewards`·`session.liveActivityRewardCandidate`에만 보관한다. 전투와 이어진 이벤트·채집은 공통 후보 생성기로 최종 가방 차이를 한 번 계산하여 마지막 해당 재생 뒤 표시한다. `StageRewardForReplay`와 `StageCombatOutcome`은 수동 재생 종료 경로로 전리품·패배 안내를 넘기며, 완료 ACK는 패배 안내 종료까지 기다린다. 전투 중 전환 예약으로 버전이 바뀌면 동일 actionId의 준비 요약만 최신 버전으로 갱신하고 전투는 다시 재생하지 않는다. 전투 후보는 ACK 후 제거하고 후퇴 후보는 다음 단계에서 해제한다. 관전 완료 actionId 집합은 클라이언트의 같은 run 안에서만 유지하여 다른 활동 뒤에도 지난 전리품을 다시 열지 않는다.

실시간 자동 탐험의 마지막 STEP은 `ClaimAuto` 완료 payload에 `SettleAutoMatch`의 공개 `league.league`를 함께 넣어 리그 결과 화면으로 연결한다. terminal 및 완료 헤더 복구의 Run도 `PlayerRunStateComponent.BuildClientRun`으로 투영하며 seed·계정 소유권·내부 manual 상태를 그대로 전송하지 않는다. `FacilityJobApplicationLogic.GetAutoExploration`은 RAM 제거 뒤 ACK 전의 `SETTLEMENT` 헤더를 공개 job 요약으로 무변경 조회하고, 진행 중 헤더의 RAM이 없으면 계속 `EPHEMERAL_RUN_NOT_AVAILABLE`로 거절한다. 일반 자동 정산의 복귀는 ACK 성공 → 성장·스킬 선택·원정대 안내 큐 → 출정 화면 순서다. 이는 항상 `EPHEMERAL_RUN_V1`·진행 RAM·접속 종료 이탈·허용된 `deferKeys`와 10분 batch 정책을 변경하지 않는다.

`LIVE_JOURNAL_V1`·`LIVE_INLINE_V1/V2/V3`·분할 checkpoint writer(`LiveExplorationCheckpointStorageLogic`)는 코드에서 제거되었다. 이제 리그(`squad-league`)를 포함한 모든 탐험이 신규 시작부터 `EPHEMERAL_RUN_V1` 경로만 사용하며 진행은 Player Entity RAM이 권위다. 로그인 시 알려진 미완료 ACTIVE/RUNNING 중 정산·draft·미지원 저장 형식이 없는 판만 기존 이탈 정책으로 정리한다. terminal·기수령·알 수 없는 형식과 정산 참조는 원문 보존·영역 차단 대상이며 임의 폐기하지 않는다. `ExplorationJournalStorageLogic`/codec은 정상 완료 아카이브 압축(`AutoSnapshotRetentionLogic`)에만 남는다.

완료 상세는 `ArchivePacketWritesEnabled`에서 구조 사전으로 압축한 독립 본문을 기존 후보와 비교하고, 최종 manifest까지의 Set/Get 크레딧이 감소할 때만 선택한다. 진행 journal 전체를 완료 기록이 참조하지 않으므로 ACK 이후 live 본문을 정리해도 7일 상세 조회는 유지된다. `SupportApplyResolvedCombatInjuries`는 같은 부상 기록을 키 순서로 처리하여 저장 사전의 테이블 순회 순서와 무관하게 같은 정산 보고서를 만든다.

공통 `ExplorationCheckpointStorageLogic.Delete`는 참조 내부의 접두사·1~8 정수 청크 수를 조회와 동일하게 검증한 뒤 키를 만든다. 유효하지 않으면 IO 없이 false를 반환하므로 다른 저장 영역의 키나 일부 청크만 삭제한 뒤 manifest를 없애지 않는다. nil 참조의 멱등 성공과 정상 참조의 commit 후 삭제 순서는 유지한다. 검사는 저장된 참조의 구조적 범위에 한정하며 실제 본문이나 탐험 소유권을 추가 조회하지 않는다.

`AutoSnapshotRetentionLogic.SaveArchive`는 정규화한 정산 상세가 290000바이트를 넘으면 schemaVersion=1 체크포인트 봉투에 원래 기록을 담고 schemaVersion=3 manifest만 기존 archive 키에 저장한다. `LoadArchive`는 manifest를 해석해 기존과 같은 상세를 반환한다. 보존 기간 정리는 청크 삭제 실패 시 manifest를 남겨 재시도한다. 각 분할 기록의 최대 8개 청크 제한은 유지한다. 직접 본문·청크 저장 실패는 `nativeCode`와 `failureStage`를 `Archive` 결과까지 보존하고, ACK 누락·잘못된 ACK 키는 `detailCode`로 구별한다. 이는 메모리 결과 필드이며 저장 문서·정상 호출 수를 바꾸지 않는다. 결정적 용량 초과는 저장 호출 전에 거절하며 실패한 기록의 job 참조·동결 정산·기존 영수증은 변경하지 않는다.

`AutoSnapshotRetentionLogic.Cleanup`은 만료된 상세를 삭제한 뒤에도 완료 작업의 `snapshot.squadId`·`snapshot.memberIds`를 원래 값으로 보존한다. 이 값은 `EPHEMERAL_RUN_V1` 헤더 재로드와 남아 있는 리그 정산의 식별 근거이며 상세 보관 수명과 다르다. `purged` 표시는 상세 조회에만 적용하고 결과·영수증·다른 진행 작업은 변경하지 않는다. 저장 키·코덱·스키마 버전은 유지하며, 원래 식별자가 없는 구형 기록을 현재 편성으로 복원하지 않는다. 현재 PendingJobs 코덱 저장/재로드·헤더 검증과 만료 후 리그 정산/ACK의 실패 원복·재시도는 호스트 회귀로 검사한다.

완료 상세의 준비된 압축 본문이 4,000바이트를 넘으면 `TaggedArchiveWritesEnabled=true`가 같은 청크를 `BatchSetByInfoAndWait`로 저장한다. 새 불변 prefix를 Tag로 사용하고 Version은 빈 문자열로 둔다. schemaVersion=3 manifest의 선택 필드 `taggedDetail=true`는 manifest의 4,000바이트 과금 구간을 높이지 않을 때만 추가한다. `LoadTagged`는 `GetPagesAndWait(prefix)` 한 번으로 같은 참조의 최대 8개 청크를 읽고 예상 키·Tag·Version·전체 크기·코덱을 검증한다. List 실패·불완전 인덱스·예상 밖의 추가 페이지에서는 같은 참조를 기존 Get으로 읽으며, 손상 본문이나 실제 누락을 이전 상태로 대체하지 않는다. List는 Get과 별도 예산이다. 기존 기록·태그 없는 복구 사본·writer 비활성화 이후에도 기존 키 조회가 가능하고, 저장 본문·30초 체크포인트·정리 순서·보관 기간은 유지한다.

정산 응답이 별도 기록의 리플레이를 보충하는 `ClaimAutoFinalizeResponse`에서는 직접·분할 상세 모두 현재 작업 ID와 조회 키를 대조한다. 잘못된 식별자나 다른 작업을 가리키는 참조는 리플레이 게시만 생략하며 기존 정산·요약·저장 원문을 바꾸지 않는다. 이 결합은 결과를 소비하는 Application의 책임이며, 출발 snapshot도 읽는 공통 `LoadArchive`의 저장 형식 계약은 유지한다.

`LoadArchive`와 `DeleteArchive`는 저장된 `detailCheckpoint`의 타입을 호출 직전에 검사한다. 숫자·불리언 등 비테이블 참조는 table 파라미터로 넘기지 않고 각각 nil/기존 청크 삭제 실패 결과로 처리한다. 이때 manifest·청크를 지우거나 잘못된 참조를 정상 기록으로 고쳐 쓰지 않는다.

인계는 미확인 전투가 없는 미종료 탐험에서만 적용한다. 마지막 전투로 탐험이 종료되었으면 전환 예약이 있어도 자동 정산한다. 클라이언트는 진행 중 요청의 전환 의도와 완료 전투 ACK를 보존하며, 실패 시 STEP을 멈추고 서버 재조회로 복구한다. 상세 저장 소유권·형식은 [DB 명세](GDD_Appendices/02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트), 요청 복구는 [UI 명세](GDD_Appendices/16_UI_Implementation_Spec.md#live-자동-탐험과-전투-재접속), 확인 범위와 잔여 한계는 [검증 기록](../Archive/Operations/20261008/Exploration_Battle_Commit_Verification.md)을 따른다.

### 통합 창고 화면 (2026-09-14)

카드 표시 허가는 알파가 아니라 `MotionContent.Enable`이 소유한다. `WarehousePresentationLogic.SelectCategory`는 선택 정리보다 먼저 `BeginCategoryChange`로 모든 카드를 끄고 분류 전환 중의 이전 셀 갱신을 막는다. 클릭 순번이 오래된 후속 처리는 폐기한다. `UIProgressiveFillLogic.StageHidden`은 비활성 상태에서도 내용을 채우되, 해당 창의 채움 소유권을 다시 확인한 후 다음 프레임 이후 자기 순서에서만 켠다. 창고는 프레임당 최대 한 카드를 공개한다. 일반 화면의 `Stage` 계약은 유지한다.

`WarehousePresentationLogic.ApplyHeader`는 창고 진입·분류 갱신마다 공용 `CloseButton.Entity.Enable`을 복구하고 `WarehouseHeader`보다 `Title`·`CloseButton`·`DismissHomeButton`이 앞에 오도록 `SetSiblingIndex`를 적용한다. 대원 상세에서 스카우트·본부로 직접 이동해 공용 버튼이 숨겨진 채 남아도 창고의 뒤로가기와 ESC가 복구된다. 비창고 헤더는 이 표시 상태를 바꾸지 않으며 `ButtonComponent.Enable`에 걸린 입력 제한도 덮어쓰지 않는다. 정적 displayOrder와 실제 Maker 형제 순서가 달라도 제목과 뒤로가기를 유지한다. 최종 제목 배치는 `UILargeScreenLayoutLogic.PrepareScreenTitle`이 담당하여 창고·정비·상점·이적시장 등 모든 L 제목을 `Maple / Bold / 44`와 Safe Area 상단 중앙으로 통일한다. `DE-WAREHOUSE HEADER` 로그는 제목 문구·실제 형제 인덱스·뒤로가기 엔티티 활성 상태를 기록한다.

WarehousePresentationLogic은 OPEN_WAREHOUSE의 6개 분류·창고 레이아웃·메인 창고 버튼 연결을 담당한다. WarehouseItemDialogLogic은 캐릭터 대상 아이템의 M 아바타 목록/S 사용 확인, 정비 장비 슬롯의 M 8열 장비 선택, 장착·해제 요청 연결을 담당한다. 대상/아이템 ID를 고정하고 최종 확인 시 사용 가능 여부를 다시 계산한다. 취소·화면 이탈은 요청 없이 상태를 정리하며, ESC와 바깥 클릭은 최상위 하위 창부터 닫는다. ExpeditionMaintenanceUILogic의 EQUIPMENT/GROWTH_ITEMS 상태와 기존 GridView presenter 및 요청 처리 경로를 재사용한다. OPEN_MANAGEMENT는 CHARACTER로 진입하므로 창고 방문 상태를 정비 탭에 이어받지 않는다. 창고에서는 1920×1080에 배율 1, 정비에서는 기존 창 크기/배율로 복귀한다. 저장 구조와 아이템 권한은 변경하지 않는다.

창고 두 콘텐츠 서브트리의 geometry는 WarehousePresentationLogic이 소유하며 UIScreenShellPortsLogic의 ownsEntityLayout 포트가 공통 UISafeContentLayoutLogic의 재측정/그리드 Refresh를 차단한다. 고정 하단 버튼은 최초 9분할 보정값을 유지하고 FrozenEntities로 공통 RestoreAll에서 보호한다. 그리드의 첫 페이지가 전부 Stage되고 같은 셀 매핑이 다음 프레임까지 유지된 뒤 목록 루트를 공개하고 순차 등장 준비를 한 번 확정하며 ItemGradePresentationLogic은 GradeFrame 부모의 내부 좌표 공간에서 띠를 계산한다.


창고 장비 상세는 WarehousePresentationLogic.RenderEquipmentDetail/EquipmentStatLines가 담당하며, 각인 문구는 MagicEngravingPresenterLogic.FormatSocketLine을 공유한다. ExpeditionMaintenanceInteractionSupportLogic의 EQUIPMENT 분기는 장비 목록/상세만 렌더링하고 BuildMainView는 캐릭터 화면에서 사용한다. OPEN_WAREHOUSE/OPEN_MANAGEMENT는 SelectTab 전에 maintenanceLoading을 설정하여 이전 데이터 선행 렌더를 방지한다. 공통 L 뒤로가기 모양·크기 재적용은 patch_warehouse_detail_and_back.cjs가 ShopUI 원본에서 복사한다.


창고 첫 진입의 GridView 셀은 여러 프레임에 걸쳐 생성될 수 있다. `ExpeditionMaintenanceGridPresenterLogic`은 목록이 활성일 때 그리드를 구성하면서 `UIProgressiveFillLogic` 채움 창(`WAREHOUSE_EQUIPMENT`/`WAREHOUSE_STORAGE`)을 열고, `OnRefresh`에서는 셀 등록·클릭 연결만 즉시 처리한 뒤 내용물 적용(`ApplyEquipmentGridEntity`/`ApplyGrowthGridEntity`)을 대기열에 올린다. 늦게 생성된 셀도 창이 열려 있는 동안에는 생성 시점에 숨겨져 대기열에 합류한다. 채움은 실행 시점의 최신 DTO와 셀-칸 매핑을 읽으므로 재사용된 셀에 이전 칸을 그리지 않는다. 장비·소모품 목록 루트는 분류 변경·창고 진입 시 먼저 숨기고, 네이티브 풀의 모든 카드 모션을 취소한다. 캐시에서 빠진 셀도 취소하므로 이전 타이머가 중간 카드를 다시 표시하지 못한다. 첫 페이지 전체가 Stage되고 동일한 셀 매핑이 다음 프레임까지 유지되면 `IsWarehouseRevealReady`에서 루트를 공개하고 1번부터 순차 등장한다. 첫 셀의 Stage나 `Refresh` 직후에는 공개하지 않는다. 준비 중 `UseScroll` 잠금과 공개 시 해제는 GridPresenter가 담당하며, 기하 재배치를 하는 `WarehousePresentationLogic.ConfigureWarehouseGrid`는 이 값을 덮어쓰지 않는다. 이미 예약된 네이티브 스크롤이 준비 중 첫 페이지를 벗어나면 위치를 처음으로 복구한 뒤 준비를 다시 확인한다. 재진입의 새 등장 창은 같은 목록이어도 스크롤을 처음으로 재설정하며, 일반 수량·선택 갱신은 기존 셀과 스크롤을 유지한다. 빈 목록은 넘길 셀이 없으므로 구성 직후 틀을 공개하고 스크롤 잠금을 해제한다.

정비·창고의 흰색 상세 바탕은 미선택 상태에도 유지하며 내용·작업 버튼만 선택 여부로 표시한다. 갤러리 퀵 바탕은 대원 카드 순차 등장에 포함하지 않는다. 정비·창고 진입과 방문 기록 복귀는 `ExpeditionMaintenanceUILogic.ClearBrowseSelection`으로 대원 ID·아이템 ID·성장 아이템 인덱스(미선택=0)·상세 DTO·대기 중 퀵 패널 채움을 비운다. `BuildDynamicSelections`와 장비 분류 선택은 유효한 직접 선택만 유지하고 첫 항목을 자동 선택하지 않는다. 같은 탭 안의 데이터 갱신은 직접 선택한 성장 아이템 ID를 새 목록에서 찾으며 사라지면 미선택으로 돌아간다. 장비 정렬의 권위는 ExpeditionMaintenanceRosterPolicyLogic.BuildDynamicSelections의 itemIdsBySlot이다. 레벨 → templateId → itemId 순서를 BuildEquipmentGrid와 클릭 인덱스가 공유한다. DTO의 equipmentLevel은 equipmentLevel/minLevel/1 순서로 결정하며 ApplyEquipmentGridTile은 창고·정비 선택창의 MotionContent/LevelBadge를 셀 갱신마다 업데이트한다.

WarehousePresentationLogic.EquipmentStatLines는 0 수치를 제외하고 공격 방식·사거리·공격력·공격 간격·치명타·스탯·속성·전투력 순으로 정렬한다. FormatEquipmentValue는 유효 숫자 12자리로 작은 값의 0 반올림을 피한다. 각인 행은 FormatSocketLine의 optionText만 사용하여 번호 접두사를 붙이지 않는다. ShowAttackTypeHelp는 현재 언어 문구의 GetPreferredWidth/GetPreferredHeight 실측값에 여백을 더해 크기를 설정한다. 선택 변경과 마우스 이탈 시 툴팁을 닫는다. 치수·색상·사용자 표시 계약은 [UI 명세](GDD_Appendices/16_UI_Implementation_Spec.md)의 창고 장비 상세 절을 따른다.

보상 칸 장비 툴팁(2026-10-10): `RewardRowPresenterLogic.DetailCard`는 장비 카드 본문에 창고 상세와 같은 `ExpeditionMaintenanceRosterPolicyLogic.WeaponStatLines`/`NonWeaponStatLines` 줄을 줄바꿈으로 붙인다. 장비 카탈로그는 서버 전용이라 `EquipmentSpecPresenterLogic`(PRESENTATION, 클라이언트 세션 캐시)이 모르는 템플릿을 모아 `GameRequestBridgeCharacterLogic.RequestGetEquipmentSpecs`(읽기 전용, 쉼표 목록 최대 32개, `DispatchTrackedRead`, 계정 FIFO·요청 제한 공통 경로)로 요청한다. 서버는 `EquipmentCatalogLogic.BuildInventoryItem("", templateId, false)`의 `slot`·`bonuses`(템플릿 기본 효과, 인스턴스·최적화·각인 없음)만 `{"specs":{templateId:{slot,bonuses}}}`로 돌려주고 모르는 ID는 빼며 형식 오류 목록은 `INVALID_PAYLOAD`로 거절한다. 결과는 `REQUEST_RESULT`/`GetEquipmentSpecs`로 도착하며 캐시는 자기 요청 ID의 응답만 저장한다. `RewardSummaryUILogic.ShowCellTooltip`은 같은 결산의 같은 칸이 계속 호버 중일 때만 로컬 캐시를 짧게 재확인해 카드를 다시 그린다. 저장 데이터·보상 요약 행 계약·데이터셋 공개 범위는 바뀌지 않는다.

공용 아이템 상세 팝업(2026-10-13): `ItemDetailPopupLogic`(PRESENTATION, `Shared/Presentation`)이 아이템 상세 표시의 유일한 진입점이다. 어느 화면이든 아이템 아이콘이 눌리면 보상 요약 행 모양의 표를 `Open(row)`에 넘기고, 팝업은 `RewardRowPresenterLogic.DetailCard`와 `MonsterInfoTooltipPresenterLogic.Apply`로 전용 UI 그룹 `ItemDetailPopupUI/ScreenRoot/Dim/Card`를 채워 중앙에 띄운다(`PopupGroup`은 `NoticePopupLogic`이 그룹째 켜고 끄므로 쓰지 않는다). 화면별 상세 카드 UI·문구를 새로 만들지 않는다. 배경 탭과 `back.overlay` 포트(첫 순서)가 닫기를 맡고, 장비 성능은 `EquipmentSpecPresenterLogic` 로컬 캐시만 재확인해 다시 그린다. 첫 호출자는 `RewardSummaryUILogic.OpenCellDetail`(칸 `ButtonClickEvent`)이며 호버 카드는 마우스 올림에만 남는다. 저장 데이터·요청 계약은 바뀌지 않는다.

`CharacterPersonalityDisplaySupportLogic`은 snapshot table에서 성격 이름·설명·효과 및 표시 이름만 구성한다. `CharacterDetailUILogic`의 `ShowPersonalityTooltip`·`HidePersonalityTooltip`·`TogglePersonalityTooltip`이 선택 대원과 실제 툴팁 컨트롤을 소유하며 표시 도우미에 화면 facade를 넘기지 않는다. 승급 비교도 같은 snapshot formatter를 재사용한다.

메인 원정대 레벨 링은 ExpeditionHeaderUILogic.UpdateExperienceRing이 PolygonGUI의 점 목록을 갱신한다. LevelText는 LevelRing/Value/Label 자식에 바인딩하여 중앙 덮개와 렌더 순서를 분리한다. patch_expedition_header.cjs가 구조와 바인딩을 재생성하며, 창고·이적시장 버튼은 patch_warehouse_ui.cjs에서 각각 상점·연맹 TextGUI 스타일을 복사한다. 창고 빌더 적용 순서는 patch_warehouse_ui.cjs → patch_warehouse_interactions.cjs → patch_warehouse_detail_and_back.cjs다.


장비 카드의 전체 장착 여부는 ExpeditionMaintenanceRosterPolicyLogic.BuildEquipmentGrid의 isEquipped가 전달한다. ExpeditionMaintenancePresenterLogic은 OwnerLabel을 숨기고 초록색 EquippedBadge를 갱신한다. WarehousePresentationLogic.RenderEquipmentDetail은 EquippedOwner의 장착자 이름과 StatsScroll 높이를 갱신한다. 창고 상세 ItemIcon과 GrowthItemTooltip/IconBox의 단일 아이콘에는 등급 띠를 표시하지 않는다.


### 정비 상세 UI 책임 (2026-09-15)

`PrepareShell`은 등록 액션의 `OpenExclusive` 전에 새 셸의 크기·표시 상태·레이어 순서를 준비한다. 갤러리 탭은 구 `SelectTab` 프레젠테이션 경로를 우회하며, `WarehousePresentationLogic.Apply`는 비창고 화면의 크기·헤더·구 목록을 복원하지 않는다. 창의 레이어 순서는 `ApplyShellOrder` 한 곳에서 정한다. 게임 시작 후 처음 켜지는 상세 패널은 보고되는 sibling 순서가 맞아도 실제로는 예전 순서로 그려진다. 그래서 첫 열기 때 내용 패널이 `DetailDim` 아래에, 제목바·버튼 줄만 그 위에 그려졌다(2026-10-16). 상세를 열면 `shellOrderFrames`로 다음 3프레임 동안 같은 순서를 다시 적용하고, 마지막에 `DE-MAINT DETAIL_ORDER_REPLAYED`를 남긴다. 상세 창이 닫혔으면 재적용하지 않는다. `SelectDetailTab`은 콘텐츠만 갱신하고 `DetailDim`과 갤러리의 순서를 유지한다. 탭 버튼은 `SelectDetailTab`(갱신 `ShowDetailTab` + 카드 위 내용 페이드 `RevealDetailContent`)을 부른다. 화면 기록 복원(`UIScreenHistoryExpeditionAdaptersLogic`)은 모션 없는 `RestoreDetailTab`을 부른다. `CharacterDetailUILogic.Open`은 `MEMBER_DETAIL` 데이터 조회 시 외모 루트를 켜지 않는다. 외모의 `AvatarPreview`·`StatusText` 바인딩은 `AppearanceLayout` 내부로 옮겼으며 구 컨테이너는 참조 전용이다.

`MaintenanceDetailLayoutLogic`은 갤러리 필터/정렬/5열 GridView와 M 상세 탭을, `MaintenanceInstructorLayoutLogic`은 교관 갤러리·배정 선택을, `MaintenanceAppearanceLayoutLogic`은 외모 변경의 부위·후보 카드 페이지·미리보기·복귀를 소유한다. 갤러리는 구 Character/Instructor 패널을 활성화하지 않으며 목록 구성·순서가 같으면 GridView를 재생성하지 않고 보이는 셀만 갱신한다. 기존 정책/프레젠터와 CharacterMeta Bridge가 데이터와 명령을 계속 처리한다. `RequestCharacterAppearancePage`는 서버 소유 카탈로그에서 최대 12개 썸네일만 투영하며 읽기 응답은 캐릭터 스냅샷 캐시를 무효화하지 않는다. 은퇴 외형·기록은 `retiredCareers` 읽기 DTO를 사용한다. `MEMBER_DETAIL`은 정비 루트를, `APPEARANCE`는 CharacterDetail 루트를 재사용하는 등록 화면이다. 공통 이력 어댑터는 갤러리 필터·정렬·스크롤과 상세 대원·탭 및 외모 편집 상태를 기록한다. 갤러리 필터는 전체·출정 가능·부상만 복원하고, 그 외 값은 전체로 되돌린다. 상세의 로컬 탭은 방문을 추가하지 않는다. 외모 변경에서 돌아올 화면은 실제 이전 방문으로 결정한다. `WarehouseItemDialogLogic`의 장비 선택은 12개 페이지로 표시하며 소비 아이템 대상 선택은 기존 그리드를 유지한다.

`MaintenanceDetailLayoutLogic.Render`는 `MEMBER_DETAIL` 상세 창을 `Rendering` 검사보다 먼저 그린다. 갤러리 한 번의 렌더는 `RenderGalleryPass`로 분리했고, `Render`가 그 주위에서 `Rendering`을 pcall로 잡고 해제한다. 실패한 렌더가 이후의 모든 갤러리 렌더를 대기열에 묶어 두지 못한다. `SelectDetailTab`은 `Mode=="DETAIL"`이고 `CurrentScreen=="MEMBER_DETAIL"`일 때만 탭을 바꾼다. `ExpeditionMaintenanceUILogic.SelectTab`은 상세 창이 열려 있으면 `HideGalleryShell`을 부르지 않는다(2026-10-15).

여러 프레임에 걸친 UI 처리의 재진입 방지 플래그 규칙(2026-10-15): 같은 메서드에서 플래그를 켜고 끄는 처리는 본체를 pcall로 감싸고, 실패해도 플래그를 해제한 뒤 `log_error`를 남긴다. MSW의 pcall은 본체가 `wait`·네이티브 대기로 프레임을 넘겨도 정상 동작하고, 넘긴 뒤의 오류도 잡는다(Maker 실측). 적용 대상은 `MaintenanceDetailLayoutLogic.Render`(`Rendering`), `HelpOverlayLogic.LayoutCallouts`(`_T.layoutBusy`), `UILargeScreenLayoutLogic.FreezeSessionLayout`(`FreezeInProgress`)이다. 비동기 콜백이 해제하는 플래그(리소스 로드 대기·서버 응답 대기)는 해당 화면을 다시 열 때 초기화하거나 요청 시간 초과로 풀린다. 회귀는 `ui_guard_flag_release_regression.py`·`maintenance_detail_blank_regression.py`가 막는다.

정비 캐릭터/교관 카드의 GridView는 재활용 셀마다 클릭 연결을 한 번만 만들고 현재 대원/교관 식별자를 갱신한다. 초상화는 AvatarGUIRendererComponent와 CostumeManagerComponent를 함께 가지며 ApplyVisible의 비동기 외형 적용과 OnClear 무효화를 사용한다.

### 탐험 HUD 표시 보정 (2026-09-15)

`PartyStatusHudPresenterLogic.ApplyHp`는 MANUAL_MAP의 플레이어 바도 기존 UIFilledProgressBar의 회복/피해 잔상 곡선을 사용하되 UseWidthResize로 왼쪽 고정 Sliced 폭을 갱신한다. 프레젠터는 위젯 컴포넌트를 이름으로 찾지 않고, UI 조립 지점 `UIScreenShellPortsLogic`이 꽂는 `HpGauge` 포트(`setSizedValue`·`prepareChange`·`stop`)로만 게이지를 조작한다. ApplyMapHp는 서버 memberHud의 currentHp/maxHp로 실제 변화량을 비교하고 DamageNumberPresenterLogic.PlayFloatingTextAt의 전투 글꼴·상승·축소·페이드로 초록 +회복량과 빨간 피해량을 표시한다. 첫 표시·최대 체력 변경은 조용히 정착하며 중복 snapshot은 진행 중인 곡선/숫자를 재시작하지 않는다. 소대 변경·전투 소유권 전환·종료에는 ClearMapHpPresentation이 기준값·게이지 tween·숫자를 정리한다. 전투 재생은 기존 UV Filled 경로를 유지한다. ApplyInjury는 정비 화면의 부상 색상 카탈로그를 공유한다. `ManualExplorationProjectionPolicyLogic`은 전리품 행이 없어도 GridView에 최소 12칸을 표시하며 빈 셀은 클릭·아이콘·수량을 비운다. `IllustratedLoadingLogic.SetProgress`는 안전 영역에 맞춘 이미지 크기를 유지하고 수평 FillAmount를 갱신한다. `HeadquartersUIViewBindingLogic`의 HistoryButton 바인딩은 ExpeditionDispatchUI로 이동한 실제 버튼 UUID와 일치한다. `generate_priority1_view_bindings.cjs`는 이 교차 화면 참조를 명시 외부 UI 인덱스로 보존한다. Priority1 7개 바인딩 로직은 `Resolve()`에서 유효한 UUID 참조만 반환하고, 각 뷰가 자신의 속성에 적용한다. 바인딩 로직이 뷰를 역참조하거나 뷰 속성에 직접 쓰지 않으며, 누락 참조는 기존 속성을 덮어쓰지 않는다.

탐험 가방 상세 텍스트의 성장 아이템 캐시는 `ManualExplorationUILogic.InventoryGrowthCatalog`의 선언된 `table` 프로퍼티가 소유하며, `ManualExplorationBagUILogic:SelectInventoryResource`가 설치된 컨텍스트의 명시적 접근자(`GetInventoryGrowthCatalog`/`SetInventoryGrowthCatalog`)로 이를 재사용한다. 칸 아이콘 적용 경로(`ManualExplorationInventoryPresentationLogic:ApplyInventoryCell`)는 순환 해소로 facade를 이름으로 참조하지 않도록, 같은 검증된 스냅샷을 자신의 `CachedGrowthCatalog` 프로퍼티에 메모이즈한다(내용은 동일한 `GrowthItemCatalogLogic:GetSnapshot()`). 어느 경로도 동적 미선언 필드에 쓰지 않는다. 가방 UI 회귀는 실제 GridView 콜백·칸 렌더링·카탈로그 조회를 실행하고, 뷰에 선언되지 않은 필드 쓰기를 거부하여 재료·소모품·스킬석 아이콘 적용 전에 중단되는 오류를 검출한다. 네이티브 그리드·렌더러는 명시적인 테스트 대역이며 실제 Maker 확인과 구분한다.

### 조우 전리품 및 HUD 복구 (2026-09-15)

`PlayerRunStateSupportLogic`의 최초 탐험 로그는 `DUNGEON_ENTRY`로 기록하고 `ui.manual.journal.action.dungeon_entry`의 “던전에 진입했습니다.”를 표시한다. 이후 노드 이동의 `ARRIVAL` 문구와 구분한다.

`ManualExplorationRequestViewPolicyLogic.PlanCommandMarkerAnimation`은 `ENCOUNTER_CHOICE` 응답에 전투 replay 또는 전투 준비가 있으면 선행 퇴각 마커 이동을 생략한다. 패배로 확정된 위치는 전투 연출 후 지도 복귀 시 반영하며, 전투 없는 도주 선택의 이동 연출은 유지한다.

`ManualRewardSummaryDomainLogic.CreateRecoveredResources`는 `GetOrderedResourceIds`의 8종 자원을 모두 0으로 초기화한다. 차원 파편·결정이 빠진 전리품 표 때문에 정상 조우 전투가 `RIVAL_PLUNDER_RESOURCE_INVALID`로 거절되던 불일치를 제거한다. 전리품 수량 검증은 그대로 유지한다. `ManualExplorationMapGraphPresenterLogic.SupportRender`는 상세 signature가 같아도 조우 선택창을 서버 snapshot과 다시 맞추며, 남은 조우는 지도 명령을 잠근다. `RuleCodexUILogic.PositionHelpButton`은 탐험 포기 버튼 오른쪽에 도움말을 배치한다.

### 즉시 보상 복귀 표시 복원 (2026-09-15)

`UITransitionLogic.Request`의 즉시 전환도 `RestingFadeAlphas`에 보관한 대상 루트 알파를 복원하고 캔버스 입력을 활성화한다. 교차 페이드 종료 시 숨긴 탐험 루트가 알파 0으로 재사용되던 문제를 방지하며, 복원한 캐시 항목은 소비한다. `RewardSummaryUILogic.OpenPrepared`는 authored 760×840 세로 창 크기를 유지한다. `BGMStateLogic`은 SHOW_EXPEDITION_LEVEL_UP·OPEN_LEVEL_UP_SUMMARY 및 REWARD_SUMMARY를 RESULT 음악 상태로 해석한다.

탐험 중 `OPEN_RULE_CODEX`(현재 탐험 화면에는 진입점 없음, 2026-10-02 도움말 오버레이로 대체)와 `RESUME_MANUAL`은 즉시 전환 경로를 사용한다. ManualRewardUnderlay는 도움말 배경을 보존하며 탐험 입력을 잠그고 복귀 시 복원한다. 탐험 가방은 ManualExplorationInventoryPresentationLogic.ApplyInventoryCell에서 공통 ItemGradePresentationLogic을 호출한다. 이전 ExplorationGradeStrip은 비활성화하고 셀 자식 GradeFrame으로 112×112 슬롯 하단에 다른 아이템 그리드와 동일한 위로 옅어지는 수평 등급 띠를 표시한다.

가방 셀은 `Inset → Icon → GradeFrame → Quantity`의 뒤→앞 순서를 보장한다. ApplyInventoryCell은 UILogic.SetSiblingIndex로 재사용된 셀의 아이콘·수량이 불투명 Inset 위에 오도록 복원한다. 신규 탐험·이어하기·자동탐험은 같은 표시 경계를 사용하며 보상 데이터는 바꾸지 않는다. 가방 회귀는 실제 템플릿 순서와 빈 칸·재사용·아이콘/수량 정리를 확인하고, 등급 하단 띠 회귀는 native list 포트와 실제 Maker 확인을 구분한다.

`PartyStatusHudUILogic.ApplyExplorationLayout`은 탐험 기동력 칩을 `PlayerPartyRoot`의 마지막 자식으로 붙여 반투명 배경보다 앞에 렌더링한다. 전투 레이아웃으로 바뀌면 저장한 원래 부모·앵커·위치로 복원하며 텍스트 바인딩 UUID는 유지한다. `PlayerRunStateClientProjectionSupportLogic.BuildPlayerMemberHud`는 활성 이벤트 효과를 `commonStatusRefs`와 대원별 `statusRefs`로 분리한다. 전체 대상 효과는 기동력 아래 공통 줄에 한 번만, 개인 효과는 HP바 아래에 표시한다. `PartyStatusHudPresenterLogic.BuildStatusTooltip`은 카탈로그를 변경하지 않고 현재 슬롯 DTO의 수치·남은 틱을 읽는다. 진행 응답으로 표시를 갱신하며 추가 DB 요청이나 저장은 없다.

저체력·보급품 부족 붉은 화면은 HUD에 표시된 값만 쓴다. `PartyStatusHudUILogic`이 지도 대원 행과 전투 재생의 player HP cue를 `LowHealthVignettePresenterLogic`(PRESENTATION, ClientOnly)에 넘기고, 이 클래스가 체력 경고가 있으면 그 단계를 유지하고, 체력이 정상일 때만 절대 보급품 수량(20 미만 WARN, 0 이하 CRITICAL)으로 `ScreenRoot/LowHealthVignette` 투명도를 정한다. `PresentManual`은 `ReportSupply`도 호출하며 전투 재생 소유권 동안에는 보급품만 갱신하고 체력은 재생 cue가 계속 소유한다. 서버 상태·저장과 무관하며 세션 리셋·소대 변경 때 `Clear`로 비운다.

식량 0 깜빡임과 식량부족 패퇴 암전(2026-10-15)은 `SupplyBlackoutOverlayLogic`(UISHELL, ClientOnly, `IllustratedLoadingUI/SupplyBlackout`)이 맡는다. `PartyStatusHudUILogic.PresentManual`이 붉은 화면 보고 옆에서 `ReportStarving(식량 0 이하 여부, exhaustionCount)`를 넘기고, 세션 리셋·소대 변경·종료 때 `Clear`한다. 패퇴는 `ManualExplorationRequestViewPolicyLogic`이 `run.injuryCause == "SUPPLY_EXHAUSTION"`에서 `plan.supplyRout`를 세우고 `ManualExplorationMapGraphRequestPresenterLogic.SupportApplySettlement`가 `BeginBlackout(payload, { covered })`로 넘긴다. 오버레이는 완전 암전 뒤 `IllustratedLoadingLogic:BeginCoveredRoute("SHOW_MANUAL_SETTLEMENT", …, 0, …)`로 정산을 이어 가며, 시작에 실패하면 호출자가 기존대로 지도를 끄고 직접 이동한다. 패퇴를 확정할 식량 0 이동은 결과보다 먼저 암전을 시작한다(2026-10-18): 서버 `PlayerRunStateClientProjectionSupportLogic.ProjectClientPlayerParty`가 표시 전용 `exhaustionRoutCount`를 싣고, `SupportSendCommand`가 `MOVE_PARTY` 전송 시 `PredictsSupplyRout`(식량 0 이하·`exhaustionCount + 1 >= exhaustionRoutCount`)이면 `BeginPredictedBlackout({ pending = 요청 단계가 IDLE이 아님 })`을 부른다. 예측 암전은 결과 전까지 전환 바쁨을 잡지 않고 완전 암전에서 기다리며, 결과의 `BeginBlackout`이 확정하면 정산 커버로 넘기고, 확정 없이 요청이 끝나거나 다른 이동·시간 초과가 생기면 시야를 다시 연다. 완전 암전 중의 지도 이동 연출은 `IsScreenBlack`으로 건너뛴다. 같은 오버레이가 탈출 대기 연출(2026-10-18)도 맡는다. `ManualExplorationRequestPollSupportLogic.SupportSendCommand`가 `OPEN_REST_PORTS`·`USE_CENTRAL_GATE`를 보낸 직후 `BeginEscapeWait({ pending })`로 화면을 검게 덮고 문구를 띄우며, `UIPresentationEvent` NAVIGATION이 정산 화면으로 가면 정산 커버 위에 머물다가 `IllustratedLoadingLogic.IsCoveredRevealing()`에 맞춰 사라지고, 다른 이동·정산 없는 응답·시간 초과면 지도로 되돌아온다. 서버 정산 경로는 바꾸지 않는다.

탐험 식량 게이지도 표시 전용이다. `ManualExplorationUILogic.UpdateExplorationHudLayout`은 서버가 내려준 `supply/maxSupply` 비율만 `ExplorationSupplyGaugePresenterLogic`(PRESENTATION, ClientOnly)에 넘기고, 이 클래스가 `Track/Fill` 폭을 `OnUpdate`에서 목표 비율까지 보간한다. 공용 공지 팝업의 던전 모양은 `HubThemeLogic.BeforeRoute`가 공용 테마 행을 적용한 직후 던전 문맥일 때 `DungeonUISkinLogic.ApplyNoticePopup`을 불러 입힌다.

정비·창고의 공통 제목/배율은 UILargeScreenLayoutLogic이 단독 소유한다. MaintenanceDetailLayoutLogic의 갤러리 렌더 및 WarehousePresentationLogic.ApplyHeader는 구 제목 좌표를 복원하지 않는다. 대원 탭 전환은 이력·선택 정리보다 먼저 갤러리를 숨긴다. `MaintenanceDetailLayoutLogic.ArmGalleryReveal`은 템플릿과 풀 전체의 `MotionContent`를 비활성화하고 이전 초상화 요청을 무효화한 뒤 `MANAGEMENT_GALLERY` 채움 창을 연다. 비동기 `Refresh`가 첫 페이지의 1번부터 모든 셀을 배정하고 다음 프레임에도 같은 배정이 유지되어야 `IsMemberPageReady`가 목록 가림을 푼다. `StageHidden`으로 이름·상태·초상화를 숨긴 채 준비하며, 초상화는 `PreloadAppearancesDetailed` 완료 뒤 현재 방문·셀 요청에만 `Apply`한다. `WaitUntil`은 시간 초과로 건너뛰지 않고 준비 완료의 다음 프레임 이후 `Order` 순번대로 한 장씩 공개한다. 리소스 실패 시 이전 외형을 숨긴 빈 초상화로 해당 카드를 공개하고, 공개 완료 뒤 스크롤을 허용한다. 같은 대원의 일반 갱신은 재등장 없이 반영하며 재사용 셀은 `CancelCard`로 이전 작업을 폐기한다. Quick 패널의 흰색 바탕은 항상 유지하고 내부 내용만 대원 선택 뒤 표시한다. 교관 목록은 준비된 셀에 기존 ALPHA 순차 연출을 적용한다. 서버 데이터·저장 형식은 변경하지 않는다. 우편함·이벤트·설정의 제목과 내부 배치는 각 .ui에서 지정한다.

- 2026-09-16 안전 영역 정렬: `UILargeScreenLayoutLogic.Apply`의 모든 L 화면은 안전 영역 중앙과 전체 폭으로 배치한다. 비대칭 좌우 여백을 본문 폭에서 중복 차감하지 않는다. 전체 화면 배경·상단 장식만 실제 화면 중심 오프셋을 사용한다. 본부 자원 3종은 하나의 `ResourceChip` 배경으로 감싸며, 차원결정 숫자 오른쪽 여백을 줄인다. 미니게임 테스트·운영 버튼은 시설 패널 하단 안쪽에 배치한다.

메인 상단은 왼쪽에 레벨·마크·이름, 중앙에 자원 3종과 ResourceChip, 오른쪽에 이벤트 → 우편 → 설정 순서로 배치한다. 양끝은 안전 영역에서 24 UI 단위 안쪽에 맞추고 서버 상태는 오른쪽 아이콘 묶음 왼편에 둔다. 자원 3종·ResourceChip·결정 툴팁 영역은 HOME 탭에서만 켜고 챔피언십·연맹·기록 등 본부의 다른 탭에서는 `HeadquartersNavigationSupportLogic.ApplyNavigationChrome`이 끈다(2026-10-03).

로딩 진입은 처음부터 불투명한 StartupBlackout으로 전체 화면을 가린다. 이미지 준비·해상도 샘플 안정 및 실제 그림 위치/크기·뷰포트 0.5초 안정, 화면 덮기 보정 완료 후 가림막을 페이드 없이 즉시 해제한다. 로딩 중 뷰포트가 바뀌면 보정 전에 다시 가린다. 본부 리그 표의 열 제목은 ColumnName/Played/Points/Score로 분리하여 기존 데이터 열과 같은 가로 영역에 중앙 정렬한다. 데이터 행의 위치는 유지한다.

### 출시 저장 보호 경계 (2026-09-20)

`PlayerSaveCoordinatorComponent`는 업무 직렬화와 저장 generation을 유지하며 `BuildPersistenceContext`의 명시적 getter/setter·ACK·업무 호출만 `PersistenceRecoverySupportLogic`과 `PersistenceWritePipelineLogic`에 전달한다. 복구 helper는 원본 Component를 동적 proxy로 받지 않고, 퇴장 저장을 비동기로 이전하지 않는다. `PersistenceResiliencePortLogic`의 보고·수리·후속 업무·대상 RPC 포트는 `PersistenceCompositionLogic`이 설치한다. `LiveOpsJournalStorageLogic.AccountObservationPort`는 보관 삭제 전에 현재 쓰기 barrier를 확인하고, 리그 상자에는 이미 확정된 거래 ID의 복사 DTO만 제공한다. 빈 저장 문자열은 미존재로 바꾸지 않으며 충돌/형식 오류가 확인된 복구는 반복 조회 대신 격리를 유지한다.

`PlayerDBManagerComponent`는 MSW가 생성한 계정 엔티티에서 읽기·완전성 확인·변환·검증을 수행한다. 자체 세션 토큰·소유자 목록·잠금 확보/해제는 없다. `PersistenceSessionOwnershipLogic`는 실행 코드 없는 호환용 빈 타입이다. 같은 컴포넌트의 중복 로드는 IsLoading으로 막는다. 기존 계정의 도메인 누락은 기본값 생성이 아닌 복구 필요 실패다. 불확실한 저장은 현재 엔티티의 gate를 닫으며 퇴장 저장은 `UserLeaveEvent` 호출 경계에서 끝낸다. 서버 수명·재접속은 [MSW 책임 경계](Operations/MSW_Responsibility_Boundary.md)를 따른다. `PersistenceRecoveryLogic`는 릴리스별 최초 마이그레이션 전 원본과 참조 그래프를 별도 키에 보관한다. 보관 실패 시 주 계정 쓰기를 막는다. 계정 묶음 릴리스의 `ReleaseId`는 `account-bundle-20260924`이며 물리 원본 바이트를 그대로 보관한 뒤 논리 도메인으로 확장해 참조 그래프를 검증한다. 이전 릴리스 사본은 덮어쓰지 않는다.

`OperationalFlagLogic`는 공지 Revision과 독립된 저장 문서·알림·30초 재조회로 갱신한다. 오래된/실패한 조회로 신규 업무를 허용하지 않는다. `GameRequestBridgeSupportLogic`의 인증된 변경 요청은 `OperationalRequestApplicationLogic`에서 서버 작업명별 운영 차단을 확인한다. 기존 결제 전달·탐험/시설 정산·시장 우편 복구는 신규 업무와 구분한다. 상세 계약은 `Docs/Operations/Live_Release_Hardening.md`를 따른다.

치료 즉시완료는 기존 FacilityJobApplicationLogic의 치료 수령 UoW를 재사용하며, 메소 차감·작업 완료·대원 회복을 분리 저장하지 않는다. v3 패배는 ExplorationCombatDefeatDomainLogic에서 심각도를 확정하며 수동·자동 정산은 resolvedCombatInjuries를 적용하고 같은 전투 원인을 재추첨하지 않는다. 경상은 귀환 정산에서 제거한다.

### 보상 정산 표현 경계 (2026-09-20)

ManualRewardSummaryHandoffLogic은 현재 run의 FINISHED_UNCLAIMED 및 runId/version 일치 여부로 마지막 조우의 즉시 전리품을 원정 결과에 통합한다. 리플레이 ACK와 권위 있는 보상 계산은 기존 경로를 유지하며, FinalEncounterSummary는 표시용 참고 정보로만 사용한다. ExpeditionPresentationSupportLogic은 claim 성공 payload의 cargo와 최신 snapshot을 등록된 context capability로 보상 화면에 전달하며, RewardSummaryUILogic 화면 소유자 객체를 직접 참조하지 않는다. 정산 연출의 자연 종료·빠른 완료는 CompleteFinalSettlementPresentation으로 합쳐지고, 지급 요청 없이 최종 HUD·행·메소 구성을 정착시킨다. 확인 시 보관한 완료 콜백을 비운 뒤 호출해 화면 복귀를 한 번만 실행한다.

`ExplorationSettlementServiceLogic.ClaimManual`의 완료 후 재요청도 기존 `settlement.cargo` 복사본을 응답한다. 최소 `EPHEMERAL_RUN_V1` 헤더에 cargo가 없으면 같은 settlement ID·runId의 기존 `RunHistory.entries[].summary`에서 지급된 아이템·지갑 자원·마나석 환전·메소 보너스 내역만 복원한다. 지급 단계를 재실행하거나 저장 형식을 바꾸지 않으며, 일치하는 기록이 없으면 보상을 추정하지 않는다. 최종 정산 HUD는 `ResourceHudPresentationLogic.BuildGoldOnlyText/ApplyGoldOnly`로 메소만 표시하고, 초기값·카운트업·빠른 완료·모션 최소화에 같은 형식을 쓴다.

### 진단 상세·경제 증거 연결 (2026-09-20)

문의 format 3는 오류 코드, 요청/업무 ID, 처리 단계·시간, 화면/일부 탭, 빌드·콘텐츠·밸런스 버전을 통합 동의 후 자동 첨부한다. 2시간/500묶음의 수집 범위와 통합 동의 opt-in을 유지하며 보유한 모든 묶음을 분할 전송·저장한다. 개별 요청 기록은 합치지 않으며 TIMEOUT 이후의 성공도 LATE_RESPONSE로 보존한다. 운영 조회의 선택 입력에 구매 ID 또는 `ref:요청ID`/`ref:업무ID`를 사용할 수 있다. RunHistory를 포함한 9개 도메인을 읽되 게임 상태 변경은 하지 않는다.

Resources의 선택 필드 `supportReceipts`는 상점/우편의 당시 처리 요약(최대 20건, JSON 3,500바이트)을 기존 저장에 동봉한다. 계정 마이그레이션·기본값 생성·별도 저장 호출은 추가하지 않는다. 누락된 과거 기록은 재구성하지 않는다. 이 보조 필드는 지급/중복 방지 판정에 사용하지 않는다. 저장 실패 시 기존 UoW와 함께 롤백된다. 상세 계약과 빌드 ID 생성 절차는 문의 운영 문서의 format 3 절을 따른다.


### 2026-09-20 결산 문의 근거 연결

`ExplorationSettlementServiceLogic.RecordClaimEvidence`는 기존 RunHistory 행에 최초 수령 요청 ID와
`claimEvidenceVersion=1`/`claimState=COMPLETE`를 보상과 동일 UoW로 저장한다. 실패 시 함께 복원되며 중복 요청은 갱신하지 않는다.
신규 이력은 실행에 존재하는 시드·던전·규칙/콘텐츠/밸런스 버전과 자동 탐험 아카이브 참조/만료 시각도 보관한다.
모두 선택 필드이며 schemaVersion·코덱 ID·보관 한도를 변경하지 않는다. 과거 이력의 누락값을 추정하지 않는다.
운영 조회 reportVersion 3은 중첩 결산 ID, 중단 단계, 당시 보상 항목과 재현 자료 참조를 읽기 전용으로 표시한다.
예정 cargo는 지급 증명이 아니며 완료/중단/단순 보관 기록을 구별한다. 재현 본문 로드·자동 보상·추가 저장 호출은 없다.


### 문의 조사 자료 조합 (2026-09-21)

운영 문의함의 **이 문의 로그 다운로드**는 공식 HttpService와 LiveOps HTTPS 설정으로 Oracle 수집기에 전송한다. 수집기는 분석 문서와 분리된 `support.sqlite`에 export ID 단위로 원자 저장하며 동일 재시도는 멱등 처리하고 충돌은 거절한다. `tools/msw/liveops/StartSupportExports.cmd`가 인증된 목록·파일 API에서 새 자료를 내려받아 `SupportExports/MAKER/` 또는 `SupportExports/PUBLISHED/`에 원본 JSON과 HTML을 저장한다. ID를 비우면 접수 당시 자료만 사용하고, 입력하면 현재 계정/관련 기록 심화 조회를 사용한다. 최대 1,200,000바이트이며 길이·체크섬·SHA-256·스키마 검증 전에는 저장 완료나 PC 커서를 전진시키지 않는다. 수동 내보내기 UI의 STORED는 Oracle 커밋 및 선택 문의의 5분 유효 링크 발급 완료다. 자동 보관의 archive.state=STORED는 외부 원자 저장 ACK이며 링크 발급·PC 파일 저장과 별개다. 표시된 주소를 브라우저에 붙여넣어 해당 문의의 HTML/JSON을 받으며 프로젝트·Python·CMD가 필요하지 않다. 만료 후 다시 요청하며 PC 저장 여부는 브라우저 다운로드 목록에서 확인한다. tools/msw/liveops/StartSupportExports.cmd는 이미 내보낸 자료의 선택적 일괄 보관 도구다. Discord에는 문의·접속 장애 요약 알림을 보내며 MSW 엔진 전체 로그는 사용하지 않는다.

문의 근거 수집은 기존 `OperatorAccountInspectionLogic.Case*`에 모아 Application 간 호출과 Bridge 역참조를 피한다. `SupportCaseReplayLogic`/`SupportCaseMarketLogic`은 읽기 파사드이며 수동 아카이브 검증은 `DungeonExplorationRulesSupportLogic.ValidateManualReplayArchive`를 공유한다. 기존 `ExplorationSettlementApplicationLogic.ValidateManualReplayArchive`는 이 규칙에 위임한다.

## 라이브 운영 조회·분석 경계 (2026-09-21)

계정 내보내기 권한은 `OperatorDataExplorerLogic.ExportAccount`의 읽기 전후 검사와 `ExportPart`의 매 요청 검사로 공통 강제한다. `GameRequestBridgeFeatureLogic`의 화면 RPC도 이 경계를 통과하며, 자기 플레이어 인증만으로 다른 계정 데이터를 내보낼 수 없다. 게시 명부의 활성 `ACCOUNT_READ` 권한(운영자 및 위임된 READ 역할)을 요구하고, 회수·만료·명부 읽기 실패 시 `CAPABILITY_FORBIDDEN`과 함께 호출자의 내보내기 캐시를 제거한다. 기존 Maker 개발 권한과 조사 자료의 필드 범위는 유지한다.

클라이언트 공개 표시 사본은 정확한 검색/계정·분류별 최대12개, 각 사본의 이전/앞으로 배치는 각각 최대4개를 보관한다. `CopyDisplayTable`은 깊이16·항목50,000 한도의 재귀 plain DTO 복사이며 JSON 복사를 사용하지 않는다. 가변 별칭·메타테이블·엔진 객체·콜백·순환 참조를 보관하지 않고 지원하지 않는 값은 명시 오류로 드러낸다. 진단 원문은 이 캐시에 넣지 않고 운영자 계정 변경·확정 권한 상실·OnEndPlay에서 비운다. 상단 `DataFreshness`는 초 단위 KST 성공 시각과 상태, 별도 원천 관찰 시각을 표시한다. 명부 열거의 네이티브 GetUserDataStoragePagesAndWait 비용은 ListDataStorage, 항목 GetPagesAndWait는 별도 List 버킷이며 모델 크레딧은 실제 청구 잔액의 증거가 아니다.

서버의 임시 보관 수명: `SharedStorageLogic.LastKnownGood`는 최근 정상 읽기·쓰기 순서로 최대 256개, 키와 값 문자열 합계 2MiB를 보관한다. 초과 항목을 축출해도 영구 데이터는 바뀌지 않으며, 캐시가 없는 읽기 실패는 기존 실패 응답을 반환한다. `DialogFlowLogic`의 대화 상태는 완료·취소뿐 아니라 `PlayerBootstrapLogic.OnUserLeave`에서도 제거한다. `OperatorPlayerDetailLogic`의 계정 상세 스냅샷은 생성 후 120초, `OperatorPlayerDirectoryLogic`과 `OperatorAccountAuditStorageLogic`의 조회 커서는 마지막 사용 후 600초가 지나면 무효화하며, 10초 간격의 메모리 정리에서 회수한다. 퇴장과 `OnEndPlay`에서도 해당 조회를 제거한다. 감사 조회는 마지막 결과 페이지를 반환한 즉시 전체 조회를 제거하고, 계정 목록은 정렬된 페이지 재사용 기간 동안 결과만 보관하며 완료된 네이티브 페이지 객체는 해제한다. 읽기 대기 중 취소된 조회는 늦은 응답으로 재등록하지 않는다. 만료 정리에는 DataStorage 호출이 없고 퇴장 저장은 기존 `UserLeaveEvent` 경로를 유지한다.

`SharedStorageLogic`의 기존 GET/SET/CAS 실패 주입은 설정과 사용 시점 모두 `CanInjectFailure`를 통과해야 한다. Maker 실행과 검증된 메모리 정책의 `RESILIENCE_FAULT_INJECTION_ENABLED`가 함께 필요하며, Published는 다른 조건보다 먼저 거절한다. 미리 설정된 횟수·플래그 전환·정책 예외로 게시 환경에 주입이 들어갈 수 없다. 플래그 OFF에서는 남은 횟수를 소비하지 않고 적용을 중지하며 `OnEndPlay`에서 제거한다. 검사 자체는 DataStorage를 호출하지 않는다. 이 기존 공유 포트의 보호는 전체 C 시나리오용 Maker 독립 저장 포트 구현·검증과 별개다.

입력 형식 수집은 `PlayerBootstrapWorkflowSupportLogic.StageInputShapes`가 기존 decode 결과를 migration 전에 `ResilienceShapeLogic`의 공개 경로 계약으로 투영하고, `ObserveActivation` 성공 뒤에만 기존 reporter 큐에 넘긴다. 큐에는 정규화된 형식만 남고 원문 참조·값·ID·계정 식별자는 남지 않는다. 격리/물리 의존 영역은 제외하고 미지원 schema/codec·잘림은 incomplete로 표시한다. NEW 입력은 기존 bootstrap의 전체 부재 판정 witness와 정확13키·성공 activation·격리0을 요구하며, 반환 계정의 부분 누락을 ABSENT 정상 표본으로 승격하지 않는다. 새 load에서 witness를 초기화한다. 수집 실패는 로그인·경제 상태와 분리되고 기존 HTTP 예산/유한 큐를 재사용해 DataStorage 추가0이다. collector는 world/environment/build/domain/hash로 중복 제거하며 계정별 고유 인원은 추정하지 않는다. wire/상한·B2 합성 코퍼스·현재 호스트 검증 범위는 [Live_Release_Hardening](Operations/Live_Release_Hardening.md#b-배포-게이트형식-코퍼스와-c-장애-주입), 실행은 기존 Release_Runbook이 정본이다. 게임 저장 키·스키마·구버전 reader에는 변경이 없다.

`OperatorDataExplorerLogic`은 공식 사용자 저장소 페이지 API와 13개 도메인 읽기 허용 목록을 사용한다. `OperatorInspectionPolicyLogic`의 순수 형식 검증을 기존 계정 조회와 공유하고 네이티브 저장 접근은 `SharedStorageLogic`의 제한된 포트를 거친다. `OperatorCaseManagementLogic`·`OperatorBulkMailLogic`·`OperatorRestrictionLogic`은 별도 운영 저장소의 사건, 고정 우편 작업, 공유 게임 정책을 CAS로 갱신한다. `OperatorCommandLogic.ManageRole`은 활성 보안 관리자 권한과 최신 운영자 명부를 확인하고 ProfileCode를 대상으로 역할을 지정한다. 기존 서버 허용 목록·시도/결과 감사를 공통 진입점으로 유지한다. `OperationsAdminUI`는 1840×1000 기준 L 화면(Blue Soft Volume)으로 계정 표 5행과 업무별 폼 실행을 제공하며, `OperatorOperationLogic.Resume`은 승인 작업 재개(`RequestResumeOperatorOperation`, RPC 158)와 영수증 조정을 소유해 대상 계정 경계에서 멱등성을 보장한다.

`OperatorOperationStorageLogic`은 운영 작업 인박스의 최초 생성자만 `DE_OPERATOR_INBOX_INIT_V1`에서 선택한다. 운영 작업 저장소·대상 프로필 범위의 빈 인박스를 한 번 생성한 뒤, 첫 작업을 포함한 모든 참조 추가는 최신 문서에 대한 기존 CAS 경로를 사용한다. 경쟁자가 먼저 추가한 참조를 오래된 최초 본문으로 덮지 않으며, 생성 성공 뒤 선출값을 다시 0으로 만들지 않는다. 확실히 거절된 저장과 최신 조회로 확인한 미존재만 재선출을 허용하고, 결과가 불명확한 최초 쓰기는 무조건 재전송하지 않는다. 선출 또는 최초 저장 결과가 불명확하고 문서도 확인되지 않는 경우에는 성공으로 응답하거나 자동 재초기화가 가능하다고 보장하지 않는다. 이는 공용 업무 문서 초기화이며 계정 세션·소유권 잠금이 아니다.

`PersonalMailQueueStorageLogic`은 기존 `PersonalMailDeliveryLogic`에서 수신자 큐 읽기·CAS 등록을 분리한 저장 포트다. 기존 Queue 진입점은 성공 후 즉시 배달 힌트를 유지한다. 일괄 보상은 같은 저장 포트와 deliveryId 중복 방지를 사용하며 온라인 계정 변경을 직접 호출하지 않는다. 기존 로그인·우편함/주기 갱신이 큐를 반영한다.

문의 quota·분할 본문, 운영 계정 목록·요약·감사·영수증, 우편 최초 생성자 선출의 실제 저장 호출은 기존 `DiagnosticLogLogic`의 예외 격리 관측으로 집계한다. 목록의 다음 페이지는 같은 조회 문맥을 이어 쓰며, 문의 본문 바이트는 호출자가 이미 읽은 페이지에서만 계산한다. 문의 삭제는 헤더 검증을 통과해 실제 삭제를 호출할 때만 기록하고, 조각 동반 삭제는 실제 `TransactDeleteAndWait`와 키 수를 기록한다. 그 추정 비용은 보존 공식 문서 p1045의 Transact/Batch 2배 모델이며 최신 플랫폼 과금 검증을 뜻하지 않는다. 진단 버킷 상한·비식별 값만의 출력·기존 저장 결과·재시도·ACK 경계는 유지한다.

`LiveOpsObservationLogic`은 서버 응답 및 `PersistenceUnitOfWorkLogic`의 저장 결과/성공한 재화 순변화를 비권위 표본으로 모아 15분마다 저장한다. 예외는 기존 저장 결과를 바꾸지 않는다. 30일 보존 표본만 자기 namespace에서 제한적으로 정리한다. 일반 행동 분석은 `LiveOpsAnalyticsLogic`가 메모리 큐에만 담고, `ANALYTICS_CAPTURE_ENABLED`가 켜진 동안 기존 수집기의 `DE_ANALYTICS_BATCH`로 보낸다. 기본값은 켜짐이며 운영 override로 끌 수 있다. `LiveOpsJournalStorageLogic`의 5분 보관 워커는 거래·활동 보관과 함께 접속 중인 계정마다 UTC 하루 한 번 `AccountArchiveCompositionLogic`이 설치한 `AccountExportReadPort` → `AccountExportReadLogic:BuildAccountExport`로 저장본 스냅샷(`DE_ACCOUNT_EXPORT`, `trigger=AUTO_DAILY`)을 보낸다. 계정당 하루 배치 읽기 1회·전송 1회이며, 읽기·전송 실패는 다음 차례에 재시도하고 소유자 확인 실패는 그날 다시 읽지 않는다. 운영자 `accounts archive`는 접속하지 않은 계정까지 훑는 별도 경로로 남는다. 지표 계산의 권위는 `tools/msw/liveops/analytics.py`와 SQLite이며, `StartAnalytics.cmd`가 로컬 화면을 연다. 브라우저는 집계와 페이지를 표시한다. [운영 문서](Operations/LiveOps_Console.md)

분석 큐는 사건 순번과 별개의 배치 순번을 사용하고, ACK 확인 전에는 같은 배치 ID·본문으로 재시도한다. 전송 중 들어온 사건은 현재 큐에서 ACK에 포함된 사건 ID만 제거해 보존한다. 분할은 최대 128건과 전체 JSON 봉투의 UTF-8 65,536바이트를 함께 적용하며 수집기의 기존 단일 사건 예외는 유지한다. 10분을 초과한 사건은 큐와 바이트 집계에서 함께 제거하고, 만료로 재시도 본문이 달라지면 새 배치 ID를 발급한다. 큐·재시도는 메모리에만 있고 기존 분당 8회 시도 한도와 업무 저장 경계는 바꾸지 않는다.

`analytics_store.Importer`는 기본 `ANALYTICS` 자료를 저장하기 전에 문서별 허용 필드와 가명 참조로 구성하며 `raw_records`에도 전체 계정 도메인·원문 계정 식별자를 남기지 않는다. `OWNER_INSPECTION`과 원본 수집 DB는 기존 운영자 상세 자료로 분리한다. `HMAC_SCOPE_V1` 이전 반출물은 자동 변환되지 않아 원본에서 재생성해야 한다. 탐험 사실 투영은 늦은 입장 기록으로 누락된 입장 정보만 보완하고 이미 확인한 종료·정산 결과를 보존한다.

`DE_ACCOUNT_EXPORT`의 중복 판정은 가명 원천 기록의 `source_content_hmac`으로 비공개 도메인의 내용 변경도 구분한다. 기존 가명화 키와 scope별 `document-content-v1` namespace를 사용하며 원문 도메인이나 비밀키를 저장하지 않는다. 같은 반출 ID의 대원·장비·탐험 결과가 달라지면 `DOCUMENT_CONFLICT`로 중단하고 이전 READY 파일을 보존한다. 동일 본문 재전송과 새 ID의 정상 반출은 유지하며, 기존 SQLite 스키마·계정 저장·수집 원본은 변경하지 않는다.

`Importer._from_batch_event`는 검증된 사건 공통 필드의 실행·접속·작업 식별자와 발생기 순번·빌드·레벨·모드를 보존한다. 성장 사실의 `run_id`와 활동창의 `connection_id`도 이 변환된 사건 참조에 연결하고, 부재 값은 미상으로 유지한다.

`Importer._gross`는 동일 scope·거래·재화의 항목을 합칠 때 뒤늦게 관측된 시작/종료 잔액으로 비어 있는 값만 보완한다. 이미 확인한 잔액과 gross/net 합산·재전송 중복 제거는 유지하며, 관측되지 않은 잔액을 만들지 않는다. 따라서 잔액을 가진 항목이 나중에 들어왔다는 이유로 거래별 검산이 미상으로 빠지지 않는다.

후속 수집 경로 `accounts scan`은 서버의 일시적 페이지 핸들과 진행 위치를 유지하며 단계당 한 계정만 읽는다. `scan-next`의 예상 위치가 직전 단계이면 저장된 첫 조각을 재전송하고 다음 계정으로 넘어가지 않는다. 읽기 실패는 위치를 보존하고 `scan-skip`의 명시적 위치 확인 때만 실패로 기록해 넘긴다. 콘솔은 요청 ID가 일치하는 응답을 60,000자 한도 내 복사 묶음으로 모으고 복사 확인 전 추가 읽기를 멈춘다. 이 상태는 계정 세션 소유권과 무관하다.

`GameRequestBridgeSupportLogic.StartTiming` → `GameRequestBridgeComponent.SendTrackedResult` → 기존 계정 조사 파사드는 서버 처리 시간을 관측한다. `PlayerDBManagerComponent`의 성공 로드만 `ObserveLogin`에 전달한다. `AccountInitializationLogic`은 실제 새 계정에만 선택 필드 `PlayerCore.createdAtUtcMs`를 추가하며 기존 계정을 마이그레이션하거나 추가 저장하지 않는다. `PersistenceUnitOfWorkLogic.Begin`의 관측 ID는 성공 전후 경제 표본에 연결한다. 분석 화면은 `analytics.py`·SQLite의 지표 결과를 표시하고, 영구 거래·활동 자료의 리텐션은 확인된 관측 종료(`observationEndUtcMsExclusive`/`coverageBasis`)를 기준으로 계산한다. 레거시 표본 중복 제거·비용 누계 함수는 `analysis.js`에 남아 있으나 현재 화면에는 연결되지 않는다.

운영 영구 자료는 `LiveOpsJournalStorageLogic`(원자 저장의 opsjournal)·`LiveOpsActivityStorageLogic`(일별 opsactivity)으로 진단 표본과 분리한다. 활동일은 로드 완료한 PlayerDBManagerComponent가 최초 접속 및 온라인 UTC 날짜 전환에 기록한다. `LiveOpsTransportStorageLogic`은 서버 전용 비밀 설정으로 선택형 외부 SQLite 수집기에 전송한다. 연결 등록은 운영 설정의 `OperatorConnectionUILogic` → 기존 소유자 검증 RPC `RequestExecuteOperatorForm` → `OperatorConnectionLogic` 전용 분기로 처리하며, 일반 콘솔 토큰/명령 감사에 인증 정보를 넣지 않는다. SECURITY_ADMIN을 서버에서 검사하고 HTTP·감사 대기 후 재검사한다. 고정 Oracle 원점의 인증된 checkpoint 읽기에 성공한 설정만 현재 환경 저장소에 저장한다. 정확한 ACK 후 자체 분석 이력만 정리한다. `accounts archive`는 수집기 checkpoint로 재열거를 재개하고, `opsbulk run`은 저장 작업의 revision CAS와 매 단계 권한/감사로 자동 진행한다. 외부 수집기의 Discord 기능은 장애 집계 알림용이며, 문의와 접속 장애 요약 알림은 `SupportDiscordStorageLogic`이 MSW에서 같은 기존 웹훅으로 직접 보낸다. [연결·비용·보존 계약](../tools/msw/liveops/README.md).


### 문의 직접 알림 (2026-09-21)

문의 안내 버전 7은 통합 동의 후 게임 기록 자동 첨부, 운영자 Discord 알림, 통합 기록의 개발자 관리 서버 보관을 알린다. 기존 버전 5·6 문의의 알림 재시도도 계속 지원한다. 새 문의는 MSW 저장본의 discord 필드에 PENDING/SENDING/SENT/RETRY/BLOCKED 및 시도 횟수를 보존한다. SupportDiscordStorageLogic은 서버 전용 `config.webhook`으로 알림 채널에 문의 내용을 발송하며 전체 진단 로그는 포함하지 않는다. 접속 장애는 같은 알림 채널로 오류 번호·프로필 코드·시각·초기화 단계 등 제한된 진단 요약을 별도 전송한다. 첨부에 동의한 noticeVersion=7 저장 문의의 통합 기록은 `SupportInquiryArchiveStorageLogic`이 접수 당시 자료만 고정한 format1 본문으로 LiveOps HTTPS 수집기에 자동 보관한다. 기존 v7 inline/blob 저장본도 같은 조건으로 재발견하며 v5/v6는 자동 보관 동의로 추정하지 않고 원본 읽기·수동 내보내기를 유지한다. 운영자의 명시적 수동 내보내기도 계속 제공한다.

운영자 Discord 설정은 기존 opsconnection 비밀 폼에서 target=DISCORD로 분기한다. OperatorDiscordConnectionLogic이 SECURITY_ADMIN 재검사와 공식 incoming webhook GET 검증을 담당하고, OperatorConnectionStorageLogic은 기존 비버전/v1 private config를 추가 필드와 함께 보존해 저장·재조회한다. 주소·응답 원문은 결과/감사/진단에 포함하지 않는다. SupportDiscordStorageLogic.InvalidateConfiguration은 대기열을 유지한 채 설정 캐시만 무효화하며 늦은 설정 읽기의 재발행을 막는다.

경로 분리: `config.webhook`은 Discord 문의 알림 전용이고, 통합 기록은 LiveOps HTTPS 설정으로 Oracle에 보관한다. 통합 기록 내보내기 문서는 `DE_SUPPORT_CASE_EXPORT` 프로토콜을 사용해 Oracle 수집기의 `/ingest`로 전송되어 `support.sqlite`에 원자 저장되며, PC에서는 `tools/msw/liveops/StartSupportExports.cmd`와 `support_remote.py`가 인증된 `DE_SUPPORT_DOWNLOAD_TOKEN`으로 원본 JSON 및 HTML을 내려받는다. 신규 내보내기에 `exportWebhook`·Discord 봇·로그 채널은 사용하지 않는다. PC 다운로드 토큰은 ingest·분석 반출 토큰과 분리한다.

현재 `MonsterDropData`는 678행이다. 일반·정예 BASE 스킬석은 2%, 일반 보스는 8%이며 기존 테마·기여도·행운 보정을 유지한다. 히든·차원 보스는 등급별 1개씩인 신규 5개 스킬 중 던전 등급 상한까지 지닌 스킬마다 `BOSS_TIER_SKILL_STONE_CHANCE_BP`(역할×던전 등급×스킬 등급)로 각각 판정한다. 궁극 등급 보스 스킬석은 최상급에서만 나온다(테마·기여도 보정 전 히든 7%·차원 10%). CSV의 신규 보스 스킬석 45행은 소유권·설명 자료이며 해당 정산에서 중복 추첨하지 않는다. 영수증 키는 서로 같은 등급인 스킬도 구별하도록 skillId를 포함한다. 내부 `SKILL_STONE` 분류는 유지하고, 제거한 75종의 보유 스킬·스킬북 ID는 현행 교체 대상으로 전환한다.

스킬 시연 데이터 경계(2026-09-18): 공개 `MonsterSkillData`에 생성된 `dropSummary`만 전달한다. `MonsterSkillCatalogLogic.EnsureLoaded`의 `MonsterFullData` 대조는 서버에서만 실행하여 클라이언트 목록이 비는 문제를 막는다. `SkillShowcaseUILogic.ShowDropInfo`는 기존 상세 영역에서 효과 설명/스킬석 획득 정보를 전환하며 보상 지급이나 전투 실행을 하지 않는다.

## 보물상자 보상 계약 (2026-10-19)

`TreasureChestDomainLogic.ResolveUnlock`은 복사한 party에 자원·스킬석 약속을 적용하고, 아이템 실체화 성공 후에만 원본 party와 런 공유 상자 소모를 게시한다. 광석 추가 지급은 0, 마나석 기본 수량은 48/19/40/10, 차원 결정 파편은 고정 10개다. 마나석은 첫 채광·장애물 페널티 없음 기준 평균 가치의 하급 12회분 / 나머지 8회분을 목표로 반올림했으며, 기존 점수 보너스는 기본 수량에 추가 적용한다. 기본 스킬석은 일반 몬스터 등급 1개 확정이며 하급·중급·상급만 별도 8%로 다음 등급 1개를 더 준다. 최상급은 전설 1개만 지급한다.

기존 `pendingSkillStoneRewards`의 92%/8% 단일 지급 의미는 유지한다. 새 기본 지급은 기존 `pendingEventSkillStoneRewards`의 정확한 일반 몬스터 등급 경로를 사용하며, 추가 지급은 선택 필드 `pendingTreasureBonusSkillStoneRewards`로 구분한다(누락은 0). 현행 탐험은 같은 개방 처리 안에서 두 지급을 기존 `recoveredItems` 형식으로 기록하고 약속을 비운다. 구형 탐험은 추가 필드를 보존해 정산에서 처리한다. 저장 키·코덱 버전·기존 아이템 ID는 변경하지 않으며 기존 보상·광석·영수증은 소급 수정하지 않는다. 저장 코덱 왕복과 기존 약속·새 가방 보존은 호스트 회귀로 확인한다. 이미 실체화된 가방은 기존 reader와 호환되지만, 새 추가 지급 약속이 남은 구형 탐험을 처리하려면 이 reader가 필요하므로 해당 reader 없이 구버전 정산 코드만 롤백해서는 안 된다.

## 고유스킬 해금·선택·전승 계약 (2026-09-21)

- 획득 내역은 `uniqueSkillsByStage.stage1`~`stage5`에 정확한 `stageSkillId`로 저장합니다. `uniqueSkillId`는 최초 1차 ID의 호환 필드, `uniqueSkillLevel`은 최고 획득 차수, `equippedUniqueSkillId`는 현재 장착 ID입니다. 고유 슬롯에는 실제 보유한 스킬 중 1개를 장착하고 승급 시 이전 선택을 유지합니다. 기존 계통에서 이미 얻은 스킬은 한 번 이관하여 보존하며 이후 승급부터 독립 추첨합니다. 저장·재접속·거래 이전·승급 수령 재시도에서 획득 목록을 다시 추첨하지 않습니다. 알 수 없는 ID·잘못된 차수·불연속 내역은 검증에서 거절합니다. 승급 지급은 `GrantPromotionSkill`로 기존 작업 수령 트랜잭션에 포함한다.
- `RequestEquipUniqueSkill` → `SkillEquipmentApplicationLogic:EquipUniqueSkill` → `CharacterDataComponent:EquipUniqueSkill`이 소유권·로드·버전·탐험 잠금·시설 작업·실제 획득 목록·차수 여부를 검증하고 Characters UoW로 저장한다. `UniqueSkillEvolutionCatalogLogic.ValidateDedicatedSelection`은 5번 슬롯의 구형 계통 ID도 메타데이터의 `inheritedLevel`로 해석해 같은 실제 차수의 중복을 거절한다. 스킬 관리 `CanChange`가 같은 정책을 사용하며 서로 다른 차수는 합치지 않는다. 일반 슬롯 수 1~5개는 그대로다.
- `RequestEquipFifthSlotUniqueSkill`은 4차 승급의 5번 슬롯에 획득한 고유스킬을 추가 장착한다. `OWNED_UNIQUE` 출처를 소유 목록으로 검증하고 몬스터 스킬 이관에서 보존한다. 실제 교체 시 슬롯 숙련도를 초기화하고 기존 환급을 Characters·Inventory UoW에서 원자 적용한다. 고유 슬롯과 동일 스킬 중복 장착은 거절한다. `ownedSlotUniqueSkillIds`·`skillMastery`는 공개 스냅샷과 전투 유닛까지 전달하며 추가 고유스킬의 정확한 차수·숙련도 효과와 공용 MP를 사용한다.
- `SkillInheritancePolicyLogic:BuildCandidates`가 UI와 서버의 은퇴 후보를 공유한다. 해금한 고유 및 장착 일반 스킬에서 1~4등급만 허용하며 선택한 ID·등급을 교관에 그대로 저장한다. 5등급은 사유와 함께 비활성화한다.
- 전투 스냅샷은 장착한 고유 단계와 `inheritedUniqueSkillIds`를 고정한다. 해금 수가 전투 단계로 사용되지 않는다. 공개 비동기 스냅샷도 전승 단계 목록을 보존한다.
- `UniqueSkillEvolutionCombatLogic`은 각 스킬의 상태를 분리한다. 액티브/혼합이 하나라도 있으면 공유 최대 MP는 3이고, 고유 슬롯 → 일반 슬롯 순서에서 발동 가능한 스킬을 순환 사용한다. 성공 시에만 MP를 소비하고 다음 순서로 이동한다. 패시브는 MP를 쓰지 않으며 같은 정확한 단계 ID는 중복 발동하지 않는다. 전투 버전은 `placement-hex-56-monster-balance-v12`이며 이전 기록은 재계산하지 않는다.

### 탐험가방 정렬·버리기와 비상 탈출

`ManualProgressionCargoSupportLogic.BuildOrderedBagRows`가 클라이언트 목록과 정산 선택 순서를 함께 소유합니다. `party.cargoOrder`는 기존 ActiveRun 저장에 포함됩니다. `BAG_SWAP`·`BAG_DISCARD`·`BAG_SORT`는 소유권·버전·중복 action ID 확인 후 기존 UoW에서만 처리하며 시간 진행을 호출하지 않습니다. `BAG_SORT`는 인자 없이 서버가 `ApplyBagSort`로 `cargoOrder`를 다시 씁니다(명령 인자 160자 제한 때문에 순서를 클라이언트가 보내지 않음). 정렬 키는 등급 내림차순, 같은 등급 안에서 스킬석·장비·소비·재료·자원 순, 동률은 기존 순서(안정 정렬)입니다. 등급은 `GrowthItemCatalogLogic.ResolveItemGrade`/`GradeOrder`(CATALOG)가 소유하고 클라이언트 등급 띠의 `ItemGradePresentationLogic.ResolveGrade`도 이를 위임 호출하므로 서버 정렬과 화면 색이 같은 기준을 씁니다. 드롭 영수증은 버리기 후에도 보존해 재생성을 막습니다. `SettlementLogic` v9는 비상 탈출 때 가방 위쪽 10종류를 선택한 복사본으로 아이템·환전 메소를 계산하고 경험치 100%를 지급합니다. `cargo.emergencyBag`에 회수·제외 종류를 기록하며 기존 정산 영수증은 불변입니다. 2026-10-11부터 새 cargo에는 손실이 있을 때만 표시 전용 선택 필드 `cargo.lostRows`(전량 보존 기준 회수량 − 지급량, `SettlementLogic.BuildLostLootRows`, 실패 시 필드만 생략)가 붙으며 지급·RunHistory는 읽지 않습니다. `RewardSummaryUILogic`은 필드가 없으면 손실 없음 연출을 씁니다.

### 운영관리 프론트 보완 (2026-09-22)

운영 사건은 `문의·사건 → 운영 사건 목록/새 사건`에서 직접 생성·조회·수정한다. 상태·심각도·분류·담당자·관련 사고·대상 계정·증거·처리 결과·재발 방지·메모의 10개 항목을 페이지로 제공하고, 전체 값을 1800자 입력란에서 수정한다. `이 사건으로 보상`은 사건 번호를 선택 계정 보상에 넘긴다. 사건 수정은 읽은 revision으로 충돌을 검사한다. 카탈로그 재진입은 최신 서버 스냅샷을 요청하지만 응답 적용은 다시 요청하지 않으며 다른 작업 양식을 덮어쓰지 않는다. 예약 공지 본문은 따옴표와 `|`를 보존한다. 우편 검토에는 `attachmentJson`의 보상과 수량을 표시한다. Maker 테스트 5개는 설정·도구에서 직접 실행하며, 인자가 없는 요청은 빈 Lua 테이블을 JSON에 넣지 않는다. 복원 확정은 응답 전 중복 클릭을 막는다.

- 제단 소환: `HiddenBossAltarDomainLogic`은 EVENT→ALTAR 배치, 탐험 인벤토리 제물 검증·소모, `hiddenBoss.summonDueTick`/`summonNodeId` 예약과 기존 저장 배치 이관을 소유한다. `AdvanceDungeonTick`에서 15틱 후 활성화하며 `HiddenBossAltarPresenterLogic`은 기존 이벤트 창 안의 일러스트·세 선택지·비활성 버튼을 표시한다. A/B 이벤트는 생성하지 않으며 꽃 채집의 지배자 강화는 유지한다. `ApplyRivalPlunderPlan`은 전투 영수증과 함께 원한 서린 결정 1개를 지급한다.
- 던전 전용 반출 차단: `InventoryOperationCatalogLogic.IsDungeonOnlyItem`은 원한 서린 결정·보물 상자 열쇠·테마 꽃 5종(`IsDungeonOnlyFlower`)을 분류한다. `ManualProgressionCargoSupportLogic`은 결정·꽃 행을 `runScoped`로 투영해 긴급 탈출 반출 슬롯과 `BuildSettlementItems`에서 제외한다. `SettlementRewardSupportLogic.SupportGrantInventoryData`도 구버전 확정 cargo의 해당 항목을 건너뛰며 원본 cargo·완료 영수증은 보존한다. 계정 단일/복수 스택 지급도 전용 아이템을 추가하지 않고 기존 중복 처리 영수증을 남긴다. `PlayerInventorySupportLogic.ClearDungeonOnlyAccountItems`는 계정으로 반출된 결정·꽃만 0개로 정리하고 기존 버전 헤더가 있는 백업 맵에 원본을 보관한다. 제단·약탈의 Run 내 수량과 채집 시 보스 강화는 유지한다. 구형 헤더 없는 `Inventory.items`에서 마지막 정리 대상 인스턴스를 제거한 뒤 맵이 비면 `schemaVersion=1`만 보충한다. 남은 아이템과 확장 필드는 그대로 보존한다.
- 제단의 원본 EVENT 조우 참조는 유지한다. `DungeonCatalogLogic.ValidateNodeHandler`는 `ALTAR`에 `EVENT` 핸들러만 허용하며, 누락 참조나 전투 핸들러는 거절한다.

전투 기본 마나와 몬스터 상태 효과의 미작성 기본값·숙련 상한·추격 배율은 `CombatRuntimeRuleData`가 소유합니다. `CombatManaStateLogic`, 고유/몬스터 스킬 실행 로직, `SkillMasteryScalingLogic`, 격자 이동 로직은 검증된 값을 첫 조회에 캐시해 반복 전투에 사용합니다. 구 리플레이 cue의 `maxMp` 표시 fallback은 서버 초기화 경로와 분리하여 유지합니다.

챔피언스의 절차 생성 명단 기본 능력치·역할 배율·전략 점수·완료 경기/리플레이 보관 개수는 `ChampionsRuleData`에서 검증한 뒤 도메인 캐시에 보관합니다. 명단 크기와 최하 등수·상대 선택 한도는 기존 참가 수 규칙에서 파생합니다. 준비 시간 규칙을 읽지 못한 생성·라운드 반영·만료 수집은 상태를 바꾸기 전에 거부합니다.

탐험 기본 이동력·제단 비용/소환 지연·채광 보너스 상한·기록/감지 경계·자동 탐색 순위/진행 간격은 `ExplorationNumericRuleData`에서 읽어 도메인별로 캐시한다. `closureClockVersion=1`의 180/30/15턴 값은 저장 호환 해석에만 남고 현행 v2는 기존 tick 카탈로그를 사용한다.

`ManaStoneGradeUpDropPolicyLogic`과 `ManualRewardSummaryDomainLogic`의 등급별 마나석 확률/기본 묶음은 `ExplorationNumericRuleData.MANA_DROP_*`를 캐시한다. 기존 `StableRewardRoll` salt·추첨 순서·감쇠 계산은 유지하며, 이전 단일 등급 상승 확률과 구분한다.

`SettlementRewardPolicyLogic:StableRewardRoll`은 run 사실(`runId`·`seed`·salt)의 DJB2 해시로 모든 런 내 보상을 결정적으로 굴린다. DJB2는 salt 끝자리만 바뀌면 해시가 정확히 1씩 움직여 `normal-equipment:1..60` 같은 처치별 판정이 거의 연속값이 되었고, 한 런에서 처치마다 장비가 나오거나 전혀 안 나오는 편차가 생겼다(평균 확률은 정상, 2026-10-14 확인). 새 런은 `BuildInitialRunState`가 `rewardRollRuleVersion = "reward-roll-mixed-v2"`(`ExplorationRunVersionLogic.RewardRollRuleVersion`)를 찍고, 이 표식이 있는 런만 해시를 `DeterministicRandomLogic:MixHashV2`(소수 모듈러 제곱 3회)로 섞는다. 표식은 `run`·`run.manual`·`run.autoSimulation.run` 어디서든 읽는다. 표식 없이 저장된 진행 중 런은 로드에서 보충하지 않고 기존 굴림을 끝까지 유지해 재시도·재접속·정산이 같은 cargo를 재구성한다. 새 필드는 ActiveRun 별칭 카탈로그에 없지만 텍스트 키 codec이 미등록 키를 그대로 보존한다.

문의 운영 정책은 공개 `SupportPolicyData`를 `SupportPolicyCatalogLogic`이 원자 로드하며 양쪽 소비자가 캐시한다. 누락 시 GetRules는 중단하여 제한을 0으로 완화하지 않는다. 진단/첨부/목록/보관/재시도 수치만 옮겼으며 DataStorage 호출·키·분할·원자 저장 구조는 동일하다.

LiveOps·개인 우편·진단의 운영 주기와 보관 한도는 공개 `OperationsPolicyData`를 `OperationsPolicyCatalogLogic`이 원자 검증한다. 소비자 GetPolicy는 로컬 캐시를 재사용하며 데이터 오류는 제한 없는 처리로 대체하지 않는다. 기존 DataStorage/전송 호출 경로는 그대로다.

운영자 서버/화면의 조회·필터·검토·회수·감사·명부 한도는 `OperationsPolicyData.OPS_*`의 동일 키를 공유한다. `OperatorAccountFieldCatalogLogic`은 기존 API를 유지하면서 이 정책을 읽는다. 권한 검사·업무 영수증·원자 저장 및 구 frozen 우편 해석은 바꾸지 않는다.

리그 팀/일정/시즌 및 PlayerLeagueComponent의 환산·기록 한도는 LeagueRuleData에서 검증 후 캐시한다. 새 네이티브 저장 호출은 추가하지 않는다.

수치 정책 정리(2026-09-29): 공개 공간 geometry·계승 등급/슬롯·문의/운영 한도는 원자 카탈로그 뒤 소비자 캐시를 사용한다. 에너지 구매 및 리그 선택 인원은 서버 규칙을 클라이언트 DTO로 투영한다. 치료실의 가동 수는 생애 규칙이 소유하고, 이미 배정된 1~5 침대 인덱스는 보존한다. 구 붕괴/run/리플레이 형식의 해석 상수는 현재 튜닝과 분리해 유지한다.

치료 비용의 반올림 단위·최소 가격과 가동 침대 수는 `CharacterLifecycleRuleData`의 `clinicInstantStepGold`·`clinicInstantMinGold`·`clinicOpenSlots`가 소유한다. 저장된 침대 인덱스와 기존 작업 완료·취소 경로는 유지한다. 리그 편성 인원과 에너지 구매 상한은 서버 DTO로 전달하고 화면도 같은 값을 검사한다.

계승 허용 등급과 승급별 슬롯은 공개 `SkillGradeEconomyData`·`SkillSlotUnlockData`를 `SkillInheritanceCatalogLogic`이 원자 로드하여 서버·클라이언트에 제공한다. 고유 스킬의 단계별 기능 활성화는 `UniqueSkillEvolutionData.parametersJson`의 0/1 값, 보스 추가 스킬 등급은 `CombatRuntimeRuleData.BOSS_EXTRA_SKILL_GRADE_JSON`이 소유한다. 전투 격자 좌표는 공개 `CombatSpatialRuleData`의 5개 millipixel 정수에서 산출하며 기존 식 순서를 유지한다.


### 몬스터 스킬 밸런스 v2 (2026-09-28)

예약 큐 실패·구형 행동 분리 검증(2026-10-01): 스킬 회귀 159건(호스트 146·제작/등록/스키마 검사 13)이 통과했다. 추가 회귀 6건은 고유 이벤트·몬스터 예약 작업의 미처리 꼬리/미래 항목/새 자식 작업 보존, 지속 장판의 실패 틱 건너뛰기와 마지막 틱 소비, 구형 고유 피해의 명시 행동 전달 및 현재 행동 보존을 검사했다. Maker 서버는 `DE-SKILL-QUEUE DONE checks=11 failed=0`, `DE-SKILL-DEFERRED DONE checks=9 failed=0`, `DE-SKILL-SNAPSHOT DONE checks=15 failed=0`으로 이번 검증 35건을 통과했다. 큐 검증의 `QUEUED_EFFECT_FAILED` 4건과 스냅샷 검증 1건은 의도적으로 주입한 오류이며 보존/소비 경계까지 확인했다. Maker 빌드는 Error 0·Warning 72이며 추가 경고는 별도 `PopulateExamples` 경로다. 직전 검증의 50ms 호스트 전투 201종 단독·조합 61회와 Maker 투사체/원본 태그 검증은 이전 결과로 유지한다. 독립 전투 테이블과 검증한 입력 범위의 결과이며 전체 계정·화면·스킬 조합의 전수 플레이를 뜻하지 않는다.

상태 인스턴스 및 발동 단계 보강(2026-10-01): 냉기 빙결은 `sourceId`·`sourceSkillId`·`statusInstanceId`를 함께 기록한다. `CombatStatusLogic.NewInstanceId`는 대상의 전투 내 연속 번호를 사용하여 시전자 카운터가 재생성되어도 중복되지 않는다. 빙결 파괴와 시전자 사망 정리는 `RemoveOwnedInstance`로 정확히 일치하는 적용만 소비하며, 같은 시전자의 다른 냉기 스킬·일반 기절·새 적용으로 교체된 상태를 지우지 않는다. 기존 일반 상태의 중첩 정책을 변경하지 않는다.

고유 생명주기 등록은 `UniqueSkillLifecycleLogic.GetHandlers`가 초기 보정·방어/과치유·사망 정리·다음 처리 틱과 공통 DOT/장판 특성을 연결한다. `GetActionHooks`는 공격 시작·온힛 전후, `GetOwnedHandlers`는 DOT/낙인, `GetAreaHandlers`는 장판의 끌기·대상 처리·자연 종료를 등록한다. `MonsterSkillV2PassiveLogic.GetPassiveHandlers`는 13종 패시브의 초기화·피격 전후·치명 피해 방지·회피·보호막 파괴·평타·시전 후를, `GetArmHandlers`는 강화의 방어·평타 소비를 등록한다. 각 단계는 기존 호출 순서·RNG·예약 마지막 틱·스킬별 카운터를 보존한다. `Context`는 `state`·`skill`을 캡처하고 `ForState`는 실행 메타데이터만 얕게 복사한다. 시전·발동·예약·다음 틱·과치유 루프는 선택 인스턴스를 명시 전달하며 `unit.evolution` 또는 `source.resolvingSkill`을 임시 교체하지 않는다. 네 내부 동작 모듈은 `ctx.state`/`event.state`만 사용하고, 기존 단일 인스턴스 공개 래퍼에서만 native 별칭을 캡처한다. 고유 예약 공격·DOT·장판·연결·오라·낙인과 몬스터 예약 큐는 `CombatDamageCalculationLogic.CaptureDeferredMetadata`/`BuildDeferredContext`를 공통으로 사용한다. 고유 모듈은 `CaptureDeferred`/`ForDeferred` 포트로 연결된다. 원본 스킬·행동 ID·선택한 공격 수치를 복사하고 실행 시 실제 캐릭터·상태·RNG·출력 참조를 유지하며 외부 컨텍스트의 효과 덮어쓰기·연출 ID를 상속하지 않는다. 몬스터 DOT·폭탄·PULSE·장판의 재예약도 원본 태그를 이어받는다. 몬스터 패시브는 해당 패시브/강화의 스킬 정의로 메타데이터를 바인딩한다. 몬스터 예약 피해의 공격 수치는 기존처럼 실시간이고 고유 효과는 기존 효과별 저장 범위를 유지하며 `offenseSnapshot`으로 계산에 전달한다. `CombatDamageCalculationLogic.OffenseFields`가 공격 수치의 저장·적용 목록을 한 곳에서 정의한다. `CaptureOffense`는 중첩 수치를 복사하고 `BuildOffenseInput`은 같은 목록의 값만 얕은 계산 투영에 반영한다. 실제 캐릭터의 공격력·마력을 교체하지 않는다. `CaptureSkillMetadata`는 원래 행동의 ID·태그를 복사해 장착 인스턴스 행동·예약·DOT·장판·연결·오라·낙인에 보관한다. 직접 처치에 의한 화상 전파도 기존 화상의 태그를 넘긴다. 파생 피해의 `originSkill`로 ambush/lucky 성격 보정을 판정하며 이후 행동이나 원본 태그 배열의 변경을 따라가지 않는다. 메타데이터 없는 기존 예약 행은 빈 태그를 쓰고 일반 직접 피해는 현재 스킬 태그 판정을 유지한다. 투사체는 발사 시 스킬 행동과 착탄 효과를 복사해 소유한다. `GetActionSkill`은 명시된 `effect.actionSkill`을 먼저 읽고 `LandProjectile`은 실제 시전자 참조를 교체하지 않는다. 피해·평타/강화·공명/기습·마나·온힛·반사·중첩 효과와 보스 연출도 저장된 행동을 사용한다. 착탄 시작 전 큐에서 해당 투사체를 소비하며 실패하면 `PROJECTILE_IMPACT_FAILED`를 기록하고 오류를 전파한다. 이미 적용한 일부 피해를 롤백하거나 같은 투사체를 재시도하지 않는다. 아직 도착하지 않은 다른 투사체는 큐에 유지한다. `CombatSkillPrimitiveLogic.RunQueuedItem`은 고유 이벤트·몬스터 `v2Jobs`·고유 지속 장판의 공통 오류 경계다. 실패한 일회성 항목만 소비하고, 이미 유지한 미래 항목·콜백이 추가한 작업 뒤에 아직 시도하지 않은 배치 꼬리를 보존한 뒤 `QUEUED_EFFECT_FAILED`를 기록·전파한다. 지속 장판은 먼저 `nextTick`을 진행하여 실패한 피해 틱을 재시도하지 않으며 남은 수명이 있으면 장판 자체를 유지하고 마지막 피해 틱이면 소비한다. 정상 경로의 순서·RNG·시각은 유지한다. 구형 `PlacementCombatManaLogic.ExecuteDamage`도 고유 행동을 `effect.actionSkill`로 전달하여 현재 `resolvingSkill`을 교체하지 않는다. `ResolveDamageEffectFor`의 owner는 실제 시전자이므로 `firstStrikeConsumed`는 실제 캐릭터에서 한 번만 소비한다. 방어 훅·마나·피해/보호막 기여도도 실제 객체를 사용하고, 스킬 피해 보정은 `MonsterSkillImpactPolicyLogic`이 저장된 수치를 읽는다. 순수 피해 수식/개별 조건은 해당 실행 함수에 남기고 조정자가 효과 종류별 실행을 다시 분기하지 않는다.

고유 효과의 필수 필드 및 범위도 `schemas/skill_effect_contract.json.unique`가 단독 소유하며 기존 Catalog의 필드 이름 접미사 검사/필수 목록은 제거했다. Catalog의 `UniqueDefinitionError(behavior, parameters, activationMode)`와 제작 도구 `validateUniqueParameters`가 같은 생성 계약을 읽고, 생성기 `--check`는 고유스킬 50행 및 실행 등록을 함께 검사한다. 신원·보유 이력·획득 가능 여부·5단계 액티브의 시작 마나 조건은 기존 Catalog가 계속 검사한다. `UniqueError`는 호환용 필드 검증이며 전체 정의 검증은 `UniqueDefinitionError`를 사용한다. `RuleError`·`UniqueDefinitionError`·`NodeErrorForMode`는 공유 오류 변수를 쓰지 않고 필드 경로와 원인을 반환한다. 조건부 `constraints`는 활성화된 독 수확의 요구량≤중첩 상한, 켜진 DOT/콤보/압력/연결/재현의 유효 용량·기간을 검사한다. PASSIVE 단계에 보관된 미발동 수확 수치나 `chargeMax=0`으로 꺼진 방전·증폭 수치는 정상 정의로 유지한다. Catalog 로그에는 데이터셋·행·스킬 ID와 `detail=v2.ops[1].actions[1].sec: RANGE ...` 또는 `detail=parameters.radius: RANGE ...`가 남는다.

장비 보정 호출은 `EquipmentOptimizationPolicyLogic.ApplyConfiguredProjectionBonus(item, entry, basisPoints, optimizationBonusBp, maxHpBonusBp)`로 구분한다. 이 함수는 호출자가 이미 가진 새 투영 사본과 전달한 비율로만 계산하는 공통 함수이며 카탈로그 조회·저장·권한 처리를 하지 않는다. 기존 `EquipmentOptimizationLogic.ApplyBonus(item, entry)` 공개 래퍼는 규칙표의 비율을 조회해 전달한다.

유지보수 보강 검증(2026-10-01): 효과별 계약·조회 통합·고유 동작 등록·대상 한정 갱신의 추가 작업을 완료했다. 공통 구조 8·제작 도구 3·시너지 42·기존 설명/실행 50·전승 6, 총 109건 통과. 50ms 실제 호스트 전투의 201종 단독 및 조합 61회에서 오류 0이었다. Maker 서버 `DE-MAINT2-ARCH-R3 DONE checks=39 failed=0` 및 `DE-MAINT2-SYNERGY DONE checks=49 failed=0`을 확인했고 두 검증 구간의 새 오류는 0이었다. 구조 검증은 정상/오류 입력 20가지와 당시 151행 Catalog 로드, 다른 수신자 인덱스 보존, 여러 시전자 의미 유지, 고유 동작 등록을 포함한다. 마지막 빌드는 Error 0·Warning 71이다. 별도 알림 보드의 인자 호출을 명확히 정리한 뒤 빌드 오류가 사라졌고 서버 `DE-MAINT2-BOARD READY=true revision=1`도 확인했다. 가능한 모든 스킬/장비/이벤트 조합의 전수 플레이나 화면 표시 검증을 뜻하지 않는다.

유지보수 구조 검증: 공통 구조 회귀 6건·콘텐츠 등록/확장 2건·시너지 42건·기존 설명/실행 50건·전승 6건, 총 106건 통과. 실제 50ms 경로의 201종 단독 및 조합 61회에서 오류 0이었다. Maker의 `DE-SKILL-ARCH DONE checks=15 failed=0`과 `DE-SKILL-MAINTAIN DONE checks=49 failed=0`을 확인했다. 마지막 콜백 선언 정리 후의 49개 검증 구간 오류 0·빌드 오류 0·기존 경고 54를 확인했고 추가 콜백 선언 경고는 제거했다. 생성기 두 종류의 검증에서 151행과 현재 원본의 일치가 유지됐다. 공통 상태 외부의 직접 저장소 쓰기, 상태 참조의 순환, 미등록 연산과 콘텐츠 개수 상한의 재도입을 회귀로 검출한다.

유지보수 구조 통합(2026-10-01): `CombatStatusLogic`이 상태 적용·교체·일시 스탯 델타·만료·해제·연장·연결 수명을 소유한다. `combatStatusState.channels`의 기존 `statuses`·`uniqueTimedBonuses`·`v2Arms`·`v2Marks` 필드는 같은 테이블의 호환 별칭이며 상태를 복사해 이중 관리하지 않는다. 고유스킬의 소유자별 카운터는 `UniqueSkillStatusAdapterLogic`이 살아 있는 행 참조와 의미·보정만 공통 관리자에 등록한다. 소유자 객체를 등록하지 않아 캐릭터 사이의 순환 참조를 만들지 않는다. 기존 중첩·해제 대상 정책 및 이벤트의 전투 진입 수명은 유지한다.

`CombatStatusSemanticsLogic`은 해로운 스탯의 방향, DOT 종류, 복합 디버프 의미를 공통 정의한다. 채널 필드 매핑과 순수 `Peek`도 이 소유자가 제공한다. 검사는 상태를 생성·재연결하지 않으며 큐/RNG 소유자에 의존하지 않는다. 초기화·변경·만료는 기존 `CombatStatusLogic`에 남기고 `Get`·`Bucket`은 기존 초기화와 별칭 수명을 유지한다. 이 방향으로 inspection→status→result→inspection의 3개 클래스 순환을 제거한다. 전투의 기절·속박·마나봉인 판정은 `CanMove`·`CanAttack`·`CanUseSkill`을 사용한다. 일반 상태·스탯 보정·강화·표식의 조회와 순회는 `CombatStatusLogic.Get`·`Bucket`을 거쳐 같은 저장소를 빌린다. 해제·연장·종류 집계 소비자가 고유스킬 동작별 저장 구조를 다시 구현하지 않는다. `UniqueSkillStatusAdapterLogic.RegisterTarget`은 스택 추가·냉기·수확·종류 조회 시 해당 수신자만 재등록하고 모든 시전자의 보정을 한 번에 합산한다. 이동·시간 경과·시전자 사망의 전투 단계에서는 전체 재등록을 유지한다.

`MonsterSkillV2EffectLogic`은 등록된 연산별 실행 함수를 조합한다. 필드 계약 원본은 `schemas/skill_effect_contract.json`이며 `generate_skill_effect_schema.cjs --publish`가 `SkillEffectSchemaLogic.mlua`를 생성한다. `MonsterSkillExecutionPolicyLogic.ValidateRule`과 제작 도구 `skill_effect_contract.cjs`는 같은 계약으로 필수 필드·숫자/문자/불리언 타입·수치 범위·정수 개수·스탯/대상/속성 열거·ARM/MARK/STACK 하위 종류별 필수·허용 필드와 중첩 PULSE를 검사한다. 해당 종류에서 쓰지 않는 필드는 `FIELD_FOR_KIND`로 거절한다. 부호 있는 스탯/쿨타임은 허용하고 음수 피해·기간과 알 수 없는 필드는 거절한다. 생성기 검사에서 투영 최신성과 실제 실행 등록의 일치도 확인한다. `skill_effect_schema_contract.cjs.validateContractSchema`는 생성/등록 검사 전에 규칙 자체를 검증한다. 필드·조건·비교 대상 참조, 타입·유한 수치·범위 순서·정수 가능 범위, 필수/허용 목록, 종류/연산/패시브 식별자, activationModes의 사용 위치와 오타 키워드를 검사한다. 실패하면 투영 파일을 쓰기 전에 정확한 스키마 경로로 거절한다. `mlua_registry.cjs`는 공통 토큰 스캐너로 메서드 블록·멤버 경로·테이블 필드를 해석한다. 따옴표 키·메서드 참조·콜백 인자 변경·개별 리터럴 항목 추가를 인식하고, 중복 키 및 계산된 동적 등록 키는 명시 오류로 거절한다. 주석·문자열·중첩 콜백의 테이블 키는 등록으로 세지 않는다. 예약용 내부 연산은 콘텐츠 작성 대상으로 허용하지 않는다. 대표·보스 스킬 개수 리터럴은 생성기 상한이 아니며 원본·기획·실행 등록의 식별자 일치로 검사한다. 신규 대표 107번째 행의 생성 회귀가 이를 확인한다.

`MonsterSkillExecutionPolicyLogic.SortedKeys`는 스키마 필드·작성 필드·스탯 맵의 진단 순서를 공통으로 소유한다. 알려진 필드의 타입/범위 검증은 기존 우선순위를 유지하며, 미지원 필드/스탯 및 종류별 허용 필드는 정렬한 키 순서로 검사한다. 같은 잘못된 입력의 첫 오류 경로가 테이블 순회 순서에 따라 달라지지 않는다. 수치 범위·필수 필드·GRAPH_LIMIT·거절 결과·입력 값은 바꾸지 않으며 Maker 검증은 별도다.

고유스킬 조정자는 `UniqueSkillEvolutionCombatLogic`, 상태 연결은 `UniqueSkillStatusAdapterLogic`, 공격·시전·온힛은 `UniqueSkillActionEffectLogic`, 예약·DOT·장판은 `UniqueSkillTimelineEffectLogic`이다. 시전 대상/조건은 `GetCastSelectors`, 시전 효과는 `GetCastHandlers`, 평타 효과는 `GetBasicHandlers`, 주기 보정은 `GetScheduleHandlers`에 behaviorKey별로 등록한다. 각 단계와 재사용 스킬은 같은 실행 함수에 다른 parameters를 전달한다. 모듈은 조정자가 제공하는 명시적인 함수 시그니처의 콜백을 사용한다. `UniqueSkillEffectPolicyLogic`이 상태 호환·피해 보정·온힛 누적·과치유 보호막 계산을, `CombatManaStateLogic`이 틱 환산을 단독 소유한다. 해당 복제 fallback과 `HeadlessCombatEffectLogic`의 상태·해제·회복 복사본은 제거했다. 호스트 `PowerHost`도 실제 composition installer로 피해·이동·연산 훅을 연결한다. 새로운 스킬은 기존 효과 조합으로 정의하고 새로운 동작이 필요할 때만 해당 실행 모듈과 등록을 추가한다.

공통 치유의 `HeadlessCombatVitalEffectLogic.ApplyVitalityOverheal`도 장착 상태를 위 순수 정책에 명시적으로 전달한다. `source.evolution`을 임시 교체하거나 cue 오류 뒤 복구하는 분기를 두지 않으므로, 정상 cue 소비자와 오류 후의 native 고유스킬 참조가 일치한다. 단계별 기존 보호막 잔량·최초 HP 기준 상한·전체 보호막 용량을 그대로 사용하고 틱은 공통 환산 함수로 계산한다. 일부 보호막이 추가된 뒤 cue가 실패해도 이미 적용한 보호막은 되돌리거나 재지급하지 않는다. 호스트 회귀는 오류 주입과 정상 cue 관찰, native/슬롯 고유·반복 과치유·다른 보호막 용량을 포함한 16개 수정 전후 전체 상태/cue 보존을 확인한다. 스킬 수치·ID·저장 형식은 변경하지 않았으며 Maker 검증은 실행하지 않았다.

고유 치유의 `UniqueSkillEvolutionCombatLogic.Heal`은 실행 컨텍스트의 원래 행동을 `CaptureSkillMetadata`로 복사하여 공통 HEAL의 `actionSkill`에 전달한다. 직접·지연 치유의 행운형 판정이 이후 `source.resolvingSkill`의 태그를 따라가지 않으며, 구형 직접 호출의 `Context`는 호출 시점의 행동을 캡처한다. 시전·재생·오라 흡수도 이 치유 진입점을 공유하고 별도 행운 분기나 시전자 참조 교체를 두지 않는다. 호스트 회귀는 원래/이후 행운 태그의 8개 직접·지연 조합과 기존 직접 호출, 실제 MP 시전/재생을 확인한다. 현행 `unique_v2_vitality_s5`의 무관한 행운 행동 보정으로 HP610→628이 되던 경로는 작성 기준540→552로 교정되며 최대HP1078·MP3소비·시전 횟수는 유지한다. 저장 스키마·스킬 ID·작성 계수는 바꾸지 않았고 Maker/실제 DB 재접속은 별도 미검증이다.

V2 공통 치유의 `CombatSkillPrimitiveLogic.Heal`도 명시된 `ctx.skill`, `ctx.actionSkill`, 구형 직접 호출의 현재 행동 순서로 원본 메타데이터를 복사해 HEAL에 전달한다. 아군 회복·예약 PULSE·패시브 회복이 이 어댑터를 공유하므로 개별 연산에 행운 예외를 추가하지 않는다. 기존 예약 실행의 `BuildDeferredContext`가 복원한 빈 원본 태그도 이후 행동의 태그와 구분한다. 호스트 회귀는 8개 직접/예약 태그 조합, 실제 Schedule→Tick→ExecuteJob→HEAL_ALLIES, 예약 치유의 1회 소비, 구형 직접 호출 및 명시 action-only 컨텍스트를 확인한다. 선택·반경·회복 계수·큐 실패 보호·저장 형식은 변경하지 않는다.

구형 동결 패시브의 `MonsterSkillV2PassiveLogic.ApplyPassiveVital`도 효과 생성 시 저장된 `state.id`를 자체 행동 메타데이터로 전달한다. 구형 패시브 입력에 없는 태그는 비어 있는 채로 유지하며 현재 카탈로그에서 소급 추정하거나 시전자의 이후 행동 태그를 빌리지 않는다. `LOW_HEAL`·`LOW_HEAL_SHIELD`의 동결 회복 계수·저체력 조건·전투당 1회 소비·보호막과 사망 시 치유 금지를 유지한다. 호스트의 `luckySkillEffectBp=5000` 입력에서 무관한 행운 행동 때문에 회복량150이225로 늘던 경로는150으로 교정된다. 저장된 전투 결과를 재생성하거나 기존 저장 형식·ID·패시브 입력을 변경하지 않으며, 개별 패시브별 행운 예외를 추가하지 않는다. 이 변경의 검증은 호스트 회귀이며 Maker/실제 DB 재접속은 미검증이다.

구형 몬스터 DOT는 `MonsterSkillV2EffectLogic.ApplyTargetDot`에서 원래 `originSkill` 또는 적용 행동의 ID·태그를 공통 `CaptureSkillMetadata`로 복사하고 `TickIncomingEffects`에서 이 정보를 피해 효과에 전달한다. 이후 행동이나 원래 태그 테이블의 변경이 앞선 DOT 분류에 섞이지 않는다. 메타데이터가 없는 구형 런타임 기록은 기존 `skillId`와 빈 태그로 실행하며 현재 정의를 소급 조회하지 않는다. 공격력·마력은 기존대로 실행 시점 값을 사용하고 별도 공격 스냅샷을 추가하지 않는다. 계수·sourceId/skillId·틱·종료·root ID·파생 피해 플래그·오류 전 다음 틱 진행 순서는 유지한다. 추가된 `actionSkill`은 선택적인 런타임 메타데이터이며 구형 기록의 읽기나 저장된 전투 결과를 재생성하지 않는다. 호스트 회귀는 구형 기록 JSON 왕복, 원래/이후 태그 조합, 명시 origin 우선순위·분리 복사, 마지막 틱의 1회 소비를 확인하며 Maker/실제 DB 재접속은 별도 미검증이다.

반복 시전·흡수 검증: 시너지 회귀 42건·기존 50건·전승 6건, 총 98건 통과. 201종 단독 실행과 조합 61회에서 오류 0이었다. Maker 서버 `DE-SKILL-RECAST DONE checks=49 failed=0`과 해당 검증 구간 오류 0·빌드 오류 0·기존 경고 54를 확인했다. 샤크/옥토퍼스 동시 강화의 피해 이벤트 8개·소모 종료 2개, 같은 주 타격 중복 제외, 막지 못한 피해 저장 0, 원래 피해 94 중 실제 흡수·저장 7, 보호막 명시적 파괴 즉시 반격 후 상대 HP 982와 중복/자연 만료 반격 없음이 확인됐다. 가능한 모든 조합의 전수 검증을 뜻하지 않는다.

반복 시전·흡수 검토(2026-10-01): 샤크/옥토퍼스의 `THIRD_BASIC`은 `v2Arms`에서 스킬 ID별 키를 사용하고 같은 스킬 재시전만 해당 항목을 교체한다. 평타 횟수는 `ConsumeBasicProc`로 주 타격 중복을 배제하고 부분 온힛 효율을 누적한다. 철갑 뮤테 `STORE`는 피해에서 실제 차감한 정수만 저장한다. `ShieldBroken`은 피격 후 처리와 `BREAK_SHIELD`가 공유하며 시작 보호막의 즉시 반격·전투당 한 번·자연 만료 제외를 보장한다. 기존 상태 표시의 인스턴스별 교체·소모 종료도 유지한다.

투사체·범위 검증: 시너지 36건·기존 50건·전승 6건, 총 92건 통과. 201종 단독 실행과 조합 61회는 실제 50ms 전투 경로에서 오류 0이었다. Maker 서버는 `DE-SKILL-BOUNDARY DONE checks=39 failed=0`을 확인했고 해당 구간 오류 0·빌드 오류 0·기존 경고 54였다. 이동한 유도탄 대상 HP 929·발사 뒤 이동한 시전자의 관통 대상 HP 942/942, 반사 기본/스킬 증가/물리 경감/평타 강화 피해 19/29/10/23, 격리 외부 온힛·디버프 0, 남은 장판 감속 -1200, 독 종류 중복 제거 후 3을 확인했다. 일반 탄 이동 회피와 유도탄 원래 대상 사망 시 자동 대상 전환 금지도 호스트 회귀로 확인했다. 생성 원본/CSV 일치와 카탈로그 스킬 연결 오류 0을 확인했다. 검증 범위는 이 사례들이며 가능한 모든 조합의 전수 검증은 아니다.

투사체·범위 경계 수정(2026-10-01): 추가 6개 문제군을 수정했다. 유도탄 규칙의 `v2.homing`은 살아 있는 원래 대상만 추적하고, 투사체는 발사 위치 `launchOrigin`을 보존하여 시전자 이동 뒤에도 같은 관통 경로와 거리 보정을 사용한다. `ApplyDamageRates`는 반사 미리보기와 실제 피해가 공유하는 순수 보정이며 스킬 피해 증가·물리 경감·평타 강화가 원래 투사체 피해에 반영되도록 한다. 미리보기는 방어/온힛 효과를 실행하거나 강화 횟수를 소모하지 않는다. 격리는 외부 공격을 피해 적용·온힛·공격 부가 상태 연산 전에 차단하며 기존 치유 차단과 비치유 아군 보정 규칙을 유지한다. 장판 보정은 문자열 부분 일치 대신 `areaKey`의 정확한 소유권으로 제거한다. `CombatStatusSemanticsLogic.DotKind`는 보스의 `POISON` 태그도 독으로 분류해 고유 독과 중복 종류를 만들지 않는다.

재검토 검증: 시너지 회귀 26건·설명/몬스터/고유 회귀 50건·전승 회귀 6건, 총 82건 통과. 201종 단독 실행과 조합 61회도 50ms 실제 전투 진행 경로에서 오류 0이었다. Maker 서버는 갱신한 독립 전투 fixture에서 `DE-SKILL-REREVIEW DONE checks=28 failed=0`을 확인했다. 재연 보정 변경 전후 피해 70/70, 반사 상한 30, 중독 즉시 쇠약 600→수확 직후 0, 바위 고유 상태 0을 확인했고 검사 구간 오류 0·빌드 오류 0·기존 경고 54였다. 게임카탈로그 스킬 연결 오류 0. 이 결과는 검사한 단독·조합·경계 사례 범위이며 가능한 모든 전승/장비/이벤트 조합의 전수 검증은 아니다.

재검토 수정(2026-10-01): 추가 7개 문제군을 회귀 입력 8개로 확인했다. `BeginAction`의 차수별 사본은 `grade`·`skillType`·`kind`를 보존하여 궁극기는 공명 충전을 소비하지 않는다(2026-10-04부터 궁극 판정은 `ULTIMATE` 등급 기준). 5단계 재연은 전승 차수의 공명 강화까지 합성하고, 원래 공격 시점의 `evolutionWeakenBp`·`v2SkillDamageBp`를 0 포함 동결한다. 아군 피해 낙인은 시전자와 같은 원정대의 다른 유닛만 사용하고 다른 원정대는 증폭 상한도 소모하지 않는다. 반사 피해는 고정 반사 판정을 사용하여 시전자의 스킬 피해 버프로 반사 상한을 넘지 않는다. `RefreshDebuffs`가 중독 추가·소모, 냉기 적용, 중력장 생성 직후의 해로운 집계를 갱신하며 여러 시전자의 최대 쇠약·둔화와 압력 합산을 유지한다. 바위 장애물은 대상의 `evolutions`와 고유 식별자를 복사해 보유하지 않는다.

시너지 수정 검증(2026-10-01): 기존 회귀 50건과 새 시너지 회귀 16건, 총 66건 통과. 50ms `AdvanceBattleTo` 경로에서 201종 단독 실행·조합 67회(통제 버프 비교 6회 포함), 오류 0. 통제된 4초 구간에서 중독은 기본 상태 4스택, 공격속도 버프 적용 시 5스택이며 3개 시드가 일치했다. `tools/msw/fixtures/skill_synergy_contract_server.lua`는 Maker 서버의 독립 테이블·실제 카탈로그에서 `DE-SYNERGY-FIX-CHECK DONE checks=17 failed=0`을 확인했다. 해당 실행 구간 오류 0, 빌드 오류 0·기존 경고 54. 카탈로그 스킬 연결 오류 0. 호스트 조합 시험과 Maker 핵심 사례 검증은 별도 범위이며 실제 계정의 모든 스킬 조합을 전수 플레이한 결과는 아니다.

시너지 실행 계약(2026-10-01): `CombatSkillCatalogLogic.GetHeadlessSkill`·`GetSkill`과 효과 지속시간 변환은 실제 `STEP_MS=50`을 사용한다. `BuildRuntimeSkill`의 명시적 `tickMs` 변환은 유지하며 이전 `DEFAULT_HEADLESS_TICK_MS=100`을 라이브 시계로 사용하지 않는다. `UniqueSkillEffectPolicyLogic.ConsumeBasicProc`은 일반 공격과 `v2BasicHit`를 함께 인식하고, 부분 온힛 효율을 타격별로 누적하여 100%마다 정수형 스택·발동 한 번으로 변환한다. 같은 타격과 파생 추가타는 중복 발동하지 않는다. 관통·확정 치명 강화의 횟수는 실제 주 타격마다 소모하고, 즉시 추가 피해·버프 침식의 크기는 온힛 효율로 조절한다. `THIRD_BASIC`은 같은 효율의 정수 누적 기준을 사용한다.

`CombatStatusSemanticsLogic.StatKind`가 해로운 것으로 판정하는 치유 감소를 버프 침식에서 제외하며 혼합 보정도 보존한다. 불타는엄니의 치유 감소는 `linkedDot`로 해당 화상 인스턴스에 연결한다. 연장·만료·단일 해제·다른 시전자의 갱신이 연결 수명에 반영되고, 이전 시전자의 예약 피해는 새 화상에 적용되지 않는다. 디버프 종류에는 현재 중력장 안의 둔화·취약, 중독에 부수된 주는 피해량 감소·치유 감소를 각각 포함하고 같은 종류는 한 번만 센다. 약화는 공격력 계수·고정 피해·추가 스탯 피해에 함께 적용한다. 현행 공명 4단계 재연은 기본 위력의 80%, 5단계는 동결된 강화 위력의 100%(`UniqueSkillEvolutionData.replayBp` 8000/10000)이며 동일 액티브의 온힛과 재연은 독립적으로 판정한다. DOT·반사·메아리 등 파생 피해는 직접 타격의 피격 무적을 새로 만들거나 갱신하지 않는다. 직접 타격의 기존 무적과 원정대별 분리는 유지한다. 재발 검사는 `tools/msw/tests/exploration/skill_synergy_contract_regression.py`를 사용한다.

`MonsterSkillV2CombatLogic`은 현행 몬스터 스킬 189종의 단일 실행기다. 원본 151종 V2 정의와 38종 구형 일반 몬스터/보스 정의는 그대로 유지하며, 구형 정의는 입력 경계에서 공통 실행 규칙으로 변환한다. 콜라이더가 이미 선정한 타격과 한 시전이 직접 선정하는 타격의 범위·중복 계약을 구분하고, 연쇄의 100%→80%→64% 감쇠·주 대상 전용 제어·피격 무적·부가 연출 유무를 보존한다. `MonsterSkillV2EffectLogic`의 내부 연산과 `MonsterSkillV2PassiveLogic`의 단계별 등록은 구형 지속 피해·회복 감소·방어/지원 패시브도 처리한다. 컴파일 전용 연산은 외부 V2 작성 스키마에서 허용하지 않는다. 틱·피격 훅을 V1/V2로 이중 호출하지 않으며 대상 소유 지속 피해→시전자 예약 작업→표식 만료 순서를 유지한다. `MonsterSkillV2FixtureLogic.Run`은 고정 151종 대신 전체 카탈로그 ID를 검증한다. `SharedBossEncounterDomainLogic.AppendPartyUnits`도 V2로 새 합류 대원만 한 번 초기화하며 재요청은 기존 보스·대원·예약 작업·RNG를 초기화하지 않는다. 일반 전투 시작과 공유 보스 합류 모두 상시 고유스킬/MP 초기화 후 V2 초기화를 수행하므로 `v2Base`의 마법 공격·사거리 등 기준값에 상시 보정이 반영된다. V1 중계 API·캐시와 테스트의 불필요한 V1 대체 객체는 제거했고, 회귀는 빈 타입의 실행 코드 부재와 제품 호출 부재도 확인한다. `.codeblock`은 수동 변경하지 않으며 빈 등록 타입 자체의 삭제는 별도 Maker 정리 범위다. 호스트 회귀 `monster_skill_unification_regression.py`는 변경 전 885개 입력별 결과·RNG·연출을 비교한다. 기존 `AreaTick`의 `pairs(stats)`가 만드는 동일 틱/동일 대상의 연속 장판 STATUS_ADD 순서만 무순서로 비교하며 피해·이동·만료·대상 간 이벤트 순서는 그대로 비교한다. 캐릭터·창고의 원문/압축 저장본 사본, 보유 189종의 슬롯·숙련도·아이템 수량·미수령 및 영수증 필드, 구형 패시브 modifier의 읽기/전투 컴파일/저장 재로드 불변성을 확인한다. 실제 운영 DB를 읽거나 쓰지 않았으며 Maker·게시 환경의 재접속 검증은 별도다. V1 중계 제거 후 관련 호스트 회귀 303건과 효과 스키마 검사 11건을 통과했다. 후속 구조 정리에서 미니게임 역할 등록 누락 4건과 순환 의존성 5개 묶음을 해소했다. 별도 저장 호출 목록 불일치 등 전체 정적 감사의 남은 범위는 문서 상단 구조 정리 검증 범위를 따른다. 과거 고정 balance 스냅샷 로더는 당시 클래스명을 읽는 호환 경로를 유지하며, 해당 원본 스냅샷 폴더가 로컬에 없어 그 두 스냅샷의 재실행은 확인하지 않았다.

스킬 설명 실행 계약: `HeadlessCombatHitPipelineLogic.ApplyDerivedDamage`도 V2의 방어 전·후 처리를 통과한다. 파생 피해 플래그는 공격 발동의 재귀만 막으며 결투 경계·지속 피해 경감/회복은 유지한다. 고유 화상·독 및 기존 상태 지속 피해도 DOT로 판정한다. V2 대상 확장·예약 효과·직접 피해·회복은 `SharedBossCombatPolicyLogic`의 원정대 관계를 검사한다. 재연은 V2 이동·밀치기·당기기·장애물·채널·회복 연산이 있는 스킬을 제외한다. 투사체 묶음의 반사는 한 발의 계수만 반사하고 남은 타격을 실행하며 전탄 명중 조건은 실패한다.

`MonsterSkillV2EffectLogic.CountDebuffKinds`는 해로운 효과의 서로 다른 종류만 센다. 작열탄 연장은 화상·출혈·이동 감속 중 한 효과에만 적용하며 독·기절·침묵·봉인은 제외한다. V2 표식·시간제 보정·일반 상태·고유 상태의 최초 적용/종료 시각으로 120% 상한을 계산한다. `DISPEL_ONE`은 기존 상태 선택 순서를 유지한 뒤 V2 DOT 표식도 같은 확률의 단일 해제 후보로 포함하며 제거된 표식의 예약 틱은 무효가 된다. 쇠약독 3~5단계 설명은 현행 물리/마법 공통의 주는 피해량 감소로 맞춘다. `SkillDescriptionPresenterLogic.DescribeEffectBody`와 효과별 하위 포맷터는 본문만 생성하고, 공개 진입점 `DescribeEffect`가 조건·지속시간·불릿을 한 번씩 붙인다. 보호막·상태·일반 보정이 같은 후처리를 공유하므로 새로운 효과 계열도 조건이나 지속시간을 개별 분기에서 누락하지 않는다. `TARGET_FRONTMOST`는 6개 언어의 최전방 조건으로 표시하며 수호자의 은총의 별도 치유 효과에는 이 방어 조건을 붙이지 않는다. 구형 직업 고유 설명은 `DescribeUniqueCombat`의 종류→템플릿 선택과 인자 구성 뒤 하나의 포맷 경로를 사용한다. 피해·회복·치명타·사거리·디스오더의 인자 형태만 구분하며, 기존 Lv1~5 계수·활성/패시브 헤더·지속시간·푸터를 유지한다. 전투 조건·계수·저장 형식은 그대로 유지한다. 회귀 입력은 `tools/msw/tests/exploration/skill_description_contract_regression.py`에 있다.

`WEAPON_ATTACK_TYPE`의 공통 공격 기준 라벨은 장착 무기에 따른 물리 또는 마법 공격력으로 표시한다. 실제 `ResolveDamageEffectFor`의 물리/마법 선택을 설명하며 화염·빙결 등의 원소 추가량과 혼동하지 않는다. 기존 locale key와 전투 공격 유형 선택은 유지한다.

`MODIFY_CLOSER_ALLY_DAMAGE_REDUCTION_PP`는 시전자 주변 반경이 아니라 `IsCloserAllyToEnemy`의 적과의 상대 거리로 아군을 판정한다. 각 유닛에서 살아 있는 적까지의 최소 거리를 비교하며 동률에는 기존 `stableIndex` 우선순위를 적용한다. 공통 locale key `skill.desc.noun.ally_damage_reduction`의 6개 언어와 재생성 번역 원본은 “자신보다 적에게 가까운 아군”을 표시한다. 불굴의 맹세의 아군 경감은 +15%p·6초를 유지하며, 호스트 회귀는 시전자에게 멀어도 적에 가까운 아군의 적용과 바로 옆이어도 적에서 먼 아군·시전자·적의 제외를 실제 효과 변환/적용 경로에서 확인한다. 설명 교정은 대상 판정·수치·스킬 ID·저장 형식을 바꾸지 않는다. Maker 검증은 실행하지 않았다.

조건부 최종 피해는 공통 `DescribeDamageRiders`가 `conditional_final_rate.condition`으로 문구를 선택한다. `AMBUSH_COMBAT`은 기습 전투 전체의15% 보너스를, `TARGET_HP_BELOW_35_PERCENT`는 최대 HP의35% 미만이라는 엄격한 발동 조건과25% 보너스를 구분해 설명한다. 모르는 조건의 기존 일반 문구와0 보너스의 문구 생략은 유지한다. 서버 조건 ID·임계값·계수는 바꾸지 않는다. 실제 변환값과6개 언어의 조건·일반 호환 문구·입력불변 회귀를 확인했으며, 이번 변경의 Maker 검증은 실행하지 않았다.

능력치 추가량은 `DescribeStatAdditions`가 피해·치유·보호막의 `bonus_stats`를 같은 문구로 표시한다. 능력치 순서는 STR·AGI·VIT·INT·감각·행운으로 고정하며 계수는 백분율로 표현해 0.75를 0.8로 반올림하지 않는다. 치유의 `party_luck_sum`은 개인 능력치와 분리해 살아 있는 같은 원정대 아군의 행운 계산값 합계를 표시한다. 서버의 별도 합산 책임을 유지하며, 설명 때문에 계수나 적용 순서를 바꾸지 않는다. 6개 언어 회귀는 실제 변환된 피해/치유/보호막 계수와 같은 입력을 읽고, 생존·원정대 경계를 포함한 치유27+12+5=44도 확인한다. 능력치 설명 추가 단계에서 지역화2키 외 기존 CSV 셀·등록 항목·보유 ID·저장 형식을 유지했다. 공통 무기 공격 기준 라벨의 의도적 교정은 위 용어 규칙에 따른다.

피해 형태별 설명은 `DescribeDamage`/`DescribeStrike`가 계수·타격 수를 생성하고, `DescribeDamageRiders`가 원소·명중·방어 관통·회피 무시·조건부 최종 피해의 공통 부가 문구를 붙인다. 서버 `HeadlessDamageEffect`와 같은 부가 필드를 사용하는 단일·다단·연쇄 피해가 이 경로를 공유한다. 환영 연사의 실제 명중 +25%p와 연쇄 돌풍(`skill_chain_lightning`)의 WIND(표시명 전기) 속성이 설명에도 포함되며 기존 계수와 타격 수는 유지한다. 피해 형태별 부가 문구 통합 단계의 호스트 Lua 회귀에서 6개 언어의 실제 변환값을 확인했고, 그 단계의 전체 2670개 설명 비교 중 해당 두 효과의 60개 언어/레벨 출력만 부가 문구가 늘었다. 능력치·조건 설명을 추가하기 전 비교이며, 해당 추가는 별도 회귀로 검증한다. 저장·DB·전투 수치 변경은 없으며, 이번 수정에 대한 Maker 빌드·렌더 검증은 실행하지 않았다.

검증: 설명 계약 13건·몬스터 V2 19건·고유 5단계 13건·고유 호환/결정성 5건, 총 50건 통과. 과거 해시의 3건 불일치는 MP 정수의 JSON 표기 `1`/`1.0` 차이였으며 숫자값만 동일하게 정규화하고 기존 해시는 보존했다. `tools/msw/fixtures/skill_description_contract_server.lua`는 Maker 서버의 독립 전투 테이블과 실제 카탈로그로 13개 검사를 실행한다. 최종 `DE-SKILL-CONTRACT-FINAL DONE`까지 통과했고 지속 피해 HP 465·다연발 반사 시 공격자 HP 995/방어자 HP 951을 확인했다. 최종 검사 구간 오류 0, Maker 빌드 오류 0·기존 경고 54. 이 검증은 실제 계정의 모든 201개 스킬 전투를 실행한 것이 아니다. 게임카탈로그 스킬 연결 오류 0 및 생성 원본/CSV 일치도 확인했다.

마나 사용형은 MP 3 완충 후 다음 합법 행동에서 전량 소비한다. 자연 회복은 초당 0.3, 적중 +1·피격 +0.5는 유지한다. 증가 버프는 합법 발동 시 즉시, 타격형 감소·정지는 선딜/투사체 착탄 시 적용한다. 패시브는 MP를 쓰지 않는다. 장판 멤버십은 매 50ms 재평가하며 이탈한 유닛의 해당 장판 보정만 제거한다. 중복 투사체 감속은 가장 강한 값만 적용한다.

바위는 적을 1칸 밀고 빈 원래 칸에 생성하며, 현행 Lv1 HP는 시전자 최대 HP의 11.72%(`OBSTACLE.hpBp=1172`), 존속시간은 0.5초다. 보스 또는 뒤 칸이 막힌 경우 생성하지 않는다. 밀려난 몬스터의 타깃을 바위로 바꾸고 기존 피해 처리로 파괴한다. 바위는 팀 생존·전리품·대원 결과에 포함하지 않는다. `OBSTACLE_ADD/REMOVE`와 `SKILL_AREA` cue는 바위 스프라이트 및 고정 중심의 지속 이펙트로 표시하고 종료 시 정리한다. 투사체형 몬스터 스킬은 기본 공격과 같은 서버 발사 동기화 경로를 사용하며 몬스터의 최소 0.2초 준비 연출을 보존한다.

### 기본 공격 투사체 표시 (2026-09-22)

원거리 기본 공격은 `WINDUP` 때 `basicAttackId`별 표시 작업을 만들고 `projectileKind`를 함께 전달한다. 서버 `PROJECTILE` cue가 도착하면 해당 작업을 한 번 발사하며, 아바타 Onetime 종료 신호와 예약 모션 슬롯은 발사 조건이 아니다. 빠른 연속 공격이나 종료 신호 누락에도 각 공격의 비행은 독립적으로 진행된다. 발사 전에는 elapsed가 0이며, 서버 결과가 먼저 와도 최소 비행 시간이 끝나기 전에는 피해 FIFO를 풀지 않는다. Pause는 발사도 보류하고 Skip·취소 완료 작업은 다시 생성하지 않는다.

`HeadlessCombatActionLogic`은 기본 행동마다 독립 `basicAttackId`를 만들어 WINDUP과 복사한 피해 effect에 전달한다. `HeadlessCombatEffectLogic`은 PROJECTILE/DAMAGE/MISS/IFRAME_BLOCK/PROJECTILE_IMPACT에 ID를 보존하고 발사 cue에 도착 칸을 담는다. cue 수·난수·판정·시뮬레이션 버전은 유지한다. `PlacementCombatPresenterLogic`은 아바타 기본 공격에 검격·화살(ARROW)·마법탄(MAGIC)을 구분해 적용한다. `PlayBasicAttack`은 아바타에 실제 장착된 무기 코스튬을 `ResolveEquippedWeaponType`(무기 RUID → `EquipmentVisualData` 템플릿 → 서버 사거리 규칙과 같은 `CombatSpatialCatalogLogic:ResolveWeaponType`)으로 분류하고, `GetWeaponAttackActions`의 동작을 대원별로 돌려 Onetime으로 재생한다(활 `shoot1`, 단검 `stabO1·2`, 창 `stabT1·2`, 양손검·해머 `swingT1~3`, 한손검·둔기·마법 무기·맨손 `swingO1~3`). MSW Attack 프리셋은 무기와 관계없이 `alert` 루프만 재생하므로(2026-10-03 Maker 실측) 쓰지 않는다. 근접 물리 기본 공격도 서버 스킬의 `projectileKind=ARROW`를 가지므로 실제 투사체(authoritative) 공격만 종류를 전달한다. 무기 스킬(`swingO1`/`shoot1`)은 `PlaySkillAction`으로 같은 무기 동작을 쓰고 시전형(`heal`)은 그대로 둔다. 검격은 선딜+0.12초의 표시 대기, 화살·마법탄은 `max(BasicProjectileMinSeconds=0.25초, flightTicks × stepSeconds)`의 표시 비행을 사용한다. `CompleteBasicFlight`는 서버 결과를 `confirmed`로 기록하고, 비행도 끝난 뒤 `ready`로 전환해 대상별 피해·사망 FIFO를 해제한다. END는 미확정 탄만 취소하며 확정 탄의 비행·타격 표시를 기다린다. 빈 칸에 도착한 확정 탄도 종료 전 비행을 마친다. 일시정지·배속을 따르고 Skip은 대기 결과를 즉시 순서대로 반영한다. 마법탄은 원본 크기 1배와 발사 방향 FlipX를 적용하며 화살은 비행 방향의 회전도 적용한다. 도착 칸은 발사 때 고정하며 피해를 클라이언트에서 계산하지 않는다. 일반 몬스터 몸통 공격과 고유 스킬 연출은 기존 경로를 유지한다. v2 투사체형 몬스터 스킬은 같은 발사 동기화 경로에 해당 스킬의 연출을 연결한다. 구체 RUID·확장 계획은 `plan/Combat_Projectile_Design.md`에 기록한다.

히든 5종·차원 4종은 각각 신규 5개 스킬을 사용한다(신규 45종). 구형 히든 스킬·책 25종은 별칭으로 해석한다. 보스 원안과 리소스 출처는 `Docs/plan/Boss_Skill_Expansion_20260929.md`를 참조하며, 병합본의 경제·전승·보유 호환은 이 문서의 현행 계약을 따른다.

### 몬스터·스킬 병합 (2026-09-29)

2026-10-05 확정 로스터: 일반·정예 공용 50종·던전별 일반 보스 20종·테마 히든 5종·등급 차원 4종, 정식 79종입니다. 일반 출현 풀은 100행이며 정예와 다음 등급 일반이 같은 ID·스킬·기본 능력치를 공유합니다. 공용 스킬은 다음 등급 일반 항목을 기준으로 통일합니다. 일반 스킬은 하급 일반·중급 희귀·상급 영웅·최상급 전설이고 최상급 정예도 전설입니다. 침략 전용 일반·정예의 스킬 등급도 이 등급/역할 규칙을 따릅니다. 최상급 일반 보스는 자기 전설과 다른 무작위 전설 하나를 보유하며 추가 스킬은 HP 50% 이하부터 사용합니다. 히든·차원 보스는 일반~궁극 각 1개, 총 5개를 소유하고 난이도별로 3/4/4/5개를 사용합니다. 몬스터 궁극은 히든 5개·차원 4개만이며 캐릭터의 4차 승급 후 5단계 고유스킬 10종이 궁극입니다. 평상시 정예는 다음 등급 일반의 최종 스펙을 공유하며, 2026-10-17부터 던전별 주는 피해 배율로 권장 전투력 기준 소대의 평균 HP 손실 약 65%를 목표로 합니다. 받는 피해는 100%이며 침략 정예의 기존 50%/150% 보정은 유지합니다. 기본 공격력·방어력 감소와 별도 정예 HP 약화는 폐기합니다. 전체 정의·외형 149행에는 침략 12종·저장 호환 58행이 포함되며, 스킬 189행(대표 144·전용 45) 중 호환 대표 62행은 획득 비활성입니다. 신규 38개 정의는 기존에 검증한 효과·아이콘·모션을 새 ID로 연결하고 기존 75개 교체 별칭과 이미 소유한 정예 전용 효과를 보존합니다. MonsterDropData는 678행이며 비활성 스킬의 드롭 확률은 0입니다.

마나 자연 회복은 `CombatManaStateLogic`, v2 피격·회복은 `HeadlessCombatHitPipelineLogic`·`HeadlessCombatDamageResolutionLogic`·`HeadlessCombatVitalEffectLogic`, 투사체·장판 표시는 `PlacementCombatEffectsPresenterLogic`에 연결한다. `PlacementCombatPresenterLogic`은 설치형 화면 컨텍스트와 장애물 액터를 유지한다.

몬스터 기본 공격 연출(2026-09-30): `PlacementCombatEffectsPresenterLogic.MonsterPoses`는 전투 칸·서버 좌표를 바꾸지 않고 UI 표시 좌표·크기·회전만 합성한다. 근접은 축소·기울임 준비 → 표적 앞 돌진 → 충돌 확대 → 원위치·원각도 복귀 순서이고 피해 표시는 충돌 시점까지 대기한다. 보스(`SPAWN cue.boss`)는 몸을 기울이지 않고(회전 0) 돌진 거리를 일반 몬스터의 40%로 줄여 큰 몸집의 무게감을 유지한다(2026-10-07). 보스 스프라이트는 생성 시 첫 대원 앞 형제 순서로 옮겨 겹칠 때 대원이 앞에 보이며, 전투 시작 시 `ArrangeBoardLayers`가 순서를 복원한다. 원거리는 0.2초 몸 흔들기와 발사 반동을 주며 서버 PROJECTILE cue 뒤 투사체를 최소 0.25초 표시한다. 재생 속도·일시정지를 따르고 사망·건너뛰기·화면 종료·감소 모션에서 원래 변환을 복원한다.

기본 공격 공속 연출(2026-10-06): `HeadlessCombatActionLogic.ScaleBasicCooldownTicks`는 기존 고유 가속·공속 증감의 반올림을 공유하며 WINDUP의 `basicMotionIntervalMs`는 무기 간격·둔화를 포함한다. `PlacementCombatEffectsPresenterLogic.RequestMotionWithCadence`는 동작별 평타 배율을 최대 2배로 캡처하고 게임 시간 기준 몸 동작 시작을 초당 2회까지 허용한다(`MaxBodyMotionsPerSecond=2`, `motionStartWait` 최소 0.5초). 초과하는 몸 동작만 최신 요청으로 보존하며 `PresentIndependentSkill`은 시전마다 몸 대기 전에 독립 효과를 시작한다. 기본 투사체는 기존 PROJECTILE cue에 따라 각각 시작하므로 표시 동작 제한을 공유하지 않는다. 아바타는 네이티브 이벤트에 평타 배율 × 시작 시 전투 배속을 전달하고, GUI의 기존 배속·정지 값 갱신은 유지한다. 몬스터 스프라이트에는 평타 배율과 전투 배속을 곱하되, 스프라이트 몬스터의 평타 배율은 `[1, COMBAT_MONSTER_ATTACK_CLIP_MAX_RATE]`로 묶어 긴 쿨타임의 슬로모션과 개체별 속도 차이를 막고, 모든 몬스터 클립에 공통 기준 배율 `COMBAT_MONSTER_CLIP_BASE_RATE`(0.5)를 곱한다(2026-10-18). 칸 이동은 직전 CELL_MOVE와의 틱 간격으로 미끄러지는 시간을 정하고(`ResolveCellMoveSeconds`), 짧은 유예(`MoveIdleGraceSeconds`) 뒤에만 대기 자세로 바꿔 걷기 클립이 걸음마다 다시 시작되지 않게 한다. watchdog과 표시 대기는 게임 시간으로 진행하며 피격 정지·일시정지 중에는 진행하지 않는다. 종료·사망·배우 재사용 시 배율과 표시 대기를 해제한다. 서버 전투 속도·데미지·숫자 표시·투사체·스킬 효과 횟수에는 초당 2회 제한을 적용하지 않는다. 재생 중 배속 전환·정지의 네이티브 아바타 반영은 추가 검증 대상이며 [런타임 확인 범위](Operations/Runtime_UI_Verification.md#기본-공격-공속-동작-검증-2026-10-06)를 따른다.

전투 즉시 결산 버그: 서버의 `placement-hex-56-monster-balance-v12`를 화면이 v11 외 구형 기록으로 오판했다. `ExpeditionCombatSessionOrchestratorLogic.BeginCombatReplay`는 v11·v12 모두 인트로와 cue를 재생하고 더 오래된 기록만 결과 화면을 표시한다. 저장 전투를 재계산하거나 보상을 다시 지급하지 않는다. `combat_intro_presentation_regression.py::ReplayVersionRegression`은 서버 생성 버전과 화면 허용 버전의 연결을 검사한다.

초기 병합 검증(옛 스킬 교체 전): Maker 빌드 오류 0·경고 48, 시작 카탈로그 `PROJECT_READY`·`STARTUP_CONTENT_OK`를 확인했다. 합성 v12 리플레이를 `Navigate("START_MANUAL_REPLAY", ...)`로 전달하여 `BASE/NODE` 소유권 → 인트로 → 공격 모션 → tick 80 종료 → 결산 순서를 확인했고 해당 실행 로그 오류는 없었다. 실제 계정의 조우·전리품 지급 전체를 재검증한 결과는 아니다. v2 효과·보스 45종/9개 순환·마나·투사체·레벨업·보유 호환·운영 응답·시연판 선택 회귀와 생성기 일치를 검사했다. 전체 회귀 실행기는 병행 작업의 미분류 `event_skill_stone_grade_regression.py` 때문에 실행하지 못했으므로 전체 테스트 통과로 해석하지 않는다.

### 개발 단계의 옛 몬스터 스킬 교체

2026-09-29 사용자 결정: 기존 보유 스킬도 현행 기획으로 교체한다. 제거한 75종은 명시적 교체표의 현행 스킬에 연결한다. 2026-10-05 로스터와 궁극 범위에 따라 교체 대상의 현재 등급·종류·궁극 슬롯 규칙을 적용하며, 과거 일반 보스/호환 스킬의 궁극 등급은 전설로 조정한다. 이미 장착한 현행 스킬과 겹치면 교체 대상의 현재 등급·종류·궁극 구분에 맞는 미보유 스킬을 결정적으로 선택한다. `CharacterDomainLogic.MigrateRetiredSlotSkills`는 슬롯 메타데이터의 skillId만 교체해 숙련도·출처를 보존한다. `SkillProjectionDomainLogic.NormalizeSkillStoneStackables`는 옛 스킬북 수량을 현행 스킬북에 합산한다. `FacilityStatePolicyLogic.MigrateRetiredMonsterSkills`는 교관 전승과 진행 중 은퇴 선택을 전환하며, 미결 레벨업 후보도 기존 이관 경로에서 전환한다. 미결 일반 후보는 히든·차원 보스 및 궁극 스킬을 제외하고 같은 등급으로 바꾸며, 후보 간 중복과 표시 목록의 불일치를 방지한다. 완료된 선택·은퇴 이력과 고유 스킬은 이 교체 대상이 아니다. 재접속 시 같은 데이터를 다시 교체하거나 스킬북을 중복 합산하지 않는다. 옛 ID 목록은 저장 데이터를 현행 ID로 바꾸는 표일 뿐, 옛 효과를 실행하는 스킬 정의가 아니다.

교체 검증: 호스트 회귀 30개(75종 전체 교체·소유 ID·레벨업·은퇴)와 연출 검사 6개, 스킬 생성기 두 개의 `--check`가 통과했다. `MonsterFullData`는 정렬된 번역 자료를 사용하는 시스템 임시 스냅샷에서 실제 콘텐츠 생성기 출력과 바이트 일치했다. Maker 빌드 오류 0·경고 48, 시작 검증 `STARTUP_CONTENT_OK`를 확인했다. `server_main`의 합성 보유 데이터로 기존 현행 슬롯 보존·중복 없는 교체·숙련도 4/77·스킬북 3+4=7·교관/은퇴/미결 후보 전환·재실행 무변경을 검사하여 `DE-SKILL-REPLACE FINAL_DONE catalog=151 mastery=4/77 books=7 instructor=true pending=true repeat=noop`을 확인했고 실행 오류는 없었다. 실제 계정 저장·재접속 전체나 모든 스킬의 전투 효과를 재검증한 결과는 아니다. 전체 회귀 실행기는 별도 미분류 `event_skill_stone_grade_regression.py` 때문에 실행하지 못했다.

### 장비 최적화

`EquipmentOptimizationLogic`이 영구 대원 귀속 유스케이스를 담당한다. 공통 착용·보너스·최대 체력 판정은 `EquipmentOptimizationPolicyLogic`, 문구·배지는 `EquipmentOptimizationPresenterLogic`이 소유하며 두 하위 클래스가 귀속 유스케이스를 되부르지 않는다. 무기·방어구 기본 성능 +10%, 장신구 최대 체력 +10% 규칙은 유지한다. `EquipmentCatalogLogic.ProjectCurrentItem`의 새 기본 효과에만 보너스를 적용하여 저장 원본·각인·잠금은 유지한다. `RequestOptimizeEquipment`는 기존 Bridge 권한·속도 제한·운영 플래그와 UoW를 거치며 Inventory·Characters 저장 실패 시 원상 복원한다. 현재 착용 필드 `boundCharacterId`와 영구 필드 `optimizedCharacterId`는 서로 대체하지 않는다.

## 던전 기준 라이벌과 리그 고정 소대

`DungeonRivalMatchingLogic`은 던전 권장 전투력의 90/100/110%로 슬롯을 만들고 비슷함·강함 각 1팀에만 ±2%의 다른 계정 소대를 허용한다. `RivalSquadGenerationLogic`은 선택 대원의 위치별 레벨·승급과 합법적인 실제 장비·스킬을 사용해 목표 합계를 구성한다. 목표 초과 시 AI 기본 스탯을 조정한다. `QueryDungeonSnapshots`는 비슷함·강함 목표의 ±2%를 각각 최대 10키까지 조회하고 본문을 한 BatchGet으로 읽는다. 조회한 후보 중 실제 대원 전투력 합계가 가장 가까운 유효 외부 소대를 선택하며, 부족하거나 조회가 실패하면 AI로 채운다. 조회 본문은 기존 `SharedEndgameStorageSupportLogic`의 포트로 분리했다. 중복 요청과 리그 출발은 일반 후보 조회를 생략한다. 공개 투영은 장비의 탐험 효과도 보존한다.

`LeagueRivalRosterLogic`은 등급별 활성 던전 평균을 저장하고 첫 출전 확정 후 시즌 AI 로스터를 유지한다. 수동·자동 시작은 `ResolveEntryRunMatch`에서 열린 경기의 소대·던전·진행 모드·대원 순서를 대조하고, 수동은 최초 진입 action의 `-run` ID도 확인한 뒤 `ResolveRunMatch`로 대진의 고정 5팀을 주입한다. 불일치는 run/job 생성과 에너지 차감 전에 거절한다. 첫 출전 성장 로스터는 분리된 시즌 사본에서 준비하고 진행권·던전·소대 검증이 성공한 엔트리에만 반영한다. 입장 실패 시 로스터·고정 여부를 바꾸지 않는다. AI는 기본 스탯·장비/스킬 ID와 동결된 장비 효과·전투력 산출값을 저장하고 같은 전투 파이프라인으로 복원하며 유저 고스트는 실제 전투 스냅샷을 유지한다. 소형 리그 던전은 6팀 시작점을 가진 그래프를 사용하되 던전 등급과 보상은 유지한다.

`DiamondLeagueRegistrationLogic`은 개인 League 마커를 forceSave한 뒤 `DiamondLeagueRosterStorageLogic`에 공개 소대를 발행하고 고정 상대 저장을 forceSave한다. 등록은 첫 개인 저장 전에 공개 문자열과 상대 구성 결과를 한 번 확정하며, 같은 세션의 `DIAMOND_REGISTRATION` 후처리는 원 요청·마커·완료 문자열만 사용한다. 개인 ACK 유실은 기존 저장 복구를 기다리고, 공개 ACK 유실은 exact body를 읽어 확인한 뒤 인덱스와 미완료 개인 저장만 진행한다. 확정된 1000005 거절은 이미 존재하는 낮은 version body에 CAS만 허용한다. UNKNOWN 또는 1000005 뒤 본문이 없으면 조건부 생성 보장이 없어 자동 첫 Set 재전송은 하지 않는다. 다른 body나 개인 원문 변경은 덮어쓰지 않고 해당 후처리를 격리한다. 이 미확정 분기는 자동 완료가 입증되지 않았다. `setupComplete`와 `publicationPending`은 별도 상태이고, 활성 인덱스는 다이아 1·강등 0인 검색 보조 값이며 body와 원자 저장되지 않는다. 기존 시즌의 팀 ID·대진·순위와 동결 성장값, 공개 소유자 토큰의 본인 제외는 유지한다.

시즌 강등·멤버 무효화의 `FlushPublication`도 `DIAMOND_MEMBERSHIP_PENDING` 개인 저장 전에 원 멤버·version·공개 문자열을 동결한다. 개인 ACK 확인 이후에만 같은 `DIAMOND_REGISTRATION` 후처리 대기열에서 공개 본문·인덱스를 완성한다. `publicationPending` 해제는 기존 지연 저장을 유지하며 두 번째 강제 저장이나 정상 확인 조회를 추가하지 않는다. 등록과 membership 모두 첫 후처리의 스크립트 예외를 보존·보고하고 같은 capability로 재개한다. 로컬 Store가 값을 대입한 뒤 dirty 표시에서 실패한 경우 그 정확한 문자열을 유지하고 dirty 표시만 마친다. 새로운 계정 필드나 durable intent는 없으며, 세션 소멸 뒤 모든 미확정 공개 쓰기의 자동 완료를 보장하는 변경은 아니다.

후속 리뷰에서는 개인 시즌 저장 전 공개 소속 갱신, 카탈로그 변경에 따른 AI 복원 전투력 변화, 넓은 후보 조회의 두 구간 누락, 공개 탐험 장비 효과 누락, 출전 화면의 레거시 자동 재개 RPC, 잘못된 다이아 후보의 유효 유저 슬롯 소비를 수정했다. `rival_loadout_matching_regression.py`·`rival_roster_v3_regression.py`와 기존 리그·공개 전투력 회귀의 서로 다른 63건을 통과했다. Maker `RivalLoadoutFixtureLogic`은 실제 카탈로그의 등급 평균과 AI 12명 복원, 일반 탐험 7팀 중 외부 2팀 매칭·두 구간 조회, 익명 공개 투영·본인 제외, 리그 대진 5팀과 수동·자동 6팀 시작점을 총 24개 검사로 확인했다(`storageWrites=0`). Maker 빌드는 오류 0·경고 49건이며 `Navigate("OPEN_LEAGUE_ENTRY", "")`의 MODAL/LEAGUE_ENTRY 전환 완료를 로그로 확인했다. 화면 세부 상태를 읽는 후속 실행은 Play 종료로 unavailable이어서 실제 다이아 선택창·등록 거래 검증으로 확대하지 않는다. 발행 월드의 실제 두 계정 간 영구 DB 매칭은 미실측이다.

당시 전체 구조 검사는 MonsterSkillV2 계열·EquipmentOptimization·LeagueRewardChest/LeagueSeasonReward·SkillStoneIconPresentationLogic의 역할 미등록 9건과 관련 등록 검사에서 실패했다. 라이벌 신규 6개 클래스의 등록과 역할 의존은 별도로 확인했으며 등록 도우미의 상위 Application 의존은 Domain 프로필 조회로 제거했다. 별도 던전 확장 회귀도 기존 UI/캐릭터/RAM 런타임 API를 담지 않은 fixture에서 실패했다. 라이벌 변경의 통과 근거에 이 검사들을 포함하지 않는다. 후속 구조 리뷰에서 클래스 역할 목록의 누락·삭제 잔여 행·소유 경로를 현재 소스에 맞췄으며, 745개 클래스의 등록 정합성 검사는 통과했다. 후속 기타 감사 수정에서 `SkillChoiceUILogic`은 `Skill/UI`로 이동했다. 구조 예산 위반은 별도 항목으로 남아 있다. 이 정합성 검사의 통과를 전체 릴리스 감사의 통과로 해석하지 않는다.

2차 리뷰에서는 첫 입장이 진행권·run 슬롯·던전·편성 검증으로 거절돼도 성장 로스터가 먼저 고정되는 문제를 네 가지 실패 경로에서 재현했다. 성장 로스터는 시즌 사본에서 준비하고 엔트리 승인 후에만 반영하도록 수정했다. 실제 수동·자동 시작이 열린 경기와 다른 던전·모드·대원을 받아들이던 경로도 재현했다. `ResolveEntryRunMatch`가 소대·던전·모드·대원 순서와 수동 시작 action을 대조하여 탐험 생성·에너지 차감 전에 거절한다. 자동에서 수동으로 인계하는 기존 RAM 경로는 이 신규 시작 경로를 사용하지 않는다.

2차 최종 검증은 라이벌·리그·공개 전투력·입장 비용·변이 던전·콘텐츠 복구 회귀 92건 PASS다. Maker는 `FIXTURE_PASS checks=28 users=2 storageWrites=0`으로 등급 평균·복원·본인 제외·고정 5팀·6팀 시작점과 던전/모드/대원/action 불일치 거절을 확인했다. 최종 빌드 오류 0·경고 51건이며 초기화한 해당 실행 로그의 오류는 0건이다. 기존 전체 구조 검사의 역할 미등록 9건은 여전히 실패 상태다. 실제 두 계정의 게시 DB 매칭·다이아 등록 거래·전체 경기 완주는 이 검증에 포함하지 않는다.

3차 리뷰에서는 등록 대원이 삭제·은퇴해도 `setupComplete=true`가 남고 발행 대기가 없는 조회가 상태 검사를 생략하는 문제를 재현했다. `FlushPublication`은 다음 리그 조회에서 등록을 무효화하고 개인 forceSave 후 공개 후보를 비활성 발행한다. 저장·발행 실패 시 대기를 유지하며 재시도 때 version을 반복 증가시키지 않는다. `BeginMatch`도 소유·은퇴 상태를 검사해 조회 없이 신청해도 재등록으로 응답한다. 유효한 새 3명을 등록하면 이미 확정한 시즌 상대·진행권은 유지한다. 은퇴 시점에 다른 계정의 이미 고정된 시즌 스냅샷을 소급 변경하지 않는다.

3차 검증은 기존 92건에 무효 등록 저장·발행 재시도와 조회 없는 경기 신청 회귀 2건을 추가했다. 94건 실행 중 93건은 통과했고 1건은 다른 작업의 CharacterDataSupportLogic 수정으로 입력 무결성 검사가 실패했다. 해당 1건을 변경이 끝난 입력으로 재실행해 통과했으므로 서로 다른 94건의 통과 근거를 확보했다. Maker는 `DIAMOND_MARKED owner=fixture:invalid active=false members=0`과 `FIXTURE_PASS checks=32 users=2 storageWrites=0`을 확인했다. Play 후 빌드 오류 0·경고 51건, 수집한 해당 실행 normal 오류 0건이다. 등록 대원의 정상·은퇴·삭제 판정과 비활성 공개 후보를 Maker 메모리 fixture로 검증했으며, 개인 forceSave 실패·공개 발행 실패·반복 조회 무저장·재등록 시 고정 팀 유지·진행권 미소비는 호스트 저장 포트 회귀 근거다. 실제 두 계정의 게시 DB 거래·다이아 선택창 확정·전체 경기 완주는 여전히 미실측이다.

4차 리뷰에서는 `AsyncSnapshotLogic.ProjectPublicCombatant`가 스킬 ID와 공격력·HP는 보존하지만 확정된 `modifiers`·피해 감소·성격 정보를 버려 실제 유저가 상대가 될 때 패시브·성격 전투 보정이 사라지는 문제를 재현했다. 공개 투영은 성격 적용 상태·몬스터 패시브·피해 감소·회피·상태 저항·치명타·속성·방어 보정을 명시적으로 복사한다. 선택적 수치가 없으면 추가하지 않고, 명시적 0은 유지하여 전투 기본값·장비 fallback을 바꾸지 않는다. 전투력 합계와 스탯은 재산정하지 않으며 개인 대원 ID는 계속 제외한다. 현재 공개 스키마의 선택 필드 추가이고, 기존 동결 소대에 누락된 성격·보정 원본을 소급 추정하지 않는다. 다음 공개 발행·새 시즌부터 보존된 값이 반영된다.

4차 검증은 기존 라이벌·리그 회귀에 원본/공개/JSON 복원 후 `BuildPartyUnitDerivedCombatStats` 일치와 몬스터 패시브 보존 회귀를 추가하고 5번째 슬롯·상속 고유스킬 공개 투영 회귀까지 총 107건 PASS다. 다이아 실제 유저 11팀의 보정 보존과 저장 크기 제한도 회귀에서 확인했다. Maker는 공개 패시브·성격 복사와 저장 sanitizer를 거친 JSON 복원을 포함해 `FIXTURE_PASS checks=34 users=2 storageWrites=0`을 확인했다. 최종 실행의 build 오류 0·경고 51건, normal 오류 0건이다. 최초 JSON 검증 fixture는 sanitizer 없이 네이티브 인코더를 호출해 빈 테이블 UnknownType 오류를 냈으며, 저장 경로처럼 빈 선택 분기를 정리한 후 재검증했다. 실제 두 계정의 게시 DB 거래·선택창 확정·전체 경기 완주는 미실측이다.

5차 리뷰에서는 실제 조우의 `BuildRivalCombatEncounter`가 스킬 1개로 몬스터 행을 만들면서 고유스킬·숙련도·전체 로드아웃·성격 보정을 버리고, 남은 HP를 최대 HP로 바꾸는 문제를 재현했다. 공개 투영에서 보정이 살아 있어도 이 경계에서 다시 소실됐다. 조우에 분리된 `rivalCombatants`를 전달하고 `HeadlessCombatUnitTargetLogic.BuildUnits`가 양측을 같은 대원 구성 경로로 조립한다. 라이벌은 MONSTER 진영·M ID·적 시작 칸을 유지하며 `isRivalCharacter=true`로 구분한다. 최대 HP와 현재 HP를 분리하고 전체 스킬·숙련도·스탯·고유/상속/보유 고유스킬·보정·원거리 정보를 유지한다. 매복 보너스는 원래 firstStrikeDamageBp에 한 번 더하며 원본 동결 스냅샷은 변경하지 않는다. 고유스킬 MP·발동·원거리 후퇴·도발 범위의 PARTY 전용 분기를 실제 라이벌 대원에게도 적용한다. 일반 몬스터와 rivalCombatants 없는 구형 조우는 기존 경로를 사용한다. 일반 탐험·리그와 수동·자동 조우가 같은 경계를 호출한다.

추가로 회복 위임 경로의 `HeadlessCombatVitalEffectLogic.ApplyHealKindEffect`에 사망 가드가 없어 HP 0·alive=false 대상과 같은 틱의 사망 대상을 회복시키는 문제를 재현했다. 위임을 받는 공통 경계에서 대상의 생존·HP를 먼저 검사하며, 회복·초과 회복 보호막·회복 기여도·회복 cue를 모두 생략한다. 살아 있는 대상의 원래 회복량·초과 회복 집계는 유지한다. 회복 회귀 fixture에는 기존 누락 의존인 GetBasicBox를 로드했으며 assertion은 변경하지 않았다.

5차 확장 검사에서 `unique_behavior_extension_regression`의 과거 frost/venom/shadow 4단계 해시 3개와 `combat_tuning_catalog_regression`의 몬스터 MP 기대값 검사가 실패했다. 이번 고유스킬/MP의 라이벌 허용 조건만 메모리에서 이전 조건으로 치환한 비교에서도 같은 실패를 확인했다(프로젝트 파일 수정 없음). `monster_skill_regression`의 클라이언트 도감·검색·드롭·숨겨진 보스 책 검사 4건도 실패했으며 이 경로들은 이번 라이벌 조립 수정의 통과 근거에 포함하지 않는다. 회복·상속·5번째 슬롯 회귀의 실행 경로에 필요한 로컬 모듈 경로를 명시하여 import 실패를 해결했다. 위 실패를 통과로 기록하거나 고정 해시·기대값을 완화하지 않는다. 실제 두 계정의 게시 DB 거래·다이아 선택창 확정·전체 원정 경기 완주는 여전히 미실측이다.

5차 최종 검증은 라이벌·리그·공개 전투력·입장·변이 던전·콘텐츠 복구와 회복·상속·5번째 슬롯 전투 회귀를 한 실행에서 122건 PASS로 확인했다(310.060초). 실제 `InitializeBattleState`의 아군/적 전투 수치·전체 스킬·숙련도·MP 일치, 게이트를 완화하지 않은 `RunBattle`의 적 고유스킬 발동, 구형 몬스터 경로 유지와 매복 가산·원본 불변성을 포함한다. Maker에서는 `FIXTURE_ENEMY uniqueCast=1 mp=0 hp=260 maxHp=400`과 `FIXTURE_PASS checks=38 users=2 storageWrites=0`으로 적 고유스킬 발동·HP/MP와 HP 0/alive=false 회복 차단을 확인했다. 해당 검증 로그의 normal 오류 0건, build 오류 0·경고 51건이다. 앞선 검증에는 별도 클라이언트 MakerScript의 `member detail owner required` 오류 1건이 있었으며 최종 재검증과 구분한다. 전체 프로젝트·게시 DB·원정 경기 완주 통과를 주장하지 않는다.

6차 리뷰에서는 패시브만 장착한 현재 대원/라이벌에 `HeadlessCombatLoadoutCatalogLogic`이 `guardian_combo` 같은 미장착 직업 액티브를 넣는 문제를 재현했다. 명시적인 장착 정보가 있으나 사용 가능한 액티브가 없으면 `BASIC_ATTACK_ONLY`·빈 액티브 목록으로 기본 공격만 사용한다. 장착 정보를 아예 갖지 않은 구형 소대는 기존 `MASTER_ROLE_FALLBACK`을 유지한다. 패시브 고유스킬과 장착한 몬스터 액티브의 MP 공유는 기존 `InitializeNaturalRecovery`에서 이미 처리하고 있었으며, 양 진영의 피해/자연 MP 획득과 실제 액티브 시전·소비 회귀로 확인했다. 이 MP 규칙은 변경하지 않았다.

전투 규칙 변경은 신규 결과에 `placement-hex-56-rival-loadout-v13`으로 기록한다. 리플레이 화면의 허용 목록과 Maker 고유스킬 fixture 버전도 함께 갱신하며 v11·v12 저장 cue 재생은 유지한다. 기존 저장 결과를 새 규칙으로 재계산하거나 보상을 재지급하지 않는다.

6차 검증은 라이벌·리그·공개 전투력·입장·복구·회복·상속·5번째 슬롯과 몬스터 MP 회귀 131건을 통과했다. v13 변경 뒤 리플레이/전투 시각 17건과 저장 버전/리플레이 identity/회복/액티브 경계 16건을 추가 검증했으며, 세 실행의 중복을 제외한 테스트 ID는 156개다. Maker는 `FIXTURE_LOADOUT passiveOnlySkills=0 legacySkills=1 activeSkill=skill_monster_mon_orange_mushroom activeMp=0`과 `FIXTURE_PASS checks=42 users=2 storageWrites=0`으로 기본 공격 전용·구형 fallback·패시브 고유와 장착 액티브의 MP/시전·v13을 확인했다. 해당 실행 normal 오류 0건, 최종 build 오류 0·경고 51건이다. 리플레이 허용 분기는 호스트 포트 회귀이며 실제 화면 가시성 검증으로 확대하지 않는다. 몬스터 책 효과 전달 확장 회귀 3건은 숨겨진 보스의 legacy 매핑 KeyError, horned_mushroom 정의 불일치, fixture의 GetBasicBox 미로드로 실패했고 통과 근거에서 제외한다. 이전 확장 실패와 게시 DB·전체 원정 완주 미실측도 유지한다.

7차 리뷰에서는 변이 던전 강화가 현재 매칭 전투력 대신 구형 NPC용 스탯 환산을 사용하여 장착 스킬 점수를 누락하고 장비·패시브·부상을 잘못 반영하는 문제를 재현했다. 6,330 AI 팀을 125% 강화할 때 목표 7,913 대신 7,000으로 계산했다. `ComputeCombatantMatchingPower`는 현재 구성 점수 스키마가 있는 스냅샷의 확정 `power`를 사용하며, `ProjectPublicCombatant`는 익명 구성 점수도 분리 복사한다. 강화 후 런 `power`와 실전 수치만 변경하고 강화 전 로드아웃 구성 점수·장비·스킬·레벨·승급·원본은 보존한다. 구성 점수가 없는 구형 NPC의 단위 변환과 기존 저장 런·결과는 유지한다.

7차 검증은 라이벌·리그·변이·콘텐츠 복구·공개 전투력 회귀의 서로 다른 77건을 통과했다. 최초 77건 실행의 1건은 fixture가 기존 `ApplyEventEncounterOptions`를 누락해 실패했으며, 실제 메서드를 로드하고 변이 회귀 9건을 재실행해 통과했다. 기대값은 변경하지 않았다. 신규 회귀는 AI·부상/패시브 대원의 원본/공개/JSON 복원에 같은 강화 목표를 적용하고, 100% 재투영의 불변성·중상 전투력 0·구형 NPC 단위 분리를 확인한다. Maker는 `FIXTURE_MUTATION baseline=6330 target=7913 publicRestore=7913`과 `FIXTURE_PASS checks=45 users=2 storageWrites=0`을 확인했으며 해당 실행 normal 오류 0건·build 오류 0·경고 51건이다. 앞서 기록한 확장 회귀 실패와 게시 DB·다이아 선택 확정·전체 경기 완주 미실측은 이번 통과 범위에 포함하지 않는다.

8차 리뷰에서는 실제 유저 공개 소대가 매칭된 뒤 `SupportBuildRunParties`가 개인 ID 없는 스냅샷을 멤버 HP 초기화로 넘겨 `MEMBER_HP_CHARACTER_ID_MISSING`으로 입장에 실패하는 문제를 재현했다. 공통 수동·자동 파티 생성 경계에서 공개 라이벌의 복사본에만 파티·슬롯 기반 런 내부 ID를 부여한다. 원본 공개 소대의 익명성과 기존 플레이어·AI·리그 ID를 보존하며, 멤버별 피해·전투 준비·결과 반영·JSON 복원·재공개를 회귀로 확인한다. 개인 ID 없는 플레이어 데이터는 계속 거절한다.

8차 검증은 라이벌·리그·전술 매복·NPC 명령·패배 복구·콘텐츠 복구 회귀의 서로 다른 63건을 통과했다. 최초 실행의 전술 매복 7건은 fixture의 `BuildEventCombatStatuses`·`GetEventEffectBp`·`GetTuning` 누락으로 실패했고, 실제 메서드 로드와 부분 클래스 캐시 재로딩을 보완한 뒤 해당 12건을 재검증했다. 기대값은 변경하지 않았다. Maker는 `FIXTURE_PUBLIC_RUN manualParties=8 autoParties=8 users=2 hpBp=7500 battlePrepared=1 anonymousSource=1`과 `FIXTURE_PASS checks=50 users=2 storageWrites=0`을 확인했다. 수동·자동 전체 파티 생성과 실제 라이벌 전투 준비 경계를 실행했으며 해당 실행 normal 오류 0건·build 오류 0·경고 54건이다. 게시 DB의 실제 두 계정 매칭·다이아 등록 거래·전체 경기 완주와 이전 확장 실패를 통과로 확대하지 않는다.

9차 리뷰에서는 실제 전투 결과가 아군 `partyStates`만 기록하고 상대 라이벌 HP를 누락하여 수동·자동 결과 반영이 라이벌의 전투 전 HP를 유지하는 문제를 재현했다. 실제 HP 0인 패배 라이벌도 기존 100% HP에서 회복 하한을 적용해 100%를 유지했고, 승리 라이벌의 종료 HP도 사라졌다. `AssembleBattleResult`는 라이벌 대원의 종료 HP를 `rivalStates`에 별도로 기록한다. `ApplyRivalBattleResult`는 기존 멤버 HP 검증을 재사용하며 양쪽 결과 트랜잭션 사본에서 HP 반영 후 약탈·부상·회복 하한을 적용한다. 상대 HP의 ID·누락·중복·범위 오류는 부분 게시 없이 거절한다. 일반 몬스터·NPC 프록시와 상대 HP 목록 없는 기존 저장 결과는 이전 동작을 유지하며 시뮬레이션/cue 버전은 바꾸지 않는다.

9차 검증은 라이벌 HP·로드아웃·리그·매복·복구·회복·몬스터 MP와 저장 코덱/리플레이 identity의 서로 다른 84건을 통과했다. 최초 확장 실행은 전투 helper `StatDebuffKind` 조회 오류 3건과 현재 입장 DTO(`entryIntent`·`expectedEntryVersion`)를 누락한 리그 fixture 2건이 실패했다. 현재 소스에서 전투 3건을 재검증하고, 리그 fixture를 MATCH/REGISTER·버전 입력에 맞춰 재검증했다. 후속 1건은 실행 중 `MonsterSkillData.csv` 변경을 무결성 게이트가 감지했으므로 해당 입력이 안정된 뒤 재실행했다. 게이트·기대값을 완화하지 않았다. Maker는 실제 전투 완료 후 결과 HP와 수동·자동 합성 승패 전이 4건을 확인했고 `FIXTURE_RIVAL_HP completedBattle=1 manualCases=2 autoCases=2 defeatedHpBp=3000 winningHpRecorded=1 rollback=1 legacy=1`, `FIXTURE_PASS checks=57 users=2 storageWrites=0`을 남겼다. 최종 build 오류 0·경고 54건, 해당 실행 normal 오류 0건이다. 앞선 동시 작업의 숙련도 빌드 오류와 MakerScript FillJob 오류는 최종 성공 로그와 구분한다. 게시 DB 거래·다이아 등록 확정·전체 원정 경기 완주 및 이전 확장 실패는 이번 통과 범위에 포함하지 않는다.

10차 리뷰에서는 실제 자동 출정 writer가 `rivalRoster`에 배열만 기록하고 reader가 `.parties`를 요구하여, 정상 매칭한 외부 유저 소대와 리그 고정 상대를 새 AI로 교체하는 오류를 재현했다. 새 출정은 매칭 객체를 분리 복사한 로스터 schema 2를 기록하고 실제 팀 수·소대 구성·정책을 그대로 사용한다. 기존 dispatch 배열은 실제 개수 그대로 호환하며, 새 로스터의 목록·버전·개수 오류와 frozen layout 참여자 수 불일치는 `RECOVERY_REQUIRED`로 중단한다. 구형 schema 1 helper의 별도 보충 계약은 유지한다. 또한 최상급 던전의 8개 시작점을 6팀 리그에 사용한 뒤 metadata만 6으로 바꾸어 입장 검증이 실패하는 문제를 수정했다. 수동·자동 모두 정확한 대진 수의 그래프를 선택하며 던전 등급·테마·출현 풀은 유지한다.

10차 검증은 자동 출정 DTO·라이벌 HP·로드아웃·리그·매복·복구와 저장 코덱/리플레이 identity의 서로 다른 80개 테스트를 최종 통과했다. 추가한 세션 실패 전파 검사의 최초 재실행은 fixture가 카탈로그 지시 ID 대신 점수 프로필 `SURVIVAL`을 입력하여 실패했고, 실제 `GetSurvivalDirective`를 읽도록 고쳐 같은 기대값으로 재검증했다. Maker의 첫 진단은 누적 검사 중 10초 실행 제한으로 중단되어 통과 근거에서 제외했다. 전투 진단과 시즌 생성 사이에 진단용 yield를 추가한 최종 실행은 `FIXTURE_DISPATCH users=2 frozenRoster=2 oldArrayPreserved=1 leagueRivals=5 highestAutoStarts=6 highestManualStarts=6 fixedTeams=1`, `FIXTURE_PASS checks=62 users=2 storageWrites=0`을 확인했다. 실제 writer→JSON→`CreateInitialLiveSession`과 최상급 수동 설정을 실행했으며, 해당 실행 normal 오류 0·최종 build 오류 0·경고 54건이다. 게시 DB 거래·다이아 등록 확정·전체 원정 경기 완주 및 이전 확장 실패는 이번 통과 범위에 포함하지 않는다.

11차 리뷰는 AI 성장/예산/승급 슬롯·장비 투영, 시즌 compact 복원·고정 상대 대진과 본인 소대 제외, 자동 dispatch 로스터 보존을 재검토했다. 이 범위에서 새로 재현한 결함은 없으며 구현과 현행 기획 계약을 변경하지 않았다. 자동 dispatch·라이벌 로드아웃·리그 회귀 39건을 통과했고, 별도 호스트 검증에서는 레벨 101~103·승급 4를 기준으로 다이아 AI 11팀(6330)·33명을 생성/복원한 뒤 실제 `ValidateLoadout`으로 모두 확인했다. Maker 추가 최대 성장 검사에서는 START 로그만 확보하고 DONE을 확인하지 못했으므로 완료/소요 시간 근거로 쓰지 않는다. 동시에 기록된 다른 MakerScript의 JSONEncode 오류도 라이벌 검증 성공으로 취급하지 않는다. 게시 DB 거래·다이아 등록 확정·전체 경기 완주와 최대 성장 생성의 별도 Maker 완료 확인은 미실측으로 유지한다.

### 생명의 샘 회복과 부상 정산

`DungeonEventLogic.RecoverPartyFully`가 canonical 멤버 HP를 100%로 복원하고 snapshot의 `injurySeverity`를 NONE으로 바꾼다. 대상 ID는 `party.curedInjuryCharacterIds`에 기록하고 이전 `resolvedCombatInjuries`에 `healed=true`를 붙인다. 전투 중복 처리 기록은 보존하며 기존 예약 부상 원인을 해제한다. `SettlementRewardSupportLogic.SupportApplyInjuries`는 해당 대원의 기존 계정 부상을 먼저 해제한 뒤 치료되지 않은 후속 부상 사실을 적용한다. 현재 멤버 투영은 치료 표시가 붙은 과거 부상을 제외한다.

부상 대원의 던전 안 회복 상한(경상 80%·중상 50%)은 `ExplorationPartyHpDomainLogic`이 snapshot `injurySeverity`로 계산한다. 회복 delta 계획, 패배 HP 하한 계획, 전투 결과 계획이 모두 `CapHealedHpBp`를 거치며, 회복 전 HP보다 낮추지는 않는다. 전투에는 `BuildCombatSnapshots`가 전투용 사본에만 `injuryHealCapBp`를 실어 보낸다. 이 값으로 `HeadlessCombatVitalEffectLogic.GetHealCeilingHp`가 회복 파이프라인을 막는다. `CombatManaStateLogic`의 지속 회복도 같은 식으로 상한을 계산한다. vital 로직이 이미 mana 로직에 의존하므로 순환 의존을 피하려고 식을 그 안에 직접 둔다. 저장 HP 맵의 스키마는 바뀌지 않는다. 생명의 샘은 부상을 치료하므로 `ApplyPartyFullRecoveryHp`(상한 없는 delta)로 회복한다. 이 경로는 소대 종류를 가리지 않으므로 라이벌의 휴식·이벤트 회복과 라이벌 대원 전투(`BuildRivalCombatEncounter`의 `rivalCombatants` → `BuildPartyUnitEntry`)에도 같은 상한이 걸린다. 플레이어 대 라이벌 전투의 `pendingRivalBattle.defenderSnapshots`는 전투용 사본이라 선택 필드 `injuryHealCapBp`를 함께 저장하며, 이 필드가 없는 이전 저장은 상한 없이 진행한다.

화면 표시는 서버가 계산한 상한을 그대로 받는다. `PlayerRunStateClientProjectionSupportLogic.BuildPlayerMemberHud`가 `memberHud.rows[].healCapBp`를, `HeadlessCombatLogic.EmitBattleSpawnCues`가 SPAWN 큐의 `healCapBp`를 싣는다. 클라이언트의 `PartyStatusHudPresenterLogic.ApplyInjuryCap`(맵 노드 좌측 패널)과 `PlacementCombatPresenterLogic.RenderInjuryCap`(전투 머리 위 체력바)이 `max(현재, 상한)`부터 오른쪽 끝까지를 `HpBarInjuryCapPresenterLogic`에 넘긴다. 이 표시 로직은 체력 채움을 복제한 형제 `InjuryCap` 층에 PixelGUIRenderer 회색 빗금을 칠하고(스프라이트 채움이면 렌더러를 교체), 래스터 크기가 바뀔 때만 다시 칠한다. 상한이 없거나 1만 bp면 층을 숨긴다.

패배 리타이어 조건은 탐험 시작 때 고정한 `combatDefeatPolicy`가 정한다. 2026-10-17부터 `CreateCombatDefeatPolicy`가 `retireOnAnyInjury=true`를 고정해 경상 대원도 리타이어 조건에 포함한다(`BuildRegularCombatInjuryPlan`, 결정 기록 사유 `PREEXISTING_INJURY`). 이 필드가 없는 이전 v3 정책은 중상만 센다. 탈출 포트는 `environment.portsUsed`로 노드별 1회용이며, `ManualExplorationCommandDomainLogic`이 사용된 포트의 `EMERGENCY_ESCAPE`를 `PORT_ALREADY_USED`로 거절하고 자동·라이벌 AI는 사용된 포트를 탈출 후보에서 빼고 휴식 노드로 평가한다.

실패 퇴장(리타이어·보급 고갈·폐쇄 타임아웃, 상태 `FORCED_ROUTED`/`ROUTED`/`RETIRED`/`FORCED_RETIRED`/`DEFEATED`)의 아이템 반출도 같은 정책이 정한다. 2026-10-17부터 `combatDefeatPolicy.failureCargoMode="TOP_SLOT"`이 고정된다. `SettlementLogic.UsesTopSlotFailureCargo`가 이 탐험을 고르면 `ManualProgressionCargoSupportLogic.BuildFailureBagSelection`이 `BuildOrderedBagRows`의 첫 행(가방 맨 위 왼쪽)만 고른다. 고른 행은 비상 탈출과 같은 `FilterEmergencyBag`로 걸러 아이템·지갑 자원을 100%로 정산한다. 골드와 경험치는 `retainedRewardBp`(30%)를 그대로 쓴다. 정산 기록은 `cargo.failureBag`(추가 필드)에 남는다. 철수와 침식 지점 실패는 이미 0%라 제외하고, 이 필드가 없는 이전 정책은 가방 전체 30%를 유지한다. 클라이언트 가방은 GridView index 0 칸에 `ManualExplorationInventoryPresentationLogic.ApplyKeepSlotRing`으로 금색 테두리를 그린다.

`TEMP_DAMAGE_TAKEN`은 파티 이벤트 시계에서 50틱 유지하며 직접 피해·지속 피해·탐험 환경 피해를 1.2배로 만든다. permanent 전투 수치는 변경하지 않는다. 전투 진입 시 활성 효과를 동결하는 기존 규칙을 따라 해당 전투 종료까지 유지하고 만료 뒤 진입하는 전투에는 전달하지 않는다.

숙련도 환급 응답: `SkillProjectionDomainLogic.AttachMasteryRefundResult`는 커밋 성공 스냅샷에 일시적 `masteryRefund={stones,preserved,duplicate}`를 붙인다. 이 일시적 응답 필드는 Characters·Inventory 저장 형식을 바꾸지 않는다. `GrowthChoiceLogic`은 몬스터·고유 전승 호환 ID를 포함한 같은 대상 스킬의 숙련도·메타데이터를 보존하고 미결 선택만 해결한다. `ExpeditionMaintenanceGrowthPolicyLogic`의 `skillMastery` 투영으로 레벨업 확인창도 현재 숙련도를 읽는다. 스킬 관리·레벨업 확인창의 예상 돌 개수와 성공 후 실제 지급 피드백은 분리한다. `SkillChoiceUILogic`·`SkillLoadoutUILogic`은 자기 요청의 성공 응답에서 양수 환급에만 `RewardAcquireOverlayLogic.Show`로 `mastery_stone` 획득 카드를 표시한다. 0개·숙련도 유지·중복 응답에는 획득 연출을 생략하고 환급 토스트를 사용하지 않는다. 서버 지급·영수증·저장 형식은 변경하지 않는다. `MasteryRefundPolicyText`는 현행 환급률·돌 경험치를 한국어·영어 문구에 치환한다.


2026-09-30 응답 유실 복구: `GameRequestBridgeSessionLogic.RequestLoad`는 클라이언트가 실제 정적 콘텐츠 캐시를 보유하는지 전달받아 bootstrap 포함 여부를 선택한다. 응답 생성만으로 수신 완료를 가정하지 않으며, 캐시가 있는 화면 조회는 기존 일반 스냅샷 병합을 유지한다. `TutorialFlowLogic`은 초기 지급 응답이 15초 동안 없으면 상관 ID를 가진 최신 Load로 서버 상태를 확인한다. 미지급인 같은 세대만 다시 요청하며, 지급 완료·리셋 세대·완료/건너뛰기는 대기를 해제한다. 지급 영수증과 세대 검증은 기존 서버 경로가 담당한다. `PendingJobComponent.MigrateToCurrent`는 jobs·lifecycle과 같은 작업사본에 누락된 marketReleaseOutbox를 추가하여 한 번의 RestorePayload로 반영한다. 기존 outbox와 영수증은 덮어쓰지 않는다.


2026-09-30 수동 탐험 복구: 빈 ActiveRun 조회에서 새 유료 StartRun을 생성할 수 있는 목적은 명시적 INITIAL 입장뿐이다. 포기·취소·전투/terminal·시작 결과 불명 복구는 새 action ID로 입장비를 다시 청구하지 않는다. ABANDON_RECOVERY가 NONE/CLAIMED를 확인하면 본부로 복귀하며, DETAIL 재조회에서도 원래 조회 목적을 보존한다.


2026-09-30 자동 탐험 UI 요청: 조회·시작·수령·취소·ACK는 발급 전에 방문·request ID·소대·던전·job·로딩 ticket 소유권을 기록하고 소비한다. 만료된 ticket의 Complete 실패는 강제 화면 전환 근거가 아니다. 변경 응답이 15초 없으면 새 유료 시작을 보내지 않고 소대의 권위 GetAuto만 다시 조회한다. ACK/취소 후 NONE은 완료 복귀하고, 아직 남은 job은 명시 조작을 허용한다. 연맹 결과 종료는 현재 handoff만 확인한 리그 결산 화면에 머문 채 소유 ACK를 요청하며(`ContinueAfterLeagueAck`, 결산창 재표시 없음, 2026-10-17), 슬롯 해제 후 성장 큐가 시작되는 기존 순서를 유지한다.


2026-09-30 Load 캐시 신선도: 실제 Load 발급 시 요청 ID와 snapshot 무효화 세대를 기록하며, 최신 발급 요청이 같은 세대에서 돌아온 경우만 일반 스냅샷 캐시에 저장한다. 변경 응답이나 명시 무효화 후 늦은 Load는 기존 신선한 캐시를 덮어쓰지 않는다. 정적 콘텐츠 병합·정확한 요청 ID의 UI 전달은 유지하며, ActiveRun.version 하나로 다른 도메인의 신선도를 판단하지 않는다.

`GameRequestBridgeSupportLogic.MergeSnapshotStaticContent`는 bridge의 세션 메모리에 정적 catalog 파싱 한 건과 부분 payload 병합 한 건만 보관한다. 부분 payload 원문과 `CachedStaticContentJson` 원문이 모두 같으면 JSON 재파싱·재인코딩을 생략한다. catalog 원문 교체는 다시 파싱하며 전체 catalog 수신은 두 가공 캐시를 비운다. `GameRequestBridgeComponent.InvalidateLoadSnapshot`은 병합 결과를 해제하고 정적 파싱은 원문 일치 조건으로 재사용한다. `OnBeginPlay`·`OnEndPlay`는 두 가공 캐시를 해제한다. 캐시의 DTO는 `UIPresentationBridgeSupportLogic.RememberSnapshot`의 복사 경계를 거치므로 화면 수정이 catalog나 다른 소비자를 오염시키지 않는다. 중첩 `snapshot`은 기존 재귀 병합 경로를 유지하고, `ApplyResult`는 각 응답 ID·도메인 스탬프·실패 처리를 그대로 실행한다. 이 가공 캐시는 `requireFresh`를 대신하지 않으며 요청 병합이나 저장 정책을 바꾸지 않는다.


2026-09-30 정비·시설 응답 소유권: 정비 controller의 실제 변경 호출은 context port로 발급 ID와 대원·아이템·정책 편집·확인창 세대를 기록한다. 다른 편집 맥락의 성공/실패는 현재 편집을 닫지 않으며, 공통 스냅샷 재조회는 편집과 확인창이 비어 있을 때 별도로 수행한다. 시설 facade와 clinic은 실제 발급 ID·방문 모드·대원 및 변경 세대를 추적한다. 이전 시설 조회나 이전 변경 payload는 Snapshot을 덮어쓰지 않고 권위 조회로 갱신한다. 기존 모달 소유권과 정비 판매 확인 경로는 유지한다.

R047 정산 복구: 로그인은 durable 초안의 `INVENTORY_FULL`과 `BLOCKED_USER_CHOICE`를 복구 가능한 대기로 유지한다. 사용자 선택 대기는 현재 서버 선택 상태를 `CREATE_LEVELUP_OFFERS`에서 다시 검사하며 앞선 지급 단계는 반복하지 않는다. 수동 정산 대기 초안은 새 revision 키로 저장하고 계정 커밋 성공 뒤 RAM을 공개한다. 계정 저장 실패·불명 시 이전 초안 참조와 RAM을 보존하며 기존 저장 차단 정책은 유지한다.

로그인 정산의 일시적인 draft 읽기 실패는 `LoadUserJson` → `PrepareRunClaim`/자동 정산 → 응답 봉투까지 native code와 단계를 보존한다. `EPHEMERAL_EXPLORATION`은 원 run/job·version·draft 참조를 메모리 복구 항목에 묶고 명시적 deferred 결과를 반환한다. 기존 `BOOTSTRAP_HOOKS` 복구 tick은 Characters·ActiveRun·PendingJobs의 물리 의존 영역만 보호하고 독립 로그인 훅과 플레이를 허용한다. 같은 접속에서 원 정산만 재개하며, 앞서 완료한 수동 정산이나 로그인 지급은 반복하지 않는다. hydrated `LOGIN_HOOKS`의 정산/cleanup 저장 결과가 불명이면 같은 frozen transaction을 보관하고 확정 후 후속 처리한다. `AUTO_LAZY_READY`의 확정된 이전/이후 payload는 같은 job·draft의 version만 전진시킬 수 있다. 부재·해독/형식 오류·run 교체는 재시도나 포기로 처리하지 않고 원문·잠금을 유지한다. 정상 추가 Get/Set·새 DB 키/형식은 없고, 단일 초안의 실패 확인은 회당 기존 Get 1회(바이트 tier 적용)이며 성공 정산의 본래 비용은 별도다. 첫 재개는 일반10초/quota60초 이후, 계속 실패하면 기존300초 tick을 쓰므로 세션 총비용에 유한 상한을 주장하지 않는다.

R047 성장 큐 응답 복구: 조회·성장 확정 대기는 방문 소유 요청 ID와 15초 기한을 사용한다. 무응답은 캐시를 우회한 최신 snapshot 조회로 복구한다. 확정 응답 유실은 원래 offer의 서버 상태를 먼저 확인하고, 여전히 PENDING일 때만 동일 요청 ID로 재전송한다. 처리된 offer는 요약·선택·다음 단계로 진행하며 새 유료 성장 요청을 만들지 않는다. 늦은 조회는 교체된 요청 ID로 거절한다.

R047 로그인 정산 접근: 공개 snapshot에는 private 초안 키 대신 `settlementRecoveryState`만 포함한다. 최초 HOME 진입은 기존 탐험 슬롯 정리 소유자가 최신 상태를 조회해 끝난 정산을 재청구한다. 인벤토리 부족은 공통 안내에서 창고로 진입하고 HOME에서 같은 정산을 재시도한다. 사용자 선택 부족은 최신 전체 snapshot으로 기존 성장 요약·스킬 선택 큐를 진행하고, 완료 콜백은 최신 버전 조회 후 원래 run/job의 정산만 다시 청구한다. 실행 중 탐험 이어하기나 신규 입장은 하지 않는다.

R089 미결 성장 접근: 최초 HOME의 `OfferSettlementRecovery`는 정산 초안을 우선 복구한다. 초안 없이 저장된 미결 레벨업·스킬 선택은 기존 `PostSettlementGrowthQueueLogic.BeginWithSnapshot`으로 재개하고 완료 후 본부로 복귀하며, 이미 활성인 큐는 중복 시작하지 않는다.


### 숙련도 V2 출력 적용 (R085-01/-04, 2026-09-30)

일반 `HEAL`의 합성 기본량 `(baseHeal + INT × intScale)`은 그대로 두고 `coefficientBp`에 출력 곡선을 한 번 적용한다. 배율이 생략되면 `CombatRuntimeRuleData.DEFAULT_HEAL_COEFFICIENT_BP`의 기존 기본값을 먼저 해석한다. 개인 `bonusStats`와 `partyLuckScaleBp`는 각각 한 번 보정하며 명시적 0 배율, 민감 필드 및 Lv1 원본 반환 계약을 유지한다. 입력과 배율을 동시에 키우던 중복 적용을 제거했으므로 숙련된 일반 치유의 다음 전투 결과는 달라진다. 저장 스키마·숙련 레벨/경험치·ID·기능 게이트는 변경하지 않으며 Maker 및 실제 저장→재접속은 미검증이다.

`SkillMasteryScalingLogic.ScaleMonsterPassive`는 원본을 깊은 복사한 뒤 `parameters.v2`의 실제 패시브 계수도 종류별 출력/민감 배율로 보정한다. 보호막·회복·피해·공격/마나 출력은 출력 곡선, 경감·회피·감속·흡수율은 민감 곡선을 사용한다. 작성된 HP 상한, 타수·대상수·범위·제어시간·발동 간격은 바꾸지 않는다. `ScaleSlotUniqueRule`은 5번 슬롯 고유스킬의 `hpBonusBp`도 출력 곡선에 포함하며 별도 고유 슬롯에는 적용하지 않는다. Maker·실 전투 검증은 별도이며 이 항목은 구현 사실이다.


### 숙련의 돌 요청 대상 계약 (R085-02, 2026-09-30)

`SkillMasteryUILogic`은 각 투입 행에 열었을 때의 `expectedSkillId`·`expectedCharacterVersion`을 포함한다. `SkillEquipmentApplicationLogic`은 권위 Characters 버전을 전달하고, `PlanStoneSpend`는 비용/XP 변경 전에 현재 슬롯 ID·Characters 버전을 비교해 불일치는 `VERSION_CONFLICT`로 거절한다. 새 요청 영수증 지문은 이 대상 정보와 인벤토리 예상 버전도 포함한다. 완료 영수증 비교는 새 대상 검사보다 먼저이며, 구형 완료 요청 지문과 기존 중복 지급 방지는 유지한다. 무료 A→B→A 교체도 Characters 버전으로 검출한다. 유료 작업 자동 재시도는 추가하지 않는다.

R047 자동 정산 보완: durable 자동 초안도 기존 커밋 참조를 덮지 않는 revision 키로 저장한다. 계정 커밋 성공 후에만 같은 접속의 RAM job을 공개하고 이전 초안을 정리한다. 초안 참조가 있으면 RAM 유무와 관계없이 그 초안을 읽으며, 읽기 실패를 새 정산으로 대체하지 않는다. 확정 실패·저장 불명은 기존 초안과 RAM을 보존한다.

R047 복구 UI 보완: 성장 요약·선택의 내부 왕복만 완료 콜백 소유권을 유지한다. 사용자가 다른 화면으로 명시적으로 이동하면 복구 방문과 대기 요청을 무효화하여 늦은 응답이 HOME을 열지 않는다. 재청구 후 조회는 최초 수동/자동 ID 집합 밖의 새 탐험을 정리하지 않는다. 빈 ID도 해당 종류의 소유 대상 없음으로 취급한다.


### 하위 스킬 창과 정비 부모 갱신 (R085-03/R003-F3, 2026-09-30)

숙련도 투입과 고유·5번 슬롯 고유 장착의 실제 하위 창 요청은 `TrackChildSkillMutation`으로 정비 방문·대원·부모 화면·편집/확인 세대에 등록한다. 일치 응답은 부모의 전체 권위 `requireFresh` 조회를 예약하며, 늦은 이전 방문/대원의 성공 payload를 직접 적용하거나 현재 편집/확인창을 취소하지 않는다. 실패 부작용도 소유권 검사 뒤에만 적용한다. 숙련도 창은 확정 시 닫히므로 일치 실패는 공통 알림으로 표시하고 버전 충돌은 조회만 수행한다. 전투 준비 부모는 정비 소비자로 등록하지 않으며 기존 팝업 소유권을 유지한다. `R003-F3`는 같은 부모 갱신 결함으로 중복 집계하지 않는다.


R003 메타 표시 정합: 대원 상세 기록과 개명은 상세 헤더의 선택 대원 ID를 기준으로 조회하며, 동일 경력 범위 재클릭은 선택을 바꾸지 않는다. 실제 범위 전환은 헤더·기록 ID를 함께 변경하고 메타 조회 대기 중 개명을 막는다. 상세/갤러리 메타 조회 및 개명·교관 성향 요청은 실제 발급 ID·방문·대원·발급 순서로 응답을 소유한다. 이전 조회가 최신 변경 뒤에 도착해도 적용하지 않고 대원 데이터 버전을 역행시키지 않는다. 다른 기능의 메타 응답은 이 화면 편집을 초기화하지 않는다.


R003 장비 상세 오류·각인 복귀: 소유권이 일치하는 상세 장비 장착/교체/해제/최적화 실패는 숨긴 정비 StatusText 대신 공통 알림에서도 표시한다. 버전 충돌은 같은 대원·슬롯의 권위 조회만 예약하고 장비 변경을 자동 재전송하지 않는다. 각인 진입은 실제 부모 화면·대원·상세 탭을 보관하고, 상세 복귀 시 동일 대원·탭의 실제 상세 열기 계약으로 새 방문을 연다. 이전 각인 방문 종료 뒤 중복 닫기는 새 화면을 이동시키지 않는다.


R004 외형 표시 복구: 유료 외형 거래 완료 신호가 확인되면 동일 작업의 표시 실패는 메타 Snapshot 조회만 재시도한다. 일치하는 조회 성공 후에만 대기를 해제하며, 이전 조회/유료 응답이 새 표시 복구를 완료시키지 않는다. 완료 여부가 불명확한 작업은 기존 동일 operation ID 영수증 재확인을 유지한다. 외형 화면의 뒤로가기와 X는 무료 프리셋 내부 확인창을 먼저 닫고 편집 선택을 보존한다.


R003 상세 메타 조회 복구: MEMBER_DETAIL의 실제 대원·방문과 일치하는 조회에 제한시간을 적용한다. 첫 유실은 새 상관 ID로 권위 조회를 한 번 자동 복구하며, 재유실은 기록 범위 버튼을 통한 조회 재시도로 회복한다. 조회 미확정 상태에서는 개명 등 대원 변경을 허용하지 않고, 만료된 조회의 늦은 응답은 소유권에서 제거한다. 숨겨진 외형 호환 루트의 Enable 값은 상세 조회 제한시간 기준이 아니다.


R093 우편 표시와 응답 소유권: 유료 수정 첨부는 서버의 `paidCrystalAttachment` 또는 기존 FROZEN 승인 정보로 유료/무료를 표시한다. 새 전체 우편 유료 수령은 `campaignPaidCrystalGranted`를 같은 UoW로 남기며, 이 필드 없는 과거 기수령 전체 우편은 무료 표시를 유지한다. 우편함 요약과 보상 카드에 같은 등급 이름을 쓰고 카드 합산 ID도 구분한다. 개별 수령으로 운영 감사 일괄 한도를 넘는 우편도 정리할 수 있고 한도 자체는 유지한다. 조회·읽기·수령·일괄 수령의 성공/실패는 실제 발급 ID, 방문, 우편 종류와 발급 순서를 확인한 뒤에만 현재 목록과 문구를 변경한다. 동일 우편 선택은 최신 목록에 남아 있으면 보존한다.


R093 전역 우편 온라인 반영: 공유 캠페인 CAS 뒤 대상 계정은 기존 RunAccountOperation 비대기 입구에서 최신 캠페인을 읽고 우편함 변경·저장 전체를 실행한다. 다른 업무/운영 명령이 해당 계정을 보유하면 메모리를 변경하지 않고 대상 coordinator에 반영 대기 표시만 남긴다. 기존 개인 우편 폴링 또는 다음 우편 조회/읽기/수령의 이미 소유한 업무 경계에서 최신 캠페인을 먼저 반영한다. 운영자=대상 및 상호 운영 명령은 계정 잠금을 중첩 대기하지 않는다. 로그인은 기존 배타적 bootstrap 훅을 유지하며 별도 세션 소유권 체계는 추가하지 않는다.


R051 시설 요청 안전성: 정찰의 명시적 슬롯이 점유돼 있으면 다른 빈 슬롯으로 바꾸지 않고 출발 전에 거절한다. 자동 빈 슬롯 배정은 슬롯 미지정에만 적용한다. 교관 성향은 tendencyResolved 확정 뒤 다른 성향으로 변경할 수 없으며, 기존 operation 영수증 재전송과 같은 확정 성향의 무변경 응답을 유지한다. 구형 미확정 기본 성향과 최초 동률 후보 선택은 허용한다.


R051 정찰 클라이언트 복구: 방문 내 슬롯별 출발 ID를 보관해 무응답 대기 중 동일 슬롯의 새 유료 ID 발급을 막는다. 제한시간에는 권위 GetLifecycle만 조회한다. 원 슬롯이 진행/완료 상태이면 입력을 정상 상태로 복원하고, 비어 있으면 사용자 재입력도 원 출발 ID를 재사용한다. 닫기/새 방문은 기존 요청 소유권과 함께 대기를 무효화한다. GetLifecycle 응답은 별도로 진행 중인 정찰 수령 대상 ID를 소비하지 않는다.


R052 진료소 표시·무응답 복구: 열린 즉시완료 창은 타이머와 최신 snapshot에서 원 치료 job의 자연 완료 경계를 재평가한다. 등록 때 정해진 즉시 가격은 유지하며 자연 완료 후만 무료로 표시한다. 요청 유실의 제한시간은 변경 명령이 아닌 방문 소유 권위 조회를 보낸다. 원 job/등록 대상의 완료가 확인되면 Busy를 해제하고, 아직 미처리이면 사용자 확인은 원 operation ID와 원 대원/job/슬롯으로만 재시도한다. 닫기/재시작은 조회 소유권까지 무효화한다.


R093 순서 보완: 소유 응답의 수용 순서는 성공과 실패 모두에서 전진한다. 새 실패는 현재 목록을 변경하지 않지만 그보다 이전의 성공 목록이 뒤늦게 현재 오류·선택을 덮는 것은 거절한다. 이후 새 권위 조회는 정상 갱신할 수 있다.


R071 일반 상점 구매 계약: 신규 일반 구매 ID는 권위 Resources.dataVersion을 포함한 shop-v<version>:<GUID> 형식이다. 보존된 shop-purchase 영수증은 기존 ID/상품/수량 중복 응답을 먼저 반환한다. 영수증이 없으면 ID의 버전이 현재 권위 버전과 같을 때만 새 거래를 허용하고, 오래된/구형 ID는 SHOP_REQUEST_EXPIRED로 비용 전에 거절한다. 최근 64개 및 byte 정리 정책을 늘리거나 무제한 pin을 복원하지 않는다. 일반 상점과 외형 변경권 구매 호출자 모두 이 계약을 사용하며 WorldShop 영구 영수증 경로는 별도다. 영구 COSMETIC 보유는 상품 DTO accountPurchased와 purchaseAvailable에 반영하지만 월정액 연장 구매는 계속 허용한다.


R071 상점 무응답·일일 지급 표시: 일반 구매는 원 구매 ID/상품/수량을 보관한다. 제한시간에는 GetShop 권위 조회만 수행해 입력 잠금을 복구하고, 사용자 재확인도 원 구매 ID만 재전송한다. 응답 유실에 새 GUID 구매를 자동 발행하지 않으며, 미확정 주문은 화면 재진입에도 새 거래로 대체하지 않는다. 월정액 일일 지급은 SHOP_CHANGED를 통해 열린 상점의 GetShop을 새로 조회하며, 구매 중 통지는 결과 처리 뒤로 미룬다. 일반 Load snapshot을 상점 DTO로 소비하지 않는다.

숙련도 재리뷰 보완: SkillProjectionDomainLogic의 클라이언트 규칙 DTO는 schemaVersion 7이며 검증된 slot/unique 호환 ID 맵을 분리 복사한다. SameProjectedSkill은 호환 ID만 접고 고유 차수는 합치지 않는다. 전승 선택의 교체 확인·환급 안내는 SameProjectedSkillAtLevels로 후보와 기존 메타데이터의 전수 차수를 함께 비교한다. 스킬 선택과 스킬 관리의 응답 제한시간은 UI_REQUEST_TIMEOUT_SECONDS를 사용한다. 제한시간 뒤 사용자 재확인도 최초 요청 ID·작업·대상·슬롯·버전으로만 재전송하며, 자동 변경 재시도나 새 거래 ID를 발급하지 않는다. 스킬 관리 조회에도 같은 대기/재확인을 적용하고 응답의 작업명도 대조한다. 닫기/새 방문/화면 이탈은 소유권과 재확인 상태를 제거한다.

스킬 관리 snapshot 적용: AcceptSnapshot은 boolean 수용 결과를 반환한다. 대원이 사라졌거나 읽을 수 없는 snapshot은 ClearDisplayedCharacter로 이전 대원·슬롯·후보·선택·확인 상태를 제거한다. 실패한 적용 뒤 저장 완료/환급 안내는 표시하지 않는다. Reload는 요청 ID와 제한시간을 소유한 후 RPC 전에 Render하여 적용 버튼을 잠근다.

스킬 선택의 BeginOwnedRequest는 요청 소유권·PendingRemaining·PendingRetryReady를 첫 Render 전에 함께 설정한다. 화면 갱신 중 OnUpdate가 실행돼도 미설정된 0초를 요청 시간 초과로 판정하지 않으며, DispatchOwnedRequest는 실제 전송 시 동일 제한시간을 다시 설정한다.

숙련의 돌 입력 경계: RequestPayloadCodecLogic의 크기·깊이 제한은 배분 행의 객체 형식을 보장하지 않는다. PlayerInventoryComponent.MasterySpendFingerprint는 비객체 행에서 빈 문자열을 반환하고 UseMasteryItem이 MASTERY_SPEND_INVALID로 종료하여, 배분 계획 검증 이전의 필드 접근 예외와 계정 저장 차단을 막는다. 구형 완료 영수증은 fingerprint 계산 전에 무변경 성공으로 반환하며 정상 fingerprint의 저장 형식은 바꾸지 않는다. 미완료 요청의 대상·버전·배분 정책 검증은 계속 PlanStoneSpend가 담당한다. PlanStoneSpend는 SkillLoadoutPolicyLogic.SlotIndex로 정식 키와 안전한 정수 형식을 검사하고 GetMaximumSlotCount 범위를 확인하여, 과거 비표준 저장 키가 남아 있어도 신규 숙련도 소비를 MASTERY_SPEND_INVALID로 종료한다. 완료 영수증의 판정 순서·지문 형식은 바꾸지 않는다.

숙련의 돌 완료 영수증: SkillEquipmentApplicationLogic.UseMasteryItem은 완료 기록(appliedOps/itemUseBindings)이 있을 때 원래 characterId만 담은 대상 식별자로 인벤토리의 기존 영수증 검사를 호출한다. 대원 존재·은퇴·출전 잠금 검사는 새 사용에만 적용하므로 이후 상태 변경이 완료 응답을 실패로 바꾸지 않는다. 완료 재전송은 UnitOfWork를 시작하거나 저장하지 않으며, 인자가 다르면 REQUEST_CONFLICT다. UseMasteryStones는 같은 경로에 GetStoneItemId를 전달한다. RPC의 호출자 인증·요청 준비 상태·업무 직렬화는 그대로 선행한다.

일반 스킬 슬롯 키: SkillLoadoutPolicyLogic.SlotIndex는 canonical 문자열 형식(slot + 선행 0 없는 양의 정수)과 안전 정수 범위를 검사한다. CanPlaceSkill은 이후 카탈로그의 최대/해금 슬롯 수를 검사한다. 숫자 변환만으로 같은 번호가 되는 다른 문자열을 허용하지 않으므로 PlayerInventorySupportLogic.BuildApplySkillStone이 표준 투영에 없는 skillSlots/skillSlotMetadata 키를 생성하지 않는다. 빈 교체 슬롯의 자동 선택 경로는 FindFirstEligibleEmptySlot이 생성하는 표준 키를 사용한다.

고유 전승의 슬롯 종류: GrowthChoiceLogic.ResolveSkillChoice는 UniqueSkillEvolutionCatalogLogic.Get(selectedSkillId, inheritedSkillLevel)의 실제 차수를 사용하고 MIXED/ACTIVE를 액티브로 판정한다. EvaluateSlotKindRule과 CountEquippedKind 검사를 교체·환급 전에 실행한다. LookupEquippedSkill(raw, inheritedLevel)은 구형 계통 ID도 저장된 차수로 집계하며 CountEquippedKind/CountEquippedGrade가 메타데이터의 전수 차수를 전달한다. ExpeditionMaintenanceGrowthPolicyLogic은 클라이언트 전용 skillMastery 행에도 inheritedLevel을 투영한다. SkillChoiceUILogic.GetSkillKind는 후보의 inheritedSkillLevel과 장착 행의 inheritedLevel로 서버와 같은 가능 슬롯·개수를 계산한다. 이 투영 확장은 영구 저장 필드 추가가 아니다.

전승의 실제 차수: SkillDefinitionCatalogLogic.CanonicalUniqueSkillIdAtLevel은 검증된 호환 ID를 해석한 뒤 구형 계통 ID를 inheritedLevel의 stageSkillId로 비교한다. GrowthLogic.HasInheritedSkill을 후보 생성과 GrowthApplicationLogic.ResolveLevelUpMode_ValidateBooster가 공유한다. 기존 HasGeneralSkill의 두 인자 계약은 호환용으로 유지한다. GrowthChoiceLogic은 후보·각 장착 슬롯·교체 대상의 실제 차수로 중복과 숙련도 보존 여부를 판단하므로 같은 구형 ID의 다른 차수는 합치지 않는다. 저장 ID와 완료 이력은 이 비교 때문에 재작성하지 않는다.

SkillChoiceUILogic.GetEquippedSkillKind(slot)은 장착 슬롯의 inheritedLevel로 종류를 해석한다. CountProjectedEquippedKind는 후보용 GetSkillKind 대신 이 슬롯 문맥을 사용하므로 같은 구형 ID의 새 혼합 차수가 기존 패시브를 액티브로 바꾸어 집계하지 않는다.

전승 표시·전체 장착 검사: SkillChoiceUILogic.DisplaySkillName은 후보의 inheritedSkillLevel을 사용하고 SlotSkillLabel·RenderSkillConfirmPopup은 기존 슬롯의 inheritedLevel로 정확한 차수 ID를 먼저 해석한다. GetSkillDisplayName의 기존 한 인자 API는 유지한다. SkillLoadoutPolicyLogic.ValidateLoadout은 OWNED_UNIQUE와 INHERITED 고유스킬을 모두 실제 stageSkillId로 중복 검사하고, 전승은 해금·슬롯 종류·전체 액티브 상한을 적용한다. SkillEquipmentApplicationLogic.UseSkillStone의 구성 검사는 진단용으로 유지한다.

5번 슬롯 재선택의 차수 판정: CharacterDataComponent.EquipFifthSlotUniqueSkill은 기존 슬롯을 inheritedLevel로 해석해 선택한 정확한 stageSkillId와 비교한다. 같은 실제 차수면 mutated=false·masteryPreserved=true·환급 0으로 반환하고 저장 ID·출처·숙련도·버전을 바꾸지 않는다. SkillEquipmentApplicationLogic은 이 경우 변경/환급 Commit을 하지 않는다. SkillLoadoutUILogic.MasteryRefundConfirmation은 BuildCharacterSkillEntries가 이미 해석한 entry.level로 SameProjectedSkillAtLevels를 호출한다. 다른 차수 교체와 기존 Characters·Inventory 원자 저장은 유지한다.

### 역할 의존 정리 후 추가 리뷰 경계 (2026-10-01)

- 기존 35건 정리에서 옮긴 정산·리그 지원·알림 소유자와 시작 시 포트 설치를 검토했다. `ExplorationSettlementApplicationLogic`의 공개 호출은 `ExplorationSettlementServiceLogic`으로 같은 인자·반환 객체를 전달한다. 클라이언트 정책 조회의 실행 공간과 리그 상자 선택 RPC의 정수 입력 검사도 보완했다.
- `ServerApplicationCompositionLogic`의 역할 `SERVER_COMPOSITION`에는 250줄·20메서드 예산을 적용한다. 역할을 별도로 등록했다는 이유로 구조 예산을 무제한으로 면제하지 않는다.
- 시즌 분할의 파트 확인·누락 실패·Maker 대체 경로는 `ChampionsSeasonPartStorageLogic`(STORAGE)이 소유하고, `SharedEndgameStorageSupportLogic`의 기존 공개 메서드는 위임한다. 시즌·Diamond 명단·공유 스냅샷·시장 보관의 중복 배치 호출은 `SharedStorageBatchLogic`의 서버 전용 경계로 모았다. 네이티브 페이지와 성공 키 객체는 그대로 반환하며, 호출자가 페이지 처리·확인·관찰·재시도를 소유한다. 실제 IO 호출 지점은 92곳이며 기존 P0 API별 상한을 올리지 않았다.
- 행동 스킬의 명시 메타데이터와 현재 스킬 대체값을 고르는 규칙은 `CombatActionMetadataPolicyLogic`이 소유한다. 피해 계산과 고유 스킬 정책이 서로 역참조하지 않는다. `EquipmentOptimizationPolicyLogic.ApplyConfiguredProjectionBonus`는 수치 조회 없이 전달받은 BP로 계산하는 순수 유틸리티이며, 장비 투영 소유자가 규칙표를 조회한다.
- 은퇴 후보의 `reason`은 서버에서 지역화하지 않는 로케일 키다. `SkillChoiceUILogic`이 클라이언트에서 표시 문구로 해석한다. UserDataSet 파라미터는 선언 불가능한 네이티브 핸들이므로 `any`를 유지하고 정확한 허용 목록에 등록한다.
- 생성·등록·지역화·UI·보안·전투 하위 감사를 함께 확인한다. 미사용 표시 키와 클래스/메서드 크기 항목은 이번 기타 항목과 구분하며, 일부 게이트 통과를 전체 릴리스 감사 통과로 표현하지 않는다.

최종 재검사: 756개 클래스에서 역할 의존 위반 0건, 직접/소유자 전달 그래프의 순환 0건, 수치 후보 0건(기준선 0), 핫 경로 카탈로그 조회 위반 0건이다. 전체 릴리스 감사의 실패는 메서드 줄 수 183건·클래스 줄 수 86건·메서드 수 19건·미사용으로 분류된 표시 키 111건, 합계 399건으로 남았다. 이번 기타 57건에 해당하는 다른 실패는 없다. 포트·이벤트 결합을 추정하는 보조 그래프의 SCC 4개는 별도 경고이며 직접 의존 순환과 같은 판정이 아니다.

Maker 최종 빌드는 Error 0·Warning 72다. 실제 `server_main`에서 전투 6개 시나리오를 각각 두 번 실행해 전체 cue 일치·28개 계약 통과·누락 0건을 확인했고, 직전 검증의 여섯 지문과 동일했다. 공용 배치 경계와 시즌 분할 호출 경로는 각각 26개 시험 키의 쓰기·읽기·삭제 완료를 확인했다. 시험 저장소는 Maker의 분리된 글로벌 컨테이너이며 게시 환경의 장애·경합 검증으로 확대하지 않는다. 장비 최적화 8개·역할 경계 10개·Diamond 명단 14개·시장 outbox 9개 및 의존/수치 위치 회귀 14개도 통과했다. 재사용하는 실제 전투 증거는 `tools/msw/fixtures/combat_expected_fingerprints.json`과 `combat_determinism_runtime.log`에 보존한다.

### 전투 테마 표시 경계 (2026-09-29)

`HeadlessCombatLogic.AssembleBattleResult`와 수동 준비 preview가 dungeonId/themeId를 전달한다. `DungeonThemePresentationLogic`은 BeginWithCompletion에서 테마별 전투 바닥·밝은 상세 패널·입력을 받지 않는 배경 조명을 적용한다. 전투 대기와 전투 바닥은 던전별 COMBAT_BACKDROP를 쓰며 정확한 던전 행이 없으면 같은 테마 DUN_LOW 행으로 조회한다. 숲은 A_claude/02_forest.png, 협곡은 Assets/Backgrounds/combat-canyon-20261006.png(becc6a6b19f04bfd9950a498b9da2fc0)의 모서리 낭떠러지·가장자리 층상 암벽·넓은 중앙 암반 배경, 용암은 Assets/Backgrounds/combat-lava-20261006.png의 D3vBO 그룹 등록 이미지다. 중앙의 검은 화산암과 가장자리의 붉은 용암 흐름을 사용하며 전투 전용 RUID는 839b97f3e817445d8daaa51b9801ec22다. 설원은 Assets/Backgrounds/combat-snow-20261006.png(731ff485aa6b4b079296b20b803cb078)의 눈·얼음·설암 배경, 유적은 Assets/Backgrounds/combat-ruins-20261006.png(f39f5781cc044b2f9c0faa50b0f05a0c)의 석재 안뜰·무너진 성벽 배경을 D3vBO 그룹에 등록해 전투 전용으로 사용한다. 현재 5테마 모두 COMBAT_BACKDROP가 있으며 PC·모바일과 모든 등급에 같은 테마 이미지를 연결한다. 전용 전투 배경이 없는 테마는 기존 MAP_BACKDROP로 대체하며 노드 탐험 배경과 별도로 관리한다. SPAWN.boss와 MONSTER 팀 및 boss_dimensional_* ID가 일치할 때만 ManualThemeColorData의 차원 보스 색을 사용한다. dungeonId 없는 전투는 유효한 themeId, 구형 수동은 보드 소유자가 전달한 수동 런의 dungeonId 순으로 조회하며 무관한 재생에는 수동 배경을 섞지 않는다. 같은 세션의 배치 준비에서 전투를 시작하면 NODE 화면 재진입과 보드 재구성을 생략한다. ManualExplorationMapGraphRequestPresenterLogic.SupportPresentCommandResult의 REPLAY 응답은 지도 활동만 정리하고 전투 보드 해제를 생략해 이 재사용 조건을 보존한다. 정산·보상창 등 실제 이탈 응답에서는 기존 해제를 수행한다. `ResetReplayState(true)`는 이전 타이머·효과·callback만 정리하고 테마를 유지하며, 같은 던전·배경·보스의 `ActiveThemeKey`는 렌더러를 다시 쓰지 않는다. 다른 테마·새 전투 또는 Stop/세션 종료 시에는 원래 렌더러 상태를 복원한다. 전투 판정·RNG·보상·simRuleVersion은 변경하지 않는다. 코드/UI·로컬 검증 결과와 Maker 잔여 항목은 `Docs/plan/Theme_Audio_Plan_20260929.md`를 따른다.

전투 상세 UI 병합(2026-09-29): `EnemySlimeTemplate`·`RivalAvatarTemplate`에 InspectTarget을, `MonsterHPTemplate`에만 InspectionStrip을 두며 `PartyHPTemplate`의 상태 줄은 제거한다. 아군 스킬은 PartyStatusHudUI 초상화 아래 스킬 줄, 상태는 HUD 상태 줄로 표시한다(2026-10-03, PartySkills 제거). 번호별 액터는 `PlacementCombatPresenterLogic`의 런타임 복제로 자식 UI를 함께 받는다. 제거된 번호별 부모 아래에 클릭 영역을 남기지 않는다. 스택 투사체·문구는 분리된 `PlacementCombatEffectsPresenterLogic`을 사용한다. `WriteActorPosition`은 배우의 전체 RectSize·Pivot·UIScale·UIRotation과 스프라이트 LocalScale·LocalPosition을 반영해 표시 영역의 회전된 네 모서리 중 가장 높은 지점을 계산한다. 아바타 높이를 고정 비율로 줄이지 않는다. 상태 줄은 가운데 앵커·하단 피벗으로 위쪽 경계에서 4px 띄우고 슬롯 수에 맞춰 가운데 정렬한다. `StartHitNudge`는 HP·문구 참조를 함께 보관하고 `UpdateNudges`도 같은 위치 writer를 사용해 정지 중 넉백에도 아이콘·문구가 배우를 따라간다. 상세 초상화는 흰색 불투명 Simple·원본 비율로 렌더링하고, 480×740 패널에서 초상화·스탯·보유 스킬·효과 두 줄 영역을 분리한다.

몬스터 이미지 하단 정렬(2026-10-07): `Spawn`은 일반 88×74·보스 176×148 표시 영역과 하단 중앙 피벗을 사용한다. `PlacementCombatEffectsPresenterLogic.PrepareMonsterImage`는 클립 프레임 크기를 비동기로 로드·캐시하며, `FitMonsterImageFrame`은 클립 전체에 같은 픽셀 배율을 사용해 프레임별 비율을 보존한다. `PreserveSprite=None`과 프레임별 `LocalScale`로 원본 월드 피벗·오프셋 영향을 없앤다. 기존 HP 기준점(배우 위치 y−28), 이동·공격 자세·넉백 연동은 유지한다. 전투 종료·상태 변경 후 늦은 로드는 토큰으로 무효화하고 `ReleaseMotion`은 프레임 구독을 해제한다. 실제 렌더러 출력은 Maker 미검증이며 호스트 회귀는 크기·비율·간격·구독 및 지연 로딩 계약을 검사한다. **몬스터 크기 보정(2026-10-10)**: 88×74·176×148 영역에 그대로 맞추면 큰 몬스터(다크드레이크·붉은켄타우로스·마뇽·크림슨 발록·다크스톤골렘·예티와페페 등)가 슬라임과 같은 크기로 줄어든다. `MonsterArtScale`은 기존 영역 맞춤 배율을 하한으로 두고, 클립 대표 크기 √(최대 폭×최대 높이)가 58px일 때 75px로 그리는 기준에서 크기^0.85로 커지게 한다. 상한은 일반·엘리트 190×150, 보스 320×260이며, 보스는 이 결과에 `BossArtBoost`(1.4배)를 더 곱해 모든 보스를 크게 그린다(최대 약 448×364). 값은 `PlacementCombatEffectsPresenterLogic`의 `MonsterArt*`·`BossArt*` 속성이다. 작은 몬스터는 기존 크기를 유지한다. 터치·상세 선택 영역(RectSize)은 기존 88×74·176×148이다. `ACTOR:mon_red_drake`의 수동 2배 보정은 1배로 되돌렸다. 차원 보스(`boss_dimensional_forest`·`ruins`·`snow`·`lava`·`underwater`: 스우·윌·데미안·루시드 등)는 원본 프레임이 넓어 상한에 먼저 걸리므로 `CombatVisualPresetData`의 `ACTOR:<monsterId>` 보정으로 1.4배를 추가한다(보스 1.4배와 합쳐 상한 크기 기준 약 1.96배). 2026-10-11 추가 보정: 예티와페페 1.2배, 타나토스(일반·엘리트)·스톤골렘·파이렛(일반·엘리트)·피아누스(엘리트·로스터)·심연 비룡(`invader_g4_raider`)·게이트키퍼(`mon_ruins_gatekeeper_roster`) 1.4배, 엘리트 크림슨 발록(`mon_ruins_crimson_balrog_elite`) 1.6배를 같은 `ACTOR:<monsterId>` 보정으로 준다. 몬스터 기준 재생 속도는 `CombatVisualPresetData`의 `ACTOR:<monsterId>.playRate`로 편집·저장한다. `PlacementCombatEffectsPresenterLogic.MonsterClipRate`는 공통 카탈로그의 값에 모든 몬스터 공통 기준 배율 `COMBAT_MONSTER_CLIP_BASE_RATE`(0.5, 2026-10-18 플레이테스트로 전체 절반 속도)를 곱하고, 기존 전투 배속·공격 모션 배율·일시정지·히트스톱에 한 번만 합성한다. 누락값은 1이며 기존 보스·엘리트 크림슨 발록의 0.6배는 초기 데이터로 보존한다(공통 배율과 합쳐 0.3배). 몸 동작의 예외 종료 시계도 실제 기준 배율을 따라가므로 느리게 설정한 동작을 원래 시간으로 잘라내지 않는다. 기준점 정렬(2026-10-11): 원본 몬스터 프레임은 창·날개·꼬리 때문에 몸통 기준점(Sprite.Pivot)이 프레임 가운데에서 벗어난 경우가 많아(켄타우로스 +28px, 게이트키퍼 +12px, 심연 비룡 최대 +23px 등), 확대하면 HP 바와 그 아래 버프·디버프 줄이 몸통 중앙에서 어긋났다. `PrepareMonsterImage`는 프레임별 Pivot.x를 함께 캐시하고, `FitMonsterImageFrame`은 (0.5−Pivot.x)×그려진 폭만큼 `LocalPosition.x`를 옮겨 프레임마다 기준점을 배우 앵커(HP 바 x) 아래에 둔다. `ApplyMonsterImageOffset`은 FlipX에 맞춰 부호를 뒤집으며 전투 프레임 루프(`ApplyMotionPlaybackRate`)와 아트 시뮬레이터 `Layout`에서 다시 적용한다. HP·상태 줄 좌표 계산은 바꾸지 않는다. **HP 숫자 가림 수정(2026-10-15)**: Maker 실측 결과 `SpriteGUIRendererComponent.LocalScale`은 하단 피벗이 아니라 **표시 영역 중심**을 기준으로 확대한다. 그래서 영역(88×74·176×148)보다 크게 그려지는 몬스터는 (그린 높이−영역 높이)/2만큼 앵커 아래로 내려와 HP 바·숫자를 가렸다. `FitMonsterImageFrame`은 프레임마다 `monsterImageLift = max(0, (그린 높이−영역 높이)/2)`를 계산하고 `ApplyMonsterImageOffset`이 이를 `LocalPosition.y`로 적용해, 모든 몬스터 그림의 아래끝을 배우 앵커(HP 라벨 중심보다 28 위, 라벨 위끝보다 17 위)에 맞춘다. 영역보다 작은 몬스터는 내리지 않는다(올리기만 함). 적중 이펙트 기준점도 같은 양만큼 올리고, `CombatVisualPresetLogic.Head`는 중심 기준 확대로 머리 위치를 계산한다(키 큰 몬스터의 상태 아이콘·문구 위치는 그대로). 이 버그를 손으로 보정하던 `ACTOR:mon_red_drake`(y −16)·`HUD:mon_red_drake:HP`(y +20) 행은 삭제했다.

병합 검증 범위: 전투 상세·우클릭/0.5배속·고유 스킬 시간 처리·테마·대용량 replay·수동 응답·Stage3 RAM 탐험·운영 복원/권한·공지 예약 회귀를 호스트 Lua로 확인했다. UI 빌더 검사는 오류 0이며 705개 스크립트의 self 호출 해석 검사를 통과했다. Maker MCP의 refresh/play/logs 기능은 이 세션에 없어 엔진 빌드와 실제 화면 재생은 검증하지 않았다.

2026-10-01 환경 효과음 제거: 숲 새소리·바람·용암·이동 심장박동·보스 경고 5종을 AudioCueData와 재생 호출에서 삭제했다. 사운드 시연의 환경 분류 및 활동 중 8초 주기 재생을 제거했다. 탐험·위험 지역·보스·테마 배경음악은 유지한다.

2026-10-01 탐험 음악 전환: 캐릭터 선택과 MANUAL/AUTO 로딩 중에는 EXPLORATION을 유지한다. 로딩창 종료 시 현재 화면 음악을 다시 결정하며, 탐험 지도와 활동 장면은 던전의 THEME_FOREST/SNOW/LAVA/RUINS/CANYON을 사용한다. 같은 테마의 지도·활동 전환은 음악을 재시작하지 않는다. 기존 위험 노드(NODE_DANGER)·전투·결과 음악 전환은 유지한다.

### 탐험 중도 종료 시 런 결과 초기화 (2026-10-01)

진행 중 수동 탐험의 `ABANDON_RUN`·`CANCEL_RUN`과 접속 종료는 해당 런의 `resolvedCombatInjuries`·보상·경험치·진행 결과를 폐기하고 출발 전 캐릭터 부상 상태를 유지한다. Characters에는 새 부상을 적용하지 않고 런 잠금만 해제하며, 작은 ActiveRun 헤더 정리와 같은 UoW로 처리한다. 커밋 성공 뒤 RAM을 해제하고 저장 실패 때 헤더·캐릭터·RAM을 보존해 재시도할 수 있게 한다. 재생 확인 전 pendingBattle은 포기할 수 있으며, 최종 전투도 ACK 전이면 동일하다. ACK가 끝난 FINISHED_UNCLAIMED와 CLAIMED는 초기화하지 않고 정상 정산 경로를 따른다. 기존 입장 에너지 미환불 정책은 유지한다.

회귀 검증: `abandon_injury_regression.py`(포기/취소/접속 종료, 소유권·버전, 저장 실패 원복·재시도, PRACTICE, 치료 진행·보상 보존), `ephemeral_exploration_stage3_regression.py` 22건, `equipment_option_contract_regression.py` 17건, `combat_inspection_regression.py` 11건, `weapon_launch_regression.cjs` 및 `audit_phase10_data.cjs`를 확인했다. 신규 활의 수학 예산은 기존 5차 기준점을 사용하며 공개 점수 대비 최대 편차 약 3.50%다. 별도의 신규 활 전투 승률 실측은 수행하지 않았다. Maker에서 PROJECT_READY, 신규 활10종의 실제 장비 투영, 캐릭터/몬스터 툴팁 콜백의 어두운 글자와 표시 상태를 확인했다. 실제 마우스 hover 입력 검증과 콜백 검증은 구분한다.

### 전투 상태·효과와 입력 피드백의 지원 책임

`CombatStatusLogic`은 상태의 저장·소유 인스턴스·만료를 관리하고 `ApplyStatus`는 새 상태 레코드의 skillId를 전달된 effect.skillId 또는 source.resolvingSkill.id로 결정한다. `CombatSkillPrimitiveLogic.Cue/Stat/Control`은 호출 컨텍스트의 skill ID와 공통 상태/재생 계약을 사용한다. 몬스터 V2 패시브 실행은 `MonsterSkillV2PassiveLogic`, 고유 스킬의 상태 연결·행동·시간 진행은 각각 `UniqueSkillStatusAdapterLogic`·`UniqueSkillActionEffectLogic`·`UniqueSkillTimelineEffectLogic`이 소유한다. UI 입력 피드백의 연결·해제는 `UIAudioFeedbackLogic`과 `UIInteractionFeedbackLogic`의 기존 수명 경계를 따른다. 손상된 이전 문구의 실측·완료 주장은 복구 근거가 없어 재사용하지 않는다.


### 감사 수정에 따른 책임 경계

`CombatTimingPolicyLogic`은 마나 처리와 전투 상세 투영이 함께 쓰는 초→tick 변환을 소유한다. `CombatInspectionProjectionLogic.Publish`는 변경된 `INSPECTION` cue 목록만 반환하고 `HeadlessCombatResultLogic`이 기존 cue 예산으로 기록한다. 스택 발동도 Result의 `EmitInspectionProc`를 경유하므로 투영이 전투 결과 기록자를 역호출하지 않는다. 보드가 전투 상세·테마 presenter에 명시적 조회/표시 콜백을 연결하고, 스킬 시연은 피드백 로직에 자신의 루트 Entity를 제공한다. 재생되지 않는 전투(2026-10-13): `AutoExplorationCombatLogic.ResolveAutoMonsterBattle`은 다시보기가 저장되지 않는 부대(`ShouldCaptureAutoBattleReplay`가 거짓)의 전투에 `encounter.skipInspection=true`를 넘기고, `HeadlessCombatLogic`의 두 틱 루프는 이를 `EvaluateWinner(..., skipInspection)`으로 전달해 틱별 `Publish`를 건너뛴다. 투영은 결과에 쓰이지 않으므로 승패·HP·보상과 저장되는 다시보기는 같다. encounter는 전투마다 새로 만들고 저장하지 않으며, 공유 보스·수동 전투는 기존대로 게시한다. `Signature`는 같은 문자열을 비교 함수 없이 만든다(문자열 키 기본 정렬, 9개 이하 연속 목록은 정렬 생략). 공유 보스 체크포인트의 유닛이 이 문자열을 저장하므로 형식은 바꾸지 않는다. Maker 시작 검사가 SAFE 6.7초·BOSS 10초 초과(`FatalError: Aborted by timeout(10sec)`)에서 1.7초·3.3초로 줄었다.

`BGMStateLogic`은 현재 화면·로딩 모드·장면 음악의 투영을 보유한다. 화면 라우터와 로딩/오디오 소유자가 이 값을 전달하며 BGM·AudioCue는 상위 UI를 다시 조회하지 않는다. `OnboardingPresentationGateLogic`은 첫 진입 카드·도움말·튜토리얼·소개 대화의 소유자가 전달한 표시 상태를 읽어 가림 여부를 판단한다. `HelpOverlayLogic`은 `Help/UI`, `RuleCodexCatalogLogic`은 `Help/Catalog`에 둔다.

`GlobalMailCampaignStateStorageLogic`은 캠페인 레지스트리 읽기·검증·이력 분할 계산·원문 보관/CAS를 담당한다. 등록/회수 업무 판단과 배송은 기존 Application에 남긴다. `ExplorationEquipmentReservationDomainLogic`은 엔진 Entity.Id로 원래 수동/자동 RAM 실행 테이블을 참조해 장비 예약을 조회한다. 각 컴포넌트가 hydrate/테이블 생성 때 연결하고 종료 때 해제하며 별도 게임 상태 복사본·계정 lease·세션 소유권을 만들지 않는다.

수치 감사의 코드 유지 항목은 기존 J1~J5 기준에 따라 파일·메서드·원문·숫자 발생 위치별로 등록한다. UI 배치·표시 단위·Maker 전용 시연값·저장 형식 및 입력 안전 한계는 각각 사용처를 검토하며 파일 전체 면제나 감사 기준값 변경을 적용하지 않는다. 변경되어 사라진 예외 원문은 제거한다. 계정 초기화의 실제 운영 시간·입력 길이는 `OperationsPolicyData.OPS_RESET_*`와 `OPS_UI_RESET_TIMEOUT_SECONDS`에서 읽는다.

초기화 영향 확인은 `OperatorAccountReadAdapterLogic.ReadResetDomainKeys`를 사용한다. 읽기 허용 범위는 `OperatorAccountFieldCatalogLogic.ResetReadDomains`의13개 도메인으로 정의하며, `OperatorAccountResetScopeLogic.DomainKeys`는 선택한 초기화 영역의 도메인 키를 계산한다. 읽기와 변경 책임을 분리한 채 대원 목록의 Squads와 기록·업적의 RunHistory/QuestProgress/AchievementProgress/GameplayFactOutbox도 검사한다. 일반 `ReadDomains/ReadDomainKeys`의 기존8개 읽기 범위는 유지한다. 두 경로는 `ReadAllowedDomainKeys`의 허용 목록 검사 후 기존 `SharedStorageLogic.ReadAccountInspectionKeys`를 통해 레거시 개별 키·현재 번들/코덱을 읽으며 계정을 hydrate·마이그레이션·저장하지 않는다. `GameRequestBridgeOperatorLogic.PreviewAccountReset`은 읽기 전용 검토 예외에 같은 clientActionId의 `RESET_PREVIEW_FAILED`를 반환한다. 실제 초기화/백업/UoW/영수증 및 공유 정리의 저장 경계는 변경하지 않는다.

검증 상태: 역할 의존·상호 의존·직접 호출 SCC·미등록 클래스·마스터 해시·RUID 직접 기입은 0건이며, 수치 후보도 기존 기준 0을 유지한다. 로컬라이즈·UI QA·보안 감사와 관련 호스트 회귀를 확인했다. 클래스/메서드 크기 감사는 이번 사용자 범위에서 제외한다. 사용자 요청에 따라 Maker 사용을 중단했으므로 전투 6개 시나리오의 새 런타임 지문은 아직 갱신하지 않았다. `combat_regression.cjs`의 남은 실패는 `RUNTIME_LOG_STALE:EXPECTED_METADATA`와 `RUNTIME_LOG_STALE:CURRENT_METADATA`이며 소스 핀은 현재 코드와 일치한다. 이후 Maker 검증을 다시 허용할 때 실제 `CombatDeterminismFixtureLogic.RunDiagnostics`의 6개 반복 일치·계약·SUMMARY 로그를 확인한 뒤에만 기존 기대 지문과 런타임 근거를 갱신한다.

Maker 없이 전투 코드를 검증할 때는 `node tools/msw/combat_regression.cjs --backend host`를 사용한다. `combat_fixture_host_runner.py`가 현재 mLua·CSV로 같은 진단 fixture의 6개 전투를 각각 두 번 실행하고 전체 cue 일치·28개 계약·지문을 검증한다. 기대값은 `combat_expected_host_fingerprints.json`에 두고, 실행 기록에 `backend=host-lua54`를 명시한다. 2026-10-03에는 표시 cue 개수만 바뀌었고 당시 Maker 기준의 승자·종료 tick·RNG·피해·회복·사망 필드는 같았다. 2026-10-07에는 현행 56셀 배치에 맞춰 fixture 입력을 고쳤다. 명시 행동 쌍은 합법 hex cell/range를 쓰며 ZERO_HP_ENTRY는 사거리 3의 최소 HP 대원과 분리된 지원 배치, 테스트 공격력 50을 사용해 행동·피해 뒤 실제 26틱 사망 1회와 사망 후 무행동을 검증한다. 나머지 5개 시나리오 지문은 이번 fixture 입력 수정 전후 동일하고 모든 28개 계약 및 두 반복 전체 cue가 일치한다. 현행 호스트 source pin/기대 지문을 검증된 결과로 갱신하며 Maker 기대값/로그와 제품 밸런스·취득 게이트·저장 형식은 유지한다. 호스트 실행은 MSW 타입 검사·ExecSpace·화면·네이티브 실행 검증을 대신하지 않는다.

통합 코드 감사는 `node tools/msw/audit_release.cjs --code-only`이며 기존 감사 기준을 그대로 적용하고 전투 게이트만 위 호스트 경로로 실행한다. 결과의 `verification.profile=code-only`와 `combatBackend=host-lua54`로 구분한다. 기본 `audit_release.cjs`는 기존 Maker 증거를 계속 요구하며, 호스트 로그를 Maker 로그로 제출하면 `RUNTIME_EXECUTION_BACKEND_MISMATCH`로 거부한다. 기존 Maker 지문·로그의 해시는 호스트 통과만으로 변경하지 않는다.

### 스카우트 지역 정책 경계

PaidRandomPolicyLogic은 서버 PolicyService 비동기 조회 결과를 플레이어 엔티티별로 캐시한다. `ArePaidRandomItemsRestricted == true` 응답만 유료 확률 소모품을 제한하며 false·nil·예외·조회 중에는 지역 제한을 적용하지 않는다. 지역을 자체 판별하지 않는다. 실패/무응답은 30초 이후 다음 조회 요청에서 재시도하며 퇴장/월드 종료 시 캐시를 제거한다. 저장소·접속 소유권을 만들지 않는다. 새 요청/엔티티 이후의 늦은 콜백은 무시한다. CommerceShopPresentationLogic의 Changed 포트가 대상 클라이언트의 기존 조회 경로를 갱신한다.

상점 명령은 서버가 계산한 차단 코드를 도메인에 전달하며 완료 영수증 재전송은 새 구매보다 먼저 판정한다. ScoutTicketPolicyLogic은 무료권 우선 비용을 만들고 PendingJobSupportLogic은 실제 costSnapshot을 기존 UoW 안에서 차감·저장한다. 취소도 같은 비용 스냅샷으로 환불한다. 자연 수령/즉시완료 양쪽에서 유료 작업을 다시 검사한다. 기존 출처 미확인 권·작업은 무료로 변환하지 않는다.

PaidRandomConsumablePolicyLogic은 소모품 여섯 쌍의 ID·잔액·무료 우선 비용 계산을 담당하는 무상태 UTIL이다. RequiresPaidRandomPolicy는 스카우트권·정제석·혼돈 주문서·전승 보조제 네 품목에만 true를 반환한다. PendingJobSupportLogic의 스카우트 시작, PlayerInventoryComponent의 정제/혼돈 각인 진입점, GrowthApplicationLogic의 전승 보조제 사전 검사가 서버 정책과 실제 차감 ID를 결합한다. 스카우트/승급 가속권은 두 잔액과 무료 우선 소비를 보존하지만 자체 정책 제한은 적용하지 않는다. CharacterMetaApplicationLogic의 스카우트 가속/수령은 원래 스카우트 작업의 출처를 검사해 true 유저의 유료 뽑기 우회를 막는다. 혼돈 후보의 costSnapshot, 스카우트 instantCostSnapshot, 전승 결과의 inheritanceBoosterCosts는 실제 사용 종류를 보존한다. 결정/유료 상품은 기존 ID, 플레이 보상은 `_free` ID를 명시하며 공용 지급 함수가 출처를 추정해 변환하지 않는다. MonetizationCatalogLogic은 무료 ID를 유료 상품·entitlement에 연결하는 설정을 거절한다. UI는 같은 품목의 합계 카드와 보유 수량을 표시하며 true 확인 유저에게만 무료/유료를 분리하고, 정책 응답이 도착하면 기존 캐시 조회 경로로 갱신한다.

확률 소모품 출처 분리의 이전 검증(2026-10-04, true 전용 제한으로 정정하기 전): Maker Refresh 후 Build Error 0(Warning 72), 런타임 STARTUP_CONTENT_OK를 확인했다. 당시 fixture는 여섯 쌍의 차감/구매 분류와 계정 payload 불변을 검사했다. 실제 출시 지역 API 응답은 Maker에서 검증할 수 없어 통제된 정책 캐시를 사용했다. 이후 사용자가 요청한 true 전용 제한·가속권 제외 및 팝업/툴팁 변경은 호스트 코드 회귀로 검증하며 이전 Maker 결과가 최신 동작의 검증을 의미하지 않는다. 최종 통합에서는 활성 언어의 빈 번역104셀과 로케일 정렬 오류6곳을 수정했다. 최신 전체 데이터 감사·콘텐츠 생성 검사는 관리 LocaleDataSet wrapper8개의 CoreVersion 불일치가 남으며, 독립 localization 감사에는 PortStatusBadge STATIC 키 불일치도 남는다. 이 게이트는 Maker 없이 우회하지 않는다.

운영 메뉴의 GetOperatorCommands(version2)는 감사만 실패해도 현재 권한·기능을 독립 재검증하여 성공할 수 있다. admin.auditState=UNAVAILABLE, admin.auditErrorCode=AUDIT_UNAVAILABLE이고 audit는 생략한다. FRESH는 실제 성공한 이력(정상 빈 배열 포함)만 뜻한다. 이전 이력/기록 시각은 동일 계정·검증된 역할/후보 권한 범위에서만 별도 실패 경고와 함께 표시하며 권한 확인 실패로 이력을 새로 승인하지 않는다. 전역 감사의 부분 결과 거절과 변경 시도/결과 감사 보호는 유지한다.

운영자 본인 역할·조회 상태: OperatorRosterStorageLogic.Resolve/ResolveDocument와 OperatorAuthorizationLogic.ResolveCapability는 실제 권한 거절과 명부 조회 실패를 구분한다. 부트스트랩 확인이 방금 읽은 정상 문서는 같은 권한 검사에서 재사용하고 요청 간 권한 캐시는 두지 않는다. GetAuthorizedCandidates는 명령별 중복 읽기 없이 검증된 capability로 목록을 만들고 읽기 이후 권한을 재검사한다. ownRole에는 요청자 역할만 담으며 미확인 응답은 이미 검증했던 메뉴 가시성만 유지한다. 실제 권한 회수·기능 중단에는 메뉴를 숨기고 모든 서버 실행은 계속 최신 권한을 검사한다.

확률 소모품 안내 경계: RandomConsumablePresentationLogic.CanExplainRestriction/NotifyBlocked는 클라이언트 표시만 담당한다. true 유저에게 정책상 불가한 유료 재고만 남으면 버튼을 설명용으로 유지하고, 실제 클릭 핸들러는 NoticePopupLogic.Show 후 RPC 전에 반환한다. 상점 카드도 정책 차단 상품이면 확인창 대신 안내한다. 서버의 차감·추첨 검사는 그대로 유지한다. 회귀 random_policy_notice_regression.py는 네 확률 소모품 행동과 상점 차단 팝업, 미확인/무료/허용 상태의 무알림, 시간 단축권 제외 및 TRUE 전용 툴팁을 확인한다. 변경은 사용자 요청에 따라 코드 검증까지 진행하며 최신 Maker 빌드·실제 팝업 가시성은 검증하지 않았다.

확률 소모품 표시 정책: RandomConsumablePresentationLogic.IsRestricted는 READY+paidAllowed=false일 때만 true다. CountsText는 이 경우 무료/유료를 나누고 그 외 상태에는 총 보유량을 반환한다. DimensionCrystalTooltipPresenterLogic은 ScoutWallet과 ScoutRestricted를 별도로 유지하여 스카우트 두 칩만 true 확인 사용자에게 노출하고 기존 차원결정 hover를 제한하지 않는다. 서버 구매/사용과 표시가 같은 API true 전용 기준을 따른다. 정책 응답 알림은 새 Load 요청 전에 기존 스냅샷·화면 진입 캐시를 무효화한다. 열려 있는 정비 화면도 POLICY_CHANGED를 구독해 maintenanceNeedsReload를 설정하고 편집·변경 요청이 끝나면 화면이 소유한 Load ID로 다시 조회한다. 공용 random-policy Load 응답은 정비 화면의 요청 ID와 다르므로 직접 표시 갱신에 사용하지 않는다.

계정 초기화 사전 백업: OperatorAccountResetPreparationLogic은 대상 인스턴스의 PlayerSaveCoordinatorComponent.RunAccountOperation 안에서 조작 차단·dirty flush·수집기 ACK·preDisconnectBackup 조건부 저장·진행 통지·Execute의 UoW/영수증 저장을 수행한다. GameRequestBridgeSupportLogic은 자기 계정 초기화에서 targetOwned 경계만 사용한다. 계정 적용이 확인된 뒤 accountResetDisconnectPending/RequestReady=false로 후속 업무를 막고, 작업 경계 해제와 MSW KickUser 사이에는 yield가 없다. UserLeaveEvent는 완료된 초기화가 스스로 닫은 로그인 준비를 기다리지 않고 정상 퇴장 저장을 마친다. 로그인 중 대기 작업도 초기화·종료가 끝나기 전 후속 로그인 훅/게임 요청을 열지 않는다. TargetProfileCode+OperationId 힌트는 로컬 UserId 조회 실패와 무관하게 전체 인스턴스로 보내며, 수신 서버의 로컬 엔티티·저장된 작업·현재 권한이 실행 권위다. OPERATOR_RESET_PROGRESS는 표시용이다.

OperatorAccountResetPreparationLogic 리뷰 보완: RequireStoredActor는 서버 작성 작업의 운영자 신원을 OperatorRosterStorageLogic.Resolve에 넘겨 현재 ACCOUNT_RESET 권한을 확인한다. 원격 대상에서 로컬 actor entity를 요구하는 RequireReset 경로를 재사용하지 않는다. Start의 entered 검사와 호출별 메모리 preparation 참조는 거절된 대기 요청이 타 작업의 상태를 해제하는 것을 막는 업무 직렬화 보조이며 세션 소유권/lease가 아니다. StopFailedPreparation은 업무 경계 안에서만 실행한다. ResumeOffline은 실패 작업을 CAS로 재개하고 OPERATOR_PLAYER_ACTION 힌트에 OperationId를 지정한다.

던전 선택 배경은 BackgroundClip 마스크(936×600, 중심 -238·0) 안에만 표시한다. Content 전체 이미지를 바꾸지 않으며 우측 DungeonInfo·상단 제목·하단 Footer는 마스크 밖에 둔다. 새 배경은 SetSiblingIndex(1)로 선택 버튼보다 뒤에 배치하고 화면 이탈 시 클립을 숨긴다.


### 스카우트 실행 확인 경계 (2026-10-04)

`FacilityManagementUILogic.BindScoutRuntimeUI`의 시작·가속 버튼은 `OpenScoutSlotAction`·`OpenScoutSlotInstant`로 확인창을 연다. `FacilityClinicUILogic`은 기존 `FacilityDialog`의 닫기·ESC 소유권과 새 `ScoutPanel`을 사용하며 context의 `CanConfirmScoutAction`·`ConfirmScoutAction` 포트만 호출한다. 예를 누를 때 현재 SCOUT 방문, 슬롯 해금·점유, 가속 대상 jobId·RUNNING·완료 시각, 요청 대기와 사용 가능한 권을 재검사한 뒤 기존 `StartJob`·`HandleScoutSlotInstant` 요청 경로로 넘긴다. 팝업 열기와 취소는 비용 요청을 보내지 않는다. 무료 우선 차감·유료 작업 지역 제한·자연 완료·환불과 영수증 저장은 기존 서버 도메인이 계속 소유한다. 치료 즉시완료 확인(2026-10-11)은 같은 `FacilityDialog` 소유권 아래 형제 S 팝업 `CostConfirmPanel`을 쓴다. `FacilityClinicUILogic.RenderInstantQuote`(UI)가 기존 견적·부족 판정으로 모델을 만들고 PRESENTATION 역할 `CostConfirmPopupPresenterLogic.Render`가 엔티티만 칠한다(UI 역할을 호출하지 않는다). [예]는 기존 `Confirm`→`RequestInstantCompleteClinicJob`, X·[아니오]는 `CloseDialog`이며, 요청 실패 문구는 `ShowDialogMessage`가 열린 팝업(S 질문 줄 또는 M 요약 줄)에 쓴다.

스카우트 확인창 비용 아이콘은 흰색·불투명 Simple 이미지로 표시하고 예/아니요는 primary-safe·secondary-safe 스킨을 사용한다. 던전 선택 안내는 콘텐츠 상단 밖 54px에서 시작한다. 몬스터 드롭 툴팁은 520×570으로 축소하여 마우스 위치와 24px 겹치도록 배치하고 부모 영역 안에 제한한다. 몬스터 클릭으로 드롭 창을 열고 닫기 버튼이나 던전 선택 변경으로 닫는다. PC·모바일 모두 클릭한 드롭 창은 마우스 이탈로 닫지 않는다. 내부 스킬·아이템 설명은 hover로 열며 설명 카드 바깥으로 나간 뒤 0.2초 후 닫는다. 드롭 행 높이는56px·간격4px·아이콘40px이며 재활용 행의 현재 아이템으로 설명 툴팁을 표시한다.

MonsterInfoTooltipPresenterLogic은 본문 실측 크기와 화면·부모 콘텐츠 범위로 정보 카드 위치를 결정하고 부족한 아래 공간에서는 위로 전환한다. ExpeditionDispatchRosterViewSupportLogic은 대상 키별 중복 hover 갱신을 생략하며 닫기 지연 콜백에서 두 카드의 포인터 포함 여부를 확인한다. 스킬석 설명에는 짧은 소개·스킬 이름·색상 등급·효과를 표시하고 전환/환급 안내(ui.skillstone.use_notice)는 WarehouseItemDialogLogic과 SkillLoadoutUILogic의 사용 확인 단계에 표시한다.

MonsterInfoTooltipPresenterLogic.BaseSkillDescription은 서버 탐험 선택 응답의 monsterSkillMasteryPreviews를 사용하여 숙련도 Lv.10 기준을 표시한다. MonsterSkillCatalogLogic.GetMasteryReferenceDescriptions는 실제 전투 공용 스케일러와 쿨다운 틱 반올림으로 계산한 설명을 정적으로 캐시한다. 성장하지 않는 수치·범위·타수는 유지하고 7종의 타격당 설명은 총 계수를 타수로 나눈다. 구형 DTO에는 원본 Lv.1 기준을 명시해 잘못된 Lv.10 표기를 피한다. 던전 미리보기 보유 스킬의 실제 TouchArea에도 hover를 연결하며 동일 슬롯의 이벤트는 하나의 표시 대상 키로 취급한다. 아이템 소개 로케일은 용도 중심으로 유지한다. WarehouseItemDialogLogic의 각성석 확인 안내는 선택 아이템의 awakeningRules.potentialMin/potentialCap을 사용한다. SkillEconomyCatalogLogic.IsAwakeningPotentialInRange의 동일한 포함 하한/미만 상한 판정을 서버 소모와 클라이언트 자동 선택·슬롯 활성화가 공유한다. 영웅 <80·전설 80~89·궁극 90~99만 허용하며 기존 아이템 ID·보유량·영수증은 유지한다. GrowthPolicyRulesLogic.BuildAwakeningWeightsWithRules가 상한 없는 성장 기대값을 계산하고 실제 25인 스탯만 제외한다. GrowthLogic.RollAwakeningStat는 현재 장비/회복형 성장방침과 PendingJobs의 장착 교관으로 서버에서 한 축을 추첨한다. PlayerInventoryComponent.UseAwakeningStone은 스탯·어빌·잠재력 +1을 돌 소모/영수증과 함께 적용하고 기존 Inventory/Characters UoW로 저장한다. SkillProjectionDomainLogic.AttachAwakeningResult는 새 저장 성공 응답에만 연출 DTO를 붙인다. 정비 요청 소유권을 통과한 응답은 OPEN_LEVEL_UP_SUMMARY를 거쳐 CharacterGrowthPresentationLogic의 기존 육각형 보간을 재사용하며 AWAKENING 반환 모드는 성장 큐를 진행하지 않고 정비로 돌아간다. MagicEngravingUILogic.RenderRefineCost는 서버 skillRules 가격을 메소 아이콘 옆에 표시하고 보호 토글 후에도 갱신한다. UI 재생성 원본과 소모품 배치 패치는 engraving_refine_cost.cjs를 공유한다.


2026-10-04 호버 효과음 제거: `AudioCueData.UI_HOVER.enabled=false`로 버튼·슬라이더·터치 영역의 마우스 올림과 같은 cue를 쓰던 휠 피드백 소리를 비활성화한다. UITouchEnter/Exit 구독은 툴팁·포인터 상태 추적에 계속 사용하고 클릭·드래그·확정 효과음은 유지한다. 사운드 시연 목록도 기존 enabled 필터로 이 항목을 제외한다.

탐험하기 우측 보스·몬스터 그림은 ImageType.Simple와 PreserveSpriteType.AspectOnly로 원본 비율을 유지한다. Boss 180×112·Monster 84×52 표시 칸과 탐색 버튼 영역은 유지한다. 선택 안내 Guide는 y=54로 기존보다 12 UI 픽셀 내려 배경 위의 빈 띠 안에 놓는다. 비교용 스킬·스킬석의 쿨다운은 숙련도 Lv.10 계산값을 한 소수 자리까지 표시하는 ui.monster_info.cooldown을 사용하여 쿨타임 : 18.4s 형식으로 표시한다. 기존 본문 안의 재사용 시간 문장은 제거하고 효과 지속 시간은 유지한다.

## 시간가속기 통합 (2026-10-04)

시간가속기는 승급·스카우트 즉시완료권을 통합한 품목이다. 저장 ID는 기존 `promotion_speed_ticket`·`promotion_speed_ticket_free`를 유지한다. Resources 로드 마이그레이션은 구 `scout_instant_ticket`·`scout_instant_ticket_free`를 출처별로 1:1 합산하고 구 잔액을 0으로 만든다. 음수·소수·범위 초과 합산은 변경 전에 거절하며 재로드 시 중복 지급하지 않는다. 구 우편·지급 ID는 StorageId로 같은 출처의 시간가속기에 연결한다. 기존 영수증과 저장·복구 경계는 유지한다. 스카우트 DTO·칩·확인 팝업·승급 비용은 공용 재고에서 사용 1회당 1개를 소모한다. 아이콘은 기존 승급권 `77f6bf5cb7824eca90e471183794947c`다. 차원결정 2개 또는 원정대 토큰 2,000개에 시간가속기 1개를 판매하며, 토큰 스카우트권 1,000개·외형 변경권 결정 10개/토큰 5,000개·정원 확장 결정 5개가 현행 가격이다.


리그 편성 선택 갱신: LeagueEntryUILogic.RenderSelection은 RefreshCandidateSelections로 현재 선택 캐시와 바뀐 표시 셀만 갱신한다. 일반 던전 편성의 RefreshMemberSelectionState(false)처럼 공용 MemberSelectionPanelPresenterLogic.RefreshMemberCard를 쓰고, 클릭 시 재활용 그리드 SetTotalCount와 아바타 재적용을 하지 않는다. 전체 카드 재등록은 서버 데이터 적용과 언어 변경에 한정하며 장비 복귀 스냅샷에서는 새 데이터를 적용한다.

리그 입장·프리셋의 요청 수명은 `LeagueEntryRequestRecoveryLogic`이 화면 방문과 분리해 소유한다. SDK의 2초 비차단·10초 표시 해제 이후에도 원 요청 ID와 편성을 보존하며 start/save를 재전송하지 않는다. `GetEntryOptions`는 명시 진입 때 기존 시즌 준비를 수행하고, 자동 재조회는 `LeagueEntryObservationLogic`의 loaded-state 투영만 사용한다. 이 경로는 시즌 생성·보상 정산·공개 게시·DB 호출을 하지 않는다. 시작 요청은 전체 metadata 또는 정확한 MANUAL_RUNTIME/DIAMOND_REGISTRATION business proof 뒤 같은 원 ID를 조회한다. 수동 입장은 동일 세션 context와 현재 RAM run을 요구하고, 완료된 다이아 marker는 던전을 재개하지 않는 registrationOnly 결과만 반환한다. 프리셋은 `DISPATCH_PRESET_SAVE`의 정확한 계정 저장 proof도 허용한다. 늦은 확인은 다른 방문으로 이동하지 않고 재접속 시 기존 던전 종료·미시작 입장 환불 규칙을 유지한다. 공개 body absent가 남는 다이아 장애의 전체 자동 완료와 Maker 응답 시간은 아직 미검증이다.

`LeagueEntryRequestRecoveryLogic.DeliverEntry`는 확정된 같은 입장의 전달만 담당한다. 원 정상 응답과 이미 예산에 포함된 확정 조회 응답에서 각각 한 번만 전달하며 mutation을 다시 보내지 않는다. `EnterStartedMatch`는 결과를 boolean으로 반환하고, Navigate 예외에서는 같은 방문·LEAGUE_ENTRY 화면인 경우에만 기존 화면을 복원한다. 예산을 소진한 전달 오류는 원 intent를 보존한 비차단 상태로 남고 명시적 이탈은 늦은 재진입을 막는다. 프리셋의 대원3명·버전은 표시 callback 이전에 동결한다.

공용 대원 선택 패널(2026-10-11): 탐험하기 대원 선택 단계와 리그 출전 편성은 같은 패널 코드를 쓴다. MemberSelectionPanelPresenterLogic(PRESENTATION, ClientOnly)이 프리셋 도구줄(ApplyPresetToolbar)·소대 분석(BuildSquadAnalysis/ApplySquadAnalysis)·대원 카드(ApplyMemberCell/RefreshMemberCard)를 칠하고, 선택 규칙은 ExpeditionDispatchSelectionPolicyLogic(RecommendMemberIds·ResolvePresetMembers·FormatSelectionText·BuildMemberCardEntry·BlockedCodeLabel)이 순수 함수로 소유한다. 각 화면 UI 로직(ExpeditionDispatchRosterViewSupportLogic/ExpeditionDispatchUILogic, LeagueEntryUILogic)은 상태·요청·응답 상관(clientActionId·방문 번호)만 갖는다. 리그는 프리셋을 별도 저장하지 않고 squads.dispatchPresets를 LeagueProjectionSupportLogic.BuildDispatchPresetView 읽기 전용 사본으로 받아 기존 SaveDispatchPreset 요청으로 저장한다. 리그보상 카드는 LeagueRewardTablePresenterLogic(PRESENTATION)이 GetEntryOptions의 view.rewardTable(LeagueRewardChestDomainLogic.BuildOddsView + LeagueSeasonRewardDomainLogic.BuildTableView, 읽기 전용)을 그린다. 5열 맞춤은 UISafeContentLayoutLogic.FitMemberGrid가 셸 포트 dispatchMemberRecycler·leagueMemberRecycler를 차례로 맞춘다.

### 날개 판매·조우 협력 출시 보류 (2026-10-06)

`CASH_WING_AURORA`는 기존 `ShopProductData.enabled` 필터를 사용해 카탈로그 목록·서버 구매 조회에서 제외한다. `MonetizationCatalogLogic.ShopCosmeticProducts`·`GetShopCosmeticProducts`는 판매 보류 행도 검증·보관하고 `CharacterMetaApplicationLogic.BuildSnapshotWingCosmetics`가 이를 읽어 보유 날개 선택지를 유지한다. 보유 꾸미기·리소스·지급 ID는 유지한다. 수동 조우의 두 표시 경로는 `ManualExplorationUILogic.SetEncounterChoiceButtonsVisible`를 공유하고 `LaunchFeatureGateLogic.IsMakerOnlyVisible`로 협력만 메이커에 노출한다. `ChooseSquadEncounter`는 출시 협력 호출을 창 상태 변경 전에 종료하며 기존 전투·후퇴·서버/AI 동맹 규칙은 유지한다. 협력 가능 판정은 `RivalEncounterPolicyLogic.CanCooperateWithParty` 한 곳이 소유한다(만료 쌍 거절 + 동맹 최대 2팀). 조우 준비가 그 결과를 `pendingEncounter.cooperationAvailable`로 고정하고, 투영·`SetEncounterChoiceButtonsVisible`의 세 번째 인자가 버튼을 숨긴다. 자동탐험의 플레이어 소대 협력 차단은 `IsAiCooperationOpen`이 AI 후보(`SupportSelectEncounterActionFromScores`)와 목록 판정(`ClassifyPartyListKind`) 두 입구에서 막는다(2026-10-17).

탐험 표시 보완: 테마 육각 노드는 투명한 사각 여백 대신 육각형 분리축으로 발자국과 충돌 검사합니다. 채광 배경 Forest는 정적 displayOrder=0 및 PrepareActivityLandscape의 sibling index=1로 광석·대원 뒤에 유지합니다. 활동 외형 적용 콜백은 같은 활동이 아직 활성일 때 현재 걷기/작업 모션을 복원합니다. 조우 후 상대가 실제 도망에 성공하면 명령 응답의 rivalRetreated만 SupportBuildManualCommandResult로 전달하고 SupportPresentRivalRetreatNotice가 “적이 도망쳤습니다!”를 1회 팝업으로 표시합니다. 도착 노드의 후속 활동·후퇴 목적지 공개 범위는 유지하며 알림 플래그를 Run에 저장하지 않습니다.

운영 공지 게시 저장 계약: `SharedStorageLogic.InitializeLiveOpsDocument`는 예약 공지/이벤트 일정 문서만 최초 생성하며 신선한 readback으로 ACK 유실을 확인한다. 크레딧 거절과 문서 부재가 모두 확인된 현재 요청만 해당 초기화 선출 값을 해제한다. 불명확한 과거 실패를 자동 해제하지 않는다. `LiveOpsOverrideSupportLogic.Load`는 stale 상태를 유지하고 쓰기에서 차단한다. `LiveOpsRuntimeCatalogSupportLogic.MutateOverride`는 저장 ACK와 이후 목록/인스턴스 갱신을 구분하며 갱신 실패에도 저장 성공·revision을 보존하고 재갱신을 예약한다. `schemaVersion`은 공지 ID로 사용할 수 없다. 저장 완료·갱신 지연 결과는 운영자 화면에서 별도 다국어 안내로 표시한다.

스킬 선택 호버: `SkillChoiceUILogic.BindLearningSkillTooltips`는 새 스킬, 장착 슬롯 버튼 5개, 습득 여부 단계의 슬롯 아이콘 줄(`SkillIconRow/Box1~5`, 호버 전용) 아이콘에 호버를 연결하고, `ShowLearningSkillTooltip`이 `MonsterInfoTooltipPresenterLogic.ShowSkillEntry`의 공용 카드·효과·쿨타임·화면 경계 보정을 사용한다. 고유 스킬은 신규 전승 차수와 기존 슬롯의 inheritedLevel을 각각 해석한다. 아이콘의 UITouchReceiveComponent는 부모 슬롯 ButtonComponent가 비활성인 초기 질문에서도 설명을 제공하며, 별도 아이콘 클릭은 같은 화면의 활성 장착 버튼과 같은 Submit 경로만 사용한다. 현재 소유 아이콘의 이탈만 툴팁을 숨기고, 렌더·확인창·닫기·ResetSession에서 정리한다. 연결은 OnEndPlay에서 전량 해제한다.

### 몬스터 노드 진입 기습 (2026-10-07)

`ManualExplorationNodeDomainLogic.SupportHandleNode`의 수동 플레이어 진입 선택 분기에서만 시드·노드·소대·turn·commandIndex로 결정론적 20% 판정을 수행한다. 기존 `deferredNodeReason=NODE_FUNCTION_CHOICE`를 유지하고 선택적 `party.nodeFunctionAmbush=true`로 강제 확인을 표시한다. `PlayerRunStateClientProjectionSupportLogic.ProjectClientPlayerParty`는 현재 노드의 유효한 선택에 한해 이 값을 전달하고 MapViewPolicy·NodeFunctionChoicePresenter가 확인창으로 투영한다. CommandDomain의 사전 검사는 SKIP과 다른 명령 우회를 거절하고 USE는 기존 사냥 경로를 사용한다. 저장 키·버전·영구 ID 변경이나 데이터 초기화는 없으며, 구버전 데이터의 누락값은 일반 선택으로 처리하고 확인·스킵·새 이동·선택 초기화에서 표시값을 제거한다. 호스트 JSON 왕복/기존 상태 보존 검증은 Maker 및 라이브 DB 실측과 구분한다.

### 몬스터 기본 기습·조건부 회피와 즉시 채광 (2026-10-19)

`SupportHandleNode`의 수동 플레이어 도착에서 FARMING 중 유적(`siteKind=SEALED_CHEST`)이 아닌 광맥은 선택 분기에서 빠져(`forcedOre`) 곧바로 `SupportDispatchNodeHandler`로 채광 활동을 연다. MONSTER 선택은 확률 판정 대신 `ResolveMonsterEvade(run, party)`를 한 번 호출해, `""`이면 `party.nodeFunctionAmbush=true`(기존 강제 확인 경로), `SENSE`/`MOBILITY`이면 선택적 `party.nodeFunctionEvade`를 남긴다. 기준값은 `ExplorationMobilityPolicyLogic.GetReferenceStat`(권장 전투력 ÷ 기준 인원 × 스탯 몫 ÷ 스탯 점수 52)과 `GetReferenceMobility`(같은 기동력 공식, 테마 비율만)이며, 상수는 `ExplorationNumericRuleData`의 `MANUAL_MONSTER_EVADE_*` 4행이다. `nodeFunctionEvade`는 `nodeFunctionAmbush`와 같은 자리(선택 설정·초기화, USE_NODE·SKIP_NODE·선택 응답·이동)에서 지우고, `ProjectClientPlayerParty`가 유효한 현재 선택에만 문자열로 내려 준다. `BuildNodeFunctionChoice`는 variant `EVADE_SENSE`/`EVADE_MOBILITY`와 `yesLabel`·`noLabel`(전투한다/회피한다)을 채우고 Presenter가 이 이름을 우선 쓴다. 값이 없는 예전 저장 선택은 기존 예/아니오로 읽는다. 자동 탐험의 `IsRevisitKind`는 랜덤 레이아웃에서도 명시 몬스터·광맥 좌석(유적 제외)을 지침 종류로 재방문한다.

### 몬스터 기습 알림 생략 (2026-10-21)

서버는 변경하지 않는다. `ManualExplorationNodeFunctionChoicePresenterLogic.RenderNodeFunctionChoice`가 variant `AMBUSH`를 받으면 `ConfirmAmbushWithoutNotice`가 팝업을 숨기고, 이동 중(`presentationObservationNodeId`가 다른 노드)이거나 요청 중이면 다음 렌더를 기다린다. 그 외에는 `runId|nodeId|run.version` 키로 한 번만 0초 타이머를 걸어 facade의 `ChooseNodeFunctionChoice("USE")`를 호출한다. 버튼 경로와 같은 함수라 `MONSTER_AMBUSH` 전투 도입·입력 잠금이 동일하다. 요청 시작 실패 또는 응답 후에도 기습이 남으면 같은 키를 FAILED로 두고 기존 확인창을 보여 준다. 실시간 자동 탐험·자동 리플레이 관전에서는 자동 응답하지 않는다. 회피 선택(`EVADE_*`)·저장 필드·서버 SKIP 차단은 그대로다.

### 랜덤 노드 (2026-10-11)

배치: `DungeonExplorationRulesSupportLogic.ConvertLayoutRandomNodes`가 제단 배치 직후 MONSTER·ELITE·EVENT·비봉인 FARMING 좌석을 `nodeType=RANDOM`으로 접고 원래 역할을 `randomOrigin{schemaVersion=1,kind,encounterId,resourceSiteKind}`에 둔다. `ExplorationRunVersionLogic.NodeLayoutAlgorithmVersion=session-role-shuffle-v4-random`이며, 저장된 동결 배치(`frozenNodeLayout`)는 재생성하지 않으므로 기존 런은 구 배치를 유지한다. 2026-10-19부터 `NodeLayoutAlgorithmVersion=session-role-shuffle-v5-half-random`이다: 접기 전에 `SelectExplicitLayoutSeats`가 접기 대상 좌석 수의 절반(내림)을 MONSTER·FARMING·ELITE 몫(최대 나머지, 동률 MONSTER→FARMING→ELITE)으로 나눠 역할별 `HashV1(layoutSeed,"EXPLICIT_ROLE:"..kind)` 셔플로 고르고, `ConvertLayoutRandomNodes(graph,nodes,counts,explicitSeats)`가 그 좌석을 제외하고 접는다. 명시 좌석은 `randomOrigin`이 없어 추첨 가중치에 들어가지 않으므로 런 전체 역할 비율이 유지된다. `exploration_node_layout_regression.cjs`의 JS 미러와 `exploration_node_layout_expected.json` 개수 고정이 같은 규칙을 검사한다. 동결 검증·조우 참조 수집은 `ExplorationFrozenLayoutSupportLogic.CollectNodeEncounterRefs`가 `randomOrigin.encounterId`까지 포함한다.

추첨: `ManualExplorationRandomNodeSupportLogic.RollRandomNode`가 도착마다 `HashV1(seed, nodeId·partyId·turn·elapsedTicks·commandIndex)`로 역할을 뽑아 `run.randomNodeReveals[nodeId]`에 둔다. 후보·가중치는 `ManualExplorationNodeFunctionLedgerSupportLogic.BuildRandomNodeRoles`(원래 역할 개수, 광맥 최종 단계면 FARMING 제외, 소모된 노드면 EVENT 제외)가 정한다. 추첨 결과는 소유 파티가 노드에 있고 진행 중(선택 대기·전투·활동)일 때만 `ExplorationRunQueryLogic.GetNodeForRun`이 노드 역할로 빌려준다. 해결되면 `FinishRandomNodeHandling`이, 선택 팝업의 [회피한다]·[아니오](SKIP)면 `DeclineRandomNode`가 결과를 지우고 해당 역할 쿨다운(몬스터·정예=전역 MONSTER, 채광=FARMING, 이벤트=파티 이벤트 쿨)을 시작한다. 다음 도착은 항상 다시 추첨한다. 랜덤 노드 위 `USE_NODE`는 `RANDOM_NODE_ARRIVAL_ONLY`로 거절한다. 같은 도착이 아직 보류 중인 경우(`deferredNodeReason`이 `OBSTACLE_RETRY`·`SQUAD_ENCOUNTER`·`ARRIVAL_WINDOW`이고 `deferredNodeId`가 현재 노드)는 예외로 통과해 추첨한다(서버 계약으로 유지하며, 2026-10-11부터 수동 화면에는 `USE_NODE`를 보내는 버튼이 없다. 조우가 끝나면 `SupportResolvePostEncounterArrival` 등이 도착 처리를 이어 실행하고, 장애물 실패 재도전은 재진입으로만 한다).

상태·표시: `GetNodeFunctionStatus`는 RANDOM 좌석을 `kind=RANDOM`·전역 범위로 판정한다(다른 파티 진행 중이면 BUSY, 준비 틱은 전역 쿨과 파티 이벤트 쿨 중 늦은 쪽). 발견 기록은 `GetDiscoveryNodeType`이 `RANDOM`으로 남겨 추첨 결과를 노출하지 않는다. 클라이언트 투영은 `randomNode`와 `arrivalReady`만 내려 주고, `ManualExplorationMapViewPolicyLogic`이 유형 라벨을 비우며 `ManualExplorationMapPresenterLogic`이 `NodePrefab/RandomReadyMark`(! 표시, 이름은 출시 그대로)를 토글한다. `arrivalReady`(2026-10-22, 이전 `randomReady`)는 랜덤 좌석에 한정하지 않고 현재 노드와 인접한 모든 노드(미방문 포함, 유형은 계속 가림)에 `ManualExplorationNodeFunctionLedgerSupportLogic.IsArrivalReady`로 계산한다: `GetNodeFunctionStatus`가 적용 대상이고 가능이어야 하며(보물 상자는 열쇠 검사 포함), 제단은 호출자가 `HiddenBossAltarDomainLogic.OfferingState`로 읽은 바칠 재료 보유 여부를 추가로 요구한다(원장은 제단 도메인을 부르지 않는다). 자동 탐험 `BtRevisitReadyNode`의 인접 준비 판단도 같은 함수를 쓴다.

AI: `AutoExplorationDecisionLogic`은 순회 회로 없이 새 노드 탐색(`BtExploreFrontier`)을 우선하고, 탐색할 곳이 없을 때만 준비된 방문 노드로 이동(`BtRevisitReadyNode`)하거나 야영한다(2026-10-16). 트리의 출력은 이동·야영(`WAIT`)·매복·흔적 지우기와 조우·이벤트 응답, 탈출, 보스 교전 진행뿐이며 노드 기능은 도착 즉시 발동한다. `BOSS`·`BALANCE`는 보스를 모르면 `BtSeekBossVision`으로 맵 중앙을 향하고, 보스 인접 노드 도착 시 `ManualExplorationPartyDomainLogic.RevealAdjacentBoss`가 보스 위치를 기억시킨다.

휴식은 `ManualExplorationPartyDomainLogic.ApplyRest`가 HP·보급품·흔적 회복을 적용하며, 2026-10-19부터 소대마다 휴식 노드 하나에서 한 번이다. `party.restSupplyClaimed[nodeId]`가 소대별 보급 완료 기록이고(기존 키 재사용, 이전 기록도 완료로 읽음) `ApplyRest`는 기록된 노드에서 `alreadyApplied`로 아무것도 바꾸지 않는다. `party.restArrival={nodeId,sequence}`는 같은 도착의 중복 회복을 막는 선택 필드이며 `AfterPartyRelocated`가 실제 노드 변경 때 nodeId를 비우고 성공한 보급이 순번을 올린다. 구형 필드 `restNodeCooldowns`는 삭제하지 않고 보존만 한다. `GetNodeFunctionStatus`는 REST 대기시간 0, 보급 완료 노드는 `NODE_CONSUMED`(영구 사용 불가)로 반환한다. 수동 플레이어 도착(`PLAYER_ARRIVAL`)은 `SupportSetNodeFunctionChoice`로 예/아니오 팝업을 열고, 자동·AI는 바로 보급한다. 거절 후 머무는 동안은 클라이언트 `IsRestSupplyOffered`가 전술행동 `보급하기`(`REST`)를 보인다. 인접 노드 도착 시 `RevealAdjacentRest`가 휴식/포트 노드 종류를 `discoveredNodeTypes`에 기록한다. 지도 랜드마크(보스·보물상자·제단 위치, 개방된 포트의 열림/닫힘)는 서버 `PlayerRunStateClientProjectionSupportLogic.ProjectMapLandmarks`가 `manual.mapLandmarks`로 보내고, 클라이언트 `ManualExplorationLandmarkPresenterLogic`이 토글과 화면 밖 가장자리 화살표를 그린다. 클라이언트의 `restArrivalSequence`는 최초·재진입 안내를 쿨타임과 분리하며, 실시간 자동 안내는 3초에 자동 닫힌다. 기존 저장 키·버전·콘텐츠 ID는 그대로이고, 2026-10-18 코드로 롤백하면 `restSupplyClaimed`를 무시하는 매 도착 자동 정비로 돌아가지만 보유품·진행 기록은 그대로 읽을 수 있다. 서버 적용과 재조회·저장 재로드 후 중복 처리, 실제 재진입을 구분한다.

스킬 툴팁 통일: `MonsterInfoTooltipPresenterLogic.ShowSkillEntry`는 정비·레벨업·전승·전투 상세/HUD에서 이름·실제 등급·액티브/패시브·효과·쿨타임을 같은 카드에 채운다. 몬스터 스킬은 `ShowSkill`·`BaseSkillDescription`의 비교 기준 설명을 유지하고, 고유 스킬은 아이콘의 실제 차수로 해석한다. 개인 숙련도·전승 등급/제한 사유·현재 전투 쿨타임/사망 상태는 본문 하단 note이며 헤더 의미를 바꾸지 않는다. 6개 UI 카드는 `standardizeInfoTooltip`의 공용 배치·포인터 계약을 사용하며 UUID·루트 위치·레이캐스트/CanvasGroup을 보존한다. `applyInfoTooltipSkin`이 6개 카드의 동일한 현대적 패널·slice-safe 프레임/inset·흰 tint·outline 해제를 소유한다. `standardizeInfoTooltip`과 정비 저작 진입점 `applyMaintenanceTooltipTheme`은 같은 함수에 위임하고, `patch_maintenance_skill_icons.cjs`도 이 경계를 재사용한다. 기존 아이콘·배치·글꼴·입력 계약은 보존한다. `patch_retirement_skill_icons.cjs`도 공용 저작 함수를 사용한다. `HubThemeLogic.IsSharedSkillTooltipPath`는 화면 테마 카탈로그의 낡은 행이 공용 카드의 글꼴·정렬·동적 본문 배치를 덮지 않도록 해당 카드만 적용 대상에서 제외한다. 검증 범위는 사용자 지시에 따라 호스트 코드·UIBuilder 검사이며 Maker를 사용하지 않는다.


보급품 경고 아이콘은 `ManualExplorationUILogic:UpdateExplorationHudLayout`이 서버에서 투영한 `header.supply`로 표시한다. 실제 수량 20 이하일 때만 식량 바 오른쪽 끝의 `SupplyChip/SupplyWarning`을 켠다(2026-10-11, 이전 `SupplyChip/Icon/SupplyWarning`). `WireSupplyWarningTip`이 표지판의 UITouchEnter/Exit/Down을 한 번 연결해 `SupplyChip/SupplyWarningTip` 툴팁(`ui.p2.common.help.supply_warning.tooltip`)을 열고 닫으며, 표지판이 숨으면 툴팁도 닫는다. `ResetSession`은 표시·툴팁을 지워 다음 탐험에 잔상이 남지 않게 하고 `OnEndPlay`가 연결을 해제한다. 자원·DB 상태는 변경하지 않는다. `supply_warning_ui.cjs`를 기존 수동 탐험 UI 빌더에서도 호출하여 재생성 시 경고 아이콘을 유지한다.

수동 종료 화면 통일: `SHOW_MANUAL_SETTLEMENT`는 구형 RESULT 대신 `REWARD_SUMMARY`를 열고 `OpenPendingSettlement`로 대기한다. coordinator가 `SupportApplyManualSettlement`를 호출해 종료 원인과 관계없이 기존 `OnResultClaim`을 한 번 자동 시작한다. `ManualSettlementRequestRecoveryLogic`은 원 run·요청 ID를 보존해 중복 NAVIGATION과 닫기·재방문으로 새 claim을 만들지 못하게 한다. 정상 응답은 기존 보상 목록·연출·리그 결산·성장 큐로 이어지며 추가 조회는 없다. 응답 대기가 2초를 넘으면 `SETTLEMENT_RECOVERING`에서 가림을 해제하고 닫기를 허용한다. 확인 버튼은 본부로 이동하며 재수령 요청을 보내지 않는다. 독립 화면 시계도 2초·추가 8초의 상한을 가져 요청 dispatch 누락과 자동 관측 OFF에서 화면이 무한 대기하지 않는다. 원 요청 결과 관측은 최대 1회, 확정 후 `RequestObserveManualClaim`은 최대 1회이며 metadata의 UNKNOWN이나 빈 영수증을 지급 완료로 취급하지 않는다. `ExplorationSettlementObservationLogic`은 loaded ActiveRun·RunHistory의 완료 cargo 및 현재 계정 snapshot만 읽고 claim·archive·DataStorage 호출을 하지 않는다. 리그 run은 리그 후처리까지 완료되어야 표시한다. 늦은 응답은 같은 방문·run·원 ID에만 적용하고 닫힌 화면을 다시 열지 않는다. 구형 RESULT는 계속 숨긴다. 서버 회수율·부상·경험치·저장 형식·영수증은 유지한다. 확정 영수증 해독·표현 전달 또는 Navigate가 실패하면 동일 run·claim owner만 보존하고 새 claim과 추가 관측은 보내지 않는다. 화면이 닫히면 이 표시 보호를 정리한다. RewardSummary는 복귀 시계와 콜백 세대를 먼저 정리한 뒤 가림·문구·연출 취소·합계 렌더를 개별 보호한다. 연출 완료 표시의 예외가 영수증이나 완료 콜백을 재소비하지 않게 하며, 필수 화면 해제는 관측 플래그 OFF에도 유지한다. 전용21·기존 route19·보상연출17 호스트 회귀를 통과했으며 Maker의 실제 Navigate·2초 가림 해제·본부 복귀 검증은 clean feature/live4 통합 후 수행한다.


### 일일 탐험·리그 시작 횟수 (2026-10-07)

일일 탐험·리그 진행 임무는 2026-10-16부터 **정산된 탐험만** 센다. `GameplayFactOutboxLogic:StageExplorationAttempt`는 수동 결산(`ExplorationSettlementServiceLogic`의 manual-clear 옆)과 자동 결산(auto-clear 옆)에서 run/job ID별 DUNGEON_ENTER 1회와 리그 소대의 LEAGUE_ENTER 1회를 결산 UoW에 적재하고, 결산의 기존 PrepareDrain이 투영한다(결과 무관: 정상 탈출·철수·패배). 던전 안의 취소·포기(`CANCEL_RUN`/`ABANDON_RUN`)와 자동 탐험 취소는 결산을 거치지 않으므로 에너지만 쓰고 횟수는 오르지 않는다. 출발 UoW에는 더 이상 목표 도메인을 넣지 않는다. 이전 빌드가 출발 시 남긴 영수증(`exploration-start:MANUAL|AUTO:<id>`)이 있으면 결산에서 다시 세지 않으므로 배포 경계의 진행 중 탐험도 한 번만 센다. 연습·재전송·인계는 추가 횟수를 만들지 않으며, 결산 시각의 게임 날짜에 귀속된다. 횟수·영수증은 결산의 기존 periodic/leave flush 단위로 지연 저장한다. 실패는 기존 UoW 롤백을 사용한다. 일일임무 ID·활동도·보상은 유지한다. QuestProgress의 선택 필드 dailyAttemptRevision=1로 기존 당일 DUNGEON_CLEAR 실적을 DUNGEON_ENTER로 한 번 계승하고, 바뀐 임무의 기존 달성·수령은 선택 필드 grandfatheredDailyCompletion으로 유지한다. 기존 조건별 값도 지우지 않는다. 다음 게임일에는 기존 일일 행·facts 초기화가 이 계승을 만료하며 새 리그 횟수로 계산한다. 업적·주간·기간 임무의 DUNGEON_CLEAR는 결산 기준을 유지한다.


던전 지도 헤더의 틱 표시(2026-10-07)는 `ManualExplorationMapViewPolicyLogic:BuildHeader`가 남은 숫자만 구성한다. 2026-10-13부터 폐쇄 시계 `ClosureChip`은 지도 상단 중앙(도움말 버튼 줄, -228,464)에 두고, 자식 `HoverArea`의 hover·탭으로 `Tip`(`ui.manual.closure_tooltip` "던전 폐쇄까지 남은 시간")을 연다(`ManualExplorationUILogic.WireClosureTip`). 헤더의 `PortStatusBadge`는 끄고(`ApplyHeader`가 숨김 유지, 도움말 필름도 이 배지 대신 `CommandPanel/EscapeButton`을 가리킨다), 탈출 포트 남은 틱은 `BuildContextActions`가 `PortClock`으로 구성한 `portStatusMode`(CLOCK/OPEN)·`portStatusValue`·`portStatusIcon`을 `ManualExplorationMapPresenterLogic.ApplyPortStatus`가 탈출 버튼의 `PortStatus` 카드("탈출 포트" + 시계 아이콘과 숫자, 개방 후 "개방")에 그린다. 이 카드는 휴식/포트가 아닌 노드에서도 회색 비활성 버튼으로 항상 보이며, 사용 가능한 포트·사용된 포트(비상 탈출)·열린 중앙 관문은 기존 라벨을 쓴다. 자동 탐험 재생은 카드를 숨기고 자기 라벨을 쓴다. `ClosureChip/Icon`과 `PortStatus/Icon`은 생성한 같은 시계 sprite를 사용한다. 서버 틱·행동·저장 구조는 변경하지 않으며 행동 기반 구버전 카운터는 글자 단위를 유지한다. `dungeon_clock_ui.cjs`는 기존 수동 탐험 UI 빌더에서도 실행해 재생성 시 이미지·비율·여백을 보존한다.


## 공유 보스 전이 경계 설계 검증과 적용 (2026-10-07, 호스트 검증)

### 결론과 채택 기준

**검증한 범위에서 우위가 확증된 안은 기존 API·상태 소유권을 유지하면서 네 전이의 동기 RAM 복구 경계를 통일하는 최소 변경안이다.** 클래스 전체 분리는 구현 가능하고 정상 동작도 보존했지만 같은 복구 경계만 추가한 안보다 실패 내성이 높지 않았다. 전면 분리를 우월한 설계라고 확정하거나 즉시 적용할 근거는 부족하다.

아래 대안 비교의 기준은 앞선 차원 침략 결함 수정이 반영된 적용 전 작업본이며 과거의 고장 난 버전이 아니다. 설계 비교는 실제 메서드 본문을 추출한 숙주 시제품으로 수행했고, 이후 사용자 지시로 최소 경계를 제품 `SharedBossEncounterDomainLogic`에 적용했다. 저장 형식·UI 파일은 변경하지 않았다. Maker·실제 화면·운영 DB는 검증하지 않았다.

| 기준 | 현재 | 단순 8개 책임 분리 | 공통 경계만 추가 | 분리 + 공통 경계 |
|---|---:|---:|---:|---:|
| 관련 회귀 | 22모듈 / 210건 통과 | 동일 | 동일 | 동일 |
| 정상 상태·결과·영수증·checkpoint 비교 | 기준 240개 | 240개 일치 | 240개 일치 | 240개 일치 |
| 실패 주입 뒤 원상 보존 | 0/8 | 0/8 | 8/8 | 8/8 |
| 실패 제거 뒤 재시도·결정 단일 적립 | 원상 보존 기준 미통과 | 동일 | 8/8 통과 | 8/8 통과 |
| 토벌 예외 3건의 미완료 terminal 전달 | 3/3 발생 | 3/3 발생 | 0/3 | 0/3 |

8개 실패는 참가 등록 후 표적 설정, 참가자 제거 뒤 패배, timeout의 두 번째 소대, 결정 증가 직후, 영수증 작성 뒤, 이동 해제 중의 예외와 부분 HP 커밋 실패 반환·잘못된 본문 결과이다. 명시적 호스트 포트에 실패를 주입했으며 실제 운영 발생률을 측정한 결과는 아니다. 재시도 성공은 실패 의존성을 정상으로 돌린 뒤 확인했다. 영구적인 구현 오류가 자동으로 치유되거나 모든 화면 대기가 해소된다고 주장하지 않는다.

### 적용 전 구조에서 확인한 경계 차이

`TryJoin`, `DetachParty`, `EndRound`은 본문의 실패 반환을 받아 일부 복구하지만 예외가 발생하면 그 코드에 도달하지 못한다. `FinalizeDefeat`는 HP 커밋 뒤에 복구 스냅샷을 만들고 지정된 실체화 실패에서만 복원한다. 따라서 부분 HP 커밋의 실패 반환이나 재화 증가·영수증 작성 이후 예외는 원상 보존 범위를 벗어난다. 해당 부분 변경은 `TakeReplayChunk`가 완료 상태로 관측할 수 있다.

앞선 END 보류 수정은 정상적인 업무 확정 상태를 따른다. 그 확정 상태 자체가 예외로 부분 게시될 때는 관측 코드만으로 방어할 수 없다. 새 경계는 관측 조건을 더 복잡하게 만드는 대신 업무 변경을 정상 반환 시점까지 하나의 RAM 처리 단위로 유지한다.

### 권고 구조와 상태 소유권

```mermaid
flowchart TD
    Clock[기존 서버 시계·명령 처리] --> Facade[SharedBossEncounterDomainLogic 기존 API]
    Facade --> Boundary[공통 동기 RAM 전이 경계]
    Boundary --> Join[참가 본문]
    Boundary --> Detach[이탈·패배 본문]
    Boundary --> Round[라운드 종료 본문]
    Boundary --> Settle[토벌·보상 본문]
    Boundary --> Result[확정 결과 또는 원상 복구된 실패]
    Result --> Replay[기존 리플레이 투영·전송]
    Replay --> Ack[기존 ACK·지도 복귀·정산]
```

`run`, `run.parties`, `run.environment.bossEncounters`와 `encounter.runtime`이 현재와 같은 단일 원본이다. 새 상태 저장소·별도 참가자 복제·두 번째 HP 장부를 만들지 않는다. 공통 경계는 소유 그래프의 원본 참조를 유지하는 `MasterDataValueLogic.CaptureTableState/RestoreTableState`를 사용한다. 설정 캐시와 외부 부작용을 되돌리는 일반 트랜잭션 프레임워크로 확대하지 않는다.

제품은 기존 클래스의 `ExecuteTransition(table root, table command)` helper를 사용한다. `JOIN`·`DETACH`·`ROUND_END`·`SETTLE`·`FORFEIT`의 고정 분기로 본문을 호출하며 command에 callback을 담지 않는다. 실행 공간은 기존 도메인과 같은 호출자 공간으로 유지하고 RPC·Sync·저장 경로를 추가하지 않는다. 스냅샷과 command의 수명은 호출 스택에 한정하며 `_T`의 전역 트랜잭션 상태·timer·session token·lease·TTL을 두지 않는다. 기존 네 public API의 인자·결과와 script ID를 유지한다. 단일 책임은 **실패 정책과 원상 복구**이며 전투 계산·보상 산식·화면 전환 정책을 소유하지 않는다.

적용 후 호출부 검토에서 `ForfeitParty`의 void 경로와 마지막 참가자 이탈이 중첩 `DetachParty`/`EndRound` 실패를 무시하는 연결부를 확인했다. 제품 경계에는 `FORFEIT`를 추가하고 `TryForfeitParty`가 전체 권리 포기·이탈 실패를 반환한다. 기존 `ForfeitParty`의 void 인자는 호환용으로 유지하며 실제 `BossContributionDomainLogic.ForfeitBossContributionOnExit`는 새 결과를 확인한다. 마지막 이탈의 종료 실패도 상위 경계로 반환해 참가 상태·장부까지 함께 복원한다. 아래 4전이 시제품 비교 수치는 이 추가 연결부의 우위까지 측정한 수치가 아니며, 제품 회귀에서 별도로 검증한다.

### 실행 계약

1. 기존 preflight에서 참가 가능 여부·보스 생존·중복 영수증을 확인한다. 단순 거절·이미 처리된 요청은 원래 결과를 유지한다.
2. `JOIN`, `DETACH`, `ROUND_END`, `SETTLE`, `FORFEIT`만 허용한다. 내부 본문이 상태를 변경하기 **전에** 전체 소유 RAM 그래프의 스냅샷을 만든다. 토벌의 스냅샷도 부분 HP 커밋보다 앞에 둔다.
3. 본문을 `pcall` 범위에서 실행한다. 본문은 정상 결과 table과 boolean `ok`를 반환해야 한다.
4. `ok=true`이면 현재와 같은 결과·영수증·정리 상태를 반환한다. `ok=false`, 예외, 잘못된 결과이면 동일 그래프를 제자리 복원한다. 예외·잘못된 결과는 진단 로그와 실패 결과로 바꾼다.
5. 라운드·토벌 실패 뒤에는 이미 존재하는 `roundEndPending`·`settlementPending`의 의미를 유지한다. 이 표식은 복구 이후 재시도 정책이 설정한다. 전투 tick·RNG·피해를 재실행하지 않는다. 기존 일회성 실패 시험 표식도 원래 소비 계약을 유지한다.
6. 성공이 반환된 뒤 기존 리플레이·ACK 경로가 결과를 관측한다. 표시용 victory는 보상을 지급하지 않는다. 중복 요청은 기존 영수증으로 처리한다.

이 경계 안에서 `wait`, timer, 비동기 callback, RPC, DataStorage·공유 DB 쓰기를 허용하지 않는다. 실패 전후에 다른 업무가 실행되면 원상 복구가 그 업무의 변경까지 지울 수 있기 때문이다. 이번 직접 호출 추적은 680개 method 지점에서 명시적 wait/DataStorage/timer/AndWait 호출을 발견하지 않았으며 알려진 네이티브/side-check 미해결 지점은 10개였다. 동적 port 호출과 Maker의 네이티브 실행은 별도 확인 범위이며 이 정적 추적만으로 완전한 무부작용을 선언하지 않는다.

시제품의 `SHARED_BOSS_TRANSITION_EXCEPTION/RESULT_INVALID/UNKNOWN`은 실험용 오류 코드다. 제품 예외·잘못된 반환값은 참가 `JOIN_COMMIT_FAILED`, 이탈/종료 `BOSS_DEFEAT_FAILED`, 토벌 `SETTLEMENT_COMMIT_FAILED`로 매핑하며 알 수 없는 command는 무변경 `SIMULATION_ERROR`다. 본문의 명시적 실패 결과는 그대로 유지한다. `DE-BOSS TRANSITION_EXCEPTION/TRANSITION_RESULT_INVALID`와 기존 wrapper의 복구 로그로 원인을 남긴다. 실패한 판을 신규/빈 데이터로 저장하거나 성공 정산으로 내보내지 않는다.

권리 포기 본문의 예외·잘못된 결과는 기존 `BOSS_CONTRIBUTION_FORFEIT_FAILED`로 매핑한다. 중첩 이탈/종료의 명시적 실패 코드는 그대로 반환한다. `ForfeitParty` 호환용 void API는 실패를 로그로 남기며 업무 성공 여부를 판단하는 새 호출은 반드시 `TryForfeitParty` 결과를 확인한다.

권리 포기의 상위 탈진/폐쇄 호출도 실패를 소비하지 않는다. 도메인 `ApplyExhaustionIfNeeded`·`SupportApplyDungeonClosureTimeout`·`UpdateClosureClock`의 반환 타입은 `void`에서 결과 `table`로 변경하고 인자는 유지했다. 명령 처리자는 탈진 실패를 즉시 반환한다. 폐쇄는 퇴장 실패 시 기존 run 상태로 되돌린 뒤 `UpdateDungeonGlobalClocks → UpdateEnvironment/AdvanceDungeonTick`으로 실패를 전달한다. 명령 작업 복사본은 실패 시 게시하지 않고, 권위 시계는 기존 RAM 경계로 앞선 소대의 변경까지 복원한다. 폐쇄 완료 로그는 모든 퇴장 성공 후에만 남긴다. 기존 수동 facade의 void 호출 인자는 유지한다.

### 전체 분리안의 검토와 보류 이유

실제 54개 메서드 본문 1,804행을 다음처럼 배치한 실행 가능한 안도 비교했다.

| 책임 | 원래 메서드 수 | 원래 본문 행 수 | 주요 소유 작업 |
|---|---:|---:|---|
| State | 14 | 168 | 조회·위치·HP 투영·이동 동결 |
| Runtime | 12 | 376 | 전투 생성·유닛 편입·HP 계획·적용 |
| Participation | 5 | 226 | 참가·legacy 진입·실패 참가 복구 |
| Round | 6 | 229 | 이탈·timeout·전멸·권리 포기 |
| Settlement | 7 | 524 | 장부 점수·정수 배분·드롭·토벌 정산 |
| Replay | 5 | 139 | 로스터·청크·토벌 표시 DTO |
| Checkpoint | 3 | 78 | 기존 checkpoint 작성·복원 |
| Coordinator | 2 | 64 | 준비 미리보기·서버 진행 순서 |

이 범위의 서비스 간 호출 관계는 비순환이다. 그러나 클래스·결합 지점·등록·port wiring이 늘며 `FinalizeDefeat` 236행 같은 본문의 복잡성이 분리만으로 해결되지는 않는다. 제품의 직접 외부 호출은 17개 메서드·44지점이었고 `*Body` 우회 호출은 없었지만, 동적 호출·개발자 도구·이전 public helper의 사용까지 모두 부재라고 확정하지 않는다. 최초 적용에서는 기존 façade를 유지해 호출·script ID 변경을 최소화한다. 작은 파일 수치만으로 오류 감소나 개발 생산성을 주장하지 않는다.

숙주 분리 시제품은 기존 테스트가 교체하는 helper를 새 소유자에게 연결하는 전용 adapter를 사용했다. 이 adapter의 동적 service lookup을 제품 구조로 제안하지 않는다. 제품 분리를 진행하면 명시적 메서드 호출과 유한한 port 등록을 사용하고 별도로 Maker 등록·타입 검사를 해야 한다.

### 비용과 이행 기준

결산은 현재와 경계안 모두 복구 스냅샷 1회다. 정상 LEFT 이탈은 현재 스냅샷 0회, 새 경계안 1회로 증가한다. 0·80·400개 추가 노드, 각 300회 × 7개 표본을 사용한 Lua 5.4 숙주 측정에는 fixture를 원상 복위하는 공통 비용도 포함했다.

| 추가 노드 | 현재 LEFT 루프 CPU 중앙값 | 최소 경계안 | 스냅샷 변화 |
|---:|---:|---:|---|
| 0 | 0.052ms | 0.260ms | 0 → 1 |
| 80 | 0.104ms | 0.573ms | 0 → 1 |
| 400 | 0.417ms | 1.667ms | 0 → 1 |

결산 CPU 수치는 같은 크기에서 현재 0.365/0.729/2.396ms, 경계안 0.365/0.625/1.823ms였으나 다른 실행과 부하에 따른 변동이 있어 **속도 향상의 확증으로 사용하지 않는다**. Maker VM·실제 Run의 대원/장비/상태 규모·메모리 비용은 미확인이다. 모든 전투 tick에 이 경계를 추가하지 않는다. 호출 빈도가 낮은 업무 전이에 한정하고, 네이티브 측정에서 문제가 드러나면 원본 참조 보존을 유지하는 범위 축소를 따로 검증한다.

제품의 `FORFEIT`는 전체 장부 변경을 보호하는 스냅샷 1회가 추가된다. 실제 이탈·라운드 종료를 중첩 호출하면 각 경계의 스냅샷도 유지하므로 위 단독 LEFT 시제품 수치를 전체 퇴장 비용으로 해석하지 않는다. 추가 비용은 RAM·CPU이며 DataStorage 호출·새 영속 snapshot·dirty 정책·저장 타이머를 추가하지 않는다.

권고 이행 순서는 공통 경계와 4개 wrapper 도입 → 기존 public API·결과·실패 코드 확인 → 부분 실패 및 중복 지급 회귀 → Maker 등록/타입/실제 복귀 확인이다. 리플레이 투영이나 정산 산식의 파일 분리는 실제 변경 시 영향 범위 감소를 입증한 뒤 진행한다. 이미 보완한 ACK·RAM 리플레이·이전 combat END 복구를 동시에 다시 작성하지 않는다.

### 데이터 호환성과 재현 범위

저장 키·schemaVersion·boss/party/content ID·receipt key·checkpoint 형식을 바꾸지 않는 설계다. `run`의 알 수 없는 기존 필드와 영수증도 스냅샷 복구 범위에 포함한다. 구버전 읽기, 로드 실패 후 저장 차단, UserLeaveEvent의 저장 책임, EPHEMERAL 완료 초안·미종료 접속 종료 정책은 기존 경로를 유지한다. MSW 접속·세션 소유권·장애 인계를 재구현하지 않는다.

기존 저장/리플레이 fixture와 checkpoint/전체 그래프의 호스트 비교는 통과했다. 제품 코드에는 경계를 적용했지만 실제 출시 유저 저장 사본·신구 코드의 동일 DB 병행·롤백·네이티브 저장/재접속은 실행하지 않았다. 배포 준비 완료를 의미하지 않는다. 발생 비활성 값 `INVASION_CHANCE_BP=0`은 변경하지 않았다.

재현 도구: `tools/msw/probes/shared_boss_architecture_comparison.py`. `--freeze <프로젝트 밖 새 폴더>`로 기준 소스·입력을 고정한 뒤 `--root <고정본>/baseline --suites --variants baseline split boundary guarded`, `--experiments`, `--normal`, `--benchmark`를 각각 실행한다. 원본·중간 diff·정상 그래프·전체 해시·반복 로그는 해당 임시 폴더에만 둔다. 최초 비교 입력의 일부 import/fixture 누락은 복사와 import 경로 보충으로 해결했으며 제품/테스트 검사를 끄지 않았다.

도입 후 제품 소스는 기본 `baseline`만 지원한다. 기존 후보 비교는 도입 전 고정 소스를 지정한다. 제품 실패 회귀는 `tools/msw/tests/exploration/shared_boss_transition_boundary_regression.py`이며 실험용 guard를 설치하지 않고 실제 제품 본문과 명시적 주변 포트를 실행한다.

제품 적용 검증 결과: 관련 28개 모듈 275건 PASS. 연결부 변경 후 영향을 받는 경로를 재실행했고 최종 공통 경계 회귀는 21건이다. 이전 기준과 정상 전투/보상/리플레이/checkpoint 240개 및 권리 포기 60개 결과·전체 그래프가 일치했다. 100회 정산 예외의 실제 서버 프레임/시계 경로에서 EPHEMERAL 헤더·version·기존 영수증을 유지하고 추가 DataStorage/dirty 요청 0회를 확인했다. 주변 전투·퇴장·화물·전송 포트는 명시적 대역이다. 구형 JSON 보상/영수증 왕복은 fixture이며 출시 유저 사본이나 운영 크레딧 실측을 뜻하지 않는다. Maker/운영 DB는 NOT_RUN이다.

### 지속 실패의 진행 출구 (2026-10-07)

공통 원복은 영구 오류를 고치지 않으므로 무제한 재시도만으로 진행을 보장하지 않는다. `SharedBossClockSupportLogic`은 `GetPendingTransitionFailure`를 관측하면 이미 수락한 단계는 보존하고 해당 권위 호출의 추가 catch-up을 중단한다. `PlayerRunStateComponent`는 자기 pending LIVE 전투의 실패를 3회 관측하면 기존 `_T.sharedBossRecovery`에 정지 상태를 보관하고 서버 진행을 멈춘다. 이 상태는 Run/헤더/checkpoint에 저장하지 않는다. 대기 중 프레임 시간을 쌓지 않고 실패 시계 debt도 한 quantum 이하로 제한한다.

서버의 기존 CHUNK 전송에 `recoveryRequired`를 실어 알리며, 신호가 유실되어도 `CombatReplayDirectorLogic`은 LIVE 청크/준비 응답의 무진행 3초를 감시한다. 사용자 pause·진행 중 연출·비LIVE 재생은 감시 대상이 아니다. 유효한 LIVE 식별자를 가진 잘못된 초기 재생과 재생 타이머 생성 실패도 `PublishLiveRecoveryRequired`로 같은 복구 경로에 한 번 통지한다. 기존 `RESUME_MANUAL`로 지도 소유권을 복원하고 콘텐츠 projection 재생성을 거치지 않은 복구 버튼을 표시한다. 이동 등 일반 명령은 잠그고 다시 시도/기존 탐험 포기를 열며 pending 전투를 ACK하지 않는다. 서버도 미확정 공유 전투의 조기 ACK를 거절한다.

정상 전투의 긴 무연출 구간은 무응답과 구분한다. `PlayerRunStateComponent.BuildSharedBossProgressChunk`는 자기 pending/ready/동일 combat의 활성 전투 틱이 진행했을 때만 전투 시간 1초 간격의 `progressOnly/currentTick`을 기존 CHUNK RPC로 보낸다. terminal·정산/라운드/이탈 실패 대기는 진행 신호를 보내지 않는다. 관측 기준은 컴포넌트 `_T`에만 있으며 보관 replay·cue cursor·버전·dirty·DataStorage를 변경하지 않는다. 클라이언트 `LiveServerTick`은 같은 보스/combat의 증가하는 틱만 인정하고 준비 완료 후 무응답 시계를 초기화한다. 중복·역행·다른 전투 신호는 감시를 늦추지 않고, 준비 미완료는 서버가 진행해도 3초 복구 대상이다. 진행 신호는 재생 cursor를 전진시키거나 가짜 END/보상을 만들지 않는다. LIVE 재생에서 청크를 기다리며 이미 보여 준 빈 시간은 `LiveWaitingTicks`에 배속·일시정지를 반영해 보관한다. 다음 실제 cue를 받으면 그 cue 직전의 빈 간격에만 사용하고, cue 자체와 뒤 효과들의 간격은 생략하지 않는다. `progressOnly`만으로 cursor를 바꾸지 않으며, 중복·빈 청크는 재생 타이머나 무응답 시계를 초기화하지 않는다.

`RETRY_SHARED_BOSS`는 기존 ManualCommand 요청의 소유권·Run/version·battle ID를 검증하고 보관된 같은 LIVE 재생을 반환한다. 새로운 전투·입장 차감·보상 지급·버전 증가·DB 저장을 수행하지 않는다. 활성 전투의 옛 미확정 END/terminal/victory는 응답 사본에서 보류한다. 이미 확정된 END를 놓친 경우는 완료 보관본을 재생하며 보스를 다시 진행하지 않는다. 복구 화면에 늦게 온 종료도 같은 보스/combat ID의 확정 terminal만 정상 ACK와 토벌 요약 표시로 연결한다. UI close/새 Run에서는 복구 상태를 비운다. 서버도 pending 전투 소멸·교체, 플레이어 교전 종료, 활성 전투 소멸에서 이전 정지 표식을 제거해 다른 소대의 후속 전투를 막지 않는다.

탐험 포기는 기존 `PrepareEphemeralAbandon → 기존 UoW 커밋 → FinalizeEphemeralAbandon` 경로와 확인 팝업을 재사용한다. 보스의 HP/패배/보상 처리에 의존하지 않아 해당 처리가 계속 실패해도 포기 요청은 가능하다. 복구 중 원본과 영수증을 보존하며, **사용자가 포기를 확인하면 기존 정책대로 Run 내부 결과를 포기한다.** 자동 포기·새 보상 보정 정책을 추가하지 않는다. 포기 저장 실패는 기존 UoW가 원본/대원 잠금을 복원한다. 실제 플랫폼 연결·DB 장애나 Maker 렌더 가시성까지 검증했다는 뜻은 아니다.

### 원정대 레벨 2 리그 해제 (2026-10-07)

`ExpeditionProgressionDomainLogic.LeagueUnlockLevel/IsLeagueUnlocked`이 공유 기준을 소유한다. `HeadquartersLeaguePresenterLogic`은 클라이언트 세션을 레벨 1 잠금으로 초기화하고 `Load`·`GetResourceHud`의 원정대 성장 투영으로 버튼을 갱신한다. `UIScreenRouteLogic.OPEN_LEAGUE_ENTRY`도 같은 판정을 적용한다. 서버 `LeagueApplicationSupportLogic.IsLeagueUnlocked`는 PlayerCore의 실제 성장 정보를 읽으며 `GetEntryOptions`·`BeginMatch`·`RechargeTicket`이 변경 작업 전에 검사한다. 레벨 2 이후에는 기존 티켓·경기 가용성 조건이 유지된다. 향후 레벨 2 이후 튜토리얼은 공유 판정을 재사용하되 튜토리얼 완료를 해제 요건으로 추가하지 않는다.

develop에서 남긴 검증 기록(병합 작업에서 Maker 재실행하지 않음): 실제 mLua를 실행하는 league_level_unlock_regression.py 4건 통과. Maker에서 테스트용 클라이언트 성장 투영을 Lv.1→Lv.2로 보내고 Navigate 경로로 확인했다. Lv.1은 입장·충전 false 및 PRODUCT_HOME 유지, Lv.2는 둘 다 true 및 LEAGUE_ENTRY 진입을 기록했다. 실제 계정 레벨의 저장값은 변경하지 않았다. 변경 스크립트 LSP 오류·경고 0, Maker 빌드 오류 0·런타임 오류 0이다. 실제 계정의 경험치 획득부터 레벨업까지 전 과정을 재현한 검증은 아니다.


외형·자동탐험 Maker 후속 검증(2026-10-09): 미리보기 응답 제한 시간은 cold 화면 갱신 이후 전송 시점부터 계산하고, 갱신 중 취소된 요청은 전송하지 않는다. 공통 조우 접근은 MANUAL_DUNGEON 화면 소유권을 잃으면 루트 Enable 상태와 무관하게 일시정지한다. Maker build Error 0·Warning 0, 관련 호스트 회귀 55건 통과. 프리셋 저장/재시작 후 조회, 분리된 서버 Run의 이벤트·전투 DTO를 사용한 공용 화면 재생, 도움말 복귀, 전리품 timeout 복구의 실제 범위와 제한은 [검증 기록](Operations/Runtime_UI_Verification.md#외형프리셋-및-자동탐험-세션-maker-검증-2026-10-09)에 남겼다. 운영 DB 변경과 유료 거래 확정은 실행하지 않았다.

던전 사건 상태 표시(2026-10-11): ManualExplorationBossDomainLogic.EmpowerMainBoss, HiddenBossAltarDomainLogic.AdvanceSummon, DimensionalInvasionDomainLogic.Advance가 기존 environment에 선택적 문자열 latestDungeonIncident를 기록한다. 중복/실패 경로에서는 새 사건을 기록하지 않는다. PlayerRunStateClientProjectionSupportLogic은 이 표시 코드만 공개하고 ManualExplorationMapViewPolicyLogic.DungeonIncidentText가 한 줄 문구로 변환한다. 저장 버전·키·기존 필드는 유지한다. 필드가 없는 구버전 기록은 읽기 중 원본에 값을 쓰지 않고 현재 보스·침략 상태와 기존 tick으로 표시를 보충한다. 구버전에 기록되지 않은 보스 강화와 다른 사건 사이의 정확한 순서는 복원할 수 없다.

사건 표시 호환성 검증: 기존 dimensional_invasion_storage_regression의 ACTIVE_RUN_TEXT_KEYS_3/4/5 각각 일반·압축6경로에서 구버전 읽기→기존 진행 보존→새 선택적 필드 추가→실제 EncodeData와 격리 체크포인트 저장/재로드를 확인했다. 전체 데이터 비교로 보유 재료·진행 작업·기존 지급 영수증과 원본 불변을 검증했다. 제단12건(소환 후 최신 표시 유지·중복 소환 덮어쓰기 방지 포함), 침략 흐름12건 통과. 실제 운영 DB는 변경하지 않았다.

최근 변경 리뷰 보완: PersonalMailDeliveryLogic.LoadFrozenPayload는 저장소 조회가 끝난 뒤 수신 Entity/PlayerComponent의 유효성을 다시 확인하고, 퇴장했으면 OWNER_NOT_FOUND를 반환한다. PlayerResourceMigrationSupportLogic은 dungeonProgress.bossClears의 개별 값도 table인지 검사하여 읽을 수 없는 기록의 로드를 차단한다. SettlementRewardSupportLogic은 이미 존재하는 잘못된 clear 값을 새 보상 사실로 덮어쓰지 않는다. HelpOverlayLogic.HookAction은 경로가 같아도 동적 대상 Entity가 교체되면 이전 구독을 해제하고 새 버튼에 연결한다.

Resources 권리 보존 경계(2026-10-20): `PlayerResourceMigrationSupportLogic.SupportValidateStoredRights`는 이미 존재하는 잘못된 튜토리얼 지급 세대·지급 표식과 pity 횟수를 기본값으로 바꾸기 전에 거부한다. `EntitlementPayloadPolicyLogic`은 월정액 만료/일일 지급 시각과 convenience·cosmetics·champions·titles·claims의 알려진 헤더/타입을 확인하며, 로드 마이그레이션과 `EntitlementStateDomainLogic.EnsureData`가 같은 순수 정책을 사용한다. 알려진 과거 형식에 없는 필드의 기존 보충은 유지한다. 손상 원문은 Resources 영역에서 보호하고 화면 설정 수리로 경제 이력을 정상화하지 않는다. 이 검사는 추가 DataStorage 호출이나 저장 형식을 만들지 않는다.

PendingJobs 작업 ID 이관(2026-10-20): `PendingJobComponent.MigrateToCurrent`는 과거 `jobs.AUTO` 또는 prototype 소대의 작업을 현재 소대 key로 옮길 때, 대상 key에 이미 작업이 있으면 `SQUAD_ID_MIGRATION_CONFLICT`로 거부한다. 두 작업의 미수령 정산·영수증 중 하나를 선택하거나 덮어쓰지 않고 PendingJobs 원문을 보호한다. 충돌 없는 기존 이관의 저장 형식과 동작은 유지한다.

지도 어둠·시야(2026-10-13): `ManualExplorationFogPresenterLogic`(@Logic, PRESENTATION, 모든 메서드 ClientOnly)이 `GraphHost/FogLayer`(지도와 함께 스크롤하는 마칭 스퀘어 어둠 격자)와 `GraphHost/LightLayer`(소대 중심 빛 원)를 소유한다. `ManualExplorationMapGraphPresenterLogic.SupportRender`가 그래프 변경 시 `Sync(runId, manual, party)`를 호출하고, 이동 연출(`SupportAnimatePartyMarker`/`SupportAnimatePartyPath`)은 `BeginWalk`/`EndWalk`, `ManualExplorationUILogic.ApplyMapCamera`는 `ApplyCamera`를 호출한다. `ManualExplorationMapPresenterLogic.ClearMapGraph`/`ReleaseMapPool`은 `Hide`/`Release`로 정리한다. 탐험 범위는 클라이언트 투영(방문 노드·간선·이벤트 공개 노드)에서 매번 다시 계산하므로 저장 필드·서버 공개 범위·DB 호출이 없고 재접속 후에도 같은 화면이 된다. 노드·간선 밝기 등급은 `ManualExplorationMapViewPolicyLogic.NodeFogTier`가 DTO의 `fogTier`로 넘긴다. 레이어는 `tools/msw/builders/patch_manual_exploration_fog.cjs`로 저작한다.

2026-10-14 전투 사운드: `AudioCueLogic.BattleVictorySoundEnabled=true`로 승리음을 활성화했다. 일반 전투 배너·보스 승리 회고·보스 fallback은 `BATTLE_RESULT_VICTORY`(RUID `18316ad4461f4f4ea3c85f92ac69e2b0`)를 재생하며 기존 `VICTORY` cue도 같은 음원을 가리킨다. 사용자 제공 4초 WAV는 `Assets/Audio/BattleVictory/`에 원본과 등록용 OGG·manifest를 보관하고 그룹 `D3vBO`에 등록했다. 점유 시간은 4000ms이며 전투 외 `UI_REWARD_FANFARE`는 유지한다. `BattleIntroSoundEnabled=true`로 칼·방패 진입음을 활성화하고 `BATTLE_INTRO_STING`을 사용자 제공 3초 `sword-shield-original-refined.wav`(RUID `b1c44a5a98194b809e33ee7e55bf4135`)로 교체했다. 원본·등록용 OGG·manifest는 `Assets/Audio/BattleIntro/`에 보관하며, 이전 `BATTLE_INTRO_SLASH`를 겹쳐 재생하지 않는다. `BGMTrackData.MAPLE_COMBAT`은 `bc730b6f06c7434880ff08cd1d112634`로 교체했다. 일반 몬스터·다른 탐험대 배치와 실제 전투가 동일 `COMBAT` 상태를 사용하므로 시작 버튼 후에도 같은 재생 위치를 이어 간다. 보스 BGM 및 기존 RUID별 조절값·개인 음량 설정·계정 데이터는 유지한다.

### 영역별 로드 격리 (2026-10-20)

리그·우편·전투 기록·목표 3영역과 핵심 7개 영역의 결정적 로드 오류는 원문을 유지하고 unavailable 상태로 격리한다. Registry의 LoadIsolation/LoadIsolationState callback은 PersistenceCompositionLogic이 연결하며, component 접근은 composition이 맡는다. 관련 UoW·직접 Store·bootstrap·자동/퇴장 저장과 로그인 훅을 차단한다. 목표 묶음의 shadow fallback과 공유 우편 수신 확인을 금지한다. 경제 getter에는 가짜 기본값을 제공하지 않으며, 안전한 표시 사본과 실제 변경 권한을 구분한다. [검증 범위와 남은 작업](Operations/Live_Release_Hardening.md)을 따른다.

미확정 계정 쓰기는 최초 문자열·실제 이전 값/부재 증거·참여 영역·요청 ID를 메모리에 동결한다. 전경의 반복 확인 대기를 제거하고 10→30→60→300초 간격으로 한 번씩 확인한다. timeout/exception 후의 이전 값 조회만으로 미저장을 확정하거나 쓰기를 취소하지 않는다. 개인 저장 확정은 `PersistenceWriteConfirmedEvent`, 그 뒤 공유 시장/연맹 정산 확정은 `PersistenceBusinessConfirmedEvent`로 구분한다. 연맹 공유 CAS 오류는 이미 확정한 기부 차감의 환불 근거가 아니며, 기존 DEBITED/GRANTED 영수증과 공유 지문으로 재진입한다. 시장은 계정 ACK 이후 공유 입찰·수령권 ACK만 실패해도 `DeferConfirmedMarketWork`가 기존 continuation을 등록한다(방출은 2026-10-21부터 공유 단계가 없다). 새 로그인에서는 `DiscoverSavedMarketContinuations`가 저장 세대와 일치하고 격리되지 않은 Resources·Characters·PendingJobs의 기존 의도·수령 pin·구형 방출 outbox(게시 없이 ACK)만 메모리에서 발견한다. 새 입찰·새 수령을 만들지 않으며 일반 계정의 이 발견 단계는 native I/O0이다. 신규 계정의 미확정 bootstrap은 최초 payload를 다시 계산하지 않고 확인 후 재로드한다. 기존 계정의 백업 지연은 아래 범위 복구를 사용한다. 현 단계는 호스트 검증이며 전체 배포 게이트·Maker 검증 완료를 뜻하지 않는다.

`PlayerBootstrapCommitSupportLogic`은 최종 물리 계정 문자열·quarantine·terminal artifact를 백업 전에 동결한다. `PersistenceRecoveryLogic`의 계획은 원본·사본 GUID 키·manifest 문자열과 진행 단계를 유지하며, 일시 오류만 기존 sparse timer에서 재개한다. 응답 불명 사본은 같은 private 키를 읽어 확인하고 같은 문자열만 재전송한다. 바이트 충돌·잘못된 원본은 보존 후 수리 대상으로 남기며 manifest가 확인되기 전에는 계정 트랜잭션을 제출하지 않는다. 기존 계정은 영향 물리 키와 업무 의존 영역만 보호한 채 독립 영역을 계속 사용한다. 확정 뒤 해당 문자열·세대를 대조해 자기 barrier만 해제하고 미실행 로그인 훅만 재개한다. 전체 재로드·다른 영역 dirty 초기화·다른 미확정 거래 해제는 하지 않는다. 신규 계정에는 부분 준비를 허용하지 않는다. 백업 DB 형식과 정상 경로의 IO 수는 유지하며 메모리 계획이 사라진 다음 로그인은 저장된 기존 형식과 manifest를 다시 검증한다.

2026-10-20의 핵심7영역·요청 예외·업무별 roll-forward·클라이언트 대기 복구는 **격리 브랜치 구현과 호스트 검증 중**이다. 요청 직전 메모리와 저장 완료 원문은 구분한다. 저장 전 예외를 처리할 때 앞선 dirty 진행까지 과거 저장본으로 되돌리지 않으며, native 저장·공유 부작용 이후에는 업무 영수증과 참여 물리 키를 확인한다. 유저별 정상 변동 비용 증가0·시장 서버 고정 예산·2초 최초 화면 반응·구버전 왕복·20개 플래그 교차 및 단일 배포 조건은 [런북](Operations/Release_Runbook.md)의 전체 게이트로 관리한다. 호스트 통과를 Maker·게시 환경 완료로 확대하지 않는다.

### 저장 해석 사전과 현재 콘텐츠 정의의 경계 (2026-10-20)

사용자 범위 축소에 따라 `ReleasedOwnedCatalogLogic`과 상세 정의 466행은 후보에서 제거했다. `GetOwned`/`GetOwnedSkill`/`GetOwnedUniqueSkill`은 현재 카탈로그와 현재 명시된 alias만 사용한다. 과거 전투 효과·성장 한도·가격·드롭 정의를 런타임 fallback으로 보충하지 않는다. 저장 압축 키의 의미를 유지하는 `PersistenceCodecAliasCatalogLogic`의 동결 7사전과 기존 ID·별칭 해석은 유지하며, 행 추가·삭제·재정렬이 기존 저장값을 다른 필드로 해석하게 만들지 않는다.

현재 정의가 없는 보유 스킬·장비, 현재 한도를 넘는 숙련도·잠재력·편성은 값을 삭제하거나 낮추지 않고 해당 영역을 unavailable로 보존한다. 캐릭터 preflight와 장비 참조 검사는 정규화 전에 실패하며, 장비의 저장된 효과를 현재 정의 대신 실행하지 않는다. 정상 current ID의 읽기·변경·저장은 유지한다. UoW/저장 수집의 `ReleasedOwnedWritePolicyLogic`은 과거 정의를 읽지 않는 current 증가 제한 정책으로 남는다. 전용 owned 재해석 플래그·복구 로직·주기 확인 포트는 제거했으며, 원래 P6의 새 규칙 shadow 관측과는 별개다. 추가 계정 DB IO·저장 필드는 없다. 실제 a23 호스트 왕복과 동결 코덱 검증을 Maker 전체 실행으로 확대하지 않는다.

P3 항목 단위 부분 저장은 2026-10-20 사용자 결정으로 이번 배포에서 제외하고 차기 업데이트로 분리했다. 이번 후보는 손상 영역의 전체 원문을 그대로 유지하며 해당 물리 키와 의존 업무의 쓰기를 차단한다. `PersistenceIsolatedReadViewLogic`의 표시용 안전 조회는 유지하지만, 그 조회 사본을 변경·저장에 사용하지 않는다. 정상 영역의 독립 저장과 기존 UoW/미확정 저장 복구는 유지한다. 부분 writer의 전용 제품 연결·파일·시험은 후보에서 제거했으며, 관련 과거 호스트 결과를 이번 배포의 검증 통과 수에 합산하지 않는다.

`GameRequestBridgeObservedResultLogic.RequestObservedResult`는 호출자 소유권·입력·호출 빈도를 확인한 뒤 원 요청의 메모리 결과만 읽는다. 계정 업무 큐나 새로운 저장에 종속시키지 않으며, 관측과 응답 전송 예외는 로컬 `pcall`로 제한한다. 기존 `ResilienceMetric` 포트의 `exception` capability로 요청 ID·단계·오류 타입·소스 위치만 보고하고 원 오류 문자열이나 계정 값은 전송하지 않는다. 보고 포트 부재·보고기 예외도 원 proof나 경제 상태를 바꾸지 않는다. 정상 추가 DataStorage 호출은 0이며, 실제 RPC/보고 composition을 실행한 호스트 회귀와 Maker 검증은 구분한다.

무응답 요청의 최종 답(2026-10-21): 서버는 변경 요청(`AuthorizeMutation`·운영 대기열·지원 문의)의 승인 결과를 브리지 메모리 장부(`NoteRequestAdmission`, 요청 ID 최대 1024개)에 남긴다. 조회 요청은 장부에 넣지 않는다. 한 번이라도 승인된 ID는 "시작 안 됨"으로 답하지 않으며, 승인된 행이 장부 한도로 밀려난 뒤에는 장부에 없는 ID를 알 수 없음(`Known=false`)으로 답한다. 승인 장부에 없거나 승인 전 거절만 있었던 ID는 대기열·진행 중 작업·미확정 쓰기·지원 문의 큐가 모두 비어 있을 때 `Known ok=false`(`REQUEST_NOT_STARTED` 또는 거절 코드)로 확정 답하고 그 ID를 봉인(fenced)한다. 봉인된 ID가 늦게 도착하면 업무 코드 전에 `REQUEST_FENCED`로 거절한다. 대기열 뒤에서 기다린 관측자는 큐가 비는 시점(`ResolveSilentWaiters`)에 답을 받는다. 완료 응답은 성공·실패 모두 후보가 되며, 성공은 모든 쓰기 단위가 확정일 때, 실패는 확정된 쓰기 단위와 미확정 쓰기·공유 계속 작업이 없고, 요청 중 `BlockUnsafeSaves`(복구 보류 거절·원자 저장 미확정·예외)로 쓰기 결과가 불명확해지지 않았을 때만 확정 결과로 게시한다. 클라이언트 의도 잠금(우편·이적시장·상점·튜토리얼·리그 상자·수동/자동 탐험·출정 진입·스킬 선택·외형·승급 성격·리그 정산 ACK)은 10초 무응답·불확실 응답·화면 재진입 때 이 최종 결과를 조회하며(같은 의도는 30초에 1회), `Known ok=false`와 `REQUEST_FENCED`는 재조회 없이 최종 실패로 잠금을 푼다. 알 수 없음·무응답 답은 읽기 예산과 별개로 30초마다 다시 묻는다. `SAVE_FAILED`를 포함한 코드와 상점의 커밋 후 예외·원자 저장 미확정 코드는 확정 실패가 아니라 불확실로 취급해 조회한다. 성공 답은 기존 쓰기 확인 경로와 같은 새 조회로 화면을 갱신한다. 어떤 경로도 원 변경 요청을 자동 재전송하지 않으며, 튜토리얼처럼 같은 ID 재전송이 원래 계약인 소유자만 승인 전 거절에 한해 재전송하며, 최종 결과 조회로 받은 "시작 안 됨"·`REQUEST_FENCED` 뒤에는 서버 상태로 멱등한 요청만 새 ID로 다시 보낸다.
