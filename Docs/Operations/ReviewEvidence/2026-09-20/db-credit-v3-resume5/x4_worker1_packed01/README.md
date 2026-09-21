# ACTIVE_RUN_PACKED_8191_1 evidence-only prototype

Status: **not adopted**. Product source, shared tools, catalogs, runtime flags and Maker code blocks were not changed.

The draft is `PersistenceTextKeyCodecLogic_ACTIVE_RUN_PACKED_8191_1_draft.mlua.txt`. It intentionally contains only typed methods suitable for a future narrow insertion into the existing `PersistenceTextKeyCodecLogic`; there is no `@Logic` / `script` declaration or Maker registration.

## Wire contract

`ACTIVE_RUN_PACKED_8191_1` reuses the existing `credit_lossless_session_pack_probe.py` extended format exactly: 8191-byte backward window, 3..9 short matches, marker 7 plus one length byte for 10..265, eight-token flag groups, Adler-32, and a five-field JSON envelope:

`checksum`, `data`, `rawBytes`, `schemaVersion`, `storageCodec`.

The input is the complete existing stored byte-string. The codec never parses, regenerates, reorders, drops or synthesizes game content during compression. A future reader would restore the exact prior stored bytes first and then pass those bytes into the existing ActiveRun decoder.

Hard bounds in the prototype:

- decoded/raw input: <= 280000 bytes;
- compressed stream: <= 210000 bytes;
- Base64 text: <= 280000 characters;
- envelope: <= 280000 bytes;
- comparison budget: <= 1000000 byte comparisons;
- hash buckets: <= 4096;
- stored positions per bucket: <= 4, total structural capacity 16384 positions;
- candidates examined per token: <= 4;
- collision candidates are used only after exact comparison of all first three source bytes.

Any encoder bound breach or non-saving result returns the original raw byte-string unchanged. There is no truncation path. A raw body above 280000 bytes also returns raw unchanged; this prototype does not increase that evidence cap.

## Typed method draft

- `integer Packed8191Adler32(string raw)`
- `table Packed8191Base64Encode(string raw)`
- `table Packed8191Base64Decode(string text)`
- `table Packed8191Compress(string raw)`
- `table Packed8191Decompress(string stream, integer expectedSize, integer checksum)`
- `table TryEncodeActiveRunPacked8191(string raw)`
- `table DecodeActiveRunPacked8191(table envelope)`

Every method is marked `@ExecSpace("ServerOnly")`. `TryEncodeActiveRunPacked8191` returns `{ok=true, selected=false, value=raw, reason=...}` for every safe fallback. `DecodeActiveRunPacked8191` accepts only the exact five outer fields, codec id/schema 1, bounded integer raw/checksum values and canonical bounded Base64 before invoking the bounded decompressor. Unknown outer fields and recursive packed payload policy remain a future `PersistencePayloadCodecLogic` reader-boundary responsibility, as requested by prime; existing alias dictionaries are unchanged.

## Exact current transport witnesses

`packed8191_validation_result_complete.json` is the authoritative completed measurement in this folder. It uses exact current transport Main byte strings supplied by prime, with no re-encoding before compression:

| witness | raw Main | packed envelope | comparisons | encode median | decode median | retained Lua heap delta encode / decode | Main 4K units | Main + observed owner |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| step 1, SHA `d10f527a...eef636` | 59,008 B | 23,110 B | 142,380 | 98.66 ms | 32.64 ms | 467 / 785 KiB | 15 -> 6 | 16 -> 7 |
| step 48, SHA `f4ef0e90...fb1035` | 210,783 B | 67,913 B | 502,283 | 337.39 ms | 133.59 ms | 1,481 / 1,866 KiB | 53 -> 17 | 54 -> 18 |
| step 96, SHA `d0e1fbdf...7b4d0` | 232,276 B | 73,231 B | 545,997 | 427.52 ms | 118.93 ms | 1,555 / 1,140 KiB | 59 -> 19 | 60 -> 20 |

The heap metric is retained Lua heap delta immediately after the call following a pre-call full GC; it is not a peak-heap measurement. These timings are host Lua 5.4 prototype timings, not native/Maker timing evidence.

The source-generated `external_session_0.json` was also encoded through the current ActiveRun codec offline as a secondary witness. Its logical source is exact, but the host `EncodeJsonTable` uses `pairs()`, so a fresh Lua runtime can produce different stored object ordering while retaining the same size. It must not be confused with the exact transport files above.

## Boundary and strictness validation

- existing Python extended8191 strict decoder restores Lua-produced candidates byte-for-byte;
- Lua decoder restores existing Python extended8191 streams byte-for-byte;
- arbitrary byte-string witness (bytes 0..255 repeated, 20,480 B) round-trips exactly through the low-level stream format;
- canonical Base64 positive paths pass;
- non-canonical Base64 pad bits, invalid Base64, corruption, negative `rawBytes`, declared >280000, extra envelope fields, boolean schema, unused final flag bits and trailing compressed bytes are rejected; corresponding applicable checks pass in both Lua and the existing Python strict decoder;
- direct decompressor stream >210000 is rejected before decode;
- 100,000 B random binary witness reaches all 4096 buckets, with peak 11,503 positions and max 4 positions in any bucket, then returns raw because packing is not smaller;
- 278,250 B adversarial witness reaches exactly 1,000,000 comparisons and returns the original raw bytes unchanged with `PACK_BOUND_COMPARISON_LIMIT`;
- 280,001 B input returns original raw bytes unchanged with `RAW_DECODE_LIMIT`;
- max-bound 280,000 B synthetic input round-trips without increasing the cap.

The observed step-48 logical session was already 230,826 B versus the existing 196,608 inline logical gate. This compression prototype does not alter that gate and therefore cannot by itself make the late run an inline-only solution. Bodies above 280000 remain raw fallback with unchanged byte cost.

No per-minute DB-credit, x4 budget, production performance, native runtime, or adoption claim is made here. Prime owns the storage/rate decision and any later reader-first/product integration.
