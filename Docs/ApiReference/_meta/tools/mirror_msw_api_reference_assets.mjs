import { createHash } from 'node:crypto';
import { access, mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const RAW_PAGES = path.resolve('work', 'msw_api_reference_raw', 'pages');
const ROOT = path.resolve('outputs', 'ApiReference');
const ASSETS = path.join(ROOT, 'assets');
const MANIFEST = path.join(ASSETS, 'manifest.jsonl');
const hash = (value) => createHash('sha256').update(value).digest('hex');
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function normalizedUrl(value) {
  const decoded = value.replace(/&amp;/gi, '&').trim();
  const match = decoded.match(/^(https?:\/\/.*?)(?=\{|\s+['"]|$)/);
  return match?.[1]?.replace(/\{[^{}]*\}/g, '').replace(/%7B.*?%7D/gi, '') ?? null;
}

function add(registry, url, pageId, kind) {
  if (!url) return;
  let item = registry.get(url);
  if (!item) {
    item = { url, pageIds: new Set(), kinds: new Set(), occurrences: 0 };
    registry.set(url, item);
  }
  item.pageIds.add(pageId);
  item.kinds.add(kind);
  item.occurrences += 1;
}

function safeName(value, fallback) {
  let text = value;
  try { text = decodeURIComponent(value); } catch {}
  text = text.replace(/[<>:"/\\|?*\u0000-\u001f]/g, '-')
    .replace(/\s+/g, '-').replace(/-+/g, '-').replace(/^[-.]+|[-.]+$/g, '');
  return (text || fallback).slice(0, 100);
}

function extension(contentType) {
  const type = contentType.split(';')[0].trim().toLowerCase();
  return new Map([
    ['image/svg+xml', '.svg'],
    ['image/png', '.png'],
    ['image/jpeg', '.jpg'],
    ['image/gif', '.gif'],
    ['image/webp', '.webp'],
  ]).get(type) ?? '.bin';
}

function filenameFor(url, contentType) {
  const parsed = new URL(url);
  const message = parsed.hostname === 'img.shields.io' ? parsed.searchParams.get('message') : '';
  let base = message || path.posix.basename(parsed.pathname);
  base = safeName(base, 'asset');
  if (!path.extname(base)) base += extension(contentType);
  return hash(url).slice(0, 16) + '-' + base;
}

async function exists(file) {
  try { await access(file); return true; } catch { return false; }
}

async function priorManifest() {
  try {
    return new Map((await readFile(MANIFEST, 'utf8')).trim().split(/\r?\n/).filter(Boolean)
      .map((line) => {
        const item = JSON.parse(line);
        return [item.url, item];
      }));
  } catch {
    return new Map();
  }
}

async function fetchAsset(item, previous) {
  if (previous?.status === 'downloaded' && previous.localFile
      && await exists(path.join(ROOT, ...previous.localFile.split('/')))) {
    return {
      ...previous,
      pageIds: [...item.pageIds].sort((a, b) => a - b),
      kinds: [...item.kinds].sort(),
      occurrences: item.occurrences,
    };
  }
  let lastError;
  for (let attempt = 1; attempt <= 5; attempt += 1) {
    try {
      const response = await fetch(item.url, {
        headers: { accept: '*/*', 'user-agent': 'MSWApiReferenceLocalMirror/1.0' },
      });
      if (!response.ok) throw new Error('HTTP ' + response.status);
      const bytes = Buffer.from(await response.arrayBuffer());
      const contentType = response.headers.get('content-type') ?? 'application/octet-stream';
      const localFile = path.posix.join('assets', 'media', filenameFor(item.url, contentType));
      const absolute = path.join(ROOT, ...localFile.split('/'));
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
        occurrences: item.occurrences,
        fetchedAt: new Date().toISOString(),
      };
    } catch (error) {
      lastError = error;
      if (attempt < 5) await sleep(300 * (2 ** (attempt - 1)));
    }
  }
  return {
    url: item.url,
    status: 'failed',
    error: String(lastError?.message ?? lastError),
    pageIds: [...item.pageIds],
    kinds: [...item.kinds],
    occurrences: item.occurrences,
  };
}

async function mapLimit(items, limit, mapper) {
  const output = new Array(items.length);
  let cursor = 0;
  async function worker() {
    while (true) {
      const index = cursor++;
      if (index >= items.length) return;
      output[index] = await mapper(items[index], index);
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return output;
}

async function main() {
  await mkdir(ASSETS, { recursive: true });
  const registry = new Map();
  const files = (await readdir(RAW_PAGES)).filter((name) => /^p\d+\.json$/.test(name));
  for (const file of files) {
    const page = JSON.parse(await readFile(path.join(RAW_PAGES, file), 'utf8'));
    const text = (page.content?.info ?? '') + '\n' + (page.content?.content ?? '');
    for (const match of text.matchAll(/!\[(.*?)\]\(([^)\r\n]+)\)/g)) {
      add(registry, normalizedUrl(match[2]), page.id, 'markdown-image');
    }
    for (const match of text.matchAll(/<img\b[^>]*\bsrc\s*=\s*["']([^"']+)["'][^>]*>/gi)) {
      add(registry, normalizedUrl(match[1]), page.id, 'html-image');
    }
  }
  const previous = await priorManifest();
  const items = [...registry.values()].sort((a, b) => a.url.localeCompare(b.url));
  const entries = await mapLimit(items, 8, (item) => fetchAsset(item, previous.get(item.url)));
  entries.sort((a, b) => a.url.localeCompare(b.url));
  await writeFile(MANIFEST, entries.map(JSON.stringify).join('\n') + '\n', 'utf8');
  const failures = entries.filter((entry) => entry.status !== 'downloaded');
  const result = {
    uniqueAssets: entries.length,
    downloaded: entries.length - failures.length,
    failures: failures.length,
    bytes: entries.reduce((sum, entry) => sum + (entry.bytes ?? 0), 0),
    occurrences: entries.reduce((sum, entry) => sum + entry.occurrences, 0),
    failedUrls: failures.map((entry) => ({ url: entry.url, error: entry.error })),
  };
  await writeFile(path.join(ASSETS, 'coverage.json'), JSON.stringify(result, null, 2) + '\n', 'utf8');
  console.log(JSON.stringify(result, null, 2));
  if (failures.length) process.exitCode = 1;
}

await main();
