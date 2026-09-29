/* Embedded verbatim in offline reports; no network or evaluation of case text. */
(function (root) {
  'use strict';
  const number = x => typeof x === 'number' && Number.isFinite(x);
  const timestamp = x => number(x) && x > 0 && x <= 253402300799999;
  function timeline(bundle) {
    const captured = timestamp(bundle.clientCapturedAtUtcMs) ? bundle.clientCapturedAtUtcMs : null;
    const submitted = timestamp(bundle.submittedAtUtcMs) ? bundle.submittedAtUtcMs : null;
    const anchor = captured ?? submitted;
    const result = [];
    const append = (source, rows) => {
      if (!Array.isArray(rows)) return;
      rows.forEach((data, index) => {
        const row = data && typeof data === 'object' ? data : {};
        let newer = null, older = null;
        if (source === 'CLIENT' && number(row.secondsAgo) && row.secondsAgo >= 0
            && (row.spanSeconds === undefined || (number(row.spanSeconds) && row.spanSeconds >= 0))) {
          newer = row.secondsAgo;
          older = newer + (row.spanSeconds ?? 0);
        } else if (source === 'SERVER' && anchor !== null && timestamp(row.atUtcMs)) {
          newer = older = (anchor - row.atUtcMs) / 1000;
        }
        result.push({source, index, data, newer, older,
          utcMs: source === 'SERVER' && timestamp(row.atUtcMs) ? row.atUtcMs
            : newer !== null && anchor !== null ? anchor - newer * 1000 : null});
      });
    };
    append('CLIENT', bundle.clientTimeline);
    append('SERVER', bundle.serverResponses?.rows);
    result.sort((a, b) => a.newer === null ? (b.newer === null ? 0 : 1)
      : b.newer === null ? -1 : b.newer - a.newer);
    return {rows: result, anchor, captured, submitted};
  }
  function select(rows, near, far) {
    if (near === null && far === null) return rows.slice();
    if (!number(near) || !number(far) || near > far) throw new Error('invalid range');
    // Groups overlap the interval; unknown times remain visible, explicitly marked.
    return rows.filter(row => row.newer === null || (row.older >= near && row.newer <= far));
  }
  function subset(bundle, rows, near, far, digest) {
    const client = rows.filter(r => r.source === 'CLIENT').sort((a,b) => a.index-b.index).map(r => r.data);
    const server = rows.filter(r => r.source === 'SERVER').sort((a,b) => a.index-b.index).map(r => r.data);
    return {...bundle, kind: 'DE_SUPPORT_CASE_FILTERED',
      selection: {nearSeconds: near, farSeconds: far, originalJsonSha256: digest,
        unknownTimeRowsIncluded: rows.filter(r => r.newer === null).length,
        timeBasis: 'FIRST_SEND_CLIENT_CLOCK_UNVERIFIED_OR_LEGACY_SERVER_RECEIPT_APPROXIMATE',
        note: 'Only timeline rows are filtered. Other evidence remains unfiltered. Missing rows are not proof of absence.'},
      clientTimeline: client, serverResponses: {...bundle.serverResponses, rows: server}};
  }
  const api = {timeline, select, subset};
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (typeof document === 'undefined') return;
  const byId = id => document.getElementById(id);
  const bundle = JSON.parse(byId('case-json').textContent);
  const info = timeline(bundle);
  const digest = byId('original-digest').textContent;
  let selected = info.rows, near = null, far = null;
  function time(ms) {
    if (!timestamp(ms)) return '시각 미상';
    return new Date(ms + 9*3600000).toISOString().slice(0,19).replace('T',' ') + ' KST / '
      + new Date(ms).toISOString();
  }
  byId('time-reference').textContent = '문의 접수: ' + time(info.submitted) + '\n'
    + (info.captured !== null ? '최초 전송 시점 (클라이언트 시계·미검증): ' + time(info.captured)
      + (info.submitted !== null ? '\n접수까지의 시각 차이: ' + ((info.submitted-info.captured)/1000).toFixed(1) + '초 (전송 지연 또는 시계 오차).' : '\n서버 접수 시각 미상.')
      : '구버전 기록: 최초 전송 시각이 없어 서버 접수 시각을 근사 기준으로 사용합니다. 재시도·분할 전송 지연만큼 어긋날 수 있습니다.')
    + '\n시간 구간은 최초 전송 기준입니다. 클라이언트 시계 오차가 있으면 서버 기록과 어긋날 수 있으므로 요청 ID도 함께 확인하세요. 음수는 기준 시점 이후입니다. 묶음은 기간이 겹치면 전체를 표시합니다.';
  function display() {
    const body = byId('timeline-rows');
    body.replaceChildren();
    for (const entry of selected) {
      const row = document.createElement('tr');
      const age = entry.newer === null ? '시간 미상' : (entry.newer/60).toFixed(2)
        + (entry.older !== entry.newer ? ' ~ ' + (entry.older/60).toFixed(2) : '') + '분 전';
      const values = [entry.source === 'CLIENT' ? '유저 (미검증)' : '서버 응답', age,
        (entry.source === 'CLIENT' ? '추정 ' : '') + time(entry.utcMs), JSON.stringify(entry.data, null, 2)];
      for (const value of values) {
        const cell = document.createElement('td');
        cell.textContent = value; row.appendChild(cell);
      }
      body.appendChild(row);
    }
    const unknown = selected.filter(r => r.newer === null).length;
    byId('timeline-count').textContent = '표시 ' + selected.length + ' / 전체 ' + info.rows.length
      + '묶음 (유저 ' + selected.filter(r => r.source === 'CLIENT').length + ', 서버 '
      + selected.filter(r => r.source === 'SERVER').length + ', 시간 미상 ' + unknown + ' 포함)';
    byId('filter-error').textContent = '';
  }
  byId('apply-range').addEventListener('click', () => {
    const a = byId('near-minutes').value.trim(), b = byId('far-minutes').value.trim();
    const n = Number(a)*60, f = Number(b)*60;
    if (!a || !b || !number(n) || !number(f) || n > f) {
      byId('filter-error').textContent = '두 숫자를 입력하고 가까운 시점을 먼 시점 이하로 설정해 주세요.'; return;
    }
    near=n; far=f; selected=select(info.rows,near,far); display();
  });
  byId('show-all').addEventListener('click', () => { near=null; far=null; selected=info.rows; display(); });
  function download(value, suffix) {
    const url = URL.createObjectURL(new Blob([JSON.stringify(value,null,2)], {type:'application/json;charset=utf-8'}));
    const link = document.createElement('a'); link.href=url;
    link.download='support-' + String(bundle.caseId).replace(/[^A-Za-z0-9_-]/g,'_').slice(0,80) + suffix + '.json';
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url),1000);
  }
  byId('save-selection').addEventListener('click', () => download(subset(bundle,selected,near,far,digest),'-filtered'));
  byId('save-original').addEventListener('click', () => download(bundle,'-full'));
  display();
})(typeof globalThis === 'object' ? globalThis : this);
