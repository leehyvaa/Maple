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

// ---------------------------------------------------------------------------
// Presentation vocabulary. Numbers come from the Python calculators unchanged;
// this layer only names, formats, and explains them for a first-time reader.
// ---------------------------------------------------------------------------
const KST_MS = 9 * 60 * 60 * 1000;
const SMALL_SAMPLE = 30;
const STEP_LABELS = {
  account_created: '계정 생성', controls_ready: '첫 화면 조작 가능', expedition_started: '첫 탐험 출발',
  settlement_committed: '첫 탐험 정산', second_expedition: '두 번째 탐험 출발'
};
const EVENT_LABELS = {
  account_created: '계정 생성', connection_observed: '접속', account_load_result: '계정 불러오기',
  controls_ready: '첫 화면 준비', tutorial_step_exposed: '안내 표시', tutorial_step_committed: '안내 단계 완료',
  command_observed: '서버 요청', activity_window: '활동 시간', connection_end_observed: '접속 종료',
  expedition_entry_result: '탐험 입장', combat_summary: '전투 요약', expedition_terminal: '탐험 종료',
  settlement_committed: '정산 수령', run_resume_result: '이어하기', replay_observation: '리플레이 관람',
  character_xp_committed: '대원 경험치', expedition_progress_committed: '원정대 레벨업',
  energy_change_observed: '에너지 변화', growth_action_result: '성장 작업', healing_result: '치료',
  economy_detail_committed: '재화 변동', balance_snapshot_observed: '잔액 스냅샷',
  release_exposure: '버전 적용', telemetry_health: '수집 상태'
};
const TECHNICAL_EVENTS = ['command_observed', 'telemetry_health', 'activity_window', 'economy_detail_committed',
  'character_xp_committed', 'energy_change_observed', 'expedition_progress_committed', 'balance_snapshot_observed',
  'release_exposure', 'account_load_result'];
const OUTCOMES = [
  ['success', '성공', 's1'], ['defeat', '패배', 's2'], ['escape', '탈출', 's3'],
  ['cancel', '취소', 's4'], ['unknown', '결과 미상', 'n1'], ['open', '진행 중·미확인', 'n2']
];
const DUNGEON_LABELS = {
  DUN_LOW_FOREST: '초록 이끼 숲', DUN_LOW_RUINS: '잊힌 석문 유적', DUN_LOW_SNOW: '서리바람 오솔길',
  DUN_LOW_LAVA: '붉은 재 동굴', DUN_LOW_UNDERWATER: '바람깎인 절벽길', DUN_MID_FOREST: '엘리니아 심층림',
  DUN_MID_RUINS: '룬 기계 회랑', DUN_MID_SNOW: '빙결 요새', DUN_MID_LAVA: '용암 단층지대',
  DUN_MID_UNDERWATER: '칼바람 협곡', DUN_UP_FOREST: '고대 정령의 숲', DUN_UP_RUINS: '고대 기록 보관소',
  DUN_UP_SNOW: '눈보라 협곡', DUN_UP_LAVA: '마그마 심장부', DUN_UP_UNDERWATER: '폭풍의 첨봉',
  DUN_TOP_FOREST: '세계수의 심연', DUN_TOP_RUINS: '차원의 문 심층부', DUN_TOP_SNOW: '백룡 설봉',
  DUN_TOP_LAVA: '발록의 용광로', DUN_TOP_UNDERWATER: '천공룡의 둥지'
};
const RESOURCE_LABELS = {
  gold: '골드', low_ore: '하급 광석', high_ore: '상급 광석', rare_resource: '희귀 자원',
  scout_ticket: '스카우트권', scout_instant_ticket: '스카우트 즉시완료권', dimension_crystal: '차원 결정',
  dimension_crystal_fragment: '차원 결정 파편', expedition_token: '원정대 토큰',
  promotion_speed_ticket: '승급 즉시완료권', engraving_refine_stone: '마법 각인 정제석',
  MAT_FOREST_ESSENCE: '숲의 정수', MAT_FOREST_ESSENCE_MID: '중급 숲의 정수', MAT_FOREST_ESSENCE_UP: '상급 숲의 정수'
};
const SOURCE_KIND_LABELS = {
  DE_ANALYTICS_BATCH: '게임 분석 이벤트 묶음', DE_ACCOUNT_JOURNAL: '계정 재화 일지(순변화)',
  DE_ACCOUNT_ACTIVITY: '일별 접속 기록', DE_ACCOUNT_EXPORT: '계정 스냅샷',
  DE_ACCOUNT_EXPORT_FAILURE: '계정 스냅샷 실패', DE_LIVEOPS_HEALTH: '서버 상태 보고'
};
const IMPORT_REASON_LABELS = {
  ACCEPTED: '정상 반영', DUPLICATE: '중복이라 무시', CONFLICT: '같은 ID에 다른 내용(충돌)',
  EXCLUDED: '다른 월드·환경이라 제외', UNSUPPORTED_SCHEMA: '지원하지 않는 형식', UNSUPPORTED_KIND: '지원하지 않는 종류',
  EXPLICIT_FAILURE: '게임이 보고한 실패'
};
const PHASE_LABELS = {ATTEMPT: '요청 보냄', SERVER_RESULT: '서버 처리 결과', CLIENT_RESPONSE: '클라이언트가 받은 응답', TIMEOUT: '시간 초과'};
const AUTHORITY_LABELS = {
  SERVER_COMMITTED: '서버 저장 확정', SERVER_OBSERVED: '서버 관측', CLIENT_REPORTED: '클라이언트 보고', LEGACY_IMPORT: '이전 자료'
};
const ENERGY_REASON_LABELS = {LEVEL_UP: '레벨업 충전', NATURAL: '자연 충전', ENTRY: '입장 소모', REFUND: '환불', ITEM: '아이템'};
const PROFILE_LABELS = {ANALYTICS: '분석용 (개인 식별 정보 가림)', OWNER_INSPECTION: '소유자 점검용'};
const FLAGS = {
  SIGNUP_COHORT_ONLY: ['info', '리텐션은 가입한 날로 묶어 계산합니다. 가입 시각이 기록되지 않은 기존 계정은 들어가지 않습니다.'],
  CREATED_UNKNOWN_EXCLUDED: ['warn', '가입 시각을 알 수 없는 계정은 리텐션 계산에서 뺐습니다.'],
  ORDER_INCOMPLETE: ['warn', '일부 플레이어는 단계 기록 순서가 맞지 않아(예: 첫 탐험은 정산하지 않고 다른 탐험만 정산) 중간 단계에서 멈춘 것으로 셌습니다.'],
  FUNNEL_SUBJECT_UNKNOWN: ['warn', '누구의 기록인지 알 수 없는 이벤트는 여정 계산에서 뺐습니다.'],
  REPLAY_EXCLUDED_FROM_RUNS: ['info', '리플레이 관람 기록은 탐험 횟수에 넣지 않았습니다.'],
  LEGACY_RETAINED_SETTLEMENTS: ['info', '계정 스냅샷에서 읽은 예전 탐험 이력이 섞여 있어 “예전 기록”으로 따로 표시했습니다. 이 기록에는 출발 시각이 없습니다.'],
  RUN_TIME_UNKNOWN_EXCLUDED: ['warn', '출발 시각을 모르는 탐험은 기간 조건을 적용할 수 없어 뺐습니다.'],
  HIGH_LEVEL_FIRST_SEEN_IS_NOT_REACH_DATE: ['info', '처음 관측될 때 이미 목표 레벨 이상인 플레이어는 언제 도달했는지 알 수 없어 따로 셉니다.'],
  NET_ONLY: ['warn', '일부 재화는 순변화만 기록되어 획득·소모 총량을 알 수 없습니다.'],
  CONSERVATION_UNKNOWN: ['warn', '일부 거래소 이동은 구매·판매 양쪽 기록이 없어 재화가 보존됐는지 확인하지 못했습니다.'],
  CONSERVATION_MISMATCH: ['error', '거래소 이동 중 구매·판매·수수료 합이 맞지 않는 건이 있습니다. 재화 복사·소실 가능성을 확인하세요.'],
  BALANCE_IDENTITY_MISMATCH: ['error', '“거래 전 잔액 + 획득 − 소모 = 거래 후 잔액”이 맞지 않는 거래가 있습니다. 재화 기록 오류를 확인하세요.'],
  CLIENT_RESPONSE_IS_NOT_COMMIT: ['info', '클라이언트가 받은 응답은 서버 저장 확정의 증거가 아니라서 성공 건수에 넣지 않았습니다.'],
  STORAGE_TIME_UNKNOWN: ['warn', '시각이 없는 저장소 보고가 있어 뺐습니다.'],
  STORAGE_PRODUCER_UNKNOWN: ['warn', '어느 서버가 보냈는지 모르는 저장소 보고는 비교하지 않았습니다.'],
  STORAGE_SNAPSHOT_INCOMPLETE: ['warn', '일부 저장소 보고가 불완전해 비교하지 않았습니다.'],
  STORAGE_BASELINE_MISSING: ['info', '서버마다 첫 보고는 비교할 이전 값이 없어 증가량 계산에서 빠집니다.'],
  STORAGE_GENERATION_CHANGED: ['info', '서버 재시작 등으로 누적값이 초기화된 구간은 증가량에 넣지 않았습니다.'],
  STORAGE_COUNTER_REVERSED: ['warn', '누적 요청 수가 줄어든 구간이 있어 비교하지 않았습니다.'],
  NOT_A_CAUSAL_EFFECT: ['info', '버전별 차이에는 시기·유입 경로 차이가 섞여 있어 버전 때문이라고 단정할 수 없습니다.'],
  SMALL_SAMPLE_DISPLAY_POLICY: ['warn', '30명 미만인 버전이 있어 비교 결과를 믿기 어렵습니다.'],
  PAGE_IS_NOT_THE_POPULATION: ['info', '목록은 100개씩 나눠 보여 줍니다. 전체 건수는 위 숫자 카드를 보세요.'],
  UNION_NOT_SUM: ['info', '겹친 활동 시간은 한 번만 셌습니다.'],
  ACTIVITY_SUBJECT_UNKNOWN: ['warn', '누구의 기록인지 모르는 활동 시간은 따로 셌습니다.']
};
const EMPTY_SUFFIX = '게임이 이 기록을 아직 보내지 않았거나, 선택한 기간에 해당 기록이 없습니다. 화면 구성을 먼저 보고 싶다면 아래 “데모 보기”를 누르세요.';
const INFO = {
  overview: {
    group: '핵심 지표', title: '개요',
    question: '새로 들어온 플레이어가 첫 탐험과 두 번째 탐험까지 이어지는지, 다음 날 다시 오는지를 한 화면에서 봅니다.',
    howto: ['숫자 카드는 선택한 기간에 가입한 신규 플레이어 기준입니다.',
      '막대는 가입한 사람 중 각 단계까지 온 비율입니다. 막대가 크게 줄어드는 곳이 이탈 지점입니다.',
      'D1은 가입 다음 날, D7은 가입 7일 뒤에 다시 플레이한 비율입니다. 아직 그날이 지나지 않은 가입일은 계산하지 않습니다.'],
    chart: '가입 후 단계별 도달률', needs: '계정 생성(account_created) 기록이 필요합니다.'
  },
  journey_funnel: {
    group: '핵심 지표', title: '신규 여정',
    question: '가입부터 두 번째 탐험 출발까지 다섯 단계 중 어디서 가장 많이 빠지는지 봅니다.',
    howto: ['막대 하나 = 그 단계까지 온 사람 수. 길이는 첫 단계(계정 생성) 대비 비율입니다.',
      '“이전 단계 대비”가 가장 낮은 단계가 가장 큰 병목입니다. 표시된 “가장 큰 이탈”부터 살펴보세요.',
      '단계는 순서대로만 인정합니다. 첫 탐험을 정산하지 않았다면 이후 탐험이 있어도 다음 단계로 치지 않습니다.',
      '전환 소요 시간은 다섯 단계를 모두 마친 사람이 가입부터 마지막 단계까지 걸린 시간의 중앙값입니다.'],
    chart: '단계별 도달 인원', needs: '계정 생성·첫 화면 준비·탐험 입장·정산 기록이 필요합니다.'
  },
  retention: {
    group: '핵심 지표', title: '리텐션 (재방문율)',
    question: '같은 날 가입한 사람들(코호트)이 며칠 뒤에도 다시 플레이했는지 봅니다.',
    howto: ['한 줄 = 같은 날 가입한 사람들입니다. 날짜는 한국 시간 기준입니다.',
      '칸의 숫자 = 그 코호트 중 가입 N일 뒤에 탐험·정산 같은 실제 플레이를 한 사람의 비율입니다. 색이 진할수록 높습니다.',
      '“대기” 칸은 아직 그날이 오지 않아 계산할 수 없는 칸입니다. 0%와 다릅니다.',
      '가입자가 30명 미만인 줄은 몇 명만 달라져도 비율이 크게 흔들립니다. 여러 줄의 흐름으로 판단하세요.'],
    chart: '가입일별 재방문율', needs: '가입 시각이 기록된 계정(account_created)과 그 뒤의 플레이 기록이 필요합니다.'
  },
  paths: {
    group: '플레이', title: '행동 경로',
    question: '플레이어 기록이 어떤 순서로 이어지는지(A 다음에 B) 가장 흔한 흐름을 봅니다.',
    howto: ['“A → B”는 한 플레이어의 기록에서 A 바로 다음에 B가 온 경우입니다.',
      '숫자는 그 흐름을 한 번 이상 보인 플레이어 수입니다. 같은 사람이 여러 번 반복해도 1명입니다.',
      '막대 길이는 기록이 있는 전체 플레이어 중 비중입니다. 예상과 다른 흐름이 많다면 그 지점을 살펴보세요.'],
    chart: '가장 많은 흐름 (상위 15개)', needs: '누구의 기록인지 확인되는 게임 분석 이벤트가 필요합니다.'
  },
  content_outcomes: {
    group: '플레이', title: '콘텐츠 (던전 결과)',
    question: '던전별로 몇 번 출발했고, 성공·패배·탈출·취소 중 어떻게 끝났는지 봅니다.',
    howto: ['막대 하나 = 던전 하나(밸런스 버전별로 나뉨). 색 조각의 길이는 결과별 비율입니다.',
      '“종결 기준 성공률”은 결과가 확인된 탐험 중 성공 비율, “출발 기준 성공률”은 출발한 탐험 전체 중 성공 비율입니다.',
      '“진행 중·미확인”은 아직 결과 기록이 없는 탐험입니다. 실패로 세지 않습니다.',
      '같은 등급에서 성공률이 유독 낮은 던전은 난이도 조정 후보입니다.'],
    chart: '던전별 결과 비율', needs: '탐험 입장·종료·정산 기록이 필요합니다.'
  },
  growth_energy: {
    group: '플레이', title: '성장·에너지',
    question: '탐험 보상 경험치가 실제로 얼마나 반영됐는지, 에너지가 어떻게 충전됐는지 봅니다.',
    howto: ['획득 경험치 = 보상으로 계산된 양, 적용 경험치 = 실제로 대원에게 들어간 양입니다.',
      '둘의 차이(상한 초과분)가 크면 레벨·상한에 막혀 보상이 버려지고 있다는 뜻입니다.',
      '에너지 표의 적용량이 요청량보다 작으면 에너지가 최대치에 걸려 충전분 일부가 사라진 것입니다.'],
    chart: '경험치 반영 비율', needs: '대원 경험치 반영(character_xp_committed)이나 에너지 변화(energy_change_observed) 기록이 필요합니다.'
  },
  economy: {
    group: '경제·운영', title: '경제 (재화 흐름)',
    question: '재화가 얼마나 들어오고(획득) 나갔는지(소모), 그래서 게임 안에 쌓이는지 줄어드는지 봅니다.',
    howto: ['순증감 = 획득 − 소모입니다. 양수가 계속 크면 그 재화가 게임 안에 쌓이는 중입니다(물가 상승 주의).',
      '“총량 기록”이 있는 재화만 획득·소모를 따로 알 수 있습니다. “순변화만” 재화는 합계 변화만 압니다.',
      '잔액 검산 “일치”는 모든 거래에서 “거래 전 잔액 + 획득 − 소모 = 거래 후 잔액”이 맞았다는 뜻입니다.',
      '재화마다 단위가 달라 재화끼리 막대 길이를 비교하지 않습니다. 각 줄 안의 획득·소모 비율만 보세요.'],
    chart: '재화별 획득·소모', needs: '재화 변동 기록(계정 재화 일지 또는 economy_detail_committed)이 필요합니다.'
  },
  technical_quality: {
    group: '경제·운영', title: '기술 품질',
    question: '게임 서버 요청이 제대로 처리됐는지, 저장소를 얼마나 쓰는지 봅니다.',
    howto: ['서버 저장 확정 성공 = 서버가 요청을 처리하고 저장까지 끝낸 건수입니다.',
      '클라이언트 응답 기록은 화면이 응답을 받았다는 뜻일 뿐, 서버 저장 확정의 증거는 아닙니다.',
      '저장소 요청 증가량은 서버가 보고한 누적 요청 수의 증가분입니다. 서버 재시작처럼 비교할 수 없는 구간은 따로 셉니다.',
      '아래 표는 요청 기록 하나하나입니다. “시간 초과”가 늘면 서버 지연을 의심하세요.'],
    chart: '', needs: '서버 요청 기록(command_observed)이나 서버 상태 보고가 필요합니다.'
  },
  version_compare: {
    group: '경제·운영', title: '버전 비교',
    question: '밸런스 버전별로 몇 명이 플레이했는지 비교합니다.',
    howto: ['막대 = 그 버전에서 기록이 남은 서로 다른 플레이어 수입니다.',
      '버전 간 차이에는 시기·유입 경로 차이가 섞여 있어 버전 때문이라고 단정할 수 없습니다.',
      '30명 미만인 버전은 비교에 쓰지 마세요.'],
    chart: '버전별 플레이어 수', needs: '밸런스 버전이 붙은 이벤트가 필요합니다.'
  },
  accounts: {
    group: '조회·관리', title: '사용자·계정',
    question: '어떤 계정이 언제 활동했는지, 그리고 계정 스냅샷(특정 시점에 읽어 온 계정 상태)을 찾아봅니다.',
    howto: ['위 표 = 선택한 기간에 어떤 기록으로든 관측된 계정입니다. 최근에 활동한 계정이 위에 옵니다.',
      '“플레이한 날”은 탐험·정산 같은 실제 플레이가 있던 날(한국 시간), “접속한 날(예전 방식)”은 이벤트 수집 전부터 남던 하루 접속 기록(UTC)입니다.',
      '분석용 자료에서는 개인정보 보호를 위해 이름 대신 암호화된 사용자 키만 보입니다. 검색칸에 키 일부를 넣으면 그 계정만 봅니다.',
      '스냅샷은 접속 중인 계정마다 하루 한 번 자동으로 저장됩니다. 아래 상세 표가 스냅샷 목록이며, 읽기 상태 “일부”는 일부 항목을 읽지 못했다는 뜻입니다.'],
    chart: '관측된 계정 (최근 활동 순)', needs: '게임 분석 이벤트, 계정 재화 일지, 접속 기록, 계정 스냅샷 중 하나라도 있어야 합니다.', query: '사용자 키 검색'
  },
  collection: {
    group: '조회·관리', title: '컬렉션 (대원·장비)',
    question: '플레이어들이 가진 대원과 장비를 레벨·전투력이 높은 순서로 봅니다.',
    howto: ['대원은 레벨, 장비는 전투력(없으면 장비 레벨) 기준으로 높은 순서입니다.',
      '한 번에 100개씩 보이며 표 아래 페이지 버튼으로 넘깁니다.',
      '검색칸에 ID 일부를 넣고 “조건 적용”을 누르면 해당 대원·장비만 봅니다.'],
    chart: '', needs: '계정 스냅샷(DE_ACCOUNT_EXPORT) 기록이 필요합니다.', query: 'ID 검색'
  },
  data_status: {
    group: '조회·관리', title: '데이터 관리',
    question: '지금 열린 자료가 무엇으로 이루어졌고, 몇 건이 정상으로 들어왔는지 확인합니다.',
    howto: ['원본 기록 종류별 건수는 수집 서버에서 받은 기록의 종류와 양입니다.',
      '가져오기 결과의 “중복”은 이미 받은 기록이라 무시한 것, “충돌”은 같은 ID인데 내용이 다른 기록입니다.',
      '자료 기준 시각은 분석이 인정하는 마지막 기록 시각입니다. 리텐션 등은 이 시각까지만 계산합니다.'],
    chart: '원본 기록 종류별 건수', needs: '열린 자료가 없습니다.'
  }
};
const GLOSSARY = [
  ['코호트', '같은 날 가입한 플레이어 묶음. 리텐션은 코호트별로 계산합니다.'],
  ['D1 / D7 리텐션', '가입 1일(7일) 뒤 그날에 실제 플레이를 한 사람의 비율. “다시 왔는가”의 대표 지표입니다.'],
  ['퍼널 (여정)', '가입 → 첫 화면 → 첫 탐험 → 정산 → 두 번째 탐험처럼 정해진 단계를 차례로 통과한 인원의 흐름.'],
  ['이탈', '한 단계에 도달했지만 다음 단계로 가지 않은 사람.'],
  ['기준 시각 (as of)', '자료가 인정하는 마지막 기록 시각. 그 뒤의 일은 아직 모르는 것으로 봅니다.'],
  ['대기 (미성숙)', '아직 계산할 날이 오지 않은 칸. 0%가 아닙니다.'],
  ['종결 / 정산', '종결은 탐험이 끝난 결과(성공·패배·탈출·취소), 정산은 그 보상을 실제로 받은 기록입니다.'],
  ['총량(gross) / 순변화(net)', '총량은 획득과 소모를 따로 센 값, 순변화는 획득 − 소모 합계만 있는 값입니다.'],
  ['잔액 검산', '거래 전 잔액 + 획득 − 소모가 거래 후 잔액과 같은지 확인하는 것. 틀리면 재화 기록 오류입니다.'],
  ['서버 저장 확정', '서버가 처리하고 저장까지 끝낸 기록. 클라이언트 보고보다 믿을 수 있습니다.'],
  ['표본 적음', '대상이 30명 미만이라 비율이 우연에 크게 흔들리는 상태.'],
  ['사용자 키', '분석용 자료에서 플레이어를 구분하는 암호화된 값. 실제 계정 이름으로 되돌릴 수 없습니다.'],
  ['계정 스냅샷', '저장된 계정 상태(대원·장비·탐험 기록 등)를 한 시점에 읽어 온 기록. 접속 중인 계정마다 하루 한 번 자동으로 남습니다.']
];

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}
function setWidth(node, ratio) {
  const value = Math.max(0, Math.min(1, Number(ratio) || 0));
  if (node.style) node.style.width = (value * 100).toFixed(2) + '%';
}
function isNumber(value) { return typeof value === 'number' && Number.isFinite(value); }
function num(value) { return isNumber(value) ? value.toLocaleString('ko-KR', {maximumFractionDigits: 1}) : '–'; }
function signed(value) { return isNumber(value) ? (value > 0 ? '+' : value < 0 ? '−' : '') + num(Math.abs(value)) : '–'; }
function pct(value) {
  if (value === 'IMMATURE') return '대기';
  return isNumber(value) ? (value * 100).toFixed(1).replace(/\.0$/, '') + '%' : '–';
}
function msValue(value) {
  const number = typeof value === 'string' && /^\d+$/.test(value) ? Number(value) : value;
  return isNumber(number) ? number : null;
}
function dateTime(value) {
  const ms = msValue(value);
  if (ms === null) return '미상';
  const text = new Date(ms + KST_MS).toISOString();
  return text.slice(0, 10) + ' ' + text.slice(11, 16);
}
function kstDay(index) {
  if (!isNumber(index)) return '미상';
  const date = new Date(index * 86400000);
  return date.toISOString().slice(0, 10) + ' (' + '일월화수목금토'[date.getUTCDay()] + ')';
}
function duration(ms) {
  if (!isNumber(ms)) return '–';
  const seconds = Math.round(ms / 1000);
  if (seconds < 60) return seconds + '초';
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return minutes + '분';
  const hours = Math.floor(minutes / 60);
  if (hours < 48) return hours + '시간' + (minutes % 60 ? ' ' + (minutes % 60) + '분' : '');
  return (hours / 24).toFixed(1) + '일';
}
function ident(value) {
  const text = value === undefined || value === null ? '' : String(value);
  return /^[0-9a-f]{40,}$/i.test(text) ? text.slice(0, 10) + '…' : text;
}
function label(map, value) { return value === undefined || value === null || value === '' ? '–' : map[value] || String(value); }
function eventLabel(name) { return EVENT_LABELS[name] || name; }
function dungeonLabel(id) { return id ? DUNGEON_LABELS[id] || id : '던전 미상'; }
function resourceLabel(id) {
  const text = String(id || '');
  const tail = text.split('.').pop();
  return RESOURCE_LABELS[tail] || tail || '재화 미상';
}
function field(value, render) { return value === undefined || value === null ? '–' : render(value); }

// Columns for the detail table. Keys are the calculator's own field names so
// the CSV/HTML report and this table describe the same population.
const COLUMNS = {
  overview: [['step', '단계', value => label(STEP_LABELS, value)], ['users', '도달 인원', num, true],
    ['from_first', '첫 단계 대비', pct, true], ['from_previous', '이전 단계 대비', pct, true]],
  retention: [['cohort_day', '가입일', kstDay], ['users', '가입자', num, true]].concat([1, 3, 7, 14, 30].map(offset => [
    'd' + offset, 'D' + offset + ' (복귀/대상)', (value, row) => value === 'IMMATURE' ? '대기' :
      num(row['returned_d' + offset]) + '/' + num(row['eligible_d' + offset]) + '명 · ' + pct(value), true]),
  // The combined D-columns above already show these counts.
  [1, 3, 7, 14, 30].flatMap(offset => [['eligible_d' + offset, null], ['returned_d' + offset, null]])),
  paths: [['edge', '흐름', value => String(value).split('->').map(eventLabel).join(' → ')], ['users', '플레이어 수', num, true]],
  content_outcomes: [['dungeon_id', '던전', dungeonLabel], ['balance_version', '버전', value => value || '미상'],
    ['starts', '출발', num, true], ['success', '성공', num, true], ['defeat', '패배', num, true], ['escape', '탈출', num, true],
    ['cancel', '취소', num, true], ['unknown', '결과 미상', num, true], ['open', '진행 중·미확인', num, true],
    ['terminal_success_rate', '종결 기준 성공률', pct, true], ['start_success_rate', '출발 기준 성공률', pct, true],
    ['legacy', '예전 기록', value => value ? '예' : '아니오']],
  growth_energy: [['users', '대상 플레이어', num, true], ['source_xp', '획득 경험치', num, true],
    ['applied_xp', '적용 경험치', num, true], ['capped_xp', '상한 초과로 버려짐', num, true],
    // Meaningful only with a target_level filter, which this screen does not offer.
    ['reached', null]],
  economy: [['resource_id', '재화', value => resourceLabel(value) + ' (' + value + ')'], ['net', '순증감', signed, true],
    ['gross_in', '획득 총량', num, true], ['gross_out', '소모 총량', num, true],
    ['gross_transactions', '총량 기록 거래', num, true], ['net_only', '순변화만 기록된 거래', num, true],
    ['identity_ok', '잔액 검산', value => value === true ? '일치' : value === false ? '불일치' : '확인 불가'],
    // A single transaction's balances are not the population's stock; the
    // calculator already blanks them for any multi-transaction resource.
    ['opening', null], ['closing', null]],
  technical_quality: [['phase', '단계', value => label(PHASE_LABELS, value)], ['outcome', '결과', value => value || '–'],
    ['authority', '기록 출처', value => label(AUTHORITY_LABELS, value)]],
  version_compare: [['balance_version', '밸런스 버전', value => value || '미상'], ['users', '플레이어 수', num, true]],
  accounts: [['display_label', '표시 이름', value => value || '(분석용 자료라 가려짐)'], ['subject_key', '사용자 키', ident],
    ['observed_at_ms', '읽은 시각', dateTime], ['export_id', '스냅샷 ID', ident],
    ['read_status', '읽기 상태', value => value === 'READABLE' ? '전체' : value === 'PARTIAL' ? '일부' : value || '–']],
  collection: [['item_kind', '종류', value => value === 'character' ? '대원' : value === 'equipment' ? '장비' : value || '–'],
    ['item_id', '대원·장비 ID', ident], ['sort_value', '레벨·전투력', num, true], ['subject_key', '소유자 키', ident]],
  data_status: [['channel', '구분', value => value === 'import' ? '가져오기' : value === 'account_export' ? '계정 스냅샷' : value],
    ['reason', '결과', value => label(IMPORT_REASON_LABELS, value)], ['count', '건수', num, true], ['note', '메모', value => value || '']]
};
COLUMNS.journey_funnel = COLUMNS.overview;

function table(rows, columns) {
  const grid = $('grid');
  grid.replaceChildren();
  if (!rows || !rows.length) {
    const body = el('tbody');
    const line = el('tr');
    line.append(el('td', 'empty', '표시할 행이 없습니다.'));
    body.append(line);
    grid.append(body);
    return;
  }
  const known = columns || [];
  const hidden = known.filter(column => column[1] === null).map(column => column[0]);
  const keys = known.filter(column => column[1] !== null).map(column => column[0]).filter(key => key in rows[0]);
  Object.keys(rows[0]).forEach(key => { if (!keys.includes(key) && !hidden.includes(key)) keys.push(key); });
  const spec = key => known.find(column => column[0] === key) || [key, key, value => typeof value === 'object' ? JSON.stringify(value) : String(value), false];
  const head = el('tr');
  keys.forEach(key => {
    const cell = el('th', spec(key)[3] ? 'num' : '', spec(key)[1]);
    cell.dataset.key = key;
    cell.title = key;
    head.append(cell);
  });
  const thead = el('thead'); thead.append(head); grid.append(thead);
  const body = el('tbody');
  rows.slice(0, 100).forEach(row => {
    const line = el('tr');
    keys.forEach(key => {
      const [, , format, numeric] = spec(key);
      const value = row[key];
      const cell = el('td', numeric ? 'num' : '', value === undefined || value === null ? '–' : format(value, row));
      if (typeof value === 'string' && value.length > 24) cell.title = value;
      line.append(cell);
    });
    body.append(line);
  });
  grid.append(body);
}

// ---------------------------------------------------------------------------
// Screen pieces: KPI tiles, quality notices, and simple HTML bar charts.
// ---------------------------------------------------------------------------
function kpi(title, value, note, tone) {
  const card = el('div', 'kpi' + (tone ? ' ' + tone : ''));
  card.append(el('div', 'kpi-label', title), el('div', 'kpi-value', value));
  if (note) card.append(el('div', 'kpi-note', note));
  return card;
}
function notice(level, text, code) {
  const box = el('div', 'notice ' + level);
  box.append(el('span', 'notice-icon', level === 'error' ? '✕' : level === 'warn' ? '!' : 'i'));
  const body = el('div', 'notice-body');
  body.append(el('span', 'notice-kind', level === 'error' ? '문제' : level === 'warn' ? '주의' : '참고'), el('span', '', text));
  if (code) body.append(el('code', 'notice-code', code));
  box.append(body);
  return box;
}
function legend(items) {
  const box = $('legend');
  box.replaceChildren();
  items.forEach(([name, tone]) => {
    const item = el('span', 'legend-item');
    item.append(el('span', 'swatch ' + tone), el('span', '', name));
    box.append(item);
  });
}
function barRow(options) {
  const row = el('div', 'bar-row' + (options.className ? ' ' + options.className : ''));
  const head = el('div', 'bar-label');
  head.append(el('span', 'bar-name', options.label));
  if (options.badge) head.append(el('span', 'badge ' + (options.badgeTone || ''), options.badge));
  if (options.sub) head.append(el('span', 'bar-sub', options.sub));
  const track = el('div', 'bar-track');
  const fill = el('div', 'bar-fill ' + (options.tone || 's1'));
  setWidth(fill, options.ratio);
  track.append(fill);
  if (options.title) row.title = options.title;
  row.append(head, track, el('div', 'bar-value', options.value));
  return row;
}
function stackRow(options) {
  const row = el('div', 'bar-row stack');
  const head = el('div', 'bar-label');
  head.append(el('span', 'bar-name', options.label));
  if (options.badge) head.append(el('span', 'badge', options.badge));
  if (options.sub) head.append(el('span', 'bar-sub', options.sub));
  const track = el('div', 'bar-track stacked');
  const total = options.parts.reduce((sum, part) => sum + (part.value || 0), 0);
  options.parts.forEach(part => {
    if (!part.value || !total) return;
    const ratio = part.value / total;
    const piece = el('div', 'seg ' + part.tone, ratio >= 0.14 ? pct(ratio) : '');
    setWidth(piece, ratio);
    piece.title = part.name + ' ' + num(part.value) + ' (' + pct(ratio) + ')';
    track.append(piece);
  });
  row.append(head, track, el('div', 'bar-value', options.value));
  return row;
}
function emptyState(info) {
  const box = el('div', 'empty-state');
  box.append(el('strong', '', '아직 이 화면에 보여 줄 기록이 없습니다.'), el('p', '', info.needs + ' ' + EMPTY_SUFFIX));
  return box;
}
function miniTable(headers, rows) {
  const wrap = el('div', 'table mini');
  const grid = el('table');
  const head = el('tr');
  headers.forEach(([name, numeric]) => head.append(el('th', numeric ? 'num' : '', name)));
  const thead = el('thead'); thead.append(head);
  const body = el('tbody');
  rows.forEach(row => {
    const line = el('tr');
    row.forEach((value, index) => line.append(el('td', headers[index][1] ? 'num' : '', value)));
    body.append(line);
  });
  grid.append(thead, body);
  wrap.append(grid);
  return wrap;
}
function subheading(text) { return el('h4', 'subhead', text); }

function funnelBars(rows) {
  const box = el('div', 'bars');
  let worst = -1;
  rows.forEach((row, index) => {
    if (index > 0 && isNumber(row.from_previous) && (worst < 0 || row.from_previous < rows[worst].from_previous)) worst = index;
  });
  rows.forEach((row, index) => {
    const previous = index > 0 ? rows[index - 1].users : null;
    const lost = isNumber(previous) && isNumber(row.users) ? previous - row.users : null;
    box.append(barRow({
      label: (index + 1) + '. ' + label(STEP_LABELS, row.step),
      sub: index === 0 ? '출발점' : '이전 단계 대비 ' + pct(row.from_previous) + (lost ? ' · ' + num(lost) + '명 이탈' : ''),
      badge: index === worst && row.from_previous < 1 ? '가장 큰 이탈' : '', badgeTone: 'warn',
      ratio: row.from_first, value: num(row.users) + '명 · ' + pct(row.from_first),
      title: label(STEP_LABELS, row.step) + ': ' + num(row.users) + '명'
    }));
  });
  return box;
}
function heatLevel(value) {
  if (!isNumber(value)) return 'na';
  if (value <= 0) return 'h0';
  return 'h' + Math.min(6, Math.ceil(value / 0.1));
}
function retentionHeatmap(rows) {
  const wrap = el('div', 'table heat-wrap');
  const grid = el('table', 'heatmap');
  const head = el('tr');
  ['가입일', '가입자', 'D1', 'D3', 'D7', 'D14', 'D30'].forEach((name, index) => head.append(el('th', index ? 'num' : '', name)));
  const thead = el('thead'); thead.append(head);
  const body = el('tbody');
  rows.forEach(row => {
    const line = el('tr');
    line.append(el('td', '', kstDay(row.cohort_day)));
    line.append(el('td', 'num' + (row.users < SMALL_SAMPLE ? ' small' : ''), num(row.users) + '명'));
    [1, 3, 7, 14, 30].forEach(offset => {
      const value = row['d' + offset];
      const cell = el('td', 'heat ' + (value === 'IMMATURE' ? 'pending' : heatLevel(value)), pct(value));
      cell.title = value === 'IMMATURE' ? '아직 가입 ' + offset + '일 뒤가 지나지 않았습니다.' :
        '가입 ' + offset + '일 뒤 복귀 ' + num(row['returned_d' + offset]) + '명 / 대상 ' + num(row['eligible_d' + offset]) + '명';
      line.append(cell);
    });
    body.append(line);
  });
  grid.append(thead, body);
  wrap.append(grid);
  return wrap;
}
function heatLegend() {
  const box = el('div', 'heat-scale');
  box.append(el('span', 'muted', '낮음'));
  ['h0', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'].forEach(level => box.append(el('span', 'heat-chip ' + level)));
  box.append(el('span', 'muted', '높음 (60% 이상)'), el('span', 'heat-chip pending'), el('span', 'muted', '대기 = 아직 그날이 오지 않음'));
  return box;
}

// Each renderer fills the KPI row and the chart card for one screen.
const RENDER = {
  overview(result, kpis, chart) {
    const summary = result.summary || {};
    const funnel = summary.funnel || result.rows || [];
    const step = name => funnel.find(row => row.step === name) || {};
    const mature = summary.retention || [];
    const latest = mature[mature.length - 1];
    const latestD7 = mature.filter(row => isNumber(row.d7)).pop();
    kpis.append(
      kpi('신규 가입', num(summary.new_users) + '명', '선택한 기간에 계정을 만든 플레이어'),
      kpi('첫 탐험 출발', pct(step('expedition_started').from_first), num(step('expedition_started').users) + '명이 첫 던전에 들어감'),
      kpi('첫 탐험 정산', pct(step('settlement_committed').from_first), num(step('settlement_committed').users) + '명이 첫 보상을 받음'),
      kpi('두 번째 탐험', pct(step('second_expedition').from_first), '핵심 반복 루프에 들어온 비율'),
      kpi('최근 D1 재방문', latest ? pct(latest.d1) : '–', latest ? kstDay(latest.cohort_day) + ' 가입자 기준' : '계산 가능한 가입일이 아직 없음'),
      kpi('최근 D7 재방문', latestD7 ? pct(latestD7.d7) : '–', latestD7 ? kstDay(latestD7.cohort_day) + ' 가입자 기준' : '가입 7일이 지난 날이 아직 없음'),
      kpi('관측된 계정', num(summary.observed_accounts) + '개', summary.last_seen_ms == null ? '기존 계정 포함, 어떤 기록이든 남긴 계정' :
        '마지막 활동 ' + dateTime(summary.last_seen_ms)));
    if (!summary.new_users) {
      chart.append(emptyState(INFO.overview));
      if (summary.observed_accounts) {
        chart.append(el('p', 'muted', '이 기간에 가입 기록은 없지만 활동한 계정 ' + num(summary.observed_accounts) +
          '개가 있습니다(기존 계정 등). 신규 여정에는 들어가지 않으니 “사용자·계정” 화면에서 활동을 확인하세요.'));
      }
      return;
    }
    chart.append(funnelBars(funnel));
    if (mature.length) {
      chart.append(subheading('최근 가입일의 재방문율 (계산 가능한 날만)'));
      chart.append(miniTable([['가입일'], ['D1', true], ['D7', true]],
        mature.slice(-7).reverse().map(row => [kstDay(row.cohort_day), pct(row.d1), row.d7 === 'IMMATURE' ? '대기' : pct(row.d7)])));
    }
  },
  journey_funnel(result, kpis, chart) {
    const summary = result.summary || {};
    const rows = result.rows || [];
    const last = rows[rows.length - 1] || {};
    kpis.append(
      kpi('여정 시작 인원', num(result.observed_users) + '명', '선택한 기간에 계정을 만든 사람'),
      kpi('끝까지 온 비율', pct(last.from_first), num(last.users) + '명이 ' + label(STEP_LABELS, last.step) + '까지 도달'),
      kpi('전환 소요 시간 (중앙값)', duration(summary.median_converted_ms), '가입부터 마지막 단계까지', 'text'),
      kpi('순서가 맞지 않은 인원', num(summary.incomplete_users) + '명', '기록 순서 문제로 중간에서 멈춘 것으로 셈', summary.incomplete_users ? 'warn' : ''),
      kpi('아직 진행 중', num(summary.immature_users) + '명', '관찰 기간이 남아 결과가 바뀔 수 있음'));
    if (!result.observed_users) { chart.append(emptyState(INFO.journey_funnel)); return; }
    chart.append(funnelBars(rows));
  },
  retention(result, kpis, chart) {
    const rows = result.rows || [];
    const summary = result.summary || {};
    kpis.append(
      kpi('가입일 수 (코호트)', num(rows.length) + '개', '한 줄이 하루치 가입자'),
      kpi('대상 가입자', num(result.observed_users) + '명', '가입 시각이 확인된 사람'),
      kpi('가입 시각 미상 제외', num(summary.excluded_unknown_created) + '명', '기존 계정 등 가입 시각을 모르는 사람', summary.excluded_unknown_created ? 'warn' : ''),
      kpi('계산 기준 시각', dateTime(summary.as_of), '이 시각까지 지난 날만 계산 (한국 시간)', 'text'));
    if (!rows.length) { chart.append(emptyState(INFO.retention)); return; }
    chart.append(heatLegend(), retentionHeatmap(rows));
  },
  paths(result, kpis, chart) {
    const rows = (result.rows || []).slice().sort((left, right) => right.users - left.users);
    kpis.append(
      kpi('기록이 있는 플레이어', num(result.observed_users) + '명', '누구의 기록인지 확인된 사람'),
      kpi('서로 다른 흐름', num(result.matched ?? rows.length) + '가지', 'A → B 조합의 종류'));
    if (!rows.length) { chart.append(emptyState(INFO.paths)); return; }
    // Request/bookkeeping records sit between every gameplay step and would
    // crowd out the flows a reader cares about. The table keeps all edges.
    const play = rows.filter(row => !String(row.edge).split('->').some(name => TECHNICAL_EVENTS.includes(name)));
    const shown = play.length ? play : rows;
    const box = el('div', 'bars');
    const base = result.observed_users || shown[0].users || 1;
    shown.slice(0, 15).forEach(row => {
      const [from, to] = String(row.edge).split('->');
      box.append(barRow({label: eventLabel(from) + ' → ' + eventLabel(to), sub: from + ' → ' + to, ratio: row.users / base,
        value: num(row.users) + '명'}));
    });
    if (play.length && play.length < rows.length) {
      chart.append(el('p', 'muted', '서버 요청·재화 변동·경험치·에너지처럼 플레이 사이사이에 남는 기록이 들어간 흐름 ' +
        num(rows.length - play.length) + '가지는 그림에서 뺐습니다. 상세 표에는 모두 있습니다.'));
    }
    chart.append(box);
  },
  content_outcomes(result, kpis, chart) {
    const summary = result.summary || {};
    const rows = (result.rows || []).slice().sort((left, right) =>
      String(left.dungeon_id).localeCompare(String(right.dungeon_id)) || String(left.balance_version).localeCompare(String(right.balance_version)));
    kpis.append(
      kpi('던전·버전 묶음', num(rows.length) + '개', '아래 막대 한 줄씩'),
      kpi('리플레이 관람 (제외)', num(summary.replay_observations) + '건', '탐험 횟수에 넣지 않은 관람 기록'),
      kpi('출발 시각 미상 제외', num(summary.excluded_unknown_time) + '건', '기간 조건을 적용할 수 없어 뺀 탐험', summary.excluded_unknown_time ? 'warn' : ''));
    if (!rows.length) { chart.append(emptyState(INFO.content_outcomes)); return; }
    legend(OUTCOMES.map(([, name, tone]) => [name, tone]));
    const box = el('div', 'bars');
    rows.forEach(row => box.append(stackRow({
      label: dungeonLabel(row.dungeon_id),
      badge: row.legacy ? '예전 기록' : '',
      sub: (row.balance_version || '버전 미상') + ' · 출발 ' + num(row.starts) + '회' + (row.starts < SMALL_SAMPLE ? ' · 표본 적음' : ''),
      parts: OUTCOMES.map(([key, name, tone]) => ({name, tone, value: row[key]})),
      value: '종결 기준 성공률 ' + pct(row.terminal_success_rate)
    })));
    chart.append(box);
  },
  growth_energy(result, kpis, chart) {
    const summary = result.summary || {};
    const energy = summary.energy || [];
    kpis.append(
      kpi('대상 플레이어', num(result.observed_users) + '명', '경험치 기록이 있는 사람'),
      kpi('획득 경험치', num(summary.source_xp), '보상으로 계산된 양'),
      kpi('적용 경험치', num(summary.applied_xp), '실제로 대원에게 들어간 양'),
      kpi('상한 초과로 버려짐', num(summary.capped_xp), isNumber(summary.source_xp) && summary.source_xp ?
        '획득의 ' + pct(summary.capped_xp / summary.source_xp) : '', summary.capped_xp ? 'warn' : ''),
      kpi('마지막 에너지', num(summary.energy_end), '가장 최근 에너지 기록의 잔량'));
    if (!summary.source_xp && !energy.length) { chart.append(emptyState(INFO.growth_energy)); return; }
    if (summary.source_xp) {
      legend([['적용됨', 's1'], ['상한 초과로 버려짐', 's2']]);
      const box = el('div', 'bars');
      box.append(stackRow({label: '경험치', sub: '획득 ' + num(summary.source_xp),
        parts: [{name: '적용됨', tone: 's1', value: summary.applied_xp}, {name: '상한 초과', tone: 's2', value: summary.capped_xp}],
        value: '적용 ' + pct(summary.applied_xp / summary.source_xp)}));
      chart.append(box);
    }
    if (energy.length) {
      chart.append(subheading('최근 에너지 변화 (최신 10건)'));
      chart.append(miniTable([['사유'], ['변화 전', true], ['변화 후', true], ['요청량', true], ['적용량', true]],
        energy.slice(-10).reverse().map(item => [label(ENERGY_REASON_LABELS, item.reason), num(item.before), num(item.after),
          num(item.requested), num(item.applied)])));
    }
  },
  economy(result, kpis, chart) {
    const rows = result.rows || [];
    const transfers = (result.summary || {}).transfers || [];
    const gross = rows.filter(row => row.gross_transactions > 0).length;
    const failed = rows.filter(row => row.identity_ok === false).length;
    kpis.append(
      kpi('기록된 재화 종류', num(rows.length) + '종', '골드·광석·티켓 등'),
      kpi('획득·소모를 아는 재화', num(gross) + '종', '총량 기록이 있는 재화', gross < rows.length ? 'warn' : ''),
      kpi('잔액 검산 불일치', num(failed) + '종', failed ? '재화 기록 오류 확인 필요' : '불일치 없음', failed ? 'error' : ''),
      kpi('거래소 이동 검산', num(transfers.length) + '건', '구매·판매·수수료 합 확인'));
    if (!rows.length) { chart.append(emptyState(INFO.economy)); return; }
    legend([['획득', 's1'], ['소모', 's2']]);
    const box = el('div', 'econ');
    rows.forEach(row => {
      const line = el('div', 'econ-row');
      const name = el('div', 'econ-name');
      name.append(el('strong', '', resourceLabel(row.resource_id)), el('span', 'bar-sub', row.resource_id));
      const net = el('div', 'econ-net ' + (row.net > 0 ? 'up' : row.net < 0 ? 'down' : ''));
      net.append(el('span', 'econ-arrow', row.net > 0 ? '▲' : row.net < 0 ? '▼' : '■'), el('span', '', signed(row.net)), el('span', 'bar-sub', '순증감'));
      const flow = el('div', 'econ-flow');
      if (isNumber(row.gross_in) && isNumber(row.gross_out) && row.gross_in + row.gross_out > 0) {
        const track = el('div', 'bar-track stacked');
        const total = row.gross_in + row.gross_out;
        [['s1', row.gross_in, '획득'], ['s2', row.gross_out, '소모']].forEach(([tone, value, title]) => {
          if (!value) return;
          const piece = el('div', 'seg ' + tone);
          setWidth(piece, value / total);
          piece.title = title + ' ' + num(value);
          track.append(piece);
        });
        flow.append(track, el('span', 'bar-sub', '획득 ' + num(row.gross_in) + ' · 소모 ' + num(row.gross_out)));
      } else {
        flow.append(el('span', 'bar-sub', '획득·소모 총량 미상 — 순변화만 기록됨'));
      }
      const badges = el('div', 'econ-badges');
      badges.append(el('span', 'badge', row.gross_transactions ? '총량 기록 ' + num(row.gross_transactions) + '건' : '순변화만 ' + num(row.net_only) + '건'));
      badges.append(el('span', 'badge ' + (row.identity_ok === true ? 'good' : row.identity_ok === false ? 'error' : ''),
        row.identity_ok === true ? '✓ 잔액 검산 일치' : row.identity_ok === false ? '✕ 잔액 검산 불일치' : '잔액 검산 불가'));
      line.append(name, net, flow, badges);
      box.append(line);
    });
    chart.append(box);
    if (transfers.length) {
      chart.append(subheading('거래소 이동 검산'));
      chart.append(miniTable([['이동 ID'], ['재화'], ['새로 생긴 양', true], ['사라진 양(수수료)', true], ['판정']],
        transfers.slice(0, 50).map(row => [ident(row.transfer_id), resourceLabel(row.resource_id), num(row.mint), num(row.burn),
          row.conservation === 'CHECKED' ? '✓ 보존 확인' : row.conservation === 'MISMATCH' ? '✕ 불일치' : '확인 불가'])));
    }
  },
  technical_quality(result, kpis) {
    const summary = result.summary || {};
    kpis.append(
      kpi('서버 저장 확정 성공', num(summary.server_committed_ok) + '건', '서버가 처리하고 저장까지 끝낸 요청'),
      kpi('클라이언트 응답 기록', num(summary.client_responses) + '건', '저장 확정 증거는 아님'),
      kpi('저장소 요청 증가량', num(summary.storage_delta), '비교 가능한 구간의 누적 요청 증가분'),
      kpi('비교한 구간', num(summary.storage_compared_intervals) + '개', '앞뒤 보고를 비교할 수 있었던 구간'),
      kpi('비교 불가 구간', num(summary.storage_unresolved_intervals) + '개', '재시작·첫 보고 등', summary.storage_unresolved_intervals ? 'warn' : ''));
  },
  version_compare(result, kpis, chart) {
    const rows = result.rows || [];
    const most = rows.reduce((max, row) => Math.max(max, row.users || 0), 0);
    kpis.append(kpi('비교한 버전', num(rows.length) + '개', '밸런스 버전이 붙은 이벤트 기준'));
    if (!rows.length) { chart.append(emptyState(INFO.version_compare)); return; }
    const box = el('div', 'bars');
    rows.forEach(row => box.append(barRow({label: row.balance_version || '버전 미상',
      badge: row.users < SMALL_SAMPLE ? '표본 적음' : '', badgeTone: 'warn', ratio: most ? row.users / most : 0,
      value: num(row.users) + '명'})));
    chart.append(box);
  },
  accounts(result, kpis, chart) {
    const summary = result.summary || {};
    const directory = summary.directory || [];
    const latest = directory[0];
    kpis.append(
      kpi('관측된 계정', num(summary.observed_accounts) + '개', '선택한 기간에 기록이 있는 계정'),
      kpi('가장 최근 활동', latest ? dateTime(latest.last_seen_ms) : '–', '한국 시간', 'text'),
      kpi('스냅샷이 있는 계정', num(directory.filter(row => row.snapshots > 0).length) + '개', '보유 대원·장비를 볼 수 있는 계정'),
      kpi('찾은 계정 스냅샷', num(summary.matched ?? result.matched) + '건', '아래 상세 표의 행'));
    if (!directory.length) { chart.append(emptyState(INFO.accounts)); return; }
    const list = miniTable([['계정'], ['가입 시각'], ['처음 관측'], ['마지막 관측'], ['게임 기록', true], ['재화 변동', true],
      ['플레이한 날', true], ['접속한 날(예전 방식)', true], ['스냅샷', true], ['최근 스냅샷']],
    directory.map(row => [row.display_label || ident(row.subject_key), row.created_at_ms == null ? '미상' : dateTime(row.created_at_ms),
      dateTime(row.first_seen_ms), dateTime(row.last_seen_ms), num(row.events) + '건', num(row.wallet_changes) + '건',
      num(row.gameplay_days) + '일', num(row.legacy_days) + '일', num(row.snapshots) + '건',
      row.last_snapshot_ms == null ? '없음' : dateTime(row.last_snapshot_ms)]));
    // Keep the snapshot table below reachable when many accounts are listed.
    list.className += ' scroll';
    chart.append(list);
    if ((summary.observed_accounts || 0) > directory.length) {
      chart.append(el('p', 'muted', '최근 활동한 ' + num(directory.length) + '개만 표시했습니다. 검색칸으로 특정 계정을 찾으세요.'));
    }
  },
  collection(result, kpis) {
    kpis.append(kpi('찾은 대원·장비', num((result.summary || {}).matched ?? result.matched) + '개', '레벨·전투력 높은 순'));
  },
  data_status(result, kpis, chart) {
    const summary = result.summary || {};
    const meta = summary.metadata || {};
    const counts = summary.raw_counts || {};
    const accepted = (result.rows || []).find(row => row.reason === 'ACCEPTED');
    kpis.append(
      kpi('자료 기준 시각', dateTime(meta.analysis_as_of_utc_ms), '분석이 인정하는 마지막 기록 시각 (한국 시간)', 'text'),
      kpi('자료 묶음 생성', dateTime(meta.finalized_at_ms), '이 분석 자료를 만든 시각', 'text'),
      kpi('자료 종류', label(PROFILE_LABELS, meta.profile), '개인정보 표시 범위', 'text'),
      kpi('정상 반영 기록', accepted ? num(accepted.count) + '건' : '–', '가져오기에 성공한 기록 수'));
    const entries = Object.entries(counts);
    if (!entries.length) { chart.append(emptyState(INFO.data_status)); return; }
    const most = entries.reduce((max, [, value]) => Math.max(max, value), 0);
    const box = el('div', 'bars');
    entries.sort((left, right) => right[1] - left[1]).forEach(([kind, value]) => box.append(barRow({
      label: label(SOURCE_KIND_LABELS, kind), sub: kind, ratio: most ? value / most : 0, value: num(value) + '건'})));
    chart.append(box);
  }
};

function describeScreen() {
  const info = INFO[screen] || {};
  $('screenGroup').textContent = info.group || '';
  $('screenTitle').textContent = info.title || screen;
  $('screenQuestion').textContent = info.question || '';
  const howto = $('screenHowto');
  howto.replaceChildren(...(info.howto || []).map(text => el('li', '', text)));
  const noDates = ['collection', 'data_status'].includes(screen);
  const search = screen === 'accounts' || screen === 'collection';
  $('fromField').hidden = noDates;
  $('toField').hidden = noDates;
  $('queryField').hidden = !search;
  $('queryLabel').textContent = info.query || '검색';
  $('filterHint').textContent = noDates ? '이 화면은 가장 최근 스냅샷 전체를 봅니다. 기간 조건은 쓰지 않습니다.' :
    '기간은 한국 시간 기준입니다. 비워 두면 전체 기간을 봅니다. 값을 바꾼 뒤 “조건 적용”을 눌러야 반영됩니다.';
  Array.from($('nav').children).forEach(button => { button.className = button.dataset.screen === screen ? 'active' : ''; });
}
function presentResult(result) {
  const info = INFO[screen] || {};
  $('asOf').textContent = result.as_of == null ?
    '자료 기준 시각: 미상 — 게임 분석 이벤트가 아직 없어 “언제까지의 자료인지”를 정하지 못했습니다.' :
    '자료 기준 시각: ' + dateTime(result.as_of) + ' (한국 시간) 까지의 기록';
  const kpis = $('kpis');
  const chart = $('chart');
  kpis.replaceChildren();
  chart.replaceChildren();
  $('legend').replaceChildren();
  const notices = $('notices');
  notices.replaceChildren();
  (result.quality_flags || []).forEach(code => {
    const [level, text] = FLAGS[code] || ['warn', '추가 품질 표시가 있습니다.'];
    notices.append(notice(level, text, code));
  });
  if (isNumber(result.observed_users) && result.observed_users > 0 && result.observed_users < SMALL_SAMPLE) {
    notices.append(notice('warn', '대상 플레이어가 ' + result.observed_users + '명뿐입니다. 30명 미만이면 비율이 우연에 크게 흔들리므로 방향만 참고하세요.', ''));
  }
  const renderer = RENDER[screen];
  if (renderer) renderer(result, kpis, chart);
  $('chartCard').hidden = !info.chart;
  $('chartTitle').textContent = info.chart || '';
  $('chartNote').textContent = (result.matched || 0) > 100 && ['paths', 'content_outcomes', 'economy', 'version_compare'].includes(screen) ?
    '막대는 현재 페이지(최대 100행)만 그립니다. 전체는 상세 표의 페이지를 넘기거나 CSV로 확인하세요.' : '';
  $('tableNote').textContent = '위 그림과 숫자의 근거가 되는 행입니다. 열 이름에 마우스를 올리면 원래 필드 이름이 보입니다.';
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
  $('quality').textContent = '불러오는 중입니다…';
  try {
    const result = await api('/api/query', {...query, cursor: cursors[index]});
    if (current !== generation) return;
    // Advance only after success. A failed next-page read can retry from the
    // same displayed page, with the filters that produced its cursor.
    pageState = {query, cursors, index, nextCursor: result.next_cursor};
    const rows = result.rows || [];
    const total = result.matched ?? rows.length;
    const first = Number(cursors[index] || 0);
    $('quality').textContent = total ?
      `전체 ${num(total)}행 중 ${num(first + 1)}–${num(first + rows.length)}행 표시 · 계산 버전 ${result.metric_version ?? '미상'}` :
      `표시할 행 없음 · 계산 버전 ${result.metric_version ?? '미상'}`;
    $('summary').textContent = JSON.stringify(result.summary, null, 2);
    table(rows, COLUMNS[screen]);
    presentResult(result);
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
  describeScreen();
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
  let group = '';
  screens.forEach(([id, name]) => {
    const button = document.createElement('button');
    button.type = 'button'; button.textContent = name; button.dataset.screen = id;
    const info = INFO[id] || {};
    if (info.group && info.group !== group) { group = info.group; button.dataset.group = group; }
    button.title = info.question || '';
    button.onclick = () => { screen = id; render().catch(show); };
    nav.append(button);
  });
  const glossary = $('glossary');
  if (glossary) GLOSSARY.forEach(([term, meaning]) => glossary.append(el('dt', '', term), el('dd', '', meaning)));
  $('apply').onclick = () => render().catch(show);
  $('previousPage').onclick = () => changePage(-1).catch(show);
  $('nextPage').onclick = () => changePage(1).catch(show);
  $('csv').onclick = () => createReport('csv');
  $('report').onclick = () => createReport('html', 'report.html', 'text/html');
  $('demo').onclick = () => {
    $('quality').textContent = '데모 자료를 만드는 중입니다. 몇 초 걸립니다…';
    return api('/api/dataset/open', {kind: 'demo'}).then(payload => { setDatasetLabel(payload.label); return render(); }).catch(show);
  };
  $('shutdown').onclick = () => api('/api/shutdown', {}).then(() => { $('quality').textContent = '분석기를 종료했습니다. 이 탭을 닫아도 됩니다.'; }).catch(show);
  $('file').onchange = () => {
    const file = $('file').files[0];
    if (!file) return;
    fetch('/api/dataset/open', {method: 'POST', headers: {'Content-Type': 'application/octet-stream', 'X-Analytics-Capability': token}, body: file})
      .then(response => response.json()).then(payload => { if (!payload.ok) throw Error(payload.message || payload.code); setDatasetLabel(payload.label); return render(); }).catch(show);
  };
  setInterval(() => { if (token) fetch('/api/heartbeat', {method: 'POST', headers: headers(), body: '{}'}); }, 20000);
  describeScreen();
  if (ready) render().catch(show);
  else {
    $('quality').textContent = '자료를 열거나 데모 보기를 누르세요.';
    $('asOf').textContent = '열린 자료가 없습니다. 아래 “자료 열기”에서 파일을 열거나 데모를 보세요.';
  }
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
  $('banner').className = label === 'SYNTHETIC_TEST_ONLY' ? 'demo' : '';
}
function save(payload, name, type) {
  const blob = new Blob([payload.body], {type: type || 'text/csv;charset=utf-8'});
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob); link.download = name || (screen + '.csv'); link.click();
}
function show(error) { $('quality').textContent = '문제가 생겼습니다: ' + (error.message || String(error)); }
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
const COVERAGE_LABELS = {OPERATOR_CONFIRMED: '운영자 확인', METADATA: '자료 기록', UNKNOWN: '근거 없음'};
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
  const grid = $('durableTable');
  if (grid) {
    grid.replaceChildren();
    const cohorts = result.cohorts || [];
    if (!cohorts.length) return;
    const head = el('tr');
    [['월드/환경'], ['가입일 (UTC)'], ['가입 계정', true], ['D1 복귀/대상', true], ['D1', true], ['D7 복귀/대상', true], ['D7', true], ['근거']]
      .forEach(([name, numeric]) => head.append(el('th', numeric ? 'num' : '', name)));
    const thead = el('thead'); thead.append(head);
    const body = el('tbody');
    cohorts.forEach(row => {
      const line = el('tr');
      [[row.scope], [row.createdDay], [num(row.accounts), true], [num(row.returnedD1) + '/' + num(row.maturedD1), true], [durableRate(row, 1), true],
        [num(row.returnedD7) + '/' + num(row.maturedD7), true], [durableRate(row, 7), true], [label(COVERAGE_LABELS, row.coverageBasis)]]
        .forEach(([value, numeric]) => line.append(el('td', numeric ? 'num' : '', value)));
      body.append(line);
    });
    grid.append(thead, body);
  }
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
