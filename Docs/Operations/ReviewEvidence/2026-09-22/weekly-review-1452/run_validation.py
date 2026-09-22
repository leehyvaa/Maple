"""Record one explicitly supplied local validation command; never retry it."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]


def main():
    label = sys.argv[1]
    command = sys.argv[2:]
    if not re.fullmatch(r'[a-z0-9_-]+', label) or not command:
        raise ValueError('Expected a new evidence label and a command')
    output_path = HERE / (label + '.log')
    summary_path = HERE / (label + '.json')
    if output_path.exists() or summary_path.exists():
        raise FileExistsError('Evidence labels must not be reused')
    paths = sorted((ROOT / 'tools/msw/liveops').glob('analytics*.py'))
    paths += sorted((ROOT / 'tools/msw/liveops/tests').glob('test_analytics*.py'))
    paths += [ROOT / 'tools/msw/liveops/verify_analytics.py']
    hashes = {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in paths}
    started = datetime.datetime.now().astimezone().isoformat()
    clock = time.perf_counter()
    result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=180)
    ended = datetime.datetime.now().astimezone().isoformat()
    elapsed = time.perf_counter() - clock
    output_path.write_bytes(result.stdout)
    text = result.stdout.decode('utf-8', errors='replace')
    suites = [{'tests': int(count), 'seconds': float(seconds)}
              for count, seconds in re.findall(r'^Ran (\d+) tests? in ([\d.]+)s', text, re.MULTILINE)]
    summary = {'command': command, 'cwd': str(ROOT), 'started_at': started,
               'ended_at': ended, 'exit_code': result.returncode, 'elapsed_seconds': elapsed,
               'unittest_suites': suites, 'raw_output': output_path.name,
               'source_hashes_at_start': hashes,
               'source_changes_during_run': [path.relative_to(ROOT).as_posix() for path in paths
                   if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path.relative_to(ROOT).as_posix()]]}
    summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    sys.stdout.buffer.write(result.stdout)
    sys.stdout.flush()
    print(json.dumps({key: value for key, value in summary.items() if key != 'source_hashes_at_start'}))
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
