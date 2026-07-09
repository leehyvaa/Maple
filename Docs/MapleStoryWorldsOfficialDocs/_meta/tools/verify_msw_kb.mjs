import { access, readFile, readdir } from 'node:fs/promises';
import path from 'node:path';

const root = path.resolve(process.argv[2] ?? path.join('outputs', 'MapleStoryWorldsOfficialDocs'));
const manifestPath = path.join(root, '_meta', 'manifest.jsonl');
const requiredSections = [
  '## 한눈에 보기',
  '## 원문 구조',
  '## 정확한 레퍼런스 표',
  '## 관련 API·식별자',
  '## 핵심 레퍼런스 코드',
  '## 주의사항·제한',
  '## 공식 Tip·주의·참고',
  '## 공식 첨부 파일',
  '## 관련 문서',
  '## 출처와 확인 상태',
];

async function allFiles(directory) {
  const entries = await readdir(directory, { withFileTypes: true });
  const output = [];
  for (const entry of entries) {
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) output.push(...await allFiles(full));
    else output.push(full);
  }
  return output;
}

const manifest = (await readFile(manifestPath, 'utf8')).trim().split(/\r?\n/).filter(Boolean).map(JSON.parse);
const ids = new Set();
const failures = [];
let checkedLinks = 0;
let verifiedCodeBlocks = 0;
let verifiedTableBlocks = 0;
let verifiedAdmonitionBlocks = 0;
let verifiedAttachments = 0;

for (const entry of manifest) {
  if (ids.has(entry.id)) failures.push(`duplicate id ${entry.id}`);
  ids.add(entry.id);
  const file = path.join(root, ...entry.summaryFile.split('/'));
  let markdown;
  try {
    markdown = await readFile(file, 'utf8');
  } catch {
    failures.push(`missing summary ${entry.summaryFile}`);
    continue;
  }
  if (!markdown.includes(`source_post_id: ${entry.id}`)) failures.push(`frontmatter mismatch ${entry.id}`);
  for (const section of requiredSections) {
    if (!markdown.includes(section)) failures.push(`missing section ${entry.id}: ${section}`);
  }
  const localCodeBlocks = [...markdown.matchAll(/```[^\r\n]*\r?\n[\s\S]*?```/g)].length;
  verifiedCodeBlocks += localCodeBlocks;
  if (entry.sourceCodeBlocks !== entry.preservedCodeBlocks) {
    failures.push(`manifest code loss ${entry.id}: ${entry.sourceCodeBlocks} != ${entry.preservedCodeBlocks}`);
  }
  if (localCodeBlocks !== entry.preservedCodeBlocks) {
    failures.push(`summary code mismatch ${entry.id}: ${localCodeBlocks} != ${entry.preservedCodeBlocks}`);
  }
  const localTableBlocks = [...markdown.matchAll(/^### 표 \d+ —/gm)].length;
  const localAdmonitionBlocks = [...markdown.matchAll(/^### 안내 \d+ —/gm)].length;
  const localAttachments = [...markdown.matchAll(/^- 첨부 \d+:/gm)].length;
  verifiedTableBlocks += localTableBlocks;
  verifiedAdmonitionBlocks += localAdmonitionBlocks;
  verifiedAttachments += localAttachments;
  if (entry.sourceTableBlocks !== entry.preservedTableBlocks || localTableBlocks !== entry.preservedTableBlocks) {
    failures.push(`table loss ${entry.id}: ${entry.sourceTableBlocks}/${entry.preservedTableBlocks}/${localTableBlocks}`);
  }
  if (entry.sourceAdmonitionBlocks !== entry.preservedAdmonitionBlocks || localAdmonitionBlocks !== entry.preservedAdmonitionBlocks) {
    failures.push(`admonition loss ${entry.id}: ${entry.sourceAdmonitionBlocks}/${entry.preservedAdmonitionBlocks}/${localAdmonitionBlocks}`);
  }
  if (entry.sourceAttachments !== entry.preservedAttachments || localAttachments !== entry.preservedAttachments) {
    failures.push(`attachment loss ${entry.id}: ${entry.sourceAttachments}/${entry.preservedAttachments}/${localAttachments}`);
  }
  for (const match of markdown.matchAll(/\[[^\]]*\]\(([^)]+\.md)\)/g)) {
    const target = match[1];
    if (/^https?:/i.test(target)) continue;
    checkedLinks += 1;
    const resolved = path.resolve(path.dirname(file), target);
    try {
      await access(resolved);
    } catch {
      failures.push(`broken link ${entry.id}: ${target}`);
    }
  }
}

const docsFiles = (await allFiles(path.join(root, 'docs'))).filter((file) => file.endsWith('.md'));
if (docsFiles.length !== manifest.length) failures.push(`docs file count ${docsFiles.length} != manifest ${manifest.length}`);
const supportFiles = (await allFiles(root)).filter((file) => file.endsWith('.md') && !file.startsWith(path.join(root, 'docs')));
let checkedSupportLinks = 0;
for (const file of supportFiles) {
  const markdown = await readFile(file, 'utf8');
  for (const match of markdown.matchAll(/\[[^\]]*\]\(([^)]+\.md(?:#[^)]*)?)\)/g)) {
    const target = match[1];
    if (/^https?:/i.test(target)) continue;
    checkedSupportLinks += 1;
    const resolved = path.resolve(path.dirname(file), target.split('#')[0]);
    try {
      await access(resolved);
    } catch {
      failures.push(`broken support link ${path.relative(root, file)}: ${target}`);
    }
  }
}

const result = {
  ok: failures.length === 0,
  manifestEntries: manifest.length,
  uniqueIds: ids.size,
  summaryFiles: docsFiles.length,
  checkedLocalLinks: checkedLinks,
  checkedSupportLinks,
  verifiedCodeBlocks,
  verifiedTableBlocks,
  verifiedAdmonitionBlocks,
  verifiedAttachments,
  failureCount: failures.length,
  failures: failures.slice(0, 100),
};
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
