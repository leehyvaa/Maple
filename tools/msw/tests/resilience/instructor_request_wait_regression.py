"""Instructor mutation observers run authored UI handlers with native transport ports detached."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class InstructorRequestWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('UIRequestWaitLogic');cls.h.load_class('MaintenanceInstructorRequestRecoveryLogic')
        cls.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {'Install','GetContext','SupportAssignFirstInstructor',
          'SupportBeginInstructorRequest','SupportRetryInstructorRequest','SupportDispatchInstructorRequest','SupportAdvanceInstructorRequest','SupportHandleInstructorResult'})
        for name in ('OnObserved','OnWriteConfirmed','OnPresentation'):
            load_authored_handler(cls.h,'MaintenanceInstructorRequestRecoveryLogic',name)

    def setUp(self):
        self.lua.execute('''
          log=function()end;log_warning=function()end;log_error=function()end
          isvalid=function(v)return type(v)=='table'end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();enabled=true
          waiters:RegisterPolicyPort({enabled=function()return enabled end})
          recovery=_MaintenanceInstructorRequestRecoveryLogic;recovery:OnEndPlay()
          serial=0;_UtilLogic={NewGuid=function()serial=serial+1 return 'id'..serial end}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
          _UIScreenStateLogic={CurrentScreen='MANAGEMENT'}
          _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return type(raw)=='table' and raw or nil end,
            DecodePresentationEnvelope=function(_,topic,op,raw)return raw end}
          calls={};renders=0;applied=0;picker=true;selected='instructor-a';member='member-a';temp={maintenanceOpenedAt=1}
          snapshot={lifecycle={instructors={['instructor-a']={assignedCharacterId=''}}}}
          bridge={RequestLoadCached=function(_,id,fresh)table.insert(calls,{op='Load',id=id,fresh=fresh})end}
          context={ScreenRoot={Enable=true},StatusText={},GetTemp=function()return temp end,GetBridge=function()return bridge end,
            GetSnapshot=function()return snapshot end,SetSnapshot=function(v)snapshot=v;applied=applied+1 end,
            GetSelectedInstructorId=function()return selected end,GetSelectedCharacterId=function()return member end,
            SetSelectedInstructorId=function(v)selected=v end,RefreshDynamicSelections=function()end,
            RefreshInstructorRequest=function(done)renders=renders+1;if done then picker=false end end,
            ReleaseInstructorWait=function()picker=false end}
          support=_ExpeditionMaintenanceLifecycleSupportLogic;support:Install('default',context)
          _GameRequestBridgeFacilityLogic={}
          for _,op in ipairs({'AssignLifecycleInstructor','UnassignLifecycleInstructor','ReleaseLifecycleInstructor'})do
            _GameRequestBridgeFacilityLogic['Request'..op]=function(_,b,...)local args={...};table.insert(calls,{op=op,id=args[#args],args=args})end
          end
          _GameRequestBridgeCharacterLogic={RequestCharacterMetaInstructorTendency=function(_,b,id,tendency,request)
            table.insert(calls,{op='InstructorTendency',id=request,instructor=id,tendency=tendency})end}
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)
            table.insert(calls,{op='ObservedResult',originalOp=op,original=id,id=query})end}
          function begin(op)
            support:SupportBeginInstructorRequest('default',op or 'AssignLifecycleInstructor','member-a','agi')
            return recovery.Intent
          end
          function reply(op,id,ok,payload,code)
            return recovery:Consume(op,{clientActionId=id,ok=ok,code=code or 'OK',payloadJson=payload or {requestId=id}})
          end
          function assigned()return {lifecycle={instructors={['instructor-a']={assignedCharacterId='member-a'}}}}end
        ''')

    def test_native_proof_replaces_queued_metadata_and_duplicate_proof_keeps_read_deadline(self):
        self.lua.execute('''
          local intent=begin();reply(intent.operation,intent.requestId,false,nil,'SAVE_FAILED')
          local e={RequestId=intent.requestId,RequestOperation='RequestAssignLifecycleInstructor',StorageOperation='LIFECYCLE_INSTRUCTOR_ASSIGN'}
          recovery:OnWriteConfirmed(e);waiters:Advance(1);recovery:OnWriteConfirmed(e);waiters:Advance(1)
          assert(#calls==2 and calls[2].op=='Load' and intent.owner.waitReads==1)
        ''')

    def test_failed_metadata_after_native_proof_cannot_erase_confirmed_assignment(self):
        self.lua.execute('''
          local intent=begin();reply(intent.operation,intent.requestId,false,nil,'SAVE_FAILED');waiters:Advance(2)
          local query=calls[2].id
          recovery:OnWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestAssignLifecycleInstructor',StorageOperation='LIFECYCLE_INSTRUCTOR_ASSIGN'})
          recovery:OnObserved({Operation=intent.operation,RequestId=intent.requestId,QueryId=query,Known=true,Ok=false})
          waiters:Advance(2)
          assert(recovery.Intent==intent and intent.confirmed and #calls==3 and calls[3].op=='Load')
        ''')

    def test_normal_assignment_commits_once_and_adds_no_recovery_read(self):
        self.lua.execute('''
          local intent=begin();reply(intent.operation,intent.requestId,true,assigned());waiters:Advance(100)
          assert(#calls==1 and recovery.Intent==nil and applied==1 and not picker and temp.instructorRequest==nil)
        ''')

    def test_normal_tendency_retains_exactly_one_existing_snapshot_read_even_when_off(self):
        self.lua.execute('''
          enabled=false;local intent=begin('InstructorTendency');reply(intent.operation,intent.requestId,true)
          assert(#calls==2 and calls[2].op=='Load' and calls[2].fresh)
          reply('Load',calls[2].id,true,assigned());waiters:Advance(100)
          assert(#calls==2 and recovery.Intent==nil and applied==1)
        ''')

    def test_silence_releases_picker_then_queries_original_and_reads_only_after_known_proof(self):
        self.lua.execute('''
          local intent=begin();waiters:Advance(2);assert(not picker and recovery.Intent==intent)
          waiters:Advance(8);waiters:Advance(2);assert(#calls==2 and calls[2].original==intent.requestId)
          local e={Operation=intent.operation,RequestId=intent.requestId,QueryId=calls[2].id,Known=false,Ok=false}
          recovery:OnObserved(e);waiters:Advance(100);assert(#calls==2 and recovery.Intent==intent)
          e.Known=true;e.Ok=true;recovery:OnObserved(e);waiters:Advance(2)
          assert(#calls==3 and calls[3].op=='Load');reply('Load',calls[3].id,true,assigned())
          assert(recovery.Intent==nil and applied==1)
        ''')

    def test_unknown_assignment_never_replays_or_discards_identity_on_selection_change(self):
        self.lua.execute('''
          local intent=begin();reply(intent.operation,intent.requestId,false,nil,'SAVE_FAILED')
          selected='instructor-b';temp.maintenanceOpenedAt=2;recovery:OnUpdate(1)
          support:SupportAdvanceInstructorRequest('default',10);support:SupportRetryInstructorRequest('default')
          support:SupportBeginInstructorRequest('default','ReleaseLifecycleInstructor','','');waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='ObservedResult' and recovery.Intent==intent and temp.instructorRequest==intent)
          local before=renders;reply(intent.operation,intent.requestId,true,assigned());waiters:Advance(100)
          assert(recovery.Intent==nil and applied==0 and renders==before and #calls==2)
        ''')

    def test_off_pauses_new_proof_reads_but_not_deadlines_and_on_keeps_original(self):
        self.lua.execute('''
          local intent=begin();enabled=false;waiters:Advance(2);waiters:Advance(8)
          assert(not picker and intent.waitExpired and #calls==1)
          enabled=true;recovery:OnUpdate(1);waiters:Advance(2)
          assert(#calls==2 and calls[2].original==intent.requestId)
          recovery:OnEndPlay();waiters:Advance(100);assert(#calls==2 and recovery.Intent==nil)
        ''')

    def test_confirmed_unreadable_payload_uses_two_finite_reads_without_permanent_ui_lock(self):
        self.lua.execute('''
          local intent=begin();reply(intent.operation,intent.requestId,true,'broken');waiters:Advance(2)
          assert(intent.confirmed and calls[2].op=='Load' and not picker)
          reply('Load',calls[2].id,false,nil,'1000006');waiters:Advance(2)
          reply('Load',calls[3].id,false,nil,'1000006');waiters:Advance(100)
          assert(recovery.Intent==nil and #calls==3 and applied==0 and context.StatusText.Text=='ui.support.domain_unavailable')
        ''')

    def test_exact_write_proof_releases_root_and_ignores_foreign_reason(self):
        self.lua.execute('''
          local intent=begin('ReleaseLifecycleInstructor')
          recovery:OnWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestReleaseLifecycleInstructor',StorageOperation='OTHER'})
          assert(not intent.confirmed and picker)
          recovery:OnWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestReleaseLifecycleInstructor',StorageOperation='LIFECYCLE_INSTRUCTOR_RELEASE'})
          assert(intent.confirmed and not picker);context.ScreenRoot.Enable=false;recovery:OnUpdate(1);waiters:Advance(100)
          assert(recovery.Intent==nil and #calls==1 and applied==0)
        ''')

    def test_pre_dispatch_render_exception_has_finite_cleanup_without_a_mutation_or_query(self):
        self.lua.execute('''
          context.RefreshInstructorRequest=function()error('RENDER_FAILED')end
          assert(not pcall(function()begin()end));waiters:Advance(2);waiters:Advance(8)
          assert(not picker and recovery.Intent==nil and #calls==0)
        ''')

    def test_first_free_assignment_also_uses_original_observer_and_never_reselects(self):
        self.lua.execute('''
          support:SupportAssignFirstInstructor('default');local intent=recovery.Intent
          assert(#calls==1 and intent.instructorId=='instructor-a')
          support:SupportAssignFirstInstructor('default');assert(#calls==1)
          waiters:Advance(10);waiters:Advance(2)
          assert(#calls==2 and calls[2].original==intent.requestId and calls[1].args[1]=='instructor-a')
        ''')


if __name__=='__main__':unittest.main()
