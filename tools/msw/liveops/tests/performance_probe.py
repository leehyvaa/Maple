"""Streaming insert probe. It records measured time and does not claim a platform limit."""
import argparse
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analytics_metrics import calculate
from analytics_store import import_documents, open_ready


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--events', type=int, default=100000)
    args = parser.parse_args()
    events = []
    documents = []
    base = 1_700_000_000_000
    for index in range(args.events):
        events.append({
            'event_name': 'account_created', 'event_version': 1, 'event_id': f'e{index}',
            'source_authority': 'SERVER_COMMITTED', 'occurred_at_utc_ms': base + index,
            'subject_ref': f'u{index % 10000}', 'payload': {'created_at_utc_ms': base},
        })
        if len(events) == 100:
            documents.append({'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': f'b{index}',
                              'worldId': 'bench', 'environment': 'MAKER', 'producerBootId': 'boot', 'events': events})
            events = []
    if events:
        documents.append({'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': 'tail',
                          'worldId': 'bench', 'environment': 'MAKER', 'producerBootId': 'boot', 'events': events})
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'bench.sqlite'
        started = time.perf_counter()
        import_documents(path, documents, 'ANALYTICS', 'benchmark-secret-value-32-characters', as_of=base + args.events)
        imported = time.perf_counter() - started
        db = open_ready(path)
        try:
            started = time.perf_counter()
            result = calculate(db, 'overview')
            queried = time.perf_counter() - started
        finally:
            db.close()
    print({'events': args.events, 'import_seconds': round(imported, 3), 'overview_seconds': round(queried, 3),
           'new_users': result['summary']['new_users'], 'synthetic': True})
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
