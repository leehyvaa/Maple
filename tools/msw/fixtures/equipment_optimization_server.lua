-- Maker server_main. Detached inventory only: no account storage or owned items are mutated.
local opt = _EquipmentOptimizationLogic
local support = _PlayerInventorySupportLogic
local hero = { characterId = "optimization-fixture-a", baseName = "Optimization A", level = 99 }
local other = { characterId = "optimization-fixture-b", baseName = "Optimization B", level = 99 }
local item = _EquipmentCatalogLogic:BuildInventoryItem("optimization-fixture", "wp_rust_sword", false)
local data = { schemaVersion = 2, dataVersion = 1, items = { test = item }, equippedByCharacter = {} }
assert(opt:Apply(data, hero, hero.characterId, "test", 1, "opt-fixture").mutated)
local projected = _EquipmentCatalogLogic:ProjectCurrentItem(item)
local repeated = _EquipmentCatalogLogic:ProjectCurrentItem(projected)
assert(math.abs(projected.bonuses.attack - item.bonuses.attack * 1.1) < 0.00001)
assert(projected.bonuses.attack == repeated.bonuses.attack)
assert(support:BuildApplyEquip(data, hero, hero.characterId, "test", 2, "equip-fixture").ok)
assert(support:BuildApplyUnequip(data, hero, hero.characterId, "WEAPON", 3, "remove-fixture").ok)
data = _HttpService:JSONDecode(_HttpService:JSONEncode(data))
assert(data.items.test.optimizedCharacterId == hero.characterId)
assert(data.items.test.boundCharacterId == "")
assert(support:BuildSimulateEquip(data, other, other.characterId, "test").code == "ITEM_OPTIMIZED_TO_OTHER")
assert(support:BuildApplyEquip(data, hero, hero.characterId, "test", 4, "reequip-fixture").ok)
assert(opt:Apply(data, hero, hero.characterId, "test", 1, "opt-fixture").mutated == false)
local ring = _EquipmentCatalogLogic:BuildInventoryItem("ring-fixture", "ac_ration_pouch", false)
ring.optimizedCharacterId = hero.characterId
local ringProjected = _EquipmentCatalogLogic:ProjectCurrentItem(ring)
assert(ringProjected.bonuses.optimizationMaxHpBp == 1000)
assert(ringProjected.bonuses.maxHp == ring.bonuses.maxHp)
local stats = { str = 10, agi = 10, int = 10, vit = 10, sense = 10, luck = 10 }
local make = function() return { stats = _MasterDataValueLogic:CopyValue(stats), uniqueSkillId = "", uniqueSkillLevel = 1 } end
local plain = _CharacterDataSupportLogic:FinalizeCombatantCombatStats(hero, make(), { maxHp = 100 }, {}, 100, 10000, 10000)
local boosted = _CharacterDataSupportLogic:FinalizeCombatantCombatStats(hero, make(), { maxHp = 100, optimizationMaxHpBp = 1000 }, {}, 100, 10000, 10000)
assert(boosted.maxHp == math.floor(plain.maxHp * 11000 / 10000))
assert(boosted.attack == plain.attack and boosted.magic == plain.magic)
log("OPTIMIZATION_SERVER_PASS attack=" .. projected.bonuses.attack .. " repeated=" .. repeated.bonuses.attack
    .. " hpBefore=" .. plain.maxHp .. " hpAfter=" .. boosted.maxHp .. " ownerPreserved=true otherBlocked=true")
