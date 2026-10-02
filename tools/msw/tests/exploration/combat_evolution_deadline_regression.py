"""Evolution deadlines must survive the authored battle loop's empty-tick skipping.

The native table service is a port backed by all 50 authored CSV rows. Catalog
validation, casts, hits, periodic effects, damage, healing and the skipping loop
execute production Lua. The reference advances the same production effect code
at every integer tick; it does not implement another combat formula.

Inputs are post-action checkpoints whose actors stay stunned for the observation
window. Control-immune opponents keep frost from replacing that checkpoint stun.
These bounded windows are not production battle limits or Maker execution.
"""
from __future__ import annotations

import csv
import json
import re
import unittest
from pathlib import Path

import gameplay_domain_review_combat_range_regression as combat


ROOT = Path(__file__).resolve().parents[4]


class CombatEvolutionDeadlineRegression(unittest.TestCase):
    def setUp(self):
        combat.GameplayDomainReviewCombatLivenessRegression.setUp(self)
        self.h.load_class("MonsterSkillCombatLogic")
        self.h.load_class("UniqueSkillEvolutionCatalogLogic")
        self.h.load_class("MasterDataValueLogic", {"CopyValue"})
        catalog = ROOT / "RootDesk/MyDesk/Data/Catalogs"
        with (catalog / "UniqueSkillEvolutionData.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        data_table = self.lua.table_from({
            "GetRowCount": lambda _: len(rows),
            "GetCell": lambda _, index, key: rows[index - 1][key],
        })
        previous = self.lua.globals()._DataService.GetTable
        self.lua.globals()._DataService = self.lua.table_from({
            "GetTable": lambda owner, name: data_table if name == "UniqueSkillEvolutionData" else previous(owner, name),
        })
        with (catalog / "CombatRuntimeRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
            strings = {row["ruleId"]: row["stringValue"] for row in csv.DictReader(stream)}
        self.lua.globals()._CombatRuntimeCatalogLogic.GetString = lambda _, key: strings[key]
        self.lua.execute("""
            assert(_UniqueSkillEvolutionCatalogLogic:EnsureLoaded())
            local advance = _HeadlessCombatEffectLogic.AdvanceTick
            _HeadlessCombatEffectLogic.AdvanceTick = function(self, units, projectiles, cues, tick, rng, coverage)
                table.insert(visitedTicks, tick)
                return advance(self, units, projectiles, cues, tick, rng, coverage)
            end

            function evolutionContext(tick)
                local ctx = _UniqueSkillEvolutionCombatLogic:Context(first, units, cues, tick, rng)
                ctx.rootActionId = 'deadline:cast:' .. tostring(tick)
                return ctx
            end

            function evolutionHit(tick, replay)
                local skill = _MasterDataValueLogic:CopyValue(first.basicSkill)
                if replay then
                    skill.id = 'CHECKPOINT_ATTACK'
                    first.evolution.charge = first.evolution.rule.parameters.chargeMax
                end
                _UniqueSkillEvolutionCombatLogic:BeginAction(first, skill, tick)
                first.resolvingSkill = skill
                _HeadlessCombatEffectLogic:ApplyDamageKindEffect(first, second, skill.effect,
                    units, projectiles, cues, tick, rng, 10000)
            end

            function prepareEvolution(family, stage, mode, window)
                setupDuel('PARTY', 1000)
                visitedTicks = {}
                first.hp = 400
                second.hp, second.maxHp = 10000, 10000
                third = makeUnit('THIRD', 'MONSTER', 28, 3, 10000)
                table.insert(units, third)
                second.controlImmune, third.controlImmune = true, true
                first.uniqueSkillId, first.uniqueSkillLevel = 'unique_v2_' .. family, stage
                assert(_UniqueSkillEvolutionCombatLogic:Initialize(first))
                if mode == 'cast' or mode == 'mark' then
                    _UniqueSkillEvolutionCombatLogic:Cast(evolutionContext(0), second)
                end
                if mode == 'hit' or mode == 'replay' then
                    evolutionHit(0, mode == 'replay')
                elseif mode == 'field' then
                    for index=1,first.evolution.rule.parameters.stackMax do evolutionHit(0, false) end
                    assert(#first.evolution.fields > 0, 'real hits must create the field')
                elseif mode == 'mark' then
                    evolutionHit(0, false)
                    evolutionHit(0, false)
                    assert(first.evolution.owned[second.id].amount > 0, 'mark must hold real damage')
                end
                _HeadlessCombatLogic.NormalMaxTicks = window
                for _, unit in ipairs(units) do
                    unit.state = 'STUNNED'
                    unit.statuses.STUN = {id='STUN',expireTick=window+1,tickInterval=0,
                        nextTick=window+1,amount=0,sourceId='checkpoint'}
                end
            end

            function advanceEvolution(window, everyTick)
                if everyTick then
                    for tick=1,window do
                        _HeadlessCombatEffectLogic:AdvanceTick(units, projectiles, cues, tick, rng, coverage)
                        assert(not _HeadlessCombatLogic:IsBattleActionStepDue(units, tick, 5))
                        assert(_HeadlessCombatResultLogic:EvaluateWinner(units, cues, tick)=='TIMEOUT')
                    end
                else
                    _HeadlessCombatLogic:RunBattleTickLoop({units=units,projectiles=projectiles,cues=cues,
                        rng=rng,coverage=coverage,encounter={kind='NORMAL'}})
                end
            end

            function evolutionObservation()
                local observation = {units={},cues={},rngDrawIndex=rng.drawIndex}
                for _, unit in ipairs(units) do
                    table.insert(observation.units, {id=unit.id,hp=unit.hp,maxHp=unit.maxHp,
                        mp=unit.mp or 0,maxMp=unit.maxMp or 0,cell=unit.cell,
                        haste=unit.uniqueHasteBp or 0,stealth=unit.evolutionStealth==true,
                        weaken=unit.evolutionWeakenBp or 0,healReduction=unit.evolutionHealReductionBp or 0,
                        slow=unit.evolutionSlowBp or 0,pressure=unit.evolutionPressureBp or 0})
                end
                for _, cue in ipairs(cues) do
                    -- Read-only snapshots may be omitted on skipped empty ticks; their expiry is
                    -- rendered from expireTick. Compare every gameplay/proc cue without alteration.
                    if cue.type ~= 'END' and cue.type ~= 'INSPECTION' then table.insert(observation.cues, cue) end
                end
                return _HttpService:JSONEncode(observation)
            end
        """)

    def run_checkpoint(self, family, stage, mode, window, every_tick=False, after_prepare=""):
        self.lua.globals().prepareEvolution(family, stage, mode, window)
        if after_prepare:
            self.lua.execute(after_prepare)
        self.lua.globals().advanceEvolution(window, every_tick)
        return json.loads(self.lua.globals().evolutionObservation())

    def assert_matches_integer_ticks(self, family, stage, mode, window, after_prepare=""):
        skipped = self.run_checkpoint(family, stage, mode, window, after_prepare=after_prepare)
        visits = [tick for _, tick in self.lua.globals().visitedTicks.items()]
        reference = self.run_checkpoint(family, stage, mode, window, True, after_prepare)
        self.assertEqual(skipped, reference)
        self.assertLess(len(visits), window // 2, "inactive evolution timers must not force per-tick polling")
        return skipped

    def test_vitality_delivers_all_five_regeneration_pulses_on_time(self):
        result = self.assert_matches_integer_ticks("vitality", 2, "cast", 109)
        pulses = [(cue["tick"], cue["amount"]) for cue in result["cues"]
                  if cue["type"] == "HEAL" and cue["tick"] > 0]
        self.assertEqual(pulses, [(20, 10), (40, 10), (60, 10), (80, 10), (100, 10)])
        self.assertEqual(result["units"][0]["hp"], 610)

    def test_echo_and_replay_keep_the_authored_subsecond_deadlines(self):
        for mode, stage, expected in (("hit", 2, [0, 4, 8]), ("replay", 4, [0, 12])):
            with self.subTest(mode=mode):
                result = self.assert_matches_integer_ticks("resonance", stage, mode, 19)
                ticks = [cue["tick"] for cue in result["cues"] if cue["type"] == "DAMAGE"]
                self.assertEqual(ticks, expected)

    def test_owned_damage_marks_slow_and_combo_expire_at_the_same_ticks(self):
        for family, stage, mode in (("ignition", 2, "hit"), ("venom", 3, "hit"),
                                   ("frost", 1, "hit"), ("shadow", 4, "mark"),
                                   ("shadow", 1, "cast"), ("flurry", 2, "hit")):
            with self.subTest(family=family, mode=mode):
                self.assert_matches_integer_ticks(family, stage, mode, 241)

    def test_areas_fields_links_and_stance_preserve_final_pulses_and_expiry(self):
        for family, stage, mode in (("vitality", 4, "cast"), ("ignition", 4, "field"),
                                   ("lightning", 4, "hit"), ("gravity", 4, "cast"),
                                   ("frost", 4, "cast"), ("bulwark", 4, "cast")):
            with self.subTest(family=family):
                extra = "first.evolution.stored=100" if family == "bulwark" else ""
                if family == "lightning":
                    extra = "assert(first.evolution.link ~= nil, 'real chain must create the link')"
                self.assert_matches_integer_ticks(family, stage, mode, 161, extra)

    def test_recast_replaces_the_old_regeneration_schedule(self):
        result = self.assert_matches_integer_ticks("vitality", 2, "cast", 119,
            "_UniqueSkillEvolutionCombatLogic:Cast(evolutionContext(10), first)")
        ticks = [cue["tick"] for cue in result["cues"] if cue["type"] == "HEAL" and cue["tick"] > 10]
        self.assertEqual(ticks, [30, 50, 70, 90, 110])

    def test_noop_and_finished_schedules_do_not_disable_empty_tick_skipping(self):
        self.run_checkpoint("vitality", 1, "cast", 129)
        self.assertEqual([tick for _, tick in self.lua.globals().visitedTicks.items()], [1])
        self.run_checkpoint("vitality", 2, "cast", 129)
        self.assertEqual([tick for _, tick in self.lua.globals().visitedTicks.items()], [1, 20, 40, 60, 80, 100])

    def test_dead_owner_cancels_queued_hits_without_waking_for_them(self):
        self.lua.globals().prepareEvolution("resonance", 2, "hit", 19)
        self.lua.execute("""
            first.hp = 0
            local survivor = makeUnit('SURVIVOR', 'PARTY', 12, 4, 1000)
            survivor.state = 'STUNNED'
            survivor.statuses.STUN = {id='STUN',expireTick=20,tickInterval=0,nextTick=20,amount=0,sourceId='checkpoint'}
            table.insert(units, survivor)
            advanceEvolution(19, false)
            assert(first.alive == false and #first.evolution.events == 0)
        """)
        observation = json.loads(self.lua.globals().evolutionObservation())
        self.assertEqual([cue["tick"] for cue in observation["cues"] if cue["type"] == "DAMAGE"], [0])
        self.assertEqual([tick for _, tick in self.lua.globals().visitedTicks.items()], [1])

    def test_replay_gate_accepts_new_timing_version_and_keeps_old_results(self):
        # The producer's declared version is checked statically; the actual client gate runs.
        # Rendering, timer cleanup and startup are observable ports, not native UI execution.
        source = (ROOT / "RootDesk/MyDesk/Combat/HeadlessCombatLogic.mlua").read_text(encoding="utf-8-sig")
        versions = re.findall(r'self\.SimRuleVersion\s*=\s*"([^"]+)"', source)
        self.assertEqual(len(versions), 1, "Read the producer version so future upgrades exercise the client gate")
        self.h.load_class("ExpeditionCombatSessionOrchestratorLogic", {"BeginCombatReplay", "Install", "GetContext"})
        self.lua.execute("""
            local session = _ExpeditionCombatSessionOrchestratorLogic
            session.ClearPostCombatTransitionTimer = function() end
            session.StopMotionInterpolation = function() end
            _MonsterNodeCombatFSMLogic = {Stop=function() end}
            _PlacementCombatPresenterLogic = {
                BeginWithCompletion=function(_, sessionKey, replay, completed) replayPort.completed=completed end,
                ApplyCue=function(_, sessionKey, cue) replayPort.endCue=cue end
            }
            _CombatReplayDirectorLogic = {
                StopReplay=function() replayPort.stops=replayPort.stops+1 end,
                ContinueStartupAfterReady=function() replayPort.starts=replayPort.starts+1 end
            }
            _PartyStatusHudSinkLogic = {EnterManualReplay=function() end}
            function checkReplayVersion(version, owner, kind)
                replayPort = {starts=0,stops=0}
                local facade = {ReplayOwner=owner,ReplayComplete=false,BattlePanel={Enable=false},
                    ClearAllReplayTimers=function() end,SetScreen=function() end,
                    SetCombatPresentation=function() end}
                local context = {
                    SetCombatPresentationKind=function(value) facade.CombatPresentationKind=value end,
                    GetCombatPresentationKind=function() return facade.CombatPresentationKind end,
                    SetScreen=function(screen) facade:SetScreen(screen) end,
                    SetCombatPresentation=function(active) facade:SetCombatPresentation(active) end,
                    GetBattlePanel=function() return facade.BattlePanel end,
                    GetReplayOwner=function() return facade.ReplayOwner end,
                    SetReplayComplete=function(value) facade.ReplayComplete=value end
                }
                session:Install("default", context)
                local replay = {simRuleVersion=version,presentationKind=kind,winner='MONSTER',endTick=100,
                    cues={{type='DAMAGE',tick=20,amount=10}}}
                local before = _MasterDataValueLogic:CopyValue(replay)
                session:BeginCombatReplay("default",replay)
                assert(not facade.ReplayComplete, 'Startup must wait for presentation completion')
                assert(replayPort.completed ~= nil)
                assert(facade.CombatPresentationKind == kind)
                replayPort.completed = nil
                return _HttpService:JSONEncode({ports=replayPort,before=before,after=replay})
            end
        """)
        import itertools
        for version, owner, kind in itertools.product(
            (versions[0], "placement-hex-56-inherited-unique-v11", "placement-hex-56-evolution-v8", ""),
            ("MANUAL", "AUTO"), ("MONSTER", "BOSS", "RIVAL")
        ):
            with self.subTest(version=version, owner=owner, kind=kind):
                result = json.loads(self.lua.globals().checkReplayVersion(version, owner, kind))
                self.assertEqual(result["before"], result["after"])
                current = version in (versions[0], "placement-hex-56-inherited-unique-v11")
                self.assertEqual(result["ports"]["starts"], int(current))
                self.assertEqual(result["ports"]["stops"], int(not current))
                if current:
                    self.assertNotIn("endCue", result["ports"])
                if not current:
                    self.assertEqual(result["ports"]["endCue"], {"type": "END", "winner": "MONSTER", "tick": 100})


if __name__ == "__main__":
    unittest.main(verbosity=2)
