"""Manifest lookup and aggregate reload must report the selected operation.

Authored shared catalog methods and ObjectiveCatalogLogic's retained-revision
load state run. Native DataService is an isolated row port; other feature
domains are explicit ports. No Maker, live catalog edit, or DB access.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SharedCatalogLoadContractRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.load_class('DataSetManifestCatalogLogic')
        cls.h.load_class('MasterDataValueLogic', {'IsInteger'})
        cls.h.load_class('FeatureCatalogLogic')
        cls.h.load_class('ObjectiveCatalogLogic', {'Load', 'EnsureLoaded', 'Reload'})

    def setUp(self):
        self.h.lua.execute('''
            serviceTables={}
            _DataService={GetTable=function(_,name) return serviceTables[name] end}
            function installManifest(rows)
                serviceTables.DataSetManifestData={GetRowCount=function() return #rows end,
                    GetCell=function(_,index,column) return rows[index][column] end}
            end
            manifest=_DataSetManifestCatalogLogic
            aggregate=_FeatureCatalogLogic
            aggregate.IsReady=false;aggregate.Revision=0;aggregate.LastErrorCode=''
            calls={}
            function featurePort(name,revision)
                return {Revision=revision,LastErrorCode='',
                    EnsureLoaded=function() table.insert(calls,name..':ensure') return true end,
                    Reload=function() table.insert(calls,name..':reload') return true end}
            end
            _LiveOpsCatalogLogic=featurePort('LIVEOPS',10)
            _MailCatalogLogic=featurePort('MAIL',20)
            _DialogCatalogLogic=featurePort('DIALOG',30)
            _OperatorCatalogLogic=featurePort('OPERATOR',40)
            objective=_ObjectiveCatalogLogic
            objective.IsReady=false;objective.Revision=0;objective.LastErrorCode='';objective.Objectives=nil
            builds=0; rejectCandidate=false
            function objective:BuildCandidate()
                builds=builds+1
                if rejectCandidate then return {ok=false,code='OBJECTIVE_INPUT_INVALID'} end
                return {ok=true,objectives={stable={rewardReceipt='kept',targetCount=5}}}
            end
        ''')

    def test_authored_manifest_minimums_keep_every_declared_value(self):
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.h.lua.globals().installManifest(self.h.lua.table_from(rows, recursive=True))
        for row in rows:
            self.assertEqual(self.h.classes['DataSetManifestCatalogLogic'].GetDeclaredMinimum(
                self.h.classes['DataSetManifestCatalogLogic'], row['dataSetName']), int(row['minRows']))

    def test_invalid_first_minimum_cannot_hide_a_duplicate_declaration(self):
        self.h.lua.execute('''
            for _,bad in ipairs({'-1','bad','','0.5'}) do
                for _,values in ipairs({{bad,'2'},{'2',bad},{'2','2'}}) do
                    installManifest({{dataSetName='Required',minRows=values[1]},
                        {dataSetName='Required',minRows=values[2]}})
                    assert(manifest:GetDeclaredMinimum('Required')==-1,'ambiguous minimum was accepted')
                    local data={GetRowCount=function() return 50 end}
                    assert(manifest:HasDeclaredRows(data,'Required')==false)
                end
            end
        ''')

    def test_unique_invalid_missing_and_zero_declarations_fail_closed(self):
        self.h.lua.execute('''
            assert(manifest:GetDeclaredMinimum('Missing')==-1)
            for _,bad in ipairs({'-1','bad','','0.5','inf'}) do
                installManifest({{dataSetName='Required',minRows=bad}})
                assert(manifest:GetDeclaredMinimum('Required')==-1)
            end
            installManifest({{dataSetName='Optional',minRows='0'}})
            assert(manifest:GetDeclaredMinimum('Optional')==0)
            assert(manifest:GetDeclaredMinimum('Missing')==-1)
            assert(not manifest:HasDeclaredRows({GetRowCount=function()return 20 end},'Optional'))
        ''')

    def test_missing_handle_returns_the_declared_boolean_false(self):
        self.assertIs(self.h.classes['DataSetManifestCatalogLogic'].HasDeclaredRows(
            self.h.classes['DataSetManifestCatalogLogic'], None, 'Required'), False)

    def test_required_rows_accept_only_the_actual_minimum(self):
        self.h.lua.execute('''
            installManifest({{dataSetName='Required',minRows='2'}})
            assert(not manifest:HasDeclaredRows({GetRowCount=function()return 1 end},'Required'))
            assert(manifest:HasDeclaredRows({GetRowCount=function()return 2 end},'Required'))
            assert(manifest:HasDeclaredRows({GetRowCount=function()return 3 end},'Required'))
        ''')

    def test_failed_reload_reports_failure_while_domain_keeps_last_good_revision(self):
        self.h.lua.execute('''
            assert(aggregate:EnsureLoaded() and aggregate.Revision==101 and builds==1)
            local retained=objective.Objectives
            local revision=aggregate.Revision
            rejectCandidate=true;calls={}
            assert(aggregate:Reload()==false,'failed reload was converted to cached ensure success')
            assert(not aggregate.IsReady and aggregate.Revision==revision)
            assert(aggregate.LastErrorCode=='OBJECTIVE:OBJECTIVE_INPUT_INVALID')
            assert(objective.IsReady and objective.Revision==1 and objective.Objectives==retained)
            assert(objective.Objectives.stable.rewardReceipt=='kept' and builds==2)
            assert(#calls==4 and calls[1]=='LIVEOPS:reload' and calls[4]=='OPERATOR:reload')
            -- Serving an already valid domain is independent of reporting an operator reload failure.
            calls={};assert(aggregate:EnsureLoaded() and builds==2)
            assert(aggregate.LastErrorCode=='' and aggregate.Revision==101)
            assert(#calls==4 and calls[1]=='LIVEOPS:ensure' and calls[4]=='OPERATOR:ensure')
        ''')

    def test_successful_retry_updates_the_aggregate_only_after_all_domains_accept(self):
        self.h.lua.execute('''
            assert(aggregate:EnsureLoaded())
            rejectCandidate=true;assert(not aggregate:Reload())
            rejectCandidate=false;calls={}
            assert(aggregate:Reload() and aggregate.IsReady and aggregate.LastErrorCode=='')
            assert(objective.Revision==2 and aggregate.Revision==102)
            assert(#calls==4 and calls[1]=='LIVEOPS:reload' and calls[4]=='OPERATOR:reload')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
