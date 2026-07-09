import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

const API_BASE = 'https://mverse-developers-api.nexon.com/v1';
const SITE_BASE = 'https://maplestoryworlds-creators.nexon.com';
const ROOT_ID = 2;
const LOCALE = 'KO';
const OUT_DIR = path.resolve('work', 'msw_api_reference_raw');
const PAGES_DIR = path.join(OUT_DIR, 'pages');
const verifyOnly = process.argv.includes('--verify');

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const hash = (text) => createHash('sha256').update(text, 'utf8').digest('hex');

async function api(endpoint, attempts = 5) {
  let lastError;
  for (let attempt = 1; attempt <= attempts; attempt += 1) {
    try {
      const response = await fetch(API_BASE + endpoint, {
        headers: {
          accept: 'application/json',
          'accept-language': 'ko-KR,ko;q=0.9',
          'x-mverse-language': LOCALE,
          'x-mverse-countrycode': 'KR',
          'user-agent': 'MSWApiReferenceIndexer/1.0',
        },
      });
      if (!response.ok) throw new Error('HTTP ' + response.status);
      const payload = JSON.parse(new TextDecoder('utf-8').decode(await response.arrayBuffer()));
      if (payload.code !== 0) throw new Error('API code ' + payload.code + ': ' + payload.message);
      return payload.data;
    } catch (error) {
      lastError = error;
      if (attempt < attempts) await sleep(250 * (2 ** (attempt - 1)));
    }
  }
  throw lastError;
}

function sourceUrl(urlPath) {
  return SITE_BASE + '/ko/apiReference/' + urlPath.map((part) => encodeURIComponent(part)).join('/');
}

async function walk(parentId, parentTitles = [], parentSlugs = [], depth = 1, seen = new Set()) {
  const children = await api('/bbs/child/' + parentId + '/' + LOCALE);
  if (!Array.isArray(children)) throw new Error('Child payload is not an array: ' + parentId);
  const tree = [];
  for (const child of [...children].sort((a, b) => a.order - b.order)) {
    if (seen.has(child.id)) throw new Error('Duplicate node id: ' + child.id);
    seen.add(child.id);
    const title = child.categoryContent?.title ?? ('post-' + child.id);
    const slug = child.urlPath ?? title;
    const navPath = [...parentTitles, title];
    const urlPath = [...parentSlugs, slug];
    const node = {
      id: child.id,
      parentId: child.parentId,
      order: child.order,
      title,
      slug,
      categoryContent: child.categoryContent,
      isExistChild: Boolean(child.isExistChild),
      isInitialOpen: Boolean(child.isInitialOpen),
      depth,
      navPath,
      urlPath,
      sourceUrl: sourceUrl(urlPath),
      children: [],
    };
    if (node.isExistChild) node.children = await walk(node.id, navPath, urlPath, depth + 1, seen);
    tree.push(node);
  }
  return tree;
}

function flatten(tree) {
  return tree.flatMap((node) => [{ ...node, children: undefined }, ...flatten(node.children)]);
}

async function mapLimit(items, limit, mapper) {
  const results = new Array(items.length);
  let cursor = 0;
  async function worker() {
    while (true) {
      const index = cursor;
      cursor += 1;
      if (index >= items.length) return;
      results[index] = await mapper(items[index], index);
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return results;
}

async function verify() {
  const entries = (await readFile(path.join(OUT_DIR, 'manifest.jsonl'), 'utf8'))
    .trim().split(/\r?\n/).filter(Boolean).map(JSON.parse);
  const ids = new Set();
  let bodyChars = 0;
  let infoChars = 0;
  for (const entry of entries) {
    if (ids.has(entry.id)) throw new Error('Duplicate manifest id: ' + entry.id);
    ids.add(entry.id);
    const page = JSON.parse(await readFile(path.join(PAGES_DIR, 'p' + entry.id + '.json'), 'utf8'));
    const body = page.content?.content ?? '';
    const info = page.content?.info ?? '';
    if (page.node.id !== entry.id) throw new Error('Page id mismatch: ' + entry.id);
    if (hash(body) !== entry.contentHash) throw new Error('Content hash mismatch: ' + entry.id);
    if (hash(info) !== entry.infoHash) throw new Error('Info hash mismatch: ' + entry.id);
    bodyChars += body.length;
    infoChars += info.length;
  }
  console.log(JSON.stringify({ ok: true, entries: entries.length, uniqueIds: ids.size, bodyChars, infoChars }, null, 2));
}

async function crawl() {
  await mkdir(PAGES_DIR, { recursive: true });
  const capturedAt = new Date().toISOString();
  const tree = await walk(ROOT_ID);
  const nodes = flatten(tree);
  console.log('Discovered ' + nodes.length + ' API Reference nodes');
  const pages = await mapLimit(nodes, 12, async (node, index) => {
    const data = await api('/bbs/' + node.id + '/' + LOCALE);
    if (!data?.content || data.id !== node.id) throw new Error('Invalid content payload: ' + node.id);
    const body = data.content.content ?? '';
    const info = data.content.info ?? '';
    const page = { capturedAt, node, ...data };
    await writeFile(path.join(PAGES_DIR, 'p' + node.id + '.json'), JSON.stringify(page, null, 2) + '\n', 'utf8');
    if ((index + 1) % 50 === 0 || index + 1 === nodes.length) {
      console.log('Fetched ' + (index + 1) + '/' + nodes.length);
    }
    return {
      id: node.id,
      parentId: node.parentId,
      title: node.title,
      slug: node.slug,
      navPath: node.navPath,
      urlPath: node.urlPath,
      depth: node.depth,
      order: node.order,
      isFolder: node.isExistChild,
      sourceUrl: node.sourceUrl,
      contentId: data.content.id,
      createdAtEpochMs: data.content.created?.at ?? null,
      modifiedAtEpochMs: data.content.modified?.at ?? null,
      effectiveUpdatedAtEpochMs: data.content.modified?.at ?? data.content.created?.at ?? null,
      contentChars: body.length,
      infoChars: info.length,
      contentHash: hash(body),
      infoHash: hash(info),
      status: 'fetched',
      capturedAt,
    };
  });
  const categoryStats = tree.map((category) => ({
    title: category.title,
    id: category.id,
    nodes: flatten([category]).length,
    directChildren: category.children.length,
  }));
  const stats = {
    scope: '/ko/apiReference',
    rootId: ROOT_ID,
    locale: LOCALE,
    capturedAt,
    nodes: nodes.length,
    folders: nodes.filter((node) => node.isExistChild).length,
    leaves: nodes.filter((node) => !node.isExistChild).length,
    bodyChars: pages.reduce((sum, page) => sum + page.contentChars, 0),
    infoChars: pages.reduce((sum, page) => sum + page.infoChars, 0),
    maxDepth: Math.max(...nodes.map((node) => node.depth)),
    categoryStats,
  };
  await Promise.all([
    writeFile(path.join(OUT_DIR, 'tree.json'), JSON.stringify(tree, null, 2) + '\n', 'utf8'),
    writeFile(path.join(OUT_DIR, 'nodes.json'), JSON.stringify(nodes, null, 2) + '\n', 'utf8'),
    writeFile(path.join(OUT_DIR, 'manifest.jsonl'), pages.map(JSON.stringify).join('\n') + '\n', 'utf8'),
    writeFile(path.join(OUT_DIR, 'stats.json'), JSON.stringify(stats, null, 2) + '\n', 'utf8'),
  ]);
  console.log(JSON.stringify(stats, null, 2));
  await verify();
}

if (verifyOnly) await verify();
else await crawl();
