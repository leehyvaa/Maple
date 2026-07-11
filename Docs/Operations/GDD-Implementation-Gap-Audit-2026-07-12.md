# GDD 구현 공백 감사 — 2026-07-12

## 판정 기준

- `Docs/GameDesignDocument.md`와 `Docs/GDD_Appendices/`를 제품 요구사항의 원본으로 사용한다.
- `Docs/GDD_Appendices/18_Technical_Design_Document.md`를 MSW 기술 구현의 최우선 계약으로 사용한다.
- 코드 존재만으로 완료 처리하지 않는다. 저장, 권한 검증, RPC, 사용자 UI, Maker 실행 증거가 모두 있어야 사용자 기능을 완료로 판정한다.
- Private Release 다중 사용자, 실제 모바일 기기, 과금 상품 발행처럼 Maker 단독으로 확정할 수 없는 항목은 외부 검증으로 분리한다.

## 요약

| 영역 | 현재 판정 | 근거 | 남은 구현 |
|---|---|---|---|
| M1 수직 슬라이스 | 완료 | `Archive/As-built.md`, M1 Maker 로그 | 회귀 검증만 유지 |
| M2 Phase 2~8 | 완료 | 내구성, 저장, 전투, 정산, 수동/자동 탐험 코드와 probe | 전체 회귀 검증 |
| Phase 9 성장·시설 | 부분 구현 | `M2LifecycleLogic.mlua`, `PendingJobComponent.mlua` | GDD 수치, 다중 재화, 취소/환불, 정확한 스카우트 분포, 승급 조건, 교관 배정/전승, 전체 UI |
| Phase 10 콘텐츠 데이터 | 부분 구현 | 56/52/32/18 수량 validator | 모든 참조 ID·로컬라이징·전투 handler·RUID 완전성 검사와 실제 누락 보강 |
| Phase 11 17개 화면 | 부분 구현 | 9개 `.ui`, 운영 허브/내비게이션 | 설명용 페이지를 실제 payload/RPC 작업 화면으로 연결, 상태별 독점 표시와 모바일 가독성 재검증 |
| Phase 12 공유/공개 데이터 | Maker 범위 완료 | `M2SharedEndgameStorageLogic.mlua`, 운영 검증 문서 | Private Release 다중 사용자 최종 검증 |
| Phase 13 연맹 | 부분 구현 | `M2AllianceLogic.mlua` 순수 로직 | 영속 상태, 소유권/RPC, 가입·기부·미션·상점·전쟁 UI와 다중 사용자 검증 |
| Phase 14 시즌·챔피언·BM | 부분 구현 | `M2SeasonLogic.mlua` 순수 로직 | 영속 시즌 상태, 등록/브래킷/보상 UI, 코스메틱 지급. 실제 유료 상품은 가격·지급량 결정 후 별도 발행 |
| Phase 15 출시 검증 | 부분 완료 | release/UI audit, 보안 audit, 30분 soak 보고서 | 전체 신규 기능 회귀, Private Release, 실제 PC/mobile 사용자 QA |

## Phase 9에서 확인한 실제 불일치

1. 스카우트 잠재력이 `1~5`로 생성되어 GDD의 `60~90` 가중 분포와 다르다.
2. 스카우트 슬롯 수, 건물 레벨별 6/5/4시간, 성장방침 선호가 적용되지 않는다.
3. 치료가 30/120초와 골드만 사용하며, GDD의 45분/6시간·시설 보정·복합 재화·80% 취소 환불을 사용하지 않는다.
4. 승급이 레벨/재화/최대 3회 조건 없이 실행되고, 잠재력 구간별 상승 및 24/72시간 준비를 반영하지 않는다.
5. 레벨업이 6대 스탯, 잠재력/상한, 45% 확률 상한, 교관 보너스, 전승 판정을 반영하지 않는다.
6. 은퇴 교관의 성향/등급/전승 가능 스킬 검증 및 단일 배정 규칙이 없다.
7. UI가 취소, 중상 치료, 교관 배정/해제, 은퇴/전승 선택, 확률표를 제공하지 않는다.

## 구현 순서

1. Phase 9 도메인·재화 schema를 하위 호환 마이그레이션과 함께 완성한다.
2. Phase 9 요청을 Player Entity 소유 RPC에 연결하고 이벤트 기반 저장을 유지한다.
3. Phase 9 UI를 실제 서버 payload에 연결한다.
4. Phase 10 참조 완전성 validator로 누락 데이터를 확정하고 보강한다.
5. Phase 11 화면별 기능 연결을 완료한다.
6. Phase 13~14를 공유 저장소 + Player Entity RPC + 사용자 UI로 완성한다.
7. Maker 빌드/플레이/입력/스크린샷과 자동 감사로 회귀 검증한다.

## 외부 결정 또는 외부 환경이 필요한 항목

- 유료 World Item의 실제 가격과 지급량은 GDD에서도 미확정이므로 임의 발행하지 않는다.
- Private Release의 실제 두 계정 경쟁/연맹 동시성은 두 명 이상의 테스트 계정/클라이언트가 필요하다.
- 실제 모바일 터치 영역, Safe Area, 글자 크기는 기기 QA가 필요하다.

