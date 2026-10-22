"""Connect authored mana acquisition, cargo conversion, grant, history and UoW retry.

Executes Record/RollForDefeatedMonster, mining bundle/add, deterministic reward
roll, BuildRewardCargo/EnsureSettlement/ApplyCurrentStage, resource receipt
writers, SupportUpdateHistory and PersistenceUnitOfWork Begin/Commit/Rollback.
Only GRANT_RESOURCES is advanced: inventory, XP, injury and complete claim/RPC
orchestration are outside this fixture. No replacement of ResumeAll is installed.

Catalog access uses current CSV values; dungeon metadata, personality and
non-invasion decisions are explicit ports. Battle resolution is an input, and
RecordMonsterBattle (XP acquisition) is an unrelated port; XP receipt projection
still uses the authored method. JSON-backed component handles and synchronous
save rejection/success are ports. They model an atomic rejection, not an unknown
commit outcome, native DataStorage, reconnect, RAM publication or Maker.
This fixture is authored for the existing Lua 5.4 host harness; execution status
is NOT_RUN until a compatible Python/lupa environment actually runs it.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import ROOT, create_harness

CATALOGS = ROOT / "RootDesk/MyDesk/Data/Catalogs"


def rows(filename):
    with (CATALOGS / filename).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def typed(row):
    return {key: int(value) if value.lstrip("-").isdigit() else value
            for key, value in row.items()}


class ManaSettlementPipelineRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        # Lua hash iteration does not promise JSON object key order; compare stored values structurally.
        self.lua.globals().sameJsonValue = lambda first, second: json.loads(first) == json.loads(second)
        rules = rows("SettlementRuleData.csv")
        numbers = {row["ruleId"]: int(row["numberValue"])
                   for row in rules if row["numberValue"]}
        structures = {row["ruleId"]: json.loads(row["jsonValue"])
                      for row in rules if row["jsonValue"]}
        rates = structures["MANA_STONE_EXCHANGE_RATES"]
        self.assertEqual([rates[key] for key in
                          ("low_mana_stone", "mid_mana_stone", "high_mana_stone")],
                         [100, 1000, 10000])
        grades = rows("SettlementProgressionGradeData.csv")
        aliases = {row["grade"]: row["grade"] for row in grades}
        for row in grades:
            aliases.update({alias: row["grade"] for alias in row["aliasesCsv"].split(",") if alias})
        grade = typed(next(row for row in grades if row["grade"] == "LOW"))
        monster = typed(next(row for row in rows("MonsterFullData.csv")
                             if row["sourceGradeOrder"] == "4"))
        lifecycle = typed(next(row for row in rows("CharacterLifecycleRuleData.csv")
                               if row["ruleSetId"] == "DEFAULT"))
        values = {
            "fixtureNumbers": numbers, "fixtureStructures": structures,
            "fixtureAliases": aliases, "fixtureGrade": grade,
            "fixtureMonster": monster, "fixtureLifecycle": lifecycle,
            "fixturePersistence": {row["policyKey"]: int(row["numberValue"])
                                   for row in rows("PersistenceRuntimePolicyData.csv")
                                   if row["valueType"] == "INTEGER" and row["enabled"] == "true"},
            "fixtureRewards": {row["outcome"]: typed(row)
                               for row in rows("SettlementRewardData.csv")},
            "fixtureStores": {row["itemId"]: row["store"]
                              for row in rows("ResourceLedgerData.csv") if row["enabled"] == "true"},
        }
        for name, value in values.items():
            self.lua.globals()[name] = self.lua.table_from(value, recursive=True)
        for name, methods in (
            ("AsyncSnapshotLogic", {"CopyValue"}),
            ("DeterministicRandomLogic", {"Djb2HashFromSeedV1"}),
            ("SettlementRewardPolicyLogic", {"BuildRecoveredWallet", "StableRewardRoll", "GetExplorationParty",
                                            "BuildBossMaterialPityContext", "AddFact", "FinishStage"}),
            ("ResourceEconomyCatalogLogic", {"ResolveSettlementContributionRateBp"}),
            ("ManualProgressionCargoSupportLogic", {"GetOrderedResourceIds", "BuildSettlementItems"}),
            ("ManualRewardSummaryDomainLogic", {"CreateRecoveredResources", "AddRecoveredResources",
                                               "BuildMiningResourceBundleWithDungeon"}),
            ("ManaStoneGradeUpDropPolicyLogic", {"RollForDefeatedMonster"}),
            ("ExplorationDefeatedMonsterRewardDomainLogic", {"Record"}),
            ("DungeonExperienceLogic", {"BuildSettlementReceipt"}),
            ("ManaStoneSettlementPolicyLogic", {"BuildConversionReceipt", "RemoveConvertedManaStones"}),
            ("SettlementRewardSupportLogic", {"SupportApplyCurrentStage", "SupportUpdateHistory",
                                              "SupportBuildProgressionDropItems"}),
            ("SettlementLogic", {"EnsureSettlement", "ApplyCurrentStage"}),
        ):
            self.h.load_class(name, methods)
        self.lua.execute("""
            _ResourceEconomyCatalogLogic.GetSettlementNumber=function(_,key)
                assert(fixtureNumbers[key]~=nil,key); return fixtureNumbers[key]
            end
            _ResourceEconomyCatalogLogic.GetSettlementJson=function(_,key)
                assert(fixtureStructures[key]~=nil,key); return copy(fixtureStructures[key])
            end
            _ResourceEconomyCatalogLogic.NormalizeSettlementGrade=function(_,grade)
                return fixtureAliases[string.upper(grade or '')] or 'LOW'
            end
            _ResourceEconomyCatalogLogic.GetSettlementGrade=function(_,grade)
                assert(grade=='LOW' or grade=='LOWER',grade); return copy(fixtureGrade)
            end
            _CharacterProgressionRepositoryLogic={
                GetSettlementReward=function(_,outcome) return copy(fixtureRewards[outcome]) end}
            _DungeonContentRepositoryLogic={
                GetMonsterDefinition=function(_,id)
                    assert(id==fixtureMonster.monsterId,id); return copy(fixtureMonster)
                end}
            _DungeonCatalogLogic={GetDungeon=function(_,id)
                assert(id=='fixture-dungeon',id); return {gradeOrder=4}
            end}
            _DungeonExperienceLogic.RecordMonsterBattle=function() return 0 end
            _PersonalityPolicyLogic={GetDungeonPartyModifiers=function() return {goldBonusBp=0} end}
            _DimensionalInvasionDomainLogic={
                IsInvadingMonster=function() return false end, ApplyFailureLoss=function() end}
            _ResourceLedgerCatalogLogic={AcceptsIntoStore=function(_,store,key)
                return fixtureStores[key]==store
            end}
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return copy(fixtureLifecycle) end}
            _PersistenceRuntimePolicyCatalogLogic.GetInteger=function(_,key)
                assert(fixturePersistence[key]~=nil,key); return fixturePersistence[key]
            end
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            _PersistenceHooksLogic:RegisterSaveCoordinatorStatePort(function()
                return {present=true,writeInProgress=false,bufferExploration=false}
            end)

            function acquire(kind,retainedBp)
                local party={partyId='P',state='FINISHED_PORT',snapshots={},resourceScore=30,
                    retainedRewardBp=retainedBp,
                    recoveredResources=_ManualRewardSummaryDomainLogic:CreateRecoveredResources(),
                    recoveredItems={schemaVersion=1,rows={}},
                    dungeonExperience={schemaVersion=1,total=0,mining=0,monster=0,boss=0,appliedKeys={}}}
                local inner={runId='mana-pipeline',seed=17,dungeonId='fixture-dungeon',
                    dungeonGrade='LOWER',playerPartyId='P',parties={P=party},
                    environment={},turn=7,elapsedTicks=10,
                    carriedItemRuleVersion='manual-carried-items-v1',carriedRewardsMaterializedVersion=1}
                local envelope={runId=inner.runId,seed=17,dungeonId=inner.dungeonId,
                    dungeonGrade='LOWER',rewardMode='STANDARD',winner='PARTY',memberIds={'C1'}}
                if kind=='MANUAL' then envelope.manual=inner
                else envelope.autoSimulation={run=inner} end
                -- Match the two current Record caller shapes; both carry the same roll seed.
                local sourceRun=kind=='MANUAL' and envelope or inner
                local battle={winner='PARTY',defeatedMonsterIds={
                    fixtureMonster.monsterId,fixtureMonster.monsterId,fixtureMonster.monsterId}}
                local pending={battleKey='mana-combat',encounterKind='MONSTER',
                    resolvedEncounterKind='ELITE',eventEliteDropBonusBp=0}
                _ExplorationDefeatedMonsterRewardDomainLogic:Record(party,battle,pending,sourceRun)
                assert(party.recoveredResources.mid_mana_stone>=3,'tier-five guarantee was lost')
                local before=_HttpService:JSONEncode(party)
                _ExplorationDefeatedMonsterRewardDomainLogic:Record(party,battle,pending,sourceRun)
                assert(sameJsonValue(_HttpService:JSONEncode(party),before),'combat source replay duplicated cargo')
                -- Guarantee positive low/high grades through actual authored mining bundles.
                for index,grade in ipairs({1,4,4,4}) do
                    local bundle=_ManualRewardSummaryDomainLogic:BuildMiningResourceBundleWithDungeon(
                        100,100,10000,10000,false,'ORE',0,0,grade,inner,'mine-'..index)
                    _ManualRewardSummaryDomainLogic:AddRecoveredResources(party,bundle.resources)
                end
                assert(party.recoveredResources.low_mana_stone>=3)
                assert(party.recoveredResources.high_mana_stone>=3)
                assert(party.recoveredResources.low_ore+party.recoveredResources.high_ore>0)
                return envelope,copy(party.recoveredResources)
            end

            function document(data)
                local handle={PayloadJson=_HttpService:JSONEncode(data)}
                function handle:GetData() return _HttpService:JSONDecode(self.PayloadJson) end
                function handle:CreateWorkingCopy() return self:GetData() end
                function handle:RestorePayload(raw) self.PayloadJson=raw end
                function handle:ReplaceData(value) self:RestorePayload(_HttpService:JSONEncode(value)) end
                return handle
            end

            function setupAccount(kind,retainedBp)
                local envelope,bag=acquire(kind,retainedBp)
                local settlement=_SettlementLogic:EnsureSettlement(envelope)
                -- Focus on the resource stage, without replacing any reward-engine method.
                settlement.state='GRANT_RESOURCES'
                local domain=kind=='MANUAL' and 'ActiveRun' or 'PendingJobs'
                local account={domain=domain,bag=bag,components={},handles={},saved={},failSave=false,saveCalls=0}
                account.handles[domain]=document({schemaVersion=1,dataVersion=1,run=envelope})
                account.handles.Resources=document({schemaVersion=4,dataVersion=1,gold=7,
                    wallet={schemaVersion=1,low_mana_stone=2,mid_mana_stone=3,high_mana_stone=4,
                        low_ore=11,high_ore=13},appliedOps={schemaVersion=1},
                    appliedOpOrder={'__ORDER_SENTINEL__'}})
                account.handles.RunHistory=document({schemaVersion=1,dataVersion=1,
                    nextSequence=0,entries={schemaVersion=1}})
                for key,handle in pairs(account.handles) do
                    local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor(key)
                    assert(descriptor~=nil,key)
                    account.components[descriptor.componentType]=handle
                    account.saved[key]=handle.PayloadJson
                end
                local manager={LoadComplete=true,LoadSucceeded=true}
                function manager:MarkDomainsDirty(keys) account.dirty=copy(keys) end
                function manager:SaveDomainsAtomicAndWait(keys,reason)
                    assert(reason=='MANA_SETTLEMENT_PIPELINE',reason)
                    local included={}
                    for _,key in ipairs(keys) do included[key]=true end
                    assert(included[domain],'resource cursor must save')
                    for key,handle in pairs(account.handles) do
                        if handle.PayloadJson~=account.saved[key] then
                            assert(included[key],'changed participant omitted: '..key)
                        end
                    end
                    account.saveCalls=account.saveCalls+1
                    if account.failSave then return false end
                    for _,key in ipairs(keys) do account.saved[key]=account.handles[key].PayloadJson end
                    return true
                end
                account.components['script.PlayerDBManagerComponent']=manager
                account.owner={GetComponent=function(_,name) return account.components[name] end}
                return account
            end

            function grant(account)
                local participants={}
                for _,key in ipairs({account.domain,'Resources','RunHistory'}) do
                    table.insert(participants,{domainKey=key,target=account.handles[key]})
                end
                local work=_PersistenceUnitOfWorkLogic:Begin(account.owner,participants)
                assert(work.ok,work.code)
                local data=account.handles[account.domain]:GetData()
                local run=data.run
                local settlement=_SettlementLogic:EnsureSettlement(run)
                local result=_SettlementLogic:ApplyCurrentStage(run,settlement,{
                    resources=account.handles.Resources,history=account.handles.RunHistory})
                if not result.ok then
                    _PersistenceUnitOfWorkLogic:Rollback(work)
                    return result
                end
                assert(settlement.state=='GRANT_EXPERIENCE',settlement.state)
                _SettlementRewardSupportLogic:SupportUpdateHistory(run,settlement,account.handles.RunHistory)
                data.dataVersion=data.dataVersion+1
                account.handles[account.domain]:ReplaceData(data)
                return _PersistenceUnitOfWorkLogic:Commit(work,{reason='MANA_SETTLEMENT_PIPELINE'})
            end

            function verifyPaid(account,retainedBp)
                local cargo=account.handles[account.domain]:GetData().run.settlement.cargo
                local expected=0
                for _,id in ipairs({'low_mana_stone','mid_mana_stone','high_mana_stone'}) do
                    expected=expected+math.floor(account.bag[id]*retainedBp/10000)
                        *fixtureStructures.MANA_STONE_EXCHANGE_RATES[id]
                    assert(cargo.walletRewards[id]==0,'converted stone was paid into wallet')
                end
                assert(expected>0 and cargo.manaSettlement.totalMeso==expected)
                assert(cargo.gold==math.floor(130*retainedBp/10000)+expected)
                local resources=account.handles.Resources:GetData()
                assert(resources.gold==7+cargo.gold)
                assert(resources.wallet.low_mana_stone==2 and resources.wallet.mid_mana_stone==3
                    and resources.wallet.high_mana_stone==4,'existing stones were changed')
                assert(resources.wallet.low_ore==11+math.floor(account.bag.low_ore*retainedBp/10000))
                assert(resources.wallet.high_ore==13+math.floor(account.bag.high_ore*retainedBp/10000))
                local settlement=account.handles[account.domain]:GetData().run.settlement
                assert(resources.appliedOps[settlement.settlementId..':wallet']==true)
                assert(resources.appliedOps[settlement.settlementId..':resources']==true)
                local history=account.handles.RunHistory:GetData()
                local entry=history.entries[settlement.settlementId]
                assert(history.nextSequence==1 and entry.summary.gold==cargo.gold)
                assert(sameJsonValue(_HttpService:JSONEncode(entry.summary.manaSettlement),
                    _HttpService:JSONEncode(cargo.manaSettlement)))
                assert(sameJsonValue(_HttpService:JSONEncode(entry.summary.walletRewards),
                    _HttpService:JSONEncode(cargo.walletRewards)))
                local goldFacts=0
                for _,fact in ipairs(entry.reportFacts) do
                    if fact.messageKey=='report.gold' then
                        goldFacts=goldFacts+1; assert(fact.values.amount==cargo.gold)
                    end
                end
                assert(goldFacts==1,'history does not describe the paid gold')
                return cargo
            end
        """)

    def test_acquisition_conversion_grant_and_history_match_in_both_modes(self):
        self.lua.execute("""
            local manual=setupAccount('MANUAL',10000)
            local auto=setupAccount('AUTO',10000)
            assert(grant(manual).ok and grant(auto).ok)
            local left=verifyPaid(manual,10000)
            local right=verifyPaid(auto,10000)
            assert(sameJsonValue(_HttpService:JSONEncode(left),_HttpService:JSONEncode(right)))
        """)

    def test_partial_retention_converts_each_grade_after_integer_retention(self):
        self.lua.execute("""
            for _,kind in ipairs({'MANUAL','AUTO'}) do
                local account=setupAccount(kind,5000)
                assert(grant(account).ok)
                verifyPaid(account,5000)
            end
        """)

    def test_lost_rows_list_only_the_uncredited_share_and_stay_out_of_history(self):
        # 2026-10-11: optional display-only cargo.lostRows. Built from the same pure projections as the
        # grant; full retention has no field at all, so older cargo and a full escape render the same way.
        self.lua.execute("""
            for _,kind in ipairs({'MANUAL','AUTO'}) do
                local full=setupAccount(kind,10000)
                local fullRun=full.handles[full.domain]:GetData().run
                assert(fullRun.settlement.cargo.lostRows==nil,'full retention must not list losses')
                local account=setupAccount(kind,5000)
                local run=account.handles[account.domain]:GetData().run
                local cargo=run.settlement.cargo
                assert(type(cargo.lostRows)=='table' and #cargo.lostRows>0,'partial retention lost rows missing')
                local listed={}
                for index,row in ipairs(cargo.lostRows) do
                    assert(row.kind=='RESOURCE_ITEM' and row.quantity>0 and listed[row.resourceId]==nil)
                    if index>1 then assert(cargo.lostRows[index-1].resourceId<row.resourceId,'rows not sorted') end
                    listed[row.resourceId]=row.quantity
                end
                for id,carried in pairs(account.bag) do
                    if id~='schemaVersion' and type(carried)=='number' then
                        local lost=carried-math.floor(carried*5000/10000)
                        assert((listed[id] or 0)==lost,id..' lost '..tostring(listed[id])..' expected '..lost)
                    end
                end
                assert(listed.low_mana_stone and listed.mid_mana_stone and listed.high_mana_stone,
                    'lost mana stones must be listed (they crumble instead of converting)')
                -- Display only: credited fields equal a cargo built without the loss list.
                assert(cargo.walletRewards.low_mana_stone==0 and cargo.manaSettlement.totalMeso>0)
                local summary=_SettlementRewardSupportLogic:BuildHistorySummary(run,run.settlement)
                assert(summary.lostRows==nil,'history must not copy the display-only loss list')
            end
        """)

    def test_lost_rows_failure_only_drops_the_display_field(self):
        self.lua.execute("""
            local original=_SettlementLogic.BuildLostLootRows
            _SettlementLogic.BuildLostLootRows=function() error('fixture failure') end
            local account=setupAccount('MANUAL',5000)
            _SettlementLogic.BuildLostLootRows=original
            local cargo=account.handles[account.domain]:GetData().run.settlement.cargo
            assert(cargo.lostRows==nil and cargo.manaSettlement.totalMeso>0 and cargo.gold>0)
        """)

    def test_atomic_save_rejection_restores_currency_cursor_and_history_then_retry_pays_once(self):
        self.lua.execute("""
            for _,kind in ipairs({'MANUAL','AUTO'}) do
                local account=setupAccount(kind,10000)
                local original=copy(account.saved)
                account.failSave=true
                local failed=grant(account)
                assert(not failed.ok and failed.code=='SAVE_FAILED',failed.code)
                for key,raw in pairs(original) do
                    assert(account.handles[key].PayloadJson==raw,'rollback failed: '..key)
                    assert(account.saved[key]==raw,'rejected save changed durable port: '..key)
                    account.handles[key]:RestorePayload(account.saved[key])
                end
                assert(account.handles.Resources:GetData().appliedOps['settlement:mana-pipeline:resources']==nil)
                account.failSave=false
                assert(grant(account).ok)
                verifyPaid(account,10000)
                assert(account.saveCalls==2)
            end
        """)

    def test_saved_cargo_and_receipts_survive_reloaded_duplicate_resource_stage(self):
        self.lua.execute("""
            for _,kind in ipairs({'MANUAL','AUTO'}) do
                local account=setupAccount(kind,10000)
                assert(grant(account).ok)
                local originalResource=account.handles.Resources.PayloadJson
                local originalHistory=account.handles.RunHistory.PayloadJson
                for key,raw in pairs(account.saved) do account.handles[key]:RestorePayload(raw) end
                local data=account.handles[account.domain]:GetData()
                local frozen=_HttpService:JSONEncode(data.run.settlement.cargo)
                local party=_SettlementRewardPolicyLogic:GetExplorationParty(data.run)
                party.recoveredResources.low_mana_stone=99999
                data.run.settlement.state='GRANT_RESOURCES'
                assert(sameJsonValue(_HttpService:JSONEncode(_SettlementLogic:EnsureSettlement(data.run).cargo),frozen))
                account.handles[account.domain]:ReplaceData(data)
                assert(grant(account).ok)
                assert(sameJsonValue(account.handles.Resources.PayloadJson,originalResource),'duplicate currency grant')
                assert(sameJsonValue(account.handles.RunHistory.PayloadJson,originalHistory),'duplicate history entry')
                assert(sameJsonValue(_HttpService:JSONEncode(account.handles[account.domain]:GetData().run.settlement.cargo),frozen))
                verifyPaid(account,10000)
            end
        """)

    def test_pinned_league_run_freezes_score_only_cargo_and_credits_nothing(self):
        # 2026-10-11 league reward rule: a league run pinned at start (manual run / live-auto session run)
        # freezes a cargo that credits no meso, mana stones, resources or items. The league score input
        # (explorationScore), character XP (switch on) and every receipt key stay; unpinned runs pay as before.
        self.h.load_class("SquadRuleCatalogLogic", {"GetLeagueSquadId", "GetLeagueScoreOnlyRewardRule",
                                                    "ResolveLeagueRewardRule"})
        self.h.load_class("ManaStoneSettlementPolicyLogic", {"IsManaStone"})
        self.lua.execute("""
            local squads=_SquadRuleCatalogLogic
            local pin=squads:ResolveLeagueRewardRule('squad-league','STANDARD')
            assert(pin=='LEAGUE_SCORE_ONLY_V1')
            assert(squads:ResolveLeagueRewardRule('squad-a','STANDARD')=='')
            assert(squads:ResolveLeagueRewardRule('squad-league','PRACTICE')=='')
            local original=acquire
            local pinNext=''
            acquire=function(kind,retainedBp)
                local envelope,bag=original(kind,retainedBp)
                local inner=envelope.manual or envelope.autoSimulation.run
                if pinNext~='' then inner.leagueRewardRule=pinNext end
                return envelope,bag
            end
            for _,kind in ipairs({'MANUAL','AUTO'}) do
                pinNext=''
                local legacy=setupAccount(kind,10000)
                local legacyCargo=legacy.handles[legacy.domain]:GetData().run.settlement.cargo
                assert(legacyCargo.leagueConversion==nil and legacyCargo.gold>0,'unpinned run must keep paying')
                pinNext=pin
                local account=setupAccount(kind,10000)
                local cargo=account.handles[account.domain]:GetData().run.settlement.cargo
                assert(cargo.gold==0 and cargo.manaSettlement.totalMeso==0 and #cargo.manaSettlement.rows==0)
                assert(cargo.mesoBonus.baseMeso==0 and cargo.mesoBonus.bonusMeso==0 and cargo.mesoBonus.totalMeso==0)
                assert(cargo.items==nil and cargo.lostRows==nil)
                -- 2026-10-23: without credited items the worn-equipment receipt would delete the owned piece
                -- carried in the bag, so score-only cargo drops the receipt and leaves account equipment alone.
                local probe={walletRewards={},dungeonEquipment={schemaVersion=1,members={},startItemIds={'own-1'}},
                    items={{kind='EQUIPMENT',templateId='EQ',sourceItemId='own-1',quantity=1}}}
                _SettlementLogic:ApplyLeagueScoreOnlyRule(probe)
                assert(probe.items==nil and probe.dungeonEquipment==nil,'score-only cargo kept the equipment receipt')
                for id,quantity in pairs(cargo.walletRewards) do
                    if id~='schemaVersion' then assert(quantity==0,id..' still credited') end
                end
                assert(cargo.explorationScore==legacyCargo.explorationScore,'league score input changed')
                assert(cargo.expPerCharacter==legacyCargo.expPerCharacter,'character XP switch defaults to granting')
                assert(cargo.retainedBp==legacyCargo.retainedBp and cargo.cargoId==legacyCargo.cargoId)
                local conversion=cargo.leagueConversion
                assert(conversion.rule==pin and conversion.forfeitedGold==legacyCargo.gold and #conversion.rows>0)
                assert(conversion.grantsExperience==true)
                assert(cargo.settlementRuleVersion==legacyCargo.settlementRuleVersion..'+league-score-only-v1')
                assert(grant(account).ok)
                local resources=account.handles.Resources:GetData()
                assert(resources.gold==7,'league match credited meso')
                assert(resources.wallet.low_mana_stone==2 and resources.wallet.mid_mana_stone==3
                    and resources.wallet.high_mana_stone==4 and resources.wallet.low_ore==11
                    and resources.wallet.high_ore==13,'league match credited resources')
                local settlement=account.handles[account.domain]:GetData().run.settlement
                local entry=account.handles.RunHistory:GetData().entries[settlement.settlementId]
                assert(entry~=nil and entry.summary.gold==0,'history must record the zero credit once')
                -- A reloaded duplicate stage replays the same frozen zero credit.
                for key,raw in pairs(account.saved) do account.handles[key]:RestorePayload(raw) end
                local data=account.handles[account.domain]:GetData()
                data.run.settlement.state='GRANT_RESOURCES'
                account.handles[account.domain]:ReplaceData(data)
                assert(grant(account).ok and account.handles.Resources:GetData().gold==7)
            end
            -- The one named switch: off zeroes character XP only for newly frozen league cargo.
            _SettlementLogic.LeagueScoreOnlyGrantsExperience=false
            pinNext=pin
            local account=setupAccount('MANUAL',10000)
            local cargo=account.handles[account.domain]:GetData().run.settlement.cargo
            assert(cargo.expPerCharacter==0 and cargo.leagueConversion.grantsExperience==false)
            _SettlementLogic.LeagueScoreOnlyGrantsExperience=true
            acquire=original
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
