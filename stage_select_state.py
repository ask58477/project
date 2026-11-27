from pico2d import (
    clear_canvas,
    update_canvas,
    get_events,
    load_image,
    load_music,
    SDL_QUIT,
    SDL_KEYDOWN,
    SDLK_ESCAPE,
    SDL_MOUSEBUTTONDOWN,
    SDL_BUTTON_LEFT,
)
import game_framework
import play_state

SCREEN_W, SCREEN_H = 1280, 720
STAGE_01_CLICK_RECT = (90, 160, 420, 610)

background_image = None
menu_music = None


def enter():
    global background_image, menu_music
    background_image = load_image('resources/start1.png')
    menu_music = load_music('resources/startbase.mp3')
    menu_music.repeat_play()


def exit():
    global background_image, menu_music
    if menu_music is not None:
        menu_music.stop()
        menu_music = None
    background_image = None


def pause():
    pass


def resume():
    pass


def handle_events():
    left, top, right, bottom = STAGE_01_CLICK_RECT
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
            return
        if (
            event.type == SDL_MOUSEBUTTONDOWN and
            event.button == SDL_BUTTON_LEFT and
            left <= event.x <= right and
            top <= event.y <= bottom
        ):
            game_framework.change_state(play_state)
            return


def update():
    pass


def draw():
    clear_canvas()
    background_image.draw(
        SCREEN_W / 2,
        SCREEN_H / 2,
        SCREEN_W,
        SCREEN_H
    )
    update_canvas()
