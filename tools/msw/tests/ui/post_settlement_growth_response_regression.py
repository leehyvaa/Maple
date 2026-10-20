"""Post-settlement growth must consume only the exact request it issued."""
from pathlib import Path
import re
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class PostSettlementGrowthResponseRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("UIRequestWaitLogic")
        self.h.load_class(
            "PostSettlementGrowthQueueLogic",
            {
                "BeginWithSnapshotWithOptions",
                "BeginWithLoadWithOptions",
                "ClearActiveWithoutNavigate",
                "FinishQueue",
                "ContinueQueue",
                "FindCharacter",
                "CountPendingOffers",
                "OnSkillParentReturn", "TrackGrowthWait", "ObserveGrowthResult", "FinishGrowthIntent",
                "ApplyGrowthSnapshot", "RequestRecoverySnapshot", "StopUnconfirmedRecovery", "DecodeRecoverySnapshot",
            },
        )
        source = (
            ROOT
            / "RootDesk/MyDesk/Expedition/Presentation/PostSettlementGrowthQueueLogic.mlua"
        ).read_text(encoding="utf-8")
        body = re.search(
            r"\thandler OnPostSettlementGrowthRequestResult\([^\n]+\)\n(.*?)^\tend",
            source,
            re.M | re.S,
        ).group(1)
        self.lua = self.h.lua
        self.g = self.lua.globals()
        self.g._PostSettlementGrowthQueueLogic.OnPostSettlementGrowthRequestResult = (
            self.lua.eval("function(self,event)\n" + body + "\nend")
        )
        self.lua.execute(
            """
            requestSerial = 0
            loadCalls = 0
            resolveCalls = 0
            summaryCalls = 0
            continueCalls = 0
            finishCalls = 0
            navigations = 0
            syncLoad = false
            syncLoadMarker = ""
            loadRequestHistory = {}

            _UtilLogic = {
                NewGuid = function()
                    requestSerial = requestSerial + 1
                    return "guid-" .. tostring(requestSerial)
                end
            }
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function(_, topic, action, payload, expected) return payload end,
                DecodeObject = function(_, payload, action) return payload end
            }
            _UIScreenStateLogic = { Navigate = function() navigations = navigations + 1 end }
            _ToastPresenterLogic = {ShowLocalized=function() end}
            _HttpService = { JSONEncode = function(_, value) return "{}" end }
            function log(_) end
            function log_warning(_) end

            bridge = {}
            function bridge:RequestLoadCached(requestId, requireFresh)
                loadCalls = loadCalls + 1
                lastLoadRequest = requestId
                loadRequestHistory[loadCalls] = requestId
                assert(_PostSettlementGrowthQueueLogic.PendingLoadRequest == requestId,
                    "PendingLoadRequest must be set before RequestLoadCached")
                if syncLoad then
                    _PostSettlementGrowthQueueLogic:OnPostSettlementGrowthRequestResult({
                        Topic="REQUEST_RESULT",
                        Action="Load",
                        PayloadJson={
                            ok=true,
                            code="OK",
                            clientActionId=requestId,
                            payloadJson={characters={}, marker=syncLoadMarker}
                        }
                    })
                end
            end
            _PostSettlementGrowthQueueLogic.GetBridge = function() return bridge end
            _PostSettlementGrowthQueueLogic.FinishSettlement = function() return false end
            _PostSettlementGrowthQueueLogic.ShowLevelUpSummary = function(self, character, offer)
                summaryCalls = summaryCalls + 1
                summaryCharacter = character.characterId
                summaryOffer = offer.offerId
            end
            _GameRequestBridgeCharacterLogic = {
                RequestResolveLevelUp = function(_, bridgeArg, characterId, offerId, policyKind, requestId)
                    resolveCalls = resolveCalls + 1
                    lastResolveRequest = requestId
                    assert(_PostSettlementGrowthQueueLogic.PendingResolveRequest == requestId,
                        "PendingResolveRequest must be set before RequestResolveLevelUp")
                end
            }
            _ExpeditionMaintenanceGrowthPolicyLogic = {
                BuildPendingGrowthPlan = function()
                    return {kind="RESOLVE_LEVELUP", offerId="offer-B", policyKind="BALANCED"}
                end
            }
            """
        )

    def test_level_notice_acknowledgement_retains_a_newer_confirmed_target(self):
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('PostSettlementGrowthQueueLogic', {'ShowLevelUp', 'SendAcknowledgement', 'ConfirmAcknowledgement', 'ScheduleAcknowledgementRead', 'OnEndPlay'})
        source = (ROOT / 'RootDesk/MyDesk/Expedition/Presentation/PostSettlementGrowthQueueLogic.mlua').read_text(encoding='utf-8')
        body = re.search(r'\thandler OnExpeditionLevelAcknowledged\([^\n]+\)\n(.*?)^\tend', source, re.M | re.S).group(1)
        self.g._PostSettlementGrowthQueueLogic.OnExpeditionLevelAcknowledged = self.lua.eval(
            'function(self,event)\n' + body + '\nend')
        self.lua.execute('''
            local queue=_PostSettlementGrowthQueueLogic
            local requests, confirms={},{}
            queue.BuildLevelRewards=function() return {} end
            _HttpService.JSONDecode=function(_,payload)return payload end
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _NoticePopupLogic={ShowNotice=function(_,options)
                table.insert(confirms,options.onConfirm);return true
            end}
            _RewardAcquireOverlayLogic={Show=function()end}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            _GameRequestBridgeProfileLogic={RequestAcknowledgeExpeditionLevel=function(_,actualBridge,level,id)
                assert(actualBridge==bridge and queue.PendingAckRequest==id)
                table.insert(requests,{level=level,id=id})
            end}
            local function response(id,ok)
                queue:OnExpeditionLevelAcknowledged({Topic='REQUEST_RESULT',Action='AcknowledgeExpeditionLevel',
                    PayloadJson={clientActionId=id,ok=ok}})
            end
            queue:ShowLevelUp({level=2});confirms[1]()
            assert(#requests==1 and requests[1].level==2 and queue.PendingAckLevel==2)
            queue:ShowLevelUp({level=4});confirms[2]()
            assert(#requests==1 and queue.PendingAckLevel==4,'only one confirmation request may be in flight')
            response(requests[1].id,true)
            assert(queue.PendingAckLevel==4 and #requests==2 and requests[2].level==4,
                'older acknowledgement discarded the later level instead of sending it next')
            local newerId=requests[2].id
            response(requests[1].id,true)
            assert(queue.PendingAckRequest==newerId and queue.PendingAckLevel==4 and #requests==2)
            queue:ShowLevelUp({level=3});confirms[3]()
            assert(queue.PendingAckLevel==4,'a lower late confirmation must not lower the queued target')
            response(newerId,false)
            assert(queue.PendingAckRequest==newerId and queue.PendingAckLevel==4 and #requests==2,
                'unknown failure must retain target and original identity without replaying')
            queue:OnExpeditionLevelAcknowledged({Topic='REQUEST_RESULT',Action='GetResourceHud',PayloadJson={ok=true}})
            assert(#requests==2 and queue.PendingAckRequest==newerId)
            queue:OnExpeditionLevelAcknowledged({Topic='REQUEST_RESULT',Action='GetResourceHud',
                PayloadJson={ok=true,payloadJson={expedition={progression={acknowledgedLevel=4}}}}})
            assert(queue.PendingAckLevel==0 and queue.PendingAckRequest=='' and #requests==2)
            response('',true)
            assert(queue.PendingAckLevel==0 and #requests==2)
            queue:ShowLevelUp({level=5});confirms[4]()
            local endedId=requests[3].id
            queue:OnEndPlay()
            assert(queue.PendingAckRequest=='','engine session end must invalidate its acknowledgement reply')
            response(endedId,true)
            assert(queue.PendingAckLevel==5,'ended request must not consume a retained target')
        ''')

    def event(self, action, request_id, payload=None, ok=True, code="OK"):
        return self.lua.table_from(
            {
                "Topic": "REQUEST_RESULT",
                "Action": action,
                "PayloadJson": {
                    "ok": ok,
                    "code": code,
                    "clientActionId": request_id,
                    "payloadJson": payload or {},
                },
            },
            recursive=True,
        )

    def test_login_growth_resume_keeps_draft_priority_and_single_queue(self):
        self.h.load_class("HeadquartersExplorationEntryLogic", {
            "GetContext", "IsHome", "OfferSettlementRecovery"})
        self.h.load_class("PostSettlementGrowthQueueLogic", {"BeginWithSnapshot"})
        self.h.load_class("ExpeditionPresentationSupportLogic", {"SupportApplyExpeditionRequestEnvelope"})
        self.h.load_class("ManualSettlementRequestRecoveryLogic")
        self.h.load_class("UITransitionLogic", {
            "Request", "RequestPopup", "DispatchPendingRoute", "DispatchRoute", "HasRoute"})
        self.h.load_class("UIScreenCoordinatorLogic", {"SupportRegisterHubScreenHandlers"})
        self.h.load_class("HeadquartersUILogic", {"Open"})
        self.h.load_class("UIScreenStateLogic", {
            "Navigate", "OpenExclusive", "ResolveModalUnderlayPath", "IsMediumScreen", "IsPopupRoot",
            "HideModalRootsExcept", "ReleaseModalUnderlay", "RaiseModalAbove"})
        self.lua.execute("authoredStateNavigate=_UIScreenStateLogic.Navigate; authoredOpenExclusive=_UIScreenStateLogic.OpenExclusive")
        self.lua.execute(
            """
            -- Native navigation/JSON and the skill-plan catalog are explicit ports.
            -- HOME recovery and queue ownership execute their authored method bodies.
            local entry = _HeadquartersExplorationEntryLogic
            local q = _PostSettlementGrowthQueueLogic
            local routes, draftReads = {}, 0
            _UIScreenStateLogic.CurrentScreen = 'PRODUCT_HOME'
            _UIScreenStateLogic.Navigate = function(_, action, payload)
                table.insert(routes, {action=action,payload=payload})
            end
            _HttpService.JSONEncode = function(_, value) return value end
            entry.RegisteredContexts = {default={ScreenRoot={Enable=true},
                GetCurrentScreen=function() return 'HOME' end}}
            entry.BeginEntry = function() draftReads = draftReads + 1 end
            _ExpeditionMaintenanceGrowthPolicyLogic.BuildPendingGrowthPlan = function(_, snapshot, character)
                return {kind='SKILL_CHOICE', payload={characterId=character.characterId,offerId='offer-1'}}
            end
            local snapshot = {characters={{characterId='C1', pendingLevelUps={count=1}}},
                activeRun={state='CLAIMED',run={state='CLAIMED'}},pendingJobs={}}
            _UIScreenStateLogic.CurrentScreen = 'MANAGEMENT'
            entry:OfferSettlementRecovery(snapshot)
            assert(#routes==0 and not q.Active)
            _UIScreenStateLogic.CurrentScreen = 'PRODUCT_HOME'
            entry.Phase='READ'; entry:OfferSettlementRecovery(snapshot)
            assert(#routes==0 and not q.Active)
            entry.Phase='IDLE'
            snapshot.activeRun.run.settlementRecoveryState='BLOCKED_USER_CHOICE'
            entry:OfferSettlementRecovery(snapshot)
            assert(draftReads==1 and #routes==0 and not q.Active)
            snapshot.activeRun.run.settlementRecoveryState=nil
            entry:OfferSettlementRecovery(snapshot)
            assert(q.Active and q.ReturnAction=='OPEN_PRODUCT_HOME' and #routes==1)
            assert(routes[1].action=='OPEN_SKILL_CHOICE' and routes[1].payload.characterId=='C1')
            assert(routes[1].payload.returnMode=='POST_SETTLEMENT')
            entry:OfferSettlementRecovery(snapshot)
            assert(#routes==1 and draftReads==1)
            q:ClearActiveWithoutNavigate()
            snapshot.characters[1].pendingLevelUps.count=0
            entry:OfferSettlementRecovery(snapshot)
            assert(#routes==1 and not q.Active)

            -- Initial Load runs the real registered HOME route before its async fade.
            -- Engine entities, event delivery, animation and ancillary HQ reads are ports.
            local transition = _UITransitionLogic
            local hq = _HeadquartersUILogic
            local home = {Enable=false,Id='home',CanvasGroupComponent={Interactable=true}}
            local skill = {Enable=false,Id='skill'}
            -- SKILL_CHOICE is an M window, so opening it from HOME keeps HOME under its dim.
            _UIScreenDismissCatalogLogic={GetEntries=function() return {
                {screen='SKILL_CHOICE|RETIREMENT',owner='SKILL_CHOICE/Window',size='M'}} end}
            hq.ScreenRoot=home
            hq.EnsureInitialized=function() end
            hq.Navigate=function(_,section) hq.CurrentScreen=section end
            hq.GetBridge=function() return nil end
            hq.RefreshResourceHud=function() end
            hq.RefreshLeague=function() end
            _HeadquartersEnergyPurchaseUILogic={Close=function() end}
            _HeadquartersLifecycleSupportLogic={ScheduleEntryWarmup=function() end}
            _UIScreenStateLogic.RestoreProductHomeUnderlay=function() return false end
            _UIScreenStateLogic.OpenExclusive=authoredOpenExclusive
            _UIScreenStateLogic.CurrentLayer='MODAL'
            _UIScreenStateLogic.ProductHomeUnderlay=false
            _UIScreenRegistryLogic={ResolvePresentationRootPath=function(_,layer,screen) return screen end,
                ResolveModalRootPath=function(_,screen) return screen end}
            _EntityService={GetEntityByPath=function(_,path)
                if path=='PRODUCT_HOME' then return home elseif path=='SKILL_CHOICE' then return skill end
            end}
            _UIScreenStateLogic.Find=function(_,path) return _EntityService:GetEntityByPath(path) end
            _UIScreenStateLogic.HideModalRoots=function() home.Enable=false; skill.Enable=false end
            _UIScreenStateLogic.GetModalRootPaths=function() return {'PRODUCT_HOME','SKILL_CHOICE'} end
            _UIScreenStateLogic.HideLegacyControls=function() end
            _UIScreenStateLogic.SetEnabled=function(_,path,value)
                local root=_EntityService:GetEntityByPath(path); if root~=nil then root.Enable=value end
            end
            _UIScreenStateLogic.LogOwnershipInvariant=function() end
            _UIScreenStateLogic.PublishStateChanged=function() end
            _UIPresentationMotionLogic={PrepareScreenEnter=function() end}
            _UIScreenFocusPresenterLogic={ApplyOwner=function() end}
            _UIScreenHistoryLogic={}
            _UITransitionStatusLogic={SetBusy=function() end}
            _UILargeScreenLayoutLogic={PrepareCurrentLayout=function() end}
            _UIMotionPresetCatalogLogic={Resolve=function() return nil end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            local fadeTimers=0
            _TimerService={SetTimerRepeat=function() fadeTimers=fadeTimers+1; return fadeTimers end}
            transition.CaptureFadeRoot=function() return nil end
            transition.AbortInFlight=function(self) self.State='IDLE' end
            transition.Finish=function(self) self.State='IDLE' end
            transition.Routes={OPEN_PRODUCT_HOME={enabled=true},OPEN_SKILL_CHOICE={enabled=true}}
            local handlers={}
            _UIScreenCoordinatorLogic:SupportRegisterHubScreenHandlers(handlers)
            handlers.OPEN_SKILL_CHOICE=function(payload)
                _UIScreenStateLogic:OpenExclusive('SKILL_CHOICE'); skill.Enable=true
                table.insert(routes,{action='OPEN_SKILL_CHOICE',payload=payload})
            end
            transition.Ports={dispatch=function(action,payload) handlers[action](payload) end,
                known=function(action) return handlers[action]~=nil end}
            _UIScreenStateLogic.Navigate=authoredStateNavigate
            _UIPresentationEventBusLogic.Navigate=function(_,action,payload) transition:Request(action,payload) end
            entry.RegisteredContexts.default.ScreenRoot=home
            entry.RegisteredContexts.default.GetCurrentScreen=function() return hq.CurrentScreen end
            _UIScreenStateLogic.CurrentScreen='STARTUP'
            hq.CurrentScreen=''
            local initialOpened=false
            local snapshotValue=nil
            _UIPresentationEventBusLogic.DecodeObject=function(_,value) return value end
            _DimensionCrystalTooltipPresenterLogic={Remember=function() end}
            _ExpeditionPresentationViewRegistryLogic={GetContext=function() return {
                SetUiState=function() end,SetSnapshotJson=function(value) snapshotValue=value end,
                GetSnapshotJson=function() return snapshotValue end,ApplyResourceHud=function() end,
                GetHomeStartButton=function() return {Entity={TextGUIRendererComponent={}}} end,
                GetInitialMenuOpened=function() return initialOpened end,
                SetInitialMenuOpened=function(value) initialOpened=value end,
                OfferSettlementRecovery=function(value)
                    assert(home.Enable and hq.CurrentScreen=='HOME')
                    assert(_UIScreenStateLogic.CurrentScreen=='PRODUCT_HOME')
                    entry:OfferSettlementRecovery(value)
                end
            } end}
            snapshot.characters[1].pendingLevelUps.count=1
            _ExpeditionPresentationSupportLogic:SupportApplyExpeditionRequestEnvelope('default','Load',
                {ok=true,payloadJson=snapshot})
            assert(initialOpened and fadeTimers>0)
            assert(q.Active and #routes==2 and routes[2].action=='OPEN_SKILL_CHOICE')
            assert(_UIScreenStateLogic.CurrentScreen=='SKILL_CHOICE')
            assert(home.Enable and skill.Enable and _UIScreenStateLogic.ProductHomeUnderlay)
            assert(home.CanvasGroupComponent.Interactable==false)
            """
        )

    def test_wrong_resolve_response_cannot_consume_wait(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.Active = true
            q.WaitingResolve = true
            q.WaitingLoad = false
            q.PendingResolveRequest = "resolve-owned"
            q._T.resolveRecovery={requestId="resolve-owned",characterId="char-B",offerId="offer-B"}
            q:TrackGrowthWait("ResolveLevelUp","resolve-owned")
            q.CurrentCharacterId = "char-B"
            q.CurrentOfferId = "offer-B"
            q.LastResolvedOffer = nil
            """
        )
        payload = self.lua.table_from(
            {
                "characters": [
                    {
                        "characterId": "char-B",
                        "pendingLevelUps": {
                            "offersById": {
                                "offer-B": {"offerId": "offer-B", "state": "PENDING"}
                            }
                        },
                    }
                ]
            },
            recursive=True,
        )
        self.g._PostSettlementGrowthQueueLogic.OnPostSettlementGrowthRequestResult(
            self.g._PostSettlementGrowthQueueLogic,
            self.event("ResolveLevelUp", "resolve-other", payload),
        )
        self.assertTrue(self.g._PostSettlementGrowthQueueLogic.WaitingResolve)
        self.assertEqual(
            self.g._PostSettlementGrowthQueueLogic.PendingResolveRequest,
            "resolve-owned",
        )
        self.assertEqual(self.g.summaryCalls, 0)

    def test_wrong_load_response_cannot_consume_wait(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.Active = true
            q.WaitingLoad = true
            q.WaitingResolve = false
            q.PendingLoadRequest = "load-owned"
            q.ContinueQueue = function() continueCalls = continueCalls + 1 end
            """
        )
        self.g._PostSettlementGrowthQueueLogic.OnPostSettlementGrowthRequestResult(
            self.g._PostSettlementGrowthQueueLogic,
            self.event("Load", "load-other", self.lua.table_from({"characters": []}, recursive=True)),
        )
        self.assertTrue(self.g._PostSettlementGrowthQueueLogic.WaitingLoad)
        self.assertEqual(
            self.g._PostSettlementGrowthQueueLogic.PendingLoadRequest,
            "load-owned",
        )
        self.assertEqual(self.g.continueCalls, 0)

    def test_real_begin_and_continue_set_pending_ids_before_calls(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.PendingResolveRequest = "stale-resolve"
            q.PendingLoadRequest = "stale-load"
            q:BeginWithLoadWithOptions("OPEN_DUNGEON_EXPEDITION", false)
            assert(q.PendingResolveRequest == "")
            assert(q.PendingLoadRequest == lastLoadRequest)

            q.Active = true
            q.WaitingLoad = false
            q.WaitingResolve = false
            q.PendingLoadRequest = ""
            q.Snapshot = {
                characters = {{
                    characterId="char-B",
                    stats={str=10},
                    pendingLevelUps={count=1,offersById={["offer-B"]={offerId="offer-B",state="PENDING"}}}
                }}
            }
            q:ContinueQueue()
            assert(resolveCalls == 1)
            assert(q.PendingResolveRequest == lastResolveRequest)
            """
        )

    def test_matching_resolve_consumes_once_and_old_id_cannot_own_next_wait(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.Active = true
            q.WaitingResolve = true
            q.WaitingLoad = false
            q.PendingResolveRequest = "resolve-owned"
            q._T.resolveRecovery={requestId="resolve-owned",characterId="char-B",offerId="offer-B"}
            q:TrackGrowthWait("ResolveLevelUp","resolve-owned")
            q.CurrentCharacterId = "char-B"
            q.CurrentOfferId = "offer-B"
            q.LastResolvedOffer = {offerId="offer-B", state="RESOLVED"}
            """
        )
        payload = self.lua.table_from(
            {
                "characters": [
                    {
                        "characterId": "char-B",
                        "pendingLevelUps": {"count": 0, "offersById": {}},
                    }
                ],
                "marker": "owned-snapshot",
            },
            recursive=True,
        )
        event = self.event("ResolveLevelUp", "resolve-owned", payload)
        q = self.g._PostSettlementGrowthQueueLogic
        q.OnPostSettlementGrowthRequestResult(q, event)
        self.assertFalse(q.WaitingResolve)
        self.assertEqual(q.PendingResolveRequest, "")
        self.assertEqual(self.g.summaryCalls, 1)
        self.assertEqual(self.g.summaryCharacter, "char-B")
        self.assertEqual(self.g.summaryOffer, "offer-B")
        self.assertEqual(q.Snapshot.marker, "owned-snapshot")

        q.OnPostSettlementGrowthRequestResult(q, event)
        self.assertEqual(self.g.summaryCalls, 1)

        q.WaitingResolve = True
        q.PendingResolveRequest = "resolve-next"
        q.OnPostSettlementGrowthRequestResult(q, event)
        self.assertTrue(q.WaitingResolve)
        self.assertEqual(q.PendingResolveRequest, "resolve-next")
        self.assertEqual(self.g.summaryCalls, 1)

    def test_synchronous_cached_load_and_reload_use_preowned_request_ids(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.ContinueQueue = function() continueCalls = continueCalls + 1 end
            syncLoad = true
            syncLoadMarker = "initial"
            q:BeginWithLoadWithOptions("OPEN_DUNGEON_EXPEDITION", false)
            assert(loadCalls == 1)
            assert(string.find(loadRequestHistory[1], "growth-q-load-", 1, true) == 1)
            assert(q.PendingLoadRequest == "" and not q.WaitingLoad)
            assert(q.Snapshot.marker == "initial" and continueCalls == 1)

            syncLoadMarker = "reload"
            q.WaitingResolve = true
            q.PendingResolveRequest = "resolve-in-flight"
            q:OnSkillParentReturn()
            assert(loadCalls==1,"child return cannot start a conflicting load while resolve is outstanding")
            q.WaitingResolve=false;q.PendingResolveRequest=""
            q:OnSkillParentReturn()
            assert(loadCalls == 2)
            assert(string.find(loadRequestHistory[2], "growth-q-reload-", 1, true) == 1)
            assert(q.PendingLoadRequest == "" and not q.WaitingLoad)
            assert(not q.WaitingResolve and q.PendingResolveRequest == "")
            assert(q.Snapshot.marker == "reload" and continueCalls == 2)
            """
        )

    def test_begin_clear_finish_and_matching_failure_release_ids(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            local realContinue = q.ContinueQueue
            q.ContinueQueue = function() end
            q.PendingResolveRequest = "old-r"
            q.PendingLoadRequest = "old-l"
            q:BeginWithSnapshotWithOptions({characters={}}, "OPEN_DUNGEON_EXPEDITION", false)
            assert(q.PendingResolveRequest == "" and q.PendingLoadRequest == "")
            q.ContinueQueue = realContinue

            q.PendingResolveRequest = "clear-r"
            q.PendingLoadRequest = "clear-l"
            q.Snapshot = {characters={}}
            q:ClearActiveWithoutNavigate()
            assert(q.PendingResolveRequest == "" and q.PendingLoadRequest == "")

            q.Active = true
            q.WaitingResolve = true
            q.WaitingLoad = true
            q.PendingResolveRequest = "finish-r"
            q.PendingLoadRequest = "finish-l"
            q.Snapshot = {characters={}}
            q.ReturnAction = "OPEN_DUNGEON_EXPEDITION"
            q:FinishQueue()
            assert(not q.Active and not q.WaitingResolve and not q.WaitingLoad)
            assert(q.PendingResolveRequest == "" and q.PendingLoadRequest == "")
            assert(navigations == 1)

            q.Active = true
            q.WaitingResolve = true
            q.PendingResolveRequest = "failure-owned"
            q._T.resolveRecovery={requestId="failure-owned",characterId="char-B",offerId="offer-B"}
            q:TrackGrowthWait("ResolveLevelUp","failure-owned")
            q.FinishQueue = function(self)
                finishCalls = finishCalls + 1
                self.Active = false
                self.WaitingResolve = false
                self.WaitingLoad = false
                self.PendingResolveRequest = ""
                self.PendingLoadRequest = ""
            end
            """
        )
        self.g._PostSettlementGrowthQueueLogic.OnPostSettlementGrowthRequestResult(
            self.g._PostSettlementGrowthQueueLogic,
            self.event("ResolveLevelUp", "failure-owned", ok=False, code="SAVE_FAILED"),
        )
        self.assertEqual(self.g.finishCalls, 0)
        self.assertEqual(self.g.navigations, 2)
        self.assertEqual(self.g._PostSettlementGrowthQueueLogic.Phase, "ERROR")
        self.assertEqual(self.g._PostSettlementGrowthQueueLogic.PendingResolveRequest, "")
        self.assertFalse(self.g._PostSettlementGrowthQueueLogic.WaitingResolve)
        self.assertEqual(self.g._PostSettlementGrowthQueueLogic._T.resolveRecovery.requestId,"failure-owned")


if __name__ == "__main__":
    unittest.main(verbosity=2)
