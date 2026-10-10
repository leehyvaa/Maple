"""Existing 10x5 unique combat stays deterministic, and a new family can reuse it."""
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import combat_evolution_deadline_regression as evolution
import mlua_test_harness as harness

FAMILIES = ["vitality", "bulwark", "flurry", "ignition", "frost", "lightning", "venom", "shadow", "gravity", "resonance"]
CHECKPOINT_MODES = {"vitality": "cast", "bulwark": "cast", "flurry": "hit",
                    "ignition": "hit", "frost": "hit", "lightning": "hit",
                    "venom": "hit", "shadow": "mark", "gravity": "cast", "resonance": "hit"}


def checkpoint_mode(family, stage):
    """Same arming checkpoint the 10x5 digest uses. Shadow 1-3 has no mark yet."""
    if family == "shadow" and stage < 4:
        return "cast"
    return CHECKPOINT_MODES[family]
IDENTITY_CUE_KEYS = {"skillId", "familyId", "visualSkillId", "rootActionId"}
BASELINE = json.loads((Path(__file__).resolve().parents[2] / "fixtures/unique_behavior_14a6978f.json").read_text(encoding="utf-8"))


def behavior_view(observation):
    units = []
    for unit in observation["units"]:
        units.append({key: unit[key] for key in (
            "hp", "maxHp", "mp", "maxMp", "haste", "stealth", "weaken", "healReduction", "slow", "pressure")})
    cues = []
    haste_owners = {cue.get('sourceId') for cue in observation['cues']
                    if cue.get('type') == 'UNIQUE_EFFECT' and cue.get('eventKind') == 'HASTE'}
    for cue in observation["cues"]:
        if (cue.get('type') == 'UNIQUE_EFFECT' and cue.get('eventKind') == 'PASSIVE_START'
                and cue.get('sourceId') in haste_owners):
            # Historical global visual throttling suppressed this startup marker after HASTE.
            # Arithmetic comparisons ignore that extra icon; full interpreter comparisons keep it.
            continue
        cues.append({key: value for key, value in cue.items() if key not in IDENTITY_CUE_KEYS})
    return {"units": units, "cues": cues, "rngDrawIndex": observation["rngDrawIndex"]}


def canonical_behavior_numbers(value):
    """Lua/JSON ports may spell whole MP as 1 or 1.0; preserve every numeric value."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {key: canonical_behavior_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [canonical_behavior_numbers(item) for item in value]
    return value


# STEP_MS is 50, so one second is 20 ticks. 241 matches the expiry window that
# already reaches owned DoT, marks, slow, and combo deadlines past tick 2.
LONG_WINDOW = 241
BASELINE_COMMIT = "14a6978f5a1b0b3f6cddf068bacc7ae85f839d1d"
REPO = Path(__file__).resolve().parents[4]
_METHOD = re.compile(r"^\tmethod\s+\w+\s+(\w+)\((.*?)\)\s*\n(.*?)^\tend\s*$", re.M | re.S)
_ASSIGN = re.compile(
    r"([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\])*)\s*([+*/-])=\s*([^\n]+)")
HISTORICAL_SOURCES = {
    "UniqueSkillEvolutionCombatLogic": "RootDesk/MyDesk/Combat/Domain/UniqueSkillEvolutionCombatLogic.mlua",
    "UniqueSkillEvolutionCatalogLogic": "RootDesk/MyDesk/Skill/Catalog/UniqueSkillEvolutionCatalogLogic.mlua",
}


def historical_source(path):
    """Read one baseline blob. This does not check out or touch the working tree."""
    return subprocess.check_output(
        ["git", "show", "%s:%s" % (BASELINE_COMMIT, path)], cwd=str(REPO)).decode("utf-8-sig")


def bind_historical_class(lua, name, text):
    """Compile a git blob with the same method lowering the host harness uses."""
    obj = lua.table_from({"_T": lua.table()})
    lua.globals()["_" + name] = obj
    for field, expression in harness.property_initializers(text):
        obj[field] = lua.eval(expression.strip())
    bound = 0
    for method, params, body in _METHOD.findall(text):
        names = [item.strip().split()[-1] for item in params.split(",") if item.strip()]

        def assignment(match):
            lhs, op, rhs = match.groups()
            expression, sep, comment = rhs.partition("--")
            ending = ""
            if expression.rstrip().endswith(" end"):
                expression = expression.rstrip()[:-4]
                ending = " end"
            following = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)(\s+[A-Za-z_]\w*\s*=\s*[^=].*)", expression)
            if following:
                expression = following.group(1)
                ending = following.group(2) + ending
            return lhs + " = " + lhs + " " + op + " (" + expression.rstrip() + ")" + ending + (" --" + comment if sep else "")

        body = harness.lower_continue(_ASSIGN.sub(assignment, body))
        try:
            obj[method] = lua.eval("function(self" + (", " + ", ".join(names) if names else "") + ")\n" + body + "\nend")
        except Exception as exc:
            raise AssertionError(name + ":" + method + ": " + str(exc)) from exc
        bound += 1
    if bound == 0:
        raise AssertionError(name + ": no methods compiled from " + BASELINE_COMMIT)
    return obj


def install_baseline_unique_skills(lua):
    for name, path in HISTORICAL_SOURCES.items():
        bind_historical_class(lua, name, historical_source(path))
    loaded = lua.eval("function() return _UniqueSkillEvolutionCatalogLogic:EnsureLoaded() end")()
    if loaded is not True:
        raise AssertionError("baseline UniqueSkillEvolutionCatalogLogic rejected the current 50-row table")


def vitality_battle_view(lua, observation):
    """Damage, healing, HP/MP, RNG, targets, ticks, inheritance, and contribution."""
    observation = {**observation, 'cues': [cue for cue in observation['cues']
                   if cue.get('type') not in {'STACK_PROC', 'INSPECTION'}]}
    metrics = interpreter_metrics(observation)
    side = json.loads(lua.eval("""function()
        local rows = {}
        for _, unit in ipairs(units) do
            table.insert(rows, {id=unit.id, threat=unit.threat or 0,
                damageDealt=unit.damageDealt or 0, damageTaken=unit.damageTaken or 0,
                healingDone=unit.healingDone or 0, prevented=unit.prevented or 0,
                hasLedger=unit.contributionLedger ~= nil})
        end
        return _HttpService:JSONEncode({units=rows, rngState=rng.state, drawIndex=rng.drawIndex})
    end""")())
    return {
        "damage": metrics["damage"],
        "heal": metrics["heal"],
        "hp": metrics["hp"],
        "mp": metrics["mp"],
        "rngDrawIndex": side["drawIndex"],
        "rngState": side["rngState"],
        "ticks": metrics["ticks"],
        "targets": [(cue.get("tick"), cue.get("sourceId"), cue.get("targetId"), cue.get("unitId"))
                    for cue in observation["cues"]],
        "inherited": inherited_skill_output(lua),
        "contribution": side["units"],
    }


def interpreter_metrics(observation):
    """HP/MP/RNG plus every cue tick, damage, and heal the interpreter emitted."""
    damage, heal, ticks, cues = [], [], [], []
    for cue in observation["cues"]:
        ticks.append(cue.get("tick"))
        cues.append(tuple(sorted((key, cue.get(key)) for key in cue)))
        if cue.get("type") == "DAMAGE":
            damage.append((cue.get("tick"), cue.get("amount"), cue.get("sourceId"), cue.get("targetId")))
        elif cue.get("type") == "HEAL":
            heal.append((cue.get("tick"), cue.get("amount"), cue.get("sourceId"), cue.get("targetId")))
    return {
        "hp": [(unit["id"], unit["hp"]) for unit in observation["units"]],
        "mp": [(unit["id"], unit["mp"], unit["maxMp"]) for unit in observation["units"]],
        "rngDrawIndex": observation["rngDrawIndex"],
        "damage": damage,
        "heal": heal,
        "ticks": ticks,
        "cues": cues,
    }


def inherited_skill_output(lua):
    """BeginAction copies these onto the resolving skill. Cast-only checkpoints never call it."""
    return lua.eval("""function()
        local skill = first ~= nil and first.resolvingSkill or nil
        if skill == nil or skill.evolutionRoot == nil then return '' end
        local function flat(value)
            if type(value) ~= 'table' then return tostring(value) end
            local parts = {}
            for key, item in pairs(value) do table.insert(parts, tostring(key) .. ':' .. flat(item)) end
            table.sort(parts)
            return '{' .. table.concat(parts, ',') .. '}'
        end
        local actions = {}
        if skill.evolutionActions ~= nil then
            for key, action in pairs(skill.evolutionActions) do
                table.insert(actions, tostring(key) .. '=' .. tostring(action.evolutionRoot or ''))
            end
            table.sort(actions)
        end
        return table.concat({
            tostring(skill.evolutionRoot or ''),
            tostring(skill.evolutionAmbush == true),
            tostring(skill.evolutionBoostBp or 0),
            tostring(skill.evolutionReplayBp or 0),
            flat(skill.evolutionOffense),
            table.concat(actions, '|'),
        }, ',')
    end""")()


class UniqueBehaviorExtension(unittest.TestCase):
    def setUp(self):
        self.host = evolution.CombatEvolutionDeadlineRegression("test_vitality_delivers_all_five_regeneration_pulses_on_time")
        self.host.setUp()
        self.lua = self.host.lua
        self.run_checkpoint = self.host.run_checkpoint

    def test_all_fifty_stages_without_opening_mana_match_baseline_commit_over_241_ticks(self):
        # Baseline bodies are git show of 14a6978f, not a checkout:
        # UniqueSkillEvolutionCombatLogic.mlua and UniqueSkillEvolutionCatalogLogic.mlua.
        # The new optional capstone initial MP is intentionally absent in this
        # legacy-input equivalence check. Actual current rows, including opening
        # MP, retain the full repeated-execution test below and their own tests.
        self.lua.execute("""
            for _, rule in pairs(_UniqueSkillEvolutionCatalogLogic.Stages) do
                rule.parameters.openingMp = nil
            end
        """)
        current = {}
        for family in FAMILIES:
            for stage in range(1, 6):
                observed = self.run_checkpoint(family, stage, checkpoint_mode(family, stage), LONG_WINDOW, True)
                current[(family, stage)] = vitality_battle_view(self.lua, observed)
        baseline = evolution.CombatEvolutionDeadlineRegression(
            "test_vitality_delivers_all_five_regeneration_pulses_on_time")
        baseline.setUp()
        install_baseline_unique_skills(baseline.lua)
        baseline.lua.execute("""
            for _, rule in pairs(_UniqueSkillEvolutionCatalogLogic.Stages) do
                rule.parameters.openingMp = nil
            end
        """)
        mismatches = []
        for family in FAMILIES:
            for stage in range(1, 6):
                observed = baseline.run_checkpoint(family, stage, checkpoint_mode(family, stage), LONG_WINDOW, True)
                baseline_view = vitality_battle_view(baseline.lua, observed)
                if current[(family, stage)] != baseline_view:
                    mismatches.append((family, stage, checkpoint_mode(family, stage)))
        self.assertEqual(len(current), 50)
        self.assertEqual(mismatches, [])

    def test_all_fifty_shipped_stages_repeat_the_same_combat_result(self):
        for family in FAMILIES:
            for stage in range(1, 6):
                with self.subTest(family=family, stage=stage):
                    mode = checkpoint_mode(family, stage)
                    first = self.run_checkpoint(family, stage, mode, 2, True)
                    second = self.run_checkpoint(family, stage, mode, 2, True)
                    self.assertEqual(behavior_view(first), behavior_view(second))
                    self.assertEqual(interpreter_metrics(first), interpreter_metrics(second))
                    # Current tuned inputs keep full short/long deterministic
                    # checks. Frozen historic outputs are checked separately on
                    # their ORIGINAL parameters, not rewritten to fit new tuning.
                    longer = self.run_checkpoint(family, stage, mode, LONG_WINDOW, True)
                    inherited = inherited_skill_output(self.lua)
                    repeated = self.run_checkpoint(family, stage, mode, LONG_WINDOW, True)
                    repeated_inherited = inherited_skill_output(self.lua)
                    self.assertEqual(behavior_view(longer), behavior_view(repeated))
                    metrics = interpreter_metrics(longer)
                    self.assertEqual(metrics, interpreter_metrics(repeated))
                    self.assertEqual(inherited, repeated_inherited)
                    if mode in ("hit", "mark", "replay"):
                        self.assertIn("unique_v2_%s_s%s" % (family, stage), inherited)
                    else:
                        self.assertEqual(inherited, "")
                    periodic = [tick for tick in metrics["ticks"] if tick is not None and tick > 2]
                    if family in ("ignition", "venom") or (family == "vitality" and stage >= 2):
                        self.assertTrue(periodic, (family, stage))

    def test_original_parameters_still_match_all_forty_historical_stage_digests(self):
        original = list(csv.DictReader(io.StringIO(historical_source(
            "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv"))))
        original = [row for row in original if int(row["stage"]) <= 4]
        self.assertEqual(len(original), 40)
        # In-memory historical input only. Neither the production CSV nor the
        # frozen digest fixture is changed. Current inputs run in the other tests.
        catalog = self.lua.globals()._UniqueSkillEvolutionCatalogLogic
        for row in original:
            rule = catalog.Stages[row["stageSkillId"]]
            self.assertIsNotNone(rule)
            rule.parameters = self.lua.table_from(json.loads(row["parametersJson"]), recursive=True)
        for row in original:
            family, stage = row["familyId"], int(row["stage"])
            with self.subTest(family=family, stage=stage):
                observed = self.run_checkpoint(family, stage, checkpoint_mode(family, stage), 2, True)
                canonical = json.dumps(canonical_behavior_numbers(behavior_view(observed)), sort_keys=True, separators=(",", ":"))
                self.assertEqual(hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                                 BASELINE["digests"][family][stage - 1])

    def test_current_catalog_is_still_the_shipped_ten_by_five(self):
        catalog = Path(__file__).resolve().parents[4] / "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv"
        with catalog.open(encoding="utf-8-sig", newline="") as stream:
            shipped = list(csv.DictReader(stream))
        by_family = {}
        for row in shipped:
            by_family.setdefault(row["familyId"], []).append(int(row["stage"]))
            self.assertEqual(row["behaviorKey"], row["familyId"])
            self.assertEqual(row["stageSkillId"], "unique_v2_%s_s%s" % (row["familyId"], row["stage"]))
            self.assertEqual(row["generationEnabled"], "true")
        self.assertEqual(set(by_family), set(FAMILIES))
        self.assertTrue(all(stages == [1, 2, 3, 4, 5] for stages in (
            sorted(by_family[family]) for family in FAMILIES)))
        self.assertEqual(len(shipped), 50)

    def test_reused_behavior_matches_vitality_and_keeps_a_separate_state(self):
        original = self.run_checkpoint("vitality", 1, "cast", 2, True)
        self.lua.execute("""
            local source = _UniqueSkillEvolutionCatalogLogic:Get('unique_v2_vitality', 1)
            local rule = _HttpService:JSONDecode(_HttpService:JSONEncode(source))
            rule.family = 'fixturevitality'
            rule.id = 'fixturevitality'
            rule.stageSkillId = 'unique_v2_fixturevitality_s1'
            setupDuel('PARTY', 1000)
            visitedTicks = {}
            first.hp = 400
            second.hp, second.maxHp = 10000, 10000
            third = makeUnit('THIRD', 'MONSTER', 28, 3, 10000)
            table.insert(units, third)
            second.controlImmune, third.controlImmune = true, true
            first.evolutions = {}
            first.evolutionCastCursor = 1
            _UniqueSkillEvolutionCombatLogic:AddState(first, rule)
            first.evolution = first.evolutions[1]
            first.uniqueCombatRule = rule
            first.uniquePassive = rule.activationMode == 'PASSIVE'
            first.maxMp = 3
            first.mp = 0
            first.rangeCells = 3
            _UniqueSkillEvolutionCombatLogic:Cast(evolutionContext(0), second)
            _HeadlessCombatLogic.NormalMaxTicks = 2
            for _, unit in ipairs(units) do
                unit.state = 'STUNNED'
                unit.statuses.STUN = {id='STUN',expireTick=3,tickInterval=0,nextTick=3,amount=0,sourceId='checkpoint'}
            end
        """)
        self.lua.globals().advanceEvolution(2, True)
        reused = json.loads(self.lua.globals().evolutionObservation())
        self.assertEqual(behavior_view(original), behavior_view(reused))
        family_ids = [cue.get("familyId") for cue in reused["cues"] if cue.get("familyId")]
        self.assertIn("fixturevitality", family_ids)
        self.assertNotIn("vitality", family_ids)
        isolated = self.lua.eval("""function()
            local native = _UniqueSkillEvolutionCatalogLogic:Get('unique_v2_vitality', 1)
            local copy = _HttpService:JSONDecode(_HttpService:JSONEncode(native))
            copy.family = 'fixturevitality'
            copy.stageSkillId = 'unique_v2_fixturevitality_s1'
            setupDuel('PARTY', 1000)
            first.evolutions = {}
            _UniqueSkillEvolutionCombatLogic:AddState(first, native)
            _UniqueSkillEvolutionCombatLogic:AddState(first, copy)
            first.evolutions[1].cooldown = 40
            first.evolutions[1].owned[second.id] = {stacks = 2}
            local other = first.evolutions[2]
            return {first.evolutions[1].key, other.key, other.cooldown, other.owned[second.id] == nil,
                first.evolutions[1].rule.family, other.rule.behaviorKey}
        end""")()
        values = list(isolated.values())
        self.assertEqual(values[0], "unique_v2_vitality_s1")
        self.assertEqual(values[1], "unique_v2_fixturevitality_s1")
        self.assertEqual(values[2], 0)
        self.assertEqual(values[3], True)
        self.assertEqual(values[4], "vitality")
        self.assertEqual(values[5], "vitality")


if __name__ == "__main__":
    unittest.main(verbosity=2)
