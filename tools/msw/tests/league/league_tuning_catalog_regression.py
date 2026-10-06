"""League tuning preservation, required scalar bounds and cached conversion."""
import csv,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
EXPECTED={'ABILITY_POWER_SCALE':10,'SCHEDULE_CANDIDATES_PER_ROUND':24,'MATCH_HISTORY_RETAINED':8,'SEASON_HISTORY_RETAINED':6}
class LeagueTuningRegression(unittest.TestCase):
 def setUp(self):
  self.h=create_harness();self.lua=self.h.lua
  self.h.load_class('MasterDataValueLogic')
  self.catalog=self.h.load_class('LeagueCatalogLogic',{'LoadRules'})
  with (ROOT/'RootDesk/MyDesk/Data/Catalogs/LeagueRuleData.csv').open(encoding='utf-8-sig',newline='') as f:self.rows=list(csv.DictReader(f))
 def load(self,rows):
  data=self.lua.table_from({'GetRowCount':lambda _:len(rows),'GetCell':lambda _,i,k:rows[int(i)-1].get(k,'')})
  return self.catalog.LoadRules(self.catalog,data)
 def test_original_values_and_required_range(self):
  result=self.load(self.rows);self.assertTrue(result.ok)
  for key,value in EXPECTED.items():
   self.assertEqual(result.rules[key],value)
   self.assertFalse(self.load([r for r in self.rows if r['ruleKey']!=key]).ok)
   for bad in ('0','-1','1.5','10001'):
    self.assertFalse(self.load([dict(r,value=bad) if r['ruleKey']==key else r for r in self.rows]).ok)
 def test_power_scale_is_cached_and_retention_rules_are_distinct(self):
  self.lua.globals().leagueRules=self.load(self.rows).rules
  self.lua.execute('_LeagueCatalogLogic={GetRuleInteger=function(_,key)return leagueRules[key]end}')
  for n in ('LeagueTeamDomainLogic','LeagueScheduleDomainLogic','LeagueSeasonDomainLogic','PlayerLeagueComponent'):self.h.load_class(n)
  self.lua.execute('''
   assert(_LeagueTeamDomainLogic:AbilityToPower(7)==70)
   assert(_LeagueTeamDomainLogic:AbilityToPower(-1)==1)
   assert(_LeagueScheduleDomainLogic:GetTuningValue()==24)
   assert(_LeagueSeasonDomainLogic:GetTuningValue()==8)
   assert(_PlayerLeagueComponent:GetTuningValue()==6)
   _LeagueCatalogLogic.GetRuleInteger=function()error('cache miss')end
   assert(_LeagueTeamDomainLogic:AbilityToPower(8)==80)
  ''')
 def test_free_grant_and_paid_hold_limits_are_separate_and_validated(self):
  result=self.load(self.rows);self.assertTrue(result.ok)
  self.assertEqual(result.rules.TICKET_MAX,10)
  self.assertEqual(result.rules.TICKET_HOLD_MAX,20)
  self.assertEqual(result.rules.TICKET_RECHARGE_AMOUNT,5)
  self.assertFalse(self.load([r for r in self.rows if r['ruleKey']!='TICKET_HOLD_MAX']).ok)
  for bad in ('0','9','19.5'):
   self.assertFalse(self.load([dict(r,value=bad) if r['ruleKey']=='TICKET_HOLD_MAX' else r for r in self.rows]).ok)
if __name__=='__main__':unittest.main(verbosity=2)
