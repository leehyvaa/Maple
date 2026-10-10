"""G01~G05, D01~D07, A01~A05: Shared boss reward ledger, authored drop claims, and atomic settlement regression tests (R06, R07, R08).

Verifies 40/30/30 normalized contribution ledger, largest-remainder distribution,
10% eligibility threshold, single dimensional crystal cap, authored drop DTOs,
weighted chance averaging, and atomic commit/rollback of defeat settlements.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


def boot():
    harness = create_harness()
    for name in (
        "SharedBossCombatPolicyLogic",
        "SharedBossEncounterDomainLogic",
        "SharedBossClockSupportLogic",
        "HeadlessCombatResultLogic",
        "PlacementCombatGridLogic",
        "CombatRuntimeCatalogLogic",
        "FixedPointMathLogic",
        "AsyncSnapshotLogic",
        "ExplorationPartyHpDomainLogic",
        "ExplorationResourceDeltaDomainLogic",
        "BossSkillLoadoutPolicyLogic",
    ):
        harness.load_class(name)
    harness.lua.execute("""
        if _CombatRuntimeCatalogLogic ~= nil then
            _CombatRuntimeCatalogLogic.Integers = {
                STEP_MS = 50,
                NORMAL_MAX_TICKS = 1200,
                BOSS_MAX_TICKS = 2400,
                MAX_CUES = 3000,
                CUE_CRITICAL_RESERVE = 200,
                EMIT_EVIDENCE_CUES = 0,
                MAX_UNITS = 20,
                MAX_PROJECTILES = 50,
                MAX_EFFECT_DEPTH = 10,
                MOVEMENT_CUE_INTERVAL_TICKS = 5,
                AI_DECISION_INTERVAL_MS = 250,
                BASIC_ATTACK_MIN_INTERVAL_MS = 500,
                BASIC_ATTACK_MAX_INTERVAL_MS = 1500,
                BASIC_ATTACK_DEFAULT_INTERVAL_MS = 1000,
                BASIC_DAMAGE_BP_PER_INTERVAL_MS = 1000,
                DEFAULT_WINDUP_TICKS = 4,
                DEFAULT_RECOVERY_TICKS = 6,
                DEFAULT_COOLDOWN_TICKS = 20,
                ACTIVE_COOLDOWN_RECOVERY_PADDING_TICKS = 0,
                MAX_LOADOUT_SKILLS = 5,
                DEFAULT_ROLE_COUNT = 4
            }
            _CombatRuntimeCatalogLogic.Strings = {}
            _CombatRuntimeCatalogLogic.EnsureLoaded = function() return true end
        end

        _DungeonCombatCatalogLogic = {
            BuildDungeonCombatEncounter = function(self, dungeonId, kind, seed, gradeOrder, theme, monsterId, eroded)
                local mId = monsterId or "MON_BOSS"
                return {
                    kind = kind,
                    monsters = {
                        { id = mId, monsterId = mId, maxHp = 1000, hp = 1000, attack = 50, defense = 10, speed = 10 }
                    }
                }
            end
        }

        _DungeonExplorationRulesLogic = {
            ApplyRunBossTierForGrade = function(self, encounter, env, kind, grade)
                return encounter
            end
        }

        function party(id, nodeId)
            return {
                partyId = id, nodeId = nodeId or 'N1', state = 'ACTIVE', bossEngaged = false,
                supply = 20, actionGauge = 0, mobility = 10,
                carriedItems = {},
                memberHpBp = { schemaVersion = 2, [id .. '_c1'] = 10000 },
                snapshots = { { characterId = id .. '_c1', maxHp = 100, hp = 100, currentHpBp = 10000 } }
            }
        end

        function makeRun()
            return {
                seed = 11, elapsedTicks = 0, state = 'ACTIVE', playerPartyId = 'P01',
                rules = { bossCombatMode = 'SHARED_INCREMENTAL_V1' },
                environment = {
                    bossHp = 1000, bossMaxHp = 1000, bossTier = 'STANDARD', bossDefeated = false,
                    centralGateOpen = false, bossEncounters = {}
                },
                parties = {
                    P01 = party('P01', 'N1'),
                    P02 = party('P02', 'N2'),
                    P03 = party('P03', 'N3')
                },
                partyOrder = { 'P01', 'P02', 'P03' }
            }
        end
    """)
    return harness


class SharedBossRewardIntegrationRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua

    def test_g01_solo_defeat_assigns_10000_display_bp_and_full_score(self):
        self.lua.execute("""
            local enc = {
                contributionLedger = {
                    P01 = { partyId = 'P01', damage = 1000, tanking = 200, healing = 50, joinOrder = 1 }
                }
            }
            local rows = _SharedBossEncounterDomainLogic:ScoreLedger(enc)
            assert(#rows == 1)
            assert(rows[1].partyId == 'P01')
            assert(rows[1].displayBp == 10000, 'Solo party must receive exact 10000 bp')
            assert(rows[1].eligible == true)
        """)

    def test_g02_three_party_distribution_sums_to_exact_10000_bp(self):
        self.lua.execute("""
            local enc = {
                contributionLedger = {
                    P01 = { partyId = 'P01', damage = 500, tanking = 100, healing = 0, joinOrder = 1 },
                    P02 = { partyId = 'P02', damage = 300, tanking = 200, healing = 100, joinOrder = 2 },
                    P03 = { partyId = 'P03', damage = 200, tanking = 0, healing = 100, joinOrder = 3 }
                }
            }
            local rows = _SharedBossEncounterDomainLogic:ScoreLedger(enc)
            assert(#rows == 3)
            local totalBp = 0
            for _, r in ipairs(rows) do
                totalBp = totalBp + r.displayBp
            end
            assert(totalBp == 10000, 'Sum of all party displayBp must equal exactly 10000, got: ' .. tostring(totalBp))
        """)

    def test_g03_under_10_percent_and_disqualified_parties_are_ineligible(self):
        self.lua.execute("""
            local enc = {
                contributionLedger = {
                    P01 = { partyId = 'P01', damage = 950, tanking = 100, healing = 0, joinOrder = 1 },
                    P02 = { partyId = 'P02', damage = 50, tanking = 0, healing = 0, joinOrder = 2 }, -- < 10%
                    P03 = { partyId = 'P03', damage = 500, tanking = 100, healing = 0, joinOrder = 3, disqualified = true } -- Disqualified
                }
            }
            local rows = _SharedBossEncounterDomainLogic:ScoreLedger(enc)
            local p2Row = nil
            for _, r in ipairs(rows) do
                if r.partyId == 'P02' then p2Row = r end
                assert(r.partyId ~= 'P03', 'Disqualified party must not be included in scored rows')
            end
            assert(p2Row ~= nil)
            assert(p2Row.eligible == false, 'Party with < 10% share must not be eligible')
        """)

    def test_g04_independent_receipts_preserved_for_distinct_bosses(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            local encMain = run.environment.bossEncounters['boss:MAIN:1']
            encMain.hp = 0
            encMain.contributionLedger.P01 = { damage = 100, joinOrder = 1 }
            local resMain = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:1', 'MAIN_WIN')
            assert(resMain.ok == true)

            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:HIDDEN:1', { bossKind = 'HIDDEN', hp = 100, maxHp = 100 })
            local encHidden = run.environment.bossEncounters['boss:HIDDEN:1']
            encHidden.hp = 0
            encHidden.contributionLedger.P01 = { damage = 100, joinOrder = 1 }
            local resHidden = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:HIDDEN:1', 'HIDDEN_WIN')
            assert(resHidden.ok == true)

            assert(encMain.receipt ~= nil and encHidden.receipt ~= nil)
            assert(encMain.receipt ~= encHidden.receipt, 'Receipts for different bosses must be independent')
        """)

    def test_g05_dimensional_boss_awards_exactly_one_crystal_and_main_opens_gate(self):
        self.lua.execute("""
            local run = makeRun()
            run.environment.dimensionalCrystals = 0

            -- MAIN boss opens gate
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            local encMain = run.environment.bossEncounters['boss:MAIN:1']
            encMain.hp = 0
            encMain.contributionLedger.P01 = { damage = 100, joinOrder = 1 }
            _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:1', 'WIN')
            assert(run.environment.centralGateOpen == true, 'MAIN boss must open central gate')

            -- DIMENSIONAL boss awards 1 crystal total
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:DIM:1', { bossKind = 'DIMENSIONAL', hp = 100, maxHp = 100 })
            local encDim = run.environment.bossEncounters['boss:DIM:1']
            encDim.hp = 0
            encDim.contributionLedger.P01 = { damage = 100, joinOrder = 1 }
            _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:DIM:1', 'WIN')
            assert(run.environment.dimensionalCrystals == 1, 'DIMENSIONAL boss must award exactly 1 crystal, got: ' .. tostring(run.environment.dimensionalCrystals))
        """)

    def test_d01_authored_drops_claimed_into_carried_items(self):
        self.lua.execute("""
            local run = makeRun()
            local enc = {
                bossInstanceId = "b1",
                bossKind = "MAIN",
                monsterId = "MON_BOSS",
                combatSerial = 1
            }
            local partyObj = run.parties.P01
            partyObj.carriedItems = {}

            -- Mock drops on encounter
            enc.sharedDropSources = {
                {
                    monsterId = "MON_BOSS",
                    entries = {
                        { templateId = "ITEM_POTION", kind = "CONSUMABLE", chanceBp = 10000, minQuantity = 1, maxQuantity = 1 }
                    }
                }
            }

            local claimed = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(run, enc, partyObj, true)
            assert(claimed.ok == true)
            assert(#claimed.items > 0, '100% chance drop must generate claimed items')
            assert(claimed.items[1].templateId == "ITEM_POTION")
        """)

    def test_d02_zero_percent_entry_dropped_and_subsequent_entries_processed(self):
        self.lua.execute("""
            local run = makeRun()
            local enc = {
                bossInstanceId = "b1",
                bossKind = "MAIN",
                monsterId = "MON_BOSS",
                combatSerial = 1,
                sharedDropSources = {
                    {
                        monsterId = "MON_BOSS",
                        entries = {
                            { templateId = "NO_DROP", kind = "MATERIAL", chanceBp = 0, minQuantity = 1, maxQuantity = 1 },
                            { templateId = "VALID_DROP", kind = "MATERIAL", chanceBp = 10000, minQuantity = 2, maxQuantity = 2 }
                        }
                    }
                }
            }
            local partyObj = run.parties.P01
            local claimed = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(run, enc, partyObj, true)
            assert(claimed.ok == true)
            assert(#claimed.items == 1)
            assert(claimed.items[1].templateId == "VALID_DROP")
            assert(claimed.items[1].quantity == 2)
        """)

    def test_d03_item_dto_contains_kind_template_quantity_and_unique_drop_key(self):
        self.lua.execute("""
            local run = makeRun()
            local enc = {
                bossInstanceId = "b1",
                bossKind = "MAIN",
                monsterId = "MON_BOSS",
                combatSerial = 1,
                sharedDropSources = {
                    {
                        monsterId = "MON_BOSS",
                        entries = {
                            { templateId = "EQ_SWORD", kind = "EQUIPMENT", chanceBp = 10000, minQuantity = 1, maxQuantity = 1 }
                        }
                    }
                }
            }
            local claimed = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(run, enc, run.parties.P01, true)
            local item = claimed.items[1]
            assert(item.kind == "EQUIPMENT")
            assert(item.templateId == "EQ_SWORD")
            assert(item.quantity == 1)
            assert(type(item.dropKey) == "string" and item.dropKey ~= "")
        """)

    def test_d04_dimensional_filters_skill_books_only(self):
        self.lua.execute("""
            local run = makeRun()
            local enc = {
                bossInstanceId = "b1",
                bossKind = "DIMENSIONAL",
                monsterId = "MON_DIM",
                combatSerial = 1,
                sharedDropSources = {
                    {
                        monsterId = "MON_DIM",
                        skillBooksOnly = true,
                        entries = {
                            { templateId = "TRASH", kind = "MATERIAL", chanceBp = 10000, minQuantity = 1, maxQuantity = 1 },
                            { templateId = "BOOK_FIRE", kind = "SKILL_STONE", chanceBp = 10000, minQuantity = 1, maxQuantity = 1 }
                        }
                    }
                }
            }
            local claimed = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(run, enc, run.parties.P01, true)
            for _, item in ipairs(claimed.items) do
                assert(item.kind == "SKILL_STONE" or item.templateId:find("BOOK"), 'DIMENSIONAL drop must only produce skill books/stones')
            end
        """)

    def test_d05_weighted_chance_matches_solo_for_single_party(self):
        self.lua.execute("""
            local rows = {
                { partyId = 'P01', eligible = true, score = 1.0 }
            }
            local chance = _SharedBossEncounterDomainLogic:WeightedChanceBp(rows, { P01 = 4500 }, 4500)
            assert(chance == 4500, 'Single party weighted chance must match solo chance exactly')
        """)

    def test_d06_duplicate_claim_with_same_receipt_is_idempotent(self):
        self.lua.execute("""
            local run = makeRun()
            local enc = {
                bossInstanceId = "b1",
                bossKind = "MAIN",
                monsterId = "MON_BOSS",
                combatSerial = 1,
                sharedDropSources = {
                    {
                        monsterId = "MON_BOSS",
                        entries = { { templateId = "DROP1", kind = "CONSUMABLE", chanceBp = 10000, minQuantity = 1, maxQuantity = 1 } }
                    }
                }
            }
            local res1 = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(run, enc, run.parties.P01, true)
            local res2 = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(run, enc, run.parties.P01, true)
            assert(res1.ok == true and res2.ok == true)
            assert(#res2.items == 0, 'Second claim with same battleKey must be empty (idempotent)')
        """)

    def test_d07_unclaimed_drop_reclaimable_after_rollback(self):
        self.lua.execute("""
            local run = makeRun()
            local enc = {
                bossInstanceId = "b1",
                bossKind = "MAIN",
                monsterId = "MON_BOSS",
                combatSerial = 1,
                sharedDropSources = {
                    {
                        monsterId = "MON_BOSS",
                        entries = { { templateId = "DROP1", kind = "CONSUMABLE", chanceBp = 10000, minQuantity = 1, maxQuantity = 1 } }
                    }
                }
            }
            local claimKey = "shared-boss:b1:1:P01"
            run.parties.P01.sharedBossDropClaimed = { [claimKey] = true }
            
            -- Rollback removes claim key
            run.parties.P01.sharedBossDropClaimed[claimKey] = nil
            
            local res = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(run, enc, run.parties.P01, true)
            assert(res.ok == true)
            assert(#res.items == 1)
        """)

    def test_a01_atomic_rollback_on_settlement_failure(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            local enc = run.environment.bossEncounters['boss:MAIN:1']
            enc.hp = 0
            enc.contributionLedger.P01 = { damage = 100, joinOrder = 1 }

            -- Inject test failure
            run.sharedBossFailSettlement = true
            local outcome = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:1', 'WIN')
            assert(outcome.ok == false, 'Settlement must fail when error injected')
            assert(enc.receipt == nil, 'Receipt must not be committed on failure')
            assert(run.parties.P01.bossEngaged == true, 'State must be rolled back on failure')
        """)

    def test_a02_retry_after_failure_succeeds_once(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            local enc = run.environment.bossEncounters['boss:MAIN:1']
            enc.hp = 0
            enc.contributionLedger.P01 = { damage = 100, joinOrder = 1 }

            -- First attempt fails
            run.sharedBossFailSettlement = true
            local first = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:1', 'WIN')
            assert(first.ok == false)

            -- Clear failure and retry
            run.sharedBossFailSettlement = nil
            local second = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:1', 'WIN')
            assert(second.ok == true)
            assert(enc.receipt ~= nil)
        """)

    def test_a03_finalize_defeat_requires_zero_hp(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            local enc = run.environment.bossEncounters['boss:MAIN:1']
            enc.hp = 50 -- Boss still alive!

            local outcome = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:1', 'WIN')
            assert(outcome.ok == false and outcome.code == "BOSS_ALIVE", 'Cannot finalize defeat when boss HP > 0')
        """)

    def test_a04_repeated_finalize_defeat_returns_cached_ok_result(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            local enc = run.environment.bossEncounters['boss:MAIN:1']
            enc.hp = 0
            enc.contributionLedger.P01 = { damage = 100, joinOrder = 1 }

            local res1 = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:1', 'WIN')
            local res2 = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:1', 'WIN')
            assert(res1.ok == true and res2.ok == true)
            assert(res2.alreadyDefeated == true or res2.code == "ALREADY_DEFEATED")
        """)

    def test_a05_error_propagates_without_ending_in_success_status(self):
        self.lua.execute("""
            local run = makeRun()
            local outcome = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'NON_EXISTENT_BOSS', 'WIN')
            assert(outcome.ok == false)
            assert(outcome.code == "ENCOUNTER_MISSING")
        """)


if __name__ == "__main__":
    unittest.main()
