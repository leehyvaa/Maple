"""Short-lived, single-export browser downloads. Long-lived keys stay on the server."""
import base64
import hashlib
import hmac
import json
import re
import secrets
import time

from support_case_html import render

TTL_SECONDS = 300


def b64(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip('=')


class SupportDownloads:
    def __init__(self, archive, ingest_token):
        self.archive = archive
        self.key = hmac.new(ingest_token.encode(), b'DE_SUPPORT_BROWSER_V1', hashlib.sha256).digest()

    def issue(self, request):
        required = {'exportId', 'ticketId', 'worldId', 'environment'}
        if not isinstance(request, dict) or set(request) != required or any(
                not isinstance(request[k], str) or not request[k] for k in required):
            raise ValueError('SUPPORT_LINK_REQUEST')
        if self.archive is None:
            raise ValueError('SUPPORT_DISABLED')
        scope = json.dumps([request['worldId'], request['environment']], ensure_ascii=False,
                           sort_keys=True, separators=(',', ':'))
        with self.archive.connect() as db:
            row = db.execute('SELECT sha256 FROM support_cases WHERE export_id=? AND ticket_id=? AND scope=?',
                             (request['exportId'], request['ticketId'], scope)).fetchone()
        if row is None:
            raise ValueError('SUPPORT_NOT_FOUND')
        expiry = int(time.time()) + TTL_SECONDS
        payload = {'v': 1, 'id': request['exportId'], 'sha256': row[0], 'expires': expiry,
                   'nonce': secrets.token_hex(16)}
        body = b64(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode())
        signature = b64(hmac.new(self.key, body.encode(), hashlib.sha256).digest())
        return {'ok': True, 'exportId': request['exportId'], 'ticketId': request['ticketId'],
                'downloadToken': body + '.' + signature, 'expiresAtMs': expiry * 1000}

    def file(self, token, kind):
        if self.archive is None or kind not in ('html', 'json'):
            raise ValueError('SUPPORT_DOWNLOAD_INVALID')
        if not isinstance(token, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,2048}\.[A-Za-z0-9_-]{43}', token):
            raise ValueError('SUPPORT_DOWNLOAD_INVALID')
        body, signature = token.split('.')
        expected = b64(hmac.new(self.key, body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(expected, signature):
            raise ValueError('SUPPORT_DOWNLOAD_INVALID')
        try:
            payload = json.loads(base64.urlsafe_b64decode(body + '=' * (-len(body) % 4)))
        except (ValueError, UnicodeError):
            raise ValueError('SUPPORT_DOWNLOAD_INVALID') from None
        if (not isinstance(payload, dict) or payload.get('v') != 1
                or type(payload.get('expires')) is not int):
            raise ValueError('SUPPORT_DOWNLOAD_INVALID')
        if time.time() >= payload['expires']:
            raise ValueError('SUPPORT_DOWNLOAD_EXPIRED')
        raw, status = self.archive.file(payload['id'])
        if not hmac.compare_digest(status['sha256'], payload['sha256']):
            raise ValueError('SUPPORT_DOWNLOAD_CHANGED')
        name = re.sub(r'[^A-Za-z0-9_-]', '_', status['caseId'])[:80] or 'case'
        if kind == 'html':
            page, _ = render(json.loads(raw))
            raw = page.encode('utf-8')
        return raw, 'support-' + name + '.' + kind


SCRIPT = """'use strict';
let token=location.hash.slice(1);
history.replaceState(null,'',location.pathname);
const status=document.getElementById('status');
if(!token)status.textContent='링크가 없거나 만료되었습니다. 게임에서 다시 다운로드를 요청하세요.';
for(const button of document.querySelectorAll('button')){
 button.disabled=!token;
 button.addEventListener('click',async()=>{
  button.disabled=true;
  try{
   const response=await fetch('/support/download/file',{method:'POST',cache:'no-store',
    headers:{'Content-Type':'application/json','Authorization':'Bearer '+token},
    body:JSON.stringify({format:button.dataset.format})});
   if(!response.ok)throw Error('download');
   const blob=await response.blob(), url=URL.createObjectURL(blob), a=document.createElement('a');
   const match=/filename="([A-Za-z0-9_.-]+)"/.exec(response.headers.get('Content-Disposition')||'');
   a.href=url;a.download=match?match[1]:'support.'+button.dataset.format;a.click();
   setTimeout(()=>URL.revokeObjectURL(url),60000);
   status.textContent='파일을 받았습니다. 브라우저 다운로드 목록을 확인하세요.';
  }catch(e){status.textContent='다운로드하지 못했습니다. 만료되었다면 게임에서 다시 요청하세요.';}
  finally{button.disabled=false;}
 });
}
"""
STYLE = 'body{font:17px/1.6 system-ui;background:#f3f5f8;color:#18243a;padding:32px}main{max-width:720px;margin:auto}button{font:inherit;padding:14px;margin:8px 8px 8px 0}'


def landing():
    script_hash = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    style_hash = base64.b64encode(hashlib.sha256(STYLE.encode()).digest()).decode()
    csp = ("default-src 'none'; script-src 'sha256-" + script_hash + "'; style-src 'sha256-" + style_hash
           + "'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    page = ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>선택한 문의 로그 다운로드</title><style>' + STYLE + '</style><main><h1>문의 로그 다운로드</h1>'
            '<p>게임에서 선택한 문의 한 건의 자료입니다. 링크는 발급 후 5분간 유효합니다.</p>'
            '<p>이 링크를 가진 사람은 해당 자료를 받을 수 있으므로 다른 사람에게 공유하지 마세요.</p>'
            '<button data-format="html">HTML 보고서 다운로드</button><button data-format="json">원본 JSON 다운로드</button>'
            '<p id="status" role="status">받을 파일을 선택하세요.</p></main><script>' + SCRIPT + '</script></html>')
    return page.encode('utf-8'), csp
