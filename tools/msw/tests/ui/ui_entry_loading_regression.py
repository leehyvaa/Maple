"""Execute authored entry-loading code with deterministic resource/RPC scheduling."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class EntryLoadingRegression(unittest.TestCase):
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
        """)

    def test_maintenance_shell_precedes_synchronous_cache_and_cancels_on_exit(self):
        self.h.load_class('ExpeditionMaintenanceInteractionSupportLogic', {'SupportOpen', 'SupportResetSession', 'Install', 'GetContext'})
        self.h.load_class('ExpeditionMaintenanceUILogic', {'OnUpdate'})
        self.lua.execute("""
            local support=_ExpeditionMaintenanceInteractionSupportLogic
            local view={_T={}, ScreenRoot={Enable=false}, StatusText={}, CurrentTab='CHARACTER',
                SnapshotLoadSerial=0, AvatarApplySerial=0, AvatarSettleTimerId=0}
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
            _UITransitionStatusLogic={IsIdle=function() return not busy end}
            local update=_ExpeditionMaintenanceUILogic.OnUpdate
            support:SupportOpen('default')
            assert(view.ScreenRoot.Enable and requestsStarted==0 and applied==0)
            update(view,0.016)
            assert(requestsStarted==1 and applied==0)
            update(view,0.016)
            assert(applied==0, 'cache must not freeze opening fade')
            busy=false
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


    def test_snapshot_decodes_are_shared_but_nested_mutations_are_isolated(self):
        self.h.load_class("UIPresentationEventBusLogic")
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
            _PartyStatusHudPresenterLogic = {ApplyMemberRow=function() rows=rows+1 end}
            local view = _PartyStatusHudUILogic
            view.ScreenRoot = {}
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
            _ExplorationJournalDomainLogic = {ProjectFootprints=function() return {} end}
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


    def test_storage_reveal_preserves_original_timing_and_rejects_old_timer(self):
        self.h.load_class("ExpeditionMaintenanceGridPresenterLogic")
        self.lua.execute("""
            local g=_ExpeditionMaintenanceGridPresenterLogic
            local root={CanvasGroupComponent={GroupAlpha=1},UITransformComponent={RectSize={y=620}}}
            local content={Enable=true,UITransformComponent={}}
            local entity={Id='card',Enable=true,GetChildByName=function() return content end}
            g.GrowthItemGridView={Entity=root,TotalCount=1,FixedCount=5,
                CellSize={y=140},Spacing={y=8},Padding={top=0,bottom=0}}
            g.GrowthVisibleByIndex={[1]=entity}
            g.GrowthDto={slots={{itemId='a'}}}
            g.IsStorageActive=function() return true end
            local cascades=0
            _UIMotionLogic={
                Cancel=function(self,e)
                    if e==content then assert(root.CanvasGroupComponent.GroupAlpha==1) end
                end,
                Cascade=function(self,e,options)
                    -- Current reveal contract keeps the list hidden until card start poses are ready.
                    assert(root.CanvasGroupComponent.GroupAlpha==0)
                    cascades=cascades+1; return #options.targets
                end
            }
            g:PrepareStorageReveal()
            g:SupportScheduleStorageReveal()
            local stale=timers[g.StorageRevealTimer]
            g:PrepareStorageReveal()
            stale()
            assert(cascades==0 and root.CanvasGroupComponent.GroupAlpha==1)
            g:SupportScheduleStorageReveal()
            g.StorageRefreshInFlight=1
            timers[g.StorageRevealTimer]()
            assert(cascades==0 and g.StorageRevealTimer>0)
            g.StorageRefreshInFlight=0
            timers[g.StorageRevealTimer]()
            assert(cascades==1 and root.CanvasGroupComponent.GroupAlpha==1)
            assert(not g.StorageRevealPending)
            g:PrepareStorageReveal()
            g.GrowthVisibleByIndex={}
            g.GrowthDto={slots={}}
            g.GrowthItemGridView.TotalCount=0
            g:SupportScheduleStorageReveal()
            timers[g.StorageRevealTimer]()
            assert(not g.StorageRevealPending and root.CanvasGroupComponent.GroupAlpha==1)
        """)

    def test_equipment_reveal_hides_until_ready_and_rejects_old_timer(self):
        self.h.load_class("ExpeditionMaintenanceGridPresenterLogic")
        self.lua.execute("""
            local g=_ExpeditionMaintenanceGridPresenterLogic
            local root={CanvasGroupComponent={GroupAlpha=1},UITransformComponent={RectSize={y=620}}}
            local content={Enable=true,UITransformComponent={}}
            local entity={Id='card',Enable=true,GetChildByName=function() return content end}
            g.EquipmentGridView={Entity=root,TotalCount=1,FixedCount=5,
                CellSize={y=140},Spacing={y=8},Padding={top=0,bottom=0}}
            g.EquipmentVisibleByIndex={[1]=entity}
            g.EquipmentGridSlots={{itemId='a'}}
            g.IsEquipmentActive=function() return true end
            local cascades=0
            _UIMotionLogic={
                Cancel=function(self,e)
                    if e==content then assert(root.CanvasGroupComponent.GroupAlpha==0) end
                end,
                Cascade=function(self,e,options)
                    assert(root.CanvasGroupComponent.GroupAlpha==0)
                    cascades=cascades+1; return #options.targets
                end
            }
            g:PrepareEquipmentReveal()
            g:SupportScheduleEquipmentReveal()
            local stale=timers[g.EquipmentRevealTimer]
            g:PrepareEquipmentReveal()
            stale()
            assert(cascades==0 and root.CanvasGroupComponent.GroupAlpha==0)
            g:SupportScheduleEquipmentReveal()
            g.EquipmentRefreshInFlight=1
            timers[g.EquipmentRevealTimer]()
            assert(cascades==0 and g.EquipmentRevealTimer>0)
            g.EquipmentRefreshInFlight=0
            timers[g.EquipmentRevealTimer]()
            assert(cascades==1 and root.CanvasGroupComponent.GroupAlpha==1)
            assert(not g.EquipmentRevealPending)
            g:PrepareEquipmentReveal()
            g.EquipmentVisibleByIndex={}
            g.EquipmentGridSlots={}
            g.EquipmentGridView.TotalCount=0
            g:SupportScheduleEquipmentReveal()
            timers[g.EquipmentRevealTimer]()
            assert(not g.EquipmentRevealPending and root.CanvasGroupComponent.GroupAlpha==1)
        """)

    def test_storage_layout_refresh_preserves_motion_but_recycling_cancels(self):
        self.h.load_class("ExpeditionMaintenanceGridPresenterLogic")
        self.lua.execute("""
            local g=_ExpeditionMaintenanceGridPresenterLogic
            local content={}
            local entity={Id='card',Enable=true,GetChildByName=function() return content end}
            local canceled=0
            _UIMotionLogic={Cancel=function() canceled=canceled+1 end}
            _ExpeditionMaintenancePresenterLogic={ApplyGrowthGridEntity=function() end}
            g.SupportBindGridEntity=function() end
            g.GrowthItemGridView={Entity={},CellSize={x=140,y=140},Spacing={x=8,y=8},
                FixedType='ColumnCountFixed', FixedCount=5,Refresh=function() end}
            g:SupportConfigureGrowthGrid({}, {slots={{itemId='a'},{itemId='b'}}},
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
            assert(canceled==3 and g.StorageRefreshInFlight==0)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
