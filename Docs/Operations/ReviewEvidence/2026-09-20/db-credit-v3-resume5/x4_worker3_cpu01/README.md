# Packed8191 host CPU candidate evidence

This folder is evidence-only. The product source was not edited by this worker and the writer rollout flag was not changed.

Current-product validation before the CPU experiment:

- `python -B tools/msw/tests/storage/active_run_packed_credit_regression.py`: 6/6 PASS, 2.641 s, exit 0.
- `python -B tools/msw/tests/storage/active_run_codec_credit_regression.py`: 4/4 PASS, 5.153 s, exit 0.

The accepted evidence candidate keeps the current 8191 window, 3..265 match encoding, four candidates, 4096 prefix buckets, four positions per bucket, 280000 decoded-byte cap, 210000 stream-byte cap and 1,000,000 comparison-work cap. It compares bytes normally until an eight-byte match is established, then probes 16-byte `string.sub` blocks. Every block probe is charged 16 work units and a mismatching block's per-byte resolution is additionally charged. The register-loop `math.max` calls are replaced by equivalent conditionals.

`compare_current_vs_block16.py` final run exited 0. On the exact current transport witnesses, the candidate generated the same packed envelope bytes as the current product compressor, and both the current Lua decoder and the existing strict Python extended8191 decoder restored the exact original wire bytes.

| witness | raw bytes | raw→packed 4k units | current median | candidate median | delta | candidate bounded work |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 59008 | 15→6 | 74.821 ms | 73.777 ms | -1.044 ms | 204876 |
| 48 | 210783 | 53→17 | 277.470 ms | 232.971 ms | -44.499 ms | 713467 |
| 96 | 232276 | 59→19 | 288.876 ms | 235.045 ms | -53.831 ms | 774301 |

The deterministic comparison attack stops the candidate at exactly 1,000,000 work units. Random 100000-byte input kept `bucketCount=4096`, `peakPositions=11503 <= 16384` and `peakBucketPositions=4`. Oversized and no-savings paths returned the exact raw representation.

These are Lupa/host timings, not Maker/native MSW measurements. The heap measurement is the post-call delta after a pre-call full GC, not peak heap. Candidate retained-heap deltas were higher on the large witnesses (raw48 about 2464 KiB vs 2169 KiB current; raw96 about 2760 KiB vs 2125 KiB current), consistent with temporary `string.sub` strings. The structural prefix-index memory bound did not change.

The first experiment variant applied the 16-byte block path immediately after the three-byte prefix and was rejected because raw48 reached `PACK_BOUND_COMPARISON_LIMIT`; it was never proposed for product adoption. `method_patch_proposal.diff` contains the bounded warm-up variant that produced the final result.
