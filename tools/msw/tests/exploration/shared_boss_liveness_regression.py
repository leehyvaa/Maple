"""Authored recovery/admission/UI methods under permanent faults; host Lua, explicit native ports."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
import shared_boss_architecture_comparison as fixture


class SharedBossServerLiveness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = fixture.boot_experiment(ROOT, 'baseline')
        cls.h.load_class('ExplorationRunQueryLogic', {'IsPlayerTerminalForSettlement'})
        cls.h.load_class('PlayerRunStateSupportLogic', {'SupportRecoverFinishedBossPreparation'})
        cls.lua = cls.h.lua
        # f1142b5a6: RunAccountOperation reads the scoped write barrier through GetBlockedDomains.
        cls.h.load_class('PlayerSaveCoordinatorComponent', {'RunAccountOperation', 'GetBlockedDomains'})
        cls.h.load_class('PlayerRunStateComponent', {
            'OnUpdate', 'UpdateSharedBossFrame', 'ScheduleSharedBossFrame', 'RetrySharedBossRecovery', 'PrepareEphemeralAbandon', 'FinalizeEphemeralAbandon',
            'IsEphemeralHeader', 'GetEphemeralRuntimeData', 'GetAuthoritativeRunData',
            'ReleaseEphemeralRuntime', 'ReplaceEphemeralRuntimeData', 'Failure',
            'PublishSharedBossReplay', 'BuildSharedBossProgressChunk'})
        cls.lua.execute('productionPublishSharedBossReplay=_PlayerRunStateComponent.PublishSharedBossReplay')
        cls.h.load_class('ManualExplorationApplicationLogic', {'ManualCommand'})

    def setUp(self):
        self.lua.execute(fixture.EXPERIMENT_PORTS)
        self.lua.execute('''
            run,encounter,id=prepareFaultRun('DIMENSIONAL')
            encounter.hp=0;encounter.bossUnit.hp=0;encounter.runtime.terminal=true
            encounter.contributionLedger.P01.damage=100;encounter.settlementPending=true
            local p=run.parties.P01
            p.sharedBossReplayInstanceId=id;p.sharedBossReplayCombatId=encounter.combatSerial
            p.sharedBossReplayReady=true;p.sharedBossReplayCursor=0
            attempts,storageCalls,dirtyCalls,commits=0,0,0,0
            _ManualRewardSummaryDomainLogic.BuildCandidate=function()
                attempts=attempts+1;error('permanent recap fault') end
            _DataStorageService=setmetatable({}, {__index=function()
                return function() storageCalls=storageCalls+1;error('unexpected DB') end end})
            rs=_PlayerRunStateComponent;rs._T={ephemeralRuns={},ephemeralBattleReplays={},ephemeralDrafts={},ephemeralSettlementDrafts={}}
            header={schemaVersion=1,dataVersion=9,ownerProfileCode='profile',version=7,
                state='ACTIVE_WAITING_INPUT',run={runId='ram-1',version=7,storageModel='EPHEMERAL_RUN_V1'}}
            rs.PayloadJson=_HttpService:JSONEncode(header)
            data={schemaVersion=1,ownerProfileCode='profile',version=7,state='ACTIVE_WAITING_INPUT',
                run={runId='ram-1',ownerProfileCode='profile',version=7,manual=run,
                pendingBattle={battleId='battle-1'},oldReceipt={operationId='old',applied=true}}}
            rs._T.ephemeralRuns['ram-1']={mode='MANUAL',originMode='MANUAL',data=data}
            rs.GetData=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            rs.EnsureEphemeralRuntimeState=function(self) return self._T end
            rs.PublishSharedBossReplay=function() end -- Transport is a native port.
            notices={}
            rs.ReceiveSharedBossReplay=function(self,runId,raw) table.insert(notices,_HttpService:JSONDecode(raw)) end
            rs.Success=function(self,r,version,mutated) return {ok=true,code='OK',run=r,version=version,mutated=mutated} end
            save={Closing=false,OperationInProgress=false,WriteInProgress=false,_T={},
                RunAccountOperation=_PlayerSaveCoordinatorComponent.RunAccountOperation,
                GetBlockedDomains=_PlayerSaveCoordinatorComponent.GetBlockedDomains}
            -- RunAccountOperation records request context on the manager's engine _T table.
            manager={_T={},RequestReady=true,BlockUnsafeSaves=function() error('unexpected unsafe save') end}
            characters={locked=true,injury='PREEXISTING',wallet=999}
            function characters:ClearRunLock() self.locked=false end
            owner={PlayerComponent={ProfileCode='profile',UserId='user'}}
            function owner:GetComponent(name)
                if name=='script.PlayerRunStateComponent' then return rs end
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.CharacterDataComponent' then return characters end
            end
            rs.Entity=owner;save.Entity=owner
            _PersistenceHooksLogic={MarkDomainDirty=function() dirtyCalls=dirtyCalls+1 end}
            _PersistenceDomainRegistryLogic={ActiveRunKey='existing-active',CharactersKey='existing-character'}
            _LeagueApplicationSupportLogic={ResolveManualAbandonMatch=function() return {ok=true} end}
            _PersistenceUnitOfWorkLogic={
                Begin=function() return {ok=true,raw=rs.PayloadJson,locked=characters.locked} end,
                Rollback=function(self,work) rs:RestorePayload(work.raw);characters.locked=work.locked end,
                Commit=function() commits=commits+1;return {ok=true} end}
            _ExplorationBattleReplayPersistenceLogic={Load=function() return {ok=true,replay={streamMode='LIVE',
                runId='ram-1',bossInstanceId=id,combatId=encounter.combatSerial,cues={{type='SPAWN',tick=0}}}} end}
            _ExplorationResultCodecLogic=nil
            frameTimers={};timerSerial=0
            _TimerService={SetTimerOnce=function(_,callback)
                timerSerial=timerSerial+1;frameTimers[timerSerial]=callback;return timerSerial end,
                ClearTimer=function(_,key) frameTimers[key]=nil end}
            function updateFrame(delta)
                rs:OnUpdate(delta)
                local batch=frameTimers;frameTimers={}
                for _,callback in pairs(batch) do callback() end
            end
            function frames(n)
                local ms=_CombatRuntimeCatalogLogic:GetInteger('STEP_MS')
                for i=1,n do updateFrame(ms/1000) end
            end
        ''')

        # Execute the production lifecycle-state composition callback; retain only the existing dirty port.
        old_dirty = self.h.lua.globals()._PersistenceHooksLogic.MarkDomainDirty
        hooks = self.h.load_class("PersistenceHooksLogic", {"SaveCoordinatorState", "TryAccountOperation"})
        hooks.MarkDomainDirty = old_dirty
        self.h.lua.globals()._PersistenceHooksLogic = hooks

    def test_permanent_failure_stops_after_three_frames_and_preserves_data(self):
        self.lua.execute('''
            local headerBefore=rs.PayloadJson
            frames(100)
            assert(attempts==3 and #notices==1 and notices[1].recoveryRequired)
            assert(rs._T.sharedBossRecovery.blocked)
            local live=rs:GetEphemeralRuntimeData('ram-1')
            assert(live.run.pendingBattle.battleId=='battle-1' and live.run.oldReceipt.applied)
            assert(live.run.manual.parties.P01.recoveredResources.dimension_crystal==2)
            assert(rs.PayloadJson==headerBefore and live.version==7)
            assert(storageCalls==0 and dirtyCalls==0 and commits==0)
        ''')

    def test_wrong_retry_cannot_unblock_and_valid_retry_has_no_duplicate_reward(self):
        self.lua.execute('''
            frames(100)
            assert(not rs:RetrySharedBossRecovery('wrong','battle-1').ok)
            assert(not rs:RetrySharedBossRecovery('ram-1','wrong').ok)
            assert(rs._T.sharedBossRecovery.blocked)
            assert(rs:RetrySharedBossRecovery('ram-1','battle-1').ok)
            _ManualRewardSummaryDomainLogic.BuildCandidate=function() return {ok=true,candidate={rows={}}} end
            frames(1)
            local live=rs:GetEphemeralRuntimeData('ram-1')
            local e=shared:GetEncounter(live.run.manual,id)
            assert(e.settlementReceipt~=nil and rs._T.sharedBossRecovery==nil)
            assert(live.run.manual.parties.P01.recoveredResources.dimension_crystal==3)
            assert(shared:FinalizeDefeat(live.run.manual,id,'kill').alreadyDefeated)
            assert(live.version==7 and storageCalls==0 and dirtyCalls==0)
        ''')

    def test_large_frame_catchup_cannot_spin_the_failed_transition(self):
        self.lua.execute('''
            for i=1,3 do updateFrame(60) end
            assert(attempts==3 and rs._T.sharedBossRecovery.blocked and #notices==1)
            local live=rs:GetEphemeralRuntimeData('ram-1')
            assert(live.run.manual.clock.combatDebtMs<=_CombatRuntimeCatalogLogic:GetInteger('STEP_MS'))
            assert(live.run.manual.parties.P01.recoveredResources.dimension_crystal==2 and storageCalls==0)
        ''')

    def test_old_block_clears_on_map_return_without_advancing_other_bosses(self):
        self.lua.execute('''
            frames(100)
            local live=rs:GetEphemeralRuntimeData('ram-1')
            live.run.pendingBattle=nil
            live.run.manual.parties.P01.bossEngaged=false
            live.run.manual.parties.P01.sharedBossReplayInstanceId=nil
            local advancedCalls=0
            local originalActive=_SharedBossEncounterDomainLogic.HasActiveEncounter
            local originalAdvance=_SharedBossClockSupportLogic.AdvanceAuthority
            _SharedBossEncounterDomainLogic.HasActiveEncounter=function() return true end -- Another party still fights.
            _SharedBossClockSupportLogic.AdvanceAuthority=function()
                advancedCalls=advancedCalls+1;return {ok=true,dungeonTicks=0,advancedCombatTicks=0} end
            frames(1)
            _SharedBossEncounterDomainLogic.HasActiveEncounter=originalActive
            _SharedBossClockSupportLogic.AdvanceAuthority=originalAdvance
            assert(advancedCalls==0 and rs._T.sharedBossRecovery==nil and #notices==1)
        ''')

    def test_retry_application_checks_owner_version_and_pending_id(self):
        self.lua.execute('''
            frames(100)
            local app=_ManualExplorationApplicationLogic
            local result=app:ManualCommand(owner,'ram-1','RETRY_SHARED_BOSS','wrong',7,'retry-1',{})
            assert(not result.ok and rs._T.sharedBossRecovery.blocked)
            result=app:ManualCommand(owner,'ram-1','RETRY_SHARED_BOSS','battle-1',6,'retry-1',{})
            assert(not result.ok and result.code=='VERSION_CONFLICT')
            owner.PlayerComponent.ProfileCode='wrong'
            result=app:ManualCommand(owner,'ram-1','RETRY_SHARED_BOSS','battle-1',7,'retry-1',{})
            assert(not result.ok and rs._T.sharedBossRecovery.blocked)
            owner.PlayerComponent.ProfileCode='profile'
            result=app:ManualCommand(owner,'ram-1','RETRY_SHARED_BOSS','battle-1',7,'retry-1',{})
            assert(result.ok and rs._T.sharedBossRecovery==nil)
            local payload=_HttpService:JSONDecode(result.payloadJson)
            assert(payload.replay.streamMode=='LIVE' and payload.mutated==false)
            assert(commits==0 and storageCalls==0)
        ''')

    def test_confirmed_existing_abandon_exits_despite_permanent_boss_fault(self):
        self.lua.execute('''
            frames(100)
            local app=_ManualExplorationApplicationLogic
            local result=app:ManualCommand(owner,'ram-1','ABANDON_RUN','',7,'abandon-1',{})
            assert(result.ok and commits==1)
            local cleared=rs:GetData()
            assert(cleared.state=='NONE' and cleared.run.runId=='')
            assert(rs._T.ephemeralRuns['ram-1']==nil)
            assert(not characters.locked and characters.injury=='PREEXISTING' and characters.wallet==999)
            local duplicate=app:ManualCommand(owner,'ram-1','ABANDON_RUN','',7,'abandon-1',{})
            assert(duplicate.ok and commits==1 and storageCalls==0)
        ''')

    def test_lost_committed_end_is_recovered_without_reopening_boss(self):
        self.lua.execute('''
            frames(100)
            local live=rs:GetEphemeralRuntimeData('ram-1')
            live.run.manual.parties.P01.bossEngaged=false
            live.run.manual.parties.P01.sharedBossReplayInstanceId=nil
            _ExplorationBattleReplayPersistenceLogic.Load=function() return {ok=true,replay={streamMode='LIVE',
                runId='ram-1',bossInstanceId=id,combatId=encounter.combatSerial,terminal=true,cues={{type='END',tick=9}}}} end
            local result=_ManualExplorationApplicationLogic:ManualCommand(owner,'ram-1','RETRY_SHARED_BOSS','battle-1',7,'retry',{})
            assert(result.ok and _HttpService:JSONDecode(result.payloadJson).replay.terminal)
            assert(attempts==3 and commits==0 and storageCalls==0)
        ''')

    def test_old_uncommitted_retained_end_is_filtered_from_retry(self):
        self.lua.execute('''
            frames(100)
            _ExplorationBattleReplayPersistenceLogic.Load=function() return {ok=true,replay={streamMode='LIVE',
                runId='ram-1',bossInstanceId=id,combatId=encounter.combatSerial,terminal=true,
                victory={fake=true},cues={{type='SPAWN',tick=0},{type='END',tick=9}}}} end
            local result=_ManualExplorationApplicationLogic:ManualCommand(owner,'ram-1','RETRY_SHARED_BOSS','battle-1',7,'retry',{})
            assert(result.ok)
            local replay=_HttpService:JSONDecode(result.payloadJson).replay
            assert(replay.terminal==false and replay.victory==nil and #replay.cues==1)
            assert(rs:GetEphemeralRuntimeData('ram-1').run.pendingBattle.battleId=='battle-1')
        ''')

    def test_failed_existing_abandon_commit_preserves_header_and_run(self):
        self.lua.execute('''
            frames(100);local before=rs.PayloadJson
            _PersistenceUnitOfWorkLogic.Commit=function(self,work)
                self:Rollback(work);return {ok=false} end -- The real Commit rolls back failed saves.
            local result=_ManualExplorationApplicationLogic:ManualCommand(owner,'ram-1','ABANDON_RUN','',7,'abandon-1',{})
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(rs.PayloadJson==before and rs:GetEphemeralRuntimeData('ram-1')~=nil)
            assert(characters.locked and characters.wallet==999 and characters.injury=='PREEXISTING')
        ''')

    def test_quiet_progress_uses_transport_only_and_is_bounded_without_changing_replay(self):
        self.lua.execute('''
            encounter.runtime.terminal=false;encounter.settlementPending=nil
            encounter.runtime.cues={};encounter.runtime.currentTick=0
            local before=rs.PayloadJson
            local cursor=run.parties.P01.sharedBossReplayCursor
            productionPublishSharedBossReplay(rs,data)
            assert(#notices==0)
            local ticks=math.ceil(1000/_CombatRuntimeCatalogLogic:GetInteger('STEP_MS'))
            for i=1,12 do
                encounter.runtime.currentTick=i*ticks-1
                productionPublishSharedBossReplay(rs,data)
                assert(#notices==i-1)
                encounter.runtime.currentTick=i*ticks
                productionPublishSharedBossReplay(rs,data)
                productionPublishSharedBossReplay(rs,data)
                assert(#notices==i and notices[i].progressOnly and notices[i].currentTick==i*ticks)
                assert(notices[i].terminal==nil and notices[i].cues==nil)
            end
            assert(run.parties.P01.sharedBossReplayCursor==cursor and data.run.pendingBattle.battleId=='battle-1')
            assert(rs.PayloadJson==before and storageCalls==0 and dirtyCalls==0 and commits==0)
        ''')

    def test_failed_finished_not_ready_or_foreign_round_cannot_emit_progress(self):
        self.lua.execute('''
            encounter.runtime.currentTick=99999
            assert(rs:BuildSharedBossProgressChunk(data)==nil) -- Pending settlement/terminal.
            encounter.runtime.terminal=false;encounter.settlementPending=nil
            assert(rs:BuildSharedBossProgressChunk(data)==nil) -- Establish the first baseline.
            encounter.runtime.currentTick=encounter.runtime.currentTick+99999
            encounter.roundEndPending='FAULT';assert(rs:BuildSharedBossProgressChunk(data)==nil)
            encounter.roundEndPending=nil;run.parties.P01.sharedBossReplayReady=false
            assert(rs:BuildSharedBossProgressChunk(data)==nil)
            run.parties.P01.sharedBossReplayReady=true;run.parties.P01.sharedBossReplayCombatId=-1
            assert(rs:BuildSharedBossProgressChunk(data)==nil)
            run.parties.P01.sharedBossReplayCombatId=encounter.combatSerial;data.run.pendingBattle=nil
            assert(rs:BuildSharedBossProgressChunk(data)==nil and #notices==0)
        ''')


class SharedBossClientLiveness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = fixture.BASE_CREATE_HARNESS()
        cls.lua = cls.h.lua
        for name, methods in [
            ('CombatReplayDirectorLogic', {'OnUpdate', 'StartReplay', 'ScheduleTick', 'PublishLiveRecoveryRequired', 'AppendReplayCues'}),
            ('PlayerRunStateComponent', {'ReceiveSharedBossReplay'}),
            ('ExpeditionCombatSessionOrchestratorLogic', {'HandleReplayPresentationEvent'}),
            ('ManualExplorationUILogic', {'BeginSharedBossRecovery', 'CompleteSharedBossRecovery',
                'RenderSharedBossRecovery', 'SetRunInteractionEnabled', 'ContextAction1'}),
            ('ManualExplorationMapGraphPresenterLogic', {'SupportResumeAfterReplay'}),
            ('PlayerRunStateSupportLogic', {'SupportAcknowledgeBattleReplay'})]:
            cls.h.load_class(name, methods)

    def setUp(self):
        self.lua.execute('''
            function isvalid(value) return value~=nil end
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            _LiveAutoExplorationUILogic={JobId='', WatchInput=function() end, IsExitRequested=function() return false end}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            _LiveAutoExplorationHandoffLogic={HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}
            _ManualCombatOutcomePresenterLogic={DeferSettlement=function() return false end}
            events,routes,sends={}, {}, {}
            _UIPresentationEventBusLogic={Replay=function(self,action,raw) table.insert(events,{action=action,payload=_HttpService:JSONDecode(raw)}) end,
                DecodePresentationEnvelope=function(self,topic,action,raw) return _HttpService:JSONDecode(raw) end,
                DecodeObject=function(self,raw) return _HttpService:JSONDecode(raw) end}
            _UIScreenStateLogic={Navigate=function(self,action,raw) table.insert(routes,action) end}
            function entity() return {Enable=false,TextGUIRendererComponent={Text=''},GetChildByName=function() return nil end} end
            function button() return {Enable=false,Entity=entity()} end
            ui=_ManualExplorationUILogic
            ui._T={};ui.SessionActive=true;ui.Run={runId='r1',pendingBattleId='b1',state='ACTIVE_WAITING_INPUT'}
            ui.RequestPhase='IDLE';ui.SharedBossRecovery=nil;ui.AutoReplayActive=false
            ui.Manual={parties={P01={}},playerPartyId='P01'}
            ui.ScreenRoot=entity();ui.Action1Button=button();ui.Action2Button=button();ui.AbandonButton=button()
            ui.AbandonConfirmYesButton=button();ui.AbandonConfirmNoButton=button();ui.EscapeButton=button()
            ui.NodeFunctionChoiceYesButton=button();ui.NodeFunctionChoiceNoButton=button();ui.InventoryButton=button()
            ui.Action1CooldownText={Entity=entity()};ui.StatusText={Text=''}
            ui.InventoryRoot=entity();ui.ActivityRoot=entity();ui.EventRoot=entity();ui.EncounterRoot=entity()
            ui.NodeFunctionChoiceRoot=entity();ui.AbandonConfirmRoot=entity()
            ui.GetPlayerParty=function() return ui.Manual.parties.P01 end
            ui.SetNodeButtonsEnabled=function(self,value) nodeEnabled=value end
            ui.CloseTacticalMenu=function() end;ui.ClearPresentationTimers=function() end
            ui.SendCommand=function(self,cmd,arg) table.insert(sends,{command=cmd,argument=arg}) end
            ui.Render=function() end
            director=_CombatReplayDirectorLogic
            director.LiveIdleSeconds=0;director.LiveServerTick=0;director.LiveRecoveryNotified=false
            director.IsPaused=false;director.IntroActive=false;director.StartupReady=true;director.WaitingForChunk=true
            director.ReplayData={streamMode='LIVE',runId='r1',bossInstanceId='boss1',combatId=4,cues={}}
            saved=director.ReplayData
            mapWindow=entity()
            context={GetSessionActive=function() return true end,GetRun=function() return ui.Run end,
                GetScreenRoot=function() return ui.ScreenRoot end,GetMapWindow=function() return mapWindow end,
                GetManual=function() return ui.Manual end,GetPlayerParty=function() return ui:GetPlayerParty() end,
                SendCommand=function(cmd,arg) table.insert(sends,{command=cmd,argument=arg}) end,
                Render=function() end,PresentPendingActivityIfNeeded=function() error('resumed unfinished activity') end,
                IsSharedBossRecoveryActive=function() return ui.SharedBossRecovery~=nil end,
                RenderSharedBossRecovery=function() ui:RenderSharedBossRecovery() end}
            _ManualExplorationMapGraphPresenterLogic.InstalledContexts={default=context}
        ''')

    def test_live_wait_is_bounded_without_fake_end_or_ack(self):
        self.lua.execute('''
            assert(director.LiveIdleRecoverySeconds==3)
            director:OnUpdate(2.9);assert(#events==0)
            director:OnUpdate(0.1)
            assert(#events==1 and events[1].action=='RECOVERY_REQUIRED')
            director:OnUpdate(100);assert(#events==1)
            assert(events[1].payload.combatId==4 and events[1].payload.terminal==nil)
            assert(#sends==0 and director.ReplayData==saved)
        ''')

    def test_pause_nonlive_and_progress_do_not_trigger_watchdog(self):
        self.lua.execute('''
            director.IsPaused=true;director:OnUpdate(100);assert(#events==0)
            director.IsPaused=false;director.ReplayData.streamMode='RECORDED';director:OnUpdate(100);assert(#events==0)
            director.ReplayData.streamMode='LIVE';director.WaitingForChunk=false;director:OnUpdate(100);assert(#events==0)
            director.WaitingForChunk=true;director:OnUpdate(2);assert(#events==0)
            director.WaitingForChunk=false;director:OnUpdate(1)
            director.WaitingForChunk=true;director:OnUpdate(2);assert(#events==0)
        ''')

    def test_quiet_server_progress_keeps_valid_long_wait_and_stale_signals_cannot_mask_stall(self):
        self.lua.execute('''
            director.CursorTick=20;director.CueIndex=1
            for i=1,12 do
                director:OnUpdate(1)
                assert(director:AppendReplayCues(_HttpService:JSONEncode({bossInstanceId='boss1',combatId=4,
                    progressOnly=true,currentTick=i*20})))
            end
            assert(#events==0 and director.WaitingForChunk and #saved.cues==0)
            assert(director.CursorTick==20 and director.CueIndex==1 and #sends==0)
            director:OnUpdate(2)
            director:AppendReplayCues(_HttpService:JSONEncode({bossInstanceId='boss1',combatId=4,progressOnly=true,currentTick=240}))
            director:AppendReplayCues(_HttpService:JSONEncode({bossInstanceId='boss1',combatId=4,progressOnly=true,currentTick=200}))
            assert(not director:AppendReplayCues(_HttpService:JSONEncode({bossInstanceId='other',combatId=4,progressOnly=true,currentTick=9999})))
            assert(not director:AppendReplayCues(_HttpService:JSONEncode({bossInstanceId='boss1',combatId=3,progressOnly=true,currentTick=9999})))
            director:OnUpdate(1)
            assert(#events==1 and events[1].action=='RECOVERY_REQUIRED' and saved.terminal==nil)
        ''')

    def test_server_progress_cannot_hide_stuck_local_startup(self):
        self.lua.execute('''
            director.StartupReady=false;director.WaitingForChunk=false
            for i=1,3 do
                director:AppendReplayCues(_HttpService:JSONEncode({bossInstanceId='boss1',combatId=4,progressOnly=true,currentTick=i*20}))
                director:OnUpdate(1)
            end
            assert(#events==1 and #sends==0)
        ''')

    def test_map_recovery_does_not_ack_and_exposes_retry_and_abandon(self):
        self.lua.execute('''
            context.Render=function() error('projection unavailable') end
            ui:BeginSharedBossRecovery(saved)
            assert(routes[1]=='RESUME_MANUAL' and #sends==0)
            _ManualExplorationMapGraphPresenterLogic:SupportResumeAfterReplay('default')
            assert(#sends==0 and mapWindow.Enable and ui.ScreenRoot.Enable)
            assert(ui.Action1Button.Enable and ui.AbandonButton.Enable and nodeEnabled==false)
            assert(not ui.Action2Button.Entity.Enable and not ui.InventoryButton.Enable)
            ui:ContextAction1()
            assert(#sends==1 and sends[1].command=='RETRY_SHARED_BOSS' and sends[1].argument=='b1')
            assert(ui.Run.pendingBattleId=='b1')
        ''')

    def test_abandon_remains_enabled_during_pending_encounter_and_choice(self):
        self.lua.execute('''
            ui.SharedBossRecovery=nil;ui.InventoryOpen=false;ui.NodeFunctionChoiceOpen=true;ui.AbandonConfirmOpen=false
            ui.Manual.parties.P01.pendingEncounter={kind='SQUAD'}
            ui:SetRunInteractionEnabled(true)
            assert(ui.AbandonButton.Enable and nodeEnabled==false)
        ''')

    def test_only_matching_committed_terminal_can_complete_recovery(self):
        self.lua.execute('''
            local staged,presented=0,0
            _BossVictoryOverlayLogic={StageVictory=function() staged=staged+1 end,
                PresentStaged=function() presented=presented+1 end}
            ui.SharedBossRecovery={replay=saved}
            ui:CompleteSharedBossRecovery({bossInstanceId='other',combatId=4,terminal=true})
            ui:CompleteSharedBossRecovery({bossInstanceId='boss1',combatId=3,terminal=true})
            ui:CompleteSharedBossRecovery({bossInstanceId='boss1',combatId=4,terminal=false})
            assert(ui.SharedBossRecovery~=nil and #routes==0)
            ui:CompleteSharedBossRecovery({bossInstanceId='boss1',combatId=4,terminal=true,victory={rows={}}})
            assert(ui.SharedBossRecovery==nil and routes[1]=='RESUME_MANUAL')
            assert(staged==1 and presented==1 and #sends==0)
            ui:CompleteSharedBossRecovery({bossInstanceId='boss1',combatId=4,terminal=true,victory={rows={}}})
            assert(staged==1 and presented==1)
        ''')

    def test_event_orchestrator_releases_stage_without_terminal_and_filters_late_chunks(self):
        self.lua.execute('''
            local orchestration=_ExpeditionCombatSessionOrchestratorLogic
            local released=0
            orchestration.ReleaseCombatPresentation=function(self,key,reason)
                assert(reason=='SHARED_BOSS_RECOVERY');released=released+1;director.ReplayData=nil end
            orchestration.InstalledContexts={default={GetReplayOwner=function() return 'MANUAL' end,
                GetManualRecovery=function() return ui.SharedBossRecovery end,
                BeginManualRecovery=function(replay) ui:BeginSharedBossRecovery(replay) end,
                CompleteManualRecovery=function(payload) ui:CompleteSharedBossRecovery(payload) end}}
            local event={Topic='REPLAY',Action='CHUNK',PayloadJson=_HttpService:JSONEncode({bossInstanceId='other',combatId=4,recoveryRequired=true})}
            orchestration:HandleReplayPresentationEvent('default',event)
            assert(released==0 and ui.SharedBossRecovery==nil)
            event.PayloadJson=_HttpService:JSONEncode({bossInstanceId='boss1',combatId=4,recoveryRequired=true})
            orchestration:HandleReplayPresentationEvent('default',event)
            assert(released==1 and ui.SharedBossRecovery.replay==saved and #sends==0)
            event.PayloadJson=_HttpService:JSONEncode({bossInstanceId='boss1',combatId=3,terminal=true})
            orchestration:HandleReplayPresentationEvent('default',event)
            assert(ui.SharedBossRecovery~=nil)
            event.PayloadJson=_HttpService:JSONEncode({bossInstanceId='boss1',combatId=4,terminal=true})
            orchestration:HandleReplayPresentationEvent('default',event)
            assert(ui.SharedBossRecovery==nil)
        ''')

    def test_invalid_live_roster_still_has_a_recovery_exit(self):
        self.lua.execute('''
            director.ReplayData=nil
            local orchestration=_ExpeditionCombatSessionOrchestratorLogic
            orchestration.ReleaseCombatPresentation=function() end
            orchestration.InstalledContexts={default={GetReplayOwner=function() return 'MANUAL' end,
                GetManualRecovery=function() return ui.SharedBossRecovery end,
                BeginManualRecovery=function(replay) ui:BeginSharedBossRecovery(replay) end}}
            saved.cues=nil
            orchestration:HandleReplayPresentationEvent('default',{Topic='REPLAY',Action='RECOVERY_REQUIRED',
                PayloadJson=_HttpService:JSONEncode({runId='r1',bossInstanceId='boss1',combatId=4,replay=saved})})
            assert(ui.SharedBossRecovery~=nil and routes[1]=='RESUME_MANUAL' and #sends==0)
            _ManualExplorationMapGraphPresenterLogic:SupportResumeAfterReplay('default')
            assert(ui.AbandonButton.Enable)
        ''')

    def test_invalid_start_and_failed_native_timer_publish_recovery_once(self):
        self.lua.execute('''
            director.StopReplay=function(self) self.ReplayData=nil;self.LiveRecoveryNotified=false end
            _ExpeditionPresentationRuleCatalogLogic={GetNumber=function() return 1 end}
            local broken={streamMode='LIVE',runId='r1',bossInstanceId='boss1',combatId=4,cues={}}
            director:StartReplay(_HttpService:JSONEncode({replay=broken}))
            assert(director.ReplayData==nil and #events==1)
            assert(events[1].payload.replay.runId=='r1' and events[1].payload.terminal==nil)
            events={};director.LiveRecoveryNotified=false;director.ReplayData=saved
            director.TimerId=0;director.CombatStarted=true;director.ReplayStepSeconds=0.05;director.Speed=1
            _TimerService={SetTimerRepeat=function() return 0 end}
            director:ScheduleTick();director:ScheduleTick()
            assert(#events==1 and events[1].action=='RECOVERY_REQUIRED' and #sends==0)
        ''')

    def test_receiver_accepts_matching_late_end_only_after_director_release(self):
        self.lua.execute('''
            director.ReplayData=nil;ui.SharedBossRecovery={replay=saved}
            local receiver=_PlayerRunStateComponent
            -- Native entity delivery feeds the existing LocalPlayer presentation subscription.
            function UIPresentationEvent() return {} end
            local orchestration=_ExpeditionCombatSessionOrchestratorLogic
            orchestration.InstalledContexts={default={GetManualRecovery=function() return ui.SharedBossRecovery end}}
            receiver.Entity={SendEvent=function(self,event)
                assert(event.Topic=='REPLAY_TRANSPORT' and event.Action=='CHUNK')
                orchestration:HandleReplayPresentationEvent('default',event)
            end}
            local function receive(run,boss,serial)
                receiver:ReceiveSharedBossReplay(run,_HttpService:JSONEncode({bossInstanceId=boss,combatId=serial,terminal=true}))
            end
            receive('other','boss1',4);receive('r1','other',4);receive('r1','boss1',3)
            assert(#events==0)
            receive('r1','boss1',4)
            assert(#events==1 and events[1].action=='CHUNK' and events[1].payload.terminal)
            ui.SharedBossRecovery=nil;receive('r1','boss1',4);assert(#events==1)
        ''')

    def test_early_ack_keeps_pending_battle_and_version(self):
        self.lua.execute('''
            local data={version=7,run={pendingBattle={battleId='b1'},manual={playerPartyId='P01',
                rules={bossCombatMode='SHARED_INCREMENTAL_V1'},parties={P01={bossEngaged=true}}}}}
            local handle={Failure=function(self,code,version) return {ok=false,code=code,version=version} end}
            local result=_PlayerRunStateSupportLogic:SupportAcknowledgeBattleReplay(data,handle,'b1','ack')
            assert(not result.ok and result.code=='BATTLE_REPLAY_PENDING')
            assert(data.run.pendingBattle.battleId=='b1' and data.version==7 and data.run.lastAcknowledgedBattleId==nil)
        ''')


if __name__ == '__main__':
    unittest.main()
