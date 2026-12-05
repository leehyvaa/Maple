"""Actual arrival/command/projection/popup methods; native UI and environment are host ports.

No Maker or published DB verification is performed by these tests.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization


def server_harness():
    h = create_harness()
    h.load_class('ManualExplorationNodeDomainLogic', {'HandlePlayerArrivalNode', 'HandleNode', 'SupportHandleCombatNode'})
    h.load_class('ManualExplorationNodeStatusSupportLogic', {'ClassifyNodeFunctionKind', 'ResolveExhaustionStatus'})
    h.load_class('AsyncSnapshotLogic', {'CopyValue'})
    h.load_class('ManualExplorationNodeFunctionLedgerSupportLogic', {
        'SupportSetNodeFunctionChoice', 'SupportClearDeferredNodeFunction', 'GetNodeFunctionStatus',
        'SupportClaimGlobalNodeFunction', 'IsManualChoiceNodeFunctionKind', 'IsArrivalChoiceNodeFunctionKind'})
    h.load_class('ManualExplorationCommandDomainLogic', {'ApplyCommand'})
    # Fixed (non-RANDOM) seats never hold a roll, so the actual random-seat hooks stay no-ops here.
    h.load_class('ManualExplorationRandomNodeSupportLogic', {
        'FinishRandomNodeHandling', 'HoldRandomNodeRoll', 'DeclineRandomNode'})
    h.lua.execute('''
        Environment = {IsPublishedPlay=function() return true end}
        statusNode = {nodeId='N1',nodeType='NORMAL',encounterId='monster'}
        encounter = {handlerKind='MONSTER',supplyDelta=-2,traceDelta=3}
        hashRoll, hashCalls = 0, 0
        _DungeonExplorationRulesLogic = {HashDeterministic=function(_,seed,key)
            hashCalls=hashCalls+1;lastHashKey=key;return hashRoll end}
        _ExplorationRunQueryLogic = {
            GetNodeForRun=function(_,run,id) return id=='N1' and statusNode or nil end,
            GetEncounterForRun=function() return encounter end,
            GetResourceSiteKind=function() return 'NONE' end,
            GetBossNodeId=function() return 'BOSS' end,
            AreAdjacentForRun=function() return true end, IsAvailableMove=function() return true end,
            GetBestSense=function(_,p) return p.testSense or 0 end
        }
        -- 2026-10-19 evasion against a fixed average squad (stat 10, mobility 10): sense 18 or mobility 15 may evade.
        _DungeonCatalogLogic = {GetDungeon=function() return {recommendedPower=1900} end}
        _ExplorationMobilityPolicyLogic = {GetReferenceStat=function() return 10 end,
            GetReferenceMobility=function() return 10 end, GetPartyMobility=function() return 10 end}
        _ManualExplorationActivityDomainLogic = {ResolveObstacleGate=function() return {ok=true,stop=''} end,
            CreateFarmingActivity=function(_,r,p,node) return {kind='FARMING',nodeId=node.nodeId} end}
        _ManualExplorationRunDomainLogic = {EnsureGraphSchema=function() return true end,
            PrepareActionGauge=function() error('acknowledgement must not consume another action') end}
        _ManualExplorationPartyDomainLogic = {EnsureDiscoveredNodeTypes=function() end}
        _ManualExplorationEnvironmentDomainLogic = {UpdateEarthquake=function() end,
            UpdateEnvironment=function() return {ok=true} end}
        _DimensionalInvasionDomainLogic = {IsEroded=function() return false end,
            ApplyFailureLoss=function() end,HasPendingPlayerBattle=function() return false end}
        _AutoExplorationPartyIdentityLogic = {TreatAsPlayerParty=function(_,r,p) return r.playerPartyId==p.partyId end}
        _ExplorationResourceDeltaDomainLogic = {SetSupply=function(_,p,value)p.supply=value end}
        _ExplorationRunVersionLogic = {BuildMonsterBattleKeyV1=function(_,r,p,battle)
            return 'battle:'..p.partyId..':'..battle.nodeId..':'..r.turn end}
        function newRun()
            local party={partyId='P',nodeId='N1',state='ACTIVE',supply=50,maxSupply=100,trace=10,
                actionGauge=7,commandIndex=4,pendingEncounter={kind='NONE'},pendingActivity={kind='NONE'},
                snapshots={{characterId='hero',hp=38}},cargo={retainedGold=123},monsterRewardLedger={{turn=1}}}
            return {seed=777,turn=5,elapsedTicks=30,playerPartyId='P',parties={P=party},
                environment={},nodeStates={schemaVersion=3},resourceStages={},decisionTrace={},state='ACTIVE',stopReason='USER_CHOICE'}
        end
        function arrive(r) return _ManualExplorationNodeDomainLogic:HandlePlayerArrivalNode(r,r.parties.P) end
        function choose(r,value) return _ManualExplorationCommandDomainLogic:ApplyCommand(r,'P',
            'NODE_FUNCTION_CHOICE',value,1,'','') end
    ''')
    return h


class MonsterArrivalAmbushTests(unittest.TestCase):
    def test_default_ambush_evasion_thresholds_and_repeat_observation_keep_the_outcome(self):
        # 2026-10-19: no chance roll. Ambush unless the best sense reaches 180% of the average stat (SENSE, checked
        # first) or the squad mobility reaches 150% of the average squad's (MOBILITY).
        h = server_harness()
        h.lua.execute('''
            local cases={{0,nil,''},{17,nil,''},{18,nil,'SENSE'},{0,14,''},{0,15,'MOBILITY'},{18,15,'SENSE'}}
            for _,case in ipairs(cases) do
                local r=newRun();local p=r.parties.P;p.testSense=case[1];p.mobility=case[2]
                assert(arrive(r)=='USER_CHOICE')
                local evade=case[3]
                assert((p.nodeFunctionAmbush==true)==(evade=='') and (p.nodeFunctionEvade or '')==evade, evade)
                assert(p.pendingNodeBattle==nil and r.nodeStates.N1.activeClaimPartyId=='')
                assert(p.supply==50 and p.actionGauge==7 and r.turn==5)
                -- A repeated observation keeps the decided outcome even when the stats change meanwhile.
                p.testSense=99;p.mobility=99
                assert(arrive(r)=='USER_CHOICE' and (p.nodeFunctionAmbush==true)==(evade=='')
                    and (p.nodeFunctionEvade or '')==evade)
            end
            assert(hashCalls==0,'the retired chance roll ran')
        ''')

    def test_acknowledgement_matches_normal_hunt_and_cannot_skip_or_bypass(self):
        h = server_harness()
        h.lua.execute('''
            local forced,normal=newRun(),newRun()
            arrive(forced)
            local p=forced.parties.P
            for _,input in ipairs({'SKIP','invalid'}) do
                local rejected=choose(forced,input)
                assert(not rejected.ok and rejected.code=='NODE_FUNCTION_CHOICE_INVALID')
                assert(forced.parties.P==p and p.nodeFunctionAmbush and p.supply==50 and forced.turn==5)
            end
            for _,cmd in ipairs({'USE_NODE','SKIP_NODE','RECON','MOVE_PARTY'}) do
                local rejected=_ManualExplorationCommandDomainLogic:ApplyCommand(forced,'P',cmd,'N2',1,'','')
                assert(not rejected.ok and rejected.code=='NODE_FUNCTION_CHOICE_REQUIRED')
                assert(forced.parties.P==p and p.nodeFunctionAmbush)
            end
            normal.parties.P.testSense=18;arrive(normal)
            local a,b=choose(forced,'USE'),choose(normal,'USE')
            assert(a.ok and b.ok and a.stopReason=='REPLAY' and b.stopReason=='REPLAY')
            local fp,np=forced.parties.P,normal.parties.P
            assert(_HttpService:JSONEncode(fp.pendingNodeBattle)==_HttpService:JSONEncode(np.pendingNodeBattle))
            assert(fp.pendingNodeBattle.encounterKind=='MONSTER' and fp.pendingNodeBattle.battleKey=='battle:P:N1:5')
            assert(fp.supply==np.supply and fp.supply==48 and fp.trace==np.trace and fp.trace==13)
            assert(fp.actionGauge==7 and fp.commandIndex==4 and forced.turn==5)
            assert(fp.nodeFunctionAmbush==nil and not fp.deferredNodeFunction)
            assert(forced.nodeStates.N1.activeClaimPartyId=='P' and forced.nodeStates.N1.cooldownReadyTick==0)
            assert(fp.snapshots[1].hp==38 and fp.cargo.retainedGold==123 and fp.monsterRewardLedger[1].turn==1)
            local duplicate=choose(forced,'USE')
            assert(not duplicate.ok and duplicate.code=='NODE_FUNCTION_CHOICE_STALE')
            assert(forced.parties.P.supply==48)
        ''')

    def test_busy_cooldown_nonmonster_and_auto_paths_never_roll_ambush(self):
        h = server_harness()
        h.lua.execute('''
            local r=newRun()
            r.nodeStates.N1={activeClaimPartyId='OTHER'}
            assert(arrive(r)=='NODE_FUNCTION_BUSY' and hashCalls==0 and not r.parties.P.nodeFunctionAmbush)
            r=newRun();r.nodeStates.N1={cooldownReadyTick=31}
            assert(arrive(r)=='NODE_FUNCTION_COOLDOWN' and hashCalls==0)
            -- REST asks the manual player before supplying since 2026-10-19, still without an ambush roll.
            local rested=0
            _ManualExplorationPartyDomainLogic.ApplyRest=function() rested=rested+1;return {ok=true} end
            _ManualExplorationNodeFunctionLedgerSupportLogic.SupportStartRestCooldown=function() end
            r=newRun();encounter.handlerKind='REST'
            assert(arrive(r)=='USER_CHOICE' and hashCalls==0 and not r.parties.P.nodeFunctionAmbush)
            assert(r.parties.P.deferredNodeReason=='NODE_FUNCTION_CHOICE')
            -- Ore is mined at once (2026-10-19): no choice, no ambush marker.
            r=newRun();encounter.handlerKind='FARMING'
            assert(arrive(r)=='MINIGAME' and not r.parties.P.nodeFunctionAmbush and r.parties.P.nodeFunctionEvade==nil)
            assert(r.parties.P.deferredNodeReason~='NODE_FUNCTION_CHOICE' and r.parties.P.pendingActivity.kind=='FARMING')
            assert(rested==0)
            encounter.handlerKind='MONSTER'
            for _,isAuto in ipairs({true,false}) do
                r=newRun();r.autoMode=isAuto;r.playerPartyId=isAuto and 'P' or 'OTHER'
                assert(arrive(r)=='REPLAY' and hashCalls==0 and not r.parties.P.nodeFunctionAmbush)
            end
        ''')

    def test_old_choices_and_saved_pending_ambush_preserve_state_without_migration(self):
        h = server_harness()
        h.lua.execute('''
            local legacy=newRun()
            _ManualExplorationNodeFunctionLedgerSupportLogic:SupportSetNodeFunctionChoice(legacy.parties.P,'N1')
            legacy=_HttpService:JSONDecode(_HttpService:JSONEncode(legacy))
            assert(legacy.parties.P.nodeFunctionAmbush==nil)
            local calls=hashCalls;arrive(legacy)
            assert(hashCalls==calls and legacy.parties.P.nodeFunctionAmbush==nil)
            assert(choose(legacy,'SKIP').ok and legacy.parties.P.pendingNodeBattle==nil)
            assert(legacy.parties.P.snapshots[1].hp==38 and legacy.parties.P.cargo.retainedGold==123)
            local forced=newRun();arrive(forced)
            forced=_HttpService:JSONDecode(_HttpService:JSONEncode(forced))
            forced.parties.P.testSense=99;arrive(forced)
            assert(forced.parties.P.nodeFunctionAmbush and forced.parties.P.nodeFunctionEvade==nil)
            assert(not choose(forced,'SKIP').ok and choose(forced,'USE').ok)
            -- A saved evasion choice survives a reload and answers 회피한다 without a fight.
            local evading=newRun();evading.parties.P.mobility=15;arrive(evading)
            evading=_HttpService:JSONDecode(_HttpService:JSONEncode(evading))
            assert(evading.parties.P.nodeFunctionEvade=='MOBILITY' and choose(evading,'SKIP').ok)
            assert(evading.parties.P.nodeFunctionEvade==nil and evading.parties.P.pendingNodeBattle==nil)
            assert(not evading.parties.P.deferredNodeFunction and evading.parties.P.supply==50)
        ''')


class MonsterAmbushProjectionTests(unittest.TestCase):
    def test_legacy_and_saved_ambush_marker_project_without_mutating_existing_run_data(self):
        h=server_harness()
        h.load_class('PlayerRunStateClientProjectionSupportLogic', {'ProjectClientPlayerParty'})
        h.load_class('ManualExplorationPartyDomainLogic', {'IsGaugeFrozen', 'GetGaugeFreezeRemainingTicks'})
        h.lua.execute('''
            _ExplorationJournalDomainLogic={ProjectFootprints=function()return {}end,ProjectOwnFootprints=function()return {}end}
            _ExplorationPartyHpDomainLogic={BuildOrderedMemberHpSummary=function()return {
                ok=true,averageMemberHpPercent=38,members={{characterId='hero',hpPercent=38}}}end}
            _TreasureChestDomainLogic={HasKey=function()return false end}
            _ExplorationDangerSensePolicyLogic={BuildSenseReadout=function()return nil end}
            local support=_PlayerRunStateClientProjectionSupportLogic
            support.BuildPlayerMemberHud=function()return {{characterId='hero'}}end
            support.ProjectClientEncounter=function()return nil end
            support.ProjectClientPendingActivity=function()return nil end
            support.ProjectClientCargo=function()return {retainedGold=123}end
            support.ProjectClientDiscoveredNodeTypes=function()return nil end
            support.ProjectClientTraceIntel=function()return nil end
            local r=newRun()
            _ManualExplorationNodeFunctionLedgerSupportLogic:SupportSetNodeFunctionChoice(r.parties.P,'N1')
            local before=_HttpService:JSONEncode(r)
            local dto=support:ProjectClientPlayerParty(r,r.parties.P)
            assert(dto.nodeFunctionAmbush==false and dto.currentNodeFunction.kind=='MONSTER')
            assert(_HttpService:JSONEncode(r)==before and r.parties.P.nodeFunctionAmbush==nil)
            assert(dto.nodeFunctionEvade=='')
            r=newRun();arrive(r)
            r=_HttpService:JSONDecode(_HttpService:JSONEncode(r))
            before=_HttpService:JSONEncode(r)
            dto=support:ProjectClientPlayerParty(r,r.parties.P)
            assert(dto.nodeFunctionAmbush==true and dto.cargo.retainedGold==123)
            assert(_HttpService:JSONEncode(r)==before)
            r.parties.P.deferredNodeId='OLD_NODE'
            assert(not support:ProjectClientPlayerParty(r,r.parties.P).nodeFunctionAmbush)
            r.parties.P.deferredNodeId='N1';r.parties.P.deferredNodeReason='NODE_FUNCTION_WAIT'
            assert(not support:ProjectClientPlayerParty(r,r.parties.P).nodeFunctionAmbush)
            r=newRun();r.parties.P.testSense=18;arrive(r)
            assert(support:ProjectClientPlayerParty(r,r.parties.P).nodeFunctionEvade=='SENSE')
            r.parties.P.deferredNodeId='OLD_NODE'
            assert(support:ProjectClientPlayerParty(r,r.parties.P).nodeFunctionEvade=='')
        ''')


class MonsterAmbushPopupTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManualExplorationMapViewPolicyLogic', {'BuildNodeFunctionChoice'})
        self.h.load_class('ManualExplorationNodeFunctionChoicePresenterLogic', {
            'RenderNodeFunctionChoice', 'AcknowledgeRestNotice', 'ConfirmAmbushWithoutNotice',
            'RetryDeferredAmbush', 'OnUpdate'})
        self.h.load_class('ManualExplorationUILogic', {'ChooseNodeFunctionChoice', 'SetRunInteractionEnabled'})
        self.locale = install_native_localization(self.h)
        self.h.lua.execute('''
            isvalid=function(v)return type(v)=='table'end
            Vector2=function(x,y)return {x=x,y=y}end
            party={partyId='P',nodeId='N1',deferredNodeFunction=true,deferredNodeId='N1',
                deferredNodeReason='NODE_FUNCTION_CHOICE',currentNodeFunction={kind='MONSTER',applicable=true,available=true}}
            local function button(x)return {Enable=true,Entity={Enable=true,TextGUIRendererComponent={Text=''},
                UITransformComponent={anchoredPosition={x=x,y=-140}}}}end
            yes,no=button(-140),button(140)
            -- The dungeon-styled window: a gold kicker and a small scene beside the question column.
            kicker={Enable=false,TextGUIRendererComponent={Text=''}};art={SpriteGUIRendererComponent={}}
            stage={Enable=false,GetChildByName=function(_,name)return name=='Illustration' and art or nil end}
            local window={GetChildByName=function(_,name)return ({Kicker=kicker,Stage=stage})[name] end}
            root={Enable=false,GetChildByName=function(_,name)return name=='Window' and window or nil end}
            body={Text='',Entity={UITransformComponent={anchoredPosition={x=0,y=0}}}}
            title={Entity={Enable=false},Text=''}
            DataRef=function(id)return {DataId=id}end
            _PresentationAssetCatalogLogic={Get=function(_,key)return {ruid='ruid:'..key}end}
            intro={}
            _FeatureIntroCardLogic={RaiseTrigger=function(_,key)table.insert(intro,'+'..key)end,
                WithdrawTrigger=function(_,key)table.insert(intro,'-'..key)end}
            _LiveAutoExplorationHandoffLogic={HasLiveJob=function()return false end}
            view=_ManualExplorationUILogic
            view.NodeFunctionChoiceYesButton=yes;view.NodeFunctionChoiceNoButton=no
            view.GetPlayerParty=function()return party end
            view.SetNodeButtonsEnabled=function()end
            view.RequestPhase='IDLE';view.InventoryOpen=false;view.AbandonConfirmOpen=false
            view.Action1Button=nil;view.Action2Button=nil;view.AbandonButton=nil
            view.AbandonConfirmYesButton=nil;view.AbandonConfirmNoButton=nil;view.EscapeButton=nil;view.InventoryButton=nil
            _LiveAutoExplorationUILogic={JobId='',WatchInput=function()end}
            sent=0;startsRequest=false
            view.SendCommand=function(_,command,choice)sent=sent+1;lastCommand=command;lastChoice=choice
                if startsRequest then view.RequestPhase='COMMAND' end end
            intros={};view.BeginBattleIntro=function(_,source)table.insert(intros,source)end
            timers={};_TimerService={SetTimerOnce=function(_,fn,delay)table.insert(timers,fn);return #timers end}
            function flushTimers() local due=timers;timers={};for _,fn in ipairs(due) do fn() end end
            currentRun={runId='run-ambush',version=7};manual={}
            _ManualExplorationViewRegistryLogic={GetContext=function()return {
                GetPlayerParty=function()return party end,
                GetManual=function()return manual end,
                ChooseNodeFunctionChoice=function(choice)view:ChooseNodeFunctionChoice(choice)end,
                RenderNodeFunctionChoice=function(p)_ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(p)end,
                GetNodeFunctionChoiceRoot=function()return root end,
                GetNodeFunctionChoiceBody=function()return body end,
                GetNodeFunctionChoiceTitle=function()return title end,
                GetNodeFunctionChoiceYesButton=function()return yes end,
                GetNodeFunctionChoiceNoButton=function()return no end,
                SetNodeFunctionChoiceOpen=function(open)view.NodeFunctionChoiceOpen=open end,
                GetAutoReplayActive=function()return false end,
                GetRun=function()return currentRun end,
                GetRequestPhase=function()return view.RequestPhase end}end}
        ''')

    def test_unavoidable_ambush_skips_the_notice_and_confirms_once_after_the_walk(self):
        # 2026-10-21: no 기습 notice; the arrival render sends USE itself and the battle intro starts at once.
        self.h.lua.execute('''
            party.nodeFunctionAmbush=true;startsRequest=true
            manual.presentationObservationNodeId='N0'
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(not root.Enable and #timers==0 and sent==0, 'walking squad waits for the arrival render')
            manual.presentationObservationNodeId=nil
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(not root.Enable and not view.NodeFunctionChoiceOpen and #timers==1 and sent==0)
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(#timers==1, 'repeated renders schedule one confirm')
            flushTimers()
            assert(sent==1 and lastCommand=='NODE_FUNCTION_CHOICE' and lastChoice=='USE')
            assert(#intros==1 and intros[1]=='MONSTER_AMBUSH' and not root.Enable)
            -- While the answer is in flight the notice stays hidden and nothing is sent again.
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(not root.Enable and #timers==0 and sent==1)
            -- The answer settled but the server still holds the ambush: the notice returns as a manual fallback.
            view.RequestPhase='IDLE'
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(root.Enable and yes.Entity.TextGUIRendererComponent.Text=='확인' and sent==1)
            -- A later ambush (new run version) is confirmed automatically again; evasion still asks.
            currentRun={runId='run-ambush',version=8};startsRequest=false
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(not root.Enable and #timers==1)
            flushTimers()
            assert(sent==2 and root.Enable, 'a confirm that could not start shows the notice at once')
            party.nodeFunctionAmbush=nil;party.nodeFunctionEvade='SENSE'
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(root.Enable and no.Entity.Enable and #timers==0 and sent==2)
            -- Watched runs never answer for the viewer.
            party.nodeFunctionEvade=nil;party.nodeFunctionAmbush=true;currentRun={runId='run-ambush',version=9}
            _LiveAutoExplorationHandoffLogic.HasLiveJob=function()return true end
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(root.Enable and #timers==0)
        ''')

    def test_ambush_deferred_by_the_move_request_confirms_without_another_tap(self):
        # 2026-10-25 live report: the move's last render runs while its request is still owned, and no render
        # follows the release, so the ambush waited for the next node tap (rejected, then the fight started).
        self.h.lua.execute('''
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON'}
            party.nodeFunctionAmbush=true;startsRequest=true
            manual.presentationObservationNodeId='N0';view.RequestPhase='COMMAND:MOVE_PARTY'
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            -- The walk ends and presents the result before the request is released.
            manual.presentationObservationNodeId=nil
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            _ManualExplorationNodeFunctionChoicePresenterLogic:OnUpdate(0.016)
            assert(#timers==0 and sent==0, 'nothing is sent while the move still owns the request')
            view.RequestPhase='IDLE'
            _ManualExplorationNodeFunctionChoicePresenterLogic:OnUpdate(0.016)
            assert(#timers==1 and not root.Enable, 'the idle frame schedules the confirm itself')
            flushTimers()
            assert(sent==1 and lastCommand=='NODE_FUNCTION_CHOICE' and lastChoice=='USE')
            _ManualExplorationNodeFunctionChoicePresenterLogic:OnUpdate(0.016)
            assert(#timers==0 and sent==1, 'the retry fires once')
            -- A retry left from another node or version is dropped instead of answering for it.
            view.RequestPhase='COMMAND:MOVE_PARTY';currentRun={runId='run-ambush',version=8}
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            party.nodeId='N2';view.RequestPhase='IDLE'
            _ManualExplorationNodeFunctionChoicePresenterLogic:OnUpdate(0.016)
            assert(#timers==0 and sent==1)
        ''')

    def test_confirm_timer_that_finds_no_party_shows_the_notice_instead_of_hiding_it(self):
        # The deferred confirm sends nothing when the view has no party or run that frame; the attempt must not
        # stay SCHEDULED, or every later render of the same run version kept the notice hidden with no USE sent.
        self.h.lua.execute('''
            party.nodeFunctionAmbush=true;startsRequest=true
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(not root.Enable and #timers==1)
            local saved=currentRun;currentRun=nil
            flushTimers()
            assert(sent==0)
            currentRun=saved
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(root.Enable and #timers==0 and sent==0, 'the same key now shows the manual notice')
        ''')

    def test_confirm_only_fallback_restores_regular_choice_and_client_skip_is_blocked(self):
        self.h.lua.execute('''
            party.nodeFunctionAmbush=true;currentRun=nil
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(root.Enable and body.Text=='몬스터의 기습입니다!' and yes.Entity.TextGUIRendererComponent.Text=='확인')
            assert(yes.Entity.UITransformComponent.anchoredPosition.x==0 and not no.Entity.Enable and not no.Enable)
            assert(kicker.Enable and kicker.TextGUIRendererComponent.Text=='몬스터의 기습')
            assert(stage.Enable and art.SpriteGUIRendererComponent.ImageRUID.DataId=='ruid:EVENT.evt_predator_tracks.ILLUSTRATION')
            -- A forced hunt has nothing to choose, so it raises no choice film.
            assert(#intro==0)
            view:SetRunInteractionEnabled(true);assert(yes.Enable and not no.Enable)
            view:ChooseNodeFunctionChoice('SKIP');assert(sent==0 and yes.Enable)
            view:ChooseNodeFunctionChoice('USE');assert(sent==1 and lastCommand=='NODE_FUNCTION_CHOICE' and lastChoice=='USE')
            assert(yes.Enable and not no.Enable, 'failed-to-start request restores confirm only')
            party.nodeFunctionAmbush=nil
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(no.Entity.Enable and no.Enable and yes.Entity.UITransformComponent.anchoredPosition.x==-140)
            assert(body.Text~='몬스터의 기습이다!' and yes.Entity.TextGUIRendererComponent.Text=='예')
            assert(kicker.TextGUIRendererComponent.Text=='몬스터의 기척' and #intro==1 and intro[1]=='+MANUAL_DUNGEON:CHOICE_MONSTER')
            -- Beside the picture the pair mirrors around the question column, not the window center.
            body.Entity.UITransformComponent.anchoredPosition.x=100;no.Entity.UITransformComponent.anchoredPosition.x=240
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(yes.Entity.UITransformComponent.anchoredPosition.x==-40)
            party.nodeFunctionAmbush=true
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(yes.Entity.UITransformComponent.anchoredPosition.x==100)
            -- 2026-10-19 evasion: the same window names its answers 전투한다/회피한다 and raises no film.
            party.nodeFunctionAmbush=nil;party.nodeFunctionEvade='SENSE';intro={}
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(body.Text=='몬스터의 흔적입니다. 어떻게 할까요?' and kicker.TextGUIRendererComponent.Text=='몬스터의 기척')
            assert(yes.Entity.TextGUIRendererComponent.Text=='전투한다' and no.Entity.TextGUIRendererComponent.Text=='회피한다')
            assert(no.Entity.Enable and #intro==0)
            party.nodeFunctionEvade='MOBILITY'
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(body.Text=='몬스터의 기습입니다! 우리의 속도가 더 빠르니 전투를 회피할 수 있습니다.')
            assert(kicker.TextGUIRendererComponent.Text=='몬스터의 기습' and no.Entity.TextGUIRendererComponent.Text=='회피한다')
            view:ChooseNodeFunctionChoice('SKIP');assert(lastChoice=='SKIP','evasion must send SKIP')
            party.nodeFunctionEvade=nil
            _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
            assert(yes.Entity.TextGUIRendererComponent.Text=='예' and no.Entity.TextGUIRendererComponent.Text=='아니오')
        ''')

    def test_ambush_popup_is_localized_in_all_six_languages(self):
        for lang in ('ko','en','ja','zh-cn','zh-tw','es'):
            self.locale['CurrentLocaleId'] = lang
            self.h.lua.execute('''
                party.nodeFunctionAmbush=true;currentRun=nil
                _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
                assert(body.Text~='' and body.Text~='ui.manual.monster_ambush')
                assert(yes.Entity.TextGUIRendererComponent.Text~='ui.manual.node_function_choice_confirm')
                assert(kicker.TextGUIRendererComponent.Text~='' and kicker.TextGUIRendererComponent.Text~='ui.manual.node_function_choice_kicker_ambush')
                assert(not no.Entity.Enable)
                party.nodeFunctionAmbush=nil
                for _,evade in ipairs({'SENSE','MOBILITY'}) do
                    party.nodeFunctionEvade=evade
                    _ManualExplorationNodeFunctionChoicePresenterLogic:RenderNodeFunctionChoice(party)
                    assert(body.Text~='' and not body.Text:find('ui.manual',1,true), evade)
                    assert(not yes.Entity.TextGUIRendererComponent.Text:find('ui.manual',1,true))
                    assert(not no.Entity.TextGUIRendererComponent.Text:find('ui.manual',1,true))
                end
                party.nodeFunctionEvade=nil
            ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
