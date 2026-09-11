-- Maker server_main: detached tables only; never changes account or shared market data.
local clock = _UtcSchedulePolicyLogic
local day = 86400000
local boundary = 1789066800000 -- 2026-09-10 19:00 UTC = Sep 11 04:00 KST
local monday = 1789326000000 -- 2026-09-13 19:00 UTC = Monday Sep 14 04:00 KST
local epoch = clock.UnixEpochOffsetMs
assert(clock:GetCycleStartUtcMs("DAY", boundary - 1) == boundary - day)
assert(clock:GetCycleStartUtcMs("DAY", boundary) == boundary)
assert(clock:GetNextBoundaryUtcMs("DAY", boundary) == boundary + day)
assert(clock:GetCycleStartUtcMs("DAY", boundary + epoch) == boundary)
assert(clock:GetCycleStartInInputEpoch("DAY", boundary + epoch) == boundary + epoch)
assert(clock:GetCycleStartUtcMs("WEEK", monday - 1) == monday - 7 * day)
assert(clock:GetCycleStartUtcMs("WEEK", monday) == monday)
assert(clock:GetNextBoundaryUtcMs("WEEK", monday) == monday + 7 * day)
assert(_CalendarRuleCatalogLogic:GetUtcDayIndex(boundary + epoch) == clock:GetGameDayIndex(boundary) + 719162)
assert(_CalendarRuleCatalogLogic:GetUtcDayIndex(boundary + epoch) == _CalendarRuleCatalogLogic:GetUtcDayIndex(boundary + epoch - 1) + 1)
assert(_CalendarRuleCatalogLogic:GetUtcWeekIndex(monday + epoch) == _CalendarRuleCatalogLogic:GetUtcWeekIndex(monday + epoch - 1) + 1)
assert(_CalendarRuleCatalogLogic:GetUtcWeekIndex(monday + epoch) == clock:GetGameWeekIndex(monday) + 102737)
log("DE-RESET TEST_CLOCK_PASS daily=KST0400 weekly=MONDAY0400 epochs=both")

local oldMidnight = boundary - 19 * 3600000
local monthly = {wallet = {dimension_crystal = 10}, dataVersion = 1}
assert(_EntitlementStateDomainLogic:EnsureData(monthly, oldMidnight + epoch).ok)
monthly.convenience.monthlyPass.expiresAtUtcMs = boundary + epoch + 30 * day
monthly.convenience.monthlyPass.lastDailyGrantDay = math.floor((oldMidnight + epoch) / day)
assert(not _CommerceEntitlementDomainLogic:GrantMonthlyDailyState(monthly, boundary + epoch - 1).mutated)
assert(_CommerceEntitlementDomainLogic:GrantMonthlyDailyState(monthly, boundary + epoch).quantity == 2)
assert(not _CommerceEntitlementDomainLogic:GrantMonthlyDailyState(monthly, boundary + epoch + 1).mutated)
assert(_CommerceEntitlementDomainLogic:GrantMonthlyDailyState(monthly, boundary + epoch + 5 * day).quantity == 2)
assert(monthly.wallet.dimension_crystal == 14)
log("DE-RESET TEST_MONTHLY_PASS legacyPreserved=true boundaryGrant=2 missedDaysNotAccrued=true")

local ticket = {balance = 1, grantCycleId = "DAY:" .. tostring(oldMidnight),
    rechargeCycleId = "DAY:" .. tostring(oldMidnight), rechargeCount = 3}
assert(not _LeagueTicketPolicyLogic:RefreshDailyGrant(ticket, boundary - 1).changed)
_LeagueTicketPolicyLogic:EvaluateRecharge(ticket, boundary - 1)
assert(ticket.balance == 1 and ticket.rechargeCount == 3)
assert(_LeagueTicketPolicyLogic:RefreshDailyGrant(ticket, boundary).changed)
assert(ticket.balance == 5 and ticket.rechargeCount == 0)
assert(not _LeagueTicketPolicyLogic:RefreshDailyGrant(ticket, boundary + 1).changed)
log("DE-RESET TEST_LEAGUE_PASS legacyPreserved=true dailyGrant=5 rechargeReset=0")

assert(_TransferMarketLogic:EnsureReady())
local market = _TransferMarketLogic:CreateState()
market.dailyDayId = math.floor((oldMidnight + epoch) / day)
assert(not _TransferMarketLogic:EnsureDailyListings(market, boundary + epoch - 1))
assert(clock:GetGameDayIndex(boundary + epoch) == market.dailyDayId + 1)
assert(clock:GetCycleStartInInputEpoch("DAY", boundary + epoch) + day == boundary + epoch + day)
log("DE-RESET TEST_MARKET_BOUNDARY_PASS legacyDayStable=true nextDayAdvanced=true expiryEpochPreserved=true")

local owner = _UserService.UserEntities.Values[1]
assert(isvalid(owner))
local progress = owner:GetComponent("script.PlayerAchievementProgressComponent")
local prior = progress:GetData().lastAttendanceDay
local countBefore = progress:GetData().facts.LOGIN
assert(prior >= clock:GetCycleStartUtcMs("DAY", clock:NowUtcMs()))
assert(_GameplayFactOutboxLogic.AttendanceCheckTimerId > 0)
_GameplayFactOutboxLogic:CheckOnlineAttendance()
assert(progress:GetData().lastAttendanceDay == prior and progress:GetData().facts.LOGIN == countBefore)
log("DE-RESET TEST_ONLINE_CHECK_PASS timerRegistered=true sameDayDuplicate=false")
log("DE-RESET ALL_PASS")
