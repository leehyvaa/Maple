"""Authored loadout request owners; native UI/transport ports only are detached."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class SkillLoadoutWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('UIRequestWaitLogic')
        cls.h.load_class('SkillLoadoutUILogic', {'TrackPendingWait','ScheduleIntentProof','FinishIntent','Reload','CanChange',
          'DispatchPendingRequest','RetryPendingRequest','Close','ResetSession','OnUpdate','OnEndPlay'})
        for event in ('OnResult','OnIntentObserved','OnIntentWriteConfirmed'):
            load_authored_handler(cls.h,'SkillLoadoutUILogic',event)

    def setUp(self):
        self.lua.execute('''
          isvalid=function(value)return type(value)=='table'end
          log=function()end;log_warning=function()end;log_error=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)return raw end,
            DecodeObject=function(_,raw)return raw end,Publish=function()error('UNEXPECTED_REWARD_REPLAY')end}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end,FormatLegacy=function(_,text)return text end}
          _SkillLoadoutViewStateLogic={SetOpen=function()end}
          _UIScreenRequestSessionLogic={GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=12}end}
          _UIScreenStateLogic={CurrentScreen='MANAGEMENT'};_PlacementCombatPresenterLogic={Preparing=true}
          local serial=0;_UtilLogic={NewGuid=function()serial=serial+1 return 'id'..serial end}
          calls={};renders=0;status='';enabled=true;snapshots=0
          bridge={RequestLoadCached=function(_,id)table.insert(calls,{op='Load',id=id})end}
          _UserService={LocalPlayer={GetComponent=function()return bridge end}}
          _GameRequestBridgeCharacterLogic={}
          for _,op in ipairs({'EquipUniqueSkill','EquipFifthSlotUniqueSkill','UseSkillStone'})do
            _GameRequestBridgeCharacterLogic['Request'..op]=function(_,owner,...)
              local args={...};table.insert(calls,{op=op,id=args[#args]})
            end
          end
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,owner,op,original,query)
            table.insert(calls,{op='ObservedResult',originalOp=op,original=original,id=query})end}
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          view=_SkillLoadoutUILogic;view:OnEndPlay();view.IsOpen=true;view.Root={Enable=true}
          view.ParentScreen='MANAGEMENT';view.CharacterId='member-a';view.Character={};view.Snapshot={}
          view.Render=function()renders=renders+1 end;view.Status=function(_,text)status=text end
          view.AcceptSnapshot=function()snapshots=snapshots+1 return true end
          function submit(op)
            view.PendingOperation=op or 'UseSkillStone';view.PendingId='original-skill'
            view._T.pendingSkillRequest={characterId='member-a',skillId='skill-a',slot='slot1',inventoryVersion=1,characterVersion=1}
            assert(view:DispatchPendingRequest());return view.PendingIntent
          end
          function reply(op,id,ok,code)
            view:OnResult({Topic='REQUEST_RESULT',Action=op,PayloadJson={clientActionId=id,ok=ok,code=code or 'OK',payloadJson={}}})
          end
        ''')

    def test_native_confirmation_replaces_queued_metadata_with_one_snapshot_read(self):
        self.lua.execute('''
          local intent=submit();reply(intent.operation,intent.id,false,'SAVE_FAILED')
          assert(waiters.PendingReads[intent.owner]~=nil)
          view:OnIntentWriteConfirmed({RequestId=intent.id,RequestOperation='RequestUseSkillStone',StorageOperation='SKILL_STONE_USE'})
          waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='Load' and intent.owner.waitReads==1 and view.PendingIntent==nil)
        ''')

    def test_initial_read_timeout_recovers_twice_without_mutation_and_closes_cleanly(self):
        self.lua.execute('''
          view:Reload();view:Reload();assert(#calls==1)
          waiters:Advance(2);assert(status=='ui.support.loading')
          for i=1,3 do waiters:Advance(10);waiters:Advance(2)end
          assert(#calls==3 and view.PendingId=='' and view.PendingIntent==nil)
          view:Close();waiters:Advance(100);assert(#calls==3 and not view.Root.Enable)
        ''')

    def test_mutation_survives_close_and_never_retransmits_or_paints_another_character(self):
        self.lua.execute('''
          local intent=submit();view:Close();waiters:Advance(10);waiters:Advance(2)
          assert(#calls==2 and calls[2].original==intent.id and view.PendingIntent==intent)
          view.IsOpen=true;view.CharacterId='member-b';local before=renders
          reply('UseSkillStone',intent.id,false,'SAVE_FAILED')
          assert(renders==before and view.PendingIntent==intent and #calls==2)
          assert(not view:CanChange());view:RetryPendingRequest();waiters:Advance(100);assert(#calls==2)
        ''')

    def test_exact_write_confirmation_refreshes_same_view_only_and_never_replays_reward(self):
        self.lua.execute('''
          local intent=submit();waiters:Advance(10);waiters:Advance(2)
          view:OnIntentWriteConfirmed({RequestId=intent.id,RequestOperation='RequestUseSkillStone',StorageOperation='OTHER'})
          assert(view.PendingIntent==intent)
          view:OnIntentWriteConfirmed({RequestId=intent.id,RequestOperation='RequestUseSkillStone',StorageOperation='SKILL_STONE_USE'})
          waiters:Advance(2);assert(view.PendingIntent==nil and #calls==3 and calls[3].op=='Load')
          reply('Load',calls[3].id,true);assert(snapshots==1)
          waiters:Advance(100);assert(#calls==3)
        ''')

    def test_unknown_metadata_never_clears_intent_and_late_known_proof_has_one_snapshot_read(self):
        self.lua.execute('''
          local intent=submit('EquipUniqueSkill');waiters:Advance(10);waiters:Advance(2)
          local event={QueryId=calls[2].id,Operation=intent.operation,RequestId=intent.id,Known=false,Ok=false}
          view:OnIntentObserved(event);waiters:Advance(100);assert(view.PendingIntent==intent and #calls==2)
          event.Known=true;event.Ok=true;view:OnIntentObserved(event);view:OnIntentObserved(event)
          waiters:Advance(2);assert(#calls==3 and calls[3].op=='Load' and view.PendingIntent==nil)
        ''')

    def test_late_closed_response_only_releases_intent_without_payload_or_old_screen(self):
        self.lua.execute('''
          local intent=submit();view:Close();local before=renders
          reply(intent.operation,intent.id,true)
          waiters:Advance(100);assert(view.PendingIntent==nil and #calls==1 and snapshots==0 and renders==before)
        ''')

    def test_normal_unique_response_has_no_extra_read_and_unknown_native_codes_keep_intent(self):
        self.lua.execute('''
          local intent=submit('EquipUniqueSkill');reply(intent.operation,intent.id,true)
          waiters:Advance(100);assert(view.PendingIntent==nil and #calls==1 and snapshots==1)
          intent=submit('UseSkillStone')
          for _,code in ipairs({'1000001','1000004','1000006','ACCOUNT_OPERATION_EXCEPTION','PERSIST_NOT_READY'})do
            reply(intent.operation,intent.id,false,code);assert(view.PendingIntent==intent)
          end
          waiters:Advance(2);assert(#calls==3 and calls[3].op=='ObservedResult')
        ''')

    def test_flag_off_keeps_finite_presentation_and_original_intent_then_on_observes_once(self):
        self.lua.execute('''
          local intent=submit();enabled=false;waiters:Advance(10);view:OnUpdate(1)
          assert(view.PendingId=='' and not view.PendingRetryReady and view.PendingIntent==intent and #calls==1)
          enabled=true;view:OnUpdate(1);waiters:Advance(2);assert(#calls==2)
          view:OnEndPlay();waiters:Advance(100);assert(view.PendingIntent==nil and #calls==2)
        ''')


if __name__=='__main__':unittest.main()
