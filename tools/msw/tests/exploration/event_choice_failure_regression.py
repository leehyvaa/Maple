"""Actual event producer/consumer bodies; catalog, reward preview and cooldown are isolated ports.

This host Lua test does not exercise Maker, transport or live storage.
"""
import sys
import unittest
from pathlib import Path

from lupa.lua54 import LuaRuntime

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class EventChoiceFailureRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        sources = {
            'Exploration/Domain/DungeonEventLogic': {'ResolveActivity', 'ValidateChoiceCosts'},
            'Exploration/Domain/ManualExplorationActivityDomainLogic': {'ResolveEventActivity'},
        }
        for relative, selected in sources.items():
            path = ROOT / 'RootDesk/MyDesk' / (relative + '.mlua')
            obj = self.lua.table()
            self.lua.globals()['_' + path.stem] = obj
            for name, params, body in method_bodies(path.read_text(encoding='utf-8-sig')):
                if name in selected:
                    names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                    obj[name] = self.lua.eval('function(self, ' + ', '.join(names) + ')\n'
                        + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            function log() end
            function log_error() end
            function log_warning() end
            function copy(value)
                if type(value)~='table' then return value end
                local result={} for key,item in pairs(value) do result[key]=copy(item) end return result
            end
            _MasterDataValueLogic={CopyValue=function(_,value) return copy(value) end}
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                local values={MANUAL_PARTY_PERCENT_CAP=100,MANUAL_BP_FULL=10000,
                    MANUAL_EVENT_INVESTIGATE_TRACE_GAIN=2}
                assert(values[key]~=nil,key);return values[key] end}
            definition=nil; effects=0; cooldowns=0
            _DungeonContentRepositoryLogic={GetEventDefinition=function()return definition end}
            _ManualRewardSummaryDomainLogic={CaptureParty=function(_,p)return copy(p) end,
                TryBuildImmediateCandidate=function()return {ok=true} end}
            _ManualExplorationActivityDomainLogic.GetObstacleRewardPenaltyBp=function()return 0 end
            _ManualExplorationNodeFunctionLedgerSupportLogic={SupportStartEventCooldown=function()
                cooldowns=cooldowns+1 end}
            _DungeonExplorationRulesLogic={ShouldActivateHiddenBoss=function()return false end}
            _DungeonEventLogic.ApplyCanonicalOperations=function(_,run,p,activity,ops)
                for _,op in ipairs(ops) do p.recoveredResources.gold=p.recoveredResources.gold+op.value;effects=effects+1 end
                return {ok=true} end
            activity={kind='EVENT',eventId='saved-event',nodeId='node-1',savedMarker='retain-me'}
            party={partyId='p',trace=7,resourceScore=0,supply=20,recoveredResources={gold=31},pendingActivity=activity}
            run={seed=5,turn=9,nodeStates={['node-1']={uses=2}},parties={p=party}}
            function resolve(choice)
                return _ManualExplorationActivityDomainLogic:ResolveEventActivity(run,party,choice)
            end
        ''')

    def test_missing_choice_cannot_consume_saved_event_or_start_cooldown(self):
        self.lua.execute('''
            local result=resolve('CHOICE_1')
            assert(result.ok==false and result.code=='EVENT_CHOICE_MISSING')
            assert(party.pendingActivity.kind=='EVENT' and party.pendingActivity.savedMarker=='retain-me')
            assert(party.trace==7 and party.supply==20 and party.recoveredResources.gold==31)
            assert(run.turn==9 and run.nodeStates['node-1'].uses==2 and cooldowns==0 and effects==0)
            assert(#(run.eventHistory.rows or {})==0)
        ''')

    def test_catalog_recovery_retries_same_saved_activity_once(self):
        self.lua.execute('''
            assert(resolve('CHOICE_1').ok==false)
            definition={choices={{choiceId='restored-choice',difficulty='NONE',success={{value=4}}}}}
            local result=resolve('CHOICE_1')
            assert(result.ok and party.pendingActivity.kind=='NONE')
            assert(party.recoveredResources.gold==35 and party.trace==9 and cooldowns==1 and effects==1)
            local retry=resolve('CHOICE_1')
            assert(not retry.ok and retry.code=='EVENT_NOT_PENDING')
            assert(party.recoveredResources.gold==35 and cooldowns==1 and effects==1)
        ''')

    def test_frozen_choice_and_pass_remain_independent_of_catalog_availability(self):
        self.lua.execute('''
            party.pendingActivity.choice={choiceId='frozen',difficulty='NONE',success={{value=6}}}
            assert(resolve('CHOICE_1').ok and party.recoveredResources.gold==37)
            party.pendingActivity=copy(activity);party.pendingActivity.choice=nil
            local result=resolve('PASS')
            assert(result.ok and result.resolution.passed and effects==1 and cooldowns==2)
        ''')

    def test_incomplete_resolution_cannot_clear_pending_activity(self):
        self.lua.execute('''
            for _,kind in ipairs({'nil','table'}) do
                _DungeonEventLogic.ResolveActivity=function()return kind=='table' and {} or nil end
                local result=resolve('CHOICE_1')
                assert(result.ok==false and result.code=='EVENT_RESOLUTION_INVALID')
                assert(party.pendingActivity.kind=='EVENT' and party.trace==7 and cooldowns==0)
            end
        ''')

    def test_legacy_completed_rows_are_preserved_without_new_status_defaults(self):
        self.lua.execute('''
            local old={schemaVersion=1,eventId='legacy-event',success=false,summaryCode='EVENT_FAILURE',reward={gold=7}}
            run.eventHistory={schemaVersion=2,consumed={schemaVersion=1},rows={old}}
            local result=resolve('PASS')
            assert(result.ok and result.resolution.ok and result.resolution.passed)
            assert(run.eventHistory.rows[1]==old and old.ok==nil and old.code==nil)
            assert(old.success==false and old.reward.gold==7 and #run.eventHistory.rows==2)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
