-- Maker server_main probe: detached fixtures only, no player mutation or DataStorage calls.
for _, itemId in ipairs({ "resentment_crystal", "luminous_bloom_forest", "luminous_bloom_lava",
    "luminous_bloom_snow", "luminous_bloom_ruins", "luminous_bloom_underwater" }) do
for _, mode in ipairs({ "STACK", "INSTANCE" }) do
    local data = { schemaVersion = 2, growthDataVersion = 3, dataVersion = 7,
        stackables = { schemaVersion = 1, mastery_stone = 4 },
        items = { schemaVersion = 1 }, equippedByCharacter = { schemaVersion = 1 },
        appliedOps = { schemaVersion = 1, oldReward = true },
        pendingEngravingChoice = { schemaVersion = 1, operationId = "pending" } }
    data.stackables[itemId] = 9
    if mode == "INSTANCE" then
        data.stackables[itemId] = 0
        data.items.oldCrystal = { kind = "GATHERING_MATERIAL", templateId = itemId, quantity = 3 }
    end
    local result = _PlayerInventorySupportLogic:ClearDungeonOnlyAccountItems(data)
    assert(result.ok and result.changed)
    local encoded = _HttpService:JSONEncode(data)
    local cold = _HttpService:JSONDecode(encoded)
    assert(cold.stackables[itemId] == 0 and cold.stackables.mastery_stone == 4)
    assert(cold.appliedOps.oldReward and cold.pendingEngravingChoice.operationId == "pending")
    assert(cold.dungeonOnlyItemCleanup.stackables.schemaVersion == 1)
    assert(cold.dungeonOnlyItemCleanup.items.schemaVersion == 1)
    if mode == "STACK" then assert(cold.dungeonOnlyItemCleanup.stackables[itemId] == 9)
    else assert(cold.items.oldCrystal == nil and cold.dungeonOnlyItemCleanup.items.oldCrystal.quantity == 3) end
    assert(not _PlayerInventorySupportLogic:ClearDungeonOnlyAccountItems(cold).changed)
    log("[VRF] DUNGEON_ITEM_CLEANUP_NATIVE_PASS item=" .. itemId .. " mode=" .. mode
        .. " amount=0 backup=preserved repeat=false")
end
end
