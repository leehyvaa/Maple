"""Read-only review probes of authored operator methods. No Maker, DB, or HTTP I/O.

Run from the repository root with python -B. Only this review directory receives
new evidence; production, test, CSV, and existing evidence files are not changed.
The source is executed with explicit native/auth/clock/transport/summary ports.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path.cwd()
assert (ROOT / 'RootDesk/MyDesk').is_dir(), 'Run from the repository root'
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import property_initializers, lower_continue

PATHS = {
    'OperatorPlayerDirectoryLogic': 'RootDesk/MyDesk/Operator/Application/OperatorPlayerDirectoryLogic.mlua',
    'OperatorPlayerDetailLogic': 'RootDesk/MyDesk/Operator/Application/OperatorPlayerDetailLogic.mlua',
    'OperatorPlayerManagementUILogic': 'RootDesk/MyDesk/Operator/UI/OperatorPlayerManagementUILogic.mlua',
    'OperationsAdminUILogic': 'RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua',
    'OperatorAccountFieldCatalogLogic': 'RootDesk/MyDesk/Operator/Catalog/OperatorAccountFieldCatalogLogic.mlua',
    'OperatorInspectionPolicyLogic': 'RootDesk/MyDesk/Operator/Policy/OperatorInspectionPolicyLogic.mlua',
    'GameRequestBridgeOperatorLogic': 'RootDesk/MyDesk/Shared/Networking/GameRequestBridgeOperatorLogic.mlua',
}
SELECT = {
    'OperationsAdminUILogic': {'SelectRow', 'RefreshSelection', 'PrepareApply', 'Copy'},
    'OperatorInspectionPolicyLogic': {'IsProfileCode'},
    'GameRequestBridgeOperatorLogic': {'ListPlayers', 'GetPlayerDetail'},
}
METHOD = re.compile(r'^(?P<indent>[\t ]*)(?:method\s+\w+|handler)\s+(?P<name>\w+)\((?P<params>.*?)\)\s*\n(?P<body>.*?)^(?P=indent)end\s*$', re.M | re.S)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def setup(sources, count):
    lua = LuaRuntime(unpack_returned_tuples=True, max_memory=32 * 1024 * 1024)

    def py(value):
        if lua_type(value) != 'table':
            return value
        pairs = dict(value.items())
        if pairs and set(pairs) == set(range(1, len(pairs) + 1)):
            return [py(pairs[i]) for i in range(1, len(pairs) + 1)]
        return {str(k): py(v) for k, v in pairs.items()}

    http = lua.table()
    http.JSONEncode = lambda _, value: json.dumps(py(value), separators=(',', ':'), ensure_ascii=False)
    http.JSONDecode = lambda _, value: lua.table_from(json.loads(value), recursive=True)
    lua.globals()._HttpService = http
    lua.execute('function isvalid(v) return type(v)=="table" and not v.destroyed end; function log(...) end; function log_warning(...) end')
    for name, raw in sources.items():
        text = raw.decode('utf-8-sig')
        obj = lua.table_from({'_T': lua.table()})
        lua.globals()['_' + name] = obj
        for field, expression in property_initializers(text):
            obj[field] = lua.eval(expression)
        compiled = 0
        for match in METHOD.finditer(text):
            method = match['name']
            if name in SELECT and method not in SELECT[name]:
                continue
            params = [p.strip().split()[-1] for p in match['params'].split(',') if p.strip()]
            body = lower_continue(match['body'])
            obj[method] = lua.eval('function(self' + (',' + ','.join(params) if params else '') + ')\n' + body + '\nend')
            compiled += 1
        assert compiled > 0, name
    lua.globals().ACCOUNT_COUNT = count
    lua.execute('''
        local seq = 0
        _UtilLogic = { ElapsedSeconds = 100, NewGuid = function() seq = seq + 1 return 'test-guid-'..seq end }
        _UtcSchedulePolicyLogic = { NowUtcMs = function() return _UtilLogic.ElapsedSeconds * 1000 end }
        _OperatorAuthorizationLogic = { HasCapability = function() return true end }
        _OperationalFlagLogic = { IsFeatureEnabled = function() return true end }
        _PresentationCopyCatalogLogic = { Text = function(_, key) return key end }
        _GameRequestBridgeSupportLogic = {
            AuthorizeRead = function() return 'OK' end,
            DecodeRequestJson = function(_, raw) return _HttpService:JSONDecode(raw) end
        }
        db = {}; stores = {}; readCount = 0
        for i = 1, ACCOUNT_COUNT do
            local code = string.format('PROFILE%02d', i)
            stores[i] = {UserId = code}
            db[code] = {profileCode=code, expeditionName='Team'..i, progression={level=i, xp=0},
                resources={gold=100*i,wallet={},energyStored=10}, facilities={},counts={}, errors={}}
        end
        _OperatorAccountReadAdapterLogic = {
            ReadDomains = function(_, code)
                readCount = readCount + 1
                return {ok=true, summary=db[code], observedAtUtcMs=100000, domains={}}
            end,
            BuildSummary = function(_, read) return {ok=true,summary=read.summary} end,
            SectionRows = function(_, read, section, cursor, size)
                return {ok=true,code='OK',rows={read.summary},returnedCount=1,totalKnownCount=1,
                    nextCursor='',enumerationComplete=true,section=section}
            end
        }
        _SharedStorageLogic = { ReadAccountDirectoryPages = function()
            return {code=0,pages={IsLastPage=true,GetCurrentPageDatas=function() return stores end}}
        end }
        bridge = {
            EncodeJsonSafe = function(_, value) return _HttpService:JSONEncode(value) end,
            SendTrackedResult = function(_, action, ok, code, message, payload, version, request, user)
                lastEnvelope={ok=ok,code=code,clientActionId=request,payloadJson=payload}
                lastAction=action
            end
        }
        _UserService = {LocalPlayer={GetComponent=function() return bridge end}}
        _GameRequestBridgeFeatureLogic = {
            RequestListOperatorPlayers = function(_, b, raw, id)
                _GameRequestBridgeOperatorLogic:ListPlayers(b,'operator',raw,id)
            end,
            RequestGetOperatorPlayerDetail = function(_, b, raw, id)
                lastDetailRequest = _HttpService:JSONDecode(raw)
                _GameRequestBridgeOperatorLogic:GetPlayerDetail(b,'operator',raw,id)
            end
        }
        _UIPresentationEventBusLogic = {
            DecodePresentationEnvelope=function(_,topic,action,raw,expected) return _HttpService:JSONDecode(raw) end,
            DecodeObject=function(_,raw,action) return _HttpService:JSONDecode(raw) end
        }
        ui = _OperatorPlayerManagementUILogic
        admin = _OperationsAdminUILogic
        admin.CanInspectAccount = true
        admin.StatusText={Text=''}; admin.AccountDetail={Text=''}
        admin.KeyInput={Text=''}; admin.ValueInput={Text=''}
        admin.CurrentTab='ACCOUNT'
        admin.GridRows={{profileCode='PROFILE01',label='one'},{profileCode='PROFILE02',label='two'}}
        function processDetail()
            ui:OnPlayerDetail({Topic='REQUEST_RESULT',Action='GetOperatorPlayerDetail',
                PayloadJson=_HttpService:JSONEncode(lastEnvelope)})
        end
    ''')
    return lua, py


def probes(sources):
    result = {}
    lua, py = setup(sources, 10)
    result['pagination'] = py(lua.execute('''
        local out={pages={},emitted={},unique={},duplicates={}}
        local seen={}
        for call=1,10 do
            ui:RequestList(call==1 and '' or 'next','')
            assert(lastEnvelope.ok, lastEnvelope.code)
            local response=_HttpService:JSONDecode(lastEnvelope.payloadJson)
            local page={codes={},globalSortComplete=response.globalSortComplete,exactResult=response.exactResult}
            for _,row in ipairs(response.rows) do
                table.insert(page.codes,row.profileCode);table.insert(out.emitted,row.profileCode)
                if seen[row.profileCode] then table.insert(out.duplicates,row.profileCode) else table.insert(out.unique,row.profileCode) end
                seen[row.profileCode]=true
            end
            table.insert(out.pages,page)
            ui.NextCursor=response.nextCursor
            if response.nextCursor=='' then
                out.totalMatchedCount=response.totalMatchedCount
                out.finalExactResult=response.exactResult
                break
            end
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+3
        end
        out.missing={}
        for _,store in ipairs(stores) do if not seen[store.UserId] then table.insert(out.missing,store.UserId) end end
        assert(#out.emitted==10 and #out.unique==8 and #out.missing==2)
        assert(out.finalExactResult==true and out.totalMatchedCount==10)
        return out
    '''))
    lua, py = setup(sources, 2)
    result['detail_switch'] = py(lua.execute('''
        admin:SelectRow(1); assert(lastEnvelope.ok); processDetail()
        local firstSnapshot=ui.SnapshotId
        assert(firstSnapshot~='')
        ui:RequestDetail('PROFILE01','characters','')
        local sameAccountOk=lastEnvelope.ok; assert(sameAccountOk); processDetail()
        admin:SelectRow(2)
        local switched={ok=lastEnvelope.ok,code=lastEnvelope.code,sentSnapshot=lastDetailRequest.snapshotId,target=lastDetailRequest.targetProfileCode}
        assert(not switched.ok and switched.code=='SNAPSHOT_EXPIRED' and switched.sentSnapshot==firstSnapshot)
        processDetail()
        admin:SelectRow(2)
        local repeatCode=lastEnvelope.code
        assert(repeatCode=='SNAPSHOT_EXPIRED'); processDetail()
        ui.SnapshotId='' -- negative control: request a fresh snapshot, no production modification
        admin:SelectRow(2); assert(lastEnvelope.ok); processDetail()
        local freshSnapshot=ui.SnapshotId
        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+121
        ui:RequestDetail('PROFILE02','summary','')
        local expired={ok=lastEnvelope.ok,code=lastEnvelope.code}
        assert(not expired.ok and expired.code=='SNAPSHOT_EXPIRED')
        return {firstSnapshot=firstSnapshot,sameAccountOk=sameAccountOk,switched=switched,
            repeatedSwitchCode=repeatCode,freshBlankSnapshotOk=true,freshSnapshot=freshSnapshot,expiredSameAccount=expired}
    '''))
    # Numeric-filter UI commands only exist in another task's dirty changes.
    # Do not mix that active work into this committed-code review's findings.
    return result


head = git('rev-parse', 'HEAD').decode().strip()
working = {name: (ROOT / path).read_bytes() for name, path in PATHS.items()}
committed = {name: git('show', 'HEAD:' + path) for name, path in PATHS.items()}
report = {
    'kind': 'READ_ONLY_WEEKLY_REVIEW_FOURTH_OPERATOR_PROBES',
    'head': head,
    'ports': ['native enumeration', 'account read/summary adapter', 'authorization', 'clock', 'JSON/transport/event dispatch'],
    'externalDatabaseCalls': 0, 'externalHttpCalls': 0, 'makerRuntime': False,
    'productionModified': False,
    'working': probes(working),
    'committed': probes(committed),
    'sourceHashes': {PATHS[name]: {'working': digest(working[name]), 'head': digest(committed[name])} for name in PATHS},
}
report['sourcesUnchanged'] = all((ROOT / PATHS[name]).read_bytes() == raw for name, raw in working.items())
report['headUnchanged'] = git('rev-parse', 'HEAD').decode().strip() == head
assert report['sourcesUnchanged'] and report['headUnchanged'], 'Source changed during probe'
destination = Path(__file__).with_name('operator_read_paths_result.json')
destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
