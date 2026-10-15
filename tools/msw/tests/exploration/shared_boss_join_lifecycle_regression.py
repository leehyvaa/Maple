"""Committed preparation recovery and repeated live actor reuse.

Combat, command/JSON boundaries, and slot allocation execute product methods.
Native display and persistence-readiness ports are explicit test doubles only.
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost


class PreparationRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={}, verify_each_snapshot=False)
        g = self.h.lua.globals()
        g._UtilLogic = self.h.table({"ElapsedSeconds": 0, "ServerElapsedSeconds": 0})
        g.makeBossData = self.h.lua.execute(
            (ROOT / "tools/msw/fixtures/shared_boss_join_lifecycle.lua").read_text(encoding="utf-8"))
        self.h.lua.execute("""
            function staleBossData(kind)
                local data=makeBossData(5199)
                local manual=data.run.manual
                local id='boss:'..kind..':5199'
                manual.environment.bossEncounters={ [id]={bossInstanceId=id,bossKind=kind,
                    state='DEFEATED',hp=0,maxHp=5330,combatSerial=1,
                    contributionLedger={P02={damage=5330}},slots={'','',''},
                    participantsByParty={P02={active=false,participationId='prior:P02'}},
                    settlementReceipt={defeatEventId='receipt:'..id,
                        rows={{partyId='P02',eligible=true,displayBp=10000}},
                        dropSources={{sourceId='drop-original',claimed=true}}}} }
                local pending={bossKind=kind,bossInstanceId=id}
                manual.parties.P01.pendingSharedBoss=pending
                manual.preparedCombat={sharedBoss=pending,applied={stopReason='REPLAY'},
                    preview={preparation=true,cues={{type='SPAWN',unitId='preview'}}}}
                manual.stopReason='REPLAY'
                return data
            end
        """)

    def tearDown(self):
        self.h.verify()
        self.assertEqual(self.h.adaptations, [])

    def test_legacy_preparation_after_authored_npc_kill_recovers_without_granting_player_rewards(self):
        before_receipt, after_receipt = self.h.lua.execute("""
            local data=makeBossData(5104)
            local r=data.run.manual
            local d=_SharedBossEncounterDomainLogic
            for _,id in ipairs({'P02','P03'}) do
                assert(d:TryJoinFromLegacy(r,r.parties[id],'MAIN',{}).joined)
            end
            local p=r.parties.P01
            assert(d:TryJoinFromLegacy(r,p,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED')
            local preview=d:BuildPreparationReplay(r,p,p.snapshots)
            assert(preview.ok)
            local oldPreparation={sharedBoss=p.pendingSharedBoss,applied={stopReason='REPLAY'},preview=preview.replay}
            p.pendingSharedBoss=nil
            for tick=1,200 do
                assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,50).ok)
                if not d:HasActiveEncounter(r) then break end
            end
            local enc=d:GetEncounter(r,'boss:MAIN:5104')
            assert(enc.state=='DEFEATED' and enc.hp==0 and enc.settlementReceipt)
            assert(enc.contributionLedger.P01==nil and not p.bossEngaged)
            -- Reconstruct the released bug's saved shape; current placement must never advance to this state.
            r.preparedCombat=oldPreparation;p.pendingSharedBoss=oldPreparation.sharedBoss
            local before=_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(enc.settlementReceipt))
            local c=_PlayerRunStateComponent
            c:RestorePayload(_HttpService:JSONEncode(data))
            local result=c:ApplyManualCommand('fixture-owner',r.runId,'START_COMBAT','[1,2,3]',7,'repair',{})
            assert(result.ok and result.mutated and result.version==8 and result.replay==nil)
            local recovered=c:GetData()
            assert(recovered.run.manual.preparedCombat==nil)
            assert(recovered.run.manual.parties.P01.pendingSharedBoss==nil)
            assert(recovered.run.combat.status=='PENDING' and result.run.combatPreparation==nil)
            local after=_HttpService:JSONEncode(recovered.run.manual.environment.bossEncounters['boss:MAIN:5104'].settlementReceipt)
            local plan=_ManualExplorationRequestViewPolicyLogic:PlanCommandPresentation(result,'','START_COMBAT',nil,p)
            assert(plan.action=='PREPARATION_CANCELLED' and plan.clearPendingCommand)
            local navigation=''
            _UIScreenStateLogic={Navigate=function(self,action) navigation=action end}
            assert(_ManualExplorationMapGraphRequestPresenterLogic:SupportPresentCommandBranch({},plan))
            assert(navigation=='RESUME_MANUAL')
            return before,after
        """)
        self.assertEqual(json.loads(before_receipt), json.loads(after_receipt))

    def test_saved_formats_repair_roundtrip_is_idempotent_and_preserves_receipts_and_cargo(self):
        for kind in ("MAIN", "HIDDEN", "DIMENSIONAL"):
            for storage in ("DURABLE", "EPHEMERAL_RUN_V1"):
                with self.subTest(kind=kind, storage=storage):
                    data = self.h.plain(self.h.lua.globals().staleBossData(kind))
                    if storage != "DURABLE":
                        data["run"]["storageModel"] = storage
                    data["run"]["manual"]["parties"]["P02"]["carriedItems"] = [
                        {"instanceId": "retained-equipment", "quantity": 1, "enhancementLevel": 3}]
                    data["run"]["manual"]["processedCombatDefeatKeys"] = {
                        "schemaVersion": 1, "old-battle": {"applied": True, "battleKey": "old-battle"}}
                    before = copy.deepcopy(data)
                    lua_data = self.h.lua.globals()._HttpService.JSONDecode(None, json.dumps(data))
                    changed = self.h.call("PlayerRunStateSupportLogic", "SupportRecoverFinishedBossPreparation", lua_data)
                    self.assertTrue(changed)
                    # Use the shipped aggregate encoder, then the existing cache decoder after a reload.
                    raw = self.h.call("PlayerRunStateComponent", "EncodeData", lua_data, "MANUAL_COMMAND")
                    self.h.call("PlayerRunStateComponent", "RestorePayload", raw)
                    reloaded = self.h.call("PlayerRunStateComponent", "GetData")
                    self.assertFalse(self.h.call("PlayerRunStateSupportLogic", "SupportRecoverFinishedBossPreparation", reloaded))
                    after = self.h.plain(reloaded)
                    before["run"]["manual"].pop("preparedCombat")
                    before["run"]["manual"]["parties"]["P01"].pop("pendingSharedBoss")
                    before["run"]["manual"]["stopReason"] = "USER_CHOICE"
                    before["run"]["combat"]["status"] = "PENDING"
                    # CopyJsonSafe may omit empty Lua containers; compare using that same released codec.
                    expected = self.h.call("PlayerRunStateComponent", "EncodeData", self.h.table(before), "MANUAL_COMMAND")
                    self.assertEqual(json.loads(raw), json.loads(expected))
                    self.assertEqual(after["run"]["manual"]["parties"]["P02"]["carriedItems"][0]["instanceId"], "retained-equipment")

    def test_uncommitted_active_foreign_and_real_battle_states_are_untouched(self):
        self.h.lua.execute("""
            local mutations={
                function(data,enc) enc.state='ENGAGED' end,
                function(data,enc) enc.settlementPending=true end,
                function(data,enc) enc.roundEndPending='TIMEOUT' end,
                function(data,enc) enc.participantDetachPending=true end,
                function(data,enc) data.run.pendingBattle={battleId='real-pending',receipt='keep'} end,
                function(data,enc) data.run.manual.parties.P01.bossEngaged=true end,
                function(data,enc) data.run.manual.parties.P01.pendingSharedBoss.bossInstanceId='different' end,
                function(data,enc) data.run.manual.environment.bossEncounters={} end,
                function(data,enc) data.run.manual.state='TIMEOUT' end}
            for _,mutate in ipairs(mutations) do
                local data=staleBossData('MAIN')
                -- The saved representation has detached pending and preparation tables.
                data=_HttpService:JSONDecode(_HttpService:JSONEncode(data))
                mutate(data,data.run.manual.environment.bossEncounters['boss:MAIN:5199'])
                local before=_HttpService:JSONEncode(data)
                assert(not _PlayerRunStateSupportLogic:SupportRecoverFinishedBossPreparation(data))
                assert(_HttpService:JSONEncode(data)==before)
            end
        """)

    def test_server_frame_repairs_finished_saved_run_once_and_respects_write_guard(self):
        self.h.lua.execute("""
            local c=_PlayerRunStateComponent
            c.IsServer=function() return true end
            c._T={}
            local busy,dirty=false,0
            _PersistenceHooksLogic={SaveCoordinatorState=function()
                return {present=true,requestReady=true,operationInProgress=busy,writeInProgress=false} end,
                MarkDomainDirty=function() dirty=dirty+1 end}
            c:RestorePayload(_HttpService:JSONEncode(staleBossData('MAIN')))
            busy=true;c:OnUpdate(0.05)
            assert(c:GetData().run.manual.preparedCombat and dirty==0)
            busy=false;c:OnUpdate(0.05)
            assert(c:GetData().run.manual.preparedCombat==nil and dirty==1)
            local saved=c.PayloadJson
            c:OnUpdate(0.05)
            assert(c.PayloadJson==saved and dirty==1)
        """)

    def test_repair_command_is_owned_versioned_and_duplicate_safe(self):
        self.h.lua.execute("""
            local c=_PlayerRunStateComponent
            local data=staleBossData('MAIN')
            c:RestorePayload(_HttpService:JSONEncode(data))
            local original=c.PayloadJson
            local function start(owner,version,id)
                return c:ApplyManualCommand(owner,data.run.runId,'START_COMBAT','[1,2,3]',version,id,{})
            end
            assert(start('wrong',7,'repair').code=='NOT_OWNER' and c.PayloadJson==original)
            assert(start('fixture-owner',6,'repair').code=='VERSION_CONFLICT' and c.PayloadJson==original)
            local result=start('fixture-owner',7,'repair')
            assert(result.ok and result.version==8 and result.mutated)
            local saved=c.PayloadJson
            local duplicate=start('fixture-owner',7,'repair')
            assert(duplicate.ok and not duplicate.mutated and duplicate.version==8 and c.PayloadJson==saved)
            assert(start('fixture-owner',8,'second-start').code=='COMBAT_NOT_PREPARED')
            local moved=c:ApplyManualCommand('fixture-owner',data.run.runId,'MOVE_PARTY','F04',8,'move',{})
            assert(moved.ok,'movement must resume after preparation recovery: '..tostring(moved.code))
        """)

    def test_ephemeral_frame_repairs_ram_without_rewriting_durable_header(self):
        self.h.lua.execute("""
            local c=_PlayerRunStateComponent
            c.IsServer=function() return true end
            local data=staleBossData('MAIN');data.run.storageModel='EPHEMERAL_RUN_V1'
            local id=data.run.runId
            c._T={ephemeralRuns={[id]={data=data,mode='MANUAL',originMode='MANUAL',headerRevision=1}}}
            local header={schemaVersion=1,version=7,state='ACTIVE_WAITING_INPUT',run={runId=id,
                storageModel='EPHEMERAL_RUN_V1',ownerProfileCode='fixture-owner',state='ACTIVE_WAITING_INPUT'}}
            c:RestorePayload(_HttpService:JSONEncode(header))
            local bytes=c.PayloadJson
            _PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,requestReady=true} end,
                MarkDomainDirty=function() error('ephemeral repair must not dirty the durable header') end}
            c:OnUpdate(0.05)
            local repaired=c:GetEphemeralRuntimeData(id)
            assert(repaired.run.manual.preparedCombat==nil and repaired.run.combat.status=='PENDING')
            assert(c.PayloadJson==bytes)
        """)

    def test_authority_frame_repairs_legacy_finished_preparation_while_another_boss_is_active(self):
        self.h.lua.execute("""
            local data=makeBossData(5104);data.run.storageModel='EPHEMERAL_RUN_V1'
            local m=data.run.manual;local d=_SharedBossEncounterDomainLogic
            for _,id in ipairs({'P02','P03'}) do assert(d:TryJoinFromLegacy(m,m.parties[id],'MAIN',{}).joined) end
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(m,10000).ok)
            assert(m.environment.bossEncounters['boss:MAIN:5104'].state=='DEFEATED')
            local player=m.parties.P01
            -- Old saved state only: retain its completed boss preparation while an unrelated fight exists.
            player.pendingSharedBoss={bossKind='MAIN',bossInstanceId='boss:MAIN:5104'}
            m.preparedCombat={sharedBoss=player.pendingSharedBoss,applied={stopReason='REPLAY'},preview={preparation=true}}
            m.environment.hiddenBoss={active=true,defeated=false,nodeId=m.parties.P02.nodeId,hp=10000,maxHp=10000,
                monsterId='boss_normal_mano',encounterState='ROAM'}
            assert(d:TryJoinFromLegacy(m,m.parties.P02,'HIDDEN',{}).joined)
            local c=_PlayerRunStateComponent;local id=data.run.runId
            c.IsServer=function() return true end
            c._T={ephemeralRuns={[id]={data=data,mode='MANUAL',originMode='MANUAL',headerRevision=1}}}
            c:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,version=7,state='ACTIVE_WAITING_INPUT',
                run={runId=id,storageModel='EPHEMERAL_RUN_V1',ownerProfileCode='fixture-owner',state='ACTIVE_WAITING_INPUT'}}))
            local bytes=c.PayloadJson
            _PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,requestReady=true} end,
                MarkDomainDirty=function() error('ephemeral fight rewrote a durable header') end}
            c:OnUpdate(10)
            local after=c:GetEphemeralRuntimeData(id)
            local enc=after.run.manual.environment.bossEncounters['boss:MAIN:5104']
            assert(enc.state=='DEFEATED' and enc.settlementReceipt and enc.contributionLedger.P01==nil)
            assert(after.run.manual.preparedCombat==nil and after.run.combat.status=='PENDING')
            assert(after.run.manual.environment.bossEncounters['boss:HIDDEN:5104'].runtime.currentTick==0)
            assert(c.PayloadJson==bytes)
        """)


class SharedBossRoamingLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={}, verify_each_snapshot=False)
        g = self.h.lua.globals()
        g._UtilLogic = self.h.table({"ElapsedSeconds": 0, "ServerElapsedSeconds": 0})
        g.makeBossData = self.h.lua.execute(
            (ROOT / "tools/msw/fixtures/shared_boss_join_lifecycle.lua").read_text(encoding="utf-8"))
        g.assertJsonSame = lambda left, right: self.assertEqual(json.loads(left), json.loads(right))
        self.h.lua.execute("""
            function roamingBossData(kind,seed)
                local data=makeBossData(seed)
                local actor={active=true,defeated=false,nodeId='F04',hp=10000,maxHp=10000,
                    monsterId='boss_normal_mano',encounterState='ROAM',actionGauge=100,mobility=10}
                data.run.manual.environment[kind=='HIDDEN' and 'hiddenBoss' or 'dimensionalBoss']=actor
                return data,actor
            end
            function roamingDriver(kind)
                return kind=='HIDDEN' and _ManualExplorationHiddenBossDomainLogic or _ManualExplorationDimensionalBossDomainLogic
            end
            function finishDimensionalFixture(failSettlement)
                local data,actor=roamingBossData('DIMENSIONAL',5210)
                local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
                _DungeonCatalogLogic:LoadAndValidate()
                local pool=_DungeonContentRepositoryLogic:GetDungeonDimensionalBossPool(r.dungeonId)
                assert(#pool>0)
                actor.monsterId=pool[1].monsterId;actor.nodeId='F05';actor.actionGauge=0
                for _,id in ipairs({'P02','P03'}) do assert(d:TryJoinFromLegacy(r,r.parties[id],'DIMENSIONAL',{}).joined) end
                r.sharedBossFailSettlement=failSettlement
                local enc=d:GetEncounter(r,d:InstanceId(r,'DIMENSIONAL'))
                for tick=1,2400 do
                    local advanced=_SharedBossClockSupportLogic:AdvanceAuthority(r,50)
                    if failSettlement and advanced.code=='SETTLEMENT_COMMIT_FAILED' then return data,enc end
                    assert(advanced.ok,tostring(advanced.code))
                    if enc.state~='ENGAGED' then break end
                end
                return data,enc
            end
        """)

    def tearDown(self):
        self.h.verify()
        self.assertEqual(self.h.adaptations, [])

    def test_roaming_arrival_visits_all_squads_while_player_prepares_in_either_order(self):
        self.h.lua.execute("""
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                for _,order in ipairs({{'P01','P02','P03'},{'P02','P01','P03'},{'P02','P03','P01'}}) do
                    local data,actor=roamingBossData(kind,5201)
                    local r=data.run.manual;r.partyOrder=order
                    local reason=roamingDriver(kind):ApplyMoveAndResolveCollision(r,actor,'F04','F05')
                    local d=_SharedBossEncounterDomainLogic
                    local enc=d:GetEncounter(r,d:InstanceId(r,kind))
                    assert(reason=='REPLAY' and r.stopReason=='REPLAY','player preparation lost its presentation priority')
                    assert(d:CountActive(enc)==2,'co-located NPCs were skipped at player preparation')
                    assert(not r.parties.P01.bossEngaged and r.parties.P01.pendingSharedBoss)
                    assert(r.parties.P02.bossEngaged and r.parties.P03.bossEngaged and actor.movementFrozenByCombat)
                    assert(enc.contributionLedger.P01==nil and #enc.runtime.units==7)
                    local preview=d:BuildPreparationReplay(r,r.parties.P01,r.parties.P01.snapshots)
                    assert(preview.ok and d:CountActive(enc)==2,'preview joined authoritative battle')
                    assert(d:TryJoinFromLegacy(r,r.parties.P01,kind,{confirmPreparation=true,requestId='start'}).joined)
                    assert(d:CountActive(enc)==3 and #enc.runtime.units==10)
                end
            end
        """)

    def test_legacy_moved_boss_preparation_cannot_join_from_old_node_and_command_recovers(self):
        self.h.lua.execute("""
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                local data,actor=roamingBossData(kind,5202)
                local r=data.run.manual;local p=r.parties.P01;local d=_SharedBossEncounterDomainLogic
                p.nodeId='F04';r.parties.P03.nodeId='F01'
                assert(d:TryJoinFromLegacy(r,r.parties.P02,'MAIN',{}).joined)
                assert(d:TryJoinFromLegacy(r,p,kind,{}).code=='BOSS_PREPARATION_REQUIRED')
                local preview=d:BuildPreparationReplay(r,p,p.snapshots);assert(preview.ok)
                r.preparedCombat={sharedBoss=p.pendingSharedBoss,applied={stopReason='REPLAY'},preview=preview.replay}
                assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,1000).paused)
                p=r.parties.P01;actor=r.environment[kind=='HIDDEN' and 'hiddenBoss' or 'dimensionalBoss']
                assert(p.nodeId=='F04' and actor.nodeId==p.nodeId,'current placement must freeze its target')
                -- A released save may already contain the former movement bug; repair without remote participation.
                actor.nodeId='F01'
                local before=_HttpService:JSONEncode(data)
                local rejected=d:TryJoinFromLegacy(r,p,kind,{confirmPreparation=true,requestId='late-start'})
                assert(rejected.code=='BOSS_NODE_MISMATCH' and not rejected.joined,'remote boss join was accepted')
                assert(_HttpService:JSONEncode(data)==before,'rejected join mutated the run')
                local c=_PlayerRunStateComponent;c:RestorePayload(before)
                local result=c:ApplyManualCommand('fixture-owner',r.runId,'START_COMBAT','[1,2,3]',7,'recover',{})
                assert(result.ok and result.version==8 and not result.replay)
                local after=c:GetData()
                assert(after.run.manual.preparedCombat==nil and after.run.manual.parties.P01.pendingSharedBoss==nil)
                assert(after.run.combat.status=='PENDING' and not after.run.manual.parties.P01.bossEngaged)
                local expected=_HttpService:JSONDecode(before)
                expected.run.manual.preparedCombat=nil;expected.run.manual.parties.P01.pendingSharedBoss=nil
                expected.run.manual.stopReason='USER_CHOICE';expected.run.combat.status='PENDING'
                -- Compare the game aggregates across the released read/change/write/reload path.
                assertJsonSame(_HttpService:JSONEncode(after.run.manual.environment),
                    _HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(expected.run.manual.environment)))
                assertJsonSame(_HttpService:JSONEncode(after.run.manual.parties),
                    _HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(expected.run.manual.parties)))
                assert(not _PlayerRunStateSupportLogic:SupportRecoverFinishedBossPreparation(after))
            end
        """)

    def test_second_roaming_boss_cannot_overwrite_existing_player_preparation(self):
        self.h.lua.execute("""
            for _,first in ipairs({'HIDDEN','DIMENSIONAL'}) do
                local second=first=='HIDDEN' and 'DIMENSIONAL' or 'HIDDEN'
                local data,actor=roamingBossData(first,5203)
                local r=data.run.manual;local p=r.parties.P01;p.nodeId='F04'
                local d=_SharedBossEncounterDomainLogic
                assert(d:TryJoinFromLegacy(r,p,first,{}).code=='BOSS_PREPARATION_REQUIRED')
                r.preparedCombat={sharedBoss=_MasterDataValueLogic:CopyValue(p.pendingSharedBoss),
                    applied={stopReason='REPLAY'},preview={preparation=true}}
                local old=_HttpService:JSONEncode(p.pendingSharedBoss)
                local other={active=true,defeated=false,nodeId='F03',hp=10000,maxHp=10000,
                    monsterId='boss_normal_mano',encounterState='ROAM'}
                r.environment[second=='HIDDEN' and 'hiddenBoss' or 'dimensionalBoss']=other
                assert(roamingDriver(second):ApplyMoveAndResolveCollision(r,other,'F03','F04')=='REPLAY')
                assert(_HttpService:JSONEncode(p.pendingSharedBoss)==old,'second boss replaced the prepared target')
                assert(r.preparedCombat.sharedBoss.bossKind==first and not p.bossEngaged)
                assert(d:GetEncounter(r,d:InstanceId(r,second))==nil,'unaccepted boss created an encounter')
            end
        """)

    def test_dimensional_npc_kill_commits_skill_drops_in_bag_and_victory_receipt_immediately(self):
        self.h.lua.execute("""
            local data,enc=finishDimensionalFixture(false)
            local r=data.run.manual
            assert(enc.state=='DEFEATED' and enc.settlementReceipt and enc.contributionLedger.P01==nil)
            assert(enc.sharedDropItems~=nil,'dimensional skill drop roll was deferred past the kill receipt')
            local drops=0
            for _,id in ipairs({'P02','P03'}) do
                local p=r.parties[id];local shown=false
                for _,item in ipairs(enc.sharedDropItems[id] or {}) do
                    assert(item.kind=='SKILL_STONE')
                    local found=false
                    for _,row in ipairs(p.recoveredItems.rows or {}) do
                        if row.templateId==item.templateId and row.quantity==item.quantity then found=true end
                    end
                    assert(found,'earned drop absent from the bag at settlement')
                    for _,row in ipairs(enc.settlementReceipt.rewardRows[id] or {}) do
                        if row.templateId==item.templateId then shown=true end
                    end
                    drops=drops+item.quantity
                end
                if #(enc.sharedDropItems[id] or {})>0 then assert(shown,'victory receipt omitted earned stone') end
            end
            assert(drops>0,'fixture must exercise an actual authored skill drop')
            local c=_PlayerRunStateComponent
            local saved=c:EncodeData(data,'MANUAL_COMMAND');c:RestorePayload(saved)
            data=c:GetData();r=data.run.manual
            local function rewards()
                local out={receipt=r.environment.bossEncounters['boss:DIMENSIONAL:5210'].settlementReceipt}
                for _,id in ipairs(r.partyOrder) do
                    local p=r.parties[id]
                    out[id]={items=p.recoveredItems,resources=p.recoveredResources,claims=p.sharedBossDropClaimed,
                        dimensional=p.dimensionalBossReward,contribution=p.bossContributionBp}
                end
                return _HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(out))
            end
            local before=rewards()
            assert(_SharedBossEncounterDomainLogic:FinalizeDefeat(r,'boss:DIMENSIONAL:5210','retry').code=='ALREADY_SETTLED')
            for _,id in ipairs({'P02','P03'}) do
                assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(r,r.parties[id]).ok)
                assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(r,r.parties[id]).ok)
            end
            assertJsonSame(rewards(),before)
        """)

    def test_dimensional_reward_retry_restores_unclaimed_drop_then_commits_once_after_reload(self):
        self.h.lua.execute("""
            local data,enc=finishDimensionalFixture(true)
            assert(enc.state=='ENGAGED' and enc.hp==0 and enc.settlementPending)
            assert(enc.settlementReceipt==nil and enc.sharedDropItems==nil)
            for _,id in ipairs({'P02','P03'}) do
                local p=data.run.manual.parties[id]
                assert(#(p.recoveredItems.rows or {})==0 and p.sharedBossDropClaimed==nil)
            end
            local c=_PlayerRunStateComponent
            c:RestorePayload(c:EncodeData(data,'MANUAL_COMMAND'))
            local r=c:GetData().run.manual
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,50).ok)
            enc=_SharedBossEncounterDomainLogic:GetEncounter(r,'boss:DIMENSIONAL:5210')
            assert(enc.state=='DEFEATED' and enc.settlementReceipt and enc.settlementPending==nil)
            assert(enc.sharedDropItems~=nil,'retry committed a receipt without materializing the drop')
            local before=_HttpService:JSONEncode(r)
            assert(_SharedBossEncounterDomainLogic:FinalizeDefeat(r,enc.bossInstanceId,'retry').code=='ALREADY_SETTLED')
            assert(_HttpService:JSONEncode(r)==before)
        """)
        self.assertEqual(len(self.h.errors), 2)
        self.assertTrue(self.h.errors[0].startswith("DE-BOSS SETTLEMENT_COMMIT_FAILED"))
        self.assertTrue(self.h.errors[1].startswith("DE-BOSS SETTLEMENT_ROLLBACK"))
        self.h.errors.clear()  # Only the two deliberately injected failure logs above are expected.

    def test_authored_bosses_complete_for_player_first_player_late_and_npcs_only(self):
        self.h.lua.execute("""
            _DungeonCatalogLogic:LoadAndValidate()
            for _,kind in ipairs({'MAIN','HIDDEN','DIMENSIONAL'}) do
                for _,mode in ipairs({'PLAYER_FIRST','PLAYER_LATE','NPC_ONLY'}) do
                    local data=makeBossData(5230);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
                    if kind~='MAIN' then
                        local pool=kind=='HIDDEN' and _DungeonContentRepositoryLogic:GetDungeonHiddenBossPool(r.dungeonId)
                            or _DungeonContentRepositoryLogic:GetDungeonDimensionalBossPool(r.dungeonId)
                        assert(#pool>0)
                        r.environment[kind=='HIDDEN' and 'hiddenBoss' or 'dimensionalBoss']={active=true,defeated=false,
                            nodeId='F05',hp=10000,maxHp=10000,monsterId=pool[1].monsterId,encounterState='ROAM'}
                    end
                    local first=mode=='PLAYER_FIRST' and 'P01' or 'P02'
                    assert(d:TryJoinFromLegacy(r,r.parties[first],kind,{confirmPreparation=true,requestId='first'}).joined)
                    local enc=d:GetEncounter(r,d:InstanceId(r,kind))
                    assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,500).ok)
                    local tick=enc.runtime.currentTick;local hp=enc.hp
                    local rng=_HttpService:JSONEncode(enc.runtime.rng);local old={}
                    for _,unit in ipairs(enc.runtime.units) do old[unit.id]=unit.hp end
                    for _,id in ipairs(mode=='NPC_ONLY' and {'P03'} or (first=='P01' and {'P02','P03'} or {'P03','P01'})) do
                        assert(d:TryJoinFromLegacy(r,r.parties[id],kind,{confirmPreparation=true,requestId='late:'..id}).joined)
                    end
                    assert(enc.runtime.currentTick==tick and enc.hp==hp and _HttpService:JSONEncode(enc.runtime.rng)==rng)
                    for _,unit in ipairs(enc.runtime.units) do if old[unit.id]~=nil then assert(unit.hp==old[unit.id]) end end
                    for step=1,2400 do
                        assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,50).ok)
                        if enc.state~='ENGAGED' then break end
                    end
                    assert(enc.state=='DEFEATED' and enc.settlementReceipt,kind..':'..mode..' did not settle')
                    assert(d:CountActive(enc)==0)
                    for _,id in ipairs(r.partyOrder) do assert(not r.parties[id].bossEngaged) end
                    if mode=='NPC_ONLY' then assert(enc.contributionLedger.P01==nil) end
                    local before=_HttpService:JSONEncode(r)
                    assert(d:FinalizeDefeat(r,enc.bossInstanceId,'repeated').code=='ALREADY_SETTLED')
                    assert(_HttpService:JSONEncode(r)==before)
                end
            end
        """)

    def test_active_preparation_and_unfinished_transitions_survive_roaming_recovery(self):
        self.h.lua.execute("""
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                for _,pendingFlag in ipairs({'NONE','settlementPending','roundEndPending','participantDetachPending'}) do
                    local data,actor=roamingBossData(kind,5220)
                    local r=data.run.manual;local p=r.parties.P01;p.nodeId=actor.nodeId
                    local d=_SharedBossEncounterDomainLogic
                    assert(d:TryJoinFromLegacy(r,p,kind,{}).code=='BOSS_PREPARATION_REQUIRED')
                    r.preparedCombat={sharedBoss=p.pendingSharedBoss,applied={stopReason='REPLAY'}}
                    local enc=d:GetEncounter(r,d:InstanceId(r,kind))
                    local before=_HttpService:JSONEncode(data)
                    assert(not _PlayerRunStateSupportLogic:SupportRecoverFinishedBossPreparation(data))
                    assert(_HttpService:JSONEncode(data)==before)
                    actor.nodeId='F01'
                    if pendingFlag~='NONE' then
                        enc[pendingFlag]=pendingFlag=='roundEndPending' and 'TIME_LIMIT' or true
                        before=_HttpService:JSONEncode(data)
                        assert(not _PlayerRunStateSupportLogic:SupportRecoverFinishedBossPreparation(data))
                        assert(_HttpService:JSONEncode(data)==before)
                        enc[pendingFlag]=nil
                    end
                    assert(_PlayerRunStateSupportLogic:SupportRecoverFinishedBossPreparation(data))
                    assert(not _PlayerRunStateSupportLogic:SupportRecoverFinishedBossPreparation(data))
                end
            end
        """)

    def test_legacy_roaming_collision_still_yields_before_other_squads(self):
        self.h.lua.execute("""
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                local data,actor=roamingBossData(kind,5221)
                local r=data.run.manual;r.rules.bossCombatMode=nil
                assert(roamingDriver(kind):ApplyMoveAndResolveCollision(r,actor,'F04','F05')=='REPLAY')
                assert(r.parties.P01.pendingNodeBattle and r.parties.P01.pendingSharedBoss==nil)
                assert(r.parties.P02.pendingNodeBattle==nil and r.parties.P03.pendingNodeBattle==nil)
                assert(not r.parties.P02.bossEngaged and not r.parties.P03.bossEngaged)
                assert(r.environment.bossEncounters==nil)
            end
        """)


class SharedBossActorPoolTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        self.h.load("PlacementCombatPresenterLogic")
        self.h.lua.execute("""
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            PreserveSpriteType={AspectOnly=1};MapleAvatarBodyActionState={Stand=1}
            _PartyStatusHudSinkLogic={BindReplayUnit=function() end,RegisterLiveAnalysisMember=function() end}
            _PlacementCombatManaLogic={MaxMp=100}
            _PlacementCombatEffectsPresenterLogic={ResetSkillEffect=function() end,ReleaseMotion=function() end,
                ReleasePassiveEffects=function() end}
            _CombatVisualPresetLogic={Register=function() end,Unregister=function() end}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function() end}
            _CombatInspectionPresenterLogic={Spawn=function() end}
            _PlacementBossDeathPresenterLogic={Finish=function() end}
            _EntityService={Destroy=function(self,e) e.destroyed=true end}
            _SharedBossCombatPolicyLogic={PresentationAnchor=function() return {x=.5,y=.5} end}
            local p=_PlacementCombatPresenterLogic
            p._T={sharedBossActorSlots={}};p.Units={};p.Moves={};p.Nudges={};p.PartyCount=0;p.MonsterCount=0
            local nodes={}
            local function entity(path)
                if not nodes[path] then nodes[path]={Id=path,Path=path,Enable=false,
                    UITransformComponent={},AvatarGUIRendererComponent={},GetChildByName=function() return nil end} end
                return nodes[path]
            end
            p.GetContext=function() return {GetPlacementAvatar=function(i) return entity('local'..i) end} end
            p.Find=function(self,path)
                local suffix=tonumber(string.match(path,'(%d+)$'))
                if not suffix or suffix>9 then return nil end
                return entity(path)
            end
            p.Render=function() end
            function poolSpawn(party,participation,member,localParty,slot)
                local id=party..':'..participation..':'..member
                p:Spawn('default',{type='SPAWN',unitId=id,partyId=party,participationId=party..':'..participation,
                    isLocalParty=localParty,slotId=slot,team='PARTY',memberIndex=member,cell=member,maxHp=100,currentHp=100})
                return p.Units[id],id
            end
            function seedPool()
                for i=1,3 do poolSpawn('P01',1,i,true,3);poolSpawn('P02',1,i,false,1);poolSpawn('P03',1,i,false,2) end
            end
        """)

    def tearDown(self):
        self.h.verify()

    def test_repeated_same_and_new_party_entries_keep_other_squad_and_local_handles(self):
        self.h.lua.execute("""
            seedPool()
            local p=_PlacementCombatPresenterLogic
            local current={}
            for i=1,3 do current[i]='P02:1:'..i end
            for generation=2,12 do
                for i=1,3 do
                    local old=p.Units[current[i]];old.dead=true;old.hp=0
                    p:FinishDeath(current[i],old)
                end
                local party=generation%2==0 and 'P02' or 'P04'
                for i=1,3 do
                    local record,id=poolSpawn(party,generation,i,false,1)
                    assert(record and record.sharedBossActorSlot<=6 and record.hpText)
                    assert(record.entity~=p.Units['P03:1:'..i].entity)
                    assert(record.hpText~=p.Units['P03:1:'..i].hpText)
                    for j=1,3 do assert(record.entity~=p.Units['P01:1:'..j].entity) end
                    local prior=p.Units[current[i]]
                    assert(prior.entity==nil and prior.hpText==nil)
                    p:FinishDeath(current[i],prior)
                    assert(record.entity.Enable,'late old death hid the new occupant')
                    current[i]=id
                    local count=p.PartyCount
                    assert(poolSpawn(party,generation,i,false,1)==record and p.PartyCount==count)
                end
            end
            local entities,bars={},{}
            for id,record in pairs(p.Units) do
                if not record.dead then
                    assert(not entities[record.entity] and not bars[record.hpText])
                    entities[record.entity]=true;bars[record.hpText]=true
                end
            end
            assert(p.PartyCount==3)
        """)

    def test_replacement_before_death_fade_finishes_only_reclaims_dead_actors(self):
        self.h.lua.execute("""
            seedPool()
            local p=_PlacementCombatPresenterLogic
            for i=1,3 do p.Units['P02:1:'..i].dead=true end
            for i=1,3 do
                local actor=poolSpawn('P04',1,i,false,1)
                assert(actor and actor.entity~=p.Units['P03:1:'..i].entity)
                assert(p.Units['P02:1:'..i].visualGone and p.Units['P02:1:'..i].entity==nil)
            end
            assert(poolSpawn('P05',1,1,false,1)==nil,'seventh living remote actor stole a live slot')
        """)


if __name__ == "__main__":
    unittest.main()
