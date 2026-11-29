import math
import random

from enemy import Enemy, RedEnemy, YellowEnemy
from enemy import SPAWN_LEFT_X, SPAWN_RIGHT_X


BPM = 125
BEAT_DURATION = 60.0 / BPM
BEATS_PER_BAR = 4
BAR_DURATION = BEAT_DURATION * BEATS_PER_BAR
SPAWN_TARGET_OFFSET = 80
TRACK_END_TIME = 62.0
LAST_SPAWN_BAR = 32

SPAWN_SECTIONS = (
    (8.0, (Enemy,)),
    (16.0, (Enemy, YellowEnemy)),
    (32.0, (Enemy, YellowEnemy, RedEnemy, YellowEnemy)),
    (46.0, (Enemy, YellowEnemy)),
    (TRACK_END_TIME, (Enemy, YellowEnemy, RedEnemy, RedEnemy)),
)


def _enemy_type_for_bar(bar_index):
    arrival_time = bar_index * BAR_DURATION
    section_start = 0.0
    for section_end, enemy_types in SPAWN_SECTIONS:
        if arrival_time < section_end:
            section_bar = math.ceil(section_start / BAR_DURATION)
            return enemy_types[(bar_index - section_bar) % len(enemy_types)]
        section_start = section_end
    return None


def _build_spawn_schedule():
    schedule = []
    for bar_index in range(1, LAST_SPAWN_BAR + 1):
        arrival_time = bar_index * BAR_DURATION
        if arrival_time >= TRACK_END_TIME:
            break
        enemy_type = _enemy_type_for_bar(bar_index)
        if enemy_type is not None:
            schedule.append((arrival_time, enemy_type))
    return tuple(schedule)


DEFAULT_SPAWN_SCHEDULE = _build_spawn_schedule()

STAGE2_BPM = 150
STAGE2_BEAT_DURATION = 60.0 / STAGE2_BPM
STAGE2_BAR_DURATION = STAGE2_BEAT_DURATION * BEATS_PER_BAR
# Onset phase fitted from the track's 150 BPM beat grid.
STAGE2_BEAT_OFFSET = 0.336
STAGE2_SPAWN_INTERVAL = STAGE2_BEAT_DURATION * 2
STAGE2_MUSIC_DURATION = 92.421224
STAGE2_FIRST_ARRIVAL_TIME = (
    STAGE2_BEAT_OFFSET + STAGE2_BEAT_DURATION * 6
)
STAGE2_SPAWN_CUTOFF = (
    STAGE2_MUSIC_DURATION - STAGE2_BEAT_DURATION * BEATS_PER_BAR
)

STAGE2_INTRO_PATTERN = (
    Enemy, YellowEnemy, Enemy, Enemy, Enemy,
    YellowEnemy, RedEnemy, Enemy, YellowEnemy, Enemy,
)
STAGE2_BUILDUP_PATTERN = (
    Enemy, YellowEnemy, Enemy, RedEnemy, YellowEnemy,
    Enemy, YellowEnemy, Enemy, RedEnemy, Enemy,
)
STAGE2_DRIVE_PATTERN = (
    Enemy, YellowEnemy, RedEnemy, Enemy, YellowEnemy,
    Enemy, RedEnemy, YellowEnemy, Enemy, YellowEnemy,
)
STAGE2_BREATHER_PATTERN = (
    Enemy, Enemy, YellowEnemy, Enemy, Enemy,
    YellowEnemy, Enemy, Enemy, RedEnemy, Enemy,
)
STAGE2_OUTRO_PATTERN = (
    Enemy, YellowEnemy, Enemy, Enemy, RedEnemy,
    Enemy, YellowEnemy, Enemy, Enemy, YellowEnemy,
)

STAGE2_SPAWN_SECTIONS = (
    (10, STAGE2_INTRO_PATTERN),
    (20, STAGE2_BUILDUP_PATTERN),
    (25, STAGE2_DRIVE_PATTERN),
    (30, STAGE2_BREATHER_PATTERN),
    (45, STAGE2_DRIVE_PATTERN),
    (50, STAGE2_BUILDUP_PATTERN),
)


def _stage2_enemy_type_for_time(arrival_time):
    section_start_bar = 0
    for section_end_bar, enemy_types in STAGE2_SPAWN_SECTIONS:
        section_end = (
            STAGE2_BEAT_OFFSET +
            section_end_bar * STAGE2_BAR_DURATION
        )
        if arrival_time < section_end - 1e-9:
            section_start = (
                STAGE2_BEAT_OFFSET +
                section_start_bar * STAGE2_BAR_DURATION
            )
            section_event = round(
                (arrival_time - section_start) / STAGE2_SPAWN_INTERVAL
            )
            return enemy_types[section_event % len(enemy_types)]
        section_start_bar = section_end_bar

    section_start = (
        STAGE2_BEAT_OFFSET +
        section_start_bar * STAGE2_BAR_DURATION
    )
    section_event = round(
        (arrival_time - section_start) / STAGE2_SPAWN_INTERVAL
    )
    return STAGE2_OUTRO_PATTERN[
        section_event % len(STAGE2_OUTRO_PATTERN)
    ]


def _build_stage2_spawn_schedule():
    schedule = []
    event_index = 0
    arrival_time = STAGE2_FIRST_ARRIVAL_TIME
    while arrival_time < STAGE2_SPAWN_CUTOFF:
        schedule.append((
            arrival_time,
            _stage2_enemy_type_for_time(arrival_time),
        ))
        event_index += 1
        arrival_time = (
            STAGE2_FIRST_ARRIVAL_TIME +
            event_index * STAGE2_SPAWN_INTERVAL
        )
    return tuple(schedule)


STAGE2_SPAWN_SCHEDULE = _build_stage2_spawn_schedule()


class SpawnManager:
    def __init__(self, schedule=None):
        events = DEFAULT_SPAWN_SCHEDULE if schedule is None else schedule
        self.schedule = tuple(sorted(events, key=lambda event: event[0]))
        self.reset()

    def reset(self):
        self.elapsed = 0.0
        self.event_directions = [None] * len(self.schedule)
        self.spawned_events = [False] * len(self.schedule)

    def update(self, dt, player):
        self.elapsed += dt
        spawned = []

        for event_index, (arrival_time, enemy_type) in enumerate(
                self.schedule):
            if self.spawned_events[event_index]:
                continue
            direction = self.event_directions[event_index]
            if direction is None:
                possible_spawn_times = []
                for candidate_direction in (-1, 1):
                    spawn_x = (
                        SPAWN_RIGHT_X
                        if candidate_direction == -1
                        else SPAWN_LEFT_X
                    )
                    target_x = (
                        player.x -
                        candidate_direction * SPAWN_TARGET_OFFSET
                    )
                    travel_time = abs(target_x - spawn_x) / enemy_type.SPEED
                    possible_spawn_times.append(arrival_time - travel_time)
                if self.elapsed < min(possible_spawn_times):
                    continue
                direction = random.choice((-1, 1))
                self.event_directions[event_index] = direction

            spawn_x = SPAWN_RIGHT_X if direction == -1 else SPAWN_LEFT_X
            target_x = player.x - direction * SPAWN_TARGET_OFFSET
            travel_time = abs(target_x - spawn_x) / enemy_type.SPEED
            spawn_time = arrival_time - travel_time

            if spawn_time < 0.0:
                self.spawned_events[event_index] = True
                self.event_directions[event_index] = None
                continue
            if self.elapsed < spawn_time:
                continue

            spawned.append(enemy_type(target_x, player.y, direction))
            self.spawned_events[event_index] = True
            self.event_directions[event_index] = None

        return spawned
