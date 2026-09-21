"""Synthetic demo dataset. It is never described as live player data."""
from analytics_store import import_documents

SECRET = 'synthetic-test-only-secret-key-32'


def build_demo(path):
    event = {
        'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': 'demo-batch',
        'worldId': 'synthetic-world', 'environment': 'MAKER', 'producerBootId': 'demo-boot',
        'events': [{
            'event_name': 'account_created', 'event_version': 1, 'event_id': 'demo-created',
            'source_authority': 'SERVER_COMMITTED', 'occurred_at_utc_ms': 1_780_000_000_000,
            'subject_ref': 'synthetic-user', 'payload': {'created_at_utc_ms': 1_780_000_000_000},
        }],
    }
    return import_documents(path, [event], 'ANALYTICS', SECRET, 'synthetic-world', 'MAKER', as_of=1_780_000_000_000)
