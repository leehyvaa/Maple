import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { access, readFile, readdir, stat } from 'node:fs/promises';
import path from 'node:path';

const DEFAULT_ROOT = path.resolve('outputs', 'MapleStoryWorldsOfficialDocs');
const DEFAULT_RAW = path.resolve('work', 'msw_docs_raw');
const EXPECTED_PAGE_COUNT = 329;

function parseArgs(argv) {
  const options = {
    root: DEFAULT_ROOT,
    raw: DEFAULT_RAW,
    expectedPages: EXPECTED_PAGE_COUNT,
    failureLimit: 500,
  };
  let positionalRoot = false;
  for (const arg of argv) {
    if (arg.startsWith('--root=')) options.root = path.resolve(arg.slice('--root='.length));
    else if (arg.startsWith('--raw=')) options.raw = path.resolve(arg.slice('--raw='.length));
    else if (arg.startsWith('--expected-pages=')) options.expectedPages = Number(arg.slice('--expected-pages='.length));
    else if (arg.startsWith('--failure-limit=')) options.failureLimit = Number(arg.slice('--failure-limit='.length));
    else if (!arg.startsWith('-') && !positionalRoot) {
      options.root = path.resolve(arg);
      positionalRoot = true;
    }
  }
  if (!Number.isInteger(options.expectedPages) || options.expectedPages < 1) {
    throw new Error(`Invalid --expected-pages value: ${options.expectedPages}`);
  }
  if (!Number.isInteger(options.failureLimit) || options.failureLimit < 1) {
    throw new Error(`Invalid --failure-limit value: ${options.failureLimit}`);
  }
  return options;
}

const sha256 = (value) => createHash('sha256').update(value).digest('hex');

async function sha256File(file) {
  const digest = createHash('sha256');
  for await (const chunk of createReadStream(file)) digest.update(chunk);
  return digest.digest('hex');
}

function canonical(value) {
  return String(value ?? '')
    .normalize('NFC')
    .replace(/\r\n?/g, '\n')
    .split('\n')
    .map((line) => line.replace(/[ \t]+$/g, ''))
    .join('\n')
    .replace(/^\n+|\n+$/g, '');
}

function normalizeHash(value) {
  if (typeof value !== 'string') return null;
  const normalized = value.trim().replace(/^sha256:/i, '').toLowerCase();
  return /^[a-f0-9]{64}$/.test(normalized) ? normalized : null;
}

function toPosix(value) {
  return value.split(path.sep).join('/');
}

function fromPosix(root, value) {
  return path.resolve(root, ...String(value).split('/'));
}

function isInside(root, candidate) {
  const relative = path.relative(root, candidate);
  return relative === '' || (!relative.startsWith(`..${path.sep}`) && relative !== '..' && !path.isAbsolute(relative));
}

async function exists(file) {
  try {
    await access(file);
    return true;
  } catch {
    return false;
  }
}

async function allFiles(directory) {
  const output = [];
  if (!await exists(directory)) return output;
  const entries = await readdir(directory, { withFileTypes: true });
  for (const entry of entries) {
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) output.push(...await allFiles(full));
    else output.push(full);
  }
  return output;
}

async function readJsonLines(file) {
  const text = await readFile(file, 'utf8');
  return text.split(/\r?\n/).filter((line) => line.trim()).map((line, index) => {
    try {
      return JSON.parse(line);
    } catch (error) {
      throw new Error(`Invalid JSONL at ${file}:${index + 1}: ${error.message}`);
    }
  });
}

function addFailure(state, category, detail) {
  state.failureCount += 1;
  state.failureCounts[category] = (state.failureCounts[category] ?? 0) + 1;
  if (state.failures.length < state.failureLimit) state.failures.push({ category, detail });
}

function multiset(values, key = (value) => canonical(value)) {
  const result = new Map();
  for (const value of values) {
    const item = key(value);
    result.set(item, (result.get(item) ?? 0) + 1);
  }
  return result;
}

function compareMultisets(sourceValues, targetValues, key = (value) => canonical(value)) {
  const source = multiset(sourceValues, key);
  const target = multiset(targetValues, key);
  const missing = [];
  const extra = [];
  for (const [item, count] of source) {
    const difference = count - (target.get(item) ?? 0);
    if (difference > 0) missing.push({ value: item.slice(0, 300), count: difference });
  }
  for (const [item, count] of target) {
    const difference = count - (source.get(item) ?? 0);
    if (difference > 0) extra.push({ value: item.slice(0, 300), count: difference });
  }
  return { missing, extra };
}

function findOfficialContent(markdown) {
  const comments = [...markdown.matchAll(/<!--([\s\S]*?)-->/g)]
    .map((match) => ({ index: match.index, end: match.index + match[0].length, raw: match[0], body: match[1].trim() }))
    .filter((item) => /official[ _:-]*content/i.test(item.body));
  const starts = comments.filter((item) => /(?:^|[ _:<-])(start|begin)(?:$|[ _>:~-])/i.test(item.body)
    || />>>/.test(item.body));
  const ends = comments.filter((item) => /(?:^|[ _:<-])(end|stop)(?:$|[ _>:~-])/i.test(item.body)
    || /<<</.test(item.body));
  if (starts.length !== 1 || ends.length !== 1 || starts[0].end > ends[0].index) {
    return { ok: false, starts, ends, content: '' };
  }
  return {
    ok: true,
    starts,
    ends,
    startMarker: starts[0].raw,
    endMarker: ends[0].raw,
    content: markdown.slice(starts[0].end, ends[0].index).replace(/^\s*\r?\n|\r?\n\s*$/g, ''),
  };
}

function unwrapRenderedOfficial(content) {
  const boundaries = [...content.matchAll(/<!--\s*OFFICIAL_INFO_END\s*-->/gi)];
  if (boundaries.length !== 1 || boundaries[0][0] !== '<!-- OFFICIAL_INFO_END -->') {
    return {
      ok: false,
      boundaryCount: boundaries.length,
      exactBoundary: boundaries.length === 1 ? boundaries[0][0] : null,
      info: '',
      body: '',
      combined: '',
    };
  }
  const boundary = boundaries[0];
  const stripWrapperHeading = (value) => value
    .replace(/^\s*#{1,6}[ \t]+[^\r\n]+\r?\n/, '')
    .replace(/^\s+|\s+$/g, '');
  const info = stripWrapperHeading(content.slice(0, boundary.index));
  const body = stripWrapperHeading(content.slice(boundary.index + boundary[0].length));
  return {
    ok: true,
    boundaryCount: 1,
    info,
    body,
    combined: info ? `${info}\n${body}` : body,
  };
}

function normalizeBlockquoteFences(markdown) {
  const lines = markdown.split(/\r?\n/);
  const output = [];
  let active = null;
  for (const line of lines) {
    if (!active) {
      const opening = line.match(/^(\s*)>\s*((`{3,}|~{3,})[^\r\n]*)$/);
      if (!opening) {
        output.push(line);
        continue;
      }
      output.push(`${opening[1]}${opening[2]}`);
      active = { character: opening[3][0], length: opening[3].length };
      continue;
    }
    const normalized = line.replace(/^(\s*)>\s?/, '$1');
    output.push(normalized);
    const closing = normalized.trim();
    if (closing.length >= active.length
        && [...closing].every((character) => character === active.character)) active = null;
  }
  return output.join('\n');
}

function repairOfficialFences(markdown, postId = null) {
  let repaired = normalizeBlockquoteFences(markdown)
    .replace(/```[ \t]*([^\r\n`][^\r\n]*?)[ \t]*```/g, (_match, code) => `\`\`\`lua\n${code.trim()}\n\`\`\``);
  if (postId === 1140) {
    repaired = repaired.replace(
      /(self\.ShowingUI\.Enable\s*=\s*false\s*\r?\n\s*}\s*\r?\n)(\s*6\.)/,
      '$1    ```\n\n$2',
    );
  }
  return repaired;
}

function extractFencedCode(markdown, postId = null) {
  const repaired = repairOfficialFences(markdown, postId);
  const blocks = [];
  const expression = /(`{3,}|~{3,})([^\r\n`]*)\r?\n([\s\S]*?)(?:\r?\n)?\1/g;
  for (const match of repaired.matchAll(expression)) {
    blocks.push({ info: canonical(match[2].trim()), body: canonical(match[3]) });
  }
  return blocks;
}

function stripFencedCode(markdown, postId = null) {
  return repairOfficialFences(markdown, postId)
    .replace(/(`{3,}|~{3,})[^\r\n`]*\r?\n[\s\S]*?(?:\r?\n)?\1/g, ' ');
}

function extractHeadings(markdown, postId = null) {
  return stripFencedCode(markdown, postId).split(/\r?\n/).flatMap((line) => {
    const match = line.match(/^\s{0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$/);
    return match ? [{ level: match[1].length, text: canonical(match[2]) }] : [];
  });
}

function extractInlineCode(markdown, postId = null) {
  const withoutFences = stripFencedCode(markdown, postId);
  const values = [];
  const expression = /(?<!`)`([^`\r\n]+)`(?!`)/g;
  for (const match of withoutFences.matchAll(expression)) values.push(canonical(match[1]));
  return values;
}

function visibleProseUnits(markdown, postId = null) {
  let value = stripFencedCode(markdown, postId);
  value = value.replace(/\$\$(?:attachFile|youtube|childList)[^\r\n]*\r?\n[\s\S]*?\r?\n\$\$/g, '\n');
  value = value.replace(/<!--[\s\S]*?-->/g, '\n');
  for (let pass = 0; pass < 3; pass += 1) {
    const links = extractMarkdownLinks(value);
    if (!links.length) break;
    let cursor = 0;
    let replaced = '';
    for (const link of links) {
      replaced += value.slice(cursor, link.start);
      replaced += link.image ? ' ' : link.label;
      cursor = link.end;
    }
    value = replaced + value.slice(cursor);
  }
  value = value.replace(/<img\b[^>]*>/gi, ' ');
  value = value.replace(/<br\s*\/?\s*>/gi, ' ');
  value = value.replace(/<[^>]+>/g, ' ');
  value = value
    .replace(/&nbsp;|&ensp;|&emsp;/gi, ' ')
    .replace(/&quot;/gi, String.fromCharCode(34))
    .replace(/&#39;|&apos;/gi, String.fromCharCode(39))
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&amp;/gi, '&');
  const units = [];
  for (const line of value.split(/\r?\n/)) {
    const normalized = line
      .replace(/^\s{0,3}(?:#{1,6}[ \t]+|[-*+]\s+|\d+[.)]\s+|>\s?)/, '')
      .replace(/^\s*\|?|\|?\s*$/g, '')
      .replace(/[`*_~]/g, '')
      .replace(/\s+/g, ' ')
      .trim();
    if (normalized.length >= 12 && !/^\$\$/.test(normalized)) units.push(normalized);
  }
  return units;
}

function extractYoutube(markdown) {
  const values = [];
  const withoutBlocks = markdown.replace(/\$\$youtube[^\r\n]*\r?\n([\s\S]*?)\r?\n\$\$/g, (_whole, body) => {
    let id = canonical(body).trim().replace(/^\/+/, '');
    const url = id.match(/(?:youtube\.com\/(?:watch\?v=|embed\/)|youtu\.be\/)([A-Za-z0-9_-]{6,})/);
    if (url) id = url[1];
    values.push(`youtube-id:${id}`);
    return ' ';
  });
  for (const match of withoutBlocks.matchAll(/(?:https?:\/\/)?(?:www\.)?(?:youtube\.com\/(?:watch\?v=|embed\/)|youtu\.be\/)([A-Za-z0-9_-]{6,})/g)) {
    values.push(`youtube-id:${match[1]}`);
  }
  return values;
}

function cleanDestination(value) {
  let destination = value.trim();
  if (destination.startsWith('<')) {
    const close = destination.indexOf('>');
    if (close >= 0) return destination.slice(1, close);
  }
  const titled = destination.match(/^(\S+?)(?:\s+["'][\s\S]*["'])?$/);
  destination = titled ? titled[1] : destination;
  return destination.replace(/\{[^{}]*\}$/g, '').replace(/%7B.*?%7D$/gi, '');
}

function extractMarkdownLinks(markdown) {
  const links = [];
  for (let index = 0; index < markdown.length; index += 1) {
    let image = false;
    let open = index;
    if (markdown[index] === '!' && markdown[index + 1] === '[') {
      image = true;
      open = index + 1;
    }
    if (markdown[open] !== '[') continue;
    let labelEnd = open + 1;
    let bracketDepth = 1;
    for (; labelEnd < markdown.length && bracketDepth > 0; labelEnd += 1) {
      if (markdown[labelEnd] === '\\') labelEnd += 1;
      else if (markdown[labelEnd] === '[') bracketDepth += 1;
      else if (markdown[labelEnd] === ']') bracketDepth -= 1;
    }
    if (bracketDepth || markdown[labelEnd] !== '(') continue;
    let cursor = labelEnd + 1;
    let parenDepth = 1;
    let angle = false;
    let quote = '';
    for (; cursor < markdown.length && parenDepth > 0; cursor += 1) {
      const character = markdown[cursor];
      if (character === '\\') cursor += 1;
      else if (!quote && character === '<') angle = true;
      else if (!quote && character === '>') angle = false;
      else if (!angle && (character === '"' || character === "'")) quote = quote === character ? '' : (quote || character);
      else if (!angle && !quote && character === '(') parenDepth += 1;
      else if (!angle && !quote && character === ')') parenDepth -= 1;
    }
    if (parenDepth) continue;
    const label = markdown.slice(open + 1, labelEnd - 1);
    const rawDestination = markdown.slice(labelEnd + 1, cursor - 1);
    links.push({
      image,
      label,
      destination: cleanDestination(rawDestination),
      start: image ? index : open,
      end: cursor,
    });
    index = cursor - 1;
  }
  return links;
}

function normalizeAssetUrl(value) {
  if (!value || !/^https?:\/\//i.test(value)) return null;
  return value.trim().replace(/\{[^{}]*\}/g, '').replace(/%7B.*?%7D/gi, '');
}

function extractAttachments(markdown) {
  const values = [];
  for (const match of markdown.matchAll(/\$\$attachFile\s*\r?\n([\s\S]*?)\r?\n\$\$/g)) {
    const raw = match[1].trim();
    try {
      const parsed = JSON.parse(raw);
      values.push({ name: String(parsed.name ?? ''), url: normalizeAssetUrl(parsed.url) ?? String(parsed.url ?? ''), raw });
    } catch {
      values.push({ name: '', url: '', raw });
    }
  }
  return values;
}

function extractImageUrls(markdown) {
  const urls = [];
  for (const link of extractMarkdownLinks(markdown)) {
    if (link.image) {
      const url = normalizeAssetUrl(link.destination);
      if (url) urls.push(url);
    }
  }
  for (const match of markdown.matchAll(/<img\b[^>]*\bsrc=["']([^"']+)["'][^>]*>/gi)) {
    const url = normalizeAssetUrl(match[1]);
    if (url) urls.push(url);
  }
  return urls;
}

function extractSourceAssetOccurrences(markdown) {
  const images = extractImageUrls(markdown);
  const attachments = extractAttachments(markdown);
  return { images, attachments };
}

function resolveLocalReference(root, pageFile, destination) {
  let decoded = destination.split('#')[0].split('?')[0];
  try { decoded = decodeURIComponent(decoded); } catch {}
  const absolute = path.resolve(path.dirname(pageFile), decoded.replace(/\//g, path.sep));
  if (!isInside(root, absolute)) return null;
  return toPosix(path.relative(root, absolute));
}

function countTargetAssetReferences(markdown, root, pageFile) {
  const images = new Map();
  const attachments = new Map();
  const add = (registry, destination) => {
    if (!destination || /^https?:\/\//i.test(destination)) return;
    const local = resolveLocalReference(root, pageFile, destination);
    if (local) registry.set(local, (registry.get(local) ?? 0) + 1);
  };
  for (const link of extractMarkdownLinks(markdown)) add(link.image ? images : attachments, link.destination);
  for (const match of markdown.matchAll(/<img\b[^>]*\bsrc=["']([^"']+)["'][^>]*>/gi)) add(images, match[1]);
  return { images, attachments };
}

function candidateHashes(entry) {
  const candidates = [];
  for (const key of ['contentHash', 'sourceContentHash', 'sourceHash', 'sourceSha256', 'sourceBodySha256', 'officialContentSha256', 'bodySha256', 'sha256']) {
    const value = normalizeHash(entry?.[key]);
    if (value) candidates.push({ key, value });
  }
  return candidates;
}

async function findSourceFile(root, rawRoot, id, manifestEntry, sourceManifestEntry) {
  const explicit = [
    manifestEntry?.sourceFile,
    manifestEntry?.rawFile,
    manifestEntry?.officialSourceFile,
    sourceManifestEntry?.sourceFile,
    sourceManifestEntry?.file,
    sourceManifestEntry?.path,
  ].filter(Boolean).map((item) => fromPosix(root, item));
  const candidates = [
    path.join(rawRoot, 'pages', `p${id}.json`),
    ...explicit,
    path.join(root, '_source', 'pages', `p${id}.json`),
    path.join(root, '_source', `p${id}.json`),
    path.join(root, '_source', 'pages', `p${id}.md`),
    path.join(root, '_source', `p${id}.md`),
  ];
  for (const candidate of candidates) if (await exists(candidate)) return candidate;
  return null;
}

async function loadSource(file) {
  const raw = await readFile(file, 'utf8');
  if (file.toLowerCase().endsWith('.json')) {
    const parsed = JSON.parse(raw);
    if (typeof parsed?.content?.content === 'string') {
      return { body: parsed.content.content, info: parsed.content.info ?? '', rawFileBytes: Buffer.byteLength(raw), format: 'page-json' };
    }
    if (typeof parsed?.content === 'string') {
      return { body: parsed.content, info: parsed.info ?? '', rawFileBytes: Buffer.byteLength(raw), format: 'source-json' };
    }
    if (typeof parsed?.body === 'string') {
      return { body: parsed.body, info: parsed.info ?? '', rawFileBytes: Buffer.byteLength(raw), format: 'source-json' };
    }
    if (typeof parsed?.markdown === 'string') {
      return { body: parsed.markdown, info: parsed.info ?? '', rawFileBytes: Buffer.byteLength(raw), format: 'source-json' };
    }
    throw new Error(`Unsupported source JSON schema: ${file}`);
  }
  return { body: raw, info: '', rawFileBytes: Buffer.byteLength(raw), format: 'markdown' };
}

async function loadOptionalManifest(candidates) {
  for (const file of candidates) {
    if (!await exists(file)) continue;
    if (file.endsWith('.jsonl')) return { file, entries: await readJsonLines(file) };
    const value = JSON.parse(await readFile(file, 'utf8'));
    const entries = Array.isArray(value) ? value : (value.pages ?? value.entries ?? []);
    return { file, entries };
  }
  return { file: null, entries: [] };
}

function pageId(entry) {
  return Number(entry?.id ?? entry?.postId ?? entry?.sourcePostId ?? entry?.source_post_id);
}

function basenamePageId(file) {
  const match = path.basename(file).match(/^p(\d+)\.md$/i);
  return match ? Number(match[1]) : null;
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  const state = {
    failureCount: 0,
    failureCounts: {},
    failures: [],
    failureLimit: options.failureLimit,
  };
  const root = options.root;
  const manifestPath = path.join(root, '_meta', 'manifest.jsonl');
  if (!await exists(manifestPath)) throw new Error(`Missing document manifest: ${manifestPath}`);
  const manifest = await readJsonLines(manifestPath);
  const docsFiles = (await allFiles(path.join(root, 'docs'))).filter((file) => /\.md$/i.test(file));
  const pageFiles = docsFiles.filter((file) => basenamePageId(file) != null);
  const allRootFiles = await allFiles(root);

  if (manifest.length !== options.expectedPages) addFailure(state, 'page-count', `manifest ${manifest.length} != ${options.expectedPages}`);
  if (pageFiles.length !== options.expectedPages) addFailure(state, 'page-count', `p*.md files ${pageFiles.length} != ${options.expectedPages}`);
  if (docsFiles.length !== pageFiles.length) {
    addFailure(state, 'page-count', `docs contains ${docsFiles.length - pageFiles.length} non-p<ID>.md file(s)`);
  }

  const ids = new Set();
  const manifestById = new Map();
  for (const entry of manifest) {
    const id = pageId(entry);
    if (!Number.isInteger(id)) addFailure(state, 'manifest', `entry without numeric id: ${JSON.stringify(entry).slice(0, 200)}`);
    else if (ids.has(id)) addFailure(state, 'manifest', `duplicate page id ${id}`);
    else {
      ids.add(id);
      manifestById.set(id, entry);
    }
  }
  if (ids.size !== options.expectedPages) addFailure(state, 'page-count', `unique ids ${ids.size} != ${options.expectedPages}`);
  for (const file of pageFiles) {
    const id = basenamePageId(file);
    if (!ids.has(id)) addFailure(state, 'manifest', `unmanifested page ${toPosix(path.relative(root, file))}`);
  }

  const agents = allRootFiles.filter((file) => path.basename(file).toLowerCase() === 'agents.md');
  if (agents.length) addFailure(state, 'agents', `AGENTS.md must be absent below mirror root: ${agents.map((file) => toPosix(path.relative(root, file))).join(', ')}`);

  const rawManifestInfo = await loadOptionalManifest([path.join(options.raw, 'manifest.jsonl')]);
  const rawManifestById = new Map(rawManifestInfo.entries.map((entry) => [pageId(entry), entry]));
  const sourceManifestInfo = await loadOptionalManifest([
    path.join(root, '_source', 'manifest.jsonl'),
    path.join(root, '_source', '_meta', 'manifest.jsonl'),
    path.join(root, '_source', 'manifest.json'),
  ]);
  const sourceManifestById = new Map(sourceManifestInfo.entries.map((entry) => [pageId(entry), entry]));

  const sourcePagesRoot = path.join(root, '_source', 'pages');
  const sourceInfoRoot = path.join(root, '_source', 'info');
  const sourceApiRoot = path.join(root, '_source', 'api');
  const sourcePageFiles = (await allFiles(sourcePagesRoot)).filter((file) => /^p\d+\.md$/i.test(path.basename(file)));
  const sourceInfoFiles = (await allFiles(sourceInfoRoot)).filter((file) => /^p\d+\.md$/i.test(path.basename(file)));
  const sourceApiFiles = (await allFiles(sourceApiRoot)).filter((file) => /^p\d+\.json$/i.test(path.basename(file)));
  for (const [label, files] of [
    ['_source/pages', sourcePageFiles],
    ['_source/info', sourceInfoFiles],
    ['_source/api', sourceApiFiles],
  ]) {
    if (files.length !== options.expectedPages) {
      addFailure(state, 'source-layout', `${label} files ${files.length} != ${options.expectedPages}`);
    }
  }

  const assetManifestPath = path.join(root, 'assets', 'manifest.jsonl');
  const assetManifest = await exists(assetManifestPath) ? await readJsonLines(assetManifestPath) : [];
  if (!assetManifest.length) addFailure(state, 'assets-manifest', `missing or empty ${toPosix(path.relative(root, assetManifestPath))}`);
  const assetsByUrl = new Map();
  const assetsByLocal = new Map();
  let assetBytes = 0;
  let verifiedAssetHashes = 0;
  for (const entry of assetManifest) {
    const url = normalizeAssetUrl(entry.url);
    if (!url) addFailure(state, 'assets-manifest', `asset entry has invalid URL: ${JSON.stringify(entry).slice(0, 200)}`);
    else if (assetsByUrl.has(url)) addFailure(state, 'assets-manifest', `duplicate asset URL ${url}`);
    else assetsByUrl.set(url, entry);
    if (entry.status !== 'downloaded') addFailure(state, 'asset-download', `${entry.status ?? 'unknown'}: ${entry.url}`);
    if (!entry.localFile) {
      addFailure(state, 'asset-file', `missing localFile for ${entry.url}`);
      continue;
    }
    const file = fromPosix(root, entry.localFile);
    if (!isInside(root, file)) {
      addFailure(state, 'asset-file', `asset path escapes root: ${entry.localFile}`);
      continue;
    }
    const localKey = toPosix(path.relative(root, file));
    if (!localKey.startsWith('assets/')) addFailure(state, 'asset-file', `asset path is outside assets/: ${localKey}`);
    if (assetsByLocal.has(localKey)) addFailure(state, 'assets-manifest', `duplicate local asset path ${localKey}`);
    else assetsByLocal.set(localKey, entry);
    if (!await exists(file)) {
      addFailure(state, 'asset-file', `missing ${localKey}`);
      continue;
    }
    const metadata = await stat(file);
    assetBytes += metadata.size;
    if (!Number.isInteger(entry.bytes) || entry.bytes !== metadata.size) {
      addFailure(state, 'asset-bytes', `${localKey}: manifest ${entry.bytes} != file ${metadata.size}`);
    }
    const actualHash = await sha256File(file);
    const expectedHash = normalizeHash(entry.sha256);
    if (!expectedHash || actualHash !== expectedHash) {
      addFailure(state, 'asset-sha256', `${localKey}: manifest ${entry.sha256 ?? 'missing'} != file ${actualHash}`);
    } else verifiedAssetHashes += 1;
    if (!Array.isArray(entry.pageIds) || !entry.pageIds.length
        || !Array.isArray(entry.kinds) || !entry.kinds.length
        || !Number.isInteger(entry.occurrences) || entry.occurrences < 1) {
      addFailure(state, 'assets-manifest', `incomplete occurrence metadata for ${entry.url}`);
    }
  }
  const physicalAssetFiles = [
    ...await allFiles(path.join(root, 'assets', 'media')),
    ...await allFiles(path.join(root, 'assets', 'attachments')),
  ];
  for (const file of physicalAssetFiles) {
    const local = toPosix(path.relative(root, file));
    if (!assetsByLocal.has(local)) addFailure(state, 'asset-orphan', `unmanifested asset file ${local}`);
  }

  const preservation = {
    fencedCode: { source: 0, target: 0, pages: 0 },
    headings: { source: 0, target: 0, pages: 0 },
    inlineCode: { source: 0, target: 0, pages: 0 },
    youtube: { source: 0, target: 0, pages: 0 },
    proseLines: { source: 0, target: 0, pages: 0 },
    attachments: { source: 0, target: 0, pages: 0 },
    images: { source: 0, target: 0, pages: 0 },
  };
  const markers = {
    checked: 0,
    valid: 0,
    infoBoundaries: 0,
    startMarker: '<!-- OFFICIAL_CONTENT_START postId=<ID> -->',
    endMarker: '<!-- OFFICIAL_CONTENT_END postId=<ID> -->',
  };
  let sourceHashesVerified = 0;
  let sourceFilesVerified = 0;
  let pagesWithRawSource = 0;
  let pagesWithOutputSource = 0;
  let sourceAssetOccurrences = 0;

  for (const entry of manifest) {
    const id = pageId(entry);
    if (!Number.isInteger(id)) continue;
    const explicitSummary = entry.summaryFile ? fromPosix(root, entry.summaryFile) : null;
    const discoveredSummary = pageFiles.find((file) => basenamePageId(file) === id);
    const pageFile = explicitSummary ?? discoveredSummary;
    if (!pageFile || !await exists(pageFile)) {
      addFailure(state, 'page-file', `missing p${id}.md (${entry.summaryFile ?? 'no summaryFile'})`);
      continue;
    }
    if (!isInside(root, pageFile)) {
      addFailure(state, 'page-file', `page path escapes root: ${entry.summaryFile}`);
      continue;
    }
    const markdown = await readFile(pageFile, 'utf8');
    const official = findOfficialContent(markdown);
    markers.checked += 1;
    let target = null;
    if (!official.ok) {
      addFailure(state, 'official-markers', `p${id}: start=${official.starts.length}, end=${official.ends.length}`);
    } else {
      const expectedStart = `<!-- OFFICIAL_CONTENT_START postId=${id} -->`;
      const expectedEnd = `<!-- OFFICIAL_CONTENT_END postId=${id} -->`;
      if (official.startMarker !== expectedStart || official.endMarker !== expectedEnd) {
        addFailure(state, 'official-markers', `p${id}: expected ${expectedStart} / ${expectedEnd}`);
      } else {
        markers.valid += 1;
      }
      const rendered = unwrapRenderedOfficial(official.content);
      if (!rendered.ok) {
        addFailure(state, 'official-info-boundary', `p${id}: OFFICIAL_INFO_END count=${rendered.boundaryCount}`);
      } else {
        markers.infoBoundaries += 1;
        target = rendered.combined;
      }
    }

    const sourceManifestEntry = sourceManifestById.get(id);
    const outputBodyFile = path.join(sourcePagesRoot, `p${id}.md`);
    const outputInfoFile = path.join(sourceInfoRoot, `p${id}.md`);
    const outputApiFile = path.join(sourceApiRoot, `p${id}.json`);
    const rawFile = path.join(options.raw, 'pages', `p${id}.json`);
    const hasOutputBody = await exists(outputBodyFile);
    const hasOutputInfo = await exists(outputInfoFile);
    const hasOutputApi = await exists(outputApiFile);
    let source = null;
    let outputApiRaw = null;
    let outputApi = null;
    if (!hasOutputBody) addFailure(state, 'source-layout', `p${id}: missing _source/pages/p${id}.md`);
    if (!hasOutputInfo) addFailure(state, 'source-layout', `p${id}: missing _source/info/p${id}.md`);
    if (!hasOutputApi) addFailure(state, 'source-layout', `p${id}: missing _source/api/p${id}.json`);
    if (hasOutputBody && hasOutputInfo) {
      source = {
        body: await readFile(outputBodyFile, 'utf8'),
        info: await readFile(outputInfoFile, 'utf8'),
        format: 'output-source-pair',
      };
      pagesWithOutputSource += 1;
    }
    if (hasOutputApi) {
      try {
        outputApiRaw = await readFile(outputApiFile, 'utf8');
        outputApi = JSON.parse(outputApiRaw);
        const apiBody = outputApi?.content?.content;
        const apiInfo = outputApi?.content?.info ?? '';
        if (source && (apiBody !== source.body || apiInfo !== source.info)) {
          addFailure(state, 'source-exactness', `p${id}: _source markdown differs from _source/api fields`);
        }
        if (pageId(outputApi) !== id) addFailure(state, 'source-exactness', `p${id}: _source/api id=${pageId(outputApi)}`);
      } catch (error) {
        addFailure(state, 'source-file', `p${id}: invalid _source/api JSON: ${error.message}`);
      }
    }
    if (await exists(rawFile)) {
      pagesWithRawSource += 1;
      try {
        const rawText = await readFile(rawFile, 'utf8');
        const rawPage = JSON.parse(rawText);
        const rawSource = { body: rawPage?.content?.content ?? '', info: rawPage?.content?.info ?? '' };
        if (!source) source = rawSource;
        else if (source.body !== rawSource.body || source.info !== rawSource.info) {
          addFailure(state, 'source-exactness', `p${id}: _source markdown differs from raw cache`);
        }
        if (outputApiRaw != null && outputApiRaw !== rawText) {
          addFailure(state, 'source-exactness', `p${id}: _source/api is not a byte-exact raw-cache copy`);
        }
      } catch (error) {
        addFailure(state, 'source-file', `p${id}: invalid raw cache: ${error.message}`);
      }
    }
    if (!source) {
      addFailure(state, 'source-file', `p${id}: no readable raw cache or _source markdown pair`);
      continue;
    }
    if (hasOutputBody && hasOutputInfo && outputApi) sourceFilesVerified += 1;
    const bodyHash = sha256(source.body);
    const hashCandidates = [
      ...candidateHashes(rawManifestById.get(id)),
      ...candidateHashes(sourceManifestEntry),
      ...candidateHashes(entry),
    ];
    if (!hashCandidates.length) {
      addFailure(state, 'source-hash', `p${id}: no content SHA-256 in raw/_source/output manifest`);
    } else {
      const mismatches = hashCandidates.filter((candidate) => candidate.value !== bodyHash);
      if (mismatches.length) {
        addFailure(state, 'source-hash', `p${id}: computed ${bodyHash}; mismatch ${mismatches.map((item) => `${item.key}=${item.value}`).join(', ')}`);
      } else sourceHashesVerified += 1;
    }

    const sourceCombined = source.info ? `${source.info}\n${source.body}` : source.body;
    if (target == null) continue;
    const targetCodeBlocks = extractFencedCode(target, id);
    const targetQuotedCodeLines = targetCodeBlocks.reduce(
      (sum, block) => sum + block.body.split('\n').filter((line) => /^\s*>/.test(line)).length,
      0,
    );
    if (targetQuotedCodeLines) {
      addFailure(state, 'target-code-blockquote-prefix', `p${id}: ${targetQuotedCodeLines} code body line(s) still start with >`);
    }
    const structured = [
      ['fencedCode', extractFencedCode(sourceCombined, id), targetCodeBlocks, (item) => `${item.info}\n${item.body}`],
      ['headings', extractHeadings(sourceCombined, id), extractHeadings(target, id), (item) => item.text],
      ['inlineCode', extractInlineCode(sourceCombined, id), extractInlineCode(target, id), (item) => item],
      ['youtube', extractYoutube(sourceCombined), extractYoutube(target), (item) => item],
      ['proseLines', visibleProseUnits(sourceCombined, id), visibleProseUnits(target, id), (item) => item, true],
    ];
    for (const [name, sourceValues, targetValues, key, allowExtra = false] of structured) {
      preservation[name].source += sourceValues.length;
      preservation[name].target += targetValues.length;
      if (sourceValues.length) preservation[name].pages += 1;
      const difference = compareMultisets(sourceValues, targetValues, key);
      if (difference.missing.length || (!allowExtra && difference.extra.length)) {
        addFailure(state, `preserve-${name}`, `p${id}: source=${sourceValues.length}, target=${targetValues.length}, missing=${JSON.stringify(difference.missing.slice(0, 3))}, extra=${JSON.stringify(difference.extra.slice(0, 3))}`);
      }
    }

    const sourceAssets = extractSourceAssetOccurrences(sourceCombined);
    const targetAssets = countTargetAssetReferences(target, root, pageFile);
    preservation.images.source += sourceAssets.images.length;
    preservation.attachments.source += sourceAssets.attachments.length;
    if (sourceAssets.images.length) preservation.images.pages += 1;
    if (sourceAssets.attachments.length) preservation.attachments.pages += 1;
    sourceAssetOccurrences += sourceAssets.images.length + sourceAssets.attachments.length;

    const verifyAssetOccurrences = (kind, sourceItems, targetRegistry, urlFor) => {
      const expectedByLocal = new Map();
      for (const item of sourceItems) {
        const url = urlFor(item);
        const asset = assetsByUrl.get(url);
        if (!asset) {
          addFailure(state, `preserve-${kind}`, `p${id}: no asset manifest entry for ${url || JSON.stringify(item).slice(0, 150)}`);
          continue;
        }
        if (!asset.pageIds?.includes(id)) {
          addFailure(state, `preserve-${kind}`, `p${id}: asset manifest pageIds omits ${url}`);
        }
        if (kind === 'attachments' && item.name) {
          if (!asset.names?.includes(item.name)) {
            addFailure(state, 'preserve-attachments', `p${id}: asset manifest names omits ${item.name}`);
          }
          if (!target.includes(item.name)) {
            addFailure(state, 'preserve-attachments', `p${id}: rendered attachment name missing ${item.name}`);
          }
        }
        const local = toPosix(asset.localFile ?? '');
        expectedByLocal.set(local, (expectedByLocal.get(local) ?? 0) + 1);
      }
      let targetCount = 0;
      for (const [local, expected] of expectedByLocal) {
        const actual = targetRegistry.get(local) ?? 0;
        targetCount += actual;
        if (actual !== expected) addFailure(state, `preserve-${kind}`, `p${id}: ${local} occurrences source=${expected}, target=${actual}`);
      }
      preservation[kind].target += targetCount;
    };
    verifyAssetOccurrences('images', sourceAssets.images, targetAssets.images, (item) => item);
    verifyAssetOccurrences('attachments', sourceAssets.attachments, targetAssets.attachments, (item) => item.url);
  }

  const markdownFiles = allRootFiles.filter((file) => {
    if (!/\.md$/i.test(file)) return false;
    const relative = toPosix(path.relative(root, file));
    return relative !== '_source' && !relative.startsWith('_source/');
  });
  let checkedInternalLinks = 0;
  for (const file of markdownFiles) {
    const markdown = stripFencedCode(await readFile(file, 'utf8'));
    for (const link of extractMarkdownLinks(markdown)) {
      if (link.image || !link.destination || /^(?:https?:|mailto:|tel:|data:|#)/i.test(link.destination)) continue;
      const pathPart = link.destination.split('#')[0].split('?')[0];
      if (!/\.md$/i.test(pathPart)) continue;
      checkedInternalLinks += 1;
      const resolved = resolveLocalReference(root, file, link.destination);
      if (!resolved) {
        addFailure(state, 'internal-link', `${toPosix(path.relative(root, file))}: escapes root -> ${link.destination}`);
      } else if (!await exists(fromPosix(root, resolved))) {
        addFailure(state, 'internal-link', `${toPosix(path.relative(root, file))}: missing ${link.destination}`);
      }
    }
  }

  const result = {
    ok: state.failureCount === 0,
    root,
    expectedPages: options.expectedPages,
    pages: {
      manifestEntries: manifest.length,
      uniqueIds: ids.size,
      markdownPages: pageFiles.length,
      sourceFilesVerified,
      sourceHashesVerified,
      pagesWithRawSource,
      pagesWithOutputSource,
    },
    officialContentMarkers: markers,
    preservation,
    assets: {
      manifest: await exists(assetManifestPath) ? toPosix(path.relative(root, assetManifestPath)) : null,
      manifestEntries: assetManifest.length,
      physicalPayloadFiles: physicalAssetFiles.length,
      verifiedHashes: verifiedAssetHashes,
      bytes: assetBytes,
      sourceOccurrences: sourceAssetOccurrences,
    },
    internalMarkdownLinks: { checked: checkedInternalLinks },
    agentsFiles: agents.map((file) => toPosix(path.relative(root, file))),
    failureCount: state.failureCount,
    failureCounts: state.failureCounts,
    failuresTruncated: state.failureCount > state.failures.length,
    failures: state.failures,
  };
  console.log(JSON.stringify(result, null, 2));
  if (!result.ok) process.exitCode = 1;
}

try {
  await main();
} catch (error) {
  console.log(JSON.stringify({ ok: false, fatal: error.message, stack: error.stack }, null, 2));
  process.exitCode = 1;
}
