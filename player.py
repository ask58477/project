from pico2d import load_image, draw_rectangle
from pico2d import SDL_KEYDOWN, SDLK_LEFT, SDLK_RIGHT, SDLK_a, SDLK_d

SPRITE_LEFT_TABLE = [
    [65, 505, 971],                # 프레임 경계에 맞춰 IDLE 컷 간 칼끝 겹침 방지
    [55, 508, 1003, 1389, 1828],   # 1행: SLASH 1 (5프레임)
    [0, 490, 992, 1435, 1910],    # 2행: SLASH 2 (5프레임)
    [86, 538, 974, 1407, 1873]     # 3행: PARRY (5프레임)
]

# Keep the character pivot stable after shifting the source crop per frame.
SLASH_DRAW_OFFSETS = {
    (1, 0): -20,
    (1, 1): -17,
    (2, 0): -50,
    (2, 1): -38,
    (2, 4): 18,
}

IDLE_DRAW_OFFSETS = {
    0: -11,
    1: -3,
}

BASE_SHEET_W = 2752.0
BASE_SHEET_H = 1536.0
CLIP_W = 440
CLIP_H = 384
DRAW_W = 220
DRAW_H = 192
PLAYER_HITBOX_HALF_W = 40
PLAYER_HITBOX_HALF_H = 55
MAX_HEALTH = 3
WHIFF_RECOVERY_DURATION = 0.25
PARRY_MISS_RECOVERY_DURATION = 0.1
DAMAGE_INVINCIBILITY_DURATION = 1.0
GROUND_Y = 170
ATTACK_NEAR_DISTANCE = 50
PERFECT_MAX_DISTANCE = 125
ATTACK_FAR_DISTANCE = 160

class Player:
    def __init__(self):
        self.image = load_image('resources/player_sheet3.png')
        self.sx = self.image.w / BASE_SHEET_W
        self.sy = self.image.h / BASE_SHEET_H

        self.x = 640
        self.y = GROUND_Y
        self.dir = 1
        self.state = 'IDLE'
        self.frame = 0.0
        self.row = 0
        self.max_health = MAX_HEALTH
        self.health = self.max_health
        self.slash_hit = False
        self.whiff_recovery = 0.0
        self.parry_hit = False
        self.parry_recovery = 0.0
        self.invincibility_remaining = 0.0
        self.buffered_action = None

    def start_slash(self, direction):
        if self.state == 'SLASH' and not self.slash_hit:
            self.buffered_action = ('slash', direction)
            return
        if self.state == 'PARRY' and not self.parry_hit:
            self.buffered_action = ('slash', direction)
            return
        if self.state in ('WHIFF_RECOVERY', 'PARRY_RECOVERY'):
            return

        self.buffered_action = None
        self.dir = direction
        self.state = 'SLASH'
        self.frame = 0.0
        self.row = 1
        self.slash_hit = False

    def start_parry(self, direction):
        if self.state == 'SLASH' and not self.slash_hit:
            self.buffered_action = ('parry', direction)
            return
        if self.state == 'PARRY' and not self.parry_hit:
            self.buffered_action = ('parry', direction)
            return
        if self.state in ('WHIFF_RECOVERY', 'PARRY_RECOVERY'):
            return

        self.buffered_action = None
        self.dir = direction
        self.state = 'PARRY'
        self.frame = 0.0
        self.row = 3
        self.parry_hit = False

    def handle_event(self, event):
        if event.type == SDL_KEYDOWN:
            if event.key == SDLK_LEFT:
                self.start_slash(-1)
            elif event.key == SDLK_RIGHT:
                self.start_slash(1)
            elif event.key == SDLK_a:
                self.start_parry(-1)
            elif event.key == SDLK_d:
                self.start_parry(1)

    def update(self, dt):
        self.invincibility_remaining = max(
            0.0, self.invincibility_remaining - dt
        )
        if self.state == 'IDLE':
            self.row = 0
            self.frame = (self.frame + 6.0 * dt) % len(SPRITE_LEFT_TABLE[0])
        elif self.state == 'SLASH':
            slash_frame_count = len(SPRITE_LEFT_TABLE[1]) + len(SPRITE_LEFT_TABLE[2])
            if self.frame >= slash_frame_count:
                if self.slash_hit:
                    self.state = 'IDLE'
                    self.frame = 0.0
                    self.row = 0
                else:
                    self.state = 'WHIFF_RECOVERY'
                    self.whiff_recovery = WHIFF_RECOVERY_DURATION
                    self.buffered_action = None
                    self.frame = slash_frame_count - 1
                    self.row = 2
            else:
                self.frame += 18.0 * dt
                self.row = 1 if self.frame < len(SPRITE_LEFT_TABLE[1]) else 2
        elif self.state == 'PARRY':
            if self.frame >= len(SPRITE_LEFT_TABLE[3]):
                if self.parry_hit:
                    self.state = 'IDLE'
                    self.frame = 0.0
                    self.row = 0
                else:
                    self.state = 'PARRY_RECOVERY'
                    self.parry_recovery = PARRY_MISS_RECOVERY_DURATION
                    self.buffered_action = None
                    self.frame = len(SPRITE_LEFT_TABLE[3]) - 1
                    self.row = 3
            else:
                self.frame += 18.0 * dt
        elif self.state == 'WHIFF_RECOVERY':
            self.whiff_recovery = max(0.0, self.whiff_recovery - dt)
            if self.whiff_recovery == 0.0:
                self.state = 'IDLE'
                self.frame = 0.0
                self.row = 0
        elif self.state == 'PARRY_RECOVERY':
            self.parry_recovery = max(0.0, self.parry_recovery - dt)
            if self.parry_recovery == 0.0:
                self.state = 'IDLE'
                self.frame = 0.0
                self.row = 0

    def register_slash_hit(self):
        if self.state == 'SLASH':
            self.slash_hit = True

    def register_parry_hit(self):
        if self.state == 'PARRY':
            self.parry_hit = True

    def apply_buffered_action(self):
        if self.buffered_action is None:
            return
        if self.state in ('WHIFF_RECOVERY', 'PARRY_RECOVERY'):
            self.buffered_action = None
            return

        confirmed_hit = (
            (self.state == 'SLASH' and self.slash_hit) or
            (self.state == 'PARRY' and self.parry_hit)
        )
        if not confirmed_hit:
            return

        action, direction = self.buffered_action
        self.buffered_action = None
        if action == 'slash':
            self.start_slash(direction)
        else:
            self.start_parry(direction)

    def draw(self, cam_x=0, cam_y=0, zoom=1.0):
        frames_in_row = SPRITE_LEFT_TABLE[self.row]
        frame_idx = int(self.frame)
        if self.state in ('SLASH', 'WHIFF_RECOVERY') and self.row == 2:
            frame_idx -= len(SPRITE_LEFT_TABLE[1])
        frame_idx = min(frame_idx, len(frames_in_row) - 1)

        left = int(frames_in_row[frame_idx] * self.sx)
        bottom = int((3 - self.row) * CLIP_H * self.sy)
        w = int(CLIP_W * self.sx)
        h = int(CLIP_H * self.sy)

        flip = 'h' if self.dir == -1 else ''
        offset_dir = 15 if self.dir == 1 else -15
        draw_x = self.x + offset_dir
        if self.state == 'IDLE':
            draw_x += self.dir * IDLE_DRAW_OFFSETS.get(frame_idx, 0)
        if self.state in ('SLASH', 'WHIFF_RECOVERY'):
            draw_x += self.dir * SLASH_DRAW_OFFSETS.get((self.row, frame_idx), 0)
        draw_x = self.x + (draw_x - self.x) * zoom + cam_x

        self.image.clip_composite_draw(
            left, bottom, w, h,
            0, flip,
            draw_x, self.y + cam_y,
            DRAW_W * zoom, DRAW_H * zoom
        )

    def get_slash_hitbox(self):
        if self.state != 'SLASH':
            return None

        near_x = self.x + self.dir * ATTACK_NEAR_DISTANCE
        far_x = self.x + self.dir * ATTACK_FAR_DISTANCE
        return (
            min(near_x, far_x),
            self.y - 73,
            max(near_x, far_x),
            self.y + 65
        )

    def get_parry_hitbox(self):
        if self.state != 'PARRY':
            return None

        near_x = self.x + self.dir * ATTACK_NEAR_DISTANCE
        far_x = self.x + self.dir * ATTACK_FAR_DISTANCE
        return (
            min(near_x, far_x),
            self.y - 73,
            max(near_x, far_x),
            self.y + 65
        )

    def get_hit_rating(self, target_x):
        distance = (target_x - self.x) * self.dir
        if not ATTACK_NEAR_DISTANCE <= distance <= ATTACK_FAR_DISTANCE:
            return None
        if distance <= PERFECT_MAX_DISTANCE:
            return 'PERFECT'
        return 'GOOD'

    def get_hitbox(self):
        return (
            self.x - PLAYER_HITBOX_HALF_W,
            self.y - PLAYER_HITBOX_HALF_H,
            self.x + PLAYER_HITBOX_HALF_W,
            self.y + PLAYER_HITBOX_HALF_H
        )

    def take_damage(self):
        if self.health <= 0 or self.invincibility_remaining > 0.0:
            return False

        self.health -= 1
        self.invincibility_remaining = DAMAGE_INVINCIBILITY_DURATION
        return True

    def draw_health(self, cam_x=0, cam_y=0, zoom=1.0):
        segment_w, segment_h, gap = 30, 12, 4
        total_width = self.max_health * segment_w + (self.max_health - 1) * gap
        left = self.x - total_width / 2
        left = self.x + (left - self.x) * zoom + cam_x
        bottom = self.y + DRAW_H / 2 - 32
        bottom = self.y + (bottom - self.y) * zoom + cam_y
        total_width *= zoom
        segment_w *= zoom
        segment_h *= zoom
        gap *= zoom
        for index in range(self.max_health):
            color = (220, 48, 48) if index < self.health else (70, 70, 70)
            segment_left = left + index * (segment_w + gap)
            draw_rectangle(
                segment_left, bottom,
                segment_left + segment_w, bottom + segment_h,
                *color, filled=True
            )

        draw_rectangle(
            left - 3 * zoom, bottom - 3 * zoom,
            left + total_width + 3 * zoom,
            bottom + segment_h + 3 * zoom,
            235, 235, 235
        )
