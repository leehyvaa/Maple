"""Observe original inline decisions without changing their inputs or results.

This host-only observer wraps existing methods, calls each original exactly once,
and retains scalar metadata from JSON strings the original writer produced. It
does not run an alternative writer, add storage I/O, or expose checkpoint bodies,
keys, account identifiers or RNG state. Diagnostic CPU is NOT native latency.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
import datetime as dt
import json
from pathlib import Path
from typing import Any, Iterator

import credit_exploration_cycle_probe as cycle_probe

ROOT = Path(__file__).resolve().parents[3]
MAX_ROWS = 4096

OBSERVER = r'''
    inlineSelectionRows={};inlineSelectionDropped=0;inlineSelectionErrors=0
    local app=_LiveAutoExplorationApplicationLogic
    local original=app.SaveSessionForJob
    assert(type(original)=='function','actual inline writer is required')
    app.SaveSessionForJob=function(self,entity,session,data,job)
        local storage=_ExplorationCheckpointStorageLogic
        local http=_HttpService
        local encodeValue,encodeJson=storage.EncodeValue,http.JSONEncode
        local row={phase=cyclePhase or 'UNSPECIFIED',writerEnabled=self.InlineSessionWritesEnabled==true}
        local metadataOk=pcall(function()
            local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor(_PersistenceDomainRegistryLogic.PendingJobsKey)
            row.plainOwner=descriptor~=nil and descriptor.codecId=='PASS_THROUGH'
            row.identityMatches=type(session.run)=='table' and session.run.runId==job.jobId
            if descriptor~=nil then row.warnBytes=descriptor.warnBytes;row.maxBytes=descriptor.maxBytes end
        end)
        if not metadataOk then inlineSelectionErrors=inlineSelectionErrors+1 end
        storage.EncodeValue=function(service,value)
            local result=encodeValue(service,value)
            -- Replay preparation also encodes values; observe only this main body.
            pcall(function()
                if type(value)=='table' and value.jobId==job.jobId and type(value.run)=='table' then
                    row.mainEncodeOk=result.ok==true
                    if result.ok then
                        row.storedBytes=#result.storedJson;row.logicalBytes=result.logicalBytes
                    end
                end
            end)
            return result
        end
        http.JSONEncode=function(service,value)
            local result=encodeJson(service,value)
            pcall(function()
                if value==data then
                    if job.liveCheckpoint==nil then row.omittedOwnerBytes=#result
                    elseif job.liveCheckpoint.kind=='LIVE_INLINE_V1' then row.candidateOwnerBytes=#result end
                end
            end)
            return result
        end
        local completed,result=pcall(original,self,entity,session,data,job)
        -- Restore even on an original writer exception, before propagating it.
        storage.EncodeValue=encodeValue;http.JSONEncode=encodeJson
        local observed=pcall(function()
            local function credits(bytes) return math.max(1,math.ceil(bytes/4000)) end
            row.originalReturned=completed
            row.originalOk=completed and result.ok==true
            row.selected=completed and result.ok==true and type(result.reference)=='table'
                and result.reference.kind=='LIVE_INLINE_V1'
            if row.storedBytes~=nil then row.mainCredits=credits(row.storedBytes) end
            if row.candidateOwnerBytes~=nil then row.candidateCredits=credits(row.candidateOwnerBytes) end
            if row.omittedOwnerBytes~=nil then row.omittedOwnerCredits=credits(row.omittedOwnerBytes) end
            if not row.writerEnabled then row.gate='WRITER_DISABLED'
            elseif not row.identityMatches then row.gate='IDENTITY_FALLBACK'
            elseif not row.plainOwner then row.gate='OWNER_CODEC_FALLBACK'
            elseif not row.originalOk then row.gate='ORIGINAL_FAILURE'
            elseif row.selected then row.gate='SELECTED'
            elseif row.storedBytes==nil then row.gate='UNOBSERVED_MAIN'
            elseif row.storedBytes>32768 then row.gate='STORED_BODY_LIMIT'
            elseif row.logicalBytes>196608 then row.gate='LOGICAL_BODY_LIMIT'
            elseif row.candidateOwnerBytes~=nil and row.candidateOwnerBytes>math.min(row.warnBytes,row.maxBytes) then
                row.gate='WHOLE_OWNER_LIMIT'
            elseif row.candidateCredits~=nil and row.mainCredits~=nil then row.gate='WHOLE_OWNER_CREDIT_BOUND'
            else row.gate='UNEXPLAINED_FALLBACK' end
            row.storedBodyLimitExceeded=row.storedBytes~=nil and row.storedBytes>32768
            row.logicalBodyLimitExceeded=row.logicalBytes~=nil and row.logicalBytes>196608
            if #inlineSelectionRows<4096 then table.insert(inlineSelectionRows,row)
            else inlineSelectionDropped=inlineSelectionDropped+1 end
        end)
        if not observed then inlineSelectionErrors=inlineSelectionErrors+1 end
        if not completed then error(result) end
        return result
    end
'''


def install_observer(case: Any) -> None:
    """Install after the real cycle setup; no product source is rewritten."""
    case.lua.execute(OBSERVER)


def read_observation(case: Any) -> dict:
    g = case.lua.globals()
    raw = str(g._HttpService.JSONEncode(g._HttpService, g.inlineSelectionRows))
    rows = json.loads(raw)
    if rows == {}:
        rows = []
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise AssertionError('invalid bounded inline observation')
    counts = dict(sorted(Counter(row['gate'] for row in rows).items()))
    extrema = {}
    for name in ('storedBytes', 'logicalBytes', 'candidateOwnerBytes', 'omittedOwnerBytes'):
        values = [row[name] for row in rows if name in row]
        extrema[name] = {'min': min(values), 'max': max(values)} if values else None
    dropped, errors = int(g.inlineSelectionDropped), int(g.inlineSelectionErrors)
    return {'calls': len(rows), 'gateCounts': counts, 'sizes': extrema,
            'dropped': dropped, 'observerErrors': errors,
            'complete': dropped == 0 and errors == 0
                and not any(key in counts for key in ('UNOBSERVED_MAIN', 'UNEXPLAINED_FALLBACK')),
            'rows': rows}


@contextmanager
def observe_cycles() -> Iterator[list[Any]]:
    """Observe the existing generator without replacing any gameplay method body."""
    cases: list[Any] = []
    original = cycle_probe.prepare_cycle

    def prepare(*args: Any, **kwargs: Any) -> Any:
        case = original(*args, **kwargs)
        install_observer(case)
        cases.append(case)
        return case

    cycle_probe.prepare_cycle = prepare
    try:
        yield cases
    finally:
        cycle_probe.prepare_cycle = original


def build_report(*, directive: str = 'BOSS', active_run_v5: bool = False) -> dict:
    import credit_full_flow_probe as full_flow

    with observe_cycles() as cases:
        try:
            lifecycle = full_flow.build_actual_lifecycle_report(strategy=directive, active_run_v5=active_run_v5)
        except Exception:
            # Preserve scalar partial observations when the strict producer manifest
            # rejects concurrent edits. This is NOT an accepted equality/cost report;
            # the original failure and nonzero exit are preserved unchanged.
            partial = []
            for case in cases:
                try:
                    row = read_observation(case)
                    if row['calls']:
                        partial.append({key: row[key] for key in ('calls', 'gateCounts', 'sizes', 'complete')})
                except Exception:
                    partial.append({'complete': False, 'observationReadFailed': True})
            try:
                print(json.dumps({'scope': 'FAILED_LIFECYCLE_INLINE_DIAGNOSTIC_ONLY',
                                  'acceptedEvidence': False, 'selections': partial}, sort_keys=True))
            except Exception:
                pass  # A failed diagnostic sink must not replace the original exception.
            raise
    observations = [read_observation(case) for case in cases]
    active = [row for row in observations if row['calls']]
    if len(active) != 2 or not all(row['complete'] for row in active):
        raise AssertionError('both complete original writer observations are required')
    pair = lifecycle['comparisons'][0]
    return {'schemaVersion': 1, 'scope': 'ACTUAL_LIFECYCLE_INLINE_SELECTION_V1',
            'recordedAtUtc': dt.datetime.now(dt.timezone.utc).isoformat(),
            'directive': directive, 'hostOnly': True, 'nativeDataStorageExecuted': False,
            'isolatedHostV5WriterEnabled': active_run_v5,
            'operationalPassClaimed': False, 'fullFlowComplete': False,
            'sourceHashes': lifecycle['sourceHashes'],
            'producerManifestKind': lifecycle['producerManifestKind'],
            'changedInputsDuringRun': lifecycle['changedInputsDuringRun'],
            'equality': lifecycle['equality'], 'comparisons': lifecycle['comparisons'],
            'selectionObservations': active,
            'incrementalSavings': {key: pair['before']['totals'][key] - pair['after']['totals'][key]
                                   for key in ('Get', 'Set', 'Delete', 'ListSorted')},
            'creditModelAuthority': 'ARCHIVED_MODEL; Delete is requested-key count, not native billing',
            'limits': {'storedBodyBytes': 32768, 'logicalBodyBytes': 196608, 'observations': MAX_ROWS},
            'diagnosticExtraStorageCalls': 0,
            'limitations': ['Pure host wrappers retain only scalar output metadata; no engine billing or native latency.',
                            'The existing lifecycle coverage and excluded phases remain unchanged.',
                            'Fallback reasons do not authorize raising caps, changing gameplay or enabling the writer.']}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directive', choices=('SAFE', 'FAST', 'TREASURE', 'BOSS'), default='BOSS')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--active-run-v5', action='store_true', help='enable v5 only in this isolated host run')
    args = parser.parse_args()
    target = args.output.resolve()
    if not target.is_relative_to(ROOT / 'Docs/Operations/ReviewEvidence') or target.exists():
        raise ValueError('choose a new project evidence path')
    report = build_report(directive=args.directive, active_run_v5=args.active_run_v5)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=True, indent=2)
        stream.write('\n')
    print(json.dumps({'equality': report['equality'], 'savings': report['incrementalSavings'],
                      'selections': [{key: row[key] for key in ('calls', 'gateCounts', 'sizes', 'complete')}
                                     for row in report['selectionObservations']]}, sort_keys=True))


if __name__ == '__main__':
    main()
