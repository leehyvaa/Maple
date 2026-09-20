"""Faster offline native JSON-encode port, with a byte-for-byte oracle mode.

No game function or data is modified. JSONDecode remains the existing native host
port. Encoding tables inside Lua avoids a Python callback for every nested item.
Non-integer numbers use Python's exact JSON number formatting, not a new rounding
algorithm. Enable in a runtime only after oracle comparisons pass.
"""
from __future__ import annotations

import json
from typing import Any

LUA_FACTORY = r'''
function(original, number_json, sort_keys, verify)
    local stats={calls=0,checked=0,floatCalls=0,stringCacheHits=0}
    local escaped, escaped_count={},0
    local replacements={['"']='\\"',['\\']='\\\\',['\b']='\\b',['\f']='\\f',
                        ['\n']='\\n',['\r']='\\r',['\t']='\\t'}
    local function quote(value)
        local prior=escaped[value]
        if prior~=nil then stats.stringCacheHits=stats.stringCacheHits+1;return prior end
        local result
        if not string.find(value,'[%z\1-\31\\"]') then
            result='"'..value..'"'
        else
            result='"'..string.gsub(value,'[%z\1-\31\\"]',function(c)
                return replacements[c] or string.format('\\u%04x',string.byte(c))
            end)..'"'
        end
        if #value<=256 then
            if escaped_count>=8192 then escaped={};escaped_count=0 end
            escaped[value]=result;escaped_count=escaped_count+1
        end
        return result
    end
    local function key_text(key)
        local kind=type(key)
        if kind=='string' then return key end
        if kind=='number' then
            if math.type(key)=='integer' then return tostring(key) end
            return number_json(key)
        end
        if kind=='boolean' then return key and 'True' or 'False' end
        error('Unsupported JSON object key type: '..kind)
    end
    local encode
    encode=function(value,active,depth)
        local kind=type(value)
        if kind=='nil' then return 'null' end
        if kind=='boolean' then return value and 'true' or 'false' end
        if kind=='string' then return quote(value) end
        if kind=='number' then
            if math.type(value)=='integer' then return tostring(value) end
            if value~=value or value==math.huge or value==-math.huge then error('Non-finite JSON number') end
            stats.floatCalls=stats.floatCalls+1
            return number_json(value)
        end
        if kind~='table' then error('Unsupported JSON value type: '..kind) end
        if active[value] then error('Cyclic JSON table') end
        if depth>256 then error('Native JSON analysis depth limit exceeded') end
        active[value]=true
        local count,maxkey,array=0,0,true
        for key,_ in pairs(value) do
            count=count+1
            if type(key)~='number' or key<1 or key%1~=0 then array=false
            elseif key>maxkey then maxkey=key end
        end
        local result={}
        if array and count>0 and maxkey==count then
            for i=1,count do result[i]=encode(value[i],active,depth+1) end
            active[value]=nil
            return '['..table.concat(result,',')..']'
        end
        local keys,map={},{}
        for key,child in pairs(value) do
            local text=key_text(key)
            if map[text]==nil then table.insert(keys,text) end
            map[text]=child
        end
        if sort_keys then table.sort(keys) end
        for i,key in ipairs(keys) do result[i]=quote(key)..':'..encode(map[key],active,depth+1) end
        active[value]=nil
        return '{'..table.concat(result,',')..'}'
    end
    local function wrapped(self,value)
        stats.calls=stats.calls+1
        local result=encode(value,{},0)
        if verify then
            local expected=original(self,value)
            if expected~=result then error('NATIVE_JSON_BYTE_PARITY_MISMATCH') end
            stats.checked=stats.checked+1
        end
        return result
    end
    return {encode=wrapped,stats=stats}
end
'''


def install(case: Any, *, verify_every_encode: bool = False) -> dict[str, Any]:
    """Replace only this case's native JSON encoder after byte-parity self checks."""
    lua = case.lua
    g = lua.globals()
    service = g._HttpService
    existing = g.balanceNativeJsonPort
    if existing is not None:
        return {"installed": True, "verification": "ORACLE_EVERY_ENCODE" if verify_every_encode else "SELF_CHECKED_NATIVE_PORT"}
    original = service.JSONEncode
    factory = lua.eval(LUA_FACTORY)
    samples = [lua.eval("{z=1,a=2,nested={b=2,a=1},arr={1,2,3},empty={}}"),
               lua.eval("{[0]='zero',[2]='two',a=3,[7]='seven'}"),
               lua.table_from({"text": '한글🙂"\\\n\r\t\b\f\x00\x01/', "values": [0, 1, -1, 1.0, -0.0, .00001, 1e20, 1e-12]}, recursive=True),
               lua.eval("{flag=true,off=false}")]
    chosen = None
    format_number = lambda number: json.dumps(number, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    for sorted_keys in (False, True):
        port = factory(original, format_number, sorted_keys, False)
        if all(str(port.encode(service, sample)) == str(original(service, sample)) for sample in samples):
            chosen = factory(original, format_number, sorted_keys, verify_every_encode)
            break
    if chosen is None:
        raise ValueError("Existing native JSON port has unsupported encoding semantics; fast encoder not installed")
    g.balanceNativeJsonPort = chosen
    service.JSONEncode = chosen.encode
    return {"installed": True, "verification": "ORACLE_EVERY_ENCODE" if verify_every_encode else "SELF_CHECKED_NATIVE_PORT",
            "gameplay_methods_changed": 0}


def statistics(case: Any) -> dict:
    port = case.lua.globals().balanceNativeJsonPort
    if port is None:
        return {"installed": False}
    return {"installed": True, **{str(key): int(value) for key, value in port.stats.items()}}
