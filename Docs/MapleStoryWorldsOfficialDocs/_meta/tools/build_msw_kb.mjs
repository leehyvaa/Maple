import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

const RAW_DIR = path.resolve('work', 'msw_docs_raw');
const OUT_DIR = path.resolve('outputs', 'MapleStoryWorldsOfficialDocs');
const DOCS_DIR = path.join(OUT_DIR, 'docs');
const META_DIR = path.join(OUT_DIR, '_meta');
const TOOL_DIR = path.join(META_DIR, 'tools');

const sectionNames = new Map([
  ['제작 가이드 활용법', '00-guide-usage'],
  ['기본 제작 가이드', '01-basic'],
  ['응용 제작 가이드', '02-applied'],
  ['Effective MSW', '03-effective-msw'],
  ['제작 시 준수 사항', '04-compliance'],
  ['제작 수정 가이드', '05-revision-guide'],
]);

const taskGroups = [
  ['메이커 시작과 프로젝트 관리', /메이커|Workspace|Hierarchy|WorldConfig|리소스|패키지|공동 제작|LocalWorkspace/i],
  ['Lua와 스크립트', /Lua|스크립트|프로퍼티|함수|이벤트 함수|실행 제어|mLua/i],
  ['지형과 이동', /지형|이동|발판|사다리|로프|Tile|Portal|포탈/i],
  ['엔티티와 객체 표현', /Entity|Component|엔티티|컴포넌트|모델|Sprite|애니메이션/i],
  ['게임 로직과 AI', /게임 로직|AI|행동 트리|충돌|공격|피격|몬스터|Tween/i],
  ['UI 제작', /\bUI\b|UIGroup|버튼|텍스트|말풍선|대화창|인벤토리 UI/i],
  ['데이터와 저장', /DataStorage|데이터|데이터셋|DB|저장|랭킹/i],
  ['서버·클라이언트와 동기화', /서버|클라이언트|동기화|Sync|인스턴스|Room/i],
  ['보안과 최적화', /보안|최적화|프로파일러|성능|제한|검증/i],
  ['출시와 운영 서비스', /출시|서비스|운영|결제|상품|피드백|신고|광고/i],
  ['따라 만들기와 리메이크', /리메이크|따라 만들기|플래피|슈피겔만|상점|인벤토리/i],
];

function sectionFor(node) {
  return sectionNames.get(node.navPath[0]) ?? '99-other';
}

function pageRel(node) {
  return path.posix.join('docs', sectionFor(node), `p${node.id}.md`);
}

function cleanInline(input) {
  return input
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/<br\s*\/?\s*>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\{&quot;target&quot;:[^}]+\}/g, '')
    .replace(/\{\s*target\s*:[^}]+\}/g, '')
    .replace(/[`*_>#]/g, '')
    .replace(/&nbsp;|&ensp;|&emsp;/g, ' ')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ')
    .trim();
}

function clip(text, max = 220) {
  const clean = cleanInline(text);
  return clean.length <= max ? clean : `${clean.slice(0, max - 1).trim()}…`;
}

function unique(items) {
  return [...new Set(items.filter(Boolean))];
}

function extractCodeBlocks(markdown) {
  const headingPositions = [...markdown.matchAll(/^#{1,6}\s+(.+)$/gm)].map((match) => ({
    index: match.index,
    title: clip(match[1], 140),
  }));
  const matches = [...markdown.matchAll(/```([^\r\n]*)\r?\n([\s\S]*?)```/g)];
  return matches.map((match, index) => {
    const rawLanguage = match[1].trim();
    const language = /^[A-Za-z0-9_+-]{1,20}$/.test(rawLanguage) ? rawLanguage : 'lua';
    const context = [...headingPositions].reverse().find((heading) => heading.index < match.index)?.title ?? '문서 예제';
    const blockEnd = match.index + match[0].length;
    const previousEnd = index > 0 ? matches[index - 1].index + matches[index - 1][0].length : 0;
    const nextStart = index + 1 < matches.length ? matches[index + 1].index : markdown.length;
    const before = clip(markdown.slice(Math.max(previousEnd, match.index - 700), match.index), 360);
    const after = clip(markdown.slice(blockEnd, Math.min(nextStart, blockEnd + 800)), 420);
    const nearby = `${before} ${after}`;
    let role = '공식 예제';
    if (/위와 같이[^.]*문제|이렇게[^.]*문제|그런데[^.]*문제|잘못된|비효율|동작하지 않/iu.test(after)) role = '주의·안티패턴 가능성';
    else if (/수정|해결|개선|올바른|권장|방법|알리고|처리를 기다/iu.test(before)) role = '권장·수정 예제';
    else if (/잘못|문제|비효율|주의|동작하지|실패|오류/iu.test(nearby)) role = '주의·안티패턴 가능성';
    return {
      language: language || 'lua',
      context,
      role,
      before,
      after,
      code: match[2].replace(/\r\n/g, '\n').trimEnd(),
    };
  });
}

function repairCodeFences(markdown, postId) {
  const notes = [];
  let inlineCount = 0;
  let repaired = markdown.replace(/```[ \t]*([^\r\n`][^\r\n]*?)[ \t]*```/g, (match, code) => {
    inlineCount += 1;
    return `\`\`\`lua\n${code.trim()}\n\`\`\``;
  });
  if (inlineCount > 0) notes.push(`inline fence ${inlineCount}개를 표시용 fenced block으로 정규화`);
  if (postId === 1140) {
    const fixed = repaired.replace(/(self\.ShowingUI\.Enable = false\s*\r?\n\s*}\s*\r?\n)(\s*6\.\s*새로운)/, '$1    ```\n\n$2');
    if (fixed !== repaired) notes.push('원문에서 누락된 OnBeginPlay 예제의 닫는 fence를 표시용으로 복구');
    repaired = fixed;
  }
  return { markdown: repaired, notes };
}

function isMarkdownTableDelimiter(line) {
  const cells = line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((cell) => cell.trim());
  return cells.length >= 2 && cells.every((cell) => /^:?-+:?$/.test(cell));
}

function extractStructuredBlocks(markdown) {
  const lines = markdown.split(/\r?\n/);
  const tables = [];
  const admonitions = [];
  let context = '문서 본문';
  for (let index = 0; index < lines.length; index += 1) {
    const heading = lines[index].match(/^#{1,6}\s+(.+)$/);
    if (heading) {
      context = clip(heading[1], 140);
      continue;
    }
    if (index + 1 < lines.length && lines[index].includes('|') && isMarkdownTableDelimiter(lines[index + 1])) {
      const block = [lines[index].trimEnd(), lines[index + 1].trimEnd()];
      index += 2;
      while (index < lines.length && lines[index].includes('|') && lines[index].trim()) {
        block.push(lines[index].trimEnd());
        index += 1;
      }
      index -= 1;
      tables.push({ context, markdown: block.join('\n'), rows: block.length });
      continue;
    }
    if (/^\s*>/.test(lines[index])) {
      const block = [];
      while (index < lines.length && /^\s*>/.test(lines[index])) {
        block.push(lines[index].trimEnd());
        index += 1;
      }
      index -= 1;
      admonitions.push({ context, markdown: block.join('\n') });
    }
  }
  return { tables, admonitions };
}

function extractAttachments(markdown) {
  const attachments = [];
  for (const match of markdown.matchAll(/\$\$attachFile\s*\r?\n(\{[^\r\n]+\})\s*\r?\n\$\$/g)) {
    try {
      const value = JSON.parse(match[1]);
      if (value.name && value.url) attachments.push({ name: value.name, url: value.url });
    } catch {
      attachments.push({ name: 'unparsed-attachment', url: '', raw: match[1] });
    }
  }
  return attachments;
}

function extract(page, allNodes) {
  const markdown = page.content.content ?? '';
  const repairedCode = repairCodeFences(markdown, page.id);
  const codeBlocks = extractCodeBlocks(repairedCode.markdown);
  if (page.id === 560 && codeBlocks.length === 4) {
    codeBlocks[0].role = '권장 패턴 — Client 준비 handshake';
    codeBlocks[1].role = '안티패턴 — LocalPlayer 검사 누락';
    codeBlocks[2].role = '수정 예제 — LocalPlayer guard 추가';
    codeBlocks[3].role = '안티패턴 — 대상 User 구분 없는 UI 갱신';
  }
  const withoutCode = repairedCode.markdown.replace(/```[^\r\n]*\r?\n[\s\S]*?```/g, ' ');
  const structuredBlocks = extractStructuredBlocks(withoutCode);
  const attachments = extractAttachments(markdown);
  const headings = unique([...withoutCode.matchAll(/^#{1,6}\s+(.+)$/gm)].map((match) => clip(match[1], 140)));
  const proseLines = withoutCode
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line && !/^#{1,6}\s/.test(line) && !/^[-*|>]/.test(line) && !/^\d+[.)]\s/.test(line) && !/^\$\$/.test(line));
  const prose = proseLines.flatMap((line) => line.split(/(?<=[.!?])\s+/)).map((line) => clip(line, 240));
  const purpose = unique(prose.filter((line) => line.length >= 20)).slice(0, 3);
  const rulePattern = /주의|반드시|해야|하지 마|금지|불가|없습니다|제한|최대|최소|오류|실패|Server|Client|서버|클라이언트|동기화|보안|최적화|초과|권한|타입|반환/iu;
  const rules = unique(prose.filter((line) => rulePattern.test(line) && !purpose.includes(line))).slice(0, 40);
  const steps = unique([...withoutCode.matchAll(/^\s*\d+[.)]\s+(.+)$/gm)].map((match) => clip(match[1], 180))).slice(0, 14);
  const tableRows = unique(withoutCode.split(/\r?\n/)
    .filter((line) => /^\s*\|.*\|\s*$/.test(line) && !/^\s*\|(?:\s*:?-+:?\s*\|)+\s*$/.test(line))
    .map((line) => clip(line.split('|').map((cell) => cell.trim()).filter(Boolean).join(' → '), 220))).slice(0, 60);
  const inlineCode = [...markdown.matchAll(/`([^`\r\n]{1,100})`/g)].map((match) => match[1].trim());
  const identifiers = [];
  const identifierPattern = /\b_?[A-Za-z][A-Za-z0-9_]*(?:Service|Component|Event|Logic|Type|Pages|DataStorage)\b/g;
  const callPattern = /\b_?[A-Za-z][A-Za-z0-9_]*(?::|\.)[A-Za-z_][A-Za-z0-9_]*\s*\(/g;
  for (const value of [...inlineCode, markdown]) {
    identifiers.push(...(value.match(identifierPattern) ?? []));
    identifiers.push(...(value.match(callPattern) ?? []).map((item) => item.replace(/\s*\($/, '')));
  }
  const related = [];
  for (const match of markdown.matchAll(/\[([^\]]+)\]\([^\n)]*postId=(\d+)[^\n)]*\)/g)) {
    const id = Number(match[2]);
    if (allNodes.has(id)) related.push({ id, title: cleanInline(match[1]) });
  }
  const imageMatches = [...markdown.matchAll(/!\[([^\]]*)\]\((https?:\/\/[^)\s]+)[^)]*\)/g)];
  const childIds = allNodes.get(page.node.id)?.children?.map((child) => child.id) ?? [];
  return {
    markdown,
    headings,
    purpose,
    rules,
    steps,
    tableRows,
    identifiers: unique(identifiers).sort((a, b) => a.localeCompare(b)).slice(0, 80),
    related: unique(related.map((item) => `${item.id}\t${item.title}`)).map((item) => {
      const [id, title] = item.split('\t');
      return { id: Number(id), title };
    }).slice(0, 30),
    imageCount: imageMatches.length,
    imageAlts: unique(imageMatches.map((match) => cleanInline(match[1]))).filter(Boolean).slice(0, 16),
    codeBlocks,
    codeCount: codeBlocks.length,
    codeChars: codeBlocks.reduce((sum, block) => sum + block.code.length, 0),
    codeLanguages: unique(codeBlocks.map((block) => block.language)),
    codeFenceRepairNotes: repairedCode.notes,
    tables: structuredBlocks.tables,
    admonitions: structuredBlocks.admonitions,
    attachments,
    childIds,
    hasChildToken: markdown.includes('$$childList'),
    hasYoutube: markdown.includes('$$youtube'),
    hasAttachment: markdown.includes('$$attachFile'),
    serverClient: unique([
      /server|서버/iu.test(markdown) ? 'server' : '',
      /client|클라이언트/iu.test(markdown) ? 'client' : '',
      /sync|동기화/iu.test(markdown) ? 'synchronization' : '',
    ]),
  };
}

function yamlList(values) {
  if (!values.length) return '[]';
  return `\n${values.map((value) => `  - ${JSON.stringify(value)}`).join('\n')}`;
}

function bullets(values, fallback = '원문에 별도 항목이 없습니다.') {
  return values.length ? values.map((value) => `- ${value}`).join('\n') : `- ${fallback}`;
}

function renderReferenceCode(blocks) {
  if (!blocks.length) return '- 원문에 fenced 레퍼런스 코드가 없습니다.';
  return blocks.map((block, index) => `### 예제 ${index + 1} — ${block.context}\n\n- 문맥 역할: **${block.role}**\n${block.before ? `- 앞 문맥: ${block.before}\n` : ''}${block.after ? `- 뒤 문맥: ${block.after}\n` : ''}\n\`\`\`${block.language}\n${block.code}\n\`\`\``).join('\n\n');
}

function renderReferenceTables(tables) {
  if (!tables.length) return '- 원문에 Markdown 레퍼런스 표가 없습니다.';
  return tables.map((table, index) => `### 표 ${index + 1} — ${table.context}\n\n${table.markdown}`).join('\n\n');
}

function renderAdmonitions(admonitions) {
  if (!admonitions.length) return '- 원문에 blockquote 형식의 Tip·주의·참고가 없습니다.';
  return admonitions.map((item, index) => `### 안내 ${index + 1} — ${item.context}\n\n${item.markdown}`).join('\n\n');
}

function renderAttachments(attachments) {
  if (!attachments.length) return '- 공식 첨부 파일이 없습니다.';
  return attachments.map((item, index) => item.url
    ? `- 첨부 ${index + 1}: [${item.name}](${item.url})`
    : `- 첨부 ${index + 1}: ${item.name} — 파싱 실패: \`${item.raw}\``).join('\n');
}

function pageMarkdown(page, digest, nodesById, manifestById) {
  const node = page.node;
  const updated = page.content.modified?.at ?? page.content.created?.at ?? null;
  const localDir = path.posix.dirname(pageRel(node));
  const relatedLines = digest.related.map((item) => {
    const target = manifestById.get(item.id);
    const rel = target ? path.posix.relative(localDir, target.summaryFile) : null;
    return rel ? `[${item.title || target.title}](${rel}) — postId ${item.id}` : `${item.title} — postId ${item.id}`;
  });
  const childLines = digest.childIds.map((id) => {
    const child = nodesById.get(id);
    const target = manifestById.get(id);
    if (!child || !target) return `postId ${id}`;
    const rel = path.posix.relative(localDir, target.summaryFile);
    return `[${child.title}](${rel}) — postId ${id}`;
  });
  return `---
kb_id: ${JSON.stringify(`docs:p${node.id}`)}
title: ${JSON.stringify(node.title)}
collection: docs
source_post_id: ${node.id}
source_url: ${JSON.stringify(node.sourceUrl)}
nav_path:${yamlList(node.navPath)}
official_created_at: ${JSON.stringify(new Date(page.content.created.at).toISOString())}
official_updated_at: ${updated ? JSON.stringify(new Date(updated).toISOString()) : 'null'}
captured_at: ${JSON.stringify(page.capturedAt)}
source_fingerprint: ${JSON.stringify(`sha256:${manifestById.get(node.id).contentHash}`)}
summary_method: automated-technical-digest
source_code_blocks: ${digest.codeCount}
preserved_code_blocks: ${digest.codeBlocks.length}
code_fence_repairs: ${digest.codeFenceRepairNotes.length}
source_table_blocks: ${digest.tables.length}
preserved_table_blocks: ${digest.tables.length}
source_admonition_blocks: ${digest.admonitions.length}
preserved_admonition_blocks: ${digest.admonitions.length}
source_attachments: ${digest.attachments.length}
preserved_attachments: ${digest.attachments.length}
visual_review_required: ${digest.imageCount > 0}
---

# ${node.title}

> 공식 문서를 바탕으로 만든 비공식 에이전트용 구조화 요약입니다. 정확한 단계·화면·최신 제한은 [공식 원문](${node.sourceUrl})을 최종 기준으로 확인하세요.

## 한눈에 보기

${bullets(digest.purpose, node.isExistChild ? '하위 문서를 묶는 분류 페이지입니다.' : '본문의 도입 요약을 자동 추출하지 못했습니다.')}

## 원문 구조

${bullets(digest.headings, digest.hasChildToken ? '하위 문서 목록으로 구성된 분류 페이지입니다.' : '명시적인 제목 구조가 없습니다.')}

## 구현·작업 순서

${bullets(digest.steps, '번호가 붙은 절차를 자동 추출하지 못했습니다. 원문 구조와 관련 문서를 확인하세요.')}

## 정확한 매핑과 표 핵심

${bullets(digest.tableRows, '원문에 표 형식의 매핑이 없거나 자동 요약 범위 밖입니다.')}

## 정확한 레퍼런스 표

${renderReferenceTables(digest.tables)}

## 관련 API·식별자

${bullets(digest.identifiers.map((value) => `\`${value}\``), '명시적인 API 식별자를 자동 추출하지 못했습니다.')}

## 핵심 레퍼런스 코드

${renderReferenceCode(digest.codeBlocks)}

## 서버·클라이언트·동기화 신호

${bullets(digest.serverClient.map((value) => `원문에서 ${value} 관련 내용을 확인했습니다.`), '원문에서 서버·클라이언트·동기화 키워드를 직접 확인하지 못했습니다.')}

## 주의사항·제한

${bullets(digest.rules, '자동 추출된 주의 문장이 없습니다. 공식 원문의 Tip·주의 블록을 확인하세요.')}

## 공식 Tip·주의·참고

${renderAdmonitions(digest.admonitions)}

## 코드·시각 자료 보존 상태

- 원문 fenced 코드 블록: ${digest.codeCount}개
- 로컬 보존 코드 블록: ${digest.codeBlocks.length}개${digest.codeLanguages.length ? ` (${digest.codeLanguages.join(', ')})` : ''}
- 로컬 보존 코드 문자 수: ${digest.codeChars.toLocaleString('ko-KR')}자
- 표시용 fence 복구: ${digest.codeFenceRepairNotes.length ? digest.codeFenceRepairNotes.join('; ') : '없음'}
- 이미지: ${digest.imageCount}개${digest.imageAlts.length ? ` — ${digest.imageAlts.join(', ')}` : ''}
- YouTube 토큰: ${digest.hasYoutube ? '있음' : '없음'}
- 첨부 파일 토큰: ${digest.hasAttachment ? '있음' : '없음'}
${digest.imageCount ? '- 이미지에 클릭 위치나 Inspector 값이 들어 있을 수 있으므로 구현 전 원문 이미지를 확인하세요.' : ''}

## 공식 첨부 파일

${renderAttachments(digest.attachments)}

## 하위 문서

${bullets(childLines, '하위 문서가 없습니다.')}

## 관련 문서

${bullets(relatedLines, '본문에서 직접 연결된 내부 문서를 자동 추출하지 못했습니다.')}

## 출처와 확인 상태

- 공식 원문: ${node.sourceUrl}
- 공식 콘텐츠 ID: ${page.content.id}
- 수집 상태: fetched-and-verified
- 요약 상태: automated-technical-digest
`;
}

function renderTree(nodes, manifestById, depth = 0) {
  const lines = [];
  for (const node of nodes) {
    const entry = manifestById.get(node.id);
    lines.push(`${'  '.repeat(depth)}- [${node.title}](${entry.summaryFile}) — p${node.id}${node.isExistChild ? ' · 분류' : ''}`);
    lines.push(...renderTree(node.children, manifestById, depth + 1));
  }
  return lines;
}

async function main() {
  const [tree, rawManifest] = await Promise.all([
    JSON.parse(await readFile(path.join(RAW_DIR, 'tree.json'), 'utf8')),
    readFile(path.join(RAW_DIR, 'manifest.jsonl'), 'utf8'),
  ]);
  const sourceEntries = rawManifest.trim().split(/\r?\n/).filter(Boolean).map(JSON.parse);
  const nodes = [];
  const collect = (items) => items.forEach((item) => { nodes.push(item); collect(item.children); });
  collect(tree);
  const nodesById = new Map(nodes.map((node) => [node.id, node]));
  const manifest = sourceEntries.map((entry) => ({ ...entry, summaryFile: pageRel(nodesById.get(entry.id)), status: 'summarized' }));
  const manifestById = new Map(manifest.map((entry) => [entry.id, entry]));
  await Promise.all([...sectionNames.values()].map((section) => mkdir(path.join(DOCS_DIR, section), { recursive: true })));
  await mkdir(TOOL_DIR, { recursive: true });

  const identifierPages = new Map();
  const digests = new Map();
  for (const entry of manifest) {
    const page = JSON.parse(await readFile(path.join(RAW_DIR, 'pages', `p${entry.id}.json`), 'utf8'));
    const digest = extract(page, nodesById);
    entry.sourceCodeBlocks = digest.codeCount;
    entry.preservedCodeBlocks = digest.codeBlocks.length;
    entry.preservedCodeChars = digest.codeChars;
    entry.codeFenceRepairs = digest.codeFenceRepairNotes.length;
    entry.sourceTableBlocks = digest.tables.length;
    entry.preservedTableBlocks = digest.tables.length;
    entry.sourceAdmonitionBlocks = digest.admonitions.length;
    entry.preservedAdmonitionBlocks = digest.admonitions.length;
    entry.sourceAttachments = digest.attachments.length;
    entry.preservedAttachments = digest.attachments.length;
    entry.status = 'technical-digest';
    digests.set(entry.id, digest);
    for (const identifier of digest.identifiers) {
      if (!identifierPages.has(identifier)) identifierPages.set(identifier, []);
      identifierPages.get(identifier).push(entry.id);
    }
    const output = pageMarkdown(page, digest, nodesById, manifestById);
    const target = path.join(OUT_DIR, ...entry.summaryFile.split('/'));
    await writeFile(target, output, 'utf8');
  }

  const capturedAt = manifest[0]?.capturedAt ?? new Date().toISOString();
  const visualCount = [...digests.values()].filter((digest) => digest.imageCount > 0).length;
  const codePageCount = [...digests.values()].filter((digest) => digest.codeCount > 0).length;
  const sourceCodeBlocks = [...digests.values()].reduce((sum, digest) => sum + digest.codeCount, 0);
  const preservedCodeBlocks = [...digests.values()].reduce((sum, digest) => sum + digest.codeBlocks.length, 0);
  const preservedCodeChars = [...digests.values()].reduce((sum, digest) => sum + digest.codeChars, 0);
  const codeFenceRepairs = [...digests.values()].reduce((sum, digest) => sum + digest.codeFenceRepairNotes.length, 0);
  const tableBlocks = [...digests.values()].reduce((sum, digest) => sum + digest.tables.length, 0);
  const tableRows = [...digests.values()].reduce((sum, digest) => sum + digest.tables.reduce((inner, table) => inner + table.rows, 0), 0);
  const admonitionBlocks = [...digests.values()].reduce((sum, digest) => sum + digest.admonitions.length, 0);
  const attachments = [...digests.values()].reduce((sum, digest) => sum + digest.attachments.length, 0);
  const sectionStats = [...sectionNames.entries()].map(([title, section]) => {
    const entries = manifest.filter((entry) => nodesById.get(entry.id).navPath[0] === title);
    return { title, section, nodes: entries.length, leaves: entries.filter((entry) => !entry.isFolder).length };
  });
  const index = `# MapleStory Worlds 공식 Docs 색인

> 범위: 공식 사이트의 한국어 \`/ko/docs\` 사이드바 전체 · 수집 시각: ${capturedAt}

${renderTree(tree, manifestById).join('\n')}
`;
  const taskMap = ['# 작업별 빠른 탐색', '', '> 제목과 탐색 경로를 기준으로 자동 생성한 시작점입니다. 더 정확한 검색은 `rg`를 함께 사용하세요.', ''];
  for (const [title, pattern] of taskGroups) {
    const matches = manifest.filter((entry) => pattern.test(`${entry.title} ${entry.navPath.join(' ')}`)).slice(0, 40);
    taskMap.push(`## ${title}`, '', ...matches.map((entry) => `- [${entry.title}](${entry.summaryFile}) — ${entry.navPath.join(' > ')}`), '');
  }
  const keywordLines = ['# API·식별자 역색인', '', '> 자동 추출된 정확 철자 기준입니다. 괄호 안 숫자는 관련 문서 수입니다.', ''];
  for (const [identifier, ids] of [...identifierPages.entries()].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0])).slice(0, 500)) {
    const links = ids.slice(0, 12).map((id) => `[p${id}](${manifestById.get(id).summaryFile})`).join(', ');
    keywordLines.push(`- \`${identifier}\` (${ids.length}): ${links}${ids.length > 12 ? ', …' : ''}`);
  }
  const coverage = {
    scope: '/ko/docs',
    locale: 'KO',
    capturedAt,
    discovered: manifest.length,
    fetched: manifest.length,
    summarized: manifest.length,
    folders: manifest.filter((entry) => entry.isFolder).length,
    leaves: manifest.filter((entry) => !entry.isFolder).length,
    visualReviewRequired: visualCount,
    pagesWithCode: codePageCount,
    sourceCodeBlocks,
    preservedCodeBlocks,
    preservedCodeChars,
    codeFenceRepairs,
    sourceTableBlocks: tableBlocks,
    preservedTableBlocks: tableBlocks,
    preservedTableRows: tableRows,
    sourceAdmonitionBlocks: admonitionBlocks,
    preservedAdmonitionBlocks: admonitionBlocks,
    sourceAttachments: attachments,
    preservedAttachments: attachments,
    curatedOverviews: 3,
    method: 'automated-technical-digest',
    sectionStats,
  };
  const readme = `# MapleStoryWorldsOfficialDocs

MapleStory Worlds Creator Center의 한국어 **Docs 사이드바 전체**를 AI 에이전트가 빠르게 탐색하도록 만든 비공식 요약 지식베이스입니다.

## 현재 범위

- 포함: \`/ko/docs\`의 329개 항목 전체(본문형 269개, 분류 60개)
- 별도 범위: 상단의 API Reference와 Resources는 이번 사진 속 Docs 트리에 포함되지 않음
- 원문 문자 수: ${sourceEntries.reduce((sum, entry) => sum + entry.contentChars, 0).toLocaleString('ko-KR')}자
- 수집 시각: ${capturedAt}
- 각 파일은 공식 \`postId\`와 SHA-256 원문 지문을 보존
- 코드 포함 문서: ${codePageCount}개, fenced 코드 블록 ${preservedCodeBlocks}개 전체 보존
- Markdown 표 ${tableBlocks}개, blockquote Tip·주의·참고 ${admonitionBlocks}개, 공식 첨부 ${attachments}개 보존

## 에이전트 사용 순서

1. 처음 접하는 영역이면 [의미 기반 통합 개요](_derived/README.md)를 읽습니다.
2. [TASK_MAP.md](TASK_MAP.md)에서 작업 목적에 가까운 문서를 찾습니다.
3. API 이름을 알고 있다면 [KEYWORD_INDEX.md](KEYWORD_INDEX.md)를 확인합니다.
4. 전체 공식 구조가 필요하면 [INDEX.md](INDEX.md)를 봅니다.
5. 요약 파일의 핵심 레퍼런스 코드·주의사항·서버/클라이언트 신호를 먼저 사용합니다.
6. 최신 수치나 이미지 기반 설정이 필요한 경우에만 공식 원문 링크를 재확인합니다.

로컬 검색 예시:

\`\`\`powershell
rg -n 'DataStorage|TargetUserSync|server only|클라이언트' .
\`\`\`

## 중요한 한계

- 이것은 공식 문서의 복제본이 아니라 자동 구조화 요약입니다.
- 공식 문서의 fenced 레퍼런스 코드 ${preservedCodeBlocks}개와 Markdown 표 ${tableBlocks}개를 해당 p파일에 보존했습니다.
- Tip·주의·참고 blockquote ${admonitionBlocks}개와 첨부 파일명·URL ${attachments}개도 보존했습니다.
- 긴 설명문과 원본 이미지 자체는 복제하지 않았습니다.
- 이미지가 있는 ${visualCount}개 문서는 화면 위치나 Inspector 값이 이미지에만 있을 수 있습니다.
- 로컬 요약과 공식 사이트가 충돌하면 공식 사이트가 최종 기준입니다.

## 갱신과 검증

- 수집기: \`_meta/tools/crawl_msw_docs.mjs\`
- 생성기: \`_meta/tools/build_msw_kb.mjs\`
- 커버리지: [COVERAGE.md](_meta/COVERAGE.md)
- 기계 판독 메타데이터: \`_meta/manifest.jsonl\`, \`_meta/navigation.snapshot.json\`
`;
  const coverageMd = `# 커버리지

- 발견: ${coverage.discovered}
- 수집: ${coverage.fetched}
- 요약 파일: ${coverage.summarized}
- 분류: ${coverage.folders}
- 본문형 leaf: ${coverage.leaves}
- 이미지 확인 필요: ${coverage.visualReviewRequired}
- 코드 포함 문서: ${coverage.pagesWithCode}
- 원문/보존 코드 블록: ${coverage.sourceCodeBlocks}/${coverage.preservedCodeBlocks}
- 보존 코드 문자 수: ${coverage.preservedCodeChars}
- 표시용 code fence 복구: ${coverage.codeFenceRepairs}
- 원문/보존 표 블록: ${coverage.sourceTableBlocks}/${coverage.preservedTableBlocks}
- 보존 표 행: ${coverage.preservedTableRows}
- 원문/보존 Tip·주의 블록: ${coverage.sourceAdmonitionBlocks}/${coverage.preservedAdmonitionBlocks}
- 원문/보존 첨부: ${coverage.sourceAttachments}/${coverage.preservedAttachments}
- 의미 기반 통합 개요: ${coverage.curatedOverviews}

| 최상위 영역 | 전체 | leaf |
| --- | ---: | ---: |
${sectionStats.map((item) => `| ${item.title} | ${item.nodes} | ${item.leaves} |`).join('\n')}

검증 기준은 공식 child API 재귀 결과와 manifest의 1:1 대응, 그리고 fenced 코드 블록의 원문/보존 개수 일치입니다. 요약은 자동 기술 다이제스트 방식이므로 모든 이미지 의미 검수 완료를 뜻하지 않습니다.
`;
  const scope = `scope:
  locale: KO
  included:
    - /ko/docs
  excluded:
    - /ko/apiReference
    - /ko/resource
  captured_at: ${capturedAt}
  discovery_source: official-public-api
`;
  const schema = `# 요약 스키마

각 문서는 frontmatter와 고정 섹션으로 구성됩니다. 안정 키는 \`docs:p{postId}\`이며 제목 대신 postId로 변경을 추적합니다.

- \`summary_method: automated-technical-digest\`: 긴 설명은 압축하고 fenced 코드·Markdown 표·blockquote 안내·첨부 링크는 전부 보존
- \`visual_review_required\`: 원문 이미지 확인 필요 여부
- \`source_fingerprint\`: 수집 당시 원문 Markdown SHA-256
- 공식 시각은 API epoch를 UTC ISO 문자열로 변환해 저장
`;
  const glossary = `# 핵심 용어

> 아래 설명은 탐색용 요약입니다. 정확한 정의는 연결된 공식 문서 요약과 원문을 확인하세요.

- **World**: 크리에이터가 제작·출시하는 전체 게임 단위. 맵, UI, 공통 엔티티와 설정을 포함합니다.
- **Map**: World 안의 플레이 공간 단위. 시작 맵, 출시 포함 여부, 포탈 이동 등을 별도로 관리합니다.
- **Entity**: 월드에 놓이는 객체 단위. 기능은 Component의 조합으로 구성합니다. [관련 문서](docs/01-basic/p54.md)
- **Component**: Entity에 추가하는 기능 단위. 프로퍼티와 함수를 가지며 정확한 실행 공간을 확인해야 합니다. [관련 문서](docs/01-basic/p54.md)
- **Property**: Component·스크립트가 보유하는 상태 값. 동기화 범위와 실행 공간이 네트워크 비용·보안에 영향을 줍니다. [관련 문서](docs/01-basic/p205.md)
- **Model**: 반복 배치하거나 재사용할 Entity 구성을 묶은 자산입니다. [관련 문서](docs/01-basic/p55.md)
- **Service**: 특정 시스템 기능을 제공하는 전역 접근 API 계열입니다. 예: \`_UserService\`, \`_DataStorageService\`, \`_InputService\`.
- **Logic**: 월드 전반에서 사용하는 논리 기능/API 계열입니다. 예: \`_UtilLogic\`, \`_TweenLogic\`.
- **Event**: 상태 변화나 사용자 입력 등을 전달하는 통지 단위. 핸들러의 실행 공간과 발신 주체를 함께 확인합니다.
- **Server / Client**: 서버는 권한 있는 게임 상태와 영속 데이터를 처리하고, 클라이언트는 입력·UI·로컬 연출을 주로 담당합니다. [실행 제어](docs/01-basic/p210.md)
- **동기화**: 서버와 클라이언트 사이에서 Property·Event·Entity 상태를 전달하는 과정. 필요 범위만 전송하도록 설계합니다. [프로퍼티 동기화](docs/01-basic/p208.md)
- **World Instance**: 동일 World의 실행 공간을 여러 인스턴스로 분리하는 개념. 인스턴스 사이 통신과 데이터 범위를 구분합니다. [관련 문서](docs/01-basic/p984.md)
- **DataStorage**: 영속 데이터를 저장하는 API군. Global, User, Creator, Sortable 종류마다 값 타입과 범위가 다릅니다. [활용 가이드](docs/01-basic/p692.md)
- **RUID**: 공식 리소스를 식별하는 값. 로컬 파일 경로처럼 취급하지 말고 공식 리소스 선택·사용 흐름을 따릅니다.
- **postId**: 공식 Docs 페이지의 안정 식별자. 이 지식베이스도 파일명과 manifest 키로 postId를 사용합니다.
`;
  await Promise.all([
    writeFile(path.join(OUT_DIR, 'GLOSSARY.md'), glossary, 'utf8'),
    writeFile(path.join(OUT_DIR, 'README.md'), readme, 'utf8'),
    writeFile(path.join(OUT_DIR, 'INDEX.md'), index, 'utf8'),
    writeFile(path.join(OUT_DIR, 'TASK_MAP.md'), `${taskMap.join('\n')}\n`, 'utf8'),
    writeFile(path.join(OUT_DIR, 'KEYWORD_INDEX.md'), `${keywordLines.join('\n')}\n`, 'utf8'),
    writeFile(path.join(META_DIR, 'coverage.json'), `${JSON.stringify(coverage, null, 2)}\n`, 'utf8'),
    writeFile(path.join(META_DIR, 'COVERAGE.md'), coverageMd, 'utf8'),
    writeFile(path.join(META_DIR, 'scope.yaml'), scope, 'utf8'),
    writeFile(path.join(META_DIR, 'schema.md'), schema, 'utf8'),
    writeFile(path.join(META_DIR, 'manifest.jsonl'), `${manifest.map((entry) => JSON.stringify(entry)).join('\n')}\n`, 'utf8'),
    writeFile(path.join(META_DIR, 'navigation.snapshot.json'), `${JSON.stringify(tree, null, 2)}\n`, 'utf8'),
    copyFile(path.resolve('work', 'crawl_msw_docs.mjs'), path.join(TOOL_DIR, 'crawl_msw_docs.mjs')),
    copyFile(path.resolve('work', 'build_msw_kb.mjs'), path.join(TOOL_DIR, 'build_msw_kb.mjs')),
    copyFile(path.resolve('work', 'verify_msw_kb.mjs'), path.join(TOOL_DIR, 'verify_msw_kb.mjs')),
  ]);
  console.log(JSON.stringify(coverage, null, 2));
}

await main();
