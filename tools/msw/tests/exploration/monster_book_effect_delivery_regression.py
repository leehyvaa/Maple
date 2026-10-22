"""Every monster bookSkillId (plus hidden/dimensional tier skills) reach HeadlessCombatEffectLogic as the shared skillbook definition.

Every current MonsterFullData row also runs once at seed 12345 with the same synthetic party:
patternsJson without bookSkillId, then its representative book or authored boss tier loadout,
both through RunBattleTickLoop.
Thirteen passives do not cast. Their installed passive effects are counted instead.
Native data access is a host port. This is not a Maker build or play result.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mlua_test_harness import ROOT
import gameplay_domain_review_combat_range_regression as combat


def _catalog_counts():
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/MonsterFullData.csv").open(encoding="utf-8-sig", newline="") as stream:
        monster_count = sum(1 for _ in csv.DictReader(stream))
    representative = [r for r in rows if r["skillId"] == "skill_monster_" + r["monsterId"]]
    return {
        "skills": len(rows),
        "active": sum(1 for r in rows if r["kind"] == "ACTIVE"),
        "passive": sum(1 for r in rows if r["kind"] == "PASSIVE"),
        "monsters": monster_count,
        "rep_active": sum(1 for r in representative if r["kind"] == "ACTIVE"),
        "rep_passive": sum(1 for r in representative if r["kind"] == "PASSIVE"),
    }


COUNTS = _catalog_counts()


class MonsterBookEffectDeliveryRegression(unittest.TestCase):
    def setUp(self):
        self.host = combat.GameplayDomainReviewCombatLivenessRegression(
            "test_surviving_later_unit_still_resolves_its_attack")
        self.host.setUp()
        self.h = self.host.h
        self.rows = {}

        def table(_, name):
            if name not in self.rows:
                path = ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")
                if not path.exists():
                    return None
                with path.open(encoding="utf-8-sig", newline="") as stream:
                    self.rows[name] = list(csv.DictReader(stream))
            rows = self.rows[name]
            return self.h.lua.table_from({
                "GetRowCount": lambda _, count=len(rows): count,
                "GetCell": lambda _, index, key, data=rows: data[index - 1].get(key, ""),
            })

        self.h.lua.globals()._DataService = self.h.lua.table_from({"GetTable": table})
        for name in ("MonsterSkillCatalogLogic", "CombatSkillCatalogLogic", "MonsterSkillV2CombatLogic",
                     "UniqueSkillEvolutionCatalogLogic"):
            self.h.load_class(name)
        self.h.classes.pop("HeadlessCombatUnitTargetLogic")
        self.h.load_class("HeadlessCombatUnitTargetLogic", only={
            "ResolveMonsterBookLoadout", "AppendBossExtraSkill", "BuildBossTierLoadout", "AppendMonsterUnits", "PickByRule", "SelectTarget", "GetUnitById"})
        self.h.lua.execute("""
            _MonsterSkillCatalogLogic.IsServer = function() return true end
            _SkillDefinitionCatalogLogic.GetSkill = function(self, id)
                return _MonsterSkillCatalogLogic:Get(id)
            end
            -- a68c9f651: owned slot reads resolve the same current definition as GetSkill.
            _SkillDefinitionCatalogLogic.GetOwnedSkill = function(self, id)
                return _MonsterSkillCatalogLogic:Get(id)
            end
            _SkillGrowthRuleCatalogLogic = {GetDefaults=function()
                return {active_cast_sec=.2, active_recovery_sec=.3}
            end}
            _HeadlessCombatLoadoutCatalogLogic = {BuildMonsterBasicSkill=function()
                return {id='BASIC', targetRule='NEAREST', cooldownTicks=20, windupTicks=1,
                    recoveryTicks=1, tags={}, effect={kind='DAMAGE', damageType='PHYSICAL', coefficientBp=10000}}
            end}
            local apply = _HeadlessCombatEffectLogic.ApplyEffect
            delivered = {}
            _HeadlessCombatEffectLogic.ApplyEffect = function(self, effectContext)
                local effect = effectContext.effect or {}
                local parameters = effect.parameters or {}
                if effect.kind == 'MONSTER_STRIKE' then
                    table.insert(delivered, {kind=effect.kind, skillId=effect.skillId or '',
                        coefficientBp=parameters.coefficientBp or -1, damageType=parameters.damageType or '',
                        hits=parameters.hits or -1})
                end
                return apply(self, effectContext)
            end
            function initializeBookBattleUnits(units)
                -- These focused fixtures bypass InitializeBattleState; run its authored unit setup.
                for _, unit in ipairs(units) do
                    _MonsterSkillV2CombatLogic:Initialize(unit)
                    _PlacementCombatManaLogic:Initialize(unit)
                end
            end
            function deliver(bookId, monsterId)
                delivered = {}
                local party = makeUnit('FIRST', 'PARTY', 19, 1, 100000)
                party.positionMilli = 2500
                party.cell = nil
                -- Graded tier skills ride on the boss's representative book through bossSkillIds.
                local tier = bookId ~= 'skill_monster_' .. monsterId
                local spec = {id='M01', monsterId=monsterId, bookSkillId=tier and ('skill_monster_' .. monsterId) or bookId,
                    bossSkillIds=tier and {bookId} or nil, maxHp=100000, attack=100,
                    magic=100, positionMilli=2000, rangeMilli=5000, rangeCells=3}
                local units = {}
                assert(_HeadlessCombatUnitTargetLogic:AppendMonsterUnits(units, {monsters={spec}},
                    'MONSTER', 1000, 500, 10000), bookId)
                local monster = units[1]
                initializeBookBattleUnits({monster, party})
                monster.state = 'WINDUP'
                monster.stateUntil = 1
                monster.pendingSkill = monster.skill
                monster.pendingTargetId = party.id
                _HeadlessCombatResultLogic:ResetCueBudget()
                local battleUnits, projectiles, cues = {monster, party}, {}, {}
                local rng, coverage = {state=12345, drawIndex=0}, {}
                _HeadlessCombatActionLogic:StepUnits({monster}, battleUnits, projectiles, cues, 1,
                    rng, coverage)
                -- A projectile delivers its shared strike at impact, not at launch.
                local landingTick = 1
                for _, projectile in ipairs(projectiles) do
                    landingTick = math.max(landingTick, projectile.landingTick)
                end
                _HeadlessCombatEffectLogic:LandProjectiles(battleUnits, projectiles, cues, landingTick,
                    rng, coverage)
                return delivered[1]
            end
        """)

    def test_every_book_skill_uses_the_shared_catalog_definition_at_effect_logic(self):
        self.h.lua.globals().COUNTS = self.h.lua.table_from(COUNTS)
        self.h.lua.execute("""
            local ids = _MonsterSkillCatalogLogic:GetIds()
            assert(#ids == COUNTS.skills, #ids)
            local active, passive = 0, 0
            for _, id in ipairs(ids) do
                local book = _MonsterSkillCatalogLogic:Get(id)
                local equipped = _CombatSkillCatalogLogic:GetHeadlessSkill(id)
                if book.kind == 'PASSIVE' then
                    passive = passive + 1
                    assert(equipped == nil, id)
                else
                    active = active + 1
                    assert(equipped ~= nil and equipped.effect.kind == 'MONSTER_STRIKE', id)
                    assert(equipped.effect.skillId == id, id)
                    local arrived = deliver(id, book.monsterId)
                    assert(arrived ~= nil, id)
                    assert(arrived.kind == 'MONSTER_STRIKE' and arrived.skillId == id, id)
                    assert(arrived.coefficientBp == equipped.effect.parameters.coefficientBp, id)
                    assert(arrived.damageType == equipped.effect.parameters.damageType, id)
                    assert(arrived.hits == equipped.effect.parameters.hits, id)
                end
            end
            assert(active == COUNTS.active and passive == COUNTS.passive, active .. '+' .. passive)
        """)

    def test_orange_mushroom_leap_and_shared_book_share_one_seeded_battle(self):
        self.h.load_class("HeadlessCombatEngagementLogic")
        self.h.load_class("DungeonCombatCatalogLogic", only={
            "BuildCanonicalMonsterSkill", "BuildCanonicalMonsterEffect", "BuildCanonicalDamageEffect",
            "MapMonsterSelector"})
        report = self.h.lua.eval("""function()
            _CombatRuntimeCatalogLogic.EnsureLoaded = function() return true end
            if (_HeadlessCombatLogic.NormalMaxTicks or 0) < 1 then
                _HeadlessCombatLogic.NormalMaxTicks = _CombatRuntimeCatalogLogic:GetInteger('NORMAL_MAX_TICKS')
            end
            local definition = {monsterId='mon_orange_mushroom', damageType='PHYSICAL',
                basicAttack={selector='NEAREST_ENEMY'},
                patterns={{id='leap', selector='NEAREST_ENEMY', cooldown_sec=7, hit_type='SINGLE',
                    max_targets=1, effects={{op='DAMAGE', multiplier=1.3}}}}}
            local legacySkill = _DungeonCombatCatalogLogic:BuildCanonicalMonsterSkill(definition, 12345)
            local function fight(spec)
                local party = makeUnit('FIRST', 'PARTY', 19, 1, 2000)
                party.positionMilli = 2500
                local units = {}
                assert(_HeadlessCombatUnitTargetLogic:AppendMonsterUnits(units, {monsters={spec}},
                    'MONSTER', 1000, 500, 10000), spec.monsterId)
                local monster = units[1]
                monster.cell = monster.cell or 20
                local point = _PlacementCombatGridLogic:Cell(monster.cell)
                monster.gridQ, monster.gridR = point.q, point.r
                local battleUnits = {party, monster}
                initializeBookBattleUnits(battleUnits)
                party.mp, party.maxMp = 100, 100
                local cues, rng = {}, {state=12345, drawIndex=0}
                local outcome = _HeadlessCombatLogic:RunBattleTickLoop({units=battleUnits, cues=cues,
                    projectiles={}, coverage={}, rng=rng, encounter={kind='NORMAL'}})
                local hits, uses = 0, 0
                local skillId = (monster.skill and monster.skill.id) or ''
                for _, cue in ipairs(cues) do
                    if cue.type == 'DAMAGE' and cue.targetId == party.id then hits = hits + 1 end
                    if cue.skillId == skillId or (cue.effectSkillId == skillId) then uses = uses + 1 end
                end
                return {winner=outcome.winner, hits=hits, hp=party.hp, mp=party.mp or 0,
                    rng=rng.drawIndex, uses=uses, skillId=skillId}
            end
            local legacy = fight({id='M01', monsterId='mon_orange_mushroom', maxHp=190, attack=22, magic=22,
                positionMilli=2000, rangeMilli=5000, rangeCells=3, skill=legacySkill, skills={legacySkill}})
            local shared = fight({id='M01', monsterId='mon_orange_mushroom',
                bookSkillId='skill_monster_mon_orange_mushroom', maxHp=190, attack=22, magic=22,
                positionMilli=2000, rangeMilli=5000, rangeCells=3})
            return {legacy=legacy, shared=shared}
        end""")()
        legacy = {key: report["legacy"][key] for key in report["legacy"]}
        shared = {key: report["shared"][key] for key in report["shared"]}
        self.assertNotEqual(legacy["skillId"], "")
        self.assertEqual(shared["skillId"], "skill_monster_mon_orange_mushroom")
        print("MON07_ORANGE legacy=%s shared=%s" % (legacy, shared))

    def test_all_legacy_patterns_versus_book_on_the_same_seed(self):
        self.h.load_class("HeadlessCombatEngagementLogic")
        self.h.load_class("MasterDataValueLogic", only={"OptionalNumber"})
        # The reused liveness fixture installs a numeric-only global catalog port.
        # Reconnect the authored repository object after loading its actual methods.
        self.h.lua.globals()._CombatDefinitionRepositoryLogic = self.h.load_class("CombatDefinitionRepositoryLogic", only={
            "EnsureLoaded", "GetCombatInteger", "GetCombatSkill", "LoadCombatRules",
            "LoadCombatSkills", "LoadCombatEncounters", "LoadCombatEffectNodes",
            "BuildCombatEffectNode"})
        self.h.load_class("DungeonCombatCatalogLogic")
        self.h.load_class("BossSkillLoadoutPolicyLogic", only={"ResolveTierSkills"})
        catalog = ROOT / "RootDesk/MyDesk/Data/Catalogs"
        with (catalog / "MonsterSkillData.csv").open(encoding="utf-8-sig", newline="") as stream:
            # Representative book only: hidden/dimensional bosses also own graded tier rows.
            skill_rows = list(csv.DictReader(stream))
            skills = {row["monsterId"]: row for row in skill_rows
                      if row["skillId"] == "skill_monster_" + row["monsterId"]}
            skills_by_id = {row["skillId"]: row for row in skill_rows}
        with (catalog / "MonsterFullData.csv").open(encoding="utf-8-sig", newline="") as stream:
            full_rows = list(csv.DictReader(stream))
        monsters = {}
        for row in full_rows:
            monster_id = row["monsterId"]
            skill = skills.get(monster_id)
            tier_skill_ids = []
            if skill is None:
                policy = self.h.lua.globals()._BossSkillLoadoutPolicyLogic
                tiers = policy.ResolveTierSkills(policy, monster_id, 4)
                tier_skill_ids = [tiers[index]["skillId"] for index in range(1, len(tiers) + 1)]
                self.assertTrue(tier_skill_ids, monster_id)
                skill = skills_by_id[tier_skill_ids[0]]
                self.assertEqual(skill["kind"], "ACTIVE", monster_id)
            monsters[monster_id] = {
                "monsterId": monster_id,
                "kind": skill["kind"],
                "bookSkillId": "skill_monster_" + monster_id,
                "bossSkillIds": tier_skill_ids,
                "expectedSkillId": skill["skillId"],
                "hp": int(row["hp"]),
                "attack": int(row["attack"]),
                "damageType": row["damageType"],
                "patterns": json.loads(row["patternsJson"] or "[]"),
                "basicAttack": json.loads(row["basicAttackJson"] or "{}"),
            }
        self.assertEqual(len(monsters), COUNTS["monsters"])
        self.h.lua.globals().monsterRows = self.h.lua.table_from(monsters, recursive=True)
        report = self.h.lua.eval("""function()
            _MasterDataValueLogic.CopyValue = function(_, value) return copy(value) end
            _CombatRuntimeCatalogLogic.EnsureLoaded = function() return true end
            if (_HeadlessCombatLogic.NormalMaxTicks or 0) < 1 then
                _HeadlessCombatLogic.NormalMaxTicks = _CombatRuntimeCatalogLogic:GetInteger('NORMAL_MAX_TICKS')
            end
            local function fight(spec)
                local party = makeUnit('FIRST', 'PARTY', 19, 1, 2000)
                party.positionMilli = 2500
                local units = {}
                local appended = _HeadlessCombatUnitTargetLogic:AppendMonsterUnits(units, {monsters={spec}},
                    'MONSTER', 1000, 500, 10000)
                if appended ~= true then return {ok=false, skillId=''} end
                local monster = units[1]
                monster.cell = monster.cell or 20
                local point = _PlacementCombatGridLogic:Cell(monster.cell)
                monster.gridQ, monster.gridR = point.q, point.r
                local cues, rng = {}, {state=12345, drawIndex=0}
                local battleUnits = {party, monster}
                initializeBookBattleUnits(battleUnits)
                party.mp, party.maxMp = 100, 100
                local outcome = _HeadlessCombatLogic:RunBattleTickLoop({units=battleUnits, cues=cues,
                    projectiles={}, coverage={}, rng=rng, encounter={kind='NORMAL'}})
                local hits, uses = 0, 0
                local skillId = (monster.skill and monster.skill.id) or ''
                for _, cue in ipairs(cues) do
                    if cue.type == 'DAMAGE' and cue.targetId == party.id then hits = hits + 1 end
                    if skillId ~= '' and (cue.skillId == skillId or cue.effectSkillId == skillId) then uses = uses + 1 end
                end
                local passives = monster.modifiers and monster.modifiers.monsterPassives or {}
                return {ok=true, winner=outcome.winner, hits=hits, hp=party.hp, mp=party.mp or 0,
                    rng=rng.drawIndex, uses=uses, skillId=skillId, passiveCount=#passives}
            end
            local rows = {}
            for monsterId, row in pairs(monsterRows) do
                local definition = {monsterId=monsterId, damageType=row.damageType,
                    basicAttack=row.basicAttack, patterns=row.patterns}
                local legacySkill = _DungeonCombatCatalogLogic:BuildCanonicalMonsterSkill(definition, 12345)
                local legacy = fight({id='M01', monsterId=monsterId, maxHp=row.hp, attack=row.attack,
                    magic=row.attack, positionMilli=2000, rangeMilli=5000, rangeCells=3,
                    skill=legacySkill, skills=legacySkill and {legacySkill} or {}})
                local shared = fight({id='M01', monsterId=monsterId, bookSkillId=row.bookSkillId,
                    bossSkillIds=#row.bossSkillIds > 0 and row.bossSkillIds or nil,
                    maxHp=row.hp, attack=row.attack, magic=row.attack, positionMilli=2000,
                    rangeMilli=5000, rangeCells=3})
                table.insert(rows, {monsterId=monsterId, kind=row.kind, expectedSkillId=row.expectedSkillId,
                    legacy=legacy, shared=shared})
            end
            return rows
        end""")()
        rows = list(report.values())
        self.assertEqual(len(rows), COUNTS["monsters"])
        differ = {field: 0 for field in ("winner", "hits", "hp", "mp", "rng", "uses", "skillId")}
        passive = active = passive_casts = passive_effects = 0
        for row in rows:
            legacy, shared = row["legacy"], row["shared"]
            self.assertTrue(legacy["ok"] and shared["ok"], row["monsterId"])
            for field in differ:
                if legacy[field] != shared[field]:
                    differ[field] += 1
            if row["kind"] == "PASSIVE":
                passive += 1
                self.assertEqual(shared["skillId"], "")
                self.assertEqual(shared["uses"], 0)
                passive_casts += shared["uses"]
                if shared["passiveCount"] > 0:
                    passive_effects += 1
            else:
                active += 1
                self.assertEqual(shared["skillId"], row["expectedSkillId"])
        self.assertEqual(passive, COUNTS["rep_passive"])
        self.assertEqual(active, COUNTS["monsters"] - COUNTS["rep_passive"])
        fields = ("winner", "hits", "hp", "mp", "rng", "uses", "skillId", "passiveCount")
        table = []
        for row in sorted(rows, key=lambda item: item["monsterId"]):
            table.append({
                "monsterId": row["monsterId"],
                "legacy": {field: row["legacy"][field] for field in fields},
                "shared": {field: row["shared"][field] for field in fields},
            })
        self.assertEqual(len(table), COUNTS["monsters"])
        print("MON07_ALL count=%s active=%s passive=%s passiveCasts=%s passiveEffects=%s differ=%s"
              % (len(table), active, passive, passive_casts, passive_effects, differ))
        print("MON07_ROWS " + json.dumps(table, separators=(",", ":")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
