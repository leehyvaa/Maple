# Mission: World Notification One-Shot Popup Review & Fix

## 1. Problem Description (문제 현상)
던전 탐험 도중 테마 채집 이벤트(`evt_luminous_bloom_*`)에서 [채집한다]를 선택하여 일반 보스가 강화 보스로 전이될 때, 전역 브로드캐스트(`BroadcastWorldNotification`)를 통해 `"어디선가 분노한 울음소리가 들립니다."` (`event.empowered_boss.roar`) 알림이 발생합니다.

그러나 현재 구현에서는 플레이어가 노드를 이동할 때마다(또는 맵이 다시 렌더링될 때마다) 팝업을 확인하고 닫았음에도 불구하고 해당 알림 팝업이 매번 다시 뜹니다.

### 기획 요구사항
- 전역 월드 알림(강화 보스 포효, 히든 보스 봉인 해제 등)은 이벤트가 활성화된 시점에 **단 1회(One-Shot)**만 팝업으로 표출되어야 합니다.
- 팝업을 닫은 이후에는 노드를 이동하거나, 인벤토리를 열고 닫거나, 조우 씬에서 복귀하거나, 화면을 다시 렌더링하더라도 동일한 알림이 다시 뜨지 않아야 합니다.
- 동일 런(`runId`), 동일 턴/사건(`turn`), 동일 키(`localeKey`)에 대한 명확한 소비 및 중복 방지 상태 추적이 이루어져야 합니다.

---

## 2. Code Context & Investigation (현재 코드 상태)

### 1) 서버 이벤트 발생 (`DungeonEventLogic.mlua`)
```lua
	@ExecSpace("ServerOnly")
	method void BroadcastWorldNotification(table run, string localeKey)
		if run == nil or localeKey == nil or localeKey == "" then return end
		local parties = run.parties or (run.manual ~= nil and run.manual.parties or nil)
		local partyOrder = run.partyOrder or (run.manual ~= nil and run.manual.partyOrder or nil)
		local turn = run.turn or (run.manual ~= nil and run.manual.turn or 0)
		if parties ~= nil and partyOrder ~= nil then
			for _, partyId in ipairs(partyOrder) do
				local target = parties[partyId]
				if target ~= nil then
					target.pendingWorldNotificationLocaleKey = localeKey
					target.pendingWorldNotificationTurn = turn
				end
			end
		end
		log("DE-EVENT BROADCAST_NOTIFICATION key=" .. tostring(localeKey) .. " turn=" .. tostring(turn))
	end
```

### 2) 서버 DTO 투영 (`PlayerRunStateComponent.mlua`)
```lua
	@ExecSpace("ServerOnly")
	method table ProjectClientPlayerParty(table manual, table party)
		...
		return {
			...
			pendingWorldNotificationLocaleKey = party.pendingWorldNotificationLocaleKey or "",
			pendingWorldNotificationTurn = party.pendingWorldNotificationTurn or 0
		}
	end
```

### 3) 클라이언트 맵 프레젠터 (`ManualExplorationMapGraphPresenterLogic.mlua`)
```lua
	@ExecSpace("ClientOnly")
	method void SupportRenderMapPresentation(ManualExplorationUILogic viewIn, table playerParty)
		...
		-- Exploration notices are enqueued in FIFO admission order
		self:SupportPresentClosureWarningPopup(view)
		self:SupportPresentCollapseActivePopup(view)
		self:SupportPresentEarthquakePopup(view)
		self:SupportPresentWorldNotificationPopup(view)
		...
	end

	@ExecSpace("ClientOnly")
	method void SupportPresentWorldNotificationPopup(ManualExplorationUILogic viewIn)
		local view = viewIn
		if view == nil or view.Manual == nil then return end
		local playerParty = view:GetPlayerParty()
		if playerParty == nil then return end
		local localeKey = playerParty.pendingWorldNotificationLocaleKey or ""
		local notifTurn = playerParty.pendingWorldNotificationTurn or 0
		if localeKey == "" or notifTurn <= 0 then return end
		if view.SessionActive ~= true or not isvalid(view.ScreenRoot) or view.ScreenRoot.Enable ~= true then return end
		local runId = tostring((view.Run ~= nil and view.Run.runId) or view.Manual.runId or view.Manual.id or "")
		local dedupKey = "WORLD_NOTIF:" .. runId .. ":" .. tostring(notifTurn) .. ":" .. localeKey
		_NoticePopupLogic:ShowNotice({
			message = _PresentationCopyCatalogLogic:Text(localeKey),
			reason = "WORLD_NOTIFICATION",
			dedupKey = dedupKey,
			priority = 1,
			resetPolicy = "DROP"
		})
	end
```

### 4) 기존 유사 팝업들의 1회성 소비 패턴 참고 (`ManualExplorationMapGraphPresenterLogic.mlua`)
- **ClosureWarningPopup**:
  ```lua
  if runId ~= "" and view.ClosureWarningPopupRunId ~= runId then
      view.ClosureWarningPopupRunId = runId
      view.ClosureWarningPopupShown = false
  end
  if view.ClosureWarningPopupShown == true then return end
  ...
  view.ClosureWarningPopupShown = true
  ```
- **CollapseActivePopup**:
  ```lua
  if runId ~= "" and view.CollapseActivePopupRunId ~= runId then
      view.CollapseActivePopupRunId = runId
      view.CollapseActivePopupShown = false
  end
  if view.CollapseActivePopupShown == true then return end
  ...
  view.CollapseActivePopupShown = true
  ```
- **EarthquakePopup**:
  ```lua
  if runId ~= "" and view.EarthquakePopupRunId ~= runId then
      view.EarthquakePopupRunId = runId
      view.EarthquakePopupCycleShown = 0
  end
  if cycle <= view.EarthquakePopupCycleShown then return end
  ...
  view.EarthquakePopupCycleShown = cycle
  ```

---

## 3. Review Questions & Output Requirements (검토 요청 사항)

1. **근본 원인 분석**:
   - `SupportPresentWorldNotificationPopup`에서 노드 이동 시 매번 팝업이 다시 뜨는 원인을 규명해주세요 (클라이언트 `view` 상태 추적 부재, `NoticePopupLogic` 생명주기와의 상호작용 등).
2. **클라이언트 및 서버 측 최적 수정 방안**:
   - 클라이언트(`ManualExplorationMapGraphPresenterLogic.mlua` / `ManualExplorationUILogic` 프로퍼티)에서 `(runId, turn, localeKey)`를 바탕으로 정확히 단 1회만 팝업을 Enqueue하고 재표출을 차단하는 안정적인 메커니즘을 설계해주세요.
   - 필요 시 서버(`PlayerRunStateComponent.mlua` / `DungeonEventLogic.mlua`)에서 턴 진행 시의 소비/초기화 방안이나 DTO 계약을 보완할 부분이 있는지 검토해주세요.
3. **구체적인 코드 변경 사항 (Diff)**:
   - `ManualExplorationMapGraphPresenterLogic.mlua` 및 관련 파일의 수정 코드를 명확하게 제시해주세요.
4. **문서 및 상태머신 정합성 검토**:
   - `Docs/StateMachine_Matrix.md`의 Notice Popup Queue 또는 Empowered Boss 상태 머신에 반영해야 할 사항이 있는지 검토해주세요.
