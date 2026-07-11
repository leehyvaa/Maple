# DungeonExplorers M2 — Phase 9~15 구조 구현 기록

## Phase 9

- 공통 RUNNING→READY→CLAIMED UTC deadline job
- scout/heal/promote/train/retire/inherit 6종과 중복 claim 차단
- facility Lv1~10, growth policy +2 분배, instructor/retired record

## Phase 10

- 일반 슬롯 스킬 38, 고유 스킬 18, 장비 52, 몬스터 32, 이벤트 18/선택지 22, directive 4
- UserDataSet/CSV pair와 180 locale key 목록
- 참조 validator와 자동 탐험 16-seed batch

## Phase 11

- 17화면 전역 Navigation 셸
- CLOSED/LOADING/CONTENT/EMPTY/ERROR/SUBMITTING 공통 상태
- Title→Squad→Dungeon→Manual/Replay→Settlement→Report→Squad 경로
- Timer/Event cleanup, bounded report/replay 계약

## Phase 12

- 공개 immutable squad snapshot, version/expiry/privacy strip
- stable 4-user + 3-NPC match, 상대 저장소 비변경, 사용자별 독립 settlement 원칙

## Phase 13

- alliance create/join/role/donation/contribution와 operation ID
- 경쟁 snapshot에는 alliance buff를 넣지 않는 공정성 경계

## Phase 14

- UTC week/mutation snapshot, Champions 등록과 stable bracket
- paid/alliance power strip, cosmetic-only domain 경계
- 공식 ranking/mail/game-event/shop/worldshop 패키지는 별도 평가 문서에 기록

## Phase 15

- RPC/민감 로그/DataSet/UI 정적 감사
- payload/replay/trace/simulation/rate/save 예산
- migration/recovery/season/alliance 운영 runbook

현재 GDD는 Phase 15가 마지막이다. 2026-07-12 변경 이력에서 native live Phase가 삭제되며 13~15가 재번호화되었으므로 공식 Phase 16은 없다.

