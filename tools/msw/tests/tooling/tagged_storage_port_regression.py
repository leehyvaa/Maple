"""Native tag port survives a fresh handle and a cold harness without inventing metadata."""
import sys,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(ROOT/'tools/msw'),str(ROOT/'tools/msw/probes')]
from mlua_test_harness import create_harness
from credit_tagged_storage_ports import TaggedUserStoragePort
from credit_full_flow_probe import summarize_storage_events, _storage_cost, _connected_cost

class TaggedStoragePortRegression(unittest.TestCase):
    def test_recreated_handle_and_cold_metadata_preserve_values_and_function_groups(self):
        h=create_harness();lua=h.lua;g=lua.globals()
        source='''
            owner={PlayerComponent={ProfileCode='tag-port-owner'}};bootIo={};values={}
            _DataStorageService={GetUserDataStorage=function()
                return {
                    BatchSetAndWait=function(_,input)
                        local keys,sizes={},{}
                        for key,value in pairs(input) do values[key]=value;keys[#keys+1]=key;sizes[key]=#value end
                        bootIo[#bootIo+1]={method='BatchSetAndWait',values=sizes,keys=keys,phase='TEST'}
                        return 0,keys
                    end,
                    BatchGetAndWait=function(_,keys)
                        local rows,sizes={},{}
                        for _,key in ipairs(keys) do
                            sizes[key]=values[key] and #values[key] or 0
                            if values[key] then rows[#rows+1]={KeyInfo={Key=key},Value=values[key]} end
                        end
                        bootIo[#bootIo+1]={method='BatchGetAndWait',values=sizes,keys=keys,phase='TEST'}
                        return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
                    end
                }
            end}
        '''
        lua.execute(source)
        backend=TaggedUserStoragePort();backend.install(h,g.owner)
        lua.execute('''
            local storage=_DataStorageService:GetUserDataStorage('tag-port-owner')
            local input={}
            input[DataStorageKeyInfo('key-a','','tag-a')]=string.rep('A',4001)
            input[DataStorageKeyInfo('key-b','','tag-b')]='B'
            assert(storage:BatchSetByInfoAndWait(input)==0)
            local other=_DataStorageService:GetUserDataStorage('tag-port-owner')
            local code,page=other:GetPagesAndWait('tag-a')
            local rows=page:GetCurrentPageDatas()
            assert(code==0 and #rows==1 and rows[1].KeyInfo.Version=='' and rows[1].KeyInfo.Tag=='tag-a')
            assert(#rows[1].Value==4001)
        ''')
        events=json.loads(g._HttpService.JSONEncode(g._HttpService,g.bootIo))
        totals=summarize_storage_events(events)['totals']
        self.assertEqual((totals['Set'],totals['Get'],totals['List']),(3,0,1))
        phase = _storage_cost(totals)
        cycle = _connected_cost({'Get': 1}, phase)
        self.assertEqual(cycle, {'Get': 1, 'Set': 3, 'Delete': 0, 'List': 1})
        self.assertNotIn('nativeCalls', phase)
        copy=TaggedUserStoragePort();copy.restore(backend.export())
        self.assertEqual(copy.export(),backend.export())
        cold=create_harness();cold.lua.execute(source)
        cold.lua.globals()['values']=cold.lua.table_from(dict(g['values'].items()))
        copy.install(cold,cold.lua.globals().owner)
        cold.lua.execute("local code,pages=_DataStorageService:GetUserDataStorage('tag-port-owner'):GetPagesAndWait('tag-a');assert(code==0 and #pages:GetCurrentPageDatas()==1)")
        cold.lua.globals()['values']['key-a']='a different seeded record'
        cold.lua.execute("local code,pages=_DataStorageService:GetUserDataStorage('tag-port-owner'):GetPagesAndWait('tag-a');assert(code==0 and #pages:GetCurrentPageDatas()==0)")
        with self.assertRaises(ValueError):copy.restore([{'key':'invented'}])

if __name__=='__main__':unittest.main(verbosity=2)
