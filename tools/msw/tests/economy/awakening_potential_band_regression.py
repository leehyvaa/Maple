"""Authored awakening CSV, consumption, client eligibility and saved receipt replay; no Maker/live DB."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AwakeningPotentialBands(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('SkillEconomyCatalogLogic', {'EnsureLoaded_ParseGradeEconomy',
            'GetGradeEconomyRule', 'IsAwakeningPotentialInRange'})
        self.h.load_class('SkillCatalogCodecLogic', {'CopyValue'})
        self.h.load_class('SkillProjectionDomainLogic', {'BuildAwakeningRules'})
        self.h.load_class('PlayerInventoryComponent', {'UseAwakeningStone', 'Hydrate', 'GetData'})
        self.h.load_class('GrowthPolicyRulesLogic')
        self.h.load_class('GrowthLogic', {'RollAwakeningStat'})
        self.h.load_class('ExpeditionMaintenanceGrowthItemPolicyLogic',
            {'FindAwakeningTier', 'AppendGrowthAwakeningSlots', 'AwakeningRequirementText'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillGradeEconomyData.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        self.lua.globals().rows = self.lua.table_from(rows, recursive=True)
        def csv_rows(name):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / name).open(encoding='utf-8-sig', newline='') as f:
                return list(csv.DictReader(f))
        values = {r['ruleId']: float(r['numberValue']) for r in csv_rows('SkillSystemRuleData.csv') if r['numberValue']}
        presets = {r['policyId']: {'primary': r['primaryStats'].split('|'),
            'secondary': r['secondaryStats'].split('|') if r['secondaryStats'] else [],
            'resolvedMode': r['resolvedMode']} for r in csv_rows('GrowthPolicyData.csv')}
        self.lua.globals().growthRules = self.lua.table_from({
            'statKeys': ['str', 'agi', 'int', 'vit', 'sense', 'luck'],
            'statCap': values['GROWTH_STAT_CAP'], 'probabilityScale': values['PROBABILITY_BP_SCALE'],
            'basisPointsPerPercent': values['PROBABILITY_PERCENT_SCALE'],
            'probabilityCapBp': values['GROWTH_MAX_PROBABILITY_BP'],
            'primaryWeight': values['GROWTH_PRIMARY_WEIGHT'], 'secondaryWeight': values['GROWTH_SECONDARY_WEIGHT'],
            'baseWeight': values['GROWTH_BASE_WEIGHT'], 'presets': presets,
            'healingSkillIds': {'fixture_heal': True}}, recursive=True)
        self.lua.globals().growthGrades = self.lua.table_from({r['grade']: {
            'instructorBonusPercent': int(r['instructorBonusPercent'])} for r in csv_rows('GrowthGradeData.csv')}, recursive=True)
        self.lua.execute('''
            _GrowthPolicyRulesLogic.BuildRuleSnapshot=function() return growthRules end
            _CharacterProgressionRepositoryLogic={GetGrowthGrade=function(_,grade)return growthGrades[grade]end}
            randomCalls,randomValue=0,0.5
            _UtilLogic.RandomDouble=function()randomCalls=randomCalls+1;return randomValue end
            lifecycle={instructors={schemaVersion=1}}
            economy=_SkillEconomyCatalogLogic
            dataset={GetRowCount=function() return #rows end,GetCell=function(_,i,key) return rows[i][key] end}
            economy.GradeEconomy=economy:EnsureLoaded_ParseGradeEconomy(dataset)
            assert(type(economy.GradeEconomy)=='table')
            economy.EnsureLoaded=function() return true end
            rules=_SkillProjectionDomainLogic:BuildAwakeningRules(economy.GradeEconomy)
            inventory=_PlayerInventoryComponent
            policy=_ExpeditionMaintenanceGrowthItemPolicyLogic
            policy.GetSkillRuleSnapshot=function(_,snapshot) return snapshot.skillRules end
            _ExpeditionMaintenanceRosterPolicyLogic={StackableCount=function(_,snapshot,id)
                return snapshot.inventory.stackables[id] or 0 end}
            _PresentationCopyCatalogLogic={Text=function(_,key)
                return ({['ui.warehouse.dialog.awakening_limit']='potential below {0}',
                    ['ui.warehouse.dialog.awakening_range']='potential at least {0}, below {1}'})[key] or key
                end,FormatText=function(_,text,args)
                    return (text:gsub('{(%d+)}',function(i) return args[tonumber(i)+1] end)) end}
            function reset(potential)
                local data={schemaVersion=2,dataVersion=7,capacity=10,items={schemaVersion=1},
                    equippedByCharacter={schemaVersion=1},stackables={schemaVersion=1,
                        awakening_stone_low=3,awakening_stone_mid=4,awakening_stone_high=5},
                    appliedOps={schemaVersion=1,oldReceipt=true},retainedExtension={original='keep'}}
                inventory:Hydrate(_HttpService:JSONEncode(data))
                character={characterId='released-member',potential=potential,level=1,promotion=0,
                    ability=0,stats={str=0,agi=0,int=0,vit=0,sense=0,luck=0},growthPolicy={kind='BALANCED'},
                    retainedExtension={original='keep'},uniqueSkillsByStage={stage1='saved-skill'}}
                return inventory.PayloadJson,_HttpService:JSONEncode(character)
            end
            function snapshot()
                return {inventory=inventory:GetData(),skillRules={awakeningRules=rules}}
            end
        ''')

    def test_every_potential_and_grade_has_exactly_one_allowed_band(self):
        self.lua.execute('''
            for potential=0,100 do
                local successes=0
                for _,case in ipairs({{'RARE','awakening_stone_low',0,80},
                    {'EPIC','awakening_stone_mid',80,90},{'LEGENDARY','awakening_stone_high',90,100}}) do
                    local before,original=reset(potential)
                    local prior=inventory:GetData().stackables[case[2]]
                    local result=inventory:UseAwakeningStone(character,case[1],7,'use-'..case[1],lifecycle)
                    local allowed=potential>=case[3] and potential<case[4]
                    assert(result.ok==allowed,'wrong range '..case[1]..':'..potential)
                    if allowed then
                        successes=successes+1
                        assert(character.potential==potential+1 and inventory:GetData().stackables[case[2]]==prior-1)
                        assert(inventory:GetData().appliedOps.oldReceipt and inventory:GetData().retainedExtension.original=='keep')
                        assert(character.uniqueSkillsByStage.stage1=='saved-skill')
                    else
                        assert(not result.mutated and inventory.PayloadJson==before)
                        assert(_HttpService:JSONEncode(character)==original)
                    end
                end
                assert(successes==(potential<100 and 1 or 0))
            end
        ''')

    def test_client_auto_choice_and_picker_match_server_including_79_80_89_90_99_100(self):
        self.lua.execute('''
            for _,potential in ipairs({0,70,79,80,85,89,90,95,99,100}) do
                reset(potential)
                local expected=potential<80 and 'RARE' or potential<90 and 'EPIC' or potential<100 and 'LEGENDARY' or ''
                local state=snapshot()
                assert(policy:FindAwakeningTier(state,character)==expected)
                local slots={}
                policy:AppendGrowthAwakeningSlots(state,character,state.skillRules,slots,function(s)table.insert(slots,s)end)
                assert(#slots==3)
                for _,slot in ipairs(slots) do
                    assert(slot.usable==(slot.grade==expected))
                    if not slot.usable then assert(slot.disabledReason~='') end
                end
            end
            reset(70)
            local state=snapshot();state.inventory.stackables.awakening_stone_low=0
            assert(policy:FindAwakeningTier(state,character)=='','must not substitute a more expensive stone')
        ''')

    def test_replay_after_crossing_band_or_reloading_never_consumes_twice(self):
        self.lua.execute('''
            for _,case in ipairs({{'RARE',79},{'EPIC',89},{'LEGENDARY',99}}) do
                reset(case[2])
                assert(inventory:UseAwakeningStone(character,case[1],7,'receipt',lifecycle).ok)
                local saved=inventory.PayloadJson
                character=_HttpService:JSONDecode(_HttpService:JSONEncode(character))
                inventory:Hydrate(saved)
                local repeated=inventory:UseAwakeningStone(character,case[1],7,'receipt',lifecycle)
                assert(repeated.ok and not repeated.mutated and character.potential==case[2]+1)
                assert(inventory.PayloadJson==saved)
            end
            -- A receipt from before the new restriction remains acknowledged, without applying its old effect again.
            reset(71)
            local data=inventory:GetData();data.appliedOps['old-high-at-70']=true
            inventory:Hydrate(_HttpService:JSONEncode(data))
            local saved=inventory.PayloadJson
            local old=inventory:UseAwakeningStone(character,'LEGENDARY',7,'old-high-at-70',lifecycle)
            assert(old.ok and not old.mutated and character.potential==71 and inventory.PayloadJson==saved)
        ''')

    def test_projection_and_confirmation_expose_both_bounds_without_changing_item_ids(self):
        self.lua.execute('''
            local count=0
            for _,rule in ipairs(rules) do
                local raw=economy.GradeEconomy[rule.grade]
                assert(rule.potentialMin==raw.awakeningPotentialMin and rule.potentialCap==raw.awakeningPotentialCap)
                assert(rule.stoneId==raw.awakeningStoneId)
                local text=policy:AwakeningRequirementText(rule)
                assert(text:find(tostring(rule.potentialCap),1,true))
                if rule.potentialMin>0 then assert(text:find(tostring(rule.potentialMin),1,true)) end
                count=count+1
            end
            assert(count==3)
        ''')

    def test_missing_or_invalid_bounds_fail_closed(self):
        self.lua.execute('''
            for _,minimum in ipairs({'', '-1', '80', '81', '0.5'}) do
                rows[2].awakeningPotentialMin=minimum
                assert(economy:EnsureLoaded_ParseGradeEconomy(dataset)==false)
            end
            reset(70)
            local old={inventory=inventory:GetData(),skillRules={awakeningRules={{grade='LEGENDARY',
                stoneId='awakening_stone_high',potentialCap=100}}}}
            assert(policy:FindAwakeningTier(old,character)=='','unknown old DTO cannot authorize a stone')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
