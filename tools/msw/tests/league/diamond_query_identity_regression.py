"""Shared roster queries use typed public identities before deduplication/order.

Native IO, page reader, and catalogs are explicit host ports. Query executes
authored code against copied bytes and the in-memory fallback; no Maker runs.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DiamondQueryIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('DiamondLeagueRosterStorageLogic')
        cls.h.load_class('LeagueRivalRosterLogic', {'DiamondSideSize', 'DiamondGameCount', 'IsFormation', 'IsDiamondDefence'})
        # Since the 2026-10-23 duel revamp a Diamond defence is the DIAMOND tier's battleSize members.
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LeagueTierData.csv').open(encoding='utf-8-sig') as stream:
            cls.roster_size = next(int(row['battleSize']) for row in csv.DictReader(stream) if row['tierId']=='DIAMOND')
        cls.lua.globals().rosterSize = cls.roster_size

    def setUp(self):
        self.lua.execute("""
            durable=false;reads=0
            _SharedEndgameStorageLogic={IsDurableRelease=function() return durable end,
                AppendIndexedSnapshotKeys=function(_,index,min,max,limit,keys)
                    table.insert(keys,'one');table.insert(keys,'two')
                end}
            _LeagueCatalogLogic={GetTier=function(_,id) assert(id=='DIAMOND');return {tierId=id,battleSize=rosterSize,roundsToWin=2} end}
            _RivalSquadGenerationLogic={IsValidCombatRosterOfSize=function(_,c,n) return type(c)=='table' and #c==n end}
            _PlacementCombatGridLogic={CellCount=56,IsReserved=function(_,cell) return (cell-1)%8>=4 end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            _SharedStoragePolicyCatalogLogic={GetInteger=function() return 100 end}
            _EndgameSnapshotStorageLogic={GetPowerIndex=function() return {} end,GetSnapshotStorage=function() return {} end}
            _SharedStorageBatchLogic={ReadGlobal=function() reads=reads+1;return {code=0,pages={}} end}
            _MasterDataValueLogic.ReadStoragePages=function() return {ok=true,items=storedRows} end
            function snapshot(id)
                local combatants={}
                for i=1,rosterSize do combatants[i]={power=10} end
                -- Duel defences (2026-10-23) carry one formation per Diamond game.
                local formations={}
                for game=1,3 do
                    local slots,cells={},{}
                    for i=1,rosterSize do slots[i]=i; cells[i]=(i-1)*8+1 end
                    formations[game]={slots=slots,cells=cells}
                end
                return {publicOwnerId=id,leagueTierId='DIAMOND',active=true,privateUserId='',combatants=combatants,
                    formations=formations}
            end
            function installRows(rows)
                storedRows={}
                _DiamondLeagueRosterStorageLogic.MakerRosters={}
                for i,row in ipairs(rows) do
                    _DiamondLeagueRosterStorageLogic.MakerRosters[tostring(i)]=row
                    storedRows[i]={Value=_HttpService:JSONEncode(row)}
                end
            end
        """)

    def test_nonstring_public_ids_cannot_crash_or_occupy_a_valid_roster_slot(self):
        self.lua.execute("""
            for _,published in ipairs({false,true}) do
                durable=published
                installRows({snapshot('B'),snapshot(123),snapshot(true),snapshot({bad='id'}),snapshot('A')})
                local result=_DiamondLeagueRosterStorageLogic:Query('SELF')
                assert(result.ok and #result.snapshots==2,result.code)
                assert(result.snapshots[1].publicOwnerId=='A' and result.snapshots[2].publicOwnerId=='B')
            end
        """)

    def test_filtering_remains_private_self_free_and_deterministic_after_byte_reload(self):
        self.lua.execute("""
            local inactive=snapshot('OLD');inactive.active=false
            local foreign=snapshot('LOWER');foreign.leagueTierId='PLATINUM'
            local private=snapshot('PRIVATE');private.privateUserId='private-profile'
            installRows({snapshot('SELF'),snapshot('B'),snapshot('A'),snapshot('A'),inactive,foreign,private})
            local before=_HttpService:JSONEncode(storedRows)
            for _,published in ipairs({false,true}) do
                durable=published
                local result=_DiamondLeagueRosterStorageLogic:Query('SELF')
                assert(result.ok and #result.snapshots==2)
                assert(result.snapshots[1].publicOwnerId=='A' and result.snapshots[2].publicOwnerId=='B')
                assert(_HttpService:JSONEncode(storedRows)==before,'query rewrote source records')
            end
            assert(reads==1,'in-memory read accessed the native storage port')
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
