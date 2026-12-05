"""Remember confirmed starting cells within one dungeon run; execute authored mLua bodies."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness
from shared_boss_runtime_persistence_regression import boot


class RememberedCombatFormation(unittest.TestCase):
    def normal_harness(self):
        h = create_harness()
        h.load_class("PlacementCombatGridLogic")
        h.load_class("SharedBossCombatPolicyLogic")
        h.load_class("AsyncSnapshotLogic", {"CopyValue"})
        h.load_class("PlayerRunStateComponent", {"BuildCurrentBattleSnapshots"})
        h.load_class("PlayerRunStateSupportLogic", {"SupportStartPreparedCombat", "SupportHandleManualCombatReplay"})
        h.lua.execute('''
            _ExplorationPartyHpDomainLogic={BuildCombatSnapshots=function(self,party)
                return {ok=true,snapshots=_AsyncSnapshotLogic:CopyValue(party.snapshots)} end}
            _ManualExplorationLogic={GetNodeForRun=function() return {} end}
            _ExplorationRuleCatalogLogic={GetInteger=function() return 10000 end}
            local support=_PlayerRunStateSupportLogic
            support.SupportBuildManualCombatEncounter=function() return {kind='NORMAL'} end
            support.SupportFinalizeManualCommandSettlement=function() end
            support.SupportBuildManualCommandResult=function(self,data,handle,applied,replay)
                return {ok=true,replay=replay} end
            _HeadlessCombatLogic={SimRuleVersion='test',InitializeBattleState=function(self,snapshots)
                local units={}
                for i,s in ipairs(snapshots) do table.insert(units,{id='U'..i,team='PARTY',characterId=s.characterId}) end
                _PlacementCombatGridLogic:InitializeUnits(units,snapshots)
                return {units=units,cues={}} end,
                EmitBattleSpawnCues=function(self,units,cues)
                    for _,u in ipairs(units) do table.insert(cues,{type='SPAWN',team=u.team,cell=u.cell,
                        characterId=u.characterId}) end end}
            party={partyId='P',nodeId='N',snapshots={{characterId='melee'},{characterId='archer'},{characterId='mage'}}}
            data={version=1,run={runId='R',seed=1,dungeonId='D',manual={playerPartyId='P',turn=1,parties={P=party}}}}
            runHandle={BuildCurrentBattleSnapshots=function(self,p,f,c)
                return _PlayerRunStateComponent:BuildCurrentBattleSnapshots(p,f,c) end,
                Failure=function(self,code) return {ok=false,code=code} end}
            function prepare()
                return support:SupportHandleManualCombatReplay(data,runHandle,{stopReason='REPLAY'},party,
                    {},100,100,10000,nil,nil,nil)
            end
        ''')
        return h

    def test_confirmed_start_restores_next_preview_not_combat_end_or_failed_start(self):
        h = self.normal_harness()
        h.lua.execute('''
            local s=_PlayerRunStateSupportLogic
            local first=prepare()
            assert(first.ok and first.replay.cues[1].cell==19 and party.lastPlacementByCharacterId==nil)
            local handleReplay=s.SupportHandleManualCombatReplay
            s.SupportHandleManualCombatReplay=function() return {ok=false,code='FAILED'} end
            local failed=s:SupportStartPreparedCombat(data,nil,runHandle,'[20,18,33]','failed')
            assert(not failed.ok and party.lastPlacementByCharacterId==nil)
            s.SupportHandleManualCombatReplay=function(self,current,handle,applied)
                -- End positions deliberately differ from the submitted starting cells.
                return {ok=true,applied=applied,replay={winner='PARTY',partyStates={
                    {characterId='melee',cell=30},{characterId='archer',cell=31},{characterId='mage',cell=32}}}} end
            local started=s:SupportStartPreparedCombat(data,nil,runHandle,'[20,18,33]','start')
            assert(started.ok and data.run.manual.preparedCombat==nil)
            assert(party.lastPlacementByCharacterId.melee==20 and party.lastPlacementByCharacterId.archer==18
                and party.lastPlacementByCharacterId.mage==33 and party.snapshots[1].placementCell==nil)
            data=_HttpService:JSONDecode(_HttpService:JSONEncode(data));party=data.run.manual.parties.P
            s.SupportHandleManualCombatReplay=handleReplay
            local second=prepare()
            for i,c in ipairs({20,18,33}) do assert(second.replay.cues[i].cell==c,'next preview reset formation') end
        ''')

    def test_reordered_members_keep_their_cells_and_new_run_has_no_memory(self):
        h = self.normal_harness()
        h.lua.execute('''
            party.lastPlacementByCharacterId={melee=20,archer=18,mage=33}
            party.snapshots={party.snapshots[3],party.snapshots[1],party.snapshots[2]}
            local preview=prepare()
            for i,c in ipairs({33,20,18}) do assert(preview.replay.cues[i].cell==c) end
            local fresh={snapshots=_AsyncSnapshotLogic:CopyValue(party.snapshots)}
            local result=_PlayerRunStateComponent:BuildCurrentBattleSnapshots(fresh,nil,nil)
            assert(result.ok and result.snapshots[1].placementCell==nil,'new run inherited old memory')
            local explicit=_PlayerRunStateComponent:BuildCurrentBattleSnapshots(party,nil,{1,2,3})
            assert(explicit.snapshots[1].placementCell==1 and party.lastPlacementByCharacterId.mage==33)
        ''')

    def test_missing_corrupt_and_incompatible_cells_do_not_displace_valid_memory(self):
        h = self.normal_harness()
        h.lua.execute('''
            local g=_PlacementCombatGridLogic
            local snapshots={{characterId='new'},{characterId='keep'},{characterId='bad'}}
            for _,bad in ipairs({0,57,1.5,'oops',22,false}) do
                local cells=g:ResolveRememberedPartyCells(snapshots,{keep=19,bad=bad},nil,false)
                assert(cells[2]==19,'fallback stole a later member remembered cell')
                local seen={}
                for _,c in ipairs(cells) do
                    assert(c>=1 and c<=56 and not g:IsReserved(c) and not seen[c]);seen[c]=true
                end
            end
            local duplicate=g:ResolveRememberedPartyCells(snapshots,{new=20,keep=20,bad=35},nil,false)
            assert(duplicate[1]==20 and duplicate[2]~=20 and duplicate[3]==35)
            local legacy=g:ResolveRememberedPartyCells(snapshots,nil,nil,false)
            assert(legacy[1]==19 and legacy[2]==27 and legacy[3]==35)
        ''')

    def test_invalid_confirm_request_preserves_existing_formation(self):
        h = self.normal_harness()
        h.lua.execute('''
            party.lastPlacementByCharacterId={melee=20,archer=18,mage=33}
            prepare()
            local before=_HttpService:JSONEncode(party.lastPlacementByCharacterId)
            for _,request in ipairs({'[1,1,3]','[22,18,33]','[0,2,3]','[1,2]','not-json'}) do
                local r=_PlayerRunStateSupportLogic:SupportStartPreparedCombat(data,nil,runHandle,request,'bad')
                assert(not r.ok and _HttpService:JSONEncode(party.lastPlacementByCharacterId)==before)
            end
        ''')

    def test_run_memory_survives_detached_ram_publish_without_aliasing_caller(self):
        h = self.normal_harness()
        h.load_class("MasterDataValueLogic")
        h.load_class("PlayerRunStateComponent", {"ReplaceEphemeralRuntimeData", "GetEphemeralRuntimeData"})
        h.lua.execute('''
            local component=_PlayerRunStateComponent
            party.lastPlacementByCharacterId={melee=20,archer=18,mage=33}
            component._T.ephemeralRuns={R={data=data,mode='MANUAL',originMode='MANUAL'}}
            assert(component:ReplaceEphemeralRuntimeData('R',data))
            party.lastPlacementByCharacterId.melee=1
            local stored=component:GetEphemeralRuntimeData('R').run.manual.parties.P
            assert(stored.lastPlacementByCharacterId.melee==20,'RAM publish aliased the command draft')
            local snapshots=component:BuildCurrentBattleSnapshots(stored,nil,nil)
            for i,c in ipairs({20,18,33}) do assert(snapshots.snapshots[i].placementCell==c) end
        ''')

    def test_shared_boss_restores_memory_on_detached_preview_only(self):
        h = boot()
        h.lua.execute('''
            _ExplorationRunQueryLogic={GetBossNodeId=function() return 'N1' end,GetMainBossNodeId=function() return 'N1' end}
            _HeadlessCombatLogic.EmitBattleSpawnCues=function(self,units,cues)
                for _,u in ipairs(units) do table.insert(cues,{type='SPAWN',unitId=u.id,
                    partyId=u.partyId,team=u.team,cell=u.cell,boss=u.boss,currentHp=u.hp}) end end
            local d=_SharedBossEncounterDomainLogic
            local r=makeRun();local p=r.parties.P01
            d:TryJoinFromLegacy(r,p,'MAIN',{})
            local enc=d:GetEncounter(r,p.pendingSharedBoss.bossInstanceId)
            d:TryJoin(r,'P02',enc.bossInstanceId,{manageNode=false})
            enc.runtime.currentTick=37;enc.runtime.rng.drawIndex=19
            local other=enc.runtime.units[2];other.cell=27;other.hp=63
            p.lastPlacementByCharacterId={[p.snapshots[1].characterId]=38}
            local preview=d:BuildPreparationReplay(r,p,p.snapshots)
            assert(preview.ok)
            local found=false
            for _,cue in ipairs(preview.replay.cues) do
                if cue.isLocalParty then found=true;assert(cue.cell==38) end
                if cue.partyId=='P02' then assert(cue.cell==27 and cue.currentHp==63) end
            end
            assert(found and not p.bossEngaged and #enc.runtime.units==2)
            assert(enc.runtime.currentTick==37 and enc.runtime.rng.drawIndex==19 and other.cell==27)
            local bossCell=_SharedBossCombatPolicyLogic:BossAnchorCell()
            p.lastPlacementByCharacterId={[p.snapshots[1].characterId]=bossCell}
            local fallback=d:BuildPreparationReplay(r,p,p.snapshots)
            for _,cue in ipairs(fallback.replay.cues) do
                if cue.isLocalParty then assert(cue.cell~=bossCell and cue.cell==22) end
            end
        ''')


if __name__ == "__main__":
    unittest.main()
