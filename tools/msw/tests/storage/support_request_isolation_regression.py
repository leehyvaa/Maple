"""Actual support RPC/dispatch bodies, with held native IO and concurrent gameplay.

Detached Lua coroutines emulate native yielding ports; production uses no coroutine
API. No Maker/network/player DB is accessed by this test.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SupportIsolationTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('GameRequestBridgeSupportLogic')
        self.h.load_class('GameRequestBridgeSupportInquiryLogic')
        self.h.load_class('GameRequestBridgeComponent', {'ValidateCaller', 'SendLegacyResult'})
        self.lua = self.h.lua
        self.lua.execute(r'''
            support=_GameRequestBridgeSupportLogic
            support._T={};support.GetOperationsPolicy=function()return {REQUEST_QUEUE_MAX=8}end
            _UtilLogic.ElapsedSeconds=10
            limited=false;departed=false;blocked=0;accountCalls=0;gameRuns=0;supportCalls=0
            hold=true;throwSupport=false;replies={};observed={}
            manager={RequestReady=true,LoadComplete=true,LoadSucceeded=true,
                BlockUnsafeSaves=function()blocked=blocked+1 end}
            coordinator={Closing=false,RunAccountOperation=function(_,op,required,invoke)
                accountCalls=accountCalls+1;return invoke()
            end}
            identity={MatchesCurrentPlayer=function()return true end}
            owner={Id='synthetic-owner',PlayerComponent={UserId='user',ProfileCode='profile'}}
            bridge=setmetatable({_T={},Entity=owner,SecurityReady=true},{__index=_GameRequestBridgeComponent})
            owner.GetComponent=function(_,name)return ({
                ['script.GameRequestBridgeComponent']=bridge,
                ['script.PlayerDBManagerComponent']=manager,
                ['script.PlayerSaveCoordinatorComponent']=coordinator,
                ['script.PlayerIdentityComponent']=identity})[name]end
            _UserService.GetUserEntityByUserId=function(_,id)return not departed and id=='user' and owner or nil end
            _CoreSchemaLogic.IsOperationId=function(_,id)return type(id)=='string' and #id>=16 end
            _ProjectReadinessLogic={EnsureReady=function()return true end}
            _PersistenceRuntimePolicyCatalogLogic.GetRequestRateLimitSpec=function()
                return {maxCalls=limited and 0 or 100,refillPerSecond=100}
            end
            _PersistenceRuntimePolicyCatalogLogic.GetInteger=function()return 100 end
            _PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy=function()return {}end
            _OperatorAccountInspectionLogic={
                ObserveOperations=function(_,owner,op,ok,code,elapsed)observed[op]=elapsed end,
                CaseObserveResponse=function(_,rows)return rows end}
            bridge.BuildSnapshotDomainStamp=function()return 'unchanged-domain' end
            bridge.EncodeJsonSafe=function(_,value)return _HttpService:JSONEncode(value)end
            bridge.ReceiveVersionedResult=function(_,op,ok,code,message,payload,version,id,stamp,user)
                table.insert(replies,{op=op,ok=ok,code=code,id=id,user=user,payload=payload,stamp=stamp})
            end
            _RequestPayloadCodecLogic.DecodeRequestJson=function(_,raw)
                return _HttpService:JSONDecode(raw)
            end
            _SupportInquiryApplicationLogic={
                Submit=function(_,owned,session,id,data)
                    supportCalls=supportCalls+1
                    assert(owned==owner and session==bridge._T)
                    if hold then coroutine.yield('support-DB-held')end
                    if throwSupport then error('synthetic storage exception')end
                    return {ok=true,code='OK',ticketId='ticket:profile:'..id}
                end,
                ReadForOperator=function(_,owned,session,action,input)
                    supportCalls=supportCalls+1
                    if hold then coroutine.yield('support-read-held')end
                    return {ok=true,code='OK'}
                end}
            senderUserId='user'
            supportId='support-request-0001';gameId='gameplay-request-0001'
            function beginSupport(action,id)
                local co=coroutine.create(function()
                    if action=='SUBMIT' then _GameRequestBridgeSupportInquiryLogic:RequestSubmitSupportInquiry(bridge,'{}',id)
                    elseif action=='LIST' then _GameRequestBridgeSupportInquiryLogic:RequestListSupportInquiries(bridge,'',id)
                    else _GameRequestBridgeSupportInquiryLogic:RequestReadSupportInquiry(bridge,'ticket:profile:1234567890123456',id)end
                end)
                local ok,error=coroutine.resume(co);assert(ok,tostring(error));return co
            end
            function finish(co)
                local ok,error=coroutine.resume(co);assert(ok,tostring(error))
                assert(coroutine.status(co)=='dead')
            end
            function game(held)
                support:RunRequest(bridge,'user','RequestLoad',function()
                    gameRuns=gameRuns+1
                    assert(support:AuthorizeRead(bridge,'user',gameId)=='OK')
                    if held then coroutine.yield('game-held')end
                    assert(bridge._T.authorizedRequestId==gameId)
                    bridge:SendLegacyResult('Load',true,'OK','','{}',1,'user')
                end)
            end
        ''')

    def test_all_three_held_support_endpoints_leave_gameplay_serviceable(self):
        self.lua.execute(r'''
            for _,action in ipairs({'SUBMIT','LIST','READ'})do
                replies={};local before=accountCalls
                local co=beginSupport(action,supportId)
                assert(coroutine.status(co)=='suspended' and accountCalls==before)
                game(false)
                assert(gameRuns>0 and accountCalls==before+1 and bridge._T.supportRequestQueue~=nil)
                assert(replies[1].op=='Load' and replies[1].id==gameId)
                finish(co)
                assert(replies[2].op=='SupportInquiry'..action and replies[2].id==supportId)
                assert(bridge._T.supportRequestQueue==nil and blocked==0)
            end
        ''')

    def test_support_completion_cannot_clobber_live_game_auth_timing_or_operator_reply(self):
        self.lua.execute(r'''
            local supportCo=beginSupport('SUBMIT',gameId) -- hostile cross-channel duplicate request ID
            local gameCo=coroutine.create(function()game(true)end)
            assert(coroutine.resume(gameCo))
            bridge._T.operatorReplyRequest=gameId;bridge._T.operatorReplyOperation='Load';bridge._T.operatorReplySent=false
            local timing=bridge._T.operationTimings[gameId]
            finish(supportCo)
            assert(bridge._T.authorizedRequestId==gameId and bridge._T.activeOperation=='RequestLoad')
            assert(bridge._T.operationTimings[gameId]==timing and not bridge._T.operatorReplySent)
            assert(replies[1].op=='SupportInquirySUBMIT' and replies[1].id==gameId)
            finish(gameCo)
            assert(replies[2].op=='Load' and replies[2].id==gameId and blocked==0)
        ''')

    def test_support_fifo_orders_intake_and_rechecks_readiness_after_hold(self):
        self.lua.execute(r'''
            local co=beginSupport('SUBMIT',supportId)
            _GameRequestBridgeSupportInquiryLogic:RequestSubmitSupportInquiry(bridge,'{}','support-request-0002')
            assert(supportCalls==1 and #bridge._T.supportRequestQueue.items==1)
            manager.RequestReady=false;hold=false
            finish(co)
            assert(supportCalls==1 and replies[1].id==supportId and replies[1].ok)
            assert(replies[2].id=='support-request-0002' and replies[2].code=='LOAD_NOT_READY')
            assert(blocked==0 and accountCalls==0)
        ''')

    def test_storage_exception_fails_support_only_and_gameplay_still_runs(self):
        self.lua.execute(r'''
            local co=beginSupport('SUBMIT',supportId);throwSupport=true;hold=false;finish(co)
            assert(not replies[1].ok and replies[1].code=='SUPPORT_UNAVAILABLE' and blocked==0)
            assert(manager.RequestReady and bridge._T.supportRequestQueue==nil)
            game(false);assert(replies[2].ok and accountCalls==1)
        ''')

    def test_foreign_envelope_rate_readiness_and_closing_gates_remain(self):
        self.lua.execute(r'''
            hold=false;senderUserId='foreign';beginSupport('SUBMIT',supportId)
            assert(supportCalls==0 and #replies==0)
            senderUserId='user'
            _GameRequestBridgeSupportInquiryLogic:RequestSubmitSupportInquiry(bridge,string.rep('x',20000),supportId)
            assert(supportCalls==0 and #replies==0)
            bridge.SecurityReady=false;beginSupport('SUBMIT',supportId)
            assert(replies[#replies].code=='SECURITY_NOT_READY')
            bridge.SecurityReady=true;limited=true;beginSupport('SUBMIT',supportId)
            assert(replies[#replies].code=='RATE_LIMITED')
            limited=false;coordinator.Closing=true;beginSupport('READ',supportId)
            assert(replies[#replies].code=='LOAD_NOT_READY' and supportCalls==0 and accountCalls==0)
        ''')

    def test_bounded_waiting_support_queue_and_departure_cleanup(self):
        self.lua.execute(r'''
            local co=beginSupport('SUBMIT',supportId)
            for i=2,10 do _GameRequestBridgeSupportInquiryLogic:RequestSubmitSupportInquiry(bridge,'{}','support-request-00'..i)end
            assert(#bridge._T.supportRequestQueue.items==8 and replies[1].code=='SUPPORT_BUSY')
            support:ReleaseRequestState(owner);departed=true;hold=false
            finish(co)
            assert(supportCalls==1 and bridge._T.supportRequestQueue==nil and #replies==1 and blocked==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
