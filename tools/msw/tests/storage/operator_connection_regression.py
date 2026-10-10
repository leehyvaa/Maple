"""Execute the real connection application against isolated storage/HTTP/auth ports."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

h = create_harness()
h.load_class('OperatorConnectionLogic')
h.load_class('OperatorConnectionStorageLogic')
h.load_class('LiveOpsTransportStorageLogic', {'InvalidateConfiguration'})
h.lua.execute(r'''
token = string.rep('a', 48)
allowed, feature, published = true, true, true
readError, writeError, httpFail, revokeAt, auditFail, conflict = 0, 0, false, '', false, false
raw, writes, calls, audits = '', 0, 0, {}
Environment = {WorldId='test-world', IsPublishedPlay=function() return published end}
_UtilLogic = {ElapsedSeconds=100, NewGuid=function() return 'probe' end}
_OperatorFeatureGateSupportLogic = {IsEnabled=function() return feature end}
_OperationalFlagLogic = {IsSnapshotVerified=function() return true end}
_OperatorAuthorizationLogic = {ResolveCapability=function(_, _, cap) return {ok=allowed and cap=='SECURITY_ADMIN',code='FORBIDDEN'} end}
_OperatorAuditStorageLogic = {Record=function(_, user, action, target, ok, code)
 table.insert(audits, {action=action,target=target,code=code})
 if revokeAt=='audit' then allowed=false end
 return {ok=not auditFail}
end}
HttpContentType = {ApplicationJson=1}
_DataStorageService = {GetGlobalDataStorage=function(_, name)
 assert(name=='DE_LIVEOPS_TRANSPORT_PRIVATE_V1')
 return {
  GetAndWait=function() if revokeAt=='read' then allowed=false end return readError,raw end,
  SetAndWait=function(_, key, value) writes=writes+1 if writeError==0 then raw=value end return writeError end,
  UpdateAndWait=function(_, key, expected, value)
   writes=writes+1
   if expected~=raw then return 1,raw end
   if writeError==0 then raw=value end
   return writeError,raw
  end
 }
end}
_HttpService.PostAndWait=function(_, url, body, kind, headers)
 calls=calls+1
 assert(url=='https://dungeonexplorers-liveops.duckdns.org/checkpoint')
 assert(headers.Authorization=='Bearer '..token)
 local doc=_HttpService:JSONDecode(body)
 assert(doc.environment==(published and 'PUBLISHED' or 'MAKER'))
 assert(doc.worldId=='test-world' and doc.profileCode=='')
 assert(not string.find(body,token,1,true))
 if revokeAt=='http' then allowed=false end
 if conflict then raw='concurrent-config' end
 if httpFail then error('secret HTTP exception '..token) end
 return _HttpService:JSONEncode({ok=true,present=false,count=0,failed=0})
end
function run(verb, value)
 _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+3
 local r=_OperatorConnectionLogic:Execute('operator',{verb=verb,token=value})
 assert(not string.find(_HttpService:JSONEncode(r),token,1,true))
 assert(not string.find(_HttpService:JSONEncode(audits),token,1,true))
 return r
end
local r=run('STATUS') assert(r.ok and not r.configured and r.environment=='PUBLISHED' and calls==0)
allowed=false r=run('SAVE',token) assert(r.code=='OPERATOR_FORBIDDEN' and writes==0 and calls==0)
allowed=true feature=false r=run('SAVE',token) assert(r.code=='FEATURE_DISABLED' and r.environment=='PUBLISHED') feature=true
r=run('SAVE','short') assert(r.code=='CONNECTION_TOKEN_REQUIRED' and writes==0)
httpFail=true r=run('SAVE',token) assert(r.code=='CONNECTION_CHECK_FAILED' and writes==0) httpFail=false
readError=9 r=run('SAVE',token) assert(r.code=='CONNECTION_STORAGE_READ_FAILED' and writes==0) readError=0
for _, phase in ipairs({'read','http','audit'}) do
 revokeAt=phase allowed=true r=run('SAVE',token)
 assert(r.code=='OPERATOR_FORBIDDEN' and writes==0)
end
revokeAt='' allowed=true auditFail=true r=run('SAVE',token) assert(r.code=='CONNECTION_AUDIT_FAILED' and writes==0) auditFail=false
-- A cached VALID configuration that would otherwise be served until nextConfig.
local transport=_LiveOpsTransportStorageLogic._T
transport.config={enabled=false} transport.configStatus='VALID' transport.nextConfig=99999 transport.configBackoff=7
local generationBefore=transport.configGeneration or 0
r=run('SAVE',token) assert(r.ok and r.code=='CONNECTION_SAVED' and r.verified and writes==1)
-- Since 1cc6a43c invalidation is status/generation gated (Configuration() serves _T.config only while VALID):
-- the old cache can no longer be served, the next read is immediate, and older in-flight reads cannot publish.
assert(transport.configStatus~='VALID' and transport.nextConfig==0 and transport.configBackoff==0)
assert(transport.configGeneration==generationBefore+1)
local saved=_HttpService:JSONDecode(raw) assert(saved.enabled and not saved.allowMaker and saved.token==token)
r=run('CHECK') assert(r.ok and r.verified and writes==1)
r=run('STATUS') assert(r.configured and not r.verified)
local before=raw httpFail=true r=run('SAVE',token) assert(not r.ok and raw==before) httpFail=false
conflict=true r=run('SAVE',token) assert(r.code=='CONNECTION_SAVE_UNCONFIRMED' and raw=='concurrent-config') conflict=false raw=before
writeError=1 r=run('SAVE',token) assert(r.code=='CONNECTION_SAVE_UNCONFIRMED' and raw==before) writeError=0
published=false raw='' r=run('SAVE',token) assert(r.ok and r.environment=='MAKER')
assert(_HttpService:JSONDecode(raw).allowMaker)
assert(_OperatorConnectionLogic:Execute('operator',{verb='STATUS'}).code=='RATE_LIMITED')
_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+3
local spoof=_OperatorConnectionLogic:Execute('operator',{verb='STATUS',environment='PUBLISHED',url='https://wrong.invalid'})
assert(spoof.environment=='MAKER' and spoof.origin=='https://dungeonexplorers-liveops.duckdns.org')
local compatible=_HttpService:JSONDecode(raw) compatible.url=compatible.url..'/' raw=_HttpService:JSONEncode(compatible)
assert(run('STATUS').configured)
_OperatorConnectionLogic._T.busy=true r=run('SAVE',token) assert(r.code=='CONNECTION_BUSY')
print('PASS connection auth, environment, no-data probe, validation, revocation, audit, cache, preservation, secret-free DTO')
''')
