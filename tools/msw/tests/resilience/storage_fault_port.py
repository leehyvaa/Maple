"""Memory-only storage/time port for authored mLua fault tests.

This port has no native-storage or network dependency. Its guard models the
Maker-only/flag contract; running it on a host is not Maker verification.
"""
import copy
import math


class FaultClock:
    def __init__(self):
        self.seconds = 0.0
        self.events = []
        self.sequence = 0

    def later(self, seconds, callback):
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError('INVALID_DELAY')
        self.sequence += 1
        self.events.append((self.seconds + seconds, self.sequence, callback))

    def advance(self, seconds):
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError('INVALID_DELAY')
        target = self.seconds + seconds
        while True:
            ready = sorted(event for event in self.events if event[0] <= target)
            if not ready:
                break
            event = ready[0]
            self.events.remove(event)
            self.seconds = event[0]
            event[2]()
        self.seconds = target


class StorageFaultPort:
    """Injects responses into isolated copies; never wraps a real DB handle."""
    def __init__(self, *, maker, published, enabled, seed=None, clock=None):
        if published is not False or maker is not True or enabled is not True:
            raise PermissionError('FAULT_INJECTION_FORBIDDEN')
        self.clock = clock or FaultClock()
        self.source = copy.deepcopy(seed or {})
        self.durable = copy.deepcopy(seed or {})
        self.versions = {key: 1 for key in self.durable}
        self.plan = []
        self.calls = []
        self.credits = {'Get': 0, 'Set': 0, 'Delete': 0}
        self.native_accesses = 0
        self.closed = False

    def poison_native(self, *args, **kwargs):
        self.native_accesses += 1
        raise AssertionError('NATIVE_STORAGE_ACCESS_DURING_FAULT_INJECTION')

    def inject(self, operation, *, code=0, delay=0, commit=False, late_commit=None,
               success_keys=None, throw=False):
        if operation not in ('Get', 'Set', 'Delete'):
            raise ValueError('INVALID_OPERATION')
        if code not in (0, 1000001, 1000002, 1000003, 1000004, 1000005, 1000006):
            raise ValueError('INVALID_CODE')
        if not math.isfinite(delay) or delay < 0 or late_commit is not None and (not math.isfinite(late_commit) or late_commit < 0):
            raise ValueError('INVALID_DELAY')
        self.plan.append(dict(operation=operation, code=code, delay=delay, commit=commit,
                              late_commit=late_commit, success_keys=success_keys, throw=throw))

    @staticmethod
    def cost(raw):
        return max(1, math.ceil(len((raw or '').encode('utf-8')) / 4000))

    def take(self, operation):
        if self.closed:
            raise AssertionError('FAULT_PORT_CLOSED')
        if self.plan and self.plan[0]['operation'] == operation:
            fault = self.plan.pop(0)
        else:
            fault = dict(operation=operation, code=0, delay=0, commit=True,
                         late_commit=None, success_keys=None, throw=False)
        self.clock.advance(fault['delay'])
        return fault

    def read(self, keys):
        fault = self.take('Get')
        self.credits['Get'] += sum(self.cost(self.durable.get(key)) for key in keys)
        self.calls.append(dict(operation='Get', keys=list(keys), code=fault['code'], at=self.clock.seconds))
        if fault['throw']:
            raise RuntimeError('SYNTHETIC_READ_EXCEPTION')
        if fault['code']:
            return fault['code'], None
        return 0, {key: self.durable.get(key) for key in keys}

    def write(self, values, *, atomic=False, versions=None):
        frozen = dict(values)
        if any(not isinstance(key, str) or not isinstance(value, str) for key, value in frozen.items()):
            raise TypeError('STRING_KEYS_AND_VALUES_REQUIRED')
        fault = self.take('Set')
        self.credits['Set'] += (2 if atomic else 1) * sum(self.cost(raw) for raw in frozen.values())
        self.calls.append(dict(operation='Set', values=copy.deepcopy(frozen), versions=copy.deepcopy(versions),
                               atomic=atomic, code=fault['code'], at=self.clock.seconds))
        selected = list(frozen) if fault['success_keys'] is None else list(fault['success_keys'])
        if any(key not in frozen for key in selected):
            raise AssertionError('ACK_KEY_NOT_SUBMITTED')
        if atomic and fault['success_keys'] is not None and set(selected) != set(frozen) and fault['commit']:
            raise AssertionError('ATOMIC_PARTIAL_COMMIT_FORBIDDEN')

        def persist():
            if versions:
                for key, version in versions.items():
                    current = '*0' if key not in self.durable else str(self.versions[key])
                    if version and version != '*' and version != current:
                        return False
            for key in selected:
                self.durable[key] = frozen[key]
                self.versions[key] = self.versions.get(key, 0) + 1
            return True

        if fault['late_commit'] is not None:
            self.clock.later(fault['late_commit'], persist)
        elif fault['commit'] and not persist():
            return 1000003, []
        if fault['throw']:
            raise RuntimeError('SYNTHETIC_WRITE_EXCEPTION')
        if fault['code'] and fault['success_keys'] is None:
            return fault['code'], []
        return fault['code'], selected

    def delete(self, keys):
        fault = self.take('Delete')
        self.credits['Delete'] += len(keys)
        self.calls.append(dict(operation='Delete', keys=list(keys), code=fault['code'], at=self.clock.seconds))
        if fault['commit']:
            for key in keys:
                self.durable.pop(key, None)
                self.versions.pop(key, None)
        if fault['throw']:
            raise RuntimeError('SYNTHETIC_DELETE_EXCEPTION')
        return fault['code'], list(keys) if not fault['code'] else []

    def assert_isolated(self, original):
        assert self.native_accesses == 0, 'NATIVE_STORAGE_ACCESSED'
        assert original == self.source, 'SOURCE_COPY_MUTATED'

    def close(self):
        # Test end does not pretend that pending writes were canceled by the platform.
        remaining = len(self.clock.events)
        self.closed = True
        self.plan.clear()
        return remaining

    def lua_storage(self, lua):
        """Native API-shaped memory handle, usable by existing authored harnesses."""
        array = lambda values: lua.table_from(list(values))
        def get(_, key):
            code, rows = self.read([key])
            return (code, None) if code else (0 if rows[key] is not None else 1000002, rows[key])
        def batch_get(_, keys):
            names = list(keys.values())
            code, rows = self.read(names)
            if code:
                return code, None
            records = [lua.table_from({'KeyInfo': lua.table_from({'Key': key,
                'Version': '*0' if rows[key] is None else str(self.versions[key])}), 'Value': rows[key]}) for key in names]
            return 0, lua.table_from({'IsLastPage': True, 'GetCurrentPageDatas': lambda _: array(records)})
        def write(_, values, atomic=False):
            code, keys = self.write(dict(values.items()), atomic=atomic)
            return code, array(keys)
        def tagged(_, values, atomic=False):
            originals = {info['Key']: info for info, raw in values.items()}
            plain = {info['Key']: raw for info, raw in values.items()}
            versions = {key: info['Version'] for key, info in originals.items()}
            code, keys = self.write(plain, atomic=atomic, versions=versions)
            return code, array(originals[key] for key in keys)
        return lua.table_from({
            'GetAndWait': get, 'BatchGetAndWait': batch_get,
            'BatchSetAndWait': lambda receiver, values: write(receiver, values),
            'TransactSetAndWait': lambda receiver, values: write(receiver, values, True),
            'BatchSetByInfoAndWait': lambda receiver, values: tagged(receiver, values),
            'TransactSetByInfoAndWait': lambda receiver, values: tagged(receiver, values, True),
            'SetAndWait': lambda receiver, key, raw: self.write({key: raw})[0],
            'DeleteAndWait': lambda receiver, key: self.delete([key])[0],
            'BatchDeleteAndWait': lambda receiver, keys: (lambda result: (result[0], array(result[1])))(self.delete(list(keys.values()))),
        })
