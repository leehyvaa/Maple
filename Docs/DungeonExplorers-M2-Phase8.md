# DungeonExplorers M2 — Phase 8 자동 탐험

상위 원본: `Docs/DungeonExplorers-M2-GDD.md` Phase 8

## 완료 항목

- ✅ SAFE/FAST/TREASURE/BOSS 4 directive
- ✅ forced priority → score → Dijkstra cost → stable ID tie-break
- ✅ 128개 제한 DecisionTrace
- ✅ PendingJobs의 DISPATCHED → CLAIMABLE → SIMULATING → SETTLEMENT
- ✅ `DateTime.UtcNow.Elapsed` 기반 deadline과 재접속 lazy completion
- ✅ claim에서만 headless simulation 및 Phase 6 settlement 실행
- ✅ 파견/대기/완료 3상태 UI, UIBuilder lint clean
- ✅ Timer/Event cleanup

## Maker 증거

- `M2-PH8 AUTO_OK directives=4 deterministic=true`
- `M2-PH8 RPC_START directive=FAST code=OK`
- `M2-VERIFY PH8_READY state=CLAIMABLE version=2 transitions=2`
- `M2-PH8 RPC_CLAIM ... code=OK state=SETTLEMENT`
- `M2-VERIFY PH8_FINAL state=SETTLEMENT result=COMPLETE trace=128 transitions=4 completePanel=true`
- 재시작 후 `M2-VERIFY PH8_RECONNECT_READY state=CLAIMABLE transitions=2`
- Build/runtime Error 0

스크린샷: `Archive/Verification/M2-2026-07-12/Phase8/01-Phase8-Auto-Settlement.png`

