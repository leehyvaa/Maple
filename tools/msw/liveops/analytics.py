"""Local analytics commands: doctor, serve, import, export, fetch, verify."""
import argparse
import sqlite3
import sys
from pathlib import Path

from analytics_contracts import APP_VERSION, ContractError, canonical
from analytics_export import build_package, fetch_package, verify_package
from analytics_http import serve
from analytics_store import import_json_text, import_ndjson


ROOT = Path(__file__).resolve().parent


def doctor():
    version = sys.version_info
    backup = hasattr(sqlite3.Connection, 'backup')
    progress = hasattr(sqlite3.Connection, 'set_progress_handler')
    verified = version[:2] == (3, 13) and backup and progress
    print(canonical({
        'app_version': APP_VERSION,
        'python': f'{version.major}.{version.minor}.{version.micro}',
        'sqlite': sqlite3.sqlite_version,
        'backup': backup,
        'progress_handler': progress,
        'support': 'VERIFIED_3_13' if verified else 'UNVERIFIED_PYTHON',
        'packages': [],
    }))
    return 0 if verified else 3


def _import(args):
    source = Path(args.input)
    output = Path(args.output)
    protected = {source.resolve()}
    if args.subject_key:
        protected.add(Path(args.subject_key).resolve())
    destinations = {
        output.resolve(),
        output.with_suffix(output.suffix + '.partial').resolve(),
    }
    if destinations & protected:
        raise ContractError('IMPORT_OUTPUT_COLLISION')
    secret = Path(args.subject_key).read_text(encoding='utf-8').strip() if args.subject_key else ''
    if args.profile == 'ANALYTICS' and len(secret) < 32:
        raise ContractError('SUBJECT_KEY_UNAVAILABLE')
    if source.suffix.lower() == '.ndjson' or source.suffix.lower() == '.jsonl':
        return import_ndjson(args.output, source, args.profile, secret, args.world, args.environment)
    text = source.read_text(encoding='utf-8')
    return import_json_text(args.output, text, args.profile, secret, world=args.world, environment=args.environment)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Dungeon Explorers analytics')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('doctor')
    serve_parser = sub.add_parser('serve')
    serve_parser.add_argument('--data')
    serve_parser.add_argument('--port', type=int, default=8766)
    serve_parser.add_argument('--idle-seconds', type=int, default=120)
    serve_parser.add_argument('--no-browser', action='store_true')
    import_parser = sub.add_parser('import')
    import_parser.add_argument('--input', required=True)
    import_parser.add_argument('--output', required=True)
    import_parser.add_argument('--profile', choices=['ANALYTICS', 'OWNER_INSPECTION'], default='ANALYTICS')
    import_parser.add_argument('--subject-key')
    import_parser.add_argument('--world')
    import_parser.add_argument('--environment', choices=['MAKER', 'PUBLISHED'])
    export_parser = sub.add_parser('export')
    export_parser.add_argument('--source', required=True)
    export_parser.add_argument('--output', required=True)
    export_parser.add_argument('--world', required=True)
    export_parser.add_argument('--environment', choices=['MAKER', 'PUBLISHED'], required=True)
    export_parser.add_argument('--profile', choices=['ANALYTICS', 'OWNER_INSPECTION'], default='ANALYTICS')
    export_parser.add_argument('--subject-key', required=True)
    fetch_parser = sub.add_parser('fetch')
    fetch_parser.add_argument('--config', required=True)
    fetch_parser.add_argument('--output', required=True)
    verify_parser = sub.add_parser('verify')
    verify_parser.add_argument('--package', required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'doctor':
            return doctor()
        if args.command == 'serve':
            data = args.data
            if data is None:
                for candidate in (ROOT / 'data' / 'analytics.sqlite', ROOT / 'analytics.sqlite'):
                    if candidate.exists():
                        data = str(candidate)
                        break
            return serve(ROOT, data, args.port, args.idle_seconds, open_browser=not args.no_browser)
        if args.command == 'import':
            print(canonical(_import(args)))
            return 0
        if args.command == 'export':
            secret = Path(args.subject_key).read_text(encoding='utf-8').strip()
            print(canonical(build_package(args.source, args.output, args.profile, secret, args.world, args.environment)))
            return 0
        if args.command == 'fetch':
            print(canonical(fetch_package(args.config, args.output)))
            return 0
        if args.command == 'verify':
            print(canonical({'ok': True, 'manifest_package': verify_package(args.package).get('package_id')}))
            return 0
    except ContractError as exc:
        print(canonical({'ok': False, 'code': exc.code}))
        return 2
    return 1


if __name__ == '__main__':
    sys.exit(main())
