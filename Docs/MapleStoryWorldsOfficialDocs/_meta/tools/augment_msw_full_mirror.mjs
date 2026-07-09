import { createHash } from 'node:crypto';
import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

const RAW = path.resolve('work', 'msw_docs_raw');
const RAW_PAGES = path.join(RAW, 'pages');
const ROOT = path.resolve('outputs', 'MapleStoryWorldsOfficialDocs');
const META = path.join(ROOT, '_meta');
const SOURCE = path.join(ROOT, '_source');
const SOURCE_PAGES = path.join(SOURCE, 'pages');
const SOURCE_INFO = path.join(SOURCE, 'info');
const SOURCE_API = path.join(SOURCE, 'api');
const TOOLS = path.join(META, 'tools');
const ASSET_MANIFEST = path.join(ROOT, 'assets', 'manifest.jsonl');
const FENCE = String.fromCharCode(96).repeat(3);

const sha256 = (text) => createHash('sha256').update(text, 'utf8').digest('hex');

function parseJsonl(text) {
  return text.trim().split(/\r?\n/).filter(Boolean).map(JSON.parse);
}

function looseDecode(value) {
  try { return decodeURIComponent(value); } catch { return value; }
}

function normalizeAssetUrl(destination) {
  const value = destination.trim();
  const match = value.match(/^(https?:\/\/.*?)(?=\s+['"][^'"]*['"]\s*$|$)/);
  if (!match) return null;
  return match[1].replace(/\{[^{}]*\}/g, '').replace(/%7B.*?%7D/gi, '');
}

function cleanLinkTarget(value) {
  let target = value.trim()
    .replace(/\{[^{}]*\}/g, '')
    .replace(/%7B.*?%7D/gi, '')
    .replace(/\\_/g, '_');
  const withTitle = target.match(/^(.*?)(?:\s+['"][^'"]*['"])$/);
  if (withTitle) target = withTitle[1];
  return looseDecode(target);
}

function repairDisplayCode(markdown, postId) {
  let output = markdown.replace(
    /\x60{3}[ \t]*([^\r\n\x60][^\r\n]*?)[ \t]*\x60{3}/g,
    (_whole, code) => FENCE + 'lua\n' + code.trim() + '\n' + FENCE,
  );
  if (postId === 1140) {
    output = output.replace(
      /(self\.ShowingUI\.Enable\s*=\s*false\s*\r?\n\s*}\s*\r?\n)(\s*6\.)/,
      '$1    ' + FENCE + '\n\n$2',
    );
  }
  output = output.replace(
    /^(?:>\s*)+\x60{3}([^\r\n]*)\r?\n([\s\S]*?)^(?:>\s*)+\x60{3}\s*$/gm,
    (_whole, language, body) => {
      const runnable = body.replace(/^(?:> ?)+/gm, '').trimEnd();
      return FENCE + language + '\n' + runnable + '\n' + FENCE;
    },
  );
  return output;
}

function demoteHeadings(markdown) {
  return markdown.replace(/^(#{1,6})(\s+)/gm, (_whole, marks, spacing) => (
    '#'.repeat(Math.min(6, marks.length + 2)) + spacing
  ));
}

function relativeFrom(summaryFile, localFile) {
  return path.posix.relative(path.posix.dirname(summaryFile), localFile);
}

function localize(markdown, page, entry, assetByUrl, assetsByPage, manifestById, nodesById) {
  let output = repairDisplayCode(markdown, page.id);
  const inlineTokens = [];
  output = output.replace(/(?<!\x60)\x60([^\x60\r\n]+)\x60(?!\x60)/g, (whole) => {
    const marker = '@@MSW_INLINE_' + inlineTokens.length + '@@';
    inlineTokens.push(whole);
    return marker;
  });
  output = output.replace(/!\[(.*?)\]\(([^)\r\n]+)\)/g, (whole, alt, destination) => {
    const url = normalizeAssetUrl(destination);
    if (!url) return whole;
    const asset = assetByUrl.get(url);
    if (!asset || asset.status !== 'downloaded') {
      throw new Error('Missing image asset p' + page.id + ': ' + url);
    }
    const title = destination.match(/\s+['"]([^'"]*)['"]\s*$/)?.[1] ?? '';
    const options = destination.match(/\{[^{}]*\}/)?.[0]
      ?? looseDecode(destination.match(/%7B.*?%7D/i)?.[0] ?? '');
    const local = relativeFrom(entry.summaryFile, asset.localFile);
    const rendered = '![' + alt + '](' + local
      + (title ? ' "' + title.replace(/"/g, '&quot;') + '"' : '') + ')';
    return rendered;
  });
  output = output.replace(
    /\$\$attachFile\s*\r?\n(\{[^\r\n]+\})\s*\r?\n\$\$/g,
    (whole, raw) => {
      let value;
      try { value = JSON.parse(raw); } catch { return whole; }
      const asset = assetByUrl.get(value.url);
      if (!asset || asset.status !== 'downloaded') {
        throw new Error('Missing attachment p' + page.id + ': ' + value.url);
      }
      return '[첨부 파일: ' + value.name + ']('
        + relativeFrom(entry.summaryFile, asset.localFile)
        + ')<!-- official-attachment-url: ' + value.url + ' -->';
    },
  );
  output = output.replace(
    /\$\$youtube\s*\r?\n([^\r\n]+)\s*\r?\n\$\$/g,
    (_whole, rawId) => {
      const id = rawId.trim().replace(/^\//, '');
      return '> 공식 예제 동영상: [YouTube ' + id
        + '](https://www.youtube.com/watch?v=' + id + ')\n> 영상 ID: ' + id;
    },
  );
  output = output.replace(/\$\$childList\s*\r?\n\$\$/g, () => {
    const children = nodesById.get(page.id)?.children ?? [];
    if (!children.length) return '> 하위 문서 없음';
    return children.map((child) => {
      const target = manifestById.get(child.id);
      const local = path.posix.relative(path.posix.dirname(entry.summaryFile), target.summaryFile);
      return '- [' + child.title + '](' + local + ') — postId ' + child.id;
    }).join('\n');
  });
  output = output.replace(/(?<!!)\[([^\]\r\n]+)\]\(([^)\r\n]+)\)/g, (whole, label, rawTarget) => {
    const targetValue = cleanLinkTarget(rawTarget);
    const postId = targetValue.match(/[?&]postId=(\d+)/i)?.[1];
    if (postId) {
      const target = manifestById.get(Number(postId));
      if (target) {
        const local = path.posix.relative(path.posix.dirname(entry.summaryFile), target.summaryFile);
        return '[' + label + '](' + local + ')';
      }
      return '[' + label + '](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId='
        + postId + ')';
    }
    if (/^\/?(?:ko\/)?apiReference\//i.test(targetValue)) {
      return '[' + label + '](https://maplestoryworlds-creators.nexon.com/ko/'
        + targetValue.replace(/^\/?(?:ko\/)?/, '') + ')';
    }
    if (/^\/?(?:ko\/)?resource\//i.test(targetValue)) {
      return '[' + label + '](https://maplestoryworlds-creators.nexon.com/ko/'
        + targetValue.replace(/^\/?(?:ko\/)?/, '') + ')';
    }
    return whole;
  });
  for (const asset of assetsByPage.get(page.id) ?? []) {
    if (output.includes(asset.url)) {
      output = output.replaceAll(asset.url, relativeFrom(entry.summaryFile, asset.localFile));
    }
  }
  output = demoteHeadings(output);
  inlineTokens.forEach((token, index) => {
    output = output.replace('@@MSW_INLINE_' + index + '@@', () => token);
  });
  return output;
}

function collapseDigestCode(markdown) {
  return markdown.replace(
    /(## 핵심 레퍼런스 코드\s*\r?\n)([\s\S]*?)(\r?\n## 서버·클라이언트·동기화 신호)/,
    (_whole, heading, section, next) => {
      const compact = section.replace(
        /\x60{3}[^\r\n]*\r?\n[\s\S]*?\x60{3}/g,
        '> 코드 본문은 아래 공식 문서 전체 내용의 같은 예제 문맥에 보존되어 있습니다.',
      );
      return heading + compact + next;
    },
  );
}

function stripPreviousFull(markdown) {
  const heading = '\n## 공식 문서 전체 내용 (로컬 보존본)\n';
  const index = markdown.indexOf(heading);
  return (index >= 0 ? markdown.slice(0, index) : markdown).trimEnd();
}

function updateFrontmatter(markdown, page, infoHash, assetCount) {
  let output = markdown
    .replace(/^summary_method:.*$/m, 'summary_method: full-local-mirror-with-technical-digest')
    .replace(/^(?:full_official_content|official_content_chars|official_info_chars|official_info_fingerprint|local_asset_files|offline_content_ready):.*\r?\n/gm, '');
  const fields = [
    'visual_review_required: false',
    'full_official_content: true',
    'official_content_chars: ' + (page.content.content?.length ?? 0),
    'official_info_chars: ' + (page.content.info?.length ?? 0),
    'official_info_fingerprint: "sha256:' + infoHash + '"',
    'local_asset_files: ' + assetCount,
    'offline_content_ready: true',
  ].join('\n');
  return output.replace(/^visual_review_required:.*$/m, fields);
}

function countImages(markdown) {
  return [...markdown.matchAll(/!\[(.*?)\]\(([^)\r\n]+)\)/g)].length;
}

function countToken(markdown, name) {
  return [...markdown.matchAll(new RegExp('\\$\\$' + name + '\\b', 'g'))].length;
}

async function main() {
  const [tree, manifestText, assetsText, stats] = await Promise.all([
    readFile(path.join(RAW, 'tree.json'), 'utf8').then(JSON.parse),
    readFile(path.join(META, 'manifest.jsonl'), 'utf8'),
    readFile(ASSET_MANIFEST, 'utf8'),
    readFile(path.join(RAW, 'stats.json'), 'utf8').then(JSON.parse),
  ]);
  const manifest = parseJsonl(manifestText);
  const assets = parseJsonl(assetsText);
  const failures = assets.filter((entry) => entry.status !== 'downloaded');
  if (failures.length) throw new Error('Asset failures: ' + failures.length);
  const assetByUrl = new Map(assets.map((entry) => [entry.url, entry]));
  const assetsByPage = new Map();
  for (const asset of assets) {
    for (const pageId of asset.pageIds ?? []) {
      if (!assetsByPage.has(pageId)) assetsByPage.set(pageId, []);
      assetsByPage.get(pageId).push(asset);
    }
  }
  const manifestById = new Map(manifest.map((entry) => [entry.id, entry]));
  const nodes = [];
  const collect = (items) => items.forEach((node) => {
    nodes.push(node);
    collect(node.children ?? []);
  });
  collect(tree);
  const nodesById = new Map(nodes.map((node) => [node.id, node]));
  await Promise.all([
    mkdir(SOURCE_PAGES, { recursive: true }),
    mkdir(SOURCE_INFO, { recursive: true }),
    mkdir(SOURCE_API, { recursive: true }),
    mkdir(TOOLS, { recursive: true }),
  ]);

  let infoChars = 0;
  let bodyImages = 0;
  let infoImages = 0;
  let youtubeRefs = 0;
  let attachmentRefs = 0;
  for (const entry of manifest) {
    const rawFile = path.join(RAW_PAGES, 'p' + entry.id + '.json');
    const page = JSON.parse(await readFile(rawFile, 'utf8'));
    const body = page.content.content ?? '';
    const info = page.content.info ?? '';
    const pageAssets = assetsByPage.get(entry.id) ?? [];
    const summaryFile = path.join(ROOT, ...entry.summaryFile.split('/'));
    let summary = await readFile(summaryFile, 'utf8');
    summary = stripPreviousFull(summary);
    summary = collapseDigestCode(summary);
    summary = updateFrontmatter(summary, page, sha256(info), pageAssets.length);
    summary = summary.replace(
      /^> 공식 문서를 바탕으로 만든.*$/m,
      '> 이 파일에 에이전트용 빠른 요약과 공식 문서 전체 본문을 함께 보존했습니다. 아래 로컬 본문·이미지·첨부를 우선 사용하고 공식 URL은 최신 변경 확인에만 사용하세요.',
    );
    for (const asset of pageAssets) {
      if (summary.includes(asset.url)) {
        summary = summary.replaceAll(asset.url, relativeFrom(entry.summaryFile, asset.localFile));
      }
    }
    const renderedInfo = info
      ? localize(info, page, entry, assetByUrl, assetsByPage, manifestById, nodesById)
      : '- 공식 학습 메타데이터 없음';
    const renderedBody = body
      ? localize(body, page, entry, assetByUrl, assetsByPage, manifestById, nodesById)
      : '- 공식 본문 없음';
    const rawSourceLink = path.posix.relative(
      path.posix.dirname(entry.summaryFile),
      path.posix.join('_source', 'pages', 'p' + entry.id + '.md'),
    );
    const full = [
      '',
      '## 공식 문서 전체 내용 (로컬 보존본)',
      '',
      '> 공식 API의 전체 내용을 표시용으로 정규화했습니다. 문장·코드·표·주의사항은 유지하고 이미지·첨부·범위 내 문서 링크만 로컬 경로로 바꿨습니다. 변환 전 원문: [원문 Markdown](' + rawSourceLink + ')',
      '',
      '<!-- OFFICIAL_CONTENT_START postId=' + entry.id + ' -->',
      '',
      '### 공식 학습 메타데이터',
      '',
      renderedInfo,
      '',
      '<!-- OFFICIAL_INFO_END -->',
      '',
      '### 공식 본문',
      '',
      renderedBody,
      '',
      '<!-- OFFICIAL_CONTENT_END postId=' + entry.id + ' -->',
      '',
    ].join('\n');
    await Promise.all([
      writeFile(summaryFile, summary + '\n' + full, 'utf8'),
      writeFile(path.join(SOURCE_PAGES, 'p' + entry.id + '.md'), body, 'utf8'),
      writeFile(path.join(SOURCE_INFO, 'p' + entry.id + '.md'), info, 'utf8'),
      copyFile(rawFile, path.join(SOURCE_API, 'p' + entry.id + '.json')),
    ]);
    entry.status = 'full-local-mirror';
    entry.summaryMethod = 'full-local-mirror-with-technical-digest';
    entry.fullSourceFile = path.posix.join('_source', 'pages', 'p' + entry.id + '.md');
    entry.infoSourceFile = path.posix.join('_source', 'info', 'p' + entry.id + '.md');
    entry.rawApiFile = path.posix.join('_source', 'api', 'p' + entry.id + '.json');
    entry.infoHash = sha256(info);
    entry.infoChars = info.length;
    entry.fullContentInSummary = true;
    entry.localAssetFiles = pageAssets.length;
    entry.sourceImageRefs = countImages(body);
    entry.sourceInfoImageRefs = countImages(info);
    entry.sourceYoutubeRefs = countToken(body, 'youtube');
    entry.sourceAttachmentRefs = countToken(body, 'attachFile');
    infoChars += info.length;
    bodyImages += entry.sourceImageRefs;
    infoImages += entry.sourceInfoImageRefs;
    youtubeRefs += entry.sourceYoutubeRefs;
    attachmentRefs += entry.sourceAttachmentRefs;
  }

  const oldCoverage = JSON.parse(await readFile(path.join(META, 'coverage.json'), 'utf8'));
  const assetBytes = assets.reduce((sum, entry) => sum + (entry.bytes ?? 0), 0);
  const cdnImages = assets.filter((entry) => entry.kinds?.includes('image')
    && entry.url.includes('mod-file.dn.nexoncdn.co.kr')).length;
  const attachments = assets.filter((entry) => entry.kinds?.includes('attachment')).length;
  const badges = assets.filter((entry) => entry.kinds?.includes('badge')).length;
  const coverage = {
    ...oldCoverage,
    method: 'full-local-mirror-with-technical-digest',
    fullOfficialPages: manifest.length,
    officialBodyChars: stats.bodyChars,
    officialInfoChars: infoChars,
    sourceBodyImageRefs: bodyImages,
    sourceInfoImageRefs: infoImages,
    localUniqueCdnImages: cdnImages,
    sourceYoutubeRefs: youtubeRefs,
    sourceAttachmentRefs: attachmentRefs,
    localUniqueAttachments: attachments,
    localBadgeAssets: badges,
    localAssetFiles: assets.length,
    localAssetBytes: assetBytes,
    rawSourcePages: manifest.length,
    offlineContentReady: true,
  };
  const readme = [
    '# MapleStoryWorldsOfficialDocs',
    '',
    'MapleStory Worlds Creator Center의 한국어 Docs 사이드바 전체를 AI 에이전트가 공식 사이트를 다시 열지 않고도 구현에 사용할 수 있도록 보존한 로컬 지식 베이스입니다.',
    '',
    '## 에이전트 사용 순서',
    '',
    '1. TASK_MAP.md, KEYWORD_INDEX.md, INDEX.md 또는 rg로 관련 p<ID>.md를 찾습니다.',
    '2. 페이지 위쪽 빠른 요약으로 범위를 잡습니다.',
    '3. 같은 파일의 공식 문서 전체 내용 (로컬 보존본)에서 정확한 설명·순서·코드·표·주의사항을 확인합니다.',
    '4. 화면 설정은 로컬 이미지/GIF를, 샘플 파일은 로컬 PSD/ZIP 첨부를 사용합니다.',
    '5. 공식 URL은 문서 갱신 여부 확인에만 사용합니다.',
    '',
    '## 로컬 보존 범위',
    '',
    '- Docs 노드: ' + manifest.length + '개',
    '- 공식 본문: ' + stats.bodyChars.toLocaleString('ko-KR') + '자',
    '- 공식 학습 메타데이터: ' + infoChars.toLocaleString('ko-KR') + '자',
    '- fenced 레퍼런스 코드: ' + oldCoverage.preservedCodeBlocks + '개',
    '- 본문 이미지/GIF: ' + bodyImages.toLocaleString('ko-KR') + '회, 고유 CDN 파일 ' + cdnImages.toLocaleString('ko-KR') + '개',
    '- 공식 첨부: ' + attachmentRefs + '회, 고유 파일 ' + attachments + '개',
    '- YouTube 예제: ' + youtubeRefs + '회, 영상 ID와 직접 링크 보존',
    '- 로컬 자산: ' + assets.length.toLocaleString('ko-KR') + '개, ' + (assetBytes / 1024 / 1024).toFixed(1) + ' MiB',
    '',
    '## 구조',
    '',
    '- docs/<section>/p<ID>.md: 빠른 요약 + 로컬화한 공식 전체 내용',
    '- assets/media: PNG/JPG/GIF 및 학습 배지',
    '- assets/attachments: PSD/ZIP 원본 첨부',
    '- _source/pages: content.content 원문 Markdown',
    '- _source/info: content.info 원문',
    '- _source/api: 페이지별 원시 API JSON',
    '- _meta/manifest.jsonl: 페이지 해시·경로·보존 수치',
    '- assets/manifest.jsonl: 자산 URL·로컬 경로·SHA-256·MIME·용량',
    '',
    '전체 검색 예: rg -n "DataStorage|TargetUserSync|LocalPlayer|ApplyForce" docs _source/pages',
    '',
    '수집 범위는 /ko/docs입니다. 상단 API Reference와 Resources 컬렉션은 포함하지 않습니다.',
    '',
  ].join('\n');
  const sourceReadme = [
    '# 원문 보존 계층',
    '',
    '- pages/p<ID>.md: 공식 API content.content를 추가 개행 없이 저장',
    '- info/p<ID>.md: 공식 API content.info를 추가 개행 없이 저장',
    '- api/p<ID>.json: 수집 당시 원시 JSON의 바이트 정확 복사본',
    '',
    '표시용 p파일은 로컬 경로로 치환하지만 이 폴더의 원문은 SHA-256 검증을 위해 수정하지 않습니다.',
    '',
  ].join('\n');
  const coverageMd = [
    '# 전체 로컬 미러 커버리지',
    '',
    '- 공식 Docs 페이지: ' + manifest.length + '/' + manifest.length,
    '- 본문 원문: ' + manifest.length + '/' + manifest.length + ' (' + stats.bodyChars.toLocaleString('ko-KR') + '자)',
    '- info 원문: ' + manifest.length + '/' + manifest.length + ' (' + infoChars.toLocaleString('ko-KR') + '자)',
    '- 코드 블록: ' + oldCoverage.sourceCodeBlocks + '/' + oldCoverage.preservedCodeBlocks,
    '- 본문 이미지/GIF 참조: ' + bodyImages.toLocaleString('ko-KR') + '회',
    '- 로컬 고유 CDN 이미지/GIF: ' + cdnImages.toLocaleString('ko-KR') + '개',
    '- 첨부 참조/고유 파일: ' + attachmentRefs + '/' + attachments,
    '- YouTube payload: ' + youtubeRefs + '회',
    '- 로컬 자산: ' + assets.length.toLocaleString('ko-KR') + '개, ' + (assetBytes / 1024 / 1024).toFixed(1) + ' MiB',
    '- 로컬 본문 사용 가능: 예',
    '',
  ].join('\n');
  await Promise.all([
    writeFile(path.join(ROOT, 'README.md'), readme, 'utf8'),
    writeFile(path.join(SOURCE, 'README.md'), sourceReadme, 'utf8'),
    writeFile(path.join(META, 'coverage.json'), JSON.stringify(coverage, null, 2) + '\n', 'utf8'),
    writeFile(path.join(META, 'COVERAGE.md'), coverageMd, 'utf8'),
    writeFile(path.join(META, 'manifest.jsonl'), manifest.map(JSON.stringify).join('\n') + '\n', 'utf8'),
    copyFile(path.join(RAW, 'tree.json'), path.join(SOURCE, 'tree.json')),
    copyFile(path.join(RAW, 'manifest.jsonl'), path.join(SOURCE, 'crawl-manifest.jsonl')),
    copyFile(path.join(RAW, 'stats.json'), path.join(SOURCE, 'crawl-stats.json')),
    copyFile(path.resolve('work', 'mirror_msw_assets.mjs'), path.join(TOOLS, 'mirror_msw_assets.mjs')),
    copyFile(path.resolve('work', 'augment_msw_full_mirror.mjs'), path.join(TOOLS, 'augment_msw_full_mirror.mjs')),
    copyFile(path.resolve('work', 'verify_msw_full_mirror.mjs'), path.join(TOOLS, 'verify_msw_full_mirror.mjs')),
  ]);
  console.log(JSON.stringify(coverage, null, 2));
}

await main();
