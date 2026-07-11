# GDD 구현 공백 감사 — 2026-07-12

## 판정 기준

- `Docs/GameDesignDocument.md`와 `Docs/GDD_Appendices/`를 제품 요구사항의 원본으로 사용한다.
- `Docs/GDD_Appendices/18_Technical_Design_Document.md`를 MSW 기술 구현의 최우선 계약으로 사용한다.
- 코드 존재만으로 완료 처리하지 않는다. 저장, 권한 검증, RPC, 사용자 UI, Maker 실행 증거가 모두 있어야 사용자 기능을 완료로 판정한다.
- Private Release 다중 사용자, 실제 모바일 기기, 과금 상품 발행처럼 Maker 단독으로 확정할 수 없는 항목은 외부 검증으로 분리한다.

## 최종 요약

| 영역 | 판정 | 검증 근거 | 외부 잔여 |
|---|---|---|---|
| M1 수직 슬라이스 | ✅ 완료 | 저장·소유권·3노드 Run·20Hz headless/replay·정산 Maker 로그 | 회귀 유지 |
| M2 Phase 2~8 | ✅ 완료 | schema/migration, 저장 내구성, 전투, 정산, 수동/자동 탐험 probe | 회귀 유지 |
| Phase 9 성장·시설 | ✅ 완료 | 실제 Player payload/RPC, deadline job, 시설 Lv10, 커스텀 성장방침, 교관·전승·은퇴 UI와 `M2-PH9` 로그 | 없음 |
| Phase 10 콘텐츠 | ✅ 완료 | 56 skills, 52 equipment, 32 monsters, 18 events/22 choices, Locale 180, visual 143, balance target 17, validator/batch | 최종 아트 교체는 제작자 선택 |
| Phase 11 제품 UX | ✅ Maker 범위 완료 | 17화면/6상태, 전역 UI 독점 coordinator, bounded report 20, UI lint, PC 스크린샷 QA | 실제 모바일 기기 QA |
| Phase 12 공유 snapshot | ✅ Maker 범위 완료 | privacy/expiry/stale, 4 user snapshot + 3 NPC, 독립 settlement probe | Private Release 다중 계정 |
| Phase 13 연맹 | ✅ Maker 범위 완료 | 공유 저장소 CAS, Player RPC, CRUD·출석·미션·기부·상점·전쟁·partial retry UI/로그 | Private Release 동시성 |
| Phase 14 시즌·BM | ✅ 정책 범위 완료 | mutation snapshot, Champions 8-entry bracket/ranking/reset, cosmetic, paid-power strip | World Item ID·가격·지급량 결정 및 발행 |
| Phase 15 출시 검증 | 🟨 외부 게이트 제외 완료 | build/runtime Error 0, 30분 soak PASS, static audits, runbooks, payload/CAS budgets, content/UI validators | Private Release, 실제 PC/mobile 사용자 QA |

## 2026-07-12 Maker 최종 증거

- Build: 232건 중 Error 0, Warning 4, Info 228.
- Runtime: Error 0.
- 30분 soak: M2-SOAK PASS minutes=30 heartbeats=32 payloadOk=true timerCleanup=true.
- 주요 positive log: `M2-PH9 LIFECYCLE_OK`, `M2-PH10 CONTENT_OK`, `M2-PH11 NAV_OK`, `M2-PH13 ALLIANCE_OK`, `M2-PH14 SEASON_OK`, `M2-PH15 AUDIT_OK`.
- UI 실화면: 홈, 성장방침, 은퇴 전승 원본, 연맹, 챔피언십, 최근 원정 기록을 직접 열어 촬영했다.
- 보고서의 82px 본문에 다중 행이 겹치던 문제를 발견해 250px 전용 본문 레이아웃으로 수정하고 재촬영했다.
- 실제 시즌 조회에서 빈 ranking 테이블과 UTC Int64가 JSONEncode UnknownType을 내던 문제를 수정하고 GetSeason ok=true를 확인했다.
- QA 이미지는 `Archive/QA/phase16_*_20260712.png`에 보관한다. 여기서 Phase 16은 사용자 요청상의 최종 QA 호칭이며 공식 GDD의 마지막 단계는 Phase 15다.

## 외부 환경 또는 사용자 결정이 필요한 항목

1. Private Release에서 실제 두 계정 이상으로 snapshot 경쟁, 연맹 CAS 충돌, 독립 claim을 검증한다.
2. 실제 모바일 기기에서 Safe Area, 터치 88×88, 글자 크기와 줄바꿈을 확인한다.
3. 유료 World Item ID, 가격, 지급량, 구매 제한을 확정한 뒤 공식 shop/worldshop 패키지 또는 World Item API로 발행한다. 현재는 경쟁 우위를 주는 유료 상품을 정책상 차단한다.

## 결론

현 워크스페이스에서 코드로 구현할 수 있는 GDD 기능 공백은 모두 메웠다. 남은 항목은 Maker 단독으로 증명할 수 없는 다중 계정·실기기·상품 운영 결정과 장시간 실행 게이트이며, 이를 기능 미구현과 구분해 관리한다.