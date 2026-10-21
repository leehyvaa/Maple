"""Actual Maker fixture/Step/SDK authored code; native storage is poisoned.

Environment, flag cache, engine clock/wait/timer and UI owner are explicit host
ports. A PASS here is not Maker timing, native RPC or full account integration.
"""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class MakerFaultFixtureTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ('ResilienceMakerFaultFixtureLogic','ResilienceMakerClientProbeLogic','ResiliencePolicyLogic',
                     'PersistenceRecoveryStepLogic','PersistenceWriteRecoveryLogic','UIRequestWaitLogic'):
            self.h.load_class(name)
        load_authored_handler(self.h,'ResilienceMakerFaultFixtureLogic','HandleUserLeave')
        self.lua.execute('''
            fixture=_ResilienceMakerFaultFixtureLogic;maker=true;published=false;enabled=true
            nativeCalls=0;kicks=0;flagCalls=0;waitCalls={};logs={};_UtilLogic.ElapsedSeconds=0
            Environment={IsMakerPlay=function()return maker end,IsPublishedPlay=function()return published end}
            _OperationalFlagLogic={IsCachedFeatureEnabled=function(_,id)
                assert(id=='RESILIENCE_FAULT_INJECTION_ENABLED');flagCalls=flagCalls+1
                if flagThrows then error('synthetic flag failure')end
                return enabled end}
            local poison=function()nativeCalls=nativeCalls+1;error('native capability forbidden')end
            _DataStorageService=setmetatable({},{__index=poison})
            _UserService={KickUser=function()kicks=kicks+1;error('kick forbidden')end}
            wait=function(seconds)
                table.insert(waitCalls,seconds);_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
                if duringWait~=nil then duringWait()end
            end
            log=function(value)if logThrows then error('synthetic diagnostic sink failure')end;table.insert(logs,value)end
            log_error=log;log_warning=log
        ''')

    def test_all_fixed_cases_execute_current_step_with_native_poison_and_frozen_values(self):
        cases=('INCIDENT_6916_COMMITTED','INCIDENT_6916_UNCOMMITTED','LATE_COMMIT','QUOTA_REJECTED',
               'READ_QUOTA','READ_INTERNAL','READ_TIMEOUT','PARTIAL_ACK','WRITE_ACK_LOSS','WRITE_THROW',
               'READ_THROW','CONFLICT','MALFORMED','USER_LEAVE','USER_LEAVE_WRITE','DELAY_READ','DELAY_WRITE')
        for case in cases:
            with self.subTest(case=case):
                self.lua.globals().case_name=case
                self.lua.execute('''
                    local result=fixture:RunCase(case_name,0)
                    assert(result.ok,result.resolution or result.code)
                    assert(result.scope=='CURRENT_STEP_RAM_ONLY' and not result.nativeCapability)
                    assert(result.appliedTransitions<=1 and result.repeatedApplies==0)
                    assert(fixture.Current.closed and nativeCalls==0 and kicks==0)
                ''')

    def test_published_nonmaker_off_missing_and_throwing_flag_reject_creation_and_ui_permission(self):
        for maker,published,enabled,throws in ((True,True,True,False),(False,False,True,False),
                (False,True,True,False),(True,False,False,False),(True,False,True,True)):
            with self.subTest(maker=maker,published=published,enabled=enabled,throws=throws):
                self.lua.globals().maker=maker;self.lua.globals().published=published
                self.lua.globals().enabled=enabled;self.lua.globals().flagThrows=throws
                self.lua.execute('''
                    assert(not fixture:RunCase('INCIDENT_6916_COMMITTED',0).ok)
                    assert(not fixture:EnableClientProbe(3) and not fixture.ClientProbeEnabled)
                    assert(fixture.Current==nil and nativeCalls==0)
                ''')
        self.lua.execute('maker=true;published=false;flagThrows=false;_OperationalFlagLogic=nil;assert(not fixture:Available())')

    def test_existing_ports_after_off_close_environment_change_and_new_case_never_fall_through(self):
        self.lua.execute('''
            local state=fixture:NewCase('INCIDENT_6916_UNCOMMITTED',0)
            local ports=fixture:Ports(state);local before=copy(state.durable)
            enabled=false
            assert(not ports.alive() and ports.read({'Resources'}).fixtureClosed)
            assert(ports.write(state.values).fixtureClosed and fixture:SameValues(state.durable,before))
            enabled=true
            local nextState=fixture:NewCase('LATE_COMMIT',0);assert(nextState.ok)
            assert(not ports.alive() and ports.write(state.values).fixtureClosed)
            published=true
            local nextPorts=fixture:Ports(nextState)
            assert(not nextPorts.alive() and nextPorts.read({'Resources'}).fixtureClosed)
            assert(nativeCalls==0 and state.writeCalls==0 and nextState.writeCalls==0)
        ''')

    def test_real_user_leave_handler_and_end_play_retire_only_fixture_callbacks(self):
        self.lua.execute('''
            local state=fixture:NewCase('DELAY_READ',3);local ports=fixture:Ports(state)
            assert(fixture:EnableClientProbe(3))
            duringWait=function()fixture:HandleUserLeave({UserId='synthetic',ProfileCode='synthetic'})end
            local result=fixture:Step(state)
            assert(not result.ok and result.resolution=='CLOSING' and not fixture.ClientProbeEnabled)
            assert(state.closedReason=='USER_LEAVE' and ports.write(state.values).fixtureClosed)
            duringWait=nil
            local nextState=fixture:NewCase('DELAY_WRITE',0);local nextPorts=fixture:Ports(nextState)
            fixture:OnEndPlay()
            assert(not nextPorts.alive() and nextPorts.write(nextState.values).fixtureClosed)
            assert(nativeCalls==0 and kicks==0)
        ''')
        for denial in ('enabled=false','published=true','maker=false'):
            with self.subTest(denial=denial):
                self.lua.execute('maker=true;published=false;enabled=true;fixture:Close("NEXT")')
                self.lua.execute('state=fixture:NewCase("PARTIAL_ACK",0);original=copy(state.durable);'+denial)
                self.lua.execute('''
                    fixture:HandleUserLeave({UserId='synthetic',ProfileCode='synthetic'})
                    assert(state.closed and state.closedReason=='USER_LEAVE')
                    assert(fixture:SameValues(state.durable,original) and state.readCalls==0 and state.writeCalls==0)
                    assert(fixture:Ports(state).write(state.values).fixtureClosed and nativeCalls==0 and kicks==0)
                ''')

    def test_off_during_yield_prevents_new_ram_write_and_rechecks_environment_at_use(self):
        for close in ("enabled=false","published=true","maker=false"):
            with self.subTest(close=close):
                self.setUp()
                self.lua.execute('duringWait=function() '+close+' end')
                self.lua.execute('''
                    local result=fixture:RunCase('DELAY_WRITE',3)
                    assert(not result.ok and result.resolution=='CLOSING')
                    assert(fixture.Current.appliedTransitions==0 and fixture.Current.closed)
                    assert(nativeCalls==0 and #waitCalls==1 and waitCalls[1]==3)
                ''')

    def test_three_ten_thirty_delays_use_the_engine_wait_port_not_fabricated_elapsed(self):
        for phase in ('DELAY_READ','DELAY_WRITE'):
            for seconds in (3,10,30):
                with self.subTest(phase=phase,seconds=seconds):
                    self.lua.globals().phase=phase;self.lua.globals().seconds=seconds
                    self.lua.execute('''
                        local before=#waitCalls
                        local result=fixture:RunCase(phase,seconds)
                        assert(result.ok and result.elapsedSeconds==seconds)
                        assert(#waitCalls==before+1 and waitCalls[#waitCalls]==seconds and nativeCalls==0)
                    ''')

    def test_partial_success_ack_is_not_completion_until_exact_read_and_no_second_apply(self):
        self.lua.execute('''
            local state=fixture:NewCase('PARTIAL_ACK',0)
            local first=fixture:Step(state)
            assert(not first.ok and first.writeCode==0 and first.retries==1 and state.appliedTransitions==1)
            local second=fixture:Step(state)
            assert(second.ok and second.resolution=='COMMITTED' and state.writeCalls==1 and state.appliedTransitions==1)
            assert(fixture:SameValues(state.durable,state.values) and nativeCalls==0)
        ''')

    def test_quota_needs_rejection_witness_and_timeout_old_values_never_authorize_replay(self):
        self.lua.execute('''
            local state=fixture:NewCase('QUOTA_REJECTED',0);state.request.writeRejected=false
            local first=fixture:Step(state)
            assert(not first.ok and state.writeCalls==0)
            state.request.writeRejected=true
            assert(fixture:Step(state).ok and state.writeCalls==1)
            fixture:Close('NEXT')
            state=fixture:NewCase('LATE_COMMIT',0)
            assert(not fixture:Step(state).ok and state.writeCalls==0)
            fixture:Apply(state,state.values)
            assert(fixture:Step(state).ok and state.writeCalls==0 and state.appliedTransitions==1)
            assert(nativeCalls==0)
        ''')

    def test_6916_preserves_first_write_code_and_first_confirmation_read_failure(self):
        for name,writes in (('INCIDENT_6916_COMMITTED',0),('INCIDENT_6916_UNCOMMITTED',1)):
            self.lua.globals().name=name;self.lua.globals().wantedWrites=writes
            self.lua.execute('''
                local state=fixture:NewCase(name,0);local first=fixture:Step(state)
                assert(not first.ok and first.writeCode==1000001 and first.readCode==1000006)
                local second=fixture:Step(state)
                assert(second.ok and state.writeCalls==wantedWrites and state.appliedTransitions==1)
                fixture:Close('NEXT');assert(nativeCalls==0)
            ''')

    def test_bad_inputs_repeated_apply_and_diagnostic_throw_cannot_fake_success_or_hold_fixture(self):
        self.lua.execute('''
            assert(not fixture:RunCase('UNKNOWN',0).ok and not fixture:RunCase('LATE_COMMIT',-1).ok)
            assert(not fixture:RunCase('LATE_COMMIT',31).ok)
            local state=fixture:NewCase('DELAY_READ',0)
            local wrong=copy(state.values);wrong.Resources='different'
            assert(not pcall(function()fixture:Write(state,wrong)end))
            fixture:Apply(state,state.values)
            local result=fixture:Finish(state,{ok=true,resolution='COMMITTED'})
            assert(not result.ok and result.repeatedApplies==1)
            logThrows=true
            result=fixture:RunCase('INCIDENT_6916_COMMITTED',0)
            assert(result.ok and fixture.Current.closed and nativeCalls==0 and kicks==0)
        ''')

    def test_dormant_fixture_has_no_flag_or_native_calls_and_ui_permission_is_revoked_on_off(self):
        self.lua.execute('''
            local before=flagCalls
            for i=1,100 do fixture:OnUpdate(0.01)end
            assert(flagCalls==before and nativeCalls==0)
            assert(fixture:EnableClientProbe(30) and fixture.ClientProbeEnabled and fixture.ClientProbeDelay==30)
            enabled=false;fixture:OnUpdate(0.1)
            assert(not fixture.ClientProbeEnabled and nativeCalls==0)
        ''')

    def install_client_probe(self):
        self.lua.execute('''
            assert(fixture:EnableClientProbe(30))
            _UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='PRODUCT_HOME'}
            _TimerService={SetTimerOnce=function(_,callback,seconds)timerCallback=callback;timerDelay=seconds;return 17 end,
                ClearTimer=function(_,id)assert(id==17)end}
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _UIRequestWaitLogic:RegisterReportPort({send=function()end})
        ''')
        self.lua.execute((ROOT/'tools/msw/fixtures/resilience/maker_ui_wait_probe.lua').read_text(encoding='utf-8'))

    def test_actual_sdk_probe_expires_at_two_ten_and_discards_late_other_screen(self):
        self.install_client_probe()
        self.lua.execute('''
            local probe=_ResilienceMakerClientProbeLogic.Current
            for i=1,10 do _UtilLogic.ElapsedSeconds=i;_UIRequestWaitLogic:Advance(1)end
            assert(probe.visualAt==2 and probe.expiredAt==10 and timerDelay==30)
            _UIScreenStateLogic.CurrentScreen='OTHER';_UtilLogic.ElapsedSeconds=30;timerCallback()
            assert(not probe.owner.active and nativeCalls==0)
            assert(string.find(logs[#logs],'STALE_DROPPED',1,true))
        ''')

    def test_client_probe_requires_server_permission_and_published_always_denies(self):
        source=(ROOT/'tools/msw/fixtures/resilience/maker_ui_wait_probe.lua').read_text(encoding='utf-8')
        self.lua.execute("_UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='PRODUCT_HOME'}")
        with self.assertRaises(Exception):self.lua.execute(source)
        self.lua.execute('assert(fixture:EnableClientProbe(3));published=true')
        with self.assertRaises(Exception):self.lua.execute(source)
        self.lua.execute('assert(nativeCalls==0)')

    def test_fixture_and_probe_never_acquire_storage_or_mutate_business_entrypoints(self):
        source=(ROOT/'RootDesk/MyDesk/Testing/ResilienceMakerFaultFixtureLogic.mlua').read_text(encoding='utf-8')
        client=(ROOT/'tools/msw/fixtures/resilience/maker_ui_wait_probe.lua').read_text(encoding='utf-8')
        client+=(ROOT/'RootDesk/MyDesk/Testing/ResilienceMakerClientProbeLogic.mlua').read_text(encoding='utf-8')
        self.assertNotIn('_DataStorageService',source+client)
        self.assertNotIn('SaveAtomic',source+client)
        self.assertNotIn('_GameRequestBridge',client)
        self.assertIn('_PersistenceRecoveryStepLogic:Resolve',source)
        self.assertNotIn('_PersistenceWriteRecoveryLogic:Resolve',source)

    def test_client_probe_off_endplay_and_timer_failure_release_only_its_owner(self):
        self.install_client_probe()
        self.lua.execute('''
            local ui=_ResilienceMakerClientProbeLogic;local original=ui.Current
            fixture.ClientProbeEnabled=false;ui:OnUpdate(0.1)
            assert(ui.Current==nil and original.owner.nonblocking and not original.owner.active and original.timer==nil)
            assert(fixture:EnableClientProbe(3));assert(ui:Begin().ok)
            local second=ui.Current;ui:OnEndPlay()
            assert(ui.Current==nil and second.owner.nonblocking and second.timer==nil)
            _TimerService.SetTimerOnce=function()return 0 end
            local result=ui:Begin()
            assert(not result.ok and result.code=='TIMER_UNAVAILABLE' and ui.Current==nil and nativeCalls==0)
        ''')



    def test_native_ack_hooks_are_fixed_profile_reason_and_one_shot_only(self):
        self.lua.execute('''
            assert(not fixture:ArmAccountCase('real-profile','LEAGUE_CHEST'))
            assert(not fixture:ArmAccountCase('MFL21','TUTORIAL'))
            assert(fixture:ArmAccountCase('MFL21','LEAGUE_CHEST'))
            local owner={PlayerComponent={ProfileCode='MFL21'}}
            local ack={code=0,keys={'Resources','League'}}
            assert(fixture:MaskAccountWriteAck(owner,'OTHER',ack)==ack)
            local lost=fixture:MaskAccountWriteAck(owner,'LEAGUE_REWARD_CHEST',ack)
            assert(lost.code==1000001 and #lost.keys==0 and ack.code==0 and #ack.keys==2)
            assert(fixture:MaskAccountWriteAck(owner,'LEAGUE_REWARD_CHEST',ack)==ack)
            for i=1,3 do assert(fixture:BeforeAccountConfirmation(owner).code==1000006)end
            assert(fixture:BeforeAccountConfirmation(owner)==nil)
            assert(fixture.AccountFaults.MFL21.nativeWrites==2 and fixture.AccountFaults.MFL21.writesMasked==1)
            assert(nativeCalls==0 and kicks==0)
        ''')

    def test_prearmed_native_hooks_deny_published_off_and_nonmaker_without_consumption(self):
        for denial in ('published=true','enabled=false','maker=false'):
            with self.subTest(denial=denial):
                self.setUp()
                self.lua.execute('''
                    assert(fixture:ArmAccountCase('MFT21','TUTORIAL'))
                    owner={PlayerComponent={ProfileCode='MFT21'}};ack={code=0,keys={'Resources'}}
                '''+denial)
                self.lua.execute('''
                    assert(fixture:MaskAccountWriteAck(owner,'TUTORIAL_PROGRESS',ack)==ack)
                    assert(fixture:BeforeAccountConfirmation(owner)==nil)
                    assert(fixture.AccountFaults.MFT21.writesMasked==0)
                    assert(not fixture:ArmAccountCase('MFN22','NEW_ACCOUNT'))
                    fixture:OnEndPlay();assert(next(fixture.AccountFaults)==nil and nativeCalls==0)
                ''')

    def test_reset_inbox_injection_never_consumes_other_storage_or_profile(self):
        self.lua.execute('''
            _OperatorAccountFieldCatalogLogic={OperationStorageName=function()return 'OPS' end}
            assert(fixture:ArmAccountCase('MFR21','RESET_INBOX'))
            assert(fixture:BeforeResetInboxRead('FLAGS','inbox:MFR21')==nil)
            assert(fixture:BeforeResetInboxRead('OPS','inbox:real-profile')==nil)
            assert(fixture:BeforeResetInboxRead('OPS','op:MFR21')==nil)
            local result=fixture:BeforeResetInboxRead('OPS','inbox:MFR21')
            assert(not result.ok and result.nativeCode==1000001 and result.retryable)
            assert(fixture:BeforeResetInboxRead('OPS','inbox:MFR21')==nil)
            assert(fixture.AccountFaults.MFR21.sharedErrors==1 and nativeCalls==0)
        ''')

    def test_native_absence_observer_never_replaces_present_or_corrupt_input(self):
        self.lua.execute('''
            events={};_ResilienceReportLogic={Record=function(_,owner,event)table.insert(events,event)end}
            assert(fixture:ArmAccountCase('MFN22','NEW_ACCOUNT'))
            local owner={PlayerComponent={ProfileCode='MFN22'}}
            local absent={items={{KeyInfo={Key='Resources',Version='*0'}}}}
            fixture:ObserveNativeAbsence(owner,absent,false)
            assert(absent.items[1].Value==nil and #events==1 and events[1].action=='FAULT_INJECTION')
            local existing={items={{KeyInfo={Key='Resources',Version='v1'},Value=''}}}
            fixture:ObserveNativeAbsence(owner,existing,false)
            assert(existing.items[1].Value=='' and #events==1)
            fixture:ObserveReport({profileCode='MFN22',eventType='RETRY_RECOVERED'})
            assert(#fixture.AccountFaults.MFN22.reports==1)
            enabled=false;fixture:ObserveReport({profileCode='MFN22',eventType='TERMINAL'})
            assert(#fixture.AccountFaults.MFN22.reports==1 and nativeCalls==0)
        ''')


    def test_native_storage_caller_keeps_published_ack_and_only_masks_maker_fixture(self):
        self.h.load_class('LiveOpsJournalStorageLogic', {'AdjustMakerWriteAck'})
        self.lua.execute('''
            assert(fixture:ArmAccountCase('MFL21','LEAGUE_CHEST'))
            local owner={PlayerComponent={ProfileCode='MFL21'}}
            local ack={code=0,keys={'Resources','League'}}
            published=true
            assert(_LiveOpsJournalStorageLogic:AdjustMakerWriteAck(owner,'LEAGUE_REWARD_CHEST',ack)==ack)
            assert(fixture.AccountFaults.MFL21.writesMasked==0)
            published=false
            assert(_LiveOpsJournalStorageLogic:AdjustMakerWriteAck(owner,'LEAGUE_REWARD_CHEST',ack).code==1000001)
            assert(ack.code==0 and nativeCalls==0)
        ''')


if __name__=='__main__':unittest.main(verbosity=2)
