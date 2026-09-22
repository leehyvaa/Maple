"""Check original worktree hashes without restoring or rewriting any source file."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
ROOT = FOLDER.parents[4]
baseline = json.loads((FOLDER / 'baseline.json').read_text(encoding='utf-8'))
allowed = {
    'tools/msw/tests/test_catalog.json',
    'tools/msw/tests/README.md',
    'Docs/Architecture_Guide.md',
    'Docs/GDD_Appendices/16_UI_Implementation_Spec.md',
}
changed = []
unchanged = 0
for entry in baseline['entries']:
    if not entry['sha256']:
        continue
    path = ROOT / entry['path']
    actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    if actual == entry['sha256']:
        unchanged += 1
    else:
        changed.append(entry['path'])

expected = {entry['path']: entry['sha256'] for entry in baseline['entries']}
restored = {}
for name in sorted(allowed):
    # Existing files contain mixed CRLF/LF. Preserve those bytes while removing our additions.
    text = (ROOT / name).read_bytes().decode('utf-8')
    if name.endswith('test_catalog.json'):
        text, count = re.subn(
            r'    \{\n      "file": "tools/msw/tests/storage/operator_audit_grouping_regression\.py",\n.*?    \},\n',
            '', text, count=1, flags=re.S)
    elif name.endswith('tests/README.md'):
        text, count = re.subn(
            r'^\| \[operator_audit_grouping_regression\.py\].*\n',
            '', text, count=1, flags=re.M)
    elif name == 'Docs/Architecture_Guide.md':
        text, count = re.subn(
            r'^.*`OperatorAccountAuditStorageLogic\.List`.*\n\n',
            '', text, count=1, flags=re.M)
    else:
        old = '- 감사 이력의 검색은 작업 ID 정확 검색이며 계정명·숫자 범위 필터와 혼용하지 않는다. 이미 읽은 감사 배치의 이전/다음은 받은 행을 재사용하고 소진한 서버 커서를 다시 보내지 않는다.'
        text, count = re.subn(
            r'^- 감사 이력의 검색은 작업 ID 정확 검색이며.*$',
            old, text, count=1, flags=re.M)
    assert count == 1, (name, count)
    restored[name] = hashlib.sha256(text.encode('utf-8')).hexdigest() == expected[name]

head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
staged = subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode
result = {
    'preexistingHashedFilesUnchanged': unchanged,
    'preexistingFilesChanged': changed,
    'unexpectedPreexistingChanges': [name for name in changed if name not in allowed],
    'metadataBaselineRestoredAfterRemovingOurAdditions': restored,
    'headUnchanged': head == baseline['head'],
    'stagedDiffEmpty': staged == 0,
    'indexBytesUnchanged': hashlib.sha256((ROOT / '.git/index').read_bytes()).hexdigest()
    == baseline['indexSha256'],
}
with (FOLDER / 'preservation-check-final.json').open('x', encoding='utf-8') as output:
    json.dump(result, output, ensure_ascii=True, indent=2)
print(json.dumps(result, ensure_ascii=True, indent=2))
assert not result['unexpectedPreexistingChanges']
assert all(restored.values())
assert result['headUnchanged'] and result['stagedDiffEmpty']
