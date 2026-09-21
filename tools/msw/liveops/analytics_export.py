"""Consistent snapshots, analytics packages, and verified downloads."""
import hashlib
import io
import json
import os
import sqlite3
import time
import urllib.request
import zipfile
from pathlib import Path

from analytics_contracts import APP_VERSION, ContractError, canonical, html_escape, sha256_text
from analytics_store import connect, import_documents, meta_map, open_ready


APP_FILES = (
    'analytics.py', 'analytics_store.py', 'analytics_metrics.py', 'analytics_http.py',
    'analytics_export.py', 'analytics_contracts.py', 'event_catalog.json', 'metric_catalog.json',
    'index.html', 'app.js', 'style.css',
)
MAX_UNCOMPRESSED = 2 * 1024 * 1024 * 1024
READ_CHUNK = 1024 * 1024


def backup_database(source, destination):
    source = Path(source)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        destination.unlink()
    src = sqlite3.connect(source)
    dst = sqlite3.connect(destination)
    try:
        src.backup(dst)
        dst.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        dst.execute('PRAGMA journal_mode=DELETE')
        dst.commit()
    finally:
        dst.close()
        src.close()
    return destination


def _documents_from_archive(path, world, environment):
    db = sqlite3.connect(f'{Path(path).resolve().as_uri()}?mode=ro', uri=True)
    try:
        scope = canonical([world, environment]) if world and environment else None
        query = 'SELECT body FROM documents ORDER BY received,id'
        args = ()
        if scope:
            query = 'SELECT body FROM documents WHERE scope=? ORDER BY received,id'
            args = (scope,)
        for (body,) in db.execute(query, args):
            yield json.loads(body)
    finally:
        db.close()


def build_package(source_db, output_zip, profile, secret, world, environment, app_dir=None):
    output_zip = Path(output_zip)
    work = output_zip.with_suffix('.work')
    if work.exists():
        for child in work.rglob('*'):
            if child.is_file():
                child.unlink()
    data_dir = work / 'data'
    data_dir.mkdir(parents=True, exist_ok=True)
    snapshot = data_dir / 'source-snapshot.sqlite'
    started = int(time.time() * 1000)
    backup_database(source_db, snapshot)
    analytics_path = data_dir / 'analytics.sqlite'
    documents = list(_documents_from_archive(snapshot, world, environment))
    imported = import_documents(analytics_path, documents, profile, secret, world, environment)
    completed = int(time.time() * 1000)
    app_dir = Path(app_dir or Path(__file__).resolve().parent)
    app_out = work / 'app'
    app_out.mkdir(exist_ok=True)
    for name in APP_FILES:
        target = app_out / name
        target.write_bytes((app_dir / name).read_bytes())
    (work / 'StartAnalytics.cmd').write_text(
        '@echo off\r\ncd /d "%~dp0"\r\npy -3 app\\analytics.py serve --data data\\analytics.sqlite %*\r\nif errorlevel 1 python app\\analytics.py serve --data data\\analytics.sqlite %*\r\n',
        encoding='utf-8')
    (work / 'README_ko.txt').write_text(
        'StartAnalytics.cmd를 실행하면 기본 브라우저에서 이 패키지를 분석합니다.\r\n'
        '인터넷과 추가 설치는 필요 없습니다. 검증된 Python 3.13이 필요합니다.\r\n'
        '이 파일은 수집 당시 보관된 범위이며 수집되지 않은 과거를 포함하지 않습니다.\r\n'
        f'profile={profile}\r\nSYNTHETIC 표시가 없으면 운영 자료일 수 있습니다.\r\n',
        encoding='utf-8')
    db = open_ready(analytics_path)
    try:
        meta = meta_map(db)
        counts = {row['source_kind']: row['n'] for row in db.execute('SELECT source_kind,COUNT(*) n FROM raw_records GROUP BY source_kind')}
    finally:
        db.close()
    snapshot.unlink(missing_ok=True)
    for suffix in ('-wal', '-shm'):
        Path(str(snapshot) + suffix).unlink(missing_ok=True)
    manifest = {
        'format_version': 1,
        'package_id': imported['package_id'],
        'export_id': sha256_text(canonical([imported['package_id'], started]))[:24],
        'world_id': world,
        'environment': environment,
        'export_profile': profile,
        'selection_mode': 'SNAPSHOT_SCOPE',
        'snapshot_started_at': started,
        'snapshot_completed_at': completed,
        'analysis_as_of_utc_ms': meta.get('analysis_as_of_utc_ms'),
        'schema_version': meta.get('schema_version'),
        'adapter_version': meta.get('adapter_version'),
        'metric_version': meta.get('metric_version'),
        'app_version': APP_VERSION,
        'source_counts_by_kind': counts,
        'exported_counts_by_kind': counts,
        'excluded_counts_by_reason': imported['counts'],
        'completion_state': 'FINALIZED',
        'files': [],
    }
    payload_files = [path for path in work.rglob('*') if path.is_file()]
    for path in payload_files:
        relative = path.relative_to(work).as_posix()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest['files'].append({'path': relative, 'bytes': path.stat().st_size, 'sha256': digest})
    manifest_bytes = canonical(manifest).encode('utf-8')
    (work / 'manifest.json').write_bytes(manifest_bytes)
    (work / 'manifest.sha256').write_text(hashlib.sha256(manifest_bytes).hexdigest() + '\n', encoding='utf-8')
    partial_zip = output_zip.with_suffix(output_zip.suffix + '.partial')
    if partial_zip.exists():
        partial_zip.unlink()
    with zipfile.ZipFile(partial_zip, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in work.rglob('*'):
            if path.is_file():
                archive.write(path, path.relative_to(work).as_posix())
    os.replace(partial_zip, output_zip)
    return {'ok': True, 'package': str(output_zip), 'manifest': manifest}


def _safe_zip_name(name):
    if not name or name.startswith('/') or name.startswith('\\') or ':' in name or name.startswith('..'):
        raise ContractError('ZIP_PATH')
    parts = Path(name).parts
    if any(part in ('..', '') for part in parts):
        raise ContractError('ZIP_PATH')
    lowered = name.replace('\\', '/').lower()
    allowed = {
        'startanalytics.cmd', 'readme_ko.txt', 'manifest.json', 'manifest.sha256',
        'data/analytics.sqlite',
    }
    allowed.update('app/' + item.lower() for item in (
        'analytics.py', 'analytics_store.py', 'analytics_metrics.py', 'analytics_http.py',
        'analytics_export.py', 'analytics_contracts.py', 'event_catalog.json', 'metric_catalog.json',
        'index.html', 'app.js', 'style.css'))
    if lowered not in allowed:
        raise ContractError('ZIP_UNLISTED_FILE')
    return name.replace('\\', '/')


def verify_package(path):
    path = Path(path)
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(item.lower() for item in names)):
            raise ContractError('ZIP_CASE_COLLISION')
        total = 0
        for info in archive.infolist():
            _safe_zip_name(info.filename)
            total += info.file_size
            if total > MAX_UNCOMPRESSED or info.file_size < 0:
                raise ContractError('ZIP_TOO_LARGE')
        manifest_bytes = archive.read('manifest.json')
        digest = archive.read('manifest.sha256').decode('utf-8').strip()
        if digest != hashlib.sha256(manifest_bytes).hexdigest():
            raise ContractError('MANIFEST_HASH')
        manifest = json.loads(manifest_bytes)
        if manifest.get('completion_state') != 'FINALIZED':
            raise ContractError('PACKAGE_NOT_FINAL')
        listed = {item['path']: item for item in manifest['files']}
        for info in archive.infolist():
            if info.filename in ('manifest.json', 'manifest.sha256'):
                continue
            item = listed.get(info.filename)
            if item is None:
                raise ContractError('ZIP_UNLISTED')
            payload = archive.read(info.filename)
            if len(payload) != item['bytes'] or hashlib.sha256(payload).hexdigest() != item['sha256']:
                raise ContractError('FILE_HASH')
        if 'data/analytics.sqlite' not in listed:
            raise ContractError('DATA_MISSING')
    return manifest


def export_sqlite_from_package(package, destination):
    manifest = verify_package(package)
    destination = Path(destination)
    with zipfile.ZipFile(package) as archive:
        payload = archive.read('data/analytics.sqlite')
    partial = destination.with_suffix(destination.suffix + '.partial')
    partial.write_bytes(payload)
    db = open_ready(partial)
    db.close()
    os.replace(partial, destination)
    return {'ok': True, 'manifest': manifest, 'path': str(destination)}


def html_report(result):
    rows = result.get('rows') or []
    body = ''.join('<pre>' + html_escape(canonical(row)) + '</pre>' for row in rows[:50])
    summary = html_escape(canonical(result.get('summary')))
    flags = html_escape(','.join(result.get('quality_flags') or []))
    return f'''<!doctype html><meta charset="utf-8"><title>분석 보고서</title>
<style>body{{font-family:sans-serif}} pre{{white-space:pre-wrap}}</style>
<h1>{html_escape(result.get('metric_id'))}</h1>
<p>package={html_escape(result.get('package_id'))} metric={html_escape(result.get('metric_version'))} as_of={html_escape(result.get('as_of'))}</p>
<p>품질 {flags}</p><h2>요약</h2><pre>{summary}</pre><h2>결과</h2>{body}'''


def fetch_package(config_path, output_dir):
    config = json.loads(Path(config_path).read_text(encoding='utf-8'))
    origin = config.get('origin') or ''
    if not origin.startswith('https://') or origin.endswith('/'):
        raise ContractError('FETCH_ORIGIN')
    token = config.get('export_token') or ''
    if len(token) < 32:
        raise ContractError('FETCH_TOKEN')
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    request_body = canonical({'worldId': config['worldId'], 'environment': config['environment'], 'profile': config.get('profile', 'ANALYTICS')}).encode()
    created = _json_request(origin + '/exports/request', request_body, token)
    file_id = created['fileId']
    status = None
    for _ in range(60):
        status = _json_request(origin + '/exports/status', canonical({'fileId': file_id}).encode(), token)
        if status.get('state') in ('READY', 'FAILED', 'CANCELED', 'EXPIRED'):
            break
        time.sleep(0.2)
    if not status or status.get('state') != 'READY':
        raise ContractError('FETCH_NOT_READY')
    destination = output_dir / 'analytics.zip.part'
    _download_range(origin + '/exports/file/' + file_id, token, destination, status.get('sha256'))
    final = output_dir / 'analytics.zip'
    os.replace(destination, final)
    verify_package(final)
    return {'ok': True, 'path': str(final)}


def _json_request(url, body, token):
    request = urllib.request.Request(url, data=body, headers={
        'Authorization': 'Bearer ' + token,
        'Content-Type': 'application/json',
        'User-Agent': 'DungeonExplorers-Analytics/2.0',
    }, method='POST')
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode('utf-8'))


def _download_range(url, token, destination, expected_hash):
    existing = destination.stat().st_size if destination.exists() else 0
    headers = {'Authorization': 'Bearer ' + token, 'User-Agent': 'DungeonExplorers-Analytics/2.0'}
    if existing:
        headers['Range'] = f'bytes={existing}-'
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response, destination.open('ab' if existing else 'wb') as handle:
        while True:
            chunk = response.read(READ_CHUNK)
            if not chunk:
                break
            handle.write(chunk)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    if expected_hash and digest != expected_hash:
        raise ContractError('DOWNLOAD_HASH')
    return digest
