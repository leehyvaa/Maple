"""Execute authored entry-loading code with deterministic resource/RPC scheduling."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class EntryLoadingRegression(unittest.TestCase):
    def test_headquarters_group_stays_closed_until_loading_then_home_navigation(self):
        self.h.load_class("HeadquartersUILogic", {"InitializeGroupVisibility", "Open"})
        self.h.load_class("UIScreenCoordinatorLogic", {"OnUpdate"})
        self.lua.execute("""
            local home,settings={Enable=true},{Enable=true}
            local activated,covered=false,false
            local group=setmetatable({GetChildByName=function(_,name)
                return name=='ScreenRoot' and home or settings
            end},{__newindex=function(_,key,value)
                assert(key=='Enable')
                if value then
                    assert(covered and not settings.Enable,
                        'group became visible before loading covered startup')
                end
                activated=value
            end})
            _EntityService={GetEntityByPath=function(_,path)
                assert(path=='/ui/HeadquartersUI'); return group
            end}
            local view=_HeadquartersUILogic
            view:InitializeGroupVisibility()
            assert(not activated and not home.Enable and not settings.Enable)
            view.ScreenRoot=home
            view.EnsureInitialized=function()end
            view.Navigate=function()end
            view.RefreshFeatures=function()end
            view.RefreshResourceHud=function()end
            view.RefreshLeague=function()end
            _HeadquartersEnergyPurchaseUILogic={Close=function()end}
            _HeadquartersLifecycleSupportLogic={ScheduleEntryWarmup=function()end}
            _UIScreenStateLogic={Ready=true}
            _IllustratedLoadingLogic={Begin=function(_,mode)
                assert(mode=='STARTUP' and not activated)
                covered=true
            end}
            local coordinator=_UIScreenCoordinatorLogic
            coordinator.StartupPending=true
            coordinator.Route=function(_,action)
                assert(action=='OPEN_PRODUCT_HOME' and covered)
                view:Open('HOME')
            end
            coordinator:OnUpdate(0.016)
            assert(activated and home.Enable and not settings.Enable)
            -- Settings remains available for later normal navigation.
            settings.Enable=true
            assert(settings.Enable)
        """)

    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("AvatarAppearanceUILogic")
        self.lua.execute("""
            _UtilLogic.ElapsedSeconds = 100
            PreloadResultStatus = {Success=1, Failure=2}
            timers = {}
            _TimerService = {
                SetTimerOnce=function(self, fn) table.insert(timers, fn); return #timers end,
                ClearTimer=function(self, id) timers[id]=false end
            }
            loads = {}
            _ResourceService = {
                PreloadAsync=function(self, ruids, done)
                    table.insert(loads, {ruids=ruids, done=done})
                end
            }
            _AvatarAppearanceUILogic:OnBeginPlay()
            function complete_load(index, fail)
                local statuses = {}
                for i=1,#loads[index].ruids do statuses[i] = fail and 2 or 1 end
                loads[index].done(statuses)
            end
            bridge = setmetatable({_T={entryCacheEpoch=0, entryDomainStamp='v1'}}, {__index=_GameRequestBridgeComponent})
            requests, delivered = {}, {}
            _GameRequestBridgeSessionLogic.RequestScreenData = function(self, b, scope, id)
                table.insert(requests, {scope=scope, id=id})
            end
            _GameRequestBridgeSupportLogic.ApplyResult = function(self,b,op,ok,code,key,json,version,id)
                table.insert(delivered, {id=id, json=json})
            end
            -- 2026-09-27 cycle plan P2: the component delivers results through the ports that the client
            -- composition root installs; wire the same support applier the root installs.
            bridge.LoadPort = function(id) end
            bridge.MailChangedPort = function() end
            bridge.ResultPort = function(op,ok,code,key,json,version,id)
                _GameRequestBridgeSupportLogic:ApplyResult(bridge,op,ok,code,key,json,version,id)
            end
        """)

    def test_overlapping_preloads_share_resources_and_reject_old_navigation(self):
        self.lua.execute("""
            local a = _AvatarAppearanceUILogic
            oldCalls, newCalls = 0, 0
            a:PreloadAppearance({bodyRuid='body', capRuid='cap'}, function() oldCalls=oldCalls+1 end)
            a:ResetSession()
            a:PreloadAppearance({bodyRuid='body', capRuid='cap'}, function(ok)
                assert(ok); newCalls=newCalls+1
            end)
            assert(#loads == 1 and #loads[1].ruids == 2)
            complete_load(1)
            assert(oldCalls == 0 and newCalls == 1)
            assert(a.CachedRuids.body and a.CachedRuids.cap)
        """)

    def test_missing_first_slot_does_not_skip_later_resources_and_failure_retries(self):
        self.lua.execute("""
            local a = _AvatarAppearanceUILogic
            a:PreloadAppearance({hairRuid='hair'}, function(ok) assert(not ok) end)
            assert(#loads == 1 and loads[1].ruids[1] == 'hair')
            complete_load(1, true)
            assert(not a.CachedRuids.hair)
            a:PreloadAppearance({hairRuid='hair'}, function(ok) assert(ok) end)
            assert(#loads == 2)
            complete_load(2)
            assert(a.CachedRuids.hair)
        """)

    def test_previous_world_session_cannot_populate_new_cache(self):
        self.lua.execute("""
            local a = _AvatarAppearanceUILogic
            callbacks = 0
            a:PreloadAppearance({bodyRuid='old'}, function() callbacks=callbacks+1 end)
            a:OnEndPlay()
            a:OnBeginPlay()
            complete_load(1)
            assert(callbacks == 0 and a.CachedRuids.old == nil)
        """)

    def test_reusing_applied_avatar_cancels_pending_different_appearance(self):
        self.lua.execute("""
            local a = _AvatarAppearanceUILogic
            avatar = {Id='cell', Name='cell', Enable=true, Parent={EnabledInHierarchy=true},
                CostumeManagerComponent={}}
            local first, second = {bodyRuid='first'}, {bodyRuid='second'}
            a:Apply(avatar, first)
            assert(a:IsApplied(avatar, first))
            a:ApplyVisible(avatar, second)
            a:FlushVisibleQueue()
            a:ApplyVisible(avatar, first)
            complete_load(1)
            assert(avatar.Enable and avatar.CostumeManagerComponent.CustomBodyEquip == 'first')
            avatar.CostumeManagerComponent.CustomBodyEquip = 'external'
            assert(not a:IsApplied(avatar, first))
        """)

    def test_pending_avatar_stays_hidden_when_a_caller_enables_it(self):
        # (2026-10-17) The maintenance quick panel enabled its avatar and re-rendered while the costume was still
        # loading; the pending branch returned without hiding it, so the bare default body showed for ~0.5 s.
        self.lua.execute("""
            local a = _AvatarAppearanceUILogic
            local avatar = {Id='quick', Name='quick', Enable=false, Parent={EnabledInHierarchy=true},
                CostumeManagerComponent={}}
            local look = {bodyRuid='body', hairRuid='hair'}
            a:ApplyVisible(avatar, look)
            a:FlushVisibleQueue()
            avatar.Enable = true
            a:ApplyVisible(avatar, look)
            assert(avatar.Enable == false, 'pending avatar must stay hidden')
            complete_load(1)
            assert(avatar.Enable and avatar.CostumeManagerComponent.CustomHairEquip == 'hair')
        """)

    def test_hidden_cell_never_starts_resource_loading(self):
        self.lua.execute("""
            local a = _AvatarAppearanceUILogic
            local avatar = {Id='hidden', Parent={EnabledInHierarchy=false}}
            a:ApplyVisible(avatar, {bodyRuid='hidden-body'})
            a:FlushVisibleQueue()
            assert(#loads == 0 and avatar.Enable == false)
        """)

    def test_scoped_cache_hits_do_not_extend_freshness_or_supply_member_data(self):
        self.lua.execute("""
            local cache = _GameRequestBridgeSessionLogic
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'warm')
            bridge:ObserveDispatchResult('GetDispatchData', true, 'overview', 1, 'warm', 'v1')
            _UtilLogic.ElapsedSeconds = 104
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'open')
            assert(#requests == 1 and delivered[1].id == 'open')
            cache:RequestCachedDispatch(bridge, 'DISPATCH_MEMBERS', 'members')
            assert(#requests == 2 and requests[2].scope == 'DISPATCH_MEMBERS')
            _UtilLogic.ElapsedSeconds = 105
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'expired')
            assert(#requests == 3)
        """)

    def test_inflight_warmup_fans_out_to_live_request_identity(self):
        self.lua.execute("""
            local cache = _GameRequestBridgeSessionLogic
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'entry-warm-1')
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'live-1')
            assert(#requests == 1)
            _GameRequestBridgeComponent.ReceiveVersionedResult(bridge, 'GetDispatchData', true,
                'OK', '', 'overview', 1, 'entry-warm-1', 'v1')
            assert(#delivered == 2)
            assert(delivered[1].id == 'entry-warm-1' and delivered[2].id == 'live-1')
            assert(bridge._T.dispatchPending['entry-warm-1'] == nil)
        """)

    def test_slow_shared_read_keeps_waiters_after_cache_deadline(self):
        self.lua.execute("""
            local cache = _GameRequestBridgeSessionLogic
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'warm')
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'waiting')
            _UtilLogic.ElapsedSeconds = 106
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'newer')
            assert(#requests == 2)
            _GameRequestBridgeComponent.ReceiveVersionedResult(bridge, 'GetDispatchData', true,
                'OK', '', 'slow', 1, 'warm', 'v1')
            assert(delivered[2].id == 'waiting')
            assert(bridge._T.dispatchCache.DISPATCH_OVERVIEW == nil)
        """)

    def test_dependency_change_or_explicit_invalidation_prevents_late_cache_store(self):
        self.lua.execute("""
            local cache = _GameRequestBridgeSessionLogic
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'old')
            bridge:ObserveDispatchResult('EquipItem', true, '', 2, 'mutation', 'v2')
            bridge:ObserveDispatchResult('GetDispatchData', true, 'old-json', 1, 'old', 'v1')
            assert(bridge._T.dispatchCache.DISPATCH_OVERVIEW == nil)
            cache:RequestCachedDispatch(bridge, 'DISPATCH_OVERVIEW', 'new')
            _GameRequestBridgeComponent.InvalidateSnapshotCache(bridge, 'character-meta')
            bridge:ObserveDispatchResult('GetDispatchData', true, 'new-json', 1, 'new', 'v1')
            assert(bridge._T.dispatchCache.DISPATCH_OVERVIEW == nil)
        """)

    def test_home_warmup_is_bounded_to_selected_squad_and_initial_rows(self):
        self.h.load_class(
            "HeadquartersLifecycleSupportLogic",
            {"WarmEntryAppearances", "ScheduleEntryWarmup", "Install", "GetContext"},
        )
        self.lua.execute("""
            _ExpeditionMaintenanceUILogic = {SelectedCharacterId='c099'}
            _HeadquartersExplorationEntryLogic = {UpdateBadge=function() end}
            warmed = nil
            _AvatarAppearanceUILogic.PreloadAppearances = function(self, appearances) warmed=appearances end
            local snapshot = {characters={}, squads={{memberIds={'c020','c021','c022'}}}}
            for i=1,100 do
                local id=string.format('c%03d',i)
                table.insert(snapshot.characters,{characterId=id, renderAppearance={bodyRuid=id}})
            end
            _HeadquartersLifecycleSupportLogic:WarmEntryAppearances(snapshot)
            assert(#warmed == 8)
            local ids={}
            for _, appearance in ipairs(warmed) do ids[appearance.bodyRuid]=true end
            assert(ids.c099 and ids.c001 and ids.c004 and ids.c020 and not ids.c005)
            -- Install a "default" context exposing exactly the keys ScheduleEntryWarmup reads
            -- (GetTemp / ScreenRoot / GetCurrentScreen / GetBridge), mirroring the facade builder.
            local homeTemp = {}
            local home = {_T=homeTemp, ScreenRoot={Enable=true}, CurrentScreen='HOME'}
            local context = {
                GetTemp=function() return homeTemp end,
                ScreenRoot=home.ScreenRoot,
                GetCurrentScreen=function() return home.CurrentScreen end,
                GetBridge=function() return home.GetBridge() end,
            }
            _HeadquartersLifecycleSupportLogic:Install("default", context)
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME'}
            home.GetBridge=function() error('closed HOME must not request data') end
            _HeadquartersLifecycleSupportLogic:ScheduleEntryWarmup("default")
            home.ScreenRoot.Enable=false
            timers[homeTemp.entryWarmTimer]()
            -- A return to HOME reuses the finished warm-up: the same roster read is neither decoded
            -- nor preloaded again, and the dispatch head start is taken once per session.
            home.ScreenRoot.Enable=true
            local bridge={CachedSnapshotJson='{"roster":1}', _T={}}
            home.GetBridge=function() return bridge end
            local decodes, dispatchReads = 0, 0
            _HttpService={JSONDecode=function() decodes=decodes+1 return snapshot end}
            _GameRequestBridgeSessionLogic={RequestCachedDispatch=function(self, b, scope)
                dispatchReads=dispatchReads+1
                b._T.dispatchCache={[scope]={started=0}}
            end}
            _ResourceService={PreloadAsync=function() end}
            _ExpeditionDispatchBackgroundSupportLogic={GetDefaultDungeonSelectionBackgroundRuid=function() return 'bg' end}
            _ExpeditionMaintenanceUILogic._T={}
            for visit=1,2 do
                warmed=nil
                _HeadquartersLifecycleSupportLogic:ScheduleEntryWarmup("default")
                timers[homeTemp.entryWarmTimer]()
                assert((warmed ~= nil) == (visit == 1), 'visit ' .. visit)
            end
            assert(decodes == 1 and dispatchReads == 1, decodes .. '/' .. dispatchReads)
            -- A roster the maintenance screen already decoded is reused instead of decoded again.
            bridge.CachedSnapshotJson='{"roster":2}'
            _ExpeditionMaintenanceUILogic._T.maintenanceSnapshotJson=bridge.CachedSnapshotJson
            _ExpeditionMaintenanceUILogic.Snapshot=snapshot
            _HeadquartersLifecycleSupportLogic:ScheduleEntryWarmup("default")
            timers[homeTemp.entryWarmTimer]()
            assert(decodes == 1 and warmed ~= nil)
        """)

    def test_maintenance_shell_precedes_synchronous_cache_and_cancels_on_exit(self):
        self.h.load_class('ExpeditionMaintenanceInteractionSupportLogic', {'SupportOpen', 'SupportResetSession', 'Install', 'GetContext'})
        self.h.load_class('ExpeditionMaintenanceUILogic', {'OnUpdate'})
        self.lua.execute("""
            local support=_ExpeditionMaintenanceInteractionSupportLogic
            support.EquipmentConfirmPopup={Enable=false}
            support.EquipmentConfirmButton={Entity={Enable=true}}
            local view={_T={}, ScreenRoot={Enable=false}, StatusText={}, CurrentTab='CHARACTER',
                SnapshotLoadSerial=0, AvatarApplySerial=0, AvatarSettleTimerId=0, ActiveSkillTooltipIndex=0}
            support:Install('default', {
                ScreenRoot=view.ScreenRoot,
                StatusText=view.StatusText,
                GetTemp=function() return view._T end,
                GetBridge=function() return view.Bridge end,
                SetBridge=function(value) view.Bridge=value end,
                GetCurrentTab=function() return view.CurrentTab end,
                SetReturnRoute=function(value) view.ReturnRoute=value end,
                SetPendingReleaseVersion=function(value) view.PendingReleaseVersion=value end,
                SetPendingCharacterAction=function(value) view.PendingCharacterAction=value end,
                GetAvatarSettleTimerId=function() return view.AvatarSettleTimerId end,
                SetAvatarSettleTimerId=function(value) view.AvatarSettleTimerId=value end,
                GetCharacterAvatar=function() return view.CharacterAvatar end,
                BumpSnapshotLoadSerial=function() view.SnapshotLoadSerial=view.SnapshotLoadSerial+1 end,
                BumpAvatarApplySerial=function() view.AvatarApplySerial=view.AvatarApplySerial+1 end,
                FindCharacter=function() return nil end,
            })
            local reveals=0
            _ExpeditionMaintenanceGridPresenterLogic={ResetSession=function() end,
                PrepareEquipmentReveal=function()
                    assert(not view.ScreenRoot.Enable, "reveal must arm before reopening root")
                    reveals=reveals+1
                end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            requestsStarted, applied=0,0
            view.Bridge={RequestLoadCached=function(self,id)
                assert(view.ScreenRoot.Enable)
                requestsStarted=requestsStarted+1
                view._T.maintenancePendingPayload='cached-snapshot'
            end}
            view.ApplyLoadedSnapshot=function(self,payload)
                assert(payload=='cached-snapshot')
                applied=applied+1
            end
            local busy=true
            _UITransitionStatusLogic={IsIdle=function() return not busy end,IsSwapSettled=function() return not busy end}
            -- The authored queued read registers its presentation wait before sending.
            view.TrackMaintenanceWait=_ExpeditionMaintenanceUILogic.TrackMaintenanceWait
            local update=_ExpeditionMaintenanceUILogic.OnUpdate
            support:SupportOpen('default')
            assert(view.ScreenRoot.Enable and requestsStarted==0 and applied==0)
            update(view,0.016)
            update(view,0.016)
            assert(requestsStarted==0 and applied==0, 'the read and its decode must not freeze the opening fade')
            busy=false
            update(view,0.016)
            assert(requestsStarted==1 and applied==0)
            assert(view._T.waitOwner~=nil, 'queued read must own its presentation wait')
            update(view,0.016)
            assert(applied==1 and view._T.maintenancePendingPayload==nil)
            support:SupportOpen('default')
            update(view,0.016)
            support:SupportResetSession('default')
            update(view,0.016)
            assert(applied==1, 'response queued before exit must not render after reset')
            support:SupportOpen('default')
            support:SupportResetSession('default')
            update(view,0.016)
            assert(requestsStarted==2, 'leaving before next frame must cancel queued read')
            view.ScreenRoot.Enable=false
            view.CurrentTab='GROWTH_ITEMS'
            support:SupportOpen('default')
            assert(reveals==0, 'storage reopening keeps its original presentation')
            view.ScreenRoot.Enable=false
            view.CurrentTab='EQUIPMENT'
            support:SupportOpen('default')
            assert(reveals==1, 'retained equipment tab must replay its entrance')
        """)

    def test_queued_open_read_absorbs_a_pending_reconcile_instead_of_sending_an_empty_id(self):
        self.h.load_class('ExpeditionMaintenanceUILogic', {'OnUpdate'})
        self.lua.execute("""
            local view=_ExpeditionMaintenanceUILogic
            view._T={maintenanceRequestIds={}}
            view.ScreenRoot={Enable=true};view.StatusText={};view.ActiveSkillTooltipIndex=0
            view.PolicyEditorMode='PRESET';view.CustomCharacterId=''
            _ExpeditionMaintenanceInteractionSupportLogic={PendingEquipmentAction=''}
            local sent={}
            view.Bridge={RequestLoadCached=function(_,id,fresh) table.insert(sent,{id=id,fresh=fresh}) end}
            _UITransitionStatusLogic={IsIdle=function() return true end,IsSwapSettled=function() return true end}
            _UtilLogic.ElapsedSeconds=5
            view._T.maintenanceLoadQueued=true;view._T.maintenanceLoadId='ui-open-1'
            view._T.maintenanceNeedsReload=true
            view:OnUpdate(0.016);view:OnUpdate(0.016)
            assert(#sent==1 and sent[1].id=='ui-open-1' and sent[1].fresh==true, #sent)
            assert(view._T.maintenanceNeedsReload==false and view._T.maintenanceLoadQueued==false)
            -- An ID cleared by some other reply is replaced, never sent empty.
            view._T.maintenanceLoadQueued=true;view._T.maintenanceLoadId=''
            view:OnUpdate(0.016)
            assert(#sent==2 and sent[2].id~='' and sent[2].id==view._T.maintenanceLoadId)
        """)

    def test_maintenance_cached_preview_only_stands_in_for_a_slow_fresh_read(self):
        self.h.load_class('ExpeditionMaintenanceUILogic', {'OnUpdate'})
        self.lua.execute("""
            local view=_ExpeditionMaintenanceUILogic
            view._T={}
            view.ScreenRoot={Enable=true}
            view.StatusText={}
            view.ActiveSkillTooltipIndex=0
            sent, applied, fillOpen = 0, {}, false
            view.Bridge={RequestLoadCached=function() sent=sent+1 end}
            view.ApplyLoadedSnapshot=function(self, payload) table.insert(applied, payload) end
            _UITransitionStatusLogic={IsIdle=function() return true end,IsSwapSettled=function() return true end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_, key)
                assert(key=='MAINTENANCE_PREVIEW_FALLBACK_SECONDS'); return 0.6 end}
            _UIProgressiveFillLogic={IsOpen=function(_, owner) return owner=='MANAGEMENT_GALLERY' and fillOpen end}
            _PresentationCopyCatalogLogic={Text=function(_, key) return key end}
            local function arm(now)
                _UtilLogic.ElapsedSeconds=now
                view._T.maintenanceLoadQueued=true
                view._T.maintenancePendingPayload='preview'
                view._T.maintenancePendingIsPreview=true
                view._T.maintenancePreview=false
            end
            local function fresh()
                view._T.maintenancePendingPayload='fresh'
                view._T.maintenancePendingIsPreview=false
                view._T.maintenancePreview=false
            end
            -- A fresh read that lands inside the fallback window replaces the preview: one paint only.
            arm(100)
            view:OnUpdate(0.016)
            assert(sent==1 and #applied==0, 'the read goes out first once the swap has settled')
            _UtilLogic.ElapsedSeconds=100.3
            view:OnUpdate(0.016)
            assert(#applied==0, 'preview must wait for the fresh read')
            fresh()
            view:OnUpdate(0.016)
            assert(#applied==1 and applied[1]=='fresh')
            -- A slow read lets the preview stand in; the late read then waits for the preview's cards.
            applied={}
            arm(200)
            view:OnUpdate(0.016)
            _UtilLogic.ElapsedSeconds=200.7
            view:OnUpdate(0.016)
            assert(#applied==1 and applied[1]=='preview' and view._T.maintenancePreview==true)
            fillOpen=true
            view._T.maintenancePendingPayload='fresh'
            view._T.maintenancePendingIsPreview=false
            view:OnUpdate(0.016)
            assert(#applied==1, 'fresh read must not repaint while preview cards are still filling')
            fillOpen=false
            view:OnUpdate(0.016)
            assert(#applied==2 and applied[2]=='fresh')
        """)


    def test_snapshot_decodes_are_shared_but_nested_mutations_are_isolated(self):
        self.h.load_class("UIPresentationEventBusLogic")
        self.h.load_class("UIPresentationBridgeSupportLogic")
        self.lua.execute("""
            local bus = _UIPresentationEventBusLogic
            local raw = '{"characters":[{"id":"c1"}]}'
            local source = _HttpService:JSONDecode(raw)
            bus:RememberSnapshot(raw, source)
            source.characters[1].id = 'modified-source'
            local decode = _HttpService.JSONDecode
            local calls = 0
            _HttpService.JSONDecode = function(self, text)
                calls = calls + 1; return decode(self, text)
            end
            local first = bus:DecodeObject(raw, 'Load')
            first.characters[1].id = 'modified-consumer'
            assert(bus:DecodeObject(raw, 'Load').characters[1].id == 'c1')
            assert(calls == 0)
            assert(bus:DecodeObject('{"version":2}', 'Load').version == 2)
            assert(calls == 1)
            bus:RememberSnapshot('{"version":2}', {version=2})
            assert(bus:DecodeObject(raw, 'Load').characters[1].id == 'c1')
            assert(calls == 2, 'only the most recent snapshot is retained')
            bus:OnEndPlay()
            bus:DecodeObject('{"version":2}', 'Load')
            assert(calls == 3, 'world exit must clear the snapshot')
        """)

    def test_hud_moves_above_map_without_covering_later_dialogs(self):
        self.h.load_class("PartyStatusHudUILogic", {"PresentManual"})
        self.lua.execute("""
            local hud, map, dialog = {UITransformComponent={}}, {UITransformComponent={}}, {}
            local order = {hud.UITransformComponent, map.UITransformComponent, dialog}
            local writes = 0
            _EntityService = {GetEntityByPath=function(self, path)
                return path == '/ui/ManualExplorationUI' and map or hud
            end}
            _UILogic = {
                GetSiblingIndex=function(self, target)
                    for i, value in ipairs(order) do if value == target then return i end end
                end,
                SetSiblingIndex=function(self, target, index)
                    table.remove(order, self:GetSiblingIndex(target))
                    table.insert(order, index, target); writes = writes + 1
                end
            }
            _PartyStatusHudViewPolicyLogic = {BuildManualPresentDto=function()
                return {playerRows={{memberIndex=1},{memberIndex=2},{memberIndex=3}}}
            end}
            local rows = 0
            _PartyStatusHudPresenterLogic = {ApplyMemberRow=function() rows=rows+1 end,
                ClearMapHpPresentation=function()end,ApplyStatuses=function()end}
            _LowHealthVignettePresenterLogic={Clear=function()end,ReportSupply=function()end,ReportMemberHp=function()end}
            _SupplyBlackoutOverlayLogic={Clear=function()end,ReportStarving=function()end}
            local view = _PartyStatusHudUILogic
            view.ScreenRoot = {}
            view.CommonStatusRoot = {}
            view.PlayerPartyRoot = {GetChildByName=function() return nil end}
            view.RivalPartyRoot = {}
            view.ApplyExplorationLayout = function() end
            view:PresentManual({})
            assert(order[1] == map.UITransformComponent and order[2] == hud.UITransformComponent)
            assert(order[3] == dialog and rows == 3)
            view:PresentManual({})
            assert(writes == 1, 'already-front HUD must not move again')
            view.Owner = 'MANUAL_REPLAY'
            view:PresentManual({})
            assert(rows == 6 and view.Owner == 'MANUAL_REPLAY')
        """)

    def test_manual_projection_omits_empty_resource_events_and_copies_nonempty(self):
        self.h.load_class("PlayerRunStateClientProjectionSupportLogic", {"ProjectClientPlayerParty"})
        self.lua.execute("""
            local projection = _PlayerRunStateClientProjectionSupportLogic
            _ExplorationJournalDomainLogic = {ProjectFootprints=function() return {} end,
                ProjectOwnFootprints=function()return {}end}
            _ExplorationRuleCatalogLogic = {GetInteger=function() return 100 end}
            _ExplorationPartyHpDomainLogic = {BuildOrderedMemberHpSummary=function()
                return {ok=true, averageMemberHpPercent=100, members={{memberIndex=1}}}
            end}
            projection.BuildPlayerMemberHud=function() return {schemaVersion=1} end
            projection.ProjectClientEncounter=function() return {kind='NONE'} end
            projection.ProjectClientPendingActivity=projection.ProjectClientEncounter
            projection.ProjectClientCargo=function() return {schemaVersion=1} end
            projection.ProjectClientDiscoveredNodeTypes=projection.ProjectClientCargo
            projection.ProjectClientTraceIntel=projection.ProjectClientEncounter
            _TreasureChestDomainLogic={HasKey=function() return false end}
            _AsyncSnapshotLogic={CopyValue=function(self,value) return copy(value) end}
            local party={resourceDeltas={}, resourceDeltaSequence=7}
            local dto=projection:ProjectClientPlayerParty(nil,party)
            assert(dto.resourceDeltas == nil and dto.resourceDeltaSequence == 7)
            party.resourceDeltas={{sequence=8, resourceId='supply', delta=-10}}
            dto=projection:ProjectClientPlayerParty(nil,party)
            assert(dto.resourceDeltas[1].delta == -10)
            dto.resourceDeltas[1].delta=999
            assert(party.resourceDeltas[1].delta == -10)
        """)


    def test_merged_snapshot_cache_reuses_exact_payload_and_accepts_new_versions(self):
        self.h.load_class("UIPresentationEventBusLogic")
        self.h.load_class("UIPresentationBridgeSupportLogic")
        self.lua.execute("""
            local support, bus = _GameRequestBridgeSupportLogic, _UIPresentationEventBusLogic
            bridge.CachedStaticContentJson = ''
            local full = _HttpService:JSONEncode({characters={{id='c1'}},activeRun={version=1},
                dungeons={{id='d1'}},skillRules={v=1},growthPolicyRules={v=1},squadRules={v=1}})
            assert(support:MergeSnapshotStaticContent(bridge,full) == full)
            bridge.SnapshotCacheValid, bridge.CachedSnapshotJson = true, full
            local decode = _HttpService.JSONDecode
            _HttpService.JSONDecode = function() error('exact cached payload must not decode again') end
            assert(support:MergeSnapshotStaticContent(bridge,full) == full)
            _HttpService.JSONDecode = decode
            local changed = '{"characters":[{"id":"c2"}],"activeRun":{"version":2}}'
            local merged = support:MergeSnapshotStaticContent(bridge,changed)
            local dto = bus:DecodeObject(merged,'Load')
            assert(dto.characters[1].id == 'c2' and dto.activeRun.version == 2)
            assert(dto.dungeons[1].id == 'd1' and dto.skillRules.v == 1)
            dto.dungeons[1].id='consumer-change'
            assert(bus:DecodeObject(merged,'Load').dungeons[1].id == 'd1')
        """)


    def test_claim_snapshot_restores_cached_rules_for_existing_skill_choice(self):
        # Server DTOs/JSON are ports; merge and the downstream growth plan are authored methods.
        for name, methods in {
            "UIPresentationBridgeSupportLogic": {"RememberSnapshot"},
            "ExpeditionMaintenanceGrowthPolicyLogic": {"BuildPendingGrowthPlan"},
            "ExpeditionMaintenanceGrowthItemPolicyLogic": {"GetSkillRuleSnapshot", "ResolveUnlockedSkillSlotCount"},
            "SkillLoadoutPolicyLogic": {"ResolveProjectedUnlockedSlotCount"},
        }.items():
            self.h.load_class(name, methods)
        self.lua.execute("""
            local support = _GameRequestBridgeSupportLogic
            local bootstrap = _HttpService:JSONEncode({characters={}, activeRun={version=1},
                dungeons={{dungeonId='d1'}}, skillRules={maxSkillSlots=5,
                    slotUnlocks={{minPromotion=0,slotCount=3}}},
                growthPolicyRules={version=1}, squadRules={regularMemberCount=3}})
            bridge.CachedStaticContentJson = ''
            assert(support:MergeSnapshotStaticContent(bridge,bootstrap)==bootstrap)
            bridge.SnapshotCacheValid,bridge.CachedSnapshotJson=true,bootstrap
            local cachedStatic=bridge.CachedStaticContentJson
            local character={characterId='waiting-member',promotion=0,
                skillSlots={slot1='existing-skill'},
                skillSlotMetadata={slot1={skillId='existing-skill',masteryLevel=3,masteryExp=7}},
                pendingLevelUps={count=1,offersById={choice={state='SKILL_CHOICE',level=2,
                    result={generalSkillId='offered-skill'}}}}}
            local claim={ok=true,code='OK',version=7,duplicate=false,
                requestId='claim-once',cargo={gold=12},league={status='SETTLED'},
                snapshot={characters={character},activeRun={version=7},gold=44}}
            local original=_HttpService:JSONEncode(claim)
            local merged=support:MergeSnapshotStaticContent(bridge,original)
            local result=_HttpService:JSONDecode(merged)
            assert(result.ok and result.code=='OK' and result.version==7 and not result.duplicate)
            assert(result.requestId=='claim-once' and result.cargo.gold==12 and result.league.status=='SETTLED')
            assert(result.characters==nil and result.skillRules==nil, 'claim envelope became a snapshot')
            assert(result.snapshot.activeRun.version==7 and result.snapshot.gold==44)
            assert(result.snapshot.dungeons[1].dungeonId=='d1')
            assert(result.snapshot.growthPolicyRules.version==1 and result.snapshot.squadRules.regularMemberCount==3)
            local plan=_ExpeditionMaintenanceGrowthPolicyLogic:BuildPendingGrowthPlan(
                result.snapshot,result.snapshot.characters[1],'waiting-member',false)
            assert(plan.kind=='SKILL_CHOICE', 'catalogue loss suppressed the existing choice')
            assert(plan.payload.offerId=='choice' and plan.payload.unlockedSlotCount==3)
            assert(plan.payload.skillSlots.slot1=='existing-skill' and plan.payload.skillSlots.slot5=='')
            assert(plan.payload.skillRules.maxSkillSlots==5 and plan.payload.skillMastery.slot1.level==3)
            assert(bridge.CachedStaticContentJson==cachedStatic and bridge.CachedSnapshotJson==bootstrap)
            assert(_HttpService:JSONEncode(claim)==original, 'producer fixture mutated')
            local remembered=_UIPresentationBridgeSupportLogic._T.snapshotObject
            assert(remembered.characters[1].characterId=='waiting-member' and remembered.snapshot==nil)
            result.snapshot.skillRules.maxSkillSlots=99
            assert(remembered.skillRules.maxSkillSlots==5)
            assert(bridge.CachedStaticContentJson==cachedStatic)
        """)

    def test_nested_snapshot_without_cache_or_shape_stays_opaque_and_full_bundle_updates_cache(self):
        self.h.load_class("UIPresentationBridgeSupportLogic", {"RememberSnapshot"})
        self.lua.execute("""
            local support=_GameRequestBridgeSupportLogic
            bridge.SnapshotCacheValid=false;bridge.CachedStaticContentJson=''
            local partial=' {"code":"OK","snapshot":{"characters":[],"activeRun":{"version":8}}} '
            assert(support:MergeSnapshotStaticContent(bridge,partial)==partial,
                'missing catalogues must not invent rules or rewrite the envelope')
            for _,raw in ipairs({'{"snapshot":{"gold":2},"code":"DENIED"}',
                    '{"snapshot":"opaque","mailbox":{"mails":[]}}',
                    '{"snapshot":{"characters":false,"activeRun":{}}}',
                    '{"snapshot":{"characters":[],"activeRun":"opaque"}}',
                    '{"mails":[],"requestId":"mail-read"}'}) do
                assert(support:MergeSnapshotStaticContent(bridge,raw)==raw)
            end
            local complete=_HttpService:JSONEncode({requestId='claim-with-bundle',snapshot={
                characters={},activeRun={version=9},dungeons={{dungeonId='new'}},
                skillRules={maxSkillSlots=4},growthPolicyRules={version=2},squadRules={version=2}}})
            assert(support:MergeSnapshotStaticContent(bridge,complete)==complete)
            local static=_HttpService:JSONDecode(bridge.CachedStaticContentJson)
            assert(static.skillRules.maxSkillSlots==4 and static.dungeons[1].dungeonId=='new')
            local remembered=_UIPresentationBridgeSupportLogic._T.snapshotObject
            assert(remembered.activeRun.version==9 and remembered.snapshot==nil)
        """)

    def install_progressive_fill_double(self):
        # Records the frame-first contract: a reveal opens one window per list and every visible
        # cell is staged with a fill that reads the latest DTO when it finally runs.
        self.lua.execute("""
            fills = {opened={}, canceled={}, staged={}}
            _UIProgressiveFillLogic = {
                Open=function(self, owner) table.insert(fills.opened, owner) end,
                Cancel=function(self, owner) table.insert(fills.canceled, owner) end,
                StageHidden=function(self, owner, entity, fill)
                    table.insert(fills.staged, {owner=owner, entity=entity, fill=fill})
                end,
                Order=function(self, owner, entity, order)
                    fills.staged[#fills.staged].order = order
                end
            }
        """)

    def test_progressive_fill_loads_ahead_and_reveals_in_visual_order(self):
        self.h.load_class("UIProgressiveFillLogic")
        self.lua.execute("""
            _SlicedButtonPresentationLogic={RestoreRoot=function()end,NormalizeRoot=function()end}
            local rules={UI_PROGRESSIVE_FILL_CARDS_PER_FRAME=2,UI_PROGRESSIVE_REVEAL_STAGGER_SECONDS=0.05,
                UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS=5,UI_PROGRESSIVE_REVEAL_WAIT_SECONDS=0.3,
                UI_PROGRESSIVE_FILL_GRACE_SECONDS=0.3}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key) return rules[key] end}
            _UtilLogic={ElapsedSeconds=0}
            _UITransitionStatusLogic={IsIdle=function() return true end,IsSwapSettled=function() return true end}
            _UIMotionRunnerSupportLogic={Prepare=function() end}
            _UIMotionPresetCatalogLogic={Resolve=function() return {} end}
            local shown={}
            _UIMotionLogic={Cancel=function() end, Play=function(_,e) table.insert(shown,e.Id) end}
            local p=_UIProgressiveFillLogic
            p.Owners={}
            local filled={}
            local function card(name)
                return {Id=name,EnabledInHierarchy=true,UITransformComponent={},CanvasGroupComponent={}}
            end
            p:Open('GALLERY', nil)
            -- The binding table hands cells over in hash order; the quick panel comes last, unordered.
            local portrait={Enable=false}
            for _,index in ipairs({7,4,2,8,1}) do
                local e=card('c'..index)
                p:Stage('GALLERY', e, function() table.insert(filled,'c'..index) end)
                p:Order('GALLERY', e, index)
                if index==2 then p:WaitFor('GALLERY', e, portrait) end
            end
            p:Stage('GALLERY', card('quick'), function() table.insert(filled,'quick') end)
            local again=card('c4')
            p:Stage('GALLERY', again, function() table.insert(filled,'c4') end)
            p:Order('GALLERY', again, 4)
            -- Loading runs ahead of the reveal: three frames load every card while one is on stage.
            for _=1,3 do p:OnUpdate(0.02) end
            assert(table.concat(filled,',')=='c1,c2,c4,c7,c8,quick', table.concat(filled,','))
            assert(table.concat(shown,',')=='c1', table.concat(shown,','))
            -- A loaded card that is still waiting is filled again in place, without losing its turn.
            p:Stage('GALLERY', card('c8'), function() table.insert(filled,'c8b') end)
            assert(filled[#filled]=='c8b' and #shown==1)
            -- The next card holds its turn until its portrait has loaded; later cards wait behind it.
            for _=1,4 do p:OnUpdate(0.02) end
            assert(table.concat(shown,',')=='c1', 'c2 waits for its portrait: '..table.concat(shown,','))
            portrait.Enable=true
            for _=1,20 do p:OnUpdate(0.02) end
            assert(table.concat(shown,',')=='c1,c2,c4,c7,c8,quick', table.concat(shown,','))
            -- A long list shortens the beat so the cascade stays within the authored span.
            rules.UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS=0.1
            assert(math.abs(p:RevealStagger({staged=6})-0.02)<1e-9)
            -- A beat shorter than a frame shows several loaded cards in that frame.
            rules.UI_PROGRESSIVE_FILL_CARDS_PER_FRAME=24
            shown={}
            p:Open('LIST', nil)
            for i=1,6 do p:Stage('LIST', card('l'..i), function() end) end
            p:OnUpdate(0.05)
            assert(#shown==1, 'first card shows at once')
            p:OnUpdate(0.05)
            assert(#shown==3, 'a 0.05s frame at a 0.02s beat shows two more: '..#shown)
            -- A side panel staged before the grid's cells appears with the first card, not on its own.
            rules.UI_PROGRESSIVE_FILL_CARDS_PER_FRAME=2
            rules.UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS=5
            p:Cancel('LIST'); p:Cancel('GALLERY')
            shown={}
            p:Open('SIDE', nil)
            local side=card('side')
            p:Stage('SIDE', side, function() end)
            p:RevealWithFirst('SIDE', side)
            p:OnUpdate(0.02); p:OnUpdate(0.02)
            assert(#shown==0, 'the panel waits for the first card: '..table.concat(shown,','))
            for i=2,1,-1 do
                local e=card('s'..i)
                p:Stage('SIDE', e, function() end)
                p:Order('SIDE', e, i)
            end
            p:OnUpdate(0.02)
            assert(table.concat(shown,',')=='s1,side', table.concat(shown,','))
            -- With no card to lead it, the panel still shows once the window's grace runs out.
            p:Cancel('SIDE')
            shown={}
            p:Open('ALONE', nil)
            local lone=card('lone')
            p:Stage('ALONE', lone, function() end)
            p:RevealWithFirst('ALONE', lone)
            for _=1,12 do p:OnUpdate(0.05) end
            assert(table.concat(shown,',')=='lone', table.concat(shown,','))
        """)

    def test_storage_reveal_stages_tiles_through_progressive_fill(self):
        self.h.load_class("ExpeditionMaintenanceGridPresenterLogic")
        self.install_progressive_fill_double()
        self.lua.execute("""
            local g=_ExpeditionMaintenanceGridPresenterLogic
            local root={CanvasGroupComponent={GroupAlpha=1},Children={ToTable=function()return{}end}}
            local content={Enable=true,UITransformComponent={}}
            local entity={Id='card',Enable=true,GetChildByName=function() return content end}
            g.GrowthItemGridView={Entity=root,TotalCount=0,FixedCount=5,
                CellSize={x=140,y=140},Spacing={x=8,y=8},Refresh=function() end}
            _UIMotionLogic={Cancel=function() end}
            local applied={}
            _ExpeditionMaintenancePresenterLogic={ApplyGrowthGridEntity=function(self,e,slot,selected)
                table.insert(applied,{slot=slot,selected=selected})
            end}
            g.SupportBindGridEntity=function() end
            local active=false
            g:PrepareStorageReveal()
            assert(fills.canceled[1]=='WAREHOUSE_STORAGE' and g.StorageRevealPending)
            assert(root.CanvasGroupComponent.GroupAlpha==0, 'the last visit tiles stay hidden until restaged')
            g:UpdateGrowth({GetChildByName=function() return nil end}, {slots={{itemId='a'},{itemId='b'}}, selectedSlotIndex=2},
                function() end, function() return active end, 'CONSUMABLE')
            assert(#fills.opened==0 and g.StorageRevealPending, 'an inactive list keeps its reveal armed')
            active=true
            g:UpdateGrowth({GetChildByName=function() return nil end}, {slots={{itemId='a'},{itemId='c'}}, selectedSlotIndex=2},
                function() end, function() return active end, 'CONSUMABLE')
            assert(#fills.opened==1 and fills.opened[1]=='WAREHOUSE_STORAGE' and not g.StorageRevealPending)
            assert(root.CanvasGroupComponent.GroupAlpha==0, 'the grid mounts its cells on a later frame')
            g.GrowthItemGridView.OnRefresh(1,entity)
            assert(#applied==0 and #fills.staged==1 and fills.staged[1].entity==content)
            assert(root.CanvasGroupComponent.GroupAlpha==0, 'a partial handoff keeps the list covered')
            g.GrowthDto={slots={{itemId='a'},{itemId='fresh'}}}
            fills.staged[1].fill()
            assert(#applied==1 and applied[1].slot.itemId=='fresh' and applied[1].selected)
            g.GrowthItemGridView.OnRefresh(0,entity)
            fills.staged[1].fill()
            assert(#applied==1, 'a fill for a recycled cell must not paint the old slot')
        """)

    def test_equipment_reveal_hides_old_list_until_cells_are_staged(self):
        self.h.load_class("ExpeditionMaintenanceGridPresenterLogic")
        self.install_progressive_fill_double()
        self.lua.execute("""
            local g=_ExpeditionMaintenanceGridPresenterLogic
            local root={CanvasGroupComponent={GroupAlpha=1},Children={ToTable=function()return{}end}}
            local content={Enable=true,UITransformComponent={}}
            local entity={Id='card',Enable=true,GetChildByName=function() return content end}
            local refreshed=0
            g.EquipmentGridView={Entity=root,TotalCount=0,FixedCount=5,
                Refresh=function() refreshed=refreshed+1; assert(refreshed>2 or root.CanvasGroupComponent.GroupAlpha==0) end}
            local templateContent={CanvasGroupComponent={GroupAlpha=1}}
            g.EquipmentGridSlot1={Entity={GetChildByName=function() return templateContent end}}
            _UIMotionLogic={Cancel=function() end, IsPlaying=function() return false end}
            _UIProgressiveFillLogic.IsStaged=function() return false end
            _MasterDataValueLogic={CopyValue=function(self,v) return v end}
            local applied={}
            _ExpeditionMaintenancePresenterLogic={ApplyEquipmentGridEntity=function(self,e,slot)
                table.insert(applied,slot)
            end}
            g.SupportBindGridEntity=function() end
            local active=false
            g:PrepareEquipmentReveal()
            assert(root.CanvasGroupComponent.GroupAlpha==0 and g.EquipmentRevealPending)
            assert(fills.canceled[1]=='WAREHOUSE_EQUIPMENT')
            g:SupportConfigureEquipmentGrid({{itemId='a'}}, 'WEAPON', function() end, function() return active end)
            assert(#fills.opened==0 and root.CanvasGroupComponent.GroupAlpha==0, 'inactive list stays hidden')
            active=true
            g:SupportConfigureEquipmentGrid({{itemId='b'}}, 'ARMOR', function() end, function() return active end)
            assert(refreshed==2 and fills.opened[1]=='WAREHOUSE_EQUIPMENT')
            assert(root.CanvasGroupComponent.GroupAlpha==0 and not g.EquipmentRevealPending,
                'the grid mounts its cells on a later frame, so the old ones must not show meanwhile')
            assert(templateContent.CanvasGroupComponent.GroupAlpha==0, 'cells are cloned from a hidden template')
            -- A clone is born hidden; staging gives it its visible rest pose before hiding it for the reveal.
            content.CanvasGroupComponent={GroupAlpha=0}
            g.EquipmentGridView.OnRefresh(0,entity)
            assert(content.CanvasGroupComponent.GroupAlpha==1, 'a born-hidden clone gets its visible rest pose')
            assert(#applied==0 and fills.staged[1].entity==content)
            assert(root.CanvasGroupComponent.GroupAlpha==0, 'the full first page must be ready before publication')
            fills.staged[1].fill()
            assert(#applied==1 and applied[1].itemId=='b')
            g:PrepareEquipmentReveal()
            g:SupportConfigureEquipmentGrid({}, 'EMPTY', function() end, function() return active end)
            assert(root.CanvasGroupComponent.GroupAlpha==1, 'an empty list shows its frame at once')
        """)

    def test_storage_layout_refresh_preserves_motion_but_recycling_cancels(self):
        self.h.load_class("ExpeditionMaintenanceGridPresenterLogic")
        self.lua.execute("""
            local g=_ExpeditionMaintenanceGridPresenterLogic
            local content={}
            local entity={Id='card',Enable=true,GetChildByName=function() return content end}
            local canceled=0
            _UIMotionLogic={Cancel=function() canceled=canceled+1 end}
            _UIProgressiveFillLogic={Open=function() end, Cancel=function() end,
                StageHidden=function(self,owner,e,fill) fill() end, Order=function() end}
            _ExpeditionMaintenancePresenterLogic={ApplyGrowthGridEntity=function() end}
            g.SupportBindGridEntity=function() end
            g.GrowthItemGridView={Entity={},CellSize={x=140,y=140},Spacing={x=8,y=8},
                FixedType='ColumnCountFixed', FixedCount=5,Refresh=function() end}
            g:SupportConfigureGrowthGrid({GetChildByName=function() return nil end}, {slots={{itemId='a'},{itemId='b'}}},
                function() end,function() return true end,'CONSUMABLE')
            g.GrowthItemGridView.OnRefresh(0,entity)
            assert(canceled==1)
            g.GrowthItemGridView.OnRefresh(0,entity)
            assert(canceled==1, 'same cell layout refresh must preserve entrance')
            g.GrowthItemGridView.OnRefresh(1,entity)
            assert(canceled==2, 'new item must restore the recycled pose')
            g.GrowthItemGridView.OnClear(0,entity)
            assert(canceled==2, 'stale clear must not interrupt a reused cell')
            g.GrowthItemGridView.OnClear(1,entity)
            assert(canceled==3)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
