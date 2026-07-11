# DungeonExplorers M2 — Phase 7 하급 숲 수동 던전

상위 원본: Docs/DungeonExplorers-M2-GDD.md Phase 7

## 구현 체크리스트

- ✅ 21노드/44간선/9 encounter DataSet
- ✅ graph/ref/start/boss-distance validator
- ✅ 13 command allow-list와 모든 node handler
- ✅ supply/mobility/knowledge/trace/environment
- ✅ player 1 + deterministic NPC 7 parties
- ✅ encounter/retreat/alliance
- ✅ boss/escape/closure/retire
- ✅ bounded AdvanceUntilStop
- ✅ 수동 던전 E2E UI

Maker 검증: Player-owned ActiveRun에서 `SCOUT_NODE`와 `MOVE_PARTY(N02)`를 RPC로 실행해 version 81→82→83, turn 0→1→2, knowledge 0→8, node N01→N02를 확인했다. Build/runtime Error 0. 증거: `Archive/Verification/M2-2026-07-12/Phase7/02-Phase7-Manual-RPC-N02.png`.

## 백엔드 검증 결과

- DataSet: 21 nodes, 44 edges, 9 encounters, 8 starts, boss shortest distance 9
- deterministic core: parties 8, trace 15, equal signature
- stable ownership: P01~P08 RunPartyState object 분리, map-root 사용자 상태 없음
- terminal: FINISHED_PORT, FINISHED_ESCAPE, RETIRED, FINISHED_BOSS, TIMEOUT
- alliance: A:P01:P02, retreat/attack/cooperate 분기
- bounded trace cap 256, AdvanceUntilStop cap 32
- timeout: turn 60, stop SETTLEMENT
- Maker build Error/Warning 0, runtime Error 0
- 남음: ActiveRun command RPC와 21-node manual dungeon UI