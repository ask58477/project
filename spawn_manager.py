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


class SpawnManager:
    def __init__(self, schedule=None):
        events = DEFAULT_SPAWN_SCHEDULE if schedule is None else schedule
        self.schedule = tuple(sorted(events, key=lambda event: event[0]))
        self.reset()

    def reset(self):
        self.elapsed = 0.0
        self.next_event = 0
        self.pending_direction = None

    def update(self, dt, player):
        self.elapsed += dt
        spawned = []

        while self.next_event < len(self.schedule):
            arrival_time, enemy_type = self.schedule[self.next_event]
            if self.pending_direction is None:
                possible_spawn_times = []
                for direction in (-1, 1):
                    spawn_x = (
                        SPAWN_RIGHT_X if direction == -1 else SPAWN_LEFT_X
                    )
                    target_x = player.x - direction * SPAWN_TARGET_OFFSET
                    travel_time = abs(target_x - spawn_x) / enemy_type.SPEED
                    possible_spawn_times.append(arrival_time - travel_time)
                if self.elapsed < min(possible_spawn_times):
                    break
                self.pending_direction = random.choice((-1, 1))

            direction = self.pending_direction
            spawn_x = SPAWN_RIGHT_X if direction == -1 else SPAWN_LEFT_X
            target_x = player.x - direction * SPAWN_TARGET_OFFSET
            travel_time = abs(target_x - spawn_x) / enemy_type.SPEED
            spawn_time = arrival_time - travel_time

            if spawn_time < 0.0:
                self.next_event += 1
                self.pending_direction = None
                continue
            if self.elapsed < spawn_time:
                break

            spawned.append(enemy_type(target_x, player.y, direction))
            self.next_event += 1
            self.pending_direction = None

        return spawned
