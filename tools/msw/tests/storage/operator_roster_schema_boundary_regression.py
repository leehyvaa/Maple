"""Canonical roster dictionaries are validated before authorization or migration.

Actual v1/v2 migration, JSON-safe writer and policy run against synthetic CAS ports.
No native storage/Maker or real operator account is accessed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import operator_roster_migration_regression as fixture_module


class OperatorRosterSchemaBoundaryTests(unittest.TestCase):
    def setUp(self):
        fixture=fixture_module.OperatorRosterMigrationTests()
        fixture.setUp()
        self.h,self.lua=fixture.h,fixture.lua

    def test_array_entries_never_migrate_then_grant_an_entry_the_writer_dropped(self):
        self.lua.execute(r'''
            local body=document()
            body.entries={{enabled=true,roles={READ=true},expiresAtUtcMs=0}}
            stored['roster:v2']=_HttpService:JSONEncode(body)
            local before=stored['roster:v2']
            local resolved=auth:ResolveCapability('legacy-user','LIVEOPS_FLAG_WRITE')
            assert(not resolved.ok and resolved.code=='OPERATOR_AUTH_UNAVAILABLE',
                'malformed canonical dictionary became a transient legacy grant')
            assert(stored['roster:v2']==before and casCalls==0,
                'invalid canonical document must be preserved rather than rewritten')
        ''')

    def test_invalid_entry_or_approval_shape_is_rejected_at_the_read_boundary(self):
        self.lua.execute(r'''
            for _, defect in ipairs({'ENTRY','ROLES','EXPIRY','REVISION','GRANT','GRANT_ARRAY','REVOKE','REQUESTER'}) do
                seed(); local body=document()
                if defect=='ENTRY' then body.entries.target=true end
                if defect=='ROLES' then body.entries.admin.roles='SECURITY_ADMIN' end
                if defect=='EXPIRY' then body.entries.admin.expiresAtUtcMs='invalid-time' end
                if defect=='REVISION' then body.revision='invalid-revision' end
                if defect=='GRANT' then body.pendingAdminGrants.target=false end
                if defect=='GRANT_ARRAY' then body.pendingAdminGrants={{requestedByProfileCode='admin',expiresAtUtcMs=200000}} end
                if defect=='REVOKE' then body.pendingAdminRevokes.target={expiresAtUtcMs='invalid-time'} end
                if defect=='REQUESTER' then body.pendingAdminGrants.target={requestedByProfileCode=17,expiresAtUtcMs=200000} end
                local raw=_HttpService:JSONEncode(body); stored['roster:v2']=raw; casCalls=0
                local loaded=roster:LoadDocument()
                assert(not loaded.ok and loaded.code=='ROSTER_SCHEMA_INVALID','invalid nested shape escaped DecodeDocument')
                local result=roster:ApplyRoleChange('admin','target','READ','controlled schema review')
                assert(not result.ok and result.code=='ROSTER_SCHEMA_INVALID')
                assert(casCalls==0 and stored['roster:v2']==raw)
            end
        ''')

    def test_released_omitted_empty_maps_revocation_rows_and_unknown_fields_remain_readable(self):
        self.lua.execute(r'''
            local body=document()
            body.pendingAdminGrants=nil; body.pendingAdminRevokes=nil
            body.entries.revoked={enabled=false}
            body.entries.admin.createdAtUtcMs=123.5
            body.extension={receipt='preserved-original',flag=false}
            stored['roster:v2']=roster:EncodeDocument(body)
            local before=stored['roster:v2']
            local loaded=roster:LoadDocument()
            assert(loaded.ok and loaded.data.entries.revoked.enabled==false)
            assert(type(loaded.data.pendingAdminGrants)=='table' and type(loaded.data.pendingAdminRevokes)=='table')
            assert(loaded.data.extension.flag==false and stored['roster:v2']==before)
            local changed=roster:ApplyRoleChange('admin','new-profile','READ','controlled schema review')
            assert(changed.ok)
            local reloaded=roster:LoadDocument()
            assert(reloaded.ok and reloaded.data.entries.revoked.enabled==false)
            assert(reloaded.data.extension.receipt=='preserved-original' and reloaded.data.extension.flag==false)
            assert(stored['operator:legacy-user']~=nil,'released v1 source remains intact')
        ''')

    def test_invalid_legacy_flags_never_poison_the_canonical_document_during_import(self):
        self.lua.execute(r'''
            for _, capabilities in ipairs({{ALL='true'}, {ALL=17}, {true}}) do
                seed(); casCalls=0
                stored['operator:legacy-user']=_HttpService:JSONEncode({schemaVersion=1,enabled=true,capabilities=capabilities})
                local canonicalBefore,legacyBefore=stored['roster:v2'],stored['operator:legacy-user']
                local resolved=auth:ResolveCapability('legacy-user','OPERATOR_READ')
                assert(not resolved.ok and resolved.code=='OPERATOR_AUTH_UNAVAILABLE',
                    'invalid v1 permission map was imported as a canonical grant')
                assert(stored['roster:v2']==canonicalBefore and stored['operator:legacy-user']==legacyBefore and casCalls==0)
            end
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
