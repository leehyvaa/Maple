-- Maker execute_script(context="server_main"). Pure tables only: no account writes or purchases.
local now = 20000 * 86400000 + 1000
local data = {wallet = {dimension_crystal = 10}, dataVersion = 1}
assert(_EntitlementStateDomainLogic:EnsureData(data, now).ok)
data.convenience.monthlyPass.expiresAtUtcMs = now + 30 * 86400000
local first = _CommerceEntitlementDomainLogic:GrantMonthlyDailyState(data, now)
local duplicate = _CommerceEntitlementDomainLogic:GrantMonthlyDailyState(data, now + 1)
local nextDay = _CommerceEntitlementDomainLogic:GrantMonthlyDailyState(data, now + 86400000)
local missed = _CommerceEntitlementDomainLogic:GrantMonthlyDailyState(data, now + 5 * 86400000)
local expired = _CommerceEntitlementDomainLogic:GrantMonthlyDailyState(data, now + 30 * 86400000)
assert(first.mutated and not duplicate.mutated and nextDay.mutated and first.quantity == 2 and nextDay.quantity == 2 and missed.quantity == 2)
assert(not expired.mutated and data.wallet.dimension_crystal == 16)
assert(_CommerceEntitlementDomainLogic:GetDungeonModifiers(data, now, false).mesoMultiplierBp == 15000)
assert(_CommerceEntitlementDomainLogic:GetDungeonModifiers(data, now, true).mesoMultiplierBp == 10000)
assert(_CommerceEntitlementDomainLogic:GetDungeonModifiers(data, now + 30 * 86400000, false).mesoMultiplierBp == 10000)
log("DE-MONTHLY TEST_DAILY_PASS duplicate=false missedDayQuantity=2 expired=false leagueBp=10000")

local purchaseData = {wallet = {dimension_crystal = 10}, dataVersion = 1}
assert(_EntitlementStateDomainLogic:EnsureData(purchaseData, now).ok)
local core = {ownerProfileCode = "MONTHLY_TEST_ONLY", dataVersion = 1,
    paidCrystalLedger = _PaidCrystalLedgerLogic:NewLedger(true, now)}
local product = {productId = "MONTHLY_TEST_LOCAL", worldProductId = "MONTHLY_TEST_WORLD",
    currencyKey = "world_coin", grantKind = "MONTHLY", quantity = 1, maxOrderQuantity = 1,
    grantDurationMs = 30 * 86400000}
local bought = _CommerceEntitlementDomainLogic:ApplyMonthlyPurchaseState(purchaseData, core, product, "monthly-test-receipt-01", now)
assert(bought.ok and bought.receipt.schemaVersion == 2 and purchaseData.wallet.dimension_crystal == 12)
local expiry = purchaseData.convenience.monthlyPass.expiresAtUtcMs
local again = _WorldShopCrystalDomainLogic:ApplyPurchaseState(purchaseData, core, bought.receipt,
    "monthly-test-receipt-01", "MONTHLY_TEST_WORLD", now + 1)
assert(again.ok and again.duplicate and not again.mutated and purchaseData.convenience.monthlyPass.expiresAtUtcMs == expiry)
local conflict = _WorldShopCrystalDomainLogic:ApplyPurchaseState(purchaseData, core, bought.receipt,
    "monthly-test-receipt-01", "WRONG_PRODUCT", now + 1)
assert(not conflict.ok)
local renewal = _CommerceEntitlementDomainLogic:ApplyMonthlyPurchaseState(purchaseData, core, product, "monthly-test-receipt-02", now + 1)
assert(renewal.ok and purchaseData.convenience.monthlyPass.expiresAtUtcMs == expiry + 30 * 86400000)
assert(purchaseData.wallet.dimension_crystal == 12 and core.paidCrystalLedger.totalGrantedQuantity == 0)
product.currencyKey = "dimension_crystal"
assert(not _CommerceEntitlementDomainLogic:ApplyMonthlyPurchaseState(purchaseData, core, product, "monthly-test-receipt-03", now).ok)
log("DE-MONTHLY TEST_PURCHASE_PASS renewalDays=60 duplicate=false receiptConflictRejected=true crystalPayment=false")

local party = {snapshots = {}, retainedRewardBp = 10000, resourceScore = 101,
    recoveredResources = {schemaVersion = 2, low_mana_stone = 3}, bossContributionBp = 0}
local run = {runId = "monthly-meso-fixture", seed = 71, rewardMode = "STANDARD", winner = "PARTY",
    dungeonGrade = "LOWER", manual = {playerPartyId = "P", parties = {P = party}, environment = {}}}
local base = _SettlementLogic:BuildRewardCargo(run)
party.snapshots = {{dungeonConvenience = {mesoMultiplierBp = 15000}}}
local boosted = _SettlementLogic:BuildRewardCargo(run)
assert(boosted.gold == math.floor(base.gold * 1.5) and boosted.expPerCharacter == base.expPerCharacter)
local saved = _SettlementLogic:EnsureSettlement(run)
party.snapshots = {}
assert(_SettlementLogic:EnsureSettlement(run).cargo.gold == saved.cargo.gold)
party.snapshots = {{dungeonConvenience = {mesoMultiplierBp = 15000}}}
run.autoSimulation = {run = run.manual}
run.manual = nil
local autoBoosted = _SettlementLogic:BuildRewardCargo(run)
party.snapshots = {}
local autoBase = _SettlementLogic:BuildRewardCargo(run)
assert(autoBoosted.gold == math.floor(autoBase.gold * 1.5))
run.rewardMode = "PRACTICE"
assert(_SettlementLogic:BuildRewardCargo(run).gold == 0)
assert(_DungeonExplorationRulesLogic:CalculateStartingSupply({}, "FOREST") == 100)
log("DE-MONTHLY TEST_SETTLEMENT_PASS base=" .. tostring(base.gold) .. " boosted=" .. tostring(boosted.gold)
    .. " auto=true experienceUnchanged=true retryStable=true practice=0 supply=100")
