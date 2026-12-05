"""AI squads judge danger by sense and temperament, not hidden data (2026-10-24).

Authored methods: ExplorationDangerSensePolicyLogic.ReadNodeSkulls, AutoExplorationPathfindingLogic
.GetEntryRiskCost/ApplyBoldnessToRisk, RivalEncounterPolicyLogic.GetAiBoldness/GetBoldnessShift/
IsRecklessAiSquad, AutoExplorationDecisionLogic.GetNodeEvaluationKind and the target gates of
EvaluateTargetWithRoutes, and ManualExplorationEncounterDomainLogic.ResolveNpcSquadCollision. Bands and
scalars come from the current CSVs; route scoring after the gates, combat and Maker are ports.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exploration_danger_sense_regression import danger_harness
from auto_decision_cache_regression import rows, scalar

BANDS = {}
for row in rows('AutoExplorationBandRuleData'):
    if row['enabled'] == 'true':
        BANDS.setdefault(row['bandGroup'], []).append((int(row['sortOrder']), int(row['maxInclusive']),
                                                       int(row['integerValue'])))


def harness():
    h = danger_harness()
    h.load_class('DeterministicRandomLogic', {'MixHashV2'})
    h.load_class('ExplorationRunQueryLogic', {'AreAdjacentForRun', 'GetObstacleDefinition'})
    h.load_class('AutoExplorationPathfindingLogic', {'GetEntryRiskCost', 'GetKnownNodeType', 'ApplyBoldnessToRisk'})
    h.load_class('RivalEncounterPolicyLogic', {'GetAiBoldness', 'GetBoldnessShift', 'IsRecklessAiSquad'})
    h.lua.globals().scalarRules = h.lua.table_from(scalar)
    h.lua.globals().bandRules = h.lua.table_from(
        {group: h.lua.table_from([h.lua.table_from({'maximum': m, 'value': v}) for _, m, v in sorted(entries)])
         for group, entries in BANDS.items()})
    h.lua.execute('''
        _MergedDungeonPolicyLogic = { ResolveNodeSource = function() return nil end }
        _TacticalGearRunDomainLogic = { GetActiveScout = function() return nil end }
        _AutoExplorationPartyIdentityLogic = { TreatAsPlayerParty = function(_, run, party)
            return party.partyId == run.playerPartyId end }
        _AutoExplorationPolicyCatalogLogic = {
            GetInteger = function(_, key) assert(scalarRules[key] ~= nil, key); return scalarRules[key] end,
            ResolveBand = function(_, group, value)
                local list = assert(bandRules[group], group)
                for _, band in ipairs(list) do if value <= band.maximum then return band.value end end
                return list[#list].value
            end }
        _RivalEncounterPolicyLogic.GetKnownRivalNodeId = function() return '' end
        p = _AutoExplorationPathfindingLogic
        function band(group, value) return _AutoExplorationPolicyCatalogLogic:ResolveBand(group, value) end
        function quiet()
            for _, key in ipairs({ 'CERTAIN', 'CLEAR', 'VAGUE', 'POOR' }) do overrides['DANGER_SENSE_' .. key .. '_ERROR_BP'] = 0 end
        end
    ''')
    return h


class AiSenseTemperament(unittest.TestCase):
    def test_single_node_read_matches_the_map_read_and_is_off_beyond_the_neighbours(self):
        h = harness()
        h.lua.execute('''
            local run, party = makeRun({ A = 'MONSTER', B = 'ELITE', C = 'FARMING' }, 6, 70)
            run.frozenNodeLayout.FAR = { nodeId = 'FAR', nodeType = 'MONSTER', encounterId = 'ENC_NORMAL' }
            run.graph.adjacency.FAR = {}
            local map = d:BuildAdjacentDangerReads(run, party).reads
            for _, id in ipairs({ 'A', 'B', 'C' }) do
                assert(d:ReadNodeSkulls(run, party, id) == (map[id] or 0), id .. ' must equal the shown skulls')
            end
            assert(d:ReadNodeSkulls(run, party, 'FAR') == -1, 'no read past the linked nodes')
            assert(d:ReadNodeSkulls(run, party, 'HOME') == -1, 'no read of the own node')
            overrides.DANGER_SENSE_ENABLED = 0
            assert(d:ReadNodeSkulls(run, party, 'A') == -1, 'kill switch')
        ''')

    def test_entry_risk_uses_skulls_next_door_and_never_the_hidden_tier(self):
        h = harness()
        h.lua.execute('''
            quiet()
            local run, party = makeRun({ A = 'MONSTER', U = 'MONSTER' }, 25, 100)
            run.playerPartyId = 'P01'; run.partyOrder = {}; run.parties = {}
            -- A: a discovered MONSTER seat that secretly holds an elite; U: undiscovered.
            run.frozenNodeLayout.A.encounterId = 'ENC_ELITE'
            run.frozenNodeLayout.FAR = { nodeId = 'FAR', nodeType = 'MONSTER', encounterId = 'ENC_ELITE' }
            run.graph.adjacency.FAR = {}
            party.discoveredNodeTypes = { A = 'MONSTER', FAR = 'MONSTER' }
            local skullsA = d:ReadNodeSkulls(run, party, 'A')
            assert(p:GetEntryRiskCost(run, party, 'A') == band('DANGER_SKULL_ENTRY_RISK', skullsA), 'skull risk')
            assert(p:GetEntryRiskCost(run, party, 'U') == band('DANGER_SKULL_ENTRY_RISK', d:ReadNodeSkulls(run, party, 'U')))
            -- Beyond sight the type estimate stays, at the normal ratio even though the seat is elite.
            assert(p:GetEntryRiskCost(run, party, 'FAR')
                == band('MONSTER_ENTRY_RISK_PERCENT', scalarRules.ENTRY_NORMAL_POWER_RATIO_PERCENT), 'no tier leak')
            party.discoveredNodeTypes.FAR = 'ELITE'
            assert(p:GetEntryRiskCost(run, party, 'FAR')
                == band('MONSTER_ENTRY_RISK_PERCENT', scalarRules.ENTRY_ELITE_POWER_RATIO_PERCENT), 'known elite')
            -- A weaker squad reads more skulls on the same seat, so its route risk grows.
            local strongRisk = p:GetEntryRiskCost(run, party, 'A')
            party.testHp = 0
            assert(p:GetEntryRiskCost(run, party, 'A') > strongRisk, 'hurt squad fears the seat more')
            -- Route proxies without visit memory keep the type estimate.
            local proxy = { partyId = 'P01', nodeId = 'HOME', discoveredNodeTypes = party.discoveredNodeTypes,
                snapshots = party.snapshots }
            assert(p:GetEntryRiskCost(run, proxy, 'A')
                == band('MONSTER_ENTRY_RISK_PERCENT', scalarRules.ENTRY_NORMAL_POWER_RATIO_PERCENT))
        ''')

    def test_temperament_is_seeded_per_run_and_squad_and_neutral_for_the_player(self):
        h = harness()
        h.lua.execute('''
            local r = _RivalEncounterPolicyLogic
            local run = { seed = 900, playerPartyId = 'P01' }
            assert(r:GetAiBoldness(run, { partyId = 'P01' }) == 50, 'player squad is neutral')
            assert(r:GetBoldnessShift(run, { partyId = 'P01' }, 'AI_BOLDNESS_ATTACK_SPAN') == 0)
            assert(not r:IsRecklessAiSquad(run, { partyId = 'P01' }))
            local low, high, reckless, differs = 100, -1, 0, 0
            for seed = 1, 60 do
                for n = 2, 8 do
                    local squad = { partyId = string.format('P%02d', n) }
                    local value = r:GetAiBoldness({ seed = seed, playerPartyId = 'P01' }, squad)
                    assert(value >= 0 and value <= 99)
                    assert(value == r:GetAiBoldness({ seed = seed, playerPartyId = 'P01' }, squad), 'stable')
                    if value ~= r:GetAiBoldness({ seed = seed + 1, playerPartyId = 'P01' }, squad) then differs = differs + 1 end
                    low = math.min(low, value); high = math.max(high, value)
                    if r:IsRecklessAiSquad({ seed = seed, playerPartyId = 'P01' }, squad) then
                        reckless = reckless + 1
                        assert(value >= scalarRules.AI_BOLDNESS_RECKLESS_MIN)
                    end
                end
            end
            assert(low < 15 and high > 85, 'spread ' .. low .. '..' .. high)
            assert(reckless > 20 and reckless < 120, 'reckless share ' .. reckless)
            assert(differs > 300, 'the same squad changes temperament between runs')
            -- The squads of one run are independent, not an evenly spaced series over P02..P08.
            local steps, evenRuns = {}, 0
            for seed = 1, 60 do
                local run = { seed = seed, playerPartyId = 'P01' }
                local seen = {}
                for n = 3, 8 do
                    local step = (r:GetAiBoldness(run, { partyId = string.format('P%02d', n) })
                        - r:GetAiBoldness(run, { partyId = string.format('P%02d', n - 1) })) % 100
                    steps[step] = true; seen[step] = true
                end
                local count = 0
                for _ in pairs(seen) do count = count + 1 end
                if count == 1 then evenRuns = evenRuns + 1 end
            end
            local distinct = 0
            for _ in pairs(steps) do distinct = distinct + 1 end
            assert(evenRuns == 0 and distinct > 50, 'per-run spacing ' .. distinct .. ' even=' .. evenRuns)
            -- Risk swing: a bold rival discounts a fight seat, a timid one inflates it.
            local bold, timid = nil, nil
            for n = 2, 99 do
                local squad = { partyId = string.format('P%02d', n) }
                local value = r:GetAiBoldness(run, squad)
                if value >= 90 and bold == nil then bold = squad end
                if value <= 9 and timid == nil then timid = squad end
            end
            assert(bold ~= nil and timid ~= nil)
            assert(p:ApplyBoldnessToRisk(run, bold, 30) < 30 and p:ApplyBoldnessToRisk(run, timid, 30) > 30)
            assert(p:ApplyBoldnessToRisk(run, { partyId = 'P01' }, 30) == 30)
        ''')

    def test_target_gates_drop_a_known_locked_chest_a_seen_cooldown_and_a_spent_closed_port(self):
        h = harness()
        h.load_class('AutoExplorationDecisionLogic', {'GetNodeEvaluationKind', 'EvaluateTargetWithRoutes',
                                                      'IsPortOpened', 'IsPortOpenedAt'})
        h.lua.execute('''
            local a = _AutoExplorationDecisionLogic
            for _, name in ipairs({ 'GetBaseNodeValue', 'GetDirectiveAdjustment', 'GetExpectedRewardScore',
                'GetSurvivalAdjustment', 'GetTacticalAdjustment', 'GetCompetitionPenaltyWithRoutes',
                'GetUncertaintyPenalty', 'GetClosurePenalty' }) do a[name] = function() return 0 end end
            a.ShouldVoluntarilyEscape = function() return true end
            _RivalEncounterPolicyLogic.GetHuntAvoidNodeScore = function() return 0 end
            _DungeonExplorationRulesLogic = { HashDeterministic = function() return 0 end }
            _AutoExplorationPathfindingLogic.ReadRouteMetricsFromTable = function()
                return { ok = true, edgeCount = 1, cost = 1, cost10 = 10, nextNodeId = 'X' } end
            _MergedMidBossDomainLogic = { IsMidBossPortOpen = function() return false end }
            hasKey = false
            _TreasureChestDomainLogic = { HasKey = function() return hasKey end }
            local run = { seed = 1, elapsedTicks = 100, cachedDecisionRisk = 0,
                environment = { portClockVersion = 2, portOpenTick = 420, portsUsed = {} },
                frozenNodeLayout = { CH = { nodeId = 'CH', nodeType = 'TREASURE', encounterId = 'E_T' },
                    MO = { nodeId = 'MO', nodeType = 'MONSTER', encounterId = 'E_E' },
                    PT = { nodeId = 'PT', nodeType = 'PORT', encounterId = 'E_P' } },
                frozenEncounterLayout = { E_T = { handlerKind = 'TREASURE' }, E_E = { handlerKind = 'MONSTER', mobTier = 'ELITE' },
                    E_P = { handlerKind = 'PORT' } } }
            local party = { partyId = 'P02', nodeId = 'X', visited = {}, restSupplyClaimed = {},
                discoveredNodeTypes = { CH = 'TREASURE', MO = 'MONSTER', PT = 'PORT' },
                autoStrategyState = { circuit = { observedReadyTickByNode = {} } } }
            local routes = { distance = {} }
            local function eval(id) return a:EvaluateTargetWithRoutes(run, party, 'FAST', id, { forced = false }, routes, {}) end
            assert(a:GetNodeEvaluationKind(run, party, 'MO').kind == 'MONSTER', 'hidden elite tier is not read')
            assert(eval('CH').valid, 'an unvisited chest stays a goal')
            party.visited.CH = true
            local chest = eval('CH')
            assert(not chest.valid and chest.reason == 'TREASURE_KEY_REQUIRED', 'known locked chest')
            hasKey = true
            assert(eval('CH').valid, 'a key reopens the chest goal')
            party.autoStrategyState.circuit.observedReadyTickByNode.MO = 150
            local cooling = eval('MO')
            assert(not cooling.valid and cooling.reason == 'NODE_FUNCTION_COOLING', 'seen cooldown')
            run.elapsedTicks = 150
            assert(eval('MO').valid, 'past the seen cooldown')
            party.autoStrategyState.circuit.observedReadyTickByNode.MO = -1
            assert(not eval('MO').valid, 'a spent node stays dropped')
            assert(a:GetNodeEvaluationKind(run, party, 'PT').kind == 'PORT')
            party.restSupplyClaimed.PT = true
            assert(a:GetNodeEvaluationKind(run, party, 'PT').kind == 'DEPLETED', 'spent closed port')
            run.elapsedTicks = 420
            assert(a:GetNodeEvaluationKind(run, party, 'PT').kind == 'PORT', 'an opened port is an exit again')
            run.environment.portsUsed.PT = true
            assert(a:GetNodeEvaluationKind(run, party, 'PT').kind == 'DEPLETED')
        ''')

    def test_npc_meeting_follows_each_squads_own_choice(self):
        h = harness()
        h.load_class('ManualExplorationEncounterDomainLogic', {'ResolveNpcSquadCollision'})
        h.lua.execute('''
            Environment.IsPublishedPlay = function() return false end
            choices = {}
            _RivalEncounterPolicyLogic.ResolveActingDirective = function() return 'FAST' end
            _RivalEncounterPolicyLogic.ChooseEncounterActionDetail = function(_, run, party)
                return { action = choices[party.partyId] } end
            _RivalEncounterPolicyLogic.CanCooperateWithParty = function() return true end
            _AutoExplorationPartyIdentityLogic.IsChampionshipSharedRound = function() return false end
            _ExplorationRunVersionLogic = { IsRivalSymmetryEnabled = function() return false end }
            _ExplorationRunQueryLogic.FindOtherPartyAtNode = function(_, run, party) return run.parties.P03 end
            _ManualExplorationPartyDomainLogic = { FreezeActionGauge = function() end,
                AfterPartyRelocated = function(_, run, party) run.steppedBack = party.partyId end }
            function meet(entrantAction, otherAction)
                choices = { P02 = entrantAction, P03 = otherAction }
                local run = { seed = 3, turn = 5, playerPartyId = 'P01', alliances = {}, environment = {},
                    parties = { P02 = { partyId = 'P02', nodeId = 'N', lastNodeId = 'M', state = 'ACTIVE',
                        snapshots = { { power = 900 } } },
                        P03 = { partyId = 'P03', nodeId = 'N', state = 'ACTIVE', snapshots = { { power = 100 } } } } }
                assert(_ManualExplorationEncounterDomainLogic:ResolveNpcSquadCollision(run, run.parties.P02).ok)
                return run
            end
            scalarRules.AI_MEETING_RETREAT_ESCAPE_BP = 0
            local fight = meet('RETREAT', 'ATTACK')
            assert(fight.parties.P03.state == 'DEFEATED' and fight.steppedBack == nil, 'one attacker starts the fight')
            scalarRules.AI_MEETING_RETREAT_ESCAPE_BP = 10000
            local fled = meet('RETREAT', 'ATTACK')
            assert(fled.parties.P03.state == 'ACTIVE' and fled.steppedBack == 'P02', 'the retreating squad got away')
            local fledOther = meet('ATTACK', 'RETREAT')
            assert(fledOther.parties.P03.state == 'DEFEATED' and fledOther.steppedBack == nil,
                'a resident with no previous node cannot slip away')
            local calm = meet('RETREAT', 'COOPERATE')
            assert(calm.parties.P02.state == 'ACTIVE' and calm.parties.P03.state == 'ACTIVE' and calm.steppedBack == 'P02')
            assert(next(calm.alliances) == nil, 'one-sided cooperation forms no pact')
            local pact = meet('COOPERATE', 'COOPERATE')
            assert(pact.alliances['A:P02:P03'] ~= nil and pact.steppedBack == nil, 'two cooperators form a pact')
        ''')


if __name__ == '__main__':
    unittest.main()
