"""Rule codex holds every game-data category (2026-10-03): fold/unfold headers, select entries, compose data bodies."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RuleCodexSections(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('RuleCodexCatalogLogic', {'GetSections', 'DecodeJson'})
        self.h.load_class('RuleCodexUILogic', {'RebuildRows', 'IndexOfKey', 'CategoryKey', 'Select', 'RefreshCellVisuals',
                                               'ComposeDataBody', 'OpenRelated'})
        self.lua = self.h.lua
        self.lua.execute('''
            rows={
              {entryKey='MONSTER:m1',category='MONSTER',sortOrder='3001',titleKey='monster.m1',bodyKey='',
               factsJson='[{"l":"f.hp","v":"160"},{"l":"f.theme","k":"theme.forest"}]',effectsJson='',enabled='true'},
              {entryKey='MONSTER:m0',category='MONSTER',sortOrder='3000',titleKey='monster.m0',bodyKey='',factsJson='[]',effectsJson='',enabled='true'},
              {entryKey='ITEM:i1',category='ITEM',sortOrder='6000',titleKey='item.i1',bodyKey='item.i1.desc',factsJson='[]',effectsJson='',enabled='true'},
              {entryKey='EQUIPMENT:e1',category='EQUIPMENT',sortOrder='4000',titleKey='eq.e1',bodyKey='',
               factsJson='[{"l":"f.days","ks":["day.1","day.3"]}]',effectsJson='{"effects":[{"op":"A"},{"op":"HIDDEN"}]}',enabled='true'},
              {entryKey='SKILL:s1',category='SKILL',sortOrder='5000',titleKey='sk.s1',bodyKey='',factsJson='[]',
               effectsJson='{"rule":{"skillId":"s1","kind":"UNIQUE"}}',enabled='true'},
              {entryKey='EVENT:off',category='EVENT',sortOrder='8000',titleKey='ev.off',bodyKey='',factsJson='[]',effectsJson='',enabled='false'}}
            _DataService={GetTable=function(_,name) return {GetRowCount=function() return #rows end,
                GetCell=function(_,r,c) return rows[r][c] end} end}
            _AutoBattlerAdoptionCatalogLogic={GetHelpTopics=function() return {ordered={
                {topicKey='COMBAT',category='COMBAT',titleKey='t.combat',bodyKey='b.combat',relatedTopicKey='ESCAPE'},
                {topicKey='ESCAPE',category='EXPLORATION',titleKey='t.escape',bodyKey='b.escape',relatedTopicKey=''}}} end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return '<'..k..'>' end}
            _SkillDescriptionPresenterLogic={
                BuildDescription=function(_,rule,level) return 'skill '..rule.skillId..' lv'..level end,
                DescribeEffect=function(_,e,level) if e.op=='HIDDEN' then return '' end return '· effect '..e.op end}
            totals={}
            text=function() return {Text=''} end
            o=_RuleCodexUILogic
            o.TitleText=text();o.BodyText=text();o.CategoryText=text()
            o.RelatedButton={Entity={Enable=false}}
            o.TopicRecyclerEntity={RecycleScrollView={SetTotalCount=function(_,n) table.insert(totals,n) end}}
            o.CellBindings={};o.CellIndexes={};o.Topics={}
            o.SelectedKey='';o.ExpandedCategory='RULE'
            function o:SetTopicVisual() end
        ''')

    def test_sections_order_rules_first_then_sorted_enabled_data(self):
        self.lua.execute('''
            s=_RuleCodexCatalogLogic:GetSections()
            names={} for _,x in ipairs(s) do names[#names+1]=x.category..'='..#x.entries end
            names=table.concat(names,',')
            firstMonster=s[4].entries[1].key
        ''')
        self.assertEqual(self.lua.eval('names'),
                         'RULE=2,THEME=0,DUNGEON=0,MONSTER=2,EQUIPMENT=1,SKILL=1,ITEM=1,STATUS=0,EVENT=0')
        self.assertEqual(self.lua.eval('firstMonster'), 'MONSTER:m0')

    def test_header_toggles_one_expanded_category_and_skips_empty(self):
        self.lua.execute('''
            o:RebuildRows()
            before=#o.Topics
            monster=0 for i,r in ipairs(o.Topics) do if r.header and r.section.category=='MONSTER' then monster=i end end
            o:Select(monster)
            expanded=o.ExpandedCategory;after=#o.Topics
            o:Select(monster - 2)
            again=o.ExpandedCategory
        ''')
        # RULE expanded: 5 non-empty headers + 2 rule rows; MONSTER expanded: 5 headers + 2 monsters.
        self.assertEqual(self.lua.eval('before'), 7)
        self.assertEqual(self.lua.eval('expanded'), 'MONSTER')
        self.assertEqual(self.lua.eval('after'), 7)
        # The MONSTER header moved to row 2 once RULE folded; tapping it again folds everything.
        self.assertEqual(self.lua.eval('again'), '')
        self.assertEqual(self.lua.eval('#o.Topics'), 5)

    def test_data_body_blocks_and_rule_related_link(self):
        self.lua.execute('''
            o.ExpandedCategory='MONSTER';o:RebuildRows()
            o:Select(o:IndexOfKey('MONSTER:m1'))
            monsterBody=o.BodyText.Text;monsterCat=o.CategoryText.Text;related=o.RelatedButton.Entity.Enable
            o.ExpandedCategory='EQUIPMENT';o:RebuildRows();o:Select(o:IndexOfKey('EQUIPMENT:e1'))
            equipBody=o.BodyText.Text
            o.ExpandedCategory='SKILL';o:RebuildRows();o:Select(o:IndexOfKey('SKILL:s1'))
            skillBody=o.BodyText.Text
            o.ExpandedCategory='ITEM';o:RebuildRows();o:Select(o:IndexOfKey('ITEM:i1'))
            itemBody=o.BodyText.Text
            o.ExpandedCategory='RULE';o:RebuildRows();o:Select(o:IndexOfKey('COMBAT'))
            ruleRelated=o.RelatedButton.Entity.Enable
            o:OpenRelated()
            afterRelated=o.SelectedKey
        ''')
        self.assertEqual(self.lua.eval('monsterBody'), '<f.hp> : 160\n<f.theme> : <theme.forest>')
        self.assertEqual(self.lua.eval('monsterCat'), '<ui.autobattler.codex.category.monster>')
        self.assertFalse(self.lua.eval('related'))
        self.assertEqual(self.lua.eval('equipBody'),
                         '<f.days> : <day.1>·<day.3>\n\n<ui.autobattler.codex.fact.options>\n· effect A')
        self.assertEqual(self.lua.eval('skillBody'), 'skill s1 lv1')
        self.assertEqual(self.lua.eval('itemBody'), '<item.i1.desc>')
        self.assertTrue(self.lua.eval('ruleRelated'))
        self.assertEqual(self.lua.eval('afterRelated'), 'ESCAPE')


if __name__ == '__main__':
    unittest.main()
