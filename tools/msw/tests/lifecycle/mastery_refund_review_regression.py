"""Regression inputs from the additional mastery-refund review."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mastery_refund_regression as existing


class MasteryRefundReview(unittest.TestCase):
    setUp = existing.MasteryRefundRegression.setUp
    handler = existing.MasteryRefundRegression.handler
    install_refund_overlay = existing.MasteryRefundRegression.install_refund_overlay

    def test_book_checks_roster_even_when_inventory_did_not_change_and_keeps_receipts(self):
        self.h.load_class('SkillEquipmentApplicationLogic', {'UseSkillStone', 'FindCharacterInData'})
        self.lua.execute('''
            local app=_SkillEquipmentApplicationLogic
            app.Result=function(_,owner,r) return r end
            roster={dataVersion=11,characters={{characterId='c',skillSlots={slot5='new-unique'}}}}
            inv={dataVersion=8,appliedOps={},stackables={book=1}}
            local characters={CreateWorkingCopy=function() return roster end,
                ReplaceData=function(_,data) roster=data end}
            local inventory={GetData=function() return inv end,ApplySkillStone=function(_,c,id,slot,version,action)
                if version~=inv.dataVersion then return {ok=false,code='VERSION_CONFLICT'} end
                c.skillSlots[slot]=id inv.stackables.book=inv.stackables.book-1
                inv.dataVersion=inv.dataVersion+1 inv.appliedOps[action]=true
                return {ok=true,code='OK',mutated=true,version=inv.dataVersion}
            end}
            local owner={GetComponent=function(_,name)
                return name=='script.CharacterDataComponent' and characters or inventory end}
            app.BuildSkillContext=function() return {} end
            local begins,commits=0,0
            _PersistenceUnitOfWorkLogic={Begin=function() begins=begins+1 return {ok=true} end,
                Commit=function() commits=commits+1 return {ok=true} end}
            _SkillLoadoutPolicyLogic.ValidateLoadout=function() return {ok=true} end
            local stale=app:UseSkillStone(owner,'c','monster','slot5',8,10,'old-window')
            assert(stale.code=='VERSION_CONFLICT' and begins==0 and commits==0)
            assert(roster.characters[1].skillSlots.slot5=='new-unique' and inv.stackables.book==1 and inv.dataVersion==8)
            local fresh=app:UseSkillStone(owner,'c','monster','slot5',8,11,'fresh')
            assert(fresh.ok and begins==1 and commits==1 and inv.stackables.book==0 and roster.dataVersion==12)
            local retry=app:UseSkillStone(owner,'c','monster','slot5',8,11,'fresh')
            assert(retry.ok and not retry.mutated and commits==1 and inv.stackables.book==0)
            assert(app:UseSkillStone(owner,'c','monster','slot5',8,12,'stale-inventory').code=='VERSION_CONFLICT')
        ''')

    def test_real_unique_aliases_preserve_mastery_but_distinct_skills_reset(self):
        self.h.load_class('SkillDefinitionCatalogLogic', {'CanonicalUniqueSkillId', 'CanonicalSkillId', 'GetUniqueSkill', 'GetSkill',
            'CanonicalUniqueSkillIdAtLevel'})
        self.h.load_class('GrowthChoiceLogic', {'ResolveSkillChoice', 'IsOfferedCandidate', 'EnsureSkillSlotMetadata'})
        folder=ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        with (folder/'SkillAliasData.csv').open(encoding='utf-8-sig',newline='') as f:
            aliases={r['alias']:r['skillId'] for r in csv.DictReader(f) if r['skillClass']=='UNIQUE'}
        self.lua.globals().aliases=self.lua.table_from(aliases)
        self.lua.execute('''
            local catalog=_SkillDefinitionCatalogLogic
            catalog.UniqueAliasToSkillId=aliases catalog.UniqueSkills={}
            for _,id in pairs(aliases) do catalog.UniqueSkills[id]={id=id} end
            catalog.Skills={} catalog.SlotAliasToSkillId={}
            catalog.EnsureLoaded=function() return true end
            _UniqueSkillEvolutionCatalogLogic={GetOwned=function(self,...) return self:Get(...) end,Get=function() return nil end,
                GetEquipped=function(_,character)
                    -- This alias fixture has no dedicated equipped unique skill.
                    assert(character.equippedUniqueSkillId==nil); return nil
                end}
            _SkillSourceCatalogLogic={GetFirstJobUnique=function() return nil end}
            _SkillCatalogCodecLogic={CopyValue=function(_,v) return v end}
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,c) return c end}
            _MonsterSkillCatalogLogic={Get=function() return nil end}
            _SkillLoadoutPolicyLogic.SlotIndex=function() return 1 end
            for alias,id in pairs(aliases) do
                for _,pair in ipairs({{alias,id},{id,alias}}) do
                    local meta={skillId=pair[1],masteryLevel=7,masteryExp=90,source='INHERITED',inheritedLevel=3}
                    local c={promotion=4,skillSlots={slot1=pair[1]},skillSlotMetadata={slot1=meta},
                        pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result={inheritedSkillId=pair[2]}}}}}
                    local r=_GrowthChoiceLogic:ResolveSkillChoice(c,'o',pair[2],'slot1',false)
                    assert(r.ok and r.masteryPreserved and r.masteryRefundStones==0,alias)
                    assert(c.skillSlotMetadata.slot1==meta and meta.masteryLevel==7 and meta.masteryExp==90)
                    assert(c.skillSlots.slot1==pair[1] and c.pendingLevelUps.count==0)
                    assert(_GrowthChoiceLogic:ResolveSkillChoice(c,'o',pair[2],'slot1',false).duplicate)
                end
            end
            _SkillEconomyCatalogLogic={GetMaximumRetirementLegacyLevel=function() return 5 end}
            catalog.UniqueSkills.stage1={} catalog.UniqueSkills.stage2={}
            local c={promotion=4,skillSlots={slot1='stage1'},skillSlotMetadata={slot1={skillId='stage1',masteryLevel=7,masteryExp=90}},
                pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result={inheritedSkillId='stage2'}}}}}
            local r=_GrowthChoiceLogic:ResolveSkillChoice(c,'o','stage2','slot1',false)
            assert(r.ok and not r.masteryPreserved and r.masteryRefundStones==10)
            assert(c.skillSlotMetadata.slot1.masteryLevel==1 and c.skillSlotMetadata.slot1.masteryExp==0)
        ''')

    def test_choice_reply_owns_id_operation_visit_character_offer_and_screen(self):
        self.install_refund_overlay()
        self.h.load_class('SkillChoiceUILogic', {'InvalidatePendingRequest','BeginOwnedRequest','OwnsRequestResult',
            'SubmitSkillMode','SubmitRetirementMode','HandleSkillReject','SelectRetirementCandidate','ResetSession','Close',
            'DispatchOwnedRequest','RetryOwnedRequest','HandleRetirementResult'})
        self.handler('_SkillChoiceUILogic','RootDesk/MyDesk/Skill/UI/SkillChoiceUILogic.mlua','OnSkillChoiceRequestResult')
        self.lua.execute('''
            local v=_SkillChoiceUILogic
            v.ScreenRoot={Enable=true} v.StatusText={} v.Mode='SKILL' v.SkillStep='SLOT'
            v.CharacterId='A' v.OfferId='offer-A' v.SelectedSkillId='skill'
            v.Render=function() renders=(renders or 0)+1 end
            v.GetBridge=function() return {} end v.CloseSkillConfirmPopup=function() end
            v.HideRetirementTooltip=function() end
            v.ConfigureGrowthLayout=function() end v.AreUnlockedSlotsFull=function() return true end
            _CharacterGrowthPresentationLogic={Clear=function() end}
            _UIScreenStateLogic={CurrentScreen='SKILL_CHOICE',Navigate=function() navigations=(navigations or 0)+1 end}
            _UtilLogic.NewGuid=function() serial=(serial or 0)+1 return tostring(serial) end
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,p) return p end,
                DecodeObject=function(_,p) return _HttpService:JSONDecode(p) end}
            local function rewards() return #(_RewardAcquireOverlayLogic.Queue or {}) end
            local calls=0
            _GameRequestBridgeCharacterLogic={RequestResolveSkillChoice=function(_,bridge,c,o,id,slot,confirm,action)
                calls=calls+1 assert(v:OwnsRequestResult('ResolveSkillChoice',action)) end,
                RequestRejectSkillChoice=function(_,bridge,c,o,id,action)
                    calls=calls+1 assert(v:OwnsRequestResult('RejectSkillChoice',action)) end}
            function reply(action,id,ok)
                local payload={masteryRefund={stones=10}}
                if action=='StartRetirement' then
                    payload.lifecycle={instructors={['INST_'..v.CharacterId]={sourceCharacterId=v.CharacterId}}}
                end
                v:OnSkillChoiceRequestResult({Action=action,PayloadJson={clientActionId=id,ok=ok,code='FAIL',
                    payloadJson=_HttpService:JSONEncode(payload)}})
            end
            v:SubmitSkillMode('slot1') local first=v.PendingRequestId
            v:SubmitSkillMode('slot1') v:HandleSkillReject() assert(calls==1)
            reply('ResolveSkillChoice','foreign',true) reply('RejectSkillChoice',first,true)
            assert(v.ScreenRoot.Enable and rewards()==0 and v.PendingRequestId==first)
            for field,value in pairs({CharacterId='B',OfferId='offer-B',RequestVisit=v.RequestVisit+1}) do
                local old=v[field] v[field]=value reply('ResolveSkillChoice',first,true) v[field]=old
                assert(v.ScreenRoot.Enable and rewards()==0 and v.PendingRequestId==first)
            end
            _UIScreenStateLogic.CurrentScreen='MANAGEMENT' reply('ResolveSkillChoice',first,true)
            assert(v.ScreenRoot.Enable and rewards()==0)
            _UIScreenStateLogic.CurrentScreen='SKILL_CHOICE'
            reply('ResolveSkillChoice',first,false) assert(v.PendingRequestId=='' and v.ScreenRoot.Enable)
            v:SubmitSkillMode('slot1') local second=v.PendingRequestId
            reply('ResolveSkillChoice',first,true) assert(v.PendingRequestId==second and rewards()==0)
            reply('ResolveSkillChoice',second,true) reply('ResolveSkillChoice',second,true)
            assert(rewards()==1 and navigations==1 and not v.ScreenRoot.Enable)
            v.ScreenRoot.Enable=true v:SubmitSkillMode('slot1') local closed=v.PendingRequestId
            v:Close() v.ScreenRoot.Enable=true v.CharacterId='B' v.OfferId='offer-B'
            reply('ResolveSkillChoice',closed,true) assert(v.ScreenRoot.Enable and rewards()==1)
            v:SubmitSkillMode('slot1') local reset=v.PendingRequestId v:ResetSession()
            reply('ResolveSkillChoice',reset,true) assert(v.ScreenRoot.Enable and rewards()==1)
            v:HandleSkillReject() local reject=v.PendingRequestId
            reply('RejectSkillChoice',reject,true) assert(v.PendingRequestId=='' and not v.ScreenRoot.Enable)
            v.ScreenRoot.Enable=true v.Mode='RETIREMENT' v.OfferId=''
            v.RetirementEntity=function() return nil end
            _GameRequestBridgeFacilityLogic={RequestStartRetirement=function(_,bridge,c,id,action)
                calls=calls+1 assert(v:OwnsRequestResult('StartRetirement',action)) end}
            v:SubmitRetirementMode('slot1') local retiring=v.PendingRequestId
            v.RetirementCandidates={{allowed=true,skillId='different'}}
            v:SelectRetirementCandidate(1) assert(v.SelectedSkillId=='skill')
            reply('StartRetirement',retiring,true) assert(not v.ScreenRoot.Enable and v.PendingRequestId=='')
        ''')

    def test_alias_confirmations_preserve_mastery_and_duplicate_book_copy(self):
        self.h.load_class('SkillChoiceUILogic', {'RenderSkillConfirmPopup', 'TrySubmitSkillMode'})
        self.h.load_class('SkillLoadoutUILogic', {'MasteryRefundConfirmation'})
        self.lua.execute('''
            rules.skillAliases={slot={MONSTER_OLD='monster'},unique={SK_UNIQUE_01='unique_guard_stance'}}
            local p=_SkillRulePresentationLogic
            assert(p:SameProjectedSkill(rules,'SK_UNIQUE_01','unique_guard_stance'))
            assert(p:SameProjectedSkill(rules,'MONSTER_OLD','monster'))
            assert(not p:SameProjectedSkill(rules,'unique_v2_vitality_s1','unique_v2_vitality_s2'))
            assert(not p:SameProjectedSkill(rules,'',''))
            local v=_SkillChoiceUILogic
            v.SkillRules=rules v.CharacterSkillMastery={slot1={level=7,exp=90}}
            v.SkillConfirmPopup={Enable=true} v.SkillPopupMode='REPLACE'
            v.PendingReplaceSlot='slot1' v.PendingReplaceOldSkillId='SK_UNIQUE_01' v.PendingReplaceNewSkillId='unique_guard_stance'
            v.DisplaySkillName=function(_,id) return id end v.SkillConfirmTitle={} v.SkillConfirmMessage={} v.RenderReplaceIcons=function() end
            v.SkillConfirmButton={Entity={UITransformComponent={},TextGUIRendererComponent={}}}
            v.SkillCancelButton={Entity={TextGUIRendererComponent={}}}
            v:RenderSkillConfirmPopup()
            assert(string.find(v.SkillConfirmMessage.Text,_PresentationCopyCatalogLogic:Text('ui.skillmastery.same_skill'),1,true))
            assert(not string.find(v.SkillConfirmMessage.Text,'10개',1,true))
            v.SkillStep='SLOT' v.SelectedSkillId='unique_guard_stance' v.CharacterSkillSlots={slot1='SK_UNIQUE_01'}
            v.GetSkillKind=function() return 'PASSIVE' end v.FindProjectedSkillRule=function() return {} end
            _SkillLoadoutPolicyLogic.EvaluateProjectedSlotPlacement=function() return {ok=true} end
            v.SubmitSkillMode=function() submitted=(submitted or 0)+1 end
            v.OpenReplaceConfirm=function() confirmed=(confirmed or 0)+1 end
            v:TrySubmitSkillMode('slot1') assert(submitted==1 and confirmed==nil)
            v.SelectedSkillId='unique_v2_vitality_s2' v:TrySubmitSkillMode('slot1') assert(confirmed==1)
            local load=_SkillLoadoutUILogic
            _UniqueSkillEvolutionCatalogLogic={GetOwned=function(self,...) return self:Get(...) end,Get=function() return nil end}
            load.SelectedSlot=1 load.SelectedSkillId='monster' load.Snapshot={skillRules=rules}
            load.Character={skillSlots={slot1='MONSTER_OLD'}} load.Entries={{skillId='MONSTER_OLD',masteryLevel=7,masteryExp=90}}
            assert(load:MasteryRefundConfirmation()==_PresentationCopyCatalogLogic:Text('ui.skillmastery.duplicate_book'))
        ''')

    def test_lost_choice_responses_keep_original_identity_and_query_without_mutation_replay(self):
        self.h.load_class('SkillChoiceUILogic', {'InvalidatePendingRequest','BeginOwnedRequest','OwnsRequestResult',
            'SubmitSkillMode','SubmitRetirementMode','HandleSkillReject','DispatchOwnedRequest','RetryOwnedRequest',
            'DispatchModeAction','OnUpdate','AdvanceRequestTimeout','Close'})
        self.handler('_SkillChoiceUILogic','RootDesk/MyDesk/Skill/UI/SkillChoiceUILogic.mlua','OnSkillChoiceRequestResult')
        self.lua.execute('''
            local v=_SkillChoiceUILogic
            v.ScreenRoot={Enable=true} v.StatusText={} v.Mode='SKILL' v.SkillStep='SLOT'
            v.CharacterId='A' v.OfferId='offer' v.SelectedSkillId='chosen'
            v.Render=function() end v.GetBridge=function() return {} end
            v.CloseSkillConfirmPopup=function() end v.AreUnlockedSlotsFull=function() return true end
            v.RetirementEntity=function() return nil end
            _CharacterGrowthPresentationLogic={Clear=function() end}
            _UIScreenStateLogic={CurrentScreen='SKILL_CHOICE',Navigate=function() end}
            _UtilLogic.NewGuid=function() serial=(serial or 0)+1 return tostring(serial) end
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds or 100
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,p) return p end}
            calls={}
            proofs={}
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function() return true end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)
                table.insert(proofs,{operation=op,id=id,query=query}) end}
            _GameRequestBridgeCharacterLogic={
                RequestResolveSkillChoice=function(_,bridge,c,o,s,slot,confirm,id) table.insert(calls,{c,o,s,slot,confirm,id}) end,
                RequestRejectSkillChoice=function(_,bridge,c,o,s,id) table.insert(calls,{c,o,s,id}) end}
            _GameRequestBridgeFacilityLogic={RequestStartRetirement=function(_,bridge,c,s,id) table.insert(calls,{c,s,id}) end}
            for _,operation in ipairs({'ResolveSkillChoice','RejectSkillChoice','StartRetirement'}) do
                v.ScreenRoot.Enable=true v.SelectedSkillId='chosen' v:InvalidatePendingRequest()
                if operation=='ResolveSkillChoice' then v:SubmitSkillMode('slot1')
                elseif operation=='RejectSkillChoice' then v:HandleSkillReject()
                else v:SubmitRetirementMode('slot1') end
                local id=v.PendingRequestId local first=calls[#calls] local count=#calls local serialBefore=serial
                assert(not v:DispatchModeAction('general',nil) and #calls==count)
                _UIRequestWaitLogic:Advance(2)
                assert(not v.ScreenRoot.Enable and not v.PendingRetryReady and #calls==count)
                _UIRequestWaitLogic:Advance(8);_UIRequestWaitLogic:Advance(2)
                v.SelectedSkillId='changed-by-test'
                v:RetryOwnedRequest()
                assert(_SkillChoiceRequestRecoveryLogic.Intent.id==id and #calls==count)
                assert(proofs[#proofs].id==id and proofs[#proofs].operation==operation)
                assert(_HttpService:JSONEncode(first)==_HttpService:JSONEncode(calls[#calls]))
                v:OnSkillChoiceRequestResult({Action=operation,PayloadJson={ok=false,code='FAIL',clientActionId=id}})
                assert(v.PendingRequestId=='' and not v.PendingRetryReady and not v.ScreenRoot.Enable)
                assert(not _SkillChoiceRequestRecoveryLogic:IsBusy())
            end
        ''')

    def test_loadout_lost_read_recovers_and_mutation_keeps_identity_without_replay(self):
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('SkillLoadoutUILogic', {'Apply','Reload','DispatchPendingRequest','RetryPendingRequest','OnUpdate','Close','SelectSlot','FinishIntent'})
        self.handler('_SkillLoadoutUILogic','RootDesk/MyDesk/Skill/UI/SkillLoadoutUILogic.mlua','OnResult')
        self.lua.execute('''
            local v=_SkillLoadoutUILogic
            v.Root={Enable=true}
            _UIScreenStateLogic={CurrentScreen='MANAGEMENT'}
            _SkillLoadoutViewStateLogic={SetOpen=function() end}
            v.ParentScreen='MANAGEMENT' v.IsOpen=true v.CharacterId='A' v.SelectedSkillId='book-skill'
            v.SelectedSlot=5 v.Confirming=true v.CanChange=function() return true end
            v.Snapshot={inventory={dataVersion=8},characterDataVersion=11} v.Status=function() end v.Render=function() end
            v.AcceptSnapshot=function() accepted=(accepted or 0)+1 return true end
            _UniqueSkillEvolutionCatalogLogic={GetOwned=function(self,...) return self:Get(...) end,Get=function() return nil end}
            _ExpeditionMaintenanceUILogic={TrackChildSkillMutation=function() tracked=(tracked or 0)+1 end}
            local bridge={RequestLoadCached=function(_,id,force) table.insert(reads,{id,force}) end}
            _UserService={LocalPlayer={GetComponent=function() return bridge end}}
            _UtilLogic.NewGuid=function() serial=(serial or 0)+1 return tostring(serial) end
            reads={} mutations={}
            proofs={}
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function() return true end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)
                table.insert(proofs,{operation=op,id=id,query=query}) end}
            _GameRequestBridgeCharacterLogic={RequestUseSkillStone=function(_,b,c,s,slot,iv,cv,id)
                table.insert(mutations,{c,s,slot,iv,cv,id}) end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,p) return p end}
            v:Reload() local read=v.PendingId
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(2)
            assert(not v.PendingRetryReady and #reads==2 and reads[2][1]~=read)
            read=v.PendingId
            v:OnResult({Action='EquipUniqueSkill',PayloadJson={ok=true,clientActionId=read}})
            assert(v.PendingId==read and accepted==nil)
            v:OnResult({Action='Load',PayloadJson={ok=true,clientActionId=read}})
            assert(v.PendingId=='' and accepted==1)
            v.Confirming=true
            v:Apply() local id=v.PendingId
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(2)
            assert(not v.PendingRetryReady and v.PendingId=='' and #mutations==1)
            assert(v.PendingIntent.id==id and #proofs==1 and proofs[1].id==id)
            v.Snapshot.inventory.dataVersion=99 v.Snapshot.characterDataVersion=99
            v:Apply();v:RetryPendingRequest();_UIRequestWaitLogic:Advance(100)
            assert(#mutations==1 and #proofs==1 and tracked==1 and mutations[1][4]==8 and mutations[1][5]==11)
            v:OnResult({Action='UseSkillStone',PayloadJson={ok=false,code='FAIL',clientActionId=id}})
            assert(v.PendingIntent==nil and not v.PendingRetryReady)
            v:Close();_UIRequestWaitLogic:Advance(100)
            assert(not v:RetryPendingRequest() and #mutations==1)
        ''')

    def test_choice_deadline_is_armed_before_pending_render(self):
        self.h.load_class('SkillChoiceUILogic', {'BeginOwnedRequest', 'OwnsRequestResult',
            'AdvanceRequestTimeout', 'InvalidatePendingRequest'})
        self.lua.execute('''
            local v=_SkillChoiceUILogic
            v.ScreenRoot={Enable=true} v.StatusText={}
            v.CharacterId='A' v.OfferId='offer' v.SelectedSkillId='chosen'
            _UIScreenStateLogic={CurrentScreen='SKILL_CHOICE'}
            local rendering=false
            v.Render=function(self)
                if rendering then return end
                rendering=true
                self:AdvanceRequestTimeout(0.01)
                rendering=false
            end
            v:BeginOwnedRequest('ResolveSkillChoice','review-')
            assert(not v.PendingRetryReady and v.PendingRemaining>0,
                'first pending render expired the request before dispatch')
            _UIRequestWaitLogic:Advance(2)
            assert(not v.ScreenRoot.Enable and not v.PendingRetryReady)
            _UIRequestWaitLogic:Advance(8)
            assert(not _SkillChoiceRequestRecoveryLogic:IsBusy(),'unsent request remained blocked')
        ''')

    def test_malformed_mastery_rows_reject_through_rpc_without_blocking_saves(self):
        self.h.load_class('PlayerInventoryComponent', {'UseMasteryItem', 'MasterySpendFingerprint'})
        self.h.load_class('SkillEquipmentApplicationLogic', {'UseMasteryItem', 'UseMasteryStones', 'FindCharacterInData'})
        self.h.load_class('PlayerSaveCoordinatorComponent', {'RunAccountOperation'})
        self.lua.execute('''
            _SkillGrowthRuleCatalogLogic.GetMaximumSlotCount=function() return 5 end
            _ItemUseCatalogLogic={Resolve=function() return {enabled=true,useKind='MASTERY',
                parameterSource='SKILL_SYSTEM_RULE',parameterKey='MASTERY_STONE_EXP'} end}
            local inventory=_PlayerInventoryComponent
            inventory.PayloadJson=_HttpService:JSONEncode({dataVersion=4,appliedOps={},stackables={mastery_stone=4}})
            inventory.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            inventory.GetData=inventory.CreateWorkingCopy
            inventory.RestorePayload=function(self,text) self.PayloadJson=text end
            local characters={PayloadJson=_HttpService:JSONEncode({dataVersion=1,characters={{characterId='c',
                skillSlots={slot1='skill'},skillSlotMetadata={slot1={skillId='skill',masteryLevel=1,masteryExp=0}}}}})}
            characters.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            characters.ReplaceData=function(self,data) self.PayloadJson=_HttpService:JSONEncode(data) end
            local initialInventory,initialCharacters=inventory.PayloadJson,characters.PayloadJson
            local blocks,commits=0,0
            local manager={_T={},RequestReady=true,BlockUnsafeSaves=function(self) blocks=blocks+1 self.RequestReady=false end}
            local coordinator={RunAccountOperation=_PlayerSaveCoordinatorComponent.RunAccountOperation,
                _T={},OperationInProgress=false,WriteInProgress=false,Closing=false}
            setmetatable(coordinator,{__index=_PlayerSaveCoordinatorComponent})
            _PersistenceUnitOfWorkLogic={Begin=function() return {ok=true} end,
                Commit=function() commits=commits+1 return {ok=true} end}
            _SkillEquipmentApplicationLogic.Result=function(_,owner,result) return result end
            local owner={Id='mastery-rpc-review',PlayerComponent={UserId='user',ProfileCode='profile'}}
            coordinator.Entity=owner
            local responses={}
            local bridge={Entity=owner,_T={},ValidateCaller=function() return 'OK' end,
                SendApplicationResult=function(_,operation,result) table.insert(responses,result) end}
            local components={['script.GameRequestBridgeComponent']=bridge,
                ['script.PlayerInventoryComponent']=inventory,['script.CharacterDataComponent']=characters,
                ['script.PlayerDBManagerComponent']=manager,['script.PlayerSaveCoordinatorComponent']=coordinator}
            owner.GetComponent=function(_,name) return components[name] end
            _UserService={GetUserEntityByUserId=function() return owner end}
            _OperatorRestrictionLogic={Check=function() return 'OK' end}
            _OperationalRequestApplicationLogic.IsRequestAllowed=function() return true end
            _GameRequestBridgeSupportLogic.AdmitRequest=function() return true end
            senderUserId='user'
            local valid={slot='slot1',count=2,expectedSkillId='skill',expectedCharacterVersion=1}
            local serial=0
            for _,spends in ipairs({{true},{false},{2},{'invalid'},{valid,false}}) do
                assert(_RequestPayloadCodecLogic:IsRequestEnvelope({spends}))
                for _,legacy in ipairs({false,true}) do
                    serial=serial+1
                    if legacy then
                        _GameRequestBridgeCharacterLogic:RequestUseMasteryStones(bridge,'c',spends,4,'bad-'..serial)
                    else
                        _GameRequestBridgeCharacterLogic:RequestUseMasteryItem(bridge,'c','mastery_stone',spends,4,'bad-'..serial)
                    end
                    assert(blocks==0 and manager.RequestReady,'malformed row blocked account saves')
                    assert(#responses==serial and responses[serial].code=='MASTERY_SPEND_INVALID')
                    assert(inventory.PayloadJson==initialInventory and characters.PayloadJson==initialCharacters and commits==0)
                end
            end
            _GameRequestBridgeCharacterLogic:RequestUseMasteryItem(bridge,'c','mastery_stone',{valid},4,'valid-after-errors')
            assert(responses[#responses].ok and commits==1 and blocks==0)
            local character=characters:CreateWorkingCopy().characters[1]
            assert(_SkillMasteryProgressPolicyLogic:ComputeSlotSwapRefundStones(character,'slot1')==1)
            local savedInventory,savedCharacters=inventory.PayloadJson,characters.PayloadJson
            _GameRequestBridgeCharacterLogic:RequestUseMasteryItem(bridge,'c','mastery_stone',{valid},4,'valid-after-errors')
            assert(responses[#responses].ok and commits==1)
            assert(inventory.PayloadJson==savedInventory and characters.PayloadJson==savedCharacters)
            for _,state in ipairs({'RUN_LOCKED','RETIRED','REMOVED'}) do
                local data=characters:CreateWorkingCopy()
                if state=='REMOVED' then data.characters={}
                elseif state=='RETIRED' then data.characters[1].retired=true
                else data.characters[1].runLockId='later-run' end
                data.dataVersion=data.dataVersion+1
                characters:ReplaceData(data)
                local before=characters.PayloadJson
                for _,legacy in ipairs({false,true}) do
                    if legacy then
                        _GameRequestBridgeCharacterLogic:RequestUseMasteryStones(bridge,'c',{valid},4,'valid-after-errors')
                    else
                        _GameRequestBridgeCharacterLogic:RequestUseMasteryItem(bridge,'c','mastery_stone',{valid},4,'valid-after-errors')
                    end
                    assert(responses[#responses].ok,'completed receipt rejected after '..state..': '..responses[#responses].code)
                    assert(commits==1 and blocks==0 and inventory.PayloadJson==savedInventory and characters.PayloadJson==before)
                end
            end
            _GameRequestBridgeCharacterLogic:RequestUseMasteryItem(bridge,'c','different-item',{valid},4,'valid-after-errors')
            assert(responses[#responses].code=='REQUEST_CONFLICT' and commits==1)
        ''')

    def test_real_two_slot_mastery_batch_rolls_back_and_retries_atomically(self):
        self.h.load_class('PlayerInventoryComponent', {'UseMasteryItem','MasterySpendFingerprint'})
        self.h.load_class('SkillEquipmentApplicationLogic', {'UseMasteryItem','FindCharacterInData'})
        self.lua.execute('''
            _SkillGrowthRuleCatalogLogic.GetMaximumSlotCount=function() return 5 end
            _ItemUseCatalogLogic={Resolve=function() return {enabled=true,useKind='MASTERY',
                parameterSource='SKILL_SYSTEM_RULE',parameterKey='MASTERY_STONE_EXP'} end}
            local inv=_PlayerInventoryComponent
            inv.PayloadJson=_HttpService:JSONEncode({dataVersion=4,appliedOps={schemaVersion=1},stackables={mastery_stone=8}})
            inv.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            inv.GetData=inv.CreateWorkingCopy
            inv.RestorePayload=function(self,raw) self.PayloadJson=raw end
            local chars={PayloadJson=_HttpService:JSONEncode({dataVersion=1,characters={{characterId='c',
                skillSlots={slot1='first',slot3='third'},skillSlotMetadata={
                    slot1={skillId='first',masteryLevel=1,masteryExp=0},
                    slot3={skillId='third',masteryLevel=3,masteryExp=10}}}}})}
            chars.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            chars.ReplaceData=function(self,data) self.PayloadJson=_HttpService:JSONEncode(data) end
            chars.RestorePayload=function(self,raw) self.PayloadJson=raw end
            local saveCalls,saveOk=0,false
            local manager={_T={},LoadComplete=true,LoadSucceeded=true,MarkDomainsDirty=function() end,
                SaveDomainsAtomicAndWait=function(_,keys)
                    local found={} for _,key in ipairs(keys) do found[key]=true end
                    assert(#keys==2 and found.Inventory and found.Characters,'batch did not save both domains')
                    saveCalls=saveCalls+1 return saveOk
                end}
            local components={['script.PlayerInventoryComponent']=inv,['script.CharacterDataComponent']=chars,
                ['script.PlayerDBManagerComponent']=manager,['script.PlayerSaveCoordinatorComponent']={_T={},WriteInProgress=false}}
            local owner={GetComponent=function(_,key) return components[key] end}
            _PersistenceDomainRegistryLogic.InventoryKey='Inventory' _PersistenceDomainRegistryLogic.CharactersKey='Characters'
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                if key=='Inventory' then return {componentType='script.PlayerInventoryComponent'} end
                if key=='Characters' then return {componentType='script.CharacterDataComponent'} end
            end
            local app=_SkillEquipmentApplicationLogic app.Result=function(_,owner,r) return r end
            local originalI,originalC=inv.PayloadJson,chars.PayloadJson
            local function spends(count,version)
                return {{slot='slot1',count=1,expectedSkillId='first',expectedCharacterVersion=1},
                    {slot='slot3',count=count,expectedSkillId='third',expectedCharacterVersion=version}}
            end
            local stale=app:UseMasteryItem(owner,'c','mastery_stone',spends(2,0),4,'stale-second-row')
            assert(not stale.ok and stale.code=='VERSION_CONFLICT' and saveCalls==0)
            assert(inv.PayloadJson==originalI and chars.PayloadJson==originalC,'first row applied before second validation')
            local low=app:UseMasteryItem(owner,'c','mastery_stone',spends(8,1),4,'low-balance')
            assert(not low.ok and low.code=='MASTERY_STONE_LOW' and saveCalls==0)
            assert(inv.PayloadJson==originalI and chars.PayloadJson==originalC,'low balance partially trained a slot')
            local failed=app:UseMasteryItem(owner,'c','mastery_stone',spends(2,1),4,'batch')
            assert(not failed.ok and failed.code=='SAVE_FAILED' and not failed.mutated and saveCalls==1)
            assert(inv.PayloadJson==originalI and chars.PayloadJson==originalC,'save failure did not restore both exact payloads')
            saveOk=true
            local success=app:UseMasteryItem(owner,'c','mastery_stone',spends(2,1),4,'batch')
            assert(success.ok and success.spent==3 and saveCalls==2)
            local c=chars:CreateWorkingCopy() local i=inv:GetData()
            assert(c.dataVersion==2 and i.dataVersion==5 and i.stackables.mastery_stone==5)
            assert(c.characters[1].skillSlotMetadata.slot1.masteryLevel==2 and c.characters[1].skillSlotMetadata.slot1.masteryExp==0)
            assert(c.characters[1].skillSlotMetadata.slot3.masteryLevel==3 and c.characters[1].skillSlotMetadata.slot3.masteryExp==210)
            local savedI,savedC=inv.PayloadJson,chars.PayloadJson
            assert(app:UseMasteryItem(owner,'c','mastery_stone',spends(2,1),4,'batch').ok and saveCalls==2)
            assert(inv.PayloadJson==savedI and chars.PayloadJson==savedC,'decoded receipt retry changed data')
            assert(app:UseMasteryItem(owner,'c','mastery_stone',spends(1,1),4,'batch').code=='REQUEST_CONFLICT' and saveCalls==2)
        ''')

    def test_mastery_spends_reject_saved_hidden_slots_before_consuming_items(self):
        self.h.load_class('PlayerInventoryComponent', {'UseMasteryItem','UseMasteryStones','MasterySpendFingerprint'})
        self.lua.execute('''
            _SkillGrowthRuleCatalogLogic.GetMaximumSlotCount=function() return 5 end
            _ItemUseCatalogLogic={Resolve=function() return {enabled=true,useKind='MASTERY',
                parameterSource='SKILL_SYSTEM_RULE',parameterKey='MASTERY_STONE_EXP'} end}
            local inv=_PlayerInventoryComponent
            inv.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            inv.RestorePayload=function(self,raw) self.PayloadJson=raw end
            local invalid={'slot01','slot1.0','slot1e0','slot+1','slot 1','slot1 ','slot1.5','slot5e0',
                'slot0','slot6','unique','slot9007199254740992'}
            for _,slot in ipairs(invalid) do
                for _,legacy in ipairs({false,true}) do
                    local c={characterId='c',promotion=4,skillSlots={[slot]='skill'},
                        skillSlotMetadata={[slot]={skillId='skill',masteryLevel=1,masteryExp=0}}}
                    inv.PayloadJson=_HttpService:JSONEncode({dataVersion=4,appliedOps={},stackables={mastery_stone=4}})
                    local beforeC,beforeI=_HttpService:JSONEncode(c),inv.PayloadJson
                    local spends={{slot=slot,count=2,expectedSkillId='skill',expectedCharacterVersion=1}}
                    local r=legacy and inv:UseMasteryStones(c,spends,4,'bad-hidden',1)
                        or inv:UseMasteryItem(c,'mastery_stone',spends,4,'bad-hidden',1)
                    assert(not r.ok and r.code=='MASTERY_SPEND_INVALID','hidden slot consumed mastery: '..slot)
                    assert(_HttpService:JSONEncode(c)==beforeC and inv.PayloadJson==beforeI,'invalid slot changed mastery/receipt/balance')
                end
            end
            for index=1,5 do
                local slot='slot'..tostring(index)
                local c={characterId='c',promotion=0,skillSlots={[slot]='skill'},
                    skillSlotMetadata={[slot]={skillId='skill',masteryLevel=1,masteryExp=0}}}
                inv.PayloadJson=_HttpService:JSONEncode({dataVersion=4,appliedOps={},stackables={mastery_stone=4}})
                local spends={{slot=slot,count=1,expectedSkillId='skill',expectedCharacterVersion=1}}
                local r=inv:UseMasteryItem(c,'mastery_stone',spends,4,'valid-slot',1)
                assert(r.ok and r.mutated and c.skillSlotMetadata[slot].masteryLevel==2,'canonical carried slot rejected')
                local after=inv.PayloadJson
                assert(inv:UseMasteryItem(c,'mastery_stone',spends,4,'valid-slot',2).ok and inv.PayloadJson==after,'receipt replay changed')
            end
            local slot='slot1e0' local spends={{slot=slot,count=2,expectedSkillId='skill',expectedCharacterVersion=1}}
            local fingerprint=inv:MasterySpendFingerprint('mastery_stone',{characterId='c'},spends,4)
            inv.PayloadJson=_HttpService:JSONEncode({dataVersion=5,appliedOps={old=true},stackables={mastery_stone=2},
                itemUseBindings={old={fingerprint=fingerprint}}})
            local before=inv.PayloadJson
            assert(inv:UseMasteryItem({characterId='c'},'mastery_stone',spends,4,'old',99).ok
                and inv.PayloadJson==before,'completed historical receipt was retroactively rejected')
        ''')

    def test_noncanonical_slot_keys_cannot_consume_books_into_hidden_slots(self):
        self.h.load_class('PlayerInventorySupportLogic', {'BuildApplySkillStone'})
        self.lua.execute('''
            local policy=_SkillLoadoutPolicyLogic
            _SkillGrowthRuleCatalogLogic.GetMaximumSlotCount=function() return 5 end
            _SkillGrowthRuleCatalogLogic.GetUnlockedSlotCount=function() return 5 end
            _SkillGrowthRuleCatalogLogic.GetSlotPermission=function(_,index)
                if index>=1 and index<=5 and index==math.floor(index) then
                    return {activeAllowed=true,topAllowed=false} end
            end
            local skill={id='new',kind='PASSIVE',grade='COMMON'}
            _SkillDefinitionCatalogLogic={EnsureLoaded=function() return true end,
                CanonicalSkillId=function(_,id) return id=='new' and id or '' end,
                CanonicalOwnedSkillId=function(_,id) return id=='new' and id or '' end,
                GetSkill=function(_,id) return id=='new' and skill or nil end,
                GetOwnedSkill=function(_,id) return id=='new' and skill or nil end,
                LegacyAlias=function(_,id) return id end}
            _UniqueSkillEvolutionCatalogLogic={GetOwned=function(self,...) return self:Get(...) end,Get=function() return nil end}
            policy.MeetsRequirements=function() return {ok=true,skill=skill} end
            local function check(slot,valid)
                local c={promotion=4,skillSlots={slot1='',slot2='',slot3='',slot4='',slot5=''},skillSlotMetadata={schemaVersion=1}}
                local d={dataVersion=3,stackables={['skill_stone.new']=1},appliedOps={}}
                local beforeC,beforeD=_HttpService:JSONEncode(c),_HttpService:JSONEncode(d)
                local r=_PlayerInventorySupportLogic:BuildApplySkillStone(d,c,'new',slot,3,'slot-check',nil)
                if valid then
                    assert(r.ok and c.skillSlots[slot]=='new' and d.stackables['skill_stone.new']==0)
                else
                    assert(not r.ok and r.code=='SKILL_SLOT_INVALID','accepted hidden key '..slot)
                    assert(_HttpService:JSONEncode(c)==beforeC and _HttpService:JSONEncode(d)==beforeD)
                end
            end
            for _,slot in ipairs({'slot01','slot1.0','slot1e0','slot+1','slot 1','slot1 ','slot1.5','slot5e0',
                'slot6','slot'..string.rep('9',400)}) do check(slot,false) end
            for index=1,5 do check('slot'..index,true) end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
