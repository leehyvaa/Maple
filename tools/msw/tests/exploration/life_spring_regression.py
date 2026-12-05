"""Spring choice distribution, HP/status lifetime, later injuries and catalog/asset contracts."""
import csv
import json
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
def rows(name):
    with (DATA / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

class LifeSpringRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('DungeonEventLogic','ExplorationPartyHpDomainLogic','ExplorationResourceDeltaDomainLogic',
                     'AutoExplorationPartyIdentityLogic','HeadlessCombatDamageResolutionLogic','CombatFormulaLogic',
                     'SettlementRewardSupportLogic','SettlementRewardPolicyLogic','CombatElementKeyLogic'):
            self.h.load_class(name)
        self.h.load_class('HeadlessCombatUnitTargetLogic', {'BuildEventCombatStatuses'})
        self.h.load_class('HeadlessCombatEffectLogic', {'TickStatuses'})
        self.h.load_class('HeadlessCombatResultLogic', {'PushCue','IsEvidenceOnlyCue','IsPresentationOnlyCue'})
        self.h.load_class('DeterministicRandomLogic', {'HashV1'})
        self.h.load_class('DungeonContentRepositoryParseLogic', {'ValidateCanonicalOperations'})
        self.h.load_class('PlayerRunStateClientProjectionSupportLogic', {'BuildPlayerMemberHud'})
        self.lua = self.h.lua
        choice_rows = [r for r in rows('EventChoiceData') if r['eventId'] == 'evt_life_spring']
        choices = [dict(choiceId=r['choiceId'], actionId=r['actionId'],difficulty=r['difficulty'],
                        success=json.loads(r['successJson']),cost=json.loads(r['costJson']),
                        failure=json.loads(r['failureJson']),majorFailure=json.loads(r['majorFailureJson'])) for r in choice_rows]
        self.lua.globals().lifeChoices = self.lua.table_from(choices, recursive=True)
        self.lua.globals().combatFormulaValues = self.lua.table_from({r['ruleId']:float(r['numberValue']) for r in rows('CombatFormulaData')})
        lifecycle=next(r for r in rows('CharacterLifecycleRuleData') if r['enabled']=='true')
        self.lua.globals().lifeCycleValues=self.lua.table_from({k:float(v) for k,v in lifecycle.items() if k not in ('enabled','ruleSetId')})
        self.lua.execute('''
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function(_,key) return combatFormulaValues[key] end}
            local runtimeInteger=_CombatRuntimeCatalogLogic.GetInteger
            _CombatRuntimeCatalogLogic.GetInteger=function(self,key)
                if combatFormulaValues[key]~=nil then return combatFormulaValues[key] end
                return runtimeInteger(self,key)
            end
            _DungeonContentRepositoryLogic={GetEventDefinition=function() return {choices=lifeChoices} end}
            _DungeonExplorationRulesLogic={ApplyPartyHpDeltaBp=function(_,p,delta)
                return _ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,delta) end,
                HashDeterministic=function(_,seed,salt) return _DeterministicRandomLogic:HashV1(seed,salt) end}
            _AsyncSnapshotLogic={CopyValue=function(_,v) return copy(v) end}
            _FixedPointMathLogic={BasisPointsFull=function() return 10000 end,
                BasisPointsPerPercent=function() return 100 end}
        ''')

    def test_real_deterministic_branches_and_expiry(self):
        self.lua.execute((ROOT / 'tools/msw/fixtures/life_spring_cases.lua').read_text(encoding='utf-8'))

    def test_exact_70_30_boundary_and_failure_refresh_without_amplifying_immediate_hit(self):
        self.lua.execute('''
            local totals={success=0,failure=0}
            for roll=0,99 do
                _DungeonExplorationRulesLogic.HashDeterministic=function() return roll end
                local p={partyId='p',snapshots={{characterId='a',injurySeverity='HEAVY'}},
                    memberHpBp={schemaVersion=2,a=10000}}
                local r={seed=1,turn=0,elapsedTicks=20,playerPartyId='p'}
                local result=_DungeonEventLogic:ResolveActivity(r,p,{eventId='evt_life_spring'},true,lifeChoices[1])
                totals[result.success and 'success' or 'failure']=totals[result.success and 'success' or 'failure']+1
                assert(result.successChanceBp==7000)
                if roll>=70 then
                    assert(p.memberHpBp.a==7000 and p.eventEffects.TEMP_DAMAGE_TAKEN.valueBp==2000)
                    r.elapsedTicks=30
                    local again=_DungeonEventLogic:ResolveActivity(r,p,{eventId='evt_life_spring'},true,lifeChoices[1])
                    assert(not again.success and p.memberHpBp.a==4000)
                    assert(p.eventEffects.TEMP_DAMAGE_TAKEN.valueBp==2000 and p.eventEffects.TEMP_DAMAGE_TAKEN.expiresTick==80)
                end
            end
            assert(totals.success==70 and totals.failure==30)
        ''')

    def test_all_damage_types_dot_and_environment_healing_unchanged(self):
        self.lua.execute('''
            local target={id='a',alive=true,hp=1000,vulnerableBp=10000,statuses={}}
            local attacker={id='b',attack=100,magic=100,criticalBp=0}
            for _,kind in ipairs({'PHYSICAL','MAGICAL','TRUE'}) do
                local effect={damageType=kind,evolutionReflection=true,coefficientBp=10000}
                local base=_CombatFormulaLogic:ResolveDamage(attacker,target,effect,9999,9999).amount
                target.statuses.EVENT_TEMP_DAMAGE_TAKEN={id='TEMP_DAMAGE_TAKEN',valueBp=2000,eventSource=true,
                    tickInterval=0,expireTick=50,nextTick=50,amount=0}
                local defender=_HeadlessCombatDamageResolutionLogic:BuildDamageDefender(target,0)
                assert(_CombatFormulaLogic:ResolveDamage(attacker,defender,effect,9999,9999).amount==math.floor(base*1.2))
                target.statuses={}
            end
            target.statuses.EVENT_TEMP_DAMAGE_TAKEN={id='TEMP_DAMAGE_TAKEN',valueBp=2000,eventSource=true,
                tickInterval=0,expireTick=50,nextTick=50,amount=0}
            target.statuses.POISON={id='POISON',tickInterval=1,nextTick=1,expireTick=10,amount=100,sourceId='b'}
            _CombatManaStateLogic={OnDamage=function() end}
            _HeadlessCombatUnitTargetLogic.GetUnitById=function() return attacker end
            _HeadlessCombatEffectLogic:TickStatuses({target},{},1,{})
            assert(target.hp==880)
            local p={snapshots={{characterId='a'}},memberHpBp={schemaVersion=2,a=5000},eventEffectTick=10,
                eventEffects={TEMP_DAMAGE_TAKEN={valueBp=2000,expiresTick=60}}}
            assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,-1000).ok and p.memberHpBp.a==3800)
            assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,1000).ok and p.memberHpBp.a==4800)
        ''')

    def test_cure_survives_manual_auto_settlement_and_later_injury_is_retained(self):
        self.lua.execute('''
            _CharacterPersistencePolicyLogic={NormalizeOperationLedger=function() end,
                HasOperation=function(_,data,id) return data.applied==id end,
                MarkOperation=function(_,data,id) data.applied=id end}
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return lifeCycleValues end}
            _SettlementRewardSupportLogic.BuildFrozenInjuryCauseRules=function() return {} end
            for _,mode in ipairs({'manual','auto'}) do
                local p={partyId='p',snapshots={{characterId='a',injurySeverity='HEAVY'}},
                    memberHpBp={schemaVersion=2,a=2000}}
                local simulation={playerPartyId='p',parties={p=p},resolvedCombatInjuries={old={characterId='a',severity='HEAVY'}}}
                assert(_DungeonEventLogic:RecoverPartyFully(simulation,p).ok)
                local run={memberIds={'a'}}
                if mode=='manual' then run.manual=simulation else run.autoSimulation={run=simulation} end
                _SettlementRewardPolicyLogic.GetExplorationParty=function() return p end
                _SettlementRewardPolicyLogic.GetInjuryCauses=function() return {'NONE'} end
                local data={dataVersion=1,characters={{characterId='a',injury={severity='HEAVY'}},
                    {characterId='outside',injury={severity='HEAVY'}}}}
                local characters={CreateWorkingCopy=function() return copy(data) end,
                    ReplaceData=function(_,v) data=v end}
                local receipt={settlementId=mode,reportFacts={}}
                _SettlementRewardSupportLogic:SupportApplyInjuries(run,receipt,characters)
                assert(data.characters[1].injury.severity=='NONE' and data.characters[2].injury.severity=='HEAVY')
                simulation.resolvedCombatInjuries.new={characterId='a',severity='HEAVY',cause='MONSTER_DEFEAT'}
                receipt.settlementId=mode..'next'
                _SettlementRewardSupportLogic:SupportApplyInjuries(run,receipt,characters)
                assert(data.characters[1].injury.severity=='HEAVY')
                local version=data.dataVersion
                _SettlementRewardSupportLogic:SupportApplyInjuries(run,receipt,characters)
                assert(data.dataVersion==version)
            end
        ''')

    def test_data_asset_pool_and_source_contract(self):
        event=next(r for r in rows('EventData') if r['eventId']=='evt_life_spring')
        self.assertEqual(event['poolKind'],'COMMON')
        pools=rows('EventPoolData')
        self.assertEqual({r['dungeonId'] for r in pools if r['scope']=='COMMON'},
                         {r['dungeonId'] for r in pools if r['eventId']=='evt_life_spring'})
        art=next(r for r in rows('PresentationAssetData') if r['assetKey']=='EVENT.evt_life_spring.ILLUSTRATION')
        prompt=next(r for r in json.loads((ROOT/'GameCatalog/assets/events/prompts.json').read_text(encoding='utf-8')) if r['id']=='evt_life_spring')
        self.assertEqual(art['ruid'],prompt['ruid'])
        self.assertTrue((ROOT/'GameCatalog/assets/events'/prompt['image']).is_file())
        source=json.loads((ROOT/'master/events.json').read_text(encoding='utf-8'))
        self.assertTrue(any(r['id']=='evt_life_spring' for r in source['events']))

    def test_status_hud_and_invalid_outcome_mapping(self):
        self.lua.execute('''
            _AppearanceCodeLogic={EnsureCode=function() return 'x' end,Decode=function() return {} end}
            _AvatarEquipmentAppearanceLogic={BuildWithWeaponTemplate=function() return {} end,BuildWithEquipment=function() return {} end}
            local party={snapshots={{characterId='a',injurySeverity='NONE'}},eventEffectTick=10,
                eventEffects={TEMP_DAMAGE_TAKEN={valueBp=2000,expiresTick=60}}}
            local hp={{memberIndex=1,hpBp=7000,hpPercent=70}}
            local hud=_PlayerRunStateClientProjectionSupportLogic:BuildPlayerMemberHud(party,hp)
            -- Untargeted effects belong in the current common party strip, never duplicated per member.
            assert(hud.commonStatusRefs[1].statusId=='TEMP_DAMAGE_TAKEN' and hud.commonStatusRefs[1].remainingTicks==50)
            assert(#hud.rows[1].statusRefs==0)
            party.eventEffectTick=60
            hud=_PlayerRunStateClientProjectionSupportLogic:BuildPlayerMemberHud(party,hp)
            assert(#hud.commonStatusRefs==0 and #hud.rows[1].statusRefs==0)
            assert(_DungeonContentRepositoryParseLogic:ValidateCanonicalOperations(lifeChoices[1].success,{}))
            local invalid=copy(lifeChoices[1].success)
            invalid[1].outcomes['30']='UNKNOWN'
            assert(not _DungeonContentRepositoryParseLogic:ValidateCanonicalOperations(invalid,{}))
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
