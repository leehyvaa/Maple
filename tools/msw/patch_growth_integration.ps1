$ErrorActionPreference = 'Stop'
$utf8 = [Text.UTF8Encoding]::new($false)
function Replace-Once([string]$path,[string]$pattern,[string]$replacement) {
    $text=[IO.File]::ReadAllText($path,[Text.Encoding]::UTF8)
    $rx=[Text.RegularExpressions.Regex]::new($pattern,[Text.RegularExpressions.RegexOptions]::Singleline)
    if($rx.Matches($text).Count -ne 1){throw "Expected one match: $path"}
    [IO.File]::WriteAllText($path,$rx.Replace($text,$replacement,1),$utf8)
}
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$bridge=Join-Path $root 'RootDesk/MyDesk/GameRequestBridgeComponent.mlua'
$ui=Join-Path $root 'RootDesk/MyDesk/M2ManagementUILogic.mlua'

Replace-Once $bridge '@ExecSpace\("ServerOnly"\)\s*method table BuildOwnedPublicSnapshot' @'
@ExecSpace("Server")
	method void RequestSetCustomGrowthPolicy(string characterId, string policyJson, integer expectedVersion, string clientActionId)
		local userId = senderUserId
		local authCode = self:ValidateCaller(userId, clientActionId, true)
		if authCode ~= "OK" then self:ReceiveM1Result("SetCustomGrowthPolicy", false, authCode, "", "", expectedVersion, userId) return end
		local component = self.Entity:GetComponent("script.CharacterDataComponent")
		local data = component:GetData()
		if data.dataVersion ~= expectedVersion then self:ReceiveM1Result("SetCustomGrowthPolicy", false, "VERSION_CONFLICT", "", "", data.dataVersion, userId) return end
		local character = component:FindCharacter(characterId)
		if character == nil then self:ReceiveM1Result("SetCustomGrowthPolicy", false, "CHARACTER_NOT_FOUND", "", "", data.dataVersion, userId) return end
		local decoded = _HttpService:JSONDecode(policyJson)
		local oldPolicy = character.growthPolicy
		character.growthPolicy = { kind = "CUSTOM", primary = decoded.primary or {}, secondary = decoded.secondary or {} }
		if _M2GrowthLogic:ResolvePolicy(character, "CUSTOM") == nil then
			character.growthPolicy = oldPolicy
			self:ReceiveM1Result("SetCustomGrowthPolicy", false, "POLICY_INVALID", "", "", data.dataVersion, userId)
			return
		end
		data.dataVersion += 1
		data.lastActionId = clientActionId
		component.PayloadJson = _HttpService:JSONEncode(data)
		local manager = self.Entity:GetComponent("script.PlayerDBManagerComponent")
		manager:MarkDirty()
		self:ReceiveM1Result("SetCustomGrowthPolicy", true, "OK", "", manager:BuildClientSnapshotJson(), data.dataVersion, userId)
	end

	@ExecSpace("Server")
	method void RequestResolveLevelUp(string characterId, string offerId, string policyKind, string clientActionId)
		local userId = senderUserId
		local authCode = self:ValidateCaller(userId, clientActionId, true)
		if authCode ~= "OK" then self:ReceiveM1Result("ResolveLevelUp", false, authCode, "", "", 0, userId) return end
		local component = self.Entity:GetComponent("script.CharacterDataComponent")
		local character = component:FindCharacter(characterId)
		if character == nil then self:ReceiveM1Result("ResolveLevelUp", false, "CHARACTER_NOT_FOUND", "", "", 0, userId) return end
		local lifecycle = self.Entity:GetComponent("script.PendingJobComponent"):EnsureLifecycle()
		local seed = DateTime.UtcNow.Elapsed + character.level * 7919
		local result = _M2GrowthLogic:ResolvePendingOffer(character, lifecycle, offerId, policyKind, seed)
		if result.ok and not result.duplicate then
			local data = component:GetData()
			data.dataVersion += 1
			component.PayloadJson = _HttpService:JSONEncode(data)
			self.Entity:GetComponent("script.PlayerDBManagerComponent"):MarkDirty()
		end
		local manager = self.Entity:GetComponent("script.PlayerDBManagerComponent")
		self:ReceiveM1Result("ResolveLevelUp", result.ok, result.code, "", manager:BuildClientSnapshotJson(), 0, userId)
	end

	@ExecSpace("ServerOnly")
	method table BuildOwnedPublicSnapshot
'@

Replace-Once $ui 'elseif self\.Bridge\.LastOperation == "EquipItem" or self\.Bridge\.LastOperation == "UnequipItem" or self\.Bridge\.LastOperation == "SetGrowthPolicy" then' 'elseif self.Bridge.LastOperation == "EquipItem" or self.Bridge.LastOperation == "UnequipItem" or self.Bridge.LastOperation == "SetGrowthPolicy" or self.Bridge.LastOperation == "SetCustomGrowthPolicy" or self.Bridge.LastOperation == "ResolveLevelUp" then'

Replace-Once $ui 'self\.GrowthText\.Text = "현재 성장방침: " \.\. tostring\(character\.growthPolicy\.kind\)\s*\.\. "\\n레벨업 시 6대 능력치를 균형 있게 분배합니다\."' @'
local pendingCount = character.pendingLevelUps ~= nil and character.pendingLevelUps.count or 0
		self.GrowthText.Text = "현재 성장방침: " .. tostring(character.growthPolicy.kind)
			.. "\n미확정 레벨업: " .. tostring(pendingCount)
			.. (pendingCount > 0 and "\n버튼을 누르면 현재 방침으로 다음 성장을 확정합니다." or "\n탐험 정산에서 레벨업 기회를 획득합니다.")
'@

Replace-Once $ui '@ExecSpace\("ClientOnly"\)\s*method void CycleGrowthPolicy\(\).*?\s*end\s*\n\s*@ExecSpace\("ClientOnly"\)\s*method void OnEndPlay' @'
@ExecSpace("ClientOnly")
	method void CycleGrowthPolicy()
		if self.Bridge == nil or self.Snapshot == nil then return end
		local character = self:FindCharacter()
		if character == nil then return end
		if character.pendingLevelUps ~= nil and character.pendingLevelUps.count > 0 then
			local offerId = ""
			for id, offer in pairs(character.pendingLevelUps.offersById) do if id ~= "schemaVersion" and offer.state == "PENDING" then offerId = id break end end
			if offerId ~= "" then
				self.StatusText.Text = "레벨업 성장 결과 확정 중"
				self.Bridge:RequestResolveLevelUp(self.SelectedCharacterId, offerId, character.growthPolicy.kind, "m2-ui-levelup-" .. _UtilLogic:NewGuid())
				return
			end
		end
		local nextPolicy = "OFFENSE"
		if character.growthPolicy.kind == "OFFENSE" then nextPolicy = "SURVIVAL"
		elseif character.growthPolicy.kind == "SURVIVAL" then nextPolicy = "EXPLORATION"
		elseif character.growthPolicy.kind == "EXPLORATION" then nextPolicy = "FARMING"
		elseif character.growthPolicy.kind == "FARMING" then nextPolicy = "BALANCED" end
		self.StatusText.Text = "성장방침 변경 요청 중"
		self.Bridge:RequestSetGrowthPolicy(self.SelectedCharacterId, nextPolicy,
			self.Snapshot.characterDataVersion, "m2-ui-policy-" .. _UtilLogic:NewGuid())
	end

	@ExecSpace("ClientOnly")
	method void OnEndPlay
'@
Write-Output 'GROWTH_INTEGRATION_OK'
