"""Execute authored growth/choice/UI code on released-format copies; never write live storage."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import level_up_monster_skill_regression as catalog_fixture
from mlua_test_harness import ROOT, lower_compound_assignments, lower_continue


class IndependentLevelUpSkills(unittest.TestCase):
    def setUp(self):
        fixture = catalog_fixture.LevelUpMonsterSkills()
        fixture.setUp()
        self.h = fixture.h
        self.lua = self.h.lua
        self.h.load_class('CharacterDomainLogic', {'BackfillCharacterPendingLevelUps'})
        self.h.load_class('SkillMasteryProgressPolicyLogic')
        self.h.load_class('FixedPointMathLogic')
        self.lua.execute('''
            _CharacterDomainLogic.NormalizeCharacter=function(_,ch)return ch end
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,ch)return ch end}
            _GrowthPolicyRulesLogic={ResolvePolicy=function()return {primary={},secondary={}} end,
                BuildProbabilityTable=function()return {} end}
            _CharacterProgressionRepositoryLogic={EnsureLoaded=function()return true end,
                GetLevelGrowth=function()return {generalSkillChance=20} end,
                GetGrowthPolicy=function()return {} end}
            function growthCharacter()
                local ch=character(2)
                ch.characterId='new-member';ch.level=6;ch.ability=0;ch.potential=0
                ch.pendingLevelUps={schemaVersion=1,count=1,offersById={schemaVersion=1,
                    one={offerId='one',level=6,state='PENDING'}}}
                return ch
            end
        ''')

    def runlua(self, source):
        return self.lua.execute(source)

    def require_msw_serializable_tables(self):
        # Model the native empty-table rejection, rather than Python JSON's permissive arrays.
        self.runlua('''
            local encode=_HttpService.JSONEncode
            local function inspect(value,path)
                if type(value)~='table' then return end
                assert(next(value)~=nil,'LuaTableToJsonType.UnknownType at '..path)
                for key,child in pairs(value)do inspect(child,path..'.'..tostring(key))end
            end
            _HttpService.JSONEncode=function(owner,value)
                inspect(value,'Characters');return encode(owner,value)
            end
        ''')

    def legacy(self, schema=2):
        data = json.loads((ROOT / 'tools/msw/fixtures/level_up_skill_choice_legacy.json').read_text(encoding='utf-8'))
        data['schemaVersion'] = schema
        self.lua.globals().legacyRaw = json.dumps(data, ensure_ascii=False)
        self.runlua("data=_HttpService:JSONDecode(legacyRaw); ch=data.characters[1]; oid='settlement-old:experience:legacy-growth-member:6'")
        return data

    def test_new_levelups_never_roll_monster_skills_or_change_saved_failure_streak(self):
        self.runlua('''
            for promotion=0,4 do
                for level=2,50 do
                    for _,streak in ipairs({0,2,3,100}) do
                        local ch=growthCharacter();ch.promotion=promotion;ch.level=level
                        ch.skillFailStreak=streak;ch.pendingLevelUps.offersById.one.level=level
                        local r=_GrowthLogic:ResolvePendingOffer(ch,{},'one','BALANCED',level*97+streak)
                        assert(r.ok and #(r.result.generalSkillCandidates or {})==0)
                        assert(r.result.generalSkillId=='' and r.result.generalSkillId2=='' and r.result.inheritedSkillId=='')
                        assert(not r.result.requiresSkillChoice and ch.pendingLevelUps.count==0)
                        assert(ch.pendingLevelUps.offersById.one.state=='RESOLVED' and ch.skillFailStreak==streak)
                    end
                end
            end
        ''')

    def test_teacher_is_the_only_new_skill_offer_and_can_be_equipped(self):
        self.runlua('''
            local ch=growthCharacter();ch.instructorId='teacher'
            _GrowthLogic.InheritedSkillChance=function()return 10000 end
            local life={instructors={teacher={inheritedSkillId='unique_v2_vitality',inheritedSkillLevel=4}}}
            local r=_GrowthLogic:ResolvePendingOffer(ch,life,'one','BALANCED',33)
            assert(r.ok and ch.pendingLevelUps.count==1)
            local offer=ch.pendingLevelUps.offersById.one
            assert(offer.state=='SKILL_CHOICE' and offer.skillAcquisitionSource=='INHERITED')
            assert(offer.result.generalSkillId=='' and offer.result.generalSkillCandidates==nil)
            assert(ch.pendingLevelUps.offersById['one:inherited']==nil)
            local slot='slot3'
            local accepted=_GrowthChoiceLogic:ResolveSkillChoice(ch,'one','unique_v2_vitality',slot,false)
            assert(accepted.ok,accepted.code)
            assert(ch.pendingLevelUps.count==0 and ch.skillSlots.slot1=='')
            assert(ch.skillSlots[slot]=='unique_v2_vitality')
            assert(ch.skillSlotMetadata[slot].source=='INHERITED')
        ''')

    def test_new_inheritance_publishes_and_reloads_with_strict_msw_json(self):
        self.h.load_class('CharacterDataComponent', {'ReplaceData', 'RestorePayload'})
        self.require_msw_serializable_tables()
        self.runlua('''
            _GrowthLogic.InheritedSkillChance=function()return 10000 end
            _GrowthPolicyRulesLogic.BuildProbabilityTable=function()return {str=10000}end
            local ch=growthCharacter();ch.instructorId='teacher'
            ch.stats={str=10,agi=10,int=10,vit=10,sense=10,luck=10}
            ch.ability=60;ch.potential=60
            local life={instructors={teacher={inheritedSkillId='unique_v2_vitality',inheritedSkillLevel=4}}}
            assert(_GrowthLogic:ResolvePendingOffer(ch,life,'one','BALANCED',33).ok)
            local data={schemaVersion=2,dataVersion=7,characters={ch},
                appliedOps={schemaVersion=1,oldReceipt=true}}
            local component=_CharacterDataComponent
            component:ReplaceData(data)
            data=_HttpService:JSONDecode(component.PayloadJson);ch=data.characters[1]
            assert(ch.pendingLevelUps.count==1)
            local offer=ch.pendingLevelUps.offersById.one
            assert(offer.result.generalSkillCandidates==nil and offer.result.inheritedSkillId=='unique_v2_vitality')
            assert(offer.skillAcquisitionSource=='INHERITED')
            assert(not _SkillSelectionPolicyLogic:SplitInheritedSkillOffers(ch))
            assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,'one','unique_v2_vitality','slot3',false).ok)
            component:ReplaceData(data)
            data=_HttpService:JSONDecode(component.PayloadJson);ch=data.characters[1]
            assert(ch.pendingLevelUps.count==0 and ch.skillSlots.slot1=='')
            assert(ch.skillSlots.slot3=='unique_v2_vitality' and data.appliedOps.oldReceipt)
        ''')

    def test_legacy_split_publishes_strict_json_preserving_backup_and_both_rights(self):
        self.h.load_class('CharacterDataComponent', {'ReplaceData', 'RestorePayload'})
        self.require_msw_serializable_tables()
        for schema in (1, 2):
            with self.subTest(schema=schema):
                original = self.legacy(schema)
                self.runlua('''
                    assert(_SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
                    _CharacterDataComponent:ReplaceData(data)
                    data=_HttpService:JSONDecode(_CharacterDataComponent.PayloadJson);ch=data.characters[1]
                    assert(ch.pendingLevelUps.count==2)
                    assert(#ch.pendingLevelUps.offersById[oid].result.generalSkillCandidates==2)
                    assert(ch.pendingLevelUps.offersById[oid..':inherited'].result.generalSkillCandidates==nil)
                    assert(not _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
                ''')
                saved = json.loads(self.lua.eval('_CharacterDataComponent.PayloadJson'))
                self.assertEqual(saved['appliedOps'], original['appliedOps'])
                self.assertEqual(saved['pendingJobs'], original['pendingJobs'])
                offers = saved['characters'][0]['pendingLevelUps']['offersById']
                old_offers = original['characters'][0]['pendingLevelUps']['offersById']
                self.assertEqual(offers['previous-done'], old_offers['previous-done'])
                self.assertEqual(offers[self.lua.globals().oid]['skillChoiceSplitOriginalResult'],
                                 old_offers[self.lua.globals().oid]['result'])

    def test_teacher_only_and_no_skill_do_not_create_extra_rights(self):
        self.runlua('''
            _GrowthLogic.InheritedSkillChance=function()return 10000 end
            local ch=growthCharacter();ch.instructorId='teacher'
            local life={instructors={teacher={inheritedSkillId='unique_v2_vitality',inheritedSkillLevel=4}}}
            assert(_GrowthLogic:ResolvePendingOffer(ch,life,'one','BALANCED',42).ok)
            assert(ch.pendingLevelUps.count==1 and ch.pendingLevelUps.offersById['one:inherited']==nil)
            assert(ch.pendingLevelUps.offersById.one.result.inheritedSkillId=='unique_v2_vitality')
            local none=growthCharacter()
            assert(_GrowthLogic:ResolvePendingOffer(none,{},'one','BALANCED',42).ok)
            assert(none.pendingLevelUps.count==0 and none.pendingLevelUps.offersById.one.state=='RESOLVED')
            _GrowthLogic.InheritedSkillChance=function()return 0 end
            local failed=growthCharacter();failed.instructorId='teacher'
            assert(_GrowthLogic:ResolvePendingOffer(failed,life,'one','BALANCED',42).ok)
            assert(failed.pendingLevelUps.count==0 and failed.pendingLevelUps.offersById.one.state=='RESOLVED')
        ''')

    def test_new_inheritance_reuses_learning_ui_with_one_teacher_skill(self):
        self.h.load_class('ExpeditionMaintenanceGrowthPolicyLogic', {'BuildPendingGrowthPlan'})
        self.h.load_class('SkillChoiceUILogic', {'Open', 'BuildPendingSkillQueue'})
        self.runlua('''
            local ch=growthCharacter();ch.instructorId='teacher'
            _GrowthLogic.InheritedSkillChance=function()return 10000 end
            local life={instructors={teacher={inheritedSkillId='unique_v2_vitality',inheritedSkillLevel=4}}}
            assert(_GrowthLogic:ResolvePendingOffer(ch,life,'one','BALANCED',33).ok)
            _ExpeditionMaintenanceGrowthItemPolicyLogic={GetSkillRuleSnapshot=function()return {maxSkillSlots=5}end}
            local plan=_ExpeditionMaintenanceGrowthPolicyLogic:BuildPendingGrowthPlan({characters={ch}},ch,ch.characterId,false)
            assert(plan.kind=='SKILL_CHOICE')
            local view=_SkillChoiceUILogic
            view.ScreenRoot={Enable=false};view.StatusText={}
            view.GetSlotButtons=function()return {{},{},{},{},{}}end
            view.InvalidatePendingRequest=function()end;view.CloseSkillConfirmPopup=function()end
            view.ConfigureGrowthLayout=function()end;view.Render=function()end
            _CharacterGrowthPresentationLogic={Clear=function()end}
            view:Open(plan.payload)
            assert(view.ScreenRoot.Enable and view.Mode=='SKILL' and view.SkillStep=='ASK')
            assert(#view.GeneralSkillIds==0 and #view.PendingSkillQueue==1)
            assert(view.SelectedSkillId=='unique_v2_vitality' and view._T.inheritedSkillLevel==4)
        ''')

    def test_legacy_v1_v2_migration_roundtrip_and_original_backup(self):
        for schema in (1, 2):
            with self.subTest(schema=schema):
                original = self.legacy(schema)
                self.runlua('''
                    assert(_SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
                    assert(ch.pendingLevelUps.count==2)
                    local parent=ch.pendingLevelUps.offersById[oid]
                    assert(#parent.result.generalSkillCandidates==2,'old alternative must survive')
                    assert(parent.skillChoiceSplitOriginalResult.inheritedSkillId=='unique_v2_vitality')
                    assert(not _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
                    data=_HttpService:JSONDecode(_HttpService:JSONEncode(data));ch=data.characters[1]
                    assert(not _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
                    assert(ch.pendingLevelUps.count==2)
                ''')
                after = json.loads(self.lua.eval('_HttpService:JSONEncode(data)'))
                self.assertEqual(after['appliedOps'], original['appliedOps'])
                self.assertEqual(after['pendingJobs'], original['pendingJobs'])
                self.assertEqual(after['characters'][0]['exp'], original['characters'][0]['exp'])
                offers = after['characters'][0]['pendingLevelUps']['offersById']
                self.assertEqual(offers['previous-done'], original['characters'][0]['pendingLevelUps']['offersById']['previous-done'])
                self.assertEqual(offers[self.lua.globals().oid]['skillChoiceSplitOriginalResult'],
                                 original['characters'][0]['pendingLevelUps']['offersById'][self.lua.globals().oid]['result'])

    def test_first_accept_save_reload_then_teacher_and_duplicate_requests(self):
        self.legacy()
        self.runlua('''
            _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch)
            assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,oid,'skill_monster_mon_slime','slot1',false).ok)
            data=_HttpService:JSONDecode(_HttpService:JSONEncode(data));ch=data.characters[1]
            assert(ch.pendingLevelUps.count==1)
            local repeatResult=_GrowthChoiceLogic:ResolveSkillChoice(ch,oid,'skill_monster_mon_slime','slot1',false)
            assert(repeatResult.ok and repeatResult.duplicate and ch.pendingLevelUps.count==1)
            local accepted=_GrowthChoiceLogic:ResolveSkillChoice(ch,oid..':inherited','unique_v2_vitality','slot3',false)
            assert(accepted.ok,accepted.code)
            assert(ch.skillSlots.slot1=='skill_monster_mon_slime' and ch.skillSlots.slot3=='unique_v2_vitality')
            assert(ch.pendingLevelUps.count==0)
            assert(_GrowthChoiceLogic:RejectSkillChoice(ch,oid..':inherited','unique_v2_vitality').duplicate)
        ''')

    def test_decline_with_empty_slot_does_not_cancel_teacher_or_pay_stones(self):
        self.legacy()
        self.runlua('''
            _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch)
            local r=_GrowthChoiceLogic:RejectSkillChoice(ch,oid,'skill_monster_mon_slime')
            assert(r.ok and r.fragmentAmount==0 and r.fragmentId=='')
            assert(ch.pendingLevelUps.count==1 and ch.pendingLevelUps.offersById[oid..':inherited'].state=='SKILL_CHOICE')
            assert(_GrowthChoiceLogic:RejectSkillChoice(ch,oid,'skill_monster_mon_slime').duplicate)
            assert(ch.pendingLevelUps.count==1)
            assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,oid..':inherited','unique_v2_vitality','slot1',false).ok)
            assert(ch.pendingLevelUps.count==0)
        ''')

    def test_full_slot_rejections_pay_each_once(self):
        self.legacy()
        self.runlua('''
            _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch)
            ch.skillSlots.slot1='occupied';ch.skillSlots.slot2='occupied';ch.skillSlots.slot3='occupied'
            local general=_GrowthChoiceLogic:RejectSkillChoice(ch,oid,'skill_monster_mon_slime')
            local teacher=_GrowthChoiceLogic:RejectSkillChoice(ch,oid..':inherited','unique_v2_vitality')
            assert(general.ok and general.masteryStoneAmount==1)
            assert(teacher.ok and teacher.masteryStoneAmount==8)
            assert(ch.pendingLevelUps.count==0)
            assert(_GrowthChoiceLogic:RejectSkillChoice(ch,oid,'skill_monster_mon_slime').duplicate)
            assert(_GrowthChoiceLogic:RejectSkillChoice(ch,oid..':inherited','unique_v2_vitality').duplicate)
        ''')

    def test_conflict_and_future_split_version_preserve_original(self):
        self.legacy()
        self.runlua('''
            ch.pendingLevelUps.offersById[oid..':inherited']={state='RESOLVED',result={selectedSkillId='historical'}}
            local before=_HttpService:JSONEncode(ch)
            assert(not pcall(function()_SkillSelectionPolicyLogic:SplitInheritedSkillOffers(ch)end))
            assert(_HttpService:JSONEncode(ch)==before)
            ch.pendingLevelUps.offersById[oid..':inherited']=nil
            ch.pendingLevelUps.offersById[oid].skillChoiceSplitVersion=99
            before=_HttpService:JSONEncode(ch)
            assert(not pcall(function()_SkillSelectionPolicyLogic:SplitInheritedSkillOffers(ch)end))
            assert(_HttpService:JSONEncode(ch)==before)
        ''')

    def test_released_character_codecs_preserve_both_rights_and_receipts(self):
        self.legacy()
        for name in ('PersistencePayloadCodecLogic', 'PersistenceTextKeyCodecLogic', 'PersistenceCodecAliasCatalogLogic'):
            self.h.load_class(name)
        self.runlua('''
            local codec=_PersistencePayloadCodecLogic
            local current={codecId='CHARACTERS_TEXT_KEYS_3',schemaVersion=2}
            for _,id in ipairs({'CHARACTERS_TEXT_KEYS_2','CHARACTERS_TEXT_KEYS_3'})do
                local wire=_PersistenceTextKeyCodecLogic:EncodePayload(legacyRaw,{codecId=id,schemaVersion=2})
                assert(wire.ok,wire.code)
                local oldRead=codec:DecodePayload(wire.storedJson,current)
                assert(oldRead.ok,oldRead.code)
                local loaded=_HttpService:JSONDecode(oldRead.logicalJson)
                assert(_SkillSelectionPolicyLogic:SplitInheritedSkillOffers(loaded.characters[1]))
                local written=codec:EncodePayload(_HttpService:JSONEncode(loaded),current)
                assert(written.ok,written.code)
                local reloaded=codec:DecodePayload(written.storedJson,current)
                assert(reloaded.ok,reloaded.code)
                local after=_HttpService:JSONDecode(reloaded.logicalJson)
                assert(after.appliedOps['paid-receipt-preserved']==true)
                assert(after.pendingJobs['training-preserved'].state=='RUNNING')
                local member=after.characters[1]
                assert(member.pendingLevelUps.count==2)
                assert(member.pendingLevelUps.offersById[oid].result.generalSkillId2=='skill_monster_mon_green_mushroom')
                assert(member.pendingLevelUps.offersById[oid..':inherited'].result.inheritedSkillId=='unique_v2_vitality')
                assert(member.pendingLevelUps.offersById[oid].skillChoiceSplitOriginalResult.inheritedSkillLevel==4)
                assert(not _SkillSelectionPolicyLogic:SplitInheritedSkillOffers(member))
            end
        ''')

    def test_ui_decline_finishes_single_offer_and_legacy_keeps_alternative(self):
        self.h.load_class('SkillChoiceUILogic', {'OnDeclineEquip', 'BuildPendingSkillQueue'})
        self.runlua('''
            local view=_SkillChoiceUILogic
            view.StatusText={Text=''}
            view.Render=function()end
            view.HandleSkillReject=function()rejections=rejections+1 end
            rejections=0
            view.GeneralSkillIds={'general'};view.InheritedSkillId=''
            view:BuildPendingSkillQueue();view:OnDeclineEquip()
            assert(rejections==1 and view.SelectedSkillId=='general')
            view.GeneralSkillIds={};view.InheritedSkillId='teacher'
            view:BuildPendingSkillQueue();view:OnDeclineEquip()
            assert(rejections==2 and view.SelectedSkillId=='teacher')
            view.GeneralSkillIds={'old-A','old-B'};view.InheritedSkillId=''
            view:BuildPendingSkillQueue();view:OnDeclineEquip()
            assert(rejections==2 and view.SelectedSkillId=='old-B')
            view:OnDeclineEquip();assert(rejections==3)
        ''')

    def test_confirmed_first_choice_reloads_and_reopens_teacher_as_new_screen(self):
        self.legacy()
        self.h.load_class('ExpeditionMaintenanceGrowthPolicyLogic', {'BuildPendingGrowthPlan'})
        self.h.load_class('PostSettlementGrowthQueueLogic', {'ContinueQueue', 'OnSkillParentReturn', 'DecodeRecoverySnapshot', 'ApplyGrowthSnapshot'})
        self.h.load_class('SkillChoiceUILogic', {'Open', 'BeginOwnedRequest', 'OwnsRequestResult'})
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('SkillChoiceRequestRecoveryLogic')
        for name, event in (('SkillChoiceUILogic', 'OnSkillChoiceRequestResult'),
                            ('PostSettlementGrowthQueueLogic', 'OnPostSettlementGrowthRequestResult')):
            source = next((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua')).read_text(encoding='utf-8')
            body = re.search(r'\thandler ' + event + r'\([^\n]+\)\n(.*?)^\tend', source, re.M | re.S).group(1)
            self.lua.globals()['_' + name][event] = self.lua.eval(
                'function(self,event)\n' + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.runlua('''
            _SkillSelectionPolicyLogic:SplitInheritedSkillOffers(ch)
            local result=ch.pendingLevelUps.offersById[oid].result
            result.generalSkillId2='';result.generalSkillCandidates={result.generalSkillId}
            local view,queue=_SkillChoiceUILogic,_PostSettlementGrowthQueueLogic
            view.ScreenRoot={Enable=false};view.StatusText={Text=''}
            view.GetSlotButtons=function()return {{},{},{},{},{}}end
            view.Render=function()end
            view.ConfigureGrowthLayout=function()end
            view.CloseSkillConfirmPopup=function()end
            _CharacterGrowthPresentationLogic={Clear=function()end,ShowSkills=function()end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,value)return value end,
                DecodeObject=function(_,value)return value end}
            _ExpeditionMaintenanceGrowthItemPolicyLogic={GetSkillRuleSnapshot=function(_,snapshot)return snapshot.skillRules end}
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=5}end}
            local function snapshot()
                return {characters={copy(ch)},skillRules={maxSkillSlots=5}}
            end
            local opened,reloads,finished={},{},0
            local bridge={RequestLoadCached=function(_,id)
                table.insert(reloads,id)
                queue:OnPostSettlementGrowthRequestResult({Topic='REQUEST_RESULT',Action='LoadCached',
                    PayloadJson={ok=true,clientActionId=id,payloadJson=snapshot()}})
            end}
            queue.GetBridge=function()return bridge end
            queue.FinishQueue=function(self)self.Active=false;finished=finished+1 end
            queue.Active=true;queue.WaitingLoad=false;queue.WaitingResolve=false
            queue.Snapshot=snapshot()
            _UIScreenStateLogic={CurrentScreen='SKILL_CHOICE',Navigate=function(_,action,payload)
                if action=='OPEN_SKILL_CHOICE' then
                    local value=_HttpService:JSONDecode(payload)
                    view:Open(value)
                    table.insert(opened,{offer=view.OfferId,skill=view.SelectedSkillId,count=#view.PendingSkillQueue,
                        equipped=value.skillSlots.slot1})
                elseif action=='RETURN_SKILL_PARENT' then
                    assert(payload=='POST_SETTLEMENT')
                    queue:OnSkillParentReturn()
                else error(action)end
            end}
            queue:ContinueQueue()
            assert(#opened==1 and opened[1].offer==oid and opened[1].count==1)
            local firstId=view:BeginOwnedRequest('ResolveSkillChoice','first-')
            assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,oid,view.SelectedSkillId,'slot1',false).ok)
            local response={Topic='REQUEST_RESULT',Action='ResolveSkillChoice',
                PayloadJson={ok=true,clientActionId=firstId,payloadJson={}}}
            view:OnSkillChoiceRequestResult(response)
            assert(#opened==2 and #reloads==1 and opened[2].offer==oid..':inherited')
            assert(opened[2].skill=='unique_v2_vitality' and opened[2].count==1)
            assert(opened[2].equipped=='skill_monster_mon_slime','next screen must contain first confirmed skill')
            assert(view.ScreenRoot.Enable and finished==0)
            local secondId=view:BeginOwnedRequest('ResolveSkillChoice','second-')
            view:OnSkillChoiceRequestResult(response)
            assert(view.PendingRequestId==secondId and #opened==2 and #reloads==1,
                'late first reply must not close or consume the teacher screen')
            local second=_GrowthChoiceLogic:ResolveSkillChoice(ch,oid..':inherited',view.SelectedSkillId,'slot3',false)
            assert(second.ok,second.code)
            view:OnSkillChoiceRequestResult({Topic='REQUEST_RESULT',Action='ResolveSkillChoice',
                PayloadJson={ok=true,clientActionId=secondId,payloadJson={}}})
            assert(#opened==2 and #reloads==2 and finished==1 and not queue.Active)
            assert(ch.skillSlots.slot1=='skill_monster_mon_slime' and ch.skillSlots.slot3=='unique_v2_vitality')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
