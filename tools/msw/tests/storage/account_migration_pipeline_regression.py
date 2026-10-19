"""Account migration admits each domain in order and never advances past a failed domain."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AccountMigrationPipelineRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('AccountMigrationLogic')
        self.h.lua.execute('''
            Environment.IsMakerPlay=function()return false end
            _PersistenceDomainRegistryLogic.SquadsKey='Squads'
            _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun'
            _SkillProjectionDomainLogic={FoldLegacyCharacterFragmentBalances=function()return false end}
            _CharacterDataSupportLogic={ApplyStarterRosterRevision=function(_,data,profile)
                assert(profile=='fixture-owner')
                return {ok=true,changed=false}
            end, ApplyStarterStatsRevision=function()return {ok=true,changed=false}end}
            function migrationFixture(failureAt,changed)
                local calls,hydrated={},{}
                local keys={'Characters','Resources','Inventory','Squads','PendingJobs','ActiveRun'}
                local names={'CharacterDataComponent','PlayerResourceComponent','PlayerInventoryComponent',
                    'SquadDataComponent','PendingJobComponent','PlayerRunStateComponent'}
                local owner={components={},PlayerComponent={ProfileCode='fixture-owner'}}
                function owner:GetComponent(name)return self.components[name]end
                local payloads={}
                for index,key in ipairs(keys) do
                    local ownKey,ownIndex=key,index
                    local component={PayloadJson='old:'..key}
                    function component:Hydrate(value)
                        self.PayloadJson=value;hydrated[#hydrated+1]=ownKey
                    end
                    function component:GetData()return {owner=ownKey}end
                    function component:CreateWorkingCopy()return {characters={}}end
                    function component:ReplaceData(data)error('unrelated cleanup should be inert')end
                    function component:MigrateToCurrent(active,pending)
                        assert(#hydrated==#keys,'every component must hydrate before migration begins')
                        if ownKey=='Resources' then assert(active.owner=='ActiveRun' and pending.owner=='PendingJobs')end
                        calls[#calls+1]=ownKey
                        if ownIndex==failureAt then
                            return {ok=false,code=ownKey=='Characters' and 'CONTENT_REFERENCE_UNRESOLVED' or 'FUTURE_SCHEMA',
                                skillId=ownKey=='Characters' and 'old-skill' or nil}
                        end
                        if changed then self.PayloadJson='new:'..ownKey end
                        return {ok=true,changed=changed}
                    end
                    owner.components['script.'..names[index]]=component
                    payloads[key]='source:'..key
                end
                return owner,payloads,calls,keys,hydrated
            end
        ''')

    def test_first_failed_domain_stops_all_later_migration_and_returns_no_save_candidates(self):
        self.h.lua.execute('''
            for failed=1,6 do
                local owner,payloads,calls,keys=migrationFixture(failed,true)
                local source=_HttpService:JSONEncode(payloads)
                local result=_AccountMigrationLogic:MigrateDomainPayloads(owner,payloads)
                assert(not result.ok and result.changedCount==0 and result.values==nil and result.keys==nil)
                assert(#calls==failed,'failed migration must not invoke later domains')
                for index,key in ipairs(calls) do assert(key==keys[index])end
                assert(_HttpService:JSONEncode(payloads)==source,'input storage bytes are not migration scratch space')
                if failed==1 then assert(result.code=='CONTENT_REFERENCE_UNRESOLVED' and result.skillId=='old-skill')
                else assert(result.code=='DOMAIN_MIGRATION_FAILED')end
            end
        ''')

    def test_success_preserves_domain_order_owner_pins_and_collects_only_changed_payloads(self):
        self.h.lua.execute('''
            for _,changed in ipairs({false,true}) do
                local owner,payloads,calls,keys=migrationFixture(0,changed)
                local source=_HttpService:JSONEncode(payloads)
                local result=_AccountMigrationLogic:MigrateDomainPayloads(owner,payloads)
                assert(result.ok and result.code=='OK' and #calls==6)
                assert(_HttpService:JSONEncode(payloads)==source)
                assert(result.changedCount==(changed and 6 or 0))
                for index,key in ipairs(keys) do
                    assert(calls[index]==key)
                    if changed then assert(result.keys[index]==key and result.values[key]=='new:'..key)
                    else assert(result.values[key]==nil)end
                end
            end
            local owner,payloads,calls,keys,hydrated=migrationFixture(0,false)
            owner.components['script.SquadDataComponent']=nil
            local result=_AccountMigrationLogic:MigrateDomainPayloads(owner,payloads)
            assert(not result.ok and result.code=='MIGRATION_COMPONENT_MISSING' and #calls==0 and #hydrated==0)
        ''')

    def test_thrown_domain_error_is_identified_and_rethrown_without_save_candidates(self):
        self.h.lua.execute('''
            local owner,payloads,calls=migrationFixture(0,false)
            owner.components['script.PlayerInventoryComponent'].MigrateToCurrent=function()
                error('fixture conversion failure')
            end
            local executed,result=pcall(function()return _AccountMigrationLogic:MigrateDomainPayloads(owner,payloads)end)
            assert(not executed and string.find(result,'fixture conversion failure',1,true))
            assert(#calls==2,'later domain migration cannot run after exception')
            assert(security_error_logs[#security_error_logs]=='DE-PERSIST DOMAIN_MIGRATION_EXCEPTION key=Inventory errorType=string')
            for _,message in ipairs(security_error_logs)do assert(not string.find(message,'fixture conversion failure',1,true))end
        ''')

    def test_starter_revision_is_staged_in_characters_without_changing_inventory(self):
        self.h.lua.execute('''
            local owner,payloads,calls=migrationFixture(0,false)
            local character=owner.components['script.CharacterDataComponent']
            character.ReplaceData=function(self,data)
                assert(data.starterRosterRevision==1 and data.dataVersion==2)
                self.PayloadJson='starter-revised'
            end
            _CharacterDataSupportLogic.ApplyStarterRosterRevision=function(_,data,profile)
                assert(#calls==6 and profile=='fixture-owner')
                data.starterRosterRevision=1
                return {ok=true,changed=true}
            end
            local result=_AccountMigrationLogic:MigrateDomainPayloads(owner,payloads)
            assert(result.ok and result.changedCount==1 and result.keys[1]=='Characters')
            assert(result.values.Characters=='starter-revised' and result.values.Inventory==nil)
            assert(payloads.Characters=='source:Characters')
            _CharacterDataSupportLogic.ApplyStarterRosterRevision=function()
                return {ok=false,code='STARTER_ROSTER_CATALOG_INVALID',changed=false}
            end
            owner,payloads=migrationFixture(0,false)
            result=_AccountMigrationLogic:MigrateDomainPayloads(owner,payloads)
            assert(not result.ok and result.code=='STARTER_ROSTER_CATALOG_INVALID'
                and result.changedCount==0 and result.values==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
