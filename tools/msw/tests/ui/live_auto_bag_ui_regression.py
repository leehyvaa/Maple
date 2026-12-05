"""Regression coverage for live-auto cargo publication into the shared exploration bag UI.

The server response, client live-result handler, manual render pass and bag projection/update
are authored mLua methods. Unrelated map/layout/native services are explicit ports so this
suite stays focused on the immediate-reward boundary rather than rebuilding the full UI tree.
Grid callbacks execute the real cell renderer; a declaration-backed view guard rejects unknown
mLua fields. Growth-item icons/names use the real catalog with a CSV-backed dataset port.
The native sibling-order port starts from the authored bag template via UIBuilder. It checks
occluding background/content order, not rasterization or native resource loading.
"""

import csv
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness  # noqa: E402


class LiveAutoBagUIRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        # Danger skulls (2026-10-24) are covered by exploration_danger_sense_regression.py.
        cls.h.lua.execute("_ExplorationDangerSensePolicyLogic = {BuildAdjacentDangerReads = function() return {tier = 'NONE', reads = {}} end, BuildSenseReadout = function() return nil end}")
        cls.lua = cls.h.lua
        # Load the production context constructor before any narrower composition selection.
        context_source = (ROOT / "RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua").read_text(encoding="utf-8-sig")
        context_methods = set(re.findall(r"method void (Populate\w+)\(", context_source))
        cls.h.load_class("ManualExplorationUILogic", {"Render", "GetPlayerParty", "RefreshInventory", "BuildFacadeContext"} | context_methods)
        cls.h.load_class("MasterDataValueLogic", {"CopyJsonSafe"})
        cls.h.load_class("ManualProgressionCargoSupportLogic", {"BuildOrderedBagRows", "BuildRecoveredItemKey",
            "EnsureRecoveredItems", "CreateRecoveredItems", "GetOrderedResourceIds", "GetEmergencyBagLimit"})
        cls.h.load_class("PlayerInventorySupportLogic", {"CanonicalEngravingScrollId", "IsRetiredUnusedMaterial"})
        cls.h.load_class("InventoryOperationCatalogLogic", {"CanonicalEngravingScrollId", "CanonicalTimeAcceleratorId", "IsRetiredUnusedMaterial", "IsDungeonOnlyItem"})
        cls.h.load_class("PaidRandomConsumablePolicyLogic", {"IsFree", "StorageId", "FreeId"})
        cls.h.load_class("ExplorationCheckpointCodecLogic", {"PendingBattle"})
        cls.h.load_class("ExplorationResultCodecLogic")
        cls.h.load_class("ManualExplorationBagUILogic")
        # Closed node loot / member equipment windows follow every bag refresh and return at once.
        cls.h.load_class("NodeLootUILogic", {"Refresh"})
        cls.h.load_class("DungeonEquipmentUILogic", {"Refresh"})
        cls.h.load_class("ManualExplorationInventoryPresentationLogic")
        cls.h.load_class("ManualExplorationApplicationLogic", {"Result", "Failure"})
        cls.server = cls.h.load_class(
            "LiveAutoExplorationApplicationLogic", {"BuildRun", "PendingBattle", "Response", "ProjectNodePresentation"}
        )
        cls.run_state = cls.h.load_class(
            "PlayerRunStateComponent", {"BuildClientRun", "ProjectClientManual"}
        )
        cls.client_projection = cls.h.load_class(
            "PlayerRunStateClientProjectionSupportLogic",
            {
                "ProjectClientCargo",
                "ProjectClientPlayerParty",
                "CopyClientSafe",
                "ProjectClientPendingActivity",
                "ProjectClientEncounter",
                "ProjectClientDiscoveredNodeTypes",
                "ProjectClientTraceIntel",
                "ProjectClientManual",
                "BuildClientPartyProjection",
                "BuildClientVisitedNodeSet",
            },
        )
        cls.projection_policy = cls.h.load_class(
            "ManualExplorationProjectionPolicyLogic",
            {
                "SupportClearInventoryGrid",
                "SupportApplyInventoryCell",
                "SupportWireInventoryGrid",
                "SupportRefreshInventory",
                "SupportSelectInventoryResource",
            },
        )
        cls.presenter = cls.h.load_class(
            "ManualExplorationMapGraphPresenterLogic", {"GetContext", "SupportRender"}
        )
        context_source = (ROOT / "RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua").read_text(encoding="utf-8-sig")
        context_methods = set(re.findall(r"method void (Populate\w+)\(", context_source))
        cls.view = cls.h.load_class("ManualExplorationUILogic", {"Render", "GetPlayerParty", "RefreshInventory", "BuildFacadeContext"} | context_methods)
        cls.live_ui = cls.h.load_class("LiveAutoExplorationUILogic")
        cls.h.load_class("LiveAutoRequestRecoveryLogic")
        cls.h.load_class("LiveAutoExplorationHandoffLogic")
        cls.h.load_class("GrowthItemCatalogLogic", {
            "ReadRow", "IsRowValid", "EnsureLoaded", "GetSnapshot", "Resolve",
            "ItemIconRuid", "ItemName", "ItemDescription", "IsPlainRuid", "LevelGrade", "ResolveItemGrade",
        })
        source = (ROOT / "RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua").read_text(encoding="utf-8-sig")
        # One preceding declaration has two-tab indentation but a one-tab end. Bind this
        # actual method independently so the harness cannot swallow it into that unrelated body.
        body=re.search(r"\tmethod table GetPlayerParty\(\)\n(.*?)\n\tend",source,re.S).group(1)
        cls.view.GetPlayerParty=cls.lua.eval("function(self)\n"+body+"\nend")
        declared = set(re.findall(r"^\s*(?:property|method)\s+\w+\s+(\w+)", source, re.M))
        cls.lua.globals().declaredViewFields = cls.lua.table_from({key: True for key in declared | {"_T"}})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv").open(encoding="utf-8-sig", newline="") as data:
            cls.lua.globals().growthCatalogRows = cls.lua.table_from(list(csv.DictReader(data)), recursive=True)
        # Read structured UI only through UIBuilder; unlike the old flat cell double this retains
        # the actual opaque Inset and its authored order relative to Icon and Quantity.
        template = subprocess.run(
            ["node"], cwd=ROOT, text=True, capture_output=True, check=True, input=r'''
            const fs=require('node:fs'),path=require('node:path');
            let skillRoot=path.resolve('.agents/skills');
            if(!fs.existsSync(skillRoot)) {
                const common=require('node:child_process').execFileSync('git',['rev-parse','--git-common-dir'],{encoding:'utf8'}).trim();
                skillRoot=path.resolve(common,'../.agents/skills');
            }
            const {UIBuilder}=require(path.join(skillRoot,'msw-ui-system/scripts/msw_ui_builder.cjs'));
            const b=UIBuilder.read('ui/ManualExplorationUI.ui');
            const base='ScreenRoot/Window/InventoryRoot/ItemTemplate';
            const names=['Inset','Icon','Label','ExplorationGradeStrip','Quantity'];
            const layers=names.map(name=>({name,order:b.find(base+'/'+name).jsonString.displayOrder}));
            const inset=b.getComponent(base+'/Inset','MOD.Core.SpriteGUIRendererComponent');
            if(inset.Color.a!==1) throw new Error('regression requires the authored opaque background');
            console.log(JSON.stringify(layers.sort((a,b)=>a.order-b.order).map(x=>x.name)));
            ''',
        )
        cls.lua.globals().authoredBagLayerOrder = cls.lua.table_from(json.loads(template.stdout.strip().splitlines()[-1]))

    def setUp(self):
        self.lua.execute(
            r'''
            _UtilLogic.ElapsedSeconds = 10
            _ManualProgressionCargoSupportLogic.EmergencyBagLimit=4
            ButtonClickEvent = 'click'
            UITouchDownEvent, UITouchDragEvent = 'touch_down', 'touch_drag'
            UITouchUpEvent, UITouchEndDragEvent = 'touch_up', 'touch_end_drag'
            Color = setmetatable({FromHexCode=function(hex)return {hex=hex,r=1,g=.8,b=.3,a=1}end},{__call=function(_,r,g,b,a)return {r=r,g=g,b=b,a=a}end})
            function Vector2(x,y)return {x=x,y=y}end
            function DataRef(ruid) return {DataId=ruid, __type='DataRef'} end
            _ItemGradePresentationLogic = {
                ApplyItemStripe=function(_,icon,id,kind) icon.gradeId=id;icon.gradeKind=kind end,
                ResolveGrade=function() return 'COMMON' end,
                FrameColorHex=function() return '#FFFFFF' end
            }
            -- Composition overlays are separate presentation ports, covered by skill-stone/frame suites.
            _SkillStoneIconPresentationLogic={Clear=function()end,Apply=function()end}
            _DungeonUISkinLogic={ApplySlot=function()end}
            _GrowthItemCatalogLogic.GetSkillStoneVisual=function()return nil end
            -- Native dataset port; the catalog loader/lookup use the authored CSV and method bodies.
            growthCatalogReads = 0
            _DataService = {GetTable=function(self,name)
                assert(name=='GrowthItemCatalogData')
                growthCatalogReads=growthCatalogReads+1
                return {GetRowCount=function() return #growthCatalogRows end,
                    GetCell=function(self,index,key) return growthCatalogRows[index][key] end}
            end}
            local growth=_GrowthItemCatalogLogic
            growth.IsReady=false; growth.Entries=nil; growth.Prefixes=nil; growth.Fallback=nil
            growth.IsServer=function() return false end
            _ManualExplorationPresentationCatalogLogic = {GetRecoveredResourcePresentation=function(self,id)
                if id=='dimension_crystal' or id=='low_mana_stone' then
                    return {assetKey=id,label=id,description='description:'..id}
                end
            end}
            -- Equipment/resource art are explicit ports; growth icons come from the real catalog.
            _PresentationAssetCatalogLogic = {
                GetEquipmentVisual=function() return {iconImageRuid='thumbnail://'..string.rep('e',32)} end,
                GetRuid=function(self,key) return key=='dimension_crystal' and string.rep('a',32) or string.rep('b',32) end
            }
            function bagCell()
                local e={Enable=true,ButtonComponent={Enable=true},callbacks={},children={},siblings={}}
                e.UITransformComponent={Entity=e,RectSize=Vector2(96,96)}
                for _,name in ipairs(authoredBagLayerOrder) do
                    local child={Name=name,Parent=e,Enable=true,TextGUIRendererComponent={Text=''},SpriteGUIRendererComponent={}}
                    child.UITransformComponent={Entity=child}
                    function child:Clone(cloneName)
                        local clone={Name=cloneName,Id=cloneName,Parent=e,Enable=true,SpriteGUIRendererComponent={}}
                        clone.UITransformComponent={Entity=clone,RectSize=Vector2(96,96)}
                        clone.RemoveComponent=function(self,key)self[key]=nil end
                        clone.AddComponent=function(self,key)self[key]={ResetWithColors=function()end}end
                        clone.GetChildByName=function()return nil end
                        clone.ConnectEvent=function(_,event,callback)return callback end
                        clone.DisconnectEvent=function()end
                        e.children[cloneName]=clone;table.insert(e.siblings,clone)
                        return clone
                    end
                    e.children[name]=child
                    table.insert(e.siblings,child)
                end
                local spriteValues={ImageRUID=DataRef('white-template')}
                e.children.Icon.SpriteGUIRendererComponent=setmetatable({}, {
                    __index=spriteValues,
                    __newindex=function(self,key,value)
                        assert(key=='ImageRUID' and value.__type=='DataRef', 'icon requires native DataRef')
                        spriteValues[key]=value
                    end})
                e.children.Icon.GetChildByName=function() return nil end
                function e:GetChildByName(name) return self.children[name] end
                function e:ConnectEvent(event,callback)
                    assert(self.callbacks[event]==nil, 'duplicate bag-cell handler')
                    self.callbacks[event]=callback; return callback
                end
                function e:DisconnectEvent(event,callback)
                    assert(self.callbacks[event]==callback, 'stale bag-cell handler')
                    self.callbacks[event]=nil
                end
                return e
            end
            -- Native ordering port only: preserves one-based, clamped sibling movement semantics.
            _UILogic={
                GetSiblingIndex=function(self,transform)
                    for index,child in ipairs(transform.Entity.Parent.siblings) do
                        if child==transform.Entity then return index end
                    end
                    error('missing sibling')
                end,
                SetSiblingIndex=function(self,transform,index)
                    local siblings=transform.Entity.Parent.siblings
                    table.remove(siblings,self:GetSiblingIndex(transform))
                    table.insert(siblings,math.max(1,math.min(index,#siblings+1)),transform.Entity)
                end
            }
            function assertBagContentAboveBackground(cell)
                local function index(name) return _UILogic:GetSiblingIndex(cell.children[name].UITransformComponent) end
                assert(index('Inset')<index('Icon'),'opaque bag background covers icon')
                assert(not cell.children.ExplorationGradeStrip.Enable,'retired grade strip must stay hidden')
                assert(index('Icon')<index('Quantity'),'quantity must stay above the framed icon')
            end
            _HeadlessCombatLogic = { SimRuleVersion = 'test-sim' }
            _ManualExplorationLogic = { BalanceVersion = 'test-balance', ContentVersion = 'test-content' }
            _ManualRewardSummaryDomainLogic = {
                GetOrderedResourceIds = function() return { 'dimension_crystal', 'low_mana_stone' } end
            }
            _TreasureChestDomainLogic = { HasKey = function() return false end }
            _ExplorationJournalDomainLogic = { ProjectFootprints = function() return {} end,
                ProjectOwnFootprints = function() return {} end }
            _ExplorationPartyHpDomainLogic = {
                BuildOrderedMemberHpSummary = function()
                    return { ok = true, averageMemberHpPercent = 100, members = {} }
                end
            }
            _ManualExplorationNodeFunctionLedgerSupportLogic = {
                GetNodeFunctionStatus = function()
                    return { applicable = false, available = false, kind = 'NONE', siteKind = 'NONE' }
                end
            }
            _ManualExplorationPartyDomainLogic = {
                IsGaugeFrozen = function() return false end,
                GetGaugeFreezeRemainingTicks = function() return 0 end
            }
            _ExplorationJournalDomainLogic = { ProjectFootprints = function() return {} end,
                ProjectOwnFootprints = function() return {} end }
            _AsyncSnapshotLogic = { CopyValue = function(self, value) return copy(value) end }
            _RivalEncounterPolicyLogic = { GetKnownRivalNodeId = function() return '' end }
            _ExplorationRunQueryLogic = {
                BuildAvailableMoves = function() return {} end,
                GetNodeForRun = function() return { nodeId='N01', nodeType='MONSTER', x=0, y=0 } end,
                GetBossNodeId = function() return '' end
            }

            -- Keep the actual player-party/cargo projection while porting unrelated graph/HUD branches.
            _ManualExplorationProjectionPolicyLogic.ProjectClientCombatDefeat = function()
                return { schemaVersion = 2, latest = { plunder = {} }, injuryCauses = {} }
            end
            _PlayerRunStateClientProjectionSupportLogic.BuildClientGraphProjection = function()
                return { graph = { schemaVersion = 1, presentationNodes = {}, presentationEdges = {} } }
            end
            _PlayerRunStateClientProjectionSupportLogic.BuildPlayerMemberHud = function()
                return { schemaVersion = 1, rows = {} }
            end
            _PlayerRunStateClientProjectionSupportLogic.ProjectClientNodeStates = function()
                return { schemaVersion = 1 }
            end
            _PlayerRunStateClientProjectionSupportLogic.ProjectClientEnvironment = function()
                return { schemaVersion = 1 }
            end

            owner = { PlayerComponent = { ProfileCode = 'owner-profile' } }
            activeRunReads = 0
            runState = _PlayerRunStateComponent
            runState.GetData = function()
                activeRunReads = activeRunReads + 1
                return { run = { runId = 'manual-concurrent', manual = { marker = 'manual-active' } } }
            end
            owner.GetComponent = function(self, name)
                if name == 'script.PlayerRunStateComponent' then return runState end
                return nil
            end

            job = {
                jobId = 'auto-1', version = 1, seed = 77, squadId = 'S01', dungeonId = 'DUN_LOW_FOREST',
                dungeonName = 'Forest', dungeonGrade = 'LOWER', dungeonTheme = 'FOREST', nodeMapId = 'map-1',
                rewardMode = 'STANDARD', snapshot = { squadId = 'S01', memberIds = { 'C1', 'C2', 'C3' } }
            }
            session = {
                jobId = 'auto-1', acknowledgedBattles = 0, finished = false,
                run = {
                    schemaVersion = 1, runRulesVersion = 'rules-v1', state = 'ACTIVE', turn = 1,
                    elapsedTicks = 1, playerPartyId = 'P01', partyOrder = { 'P01' }, autoBattleReplays = {},
                    graph = { schemaVersion = 1 }, environment = {}, currentNodeType = 'MONSTER',
                    parties = {
                        P01 = {
                            partyId = 'P01', ownerKind = 'PLAYER', sourceKind = 'PLAYER', state = 'ACTIVE',
                            nodeId = 'N01', snapshots = {}, visited = { N01 = true }, discoveredNodeTypes = {},
                            recoveredResources = { schemaVersion = 2, dimension_crystal = 3, low_mana_stone = 2 },
                            recoveredItems = { schemaVersion = 1, appliedDropKeys = { schemaVersion = 1 }, rows = {
                                { itemKey='EQUIPMENT:sword_1', kind='EQUIPMENT', templateId='sword_1',
                                  itemLevel=7, displayName='Sword', quantity=1 },
                                { itemKey='SKILL_STONE:skill_stone.fire:LOW', kind='SKILL_STONE',
                                  templateId='skill_stone.fire', skillId='fire', grade='LOW',
                                  displayName='Fire Stone', quantity=1 }
                            } }
                        }
                    }
                }
            }

            function serverResponse()
                return _LiveAutoExplorationApplicationLogic:Response(owner, job, session)
            end

            refreshCalls = 0
            navigations = {}
            local view = _ManualExplorationUILogic
            _ManualExplorationInventoryPresentationLogic.CachedGrowthCatalog=nil
            view._T = {}
            view.ScreenRoot = { Enable = true, GetChildByName=function() return nil end }
            view.StatusText = { Text = '' }
            view.ThemeBadge = nil
            view.ThemeBadgeText = nil
            view.TitleText = nil
            view.InventoryGridView = {
                TotalCount = 0,
                cells = {},
                Refresh = function(self)
                    refreshCalls = refreshCalls + 1
                    for index=0,self.TotalCount-1 do
                        self.cells[index+1]=self.cells[index+1] or bagCell()
                        self.OnRefresh(index,self.cells[index+1])
                    end
                end
            }
            view.InventoryItemTemplate = {}
            view.InventoryCellHandlers = {}
            view.InventoryRows = {}
            view.InventoryDetailText = {Text='',Entity={}}
            view.SelectedInventoryResourceId = ''
            view.InventoryRoot = { Enable = true, GetChildByName=function() return nil end }
            view.RequestPhase = 'IDLE'
            view.PendingRequestId = ''
            view.RequestDeadline = 0
            view.RequestTimeoutSeconds = 5
            view.SessionActive = true
            view.MapGraphRenderSignature = 'stable-graph'
            view.MapDetailRenderSignature = 'stable-detail'
            view.MarkerTimerId = 1
            view.MoveTargets = {}
            view.GetMapWindow = function() return { Enable = true } end
            view.GetBridge = function() return {} end
            view.EnsureNodeHandlers = function() end
            view.GetPartyMarkerAvatar = function()return nil end
            view.RenderContextActions = function() end
            view.RenderRivalParties = function() end
            view.RenderTraceIntel = function() end
            view.RenderSquadEncounter = function() end
            view.RenderNodeFunctionChoice = function() end
            view.SetRunInteractionEnabled = function() end
            view.UpdateExplorationHudLayout = function() end
            view.PresentPendingActivityIfNeeded = function() end
            view.ClearPollTimer = function() end

            _ManualExplorationMapGraphPresenterLogic.SupportPrepareRenderData = function() return true end
            _ManualExplorationMapGraphPresenterLogic.BuildGraphRenderSignature = function() return 'stable-graph' end
            _ManualExplorationMapGraphPresenterLogic.BuildDetailRenderSignature = function() return 'stable-detail' end
            _ManualExplorationMapGraphPresenterLogic.SupportApplyPartyMarkerAppearance = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentClosureWarningPopup = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentInvasionActivePopup = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentSupplyExhaustedPopup = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentEarthquakePopup = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentWorldNotificationPopup = function() end
            _ManualExplorationMapGraphPresenterLogic.InstalledContexts = { default = view:BuildFacadeContext() }

            _ManualExplorationMapViewPolicyLogic = {
                GetPlayerParty = function(self, manual)
                    return manual ~= nil and manual.parties ~= nil and manual.parties[manual.playerPartyId] or nil
                end,
                BuildHeader = function(self, run, manual)
                    return { party = self:GetPlayerParty(manual), currentNodeType = 'MONSTER', moves = {},
                        supply = 0, maxSupply = 0, dungeonName = run ~= nil and run.dungeonName or '' }
                end
            }
            _ExplorationJournalPresenterLogic = { Render=function() end, SetDungeonName=function() end }
            _BattleTransitionOverlayLogic={BeginIntro=function()return false end}
            _ExplorationResourceDeltaPresenterLogic = { Observe=function() end,ObserveClock=function()end,RebaseClock=function()end }
            _ManualExplorationFogPresenterLogic = { IsShowing=function() return true end, Sync=function() end }
            _ManualExplorationBrawlPresenterLogic = { Sync=function() end, Hide=function() end, Release=function() end, ApplyCamera=function() end }
            _ManualExplorationLandmarkPresenterLogic = { Sync=function() end, Hide=function() end, Release=function() end, ApplyCamera=function() end }
            _ManualExplorationMapPresenterLogic = { ApplyHeader=function() end }
            _PartyStatusHudSinkLogic = { PresentManual=function() end }
            _ClientDisplaySettingsLogic = { ShouldLogHotPath=function() return false end }
            _PresentationCopyCatalogLogic = { Text=function(self,key) return key end }
            _UIPresentationEventBusLogic = {
                Publish = function()end,
                DecodeObject = function(self, payloadJson) return _HttpService:JSONDecode(payloadJson) end
            }
            _UIScreenStateLogic = {
                Navigate = function(self, action, payload)
                    table.insert(navigations, { action=action, payload=payload })
                end
            }

            local live = _LiveAutoExplorationUILogic
            live._T={}
            live.JobId = 'auto-1'
            live.SquadId = 'S01'
            live.PlayingBattleId = ''
            live.DeferredAcknowledgement = ''
            live.DeferredTakeover = false
            live.RecoveryAttempts = 0
            live.RecoveryAt = 0
            live.StepPaused = false
            live.TakeoverRequested = false
            live.NextStepAt = 0
            live.RenderControls = function() end
            live.CloseNodePresentation = function() end -- non-inventory activity overlay port
            live.ScheduleRecovery = function(self, sessionKey, code) self.StepPaused=true; self._T.lastRecovery=code end
            live.Send = function(self, sessionKey, command, battleId)
                self._T.sentCommand = command
                self._T.sentBattleId = battleId
            end
            -- Install the explicit-closure context so Bag and LiveAuto read this fake view through it.
            local function installViewContext(v)
                local ctx = {}
                ctx.GetTemp=function() return v._T end
                ctx.GetPlayerParty=function() return v:GetPlayerParty() end
                ctx.GetManual=function() return v.Manual end
                ctx.GetBridge=function() return v:GetBridge() end
                ctx.GetMapWindow=function() return v:GetMapWindow() end
                ctx.Render=function() v:Render() end
                ctx.ClearPollTimer=function() v:ClearPollTimer() end
                ctx.SetRunInteractionEnabled=function(e) v:SetRunInteractionEnabled(e) end
                ctx.PresentPendingActivityIfNeeded=function() v:PresentPendingActivityIfNeeded() end
                -- Combat outcome presentation is an explicit port; this fixture verifies bag refresh ownership.
                ctx.StageCombatOutcome=function() end
                ctx.HasPendingCombatOutcome=function() return false end
                ctx.SendCommand=function(command,argument) v:SendCommand(command,argument) end
                ctx.ScreenRoot=v.ScreenRoot; ctx.StatusText=v.StatusText
                ctx.InventoryRoot=v.InventoryRoot; ctx.InventoryGridView=v.InventoryGridView
                ctx.InventoryItemTemplate=v.InventoryItemTemplate
                ctx.InventoryDetailText=v.InventoryDetailText
                ctx.GetInventoryRows=function() return v.InventoryRows end
                ctx.SetInventoryRows=function(x) v.InventoryRows=x end
                ctx.GetInventoryCellHandlers=function() return v.InventoryCellHandlers end
                ctx.SetInventoryCellHandlers=function(x) v.InventoryCellHandlers=x end
                ctx.GetInventoryGrowthCatalog=function() return v.InventoryGrowthCatalog end
                ctx.SetInventoryGrowthCatalog=function(x) v.InventoryGrowthCatalog=x end
                ctx.GetInventoryOpen=function() return v.InventoryOpen end
                ctx.SetInventoryOpen=function(x) v.InventoryOpen=x end
                ctx.GetSelectedInventoryResourceId=function() return v.SelectedInventoryResourceId end
                ctx.SetSelectedInventoryResourceId=function(x) v.SelectedInventoryResourceId=x end
                ctx.GetSessionActive=function() return v.SessionActive end
                ctx.SetSessionActive=function(x) v.SessionActive=x end
                ctx.GetRun=function() return v.Run end
                ctx.SetRun=function(x) v.Run=x end
                ctx.SetManual=function(x) v.Manual=x end
                ctx.GetRequestPhase=function() return v.RequestPhase end
                ctx.SetRequestPhase=function(x) v.RequestPhase=x end
                ctx.GetPendingRequestId=function() return v.PendingRequestId end
                ctx.SetPendingRequestId=function(x) v.PendingRequestId=x end
                ctx.GetRequestDeadline=function() return v.RequestDeadline end
                ctx.SetRequestDeadline=function(x) v.RequestDeadline=x end
                ctx.GetRequestTimeoutSeconds=function() return v.RequestTimeoutSeconds end
                _ManualExplorationBagUILogic:Install('default', ctx)
                _LiveAutoExplorationUILogic:Install('default', ctx)
            end
            installViewContext(view)
            -- Lua tables otherwise accept missing mLua properties, hiding cannot-set runtime failures.
            local originalMeta=getmetatable(view) or {}
            setmetatable(view,{__index=originalMeta.__index,__newindex=function(self,key,value)
                assert(declaredViewFields[key], 'cannot set '..key..', no such field')
                rawset(self,key,value)
            end})
            '''
        )

    def _response(self):
        result = self.lua.globals().serverResponse()
        self.assertTrue(result.ok)
        return result, json.loads(result.payloadJson)

    def _handle(self, result, request_id, phase="COMMAND:AUTO_STEP"):
        view = self.view
        view.PendingRequestId = request_id
        view.RequestPhase = phase
        envelope = self.lua.table_from(
            {
                "ok": True,
                "code": "OK",
                "payloadJson": result.payloadJson,
                "clientActionId": request_id,
            }
        )
        return bool(self.live_ui.HandleResult(self.live_ui, "default", "ManualCommand", envelope))

    @staticmethod
    def _rows_by_key(rows):
        result = {}
        for row in rows:
            key = row.get("resourceId") or row.get("itemKey")
            result[key] = row
        return result

    def _inventory_rows(self):
        rows = []
        table = self.view.InventoryRows
        for index in range(1, len(table) + 1):
            rows.append({str(k): v for k, v in table[index].items()})
        return rows

    def test_response_and_render_publish_resource_equipment_and_skillstone_rows(self):
        result, payload = self._response()
        party = payload["run"]["manual"]["parties"]["P01"]
        projected = self._rows_by_key(party["cargo"]["rows"])
        self.assertEqual(projected["dimension_crystal"]["quantity"], 3)
        self.assertEqual(projected["low_mana_stone"]["quantity"], 2)
        self.assertEqual(projected["EQUIPMENT:sword_1"]["quantity"], 1)
        self.assertEqual(projected["SKILL_STONE:skill_stone.fire:LOW"]["quantity"], 1)

        self.assertTrue(self._handle(result, "owned-1"))
        rendered = self._rows_by_key(self._inventory_rows())
        self.assertEqual(set(rendered), set(projected))
        self.assertEqual(self.lua.globals().refreshCalls, 1)
        self.lua.execute('''
            local v=_ManualExplorationUILogic
            for i,row in ipairs(v.InventoryRows) do
                local cell=v.InventoryGridView.cells[i]
                assert(cell.children.Icon.Enable and cell.children.Icon.SpriteGUIRendererComponent.ImageRUID.DataId~='white-template')
                assert(cell.children.Quantity.TextGUIRendererComponent.Text==tostring(row.quantity))
                assert(cell.callbacks.click~=nil)
                assertBagContentAboveBackground(cell)
            end
            assert(growthCatalogReads==1)
        ''')

    def test_material_consumable_and_skillstone_icons_use_the_declared_catalog_cache(self):
        self.lua.execute('''
            session.run.parties.P01.recoveredItems.rows={
                {kind='GATHERING_MATERIAL',templateId='luminous_bloom_forest',itemKey='bloom',quantity=2},
                {kind='MATERIAL',templateId='MAT_FOREST_ESSENCE',itemKey='essence',quantity=3},
                {kind='CONSUMABLE',templateId='minor_remedy',itemKey='remedy',quantity=4},
                {kind='SKILL_STONE',templateId='skill_stone.fire',itemKey='stone',displayName='Fire',quantity=1}}
        ''')
        result, _ = self._response()
        self.assertTrue(self._handle(result, "growth-icons"))
        self.lua.execute('''
            local v=_ManualExplorationUILogic
            local catalog=_ManualExplorationInventoryPresentationLogic.CachedGrowthCatalog
            assert(catalog~=nil)
            for i,row in ipairs(v.InventoryRows) do
                if row.templateId~=nil then
                    local cell=v.InventoryGridView.cells[i]
                    assert(cell.children.Icon.SpriteGUIRendererComponent.ImageRUID.DataId==
                        _GrowthItemCatalogLogic:ItemIconRuid(catalog,row.templateId))
                end
            end
            v.InventoryDetailText.Text=''
            for _,i in ipairs({3,6}) do
                v.InventoryGridView.cells[i].callbacks.click()
                assert(string.find(v.InventoryDetailText.Text,'ui.growthitem.',1,true))
                assert(v.SelectedInventoryResourceId==v.InventoryRows[i].itemKey)
            end
            assert(_ManualExplorationInventoryPresentationLogic.CachedGrowthCatalog==catalog and growthCatalogReads==1)
        ''')

    def test_recycled_empty_cells_clear_icon_quantity_and_click_handlers(self):
        result, _ = self._response()
        self.assertTrue(self._handle(result, "filled"))
        self.lua.execute('''
            session.run.parties.P01.recoveredItems.rows={}
            session.run.parties.P01.recoveredResources.low_mana_stone=0
            job.version=2
        ''')
        result, _ = self._response()
        self.assertTrue(self._handle(result, "recycled"))
        self.lua.execute('''
            local v=_ManualExplorationUILogic
            assert(#v.InventoryRows==1 and v.InventoryGridView.TotalCount==12)
            for i=2,12 do
                local cell=v.InventoryGridView.cells[i]
                assert(not cell.children.Icon.Enable and not cell.ButtonComponent.Enable)
                assert(cell.children.Quantity.TextGUIRendererComponent.Text=='')
                assert(cell.callbacks.click==nil and v.InventoryCellHandlers[cell]==nil)
            end
            local calls=refreshCalls
            v:Render()
            assert(refreshCalls==calls, 'unchanged cargo should not rebuild cells')
        ''')

    def test_manual_bag_render_restores_layer_order_after_cell_reuse(self):
        self.lua.execute('''
            local result=serverResponse()
            local run=_HttpService:JSONDecode(result.payloadJson).run
            local v=_ManualExplorationUILogic
            v.Run=run; v.Manual=run.manual
            v:Render()
            for i,row in ipairs(v.InventoryRows) do
                local cell=v.InventoryGridView.cells[i]
                assertBagContentAboveBackground(cell)
                assert(cell.children.Icon.Enable)
                assert(cell.children.Quantity.TextGUIRendererComponent.Text==tostring(row.quantity))
            end
            -- Recycled/native-normalized cells can put the opaque inset back in front.
            local first=v.InventoryGridView.cells[1]
            _UILogic:SetSiblingIndex(first.children.Inset.UITransformComponent,1000000)
            v.Manual.parties[v.Manual.playerPartyId].cargo.rows[1].quantity=9
            v:Render()
            assert(v.InventoryGridView.cells[1]==first)
            assertBagContentAboveBackground(first)
            assert(first.children.Quantity.TextGUIRendererComponent.Text=='9')
            v.InventoryGridView.OnClear(0,first)
            assert(not first.children.Icon.Enable and first.children.Quantity.TextGUIRendererComponent.Text=='')
            assert(first.callbacks.click==nil)
            v.InventoryGridView.OnRefresh(0,first)
            assertBagContentAboveBackground(first)
            assert(first.children.Icon.Enable and first.children.Quantity.TextGUIRendererComponent.Text=='9')
            first.callbacks.click()
            assert(v.SelectedInventoryResourceId==v.InventoryRows[1].resourceId)
        ''')

    def test_successive_live_and_auto_load_responses_refresh_latest_cargo(self):
        first, _ = self._response()
        self.assertTrue(self._handle(first, "owned-1"))
        self.lua.execute(
            """
            session.run.parties.P01.recoveredResources.dimension_crystal = 8
            session.run.parties.P01.recoveredItems.rows[1].quantity = 2
            job.version = 2
            """
        )
        second, _ = self._response()
        self.assertTrue(self._handle(second, "load-2", "COMMAND:AUTO_LOAD"))

        rendered = self._rows_by_key(self._inventory_rows())
        self.assertEqual(rendered["dimension_crystal"]["quantity"], 8)
        self.assertEqual(rendered["EQUIPMENT:sword_1"]["quantity"], 2)
        self.assertEqual(self.lua.globals().refreshCalls, 2)

    def test_replay_updates_owned_run_then_ack_refreshes_the_visible_bag(self):
        initial, _ = self._response()
        self.assertTrue(self._handle(initial, "initial"))
        before_refresh = self.lua.globals().refreshCalls
        self.lua.execute(
            """
            session.run.parties.P01.recoveredResources.dimension_crystal = 11
            session.run.parties.P01.recoveredItems.rows[2].quantity = 3
            session.run.autoBattleReplays = {
                { replay = { winner='PARTY', cues = { { kind='END', timeMs=100 } } } }
            }
            job.version = 2
            """
        )
        replay_result, replay_payload = self._response()
        self.assertEqual(replay_payload["run"]["pendingBattleId"], "auto-1:1")
        self.assertTrue(self._handle(replay_result, "battle-2"))
        self.assertEqual(self.lua.globals().refreshCalls, before_refresh)
        self.assertEqual(self.lua.globals().navigations[1].action, "START_MANUAL_REPLAY")

        self.lua.execute("session.acknowledgedBattles = 1; job.version = 3")
        ack_result, ack_payload = self._response()
        self.assertEqual(ack_payload["run"].get("pendingBattleId", ""), "")
        self.assertTrue(self._handle(ack_result, "ack-3", "COMMAND:AUTO_ACK_REPLAY"))
        rendered = self._rows_by_key(self._inventory_rows())
        self.assertEqual(rendered["dimension_crystal"]["quantity"], 11)
        self.assertEqual(rendered["SKILL_STONE:skill_stone.fire:LOW"]["quantity"], 3)
        self.assertEqual(self.lua.globals().refreshCalls, before_refresh + 1)

    def test_stale_request_is_ignored_and_concurrent_manual_state_cannot_replace_own_auto_run(self):
        result, _ = self._response()
        self.assertEqual(self.lua.globals().activeRunReads, 0)

        self.view.Run = self.lua.table_from({"runId": "manual-concurrent"}, recursive=True)
        self.view.Manual = self.lua.table_from(
            {"playerPartyId": "P01", "parties": {"P01": {"cargo": {"rows": []}}}}, recursive=True
        )
        self.view.PendingRequestId = "current-auto"
        self.view.RequestPhase = "COMMAND:AUTO_STEP"
        stale = self.lua.table_from(
            {
                "ok": True,
                "code": "OK",
                "payloadJson": result.payloadJson,
                "clientActionId": "old-auto",
            }
        )
        self.assertFalse(self.live_ui.HandleResult(self.live_ui, "default", "ManualCommand", stale))
        self.assertEqual(self.view.Run.runId, "manual-concurrent")
        self.assertEqual(self.lua.globals().refreshCalls, 0)

        self.assertTrue(self._handle(result, "current-auto"))
        self.assertEqual(self.view.Run.runId, "auto-1")
        rendered = self._rows_by_key(self._inventory_rows())
        self.assertEqual(rendered["dimension_crystal"]["quantity"], 3)
        self.assertEqual(self.lua.globals().activeRunReads, 0)


    def test_node_phase_parties_use_the_real_shared_cargo_projection_and_hide_private_snapshots(self):
        self.lua.execute('''
            _DungeonEventLogic={BuildActivityCheckPreviews=function()return {} end}
            local party=session.run.parties.P01
            party.supply=20
            local before=copy(party)
            before.snapshots={{seed=42,privateEquipment='secret'}}
            party.supply=12;party.recoveredResources.dimension_crystal=8
            session.run.liveNodePresentation={sequence=1,activity={kind='EVENT',nodeId='N01'},
                partyBefore=before,partyAfter=copy(party),eventResult={choice='AUTO'}}
        ''')
        _, payload = self._response()
        before = payload['nodePresentation']['partyBefore']
        after = payload['nodePresentation']['partyAfter']
        self.assertEqual(before['supply'], 20)
        self.assertEqual(after['supply'], 12)
        self.assertEqual(self._rows_by_key(before['cargo']['rows'])['dimension_crystal']['quantity'], 3)
        self.assertEqual(self._rows_by_key(after['cargo']['rows'])['dimension_crystal']['quantity'], 8)
        self.assertNotIn('snapshots', before)
        self.assertNotIn('privateEquipment', json.dumps(before))
        self.assertEqual(self.lua.globals().session.run.parties.P01.recoveredResources.dimension_crystal, 8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
