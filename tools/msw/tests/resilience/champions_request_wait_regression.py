"""Actual championship facade and SDK; shared storage/read projection costs are explicit host ports."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler

class ChampionsRequestWaitTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ('HeadquartersUILogic','ChampionsRequestRecoveryLogic','ChampionsSeasonObservationLogic','UIRequestWaitLogic'):
            self.h.load_class(name)
        load_authored_handler(self.h,'HeadquartersUILogic','OnHeadquartersRequestResult')
        load_authored_handler(self.h,'ChampionsRequestRecoveryLogic','OnObserved')
        load_authored_handler(self.h,'ChampionsRequestRecoveryLogic','OnBusinessConfirmed')
        self.lua.execute("""
            v=_HeadquartersUILogic;r=_ChampionsRequestRecoveryLogic;reads={};proofs={};applied={};submitted=0;enabled=true
            v._T={championsSeason={seasonId='season1'},hqReadIds={},hqReadScreens={},hqMutationIds={},hqMutationScreens={}}
            v.ScreenRoot={Enable=true};v.CurrentScreen='CHAMPIONS';v.SelectedLeague='TRACK_A';v.StrategySelection={draft=true}
            v.GetBridge=function()return {}end;v.SetState=function(_,state,message)v._T.state=state end
            v.RefreshChampionsActionButtons=function()end
            notices=0;v.ShowToast=function()notices=notices+1 end
            v.HandleHeadquartersSeasonResult=function(_,op,value)applied[#applied+1]={op=op,value=value};v._T.championsSeason=value.season end
            v.ShowChampionsRequestFailure=function(_,op,code)v._T.failure=code end
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME'}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)return key=='CHAMPIONS_REFRESH_TICK_SECONDS' and 5 or 30 end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return raw end,DecodePresentationEnvelope=function(_,topic,op,value)return value end}
            _GameRequestBridgeSeasonLogic={RequestGetSeason=function(_,b,id)reads[#reads+1]={id=id,legacy=true}end,
                RequestObserveSeason=function(_,b,season,id)reads[#reads+1]={id=id,season=season}end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)proofs[#proofs+1]={op=op,id=id,q=q}end}
            _UtilLogic.ElapsedSeconds=0
            function tick(dt)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+dt;_UIRequestWaitLogic:Advance(dt);r:OnUpdate(dt)end
            function begin(op,id)if v:BeginChampionsMutation(op or 'RegisterSeason',id or 'original')then submitted=submitted+1 end end
            function reply(op,id,ok,payload,code)v:OnHeadquartersRequestResult({Action=op,PayloadJson={ok=ok,clientActionId=id,payloadJson=payload or {},code=code or 'OK'}})end
            function proof(known,ok)local q=proofs[#proofs];r:OnObserved({Operation=q.op,RequestId=q.id,QueryId=q.q,Known=known,Ok=ok})end
        """)

    def test_fast_commands_keep_the_existing_view_path_without_additional_queries(self):
        self.lua.execute("begin('SubmitChampionsRound');reply('SubmitChampionsRound','original',true,{season={seasonId='season1'}});assert(#applied==1 and applied[1].op=='SubmitChampionsRound' and #reads==0 and #proofs==0 and r.Intent==nil)")

    def test_exact_shared_business_proof_cancels_queued_metadata_and_reads_once_without_replay(self):
        self.lua.execute("""
            begin('SubmitChampionsRound');tick(2)
            r:OnBusinessConfirmed({Family='MARKET_BIDS',RequestId='original',RequestOperation='RequestSubmitChampionsRound'})
            r:OnBusinessConfirmed({Family='CHAMPIONS_SEASON',RequestId='other',RequestOperation='RequestSubmitChampionsRound'})
            assert(not r.Intent.confirmed)
            r:OnBusinessConfirmed({Family='CHAMPIONS_SEASON',RequestId='original',RequestOperation='RequestSubmitChampionsRound'})
            tick(2);assert(#reads==1 and #proofs==0 and submitted==1)
            r:OnBusinessConfirmed({Family='CHAMPIONS_SEASON',RequestId='original',RequestOperation='RequestSubmitChampionsRound'})
            tick(2);assert(#reads==1)
            reply('ObserveSeason',reads[1].id,true,{season={seasonId='season1'}})
            assert(r.Intent==nil and #applied==1 and applied[1].op=='ObserveSeason')
        """)

    def test_each_shared_command_retains_original_identity_and_releases_ui_at_two_seconds(self):
        for operation in ('RegisterSeason','JoinChampionsQueue','SubmitChampionsRound'):
            with self.subTest(operation=operation):
                self.lua.globals().tested_operation=operation
                self.lua.execute("r:OnEndPlay();reads={};proofs={};submitted=0;v._T.hqMutationIds={};begin(tested_operation);tick(2);assert(v._T.state=='CONTENT' and r.Intent.id=='original');for i=1,20 do tick(10);begin(tested_operation,'new')end;assert(submitted==1 and #proofs==1 and #reads==0)")

    def test_lost_success_metadata_reserves_one_pure_read_without_automatic_replay_navigation(self):
        self.lua.execute("begin('SubmitChampionsRound');tick(2);tick(2);proof(true,true);tick(2);assert(#reads==1 and not reads[1].legacy and reads[1].season=='season1');reply('ObserveSeason',reads[1].id,true,{season={seasonId='season1'},championshipJob={result={replay={}}}});assert(r.Intent==nil and applied[1].op=='ObserveSeason' and submitted==1)")

    def test_unknown_reply_and_unrelated_snapshot_cannot_release_original_shared_effect(self):
        self.lua.execute("begin();reply('RegisterSeason','original',false,nil,'SEASON_SAVE_1000001');reply('GetSeason','other',true,{season={seasonId='season1'}});tick(2);proof(false,false);begin('JoinChampionsQueue','new');assert(submitted==1 and r.Intent.id=='original' and #applied==0)")

    def test_closed_or_new_visit_gets_no_late_replay_and_keeps_draft(self):
        self.lua.execute("begin();r:Leave();v.CurrentScreen='HOME';tick(2);proof(true,true);assert(r.Intent==nil and #reads==0 and #applied==0 and v.StrategySelection.draft);reply('RegisterSeason','original',true,{season={}});assert(#applied==0)")

    def test_initial_read_has_two_pure_retries_and_periodic_poll_cannot_reset_budget(self):
        self.lua.execute("assert(v:RequestSeasonRefresh(false));for i=1,12 do tick(10);tick(2);v:RequestSeasonRefresh(true)end;assert(#reads==3 and reads[1].legacy and not reads[2].legacy and not reads[3].legacy and r.ViewUnavailable and v._T.state=='CONTENT');begin();assert(submitted==0)")

    def test_failed_confirmed_read_does_not_unlock_stale_actions_or_start_unbounded_polling(self):
        self.lua.execute("begin();tick(2);tick(2);proof(true,true);tick(2);reply('ObserveSeason',reads[1].id,false,nil,'SEASON_LOAD_1000004');for i=1,10 do tick(10);v:RequestSeasonRefresh(true)end;assert(r.Intent==nil and r.ViewUnavailable and #reads==1);begin('RegisterSeason','second');assert(submitted==1)")

    def test_off_has_finite_display_and_does_not_drop_the_pending_observation(self):
        self.lua.execute("enabled=false;begin();tick(30);assert(v._T.state=='CONTENT' and #proofs==0);enabled=true;tick(2);tick(2);assert(#proofs==1 and r.Intent.id=='original')")

    def test_duplicate_metadata_does_not_delay_query_and_navigation_cancels_queued_read(self):
        self.lua.execute("begin();tick(2);tick(2);proof(true,true);tick(1);proof(true,true);tick(1);assert(#reads==1);r:Leave();assert(r.Intent==nil and #applied==0)")

    def test_all_four_commands_and_initial_read_keep_exact_off_deadlines(self):
        for operation in ('RegisterSeason','JoinChampionsQueue','SubmitChampionsRound','LeaveChampionsQueue','GetSeason'):
            with self.subTest(operation=operation):
                self.setUp();self.lua.globals().operation=operation
                self.lua.execute('''
                    enabled=false
                    if operation=='GetSeason'then v:RequestSeasonRefresh(false)else begin(operation)end
                    local owner=operation=='GetSeason' and r.ReadOwner or r.Intent
                    tick(1.99);assert(_UIRequestWaitLogic.Entries[owner.id] and not owner.background)
                    tick(.01);assert(v._T.state=='CONTENT' and owner.background)
                    tick(7.99);assert(_UIRequestWaitLogic.Entries[owner.id])
                    tick(.01);assert(_UIRequestWaitLogic.Entries[owner.id]==nil)
                    assert(_UIRequestWaitLogic.Retired[owner.id].owner==owner)
                    tick(30);assert(#proofs==0 and #reads==(operation=='GetSeason' and 1 or 0))
                    if operation~='GetSeason'then begin(operation,'replacement');assert(submitted==1 and r.Intent==owner)end
                    r:OnEndPlay();tick(30);assert(r.Intent==nil and r.ReadOwner==nil)
                ''')

    def test_finish_button_render_exception_does_not_drop_confirmed_season_projection(self):
        self.lua.execute('''
            begin('SubmitChampionsRound')
            v.RefreshChampionsActionButtons=function()error('champions button rendering failed')end
            assert(pcall(function()reply('SubmitChampionsRound','original',true,{season={seasonId='season1'}})end))
            assert(r.Intent==nil and #applied==1 and v._T.state=='CONTENT')
            assert(v._T.hqMutationIds.SubmitChampionsRound==nil)
            tick(30);assert(submitted==1 and #reads==0 and #proofs==0)
        ''')

    def test_read_decoder_exception_is_bounded_and_never_unlocks_stale_mutations(self):
        self.lua.execute('''
            v:RequestSeasonRefresh(false);local id=reads[1].id
            _UIPresentationEventBusLogic.DecodeObject=function()error('champions projection decoder')end
            assert(pcall(function()reply('GetSeason',id,true,{})end))
            assert(r.ViewUnavailable and v._T.state=='CONTENT')
            begin('RegisterSeason','new');assert(submitted==0)
            for i=1,5 do tick(2);local latest=reads[#reads];reply('ObserveSeason',latest.id,true,{});tick(10)end
            assert(#reads==3 and #applied==0 and r.ViewUnavailable)
        ''')

    def test_consumed_projection_exception_releases_loading_and_uses_existing_read_budget(self):
        self.lua.execute('''
            v:RequestSeasonRefresh(false);local id=reads[1].id
            local apply=v.HandleHeadquartersSeasonResult
            v.HandleHeadquartersSeasonResult=function()error('champions projection consumer')end
            assert(pcall(function()reply('GetSeason',id,true,{season={seasonId='season1'}})end))
            assert(v._T.state=='CONTENT' and r.ViewUnavailable and #applied==0)
            begin('RegisterSeason','new');assert(submitted==0)
            v.HandleHeadquartersSeasonResult=apply;tick(2)
            assert(#reads==2 and not reads[2].legacy)
            reply('ObserveSeason',reads[2].id,true,{season={seasonId='season1'}})
            assert(not r.ViewUnavailable and r.ReadOwner==nil and #applied==1 and #proofs==0)
        ''')

    def test_confirmed_command_display_failure_preserves_off_pause_without_replaying_shared_mutation(self):
        self.lua.execute('''
            begin('SubmitChampionsRound');enabled=false
            local apply=v.HandleHeadquartersSeasonResult
            v.HandleHeadquartersSeasonResult=function()error('confirmed command display failure')end
            reply('SubmitChampionsRound','original',true,{season={seasonId='season1'}})
            assert(r.Intent==nil and r.ViewUnavailable and v._T.state=='CONTENT')
            tick(30);assert(#reads==0 and #proofs==0 and submitted==1)
            enabled=true;tick(1);tick(2);assert(#reads==1 and not reads[1].legacy)
            v.HandleHeadquartersSeasonResult=apply
            reply('ObserveSeason',reads[1].id,true,{season={seasonId='season1'}})
            assert(not r.ViewUnavailable and #applied==1 and submitted==1)
        ''')

    def test_display_failure_after_metadata_and_confirmed_read_cannot_reset_two_read_budget(self):
        self.lua.execute('''
            begin('SubmitChampionsRound');tick(2);tick(2);proof(true,true);tick(2)
            assert(#proofs==1 and #reads==1 and r.Intent.observer.waitReads==2)
            v.HandleHeadquartersSeasonResult=function()error('confirmed season display failure')end
            reply('ObserveSeason',reads[1].id,true,{season={seasonId='season1'}})
            assert(r.Intent==nil and r.ViewUnavailable and r.ReadOwner.waitReads==2 and v._T.state=='CONTENT')
            for i=1,10 do tick(10);v:RequestSeasonRefresh(true);begin('SubmitChampionsRound','new')end
            assert(#proofs==1 and #reads==1 and submitted==1 and #applied==0)
            r:Leave();tick(30);assert(r.ReadOwner==nil and #reads==1)
        ''')

    def test_definitive_failure_releases_only_matching_original(self):
        self.lua.execute("begin();reply('RegisterSeason','foreign',false,nil,'CHAMPIONS_ROSTER_INVALID');assert(r.Intent~=nil);reply('RegisterSeason','original',false,nil,'CHAMPIONS_ROSTER_INVALID');assert(r.Intent==nil and v._T.failure=='CHAMPIONS_ROSTER_INVALID');begin('RegisterSeason','next');assert(submitted==2)")

    def test_actual_season_observer_reads_once_and_cannot_advance_grant_or_create_missing_identity(self):
        self.lua.execute("""
            nativeReads=0;raw={seasonId='season1'};core={GetData=function()return {publicOwnerId='owner'}end}
            owner={GetComponent=function(_,name)return core end}
            _ChampionsLeagueLogic={BuildWeek=function()return {weekId='season1'}end,
                BuildClientView=function(_,value,token)assert(value==raw and token=='owner');return {seasonId=value.seasonId}end,
                BuildOwnerMatchView=function()return {}end,ResolveOwnerChampionshipJob=function()return nil end,GetFairnessRules=function()return {}end}
            _SharedEndgameStorageLogic={LoadSeasonRecord=function(_,id)assert(id=='season1');nativeReads=nativeReads+1;return {ok=true,season=raw}end}
            _EndgameApplicationSupportLogic={SupportListAvailableCharacters=function()return {}end}
            _EndgameApplicationLogic=setmetatable({},{__index=function()error('mutation forbidden')end})
            local result=_ChampionsSeasonObservationLogic:Observe(owner,'season1');assert(result.ok and nativeReads==1)
            result=_ChampionsSeasonObservationLogic:Observe(owner,'other');assert(not result.ok and nativeReads==1)
            core.GetData=function()return {}end;result=_ChampionsSeasonObservationLogic:Observe(owner,'');assert(not result.ok and nativeReads==1)
        """)

    def test_actual_native_season_read_preserves_bytes_and_reports_credit_units(self):
        import json
        sys.path.insert(0,str(ROOT/'tools/msw/tests/league'))
        from champions_cross_instance_regression import NativeStorage,world
        db=NativeStorage();h=world(db,1);h.load_class('ChampionsSeasonObservationLogic')
        h.lua.execute("""
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            local registered=_ChampionsLeagueLogic:Register(season,registration('U1'),'registration-original',1000)
            assert(registered.ok,registered.code)
            local saved=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST','',season);assert(saved.ok,saved.code)
            owner={GetComponent=function()return {GetData=function()return {publicOwnerId='U1'}end}end}
            local native=_DataStorageService;credits={getCalls=0,batchCalls=0,valueBytes=0,getUnits=0,setCalls=0}
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                local store=native:GetGlobalDataStorage(name)
                return {GetAndWait=function(_,key)
                    local code,raw=store:GetAndWait(key);credits.getCalls=credits.getCalls+1
                    credits.valueBytes=credits.valueBytes+(raw~=nil and #raw or 0)
                    credits.getUnits=credits.getUnits+math.max(1,math.ceil((raw~=nil and #raw or 0)/4000))
                    return code,raw end,
                    BatchGetAndWait=function(_,keys)
                        local code,pages=store:BatchGetAndWait(keys);credits.batchCalls=credits.batchCalls+1
                        local values=pages:GetCurrentPageDatas();local found={}
                        for _,row in ipairs(values)do found[row.KeyInfo.Key]=true;credits.valueBytes=credits.valueBytes+#row.Value;credits.getUnits=credits.getUnits+math.max(1,math.ceil(#row.Value/4000))end
                        for _,key in pairs(keys)do if not found[key]then credits.getUnits=credits.getUnits+1 end end
                        return code,pages end,
                    SetAndWait=function()credits.setCalls=credits.setCalls+1;error('observation wrote data')end,
                    UpdateAndWait=function()credits.setCalls=credits.setCalls+1;error('observation mutated season')end}
            end}
        """)
        before=dict(db.values)
        h.lua.execute("local result=_ChampionsSeasonObservationLogic:Observe(owner,'TEST');assert(result.ok,result.code);assert(result.season.playerRegistration.registered and credits.setCalls==0);creditJson=_HttpService:JSONEncode(credits)")
        self.assertEqual(db.values,before)
        measured=json.loads(h.lua.globals().creditJson)
        self.assertGreater(measured['getUnits'],0)
        print('CHAMPIONS_OBSERVE_HOST_CREDIT '+json.dumps(measured,sort_keys=True))

if __name__=='__main__':unittest.main()
