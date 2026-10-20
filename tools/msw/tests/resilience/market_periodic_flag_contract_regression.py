"""Market cadence through authored catalogs, operator forms and shared flag state.

All storage, world-event delivery, roster/audit and UI controls are isolated RAM
ports. This proves the local code contract, not native fanout latency or billing.
The old reader/writer bodies are loaded from released a23a64a6, not reimplemented.
"""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
from mlua_test_harness import method_bodies, lower_compound_assignments
import resilience_policy_regression as flag_fixture

FLAG = "RESILIENCE_MARKET_SLOW_POLL_ENABLED"
FLAG_PATH = flag_fixture.FLAG_PATH


class MarketPeriodicFlagContractRegression(unittest.TestCase):
    def setUp(self):
        # Reuse its isolated shared-state port, not its reconstructed catalog.
        flag_fixture.ResiliencePolicyRegression.setUp(self)
        self.lua = self.h.lua
        for name, methods in (
            ("OperationsPolicyCatalogLogic", None),
            ("LiveOpsCatalogLogic", {"BuildCandidate", "ParseBoolean", "Load", "EnsureLoaded"}),
            ("LiveOpsOverrideSupportLogic", {"NotifyFlagRevision", "NotifyRevision"}),
            ("TransferMarketPeriodicLogic", {"GetIntervalSeconds"}),
            ("OperatorCatalogLogic", None),
            ("OperatorAuthorizationLogic", None),
            ("OperatorCommandLogic", None),
        ):
            self.lua.globals()["_" + name] = self.h.load_class(name, methods)
        for name in ("OperationalFlagData", "OperationsPolicyData", "CommandDefinitionData",
                     "LiveOpsEventData", "GMMessageData"):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(
                    encoding="utf-8-sig", newline="") as stream:
                self.lua.globals()[name] = self.lua.table_from(list(csv.DictReader(stream)), recursive=True)
        self.lua.globals().slowFlag = FLAG
        self.lua.execute("""
            table.clear=table.clear or function(target) for k in pairs(target) do target[k]=nil end end
            tables={OperationalFlagData=OperationalFlagData,OperationsPolicyData=OperationsPolicyData,
                CommandDefinitionData=CommandDefinitionData,LiveOpsEventData=LiveOpsEventData,GMMessageData=GMMessageData}
            _GameDataRepositoryLogic={GetTable=function(_,name)
                local rows=tables[name]; assert(rows,'unexpected dataset '..tostring(name))
                return {GetRowCount=function()return #rows end,
                    GetCell=function(_,row,key)return rows[row][key] end}
            end}
            _DiagnosticLogLogic.InstallPolicy=function()end
            assert(_OperationsPolicyCatalogLogic:EnsureLoaded())
            local empty={ok=true,data={revision=0,items={}}}
            local candidate=_LiveOpsCatalogLogic:BuildCandidate(empty,empty)
            assert(candidate.ok,candidate.code)
            _LiveOpsCatalogLogic.Flags=candidate.flags
            _LiveOpsCatalogLogic.IsReady=true
            _LiveOpsCatalogLogic.Revision=1
            _OperationalFlagLogic.PolicyRules=nil
            Environment.IsMakerPlay=function()return false end
            Environment.IsPublishedPlay=function()return true end
            notifications=0; events={}; audits={}; failAudit=false; roles={OPERATIONS=true}
            LiveOpsRevisionChangedEvent=function()return {}end
            SendEventRequestResultCode={OK=0}
            _WorldInstanceService={WorldInstanceId='synthetic-market-instance',
                RequestSendEventToAllWorldInstancesAsync=function(_,event,callback)
                    notifications=notifications+1
                    local copy={}
                    for k,v in pairs(event)do copy[k]=v end
                    table.insert(events,copy)
                    callback(0,event)
                end}
            _UserService={GetUserEntityByUserId=function(_,id)
                if id=='operator' then return {PlayerComponent={ProfileCode='synthetic-operator'}} end
                return nil
            end}
            _OperatorRosterStorageLogic={Resolve=function(_,user,profile)
                assert(user=='operator' and profile=='synthetic-operator')
                return {ok=true,entry={enabled=true,roles=roles}}
            end}
            _OperatorAuditStorageLogic={Record=function(_,user,action,target,ok,code)
                table.insert(audits,{user=user,action=action,target=target,ok=ok,code=code})
                return {ok=not failAudit,recordId='synthetic-audit'}
            end}
            _OperatorCommandLogic:OnBeginPlay()
            f=_OperationalFlagLogic; periodic=_TransferMarketPeriodicLogic
            function form(value,user)
                return _OperatorCommandLogic:ExecuteStructured(user or 'operator',
                    {actionId='flag',fields={flagId=slowFlag,value=value}})
            end
            f:RefreshCatalog()
            -- Any unintended native storage use is fatal; the shared port above is the only storage.
            _DataStorageService=setmetatable({},{__index=function()error('native storage prohibited')end})
        """)
        source = (ROOT / FLAG_PATH).read_text(encoding="utf-8")
        source = source.replace("handler OnFlagRevisionChanged(", "method void OnFlagRevisionChanged(")
        _, params, body = next(row for row in method_bodies(source) if row[0] == "OnFlagRevisionChanged")
        self.lua.globals().flagEvent = self.lua.eval(
            "function(self,event)\n" + lower_compound_assignments(body) + "\nend")

    def test_actual_catalog_defaults_server_only_and_cached_interval_has_zero_io(self):
        self.lua.execute("""
            local flag=_LiveOpsCatalogLogic.Flags[slowFlag]
            assert(flag and flag.valueType=='boolean' and flag.defaultValue=='false')
            assert(flag.enabled and not flag.clientSync)
            assert(_ResiliencePolicyLogic:IsKnownFlag(slowFlag))
            local rules=_OperationsPolicyCatalogLogic:GetRules()
            assert(rules.MARKET_SETTLEMENT_INTERVAL_SECONDS==90)
            assert(rules.MARKET_SETTLEMENT_SLOW_INTERVAL_SECONDS==180)
            local r,w=reads,writes
            for i=1,100 do assert(periodic:GetIntervalSeconds()==90) end
            assert(f:BuildClientSnapshot()[slowFlag]==nil)
            assert(reads==r and writes==w)
            assert(form('true').ok)
            assert(periodic:GetIntervalSeconds()==180)
            r,w=reads,writes
            _LiveOpsCatalogLogic.EnsureLoaded=function()error('hot path catalog refresh')end
            _GameDataRepositoryLogic.GetTable=function()error('hot path dataset read')end
            for i=1,100 do assert(periodic:GetIntervalSeconds()==180) end
            assert(reads==r and writes==w)
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+661000
            assert(periodic:GetIntervalSeconds()==90,'stale flag must use bounded base cadence')
            f:OnEndPlay()
            assert(periodic:GetIntervalSeconds()==90 and reads==r and writes==w)
        """)

    def test_existing_workspace_boolean_form_reaches_authorized_setvalue_and_refresh(self):
        self.h.load_class("OperatorWorkspaceUILogic", {"OpenFlag", "ReviewDraft", "GetPolicy"})
        self.lua.execute("""
            local ui=_OperatorWorkspaceUILogic
            ui._T={}; ui.CrystalChoice=false
            local inputs={}; submitted={}; pages={}
            _OperatorWorkspaceViewSupportLogic={
                W=function(_,key)return key end,FlagName=function(_,id)return id end,
                SetFieldLabels=function()end,SetEnabled=function()end,SetText=function()end,
                SetInput=function(_,key,value)inputs[key]=value end,
                Input=function(_,key)return inputs[key] or '' end}
            _OperatorPlayerManagementUILogic={PreviewRequestId='',CommitRequestId=''}
            _LiveOpsRuntimeCatalogSupportLogic={EnsureLoaded=function()return true end,Events={},Messages={}}
            _GlobalMailCampaignLogic={LoadCampaigns=function()return {campaigns={}}end}
            _MailCatalogLogic={EnsureLoaded=function()return false end}
            _OperatorAuditStorageLogic.BuildSnapshot=function()return {}end
            _OperatorAccountFieldCatalogLogic={MailAssetRows=function()return {}end}
            ui.ResetDraft=function()end
            ui.NavigatePage=function(_,page)ui.PageId=page;table.insert(pages,page)end
            ui.RenderDraftActions=function()end
            ui.ClearApproval=function()end
            -- Only transport/widgets are ports. Form construction, authority and storage are authored.
            ui.SubmitForm=function(_,action,fields)
                table.insert(submitted,{action=action,fields=fields})
                local result=_OperatorCommandLogic:ExecuteStructured('operator',{actionId=action,fields=fields})
                assert(result.ok and result.auditState=='COMMITTED',result.code)
            end
            local commands=_OperatorCommandLogic:BuildCandidateRows(
                _OperatorAuthorizationLogic:CapabilitiesForEntry({roles={OPERATIONS=true}}),'flag')
            assert(#commands==1 and commands[1].requiredCapability=='LIVEOPS_FLAG_WRITE')
            for _,expected in ipairs({'true','false'})do
                local snapshot=_OperatorCommandLogic:GetAdminSnapshot('operator')
                local row=nil
                for _,item in ipairs(snapshot.flags)do if item.flagId==slowFlag then row=item end end
                assert(row and not row.clientSync,'existing admin snapshot must expose the new server-only flag')
                ui:OpenFlag({value=row})
                assert(ui.DraftKind=='FLAG' and ui.DraftAssetId==slowFlag and ui.PageId=='FLAG_EDIT')
                assert(inputs['PageHost/ActionPage/Quantity']==expected)
                inputs['PageHost/ActionPage/Reason']='approved synthetic cadence test'
                ui:ReviewDraft()
                assert(submitted[#submitted].action=='flag')
                assert(submitted[#submitted].fields.flagId==slowFlag)
                assert(submitted[#submitted].fields.value==expected)
                assert(periodic:GetIntervalSeconds()==(expected=='true' and 180 or 90))
            end
            assert(writes==2 and notifications==2 and #audits==4)
            assert(events[1].FlagId==slowFlag and events[1].FlagValue=='true' and events[1].Revision==1)
            assert(events[2].FlagValue=='false' and events[2].Revision==2)
            assert(reads==5,'one initial read plus existing prewrite+refresh per operator change')
        """)

    def test_published_form_requires_liveops_permission_audit_and_typed_boolean(self):
        self.lua.execute("""
            local original=storedRaw
            assert(form('true','ordinary').code=='FORBIDDEN')
            roles={READ=true}
            assert(form('true').code=='CAPABILITY_FORBIDDEN')
            roles={OPERATIONS=true};failAudit=true
            assert(form('true').code=='AUDIT_UNAVAILABLE')
            failAudit=false
            assert(form('180').code=='FLAG_INVALID')
            assert(writes==0 and notifications==0 and storedRaw==original)
            assert(periodic:GetIntervalSeconds()==90)
            assert(form('true').ok and periodic:GetIntervalSeconds()==180)
        """)

    def test_broadcast_hints_require_verified_on_and_local_off_is_immediate(self):
        self.lua.execute("""
            local peer=setmetatable({Values={},CommittedOffRevisions={},ApplicationEvidence={},
                StorageRevision=0,HighestHintRevision=0,RefreshGeneration=0,RefreshInProgress=false,
                LastVerifiedAt=0,AccDelta=0,CatalogRevision=0},{__index=f})
            peer:RefreshCatalog()
            assert(form('true').ok)
            local r,w=reads,writes
            flagEvent(peer,events[1])
            assert(not peer:IsCachedFeatureEnabled(slowFlag),'ON hint is not verified authority')
            assert(reads==r and writes==w)
            peer:OnUpdate(0)
            assert(peer:IsCachedFeatureEnabled(slowFlag) and reads==r+1 and writes==w)
            assert(form('false').ok)
            r,w=reads,writes
            flagEvent(peer,events[2])
            assert(not peer:IsCachedFeatureEnabled(slowFlag),'committed OFF hint restricts immediately')
            assert(reads==r and writes==w)
            peer:OnUpdate(0)
            assert(peer.StorageRevision==2 and reads==r+1 and writes==w)
            assert(peer:GetApplicationEvidence()[1]~=nil)
            -- Event send acknowledgement proves only the local port call, never all-server application.
            _LiveOpsOverrideSupportLogic:NotifyRevision('OPERATIONAL_FLAGS',3)
            assert(events[3].FlagId==nil and events[3].Revision==3)
            flagEvent(peer,events[3])
            assert(not peer:IsCachedFeatureEnabled(slowFlag))
            assert(reads==r+1 and writes==w)
        """)

    def test_missed_hint_reconciles_on_existing_poll_without_an_extra_timer(self):
        self.lua.execute("""
            local peer=setmetatable({Values={},CommittedOffRevisions={},ApplicationEvidence={},
                StorageRevision=0,HighestHintRevision=0,RefreshGeneration=0,RefreshInProgress=false,
                LastVerifiedAt=0,AccDelta=0,CatalogRevision=0},{__index=f})
            peer:RefreshCatalog()
            assert(form('true').ok)
            local r,w=reads,writes
            peer:OnUpdate(299)
            assert(reads==r and not peer:IsCachedFeatureEnabled(slowFlag))
            peer:OnUpdate(1)
            assert(reads==r+1 and writes==w and peer:IsCachedFeatureEnabled(slowFlag))
        """)

    def test_released_a23_reader_writer_preserves_both_slow_values_and_unknown_metadata(self):
        source = subprocess.check_output(["git", "show", f"a23a64a6:{FLAG_PATH}"], cwd=ROOT).decode("utf-8-sig")
        for name, params, body in method_bodies(source):
            if name in ("LoadState", "SetValue"):
                args = ",".join(["self"] + [p.strip().split()[-1] for p in params.split(",") if p.strip()])
                self.lua.globals()["old" + name] = self.lua.eval(
                    "function(" + args + ")\n" + lower_compound_assignments(body) + "\nend")
        with_values = subprocess.check_output([
            "git", "show", "a23a64a6:RootDesk/MyDesk/Data/Catalogs/OperationalFlagData.csv"
        ], cwd=ROOT).decode("utf-8-sig")
        self.lua.globals().releasedRows = self.lua.table_from(
            list(csv.DictReader(with_values.splitlines())), recursive=True)
        self.lua.execute("""
            local current=_LiveOpsCatalogLogic.Flags
            local legacy={}
            for _,row in ipairs(releasedRows)do
                legacy[row.flagId]={flagId=row.flagId,valueType=row.valueType,defaultValue=row.defaultValue,
                    enabled=row.enabled=='true',clientSync=row.clientSync=='true'}
            end
            assert(legacy[slowFlag]==nil)
            for _,raw in ipairs({'true','false'})do
                storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=20,
                    values={[slowFlag]=raw,FUTURE_UNKNOWN='preserved'},unknownMetadata={marker='preserved'}})
                _LiveOpsCatalogLogic.Flags=legacy
                local old=setmetatable({LoadState=oldLoadState,RefreshCatalog=function()end,
                    RefreshGeneration=0,Values={},AccDelta=0,LastVerifiedAt=0},{__index=f})
                local loaded=old:LoadState()
                assert(loaded.ok and loaded.data.values[slowFlag]==raw)
                local prior=notifications
                assert(oldSetValue(old,'OBJECTIVES_ENABLED','true'))
                assert(notifications==prior+1 and events[#events].PolicyKey=='OPERATIONAL_FLAGS')
                local saved=_HttpService:JSONDecode(storedRaw)
                assert(saved.revision==21 and saved.values[slowFlag]==raw)
                assert(saved.values.FUTURE_UNKNOWN=='preserved' and saved.unknownMetadata.marker=='preserved')
                _LiveOpsCatalogLogic.Flags=current
                f.StorageRevision=0;f.HighestHintRevision=0;f.CommittedOffRevisions={}
                f:RefreshCatalog()
                assert(periodic:GetIntervalSeconds()==(raw=='true' and 180 or 90))
            end
        """)

    def test_new_flag_does_not_increase_normal_poll_tier_and_boundary_write_is_rejected(self):
        base = {"schemaVersion": 1, "revision": 1, "values": {
            row["flagId"]: "false" for row in self.rows if row["flagId"] != FLAG}}
        added = json.loads(json.dumps(base))
        added["values"][FLAG] = "false"
        sizes = [len(json.dumps(doc, separators=(",", ":")).encode("utf-8")) for doc in (base, added)]
        self.assertEqual([1, 1], [math.ceil(size / 4000) for size in sizes])
        self.assertEqual(len(json.dumps({FLAG: "false"}, separators=(",", ":"))) - 1, sizes[1] - sizes[0])
        self.lua.execute("""
            storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=0,values={FUTURE_PADDING=string.rep('x',3900)}})
            assert(#storedRaw<=4000)
            local original=storedRaw
            assert(not f:SetValue(slowFlag,'false'))
            assert(f.LastErrorCode=='FLAG_STATE_CREDIT_TIER_INCREASE')
            assert(writes==0 and notifications==0 and storedRaw==original)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
