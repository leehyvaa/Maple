-- Run in client after Navigate("OPEN_MANUAL", "") has completed with
-- TRANSITION_DONE ... MODAL/MANUAL_DUNGEON. Uses a temporary prefab clone;
-- never replaces the active player's run or issues a game command.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL"
    and _UIScreenStateLogic.CurrentScreen == "MANUAL_DUNGEON", "manual screen ownership required")
local template = _ManualExplorationUILogic.NodePrefab
assert(isvalid(template), "node prefab missing")
local qa = template:Clone("QA_BOSS_NODE_MARKER")
assert(isvalid(qa), "node clone failed")
qa.Enable = true
local ok, failure = pcall(function()
    local manual = { graph = { graphId = "qa_boss_marker", bossNodeId = "B", hiddenBossNodeId = "",
        activeNodes = { A = true, B = true, C = true }, adjacency = { A = { "B" }, B = { "A" }, C = {} },
        nodeLayout = { A = { nodeType = "START", x = 0, y = 0 },
            B = { nodeType = "UNKNOWN", x = 100, y = 0 }, C = { nodeType = "REST", x = 0, y = 100 } },
        presentationNodes = { { nodeId = "B", presentationKey = "B" } }, edgeOrder = {} },
        environment = { bossHealth = { hpPercent = 80, defeated = false, engaged = true }, erodedNodes = {} } }
    local party = { nodeId = "A", visited = { A = true }, discoveredNodeTypes = { A = "START" } }
    local policy = _ManualExplorationMapViewPolicyLogic
    local presenter = _ManualExplorationMapPresenterLogic
    local dto = policy:BuildNodeDTOs(manual, party, {})[1]
    assert(dto.bossVisible and dto.bossEngaged and not dto.canMove, "closed adjacent edge must still reveal boss")
    presenter:ApplyBossNodeMarker(qa, dto)
    local marker = qa:GetChildByName("BossMarker")
    local portrait = marker:GetChildByName("Portrait")
    local badge = marker:GetChildByName("CombatBadge")
    assert(marker.Enable and portrait.Enable and badge.Enable, "boss image and badge must be enabled")
    local ruid = portrait.SpriteGUIRendererComponent.ImageRUID.DataId
    assert(ruid ~= nil and ruid ~= "", "boss image asset missing")
    assert(badge.TextGUIRendererComponent.Text == _PresentationCopyCatalogLogic:Text("ui.manual.boss.engaged")
        and badge.TextGUIRendererComponent.Text ~= "ui.manual.boss.engaged", "combat label missing")
    log("CHK BOSS_MARKER adjacent=true moveBlocked=true portrait=true badge=true ruid=" .. tostring(ruid)
        .. " text=" .. tostring(badge.TextGUIRendererComponent.Text))
    local before = _ManualExplorationMapGraphPresenterLogic:BuildGraphRenderSignature(manual, party, {})
    manual.environment.bossHealth.engaged = false
    local after = _ManualExplorationMapGraphPresenterLogic:BuildGraphRenderSignature(manual, party, {})
    assert(before ~= after, "combat end must repaint without an HP change")
    dto = policy:BuildNodeDTOs(manual, party, {})[1]
    presenter:ApplyBossNodeMarker(qa, dto)
    assert(not badge.Enable and badge.TextGUIRendererComponent.Text == "", "idle badge must clear")
    log("CHK BOSS_MARKER combatEndBadge=false cacheInvalidated=true")
    party.nodeId = "C"
    presenter:ApplyBossNodeMarker(qa, policy:BuildNodeDTOs(manual, party, {})[1])
    assert(not marker.Enable and not badge.Enable, "distant boss must not remain in pooled marker")
    log("CHK BOSS_MARKER distantPortrait=false")
end)
qa:Destroy()
assert(ok, tostring(failure))
log("CHK BOSS_MARKER CLIENT_PASS temporaryCloneDestroyed=true")
