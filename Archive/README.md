# Archive — 종결 문서 보관소

여기 있는 문서는 **수명이 끝난 기록**이다. 실행 지시서로 읽지 말고, "왜 그렇게 바꿨는지"를
추적할 때만 참조한다. 현행 정본은 항상 `Docs/`에 있다.

보관 규칙은 [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md)
「문서 보관 규칙」 절이 소유한다. 파일명에 보관 기준 날짜(`_YYYYMMDD`)를 붙인다.

## 현행 정본 (Docs/)

| 목적 | 문서 |
|---|---|
| 구조·확장 규칙 | [`Docs/Architecture_Guide.md`](../Docs/Architecture_Guide.md) |
| 최신 실측 감사·미결 항목 | [`Docs/Architecture_Audit_Report.md`](../Docs/Architecture_Audit_Report.md) |
| 하드코딩 예외 등록 | [`Docs/Hardcode_Tuning_Exceptions.md`](../Docs/Hardcode_Tuning_Exceptions.md) |
| 콘텐츠·에셋 교체 절차 | [`Docs/Asset_Management_Guide.md`](../Docs/Asset_Management_Guide.md) |
| 게임 기획 | [`Docs/GameDesignDocument.md`](../Docs/GameDesignDocument.md) + `Docs/GDD_Appendices/` |
| 배포·복구·완료 판정 | [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md) |

## 보관 문서

### 구조 개선 계획서 (집행 완료)

| 문서 | 범위 | 보관 사유 |
|---|---|---|
| [`Architecture_Improvement_Plan_20260726.md`](Architecture_Improvement_Plan_20260726.md) | 3~4차 | 5차 계획서로 대체 |
| [`Architecture_Improvement_Plan_5th_20260728.md`](Architecture_Improvement_Plan_5th_20260728.md) | 5차 F1~F15 + Phase 0~5 + Phase R | F1~F15 전 항목 집행 완료 |
| [`Architecture_Remaining_Work_Plan_20260728.md`](Architecture_Remaining_Work_Plan_20260728.md) | W1~W15 | 전 항목 종결. 보관 시점 `audit_release.cjs` ok=true / failures=0 |
| [`Architecture_Improvement_Plan_6th_20260728.md`](Architecture_Improvement_Plan_6th_20260728.md) | 6차 B/C/S/V/U/G 전 항목 | 2026-07-29 집행 종결. 결과는 `Docs/Architecture_Audit_Report.md` §「2026-07-29 실측」에 이관. **S-3~S-5는 실측 기각**(현재 콘텐츠 규모 조건부, G-6이 재평가 트리거) / **C-1은 영구 포기**(개선 전 수치 미기록) |
| [`Architecture_Improvement_Plan_7th_20260730.md`](Architecture_Improvement_Plan_7th_20260730.md) | 7차 A/P/T/D 전 항목 | 2026-07-30 집행 종결. 결과는 `Docs/Architecture_Audit_Report.md` §「2026-07-30 실측」에 이관. P-4 동일 상태 렌더 63.1% 감소, D-4 저장 write 예산 7 fixture 추가, augmented 경고 3건은 관찰 유지 |

### 단건 집행·복구 계획서 (종료)

| 문서 | 사건 | 종료 상태 |
|---|---|---|
| [`Codec_Sunset_Execution_Plan_20260728.md`](Codec_Sunset_Execution_Plan_20260728.md) | 레거시 persistence 코덱 sunset (F15 / W13) | 2026-07-28 집행. 레거시 디코더 3파일 물리 제거, `LEGACY_CODEC_SUNSET_ENABLED=1` |
| [`Boot_Failure_Recovery_Plan_20260726.md`](Boot_Failure_Recovery_Plan_20260726.md) | `52b312e` 일괄 정규식 치환이 유발한 부팅 차단 | D1~D6 복구 완료. `FatalError` 0건 |
| [`DungeonExplorers-Energy-Auto-Revision.md`](DungeonExplorers-Energy-Auto-Revision.md) | 에너지·자동탐험 리비전 | 반영 완료 |

### 기타

| 문서·폴더 | 내용 |
|---|---|
| [`As-built.md`](As-built.md) | 초기 as-built 기록 |
| `QA/` | 회차 QA 스크린샷 |
| `Verification/` | 회차 검증 증거 (마일스톤별 스크린샷 + 요약) |
| `Tools/` | 일회성 마이그레이션 스크립트 (재실행 금지 — 멱등성 없음) |

## 살아남은 규칙이 어디로 갔는가

보관 문서에서 **여전히 유효한 작업 규칙**은 정본으로 이관했다. 아카이브를 뒤지지 않아도 된다.

| 원본 | 규칙 | 이관 위치 |
|---|---|---|
| Remaining_Work_Plan §0.2 | 게이트 초록불 ≠ 완료 (사고 3종) | Release_Runbook 「완료의 정의」 |
| Remaining_Work_Plan §0.3 | 검증 1단위 5단계 + 면제 조건 | Release_Runbook 「검증 1단위」 |
| Remaining_Work_Plan §0.4 | 절대 하지 말 것 8개 | Architecture_Guide §9 |
| Remaining_Work_Plan §0.5 | 셸·도구 주의 | Release_Runbook 「작업 환경 주의」 |
| Boot_Failure_Recovery_Plan §7 | 일괄 치환 사고에서 얻은 규칙 6개 | Architecture_Guide §9 |
| 7차 P-2·P-4 | UI entity 캐시와 raw dirty-signature 부분 렌더 | Architecture_Guide §3 「Manual Presentation Boundary」 |
| 7차 D-4 | 로그인·dirty autosave storage write 상한 | Architecture_Guide §3 「Persistence Policy」 + Release_Runbook 「저장 장애」 |
| 7차 D-6 | 필러 주석은 연 파일에서만 점진 정리 | Architecture_Guide §9 리팩터링 체크리스트 |
