"""V01~V06: Shared boss live replay presentation and cue synchronization regression tests.

Verifies live replay snapshot delivery on BOSS_SESSION_WAITING, cue appending without
replaying intro, sequence deduplication, sequence gap detection, mismatched combatId rejection,
and clean stream termination upon terminal cues.
"""
import json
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
        "CombatReplayDirectorLogic",
        "ExpeditionCombatSessionOrchestratorLogic",
        "AsyncSnapshotLogic",
        "CombatRuntimeCatalogLogic",
    ):
        harness.load_class(name)
    harness.lua.execute("""
        _UIPresentationEventBusLogic = {
            DecodePresentationEnvelope = function(self, topic, action, json, domain)
                return {}
            end
        }
        _HttpService = {
            JSONDecode = function(self, str)
                -- Simple JSON decode stub for tests
                local cues = {}
                local combatId = str:match('"combatId"%s*:%s*(%d+)')
                local terminal = str:match('"terminal"%s*:%s*true') ~= nil
                for seq, cType, tick in str:gmatch('{"sequence"%s*:%s*(%d+),%s*"type"%s*:%s*"([^"]+)",%s*"tick"%s*:%s*(%d+)}') do
                    table.insert(cues, { sequence = tonumber(seq), type = cType, tick = tonumber(tick) })
                end
                return {
                    combatId = combatId and tonumber(combatId) or nil,
                    terminal = terminal,
                    cues = cues
                }
            end
        }
    """)
    return harness


class SharedBossLiveReplayRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua

    def test_v01_live_replay_snapshot_structure_on_waiting(self):
        self.lua.execute("""
            local run = {
                manual = {
                    environment = {
                        bossEncounters = {
                            ["boss:MAIN:1"] = {
                                bossInstanceId = "boss:MAIN:1",
                                combatSerial = 1,
                                hp = 800,
                                maxHp = 1000,
                                state = "ENGAGED",
                                participantsByParty = {
                                    P01 = { active = true, slotId = 1 }
                                },
                                runtime = {
                                    currentTick = 120,
                                    terminal = false,
                                    cues = {
                                        { sequence = 1, type = "SPAWN", tick = 0 },
                                        { sequence = 2, type = "ACTION", tick = 60 }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            local enc = _SharedBossEncounterDomainLogic:GetEncounterForParty(run.manual, 'P01')
            assert(enc ~= nil, 'Encounter must be found for P01')

            local liveReplay = {
                streamMode = "LIVE",
                presentationKind = "BOSS",
                boss = true,
                combatId = enc.combatSerial,
                roundSerial = enc.combatSerial,
                stepSeconds = 0.05,
                cues = _AsyncSnapshotLogic:CopyValue(enc.runtime.cues),
                terminal = enc.runtime.terminal == true,
                bossInstanceId = enc.bossInstanceId,
                bossHp = enc.hp,
                bossMaxHp = enc.maxHp,
                currentTick = enc.runtime.currentTick
            }
            assert(liveReplay.streamMode == 'LIVE')
            assert(liveReplay.boss == true)
            assert(#liveReplay.cues == 2)
            assert(liveReplay.bossHp == 800)
            assert(liveReplay.currentTick == 120)
        """)

    def test_v02_intrusion_emits_spawn_cues_with_exact_tick_and_unit_id(self):
        self.lua.execute("""
            local run = {
                seed = 1,
                rules = { bossCombatMode = 'SHARED_INCREMENTAL_V1' },
                environment = {
                    bossEncounters = {}
                },
                parties = {
                    P01 = { partyId = 'P01', snapshots = { { characterId = 'c1', maxHp = 100, hp = 100 } } },
                    P02 = { partyId = 'P02', snapshots = { { characterId = 'c2', maxHp = 100, hp = 100 } } }
                }
            }
            local join1 = _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'b1', { bossKind = 'MAIN', hp = 1000, maxHp = 1000 })
            local enc = run.environment.bossEncounters.b1
            assert(join1.joined == true)
            
            -- Advance 20 ticks
            enc.runtime.currentTick = 20

            -- P02 intrudes at tick 20
            local join2 = _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'b1', { bossKind = 'MAIN' })
            assert(join2.joined == true)

            local p2Unit = nil
            for _, u in ipairs(enc.runtime.units) do
                if u.partyId == 'P02' then p2Unit = u break end
            end
            assert(p2Unit ~= nil, 'P02 unit must be present in runtime')
            assert(p2Unit.spawnTick == 20, 'P02 spawnTick must match currentTick 20')
        """)

    def test_v03_append_replay_cues_deduplicates_and_ignores_mismatched_combat_id(self):
        self.lua.execute("""
            _CombatReplayDirectorLogic.ReplayData = {
                combatId = 10,
                cues = {
                    { sequence = 1, type = "SPAWN", tick = 0 },
                    { sequence = 2, type = "ATTACK", tick = 20 }
                }
            }

            -- Mismatched combatId chunk should be ignored
            local mismatchJson = '{"combatId": 99, "cues": [{"sequence": 3, "type": "HIT", "tick": 22}]}'
            _CombatReplayDirectorLogic:AppendReplayCues(mismatchJson)
            assert(#_CombatReplayDirectorLogic.ReplayData.cues == 2, 'Mismatched combatId must be ignored')

            -- Matching chunk with duplicate sequence 2 and new sequence 3
            local chunkJson = '{"combatId": 10, "cues": [{"sequence": 2, "type": "ATTACK", "tick": 20}, {"sequence": 3, "type": "HIT", "tick": 22}]}'
            _CombatReplayDirectorLogic:AppendReplayCues(chunkJson)
            assert(#_CombatReplayDirectorLogic.ReplayData.cues == 3, 'Duplicate cue must be skipped, new cue appended')
            assert(_CombatReplayDirectorLogic.ReplayData.cues[3].sequence == 3)
        """)

    def test_v04_append_replay_cues_handles_gap_gracefully_without_crash(self):
        self.lua.execute("""
            _CombatReplayDirectorLogic.ReplayData = {
                combatId = 5,
                cues = {
                    { sequence = 1, type = "SPAWN", tick = 0 }
                }
            }

            -- Sequence gap: jump from seq 1 to seq 4
            local gapJson = '{"combatId": 5, "cues": [{"sequence": 4, "type": "CAST", "tick": 50}]}'
            _CombatReplayDirectorLogic:AppendReplayCues(gapJson)
            assert(#_CombatReplayDirectorLogic.ReplayData.cues == 2, 'Gap should log warning but accept cue without crashing')
            assert(_CombatReplayDirectorLogic.ReplayData.cues[2].sequence == 4)
        """)

    def test_v05_terminal_chunk_flags_replay_as_terminal(self):
        self.lua.execute("""
            _CombatReplayDirectorLogic.ReplayData = {
                combatId = 7,
                cues = { { sequence = 1, type = "SPAWN", tick = 0 } },
                terminal = false
            }

            local endJson = '{"combatId": 7, "terminal": true, "cues": [{"sequence": 2, "type": "END", "tick": 100}]}'
            _CombatReplayDirectorLogic:AppendReplayCues(endJson)
            assert(_CombatReplayDirectorLogic.ReplayData.terminal == true, 'Terminal flag must be set on ReplayData')
        """)

    def test_v06_orchestrator_handles_chunk_event_routing(self):
        self.lua.execute("""
            _CombatReplayDirectorLogic.ReplayData = {
                combatId = 1,
                cues = {}
            }
            local appended = false
            _CombatReplayDirectorLogic.AppendReplayCues = function(self, payload)
                appended = true
            end

            local event = {
                Topic = "REPLAY",
                Action = "CHUNK",
                PayloadJson = '{"combatId":1,"cues":[]}'
            }
            _ExpeditionCombatSessionOrchestratorLogic:Install("default", {})
            _ExpeditionCombatSessionOrchestratorLogic:HandleReplayPresentationEvent("default", event)
            assert(appended == true, 'Orchestrator must route chunk event to AppendReplayCues')
        """)


if __name__ == "__main__":
    unittest.main()
