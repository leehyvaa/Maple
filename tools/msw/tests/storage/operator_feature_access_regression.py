"""Operator-only workspace, independent text console and dormant announcements.

Runs authored authorization, command, client-access, scheduler and banner methods.
Roster/storage, transport, widgets, clock and publication are explicit local ports.
No real user assets, announcements or DataStorage are changed.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class OperatorFeatureAccessTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ("OperatorAuthorizationLogic", "OperatorCommandLogic", "OperatorCatalogLogic",
                     "FeatureClientLogic", "OperationalFlagLogic", "GMMessageScheduleLogic", "GMMessageBannerUILogic"):
            self.h.load_class(name)
        self.lua = self.h.lua
        base = ROOT / "RootDesk/MyDesk/Data/Catalogs"
        for name in ("OperationalFlagData", "CommandDefinitionData", "GMMessageData"):
            with (base / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
                self.lua.globals()[name] = self.lua.table_from(list(csv.DictReader(stream)), recursive=True)
        self.lua.execute('''
            table.clear=table.clear or function(target)for key in pairs(target)do target[key]=nil end end
            published=true; maker=false; notices={}; audits={}; denied={}; entries={}; flags={}; now=1000
            for _, row in ipairs(OperationalFlagData) do flags[row.flagId]=row.defaultValue=='true' end
            Environment.IsPublishedPlay=function()return published end
            Environment.IsMakerPlay=function()return maker end
            _OperationalFlagLogic.IsFeatureEnabled=function(_,id)return flags[id]==true end
            _DataService={GetTable=function(_,name)
                assert(name=='CommandDefinitionData')
                return {GetRowCount=function()return #CommandDefinitionData end,
                    GetCell=function(_,index,key)return CommandDefinitionData[index][key] end}
            end}
            players={operator={PlayerComponent={ProfileCode='operator-profile'}},
                ordinary={PlayerComponent={ProfileCode='ordinary-profile'}},
                creator={PlayerComponent={ProfileCode=_OperatorAuthorizationLogic.BootstrapOwnerProfileCode}}}
            _UserService={GetUserEntityByUserId=function(_,id)return players[id] end}
            entries['operator-profile']={enabled=true,roles={OPERATIONS=true}}
            _OperatorRosterStorageLogic={EnsureBootstrap=function(_,profile)
                entries[profile]=entries[profile] or {enabled=true,roles={SECURITY_ADMIN=true}}
                return {ok=true}
            end,Load=function(_,user,profile)
                local entry=entries[profile]
                return entry and entry.enabled==true and entry or nil
            end}
            _OperatorAuditStorageLogic={Record=function(_,user,action)
                table.insert(audits,action); return {ok=true,recordId='audit'}
            end}
            _GMMessagePublishLogic={PublishToAll=function(_,id,message,seconds)
                table.insert(notices,{id=id,message=message,seconds=seconds})
            end}
            _UtcSchedulePolicyLogic.NowUtcMs=function()return now end
            command=_OperatorCommandLogic; command:OnBeginPlay()
            command.GetAdminSnapshot=function()return {authorized=true} end
            scheduler=_GMMessageScheduleLogic
            messages={}
            for _,row in ipairs(GMMessageData) do messages[row.messageId]={
                messageId=row.messageId,message=row.message,enabled=row.enabled=='true',
                startUtcMs=tonumber(row.startUtcMs),endUtcMs=tonumber(row.endUtcMs),priority=tonumber(row.priority),
                intervalSeconds=tonumber(row.intervalSeconds),showSeconds=tonumber(row.showSeconds)} end
            _LiveOpsRuntimeCatalogSupportLogic={EnsureLoaded=function()return true end,Revision=1,Messages=messages}
            function notice(user)return command:ExecuteStructured(user,{actionId='notice',fields={message='Operator notice'}})end
        ''')

    def test_workspace_on_console_off_is_operator_only(self):
        self.lua.execute('''
            assert(flags.OPERATOR_ADMIN_ENABLED and flags.OPERATOR_CONSOLE_ENABLED)
            assert(command:CanOpenAdmin('operator'))
            assert(not command:CanOpenAdmin('ordinary'))
            assert(not command:CanOpenConsole('operator'))
            assert(command:GetAuthorizedCandidates('operator','').ok)
            assert(command:GetAuthorizedCandidates('ordinary','').code=='FORBIDDEN')
            assert(command:GetAuthorizedCandidateRows('operator','').code=='CONSOLE_MAKER_ONLY')
        ''')

    def test_typed_operator_action_works_with_console_off(self):
        self.lua.execute("flags.OPERATOR_CONSOLE_ENABLED=false; assert(notice('operator').ok); assert(#notices==1 and #audits==2)")

    def test_direct_console_stays_blocked_with_workspace_on(self):
        self.lua.execute('''
            assert(command:ExecuteForUser('operator','notice "console notice"').code=='CONSOLE_MAKER_ONLY')
            assert(#notices==0)
            maker=true; published=false; flags.OPERATOR_CONSOLE_ENABLED=false
            assert(command:ExecuteForUser('operator','notice "console notice"').code=='FEATURE_DISABLED')
            flags.OPERATOR_CONSOLE_ENABLED=true
            assert(command:CanOpenConsole('operator'))
            assert(command:ExecuteForUser('operator','notice "console notice"').ok)
            assert(#notices==1)
        ''')

    def test_ordinary_account_cannot_forge_typed_request(self):
        self.lua.execute("assert(notice('ordinary').code=='FORBIDDEN'); assert(#notices==0)")

    def test_maker_also_requires_operator_account(self):
        self.lua.execute('''
            published=false; maker=true
            assert(not command:CanOpenAdmin('ordinary'))
            assert(notice('ordinary').code=='FORBIDDEN')
            assert(command:CanOpenAdmin('creator'))
            assert(command:CanOpenConsole('creator'))
        ''')

    def test_revoked_creator_does_not_get_permanent_fallback(self):
        self.lua.execute('''
            entries[_OperatorAuthorizationLogic.BootstrapOwnerProfileCode]={enabled=false,roles={SECURITY_ADMIN=true}}
            for _,value in ipairs({false,true}) do
                published=value; maker=not value; assert(not command:CanOpenAdmin('creator'))
            end
        ''')

    def test_permission_and_workspace_shutdown_still_block_mutation(self):
        self.lua.execute('''
            entries['operator-profile'].roles={READ=true}
            assert(command:CanOpenAdmin('operator'))
            assert(notice('operator').code=='CAPABILITY_FORBIDDEN')
            entries['operator-profile'].roles={OPERATIONS=true}; flags.OPERATOR_ADMIN_ENABLED=false
            assert(notice('operator').code=='FEATURE_DISABLED'); assert(#notices==0)
        ''')

    def test_client_operator_access_is_separate_from_public_flags(self):
        self.lua.execute('''
            local client=_FeatureClientLogic
            client:ApplySnapshot({OPERATOR_ADMIN_ENABLED=true,OPERATOR_CONSOLE_ENABLED=true},false,false)
            assert(not client:IsEnabled('OPERATOR_ADMIN_ENABLED') and not client:IsEnabled('OPERATOR_CONSOLE_ENABLED'))
            client:ApplySnapshot({},true,false)
            assert(client:IsEnabled('OPERATOR_ADMIN_ENABLED') and not client:IsEnabled('OPERATOR_CONSOLE_ENABLED'))
            client:ApplySnapshot({},false,false)
            assert(not client:IsEnabled('OPERATOR_ADMIN_ENABLED'))
            client:ApplySnapshot({},true,true); client:OnEndPlay()
            assert(not client:IsEnabled('OPERATOR_ADMIN_ENABLED') and not client:IsEnabled('OPERATOR_CONSOLE_ENABLED'))
            client:ApplySnapshot({},true,true)
            assert(not client:IsEnabled('OPERATOR_CONSOLE_ENABLED'))
            maker=true; published=false
            assert(client:IsEnabled('OPERATOR_CONSOLE_ENABLED'))
        ''')

    def test_effective_console_flag_rejects_live_override_and_non_maker_play(self):
        self.h.load_class('OperationalFlagLogic')
        source = next((ROOT / 'RootDesk/MyDesk').rglob('OperationalFlagLogic.mlua')).read_text(encoding='utf-8')
        from mlua_test_harness import method_bodies
        name, _, body = next(row for row in method_bodies(source) if row[0] == 'IsFeatureEnabled')
        self.lua.globals().nativeFlagCheck = self.lua.eval('function(self,flagId)\n' + body + '\nend')
        self.lua.execute('''
            local f=_OperationalFlagLogic
            DateTime.UtcNow.Elapsed=1800000000000
            f.Values={OPERATOR_CONSOLE_ENABLED=true}; f.LastVerifiedAt=DateTime.UtcNow.Elapsed
            _LiveOpsCatalogLogic={EnsureLoaded=function()return true end,
                Flags={OPERATOR_CONSOLE_ENABLED={enabled=true}}}
            assert(not nativeFlagCheck(f,'OPERATOR_CONSOLE_ENABLED'))
            published=false; maker=false
            assert(not nativeFlagCheck(f,'OPERATOR_CONSOLE_ENABLED'))
            maker=true
            assert(nativeFlagCheck(f,'OPERATOR_CONSOLE_ENABLED'))
        ''')

    def test_server_feature_response_contains_only_this_accounts_access(self):
        self.h.load_class('GameRequestBridgeLiveOpsLogic', {'GetPriority2Features', 'EncodeObject'})
        self.lua.execute('''
            _OperationalFlagBridgeValidatorLogic={BuildClientSnapshot=function()return {GENERAL_MAIL_ENABLED=true}end}
            _GameRequestBridgeSupportLogic.DispatchRead=function(_,bridge,kind,user,id,invoke)
                wire=_HttpService:JSONDecode(invoke().payloadJson)
            end
            _GameRequestBridgeLiveOpsLogic:GetPriority2Features({},'ordinary','ordinary-id')
            assert(wire.adminAuthorized==false and wire.consoleAuthorized==false)
            assert(wire.flags.OPERATOR_ADMIN_ENABLED==nil and wire.flags.OPERATOR_CONSOLE_ENABLED==nil)
            _GameRequestBridgeLiveOpsLogic:GetPriority2Features({},'operator','operator-id')
            assert(wire.adminAuthorized==true and wire.consoleAuthorized==false)
        ''')

    def test_default_banner_is_dormant_until_operator_registers_due_notice(self):
        self.lua.execute('''
            assert(flags.GM_MESSAGE_ENABLED and not messages.WELCOME.enabled)
            scheduler:RebuildSchedule(); scheduler:OnUpdate(1)
            assert(#notices==0 and next(scheduler.NextAtById)==nil)
            messages.registered={messageId='registered',message='Scheduled',enabled=true,startUtcMs=2000,
                endUtcMs=5000,priority=10,intervalSeconds=60,showSeconds=8}
            scheduler:RebuildSchedule(); scheduler:OnUpdate(1); assert(#notices==0)
            now=2000; scheduler:OnUpdate(1)
            assert(#notices==1 and notices[1].id=='registered' and notices[1].seconds==8)
            now=5000; scheduler:OnUpdate(1); assert(#notices==1)
        ''')

    def prepare_console(self):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
        from operator_player_read_contract_regression import bind_handlers
        self.h.load_class('OperatorCommandConsoleUILogic')
        bind_handlers(self.h, 'OperatorCommandConsoleUILogic')
        self.lua.execute('''
            maker=true; published=false
            _FeatureClientLogic:ApplySnapshot({},true,true)
            console=_OperatorCommandConsoleUILogic
            console.ScreenRoot={Enable=false}; console.ResultText={Text=''}; console.ReportOutput={Text=''}
            console.CandidateRecyclerEntity={RecycleScrollView={SetTotalCount=function(_,count) candidateCount=count end}}
            console.GetBridge=function()return {}end
            workspaceQueries=0; consoleQueries=0; closed=0
            _GameRequestBridgeFeatureLogic={
                RequestGetOperatorCommands=function()workspaceQueries=workspaceQueries+1 end,
                RequestGetOperatorCandidates=function(_,bridge,prefix,id)consoleQueries=consoleQueries+1; requestedId=id end}
            _UIScreenStateLogic={Navigate=function(_,action)assert(action=='CLOSE_OVERLAY'); closed=closed+1 end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)return _HttpService:JSONDecode(raw)end,
                DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end}
            function console_reply(id,ok)
                console:OnRequestResult({Topic='REQUEST_RESULT',Action='GetOperatorCandidates',PayloadJson=_HttpService:JSONEncode({
                    clientActionId=id,ok=ok,code=ok and 'OK' or 'FEATURE_DISABLED',payloadJson='{"candidates":[]}'})})
            end
        ''')

    def test_console_entry_rechecks_console_switch_and_correlates_authorization(self):
        self.prepare_console()
        self.lua.execute('''
            console.Candidates={{keyword='stale'}}; console.CandidateRequestId='old-candidate'
            console:OpenAuthorizedConsole(true,{})
            assert(workspaceQueries==0 and consoleQueries==1, 'console entry used the workspace authorization endpoint')
            assert(#console.Candidates==0 and candidateCount==0 and console.CandidateRequestId=='')
            local id=console.AuthorizationRequestId
            console:RequestCandidates('notice'); console:Execute()
            assert(consoleQueries==1 and console.AuthorizationRequestId==id, 'input bypassed pending console authorization')
            console_reply('old-candidate',true)
            assert(console.AuthorizationRequestId==id and closed==0)
            console_reply(id,false)
            assert(console.AuthorizationRequestId=='' and closed==1)
            console:ResetSession(); console:OpenAuthorizedConsole(true,{})
            console_reply(console.AuthorizationRequestId,true)
            assert(console.AuthorizationRequestId=='' and console.ScreenRoot.Enable and candidateCount==0)
        ''')

    def test_console_entry_rejects_live_or_unauthorized_client(self):
        self.prepare_console()
        self.lua.execute('''
            maker=false; published=true
            console:OpenAuthorizedConsole(true,{})
            assert(not console.ScreenRoot.Enable and consoleQueries==0 and workspaceQueries==0)
            maker=true; published=false; _FeatureClientLogic:ApplySnapshot({},true,false)
            console:OpenAuthorizedConsole(true,{})
            assert(not console.ScreenRoot.Enable and consoleQueries==0 and workspaceQueries==0)
        ''')

    def test_banner_hides_after_notice_duration(self):
        self.lua.execute('''
            local banner=_GMMessageBannerUILogic
            banner.BannerRoot={Enable=false}; banner.MessageText={Text=''}
            local hide
            _TimerService={SetTimerOnce=function(_,callback,duration)
                assert(duration==8); hide=callback; return 1
            end,ClearTimer=function()end}
            assert(not banner.BannerRoot.Enable)
            banner:Show('registered','Scheduled',8); assert(banner.BannerRoot.Enable)
            hide(); assert(not banner.BannerRoot.Enable and banner.HideTimerId==0)
        ''')


if __name__ == '__main__':
    unittest.main()
