"""Same authored inputs: current v4/segmented writer versus owned inline candidate.

No native I/O, real account bootstrap/economy settlement, or deployment is performed.
The existing cycle's explicit scheduler/account ports and excluded phases remain.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import statistics
from pathlib import Path

import credit_exploration_cycle_probe as cycle_probe
from credit_capacity_scenario import PRODUCER_MANIFEST_KIND, producer_hashes

ROOT = Path(__file__).resolve().parents[3]


def compare(repetitions: int = 3) -> dict:
    if not 1 <= repetitions <= 5:
        raise ValueError('repetitions must be between 1 and 5')
    hashes = producer_hashes()
    small = cycle_probe.produce_replays(1, 2)
    large = cycle_probe.produce_replays(20000, 8)
    frozen = cycle_probe.produce_frozen_session()
    inputs = [('small', small, None), ('frozen-generated', large[:4], frozen), ('large', large, None)]
    comparisons = []
    for label, replays, initial in inputs:
        trials = []
        for index in range(repetitions):
            # Alternate run order to reduce systematic warm-up/order bias.
            modes = (False, True) if index % 2 == 0 else (True, False)
            measured = {inline: cycle_probe.cycle(replays, initial_session=initial, inline=inline)
                        for inline in modes}
            before, after = measured[False], measured[True]
            for field in ('commandCount', 'logicalSha256', 'publicRepliesSha256', 'remainingCheckpointKeys'):
                if before[field] != after[field]:
                    raise AssertionError(f'{label}: changed {field}')
            if after['totals']['Set'] > before['totals']['Set']:
                raise AssertionError(f'{label}: Set regressed')
            if after['totals']['Delete'] > before['totals']['Delete']:
                raise AssertionError(f'{label}: Delete regressed')
            trials.append({'before': before, 'after': after})
        comparison = {'input': label, 'before': trials[0]['before'], 'after': trials[0]['after'],
                      'repetitions': repetitions, 'trials': trials,
                      'inputSha256': hashlib.sha256(cycle_probe.canonical(
                          {'replays': replays, 'initialSession': initial}).encode('utf-8')).hexdigest(),
                      'medianHostSeconds': {mode: statistics.median(t[mode]['hostSeconds'] for t in trials)
                                            for mode in ('before', 'after')},
                      'medianSampledHeapPeakKiB': {mode: statistics.median(t[mode]['sampledLuaHeapPeakKiB'] for t in trials)
                                                  for mode in ('before', 'after')}}
        comparisons.append(comparison)
        print('REPLAY_CYCLE_COMPARISON ' + json.dumps(
            {key: value for key, value in comparison.items() if key != 'trials'}, ensure_ascii=True), flush=True)
    after_hashes = producer_hashes()
    changed = sorted(name for name in hashes.keys() | after_hashes.keys()
                     if hashes.get(name) != after_hashes.get(name))
    return {'recordedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'sourceHashes': hashes, 'changedInputsDuringRun': changed, 'comparisons': comparisons,
            'producerManifestScope': 'All RootDesk mLua/CSV and tools/msw Python sources; conservative transitive-input superset, including added/deleted files.',
            'producerManifestKind': PRODUCER_MANIFEST_KIND,
            'nativeDataStorageExecuted': False, 'operationalPassClaimed': False, 'fullFlowComplete': False,
            'scope': __doc__,
            'limitations': ['Initial session construction is legacy in both modes; the first action adopts inline.',
                            'Original producer identity binding is supplied by the host fixture to both modes.',
                            'The cycle uses actual codec, checkpoint/coordinator/UoW and PendingJobs inline validation/overflow methods; other domain collection and scheduler remain ports.',
                            'Full bootstrap, real reward/RunHistory/outbox settlement, shared features, failure/orphan discovery are excluded.',
                            'Host latency/heap is not native JSON/I/O or client frame latency.',
                            'Other PendingJobs writers and overflow escape have separate failure/size regressions; their workload frequency is not measured here.',
                            'Do not sum these savings with the prior cumulative-to-segmented comparison.']}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repetitions', type=int, default=3)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    target = args.output.resolve()
    if not target.is_relative_to(ROOT / 'Docs/Operations/ReviewEvidence') or target.exists():
        raise ValueError('Choose a new project evidence file')
    result = compare(args.repetitions)
    with target.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    if result['changedInputsDuringRun']:
        raise SystemExit('Observed source changes during comparison; inspect before reusing evidence')


if __name__ == '__main__':
    main()
