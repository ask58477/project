from pico2d import (
    clear_canvas,
    update_canvas,
    get_events,
    load_image,
    SDL_QUIT,
    SDL_KEYDOWN,
    SDLK_ESCAPE,
    SDLK_SPACE,
)
import game_framework
from fade import draw_black_overlay


SCREEN_W, SCREEN_H = 1280, 720
FADE_IN_DURATION = 0.8

background_path = None
background_image = None
fade_in_elapsed = 0.0


def set_background_path(path):
    global background_path
    background_path = path


def enter():
    global background_image, fade_in_elapsed
    if background_path is None:
        raise RuntimeError('A stage map background must be selected first')
    background_image = load_image(background_path)
    fade_in_elapsed = 0.0


def exit():
    global background_image
    background_image = None


def pause():
    pass


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if (
            event.type == SDL_KEYDOWN and
            event.key in (SDLK_ESCAPE, SDLK_SPACE)
        ):
            import stage_select_state
            game_framework.change_state(stage_select_state)
            return


def update():
    global fade_in_elapsed
    fade_in_elapsed = min(
        FADE_IN_DURATION,
        fade_in_elapsed + game_framework.frame_time
    )


def draw():
    clear_canvas()
    scale = max(
        SCREEN_W / background_image.w,
        SCREEN_H / background_image.h
    )
    background_image.draw(
        SCREEN_W / 2,
        SCREEN_H / 2,
        background_image.w * scale,
        background_image.h * scale
    )
    if fade_in_elapsed < FADE_IN_DURATION:
        draw_black_overlay(
            255 * (1.0 - fade_in_elapsed / FADE_IN_DURATION),
            SCREEN_W,
            SCREEN_H
        )
    update_canvas()
