"""Authored awakening weights, atomic use and released-format replay; no Maker or live DB."""
import json
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import awakening_potential_band_regression as band_fixture

ROOT = band_fixture.ROOT


class AwakeningStatGain(unittest.TestCase):
    def setUp(self):
        fixture = band_fixture.AwakeningPotentialBands()
        fixture.setUp()
        self.h, self.lua = fixture.h, fixture.lua
        self.lua.execute('''
            policyRules=_GrowthPolicyRulesLogic
            function member()
                reset(79)
                character.level=50;character.promotion=4;character.ability=79
                character.stats={str=20,agi=13,int=15,vit=14,sense=10,luck=7}
                character.growthPolicy={kind='OFFENSE'}
                character.instructorId='teacher'
                lifecycle.instructors.teacher={grade='LEGEND',tendency='str',assignedCharacterId=character.characterId}
                return character
            end
            function weights(ch,stat,bonus)
                local policy=policyRules:ResolvePolicyWithRules(ch,ch.growthPolicy.kind,
                    (ch.equipmentBonuses or {}).attackType or '',growthRules)
                return policyRules:BuildAwakeningWeightsWithRules(ch.stats,policy,stat,bonus,growthRules)
            end
            function sum(values)
                local result=0
                for _,key in ipairs(growthRules.statKeys)do result=result+(values[key] or 0)end
                return result
            end
            function close(a,b)assert(math.abs(a-b)<0.00000001,tostring(a)..' ~= '..tostring(b))end
            function same(a,b)
                if type(a)~=type(b)then return false end
                if type(a)~='table'then return a==b end
                for k,v in pairs(a)do if not same(v,b[k])then return false end end
                for k in pairs(b)do if a[k]==nil then return false end end
                return true
            end
        ''')

    def application(self):
        self.h.load_class('CharacterDataComponent', {'CreateWorkingCopy', 'ReplaceData', 'RestorePayload'})
        self.h.load_class('SkillEquipmentApplicationLogic', {'UseAwakeningStone'})
        self.h.load_class('GrowthApplicationLogic', {'AttachEquipmentContext'})
        self.h.load_class('SkillProjectionDomainLogic', {'AttachAwakeningResult'})
        self.h.load_class('PersistenceUnitOfWorkLogic')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CharacterLifecycleRuleData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            self.lua.globals().current_potential_cap = next(
                int(row['promotionPotentialCap']) for row in csv.DictReader(stream)
                if row['enabled'] == 'true')
        self.lua.execute('''
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function()
                return {promotionPotentialCap=current_potential_cap}end}
            member()
            characters=_CharacterDataComponent
            characters:ReplaceData({schemaVersion=2,dataVersion=31,characters={character},
                appliedOps={['old-paid']=true},unknownFutureField={keep='original'}})
            pending={PayloadJson=_HttpService:JSONEncode({schemaVersion=2,dataVersion=20,lifecycle=lifecycle,
                jobs={promotion={state='RUNNING',completeAtUtcMs=2000000}},
                marketReleaseOutbox={schemaVersion=1,entries={['old-market']='pending'}}})}
            pending.GetData=function(self)return _HttpService:JSONDecode(self.PayloadJson)end
            inventory.GetEquippedStatBonuses=function()return {str=999}end
            equippedAttackType='PHYSICAL'
            inventory.GetEquippedCombatBonuses=function()return {attackType=equippedAttackType}end
            _PersistenceHooksLogic.SaveCoordinatorState=function()return {present=true,writeInProgress=false}end
            _SkillProjectionDomainLogic.AttachMasteryRefundResult=function(_,raw)return raw end
            saves,saveFails=0,false
            manager={LoadComplete=true,LoadSucceeded=true,MarkDomainsDirty=function()end,
                BuildClientSnapshotJson=function()return characters.PayloadJson end,
                SaveDomainsAtomicAndWait=function(_,keys,reason)
                    saves=saves+1
                    assert(reason=='AWAKENING_STONE_USE' and #keys==2)
                    local found={};for _,key in ipairs(keys)do found[key]=true end
                    assert(found.Characters and found.Inventory)
                    return not saveFails
                end}
            components={['script.CharacterDataComponent']=characters,['script.PlayerInventoryComponent']=inventory,
                ['script.PendingJobComponent']=pending,['script.PlayerDBManagerComponent']=manager}
            owner={GetComponent=function(_,name)return components[name]end}
            function request(id,version,tier)
                return _SkillEquipmentApplicationLogic:UseAwakeningStone(owner,'released-member',tier or 'RARE',version or 7,id)
            end
        ''')

    def test_uncapped_expected_growth_matches_agreed_distribution(self):
        self.lua.execute('''
            local ch=member()
            local w=weights(ch,'str',40)
            close(w.str,1.65);close(w.agi,0.1875);close(w.vit,0.1875)
            close(w.int,0.125);close(w.sense,0.125);close(w.luck,0.125)
            close(sum(w),2.4);close(w.str/sum(w),0.6875)
            for _,grade in pairs(growthGrades)do
                local bonus=grade.instructorBonusPercent
                local teacher=weights(ch,'vit',bonus)
                close(teacher.str,1.25);close(teacher.vit,0.1875+bonus/100)
                close(sum(teacher),2+bonus/100)
            end
            for kind in pairs(growthRules.presets)do
                ch.growthPolicy.kind=kind
                close(sum(weights(ch,'',0)),2)
            end
        ''')

    def test_current_weapon_healing_and_custom_policy_choose_the_same_growth_rules(self):
        self.lua.execute('''
            local ch=member();ch.instructorId='';randomValue=0
            ch.equipmentBonuses={attackType='MAGIC'}
            local magic=weights(ch,'',0);close(magic.int,1.25);close(magic.str,0.125)
            ch.equipmentBonuses.attackType='PHYSICAL';ch.skillSlots={slot1='fixture_heal'}
            local healer=weights(ch,'',0);close(healer.int,1.25);close(healer.luck,0.1875)
            ch.growthPolicy={kind='CUSTOM',primary={'sense'},secondary={'vit','luck'}}
            local custom=weights(ch,'',0);close(custom.sense,1.25);close(custom.vit,0.1875)
            ch.growthPolicy.primary={'unknown'}
            assert(_GrowthLogic:RollAwakeningStat(ch,lifecycle)=='')
        ''')

    def test_real_caps_remove_only_the_finished_stats_without_redistributing_their_growth_bonus(self):
        self.lua.execute('''
            local ch=member();local original=weights(ch,'str',40)
            ch.stats.str=25;local capped=weights(ch,'str',40)
            assert(capped.str==0)
            for _,key in ipairs(growthRules.statKeys)do if key~='str' then close(capped[key],original[key])end end
            close(sum(capped),0.75);close(capped.agi/sum(capped),0.25)
            for _,key in ipairs(growthRules.statKeys)do ch.stats[key]=25 end
            ch.stats.luck=24
            for _,roll in ipairs({0,0.1,0.5,0.999999999999})do
                randomValue=roll;assert(_GrowthLogic:RollAwakeningStat(ch,lifecycle)=='luck')
            end
            ch.stats.luck=25
            assert(_GrowthLogic:RollAwakeningStat(ch,lifecycle)=='')
        ''')

    def test_uniform_draw_intervals_have_the_expected_mass_and_always_one_winner(self):
        self.lua.execute('''
            local w=weights(member(),'str',40);local counts={}
            for i=0,9599 do
                local key=policyRules:SelectAwakeningStatWithRules(w,(i+0.5)/9600,growthRules)
                assert(key~='');counts[key]=(counts[key] or 0)+1
            end
            assert(counts.str==6600 and counts.agi==750 and counts.vit==750)
            assert(counts.int==500 and counts.sense==500 and counts.luck==500)
        ''')

    def test_level_one_and_fifty_both_gain_one_stat_and_potential_without_touching_level_or_skills(self):
        self.lua.execute('''
            for _,level in ipairs({1,50})do
                local ch=member();ch.level=level;randomValue=0
                local before=_HttpService:JSONEncode(ch)
                local result=inventory:UseAwakeningStone(ch,'RARE',7,'fresh-use',lifecycle)
                assert(result.ok and result.gainedStat=='str' and result.ability==80)
                assert(ch.potential==80 and sum(ch.stats)==80 and ch.stats.str==21 and ch.level==level)
                local previous=_HttpService:JSONDecode(before)
                previous.potential=80;previous.ability=80;previous.stats.str=21
                assert(same(previous,ch))
                assert(inventory:GetData().stackables.awakening_stone_low==2)
            end
        ''')

    def test_invalid_growth_or_instructor_and_no_eligible_stat_do_not_consume(self):
        self.lua.execute('''
            for _,bad in ipairs({'STATS','POLICY','TEACHER','GRADE','FULL'})do
                local ch=member()
                if bad=='STATS' then ch.stats=nil
                elseif bad=='POLICY' then ch.growthPolicy={kind='CUSTOM'}
                elseif bad=='TEACHER' then ch.instructorId='missing'
                elseif bad=='GRADE' then lifecycle.instructors.teacher.grade='unknown'
                else for _,key in ipairs(growthRules.statKeys)do ch.stats[key]=25 end end
                local invBefore=inventory.PayloadJson;local chBefore=_HttpService:JSONEncode(ch)
                local result=inventory:UseAwakeningStone(ch,'RARE',7,'denied',lifecycle)
                assert(not result.ok and not result.mutated)
                assert(inventory.PayloadJson==invBefore and _HttpService:JSONEncode(ch)==chBefore)
            end
        ''')

    def test_rejected_stock_version_and_band_requests_never_draw_randomness(self):
        self.lua.execute('''
            for _,bad in ipairs({'STOCK','VERSION','BAND'})do
                local ch=member();randomCalls=0
                if bad=='STOCK' then local d=inventory:GetData();d.stackables.awakening_stone_low=0
                    inventory:Hydrate(_HttpService:JSONEncode(d))end
                local before=inventory.PayloadJson
                local result=inventory:UseAwakeningStone(ch,bad=='BAND' and 'LEGENDARY' or 'RARE',
                    bad=='VERSION' and 1 or 7,'denied',lifecycle)
                assert(not result.ok and randomCalls==0 and inventory.PayloadJson==before)
                assert(ch.ability==79 and ch.potential==79)
            end
        ''')

    def test_application_uses_current_equipment_and_preserves_pending_jobs_and_context(self):
        self.application()
        self.lua.execute('''
            local oldPending=pending.PayloadJson
            local data=characters:CreateWorkingCopy();local ch=data.characters[1]
            ch.instructorId='';ch.equipmentBonuses={oldMarker='preserve'}
            characters:ReplaceData(data);equippedAttackType='MAGIC';randomValue=0.4
            assert(request('fresh').ok)
            local saved=characters:CreateWorkingCopy();ch=saved.characters[1]
            assert(ch.stats.int==16 and ch.ability==80 and ch.potential==80)
            assert(ch.equipmentBonuses.oldMarker=='preserve' and ch.equipmentBonuses.str==nil)
            assert(saved.dataVersion==32 and saved.appliedOps['old-paid'])
            assert(saved.unknownFutureField.keep=='original' and pending.PayloadJson==oldPending and saves==1)
        ''')

    def test_atomic_save_failure_restores_both_aggregates_then_retry_and_reload_replay_once(self):
        self.application()
        self.lua.execute('''
            local beforeChars,beforeInv=characters.PayloadJson,inventory.PayloadJson
            saveFails=true
            local failed=request('retry');assert(not failed.ok and failed.code=='SAVE_FAILED')
            assert(characters.PayloadJson==beforeChars and inventory.PayloadJson==beforeInv)
            saveFails=false;assert(request('retry').ok)
            local savedChars,savedInv=characters.PayloadJson,inventory.PayloadJson
            characters:RestorePayload(savedChars);inventory:Hydrate(savedInv)
            randomCalls=0
            assert(request('retry').ok)
            assert(randomCalls==0 and saves==2)
            assert(characters.PayloadJson==savedChars and inventory.PayloadJson==savedInv)
        ''')

    def test_unloaded_lifecycle_character_or_inventory_fails_without_spending(self):
        self.application()
        self.lua.execute('''
            local beforeChars,beforeInv=characters.PayloadJson,inventory.PayloadJson
            local old=pending.GetData;pending.GetData=function()return nil end
            assert(request('missing').code=='LOAD_NOT_READY');pending.GetData=old
            old=characters.CreateWorkingCopy;characters.CreateWorkingCopy=function()return nil end
            assert(request('missing').code=='LOAD_NOT_READY');characters.CreateWorkingCopy=old
            old=inventory.CreateWorkingCopy;inventory.CreateWorkingCopy=function()return nil end
            assert(request('missing').code=='LOAD_NOT_READY');inventory.CreateWorkingCopy=old
            components['script.PendingJobComponent']=nil
            assert(request('missing').code=='DOMAIN_MISSING')
            assert(saves==0 and characters.PayloadJson==beforeChars and inventory.PayloadJson==beforeInv)
        ''')

    def test_old_potential_only_receipt_does_not_retroactively_grant_a_stat(self):
        self.application()
        self.lua.execute('''
            local d=inventory:GetData();d.appliedOps['old-use']=true
            inventory:Hydrate(_HttpService:JSONEncode(d))
            local beforeChars,beforeInv=characters.PayloadJson,inventory.PayloadJson
            randomCalls=0
            assert(request('old-use',1,'LEGENDARY').ok)
            assert(randomCalls==0 and saves==0)
            assert(characters.PayloadJson==beforeChars and inventory.PayloadJson==beforeInv)
        ''')

    def test_before_after_presentation_exists_only_on_a_new_success_response(self):
        self.application()
        self.lua.execute('''
            randomValue=0
            local response=request('shown')
            local payload=_HttpService:JSONDecode(response.payloadJson)
            assert(payload.awakeningResult.previousStats.str==20 and payload.awakeningResult.stats.str==21)
            assert(payload.awakeningResult.characterId=='released-member')
            assert(characters:CreateWorkingCopy().awakeningResult==nil and inventory:GetData().awakeningResult==nil)
            local repeated=request('shown')
            assert(_HttpService:JSONDecode(repeated.payloadJson).awakeningResult==nil)
        ''')

    def test_released_character_codecs_keep_pending_choices_and_receipts_through_use_and_reload(self):
        self.application()
        def dataset(_, name):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
                rows = list(csv.DictReader(f))
            return self.lua.table_from({'GetRowCount': lambda _: len(rows),
                'GetCell': lambda _, i, key: rows[i-1].get(key, '')})
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': dataset})
        self.h.load_class('MasterDataValueLogic')
        for name in ('PersistencePayloadCodecLogic', 'PersistenceTextKeyCodecLogic', 'PersistenceCodecAliasCatalogLogic'):
            self.h.load_class(name)
        legacy = json.loads((ROOT / 'tools/msw/fixtures/level_up_skill_choice_legacy.json').read_text(encoding='utf-8'))
        self.lua.globals().legacyRaw = json.dumps(legacy)
        self.lua.execute('''
            for _,codecId in ipairs({'CHARACTERS_TEXT_KEYS_2','CHARACTERS_TEXT_KEYS_3'})do
                member()
                local old=_HttpService:JSONDecode(legacyRaw)
                character.pendingLevelUps=old.characters[1].pendingLevelUps
                old.characters[1]=character
                local pendingBefore=copy(character.pendingLevelUps)
                local current={codecId='CHARACTERS_TEXT_KEYS_3',schemaVersion=2}
                local wire=_PersistenceTextKeyCodecLogic:EncodePayload(_HttpService:JSONEncode(old),{codecId=codecId,schemaVersion=2})
                assert(wire.ok,wire.code)
                local decoded=_PersistencePayloadCodecLogic:DecodePayload(wire.storedJson,current)
                assert(decoded.ok);characters:RestorePayload(decoded.logicalJson)
                assert(request('codec-'..codecId).ok)
                local saved=_PersistencePayloadCodecLogic:EncodePayload(characters.PayloadJson,current)
                assert(saved.ok)
                local reloaded=_PersistencePayloadCodecLogic:DecodePayload(saved.storedJson,current)
                assert(reloaded.ok)
                local after=_HttpService:JSONDecode(reloaded.logicalJson)
                assert(after.characters[1].ability==80 and after.characters[1].potential==80)
                assert(same(after.characters[1].pendingLevelUps,pendingBefore))
                assert(after.appliedOps['paid-receipt-preserved'] and after.pendingJobs['training-preserved'].state=='RUNNING')
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
