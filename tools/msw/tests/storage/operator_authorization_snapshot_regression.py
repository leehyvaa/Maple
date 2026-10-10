"""Compound operator permissions use one current durable roster snapshot.

Executes actual authorization/role mapping; roster and authenticated user are ports.
Released legacy capability rows remain readable; no live roster is accessed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorAuthorizationSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorAuthorizationLogic')
        self.h.lua.execute(r'''
            auth=_OperatorAuthorizationLogic
            rosterReads=0; rows={}; unavailable=false
            _UserService={GetUserEntityByUserId=function(_, user)
                if user=='operator' then return {PlayerComponent={ProfileCode='snapshot-profile'}} end
                return nil
            end}
            _OperatorRosterStorageLogic={Resolve=function(_, user, profile)
                assert(user=='operator' and profile=='snapshot-profile')
                rosterReads=rosterReads+1
                if unavailable then return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'} end
                local entry=rows[math.min(rosterReads,#rows)]
                if entry==nil or entry.enabled~=true then return {ok=false,code='FORBIDDEN'} end
                return {ok=true,code='OK',entry=entry}
            end}
            function legacy(caps) return {schemaVersion=1,enabled=true,capabilities=caps} end
        ''')

    def test_support_and_account_permissions_cannot_be_combined_across_two_rows(self):
        self.h.lua.execute(r'''
            rows={legacy({SUPPORT_READ=true}),legacy({ACCOUNT_READ=true})}
            assert(not auth:CanReadSupportCase('operator'),
                'permissions from two incompatible roster reads were combined')
            assert(rosterReads==1,'compound authorization must resolve one current entry')
        ''')

    def test_legacy_combined_all_and_current_roles_keep_one_read_permission(self):
        self.h.lua.execute(r'''
            for _, entry in ipairs({legacy({SUPPORT_READ=true,ACCOUNT_READ=true}),legacy({ALL=true}),
                {enabled=true,roles={SUPPORT=true}}, {enabled=true,roles={SECURITY_ADMIN=true}}}) do
                rows={entry}; rosterReads=0
                assert(auth:CanReadSupportCase('operator'))
                assert(rosterReads==1)
            end
        ''')

    def test_next_call_observes_revocation_and_roster_failure_without_reusing_a_snapshot(self):
        self.h.lua.execute(r'''
            rows={legacy({SUPPORT_READ=true,ACCOUNT_READ=true}),{enabled=false,capabilities={ALL=true}}}
            assert(auth:CanReadSupportCase('operator'))
            assert(not auth:CanReadSupportCase('operator') and rosterReads==2)
            unavailable=true
            assert(not auth:CanReadSupportCase('operator') and rosterReads==3)
        ''')

    def test_boolean_capability_queries_preserve_invalid_input_denials_and_legacy_all(self):
        self.h.lua.execute(r'''
            rows={legacy({ALL=true})}
            assert(not auth:HasCapability('operator','') and not auth:HasCapability('operator',nil))
            assert(rosterReads==0)
            assert(auth:HasCapability('operator','ACCOUNT_READ') and rosterReads==1)
            unavailable=true
            assert(not auth:HasCapability('operator','ACCOUNT_READ') and rosterReads==2)
            assert(not auth:HasCapability('departed','ACCOUNT_READ') and rosterReads==2)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
