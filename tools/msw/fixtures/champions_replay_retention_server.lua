-- Maker-only domain metadata check; no real season, replay archive or player data is modified.
assert(not Environment:IsPublishedPlay(), "Maker-only fixture")
local season = {}
for i = 1, 25 do
    local owner = "VERIFY_OWNER_" .. tostring(i)
    local key = "VERIFY_REPLAY_" .. tostring(i)
    local shared = { replay = {}, jobs = { [owner] = { jobId = key, partyId = "P01" } } }
    local result = _ChampionsMatchDomainLogic:ApplyChampionshipReplayBundle(season, shared, key, 1, key, false)
    assert(result.ok, result.code)
end
for i = 1, 25 do
    local ref = _ChampionsMatchDomainLogic:ResolveOwnerReplayRef(season, "VERIFY_OWNER_" .. tostring(i))
    assert(ref ~= nil and ref.cacheKey == "VERIFY_REPLAY_" .. tostring(i), "participant latest replay was pruned")
end
-- Rebuild a legacy index before pruning, rather than losing its legitimate latest views.
season.latestChampionshipReplayKeyByOwner = { schemaVersion = 1, VERIFY_OWNER_1 = "VERIFY_REPLAY_2" }
_ChampionsMatchDomainLogic:PruneReplayBundles(season)
local first = _ChampionsMatchDomainLogic:ResolveOwnerReplayRef(season, "VERIFY_OWNER_1")
assert(first ~= nil and first.cacheKey == "VERIFY_REPLAY_1", "legacy owner index repair failed")
log("DE-CHAMPIONS VERIFY_REPLAY_RETENTION owners=25 latestPreserved=25 legacyIndexRepaired=true metadataOnly=true")
