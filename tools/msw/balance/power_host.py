"""Read-only character duels using authored mLua, with explicit PvP host adaptations.

No account, storage, rendering or Maker APIs are exercised. The mLua lowering is
shared with the project's existing host harness. This is not native MSW parity.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from pathlib import Path

from lupa.lua54 import LuaRuntime, lua_type
from tools.msw.mlua_test_harness import COMPOSITION_ROOTS, lower_compound_assignments, lower_continue, property_initializers


# Only faction-based *character capability* gates are widened. Enemy selection,
# winner evaluation, geometry and team membership must retain their source logic.
PVP_GATES = {
    "PlacementCombatManaLogic": ('unit.team == "PARTY"', 'unit.team ~= "PARTY"'),
    "UniqueSkillEvolutionCombatLogic": ('unit.team == "PARTY"', 'unit.team ~= "PARTY"'),
    "CombatManaStateLogic": ('unit.team ~= "PARTY"',),
    "HeadlessCombatEngagementLogic": ('source.team ~= "PARTY"',),
    "HeadlessCombatActionLogic": ('unit.team ~= "PARTY"',),
}


class PowerHost:
    def __init__(self, root: Path, *, verify_each_snapshot=True, gates=None):
        self.root = Path(root).resolve()
        self.verify_each_snapshot = verify_each_snapshot
        # PvE benches pass {} so monsters keep their authored capability gates.
        self.gates = PVP_GATES if gates is None else gates
        self.lua = LuaRuntime(unpack_returned_tuples=True, max_memory=256 * 1024 * 1024)
        self.paths = {}
        for path in (self.root / "RootDesk/MyDesk").rglob("*.mlua"):
            if path.stem in self.paths:
                raise ValueError(f"Duplicate script: {path.stem}")
            self.paths[path.stem] = path
        self.classes, self.inputs, self.adaptations, self.datasets = {}, {}, [], {}
        self.composition_sources = {}
        self.errors = []
        g = self.lua.globals()
        g.log = lambda *args: None
        g.log_warning = lambda *args: None
        g.log_error = lambda *args: self.errors.append(" ".join(map(str, args)))
        g.Environment = self.table({"IsPublishedPlay": lambda *_: False})
        g._DataService = self.table({"GetTable": self._dataset})
        g._HttpService = self.table({
            "JSONDecode": lambda _, raw: self.table(json.loads(raw)),
            "JSONEncode": lambda _, value: json.dumps(self.plain(value), ensure_ascii=False),
        })
        self.lua.execute("function isvalid(x) return x ~= nil end")
        # Missing engine services fail instead of receiving generic success stubs.
        g.hostLoad = self._global
        self.lua.execute('setmetatable(_G, {__index=function(_, key) return hostLoad(key) end})')

    def _read(self, path):
        raw = path.read_bytes()
        relative = path.relative_to(self.root).as_posix()
        sha = hashlib.sha256(raw).hexdigest()
        if relative in self.inputs and self.inputs[relative] != sha:
            raise ValueError(f"Input changed while running: {relative}")
        self.inputs[relative] = sha
        return raw.decode("utf-8-sig")

    def verify(self):
        for relative, sha in self.inputs.items():
            if hashlib.sha256((self.root / relative).read_bytes()).hexdigest() != sha:
                raise ValueError(f"Input changed while running: {relative}")
        if self.errors:
            raise RuntimeError("Authored log_error: " + " | ".join(self.errors[-8:]))

    def rows(self, name):
        path = self.root / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")
        return list(csv.DictReader(io.StringIO(self._read(path))))

    def _dataset(self, _, name):
        if name not in self.datasets:
            rows = self.rows(name)
            self.datasets[name] = self.table({
                "GetRowCount": lambda *_: len(rows),
                "GetCell": lambda _, row, key: rows[int(row)-1].get(key, ""),
            })
        return self.datasets[name]

    def table(self, value):
        return self.lua.table_from(value, recursive=True) if isinstance(value, (dict, list)) else value

    def plain(self, value):
        if lua_type(value) != "table":
            return value
        data = dict(value.items())
        if data and set(data) == set(range(1, len(data)+1)):
            return [self.plain(data[i]) for i in range(1, len(data)+1)]
        return {str(k): self.plain(v) for k, v in data.items()}

    def _global(self, key):
        if key.startswith("_") and key[1:] in self.paths:
            return self.load(key[1:])
        return None

    def load(self, name):
        if name in self.classes:
            return self.classes[name]
        text = self._read(self.paths[name])
        obj = self.table({"_T": {}, "IsServer": lambda *_: True, "IsClient": lambda *_: False})
        self.classes[name] = obj
        self.lua.globals()["_" + name] = obj
        for field, expression in property_initializers(text):
            obj[field] = self.lua.eval(expression)
        methods = {}
        pattern = r"^([ \t]+)method\s+\w+\s+(\w+)\((.*?)\)\s*\n(.*?)^\1end\s*$"
        for _, method, params, body in re.findall(pattern, text, re.M | re.S):
            methods[method] = (params, body)

        def get_method(_, method):
            if method not in methods:
                return None
            params, body = methods[method]
            for gate in self.gates.get(name, ()):
                count = body.count(gate)
                if count:
                    replacement = "true" if "==" in gate else "false"
                    body = body.replace(gate, replacement)
                    self.adaptations.append({"script": name, "method": method, "gate": gate, "count": count})
            names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
            body = lower_continue(lower_compound_assignments(body))
            fn = self.lua.eval("function(self" + (", " + ", ".join(names) if names else "") + ")\n" + body + "\nend")
            obj[method] = fn
            return fn

        self.lua.eval("function(obj, callback) setmetatable(obj, {__index=function(t,k) return callback(t,k) end}) end")(obj, get_method)
        # The host does not run world lifecycles; use the actual composition installer
        # when a lower service loads, just as mlua_test_harness does.
        for root_name in COMPOSITION_ROOTS:
            if root_name == name or root_name not in self.paths:
                continue
            if root_name not in self.composition_sources:
                self.composition_sources[root_name] = self._read(self.paths[root_name])
            installer = 'Install' + name + 'Ports'
            if re.search(r'^\s*method\s+void\s+' + installer + r'\(\)', self.composition_sources[root_name], re.M):
                composition = self.load(root_name)
                composition[installer](composition)
        return obj

    def call(self, name, method, *args):
        obj = self.load(name)
        fn = obj[method]
        if fn is None:
            raise ValueError(f"Missing authored method {name}.{method}")
        return fn(obj, *(self.table(v) for v in args))

    def snapshot(self, build):
        character = dict(build["character"])
        character["characterId"] = "analysis-character"
        items, slots = {}, {"weapon": "", "armor": "", "accessory": ""}
        for slot, template in build.get("equipment", {}).items():
            if slot not in slots:
                raise ValueError(f"Unknown equipment slot {slot}")
            item = self.call("EquipmentCatalogLogic", "BuildInventoryItem", slot, template, True)
            if item is None:
                raise ValueError(f"Unknown equipment {template}")
            if str(item.slot).lower() != slot:
                raise ValueError(f"Equipment slot mismatch: {slot}/{template}")
            item.boundCharacterId = character["characterId"]
            items[slot] = self.plain(item)
            slots[slot] = slot
        inventory_data = self.table({"items": items, "equippedByCharacter": {character["characterId"]: slots}})
        prototype = self.load("PlayerInventoryComponent")
        inventory = self.table({"GetData": lambda *_: inventory_data})
        self.lua.eval("function(t,p) setmetatable(t,{__index=p}) end")(inventory, prototype)
        result = self.call("CharacterDataSupportLogic", "BuildCombatantSnapshot",
                           {"characters": [character]}, character["characterId"], inventory)
        if result is None:
            raise ValueError("Authored character snapshot returned nil")
        if self.verify_each_snapshot:
            self.verify()
        return self.plain(result)

    def duel(self, left, right, seed, team_size=1, companions=None):
        """Symmetric character construction; production tick loop and result metrics.

        The optional 3v3 scenario replaces the first member of otherwise identical
        teams. It measures support interactions without pretending 1v1 is universal.
        """
        self.lua.globals().powerLeft = self.table(left)
        self.lua.globals().powerRight = self.table(right)
        self.lua.globals().powerSeed = seed
        self.lua.globals().powerTeamSize = team_size
        self.lua.globals().powerCompanions = self.table(companions) if companions is not None else None
        result = self.lua.execute('''
            local encounter = {kind="RIVAL", monsters={}}
            local function squad(focal)
                local members = {focal}
                for i=2,powerTeamSize do
                    -- Caller supplies the same background snapshot for both sides.
                    local support = _MasterDataValueLogic:CopyValue(
                        powerCompanions ~= nil and powerCompanions[i-1] or powerBackground)
                    support.characterId = "background-" .. tostring(i)
                    table.insert(members, support)
                end
                return members
            end
            local leftSquad, rightSquad = squad(powerLeft), squad(powerRight)
            local state = _HeadlessCombatLogic:InitializeBattleState(leftSquad, encounter, powerSeed)
            assert(state ~= nil and not state.invalid, "invalid duel state")
            local rightUnits = _HeadlessCombatUnitTargetLogic:BuildUnits(rightSquad, encounter)
            for i, unit in ipairs(rightUnits) do
                unit.id, unit.team, unit.stableIndex = "R0" .. tostring(i), "MONSTER", powerTeamSize+i
                -- These are character opponents, matching authored rival units.
                -- Monster-only EXECUTE/INTERRUPT must not treat them as mobs.
                unit.isRivalCharacter = true
                table.insert(state.units, unit)
            end
            _PlacementCombatGridLogic:InitializeUnits(state.units, leftSquad)
            for _,unit in ipairs(rightUnits) do
                _MonsterSkillCombatLogic:Initialize(unit)
                _PlacementCombatManaLogic:Initialize(unit)
            end
            local outcome = _HeadlessCombatLogic:RunBattleTickLoop(state)
            local result = {winner=outcome.winner, endTick=outcome.endTick,
                maxTicks=outcome.maxTicks, rngDraws=state.rng.drawIndex, units={}}
            local leftAlive, rightAlive = false, false
            for _,unit in ipairs(state.units) do
                if unit.alive and unit.hp>0 then
                    if unit.team=="PARTY" then leftAlive=true else rightAlive=true end
                end
                table.insert(result.units, {id=unit.id,team=unit.team,hp=unit.hp,maxHp=unit.maxHp,
                    damage=unit.damageDealt,healing=unit.healingDone,protection=unit.protectionDone,
                    casts=unit.manaSkillCasts or 0})
            end
            -- Source timeout policy favors MONSTER. Analysis scores unresolved
            -- and simultaneous elimination as draws, retaining the source winner.
            result.draw = (leftAlive and rightAlive) or (not leftAlive and not rightAlive)
            result.score = result.draw and 0.5 or (leftAlive and 1 or 0)
            return result
        ''')
        if self.errors:
            raise RuntimeError("Authored battle error: " + " | ".join(self.errors[-8:]))
        return self.plain(result)
