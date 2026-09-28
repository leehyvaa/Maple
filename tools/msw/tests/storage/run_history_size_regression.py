"""Run authored history retention/UoW code; JSON and storage are explicit ports."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RunHistorySizeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.globals().canonical = lambda raw: json.dumps(json.loads(raw), sort_keys=True)
        for name in ['RunHistoryComponent', 'PersistencePayloadCodecLogic',
                     'PersistenceTextKeyCodecLogic', 'PersistenceCodecAliasCatalogLogic',
                     'MasterDataValueLogic', 'ValidationResultLogic',
                     'PlayerSaveCoordinatorComponent', 'SettlementRewardSupportLogic']:
            self.h.load_class(name)
        tables = {}

        def get_table(_, name):
            if name not in tables:
                with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(
                        encoding='utf-8-sig', newline='') as source:
                    rows = list(csv.DictReader(source))
                tables[name] = self.h.lua.table_from({
                    'GetRowCount': lambda _: len(rows),
                    'GetCell': lambda _, index, key: rows[index - 1].get(key, '')})
            return tables[name]

        self.h.lua.globals()._DataService = self.h.lua.table_from({'GetTable': get_table})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv').open(
                encoding='utf-8-sig', newline='') as source:
            descriptor = next(r for r in csv.DictReader(source) if r['domainKey'] == 'RunHistory')
        for key in ['schemaVersion', 'maxBytes', 'warnBytes']:
            descriptor[key] = int(descriptor[key])
        self.h.lua.globals().historyDescriptor = self.h.lua.table_from(descriptor)
        self.h.lua.execute('''
            _PersistenceDomainRegistryLogic.GetDescriptor=function() return historyDescriptor end
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return {historyMaxEntries=20} end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            _SettlementRewardPolicyLogic={GetExplorationParty=function() return nil end}
            _MasterDataValueLogic.CopyJsonSafe=_MasterDataValueLogic.CopyValue
            history=_RunHistoryComponent
            function makeHistory(n, width)
                local data={schemaVersion=1,dataVersion=1,maxEntries=20,nextSequence=n,
                    entries={schemaVersion=1}}
                for i=1,n do data.entries['settlement-'..i]={sequence=i,runId='run-'..i,
                    -- Distinct descriptions keep this a byte-limit test after shared-row compression.
                    replayAvailable=true,reportFacts={{code='report.test',text=string.rep('한',width)..tostring(i)}}} end
                return data
            end
            function entryCount(data)
                local n=0;for k in pairs(data.entries) do if k~='schemaVersion' then n=n+1 end end
                return n
            end
            function stored(raw)
                local encoded=_PersistencePayloadCodecLogic:EncodePayload(raw,historyDescriptor)
                assert(encoded.ok,encoded.code)
                return encoded.storedJson
            end
            function fits(raw)
                return #_PlayerSaveCoordinatorComponent:BuildByteReport({RunHistory=stored(raw)},
                    {'RunHistory'}).overLimitKeys==0
            end
            -- Warning-free: the coordinator reports neither over-limit nor warning keys.
            function quiet(raw)
                local report=_PlayerSaveCoordinatorComponent:BuildByteReport({RunHistory=stored(raw)},
                    {'RunHistory'})
                return #report.overLimitKeys==0 and #report.warningKeys==0
            end
        ''')

    def runlua(self, code):
        self.h.lua.execute(code)

    def test_reported_byte_size_retains_newest_complete_records(self):
        self.runlua('''
            local data=makeHistory(20,450)
            data.entries['settlement-1'].padding=''
            local base=#stored(_HttpService:JSONEncode(data))
            assert(base<30884,base)
            data.entries['settlement-1'].padding=string.rep('x',30884-base)
            local raw=_HttpService:JSONEncode(data)
            assert(#stored(raw)==30884,#stored(raw))
            assert(not fits(raw))
            local latest=_HttpService:JSONEncode(data.entries['settlement-20'])
            history:ReplaceData(data)
            -- Bound is the warning line: the saved history must not trip PAYLOAD_SIZE_WARNING.
            assert(fits(history.PayloadJson) and quiet(history.PayloadJson))
            assert(#stored(history.PayloadJson)<=historyDescriptor.warnBytes)
            local kept=history:GetData()
            local n=entryCount(kept)
            assert(n<19 and n>=1,n)
            -- Minimal eviction: the oldest kept record was needed to exceed the budget.
            local removed=20-n
            for i=1,removed do
                assert(kept.entries['settlement-'..i]==nil)
                assert(kept.pendingReplayDeletes['run-'..i]==true)
            end
            local oneMore=history:CreateWorkingCopy()
            -- ReplaceData evicts in place; rebuild the unpadded evicted record (removed>=2).
            oneMore.entries['settlement-'..removed]=makeHistory(20,450).entries['settlement-'..removed]
            oneMore.pendingReplayDeletes['run-'..removed]=nil
            assert(#stored(_HttpService:JSONEncode(oneMore))>historyDescriptor.warnBytes)
            assert(canonical(_HttpService:JSONEncode(kept.entries['settlement-20']))==canonical(latest))
        ''')

    def test_steady_state_history_stays_below_warning_line(self):
        self.runlua('''
            -- Realistic ~1.2KB records: 20 would sit between warnBytes and maxBytes.
            local data=makeHistory(20,400)
            local raw=_HttpService:JSONEncode(data)
            local before=#stored(raw)
            assert(before>historyDescriptor.warnBytes and before<=historyDescriptor.maxBytes,before)
            assert(fits(raw) and not quiet(raw))
            history:ReplaceData(data)
            assert(quiet(history.PayloadJson))
            local kept=history:GetData()
            local n=entryCount(kept)
            assert(n<20 and kept.entries['settlement-20']~=nil)
            for i=1,20-n do assert(kept.pendingReplayDeletes['run-'..i]==true) end
            -- Next settlement keeps the bound without re-evicting beyond the minimum.
            local nextData=history:CreateWorkingCopy()
            nextData.entries['settlement-21']={sequence=21,runId='run-21',replayAvailable=true,
                reportFacts={{code='report.test',text=string.rep('한',400)..'21'}}}
            history:ReplaceData(nextData)
            assert(quiet(history.PayloadJson))
            assert(history:GetData().entries['settlement-21']~=nil)
            assert(entryCount(history:GetData())<=n)
        ''')

    def test_multi_eviction_counts_utf8_and_preserves_existing_delete_receipts(self):
        self.runlua('''
            local data=makeHistory(20,1500)
            data.pendingReplayDeletes={schemaVersion=1,alreadyPending=true}
            history:ReplaceData(data)
            local kept=history:GetData()
            assert(fits(history.PayloadJson) and quiet(history.PayloadJson) and entryCount(kept)<10)
            assert(kept.entries['settlement-20']~=nil)
            assert(kept.pendingReplayDeletes.alreadyPending==true)
            for i=1,20-entryCount(kept) do assert(kept.pendingReplayDeletes['run-'..i]) end
        ''')

    def test_count_limit_and_small_payload(self):
        self.runlua('''
            history:ReplaceData(makeHistory(25,1))
            assert(entryCount(history:GetData())==20)
            assert(history:GetData().entries['settlement-6']~=nil)
            history:ReplaceData(history:CreateWorkingCopy())
            assert(entryCount(history:GetData())==20 and fits(history.PayloadJson))
            assert(history:GetData().entries['settlement-6']~=nil)
            assert(history:GetData().pendingReplayDeletes['run-5']==true)
        ''')

    def test_failed_commit_restores_history_and_retry_does_not_duplicate(self):
        self.runlua('''
            history:RestorePayload(_HttpService:JSONEncode(makeHistory(20,450)))
            local before=history.PayloadJson
            local manager={MarkDomainsDirty=function() end,SaveDomainsAtomicAndWait=function() return false end}
            local uow={ok=true,manager=manager,entries={{target=history,domainKey='RunHistory',payloadJson=before}}}
            local run={runId='new-run',winner='ABANDON',settlementOutcome='ABANDON',memberIds={},
                manual={turn=12,replayAvailable=true,replayStorageKey='manual-replay:new-run'}}
            local settlement={settlementId='new-settlement',reportFacts={{code='report.retention',
                detail=string.rep('한',1500)}},cargo={gold=5}}
            _SettlementRewardSupportLogic:SupportUpdateHistory(run,settlement,history)
            assert(fits(history.PayloadJson))
            local commit=_PersistenceUnitOfWorkLogic:Commit(uow,{reason='SETTLEMENT_ACK'})
            assert(not commit.ok and history.PayloadJson==before)
            _SettlementRewardSupportLogic:SupportUpdateHistory(run,settlement,history)
            manager.SaveDomainsAtomicAndWait=function() return true end
            assert(_PersistenceUnitOfWorkLogic:Commit(uow,{reason='SETTLEMENT_ACK'}).ok)
            local saved=history.PayloadJson
            _SettlementRewardSupportLogic:SupportUpdateHistory(run,settlement,history)
            assert(history.PayloadJson==saved)
            assert(history:GetData().entries['new-settlement'].summary.gold==5)
        ''')

    def test_single_oversized_record_is_preserved_for_transaction_rejection(self):
        self.runlua('''
            local data=makeHistory(1,12000)
            history:ReplaceData(data)
            assert(not fits(history.PayloadJson))
            assert(history:GetData().entries['settlement-1']~=nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
