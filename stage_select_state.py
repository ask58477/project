from pico2d import (
    clear_canvas,
    update_canvas,
    get_events,
    load_image,
    load_music,
    load_wav,
    SDL_QUIT,
    SDL_KEYDOWN,
    SDLK_ESCAPE,
    SDL_MOUSEBUTTONDOWN,
    SDL_MOUSEMOTION,
    SDL_BUTTON_LEFT,
)
import game_framework
import play_state
from fade import draw_black_overlay

SCREEN_W, SCREEN_H = 1280, 720
STAGE_01_CLICK_RECT = (90, 160, 420, 610)
STAGE_02_CLICK_RECT = (475, 160, 805, 610)
STAGE_03_CLICK_RECT = (865, 160, 1195, 610)
STAGE_CLICK_RECTS = (
    (1, STAGE_01_CLICK_RECT),
    (2, STAGE_02_CLICK_RECT),
    (3, STAGE_03_CLICK_RECT),
)
STAGE_CLICK_RECT_BY_STAGE = dict(STAGE_CLICK_RECTS)
STAGE_MAP_PATHS = {
    2: 'resources/backgrounds.png',
    3: 'resources/stage3.png',
}
TRANSITION_DURATION = 0.8
FADE_IN_DURATION = 0.8
HOVER_OVERLAY_ALPHA = 175
HOVER_CARD_SCALE = 1.08
HOVER_SCALE_SPEED = 12.0

background_image = None
menu_music = None
selection_sound = None
transitioning = False
transition_elapsed = 0.0
fade_in_elapsed = 0.0
selected_stage = 0
hovered_stage = 0
hover_scale = 1.0


def enter():
    global background_image, menu_music, selection_sound
    global transitioning, transition_elapsed, fade_in_elapsed
    global selected_stage, hovered_stage, hover_scale
    background_image = load_image('resources/start1.png')
    menu_music = load_music('resources/startbase.mp3')
    menu_music.repeat_play()
    selection_sound = load_wav('resources/stageselect.wav')
    transitioning = False
    transition_elapsed = 0.0
    fade_in_elapsed = 0.0
    selected_stage = 0
    hovered_stage = 0
    hover_scale = 1.0


def exit():
    global background_image, menu_music, selection_sound
    if menu_music is not None:
        menu_music.stop()
        menu_music = None
    selection_sound = None
    background_image = None


def pause():
    pass


def resume():
    pass


def get_stage_at_position(x, y):
    for stage_number, rect in STAGE_CLICK_RECTS:
        left, top, right, bottom = rect
        if left <= x <= right and top <= y <= bottom:
            return stage_number
    return 0


def update_hovered_stage(x, y):
    global hovered_stage, hover_scale
    stage_number = get_stage_at_position(x, y)
    if stage_number != hovered_stage:
        hovered_stage = stage_number
        hover_scale = 1.0


def handle_events():
    global transitioning, transition_elapsed, selected_stage
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if transitioning:
            continue
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
            return
        if event.type == SDL_MOUSEMOTION:
            update_hovered_stage(event.x, event.y)
            continue
        if event.type == SDL_MOUSEBUTTONDOWN:
            update_hovered_stage(event.x, event.y)
        if (
            event.type != SDL_MOUSEBUTTONDOWN or
            event.button != SDL_BUTTON_LEFT
        ):
            continue
        if hovered_stage:
            selection_sound.play()
            selected_stage = hovered_stage
            transitioning = True
            transition_elapsed = 0.0
            return


def update():
    global transition_elapsed, fade_in_elapsed, hover_scale
    fade_in_elapsed = min(
        FADE_IN_DURATION,
        fade_in_elapsed + game_framework.frame_time
    )
    target_scale = (
        HOVER_CARD_SCALE if hovered_stage and not transitioning else 1.0
    )
    scale_progress = min(
        1.0, game_framework.frame_time * HOVER_SCALE_SPEED
    )
    hover_scale += (target_scale - hover_scale) * scale_progress
    if not transitioning:
        return

    transition_elapsed = min(
        TRANSITION_DURATION,
        transition_elapsed + game_framework.frame_time
    )
    if transition_elapsed >= TRANSITION_DURATION:
        if selected_stage in (1, 2):
            play_state.set_stage(selected_stage)
            game_framework.change_state(play_state)
        else:
            import stage_map_state
            stage_map_state.set_background_path(
                STAGE_MAP_PATHS[selected_stage]
            )
            game_framework.change_state(stage_map_state)


def draw():
    clear_canvas()
    background_image.draw(
        SCREEN_W / 2,
        SCREEN_H / 2,
        SCREEN_W,
        SCREEN_H
    )
    if hovered_stage and not transitioning:
        draw_black_overlay(
            HOVER_OVERLAY_ALPHA,
            SCREEN_W,
            SCREEN_H
        )
        left, top, right, bottom = STAGE_CLICK_RECT_BY_STAGE[hovered_stage]
        source_left = int(left * background_image.w / SCREEN_W)
        source_top = int(top * background_image.h / SCREEN_H)
        source_width = int((right - left) * background_image.w / SCREEN_W)
        source_height = int((bottom - top) * background_image.h / SCREEN_H)
        background_image.clip_composite_draw(
            source_left,
            background_image.h - source_top - source_height,
            source_width,
            source_height,
            0,
            '',
            (left + right) / 2,
            SCREEN_H - (top + bottom) / 2,
            (right - left) * hover_scale,
            (bottom - top) * hover_scale
        )
    if transitioning:
        draw_black_overlay(
            255 * transition_elapsed / TRANSITION_DURATION,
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
