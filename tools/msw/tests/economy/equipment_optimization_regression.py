"""Execute authored optimization/equip methods; native catalog and persistence ports are explicit doubles."""
from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class EquipmentOptimizationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('EquipmentOptimizationLogic')
        self.h.load_class('PlayerInventorySupportLogic', {
            'BuildSimulateEquip', 'BuildApplyEquip', 'BuildApplyUnequip',
            'BuildApplySwapEquipment', 'EquipmentSlotField', 'FindEquippedOwner', 'HasPendingEngravingChoice',
            'BuildEquippedCombatBonuses', 'EnsureItemEngravingSockets'})
        self.h.load_class('PlayerInventoryComponent', {
            'OptimizeEquipment', 'Hydrate', 'GetData', 'CreateWorkingCopy', 'ReplaceData',
            'RestorePayload', 'IsValidEquippedItem', 'RepairEquipmentBindings', 'FindEquippedOwner'})
        self.h.load_class('SkillEquipmentApplicationLogic', {'OptimizeEquipment', 'EquipmentResult'})
        self.h.load_class('EquipmentCatalogLogic', {'ProjectCurrentItem', 'BuildInventoryItem', 'ApplyOption', 'ElementKey'})
        self.lua = self.h.lua
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CombatFormulaData.csv').open(encoding='utf-8-sig', newline='') as source:
            formula = {row['ruleId']: float(row['numberValue']) for row in csv.DictReader(source)}
        original_get = self.lua.globals()._CombatRuntimeCatalogLogic.GetInteger
        self.lua.globals()._CombatRuntimeCatalogLogic.GetInteger = lambda obj, key: formula[key] if key in formula else original_get(obj, key)
        self.lua.execute('''
            _MasterDataValueLogic = {CopyValue=function(_, x) return copy(x) end}
            _SkillCatalogCodecLogic = _MasterDataValueLogic
            _CombatRuntimeCatalogLogic.EnsureLoaded=function() return true end
            _SkillGrowthRuleCatalogLogic={GetEquipmentSlotLevelScore=function() return 73 end}
            _CombatSpatialCatalogLogic.GetWeaponRuleForTemplate=function() return nil end
            _CombatSpatialCatalogLogic.GetInteger=function() return 1000 end
            templates = {
                -- Weapons carry no fixed catalog options (ValidateCatalog rejects them); customization is engraving-only.
                blade={id='blade',slot='WEAPON',level=1,attack=100,damage_type='physical',range=1,options={}},
                robe={id='robe',slot='ARMOR',level=1,physical_reduction=.2,magic_reduction=.1,options={{op='STAT_FLAT',stat='vit',value=3}}},
                ring={id='ring',slot='ACCESSORY',level=1,options={{op='MAX_HP_FLAT',value=100},{op='ACTIVE_COOLDOWN_RATE',value=-.1}}}
            }
            _EquipmentCatalogLogic.Get=function(_, id) return copy(templates[id]) end
            hero={characterId='hero',baseName='A',level=10,equipmentVersion=1}
            other={characterId='other',baseName='B',level=10}
            function fixture()
                local item=_EquipmentCatalogLogic:BuildInventoryItem('blade','blade',false)
                return {schemaVersion=2,dataVersion=7,items={blade=item},equippedByCharacter={},stackables={}}
            end
            function equal(a,b)
                if type(a) ~= type(b) then return false end
                if type(a) ~= 'table' then return a==b end
                for k,v in pairs(a) do if not equal(v,b[k]) then return false end end
                for k,v in pairs(b) do if a[k]==nil then return false end end
                return true
            end
            opt, support = _EquipmentOptimizationLogic, _PlayerInventorySupportLogic
        ''')

    def test_permanent_owner_survives_unequip_serialization_and_retries(self):
        self.lua.execute('''
            local d=fixture()
            assert(opt:Apply(d,hero,'hero','blade',7,'one').mutated)
            assert(d.dataVersion==8 and d.items.blade.boundCharacterId=='')
            assert(opt:Apply(d,hero,'hero','blade',7,'one').ok)
            assert(not opt:Apply(d,hero,'hero','blade',8,'two').ok)
            assert(not opt:Apply(d,other,'other','blade',8,'three').ok)
            assert(support:BuildApplyEquip(d,hero,'hero','blade',8,'equip').ok)
            assert(support:BuildApplyUnequip(d,hero,'hero','WEAPON',9,'remove').ok)
            d=_HttpService:JSONDecode(_HttpService:JSONEncode(d))
            assert(d.items.blade.optimizedCharacterId=='hero' and d.items.blade.boundCharacterId=='')
            assert(support:BuildSimulateEquip(d,other,'other','blade').code=='ITEM_OPTIMIZED_TO_OTHER')
            assert(support:BuildApplyEquip(d,hero,'hero','blade',10,'again').ok)
        ''')

    def test_both_swap_directions_reject_before_any_mutation(self):
        self.lua.execute('''
            for _, optimized in ipairs({'blade','spare'}) do
                local d=fixture()
                d.items.spare=_EquipmentCatalogLogic:BuildInventoryItem('spare','blade',false)
                d.items.blade.boundCharacterId='hero'; d.items.spare.boundCharacterId='other'
                d.equippedByCharacter={hero={weapon='blade'},other={weapon='spare'}}
                d.items[optimized].optimizedCharacterId=optimized=='blade' and 'hero' or 'other'
                local before=_HttpService:JSONEncode(d)
                local result=support:BuildApplySwapEquipment(d,other,hero,'other','hero','blade',7,'swap')
                assert(result.code=='ITEM_OPTIMIZED_TO_OTHER' and not result.mutated)
                assert(_HttpService:JSONEncode(d)==before)
            end
        ''')

    def test_completed_optimization_replay_precedes_later_character_state(self):
        self.lua.execute('''
            local data=fixture()
            assert(opt:Apply(data,hero,'hero','blade',7,'original-action').mutated)
            local saved=_HttpService:JSONEncode(data)
            -- Ownership and the completed request stay on the item across reload and roster changes.
            for _, state in ipairs({'LOCKED','RETIRED','REMOVED'}) do
                local loaded=_HttpService:JSONDecode(saved)
                local loadedBefore=_HttpService:JSONEncode(loaded)
                local current=copy(hero)
                if state=='LOCKED' then current.runLockId='later-run'
                elseif state=='RETIRED' then current.retired=true
                else current=nil end
                local replay=opt:Apply(loaded,current,'hero','blade',7,'original-action')
                assert(replay.ok and not replay.mutated, 'completed replay rejected: '..state)
                assert(_HttpService:JSONEncode(loaded)==loadedBefore, 'receipt replay changed data: '..state)
                assert(equal(loaded,_HttpService:JSONDecode(saved)), 'saved fields changed: '..state)
                local fresh=opt:Apply(loaded,current,'hero','blade',8,'new-action')
                assert(not fresh.ok and not fresh.mutated, 'fresh request bypassed state: '..state)
                assert(_HttpService:JSONEncode(loaded)==loadedBefore)
            end
            local otherRequest=opt:Apply(data,other,'other','blade',8,'original-action')
            assert(not otherRequest.ok and not otherRequest.mutated)
            local unbound=_HttpService:JSONDecode(saved)
            unbound.items.blade.optimizationActionId=''
            assert(not opt:Apply(unbound,nil,'hero','blade',7,'').ok, 'empty receipt acknowledged')
        ''')

    def test_projection_is_noncompounding_and_excludes_secondary_and_engraving(self):
        self.lua.execute('''
            for _, id in ipairs({'blade','robe','ring'}) do
                local item=_EquipmentCatalogLogic:BuildInventoryItem(id,id,false)
                item.optimizedCharacterId='hero'
                item.engravingSockets={{occupied=true,optionType='STAT_STR',tier='T1',value=9}}
                local before=_HttpService:JSONEncode(item)
                local p=_EquipmentCatalogLogic:ProjectCurrentItem(item)
                local p2=_EquipmentCatalogLogic:ProjectCurrentItem(p)
                assert(equal(p,p2), "repeat "..id)
                assert(_HttpService:JSONEncode(item)==before and p.engravingSockets[1].value==9, "source "..id)
                -- str stays 0: the occupied STAT_STR engraving (9) is never folded into projected bonuses.
                if id=='blade' then assert(p.bonuses.attack==110 and p.bonuses.str==0,"blade "..tostring(p.bonuses.attack).." str "..tostring(p.bonuses.str)) end
                if id=='robe' then assert(p.bonuses.physicalReductionBp==2200 and p.bonuses.magicReductionBp==1100 and p.bonuses.vit==3) end
                if id=='ring' then assert(p.bonuses.maxHp==100 and p.bonuses.activeCooldownBp==-1000 and p.bonuses.optimizationMaxHpBp==1000 and opt:ApplyMaxHp(500,p.bonuses)==550) end
            end
        ''')

    def test_guards_and_load_repair(self):
        self.lua.execute('''
            local d=fixture()
            assert(opt:Apply(d,hero,'hero','blade',6,'stale').code=='VERSION_CONFLICT')
            local locked=copy(hero); locked.runLockId='run'
            assert(opt:Apply(d,locked,'hero','blade',7,'locked').code=='CHARACTER_RUN_LOCKED')
            d.items.blade.locked=true
            assert(opt:Apply(d,hero,'hero','blade',7,'locked').code=='ITEM_LOCKED')
            d.items.blade.locked=false; d.items.blade.optimizedCharacterId='hero'
            d.items.blade.boundCharacterId='other'; d.equippedByCharacter.other={weapon='blade'}
            assert(_PlayerInventoryComponent:RepairEquipmentBindings(d))
            assert(d.equippedByCharacter.other.weapon=='' and d.items.blade.boundCharacterId=='')
            assert(d.items.blade.optimizedCharacterId=='hero')
        ''')

    def test_binding_repair_preserves_owned_state_and_scales_with_inventory_once(self):
        self.lua.execute('''
            local policy = _InventoryEquipmentBindingPolicyLogic
            local function repair(size)
                local d=fixture()
                d.items.blade.boundCharacterId='stale-owner'
                d.items.blade.optimizedCharacterId='hero'
                d.items.blade.optimizationActionId='retained-receipt'
                d.items.blade.engravingSockets={{occupied=true,optionType='STAT_STR',tier='T1',value=9}}
                d.equippedByCharacter.hero={weapon='blade',armor='missing',accessory='blade'}
                d.equippedByCharacter.other={weapon='blade'}
                for n=1,size do
                    local id='stock-'..n
                    d.items[id]={kind='EQUIPMENT',slot='WEAPON',boundCharacterId='stale-owner',
                        optimizedCharacterId='hero',optimizationActionId='receipt-'..n,unknownOwnedField=n}
                end
                local traversals=0
                setmetatable(d.equippedByCharacter,{__pairs=function(slots)
                    traversals=traversals+1
                    return next,slots,nil
                end})
                assert(policy:RepairEquipmentBindings(d))
                local counted=traversals
                setmetatable(d.equippedByCharacter,nil)
                assert(d.equippedByCharacter.hero.weapon=='blade')
                assert(d.equippedByCharacter.hero.armor=='' and d.equippedByCharacter.hero.accessory=='')
                assert(d.equippedByCharacter.other.weapon=='')
                assert(d.items.blade.boundCharacterId=='hero')
                assert(d.items.blade.optimizedCharacterId=='hero'
                    and d.items.blade.optimizationActionId=='retained-receipt')
                assert(d.items.blade.engravingSockets[1].value==9)
                for n=1,size do
                    local item=d.items['stock-'..n]
                    assert(item.boundCharacterId=='' and item.optimizedCharacterId=='hero')
                    assert(item.optimizationActionId=='receipt-'..n and item.unknownOwnedField==n)
                end
                local before=_HttpService:JSONEncode(d)
                assert(not policy:RepairEquipmentBindings(d))
                assert(_HttpService:JSONEncode(d)==before)
                local restored=_HttpService:JSONDecode(before)
                local restoredBefore=_HttpService:JSONEncode(restored)
                assert(not policy:RepairEquipmentBindings(restored))
                assert(_HttpService:JSONEncode(restored)==restoredBefore)
                return counted
            end
            -- Adding unequipped stock must not add complete roster traversals during repair.
            assert(repair(400)==repair(200), 'binding repair rescans roster for each stock item')
        ''')

    def test_engraving_stat_and_power_queries_preserve_cached_owned_data(self):
        self.h.load_class('PlayerInventoryComponent', {
            'GetEquippedEngravingStats', 'GetEquippedEngravingPowerScore'})
        self.lua.execute('''
            -- Pure effect/power catalog port; socket normalization and cached inventory are authored methods.
            _SkillEconomyCatalogLogic={ResolveEngravingPower=function(_,option,tier)
                assert(option=='STAT_STR' and (tier=='T1' or tier=='T5'))
                return 77
            end,ResolveValue=function(_,option,tier)
                assert(option=='STAT_STR' and tier=='T5')
                return 21
            end}
            local d=fixture()
            d.items.blade.boundCharacterId='hero'
            d.items.blade.optimizedCharacterId='hero'
            d.items.blade.optimizationActionId='keep-receipt'
            -- Released sparse socket input requires optional-field supplementation for a read view.
            d.items.blade.engravingSockets={{optionType='STAT_STR',tier='T1',value='9'}}
            d.equippedByCharacter.hero={weapon='blade'}
            local inventory=_PlayerInventoryComponent
            inventory:Hydrate(_HttpService:JSONEncode(d))
            local raw=inventory.PayloadJson
            local cached=inventory:GetData()
            local before=_HttpService:JSONEncode(cached)
            for pass=1,2 do
                assert(inventory:GetEquippedEngravingStats('hero').str==9)
                assert(inventory:GetEquippedEngravingPowerScore('hero')==77)
                assert(inventory.PayloadJson==raw)
                assert(_HttpService:JSONEncode(cached)==before, 'query normalized authority in place')
                assert(inventory:GetData()==cached and cached.dataVersion==7)
            end
            inventory:Hydrate(raw)
            local reloaded=inventory:GetData()
            local reloadedBefore=_HttpService:JSONEncode(reloaded)
            assert(inventory:GetEquippedEngravingStats('hero').str==9)
            assert(inventory:GetEquippedEngravingPowerScore('hero')==77)
            assert(_HttpService:JSONEncode(reloaded)==reloadedBefore)
            -- Legacy single-engraving projection uses the same MID->T5 rule, retaining source fields.
            _SkillGrowthRuleCatalogLogic.IsGrowthStat=function(_,stat) assert(stat=='str'); return true end
            d.items.blade.engravingSockets=nil
            d.items.blade.engraving={stat='str',tier='MID',unknownLegacyField=55}
            inventory:Hydrate(_HttpService:JSONEncode(d))
            raw=inventory.PayloadJson;cached=inventory:GetData();before=_HttpService:JSONEncode(cached)
            assert(inventory:GetEquippedEngravingStats('hero').str==21)
            assert(inventory:GetEquippedEngravingPowerScore('hero')==77)
            assert(inventory.PayloadJson==raw and _HttpService:JSONEncode(cached)==before)
            assert(cached.items.blade.engraving.unknownLegacyField==55
                and cached.items.blade.engravingSockets==nil and cached.dataVersion==7)
        ''')

    def test_chaos_completion_keeps_normal_and_orphan_transition_contracts(self):
        self.h.load_class('PlayerInventoryComponent', {'ResolveChaosEngraving'})
        self.h.load_class('PlayerInventorySupportLogic', {'BuildResolveChaosEngraving'})
        self.lua.execute('''
            local inventory=_PlayerInventoryComponent
            for _,kind in ipairs({'OWNED','ORPHAN'}) do
                for _,choice in ipairs({'APPLY_CANDIDATE','KEEP_PREVIOUS'}) do
                    local d=fixture()
                    d.items.blade.engravingSockets={{socketIndex=1,optionType='STAT_STR',tier='T1',value=5,occupied=true}}
                    d.stackables.engraving_scroll_chaos_free=0
                    d.stackables.engraving_scroll_chaos=3
                    d.appliedOps={schemaVersion=1,['prepared-once']=true,['unrelated-receipt']=true}
                    d.pendingEngravingChoice={schemaVersion=1,token='held-token',itemInstanceId='blade',socketIndex=1,
                        prepareOperationId='prepared-once',costSnapshot={engraving_scroll_chaos_free=1},
                        previousSocket=copy(d.items.blade.engravingSockets[1]),
                        candidateSocket={socketIndex=1,optionType='STAT_STR',tier='T7',value=99,occupied=true}}
                    if kind=='ORPHAN' then d.items.blade=nil end
                    inventory:Hydrate(_HttpService:JSONEncode(d))
                    local raw=inventory.PayloadJson
                    local result=inventory:ResolveChaosEngraving('held-token',choice,7,'complete-once')
                    if kind=='ORPHAN' and choice=='APPLY_CANDIDATE' then
                        assert(not result.ok and result.code=='ITEM_NOT_FOUND' and not result.mutated)
                        assert(inventory.PayloadJson==raw)
                    else
                        assert(result.ok and result.mutated and result.version==8 and result.choice==choice)
                        assert(result.itemInstanceId=='blade')
                        local saved=inventory.PayloadJson
                        inventory:Hydrate(saved)
                        local loaded=inventory:GetData()
                        assert(loaded.dataVersion==8 and loaded.pendingEngravingChoice==nil)
                        assert(loaded.appliedOps['complete-once']==true and loaded.appliedOps['prepared-once']==true)
                        assert(loaded.appliedOps['unrelated-receipt']==true)
                        assert(loaded.stackables.engraving_scroll_chaos_free==0 and loaded.stackables.engraving_scroll_chaos==3)
                        if kind=='ORPHAN' then
                            assert(result.orphanCleared and not result.itemMutated and result.socket==nil)
                            assert(loaded.items.blade==nil)
                        else
                            assert(result.orphanCleared==nil and result.itemMutated==(choice=='APPLY_CANDIDATE'))
                            local value=choice=='APPLY_CANDIDATE' and 99 or 5
                            assert(result.socket.value==value and loaded.items.blade.engravingSockets[1].value==value)
                        end
                        local duplicate=inventory:ResolveChaosEngraving('held-token',choice,7,'complete-once')
                        assert(duplicate.ok and not duplicate.mutated and inventory.PayloadJson==saved)
                        local missing=inventory:ResolveChaosEngraving('wrong-token',choice,8,'new-completion')
                        assert(not missing.ok and missing.code=='CHAOS_CHOICE_NOT_FOUND')
                        assert(inventory.PayloadJson==saved)
                    end
                end
            end
        ''')

    def test_sparse_equipped_slots_do_not_hide_later_slot_stats_or_power(self):
        self.h.load_class('CombatElementKeyLogic', {'Normalize'})
        self.h.load_class('PlayerInventoryComponent', {
            'GetEquippedStatBonuses', 'GetEquippedEngravingStats',
            'GetEquippedEngravingPowerScore', 'GetEquippedCombatBonuses'})
        self.lua.execute('''
            _SkillEconomyCatalogLogic={ResolveEngravingPower=function(_,option,tier)
                assert(option=='STAT_STR' and tier=='T1');return 77
            end}
            for _,kind in ipairs({'ARMOR_ONLY','ACCESSORY_ONLY','WEAPON_AND_ACCESSORY'}) do
                local d=fixture()
                local id=kind=='ARMOR_ONLY' and 'robe' or 'ring'
                d.items[id]=_EquipmentCatalogLogic:BuildInventoryItem(id,id,false)
                d.items[id].boundCharacterId='hero'
                d.items[id].engravingSockets={{optionType='STAT_STR',tier='T1',value=9,occupied=true}}
                if kind=='ARMOR_ONLY' then d.equippedByCharacter.hero={armor=id}
                elseif kind=='ACCESSORY_ONLY' then d.equippedByCharacter.hero={accessory=id}
                else
                    d.items.blade.boundCharacterId='hero'
                    d.equippedByCharacter.hero={weapon='blade',accessory=id}
                end
                local inventory=_PlayerInventoryComponent
                inventory:Hydrate(_HttpService:JSONEncode(d))
                local raw=inventory.PayloadJson
                local cached=inventory:GetData()
                local before=_HttpService:JSONEncode(cached)
                assert(inventory:GetEquippedStatBonuses('hero').str==9, 'sparse slot hid stat bonus: '..kind)
                assert(inventory:GetEquippedEngravingStats('hero').str==9, 'sparse slot hid engraving stat: '..kind)
                assert(inventory:GetEquippedEngravingPowerScore('hero')==77, 'sparse slot hid engraving power: '..kind)
                local combat=inventory:GetEquippedCombatBonuses('hero')
                assert(combat.engravingPowerScore==77, 'sparse slot hid combat engraving: '..kind)
                assert(#combat.equipmentEntries==(kind=='WEAPON_AND_ACCESSORY' and 2 or 1))
                if kind=='ARMOR_ONLY' then assert(combat.physicalReductionBp==2000)
                else assert(combat.maxHp==100) end
                if kind=='WEAPON_AND_ACCESSORY' then assert(combat.attack==100) end
                assert(inventory.PayloadJson==raw and _HttpService:JSONEncode(cached)==before)
                inventory:Hydrate(raw)
                assert(inventory:GetEquippedEngravingPowerScore('hero')==77)
            end
        ''')

    def test_atomic_save_failure_rolls_back_and_retry_persists_once(self):
        self.lua.execute('''
            inventory=_PlayerInventoryComponent
            inventory:Hydrate(_HttpService:JSONEncode(fixture()))
            local originalCharacters=_HttpService:JSONEncode({schemaVersion=2,dataVersion=1,characters={hero}})
            characters={PayloadJson=originalCharacters, FindCharacter=function() return hero end,
                BumpEquipmentVersion=function(self)
                    local draft=_HttpService:JSONDecode(self.PayloadJson)
                    draft.dataVersion=draft.dataVersion+1
                    draft.characters[1].equipmentVersion=(draft.characters[1].equipmentVersion or 0)+1
                    self.PayloadJson=_HttpService:JSONEncode(draft)
                end,
                RestorePayload=function(self, value) self.PayloadJson=value end}
            coordinator={_T={},WriteInProgress=false,MarkDomainDirty=function() end}
            manager={LoadComplete=true,LoadSucceeded=true,MarkDomainsDirty=function() end}
            owner={GetComponent=function(_,name)
                if name=='script.PlayerInventoryComponent' then return inventory end
                if name=='script.CharacterDataComponent' then return characters end
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
            end}
            inventory.Entity=owner
            attempts=0; saveFails=true
            manager.SaveDomainsAtomicAndWait=function()
                attempts=attempts+1
                if saveFails then return false end
                saved=inventory.PayloadJson; return true
            end
            local original=inventory.PayloadJson
            local result=_SkillEquipmentApplicationLogic:OptimizeEquipment(owner,'hero','blade',7,'one')
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(inventory.PayloadJson==original and characters.PayloadJson==originalCharacters)
            saveFails=false
            local retried=_SkillEquipmentApplicationLogic:OptimizeEquipment(owner,'hero','blade',7,'one')
            assert(retried.ok, tostring(retried.code))
            inventory:Hydrate(saved)
            assert(_SkillEquipmentApplicationLogic:OptimizeEquipment(owner,'hero','blade',7,'one').ok)
            assert(attempts==2 and inventory:GetData().items.blade.optimizedCharacterId=='hero')
        ''')

    def test_virtualized_equipment_cell_clears_optimization_badge(self):
        self.h.load_class('ExpeditionMaintenancePresenterLogic', {'ApplyEquipmentGridTile'})
        self.lua.execute('''
            local mark={Enable=false}
            local content={SpriteGUIRendererComponent={}, GetChildByName=function(_,name)
                if name=='OptimizationBadge' then return mark end
            end}
            local root={GetChildByName=function(_,name) if name=='MotionContent' then return content end end}
            local button={Entity=root}
            _ItemGradePresentationLogic={ApplyItemStripe=function() end, ApplyItemStripeTrimmed=function() end, ApplySelectionRing=function() end}
            DataRef=function(x) return x end
            local render=_ExpeditionMaintenancePresenterLogic
            render:ApplyEquipmentGridTile(button,{visible=true,optimized=true,itemId='one'},{active='a',inactive='b'})
            assert(mark.Enable)
            render:ApplyEquipmentGridTile(button,{visible=true,optimized=false,itemId='two'},{active='a',inactive='b'})
            assert(not mark.Enable)
            mark.Enable=true
            render:ApplyEquipmentGridTile(button,nil,{active='a',inactive='b'})
            assert(not mark.Enable)
        ''')

    def test_accessory_health_reaches_final_combat_snapshot_once(self):
        self.h.load_class('CharacterDataSupportLogic', {'FinalizeCombatantCombatStats'})
        self.lua.execute('''
            local d=fixture()
            local ring=_EquipmentCatalogLogic:BuildInventoryItem('ring','ring',false)
            ring.optimizedCharacterId='hero'; ring.boundCharacterId='hero'
            d.items.ring=ring
            d.equippedByCharacter.hero={weapon='',armor='',accessory='ring'}
            local equipment=_PlayerInventorySupportLogic:BuildEquippedCombatBonuses(d,'hero')
            assert(equipment.maxHp==100 and equipment.optimizationMaxHpBp==1000)
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function(_,key)
                return _CombatRuntimeCatalogLogic:GetInteger(key) end}
            _CombatFormulaLogic={ComputeMaxHp=function() return 100 end,
                ComputeAttack=function() return 50 end,ComputeMagic=function() return 60 end}
            _PersonalityPolicyLogic={GetDefinition=function() return {} end,
                ClampPracticalStats=function(_,s) return s end,
                ApplyToCombatSnapshot=function(_,c,s) return s end}
            _CombatSkillCatalogLogic={ApplyEquippedPassives=function(_,s)
                s.maxHp=math.floor(s.maxHp*1.2); return s end}
            for i=1,2 do
                local s=_CharacterDataSupportLogic:FinalizeCombatantCombatStats(hero,{stats={sense=0}},equipment,{},100,10000,10000)
                assert(s.maxHp==264 and s.attack==50 and s.magic==60)
            end
            ring.boundCharacterId=''
            d.equippedByCharacter.hero.accessory=''
            equipment=_PlayerInventorySupportLogic:BuildEquippedCombatBonuses(d,'hero')
            assert((equipment.optimizationMaxHpBp or 0)==0)
        ''')

    def test_noble_aura_preserves_published_status_reduction_without_retired_sense_bonus(self):
        self.h.load_class('CharacterDataSupportLogic', {'FinalizeCombatantCombatStats'})
        self.h.load_class('PersonalityPolicyLogic', {'BuildPartyAdjustedSnapshots'})
        self.h.load_class('HeadlessCombatUnitTargetLogic', {'BuildPartyUnitDerivedCombatStats'})
        self.lua.execute('''
            -- Current authored 2026-10-06 balance: sense no longer contributes status reduction.
            assert(_CombatRuntimeCatalogLogic:GetInteger('SENSE_STATUS_MULTIPLIER')==0)
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function(_,key)
                return _CombatRuntimeCatalogLogic:GetInteger(key) end}
            _CharacterLifecycleCatalogLogic={GetPracticalStatCap=function() return 35 end}
            local personality=_PersonalityPolicyLogic
            personality.IsReady=true
            personality.GetDefinition=function() return {tag=''} end
            _CombatFormulaLogic={ComputeMaxHp=function() return 100 end,
                ComputeAttack=function() return 50 end,ComputeMagic=function() return 60 end}
            _CombatSkillCatalogLogic={ApplyEquippedPassives=function(_,s)
                s.statusReductionBp=100;return s end}
            local equipment={statusReductionBp=587}
            local native=_CharacterDataSupportLogic:FinalizeCombatantCombatStats(hero,
                {characterId='hero',stats={str=10,agi=10,int=10,vit=10,sense=10,luck=10},
                    equipmentBonuses=equipment},equipment,{},100,10000,10000)
            assert(native.statusReductionBp==687 and native.stats.sense==10)
            local leader=copy(native);leader.characterId='leader';leader.personalityTag='NOBLE'
            local roster=personality:BuildPartyAdjustedSnapshots({native,leader})
            local adjusted=roster[1]
            assert(adjusted.stats.sense==11 and adjusted.statusReductionBp==687)
            assert(roster[2].statusReductionBp==687 and roster[2].stats.sense==10)
            assert(native.stats.sense==10 and native.statusReductionBp==687)
            local consumer=_HeadlessCombatUnitTargetLogic
            local function derived(s)
                return consumer:BuildPartyUnitDerivedCombatStats(s,s.stats,s.equipmentBonuses,
                    {},1,10000,1,0,0,5000,30,15000).statusReductionBp
            end
            assert(derived(adjusted)==687,'consumer must not add equipment twice')
            assert(personality:BuildPartyAdjustedSnapshots(roster)[1].statusReductionBp==687)
            local leader2=copy(leader);leader2.characterId='leader2'
            assert(personality:BuildPartyAdjustedSnapshots({native,leader,leader2})[1].statusReductionBp==687)
            local capped=copy(native);capped.statusReductionBp=7990
            assert(personality:BuildPartyAdjustedSnapshots({capped,leader})[1].statusReductionBp==7990)
            capped.statusReductionBp=8010
            assert(personality:BuildPartyAdjustedSnapshots({capped,leader})[1].statusReductionBp==8000)
            capped.statusReductionBp=7990
            capped.stats.sense=35
            assert(personality:BuildPartyAdjustedSnapshots({capped,leader})[1].statusReductionBp==7990)
            local legacy=copy(native);legacy.statusReductionBp=nil
            local legacyAdjusted=personality:BuildPartyAdjustedSnapshots({legacy,leader})[1]
            assert(legacyAdjusted.statusReductionBp==nil and derived(legacyAdjusted)==587)
            assert(personality:BuildPartyAdjustedSnapshots({native})[1].statusReductionBp==687)
        ''')

    def test_cancel_preserves_other_dialogs_pending_item_kind(self):
        self.h.load_class('WarehouseItemDialogLogic', {'Back'})
        self.lua.execute('''
            local view=_WarehouseItemDialogLogic
            view.Control=function() return {EnabledInHierarchy=true} end
            for _, kind in ipairs({'OPTIMIZE','AWAKENING','MASTERY'}) do
                view.Stage='CONFIRM'; view.PendingKind=kind
                assert(view:Back() and view.Stage=='PICKER')
                assert(view.PendingKind==(kind=='OPTIMIZE' and '' or kind))
            end
        ''')


if __name__ == '__main__':
    unittest.main()
