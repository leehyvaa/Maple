"""Execute actual authored mLua method bodies with Lua 5.4; native/storage ports are explicit test doubles.
Install: python -m pip install -r tools/msw/security_test_requirements.txt
This is not the Maker type checker or a published DataStorage integration test.
"""
import json
import csv
import re
from pathlib import Path
from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[2]

# Composition roots whose Install<Service>Ports methods wire lower services (dependency-cycle plan P5).
COMPOSITION_ROOTS = ('ExplorationDomainCompositionLogic', 'PersistenceCompositionLogic', 'UIScreenShellPortsLogic', 'CombatExecutionCompositionLogic', 'AccountArchiveCompositionLogic', 'ServerApplicationCompositionLogic')
# Port registrations, explicit support handles and the cached operations-policy accessor are wiring,
# not behavior: loaded even when a test selects a method subset.
_PORT_REGISTRATION = re.compile(r'^(Register\w*Port|BuildSupportHandle|GetOperationsPolicy|GetBehaviorPorts)$')
class ScriptSourceInventory:
    """Per-harness path inventory; source contents are never cached here.

    New names and deleted/moved paths refresh the inventory. Existing names are
    stable within a harness; duplicate names in its initial tree remain errors.
    """
    def __init__(self, directory):
        self.directory = directory
        self._paths = None

    def _refresh(self):
        self._paths = {}
        for path in self.directory.rglob('*.mlua'):
            self._paths.setdefault(path.name, []).append(path)

    def matches(self, name):
        if self._paths is None:
            self._refresh()
        found = self._paths.get(name + '.mlua', [])
        if not found or any(not path.is_file() for path in found):
            self._refresh()
            found = self._paths.get(name + '.mlua', [])
        return found


def _composition_text(root_name, inventory):
    # Read the current root body; global text caches leaked across isolated harnesses.
    matches = inventory.matches(root_name)
    return matches[0].read_text(encoding='utf-8-sig') if len(matches) == 1 else ''

# Ignore strings/comments when locating block keywords; a textual replacement can
# otherwise turn an asset name or a comment into executable control flow.
_LUA_WORDS = re.compile(
    r'(?P<comment>--\[(?P<ceq>=*)\[.*?\](?P=ceq)\]|--[^\n]*)'
    r'|(?P<string>\[(?P<seq>=*)\[.*?\](?P=seq)\]|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')'
    r'|(?P<word>[A-Za-z_]\w*)', re.S)


def property_initializers(text: str):
    """Read actual scalar/table initializers, including multiline catalog tables.

    Mask strings/comments only for bracket balancing; evaluate the unchanged
    source. This deliberately does not implement the Maker type checker.
    """
    tokens = re.compile(_LUA_WORDS.pattern + r'|(?P<bracket>[{}\[\]()])|(?P<newline>\n)', re.S)
    declarations = re.compile(r'^[ \t]*property[ \t]+\w+[ \t]+(\w+)[ \t]*=[ \t]*', re.M)
    for declaration in declarations.finditer(text):
        start, stack = declaration.end(), []
        end = len(text)
        for token in tokens.finditer(text, start):
            bracket = token.group('bracket')
            if bracket in ('{', '[', '('):
                stack.append(bracket)
            elif bracket in ('}', ']', ')'):
                if not stack or stack.pop() != {'}': '{', ']': '[', ')': '('}[bracket]:
                    raise AssertionError('Unbalanced property initializer: ' + declaration.group(1))
            elif token.group('newline') is not None and not stack:
                end = token.start()
                break
        if stack:
            raise AssertionError('Unclosed property initializer: ' + declaration.group(1))
        yield declaration.group(1), text[start:end].strip()


def lower_continue(body: str) -> str:
    """Lower for/while continue to Lua 5.4 without skipping authored statements.

    An inner do block keeps the jump outside later locals' scopes and preserves
    break/return. Repeat-until needs different local-variable semantics; refuse it
    explicitly rather than silently emulating it incorrectly. This is not a full
    mLua compiler.
    """
    if 'continue' not in body:
        return body
    words = [(m.group('word'), m.start(), m.end()) for m in _LUA_WORDS.finditer(body)
             if m.group('word') is not None]
    if not any(word == 'continue' for word, _, _ in words):
        return body
    prefix = '__mlua_continue_'
    while prefix in body:
        prefix += '_'
    stack, edits = [], []
    label_count = 0
    for word, start, end in words:
        if word in ('for', 'while', 'repeat', 'if', 'function'):
            stack.append({'kind': word, 'body_start': None, 'label': None})
        elif word == 'do':
            if stack and stack[-1]['kind'] in ('for', 'while') and stack[-1]['body_start'] is None:
                stack[-1]['body_start'] = end
            else:
                stack.append({'kind': 'do', 'label': None})
        elif word in ('end', 'until'):
            if not stack or (word == 'until') != (stack[-1]['kind'] == 'repeat'):
                raise AssertionError('Unbalanced blocks while translating continue')
            block = stack.pop()
            if block['label'] is not None:
                edits.append((block['body_start'], block['body_start'], '\n do\n'))
                edits.append((start, start, '\n end\n ::' + block['label'] + '::\n'))
        elif word == 'continue':
            loop = None
            for block in reversed(stack):
                if block['kind'] == 'function':
                    break  # A callback must never jump into its enclosing caller's loop.
                if block['kind'] in ('for', 'while', 'repeat'):
                    loop = block
                    break
            if loop is None or loop['kind'] == 'repeat' or loop['body_start'] is None:
                raise AssertionError('Unsupported continue outside a for/while body')
            if loop['label'] is None:
                label_count += 1
                loop['label'] = prefix + str(label_count)
            edits.append((start, end, 'goto ' + loop['label']))
    if stack:
        raise AssertionError('Unbalanced blocks while translating continue')
    for start, end, replacement in sorted(edits, reverse=True):
        body = body[:start] + replacement + body[end:]
    return body


_COMPOUND_ASSIGN = re.compile(
    r'([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\])*)\s*(\.\.|[+*/-])=\s*')


def _lua_code_tail(text: str) -> str:
    """Return source with strings and comments removed, for continuation checks only."""
    index, length, kept = 0, len(text), []
    while index < length:
        char = text[index]
        if char in ('"', "'"):
            index += 1
            while index < length:
                if text[index] == '\\':
                    index += 2
                    continue
                if text[index] == char:
                    index += 1
                    break
                index += 1
            kept.append(' ')
            continue
        if char == '-' and index + 1 < length and text[index + 1] == '-':
            break
        kept.append(char)
        index += 1
    return ''.join(kept).rstrip()


def _unclosed_delimiters(text: str) -> int:
    """Count unmatched brackets outside strings and comments. This is not a Lua parser."""
    index, length, stack = 0, len(text), []
    pairs = {')': '(', ']': '[', '}': '{'}
    while index < length:
        char = text[index]
        if char in ('"', "'"):
            index += 1
            while index < length:
                if text[index] == '\\':
                    index += 2
                    continue
                if text[index] == char:
                    index += 1
                    break
                index += 1
            continue
        if char == '-' and index + 1 < length and text[index + 1] == '-':
            break
        if char == '[':
            marker = index + 1
            while marker < length and text[marker] == '=':
                marker += 1
            if marker < length and text[marker] == '[':
                closer = ']' + ('=' * (marker - index - 1)) + ']'
                found = text.find(closer, marker + 1)
                index = length if found < 0 else found + len(closer)
                continue
        if char in ('(', '[', '{'):
            stack.append(char)
        elif char in pairs and stack and stack[-1] == pairs[char]:
            stack.pop()
        index += 1
    return len(stack)


def _needs_compound_continuation(expression: str, next_line: str) -> bool:
    if _unclosed_delimiters(expression) > 0:
        return True
    tail = _lua_code_tail(expression)
    if tail.endswith((' and', ' or', ',')):
        return True
    stripped = next_line.strip()
    return stripped.startswith(('or ', 'and ', '/', '..', '%', '+', '*'))


def _split_compound_block_endings(expression: str) -> tuple[str, str]:
    """Keep inline returns/block ends outside the RHS, including nested callbacks."""
    stack = []
    for token in _LUA_WORDS.finditer(expression):
        word = token.group('word')
        if word == 'return' and not stack:
            return expression[:token.start()].rstrip(), ' ' + expression[token.start():].rstrip()
        if word in ('for', 'while', 'if', 'function', 'repeat'):
            stack.append({'kind': word, 'has_do': False})
        elif word == 'do':
            if stack and stack[-1]['kind'] in ('for', 'while') and not stack[-1]['has_do']:
                stack[-1]['has_do'] = True
            else:
                stack.append({'kind': 'do', 'has_do': True})
        elif word == 'until' and stack and stack[-1]['kind'] == 'repeat':
            stack.pop()
        elif word == 'end':
            if stack:
                stack.pop()
            elif re.fullmatch(r'end(?:\s+end)*\s*', expression[token.start():]):
                return expression[:token.start()].rstrip(), ' ' + expression[token.start():].rstrip()
    return expression, ''


def lower_compound_assignments(body: str) -> str:
    """Lower mLua +=, -=, *= and /=, including an RHS that continues on later lines.

    A closed numeric RHS may be followed by another statement on the same line.
    Continuation lines stay inside the rewritten parentheses. This is not a full compiler.
    """
    lines = body.split('\n')
    index, output = 0, []
    while index < len(lines):
        line = lines[index].rstrip('\r')
        pieces, consumed = [], 0
        while True:
            match = _COMPOUND_ASSIGN.search(line)
            if match is None:
                pieces.append(line)
                break
            pieces.append(line[:match.start()])
            lhs, operator = match.group(1), match.group(2)
            expression, separator, comment = line[match.end():].partition('--')
            expression, ending = _split_compound_block_endings(expression)
            following = re.fullmatch(
                r'\s*([+-]?\d+(?:\.\d+)?)(\s+[A-Za-z_]\w*\s*=\s*[^=].*)', expression)
            if following:
                expression = following.group(1)
                ending = following.group(2) + ending
            else:
                while index + consumed + 1 < len(lines) and _needs_compound_continuation(
                        expression, lines[index + consumed + 1]):
                    consumed += 1
                    extra, extra_separator, extra_comment = lines[index + consumed].rstrip('\r').partition('--')
                    expression = expression.rstrip() + ' ' + extra.strip()
                    if extra_separator and not separator:
                        separator, comment = extra_separator, extra_comment
            expression, trailing = _split_compound_block_endings(expression)
            ending = trailing + ending
            pieces.append(lhs + ' = ' + lhs + ' ' + operator + ' (' + expression.rstrip() + ')')
            line = ending + (' --' + comment if separator else '')
            if _COMPOUND_ASSIGN.search(line) is None:
                pieces.append(line)
                break
        output.append(''.join(pieces))
        index += 1 + consumed
    return '\n'.join(output)


def method_bodies(text: str):
    """Match actual Lua block endings independently of indentation.

    A loop can legally share its method's indentation. Strings and comments
    cannot open or close blocks; callbacks and repeat/until remain nested.
    """
    declarations = re.compile(
        r'^[ \t]*method[ \t]+\w+[ \t]+(?P<name>\w+)'
        r'\((?P<params>[^)]*)\)[ \t]*\r?\n', re.M)
    cursor = 0
    while (declaration := declarations.search(text, cursor)) is not None:
        start = declaration.end()
        stack = []
        for token in _LUA_WORDS.finditer(text, start):
            word = token.group('word')
            if word in ('if', 'function', 'repeat', 'for', 'while'):
                stack.append([word, word in ('for', 'while')])
            elif word == 'do':
                if stack and stack[-1][1]:
                    stack[-1][1] = False
                else:
                    stack.append(['do', False])
            elif word == 'until':
                if not stack or stack[-1][0] != 'repeat':
                    raise AssertionError('Unbalanced repeat: ' + declaration.group('name'))
                stack.pop()
            elif word == 'end':
                if not stack:
                    yield declaration.group('name'), declaration.group('params'), text[start:token.start()]
                    cursor = token.end()
                    break
                if stack[-1][0] == 'repeat':
                    raise AssertionError('Missing until: ' + declaration.group('name'))
                stack.pop()
            elif word == 'method':
                raise AssertionError('Unclosed method: ' + declaration.group('name'))
        else:
            raise AssertionError('Unclosed method: ' + declaration.group('name'))


def create_harness():
    lua = LuaRuntime(unpack_returned_tuples=True, max_memory=128 * 1024 * 1024)
    # Native user inventory is empty until a scenario installs its own player/service port.
    lua.execute('_UserService = { UserEntities = { Values = {} } }')
    classes = {}
    compiled = 0
    source_inventory = ScriptSourceInventory(ROOT / 'RootDesk/MyDesk')

    def load_class(name, only=None):
        nonlocal compiled
        existing = name in classes
        # A full load completes a focused object; existing methods/state stay owned.
        matches = source_inventory.matches(name)
        assert len(matches) == 1, (name, matches)
        text = matches[0].read_text(encoding='utf-8-sig')
        definitions = list(method_bodies(text))
        if only is not None:
            # A focused entry point still executes its production self-call helpers.
            # Follow those local edges instead of requiring each fixture to repeat the list.
            only = set(only)
            by_name = {method: body for method, _, body in definitions}
            pending = list(only)
            while pending:
                method = pending.pop()
                for helper in re.findall(r'\bself\s*:\s*(\w+)\s*\(', by_name.get(method, '')):
                    if helper in by_name and helper not in only:
                        only.add(helper)
                        pending.append(helper)
            if existing and all(classes[name][method] is not None for method in only):
                return classes[name]
        obj = classes[name] if existing else lua.table_from({
            '_T': lua.table(), 'IsClient': lambda _: False, 'IsServer': lambda _: True})
        if not existing:
            lua.globals()['_' + name] = obj
            classes[name] = obj
            for field, expression in property_initializers(text):
                obj[field] = lua.eval(expression.strip())
        for method, params, body in definitions:
            if only is not None and method not in only and not _PORT_REGISTRATION.match(method):
                continue
            if existing and obj[method] is not None:
                continue
            names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
            body = lower_compound_assignments(body)
            try:
                body = lower_continue(body)
                obj[method] = lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n' + body + '\nend')
            except Exception as exc:
                raise AssertionError(name + ':' + method + ': ' + str(exc)) from exc
            compiled += 1
        if not existing:
            install_composition_ports(name)
        return obj

    def install_composition_ports(name):
        # Dependency-cycle plan P5: a lower service calls only the callback its composition root plugs in.
        # The world wires them in the root's OnBeginPlay, which the harness never runs, so each loaded
        # port service is wired here by the same root method. The callbacks resolve their implementation
        # global at call time, exactly like the direct calls they replaced, so stubs keep working.
        for root_name in COMPOSITION_ROOTS:
            if name == root_name:
                continue
            # Production installer names describe capabilities, not necessarily
            # the service class. Discover the actual zero-argument registration
            # body rather than imposing a host-only naming convention on it.
            registration = r'_' + re.escape(name) + r'\s*:\s*Register\w+Port\s*\('
            for installer, params, body in method_bodies(_composition_text(root_name, source_inventory)):
                if installer.startswith('Install') and not params.strip() and re.search(registration, body):
                    root = load_class(root_name)
                    root[installer](root)

    def to_python(value):
        if lua_type(value) != 'table':
            return value
        entries = dict(value.items())
        if entries and set(entries) == set(range(1, len(entries) + 1)):
            return [to_python(entries[i]) for i in range(1, len(entries) + 1)]
        return {str(k): to_python(v) for k, v in entries.items()}

    http = lua.table()
    http.JSONEncode = lambda _, value: json.dumps(to_python(value), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    http.JSONDecode = lambda _, raw: lua.table_from(json.loads(raw), recursive=True) if raw.lstrip().startswith(('{', '[')) else json.loads(raw)
    lua.globals()._HttpService = http
    lua.execute('''
    function isvalid(value) return value ~= nil and value.destroyed ~= true end
    function log(...) end
    function log_warning(...) end
    security_error_logs = {}
    function log_error(message) table.insert(security_error_logs, tostring(message)) end
    function copy(value)
        if type(value) ~= 'table' then return value end
        local result = {}
        for k,v in pairs(value) do result[k] = copy(v) end
        return result
    end
    _MasterDataValueLogic = { CopyValue = function(self, value) return copy(value) end }
    DateTime = { UtcNow = { Elapsed = 1000 } }
    -- Host fixtures are neither a published world nor Maker play unless a test opts in.
    Environment = { IsPublishedPlay = function() return false end, IsMakerPlay = function() return false end }
    -- Operational storage is a port for unrelated use-case fixtures. Live-release tests
    -- replace it with the authored flag implementation and failing storage responses.
    _OperationalFlagLogic = { IsFeatureEnabled = function() return true end }
    -- Progressive dungeon unlock (2026-10-11) is a port for unrelated start/settlement/dispatch fixtures:
    -- every start passes, no clear is recorded, the client locks nothing. dungeon_unlock_regression.py
    -- loads the authored DungeonUnlockPolicyLogic, which replaces this global.
    _DungeonUnlockPolicyLogic = {
        EvaluateStartGate = function() return { ok = true, code = 'OK' } end,
        EvaluateAutoClearGate = function() return { ok = true, code = 'OK' } end,
        EvaluateBossClear = function() return { qualifying = false, code = 'NOT_GATED' } end,
        BuildClientUnlockSnapshot = function() return { schemaVersion = 1, unlockedCount = 0 } end }
    -- Regional policy is an explicit permission port for unrelated fixtures. Dedicated policy tests
    -- replace this with the authored cache and a controlled native PolicyService callback.
    _PaidRandomPolicyLogic = {
        GetView = function() return {state="READY", paidAllowed=true, code="OK"} end,
        CheckPaid = function() return "OK" end,
        CheckScoutJob = function() return "OK" end,
        ShopBlockCode = function() return "" end
    }
    -- Audio is an output port for non-audio fixtures; audio integration tests load the authored classes.
    _AudioCueLogic = {Play=function() return false end, PlayDynamic=function() return false end,
        PlayDynamicScaled=function() return false end}
    _GameAudioPresentationLogic = setmetatable({}, {__index=function(_,key)
        if key == 'ResolveMusic' then return function(_,base) return base end end
        return function() end
    end})
    local sequence = 0
    _UtilLogic = { NewGuid = function() sequence = sequence + 1; return 'server-guid-' .. sequence end }
    _PersistenceDomainRegistryLogic = { ResourcesKey = 'Resources', PendingJobsKey = 'PendingJobs', CharactersKey = 'Characters', InventoryKey = 'Inventory', SquadsKey = 'Squads' }
    _PersistenceRuntimePolicyCatalogLogic = { GetInteger = function() return 64 end }
    -- Tactical gear (2026-10-22) is a port for fixtures that carry no gear: nothing is carried, no trap
    -- springs, no scout reveal or retreat is active. tactical_gear_regression.py loads the authored classes.
    _TacticalGearRunDomainLogic = {
        ParseLoadout = function() return { ok = true, code = 'OK', gearIds = {}, slots = {}, costs = {} } end,
        BuildPartyGear = function() return nil end,
        TriggerTrapOnArrival = function() return nil end,
        GetActiveScout = function() return nil end,
        ProjectClientOwnTraps = function() return nil end,
        ProjectClientGear = function() return nil end,
        CanPlaceTrapHere = function() return false end,
        ApplyMapGear = function() return { ok = false, code = 'TACTICAL_GEAR_STATE_INVALID' } end }
    _TacticalGearLedgerSupportLogic = {
        ChargeLoadout = function() return { ok = true, code = 'OK', mutated = false, operationId = '' } end,
        RefundLoadout = function() return { ok = true, code = 'OK', mutated = false } end }
    _TacticalGearCombatDomainLogic = {
        IsRetreatMovePending = function() return false end,
        ConsumeRetreatMove = function() return false end }
    _TacticalGearAutoLogic = {
        BuildCombatRules = function() return nil end,
        ApplyCombatUses = function() end,
        MergeScoutTypes = function(_, _, discovered) return discovered end,
        BeforeAutoMapAction = function() end,
        CheckSharedBoss = function() end,
        ResolveAutoRetreat = function() return 'NONE' end }
    local tacticalUiPort = { __index = function() return function() return nil end end }
    _TacticalLoadoutUILogic = setmetatable({}, tacticalUiPort)
    _TacticalBagUILogic = setmetatable({}, tacticalUiPort)
    _TacticalHandUILogic = setmetatable({}, tacticalUiPort)
    ''')
    # New isolation checks execute the authored pure read policy even in unrelated fixtures.
    # Keep this as a focused dependency port; a later full registry load still gets the full implementation.
    isolation_methods = ('IsLoadIsolated', 'IsOperationUnavailable', 'IsLoginHookUnavailable')
    # Keep authored read helpers and composition-wired callbacks together; a full later load replaces the port.
    authored_registry = load_class('PersistenceDomainRegistryLogic', only=isolation_methods)
    lua.globals()._PersistenceDomainRegistryLogic = authored_registry
    classes.pop('PersistenceDomainRegistryLogic')
    # Native catalog access is a test port; use the authored mapping instead of weakening UoW ownership.
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv').open(encoding='utf-8-sig', newline='') as rows:
        descriptors = {row['domainKey']: {'componentType': row['componentType'],
                                        'warnBytes': int(row['warnBytes']), 'maxBytes': int(row['maxBytes'])}
                       for row in csv.DictReader(rows) if row['enabled'] == 'true'}
    lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor = (
        lambda _, key: lua.table_from(descriptors[key]) if key in descriptors else None)
    # Snapshot projections expose the authored invasion exchange cost; keep this catalog port data-backed.
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv').open(encoding='utf-8-sig', newline='') as rows:
        exploration_values = {row['ruleId']: int(row['value']) for row in csv.DictReader(rows)}
    lua.globals()._ExplorationRuleCatalogLogic = lua.table_from({
        'GetInteger': lambda _, key: exploration_values[key]})
    lua.globals().authoredExplorationRules = lua.table_from(exploration_values)
    # Mirrors ExplorationRuleCatalogLogic.IsManualMiniGameAutoResolved through the (possibly faked) GetInteger port.
    lua.execute('''
        function ManualMiniGameAutoResolvedByRules(self, miniGameKind)
            if self:GetInteger('MANUAL_MINIGAME_AUTO_RESOLVE') == 1 then return true end
            local kind = miniGameKind == 'MINING_TIMING' and 'MINING' or (miniGameKind or '')
            if kind ~= 'MINING' and kind ~= 'LOCKPICK' and kind ~= 'ARROW_DODGE' and kind ~= 'SPIKE_PATH' then return true end
            return self:GetInteger('MANUAL_MINIGAME_AUTO_' .. kind) == 1
        end
        _ExplorationRuleCatalogLogic.IsManualMiniGameAutoResolved = ManualMiniGameAutoResolvedByRules
    ''')
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv').open(encoding='utf-8-sig', newline='') as rows:
        combat_runtime_values = {row['ruleId']: int(row['integerValue'])
                                 for row in csv.DictReader(rows) if row['valueType'] == 'INTEGER'}
    lua.globals()._CombatRuntimeCatalogLogic = lua.table_from({
        'GetInteger': lambda _, key: combat_runtime_values[key]})
    lua.globals().authoredCombatRuntimeRules = lua.table_from(combat_runtime_values)
    # Server-only squad policy port uses authored values, never a magic minimum roster.
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SquadRuleData.csv').open(encoding='utf-8-sig', newline='') as rows:
        squad_values = {row['ruleId']: int(row['integerValue']) for row in csv.DictReader(rows)}
    lua.globals()._SquadRuleCatalogLogic = lua.table_from({
        'GetInteger': lambda _, key: squad_values[key]})
    # Authored catalog ports retain string cells; storage policy and request limits use their real validators.
    catalog_tables = {}
    for table_name in ('MutationRotationData', 'MutationDifficultyOptionData', 'MutationRuleData',
                       'CombatSpatialRuleData', 'SupportPolicyData', 'OperationsPolicyData',
                       'SkillGradeEconomyData', 'SkillSlotUnlockData', 'PromotionProgressionData',
                       'DataSetManifestData', 'UIPresentationRuleData',
                       'PersistenceRuntimePolicyData', 'RequestRateLimitData',
                       'CombatSkillData', 'CombatEffectData', 'CombatEncounterData', 'CombatFormulaData'):
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (table_name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
            records = list(csv.DictReader(stream))
        catalog_tables[table_name] = lua.table_from({
            'GetRowCount': lambda _, rows=records: len(rows),
            'GetCell': lambda _, index, column, rows=records: rows[int(index) - 1][column],
        })
    def catalog_table(_, name):
        # Canonical compatibility tables use actual authored rows; no released catalog set exists.
        if name not in catalog_tables and name == 'PersistenceCodecAliasData':
            path = ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')
            if path.is_file():
                with path.open(encoding='utf-8-sig', newline='') as stream:
                    records = list(csv.DictReader(stream))
                catalog_tables[name] = lua.table_from({
                    'GetRowCount': lambda _, rows=records: len(rows),
                    'GetCell': lambda _, index, column, rows=records: rows[int(index)-1].get(column, ''),
                })
        return catalog_tables.get(name)
    lua.globals()._DataService = lua.table_from({'GetTable': catalog_table})
    if source_inventory.matches('CatalogResiliencePortLogic'):
        load_class('CatalogResiliencePortLogic')
        load_class('PersistenceCompositionLogic', {'InstallCatalogResiliencePorts'})
        lua.execute('_PersistenceCompositionLogic:InstallCatalogResiliencePorts()')
    load_class('GameDataRepositoryLogic')
    load_class('MasterDataValueLogic')
    # Both clocks and roaming drivers share the authored, storage-free placement queries.
    load_class('ExplorationRunQueryLogic', {'GetPlayerPreparationStopReason', 'IsBossMovementLocked',
                                            'GetMainBossNodeId'})
    # Merged dungeons (2026-10-24): the authored policy answers "not merged" for every classic fixture run
    # (its catalog row names no inner source), so classic paths keep their own grade, power and clocks.
    load_class('MergedDungeonPolicyLogic')
    load_class('MergedMidBossDomainLogic')
    # The central boss guard (2026-10-26) acts only in shared-boss runs with a squad near the boss seat;
    # released-tree fixtures that predate it simply do not have it.
    if source_inventory.matches('ManualExplorationBossGuardDomainLogic'):
        load_class('ManualExplorationBossGuardDomainLogic')
    load_class('ExpeditionWaveSelectionLogic')
    # Runtime policy merges formula-owned integers; execute that production merge
    # so focused combat/event fixtures see the same catalog as the full power host.
    load_class('CombatDefinitionRepositoryLogic', {'GetCombatInteger'})
    runtime_source = (ROOT / 'RootDesk/MyDesk/Combat/Catalog/CombatRuntimeCatalogLogic.mlua').read_text(encoding='utf-8-sig')
    merge_body = next(body for method, _, body in method_bodies(runtime_source)
                      if method == 'MergeCombatDefinitionIntegers')
    merge = lua.eval('function(self, integers)\n' + lower_continue(lower_compound_assignments(merge_body)) + '\nend')
    assert merge(lua.table(), lua.globals().authoredCombatRuntimeRules)
    combat_runtime_values.update({key: int(value) for key, value in lua.globals().authoredCombatRuntimeRules.items()})
    load_class('ValidationResultLogic')
    load_class('DataSetManifestCatalogLogic')
    load_class('SharedStorageBatchLogic')
    load_class('UIPresentationRuleCatalogLogic')
    load_class('CombatActionMetadataPolicyLogic')
    load_class('ScoutTicketPolicyLogic')
    # PendingJobs load/save now share the authored lifecycle schema invariant, including empty legacy branches.
    load_class('FacilityStatePolicyLogic')
    if source_inventory.matches('EntitlementPayloadPolicyLogic'):
        load_class('EntitlementPayloadPolicyLogic')
    # Character load/save and metadata backfill use the same real compatibility policy.
    load_class('CharacterPersistencePolicyLogic')
    load_class('PaidRandomConsumablePolicyLogic')
    # Receipt judgement is a pure domain contract shared by the resource mutation entry points.
    load_class('ResourceLedgerDomainLogic')
    load_class('RandomConsumablePresentationLogic')
    for name in ['AppearancePresetPolicyLogic', 'SkillPlacementPolicyLogic', 'EquipmentOptimizationPolicyLogic', 'CharacterRosterValuePolicyLogic', 'EquipmentOptimizationPresenterLogic', 'SnapshotMatchingPolicyLogic', 'ExplorationModifierPolicyLogic', 'ExplorationMobilityPolicyLogic', 'MonsterSkillExecutionPolicyLogic', 'LiveOpsBoardProjectionLogic', 'AccountExportReadLogic', 'CombatGridGeometryLogic', 'CombatUnitLookupLogic', 'MonsterSkillImpactPolicyLogic', 'CombatDamageCalculationLogic', 'CombatSkillPrimitiveLogic', 'CombatSkillEffectStateLogic', 'CombatSkillRangePolicyLogic', 'InventoryEquipmentBindingPolicyLogic', 'InventoryCreationEquipmentPolicyLogic', 'InventoryDefaultDataDomainLogic']:
        load_class(name)
    # Soul stones (2026-10-22); released-tree fixtures that predate the policy simply do not have it.
    if source_inventory.matches('SoulStonePolicyLogic'):
        load_class('SoulStonePolicyLogic')
    load_class('SkillEffectSchemaLogic')
    load_class('UniqueSkillLifecycleLogic')
    load_class('SkillInheritanceCatalogLogic')
    lua.execute('assert(_SkillInheritanceCatalogLogic:EnsureLoaded())')
    load_class('DiagnosticLogLogic')
    load_class('OperationsPolicyCatalogLogic')
    lua.execute('assert(_OperationsPolicyCatalogLogic:EnsureLoaded())')
    load_class('SupportPolicyCatalogLogic')
    lua.execute('assert(_SupportPolicyCatalogLogic:EnsureLoaded())')
    load_class('MutationCatalogLogic')
    load_class('CombatSpatialCatalogLogic')
    lua.globals().authoredCombatDeployment = lua.eval('_CombatSpatialCatalogLogic:GetDeploymentRules()')
    for name in ['DungeonExperienceLogic', 'OperationalRequestApplicationLogic', 'DiagnosticLogLogic', 'CoreSchemaLogic', 'RequestPayloadCodecLogic', 'MutationDifficultyPolicyLogic',
                 'MutationSchedulePolicyLogic', 'UtcSchedulePolicyLogic', 'SkillMasteryProgressPolicyLogic', 'GameRequestBridgeSupportLogic',
                 'GameRequestBridgeComponent', 'PlayerBootstrapLogic', 'PersistenceRuntimePolicyCatalogLogic',
                 'OperatorProfileCodeLogic', 'OperatorInspectionPolicyLogic', 'OperatorActorIdentitySupportLogic', 'OperatorOperationReceiptStorageLogic', 'DimensionCrystalSplitLogic', 'OperatorFeatureGateSupportLogic', 'OperatorRosterStorageLogic', 'TransferMarketLogic', 'TransferMarketStorageLogic',
                 'TransferMarketApplicationLogic', 'RecruitArrivalPresentationLogic', 'AppearancePresetDomainLogic', 'PlayerResourceSupportLogic', 'PlayerResourceComponent',
                 'PersistenceUnitOfWorkLogic', 'PersistencePayloadCacheLogic', 'PersistenceRecordShapeCodecLogic', 'PersistenceAccountLayoutLogic',
                 'WorldShopEntitlementAdapterLogic', 'WorldShopCrystalDomainLogic',
                 'MonetizationCatalogLogic', 'CommerceApplicationLogic', 'LeagueProjectionSupportLogic',
                 'EndgameApplicationSupportLogic', 'EndgameApplicationLogic']:
        load_class(name)
    for path in (ROOT / 'RootDesk/MyDesk/Shared/Networking').glob('GameRequestBridge*Logic.mlua'):
        load_class(path.stem)
    load_class('PaidCrystalLedgerLogic', {'IsCount', 'NewLedger', 'ValidateReceipt', 'AddReceipt', 'CheckReceipt'})
    # Shared combat hooks are production methods, including when an older focused fixture has no v2 state.
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').open(encoding='utf-8-sig', newline='') as stream:
        presentation_ruids = {row['assetKey']: row['ruid'] for row in csv.DictReader(stream)}
    lua.globals()._PresentationAssetCatalogLogic = lua.table_from({
        'GetRuid': lambda _, key: presentation_ruids.get(key, '')})
    load_class('FixedPointMathLogic')
    load_class('HeadlessCombatResultLogic')
    load_class('CombatInspectionProjectionLogic')
    load_class('CombatTimingPolicyLogic')
    load_class('ExplorationEquipmentReservationDomainLogic')
    load_class('GlobalMailCampaignStateStorageLogic')
    load_class('CombatInspectionPresenterLogic')
    load_class('CombatSkillCastFeedPresenterLogic')
    load_class('DungeonThemePresentationLogic')
    for name in ['UniqueSkillStatusAdapterLogic', 'UniqueSkillActionEffectLogic', 'UniqueSkillTimelineEffectLogic', 'CombatStatusSemanticsLogic', 'CombatStatusLogic', 'MonsterSkillV2CombatLogic', 'MonsterSkillV2EffectLogic',
                 'MonsterSkillV2SpatialLogic', 'MonsterSkillV2PassiveLogic']:
        load_class(name)
    load_class('SkillLoadoutPolicyLogic')
    # Bridge fixtures retain the public entry API while scenarios load/patch the shared implementation.
    load_class('ExplorationSettlementApplicationLogic')
    load_class('ExplorationClosureNoticePolicyLogic')
    load_class('PlayerClientSnapshotProjectorLogic', {'CopyValue', 'ProjectInventory', 'ProjectPendingJobs', 'BuildScreenDataJson', 'BuildJson', 'BuildExpeditionHeader', 'ProjectClinicQuotes'})
    # Aggregates, the save coordinator and the DB manager reach the layers above only through this hub.
    load_class('PersistenceHooksLogic')
    if source_inventory.matches('PersistenceResiliencePortLogic'):
        load_class('PersistenceResiliencePortLogic')
        if source_inventory.matches('ReleasedOwnedWritePolicyLogic'):
            load_class('ReleasedOwnedWritePolicyLogic')
            load_class('PersistenceCompositionLogic', {'InstallResilienceRecoveryPorts'})
            lua.execute('_PersistenceCompositionLogic:InstallResilienceRecoveryPorts()')
    # New memory-only contracts are real authored dependencies; old exported releases lack them.
    if source_inventory.matches('ResiliencePolicyLogic'):
        for name in ('LiveOpsCatalogLogic', 'OperationalFlagLogic', 'ResiliencePolicyLogic'):
            load_class(name)
    # Node loot, dungeon equipment and soul stone rules are authored dependencies of exploration,
    # settlement and the engraving screens (2026-10-22); exported releases before them lack the sources.
    for name in ('NodeLootDomainLogic', 'DungeonEquipmentDomainLogic', 'SoulStonePolicyLogic', 'SoulStonePresentationLogic'):
        if source_inventory.matches(name):
            load_class(name)
    # The infinite tower's saved-progress check and combat reinforcements (2026-10-23) are authored dependencies of
    # the Resources load validation and the combat engine; exported releases before them lack the sources.
    for name in ('InfiniteTowerProgressDomainLogic', 'CombatReinforcementLogic'):
        if source_inventory.matches(name):
            load_class(name)
    for name in ('UIRequestWaitLogic', 'ManualRequestRecoveryLogic', 'FacilityRequestRecoveryLogic', 'HeadquartersLeagueRequestLogic', 'CharacterAppearanceRequestRecoveryLogic', 'ExpeditionDispatchRequestRecoveryLogic', 'LeagueEntryRequestRecoveryLogic', 'ChampionsRequestRecoveryLogic', 'ChampionsCommandRecoveryLogic', 'ChampionsRoundRecoveryLogic', 'ChampionsFrozenWriteStorageLogic', 'ChampionsFrozenReplayStorageLogic', 'EphemeralTakeoverRecoveryLogic', 'ResilienceRequestDomainPolicyLogic', 'AccountAvailabilityPresentationLogic', 'LegacyTerminalReferenceStorageLogic', 'LegacyTerminalMigrationLogic',
                 'PersistenceRecoverySupportLogic', 'PersistenceWritePipelineLogic'):
        if source_inventory.matches(name):
            load_class(name)

    if source_inventory.matches('PersistenceBootstrapPortLogic'):
        load_class('PersistenceBootstrapPortLogic')
        load_class('PlayerBootstrapWorkflowSupportLogic')
        if list(ROOT.glob('RootDesk/MyDesk/**/PlayerBootstrapCommitSupportLogic.mlua')):
            load_class('PlayerBootstrapCommitSupportLogic')
        load_class('PersistenceCompositionLogic', {'InstallBootstrapWorkflowPorts'})
        lua.execute('_PersistenceCompositionLogic:InstallBootstrapWorkflowPorts()')

    from types import SimpleNamespace
    return SimpleNamespace(lua=lua, classes=classes, load_class=load_class, compiled=lambda: compiled)
