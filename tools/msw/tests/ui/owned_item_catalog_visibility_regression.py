"""Owned materials and consumables stay visible without a special adapter."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class OwnedItemVisibility(unittest.TestCase):
    def test_empty_roster_builds_account_material_and_consumable_views(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceGrowthItemPolicyLogic", only={
            "BuildGrowthItemView", "AppendUnlistedOwnedSlots", "OwnedCount"})
        h.lua.execute("""
            local view=_ExpeditionMaintenanceGrowthItemPolicyLogic
            view.GetSkillRuleSnapshot=function()return {} end
            view.FindOwnedSkillStone=function()return "" end
            view.FindEngravingCandidate=function()return nil end
            view.AppendGrowthEngravingSlots=function()end
            view.AppendGrowthMaterialSlots=function()end
            view.DecorateGrowthSlots=function()end
            _ExpeditionMaintenanceRosterPolicyLogic={StackableCount=function(_,snapshot,id)
                return snapshot.stackables[id] or 0 end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            local catalog={entries={
                mat_new={itemId="mat_new",storageCategory="MATERIAL",quantitySource="STACKABLE",matchMode="EXACT"},
                potion_new={itemId="potion_new",storageCategory="CONSUMABLE",quantitySource="STACKABLE",matchMode="EXACT"},
                mastery_stone_b={itemId="mastery_stone_b",storageCategory="CONSUMABLE",quantitySource="STACKABLE",matchMode="EXACT"}}}
            _GrowthItemCatalogLogic={GetSnapshot=function()return catalog end}
            _ItemUseCatalogLogic={Resolve=function(_,id)
                if id=="mastery_stone_b" then return {useKind="MASTERY",enabled=true} end
                return {useKind="NONE",enabled=true}
            end}
            local snapshot={wallet={},stackables={mat_new=3,potion_new=2,mastery_stone_b=1}}
            local materials=view:BuildGrowthItemView(snapshot,nil,"","","MATERIAL")
            local consumables=view:BuildGrowthItemView(snapshot,nil,"","","CONSUMABLE")
            byCategory={materials=materials,consumables=consumables}
        """)
        result = h.lua.globals().byCategory
        self.assertEqual(len(list(result.materials.slots.values())), 1)
        self.assertEqual(result.materials.slots[1].itemId, "mat_new")
        self.assertEqual(result.materials.slots[1].count, 3)
        consumables = {slot.itemId: slot for slot in result.consumables.slots.values()}
        self.assertEqual(set(consumables), {"potion_new", "mastery_stone_b"})
        self.assertEqual(consumables["potion_new"].disabledReason, "USE_UNSUPPORTED")
        self.assertFalse(consumables["mastery_stone_b"].usable)

    def test_owned_rows_keep_use_reasons_and_ignore_empty_retired_items(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceGrowthItemPolicyLogic", only={"AppendUnlistedOwnedSlots", "OwnedCount"})
        h.load_class("PaidRandomConsumablePolicyLogic")
        h.load_class("InventoryOperationCatalogLogic", only={"IsRetiredUnusedMaterial","CanonicalTimeAcceleratorId","CanonicalEngravingScrollId"})
        h.load_class("GrowthItemCatalogLogic", only={"Resolve"})
        h.load_class("SkillMasteryUILogic", only={"Confirm", "Close", "TotalSpend"})
        h.lua.execute("""
            _PlayerInventorySupportLogic={CanonicalEngravingScrollId=function(_,id) return id end}
            _ExpeditionMaintenanceRosterPolicyLogic={StackableCount=function(self, snapshot, itemId)
                return snapshot.stackables[itemId] or 0
            end}
            _ItemUseCatalogLogic={Resolve=function(self, itemId)
                if itemId=="mat_new" then return {useKind="NONE", enabled=true} end
                if itemId=="potion_new" then return {useKind="NONE", enabled=true} end
                if itemId=="mastery_stone_b" then return {useKind="MASTERY", enabled=true} end
                return nil
            end}
            local slots={}
            local function push(entry) table.insert(slots, entry) end
            local catalog={entries={
                mat_new={itemId="mat_new", storageCategory="MATERIAL", quantitySource="STACKABLE", matchMode="EXACT"},
                potion_new={itemId="potion_new", storageCategory="CONSUMABLE", quantitySource="STACKABLE", matchMode="EXACT"},
                mastery_stone_b={itemId="mastery_stone_b", storageCategory="CONSUMABLE", quantitySource="STACKABLE", matchMode="EXACT"},
                retired_remedy={itemId="retired_remedy", storageCategory="CONSUMABLE", quantitySource="STACKABLE", matchMode="EXACT"},
            }}
            local snapshot={stackables={mat_new=3, potion_new=2, mastery_stone_b=1, retired_remedy=0}}
            _ExpeditionMaintenanceGrowthItemPolicyLogic:AppendUnlistedOwnedSlots(snapshot, catalog, "MATERIAL", false, slots, push)
            _ExpeditionMaintenanceGrowthItemPolicyLogic:AppendUnlistedOwnedSlots(snapshot, catalog, "CONSUMABLE", false, slots, push)
            local byId={}
            for _,slot in ipairs(slots) do byId[slot.itemId]=slot end
            materialId, materialCount = byId.mat_new.itemId, byId.mat_new.count
            potionReason, potionUsable = byId.potion_new.disabledReason, byId.potion_new.usable
            masteryUsable = byId.mastery_stone_b.usable
            listed = #slots
            local resolved=_GrowthItemCatalogLogic:Resolve({
                entries={},
                prefixes={
                    {itemId="skill_stone.", matchMode="PREFIX"},
                    {itemId="skill_stone.skill_monster_", matchMode="PREFIX"},
                },
            }, "skill_stone.skill_monster_mon_slime")
            longest = resolved.itemId
            local ui=_SkillMasteryUILogic
            ui.ItemId="mastery_stone_b"
            ui.RowViews=function() return {} end
            ui.TotalSpend=function() return 0 end
            ui.SetOpen=function() end
            requests=0
            _GameRequestBridgeCharacterLogic={RequestUseMasteryItem=function() requests=requests+1 end}
            ui:Confirm()
            ui:Close()
        """)
        self.assertEqual(h.lua.globals().materialId, "mat_new")
        self.assertEqual(h.lua.globals().materialCount, 3)
        self.assertEqual(h.lua.globals().potionReason, "USE_UNSUPPORTED")
        self.assertEqual(h.lua.globals().potionUsable, False)
        self.assertEqual(h.lua.globals().masteryUsable, False)
        self.assertEqual(h.lua.globals().listed, 3)
        self.assertEqual(h.lua.globals().longest, "skill_stone.skill_monster_")
        self.assertEqual(h.lua.globals().requests, 0)

    def test_new_material_and_consumable_round_trip_keeps_inventory_keys(self):
        h = create_harness()
        h.load_class("PersistencePayloadCacheLogic", only={"Resolve"})
        h.load_class("PlayerInventorySupportLogic", only={"ValidatePayload","GetPayloadCompatibilityCode"})
        h.load_class("PlayerInventoryComponent", only={
            "GetData", "CreateWorkingCopy", "RestorePayload", "ReplaceData", "ValidatePayload"})
        h.lua.execute("""
            -- 32926403c: payload validation resolves equipment references through the loaded current catalog.
            -- This payload holds stackables only, so no equipment template is ever looked up.
            _EquipmentCatalogLogic = {EnsureLoaded=function() return true end,
                GetOwned=function(_, id) error('unexpected equipment lookup ' .. tostring(id)) end}
            local inventory = _PlayerInventoryComponent
            local original = {
                schemaVersion=2, dataVersion=4, capacity=200,
                items={schemaVersion=1},
                equippedByCharacter={schemaVersion=1},
                stackables={schemaVersion=1, low_ore=4, mat_new=3, potion_new=2},
                growthDataVersion=1,
                appliedOps={schemaVersion=1},
                lastActionId="prior"
            }
            local function keysOf(value)
                local names = {}
                for key, _ in pairs(value) do table.insert(names, key) end
                table.sort(names)
                return table.concat(names, ",")
            end
            rootBefore = keysOf(original)
            stackBefore = keysOf(original.stackables)
            inventory:ReplaceData(original)
            local loaded = inventory:GetData()
            local draft = inventory:CreateWorkingCopy()
            inventory:ReplaceData(draft)
            local again = inventory:GetData()
            rootAfter = keysOf(again)
            stackAfter = keysOf(again.stackables)
            valid = inventory:ValidatePayload()
            amounts = {again.schemaVersion, again.dataVersion, again.capacity, again.growthDataVersion,
                again.lastActionId, again.stackables.low_ore, again.stackables.mat_new, again.stackables.potion_new,
                again.stackables.schemaVersion, loaded.stackables.mat_new, loaded.stackables.potion_new}
        """)
        g = h.lua.globals()
        self.assertEqual(g.rootBefore, g.rootAfter)
        self.assertEqual(g.stackBefore, g.stackAfter)
        self.assertNotIn("MATERIAL", g.rootAfter)
        self.assertNotIn("CONSUMABLE", g.rootAfter)
        self.assertTrue(g.valid)
        self.assertEqual(list(g.amounts.values()), [2, 4, 200, 1, "prior", 4, 3, 2, 1, 3, 2])

    def test_late_mastery_use_response_does_not_cover_another_screen(self):
        h = create_harness()
        h.load_class("SkillMasteryUILogic", only={"Close", "SetOpen", "ConsumeMasteryResult"})
        h.load_class("ExpeditionMaintenanceUILogic", only={"HandleChildSkillMutationResult"})
        h.load_class(
            "ExpeditionMaintenanceLifecycleSupportLogic",
            only={"SupportHandleCharacterActionResult"})
        load_authored_handler(h, "SkillMasteryUILogic", "OnSkillMasteryScreenState")
        load_authored_handler(h, "ExpeditionMaintenanceUILogic", "OnMaintenanceRequestResult")
        h.lua.execute("""
            _UIMotionLogic = { Cancel = function() end, Hide = function() end, Show = function() end }
            _UIScreenStateLogic = { CurrentScreen = "SHOP" }
            local ui = _SkillMasteryUILogic
            local root = { Enable = true, CanvasGroupComponent = { GroupAlpha = 1, Interactable = true } }
            ui.windowPanel = { Enable = true, Parent = root }
            ui.IsOpen = true
            ui.CharacterId = "hero-a"
            local row = { spendCount = 2 }
            ui.RowViews = function() return { row } end
            ui:OnSkillMasteryScreenState({ Topic = "SCREEN_STATE", Action = "CHANGED", PayloadJson = "" })
            local view = _ExpeditionMaintenanceUILogic
            view.ScreenRoot = { Enable = true }
            view.SelectedCharacterId = "hero-b"
            view.StatusText = { Text = "shop-copy" }
            loadCalls = 0
            view.Bridge = { RequestLoadCached = function() loadCalls = loadCalls + 1 end }
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function()
                    return { ok = true, code = "OK", messageKey = "", payloadJson = '{"characterId":"hero-a"}',
                        clientActionId = "ui-mastery-hero-a-late", currentVersion = 9 }
                end,
                DecodeObject = function() loadCalls = loadCalls + 1 return { characterId = "hero-a" } end
            }
            view:OnMaintenanceRequestResult({ Topic = "REQUEST_RESULT", Action = "UseMasteryItem", PayloadJson = "{}" })
            keptCharacter = view.SelectedCharacterId
            keptScreen = _UIScreenStateLogic.CurrentScreen
            keptText = view.StatusText.Text
            keptOpen = ui.IsOpen
            keptRoot = root.Enable
            keptSpend = row.spendCount
            keptMasteryCharacter = ui.CharacterId
        """)
        g = h.lua.globals()
        self.assertEqual(g.keptCharacter, "hero-b")
        self.assertEqual(g.keptScreen, "SHOP")
        self.assertEqual(g.keptText, "shop-copy")
        self.assertEqual(g.loadCalls, 0)
        self.assertFalse(g.keptOpen)
        self.assertFalse(g.keptRoot)
        self.assertEqual(g.keptSpend, 0)
        self.assertEqual(g.keptMasteryCharacter, "hero-a")

    def test_empty_roster_screen_lists_account_items_and_disables_character_use(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceInteractionSupportLogic", only={
            "Install", "GetContext", "SupportRender"})
        h.load_class("ExpeditionMaintenanceLifecycleSupportLogic", only={
            "Install", "GetContext", "SupportRenderGrowthItems"})
        h.load_class("WarehousePresentationLogic", only={"BrowseRows", "IsFilterChecked"})
        h.load_class("ExpeditionMaintenanceRosterPolicyLogic", only={"FindCharacter", "StackableCount"})
        h.load_class("ExpeditionMaintenanceGrowthItemPolicyLogic", only={
            "BuildGrowthItemView", "AppendUnlistedOwnedSlots", "AppendGrowthMaterialSlots",
            "AppendGrowthEngravingSlots", "DecorateGrowthSlots", "OwnedCount",
            "GetSkillRuleSnapshot", "FindOwnedSkillStone", "FindEngravingCandidate"})
        h.load_class("SlicedButtonPresentationLogic", only={"NormalizeEntity"})
        h.load_class("ExpeditionMaintenancePresenterLogic", only={
            "ApplyGrowthItems", "ApplyGrowthItemDetailCard"})
        h.load_class("ExpeditionMaintenanceGridPresenterLogic", only={
            "UpdateGrowth", "SupportGrowthSlotLayoutEquals"})
        h.load_class("ExpeditionMaintenanceActionControllerLogic", only={"UseSelectedGrowthSlot"})
        h.lua.execute("""
            _SkillStoneIconPresentationLogic={Clear=function() end, Apply=function() return false end}
            local policy = _ExpeditionMaintenanceGrowthItemPolicyLogic
            policy.FindAwakeningTier = function() return "" end
            policy.AppendGrowthAwakeningSlots = function() end
            policy.GradeLabel = function() return "" end
            _PresentationCopyCatalogLogic = { Text = function(_, key) return key end }
            _GrowthItemCatalogLogic = {
                GetSnapshot = function() return { entries = {
                    mat_new = { itemId = "mat_new", storageCategory = "MATERIAL", quantitySource = "STACKABLE", matchMode = "EXACT" },
                    potion_new = { itemId = "potion_new", storageCategory = "CONSUMABLE", quantitySource = "STACKABLE", matchMode = "EXACT" },
                    mastery_stone_b = { itemId = "mastery_stone_b", storageCategory = "CONSUMABLE", quantitySource = "STACKABLE", matchMode = "EXACT" },
                } } end,
                ItemName = function(_, _, itemId) return itemId end,
                ItemIconRuid = function() return "" end,
                ItemSortOrder = function() return 1 end,
                ResolveItemGrade = function() return "COMMON" end,
                GradeOrder = function() return 1 end,
                ItemStorageCategory = function(_, catalog, itemId) return catalog.entries[itemId].storageCategory end,
                ItemDescription = function() return "" end,
            }
            _ItemUseCatalogLogic = { Resolve = function(_, itemId)
                if itemId == "mastery_stone_b" then return { useKind = "MASTERY", enabled = true } end
                if itemId == "potion_new" or itemId == "mat_new" then return { useKind = "NONE", enabled = true } end
                return nil
            end }
            ImageType={Simple=0}
            Vector2=function(x,y)return{x=x,y=y}end
            local button = { Enable = true, Entity = { Enable = true, TextGUIRendererComponent = { Text = "use" },
                SpriteGUIRendererComponent={Type=0,ImageRUID={DataId='flat'}},UITransformComponent={} } }
            local detail={Enable=false,UITransformComponent={RectSize={x=400,y=650},anchoredPosition={x=530,y=0}}}
            local list={UITransformComponent={RectSize={x=1008,y=760},anchoredPosition={x=-265,y=-75}}}
            local iconBox,desc={UITransformComponent={}},{UITransformComponent={}}
            detail.Parent={GetChildByName=function()return list end}
            function detail:GetChildByName(name)
                if name=='UseActionButton' then return button.Entity end
                if name=='IconBox' then return iconBox end
                if name=='DescText' then return desc end
                return nil
            end
            local presenterView = {
                tooltipRoot = detail,
                tooltipNameText = { Text = "" },
                tooltipIcon = { Entity = { Enable = false }, ImageRUID = "" },
                useDetailText = { Text = "" },
                useActionButton = button,
                selectedSlotIndex = 1,
            }
            local view = {
                Snapshot = { characters = {}, inventory = { stackables = { mat_new = 3, potion_new = 2, mastery_stone_b = 1 } } },
                SelectedCharacterId = "", SelectedItemId = "", StorageCategory = "CONSUMABLE",
                SelectedGrowthSlotIndex = 1, CurrentTab = "GROWTH_ITEMS",
                CharacterAvatar = { Enable = true },
                GrowthItemSlot1 = { Entity = {} },
            }
            function view:FindCharacter()
                return _ExpeditionMaintenanceRosterPolicyLogic:FindCharacter(self.Snapshot, self.SelectedCharacterId)
            end
            function view:RenderGrowthItems()
                _ExpeditionMaintenanceLifecycleSupportLogic:SupportRenderGrowthItems("default")
            end
            function view:SelectGrowthSlot() end
            function view:BuildGrowthItemsPresenterView() return presenterView end
            local grid = _ExpeditionMaintenanceGridPresenterLogic
            function grid:SupportConfigureGrowthGrid(_, dto)
                gridConfigured = #(dto.slots or {})
                self.GrowthDto = dto
            end
            function grid:SupportBeginStorageReveal() return false end
            local maintContext = {
                ScreenRoot = view.ScreenRoot,
                GrowthItemSlot1 = view.GrowthItemSlot1,
                GetSnapshot = function() return view.Snapshot end,
                GetSelectedCharacterId = function() return view.SelectedCharacterId end,
                GetSelectedItemId = function() return view.SelectedItemId end,
                GetStorageCategory = function() return view.StorageCategory end,
                GetCurrentTab = function() return view.CurrentTab end,
                GetEquipmentBrowseSlot = function() return view.EquipmentBrowseSlot or "" end,
                GetItemIdsBySlot = function() return view.ItemIdsBySlot end,
                GetGrowthSlotDtos = function() return view.GrowthSlotDtos end,
                SetGrowthSlotDtos = function(value) view.GrowthSlotDtos = value end,
                GetSelectedGrowthSlotIndex = function() return view.SelectedGrowthSlotIndex end,
                SetSelectedGrowthSlotIndex = function(value) view.SelectedGrowthSlotIndex = value end,
                GetCharacterAvatar = function() return view.CharacterAvatar end,
                FindCharacter = function() return view:FindCharacter() end,
                RefreshRosterEntries = function() end,
                RenderGrowthItems = function() view:RenderGrowthItems() end,
                SelectGrowthSlot = function(index) view:SelectGrowthSlot(index) end,
                BuildGrowthItemsPresenterView = function() return view:BuildGrowthItemsPresenterView() end,
                SelectItem = function() end,
            }
            _ExpeditionMaintenanceInteractionSupportLogic:Install("default", maintContext)
            _ExpeditionMaintenanceLifecycleSupportLogic:Install("default", maintContext)
            _ExpeditionMaintenanceInteractionSupportLogic:SupportRender("default")
            assert(detail.UITransformComponent.RectSize.y==760 and detail.UITransformComponent.anchoredPosition.y==-75,'aligned warehouse detail')
            assert(button.Entity.SpriteGUIRendererComponent.Type==0,'whole button image')
            assert(button.Entity.UITransformComponent.anchoredPosition.y==-320,'bottom action position')
            assert(iconBox.UITransformComponent.anchoredPosition.y==215 and desc.UITransformComponent.anchoredPosition.y==25,'header-relative content')
            local slots = view.GrowthSlotDtos.slots
            local byId = {}
            for _, slot in ipairs(slots) do byId[slot.itemId] = slot end
            view.StorageCategory = "MATERIAL"
            view.GrowthSlotDtos = nil
            view:RenderGrowthItems()
            local materials = {}
            for _, slot in ipairs(view.GrowthSlotDtos.slots) do materials[slot.itemId] = slot.count end
            masteryReason = byId.mastery_stone_b.disabledReason
            masteryUsable = byId.mastery_stone_b.usable
            potionReason = byId.potion_new.disabledReason
            useEnabled = button.Enable
            listedConsumable = byId.potion_new.count
            listedMastery = byId.mastery_stone_b.count
            listedMaterial = materials.mat_new
            avatarEnabled = view.CharacterAvatar.Enable
            requests = 0
            _GameRequestBridgeCharacterLogic = { RequestUseMasteryItem = function() requests = requests + 1 end }
            local use = _ExpeditionMaintenanceActionControllerLogic:UseSelectedGrowthSlot(
                {}, view.Snapshot, nil, "", "", byId.mastery_stone_b, { Text = "" })
            useHandled = use.handled
        """)
        g = h.lua.globals()
        self.assertEqual(g.listedConsumable, 2)
        self.assertEqual(g.listedMastery, 1)
        self.assertEqual(g.listedMaterial, 3)
        self.assertGreater(g.gridConfigured, 0)
        self.assertEqual(g.potionReason, "USE_UNSUPPORTED")
        self.assertEqual(g.masteryReason, "CHARACTER_REQUIRED")
        self.assertFalse(g.masteryUsable)
        self.assertFalse(g.useEnabled)
        self.assertFalse(g.avatarEnabled)
        self.assertFalse(g.useHandled)
        self.assertEqual(g.requests, 0)


class MaintenanceBrowseSelection(unittest.TestCase):
    def test_white_frames_stay_visible_while_selection_contents_toggle(self):
        h = create_harness()
        h.load_class('MaintenanceDetailLayoutLogic', {'SetQuickContentVisible'})
        h.load_class('ExpeditionMaintenancePresenterLogic', {'ApplyGrowthItemDetailCard'})
        h.lua.execute('''
            local root={Enable=false,CanvasGroupComponent={GroupAlpha=0},SpriteGUIRendererComponent={Enable=true}}
            local controls={['Gallery/Quick']=root}
            for _,name in ipairs({'Avatar','Name','Info','AbilityRating','Radar','Detail'}) do
                controls['Gallery/Quick/'..name]={Enable=true,TextGUIRendererComponent={Text='old'},ButtonComponent={Enable=true}}
            end
            -- The running-promotion countdown (2026-10-16) hides with the selection and stops ticking.
            controls['Gallery/Quick/Promotion']={Enable=true}
            local layout=_MaintenanceDetailLayoutLogic
            layout._T={promotionRunning=true}; layout.Mode='GALLERY'
            layout.Control=function(_,path)return controls[path]end
            layout:SetQuickContentVisible(false)
            assert(root.Enable and root.CanvasGroupComponent.GroupAlpha==1 and root.SpriteGUIRendererComponent.Enable)
            assert(not controls['Gallery/Quick/Promotion'].Enable and layout._T.promotionRunning==false)
            assert(not controls['Gallery/Quick/Avatar'].Enable and not controls['Gallery/Quick/Radar'].Enable)
            assert(not controls['Gallery/Quick/Detail'].ButtonComponent.Enable and controls['Gallery/Quick/Name'].TextGUIRendererComponent.Text=='')
            layout:SetQuickContentVisible(true)
            assert(root.Enable and controls['Gallery/Quick/Radar'].Enable and controls['Gallery/Quick/Detail'].ButtonComponent.Enable)
            layout:SetQuickContentVisible(false);assert(root.Enable and not controls['Gallery/Quick/Radar'].Enable)

            local action={Enable=true,TextGUIRendererComponent={Text='use'}}
            local children={IconBox={Enable=true},DescText={Enable=true},UseActionButton=action}
            local storage={Enable=false,SpriteGUIRendererComponent={Enable=true},GetChildByName=function(_,n)return children[n]end}
            local view={tooltipRoot=storage,tooltipNameText={Text='old',Enable=true},useDetailText={Text='old'},
                useActionButton={Entity=action,Enable=true}}
            _SlicedButtonPresentationLogic={NormalizeEntity=function()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            local presenter=_ExpeditionMaintenancePresenterLogic
            presenter:ApplyGrowthItemDetailCard(view,nil)
            assert(storage.Enable and storage.SpriteGUIRendererComponent.Enable and not children.IconBox.Enable)
            assert(not action.Enable and not view.tooltipNameText.Enable and view.useDetailText.Text=='')
            presenter:ApplyGrowthItemDetailCard(view,{name='potion',detail='description',kind='CONSUMABLE',usable=true,count=1})
            assert(storage.Enable and children.IconBox.Enable and children.DescText.Enable and action.Enable)
            assert(view.tooltipNameText.Enable and view.tooltipNameText.Text=='potion')
            presenter:ApplyGrowthItemDetailCard(view,nil)
            assert(storage.Enable and not children.DescText.Enable and view.tooltipNameText.Text=='')
        ''')

    def test_snapshot_refresh_never_chooses_a_first_member_or_item(self):
        h = create_harness()
        h.load_class('ExpeditionMaintenanceRosterPolicyLogic', {'BuildDynamicSelections'})
        h.lua.execute('''
            local policy = _ExpeditionMaintenanceRosterPolicyLogic
            local snapshot = {characters={{characterId='a'},{characterId='b'},{characterId='retired',retired=true}},
                inventory={items={w={kind='EQUIPMENT',slot='WEAPON'},a={kind='EQUIPMENT',slot='ARMOR'}}}}
            for _,ids in ipairs({{'',''},{'missing','gone'},{'retired','gone'}}) do
                local dto=policy:BuildDynamicSelections(snapshot,ids[1],ids[2],'ARMOR')
                assert(#dto.characterIds==2 and #dto.itemIdsBySlot.WEAPON==1)
                assert(dto.selectedCharacterId=='' and dto.characterIndex==0 and dto.selectedItemId=='')
                assert(dto.selectedSlot=='ARMOR','browsing a category is not selecting an item')
            end
            local dto=policy:BuildDynamicSelections(snapshot,'b','w','ARMOR')
            assert(dto.selectedCharacterId=='b' and dto.characterIndex==2 and dto.selectedItemId=='w')
            assert(dto.selectedSlot=='WEAPON')
            snapshot.characters={};snapshot.inventory.items={}
            dto=policy:BuildDynamicSelections(snapshot,'b','w','WEAPON')
            assert(dto.selectedCharacterId=='' and dto.selectedItemId=='','removed selections clear')
        ''')

    def test_entry_and_tab_change_clear_details_but_same_tab_keeps_explicit_selection(self):
        h = create_harness()
        h.load_class('ExpeditionMaintenanceUILogic', {'ClearBrowseSelection','SelectTab','SelectEquipmentCategory'})
        h.lua.execute('''
            local view=_ExpeditionMaintenanceUILogic
            local quick={Enable=true}
            local clears, cancelled, hidden=0,0,0
            _UIProgressiveFillLogic={Cancel=function(_,owner) assert(owner=='MANAGEMENT_GALLERY');cancelled=cancelled+1 end}
            _MaintenanceDetailLayoutLogic={Mode='GALLERY',Control=function()return quick end,ArmGalleryReveal=function()end,
                HideGalleryShell=function()hidden=hidden+1 end,
                CancelMemberReveal=function()_UIProgressiveFillLogic:Cancel('MANAGEMENT_GALLERY')end,
                SetQuickContentVisible=function(_,visible)quick.Enable=true;quick.content=visible end}
            _ExpeditionMaintenancePresenterLogic={ApplyGrowthItemDetailCard=function(_,_,slot)assert(slot==nil);clears=clears+1 end}
            local warehouseHidden={WarehousePanels={Enable=true},WarehouseBrowse={Enable=true}}
            _WarehousePresentationLogic={RenderEquipmentDetail=function()end,
                Apply=function()for _,entity in pairs(warehouseHidden)do entity.Enable=false end end,
                Control=function(_,name)return warehouseHidden[name]end}
            _ExpeditionMaintenanceGridPresenterLogic={PrepareEquipmentReveal=function()end}
            _ExpeditionMaintenanceInteractionSupportLogic={SupportCancelEquipmentConfirm=function()end}
            _SupportDiagnosticLogic={ObserveTab=function()end}
            _UIScreenHistoryLogic={CaptureCurrent=function()end}
            _UIScreenStateLogic={CurrentScreen='MANAGEMENT'}
            view.BuildGrowthItemDetailPresenterView=function()return {} end
            view.Render=function()end
            view.CharacterTab={};view.InstructorTab={};view.CharacterRail={}
            view.CurrentTab='INSTRUCTOR';view.SelectedCharacterId='a';view.SelectedItemId='w'
            view.SelectedGrowthSlotIndex=2;view.GrowthSlotDtos={slots={{itemId='p'}}}
            view._T.characterRenderedSnapshot={};view._T.characterRenderedId='a'
            view:SelectTab('CHARACTER')
            assert(not warehouseHidden.WarehousePanels.Enable and not warehouseHidden.WarehouseBrowse.Enable)
            assert(view.SelectedCharacterId=='' and view.SelectedItemId=='' and view.SelectedGrowthSlotIndex==0)
            assert(view.GrowthSlotDtos==nil and view._T.characterRenderedSnapshot==nil and quick.Enable and not quick.content)
            assert(clears==1 and cancelled==1 and hidden==1)
            view.SelectedCharacterId='b';view:SelectTab('CHARACTER')
            assert(view.SelectedCharacterId=='b' and clears==1 and hidden==1,'same active tab is not a new visit')
            view:ClearBrowseSelection()
            assert(view.SelectedCharacterId=='' and clears==2)
            view.Snapshot={inventory={items={w={slot='WEAPON'},a={slot='ARMOR'}},
                equippedByCharacter={b={weapon='w',armor='a'}}}}
            view.ItemIdsBySlot={WEAPON={'w'},ARMOR={'a'}};view.EquipmentBrowseSlot='WEAPON'
            view:SelectEquipmentCategory('WEAPON');assert(view.SelectedItemId=='')
            view.SelectedItemId='w';view:SelectEquipmentCategory('WEAPON');assert(view.SelectedItemId=='w')
            view:SelectEquipmentCategory('ARMOR');assert(view.SelectedItemId=='','category change does not pick equipped item')
        ''')

    def test_growth_list_refresh_preserves_identity_only_after_a_click(self):
        h = create_harness()
        h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {'SupportRenderGrowthItems'})
        h.load_class('WarehousePresentationLogic', {'BrowseRows', 'IsFilterChecked'})
        h.load_class('ExpeditionMaintenanceUILogic', {'SelectGrowthSlot'})
        h.lua.execute('''
            local view=_ExpeditionMaintenanceUILogic
            local selected=0
			_GrowthItemCatalogLogic={ResolveItemGrade=function()return 'COMMON' end,GradeOrder=function()return 1 end}
            local nextSlots={{itemId='a',count=1},{itemId='b',count=1}}
            view.SelectedGrowthSlotIndex=0;view.CurrentTab='GROWTH_ITEMS'
            view.BuildGrowthItemDetailPresenterView=function()return {} end
            _ExpeditionMaintenancePresenterLogic={ApplyGrowthItems=function(_,dto)
                selected=dto.selectedSlotIndex end,
                ApplyGrowthItemDetailCard=function(_,_,slot)selected=slot.itemId end}
            _ExpeditionMaintenanceGrowthItemPolicyLogic={BuildGrowthItemView=function()return {slots=nextSlots} end}
            _ExpeditionMaintenanceGridPresenterLogic={UpdateGrowth=function()return true end,
                SupportRefreshGrowthGrid=function()end,GrowthFullRefreshCount=0}
            local ctx={GetSnapshot=function()return {} end,FindCharacter=function()return nil end,
                GetSelectedCharacterId=function()return '' end,GetSelectedItemId=function()return '' end,
                GetStorageCategory=function()return 'MATERIAL' end,GetCurrentTab=function()return 'GROWTH_ITEMS' end,
                GetGrowthSlotDtos=function()return view.GrowthSlotDtos end,SetGrowthSlotDtos=function(dto)view.GrowthSlotDtos=dto end,
                GetSelectedGrowthSlotIndex=function()return view.SelectedGrowthSlotIndex end,
                SetSelectedGrowthSlotIndex=function(i)view.SelectedGrowthSlotIndex=i end,
                GrowthItemSlot1={Entity={}},ScreenRoot={Enable=true},SelectGrowthSlot=function(i)view:SelectGrowthSlot(i)end,
                BuildGrowthItemsPresenterView=function()return {} end}
            local support=_ExpeditionMaintenanceLifecycleSupportLogic
            support.GetContext=function()return ctx end
            support:SupportRenderGrowthItems('default');assert(selected==0)
            view:SelectGrowthSlot(2);assert(selected=='b' and view.SelectedGrowthSlotIndex==2)
            view:SelectGrowthSlot(0);view:SelectGrowthSlot(99);assert(view.SelectedGrowthSlotIndex==2)
            nextSlots={{itemId='b',count=1},{itemId='a',count=1}}
            support:SupportRenderGrowthItems('default');assert(selected==1,'selected identity follows reordered list')
            nextSlots={{itemId='a',count=1}}
            support:SupportRenderGrowthItems('default');assert(selected==0,'removed selection does not choose another item')
        ''')

    def test_old_history_selections_are_ignored_on_return(self):
        h = create_harness()
        h.load_class('UIScreenHistoryExpeditionAdaptersLogic', {'ManagementAdapter'})
        h.lua.execute('''
            UITransformAxis={Vertical=1}
            local scroll={GetScrollNormalizedPosition=function()return 0.4 end,SetScrollNormalizedPosition=function()end}
            local function control()return {GridViewComponent=scroll}end
            _UIScreenHistoryStateLogic={Copy=function(_,v)return v end}
            _MaintenanceDetailLayoutLogic={Mode='GALLERY',Filter='ALL',SortIndex=1,Ascending=false,Page=1,Control=control}
            _MaintenanceInstructorLayoutLogic={Filter='ALL',Page=1,Ascending=false,Control=control}
            _WarehousePresentationLogic={IsWarehouse=function()return true end}
            local view={_T={},CurrentTab='EQUIPMENT',SelectedCharacterId='a',SelectedItemId='w',SelectedGrowthSlotIndex=1,
                SelectedSlot='WEAPON',StorageCategory='MATERIAL',SelectedInstructorId='',PolicyEditorMode='PRESET'}
            _ExpeditionMaintenanceUILogic=view
            function view:ClearBrowseSelection()self.SelectedCharacterId='';self.SelectedItemId='';self.SelectedGrowthSlotIndex=0 end
            function view:RefreshDynamicSelections()end
            function view:SelectTab(tab)self.CurrentTab=tab end
            function view:Render()end
            local adapter=_UIScreenHistoryExpeditionAdaptersLogic:ManagementAdapter()
            local state,location=adapter.capture()
            assert(state.character==nil and state.item==nil and state.growthSlot==nil)
            assert(location=='MANAGEMENT:WAREHOUSE')
            -- Old history entries still containing selections must also open empty.
            state.character='a';state.item='w';state.growthSlot=1
            assert(adapter.apply(state,{sameScreen=true}))
            assert(view.SelectedCharacterId=='' and view.SelectedItemId=='' and view.SelectedGrowthSlotIndex==0)
            assert(view.CurrentTab=='EQUIPMENT' and view.StorageCategory=='MATERIAL')
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
