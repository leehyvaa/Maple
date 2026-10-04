"""Authored operator roster migration and revocation against synthetic CAS storage.

No real roster, account, privilege or DataStorage is changed. The storage port
injects races and write failures; migration and authorization are real mLua.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorRosterMigrationTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('OperatorRosterStorageLogic', 'OperatorAuthorizationLogic', 'MasterDataValueLogic', 'OperationsPolicyCatalogLogic'):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute('''
            now=100000; casCalls=0; casFailure=false; raceEntry=nil; raceActorEntry=nil
            _UtcSchedulePolicyLogic.NowUtcMs=function()return now end
            _SharedStoragePolicyCatalogLogic={WaitBeforeCasRetry=function()end}
            stored={}
            function seed()
                stored['roster:v2']=_HttpService:JSONEncode({schemaVersion=2,revision=1,
                    entries={admin={enabled=true,roles={SECURITY_ADMIN=true},expiresAtUtcMs=0}},
                    pendingAdminGrants={},pendingAdminRevokes={}})
                stored['operator:legacy-user']=_HttpService:JSONEncode({schemaVersion=1,enabled=true,capabilities={ALL=true}})
            end
            seed()
            function document()return _OperatorRosterStorageLogic:DecodeDocument(stored['roster:v2'])end
            _SharedStorageLogic={Get=function(_,name,key)
                assert(name=='DE_OPERATOR_ROSTER_V1')
                return {ok=true,value=stored[key]or'',stale=false}
            end,CompareAndSwap=function(_,name,key,previous,raw)
                casCalls=casCalls+1
                if raceEntry~=nil or raceActorEntry~=nil then
                    local data=document()
                    if raceEntry~=nil then data.entries.target=raceEntry end
                    if raceActorEntry~=nil then data.entries.admin=raceActorEntry end
                    data.revision=data.revision+1
                    stored[key]=_HttpService:JSONEncode(data); raceEntry=nil; raceActorEntry=nil
                    return {ok=false,conflict=true,code='CAS_CONFLICT'}
                end
                if casFailure then return {ok=false,code='CAS_FAILED'}end
                assert(stored[key]==previous,'stale roster write')
                stored[key]=raw; return {ok=true}
            end}
            _UserService={GetUserEntityByUserId=function(_,id)
                if id=='legacy-user' then return {PlayerComponent={ProfileCode='target'}}end
            end}
            roster=_OperatorRosterStorageLogic; auth=_OperatorAuthorizationLogic
        ''')

    def test_successful_legacy_import_keeps_existing_capabilities(self):
        self.lua.execute('''
            assert(auth:HasCapability('legacy-user','LIVEOPS_FLAG_WRITE'))
            assert(document().entries.target.roles.LEGACY and casCalls==1)
        ''')

    def test_existing_canonical_revocation_never_falls_back_to_legacy(self):
        self.lua.execute('''
            local data=document(); data.entries.target={enabled=false,roles={}}
            stored['roster:v2']=_HttpService:JSONEncode(data)
            assert(not auth:IsAuthorized('legacy-user') and casCalls==0)
        ''')

    def test_revocation_racing_legacy_import_cannot_restore_authority(self):
        self.lua.execute('''
            raceEntry={enabled=false,roles={}}
            assert(not auth:IsAuthorized('legacy-user'),'raced revocation fell back to the old grant')
            assert(document().entries.target.enabled==false and casCalls==1)
        ''')

    def test_import_write_failure_denies_instead_of_using_legacy_grant(self):
        self.lua.execute('''
            casFailure=true
            assert(not auth:IsAuthorized('legacy-user'),'failed canonical migration reused old authority')
            assert(document().entries.target==nil and casCalls==1)
        ''')

    def test_concurrent_canonical_role_reduction_keeps_the_reduced_role(self):
        self.lua.execute('''
            raceEntry={enabled=true,roles={READ=true},expiresAtUtcMs=0}
            assert(not auth:HasCapability('legacy-user','LIVEOPS_FLAG_WRITE'))
            assert(auth:HasCapability('legacy-user','OPERATOR_READ'))
        ''')

    def test_revoke_before_first_legacy_login_records_a_canonical_denial(self):
        self.lua.execute('''
            local result=roster:ApplyRoleChange('admin','target','REVOKE','revoke before migration')
            assert(result.ok,result.code)
            assert(document().entries.target~=nil and document().entries.target.enabled==false,
                'revoking a not-yet-migrated operator saved no canonical denial')
            assert(not auth:IsAuthorized('legacy-user'))
        ''')

    def test_new_revocation_rows_obey_the_roster_capacity(self):
        self.lua.execute('''
            local data=document()
            for i=2,roster:GetPolicy().OPS_ROSTER_MAX do
                data.entries['other-'..i]={enabled=true,roles={READ=true},expiresAtUtcMs=0}
            end
            stored['roster:v2']=_HttpService:JSONEncode(data)
            local result=roster:ApplyRoleChange('admin','target','REVOKE','capacity test')
            assert(not result.ok and result.code=='ROSTER_FULL' and casCalls==0)
            assert(not auth:IsAuthorized('legacy-user'),'full roster bypassed canonical migration')
        ''')

    def test_legacy_read_compatibility_remains_when_v2_document_is_absent(self):
        self.lua.execute('''
            stored['roster:v2']=nil
            assert(auth:HasCapability('legacy-user','LIVEOPS_FLAG_WRITE') and casCalls==0)
        ''')

    def test_revoking_an_inactive_entry_also_cancels_pending_approvals(self):
        self.lua.execute('''
            local data=document(); data.entries.target={enabled=false,roles={}}
            data.pendingAdminGrants.target={requestedByProfileCode='admin',expiresAtUtcMs=now+1000}
            stored['roster:v2']=_HttpService:JSONEncode(data)
            local result=roster:ApplyRoleChange('admin','target','REVOKE','cancel obsolete grant')
            assert(result.ok and casCalls==1)
            assert(document().pendingAdminGrants.target==nil and not auth:IsAuthorized('legacy-user'))
        ''')

    def test_last_security_admin_cannot_be_revoked(self):
        self.lua.execute('''
            local result=roster:ApplyRoleChange('admin','admin','REVOKE','last administrator')
            assert(not result.ok and result.code=='LAST_SECURITY_ADMIN' and casCalls==0)
        ''')

    def test_first_joint_admin_is_immediate_and_next_requires_distinct_approvers(self):
        self.lua.execute('''
            local first=roster:ApplyRoleChange('admin','joint','SECURITY_ADMIN','first joint admin')
            assert(first.ok and not first.approvalPending and first.securityAdminCount==2)
            local pending=roster:ApplyRoleChange('admin','target','SECURITY_ADMIN','third admin')
            assert(pending.ok and pending.approvalPending and document().entries.target==nil)
            local writes=casCalls
            local repeated=roster:ApplyRoleChange('admin','target','SECURITY_ADMIN','repeat vote')
            assert(repeated.approvalPending and casCalls==writes and document().entries.target==nil)
            local approved=roster:ApplyRoleChange('joint','target','SECURITY_ADMIN','approve third')
            assert(approved.ok and not approved.approvalPending and approved.securityAdminCount==3)
            assert(document().entries.target.requestedByProfileCode=='admin')
            assert(document().entries.target.approvedByProfileCode=='joint')
        ''')

    def test_security_revoke_requires_two_votes_and_preserves_operating_role(self):
        self.lua.execute('''
            assert(roster:ApplyRoleChange('admin','target','SECURITY_ADMIN','joint admin').ok)
            local pending=roster:ApplyRoleChange('admin','target','SECURITY_REVOKE','remove security role')
            assert(pending.approvalPending and document().entries.target.roles.SECURITY_ADMIN)
            local repeated=roster:ApplyRoleChange('admin','target','SECURITY_REVOKE','repeat vote')
            assert(repeated.approvalPending and document().entries.target.roles.SECURITY_ADMIN)
            local approved=roster:ApplyRoleChange('target','target','SECURITY_REVOKE','confirm removal')
            assert(approved.ok and not approved.approvalPending and approved.securityAdminCount==1)
            assert(document().entries.target.enabled and document().entries.target.roles.OPERATIONS)
            assert(not document().entries.target.roles.SECURITY_ADMIN)
            assert(auth:HasCapability('legacy-user','LIVEOPS_FLAG_WRITE'))
            assert(not auth:HasCapability('legacy-user','SECURITY_ADMIN'))
        ''')

    def test_full_admin_revoke_requires_approval_then_denies_legacy_authority(self):
        self.lua.execute('''
            assert(roster:ApplyRoleChange('admin','target','SECURITY_ADMIN','joint admin').ok)
            local pending=roster:ApplyRoleChange('admin','target','REVOKE','full revoke')
            assert(pending.approvalPending and auth:IsAuthorized('legacy-user'))
            local approved=roster:ApplyRoleChange('target','target','REVOKE','confirm removal')
            assert(approved.ok and not approved.approvalPending and approved.securityAdminCount==1)
            assert(document().entries.target.enabled==false and not auth:IsAuthorized('legacy-user'))
            assert(document().pendingAdminRevokes.target==nil)
        ''')

    def test_different_revoke_scope_cannot_reuse_the_previous_vote(self):
        self.lua.execute('''
            assert(roster:ApplyRoleChange('admin','target','SECURITY_ADMIN','joint admin').ok)
            assert(roster:ApplyRoleChange('admin','target','SECURITY_REVOKE','security only').approvalPending)
            local changed=roster:ApplyRoleChange('target','target','REVOKE','all roles')
            assert(changed.approvalPending and document().entries.target.enabled)
            assert(document().pendingAdminRevokes.target.requestedByProfileCode=='target')
            assert(document().pendingAdminRevokes.target.role=='REVOKE')
        ''')

    def test_expired_first_vote_starts_a_new_approval(self):
        self.lua.execute('''
            assert(roster:ApplyRoleChange('admin','joint','SECURITY_ADMIN','joint admin').ok)
            assert(roster:ApplyRoleChange('admin','target','SECURITY_ADMIN','third admin').approvalPending)
            now=document().pendingAdminGrants.target.expiresAtUtcMs
            local result=roster:ApplyRoleChange('joint','target','SECURITY_ADMIN','after expiry')
            assert(result.approvalPending and document().entries.target==nil)
            assert(document().pendingAdminGrants.target.requestedByProfileCode=='joint')
        ''')

    def test_revoked_first_approver_cannot_supply_the_second_vote(self):
        self.lua.execute('''
            local data=document()
            for _,id in ipairs({'joint','third'}) do
                data.entries[id]={enabled=true,roles={SECURITY_ADMIN=true},expiresAtUtcMs=0}
            end
            stored['roster:v2']=_HttpService:JSONEncode(data)
            assert(roster:ApplyRoleChange('admin','target','SECURITY_ADMIN','new admin').approvalPending)
            assert(roster:ApplyRoleChange('joint','admin','REVOKE','revoke requester').approvalPending)
            assert(roster:ApplyRoleChange('third','admin','REVOKE','confirm requester removal').ok)
            local result=roster:ApplyRoleChange('joint','target','SECURITY_ADMIN','new first vote')
            assert(result.approvalPending and document().entries.target==nil)
            assert(document().pendingAdminGrants.target.requestedByProfileCode=='joint')
        ''')

    def _check_first_vote_is_not_revived_after_reappointment(self, approval_role):
        self.lua.globals().approvalRole = approval_role
        self.lua.execute('''
            local data=document()
            for _,id in ipairs({'joint','third'}) do
                data.entries[id]={enabled=true,roles={SECURITY_ADMIN=true},expiresAtUtcMs=0}
            end
            stored['roster:v2']=_HttpService:JSONEncode(data)
            local subject=approvalRole=='SECURITY_ADMIN' and 'target' or 'third'
            local pendingMap=approvalRole=='SECURITY_ADMIN' and 'pendingAdminGrants' or 'pendingAdminRevokes'
            assert(roster:ApplyRoleChange('admin',subject,approvalRole,'old first vote').approvalPending)
            assert(document()[pendingMap][subject].requestedByProfileCode=='admin')
            assert(roster:ApplyRoleChange('joint','admin','REVOKE','remove first approver').approvalPending)
            assert(roster:ApplyRoleChange('third','admin','REVOKE','confirm first approver removal').ok)
            assert(not document().entries.admin.enabled)
            assert(document()[pendingMap][subject]==nil,'withdrawal must cancel its old first vote in the same CAS')
            now=now+100
            assert(roster:ApplyRoleChange('joint','admin','SECURITY_ADMIN','reappoint removed admin').approvalPending)
            assert(roster:ApplyRoleChange('third','admin','SECURITY_ADMIN','confirm reappointment').ok)
            assert(document().entries.admin.enabled and document().entries.admin.roles.SECURITY_ADMIN)
            assert(document()[pendingMap][subject]==nil,'old vote survived first approver removal and reappointment')
            local fresh=roster:ApplyRoleChange('joint',subject,approvalRole,'new first vote')
            assert(fresh.ok and fresh.approvalPending, fresh.code)
            assert(document()[pendingMap][subject].requestedByProfileCode=='joint')
            if approvalRole=='SECURITY_ADMIN' then
                assert(document().entries.target==nil)
            else
                assert(document().entries.third.roles.SECURITY_ADMIN)
            end
            local approved=roster:ApplyRoleChange('third',subject,approvalRole,'new second vote')
            assert(approved.ok and not approved.approvalPending, approved.code)
            assert(document().entries[subject].requestedByProfileCode=='joint')
            assert(document().entries[subject].approvedByProfileCode=='third')
        ''')

    def test_old_admin_grant_vote_is_not_revived_after_approver_reappointment(self):
        self._check_first_vote_is_not_revived_after_reappointment('SECURITY_ADMIN')

    def test_old_admin_revoke_vote_is_not_revived_after_approver_reappointment(self):
        self._check_first_vote_is_not_revived_after_reappointment('SECURITY_REVOKE')

    def test_role_write_failure_leaves_persisted_authority_unchanged(self):
        self.lua.execute('''
            casFailure=true
            local result=roster:ApplyRoleChange('admin','target','READ','failed write')
            assert(not result.ok and result.code=='CAS_FAILED' and casCalls==1)
            assert(document().entries.target==nil)
        ''')

    def test_cas_retry_rechecks_the_actor_after_concurrent_revocation(self):
        self.lua.execute('''
            raceActorEntry={enabled=false,roles={}}
            local result=roster:ApplyRoleChange('admin','target','READ','racing write')
            assert(not result.ok and result.code=='SECURITY_ADMIN_REQUIRED' and casCalls==1)
            assert(document().entries.target==nil and document().entries.admin.enabled==false)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
