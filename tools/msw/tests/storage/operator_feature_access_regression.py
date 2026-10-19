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
        for name in ("OperationalFlagData", "CommandDefinitionData", "GMMessageData", "LiveOpsEventData"):
            with (base / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
                self.lua.globals()[name] = self.lua.table_from(list(csv.DictReader(stream)), recursive=True)
        self.lua.execute('''
            table.clear=table.clear or function(target)for key in pairs(target)do target[key]=nil end end
            published=true; maker=false; notices={}; audits={}; denied={}; entries={}; flags={}; now=1000
            for _, row in ipairs(OperationalFlagData) do flags[row.flagId]=row.defaultValue=='true' end
            Environment.IsPublishedPlay=function()return published end
            Environment.IsMakerPlay=function()return maker end
            _OperationalFlagLogic.IsFeatureEnabled=function(_,id)return flags[id]==true end
            flagVerified=true; rosterUnavailable=false; rosterReads=0
            _OperationalFlagLogic.IsSnapshotVerified=function()return flagVerified end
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
            end,Resolve=function(_,user,profile)
                rosterReads=rosterReads+1
                if rosterUnavailable then return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'} end
                local entry=entries[profile]
                if not entry or entry.enabled~=true then return {ok=false,code='FORBIDDEN'} end
                return {ok=true,code='OK',entry=entry}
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

    def test_bootstrap_read_is_reused_only_within_one_authorization(self):
        self.lua.globals()['_OperatorRosterStorageLogic'] = self.h.load_class('OperatorRosterStorageLogic', only={'ResolveDocument','IsActiveEntry'})
        self.lua.execute('''
            local reads=0
            local profile=_OperatorAuthorizationLogic.BootstrapOwnerProfileCode
            local doc={ok=true,missing=false,data={entries={}}}
            doc.data.entries[profile]={enabled=true,roles={SECURITY_ADMIN=true}}
            _OperatorRosterStorageLogic.EnsureBootstrap=function()
                reads=reads+1; return {ok=true,document=doc}
            end
            _OperatorRosterStorageLogic.Resolve=function()error('duplicate native roster read')end
            assert(_OperatorAuthorizationLogic:ResolveCapability('creator','ACCOUNT_RESET').ok)
            assert(reads==1)
            doc.data.entries[profile].enabled=false
            assert(_OperatorAuthorizationLogic:ResolveCapability('creator','ACCOUNT_RESET').code=='FORBIDDEN')
            assert(reads==2,'the next request must read fresh authority')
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

    def test_access_snapshot_uses_current_flags_after_roster_wait(self):
        self.lua.execute('''
            maker=true; published=false
            local resolve=_OperatorRosterStorageLogic.Resolve
            _OperatorRosterStorageLogic.Resolve=function(service,user,profile)
                local result=resolve(service,user,profile)
                flags.OPERATOR_ADMIN_ENABLED=false; flags.OPERATOR_CONSOLE_ENABLED=false
                return result
            end
            local access=command:GetAccessSnapshot('operator')
            assert(access.verified and not access.adminAuthorized and not access.consoleAuthorized,
                'pre-read feature flags were published after both features were disabled')
            flags.OPERATOR_ADMIN_ENABLED=true; flags.OPERATOR_CONSOLE_ENABLED=true
            _OperatorRosterStorageLogic.Resolve=function(service,user,profile)
                local result=resolve(service,user,profile)
                flagVerified=false
                return result
            end
            access=command:GetAccessSnapshot('operator')
            assert(not access.verified and access.adminAuthorized~=true and access.consoleAuthorized~=true)
        ''')

    def test_single_menu_access_skips_unneeded_authorization_reads(self):
        self.lua.execute('''
            rosterReads=0
            assert(not command:CanOpenConsole('operator') and rosterReads==0,
                'published console denial must not read the roster for the separate admin menu')
            maker=true; published=false
            flags.OPERATOR_ADMIN_ENABLED=false; flags.OPERATOR_CONSOLE_ENABLED=true
            assert(not command:CanOpenAdmin('operator') and rosterReads==0)
            assert(command:CanOpenConsole('operator') and rosterReads==1)
            flags.OPERATOR_ADMIN_ENABLED=true
            local access=command:GetAccessSnapshot('operator')
            assert(access.verified and access.adminAuthorized and access.consoleAuthorized and rosterReads==2,
                'the combined snapshot needs one authority read for both features')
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

    def test_attempt_audit_authority_downgrade_prevents_privileged_handlers(self):
        self.lua.execute('''
            local effects=0
            _OperationalFlagLogic.SetValue=function()effects=effects+1;return true end
            _GlobalMailCampaignLogic={
                Register=function()effects=effects+1;return {ok=true,code='OK'}end,
                Revoke=function()effects=effects+1;return {ok=true,code='OK'}end}
            _OperatorAuditStorageLogic.Record=function(_,user,action)
                assert(user=='operator');table.insert(audits,action)
                if action=='COMMAND_ATTEMPT' then entries['operator-profile'].roles={READ=true} end
                return {ok=true,recordId='audit'}
            end
            for _,tokens in ipairs({{'notice','notice'}, {'flag','GENERAL_MAIL_ENABLED','false'},
                {'mailglobal','template','campaign'}, {'mailrevoke','campaign'}}) do
                entries['operator-profile'].roles={OPERATIONS=true};audits={}
                local result=command:ExecuteAuthorizedTokens('operator',tokens,false)
                assert(not result.ok and result.code=='CAPABILITY_FORBIDDEN' and result.auditState=='COMMITTED')
                assert(#audits==2 and audits[1]=='COMMAND_ATTEMPT' and audits[2]=='COMMAND_RESULT')
                assert(effects==0 and #notices==0,tokens[1])
                assert(command:CanOpenAdmin('operator'),'ordinary read authority must survive the downgrade')
            end
            _OperatorAuditStorageLogic.Record=function(_,user,action)
                table.insert(audits,action);return {ok=true,recordId='audit'}
            end
            entries['operator-profile'].roles={OPERATIONS=true}
            assert(notice('operator').ok and #notices==1)
        ''')

    def test_attempt_audit_actor_departure_prevents_notice(self):
        self.lua.execute('''
            _OperatorAuditStorageLogic.Record=function(_,user,action)
                table.insert(audits,action)
                if action=='COMMAND_ATTEMPT' then players.operator=nil end
                return {ok=true,recordId='audit'}
            end
            local result=notice('operator')
            assert(not result.ok and result.code=='CAPABILITY_FORBIDDEN' and #notices==0)
            assert(#audits==2 and audits[2]=='COMMAND_RESULT')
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
            _OperationalFlagBridgeValidatorLogic={BuildClientSnapshot=function()return {GENERAL_MAIL_ENABLED=true}end,
                IsSnapshotVerified=function()return flagVerified end}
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
            _UtilLogic.ElapsedSeconds=0 -- explicit native monotonic clock for banner spacing
            assert(flags.GM_MESSAGE_ENABLED and messages.WELCOME==nil)
            scheduler:RebuildSchedule(); scheduler:OnUpdate(1)
            assert(#notices==0 and next(scheduler.NextAtById)==nil)
            messages.registered={messageId='registered',message='Scheduled',enabled=true,startUtcMs=2000,
                endUtcMs=5000,priority=10,intervalSeconds=60,showSeconds=8}
            scheduler:RebuildSchedule(); scheduler:OnUpdate(1); assert(#notices==0)
            now=2000; scheduler:OnUpdate(1)
            assert(#notices==1 and notices[1].id=='registered' and notices[1].seconds==8)
            now=5000; scheduler:OnUpdate(1); assert(#notices==1)
        ''')

    def test_retired_welcome_overrides_do_not_return_but_registered_notice_does(self):
        self.h.load_class('LiveOpsCatalogLogic', {'BuildCandidate', 'ParseBoolean'})
        self.h.load_class('LiveOpsRuntimeCatalogSupportLogic', {'UpsertAnnouncement'})
        self.lua.execute('''
            local runtime=_LiveOpsRuntimeCatalogSupportLogic
            runtime.MutateOverride=function()error('retired sample must never be written')end
            assert(runtime:UpsertAnnouncement('WELCOME',0,5000,60,8,10,'Welcome').code=='ANNOUNCEMENT_INVALID')
            runtime.MutateOverride=function(_,policy,key,id,item,remove)
                assert(id=='new-notice' and item.message=='Scheduled notice' and not remove)
                return {ok=true}
            end
            assert(runtime:UpsertAnnouncement('new-notice',0,5000,60,8,10,'Scheduled notice').ok)
            _DataService={GetTable=function(_,name)
                local rows=({LiveOpsEventData=LiveOpsEventData,OperationalFlagData=OperationalFlagData,
                    GMMessageData=GMMessageData})[name]
                assert(rows~=nil)
                return {GetRowCount=function()return #rows end,
                    GetCell=function(_,index,key)return rows[index][key]end}
            end}
            local candidate=_LiveOpsCatalogLogic:BuildCandidate(
                {ok=true,data={revision=4,items={schemaVersion=1,WELCOME_2026={enabled=true}}}},
                {ok=true,data={revision=5,items={schemaVersion=1,
                    WELCOME={message='Old welcome',enabled=true,startUtcMs=0,endUtcMs=5000,intervalSeconds=60,showSeconds=8},
                    registered={messageId='registered',message='Operator notice',enabled=true,
                        startUtcMs=0,endUtcMs=5000,intervalSeconds=60,showSeconds=8}}}})
            assert(candidate.ok,candidate.code)
            assert(candidate.messages.WELCOME==nil and candidate.events.WELCOME_2026==nil)
            assert(candidate.messages.registered.message=='Operator notice')
            -- Even malformed retired records cannot make the current catalog unavailable.
            candidate=_LiveOpsCatalogLogic:BuildCandidate(
                {ok=true,data={items={}}},{ok=true,data={items={WELCOME={}}}})
            assert(candidate.ok and next(candidate.messages)==nil and next(candidate.events)==nil)
        ''')

    def test_transient_reads_preserve_menu_but_revocation_hides_it(self):
        self.lua.execute('''
            local c=_FeatureClientLogic
            c:ApplyAccessSnapshot({verified=true,operatorAccessVerified=true,adminAuthorized=true})
            rosterUnavailable=true
            local access=command:GetAccessSnapshot('operator')
            assert(not access.verified)
            c:ApplyAccessSnapshot({verified=true,operatorAccessVerified=access.verified,adminAuthorized=access.adminAuthorized})
            assert(c.AdminAuthorized, 'transient read hid an established menu')
            assert(command:GetAuthorizedCandidates('operator','').code=='OPERATOR_AUTH_UNAVAILABLE')
            rosterUnavailable=false; entries['operator-profile'].enabled=false
            access=command:GetAccessSnapshot('operator')
            assert(access.verified and not access.adminAuthorized)
            c:ApplyAccessSnapshot({verified=true,operatorAccessVerified=true,adminAuthorized=false})
            assert(not c.AdminAuthorized)
            flagVerified=false
            assert(not command:GetAccessSnapshot('operator').verified)
            assert(command:GetAuthorizedCandidates('operator','').code=='OPERATOR_AUTH_UNAVAILABLE')
        ''')

    def test_own_roles_come_from_roster_and_catalog_reads_are_bounded(self):
        self.h.load_class('GameRequestBridgeOperatorLogic', {'EncodePayload','EncodeOwnRole','EncodeCandidates','EncodeCandidate','EncodeAdminArray'})
        self.h.load_class('GameRequestBridgeSupportLogic', {'JsonNumber','JsonString','JsonBoolean','JsonStringArray'})
        self.lua.execute('''
            entries['operator-profile'].roles={SECURITY_ADMIN=true,OPERATIONS=true}
            rosterReads=0
            local result=command:GetAuthorizedCandidates('operator','')
            assert(result.ok and result.admin.ownRole.verified)
            assert(result.admin.ownRole.roles[1]=='SECURITY_ADMIN' and result.admin.ownRole.roles[2]=='OPERATIONS')
            local wire=_HttpService:JSONDecode(_GameRequestBridgeOperatorLogic:EncodePayload(result))
            assert(wire.admin.ownRole.verified and wire.admin.ownRole.roles[1]=='SECURITY_ADMIN', 'wire encoder dropped own roles')
            assert(result.admin.ownRole.entries==nil and result.admin.ownRole.capabilities==nil)
            assert(rosterReads==2, 'command rows caused repeated roster reads')
            entries['operator-profile'].roles={READ=true}
            result=command:GetAuthorizedCandidates('operator','')
            assert(result.admin.ownRole.roles[1]=='READ' and #result.admin.ownRole.roles==1)
            assert(not _OperatorAuthorizationLogic:HasCapability('operator','SECURITY_ADMIN'))
        ''')

    def prepare_console(self):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
        from operator_ui_fixture import bind_handlers
        self.h.load_class('OperatorCommandConsoleUILogic')
        bind_handlers(self.h, 'OperatorCommandConsoleUILogic')
        self.lua.execute('''
            maker=true; published=false
            _FeatureClientLogic:ApplySnapshot({},true,true)
            console=_OperatorCommandConsoleUILogic
            console.ScreenRoot={Enable=false}; console.ResultText={Text=''}; console.ReportOutput={Text=''}; console.CommandInput={Text='notice test'}
            console.CandidateRecyclerEntity={RecycleScrollView={SetTotalCount=function(_,count) candidateCount=count end}}
            console.GetBridge=function()return {}end
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            workspaceQueries=0; consoleQueries=0; commandRequests=0; closed=0
            _GameRequestBridgeFeatureLogic={
                RequestGetOperatorCommands=function()workspaceQueries=workspaceQueries+1 end,
                RequestGetOperatorCandidates=function(_,bridge,prefix,id)consoleQueries=consoleQueries+1; requestedId=id end,
                RequestExecuteOperatorCommand=function()commandRequests=commandRequests+1 end}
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

    def test_console_authorization_timeout_closes_and_ignores_late_approval(self):
        self.prepare_console()
        self.lua.execute('''
            console:OpenAuthorizedConsole(true,{})
            local old=console.AuthorizationRequestId
            console:OnUpdate(console:GetPolicy().OPS_UI_COMMAND_TIMEOUT_SECONDS+1)
            assert(console.AuthorizationRequestId=='' and closed==1, 'console authorization stayed pending forever')
            assert(not console.AuthorizationReady)
            console_reply(old,true)
            console:Execute(); console:Execute(); console:RequestCandidates('notice')
            assert(not console.AuthorizationReady and commandRequests==0 and consoleQueries==1)
            console:OpenAuthorizedConsole(true,{})
            local fresh=console.AuthorizationRequestId
            assert(fresh~='' and fresh~=old)
            console_reply(old,true)
            assert(console.AuthorizationRequestId==fresh and not console.AuthorizationReady)
            console_reply(fresh,true)
            assert(console.AuthorizationReady)
        ''')

    def test_rejected_console_cannot_send_during_close_transition(self):
        self.prepare_console()
        self.lua.execute('''
            console:OpenAuthorizedConsole(true,{})
            console_reply(console.AuthorizationRequestId,false)
            console:Execute(); console:Execute(); console:RequestCandidates('notice')
            assert(commandRequests==0 and consoleQueries==1, 'rejected console reused cached client authorization while closing')
        ''')

    def test_console_close_invalidates_pending_approval_before_transition(self):
        self.prepare_console()
        self.lua.execute('''
            console:OpenAuthorizedConsole(true,{})
            local old=console.AuthorizationRequestId
            console:Close(); console_reply(old,true)
            assert(console.AuthorizationRequestId=='' and not console.AuthorizationReady, 'late approval reopened closing console')
            console:Execute(); console:Execute()
            assert(commandRequests==0)
        ''')

    def test_console_revocation_closes_but_transient_candidate_failure_keeps_readiness(self):
        self.prepare_console()
        self.lua.execute('''
            console:OpenAuthorizedConsole(true,{})
            console_reply(console.AuthorizationRequestId,true)
            console:RequestCandidates('notice')
            console:OnRequestResult({Topic='REQUEST_RESULT',Action='GetOperatorCandidates',PayloadJson=_HttpService:JSONEncode({
                clientActionId=console.CandidateRequestId,ok=false,code='RATE_LIMITED',payloadJson='{}'})})
            assert(console.AuthorizationReady and closed==0)
            console:RequestCandidates('notice')
            console_reply(console.CandidateRequestId,false)
            assert(not console.AuthorizationReady and closed==1)
            local requests=consoleQueries
            console:Execute(); console:Execute(); console:RequestCandidates('notice')
            assert(commandRequests==0 and consoleQueries==requests)
        ''')

    def test_operator_workspace_authorization_timeout_allows_fresh_entry(self):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
        from operator_ui_fixture import bind_handlers
        self.h.load_class('OperationsAdminUILogic', {'Open', 'Close', 'RefreshSnapshot', 'OnUpdate', 'GetPolicy', 'AuthorizationUnavailable'})
        bind_handlers(self.h, 'OperationsAdminUILogic')
        self.lua.execute('''
            admin=_OperationsAdminUILogic; admin.ScreenRoot={Enable=false}; admin.ConfirmPopup={Enable=false}
            admin.StatusText={Text=''}; admin.GetBridge=function()return {}end; admin.Copy=function(_,key)return key end
            home=0; adminQueries=0
            _OperatorWorkspaceViewSupportLogic={SetOwnRoleState=function()end,SetText=function()end}
            _OperatorWorkspaceUILogic={Enter=function()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _GameRequestBridgeFeatureLogic={RequestGetOperatorCommands=function()adminQueries=adminQueries+1 end}
            _UIScreenStateLogic={Navigate=function(_,action)assert(action=='OPEN_PRODUCT_HOME'); home=home+1; admin.ScreenRoot.Enable=false end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)return _HttpService:JSONDecode(raw)end}
            admin:Open(); local old=admin.AuthorizationRequestId
            admin:OnUpdate(admin:GetPolicy().OPS_UI_ACCOUNT_TIMEOUT_SECONDS+1)
            assert(admin.AuthorizationRequestId=='' and home==0 and admin.ScreenRoot.Enable, 'timeout closed the workspace')
            admin:OnAuthorizationResult({Topic='REQUEST_RESULT',Action='GetOperatorCommands',PayloadJson=_HttpService:JSONEncode({
                clientActionId=old,ok=true,payloadJson='{}'})})
            assert(admin.ScreenRoot.Enable, 'late authorization changed the retained page')
            admin:Open(); local fresh=admin.AuthorizationRequestId
            assert(fresh~='' and fresh~=old and adminQueries==2)
            admin.AuthorizationRequestId=''; admin:RefreshSnapshot()
            admin:OnUpdate(admin:GetPolicy().OPS_UI_ACCOUNT_TIMEOUT_SECONDS+1)
            assert(admin.AuthorizationRequestId=='' and home==0 and not admin.SnapshotRefresh)
            admin:Open(); old=admin.AuthorizationRequestId; admin:Close()
            admin:OnAuthorizationResult({Topic='REQUEST_RESULT',Action='GetOperatorCommands',PayloadJson=_HttpService:JSONEncode({
                clientActionId=old,ok=true,payloadJson='{}'})})
            assert(admin.AuthorizationRequestId=='' and home==1 and not admin.ScreenRoot.Enable)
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
