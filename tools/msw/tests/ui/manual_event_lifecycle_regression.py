"""Execute authored manual UI event lifetimes with identity-aware entity doubles.

These checks cover ownership and callbacks, not native rendering or Lua heap usage.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ManualEventLifecycleRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("ManualExplorationRequestPollSupportLogic", {
            "SupportEnsureNodeHandlers", "SupportClearNodeHandlers",
            "SupportDisconnectNodeHandlers", "SupportDisconnectEventHandlers", "SupportOnEndPlay",
        })
        self.h.load_class("ManualExplorationUILogic", {
            "EnsureTacticalMenu", "UnwireTacticalMenu", "CloseTacticalMenu", "OnEndPlay",
        })
        self.lua.execute('''
            ButtonClickEvent='click'
            ButtonPressedEvent='press'
            UITouchDownEvent='down'; UITouchDragEvent='drag'; UITouchUpEvent='up'
            isvalid=function(e) return type(e)=='table' and e.valid~=false end
            function noop() end
            function eventEntity()
                local e={valid=true,Enable=false,connections={},connectCount=0,disconnectCount=0,
                    ButtonComponent={},TextGUIRendererComponent={}}
                function e:ConnectEvent(event,callback)
                    self.connectCount=self.connectCount+1
                    local token={event=event,callback=callback}
                    self.connections[token]=true
                    return token
                end
                function e:DisconnectEvent(event,token)
                    assert(self.valid, 'attempted disconnect on destroyed entity')
                    if token==nil then return false end
                    assert(token.event==event, 'wrong event type')
                    if not self.connections[token] then return false end
                    self.disconnectCount=self.disconnectCount+1
                    self.connections[token]=nil
                    return true
                end
                function e:Destroy() self.valid=false; self.connections={} end
                return e
            end
            function count(e)
                local n=0 for _ in pairs(e.connections) do n=n+1 end return n
            end
            function click(e)
                local copy={} for token in pairs(e.connections) do table.insert(copy,token) end
                for _,token in ipairs(copy) do token.callback() end
            end
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _FeatureIntroCardLogic={WithdrawTrigger=noop}
            _PartyStatusHudUILogic={ResetSession=noop}
            _ManualExplorationEventPresentationSupportLogic={
                SupportStopAutoReplayTimer=noop,SupportSetAutoReplayControlsEnabled=noop}
            local S=_ManualExplorationRequestPollSupportLogic
            S.SupportResetTransientPresentation=noop
            nodes={N1=eventEntity(),N2=eventEntity(),N3=eventEntity()}
            handles={}
            moves={}
            temp={}
            context={GetHandlers=function() return handles end,
                GetTemp=function() return temp end,
                GetPresentationNodes=function() return {{nodeId='N1'},{nodeId='N2'},{nodeId='N3'}} end,
                GetNodeEntity=function(id) return nodes[id] end,
                MoveToNode=function(id) table.insert(moves,id) end,
                ClearInventoryGrid=noop,ClearPollTimer=noop,
                SpikeDragSurface=eventEntity(),ArrowDragSurface=eventEntity()}
            for _,name in ipairs({'Close','RuleCodex','Escape','Action1','Action2','Inventory',
                'InventoryClose','MiniGameAction','EventContinue','EncounterAttack',
                'EncounterCooperate','EncounterRetreat'}) do
                context[name..'Button']={Entity=eventEntity()}
            end
            setmetatable(context,{__index=function(_,key)
                if string.sub(key,1,3)=='Set' then return noop end
            end})
            S.GetContext=function(_,key) if key=='default' then return context end end

            tacticalButtons={TacticalSupplyBtn=eventEntity(),TacticalAmbushBtn=eventEntity(),TacticalTraceBtn=eventEntity()}
            local parent={GetChildByName=function(_,name) return tacticalButtons[name] end}
            local V=_ManualExplorationUILogic
            V.Action2Button={Entity={Parent=parent}}
            commands={}
            V.SendCommand=function(_,command,argument) table.insert(commands,{command,argument}) end
            V.UnwireSupplyWarningTip=noop; V.UnwireClosureTip=noop
            _ManualRewardSummaryHandoffLogic={Reset=noop}
            _ManualExplorationMapGraphPresenterLogic={Install=noop}
            _ManualExplorationViewRegistryLogic={ClearContext=function(_,key)
                assert(key=='default')
                for _,e in pairs(tacticalButtons) do assert(count(e)==0) end
                for _,e in pairs(nodes) do assert(count(e)==0) end
                clearedContext=true
            end}
        ''')

    def test_repeated_node_render_binds_one_callback_with_the_correct_node_id(self):
        self.lua.execute('''
            for _=1,100 do _ManualExplorationRequestPollSupportLogic:SupportEnsureNodeHandlers('default') end
            for id,e in pairs(nodes) do
                assert(count(e)==1 and e.connectCount==1)
                click(e); assert(moves[#moves]==id)
            end
            assert(#moves==3)
        ''')

    def test_screen_reset_removes_only_the_owned_node_connections(self):
        self.lua.execute('''
            local S=_ManualExplorationRequestPollSupportLogic
            local other=nodes.N1:ConnectEvent(ButtonClickEvent,noop)
            S:SupportEnsureNodeHandlers('default')
            S:SupportClearNodeHandlers('default')
            S:SupportClearNodeHandlers('default')
            S:SupportClearNodeHandlers('missing')
            assert(count(nodes.N1)==1 and nodes.N1.connections[other])
            assert(count(nodes.N2)==0 and count(nodes.N3)==0)
            assert(next(handles.nodes)==nil)
            click(nodes.N1); assert(#moves==0)
        ''')

    def test_shutdown_disconnects_string_keyed_node_bindings_without_prior_screen_reset(self):
        self.lua.execute('''
            local S=_ManualExplorationRequestPollSupportLogic
            S:SupportEnsureNodeHandlers('default')
            S:SupportOnEndPlay('default')
            for _,e in pairs(nodes) do assert(count(e)==0); click(e) end
            assert(#moves==0 and next(handles.nodes)==nil)
        ''')

    def test_node_teardown_tolerates_destroyed_entities_and_repeated_shutdown(self):
        self.lua.execute('''
            local S=_ManualExplorationRequestPollSupportLogic
            S:SupportEnsureNodeHandlers('default')
            nodes.N2:Destroy()
            S:SupportDisconnectEventHandlers(context,handles)
            S:SupportDisconnectEventHandlers(context,handles)
            assert(count(nodes.N1)==0 and count(nodes.N3)==0 and next(handles.nodes)==nil)
        ''')

    def test_repeated_menu_open_close_keeps_one_connection_per_button(self):
        self.lua.execute('''
            local V=_ManualExplorationUILogic
            for _=1,100 do
                V:EnsureTacticalMenu(); V.TacticalMenuOpen=true; V:CloseTacticalMenu()
            end
            for _,e in pairs(tacticalButtons) do assert(count(e)==1 and e.connectCount==1) end
            click(tacticalButtons.TacticalAmbushBtn); click(tacticalButtons.TacticalTraceBtn); click(tacticalButtons.TacticalSupplyBtn)
            assert(#commands==3 and commands[1][1]=='AMBUSH' and commands[2][1]=='REMOVE_TRACE' and commands[3][1]=='REST')
            assert(commands[1][2]=='' and commands[2][2]=='' and commands[3][2]=='')
        ''')

    def test_partial_menu_recreation_preserves_other_listeners_and_dispatches_once(self):
        self.lua.execute('''
            local V=_ManualExplorationUILogic
            local survivor=tacticalButtons.TacticalAmbushBtn
            local other=survivor:ConnectEvent(ButtonClickEvent,noop)
            V:EnsureTacticalMenu()
            tacticalButtons.TacticalTraceBtn:Destroy()
            tacticalButtons.TacticalTraceBtn=eventEntity()
            V:EnsureTacticalMenu()
            assert(count(survivor)==2 and survivor.connections[other])
            assert(survivor.disconnectCount==1)
            assert(count(tacticalButtons.TacticalTraceBtn)==1)
            click(survivor); click(tacticalButtons.TacticalTraceBtn)
            assert(#commands==2 and commands[1][1]=='AMBUSH' and commands[2][1]=='REMOVE_TRACE')
        ''')

    def test_missing_button_is_bound_when_it_appears_without_duplicating_the_survivor(self):
        self.lua.execute('''
            local V=_ManualExplorationUILogic
            tacticalButtons.TacticalTraceBtn=nil
            V:EnsureTacticalMenu()
            assert(#V.TacticalEntities==2 and #V.TacticalBindings==2)
            tacticalButtons.TacticalTraceBtn=eventEntity()
            V:EnsureTacticalMenu()
            assert(#V.TacticalBindings==3)
            for _,e in pairs(tacticalButtons) do assert(count(e)==1) end
        ''')

    def test_menu_teardown_is_repeatable_and_reentry_binds_fresh_connections(self):
        self.lua.execute('''
            local V=_ManualExplorationUILogic
            V:EnsureTacticalMenu()
            V:UnwireTacticalMenu(); V:UnwireTacticalMenu()
            assert(V.TacticalBindings==nil and V.TacticalEntities==nil)
            for _,e in pairs(tacticalButtons) do assert(count(e)==0); click(e) end
            assert(#commands==0)
            V:EnsureTacticalMenu()
            for _,e in pairs(tacticalButtons) do assert(count(e)==1); click(e) end
            assert(#commands==3)
        ''')

    def test_ui_shutdown_releases_both_binding_sets_before_clearing_context(self):
        self.lua.execute('''
            _ManualExplorationRequestPollSupportLogic:SupportEnsureNodeHandlers('default')
            local V=_ManualExplorationUILogic
            V:EnsureTacticalMenu(); V.TacticalMenuOpen=true
            V:OnEndPlay()
            assert(clearedContext and V.TacticalBindings==nil and V.TacticalEntities==nil)
            assert(not V.TacticalMenuOpen)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
