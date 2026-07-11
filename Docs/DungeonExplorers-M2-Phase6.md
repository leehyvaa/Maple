# DungeonExplorers M2 — Phase 6 드롭·정산·경험치·부상·리포트

상위 원본: Docs/DungeonExplorers-M2-GDD.md Phase 6

## 패키지 결정

- droptable-resolver-package는 float probability/epsilon과 별도 DataSet load order를 사용하므로 fixed integer RNG Run 계약에 직접 설치하지 않는다.
- ServerOnly custom adapter M2SettlementLogic.BuildRewardCargo로 최소 deterministic cargo를 만든다.
- mail-package는 overflow가 실제 제품 요구로 확정되는 Phase 11 이후 재평가한다. 현재는 mutation 전에 INVENTORY_FULL로 정산을 보류한다.

## 구현 체크리스트

- ✅ RewardCargo와 승리/패배 retention
- ✅ 8단계 resumable/idempotent settlement
- ✅ Inventory/Resources/Characters/RunHistory multi-domain 적용
- ✅ XP, multi-level, PendingLevelUps
- ✅ 부상 fact와 bounded history
- ✅ messageKey 기반 report facts와 Client projector
- ✅ overflow BLOCKED 정책
- ✅ 실제 Run claim 및 재접속 검증

## 검증 계획

1. cargo와 retention의 같은 seed 결과가 같은지 확인한다.
2. actual Run claim에서 item/gold/XP/history가 한 번만 반영되는지 확인한다.
3. 같은 settlement/action을 반복 호출해 domain version과 수량이 변하지 않는지 확인한다.
4. 강제 stage 중단 snapshot을 다시 Resume해 COMPLETE로 끝나는지 확인한다.
5. Maker build/play/runtime/screenshot/stop 증거를 기록한다.

## 검증 결과

- pure cargo: gold 100, item quantity 2, defeat retention gold 25, stage count 8
- actual settlement: gold 1800→1900, items 3→4, three members EXP 0→45, history 0→1
- duplicate claim: duplicate=true, mutated=false, gold/version unchanged
- serialized stage resume: COMPLETE, duplicate stable=true
- overflow probe: INVENTORY_FULL, BLOCKED_INVENTORY, mutation 없음
- localized report projector: retention/items/gold/experience + cargo detail
- settlement→squad transition: squad=true, result=false
- reconnect: CLAIMED/COMPLETE, gold 1900, history 1, report restored
- Maker build Error/Warning 0, runtime final Error 0
- screenshots: Archive/Verification/M2-2026-07-11/Phase6/01-Phase6-Settlement-Report.png, 02-Phase6-Return-To-Squad.png