"""Connect frozen legacy/canonical accelerator rewards to migration and mail claims.

Runs production Resources.MigrateToCurrent, alias classification, wallet writers,
GeneralMail Claim/ClaimAll, operator receipt construction and UoW rollback. Uses
the existing mail harness setup without discovering its already-frozen tests.
Catalog caches are hydrated from authored CSVs; unrelated settlement readiness,
environment, clock, JSON, entity lookup and feature flags are explicit ports.
The DB-manager boundary models acknowledged atomic writes or fail-before-write,
not native Transact/codec, uncertain outcomes, live RPC/queue ingress or Maker.
"""
import csv
import unittest

import mail_working_copy_regression as mail_fixture


class FrozenMailAcceleratorAliasRegression(unittest.TestCase):
    def setUp(self):
        mail_fixture.MailWorkingCopyRegression.setUp(self)
        for name in ("PlayerResourceMigrationSupportLogic", "ResourceEconomyCatalogLogic",
                     "ResourceEconomyCatalogSupportLogic", "EntitlementStateDomainLogic"):
            self.h.load_class(name)
        self.h.load_class("OperatorOperationReceiptLogic", {"Build", "BuildBatch", "Normalize"})
        root = mail_fixture.ROOT / "RootDesk/MyDesk/Data/Catalogs"
        with (root / "ResourceLedgerData.csv").open(encoding="utf-8-sig", newline="") as source:
            rows = [row for row in csv.DictReader(source) if row["enabled"] == "true"]
        rows.sort(key=lambda row: int(row["sortOrder"]))
        entries, ids_by_store = {}, {"GOLD": [], "WALLET": [], "STACKABLE": []}
        for row in rows:
            entry = {key: row[key] for key in ("store", "category", "effectKind")}
            for key in ("initialAmount", "makerTestMinimum", "sortOrder"):
                entry[key] = int(row[key])
            entry["effectValue"] = int(row["effectValue"] or 0)
            entries[row["itemId"]] = entry
            ids_by_store[row["store"]].append(row["itemId"])
        ledger = self.lua.globals()._ResourceLedgerCatalogLogic
        ledger.EntriesById = self.lua.table_from(entries, recursive=True)
        ledger.OrderedIds = self.lua.table_from([row["itemId"] for row in rows])
        ledger.IdsByStore = self.lua.table_from(ids_by_store, recursive=True)
        with (root / "PlayerResourceRuleData.csv").open(encoding="utf-8-sig", newline="") as source:
            rules = {row["ruleId"]: int(row["numberValue"])
                     for row in csv.DictReader(source) if row["enabled"] == "true"}
        self.lua.globals().authoredResourceRules = self.lua.table_from(rules)
        self.lua.execute("""
            -- Use real cached catalog readers/projections, not normalization or grant stubs.
            local projected = _ResourceEconomyCatalogLogic:LoadWalletFromLedger()
            assert(projected.ok)
            _ResourceEconomyCatalogLogic.WalletEntries = projected.walletEntries
            _ResourceEconomyCatalogLogic.WalletOrder = projected.walletOrder
            _ResourceEconomyCatalogLogic.NumberRules = authoredResourceRules
            _ResourceEconomyCatalogLogic.SettlementReady = true -- unrelated settlement cache port
            _ResourceEconomyCatalogLogic.IsReady = true
            _MonetizationCatalogLogic.WalletDefaults = _ResourceEconomyCatalogLogic:BuildInitialWallet()
            _MonetizationCatalogLogic.CatalogReady = true -- unrelated shop/entitlement loader port
            Environment.IsPublishedPlay = function() return true end -- suppress Maker-only floors
            owner.PlayerComponent = { ProfileCode = "fixture-profile", UserId = "fixture-user" }

            -- Persistence is a port. Production UoW decides participants, receipts and rollback.
            function persist(keys, reason, receipt)
                saveAttempts = saveAttempts + 1
                lastSaveReason = reason
                lastReceiptCount = 0
                local pending = {}
                for _, key in ipairs(keys) do
                    local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                    assert(descriptor ~= nil)
                    pending[key] = owner:GetComponent(descriptor.componentType).PayloadJson
                end
                local receipts = _OperatorOperationReceiptLogic:Normalize(receipt)
                assert(receipts ~= nil)
                for _, entry in ipairs(receipts) do
                    assert(_OperatorOperationReceiptLogic:ValidKey(entry.key))
                    assert(type(entry.raw) == "string")
                    pending[entry.key] = entry.raw
                    lastReceiptCount = lastReceiptCount + 1
                end
                if lastReceiptCount > 0 then operatorSaveAttempts = operatorSaveAttempts + 1 end
                if saveFails then return false end -- no durable key changed
                for key, raw in pairs(pending) do saved[key] = raw end
                return true
            end
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                return persist(keys, reason, nil)
            end
            function manager:SaveOperatorReceiptAndWait(keys, reason, receipt)
                return persist(keys, reason, receipt)
            end
            function aliasFixture(overflow)
                local attachment = { items = {
                    gold = 7, scout_instant_ticket = 2, promotion_speed_ticket = 3,
                    scout_instant_ticket_free = 4, promotion_speed_ticket_free = 5 } }
                if overflow then
                    attachment.items.scout_instant_ticket = 9007199254740991
                    attachment.items.promotion_speed_ticket = 1
                end
                local row = entry("frozen-alias", now + 86400000, true)
                row.payloadKind = "FROZEN"
                row.operatorOperationId = "alias-mail-1"
                row.operatorActorProfileCode = "operator-profile"
                row.attachmentJson = _HttpService:JSONEncode(attachment)
                fixture({ row }, true) -- exercise real legacy mailbox shape/epoch normalization
                local wallet = _ResourceEconomyCatalogLogic:BuildInitialWallet()
                wallet.scout_instant_ticket, wallet.promotion_speed_ticket = 2, 4
                wallet.scout_instant_ticket_free, wallet.promotion_speed_ticket_free = 3, 6
                wallet.dimension_crystal = 5
                resources:Hydrate(_HttpService:JSONEncode({ schemaVersion = 4,
                    dataVersion = 1, gold = 0, wallet = wallet, paidDimensionCrystal = 2,
                    appliedOps = { schemaVersion = 1 } }))
                local migrated = resources:MigrateToCurrent(nil, nil)
                assert(migrated.ok, "real resource migration rejected fixture")
                assert(resources:ValidatePayload(), "normalized resource fixture must be valid")
                assertWallet(6, 9, 0)
                saveAttempts, operatorSaveAttempts, saveFails = 0, 0, false
                saved = { GeneralMail = mail.PayloadJson, Resources = resources.PayloadJson }
            end
            function assertWallet(paid, free, gold)
                local data = resources:GetData()
                assert(data.wallet.promotion_speed_ticket == paid)
                assert(data.wallet.promotion_speed_ticket_free == free)
                assert(data.wallet.scout_instant_ticket == 0)
                assert(data.wallet.scout_instant_ticket_free == 0)
                assert(data.wallet.dimension_crystal == 5 and data.paidDimensionCrystal == 2)
                assert(data.gold == gold)
            end
            function claimAlias(action)
                if command == "Claim" then
                    return _GeneralMailLogic:Claim(owner, "frozen-alias", action)
                end
                return _GeneralMailLogic:ClaimAll(owner, action)
            end
            function reloadSaved()
                mail:Hydrate(saved.GeneralMail)
                resources:Hydrate(saved.Resources)
                assert(resources:MigrateToCurrent(nil, nil).ok)
            end
        """)

    def test_failed_save_then_reload_retry_and_changed_action_never_double_grants(self):
        for command in ("Claim", "ClaimAll"):
            with self.subTest(command=command):
                self.lua.globals().command = command
                self.lua.execute("""
                    aliasFixture(false)
                    local originalMail, originalResources = mail.PayloadJson, resources.PayloadJson
                    saveFails = true
                    local failed = claimAlias("retry")
                    assert(not failed.ok and failed.code == "SAVE_FAILED")
                    assert(saveAttempts == 1 and lastReceiptCount == 1)
                    assert(mail.PayloadJson == originalMail and resources.PayloadJson == originalResources)
                    assert(mail.CachedData == nil and resources.CachedData == nil,
                        "rollback retained mutated aggregate caches")
                    assert(saved.GeneralMail == originalMail and saved.Resources == originalResources)
                    assert(saved["opsreceipt:v1:alias-mail-1:CLAIMED"] == nil)
                    reloadSaved() -- persisted pre-claim bytes, not the failed in-memory grant
                    assertWallet(6, 9, 0)
                    assert(not mail:GetData().mails["frozen-alias"].claimed)
                    saveFails = false
                    local claimed = claimAlias("retry")
                    assert(claimed.ok)
                    assert(command ~= "ClaimAll" or claimed.claimedCount == 1)
                    assert(saveAttempts == 2 and lastReceiptCount == 1)
                    assertWallet(11, 18, 7)
                    local prefix = command == "Claim" and "mail:" or "mail-all:"
                    assert(resources:GetData().appliedOps[prefix .. "frozen-alias:retry:wallet"])
                    assert(#resources:GetData().supportReceipts == 1)
                    local evidence = _HttpService:JSONDecode(saved["opsreceipt:v1:alias-mail-1:CLAIMED"])
                    assert(evidence.ownerProfileCode == "fixture-profile"
                        and evidence.operationId == "alias-mail-1" and evidence.effectKind == "CLAIMED"
                        and evidence.mailId == "frozen-alias")
                    local committedResources = saved.Resources
                    local committedReceipt = saved["opsreceipt:v1:alias-mail-1:CLAIMED"]
                    reloadSaved()
                    assertWallet(11, 18, 7) -- migration cannot move the legacy balances again
                    local duplicate = claimAlias("different-action")
                    assert(duplicate.ok)
                    assert(command ~= "Claim" or duplicate.code == "ALREADY_CLAIMED")
                    assert(command ~= "ClaimAll" or duplicate.claimedCount == 0)
                    assertWallet(11, 18, 7)
                    assert(operatorSaveAttempts == 2 and #resources:GetData().supportReceipts == 1)
                    assert(command ~= "Claim" or saveAttempts == 2)
                    -- JSON field order may make a no-op ClaimAll rewrite Mail-only bytes.
                    assert(saved.Resources == committedResources
                        and saved["opsreceipt:v1:alias-mail-1:CLAIMED"] == committedReceipt)
                    assert(_HttpService:JSONDecode(saved.GeneralMail).claimed["frozen-alias"] == now)
                """)

    def test_combined_alias_overflow_rejects_entire_attachment_before_save(self):
        for command in ("Claim", "ClaimAll"):
            with self.subTest(command=command):
                self.lua.globals().command = command
                self.lua.execute("""
                    aliasFixture(true)
                    local beforeMail, beforeResources = mail.PayloadJson, resources.PayloadJson
                    local rejected = claimAlias("overflow")
                    assert(not rejected.ok and rejected.code == "LEDGER_AMOUNT_INVALID")
                    assert(saveAttempts == 0 and saved["opsreceipt:v1:alias-mail-1:CLAIMED"] == nil)
                    assert(mail.PayloadJson == beforeMail and resources.PayloadJson == beforeResources)
                    assertWallet(6, 9, 0)
                    assert(not mail:GetData().mails["frozen-alias"].claimed)
                """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
