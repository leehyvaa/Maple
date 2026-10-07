"""Container routing is an explicit caller choice, independent of storage availability."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SharedStorageBatchScopeRegression(unittest.TestCase):
    def test_archive_lookup_matches_the_record_identity_owner_and_release_operation(self):
        h = create_harness()
        h.lua.execute('''
            Environment.IsPublishedPlay=function()return true end
            local market=_TransferMarketStorageLogic
            market.StorageName='shared-archive';market.StateKey='state';market.MaxCasRetries=3
            local record=nil
            local port={GetAndWait=function()return 0,_HttpService:JSONEncode(record)end}
            _DataStorageService={GetGlobalDataStorage=function()return port end,GetUserDataStorage=function()return port end}
            local cases={
                {'','retired:released-listing',{listingId='foreign-listing',state='DELETED',sellerProfileCode='released-profile'}},
                {'released-profile','mr:original-op',{listingId='released-listing',state='DELETED',
                    sellerProfileCode='foreign-profile',operations={'release:released-profile:original-op'}}},
                {'released-profile','mr:original-op',{listingId='released-listing',state='DELETED',
                    sellerProfileCode='released-profile',operations={'release:released-profile:other-op'}}}}
            for _,case in ipairs(cases) do
                record=case[3]
                local before=_HttpService:JSONEncode(record)
                local result=market:ReadRetiredRecord(case[1],case[2])
                assert(not result.ok and result.code=='MARKET_ARCHIVE_INVALID',
                    'lookup location alone cannot prove the immutable receipt belongs to this claim')
                assert(_HttpService:JSONEncode(record)==before)
            end
        ''')

    def test_unavailable_global_archive_read_never_uses_foreign_receipt_evidence(self):
        h = create_harness()
        h.lua.execute('''
            Environment.IsPublishedPlay=function()return true end
            local market=_TransferMarketStorageLogic
            market.StorageName='shared-archive';market.StateKey='state';market.MaxCasRetries=3
            local userCalls=0
            _DataStorageService={GetGlobalDataStorage=function()return nil end,
                GetUserDataStorage=function(_,profile)
                    userCalls=userCalls+1
                    return {GetAndWait=function()return 0,'{"listingId":"foreign-listing"}'end}
                end}
            local executed=pcall(function()return market:ReadRetiredRecord('','retired:released-listing')end)
            assert(not executed and userCalls==0,'a missing selected archive cannot use foreign owner evidence')
        ''')

    def test_market_archive_keeps_global_listing_and_profile_receipt_routes(self):
        h = create_harness()
        h.lua.execute('''
            Environment.IsPublishedPlay=function()return true end -- durable branch, no live engine or feature gate
            local market=_TransferMarketStorageLogic
            market.StorageName='shared-archive';market.StateKey='state';market.MaxCasRetries=3
            local global,user={},{}
            local calls,fail=0,false
            local function storage(rows)
                return {BatchSetAndWait=function(_,values)
                    calls=calls+1
                    if fail then return 1000006,{} end
                    local keys={}
                    for key,value in pairs(values) do rows[key]=value;table.insert(keys,key) end
                    return 0,keys
                end,GetAndWait=function(_,key)
                    if rows[key]==nil then return 1000002,nil end
                    return 0,rows[key]
                end}
            end
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='shared-archive');return storage(global)
            end,GetUserDataStorage=function(_,profile)
                assert(profile=='released-profile');return storage(user)
            end}
            local records={{listingId='released-listing',sellerProfileCode='released-profile',state='DELETED',
                operations={'release:released-profile:original-op'},unknown='preserve'}}
            assert(market:ArchiveRetiredRecords(records).ok and calls==2)
            assert(global['retired:released-listing']~=nil and user['mr:original-op']~=nil)
            assert(global['mr:original-op']==nil and user['retired:released-listing']==nil)
            local listing=market:ReadRetiredRecord('','retired:released-listing')
            local receipt=market:ReadRetiredRecord('released-profile','mr:original-op')
            assert(listing.ok and receipt.ok and receipt.record.operations[1]=='release:released-profile:original-op')
            assert(listing.record.unknown=='preserve' and receipt.record.sellerProfileCode=='released-profile')
            fail=true
            local rejected=market:ArchiveRetiredRecords(records)
            assert(not rejected.ok and rejected.code=='MARKET_ARCHIVE_SAVE_FAILED')
            assert(calls==3 and market:ReadRetiredRecord('released-profile','mr:original-op').ok)
        ''')

    def test_unavailable_global_handle_never_selects_an_empty_user_container(self):
        h = create_harness()
        h.lua.execute('''
            local globalCalls,userCalls=0,0
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='shared-archive');globalCalls=globalCalls+1;return nil
            end,GetUserDataStorage=function(_,profile)
                userCalls=userCalls+1
                return {BatchSetAndWait=function()error('wrong container must never be written')end}
            end}
            local executed=pcall(function()_SharedStorageBatchLogic:Write('shared-archive','',{row='original'})end)
            assert(not executed,'the unavailable selected handle cannot report an acknowledgement')
            assert(globalCalls==1 and userCalls==0,'availability cannot change the chosen owner namespace')
        ''')

    def test_global_and_profile_routes_keep_native_partial_acknowledgements(self):
        h = create_harness()
        h.lua.execute('''
            local calls,selected=0,''
            local values={a='original-a',b='original-b'}
            local acknowledgements={'a'}
            local storage={BatchSetAndWait=function(_,input)
                calls=calls+1;assert(input==values);return 1000006,acknowledgements end}
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='shared-archive');selected='GLOBAL';return storage
            end,GetUserDataStorage=function(_,profile)
                assert(profile=='released-profile');selected=profile;return storage
            end}
            for _,profile in ipairs({'','released-profile'}) do
                local result=_SharedStorageBatchLogic:Write('shared-archive',profile,values)
                assert(selected==(profile=='' and 'GLOBAL' or profile))
                assert(result.code==1000006 and result.successKeys==acknowledgements)
            end
            assert(calls==2 and values.a=='original-a' and values.b=='original-b')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
