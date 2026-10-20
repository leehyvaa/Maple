"""Authored objective claim ownership and bounded proof queries, with local UI/RPC ports."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class ObjectiveClaimWaitTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ('UIRequestWaitLogic','UIScreenRequestSessionLogic','QuestAchievementUILogic'):
            self.h.load_class(name)
        for name in ('OnRequestResult','OnObjectiveObserved','OnObjectiveWriteConfirmed'):
            load_authored_handler(self.h,'QuestAchievementUILogic',name)
        self.lua.execute('''
            view=_QuestAchievementUILogic;view._T={};view.ScreenRoot={Enable=true};view.StatusText={Text=''}
            view.Kind='QUEST';view.PendingRequestId='';view.PendingClaimId='';view.RefreshElapsed=0
            view.ChoiceIndexes={};row={objectiveId='one',kind='QUEST',state='COMPLETABLE',rewardChoices={}}
            view.Rows={row};initial=view.Rows;mutations={};reads={};proofs={};rewards=0;signals=0;enabled=true
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            _UIScreenRequestSessionLogic.OperationsPolicy={UI_REQUEST_TIMEOUT_SECONDS=10}
            view.RequestSession=_UIScreenRequestSessionLogic:Begin()
            view.GetBridge=function()return {}end;view.FilterRows=function()end;view.Copy=function(_,key)return key end
            view.AcquiredEntries=function(_,row)return {row.objectiveId}end
            view.ShowAcquired=function()rewards=rewards+1 end
            local serial=0;_UtilLogic.NewGuid=function()serial=serial+1;return tostring(serial)end
            isvalid=function(v)return type(v)=='table'end
            _ToastPresenterLogic={ShowLocalized=function()end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,t,a,p)return p end,
                DecodeObject=function(_,v)return type(v)=='table' and v or nil end,
                Publish=function()signals=signals+1 end}
            _GameRequestBridgeFeatureLogic={
                RequestGetObjectives=function(_,b,id)reads[#reads+1]=id end,
                RequestClaimObjective=function(_,b,obj,id)mutations[#mutations+1]={op='ClaimObjective',id=id,target=obj}end,
                RequestClaimObjectiveChoice=function(_,b,obj,choice,id)mutations[#mutations+1]={op='ClaimObjectiveChoice',id=id,target=obj,choice=choice}end,
                RequestClaimAllObjectives=function(_,b,kind,id)mutations[#mutations+1]={op='ClaimAllObjectives',id=id,target=kind}end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                proofs[#proofs+1]={op=op,id=id,q=q}end}
            function tick(n)_UIRequestWaitLogic:Advance(n);view:OnUpdate(n)end
            function reply(op,id,ok,payload,code)
                view:OnRequestResult({Topic='REQUEST_RESULT',Action=op,PayloadJson={clientActionId=id,
                    ok=ok,code=code or 'OK',payloadJson=payload or {requestId=id}}})
            end
            function proof(known,ok)
                local q=proofs[#proofs]
                view:OnObjectiveObserved({QueryId=q.q,Operation=q.op,RequestId=q.id,Known=known,Ok=ok})
            end
        ''')

    def test_unknown_claim_never_replays_or_recalculates_rewards_and_proof_reads_once(self):
        self.lua.execute('''
            view:ClaimRow(row);local pending=view._T.objectiveClaim;local id=mutations[1].id
            reply('ClaimObjective',id,false,nil,'ATOMIC_COMMIT_UNCERTAIN')
            tick(2);proof(false,false);tick(30)
            view:ClaimRow(row);view:ClaimAll()
            assert(#mutations==1 and #proofs==1 and #reads==0 and view.Rows==initial and rewards==0)
            proof(true,true);tick(2);assert(#reads==1 and view.PendingClaimId=='')
            reply('GetObjectives',reads[1],true,{requestId=reads[1],objectives={{objectiveId='one',state='CLAIMED'}}})
            assert(view:IsObjectiveClaimed('one') and rewards==0 and #mutations==1)
        ''')

    def test_claim_survives_navigation_and_hidden_proof_never_shows_rewards_or_tutorial(self):
        self.lua.execute('''
            view:ClaimRow(row);local id=mutations[1].id
            tick(10);tick(2);view:ResetSession();proof(true,true)
            assert(view.PendingClaimId=='' and rewards==0 and signals==0 and #reads==0)
            view:Open('QUEST');tick(2)
            assert(#reads==1 and #mutations==1 and view.Rows==initial)
        ''')

    def test_pending_claim_reopen_cannot_grant_another_claim_or_reset_query_budget(self):
        self.lua.execute('''
            view:ClaimRow(row);tick(10);tick(2);local id=mutations[1].id
            view:ResetSession();view:Open('QUEST');view:ClaimRow(row);tick(30)
            assert(view.PendingClaimId==id and #mutations==1 and #proofs==1 and #reads==0)
            reply('ClaimObjective',id,true,{requestId=id});tick(2)
            assert(#reads==1 and view.PendingClaimId=='' and rewards==0)
        ''')

    def test_exact_account_proof_and_off_switch_keep_claim_all_frozen(self):
        self.lua.execute('''
            enabled=false;view:ClaimAll();local id=mutations[1].id;tick(30)
            assert(#proofs==0 and #reads==0 and view.PendingClaimId==id and view.StatusText.Text=='')
            view:OnObjectiveWriteConfirmed({RequestId=id,RequestOperation='RequestClaimAllObjectives',StorageOperation='OBJECTIVE_CLAIM'})
            assert(view.PendingClaimId==id)
            view:OnObjectiveWriteConfirmed({RequestId=id,RequestOperation='RequestClaimAllObjectives',StorageOperation='OBJECTIVE_CLAIM_ALL'})
            assert(view.PendingClaimId=='')
            enabled=true;view:OnUpdate(0);tick(2)
            assert(#reads==1 and #mutations==1 and rewards==0)
        ''')

    def test_normal_fast_claim_preserves_reward_feedback_and_unknown_snapshot_never_defaults(self):
        self.lua.execute('''
            view:ClaimRow(row);local id=mutations[1].id
            reply('ClaimObjective',id,true,{requestId=id})
            assert(rewards==1 and #reads==1 and view.PendingClaimId=='')
            reply('GetObjectives',reads[1],true,{requestId=reads[1]})
            assert(view.Rows==initial and not _UIScreenRequestSessionLogic:CanRequest(view.RequestSession))
        ''')

    def test_lost_postproof_read_retires_display_without_resetting_read_budget(self):
        self.lua.execute('''
            view:ClaimRow(row);tick(10);tick(2);proof(true,true);tick(2)
            assert(#reads==1 and view.PendingRequestId~='')
            tick(10);tick(100);view:ClaimRow(row)
            assert(view.PendingRequestId=='' and view.PendingClaimId=='' and view.StatusText.Text=='')
            assert(#reads==1 and #mutations==1 and rewards==0 and view.Rows==initial)
        ''')


if __name__=='__main__':unittest.main()
