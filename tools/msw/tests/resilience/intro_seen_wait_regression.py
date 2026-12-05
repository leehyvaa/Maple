"""Seen-card writes retain one identity; silence never authorizes another mutation."""
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
sys.path.insert(0, str(ROOT/'tools/msw/tests/ui'))
from ui_request_ownership_regression import load_authored_handler


class IntroSeenWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness(); cls.lua = cls.h.lua
        for name in ('UIRequestWaitLogic', 'AutoRequestRecoveryLogic', 'FeatureIntroCardLogic'):
            cls.h.load_class(name)
        load_authored_handler(cls.h, 'FeatureIntroCardLogic', 'OnSnapshotResult')

    def setUp(self):
        self.lua.execute('''
            function isvalid(v)return v~=nil end;function log()end;function log_warning()end
            cards=_FeatureIntroCardLogic;waits=_UIRequestWaitLogic;cards:OnEndPlay();waits:OnEndPlay()
            enabled=true;waits:RegisterPolicyPort({enabled=function()return enabled end})
            writes={};queries={};navigations=0;invalidates=0
            bridge={InvalidateSnapshotCache=function()invalidates=invalidates+1 end,
                RequestLoadCached=function()error('no full account reload')end}
            player={GetComponent=function(_,name)assert(name=='script.GameRequestBridgeComponent');return bridge end}
            _UserService={LocalPlayer=player}
            _GameRequestBridgeTutorialLogic={RequestMarkIntroCardSeen=function(_,b,key,id)
                assert(b==bridge);table.insert(writes,{key=key,id=id})end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                table.insert(queries,{op=op,id=id,q=q})end}
            _UIScreenStateLogic={CurrentScreen='HOME',Navigate=function()navigations=navigations+1 end}
            _OnboardingPresentationGateLogic={}
            cards.SeenCards={};cards.PendingTriggers={};cards.PageByCard={};cards.Catalog={cardsByKey={}}
            function tick(dt)waits:Advance(dt);cards:OnUpdate(dt)end
            function reply(ok,code,id)return cards:SeenResponse({clientActionId=id or writes[#writes].id,ok=ok,code=code})end
            function mark(key)cards:Forget(key);cards:PersistSeen(key)end
        ''')

    def check(self, source): self.lua.execute(source)

    def test_normal_seen_ack_has_no_observation_or_extra_write(self):
        self.check("mark('A');assert(reply(true,'OK'));tick(20);assert(#writes==1 and #queries==0 and invalidates==1 and cards.UnconfirmedSeen.A==nil)")

    def test_silence_preserves_original_id_and_sends_metadata_only_once(self):
        self.check("mark('A');local id=writes[1].id;tick(2);tick(2);for i=1,20 do tick(10)end;assert(#writes==1 and #queries==1 and cards.LatestRequestId==id and cards.SeenCards.A and navigations==0)")

    def test_unknown_result_is_not_inferred_as_a_dropped_write(self):
        self.check("mark('A');tick(2);tick(2);local q=queries[1];cards:SeenProof(q.id,q.op,q.q,false,false);tick(100);assert(#writes==1 and cards.UnconfirmedSeen.A and cards.LatestRequestId~='')")

    def test_successful_metadata_releases_the_next_mark_without_replaying_first(self):
        self.check("mark('A');mark('B');tick(2);tick(2);local q=queries[1];cards:SeenProof(q.id,q.op,q.q,true,true);assert(#writes==2 and writes[2].key=='B' and cards.UnconfirmedSeen.A==nil);assert(writes[1].id~=writes[2].id)")

    def test_exact_write_confirmation_finishes_without_an_account_reload(self):
        self.check("mark('A');tick(2);cards:SeenProof(writes[1].id,'RequestMarkIntroCardSeen','',true,true);tick(10);assert(#queries==0 and #writes==1 and cards.UnconfirmedSeen.A==nil)")

    def test_unrelated_metadata_and_write_confirmation_do_not_finish_mark(self):
        self.check("mark('A');cards:SeenProof(writes[1].id,'RequestPersist','',true,true);cards:SeenProof('other','RequestMarkIntroCardSeen','',true,true);tick(2);tick(2);cards:SeenProof(writes[1].id,'TutorialIntroCard','other',true,true);assert(cards.UnconfirmedSeen.A and cards.LatestRequestId~='')")

    def test_only_explicit_admission_rejection_retries_same_id_at_most_three_times(self):
        self.check("mark('A');local id=writes[1].id;for i=1,3 do reply(false,'RATE_LIMITED',id);tick(2)end;tick(100);assert(#writes==3 and writes[2].id==id and writes[3].id==id and cards.LatestRequestId=='' and cards.SeenCards.A)")

    def test_save_uncertainty_does_not_retry_even_with_policy_enabled(self):
        self.check("mark('A');reply(false,'SAVE_FAILED');tick(2);tick(100);assert(#writes==1 and #queries==1 and cards.UnconfirmedSeen.A)")

    def test_switch_off_keeps_deadline_counters_and_local_dismissal(self):
        self.check("enabled=false;mark('A');tick(2);tick(8);assert(#writes==1 and #queries==0 and cards.SeenCards.A and waits.Counters['TutorialIntroCard:VISUAL'].timedOut==1 and waits.Counters['TutorialIntroCard:HARD'].timedOut==1 and next(waits.Entries)==nil)")

    def test_reenable_resumes_observation_without_resetting_attempt_count(self):
        self.check("enabled=false;mark('A');tick(10);enabled=true;tick(0);tick(2);assert(#writes==1 and #queries==1 and cards.SeenSendCount.A==1)")

    def test_normal_snapshot_can_confirm_seen_without_request_replay(self):
        self.check("mark('A');tick(2);cards:ApplyTutorialState({seenCards={A=true}});cards:ConfirmSeen({seenCards={A=true}});tick(10);assert(cards.LatestRequestId=='' and cards.UnconfirmedSeen.A==nil and #writes==1 and #queries==0)")

    def test_client_lifetime_end_retires_proof_without_reopening_or_carrying_ids(self):
        self.check("mark('A');local id=writes[1].id;cards:OnEndPlay();cards:SeenProof(id,'RequestMarkIntroCardSeen','',true,true);tick(20);assert(cards.LatestRequestId=='' and next(cards._T.seenRequests)==nil and #writes==1 and #queries==0 and navigations==0)")

    def test_deterministic_rejection_does_not_block_other_optional_marks(self):
        self.check("mark('A');mark('B');tick(2.1);reply(false,'CARD_UNKNOWN',writes[1].id);assert(#writes==2 and writes[2].key=='B' and cards.SeenCards.A and cards.UnconfirmedSeen.A)")

    def test_actual_finish_card_gate_consumer_exception_preserves_dismissal_and_original_seen_write(self):
        self.check('''
            enabled=false
            cards.Catalog.cardsByKey.A={pages={{helpKey='synthetic'}}}
            cards.OpenCardKey='A';cards.PendingTriggers={'A'}
            _OnboardingPresentationGateLogic=setmetatable({},{__newindex=function()error('INTRO_GATE_CONSUMER_FAILURE')end})
            assert(pcall(function()cards:FinishCard('A',true)end),'gate consumer prevented seen persistence')
            assert(cards.OpenCardKey=='' and cards.SeenCards.A and #cards.PendingTriggers==0 and #writes==1)
            local id=writes[1].id;tick(2);tick(8);tick(100)
            assert(cards.LatestRequestId==id and #writes==1 and #queries==0 and navigations==0)
            cards:SeenProof(id,'RequestMarkIntroCardSeen','',true,true)
            assert(cards.LatestRequestId=='' and cards.UnconfirmedSeen.A==nil and #writes==1)
        ''')

    def test_actual_ack_consumer_cache_failure_cannot_lose_next_original_mark_or_replay_first(self):
        self.check('''
            mark('A');mark('B');local first=writes[1].id;tick(2.1)
            bridge.InvalidateSnapshotCache=function()error('CACHE_CONSUMER_FAILURE')end
            _UIPresentationEventBusLogic={
                DecodePresentationEnvelope=function()return {clientActionId=first,ok=true,payloadJson='synthetic'}end,
                DecodeObject=function()return {tutorialState={seenCards={A=true}}}end}
            assert(pcall(function()cards:OnSnapshotResult({Topic='REQUEST_RESULT',Action='TutorialIntroCard',PayloadJson='synthetic'})end))
            assert(cards.UnconfirmedSeen.A==nil and #writes==2 and writes[2].key=='B' and writes[2].id~=first)
            local second=writes[2].id;enabled=false;tick(10);tick(100)
            assert(#writes==2 and cards.LatestRequestId==second and cards.SeenCards.A and cards.SeenCards.B)
            cards:SeenProof(second,'RequestMarkIntroCardSeen','',true,true);tick(100)
            assert(cards.LatestRequestId=='' and cards.UnconfirmedSeen.B==nil and #writes==2)
        ''')


if __name__ == '__main__': unittest.main()
