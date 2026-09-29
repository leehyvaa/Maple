"""Synthetic demo dataset. It is never described as live player data.

The demo exists so a first-time operator can see what every analysis screen
looks like when it is populated. All players, runs, and amounts below are
generated from a fixed seed; nothing is read from the game or a live archive.
"""
import random

from analytics_contracts import DAY_MS, parse_kst_day_start
from analytics_store import import_documents

SECRET = 'synthetic-test-only-secret-key-32'
WORLD = 'synthetic-world'
ENVIRONMENT = 'MAKER'
SEED = 20260901
MINUTE_MS = 60_000
HOUR_MS = 60 * MINUTE_MS
START_MS = parse_kst_day_start('2026-09-01')
SIGNUP_DAYS = 21
AS_OF_MS = START_MS + 28 * DAY_MS
BATCH_EVENTS = 60

# Lower dungeons are where new players spend their first week; later days
# unlock intermediate ones. Outcome weights: success, defeat, escape, cancel.
DUNGEONS = {
    'DUN_LOW_FOREST': (0.78, 0.12, 0.07, 0.03),
    'DUN_LOW_RUINS': (0.70, 0.18, 0.08, 0.04),
    'DUN_LOW_SNOW': (0.62, 0.24, 0.10, 0.04),
    'DUN_MID_FOREST': (0.52, 0.31, 0.13, 0.04),
    'DUN_MID_LAVA': (0.41, 0.40, 0.15, 0.04),
}
OUTCOMES = ('SUCCESS', 'DEFEAT', 'ESCAPE', 'CANCEL')


class Player:
    def __init__(self, generator, index, signup_day):
        self.rng = generator
        self.ref = f'synthetic-player-{index:03d}'
        self.version = 'v1.4' if signup_day < 11 else 'v1.5'
        self.signup_day = signup_day
        self.events = []
        self.sequence = 0
        self.level = 1
        self.xp = 0
        self.energy = 100
        self.gold = 500
        self.ore = 0
        self.runs = 0

    def emit(self, name, when, payload, authority='SERVER_COMMITTED', run_id=None):
        self.sequence += 1
        event = {
            'event_name': name, 'event_version': 1,
            'event_id': f'{self.ref}-{self.sequence:05d}',
            'source_authority': authority, 'occurred_at_utc_ms': when,
            'subject_ref': self.ref, 'balance_version': self.version, 'payload': payload,
        }
        if run_id:
            event['run_id'] = run_id
        self.events.append(event)

    def ledger(self, when, resource, direction, amount, cause):
        opening = self.gold if resource == 'Resources.gold' else self.ore
        closing = opening + amount if direction == 'IN' else opening - amount
        if resource == 'Resources.gold':
            self.gold = closing
        else:
            self.ore = closing
        self.emit('economy_detail_committed', when, {
            'transaction_id': f'{self.ref}-tx-{self.sequence + 1:05d}', 'coverage': 'GROSS',
            'resource_id': resource, 'direction': direction, 'amount': amount,
            'opening': opening, 'closing': closing, 'cause': cause,
        })

    def command(self, when, outcome):
        attempt = f'{self.ref}-cmd-{self.sequence + 1:05d}'
        self.emit('command_observed', when, {'phase': 'ATTEMPT', 'attempt_id': attempt, 'outcome': 'SENT'},
                  authority='SERVER_OBSERVED')
        if self.rng.random() < 0.02:
            self.emit('command_observed', when + 5000, {'phase': 'TIMEOUT', 'attempt_id': attempt, 'outcome': 'TIMEOUT'},
                      authority='SERVER_OBSERVED')
            return False
        self.emit('command_observed', when + 400, {'phase': 'SERVER_RESULT', 'attempt_id': attempt, 'outcome': outcome},
                  authority='SERVER_COMMITTED' if outcome == 'OK' else 'SERVER_OBSERVED')
        if self.rng.random() < 0.15:
            self.emit('command_observed', when + 700, {'phase': 'CLIENT_RESPONSE', 'attempt_id': attempt, 'outcome': outcome},
                      authority='CLIENT_REPORTED')
        return outcome == 'OK'

    def pick_dungeon(self, day_offset):
        pool = ['DUN_LOW_FOREST', 'DUN_LOW_RUINS', 'DUN_LOW_SNOW']
        if self.level >= 6 or day_offset >= 5:
            pool += ['DUN_MID_FOREST', 'DUN_MID_LAVA']
        return pool[0] if self.runs == 0 else self.rng.choice(pool)

    def expedition(self, when, day_offset):
        """One entry attempt. Returns the time the run ends and whether it settled."""
        rejected = self.rng.random() < 0.04
        dungeon = self.pick_dungeon(day_offset)
        run_id = f'{self.ref}-run-{self.runs + 1:03d}'
        self.command(when, 'REJECTED' if rejected else 'OK')
        if rejected:
            self.emit('expedition_entry_result', when + 500, {
                'dungeon_id': dungeon, 'mode': 'MANUAL', 'run_id': run_id, 'outcome': 'REJECTED'},
                authority='SERVER_OBSERVED')
            return when + MINUTE_MS, False
        self.runs += 1
        self.emit('expedition_entry_result', when + 500, {
            'dungeon_id': dungeon, 'mode': 'MANUAL', 'run_id': run_id, 'outcome': 'STARTED'}, run_id=run_id)
        self.energy = max(0, self.energy - 10)
        ended = when + self.rng.randint(12, 38) * MINUTE_MS
        if ended >= AS_OF_MS or self.rng.random() < 0.03:
            return ended, False  # Still open at the analysis cut-off, or never observed.
        outcome = self.rng.choices(OUTCOMES, DUNGEONS[dungeon])[0]
        self.emit('expedition_terminal', ended, {'run_id': run_id, 'outcome': outcome}, run_id=run_id)
        if self.rng.random() < 0.05:
            self.emit('replay_observation', ended + MINUTE_MS, {'run_id': run_id, 'speed': 2}, authority='SERVER_OBSERVED')
        if outcome == 'CANCEL' or (outcome != 'SUCCESS' and self.rng.random() < 0.25):
            return ended, False
        settled = ended + self.rng.randint(1, 6) * MINUTE_MS
        self.emit('settlement_committed', settled, {
            'run_id': run_id, 'settlement_id': run_id + '-settle', 'outcome': outcome}, run_id=run_id)
        self.settle_rewards(settled, outcome, dungeon)
        return settled, True

    def settle_rewards(self, when, outcome, dungeon):
        tier = 2 if dungeon.startswith('DUN_MID') else 1
        source = self.rng.randint(90, 180) * tier * (1 if outcome == 'SUCCESS' else 0.4)
        source = int(source)
        applied = source if self.rng.random() > 0.12 else int(source * 0.6)
        before = self.level
        self.xp += applied
        while self.xp >= 400 + self.level * 80:
            self.xp -= 400 + self.level * 80
            self.level += 1
        self.emit('character_xp_committed', when, {
            'character_id': self.ref + '-hero', 'source_xp': source, 'applied_xp': applied,
            'level_before': before, 'level_after': self.level})
        if self.level > before:
            self.emit('expedition_progress_committed', when, {
                'level_before': before, 'level_after': self.level, 'levelup_count': self.level - before})
            gain = min(20, 100 - self.energy)
            self.emit('energy_change_observed', when, {
                'reason': 'LEVEL_UP', 'before': self.energy, 'after': self.energy + gain,
                'requested': 20, 'applied': gain})
            self.energy += gain
        if outcome == 'SUCCESS':
            self.ledger(when, 'Resources.gold', 'IN', self.rng.randint(180, 420) * tier, 'SETTLEMENT')
            if self.rng.random() < 0.45:
                self.ledger(when, 'Resources.wallet.low_ore', 'IN', self.rng.randint(2, 6), 'SETTLEMENT')

    def play_session(self, start, day_offset, runs):
        when = start
        for _ in range(runs):
            when, _settled = self.expedition(when, day_offset)
            when += self.rng.randint(2, 15) * MINUTE_MS
            if when >= AS_OF_MS:
                return
        if self.gold > 900 and self.rng.random() < 0.35:
            self.command(when, 'OK')
            self.ledger(when + 500, 'Resources.gold', 'OUT', self.rng.randint(3, 9) * 100, 'SHOP')
        if self.ore >= 8 and self.rng.random() < 0.3:
            self.ledger(when + 900, 'Resources.wallet.low_ore', 'OUT', 8, 'UPGRADE')


def simulate(generator, index, signup_day):
    player = Player(generator, index, signup_day)
    joined = START_MS + signup_day * DAY_MS + generator.randint(9 * 60, 23 * 60 + 30) * MINUTE_MS
    player.emit('account_created', joined, {'created_at_utc_ms': joined})
    if generator.random() >= 0.93:
        return player
    ready = joined + generator.randint(20, 120) * 1000
    player.emit('controls_ready', ready, {'screen_id': 'HOME', 'client_elapsed_ms': ready - joined},
                authority='CLIENT_REPORTED')
    if generator.random() >= 0.84:
        return player
    ended, settled = player.expedition(ready + generator.randint(2, 7) * MINUTE_MS, 0)
    if settled and generator.random() < 0.72:
        player.play_session(ended + generator.randint(3, 20) * MINUTE_MS, 0, generator.randint(1, 2))
    # Returning days: fewer players come back as the days pass, and players
    # who joined on the later balance version return slightly more often.
    engagement = generator.uniform(0.35, 1.45)
    base = 0.40 if player.version == 'v1.4' else 0.47
    last_day = (AS_OF_MS - START_MS) // DAY_MS - signup_day
    for offset in range(1, last_day + 1):
        if generator.random() < min(0.95, base * engagement * offset ** -0.42):
            day_start = START_MS + (signup_day + offset) * DAY_MS
            gain = min(30, 100 - player.energy)
            begin = day_start + generator.randint(8 * 60, 23 * 60) * MINUTE_MS
            if begin >= AS_OF_MS:
                break
            player.emit('energy_change_observed', begin, {
                'reason': 'NATURAL', 'before': player.energy, 'after': player.energy + gain,
                'requested': 30, 'applied': gain})
            player.energy += gain
            player.play_session(begin + MINUTE_MS, offset, generator.randint(1, 3))
    return player


def account_export(generator, player, index):
    characters = [{'id': f'{player.ref}-character-{slot}', 'level': max(1, player.level - generator.randint(0, 4))}
                  for slot in range(generator.randint(1, 5))]
    items = [{'itemInstanceId': f'{player.ref}-item-{slot}', 'powerScore': generator.randint(40, 180) * max(1, player.level)}
             for slot in range(generator.randint(2, 8))]
    return {
        'kind': 'DE_ACCOUNT_EXPORT', 'schemaVersion': 1, 'exportId': f'synthetic-export-{index:03d}',
        'worldId': WORLD, 'environment': ENVIRONMENT, 'profileCode': player.ref,
        'observedAtUtcMs': AS_OF_MS - generator.randint(1, 48) * HOUR_MS, 'complete': generator.random() > 0.1,
        'domains': {'Characters': {'status': 'READABLE', 'data': {'characters': characters}},
                    'Inventory': {'status': 'READABLE', 'data': {'items': items}}},
    }


def health_samples(generator):
    samples = []
    cumulative = 0
    generation = 1
    for index in range(4 * 28):
        if index == 60:
            generation, cumulative = 2, 0  # A server restart resets the counter.
        cumulative += generator.randint(200, 900)
        samples.append({
            'kind': 'DE_LIVEOPS_HEALTH', 'schemaVersion': 1, 'sampleId': f'synthetic-health-{index:03d}',
            'worldId': WORLD, 'environment': ENVIRONMENT,
            'observedAtUtcMs': START_MS + index * 6 * HOUR_MS, 'omittedStorageBuckets': 0,
            'groups': [],
            'storage': {'generation': generation, 'instanceToken': 7, 'instanceTokenKnown': True,
                        'droppedPageObservations': 0,
                        'buckets': [{'attempts': cumulative // 3, 'methodName': 'GetAsync', 'group': 'Get'},
                                    {'attempts': cumulative - cumulative // 3, 'methodName': 'SetAsync', 'group': 'Set'}]},
        })
    return samples


def build_demo(path):
    generator = random.Random(SEED)
    players = []
    for day in range(SIGNUP_DAYS):
        for _ in range(4 + day % 4 + generator.randint(0, 3)):
            players.append(simulate(generator, len(players) + 1, day))
    documents = []
    for player in players:
        for start in range(0, len(player.events), BATCH_EVENTS):
            documents.append({
                'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1,
                'batchId': f'{player.ref}-batch-{start // BATCH_EVENTS:03d}',
                'worldId': WORLD, 'environment': ENVIRONMENT, 'producerBootId': 'synthetic-boot',
                'events': player.events[start:start + BATCH_EVENTS],
            })
    for index, player in enumerate(players[::5]):
        documents.append(account_export(generator, player, index))
    documents.extend(health_samples(generator))
    return import_documents(path, documents, 'ANALYTICS', SECRET, WORLD, ENVIRONMENT, as_of=AS_OF_MS)
