import math
import random
import pico2d
import pico2d.pico2d as pico2d_backend
from pico2d import clear_canvas, update_canvas, get_events, load_image
from pico2d import draw_rectangle, load_wav, load_music
from pico2d import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_SPACE
from pico2d import SDL_SetRenderDrawBlendMode, SDL_BLENDMODE_BLEND
from pico2d import SDL_BLENDMODE_NONE
import game_framework
from player import Player, ATTACK_NEAR_DISTANCE, PERFECT_MAX_DISTANCE
from player import ATTACK_FAR_DISTANCE
from spawn_manager import SpawnManager, STAGE2_MUSIC_DURATION
from spawn_manager import STAGE2_SPAWN_SCHEDULE
from fade import draw_black_overlay

game_speed = 1.0
FEVER_COMBO_THRESHOLD = 50
FEVER_SPEED_MULTIPLIER = 1.2
HITBOX_GUIDE_DURATION = 5.0
STAGE2_CAMERA_CUES = (
    (18.0, 2.0, 0.0, 95),
    (35.0, 2.6, 0.08, 0),
    (57.0, 2.0, 0.0, 85),
    (74.0, 2.6, 0.08, 0),
)
FADE_IN_DURATION = 0.8
FAIL_TRANSITION_DURATION = 2.5
STAGE_BACKGROUNDS = {
    1: 'resources/stage1.png',
    2: 'resources/backgrounds.png',
}
STAGE_MUSIC_PATHS = {
    1: 'resources/1track.mp3',
    2: 'resources/stage2bgm.mp3',
}
STAGE_FEVER_MUSIC_PATHS = {
    2: 'resources/stage2bgm_fever.mp3',
}
STAGE_MUSIC_DURATIONS = {
    1: 64.130542,
    2: STAGE2_MUSIC_DURATION,
}
STAGE_SPAWN_SCHEDULES = {
    2: STAGE2_SPAWN_SCHEDULE,
}
CLEAR_FRAME_DURATION = 0.1
CLEAR_DRAW_W = 900
CLEAR_DRAW_H = 500
CLEAR_EXIT_FADE_DURATION = 0.8
# Visible logo crops ordered top-to-bottom, then left-to-right.
CLEAR_FRAME_RECTS = (
    (271, 39, 580, 296),
    (1326, 11, 708, 322),
    (213, 335, 757, 327),
    (1548, 340, 650, 313),
    (57, 714, 514, 251),
    (635, 710, 512, 254),
    (1219, 749, 562, 188),
    (1826, 685, 538, 261),
    (41, 1020, 538, 251),
    (1272, 1125, 481, 105),
)
CLEAR_FRAME_COUNT = len(CLEAR_FRAME_RECTS)
HIT_STOP_DURATION = 0.06
hit_stop_remaining = 0.0
SLASH_SHAKE_STRENGTH = 3
SLASH_SHAKE_DURATION = 0.1
PARRY_SHAKE_STRENGTH = 6
PARRY_SHAKE_DURATION = 0.16
DAMAGE_SHAKE_STRENGTH = 10
DAMAGE_SHAKE_DURATION = 0.24
EFFECT_FRAME_COUNT = 6
EFFECT_FRAME_DURATION = 0.04
EFFECT_FRAME_WIDTH = 320
EFFECT_FRAME_STRIDE = 300
EFFECT_FRAME_HEIGHT = 400
EFFECT_FRAME_TOP = 300
EFFECT_DRAW_W = 192
EFFECT_DRAW_H = 240
ATTACK_EFFECT_FRAME_WIDTH = 300
ATTACK_EFFECT_FRAME_HEIGHT = 335
ATTACK_EFFECT_FRAME_STRIDE = 300
ATTACK_EFFECT_FRAME_COUNT = 8
ATTACK_EFFECT_FRAME_DURATION = 0.04
ATTACK_EFFECT_DRAW_W = 240
ATTACK_EFFECT_DRAW_H = 268
ATTACK_EFFECT_ROWS = {
    1: 0,
    2: 1,
}
ATTACK_EFFECT_OFFSET_X = 105
ATTACK_EFFECT_OFFSET_Y = 40
RATING_FRAME_WIDTH = 280
RATING_FRAME_HEIGHT = 268
RATING_FRAME_STRIDE = 300
RATING_FRAME_COUNT = 8
RATING_FRAME_DURATION = 0.05
RATING_EFFECT_DRAW_W = 280
RATING_EFFECT_DRAW_H = 156
RATING_FRAME_TOPS = {
    'PERFECT': 0,
    'GOOD': RATING_FRAME_HEIGHT,
    'MISS': 640,
}
COMBO_FRAME_WIDTH = 400
COMBO_FRAME_HEIGHT = 670
COMBO_DIGIT_DRAW_W = 80
COMBO_DIGIT_DRAW_H = 150
COMBO_DRAW_Y = 630
camera_shake_remaining = 0.0
camera_shake_duration = 0.0
camera_shake_strength = 0.0
camera_offset_x = 0.0
camera_offset_y = 0.0
SCREEN_W, SCREEN_H = 1280, 720
background = None
clear_image = None
parry_effect_image = None
parry_effects = []
attack_effect_image = None
attack_effects = []
rating_effect_image = None
rating_effects = []
combo_image = None
combo_count = 0
fever_mode = False
fade_in_elapsed = 0.0
fail_transition_elapsed = 0.0
stage_failed = False
stage_elapsed = 0.0
hitbox_guide_remaining = 0.0
current_stage = 1
current_music_duration = STAGE_MUSIC_DURATIONS[current_stage]
stage_cleared = False
clear_frame_elapsed = 0.0
clear_frame_index = 0
clear_exit_transitioning = False
clear_exit_elapsed = 0.0
parry_sound = None
slash_sound = None
slash_hit_sound = None
player_hit_sound = None
stage_fail_sound = None
stage_clear_sound = None
stage_music = None
player = None
enemies = []
spawn_manager = None

class ParryEffect:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed += dt

    @property
    def is_finished(self):
        return self.elapsed >= EFFECT_FRAME_COUNT * EFFECT_FRAME_DURATION

    def draw(
            self, cam_x, cam_y, zoom=1.0,
            focus_x=640, focus_y=170):
        frame = min(
            int(self.elapsed / EFFECT_FRAME_DURATION),
            EFFECT_FRAME_COUNT - 1
        )
        draw_x, draw_y = transform_camera_point(
            self.x, self.y, zoom, focus_x, focus_y, cam_x, cam_y
        )
        parry_effect_image.clip_composite_draw(
            frame * EFFECT_FRAME_STRIDE,
            parry_effect_image.h - EFFECT_FRAME_TOP - EFFECT_FRAME_HEIGHT,
            EFFECT_FRAME_WIDTH,
            EFFECT_FRAME_HEIGHT,
            0,
            '',
            draw_x,
            draw_y,
            EFFECT_DRAW_W * zoom,
            EFFECT_DRAW_H * zoom
        )

class AttackEffect:
    def __init__(self, x, y, direction, frame_row):
        self.x = x
        self.y = y
        self.direction = direction
        self.frame_row = frame_row
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed += dt

    @property
    def is_finished(self):
        return (
            self.elapsed >=
            ATTACK_EFFECT_FRAME_COUNT * ATTACK_EFFECT_FRAME_DURATION
        )

    def draw(
            self, cam_x, cam_y, zoom=1.0,
            focus_x=640, focus_y=170):
        frame = min(
            int(self.elapsed / ATTACK_EFFECT_FRAME_DURATION),
            ATTACK_EFFECT_FRAME_COUNT - 1
        )
        draw_x, draw_y = transform_camera_point(
            self.x, self.y, zoom, focus_x, focus_y, cam_x, cam_y
        )
        attack_effect_image.clip_composite_draw(
            frame * ATTACK_EFFECT_FRAME_STRIDE,
            attack_effect_image.h -
            (self.frame_row + 1) * ATTACK_EFFECT_FRAME_HEIGHT,
            ATTACK_EFFECT_FRAME_WIDTH,
            ATTACK_EFFECT_FRAME_HEIGHT,
            0,
            'h' if self.direction == -1 else '',
            draw_x,
            draw_y,
            ATTACK_EFFECT_DRAW_W * zoom,
            ATTACK_EFFECT_DRAW_H * zoom
        )

class RatingEffect:
    def __init__(self, x, y, frame_top):
        self.x = x
        self.y = y
        self.frame_top = frame_top
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed += dt

    @property
    def is_finished(self):
        return self.elapsed >= RATING_FRAME_COUNT * RATING_FRAME_DURATION

    def draw(
            self, cam_x, cam_y, zoom=1.0,
            focus_x=640, focus_y=170):
        frame = min(
            int(self.elapsed / RATING_FRAME_DURATION),
            RATING_FRAME_COUNT - 1
        )
        draw_x, draw_y = transform_camera_point(
            self.x, self.y, zoom, focus_x, focus_y, cam_x, cam_y
        )
        rating_effect_image.clip_composite_draw(
            frame * RATING_FRAME_STRIDE,
            rating_effect_image.h - self.frame_top - RATING_FRAME_HEIGHT,
            RATING_FRAME_WIDTH,
            RATING_FRAME_HEIGHT,
            0,
            '',
            draw_x,
            draw_y,
            RATING_EFFECT_DRAW_W * zoom,
            RATING_EFFECT_DRAW_H * zoom
        )

def enter():
    global game_speed, hit_stop_remaining, background
    global fade_in_elapsed, fail_transition_elapsed, stage_failed
    global stage_elapsed, hitbox_guide_remaining
    global current_music_duration
    global stage_cleared, clear_frame_elapsed
    global clear_frame_index, clear_image
    global clear_exit_transitioning, clear_exit_elapsed
    global camera_shake_remaining, camera_shake_duration
    global camera_shake_strength, camera_offset_x, camera_offset_y
    global parry_effect_image, parry_effects, attack_effect_image
    global attack_effects, rating_effect_image, combo_image, combo_count
    global fever_mode
    global parry_sound, slash_sound, slash_hit_sound, stage_music
    global player_hit_sound, stage_fail_sound, stage_clear_sound
    global rating_effects, player, enemies
    global spawn_manager
    game_speed = 1.0
    fade_in_elapsed = 0.0
    fail_transition_elapsed = 0.0
    stage_failed = False
    stage_elapsed = 0.0
    hitbox_guide_remaining = HITBOX_GUIDE_DURATION
    stage_cleared = False
    clear_frame_elapsed = 0.0
    clear_frame_index = 0
    clear_exit_transitioning = False
    clear_exit_elapsed = 0.0
    hit_stop_remaining = 0.0
    camera_shake_remaining = 0.0
    camera_shake_duration = 0.0
    camera_shake_strength = 0.0
    camera_offset_x = 0.0
    camera_offset_y = 0.0
    background = load_image(STAGE_BACKGROUNDS[current_stage])
    clear_image = load_image('resources/clear.png')
    parry_effect_image = load_image('resources/effect.png')
    attack_effect_image = load_image('resources/effect3.png')
    rating_effect_image = load_image('resources/effect2.png')
    combo_image = load_image('resources/effect4.png')
    parry_sound = load_wav('resources/parry.wav')
    slash_sound = load_wav('resources/slash.wav')
    slash_hit_sound = load_wav('resources/slash_hit.wav')
    player_hit_sound = load_wav('resources/player_hit.wav')
    stage_fail_sound = load_wav('resources/stage_fail.wav')
    stage_clear_sound = load_wav('resources/stage_clear.wav')
    stage_music = load_music(STAGE_MUSIC_PATHS[current_stage])
    stage_music.repeat_play()
    current_music_duration = STAGE_MUSIC_DURATIONS[current_stage]
    parry_effects = []
    attack_effects = []
    rating_effects = []
    combo_count = 0
    player = Player()
    enemies = []
    spawn_manager = SpawnManager(
        STAGE_SPAWN_SCHEDULES.get(current_stage)
    )

def exit():
    global player, enemies, parry_effects, attack_effects, rating_effects
    global parry_sound, slash_sound, slash_hit_sound, stage_music
    global player_hit_sound, stage_fail_sound, stage_clear_sound
    global clear_image
    del player
    enemies.clear()
    parry_effects.clear()
    attack_effects.clear()
    rating_effects.clear()
    parry_sound = None
    slash_sound = None
    slash_hit_sound = None
    player_hit_sound = None
    stage_fail_sound = None
    stage_clear_sound = None
    clear_image = None
    if stage_music is not None:
        stage_music.stop()
        stage_music = None

def pause():
    pass

def resume():
    pass

def return_to_stage_select():
    import stage_select_state
    game_framework.change_state(stage_select_state)

def set_stage(stage_number):
    global current_stage
    if stage_number not in STAGE_BACKGROUNDS:
        raise ValueError('Unsupported playable stage: {}'.format(stage_number))
    current_stage = stage_number

def start_stage_clear():
    global stage_cleared, clear_frame_elapsed, clear_frame_index
    global stage_music
    stage_cleared = True
    clear_frame_elapsed = 0.0
    clear_frame_index = 0
    stage_clear_sound.play()
    if stage_music is not None:
        stage_music.stop()
        stage_music = None

def trigger_camera_shake(strength, duration):
    global camera_shake_remaining, camera_shake_duration
    global camera_shake_strength
    camera_shake_strength = max(camera_shake_strength, strength)
    camera_shake_duration = max(camera_shake_duration, duration)
    camera_shake_remaining = max(camera_shake_remaining, duration)

def register_combo_hit(rating):
    global combo_count
    if rating == 'PERFECT':
        combo_count += 2
    elif rating == 'GOOD':
        combo_count += 1
    set_fever_mode(combo_count >= FEVER_COMBO_THRESHOLD)

def set_fever_mode(enabled):
    global fever_mode, stage_music
    enabled = enabled and current_stage in STAGE_FEVER_MUSIC_PATHS
    if fever_mode == enabled:
        return

    fever_mode = enabled
    if stage_music is None:
        return

    music_path = (
        STAGE_FEVER_MUSIC_PATHS[current_stage]
        if fever_mode
        else STAGE_MUSIC_PATHS[current_stage]
    )
    stage_music.stop()
    stage_music = load_music(music_path)
    stage_music.play(-1)
    music_position = stage_elapsed / (
        FEVER_SPEED_MULTIPLIER if fever_mode else 1.0
    )
    if pico2d.Mix_SetMusicPosition(music_position) != 0:
        raise RuntimeError(
            'Could not seek stage music while changing Fever Mode'
        )

def get_nearest_slash_target(hitbox):
    candidates = []
    for enemy in enemies:
        if enemy.state == 'KNOCKED_DOWN':
            continue
        rating = player.get_hit_rating(enemy.x)
        if rating is None or not enemy.overlaps_hitbox(hitbox):
            continue
        candidates.append((abs(enemy.x - player.x), enemy, rating))
    if not candidates:
        return None, None
    _, enemy, rating = min(candidates, key=lambda candidate: candidate[0])
    return enemy, rating

def draw_combo():
    digits = str(combo_count)
    digit_width = min(
        COMBO_DIGIT_DRAW_W,
        (SCREEN_W - 40) / len(digits)
    )
    digit_height = COMBO_DIGIT_DRAW_H * digit_width / COMBO_DIGIT_DRAW_W
    first_center_x = SCREEN_W / 2 - digit_width * len(digits) / 2
    for index, character in enumerate(digits):
        digit = int(character)
        frame_col = digit % 6
        frame_row = digit // 6
        combo_image.clip_composite_draw(
            frame_col * COMBO_FRAME_WIDTH,
            combo_image.h - (frame_row + 1) * COMBO_FRAME_HEIGHT,
            COMBO_FRAME_WIDTH,
            COMBO_FRAME_HEIGHT,
            0,
            '',
            first_center_x + (index + 0.5) * digit_width,
            COMBO_DRAW_Y,
            digit_width,
            digit_height
        )

def update_camera_shake(dt):
    global camera_shake_remaining, camera_shake_duration
    global camera_shake_strength, camera_offset_x, camera_offset_y
    if camera_shake_remaining <= 0.0:
        camera_offset_x = 0.0
        camera_offset_y = 0.0
        return

    camera_shake_remaining = max(0.0, camera_shake_remaining - dt)
    if camera_shake_remaining == 0.0:
        camera_shake_duration = 0.0
        camera_shake_strength = 0.0
        camera_offset_x = 0.0
        camera_offset_y = 0.0
        return

    intensity = (
        camera_shake_strength *
        camera_shake_remaining / camera_shake_duration
    )
    camera_offset_x = random.uniform(-intensity, intensity)
    camera_offset_y = random.uniform(-intensity, intensity)

def get_stage2_camera_effect():
    if current_stage != 2 or stage_failed or stage_cleared:
        return 1.0, 0

    for start_time, duration, zoom_amount, dim_alpha in STAGE2_CAMERA_CUES:
        progress = (stage_elapsed - start_time) / duration
        if 0.0 <= progress <= 1.0:
            intensity = (1.0 - math.cos(math.pi * 2.0 * progress)) / 2.0
            return 1.0 + zoom_amount * intensity, int(
                dim_alpha * intensity
            )
    return 1.0, 0

def transform_camera_point(
        x, y, zoom, focus_x, focus_y, cam_x=0.0, cam_y=0.0):
    return (
        focus_x + (x - focus_x) * zoom + cam_x,
        focus_y + (y - focus_y) * zoom + cam_y
    )

def draw_hitbox_guide(zoom=1.0):
    if hitbox_guide_remaining <= 0.0:
        return

    if SDL_SetRenderDrawBlendMode(
            pico2d_backend.renderer, SDL_BLENDMODE_BLEND) != 0:
        raise RuntimeError('Could not enable blending for hitbox guide')
    try:
        bottom = player.y - 73
        top = player.y + 65
        for direction in (-1, 1):
            perfect_near = (
                player.x + direction * ATTACK_NEAR_DISTANCE
            )
            perfect_far = (
                player.x + direction * PERFECT_MAX_DISTANCE
            )
            good_far = player.x + direction * ATTACK_FAR_DISTANCE
            perfect_left, rect_bottom = transform_camera_point(
                min(perfect_near, perfect_far),
                bottom,
                zoom,
                player.x,
                player.y,
                camera_offset_x,
                camera_offset_y
            )
            perfect_right, rect_top = transform_camera_point(
                max(perfect_near, perfect_far),
                top,
                zoom,
                player.x,
                player.y,
                camera_offset_x,
                camera_offset_y
            )
            good_left, _ = transform_camera_point(
                min(perfect_far, good_far),
                bottom,
                zoom,
                player.x,
                player.y,
                camera_offset_x,
                camera_offset_y
            )
            good_right, _ = transform_camera_point(
                max(perfect_far, good_far),
                top,
                zoom,
                player.x,
                player.y,
                camera_offset_x,
                camera_offset_y
            )
            draw_rectangle(
                perfect_left, rect_bottom, perfect_right, rect_top,
                255, 100, 100, 75, filled=True
            )
            draw_rectangle(
                good_left, rect_bottom, good_right, rect_top,
                100, 255, 140, 75, filled=True
            )
    finally:
        SDL_SetRenderDrawBlendMode(
            pico2d_backend.renderer, SDL_BLENDMODE_NONE
        )

def handle_events():
    global clear_exit_transitioning, clear_exit_elapsed
    events = get_events()
    for event in events:
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                game_framework.quit()
                return
        if stage_cleared:
            if event.type == SDL_KEYDOWN and event.key == SDLK_SPACE:
                if not clear_exit_transitioning:
                    clear_exit_transitioning = True
                    clear_exit_elapsed = 0.0
            continue
        if not stage_failed:
            player.handle_event(event)

def update():
    global game_speed, hit_stop_remaining, combo_count, fade_in_elapsed
    global hitbox_guide_remaining
    global fail_transition_elapsed, stage_failed, stage_elapsed
    global clear_frame_elapsed, clear_frame_index, clear_exit_elapsed
    frame_dt = game_framework.frame_time
    hitbox_guide_remaining = max(
        0.0, hitbox_guide_remaining - frame_dt
    )
    stage_time_scale = (
        FEVER_SPEED_MULTIPLIER if fever_mode else 1.0
    )
    update_camera_shake(game_framework.frame_time)
    fade_in_elapsed = min(
        FADE_IN_DURATION,
        fade_in_elapsed + game_framework.frame_time
    )
    if stage_failed:
        fail_transition_elapsed = min(
            FAIL_TRANSITION_DURATION,
            fail_transition_elapsed + frame_dt
        )
        progress = fail_transition_elapsed / FAIL_TRANSITION_DURATION
        game_speed = 1.0 - progress
        if fail_transition_elapsed >= FAIL_TRANSITION_DURATION:
            return_to_stage_select()
            return
    elif stage_cleared:
        if clear_exit_transitioning:
            clear_exit_elapsed = min(
                CLEAR_EXIT_FADE_DURATION,
                clear_exit_elapsed + frame_dt
            )
            if clear_exit_elapsed >= CLEAR_EXIT_FADE_DURATION:
                return_to_stage_select()
                return
        else:
            clear_frame_elapsed += frame_dt
            frame_steps = int(
                (clear_frame_elapsed + 1e-9) / CLEAR_FRAME_DURATION
            )
            if frame_steps:
                clear_frame_elapsed = max(
                    0.0,
                    clear_frame_elapsed -
                    frame_steps * CLEAR_FRAME_DURATION
                )
                clear_frame_index = (
                    clear_frame_index + frame_steps
                ) % CLEAR_FRAME_COUNT
        return
    else:
        stage_elapsed += frame_dt * stage_time_scale
        enemies.extend(
            spawn_manager.update(frame_dt * stage_time_scale, player)
        )

    if hit_stop_remaining > 0.0 and not stage_failed:
        hit_stop_remaining = max(
            0.0, hit_stop_remaining - game_framework.frame_time
        )
        return

    dt = frame_dt * game_speed
    for effect in attack_effects:
        effect.update(dt)
    attack_effects[:] = [
        effect for effect in attack_effects if not effect.is_finished
    ]
    previous_player_state = player.state
    previous_player_row = player.row
    previous_player_frame = player.frame
    player.update(dt)
    if (
        previous_player_state == 'SLASH' and
        previous_player_frame == 0.0 and
        player.frame > 0.0
    ):
        attack_effects.append(
            AttackEffect(
                player.x + player.dir * ATTACK_EFFECT_OFFSET_X,
                player.y + ATTACK_EFFECT_OFFSET_Y,
                player.dir,
                ATTACK_EFFECT_ROWS[1]
            )
        )
    if (
        previous_player_state == 'SLASH' and
        previous_player_row == 1 and
        player.state == 'SLASH' and
        player.row == 2
    ):
        attack_effects.append(
            AttackEffect(
                player.x + player.dir * ATTACK_EFFECT_OFFSET_X,
                player.y + ATTACK_EFFECT_OFFSET_Y,
                player.dir,
                ATTACK_EFFECT_ROWS[2]
            )
        )
    if (
        previous_player_state == 'SLASH' and
        player.state == 'WHIFF_RECOVERY'
    ) or (
        previous_player_state == 'PARRY' and
        player.state == 'PARRY_RECOVERY'
    ):
        rating_effects.append(
            RatingEffect(
                player.x,
                player.y + 170,
                RATING_FRAME_TOPS['MISS']
            )
        )
        combo_count = 0
        set_fever_mode(False)
    if (
        previous_player_state == 'SLASH' and
        player.state == 'WHIFF_RECOVERY'
    ):
        slash_sound.play()
    for effect in parry_effects:
        effect.update(dt)
    parry_effects[:] = [
        effect for effect in parry_effects if not effect.is_finished
    ]
    for effect in rating_effects:
        effect.update(dt)
    rating_effects[:] = [
        effect for effect in rating_effects if not effect.is_finished
    ]
    slash_hitbox = player.get_slash_hitbox()
    parry_hitbox = player.get_parry_hitbox()
    player_hitbox = player.get_hitbox()
    for enemy in enemies:
        enemy.update(dt * stage_time_scale)
    if slash_hitbox is not None:
        target, rating = get_nearest_slash_target(slash_hitbox)
        if target is not None and target.hit_by_slash(slash_hitbox):
            player.register_slash_hit()
            register_combo_hit(rating)
            slash_hit_sound.play()
            if rating in RATING_FRAME_TOPS:
                rating_effects.append(
                    RatingEffect(
                        target.x,
                        target.y + 170,
                        RATING_FRAME_TOPS[rating]
                    )
                )
            trigger_camera_shake(
                SLASH_SHAKE_STRENGTH, SLASH_SHAKE_DURATION
            )
    for enemy in enemies:
        if parry_hitbox is not None:
            rating = player.get_hit_rating(enemy.x)
            if rating is not None and enemy.hit_by_parry(parry_hitbox):
                player.register_parry_hit()
                register_combo_hit(rating)
                parry_sound.play()
                if rating in RATING_FRAME_TOPS:
                    rating_effects.append(
                        RatingEffect(
                            enemy.x,
                            enemy.y + 170,
                            RATING_FRAME_TOPS[rating]
                        )
                    )
                hit_stop_remaining = max(
                    hit_stop_remaining, HIT_STOP_DURATION
                )
                trigger_camera_shake(
                    PARRY_SHAKE_STRENGTH, PARRY_SHAKE_DURATION
                )
                parry_effects.append(ParryEffect(enemy.x, enemy.y))
        if (enemy.state == 'APPROACH' and
                enemy.overlaps_hitbox(player_hitbox)):
            if player.take_damage():
                player_hit_sound.play()
                if player.health == 0:
                    stage_fail_sound.play()
                    stage_failed = True
                    fail_transition_elapsed = 0.0
                trigger_camera_shake(
                    DAMAGE_SHAKE_STRENGTH, DAMAGE_SHAKE_DURATION
                )
            enemy.knock_down()
    if not stage_failed:
        player.apply_buffered_action()
    enemies[:] = [enemy for enemy in enemies if not enemy.is_finished]
    if (
        not stage_failed and
        player.health > 0 and
        stage_elapsed >= current_music_duration
    ):
        start_stage_clear()

def draw():
    clear_canvas()
    camera_zoom, screen_dim = get_stage2_camera_effect()
    focus_x, focus_y = player.x, player.y
    scale = max(SCREEN_W / background.w, SCREEN_H / background.h)
    background_x, background_y = transform_camera_point(
        SCREEN_W / 2,
        SCREEN_H / 2,
        camera_zoom,
        focus_x,
        focus_y,
        camera_offset_x,
        camera_offset_y
    )
    background.draw(
        background_x,
        background_y,
        background.w * scale * camera_zoom,
        background.h * scale * camera_zoom
    )
    draw_hitbox_guide(camera_zoom)
    for enemy in enemies:
        enemy.draw(
            camera_offset_x,
            camera_offset_y,
            camera_zoom,
            focus_x,
            focus_y
        )
    player.draw(camera_offset_x, camera_offset_y, camera_zoom)
    for effect in attack_effects:
        effect.draw(
            camera_offset_x,
            camera_offset_y,
            camera_zoom,
            focus_x,
            focus_y
        )
    for effect in parry_effects:
        effect.draw(
            camera_offset_x,
            camera_offset_y,
            camera_zoom,
            focus_x,
            focus_y
        )
    for effect in rating_effects:
        effect.draw(
            camera_offset_x,
            camera_offset_y,
            camera_zoom,
            focus_x,
            focus_y
        )
    player.draw_health(camera_offset_x, camera_offset_y, camera_zoom)
    draw_combo()
    if screen_dim:
        draw_black_overlay(screen_dim, SCREEN_W, SCREEN_H)
    if stage_cleared:
        source_x, source_y, source_w, source_h = (
            CLEAR_FRAME_RECTS[clear_frame_index]
        )
        scale = min(
            CLEAR_DRAW_W / source_w,
            CLEAR_DRAW_H / source_h
        )
        draw_w = source_w * scale
        draw_h = source_h * scale
        clear_image.clip_composite_draw(
            source_x,
            clear_image.h - source_y - source_h,
            source_w,
            source_h,
            0,
            '',
            SCREEN_W / 2,
            SCREEN_H / 2,
            draw_w,
            draw_h
        )
    if stage_failed:
        draw_black_overlay(
            255 * fail_transition_elapsed / FAIL_TRANSITION_DURATION,
            SCREEN_W,
            SCREEN_H
        )
    elif stage_cleared and clear_exit_transitioning:
        draw_black_overlay(
            255 * clear_exit_elapsed / CLEAR_EXIT_FADE_DURATION,
            SCREEN_W,
            SCREEN_H
        )
    elif fade_in_elapsed < FADE_IN_DURATION:
        draw_black_overlay(
            255 * (1.0 - fade_in_elapsed / FADE_IN_DURATION),
            SCREEN_W,
            SCREEN_H
        )
    update_canvas()
