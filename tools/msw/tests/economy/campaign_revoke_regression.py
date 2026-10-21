"""Campaign revocation must survive a failed account save and a failed login read.

Runs actual campaign, mail, ledger, UoW, save coordinator and login-finalization
methods in Lua 5.4. Native JSON/Entity/clock/catalog/codec/storage/timer ports are
local substitutes. Storage compares exact campaign bytes and can return a definite
noncommit or an unavailable read. Reload uses captured account bytes, not an engine
reconnect. Other login hooks are no-ops to isolate the required GLOBAL_MAIL hook.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class CampaignRevokeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        # Keep authored domain identifiers used by the current save dependency expansion.
        self.h.load_class("PersistenceDomainRegistryLogic", {"IsLoadIsolated", "IsOperationUnavailable", "IsLoginHookUnavailable"})
        self.h.load_class("MailCatalogLogic", {"FindInvalidEquipmentAttachment"})
        for name in ("GeneralMailLogic", "PlayerGeneralMailComponent", "GlobalMailCampaignLogic",
                     "SharedStorageLogic", "UtcSchedulePolicyLogic", "ResourceLedgerCatalogLogic",
                     "ResourceLedgerDomainLogic", "ResourceLedgerSupportLogic",
                     "AccountLoginHookRegistryLogic", "PlayerSaveCoordinatorComponent",
                     "GameRequestBridgeNotificationLogic", "NotificationBadgeProjectionLogic"):
            self.h.load_class(name)
        self.h.load_class("LiveOpsJournalStorageLogic", {"Balances", "Prepare", "Write"})
        self.h.load_class("OperatorOperationReceiptLogic", {"Normalize"})
        self.h.load_class("PlayerDBManagerComponent", {
            "SupportFinalizeBootstrapSuccess", "EnsureAutosaveTimer", "SaveDomainsAtomicAndWait",
            "BlockUnsafeSaves", "FailLoad", "HandleTerminalLoadFailure", "MarkDomainsDirty", "HoldUnconfirmedWrite"})
        self.h.load_class("PersistenceCompositionLogic", {"InstallLoadIsolationPorts", "InstallResilienceRecoveryPorts"})
        self.h.lua.execute('_PersistenceCompositionLogic:InstallLoadIsolationPorts();_PersistenceCompositionLogic:InstallResilienceRecoveryPorts()')
        self.h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe", "ContainsEveryKey"})
        self.h.load_class("PersistenceBootstrapWriteBatchLogic", {
            "EvaluateLoginWriteBudget", "ReportLoginWriteBudget"})
        self.lua = self.h.lua
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            entries = {r["itemId"]: {"store": r["store"]}
                       for r in csv.DictReader(source) if r["enabled"] == "true"}
        catalog = self.lua.globals()._ResourceLedgerCatalogLogic
        catalog.EntriesById = self.lua.table_from(entries, recursive=True)
        catalog.OrderedIds = self.lua.table_from(list(entries))
        catalog.IdsByStore, catalog.IsReady = self.lua.table(), True
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            descriptors = {r["domainKey"]: {"componentType": r["componentType"],
                "maxBytes": int(r["maxBytes"]), "warnBytes": int(r["warnBytes"])}
                for r in csv.DictReader(source) if r["enabled"] == "true"}
        self.lua.globals().descriptors = self.lua.table_from(descriptors, recursive=True)
        self.lua.execute("""
            now = 1800000000000
            _UtilLogic.ElapsedSeconds = 0
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            enabled, readCode, accountCode, casConflict = true, 0, 0, false
            accountWrites, globalReads, casCalls, notifications, timers, personalHooks = 0, 0, 0, 0, 0, 0
            accountWriteModels={};globalReadModelCredits=0
            _OperationalFlagLogic = setmetatable({ IsFeatureEnabled = function() return enabled end },{__index=_OperationalFlagLogic})
            _MailCatalogLogic = { FindInvalidEquipmentAttachment = _MailCatalogLogic.FindInvalidEquipmentAttachment,
                EnsureLoaded = function() return true end, Revision = 1, MailTemplates = {
                TEST = { enabled = true, title = "Campaign", message = "Original", sender = "System",
                    attachmentJson = '{"items":{"gold":25}}', retentionDays = 7 } } }
            _SharedStoragePolicyCatalogLogic = { EnsureLoaded = function() return true end,
                GetInteger = function() return 30720 end, GetString = function() return "" end,
                WaitBeforeCasRetry = function() end }
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function() return 64 end
            _PersistenceRuntimePolicyCatalogLogic.GetAutosaveIntervalSeconds = function() return 300 end
            _PersistenceRuntimePolicyCatalogLogic.GetLoadRetryMaxAttempts = function() return 3 end
            _PersistenceRuntimePolicyCatalogLogic.GetLoadRetryDelaySeconds = function() return 1 end
            _PersistenceDomainRegistryLogic.GeneralMailKey = "GeneralMail"
            _PersistenceDomainRegistryLogic.GetStorageKeys = function() return {"GeneralMail", "Resources"} end
            _PersistenceDomainRegistryLogic.GetDescriptor = function(self, key) return descriptors[key] end
            -- Payload collection bypasses native codecs, not aggregate or save behavior.
            _PersistenceDomainRegistryLogic.CollectPayloadsResult = function(self, entity, keys)
                local values = {}
                for _, key in ipairs(keys) do
                    values[key] = entity:GetComponent(descriptors[key].componentType).PayloadJson
                end
                return {ok = true, values = values}
            end
            _TimerService = { SetTimerRepeat = function() timers = timers + 1 return timers end,
                ClearTimer = function() end,
                SetTimerOnce = function() error("unexpected retry policy") end }
            mail, resources = _PlayerGeneralMailComponent, _PlayerResourceComponent
            campaign, manager, coordinator = _GlobalMailCampaignLogic, _PlayerDBManagerComponent,
                _PlayerSaveCoordinatorComponent
            owner = { PlayerComponent = {UserId = "recipient", ProfileCode = "profile"},
                GetComponent = function(self, name) return components[name] end }
            components = { ["script.PlayerGeneralMailComponent"] = mail,
                ["script.PlayerResourceComponent"] = resources,
                ["script.PlayerDBManagerComponent"] = manager,
                ["script.PlayerSaveCoordinatorComponent"] = coordinator,
                ["script.CharacterDataComponent"] = {ReconcileRunLocks = function() return {changed=false} end},
                ["script.PlayerRunStateComponent"] = {GetData = function() return {} end},
                ["script.GameRequestBridgeComponent"] = {_T = {},
                    NotifyGeneralMailChanged = function() notifications = notifications + 1 end} }
            mail.Entity, resources.Entity, manager.Entity, coordinator.Entity = owner, owner, owner, owner
            _UserService = {UserEntities = {Values = {owner}}}
            manager.LoadComplete, manager.LoadSucceeded, manager.RequestReady = true, true, true
            manager.LoadAttempt = 1
            -- Runtime-only scratch exists on every live component; write recovery reads it before any login.
            manager._T = manager._T or {}
            coordinator:Initialize()
            mail:Hydrate(mail:BuildDefaultPayload())
            resources:Hydrate('{"schemaVersion":1,"dataVersion":1,"gold":0,"appliedOps":{"schemaVersion":1}}')
            assert(_GeneralMailLogic:DeliverTemplate(owner, "TEST", "campaign:first"))
            persisted = {GeneralMail = mail.PayloadJson, Resources = resources.PayloadJson}
            coordinator:Initialize()
            oldRaw = _HttpService:JSONEncode({schemaVersion=1, revision=1, campaigns={
                {campaignId="first", templateId="TEST", createdAtUtcMs=now, revoked=false}}})
            globalRaw = oldRaw
            globalStore = {
                GetAndWait = function(self, key)
                    globalReads = globalReads + 1
                    assert(key == "campaigns")
                    globalReadModelCredits=globalReadModelCredits+math.max(1,math.ceil(#(readCode==0 and globalRaw or '')/4000))
                    return readCode, readCode == 0 and globalRaw or ""
                end,
                UpdateAndWait = function(self, key, expected, replacement)
                    casCalls = casCalls + 1
                    assert(key == "campaigns")
                    if casConflict or expected ~= globalRaw then return 2000000, globalRaw end
                    globalRaw = replacement
                    return 0, replacement
                end }
            DataStorageKeyInfo = function(key, version, tag)
                return {Key = key, Version = version, Tag = tag}
            end
            _DataStorageService = {
                GetGlobalDataStorage = function() return globalStore end,
                GetUserDataStorage = function(self, profile)
                    assert(profile == "profile")
                    return {TransactSetByInfoAndWait = function(self, values)
                        accountWrites = accountWrites + 1
                        local model={keys=0,bytes=0,credits=0}
                        for _,raw in pairs(values)do
                            model.keys=model.keys+1;model.bytes=model.bytes+#raw
                            model.credits=model.credits+2*math.max(1,math.ceil(#raw/4000))
                        end
                        table.insert(accountWriteModels,model)
                        if accountCode ~= 0 then return accountCode, nil end
                        local keys = {}
                        for key, value in pairs(values) do persisted[key.Key] = value table.insert(keys, key) end
                        return 0, keys
                    end}
                end }
            registry = _AccountLoginHookRegistryLogic
            registry.Hooks = {}
            registry:RegisterOrdered("LOGIN_FACT", 100, function() end)
            registry:RegisterOrdered("MAILBOX_MAINTENANCE", 200, function() end)
            campaign:OnBeginPlay()
            registry:RegisterOrdered("PERSONAL_MAIL", 400, function() personalHooks = personalHooks + 1 end)
            function storedMail() return _HttpService:JSONDecode(persisted.GeneralMail) end
            function balance() return resources:GetData().gold end
            function finishLogin()
                -- A new engine-owned account component has no prior volatile recovery descriptor.
                manager._T = {}
                coordinator._T = {}
                coordinator:Initialize()
                mail:Hydrate(persisted.GeneralMail)
                resources:Hydrate(persisted.Resources)
                manager.RequestReady = false
                manager:SupportFinalizeBootstrapSuccess({"GeneralMail", "Resources"}, 0, {changedCount=0})
            end
            function revokeWithFailedSave()
                accountCode = 1000001
                assert(campaign:Revoke("first").ok)
                assert(_HttpService:JSONDecode(globalRaw).campaigns[1].revoked)
                assert(mail:GetData().mails["mail:campaign:first"].revoked)
                assert(not storedMail().mails["mail:campaign:first"].revoked)
                assert(manager.RequestReady and coordinator:IsDirty())
                assert(coordinator:GetBlockedDomains().GeneralMail ~= nil)
                assert(accountWrites == 1 and notifications == 0)
                accountCode = 0
            end
            function assertUnavailableLogin(expectedCode)
                local before = persisted.GeneralMail
                finishLogin()
                -- Independent login remains available; campaign payout still checks fresh authoritative state.
                assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
                local claim = _GeneralMailLogic:Claim(owner, "mail:campaign:first", "after-reconnect")
                assert(not claim.ok, "revoked campaign paid after failed reconciliation")
                assert(personalHooks == 1 and timers == 1 and accountWrites == 1)
                assert(coordinator._T.globalMailReconcilePending and coordinator._T.globalMailRegistryFailureCode==expectedCode)
                assert(balance() == 0 and persisted.GeneralMail == before)
                local errors = table.concat(security_error_logs, "|")
                assert(errors:find("DE-P2 GLOBAL_MAIL_RECONCILE_FAILED code=" .. expectedCode, 1, true))
                assert(not errors:find("DE-ACCOUNT LOGIN_HOOK_FAILED id=GLOBAL_MAIL", 1, true))
            end
        """)

    def test_failed_online_save_then_fresh_login_reconciles_and_persists(self):
        self.lua.execute("""
            revokeWithFailedSave()
            finishLogin()
            assert(manager.RequestReady and personalHooks == 1 and coordinator:IsDirty())
            assert(mail:GetData().mails["mail:campaign:first"].revoked)
            assert(not _GeneralMailLogic:Claim(owner, "mail:campaign:first", "blocked").ok)
            assert(_GeneralMailLogic:ClaimAll(owner, "all").claimedCount == 0 and balance() == 0)
            assert(storedMail().mails["mail:campaign:first"].revoked)
        """)

    def test_uncached_read_failure_cannot_reopen_claims(self):
        self.lua.execute("""
            revokeWithFailedSave()
            _SharedStorageLogic.LastKnownGood = {}
            readCode = 1000004
            assertUnavailableLogin("STORAGE_READ_FAILED")
        """)

    def test_stale_pre_revoke_cache_cannot_reopen_claims(self):
        self.lua.execute("""
            revokeWithFailedSave()
            _SharedStorageLogic.LastKnownGood["DE_GLOBAL_MAIL_V1|campaigns"] = oldRaw
            readCode = 1000004
            assertUnavailableLogin("MAIL_CAMPAIGN_STALE")
        """)

    def test_stale_empty_cache_cannot_reopen_claims(self):
        self.lua.execute("""
            revokeWithFailedSave()
            _SharedStorageLogic.LastKnownGood["DE_GLOBAL_MAIL_V1|campaigns"] = ""
            readCode = 1000004
            assertUnavailableLogin("MAIL_CAMPAIGN_STALE")
        """)

    def test_corrupt_registry_cannot_reopen_claims(self):
        self.lua.execute("""
            revokeWithFailedSave()
            globalRaw = '{"schemaVersion":999,"campaigns":{}}'
            assertUnavailableLogin("MAIL_CAMPAIGN_SCHEMA_INVALID")
            assert(_SharedStorageLogic.Quarantine["DE_GLOBAL_MAIL_V1|campaigns"] ~= nil)
        """)

    def test_reconnect_after_read_recovers_reconciles_without_new_delivery(self):
        self.lua.execute("""
            revokeWithFailedSave()
            _SharedStorageLogic.LastKnownGood = {}
            readCode = 1000004
            assertUnavailableLogin("STORAGE_READ_FAILED")
            readCode = 0
            finishLogin()
            assert(manager.RequestReady and mail:GetData().mails["mail:campaign:first"].revoked)
            assert(campaign:SaveOnlineMail(owner, "RECOVERY_TEST", 2))
            assert(storedMail().delivered["campaign:first"] == now)
            assert(storedMail().mails["mail:campaign:first"].revoked and balance() == 0)
        """)

    def test_registry_recovery_reconciles_online_once_without_reconnect_or_regrant(self):
        self.lua.execute('''
            revokeWithFailedSave()
            _SharedStorageLogic.LastKnownGood={};readCode=1000004
            assertUnavailableLogin('STORAGE_READ_FAILED')
            local originalDelivered=storedMail().delivered['campaign:first']
            readCode=0
            _ResiliencePolicyLogic={IsEnabled=function()return false end}
            local beforeReads,beforeGetCredits=globalReads,globalReadModelCredits
            assert(not campaign:TryReconcileOnline(owner) and accountWrites==1 and globalReads==beforeReads)
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            assert(campaign:TryReconcileOnline(owner))
            mail_recovery_io_model={getCalls=globalReads-beforeReads,getCredits=globalReadModelCredits-beforeGetCredits,
                setCalls=1,setKeys=accountWriteModels[2].keys,setBytes=accountWriteModels[2].bytes,setCredits=accountWriteModels[2].credits}
            assert(manager.RequestReady and accountWrites==2 and personalHooks==1)
            assert(not coordinator._T.globalMailReconcilePending and coordinator._T.globalMailRegistryFailureCode==nil)
            assert(storedMail().mails['mail:campaign:first'].revoked)
            assert(storedMail().delivered['campaign:first']==originalDelivered and balance()==0)
            assert(campaign:TryReconcileOnline(owner) and accountWrites==2)
        ''')
        import json
        import os
        report = os.environ.get('DE_MAIL_RECOVERY_REPORT')
        if report:
            Path(report).write_text(json.dumps({'scope':'HOST_V1_SYNTHETIC_REGISTRY_AND_MAILBOX',
                'nativeBillingMeasured':False, 'model':dict(self.lua.globals().mail_recovery_io_model.items())},
                indent=2),encoding='utf-8')

    def test_corrupt_shared_registry_waits_for_verified_health_then_reconciles_same_revision(self):
        self.lua.execute('''
            revokeWithFailedSave()
            local valid=globalRaw
            local revision=_HttpService:JSONDecode(valid).revision
            campaign.LastObservedRevision=revision
            globalRaw='{"schemaVersion":999,"campaigns":{}}'
            assertUnavailableLogin('MAIL_CAMPAIGN_SCHEMA_INVALID')
            _ResiliencePolicyLogic={IsEnabled=function()return true end}
            assert(coordinator._T.globalMailWaitRegistryRevision~=nil)
            assert(not campaign:TryReconcileOnline(owner) and accountWrites==1)
            globalRaw=valid
            _UserService.UserEntities={Values={owner}}
            campaign:ReconcileOnlineRevision()
            assert(manager.RequestReady and accountWrites==2 and personalHooks==1)
            assert(coordinator._T.globalMailRegistryFailureCode==nil and storedMail().mails['mail:campaign:first'].revoked)
            campaign:ReconcileOnlineRevision();assert(accountWrites==2 and balance()==0)
        ''')

    def test_quota_and_report_failure_keep_login_and_existing_mail_receipts(self):
        self.lua.execute('''
            revokeWithFailedSave()
            _SharedStorageLogic.LastKnownGood={};readCode=1000005
            local events={}
            _ResilienceReportLogic={RecordRuleEvaluation=function()error('counter transport failed')end,
                Record=function(_,_,event)table.insert(events,event);error('report transport failed')end}
            assertUnavailableLogin('STORAGE_READ_FAILED')
            assert(#events==1 and events[1].ruleId=='MAIL.LOGIN.REGISTRY'
                and events[1].confirmationReadCode==1000005 and events[1].severity=='SEV1')
            assert(coordinator._T.globalMailRetryAtElapsedSeconds>=_UtilLogic.ElapsedSeconds+60)
            assert(coordinator._T.globalMailWaitRegistryRevision==nil)
            assert(manager.RequestReady and not manager._T.protectedShell and balance()==0)
        ''')

    def test_timeout_to_quota_transition_reports_the_escalation_without_another_write(self):
        self.lua.execute('''
            revokeWithFailedSave()
            _SharedStorageLogic.LastKnownGood={};readCode=1000004
            local events={}
            _ResilienceReportLogic={Record=function(_,_,event)table.insert(events,event)end}
            assertUnavailableLogin('STORAGE_READ_FAILED')
            assert(#events==1 and events[1].confirmationReadCode==1000004)
            _ResiliencePolicyLogic={IsEnabled=function()return true end}
            readCode=1000005
            assert(not campaign:TryReconcileOnline(owner))
            assert(#events==2 and events[2].confirmationReadCode==1000005 and events[2].severity=='SEV1')
            assert(manager.RequestReady and accountWrites==1 and balance()==0)
        ''')

    def test_actual_a23_shared_reader_writer_roundtrip_accepts_recovered_registry(self):
        import json
        import subprocess
        import mlua_test_harness as parser

        self.lua.execute('''
            revokeWithFailedSave()
            _SharedStorageLogic.LastKnownGood={};readCode=1000004
            assertUnavailableLogin('STORAGE_READ_FAILED')
            readCode=0;_ResiliencePolicyLogic={IsEnabled=function()return true end}
            assert(campaign:TryReconcileOnline(owner))
            current_registry_raw=globalRaw
        ''')
        path = 'RootDesk/MyDesk/Mail/Storage/GlobalMailCampaignStateStorageLogic.mlua'
        source = subprocess.check_output(['git', 'show', 'a23a64a6:' + path], cwd=ROOT).decode('utf-8-sig')
        old = self.lua.table_from({'ImmutableHistoryByKey': self.lua.table()})
        for name, params, body in parser.method_bodies(source):
            if name not in {'ValidateStoredState', 'HasValidSnapshots', 'IsValidTemplateSnapshot', 'EncodeState'}:
                continue
            names = [parameter.strip().split()[-1] for parameter in params.split(',') if parameter.strip()]
            lowered = parser.lower_continue(parser.lower_compound_assignments(body))
            old[name] = self.lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n' + lowered + '\nend')
        self.lua.globals().released_mail_state = old
        self.lua.execute('''
            local value=_HttpService:JSONDecode(current_registry_raw)
            assert(released_mail_state:ValidateStoredState(value),'a23 rejects current registry')
            local saved=released_mail_state:EncodeState(value)
            assert(released_mail_state:ValidateStoredState(_HttpService:JSONDecode(saved)))
            globalRaw=saved
            local current=campaign:LoadCampaignState()
            assert(current.ok and not current.stale and current.data.campaigns[1].revoked)
            assert(current.data.revision==value.revision and #current.data.campaigns==#value.campaigns)
            old_roundtrip_registry_json=_HttpService:JSONEncode(current.data)
            assert(accountWrites==2 and balance()==0)
        ''')
        self.assertTrue(json.loads(self.lua.globals().old_roundtrip_registry_json)
                        == json.loads(self.lua.globals().current_registry_raw),
                        'actual a23 writer/current reader changed registry fields')

    def test_true_missing_registry_is_not_a_read_failure(self):
        self.lua.execute("""
            readCode = 1000002
            finishLogin()
            assert(manager.RequestReady and personalHooks == 1 and accountWrites == 0)
        """)

    def test_claimed_campaign_keeps_paid_reward_and_history(self):
        self.lua.execute("""
            assert(_GeneralMailLogic:Claim(owner, "mail:campaign:first", "before-revoke").ok)
            assert(balance() == 25)
            assert(campaign:Revoke("first").ok)
            finishLogin()
            local row = mail:GetData().mails["mail:campaign:first"]
            assert(row.claimed and not row.revoked and balance() == 25)
            assert(_GeneralMailLogic:Claim(owner, "mail:campaign:first", "retry").code == "ALREADY_CLAIMED")
        """)

    def test_failed_cas_never_applies_online_revocation(self):
        self.lua.execute("""
            casConflict = true
            assert(campaign:Revoke("first").code == "MAIL_CAMPAIGN_CONFLICT")
            assert(casCalls == 3 and accountWrites == 0 and globalRaw == oldRaw)
            assert(not mail:GetData().mails["mail:campaign:first"].revoked)
        """)

    def test_busy_save_defers_revocation_until_account_operation_can_run(self):
        self.lua.execute("""
            coordinator.WriteInProgress = true
            assert(campaign:Revoke("first").ok)
            assert(accountWrites == 0 and not coordinator:IsDirty() and manager.RequestReady)
            assert(coordinator._T.globalMailReconcilePending == true)
            assert(not mail:GetData().mails["mail:campaign:first"].revoked)
            assert(campaign:Revoke("first").code == "ALREADY_REVOKED")
            local blocked = coordinator:RunAccountOperation("ClaimGeneralMail", false, function()
                error("claim ran while account storage was busy")
            end)
            assert(not blocked.ok and blocked.code == "ACCOUNT_BUSY")
            coordinator.WriteInProgress = false
            assert(campaign:TryReconcileOnline(owner))
            assert(storedMail().mails["mail:campaign:first"].revoked and not coordinator:IsDirty())
            assert(coordinator._T.globalMailReconcilePending == false)
            assert(_GeneralMailLogic:Claim(owner, "mail:campaign:first", "blocked").code == "MAIL_NOT_FOUND")
        """)

    def test_disabled_template_cannot_create_campaign_but_existing_retry_is_kept(self):
        self.lua.execute("""
            _MailCatalogLogic.MailTemplates.TEST.enabled = false
            for index = 1, 64 do
                local result = campaign:Register("TEST", "disabled-" .. tostring(index))
                assert(not result.ok and result.code == "MAIL_CAMPAIGN_INVALID")
            end
            assert(globalRaw == oldRaw and casCalls == 0 and accountWrites == 0)
            local retry = campaign:Register("TEST", "first")
            assert(retry.ok and retry.code == "ALREADY_REGISTERED" and retry.revision == 1)
            assert(globalRaw == oldRaw and casCalls == 0 and accountWrites == 0)
            _MailCatalogLogic.MailTemplates.TEST.enabled = true
            local enabledResult = campaign:Register("TEST", "enabled-second")
            assert(enabledResult.ok and enabledResult.code == "OK" and casCalls == 1)
            assert(#_HttpService:JSONDecode(globalRaw).campaigns == 2)
            assert(storedMail().mails["mail:campaign:enabled-second"] ~= nil)
        """)

    def test_full_mailbox_keeps_online_campaign_pending_until_entries_expire(self):
        self.h.load_class("PersonalMailDeliveryLogic")
        self.lua.execute("""
            _PersonalMailDeliveryLogic.ShouldRefresh = function() return false end
            local draft = mail:CreateWorkingCopy()
            for index = 1, 100 do
                local id = "mail:personal:fill-" .. tostring(index)
                draft.mails[id] = {mailId = id, createdAtUtcMs = now,
                    expiresAtUtcMs = now + 10000, claimed = false, revoked = false}
            end
            mail:Store(draft)
            persisted.GeneralMail = mail.PayloadJson
            coordinator:Initialize()
            _UtilLogic.ElapsedSeconds = 0
            local registered = campaign:Register("TEST", "second")
            assert(registered.ok and registered.code == "OK")
            assert(coordinator._T.globalMailReconcilePending == true)
            assert(coordinator._T.globalMailRetryAtElapsedSeconds == 30)
            assert(mail:GetData().delivered["campaign:second"] == nil)
            assert(accountWrites == 0, "unchanged full mailbox should not be rewritten")

            now = now + 20000
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            _UtilLogic.ElapsedSeconds = 20
            local reads = globalReads
            _PersonalMailDeliveryLogic:TryIngestOnline(owner, "recipient")
            assert(globalReads == reads and mail:GetData().delivered["campaign:second"] == nil)

            _UtilLogic.ElapsedSeconds = 30
            _PersonalMailDeliveryLogic:TryIngestOnline(owner, "recipient")
            assert(not coordinator._T.globalMailReconcilePending)
            assert(mail:GetData().delivered["campaign:second"] ~= nil)
            assert(storedMail().mails["mail:campaign:second"] ~= nil)
            assert(accountWrites == 1)
        """)

    def test_full_mailbox_on_login_stays_playable_and_marks_campaign_retry(self):
        self.lua.execute("""
            local draft = mail:CreateWorkingCopy()
            for index = 1, 100 do
                local id = "mail:personal:fill-" .. tostring(index)
                draft.mails[id] = {mailId = id, createdAtUtcMs = now,
                    expiresAtUtcMs = now + 10000, claimed = false, revoked = false}
            end
            persisted.GeneralMail = _HttpService:JSONEncode(draft)
            globalRaw = _HttpService:JSONEncode({schemaVersion=1, revision=2, campaigns={
                {campaignId="first", templateId="TEST", createdAtUtcMs=now, revoked=false},
                {campaignId="second", templateId="TEST", createdAtUtcMs=now, revoked=false}}})
            _UtilLogic.ElapsedSeconds = 0
            finishLogin()
            assert(manager.RequestReady and coordinator._T.globalMailReconcilePending)
            assert(coordinator._T.globalMailRetryAtElapsedSeconds == 30)
            assert(mail:GetData().delivered["campaign:second"] == nil)

            local registry = _HttpService:JSONDecode(globalRaw)
            registry.campaigns[1].revoked = true
            registry.revision = 3
            globalRaw = _HttpService:JSONEncode(registry)
            _UtilLogic.ElapsedSeconds = 1
            local claim = coordinator:RunAccountOperation("CLAIM_GENERAL_MAIL", false, function()
                local checked = campaign:RefreshPendingWithinOperation(owner)
                if not checked.ok then return checked end
                return _GeneralMailLogic:Claim(owner, "mail:campaign:first", "after-revoke")
            end)
            assert(not claim.ok and claim.code == "MAIL_NOT_FOUND")
            assert(mail:GetData().mails["mail:campaign:first"].revoked)
        """)

    def test_peer_revoke_without_hint_blocks_claim_and_claim_all(self):
        self.lua.execute("""
            assert(_GeneralMailLogic:DeliverTemplate(owner, "TEST", "personal:extra"))
            local registry = _HttpService:JSONDecode(globalRaw)
            registry.campaigns[1].revoked = true
            registry.revision = 2
            globalRaw = _HttpService:JSONEncode(registry)
            assert(coordinator._T.globalMailReconcilePending ~= true)
            local denied = _GeneralMailLogic:Claim(owner, "mail:campaign:first", "peer-revoked")
            assert(not denied.ok and denied.code == "MAIL_NOT_FOUND" and balance() == 0)
            local other = _GeneralMailLogic:ClaimAll(owner, "personal-only")
            assert(other.ok and other.claimedCount == 1 and balance() == 25)
            assert(not mail:GetData().mails["mail:campaign:first"].claimed)
        """)

    def test_campaign_claim_read_failure_blocks_payout_before_account_write(self):
        self.lua.execute("""
            assert(_GeneralMailLogic:DeliverTemplate(owner, "TEST", "personal:extra"))
            _SharedStorageLogic.LastKnownGood = {}
            readCode = 1000004
            local single = _GeneralMailLogic:Claim(owner, "mail:campaign:first", "unverified")
            assert(not single.ok and single.code == "STORAGE_READ_FAILED")
            local all = _GeneralMailLogic:ClaimAll(owner, "unverified-all")
            assert(not all.ok and all.code == "STORAGE_READ_FAILED")
            assert(balance() == 0 and accountWrites == 0)
            readCode = 0
            assert(_GeneralMailLogic:Claim(owner, "mail:personal:extra", "personal-only").ok)
            assert(balance() == 25)
        """)

    def advance_clock_during_claim_registry_read(self, after_deadline_ms):
        self.lua.globals().afterDeadlineMs = after_deadline_ms
        self.lua.execute("""
            local data = mail:CreateWorkingCopy()
            claimDeadline = now + 2
            data.mails["mail:campaign:first"].expiresAtUtcMs = claimDeadline
            mail:Store(data)
            beforeClaimMail, beforeClaimResources = mail.PayloadJson, resources.PayloadJson
            local nativeRead = globalStore.GetAndWait
            globalStore.GetAndWait = function(storage, key)
                local code, raw = nativeRead(storage, key)
                now = claimDeadline + afterDeadlineMs
                DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
                return code, raw
            end
        """)

    def test_campaign_single_claim_rechecks_expiry_after_registry_read(self):
        self.advance_clock_during_claim_registry_read(0)
        self.lua.execute("""
            local result = _GeneralMailLogic:Claim(owner, "mail:campaign:first", "at-deadline")
            assert(not result.ok and result.code == "MAIL_NOT_FOUND")
            assert(globalReads == 1 and accountWrites == 0 and balance() == 0)
            assert(mail.PayloadJson == beforeClaimMail and resources.PayloadJson == beforeClaimResources)
            assert(not mail:GetData().mails["mail:campaign:first"].claimed)
        """)

    def test_campaign_single_claim_rejects_after_deadline_and_bulk_skips_expired(self):
        self.advance_clock_during_claim_registry_read(1)
        self.lua.execute("""
            local result = _GeneralMailLogic:Claim(owner, "mail:campaign:first", "after-deadline")
            assert(not result.ok and result.code == "MAIL_NOT_FOUND")
            assert(globalReads == 1 and accountWrites == 0 and balance() == 0)
            local bulk = _GeneralMailLogic:ClaimAll(owner, "expired-bulk")
            assert(bulk.ok and bulk.claimedCount == 0 and balance() == 0)
            assert(not mail:GetData().mails["mail:campaign:first"].claimed)
        """)

    def test_campaign_single_claim_before_deadline_still_pays_exactly_once(self):
        self.advance_clock_during_claim_registry_read(-1)
        self.lua.execute("""
            assert(_GeneralMailLogic:Claim(owner, "mail:campaign:first", "before-deadline").ok)
            assert(globalReads == 1 and accountWrites == 1 and balance() == 25)
            assert(_GeneralMailLogic:Claim(owner, "mail:campaign:first", "same-mail-retry").code == "ALREADY_CLAIMED")
            assert(accountWrites == 1 and balance() == 25)
        """)

    def test_missed_revision_hint_reconciles_once_per_instance_interval(self):
        self.lua.execute("""
            local registry = _HttpService:JSONDecode(globalRaw)
            registry.campaigns[1].revoked = true
            registry.revision = 2
            globalRaw = _HttpService:JSONEncode(registry)
            local reads = globalReads
            campaign:OnUpdate(299)
            assert(globalReads == reads and not mail:GetData().mails["mail:campaign:first"].revoked)
            campaign:OnUpdate(1)
            assert(globalReads > reads and mail:GetData().mails["mail:campaign:first"].revoked)
            assert(campaign.LastObservedRevision == 2)
            reads = globalReads
            local writes = accountWrites
            campaign:OnUpdate(300)
            assert(globalReads == reads + 1 and accountWrites == writes)
        """)

    def test_peer_revision_hint_reads_registry_before_revoking(self):
        self.lua.execute("""
            campaign:HandleCampaignRevision("OTHER_POLICY", 100)
            assert(campaign.LastObservedRevision == 0)
            campaign:HandleCampaignRevision("GLOBAL_MAIL_CAMPAIGNS", 100)
            assert(campaign.LastObservedRevision == 1)
            assert(not mail:GetData().mails["mail:campaign:first"].revoked)
            local registry = _HttpService:JSONDecode(globalRaw)
            registry.campaigns[1].revoked = true
            registry.revision = 2
            globalRaw = _HttpService:JSONEncode(registry)
            campaign:HandleCampaignRevision("GLOBAL_MAIL_CAMPAIGNS", 2)
            assert(campaign.LastObservedRevision == 2)
            assert(mail:GetData().mails["mail:campaign:first"].revoked)
        """)

    def test_disabled_accepted_template_waits_for_catalog_revision(self):
        self.h.load_class("PersonalMailDeliveryLogic")
        self.lua.execute("""
            _PersonalMailDeliveryLogic.ShouldRefresh = function() return false end
            local registry = _HttpService:JSONDecode(globalRaw)
            table.insert(registry.campaigns, {campaignId="later", templateId="TEST",
                createdAtUtcMs=now, revoked=false})
            registry.revision = 2
            globalRaw = _HttpService:JSONEncode(registry)
            _MailCatalogLogic.MailTemplates.TEST.enabled = false
            _UtilLogic.ElapsedSeconds = 0
            assert(campaign:TryReconcileOnline(owner))
            assert(coordinator._T.globalMailReconcilePending)
            assert(coordinator._T.globalMailWaitCatalogRevision == 1)
            local reads = globalReads
            _UtilLogic.ElapsedSeconds = 30
            _PersonalMailDeliveryLogic:TryIngestOnline(owner, "recipient")
            assert(globalReads == reads)
            _MailCatalogLogic.MailTemplates.TEST.enabled = true
            _MailCatalogLogic.Revision = 2
            _UtilLogic.ElapsedSeconds = 35
            _PersonalMailDeliveryLogic:TryIngestOnline(owner, "recipient")
            assert(not coordinator._T.globalMailReconcilePending)
            assert(storedMail().mails["mail:campaign:later"] ~= nil)
        """)

    def test_revocation_scan_is_linear_and_preserves_mail_identity_and_terminal_states(self):
        self.lua.execute("""
            local draft = mail:CreateWorkingCopy()
            draft.mails = {schemaVersion = 1}
            local data, reads = {campaigns = {}}, 0
            for index = 1, 64 do
                table.insert(data.campaigns, setmetatable({campaignId = "indexed-" .. tostring(index)}, {
                    __index = function(self, key)
                        if key == "revoked" then reads = reads + 1 return true end
                    end
                }))
            end
            for index = 1, 100 do
                local id = index <= 64 and "mail:campaign:indexed-" .. tostring(index)
                    or "mail:personal:unrelated-" .. tostring(index)
                -- Legacy map keys need not be the authoritative row mailId.
                draft.mails["legacy-key-" .. tostring(index)] = {
                    mailId = id, createdAtUtcMs = now, expiresAtUtcMs = now + 86400000,
                    claimed = index % 5 == 0, revoked = index % 7 == 0
                }
            end
            mail:Store(draft)
            campaign:ReconcileCampaigns(owner, data)
            local updated = mail:GetData()
            for index = 1, 100 do
                local row = updated.mails["legacy-key-" .. tostring(index)]
                local expected = index % 7 == 0 or (index <= 64 and index % 5 ~= 0)
                assert(row.revoked == expected, "revocation state drift at " .. tostring(index))
                assert(row.claimed == (index % 5 == 0))
            end
            assert(reads <= 64, "campaign rescans: " .. tostring(reads))
            local once = mail.PayloadJson
            campaign:ReconcileCampaigns(owner, data)
            assert(mail.PayloadJson == once, "repeat reconciliation changed terminal state")
        """)

    def test_feature_disabled_keeps_login_optional(self):
        self.lua.execute("""
            enabled, readCode = false, 1000004
            finishLogin()
            assert(manager.RequestReady and personalHooks == 1 and globalReads == 0)
            assert(not _GeneralMailLogic:Claim(owner, "mail:campaign:first", "blocked").ok)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
