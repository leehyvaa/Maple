"""Download Oracle-hosted support cases and build offline HTML reports.

The private bearer token is read only from the operator config file.  Cursor state
contains no credential, and advances only after both JSON and HTML are durable.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, build_opener, HTTPRedirectHandler

from support_case_html import save_report


MAX_BYTES = 1200000
STORE_ID = re.compile(r'[0-9a-f]{32}')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def load_config(path):
    value = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(value, dict):
        raise ValueError('Support download config must be an object')
    origin = value.get('origin')
    token = value.get('support_download_token')
    world = value.get('worldId')
    environment = value.get('environment')
    if not isinstance(origin, str) or re.fullmatch(r'https://[A-Za-z0-9.-]+(?::\d+)?', origin) is None:
        raise ValueError('origin must be one HTTPS origin without a path')
    if not isinstance(token, str) or len(token) < 32:
        raise ValueError('support_download_token is missing or too short')
    if not isinstance(world, str) or not world or environment not in ('MAKER', 'PUBLISHED'):
        raise ValueError('worldId/environment is invalid')
    return dict(origin=origin, token=token, world=world, environment=environment)


class Client:
    def __init__(self, config):
        self.config = config
        self.opener = build_opener(NoRedirect())

    def request(self, path, body=None, maximum=MAX_BYTES):
        headers = {'Authorization': 'Bearer ' + self.config['token'],
                   'User-Agent': 'DungeonExplorers-SupportDownload/1.0'}
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        request = Request(self.config['origin'] + path, data=data, headers=headers)
        try:
            with self.opener.open(request, timeout=60) as response:
                raw = response.read(maximum + 1)
                if len(raw) > maximum:
                    raise RuntimeError('Support response is too large')
                return raw, dict(response.headers)
        except HTTPError as error:
            # Never stringify the request: it carries a private bearer credential.
            raise RuntimeError(f'Support server returned HTTP {error.code}') from None
        except (URLError, TimeoutError, OSError):
            raise RuntimeError('Support server connection failed') from None

    def list(self, after):
        raw, _ = self.request('/support/exports/list', {
            'worldId': self.config['world'], 'environment': self.config['environment'],
            'after': after, 'limit': 100}, 1024 * 1024)
        value = json.loads(raw)
        if not isinstance(value, dict) or value.get('ok') is not True or not isinstance(value.get('cases'), list):
            raise RuntimeError('Support server returned an invalid list')
        return value

    def file(self, metadata):
        export_id = metadata.get('exportId')
        if (not isinstance(export_id, str) or re.fullmatch(r'[A-Za-z0-9_-]{16,256}', export_id) is None
                or (len(export_id) > 80 and not export_id.startswith('support-auto-v1-'))):
            raise RuntimeError('Support list contains an invalid export id')
        raw, headers = self.request('/support/exports/file/' + quote(export_id, safe=''), maximum=MAX_BYTES)
        if type(metadata.get('bytes')) is not int or metadata['bytes'] != len(raw):
            raise RuntimeError('Support case length mismatch')
        digest = hashlib.sha256(raw).hexdigest()
        if metadata.get('sha256') != digest:
            raise RuntimeError('Support case hash mismatch')
        etag = headers.get('ETag', '').strip('"')
        if etag and etag != digest:
            raise RuntimeError('Support case ETag mismatch')
        value = json.loads(raw.decode('utf-8'))
        if not isinstance(value, dict) or value.get('kind') != 'DE_SUPPORT_CASE' \
                or value.get('schemaVersion') != 1 or value.get('caseId') != metadata.get('caseId'):
            raise RuntimeError('Support case schema mismatch')
        return raw, value, digest


def atomic_bytes(path, raw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.support-', suffix='.tmp', delete=False) as stream:
            scratch = Path(stream.name)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(scratch, path)
    finally:
        if scratch is not None:
            scratch.unlink(missing_ok=True)


def read_state(path, config):
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        value = {}
    # SQLite seq values are local to one collector database.  A host migration or
    # restore can restart them, so a cursor from another origin must never carry over.
    scope = [config['origin'], config['world'], config['environment']]
    if not isinstance(value, dict) or value.get('scope') != scope or type(value.get('cursor')) is not int:
        return {'scope': scope, 'cursor': 0}
    state = {'scope': scope, 'cursor': max(0, value['cursor'])}
    store_id = value.get('storeId')
    if isinstance(store_id, str) and STORE_ID.fullmatch(store_id):
        state['storeId'] = store_id
    else:
        # Legacy state has no server identity.  Rescan once instead of trusting
        # a database-local sequence value whose source can no longer be proven.
        state['cursor'] = 0
    return state


def write_state(path, state):
    atomic_bytes(path, json.dumps(state, ensure_ascii=False, sort_keys=True,
                                  separators=(',', ':')).encode('utf-8'))


def listing_store_id(listing):
    store_id = listing.get('storeId') if isinstance(listing, dict) else None
    if not isinstance(store_id, str) or STORE_ID.fullmatch(store_id) is None:
        raise RuntimeError('Support server store identity is missing or invalid')
    return store_id


def download(config_path, output):
    config = load_config(config_path)
    output = Path(output).resolve()
    environment_directory = output / config['environment']
    state_path = output / '.oracle-fetch.json'
    state = read_state(state_path, config)
    client = Client(config)
    saved = []
    first_page = True
    while True:
        requested_after = state['cursor']
        listing = client.list(requested_after)
        store_id = listing_store_id(listing)
        bound_store_id = state.get('storeId')
        if bound_store_id != store_id:
            if not first_page:
                raise RuntimeError('Support store changed during download')
            state = {'scope': state['scope'], 'cursor': 0, 'storeId': store_id}
            write_state(state_path, state)
            if requested_after != 0:
                listing = client.list(0)
                if listing_store_id(listing) != store_id:
                    raise RuntimeError('Support store changed during download')
        cases = listing['cases']
        for metadata in cases:
            seq = metadata.get('seq')
            if type(seq) is not int or seq <= state['cursor']:
                raise RuntimeError('Support cursor did not advance')
            raw, bundle, digest = client.file(metadata)
            safe_case = re.sub(r'[^A-Za-z0-9_-]', '_', bundle['caseId'])[:80] or 'case'
            json_path = environment_directory / f'support-{safe_case}-{digest[:16]}.json'
            if json_path.exists() and hashlib.sha256(json_path.read_bytes()).hexdigest() != digest:
                raise RuntimeError('Existing support JSON conflicts with the server copy')
            if not json_path.exists():
                atomic_bytes(json_path, raw)
            report = save_report(bundle, environment_directory)
            saved.append((json_path, report))
            state['cursor'] = seq
            write_state(state_path, state)
            print(f'SAVED {report}', flush=True)
        first_page = False
        if len(cases) < 100:
            break
    if not saved:
        print('No new support cases.', flush=True)
    return saved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        download(args.config, args.output)
    except (ValueError, RuntimeError, OSError, TypeError, UnicodeError, RecursionError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
