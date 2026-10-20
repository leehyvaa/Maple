"""Owned unique skill in slot five: real roster, policy, snapshots and UI commands."""
import sys
import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/lifecycle'))
import unique_selection_inheritance_regression as existing
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class FifthSlotUniqueRegression(existing.UniqueSelectionInheritance):
    # Reuse the CSV-backed ports, not the parent's unrelated test methods.
    def setUp(self):
        super().setUp()
        self.h.load_class('UIRequestWaitLogic')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv').open(encoding='utf-8-sig', newline='') as stream:
            copy = {row['Key']: row['ko'] for row in csv.DictReader(stream)}
        self.lua.globals()._PresentationCopyCatalogLogic = self.lua.table_from({'Text': lambda _, key: copy[key]})
        source = (ROOT / 'RootDesk/MyDesk/Character/State/CharacterDataComponent.mlua').read_text(encoding='utf-8-sig')
        for name, params, body in method_bodies(source):
            if name == 'EquipFifthSlotUniqueSkill':
                names = ', '.join(p.strip().split()[-1] for p in params.split(','))
                body = lower_continue(lower_compound_assignments(body))
                self.lua.globals()._CharacterDataComponent[name] = self.lua.eval('function(self, ' + names + ')\n' + body + '\nend')
        self.lua.execute('''
            _SkillMasteryProgressPolicyLogic={ComputeSlotSwapRefundStones=function() return 7 end,
                GetStoneItemId=function() return 'mastery_stone' end}
            component=_CharacterDataComponent
            persisted={dataVersion=10,characters={character(4)}}
            catalog:NormalizeSelection(persisted.characters[1])
            persisted.characters[1].equippedUniqueSkillId='unique_v2_vitality_s1'
            component.CreateWorkingCopy=function() return _MasterDataValueLogic:CopyValue(persisted) end
            component.RestorePayload=function(self,raw) persisted=_HttpService:JSONDecode(raw) end
            function equip(id,version,action,busy)
                return component:EquipFifthSlotUniqueSkill('test-character',id,version,action,busy or false)
            end
        ''')

    def test_real_change_resets_mastery_but_same_skill_and_retry_keep_it(self):
        self.lua.execute('''
            local ch=persisted.characters[1]
            ch.skillSlots.slot5='old-monster'
            ch.skillSlotMetadata.slot5={skillId='old-monster',masteryLevel=4,masteryExp=90}
            local r=equip('unique_v2_vitality_s5',10,'first')
            assert(r.ok and r.mutated and r.refundStones==7 and r.version==11)
            ch=persisted.characters[1]
            assert(ch.skillSlots.slot5=='unique_v2_vitality_s5')
            assert(ch.skillSlotMetadata.slot5.source=='OWNED_UNIQUE')
            assert(ch.skillSlotMetadata.slot5.masteryLevel==1 and ch.skillSlotMetadata.slot5.masteryExp==0)
            assert(ch.equippedUniqueSkillId=='unique_v2_vitality_s1' and #catalog:GetUnlockedSkills(ch)==5)
            ch.skillSlotMetadata.slot5.masteryLevel=3 ch.skillSlotMetadata.slot5.masteryExp=21
            assert(not equip('unique_v2_vitality_s5',10,'first').mutated)
            assert(not equip('unique_v2_vitality_s5',11,'same').mutated)
            assert(persisted.characters[1].skillSlotMetadata.slot5.masteryLevel==3)
            assert(equip('unique_v2_vitality_s4',11,'next').mutated)
            assert(persisted.characters[1].skillSlotMetadata.slot5.masteryExp==0)
        ''')

    def test_owned_fifth_reselection_compares_legacy_inherited_stage_before_refund(self):
        self.lua.execute('''
            for _,case in ipairs({{'unique_v2_vitality',4,'unique_v2_vitality_s4',true},
                {'unique_v2_vitality_s4',4,'unique_v2_vitality_s4',true},
                {'unique_v2_vitality',2,'unique_v2_vitality_s4',false},
                {'unique_v2_vitality',4,'unique_v2_vitality_s3',false}}) do
                local ch=character(4) catalog:NormalizeSelection(ch)
                ch.equippedUniqueSkillId='unique_v2_vitality_s1'
                ch.skillSlots.slot5=case[1]
                ch.skillSlotMetadata.slot5={skillId=case[1],source='INHERITED',inheritedLevel=case[2],
                    originInstructorId='teacher',masteryLevel=7,masteryExp=90}
                persisted={dataVersion=10,characters={ch}}
                local before=_HttpService:JSONEncode(persisted)
                local r=equip(case[3],10,'same-stage')
                assert(r.ok and r.masteryPreserved==case[4],'wrong fifth-stage identity: '..case[1]..':'..case[2])
                if case[4] then
                    assert(not r.mutated and r.masteryRefundStones==0 and r.version==10)
                    assert(_HttpService:JSONEncode(persisted)==before,'same stage changed metadata or versions')
                    assert(not equip(case[3],10,'same-stage-retry').mutated)
                else
                    assert(r.mutated and r.masteryRefundStones==7 and r.version==11)
                    local meta=persisted.characters[1].skillSlotMetadata.slot5
                    assert(meta.source=='OWNED_UNIQUE' and meta.masteryLevel==1 and meta.masteryExp==0)
                end
            end
        ''')

    def test_fifth_refund_confirmation_uses_projected_entry_stage(self):
        self.h.load_class('SkillLoadoutUILogic', {'MasteryRefundConfirmation'})
        self.h.load_class('SkillRulePresentationLogic')
        self.h.load_class('SkillProjectionDomainLogic', {'ProjectedSkillId','SameProjectedSkill','SameProjectedSkillAtLevels',
            'PreviewMasteryRefundStones','MasteryRefundAmountText','MasteryRefundPolicyText'})
        self.lua.execute('''
            local v=_SkillLoadoutUILogic
            v.SelectedSlot=5 v.SelectedSkillId='unique_v2_vitality_s4'
            v.Snapshot={skillRules={masteryLevels={{level=1,requiredExp=100},{level=2,requiredExp=150}},
                masterySwapRefundBp=5000,masteryStoneExp=100,probabilityBpScale=10000}}
            v.Character=persisted.characters[1]
            v.Entries={} v.Entries[5]={skillId='unique_v2_vitality',level=4,masteryLevel=2,masteryExp=0}
            local preserved=_PresentationCopyCatalogLogic:Text('ui.skillmastery.same_skill')
            assert(v:MasteryRefundConfirmation()==preserved,'same legacy fourth stage offered destructive refund')
            v.Entries[5].level=2
            assert(v:MasteryRefundConfirmation()~=preserved,'different legacy stage preserved mastery')
            v.Entries[5].skillId='unique_v2_vitality_s4'
            assert(v:MasteryRefundConfirmation()==preserved,'exact fourth-stage ID obeyed irrelevant entry level')
        ''')

    def test_unowned_locked_busy_duplicate_and_stale_requests_leave_data_untouched(self):
        self.lua.execute('''
            assert(equip('unique_v2_frost_s2',10,'unowned').code=='UNIQUE_SKILL_INVALID')
            assert(equip('unique_v2_vitality_s1',10,'duplicate').code=='SKILL_DUPLICATE')
            assert(equip('unique_v2_vitality_s2',9,'stale').code=='VERSION_CONFLICT')
            assert(equip('unique_v2_vitality_s2',10,'busy',true).code=='CHARACTER_JOB_LOCKED')
            local ch=persisted.characters[1]
            ch.skillSlots.slot2='unique_v2_vitality'
            ch.skillSlotMetadata.slot2={source='INHERITED',inheritedLevel=2}
            assert(equip('unique_v2_vitality_s2',10,'alias-duplicate').code=='SKILL_DUPLICATE')
            ch.skillSlots.slot2='' ch.skillSlotMetadata.slot2=nil
            ch.promotion=3
            assert(equip('unique_v2_vitality_s2',10,'locked').code=='SKILL_SLOT_LOCKED')
            ch.promotion=4 ch.runLockId='run'
            assert(equip('unique_v2_vitality_s2',10,'run').code=='CHARACTER_RUN_LOCKED')
            assert(persisted.dataVersion==10 and (ch.skillSlots.slot5 or '')=='')
        ''')

    def test_dedicated_reselection_rejects_same_inherited_stage_in_general_slot(self):
        self.lua.execute('''
            local ch=character(4) catalog:NormalizeSelection(ch)
            ch.equippedUniqueSkillId='unique_v2_vitality_s1'
            ch.skillSlots.slot1='unique_v2_vitality'
            ch.skillSlotMetadata.slot1={skillId='unique_v2_vitality',source='INHERITED',
                inheritedLevel=4,masteryLevel=7,masteryExp=90}
            persisted={dataVersion=10,characters={ch}}
            local before=_HttpService:JSONEncode(persisted)
            local rejected=component:EquipUniqueSkill('test-character','unique_v2_vitality_s4',10,
                'native-collision',false)
            assert(not rejected.ok and rejected.code=='SKILL_DUPLICATE')
            assert(_HttpService:JSONEncode(persisted)==before,'duplicate changed roster or mastery')
            local accepted=component:EquipUniqueSkill('test-character','unique_v2_vitality_s3',10,
                'other-stage',false)
            assert(accepted.ok and accepted.mutated and persisted.dataVersion==11)
            assert(persisted.characters[1].skillSlotMetadata.slot1.masteryLevel==7)
            local settled=_HttpService:JSONEncode(persisted)
            local retry=component:EquipUniqueSkill('test-character','unique_v2_vitality_s3',10,
                'other-stage',false)
            assert(retry.ok and not retry.mutated and _HttpService:JSONEncode(persisted)==settled)
            for _,case in ipairs({{'slot2','frost'},{'slot3','vitality'},
                {'slot4','frost'}}) do
                local ch=character(4)
                ch.uniqueSkillId='unique_v2_'..case[2]
                catalog:NormalizeSelection(ch)
                ch.equippedUniqueSkillId='unique_v2_'..case[2]..'_s2'
                ch.skillSlots[case[1]]='unique_v2_'..case[2]
                ch.skillSlotMetadata[case[1]]={skillId=ch.skillSlots[case[1]],
                    source='INHERITED',inheritedLevel=1,masteryLevel=7,masteryExp=90}
                persisted={dataVersion=10,characters={ch}}
                local before=_HttpService:JSONEncode(persisted)
                local r=component:EquipUniqueSkill('test-character',
                    'unique_v2_'..case[2]..'_s1',10,'collision-'..case[1],false)
                assert(not r.ok and r.code=='SKILL_DUPLICATE',case[1])
                assert(_HttpService:JSONEncode(persisted)==before,case[1]..' changed state')
            end
            local different=character(4) catalog:NormalizeSelection(different)
            different.equippedUniqueSkillId='unique_v2_vitality_s2'
            different.skillSlots.slot2='unique_v2_frost'
            different.skillSlotMetadata.slot2={skillId='unique_v2_frost',source='INHERITED',
                inheritedLevel=1,masteryLevel=7,masteryExp=90}
            persisted={dataVersion=10,characters={different}}
            local unrelated=component:EquipUniqueSkill('test-character',
                'unique_v2_vitality_s1',10,'different-family',false)
            assert(unrelated.ok and unrelated.mutated and persisted.dataVersion==11,
                'same-stage skill from another family was rejected')
            assert(persisted.characters[1].skillSlotMetadata.slot2.masteryLevel==7)
        ''')

    def test_snapshot_and_public_freeze_include_fifth_stage_and_mask_locked_slot(self):
        self.lua.execute('''
            assert(equip('unique_v2_vitality_s5',10,'equip').ok)
            _CharacterDomainLogic={GetUnlockedSkillSlotCount=function(self,p) return p+1 end}
            _SkillGrowthRuleCatalogLogic.GetMasteryMaxLevel=function() return 5 end
            _SkillGrowthRuleCatalogLogic.GetPowerScore=function(self,kind,level) return tonumber(level) or 0 end
            _SkillGrowthRuleCatalogLogic.GetOwnedPowerScore=_SkillGrowthRuleCatalogLogic.GetPowerScore
            _SkillDefinitionCatalogLogic={GetSkill=function() return nil end}
            _SkillDefinitionCatalogLogic.GetOwnedSkill=_SkillDefinitionCatalogLogic.GetSkill
            _SnapshotMatchCatalogLogic={GetRuleInteger=function() return 10000 end}
            _AppearanceCodeLogic={EnsureCode=function() return {} end}
            local ch=persisted.characters[1]
            ch.skillSlotMetadata.slot5.masteryLevel=3
            local ctx=_CharacterDataSupportLogic:BuildCombatSkillSlotContext(ch)
            assert(ctx.ownedSlotUniqueSkillIds[1]=='unique_v2_vitality_s5' and ctx.skillMastery.slot5==3)
            local snap=_CharacterDataSupportLogic:BuildCombatantSnapshotCore(ch,{},ctx,10000)
            local public=_AsyncSnapshotLogic:ProjectPublicCombatant(snap,1)
            ctx.ownedSlotUniqueSkillIds[1]='changed'
            assert(public.ownedSlotUniqueSkillIds[1]=='unique_v2_vitality_s5')
            ch.promotion=3
            ctx=_CharacterDataSupportLogic:BuildCombatSkillSlotContext(ch)
            assert(#ctx.ownedSlotUniqueSkillIds==0 and ctx.skillMastery.slot5==1)
            assert(component:EquipUniqueSkill('test-character','unique_v2_vitality_s5',11,'dup',false).code=='SKILL_DUPLICATE')
        ''')

    def test_legacy_fifth_inheritance_blocks_same_dedicated_stage_in_server_and_ui(self):
        self.h.load_class('SkillLoadoutUILogic', {'CanChange','IsHeadquartersSkillEditParent','HasActiveJob'})
        self.lua.execute('''
            local ch=persisted.characters[1]
            ch.skillSlots.slot5='unique_v2_vitality'
            ch.skillSlotMetadata.slot5={skillId='unique_v2_vitality',source='INHERITED',inheritedLevel=4,
                masteryLevel=7,masteryExp=90}
            local before=_HttpService:JSONEncode(persisted)
            local view=_SkillLoadoutUILogic
            view.Character=ch view.CharacterId='test-character' view.ParentScreen='MANAGEMENT'
            view.Snapshot={pendingJobs={}} view.SelectedSlot=6 view.SelectedSkillId='unique_v2_vitality_s4'
            view.Entries={} view.Entries[6]={locked=false,isUnique=true}
            local r=component:EquipUniqueSkill('test-character','unique_v2_vitality_s4',10,'alias-duplicate',false)
            assert(not r.ok and r.code=='SKILL_DUPLICATE','server allowed fifth-slot legacy alias duplicate')
            assert(not view:CanChange(),'UI allowed dedicated stage already inherited in fifth slot')
            assert(_HttpService:JSONEncode(persisted)==before,'duplicate changed selection/mastery/version')
            view.SelectedSkillId='unique_v2_vitality_s3'
            assert(view:CanChange(),'distinct acquired stage was rejected')
            assert(component:EquipUniqueSkill('test-character','unique_v2_vitality_s3',10,'different-stage',false).ok)
            assert(persisted.dataVersion==11 and persisted.characters[1].equippedUniqueSkillId=='unique_v2_vitality_s3')
            local meta=persisted.characters[1].skillSlotMetadata.slot5
            assert(meta.masteryLevel==7 and meta.masteryExp==90 and meta.inheritedLevel==4)
        ''')

    def test_ui_fifth_candidates_mix_owned_uniques_with_stones_and_dispatch_free_selection(self):
        self.h.load_class('SkillLoadoutUILogic', {'BuildCandidates','CanChange','IsHeadquartersSkillEditParent','HasActiveJob','Apply',
            'DispatchPendingRequest','RetryPendingRequest'})
        self.lua.execute('''
            local view=_SkillLoadoutUILogic
            view.Character=persisted.characters[1] view.CharacterId='test-character'
            view.Snapshot={inventory={stackables={stone=2},dataVersion=8},characterDataVersion=10,
                skillRules={skillStoneOptions={{skillId='monster-demo',itemId='stone'}}},pendingJobs={}}
            view.SelectedSlot=5 view.ParentScreen='MEMBER_DETAIL' view.Entries={}
            view.Entries[5]={locked=false,isUnique=false,name='old'}
            view:BuildCandidates()
            assert(#view.Candidates==6 and view.Candidates[5].isOwnedUnique and view.Candidates[6].count==2)
            view.IsOpen=true view.PendingId='' view.SelectedSkillId='unique_v2_vitality_s5' view.Confirming=true
            view.Status=function() end view.Render=function() end
            _ExpeditionMaintenanceUILogic={TrackChildSkillMutation=function() end}
            _UIScreenStateLogic={CurrentScreen='MEMBER_DETAIL'}
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function() return {UI_REQUEST_TIMEOUT_SECONDS=12} end}
            _UserService={LocalPlayer={GetComponent=function() return {} end}}
            calls={}
            _GameRequestBridgeCharacterLogic={RequestEquipFifthSlotUniqueSkill=function(self,bridge,id,skill,version,action)
                table.insert(calls,{id=id,skill=skill,version=version}) end}
            assert(view:CanChange()) view:Apply()
            assert(#calls==1 and calls[1].skill==view.SelectedSkillId and calls[1].version==10)
            view.PendingId='' view.SelectedSkillId='unique_v2_vitality_s1'
            assert(not view:CanChange())
            view.SelectedSlot=1 view:BuildCandidates()
            assert(#view.Candidates==1 and not view.Candidates[1].isOwnedUnique)
        ''')

    def test_unique_to_monster_stone_resets_mastery_and_preserves_owned_history(self):
        self.h.load_class('PlayerInventorySupportLogic', {'BuildApplySkillStone'})
        self.lua.execute('''
            assert(equip('unique_v2_vitality_s5',10,'unique').ok)
            local ch=persisted.characters[1]
            ch.skillSlotMetadata.slot5.masteryLevel=4 ch.skillSlotMetadata.slot5.masteryExp=50
            _SkillDefinitionCatalogLogic={EnsureLoaded=function() return true end,
                CanonicalSkillId=function(self,id) return id=='monster-demo' and id or '' end,
                GetSkill=function(self,id) return id=='monster-demo' and {id=id,kind='ACTIVE',skillType='ACTIVE',grade='COMMON',requirements={}} or nil end,
                LegacyAlias=function() return '' end}
            _SkillDefinitionCatalogLogic.GetOwnedSkill=_SkillDefinitionCatalogLogic.GetSkill
            _SkillDefinitionCatalogLogic.CanonicalOwnedSkillId=_SkillDefinitionCatalogLogic.CanonicalSkillId
            _SkillGrowthRuleCatalogLogic={EnsureLoaded=function() return true end,
                GetMaximumSlotCount=function() return 5 end,GetUnlockedSlotCount=function() return 5 end,
                GetSlotPermission=function(self,i) return {activeAllowed=i%2==1,topAllowed=i==5} end,
                GetSystemNumber=function(self,key) return key=='MAX_EQUIPPED_ACTIVE' and 3 or 1 end}
            _SkillMasteryProgressPolicyLogic.CreditSwapRefund=function(self,stacks,character,slot)
                stacks.mastery_stone=(stacks.mastery_stone or 0)+7 return 7 end
            local inv={dataVersion=8,appliedOps={},stackables={['skill_stone.monster-demo']=2}}
            local r=_PlayerInventorySupportLogic:BuildApplySkillStone(inv,ch,'monster-demo','slot5',8,'monster',{})
            assert(r.ok and ch.skillSlots.slot5=='monster-demo')
            assert(ch.skillSlotMetadata.slot5.masteryLevel==1 and ch.skillSlotMetadata.slot5.masteryExp==0)
            assert(inv.stackables['skill_stone.monster-demo']==1 and inv.stackables.mastery_stone==7)
            assert(#catalog:GetUnlockedSkills(ch)==5)
            assert(equip('unique_v2_vitality_s5',11,'unique-again').ok)
            assert(persisted.characters[1].skillSlotMetadata.slot5.masteryLevel==1)
        ''')

    def test_application_commits_selection_and_refund_once_and_rolls_back_failure(self):
        self.h.load_class('SkillEquipmentApplicationLogic', {'FindCharacterInData','EquipFifthSlotUniqueSkill'})
        self.lua.execute('''
            local app=_SkillEquipmentApplicationLogic
            app.Result=function(self,owner,r) return r end
            inv={dataVersion=3,stackables={mastery_stone=2}}
            local inventory={CreateWorkingCopy=function() return _MasterDataValueLogic:CopyValue(inv) end,
                RestorePayload=function(self,raw) inv=_HttpService:JSONDecode(raw) end}
            local owner={GetComponent=function(self,name)
                if name=='script.CharacterDataComponent' then return component end
                if name=='script.PlayerInventoryComponent' then return inventory end
                return {HasActiveJobForCharacter=function() return false end}
            end}
            commits=0 failCommit=false
            local rollback=function(tx) persisted=tx.roster inv=tx.inventory end
            _PersistenceUnitOfWorkLogic={Begin=function() return {ok=true,
                roster=_MasterDataValueLogic:CopyValue(persisted),inventory=_MasterDataValueLogic:CopyValue(inv)} end,
                Rollback=function(self,tx) rollback(tx) end,
                Commit=function(self,tx)
                    commits=commits+1
                    if failCommit then rollback(tx) return {ok=false} end
                    return {ok=true}
                end}
            local ch=persisted.characters[1]
            ch.skillSlots.slot5='unique_v2_vitality'
            ch.skillSlotMetadata.slot5={skillId='unique_v2_vitality',source='INHERITED',inheritedLevel=5,
                masteryLevel=4,masteryExp=40}
            local before=_HttpService:JSONEncode(persisted)
            local same=app:EquipFifthSlotUniqueSkill(owner,'test-character','unique_v2_vitality_s5',10,'app-same')
            assert(same.ok and same.masteryPreserved and not same.mutated and same.masteryRefundStones==0)
            assert(commits==0 and inv.dataVersion==3 and inv.stackables.mastery_stone==2
                and _HttpService:JSONEncode(persisted)==before,'same stage committed a roster/refund change')
            ch.skillSlots.slot5='old'
            ch.skillSlotMetadata.slot5={skillId='old',masteryLevel=4,masteryExp=40}
            assert(app:EquipFifthSlotUniqueSkill(owner,'test-character','unique_v2_vitality_s5',10,'app-a').ok)
            assert(inv.stackables.mastery_stone==9 and commits==1)
            assert(app:EquipFifthSlotUniqueSkill(owner,'test-character','unique_v2_vitality_s5',10,'app-a').ok)
            assert(inv.stackables.mastery_stone==9 and commits==1)
            failCommit=true
            local r=app:EquipFifthSlotUniqueSkill(owner,'test-character','unique_v2_vitality_s4',11,'app-fail')
            assert(r.code=='SAVE_FAILED' and persisted.dataVersion==11 and inv.stackables.mastery_stone==9)
            assert(persisted.characters[1].skillSlots.slot5=='unique_v2_vitality_s5')
        ''')


# Inherit only the fixture setup rather than running its eight tests again.
for _name in tuple(vars(existing.UniqueSelectionInheritance)):
    if _name.startswith('test_'):
        setattr(FifthSlotUniqueRegression, _name, None)

if __name__ == '__main__':
    unittest.main(verbosity=2)
