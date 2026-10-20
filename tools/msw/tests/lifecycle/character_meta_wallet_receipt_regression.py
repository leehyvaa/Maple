"""A retained wallet receipt must also suppress repeated character-meta changes.

Runs authored RPC bodies, Application, metadata FIFO, wallet, avatar builder,
UoW and save coordinator in Lua 5.4. Avatar pools and limits come from the CSVs.
Identity/legacy normalization, an already-pending personality choice, snapshot
projection, native Entity/JSON/storage and admission timing are explicit ports.
No Maker, native RPC, real storage/reconnect or rendered avatar is exercised.
"""
import csv
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location(
    "meta_wallet_login_fixture", ROOT / "tools/msw/tests/storage/login_hook_failure_regression.py"
)
FIXTURE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FIXTURE)


def rows(name):
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        return list(csv.DictReader(stream))


class CharacterMetaWalletReceiptRegression(unittest.TestCase):
    def test_completed_customize_replay_ignores_later_character_lock_or_removal(self):
        for state in ('LOCKED', 'REMOVED'):
            with self.subTest(state=state):
                self.setUp()
                self.lua.globals().replayState=state
                self.lua.execute('''
                    assert(request('Customize','finished-appearance',1).ok)
                    local data=characters:CreateWorkingCopy()
                    if replayState=='LOCKED' then data.characters[1].runLockId='new-run'
                    else data.characters={} end
                    characters:ReplaceData(data)
                    local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
                    assert(request('Customize','finished-appearance',1).ok)
                    assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
                ''')

    def test_wallet_receipt_replay_does_not_resolve_a_changed_preset(self):
        self.lua.execute('''
            assert(request('Customize','retained-appearance',1).ok)
            local data=characters:CreateWorkingCopy()
            data.characterMeta.appliedOps['retained-appearance']=nil
            characters:ReplaceData(data)
            local original=_AppearancePresetDomainLogic.Resolve
            _AppearancePresetDomainLogic.Resolve=function()return {ok=false,code='PRESET_CHANGED'}end
            local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
            local result=request('Customize','retained-appearance',1,false)
            _AppearancePresetDomainLogic.Resolve=original
            assert(result.ok,'completed receipt was rejected by later catalog/preset state')
            assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
        ''')

    def test_committed_customize_with_failed_snapshot_retries_without_another_token(self):
        self.lua.execute('''
            local app=_CharacterMetaApplicationLogic
            local original=app.BuildSnapshot
            app.BuildSnapshot=function()return {ok=false,code='LOAD_NOT_READY'}end
            local result=request('Customize','projection-failed',1,false)
            assert(not result.ok and resources:GetData().wallet.appearance_token==99)
            local payload=_HttpService:JSONDecode(result.payload)
            assert(payload.operationApplied==true,'lost the committed operation outcome')
            app.BuildSnapshot=original
            assert(request('Customize','projection-failed',1).ok)
            assert(resources:GetData().wallet.appearance_token==99)
        ''')
    def test_wing_preview_and_confirm_use_current_account_ownership(self):
        for ownership in ("ABSENT", "FALSE", "OWNED"):
            with self.subTest(ownership=ownership):
                self.setUp()
                self.lua.globals().wing_ownership = ownership
                self.lua.execute(r"""
local selection='1|1|1|0|1|0|1|1|1|0|COAT_PANTS'
local data=resources:CreateWorkingCopy()
if wing_ownership~='ABSENT' then
 data.convenience={cosmetics={[wing_id]=wing_ownership=='OWNED'}}
end
resources:ReplaceData(data)
local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
local preview=appearance_parts_request('Preview','wing-preview',selection,wing_id)
local payload=_HttpService:JSONDecode(preview.payload)
assert(payload.requestId=='wing-preview')
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
if wing_ownership~='OWNED' then
 assert(not preview.ok and preview.code=='COSMETIC_NOT_OWNED')
 local rejected=appearance_parts_request('Customize','wing-confirm',selection,wing_id)
 assert(not rejected.ok and rejected.code=='COSMETIC_NOT_OWNED')
 assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
 assert(resources:GetData().wallet.appearance_token==100)
 assert(resources:GetData().appliedOps['appearance:wing-confirm']==nil)
 return
end
assert(preview.ok and payload.appearance.wingCosmeticId==wing_id)
assert(payload.appearance.capeRuid==wing_ruid)
-- An earlier preview never grants ownership to the subsequent paid mutation.
local revoked=resources:CreateWorkingCopy();revoked.convenience.cosmetics[wing_id]=false
resources:ReplaceData(revoked)
beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
local rejected=appearance_parts_request('Customize','wing-confirm',selection,wing_id)
assert(not rejected.ok and rejected.code=='COSMETIC_NOT_OWNED')
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
assert(resources:GetData().wallet.appearance_token==100)
local owned=resources:CreateWorkingCopy();owned.convenience.cosmetics[wing_id]=true
resources:ReplaceData(owned)
local applied=appearance_parts_request('Customize','wing-confirm',selection,wing_id)
assert(applied.ok and _HttpService:JSONDecode(applied.payload).requestId=='wing-confirm')
local appearance=characters:GetData().characters[1].appearance
assert(appearance.wingCosmeticId==wing_id and appearance.capeRuid==wing_ruid)
assert(resources:GetData().wallet.appearance_token==99 and writes==count+1)
assert(resources:GetData().appliedOps['appearance:wing-confirm']==true)
assert(characters:GetData().characterMeta.appliedOps['wing-confirm']==true)
beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
assert(appearance_parts_request('Customize','wing-confirm',selection,wing_id).ok)
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
""")

    def test_preset_preview_revision_is_rechecked_before_paid_confirmation(self):
        self.lua.execute(r"""
local presets=_AppearancePresetDomainLogic
local first=appearance_parts_request('Preview','preset-source-1',
 '1|1|1|0|1|0|1|1|1|0|COAT_PANTS','NONE')
assert(first.ok)
local data=resources:CreateWorkingCopy()
assert(presets:Store(data,1,0,_HttpService:JSONDecode(first.payload).appearance).mutated)
resources:ReplaceData(data)
local entry=resources:GetData().appearancePresets['1']
local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
local preview=appearance_parts_request('Preview','preset-preview-1',entry.selectionCode..'|1|1','NONE')
assert(preview.ok)
local payload=_HttpService:JSONDecode(preview.payload)
assert(payload.requestId=='preset-preview-1' and payload.selection.presetSlot==1)
assert(payload.selection.presetRevision==1 and payload.appearance.hairIndex==1)
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
-- Serialize the returned selection and revision, as the confirm RPC requires.
local confirmCode=presets:SelectionCode(payload.selection)..'|'
 ..tostring(payload.selection.presetSlot)..'|'..tostring(payload.selection.presetRevision)
local second=appearance_parts_request('Preview','preset-source-2',
 '2|1|1|0|1|0|1|1|1|0|COAT_PANTS','NONE')
assert(second.ok)
data=resources:CreateWorkingCopy()
assert(presets:Store(data,1,1,_HttpService:JSONDecode(second.payload).appearance).mutated)
resources:ReplaceData(data)
assert(resources:GetData().appearancePresets['1'].revision==2)
beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
local stale=appearance_parts_request('Customize','preset-confirm',confirmCode,'NONE')
assert(not stale.ok and stale.code=='PRESET_CHANGED')
assert(_HttpService:JSONDecode(stale.payload).requestId=='preset-confirm')
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
assert(resources:GetData().wallet.appearance_token==100)
assert(resources:GetData().appliedOps['appearance:preset-confirm']==nil)
entry=resources:GetData().appearancePresets['1']
local fresh=appearance_parts_request('Preview','preset-preview-2',entry.selectionCode..'|1|2','NONE')
assert(fresh.ok)
payload=_HttpService:JSONDecode(fresh.payload)
assert(payload.selection.presetSlot==1 and payload.selection.presetRevision==2)
assert(payload.appearance.hairIndex==2)
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
confirmCode=presets:SelectionCode(payload.selection)..'|'
 ..tostring(payload.selection.presetSlot)..'|'..tostring(payload.selection.presetRevision)
assert(appearance_parts_request('Customize','preset-confirm',confirmCode,'NONE').ok)
assert(characters:GetData().characters[1].appearance.hairIndex==2)
assert(resources:GetData().wallet.appearance_token==99 and writes==count+1)
assert(resources:GetData().appliedOps['appearance:preset-confirm']==true)
assert(characters:GetData().characterMeta.appliedOps['preset-confirm']==true)
beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
assert(appearance_parts_request('Customize','preset-confirm',confirmCode,'NONE').ok)
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
""")

    @classmethod
    def setUpClass(cls):
        FIXTURE.LoginHookFailureRegression.setUpClass()
        cls.h = FIXTURE.LoginHookFailureRegression.h
        cls.lua = cls.h.lua
        g = cls.lua.globals()
        # Run the current authored mutation authorization gate instead of a success stub.
        cls.h.load_class("OperatorRestrictionLogic", {"Check"})
        for name in (
            "CharacterMetaApplicationLogic", "CharacterMetaDomainLogic", "CharacterMetaDomainPolicyLogic",
            "CharacterGenerationCatalogLogic", "CharacterAvatarPartCatalogSupportLogic",
            "CharacterAppearanceGenerationSupportLogic", "DeterministicRandomLogic", "CharacterMetaLogic",
            "AppearanceCodeLogic", "AppearancePresetDomainLogic",
        ):
            cls.h.load_class(name)
        for name in ("CommerceEntitlementLogic", "CommerceEntitlementDomainLogic"):
            cls.h.load_class(name, {"GetWingCosmeticRuid"})
        # Asset lookup is the harness's checked-out CSV port; ownership stays in the application.
        wing = next(r for r in rows("PresentationAssetData.csv")
            if r["assetKey"].startswith("COSMETIC.") and r["slot"] == "CAPE")
        g.wing_id, g.wing_ruid = wing["ownerId"], wing["ruid"]
        cls.h.load_class("CharacterDataComponent", {"GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy"})
        for name in ("FacilityLogic", "FacilityTrainingDomainLogic", "FacilityTrainingPolicyLogic"):
            cls.h.load_class(name, {"ResolvePersonalityChoice"})

        def dataset(name):
            data = rows(name)
            return cls.lua.table_from({"GetRowCount": lambda _: len(data),
                "GetCell": lambda _, index, key: data[index - 1].get(key, "")})

        g.rules = cls.lua.table_from({r["ruleId"]: int(r["numberValue"])
            for r in rows("CharacterGenerationRuleData.csv")})
        g.relationship_rules = cls.lua.table_from({r["ruleId"]: int(r["numberValue"])
            for r in rows("CharacterRelationshipRuleData.csv") if r["numberValue"].lstrip("-").isdigit()})
        g.category_data = dataset("AvatarPartCategoryData.csv")
        g.part_data = dataset("AvatarPartPoolData.csv")
        g.name_rules_data = dataset("CharacterReservedNameData.csv")
        g.wallet_ids = cls.lua.table_from({r["itemId"]: True for r in rows("ResourceLedgerData.csv")
            if r["enabled"] == "true" and r["store"] == "WALLET"})
        g.receipt_limit = next(int(r["numberValue"]) for r in rows("PersistenceRuntimePolicyData.csv")
            if r["policyKey"] == "RESOURCE_OPERATION_HISTORY_MAX")
        g.runtime_policy_values = cls.lua.table_from({r["policyKey"]: int(r["numberValue"])
            for r in rows("PersistenceRuntimePolicyData.csv") if r["valueType"] == "INTEGER"})
        g.runtime_milliseconds_per_second = next(int(r["integerValue"]) for r in rows("CombatRuntimeRuleData.csv")
            if r["ruleId"] == "MILLISECONDS_PER_SECOND")
        cls.lua.execute(CATALOG_SETUP)

    def setUp(self):
        FIXTURE.LoginHookFailureRegression().setUp()
        self.lua.execute(ACCOUNT_SETUP)

    def test_wallet_receipt_survives_meta_fifo_and_blocks_old_or_changed_payload(self):
        for kind in ("Customize", "Rename"):
            for changed in (False, True):
                with self.subTest(kind=kind, changed=changed):
                    self.setUp()
                    self.lua.globals().kind, self.lua.globals().changed = kind, changed
                    self.lua.execute(r"""
request(kind,'original-request',kind=='Customize' and 1 or 'Original')
-- This pending choice predates the paid change; resolving it spends no resource.
request('Personality','separate-personality',false)
for n=1,receipt_limit-1 do
 if kind=='Customize' and n==1 then request(kind,'later-appearance',2)
 else request('Rename','later-name-'..n,'Name'..string.format('%03d',n)) end
end
local prefix=kind=='Customize' and 'appearance:' or 'rename:'
assert(characters:GetData().characterMeta.appliedOps['original-request']==nil,'meta receipt not evicted')
assert(resources:GetData().appliedOps[prefix..'original-request']==true,'wallet receipt not retained')
fresh_load()
local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
local value=kind=='Customize' and (changed and 3 or 1) or (changed and 'Different' or 'Original')
assert(request(kind,'original-request',value).ok)
assert(characters.PayloadJson==beforeC,'retained wallet receipt allowed another character change')
assert(resources.PayloadJson==beforeR and writes==count,'replay wrote or spent again')
""")

    def test_fresh_change_spends_once_and_immediate_duplicate_keeps_first_value(self):
        for kind in ("Customize", "Rename"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().kind = kind
                self.lua.execute(r"""
assert(request(kind,'fresh-request',kind=='Customize' and 1 or 'Original').ok)
assert_applied(kind,'fresh-request')
local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
assert(request(kind,'fresh-request',kind=='Customize' and 2 or 'Different').ok)
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
""")

    def test_completed_rename_ack_precedes_a_later_expedition_lock(self):
        self.lua.execute(r"""
assert(request('Rename','completed-name','Original').ok)
assert_applied('Rename','completed-name')
local data=characters:CreateWorkingCopy()
data.characters[1].runLockId='later-active-run'
characters:ReplaceData(data)
local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
local replay=request('Rename','completed-name','Different',false)
assert(replay.ok and replay.code=='OK','completed rename rejected after later lock: '..tostring(replay.code))
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
assert(characters:GetData().characters[1].displayName=='Original')
local fresh=request('Rename','fresh-locked-name','Different',false)
assert(not fresh.ok and fresh.code=='CHARACTER_BUSY')
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
""")

    def test_failed_atomic_save_restores_both_domains_and_retry_commits_once(self):
        for kind in ("Customize", "Rename"):
            for mode in ("CODEC", "ERROR", "EXCEPTION", "ERROR_COMMITTED", "EXCEPTION_COMMITTED", "ACK_COMMITTED"):
                with self.subTest(kind=kind, mode=mode):
                    self.setUp()
                    self.lua.globals().kind, self.lua.globals().mode = kind, mode
                    self.lua.execute(r"""
local beforeC,beforeR=characters.PayloadJson,resources.PayloadJson
local failed=request(kind,'fresh-request',kind=='Customize' and 1 or 'Original',false)
assert(not failed.ok and failed.code=='SAVE_FAILED')
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR,'failed save did not roll back')
if mode=='CODEC' then assert(manager.RequestReady and writes==0)
else
 assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded and kicked==0)
 local isolated=coordinator:GetBlockedDomains()
 assert(isolated.Characters and isolated.Resources and isolated.PendingJobs==nil)
 local count=writes
 local blocked=request(kind,'fresh-request',kind=='Customize' and 1 or 'Original',false)
 assert(not blocked.ok and blocked.code=='PERSISTENCE_DOMAIN_UNAVAILABLE' and writes==count)
end
fresh_load();mode='OK'
assert(request(kind,'fresh-request',kind=='Customize' and 1 or 'Original').ok)
assert_applied(kind,'fresh-request')
local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
assert(request(kind,'fresh-request',kind=='Customize' and 1 or 'Original').ok)
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
""")

    def test_invalid_busy_or_unfunded_changes_do_not_spend_or_publish(self):
        for kind in ("Customize", "Rename"):
            for rejection in ("INVALID", "BUSY", "POOR"):
                with self.subTest(kind=kind, rejection=rejection):
                    self.setUp()
                    self.lua.globals().kind, self.lua.globals().rejection = kind, rejection
                    self.lua.execute(r"""
local value=kind=='Customize' and 1 or 'Original'
if rejection=='INVALID' then value=kind=='Customize' and 0 or '<invalid>' end
if rejection=='BUSY' then
 local data=characters:CreateWorkingCopy();data.characters[1].runLockId='active-run';characters:ReplaceData(data)
end
if rejection=='POOR' then
 local data=resources:CreateWorkingCopy();data.wallet[kind=='Customize' and 'appearance_token' or 'rename_token']=0
 resources:ReplaceData(data)
end
local beforeC,beforeR=characters.PayloadJson,resources.PayloadJson
local result=request(kind,'rejected-request',value,false)
assert(not result.ok and result.code~='SAVE_FAILED')
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==0)
""")

    def test_cosmetic_changes_never_generate_apply_or_resolve_personality(self):
        # Decoding a Lua map may reorder its JSON keys. Keep every value and JSON
        # type in this comparison; other tests still require identical saved bytes.
        self.lua.globals().canonical_personality_json = (
            lambda raw: json.dumps(json.loads(raw), sort_keys=True)
        )
        for state in ("PENDING", "RESOLVED", "ABSENT"):
            with self.subTest(state=state):
                self.setUp()
                self.lua.globals().choiceState = state
                self.lua.execute(r"""
local data=characters:CreateWorkingCopy()
local c=data.characters[1]
c.personalityTag='BOLD'
c.pendingPersonalityChoice={
 state=choiceState,currentTag='BOLD',candidateTag='KEEN',promotion=2,
 operationId=choiceState=='RESOLVED' and 'earlier-keep' or '',appliedCandidate=false}
if choiceState=='ABSENT' then c.pendingPersonalityChoice=nil end
characters:ReplaceData(data)
durable.Characters=characters.PayloadJson
local personalityBefore=_HttpService:JSONEncode({tag=c.personalityTag,choice=c.pendingPersonalityChoice})
for index=1,2 do
 assert(request('Customize','cosmetic-only-'..index,index).ok)
 local after=characters:CreateWorkingCopy().characters[1]
 local personalityAfter=_HttpService:JSONEncode({tag=after.personalityTag,choice=after.pendingPersonalityChoice})
 assert(canonical_personality_json(personalityAfter)==canonical_personality_json(personalityBefore),
  'cosmetic edit changed personality or consumed its decision; before='..personalityBefore..'; after='..personalityAfter)
end
assert(resources:GetData().wallet.appearance_token==98)
""")

    def test_identical_appearance_with_a_new_request_never_spends_another_token(self):
        self.lua.execute(r"""
assert(request('Customize','first-look',1).ok)
local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
local repeated=request('Customize','new-id-same-look',1,false)
assert(not repeated.ok and repeated.code=='APPEARANCE_UNCHANGED')
assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
assert(resources:GetData().wallet.appearance_token==99)
assert(resources:GetData().appliedOps['appearance:new-id-same-look']==nil)
fresh_load()
assert(request('Customize','first-look',2).ok)
assert(characters:GetData().characters[1].appearance.hairIndex==1)
assert(resources:GetData().wallet.appearance_token==99 and writes==count)
""")

    def test_appearance_completion_does_not_send_personality_request(self):
        self.h.load_class("MaintenanceAppearanceLayoutLogic", {"HandleResult", "Install", "GetContext"})
        self.lua.execute(r"""
_UIScreenStateLogic={CurrentScreen='APPEARANCE'}
appearanceBacks=0
-- The detail layout now installs a callback context; HandleResult reaches Back through it.
_MaintenanceAppearanceLayoutLogic:Install("detail", {Back=function() appearanceBacks=appearanceBacks+1 end})
-- A personality-bearing character remains in the actual fixture; resolving it is forbidden here.
_CharacterDetailUILogic={ResolvePersonality=function() error('cosmetic completion resolved personality') end}
local before=characters.PayloadJson
_MaintenanceAppearanceLayoutLogic:HandleResult('Customize',true)
assert(appearanceBacks==1 and characters.PayloadJson==before)
_MaintenanceAppearanceLayoutLogic:HandleResult('Personality',true)
_MaintenanceAppearanceLayoutLogic:HandleResult('Customize',false)
assert(appearanceBacks==1 and characters.PayloadJson==before)
""")


CATALOG_SETUP = r"""
_CharacterGenerationCatalogLogic.Rules=rules
local loaded=_CharacterGenerationCatalogLogic:LoadAvatarPoolCatalog(category_data,part_data,rules)
assert(loaded.ok)
_CharacterGenerationCatalogLogic.Pools=loaded.pools
_CharacterGenerationCatalogLogic.PartEntries=loaded.partEntries
_CharacterGenerationCatalogLogic.VariantGroups=loaded.variantGroups
_CharacterGenerationCatalogLogic.IndexByRuid=loaded.indexByRuid
_CharacterGenerationCatalogLogic.OutfitSets=loaded.outfitSets
local reserved=_CharacterGenerationCatalogLogic:LoadReservedNameRules(name_rules_data);assert(reserved.ok)
_CharacterGenerationCatalogLogic.ReservedNameRules=reserved.reservedNameRules
_CharacterGenerationCatalogLogic.IsReady=true
_CharacterRelationshipCatalogLogic={EnsureLoaded=function() return true end,
 GetInteger=function(self,key) assert(relationship_rules[key],key);return relationship_rules[key] end}
_CharacterMetaDomainLogic.NormalizeCharacter=function() return false end
_FacilityTrainingPolicyLogic.NormalizeCharacter=function(self,character) return character end
-- Only the success projection is substituted; BuildResponse and transport dispatch execute.
_CharacterMetaApplicationLogic.BuildSnapshot=function()
 return {ok=true,code='OK',characters=characters:GetData().characters}
end
"""

ACCOUNT_SETUP = r"""
_PersistenceRuntimePolicyCatalogLogic.GetInteger=function(self,key)
 assert(runtime_policy_values[key]~=nil,key);return runtime_policy_values[key]
end
-- Admission timing is an explicit fixture port; use current CSV values for the newly reached load-poll policy.
_PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy=function()
 return {maxAttempts=runtime_policy_values.CLIENT_LOAD_POLL_MAX_ATTEMPTS,
 delayMs=runtime_policy_values.CLIENT_LOAD_POLL_DELAY_MS,millisecondsPerSecond=runtime_milliseconds_per_second}
end
_PersistenceDomainRegistryLogic.GetStorageKeys=function() return {'Resources','Characters'} end
-- This fixture stores expanded JSON directly; compact codecs are tested separately.
-- The write descriptor must decode the same explicit format when freezing preimages.
_PersistenceDomainRegistryLogic.DecodePayloads=function(_,values)return {ok=true,values=values}end
-- These descriptor identities are metadata for the shared save coordinator; this fixture has no objective domains.
_PersistenceDomainRegistryLogic.QuestProgressKey='QuestProgress'
_PersistenceDomainRegistryLogic.AchievementProgressKey='AchievementProgress'
_PersistenceDomainRegistryLogic.GameplayFactOutboxKey='GameplayFactOutbox'
_ResourceLedgerCatalogLogic={AcceptsIntoStore=function(self,store,key)
 return store=='WALLET' and wallet_ids[key]==true
end}
_UserService.UserEntities={Values={owner}}
_UserService.GetUserEntityByUserId=function(self,id) return id==owner.PlayerComponent.UserId and owner or nil end
components['script.PlayerIdentityComponent']={MatchesCurrentPlayer=function() return true end}
resources=setmetatable({Entity=owner},{__index=_PlayerResourceComponent})
characters=setmetatable({Entity=owner},{__index=_CharacterDataComponent})
components['script.PlayerResourceComponent']=resources;components['script.CharacterDataComponent']=characters
resources:ReplaceData({schemaVersion=4,dataVersion=1,wallet={appearance_token=100,rename_token=100},
 appliedOps={schemaVersion=1},appliedOpOrder={'__ORDER_SENTINEL__'}})
local data={schemaVersion=4,dataVersion=1,characters={{characterId='C001',baseName='Before',displayName='Before',
 nameSource='CUSTOM',runLockId='',retired=false,appearance={appearanceStyle='FEMININE'},
 pendingPersonalityChoice={state='PENDING',candidateTag='fixture-choice'}}}}
_CharacterMetaDomainLogic:EnsureCharacterMetaEnvelope(data,rules.ROSTER_BASE_CAPACITY,rules.ROSTER_MAX_EXTRA_SLOTS)
characters:ReplaceData(data)
manager.RequestReady,manager.LoadComplete,manager.LoadSucceeded,manager.IsLoading=true,true,true,false
coordinator:Initialize();writes=0;mode='OK'
durable={Resources=resources.PayloadJson,Characters=characters.PayloadJson}
_PersistenceDomainRegistryLogic.CollectPayloadsResult=function(self,entity,keys)
 assert(entity==owner)
 if mode=='CODEC' then return {ok=false,key='Characters',code='PROBE_CODEC_REFUSAL'} end
 local values={}
 for _,key in ipairs(keys) do
  assert(key=='Resources' or key=='Characters',key)
  values[key]=(key=='Resources' and resources or characters).PayloadJson
 end
 return {ok=true,values=values}
end
_DataStorageService.GetUserDataStorage=function(self,profile)
 assert(profile==owner.PlayerComponent.ProfileCode)
 return {TransactSetAndWait=function(self,values)
  writes=writes+1
  if mode=='ERROR' then return 1000001,nil end
  if mode=='EXCEPTION' then error('injected exception before commit') end
  local keys={};for key,value in pairs(values) do durable[key]=value;table.insert(keys,key) end
  if mode=='ERROR_COMMITTED' then return 1000001,nil end
  if mode=='EXCEPTION_COMMITTED' then error('injected exception after commit') end
  if mode=='ACK_COMMITTED' then return 0,{} end
  assert(mode=='OK');return 0,keys
 end,
 TransactSetByInfoAndWait=function(self,tagged)
  local values,infos,journalCount={},{},0
  for info,value in pairs(tagged) do
   assert(type(info)=='table' and type(info.Key)=='string' and values[info.Key]==nil)
   values[info.Key]=value;table.insert(infos,info)
   if info.Key=='Resources' or info.Key=='Characters' then assert(info.Tag=='')
   else
    assert(string.sub(info.Key,1,11)=='opsjournal:' and info.Tag=='opsjournal')
    journalCount=journalCount+1
   end
  end
  -- A free personality decision changes Characters only; paid cosmetics also change Resources.
  assert(values.Characters~=nil and journalCount==1)
  assert((values.Resources~=nil)==(requestedKind~='Personality'))
  assert(#infos==(requestedKind=='Personality' and 2 or 3))
  writes=writes+1
  if mode=='ERROR' then return 1000001,nil end
  if mode=='EXCEPTION' then error('injected exception before commit') end
  for key,value in pairs(values) do durable[key]=value end
  if mode=='ERROR_COMMITTED' then return 1000001,nil end
  if mode=='EXCEPTION_COMMITTED' then error('injected exception after commit') end
  if mode=='ACK_COMMITTED' then return 0,{} end
  if mode=='PARTIAL_ACK_COMMITTED' then return 0,{infos[1]} end
  assert(mode=='OK');return 0,infos
 end}
end
bridge=setmetatable({Entity=owner,SecurityReady=true,_T={}},{__index=_GameRequestBridgeComponent})
components['script.GameRequestBridgeComponent']=bridge
_ProjectReadinessLogic={EnsureReady=function() return true end}
_GameRequestBridgeSupportLogic._T={};_GameRequestBridgeSupportLogic.AdmitRequest=function() return true end
owner.Id='meta-receipt-probe';senderUserId=owner.PlayerComponent.UserId;responses={}
_CharacterMetaLogic.ReceiveMetaResult=function(self,operation,ok,code,payload,user)
 assert(user==senderUserId);table.insert(responses,{ok=ok,code=code,operation=operation,payload=payload})
end
function request(kind,action,value,expectOK)
 requestedKind=kind
 local before=#responses
 if kind=='Customize' then
  _GameRequestBridgeCharacterLogic:RequestCharacterMetaCustomizeParts(bridge,'C001',
   tostring(value)..'|1|1|0|1|0|1|1|1|0|COAT_PANTS','NONE',action)
 elseif kind=='Rename' then
  _GameRequestBridgeCharacterLogic:RequestCharacterMetaRename(bridge,'C001',value,action)
 else _GameRequestBridgeCharacterLogic:RequestCharacterMetaPersonality(bridge,'C001',false,action) end
 assert(#responses==before+1,'missing or duplicate result')
 local result=responses[#responses]
 if expectOK~=false then
  assert(result.ok,tostring(result.code)..' kind='..tostring(kind)..' action='..tostring(action)..' writes='..tostring(writes))
 end
 assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
 return result
end
function appearance_parts_request(kind,action,selectionCode,wingId)
 requestedKind='Customize'
 local before=#responses
 if kind=='Preview' then
  _GameRequestBridgeCharacterLogic:RequestCharacterAppearancePartsPreview(bridge,'C001',selectionCode,wingId,action)
 else
  assert(kind=='Customize')
  _GameRequestBridgeCharacterLogic:RequestCharacterMetaCustomizeParts(bridge,'C001',selectionCode,wingId,action)
 end
 assert(#responses==before+1,'missing or duplicate appearance result')
 assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
 return responses[#responses]
end
function fresh_load()
 characters:RestorePayload(durable.Characters);resources:RestorePayload(durable.Resources)
 manager.RequestReady,manager.LoadComplete,manager.LoadSucceeded,manager.IsLoading=true,true,true,false
 coordinator.Closing,coordinator.WriteInProgress,coordinator.OperationInProgress=false,false,false
 coordinator:Initialize()
end
function assert_applied(kind,action)
 local character=characters:GetData().characters[1]
 local key=kind=='Customize' and 'appearance_token' or 'rename_token'
 local prefix=kind=='Customize' and 'appearance:' or 'rename:'
 assert(resources:GetData().wallet[key]==99)
 assert(characters:GetData().characterMeta.appliedOps[action]==true)
 assert(resources:GetData().appliedOps[prefix..action]==true)
 if kind=='Customize' then
  assert(character.appearance.hairIndex==1 and character.appearance.appearanceStyle=='FEMININE')
  assert(character.appearance.hairRuid==_CharacterGenerationCatalogLogic.Pools.hair[1])
 else assert(character.displayName=='Original') end
 assert(durable.Characters==characters.PayloadJson and durable.Resources==resources.PayloadJson)
end
"""


if __name__ == "__main__":
    unittest.main(verbosity=2)
