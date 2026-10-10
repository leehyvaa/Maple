"""Exercise authored harness discovery/compiler bodies without world setup or native IO."""
import ast
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
HARNESS = ROOT / 'tools/msw/mlua_test_harness.py'
spec = importlib.util.spec_from_file_location('inventory_harness_under_test', HARNESS)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
tree = ast.parse(HARNESS.read_text(encoding='utf-8-sig'))
create = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'create_harness')


def loader(root):
    # Compile the exact initialization and nested loader/port bodies, omitting only
    # unrelated world CSV/service fixture setup after these definitions.
    body = []
    for node in create.body:
        if isinstance(node, ast.FunctionDef):
            if node.name in {'load_class', 'install_composition_ports'}:
                body.append(node)
            if node.name == 'install_composition_ports':
                break
        else:
            body.append(node)
    body.append(ast.Return(value=ast.Name(id='load_class', ctx=ast.Load())))
    function = ast.FunctionDef(name='isolated_loader', args=create.args, body=body,
                              decorator_list=[], returns=None, type_comment=None)
    definition = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    context = dict(module.__dict__, ROOT=root)
    exec(compile(definition, str(HARNESS), 'exec'), context)
    return context['isolated_loader']()


def write(root, relative, value=11):
    path = root / 'RootDesk/MyDesk' / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'''@Logic
script Probe extends Logic
    property number Value = 7
    property table Owned = {{}}
    method number Selected()
        return self:Support()
    end
    method number Support()
        return {value}
    end
    method number Later()
        return {value} + self.Value
    end
end
''', encoding='utf-8')
    return path


class HarnessSourceInventoryRegression(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='msw-harness-source-')
        self.root = Path(self.directory.name).resolve()
        if self.root.parent != Path(tempfile.gettempdir()).resolve():
            raise AssertionError('Unexpected fixture cleanup path')
        self.addCleanup(self.directory.cleanup)

    def test_same_root_compiles_actual_selected_method_and_helper(self):
        write(self.root, 'Feature/Probe.mlua')
        load = loader(self.root)
        obj = load('Probe', {'Selected'})
        self.assertEqual(11, obj.Selected(obj))
        self.assertIsNone(obj.Later)
        self.assertIs(obj, load('Probe'))

    def test_initial_duplicate_names_are_rejected_before_publication(self):
        write(self.root, 'A/Probe.mlua')
        write(self.root, 'B/Probe.mlua', 23)
        with self.assertRaises(AssertionError):
            loader(self.root)('Probe')

    def test_missing_class_rejected_then_new_name_discovered(self):
        load = loader(self.root)
        with self.assertRaises(AssertionError):
            load('Probe')
        write(self.root, 'Created/Probe.mlua', 23)
        obj = load('Probe', {'Selected'})
        self.assertEqual(23, obj.Selected(obj))

    def test_deleted_class_is_rejected_on_selected_reload(self):
        path = write(self.root, 'A/Probe.mlua')
        load = loader(self.root)
        load('Probe', {'Selected'})
        path.unlink()
        with self.assertRaises(AssertionError):
            load('Probe', {'Later'})

    def test_moved_source_refreshes_path_and_reads_current_selected_body(self):
        path = write(self.root, 'A/Probe.mlua', 11)
        load = loader(self.root)
        obj = load('Probe', {'Selected'})
        path.unlink()
        write(self.root, 'Moved/Probe.mlua', 29)
        later = load('Probe', {'Later'})
        self.assertIs(obj, later)
        self.assertEqual(36, later.Later(later))

    def test_selected_extension_reads_new_text_without_resetting_owned_state(self):
        write(self.root, 'Feature/Probe.mlua', 11)
        load = loader(self.root)
        obj = load('Probe', {'Selected'})
        obj.Value = 100
        write(self.root, 'Feature/Probe.mlua', 29)
        later = load('Probe', {'Later'})
        self.assertIs(obj, later)
        self.assertEqual(129, later.Later(later))
        self.assertEqual(11, later.Selected(later), 'previously compiled method semantics remain retained')

    def test_harness_objects_and_property_tables_are_independent(self):
        write(self.root, 'Feature/Probe.mlua', 11)
        first = loader(self.root)('Probe', {'Selected'})
        first.Value = 100
        first.Owned.marker = 'first'
        write(self.root, 'Feature/Probe.mlua', 29)
        second = loader(self.root)('Probe', {'Selected'})
        self.assertEqual(29, second.Selected(second))
        self.assertEqual(7, second.Value)
        self.assertIsNone(second.Owned.marker)

    def test_full_load_completes_partial_object_and_preserves_overrides_and_state(self):
        write(self.root, 'Feature/Probe.mlua', 11)
        load = loader(self.root)
        obj = load('Probe', {'Selected'})
        obj.Value = 100
        obj.Owned.marker = 'retained'
        override = lambda _: 83
        obj.Support = override
        completed = load('Probe')
        self.assertIs(obj, completed)
        self.assertEqual(111, completed.Later(completed))
        self.assertEqual(83, completed.Selected(completed))
        self.assertEqual('retained', completed.Owned.marker)
        self.assertIs(obj, load('Probe'))

    def test_composition_text_has_no_global_stale_content(self):
        path = write(self.root, 'Feature/Probe.mlua', 11)
        inventory = module.ScriptSourceInventory(self.root / 'RootDesk/MyDesk')
        first = module._composition_text('Probe', inventory)
        write(self.root, 'Feature/Probe.mlua', 29)
        second = module._composition_text('Probe', inventory)
        self.assertNotEqual(first, second)
        self.assertIn('return 29', second)
        path.unlink()
        self.assertEqual('', module._composition_text('Probe', inventory))

    def test_composition_installer_discovered_by_actual_registration_not_service_suffix(self):
        path = write(self.root, 'Feature/Probe.mlua')
        path.write_text('''@Logic
script Probe extends Logic
    property table Owned = {}
    method void RegisterChangedPort(table port)
        self.Owned = port
    end
end
''', encoding='utf-8')
        root = path.parent / 'ServerApplicationCompositionLogic.mlua'
        root.write_text('''@Logic
script ServerApplicationCompositionLogic extends Logic
    method void OnBeginPlay()
        error("world lifecycle must not run in the host loader")
    end
    method void InstallPolicyPorts()
        _Probe:RegisterChangedPort({ changed = function() return 37 end })
    end
    method void InstallOtherPorts()
        _OtherService:RegisterChangedPort({ changed = function() return 99 end })
    end
end
''', encoding='utf-8')
        obj = loader(self.root)('Probe')
        self.assertIsNotNone(obj.Owned.changed)
        self.assertEqual(37, obj.Owned.changed())


if __name__ == '__main__':
    unittest.main(verbosity=2)
