"""2026-10-22 tactical gear (Docs/plan/Tactical_Gear_Workshop_20261022.md): loadout rules, trap damage and
trigger, live heal/smoke, retreat moves, shared boss retreat payout, the automatic rules and old-run
compatibility (a run without `party.tacticalGear` carries nothing and projects nothing)."""
import csv
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def gear_rows():
    with (DATA / 'TacticalGearData.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    result = {}
    for r in rows:
        result[r['gearId']] = {
            'gearId': r['gearId'], 'kind': r['kind'], 'tier': int(r['tier']), 'useContext': r['useContext'],
            'effectBp': int(r['effectBp']), 'radius': int(r['radius']), 'durationActions': int(r['durationActions']),
            'moveCredits': int(r['moveCredits']), 'revealTraps': r['revealTraps'] == 'true',
            'enabled': r['enabled'] == 'true', 'iconRuid': r['iconImageRuid']}
    return result


class TacticalGearRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        g = self.lua.globals()
        g.gearCatalog = self.lua.table_from({k: self.lua.table_from(v) for k, v in gear_rows().items()})
        self.lua.execute('''
            _TacticalGearCatalogLogic = {Get=function(_, id) return gearCatalog[id] end}
            _FixedPointMathLogic = {BasisPointsFull=function() return 10000 end}
            _HeadlessCombatResultLogic = {PushCue=function(_, cues, cue) table.insert(cues, cue) end}
            _HeadlessCombatVitalEffectLogic = {GetHealCeilingHp=function(_, unit) return unit.healCeiling or unit.maxHp end}
            -- A line graph A-B-C-D with an extra branch B-E; PORT at E.
            graph = {A={"B"}, B={"A","C","E"}, C={"B","D"}, D={"C"}, E={"B"}}
            nodeTypes = {A="START", B="MONSTER", C="MONSTER", D="BOSS", E="PORT"}
            _ExplorationRunQueryLogic = {
                GetRunNeighbors=function(_, run, id) return graph[id] or {} end,
                IsAvailableMove=function(_, run, from, to)
                    for _, n in ipairs(graph[from] or {}) do if n == to then return true end end
                    return false end,
                GetNodeForRun=function(_, run, id) return nodeTypes[id] and {nodeId=id, nodeType=nodeTypes[id]} or nil end,
                GetBossNodeId=function() return "D" end,
                IsSharedBossNode=function() return false end,
                CountActivePartiesAtNode=function(_, run, id, excluded)
                    local count = 0
                    for pid, p in pairs(run.parties) do
                        if pid ~= excluded and p.state == "ACTIVE" and p.nodeId == id then count = count + 1 end
                    end
                    return count end}
            rules_capacity = _ExplorationRuleCatalogLogic:GetInteger("MANUAL_NODE_CAPACITY_NORMAL")
            relocations = {}
            _ManualExplorationPartyDomainLogic = {AfterPartyRelocated=function(_, run, party, to, from)
                table.insert(relocations, from .. ">" .. to); party.lastNodeId = from; party.nodeId = to end}
        ''')
        for name in ('TacticalGearRunDomainLogic', 'TacticalGearCombatDomainLogic', 'CombatTacticalAutoRuleLogic',
                     'TacticalGearAutoLogic', 'TacticalGearLedgerSupportLogic'):
            self.h.load_class(name)

    def run_lua(self, body):
        self.lua.execute(body)

    def test_loadout_accepts_distinct_kinds_and_rejects_duplicates_and_overflow(self):
        self.run_lua('''
            local r = _TacticalGearRunDomainLogic
            assert(r:ParseLoadout("").ok and #r:ParseLoadout("").gearIds == 0)
            local ok = r:ParseLoadout("tg_heal_potion_2,tg_smoke_bomb_1,tg_scout_circle_1")
            assert(ok.ok and #ok.slots == 3 and ok.slots[1].state == "READY" and ok.costs.tg_heal_potion_2 == 1)
            assert(r:ParseLoadout("tg_heal_potion_1,tg_heal_potion_3").code == "TACTICAL_LOADOUT_KIND_DUPLICATE")
            assert(r:ParseLoadout("tg_heal_potion_1,tg_smoke_bomb_1,tg_scout_circle_1,tg_trap_kit_1").code
                == "TACTICAL_LOADOUT_TOO_MANY")
            assert(r:ParseLoadout("nope").code == "TACTICAL_GEAR_UNKNOWN")
            assert(r:BuildPartyGear(r:ParseLoadout(""), "") == nil)
        ''')

    def test_old_run_without_gear_projects_nothing_and_never_refunds(self):
        self.run_lua('''
            local r = _TacticalGearRunDomainLogic
            local party = {partyId="P", nodeId="B"}
            assert(r:ProjectClientGear(party) == nil)
            assert(r:FindReadySlot(party, 1, "COMBAT") == nil)
            assert(r:GetActiveScout(party) == nil)
            local refund = _TacticalGearLedgerSupportLogic:RefundLoadout(party, nil, nil, "run")
            assert(refund.ok and refund.mutated == false)
            assert(r:ProjectClientOwnTraps({parties={}}, party) == nil)
        ''')

    def test_trap_damage_is_reduced_by_agility_with_floor(self):
        self.run_lua('''
            local r = _TacticalGearRunDomainLogic
            local trap = {effectBp=5000}
            local function victim(agi) return {snapshots={{stats={agi=agi}},{stats={agi=agi}}}} end
            assert(r:ComputeTrapDamageBp(trap, victim(0)) == 5000)
            assert(r:ComputeTrapDamageBp(trap, victim(20)) == 3500)
            assert(r:ComputeTrapDamageBp(trap, victim(200)) == 2000)
            assert(r:ComputeTrapDamageBp({effectBp=3000}, victim(200)) == 2000)
        ''')

    def test_trap_triggers_only_for_other_expeditions_and_never_kills(self):
        self.run_lua('''
            local committed = nil
            _ExplorationPartyHpDomainLogic = {
                BuildPartyHpPlan=function(_, party) return {ok=true, canonical={orderedIds={"a","b","c"}},
                    memberHpBp={a=10000, b=50, c=0}} end,
                BuildCommitPlan=function(_, plan, map) return map end,
                CommitPartyHpPlan=function(_, party, map) committed = map; return {ok=true} end}
            local r = _TacticalGearRunDomainLogic
            local owner = {partyId="P", nodeId="B", state="ACTIVE"}
            local rival = {partyId="R", nodeId="B", state="ACTIVE", snapshots={}}
            local manual = {turn=3, parties={P=owner, R=rival}, playerPartyId="P"}
            assert(r:PlaceTrap(manual, owner, gearCatalog.tg_trap_kit_3).ok)
            assert(not r:CanPlaceTrapHere(manual, owner))
            assert(r:TriggerTrapOnArrival(manual, owner, "B") == nil)
            local hit = r:TriggerTrapOnArrival(manual, rival, "B")
            assert(hit.ok and committed.a == 5000 and committed.b == 50 and committed.c == 0)
            assert(manual.tacticalTraps.B.state == "TRIGGERED" and owner.tacticalTrapNoticeSequence == 1)
            assert(r:TriggerTrapOnArrival(manual, rival, "B") == nil)
            assert(not r:PlaceTrap(manual, {partyId="P", nodeId="A"}, gearCatalog.tg_trap_kit_1).ok)
            assert(not r:PlaceTrap(manual, {partyId="P", nodeId="E"}, gearCatalog.tg_trap_kit_1).ok)
        ''')

    def test_live_heal_caps_and_skips_fallen_and_receipt_is_idempotent(self):
        # The slot keeps the kind saved before the 2026-10-24 rename (HEAL_POTION); it still heals as a recovery circle.
        self.run_lua('''
            _HeadlessCombatLogic = {IsLiveBattleFinished=function(_, rt) return rt.terminal == true end}
            local party = {partyId="P", nodeId="B", commandIndex=2,
                tacticalGear={slots={{gearId="tg_heal_potion_1", kind="HEAL_POTION", tier=1, useContext="COMBAT", state="READY"}}}}
            local units = {
                {id="u1", team="PARTY", alive=true, hp=100, maxHp=1000},
                {id="u2", team="PARTY", alive=true, hp=950, maxHp=1000},
                {id="u3", team="PARTY", alive=false, hp=0, maxHp=1000},
                {id="m1", team="MONSTER", alive=true, hp=500, maxHp=500}}
            local manual = {turn=1, playerPartyId="P", parties={P=party},
                liveCombat={streamId="live:r:1:1", runtime={currentTick=10, units=units, cues={}}}}
            local c = _TacticalGearCombatDomainLogic
            local used = c:UseInLiveCombat(manual, "live:r:1:1", 1, "act-1")
            assert(used.ok and used.tick == 11 and party.tacticalGear.slots[1].state == "USED")
            assert(units[1].hp == 400 and units[2].hp == 1000 and units[3].hp == 0 and units[4].hp == 500)
            local again = c:UseInLiveCombat(manual, "live:r:1:1", 1, "act-1")
            assert(again.ok and again.duplicate == true and units[1].hp == 400)
            assert(c:UseInLiveCombat(manual, "live:r:1:1", 1, "act-2").code == "TACTICAL_GEAR_SLOT_INVALID")
            assert(c:UseInLiveCombat(manual, "other", 1, "act-3").code == "BATTLE_REPLAY_ID_MISMATCH")
        ''')

    def test_smoke_ends_live_fight_with_retreat_and_refuses_boss_seats(self):
        self.run_lua('''
            _HeadlessCombatLogic = {IsLiveBattleFinished=function(_, rt) return rt.terminal == true end}
            local function setup(kind)
                local party = {partyId="P", nodeId="C", lastNodeId="B", state="ACTIVE",
                    pendingNodeBattle=kind and {encounterKind=kind} or nil,
                    tacticalGear={slots={{gearId="tg_smoke_bomb_2", kind="SMOKE_BOMB", tier=2, useContext="COMBAT", state="READY"}}}}
                return party, {turn=1, playerPartyId="P", parties={P=party},
                    liveCombat={streamId="s", runtime={currentTick=4, units={}, cues={}}}}
            end
            local c = _TacticalGearCombatDomainLogic
            local party, manual = setup("MONSTER")
            assert(c:UseInLiveCombat(manual, "s", 1, "a").ok)
            local rt = manual.liveCombat.runtime
            assert(rt.terminal == true and rt.winner == "RETREAT" and rt.endTick == 5)
            assert(manual.liveCombat.retreat.moveCredits == gearCatalog.tg_smoke_bomb_2.moveCredits)
            local bossParty, bossManual = setup("HIDDEN_BOSS")
            assert(c:UseInLiveCombat(bossManual, "s", 1, "a").code == "TACTICAL_SMOKE_NOT_ALLOWED")
            assert(bossParty.tacticalGear.slots[1].state == "READY")
        ''')

    def test_retreat_moves_step_back_grant_credits_and_vanish_when_surrounded(self):
        self.run_lua('''
            local c = _TacticalGearCombatDomainLogic
            -- Tier 1: automatic step to the previous node.
            local p1 = {partyId="P", nodeId="C", lastNodeId="B", state="ACTIVE"}
            local m1 = {parties={P=p1}}
            assert(c:BeginRetreatMoves(m1, p1, gearCatalog.tg_smoke_bomb_1, "x").detail == "step:B")
            assert(p1.nodeId == "B" and p1.tacticalRetreat == nil)
            -- Tier 1 with the previous node full: one free move instead.
            local p2 = {partyId="P", nodeId="C", lastNodeId="B", state="ACTIVE"}
            local blockers = {}
            for i = 1, rules_capacity do blockers["X" .. i] = {partyId="X" .. i, nodeId="B", state="ACTIVE"} end
            blockers.P = p2
            local m2 = {parties=blockers}
            assert(c:BeginRetreatMoves(m2, p2, gearCatalog.tg_smoke_bomb_1, "x").detail == "moves:1")
            assert(c:IsRetreatMovePending(p2))
            -- Tier 3: two moves; the first is a waypoint, the second ends the retreat.
            local p3 = {partyId="P", nodeId="C", lastNodeId="B", state="ACTIVE"}
            local m3 = {parties={P=p3}}
            local credits = gearCatalog.tg_smoke_bomb_3.moveCredits
            assert(c:BeginRetreatMoves(m3, p3, gearCatalog.tg_smoke_bomb_3, "x").detail == "moves:" .. credits)
            p3.nodeId = "B"
            assert(c:ConsumeRetreatMove(m3, p3) == true and p3.tacticalRetreat.remainingMoves == credits - 1)
            p3.nodeId = "E"
            assert(c:ConsumeRetreatMove(m3, p3) == false and p3.tacticalRetreat == nil)
        ''')

    def test_shared_boss_retreat_pays_unpaid_contribution_once(self):
        self.run_lua('''
            local recovered = {}
            _ManualRewardSummaryDomainLogic = {
                AddRecoveredResources=function(_, party, amounts) for k, v in pairs(amounts) do recovered[k] = (recovered[k] or 0) + v end end,
                BuildSharedBossResourceBundle=function() return {resources={low_mana_stone=10, mid_mana_stone=4}} end}
            local c = _TacticalGearCombatDomainLogic
            local party = {partyId="P"}
            local encounter = {bossKind="MAIN", maxHp=1000, contributionLedger={P={damage=250, tanking=80, healing=12}}}
            local paid = c:PaySharedBossRetreatShare({environment={}}, party, encounter)
            assert(paid.ok and paid.shareBp == 2500)
            -- The whole participation is settled: a later kill split counts only contribution earned afterwards.
            assert(encounter.contributionLedger.P.paidTanking == 80 and encounter.contributionLedger.P.paidHealing == 12)
            assert(recovered.low_mana_stone == 2 and recovered.mid_mana_stone == 1)
            assert(encounter.contributionLedger.P.paidDamage == 250 and encounter.retreatPaidUnits.low_mana_stone == 2)
            local again = c:PaySharedBossRetreatShare({environment={}}, party, encounter)
            assert(again.shareBp == 0 and recovered.low_mana_stone == 2)
        ''')

    def test_auto_heal_needs_low_average_and_a_forecast_loss_and_smoke_needs_fallen(self):
        self.run_lua('''
            local a = _CombatTacticalAutoRuleLogic
            local rules = {checkIntervalMs=100, forecastWindowTicks=10, healAverageHpBp=4000, smokeFallenMembers=2,
                smokeEnemyHpBp=2500, heal={slotIndex=1, gearId="tg_heal_potion_1", tier=1, effectBp=3000},
                smoke={slotIndex=2, gearId="tg_smoke_bomb_1", tier=1}}
            local checker = a:Begin(rules, 100)
            local party = {team="PARTY", alive=true, hp=900, maxHp=1000}
            local enemy = {team="MONSTER", alive=true, hp=1000, maxHp=1000}
            local units = {party, enemy}
            local cues = {}
            assert(a:Check(checker, units, cues, 1) == "")
            party.hp = 300
            -- Low HP while trading damage evenly against a full-HP enemy: the forecast says loss.
            enemy.hp = 990
            assert(a:Check(checker, units, cues, 2) == "")
            assert(party.hp == 600 and #checker.uses == 1 and checker.uses[1].gearId == "tg_heal_potion_1")
            -- Heal is single use.
            party.hp = 100
            a:Check(checker, units, cues, 3)
            assert(#checker.uses == 1)
            -- Smoke: two fallen and the enemy still above 25%.
            local dead1 = {team="PARTY", alive=false, hp=0, maxHp=1000}
            local dead2 = {team="PARTY", alive=false, hp=0, maxHp=1000}
            table.insert(units, dead1); table.insert(units, dead2)
            assert(a:Check(checker, units, cues, 4) == "RETREAT" and #checker.uses == 2)
            assert(a:Begin({}, 100) == nil)
        ''')

    def test_auto_heal_holds_when_winning(self):
        self.run_lua('''
            local a = _CombatTacticalAutoRuleLogic
            local checker = a:Begin({checkIntervalMs=100, forecastWindowTicks=10, healAverageHpBp=4000,
                heal={slotIndex=1, gearId="tg_heal_potion_1", tier=1, effectBp=3000}}, 100)
            local party = {team="PARTY", alive=true, hp=400, maxHp=1000}
            local enemy = {team="MONSTER", alive=true, hp=1000, maxHp=1000}
            a:Check(checker, {party, enemy}, {}, 1)
            party.hp = 350; enemy.hp = 100
            assert(a:Check(checker, {party, enemy}, {}, 2) == "" and #checker.uses == 0 and party.hp == 350)
        ''')

    def test_auto_retreat_prefers_unoccupied_then_port_then_previous(self):
        self.run_lua('''
            local auto = _TacticalGearAutoLogic
            local party = {partyId="P", nodeId="B", lastNodeId="C", state="ACTIVE"}
            local run = {graph={adjacency=graph}, parties={P=party}}
            -- E is the PORT and empty: it wins over the previous node C and the entrance A.
            assert(auto:ChooseRetreatNeighbor(run, party) == "E")
            run.parties.R = {partyId="R", nodeId="E", state="ACTIVE"}
            -- E occupied: an unoccupied neighbour wins; A and C are equally far from the port, C is the previous node.
            assert(auto:ChooseRetreatNeighbor(run, party) == "C")
        ''')


    def test_craft_refuses_an_action_id_that_already_paid_for_another_recipe(self):
        # Cost receipts are per action: a reused id would skip the charge yet pass a new per-gear grant receipt.
        self.h.load_class('WorkshopApplicationLogic')
        self.run_lua('''
            local log = {}
            local inventoryData = {appliedOps={}, stackables={}}
            local inventory = {GetData=function() return inventoryData end, GetStackableAmount=function() return 0 end}
            local resources = {GetData=function() return {gold=999999, wallet={}} end}
            local owner = {GetComponent=function(_, name)
                return name == "script.PlayerInventoryComponent" and inventory or resources end}
            _TacticalGearCatalogLogic.BuildCraftCost = function() return {gold=2000, low_ore=20} end
            _ResourceLedgerSupportLogic = {
                BuildOperationId=function(_, op, part) return op .. ":" .. part end,
                Spend=function() return {ok=true, code="OK", mutated=false} end,
                Grant=function() table.insert(log, "grant") return {ok=true, code="OK", mutated=true} end}
            _PersistenceDomainRegistryLogic = {ResourcesKey="Resources", InventoryKey="Inventory"}
            _PersistenceUnitOfWorkLogic = {
                Begin=function() return {ok=true} end,
                Rollback=function() table.insert(log, "rollback") end,
                Commit=function() table.insert(log, "commit") return {ok=true} end}
            local result = _WorkshopApplicationLogic:CraftTacticalGear(owner, "tg_scout_circle_1", 1, "X")
            assert(result.ok == false and result.code == "ACTION_ID_REUSED", tostring(result.code))
            assert(#log == 1 and log[1] == "rollback", table.concat(log, ","))
        ''')

    def test_loadout_picks_stay_with_their_member_step_host(self):
        # Dispatch and league entry share one loadout logic; picks never leak into the other start request.
        self.lua.execute('_TacticalLoadoutUILogic = nil')
        self.h.load_class('TacticalLoadoutUILogic')
        self.run_lua('''
            _EntityService = {GetEntityByPath=function() return nil end}
            _UserService = {LocalPlayer=nil}
            _PresentationCopyCatalogLogic = {Text=function(_, key) return key end, Format=function(_, key) return key end}
            local l = _TacticalLoadoutUILogic
            l.Dto = {slotCount=3, gear={
                {gearId="tg_heal_potion_1", kind="RECOVERY_CIRCLE", tier=1, owned=2},
                {gearId="tg_smoke_bomb_1", kind="SMOKE_BOMB", tier=1, owned=1},
                {gearId="tg_smoke_bomb_2", kind="SMOKE_BOMB", tier=2, owned=1}}}
            l.Slots = {"", "", ""}
            l:Refresh("DISPATCH")
            l:OpenPicker(1) l:Choose("RECOVERY_CIRCLE", 1)
            l:OpenPicker(2) l:Choose("SMOKE_BOMB", 1)
            l:OpenPicker(3) l:Choose("SMOKE_BOMB", 2)
            assert(l:GetLoadoutCsv("DISPATCH") == "tg_heal_potion_1,tg_smoke_bomb_1", l:GetLoadoutCsv("DISPATCH"))
            assert(l:GetLoadoutCsv("LEAGUE") == "")
            l:Refresh("LEAGUE")
            assert(l:GetLoadoutCsv("LEAGUE") == "" and l:GetLoadoutCsv("DISPATCH") == "")
            l:OpenPicker(1) l:Choose("SMOKE_BOMB", 2)
            l:Refresh("LEAGUE")
            assert(l:GetLoadoutCsv("LEAGUE") == "tg_smoke_bomb_2")
        ''')

    def test_loadout_skips_disabled_gear_and_spends_carried_stock(self):
        # Disabled gear stays owned but the server refuses it at start; a sent loadout drops local stock.
        self.lua.execute('_TacticalLoadoutUILogic = nil')
        self.h.load_class('TacticalLoadoutUILogic')
        self.run_lua('''
            _EntityService = {GetEntityByPath=function() return nil end}
            _UserService = {LocalPlayer=nil}
            _PresentationCopyCatalogLogic = {Text=function(_, key) return key end, Format=function(_, key) return key end}
            local l = _TacticalLoadoutUILogic
            l.Dto = {slotCount=3, gear={
                {gearId="tg_heal_potion_1", kind="RECOVERY_CIRCLE", tier=1, owned=2, craftable=true},
                {gearId="tg_smoke_bomb_1", kind="SMOKE_BOMB", tier=1, owned=1, craftable=true},
                {gearId="tg_trap_kit_1", kind="TRAP_KIT", tier=1, owned=3, craftable=false}}}
            l.Slots = {"", "", ""}
            l:Refresh("DISPATCH")
            l:OpenPicker(1) l:Choose("RECOVERY_CIRCLE", 1)
            l:OpenPicker(2) l:Choose("SMOKE_BOMB", 1)
            l:OpenPicker(3) l:Choose("TRAP_KIT", 1)
            assert(l.Slots[3] == "", "disabled gear must not be picked")
            l.Slots[3] = "tg_trap_kit_1"
            assert(l:GetLoadoutCsv("DISPATCH") == "tg_heal_potion_1,tg_smoke_bomb_1", l:GetLoadoutCsv("DISPATCH"))
            assert(l:ConsumeLoadoutCsv("DISPATCH") == "tg_heal_potion_1,tg_smoke_bomb_1")
            -- The last smoke bomb left with the run; the potion still has one in stock.
            assert(l:GetLoadoutCsv("DISPATCH") == "tg_heal_potion_1", l:GetLoadoutCsv("DISPATCH"))
            assert(l:FindById("tg_trap_kit_1").owned == 3)
        ''')

    def test_bag_potions_parse_apart_from_slots_and_drop_for_automatic_runs(self):
        self.run_lua('''
            local r = _TacticalGearRunDomainLogic
            local cap = _ExplorationRuleCatalogLogic:GetInteger("HEALING_POTION_CARRY_MAX")
            local ok = r:ParseLoadout("tg_heal_potion_1,tg_smoke_bomb_1,tg_scout_circle_1,healing_potion_1*2,healing_potion_3*" .. cap)
            assert(ok.ok and #ok.slots == 3 and #ok.bagItems == 2, tostring(ok.code))
            assert(ok.slots[1].kind == "RECOVERY_CIRCLE" and ok.costs.healing_potion_1 == 2 and ok.costs.healing_potion_3 == cap)
            assert(r:ParseLoadout("healing_potion_1*" .. (cap + 1)).code == "TACTICAL_BAG_COUNT_INVALID")
            assert(r:ParseLoadout("healing_potion_1*0").code == "TACTICAL_BAG_COUNT_INVALID")
            assert(r:ParseLoadout("healing_potion_1*1,healing_potion_1*2").code == "TACTICAL_BAG_ITEM_DUPLICATE")
            assert(r:ParseLoadout("tg_smoke_bomb_1*2").code == "TACTICAL_GEAR_COUNT_INVALID")
            local auto = r:WithoutBagItems(ok)
            assert(#auto.bagItems == 0 and #auto.slots == 3 and auto.costs.healing_potion_1 == nil and auto.costs.tg_smoke_bomb_1 == 1)
            assert(r:BuildPartyGear(r:ParseLoadout("healing_potion_2*1"), "op") == nil)
        ''')

    def test_bag_potion_heals_the_chosen_member_once_and_never_wastes(self):
        self.run_lua('''
            local r = _TacticalGearRunDomainLogic
            _RequestPayloadCodecLogic = {DecodeRequestJson=function(_, raw) return decoded[raw] end}
            decoded = {a={sourceKey="I:healing_potion_2", characterId="m1"}, full={sourceKey="I:healing_potion_2", characterId="m2"},
                circle={sourceKey="I:tg_heal_potion_1", characterId="m1"}}
            _ManualProgressionCargoSupportLogic = {EnsureRecoveredItems=function() return {ok=true} end,
                BuildRecoveredItemKey=function(_, item) return item.templateId end}
            healed = {}
            _ExplorationPartyHpDomainLogic = {ApplyMemberHealBp=function(_, party, id, bp)
                table.insert(healed, id .. ":" .. bp)
                if id == "m2" then return {ok=true, beforeBp=8000, afterBp=8000} end
                return {ok=true, beforeBp=0, afterBp=bp} end}
            local party = {partyId="P", state="ACTIVE", recoveredItems={rows={
                {kind="CONSUMABLE", templateId="healing_potion_2", quantity=2},
                {kind="CONSUMABLE", templateId="tg_heal_potion_1", quantity=1}}}}
            local manual = {playerPartyId="P", parties={P=party}}
            assert(r:ApplyBagPotion(manual, "full").code == "BAG_POTION_NO_EFFECT")
            assert(party.recoveredItems.rows[1].quantity == 2)
            assert(r:ApplyBagPotion(manual, "circle").code == "BAG_ITEM_NOT_USABLE")
            assert(r:ApplyBagPotion(manual, "a").ok and party.recoveredItems.rows[1].quantity == 1)
            assert(healed[#healed] == "m1:" .. gearCatalog.healing_potion_2.effectBp)
            assert(r:ApplyBagPotion(manual, "a").ok and #party.recoveredItems.rows == 1)
            assert(r:ApplyBagPotion(manual, "a").code == "BAG_ITEM_STALE")
            manual.autoMode = true
            assert(r:ApplyBagPotion(manual, "a").code == "BAG_STATE_INVALID")
        ''')

    def test_cancel_refund_returns_only_potions_still_in_the_bag(self):
        self.run_lua('''
            granted = nil
            _ResourceLedgerSupportLogic = {Grant=function(_, res, inv, op, amounts) granted = amounts return {ok=true, mutated=true} end}
            local party = {partyId="P",
                tacticalGear={slots={{gearId="tg_smoke_bomb_1", state="USED"}}},
                carriedBagItems={schemaVersion=1, operationId="op", items={healing_potion_1=3, healing_potion_2=1}},
                recoveredItems={rows={{kind="CONSUMABLE", templateId="healing_potion_1", quantity=2}}}}
            local refund = _TacticalGearLedgerSupportLogic:RefundLoadout(party, {}, {}, "run")
            assert(refund.ok and refund.mutated)
            assert(granted.tg_smoke_bomb_1 == 1 and granted.healing_potion_1 == 2 and granted.healing_potion_2 == nil)
        ''')

    def test_potion_picker_counts_ride_only_the_manual_start(self):
        self.lua.execute('_TacticalLoadoutUILogic = nil')
        self.h.load_class('TacticalLoadoutUILogic')
        self.run_lua('''
            _EntityService = {GetEntityByPath=function() return nil end}
            _UserService = {LocalPlayer=nil}
            _PresentationCopyCatalogLogic = {Text=function(_, key) return key end, Format=function(_, key) return key end}
            local l = _TacticalLoadoutUILogic
            l.Dto = {slotCount=3, potionCarryMax=5, gear={
                {gearId="tg_smoke_bomb_1", kind="SMOKE_BOMB", tier=1, owned=1},
                {gearId="healing_potion_1", kind="HEALING_POTION", tier=1, owned=7},
                {gearId="healing_potion_2", kind="HEALING_POTION", tier=2, owned=1},
                {gearId="healing_potion_3", kind="HEALING_POTION", tier=3, owned=0}}}
            l.Slots = {"", "", ""}
            l:Refresh("DISPATCH")
            l:OpenPicker(1) l:Choose("SMOKE_BOMB", 1)
            for i = 1, 9 do l:StepPotion(1, 1) end
            l:StepPotion(2, 1) l:StepPotion(2, 1) l:StepPotion(3, 1)
            assert(l:PotionCount(1) == 5 and l:PotionCount(2) == 1 and l:PotionCount(3) == 0)
            assert(l:GetLoadoutCsv("DISPATCH", false) == "tg_smoke_bomb_1")
            assert(l:GetLoadoutCsv("DISPATCH", true) == "tg_smoke_bomb_1,healing_potion_1*5,healing_potion_2*1",
                l:GetLoadoutCsv("DISPATCH", true))
            assert(l:ConsumeLoadoutCsv("DISPATCH", true) == "tg_smoke_bomb_1,healing_potion_1*5,healing_potion_2*1")
            assert(l:FindById("healing_potion_1").owned == 2 and l:FindById("healing_potion_2").owned == 0)
            assert(l:PotionCount(1) == 0 and l:GetLoadoutCsv("DISPATCH", true) == "")
            l:StepPotion(1, 1)
            l:Refresh("LEAGUE")
            assert(l:PotionCount(1) == 0)
        ''')

if __name__ == '__main__':
    unittest.main()
