"""Execute authored journal behavior with native UI doubles, not Maker emulation.

Includes the in-project server fixture and regressions found in the 2026-09-11
review. The UI rotation double enforces the checked-in native Vector3 contract.
"""
import csv
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, method_bodies

ROOT = Path(__file__).resolve().parents[4]


def journal_harness():
    h = create_harness()
    h.lua.execute("""
        -- No lost-battle pushback walk is pending in these fixtures (2026-10-13).
        _ManualCombatOutcomePresenterLogic={GetRetreatCameraNodeId=function() return '' end}
        -- No danger skulls are read in these fixtures (2026-10-24).
        _ExplorationDangerSensePolicyLogic={BuildAdjacentDangerReads=function() return {tier='NONE', reads={}} end}
        function Vector2(x,y) return {x=x,y=y,__type='Vector2'} end
        function Vector3(x,y,z) return {x=x,y=y,z=z,__type='Vector3'} end
        function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
        UITransformAxis={Vertical=1}
        _UtilLogic.ElapsedSeconds=1
        _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
        -- FormatRow localizes server-granted growth items by templateId; the stub mirrors ItemName's contract.
        _GrowthItemCatalogLogic={GrowthNames={},
            GetSnapshot=function(self) return {entries=self.GrowthNames} end,
            ItemName=function(self,snapshot,itemId) return snapshot.entries[itemId] or itemId end}
        _ExplorationRuleCatalogLogic.GetTraceTierOrder=function()
            return {'NOT_FOUND','PRESENCE_ONLY','APPROXIMATE_AGE',
                'EXACT_AGE_AND_DIRECTION','DIRECTION_AGE_AND_INJURY'}
        end
    """)
    for name, methods in (
        ("AsyncSnapshotLogic", {"CopyValue"}),
        ("FixedPointMathLogic", None),
        ("ExplorationPartyHpDomainLogic", None),
        ("ManualProgressionCargoSupportLogic", {"GetOrderedResourceIds", "CreateRecoveredItems", "BuildRecoveredItemKey", "BuildRecoveredItemDeltaRows"}),
        ("ManualRewardSummaryDomainLogic", {"GetOrderedResourceIds", "CreateRecoveredResources", "CaptureParty"}),
        ("DungeonExplorationRulesLogic", {"GetTraceTierIndex", "GetTraceIntelTier",
            "GetTraceIntelTierForParty", "UpgradeTraceIntelTier", "ClampInteger"}),
        ("ExplorationJournalDomainLogic", None),
        ("ExplorationJournalPresenterLogic", None),
    ):
        h.load_class(name, methods)
    return h


def footprint_harness():
    """Real trace/relocation/presentation bodies; unrelated rules and native UI are explicit ports."""
    h = journal_harness()
    for name, methods in (
        ("ManualExplorationPartyDomainLogic", None),
        ("ManualExplorationEnvironmentDomainLogic", {"SupportExpireEnvironmentTraces"}),
        ("ManualExplorationCommandDomainLogic", {"ApplyMovePartyCommand"}),
        ("ManualExplorationEncounterDomainLogic", {"ApplyEncounterRetreat"}),
        ("DungeonEventLogic", {"SupportApplyCanonicalRevealOp"}),
        ("RivalEncounterPolicyLogic", {"CanSenseAdjacentRival", "GetKnownRivalNodeId", "TraceIntelHasDirection"}),
        ("PlayerRunStateClientProjectionSupportLogic", {"ProjectClientTraceIntel"}),
    ):
        h.load_class(name, methods)
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ExplorationTraceTierData.csv").open(encoding="utf-8-sig", newline="") as f:
        tiers = [row for row in csv.DictReader(f) if row["enabled"] == "true"]
    h.lua.globals()._ExplorationRuleCatalogLogic.GetTraceTierForDifference = lambda _, diff: next(
        row["tierId"] for row in tiers
        if not row["maxDifferenceInclusive"] or diff <= int(row["maxDifferenceInclusive"]))
    h.lua.execute(r'''
        local v = {}
        function Vector2(x,y) return setmetatable({x=x,y=y,__type='Vector2'},v) end
        v.__add=function(a,b) return Vector2(a.x+b.x,a.y+b.y) end
        v.__sub=function(a,b) return Vector2(a.x-b.x,a.y-b.y) end
        v.__mul=function(a,b) if type(a)=='number' then a,b=b,a end return Vector2(a.x*b,a.y*b) end
        UITouchEnterEvent='enter'; UITouchExitEvent='exit'; ButtonClickEvent='click'
        VerticalScrollBarDirection={TopToBottom=3}
        _PersonalityPolicyLogic={GetDungeonPartyModifiers=function() return {} end}
        _DungeonExplorationRulesLogic.GetPartyExplorationModifier=function() return 0 end
        _DungeonExplorationRulesLogic.HashDeterministic=function() return 5000 end
        _DungeonExplorationRulesLogic.GetPortSenseRadius=function() return 1 end
        _DungeonExplorationRulesLogic.GetTraceDurationForTheme=function() return 50 end
        _DungeonExplorationRulesLogic.GetMoveSupplyCost=function() return 1 end
        _DungeonExplorationRulesLogic.GetRetreatSupplyCost=function() return 1 end
        _ExplorationResourceDeltaDomainLogic={ApplyThemeActionResult=function(self,p,r) if type(r)=='table' and r.supplyAfter~=nil then self:SetSupply(p,r.supplyAfter) end return r end,SetSupply=function(self,party,value) party.supply=value end}
        _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(self,run,party) return run.playerPartyId==party.partyId end}
        _ManualExplorationNodeDomainLogic={HandleNode=function() return 'NONE' end}
        _AutoExplorationPathfindingLogic={ChooseVacantRetreatNeighbor=function(self,run,party)
            return {nodeId='N2',blocked=run.retreatBlocked==true} end}
        _ManualExplorationEnvironmentDomainLogic.ResolveMoveDestination=function(self,run,party,id) return id end
        _ExplorationRunQueryLogic={
            IsSharedBossNode=function() return false end, -- This fixture only authors EMPTY nodes.
            GetBestSense=function(self,party) return party.sense end,
            -- 2026-10-25: rival comparisons and danger skulls read their own sense helpers.
            GetRivalSense=function(self,party) return party.sense end,
            GetReconSense=function(self,party) return party.sense end,
            GetNodeForRun=function(self,run,id) return {nodeId=id,nodeType='EMPTY'} end,
            -- Fixed-seat fixture: no RANDOM seats, so discovery records the seat's own type.
            IsRandomNode=function() return false end,
            GetDiscoveryNodeType=function(self,run,id) return self:GetNodeForRun(run,id).nodeType end,
            GetRunNeighbors=function(self,run,id) return {} end,
            GetBossNodeId=function() return '' end, -- No boss node: adjacent-boss sighting stays idle.
            CountActivePartiesAtNode=function(self,run,id,except)
                local count=0
                for key,party in pairs(run.parties) do
                    if key~=except and party.nodeId==id and party.state=='ACTIVE' then count=count+1 end
                end
                return count
            end,
            FindOtherPartyAtNode=function(self,run,party)
                for key,other in pairs(run.parties) do
                    if key~=party.partyId and other.nodeId==party.nodeId then return other end
                end
                return nil
            end}
        function squad(id,node,sense,hp)
            return {partyId=id,nodeId=node,sense=sense,supply=10,trace=0,state='ACTIVE',
                snapshots={{characterId=id,stats={sense=sense}}},memberHpBp={schemaVersion=2,[id]=hp or 10000},
                discoveredNodeTypes={},visited={}}
        end
        function scenario()
            local viewer=squad('P01','N1',25)
            local mover=squad('P02','N1',10,3000)
            mover.snapshots[1].injurySeverity='LIGHT'
            local run={playerPartyId='P01',turn=8,elapsedTicks=80,seed=7,environment={},
                parties={P01=viewer,P02=mover},partyOrder={'P01','P02'},
                graph={nodeLayout={schemaVersion=1,N1={x=0,y=0},N2={x=240,y=0},N3={x=480,y=0},N9={x=720,y=0}},
                    edgeOrder={{fromNodeId='N1',toNodeId='N2'},{fromNodeId='N2',toNodeId='N3'}},
                    adjacency={N1={'N2'},N2={'N1','N3'},N3={'N2'}}}}
            return run,viewer,mover
        end
        function rawTrace(id,created,expires,from,to,hider)
            return {partyId=id,createdTick=created*10,expiresTick=expires*10,fromNodeId=from,toNodeId=to,
                hiderSense=hider or 10,condition={health='EXHAUSTED',injuryEvidence=true}}
        end
        function scan(run,viewer,node)
            _ManualExplorationPartyDomainLogic:ResolveArrivalTraceIntel(run,viewer,node,viewer.lastNodeId or '')
        end
        function projected(run,viewer) return _ExplorationJournalDomainLogic:ProjectFootprints(run,viewer) end

        -- Native UI test ports: not the Maker renderer, font rasterizer, raycaster, or layout engine.
        function uiEntity(name)
            local e={Name=name,Enable=true,callbacks={},children={},
                UITransformComponent={RectSize=Vector2(100,32),anchoredPosition=Vector2(0,0),UIScale=Vector3(1,1,1)},
                SpriteGUIRendererComponent={},CanvasGroupComponent={GroupAlpha=0}}
            e.UITransformComponent.Entity=e
            function e:GetChildByName(key) return self.children[key] end
            function e:ConnectEvent(event,callback)
                assert(self.callbacks[event]==nil,'duplicate journal subscription: '..event)
                self.callbacks[event]=callback; return callback
            end
            function e:DisconnectEvent(event,callback) assert(self.callbacks[event]==callback); self.callbacks[event]=nil end
            function e:Destroy() self.destroyed=true end
            e.TextGUIRendererComponent={Entity=e,Text='',
                GetPreferredWidth=function(self,text) return utf8.len(text)*10 end,
                GetPreferredHeight=function(self,text,width)
                    local lines=0
                    for line in string.gmatch(text..'\n','([^\n]*)\n') do
                        lines=lines+math.max(1,math.ceil(utf8.len(line)*10/width))
                    end
                    return lines*26
                end}
            return e
        end
        function setupPresenter(deferBind)
            -- The first footprint hover raises the trail film (2026-10-10); onboarding ports are inert here.
            helpRaised={}
            _FeatureIntroCardLogic={RaiseTriggerAt=function(_,trigger) table.insert(helpRaised,trigger) end}
            local p=_ExplorationJournalPresenterLogic
            local root='/ui/ManualExplorationUI/ScreenRoot/Window'
            local paths={}
            local window=uiEntity('Window'); window.UITransformComponent.RectSize=Vector2(1920,1080)
            local grid=uiEntity('Rows'); grid.UITransformComponent.RectSize=Vector2(1376,164)
            grid.GridViewComponent={Entity=grid,TotalCount=0,position=1,CellSize=Vector2(1350,32),Spacing=Vector2(0,1),
                GetScrollNormalizedPosition=function(self,axis) return self.position end,
                SetScrollNormalizedPosition=function(self,axis,value) self.position=value end,
                Refresh=function(self)
                    self.rendered={}
                    for index=0,self.TotalCount-1 do
                        local row=uiEntity('Row'..index); self.OnRefresh(index,row)
                        table.insert(self.rendered,row.TextGUIRendererComponent.Text)
                    end
                end}
            local layer=uiEntity('FootprintLayer'); local template=uiEntity('Template')
            layer.children.Template=template
            local backgrounds=uiEntity('BackdropLayer'); backgrounds.Parent=layer
            local backing=uiEntity('Template'); backing.Parent=backgrounds
            backing.SpriteGUIRendererComponent={Color={r=0.043,g=0.078,b=0.133,a=0.78},RaycastTarget=false}
            layer.children.BackdropLayer=backgrounds; backgrounds.children.Template=backing
            function backing:Clone(name)
                local e=uiEntity(name); e.Parent=backgrounds
                e.SpriteGUIRendererComponent={Color=self.SpriteGUIRendererComponent.Color,RaycastTarget=false}
                return e
            end
            function template:Clone(name)
                assert(string.match(name,'^[A-Za-z0-9_]+$'),'invalid entity clone name: '..name)
                local e=uiEntity(name); e.Parent=layer
                e.children.Glow=uiEntity('Glow'); e.children.Glow.Enable=false
                e.children.BloodDrop=uiEntity('BloodDrop'); e.children.BloodDrop.Enable=false
                return e
            end
            local tip=uiEntity('TraceTooltip'); tip.Enable=false; tip.Parent=window
            local content=uiEntity('Content'); content.Parent=tip
            local text=uiEntity('Text'); text.Parent=content
            content.children.Text=text; tip.children.Content=content
            -- Public API mirror p382 and the reported Maker error take precedence over the
            -- stale .d.mlua alias. A plain Lua table would silently accept VerticalDirection.
            local scrollValues={Entity=content,position=0,VerticalScrollBarDirection=2,
                SetScrollNormalizedPosition=function(self,axis,value) self.position=value end}
            content.ScrollLayoutGroupComponent=setmetatable({}, {
                __index=scrollValues,
                __newindex=function(self,key,value)
                    assert(scrollValues[key]~=nil,'cannot set '..key..', no such field')
                    scrollValues[key]=value
                end})
            paths[root..'/Journal/Rows']=grid
            paths[root..'/Journal/RowTemplate']=uiEntity('RowTemplate')
            paths[root..'/Journal/Title']=uiEntity('Title')
            paths[root..'/Journal/Latest']=uiEntity('Latest')
            paths[root..'/MapPanel/GraphClip/GraphHost/FootprintLayer']=layer
            paths[root..'/TraceTooltip']=tip
            _EntityService={GetEntityByPath=function(self,path) return paths[path] end}
            _UILogic={ScreenToLocalUIPosition=function(self,pos,transform) return pos end}
            _ManualExplorationMapViewPolicyLogic={GetNodePosition=function(self,manual,id)
                local pos=manual.graph.nodeLayout[id]; return Vector2(pos.x,pos.y) end}
            _ManualExplorationMapPresenterLogic=_ManualExplorationMapPresenterLogic or {}
            _ManualExplorationMapPresenterLogic.NodeByKey={}
            local nodeTemplate=uiEntity('NodePrefab')
            nodeTemplate.UITransformComponent.RectSize=Vector2(92,88)
            _ManualExplorationMapPresenterLogic.NodeTemplate=nodeTemplate
            if not deferBind then assert(p:Bind()) end
            return p,paths
        end
        function renderProjected(run,viewer)
            local party=copy(viewer); party.knownFootprints=projected(run,viewer)
            _ExplorationJournalPresenterLogic:Render({runId='run'},run,party)
        end
        function enabledMarkerCount(p)
            local count=0; for _,entry in pairs(p.Markers) do if entry.entity.Enable then count=count+1 end end
            return count
        end
    ''')
    return h


def resume_harness():
    """Actual owned response -> policy -> facade -> graph/journal -> Poll bodies.

    Native UI, presentation catalogs/DTO builders, inventory/HUD sinks, navigation,
    and pending-activity delivery are explicit observation ports, not Maker rendering.
    """
    h = footprint_harness()
    for name, methods in (
        ("UITransitionStatusLogic", None),
        ("ManualExplorationMapGraphPresenterLogic", None),
        ("ManualExplorationMapGraphRequestPresenterLogic", None),
        ("ManualExplorationRequestViewPolicyLogic", None),
        ("ManualExplorationRequestPollSupportLogic", {"Install", "GetContext", "SupportPoll"}),
        ("ManualExplorationUILogic", {"Render", "GetPlayerParty", "SetRunInteractionEnabled", "SetNodeButtonsEnabled", "BuildFacadeContext"} | {name for name, _params, _body in method_bodies(next((ROOT/"RootDesk/MyDesk").rglob("ManualExplorationUILogic.mlua")).read_text(encoding="utf-8-sig")) if name.startswith("PopulateContext") or name.startswith("PopulateRegistryContext")}),
    ):
        h.load_class(name, methods)
    h.lua.execute('''
        journal,uiPaths=setupPresenter(true)
        observed={header=0,nodes=0,edges=0,inventory=0,hud=0,pending=0,loading=0,warnings={},routes={}}
        function log_warning(message) table.insert(observed.warnings,message) end
        _LiveAutoExplorationHandoffLogic={HandleResult=function() return false end,HasLiveJob=function() return false end}
        _LiveAutoExplorationUILogic={JobId='',HandleResult=function() return false end,Poll=function() return false end,
            WatchInput=function() end,IsExitRequested=function() return false end}
        _ManualRewardSummaryHandoffLogic={Reset=function() end}
        _UIPresentationEventBusLogic={
            DecodeObject=function(self,json) return _HttpService:JSONDecode(json) end,
            Publish=function(self,screen,event,payload)
                assert(screen=='MANUAL_MAP' and event=='NODE_RENDERED' and type(payload)=='string')
            end}
        _GameAudioPresentationLogic={ObserveManual=function() end}
        _ClientDisplaySettingsLogic={ShouldLogHotPath=function() return false end}
        _ManualExplorationPresentationCatalogLogic={GetInteger=function(self,key)
            assert(key=='MANUAL_PARTY_COUNT_MIN' or key=='MANUAL_PARTY_COUNT_MAX')
            return key=='MANUAL_PARTY_COUNT_MIN' and 1 or 2
        end}
        _ManualExplorationMapPresenterLogic={
            NodeByKey={},NodeTemplate=_ManualExplorationMapPresenterLogic.NodeTemplate,
            EnsurePoolTemplates=function() return true end,
            ApplyHeader=function() observed.header=observed.header+1 end,
            RenderNodes=function(self,rows) assert(#rows==2); observed.nodes=observed.nodes+1 end,
            RenderEdges=function(self,rows) assert(#rows==2); observed.edges=observed.edges+1 end,
            SetNodeButtonsEnabled=function(self,manual,moves,enabled) observed.nodeInput=enabled end}
        _ManualExplorationFogPresenterLogic={IsShowing=function() return true end,Sync=function() end}
        _ManualExplorationBrawlPresenterLogic={Sync=function() end,Hide=function() end,Release=function() end,ApplyCamera=function() end}
        _ManualExplorationLandmarkPresenterLogic={Sync=function() end,Hide=function() end,Release=function() end,ApplyCamera=function() end}
        _ExplorationResourceDeltaPresenterLogic={Observe=function(self,id,party)
            assert(id=='resume-run' and party.partyId=='P01') end,ObserveClock=function() end}
        _ManualExplorationProjectionPolicyLogic={SupportRefreshInventory=function(self,view)
            observed.inventory=observed.inventory+1
            observed.cargo=view:GetPlayerParty().recoveredResources.iron_ore
        end}
        _PartyStatusHudSinkLogic={PresentManual=function(self,party)
            assert(party.partyId=='P01'); observed.hud=observed.hud+1 end}
        _IllustratedLoadingLogic={Complete=function(self,kind,ticket)
            assert(kind=='MANUAL' and ticket=='loading-ticket')
            observed.loading=observed.loading+1
        end}
        _UIScreenStateLogic={Navigate=function(self,action,payload)
            table.insert(observed.routes,{action=action,payload=payload}) end}
        _ManualExplorationMapViewPolicyLogic.GetPlayerParty=function(self,manual)
            return manual~=nil and manual.parties[manual.playerPartyId] or nil end
        _ManualExplorationMapViewPolicyLogic.BuildHeader=function(self,run,manual,name)
            return {party=self:GetPlayerParty(manual),currentNodeType='MONSTER',moves={'N2'},dungeonName=name}
        end
        _ManualExplorationMapViewPolicyLogic.BuildNodeDTOs=function()
            return {{nodeId='N1'},{nodeId='N2'}} end
        _ManualExplorationMapViewPolicyLogic.BuildEdgeDTOs=function(self,manual)
            return manual.graph.edgeOrder end
        resumeView=_ManualExplorationUILogic
        local view=resumeView
        view.RefreshInventory=function(self)
            observed.inventory=observed.inventory+1
            observed.cargo=self:GetPlayerParty().recoveredResources.iron_ore
        end
        view.Run=nil; view.Manual=nil
        view.SessionActive=true; view.RequestPhase='LOADING:INITIAL'
        view.PendingRequestId='resume-request'; view.RequestDeadline=50
        view.SelectedDungeonId='forest'; view.SelectedDungeonName='Forest'; view.MapThemeRenderSignature='forest'
        view.LoadingTicket='loading-ticket'
        view.ScreenRoot=uiEntity('ScreenRoot'); view.InventoryRoot=uiEntity('Inventory')
        view.InventoryRoot.Enable=false; view.InventoryButton={Enable=false}
        view.Action1Button={Enable=false,Entity=uiEntity('Action1')}
        view.Action2Button={Enable=false,Entity=uiEntity('Action2')}
        view.AbandonButton=nil; view.AbandonConfirmYesButton=nil; view.AbandonConfirmNoButton=nil
        view.EscapeButton=nil; view.ThemeBadge=nil; view.ThemeBadgeText=nil
        view.TitleText=uiEntity('Title').TextGUIRendererComponent
        view.StatusText=uiEntity('Status').TextGUIRendererComponent
        view.PartyMarker=uiEntity('PartyMarker'); view.MarkerTimerId=0
        view.NodeFunctionChoiceYesButton={Enable=false}; view.NodeFunctionChoiceNoButton={Enable=false}
        view.InventoryOpen=false; view.NodeFunctionChoiceOpen=false; view.AbandonConfirmOpen=false
        view.GetBridge=function() return {} end
        view.EnsureNodeHandlers=function() end
        view.GetPartyMarkerAvatar=function() return nil end
        view.RenderContextActions=function(self)
            self.Action1ContextEnabled=true; self.Action2ContextEnabled=true; self.Action1ContextVisible=true
        end
        view.GetNodePosition=function(self,id) return _ManualExplorationMapViewPolicyLogic:GetNodePosition(self.Manual,id) end
        view.ApplyMapCamera=function(self,pos) journal:ApplyCamera(Vector2(-pos.x,-pos.y)); observed.camera=pos end
        view.RenderRivalParties=function() end; view.RenderTraceIntel=function() end
        view.RenderSquadEncounter=function() end; view.RenderNodeFunctionChoice=function() end
        view.UpdateExplorationHudLayout=function() observed.layout=true end
        view.PresentPendingActivityIfNeeded=function() observed.pending=observed.pending+1 end
        _ManualExplorationMapGraphPresenterLogic:Install('default',view:BuildFacadeContext())
        -- Install the explicit-closure context so the request presenter reads this resume view.
        do
            local v=view; local ctx={}
            ctx.GetTemp=function() return v._T end
            ctx.GetSessionActive=function() return v.SessionActive end
            ctx.SetSessionActive=function(x) v.SessionActive=x end
            ctx.GetBridge=function() return v:GetBridge() end
            ctx.GetMapWindow=function() return v.GetMapWindow and v:GetMapWindow() or nil end
            ctx.GetRun=function() return v.Run end; ctx.SetRun=function(x) v.Run=x end
            ctx.SetManual=function(x) v.Manual=x end; ctx.GetManual=function() return v.Manual end
            ctx.GetMoveTargets=function() return v.MoveTargets end; ctx.SetMoveTargets=function(x) v.MoveTargets=x end
            ctx.GetActiveActivity=function() return v.ActiveActivity end; ctx.SetActiveActivity=function(x) v.ActiveActivity=x end
            ctx.GetPendingRivalOrigins=function() return v.PendingRivalOrigins end; ctx.SetPendingRivalOrigins=function(x) v.PendingRivalOrigins=x end
            ctx.GetPendingCommandResult=function() return v.PendingCommandResult end; ctx.SetPendingCommandResult=function(x) v.PendingCommandResult=x end
            ctx.GetRequestPhase=function() return v.RequestPhase end; ctx.SetRequestPhase=function(x) v.RequestPhase=x end
            ctx.GetPendingRequestId=function() return v.PendingRequestId end; ctx.SetPendingRequestId=function(x) v.PendingRequestId=x end
            ctx.GetRequestDeadline=function() return v.RequestDeadline end; ctx.SetRequestDeadline=function(x) v.RequestDeadline=x end
            ctx.GetRequestTimeoutSeconds=function() return v.RequestTimeoutSeconds end
            ctx.GetStartAttemptCount=function() return v.StartAttemptCount end; ctx.SetStartAttemptCount=function(x) v.StartAttemptCount=x end
            ctx.GetMaxStartAttempts=function() return v.MaxStartAttempts end
            ctx.GetPendingMoveFrom=function() return v.PendingMoveFrom end; ctx.SetPendingMoveFrom=function(x) v.PendingMoveFrom=x end
            ctx.GetPendingMoveTo=function() return v.PendingMoveTo end; ctx.SetPendingMoveTo=function(x) v.PendingMoveTo=x end
            ctx.GetSelectedDungeonId=function() return v.SelectedDungeonId end
            ctx.GetSelectedSquadId=function() return v.SelectedSquadId end
            ctx.GetMutationDifficulty=function() return v.MutationDifficulty end
            ctx.GetLoadingTicket=function() return v.LoadingTicket end; ctx.SetLoadingTicket=function(x) v.LoadingTicket=x end
            ctx.ScreenRoot=v.ScreenRoot; ctx.StatusText=v.StatusText
            ctx.ActivityRoot=v.ActivityRoot; ctx.EventRoot=v.EventRoot
            ctx.InventoryButton=v.InventoryButton
            ctx.GetInventoryOpen=function() return v.InventoryOpen end
            ctx.GetPlayerParty=function() return v:GetPlayerParty() end
            ctx.GetNodeFunctionChoiceOpen=function() return v.NodeFunctionChoiceOpen end
            ctx.GetAbandonConfirmOpen=function() return v.AbandonConfirmOpen end
            ctx.IsSharedBossRecoveryActive=function() return v.SharedBossRecovery~=nil end
            ctx.Render=function() v:Render() end
            ctx.PresentPendingActivityIfNeeded=function() v:PresentPendingActivityIfNeeded() end
            ctx.AnimatePartyMarker=function(a,b) v:AnimatePartyMarker(a,b) end
            ctx.PresentCommandResult=function(a,b) v:PresentCommandResult(a,b) end
            ctx.SetRunInteractionEnabled=function(x) v:SetRunInteractionEnabled(x) end
            ctx.ClearPresentationTimers=function() if v.ClearPresentationTimers then v:ClearPresentationTimers() end end
            ctx.TrackDiagnosticRequest=function(a,b,cc,d) return v:TrackDiagnosticRequest(a,b,cc,d) end
            _ManualExplorationMapGraphRequestPresenterLogic:Install('default',ctx)
            _ManualExplorationRequestPollSupportLogic:Install('default',ctx)
        end
        local manual,party=scenario()
        party.recoveredResources={iron_ore=7}
        party.journalSequence=1; party.explorationJournal={{nodeId='N1',kind='WAIT',details={}}}
        party.knownFootprints={}
        resumeRun={runId='resume-run',dungeonId='forest',manual=manual,state='ACTIVE'}
        function deliverResume()
            _ManualExplorationMapGraphRequestPresenterLogic:SupportHandleRequestResult('default','Load',{
                ok=true,clientActionId='resume-request',payloadJson=_HttpService:JSONEncode({
                    activeRun={state='ACTIVE',version=1,run=resumeRun}})})
        end
        function assertResumeCompleted()
            assert(view.Run.runId=='resume-run' and view.Manual.parties.P01.nodeId=='N1')
            assert(view.RequestPhase=='IDLE' and view.PendingRequestId=='' and view.RequestDeadline==0)
            assert(observed.header==1 and observed.nodes==1 and observed.edges==1 and observed.camera~=nil)
            assert(observed.inventory==1 and observed.cargo==7 and view.InventoryRoot.Enable)
            assert(observed.layout and observed.hud==1 and observed.pending==1)
            assert(observed.loading==1 and view.LoadingTicket=='')
            _ManualExplorationRequestPollSupportLogic:SupportPoll('default')
            assert(#observed.warnings==0,'normal resume must not depend on lock recovery')
        end
    ''')
    return h


class JournalResumeRegression(unittest.TestCase):
    def test_replay_transition_keeps_its_deliberate_input_lock(self):
        h = resume_harness()
        h.lua.execute('''
            deliverResume()
            resumeView:SetRunInteractionEnabled(false)
            _UITransitionStatusLogic:SetBusy('fixture-replay-transition',true)
            for i=1,20 do _ManualExplorationRequestPollSupportLogic:SupportPoll('default') end
            assert(not resumeView.InventoryButton.Enable and #observed.warnings==0)
            _UITransitionStatusLogic:SetBusy('fixture-replay-transition',false)
            _ManualExplorationRequestPollSupportLogic:SupportPoll('default')
            assert(resumeView.InventoryButton.Enable and #observed.warnings==1)
        ''')

    def test_boss_recovery_and_pending_replay_locks_are_not_recovered_by_poll(self):
        h = resume_harness()
        h.lua.execute('''
            deliverResume()
            local view=resumeView
            view.Manual.currentNodeType='BOSS'
            view.SharedBossRecovery={replay={runId=view.Run.runId}}
            view:SetRunInteractionEnabled(true)
            for i=1,20 do _ManualExplorationRequestPollSupportLogic:SupportPoll('default') end
            assert(not view.InventoryButton.Enable and #observed.warnings==0,
                'boss recovery is an intentional lock, not a repeated recovery failure')
            view.SharedBossRecovery=nil
            view.Run.pendingBattleId='unfinished-boss'
            view:SetRunInteractionEnabled(false)
            for i=1,20 do _ManualExplorationRequestPollSupportLogic:SupportPoll('default') end
            assert(not view.InventoryButton.Enable and #observed.warnings==0,
                'an owned pending replay must keep map commands locked')
            view.Run.pendingBattleId=''
            _ManualExplorationRequestPollSupportLogic:SupportPoll('default')
            assert(view.InventoryButton.Enable and #observed.warnings==1,
                'an orphan lock must still recover after the actual replay is cleared')
        ''')

    def test_encounter_and_live_auto_locks_do_not_trigger_repeated_recovery(self):
        h = resume_harness()
        h.lua.execute('''
            deliverResume()
            local view=resumeView
            local party=view:GetPlayerParty()
            view.Manual.currentNodeType='PORT'
            party.pendingEncounter={kind='SQUAD'}
            view:SetRunInteractionEnabled(true)
            assert(not view.InventoryButton.Enable)
            for i=1,5 do _ManualExplorationRequestPollSupportLogic:SupportPoll('default') end
            assert(#observed.warnings==0 and not view.InventoryButton.Enable)
            party.pendingEncounter=nil
            _LiveAutoExplorationUILogic.JobId='auto-job'
            for i=1,5 do _ManualExplorationRequestPollSupportLogic:SupportPoll('default') end
            assert(#observed.warnings==0 and not view.InventoryButton.Enable)
            _LiveAutoExplorationUILogic.JobId=''
            _ManualExplorationRequestPollSupportLogic:SupportPoll('default')
            assert(view.InventoryButton.Enable and #observed.warnings==1,
                'a genuinely stale lock must still recover once')
            _ManualExplorationRequestPollSupportLogic:SupportPoll('default')
            assert(#observed.warnings==1)
        ''')

    def test_continue_finishes_map_cargo_hud_and_loading(self):
        h = resume_harness()
        h.lua.execute('''
            deliverResume(); assertResumeCompleted()
            assert(resumeView.InventoryButton.Enable and observed.nodeInput)
            assert(journal.Sequence==1 and #journal.Grid.rendered==1 and #journal.Handlers==3)
            assert(#security_error_logs==0)
            assert(uiPaths['/ui/ManualExplorationUI/ScreenRoot/Window/Journal/Title'].TextGUIRendererComponent.Text
                =='ui.manual.journal.title - Forest')
            deliverResume()
            assert(observed.loading==1 and observed.inventory==1,'duplicate response was applied twice')
        ''')

    def test_native_bind_failure_is_isolated_and_next_render_retries(self):
        h = resume_harness()
        h.lua.execute('''
            local scroll=uiPaths['/ui/ManualExplorationUI/ScreenRoot/Window/TraceTooltip'].children.Content.ScrollLayoutGroupComponent
            local mt=getmetatable(scroll); local setter=mt.__newindex
            mt.__newindex=function() error('injected native scroll setter failure') end
            deliverResume(); assertResumeCompleted()
            assert(resumeView.InventoryButton.Enable and observed.nodeInput and journal.Grid==nil)
            assert(#security_error_logs==1)
            assert(string.find(security_error_logs[1],'DE-JOURNAL RENDER_FAILED runId=resume-run',1,true))
            assert(string.find(security_error_logs[1],'injected native scroll setter failure',1,true))
            mt.__newindex=setter
            resumeView:Render()
            assert(journal.Sequence==1 and #journal.Grid.rendered==1 and #journal.Handlers==3)
            assert(observed.inventory==2 and observed.loading==1 and #security_error_logs==1)
        ''')

    def test_journal_title_failure_cannot_abort_request_continuation(self):
        h = resume_harness()
        h.lua.execute('''
            journal.SetDungeonName=function() error('injected title failure') end
            deliverResume(); assertResumeCompleted()
            assert(#security_error_logs==1 and string.find(security_error_logs[1],'injected title failure',1,true))
        ''')

    def test_journal_failure_does_not_override_node_choice_lock(self):
        h = resume_harness()
        h.lua.execute('''
            resumeView.NodeFunctionChoiceOpen=true
            journal.SetDungeonName=function() error('injected title failure') end
            deliverResume(); assertResumeCompleted()
            assert(not resumeView.InventoryButton.Enable and not observed.nodeInput)
            assert(not resumeView.Action1Button.Enable and not resumeView.Action2Button.Enable)
            assert(resumeView.NodeFunctionChoiceYesButton.Enable and resumeView.NodeFunctionChoiceNoButton.Enable)
        ''')

    def test_core_map_errors_are_not_swallowed_by_journal_boundary(self):
        h = resume_harness()
        h.lua.execute('''
            _ManualExplorationMapPresenterLogic.RenderNodes=function()
                observed.coreRaised=(observed.coreRaised or 0)+1
                error('injected core map failure')
            end
            -- c57a148fc: the owned-result boundary now hands consumer exceptions to request recovery.
            -- The journal boundary must still not swallow them as a journal failure and finish loading.
            local deliveryFailed={}
            local originalDeliveryFailed=_ManualRequestRecoveryLogic.DeliveryFailed
            _ManualRequestRecoveryLogic.DeliveryFailed=function(self,c,owner,acknowledged)
                table.insert(deliveryFailed,acknowledged)
                return originalDeliveryFailed(self,c,owner,acknowledged)
            end
            local ok,err=pcall(deliverResume)
            _ManualRequestRecoveryLogic.DeliveryFailed=originalDeliveryFailed
            assert(ok,tostring(err))
            assert(observed.coreRaised==1 and #deliveryFailed==1 and deliveryFailed[1]==true)
            assert(observed.loading==0 and observed.pending==0 and #security_error_logs==0)
        ''')


class ExplorationJournalRegression(unittest.TestCase):
    def test_bind_uses_public_scroll_property_and_remains_idempotent(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter()
            assert(p.TooltipScroll.VerticalScrollBarDirection==VerticalScrollBarDirection.TopToBottom)
            local ok,err=pcall(function() p.TooltipScroll.VerticalDirection=3 end)
            assert(not ok and string.find(err,'cannot set VerticalDirection, no such field',1,true))
            local grid,click=p.Grid,p.Latest.callbacks.click
            assert(#p.Handlers==3 and p:Bind() and p:Bind())
            assert(p.Grid==grid and p.Latest.callbacks.click==click and #p.Handlers==3)
        ''')

    def test_incomplete_bind_can_retry_without_a_false_ready_state(self):
        h = footprint_harness()
        h.lua.execute('''
            local p,paths=setupPresenter(true)
            local root='/ui/ManualExplorationUI/ScreenRoot/Window'
            local content=paths[root..'/TraceTooltip'].children.Content
            local text=content.children.Text
            content.children.Text=nil
            assert(not p:Bind() and p.Grid==nil and #p.Handlers==0)
            content.children.Text=text
            local component=text.TextGUIRendererComponent
            text.TextGUIRendererComponent=nil
            assert(not p:Bind() and p.Grid==nil and #p.Handlers==0)
            text.TextGUIRendererComponent=component
            local title=paths[root..'/Journal/Title']
            paths[root..'/Journal/Title']=nil
            assert(not p:Bind() and p.Grid==nil and #p.Handlers==0)
            paths[root..'/Journal/Title']=title
            assert(p:Bind() and #p.Handlers==3)
            p:OnEndPlay()
            assert(p.Grid==nil and #p.Handlers==0)
        ''')

    def test_partial_event_binding_is_cleaned_before_retry(self):
        h = footprint_harness()
        h.lua.execute('''
            local p,paths=setupPresenter(true)
            local tip=paths['/ui/ManualExplorationUI/ScreenRoot/Window/TraceTooltip']
            local connect=tip.ConnectEvent
            tip.ConnectEvent=function(self,event,callback)
                if event==UITouchExitEvent then error('injected exit subscription failure') end
                return connect(self,event,callback)
            end
            local ok,err=pcall(function() p:Bind() end)
            assert(not ok and string.find(err,'injected exit subscription failure',1,true))
            assert(p.Grid==nil,'partial Bind must not publish its readiness sentinel')
            assert(#p.Handlers==2,'each successful subscription must be recorded immediately')
            tip.ConnectEvent=connect
            assert(p:Bind() and #p.Handlers==3)
            local latest=p.Latest
            p:OnEndPlay()
            assert(next(tip.callbacks)==nil and next(latest.callbacks)==nil)
        ''')

    def test_failed_grid_refresh_does_not_commit_the_journal_sequence(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); p.RunId='run'
            local run,viewer=scenario()
            viewer.journalSequence=1
            viewer.explorationJournal={{nodeId='N1',kind='WAIT',details={}}}
            local refresh=p.Grid.Refresh
            p.Grid.Refresh=function() error('injected grid refresh failure') end
            local ok=pcall(function() renderProjected(run,viewer) end)
            assert(not ok and p.Sequence~=1,'failed display was marked up to date')
            p.Grid.Refresh=refresh
            renderProjected(run,viewer)
            assert(p.Sequence==1 and p.Grid.TotalCount==1 and #p.Grid.rendered==1)
            assert(string.find(p.Grid.rendered[1],'N1 - ',1,true))
        ''')

    def test_existing_server_fixture(self):
        h = journal_harness()
        h.load_class("ExplorationJournalFixtureLogic")
        result = h.lua.eval("_ExplorationJournalFixtureLogic:Run()")
        self.assertEqual(result["failed"], 0)
        self.assertGreaterEqual(result["cases"], 19)

    def test_server_fixture_is_in_explicit_diagnostics(self):
        source = (ROOT / "RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua").read_text(encoding="utf-8-sig")
        self.assertTrue("_ExplorationJournalFixtureLogic:Run()" in source,
                        "journal fixture is absent from explicit Maker diagnostics")

    def test_marker_rotation_matches_native_vector3_contract(self):
        native = (ROOT / "Environment/NativeScripts/Component/UITransformComponent.d.mlua").read_text(encoding="utf-8-sig")
        self.assertRegex(native, r"property Vector3 UIRotation\b")
        h = journal_harness()
        h.lua.execute("""
            local presenter = _ExplorationJournalPresenterLogic
            local clones = 0
            presenter.Template = {Clone=function()
                clones=clones+1
                local values = {}
                local transform=setmetatable({}, {
                    __index=values,
                    __newindex=function(self,key,value)
                        if key=='UIRotation' then
                            assert(type(value)=='table' and value.__type=='Vector3',
                                'UIRotation requires Vector3, not a scalar angle')
                        end
                        values[key]=value
                    end})
                return {UITransformComponent=transform, SpriteGUIRendererComponent={},
                    GetChildByName=function() return {Enable=false,UITransformComponent={}} end,
                    ConnectEvent=function(self,event,callback) return callback end}
            end}
            local trace={noticeId=1, freshness='RECENT'}
            local marker=presenter:Marker('1', {trace}, Vector2(10,20), 0, true)
            assert(marker.UITransformComponent.UIRotation.z==0)
            assert(presenter:Marker('1', {trace}, Vector2(20,30), -90, true)==marker)
            assert(marker.UITransformComponent.UIRotation.x==0)
            assert(marker.UITransformComponent.UIRotation.y==0)
            assert(marker.UITransformComponent.UIRotation.z==-90 and clones==1)
        """)

    def make_scroll_harness(self):
        h = journal_harness()
        h.lua.execute("""
            local presenter=_ExplorationJournalPresenterLogic
            presenter.RunId='run'; presenter.SeenRunId='run'
            presenter.Grid={position=0, TotalCount=0, CellSize={y=26}, Spacing={y=1},
                Entity={UITransformComponent={RectSize={y=138}}},
                GetScrollNormalizedPosition=function(self) return self.position end,
                SetScrollNormalizedPosition=function(self,axis,value) self.position=value end,
                Refresh=function() end}
            presenter.Latest={Enable=false}
            presenter.RenderFootprints=function() end
            function journalRows(count)
                local result={}
                for i=1,count do result[i]={sequence=i,nodeId='N1',kind='WAIT',details={}} end
                return result
            end
            function renderJournal(count)
                presenter:Render({runId='run'}, {}, {nodeId='N1',
                    journalSequence=count, explorationJournal=journalRows(count)})
            end
        """)
        return h

    def test_latest_follow_survives_two_updates_before_deferred_scroll(self):
        h = self.make_scroll_harness()
        h.lua.execute("""
            local presenter=_ExplorationJournalPresenterLogic
            renderJournal(5)
            assert(presenter.ScrollTarget==1 and presenter.ScrollDue>0)
            renderJournal(6)
            assert(presenter.ScrollTarget==1, 'new response discarded pending latest-scroll intent')
            assert(presenter.Latest.Enable==false)
            _UtilLogic.ElapsedSeconds=2
            presenter:OnUpdate(0.1)
            assert(presenter.Grid.position==1 and presenter.ScrollDue==0)
        """)

    def test_reading_position_survives_two_updates_before_deferred_scroll(self):
        h = self.make_scroll_harness()
        h.lua.execute("""
            local presenter=_ExplorationJournalPresenterLogic
            presenter.Rows=journalRows(10); presenter.Sequence=10
            presenter.Grid.position=0.5
            local readingOffset=0.5*(10*27-138)
            renderJournal(11)
            renderJournal(12)
            local preservedOffset=presenter.ScrollTarget*(12*27-138)
            assert(math.abs(preservedOffset-readingOffset)<0.000001,
                'coalesced responses shifted the historical row being read')
            assert(presenter.Latest.Enable==true)
        """)

    def test_unnamed_progression_reward_keeps_template_identifier(self):
        h = journal_harness()
        h.lua.execute("""
            local text=_ExplorationJournalPresenterLogic:FormatRow({nodeId='N1',kind='MINING',
                details={rows={{kind='EQUIPMENT',displayName='',templateId='sword.test',quantity=2}}}})
            assert(string.find(text,'sword.test +2',1,true), 'empty displayName hid the reward identity')
            local named=_ExplorationJournalPresenterLogic:FormatRow({nodeId='N1',kind='MINING',
                details={rows={{kind='EQUIPMENT',displayName='Named sword',templateId='sword.test',quantity=-1}}}})
            assert(string.find(named,'Named sword -1',1,true))
        """)

    def test_unnamed_growth_material_is_named_in_the_player_locale(self):
        # Rival plunder grants the crystal with displayName='' so each client names it in its own locale.
        h = journal_harness()
        h.lua.execute("""
            _GrowthItemCatalogLogic.GrowthNames['material.grudge_crystal']='Grudge Crystal'
            local text=_ExplorationJournalPresenterLogic:FormatRow({nodeId='N2',kind='COMBAT',
                details={rows={{kind='GATHERING_MATERIAL',displayName='',templateId='material.grudge_crystal',quantity=1}}}})
            assert(string.find(text,'Grudge Crystal +1',1,true), text)
            local named=_ExplorationJournalPresenterLogic:FormatRow({nodeId='N2',kind='COMBAT',
                details={rows={{kind='GATHERING_MATERIAL',displayName='Server name',templateId='material.grudge_crystal',quantity=1}}}})
            assert(string.find(named,'Server name +1',1,true), named)
        """)

    def test_command_kinds_preserve_valid_skip_and_rest_protocol(self):
        h = journal_harness()
        h.lua.execute("""
            _ExplorationRunQueryLogic={GetNodeForRun=function(self,run,nodeId) return run.nodes[nodeId] end,
                IsRandomNode=function() return false end}
            local run={nodes={N1={nodeType='REST'},N2={nodeType='FARMING'}}}
            local party={nodeId='N1'}
            local journal=_ExplorationJournalDomainLogic
            assert(journal:CommandKind('NODE_FUNCTION_CHOICE','SKIP',party,run)=='SKIP_NODE')
            assert(journal:CommandKind('NODE_FUNCTION_CHOICE','USE',party,run)=='REST')
            for _, command in ipairs({'REST','FULL_REST'}) do
                assert(journal:CommandKind(command,'',party,run)=='REST')
            end
            for _, command in ipairs({'AMBUSH','AMBUSH_DEFEND'}) do
                assert(journal:CommandKind(command,'',party,run)=='AMBUSH')
            end
            assert(journal:CommandKind('WAIT','',party,run)=='WAIT')
            assert(journal:CommandKind('REMOVE_TRACE','',party,run)=='REMOVE_TRACE')
            assert(journal:CommandKind('MOVE_PARTY','N2',party,run)=='ARRIVAL')
            assert(journal:CommandKind('EVENT_CHOICE','PASS',party,run)=='EVENT')
            assert(journal:CommandKind('MINIGAME_COMPLETE','',party,run)=='MINING')
        """)


class FootprintGeometryRegression(unittest.TestCase):
    def test_empty_initial_and_clearing_render_skip_geometry_but_clear_all_marker_state(self):
        h = self.geometry_harness()
        h.lua.execute('''
            local traces=viewer.knownFootprints
            viewer.knownFootprints={};renderGeometry()
            assert(reads.position==4 and reads.half==4 and reads.child==28 and reads.vectors==16)
            assert(reads.geometry==0 and reads.scale==0 and reads.render==1 and enabledMarkerCount(p)==0)
            viewer.knownFootprints=traces;renderGeometry()
            local edge=p.Markers['EDGE_N1:N2_1']
            assert(edge.entity.Enable and edge.backdrop.Enable and next(p.Flashes)~=nil)
            p:ShowTooltip('EDGE_N1:N2_1',Vector2(0,0))
            assert(p.Hovered~='' and p.Tooltip.Enable)
            viewer.knownFootprints={};resetReads();renderGeometry()
            assert(reads.position==4 and reads.half==4 and reads.child==28 and reads.vectors==16)
            assert(reads.geometry==0 and reads.scale==0 and reads.render==1)
            assert(enabledMarkerCount(p)==0 and not edge.backdrop.Enable)
            assert(next(p.Flashes)==nil and p.Hovered=='' and not p.Tooltip.Enable)
            for _,entry in pairs(p.Markers) do
                assert(not entry.entity.Enable)
                if entry.backdrop then assert(not entry.backdrop.Enable) end
                assert(not entry.entity.children.Glow.Enable)
            end
            resetReads();p:RenderFootprints(run,viewer,{})
            assert(reads.geometry==0 and reads.position==0 and reads.half==0 and reads.child==0
                and reads.vectors==0 and reads.scale==0 and reads.render==1)
        ''')

    def test_malformed_metadata_trace_and_edge_preserve_safe_position_fallback(self):
        h = footprint_harness()
        h.lua.execute('setupPresenter()')
        # The actual reader returns (0, 0) for scalar metadata; the generic position port does not.
        h.load_class('ManualExplorationMapViewPolicyLogic', {'GetNodePosition', 'GetAuthoredNodePosition'})
        h.lua.execute('''
            local p=_ExplorationJournalPresenterLogic;local run,viewer=scenario()
            run.graph.nodeLayout.scalar=7
            run.graph.edgeOrder={{fromNodeId='schemaVersion',toNodeId='N2'},
                {fromNodeId='N1',toNodeId='scalar'}}
            local traces={
                {nodeId='schemaVersion',fromNodeId='schemaVersion',toNodeId='N2',
                    tier='EXACT_AGE_AND_DIRECTION',noticeId='metadata'},
                {nodeId='scalar',fromNodeId='N1',toNodeId='scalar',
                    tier='EXACT_AGE_AND_DIRECTION',noticeId='scalar'},
                {nodeId='N2',fromNodeId='schemaVersion',toNodeId='N2',
                    tier='EXACT_AGE_AND_DIRECTION',noticeId='endpoint'}}
            local geometry=p:BuildFootprintGeometry(run)
            assert(geometry.byId.schemaVersion==nil and geometry.byId.scalar==nil and #geometry.obstacles==4)
            for _,id in ipairs({'schemaVersion','scalar','missing'}) do
                local pos=p:FootprintPositionWithGeometry(run,id,geometry)
                assert(pos.x==0 and pos.y==0)
            end
            p:RenderFootprints(run,viewer,traces)
            assert(p.Markers.NODE_schemaVersion.entity.UITransformComponent.anchoredPosition.x==54)
            assert(p.Markers.NODE_scalar.entity.UITransformComponent.anchoredPosition.y==20)
            assert(p.Markers['EDGE_schemaVersion:N2_1'].entity.Enable)
            assert(#p:FootprintPositionsAtScale(run,'N1','scalar',1)==0)
            viewer.knownFootprints=traces;viewer.journalSequence=0;run.runId='metadata'
            p:Render(run,run,viewer);local signature=p.MarkerSignature
            p:Render(run,run,viewer);assert(signature==p.MarkerSignature)
        ''')

    def geometry_harness(self):
        h = footprint_harness()
        h.lua.execute('''
            p=setupPresenter(); run,viewer=scenario();run.runId='geometry'
            viewer.journalSequence=0
            viewer.knownFootprints={
                {nodeId='N1',fromNodeId='N1',toNodeId='N2',tier='EXACT_AGE_AND_DIRECTION',noticeId='a'},
                {nodeId='N2',fromNodeId='N2',toNodeId='N3',tier='EXACT_AGE_AND_DIRECTION',noticeId='b'}}
            reads={position=0,half=0,child=0,render=0,scale=0,geometry=0,vectors=0}
            local vector=Vector2
            Vector2=function(x,y) reads.vectors=reads.vectors+1;return vector(x,y) end
            local build=p.BuildFootprintGeometry
            p.BuildFootprintGeometry=function(self,manual)
                reads.geometry=reads.geometry+1;return build(self,manual)
            end
            local position=_ManualExplorationMapViewPolicyLogic.GetNodePosition
            _ManualExplorationMapViewPolicyLogic.GetNodePosition=function(self,manual,id)
                assert(id~='schemaVersion','metadata was treated as a public node')
                reads.position=reads.position+1;return position(self,manual,id)
            end
            local node=_ManualExplorationMapPresenterLogic.NodeTemplate
            local child=node.GetChildByName
            node.GetChildByName=function(self,name)
                reads.child=reads.child+1;return child(self,name)
            end
            local half=p.FootprintNodeHalfSize
            p.FootprintNodeHalfSize=function(self,id)
                reads.half=reads.half+1;return half(self,id)
            end
            local render=p.RenderFootprintsWithGeometry
            p.RenderFootprintsWithGeometry=function(self,...)
                reads.render=reads.render+1;return render(self,...)
            end
            local scale=p.FootprintPositionsAtScaleWithGeometry
            p.FootprintPositionsAtScaleWithGeometry=function(self,...)
                reads.scale=reads.scale+1;return scale(self,...)
            end
            function resetReads() reads={position=0,half=0,child=0,render=0,scale=0,geometry=0,vectors=0} end
            function renderGeometry() p:Render(run,run,viewer) end
        ''')
        return h

    def test_fixed_size_positions_keep_clear_long_route_coordinates(self):
        h = self.geometry_harness()
        # Long-route coordinates remain stable; a blocked short route no longer shrinks its stamp.
        h.lua.execute('''
            local cases={
                {240,0,1,{{75,0},{105,0},{135,0},{165,0}}},
                {160,0,1,{{65,0},{95,0}}},
                {120,0,1,{}},
                {0,240,1,{{0,75},{0,105},{0,135},{0,165}}},
                {240,120,1,{{79.75077640500379,39.875388202501895},
                    {106.58359213500127,53.291796067500634},
                    {133.41640786499875,66.70820393249937},
                    {160.2492235949962,80.1246117974981}}},
                {0,0,1,{}}}
            for _,case in ipairs(cases) do
                run.graph.nodeLayout={schemaVersion=1,N1={x=0,y=0},N2={x=case[1],y=case[2]}}
                local result=p:FootprintLayout(run,'N1','N2')
                assert(result.scale==case[3] and #result.positions==#case[4])
                local reverse=p:FootprintPositions(run,'N2','N1')
                for i,pos in ipairs(result.positions) do
                    assert(math.abs(pos.x-case[4][i][1])<1e-12 and math.abs(pos.y-case[4][i][2])<1e-12)
                    assert(pos.x==reverse[#reverse-i+1].x and pos.y==reverse[#reverse-i+1].y)
                end
            end
        ''')

    def test_changed_render_shares_geometry_and_identical_signature_skips_snapshot(self):
        h = self.geometry_harness()
        h.lua.execute('''
            local weak=setmetatable({},{__mode='v'})
            local build=p.BuildFootprintGeometry
            p.BuildFootprintGeometry=function(self,manual)
                local geometry=build(self,manual);weak[#weak+1]=geometry;return geometry
            end
            renderGeometry()
            assert(reads.position==8 and reads.half==8 and reads.child==56 and reads.render==1)
            local first=p.Markers['EDGE_N1:N2_1'].entity
            assert(first.UITransformComponent.anchoredPosition.x==75)
            resetReads();renderGeometry()
            assert(reads.position==4 and reads.half==4 and reads.child==28 and reads.render==0)
            assert(reads.geometry==0 and reads.scale==0 and reads.vectors==16,
                'unchanged signatures must not allocate geometry, obstacles or margin vectors')
            assert(p.Markers['EDGE_N1:N2_1'].entity==first)
            assert(p.FootprintGeometry==nil and p._T.FootprintGeometry==nil)
            collectgarbage('collect');assert(next(weak)==nil,'render retained geometry after returning')
        ''')

    def test_fixed_size_layout_uses_one_snapshot_and_standalone_calls_read_fresh(self):
        h = self.geometry_harness()
        h.lua.execute('''
            run.graph.nodeLayout={schemaVersion=1,N1={x=0,y=0},N2={x=120,y=0}}
            local compact=p:FootprintLayout(run,'N1','N2')
            assert(compact.scale==1 and #compact.positions==0 and reads.scale==1)
            assert(reads.position==2 and reads.half==2 and reads.child==14)
            run.graph.nodeLayout.N2.x=240;resetReads()
            local fresh=p:FootprintPositionsAtScale(run,'N1','N2',1)
            assert(#fresh==4 and fresh[1].x==75)
            assert(reads.position==2 and reads.half==2 and reads.child==14)
            run.graph.nodeLayout.N3={x=120,y=0};resetReads()
            assert(#p:FootprintPositionsAtScale(run,'N1','N2',1)==0)
            assert(reads.position==3 and reads.half==3 and reads.child==21)
        ''')

    def test_next_render_observes_position_art_scale_skin_and_native_resize(self):
        h = self.geometry_harness()
        h.lua.execute('''
            local node=_ManualExplorationMapPresenterLogic.NodeTemplate
            node.Id='geometry-token';local visual=uiEntity('Visual')
            visual.UITransformComponent.RectSize=Vector2(92,88);node.children.Visual=visual
            renderGeometry()
            local function changed(mutate)
                local previous=p.MarkerSignature;mutate();resetReads();renderGeometry()
                assert(p.MarkerSignature~=previous and reads.render==1,'next render reused stale signature')
                assert(reads.position==8 and reads.half==8 and reads.child==56)
                local fresh=p:FootprintLayout(run,'N1','N2')
                for i,pos in ipairs(fresh.positions) do
                    local actual=p.Markers['EDGE_N1:N2_'..i].entity.UITransformComponent
                    assert(actual.anchoredPosition.x==pos.x and actual.anchoredPosition.y==pos.y)
                    assert(actual.RectSize.x==33*fresh.scale)
                end
            end
            changed(function() run.graph.nodeLayout.N2.x=260 end)
            changed(function() visual.UITransformComponent.RectSize=Vector2(96,96) end)
            changed(function() visual.UITransformComponent.anchoredPosition=Vector2(3,4) end)
            changed(function() visual.UITransformComponent.UIScale=Vector3(1.1,1.2,1) end)
            changed(function() node.UITransformComponent.UIScale=Vector3(1.1,1.1,1) end)
            changed(function() _DungeonUISkinLogic={NodeSkinKeys={['geometry-token']='FOREST'}} end)
            -- Resolution/layout changes reach this method through the current native RectSize.
            changed(function() visual.UITransformComponent.RectSize=Vector2(104,102) end)
            changed(function() _DungeonUISkinLogic.NodeSkinKeys={} end)
            viewer.knownFootprints={};renderGeometry()
            assert(enabledMarkerCount(p)==0,'empty traces must still clear old markers')
        ''')

    def test_reentrant_layout_does_not_replace_outer_geometry(self):
        h = self.geometry_harness()
        h.lua.execute('''
            local marker=p.Marker;local nested=false
            p.Marker=function(self,...)
                if not nested then
                    nested=true
                    local other={graph={nodeLayout={N1={x=1000,y=0},N2={x=1240,y=0}}}}
                    local positions=self:FootprintPositions(other,'N1','N2')
                    assert(positions[1].x==1075)
                end
                return marker(self,...)
            end
            renderGeometry()
            assert(nested and reads.position==10 and reads.half==10 and reads.child==70)
            assert(p.Markers['EDGE_N1:N2_1'].entity.UITransformComponent.anchoredPosition.x==75)
            assert(p.Markers['EDGE_N2:N3_1'].entity.UITransformComponent.anchoredPosition.x==315)
        ''')

    def test_failed_render_retries_with_new_geometry_without_committing_signature(self):
        h = self.geometry_harness()
        h.lua.execute('''
            local weak=setmetatable({},{__mode='v'});local build=p.BuildFootprintGeometry
            p.BuildFootprintGeometry=function(self,manual)
                local geometry=build(self,manual);weak[1]=geometry;return geometry
            end
            local marker=p.Marker
            p.Marker=function() error('native marker test failure') end
            local ok=pcall(renderGeometry)
            assert(not ok and p.MarkerSignature=='','failed render committed its signature')
            collectgarbage('collect');assert(weak[1]==nil,'failure retained geometry')
            p.Marker=marker;run.graph.nodeLayout.N2.x=300;resetReads();renderGeometry()
            assert(reads.position==8 and reads.half==8 and reads.child==56 and reads.render==1)
            local fresh=p:FootprintPositions(run,'N1','N2')
            assert(p.Markers['EDGE_N1:N2_1'].entity.UITransformComponent.anchoredPosition.x==fresh[1].x)
            p:OnEndPlay();collectgarbage('collect');assert(weak[1]==nil)
        ''')


class FootprintContractRegression(unittest.TestCase):
    def test_client_graph_metadata_is_not_a_footprint_collision_node(self):
        h = footprint_harness()
        h.load_class('PlayerRunStateClientProjectionSupportLogic', {'BuildClientGraphProjection'})
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario()
            run.graph.nodeOrder={'N1','N2','N3','N9'}
            run.graph.presentationNodes={{nodeId='N1'},{nodeId='N2'},{nodeId='N3'}}
            for index,edge in ipairs(run.graph.edgeOrder) do edge.edgeId='E'..index end
            local projection=_PlayerRunStateClientProjectionSupportLogic
            projection.BuildClientVisitedNodeSet=function() return {N1=true,N2=true} end
            projection.BuildClientVisibleNodeSet=function() return {N1=true,N2=true,N3=true} end
            _ExplorationRunQueryLogic.GetNodeForRun=function(_,manual,id) return manual.graph.nodeLayout[id] end
            _ManualExplorationNodeFunctionLedgerSupportLogic={IsArrivalReady=function() return false end}
            local graph=projection:BuildClientGraphProjection(run,viewer).graph
            run.graph=_HttpService:JSONDecode(_HttpService:JSONEncode(graph))
            assert(run.graph.nodeLayout.schemaVersion==1 and #run.graph.nodeOrder==3)
            publishedManual,publishedViewer=run,viewer
        ''')
        # Execute the actual coordinate reader as well as the public projection and footprint path.
        h.load_class('ManualExplorationMapViewPolicyLogic', {'GetNodePosition', 'GetAuthoredNodePosition'})
        h.lua.execute('''
            local p=_ExplorationJournalPresenterLogic
            local run,viewer=publishedManual,publishedViewer
            local positions=p:FootprintPositions(run,'N1','N2')
            assert(#positions>0 and run.graph.nodeLayout.schemaVersion==1)
            for _,pos in ipairs(positions) do assert(pos.x>0 and pos.x<240 and math.abs(pos.y)<0.001) end
            p:RenderFootprints(run,viewer,{{nodeId='N1',fromNodeId='N1',toNodeId='N2',
                tier='EXACT_AGE_AND_DIRECTION',freshness='RECENT',noticeId='published',isOwn=false}})
            assert(p.Markers['EDGE_N1:N2_1']~=nil)
        ''')

    def test_reported_edge_keys_use_safe_unique_names_and_reuse_by_route(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter()
            local names={}
            local traces={{tier='EXACT_AGE_AND_DIRECTION',freshness='RECENT',isOwn=true}}
            for _,key in ipairs({'EDGE_N27:N28_1','EDGE_N28:N29_1','EDGE_N14:N29_1',
                'EDGE_N28:N27_1','EDGE_N27_N28_1'}) do
                local first=p:Marker(key,traces,Vector2(0,0),0,false)
                assert(string.match(first.Name,'^Footprint_%d+$') and not names[first.Name])
                names[first.Name]=true
                assert(p:Marker(key,traces,Vector2(1,2),90,false)==first,'route key owns reuse')
                assert(first.UITransformComponent.anchoredPosition.x==1 and first.UITransformComponent.UIRotation.z==90)
                first.callbacks.enter({TouchPoint=Vector2(0,0)})
                assert(p.Hovered==key,'hover retains the original directed key')
            end
            local previous=p.MarkerSerial
            p:ResetSession()
            local nextMarker=p:Marker('EDGE_N27:N28_1',traces,Vector2(0,0),0,false)
            assert(p.MarkerSerial==previous+1 and not names[nextMarker.Name],'reset never reuses a pending-destroy name')
        ''')

    def test_own_trail_masks_rival_art_but_keeps_both_descriptions(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario()
            local own=rawTrace(viewer.partyId,6,20,'N1','N2');own.action='MOVE'
            local rival=rawTrace('P02',8,20,'N2','N1');rival.action='MOVE'
            run.traces={N1={own,rival}}
            scan(run,viewer,'N1')
            local traces=_ExplorationJournalDomainLogic:ProjectFootprints(run,viewer)
            for _,t in ipairs(_ExplorationJournalDomainLogic:ProjectOwnFootprints(run,viewer)) do table.insert(traces,t) end
            p:RenderFootprints(run,viewer,traces)
            local edge=p.Markers['EDGE_N1:N2_1']
            assert(edge~=nil and #edge.traces==2)
            assert(edge.entity.SpriteGUIRendererComponent.Color.r==0.9)
            local text=p:TraceGroupText(edge.traces)
            assert(string.find(text,'trace.own',1,true) and string.find(text,'trace.recent',1,true))
            assert(edge.entity.UITransformComponent.UIRotation.z==-90,
                'grey trail must follow our direction, not the first rival observation')
            -- In-place erasing was retired (2026-10-25); a trace-erasing move simply never stamps (see below).
        ''')

    def test_empty_initial_and_final_lists_do_not_encode_empty_tables(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario()
            local encode=_HttpService.JSONEncode
            _HttpService.JSONEncode=function(self,value)
                assert(next(value)~=nil,'native JSON port rejects ambiguous empty tables')
                return encode(self,value)
            end
            renderProjected(run,viewer)
            assert(enabledMarkerCount(p)==0)
            run.traces={N1={rawTrace('P02',8,13,'N1','N2')}}; scan(run,viewer,'N1')
            renderProjected(run,viewer); assert(enabledMarkerCount(p)>0)
            run.traces.N1=nil
            renderProjected(run,viewer)
            assert(enabledMarkerCount(p)==0 and next(p.Flashes)==nil and not p.Tooltip.Enable)
        ''')

    def test_every_successful_normal_move_stamps_both_nodes_and_scans_waiter(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            _ManualExplorationCommandDomainLogic:ApplyMovePartyCommand(run,mover,'N2',100,'BOSS')
            assert(#run.traces.N1==1 and #run.traces.N2==1)
            assert(run.traces.N1[1].fromNodeId=='N1' and run.traces.N1[1].toNodeId=='N2')
            assert(#projected(run,viewer)==1 and #viewer.explorationJournal==1)
            assert(projected(run,viewer)[1].health=='EXHAUSTED')
            run.turn=9
            _ManualExplorationCommandDomainLogic:ApplyMovePartyCommand(run,mover,'N3',100,'BOSS')
            assert(#run.traces.N2==2 and #run.traces.N3==1)
            assert(run.traces.N2[2].fromNodeId=='N2' and run.traces.N2[2].toNodeId=='N3')
        ''')

    def test_trace_erasing_move_leaves_no_passage_costs_supply_and_keeps_old_traces(self):
        # 2026-10-25: erasing traces is a move option. That move stamps neither end, adds no trace meter, costs
        # the tactical supply on top of the road, and leaves footprints made earlier where they were.
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            run.traces={N9={rawTrace('P01',7,12,'N8','N9')}}
            local supply,trace=mover.supply,mover.trace
            local extra=_ExplorationRuleCatalogLogic:GetInteger('MANUAL_TACTICAL_ACTION_SUPPLY_COST')
            mover.moveEraseTrace=true
            assert(_ManualExplorationCommandDomainLogic:ApplyMovePartyCommand(run,mover,'N2',100,'BOSS')~='NODE_CONGESTED')
            mover.moveEraseTrace=nil
            assert(mover.nodeId=='N2' and run.traces.N1==nil and run.traces.N2==nil,'no footprint at either end')
            assert(#run.traces.N9==1,'earlier footprints stay')
            assert(mover.trace==trace,'no trace meter gain')
            local road=supply-mover.supply
            assert(road>=extra,'erasing costs the tactical supply on top of the road: '..tostring(road))
            assert(#projected(run,viewer)==0 and viewer.explorationJournal==nil,'the waiter sees nothing new')
            _ManualExplorationCommandDomainLogic:ApplyMovePartyCommand(run,mover,'N3',100,'BOSS')
            assert(#run.traces.N2==1 and #run.traces.N3==1,'the next ordinary move stamps again')
            assert(supply-road-mover.supply==road-extra,'an ordinary move costs only the road')
        ''')
        h.load_class('ManualExplorationCommandDomainLogic', {'ParseMoveArgument'})
        h.lua.execute('''
            local d=_ManualExplorationCommandDomainLogic
            local a=d:ParseMoveArgument('N2|ERASE_TRACE'); assert(a.nodeId=='N2' and a.eraseTrace==true)
            local b=d:ParseMoveArgument('N2'); assert(b.nodeId=='N2' and b.eraseTrace==false)
            local c=d:ParseMoveArgument('|ERASE_TRACE'); assert(c.nodeId=='|ERASE_TRACE' and c.eraseTrace==false)
        ''')

    def test_automatic_moves_also_stamp_the_same_passage(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario(); run.autoMode=true
            _ManualExplorationCommandDomainLogic:ApplyMovePartyCommand(run,mover,'N2',100,'BOSS')
            assert(#run.traces.N1==1 and #run.traces.N2==1)
            assert(run.traces.N1[1].condition.injuryEvidence==true)
        ''')

    def test_failed_detection_does_not_prevent_trace_creation(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario(); viewer.sense=1
            _ManualExplorationCommandDomainLogic:ApplyMovePartyCommand(run,mover,'N2',100,'BOSS')
            assert(#run.traces.N1==1 and #run.traces.N2==1)
            assert(#projected(run,viewer)==0 and viewer.explorationJournal==nil)
        ''')

    def test_retreat_has_one_departure_trace_and_no_optional_record_flag(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            assert(_ManualExplorationEncounterDomainLogic:ApplyEncounterRetreat(run,mover,false,''))
            assert(#run.traces.N1==1 and #run.traces.N2==1 and #viewer.explorationJournal==1)
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run,mover,'N2','N2')
            assert(#run.traces.N1==1 and #run.traces.N2==1)
            local blocked,v,m=scenario(); blocked.retreatBlocked=true
            assert(not _ManualExplorationEncounterDomainLogic:ApplyEncounterRetreat(blocked,m,false,''))
            assert(blocked.traces==nil)
        ''')
        source = (ROOT / "RootDesk/MyDesk/Exploration/Domain/ManualExplorationPartyDomainLogic.mlua").read_text(encoding="utf-8-sig")
        self.assertNotIn("boolean recordTrace", source)

    def test_congested_move_does_not_create_a_passage(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            local capacity=_ExplorationRuleCatalogLogic:GetInteger('MANUAL_NODE_CAPACITY_NORMAL')
            for i=1,capacity do run.parties['BLOCK'..i]=squad('BLOCK'..i,'N2',1) end
            assert(_ManualExplorationCommandDomainLogic:ApplyMovePartyCommand(run,mover,'N2',100,'BOSS')=='NODE_CONGESTED')
            assert(mover.nodeId=='N1' and run.traces==nil)
        ''')

    def test_cleanup_is_local_and_syncs_shortened_lifetime_without_rewriting_history(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            run.traces={N1={rawTrace('P02',7,12,'N1','N2'),rawTrace('P03',7,12,'N1','N2')},
                N9={rawTrace('P02',7,12,'N8','N9')}}
            scan(run,viewer,'N1'); scan(run,viewer,'N9')
            local history=_HttpService:JSONEncode(viewer.explorationJournal)
            _ManualExplorationPartyDomainLogic:ReduceOwnTrace(run,mover,30)
            assert(run.traces.N1[1].expiresTick==90)
            assert(run.traces.N1[2].expiresTick==120 and run.traces.N9[1].expiresTick==120)
            local key=_ExplorationJournalDomainLogic:GetTraceKey(run.traces.N1[1],'N1')
            assert(viewer.knownFootprints[key].expiresTick==90)
            assert(#projected(run,viewer)==3)
            run.elapsedTicks=90; _ManualExplorationEnvironmentDomainLogic:SupportExpireEnvironmentTraces(run)
            assert(#projected(run,viewer)==2)
            assert(_HttpService:JSONEncode(viewer.explorationJournal)==history)
        ''')

    def test_natural_expiry_clears_hunt_tiebreak_summary_and_preserves_live_knowledge(self):
        # Actual scan, expiry, lifetime sync and hunt selection; route cost is an explicit port.
        h = footprint_harness()
        h.load_class("RivalEncounterPolicyLogic", {"MatchesAnyPartyToken", "MatchesPartyToken", "ClassifyPartyListKind"})
        h.load_class("AutoExplorationDecisionLogic", {"BtSelectListedRival"})
        h.lua.execute('''
            local run,viewer,mover=scenario()
            run.parties.P03=squad('P03','N3',10)
            run.partyOrder={'P01','P02','P03'}
            viewer.strategyPlan={huntTokens={'P02','P03'}}
            _RivalEncounterPolicyLogic.PassesHuntWinGate=function() return true end
            run.traces={N1={rawTrace('P02',7,12,'N1','N2'),rawTrace('P03',7,10,'N1','N3')}}
            scan(run,viewer,'N1')
            assert(viewer.lastTraceIntel.partyId=='P03')
            viewer.rivalIntelByPartyId.P02.proximity={nodeId='N2'}
            viewer.rivalIntelByPartyId.P02.event={nodeId='N2',expiresTick=100}
            viewer.rivalIntelByPartyId.P03.event={nodeId='N3',expiresTick=100}
            run.cachedOwnRoutes={distance={N2=1,N3=1}}
            _AutoExplorationPathfindingLogic.ReadRouteMetricsFromTable=function()
                return {ok=true,cost=1}
            end
            local history=_HttpService:JSONEncode(viewer.explorationJournal)
            local decision=_AutoExplorationDecisionLogic
            assert(decision:BtSelectListedRival(run,viewer,'HUNT').other.partyId=='P03')
            run.elapsedTicks=100
            _ManualExplorationPartyDomainLogic:ExpireRivalIntel(run)
            _ManualExplorationEnvironmentDomainLogic:SupportExpireEnvironmentTraces(run)
            assert(viewer.lastTraceIntel==nil and viewer.rivalIntelByPartyId.P03.trace==nil)
            assert(#run.traces.N1==1 and run.traces.N1[1].partyId=='P02')
            assert(viewer.rivalIntelByPartyId.P02.trace~=nil and #projected(run,viewer)==1)
            assert(viewer.rivalIntelByPartyId.P02.proximity.nodeId=='N2')
            assert(viewer.rivalIntelByPartyId.P03.event.nodeId=='N3')
            assert(decision:BtSelectListedRival(run,viewer,'HUNT').other.partyId=='P02')
            assert(_HttpService:JSONEncode(viewer.explorationJournal)==history)
            _ManualExplorationEnvironmentDomainLogic:SupportExpireEnvironmentTraces(run)
            assert(#run.traces.N1==1 and _HttpService:JSONEncode(viewer.explorationJournal)==history)
        ''')

    def test_immediate_cleanup_clears_derived_rival_trace_but_keeps_proximity(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            run.traces={N1={rawTrace('P02',7,10,'N1','N2')}}; scan(run,viewer,'N1')
            viewer.rivalIntelByPartyId.P02.proximity={nodeId='N2'}
            _ManualExplorationPartyDomainLogic:ReduceOwnTrace(run,mover,30)
            assert(#projected(run,viewer)==0)
            assert(viewer.rivalIntelByPartyId.P02.trace==nil and viewer.lastTraceIntel==nil)
            assert(viewer.rivalIntelByPartyId.P02.proximity.nodeId=='N2')
            assert(#viewer.explorationJournal==1)
        ''')

    def test_remove_all_event_clears_old_observations_at_every_node(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            run.traces={N1={rawTrace('P02',7,12,'N1','N2')},N9={rawTrace('P02',7,12,'N8','N9')}}
            scan(run,viewer,'N1'); scan(run,viewer,'N9')
            assert(_DungeonEventLogic:SupportApplyCanonicalRevealOp(run,mover,{},{},{},'',10000,'REMOVE_ALL_TRACES'))
            assert(#projected(run,viewer)==0 and viewer.rivalIntelByPartyId.P02.trace==nil)
            assert(#viewer.explorationJournal==2)
        ''')

    def test_projection_reconciles_stale_saved_expiry_and_preserves_frozen_health(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            run.traces={N1={rawTrace('P02',7,12,'N1','N2')}}; scan(run,viewer,'N1')
            mover.memberHpBp.P02=10000; mover.snapshots[1].injurySeverity='NONE'
            local saved=_HttpService:JSONDecode(_HttpService:JSONEncode(run))
            assert(projected(saved,saved.parties.P01)[1].health=='EXHAUSTED')
            saved.traces.N1=nil
            assert(#projected(saved,saved.parties.P01)==0)
            assert(#saved.parties.P01.explorationJournal==1)
        ''')

    def test_node_scan_batches_descriptions_once_and_keeps_notice_ids_on_upgrade(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer=scenario(); viewer.sense=10
            run.traces={N1={rawTrace('P02',6,20,'N1','N2'),rawTrace('P03',8,20,'N1','N2')}}
            scan(run,viewer,'N1')
            assert(viewer.journalSequence==1 and #viewer.explorationJournal[1].details.traces==2)
            local first=projected(run,viewer); local a,b=first[1].noticeId,first[2].noticeId
            assert(a~=b and first[1].age==nil and first[1].health==nil and first[1].multipleParties)
            scan(run,viewer,'N1'); assert(viewer.journalSequence==1)
            viewer.sense=25; scan(run,viewer,'N1')
            local upgraded=projected(run,viewer)
            assert(viewer.journalSequence==2 and viewer.explorationJournal[2].kind=='TRACE_UPGRADE')
            assert(upgraded[1].noticeId==a and upgraded[2].noticeId==b)
            assert(#viewer.explorationJournal[2].details.traces==2)
            scan(run,viewer,'N1'); assert(viewer.journalSequence==2)
            local json=_HttpService:JSONEncode(upgraded)
            assert(not string.find(json,'P02',1,true) and not string.find(json,'hiderSense',1,true))
            local intel=_PlayerRunStateClientProjectionSupportLogic:ProjectClientTraceIntel(viewer.lastTraceIntel)
            assert(intel.sourceTraceKey==nil and intel.partyId==nil)
        ''')

    def test_same_squad_passages_and_unseen_squad_do_not_claim_multiple_expeditions(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer=scenario()
            run.traces={N1={rawTrace('P02',6,20,'N1','N2'),rawTrace('P02',8,20,'N1','N2'),
                rawTrace('SECRET',8,20,'N1','N2',100)}}
            scan(run,viewer,'N1'); local traces=projected(run,viewer)
            assert(#traces==2 and not traces[1].multipleParties and not traces[2].multipleParties)
            local p=setupPresenter()
            assert(p:TraceGroupPreamble(traces)=='ui.manual.journal.trace.multiple_passages')
            local rows=p:BuildJournalRows(viewer.explorationJournal)
            assert(rows[1].text=='ui.manual.journal.trace.multiple_passages')
        ''')

    def test_one_node_badge_and_one_directed_trail_explain_every_trace(self):
        h = footprint_harness()
        h.lua.execute(r'''
            local p=setupPresenter(); local run,viewer=scenario()
            run.traces={N1={rawTrace('P02',6,20,'N1','N2'),rawTrace('P03',8,20,'N1','N2')}}
            run.traces.N1[2].condition={health='HEALTHY',injuryEvidence=false}
            scan(run,viewer,'N1'); renderProjected(run,viewer)
            assert(enabledMarkerCount(p)==5,'one injury badge plus four dense edge steps')
            local node=p.Markers.NODE_N1
            assert(#node.traces==2 and node.entity.children.BloodDrop.Enable)
            assert(not p.Markers['EDGE_N1:N2_1'].entity.children.BloodDrop.Enable)
            node.entity.callbacks.enter({TouchPoint=Vector2(0,0)})
            local text=p.TooltipText.Text
            assert(string.find(text,'multiple_parties',1,true))
            assert(string.find(text,'1. ',1,true) and string.find(text,'2. ',1,true))
            assert(string.find(text,'health.exhausted',1,true) and string.find(text,'health.healthy',1,true))
            local journal=table.concat(p.Grid.rendered,'\n')
            assert(string.find(journal,'multiple_parties',1,true))
            assert(string.find(journal,'health.exhausted',1,true) and string.find(journal,'health.healthy',1,true))
            local entity=node.entity
            _UtilLogic.ElapsedSeconds=2; p:OnUpdate(1)
            assert(entity.Enable and not entity.children.Glow.Enable)
            run.traces.N1[1].expiresTick=80; renderProjected(run,viewer)
            assert(p.Markers.NODE_N1.entity==entity and #p.Markers.NODE_N1.traces==1)
            assert(not entity.children.BloodDrop.Enable and next(p.Flashes)==nil)
            assert(not string.find(p.TooltipText.Text,'multiple_parties',1,true))
        ''')

    def test_hidden_edges_are_not_inferred_and_opposite_directions_stay_distinct(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario()
            run.traces={N1={rawTrace('P02',6,20,'N1','N2'),rawTrace('P03',8,20,'N2','N1')}}
            scan(run,viewer,'N1'); renderProjected(run,viewer)
            assert(enabledMarkerCount(p)==9,'one injury badge plus four steps in each disclosed direction')
            assert(p.Markers['EDGE_N1:N2_1'].entity.UITransformComponent.UIRotation.z==-90)
            assert(p.Markers['EDGE_N2:N1_1'].entity.UITransformComponent.UIRotation.z==90)
            run.graph.edgeOrder={}
            renderProjected(run,viewer)
            assert(enabledMarkerCount(p)==1)
            p:ApplyCamera(Vector2(-240,-10))
            assert(p.Layer.UITransformComponent.anchoredPosition.x==-240)
        ''')

    def test_rival_badge_uses_latest_disclosed_direction_and_long_edges_keep_thirty_two_cap(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario()
            run.graph.nodeLayout.N2={x=960,y=960}
            local older=rawTrace('P02',6,20,'N1','N2')
            local latest=rawTrace('P03',8,20,'N2','N1')
            run.traces={N1={older,latest}}
            scan(run,viewer,'N1'); renderProjected(run,viewer)
            assert(math.abs(p.Markers.NODE_N1.entity.UITransformComponent.UIRotation.z+225)<0.001)
            local count=0
            for key,e in pairs(p.Markers) do
                if e.entity.Enable and string.find(key,'EDGE_N1:N2_',1,true)==1 then
                    count=count+1
                    assert(math.abs(e.entity.UITransformComponent.UIRotation.z+45)<0.001)
                end
            end
            assert(count==32)
            local first=p.Markers['EDGE_N1:N2_1'].entity.UITransformComponent.anchoredPosition
            local nextStep=p.Markers['EDGE_N1:N2_2'].entity.UITransformComponent.anchoredPosition
            local delta=nextStep-first
            assert(math.sqrt(delta.x*delta.x+delta.y*delta.y)>=30-0.000001)
            assert(first.x>46+math.sqrt(0.5)*28 or first.y>44+math.sqrt(0.5)*28)
            run.graph.edgeOrder={}
            renderProjected(run,viewer)
            assert(enabledMarkerCount(p)==1 and p.Markers.NODE_N1.entity.UITransformComponent.UIRotation.z==0,
                'undisclosed edges do not create a claimed direction')
        ''')

    def test_trace_opening_copy_is_concise_and_age_disclosure_is_respected(self):
        h = footprint_harness()
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv').open(
                encoding='utf-8-sig', newline='') as f:
            texts = {row['Key']: row['ko'] for row in csv.DictReader(f)}
        h.lua.globals().copyTexts = h.lua.table_from(texts)
        h.lua.execute('''
            _PresentationCopyCatalogLogic.Text=function(self,key) return copyTexts[key] or key end
            local p=setupPresenter()
            assert(p:TraceText({isOwn=true,freshness='RECENT'})=='내 탐험대의 흔적입니다.')
            assert(p:TraceText({isOwn=true,freshness='OLD'})=='내 탐험대의 흔적입니다.')
            assert(p:TraceText({freshness='RECENT'})=='다른 탐험대가 지나간 선명한 흔적입니다.')
            assert(p:TraceText({freshness='OLD'})=='다른 탐험대가 지나간 흐릿한 흔적입니다.')
            assert(p:TraceText({freshness='UNKNOWN'})=='다른 탐험대가 지나간 흔적입니다.')
            assert(p:TraceText({fromNodeId='N2',toNodeId='N1'})=='다른 탐험대가 지나간 흔적입니다.')
            assert(p:TraceText({})=='다른 탐험대가 지나간 흔적입니다.')
        ''')

    def test_long_tooltip_can_be_entered_scrolled_and_closed(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario(); run.traces={N1={}}
            for i=1,20 do table.insert(run.traces.N1,rawTrace('OTHER'..i,8,20,'N1','N2')) end
            scan(run,viewer,'N1'); renderProjected(run,viewer)
            local mark=p.Markers.NODE_N1.entity
            mark.callbacks.enter({TouchPoint=Vector2(930,500)})
            assert(p.Tooltip.UITransformComponent.RectSize.y<=560)
            assert(p.TooltipText.Entity.UITransformComponent.RectSize.y>p.TooltipScroll.Entity.UITransformComponent.RectSize.y)
            mark.callbacks.exit({}); assert(p.TooltipHideDue>0)
            p.Tooltip.callbacks.enter({}); assert(p.TooltipHideDue==0)
            _UtilLogic.ElapsedSeconds=1.1; p:OnUpdate(0.1)
            p.TooltipScroll:SetScrollNormalizedPosition(UITransformAxis.Vertical,1)
            assert(p.TooltipScroll.position==1 and p.Tooltip.Enable)
            assert(string.find(p.TooltipText.Text,'20. ',1,true))
            p.Tooltip.callbacks.exit({})
            local hideDue=p.TooltipHideDue
            run.turn=9; renderProjected(run,viewer)
            assert(p.TooltipHideDue==hideDue,'data refresh must not cancel a pointer-exit deadline')
            _UtilLogic.ElapsedSeconds=2; p:OnUpdate(1)
            assert(not p.Tooltip.Enable and p.Hovered=='')
            p:OnEndPlay(); assert(next(mark.callbacks)==nil and mark.destroyed)
        ''')

    def test_grouped_log_wraps_without_losing_late_trace_details(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); p.Grid.CellSize.x=180
            local rows=p:BuildJournalRows({{nodeId='N1',kind='TRACE',details={traces={
                {freshness='RECENT',tier='DIRECTION_AGE_AND_INJURY',health='EXHAUSTED',injuryEvidence=true,multipleParties=true},
                {freshness='OLD',tier='DIRECTION_AGE_AND_INJURY',health='HEALTHY',age=5,multipleParties=true}}}}})
            local compact=''
            for _,row in ipairs(rows) do
                assert(p.RowText:GetPreferredWidth(p:FormatRow(row))<=180)
                compact=compact..row.text:gsub('%s','')
            end
            assert(string.find(compact,'health.exhausted',1,true) and string.find(compact,'health.healthy',1,true))
            local korean={}; p:AppendJournalLine(korean,'N1','TRACE','서로 다른 흔적들이 보인다. 여러 탐험대가 이곳을 지나간 흔적이다.')
            for _,row in ipairs(korean) do assert(utf8.len(row.text)~=nil) end
        ''')

    def test_authored_tooltip_builder_is_scoped_and_idempotent(self):
        js = r'''
            const assert=require('node:assert/strict');
            const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
            const {patchFootprintTooltip}=require('./tools/msw/builders/patch_exploration_journal_ui.cjs');
            const b=UIBuilder.read('ui/ManualExplorationUI.ui');
            const tip='ScreenRoot/Window/TraceTooltip', abs='/ui/ManualExplorationUI/'+tip;
            const unrelated=()=>JSON.stringify(b.listEntities().filter(x=>!x.path.startsWith(abs)).map(x=>b.find(x.path)));
            const before=unrelated(); patchFootprintTooltip(b); const once=JSON.stringify(b.build());
            patchFootprintTooltip(b); assert.equal(JSON.stringify(b.build()),once); assert.equal(unrelated(),before);
            assert(b.hasComponent(tip,'MOD.Core.UITouchReceiveComponent'));
            assert(b.getComponent(tip,'MOD.Core.SpriteGUIRendererComponent').RaycastTarget);
            assert(b.hasComponent(tip+'/Content','MOD.Core.ScrollLayoutGroupComponent'));
            assert.equal(b.getComponent(tip+'/Content','MOD.Core.ScrollLayoutGroupComponent').VerticalScrollBarDirection,3);
            assert(b.hasComponent(tip+'/Content','MOD.Core.MaskComponent'));
            assert(b.getComponent(tip+'/Content','MOD.Core.SpriteGUIRendererComponent').RaycastTarget);
            assert.equal(b.getComponent(tip+'/Content/Text','MOD.Core.TextGUIRendererComponent').Overflow,0);
            assert.equal(b.getComponent(tip+'/Content/Text','MOD.Core.UITransformComponent').ActivePlatform,255);
            assert.equal(b.find(tip+'/Text'),null);
            console.log('scoped tooltip builder PASS (no files written)');
        '''
        result = subprocess.run(["node", "-e", js], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
