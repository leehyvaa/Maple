/* Offline-only case assembly. No network, storage access, or execution of evidence strings. */
'use strict';
(function (root) {
  const MAX_BYTES = 16 * 1024 * 1024;
  const bytes = text => new TextEncoder().encode(text).length;
  function validate(bundle) {
    if (!bundle || bundle.kind !== 'DE_SUPPORT_CASE' || bundle.schemaVersion !== 1 ||
        typeof bundle.caseId !== 'string' || !bundle.caseId ||
        !bundle.constraints || bundle.constraints.automaticCompensationAllowed !== false) {
      throw new Error('지원하는 문의 조사 JSON이 아닙니다. 운영탭에서 다시 내보내세요.');
    }
    return bundle;
  }
  function createAssembler() {
    let token, total, size = 0, bundle = null;
    const parts = new Map();
    return {
      add(text) {
        if (typeof text !== 'string' || bytes(text) > MAX_BYTES) throw new Error('입력은 16 MiB 이하여야 합니다.');
        const obj = JSON.parse(text.replace(/^\uFEFF/, ''));
        if (obj && obj.kind === 'DE_SUPPORT_CASE') {
          if (parts.size || bundle) throw new Error('새 문의를 불러오려면 초기화하세요.');
          bundle = validate(obj);
          return {complete: true, received: 1, total: 1};
        }
        if (!obj || obj.kind !== 'DE_SUPPORT_CASE_PART' || bundle ||
            typeof obj.token !== 'string' || !obj.token || !Number.isInteger(obj.total) ||
            obj.total < 1 || obj.total > 3000 || !Number.isInteger(obj.part) ||
            obj.part < 1 || obj.part > obj.total || typeof obj.text !== 'string') {
          throw new Error('올바른 통합 JSON 또는 조사 자료 조각을 붙여넣으세요.');
        }
        if (token !== undefined && (token !== obj.token || total !== obj.total)) throw new Error('서로 다른 조회의 조각입니다. 초기화 후 같은 조회의 조각만 추가하세요.');
        if (parts.has(obj.part) && parts.get(obj.part) !== obj.text) throw new Error('같은 번호의 조각 내용이 다릅니다.');
        const nextSize = size + (parts.has(obj.part) ? 0 : bytes(obj.text));
        if (nextSize > MAX_BYTES) throw new Error('합친 자료가 16 MiB를 넘습니다.');
        const candidate = new Map(parts); candidate.set(obj.part, obj.text);
        let completed = null;
        if (candidate.size === obj.total) completed = validate(JSON.parse(Array.from({length: obj.total}, (_, i) => candidate.get(i + 1)).join('')));
        token = obj.token; total = obj.total; size = nextSize; parts.set(obj.part, obj.text);
        bundle = completed;
        return {complete: !!bundle, received: parts.size, total};
      },
      result() {
        if (!bundle) throw new Error('아직 모든 조각이 모이지 않았습니다.');
        const id = bundle.caseId.replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 80);
        return {filename: 'support-' + id + '.json', text: JSON.stringify(bundle, null, 2), bundle};
      }
    };
  }
  const api = {createAssembler};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.SupportCaseDownload = api;
})(typeof window !== 'undefined' ? window : globalThis);
