"""Actual CSV PUSH -> BACKSTEP and shared-party occupancy, without Maker/full battle."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost


class SharedBossSpatialOccupancyTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        rows = {row["skillId"]: row for row in self.h.rows("MonsterSkillData")}
        back_rule = json.loads(rows["skill_monster_mon_ruins_samiho"]["parametersJson"])["v2"]
        push_rule = json.loads(rows["skill_monster_boss_hidden_griffey__wing_gale"]["parametersJson"])["v2"]
        self.h.lua.globals().backRule = self.h.table(back_rule)
        self.h.lua.globals().backOp = self.h.table(next(op for op in back_rule["ops"] if op["op"] == "MOVE"))
        self.h.lua.globals().pushRule = self.h.table(push_rule)
        self.h.lua.globals().pushOp = self.h.table(next(op for op in push_rule["ops"] if op["op"] == "PUSH"))
        self.h.load("MonsterSkillV2SpatialLogic")
        self.h.lua.execute("""
            function spatialFixture(shared, sameParty)
                local function actor(id, party, boss)
                    return {id=id,partyId=party,ownerPartyId=party,team=boss and 'MONSTER' or 'PARTY',
                        alive=true,hp=100,maxHp=100,boss=boss == true,rangeCells=1}
                end
                local a=actor('P02:1','P02',false)
                local front=actor('P02:2','P02',false)
                local rear=actor('P02:3','P02',false)
                local other=actor('P03:1','P03',false)
                local otherRear=actor('P03:2','P03',false)
                local otherSide=actor('P03:3','P03',false)
                local boss=actor('BOSS','',true)
                local units={a,front,rear,other,otherRear,otherSide,boss}
                local resolve=function(cell) return _CombatGridGeometryLogic:Cell(cell) end
                _SharedBossCombatPolicyLogic:PlaceUnit(a,2,1,resolve)
                _SharedBossCombatPolicyLogic:PlaceUnit(front,2,2,resolve)
                _SharedBossCombatPolicyLogic:PlaceUnit(rear,2,3,resolve)
                _SharedBossCombatPolicyLogic:PlaceUnit(other,3,1,resolve)
                _SharedBossCombatPolicyLogic:PlaceUnit(otherRear,3,2,resolve)
                _SharedBossCombatPolicyLogic:PlaceUnit(otherSide,3,3,resolve)
                _SharedBossCombatPolicyLogic:PlaceUnit(boss,0,1,resolve)
                assert(a.cell==22 and front.cell==23 and rear.cell==14 and other.cell==29 and boss.cell==21)
                boss.committedAttackPartyId='P03'
                local cues={}
                _HeadlessCombatResultLogic:ResetCueBudget()
                _MonsterSkillV2SpatialLogic:Apply({source=boss,units=units,cues=cues,tick=1,
                    id='skill_monster_boss_hidden_griffey__wing_gale',root='push',rule=pushRule},other,pushOp)
                assert(other.cell==30,'Actual authored PUSH must reach the blocking cell')
                if sameParty then other.partyId='P02' other.ownerPartyId='P02' end
                if not shared then for _,unit in ipairs(units) do unit.bossCombatMode='' end end
                local ctx={source=a,units=units,cues=cues,tick=2,
                    id='skill_monster_mon_ruins_samiho',root='backstep',rule=backRule}
                return a,other,boss,units,ctx
            end
        """)

    def tearDown(self):
        self.h.verify()

    def test_authored_backstep_ignores_the_other_party_after_authored_boss_push(self):
        self.h.lua.execute("""
            local a,other,boss,units,ctx=spatialFixture(true,false)
            local beforeQ,beforeR=a.gridQ,a.gridR
            assert(not _SharedBossCombatPolicyLogic:BlocksCell(a,other))
            _MonsterSkillV2SpatialLogic:Move(ctx,boss,backOp)
            assert(backOp.cells==1,'Authored BACKSTEP fixture changed; review its destination')
            assert(a.cell==30 and other.cell==30,'Neutral party must not block the destination')
            assert(a.gridQ==beforeQ and a.gridR==beforeR+1,'Neutral party must not block authored BACKSTEP')
        """)

    def test_legacy_fractional_backstep_keeps_its_hex_and_ignores_neutral_occupancy(self):
        self.h.lua.execute("""
            local a,other,boss,units,ctx=spatialFixture(true,false)
            local beforeQ,beforeR=a.gridQ,a.gridR
            _MonsterSkillV2SpatialLogic:Move(ctx,boss,{op='MOVE',kind='BACKSTEP',target='SELF',cells=.5})
            assert(a.cell==22 and other.cell==30)
            assert(a.gridQ==beforeQ and a.gridR==beforeR+.5)
        """)

    def test_same_party_and_regular_combat_still_block_the_displacement(self):
        self.h.lua.execute("""
            for _,case in ipairs({{true,true},{false,false}}) do
                local a,other,boss,units,ctx=spatialFixture(case[1],case[2])
                local q,r=a.gridQ,a.gridR
                _MonsterSkillV2SpatialLogic:Move(ctx,boss,backOp)
                assert(a.gridQ==q and a.gridR==r and a.cell==22)
            end
        """)

    def test_boss_and_missing_mover_block_but_dead_occupants_release_their_cell(self):
        self.h.lua.execute("""
            local a,other,boss,units,ctx=spatialFixture(true,true)
            assert(_MonsterSkillV2SpatialLogic:Occupied(units,boss.cell,a.id))
            assert(_MonsterSkillV2SpatialLogic:Occupied(units,other.cell,'missing'))
            other.hp=0
            assert(not _MonsterSkillV2SpatialLogic:Occupied(units,other.cell,a.id))
            other.hp=100 other.alive=false
            assert(not _MonsterSkillV2SpatialLogic:Occupied(units,other.cell,a.id))
        """)


if __name__ == "__main__":
    unittest.main()
