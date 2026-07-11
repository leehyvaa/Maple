$ErrorActionPreference = 'Stop'
$utf8 = [Text.UTF8Encoding]::new($false)

function Replace-Once([string]$path, [string]$pattern, [string]$replacement) {
    $text = [IO.File]::ReadAllText($path, [Text.Encoding]::UTF8)
    $regex = [Text.RegularExpressions.Regex]::new($pattern, [Text.RegularExpressions.RegexOptions]::Singleline)
    if ($regex.Matches($text).Count -ne 1) {
        throw "Expected one match in $path for $pattern"
    }
    [IO.File]::WriteAllText($path, $regex.Replace($text, $replacement, 1), $utf8)
}

$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$pending = Join-Path $root 'RootDesk/MyDesk/PendingJobComponent.mlua'
$bridge = Join-Path $root 'RootDesk/MyDesk/GameRequestBridgeComponent.mlua'
$db = Join-Path $root 'RootDesk/MyDesk/PlayerDBManagerComponent.mlua'
$schema = Join-Path $root 'RootDesk/MyDesk/M2CoreSchemaLogic.mlua'

Replace-Once $schema 'Resources = 2,' 'Resources = 3,'

Replace-Once $db 'gold = resourceData\.gold,\s*inventory = inventoryData,' @'
gold = resourceData.gold,
		            wallet = resourceData.wallet,
		            inventory = inventoryData,
'@

Replace-Once $pending '@ExecSpace\("ServerOnly"\)\s*method table EnsureLifecycle\(\).*?\s*end\s*\n\s*@ExecSpace\("ServerOnly"\)\s*method table GetLifecycle' @'
@ExecSpace("ServerOnly")
	method table EnsureLifecycle()
		local data = self:GetData()
		if data == nil then return nil end
		if data.lifecycle == nil then
			data.lifecycle = _M2LifecycleLogic:CreateState()
			data.dataVersion += 1
			self.PayloadJson = _HttpService:JSONEncode(data)
		else
			local oldVersion = data.lifecycle.schemaVersion or 1
			data.lifecycle = _M2LifecycleLogic:NormalizeState(data.lifecycle)
			if oldVersion < 2 then
				data.dataVersion += 1
				self.PayloadJson = _HttpService:JSONEncode(data)
			end
		end
		return data.lifecycle
	end

	@ExecSpace("ServerOnly")
	method table GetLifecycle
'@

Replace-Once $pending '@ExecSpace\("ServerOnly"\)\s*method table StartLifecycleJob\(.*?\s*end\s*\n\s*@ExecSpace\("ServerOnly"\)\s*method table ClaimLifecycleJob' @'
@ExecSpace("ServerOnly")
	method table StartLifecycleJob(string kind, string characterId, string clientActionId, any characterData, any resources)
		local lifecycle = self:EnsureLifecycle()
		if lifecycle == nil then return { ok = false, code = "LOAD_NOT_READY", mutated = false } end
		local characters = self:BuildCharacterMap(characterData)
		local character = characters[characterId]
		local rule = _M2LifecycleLogic:GetJobRuleForState(kind, lifecycle, character)
		if rule == nil then return { ok = false, code = "JOB_KIND_INVALID", mutated = false } end
		local result = _M2LifecycleLogic:StartJob(lifecycle, characters, kind, characterId, DateTime.UtcNow.Elapsed, clientActionId)
		if not result.ok or result.duplicate then return { ok = result.ok, code = result.code, mutated = false, lifecycle = lifecycle, job = result.job } end
		local spent = resources:SpendWalletOnce("lifecycle-cost:" .. clientActionId, result.job.costSnapshot or {})
		if not spent.ok then
			lifecycle.jobs[result.job.jobId] = nil
			lifecycle.appliedOps[clientActionId] = nil
			lifecycle.nextSequence -= 1
			return { ok = false, code = spent.code, mutated = false, lifecycle = lifecycle }
		end
		local data = self:GetData()
		data.lifecycle = lifecycle
		data.dataVersion += 1
		self.PayloadJson = _HttpService:JSONEncode(data)
		return { ok = true, code = "OK", mutated = true, lifecycle = lifecycle, job = result.job }
	end

	@ExecSpace("ServerOnly")
	method table ClaimLifecycleJob
'@

Replace-Once $pending '@ExecSpace\("ServerOnly"\)\s*method table UpgradeLifecycleFacility\(.*?\s*end\s*\n\s*@ExecSpace\("ServerOnly"\)\s*method boolean ValidatePayload' @'
@ExecSpace("ServerOnly")
	method table CancelLifecycleJob(string jobId, string clientActionId, any resources)
		local lifecycle = self:EnsureLifecycle()
		if lifecycle == nil then return { ok = false, code = "LOAD_NOT_READY", mutated = false } end
		local result = _M2LifecycleLogic:CancelJob(lifecycle, jobId, clientActionId)
		if not result.ok or result.duplicate then return { ok = result.ok, code = result.code, mutated = false, lifecycle = lifecycle, job = result.job } end
		local refunded = resources:AddWalletOnce("lifecycle-refund:" .. clientActionId, result.refund)
		if not refunded.ok then return { ok = false, code = refunded.code, mutated = false, lifecycle = lifecycle, job = result.job } end
		local data = self:GetData()
		data.lifecycle = lifecycle
		data.dataVersion += 1
		self.PayloadJson = _HttpService:JSONEncode(data)
		return { ok = true, code = "OK", mutated = true, lifecycle = lifecycle, job = result.job, refund = result.refund }
	end

	@ExecSpace("ServerOnly")
	method table AssignLifecycleInstructor(string instructorId, string characterId, string clientActionId, any characterData)
		local lifecycle = self:EnsureLifecycle()
		if lifecycle == nil then return { ok = false, code = "LOAD_NOT_READY", mutated = false } end
		local characters = self:BuildCharacterMap(characterData)
		local result = _M2LifecycleLogic:AssignInstructor(lifecycle, characters, instructorId, characterId, clientActionId)
		if result.ok and not result.duplicate then self:CommitCharacterMap(characterData, characters) end
		local data = self:GetData()
		data.lifecycle = lifecycle
		if result.ok and not result.duplicate then data.dataVersion += 1 end
		self.PayloadJson = _HttpService:JSONEncode(data)
		return { ok = result.ok, code = result.code, mutated = result.ok and not result.duplicate, lifecycle = lifecycle }
	end

	@ExecSpace("ServerOnly")
	method table UnassignLifecycleInstructor(string characterId, string clientActionId, any characterData)
		local lifecycle = self:EnsureLifecycle()
		if lifecycle == nil then return { ok = false, code = "LOAD_NOT_READY", mutated = false } end
		local characters = self:BuildCharacterMap(characterData)
		local result = _M2LifecycleLogic:UnassignInstructor(lifecycle, characters, characterId, clientActionId)
		if result.ok and not result.duplicate then self:CommitCharacterMap(characterData, characters) end
		local data = self:GetData()
		data.lifecycle = lifecycle
		if result.ok and not result.duplicate then data.dataVersion += 1 end
		self.PayloadJson = _HttpService:JSONEncode(data)
		return { ok = result.ok, code = result.code, mutated = result.ok and not result.duplicate, lifecycle = lifecycle }
	end

	@ExecSpace("ServerOnly")
	method table UpgradeLifecycleFacility(string facility, string clientActionId, any resources)
		local lifecycle = self:EnsureLifecycle()
		if lifecycle == nil then return { ok = false, code = "LOAD_NOT_READY", mutated = false } end
		local current = lifecycle.facilities[facility]
		if current == nil or facility == "academy" then return { ok = false, code = "FACILITY_INVALID", mutated = false } end
		local costs = _M2LifecycleLogic:GetFacilityUpgradeCost(facility, current)
		if costs == nil then return { ok = false, code = "FACILITY_MAX", mutated = false, lifecycle = lifecycle } end
		local spent = resources:SpendWalletOnce("facility-cost:" .. clientActionId, costs)
		if not spent.ok then return { ok = false, code = spent.code, mutated = false, lifecycle = lifecycle } end
		local result = _M2LifecycleLogic:UpgradeFacility(lifecycle, facility, clientActionId)
		local data = self:GetData()
		data.lifecycle = lifecycle
		data.dataVersion += 1
		self.PayloadJson = _HttpService:JSONEncode(data)
		return { ok = result.ok, code = result.code, mutated = result.ok and not result.duplicate, lifecycle = lifecycle, level = result.level, costs = costs }
	end

	@ExecSpace("ServerOnly")
	method boolean ValidatePayload
'@

Replace-Once $bridge '@ExecSpace\("ServerOnly"\)\s*method table BuildOwnedPublicSnapshot' @'
@ExecSpace("Server")
	method void RequestCancelLifecycleJob(string jobId, string clientActionId)
		local userId = senderUserId
		local authCode = self:ValidateCaller(userId, clientActionId, true)
		if authCode ~= "OK" then self:ReceiveM1Result("CancelLifecycleJob", false, authCode, "", "", 0, userId) return end
		local result = self.Entity:GetComponent("script.PendingJobComponent"):CancelLifecycleJob(jobId, clientActionId, self.Entity:GetComponent("script.PlayerResourceComponent"))
		local manager = self.Entity:GetComponent("script.PlayerDBManagerComponent")
		if result.mutated then manager:MarkDirty() end
		self:ReceiveM1Result("CancelLifecycleJob", result.ok, result.code, "", manager:BuildClientSnapshotJson(), 0, userId)
	end

	@ExecSpace("Server")
	method void RequestAssignLifecycleInstructor(string instructorId, string characterId, string clientActionId)
		local userId = senderUserId
		local authCode = self:ValidateCaller(userId, clientActionId, true)
		if authCode ~= "OK" then self:ReceiveM1Result("AssignLifecycleInstructor", false, authCode, "", "", 0, userId) return end
		local result = self.Entity:GetComponent("script.PendingJobComponent"):AssignLifecycleInstructor(instructorId, characterId, clientActionId, self.Entity:GetComponent("script.CharacterDataComponent"))
		local manager = self.Entity:GetComponent("script.PlayerDBManagerComponent")
		if result.mutated then manager:MarkDirty() end
		self:ReceiveM1Result("AssignLifecycleInstructor", result.ok, result.code, "", manager:BuildClientSnapshotJson(), 0, userId)
	end

	@ExecSpace("Server")
	method void RequestUnassignLifecycleInstructor(string characterId, string clientActionId)
		local userId = senderUserId
		local authCode = self:ValidateCaller(userId, clientActionId, true)
		if authCode ~= "OK" then self:ReceiveM1Result("UnassignLifecycleInstructor", false, authCode, "", "", 0, userId) return end
		local result = self.Entity:GetComponent("script.PendingJobComponent"):UnassignLifecycleInstructor(characterId, clientActionId, self.Entity:GetComponent("script.CharacterDataComponent"))
		local manager = self.Entity:GetComponent("script.PlayerDBManagerComponent")
		if result.mutated then manager:MarkDirty() end
		self:ReceiveM1Result("UnassignLifecycleInstructor", result.ok, result.code, "", manager:BuildClientSnapshotJson(), 0, userId)
	end

	@ExecSpace("ServerOnly")
	method table BuildOwnedPublicSnapshot
'@

Write-Output 'PHASE9_PATCH_OK'
