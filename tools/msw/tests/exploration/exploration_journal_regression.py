"""Execute authored journal behavior with native UI doubles, not Maker emulation.

Includes the in-project server fixture and regressions found in the 2026-09-11
review. The UI rotation double enforces the checked-in native Vector3 contract.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

ROOT = Path(__file__).resolve().parents[4]


def journal_harness():
    h = create_harness()
    h.lua.execute("""
        function Vector2(x,y) return {x=x,y=y,__type='Vector2'} end
        function Vector3(x,y,z) return {x=x,y=y,z=z,__type='Vector3'} end
        function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
        UITransformAxis={Vertical=1}
        _UtilLogic.ElapsedSeconds=1
        _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
        _ExplorationRuleCatalogLogic={GetTraceTierOrder=function()
            return {'NOT_FOUND','PRESENCE_ONLY','APPROXIMATE_AGE',
                'EXACT_AGE_AND_DIRECTION','DIRECTION_AGE_AND_INJURY'}
        end}
    """)
    for name, methods in (
        ("AsyncSnapshotLogic", {"CopyValue"}),
        ("FixedPointMathLogic", None),
        ("ExplorationPartyHpDomainLogic", None),
        ("ManualProgressionCargoSupportLogic", {"CreateRecoveredItems", "BuildRecoveredItemKey", "BuildRecoveredItemDeltaRows"}),
        ("ManualRewardSummaryDomainLogic", {"GetOrderedResourceIds", "CreateRecoveredResources", "CaptureParty"}),
        ("DungeonExplorationRulesLogic", {"GetTraceTierIndex"}),
        ("ExplorationJournalDomainLogic", None),
        ("ExplorationJournalPresenterLogic", None),
    ):
        h.load_class(name, methods)
    return h


class ExplorationJournalRegression(unittest.TestCase):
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
                    GetChildByName=function() return {Enable=false} end,
                    ConnectEvent=function(self,event,callback) return callback end}
            end}
            local trace={noticeId=1, freshness='RECENT'}
            local marker=presenter:Marker('1', trace, Vector2(10,20), 0)
            assert(marker.UITransformComponent.UIRotation.z==0)
            assert(presenter:Marker('1', trace, Vector2(20,30), -90)==marker)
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

    def test_command_kinds_preserve_valid_skip_and_rest_protocol(self):
        h = journal_harness()
        h.lua.execute("""
            _ExplorationRunQueryLogic={GetNodeForRun=function(self,run,nodeId) return run.nodes[nodeId] end}
            local run={nodes={N1={nodeType='REST'},N2={nodeType='FARMING'}}}
            local party={nodeId='N1'}
            local journal=_ExplorationJournalDomainLogic
            assert(journal:CommandKind('NODE_FUNCTION_CHOICE','SKIP',party,run)=='SKIP_NODE')
            assert(journal:CommandKind('NODE_FUNCTION_CHOICE','USE',party,run)=='REST')
            for _, command in ipairs({'REST','WATCH_REST','FULL_REST'}) do
                assert(journal:CommandKind(command,'',party,run)=='REST')
            end
            assert(journal:CommandKind('MOVE_PARTY','N2',party,run)=='ARRIVAL')
            assert(journal:CommandKind('EVENT_CHOICE','PASS',party,run)=='EVENT')
            assert(journal:CommandKind('MINIGAME_COMPLETE','',party,run)=='MINING')
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
