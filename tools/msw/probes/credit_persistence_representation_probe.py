"""Collect exact host lifecycle witnesses for lossless persistence experiments.

Uses authored mLua and native-service ports, never Maker/account storage. Public
output contains shapes and costs; the optional fixture contains synthetic values.
No candidate here changes the production writer or proves native billing.
"""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import credit_buffered_exploration_probe as buffered


def raw(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def size(value):
    return len(raw(value).encode('utf-8'))


def shape(value, depth=0):
    result = {'bytes': size(value), 'type': type(value).__name__}
    if isinstance(value, (dict, list)):
        result['count'] = len(value)
    if isinstance(value, dict) and depth < 3:
        result['fields'] = {k: shape(v, depth + 1) for k, v in
                           sorted(value.items(), key=lambda kv: size(kv[1]), reverse=True)[:12]}
    return result


class WitnessCadence(buffered.CheckpointCadence):
    def install(self, case, dispatch, initial):
        super().install(case, dispatch, initial)
        self.samples = []
        self.initial_session = initial
        self.capture_sample('DISPATCH')

    def capture_sample(self, phase):
        pending_raw = str(self.g.cycleRecords['PendingJobs'])
        pending = json.loads(pending_raw)
        bodies = {}
        codec = self.g._PersistencePayloadCodecLogic
        registry = self.g._PersistenceDomainRegistryLogic
        descriptor = registry.GetDescriptor(registry, 'ActiveRun')
        for key, job in pending.get('jobs', {}).items():
            if not isinstance(job, dict):
                continue
            reference = job.get('liveCheckpoint', {})
            if not isinstance(reference, dict):
                raise AssertionError('invalid current checkpoint reference')
            if 'body' not in reference:
                continue
            decoded = codec.DecodePayload(codec, reference['body'], descriptor)
            assert decoded.ok, decoded.code
            bodies[key] = json.loads(str(decoded.logicalJson))
        # LoadSession is already hot; any unexpected native I/O is a probe bug.
        before_count = len(self.g.cycleIo)
        session = buffered.source.plain(self.case, self.g.authoredSession())
        assert len(self.g.cycleIo) == before_count, 'witness collection performed storage I/O'
        self.samples.append({'phase': phase, 'seconds': self.t, 'pendingRaw': pending_raw,
                             'bodies': bodies, 'session': session,
                             'records': buffered.source.plain(self.case, self.g.cycleRecords)})

    def capture_io(self):
        rows = buffered.source.plain(self.case, self.g.cycleIo)[self.seen:]
        super().capture_io()
        if any('PendingJobs' in row.get('values', {}) and 'Set' in row['method'] for row in rows):
            self.capture_sample(str(self.g.cyclePhase))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--fixture', type=Path, required=True)
    args = parser.parse_args()
    buffered.harness.json = SimpleNamespace(loads=json.loads,
        dumps=lambda *v, **kw: json.dumps(*v, **(kw | {'sort_keys': True})))
    timings = {}

    def factory(branch):
        timing = WitnessCadence(branch)
        timings[branch] = timing
        return timing

    report = buffered.flow.build_actual_lifecycle_report(strategy='BOSS', compare_records=True,
                                                       current_dispatch_writer=True,
                                                       source_timing_factory=factory)
    name = 'buffered_split_records'
    branch = report['_branches'][name]
    timing = timings[name]
    fixture = {'scope': 'SYNTHETIC_HOST_FIXTURE', 'samples': timing.samples,
               'dispatchArchive': json.loads(branch['dispatch']['_dispatchArchive']),
               'preDispatchAccount': branch['dispatch']['_preDispatchAccount'],
               'settlementPayloads': branch['settlement']['_actualDomainPayloads'],
               'retainedArchive': branch['settlement']['_retainedArchive'],
               'finalRecords': branch['records']}
    public = {'scope': 'HOST_REPRESENTATION_FEASIBILITY', 'productionWriterChanged': False,
              'dispatchPacked8191Writes': True,
              'nativeBillingMeasured': False, 'sourceHashes': report['sourceHashes'],
              'changedInputsDuringRun': report['changedInputsDuringRun'],
              'equality': report['equality'], 'current': report['comparisons'][0]['after'],
              'samples': [{'phase': row['phase'], 'seconds': row['seconds'],
                  'pendingBytes': len(row['pendingRaw'].encode('utf-8')),
                  'bodies': {k: shape(v) for k, v in row['bodies'].items()}}
                          for row in timing.samples]}
    for path, value in ((args.fixture, fixture), (args.output, public)):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
    print(raw({'samples': len(timing.samples), 'totals': public['current']['totals'],
               'equality': public['equality'], 'changedInputs': public['changedInputsDuringRun']}))


if __name__ == '__main__':
    main()
