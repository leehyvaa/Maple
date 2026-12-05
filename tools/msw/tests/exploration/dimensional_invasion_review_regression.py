"""Execute production mLua reward/exchange boundaries; Maker verification is separate."""
import sys
import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".builder-work" / "ui-review-deps"))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class InvasionReviewTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua

    def test_actual_rpc_catalog_accepts_every_authored_owner(self):
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv').open(encoding='utf-8-sig') as source:
            rows = list(csv.DictReader(source))
        self.lua.globals().rateRows = self.lua.table_from(rows, recursive=True)
        self.lua.execute("""
            _DataService={GetTable=function() return {
                GetRowCount=function() return #rateRows end,
                GetCell=function(self, row, key) return rateRows[row][key] end} end}
            _DataSetManifestCatalogLogic={GetDeclaredMinimum=function() return #rateRows end}
            _MasterDataValueLogic.IsInteger=function(self, value)
                return type(value)=='number' and value==math.floor(value) end
            local loaded=_PersistenceRuntimePolicyCatalogLogic:LoadRequestRateLimitSpecs()
            assert(loaded~=nil and #loaded.order==#rateRows, 'runtime policy rejected RPC owners')
            assert(loaded.byFunction.RequestExchangeDimensionFragments.logicName=='GameRequestBridgeCharacterLogic')
            assert(loaded.byFunction.RequestStartupSmokeAfterLoad.logicName=='GameRequestBridgeSessionLogic')
        """)

    def test_current_summary_accepts_invasion_resources_and_rejects_unknowns(self):
        self.h.load_class("ManualProgressionCargoSupportLogic", {"ValidateSummaryV4Contract"})
        self.lua.execute("""
            local summary = {schemaVersion=4, sourceKind='MONSTER', sourceActionId='battle-1',
                runId='run-1', version=1, rows={}}
            for _, id in ipairs({'low_ore', 'dimension_crystal_fragment', 'dimension_crystal'}) do
                table.insert(summary.rows, {kind='RESOURCE_ITEM', resourceId=id, quantity=1})
            end
            assert(_ManualProgressionCargoSupportLogic:ValidateSummaryV4Contract(summary).ok,
                'current summary rejects earned invasion resources')
            table.insert(summary.rows, {kind='RESOURCE_ITEM', resourceId='unregistered_currency', quantity=1})
            assert(not _ManualProgressionCargoSupportLogic:ValidateSummaryV4Contract(summary).ok)
            table.remove(summary.rows)
            summary.sourceKind='RIVAL'; summary.outcome='LOSS'
            for _, row in ipairs(summary.rows) do row.quantity=-row.quantity end
            assert(_ManualProgressionCargoSupportLogic:ValidateSummaryV4Contract(summary).ok)
        """)

    def test_invasion_kills_do_not_mint_normal_equipment_rolls(self):
        self.h.load_class("ManualExplorationNodeDomainLogic", {"ResolveNodeBattle"})
        self.lua.execute("""
            _ExplorationRuleCatalogLogic={GetInteger=function(self, key) return 10000 end}
            Environment={IsPublishedPlay=function() return true end}
            _ManualExplorationNodeFunctionLedgerSupportLogic={
                SupportReleaseGlobalNodeFunction=function() end, SupportStartGlobalCooldown=function() end}
            _ManualExplorationPartyDomainLogic={RecordPartyTrace=function() end, FreezeActionGauge=function() end}
            _ManualRewardSummaryDomainLogic={BuildBattleResourceBundle=function() return {resources={}} end,
                RollBattleManaDrop=function() return true end,
                AddRecoveredResources=function() end}
            local run={turn=1, nodeStates={}}
            local party={partyId='P', rewardEligibleMonsterKills=2, repeatMonsterKills=1}
            for _, rewardBp in ipairs({10000, 5000}) do
                party.pendingNodeBattle={nodeId='A', encounterKind='MONSTER', eroded=true, repeatRewardBp=rewardBp}
                party.lastBattleMonsterDefeated=3
                assert(_ManualExplorationNodeDomainLogic:ResolveNodeBattle(run, party, true).ok)
                assert(party.rewardEligibleMonsterKills==2 and party.repeatMonsterKills==1,
                    'invasion kills leaked into ordinary drop counters')
            end
            party.pendingNodeBattle={nodeId='A', encounterKind='MONSTER', repeatRewardBp=10000}
            party.lastBattleMonsterDefeated=3
            assert(_ManualExplorationNodeDomainLogic:ResolveNodeBattle(run, party, true).ok)
            assert(party.rewardEligibleMonsterKills==5 and #party.monsterRewardLedger==1)
        """)

    def setup_experience(self):
        self.h.load_class("SettlementLogic", {"ComputeCargoExperience"})
        self.lua.execute("""
            _ResourceEconomyCatalogLogic={
                GetSettlementJson=function() return {} end,
                GetSettlementGrade=function() return {bossExpDimensional=800, bossExpStandard=100} end,
                GetSettlementNumber=function() return 10000 end,
                ResolveSettlementContributionRateBp=function(self, key, contribution) return contribution end}
        """)

    def test_dimensional_boss_xp_belongs_to_killer_without_changing_normal_share(self):
        self.setup_experience()
        self.lua.execute("""
            local party={partyId='P', bossContributionBp=0}
            local run={manual={environment={dimensionalBossDefeated=true,
                dimensionalBoss={defeatedByPartyId='P'}}}}
            assert(_SettlementLogic:ComputeCargoExperience(run, {}, party)==800,
                'killer lost dimensional boss XP')
            assert(party.bossContributionBp==0)
        """)

    def test_rival_dimensional_kill_cannot_upgrade_player_boss_xp(self):
        self.setup_experience()
        self.lua.execute("""
            local party={partyId='P', bossContributionBp=10000}
            local environment={dimensionalBossDefeated=true, dimensionalBoss={defeatedByPartyId='R'}}
            local run={autoSimulation={run={environment=environment}}}
            assert(_SettlementLogic:ComputeCargoExperience(run, {}, party)==0,
                'rival kill granted player dimensional XP')
            environment.bossDefeated=true
            assert(_SettlementLogic:ComputeCargoExperience(run, {}, party)==100,
                'rival kill upgraded player standard boss XP')
        """)

    def test_warehouse_exchange_does_not_require_a_character(self):
        self.h.load_class("ExpeditionMaintenanceActionControllerLogic", {"UseSelectedGrowthSlot"})
        self.lua.execute("""
            local calls=0
            _PresentationCopyCatalogLogic={Text=function(self, key) return key end}
            _UtilLogic={NewGuid=function() return 'fixture-action' end}
            _GameRequestBridgeCharacterLogic={RequestExchangeDimensionFragments=function() calls=calls+1 end}
            local controller=_ExpeditionMaintenanceActionControllerLogic
            local result=controller:UseSelectedGrowthSlot({}, {}, nil, '', '',
                {kind='DIMENSION_FRAGMENT', usable=true}, {})
            assert(result.handled and calls==1, 'account exchange blocked by character selection')
            assert(not controller:UseSelectedGrowthSlot({}, {}, nil, '', '',
                {kind='SKILL_STONE', usable=true}, {}).handled)
            assert(not controller:UseSelectedGrowthSlot({}, {}, nil, '', '',
                {kind='DIMENSION_FRAGMENT', usable=false}, {}).handled)
            assert(calls==1)
        """)

    def test_exchange_retry_returns_current_version_without_second_spend(self):
        self.h.load_class("PlayerResourceSupportLogic", {"SupportExchangeDimensionFragments"})
        self.lua.execute("""
            _ExplorationRuleCatalogLogic={GetInteger=function() return 100 end}
            _CoreSchemaLogic={IsFiniteInteger=function(self, value, lo, hi)
                return value==math.floor(value) and value>=lo and value<=hi end}
            local support=_PlayerResourceSupportLogic
            support.SupportIndexAppliedOperation=function(self, data, key) data.appliedOps[key]=true end
            support.SupportEncodePayload=function() return 'encoded' end
            local data={dataVersion=7, wallet={dimension_crystal_fragment=200, dimension_crystal=3}, appliedOps={}}
            assert(support:SupportExchangeDimensionFragments(data, 'once').ok)
            local retry=support:SupportExchangeDimensionFragments(data, 'once')
            assert(retry.ok and not retry.mutated and retry.version==8,
                'retry returned no current resource version')
            assert(data.wallet.dimension_crystal_fragment==100 and data.wallet.dimension_crystal==4)
        """)

    def test_exchange_save_failure_rolls_back_both_balances_and_receipt(self):
        self.h.load_class("ResourceExchangeApplicationLogic", {"ExchangeDimensionFragments"})
        self.h.load_class("PersistenceUnitOfWorkLogic", {"Begin", "ChangedEntries", "Commit", "Rollback"})
        self.lua.execute("""
            isvalid=function(value) return value~=nil end
            local resource={PayloadJson='100-shards:0-crystals:no-receipt'}
            resource.RestorePayload=function(self, payload) self.PayloadJson=payload end
            resource.ExchangeDimensionFragments=function(self)
                self.PayloadJson='0-shards:1-crystal:receipt'
                return {ok=true, mutated=true, version=2, code='OK'} end
            local manager={LoadComplete=true, LoadSucceeded=true, MarkDomainsDirty=function() end,
                SaveDomainsAtomicAndWait=function() return false end,
                BuildClientSnapshotJson=function() error('must not publish failed exchange') end}
            local owner={GetComponent=function(self, key)
                if key=='script.PlayerDBManagerComponent' then return manager end
                if key=='script.PlayerResourceComponent' then return resource end
                if key=='script.PlayerSaveCoordinatorComponent' then return {WriteInProgress=false, _T={}} end end}
            _PersistenceDomainRegistryLogic={ResourcesKey='Resources', GetDescriptor=function()
                return {componentType='script.PlayerResourceComponent'} end}
            local result=_ResourceExchangeApplicationLogic:ExchangeDimensionFragments(owner, 'once')
            assert(not result.ok and result.code=='SAVE_FAILED' and result.payloadJson=='')
            assert(resource.PayloadJson=='100-shards:0-crystals:no-receipt')
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
