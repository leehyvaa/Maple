"""Actual ancillary UI owners with detached native transport/control ports; no Maker claim."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
from ui_request_ownership_regression import load_authored_handler


class AncillaryClientWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('UIRequestWaitLogic', 'EquipmentSpecPresenterLogic', 'NotificationBadgeLogic', 'PowerChangeFeedbackLogic'):
            cls.h.load_class(name)
        cls.h.load_class('ClientDisplaySettingsLogic', {'NormalizeMapLandmarks'})
        for kind in ('Audio', 'Display'):
            name = f'Client{kind}SettingsPersistenceLogic'
            cls.h.load_class(name)
            for event in (f'On{kind}SettingsEvent', 'OnSettingsObserved', 'OnSettingsWriteConfirmed'):
                load_authored_handler(cls.h, name, event)
        for name, event in (('EquipmentSpecPresenterLogic', 'OnEquipmentSpecsResult'),
                            ('NotificationBadgeLogic', 'OnBadgeRequestResult'),
                            ('PowerChangeFeedbackLogic', 'OnRequestResult')):
            load_authored_handler(cls.h, name, event)
        cls.actual_power_presenter = cls.lua.globals()._PowerChangeFeedbackLogic.PresentDelta

    def setUp(self):
        self.lua.execute('''
          isvalid=function(value)return type(value)=='table'end
          log=function()end;log_warning=function()end;log_error=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          _UIPresentationEventBusLogic={Publish=function()end,DecodePresentationEnvelope=function(_,topic,action,raw)return raw end,
            DecodeObject=function(_,raw)return raw end}
          Environment={IsPublishedPlay=function()return true end}
          local serial=0;_UtilLogic={ElapsedSeconds=0,NewGuid=function()serial=serial+1 return 'id'..serial end}
          _TimerService={SetTimerOnce=function()error('TIMER_UNAVAILABLE')end,ClearTimer=function()end}
          enabled=true;calls={};bridge={RequestLoadCached=function(_,id)table.insert(calls,{operation='Load',id=id})end}
          _UserService={LocalPlayer={GetComponent=function()return bridge end}}
          _GameRequestBridgeCharacterLogic={RequestGetEquipmentSpecs=function(_,owner,ids,id)table.insert(calls,{operation='GetEquipmentSpecs',ids=ids,id=id})end}
          _GameRequestBridgeNotificationLogic={RequestSummary=function(_,owner,id)table.insert(calls,{operation='NotificationBadgeSummary',id=id})end}
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          specs=_EquipmentSpecPresenterLogic;specs:OnEndPlay()
          badges=_NotificationBadgeLogic;badges:OnEndPlay();badges.Ready=true;badges.PlayerDataReady=true
          badges.Definitions={MAIL_UNCLAIMED={},MARKET_ACTIVITY={},SAMPLE={}};badges.SourceCounts={MAIL_UNCLAIMED={},MARKET_ACTIVITY={},SAMPLE={}}
          badges.ParentBindings={};badges.MailRevision=3;badges.MarketRevision=3;badges.RequestGeneration=0
          badges.SourceCounts.MAIL_UNCLAIMED.SERVER_SUMMARY=7
          _AudioCueLogic={Play=function()end}
          power=_PowerChangeFeedbackLogic;power:OnEndPlay();presented=0
          power.PresentDelta=function(_,id,snapshot)presented=presented+1;power.Pending=nil end
          _PowerChangeFeedbackSupportLogic={ResolveScope=function()return {power=10,breakdown={}}end}
          toasts=0;_ToastPresenterLogic={ShowLocalized=function()toasts=toasts+1 end}
          _GameRequestBridgeAudioLogic={RequestSetAudioSettings=function(_,owner,m,b,s,id)table.insert(calls,{operation='SetAudioSettings',id=id,master=m})end}
          _GameRequestBridgeDisplayLogic={RequestSetDisplaySettings=function(_,owner,reduced,id,boss,treasure,altar)
            table.insert(calls,{operation='SetDisplaySettings',id=id,reduced=reduced,boss=boss,treasure=treasure,altar=altar})end}
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,owner,op,original,id)table.insert(calls,{operation='ObservedResult',id=id,original=original,originalOperation=op})end}
          audio=_ClientAudioSettingsPersistenceLogic;audio:OnEndPlay();audio.SettingsLoaded=true;audio.PendingMasterVolume=.5
          display=_ClientDisplaySettingsPersistenceLogic;display:OnEndPlay();display.SettingsLoaded=true;display.PendingReducedMotion=true;display.PendingMapLandmarks=nil
        ''')

    def test_display_landmark_six_argument_send_and_legacy_nil_preserve_same_request(self):
        # Actual client, RPC, application and domain setters; caller admission/UoW are
        # explicit in-memory ports. This does not claim native RPC omitted-argument behavior.
        self.lua.execute('''
          display:OnDisplaySettingsEvent({Topic='DISPLAY_SETTINGS',Action='LOCAL_CHANGED',PayloadJson={
            reducedMotion=true,mapLandmarks={BOSS=false,TREASURE=true,ALTAR=true}}})
          display:OnUpdate(.35);local sent=calls[1]
          assert(#calls==1 and sent.operation=='SetDisplaySettings' and sent.id==display.PendingSaveRequestId)
          assert(sent.reduced==true and sent.boss==false and sent.treasure==true and sent.altar==true)
          display:OnDisplaySettingsEvent({Topic='REQUEST_RESULT',Action='SetDisplaySettings',
            PayloadJson={clientActionId=sent.id,ok=false,code='SAVE_FAILED'}})
          waiters:Advance(2);display:OnUpdate(20)
          assert(display.PendingSaveRequestId==sent.id and display.PendingMapLandmarks.BOSS==false)
          local writes=0;for _,call in ipairs(calls)do if call.operation=='SetDisplaySettings'then writes=writes+1 end end
          assert(writes==1,'unknown result must not resend map toggles')
          sentDisplay=sent
        ''')
        saved_support=self.lua.globals()._GameRequestBridgeSupportLogic
        saved_uow=self.lua.globals()._PersistenceUnitOfWorkLogic
        saved_bridge=self.lua.globals()._GameRequestBridgeDisplayLogic
        try:
            self.lua.globals()._GameRequestBridgeDisplayLogic=self.h.load_class('GameRequestBridgeDisplayLogic')
            self.lua.globals()._DisplaySettingsApplicationLogic=self.h.load_class('DisplaySettingsApplicationLogic')
            self.lua.globals()._PlayerResourceSettingsDomainLogic=self.h.load_class('PlayerResourceSettingsDomainLogic')
            self.lua.globals()._PlayerResourceComponent=self.h.load_class('PlayerResourceComponent', {
                'CreateWorkingCopy','RestorePayload','ApplySupportPayload','SetDisplaySettings'})
            self.lua.execute('''
              local resources=setmetatable({PayloadJson=_HttpService:JSONEncode({schemaVersion=4,dataVersion=17,
                gold=500,wallet={held=3},appliedOps={kept=true},displaySettings={schemaVersion=1,reducedMotion=false,
                extension={keep='saved'},mapLandmarks={BOSS=false,TREASURE=true,ALTAR=false}}})},
                {__index=_PlayerResourceComponent})
              local manager={LoadComplete=true}
              local owner={};owner.GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent'then return manager end
                if name=='script.PlayerResourceComponent'then return resources end
              end
              resources.Entity=owner
              local serverBridge={Entity=owner};senderUserId='settings-fixture';local commits=0;local ids={}
              _GameRequestBridgeSupportLogic={
                IsCallerBridge=function(_,candidate,user)return candidate==serverBridge and user==senderUserId end,
                IsRequestEnvelope=function(_,values)return type(values[1])=='boolean' and type(values[2])=='string' end,
                RunRequest=function(_,candidate,user,operation,fn)
                  assert(candidate==serverBridge and user==senderUserId and operation=='RequestSetDisplaySettings');return fn()end,
                DispatchTrackedMutation=function(_,candidate,operation,user,id,fn)
                  assert(candidate==serverBridge and operation=='SetDisplaySettings' and user==senderUserId)
                  table.insert(ids,id);local result=fn();assert(result.ok);return result end}
              _PersistenceUnitOfWorkLogic={
                Begin=function(_,target,participants)
                  assert(target==owner and participants[1].target==resources and participants[1].domainKey=='Resources')
                  return {ok=true}end,
                Commit=function(_,unit,options)
                  assert(options.reason=='DISPLAY_SETTINGS' and options.forceSave==false);commits=commits+1;return {ok=true}end}
              _GameRequestBridgeDisplayLogic:RequestSetDisplaySettings(serverBridge,true,'legacy-settings')
              local legacy=resources:CreateWorkingCopy()
              assert(not legacy.displaySettings.mapLandmarks.BOSS and legacy.displaySettings.mapLandmarks.TREASURE)
              assert(not legacy.displaySettings.mapLandmarks.ALTAR and commits==1)
              local original=resources.PayloadJson
              _GameRequestBridgeDisplayLogic:RequestSetDisplaySettings(serverBridge,true,'legacy-settings')
              assert(resources.PayloadJson==original and commits==1)
              local sent=sentDisplay
              _GameRequestBridgeDisplayLogic:RequestSetDisplaySettings(serverBridge,sent.reduced,sent.id,sent.boss,sent.treasure,sent.altar)
              local result=resources:CreateWorkingCopy()
              assert(not result.displaySettings.mapLandmarks.BOSS and result.displaySettings.mapLandmarks.TREASURE
                and result.displaySettings.mapLandmarks.ALTAR and result.displaySettings.reducedMotion)
              assert(result.gold==500 and result.wallet.held==3 and result.appliedOps.kept
                and result.displaySettings.extension.keep=='saved' and commits==2 and ids[3]==sent.id)
            ''')
        finally:
            self.lua.globals()._GameRequestBridgeSupportLogic=saved_support
            self.lua.globals()._PersistenceUnitOfWorkLogic=saved_uow
            self.lua.globals()._GameRequestBridgeDisplayLogic=saved_bridge

    def test_equipment_timer_failure_batches_normally_and_silence_recovers_without_hover(self):
        self.lua.execute('''
          specs:Prefetch('sword');specs:Prefetch('sword');specs:OnUpdate(.05)
          assert(#calls==1);local old=calls[1].id
          waiters:Advance(10);assert(next(specs.RequestBatches)==nil and specs.PendingIds.sword==nil)
          waiters:Advance(2);specs:OnUpdate(.05);assert(#calls==2)
          specs:OnEquipmentSpecsResult({Topic='REQUEST_RESULT',Action='GetEquipmentSpecs',PayloadJson={clientActionId=old,ok=true,payloadJson={specs={sword={slot='WEAPON',bonuses={}}}}}})
          assert(specs:Get('sword')==nil,'retired response overwrote newer request')
          waiters:Advance(10);waiters:Advance(100);specs:OnUpdate(100);specs:Prefetch('sword')
          assert(#calls==2 and specs.FailureCounts.sword==2 and next(specs.RequestBatches)==nil)
        ''')

    def test_equipment_success_stays_cached_and_off_or_leave_cannot_start_retry(self):
        self.lua.execute('''
          specs:Prefetch('armor');specs:OnUpdate(.05);local id=calls[1].id
          specs:OnEquipmentSpecsResult({Topic='REQUEST_RESULT',Action='GetEquipmentSpecs',PayloadJson={clientActionId=id,ok=true,payloadJson={specs={armor={slot='ARMOR',bonuses={hp=1}}}}}})
          waiters:Advance(100);specs:Prefetch('armor');specs:OnUpdate(100)
          assert(#calls==1 and specs:Get('armor').slot=='ARMOR')
          specs:Prefetch('sword');specs:OnUpdate(.05);enabled=false
          waiters:Advance(2);assert(specs.WaitOwners[calls[2].id].nonblocking)
          waiters:Advance(8);waiters:Advance(100)
          assert(#calls==2 and specs.PendingIds.sword==nil)
          enabled=true;specs:Prefetch('bow');specs:OnUpdate(.05);waiters:Advance(10)
          specs:OnEndPlay();waiters:Advance(100);specs:OnUpdate(100)
          assert(#calls==3 and next(specs.RequestBatches)==nil)
        ''')

    def test_equipment_malformed_response_ends_observation_without_retrying_data_error(self):
        self.lua.execute('''
          specs:Prefetch('sword');specs:OnUpdate(.05)
          specs:OnEquipmentSpecsResult({Topic='REQUEST_RESULT',Action='GetEquipmentSpecs',PayloadJson={clientActionId=calls[1].id,ok=true,payloadJson={specs='invalid'}}})
          waiters:Advance(100);specs:OnUpdate(100)
          assert(#calls==1 and next(specs.RequestBatches)==nil and specs:Get('sword')==nil)
        ''')

    def test_badge_summary_coalesces_and_bounds_silent_recovery_preserving_counts(self):
        self.lua.execute('''
          badges:RequestRefresh('LOAD');badges:RequestRefresh('NAVIGATION');assert(#calls==1)
          for i=1,3 do waiters:Advance(10);waiters:Advance(2) end
          waiters:Advance(100)
          assert(#calls==3 and badges.LatestSummaryRequestId=='')
          assert(badges.SourceCounts.MAIL_UNCLAIMED.SERVER_SUMMARY==7)
        ''')

    def test_badge_response_retains_newer_push_and_teardown_releases_recovery(self):
        self.lua.execute('''
          badges:RequestRefresh('LOAD');local id=calls[1].id
          badges:ApplyMailCount(9,12)
          badges:OnBadgeRequestResult({Topic='REQUEST_RESULT',Action='NotificationBadgeSummary',PayloadJson={clientActionId=id,ok=true,payloadJson={mailRevision=4,MAIL_UNCLAIMED=0,marketRevision=3,MARKET_ACTIVITY=0}}})
          waiters:Advance(100);assert(#calls==1 and badges.SourceCounts.MAIL_UNCLAIMED.SERVER_SUMMARY==12)
          badges:RequestRefresh('NEW_VISIT');waiters:Advance(10);badges:OnEndPlay();waiters:Advance(100)
          assert(#calls==2 and badges.LatestSummaryRequestId=='')
        ''')

    def test_power_feedback_accepts_real_prefix_but_drops_silent_cosmetic_capture(self):
        self.lua.execute('''
          local id=power:CaptureMutation({},'TEST','','test-');power:RequestFreshSnapshot(id)
          power:OnRequestResult({Topic='REQUEST_RESULT',Action='Load',PayloadJson={clientActionId=calls[1].id,ok=true,payloadJson={}}})
          assert(presented==1,'actual generated 15-character prefix failed to correlate')
          local nextId=power:CaptureMutation({},'TEST','','test-');power:OnUpdate(10)
          assert(power.Pending==nil and #calls==1)
          power:OnRequestResult({Topic='REQUEST_RESULT',Action='SetSkill',PayloadJson={clientActionId=nextId,ok=true}})
          assert(#calls==1 and presented==1)
        ''')

    def test_power_fresh_load_timeout_never_replays_economic_action_or_late_toast(self):
        self.lua.execute('''
          local id=power:CaptureMutation({},'TEST','','test-');power:RequestFreshSnapshot(id)
          enabled=false;waiters:Advance(10);assert(power.Pending==nil and #calls==1)
          power:OnRequestResult({Topic='REQUEST_RESULT',Action='Load',PayloadJson={clientActionId=calls[1].id,ok=true,payloadJson={}}})
          assert(presented==0 and #calls==1)
        ''')

    def test_settings_debounce_keeps_latest_and_normal_response_adds_no_reads(self):
        self.lua.execute('''
          for _,settings in ipairs({audio,display})do
            settings:ScheduleSave();settings:ScheduleSave();settings:OnUpdate(.35)
            settings:CompleteSettingsSave(settings.PendingSaveRequestId)
          end
          waiters:Advance(100)
          assert(#calls==2 and calls[1].master==.5 and calls[2].reduced==true and toasts==0)
          assert(audio.SaveState=='SAVED' and display.SaveState=='SAVED')
        ''')

    def test_settings_silence_has_two_metadata_queries_and_no_write_replay(self):
        self.lua.execute('''
          audio:ScheduleSave();audio:OnUpdate(.35);local original=audio.PendingSaveRequestId
          waiters:Advance(2);assert(toasts==1 and audio.SaveState=='UNCONFIRMED')
          waiters:Advance(8);waiters:Advance(2);waiters:Advance(10);waiters:Advance(2);waiters:Advance(100)
          assert(#calls==3 and calls[2].operation=='ObservedResult' and calls[3].original==original)
          assert(audio.PendingSaveRequestId==original and audio.PendingMasterVolume==.5)
          audio:OnEndPlay();waiters:Advance(100);assert(#calls==3)
        ''')

    def test_settings_unknown_proof_waits_for_exact_push_without_changing_local_value(self):
        self.lua.execute('''
          display:ScheduleSave();display:OnUpdate(.35);local original=display.PendingSaveRequestId
          waiters:Advance(10);waiters:Advance(2)
          local event={Operation='SetDisplaySettings',RequestId=original,QueryId=calls[2].id,Known=false,Ok=false}
          display:OnSettingsObserved(event);waiters:Advance(100)
          assert(#calls==2 and display.PendingSaveRequestId==original)
          event.Known=true;event.Ok=true;display:OnSettingsObserved(event)
          assert(display.PendingSaveRequestId=='' and display.PendingReducedMotion==true and display.SaveState=='SAVED')
        ''')

    def test_settings_unknown_write_reply_never_retries_mutation_and_late_old_proof_cannot_finish_new_edit(self):
        self.lua.execute('''
          audio:ScheduleSave();audio:OnUpdate(.35);local original=audio.PendingSaveRequestId
          audio:OnAudioSettingsEvent({Topic='REQUEST_RESULT',Action='SetAudioSettings',PayloadJson={clientActionId=original,ok=false,code='SAVE_FAILED'}})
          assert(audio.PendingSaveRequestId==original and audio.SaveRetryCount==0)
          audio.PendingMasterVolume=.8;audio:ScheduleSave();audio:OnUpdate(.35);local latest=audio.PendingSaveRequestId
          audio:OnSettingsWriteConfirmed({RequestId=original,RequestOperation='RequestSetAudioSettings',StorageOperation='AUDIO_SETTINGS'})
          assert(audio.PendingSaveRequestId==latest and audio.PendingMasterVolume==.8 and #calls==2)
          audio:OnSettingsWriteConfirmed({RequestId=latest,RequestOperation='RequestSetAudioSettings',StorageOperation='AUDIO_SETTINGS'})
          waiters:Advance(100);assert(audio.SaveState=='SAVED' and #calls==2)
        ''')

    def test_settings_only_explicit_pre_admission_failure_has_bounded_retry(self):
        self.lua.execute('''
          display:ScheduleSave();display:OnUpdate(.35)
          for i=1,3 do
            local event={Topic='REQUEST_RESULT',Action='SetDisplaySettings',PayloadJson={clientActionId=display.PendingSaveRequestId,ok=false,code='RATE_LIMITED'}}
            display:OnDisplaySettingsEvent(event);display:OnDisplaySettingsEvent(event);display:OnUpdate(.35)
          end
          assert(#calls==3 and display.SaveRetryCount==2 and display.PendingSaveRequestId=='')
          waiters:Advance(100);assert(#calls==3)
        ''')

    def test_settings_stale_native_timer_and_off_never_replay_or_outlive_session(self):
        self.lua.execute('''
          local callbacks={};_TimerService.SetTimerOnce=function(_,fn)table.insert(callbacks,fn);return #callbacks end
          audio:ScheduleSave();local old=callbacks[1];audio:OnEndPlay();audio.SettingsLoaded=true
          audio:ScheduleSave();old();assert(#calls==0)
          audio:OnUpdate(.35);callbacks[2]();assert(#calls==1)
          enabled=false;waiters:Advance(100);assert(#calls==1 and audio.SaveState=='UNCONFIRMED')
          audio:OnEndPlay();waiters:Advance(100);assert(#calls==1)
        ''')

    def test_equipment_payload_decode_exception_clears_exact_pending_without_hover_retry(self):
        self.lua.execute('''
          specs:Prefetch('sword');specs:OnUpdate(.05);local id=calls[1].id
          _UIPresentationEventBusLogic.DecodeObject=function()error('SPEC_DECODE_EXCEPTION')end
          local ok=pcall(function()
            specs:OnEquipmentSpecsResult({Topic='REQUEST_RESULT',Action='GetEquipmentSpecs',
              PayloadJson={clientActionId=id,ok=true,payloadJson={}}})
          end)
          assert(ok,'projection decode exception escaped')
          waiters:Advance(100);specs:OnUpdate(100)
          assert(specs.PendingIds.sword==nil and next(specs.RequestBatches)==nil)
          assert(specs:Get('sword')==nil and #calls==1 and specs.FailureCounts.sword==1)
          assert(next(waiters.PendingReads)==nil,'data error must not trigger an automatic retry')
          specs:Prefetch('armor');specs:OnUpdate(.05)
          _UIPresentationEventBusLogic.DecodeObject=function()return 27 end
          specs:OnEquipmentSpecsResult({Topic='REQUEST_RESULT',Action='GetEquipmentSpecs',
            PayloadJson={clientActionId=calls[2].id,ok=true,payloadJson={}}})
          waiters:Advance(100);specs:OnUpdate(100)
          assert(specs.PendingIds.armor==nil and specs:Get('armor')==nil and #calls==2)
          assert(next(waiters.PendingReads)==nil)
        ''')

    def test_badge_off_deadlines_and_consumer_exception_preserve_last_known_counts(self):
        self.lua.execute('''
          enabled=false
          badges:RequestRefresh('LOAD');local first=calls[1].id
          waiters:Advance(2);assert(badges.SummaryWaitOwner.nonblocking)
          waiters:Advance(8);waiters:Advance(100)
          assert(badges.LatestSummaryRequestId=='' and #calls==1)
          badges:OnBadgeRequestResult({Topic='REQUEST_RESULT',Action='NotificationBadgeSummary',
            PayloadJson={clientActionId=first,ok=true,payloadJson={mailRevision=99,MAIL_UNCLAIMED=0}}})
          assert(badges.SourceCounts.MAIL_UNCLAIMED.SERVER_SUMMARY==7)
          badges:RequestRefresh('REAL_NAVIGATION');local id=calls[2].id
          -- Execute actual SetSourceCount -> CountFor -> RenderAll; only native Enable assignment fails.
          badges.ParentBindings={SAMPLE={root=setmetatable({},{__newindex=function()error('BADGE_RENDER_EXCEPTION')end})}}
          local ok=pcall(function()
            badges:OnBadgeRequestResult({Topic='REQUEST_RESULT',Action='NotificationBadgeSummary',
              PayloadJson={clientActionId=id,ok=true,payloadJson={SAMPLE=1}}})
          end)
          assert(ok,'badge consumer exception escaped')
          waiters:Advance(100)
          assert(badges.LatestSummaryRequestId=='' and #calls==2)
          assert(badges.SourceCounts.MAIL_UNCLAIMED.SERVER_SUMMARY==7)
          badges:OnEndPlay();assert(next(waiters.PendingReads)==nil)
        ''')

    def test_actual_power_consumer_exception_consumes_only_original_cosmetic_capture(self):
        self.lua.globals()._PowerChangeFeedbackLogic.PresentDelta = self.actual_power_presenter
        self.lua.execute('''
          enabled=false
          _PowerChangeFeedbackSupportLogic.CollectReasonKeys=function()return {'test'}end
          _ToastPresenterLogic.ShowLocalized=function()error('POWER_TOAST_EXCEPTION')end
          local id=power:CaptureMutation({},'TEST','','test-');power:RequestFreshSnapshot(id)
          waiters:Advance(2);assert(power._T.waitOwner.nonblocking)
          local ok=pcall(function()
            power:OnRequestResult({Topic='REQUEST_RESULT',Action='Load',
              PayloadJson={clientActionId=calls[1].id,ok=true,payloadJson={}}})
          end)
          assert(ok,'actual power toast exception escaped')
          assert(power.Pending==nil and #calls==1)
          waiters:Advance(100);assert(#calls==1 and next(waiters.PendingReads)==nil)
          power:OnEndPlay();assert(power._T.waitOwner==nil)
        ''')

    def test_audio_and_display_off_keep_two_second_feedback_and_exact_late_proof(self):
        self.lua.execute('''
          enabled=false
          _ToastPresenterLogic.ShowLocalized=function()error('SETTINGS_TOAST_EXCEPTION')end
          for _,settings in ipairs({audio,display})do settings:ScheduleSave();settings:OnUpdate(.35)end
          local audioId,displayId=audio.PendingSaveRequestId,display.PendingSaveRequestId
          waiters:Advance(2)
          assert(audio.SaveState=='UNCONFIRMED' and display.SaveState=='UNCONFIRMED')
          waiters:Advance(8);waiters:Advance(100)
          assert(#calls==2 and next(waiters.PendingReads)==nil)
          assert(audio.PendingSaveRequestId==audioId and display.PendingSaveRequestId==displayId)
          assert(waiters.Entries[audioId]==nil and waiters.Entries[displayId]==nil)
          audio:OnSettingsWriteConfirmed({RequestId=audioId,RequestOperation='RequestSetAudioSettings',StorageOperation='AUDIO_SETTINGS'})
          display:OnSettingsWriteConfirmed({RequestId=displayId,RequestOperation='RequestSetDisplaySettings',StorageOperation='DISPLAY_SETTINGS'})
          assert(audio.SaveState=='SAVED' and display.SaveState=='SAVED')
          assert(audio.PendingMasterVolume==.5 and display.PendingReducedMotion==true and #calls==2)
          audio:OnEndPlay();display:OnEndPlay()
          assert(audio._T.waitOwner==nil and display._T.waitOwner==nil)
        ''')

    def test_settings_native_callback_transport_exception_keeps_original_intent_without_replay(self):
        self.lua.execute('''
          enabled=false
          local callbacks={}
          _TimerService.SetTimerOnce=function(_,fn)table.insert(callbacks,fn);return #callbacks end
          _TimerService.ClearTimer=function()error('CLEAR_TIMER_EXCEPTION')end
          _GameRequestBridgeAudioLogic.RequestSetAudioSettings=function(_,owner,m,b,s,id)
            table.insert(calls,{operation='SetAudioSettings',id=id});error('SEND_EXCEPTION')
          end
          _GameRequestBridgeDisplayLogic.RequestSetDisplaySettings=function(_,owner,reduced,id)
            table.insert(calls,{operation='SetDisplaySettings',id=id});error('SEND_EXCEPTION')
          end
          for _,settings in ipairs({audio,display})do
            settings:ScheduleSave();local callback=callbacks[#callbacks]
            assert(pcall(callback),'settings native callback escaped after recording original request')
            local id=settings.PendingSaveRequestId;assert(id~='')
            callback();settings:OnUpdate(1)
            waiters:Advance(2);assert(settings.SaveState=='UNCONFIRMED')
            waiters:Advance(8);assert(settings.PendingSaveRequestId==id)
            settings:OnEndPlay();callback()
          end
          waiters:Advance(100)
          assert(#calls==2 and next(waiters.PendingReads)==nil)
        ''')


if __name__ == '__main__':
    unittest.main()
