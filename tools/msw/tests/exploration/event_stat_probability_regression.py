"""Production event odds -> safe projection -> localized UI -> resolution.

Native catalog/localization and reward operations are explicit local ports.
This suite does not substitute for Maker build or rendered text measurement.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def rows(name):
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


class EventStatProbabilityRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('DungeonEventLogic', {'GetEffectiveStat', 'BuildChoiceCheckPreview',
            'BuildActivityCheckPreviews', 'ValidateChoiceCosts', 'ResolveActivity'})
        cls.h.load_class('DungeonExplorationRulesLogic', {'GetExplorationRequiredStat', 'GetGradeRequiredStat',
            'GetPartyAverageStat', 'GetPartyHighestStat', 'GetMiniGameSenseValue'})
        cls.h.load_class('DungeonExplorationRulesSupportLogic', {'BasisPoints'})
        cls.h.load_class('PlayerRunStateClientProjectionSupportLogic', {'ProjectClientPendingActivity'})
        cls.h.load_class('ManualExplorationActivityPresenterLogic', {'BuildEventView', 'BuildEventStatHint', 'BuildEventCheckTag', 'JoinEventCheckTags', 'GetEventChanceBp',
            'GetEventPromptStory', 'GetEventResultStory', 'BuildEventResultView', 'ApplyEventView'})
        cls.h.load_class('ClientDisplaySettingsLogic', {'StatLabel'})
        cls.lua.globals().grades = cls.lua.table_from({r['gradeId']: int(r['requiredStat'])
            for r in rows('ExplorationGradeRuleData.csv')})
        cls.lua.globals().difficulties = cls.lua.table_from({r['difficultyId']: {
            'statDelta': int(r['statDelta']), 'majorFailMinRoll': int(r['majorFailMinRoll'])}
            for r in rows('ExplorationDifficultyRuleData.csv')}, recursive=True)
        cls.lua.globals().localeRows = cls.lua.table_from({r['Key']: r['ko']
            for name in ['LocaleAdventureData.csv', 'LocaleHeadquartersData.csv'] for r in rows(name)})
        cls.lua.globals().authoredChoices = cls.lua.table_from([
            {'choiceId': r['choiceId'], 'stat': r['stat'], 'aggregation': r['aggregation'],
             'difficulty': r['difficulty'], 'displayName': r['displayName'],
             'majorFailEnabled': r['majorFailEnabled'] == 'true'}
            for r in rows('EventChoiceData.csv')], recursive=True)
        cls.lua.execute('''
            _PersonalityPolicyLogic = {BuildPartyAdjustedSnapshots=function(_, snapshots) return snapshots end}
            _ExplorationRuleCatalogLogic.GetGrade=function(_, grade) return {requiredStat=grades[grade]} end
            _ExplorationRuleCatalogLogic.GetDifficulty=function(_, difficulty) return difficulties[difficulty] end
            _DungeonExplorationRulesLogic.GetThemeRules=function(_, theme)
                return {gimmickDifficultyBp=theme == 'HARD_THEME' and 12000 or 10000}
            end
            _DungeonExplorationRulesLogic.BasisPoints=function() return 10000 end
            -- Catalog rows use printf templates; native SmartFormat is tested separately.
            _PresentationCopyCatalogLogic={Text=function(_, key) return localeRows[key] or key end,
                FormatLegacy=function(_, template, arguments) return string.format(template, table.unpack(arguments)) end}
            _ClientDisplaySettingsLogic.UsesEnglishStatLabels=function() return false end
            _DungeonEventLogic.ApplyCanonicalOperations=function() return {ok=true} end
            _DungeonContentRepositoryLogic={GetEventDefinition=function() return definition end}
            function makeParty(a,b,c)
                return {snapshots={{stats={sense=a,str=a,int=a}}, {stats={sense=b,str=b,int=b}},
                    {stats={sense=c,str=c,int=c}}}}
            end
        ''')

    def setUp(self):
        self.lua.execute('''
            run={seed=1,turn=1,dungeonGrade='LOWER',dungeonTheme='FOREST'}
            party=makeParty(10,10,10)
            choice={choiceId='test',stat='sense',aggregation='HIGHEST',difficulty='NORMAL'}
            _DungeonExplorationRulesLogic.HashDeterministic=function() return 0 end
        ''')

    def test_grade_relative_curve_and_diminishing_returns(self):
        self.lua.execute('''
            for grade, baseline in pairs(grades) do
                run.dungeonGrade=grade
                for _, ratio in ipairs({0,0.5,1,1.2,1.5,2,4,1000}) do
                    local p=makeParty(baseline*ratio,baseline*ratio,baseline*ratio)
                    local odds=_DungeonEventLogic:BuildChoiceCheckPreview(run,p,choice)
                    assert(odds.successChanceBp>=2000 and odds.successChanceBp<9500)
                    if ratio==1 then assert(odds.successChanceBp==7000) end
                    if ratio==1.2 then assert(odds.successChanceBp==8000) end
                end
            end
            run.dungeonGrade='LOWER'
            assert(_DungeonEventLogic:BuildChoiceCheckPreview(run,makeParty(11,11,11),choice).successChanceBp==7500)
            local previous=0
            local lastGain=10000
            for stat=12,100 do
                local value=_DungeonEventLogic:BuildChoiceCheckPreview(run,makeParty(stat,stat,stat),choice).successChanceBp
                assert(value>=previous)
                if stat>12 then assert(value-previous<=lastGain+1); lastGain=value-previous end
                previous=value
            end
            run.dungeonGrade='HIGHEST'
            assert(_DungeonEventLogic:BuildChoiceCheckPreview(run,makeParty(11,11,11),choice).successChanceBp<7500)
        ''')

    def test_aggregation_and_difficulty_are_reflected_in_odds(self):
        self.lua.execute('''
            party=makeParty(4,10,16)
            assert(_DungeonEventLogic:BuildChoiceCheckPreview(run,party,choice).effectiveStat==16)
            choice.aggregation='AVERAGE'
            local average=_DungeonEventLogic:BuildChoiceCheckPreview(run,party,choice)
            assert(average.effectiveStat==10 and average.successChanceBp==7000)
            choice.aggregation='SUM'
            local total=_DungeonEventLogic:BuildChoiceCheckPreview(run,party,choice)
            assert(total.effectiveStat==30 and total.requiredStat==30 and total.successChanceBp==7000)
            choice.aggregation='SENSE_THREE_MEMBER'
            assert(_DungeonEventLogic:BuildChoiceCheckPreview(run,party,choice).aggregation=='AVERAGE')
            choice.difficulty='HARD'
            assert(_DungeonEventLogic:BuildChoiceCheckPreview(run,party,choice).requiredStat==13)
            run.dungeonTheme='HARD_THEME'
            assert(_DungeonEventLogic:BuildChoiceCheckPreview(run,party,choice).requiredStat==16)
        ''')

    def test_each_authored_choice_projects_and_matches_resolution(self):
        self.lua.execute('''
            for _, c in ipairs(authoredChoices) do
                local activity={kind='EVENT',eventId='test',choice=c,choiceLabel=c.displayName,
                    stat=c.stat,difficulty=c.difficulty,seed=987,roll=654}
                local projected=_PlayerRunStateClientProjectionSupportLogic:ProjectClientPendingActivity(activity,run,party)
                projected=_HttpService:JSONDecode(_HttpService:JSONEncode(projected))
                assert(projected.seed==nil and projected.roll==nil and projected.choice==nil)
                local odds=projected.eventChecks.choice1
                assert(odds.roll==nil and odds.success==nil)
                local view=_ManualExplorationActivityPresenterLogic:BuildEventView(projected)
                local result=_DungeonEventLogic:ResolveActivity(run,party,activity,true,nil)
                if odds.hasStatCheck then
                    assert(result.successChanceBp==odds.successChanceBp)
                    assert(view.body:find(string.format('%.2f%%',odds.successChanceBp/100),1,true))
                    assert(view.body:find(tostring(odds.effectiveStat),1,true))
                    assert(not view.body:find('stat.',1,true), 'raw stat locale key leaked')
                    assert(result.statCheck.aggregation==odds.aggregation)
                else assert(result.successChanceBp==10000 and result.statCheck==nil) end
            end
        ''')

    def test_exact_basis_point_roll_matches_displayed_probability(self):
        self.lua.execute('''
            party=makeParty(16,16,16)
            local activity={kind='EVENT',eventId='test',choice=choice}
            local odds=_DungeonEventLogic:BuildChoiceCheckPreview(run,party,choice)
            local successes=0
            for roll=1,10000 do
                _DungeonExplorationRulesLogic.HashDeterministic=function() return roll-1 end
                local result=_DungeonEventLogic:ResolveActivity(run,party,activity,true,nil)
                if result.success then successes=successes+1 end
                run.eventHistory.rows={}
            end
            assert(successes==odds.successChanceBp)
        ''')

    def test_second_choice_resume_and_client_tampering(self):
        self.lua.execute('''
            local second={choiceId='second',stat='sense',aggregation='AVERAGE',difficulty='NORMAL'}
            definition={choices={choice,second}}
            party=makeParty(4,10,16)
            local activity={kind='EVENT',eventId='test',choiceLabel='최고치 선택',choice2Label='평균 선택',hasMultipleChoices=true}
            local projected=_PlayerRunStateClientProjectionSupportLogic:ProjectClientPendingActivity(activity,run,party)
            local view=_ManualExplorationActivityPresenterLogic:BuildEventView(projected)
            assert(view.body:find('최댓값',1,true) and view.body:find('평균값',1,true))
            projected.eventChecks.choice2.successChanceBp=10000
            local result=_DungeonEventLogic:ResolveActivity(run,party,activity,true,second)
            assert(result.successChanceBp==7000)
            local resultView=_ManualExplorationActivityPresenterLogic:BuildEventResultView({eventId='test',resolution=result})
            assert(resultView.body:find('70.00%',1,true))
            assert(_DungeonEventLogic:ResolveActivity(run,party,activity,false,nil).passed)
        ''')

    def test_fairy_dialogue_uses_individual_intelligence_and_matching_stories(self):
        self.lua.execute('''
            local fairy=nil
            for _,entry in ipairs(authoredChoices) do
                if entry.choiceId=='evt_fairy_ring__guard_ring' then fairy=entry end
            end
            assert(fairy.stat=='int' and fairy.aggregation=='HIGHEST' and fairy.difficulty=='NORMAL')
            assert(fairy.displayName=='대화를 시도한다')
            local p={snapshots={{stats={int=2,sense=999}}, {stats={int=10,sense=1}}, {stats={int=4,sense=999}}}}
            local check=_DungeonEventLogic:BuildChoiceCheckPreview(run,p,fairy)
            assert(check.effectiveStat==10 and check.successChanceBp==7000)
            p.snapshots[2].stats.int=4
            assert(_DungeonEventLogic:BuildChoiceCheckPreview(run,p,fairy).successChanceBp<check.successChanceBp)
            p.snapshots[2].stats.int=16
            assert(_DungeonEventLogic:BuildChoiceCheckPreview(run,p,fairy).successChanceBp>check.successChanceBp)
            local prompt=_ManualExplorationActivityPresenterLogic:GetEventPromptStory({eventId='evt_fairy_ring'})
            assert(prompt:find('대화를 시도',1,true) and not prompt:find('고리',1,true))
            for _,outcome in ipairs({'SUCCESS','FAILURE','PASSED'}) do
                local result={eventId='evt_fairy_ring',choice=outcome=='PASSED' and 'PASS' or 'CHOICE_1',
                    resolution={summaryCode='EVENT_'..outcome,success=outcome=='SUCCESS',passed=outcome=='PASSED'}}
                local story=_ManualExplorationActivityPresenterLogic:GetEventResultStory(result)
                if outcome=='SUCCESS' then assert(story:find('12% 증가',1,true) and story:find('50틱',1,true))
                elseif outcome=='FAILURE' then assert(story:find('요정들이 화를',1,true) and story:find('12% 감소',1,true))
                else assert(story:find('조용히 지나',1,true) and not story:find('12%',1,true)) end
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
