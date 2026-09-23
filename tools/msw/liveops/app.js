'use strict';
const screens = [
  ['overview', '개요'], ['journey_funnel', '신규 여정'], ['retention', '리텐션'],
  ['paths', '행동 경로'], ['content_outcomes', '콘텐츠'], ['growth_energy', '성장·에너지'],
  ['economy', '경제'], ['technical_quality', '기술 품질'], ['version_compare', '버전 비교'],
  ['accounts', '사용자·계정'], ['collection', '컬렉션'], ['data_status', '데이터 관리']
];
const $ = id => document.getElementById(id);
const bannerElement = $('banner');
const defaultBanner = bannerElement ? bannerElement.textContent : '';
let token = (location.hash || '').replace(/^#/, '');
try {
  // The fragment is removed below; keep this tab's capability across reloads.
  // A new launch URL replaces any capability left by an earlier server process.
  if (token) sessionStorage.setItem('de-analytics-capability', token);
  else token = sessionStorage.getItem('de-analytics-capability') || '';
} catch (_error) {
  // Storage may be disabled. The entry fragment still authorizes this page.
}
let screen = 'overview';
let generation = 0;
let pageState = null;
let pageLoading = false;
if (token) history.replaceState(null, '', location.pathname + location.search);
const headers = () => ({'Content-Type': 'application/json', 'X-Analytics-Capability': token});
async function api(path, body) {
  const response = await fetch(path, {method: 'POST', headers: headers(), body: JSON.stringify(body)});
  const payload = await response.json();
  if (!payload.ok) throw Error(payload.message || payload.code || '요청 실패');
  return payload;
}
function dayMs(value, end) {
  if (!value) return undefined;
  const [year, month, day] = value.split('-').map(Number);
  const utc = Date.UTC(year, month - 1, day) - 9 * 60 * 60 * 1000;
  return end ? utc + 86400000 : utc;
}
function filters() {
  const value = ['collection', 'data_status', 'activity_windows'].includes(screen) ? {} :
    {from_utc_ms: dayMs($('from').value, false), to_utc_ms: dayMs($('to').value, true)};
  Object.keys(value).forEach(key => value[key] === undefined && delete value[key]);
  if (screen === 'accounts' || screen === 'collection') {
    if ($('query').value) value.query = $('query').value;
  }
  if (screen === 'timeline') value.subject_key = $('query').value;
  return value;
}
function table(rows) {
  const grid = $('grid');
  grid.replaceChildren();
  if (!rows || !rows.length) { $('quality').textContent += ' · 표시할 행 없음'; return; }
  const keys = Object.keys(rows[0]);
  const head = document.createElement('tr');
  keys.forEach(key => { const cell = document.createElement('th'); cell.textContent = key; head.append(cell); });
  const thead = document.createElement('thead'); thead.append(head); grid.append(thead);
  const body = document.createElement('tbody');
  rows.slice(0, 100).forEach(row => {
    const line = document.createElement('tr');
    keys.forEach(key => { const cell = document.createElement('td'); const value = row[key]; cell.textContent = value === undefined || value === null ? '' : typeof value === 'object' ? JSON.stringify(value) : String(value); line.append(cell); });
    body.append(line);
  });
  grid.append(body);
}
function updatePageControls() {
  $('previousPage').disabled = pageLoading || !pageState || pageState.index === 0;
  $('nextPage').disabled = pageLoading || !pageState || pageState.nextCursor == null;
  $('pageStatus').textContent = pageState ? `${pageState.index + 1}페이지` : '';
}
async function loadPage(query, cursors, index) {
  const current = ++generation;
  pageLoading = true;
  updatePageControls();
  try {
    const result = await api('/api/query', {...query, cursor: cursors[index]});
    if (current !== generation) return;
    // Advance only after success. A failed next-page read can retry from the
    // same displayed page, with the filters that produced its cursor.
    pageState = {query, cursors, index, nextCursor: result.next_cursor};
    const flags = (result.quality_flags || []).join(', ') || '추가 품질 표시 없음';
    $('quality').textContent = `기준 ${result.as_of ?? '미상'} · 버전 ${result.metric_version} · ${flags} · 전체 ${result.matched ?? result.rows.length}행 중 이 페이지`;
    $('summary').textContent = JSON.stringify(result.summary, null, 2);
    table(result.rows);
  } catch (error) {
    if (current === generation) throw error;
  } finally {
    if (current === generation) {
      pageLoading = false;
      updatePageControls();
    }
  }
}
async function render() {
  pageState = null;
  return loadPage({metric_id: screen, filters: filters(), page_size: 100}, [null], 0);
}
async function changePage(step) {
  if (pageLoading || !pageState) return;
  const index = pageState.index + step;
  if (index < 0 || (step > 0 && pageState.nextCursor == null)) return;
  const cursors = pageState.cursors.slice();
  if (step > 0) cursors[index] = pageState.nextCursor;
  return loadPage(pageState.query, cursors, index);
}
function setup(ready) {
  const nav = $('nav');
  screens.forEach(([id, label]) => {
    const button = document.createElement('button');
    button.type = 'button'; button.textContent = label; button.dataset.screen = id;
    button.onclick = () => { screen = id; render().catch(show); };
    nav.append(button);
  });
  $('apply').onclick = () => render().catch(show);
  $('previousPage').onclick = () => changePage(-1).catch(show);
  $('nextPage').onclick = () => changePage(1).catch(show);
  $('csv').onclick = () => createReport('csv');
  $('report').onclick = () => createReport('html', 'report.html', 'text/html');
  $('demo').onclick = () => api('/api/dataset/open', {kind: 'demo'}).then(payload => { setDatasetLabel(payload.label); return render(); }).catch(show);
  $('shutdown').onclick = () => api('/api/shutdown', {}).catch(show);
  $('file').onchange = () => {
    const file = $('file').files[0];
    if (!file) return;
    fetch('/api/dataset/open', {method: 'POST', headers: {'Content-Type': 'application/octet-stream', 'X-Analytics-Capability': token}, body: file})
      .then(response => response.json()).then(payload => { if (!payload.ok) throw Error(payload.message || payload.code); setDatasetLabel(payload.label); return render(); }).catch(show);
  };
  setInterval(() => { if (token) fetch('/api/heartbeat', {method: 'POST', headers: headers(), body: '{}'}); }, 20000);
  if (ready) render().catch(show);
  else $('quality').textContent = '자료를 열거나 데모 보기를 누르세요.';
}
function currentReportQuery(format) {
  if (!pageState || pageState.query.metric_id !== screen) throw Error('현재 화면 조회가 완료된 뒤 보고서를 저장하세요.');
  return {metric_id: pageState.query.metric_id, filters: {...pageState.query.filters}, format};
}
function createReport(format, name, type) {
  let query;
  try { query = currentReportQuery(format); }
  catch (error) { show(error); return; }
  api('/api/reports/create', query).then(payload => save(payload, name, type)).catch(show);
}
function setDatasetLabel(label) {
  $('banner').textContent = label === 'SYNTHETIC_TEST_ONLY' ? 'SYNTHETIC_TEST_ONLY 데모 자료입니다.' : label && label !== 'UNKNOWN' ? label : defaultBanner;
}
function save(payload, name, type) {
  const blob = new Blob([payload.body], {type: type || 'text/csv;charset=utf-8'});
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob); link.download = name || (screen + '.csv'); link.click();
}
function show(error) { $('quality').textContent = error.message || String(error); }
fetch('/api/health').then(response => response.json()).then(payload => {
  setDatasetLabel(payload.label);
  setup(payload.ready === true);
}).catch(show);

function durableRate(row, offset) {
  if (!row || row.coverageBasis === 'UNKNOWN' || row.coverageBasis == null) return '미산정';
  if (!row['maturedD' + offset]) return '미산정';
  const rate = row['retentionD' + offset];
  if (rate == null) return '미산정';
  return (Math.round(rate * 1000) / 10) + '%';
}
function renderLocalDurable(viewedAtUtcMs) {
  const analysis = window.LiveOpsAnalysis;
  if (!analysis || !$('durableStatus')) return;
  const scope = $('durableScope').value;
  const stored = localDurable.analysisContext || {scopes: {}};
  const result = analysis.presentDurable(localDurable.other, scope, stored, viewedAtUtcMs);
  localDurableResult = result;
  const end = result.observationEndUtcMsExclusive == null ? '미상' : new Date(result.observationEndUtcMsExclusive).toISOString();
  const opened = result.viewedAtUtcMs == null ? '미상' : new Date(result.viewedAtUtcMs).toISOString();
  const rates = (result.cohorts || []).map(row => row.scope + ' D1 ' + durableRate(row, 1) + ' / D7 ' + durableRate(row, 7)).join(' · ');
  $('durableStatus').textContent = '열람 시각 ' + opened + ' · 관측 종료 ' + end + ' · 근거 ' + (result.coverageBasis || 'UNKNOWN') + (rates ? ' · ' + rates : ' · 리텐션 미산정');
  $('durableCohorts').textContent = JSON.stringify(result.cohorts || [], null, 2);
}
function loadDurableText(text) {
  const analysis = window.LiveOpsAnalysis;
  localDurable = new analysis.Collection();
  for (const doc of analysis.parseDocuments(text)) localDurable.ingest(doc);
  const select = $('durableScope');
  const previous = select.value;
  select.replaceChildren();
  const blank = document.createElement('option');
  blank.value = '';
  blank.textContent = '범위별 판정';
  select.append(blank);
  localDurable.scopes().forEach(scope => {
    const option = document.createElement('option');
    option.value = scope;
    option.textContent = scope;
    select.append(option);
  });
  if ([...select.options].some(option => option.value === previous)) select.value = previous;
  renderLocalDurable(Date.now());
}
let localDurable = window.LiveOpsAnalysis ? new window.LiveOpsAnalysis.Collection() : null;
let localDurableResult = null;
if ($('durableFile') && window.LiveOpsAnalysis) {
  $('durableFile').onchange = () => {
    const file = $('durableFile').files[0];
    if (!file) return;
    file.text().then(loadDurableText).catch(error => { $('durableStatus').textContent = error.message || String(error); });
  };
  $('durableScope').onchange = () => renderLocalDurable(Date.now());
  $('confirmCoverage').onclick = () => {
    const scope = $('durableScope').value;
    const end = Date.parse(($('observationEndUtc').value || '').trim());
    if (!scope) { $('durableStatus').textContent = '확인할 월드·환경을 선택하세요.'; return; }
    if (!Number.isFinite(end)) { $('durableStatus').textContent = '관측 종료는 UTC 시각으로 입력하세요.'; return; }
    const scopes = Object.assign({}, (localDurable.analysisContext || {}).scopes);
    scopes[scope] = {coverageBasis: 'OPERATOR_CONFIRMED', observationEndUtcMsExclusive: end};
    localDurable.analysisContext = {scopes};
    renderLocalDurable(Date.now());
  };
  $('durableCsv').onclick = () => {
    if (!localDurableResult) return;
    const payload = window.LiveOpsAnalysis.durableCsv(localDurableResult);
    save({body: payload.cohorts}, 'durable-cohorts.csv');
  };
  $('durableSave').onclick = () => {
    const bundle = {kind: 'DE_LIVEOPS_BUNDLE', schemaVersion: 1, documents: localDurable.documents(), analysisContext: localDurable.analysisContext || {scopes: {}}};
    save({body: JSON.stringify(bundle, null, 2)}, 'liveops-analysis.json', 'application/json');
  };
}
