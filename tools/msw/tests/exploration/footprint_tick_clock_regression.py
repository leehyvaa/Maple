"""Authored tick lifetime, undirected projection, local cleanup and native UI ports."""
import sys
import unittest
import csv
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exploration_journal_regression import footprint_harness


class FootprintTickClockRegression(unittest.TestCase):
    def test_public_layout_metadata_does_not_change_footprints_or_block_rendering(self):
        h = footprint_harness()
        h.lua.execute("setupPresenter()")
        h.load_class('ManualExplorationMapViewPolicyLogic', {'GetNodePosition'})
        h.lua.execute('''
            local p=_ExplorationJournalPresenterLogic; local run,viewer=scenario()
            local expected=p:FootprintPositions(run,'N1','N2')
            assert(#expected>0)
            run.graph.nodeLayout.schemaVersion=1
            local actual=p:FootprintPositions(run,'N1','N2')
            assert(#actual==#expected,'metadata must not create a phantom obstacle')
            for i,position in ipairs(actual) do
                assert(position.x==expected[i].x and position.y==expected[i].y)
            end
            p:RenderFootprints(run,viewer,{{nodeId='N1',fromNodeId='N1',
                toNodeId='N2',tier='PRESENCE_ONLY',freshness='RECENT'}})
            assert(p.Markers['EDGE_N1:N2_1'].entity.Enable)
            run.graph.nodeLayout.N3={x=120,y=0}
            assert(#p:FootprintPositionsAtScale(run,'N1','N2',1)==0,
                'real crossing nodes must still block footprints with metadata present')
        ''')

    def test_authored_position_ignores_scalar_metadata_and_missing_nodes(self):
        h = footprint_harness()
        h.load_class('ManualExplorationMapViewPolicyLogic', {'GetAuthoredNodePosition'})
        h.lua.execute('''
            local p=_ManualExplorationMapViewPolicyLogic
            local manual={graph={nodeLayout={schemaVersion=1,N1={x=123,y=-45}}}}
            local actual=p:GetAuthoredNodePosition(manual,'N1')
            assert(actual.x==123 and actual.y==-45)
            for _,key in ipairs({'schemaVersion','missing'}) do
                local position=p:GetAuthoredNodePosition(manual,key)
                assert(position.x==0 and position.y==0)
            end
            assert(p:GetAuthoredNodePosition(nil,'N1').x==0)
        ''')

    def test_short_passage_stays_visible_beside_edge_and_clear_of_nodes(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario()
            run.graph.nodeLayout={schemaVersion=1,N1={x=0,y=0},N2={x=160,y=0}}
            local trace={nodeId='N1',fromNodeId='N1',toNodeId='N2',tier='PRESENCE_ONLY'}
            p:RenderFootprints(run,viewer,{trace})
            local mark=p.Markers['EDGE_N1:N2_1']
            assert(mark and mark.entity.Enable and mark.entity.SpriteGUIRendererComponent.Enable,
                'short disclosed passage must have a visible footprint on its edge')
            local pos=mark.entity.UITransformComponent.anchoredPosition
            assert(pos.x>0 and pos.x<160 and math.abs(pos.y)<0.001,
                'whole footprint must clear both node boxes, overlap the connecting line')
            assert(mark.traces[1]==trace,'tooltip must retain the original disclosed trace')
            assert(mark.backdrop.Enable and mark.backdrop.UITransformComponent.RectSize.x==24)
            assert(mark.backdrop.SpriteGUIRendererComponent.Color.a==0.24)
            assert(mark.backdrop.UITransformComponent.anchoredPosition.x==pos.x)
            assert(mark.backdrop.UITransformComponent.anchoredPosition.y==pos.y)
            assert(not mark.backdrop.SpriteGUIRendererComponent.RaycastTarget)
            p:RenderFootprints(run,viewer,{})
            assert(not mark.entity.Enable and not mark.backdrop.Enable)
            p:OnEndPlay()
            assert(mark.entity.destroyed and mark.backdrop.destroyed)
        ''')

    def test_reverse_passages_share_the_same_side_and_clear_the_line(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter();local run=scenario()
            for _,target in ipairs({{240,0},{0,240},{240,120},{-240,120}}) do
                run.graph.nodeLayout={N1={x=0,y=0},N2={x=target[1],y=target[2]}}
                local forward=p:FootprintPositions(run,'N1','N2')
                local reverse=p:FootprintPositions(run,'N2','N1')
                assert(#forward>0 and #forward==#reverse)
                local length=math.sqrt(target[1]^2+target[2]^2)
                for i,pos in ipairs(forward) do
                    local distance=math.abs(pos.x*target[2]-pos.y*target[1])/length
                    assert(distance<0.001,'footprint must lie on the edge centerline')
                    local other=reverse[#reverse-i+1]
                    assert(math.abs(pos.x-other.x)<0.001 and math.abs(pos.y-other.y)<0.001,
                        'reverse direction changes the side of the same passage')
                end
            end
        ''')

    def test_public_crossing_node_and_native_size_change_invalidate_footprint_cache(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter();local run,viewer=scenario()
            local traces={{nodeId='N1',fromNodeId='N1',toNodeId='N2',tier='PRESENCE_ONLY'}}
            local before=p:BuildFootprintSignature(run,viewer,traces)
            run.graph.nodeLayout.N9={x=120,y=32}
            local after=p:BuildFootprintSignature(run,viewer,traces)
            assert(after~=before,'new crossing obstacle must reposition existing footprints')
            _ManualExplorationMapPresenterLogic.NodeTemplate.UITransformComponent.UIScale=Vector3(2,2,1)
            assert(p:BuildFootprintSignature(run,viewer,traces)~=after,
                'actual node dimensions must invalidate the geometry cache')
        ''')

    def test_rotated_footprints_and_discovery_glow_clear_all_node_rectangles(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario()
            for _,target in ipairs({{240,0},{0,240},{240,120},{-240,120},{-240,-120},{240,-120}}) do
                run.graph.nodeLayout={N1={x=0,y=0},N2={x=target[1],y=target[2]}}
                run.graph.edgeOrder={{fromNodeId='N1',toNodeId='N2'}}
                p:RenderFootprints(run,viewer,{{nodeId='N1',noticeId=target[1]..':'..target[2],
                    fromNodeId='N1',toNodeId='N2',tier='PRESENCE_ONLY',freshness='RECENT'}})
                local count=0
                for key,entry in pairs(p.Markers) do
                    if entry.entity.Enable and string.find(key,'EDGE_',1,true)==1 then
                        count=count+1
                        local tr=entry.entity.UITransformComponent
                        local angle=math.rad(tr.UIRotation.z)
                        local d=Vector2(-math.sin(angle),math.cos(angle));local n=Vector2(-d.y,d.x)
                        local back=entry.backdrop.UITransformComponent.RectSize
                        for _,node in pairs(run.graph.nodeLayout) do
                            local delta=tr.anchoredPosition-Vector2(node.x,node.y)
                            local separated=false
                            for _,axis in ipairs({Vector2(1,0),Vector2(0,1),d,n}) do
                                local distance=math.abs(delta.x*axis.x+delta.y*axis.y)
                                local radius=48*math.abs(axis.x)+46*math.abs(axis.y)
                                    +back.y/2*math.abs(d.x*axis.x+d.y*axis.y)
                                    +back.x/2*math.abs(n.x*axis.x+n.y*axis.y)
                                if distance>=radius then separated=true end
                            end
                            assert(separated,'rotated backing intersects node art')
                        end
                        local glow=entry.entity.children.Glow
                        if glow.Enable then assert(glow.UITransformComponent.RectSize.x==33
                            and glow.UITransformComponent.RectSize.y==33) end
                    end
                end
                assert(count>0 and count<=32)
                assert(not p.Markers.NODE_N1.entity.SpriteGUIRendererComponent.Enable)
                assert(not p.Markers.NODE_N1.entity.children.Glow.Enable)
            end
        ''')

    def test_short_edges_and_intermediate_nodes_use_clear_side_lanes(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter(); local run,viewer=scenario()
            run.graph.nodeLayout={N1={x=0,y=0},N2={x=160,y=0}}
            local trace={nodeId='N1',fromNodeId='N1',toNodeId='N2',tier='PRESENCE_ONLY'}
            p:RenderFootprints(run,viewer,{trace})
            assert(p.Markers['EDGE_N1:N2_1'].entity.Enable)
            run.graph.nodeLayout.N2.x=240;run.graph.nodeLayout.N3={x=120,y=0}
            local crossing=p:FootprintPositionsAtScale(run,'N1','N2',1)
            assert(#crossing==0,'fully blocked near lanes must not push footprints far from their route')
            run.graph.nodeLayout.N3.y=55
            crossing=p:FootprintPositions(run,'N1','N2')
            assert(#crossing==0,'do not shrink full-size stamps around an obstructing third node')
            for _,pos in ipairs(crossing) do assert(pos.y==0) end
            run.graph.nodeLayout.N3=nil
            _ManualExplorationMapPresenterLogic.NodeTemplate.UITransformComponent.UIScale=Vector3(2,2,1)
            local compact=p:FootprintLayout(run,'N1','N2');local positions=compact.positions
            assert(compact.scale==1,'nearby and resized nodes cannot shrink footprint art')
            assert(#positions>0,'scaled nodes must still have a clear side lane')
            for _,pos in ipairs(positions) do
                for _,node in pairs(run.graph.nodeLayout) do
                    assert(math.abs(pos.x-node.x)>=94+16*compact.scale or math.abs(pos.y-node.y)>=90+12*compact.scale)
                end
            end
            run.graph.edgeOrder={};p:RenderFootprints(run,viewer,{trace})
            assert(not p.Markers.NODE_N1.entity.SpriteGUIRendererComponent.Enable)
        ''')

    def test_skill_description_uses_client_safe_tick_scale_matching_server(self):
        root=Path(__file__).resolve().parents[4]
        def rows(name):
            with (root/'RootDesk/MyDesk/Data/Catalogs'/name).open(encoding='utf-8-sig',newline='') as f:
                return list(csv.DictReader(f))
        public=next(r for r in rows('ExpeditionPresentationRuleData.csv') if r['ruleId']=='TRACE_LEGACY_UNIT_TICKS')
        server=next(r for r in rows('ExplorationNumericRuleData.csv') if r['ruleId']=='TRACE_LEGACY_TURN_TICKS')
        self.assertEqual(float(public['value']),float(server['value']))
        h=footprint_harness()
        h.load_class('SkillDescriptionPresenterLogic',{'FormatAmount'})
        h.lua.globals().publicTickScale=float(public['value'])
        h.lua.execute('''
            _ExpeditionPresentationRuleCatalogLogic={GetNumber=function(self,key)
                assert(key=='TRACE_LEGACY_UNIT_TICKS');return publicTickScale end}
            _PresentationCopyCatalogLogic={Text=function(self,key)
                assert(key=='skill.desc.unit.ticks');return '틱' end}
            assert(_SkillDescriptionPresenterLogic:FormatAmount('TRACE_DURATION_FLAT',{value=-1},1)=='-10틱')
            assert(_SkillDescriptionPresenterLogic:FormatAmount('TRACE_DURATION_FLAT',{value=-2},1)=='-20틱')
        ''')

    def test_thirty_tick_base_and_scaled_catalog_modifiers(self):
        h = footprint_harness()
        h.lua.globals()._DungeonExplorationRulesLogic.GetTraceDurationForTheme = None
        h.load_class('DungeonExplorationRulesLogic', {'GetTraceDurationForTheme'})
        h.lua.execute('''
            local p=_DungeonExplorationRulesLogic
            p.GetPartyHighestStat=function(self,rows,key) return rows[1].sense end
            p.GetPartyExplorationModifier=function(self,rows) return rows[1].duration or 0 end
            p.GetThemeRules=function(self,theme) return {traceBonusTurns=theme=='FOREST' and 1 or 0} end
            _ExplorationRuleCatalogLogic.ResolveStatBand=function(self,band,sense)
                assert(band=='TRACE_CONCEALMENT'); return sense>=25 and 2 or (sense>=15 and 1 or 0) end
            _ExplorationRuleCatalogLogic.GetAction=function(self,action)
                return {traceBonusTurns=(action=='COMBAT' or action=='EMERGENCY_ESCAPE') and 2
                    or (action=='FARM' and 1 or 0)} end
            assert(p:GetTraceDurationForTheme({{sense=10}},'MOVE',false,'DEFAULT')==30)
            assert(p:GetTraceDurationForTheme({{sense=10}},'COMBAT',false,'DEFAULT')==50)
            assert(p:GetTraceDurationForTheme({{sense=10}},'FARM',false,'DEFAULT')==40)
            assert(p:GetTraceDurationForTheme({{sense=10}},'MOVE',true,'FOREST')==50)
            assert(p:GetTraceDurationForTheme({{sense=15}},'MOVE',false,'DEFAULT')==20)
            assert(p:GetTraceDurationForTheme({{sense=25,duration=-2}},'MOVE',false,'FOREST')==30)
        ''')

    def test_tick_only_age_twenty_boundary_and_history_roundtrip(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer=scenario()
            local trace={partyId='P02',createdTick=80,expiresTick=110,fromNodeId='N1',toNodeId='N2'}
            run.traces={N1={trace}}
            scan(run,viewer,'N1')
            local history=_HttpService:JSONEncode(viewer.explorationJournal)
            run.turn=999
            assert(projected(run,viewer)[1].ageTicks==0)
            run.elapsedTicks=100
            assert(projected(run,viewer)[1].freshness=='RECENT')
            run.elapsedTicks=101
            assert(projected(run,viewer)[1].ageTicks==21 and projected(run,viewer)[1].freshness=='OLD')
            local decoded=_HttpService:JSONDecode(_HttpService:JSONEncode(run))
            assert(projected(decoded,decoded.parties.P01)[1].ageTicks==21)
            run.elapsedTicks=110
            _ManualExplorationEnvironmentDomainLogic:SupportExpireEnvironmentTraces(run)
            assert(#projected(run,viewer)==0 and viewer.lastTraceIntel==nil)
            assert(_HttpService:JSONEncode(viewer.explorationJournal)==history)
        ''')

    def test_presence_discloses_actual_direction_without_age_or_direction_copy(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer=scenario(); viewer.sense=10
            local source={partyId='P02',createdTick=80,expiresTick=110,fromNodeId='N2',toNodeId='N1',hiderSense=10}
            run.traces={N1={source}}; scan(run,viewer,'N1')
            local traces=projected(run,viewer)
            assert(#traces==1 and traces[1].fromNodeId=='N2' and traces[1].toNodeId=='N1')
            assert(traces[1].segmentFromNodeId=='N1' and traces[1].segmentToNodeId=='N2')
            assert(traces[1].directionKnown==true and traces[1].ageTicks==nil)
            local p=setupPresenter(); p:RenderFootprints(run,viewer,traces)
            local first=p.Markers['EDGE_N2:N1_1'].entity
            local second=p.Markers['EDGE_N2:N1_2'].entity
            assert(first.UITransformComponent.UIRotation.z==90)
            assert(math.abs(first.UITransformComponent.anchoredPosition.y)==0)
            assert(first.UITransformComponent.RectSize.x==33)
            assert(math.abs(second.UITransformComponent.anchoredPosition.x-first.UITransformComponent.anchoredPosition.x)==30)
            assert(p.Markers['EDGE_N2:N1_4'].entity.Enable,'240 UI unit passage must show four steps')
            assert(not p.Markers.NODE_N1.entity.SpriteGUIRendererComponent.Enable)
            local text=p:TraceText(traces[1])
            assert(not string.find(text,'trace.direction_unknown',1,true) and not string.find(text,' → ',1,true))
            run.graph.edgeOrder={};p:RenderFootprints(run,viewer,traces)
            assert(not first.Enable and not p.Markers.NODE_N1.entity.SpriteGUIRendererComponent.Enable)
        ''')

    def test_cleanup_erases_incident_passages_at_both_ends_but_keeps_remote_and_rival(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer=scenario()
            local function t(owner,a,b) return {partyId=owner,createdTick=80,expiresTick=110,
                fromNodeId=a,toNodeId=b,action='MOVE'} end
            run.traces={N1={t('P01','N1','N2'),t('P02','N1','N2')},
                N2={t('P01','N1','N2'),t('P01','N2','N3')},N3={t('P01','N2','N3')}}
            _ManualExplorationPartyDomainLogic:EraseOwnTraces(run,viewer)
            assert(#run.traces.N1==1 and run.traces.N1[1].partyId=='P02')
            assert(#run.traces.N2==1 and run.traces.N2[1].toNodeId=='N3')
            assert(#run.traces.N3==1)
            local own=_ExplorationJournalDomainLogic:ProjectOwnFootprints(run,viewer)
            assert(#own==1 and own[1].fromNodeId=='N2' and own[1].toNodeId=='N3')
        ''')

    def test_cleanup_uses_endpoints_preserves_old_remote_and_metadata_then_natural_expiry(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer,observer=scenario()
            observer.sense=25
            run.playerPartyId=observer.partyId
            local function t(owner,a,b,created,expires)
                return {partyId=owner,createdTick=created,expiresTick=expires,
                    fromNodeId=a,toNodeId=b,action='MOVE',hiderSense=10}
            end
            local nearby=t('P01','N1','N2',70,110)
            local remote=t('P01','N2','N3',50,110)
            local misplaced=t('P01','N3','N9',50,110)
            local rival=t('P02','N1','N2',70,110)
            local expiring=t('P01','N2','N3',50,81)
            local distant={remote,expiring,schemaVersion=1,extra={keep='yes'}}
            local extension={schemaVersion=9,keep='future'}
            run.traces={schemaVersion=1,N1={nearby,misplaced,rival},N2={nearby},N3=distant,extra=extension}
            scan(run,observer,'N1')
            local history=_HttpService:JSONEncode(observer.explorationJournal)
            _ManualExplorationPartyDomainLogic:EraseOwnTraces(run,viewer)
            assert(#run.traces.N1==2 and run.traces.N1[1]==misplaced and run.traces.N1[2]==rival)
            assert(run.traces.N2==nil,'erased empty buckets cannot become unencodable empty tables')
            assert(run.traces.N3==distant and #distant==2 and distant.extra.keep=='yes')
            assert(run.traces.extra==extension and extension.keep=='future')
            assert(remote.expiresTick==110 and expiring.expiresTick==81 and run.elapsedTicks==80)
            local discovered=_ExplorationJournalDomainLogic:ProjectFootprints(run,observer)
            assert(#discovered==1 and discovered[1].segmentFromNodeId=='N3'
                and discovered[1].segmentToNodeId=='N9','remote endpoint record was erased by its storage bucket')
            assert(_HttpService:JSONEncode(observer.explorationJournal)==history)
            _ManualExplorationPartyDomainLogic:EraseOwnTraces(run,viewer)
            assert(#distant==2,'repeat cleanup cannot touch distant sources')
            run.elapsedTicks=81
            _ManualExplorationEnvironmentDomainLogic:SupportExpireEnvironmentTraces(run)
            assert(#distant==1 and distant[1]==remote,'natural expiry must remain independent of local cleanup')
        ''')

    def test_short_passage_has_one_fixed_size_stamp_and_reused_art_never_shrinks(self):
        h = footprint_harness()
        h.lua.execute('''
            local p=setupPresenter();local run,viewer=scenario()
            local trace={nodeId='N1',fromNodeId='N1',toNodeId='N2',tier='PRESENCE_ONLY'}
            run.graph.nodeLayout={N1={x=0,y=0},N2={x=145,y=0}}
            local compact=p:FootprintLayout(run,'N1','N2')
            assert(compact.scale==1 and #compact.positions==1)
            p:RenderFootprints(run,viewer,{trace})
            local marker=p.Markers['EDGE_N1:N2_1']
            assert(marker.entity.UITransformComponent.RectSize.x==33 and marker.entity.UITransformComponent.RectSize.y==33)
            assert(marker.backdrop.UITransformComponent.RectSize.x==24 and marker.backdrop.UITransformComponent.RectSize.y==32)
            run.graph.nodeLayout.N2.x=240;p:RenderFootprints(run,viewer,{trace})
            assert(p.Markers['EDGE_N1:N2_1']==marker and p.Markers['EDGE_N1:N2_2'].entity.Enable)
            run.graph.nodeLayout.N2.x=145;p:RenderFootprints(run,viewer,{trace})
            assert(marker.entity.Enable and marker.entity.UITransformComponent.RectSize.x==33)
            assert(not p.Markers['EDGE_N1:N2_2'].entity.Enable)
            assert(marker.backdrop.UITransformComponent.RectSize.x==24)
        ''')

    def test_legacy_clock_conversion_preserves_source_key_original_and_history(self):
        h = footprint_harness()
        h.lua.execute('''
            local run,viewer=scenario()
            local trace={partyId='P02',createdTurn=7,expiresTurn=10,fromNodeId='N1',toNodeId='N2'}
            local key=_ExplorationJournalDomainLogic:GetTraceKey(trace,'N1')
            _ExplorationJournalDomainLogic:EnsureTraceClock(run,trace)
            assert(trace.createdTick==70 and trace.expiresTick==100 and trace.legacyTickEstimate)
            assert(trace.createdTurn==7 and trace.expiresTurn==10)
            assert(_ExplorationJournalDomainLogic:GetTraceKey(trace,'N1')==key)
            run.elapsedTicks=90;run.turn=999
            _ExplorationJournalDomainLogic:EnsureTraceClock(run,trace)
            assert(trace.createdTick==70 and trace.expiresTick==100,'migration must not extend expiry')
        ''')

    def test_dungeon_tick_expires_traces_without_actions_and_boundary_failure_restores_them(self):
        h = footprint_harness()
        queries = h.load_class('ExplorationRunQueryLogic', {'GetPlayerPreparationStopReason'})
        h.lua.globals()._ExplorationRunQueryLogic.GetPlayerPreparationStopReason = queries.GetPlayerPreparationStopReason
        h.load_class('ManualExplorationRunDomainLogic', {'AdvanceDungeonTick'})
        h.load_class('SharedBossClockSupportLogic', {'ApplyDungeonBoundary'})
        h.lua.execute('''
            _ManualExplorationEnvironmentDomainLogic.UpdateDungeonGlobalClocks=function() return {ok=true} end
            _ManualExplorationEnvironmentDomainLogic.UpdateEarthquake=function() end
            _HiddenBossAltarDomainLogic={AdvanceSummon=function() return {ok=true} end}
            _DimensionalInvasionDomainLogic={Advance=function() return {ok=true} end}
            _ManualExplorationPartyDomainLogic.IsGaugeFrozen=function() return false end
            _ExplorationResourceDeltaDomainLogic.ExpireMobility=function() end
            _ExplorationResourceDeltaDomainLogic.ExpireEventEffects=function() end
            local run,viewer=scenario()
            local trace={partyId='P02',createdTick=80,expiresTick=110,fromNodeId='N1',toNodeId='N2'}
            run.traces={N1={trace}};scan(run,viewer,'N1')
            local history=_HttpService:JSONEncode(viewer.explorationJournal)
            run.elapsedTicks=109; run.clock={drive=true}
            _SharedBossClockSupportLogic.ResolveExternalRoutes=function() return {ok=false,code='TEST_ROLLBACK'} end
            local result=_SharedBossClockSupportLogic:ApplyDungeonBoundary(run)
            assert(not result.ok and run.elapsedTicks==109 and run.traces.N1[1]==trace)
            assert(viewer.lastTraceIntel~=nil and viewer.rivalIntelByPartyId.P02.trace~=nil)
            run.clock.inAuthorityAdvance=true
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(run).ok)
            assert(run.elapsedTicks==110 and run.turn==8 and run.traces.N1==nil)
            assert(viewer.lastTraceIntel==nil and viewer.rivalIntelByPartyId.P02.trace==nil)
            assert(_HttpService:JSONEncode(viewer.explorationJournal)==history)
        ''')


    def test_actual_catalog_routes_fit_one_full_size_stamp_and_live_passages_coexist(self):
        h=footprint_harness()
        h.lua.execute("""
            local p=setupPresenter()
            local node=_ManualExplorationMapPresenterLogic.NodeTemplate
            local art=uiEntity('Current')
            art.UITransformComponent.RectSize=Vector2(88,70)
            node.children.Current=art
            node.Id='test-node'
            local ready=uiEntity('Ready');ready.UITransformComponent.RectSize=Vector2(104,104)
            node.children.Ready=ready
            _DungeonUISkinLogic={NodeSkinKeys={['test-node']='FOREST'}}
        """)
        root=Path(__file__).resolve().parents[4]
        catalog=root/'RootDesk/MyDesk/Data/Catalogs'
        with (catalog/'DungeonNodeData.csv').open(encoding='utf-8-sig',newline='') as f:
            nodes=list(csv.DictReader(f))
        with (catalog/'DungeonEdgeData.csv').open(encoding='utf-8-sig',newline='') as f:
            edges=list(csv.DictReader(f))
        layout=h.lua.table_from({n['nodeId']:h.lua.table_from({'x':float(n['x']),'y':float(n['y'])}) for n in nodes})
        edge_order=h.lua.table_from([h.lua.table_from(e) for e in edges])
        h.lua.globals().catalogGraph=h.lua.table_from({'nodeLayout':layout,'edgeOrder':edge_order})
        h.lua.execute("""
            local p=_ExplorationJournalPresenterLogic
            local run,viewer=scenario();run.graph=catalogGraph
            for _,edge in ipairs(catalogGraph.edgeOrder) do
                local placement=p:FootprintLayout(run,edge.fromNodeId,edge.toNodeId)
                assert(#placement.positions>=1,edge.edgeId..' needs one full-size stamp')
                assert(placement.scale==1)
            end
            local passages={{'N01','N17'},{'N17','N22'},{'N22','N23'}}
            run.traces={schemaVersion=1}
            for i,edge in ipairs(passages) do
                run.traces[edge[1]]=run.traces[edge[1]] or {}
                table.insert(run.traces[edge[1]],{partyId=i==3 and 'P02' or 'P01',
                    action='MOVE',createdTick=80+i,expiresTick=110+i,
                    fromNodeId=edge[1],toNodeId=edge[2],hiderSense=10})
                if i==3 then scan(run,viewer,edge[1]) end
                local traces=projected(run,viewer)
                for _,own in ipairs(_ExplorationJournalDomainLogic:ProjectOwnFootprints(run,viewer)) do
                    table.insert(traces,own)
                end
                p:RenderFootprints(run,viewer,traces)
                for j=1,i do
                    local e=passages[j]
                    local key='EDGE_'..e[1]..':'..e[2]..'_'
                    assert(p.Markers[key..'1'].entity.Enable,
                        'new passage must not suppress earlier live own/rival trails')
                end
            end
            run.elapsedTicks=111
            _ManualExplorationEnvironmentDomainLogic:SupportExpireEnvironmentTraces(run)
            local traces=projected(run,viewer)
            for _,own in ipairs(_ExplorationJournalDomainLogic:ProjectOwnFootprints(run,viewer)) do table.insert(traces,own) end
            p:RenderFootprints(run,viewer,traces)
            assert(not p.Markers['EDGE_N01:N17_1'].entity.Enable)
            assert(p.Markers['EDGE_N17:N22_1'].entity.Enable)
            assert(p.Markers['EDGE_N22:N23_1'].entity.Enable)
        """)


if __name__ == '__main__':
    unittest.main()
