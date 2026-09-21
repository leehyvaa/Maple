"""Execute the authored combat replay completion path on explicit host engine ports.

The host ports model TimerService, UI entities, native animation events and visual
sinks only. Completion remains owned by production mLua: StartReplay -> BEGIN /
INTRO / CUE -> PlacementCombatPresenter -> pending death/impact drain -> outro ->
post-combat timer -> RESUME_MANUAL -> LiveAutoExplorationUILogic.Resume/Send.

When a normal native animation duration is unavailable, this model intentionally
does not emit ActionStateChanged/SpriteGUIAnimPlayerEnd. The authored
PlacementCombatPresenterLogic.UpdateMotion/UpdateImpacts fallbacks then own the
0.9/3.0 second motion timeout and 0.9 second delayed impact start. Results are
therefore labelled FALLBACK_SOURCE_TIMED_HOST_MODEL, not native cadence proof.
"""

from __future__ import annotations

import json
import math
import re
import sys
import csv
from pathlib import Path
from typing import Any


def _root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "tools/msw/mlua_test_harness.py").is_file():
            return parent
    raise RuntimeError("repository root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

from mlua_test_harness import create_harness, lower_continue  # noqa: E402


def _lua_json(lua: Any, value: Any) -> Any:
    raw = lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, value)
    return json.loads(str(raw))


def _install_authored_method_with_host_lowering(h: Any, class_name: str, method_name: str) -> None:
    """Compile one unchanged authored method with syntax-only mLua host lowering."""
    matches = list((ROOT / "RootDesk/MyDesk").rglob(class_name + ".mlua"))
    if len(matches) != 1:
        raise AssertionError((class_name, matches))
    source = matches[0].read_text(encoding="utf-8-sig")
    match = re.search(
        r"^\tmethod\s+\w+\s+" + re.escape(method_name) + r"\((.*?)\)\s*\n(.*?)^\tend\s*$",
        source, re.M | re.S)
    if match is None:
        raise AssertionError("method boundary changed: " + class_name + "." + method_name)
    params, body = match.groups()
    # Syntax-only lowering for mLua's same-line statements used by these methods.
    body = body.replace(
        "if party then self.PartyCount += 1 index = self.PartyCount",
        "if party then self.PartyCount = self.PartyCount + 1; index = self.PartyCount")
    body = body.replace(
        "else self.MonsterCount += 1 index = self.MonsterCount end",
        "else self.MonsterCount = self.MonsterCount + 1; index = self.MonsterCount end")
    body = body.replace(
        "record.maxHp=cue.maxHp record.hp=cue.hp self:RenderBars(record)",
        "record.maxHp=cue.maxHp; record.hp=cue.hp; self:RenderBars(record)")

    def assignment(m: re.Match[str]) -> str:
        lhs, op, rhs = m.groups()
        expression, sep, comment = rhs.partition("--")
        ending = ""
        if expression.rstrip().endswith(" end"):
            expression = expression.rstrip()[:-4]
            ending = " end"
        return lhs + " = " + lhs + " " + op + " (" + expression.rstrip() + ")" + ending + ((" --" + comment) if sep else "")

    body = re.sub(
        r"([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\])*)\s*([+*/-])=\s*([^\n]+)",
        assignment, body)
    body = lower_continue(body)
    names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
    obj = h.classes[class_name]
    obj[method_name] = h.lua.eval(
        "function(self" + ((", " + ", ".join(names)) if names else "") + ")\n" + body + "\nend")


def produce_authored_mana_replay() -> dict[str, Any]:
    """Produce a current combat replay whose authored path emits MANA_SKILL."""
    sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))
    from gameplay_domain_review_combat_range_regression import GameplayDomainReviewCombatLivenessRegression

    case = GameplayDomainReviewCombatLivenessRegression()
    case.setUp()
    h, lua = case.h, case.lua
    h.load_class("MasterDataValueLogic", {"CopyJsonSafe", "CopyValue"})
    h.load_class("HeadlessCombatEngagementLogic")
    h.classes.pop("HeadlessCombatLogic", None)
    h.load_class("HeadlessCombatLogic", {
        "RunBattleTickLoop", "IsBattleActionStepDue", "FindNextRelevantBattleTick",
        "EmitBattleSpawnCues", "AssembleBattleResult",
    })
    h.classes.pop("HeadlessCombatUnitTargetLogic", None)
    h.load_class("HeadlessCombatUnitTargetLogic", {
        "GetUnitById", "PickByRule", "CountAlive", "HasAllyBelow", "SelectTarget",
    })
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv").open(
            encoding="utf-8-sig", newline="") as handle:
        strings = {row["ruleId"]: row["stringValue"] for row in csv.DictReader(handle)}
    lua.globals()._CombatRuntimeCatalogLogic.GetString = lambda _, key: strings[key]
    lua.execute(r'''
        setupDuel('PARTY',120)
        first.state='IDLE';first.stateUntil=0;first.nextActionTick=1;first.nextDecisionTick=1
        first.maxMp=1;first.mp=1;first.uniquePassive=false;first.uniqueSkillId='HOST_MANA'
        first.uniqueCombatRule={kind='DAMAGE',targets=1,hits=1,damageType='PHYSICAL',percent=150}
        first.characterId='C001';first.displayName='Host mana warrior'
        second.monsterId='HOST_MONSTER';second.attack=1
        local battle=_HeadlessCombatLogic
        battle.StepMs=_CombatRuntimeCatalogLogic:GetInteger('STEP_MS')
        battle.NormalMaxTicks=_CombatRuntimeCatalogLogic:GetInteger('NORMAL_MAX_TICKS')
        battle.BossMaxTicks=_CombatRuntimeCatalogLogic:GetInteger('BOSS_MAX_TICKS')
        battle.MaxCues=_CombatRuntimeCatalogLogic:GetInteger('MAX_CUES')
        battle.MaxProjectiles=_CombatRuntimeCatalogLogic:GetInteger('MAX_PROJECTILES')
        battle.SimRuleVersion='placement-hex-56-evolution-v9'
        _HeadlessCombatLogic:EmitBattleSpawnCues(units,cues)
        local encounter={kind='NORMAL',monsters={{monsterId='HOST_MONSTER'}}}
        local outcome=_HeadlessCombatLogic:RunBattleTickLoop({units=units,cues=cues,
            projectiles=projectiles,rng=rng,coverage=coverage,encounter=encounter})
        hostManaBattle=_HeadlessCombatLogic:AssembleBattleResult(units,cues,projectiles,coverage,rng,
            encounter,1701,outcome.winner,outcome.endTick,10000,outcome.maxTicks)
    ''')
    safe = lua.globals()._MasterDataValueLogic.CopyJsonSafe(
        lua.globals()._MasterDataValueLogic, lua.globals().hostManaBattle)
    replay = _lua_json(lua, safe)
    if "MANA_SKILL" not in [row.get("type") for row in replay.get("cues", [])]:
        raise AssertionError("authored mana producer did not emit MANA_SKILL")
    return replay


def run_supplied_replay(replay: dict[str, Any], *, battle_id: str = "auto:host:1",
                        frame_seconds: float = 0.01, max_seconds: float = 30.0) -> dict[str, Any]:
    if not isinstance(replay, dict) or not replay.get("cues"):
        raise ValueError("supplied replay must be a nonempty authored replay")
    if replay.get("simRuleVersion") != "placement-hex-56-evolution-v9":
        raise ValueError("host completion model requires current placement replay version")
    if frame_seconds <= 0 or frame_seconds > 0.05:
        raise ValueError("frame_seconds must be in (0, 0.05]")

    h = create_harness()
    h.load_class("CombatReplayDirectorLogic", {
        "StartReplay", "ContinueStartupAfterReady", "BuildIntro", "OnUpdate",
        "BeginReplayAfterIntro", "ScheduleTick", "OnReplayTick", "PublishCue", "StopReplay",
    })
    placement_methods = {
        "Find", "PrepareBoardGraphics", "RefreshPlacementHighlights", "ArrangeBoardLayers",
        "RenderBars", "RenderHealthTrail", "UpdateHealthTrail", "RenderManaBar", "RenderBar",
        "Stop", "BeginWithCompletion", "BeginIntro", "EndIntro", "ResolveDropIcon", "PrepareDrops",
        "ShowDeathDrops", "Render", "WriteActorPosition", "MoveActor", "ReleaseMotion", "ObserveMotion",
        "RestoreLocomotion", "RequestMotion", "UpdateMotion", "MonsterState", "ShowCue", "ResetSkillEffect",
        "PlayManaSkill", "StartSkillEffects", "PlaySkillEffectClips", "PlaySkillHitClip", "StartSkillProjectile",
        "UpdateSkillProjectile", "CreateImpactEffect", "StartImpact", "QueueImpact", "DrainImpacts",
        "UpdateImpacts", "BeginDeath", "UpdateDeath", "FinishDeath", "BeginOutro", "FinishOutro",
        "ResetHitTint", "PresentHit", "OnUpdate",
    }
    h.load_class("PlacementCombatPresenterLogic", placement_methods)
    _install_authored_method_with_host_lowering(h, "PlacementCombatPresenterLogic", "Spawn")
    _install_authored_method_with_host_lowering(h, "PlacementCombatPresenterLogic", "ApplyCue")
    h.load_class("ExpeditionCombatSessionOrchestratorLogic", {
        "ClearPostCombatTransitionTimer", "ReleaseCombatPresentation", "BeginCombatReplay",
        "ClaimManualPostCombatTransition", "SchedulePostCombatTransition",
        "HandleReplayPresentationEvent", "RouteReplayCue",
    })
    facade = h.load_class("ExpeditionPresentationUILogic", {
        "PrepareReplayOwner", "GetPlacementAvatar", "GetPlacementCell", "GetPlacementCellOccupant",
        "SetCombatPresentation", "BeginCombatReplay", "ClearPostCombatTransitionTimer",
        "SchedulePostCombatTransition", "ClaimManualPostCombatTransition", "ReleaseCombatPresentation",
    })
    h.load_class("ManualExplorationMapGraphPresenterLogic", {
        "RegisterView", "GetRegisteredView", "SupportResumeAfterReplay",
    })
    h.load_class("LiveAutoExplorationUILogic", {"Resume", "Send"})
    lua, g = h.lua, h.lua.globals()
    g.hostReplay = lua.table_from(replay, recursive=True)
    g.hostBattleId = battle_id

    # Engine/UI ports. They provide objects and callback scheduling, but never
    # mark replay completion, clear pending work, or request ACK directly.
    lua.execute(r'''
        hostNow=0; hostNextTimer=0; hostTimers={}; hostTrace={}; hostAck=nil
        hostNativeActionEvents=0; hostNativeSpriteEndEvents=0
        function trace(kind,detail)
            table.insert(hostTrace,{at=hostNow,kind=kind,detail=detail or ''})
        end

        local vectorMt={}
        vectorMt.__add=function(a,b) return Vector2(a.x+b.x,a.y+b.y) end
        vectorMt.__sub=function(a,b) return Vector2(a.x-b.x,a.y-b.y) end
        vectorMt.__mul=function(a,b)
            if type(a)=='number' then return Vector2(a*b.x,a*b.y) end
            if type(b)=='number' then return Vector2(a.x*b,a.y*b) end
            error('unsupported Vector2 multiply')
        end
        function Vector2(x,y) return setmetatable({x=x or 0,y=y or 0},vectorMt) end
        Vector3=setmetatable({zero={x=0,y=0,z=0}},{__call=function(_,x,y,z) return {x=x or 0,y=y or 0,z=z or 0} end})
        local colorMt={}
        Color=setmetatable({white=setmetatable({r=1,g=1,b=1,a=1},colorMt)},
            {__call=function(_,r,g,b,a) return setmetatable({r=r or 0,g=g or 0,b=b or 0,a=a or 1},colorMt) end})
        PreserveSpriteType={NativeSize='NativeSize',AspectOnly='AspectOnly'}
        ImageType={Simple='Simple'}
        SpriteAnimClipPlayType={Loop='Loop',Onetime='Onetime'}
        MapleAvatarBodyActionState={Stand='Stand',Walk='Walk',Dead='Dead'}
        ActionStateChangedEvent='ActionStateChangedEvent'
        SpriteGUIAnimPlayerEndEvent='SpriteGUIAnimPlayerEndEvent'
        function DataRef(value) return value end

        local entitySerial=0
        local function newPixel()
            return {Color=Color.white,ResetWithColor=function(self,x,y,color) self.Color=color end}
        end
        function newEntity(name)
            entitySerial=entitySerial+1
            local e={Name=name or ('host-'..entitySerial),Id='host-'..entitySerial,Enable=true,destroyed=false,children={},handlers={}}
            e.UITransformComponent={anchoredPosition=Vector2(0,0),RectSize=Vector2(104,100),UIScale=Vector3(1,1,1),UIRotation=Vector3.zero}
            e.TextGUIRendererComponent={Text='',FontColor=Color.white,FontSize=20}
            e.SpriteGUIRendererComponent={Color=Color.white,PlayRate=1,FlipX=false,ImageRUID='',LocalScale=Vector2(1,1),PreserveSprite='',AnimClipPlayType=''}
            e.PixelGUIRendererComponent=newPixel()
            e.CanvasGroupComponent={GroupAlpha=1,Interactable=true}
            e.ButtonComponent={Enable=true}
            e.AvatarGUIRendererComponent={Color=Color.white,PlayRate=1,FlipX=false}
            function e.AvatarGUIRendererComponent:GetBodyEntity()
                if e._body==nil then e._body=newEntity(e.Name..':body') end
                return e._body
            end
            function e:GetChildByName(childName)
                if self.children[childName]==nil then
                    self.children[childName]=newEntity(self.Name..'/'..childName)
                    self.children[childName].Parent=self
                end
                return self.children[childName]
            end
            function e:Clone(cloneName) local c=newEntity(cloneName);c.Parent=self.Parent;return c end
            function e:ConnectEvent(eventKind,callback)
                local id=#self.handlers+1;self.handlers[id]={kind=eventKind,callback=callback};return id
            end
            function e:DisconnectEvent(eventKind,id) self.handlers[id]=nil end
            function e:AttachTo(parent) self.Parent=parent;return true end
            return e
        end
        hostEntities={}
        hostRoot=newEntity('root')
        _EntityService={
            GetEntityByPath=function(_,path)
                if hostEntities[path]==nil then hostEntities[path]=newEntity(path);hostEntities[path].Parent=hostRoot end
                return hostEntities[path]
            end,
            Destroy=function(_,entity) if entity~=nil then entity.destroyed=true;entity.Enable=false end end,
        }
        function isvalid(value) return type(value)=='table' and value.destroyed~=true end

        _TimerService={}
        function _TimerService:SetTimerRepeat(callback,interval,startDelay)
            assert(interval>0);hostNextTimer=hostNextTimer+1
            if callback==_CombatReplayDirectorLogic.OnReplayTick then
                local authored=callback;callback=function() authored(_CombatReplayDirectorLogic) end
            end
            hostTimers[hostNextTimer]={id=hostNextTimer,callback=callback,interval=interval,due=hostNow+(startDelay or 0),repeatTimer=true}
            trace('TIMER_REPEAT',tostring(interval)..':'..tostring(startDelay or 0));return hostNextTimer
        end
        function _TimerService:SetTimerOnce(callback,delay)
            hostNextTimer=hostNextTimer+1
            hostTimers[hostNextTimer]={id=hostNextTimer,callback=callback,interval=0,due=hostNow+(delay or 0),repeatTimer=false}
            trace('TIMER_ONCE',tostring(delay or 0));return hostNextTimer
        end
        function _TimerService:ClearTimer(id) hostTimers[id]=nil;trace('TIMER_CLEAR',tostring(id)) end
        function pumpTimers()
            local guard=0
            while true do
                guard=guard+1;assert(guard<10000,'timer pump runaway')
                local chosen=nil
                for id,timer in pairs(hostTimers) do
                    if timer.due<=hostNow+0.0000001 and (chosen==nil or timer.due<chosen.due or (timer.due==chosen.due and id<chosen.id)) then chosen=timer end
                end
                if chosen==nil then return end
                local id=chosen.id
                if not chosen.repeatTimer then hostTimers[id]=nil end
                trace('TIMER_FIRE',tostring(id));chosen.callback()
                if chosen.repeatTimer and hostTimers[id]==chosen then chosen.due=chosen.due+chosen.interval end
            end
        end

        _UILogic={SetSiblingIndex=function() end}
        _UIPresentationWidgetMotionLogic={Cancel=function() end}
        _PlacementCombatDragLogic={Reset=function() end,Drag=nil}
        _DamageNumberPresenterLogic={
            TraceEnabled=false,CancelParent=function() end,
            ResolveOutcome=function(_,cue) return cue.critical and 'CRITICAL' or 'NORMAL' end,
            PlayAt=function() return false end,PlayHealAt=function() return false end,PlayOutcomeText=function() return false end,
        }
        _ScreenShakePresenterLogic={ResolveHitShakeKey=function() return '' end,PlayLocalGated=function() end}
        _UIFloatingIconFxLogic={CancelOwner=function() end,PlayDrop=function() end}
        _AudioCueLogic={Play=function(_,key) trace('AUDIO',key) end}
        _ResourceService={PreloadAsync=function(_,rows,callback) callback() end}
        _GrowthItemCatalogLogic={GetSnapshot=function() return {} end,ItemIconRuid=function() return '' end}
        _ManualExplorationPresentationCatalogLogic={GetRecoveredResourcePresentation=function() return nil end}
        _PresentationAssetCatalogLogic={GetRuid=function() return '' end,GetEquipmentVisual=function() return nil end,GetMonsterVisual=function() return {} end,GetSkillVisual=function() return nil end}
        _UniqueSkillEvolutionCatalogLogic={GetPresentation=function() return nil end}
        _SkillSourceCatalogLogic={GetFirstJobPresentation=function(_,skillId)
            if skillId=='HOST_MANA' then
                return {name='Host Mana',sourceKind='ACTIVE',coreAction='swingO1',
                    projectileRuid='',hitRuid='',casterRuid='',casterScale=1,casterForwardRatio=0,casterOriginX=0}
            end
            return nil
        end}
        _ExpeditionReplayCueSupportLogic={PlayMonsterSfx=function() end}
        _PartyStatusHudSinkLogic={
            EnterManualReplay=function() end,ClearCombatStatuses=function() end,
            ApplyReplayStatusCue=function() end,ApplyReplayHpCue=function() end,
        }
        _PartyStatusHudUILogic={Owner='',ScreenRoot=newEntity('hud'),PlayerPartyRoot=newEntity('partyHud')}
        _AvatarAppearanceUILogic={Apply=function() end}
        _AvatarMotionPresenterLogic={
            PlayBodyActionState=function() return true end,
            PlayCustomAction=function() return true end,
        }
        _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end,ShouldLogHotPath=function() return false end}
        _PlacementCombatManaLogic={MaxMp=100}
        _PlacementCombatGridLogic={CellCount=56}
        function _PlacementCombatGridLogic:Cell(index) return Vector2((index-28)*34,math.floor((index-1)/8)*28) end
        function _PlacementCombatGridLogic:IsReserved(index) return false end
        function _PlacementCombatGridLogic:DefaultCell(team,index) return team=='PARTY' and (18+index) or (37+index) end
        _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
        _ExpeditionPresentationRuleCatalogLogic={}
        function _ExpeditionPresentationRuleCatalogLogic:GetNumber(key)
            if key=='REPLAY_TICK_SECONDS' then return 0.05 end
            if key=='REPLAY_SPEED_NORMAL' then return 1 end
            if key=='HIT_RETURN_SECONDS' then return 0.12 end
            return 1
        end
        function _ExpeditionPresentationRuleCatalogLogic:IsReplaySpeedSupported(value) return value==0.5 or value==1 or value==2 end

        local p=_PlacementCombatPresenterLogic
        p.BoardPath='/host/board';p.DropRoot=newEntity('dropRoot');p.DropTemplate=newEntity('dropTemplate');p.OutcomePanel=newEntity('outcome')
        p.CellMoveSeconds=0.25;p.CasterEffectHeightRatio=0
        local f=_ExpeditionPresentationUILogic
        f.PlacementGuardianAvatar=newEntity('guardian');f.PlacementScoutAvatar=newEntity('scout');f.PlacementMageAvatar=newEntity('mage')
        f.BattlePanel=newEntity('battle');f.MainWindow=newEntity('main');f.NodeScreen=newEntity('node');f.Backdrop=newEntity('backdrop');f.BackdropForest=newEntity('forest')
        f.PostCombatTransitionSeconds=2;f.PostCombatTransitionTimerId=0;f.SelectedPlacementUnit=1
        f.GuardianPlacementCell=19;f.ScoutPlacementCell=27;f.MagePlacementCell=35
        function f:SetScreen(screen) self.HostScreen=screen end -- UI routing port only; completion stays authored.

        _ManualCombatOutcomePresenterLogic={ArmReturn=function() trace('ARM_RETURN','') end}
        _ManualRewardSummaryHandoffLogic={PresentStaged=function() return false end}

        local manualView={SessionActive=true,RequestPhase='IDLE',RequestDeadline=0,RequestTimeoutSeconds=10,
            PendingRequestId='',ScreenRoot=newEntity('manualRoot'),Run={runId='auto:host',version=2,pendingBattleId=hostBattleId}}
        function manualView:GetBridge() return {Entity={}} end
        _ManualExplorationMapGraphPresenterLogic:RegisterView('host',manualView)
        _ManualExplorationMapGraphPresenterLogic:RegisterView('default',manualView)

        local live=_LiveAutoExplorationUILogic
        live.JobId='auto:host';live.SquadId='S01';live.PlayingBattleId=hostBattleId
        live.DeferredAcknowledgement='';live.DeferredTakeover=false;live.TakeoverRequested=false
        _SupportDiagnosticLogic={BeginRequest=function() return {} end}
        local guid=0
        _UtilLogic.ElapsedSeconds=0
        _UtilLogic.NewGuid=function() guid=guid+1;return 'host-guid-'..guid end
        _GameRequestBridgeExplorationLogic={RequestManualCommand=function(_,bridge,jobId,command,payload,version,diag)
            local decoded=_HttpService:JSONDecode(payload)
            hostAck={at=hostNow,jobId=jobId,command=command,battleId=decoded.battleId,version=version}
            trace('ACK_REQUEST',command..':'..tostring(decoded.battleId))
        end}

        _UIScreenStateLogic={CurrentScreen='NODE'}
        function _UIScreenStateLogic:Navigate(action,payload)
            trace('NAVIGATE',action)
            if action=='RESUME_MANUAL' then
                self.CurrentScreen='MANUAL_DUNGEON'
                _ManualExplorationMapGraphPresenterLogic:SupportResumeAfterReplay('default')
            end
        end

        _UIPresentationEventBusLogic={}
        function _UIPresentationEventBusLogic:DecodePresentationEnvelope(topic,action,payload,kind)
            local ok,value=pcall(function() return _HttpService:JSONDecode(payload or '') end)
            if not ok then return nil end
            return value
        end
        function _UIPresentationEventBusLogic:Replay(action,payload)
            trace('REPLAY_EVENT',action)
            _ExpeditionCombatSessionOrchestratorLogic:HandleReplayPresentationEvent(_ExpeditionPresentationUILogic,
                {Topic='REPLAY',Action=action,PayloadJson=payload})
        end

        -- Enter through the real owner claim and StartReplay methods.
        f:PrepareReplayOwner('MANUAL')
        _CombatReplayDirectorLogic:StartReplay(_HttpService:JSONEncode({replay=hostReplay}))

        function hostTimingSnapshot()
            local started,ready,pending=0,0,0
            for _,job in pairs(_PlacementCombatPresenterLogic.ImpactJobs or {}) do
                pending=pending+1
                if job.started then started=started+1 end
                if job.ready then ready=ready+1 end
            end
            local first=_PlacementCombatPresenterLogic.Units~=nil and _PlacementCombatPresenterLogic.Units.FIRST or nil
            return {impactPending=pending,impactStarted=started,impactReady=ready,
                firstMotion=first~=nil and (first.motionKind or '') or '',
                pendingEnd=_PlacementCombatPresenterLogic.PendingEnd~=nil,
                outroStarted=_PlacementCombatPresenterLogic.OutroStarted==true,
                outroFinished=_PlacementCombatPresenterLogic.OutroFinished==true}
        end
    ''')

    # Drive the engine-facing update/timer ports. We intentionally emit no native
    # avatar/sprite completion events; source fallbacks must resolve unknown motion.
    steps = int(math.ceil(max_seconds / frame_seconds))
    observed = {
        "impactFirstPendingMs": None,
        "impactFirstStartedMs": None,
        "impactFirstReadyMs": None,
        "motionFirstSeenMs": None,
        "motionClearedAfterSeenMs": None,
        "pendingEndFirstSeenMs": None,
        "outroStartedMs": None,
        "outroFinishedMs": None,
    }
    motion_seen = False
    for _ in range(steps):
        if g.hostAck is not None:
            break
        g.hostNow = float(g.hostNow) + frame_seconds
        g._UtilLogic.ElapsedSeconds = float(g.hostNow)
        g._CombatReplayDirectorLogic.OnUpdate(g._CombatReplayDirectorLogic, frame_seconds)
        g._PlacementCombatPresenterLogic.OnUpdate(g._PlacementCombatPresenterLogic, frame_seconds)
        g.pumpTimers()
        snap = _lua_json(lua, g.hostTimingSnapshot())
        now_ms = int(round(float(g.hostNow) * 1000))
        if snap["impactPending"] > 0 and observed["impactFirstPendingMs"] is None:
            observed["impactFirstPendingMs"] = now_ms
        if snap["impactStarted"] > 0 and observed["impactFirstStartedMs"] is None:
            observed["impactFirstStartedMs"] = now_ms
        if snap["impactReady"] > 0 and observed["impactFirstReadyMs"] is None:
            observed["impactFirstReadyMs"] = now_ms
        if snap["firstMotion"]:
            motion_seen = True
            if observed["motionFirstSeenMs"] is None:
                observed["motionFirstSeenMs"] = now_ms
        elif motion_seen and observed["motionClearedAfterSeenMs"] is None:
            observed["motionClearedAfterSeenMs"] = now_ms
        if snap["pendingEnd"] and observed["pendingEndFirstSeenMs"] is None:
            observed["pendingEndFirstSeenMs"] = now_ms
        if snap["outroStarted"] and observed["outroStartedMs"] is None:
            observed["outroStartedMs"] = now_ms
        if snap["outroFinished"] and observed["outroFinishedMs"] is None:
            observed["outroFinishedMs"] = now_ms
    if g.hostAck is None:
        state = _lua_json(lua, lua.table_from({
            "hostNow": g.hostNow,
            "directorReplayActive": g._CombatReplayDirectorLogic.ReplayData is not None,
            "outroStarted": g._PlacementCombatPresenterLogic.OutroStarted,
            "outroFinished": g._PlacementCombatPresenterLogic.OutroFinished,
            "pendingEnd": g._PlacementCombatPresenterLogic.PendingEnd is not None,
        }))
        raise AssertionError("authored host completion did not reach ACK: " + json.dumps(state, sort_keys=True))

    ack = _lua_json(lua, g.hostAck)
    trace = _lua_json(lua, g.hostTrace)
    if ack.get("command") != "AUTO_ACK_REPLAY" or ack.get("battleId") != battle_id:
        raise AssertionError("authored completion requested wrong ACK")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from source_timing_driver import combat_presentation_floor_ms
    fastest_floor = combat_presentation_floor_ms(replay)
    return {
        "schemaVersion": 1,
        "model": "FALLBACK_SOURCE_TIMED_HOST_MODEL",
        "nativeCadencePass": False,
        "normalCadenceClaim": False,
        "suppliedReplay": {
            "simRuleVersion": replay.get("simRuleVersion"),
            "winner": replay.get("winner"),
            "endTick": replay.get("endTick"),
            "stepSeconds": replay.get("stepSeconds"),
            "cueCount": len(replay.get("cues") or []),
        },
        "completion": {
            "ackRequestedAtElapsedMs": int(round(float(ack["at"]) * 1000)),
            "battleId": ack["battleId"],
            "command": ack["command"],
        },
        "fastestSourceFloor": fastest_floor,
        "fallbackObservations": observed,
        "hostPorts": {
            "frameSeconds": frame_seconds,
            "timerRepeatStartDelaySemantics": "callback becomes due after startDelaySeconds; zero is due immediately on next host pump",
            "nativeActionStateEventsEmitted": int(g.hostNativeActionEvents),
            "nativeSpriteEndEventsEmitted": int(g.hostNativeSpriteEndEvents),
            "unknownMotionPolicy": "no native completion event; authored UpdateMotion/UpdateImpacts fallback owns completion",
        },
        "trace": trace,
    }


def source_timing_terminal_provider(request: dict[str, Any]) -> dict[str, Any]:
    """Adapter for SourceTimingDriver's legal battle-terminal observation hook."""
    replay = request.get("replay")
    battle_id = str(request.get("battleId") or "")
    response = request.get("responseClock") or {}
    if not isinstance(replay, dict) or not battle_id:
        raise ValueError("host terminal provider requires actual replay and battle id")
    if type(response.get("utcMs")) not in (int, float) or type(response.get("elapsedMs")) not in (int, float):
        raise ValueError("host terminal provider requires exact response clocks")
    result = run_supplied_replay(replay, battle_id=battle_id)
    duration_ms = int(result["completion"]["ackRequestedAtElapsedMs"])
    return {
        "observedTerminal": True,
        "observationKind": "FALLBACK_SOURCE_TIMED_HOST_MODEL",
        "provenance": (
            "FALLBACK_SOURCE_TIMED_HOST_MODEL: authored StartReplay/INTRO/ticks/impact-death-drain/"
            "outro/post-timer/RESUME_MANUAL/LiveAuto.Resume->Send; native animation end events withheld"
        ),
        "completedUtcMs": float(response["utcMs"]) + duration_ms,
        "completedElapsedMs": float(response["elapsedMs"]) + duration_ms,
        "hostCompletionDurationMs": duration_ms,
        "nativeCadencePass": False,
        "fastestSourceFloor": result["fastestSourceFloor"],
        "fallbackObservations": result["fallbackObservations"],
    }


if __name__ == "__main__":
    replay_path = Path(__file__).with_name("authored_supplied_replay.json")
    if not replay_path.exists():
        from credit_exploration_cycle_probe import produce_replays
        produced = produce_replays(120, 1)[0]
        replay_path.write_text(json.dumps(produced, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
    supplied = json.loads(replay_path.read_text(encoding="utf-8"))
    output = run_supplied_replay(supplied)
    basic_result = Path(__file__).with_name("combat_source_timed_host_basic_result.json")
    basic_result.write_text(json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")

    mana_path = Path(__file__).with_name("authored_supplied_mana_replay.json")
    if not mana_path.exists():
        mana_path.write_text(json.dumps(produce_authored_mana_replay(), ensure_ascii=False,
                                        sort_keys=True, indent=2), encoding="utf-8")
    mana = json.loads(mana_path.read_text(encoding="utf-8"))
    mana_output = run_supplied_replay(mana, battle_id="auto:host:mana:1")
    mana_result = Path(__file__).with_name("combat_source_timed_host_impact_result.json")
    mana_result.write_text(json.dumps(mana_output, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": True,
        "model": "FALLBACK_SOURCE_TIMED_HOST_MODEL",
        "basic": {"ackMs": output["completion"]["ackRequestedAtElapsedMs"],
                  "cueCount": output["suppliedReplay"]["cueCount"]},
        "impact": {"ackMs": mana_output["completion"]["ackRequestedAtElapsedMs"],
                   "cueCount": mana_output["suppliedReplay"]["cueCount"],
                   "hasManaSkill": any(row.get("type") == "MANA_SKILL" for row in mana.get("cues", []))},
        "nativeCadencePass": False,
    }, ensure_ascii=False, sort_keys=True, indent=2))
