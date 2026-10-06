"""Authored dispatch facts, objective progress and legacy claims; native save/clock are fixture ports."""
import unittest
import fact_outbox_working_copy_regression as fact_fixture


class DailyAttemptObjectivesRegression(unittest.TestCase):
    def setUp(self):
        fact_fixture.FactOutboxWorkingCopyRegression.setUp(self)
        self.h.classes.pop('GameplayFactOutboxLogic')
        self.h.load_class('GameplayFactOutboxLogic', {'EnlistExplorationAttempt', 'StageExplorationAttempt',
            'Stage', 'PrepareDrain', 'GetOperationsPolicy'})
        self.lua.execute('''
            facts=_GameplayFactOutboxLogic
            _SquadRuleCatalogLogic={GetLeagueSquadId=function()return 'LEAGUE' end}
            function fresh()
                fixture(false,false,false)
                local q=quests:GetData();q.facts={schemaVersion=1};q.quests={schemaVersion=1}
                quests:Store(q);outbox:Hydrate(outbox:BuildDefaultPayload())
            end
            function attempt(id,squad,mode,reward)
                local participants={}
                assert(facts:EnlistExplorationAttempt(owner,participants,reward or 'STANDARD'))
                local unit=_PersistenceUnitOfWorkLogic:Begin(owner,participants);assert(unit.ok)
                assert(facts:StageExplorationAttempt(unit,id,squad,reward or 'STANDARD',mode))
                return unit
            end
            function commit(unit)
                assert(_PersistenceUnitOfWorkLogic:Commit(unit,{reason='ATTEMPT_REGRESSION',forceSave=false,
                    deferKeys={'QuestProgress','AchievementProgress','GameplayFactOutbox'}}).ok)
            end
        ''')

    def test_attempt_counts_without_completion_and_retry_survives_reload(self):
        self.lua.execute('''
            fresh();commit(attempt('run-1','NORMAL','MANUAL'))
            assert(quests:GetData().quests.DAILY_CLEAR_1.state=='COMPLETABLE')
            assert(quests:GetData().facts.DUNGEON_CLEAR==nil)
            commit(attempt('run-1','NORMAL','MANUAL'))
            assert(quests:GetData().facts.DUNGEON_ENTER==1)
            assert(manager:SaveDomainsAtomicAndWait({'QuestProgress','AchievementProgress','GameplayFactOutbox'},'TEST'))
            quests:Hydrate(saved.QuestProgress);achievements:Hydrate(saved.AchievementProgress)
            outbox:Hydrate(saved.GameplayFactOutbox)
            commit(attempt('run-1','NORMAL','MANUAL'))
            assert(quests:GetData().facts.DUNGEON_ENTER==1)
            assert(facts:Stage(owner,'completed-run-1','DUNGEON_CLEAR',1,''))
            local participants={};assert(facts:EnlistExplorationAttempt(owner,participants,'STANDARD'))
            local unit=_PersistenceUnitOfWorkLogic:Begin(owner,participants)
            assert(facts:PrepareDrain(unit).ok);commit(unit)
            assert(quests:GetData().facts.DUNGEON_ENTER==1 and quests:GetData().facts.DUNGEON_CLEAR==1)
        ''')

    def test_manual_auto_league_and_practice_use_separate_attempts(self):
        self.lua.execute('''
            fresh();commit(attempt('league-1','LEAGUE','MANUAL'))
            assert(quests:GetData().quests.DAILY_EQUIP.state=='COMPLETABLE')
            assert(quests:GetData().quests.DAILY_CLEAR_10.value==1)
            commit(attempt('league-2','LEAGUE','AUTO'))
            commit(attempt('league-3','LEAGUE','AUTO'))
            assert(quests:GetData().quests.DAILY_CLEAR_10.state=='COMPLETABLE')
            assert(quests:GetData().facts.LEAGUE_ENTER==3 and quests:GetData().facts.DUNGEON_ENTER==3)
            local q,a,o=quests.PayloadJson,achievements.PayloadJson,outbox.PayloadJson
            assert(facts:StageExplorationAttempt({owner=owner},'practice','LEAGUE','PRACTICE','MANUAL'))
            assert(q==quests.PayloadJson and a==achievements.PayloadJson and o==outbox.PayloadJson)
        ''')

    def test_failed_source_transaction_restores_all_progress(self):
        self.lua.execute('''
            fresh();local q,a,o=quests.PayloadJson,achievements.PayloadJson,outbox.PayloadJson
            local unit=attempt('failed','LEAGUE','MANUAL')
            assert(quests:GetData().facts.LEAGUE_ENTER==1)
            _PersistenceUnitOfWorkLogic:Rollback(unit)
            assert(q==quests.PayloadJson and a==achievements.PayloadJson and o==outbox.PayloadJson)
            commit(attempt('failed','LEAGUE','MANUAL'))
            assert(quests:GetData().facts.LEAGUE_ENTER==1)
        ''')

    def test_legacy_completion_claims_and_original_keys_survive_update(self):
        self.lua.execute('''
            fixture(false,false,false);outbox:Hydrate(outbox:BuildDefaultPayload())
            local q=quests:GetData()
            q.quests.DAILY_EQUIP={value=1,values={EQUIPMENT_EQUIP=1},state='COMPLETABLE',claimCount=0}
            q.quests.DAILY_CLEAR_10={value=10,values={DUNGEON_CLEAR=10},state='CLAIMED',claimCount=1}
            quests:Store(q);commit(attempt('new-after-update','NORMAL','MANUAL'))
            q=quests:GetData();assert(q.dailyAttemptRevision==1 and q.facts.DUNGEON_ENTER==4)
            assert(q.quests.DAILY_CLEAR_1.state=='CLAIMED' and q.quests.DAILY_CLEAR_1.claimCount==1)
            assert(q.quests.DAILY_EQUIP.state=='COMPLETABLE' and q.quests.DAILY_EQUIP.values.EQUIPMENT_EQUIP==1)
            assert(q.quests.DAILY_CLEAR_10.state=='CLAIMED' and q.quests.DAILY_CLEAR_10.claimCount==1)
            local original=quests.PayloadJson
            assert(not progress:UpgradeDailyAttemptObjectives(q))
            quests:Hydrate(original);commit(attempt('new-after-update','NORMAL','MANUAL'))
            assert(quests:GetData().facts.DUNGEON_ENTER==4)
            setNow(day+86400000+1);commit(attempt('new-day','NORMAL','MANUAL'))
            q=quests:GetData();assert(q.facts.DUNGEON_ENTER==1 and (q.facts.LEAGUE_ENTER or 0)==0)
            assert(q.quests.DAILY_EQUIP.state=='IN_PROGRESS' and q.quests.DAILY_CLEAR_10.state=='IN_PROGRESS')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
