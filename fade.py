import pico2d.pico2d as pico2d_backend
from pico2d import (
    draw_rectangle,
    SDL_SetRenderDrawBlendMode,
    SDL_BLENDMODE_BLEND,
    SDL_BLENDMODE_NONE,
)


def draw_black_overlay(alpha, width, height):
    alpha = max(0, min(255, int(alpha)))
    if alpha == 0:
        return

    renderer = pico2d_backend.renderer
    if SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_BLEND) != 0:
        raise RuntimeError('Could not enable blending for fade transition')
    try:
        draw_rectangle(
            0, 0, width - 1, height - 1,
            0, 0, 0, alpha,
            filled=True
        )
    finally:
        SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_NONE)
