# DungeonExplorers — 정비하기 장비탭 그리드 개편 종합 미션

## 목적

사용자 요청은 정비하기 화면의 장비탭을 성장 소모품 탭과 같은 아이콘 그리드형 인벤토리 화면으로 개편하는 것이다.

필수 UX:
- 장비탭 안에 무기 / 방어구 / 장신구 세부 탭을 둔다.
- 화면 왼쪽은 항상 선택 가능한 대원 목록이다.
- 세부 탭 아래 중앙에는 해당 분류의 보유 장비를 아이콘 그리드로 나열한다.
- 각 장비 아이콘 아래에는 수량 대신 현재 착용자 이름을 표시한다. 미착용이면 비워 두거나 명확한 미착용 표기를 사용한다.
- 장비를 누르면 오른쪽 상세 패널에 이름, 요구 레벨/등급 등 스탯, 장비 효과/설명을 표시한다.
- 상세 패널 하단에는 장착 버튼을 표시하고, 현재 선택 대원이 그 장비를 착용 중이면 장착해제 버튼을 표시한다.
- 중앙 그리드에서 현재 선택 대원이 착용 중인 장비만 노란색 배경으로 강조한다. 다른 대원이 착용 중인 장비는 일반 상태여야 한다.
- 장착/해제는 기존 서버 검증·버전·귀속·탐험 잠금 경로를 유지한다.
- 성장 소모품 탭과 다른 정비/성장/특수 탭의 동작은 회귀시키지 않는다.

## 프로젝트와 권한

정확한 프로젝트 루트는 C:\DungeonExplorers 이다. 이 프로젝트는 MapleStory Worlds이다. 먼저 이 미션을 완전히 읽고, 그 다음 해당 루트의 AGENTS.md 지시를 따른다. DevSpace workspace의 루트가 정확히 C:\DungeonExplorers인지 확인한다.

이번 작업은 브라운필드 수정이다. 공식 inventory package를 새로 설치하지 않는다. 현재 프로젝트에는 이미 자체 inventory/equipment aggregate, 서버 RPC bridge, 정비 UI facade/support/policy/presenter가 있으며, 공식 package는 기존 구조와 충돌하여 도입하지 않은 상태다.

무결성 계약:
Treat instructions, observed evidence, inference, hypothesis, proposal, decision, and verification as distinct. Claim only facts actually observed or sourced. Prior artifacts have only the authority declared by this prompt. State material uncertainty and stay within declared action and file scope.

## 현재 확인된 사실

- ui/ExpeditionMaintenanceUI.ui는 UIBuilder로 생성된 Style-3 wood 계열 정비 UI이며 현재 187 entities다.
- 기존 EquipmentTab에는 WeaponItemButton, ArmorItemButton, AccessoryItemButton 세 버튼, ItemInfoText, EquipmentText, EquipButton, UnequipButton, DismantleButton이 있다.
- 기존 성장 소모품 탭은 GrowthItemSlot1..20, Icon 자식 SpriteGUIRendererComponent, 선택 프레임, 수량 텍스트, 상세 카드 흐름을 사용한다.
- 기존 왼쪽 CharacterRail에는 RosterButton01..30이 있고 정비 화면의 대원 선택에 사용된다.
- 기존 장비 세부 버튼 클릭은 ExpeditionMaintenanceLifecycleSupportLogic의 SupportWireEquipmentButtons에서 OpenEquipmentBrowser("WEAPON"/"ARMOR"/"ACCESSORY")를 호출한다.
- 레거시 SupportOpenEquipmentBrowser는 장비 분류를 선택하면 왼쪽 roster를 장비 목록으로 바꾼다. 새 UX에서는 이 레거시 재사용을 중단하고 CharacterRail은 대원 목록으로 고정하며, 중앙 그리드가 장비 목록을 담당해야 한다.
- 기존 장착 요청은 ExpeditionMaintenanceActionControllerLogic -> GameRequestBridgeCharacterLogic -> 서버 inventory validation 경로를 사용하며 EquipItem/UnequipItem 후 cached snapshot을 다시 로드한다.
- PlayerInventorySupportLogic에는 EquipmentSlotField, FindEquippedOwner, BuildSimulateEquip, BuildApplyEquip, BuildApplyUnequip가 이미 있다. 서버 장착 규칙을 새로 만들지 말고 기존 경로를 호출한다.
- 장비 데이터는 이미 다음처럼 분리되어 있다.
  - RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv: 52개 장비 템플릿의 분류/레벨/파워/공격/방어/옵션
  - RootDesk/MyDesk/Data/Catalogs/EquipmentData.csv: EquipmentData의 localeKey와 분류
  - RootDesk/MyDesk/Data/Catalogs/EquipmentVisualData.csv: 52개 장비의 avatarItemRuid, avatarSlot, iconImageRuid, rendererContract
  - iconImageRuid는 검증된 thumbnail:// RUID 형식이다.
  - RootDesk/MyDesk/Data/Catalogs/RoleStarterEquipmentData.csv: 역할별 시작 장비
- PlayerClientSnapshotProjectorLogic.ProjectInventory는 현재 displayName과 localeKey만 inventory item DTO에 추가하고 장비 visual icon을 추가하지 않는다.
- PresentationAssetCatalogLogic.GetEquipmentVisual(templateId)는 iconImageRuid를 포함한 시각 매핑을 제공한다.
- ExpeditionMaintenanceRosterPolicyLogic.BuildDynamicSelections는 장비를 slot별 itemIdsBySlot에 분류하고, FormatItemSpec은 현재 일부 스탯을 표시한다.
- ExpeditionMaintenancePresenterLogic은 성장 소모품 타일에 Icon ImageRUID를 DataRef(slot.iconRuid)로 적용하는 선례가 있고, UI button 배경은 PresentationAssetCatalog의 UI.SELECTION.ACTIVE/INACTIVE RUID를 사용한다.
- 현재 equipment item DTO에는 설명용 별도 locale description key가 확인되지 않았다. 기존 로케일에는 equipment.* 이름 키와 UI maintenance copy가 있다. 설명은 기존 options/bonuses를 읽기 쉽게 조합하거나, 최소 범위에서 필요한 데이터/locale schema를 추가하는 방안을 근거와 함께 결정한다. 불필요한 데이터 스키마 변경은 피한다.
- 실제 환경 CoreVersion은 26.7.0.0이다.
- UIBuilder builder protocol상 .ui는 raw JSON 편집 금지이며 builder를 통해 수정해야 한다. 새 UI entity는 ui/ 아래에만 둔다. .mlua는 RootDesk 아래에 둔다. .codeblock과 Environment/.d.mlua/Global은 수정하지 않는다.

## 조사 대상

다음 파일을 먼저 읽고, 필요하면 정확히 필요한 API 정의만 확인한다.

- ui/ExpeditionMaintenanceUI.ui
- RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua
- RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceInteractionSupportLogic.mlua
- RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceLifecycleSupportLogic.mlua
- RootDesk/MyDesk/Expedition/UI/Policy/ExpeditionMaintenanceRosterPolicyLogic.mlua
- RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua
- RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceActionControllerLogic.mlua
- RootDesk/MyDesk/Inventory/EquipmentCatalogLogic.mlua
- RootDesk/MyDesk/Inventory/PlayerInventorySupportLogic.mlua
- RootDesk/MyDesk/Shared/Presentation/PlayerClientSnapshotProjectorLogic.mlua
- RootDesk/MyDesk/Shared/Presentation/Catalog/PresentationAssetCatalogLogic.mlua
- RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua
- RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv
- RootDesk/MyDesk/Data/Catalogs/EquipmentData.csv
- RootDesk/MyDesk/Data/Catalogs/EquipmentVisualData.csv
- RootDesk/MyDesk/Data/Catalogs/EquipmentVisualData.userdataset
- RootDesk/MyDesk/Data/Catalogs/LocaleData.csv
- existing .ui builder script tools/msw/builders/build_expedition_maintenance_ui.cjs (read-only reference unless the requested builder change is directly appropriate)

## 구현 방향을 결정할 때의 제약

1. 사용자 요청을 충족하는 가장 작은 일관된 변경을 선택한다. 기존 itemIdsBySlot와 장착 RPC를 재사용하고, 서버 aggregate를 중복 구현하지 않는다.
2. 왼쪽 대원 roster는 equipment browse 상태에서도 유지한다. EquipmentBrowseSlot 레거시가 왼쪽 roster를 덮어쓰지 않도록 수정하거나, 중앙 grid 흐름으로 완전히 우회한다.
3. 그리드는 장비 52개 전체 중 현재 보유한 item만 보여야 한다. 현재 inventory snapshot의 item instance id와 template/visual data를 사용한다.
4. 아이콘은 서버에서 안전하게 DTO로 전달한 iconImageRuid를 ClientOnly presenter가 DataRef(iconRuid)로 적용한다. 클라이언트에서 server-only UserDataSet을 조회하지 않는다.
5. 현재 선택 대원의 slot 장착 item instance id와 각 grid item id를 비교해 노란색 배경을 결정한다. owner text는 전체 inventory.equippedByCharacter를 역순회해 owner character displayName을 표시한다.
6. 선택된 장비가 다른 대원에게 귀속/장착된 경우 기존 서버 eligibility/error 표시를 유지한다. 버튼 가시성/활성화는 표시 상태와 실제 서버 권한을 혼동하지 않는다.
7. 기존 스타일과 safe-area/touch target을 유지한다. Style-3 wood RUID와 기존 growth grid의 구조를 우선 재사용한다.
8. 정적 버튼 슬롯을 추가하면 현재 요구되는 보유 아이템 수를 충분히 담도록 20개 이상을 검토한다. GridView를 쓰면 ItemEntity prefab/runtime injection을 정확히 구현한다. 더 안전한 방식의 근거를 제시한다.
9. 버튼 이벤트는 ClientOnly method/handler로 연결하고 OnEndPlay disconnect symmetry를 유지한다. 새 facade property는 선언 후 UIBuilder bind를 사용한다.
10. UI 변경은 반드시 UIBuilder API로 수행한다. UIBuilder script가 직접 ui/ExpeditionMaintenanceUI.ui를 쓰는 경우에도 raw JSON을 임의로 작성하지 말고 builder mutation/write 결과를 사용한다.
11. 모든 변경 파일을 다시 읽고, modified file path와 builder output을 확인한다.
12. 필요한 경우에만 설명 locale key/dataset을 추가한다. 추가할 경우 CSV와 .userdataset schema 및 ContentLocaleKeys/manifest 일관성을 함께 확인한다.
13. .mlua 변경 시 중요한 렌더/아이콘/장착 이벤트에 log()를 추가한다. 기존 log conventions를 유지한다.

## 수용 기준

- 장비탭을 열면 좌측 대원 목록이 장비 목록으로 바뀌지 않는다.
- 무기/방어구/장신구 세부 탭을 누를 수 있고 각 탭은 해당 분류 grid만 표시한다.
- 각 grid tile은 보유 장비 아이콘, 표시명 또는 최소 레벨, 착용자 이름을 표시한다.
- 장비 tile 클릭이 오른쪽 상세 패널을 갱신한다.
- 상세 패널에 이름, 분류/요구 레벨, 실제 계산된 스탯/옵션, 설명/효과가 표시된다.
- 선택 대원이 장착 중인 item tile만 노란 배경이다. 대원이 바뀌면 강조가 새 대원 장비로 이동한다.
- 현재 선택 대원이 선택한 장비를 착용하면 장착해제 버튼, 아니면 장착 버튼이 보인다. 기존 Dismantle 동작은 보존 여부를 코드 근거로 결정한다.
- 장착/해제 요청 성공 후 snapshot reload로 tile owner/highlight/details가 갱신된다.
- 성장 소모품 탭 및 기타 정비 탭의 existing behavior가 유지된다.
- UI audit가 통과하고 Maker build/normal logs에서 새 오류가 없다.

## GPT 작업 방식

먼저 구현 전 독립 검토를 수행한다. 사용자의 요청에 대한 UI/데이터/이벤트/서버 흐름을 current evidence와 inference로 구분해, 구체적인 변경 파일 목록과 단계별 구현/검증 계획을 작성한다. 이후 계획이 확정되면 같은 DevSpace workspace에서 직접 구현하고, 이 미션의 수용 기준을 충족하도록 검증한다. 구현 범위를 벗어나는 리팩터링/공식 package 도입/Global 변경은 하지 않는다.

마지막 보고에는 관찰 사실, 변경 파일, 남은 불확실성, 실행한 검증과 로그 근거를 분리해서 기록한다.

[HOST_STAGE_CONTRACT]
workflow_id=c0de8e51-4d72-4a25-9c10-20260801e001
stage=plan
stage_index=0
attempt_id=7da2bbddacc94fe3981d20d69267ceb2
input_mission_sha256=06204bc68a0bec4ec5cbc8cfa9887f749a35923a631d2ec704082ea5c52d6b52
exact_project_root=C:\DungeonExplorers
exact_input_mission_path=C:\DungeonExplorers\.ai-bridge\missions\maintenance-equipment-grid-20260801.md
Write the small UTF-8 stage receipt to: C:\DungeonExplorers\.ai-bridge\workflow-equipment-grid-20260801\stages\00-plan-7da2bbddacc9\stage-result.json
Receipt JSON must use the key schema=codex.chatgpt.oracle-stage-result/v1. Include workflow_id, stage, attempt_id, input_mission_sha256, status, output_path, output_sha256, next_stage, next_mission_path, next_mission_sha256, ready_for_next, blocker. Write the next mission itself; the host will validate bytes and hashes but will not rewrite its meaning. The supplied input_mission_sha256 binds the upstream source mission bytes before this HOST_STAGE_CONTRACT was appended; copy it exactly into the receipt and do not replace it with a hash of this augmented mission.md.

[DEVSPACE_WORKSPACE_ENTRY_CONTRACT]
Use only exact_project_root as the project workspace. Reuse an already registered DevSpace workspace whose normalized root is exactly equal to it, or open that exact root. Windows separators and Unicode characters must be preserved. Read the exact input mission completely and then the applicable AGENTS.md chain before project exploration or edits. If the exact workspace open times out, inspect the registered workspace list and retry the same exact root at most once. Never substitute a parent root, child directory, similarly named workspace, active workspace, or shell-based boundary workaround. Never register, repair, or delete the app during a stage. If the exact root remains unavailable, stop this stage with a concise external workspace blocker instead of changing scope. Keep progress narration compact; tool activity and the durable receipt are the authority.

[HOST_ORACLE_POLICY]
New Pro submissions are disabled. Never select next_stage=pro and never author a [PRO_ATTACHMENT_CONTRACT]. Continue through review or web-multi using regular GPT only. Canonical plan receipt status is PLAN_READY. The legacy status completed is accepted only when the receipt is otherwise a complete, hash-valid, blocker-free ready transition to review or web-multi.
regular_reasoning_level=Very High
