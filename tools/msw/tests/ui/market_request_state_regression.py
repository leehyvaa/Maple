"""Authored market UI request/selection/clock bodies with controlled native ports.

No Maker, actual RPC delivery or live storage is exercised. Financial reconciliation
and legacy storage have separate economy/storage regressions.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class MarketRequestStateRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('UIScreenCoordinatorLogic', {'InstallResilienceWaitPorts'})
        self.h.load_class('UIScreenRequestSessionLogic')
        self.h.load_class('TransferMarketUILogic')
        load_authored_handler(self.h, 'TransferMarketUILogic', 'OnTransferMarketRequestResult')
        load_authored_handler(self.h, 'TransferMarketUILogic', 'OnLocalizationChanged')
        self.lua = self.h.lua
        self.lua.execute('''
            ui = _TransferMarketUILogic
            _UtilLogic.ElapsedSeconds = 100
            _UIScreenRequestSessionLogic.OperationsPolicy = {UI_REQUEST_TIMEOUT_SECONDS=12}
            _ResiliencePolicyLogic={IsClientWaitRecoveryEnabled=function()return true end}
            _UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
            _PresentationCopyCatalogLogic = {Text=function(_,key)return 'translated:'..key end,
                FormatLegacy=function(_,text)return text end}
            _ClientDisplaySettingsLogic = {StatLabel=function(_,key)return key end,
                FormatStatPair=function()return 'stats' end}
            _PresentationAssetCatalogLogic = {GetSkillDisplayName=function(_,id)return id end}
            _AvatarAppearanceUILogic = {ApplyVisible=function()end}
            _CharacterAbilityStarPresenterLogic = {Render=function()end}
            _SupportDiagnosticLogic = {BeginRequest=function(_,operation,id)return id end}
            _UIScreenStateLogic = {FormatRemainMs=function(_,ms)return tostring(ms)end}
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope=function(_,topic,action,payload)return payload end,
                DecodeObject=function(_,payload)return payload end}
            function leaf()return {Enable=true,TextGUIRendererComponent={Text=''}}end
            rows={}
            for i=1,6 do rows[i]={Entity=leaf()} end
            panel={GetChildByName=function()return nil end}
            _EntityService={GetEntityByPath=function(_,path)
                if string.sub(path,-12)=='/DetailPanel' then return panel end
                return nil
            end}
            ui.ScreenRoot={Enable=true}
            ui.BidButton={Enable=true,Entity=leaf()}
            ui.RefreshButton={Enable=true,Entity=leaf()}
            ui.PreviousButton={Enable=true};ui.NextButton={Enable=true}
            ui.BidAmountInput={Enable=true,Text='',Entity=leaf()}
            ui.PageText={Text='',Entity={Parent=panel}}
            ui.DetailText={Text=''};ui.BidText={Text=''}
            ui.BalanceText={Text='10000'};ui.StatusText={Text='before'}
            function tab()return {Entity={SpriteGUIRendererComponent={ImageRUID=''},
                TextGUIRendererComponent={Text='',FontColor=nil}}}end
            ui.MarketTabButton=tab();ui.MyBidsTabButton=tab()
            _PresentationAssetCatalogLogic.GetRuid=function(_,key)return key end
            DataRef=DataRef or function(v)return v end
            Color=Color or setmetatable({white={r=1,g=1,b=1,a=1}},
                {__call=function(_,r,g,b,a)return {r=r,g=g,b=b,a=a}end})
            ui.GetRowButtons=function()return rows end
            authoredRenderRow=ui.RenderListingRow
            ui.RenderListingRow=function()end
            ui.ResizeDetailContent=function()resizes=resizes+1 end
            childTexts={}
            ui.SetChildText=function(_,parent,name,text)childTexts[name]=text end
            bridge={}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            bids, queries, resizes = {}, {}, 0
            _GameRequestBridgeMarketLogic={
                RequestPlaceTransferBid=function(_,actual,listing,amount,id)
                    assert(actual==bridge and ui.LatestMutationRequestId==id)
                    table.insert(bids,{listing=listing,amount=amount,id=id})
                    if synchronous then reply('PlaceTransferBid',id,snapshot('A'),true) end
                end,
                RequestQueryTransferMarket=function(_,actual,id)
                    assert(actual==bridge and ui.LatestQueryRequestId==id)
                    table.insert(queries,id)
                end}
            function listing(id,remaining)
                return {listingId=id,sourceType='USER_RELEASE',state='LISTED',
                    character={characterId=id,displayName=id,level=1,stats={}},
                    minimumBid=100,maximumBid=1000,startPrice=100,currentBid=0,
                    remainingMs=remaining or 60000,myHighestBid=false,isOwnListing=false}
            end
            function snapshot(id)
                return {market={schemaVersion=1,serverNowUtcMs=900,listings={listing(id)}},gold=9000}
            end
            function reply(operation,id,payload,ok,code)
                ui:OnTransferMarketRequestResult({Topic='REQUEST_RESULT',Action=operation,
                    PayloadJson={clientActionId=id,ok=ok~=false,code=code or 'OK',payloadJson=payload}})
            end
            ui.Listings={};ui.PendingAcquisitions={}
            ui:ResetMarketRequests(true)
            ui:Refresh()
            reply('QueryTransferMarket',queries[1],snapshot('A'))
            ui:SelectRow(1)
        ''')

    def install_page_port(self):
        self.lua.execute('''
            pageRequests={}
            _GameRequestBridgeMarketLogic.RequestQueryTransferMarketPage=function(_,actual,page,size,filter,id)
                assert(actual==bridge and ui.LatestQueryRequestId==id and size==6)
                table.insert(queries,id);table.insert(pageRequests,{page=page,size=size,filter=filter,id=id})
            end
            function pageSnapshot(id,page,filter,total)
                local value=snapshot(id)
                value.market.pageIndex=page;value.market.pageSize=6
                value.market.totalCount=total or 61;value.market.pageCount=math.max(1,math.ceil(value.market.totalCount/6))
                value.market.filter=filter or 'ALL'
                value.market.listings[1].myHighestBid=value.market.filter=='MY_BIDS'
                return value
            end
            ui:Refresh()
            reply('QueryTransferMarket',queries[#queries],pageSnapshot('A',1))
        ''')

    def test_server_page_fetches_next_page_and_bids_the_visible_row(self):
        self.install_page_port()
        self.lua.execute('''
            ui:ChangePage(1)
            local request=pageRequests[#pageRequests]
            assert(request.page==2 and ui.SelectedIndex==0 and not ui:CanPlaceBid())
            ui:PlaceBid();assert(#bids==0)
            reply('QueryTransferMarket',request.id,pageSnapshot('PAGE_TWO',2))
            assert(ui.PageIndex==2 and ui.PageText.Text=='2 / 11')
            ui:SelectRow(1);ui:PlaceBid()
            assert(#bids==1 and bids[1].listing=='PAGE_TWO','remote page is indexed locally for selection')
        ''')

    def test_tab_switch_invalidates_the_previous_server_page_response(self):
        self.install_page_port()
        self.lua.execute('''
            ui:ChangePage(1);local old=pageRequests[#pageRequests]
            ui:SelectListFilter('MY_BIDS');local current=pageRequests[#pageRequests]
            assert(current.filter=='MY_BIDS' and current.page==1 and current.id~=old.id)
            reply('QueryTransferMarket',old.id,pageSnapshot('LATE_ALL',2,'ALL'))
            assert(ui.LatestQueryRequestId==current.id and ui.Listings[1].listingId=='A')
            reply('QueryTransferMarket',current.id,pageSnapshot('MY_TOP_BID',1,'MY_BIDS',30))
            assert(ui.Listings[1].listingId=='MY_TOP_BID' and ui.PageText.Text=='1 / 5')
        ''')

    def test_successful_bid_reloads_current_server_page_without_replaying_mutation(self):
        self.install_page_port()
        self.lua.execute('''
            ui:ChangePage(4)
            reply('QueryTransferMarket',pageRequests[#pageRequests].id,pageSnapshot('FIFTH',5))
            ui:SelectRow(1);ui:PlaceBid()
            local before=#pageRequests
            reply('PlaceTransferBid',bids[1].id,snapshot('LEGACY_FIRST_PAGE'))
            assert(#bids==1 and #pageRequests==before+1 and pageRequests[#pageRequests].page==5)
            assert(ui.Listings[1].listingId=='FIFTH' and not ui:CanPlaceBid())
            reply('QueryTransferMarket',pageRequests[#pageRequests].id,pageSnapshot('FIFTH',5))
            assert(ui.PageIndex==5 and ui.SelectedIndex==1 and #bids==1)
        ''')

    def test_invalid_page_metadata_keeps_old_snapshot_and_blocks_bid(self):
        self.install_page_port()
        self.lua.execute('''
            ui:Refresh();local bad=pageSnapshot('BAD',1);bad.market.pageCount='eleven'
            reply('QueryTransferMarket',queries[#queries],bad)
            assert(ui.Listings[1].listingId=='A' and not ui:CanPlaceBid())
        ''')

    def test_server_clamps_a_page_when_listings_expire(self):
        self.install_page_port()
        self.lua.execute('''
            ui:ChangePage(10)
            reply('QueryTransferMarket',queries[#queries],pageSnapshot('LAST',1,'ALL',1))
            assert(ui.PageIndex==1 and ui.ServerPageCount==1 and not ui.NextButton.Enable)
            assert(ui.Listings[1].listingId=='LAST')
        ''')

    def test_reselect_and_rerender_cannot_dispatch_a_second_bid(self):
        self.lua.execute('''
            ui:PlaceBid()
            local id=ui.LatestMutationRequestId
            ui:SelectRow(1)
            ui:RenderDetail()
            ui:PlaceBid()
            assert(#bids==1 and ui.LatestMutationRequestId==id,
                'selection replaced a live bid with a second financial command')
            assert(not ui.BidButton.Enable,'render reopened the pending bid control')
        ''')

    def test_locale_change_refreshes_time_units_without_unlocking_a_bid(self):
        self.lua.execute('''
            ui:PlaceBid()
            _PresentationCopyCatalogLogic.Text=function(_,key)return 'new-locale:'..key end
            ui:OnLocalizationChanged({Topic='LOCALIZATION',Action='LOCALE_CHANGED'})
            assert(ui.RemainingLabels.day=='new-locale:ui.market.002')
            assert(ui.RemainingLabels.minute=='new-locale:ui.market.005')
            assert(not ui.BidButton.Enable and #bids==1)
        ''')

    def test_rejected_bid_requires_a_successful_read_before_another_bid(self):
        self.lua.execute('''
            ui:PlaceBid()
            reply('PlaceTransferBid',bids[1].id,nil,false,'BID_STATE_CHANGED')
            assert(#queries==2 and not ui.BidButton.Enable)
            ui:SelectRow(1);ui:PlaceBid();assert(#bids==1)
            reply('QueryTransferMarket',queries[2],snapshot('A'))
            assert(ui.BidButton.Enable)
            assert(string.find(ui.StatusText.Text,'BID_STATE_CHANGED',1,true))
        ''')

    def test_invalid_numeric_input_never_dispatches_or_poisons_integer_state(self):
        self.lua.execute('''
            for _,text in ipairs({'1e309','-1e309','100000000000000000000','1001','bad'}) do
                ui.BidAmountInput.Text=text
                ui:ApplyBidInput(text,false)
                ui:PlaceBid()
                assert(#bids==0,'invalid input sent to integer RPC: '..text)
                assert(ui.BidAmount==ui.BidAmount and math.abs(ui.BidAmount)<=1000)
            end
            ui.BidAmountInput.Text='123.9'
            ui:PlaceBid()
            assert(#bids==1 and bids[1].amount==123)
        ''')

    def test_timeout_recovers_by_bounded_reads_without_replaying_bid(self):
        self.lua.execute('''
            ui:PlaceBid()
            local old=bids[1].id
            _UIRequestWaitLogic:Advance(2)
            assert(ui.StatusText.Text=='translated:ui.support.loading')
            _UIRequestWaitLogic:Advance(8);_UIRequestWaitLogic:Advance(2)
            assert(#queries==2 and #bids==1 and not ui.BidButton.Enable)
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(100)
            assert(#queries==2 and #bids==1 and ui._T.marketPendingIntent.requestId==old)
            ui:ObserveMarketBusinessConfirmation(old,'RequestPlaceTransferBid','ALLIANCE_FINANCIAL')
            ui:PlaceBid();assert(#bids==1)
            ui:ObserveMarketBusinessConfirmation(old,'RequestPlaceTransferBid','MARKET_BIDS')
            _UIRequestWaitLogic:Advance(2);assert(#queries==3 and #bids==1)
            reply('QueryTransferMarket',queries[3],snapshot('A'))
            ui:SelectRow(1);ui:PlaceBid();assert(#bids==2)
        ''')

    def install_proof_port(self):
        load_authored_handler(self.h, 'TransferMarketUILogic', 'OnMarketObserved')
        self.lua.execute('''
            proofs={}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                table.insert(proofs,{operation=op,id=id,query=q})end}
            function proven(row,ok,code)ui:OnMarketObserved({Operation=row.operation,RequestId=row.id,
                QueryId=row.query,Known=true,Ok=ok,Code=code or 'OK'})end
        ''')

    def test_dropped_bid_asks_final_result_and_known_answer_unlocks_bidding(self):
        # A bid dropped before admission gets no reply; the market must not stay locked for the session.
        self.install_proof_port()
        self.lua.execute('''
            ui:PlaceBid();local old=bids[1].id
            _UIRequestWaitLogic:Advance(10)
            assert(#proofs==1 and proofs[1].id==old and proofs[1].operation=='PlaceTransferBid')
            _UIRequestWaitLogic:Advance(2);reply('QueryTransferMarket',queries[2],snapshot('A'))
            ui:SelectRow(1);ui:PlaceBid();assert(#bids==1,'unknown bid must keep the lock')
            ui:OnMarketObserved({Operation='PlaceTransferBid',RequestId=old,QueryId='other',Known=true,Ok=false})
            assert(ui._T.marketPendingIntent~=nil)
            proven(proofs[1],false,'REQUEST_NOT_STARTED')
            assert(ui._T.marketPendingIntent==nil)
            _UIRequestWaitLogic:Advance(2);reply('QueryTransferMarket',queries[#queries],snapshot('A'))
            ui:SelectRow(1);ui:PlaceBid();assert(#bids==2)
        ''')

    def test_bid_closed_before_deadline_is_queried_on_reentry_and_reply_settles_while_closed(self):
        self.install_proof_port()
        self.lua.execute('''
            ui:PlaceBid();local old=bids[1].id
            ui:ResetMarketRequests(false);ui.ScreenRoot.Enable=false
            _UIRequestWaitLogic:Advance(30);assert(#proofs==0)
            ui.ScreenRoot.Enable=true;ui:ResetMarketRequests(true)
            assert(#proofs==1 and proofs[1].id==old)
            ui:ResetMarketRequests(false);ui:ResetMarketRequests(true);assert(#proofs==1,'re-entry query is rate limited')
            ui:ResetMarketRequests(false);ui.ScreenRoot.Enable=false
            reply('PlaceTransferBid',old,snapshot('A'),false,'AUCTION_CLOSED')
            assert(ui._T.marketPendingIntent==nil)
        ''')

    def test_uncertain_bid_reply_keeps_lock_and_queries_once(self):
        self.install_proof_port()
        self.lua.execute('''
            ui:PlaceBid();local old=bids[1].id
            reply('PlaceTransferBid',old,snapshot('A'),false,'MARKET_BID_PENDING')
            assert(ui._T.marketPendingIntent~=nil and #proofs==1)
            proven(proofs[1],true);assert(ui._T.marketPendingIntent==nil)
        ''')

    def test_bid_save_failure_is_uncertain_because_the_debit_may_have_committed(self):
        self.install_proof_port()
        self.lua.execute('''
            ui:PlaceBid();local old=bids[1].id
            reply('PlaceTransferBid',old,snapshot('A'),false,'MARKET_BID_SAVE_FAILED')
            assert(ui._T.marketPendingIntent~=nil and #proofs==1)
        ''')

    def test_late_bid_result_refreshes_current_page_without_applying_old_payload(self):
        self.lua.execute('''
            ui:PlaceBid();local old=bids[1].id
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(2)
            local oldRead=queries[2]
            reply('PlaceTransferBid',old,snapshot('LATE'))
            assert(ui.Listings[1].listingId=='A')
            reply('QueryTransferMarket',oldRead,snapshot('STALE'));assert(ui.Listings[1].listingId=='A')
            _UIRequestWaitLogic:Advance(2);assert(#queries==3 and #bids==1)
        ''')

    def test_business_proof_while_closed_does_not_reopen_or_read(self):
        self.lua.execute('''
            ui:PlaceBid();local id=bids[1].id;ui:ResetMarketRequests(false);ui.ScreenRoot.Enable=false
            ui:ObserveMarketBusinessConfirmation(id,'RequestPlaceTransferBid','MARKET_BIDS')
            _UIRequestWaitLogic:Advance(30)
            assert(ui._T.marketPendingIntent==nil and #queries==1 and not ui.ScreenRoot.Enable)
        ''')

    def test_off_keeps_market_deadline_and_pauses_only_new_confirmed_read(self):
        self.lua.execute('''
            local enabled=false
            _ResiliencePolicyLogic.IsClientWaitRecoveryEnabled=function()return enabled end
            ui:PlaceBid();local id=bids[1].id;_UIRequestWaitLogic:Advance(10)
            assert(ui.LatestMutationRequestId=='' and #queries==1 and #bids==1)
            ui:ObserveMarketBusinessConfirmation(id,'RequestPlaceTransferBid','MARKET_BIDS')
            assert(#queries==1)
            enabled=true;ui:OnUpdate(.1);_UIRequestWaitLogic:Advance(2);ui:OnUpdate(.1)
            assert(#queries==2 and #bids==1)
        ''')

    def test_refresh_preserves_identity_and_typed_bid_across_reordering(self):
        self.lua.execute('''
            ui:ApplyBidInput('350',false)
            ui:Refresh();ui:Refresh()
            assert(#queries==2,'duplicate outstanding refresh')
            local payload=snapshot('B')
            table.insert(payload.market.listings,listing('A'))
            reply('QueryTransferMarket',queries[2],payload)
            assert(ui.SelectedIndex==2 and ui.Listings[ui.SelectedIndex].listingId=='A')
            assert(ui.BidAmount==350 and ui.BidAmountInput.Text=='350')
        ''')

    def test_corrupt_success_keeps_snapshot_and_blocks_stale_bids(self):
        self.lua.execute('''
            ui:Refresh()
            reply('QueryTransferMarket',queries[2],{gold=0})
            assert(#ui.Listings==1 and ui.Listings[1].listingId=='A')
            assert(ui.BalanceText.Text=='9000')
            ui:SelectRow(1);ui:PlaceBid();assert(#bids==0)
            ui:Refresh()
            reply('QueryTransferMarket',queries[#queries],{market={schemaVersion=1,serverNowUtcMs=1000},gold=0})
            assert(#ui.Listings==0 and ui.SelectedIndex==0 and ui.BalanceText.Text=='0')
        ''')

    def test_clock_expiry_refreshes_once_without_resetting_detail_or_bid(self):
        self.lua.execute('''
            ui:ApplyBidInput('350',false)
            local resized=resizes
            _UtilLogic.ElapsedSeconds=110
            ui:OnUpdate(1)
            assert(childTexts.TimeSummary=='50000')
            assert(ui.BidAmount==350 and resizes==resized,'clock interrupted editing/scrolling')
            _UtilLogic.ElapsedSeconds=161
            ui:OnUpdate(1);ui:OnUpdate(1)
            assert(#queries==2 and not ui.BidButton.Enable)
            ui:PlaceBid();assert(#bids==0)
        ''')

    def test_own_listing_is_biddable_and_price_ceiling_is_not(self):
        # 2026-10-10: a member you released can be won back; only the price ceiling blocks a bid.
        self.lua.execute('''
            ui.Listings[1].isOwnListing=true
            ui:RenderDetail()
            assert(ui.BidButton.Enable, 'own listing keeps the bid button')
            ui:PlaceBid()
            assert(#bids==1, 'own listing bid is sent')
            bids={}
            ui.LatestMutationRequestId=''
            ui.Listings[1].isOwnListing=false
            ui.Listings[1].minimumBid=1100
            ui:RenderDetail();ui:PlaceBid();assert(#bids==0)
        ''')

    def test_synchronous_bid_result_is_not_overwritten_or_queried_twice(self):
        self.lua.execute('''
            synchronous=true
            ui:PlaceBid()
            assert(#bids==1 and ui.LatestMutationRequestId=='')
            assert(#queries==1,'successful bid already includes an authoritative query')
            assert(ui.SelectedIndex==1 and ui.BidButton.Enable)
            assert(childTexts.PolicyText=='translated:ui.market.policy_compact')
        ''')

    def test_reopen_requires_fresh_read_and_rejects_previous_visit_reply(self):
        self.lua.execute('''
            ui:PlaceBid()
            local old=bids[1].id
            ui:ResetMarketRequests(false);ui:ResetMarketRequests(true)
            ui:SelectRow(1);ui:PlaceBid();assert(#bids==1)
            ui:Refresh()
            reply('PlaceTransferBid',old,snapshot('OLD'))
            assert(ui.Listings[1].listingId=='A')
            _UIRequestWaitLogic:Advance(2)
            reply('QueryTransferMarket',queries[#queries],snapshot('B'))
            assert(ui.SelectedIndex==0)
        ''')

    def test_legacy_public_projection_without_new_optional_hints_remains_readable(self):
        self.lua.execute('''
            ui:Refresh()
            local old=snapshot('A')
            old.market.listings[1].maximumBid=nil
            old.market.listings[1].isOwnListing=nil
            reply('QueryTransferMarket',queries[#queries],old)
            ui:SelectRow(1);ui:PlaceBid()
            assert(#bids==1 and bids[1].listing=='A' and bids[1].amount==100)
        ''')


    def test_my_bids_tab_filters_to_top_bids_and_keeps_the_selection(self):
        # 2026-10-10: "시장 목록 | 내 입찰 목록" tabs; the second shows only listings you currently lead.
        self.lua.execute('''
            local mine=listing('B'); mine.myHighestBid=true
            ui:Refresh()
            reply('QueryTransferMarket',queries[#queries],{market={schemaVersion=1,serverNowUtcMs=900,
                listings={listing('A'),mine,listing('C')}},gold=9000})
            assert(#ui.Listings==3 and ui.ListFilter=='ALL')
            ui:SelectRow(2)
            ui:SelectListFilter('MY_BIDS')
            assert(#ui.Listings==1 and ui.Listings[1].listingId=='B' and ui.SelectedIndex==1,
                'only the top bid stays visible and remains selected')
            assert(ui.MyBidsTabButton.Entity.SpriteGUIRendererComponent.ImageRUID=='UI.BLUE_BUTTON_SAFE.ACCENT'
                and ui.MarketTabButton.Entity.SpriteGUIRendererComponent.ImageRUID=='UI.BLUE_BUTTON_SAFE.SECONDARY')
            assert(ui.MyBidsTabButton.Entity.TextGUIRendererComponent.Text=='translated:ui.market.tab_my_bids')
            -- A fresh read while the tab is open keeps the filter.
            ui:Refresh()
            reply('QueryTransferMarket',queries[#queries],{market={schemaVersion=1,serverNowUtcMs=900,
                listings={listing('A'),mine}},gold=9000})
            assert(ui.ListFilter=='MY_BIDS' and #ui.Listings==1 and #ui.AllListings==2)
            ui:SelectListFilter('ALL')
            assert(#ui.Listings==2 and ui.Listings[ui.SelectedIndex].listingId=='B')
        ''')

    def test_my_bids_tab_without_bids_says_so(self):
        self.lua.execute('''
            ui:SelectListFilter('MY_BIDS')
            assert(#ui.Listings==0 and ui.SelectedIndex==0)
            assert(ui.StatusText.Text=='translated:ui.market.my_bids_empty')
            _UILogic={SetSiblingIndex=function()end,GetSiblingIndex=function()return 0 end}
            ui.BalanceText.Entity={UITransformComponent={}}
            ui.CloseButton={Entity={UITransformComponent={}}}
            ui:Open()
            assert(ui.ListFilter=='ALL', 'a new visit starts on the market list')
        ''')

    def test_row_badge_marks_only_the_listings_you_lead(self):
        self.lua.execute('''
            local function rowEntity()
                local badge={Enable=false}
                local stars={}
                return {TextGUIRendererComponent={Text=''},SpriteGUIRendererComponent={},
                    GetChildByName=function(_,name)
                        if name=='BidBadge' then return badge end
                        if name=='AbilityRating' then return stars end
                    end}, badge
            end
            _PresentationAssetCatalogLogic.GetRuid=function(_,key)return key end
            local entity,badge=rowEntity()
            local mine=listing('B'); mine.myHighestBid=true
            authoredRenderRow(ui,{Entity=entity},mine,false)
            assert(badge.Enable and childTexts.BidBadge=='translated:ui.market.bid_badge')
            assert(childTexts.Source=='translated:ui.market.source_user_short')
            authoredRenderRow(ui,{Entity=entity},listing('A'),false)
            assert(not badge.Enable, 'another listing in the same row slot drops the mark')
        ''')

if __name__ == '__main__':
    unittest.main()
