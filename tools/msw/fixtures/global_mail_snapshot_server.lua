-- Maker server_main: temporary non-player mailbox; no shared publication or account save.
_TimerService:SetTimerOnce(function()
    local owner = nil
    local ok, err = pcall(function()
        local map = _EntityService:GetEntityByPath('/maps/map01')
        assert(isvalid(map), 'MAP_MISSING')
        owner = _SpawnService:SpawnByModelId('mapempty', 'GlobalMailSnapshotVerification', Vector3(0, 0, 0), map)
        assert(isvalid(owner), 'MAIL_OWNER_MISSING')
        owner:AddComponent('script.PlayerGeneralMailComponent')
        local mailbox = owner:GetComponent('script.PlayerGeneralMailComponent')
        assert(mailbox ~= nil, 'MAIL_COMPONENT_MISSING')
        mailbox:Hydrate(mailbox:BuildDefaultPayload())
        local snapshot = {schemaVersion=1, templateId='NATIVE_SNAPSHOT_ONLY', title='Accepted title',
            message='Accepted body', sender='System', retentionDays=7, attachmentJson='{"items":{"gold":25}}'}
        local registry = {schemaVersion=1, revision=1, campaigns={{campaignId='native-frozen',
            templateId=snapshot.templateId, createdAtUtcMs=_UtcSchedulePolicyLogic:NowUtcMs(),
            revoked=false, templateSnapshot=snapshot}}}
        assert(_GlobalMailCampaignStateStorageLogic:HasValidSnapshots(registry), 'SNAPSHOT_INVALID')
        assert(_GlobalMailCampaignLogic:ReconcileCampaigns(owner, registry).complete, 'DELIVERY_FAILED')
        local row = mailbox:GetData().mails['mail:campaign:native-frozen']
        assert(row ~= nil and row.title == snapshot.title and row.message == snapshot.message, 'CONTENT_DRIFT')
        assert(row.attachmentJson == snapshot.attachmentJson and row.sender == snapshot.sender, 'ATTACHMENT_DRIFT')
        assert(row.expiresAtUtcMs - row.createdAtUtcMs == 7 * 86400000, 'RETENTION_DRIFT')
        local saved = mailbox.PayloadJson
        mailbox:Hydrate(saved)
        assert(_GeneralMailLogic:TryDeliverTemplateSnapshot(owner, snapshot.templateId,
            'campaign:native-frozen', snapshot).code == 'ALREADY_DELIVERED', 'DUPLICATE_DELIVERY')
        assert(mailbox.PayloadJson == saved, 'RETRY_CHANGED_PAYLOAD')
        local legacyTemplateId = nil
        for id, template in pairs(_MailCatalogLogic.MailTemplates or {}) do
            if template.enabled then legacyTemplateId = id break end
        end
        assert(legacyTemplateId ~= nil, 'LEGACY_TEMPLATE_MISSING')
        assert(_GeneralMailLogic:TryDeliverTemplate(owner, legacyTemplateId, 'probe:legacy').ok, 'LEGACY_DELIVERY_FAILED')
        registry.campaigns[1].revoked = true
        assert(_GlobalMailCampaignLogic:ReconcileCampaigns(owner, registry).complete, 'REVOKE_FAILED')
        assert(mailbox:GetData().mails['mail:campaign:native-frozen'].revoked, 'REVOKE_NOT_APPLIED')
        assert(mailbox:GetData().delivered['campaign:native-frozen'] ~= nil, 'RECEIPT_LOST')
        log('[VRF] GLOBAL_MAIL_SNAPSHOT_NATIVE_DELIVERY_PASS frozenGold=25 retentionDays=7 reload=true duplicateBlocked=true revoke=true')

        local history = {}
        for i=1,64 do table.insert(history, {campaignId='revoked-'..i, revoked=true}) end
        assert(_GlobalMailCampaignLogic:CountActiveCampaigns(history) == 0, 'REVOKED_CONSUMES_SLOT')
        table.insert(history, {campaignId='active', revoked=false})
        assert(_GlobalMailCampaignLogic:CountActiveCampaigns(history) == 1 and #history == 65, 'HISTORY_LOST')
        snapshot.schemaVersion = 2
        assert(not _GlobalMailCampaignStateStorageLogic:HasValidSnapshots(registry), 'FUTURE_SNAPSHOT_ACCEPTED')
        registry.campaigns[1].templateSnapshot = nil
        assert(_GlobalMailCampaignStateStorageLogic:HasValidSnapshots(registry), 'LEGACY_REJECTED')
        log('[VRF] GLOBAL_MAIL_SNAPSHOT_NATIVE_POLICY_PASS revoked=64 active=1 history=65 futureRejected=true legacyReadable=true')

        owner:AddComponent('script.PlayerResourceComponent')
        local resources = owner:GetComponent('script.PlayerResourceComponent')
        resources:Hydrate('{"schemaVersion":1,"dataVersion":1,"gold":0,"wallet":{"schemaVersion":1,"dimension_crystal":0},"paidDimensionCrystal":0,"appliedOps":{"schemaVersion":1}}')
        local template = _MailCatalogLogic.MailTemplates.PAID_CRYSTAL_COMPENSATION_10
        assert(template ~= nil, 'PAID_TEMPLATE_MISSING')
        local grant = _GeneralMailLogic:GrantAttachmentWithApproval(owner,
            _HttpService:JSONDecode(template.attachmentJson), 'native-campaign-paid', false, true)
        assert(grant.ok, grant.code)
        local balance = _DimensionCrystalSplitLogic:BuildView(resources:GetData())
        assert(balance.total == 10 and balance.paid == 10 and balance.free == 0, 'CAMPAIGN_PAID_MISMATCH')
        assert(not _GeneralMailLogic:GrantAttachmentWithApproval(owner, {energy=1}, 'restricted-energy', false, true).ok,
            'CAMPAIGN_ESCALATED_ENERGY_AUTHORITY')
        resources:Hydrate(resources.PayloadJson)
        assert(_DimensionCrystalSplitLogic:BuildView(resources:GetData()).paid == 10, 'PAID_RELOAD_MISMATCH')
        log('[VRF] MAIL_NOTICE_FIX_PAID_PASS paid=10 free=0 reload=true energyRestricted=true')

        local port = _GlobalMailCampaignStateStorageLogic
        local frozen = {schemaVersion=1,templateId='PAID_CRYSTAL_COMPENSATION_10',title=template.title,
            message=template.message,sender=template.sender,retentionDays=template.retentionDays,attachmentJson=template.attachmentJson}
        local prior = {schemaVersion=1,revision=1,campaigns={},unknown={keep='native-original'}}
        local maximum = _SharedStoragePolicyCatalogLogic:GetInteger('MAX_PAYLOAD_BYTES')
        for i=1,500 do
            table.insert(prior.campaigns,{campaignId='history-'..i,templateId=frozen.templateId,
                createdAtUtcMs=1800000000000,revoked=true,templateSnapshot=frozen})
            if #port:EncodeState(prior) > maximum then table.remove(prior.campaigns) break end
        end
        local original = port:EncodeState(prior)
        local candidate = _HttpService:JSONDecode(original)
        candidate.revision = 2
        table.insert(candidate.campaigns,{campaignId='next-active',templateId=frozen.templateId,
            createdAtUtcMs=1800000000000,revoked=false,templateSnapshot=frozen})
        local ids = {}
        for _,row in ipairs(prior.campaigns) do ids[row.campaignId]=true end
        local write = port:BuildCampaignWrite({raw=original,headCampaignIds=ids},candidate)
        assert(write.ok and write.historyValue == original and write.historyPageKey ~= nil, 'HISTORY_PLAN_FAILED')
        local head = _HttpService:JSONDecode(write.value)
        assert(port:ValidateStoredState(head) and head.schemaVersion == 2 and #head.campaigns == 1, 'HEAD_INVALID')
        assert(#write.value <= maximum and head.unknown.keep == 'native-original', 'HEAD_LOST_OR_OVERSIZED')
        log('[VRF] MAIL_NOTICE_FIX_HISTORY_PASS originalRows='..tostring(#prior.campaigns)..' nextRows=1 originalExact=true headBytes='..tostring(#write.value)..' writes=0')
        candidate.campaigns[1].revoked = 'false'
        assert(not port:ValidateStoredState(candidate), 'STRING_BOOLEAN_ACCEPTED')
        assert(not _LiveOpsOverrideSupportLogic:DecodeStoredState('',false).ok, 'EMPTY_NOTICE_ACCEPTED')
        assert(_LiveOpsOverrideSupportLogic:DecodeStoredState('',true).ok, 'MISSING_NOTICE_REJECTED')
        assert(not _LiveOpsOverrideSupportLogic:DecodeStoredState('false',false).ok, 'SCALAR_NOTICE_ACCEPTED')
        log('[VRF] MAIL_NOTICE_FIX_SCHEMA_PASS invalidBoolean=true existingEmpty=true scalar=true actualMissing=true')

        local messages = {
            a={messageId='a',enabled=true,startUtcMs=0,endUtcMs=100000,priority=2},
            b={messageId='b',enabled=true,startUtcMs=0,endUtcMs=100000,priority=1},
            c={messageId='c',enabled=true,startUtcMs=0,endUtcMs=100000,priority=1}}
        local deadlines = {a=1000,b=1000,c=1000}
        assert(_GMMessageScheduleLogic:SelectDueMessage(messages,deadlines,1000).messageId=='a','FIRST_NOTICE')
        deadlines.a=2000
        assert(_GMMessageScheduleLogic:SelectDueMessage(messages,deadlines,6000).messageId=='b','STARVED_NOTICE')
        deadlines.b=66000
        assert(_GMMessageScheduleLogic:SelectDueMessage(messages,deadlines,11000).messageId=='c','STARVED_THIRD_NOTICE')
        assert(_GMMessageScheduleLogic:SelectDueMessage(messages,deadlines,100000)==nil,'EXPIRED_NOTICE')
        log('[VRF] MAIL_NOTICE_FIX_SCHEDULE_PASS order=a,b,c olderWaitingWins=true expiredExcluded=true broadcast=0')
    end)
    if isvalid(owner) then owner:Destroy() end
    if ok then log('[VRF] GLOBAL_MAIL_SNAPSHOT_NATIVE_DONE temporaryMailboxDestroyed=true sharedWrites=0 accountWrites=0')
    else log_error('[VRF] GLOBAL_MAIL_SNAPSHOT_NATIVE_FAIL ' .. tostring(err)) end
end, 0.1)
