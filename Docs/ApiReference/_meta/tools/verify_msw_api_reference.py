#!/usr/bin/env python3
"""Independent integrity verifier for the local MapleStory Worlds API mirror.

The verifier intentionally reads the captured API snapshot again; it does not
trust counts emitted by the builder.  It prints one JSON object and exits 0 only
when every required invariant passes.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import parse_qs, unquote, urlparse


DEFAULT_ROOT = Path("outputs/ApiReference")
DEFAULT_RAW = Path("work/msw_api_reference_raw")
EXPECTED_PAGES = 578
EXPECTED_ASSETS = 25
EXPECTED_ASSET_OCCURRENCES = 3478

# Verification derives all other expected counts from the captured raw snapshot.


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    return sha256_bytes(value.encode("utf-8"))


def canon(value: object) -> str:
    text = unicodedata.normalize("NFC", str(value or "")).replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip(" \t") for line in text.split("\n")).strip("\n")


def words(value: object) -> str:
    return re.sub(r"\s+", " ", unescape(str(value or ""))).strip()


def norm_hash(value: object) -> str | None:
    text = str(value or "").strip().lower()
    if text.startswith("sha256:"):
        text = text[7:]
    return text if re.fullmatch(r"[0-9a-f]{64}", text) else None


def read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except Exception as exc:
            raise ValueError(f"invalid JSONL {path}:{line_no}: {exc}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"non-object JSONL row {path}:{line_no}")
        rows.append(row)
    return rows


class Failures:
    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.count = 0
        self.by_category: Counter[str] = Counter()
        self.items: list[dict[str, str]] = []

    def add(self, category: str, detail: str) -> None:
        self.count += 1
        self.by_category[category] += 1
        if len(self.items) < self.limit:
            self.items.append({"category": category, "detail": detail})


class HTMLFacts(HTMLParser):
    """Collect links, images, tables/cells/rows, visible text, and anchors."""

    BREAK_TAGS = {"br", "p", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.images: list[dict[str, str]] = []
        self.anchors: set[str] = set()
        self.visible: list[str] = []
        self.tables: list[dict] = []
        self._table: dict | None = None
        self._table_depth = 0
        self._row: list[dict] | None = None
        self._cell: dict | None = None
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        at = {str(k).lower(): str(v or "") for k, v in attrs}
        if tag in {"script", "style"}:
            self._skip += 1
        if "id" in at:
            self.anchors.add(at["id"])
        if tag == "a" and at.get("href"):
            self.links.append(at["href"])
        if tag == "img" and at.get("src"):
            image = {"src": at["src"], "alt": at.get("alt", ""), "title": at.get("title", "")}
            self.images.append(image)
            if self._cell is not None:
                self._cell.setdefault('images', []).append(image)
        if tag == "table":
            if self._table is None:
                self._table = {"text": [], "rows": []}
                self._table_depth = 1
            else:
                self._table_depth += 1
        if self._table is not None:
            if tag == "tr" and self._row is None:
                self._row = []
            if tag in {"th", "td"} and self._cell is None:
                self._cell = {"tag": tag, "text": [], "images": []}
            if tag in self.BREAK_TAGS:
                self._table["text"].append(" ")
        if tag in self.BREAK_TAGS:
            self.visible.append(" ")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in {"img", "br", "hr", "meta", "link", "input"}:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style"} and self._skip:
            self._skip -= 1
        if self._table is not None and tag in {"th", "td"} and self._cell is not None:
            self._cell["text"] = words("".join(self._cell["text"]))
            if self._row is not None:
                self._row.append(self._cell)
            self._cell = None
        if self._table is not None and tag == "tr" and self._row is not None:
            if self._row:
                self._table["rows"].append(self._row)
            self._row = None
        if tag == "table" and self._table is not None:
            self._table_depth -= 1
            if self._table_depth == 0:
                self._table["text"] = words("".join(self._table["text"]))
                self.tables.append(self._table)
                self._table = None

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        self.visible.append(data)
        if self._table is not None:
            self._table["text"].append(data)
        if self._cell is not None:
            self._cell["text"].append(data)


FENCE_RE = re.compile(r"(?ms)(`{3,}|~{3,})([^\n`]*)\n(.*?)(?:\n)?\1")


def fenced_code(markdown: str) -> list[tuple[str, str]]:
    return [(canon(m.group(2).strip()), canon(m.group(3))) for m in FENCE_RE.finditer(markdown)]


def strip_fences(markdown: str) -> str:
    return FENCE_RE.sub(" ", markdown)


def headings(markdown: str) -> list[tuple[int, str]]:
    result = []
    for line in strip_fences(markdown).splitlines():
        m = re.match(r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", line)
        if m:
            result.append((len(m.group(1)), canon(replace_markdown_links(m.group(2)))))
    return result


def inline_code(markdown: str) -> list[str]:
    return [canon(m.group(1)) for m in re.finditer(r"(?<!`)`([^`\r\n]+)`(?!`)", strip_fences(markdown))]


def html_facts(markdown: str) -> HTMLFacts:
    parser = HTMLFacts()
    parser.feed(markdown)
    parser.close()
    return parser


def markdown_links(markdown: str) -> list[dict[str, object]]:
    """Balanced Markdown link parser (also returns images and optional title)."""
    out = []
    i = 0
    while i < len(markdown):
        image = markdown.startswith("![", i)
        opening = i + 1 if image else i
        if opening >= len(markdown) or markdown[opening] != "[":
            i += 1
            continue
        depth, j = 1, opening + 1
        while j < len(markdown) and depth:
            if markdown[j] == "\\":
                j += 2
                continue
            depth += (markdown[j] == "[") - (markdown[j] == "]")
            j += 1
        if depth or j >= len(markdown) or markdown[j] != "(":
            i += 1
            continue
        label = markdown[opening + 1:j - 1]
        depth, k, quote, angle = 1, j + 1, "", False
        while k < len(markdown) and depth:
            ch = markdown[k]
            if ch == "\\":
                k += 2
                continue
            if not quote and ch == "<": angle = True
            elif not quote and ch == ">": angle = False
            elif not angle and ch in {'\"', "'"}: quote = "" if quote == ch else (quote or ch)
            elif not angle and not quote and ch == "(": depth += 1
            elif not angle and not quote and ch == ")": depth -= 1
            k += 1
        if depth:
            i += 1
            continue
        raw = markdown[j + 1:k - 1].strip()
        title = ""
        if raw.startswith("<") and ">" in raw:
            end = raw.index(">")
            destination, rest = raw[1:end], raw[end + 1:].strip()
        else:
            mt = re.match(r"^(\S+?)(?:\s+([\"'])(.*?)\2)?$", raw, re.S)
            destination = mt.group(1) if mt else raw
            rest = mt.group(3) if mt and mt.group(3) is not None else ""
        title = rest
        out.append({"image": image, "label": label, "destination": destination, "title": title, "start": i, "end": k})
        i = k
    return out


def extract_marked(markdown: str, post_id: int) -> tuple[str, str] | None:
    start = f"<!-- OFFICIAL_CONTENT_START postId={post_id} -->"
    info_start = "<!-- OFFICIAL_INFO_START -->"
    boundary = "<!-- OFFICIAL_INFO_END -->"
    end = f"<!-- OFFICIAL_CONTENT_END postId={post_id} -->"
    if any(markdown.count(marker) != 1 for marker in (start, info_start, boundary, end)):
        return None
    a = markdown.index(start) + len(start)
    d = markdown.index(info_start) + len(info_start)
    b, c = markdown.index(boundary), markdown.index(end)
    if not a <= d <= b < c:
        return None
    info = markdown[d:b].removeprefix("\n").removesuffix("\n")
    body = markdown[b + len(boundary):c].removeprefix("\n").removesuffix("\n")
    return info, body


def safe_path(root: Path, raw: object) -> Path | None:
    value = str(raw or "").split("#", 1)[0].split("?", 1)[0]
    if not value:
        return None
    try:
        value = unquote(value)
    except Exception:
        pass
    path = (root / Path(value.replace("/", os.sep))).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return None
    return path


def relkey(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def split_destination(value: object) -> tuple[str, str]:
    text = unescape(str(value or '')).strip()
    text = re.sub(r'\{[^{}]*\}$', '', text).strip()
    if text.startswith('<') and '>' in text:
        text = text[1:text.index('>')]
    if '#' in text:
        path_part, fragment = text.split('#', 1)
    else:
        path_part, fragment = text, ''
    return path_part, unquote(fragment)


def normalize_asset_url(value: object) -> str:
    text = unescape(str(value or '')).strip()
    text = re.sub(r'\{[^{}]*\}$', '', text).strip()
    return text.replace(' ', '%20')


def route_key(value: str) -> str:
    return unquote(value).strip('/').replace('\\', '/').casefold()


def canonical_reference(destination: object, *, root: Path, current_file: Path,
                        route_to_id: dict[str, int], page_path_to_id: dict[str, int],
                        asset_url_to_local: dict[str, str], asset_local_to_url: dict[str, str]
                        ) -> tuple[str, bool, bool]:
    '''Return (semantic target, is local, is API-tree target).'''
    path_part, fragment = split_destination(destination)
    suffix = f'#{fragment}' if fragment else ''
    if not path_part:
        pid = page_path_to_id.get(str(current_file.resolve()).casefold())
        return (f'page:{pid}{suffix}' if pid is not None else f'fragment:{fragment}', True, pid is not None)
    parsed = urlparse(path_part)
    api_match = re.search(r'^/(?:ko/)?apiReference/(.*)$', parsed.path, re.I)
    if api_match:
        pid = route_to_id.get(route_key(api_match.group(1)))
        if pid is not None:
            return f'page:{pid}{suffix}', False, True
    if '/docs' in parsed.path.casefold():
        query = parse_qs(parsed.query)
        values = query.get('postId') or query.get('postid')
        if values and str(values[0]).isdigit():
            return f'doc:{int(values[0])}{suffix}', False, False
    if parsed.scheme.lower() in {'http', 'https'}:
        clean_url = normalize_asset_url(path_part)
        if clean_url in asset_url_to_local:
            return f'asset:{clean_url}{suffix}', False, False
        route_match = re.search(r'/(?:ko/)?apiReference/(.*)$', parsed.path, re.I)
        if route_match:
            pid = route_to_id.get(route_key(route_match.group(1)))
            if pid is not None:
                return f'page:{pid}{suffix}', False, True
        return f'url:{clean_url}{suffix}', False, False
    if parsed.scheme or path_part.startswith('//'):
        return f'url:{path_part}{suffix}', False, False
    try:
        decoded = unquote(path_part.split('?', 1)[0]).replace('/', os.sep)
        candidate = (current_file.parent / decoded).resolve()
        candidate.relative_to(root.resolve())
    except Exception:
        match = re.search(r'[\\/]MapleStoryWorldsOfficialDocs[\\/].*?[\\/]p(\d+)\.md$', str(candidate), re.I)
        if match:
            return f'doc:{int(match.group(1))}{suffix}', True, False
        return f'unsafe:{path_part}{suffix}', True, False
    path_fold = str(candidate).casefold()
    if path_fold in page_path_to_id:
        return f'page:{page_path_to_id[path_fold]}{suffix}', True, True
    try:
        local = relkey(root, candidate)
    except ValueError:
        return f'unsafe:{path_part}{suffix}', True, False
    if local in asset_local_to_url:
        return f'asset:{asset_local_to_url[local]}{suffix}', True, False
    return f'local:{local}{suffix}', True, False


def replace_markdown_links(markdown: str) -> str:
    links = markdown_links(markdown)
    if not links:
        return markdown
    out, cursor = [], 0
    for link in links:
        out.append(markdown[cursor:int(link['start'])])
        out.append(str(link['label']))
        cursor = int(link['end'])
    out.append(markdown[cursor:])
    return ''.join(out)


def visible_projection(markdown: str) -> str:
    value = re.sub(r'\$\$childList\s*\n\$\$', ' ', markdown, flags=re.I)
    value = re.sub(r'<!--\s*(?:GENERATED_)?CHILD_LIST_START\s*-->[\s\S]*?<!--\s*(?:GENERATED_)?CHILD_LIST_END\s*-->', ' ', value, flags=re.I)
    value = re.sub(r'\[comment\]:\s*#\s*\(\$API_Metadata_(?:Start|End)\)', ' ', value, flags=re.I)
    value = re.sub(r'<!--[^>]*-->', ' ', value)
    value = replace_markdown_links(value)
    text = ''.join(html_facts(value).visible)
    text = re.sub(r'(?m)^\s{0,3}(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+|>\s?)', '', text)
    text = re.sub(r'[`*_~]', '', text)
    return words(text)


def is_word_subsequence(source: str, target: str) -> bool:
    expected = source.split()
    if not expected:
        return True
    index = 0
    for token in target.split():
        if token == expected[index]:
            index += 1
            if index == len(expected):
                return True
    return False


def markdown_heading_spans(markdown: str) -> list[dict[str, object]]:
    masked = list(markdown)
    for match in FENCE_RE.finditer(markdown):
        for index in range(match.start(), match.end()):
            if masked[index] != '\n':
                masked[index] = ' '
    result = []
    for match in re.finditer(r'(?m)^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*(?:\n|$)', ''.join(masked)):
        result.append({'index': match.start(), 'end': match.end(), 'level': len(match.group(1)), 'text': canon(match.group(2))})
    return result


def named_sections(markdown: str, section_name: str) -> list[str]:
    all_headings = markdown_heading_spans(markdown)
    sections = []
    for position, heading in enumerate(all_headings):
        if str(heading['text']).rstrip(':').casefold() != section_name.casefold():
            continue
        end = len(markdown)
        for following in all_headings[position + 1:]:
            if int(following['level']) <= int(heading['level']):
                end = int(following['index'])
                break
        sections.append(markdown[int(heading['end']):end])
    return sections


def inherited_owners(markdown: str) -> list[str]:
    owners = []
    for _level, text in headings(markdown):
        match = re.match(r'inherited\s+from\s+(.+?)[\s:]*$', text, re.I)
        if match:
            owners.append(words(match.group(1)).rstrip(':'))
    return owners


MEMBER_SECTIONS = {'properties', 'methods', 'events', 'constructors', 'members', 'operators', 'functions'}


def badges_from_cells(cells: list[dict]) -> list[str]:
    result = []
    for cell in cells:
        for image in cell.get('images', []):
            parsed = urlparse(normalize_asset_url(image.get('src', '')))
            query = parse_qs(unescape(parsed.query), keep_blank_values=True)
            badge = words((query.get('message') or query.get('label') or [image.get('alt', '')])[0])
            if badge and badge.casefold() != 'custom' and badge not in result:
                result.append(badge)
    return result


def source_member_rows(markdown: str, page: int, category: str = '') -> list[dict[str, object]]:
    '''Canonical rows independently derived from every official HTML table.'''
    hs = markdown_heading_spans(markdown)
    records: list[dict[str, object]] = []
    for ordinal, match in enumerate(re.finditer(r'<table\b[\s\S]*?</table\s*>', markdown, re.I), 1):
        before = [heading for heading in hs if int(heading['index']) < match.start()]
        section, inherited_owner = 'Overview', ''
        for heading in before:
            level, title = int(heading['level']), str(heading['text']).rstrip(':')
            if level <= 4:
                section, inherited_owner = title, ''
            if level >= 5:
                inherited_hit = re.match(r'inherited\s+from\s+(.+)', title, re.I)
                if inherited_hit:
                    inherited_owner = inherited_hit.group(1).strip()
        parsed = html_facts(match.group(0))
        if not parsed.tables:
            continue
        table = parsed.tables[0]
        rows = table.get('rows', [])
        if not rows:
            continue
        headers = [words(cell.get('text', '')) for cell in rows[0]]
        body_rows = rows[1:]
        if len(headers) > 1:
            for subordinal, row in enumerate(body_rows, 1):
                values = [words(cell.get('text', '')) for cell in row]
                if not any(values):
                    continue
                signature = values[0]
                if category == 'Log Messages' and len(values) > 1:
                    signature = words(f'{values[0]} {values[1]}')
                columns = {(headers[index] if index < len(headers) and headers[index] else f'column{index + 1}'): value
                           for index, value in enumerate(values)}
                records.append({'pageId': page, 'section': section,
                                'signature': signature, 'name': signature,
                                'description': values[-1] if len(values) > 1 else '',
                                'inheritedOwner': inherited_owner, 'ordinal': f'{ordinal}.{subordinal}',
                                'table': ordinal, 'row': subordinal,
                                'columns': columns, 'badges': badges_from_cells(row),
                                'tableText': table['text']})
        else:
            signature = headers[0] if headers else ''
            descriptions = [words(' '.join(cell.get('text', '') for cell in row)) for row in body_rows]
            description = words(' '.join(value for value in descriptions if value))
            if not signature and not descriptions:
                continue
            name_match = re.search(r'([A-Za-z_][A-Za-z0-9_]*)\s*(?:\(|$)', signature)
            records.append({'pageId': page, 'section': section, 'signature': signature,
                            'name': name_match.group(1) if name_match else signature,
                            'description': description, 'inheritedOwner': inherited_owner,
                            'ordinal': ordinal, 'table': ordinal, 'row': 1,
                            'columns': {}, 'badges': badges_from_cells([cell for row in rows for cell in row]),
                            'tableText': table['text']})
    return records


def badge_facts(images: list[dict[str, str]], canonical_urls: list[str]) -> list[tuple[str, str]]:
    output = []
    for image, url in zip(images, canonical_urls):
        parsed = urlparse(url)
        if parsed.hostname and parsed.hostname.casefold() == 'img.shields.io':
            query = parse_qs(unescape(parsed.query), keep_blank_values=True)
            label = (query.get('label', [''])[0] + ' ' + query.get('message', [''])[0]).strip()
            output.append((words(label), words(image.get('title', ''))))
    return output


def badge_names(markdown: str) -> list[str]:
    names = []
    for image in image_records(markdown):
        parsed = urlparse(normalize_asset_url(image.get('src', '')))
        query = parse_qs(unescape(parsed.query), keep_blank_values=True)
        value = words((query.get('message') or query.get('label') or [image.get('alt', '')])[0])
        if value and value.casefold() != 'custom' and value not in names:
            names.append(value)
    return names


def github_anchor(value: str) -> str:
    value = words(value).casefold().replace(' ', '-')
    return re.sub(r'[^\w\-\u0080-\uffff]', '', value)


def link_destinations(markdown: str) -> list[str]:
    value = strip_fences(markdown)
    result = list(html_facts(value).links)
    result.extend(str(link['destination']) for link in markdown_links(value) if not link['image'])
    return result


def image_records(markdown: str) -> list[dict[str, str]]:
    value = strip_fences(markdown)
    result = list(html_facts(value).images)
    for link in markdown_links(value):
        if link['image']:
            result.append({'src': str(link['destination']), 'alt': str(link['label']), 'title': str(link['title'])})
    return result


def frontmatter(markdown: str) -> dict[str, str]:
    normalized = markdown.replace('\r\n', '\n').replace('\r', '\n')
    if not normalized.startswith('---\n'):
        return {}
    end = normalized.find('\n---\n', 4)
    if end < 0:
        return {}
    values = {}
    for line in normalized[4:end].splitlines():
        if ':' in line:
            key, value = line.split(':', 1)
            values[key.strip()] = value.strip().strip('"\'')
    return values


def available_anchors(markdown: str) -> set[str]:
    anchors = set(html_facts(markdown).anchors)
    used: Counter[str] = Counter()
    for _level, title in headings(markdown):
        base = github_anchor(title)
        if not base:
            continue
        ordinal = used[base]
        used[base] += 1
        anchors.add(base if ordinal == 0 else f'{base}-{ordinal}')
    return anchors


def local_link_path(root: Path, source_file: Path, destination: object) -> tuple[Path | None, str]:
    path_part, fragment = split_destination(destination)
    if not path_part or urlparse(path_part).scheme or path_part.startswith('//') or path_part.startswith('/'):
        return None, fragment
    try:
        candidate = (source_file.parent / unquote(path_part.split('?', 1)[0]).replace('/', os.sep)).resolve()
        candidate.relative_to(root.parent.resolve())
        return candidate, fragment
    except Exception:
        return Path('__unsafe__'), fragment


def page_id(row: dict) -> int | None:
    for key in ("id", "postId", "pageId", "sourcePostId"):
        try:
            return int(row[key])
        except (KeyError, TypeError, ValueError):
            pass
    return None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=str(DEFAULT_ROOT))
    parser.add_argument("--raw", default=str(DEFAULT_RAW))
    parser.add_argument("--expected-pages", type=int, default=EXPECTED_PAGES)
    parser.add_argument("--expected-assets", type=int, default=EXPECTED_ASSETS)
    parser.add_argument("--expected-asset-occurrences", type=int, default=EXPECTED_ASSET_OCCURRENCES)
    parser.add_argument("--failure-limit", type=int, default=500)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root, raw_root = Path(args.root).resolve(), Path(args.raw).resolve()
    failures = Failures(args.failure_limit)
    manifest_path = root / "_meta/manifest.jsonl"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"missing {manifest_path}")
    manifest = read_jsonl(manifest_path)
    raw_manifest = read_jsonl(raw_root / "manifest.jsonl")
    raw_manifest_by_id = {page_id(row): row for row in raw_manifest}
    if len(manifest) != args.expected_pages:
        failures.add("page-count", f"manifest {len(manifest)} != {args.expected_pages}")
    ids, by_id = set(), {}
    for row in manifest:
        pid = page_id(row)
        if pid is None:
            failures.add("manifest", f"entry has no numeric id: {str(row)[:200]}")
        elif pid in ids:
            failures.add("manifest", f"duplicate id {pid}")
        else:
            ids.add(pid); by_id[pid] = row
    if len(ids) != args.expected_pages:
        failures.add("page-count", f"unique ids {len(ids)} != {args.expected_pages}")
    if set(raw_manifest_by_id) != ids:
        failures.add("manifest", f"output/raw id set differs: output={len(ids)} raw={len(raw_manifest_by_id)}")

    agents = [str(p.relative_to(root)).replace("\\", "/") for p in root.rglob("AGENTS.md")]
    if agents:
        failures.add("agents", "AGENTS.md must be absent under mirror root: " + ", ".join(agents))

    asset_manifest_path = root / 'assets/manifest.jsonl'
    assets = read_jsonl(asset_manifest_path) if asset_manifest_path.is_file() else []
    asset_url_to_local = {
        normalize_asset_url(row.get('url', '')): Path(str(row.get('localFile', ''))).as_posix()
        for row in assets
    }
    asset_local_to_url = {local: url for url, local in asset_url_to_local.items() if local}

    route_to_id: dict[str, int] = {}
    page_path_to_id: dict[str, int] = {}
    expected_page_files: dict[int, Path] = {}
    children_by_parent: defaultdict[int, list[int]] = defaultdict(list)
    for pid, row in by_id.items():
        local = row.get('page') or row.get('localPath') or row.get('summaryFile') or f'docs/p{pid}.md'
        candidate = safe_path(root, local)
        if candidate is not None:
            expected_page_files[pid] = candidate
            page_path_to_id[str(candidate.resolve()).casefold()] = pid
        raw_row = raw_manifest_by_id.get(pid, {})
        for path_parts in (raw_row.get('urlPath'), row.get('urlPath'), row.get('navPath')):
            if isinstance(path_parts, list) and path_parts:
                route_to_id[route_key('/'.join(str(part) for part in path_parts))] = pid
        category, slug = row.get('category'), row.get('slug')
        if category and slug:
            route_to_id[route_key(f'{category}/{slug}')] = pid
        source_url = row.get('sourceUrl') or raw_row.get('sourceUrl')
        if source_url:
            match = re.search(r'/(?:ko/)?apiReference/(.*)$', urlparse(str(source_url)).path, re.I)
            if match:
                route_to_id[route_key(match.group(1))] = pid
        try:
            parent = int(row.get('parentId', raw_row.get('parentId')))
            if parent in by_id:
                children_by_parent[parent].append(pid)
        except (TypeError, ValueError):
            pass

    counters = Counter()
    page_files: dict[int, Path] = {}
    source_images: Counter[str] = Counter()
    source_image_pages: defaultdict[str, Counter[int]] = defaultdict(Counter)
    target_images: Counter[str] = Counter()
    canonical_members: defaultdict[int, list[dict[str, object]]] = defaultdict(list)
    canonical_inheritance: defaultdict[int, set[str]] = defaultdict(set)
    raw_body_by_id: dict[int, str] = {}
    raw_type_badges_by_id: dict[int, list[str]] = {}
    for pid, row in sorted(by_id.items()):
        local = row.get('page') or row.get('localPath') or row.get('summaryFile') or f'docs/p{pid}.md'
        page = safe_path(root, local)
        if page is None or not page.is_file():
            failures.add("page-file", f"p{pid}: missing/unsafe {local}")
            continue
        page_files[pid] = page
        raw_file = raw_root / "pages" / f"p{pid}.json"
        source_json = safe_path(root, row.get('rawApiFile')) or root / '_source/api' / f'p{pid}.json'
        source_body = safe_path(root, row.get('rawContentFile')) or root / '_source/pages' / f'p{pid}.md'
        source_info = safe_path(root, row.get('rawInfoFile')) or root / '_source/info' / f'p{pid}.html'
        for label, file in (("raw", raw_file), ("source-json", source_json), ("source-api", source_body), ("source-info", source_info)):
            if not file.is_file(): failures.add("source-layout", f"p{pid}: missing {label} {file}")
        if not raw_file.is_file():
            continue
        raw_bytes = raw_file.read_bytes()
        try:
            raw_page = json.loads(raw_bytes.decode("utf-8"))
        except Exception as exc:
            failures.add("source-json", f"p{pid}: invalid raw JSON: {exc}"); continue
        body = str(raw_page.get("content", {}).get("content", ""))
        info = str(raw_page.get("content", {}).get("info", ""))
        raw_type_badges_by_id[pid] = badge_names(info)
        raw_combined_facts = html_facts(info + '\n' + body)
        counters['rawHtmlLinks'] += len(raw_combined_facts.links)
        counters['rawTablesIndependent'] += len(raw_combined_facts.tables)
        counters['rawInheritedHeadings'] += len(inherited_owners(body))
        raw_body_by_id[pid] = body
        category = str(row.get('category') or ((raw_page.get('node', {}).get('navPath') or [''])[0]))
        canonical_members[pid] = source_member_rows(body, pid, category)
        canonical_inheritance[pid].update(inherited_owners(body))
        for image in html_facts(info + '\n' + body).images:
            src = normalize_asset_url(image['src'])
            source_images[src] += 1
            source_image_pages[src][pid] += 1
        for link in markdown_links(info + '\n' + body):
            if link['image'] and re.match(r'^https?://', str(link['destination']), re.I):
                src = normalize_asset_url(link['destination'])
                source_images[src] += 1
                source_image_pages[src][pid] += 1
        expected_content_hash, expected_info_hash = sha256_text(body), sha256_text(info)
        if norm_hash(row.get('rawContentSha256') or row.get('contentHash')) != expected_content_hash:
            failures.add("manifest-content-hash", f"p{pid}: manifest != {expected_content_hash}")
        if norm_hash(row.get('rawInfoSha256') or row.get('infoHash')) != expected_info_hash:
            failures.add("manifest-info-hash", f"p{pid}: manifest != {expected_info_hash}")
        if (norm_hash(row.get('rawContentSha256') or row.get('contentHash')) == expected_content_hash
                and norm_hash(row.get('rawInfoSha256') or row.get('infoHash')) == expected_info_hash):
            counters['manifestHashesExact'] += 1
        if (row.get('rawContentChars', row.get('contentChars'))) != len(body): failures.add('manifest-content-chars', f'p{pid}: manifest != {len(body)}')
        if (row.get('rawInfoChars', row.get('infoChars'))) != len(info): failures.add('manifest-info-chars', f'p{pid}: manifest != {len(info)}')
        raw_row = raw_manifest_by_id.get(pid, {})
        if norm_hash(raw_row.get("contentHash")) != expected_content_hash: failures.add("raw-manifest-hash", f"p{pid}: contentHash mismatch")
        if norm_hash(raw_row.get("infoHash")) != expected_info_hash: failures.add("raw-manifest-hash", f"p{pid}: infoHash mismatch")
        if source_json.is_file():
            if source_json.read_bytes() != raw_bytes: failures.add("source-json-exact", f"p{pid}: local JSON is not byte-exact raw copy")
            else: counters["rawApiExact"] += 1
        if source_body.is_file():
            if source_body.read_text(encoding="utf-8") != body: failures.add("source-api-exact", f"p{pid}: content source differs")
            else: counters["sourceApiExact"] += 1
        if source_info.is_file():
            if source_info.read_text(encoding="utf-8") != info: failures.add("source-info-exact", f"p{pid}: info source differs")
            else: counters["sourceInfoExact"] += 1
        rendered = page.read_text(encoding="utf-8")
        fm = frontmatter(rendered)
        expected_tables = len(html_facts(body).tables)
        expected_members = len(canonical_members[pid])
        try:
            frontmatter_type_badges = json.loads(fm.get('type_badges', '[]'))
        except Exception:
            frontmatter_type_badges = None
        frontmatter_ok = (
            norm_hash(fm.get('content_sha256')) == expected_content_hash
            and norm_hash(fm.get('info_sha256')) == expected_info_hash
            and fm.get('member_rows') == str(expected_members)
            and fm.get('html_tables') == str(expected_tables)
            and fm.get('full_official_content', '').casefold() == 'true'
            and frontmatter_type_badges == raw_type_badges_by_id.get(pid, [])
        )
        if not frontmatter_ok:
            failures.add('page-frontmatter', f'p{pid}: hash/member_rows/html_tables/full-content metadata mismatch')
        else:
            counters['pageHashesExact'] += 1
        quick_facts = rendered.split(f'<!-- OFFICIAL_CONTENT_START postId={pid} -->', 1)[0]
        for badge in raw_type_badges_by_id.get(pid, []):
            if '타입 배지:' not in quick_facts or badge not in quick_facts:
                failures.add('type-badge-quick-fact', f'p{pid}: quick facts omit {badge}')
        marked = extract_marked(rendered, pid)
        if marked is None:
            failures.add("official-markers", f"p{pid}: missing/duplicate/out-of-order marker")
            continue
        counters["markersValid"] += 1
        target_info, target_body = marked
        for label, source, target in (("info", info, target_info), ("body", body, target_body)):
            for kind, extractor in (("fenced-code", fenced_code), ("headings", headings), ("inline-code", inline_code)):
                left, right = extractor(source), extractor(target)
                counters[f"{kind}Source"] += len(left); counters[f"{kind}Target"] += len(right)
                if Counter(left) != Counter(right): failures.add(f"preserve-{kind}", f"p{pid}/{label}: {len(left)} != {len(right)} or content differs")
            sf, tf = html_facts(source), html_facts(target)
            counters["tablesSource"] += len(sf.tables); counters["tablesTarget"] += len(tf.tables)
            if [t["text"] for t in sf.tables] != [t["text"] for t in tf.tables]: failures.add("preserve-html-tables", f"p{pid}/{label}: table count/text differs")

            source_visible, target_visible = visible_projection(source), visible_projection(target)
            if '$$childList' in source:
                if not is_word_subsequence(source_visible, target_visible):
                    failures.add('preserve-visible-content', f'p{pid}/{label}: source prose is not an ordered subsequence')
            elif source_visible != target_visible:
                failures.add('preserve-visible-content', f'p{pid}/{label}: visible text differs')

            source_link_values = []
            for destination in link_destinations(source):
                semantic, _local, _tree = canonical_reference(
                    destination, root=root, current_file=page, route_to_id=route_to_id,
                    page_path_to_id=page_path_to_id, asset_url_to_local=asset_url_to_local,
                    asset_local_to_url=asset_local_to_url)
                source_link_values.append(semantic)
            if '$$childList' in source:
                source_link_values.extend(f'page:{child}' for child in children_by_parent.get(pid, []))
            target_link_values = []
            for destination in link_destinations(target):
                semantic, local_link, tree_target = canonical_reference(
                    destination, root=root, current_file=page, route_to_id=route_to_id,
                    page_path_to_id=page_path_to_id, asset_url_to_local=asset_url_to_local,
                    asset_local_to_url=asset_local_to_url)
                target_link_values.append(semantic)
                if tree_target and not local_link:
                    failures.add('remote-api-link', f'p{pid}/{label}: API-tree link was not localized: {destination}')
            counters['linksSource'] += len(source_link_values); counters['linksTarget'] += len(target_link_values)
            if Counter(source_link_values) != Counter(target_link_values):
                failures.add('preserve-link-targets', f'p{pid}/{label}: source={len(source_link_values)} target={len(target_link_values)}')

            source_image_records, target_image_records = image_records(source), image_records(target)
            source_image_values, target_image_values = [], []
            source_original_urls, target_original_urls = [], []
            for image in source_image_records:
                semantic, _local, _tree = canonical_reference(
                    image['src'], root=root, current_file=page, route_to_id=route_to_id,
                    page_path_to_id=page_path_to_id, asset_url_to_local=asset_url_to_local,
                    asset_local_to_url=asset_local_to_url)
                source_image_values.append(semantic)
                source_original_urls.append(semantic.removeprefix('asset:').split('#', 1)[0])
            for image in target_image_records:
                semantic, local_image, _tree = canonical_reference(
                    image['src'], root=root, current_file=page, route_to_id=route_to_id,
                    page_path_to_id=page_path_to_id, asset_url_to_local=asset_url_to_local,
                    asset_local_to_url=asset_local_to_url)
                target_image_values.append(semantic)
                target_original_urls.append(semantic.removeprefix('asset:').split('#', 1)[0])
                if semantic.startswith('asset:') and not local_image:
                    failures.add('remote-asset-reference', f'p{pid}/{label}: image was not localized: {image["src"]}')
                if semantic.startswith('asset:'):
                    target_images[semantic.removeprefix('asset:').split('#', 1)[0]] += 1
            counters['imagesSource'] += len(source_image_values); counters['imagesTarget'] += len(target_image_values)
            if Counter(source_image_values) != Counter(target_image_values):
                failures.add('preserve-image-occurrences', f'p{pid}/{label}: source={len(source_image_values)} target={len(target_image_values)}')
            if Counter(badge_facts(source_image_records, source_original_urls)) != Counter(badge_facts(target_image_records, target_original_urls)):
                failures.add('preserve-badge-label-title', f'p{pid}/{label}: badge label/title/alt differs')
            bad_alt = False
            for image, original_url in zip(target_image_records, target_original_urls):
                parsed_badge = urlparse(original_url)
                if parsed_badge.hostname and parsed_badge.hostname.casefold() == 'img.shields.io':
                    query = parse_qs(unescape(parsed_badge.query), keep_blank_values=True)
                    expected_alt = ':'.join(value for value in (
                        words((query.get('label') or [''])[0]),
                        words((query.get('message') or [''])[0])) if value)
                    if words(image.get('alt', '')) != words(expected_alt):
                        bad_alt = True
            if bad_alt:
                failures.add('badge-searchable-alt', f'p{pid}/{label}: localized badge alt omits label/message tuple')

        if inherited_owners(body) != inherited_owners(target_body):
            failures.add('preserve-inheritance', f'p{pid}: inherited headings differ')
        source_see, target_see = named_sections(body, 'SeeAlso'), named_sections(target_body, 'SeeAlso')
        if len(source_see) != len(target_see):
            failures.add('preserve-seealso', f'p{pid}: SeeAlso section count differs')
        else:
            for source_section, target_section in zip(source_see, target_see):
                if visible_projection(source_section) != visible_projection(target_section):
                    failures.add('preserve-seealso', f'p{pid}: SeeAlso visible content differs')

        if '$$childList' in body:
            linked_children = set()
            for destination in link_destinations(target_body):
                semantic, local_link, _tree = canonical_reference(
                    destination, root=root, current_file=page, route_to_id=route_to_id,
                    page_path_to_id=page_path_to_id, asset_url_to_local=asset_url_to_local,
                    asset_local_to_url=asset_local_to_url)
                match = re.fullmatch(r'page:(\d+)(?:#.*)?', semantic)
                if match and local_link:
                    linked_children.add(int(match.group(1)))
            missing_children = set(children_by_parent.get(pid, [])) - linked_children
            if missing_children:
                failures.add('child-list', f'p{pid}: missing local child links {sorted(missing_children)[:10]}')

    for label, value in (("manifest/page/source/api", len(page_files)), ("raw API exact", counters["rawApiExact"]), ("source API exact", counters["sourceApiExact"]), ("source info exact", counters["sourceInfoExact"]), ("valid markers", counters["markersValid"])):
        if value != args.expected_pages: failures.add("coverage", f"{label} {value} != {args.expected_pages}")
    for label, actual, expected in (
        ('manifest hashes', counters['manifestHashesExact'], args.expected_pages),
        ('page frontmatter hashes', counters['pageHashesExact'], args.expected_pages),
        ('fenced code', counters['fenced-codeSource'], 196),
        ('inline code', counters['inline-codeSource'], 132),
        ('HTML tables', counters['rawTablesIndependent'], 5257),
        ('HTML hrefs', counters['rawHtmlLinks'], 3659),
        ('inherited headings', counters['rawInheritedHeadings'], 358),
    ):
        if actual != expected:
            failures.add('snapshot-baseline', f'{label} {actual} != {expected}')

    asset_manifest_path = root / "assets/manifest.jsonl"
    assets = read_jsonl(asset_manifest_path) if asset_manifest_path.is_file() else []
    if len(assets) != args.expected_assets: failures.add("asset-count", f"manifest {len(assets)} != {args.expected_assets}")
    if sum(int(a.get("occurrences", 0)) for a in assets) != args.expected_asset_occurrences:
        failures.add("asset-occurrences", f"manifest occurrence sum != {args.expected_asset_occurrences}")
    asset_hashes = 0
    for asset in assets:
        url, local = normalize_asset_url(asset.get("url", "")), asset.get("localFile")
        file = safe_path(root, local)
        if not local or file is None or not file.is_file(): failures.add("asset-file", f"missing/unsafe {local} for {url}"); continue
        data = file.read_bytes()
        if asset.get("bytes") != len(data): failures.add("asset-bytes", f"{local}: {asset.get('bytes')} != {len(data)}")
        if norm_hash(asset.get("sha256")) != sha256_bytes(data): failures.add("asset-sha256", f"{local}: hash mismatch")
        else: asset_hashes += 1
        if source_images[url] != asset.get("occurrences"): failures.add("asset-occurrences", f"{url}: source={source_images[url]} manifest={asset.get('occurrences')}")
        if target_images[url] != source_images[url]: failures.add('asset-local-occurrences', f'{url}: target={target_images[url]} source={source_images[url]}')
        if set(source_image_pages[url]) != set(asset.get("pageIds", [])): failures.add("asset-pageIds", f"{url}: source and manifest pageIds differ")
    if sum(source_images.values()) != args.expected_asset_occurrences: failures.add("asset-occurrences", f"raw source={sum(source_images.values())} != {args.expected_asset_occurrences}")
    if len(source_images) != args.expected_assets: failures.add("asset-count", f"raw unique={len(source_images)} != {args.expected_assets}")
    if sum(target_images.values()) != args.expected_asset_occurrences: failures.add('asset-local-occurrences', f'target local={sum(target_images.values())} != {args.expected_asset_occurrences}')
    physical_assets = {relkey(root, file) for file in (root / 'assets').rglob('*') if file.is_file() and file.name not in {'manifest.jsonl', 'coverage.json'}}
    manifested_assets = {str(row.get('localFile', '')).replace('\\', '/') for row in assets}
    if physical_assets != manifested_assets:
        failures.add('asset-orphans', f'physical/manifest sets differ physical={len(physical_assets)} manifest={len(manifested_assets)}')

    canonical_page_set = {path.resolve() for path in expected_page_files.values()}
    physical_page_set = {path.resolve() for path in (root / 'api').rglob('p*.md')}
    if physical_page_set != canonical_page_set:
        failures.add('page-layout', f'physical/canonical page sets differ {len(physical_page_set)}/{len(canonical_page_set)}')
    source_layouts = (
        ('api-json', root / '_source/api', '*.json'),
        ('content', root / '_source/pages', '*.md'),
        ('info', root / '_source/info', '*.html'),
    )
    for label, folder, pattern in source_layouts:
        count = len(list(folder.glob(pattern))) if folder.is_dir() else 0
        if count != args.expected_pages:
            failures.add('source-layout', f'{label} files {count} != {args.expected_pages}')

    # Machine indexes must be complete projections of independently parsed rows.
    index_names = ('symbols', 'members', 'inheritance', 'aliases')
    index_rows: dict[str, list[dict]] = {}
    for name in index_names:
        file = root / '_meta' / f'{name}.jsonl'
        if not file.is_file():
            failures.add('index-layout', f'missing {file.relative_to(root).as_posix()}')
            index_rows[name] = []
        else:
            index_rows[name] = read_jsonl(file)

    symbols = index_rows['symbols']
    symbols_by_id = {page_id(row): row for row in symbols}
    if len(symbols) != args.expected_pages or set(symbols_by_id) != ids:
        failures.add('symbols-index', f'symbol rows/ids {len(symbols)}/{len(symbols_by_id)} != {args.expected_pages}')
    for pid, manifest_row in by_id.items():
        symbol = symbols_by_id.get(pid)
        if symbol is None:
            continue
        expected_page = relkey(root, expected_page_files[pid]) if pid in expected_page_files else ''
        expected_table_count = len(html_facts(raw_body_by_id.get(pid, '')).tables)
        expected_member_count = len(canonical_members.get(pid, []))
        expected_children = bool(children_by_parent.get(pid))
        expected_type_badges = raw_type_badges_by_id.get(pid, [])
        checks = (
            str(symbol.get('title')) == str(manifest_row.get('title')),
            str(symbol.get('category')) == str(manifest_row.get('category')),
            symbol.get('page') == expected_page,
            symbol.get('memberCount') == expected_member_count,
            symbol.get('tableCount') == expected_table_count,
            bool(symbol.get('hasChildren')) == expected_children,
            symbol.get('typeBadges', []) == expected_type_badges,
        )
        if not all(checks):
            failures.add('symbols-index', f'p{pid}: canonical symbol fields differ')
        if manifest_row.get('memberCount') != expected_member_count or manifest_row.get('tableCount') != expected_table_count:
            failures.add('manifest-index-counts', f'p{pid}: memberCount/tableCount differs from raw')
        if manifest_row.get('typeBadges', []) != expected_type_badges:
            failures.add('type-badge-manifest', f'p{pid}: typeBadges differs from raw info')

    expected_member_by_key = {}
    for pid, rows in canonical_members.items():
        for row in rows:
            key = (pid, int(row['table']), int(row['row']))
            if key in expected_member_by_key:
                failures.add('members-canonical', f'duplicate expected key {key}')
            expected_member_by_key[key] = row
    actual_member_by_key = {}
    for row in index_rows['members']:
        try:
            key = (int(row.get('pageId')), int(row.get('table')), int(row.get('row')))
        except (TypeError, ValueError):
            failures.add('members-index', f'invalid key: {str(row)[:180]}')
            continue
        if key in actual_member_by_key:
            failures.add('members-index', f'duplicate key {key}')
        actual_member_by_key[key] = row
    if set(actual_member_by_key) != set(expected_member_by_key):
        missing = sorted(set(expected_member_by_key) - set(actual_member_by_key))[:10]
        extra = sorted(set(actual_member_by_key) - set(expected_member_by_key))[:10]
        failures.add('members-index', f'canonical key set differs missing={missing} extra={extra}')

    page_anchor_cache: dict[int, set[str]] = {}
    for key, expected in expected_member_by_key.items():
        actual = actual_member_by_key.get(key)
        if actual is None:
            continue
        pid = key[0]
        manifest_row = by_id[pid]
        expected_page = relkey(root, expected_page_files[pid])
        expected_inherited = words(expected.get('inheritedOwner', ''))
        member_checks = (
            words(actual.get('signature', '')) == words(expected.get('signature', '')),
            words(actual.get('description', '')) == words(expected.get('description', '')),
            words(actual.get('section', '')) == words(expected.get('section', '')),
            words(actual.get('inheritedFrom', '')) == expected_inherited,
            actual.get('page') == expected_page,
            actual.get('symbol') == manifest_row.get('title'),
            actual.get('category') == manifest_row.get('category'),
            actual.get('columns', {}) == expected.get('columns', {}),
            actual.get('badges', []) == expected.get('badges', []),
        )
        if not all(member_checks):
            failures.add('members-index', f'p{pid} table={key[1]} row={key[2]} fields differ')
        anchor = str(actual.get('anchor') or '')
        if pid not in page_anchor_cache:
            page_anchor_cache[pid] = available_anchors(expected_page_files[pid].read_text(encoding='utf-8'))
        if not anchor or anchor not in page_anchor_cache[pid]:
            failures.add('members-reachability', f'p{pid}: missing anchor #{anchor}')

    expected_inheritance = Counter()
    for key, member in expected_member_by_key.items():
        base = words(member.get('inheritedOwner', ''))
        if base:
            pid = key[0]
            expected_inheritance[(str(by_id[pid].get('title')), relkey(root, expected_page_files[pid]), base)] += 1
    actual_inheritance = Counter()
    for row in index_rows['inheritance']:
        key = (str(row.get('symbol')), str(row.get('page')), words(row.get('base', '')))
        actual_inheritance[key] += int(row.get('memberCount') or 0)
        target = safe_path(root, row.get('page'))
        if target is None or not target.is_file():
            failures.add('inheritance-reachability', f'unreachable page {row.get("page")}')
    if actual_inheritance != expected_inheritance:
        failures.add('inheritance-index', f'canonical relations differ expected={len(expected_inheritance)} actual={len(actual_inheritance)}')

    expected_aliases = {}
    for pid, row in by_id.items():
        if row.get('category') in {'Services', 'Logics'} and not children_by_parent.get(pid):
            expected_aliases['_' + str(row.get('title'))] = (pid, str(row.get('title')), str(row.get('category')), relkey(root, expected_page_files[pid]))
    actual_aliases = {str(row.get('alias')): row for row in index_rows['aliases']}
    if set(actual_aliases) != set(expected_aliases):
        failures.add('aliases-index', f'alias set differs expected={len(expected_aliases)} actual={len(actual_aliases)}')
    for alias, expected in expected_aliases.items():
        row = actual_aliases.get(alias)
        if row is None:
            continue
        actual = (page_id(row), str(row.get('symbol')), str(row.get('category')), str(row.get('page')))
        if actual != expected or not expected_page_files[expected[0]].is_file():
            failures.add('aliases-reachability', f'{alias}: target differs/unreachable')

    required_indexes = ('README.md', 'TASK_MAP.md', 'CATEGORY_INDEX.md', 'SYMBOL_INDEX.md', 'MEMBER_INDEX.md', 'INHERITANCE_INDEX.md')
    for name in required_indexes:
        if not (root / name).is_file():
            failures.add('index-layout', f'missing {name}')
    symbol_index_text = (root / 'SYMBOL_INDEX.md').read_text(encoding='utf-8') if (root / 'SYMBOL_INDEX.md').is_file() else ''
    member_index_text = (root / 'MEMBER_INDEX.md').read_text(encoding='utf-8') if (root / 'MEMBER_INDEX.md').is_file() else ''
    inheritance_index_text = (root / 'INHERITANCE_INDEX.md').read_text(encoding='utf-8') if (root / 'INHERITANCE_INDEX.md').is_file() else ''
    for row in symbols:
        if f']({row.get("page")})' not in symbol_index_text:
            failures.add('symbols-reachability', f'p{page_id(row)} absent from SYMBOL_INDEX.md')
        matching_line = next((line for line in symbol_index_text.splitlines() if f']({row.get("page")})' in line), '')
        for badge in raw_type_badges_by_id.get(page_id(row) or -1, []):
            if badge not in matching_line:
                failures.add('type-badge-symbol-index', f'p{page_id(row)}: SYMBOL_INDEX omits {badge}')
    for row in index_rows['members']:
        if f']({row.get("page")}#{row.get("anchor")})' not in member_index_text:
            failures.add('members-reachability', f'p{row.get("pageId")} #{row.get("anchor")} absent from MEMBER_INDEX.md')
    for row in index_rows['inheritance']:
        if f']({row.get("page")})' not in inheritance_index_text:
            failures.add('inheritance-reachability', f'{row.get("symbol")} absent from INHERITANCE_INDEX.md')
    for alias in actual_aliases:
        if alias not in symbol_index_text:
            failures.add('aliases-reachability', f'{alias} absent from SYMBOL_INDEX.md')

    type_badge_pages = sum(bool(values) for values in raw_type_badges_by_id.values())
    if type_badge_pages != 75:
        failures.add('snapshot-type-badges', f'raw info badge pages {type_badge_pages} != 75')

    checked_internal_links = 0
    internal_anchor_cache: dict[Path, set[str]] = {}
    for markdown_file in root.rglob('*.md'):
        relative = markdown_file.relative_to(root)
        if relative.parts and relative.parts[0] == '_source':
            continue
        markdown = strip_fences(markdown_file.read_text(encoding='utf-8'))
        refs = link_destinations(markdown) + [image['src'] for image in image_records(markdown)]
        source_anchors = None
        for destination in refs:
            candidate, fragment = local_link_path(root, markdown_file, destination)
            if candidate is None:
                if not split_destination(destination)[0] and fragment:
                    source_anchors = source_anchors or available_anchors(markdown)
                    checked_internal_links += 1
                    if fragment not in source_anchors:
                        failures.add('internal-link', f'{relative.as_posix()}: missing local #{fragment}')
                continue
            checked_internal_links += 1
            if candidate.name == '__unsafe__':
                failures.add('internal-link', f'{relative.as_posix()}: escapes Docs scope -> {destination}')
            elif not candidate.is_file():
                failures.add('internal-link', f'{relative.as_posix()}: missing -> {destination}')
            elif fragment and candidate.suffix.casefold() == '.md':
                if candidate not in internal_anchor_cache:
                    internal_anchor_cache[candidate] = available_anchors(candidate.read_text(encoding='utf-8'))
                if fragment not in internal_anchor_cache[candidate]:
                    failures.add('internal-link', f'{relative.as_posix()}: missing target #{fragment}')

    result = {
        "ok": failures.count == 0,
        "root": str(root), "raw": str(raw_root),
        "expected": {"pages": args.expected_pages, "assets": args.expected_assets, "assetOccurrences": args.expected_asset_occurrences},
        "pages": {"manifest": len(manifest), "uniqueIds": len(ids), "pageFiles": len(page_files),
                  "manifestHashesExact": counters['manifestHashesExact'], "pageFrontmatterHashesExact": counters['pageHashesExact'],
                  "rawApiExact": counters["rawApiExact"], "sourceContentExact": counters["sourceApiExact"],
                  "sourceInfoExact": counters["sourceInfoExact"], "markersValid": counters["markersValid"]},
        "preservation": dict(counters),
        "assets": {"manifest": len(assets), "verifiedHashes": asset_hashes, "physicalPayloads": len(physical_assets),
                   "sourceUnique": len(source_images), "sourceOccurrences": sum(source_images.values()),
                   "targetLocalOccurrences": sum(target_images.values())},
        "indexes": {"symbols": len(symbols), "members": len(index_rows['members']),
                    "canonicalMembers": len(expected_member_by_key), "inheritance": len(index_rows['inheritance']),
                    "canonicalInheritance": len(expected_inheritance), "aliases": len(index_rows['aliases'])},
        "typeBadges": {"pages": type_badge_pages, "occurrences": sum(len(values) for values in raw_type_badges_by_id.values())},
        "internalLinks": {"checked": checked_internal_links},
        "agentsFiles": agents,
        "failureCount": failures.count, "failureCounts": dict(sorted(failures.by_category.items())),
        "failuresTruncated": failures.count > len(failures.items), "failures": failures.items,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:
        print(json.dumps({"ok": False, "fatal": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False, indent=2))
        raise SystemExit(2)
