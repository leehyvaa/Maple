"""Shared alliance read/repair/CAS checks against copied host records, no Maker."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/league'))
from champions_cross_instance_regression import NativeStorage, world


class AllianceSchemaPreservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = NativeStorage()
        cls.h = world(cls.db, 1)
        cls.lua = cls.h.lua
        for name in ('AllianceAggregatePolicyLogic', 'AllianceLogic', 'AllianceMemberIdentityDomainLogic',
                     'EndgameAllianceCommandLogic'):
            cls.h.load_class(name)
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/AllianceRuleData.csv').open(encoding='utf-8-sig') as stream:
            cls.rules = {row['ruleId']: int(row['numberValue']) for row in csv.DictReader(stream)
                         if row['valueType'] == 'NUMBER'}
        cls.lua.globals().allianceRules = cls.lua.table_from(cls.rules)
        cls.lua.execute("""
            _AllianceCatalogLogic={
                GetRuleInteger=function(_,key) return assert(allianceRules[key],key) end,
                GetRuleBoolean=function() return false end,
                GetDefaultIdentityByCategory=function() return {} end,
                BuildDefaultIdentity=function() return {schemaVersion=1,selected={},unlocked={},unlockHistory={}} end}
            _SystemTextCatalogLogic.Format=function() return 'Member' end
            -- Client presentation is outside this storage fixture; retain a typed identity-only projection port.
            _AllianceProjectionDomainLogic={BuildClientDto=function(_,alliance) return {allianceId=alliance.allianceId} end}
            owner.PlayerComponent={ProfileCode='U1'}
            _AllianceOwnershipDomainLogic={
                EnsureSuccessionState=function() return {mutated=false} end,
                EvaluateAutoSuccession=function() return {mutated=false} end,
                TouchMemberActivity=function(_,alliance) alliance.members.U1.lastActiveUtcMs=1000;return true end}
            function preservedAlliance()
                local alliance=_AllianceLogic:Create('A','U1',1)
                alliance.treasury=123
                alliance.members.U1.contribution=45
                alliance.appliedOps['donation-receipt']=true
                alliance.operationFingerprints['create-receipt']='CREATE|A|U1'
                alliance.shopClaims['unpaid-shop']={status='RESERVED',itemId='shop-item'}
                alliance.warDispatches.W1={schemaVersion=2,warId='W1',status='SIMULATED',
                    personalClaims={M001={reward=10,operationId='war-claim'}}}
                alliance.warOrder={'W1'}
                return alliance
            end
        """)

    def setUp(self):
        self.db.values.clear()
        self.db.writes.clear()
        self.db.counters.clear()
        self.lua.execute("DateTime.UtcNow.Elapsed=1000")

    def seed(self, changes=''):
        self.lua.execute("alliance=preservedAlliance();" + changes + ";raw=_HttpService:JSONEncode(alliance)")
        self.db.values['DungeonExplorersAlliances', 'alliance:A'] = self.lua.globals().raw

    def test_unknown_root_versions_block_read_mutation_and_recreation(self):
        for version in ('6', '99', '0', '-1', '4.5', "'5'"):
            with self.subTest(version=version):
                self.setUp()
                self.seed(f"alliance.schemaVersion={version};alliance.status='DISSOLVED'")
                original = dict(self.db.values)
                self.lua.execute("""
                    local read=_EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
                    assert(not read.ok and read.code=='ALLIANCE_SCHEMA_UNSUPPORTED',read.code)
                    local created=_EndgameApplicationLogic:CreateAlliance(owner,'A','new-create-receipt')
                    assert(not created.ok and created.code=='ALLIANCE_SCHEMA_UNSUPPORTED',created.code)
                """)
                self.assertEqual(self.db.values, original)
                self.assertEqual(self.db.writes, [])

    def test_nested_future_schemas_and_corrupt_containers_are_not_saved(self):
        for field in ('appliedOps', 'operationFingerprints', 'shopClaims', 'warDispatches', 'chat', 'identity'):
            for bad in ('{schemaVersion=99}', 'false', "'damaged'"):
                with self.subTest(field=field, bad=bad):
                    self.setUp()
                    self.seed(f'alliance.{field}={bad}')
                    original = dict(self.db.values)
                    self.lua.execute("""
                        local read=_EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
                        assert(not read.ok,read.code)
                    """)
                    self.assertEqual(self.db.values, original)
                    self.assertEqual(self.db.writes, [])

    def test_storage_identity_mismatch_cannot_be_recreated_or_written(self):
        self.seed("alliance.allianceId='OTHER';alliance.status='DISSOLVED'")
        original = dict(self.db.values)
        self.lua.execute("""
            local result=_EndgameApplicationLogic:CreateAlliance(owner,'A','new-create')
            assert(not result.ok and result.code=='ALLIANCE_ID_MISMATCH',result.code)
        """)
        self.assertEqual(self.db.values, original)
        self.assertEqual(self.db.writes, [])

    def test_unknown_lifecycle_state_is_rejected_before_activity_or_default_repair(self):
        for state in ('false', "'SUSPENDED_VNEXT'", "'active'", '{legacy=true}'):
            with self.subTest(state=state):
                self.setUp()
                self.seed(f'alliance.status={state}')
                original = dict(self.db.values)
                self.lua.execute("""
                    local read=_EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
                    assert(not read.ok and read.code=='ALLIANCE_PAYLOAD_INVALID',
                        'unknown lifecycle state was interpreted as an active alliance')
                """)
                self.assertEqual(self.db.values, original)
                self.assertEqual(self.db.writes, [])

        self.setUp()
        self.seed("alliance.schemaVersion=4;alliance.status=nil")
        self.lua.execute("""
            local loaded=_EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
            assert(loaded.ok and loaded.alliance.status=='ACTIVE',loaded.code)
            local reloaded=_EndgameAllianceCommandLogic:LoadAllianceAggregateRaw('A')
            assert(reloaded.ok and reloaded.alliance.status=='ACTIVE')
            assert(reloaded.alliance.appliedOps['donation-receipt'])
            assert(reloaded.alliance.shopClaims['unpaid-shop'].status=='RESERVED')
        """)

    def test_invalid_contribution_is_rejected_before_default_repair_or_activity_cas(self):
        for value in ('-1', '1.5', 'false', "'damaged'"):
            with self.subTest(value=value):
                self.setUp()
                self.seed(f'alliance.members.U1.contribution={value}')
                original = dict(self.db.values)
                self.lua.execute("""
                    local read=_EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
                    assert(not read.ok and read.code=='ALLIANCE_PAYLOAD_INVALID',read.code)
                """)
                self.assertEqual(self.db.values, original)
                self.assertEqual(self.db.writes, [])

    def test_invalid_public_identity_is_rejected_before_string_parsing_or_activity_cas(self):
        for value in ('false', '7', '{legacy=true}'):
            with self.subTest(value=value):
                self.setUp()
                self.seed(f'alliance.members.U1.publicId={value}')
                original = dict(self.db.values)
                self.lua.execute("""
                    local ok,read=pcall(function()
                        return _EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
                    end)
                    assert(ok and not read.ok and read.code=='ALLIANCE_PAYLOAD_INVALID',
                        'damaged public identity reached repair/string parsing')
                """)
                self.assertEqual(self.db.values, original)
                self.assertEqual(self.db.writes, [])

    def test_duplicate_public_id_cannot_choose_an_ambiguous_transfer_target(self):
        self.seed("""
            alliance.members.U2={publicId='M001',role='MEMBER',contribution=0,
                joinedAtUtcMs=1,lastActiveUtcMs=1,attendanceCount=0}
        """)
        original = dict(self.db.values)
        self.lua.execute("""
            local read=_EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
            assert(not read.ok and read.code=='ALLIANCE_PAYLOAD_INVALID','ambiguous member identity accepted')
        """)
        self.assertEqual(self.db.values, original)
        self.assertEqual(self.db.writes, [])

    def test_legacy_missing_public_id_is_supplemented_without_rewriting_existing_identity(self):
        self.seed("""
            alliance.schemaVersion=4;alliance.members.U1.publicId=''
            alliance.members.U2={publicId='legacy-member-ABC',role='MEMBER',contribution=12,
                joinedAtUtcMs=1,lastActiveUtcMs=1,attendanceCount=0,legacyReceipt='held-identity'}
        """)
        self.lua.execute("""
            local loaded=_EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
            assert(loaded.ok,loaded.code)
            local reloaded=_EndgameAllianceCommandLogic:LoadAllianceAggregateRaw('A')
            assert(reloaded.ok,reloaded.code)
            local data=reloaded.alliance
            assert(data.members.U1.publicId=='M002' and data.members.U2.publicId=='legacy-member-ABC')
            assert(data.members.U2.contribution==12 and data.members.U2.legacyReceipt=='held-identity')
            assert(data.shopClaims['unpaid-shop'].status=='RESERVED' and data.appliedOps['donation-receipt'])
            assert(data.warDispatches.W1.personalClaims.M001.operationId=='war-claim')
        """)

    def test_v4_read_supplement_save_reload_preserves_unpaid_claims_and_receipts(self):
        self.seed("alliance.schemaVersion=4;alliance.chat=nil;alliance.identity=nil")
        self.lua.execute("""
            local read=_EndgameAllianceCommandLogic:PrepareAllianceAggregate('A','U1',1000)
            assert(read.ok,read.code)
            local loaded=_EndgameAllianceCommandLogic:LoadAllianceAggregateRaw('A')
            assert(loaded.ok,loaded.code)
            assert(loaded.alliance.schemaVersion==5)
            assert(loaded.alliance.treasury==123 and loaded.alliance.members.U1.contribution==45)
            assert(loaded.alliance.appliedOps['donation-receipt']==true)
            assert(loaded.alliance.operationFingerprints['create-receipt']=='CREATE|A|U1')
            assert(loaded.alliance.shopClaims['unpaid-shop'].status=='RESERVED')
            assert(loaded.alliance.warDispatches.W1.personalClaims.M001.reward==10)
            assert(loaded.alliance.warOrder[1]=='W1')
            local prior=_HttpService:JSONEncode(loaded.alliance)
            assert(_AllianceLogic:EnsureSchema(loaded.alliance)~=nil)
            assert(_HttpService:JSONEncode(loaded.alliance)==prior,'repeated repair changed state')
        """)
        self.assertEqual([kind for kind, _name, _key in self.db.writes], ['cas'])

    def test_recreated_alliance_preserves_shop_delivery_authority_and_pending_grants(self):
        self.seed("""
            alliance.status='DISSOLVED';alliance.schemaVersion=4
            alliance.shopClaims['unpaid-shop']={status='RESERVED',itemId='shop-item',memberId='U1',
                operationFingerprint='SHOP|U1|shop-item',grantFingerprint='frozen-grant-v1',
                grant={expedition_token=20},cost=10}
            alliance.shopClaims['paid-shop']={status='DELIVERED',itemId='old-item',memberId='OLD_OWNER',
                operationFingerprint='SHOP|OLD_OWNER|old-item',grantFingerprint='retired-grant-v1',
                grant={expedition_token=30},cost=15}
            alliance.operationFingerprints['unpaid-shop']='SHOP|U1|shop-item'
            alliance.operationFingerprints['paid-shop']='SHOP|OLD_OWNER|old-item'
        """)
        self.lua.execute("""
            local result=_EndgameApplicationLogic:CreateAlliance(owner,'A','new-create-receipt')
            assert(result.ok,result.code)
            local loaded=_EndgameAllianceCommandLogic:LoadAllianceAggregateRaw('A')
            assert(loaded.ok,loaded.code)
            local unpaid=loaded.alliance.shopClaims['unpaid-shop']
            local paid=loaded.alliance.shopClaims['paid-shop']
            assert(unpaid and unpaid.status=='RESERVED','pending grant erased on recreation')
            assert(paid and paid.status=='DELIVERED','completion authority erased on recreation')
            assert(unpaid.grant.expedition_token==20 and unpaid.cost==10 and unpaid.grantFingerprint=='frozen-grant-v1')
            assert(paid.memberId=='OLD_OWNER' and paid.grant.expedition_token==30)
            assert(loaded.alliance.operationFingerprints['paid-shop']=='SHOP|OLD_OWNER|old-item')
            assert(loaded.alliance.appliedOps['donation-receipt'])
            assert(loaded.alliance.warDispatches.W1.personalClaims.M001.reward==10)
            local repeated=_EndgameApplicationLogic:CreateAlliance(owner,'A','new-create-receipt')
            assert(repeated.ok and repeated.duplicate)
        """)

    def test_recreation_keeps_weekly_completion_receipts_and_blocks_same_week_reward_replay(self):
        self.h.load_class('AllianceSocialDomainLogic', {'CompleteMissionForResolvedWeek'})
        self.seed("""
            alliance.status='DISSOLVED';alliance.schemaVersion=4
            alliance.weeklyMissionClaims={schemaVersion=1,W4={U1={['weekly-boss']=true},
                OLD_MEMBER={['weekly-boss']=true}},W5={U1={['weekly-boss']=true}}}
            alliance.missionWeekOrder={'W4','W5'}
        """)

        self.lua.execute("""
            _AllianceCatalogLogic.GetMissionByCanonicalId=function(_,id)
                return id=='weekly-boss' and {score=100} or nil
            end
            assert(_EndgameApplicationLogic:CreateAlliance(owner,'A','weekly-recreate').ok)
            local loaded=_EndgameAllianceCommandLogic:LoadAllianceAggregateRaw('A')
            assert(loaded.ok,loaded.code)
            local alliance=loaded.alliance
            assert(alliance.weeklyMissionClaims.W5 and alliance.weeklyMissionClaims.W5.U1['weekly-boss'],
                'weekly completion receipt erased on recreation')
            assert(alliance.weeklyMissionClaims.W4.OLD_MEMBER['weekly-boss'])
            assert(alliance.missionWeekOrder[1]=='W4' and alliance.missionWeekOrder[2]=='W5')
            local before=_HttpService:JSONEncode(alliance)
            local repeated=_AllianceSocialDomainLogic:CompleteMissionForResolvedWeek(alliance,'U1','weekly-boss',100,'W5')
            assert(repeated.ok and repeated.duplicate,'same-week mission paid again')
            assert(_HttpService:JSONEncode(alliance)==before,'repeat changed treasury/contribution/receipts')
            local replay=_EndgameApplicationLogic:CreateAlliance(owner,'A','weekly-recreate')
            assert(replay.ok and replay.duplicate)
        """)

    def test_recreation_retains_newest_ownership_events_after_legacy_history_exceeds_limit(self):
        self.seed("""
            alliance.status='DISSOLVED';alliance.schemaVersion=4
            local retained=_AllianceCatalogLogic:GetRuleInteger('OWNERSHIP_HISTORY_RETAINED')
            alliance.ownership.revision=retained+3
            alliance.ownership.history={}
            for revision=1,retained+3 do
                alliance.ownership.history[revision]={revision=revision,reason='MANUAL_TRANSFER',
                    previousOwnerPublicId='M'..revision,newOwnerPublicId='M'..(revision+1),
                    atUtcMs=revision,legacyEvidence='held-'..revision}
            end
        """)
        self.lua.execute("""
            local retained=_AllianceCatalogLogic:GetRuleInteger('OWNERSHIP_HISTORY_RETAINED')
            assert(_EndgameApplicationLogic:CreateAlliance(owner,'A','history-recreate').ok)
            local loaded=_EndgameAllianceCommandLogic:LoadAllianceAggregateRaw('A')
            assert(loaded.ok,loaded.code)
            local events=loaded.alliance.ownership.history
            assert(#events==retained and events[1].revision==4,
                'recreation discarded newest leadership evidence')
            assert(events[retained].revision==retained+3 and events[retained].legacyEvidence=='held-'..(retained+3))
            assert(loaded.alliance.ownership.revision==retained+4)
            assert(loaded.alliance.appliedOps['donation-receipt'])
            assert(loaded.alliance.shopClaims['unpaid-shop'].status=='RESERVED')
            local before=_HttpService:JSONEncode(loaded.alliance)
            local retry=_EndgameApplicationLogic:CreateAlliance(owner,'A','history-recreate')
            assert(retry.ok and retry.duplicate)
            local reloaded=_EndgameAllianceCommandLogic:LoadAllianceAggregateRaw('A')
            assert(reloaded.ok and _HttpService:JSONEncode(reloaded.alliance)==before)
        """)
    def test_transfer_replay_uses_frozen_public_request_after_target_left(self):
        self.addCleanup(setattr, self.lua.globals(), '_AllianceOwnershipDomainLogic',
                        self.lua.globals()._AllianceOwnershipDomainLogic)
        self.lua.globals()._AllianceOwnershipDomainLogic = self.h.load_class('AllianceOwnershipDomainLogic')
        self.seed("""
            alliance.members.U2={publicId='M002',role='MEMBER',contribution=0,
                joinedAtUtcMs=1,lastActiveUtcMs=1,attendanceCount=0}
            alliance.members.U3={publicId='M003',role='MEMBER',contribution=0,
                joinedAtUtcMs=1,lastActiveUtcMs=1,attendanceCount=0}
        """)
        self.lua.execute("""
            local command=_EndgameAllianceCommandLogic
            local first=command:ApplyAllianceCommand(alliance,'U1','TRANSFER_OWNER','M002',0,'original-transfer',1000)
            assert(first.ok and not first.duplicate and alliance.ownerId=='U2')
            assert(command:ApplyAllianceCommand(alliance,'U2','TRANSFER_OWNER','M003',0,'next-transfer',1000).ok)
            assert(_AllianceMemberIdentityDomainLogic:Leave(alliance,'U2',1000,'leave-target').ok)
            local saved=_SharedEndgameStorageLogic:CompareAndSwapAlliance('A',raw,alliance)
            assert(saved.ok,saved.code)
            local loaded=command:LoadAllianceAggregateRaw('A');assert(loaded.ok,loaded.code)
            alliance=loaded.alliance
            local before=_HttpService:JSONEncode(alliance)
            local replay=command:ApplyAllianceCommand(alliance,'U1','TRANSFER_OWNER','M002',0,'original-transfer',2000)
            assert(replay.ok and replay.duplicate,'completed transfer retry rejected after target departure')
            assert(_HttpService:JSONEncode(alliance)==before,'replay changed roles/revision/history/receipts')
            local conflict=command:ApplyAllianceCommand(alliance,'U1','TRANSFER_OWNER','M003',0,'original-transfer',2000)
            assert(not conflict.ok and conflict.code=='OPERATION_FINGERPRINT_CONFLICT')
            assert(_HttpService:JSONEncode(alliance)==before)
        """)

    def test_private_transfer_facade_keeps_released_fingerprint_and_manual_roles(self):
        self.addCleanup(setattr, self.lua.globals(), '_AllianceOwnershipDomainLogic',
                        self.lua.globals()._AllianceOwnershipDomainLogic)
        self.lua.globals()._AllianceOwnershipDomainLogic = self.h.load_class('AllianceOwnershipDomainLogic')
        self.seed("""
            alliance.members.U2={publicId='M002',role='MEMBER',contribution=0,
                joinedAtUtcMs=1,lastActiveUtcMs=1,attendanceCount=0}
        """)
        self.lua.execute("""
            local first=_AllianceLogic:TransferOwnership(alliance,'U1','U2',1000,'private-transfer')
            assert(first.ok and alliance.ownerId=='U2')
            assert(alliance.members.U1.role=='OFFICER' and alliance.members.U2.role=='OWNER')
            assert(alliance.ownership.revision==1 and alliance.ownership.history[1].reason=='MANUAL_TRANSFER')
            assert(alliance.operationFingerprints['private-transfer']=='TRANSFER_OWNER|A|U1|M002')
            local before=_HttpService:JSONEncode(alliance)
            local duplicate=_AllianceLogic:TransferOwnership(alliance,'U1','U2',1000,'private-transfer')
            assert(duplicate.ok and duplicate.duplicate and _HttpService:JSONEncode(alliance)==before)
        """)

    def test_public_dto_preserves_declared_fields_and_excludes_private_storage_extensions(self):
        self.addCleanup(setattr, self.lua.globals(), '_AllianceProjectionDomainLogic',
                        self.lua.globals()._AllianceProjectionDomainLogic)
        self.addCleanup(setattr, self.lua.globals(), '_AllianceWarDomainLogic',
                        self.lua.globals()._AllianceWarDomainLogic)
        self.lua.globals()._AllianceProjectionDomainLogic = self.h.load_class('AllianceProjectionDomainLogic')
        self.seed("""
            alliance.chat.messages={{messageId='MSG1',senderPublicId='M001',senderRole='OWNER',
                body='hello',sentAtUtcMs=1,senderProfileCode='SECRET_PROFILE',operationId='SECRET_OP'}}
            alliance.chat.notice={revision=1,message='notice',editorPublicId='M001',updatedAtUtcMs=1,
                editorProfileCode='SECRET_PROFILE'}
            alliance.ownership.history={{revision=1,reason='MANUAL_TRANSFER',previousOwnerPublicId='M004',
                newOwnerPublicId='M001',atUtcMs=1,previousOwnerId='SECRET_PROFILE',operationId='SECRET_OP'}}
            alliance.identity.selected={emblem='retired-emblem',hallBackground='old-hall',trophy='old-trophy',
                monument='old-monument',privateProfileCode='SECRET_PROFILE'}
            local war=alliance.warDispatches.W1
            war.partiesByMember={U1='M001'}
            war.personalScores={M001={resource=1,boss=2,exploration=3,survival=4,cooperation=5,total=15,
                privateProfileCode='SECRET_PROFILE',bossBreakdown={damage=1,tank=2,heal=3,
                    damageWeight=50,tankWeight=30,healWeight=20,privateProfileCode='SECRET_PROFILE'}}}
            war.sharedScores={resource=1,boss=2,exploration=3,survival=4,cooperation=5,
                privateProfileCode='SECRET_PROFILE'}
        """)
        self.lua.execute("""
            _AllianceWarDomainLogic={IsWarRecruitmentOpen=function() return false end}
            _AllianceAggregatePolicyLogic:EnsureSchema(alliance)
            local before=_HttpService:JSONEncode(alliance)
            local dto=_AllianceProjectionDomainLogic:BuildClientDto(alliance,'U1')
            local encoded=_HttpService:JSONEncode(dto)
            assert(not string.find(encoded,'SECRET_',1,true),'private storage extension escaped through public DTO')
            assert(dto.social.chat[1].body=='hello' and dto.social.chat[1].messageId=='MSG1')
            assert(dto.social.notice.message=='notice' and dto.social.notice.revision==1)
            assert(dto.ownership.lastChange.previousOwnerPublicId=='M004')
            assert(dto.identity.selected.emblem=='retired-emblem' and dto.identity.selected.monument=='old-monument')
            assert(dto.latestWar.personalScore.total==15 and dto.latestWar.sharedScores.cooperation==5)
            assert(dto.latestWar.personalScore.bossBreakdown.damageWeight==50)
            assert(_HttpService:JSONEncode(alliance)==before,'public projection erased private stored evidence')
            local direct=_EndgameAllianceCommandLogic:ToAllianceClientResult({ok=true,code='OK',reward=77,score=15,
                scoreBreakdown=alliance.warDispatches.W1.personalScores.M001},'U1')
            assert(not string.find(_HttpService:JSONEncode(direct),'SECRET_',1,true),
                'direct claim result bypassed score DTO contract')
            assert(direct.reward==77 and direct.score==15 and direct.scoreBreakdown.total==15)
            direct.scoreBreakdown.bossBreakdown.damage=999
            assert(alliance.warDispatches.W1.personalScores.M001.bossBreakdown.damage==1,
                'claim score DTO aliases stored evidence')
            local outsider=_AllianceProjectionDomainLogic:BuildClientDto(alliance,'NOT_MEMBER')
            assert(#outsider.social.chat==0 and outsider.social.notice.message=='' and #outsider.wars==0)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
