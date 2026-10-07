"""Server JSON/bridge/read contracts. Client ownership/queues are covered by B's UI tests.

Uses native-shaped isolated ports from the focused projection fixture; executes
the authored bridge, directory, detail, summary decoder and permission checks.
"""
import unittest
import operator_projection_refresh_regression as fixture


class OperatorPlayerReadContractTests(unittest.TestCase):
    def setUp(self):
        self.port = fixture.ProjectionRefreshTests()
        self.port.setUp()
        self.h = self.port.h
        self.h.load_class('GameRequestBridgeOperatorLogic', {'ListPlayers', 'GetPlayerDetail'})
        self.h.lua.execute(r'''
            _GameRequestBridgeSupportLogic={AuthorizeRead=function()return "OK" end,
                DecodeRequestJson=function(_,raw)return _HttpService:JSONDecode(raw)end}
            bridge={EncodeJsonSafe=function(_,value)return _HttpService:JSONEncode(value)end,
                SendTrackedResult=function(_,action,ok,code,message,payload,version,request,user)
                    envelope={action=action,ok=ok,code=code,payload=payload,version=version,request=request,user=user}
                end}
            function sendList(request)
                _GameRequestBridgeOperatorLogic:ListPlayers(bridge,'operator',_HttpService:JSONEncode(request),'request-1')
                assert(envelope.action=='ListOperatorPlayers' and envelope.version==1 and envelope.request=='request-1')
                return _HttpService:JSONDecode(envelope.payload)
            end
            function sendDetail(request)
                _GameRequestBridgeOperatorLogic:GetPlayerDetail(bridge,'operator',_HttpService:JSONEncode(request),'request-2')
                assert(envelope.action=='GetOperatorPlayerDetail' and envelope.version==1 and envelope.request=='request-2')
                return _HttpService:JSONDecode(envelope.payload)
            end
            function walk(count)
                install(count,false)
                local request={pageSize=10,sortField='expeditionLevel',sortDirection='desc',cursor=''}
                local emitted={};local r=nil
                for i=1,100 do
                    r=sendList(request)
                    assert(envelope.ok==r.ok and envelope.code==r.code)
                    if r.provisional then assert(#r.rows==0 and not r.hasData and not r.exactResult)
                    else for _,row in ipairs(r.rows)do table.insert(emitted,row.profileCode)end end
                    if r.nextCursor=='' then return r,emitted end
                    request.cursor=r.nextCursor;tick(3)
                end
                error('server paging never completed')
            end
        ''')

    def test_roster_unavailable_is_not_reported_as_revoked_account_access(self):
        self.h.lua.execute(r'''
            install(1,true);local r=complete();local query=directory.Queries.operator
            authCode='OPERATOR_AUTH_UNAVAILABLE';r=sendList({})
            assert(not envelope.ok and r.code=='OPERATOR_AUTH_UNAVAILABLE' and r.rows==nil and accountReads==0)
            assert(directory.Queries.operator==query)
            r=sendDetail({targetProfileCode='PROF0001',section='summary'})
            assert(not envelope.ok and r.code=='OPERATOR_AUTH_UNAVAILABLE' and r.rows==nil and accountReads==0)
            authCode='FORBIDDEN';r=sendList({});assert(r.code=='OPERATOR_FORBIDDEN' and directory.Queries.operator==nil)
            authCode='OK';readHook=function()authCode='OPERATOR_AUTH_UNAVAILABLE'end
            r=sendDetail({targetProfileCode='PROF0001',section='summary'})
            assert(r.code=='OPERATOR_AUTH_UNAVAILABLE' and r.rows==nil)
        ''')

    def test_confirmed_pages_cover_each_account_once_in_sort_order(self):
        self.h.lua.execute(r'''
            for _,count in ipairs({8,9,16,17,51})do
                db={};stores={};storedSummaries={};directory.Queries={};directory._T.projection=nil
                local r,emitted=walk(count)
                assert(r.ok and r.exactResult and r.totalMatchedCount==count and r.globalSortComplete)
                assert(#emitted==count and accountReads>=count)
                for i,p in ipairs(emitted)do assert(p==string.format('PROF%04d',count-i+1))end
            end
        ''')

    def test_scan_does_not_confirm_zero_and_keeps_the_original_sort(self):
        self.h.lua.execute(r'''
            install(10,false)
            local request={pageSize=10,sortField='expeditionLevel',sortDirection='desc',filters={{field='expeditionLevel',operator='gte',value='999'}}}
            local r=sendList(request);assert(r.provisional and #r.rows==0 and not r.exactResult and r.coverage.state=='SCAN_IN_PROGRESS')
            local cursor=r.nextCursor;request.cursor=cursor;request.sortDirection='asc'
            r=sendList(request);assert(r.code=='SNAPSHOT_EXPIRED')
            request.cursor=cursor;request.sortDirection='desc';tick(3);r=sendList(request)
            assert(r.ok and r.hasData and #r.rows==0 and r.exactResult and r.totalMatchedCount==0)
            local readCount=accountReads;request.cursor='';request.filters={};r=sendList(request)
            assert(r.ok and #r.rows==10 and accountReads==readCount)
            local updated=r.dataUpdatedAtUtcMs;summaryCode=1000004;tick(30);request.refreshMode='AUTO';r=sendList(request)
            assert(not envelope.ok and r.hasData and #r.rows==10 and r.dataUpdatedAtUtcMs==updated and r.nativeCode==1000004)
        ''')

    def test_detail_snapshot_follows_the_selected_account_and_expiry_recovery(self):
        self.h.lua.execute(r'''
            install(2,false)
            local req={targetProfileCode='PROF0001',section='summary'}
            local r=sendDetail(req);local first=r.snapshotId;local count=accountReads
            req.snapshotId=first;req.section='equipment';r=sendDetail(req);assert(r.ok and accountReads==count and r.snapshotId==first)
            local second=sendDetail({targetProfileCode='PROF0002',section='summary'})
            assert(second.ok and second.snapshotId~=first)
            r=sendDetail(req);assert(r.code=='SNAPSHOT_EXPIRED' and r.rows==nil)
            req.snapshotId='';r=sendDetail(req);assert(r.ok and accountReads==count+1)
            req.snapshotId=r.snapshotId;tick(121);r=sendDetail(req);assert(r.code=='SNAPSHOT_EXPIRED')
            req.snapshotId='';r=sendDetail(req);assert(r.ok and r.snapshotId~='' and accountReads==count+2)
            local t=r.dataUpdatedAtUtcMs;tick(3);req.refreshMode='FORCE';accountFailures.PROF0001=1000004
            r=sendDetail(req);assert(not envelope.ok and r.hasData and r.dataUpdatedAtUtcMs==t and r.refreshState=='STALE')
        ''')


if __name__=='__main__':
    unittest.main()
