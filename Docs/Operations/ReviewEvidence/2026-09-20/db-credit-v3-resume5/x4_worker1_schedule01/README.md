# x4 worker-1 source timing evidence

This directory is evidence-only. It does not change product code, catalogs, test
catalogs, or the authored workload producer.

`source_timing_driver.py` implements the exact optional timing adapter interface
used by `credit_authored_exploration_flow_probe.run_authored_live`:

```text
install(case, dispatch, loaded_initial)
before_command(command, battle_id, session_before, job_before)
after_command(command, battle_id, result, input_pending, output_pending)
report()
```

The current runnable slice deliberately supports the non-combat live cadence
first. It advances only the host UTC/elapsed clocks to the current source gates:
client result +1250 ms and accepted server step +1000 ms. It omits the authored
0.1 s poll quantization and request/render latency, so its 1/5/10/60 second counts
are a **higher request-rate envelope**, not a measured native cadence.

If an authored step produces a pending battle, the next ACK fails closed unless a
terminal provider completes the presentation path. `combat_source_timed_host_model.py`
now provides that path through explicit headless engine ports:

`StartReplay -> BEGIN -> spawn -> INTRO -> timer ticks -> queued impact/death drain -> outro -> post timer -> RESUME_MANUAL -> LiveAutoExplorationUILogic.Resume/Send -> AUTO_ACK_REPLAY`.

The model does not emit native avatar action-state or sprite-animation-end events.
When normal native animation duration is unavailable, the authored 0.9/3.0 second
`UpdateMotion` timeout and 0.9 second `UpdateImpacts` fallback own progress. This is
reported as **`FALLBACK_SOURCE_TIMED_HOST_MODEL`**, with `nativeCadencePass=false`.
It is a source-timed host demand model, not a Maker/native normal-cadence pass.

Two current authored supplied replays complete through that path:

* basic combat replay: fastest source floor = 2110 ms; host completion/ACK request = 2110 ms;
* authored `MANA_SKILL` replay: fastest source floor = 1060 ms; native completion
  events withheld; `PendingEnd` appears at 300 ms, motion + pending impact are
  released by the authored 0.9 s fallback at 1200 ms, outro runs 1540–1940 ms,
  and the authored resume path requests the exact ACK at 1950 ms.

The host model never assigns/clears `PendingEnd`, `ImpactJobs`, `OutroStarted`, or
`OutroFinished`, and it does not call `Resume` as a success stub. The post-combat
navigation port invokes the authored `ManualExplorationMapGraphPresenterLogic:SupportResumeAfterReplay`,
which reaches the authored `LiveAutoExplorationUILogic:Resume` and `Send`; only the
final network transport is an observation port.

`SourceTimingDriver` accepts `source_timing_terminal_provider` from the host model.
It still validates the exact pending battle identity, monotonic clocks and the
separate fastest source floor before letting the producer issue ACK. The adapter
check records 1950 ms for the MANA replay and preserves the 1060 ms fastest floor.

Current source separates three concepts:

* server strategy/directive `FAST` is simulation policy;
* completed-map auto replay cycles `1x -> 2x -> 4x`, with the authored 0.72 s
  walk interval becoming 0.72/0.36/0.18 s;
* combat replay resets to normal 1x and its authored speed catalog is
  0.5x/1x/2x. No source binding from map 4x to live AUTO_STEP or combat replay
  speed was found.

Therefore this helper does not construct a fictional live 4x scheduler.

Source limits relevant to burst demand:

* live accepted `AUTO_STEP` simulates exactly one scheduler action at a time;
  `ResolveAutoStop` can resolve one immediate replay-producing stop and one
  same-node follow-up encounter, so one accepted step can expose up to two
  sequential pending battle replays/ACKs;
* `AUTO_MAX_STEPS=96`; a terminal final step can remain `RUNNING` until its final
  pending battle ACK is durably saved;
* standard dispatch consumes 10 energy once; energy max is 100 and natural
  regeneration is 1 per 6 real-time minutes;
* heavy injury blocks dispatch eligibility and, if reached during a run, the
  auto policy forces the nearest usable survival exit;
* `AUTO_SLOT_BASE_COUNT=3`, but the current slot counter includes
  `DISPATCHED/CLAIMABLE/SIMULATING` and omits live `RUNNING`. Character-level job
  ownership still treats `RUNNING` as active, so members cannot be reused. This
  means the nominal three-slot value is not a reliable upper bound on concurrent
  live jobs in the current backend.
