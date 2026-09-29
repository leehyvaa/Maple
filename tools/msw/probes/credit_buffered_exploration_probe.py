"""Connected current-account comparison with periodic checkpoint timer execution.

Native services are host ports. Steps use the source 1.25 s gate rounded to the
0.1 s poll. Replay ACKs take zero time: a disclosed demand upper model, NOT a
measurement of battle playback or native throughput. No gameplay method is stubbed here.
"""
import argparse
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import credit_full_flow_probe as flow
import credit_source_timed_flow_probe as source
import mlua_test_harness as harness


class CheckpointCadence(source.NonCombatCadence):
    def install(self, case, dispatch, initial):
        super().install(case, dispatch, initial)
        self.checkpoints = []
        self.coordinator = self.g.owner.GetComponent(self.g.owner, 'script.PlayerSaveCoordinatorComponent')
        self.interval = float(self.coordinator.ExplorationCheckpointIntervalSeconds)
        self.next_checkpoint = self.interval

    def capture_io(self):
        rows = source.plain(self.case, self.g.cycleIo)[self.seen:]
        self.seen += len(rows)
        for row in rows:
            group = {'BatchGetAndWait': 'Get', 'BatchSetAndWait': 'Set',
                     'TransactSetAndWait': 'Set', 'BatchDeleteAndWait': 'Delete',
                     'TransactDeleteAndWait': 'Delete'}[row['method']]
            multiplier = 2 if row['method'].startswith('Transact') else 1
            credits = len(row.get('keys', [])) if group == 'Delete' else sum(
                max(1, math.ceil(int(n) / 4000)) for n in row.get('values', {}).values())
            self.events.append({'atSeconds': self.t, 'phase': row.get('phase'),
                'method': row['method'], 'group': group, 'credits': credits * multiplier,
                'values': [{'kind': key if not key.startswith('exploration-checkpoint:') else 'Checkpoint',
                            'finalUtf8Bytes': int(n)} for key, n in row.get('values', {}).items()]})

    def clock(self, at):
        self.t = at
        self.g.DateTime.UtcNow.Elapsed = self.utc0 + round(at * 1000)
        self.g._UtilLogic.ElapsedSeconds = self.elapsed0 + at

    def before_command(self, command, battle_id, session, job):
        assert command in ('AUTO_STEP', 'AUTO_ACK_REPLAY')
        target = self.t + (self.response_wait_ms / 1000 if command == 'AUTO_STEP' else 0)
        while self.next_checkpoint <= target:
            self.clock(self.next_checkpoint)
            before = str(self.g.pending.PayloadJson)
            self.g.cyclePhase = 'EXPLORATION_TIMER'
            self.coordinator.SaveExplorationCheckpoint(self.coordinator)
            self.checkpoints.append({'atSeconds': self.t, 'beforeSha256': source.digest(json.loads(before)),
                                    'afterSha256': source.digest(json.loads(str(self.g.pending.PayloadJson)))})
            self.capture_io()
            self.next_checkpoint += self.interval
        self.clock(target)
        self.g.cyclePhase = command
        assert int(self.g.DateTime.UtcNow.Elapsed) >= int(job.get('nextStepUtcMs', 0)) or command == 'AUTO_ACK_REPLAY'

    def after_command(self, command, battle_id, result, before_pending, after_pending):
        self.capture_io()
        self.commands.append({'atSeconds': self.t, 'command': command, 'ok': bool(result.ok),
                             'ownerChanged': str(before_pending) != str(after_pending)})

    def report(self):
        report = super().report()
        report.update({'submodel': 'SOURCE_POLL_WITH_ZERO_REPLAY_WAIT_DEMAND_BOUND',
            'battleAcks': sum(c['command'] == 'AUTO_ACK_REPLAY' for c in self.commands),
            'battles': sum(c['command'] == 'AUTO_ACK_REPLAY' for c in self.commands),
            'checkpointPeriodSeconds': self.interval, 'timerPhaseSeconds': 0,
            'checkpointAttempts': self.checkpoints,
            'notIncluded': ['actual replay/render/network/database latency', 'other users and systems',
                            'long-term retention expiry and failures/retries']})
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directive', default='BOSS', choices=['BOSS', 'SAFE', 'FAST', 'TREASURE'])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compare-records', action='store_true', help='Compare prior buffered storage to record separation and combined settlement')
    args = parser.parse_args()
    harness.json = SimpleNamespace(loads=json.loads,
        dumps=lambda *v, **kw: json.dumps(*v, **(kw | {'sort_keys': True})))
    report = flow.build_actual_lifecycle_report(strategy=args.directive, compare_buffered=not args.compare_records,
                                                compare_records=args.compare_records,
                                                source_timing_factory=CheckpointCadence)
    public = {k: v for k, v in report.items() if not k.startswith('_')}
    public['hostJsonObjectOrder'] = 'SORTED_KEYS'
    public['comparisonScope'] = 'Current readers, common current fixed dispatch; per-action vs buffered/fixed progress. Not a historical revision.'
    if args.compare_records:
        public['comparisonScope'] = 'Same 30-second buffered/fixed dispatch and readers; full vs separated records and separate vs combined fact settlement. Not a historical revision.'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as out:
        json.dump(public, out, ensure_ascii=False, indent=2)
    pair = public['comparisons'][0]
    print(json.dumps({'equality': public['equality'], **{side: {
        'total': pair[side]['totals'], 'active': pair[side]['sourceTiming']['activeCreditsPerMinute'],
        'max60': pair[side]['sourceTiming']['maximumMoving60Seconds'],
        'seconds': pair[side]['sourceTiming']['sourceLogicalWallSeconds']}
        for side in ('before', 'after')}}, ensure_ascii=False))


if __name__ == '__main__':
    main()
