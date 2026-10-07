"""Run the authored six-scenario fixture in Lua 5.4 without Maker.

Only native catalog transport, value constructors and execution-environment queries
are doubles. Combat formulas, catalogs, RNG, scenario inputs and cue comparisons
are the project's actual mLua. This is not MSW type/ExecSpace/render verification.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import ROOT, create_harness


def create_fixture_harness():
    """Load the real combat graph with explicit native ports for focused diagnostics."""
    h = create_harness()
    tables = {}
    for file in (ROOT / 'RootDesk/MyDesk/Data/Catalogs').glob('*.csv'):
        with file.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            rows, fields = list(reader), reader.fieldnames
        tables[file.stem] = h.lua.table_from({
            'GetRowCount': lambda _, rows=rows: len(rows),
            'GetCell': lambda _, index, column, rows=rows, fields=fields:
                rows[int(index) - 1].get(fields[int(column) - 1]
                    if isinstance(column, (int, float)) else column, ''),
        })
    h.lua.globals()._DataService = h.lua.table_from({'GetTable': lambda _, name: tables.get(name)})
    h.lua.execute('''
        Vector2=function(x,y) return {x=x,y=y} end
        Vector3=function(x,y,z) return {x=x,y=y,z=z} end
        Color=setmetatable({white={}},{__call=function(_,r,g,b,a)return {r=r,g=g,b=b,a=a}end})
        DataRef=function(id)return {DataId=id}end
        -- Satisfy the diagnostic fixture's Maker-only guard in this explicit native port double.
        -- The EXECUTION marker below identifies the result as host Lua, never Maker evidence.
        Environment.IsMakerPlay=function()return true end
    ''')
    paths = {p.stem: p for p in (ROOT / 'RootDesk/MyDesk').rglob('*.mlua')}
    queue = [p.stem for p in (ROOT / 'RootDesk/MyDesk/Combat').rglob('*.mlua')]
    seen = set()
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        source = paths[name].read_text(encoding='utf-8-sig')
        queue.extend(d for d in re.findall(r'\b_([A-Za-z_]\w*)[.:]', source)
                     if d in paths and d not in seen)
        obj = h.load_class(name)
        obj.IsServer = lambda _: True
        obj.IsClient = lambda _: False
    # The generic harness installs a minimal RUID port. This fixture needs real avatar data too.
    h.classes.pop('PresentationAssetCatalogLogic', None)
    h.load_class('PresentationAssetCatalogLogic').IsServer = lambda _: True
    return h


def run():
    h = create_fixture_harness()
    h.lua.execute('''
        log=function(message) print(message) end
        log_error=function(message) error(message) end
        log("DE-COMBAT-FIXTURE EXECUTION backend=host-lua54")
        _HeadlessCombatLogic:OnBeginPlay()
        local result=_CombatDeterminismFixtureLogic:RunDiagnostics()
        assert(result.ok, "HOST_COMBAT_FIXTURE_FAILED")
    ''')


if __name__ == '__main__':
    run()
