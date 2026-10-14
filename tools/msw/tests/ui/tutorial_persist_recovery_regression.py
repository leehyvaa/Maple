"""Authored tutorial queue and idempotent progress; grants are never replayed here."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.builder-work/ui-review-deps'))
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness


class TutorialPersistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('TutorialFlowLogic',{'Persist','PumpPersist','ClearPersistQueue','CompletePersist'})
        cls.h.load_class('TutorialProgressSupportLogic')

    def setUp(self):
        self.lua.execute('''
            function log()end;function log_warning()end
            function isvalid(v)return v~=nil end
            sent={}; view=_TutorialFlowLogic;view._T={requestTimeoutSeconds=10}
            view.ActiveFlowId='FLOW_MAIN';view.ActiveStepId='A';view.GrantGeneration=1
            view.Completed=false;view.Skipped=false;view:ClearPersistQueue()
            _UIScreenStateLogic={AccountMaintenanceBlocked=false}
            bridge={InvalidateSnapshotCache=function()end}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            _GameRequestBridgeTutorialLogic={RequestPersist=function(_,b,flow,step,completed,skipped,generation,id)
                table.insert(sent,{flow=flow,step=step,generation=generation,id=id})end}
        ''')

    def check(self,s): self.lua.execute(s)

    def test_duplicate_inflight_and_confirmed_are_suppressed(self):
        self.check("view:Persist();view:Persist();assert(#sent==1);view:CompletePersist(true);view:Persist();assert(#sent==1)")

    def test_latest_unsent_step_is_not_lost(self):
        self.check("view:Persist();view.ActiveStepId='B';view:Persist();view.ActiveStepId='C';view:Persist();assert(#sent==1);view:CompletePersist(true);view:PumpPersist(0);assert(#sent==2 and sent[2].step=='C')")

    def test_timeout_retries_only_three_times(self):
        self.check("view:Persist();for i=1,12 do view:PumpPersist(12)end;assert(#sent==3 and view.LatestPersistRequestId=='')")

    def test_new_generation_never_resends_old_progress(self):
        self.check("view:Persist();view.GrantGeneration=2;view:PumpPersist(12);assert(#sent==1);view:ClearPersistQueue();view:Persist();assert(#sent==2 and sent[2].generation==2)")

    def test_maintenance_barrier_prevents_retry_flood(self):
        self.check("view:Persist();_UIScreenStateLogic.AccountMaintenanceBlocked=true;for i=1,30 do view:PumpPersist(20)end;assert(#sent==1)")

    def test_client_end_session_retires_pending(self):
        self.check("view:Persist();view.ActiveStepId='B';view:Persist();view:ClearPersistQueue();view:PumpPersist(30);assert(#sent==1)")

    def test_server_same_confirmed_step_does_not_write_or_increment_version(self):
        self.check('''
            data={dataVersion=7,gold=12111,tutorialState={grantGeneration=1,flowId='FLOW_MAIN',stepId='A'}}
            writes=0
            _UIPresentationFeatureCatalogLogic={BuildTutorialCatalog=function()return {stepIndexById={['FLOW_MAIN:A']=1,['FLOW_MAIN:B']=2}}end}
            _PersistenceDomainRegistryLogic.ResourcesKey='Resources'
            resource={PayloadJson='original',CreateWorkingCopy=function()return data end,
                ApplySupportPayload=function()end,RestorePayload=function()end}
            save={DomainGenerations={Resources=0},SavedDomainGenerations={Resources=0},
                MarkDomainDirty=function()end,SaveAtomicKeysAndWait=function()writes=writes+1;return true end}
            owner={GetComponent=function(_,name)if name=='script.PlayerResourceComponent'then return resource end;return save end}
            local r=_TutorialProgressSupportLogic:Persist(owner,'FLOW_MAIN','A',false,false,1)
            assert(r.ok and r.code=='ALREADY_SAVED' and writes==0 and data.dataVersion==7 and data.gold==12111)
            r=_TutorialProgressSupportLogic:Persist(owner,'FLOW_MAIN','A',false,false,2)
            assert(not r.ok and writes==0)
        ''')


if __name__=='__main__': unittest.main()
