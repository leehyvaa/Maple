"""Infinite tower progress, floor validation and battle-flow guards (2026-10-23 code review).

- The clear marker is monotonic and the paid high-water mark (rewardedThroughFloor) survives an operator progress
  reset, so a floor cleared again after the reset moves the marker but never pays twice. A block saved before the
  field existed reads its marker as already paid.
- A floor whose last reinforcement would enter at or after the time limit cannot be won and is rejected.
- A deferred reinforcement keeps a single future scheduler barrier instead of one per waited tick.
- The tower fights with the squad the player confirmed, not whatever squad is still active.
- A prepared tower board torn down by any route stops owning the shared start button.
- A start whose reply never came returns to the tower tab instead of reopening the board.
- Every shipped floor's last reinforcement enters before its time limit.
Local mlua harness regression; Maker evidence is the DE-TOWER PREPARED/BATTLE_DONE/RETURNED lines.
"""
from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

CATALOGS = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


class TowerProgress(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('InfiniteTowerProgressDomainLogic')

    def test_reset_keeps_paid_floors_paid(self):
        self.h.lua.execute('''
            local p=_InfiniteTowerProgressDomainLogic
            local data={dataVersion=1}
            local first=p:RecordClear(data,1,10)
            assert(first.ok and first.mutated and first.rewardDue==true and data.infiniteTower.rewardedThroughFloor==1)
            local replay=p:RecordClear(data,1,11)
            assert(replay.ok and replay.mutated==false and replay.rewardDue==nil, 'a replayed floor neither moves nor pays')
            assert(p:RecordClear(data,3,12).code=='TOWER_FLOOR_NOT_CURRENT', 'floors are cleared one by one')
            assert(p:RecordClear(data,2,13).rewardDue==true)
            p:ResetProgress(data)
            assert(p:GetHighestCleared(data)==0 and p:GetRewardedThrough(data)==2 and p:ValidateStored(data)=='')
            local again=p:RecordClear(data,1,14)
            assert(again.mutated==true and again.rewardDue==false, 'a re-cleared floor after the reset does not pay')
            assert(p:RecordClear(data,2,15).rewardDue==false)
            local fresh=p:RecordClear(data,3,16)
            assert(fresh.rewardDue==true and data.infiniteTower.rewardedThroughFloor==3, 'a new floor pays')
        ''')

    def test_block_without_paid_mark_reads_its_clears_as_paid(self):
        self.h.lua.execute('''
            local p=_InfiniteTowerProgressDomainLogic
            local data={infiniteTower={schemaVersion=1,highestClearedFloor=4,lastClearedAtUtcMs=1}}
            assert(p:ValidateStored(data)=='' and p:GetRewardedThrough(data)==4)
            p:ResetProgress(data)
            assert(data.infiniteTower.rewardedThroughFloor==4 and data.infiniteTower.highestClearedFloor==0)
            local untouched={dataVersion=1}
            p:ResetProgress(untouched)
            assert(untouched.infiniteTower==nil, 'an account that never climbed gets no tower block from a reset')
        ''')

    def test_unreadable_paid_mark_blocks_the_save(self):
        self.h.lua.execute('''
            local p=_InfiniteTowerProgressDomainLogic
            for _,bad in ipairs({-1,1.5,'2'}) do
                local data={infiniteTower={schemaVersion=1,highestClearedFloor=1,rewardedThroughFloor=bad}}
                assert(p:ValidateStored(data)=='RESOURCE_INFINITE_TOWER_INVALID', tostring(bad))
                assert(p:RecordClear(data,2,1).ok==false)
            end
            assert(p:ValidateStored({infiniteTower={schemaVersion=2}})=='RESOURCE_NESTED_SCHEMA_FUTURE_infiniteTower')
        ''')


class TowerFloorValidation(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlacementCombatGridLogic', ['IsReserved'])
        self.h.load_class('InfiniteTowerEncounterDomainLogic', ['ValidateFloor', 'StatDungeonId'])
        self.h.lua.execute('''
            rules={BOSS_FLOOR_INTERVAL=5,MAX_TOTAL_MONSTERS=30,MAX_REINFORCEMENT_COUNT=20,MIN_MONSTERS_PER_FLOOR=8,
                MAX_SPECIES_PER_FLOOR=3,REINFORCEMENT_DELAY_TICKS=200,REINFORCEMENT_INTERVAL_TICKS=20,
                NORMAL_FLOOR_MAX_TICKS=1200,BOSS_FLOOR_MAX_TICKS=2400}
            _InfiniteTowerCatalogLogic={GetRule=function(_,key) return rules[key] or 0 end}
            _DungeonCombatCatalogLogic={MonsterDefinition=function(_,id) return {monsterKind='NORMAL'} end}
            _SkillDefinitionCatalogLogic={GetOwnedSkill=function(_,id) return {monsterId=string.sub(id,15)} end}
            local placements={}
            for row=0,3 do table.insert(placements,{cell=row*8+5,monsterId='mon_slime'}) end
            floor={floor=1,enabled=true,bossFloor=false,placements=placements,reinforcementCount=4,
                reinforcementMonsterId='mon_slime'}
        ''')

    def test_last_reinforcement_must_enter_before_the_time_limit(self):
        self.h.lua.execute('''
            local d=_InfiniteTowerEncounterDomainLogic
            assert(d:ValidateFloor(floor)=='', d:ValidateFloor(floor))
            rules.REINFORCEMENT_INTERVAL_TICKS=400
            assert(d:ValidateFloor(floor)=='TOWER_REINFORCEMENT_TOO_LATE', 'last entry at tick 1400 >= 1200')
            floor.reinforcementCount=0
            for row=4,6 do table.insert(floor.placements,{cell=row*8+5,monsterId='mon_slime'}) end
            table.insert(floor.placements,{cell=6,monsterId='mon_slime'})
            assert(d:ValidateFloor(floor)=='', 'a floor without reinforcements has no entry window')
        ''')

    def test_cells_follow_the_engine_monster_half(self):
        self.h.lua.execute('''
            local d=_InfiniteTowerEncounterDomainLogic
            floor.placements[1].cell=4
            assert(d:ValidateFloor(floor)=='TOWER_CELL_INVALID', 'column 4 is the party half')
            assert(d:StatDungeonId(1)=='DUN_LOW_RUINS' and d:StatDungeonId(9)=='DUN_TOP_RUINS')
        ''')


class ReinforcementBarrier(unittest.TestCase):
    def test_a_long_deferral_keeps_one_future_barrier(self):
        h = create_harness()
        h.load_class('PlacementCombatGridLogic', ['IsReserved'])
        h.load_class('CombatReinforcementLogic', ['SpawnDue'])
        h.lua.execute('''
            local units={}
            for cell=1,56 do
                if _PlacementCombatGridLogic:IsReserved(cell) then table.insert(units,{alive=true,hp=1,cell=cell}) end
            end
            local state={units=units,seed=7,barrierTicks={200},reinforcements={{id='M9',spawnAtTick=200}}}
            for tick=200,900 do
                local entered=_CombatReinforcementLogic:SpawnDue(state,tick)
                assert(#entered==0)
            end
            assert(#state.barrierTicks==1 and state.barrierTicks[1]==901, 'barriers='..#state.barrierTicks)
            assert(state.reinforcements[1].spawnAtTick==901, 'the waiting unit is due on the next tick')
        ''')


class TowerSquadAndSession(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua

    def test_the_confirmed_squad_fights(self):
        self.h.load_class('InfiniteTowerApplicationLogic', ['BuildPartySnapshots'])
        self.lua.execute('''
            local squads={GetData=function() return {activeSquadId='A',squads={
                {squadId='A',memberIds={'a1','a2','a3'}},{squadId='B',memberIds={'b1','b2','b3'}}}} end}
            local characters={GetEligibility=function() return {ok=true} end,
                BuildCombatantSnapshot=function(_,id) return {id=id} end}
            local parts={['script.SquadDataComponent']=squads,['script.CharacterDataComponent']=characters,
                ['script.PlayerInventoryComponent']={},['script.PendingJobComponent']={}}
            owner={GetComponent=function(_,name) return parts[name] end}
            _SquadRuleCatalogLogic={GetInteger=function() return 3 end}
            local picked=_InfiniteTowerApplicationLogic:BuildPartySnapshots(owner,'B',{1,2,3})
            assert(picked.ok and picked.snapshots[1].id=='b1' and picked.snapshots[3].placementCell==3)
            local fallback=_InfiniteTowerApplicationLogic:BuildPartySnapshots(owner,'',nil)
            assert(fallback.ok and fallback.snapshots[1].id=='a1', 'an unnamed squad falls back to the active one')
            assert(_InfiniteTowerApplicationLogic:BuildPartySnapshots(owner,'Z',nil).code=='SQUAD_INVALID')
        ''')

    def test_a_released_board_and_a_lost_start(self):
        self.h.load_class('InfiniteTowerBattleSessionLogic', ['OnBoardReleased', 'Reject', 'OwnsPreparation'])
        self.lua.execute('''
            local s=_InfiniteTowerBattleSessionLogic
            navigated={}; toasts={}
            _UIScreenStateLogic={Navigate=function(_,action) table.insert(navigated,action) end}
            _ToastPresenterLogic={ShowText=function(_,text) table.insert(toasts,text) end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end,Format=function(_,key) return key end}
            s.Phase='BATTLE'; s:OnBoardReleased('POST_COMBAT_TOWER')
            assert(s.Phase=='BATTLE', 'the post-battle release leaves the result flow alone')
            s.Phase='PREPARED'; s:OnBoardReleased('RESET_SESSION')
            assert(s.Phase=='' and not s:OwnsPreparation(), 'a torn-down preparation stops owning the board')
            local reopened=0
            s.Phase='START_REQUEST'; s.Reopen={run=function() reopened=reopened+1 end}
            s:Reject('REQUEST_TIMEOUT')
            assert(reopened==0 and s.Phase=='' and navigated[1]=='OPEN_DUNGEON_EXPEDITION', 'a lost start goes back to the tab')
            assert(toasts[1]=='ui.dispatch.tower.result_unknown')
            s.Phase='START_REQUEST'; s.Reopen={run=function() reopened=reopened+1 end}
            s:Reject('COMBAT_INVALID')
            assert(reopened==1 and s.Phase=='PREPARED', 'an explicit rejection reopens the board')
        ''')


class ShippedFloors(unittest.TestCase):
    def test_every_shipped_reinforcement_enters_before_the_time_limit(self):
        with (CATALOGS / 'InfiniteTowerRuleData.csv').open(encoding='utf-8-sig', newline='') as f:
            rules = {r['ruleKey']: int(r['value']) for r in csv.DictReader(f)}
        with (CATALOGS / 'InfiniteTowerFloorData.csv').open(encoding='utf-8-sig', newline='') as f:
            floors = list(csv.DictReader(f))
        self.assertGreaterEqual(len(floors), 10)
        for row in floors:
            count = int(row['reinforcementCount'] or 0)
            if count < 1:
                continue
            boss = row['bossFloor'].strip().upper() in ('TRUE', '1')
            limit = rules['BOSS_FLOOR_MAX_TICKS' if boss else 'NORMAL_FLOOR_MAX_TICKS']
            last = rules['REINFORCEMENT_DELAY_TICKS'] + (count - 1) * rules['REINFORCEMENT_INTERVAL_TICKS']
            self.assertLess(last, limit, row['floor'])


if __name__ == '__main__':
    unittest.main()
