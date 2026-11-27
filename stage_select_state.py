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
    SDL_BUTTON_LEFT,
)
import game_framework
import play_state
from fade import draw_black_overlay

SCREEN_W, SCREEN_H = 1280, 720
STAGE_01_CLICK_RECT = (90, 160, 420, 610)
TRANSITION_DURATION = 0.8

background_image = None
menu_music = None
selection_sound = None
transitioning = False
transition_elapsed = 0.0


def enter():
    global background_image, menu_music, selection_sound
    global transitioning, transition_elapsed
    background_image = load_image('resources/start1.png')
    menu_music = load_music('resources/startbase.mp3')
    menu_music.repeat_play()
    selection_sound = load_wav('resources/stageselect.wav')
    transitioning = False
    transition_elapsed = 0.0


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


def handle_events():
    global transitioning, transition_elapsed
    left, top, right, bottom = STAGE_01_CLICK_RECT
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if transitioning:
            continue
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
            return
        if (
            event.type == SDL_MOUSEBUTTONDOWN and
            event.button == SDL_BUTTON_LEFT and
            left <= event.x <= right and
            top <= event.y <= bottom
        ):
            selection_sound.play()
            transitioning = True
            transition_elapsed = 0.0
            return


def update():
    global transition_elapsed
    if not transitioning:
        return

    transition_elapsed = min(
        TRANSITION_DURATION,
        transition_elapsed + game_framework.frame_time
    )
    if transition_elapsed >= TRANSITION_DURATION:
        game_framework.change_state(play_state)


def draw():
    clear_canvas()
    background_image.draw(
        SCREEN_W / 2,
        SCREEN_H / 2,
        SCREEN_W,
        SCREEN_H
    )
    if transitioning:
        draw_black_overlay(
            255 * transition_elapsed / TRANSITION_DURATION,
            SCREEN_W,
            SCREEN_H
        )
    update_canvas()
