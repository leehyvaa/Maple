#!/usr/bin/env python3
"""Build a lossless, agent-oriented local mirror of the MSW API Reference.

Input is the already captured 578-page JSON corpus.  The generated Markdown keeps
the complete source-equivalent body, while small JSONL indexes let an agent open
only the category/symbol/member it needs.
"""

from __future__ import annotations

import hashlib
import html as html_std
import json
import os
import posixpath
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from lxml import html as lxml_html


ROOT = Path(__file__).resolve().parents[1]
RAW_ROOT = ROOT / 'work' / 'msw_api_reference_raw'
RAW_PAGES = RAW_ROOT / 'pages'
OUT = ROOT / 'outputs' / 'ApiReference'
DOCS_ROOT = ROOT / 'outputs' / 'MapleStoryWorldsOfficialDocs'
ASSET_MANIFEST = OUT / 'assets' / 'manifest.jsonl'

TABLE_RE = re.compile(r'<table\b[\s\S]*?</table>', re.I)
HEADING_RE = re.compile(r'^(#{1,6})\s+(.+?)\s*$', re.M)
CHILDLIST_RE = re.compile(r'\$\$childList\s*\r?\n\$\$', re.I)
HTTP_RE = re.compile(r'https?://[^\s<>"\']+', re.I)


def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def write_json(path: Path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def jsonl(path: Path, rows):
    write_text(path, ''.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n' for row in rows))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def clean_text(value: str) -> str:
    return re.sub(r'\s+', ' ', html_std.unescape(value or '')).strip()


def slug(value: str) -> str:
    value = unicodedata.normalize('NFKC', value or '').strip().lower()
    value = re.sub(r'[^0-9a-zA-Z가-힣._-]+', '-', value)
    value = re.sub(r'-+', '-', value).strip('-._')
    return value or 'item'


def anchor(value: str, ordinal: int) -> str:
    token = slug(value)[:80]
    digest = hashlib.sha1(value.encode('utf-8')).hexdigest()[:8]
    return f'member-{token}-{ordinal:04d}-{digest}'


def page_rel(page) -> str:
    nav = page['node'].get('navPath') or [page['node'].get('title') or f"p{page['id']}"]
    category = slug(nav[0])
    leaf = slug(page['node'].get('slug') or page['node'].get('title') or str(page['id']))
    return f"api/{category}/p{page['id']}--{leaf}.md"


def load_pages():
    pages = [read_json(p) for p in RAW_PAGES.glob('p*.json')]
    return sorted(pages, key=lambda p: (p['node'].get('order', 0), p['id']))


def load_jsonl_map(path: Path, key: str):
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            row = json.loads(line)
            out[row.get(key)] = row
    return out


def normalized_asset_url(value: str) -> str:
    value = html_std.unescape(value or '').strip()
    match = re.match(r'^(https?://.*?)(?=\{|\s+[\'\"]|$)', value, re.I)
    return (match.group(1) if match else value).replace('%7B', '{').split('{', 1)[0]


def route_key(value: str) -> str:
    parsed = urlparse(html_std.unescape(value))
    path = unquote(parsed.path).replace('\\', '/')
    hit = re.search(r'/apiReference(?:/|$)(.*)', path, re.I)
    return (hit.group(1).strip('/') if hit else '').casefold()


def relative_target(current_rel: str, target_rel: str) -> str:
    return posixpath.relpath(target_rel, posixpath.dirname(current_rel))


def extract_doc_id(url: str):
    parsed = urlparse(html_std.unescape(url))
    if '/docs' not in parsed.path.casefold():
        return None
    values = parse_qs(parsed.query).get('postId') or parse_qs(parsed.query).get('postid')
    try:
        return int(values[0]) if values else None
    except (TypeError, ValueError):
        return None


def replace_url_target(url: str, current_rel: str, api_routes, docs, assets):
    plain = html_std.unescape(url)
    lookup = re.sub(r'\{[^{}]*\}$', '', plain).strip()
    normalized = normalized_asset_url(lookup)
    asset = assets.get(normalized)
    if asset and asset.get('status') == 'downloaded' and asset.get('localFile'):
        return relative_target(current_rel, asset['localFile'])
    key = route_key(lookup)
    if key and key in api_routes:
        return relative_target(current_rel, api_routes[key])
    doc_id = extract_doc_id(lookup)
    if doc_id in docs and docs[doc_id].get('summaryFile'):
        target = 'MapleStoryWorldsOfficialDocs/' + docs[doc_id]['summaryFile']
        return relative_target('ApiReference/' + current_rel, target)
    return lookup


def rewrite_links(text: str, current_rel: str, api_routes, docs, assets):
    def html_attr(match):
        name, quote, value = match.group(1), match.group(2) or '', match.group(3)
        rewritten = replace_url_target(value, current_rel, api_routes, docs, assets)
        return f'{name}={quote}{rewritten}{quote}'

    # Run a quoted-value pass first: one official badge URL contains a space.
    text = re.sub(r'\b(href|src)\s*=\s*([\x22\x27])(.*?)\2', html_attr, text, flags=re.I)

    text = re.sub(r'\b(href|src)\s*=\s*([\"\']?)([^\s>\"\']+)\2', html_attr, text, flags=re.I)

    def markdown_target(match):
        prefix, value, suffix = match.group(1), match.group(2), match.group(3)
        return prefix + replace_url_target(value, current_rel, api_routes, docs, assets) + suffix

    return re.sub(r'(\]\()([^\s)]+)([^)]*\))', markdown_target, text)


def searchable_badge_alts(text: str) -> str:
    def replace_tag(match):
        tag = match.group(0)
        source = re.search(r'\bsrc\s*=\s*([\x22\x27])(.*?)\1', tag, re.I)
        if not source:
            return tag
        query = parse_qs(urlparse(html_std.unescape(source.group(2))).query)
        label = clean_text((query.get('label') or [''])[0])
        message = clean_text((query.get('message') or [''])[0])
        if not label and not message:
            return tag
        searchable = html_std.escape(':'.join(x for x in (label, message) if x), quote=True)
        replacement = f'alt=\x22{searchable}\x22'
        if re.search(r'\balt\s*=', tag, re.I):
            return re.sub(r'\balt\s*=\s*([\x22\x27]).*?\1', replacement, tag, count=1, flags=re.I)
        return tag[:-1] + ' ' + replacement + '>'

    return re.sub(r'<img\b[^>]*>', replace_tag, text, flags=re.I)


def headings_before(text: str, position: int):
    section = 'Overview'
    inherited = None
    for hit in HEADING_RE.finditer(text, 0, position):
        level, title = len(hit.group(1)), clean_text(hit.group(2)).rstrip(':')
        if level <= 4:
            section = title
            inherited = None
        if level >= 5:
            inherited_hit = re.match(r'inherited\s+from\s+(.+)', title, re.I)
            if inherited_hit:
                inherited = inherited_hit.group(1).strip()
    return section, inherited


def badges_in(node):
    badges = []
    for image in node.xpath('.//img'):
        src = html_std.unescape(image.get('src') or '')
        query = parse_qs(urlparse(src).query)
        message = (query.get('message') or [''])[0]
        label = (query.get('label') or [''])[0]
        badge = ':'.join(x for x in (clean_text(label), clean_text(message)) if x)
        if not badge:
            badge = clean_text(image.get('alt') or '')
        if badge and badge.lower() != 'custom' and badge not in badges:
            badges.append(badge)
    return badges


def info_type_badges(raw_info: str):
    if not raw_info.strip():
        return []
    try:
        parent = lxml_html.fragment_fromstring(raw_info, create_parent=True)
    except Exception:
        return []
    return badges_in(parent)


def parse_tables(page, page_path):
    raw = page.get('content', {}).get('content') or ''
    category = (page['node'].get('navPath') or [''])[0]
    members = []
    ordinal = 0
    for table_no, match in enumerate(TABLE_RE.finditer(raw), 1):
        section, inherited = headings_before(raw, match.start())
        try:
            table = lxml_html.fromstring(match.group(0))
        except Exception:
            continue
        header_cells = table.xpath('./thead/tr[1]/*[self::th or self::td]')
        headers = [clean_text(cell.text_content()) for cell in header_cells]
        body_rows = table.xpath('./tbody/tr') or table.xpath('./tr[position()>1]')

        # Table shape, not category, determines row semantics. Enum/Log value
        # lists have multiple header columns; ordinary operator/method tables
        # (including Enum CastFrom) have one signature th plus description rows.
        multirow = len(headers) > 1
        if multirow:
            for row_no, tr in enumerate(body_rows, 1):
                cells = tr.xpath('./th|./td')
                values = [clean_text(cell.text_content()) for cell in cells]
                if not any(values):
                    continue
                ordinal += 1
                mapping = {headers[i] if i < len(headers) and headers[i] else f'column{i+1}': value
                           for i, value in enumerate(values)}
                signature = values[0]
                if category == 'Log Messages' and len(values) > 1:
                    signature = f'{values[0]} {values[1]}'.strip()
                description = values[-1] if len(values) > 1 else ''
                members.append({
                    'pageId': page['id'], 'symbol': page['node']['title'], 'category': category,
                    'page': page_path, 'table': table_no, 'row': row_no, 'section': section,
                    'inheritedFrom': inherited, 'signature': signature, 'description': description,
                    'badges': badges_in(tr), 'columns': mapping, 'anchor': anchor(signature, ordinal),
                })
            continue

        signature_node = header_cells[0] if header_cells else None
        signature = clean_text(signature_node.text_content()) if signature_node is not None else ''
        descriptions = []
        badges = badges_in(signature_node) if signature_node is not None else []
        for tr in body_rows:
            cells = tr.xpath('./td|./th')
            if cells:
                descriptions.append(clean_text(' '.join(cell.text_content() for cell in cells)))
                for badge in badges_in(tr):
                    if badge not in badges:
                        badges.append(badge)
        if signature or descriptions:
            ordinal += 1
            members.append({
                'pageId': page['id'], 'symbol': page['node']['title'], 'category': category,
                'page': page_path, 'table': table_no, 'row': 1, 'section': section,
                'inheritedFrom': inherited, 'signature': signature or f'table-{table_no}',
                'description': ' '.join(x for x in descriptions if x), 'badges': badges,
                'columns': {}, 'anchor': anchor(signature or f'table-{table_no}', ordinal),
            })
    return members


def child_list(page, children_by_parent, paths):
    children = sorted(children_by_parent.get(page['id'], []), key=lambda p: (p['node'].get('order', 0), p['id']))
    if not children:
        return '_하위 API 항목이 없습니다._'
    current = paths[page['id']]
    return '\n'.join(f"- [{child['node']['title']}]({relative_target(current, paths[child['id']])})"
                     for child in children)


def first_description(raw: str) -> str:
    prefix = raw.split('<table', 1)[0]
    prefix = re.sub(r'\[comment\]:.*', '', prefix)
    prefix = re.sub(r'<[^>]+>', ' ', prefix)
    lines = [clean_text(x) for x in prefix.splitlines()]
    return next((x for x in lines if x and not x.startswith('#') and '$API_' not in x), '')


def build_page(page, paths, api_routes, docs, assets, children_by_parent, members):
    current = paths[page['id']]
    node = page['node']
    raw_info = page.get('content', {}).get('info') or ''
    raw_content = page.get('content', {}).get('content') or ''
    type_badges = info_type_badges(raw_info)
    transformed_info = rewrite_links(searchable_badge_alts(raw_info), current, api_routes, docs, assets)
    transformed = rewrite_links(searchable_badge_alts(raw_content), current, api_routes, docs, assets)
    transformed = CHILDLIST_RE.sub(lambda _: child_list(page, children_by_parent, paths), transformed)
    nav = node.get('navPath') or [node.get('title')]
    inherited = sorted({m['inheritedFrom'] for m in members if m.get('inheritedFrom')})
    sections = Counter(m['section'] for m in members)
    badges = Counter(b for m in members for b in m['badges'])
    facts = [
        f"- 심볼: `{node.get('title', '')}`",
        f"- 분류: `{' / '.join(nav)}`",
        f"- 페이지 ID: `{page['id']}`",
        f"- 멤버 행: `{len(members)}`",
        f"- 원문 HTML 표: `{len(TABLE_RE.findall(raw_content))}`",
    ]
    if type_badges:
        facts.append('- 타입 배지: ' + ', '.join('`{}`'.format(item) for item in type_badges))
    if inherited:
        facts.append('- 상속 출처: ' + ', '.join(f'`{x}`' for x in inherited))
    if sections:
        facts.append('- 섹션별 멤버: ' + ', '.join(f'`{k}` {v}' for k, v in sections.items()))
    if badges:
        facts.append('- 배지: ' + ', '.join(f'`{k}` {v}' for k, v in badges.items()))

    lookup = []
    for member in members:
        extra_columns = [
            '- {}: {}'.format(name, value)
            for name, value in member.get('columns', {}).items()
            if value and value not in {member['signature'], member['description']}
        ]
        lookup.extend([
            f"<a id=\"{member['anchor']}\"></a>",
            f"### `{member['signature'].replace('`', chr(39))}`",
            f"- 종류: `{member['section']}`" + (f" · 상속: `{member['inheritedFrom']}`" if member.get('inheritedFrom') else ''),
            ('- 배지: ' + ', '.join(f"`{x}`" for x in member['badges'])) if member['badges'] else '- 배지: 없음',
            f"- 설명: {member['description'] or '_원문 설명 없음_'}",
            *extra_columns,
            '',
        ])
    if not lookup:
        lookup = ['_추출된 멤버 표가 없습니다. 아래 전체 원문을 확인하세요._', '']

    raw_json_rel = f"_source/api/p{page['id']}.json"
    raw_content_rel = f"_source/pages/p{page['id']}.md"
    raw_info_rel = f"_source/info/p{page['id']}.html"
    source_links = [
        f"[원본 API JSON]({relative_target(current, raw_json_rel)})",
        f"[원본 content]({relative_target(current, raw_content_rel)})",
        f"[원본 info]({relative_target(current, raw_info_rel)})",
        f"[공식 페이지]({node.get('sourceUrl', '')})",
    ]
    frontmatter = [
        '---',
        'id: {}'.format(page['id']),
        'category: ' + json.dumps(nav[0], ensure_ascii=False),
        'source: ' + json.dumps(node.get('sourceUrl', ''), ensure_ascii=False),
        f'content_sha256: {sha256_text(raw_content)}',
        f'info_sha256: {sha256_text(raw_info)}',
        f'member_rows: {len(members)}',
        f'html_tables: {len(TABLE_RE.findall(raw_content))}',
        'type_badges: ' + json.dumps(type_badges, ensure_ascii=False),
        'full_official_content: true',
        '---',
        '',
    ]
    return '\n'.join([
        *frontmatter,
        f"# {node.get('title', '')}", '',
        '> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.', '',
        '## 빠른 심볼 사실', '', *facts, '',
        '## 소스', '', ' · '.join(source_links), '',
        '## 멤버 빠른 찾기', '', *lookup,
        '<!-- OFFICIAL_CONTENT_START postId={} -->'.format(page['id']), '',
        '<!-- OFFICIAL_INFO_START -->', transformed_info, '<!-- OFFICIAL_INFO_END -->', '',
        transformed, '',
        '<!-- OFFICIAL_CONTENT_END postId={} -->'.format(page['id']), '',
    ])


def make_indexes(pages, paths, all_members, symbols, inheritances, aliases):
    by_category = defaultdict(list)
    for symbol in symbols:
        by_category[symbol['category']].append(symbol)
    page_by_id = {page['id']: page for page in pages}
    category_order = {}
    for page in pages:
        nav = page['node'].get('navPath') or []
        if len(nav) == 1:
            category_order[nav[0]] = page['node'].get('order', 0)
    category_lines = ['# Category Index', '', '필요한 범주만 열고, 그 안에서 대상 심볼 파일로 이동하세요.', '']
    for category in sorted(by_category, key=lambda item: (category_order.get(item, 999999), item.casefold())):
        category_lines += [f'## {category}', '']
        ordered = sorted(by_category[category], key=lambda item: (
            len(item.get('navPath', [])) > 1,
            page_by_id[item['id']]['node'].get('order', 0),
            item['id'],
        ))
        for s in ordered:
            category_lines.append(f"- [`{s['title']}`]({s['page']}) — ID {s['id']}, 멤버 {s['memberCount']}")
        category_lines.append('')
    write_text(OUT / 'CATEGORY_INDEX.md', '\n'.join(category_lines))

    symbol_lines = ['# Symbol Index', '', '정확한 타입/서비스/이벤트 이름을 알 때 사용합니다.', '']
    for s in sorted(symbols, key=lambda x: (x['title'].casefold(), x['id'])):
        symbol_lines.append(f"- [`{s['title']}`]({s['page']}) · {s['category']} · {s['memberCount']} members")
    ordered_symbols = sorted(symbols, key=lambda x: (x['title'].casefold(), x['id']))
    for index, item in enumerate(ordered_symbols, start=4):
        if item['typeBadges']:
            symbol_lines[index] += ' · type ' + ', '.join('`{}`'.format(badge) for badge in item['typeBadges'])
    symbol_lines += ['', '## Runtime aliases', '']
    for item in aliases:
        symbol_lines.append('- [`{}`]({}) -> `{}` ({})'.format(
            item['alias'], item['page'], item['symbol'], item['category']))
    write_text(OUT / 'SYMBOL_INDEX.md', '\n'.join(symbol_lines) + '\n')

    member_lines = ['# Member Index', '', '서명 또는 로그 ID를 검색한 뒤 해당 앵커만 여세요.', '']
    for m in sorted(all_members, key=lambda x: (x['signature'].casefold(), x['pageId'], x['table'], x['row'])):
        member_lines.append(f"- [`{m['signature'].replace('`', chr(39))}`]({m['page']}#{m['anchor']}) · `{m['symbol']}` / {m['section']}")
    write_text(OUT / 'MEMBER_INDEX.md', '\n'.join(member_lines) + '\n')

    inheritance_lines = ['# Inheritance Index', '', '상속된 멤버의 원 선언 타입을 기준으로 탐색합니다.', '']
    grouped = defaultdict(list)
    for row in inheritances:
        grouped[row['base']].append(row)
    for base in sorted(grouped, key=str.casefold):
        inheritance_lines += [f'## {base}', '']
        for row in grouped[base]:
            inheritance_lines.append(f"- [`{row['symbol']}`]({row['page']}) — {row['memberCount']} inherited rows")
        inheritance_lines.append('')
    write_text(OUT / 'INHERITANCE_INDEX.md', '\n'.join(inheritance_lines))

    task_map = '''# Task Map

API 자료 전체를 한꺼번에 읽지 마세요. 작업 질문에서 가장 좁은 진입점을 고릅니다.

| 필요한 정보 | 첫 진입점 | 다음 동선 |
|---|---|---|
| 정확한 심볼 이름을 앎 | [SYMBOL_INDEX.md](SYMBOL_INDEX.md) | 해당 `api/.../p<ID>--slug.md`의 빠른 사실과 필요한 멤버 앵커 |
| 메서드·프로퍼티·이벤트·로그 ID | [MEMBER_INDEX.md](MEMBER_INDEX.md) | 일치하는 앵커 → 같은 파일의 전체 원문 |
| Component/Event/Service 등 범주 탐색 | [CATEGORY_INDEX.md](CATEGORY_INDEX.md) | 범주 안의 심볼 하나 |
| 상속 API의 출처 확인 | [INHERITANCE_INDEX.md](INHERITANCE_INDEX.md) | base type → 파생 심볼 원문 |
| 기계적 검색·도구 처리 | `_meta/members.jsonl`, `_meta/symbols.jsonl` | page/anchor 필드로 파일 하나만 열기 |

공식 사이트는 로컬 캡처 이후 변경 여부를 확인하거나, 로컬 원문으로 해결되지 않는 경우에만 엽니다.
'''
    starts = [
        ('유저', 'UserService'), ('저장', 'DataStorageService'), ('입력', 'InputService'),
        ('UI', 'UILogic'), ('물리', 'PhysicsSimulatorComponent'), ('카메라', 'CameraService'),
        ('사운드', 'SoundService'), ('룸', 'RoomService'), ('HTTP', 'HttpService'),
        ('엔티티', 'Entity'), ('맵', 'MapComponent'), ('로컬라이징', 'LocalizationService'),
        ('타이머', 'TimerService'),
    ]
    by_title = {item['title']: item for item in symbols}
    task_map += '\n## 주제별 시작 심볼\n\n'
    for topic, title in starts:
        item = by_title[title]
        task_map += '- {}: [`{}`]({})\n'.format(topic, title, item['page'])
    write_text(OUT / 'TASK_MAP.md', task_map)


def main():
    pages = load_pages()
    if len(pages) != 578:
        raise SystemExit(f'expected 578 raw pages, got {len(pages)}')
    raw_manifest = load_jsonl_map(RAW_ROOT / 'manifest.jsonl', 'id')
    paths = {p['id']: page_rel(p) for p in pages}
    api_routes = {}
    for page in pages:
        route = '/'.join(page['node'].get('urlPath') or [])
        if route:
            api_routes[route.casefold()] = paths[page['id']]
        source_key = route_key(page['node'].get('sourceUrl') or '')
        if source_key:
            api_routes[source_key] = paths[page['id']]
    docs = load_jsonl_map(DOCS_ROOT / '_meta' / 'manifest.jsonl', 'id')
    assets = load_jsonl_map(ASSET_MANIFEST, 'url')
    children_by_parent = defaultdict(list)
    for page in pages:
        children_by_parent[page.get('parentId')].append(page)

    # Preserve the already downloaded assets while replacing generated text.
    for child in list(OUT.iterdir()) if OUT.exists() else []:
        if child.name != 'assets':
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    OUT.mkdir(parents=True, exist_ok=True)

    all_members = []
    page_members = {}
    for page in pages:
        members = parse_tables(page, paths[page['id']])
        page_members[page['id']] = members
        all_members.extend(members)

    symbols = []
    manifest = []
    for page in pages:
        pid = page['id']
        raw_meta = raw_manifest.get(pid, {})
        raw_path = RAW_PAGES / f'p{pid}.json'
        raw_info = page.get('content', {}).get('info') or ''
        raw_content = page.get('content', {}).get('content') or ''
        out_text = build_page(page, paths, api_routes, docs, assets, children_by_parent, page_members[pid])
        write_text(OUT / paths[pid], out_text)
        (OUT / '_source' / 'api').mkdir(parents=True, exist_ok=True)
        shutil.copyfile(raw_path, OUT / '_source' / 'api' / f'p{pid}.json')
        write_text(OUT / '_source' / 'pages' / f'p{pid}.md', raw_content)
        write_text(OUT / '_source' / 'info' / f'p{pid}.html', raw_info)
        nav = page['node'].get('navPath') or [page['node']['title']]
        symbol = {
            'id': pid, 'title': page['node']['title'], 'category': nav[0], 'navPath': nav,
            'page': paths[pid], 'sourceUrl': page['node'].get('sourceUrl'),
            'description': first_description(raw_content), 'memberCount': len(page_members[pid]),
            'tableCount': len(TABLE_RE.findall(raw_content)), 'hasChildren': bool(children_by_parent.get(pid)),
            'typeBadges': info_type_badges(raw_info),
        }
        symbols.append(symbol)
        manifest.append({
            **symbol, 'rawApiFile': f'_source/api/p{pid}.json',
            'parentId': raw_meta.get('parentId', page.get('parentId')),
            'slug': raw_meta.get('slug', page['node'].get('slug')),
            'urlPath': raw_meta.get('urlPath', page['node'].get('urlPath')),
            'depth': raw_meta.get('depth', page['node'].get('depth')),
            'order': raw_meta.get('order', page['node'].get('order')),
            'isFolder': raw_meta.get('isFolder', bool(children_by_parent.get(pid))),
            'contentId': raw_meta.get('contentId', page.get('content', {}).get('id')),
            'createdAtEpochMs': raw_meta.get('createdAtEpochMs'),
            'modifiedAtEpochMs': raw_meta.get('modifiedAtEpochMs'),
            'effectiveUpdatedAtEpochMs': raw_meta.get('effectiveUpdatedAtEpochMs'),
            'capturedAt': raw_meta.get('capturedAt', page.get('capturedAt')),
            'rawContentFile': f'_source/pages/p{pid}.md', 'rawInfoFile': f'_source/info/p{pid}.html',
            'rawContentChars': len(raw_content), 'rawInfoChars': len(raw_info),
            'rawContentSha256': sha256_text(raw_content), 'rawInfoSha256': sha256_text(raw_info),
            'fullContentMarker': True,
        })

    aliases = [
        {
            'alias': '_' + item['title'], 'symbol': item['title'], 'id': item['id'],
            'category': item['category'], 'page': item['page'],
        }
        for item in symbols
        if item['category'] in {'Services', 'Logics'} and len(item.get('navPath', [])) > 1
    ]
    aliases.sort(key=lambda item: item['alias'].casefold())
    inheritance_counter = Counter((m['symbol'], m['page'], m['inheritedFrom']) for m in all_members if m.get('inheritedFrom'))
    inheritances = [
        {'symbol': symbol, 'page': page, 'base': base, 'memberCount': count}
        for (symbol, page, base), count in sorted(inheritance_counter.items())
    ]
    jsonl(OUT / '_meta' / 'manifest.jsonl', manifest)
    jsonl(OUT / '_meta' / 'symbols.jsonl', symbols)
    jsonl(OUT / '_meta' / 'members.jsonl', all_members)
    jsonl(OUT / '_meta' / 'inheritance.jsonl', inheritances)
    jsonl(OUT / '_meta' / 'aliases.jsonl', aliases)
    make_indexes(pages, paths, all_members, symbols, inheritances, aliases)

    tool_sources = [
        ROOT / 'work' / 'crawl_msw_api_reference.mjs',
        ROOT / 'work' / 'mirror_msw_api_reference_assets.mjs',
        ROOT / 'work' / 'build_msw_api_reference_fast.py',
        ROOT / 'work' / 'verify_msw_api_reference.py',
    ]
    (OUT / '_meta' / 'tools').mkdir(parents=True, exist_ok=True)
    for tool in tool_sources:
        if not tool.exists():
            raise SystemExit('missing reproducibility tool: ' + str(tool))
        shutil.copyfile(tool, OUT / '_meta' / 'tools' / tool.name)

    categories = Counter(s['category'] for s in symbols)
    coverage = {
        'ok': True, 'capturedAt': read_json(RAW_ROOT / 'stats.json').get('capturedAt'),
        'pages': len(pages), 'generatedPages': len(list((OUT / 'api').glob('*/*.md'))),
        'sourceApiJson': len(list((OUT / '_source' / 'api').glob('p*.json'))),
        'sourceContent': len(list((OUT / '_source' / 'pages').glob('p*.md'))),
        'sourceInfo': len(list((OUT / '_source' / 'info').glob('p*.html'))),
        'htmlTables': sum(s['tableCount'] for s in symbols), 'memberRows': len(all_members),
        'symbols': len(symbols), 'inheritanceEdges': len(inheritances), 'categories': dict(categories),
        'assetManifestEntries': len(assets),
        'typeBadgePages': sum(1 for item in symbols if item['typeBadges']),
        'typeBadgeOccurrences': sum(len(item['typeBadges']) for item in symbols),
    }
    expected_tables = 5257
    coverage['ok'] = all([
        coverage['generatedPages'] == 578, coverage['sourceApiJson'] == 578,
        coverage['sourceContent'] == 578, coverage['sourceInfo'] == 578,
        coverage['htmlTables'] == expected_tables,
    ])
    write_json(OUT / '_meta' / 'coverage.json', coverage)
    readme = f'''# MapleStory Worlds API Reference — Local Agent Mirror

공식 한국어 API Reference의 578개 탭을 로컬에 보존한 에이전트용 미러입니다. 각 심볼 파일에는 빠른 사실, 안정적인 멤버 앵커, 그리고 링크/자산만 로컬화한 원문 전체가 있습니다. 원본 문자열은 `_source/`의 API JSON·content·info 3종에서 확인할 수 있습니다.

캡처 시각: `{coverage['capturedAt']}`. 정확한 심볼·개념 검색은 `_meta/symbols.jsonl`, 메서드·프로퍼티·로그 ID 검색은 `_meta/members.jsonl`에서 시작한 뒤 `page`/`anchor` 대상 하나만 엽니다.

## 에이전트 탐색 순서

1. [TASK_MAP.md](TASK_MAP.md)에서 질문 유형에 맞는 인덱스를 고릅니다.
2. 한 개의 심볼 또는 멤버 앵커만 엽니다.
3. 구현 세부사항은 같은 파일의 `OFFICIAL_CONTENT_START` 구간을 확인합니다.
4. 공식 사이트는 캡처 이후 변경 확인이 필요할 때만 사용합니다.

## 범위와 검증

- 문서: {coverage['generatedPages']}/578
- 원본 3종: API JSON {coverage['sourceApiJson']}, content {coverage['sourceContent']}, info {coverage['sourceInfo']}
- HTML 표: {coverage['htmlTables']}/{expected_tables}
- 추출 멤버 행: {coverage['memberRows']}
- 로컬 자산 매니페스트: {coverage['assetManifestEntries']}

세부 수치는 [`_meta/coverage.json`](_meta/coverage.json), 전체 페이지 목록은 [`_meta/manifest.jsonl`](_meta/manifest.jsonl)에 있습니다. 이 폴더에는 별도의 `AGENTS.md`를 두지 않습니다.
'''
    write_text(OUT / 'README.md', readme)
    if not coverage['ok']:
        print(json.dumps(coverage, ensure_ascii=False, indent=2), file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps(coverage, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
