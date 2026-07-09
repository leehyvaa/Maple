import { createHash } from 'node:crypto';
import { access, mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const RAW_PAGES_DIR = path.resolve('work', 'msw_docs_raw', 'pages');
const OUT_ROOT = path.resolve('outputs', 'MapleStoryWorldsOfficialDocs');
const ASSETS_ROOT = path.join(OUT_ROOT, 'assets');
const MANIFEST_PATH = path.join(ASSETS_ROOT, 'manifest.jsonl');
const CONCURRENCY = 12;
const scanOnly = process.argv.includes('--scan-only');

const hash = (value) => createHash('sha256').update(value).digest('hex');
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function extractUrl(destination) {
  const value = destination.trim();
  const match = value.match(/^(https?:\/\/.*?)(?=\{|\s+['"]|$)/);
  if (match) return match[1];
  if (!/^https?:\/\//i.test(value)) return null;
  return value.split(/\s/)[0].replace(/\{.*$/, '');
}

function safeName(value, fallback) {
  let decoded = value;
  try { decoded = decodeURIComponent(value); } catch {}
  const cleaned = decoded
    .replace(/[<>:"/\\|?*\u0000-\u001f]/g, '-')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^[-.]+|[-.]+$/g, '')
    .slice(-100);
  return cleaned || fallback;
}

function normalizedAssetUrl(destination) {
  const value = destination.trim();
  const match = value.match(/^(https?:\/\/.*?)(?=\s+['\x22][^'\x22]*['\x22]\s*$|$)/);
  if (!match) return null;
  return match[1]
    .replace(/\{[^{}]*\}/g, '')
    .replace(/%7B.*?%7D/gi, '');
}

function extensionFor(contentType) {
  const type = contentType.split(';')[0].trim().toLowerCase();
  return new Map([
    ['image/png', '.png'],
    ['image/jpeg', '.jpg'],
    ['image/gif', '.gif'],
    ['image/webp', '.webp'],
    ['image/svg+xml', '.svg'],
    ['image/bmp', '.bmp'],
    ['video/mp4', '.mp4'],
    ['application/pdf', '.pdf'],
    ['application/zip', '.zip'],
    ['application/x-zip-compressed', '.zip'],
    ['application/vnd.adobe.photoshop', '.psd'],
  ]).get(type) ?? '';
}

function preferredName(item, contentType) {
  const attachmentName = [...item.names].find(Boolean);
  let base = attachmentName;
  if (!base) {
    try { base = path.posix.basename(new URL(item.url).pathname); } catch {}
  }
  base = safeName(base ?? '', item.kinds.has('attachment') ? 'attachment' : 'asset');
  if (!path.extname(base)) base += extensionFor(contentType) || '.bin';
  return `${hash(item.url).slice(0, 16)}-${base}`;
}

function addReference(registry, url, pageId, kind, name = '') {
  if (!url || !/^https?:\/\//i.test(url)) return;
  if (url.includes('mod-file.dn.nexoncdn.co.kr')
      && !/\.(?:png|jpe?g|gif|webp|svg|bmp|mp4|webm|pdf|zip|psd)(?:\?.*)?$/i.test(url)) return;
  let item = registry.get(url);
  if (!item) {
    item = { url, pageIds: new Set(), kinds: new Set(), names: new Set(), occurrences: 0 };
    registry.set(url, item);
  }
  item.pageIds.add(pageId);
  item.kinds.add(kind);
  if (name) item.names.add(name);
  item.occurrences += 1;
}

function collectFromText(registry, text, pageId, origin) {
  for (const match of text.matchAll(/!\[(.*?)\]\(([^)\r\n]+)\)/g)) {
    addReference(registry, normalizedAssetUrl(match[2]), pageId, 'image', match[1]);
  }
  for (const match of text.matchAll(/\$\$attachFile\s*\r?\n(\{[^\r\n]+\})\s*\r?\n\$\$/g)) {
    try {
      const value = JSON.parse(match[1]);
      addReference(registry, value.url, pageId, 'attachment', value.name ?? '');
    } catch {}
  }
  for (const match of text.matchAll(/https:\/\/mod-file\.dn\.nexoncdn\.co\.kr\/[^\s)"']+/g)) {
    addReference(registry, normalizedAssetUrl(match[0]), pageId, origin);
  }
  for (const match of text.matchAll(/https:\/\/img\.shields\.io\/[^\s)"']+/g)) {
    addReference(registry, extractUrl(match[0]), pageId, 'badge');
  }
}

async function existingManifest() {
  try {
    const text = await readFile(MANIFEST_PATH, 'utf8');
    return new Map(text.trim().split(/\r?\n/).filter(Boolean).map((line) => {
      const entry = JSON.parse(line);
      return [entry.url, entry];
    }));
  } catch {
    return new Map();
  }
}

async function fileExists(file) {
  try {
    await access(file);
    return true;
  } catch {
    return false;
  }
}

async function fetchAsset(item, previous) {
  if (previous?.status === 'downloaded' && previous.localFile
      && await fileExists(path.join(OUT_ROOT, ...previous.localFile.split('/')))) {
    return {
      ...previous,
      pageIds: [...item.pageIds].sort((a, b) => a - b),
      kinds: [...item.kinds].sort(),
      names: [...item.names].sort(),
      occurrences: item.occurrences,
    };
  }
  let lastError;
  for (let attempt = 1; attempt <= 5; attempt += 1) {
    try {
      const response = await fetch(item.url, {
        headers: {
          accept: '*/*',
          'accept-language': 'ko-KR,ko;q=0.9',
          'user-agent': 'MSWOfficialDocsLocalMirror/2.0',
        },
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const bytes = Buffer.from(await response.arrayBuffer());
      const contentType = response.headers.get('content-type') ?? 'application/octet-stream';
      const folder = item.kinds.has('attachment') ? 'attachments' : 'media';
      const filename = preferredName(item, contentType);
      const localFile = path.posix.join('assets', folder, filename);
      const absolute = path.join(OUT_ROOT, ...localFile.split('/'));
      await mkdir(path.dirname(absolute), { recursive: true });
      await writeFile(absolute, bytes);
      return {
        url: item.url,
        localFile,
        status: 'downloaded',
        bytes: bytes.length,
        sha256: hash(bytes),
        contentType,
        pageIds: [...item.pageIds].sort((a, b) => a - b),
        kinds: [...item.kinds].sort(),
        names: [...item.names].sort(),
        occurrences: item.occurrences,
        fetchedAt: new Date().toISOString(),
      };
    } catch (error) {
      lastError = error;
      if (attempt < 5) await sleep(350 * (2 ** (attempt - 1)));
    }
  }
  return {
    url: item.url,
    status: 'failed',
    error: String(lastError?.message ?? lastError),
    pageIds: [...item.pageIds].sort((a, b) => a - b),
    kinds: [...item.kinds].sort(),
    names: [...item.names].sort(),
    occurrences: item.occurrences,
  };
}

async function mapLimit(items, limit, mapper) {
  const output = new Array(items.length);
  let cursor = 0;
  async function worker() {
    while (true) {
      const index = cursor;
      cursor += 1;
      if (index >= items.length) return;
      output[index] = await mapper(items[index], index);
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return output;
}

async function main() {
  await mkdir(ASSETS_ROOT, { recursive: true });
  const registry = new Map();
  const pageFiles = (await readdir(RAW_PAGES_DIR)).filter((name) => /^p\d+\.json$/.test(name));
  for (const file of pageFiles) {
    const page = JSON.parse(await readFile(path.join(RAW_PAGES_DIR, file), 'utf8'));
    collectFromText(registry, page.content?.info ?? '', page.id, 'info');
    collectFromText(registry, page.content?.content ?? '', page.id, 'body');
  }
  const previous = await existingManifest();
  const items = [...registry.values()].sort((a, b) => a.url.localeCompare(b.url));
  if (scanOnly) {
    console.log(JSON.stringify({
      uniqueAssets: items.length,
      imageAssets: items.filter((item) => item.kinds.has('image')).length,
      attachments: items.filter((item) => item.kinds.has('attachment')).length,
      badgeAssets: items.filter((item) => item.kinds.has('badge')).length,
      cdnAssets: items.filter((item) => item.url.includes('mod-file.dn.nexoncdn.co.kr')).length,
    }, null, 2));
    return;
  }
  const entries = await mapLimit(items, CONCURRENCY, async (item, index) => {
    const entry = await fetchAsset(item, previous.get(item.url));
    if ((index + 1) % 100 === 0 || index + 1 === items.length) {
      console.log(`Assets ${index + 1}/${items.length}`);
    }
    return entry;
  });
  entries.sort((a, b) => a.url.localeCompare(b.url));
  await writeFile(MANIFEST_PATH, `${entries.map((entry) => JSON.stringify(entry)).join('\n')}\n`, 'utf8');
  const failures = entries.filter((entry) => entry.status !== 'downloaded');
  const result = {
    uniqueAssets: entries.length,
    downloaded: entries.length - failures.length,
    failures: failures.length,
    bytes: entries.reduce((sum, entry) => sum + (entry.bytes ?? 0), 0),
    imageAssets: entries.filter((entry) => entry.kinds?.includes('image')).length,
    attachments: entries.filter((entry) => entry.kinds?.includes('attachment')).length,
    badgeAssets: entries.filter((entry) => entry.kinds?.includes('badge')).length,
    failedUrls: failures.map((entry) => ({ url: entry.url, error: entry.error })),
  };
  await writeFile(path.join(ASSETS_ROOT, 'coverage.json'), `${JSON.stringify(result, null, 2)}\n`, 'utf8');
  console.log(JSON.stringify(result, null, 2));
  if (failures.length) process.exitCode = 1;
}

await main();
