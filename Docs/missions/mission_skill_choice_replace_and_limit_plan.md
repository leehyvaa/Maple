# Mission: SkillChoiceUI Layout Overhaul, Replace Confirmation, and Active Skill Limit Feedback Plan

## Metadata
- **Mode**: Plan (계획 모드)
- **Target**: `SkillChoiceUI.ui`, `SkillChoiceUILogic.mlua`, `build_skill_choice_ui.cjs`, and related locale catalogs
- **Context**: MapleStory Worlds (MSW) client-server architecture

## User Request
"스킬교체할떄 진짜 교체하겠냐고 알림떠야해 지금은 바로 교체되어버림, 액티브 스킬 2개 보유한 상태에서 새로 액티브스킬 다른 슬롯에 배우려고 할때 지금 제대로 락이 걸리긴 하는데 유저에게 알림창이 전달이 안되고 있음. 알림창으로 액티브 스킬을 두개만 장착이 가능합니다. 라고 알려줘야해, 그리고 스킬 배우는 창에서 지금 ui위치들이 엄청 이상해 서로 겹치고 글자랑 버튼이 겹치고 하여튼 보기 난해하다 해야할까 위치들도 조정해"

---

## Background & Observed Codebase Architecture

1. **SkillChoice UI (`SkillChoiceUI.ui` & `build_skill_choice_ui.cjs`)**:
   - `build_skill_choice_ui.cjs` builds `ui/SkillChoiceUI.ui` and injects UUID bindings into `SkillChoiceUILogic.mlua`.
   - The current UI layout mixes absolute/relative positions causing sibling rect overlaps:
     - `GuideText`, `GeneralButton`, `InheritedButton`, `SelectedText`, `Slot1..5 Label & Button`, `RejectButton`, and `StatusText`.
     - Window size is 1420x800, body size is 1240x620.
   - Currently, there is NO confirmation popup/dialog entity inside `SkillChoiceUI.ui` for skill replacement.

2. **Skill Replacement Behavior (`SkillChoiceUILogic.mlua`)**:
   - When in `SkillStep == "SLOT"`, clicking any unlocked slot button immediately executes `SubmitSkillMode(slot)` which dispatches `_GameRequestBridgeCharacterLogic:RequestResolveSkillChoice(bridge, self.CharacterId, self.OfferId, self.SelectedSkillId, slot, true, ...)`.
   - If that slot already has a skill, it replaces it instantly without asking the user.

3. **Active Skill Limit (Max 2 Active Skills)**:
   - System rule: `MAX_EQUIPPED_ACTIVE = 2`.
   - When a character already has 2 active skills equipped:
     - If the player tries to learn a new active skill into an empty slot (or a slot holding a passive skill), the total active skill count would become 3, which violates `ACTIVE_SKILL_LIMIT`.
     - If replacing an existing active skill slot with a new active skill, total active count remains 2 (allowed).
     - Server rejects with `ACTIVE_SKILL_LIMIT`, and `OnSkillChoiceRequestResult` currently just sets `StatusText.Text = "요청 실패: ACTIVE_SKILL_LIMIT"` or fails silently without a clear user modal/alert.
     - On client side, `SkillChoiceUILogic` should either detect this condition before submission or upon slot click, showing a clear notification: `"액티브 스킬은 최대 2개까지만 장착할 수 있습니다."`.

---

## Required Planning Items

Please construct a comprehensive, clean, and step-by-step implementation plan for:

1. **UI Layout Restructuring (`build_skill_choice_ui.cjs` & `SkillChoiceUI.ui`)**:
   - Redesign the layout hierarchy of `SkillChoiceUI.ui` so there is zero overlap between elements.
   - Clarify vertical and horizontal distribution:
     - Header area (Title, CloseButton)
     - Top Guide / Status area
     - Candidate selection section (GeneralButton, InheritedButton)
     - Current selection info / instructions (`SelectedText`)
     - Equipped Slot Grid (Slot 1..5 Labels and Slot Buttons with clean card/button styling)
     - Bottom Action Bar (`RejectButton` / `StatusText`)
   - Add a clean modal sub-panel / confirmation popup (`ReplaceConfirmPopup` or `SkillConfirmPopup` with `Title`, `MessageText`, `ConfirmButton`, `CancelButton`) inside `SkillChoiceUI.ui` or clean flow.

2. **Skill Replacement Confirmation Flow (`SkillChoiceUILogic.mlua`)**:
   - When clicking an occupied slot in `SLOT` step:
     - Instead of immediately submitting, check if slot is occupied (`existingSkillId ~= ""`).
     - If occupied and different from `SelectedSkillId`, open confirmation popup displaying:
       - Example: `"[기존 스킬명] 스킬을 [새 스킬명](으)로 교체하시겠습니까?"`
       - Buttons: `확인 (교체)` / `취소`
     - If confirmed, execute `SubmitSkillMode(slot)`. If canceled, close confirmation popup and stay in `SLOT` step.
     - If slot is empty, directly learn (or prompt according to standard UX).

3. **Active Skill Limit Validation & User Notification**:
   - Check if `SelectedSkillId` is an `ACTIVE` skill.
   - Count current equipped active skills in `self.CharacterSkillSlots`.
   - If current active count >= 2, and the target slot does NOT already contain an active skill (i.e. empty slot or passive skill slot):
     - Block replacement/learning and display clear alert/toast/popup:
       `"액티브 스킬은 최대 2개까지만 장착할 수 있습니다."`
   - Handle server error response gracefully in `OnSkillChoiceRequestResult` mapping `ACTIVE_SKILL_LIMIT` to the localized string.

4. **Locale Keys & Dataset Synchronization**:
   - Identify required new/updated locale keys (`ui.skillchoice.*`) for replacement confirm title, message format, active skill limit message, and button texts in `LocaleCharacterData.csv` / `ContentLocaleKeys.csv`.
   - Ensure dataset cardinality and partition sync scripts run cleanly.

5. **Verification & Testing Protocol**:
   - MSW Maker play mode verification steps, including UI layout visual checks, active skill limit check with notification, and skill replacement confirmation dialog test.
