"""Observe the actual current ephemeral application without changing its result.

This host-only observer wraps existing methods, calls each original exactly once,
and retains only scalar command/result metadata. Retired inline selection is not measured. It
does not run an alternative writer, add storage I/O, or expose checkpoint bodies,
keys, account identifiers or RNG state. Diagnostic CPU is NOT native latency.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
import datetime as dt
import json
import tempfile
from pathlib import Path
from typing import Any, Iterator

import credit_exploration_cycle_probe as cycle_probe

ROOT = Path(__file__).resolve().parents[3]
MAX_ROWS = 4096

OBSERVER = r'''
    inlineSelectionRows={};inlineSelectionDropped=0;inlineSelectionErrors=0
    local app=_LiveAutoExplorationApplicationLogic
    local original=app.Execute
    assert(type(original)=='function','actual current application is required')
    app.Execute=function(self,entity,jobId,command,args,version,actionId)
        local completed,result=pcall(original,self,entity,jobId,command,args,version,actionId)
        local observed=pcall(function()
            local allowed={AUTO_LOAD=true,AUTO_STEP=true,AUTO_ACK_BATTLE=true,AUTO_STOP=true}
            local row={command=allowed[command] and command or 'OTHER',
                originalReturned=completed,originalOk=completed and result.ok==true,
                gate=not completed and 'ORIGINAL_FAILURE' or
                    (result.ok==true and 'CURRENT_SUCCESS' or 'CURRENT_REJECTION')}
            if #inlineSelectionRows<4096 then table.insert(inlineSelectionRows,row)
            else inlineSelectionDropped=inlineSelectionDropped+1 end
        end)
        if not observed then inlineSelectionErrors=inlineSelectionErrors+1 end
        if not completed then error(result,0) end
        return result
    end
'''


def install_observer(case: Any) -> None:
    """Wrap the real current entry; never replace native helpers or product source."""
    case.lua.execute(OBSERVER)


def read_observation(case: Any) -> dict:
    g = case.lua.globals()
    rows = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.inlineSelectionRows)))
    if rows == {}:
        rows = []
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise AssertionError('invalid bounded current observation')
    counts = dict(sorted(Counter(row['gate'] for row in rows).items()))
    dropped, errors = int(g.inlineSelectionDropped), int(g.inlineSelectionErrors)
    return {'calls': len(rows), 'gateCounts': counts, 'dropped': dropped,
            'observerErrors': errors, 'complete': dropped == 0 and errors == 0, 'rows': rows}


@contextmanager
def observe_cycles() -> Iterator[list[Any]]:
    """Observe the existing generator without replacing any gameplay method body."""
    cases: list[Any] = []
    original = cycle_probe.prepare_current_cycle

    def prepare(*args: Any, **kwargs: Any) -> Any:
        case = original(*args, **kwargs)
        install_observer(case)
        cases.append(case)
        return case

    cycle_probe.prepare_current_cycle = prepare
    try:
        yield cases
    finally:
        cycle_probe.prepare_current_cycle = original


def build_report(*, directive: str = 'FAST', active_run_v5: bool = False) -> dict:
    if active_run_v5:
        raise ValueError('LEGACY_EXPLORATION_WRITER_REMOVED: v5 writer selection is unsupported')
    with observe_cycles() as cases:
        case = cycle_probe.prepare_current_cycle(directive=directive)
        result = cycle_probe.call_current_cycle(case)
    observation = read_observation(cases[0])
    if not result.ok or observation['calls'] != 1 or not observation['complete']:
        raise AssertionError('current dispatch/load observation incomplete')
    return {'schemaVersion': 2, 'scope': 'CURRENT_EPHEMERAL_DISPATCH_LOAD_DIAGNOSTIC',
            'recordedAtUtc': dt.datetime.now(dt.timezone.utc).isoformat(),
            'directive': directive, 'hostOnly': True, 'nativeDataStorageExecuted': False,
            'storageModel': case.current_dispatch['storageModel'],
            'loadCode': str(result.code), 'selectionObservations': [observation],
            'diagnosticExtraStorageCalls': 0, 'operationalPassClaimed': False,
            'fullFlowComplete': False,
            'limitations': ['Actual dispatch/load only; settlement, reconnect and mature runs are not covered.',
                            'Retired inline selection, paired savings and native billing are not measured.']}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directive', choices=('SAFE', 'FAST', 'TREASURE', 'BOSS'), default='FAST')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--active-run-v5', action='store_true', help='retired option; rejected explicitly')
    args = parser.parse_args()
    target = args.output.resolve()
    if target.is_relative_to(ROOT) or not target.is_relative_to(Path(tempfile.gettempdir()).resolve()):
        raise ValueError('choose a new system temporary evidence path outside the project')
    if target.exists():
        raise FileExistsError(target)
    report = build_report(directive=args.directive, active_run_v5=args.active_run_v5)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=True, indent=2)
        stream.write('\n')
    print(json.dumps({'scope': report['scope'], 'loadCode': report['loadCode']}, sort_keys=True))


if __name__ == '__main__':
    main()
