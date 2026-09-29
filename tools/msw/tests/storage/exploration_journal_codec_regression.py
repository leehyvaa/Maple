"""Run immutable after-images/dictionary codecs against the authored methods, not a Python reimplementation."""
from pathlib import Path
import copy
import json
import sys
import time
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

def main():
    h = create_harness()
    h.load_class("MasterDataValueLogic")
    codec = h.load_class("ExplorationJournalCodecLogic")
    h.load_class("PersistenceTextKeyCodecLogic")
    h.load_class("ExplorationJournalStorageLogic")
    lua = h.lua
    def value(x): return lua.table_from(json.loads(json.dumps(x)), recursive=True)
    def plain(x): return json.loads(lua.globals()._HttpService.JSONEncode(None, x))
    old = {"a": False, "rows": [{"a": 1}, {"a": 2}], "delete": "old", "large": {"repeat": "전투\\n" * 300}}
    current = {"a": 0, "rows": [{"a": 9}, {"a": 2}, {"a": 3}], "add": {}, "large": old["large"]}
    started = time.perf_counter()
    packed = codec.Pack(codec, value([1, old]), None)
    assert packed.ok
    decoded = codec.Unpack(codec, packed.packet, None)
    assert decoded.ok
    base = codec.Apply(codec, value({}), decoded.value)
    assert base.ok and plain(base.value) == old
    old_counts = (len(packed.dictionary.shapes), len(packed.dictionary.strings), len(packed.dictionary.nodes))
    diff = codec.Diff(codec, value(old), value(current))
    assert diff.ok
    next_packet = codec.Pack(codec, diff.value, packed.dictionary)
    assert next_packet.ok
    assert old_counts == (len(packed.dictionary.shapes), len(packed.dictionary.strings), len(packed.dictionary.nodes))
    next_decoded = codec.Unpack(codec, next_packet.packet, decoded.dictionary)
    assert next_decoded.ok
    applied = codec.Apply(codec, base.value, next_decoded.value)
    assert applied.ok and plain(applied.value) == current, plain(applied)
    for patch in ([7], [4, 99, []], [2, [["a", [1, 3]], ["a", [1, 4]]], []], [3, 3, []]):
        assert not codec.Apply(codec, value(old), value(patch)).ok
    for mutate in (
        lambda p: p.update(nodeBase=999),
        lambda p: p.update(root=[-4, 99999]),
        lambda p: p.update(root=[-3, 1, [-4, 1]], nodeCount=1),
        lambda p: p.update(future=True),
    ):
        broken = plain(packed.packet); mutate(broken)
        assert not codec.Unpack(codec, value(broken), None).ok
    for target in ({"rows": [{"a": 1}]}, {"x": {"z": 9}}, {"a": True, "n": 9007199254740991}):
        patch = codec.Diff(codec, value(current), value(target))
        assert patch.ok
        restored = codec.Apply(codec, value(current), patch.value)
        assert restored.ok and plain(restored.value) == target
    nested={"payload":"x"*1000}
    for _ in range(60): nested={"child":nested}
    deep=codec.Pack(codec,value(nested),None)
    assert deep.ok
    decoded=codec.Unpack(codec,deep.packet,None)
    assert decoded.ok and plain(decoded.value)==nested
    store=lua.globals()._ExplorationJournalStorageLogic
    archive={"schemaVersion":2,"explorationId":"archive-test","storageKey":"auto-snapshot:archive-test",
             "replay":{"first":old,"second":old},"unknown":{"keep":False}}
    archive_lua=value(archive)
    assert plain(archive_lua)==archive, "harness table conversion"
    wire=store.EncodeArchive(store,archive_lua)
    assert wire.ok
    envelope=json.loads(wire.storedJson)
    decoded=store.DecodeArchive(store,value(envelope))
    assert decoded.ok, decoded.code
    actual=plain(decoded.value)["archive"]
    assert actual==archive, (actual["replay"]["second"], {branch:{k:(repr(actual["replay"][branch].get(k))[:80],repr(v)[:80])
        for k,v in expected.items() if actual["replay"][branch].get(k)!=v}
        for branch,expected in archive["replay"].items()})
    envelope["jobId"]="other"
    assert not store.DecodeArchive(store,value(envelope)).ok
    lua.execute("local row={a=string.rep('duplicate',100)}; local p=_ExplorationJournalCodecLogic:Pack({a=row,b=row},nil); local d=_ExplorationJournalCodecLogic:Unpack(p.packet,nil); assert(d.ok and d.value.a.a==d.value.b.a)")
    print(json.dumps({"status": "PASS", "checks": 19, "seconds": round(time.perf_counter() - started, 3)}))

if __name__ == "__main__": main()
