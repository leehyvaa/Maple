"""Lexical partial-write primitive only; aggregate admission/integration is tested separately."""
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness


class ItemOverlayRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        self.h.load_class('PersistenceRecordShapeCodecLogic')
        self.h.load_class('PersistenceItemOverlayLogic')
        self.lua.execute('''
            _DataStorageService=setmetatable({},{__index=function()error('unexpected storage access')end})
            overlay=_PersistenceItemOverlayLogic
            policy={mutablePaths={['/dataVersion']=true,['/characters/*/level']=true,
                ['/characters/*/pendingChoice']=true},collections={['/characters']={kind=1,identity='characterId',
                protectedIds={bad=true},allowRemove=false,allowInsert=false}}}
            bad=' { "characterId" : "bad", "level":-1, "unknown":{"x":null,"a":[],"o":{},"n":9007199254740993} } '
            -- Leading/trailing separators are collection syntax; the protected object's own bytes remain exact.
            bad=string.match(bad,'^%s*(.-)%s*$')
            raw='{"schemaVersion":2,"dataVersion":1,"unknownRoot":{"precise":1.234567890123456789},"characters":['..
                '{"characterId":"good","level":1e0,"unknownRow":{"n":null,"e":[]}},'..bad..']}'
            view='{"schemaVersion":2,"dataVersion":1,"unknownRoot":{"precise":1.2345678901234567},'..
                '"characters":[{"characterId":"good","level":1,"unknownRow":{}}]}'
        ''')

    def test_normal_item_change_preserves_protected_subtree_and_unknown_lexemes(self):
        self.lua.execute('''
            local nextRaw=string.gsub(view,'"level":1','"level":2')
            nextRaw=string.gsub(nextRaw,'"dataVersion":1','"dataVersion":2')
            local result=overlay:Merge(raw,view,nextRaw,policy)
            assert(result.ok and result.changed)
            assert(string.find(result.value,bad,1,true)~=nil)
            assert(string.find(result.value,'"precise":1.234567890123456789',1,true)~=nil)
            assert(string.find(result.value,'"unknownRow":{"n":null,"e":[]}',1,true)~=nil)
            local data=_HttpService:JSONDecode(result.value)
            assert(data.characters[1].level==2 and data.characters[2].level==-1 and data.dataVersion==2)
        ''')

    def test_no_change_returns_exact_whole_source(self):
        self.lua.execute('''
            local result=overlay:Merge(raw,view,view,policy)
            assert(result.ok and not result.changed and result.value==raw)
        ''')

    def test_protected_replacement_id_reuse_unknown_edits_and_unreviewed_removal_reject(self):
        self.lua.execute('''
            local badChanged=string.gsub(bad,'"level":%-1','"level":0')
            local proposed=string.gsub(view,'%]%}$',','..badChanged..']}')
            assert(not overlay:Merge(raw,view,proposed,policy).ok)
            assert(not overlay:Merge(raw,view,string.gsub(view,'"good"','"bad"'),policy).ok)
            assert(not overlay:Merge(raw,view,string.gsub(view,'"precise":1.2345678901234567','"precise":0'),policy).ok)
            assert(not overlay:Merge(raw,view,'{"schemaVersion":2,"dataVersion":2,"characters":[]}',policy).ok)
        ''')

    def test_full_raw_snapshot_restore_keeps_protected_row_without_exposing_it(self):
        self.lua.execute('''
            local nextRaw=string.gsub(view,'"level":1','"level":2')
            local changed=overlay:Merge(raw,view,nextRaw,policy);assert(changed.ok)
            local restored=overlay:Merge(changed.value,nextRaw,raw,policy)
            assert(restored.ok and string.find(restored.value,bad,1,true)~=nil)
            assert(_HttpService:JSONDecode(restored.value).characters[1].level==1)
        ''')

    def test_duplicate_json_keys_or_collection_identity_is_not_partial_writeable(self):
        self.lua.execute('''
            assert(not overlay:Parse([=[ {"x":1,"\\u0078":2} ]=]).ok)
            local duplicated=string.gsub(raw,'"bad"','"good"')
            local proposed=string.gsub(view,'"level":1','"level":2')
            assert(not overlay:Merge(duplicated,view,proposed,policy).ok)
        ''')

    def test_map_collection_retains_bad_value_and_only_reviewed_good_leaf_changes(self):
        self.lua.execute('''
            local source='{"items":{"schemaVersion":1,"good":{"power":1},"bad":{ "power":-1,"raw":null }}}'
            local before='{"items":{"schemaVersion":1,"good":{"power":1}}}'
            local after='{"items":{"schemaVersion":1,"good":{"power":2}}}'
            local rules={mutablePaths={['/items/*/power']=true},collections={['/items']={kind=2,protectedIds={bad=true}}}}
            local result=overlay:Merge(source,before,after,rules)
            assert(result.ok and string.find(result.value,'{ "power":-1,"raw":null }',1,true)~=nil)
            assert(_HttpService:JSONDecode(result.value).items.good.power==2)
        ''')

    def test_unknown_field_name_cannot_spoof_reviewed_path_or_wildcard(self):
        self.lua.execute('''
            local source='{"characters/*/level":1,"items":{"*":{"power":1}}}'
            local rules={mutablePaths={['/characters/*/level']=true,['/items/*/power']=true}}
            assert(not overlay:Merge(source,source,string.gsub(source,':1',':2'),rules).ok)
            assert(overlay:ChildPath('','characters/*/level')=='/characters~1~2~1level')
        ''')

    def test_unknown_field_omission_is_preserved_but_parent_delete_is_rejected(self):
        self.lua.execute('''
            local source='{"known":{"future":{ "n":null },"level":1}}'
            local rules={mutablePaths={['/known/level']=true,['/known']=true},preservePaths={['/known/future']=true}}
            local result=overlay:Merge(source,source,'{"known":{"level":2}}',rules)
            assert(result.ok and string.find(result.value,'{ "n":null }',1,true)~=nil)
            assert(not overlay:Merge(source,source,'{}',rules).ok)
            assert(not overlay:Merge(source,source,'{"known":{"future":{},"level":2}}',rules).ok)
        ''')

    def test_hidden_owner_receipt_evidence_survives_normal_retention_pruning(self):
        self.lua.execute('''
            local source='{"appliedOps":{"schemaVersion":1,"old":true},"order":["old"]}'
            local proposed='{"appliedOps":{"schemaVersion":1,"new":true},"order":["new"]}'
            local rules={collections={['/appliedOps']={kind=2,retainedIds={old=true},allowInsert=true}},
                retainedSequences={['/order']=true}}
            local result=overlay:Merge(source,source,proposed,rules)
            assert(result.ok)
            local data=_HttpService:JSONDecode(result.value)
            assert(data.appliedOps.old and data.appliedOps.new and data.order[1]=='old' and data.order[2]=='new')
            assert(not overlay:Merge(source,source,string.gsub(source,'true','false'),rules).ok)
        ''')

    def test_stale_raw_revision_or_generation_never_rebases_an_existing_draft(self):
        self.lua.execute('''
            local state={sourceRaw=raw,viewRaw=view,revision=1}
            local draft=overlay:CreateDraft(state,3)
            draft.characters[1].level=2
            local proposed=_HttpService:JSONEncode(draft)
            assert(overlay:HasCurrentDraft(state,proposed,3))
            assert(not overlay:HasCurrentDraft(state,proposed,4))
            state.revision=2;assert(not overlay:HasCurrentDraft(state,proposed,3))
            state.revision=1;state.sourceRaw=raw..' ';assert(not overlay:HasCurrentDraft(state,proposed,3))
            state.sourceRaw=raw
            local forged=_HttpService:JSONDecode(proposed);forged.characters[1].level=9
            assert(not overlay:HasCurrentDraft(state,_HttpService:JSONEncode(forged),3))
            assert(state.sourceRaw==raw and state.viewRaw==view)
        ''')

    def test_capacity_counts_hidden_ownership_without_serializing_metadata(self):
        self.h.load_class('CharacterMetaDomainLogic',{'CountActiveCharacters','ValidateRosterCapacityData'})
        self.lua.execute('''
            _CharacterGenerationCatalogLogic={GetRosterBaseCapacity=function()return 3 end,
                GetRosterMaxExtraSlots=function()return 0 end}
            local data={characters={{characterId='good',retired=false}},characterMeta={rosterBaseCapacity=3}}
            local before=_HttpService:JSONEncode(data)
            assert(_CharacterMetaDomainLogic:CountActiveCharacters(data)==1)
            overlay:RegisterViewFacts(data,{Characters=2})
            assert(_CharacterMetaDomainLogic:CountActiveCharacters(data)==3)
            local result=_CharacterMetaDomainLogic:ValidateRosterCapacityData(data,1)
            assert(not result.ok and result.code=='ROSTER_CAPACITY_FULL' and result.current==3)
            assert(_HttpService:JSONEncode(data)==before)
            assert(_CharacterMetaDomainLogic:CountActiveCharacters({characters={}})==0)
        ''')


if __name__=='__main__':unittest.main(verbosity=2)
