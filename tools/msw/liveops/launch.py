"""One entry point per operator tool: configure once, download, then open locally."""
import argparse
from datetime import datetime
import getpass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit

from analytics import doctor
from analytics_export import fetch_package, export_sqlite_from_package
from analytics_http import serve
from support_remote import download

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[2]


def config_directory():
    return Path(os.environ.get('LOCALAPPDATA', Path.home() / '.local/share')) / 'DungeonExplorers/LiveOps'


def validate_config(config, kind):
    if not isinstance(config, dict):
        raise ValueError('설정은 JSON 객체여야 합니다.')
    origin = urlsplit(config.get('origin', ''))
    if (origin.scheme != 'https' or not origin.hostname or origin.username or origin.password
            or origin.path or origin.query or origin.fragment):
        raise ValueError('서버 주소는 경로 없는 HTTPS 주소여야 합니다.')
    token_key = 'export_token' if kind == 'analytics' else 'support_download_token'
    if not isinstance(config.get(token_key), str) or len(config[token_key]) < 32:
        raise ValueError('다운로드 토큰은 32자 이상이어야 합니다.')
    if not isinstance(config.get('worldId'), str) or not config['worldId'].strip():
        raise ValueError('월드 ID가 필요합니다.')
    if config.get('environment') not in ('MAKER', 'PUBLISHED'):
        raise ValueError('환경은 MAKER 또는 PUBLISHED여야 합니다.')
    if kind == 'analytics' and config.get('profile', 'ANALYTICS') not in ('ANALYTICS', 'OWNER_INSPECTION'):
        raise ValueError('분석 프로필이 올바르지 않습니다.')
    return config


def ensure_config(path, kind):
    if path.exists():
        return validate_config(json.loads(path.read_text(encoding='utf-8-sig')), kind)
    if not sys.stdin.isatty():
        raise ValueError(f'연결 설정이 없습니다. CMD를 직접 실행해 최초 설정하세요: {path}')
    print('최초 연결 설정입니다. 설정은 이 PC에 저장되며 다음 실행부터 재사용합니다.')
    print('토큰은 입력해도 화면에 표시되지 않습니다. 수집 서버에서 발급한 다운로드 전용 토큰을 사용하세요.')
    token_key = 'export_token' if kind == 'analytics' else 'support_download_token'
    config = {'origin': input('수집 서버 HTTPS 주소: ').strip().rstrip('/'),
              'worldId': input('월드 ID: ').strip(),
              'environment': input('환경 [PUBLISHED / MAKER, 기본 PUBLISHED]: ').strip().upper() or 'PUBLISHED',
              token_key: getpass.getpass('분석 다운로드 토큰: ' if kind == 'analytics' else '문의 다운로드 토큰: ').strip()}
    if kind == 'analytics':
        config['profile'] = 'ANALYTICS'
    validate_config(config, kind)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(config, stream, ensure_ascii=False, indent=2)
    print(f'연결 설정 저장: {path}')
    return config


def open_folder(path):
    if os.name == 'nt':
        os.startfile(str(path))
    else:
        subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', str(path)])


def error_label(error):
    # Network exceptions can include request URLs; do not print credentials or raw response bodies.
    return getattr(error, 'code', None) or type(error).__name__


def launch_analytics(config_path, output, config, *, offline=False, no_open=False, port=8766):
    scope = {key: config.get(key, 'ANALYTICS' if key == 'profile' else '')
             for key in ('origin', 'worldId', 'environment', 'profile')}
    identity = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()[:20]
    directory = output / identity
    directory.mkdir(parents=True, exist_ok=True)
    database = directory / 'analytics.sqlite'
    stale = offline
    if not offline:
        try:
            print('최신 분석 자료를 다운로드하는 중입니다...', flush=True)
            package = fetch_package(config_path, directory)
            export_sqlite_from_package(package['path'], database)
        except Exception as error:
            print(f'최신 자료를 받지 못했습니다 ({error_label(error)}). 기존 자료는 유지됩니다.')
            if not database.exists() or not sys.stdin.isatty():
                return 1
            if input('이전에 받은 자료를 여시겠습니까? [y/N]: ').strip().lower() != 'y':
                return 1
            stale = True
    if not database.exists():
        print('이 연결 설정으로 받은 분석 자료가 없습니다.')
        return 1
    saved_at = datetime.fromtimestamp(database.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
    notice = (f'기존 자료 보기 - 최신 다운로드가 아닙니다. 마지막 다운로드: {saved_at}' if stale
              else f'이번 실행에서 다운로드한 자료입니다. 다운로드 시각: {saved_at}. 실제 기록 기준 시각은 분석 결과의 as_of를 확인하세요.')
    print(notice)
    return serve(ROOT, database, port=port, open_browser=not no_open, source_notice=notice)


def launch_support(config_path, output, *, offline=False, no_open=False):
    if offline:
        print('기존 문의 자료 보기 - 이번에는 서버에서 새 자료를 받지 않습니다.')
        if not output.is_dir():
            print('저장된 문의 폴더가 없습니다.')
            return 1
    else:
        try:
            print('최신 문의 자료를 다운로드하는 중입니다...', flush=True)
            download(config_path, output)
        except Exception as error:
            print(f'문의 다운로드에 실패했습니다 ({error_label(error)}). 기존 자료는 유지됩니다.')
            if output.is_dir() and sys.stdin.isatty():
                if input('기존 문의 폴더를 여시겠습니까? [y/N]: ').strip().lower() == 'y':
                    print('기존 자료 보기 - 최신 다운로드 완료가 아닙니다.')
                    if not no_open:
                        open_folder(output)
            return 1
        output.mkdir(parents=True, exist_ok=True)
        print(f'문의 다운로드 완료: {output}')
    if not no_open:
        open_folder(output)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=('analytics', 'support'))
    parser.add_argument('--config', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--offline', action='store_true', help='서버 연결 없이 기존 자료 열기')
    parser.add_argument('--no-open', action='store_true', help='브라우저 또는 폴더 자동 열기 생략')
    parser.add_argument('--port', type=int, default=8766)
    args = parser.parse_args(argv)
    config_path = args.config or config_directory() / f'{args.kind}-remote.json'
    output = args.output or (ROOT / 'data/downloads' if args.kind == 'analytics' else PROJECT / 'SupportExports')
    try:
        if args.kind == 'support' and args.offline:
            return launch_support(config_path, output, offline=True, no_open=args.no_open)
        config = ensure_config(config_path, args.kind)
        if args.kind == 'analytics':
            if doctor() != 0:
                return 1
            return launch_analytics(config_path, output, config, offline=args.offline,
                                    no_open=args.no_open, port=args.port)
        return launch_support(config_path, output, no_open=args.no_open)
    except (EOFError, KeyboardInterrupt):
        print('\n실행을 취소했습니다.')
        return 1
    except Exception as error:
        print(f'실행하지 못했습니다 ({error_label(error)}). 연결 설정을 확인하세요: {config_path}')
        return 1


if __name__ == '__main__':
    sys.exit(main())
