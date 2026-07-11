# DungeonExplorers M2 — Phase 5 공통 headless 전투 엔진

상위 원본: `Docs/DungeonExplorers-M2-GDD.md` Phase 5

## 구현 체크리스트

- ✅ integer/fixed-point `CombatFormulaLogic`
- ✅ IDLE/MOVING/WINDUP/RESOLVING/RECOVERY/STUNNED/DEAD 상태 전이
- ✅ 6 target rule과 9 explicit effect handler
- ✅ status 5종 계약과 shield stack/expiry
- ✅ 물리/마법/속성/회피/치명타/기습/지속감소
- ✅ 3인 대 다중 일반/보스 90/120초 예산
- ✅ bounded compact replay cue와 결정론 golden case
- ✅ Phase 4 Combatant snapshot에서 실행되는 Run 통합

## 권위 경계

- 서버: 20Hz 고정 step, RNG, 위치, target, effect, HP/shield/status, 승패, 보상 입력을 판정한다.
- 클라이언트: `MOVE_SAMPLE`을 보간하고 cue에 따라 avatar/monster animation, projectile, damage UI만 재생한다.
- Client pause/speed/skip은 서버 결과나 RNG draw를 변경하지 않는다.
- 서버에서는 Sprite/Avatar animation API를 호출하지 않는다.

## 검증 계획

1. 같은 snapshot/seed/simRuleVersion을 두 번 실행해 signature가 같은지 확인한다.
2. 대표 melee/projectile/heal/shield/status/boss pattern effect coverage를 확인한다.
3. normal 1,800 tick, boss 2,400 tick, cue 512, unit 32, projectile 64 예산을 확인한다.
4. Phase 4 실제 Run snapshot을 새 엔진에 전달하고 replay payload를 Client RPC로 수신한다.
5. Maker build/play/runtime/screenshot/stop 증거를 기록한다.

## 검증 결과

- WorldConfig: `PlayerEntityAuthorityCheck=true`, 나머지 두 authority flag는 false
- deterministic golden: `PARTY:214:95:3:0:512:11`
- normal/boss budget probe: 139/216 tick, 355/510 cues, fixed formula 34
- 실제 Phase 4 snapshot Run: `m2-headless-20hz-v1`, PARTY, 150 tick, 376 cues
- 실제 cue: spawn/move/windup/projectile/damage/heal/shield/status/forced-move/death/end
- 상태이상: BURN, POISON, STUN, SLOW, VULNERABLE
- pause/speed/skip 전후 server Run: version 70, state ACTIVE_WAITING_INPUT, node N02로 동일
- Run 종료/claim: version 72, 8-key save 5,177 bytes, dirty false
- Maker build Error/Warning 0, runtime 최종 replay Error 0
- screenshot: `Archive/Verification/M2-2026-07-11/Phase5/01-Phase5-M2-Replay-Complete.png`