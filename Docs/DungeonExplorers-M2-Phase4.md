# DungeonExplorers M2 — Phase 4 캐릭터·인벤토리·장비·재화

상위 원본: `Docs/DungeonExplorers-M2-GDD.md` Phase 4

## 구현 체크리스트

- ✅ Character schema v2 migration: exp, promotion, 5 skill slots, injury, growth policy, Run lock, equipment version
- ✅ Inventory schema v2: 60칸, starter 3장비, 캐릭터별 WEAPON/ARMOR/ACCESSORY, binding
- ✅ equip/unequip simulation → version/actionId 검증 → apply
- ✅ Resource schema v2: gold operation ID, reward charge 4/4, UTC 6시간 lazy recharge
- ✅ Squad eligibility: duplicate, heavy injury, PendingJob, Run lock
- ✅ Run 시작 시 3인 Combatant snapshot 고정과 character lock
- ✅ 캐릭터 목록/상세/장비/성장방침 최소 UI

## 검증 계획

1. 기존 8-key 계정에서 Characters/Resources/Inventory v1→v2 migration을 확인한다.
2. 장착 전 guardian snapshot과 starter weapon 장착 후 snapshot power 차이가 +3인지 확인한다.
3. 같은 actionId 재호출이 no-op인지 확인한다.
4. 다른 캐릭터에 bound item 장착, stale version, 중복 소대, Run lock 편성을 거절한다.
5. reward charge를 한 번 소비하고 같은 operation ID 재호출에서 추가 차감되지 않는지 확인한다.
6. Run 시작 snapshot이 장착 이후 원본 변경과 분리되는지 확인한다.
7. Maker build/play/runtime/screenshot/stop 증거를 기록한다.

## 백엔드 검증 결과

- domain migration: Characters/Resources/Inventory 3-key v1→v2
- equip power delta: +3
- duplicate equip: mutated=false
- 다른 캐릭터 binding: ITEM_BOUND_TO_OTHER
- stale version: VERSION_CONFLICT
- reward charge: 4→3, duplicate operation 추가 차감 없음
- duplicate squad: CHARACTER_DUPLICATED
- Run snapshot power 45, Run 중 장비 변경 CHARACTER_RUN_LOCKED, claim 뒤 unlock
- 실제 Client→Server unequip RPC: OK version 4
- 8-key claim save: 4,914 bytes, successKeys 8, dirty false
- UIBuilder lint: 43 entities, binding 28개, touch/font warning 0
- 실제 UI 장착 RPC: `starter-weapon`, inventory version 5
- 실제 성장방침 RPC: `BALANCED→OFFENSE`, Character version 8
- 재접속 복원: `OFFENSE`, `starter-weapon`, 8-key load migration 0
- 검증 화면: `Archive/Verification/M2-2026-07-11/Phase4/01-Phase4-Domain-Loop.png`
- 캐릭터/장비/성장 UI: `02`~`06-Phase4-*.png`
- 참고: 최종 아트·가독성은 제작자 시각 QA 대상으로 남기며 기능 권위는 서버 응답으로만 확정한다.
