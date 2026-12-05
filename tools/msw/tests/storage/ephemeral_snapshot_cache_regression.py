"""Actual server snapshot cache, JSON builder and RAM run summary regression.

Native JSON/entity access, unrelated roster/catalog projections and static content
are host ports. This does not exercise Maker, RPC delivery, saving or reconnects.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class EphemeralSnapshotCacheTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlayerRunStateClientProjectionSupportLogic', {'CopyClientSafe'})
        self.h.load_class('PlayerRunStateComponent', {
            'GetData', 'IsEphemeralHeader', 'BuildClientSummaryData',
            'CreateEphemeralRuntimeWorkingCopy', 'ReplaceEphemeralRuntimeData'})
        self.h.load_class('PlayerClientSnapshotProjectorLogic', {
            'BuildClientProjectionSignature', 'BuildJson'})
        self.h.load_class('PlayerDBManagerComponent', {
            'BuildClientSnapshotJson', 'BuildBootstrapClientSnapshotJson'})
        self.h.lua.execute(r'''
            rs = _PlayerRunStateComponent
            projector = _PlayerClientSnapshotProjectorLogic
            manager = _PlayerDBManagerComponent
            _ExplorationEquipmentReservationDomainLogic = {Attach=function() end}
            characterData = {dataVersion=1, characters={}}
            squadData = {dataVersion=2, squads={}, activeSquadId='squad-1'}
            resourceData = {dataVersion=3, gold=10, wallet={}, energy={}}
            inventoryData = {dataVersion=4, items={}, equippedByCharacter={}}
            pendingData = {dataVersion=5, jobs={}, lifecycle={}}
            coreData = {dataVersion=6}
            components = {
                ['script.CharacterDataComponent']={GetData=function() return characterData end},
                ['script.SquadDataComponent']={GetData=function() return squadData end},
                ['script.PlayerRunStateComponent']=rs,
                ['script.PlayerResourceComponent']={GetData=function() return resourceData end,
                    CreateWorkingCopy=function() return _MasterDataValueLogic:CopyValue(resourceData) end},
                ['script.PlayerInventoryComponent']={GetData=function() return inventoryData end},
                ['script.PendingJobComponent']={GetData=function() return pendingData end},
                ['script.PlayerCoreDataComponent']={GetData=function() return coreData end}
            }
            owner={Id='fixture-owner', GetComponent=function(_, name) return components[name] end}
            rs.Entity=owner
            manager.Entity=owner
            header={schemaVersion=1, dataVersion=7, version=4, state='ACTIVE_WAITING_INPUT',
                run={schemaVersion=1, runId='run-1', version=4, state='ACTIVE_WAITING_INPUT',
                    storageModel='EPHEMERAL_RUN_V1', currentMode='MANUAL'}}
            rs.PayloadJson=_HttpService:JSONEncode(header)
            initialHeaderJson=rs.PayloadJson
            full=_MasterDataValueLogic:CopyValue(header)
            full.run.currentNodeId='node-1'
            full.run.manual={elapsedTicks=1, turn=1, playerPartyId='party-1',
                parties={['party-1']={supply=10}}, currentNodeType='START'}
            full.run.combat={status='RUNNING', winner='PENDING', endTick=0}
            rs._T.ephemeralRuns={['run-1']={mode='MANUAL', originMode='MANUAL', data=full}}

            -- Availability (ae92273ef) enumerates registry keys; this fixture owns exactly the core domains.
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()
                return {'PlayerCore','Resources','Characters','Inventory','Squads','ActiveRun','PendingJobs'}
            end
            -- Unrelated read models/catalogs have explicit ports; never replace cache or run summary.
            _PlayerResourceSupportLogic.SupportRefreshEnergy=function() end
            _FacilityScoutPolicyLogic={BuildClientScoutRuleSnapshot=function() return {} end}
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function() return 8000 end}
            -- Instructor capacity (ed663d9be) is an unrelated catalog read in the full projection.
            _CharacterLifecycleCatalogLogic={GetInstructorCapacity=function() return 1 end}
            projector.ProjectInventory=function() return {} end
            projector.SupportProjectCharacterRoster=function() return {} end
            projector.BuildExpeditionHeader=function() return {} end
            projector.BuildEnergyPurchaseRule=function() return {} end
            projector.ProjectPendingJobs=function() return {} end
            projector.ProjectClinicQuotes=function(_, lifecycle) return lifecycle end
            projector.SupportAttachStaticClientContent=function(_, result)
                result.fixtureStaticContent=true
                return true
            end
            builds=0
            local authoredBuildJson=projector.BuildJson
            projector.BuildJson=function(self, entity, includeStatic)
                builds=builds+1
                return authoredBuildJson(self, entity, includeStatic)
            end
            function readPair()
                local normal=_HttpService:JSONDecode(manager:BuildClientSnapshotJson())
                local bootstrap=_HttpService:JSONDecode(manager:BuildBootstrapClientSnapshotJson())
                assert(normal.fixtureStaticContent==nil)
                assert(bootstrap.fixtureStaticContent==true)
                return normal.activeRun, bootstrap.activeRun
            end
        ''')

    def test_warm_full_and_bootstrap_follow_ram_command_changes(self):
        self.h.lua.execute(r'''
            local normal, bootstrap=readPair()
            assert(normal.run.currentNodeId=='node-1' and bootstrap.run.manual.supply==10)
            local changed=rs:CreateEphemeralRuntimeWorkingCopy('run-1')
            changed.version=5; changed.run.version=5
            changed.run.currentNodeId='node-2'
            changed.run.manual.parties['party-1'].supply=7
            changed.run.manual.elapsedTicks=30
            changed.run.pendingBattle={battleId='battle-2'}
            assert(rs:ReplaceEphemeralRuntimeData('run-1', changed))
            normal, bootstrap=readPair()
            for _, summary in ipairs({normal, bootstrap}) do
                assert(summary.version==5 and summary.run.version==5)
                assert(summary.run.currentNodeId=='node-2' and summary.run.manual.supply==7)
                assert(summary.run.manual.elapsedTicks==30 and summary.run.pendingBattleId=='battle-2')
            end
            assert(rs.PayloadJson==initialHeaderJson and rs:GetData().dataVersion==7)
            assert(builds==4)
        ''')

    def test_clock_progress_without_a_version_change_rebuilds_both(self):
        self.h.lua.execute(r'''
            readPair()
            local changed=rs:CreateEphemeralRuntimeWorkingCopy('run-1')
            changed.run.manual.elapsedTicks=99
            changed.run.manual.turn=8
            changed.run.combat.status='FINISHED'
            changed.run.combat.winner='PLAYER'
            changed.run.combat.endTick=99
            assert(rs:ReplaceEphemeralRuntimeData('run-1', changed))
            local normal, bootstrap=readPair()
            for _, summary in ipairs({normal, bootstrap}) do
                assert(summary.version==4 and summary.run.version==4)
                assert(summary.run.manual.elapsedTicks==99 and summary.run.manual.turn==8)
                assert(summary.run.combat.status=='FINISHED' and summary.run.combat.endTick==99)
                assert(summary.run.combat.winner=='PLAYER')
            end
            assert(rs.PayloadJson==initialHeaderJson and builds==4)
        ''')

    def test_removed_ram_record_cannot_reuse_a_live_summary(self):
        self.h.lua.execute(r'''
            readPair()
            rs._T.ephemeralRuns={}
            local normal, bootstrap=readPair()
            for _, summary in ipairs({normal, bootstrap}) do
                assert(summary.run.currentNodeId=='' and summary.run.manual==nil)
                assert(summary.run.combat.status=='PENDING' and summary.run.pendingBattleId=='')
            end
            assert(next(rs._T.ephemeralRuns)==nil and rs.PayloadJson==initialHeaderJson and builds==4)
        ''')

    def test_persistent_cache_hits_and_aggregate_invalidation_are_preserved(self):
        self.h.lua.execute(r'''
            header.run.storageModel=nil
            rs.PayloadJson=_HttpService:JSONEncode(header)
            assert(projector:BuildClientProjectionSignature(owner)=='1:2:7:3:4:5:6')
            local firstNormal=manager:BuildClientSnapshotJson()
            local firstBootstrap=manager:BuildBootstrapClientSnapshotJson()
            assert(manager:BuildClientSnapshotJson()==firstNormal)
            assert(manager:BuildBootstrapClientSnapshotJson()==firstBootstrap and builds==2)
            characterData.dataVersion=2
            readPair()
            assert(builds==4)
            assert(manager.ClientProjectionCacheSignature=='2:2:7:3:4:5:6')
            assert(manager.BootstrapProjectionCacheSignature==manager.ClientProjectionCacheSignature)
        ''')

    def test_entering_ephemeral_bypasses_an_already_warm_persistent_cache(self):
        self.h.lua.execute(r'''
            header.run.storageModel=nil
            rs.PayloadJson=_HttpService:JSONEncode(header)
            readPair()
            rs.PayloadJson=initialHeaderJson
            assert(projector:BuildClientProjectionSignature(owner)=='')
            local normal, bootstrap=readPair()
            assert(normal.run.currentNodeId=='node-1' and bootstrap.run.manual.supply==10)
            assert(manager.ClientProjectionCacheSignature=='' and manager.BootstrapProjectionCacheSignature=='')
            assert(builds==4)
        ''')

    def test_missing_domain_cannot_return_old_cached_json(self):
        self.h.lua.execute(r'''
            header.run.storageModel=nil
            rs.PayloadJson=_HttpService:JSONEncode(header)
            readPair()
            components['script.PlayerRunStateComponent']=nil
            assert(manager:BuildClientSnapshotJson()=='')
            assert(manager:BuildBootstrapClientSnapshotJson()=='' and builds==4)
        ''')


if __name__ == '__main__':
    unittest.main()
