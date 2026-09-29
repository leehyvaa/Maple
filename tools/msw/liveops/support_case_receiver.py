"""Read configured Discord webhook exports with a bot and save complete offline HTML reports.

No inbound port, tunnel, game DB access, or Discord writes. Credentials are read from
DE_DISCORD_BOT_TOKEN and DE_DISCORD_EXPORT_WEBHOOK_URL (process or Windows user environment).
"""
import argparse
import base64
import binascii
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import logging
from logging.handlers import RotatingFileHandler
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

from support_case_html import DEFAULT_DIRECTORY, save_report

PREFIX = 'DE_SUPPORT_EXPORT_V1 '
MAX_BYTES = 1200000
PART_BYTES = 2700
MAX_PARTS = (MAX_BYTES + PART_BYTES - 1) // PART_BYTES
WORLD_ID = 'ce68c2b7c6484eaa9b7651ffbf40fccb'


def environment(name):
    value = os.environ.get(name, '')
    if value or os.name != 'nt':
        return value
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as key:
            return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return ''


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class DiscordClient:
    def __init__(self, token):
        self.token = token
        self.opener = build_opener(NoRedirect())

    def get(self, url, bot=True):
        if not url.startswith('https://discord.com/api/'):
            raise ValueError('Only the official Discord API is allowed')
        headers = {'User-Agent': 'DungeonExplorers-SupportExport/1.0'}
        if bot:
            headers['Authorization'] = 'Bot ' + self.token
        for attempt in range(6):
            try:
                with self.opener.open(Request(url, headers=headers), timeout=30) as response:
                    raw = response.read(2 * 1024 * 1024 + 1)
                    if len(raw) > 2 * 1024 * 1024:
                        raise RuntimeError('Discord response too large')
                    return json.loads(raw)
            except HTTPError as error:
                if error.code == 429 and attempt < 5:
                    try:
                        retry = float(json.loads(error.read(4096)).get('retry_after', 5))
                    except (ValueError, TypeError):
                        retry = 5
                    time.sleep(max(1, min(3600, retry)))
                    continue
                # HTTPError.__str__ may contain a secret webhook URL; never expose it.
                raise RuntimeError(f'Discord HTTP {error.code}: check bot token, channel permissions and configuration') from None
            except (URLError, TimeoutError, OSError):
                raise RuntimeError('Discord connection failed; will retry without advancing the cursor') from None
        raise RuntimeError('Discord retry limit reached')


def checksum(raw):
    value = 0
    for byte in raw:
        value = (value * 131 + byte) % 2147483647
    return value


def parse_part(message, webhook_id, world_id):
    if str(message.get('webhook_id', '')) != webhook_id:
        return None
    content = message.get('content', '')
    if not content and not message.get('embeds'):
        raise RuntimeError('Enable Message Content Intent for the Discord bot before continuing')
    if not isinstance(content, str) or not content.startswith(PREFIX):
        return None
    meta = json.loads(content[len(PREFIX):])
    if not isinstance(meta, dict):
        raise ValueError('Invalid export metadata')
    if meta.get('worldId') != world_id:
        return None
    if (not isinstance(meta.get('exportId'), str)
            or re.fullmatch(r'[A-Za-z0-9_-]{16,80}', meta['exportId']) is None
            or meta.get('environment') not in ('MAKER', 'PUBLISHED')):
        raise ValueError('Invalid export identity')
    for name in ('part', 'total', 'bytes', 'checksum'):
        if type(meta.get(name)) is not int:
            raise ValueError('Invalid export numeric metadata')
    if (not 1 <= meta['bytes'] <= MAX_BYTES
            or not 1 <= meta['part'] <= meta['total'] <= MAX_PARTS
            or meta['total'] != (meta['bytes'] + PART_BYTES - 1) // PART_BYTES
            or not 0 <= meta['checksum'] < 2147483647):
        raise ValueError('Export limits exceeded')
    embeds = message.get('embeds', [])
    if len(embeds) != 1 or not isinstance(embeds[0].get('description'), str):
        raise ValueError('Missing export data')
    encoded = embeds[0]['description']
    if len(encoded) > 3600:
        raise ValueError('Export part too large')
    raw = base64.b64decode(encoded, validate=True)
    expected = PART_BYTES if meta['part'] < meta['total'] else meta['bytes'] - PART_BYTES * (meta['total'] - 1)
    if len(raw) != expected:
        raise ValueError('Export part length mismatch')
    return meta, raw


class Archive:
    def __init__(self, path, output, channel_id, webhook_id, world_id):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.output = Path(output)
        self.scope = f'{channel_id}:{webhook_id}:{world_id}'
        self.webhook_id, self.world_id = webhook_id, world_id
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS cursors(scope TEXT PRIMARY KEY, message_id TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS exports(scope TEXT, id TEXT, env TEXT, total INTEGER, bytes INTEGER,
                checksum INTEGER, created REAL, status TEXT, PRIMARY KEY(scope,id));
            CREATE TABLE IF NOT EXISTS parts(scope TEXT, id TEXT, part INTEGER, data BLOB,
                PRIMARY KEY(scope,id,part));
        ''')

    def cursor(self, lookback_hours):
        row = self.db.execute('SELECT message_id FROM cursors WHERE scope=?', (self.scope,)).fetchone()
        if row:
            return int(row[0])
        since_ms = int((time.time() - lookback_hours * 3600) * 1000)
        return max(0, since_ms - 1420070400000) << 22

    def advance(self, message_id):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO cursors VALUES(?,?)', (self.scope, str(message_id)))

    def ingest(self, message):
        parsed = parse_part(message, self.webhook_id, self.world_id)
        if parsed is None:
            return None
        meta, data = parsed
        export_id = meta['exportId']
        identity = (meta['environment'], meta['total'], meta['bytes'], meta['checksum'])
        with self.db:
            row = self.db.execute('SELECT env,total,bytes,checksum,status FROM exports WHERE scope=? AND id=?',
                                  (self.scope, export_id)).fetchone()
            if row and tuple(row[:4]) != identity:
                raise ValueError('Conflicting export manifest')
            if row is None:
                self.db.execute('INSERT INTO exports VALUES(?,?,?,?,?,?,?,?)',
                                (self.scope, export_id, *identity, time.time(), 'PENDING'))
            previous = self.db.execute('SELECT data FROM parts WHERE scope=? AND id=? AND part=?',
                                       (self.scope, export_id, meta['part'])).fetchone()
            if previous and previous[0] != data:
                raise ValueError('Conflicting duplicate export part')
            self.db.execute('INSERT OR IGNORE INTO parts VALUES(?,?,?,?)',
                            (self.scope, export_id, meta['part'], data))
            if row and row[4] == 'SAVED':
                return None
            parts = self.db.execute('SELECT part,data FROM parts WHERE scope=? AND id=? ORDER BY part',
                                    (self.scope, export_id)).fetchall()
            if len(parts) != meta['total']:
                return None
            raw = b''.join(part[1] for part in parts)
            if len(raw) != meta['bytes'] or checksum(raw) != meta['checksum']:
                raise ValueError('Export integrity check failed')
            bundle = json.loads(raw.decode('utf-8'))
            # All unknown original fields remain in the report; scope is recorded outside the original JSON.
            destination = save_report(bundle, self.output / meta['environment'])
            self.db.execute('UPDATE exports SET status=? WHERE scope=? AND id=?', ('SAVED', self.scope, export_id))
            return destination

    def prune(self):
        # Local transport staging only; completed HTML remains until the operator deletes it.
        cutoff = time.time() - 30 * 86400
        with self.db:
            self.db.execute('DELETE FROM parts WHERE (scope,id) IN (SELECT scope,id FROM exports WHERE created<?)', (cutoff,))
            self.db.execute('DELETE FROM exports WHERE created<?', (cutoff,))


def poll(client, archive, channel_id, lookback_hours):
    """Walk backwards from a snapshot; advance only after every page is processed.

    This avoids assuming the API's `after` window chooses the oldest messages, and
    supports >100 messages and interleaved/mixed-order exports without losing parts.
    """
    cursor = archive.cursor(lookback_hours)
    newest = cursor
    before = None
    saved = []
    while True:
        url = f'https://discord.com/api/v10/channels/{channel_id}/messages?limit=100'
        if before is not None:
            url += f'&before={before}'
        messages = client.get(url)
        if not isinstance(messages, list):
            raise RuntimeError('Unexpected Discord channel response')
        if not messages:
            break
        ids = [int(message['id']) for message in messages]
        newest = max(newest, max(ids))
        for message in sorted(messages, key=lambda item: int(item['id'])):
            if int(message['id']) <= cursor:
                continue
            try:
                destination = archive.ingest(message)
            except (ValueError, TypeError, KeyError, binascii.Error, UnicodeError, RecursionError):
                # Incomplete/corrupt data never produces an HTML file or successful save notice.
                print(f'REJECTED message={message["id"]}: invalid or conflicting export data', flush=True)
                continue
            if destination:
                saved.append(destination)
                print(f'SAVED {destination}', flush=True)
        oldest = min(ids)
        if oldest <= cursor or len(messages) < 100:
            break
        if before is not None and oldest >= before:
            raise RuntimeError('Discord pagination did not advance')
        before = oldest
        time.sleep(1)
    archive.advance(newest)
    return saved


def configuration(client):
    webhook_id = environment('DE_DISCORD_EXPORT_WEBHOOK_ID')
    channel_id = environment('DE_DISCORD_EXPORT_CHANNEL_ID')
    if not webhook_id or not channel_id:
        webhook = environment('DE_DISCORD_EXPORT_WEBHOOK_URL')
        if not re.fullmatch(r'https://discord\.com/api/webhooks/[0-9]+/[A-Za-z0-9_-]+', webhook):
            raise RuntimeError('Set DE_DISCORD_EXPORT_WEBHOOK_URL or both DE_DISCORD_EXPORT_WEBHOOK_ID and DE_DISCORD_EXPORT_CHANNEL_ID (log channel only)')
        info = client.get(webhook, bot=False)
        if not webhook_id:
            webhook_id = str(info.get('id', ''))
        if not channel_id:
            channel_id = str(info.get('channel_id', ''))
    if not re.fullmatch(r'[0-9]{16,22}', webhook_id) or not re.fullmatch(r'[0-9]{16,22}', channel_id):
        raise RuntimeError('Invalid Discord webhook/channel ID')
    return channel_id, webhook_id


def acquire_instance(path):
    """Hold an OS-released lock for this archive, including after an unclean exit."""
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open('a+b')
    stream.seek(0)
    if os.name == 'nt':
        import msvcrt
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            stream.close()
            return None
    else:
        import fcntl
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            stream.close()
            return None
    return stream


class BackgroundOutput:
    def __init__(self, path):
        self.logger = logging.getLogger('support-receiver')
        self.logger.setLevel(logging.INFO)
        handler = RotatingFileHandler(path, maxBytes=1024 * 1024, backupCount=3, encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
        self.logger.addHandler(handler)

    def write(self, value):
        if value.strip():
            self.logger.info(value.rstrip())
        return len(value)

    def flush(self):
        for handler in self.logger.handlers:
            handler.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_DIRECTORY)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--world', default=WORLD_ID)
    parser.add_argument('--lookback-hours', type=int, default=24 * 30,
                        help='First run only: read up to this many hours of retained messages (default 30 days)')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--once', action='store_true')
    parser.add_argument('--background', action='store_true')
    args = parser.parse_args()
    instance = None
    if not args.check:
        instance = acquire_instance((args.database or args.output / '.receiver.sqlite').with_suffix('.lock'))
        if instance is None:
            return
    if args.background:
        args.output.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = BackgroundOutput(args.output / '.receiver.log')
    if not 1 <= args.lookback_hours <= 24 * 30:
        parser.error('--lookback-hours must be between 1 and 720')
    token = environment('DE_DISCORD_BOT_TOKEN')
    if not token:
        parser.error('DE_DISCORD_BOT_TOKEN is missing. Configure the legacy Discord recovery bot before running this receiver.')
    client = DiscordClient(token)
    while True:
        try:
            channel_id, webhook_id = configuration(client)
            client.get('https://discord.com/api/v10/users/@me')
            sample = client.get(f'https://discord.com/api/v10/channels/{channel_id}/messages?limit=1')
            if sample:
                parse_part(sample[0], webhook_id, args.world)
            break
        except (RuntimeError, ValueError, TypeError) as error:
            if not args.background:
                parser.error(str(error))
            print(f'CONNECT RETRY: {error}', flush=True)
            time.sleep(30)
    print(f'Connected. Output: {args.output.resolve()} (MAKER / PUBLISHED)', flush=True)
    if args.check:
        return
    archive = Archive(args.database or args.output / '.receiver.sqlite', args.output, channel_id, webhook_id, args.world)
    try:
        while True:
            try:
                poll(client, archive, channel_id, args.lookback_hours)
                archive.prune()
            except (RuntimeError, OSError, sqlite3.Error) as error:
                print(f'RETRY: {error}', flush=True)
                if args.once:
                    raise SystemExit(1) from None
            if args.once:
                break
            time.sleep(5)
    except KeyboardInterrupt:
        print('Stopped. Restart to resume from the saved cursor.', flush=True)
    finally:
        archive.db.close()


if __name__ == '__main__':
    main()
