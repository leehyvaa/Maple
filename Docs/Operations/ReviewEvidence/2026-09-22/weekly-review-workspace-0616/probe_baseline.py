"""Reproduce the original UI failures from Git bytes in memory, without checkout."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT = next(p for p in Path(__file__).resolve().parents if (p / '.git').exists())
COMMIT = 'a9fa163662c89cf66ca292af39dfde6b4633a6c0'


def main():
    destination = Path(__file__).with_name('before_verified.json')
    if destination.exists():
        raise SystemExit('Evidence already exists')
    test = ROOT / 'tools/msw/tests/ui/operator_workspace_regression.py'
    spec = importlib.util.spec_from_file_location('workspace_baseline_probe', test)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fixture = module.OperatorWorkspaceTests()
    fixture.setUp()
    lua = fixture.h.lua
    from mlua_test_harness import property_initializers, lower_continue
    source = subprocess.check_output([
        'git', 'show', COMMIT + ':RootDesk/MyDesk/Operator/UI/OperatorWorkspaceUILogic.mlua'
    ], cwd=ROOT).decode('utf-8-sig')
    old = lua.table_from({'_T': lua.table()})
    for name, expression in property_initializers(source):
        old[name] = lua.eval(expression)
    for name, params, body in re.findall(
        r'^\t(?:method\s+\w+|handler)\s+(\w+)\((.*?)\)\s*\n(.*?)^\tend\s*$', source, re.M | re.S
    ):
        names = [part.strip().split()[-1] for part in params.split(',') if part.strip()]
        old[name] = lua.eval('function(self' + (', ' + ', '.join(names) if names else '')
                             + ')\n' + lower_continue(body) + '\nend')
    lua.globals()._OperatorWorkspaceUILogic = old
    lua.globals().workspace = old
    lua.execute(r'''
        install(51, 'normal'); workspace:RequestAccounts(''); finish_scan()
        receivedRows = #workspace.Rows
        firstVisible = table.concat(visible_codes(), ',')
        local before = listCalls; click_next(); deliver_list()
        secondVisible = table.concat(visible_codes(), ','); nextPageServerCalls = listCalls - before
        workspace:OpenAccount('PROFILE01'); deliver_detail(); workspace:SelectSection(4); deliver_detail()
        local lists, details = listCalls, detailCalls; click_next()
        detailNextListCalls = listCalls - lists; detailNextDetailCalls = detailCalls - details
        approve_reclaim('PROFILE01'); open_reclaim('PROFILE02'); workspace:CommitDraft()
        wrongTargetPreview = sentCommit and sentCommit.previewId or ''
    ''')
    keys = ['receivedRows', 'firstVisible', 'secondVisible', 'nextPageServerCalls',
            'detailNextListCalls', 'detailNextDetailCalls', 'wrongTargetPreview']
    result = {key: lua.globals()[key] for key in keys}
    result.update(sourceCommit=COMMIT, mode='ORIGINAL_GIT_SOURCE_IN_MEMORY_WITH_SCAN_COMPLETED',
                  nativePorts='UI/storage/transport; no live account or engine mutation')
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
