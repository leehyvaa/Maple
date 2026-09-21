"""Evidence-only CPU experiment for current ACTIVE_RUN_PACKED_8191_1.

Loads the authored current product codec through the existing storage regression
harness. The candidate exists only in this Lua host process: product files,
catalogs, rollout flags, DB keys and game behavior are untouched.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "tools/msw/mlua_test_harness.py").is_file())
sys.path[:0] = [str(ROOT / "tools/msw/tests/storage"), str(ROOT / "tools/msw/probes")]

import checkpoint_decode_failure_regression as fixture  # noqa: E402
import credit_lossless_session_pack_probe as strict_probe  # noqa: E402


CODEC = "ACTIVE_RUN_PACKED_8191_1"
MAX_DECODED = 280_000
MAX_COMPARISONS = 1_000_000
EXPECTED = {
    "1": (59008, "d10f527a60142f67bb7a99809a4bae22629ffd706ff8e9b87a82001e34eef636"),
    "48": (210783, "f4ef0e90d186510b1dc0af27cd48b401195d8329f359b0d2d57a90d2abfb1035"),
    "96": (232276, "d0e1fbdf2672322565537ba2904f052afa22318740464d9c932a339c6097b4d0"),
}
SOURCE_DIR = HERE.parent / "x4_noncombat_current02"
PRODUCT_SOURCE = ROOT / "RootDesk/MyDesk/Shared/Persistence/PersistenceTextKeyCodecLogic.mlua"


CANDIDATE_LUA = r'''
function candidatePacked8191Compress(self, raw)
    local maxDecoded = 280000
    local window = 8191
    local minMatch = 3
    local maxMatch = 265
    local maxCandidates = 4
    local maxComparisons = 1000000
    local bucketLimit = 4096
    local maxStreamBytes = 210000
    if type(raw) ~= 'string' or #raw < 1 or #raw > maxDecoded then
        return { ok=false, code='DECODE_LIMIT', comparisons=0, bucketCount=0,
            peakPositions=0, peakBucketPositions=0, blockProbes=0, resolutionBytes=0 }
    end

    local buckets = {}
    local bucketCount, totalPositions, peakPositions, peakBucketPositions = 0, 0, 0, 0
    local comparisons, blockProbes, resolutionBytes = 0, 0, 0
    local comparisonLimitHit = false

    local function hashAt(position)
        if position + 2 > #raw then return nil end
        local b1,b2,b3 = string.byte(raw, position, position + 2)
        return (((b1 * 257 + b2) * 257 + b3) % bucketLimit) + 1
    end
    local function compareByte(left, right, resolution)
        if comparisons >= maxComparisons then comparisonLimitHit=true; return false end
        comparisons = comparisons + 1
        if resolution then resolutionBytes = resolutionBytes + 1 end
        return string.byte(raw,left) == string.byte(raw,right)
    end
    local function purge(bucket, minimum)
        while #bucket > 0 and bucket[1] < minimum do
            table.remove(bucket,1); totalPositions = totalPositions - 1
        end
    end
    local function register(position)
        local key=hashAt(position); if key==nil then return true end
        local bucket=buckets[key]
        if bucket==nil then
            bucket={}; buckets[key]=bucket; bucketCount=bucketCount+1
            if bucketCount > bucketLimit then return false end
        end
        purge(bucket, position-window)
        if #bucket >= maxCandidates then table.remove(bucket,1); totalPositions=totalPositions-1 end
        bucket[#bucket+1]=position; totalPositions=totalPositions+1
        if totalPositions > peakPositions then peakPositions = totalPositions end
        if #bucket > peakBucketPositions then peakBucketPositions = #bucket end
        return true
    end
    local function extend(candidate, index, length, limit)
        -- Most hash-prefix candidates diverge early. Preserve the current byte path
        -- through eight matched bytes so expensive 16-byte probes are reserved for
        -- genuinely longer matches.
        while length < limit and length < 8 do
            if not compareByte(candidate + length, index + length, false) then return length end
            if comparisonLimitHit then return length end
            length = length + 1
        end
        while length < limit do
            local remaining = limit - length
            local budget = maxComparisons - comparisons
            if budget <= 0 then comparisonLimitHit=true; break end
            if remaining >= 16 and budget >= 16 then
                -- Conservatively charge all 16 bytes before the C-side block equality.
                comparisons = comparisons + 16
                blockProbes = blockProbes + 1
                local left = string.sub(raw, candidate + length, candidate + length + 15)
                local right = string.sub(raw, index + length, index + length + 15)
                if left == right then
                    length = length + 16
                else
                    -- The block probe only says unequal. Resolve the exact first mismatch
                    -- byte-by-byte and charge that extra bounded work as well.
                    local mismatch = false
                    for offset=0,15 do
                        if not compareByte(candidate + length, index + length, true) then
                            if comparisonLimitHit then return length end
                            mismatch=true; break
                        end
                        length = length + 1
                    end
                    if mismatch then break end
                end
            else
                if not compareByte(candidate + length, index + length, false) then break end
                if comparisonLimitHit then break end
                length = length + 1
            end
        end
        return length
    end

    local groups={}; local streamBytes=0; local index=1
    while index <= #raw do
        local flags=0; local tokens={}
        for bit=0,7 do
            if index > #raw then break end
            local bestPosition,bestLength=-1,0
            if index + minMatch - 1 <= #raw then
                local key=hashAt(index); local bucket=buckets[key]
                if bucket~=nil then
                    purge(bucket,index-window)
                    local examined=0
                    for candidateIndex=#bucket,1,-1 do
                        if examined >= maxCandidates then break end
                        examined=examined+1
                        local candidate=bucket[candidateIndex]
                        local distance=index-candidate
                        if distance>=1 and distance<=window then
                            local prefixEqual=true
                            for offset=0,2 do
                                if not compareByte(candidate+offset,index+offset,false) then
                                    prefixEqual=false; break
                                end
                                if comparisonLimitHit then break end
                            end
                            if comparisonLimitHit then break end
                            if prefixEqual then
                                local length=minMatch
                                local limit=math.min(maxMatch,#raw-index+1)
                                length=extend(candidate,index,length,limit)
                                if comparisonLimitHit then break end
                                if length > bestLength then
                                    bestPosition,bestLength=candidate,length
                                    if length==maxMatch then break end
                                end
                            end
                        end
                    end
                end
            end
            if comparisonLimitHit then
                return {ok=false,code='COMPARISON_LIMIT',comparisons=comparisons,
                    bucketCount=bucketCount,peakPositions=peakPositions,
                    peakBucketPositions=peakBucketPositions,blockProbes=blockProbes,
                    resolutionBytes=resolutionBytes}
            end
            local consumed=1
            if bestLength>=minMatch then
                local distance=index-bestPosition
                if distance<1 or distance>window then return {ok=false,code='ENCODER_DISTANCE'} end
                local marker=math.min(bestLength-minMatch,7)
                local word=distance*8+marker
                local token=string.char(math.floor(word/256),word%256)
                if bestLength>=10 then token=token..string.char(bestLength-10) end
                tokens[#tokens+1]=token; flags=flags+2^bit; consumed=bestLength
            else
                tokens[#tokens+1]=string.sub(raw,index,index)
            end
            for position=index,index+consumed-1 do
                if not register(position) then return {ok=false,code='BUCKET_LIMIT'} end
            end
            index=index+consumed
        end
        local group=string.char(flags)..table.concat(tokens)
        streamBytes=streamBytes+#group
        if streamBytes>maxStreamBytes then
            return {ok=false,code='BASE64_LIMIT',comparisons=comparisons,bucketCount=bucketCount,
                peakPositions=peakPositions,peakBucketPositions=peakBucketPositions,
                blockProbes=blockProbes,resolutionBytes=resolutionBytes,streamBytes=streamBytes}
        end
        groups[#groups+1]=group
    end
    return {ok=true,value=table.concat(groups),comparisons=comparisons,bucketCount=bucketCount,
        peakPositions=peakPositions,peakBucketPositions=peakBucketPositions,
        blockProbes=blockProbes,resolutionBytes=resolutionBytes,streamBytes=streamBytes}
end

function candidateTry(self, raw)
    local rawBytes=type(raw)=='string' and #raw or 0
    if type(raw)~='string' then return {ok=false,code='RAW_TYPE'} end
    if rawBytes<1 then return {ok=true,selected=false,reason='RAW_EMPTY',value=raw,rawBytes=rawBytes} end
    if rawBytes>280000 then return {ok=true,selected=false,reason='RAW_DECODE_LIMIT',value=raw,rawBytes=rawBytes} end
    local packed=candidatePacked8191Compress(self,raw)
    if not packed.ok then
        return {ok=true,selected=false,reason='PACK_BOUND_'..tostring(packed.code),value=raw,
            rawBytes=rawBytes,comparisons=packed.comparisons or 0,bucketCount=packed.bucketCount or 0,
            peakPositions=packed.peakPositions or 0,peakBucketPositions=packed.peakBucketPositions or 0,
            blockProbes=packed.blockProbes or 0,resolutionBytes=packed.resolutionBytes or 0,
            streamBytes=packed.streamBytes or 0}
    end
    local encoded=self:Packed8191Base64Encode(packed.value)
    if not encoded.ok then return {ok=true,selected=false,reason='PACK_BOUND_'..tostring(encoded.code),value=raw} end
    local checksum=self:Packed8191Adler32(raw)
    local envelope='{"checksum":'..tostring(checksum)..',"data":"'..encoded.value
        ..'","rawBytes":'..tostring(rawBytes)..',"schemaVersion":1,"storageCodec":"ACTIVE_RUN_PACKED_8191_1"}'
    if #envelope>280000 then return {ok=true,selected=false,reason='PACK_BOUND_ENVELOPE_LIMIT',value=raw} end
    if #envelope>=rawBytes then return {ok=true,selected=false,reason='PACKED_NOT_SMALLER',value=raw,
        comparisons=packed.comparisons,blockProbes=packed.blockProbes,resolutionBytes=packed.resolutionBytes} end
    return {ok=true,selected=true,reason='PACKED_SMALLER',value=envelope,rawBytes=rawBytes,
        comparisons=packed.comparisons,bucketCount=packed.bucketCount,peakPositions=packed.peakPositions,
        peakBucketPositions=packed.peakBucketPositions,blockProbes=packed.blockProbes,
        resolutionBytes=packed.resolutionBytes,streamBytes=packed.streamBytes,envelopeBytes=#envelope}
end

function candidateCompressFromBase64(self, encoded)
    local decoded=self:Packed8191Base64Decode(encoded)
    if not decoded.ok then return decoded end
    return candidatePacked8191Compress(self,decoded.value)
end
function currentCompressFromBase64(self, encoded)
    local decoded=self:Packed8191Base64Decode(encoded)
    if not decoded.ok then return decoded end
    return self:Packed8191Compress(decoded.value)
end
function compressRepeatedSegment(self, encodedSegment, blocks, candidateMode)
    local decoded=self:Packed8191Base64Decode(encodedSegment)
    if not decoded.ok then return decoded end
    local chunks={}
    for index=1,blocks do
        chunks[#chunks+1]=decoded.value
        chunks[#chunks+1]=string.char((index-1)%64)
    end
    local raw=table.concat(chunks)
    if candidateMode then return candidatePacked8191Compress(self,raw) end
    return self:Packed8191Compress(raw)
end
'''


def configure_strict_decoder() -> None:
    strict_probe.MAX_DECODED = MAX_DECODED
    strict_probe.MAX_BASE64 = MAX_DECODED
    strict_probe.MAX_PACKED_BODY = MAX_DECODED
    strict_probe.EXT_PACKED_CODEC = CODEC
    strict_probe.PACKED_CODECS = set(strict_probe.PACKED_CODECS) | {CODEC}


def credits(n: int) -> int:
    return max(1, math.ceil(n / 4000))


def timed(lua, call, repetitions=5):
    times=[]; retained=[]; result=None
    for _ in range(repetitions):
        lua.execute("collectgarbage('collect')")
        before=float(lua.eval("collectgarbage('count')"))
        started=time.perf_counter(); result=call(); times.append((time.perf_counter()-started)*1000)
        retained.append(float(lua.eval("collectgarbage('count')"))-before)
    return result, {"medianMs":statistics.median(times),"minMs":min(times),"maxMs":max(times),
                    "samplesMs":times,"retainedLuaHeapDeltaKiBMedian":statistics.median(retained),
                    "heapMetric":"post-call retained delta after pre-call full GC; not peak heap"}


def exact_json_bytes(size: int) -> bytes:
    return b'{"x":"' + b'a' * (size - 8) + b'"}'


def main() -> None:
    configure_strict_decoder()
    fixture.CheckpointDecodeFailureRegression.setUpClass()
    case=fixture.CheckpointDecodeFailureRegression("test_current_codec_and_unwrapped_payload_round_trip")
    case.setUp()
    lua=case.lua; obj=lua.globals()._PersistenceTextKeyCodecLogic
    lua.execute(CANDIDATE_LUA)

    report={
        "status":"EVIDENCE_ONLY_HOST_CPU_CANDIDATE_NOT_ADOPTED",
        "productEdited":False,
        "nativePerformanceClaimed":False,
        "limits":{"decodedBytes":280000,"streamBytes":210000,"window":8191,"matchMin":3,"matchMax":265,
                  "candidatesPerBucket":4,"comparisonWorkBudget":MAX_COMPARISONS,"prefixBuckets":4096,
                  "positionsPerBucket":4,"positionCapacity":16384,"blockProbeBytes":16},
        "source":{"productCodecSha256":hashlib.sha256(PRODUCT_SOURCE.read_bytes()).hexdigest()},
        "comparisonAccounting":"candidate charges 16 bytes for every block probe plus each byte used to resolve a mismatching block; prefix and tail comparisons are charged per byte; cap never exceeds 1,000,000",
        "witnesses":[],
    }

    for label,(expected_len,expected_sha) in EXPECTED.items():
        path=SOURCE_DIR / f"external_stored_main_{label}.json"
        raw=path.read_bytes(); sha=hashlib.sha256(raw).hexdigest()
        assert len(raw)==expected_len and sha==expected_sha, (label,len(raw),sha)
        text=raw.decode("utf-8")
        current,current_perf=timed(lua,lambda: obj.TryEncodeActiveRunPacked8191(obj,text))
        candidate,candidate_perf=timed(lua,lambda: lua.globals().candidateTry(obj,text))
        assert bool(current["ok"]) and bool(current["selected"]), label
        assert bool(candidate["ok"]) and bool(candidate["selected"]), (label,candidate["reason"])
        current_value=str(current["value"]); candidate_value=str(candidate["value"])
        # Same exact stream/envelope proves the match selection is unchanged on these actual wires.
        assert candidate_value == current_value, label
        restored_python=strict_probe.decode_extended_candidate(candidate_value)
        env=lua.table_from(json.loads(candidate_value),recursive=True)
        restored_lua=obj.DecodeActiveRunPacked8191(obj,env)
        assert restored_python==raw and bool(restored_lua["ok"]) and str(restored_lua["value"]).encode("utf-8")==raw
        current_ms=current_perf["medianMs"]; candidate_ms=candidate_perf["medianMs"]
        report["witnesses"].append({
            "label":label,"sourceFile":str(path.relative_to(ROOT)).replace("\\","/"),"rawBytes":len(raw),"rawSha256":sha,
            "currentEnvelopeBytes":len(current_value.encode()),"candidateEnvelopeBytes":len(candidate_value.encode()),
            "envelopeByteIdenticalToCurrent":True,"pythonStrictDecoderExact":True,"actualLuaDecoderExact":True,
            "baseline4kCredits":credits(len(raw)),"currentPacked4kCredits":credits(len(current_value.encode())),
            "candidatePacked4kCredits":credits(len(candidate_value.encode())),
            "currentComparisons":int(current["comparisons"]),"candidateBoundedWork":int(candidate["comparisons"]),
            "candidateBlockProbes":int(candidate["blockProbes"]),"candidateResolutionBytes":int(candidate["resolutionBytes"]),
            "bucketCount":int(candidate["bucketCount"]),"peakPositions":int(candidate["peakPositions"]),
            "peakBucketPositions":int(candidate["peakBucketPositions"]),"streamBytes":int(candidate["streamBytes"]),
            "currentHost":current_perf,"candidateHost":candidate_perf,
            "medianSpeedupMs":current_ms-candidate_ms,"medianSpeedupRatio":current_ms/candidate_ms,
        })

    # Structural memory and no-savings/size fallbacks.
    rng=random.Random(451); random_raw=rng.randbytes(100000); encoded=base64.b64encode(random_raw).decode("ascii")
    bounded=lua.globals().candidateCompressFromBase64(obj,encoded)
    assert int(bounded["bucketCount"])<=4096 and int(bounded["peakPositions"])<=16384 and int(bounded["peakBucketPositions"])<=4
    over=exact_json_bytes(MAX_DECODED+1).decode("ascii")
    over_result=lua.globals().candidateTry(obj,over)
    assert not bool(over_result["selected"]) and str(over_result["reason"])=="RAW_DECODE_LIMIT" and str(over_result["value"])==over
    noisy=json.dumps({"data":base64.b64encode(random.Random(44).randbytes(45000)).decode("ascii")},separators=(",",":"))
    noisy_result=lua.globals().candidateTry(obj,noisy)
    assert not bool(noisy_result["selected"]) and str(noisy_result["value"])==noisy

    # Reuse the established adversarial construction; both implementations must stop at the exact cap.
    # Import by file is intentionally avoided; reproduce its deterministic segment finder here.
    attack_rng=random.Random(8191); delimiters=list(range(64)); attack=None
    def h3(a,b,c): return ((a*257+b)*257+c)%4096
    for _ in range(5000):
        segment=bytes([1,2,3])+bytes(attack_rng.randrange(0,256) for _ in range(261)); target=h3(*segment[:3])
        if any(h3(segment[i],segment[i+1],segment[i+2])==target for i in range(1,len(segment)-2)): continue
        if any(any(h3(*tr)==target for tr in ((segment[-2],segment[-1],d),(segment[-1],d,segment[0]),(d,segment[0],segment[1]))) for d in delimiters): continue
        attack=b"".join(segment+bytes([delimiters[i%64]]) for i in range(1050)); break
    assert attack is not None and len(attack)<=MAX_DECODED
    segment64=base64.b64encode(segment).decode("ascii")
    current_attack=lua.globals().compressRepeatedSegment(obj,segment64,1050,False)
    candidate_attack=lua.globals().compressRepeatedSegment(obj,segment64,1050,True)
    assert int(current_attack["comparisons"])<=MAX_COMPARISONS
    assert not bool(candidate_attack["ok"]) and str(candidate_attack["code"])=="COMPARISON_LIMIT" and int(candidate_attack["comparisons"])==MAX_COMPARISONS
    report["bounds"]={
        "randomBinaryBytes":len(random_raw),"bucketCount":int(bounded["bucketCount"]),"peakPositions":int(bounded["peakPositions"]),
        "peakBucketPositions":int(bounded["peakBucketPositions"]),"oversizedFallbackExact":True,"noSavingsFallbackExact":True,
        "comparisonAttackBytes":len(attack),"currentOk":bool(current_attack["ok"]),
        "currentCode":str(current_attack["code"]),"currentComparisons":int(current_attack["comparisons"]),
        "currentWithin1M":True,"candidateStopsExactlyAt1M":True,
        "candidateAttackBlockProbes":int(candidate_attack["blockProbes"]),"candidateAttackResolutionBytes":int(candidate_attack["resolutionBytes"]),
    }
    med=[row["medianSpeedupMs"] for row in report["witnesses"]]
    report["summary"]={"allActualEnvelopesByteIdentical":True,"allActualDualDecoderExact":True,
                       "allActualCreditBandsPreserved":True,"medianOfWitnessSpeedupMs":statistics.median(med),
                       "hostOnly":True,"retainedHeapNotPeak":True}
    report_path=HERE / "cpu_candidate_result.json"
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report["summary"],sort_keys=True))
    for row in report["witnesses"]:
        print(row["label"],round(row["currentHost"]["medianMs"],3),round(row["candidateHost"]["medianMs"],3),
              round(row["medianSpeedupMs"],3),row["candidateBoundedWork"],row["candidatePacked4kCredits"])


if __name__ == "__main__":
    main()
