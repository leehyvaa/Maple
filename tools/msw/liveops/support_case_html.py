"""Save an already received support case as a self-contained, offline HTML report."""
import argparse
import base64
import hashlib
import html
import json
import os
from pathlib import Path
import re
import tempfile

from support_case_review import MAX_BYTES, PROMPT, assemble

_MODULE_DIRECTORY = Path(__file__).resolve().parent
# Repository CLI keeps its historical output; standalone server imports must
# also work when installed directly under /opt/dungeon-liveops.
DEFAULT_DIRECTORY = ((_MODULE_DIRECTORY.parents[2]
                      if _MODULE_DIRECTORY.parts[-3:] == ('tools', 'msw', 'liveops')
                      else Path.cwd()) / 'SupportExports')


def render(bundle):
    if (not isinstance(bundle, dict) or bundle.get('kind') != 'DE_SUPPORT_CASE'
            or bundle.get('schemaVersion') != 1
            or not isinstance(bundle.get('caseId'), str) or not bundle['caseId']):
        raise ValueError('Unsupported case schema or missing caseId')
    raw = json.dumps(bundle, ensure_ascii=False, indent=2, allow_nan=False)
    if len(raw.encode('utf-8')) > MAX_BYTES:
        raise ValueError('Report exceeds 16 MiB')
    digest = hashlib.sha256(raw.encode('utf-8')).hexdigest()
    sections = []
    for key, title in [('inquiry', '문의 본문 — 유저 설명'),
                       ('clientTimeline', '유저 기록 — 미검증 참고 자료'),
                       ('clientCoverage', '유저 기록 수집 범위'),
                       ('submissionEvidence', '접수 당시 서버 저장 근거'),
                       ('serverResponses', '접수 당시 서버 응답'),
                       ('serverEvidence', '현재 서버 저장 근거'),
                       ('payment', '게임 지급 영수증'),
                       ('reproduction', '재현 자료'),
                       ('constraints', '조사 범위와 한계')]:
        value = json.dumps(bundle[key], ensure_ascii=False, indent=2) if key in bundle else '미포함 / 미조회'
        sections.append(f'<details><summary>{title}</summary><pre>{html.escape(value)}</pre></details>')
    script = Path(__file__).with_name('support_case_timeline.js').read_text(encoding='utf-8')
    script_hash = base64.b64encode(hashlib.sha256(script.encode('utf-8')).digest()).decode('ascii')
    page = '''<!doctype html>
<html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-SCRIPT_HASH'; base-uri 'none'; form-action 'none'">
<title>문의 조사 기록</title>
<style>body{font:16px/1.6 system-ui,sans-serif;color:#18243a;background:#f3f5f8;margin:0}
main{max-width:1100px;margin:32px auto;padding:24px}section,details{background:white;padding:20px;margin:16px 0;border:1px solid #dbe1eb;border-radius:10px}
h1{font-size:28px}h2{font-size:19px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.6 ui-monospace,monospace}summary{cursor:pointer;font-weight:bold}.note{color:#526079}
button,input{font:inherit;padding:8px;margin:4px}input{width:90px}button{cursor:pointer}table{width:100%;border-collapse:collapse;font-size:13px}td,th{padding:8px;border-bottom:1px solid #dbe1eb;text-align:left;vertical-align:top}td{white-space:pre-wrap;overflow-wrap:anywhere}td:last-child{width:50%}.table-wrap{overflow:auto;max-height:650px}th{position:sticky;top:0;background:#eef2f8}#filter-error{color:#a32020}</style>
<main><h1>문의 조사 기록</h1>'''
    page = page.replace('SCRIPT_HASH', script_hash)
    page += f'<p>문의 번호: <strong>{html.escape(bundle["caseId"])}</strong></p>'
    page += f'<p>조회 모드: {html.escape(str(bundle.get("exportMode", "미기록")))}</p>'
    page += '<p class="note">접수 당시 기록과 현재 조회 결과는 관찰 시점이 다릅니다. 기록 누락은 미지급 증거가 아니며, 이 보고서는 보상을 실행하지 않습니다. MSW 엔진 전체 로그는 포함하지 않습니다.</p>'
    inquiry = bundle.get('inquiry') if isinstance(bundle.get('inquiry'), dict) else {}
    page += '<section><h2>문의와 발생 시점</h2><p>발생 시점 (유저 입력): <strong>' + html.escape(str(inquiry.get('incidentTime') or '미기재')) + '</strong></p>'
    page += '<pre>' + html.escape(str(inquiry.get('body') or '본문 미포함')) + '</pre></section>'
    page += '''<section><h2>유저·서버 기록 시간 구간 조사</h2>
<pre id="time-reference" class="note"></pre>
<label>가까운 시점 <input id="near-minutes" type="number" step="any" value="3">분 전</label>
<label>먼 시점 <input id="far-minutes" type="number" step="any" value="7">분 전</label>
<button id="apply-range">구간 적용</button><button id="show-all">전체 보기</button>
<p class="note">예: 약 5분 전 발생 → 3~7분 전 구간. 시간 미상 기록은 제외하지 않고 맨 아래에 표시합니다. 전체 원본은 아래에 그대로 보관됩니다.</p>
<p id="filter-error" role="alert"></p><p id="timeline-count" aria-live="polite"></p>
<button id="save-selection">표시 구간 JSON 저장 (LLM용)</button><button id="save-original">전체 원본 JSON 저장</button>
<p class="note">구간 JSON은 유저·서버 응답 로그만 필터링합니다. 문의·DB 근거 등 나머지 자료는 전체를 유지합니다.</p>
<div class="table-wrap"><table><thead><tr><th>출처</th><th>상대 시점</th><th>시각</th><th>기록</th></tr></thead><tbody id="timeline-rows"></tbody></table></div>
<noscript>시간 필터를 사용하려면 JavaScript를 허용하세요. 아래 원본 기록은 그대로 열람할 수 있습니다.</noscript></section>'''
    page += ''.join(sections)
    page += '<section><h2>LLM 분석 지침</h2><pre>' + html.escape(PROMPT) + '</pre></section>'
    page += '<details><summary>원본 통합 JSON — 모든 필드</summary><pre id="case-json">' + html.escape(raw) + '</pre></details>'
    page += f'<p class="note">원본 JSON SHA-256: <span id="original-digest">{digest}</span><br>파일 일관성 확인용이며 서버 진위를 증명하는 서명이 아닙니다.</p></main>'
    page += '<script>' + script + '</script></html>'
    return page, digest


def save_report(bundle, directory=DEFAULT_DIRECTORY):
    """Atomically publish a complete report; never derive a path from raw case text."""
    page, digest = render(bundle)
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    case_id = re.sub(r'[^A-Za-z0-9_-]', '_', bundle['caseId'])[:80] or 'case'
    destination = directory / f'support-{case_id}-{digest[:16]}.html'
    scratch = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory,
                                         prefix='.export-', suffix='.tmp', delete=False) as stream:
            scratch = Path(stream.name)
            stream.write(page)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(scratch, destination)
    finally:
        if scratch is not None:
            scratch.unlink(missing_ok=True)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, default=DEFAULT_DIRECTORY)
    args = parser.parse_args()
    try:
        print(save_report(assemble(args.inputs), args.output))
    except (ValueError, OSError, TypeError, AttributeError, RecursionError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
