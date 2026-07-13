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

## 2026-07-13 지도·연출·미니게임 확장

- ✅ GDD 부록 15의 8개 외곽 시작점·중간/내부 링·중앙 보스 구조로 21노드/44간선을 재배치하고 현재 노드의 연결 간선을 강조
- ✅ 소대 대표 캐릭터 마커를 현재 노드에 표시하고 선택한 간선을 따라 이동한 뒤 도착 연출을 시작
- ✅ 쇠창살 안전 경로·자물쇠 타이밍·화살 드래그 회피·채광 게이지 4종 수동 미니게임
- ✅ 자원 채집 장면에서 3인 자동 이동·채집 모션·자원 고갈·감각 기반 함정 탐지/해체 후 지도 복귀
- ✅ 이벤트 노드의 애니메이션·설명 로그 팝업과 종료 후 지도 복귀
- ✅ 기존 몬스터 replay·저장·정산 회귀 검증

Maker 검증(2026-07-13): `M2-PH7 CATALOG_OK nodes=21 edges=44 bossDistance=3`, `M2-PH7 CORE_OK ... minigames=4 event=true standaloneTrap=false`를 확인했다. 실제 Player-owned Run에서 N15→N20 이벤트 팝업→N14 채집/SPIKE_PATH→N15→N16 몬스터 replay→지도 복귀를 실행했으며, 마커 이동 로그와 version 190→192 저장을 확인했다. 최종 runtime Error 0, build Error 0.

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
