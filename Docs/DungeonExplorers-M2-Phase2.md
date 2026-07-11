# DungeonExplorers M2 — Phase 2 내구성 마감

상위 원본: `Docs/DungeonExplorers-M2-GDD.md` Phase 2  
기술 원본: `Docs/GDD_Appendices/18_Technical_Design_Document.md`

## 범위

M1의 5-key 저장 계약과 Player Entity 소유 Run을 이후 Phase가 의존할 수 있는 기준선으로 만든다. Maker 단일 사용자 Play로 증명할 수 없는 실제 다중 사용자·Release 저장소·Credit 항목은 자동 검증 결과로 대체하지 않는다.

## 구현 체크리스트

- ✅ `TransactSetAndWait` 반환 `successKeys`와 실패 시 dirty 유지 계측
- ✅ 저장 시작 세대 snapshot으로 yield 중 generation race 방어
- ✅ 5-key payload UTF-8 byte 계측 로그
- ✅ full/partial/error save-result pure 회귀 probe
- ⬜ 실제 두 사용자 `ProfileCode + runId` 미혼합 검증
- ⬜ Maker/Private Release 신규·기존 계정 저장 분리 검증
- ⬜ 실제 DataStorage Credit 관측
- ✅ `PlayerEntityAuthorityCheck` 활성화 — `Global/WorldConfig.config`에서 `true` 확인
- 🟡 제작자 화면 가독성·replay 속도·손맛 확인

## 자동 검증 증거

- `M2-PH2 DURABILITY_PROBE_OK`
- `M2-PH2 SAVE_ATTEMPT ... bytes=... byKey=...`
- `M2-PH2 SAVE_OK ... successKeys=5 ... dirty=false`
- build/runtime Error 0
- Play screenshot과 종료 후 edit mode

## 자동 검증 결과

- 2026-07-11 Maker build/runtime Error 0
- pure probe: full accepted / partial rejected / error rejected / dirty preserved
- 실제 Transact save: ytes=2126, successKeys=5, generation=1, dirty=false`r
- payload: PlayerCore:82, Characters:530, Squads:239, ActiveRun:551, Resources:724`r
- screenshot: Archive/Verification/M2-2026-07-11/Phase2/01-Phase2-Home.png`r
- 픽셀 육안 검사는 로컬 이미지 도구 ACL 오류로 수행하지 못했으며 제작자 감각 항목은 🟡 유지

## 수동 검증 절차

1. Private Release에서 서로 다른 두 계정으로 동시에 접속한다.
2. 각 계정에서 Run을 만들고 한쪽만 노드 이동·claim한다.
3. 상대 계정의 version, HP, gold, settlement marker가 변하지 않았는지 확인한다.
4. Maker와 Release에서 같은 계정으로 각각 신규/기존 저장을 확인해 저장소가 분리됨을 기록한다.
5. Creator Center의 DataStorage 사용량에서 BatchGet/TransactSet 시점의 실제 Credit을 기록한다. 공식 문서상 요청은 기본 1 Credit이며 값의 UTF-8 크기 0~4000 byte 구간이 1 Credit 기준이다.

## Gate

실제 다중 사용자, Private Release, Credit, authority 설정은 외부 환경 검증 전까지 ⬜로 유지한다. 이 문서의 모든 항목이 ✅가 되기 전에는 M2 GDD 원칙상 Phase 3 저장 key를 추가하지 않는다.
