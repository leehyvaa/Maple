$ErrorActionPreference='Stop'
$utf8=[Text.UTF8Encoding]::new($false)
function Replace-Once([string]$path,[string]$pattern,[string]$replacement){
 $text=[IO.File]::ReadAllText($path,[Text.Encoding]::UTF8)
 $rx=[regex]::new($pattern,[Text.RegularExpressions.RegexOptions]::Singleline)
 if($rx.Matches($text).Count -ne 1){throw "Expected one match: $path"}
 [IO.File]::WriteAllText($path,$rx.Replace($text,$replacement,1),$utf8)
}
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$bridge=Join-Path $root 'RootDesk/MyDesk/GameRequestBridgeComponent.mlua'
$management=Join-Path $root 'RootDesk/MyDesk/M2ManagementUILogic.mlua'
$coordinator=Join-Path $root 'RootDesk/MyDesk/M2UIScreenCoordinatorLogic.mlua'

Replace-Once $bridge '@ExecSpace\("ServerOnly"\)\s*method table BuildOwnedPublicSnapshot' @'
@ExecSpace("Server")
	method void RequestResolveSkillChoice(string characterId, string offerId, string selectedSkillId, string replaceSlot, boolean fragmentOther, string clientActionId)
		local userId = senderUserId
		local authCode = self:ValidateCaller(userId, clientActionId, true)
		if authCode ~= "OK" then self:ReceiveM1Result("ResolveSkillChoice", false, authCode, "", "", 0, userId) return end
		local component = self.Entity:GetComponent("script.CharacterDataComponent")
		local data = component:GetData()
		data.appliedOps = data.appliedOps or { schemaVersion = 1 }
		if data.appliedOps[clientActionId] == true then
			self:ReceiveM1Result("ResolveSkillChoice", true, "OK", "", self.Entity:GetComponent("script.PlayerDBManagerComponent"):BuildClientSnapshotJson(), data.dataVersion, userId)
			return
		end
		local character = component:FindCharacter(characterId)
		if character == nil then self:ReceiveM1Result("ResolveSkillChoice", false, "CHARACTER_NOT_FOUND", "", "", data.dataVersion, userId) return end
		local result = _M2GrowthChoiceLogic:ResolveSkillChoice(character, offerId, selectedSkillId, replaceSlot, fragmentOther)
		if result.ok and not result.duplicate then
			data.appliedOps[clientActionId] = true
			data.dataVersion += 1
			component.PayloadJson = _HttpService:JSONEncode(data)
			self.Entity:GetComponent("script.PlayerDBManagerComponent"):MarkDirty()
		end
		local manager = self.Entity:GetComponent("script.PlayerDBManagerComponent")
		self:ReceiveM1Result("ResolveSkillChoice", result.ok, result.code, "", manager:BuildClientSnapshotJson(), data.dataVersion, userId)
	end

	@ExecSpace("ServerOnly")
	method table BuildOwnedPublicSnapshot
'@

Replace-Once $management 'if character\.pendingLevelUps ~= nil and character\.pendingLevelUps\.count > 0 then\s*local offerId = ""\s*for id, offer in pairs\(character\.pendingLevelUps\.offersById\) do if id ~= "schemaVersion" and offer\.state == "PENDING" then offerId = id break end end\s*if offerId ~= "" then' @'
if character.pendingLevelUps ~= nil and character.pendingLevelUps.count > 0 then
			local offerId = ""
			for id, offer in pairs(character.pendingLevelUps.offersById) do
				if id ~= "schemaVersion" and offer.state == "SKILL_CHOICE" then
					self.ScreenRoot.Enable = false
					_M2SkillChoiceUILogic:Open(self.SelectedCharacterId, id, offer.result.generalSkillId or "", offer.result.inheritedSkillId or "")
					return
				end
				if id ~= "schemaVersion" and offer.state == "PENDING" then offerId = id end
			end
			if offerId ~= "" then
'@

Replace-Once $coordinator 'self:SetEnabled\("/ui/M2LifecycleUI/ScreenRoot", false\)' @'
self:SetEnabled("/ui/M2LifecycleUI/ScreenRoot", false)
		self:SetEnabled("/ui/M2SkillChoiceUI/ScreenRoot", false)
'@
Write-Output 'SKILL_CHOICE_INTEGRATION_OK'
