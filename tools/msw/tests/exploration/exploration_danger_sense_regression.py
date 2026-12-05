"""Danger skulls (2026-10-24): real ExplorationDangerSensePolicyLogic over a synthetic run, not Maker."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def danger_harness():
    h = create_harness()
    h.load_class('DeterministicRandomLogic', {'HashV1', 'NextV1'})
    h.load_class('ExplorationRunQueryLogic', {'GetBestSense', 'GetReconSense', 'GetRivalSense', 'IsAmbushing',
                                              'PartyPower', 'GetNodeForRun', 'IsRandomNode',
                                              'GetEncounterForRun', 'GetRandomNodeReveal'})
    h.load_class('ExplorationDangerSensePolicyLogic')
    h.lua.execute('''
        -- Average member sense of this dungeon is 10; squad power 1000 equals the recommended power.
        _ExplorationMobilityPolicyLogic.GetReferenceStat = function() return 10 end
        _DungeonCatalogLogic = { GetDungeon = function() return { recommendedPower = 1000 } end }
        _PersonalityPolicyLogic = { BuildPartyAdjustedSnapshots = function(_, snapshots) return snapshots end }
        _ExplorationPartyHpDomainLogic = { BuildOrderedMemberHpSummary = function(_, party)
            return { ok = true, averageMemberHpPercent = party.testHp } end }
        _ManualExplorationNodeFunctionLedgerSupportLogic = { GetNodeFunctionStatus = function(_, run, _, nodeId)
            local cooling = run.cooling[nodeId] == true
            return { applicable = cooling, available = not cooling } end }
        local base = _ExplorationRuleCatalogLogic.GetInteger
        overrides = {}
        _ExplorationRuleCatalogLogic.GetInteger = function(self, key)
            if overrides[key] ~= nil then return overrides[key] end
            return base(self, key)
        end
        d = _ExplorationDangerSensePolicyLogic
        function makeRun(kinds, sense, hp)
            local run = { seed = 4242, dungeonId = 'DUN_TEST', cooling = {}, environment = {},
                graph = { adjacency = { HOME = {} } }, frozenNodeLayout = { HOME = { nodeId = 'HOME', nodeType = 'START' } },
                frozenEncounterLayout = { ENC_NORMAL = { mobTier = 'NORMAL' }, ENC_ELITE = { mobTier = 'ELITE' } } }
            for nodeId, kind in pairs(kinds) do
                table.insert(run.graph.adjacency.HOME, nodeId)
                run.frozenNodeLayout[nodeId] = { nodeId = nodeId, nodeType = kind,
                    encounterId = kind == 'ELITE' and 'ENC_ELITE' or 'ENC_NORMAL' }
            end
            table.sort(run.graph.adjacency.HOME)
            local party = { partyId = 'P01', nodeId = 'HOME', testHp = hp, visited = { HOME = true },
                snapshots = { { power = 400, stats = { sense = sense } }, { power = 300, stats = { sense = 3 } },
                              { power = 300, stats = { sense = 2 } } } }
            return run, party
        end
        function exactReads(run, party)
            for _, key in ipairs({ 'CERTAIN', 'CLEAR', 'VAGUE', 'POOR' }) do overrides['DANGER_SENSE_' .. key .. '_ERROR_BP'] = 0 end
            local result = d:BuildAdjacentDangerReads(run, party)
            for _, key in ipairs({ 'CERTAIN', 'CLEAR', 'VAGUE', 'POOR' }) do overrides['DANGER_SENSE_' .. key .. '_ERROR_BP'] = nil end
            return result
        end
    ''')
    return h


class DangerSense(unittest.TestCase):
    def test_true_read_follows_node_kind_strength_and_hp(self):
        h = danger_harness()
        h.lua.execute('''
            local kinds = { A = 'MONSTER', B = 'ELITE', C = 'FARMING', D = 'REST', E = 'BOSS', F = 'RANDOM',
                G = 'EVENT', H = 'MONSTER', I = 'TREASURE' }
            local run, party = makeRun(kinds, 25, 100)
            run.cooling.H = true
            local full = exactReads(run, party).reads
            -- Full HP at recommended power: a normal fight is one skull, an elite two, a boss three.
            assert(full.A == 1 and full.B == 2 and full.E == 3, 'fight bands')
            assert(full.C == nil and full.D == nil and full.I == nil, 'ore, rest and treasure read zero')
            assert(full.F == 1 and full.G == 1, 'random seat floors at one, events read one')
            assert(full.H == nil, 'a monster node that would not fight on arrival reads zero')
            party.testHp = 0
            local hurt = exactReads(run, party).reads
            assert(hurt.A == 3 and hurt.B == 3, 'a beaten squad sees every fight as deadly')
            assert(hurt.F == 2, 'a random seat caps at two however weak the squad')
            for _, snapshot in ipairs(party.snapshots) do snapshot.power = snapshot.power * 3 end
            party.testHp = 100
            local strong = exactReads(run, party).reads
            assert(strong.A == nil and strong.B == nil and strong.F == 1 and strong.E == 3, 'over-geared squad')
            run.environment.bossDefeated = true
            assert(exactReads(run, party).reads.E == nil, 'a defeated boss seat reads zero')
        ''')

    def test_accuracy_tier_is_best_sense_over_average_sense(self):
        h = danger_harness()
        h.lua.execute('''
            for _, case in ipairs({ { 20, 'CERTAIN' }, { 19, 'CLEAR' }, { 15, 'CLEAR' }, { 14, 'VAGUE' },
                                    { 10, 'VAGUE' }, { 9, 'POOR' } }) do
                local run, party = makeRun({ A = 'MONSTER' }, case[1], 100)
                local tier = d:BuildAdjacentDangerReads(run, party).tier
                assert(tier == case[2], 'sense ' .. case[1] .. ' read ' .. tostring(tier))
            end
            overrides.DANGER_SENSE_ENABLED = 0
            local run, party = makeRun({ A = 'MONSTER' }, 30, 0)
            local off = d:BuildAdjacentDangerReads(run, party)
            assert(off.tier == 'NONE' and next(off.reads) == nil, 'kill switch')
        ''')

    def test_misread_is_always_wrong_stable_and_spares_known_safe_nodes(self):
        h = danger_harness()
        h.lua.execute('''
            local kinds = {}
            for i = 1, 40 do kinds['M' .. i] = (i % 2 == 0) and 'MONSTER' or 'ELITE' end
            kinds.R = 'REST'
            local run, party = makeRun(kinds, 5, 60)
            party.visited.R = true
            local truth = exactReads(run, party).reads
            overrides.DANGER_SENSE_POOR_ERROR_BP = 10000
            local first = d:BuildAdjacentDangerReads(run, party)
            assert(first.tier == 'POOR')
            local wide = 0
            for i = 1, 40 do
                local id = 'M' .. i
                local real, shown = truth[id] or 0, first.reads[id] or 0
                assert(shown ~= real and shown >= 0 and shown <= 3, id .. ' must be misread inside 0..3')
                if math.abs(shown - real) == 2 then wide = wide + 1 end
            end
            assert(wide > 0, 'poor reads may be two off')
            assert(first.reads.R == nil, 'a visited rest node is never misread')
            local again = d:BuildAdjacentDangerReads(run, party)
            for id, skulls in pairs(first.reads) do assert(again.reads[id] == skulls, 'reroll on ' .. id) end
        ''')

    def test_authored_error_rates_hold_over_many_nodes(self):
        h = danger_harness()
        rates = {}
        for tier, sense in (('CERTAIN', 25), ('CLEAR', 16), ('VAGUE', 11), ('POOR', 6)):
            h.lua.globals().tierSense = sense
            h.lua.execute('''
                local kinds = {}
                for i = 1, 400 do kinds['N' .. i] = 'MONSTER' end
                local run, party = makeRun(kinds, tierSense, 70)
                local truth = exactReads(run, party).reads
                local shown = d:BuildAdjacentDangerReads(run, party).reads
                misses = 0
                for i = 1, 400 do
                    if (truth['N' .. i] or 0) ~= (shown['N' .. i] or 0) then misses = misses + 1 end
                end
            ''')
            rates[tier] = h.lua.globals().misses / 400
        expected = {'CERTAIN': 0.03, 'CLEAR': 0.15, 'VAGUE': 0.35, 'POOR': 0.55}
        for tier, rate in expected.items():
            self.assertAlmostEqual(rates[tier], rate, delta=0.08, msg=(tier, rates))
        self.assertLess(rates['CERTAIN'], rates['CLEAR'])
        self.assertLess(rates['CLEAR'], rates['VAGUE'])
        self.assertLess(rates['VAGUE'], rates['POOR'])

    def test_sense_readout_is_exact_read_chance_and_best_sense(self):
        # HUD magnifier chip (2026-10-25): "<accuracy>%(<best sense>)" where accuracy = 100% - tier misread chance.
        h = danger_harness()
        h.lua.execute('''
            for _, case in ipairs({ { 23, 97, 'CERTAIN' }, { 16, 85, 'CLEAR' }, { 11, 65, 'VAGUE' }, { 6, 45, 'POOR' } }) do
                local run, party = makeRun({ A = 'MONSTER' }, case[1], 40)
                local readout = d:BuildSenseReadout(run, party)
                assert(readout.sense == case[1] and readout.accuracyPercent == case[2] and readout.tier == case[3],
                    'sense ' .. case[1] .. ' -> ' .. tostring(readout.accuracyPercent) .. '% ' .. tostring(readout.tier))
            end
            local run, party = makeRun({}, 9, 100)
            party.snapshots[2].stats.sense = 12
            assert(d:BuildSenseReadout(run, party).sense == 12, 'the sharpest member, not the first')
            overrides.DANGER_SENSE_ENABLED = 0
            assert(d:BuildSenseReadout(run, party) == nil, 'no chip while danger sense is off')
        ''')
        h.load_class('ManualExplorationMapViewPolicyLogic', {'BuildHeader'})
        h.lua.execute('''
            local view = _ManualExplorationMapViewPolicyLogic
            view.GetPlayerParty = function(_, manual) return manual.party end
            view.GetCanonicalNodeType = function() return 'START' end
            view.PortClock = function() return { tick = true, remaining = 5 } end
            view.DungeonIncidentText = function() return '' end
            view.GetMoves = function() return {} end
            _PresentationCopyCatalogLogic = { Text = function(_, key) return key end }
            local header = view:BuildHeader({}, { party = { nodeId = 'HOME', mobility = 7,
                dangerSense = { sense = 23, tier = 'VAGUE', accuracyPercent = 67 } }, environment = {} }, 'D')
            assert(header.headerSenseText == '67%(23)', tostring(header.headerSenseText))
            local legacy = view:BuildHeader({}, { party = { nodeId = 'HOME', mobility = 7 }, environment = {} }, 'D')
            assert(legacy.headerSenseText == '', 'a projection without the field hides the chip')
        ''')

    def test_recon_sharpens_danger_reads_until_the_squad_leaves_and_ambush_does_not(self):
        # Tactical rework (2026-10-25): recon adds TACTICAL_RECON_SENSE_FLAT to the danger skulls of the node it was
        # taken on; the ambush stance only counts against other expeditions and never sharpens the skulls.
        h = danger_harness()
        h.lua.execute('''
            local run, party = makeRun({ A = 'MONSTER' }, 14, 100)
            local flat = _ExplorationRuleCatalogLogic:GetInteger('TACTICAL_RECON_SENSE_FLAT')
            assert(flat == 10, 'authored recon bonus ' .. tostring(flat))
            assert(d:BuildAdjacentDangerReads(run, party).tier == 'VAGUE')
            party.ambushNodeId = 'HOME'
            assert(d:BuildAdjacentDangerReads(run, party).tier == 'VAGUE', 'ambush leaves the danger read alone')
            assert(_ExplorationRunQueryLogic:GetRivalSense(party) == 24, 'ambush still counts against rivals')
            party.reconNodeId = 'HOME'
            assert(d:BuildAdjacentDangerReads(run, party).tier == 'CERTAIN', 'recon 14+10=24 reads CERTAIN')
            assert(_ExplorationRunQueryLogic:GetRivalSense(party) == 24, 'recon never counts against rivals')
            local readout = d:BuildSenseReadout(run, party)
            assert(readout.sense == 14 and readout.reconBonus == 10 and readout.accuracyPercent == 97,
                'readout ' .. tostring(readout.sense) .. '/' .. tostring(readout.reconBonus))
            party.nodeId = 'A'
            assert(_ExplorationRunQueryLogic:GetReconSense(party) == 14, 'recon ends off its node')
            assert(_ExplorationRunQueryLogic:GetRivalSense(party) == 14, 'ambush ends off its node')
        ''')
        h.load_class('ManualExplorationMapViewPolicyLogic', {'BuildHeader'})
        h.lua.execute('''
            local view = _ManualExplorationMapViewPolicyLogic
            view.GetPlayerParty = function(_, manual) return manual.party end
            view.GetCanonicalNodeType = function() return 'START' end
            view.PortClock = function() return { tick = true, remaining = 5 } end
            view.DungeonIncidentText = function() return '' end
            view.GetMoves = function() return {} end
            _PresentationCopyCatalogLogic = { Text = function(_, key) return key end }
            local header = view:BuildHeader({}, { party = { nodeId = 'HOME', mobility = 7,
                dangerSense = { sense = 14, tier = 'CERTAIN', accuracyPercent = 97, reconBonus = 10 } }, environment = {} }, 'D')
            assert(header.headerSenseText == '97%(14+10)', tostring(header.headerSenseText))
        ''')


if __name__ == '__main__':
    unittest.main()
