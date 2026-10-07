"""Execute the authored UoW against account memory and save ports, without Maker."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class UowReceiptConflictRegression(unittest.TestCase):
    def test_conflicting_receipts_restore_every_participant_before_dirty_or_save(self):
        h = create_harness()
        h.load_class('PersistenceUnitOfWorkLogic')
        h.lua.execute('''
            local logic=_PersistenceUnitOfWorkLogic
            local dirty,saves=0,0
            local manager={MarkDomainsDirty=function()dirty=dirty+1 end,
                SavePaidCrystalAndWait=function()saves=saves+1;return true end,
                SaveOperatorReceiptAndWait=function()saves=saves+1;return true end}
            for _,mode in ipairs({'changed','unchanged','deferred'}) do
                local resources={PayloadJson='original-wallet',RestorePayload=function(self,raw)self.PayloadJson=raw end}
                local core={PayloadJson='original-receipts',RestorePayload=function(self,raw)self.PayloadJson=raw end}
                local work={ok=true,manager=manager,entries={
                    {target=resources,domainKey='Resources',payloadJson=resources.PayloadJson},
                    {target=core,domainKey='PlayerCore',payloadJson=core.PayloadJson}}}
                if mode~='unchanged' then
                    resources.PayloadJson='mutated-wallet';core.PayloadJson='mutated-receipts'
                end
                local result=logic:Commit(work,{paidReceipt={},operatorReceipt={},
                    deferKeys=mode=='deferred' and {'Resources','PlayerCore'} or {}})
                assert(not result.ok and result.code=='PERSISTENCE_RECEIPT_CONFLICT')
                assert(resources.PayloadJson=='original-wallet' and core.PayloadJson=='original-receipts',
                    'a rejected UoW must not leave changes for the next autosave')
                assert(dirty==0 and saves==0)
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
