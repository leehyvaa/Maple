"""One entry point for the analytics verification suites."""
import argparse
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def run(command):
    started = time.time()
    completed = subprocess.run(command, cwd=ROOT, text=True)
    return {'command': command, 'exit_code': completed.returncode, 'seconds': round(time.time() - started, 3)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--suite', default='core', choices=['core', 'migration', 'package', 'performance', 'browser', 'all'])
    parser.add_argument('--events', type=int, default=100000)
    args = parser.parse_args(argv)
    results = []
    if args.suite in ('core', 'migration', 'package', 'all'):
        results.append(run([sys.executable, '-B', '-m', 'unittest', 'tests.test_analytics_contract',
                            'tests.test_analytics_import_regression', 'tests.test_analytics_query_regression',
                            'tests.test_analytics_dataset_identity_regression',
                            'tests.test_analytics_publish_atomicity_regression',
                            'tests.test_analytics_identity_conflict_regression',
                            'tests.test_analytics_content_outcomes_time_regression',
                            'tests.test_analytics_terminal_unknown_regression',
                            'tests.test_analytics_export_streaming_regression',
                            'tests.test_analytics_export_source_protection_regression',
                            'tests.test_analytics_export_regression', 'tests.test_analytics_remote_regression',
                            'tests.test_analytics_viewer_regression',
                            'tests.test_analytics_viewer_session_regression',
                            'tests.test_analytics_collection_economy_regression',
                            'tests.test_analytics_economy_order_regression',
                            'tests.test_analytics_economy_journal_regression',
                            'tests.test_analytics_population_regression',
                            'tests.test_analytics_storage_metrics_regression',
                            'tests.test_analytics_journey_windows_regression',
                            'tests.test_collector_ingest_concurrency_regression',
                            'test_collector.py']))
    if args.suite in ('performance', 'all'):
        results.append(run([sys.executable, str(ROOT / 'tests' / 'performance_probe.py'), '--events', str(args.events)]))
    if args.suite in ('browser', 'all'):
        results.append(run(['node', str(ROOT / 'browser_test.cjs')]))
    print({'suite': args.suite, 'results': results})
    return 0 if results and all(item['exit_code'] == 0 for item in results) else 1


if __name__ == '__main__':
    sys.exit(main())
