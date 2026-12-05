"""Progressive dungeon unlock (2026-10-11; merged-dungeon chain 2026-10-24).

Runs the authored DungeonUnlockPolicyLogic, the settlement GRANT_RESOURCES record helper, the resource
migration, the manual/auto start gates and the dispatch row renderer in Lua 5.4. The dungeon order is read
from the authored DungeonCatalogData.csv and the contribution threshold from ExplorationNumericRuleData.csv.
Since the 2026-10-24 merge the live chain is the fifteen merged rows; the twenty classic rows are retired
(dispatchable=false) and only feed the unlock derivation through their stored clears.
Native DataStorage, Maker rendering and button events are outside this fixture.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

CATALOGS = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def _rows(name):
    with (CATALOGS / name).open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def _lua_string(value):
    return "'" + value.replace('\\', '\\\\').replace("'", "\\'") + "'"


def _catalog_lua():
    entries = []
    for row in _rows('DungeonCatalogData.csv'):
        if row['enabled'] != 'true':
            continue
        entries.append('{dungeonId=%s,grade=%s,gradeOrder=%s,recommendedPower=%s,enabled=true,dispatchable=%s,'
                       'outerSourceDungeonId=%s,innerSourceDungeonId=%s}' % (
            _lua_string(row['dungeonId']), _lua_string(row['grade']), row['gradeOrder'], row['recommendedPower'],
            'false' if row['dispatchable'] == 'false' else 'true',
            _lua_string(row['outerSourceDungeonId']), _lua_string(row['innerSourceDungeonId'])))
    # A mutation rotation appears in GetDungeons() but must never join the chain.
    entries.append("{dungeonId='DUN_MUT_RUINS',grade='MUTATION',gradeOrder=5,recommendedPower=1,enabled=true}")
    return '{' + ','.join(entries) + '}'


def _threshold():
    for row in _rows('ExplorationNumericRuleData.csv'):
        if row['ruleId'] == 'DUNGEON_UNLOCK_BOSS_CONTRIBUTION_BP':
            return int(row['value'])
    raise AssertionError('DUNGEON_UNLOCK_BOSS_CONTRIBUTION_BP row missing')


def _base_harness():
    h = create_harness()
    h.lua.execute('''
        CATALOG_ROWS = %s
        _DungeonCatalogLogic = {DungeonOrder = {'order-token'},
            GetDungeons = function(self) return copy(CATALOG_ROWS) end,
            GetDungeon = function(self, id)
                for _, row in ipairs(CATALOG_ROWS) do if row.dungeonId == id then return copy(row) end end
                return nil
            end}
        _SquadRuleCatalogLogic = {GetLeagueSquadId = function() return 'LEAGUE' end}
        _ExplorationRuleCatalogLogic = {GetInteger = function(self, key)
            assert(key == 'DUNGEON_UNLOCK_BOSS_CONTRIBUTION_BP', key)
            return %d
        end}
        vrf = {}
        function log(message) table.insert(vrf, tostring(message)) end
    ''' % (_catalog_lua(), _threshold()))
    h.load_class('DungeonUnlockPolicyLogic')
    return h


SHARED_RUN = '''
    function sharedRun(dungeonId, state, displayBp, opts)
        opts = opts or {}
        local rows = {}
        if displayBp ~= nil then
            table.insert(rows, {partyId = 'P1', displayBp = displayBp, eligible = true, score = 1})
        end
        table.insert(rows, {partyId = 'NPC1', displayBp = 9000, eligible = true, score = 9})
        local manual = {playerPartyId = 'P1', rules = {bossCombatMode = 'SHARED_INCREMENTAL_V1'},
            parties = {P1 = {partyId = 'P1', state = state, bossContributionBp = opts.lastBossBp or 0,
                bossContributionForfeited = opts.forfeited == true}},
            environment = {bossEncounters = {
                ['boss-main'] = {bossKind = opts.kind or 'MAIN', state = 'DEFEATED',
                    settlementReceipt = {bossInstanceId = 'boss-main', bossKind = opts.kind or 'MAIN', rows = rows}}}}}
        local run = {runId = 'run-' .. dungeonId, dungeonId = dungeonId, rewardMode = opts.rewardMode or 'STANDARD',
            squadId = opts.squadId or 'SQ1'}
        if opts.auto then run.autoSimulation = {run = manual} else run.manual = manual end
        return run
    end
'''


class DungeonUnlockOrderRegression(unittest.TestCase):
    def test_linear_order_spans_all_grades_and_only_previous_clear_opens_next(self):
        h = _base_harness()
        h.lua.execute('''
            local policy = _DungeonUnlockPolicyLogic
            local order = policy:GetServerChainOrder()
            assert(#order == 15, 'the 15 merged dungeons form the live chain: ' .. #order)
            assert(order[1] == 'DUN_NLOW_FOREST' and order[2] == 'DUN_NLOW_SNOW' and order[5] == 'DUN_NLOW_RUINS')
            for _, id in ipairs(order) do assert(string.sub(id, 1, 8) ~= 'DUN_MUT_', 'mutation joined the chain') end
            -- The retired classic rows keep their own chain for stored clears.
            local legacyOrder = policy:GetLegacyChainOrder()
            assert(#legacyOrder == 20 and legacyOrder[1] == 'DUN_LOW_FOREST' and legacyOrder[20] == 'DUN_TOP_RUINS')
            -- The chain crosses grade boundaries: the last LOWER dungeon opens the first INTERMEDIATE one.
            local firstIntermediate = order[6]
            assert(string.sub(firstIntermediate, 1, 8) == 'DUN_NMID', firstIntermediate)
            local function count(set) local n = 0 for _ in pairs(set) do n = n + 1 end return n end
            local function clears(map) return {dungeonProgress = {schemaVersion = 1, bossClears = map}} end
            local empty = policy:ComputeServerUnlockedSet(clears({schemaVersion = 1}))
            assert(count(empty) == 1 and empty.DUN_NLOW_FOREST, 'a fresh account opens only the first dungeon')
            assert(count(policy:ComputeServerUnlockedSet({})) == 1, 'a payload without the field opens only the first')
            local one = policy:ComputeServerUnlockedSet(clears({schemaVersion = 1, DUN_NLOW_FOREST = {atUtcMs = 1}}))
            assert(one.DUN_NLOW_SNOW and not one.DUN_NLOW_LAVA)
            local cross = policy:ComputeServerUnlockedSet(clears({[order[5]] = {atUtcMs = 1}}))
            assert(cross[firstIntermediate] and not cross[order[7]])
            -- A stored clear of the inner source (same boss) counts as the merged dungeon's clear.
            local innerClear = clears({schemaVersion = 1, DUN_MID_FOREST = {atUtcMs = 1}})
            assert(policy:IsEffectivelyCleared('DUN_NLOW_FOREST', policy:ReadBossClears(innerClear)))
            assert(policy:ComputeServerUnlockedSet(innerClear).DUN_NLOW_SNOW)
            -- Released progress is inherited: a merged row opens when its outer source was open in the old chain.
            local oldFirst = policy:ComputeServerUnlockedSet(clears({schemaVersion = 1, DUN_LOW_FOREST = {atUtcMs = 1}}))
            assert(count(oldFirst) == 2 and oldFirst.DUN_NLOW_FOREST and oldFirst.DUN_NLOW_SNOW)
            local oldLowRuins = policy:ComputeServerUnlockedSet(clears({DUN_LOW_RUINS = {atUtcMs = 1}}))
            assert(oldLowRuins.DUN_NMID_FOREST and not oldLowRuins.DUN_NMID_SNOW)
            local veteran = policy:ComputeServerUnlockedSet(clears({DUN_TOP_LAVA = {atUtcMs = 1}}))
            assert(count(veteran) == 15, 'a released top-grade clear keeps every merged row open')
            -- Unknown ids and the schemaVersion sentinel never open or lock anything.
            local noise = policy:ComputeServerUnlockedSet(clears({schemaVersion = 1, DUN_REMOVED = {atUtcMs = 1}}))
            assert(noise.DUN_NLOW_FOREST and not noise.DUN_NLOW_SNOW)
            local stored = {schemaVersion = 1, DUN_LOW_FOREST = {atUtcMs = 1}}
            local snapshot = policy:BuildClientUnlockSnapshot(clears(stored))
            assert(snapshot.schemaVersion == 1 and snapshot.unlockedCount == 2 and #snapshot.lockedDungeonIds == 13)
            assert(#snapshot.clearedDungeonIds == 0, 'an outer-source clear is not the merged boss clear')
            assert(stored.DUN_NLOW_FOREST == nil and stored.DUN_NLOW_SNOW == nil, 'derivation rewrote stored facts')
            local legacy = policy:BuildClientUnlockSnapshot({})
            assert(legacy.unlockedCount == 1 and legacy.lockedDungeonIds[1] == 'DUN_NLOW_SNOW')
        ''')

    def test_start_gate_rejects_locked_and_exempts_league_mutation_and_open_rows(self):
        h = _base_harness()
        h.lua.execute('''
            local policy = _DungeonUnlockPolicyLogic
            local fresh = {dungeonProgress = {schemaVersion = 1, bossClears = {schemaVersion = 1}}}
            assert(policy:EvaluateStartGate('DUN_NLOW_FOREST', 'SQ1', fresh).ok)
            local locked = policy:EvaluateStartGate('DUN_NLOW_SNOW', 'SQ1', fresh)
            assert(not locked.ok and locked.code == 'DUNGEON_LOCKED')
            assert(vrf[#vrf] == '[VRF] DE-UNLOCK START_REJECTED dungeon=DUN_NLOW_SNOW')
            assert(policy:EvaluateStartGate('DUN_NLOW_SNOW', 'LEAGUE', fresh).code == 'LEAGUE_EXEMPT')
            assert(policy:EvaluateStartGate('DUN_MUT_RUINS', 'SQ1', fresh).code == 'NOT_GATED')
            -- Retired classic rows take no new ordinary start even when open in the old chain; league stays free.
            local retired = policy:EvaluateStartGate('DUN_LOW_FOREST', 'SQ1', fresh)
            assert(not retired.ok and retired.code == 'DUNGEON_RETIRED')
            assert(vrf[#vrf] == '[VRF] DE-UNLOCK START_REJECTED dungeon=DUN_LOW_FOREST reason=RETIRED')
            assert(policy:EvaluateStartGate('DUN_LOW_FOREST', 'LEAGUE', fresh).code == 'LEAGUE_EXEMPT')
            -- A pre-migration payload without the field still opens only the first dungeon (never "all").
            assert(not policy:EvaluateStartGate('DUN_NLOW_SNOW', 'SQ1', {}).ok)
            assert(policy:EvaluateStartGate('DUN_NLOW_SNOW', 'SQ1', nil).code == 'LOAD_NOT_READY')
            fresh.dungeonProgress.bossClears.DUN_NLOW_FOREST = {atUtcMs = 5, contributionBp = 3000}
            assert(policy:EvaluateStartGate('DUN_NLOW_SNOW', 'SQ1', fresh).ok)
        ''')


class AutoClearGateRegression(unittest.TestCase):
    """Ordinary auto exploration needs the dungeon's own boss clear; league auto stays free (2026-10-18)."""

    def test_auto_gate_needs_own_clear_and_exempts_league_and_mutation(self):
        h = _base_harness()
        h.lua.execute('''
            local policy = _DungeonUnlockPolicyLogic
            local fresh = {dungeonProgress = {schemaVersion = 1, bossClears = {schemaVersion = 1}}}
            -- The first dungeon is unlocked from the start but not cleared, so auto stays closed there.
            assert(policy:EvaluateStartGate('DUN_NLOW_FOREST', 'SQ1', fresh).ok)
            local first = policy:EvaluateAutoClearGate('DUN_NLOW_FOREST', 'SQ1', fresh)
            assert(not first.ok and first.code == 'AUTO_CLEAR_REQUIRED', tostring(first.code))
            assert(vrf[#vrf] == '[VRF] DE-UNLOCK AUTO_CLEAR_REQUIRED dungeon=DUN_NLOW_FOREST')
            assert(policy:EvaluateAutoClearGate('DUN_NLOW_SNOW', 'LEAGUE', fresh).code == 'LEAGUE_EXEMPT')
            assert(policy:EvaluateAutoClearGate('DUN_MUT_RUINS', 'SQ1', fresh).code == 'NOT_GATED')
            assert(policy:EvaluateAutoClearGate('DUN_NLOW_FOREST', 'SQ1', nil).code == 'LOAD_NOT_READY')
            assert(policy:EvaluateAutoClearGate('DUN_NLOW_FOREST', 'SQ1', {}).code == 'AUTO_CLEAR_REQUIRED')
            -- The outer source's released clear is not this boss; the inner source's clear is (same boss).
            fresh.dungeonProgress.bossClears.DUN_LOW_FOREST = {atUtcMs = 4, contributionBp = 3000}
            assert(policy:EvaluateAutoClearGate('DUN_NLOW_FOREST', 'SQ1', fresh).code == 'AUTO_CLEAR_REQUIRED')
            fresh.dungeonProgress.bossClears.DUN_LOW_FOREST = nil
            fresh.dungeonProgress.bossClears.DUN_MID_FOREST = {atUtcMs = 4, contributionBp = 3000}
            assert(policy:EvaluateAutoClearGate('DUN_NLOW_FOREST', 'SQ1', fresh).code == 'OK')
            fresh.dungeonProgress.bossClears.DUN_MID_FOREST = nil
            fresh.dungeonProgress.bossClears.DUN_NLOW_FOREST = {atUtcMs = 5, contributionBp = 3000}
            assert(policy:EvaluateAutoClearGate('DUN_NLOW_FOREST', 'SQ1', fresh).code == 'OK')
            -- Unlocked is not cleared: the next dungeon opens for manual play but not for auto.
            assert(policy:EvaluateStartGate('DUN_NLOW_SNOW', 'SQ1', fresh).ok)
            assert(policy:EvaluateAutoClearGate('DUN_NLOW_SNOW', 'SQ1', fresh).code == 'AUTO_CLEAR_REQUIRED')
            -- A later clear opens earlier rows for manual play, but auto still needs each row's own clear.
            local order = policy:GetServerChainOrder()
            local skip = {dungeonProgress = {schemaVersion = 1, bossClears = {schemaVersion = 1,
                [order[3]] = {atUtcMs = 1, contributionBp = 3000}}}}
            assert(policy:EvaluateStartGate(order[2], 'SQ1', skip).ok)
            assert(policy:EvaluateAutoClearGate(order[2], 'SQ1', skip).code == 'AUTO_CLEAR_REQUIRED')
            assert(policy:EvaluateAutoClearGate(order[3], 'SQ1', skip).ok)
            -- The client snapshot lists the cleared chain ids (unknown ids and sentinels never appear).
            skip.dungeonProgress.bossClears.DUN_REMOVED = {atUtcMs = 1}
            local snapshot = policy:BuildClientUnlockSnapshot(skip)
            assert(#snapshot.clearedDungeonIds == 1 and snapshot.clearedDungeonIds[1] == order[3])
            assert(#policy:BuildClientUnlockSnapshot({}).clearedDungeonIds == 0)
        ''')

    def test_server_start_rejects_uncleared_ordinary_auto_before_any_charge(self):
        h = _base_harness()
        h.load_class('FacilityJobApplicationLogic', {'Result', 'StartAutoExplorationMode'})
        h.lua.execute('''
            resourceData = {dungeonProgress = {schemaVersion = 1, bossClears = {schemaVersion = 1}}}
            preflightResult = {ok = true}
            begun = 0
            queried = 0
            local components = {
                ['script.PlayerCoreDataComponent'] = {GetOrCreatePublicOwnerId = function() return 'owner-1' end},
                ['script.PendingJobComponent'] = {PreflightAutoExploration = function() return preflightResult end},
                ['script.PlayerResourceComponent'] = {GetData = function() return resourceData end},
                ['script.SquadDataComponent'] = {}, ['script.CharacterDataComponent'] = {},
                ['script.PlayerInventoryComponent'] = {}}
            owner = {GetComponent = function(_, name) return components[name] end}
            _PersistenceDomainRegistryLogic = {PendingJobsKey = 'P', ResourcesKey = 'R'}
            -- Reaching the unit of work means the gate let the start through; stop there.
            _PersistenceUnitOfWorkLogic = {Begin = function() begun = begun + 1 return {ok = false, code = 'UOW_REACHED'} end}
            _SharedEndgameStorageLogic = {QueryDungeonSnapshots = function() queried = queried + 1 return {ok = true, snapshots = {}} end}
            local app = _FacilityJobApplicationLogic
            local function start(squadId, dungeonId)
                return app:StartAutoExplorationMode(owner, squadId, dungeonId, 'BALANCED', 'auto-1', 'STANDARD', '')
            end
            local rejected = start('SQ1', 'DUN_NLOW_FOREST')
            assert(not rejected.ok and rejected.code == 'AUTO_CLEAR_REQUIRED', tostring(rejected.code))
            assert(begun == 0 and queried == 0, 'uncleared auto reached rivals or the energy transaction')
            -- League auto is free on any dungeon.
            assert(start('LEAGUE', 'DUN_NLOW_SNOW').code == 'UOW_REACHED')
            -- A duplicate retry of an accepted start is never re-gated.
            preflightResult = {ok = true, duplicate = true}
            assert(start('SQ1', 'DUN_NLOW_FOREST').code == 'UOW_REACHED')
            preflightResult = {ok = true}
            -- A preflight rejection keeps its own code (locked rows still say DUNGEON_LOCKED).
            preflightResult = {ok = false, code = 'DUNGEON_LOCKED'}
            assert(start('SQ1', 'DUN_NLOW_SNOW').code == 'DUNGEON_LOCKED')
            preflightResult = {ok = true}
            resourceData.dungeonProgress.bossClears.DUN_NLOW_FOREST = {atUtcMs = 1, contributionBp = 3000}
            assert(start('SQ1', 'DUN_NLOW_FOREST').code == 'UOW_REACHED')
        ''')

    def test_dispatch_toggle_explains_and_blocks_uncleared_ordinary_auto(self):
        h = create_harness()
        h.load_class('ExpeditionDispatchUILogic', {
            'IsAutoAllowed', 'ShowAutoClearRequired', 'ToggleAutomaticExploration', 'RefreshAutoExploreToggle',
            'SelectDungeon', 'IsDungeonAvailable', 'IsDungeonLocked', 'StartAuto'})
        h.lua.execute('''
            toasts = {}
            navigated = {}
            Color = function() return 'dimmed' end
            _ToastPresenterLogic = {ShowText = function(_, text) table.insert(toasts, text) end}
            _PresentationCopyCatalogLogic = {Text = function(_, key) return 'T:' .. key end}
            _MutationSchedulePolicyLogic = {IsDungeonOpenToday = function() return true end}
            _ExpeditionDispatchBackgroundSupportLogic = {ApplyDungeonSelectionBackground = function() end,
                RestoreDefaultBackground = function() end}
            _UIPresentationEventBusLogic = {Publish = function() end}
            _UIScreenStateLogic = {Navigate = function(_, action) table.insert(navigated, action) end}
            local function text() return {TextGUIRendererComponent = {FontColor = 'authored'}} end
            local children = {Label = text(), Box = text(), Check = {Enable = false}}
            local view = _ExpeditionDispatchUILogic
            view._T = {}
            view.AutoExploreToggle = {Enable = false, GetChildByName = function(_, name) return children[name] end}
            view.StatusText = {Text = ''}
            view.ScreenRoot = {Enable = true}
            view.RefreshDungeonSelection = function() end
            view.GetSquadJobLockReason = function() return '' end
            view.CurrentStep, view.RequestPhase, view.DispatchPurpose = 'DUNGEON', 'IDLE', ''
            view.AutomaticExploration = false
            view.Snapshot = {dungeonUnlocks = {schemaVersion = 1, lockedDungeonIds = {'DUN_LOW_LAVA'},
                    clearedDungeonIds = {'DUN_LOW_FOREST'}, unlockedCount = 2},
                squads = {{squadId = 'SQ1', memberIds = {'a', 'b', 'c'}}}, squadRules = {regularMemberRequired = 3}}
            view.VisibleDungeons = {{grade = 'LOWER', dungeonId = 'DUN_LOW_FOREST'},
                {grade = 'LOWER', dungeonId = 'DUN_LOW_SNOW'},
                {grade = 'MUTATION', dungeonId = 'DUN_MUT_RUINS'}}
            -- Before any selection the toggle works; picking an uncleared dungeon unchecks it with a notice.
            view.SelectedDungeon = nil
            view:ToggleAutomaticExploration()
            assert(view.AutomaticExploration and children.Check.Enable and view.AutoExploreToggle.Enable)
            view:SelectDungeon(2)
            assert(view.SelectedDungeon.dungeonId == 'DUN_LOW_SNOW')
            assert(not view.AutomaticExploration and not children.Check.Enable)
            assert(toasts[1] == 'T:ui.dispatch.auto_clear_required' and #toasts == 1)
            assert(view.AutoExploreToggle.Enable, 'the toggle stays visible to explain the rule')
            assert(children.Label.TextGUIRendererComponent.FontColor ~= 'authored', 'uncleared toggle is not dimmed')
            -- Tapping it on the uncleared dungeon explains again and never checks it.
            view:ToggleAutomaticExploration()
            assert(not view.AutomaticExploration and #toasts == 2)
            -- A cleared dungeon restores the authored look and toggles freely.
            view:SelectDungeon(1)
            assert(children.Label.TextGUIRendererComponent.FontColor == 'authored')
            assert(children.Box.TextGUIRendererComponent.FontColor == 'authored')
            view:ToggleAutomaticExploration()
            assert(view.AutomaticExploration and #toasts == 2)
            -- Mutation rows cannot record a clear and stay allowed; so does an older payload without the list.
            assert(view:IsAutoAllowed(view.VisibleDungeons[3]))
            local saved = view.Snapshot.dungeonUnlocks
            view.Snapshot.dungeonUnlocks = {schemaVersion = 1, lockedDungeonIds = {}}
            assert(view:IsAutoAllowed(view.VisibleDungeons[2]))
            view.Snapshot.dungeonUnlocks = saved
            -- A restored auto flag on an uncleared dungeon never opens the auto screen.
            view.SelectedDungeon, view.SelectedSquadId = view.VisibleDungeons[2], 'SQ1'
            view.AutomaticExploration = true
            view:StartAuto()
            assert(#navigated == 0 and not view.AutomaticExploration)
            assert(view.StatusText.Text == 'T:ui.dispatch.auto_clear_required')
            view.SelectedDungeon = view.VisibleDungeons[1]
            view:StartAuto()
            assert(navigated[1] == 'OPEN_AUTO')
        ''')

    def test_dropped_empty_cleared_list_and_command_snapshot_still_lock_auto(self):
        # 2026-10-18 play: no clears encode clearedDungeonIds={} which the JSON round trip drops, and the
        # SET_SQUAD response snapshot carries no unlock block; both used to read as "older payload" and let
        # auto start until the server answered AUTO_CLEAR_REQUIRED.
        h = create_harness()
        h.load_class('ExpeditionDispatchUILogic', {
            'IsAutoAllowed', 'ReadClearedDungeonIds', 'IsAutoToggleAllowed', 'ShowAutoClearRequired',
            'ToggleAutomaticExploration', 'RefreshAutoExploreToggle', 'StartAuto'})
        h.lua.execute('''
            toasts, navigated = {}, {}
            Color = function() return 'dimmed' end
            DataRef = function(v) return 'ref:' .. v end
            TransitionType = {None = 0, ColorTint = 1}
            _ToastPresenterLogic = {ShowText = function(_, text) table.insert(toasts, text) end}
            _PresentationCopyCatalogLogic = {Text = function(_, key) return 'T:' .. key end}
            _PresentationAssetCatalogLogic = {GetRuid = function(_, key) return key end}
            _ExpeditionDispatchBackgroundSupportLogic = {RestoreDefaultBackground = function() end}
            _UIScreenStateLogic = {Navigate = function(_, action) table.insert(navigated, action) end}
            local function text() return {TextGUIRendererComponent = {FontColor = 'authored'}} end
            local children = {Label = text(), Box = text(), Check = {Enable = false}}
            local view = _ExpeditionDispatchUILogic
            view._T = {}
            view.AutoExploreToggle = {Enable = false, SpriteGUIRendererComponent = {ImageRUID = 'authored-surface'},
                ButtonComponent = {Transition = 1}, GetChildByName = function(_, name) return children[name] end}
            view.StatusText, view.ScreenRoot = {Text = ''}, {Enable = true}
            view.GetSquadJobLockReason = function() return '' end
            view.CurrentStep, view.RequestPhase, view.DispatchPurpose = 'DUNGEON', 'IDLE', ''
            view.SelectedGrade, view.AutomaticExploration = 'LOWER', false
            -- Current payload, nothing cleared: the empty list did not survive the JSON round trip.
            view.Snapshot = {dungeonUnlocks = {schemaVersion = 1, lockedDungeonIds = {'DUN_LOW_LAVA'}, unlockedCount = 1},
                squads = {{squadId = 'SQ1', memberIds = {'a', 'b', 'c'}}}, squadRules = {regularMemberRequired = 3}}
            local forest = {grade = 'LOWER', dungeonId = 'DUN_LOW_FOREST'}
            assert(not view:IsAutoAllowed(forest), 'dropped empty list must mean nothing cleared')
            -- Before a pick the toggle already reads locked: gray surface and text, no tint, tap explains.
            view.SelectedDungeon = nil
            view:RefreshAutoExploreToggle()
            assert(view.AutoExploreToggle.SpriteGUIRendererComponent.ImageRUID == 'ref:UI.DISPATCH_CHOICE.DISABLED')
            assert(view.AutoExploreToggle.ButtonComponent.Transition == 0)
            assert(children.Label.TextGUIRendererComponent.FontColor == 'dimmed')
            view:ToggleAutomaticExploration()
            assert(not view.AutomaticExploration and #toasts == 1)
            -- Mutation grade stays open before a pick.
            view.SelectedGrade = 'MUTATION'
            assert(view:IsAutoToggleAllowed())
            view.SelectedGrade = 'LOWER'
            -- The SET_SQUAD response snapshot lacks the unlock block; the last full read still blocks the start.
            view.Snapshot = {squads = view.Snapshot.squads, squadRules = view.Snapshot.squadRules}
            view.SelectedDungeon, view.SelectedSquadId, view.AutomaticExploration = forest, 'SQ1', true
            view:StartAuto()
            assert(#navigated == 0 and not view.AutomaticExploration, 'auto screen opened for an uncleared dungeon')
            -- Once cleared the authored surface and tint come back.
            view.Snapshot.dungeonUnlocks = {schemaVersion = 1, lockedDungeonIds = {}, unlockedCount = 2,
                clearedDungeonIds = {'DUN_LOW_FOREST'}}
            view:RefreshAutoExploreToggle()
            assert(view.AutoExploreToggle.SpriteGUIRendererComponent.ImageRUID == 'authored-surface')
            assert(view.AutoExploreToggle.ButtonComponent.Transition == 1)
            assert(children.Label.TextGUIRendererComponent.FontColor == 'authored')
        ''')


class DungeonUnlockRecordRegression(unittest.TestCase):
    def setUp(self):
        self.h = _base_harness()
        self.h.load_class('SettlementRewardSupportLogic', {'SupportRecordDungeonBossClearOnce'})
        self.h.lua.execute(SHARED_RUN)

    def test_unreadable_existing_clear_is_preserved_by_settlement(self):
        self.h.lua.execute("""
            local data={dataVersion=9,dungeonProgress={schemaVersion=1,
                bossClears={schemaVersion=1,DUN_LOW_FOREST="unreadable-original"}}}
            local result=_SettlementRewardSupportLogic:SupportRecordDungeonBossClearOnce(
                data,sharedRun('DUN_LOW_FOREST','FINISHED_PORT',4000))
            assert(not result.mutated and result.code=="PROGRESS_UNREADABLE")
            assert(data.dungeonProgress.bossClears.DUN_LOW_FOREST=="unreadable-original")
            assert(data.dataVersion==9)
        """)

    def test_records_only_main_boss_at_threshold_with_successful_exit(self):
        self.h.lua.execute('''
            local support = _SettlementRewardSupportLogic
            local function fresh() return {schemaVersion = 4, dataVersion = 7, gold = 10,
                dungeonProgress = {schemaVersion = 1, bossClears = {schemaVersion = 1}}} end
            local cases = {
                {sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', 2999), 'CONTRIBUTION_LOW'},
                {sharedRun('DUN_LOW_FOREST', 'FINISHED_ESCAPE', 9000), 'NOT_ESCAPED'},
                {sharedRun('DUN_LOW_FOREST', 'DEFEATED', 9000), 'NOT_ESCAPED'},
                {sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', 9000, {forfeited = true}), 'FORFEITED'},
                {sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', 9000, {squadId = 'LEAGUE'}), 'LEAGUE_EXCLUDED'},
                {sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', 9000, {rewardMode = 'PRACTICE'}), 'NOT_STANDARD'},
                {sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', 9000, {kind = 'HIDDEN'}), 'CONTRIBUTION_LOW'},
                -- The last boss value on the party is not the MAIN receipt (shared mode ignores it).
                {sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', nil, {lastBossBp = 9000}), 'CONTRIBUTION_LOW'},
                {sharedRun('DUN_MUT_RUINS', 'FINISHED_PORT', 9000), 'NOT_GATED'},
            }
            for index, case in ipairs(cases) do
                local data = fresh()
                local before = _HttpService:JSONEncode(data)
                local result = support:SupportRecordDungeonBossClearOnce(data, case[1])
                assert(result.ok and not result.mutated and result.code == case[2],
                    'case ' .. index .. ' expected ' .. case[2] .. ' got ' .. tostring(result.code))
                assert(_HttpService:JSONEncode(data) == before, 'case ' .. index .. ' mutated resources')
            end
            for _, state in ipairs({'FINISHED_PORT', 'FINISHED_CENTRAL_GATE', 'FINISHED_BOSS'}) do
                local data = fresh()
                vrf = {}
                local result = support:SupportRecordDungeonBossClearOnce(data, sharedRun('DUN_LOW_FOREST', state, 3000))
                assert(result.ok and result.mutated and result.code == 'OK', state)
                local fact = data.dungeonProgress.bossClears.DUN_LOW_FOREST
                assert(fact.contributionBp == 3000 and fact.atUtcMs == DateTime.UtcNow.Elapsed)
                assert(data.dataVersion == 8 and data.gold == 10)
                assert(vrf[1] == '[VRF] DE-UNLOCK RECORD dungeon=DUN_LOW_FOREST bp=3000', vrf[1])
            end
            -- A merged run records under its own id; an in-flight retired classic run still records its fact.
            for _, id in ipairs({'DUN_NLOW_FOREST', 'DUN_LOW_SNOW'}) do
                local data = fresh()
                assert(support:SupportRecordDungeonBossClearOnce(data, sharedRun(id, 'FINISHED_PORT', 3000)).mutated, id)
                assert(data.dungeonProgress.bossClears[id].contributionBp == 3000, id)
            end
            -- Auto settlement layout (autoSimulation.run) is judged the same way.
            local auto = fresh()
            assert(support:SupportRecordDungeonBossClearOnce(auto,
                sharedRun('DUN_LOW_FOREST', 'FINISHED_BOSS', 5000, {auto = true})).mutated)
        ''')

    def test_duplicate_claim_and_stage_retry_are_idempotent_and_legacy_payload_gets_field(self):
        self.h.lua.execute('''
            local support = _SettlementRewardSupportLogic
            local data = {schemaVersion = 4, dataVersion = 3}
            local run = sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', 4000)
            assert(support:SupportRecordDungeonBossClearOnce(data, run).mutated)
            assert(data.dungeonProgress.schemaVersion == 1 and data.dungeonProgress.bossClears.schemaVersion == 1)
            local first = _HttpService:JSONEncode(data)
            local again = support:SupportRecordDungeonBossClearOnce(data, run)
            assert(again.ok and not again.mutated and again.code == 'ALREADY_RECORDED')
            assert(_HttpService:JSONEncode(data) == first, 'retry rewrote the stored fact or bumped dataVersion')
            -- A later, higher clear never overwrites the first recorded fact.
            DateTime.UtcNow.Elapsed = 999999
            assert(support:SupportRecordDungeonBossClearOnce(data, sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', 9000)).code
                == 'ALREADY_RECORDED')
            assert(data.dungeonProgress.bossClears.DUN_LOW_FOREST.contributionBp == 4000)
            -- An unreadable stored value is preserved for operators and never blocks the reward.
            local odd = {dungeonProgress = 'corrupt'}
            local result = support:SupportRecordDungeonBossClearOnce(odd, run)
            assert(result.ok and not result.mutated and odd.dungeonProgress == 'corrupt')
            assert(not support:SupportRecordDungeonBossClearOnce(nil, run).ok)
        ''')

    def test_grant_resources_stage_commits_clear_in_the_same_resource_payload(self):
        self.h.load_class('SettlementRewardSupportLogic', {'SupportApplyCurrentStage'})
        self.h.lua.execute('''
            -- Pity, wallet, gold and first-escape are unrelated ports; the stage and the record helper run as authored.
            _SettlementRewardPolicyLogic = {BuildBossMaterialPityContext = function() return {eligible = false, grade = 'LOW'} end,
                AddFact = function() end, FinishStage = function(_, s, current, nextStage) s.state = nextStage end}
            _PlayerResourceSupportLogic = {SupportAddWalletOnce = function() return {ok = true} end,
                SupportAddGoldOnce = function() return {ok = true} end}
            local support = _SettlementRewardSupportLogic
            support.SupportResolveBossMaterialPityOnce = function() return {ok = true} end
            support.SupportMarkFirstNormalEscapeEligibilityOnce = function() return {ok = true} end
            local resourceData = {schemaVersion = 4, dataVersion = 1}
            local settlement = {settlementId = 'unlock-stage', state = 'GRANT_RESOURCES', cargo = {gold = 1}}
            local result = support:SupportApplyCurrentStage(sharedRun('DUN_LOW_FOREST', 'FINISHED_PORT', 3000),
                settlement, resourceData, nil, nil, nil)
            assert(result.ok and result.settlement.state == 'GRANT_EXPERIENCE')
            local persisted = _HttpService:JSONDecode(result.resourcePayloadJson)
            assert(persisted.dungeonProgress.bossClears.DUN_LOW_FOREST.contributionBp == 3000)
        ''')

    def test_legacy_single_boss_run_uses_party_contribution(self):
        self.h.lua.execute('''
            local run = {dungeonId = 'DUN_LOW_FOREST', rewardMode = 'STANDARD', squadId = 'SQ1',
                manual = {playerPartyId = 'P1', rules = {}, environment = {bossDefeated = true},
                    parties = {P1 = {state = 'FINISHED_PORT', bossContributionBp = 3500}}}}
            local data = {}
            assert(_SettlementRewardSupportLogic:SupportRecordDungeonBossClearOnce(data, run).mutated)
            run.manual.environment.bossDefeated = false
            local other = {}
            assert(_SettlementRewardSupportLogic:SupportRecordDungeonBossClearOnce(other, run).code == 'CONTRIBUTION_LOW')
        ''')


class DungeonUnlockMigrationRegression(unittest.TestCase):
    def test_old_save_gets_empty_progress_without_touching_other_fields(self):
        h = create_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            Environment.IsPublishedPlay = function() return true end
            _ResourceLedgerCatalogLogic = {GetStore = function() return 'WALLET' end}
            _ResourceEconomyCatalogLogic = {EnsureLoaded = function() return true end,
                BuildInitialWallet = function() return {schemaVersion = 1, ore = 0} end,
                GetNumber = function(_, key) return ({ENERGY_MAX = 100, ENERGY_RECHARGE_INTERVAL_MS = 1000,
                    ENERGY_COST_PER_EXPEDITION = 10})[key] end}
            _EntitlementStateDomainLogic = {EnsureData = function() return {ok = true, changed = false} end}
            local logic = _PlayerResourceMigrationSupportLogic
            -- Representative released resource payload (schema 4) written before this feature.
            local released = {schemaVersion = 4, dataVersion = 41, gold = 12345,
                wallet = {schemaVersion = 1, ore = 77, dimension_crystal = 5},
                appliedOps = {schemaVersion = 1, ['op-1'] = true},
                financialOps = {schemaVersion = 1, pending = {status = 'DEBITED', fingerprint = 'keep'}},
                tutorialState = {schemaVersion = 1, step = 'DONE', seenCards = {DUNGEON_SELECT = true}},
                objectiveEligibility = {schemaVersion = 1, FIRST_NORMAL_ESCAPE = true},
                unknownFuture = {keep = true}}
            local first = logic:SupportMigrateToCurrent(released, {})
            assert(first.ok and first.changed)
            local cold = _HttpService:JSONDecode(first.payloadJson)
            assert(cold.dungeonProgress.schemaVersion == 1 and cold.dungeonProgress.bossClears.schemaVersion == 1)
            local clears = 0
            for key in pairs(cold.dungeonProgress.bossClears) do if key ~= 'schemaVersion' then clears = clears + 1 end end
            assert(clears == 0, 'existing accounts start from the first dungeon (no grandfathered clears)')
            assert(cold.gold == 12345 and cold.wallet.ore == 77 and cold.wallet.dimension_crystal == 5)
            assert(cold.appliedOps['op-1'] and cold.financialOps.pending.fingerprint == 'keep')
            assert(cold.tutorialState.seenCards.DUNGEON_SELECT and cold.objectiveEligibility.FIRST_NORMAL_ESCAPE)
            assert(cold.unknownFuture.keep and cold.dataVersion == 42)
            -- Save -> reload -> migrate again is a no-op (re-run safe).
            local second = logic:SupportMigrateToCurrent(cold, {})
            assert(second.ok and not second.changed)
            -- A recorded clear survives every later migration untouched.
            cold.dungeonProgress.bossClears.DUN_LOW_FOREST = {atUtcMs = 9, contributionBp = 3100}
            local kept = _HttpService:JSONEncode(cold.dungeonProgress)
            local third = logic:SupportMigrateToCurrent(cold, {})
            assert(third.ok and not third.changed and _HttpService:JSONEncode(cold.dungeonProgress) == kept)
            -- Unreadable or future-versioned progress blocks the load instead of being replaced.
            for _, bad in ipairs({'x', {schemaVersion = 2, bossClears = {schemaVersion = 1}},
                {schemaVersion = 1, bossClears = 'x'}, {schemaVersion = 1, bossClears = {schemaVersion = 9}},
                {schemaVersion = 1, bossClears = {schemaVersion = 1, DUN_LOW_FOREST = 'broken'}}}) do
                local data = {schemaVersion = 4, dungeonProgress = bad}
                local before = _HttpService:JSONEncode(data)
                assert(not logic:SupportValidateStoredSettings(data).ok, before)
                assert(_HttpService:JSONEncode(data) == before)
            end
        ''')


class DungeonUnlockStartGateRegression(unittest.TestCase):
    def test_manual_and_auto_gates_reject_new_locked_starts_but_allow_duplicates_and_resume(self):
        h = _base_harness()
        h.load_class('PlayerRunStateComponent', {'PreflightStartRun'})
        h.load_class('PendingJobSupportLogic', {'SupportPreflightAutoExploration'})
        h.lua.execute('''
            local fresh = {dungeonProgress = {schemaVersion = 1, bossClears = {schemaVersion = 1}}}
            local resources = {GetData = function() return fresh end}
            local runState = _PlayerRunStateComponent
            runState.GetData = function() return runData end
            runData = {version = 4, lastActionId = 'act-old', state = 'NONE'}
            local rejected = runState:PreflightStartRun({expectedVersion = 4, clientActionId = 'act-new',
                dungeonId = 'DUN_NLOW_SNOW', squadId = 'SQ1', resources = resources})
            assert(not rejected.ok and rejected.code == 'DUNGEON_LOCKED', tostring(rejected.code))
            -- A retried start of an already-accepted action returns before the gate.
            local duplicate = runState:PreflightStartRun({expectedVersion = 4, clientActionId = 'act-old',
                dungeonId = 'DUN_NLOW_SNOW', squadId = 'SQ1', resources = resources})
            assert(duplicate.ok and duplicate.duplicate)
            -- An in-progress run is never re-gated: it keeps its STATE_INVALID path (resume is a different request).
            runData.state = 'IN_PROGRESS'
            assert(runState:PreflightStartRun({expectedVersion = 4, clientActionId = 'act-new',
                dungeonId = 'DUN_NLOW_SNOW', squadId = 'SQ1', resources = resources}).code == 'STATE_INVALID')
            -- League squads pass the gate (they then fail later on the stubbed squad, not on the lock).
            runData.state = 'NONE'
            local league = runState:PreflightStartRun({expectedVersion = 4, clientActionId = 'act-new',
                dungeonId = 'DUN_NLOW_SNOW', squadId = 'LEAGUE', resources = resources})
            assert(league.code ~= 'DUNGEON_LOCKED')
            _AutoExplorationPolicyCatalogLogic = {IsAcceptedSimulationDirective = function() return true end}
            local pending = {AutoJobKey = function(_, squadId) return 'AUTO:' .. squadId end,
                HasAppliedOperation = function(_, data, id) return id == 'auto-old' end}
            local jobs = {jobs = {}}
            local autoRejected = _PendingJobSupportLogic:SupportPreflightAutoExploration(jobs, nil, pending, 'SQ1',
                'DUN_NLOW_SNOW', 'BALANCED', 'auto-new', nil, nil, nil, resources, nil)
            assert(not autoRejected.ok and autoRejected.code == 'DUNGEON_LOCKED')
            assert(_PendingJobSupportLogic:SupportPreflightAutoExploration(jobs, nil, pending, 'SQ1',
                'DUN_NLOW_SNOW', 'BALANCED', 'auto-old', nil, nil, nil, resources, nil).duplicate)
            -- An existing (pending/active) job for the squad is reported as before, never as a lock.
            jobs.jobs['AUTO:SQ1'] = {state = 'RUNNING', jobId = 'job-1'}
            assert(_PendingJobSupportLogic:SupportPreflightAutoExploration(jobs, nil, pending, 'SQ1',
                'DUN_NLOW_SNOW', 'BALANCED', 'auto-new', nil, nil, nil, resources, nil).code == 'AUTO_JOB_ACTIVE')
        ''')


class DungeonUnlockDispatchRowRegression(unittest.TestCase):
    def test_locked_rows_render_disabled_with_padlock_and_never_select(self):
        h = create_harness()
        h.load_class('ExpeditionDispatchUILogic', {
            'RenderDungeonButton', 'IsDungeonAvailable', 'IsDungeonLocked', 'SelectDungeon'})
        h.lua.execute('''
            TextHorizontalAlignmentOption = {Center = 2}
            function DataRef(id) return {DataId = id} end
            _MutationSchedulePolicyLogic = {IsDungeonOpenToday = function() return true end}
            _PresentationAssetCatalogLogic = {GetRuid = function(_, key)
                assert(key == 'UI.FACILITY_SLOT.LOCKED') return 'lock-ruid' end}
            _PresentationCopyCatalogLogic = {Text = function(_, key)
                if key == 'ui.dispatch.locked' then return '잠김' end
                if key == 'ui.dispatch.closed_day' then return '비개방 요일' end
                return '' end}
            selected = 0
            _ExpeditionDispatchBackgroundSupportLogic = {ApplyDungeonSelectionBackground = function() end}
            _UIPresentationEventBusLogic = {Publish = function() selected = selected + 1 end}
            local function row()
                local children = {DungeonName = {TextGUIRendererComponent = {}}, DungeonSummary = {TextGUIRendererComponent = {}},
                    LockIcon = {SpriteGUIRendererComponent = {}}, LockLabel = {TextGUIRendererComponent = {}}}
                local entity = {TextGUIRendererComponent = {}, GetChildByName = function(_, k) return children[k] end}
                return {Entity = entity}, children
            end
            local view = _ExpeditionDispatchUILogic
            view.SetButtonText = function(_, b, text) b.Entity.TextGUIRendererComponent.Text = text end
            view.RefreshDungeonSelection = function() end
            view.RefreshAutoExploreToggle = function() end
            view.Snapshot = {dungeonUnlocks = {schemaVersion = 1, lockedDungeonIds = {'DUN_LOW_SNOW'}, unlockedCount = 1}}
            view.VisibleDungeons = {
                {grade = 'LOWER', dungeonId = 'DUN_LOW_FOREST', dungeonName = '숲', themeId = 'FOREST', recommendedPower = 1900},
                {grade = 'LOWER', dungeonId = 'DUN_LOW_SNOW', dungeonName = '설원', themeId = 'SNOW', recommendedPower = 2300}}
            local open, openChildren = row()
            view:RenderDungeonButton(open, 1)
            assert(open.Enable and not openChildren.LockIcon.Enable and not openChildren.LockLabel.Enable)
            local locked, lockedChildren = row()
            view:RenderDungeonButton(locked, 2)
            assert(locked.Enable == false, 'locked row stays pressable')
            assert(lockedChildren.LockIcon.Enable and lockedChildren.LockIcon.SpriteGUIRendererComponent.ImageRUID.DataId == 'lock-ruid')
            assert(lockedChildren.LockLabel.Enable and lockedChildren.LockLabel.TextGUIRendererComponent.Text == '잠김')
            assert(lockedChildren.DungeonName.TextGUIRendererComponent.Text == '설원' and not lockedChildren.DungeonSummary.Enable)
            assert(locked.Entity.TextGUIRendererComponent.Text == '', 'locked row must not read as a closed weekday')
            view.SelectedDungeon = nil
            view:SelectDungeon(2)
            assert(view.SelectedDungeon == nil and selected == 0, 'a locked row was selected')
            view:SelectDungeon(1)
            assert(view.SelectedDungeon.dungeonId == 'DUN_LOW_FOREST')
            -- Alliance war dispatch and an older payload without the field lock nothing.
            view.DispatchPurpose = 'ALLIANCE_WAR'
            assert(not view:IsDungeonLocked(view.VisibleDungeons[2]))
            view.DispatchPurpose = ''
            view.Snapshot = {}
            assert(not view:IsDungeonLocked(view.VisibleDungeons[2]))
            -- After the server unlocks it (fresh dispatch snapshot) the row renders open again.
            view.Snapshot = {dungeonUnlocks = {schemaVersion = 1, unlockedCount = 20}}
            view:RenderDungeonButton(locked, 2)
            assert(locked.Enable and not lockedChildren.LockIcon.Enable and lockedChildren.DungeonSummary.Enable)
        ''')


if __name__ == '__main__':
    unittest.main()
