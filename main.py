
import pygame
import random
import math
import json
import os

# ============================================================
# COSMIC RIFT：宇宙裂隙
# 操作：← → 移動、Space 射擊、↑ 短按護盾／長按加速
# ============================================================

pygame.init()
pygame.display.set_caption("COSMIC RIFT：宇宙裂隙")

WIDTH, HEIGHT = 800, 700
FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# -------------------- 外部素材載入 --------------------
# 將素材放在程式同一層的 assets 資料夾。
# 圖片支援 png / jpg / jpeg；音效支援 wav / ogg / mp3。

ASSET_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "assets"
)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(ASSET_DIR, exist_ok=True)


def find_asset(name, extensions):
    name_variants = [
        name,
        name.replace(" ", ""),
        name.replace(" ", "_"),
        name.replace(" ", "-"),
    ]

    for directory in (ASSET_DIR, SCRIPT_DIR):
        for variant in name_variants:
            for ext in extensions:
                candidate = os.path.join(directory, variant + ext)
                if os.path.isfile(candidate):
                    return candidate
    return None


def load_image_asset(name, size=None):
    path = find_asset(name, [".png", ".jpg", ".jpeg"])
    if not path:
        return None

    try:
        image = pygame.image.load(path).convert_alpha()
        if size:
            image = pygame.transform.smoothscale(image, size)
        return image
    except pygame.error as error:
        print(f"圖片載入失敗：{path} - {error}")
        return None


def load_sound_asset(name):
    path = find_asset(name, [".wav", ".ogg", ".mp3"])

    if not path or not pygame.mixer.get_init():
        return None

    try:
        return pygame.mixer.Sound(path)
    except pygame.error as error:
        print(f"音效載入失敗：{path} - {error}")
        return None


try:
    if not pygame.mixer.get_init():
        pygame.mixer.init()
except pygame.error:
    pass


ASSETS = {
    "background": load_image_asset("background", (WIDTH, HEIGHT)),
    "enemy 1": load_image_asset("enemy 1", (42, 42)),
    "enemy 2": load_image_asset("enemy 2", (46, 46)),
    "enemy 3": load_image_asset("enemy 3", (58, 52)),
    "enemy 4": load_image_asset("enemy 4", (170, 100)),
    "explosion graph": load_image_asset("explosion graph", (100, 100)),
}

SOUNDS = {
    "background": load_sound_asset("background"),
    "shoot": load_sound_asset("shoot"),
    "explosion": load_sound_asset("explosion"),
    "gameover": load_sound_asset("gameover"),
}


def play_sound(name):
    sound = SOUNDS.get(name)
    if sound:
        try:
            sound.stop()
            sound.play()
        except pygame.error as error:
            print(f"音效播放失敗：{name} - {error}")


def start_background_music():
    music = SOUNDS.get("background")
    if music and not pygame.mixer.get_busy():
        music.play(loops=-1)


start_background_music()


# -------------------- 遊戲設定 --------------------

FONT = pygame.font.SysFont("Microsoft JhengHei", 24)
SMALL = pygame.font.SysFont("Microsoft JhengHei", 17)
BIG = pygame.font.SysFont("Microsoft JhengHei", 48, bold=True)
TITLE = pygame.font.SysFont("Microsoft JhengHei", 58, bold=True)

WHITE = (240, 248, 255)
CYAN = (65, 220, 255)
BLUE = (50, 130, 255)
PURPLE = (160, 90, 255)
RED = (255, 85, 95)
YELLOW = (255, 220, 90)
DARK = (5, 8, 25)

SAVE_FILE = "cosmic_rift_save.json"


def load_best():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            return int(json.load(f).get("best", 0))
    except (OSError, ValueError, json.JSONDecodeError):
        return 0


def save_best(value):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"best": value}, f)
    except OSError:
        pass


best_score = load_best()


def draw_text(surface, text, font, color, center):
    image = font.render(text, True, color)
    rect = image.get_rect(center=center)
    surface.blit(image, rect)


def clamp(value, low, high):
    return max(low, min(high, value))


# -------------------- 星星背景 --------------------

class Star:
    def __init__(self):
        self.reset(random.randint(0, HEIGHT))

    def reset(self, y=-5):
        self.x = random.randrange(WIDTH)
        self.y = y
        self.speed = random.uniform(1.0, 4.0)
        self.size = random.choice([1, 1, 2, 2, 3])

    def update(self, multiplier=1):
        self.y += self.speed * multiplier

        if self.y > HEIGHT:
            self.reset()

    def draw(self, surface):
        pygame.draw.circle(
            surface,
            (130, 165, 210),
            (int(self.x), int(self.y)),
            self.size
        )


# -------------------- 爆炸粒子 --------------------

class Particle:
    def __init__(self, x, y, color, explosion=False):
        self.x = float(x)
        self.y = float(y)
        self.explosion = explosion

        angle = random.random() * math.tau
        speed = random.uniform(1.0, 5.0)

        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed

        self.life = random.randint(24, 42) if explosion else random.randint(18, 36)
        self.max_life = self.life
        self.color = color
        self.size = random.randint(5, 9) if explosion else random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy

        self.vx *= 0.97
        self.vy *= 0.97

        self.life -= 1

    def draw(self, surface):
        if self.life > 0:
            radius = max(
                1,
                int(self.size * self.life / self.max_life)
            )

            if self.explosion:
                explosion_image = ASSETS.get("explosion graph")
                if explosion_image:
                    scale = max(
                        40,
                        int(100 * (1.0 - self.life / self.max_life) + 50)
                    )
                    scaled_image = pygame.transform.smoothscale(
                        explosion_image,
                        (scale, scale)
                    )
                    surface.blit(
                        scaled_image,
                        scaled_image.get_rect(
                            center=(int(self.x), int(self.y))
                        )
                    )

            pygame.draw.circle(
                surface,
                self.color,
                (int(self.x), int(self.y)),
                radius
            )


# -------------------- 子彈 --------------------

class Bullet:
    def __init__(self, x, y, vx=0, vy=-10, friendly=True):
        self.x = float(x)
        self.y = float(y)

        self.vx = vx
        self.vy = vy
        self.friendly = friendly

        self.rect = pygame.Rect(
            int(x) - 8,
            int(y) - 8,
            16,
            16
        )

    def update(self):
        if self.friendly:
            self.vx = 0

        self.x += self.vx
        self.y += self.vy

        self.rect.center = (int(self.x), int(self.y))

    def draw(self, surface):
        if self.friendly:
            pygame.draw.circle(
                surface,
                (255, 255, 255),
                (int(self.x), int(self.y)),
                9
            )

            pygame.draw.circle(
                surface,
                (255, 215, 60),
                (int(self.x), int(self.y)),
                7
            )

            pygame.draw.circle(
                surface,
                (255, 250, 150),
                (int(self.x - 2), int(self.y - 2)),
                3
            )
            return

        pygame.draw.circle(
            surface,
            RED,
            (int(self.x), int(self.y)),
            6
        )
        pygame.draw.circle(
            surface,
            (255, 180, 180),
            (int(self.x), int(self.y)),
            3
        )


# -------------------- 玩家飛船 --------------------

class Player:
    def __init__(self):
        self.x = WIDTH / 2
        self.y = HEIGHT - 100

        self.w = 48
        self.h = 58

        self.speed = 5.5
        self.hp = 5
        self.energy = 100.0

        self.invulnerable = 0
        self.shield_until = 0
        self.dash_until = 0
        self.dash_cooldown = 0
        self.thruster_phase = 0
        self.dash_flash = 0

        self.last_up_press = 0

        self.rect = pygame.Rect(0, 0, self.w, self.h)
        self.update_rect()

    def update_rect(self):
        self.rect = pygame.Rect(
            int(self.x - self.w / 2),
            int(self.y - self.h / 2),
            self.w,
            self.h
        )

    def draw(self, surface, now):

        # 爆衝殘影
        if now < self.dash_until:
            for i in range(4):
                ghost_y = self.y + 22 + i * 17

                pygame.draw.ellipse(
                    surface,
                    (50, 160, 255),
                    (int(self.x - 19 - i * 3), int(ghost_y), 38 + i * 6, 14),
                    2
                )

        # 引擎火焰
        self.thruster_phase += 1
        flame_h = random.randint(16, 30) if now < self.dash_until else random.randint(12, 23)
        flame_width = 8 if now < self.dash_until else 10

        pygame.draw.polygon(
            surface,
            (255, 135, 45),
            [
                (self.x - 10, self.y + 20),
                (self.x, self.y + 20 + flame_h),
                (self.x + 10, self.y + 20)
            ]
        )

        pygame.draw.polygon(
            surface,
            CYAN,
            [
                (self.x - 5, self.y + 20),
                (self.x, self.y + 20 + flame_h * 0.65),
                (self.x + 5, self.y + 20)
            ]
        )

        # 飛船本體
        points = [
            (self.x, self.y - 31),
            (self.x - 23, self.y + 22),
            (self.x - 7, self.y + 15),
            (self.x, self.y + 21),
            (self.x + 7, self.y + 15),
            (self.x + 23, self.y + 22)
        ]

        pygame.draw.polygon(
            surface,
            (175, 220, 245),
            points
        )

        pygame.draw.polygon(
            surface,
            BLUE,
            points,
            3
        )

        pygame.draw.ellipse(
            surface,
            (30, 100, 170),
            (self.x - 7, self.y - 12, 14, 23)
        )

        pygame.draw.ellipse(
            surface,
            CYAN,
            (self.x - 4, self.y - 9, 8, 14)
        )

        # 雙槍口與射擊高亮
        pygame.draw.rect(
            surface,
            YELLOW,
            (int(self.x - 17), int(self.y - 39), 6, 18),
            border_radius=3
        )
        pygame.draw.rect(
            surface,
            YELLOW,
            (int(self.x + 11), int(self.y - 39), 6, 18),
            border_radius=3
        )

        # 護盾
        if now < self.shield_until or now < self.dash_until:
            pygame.draw.ellipse(
                surface,
                CYAN,
                (self.x - 34, self.y - 39, 68, 80),
                3
            )

            pygame.draw.ellipse(
                surface,
                (30, 110, 180),
                (self.x - 39, self.y - 44, 78, 90),
                1
            )

    def move(self, keys, now, particles):
        movement_speed = self.speed

        if now < self.dash_until:
            movement_speed *= 2.0

            if random.random() < 0.72:
                particles.append(
                    Particle(
                        self.x + random.randint(-8, 8),
                        self.y + 28,
                        CYAN
                    )
                )

        if keys[pygame.K_LEFT]:
            self.x -= movement_speed

        if keys[pygame.K_RIGHT]:
            self.x += movement_speed

        self.x = clamp(self.x, 28, WIDTH - 28)
        self.y = HEIGHT - 100

        self.update_rect()

        # 能量自然回復
        self.energy = min(
            100,
            self.energy + 8 / FPS
        )

        if self.invulnerable > 0:
            self.invulnerable -= 1

    def take_hit(self, now):
        if (
            now < self.invulnerable
            or now < self.shield_until
            or now < self.dash_until
        ):
            return False

        self.hp -= 1
        self.invulnerable = 90

        return True


# -------------------- 敵人 --------------------

class Enemy:
    def __init__(self, stage, difficulty="medium"):
        self.kind = random.choice([
            "scout",
            "zigzag",
            "tank"
        ])

        self.x = random.randint(45, WIDTH - 45)
        self.y = -45

        self.phase = random.random() * math.tau
        self.base_x = self.x

        self.speed = (
            random.uniform(1.7, 2.7)
            + stage * 0.55
        ) * DIFFICULTIES[difficulty]["speed"]

        self.hp = 1 if self.kind != "tank" else 3

        self.w = 38 if self.kind != "tank" else 54
        self.h = 38 if self.kind != "tank" else 48

        self.shoot_timer = random.randint(
            int(max(55, 150 - stage * 12) * DIFFICULTIES[difficulty]["shoot_delay"]),
            int(max(90, 220 - stage * 15) * DIFFICULTIES[difficulty]["shoot_delay"])
        )

        self.rect = pygame.Rect(
            self.x,
            self.y,
            self.w,
            self.h
        )

    def update(self, player, bullets, stage, now, difficulty="medium"):
        self.y += self.speed

        if now < player.dash_until:
            self.y += 7.5

        if self.kind == "scout":
            distance_x = player.x - self.x
            self.x += clamp(
                distance_x * 0.012,
                -1.2 - stage * 0.12,
                1.2 + stage * 0.12
            )

        elif self.kind == "zigzag":
            self.x = (
                self.base_x
                + math.sin(
                    pygame.time.get_ticks() / max(120, 260 - stage * 18) + self.phase
                ) * (65 + stage * 5)
            )

        elif self.kind == "tank":
            self.x += math.sin(
                pygame.time.get_ticks() / max(240, 600 - stage * 45) + self.phase
            ) * (1.2 + stage * 0.18)

        self.x = clamp(self.x, 20, WIDTH - 20)

        self.rect = pygame.Rect(
            int(self.x - self.w / 2),
            int(self.y - self.h / 2),
            self.w,
            self.h
        )

        # 敵人發射子彈
        self.shoot_timer -= 1

        if self.shoot_timer <= 0 and self.y > 0:
            bullet_speed = (
                3.0 + stage * 0.25
            ) * DIFFICULTIES[difficulty]["bullet_speed"]

            if self.kind == "tank":
                for angle_offset in (-0.28, 0.0, 0.28):
                    if difficulty == "hard":
                        dx = player.x - self.x
                        dy = player.y - self.y
                        distance = max(1, math.hypot(dx, dy))
                        vx = dx / distance * bullet_speed
                        vy = dy / distance * bullet_speed
                        cos_a = math.cos(angle_offset)
                        sin_a = math.sin(angle_offset)
                        vx, vy = (
                            vx * cos_a - vy * sin_a,
                            vx * sin_a + vy * cos_a
                        )
                    else:
                        aim_x = clamp(
                            (player.x - self.x) / 220,
                            -0.55,
                            0.55
                        )
                        vx = (
                            aim_x * bullet_speed
                            + math.tan(angle_offset) * bullet_speed * 0.45
                        )
                        vx = clamp(vx, -bullet_speed * 0.75, bullet_speed * 0.75)
                        vy = math.sqrt(
                            max(
                                bullet_speed * bullet_speed - vx * vx,
                                bullet_speed * bullet_speed * 0.25
                            )
                        )
                    bullets.append(
                        Bullet(
                            self.x,
                            self.y + 15,
                            vx,
                            abs(vy),
                            False
                        )
                    )
            else:
                bullet_count = 2 if self.kind == "zigzag" and stage >= 2 else 1

                for index in range(bullet_count):
                    offset = (-12 if index == 0 and bullet_count == 2 else
                              12 if index == 1 and bullet_count == 2 else 0)

                    if difficulty == "hard":
                        dx = player.x - (self.x + offset)
                        dy = player.y - self.y
                        distance = max(1, math.hypot(dx, dy))
                        vx = dx / distance * bullet_speed
                        vy = dy / distance * bullet_speed
                    else:
                        aim_x = clamp(
                            (player.x - (self.x + offset)) / 220,
                            -0.55,
                            0.55
                        )
                        vx = aim_x * bullet_speed
                        vy = math.sqrt(
                            max(
                                bullet_speed * bullet_speed - vx * vx,
                                bullet_speed * bullet_speed * 0.25
                            )
                        )

                    bullets.append(
                        Bullet(
                            self.x + offset,
                            self.y + 15,
                            vx,
                            abs(vy),
                            False
                        )
                    )

            self.shoot_timer = random.randint(
                int(max(65, 150 - stage * 12) * DIFFICULTIES[difficulty]["shoot_delay"]),
                int(max(105, 220 - stage * 15) * DIFFICULTIES[difficulty]["shoot_delay"])
            )

    def draw(self, surface):
        image_name = {
            "scout": "enemy 1",
            "zigzag": "enemy 2",
            "tank": "enemy 3"
        }[self.kind]

        image = ASSETS.get(image_name)

        if image:
            surface.blit(
                image,
                image.get_rect(
                    center=(int(self.x), int(self.y))
                )
            )
            return

        if self.kind == "tank":
            color = (180, 80, 90)

            pygame.draw.rect(
                surface,
                color,
                self.rect,
                border_radius=10
            )

            pygame.draw.rect(
                surface,
                (255, 160, 120),
                self.rect,
                2,
                border_radius=10
            )

            pygame.draw.circle(
                surface,
                YELLOW,
                (int(self.x), int(self.y)),
                8
            )

        elif self.kind == "zigzag":
            pts = [
                (self.x, self.y - 22),
                (self.x - 22, self.y + 17),
                (self.x, self.y + 9),
                (self.x + 22, self.y + 17)
            ]

            pygame.draw.polygon(surface, PURPLE, pts)
            pygame.draw.polygon(
                surface,
                (220, 180, 255),
                pts,
                2
            )

        else:
            pts = [
                (self.x, self.y - 21),
                (self.x - 19, self.y + 18),
                (self.x + 19, self.y + 18)
            ]

            pygame.draw.polygon(surface, RED, pts)
            pygame.draw.polygon(
                surface,
                (255, 190, 190),
                pts,
                2
            )

            pygame.draw.circle(
                surface,
                YELLOW,
                (int(self.x), int(self.y)),
                4
            )


# -------------------- 最終 Boss --------------------

class Boss:
    def __init__(self, stage=3, difficulty="medium"):
        self.x = WIDTH / 2
        self.y = 115

        base_hp = 90 + stage * 15
        self.hp = int(base_hp * DIFFICULTIES[difficulty]["boss_hp"])
        self.max_hp = self.hp

        self.direction = 1
        self.shoot_timer = 50

        self.rect = pygame.Rect(0, 0, 150, 90)

    def update(self, player, bullets, stage=3, difficulty="medium"):
        difficulty_config = DIFFICULTIES[difficulty]
        self.x += self.direction * (
            2.2 + stage * 0.25
        ) * difficulty_config["speed"]

        if self.x < 100 or self.x > WIDTH - 100:
            self.direction *= -1

        self.rect = pygame.Rect(
            int(self.x - 75),
            int(self.y - 42),
            150,
            84
        )

        self.shoot_timer -= 1

        if self.shoot_timer <= 0:
            offsets = [-42, -21, 0, 21, 42]
            if stage >= 2:
                offsets = [-56, -28, 0, 28, 56]

            for offset in offsets:
                bullet_speed = (
                    3.5 + stage * 0.3
                ) * difficulty_config["bullet_speed"]

                if difficulty == "hard":
                    dx = player.x - (self.x + offset)
                    dy = player.y - self.y
                    d = max(1, math.hypot(dx, dy))
                    vx = dx / d * bullet_speed
                    vy = dy / d * bullet_speed
                else:
                    aim_x = clamp(
                        (player.x - (self.x + offset)) / 260,
                        -0.45,
                        0.45
                    )
                    vx = aim_x * bullet_speed
                    vy = math.sqrt(
                        max(
                            bullet_speed * bullet_speed - vx * vx,
                            bullet_speed * bullet_speed * 0.25
                        )
                    )

                bullets.append(
                    Bullet(
                        self.x + offset,
                        self.y + 35,
                        vx,
                        abs(vy),
                        False
                    )
                )

            self.shoot_timer = int(
                max(35, 65 - stage * 4) * difficulty_config["boss_shoot"]
            )

    def draw(self, surface):
        boss_image = ASSETS.get("enemy 4")

        if boss_image:
            surface.blit(
                boss_image,
                boss_image.get_rect(
                    center=(int(self.x), int(self.y))
                )
            )
            return

        pygame.draw.ellipse(
            surface,
            (105, 45, 145),
            self.rect
        )

        pygame.draw.ellipse(
            surface,
            (220, 100, 255),
            self.rect,
            4
        )

        pygame.draw.polygon(
            surface,
            (130, 70, 190),
            [
                (self.x - 65, self.y + 5),
                (self.x - 105, self.y + 45),
                (self.x - 35, self.y + 30),
                (self.x, self.y + 42),
                (self.x + 35, self.y + 30),
                (self.x + 105, self.y + 45),
                (self.x + 65, self.y + 5)
            ]
        )

        pygame.draw.circle(
            surface,
            RED,
            (int(self.x - 30), int(self.y)),
            10
        )

        pygame.draw.circle(
            surface,
            RED,
            (int(self.x + 30), int(self.y)),
            10
        )


# -------------------- 關卡設定 --------------------

def stage_for(score):
    if score >= 1000:
        return 3

    if score >= 600:
        return 2

    if score >= 300:
        return 1

    return 0


STAGE_NAMES = [
    "星際航道",
    "隕石風暴",
    "能量星域",
    "冰凍星域"
]

STAGE_COLORS = [
    (5, 10, 32),
    (35, 12, 20),
    (18, 8, 38),
    (5, 25, 48)
]

DIFFICULTIES = {
    "easy": {
        "label": "簡易",
        "speed": 0.82,
        "spawn": 1.35,
        "shoot_delay": 1.45,
        "bullet_speed": 0.78,
        "boss_hp": 0.75,
        "boss_shoot": 1.30,
    },
    "medium": {
        "label": "中等",
        "speed": 1.0,
        "spawn": 1.0,
        "shoot_delay": 1.0,
        "bullet_speed": 1.0,
        "boss_hp": 1.0,
        "boss_shoot": 1.0,
    },
    "hard": {
        "label": "困難",
        "speed": 1.22,
        "spawn": 0.72,
        "shoot_delay": 0.72,
        "bullet_speed": 1.22,
        "boss_hp": 1.35,
        "boss_shoot": 0.72,
    },
}


# -------------------- 建立新遊戲 --------------------

def new_game(difficulty="medium"):
    player = Player()
    initial_bullets = [
        Bullet(player.x, player.y - 55, 0, -32, True),
        Bullet(player.x, player.y - 115, 0, -32, True),
        Bullet(player.x, player.y - 175, 0, -32, True),
    ]

    return {
        "player": player,
        "difficulty": difficulty,

        "stars": [
            Star() for _ in range(95)
        ],

        "bullets": initial_bullets,
        "enemy_bullets": [],
        "enemies": [],
        "particles": [],

        "score": 0,
        "stage": 0,

        "spawn_timer": 40,
        "shoot_cooldown": 0,
        "space_held": False,

        "boss": None,
        "boss_spawned": False,

        "transition": 0,

        "game_over": False,
        "victory": False,
        "paused": False,

        "up_started": None,
        "up_used": False,
        "up_press_count": 0,
        "up_last_press": 0,

        "last_score_tick": pygame.time.get_ticks(),
        "end_sound_played": False
    }


game = new_game("medium")
mode = "menu"
difficulty = "medium"


# -------------------- 爆炸效果 --------------------

def explode(particles, x, y, color, count=18):
    particles.append(
        Particle(x, y, color, explosion=True)
    )

    for _ in range(count):
        particles.append(
            Particle(x, y, color)
        )


# -------------------- 背景 --------------------

def draw_background(surface, stars, stage, speed=1, dash=False):
    if ASSETS.get("background"):
        surface.blit(
            ASSETS["background"],
            (0, 0)
        )
    else:
        surface.fill(STAGE_COLORS[stage])

    if not ASSETS.get("background"):
        if stage == 1:
            pygame.draw.circle(
                surface,
                (65, 18, 24),
                (620, 150),
                180
            )

        elif stage == 2:
            pygame.draw.circle(
                surface,
                (65, 25, 105),
                (160, 230),
                190
            )

        elif stage == 3:
            pygame.draw.circle(
                surface,
                (15, 65, 100),
                (650, 160),
                210
            )

    for star in stars:
        star.update(speed)
        star.draw(surface)

        if dash:
            pygame.draw.line(
                surface,
                (150, 210, 255),
                (int(star.x), int(star.y)),
                (int(star.x), int(star.y - star.speed * 4)),
                star.size
            )


# -------------------- 介面資訊 --------------------

def draw_hud(surface, g):
    p = g["player"]

    pygame.draw.rect(
        surface,
        (30, 40, 60),
        (18, 18, 180, 15),
        border_radius=7
    )

    pygame.draw.rect(
        surface,
        (70, 210, 255),
        (18, 18, int(180 * p.energy / 100), 15),
        border_radius=7
    )

    surface.blit(
        SMALL.render(
            f"能量 {int(p.energy)}",
            True,
            WHITE
        ),
        (18, 38)
    )

    surface.blit(
        FONT.render(
            f"分數：{g['score']}",
            True,
            WHITE
        ),
        (WIDTH - 190, 15)
    )

    surface.blit(
        SMALL.render(
            f"最高分：{best_score}",
            True,
            (180, 200, 225)
        ),
        (WIDTH - 190, 47)
    )

    surface.blit(
        SMALL.render(
            f"區域：{STAGE_NAMES[g['stage']]}",
            True,
            CYAN
        ),
        (18, 65)
    )

    surface.blit(
        SMALL.render(
            "生命：" + "♥ " * p.hp,
            True,
            (255, 110, 130)
        ),
        (18, 88)
    )

    skill = (
        "反彈護盾"
        if pygame.time.get_ticks() < p.shield_until
        else (
            "加速爆衝"
            if pygame.time.get_ticks() < p.dash_until
            else "待命"
        )
    )

    surface.blit(
        SMALL.render(
            f"上鍵技能：{skill}",
            True,
            WHITE
        ),
        (18, 112)
    )

    surface.blit(
        SMALL.render(
            "上鍵：短按護盾　長按加速",
            True,
            CYAN
        ),
        (18, 136)
    )





# -------------------- 遊戲畫面 --------------------

def draw_game(g):
    now = pygame.time.get_ticks()
    stage = g["stage"]
    dash_active = now < g["player"].dash_until
    background_speed = (
        (1 + stage * 0.25) * 4.5
        if dash_active
        else 1 + stage * 0.25
    )

    draw_background(
        screen,
        g["stars"],
        stage,
        background_speed,
        dash_active
    )

    for bullet in g["bullets"] + g["enemy_bullets"]:
        bullet.draw(screen)

    for enemy in g["enemies"]:
        enemy.draw(screen)

    if g["boss"]:
        g["boss"].draw(screen)

        b = g["boss"]

        pygame.draw.rect(
            screen,
            (60, 30, 45),
            (WIDTH / 2 - 150, 28, 300, 13)
        )

        pygame.draw.rect(
            screen,
            RED,
            (
                WIDTH / 2 - 150,
                28,
                300 * b.hp / b.max_hp,
                13
            )
        )

        draw_text(
            screen,
            "宇宙守護者",
            SMALL,
            WHITE,
            (WIDTH / 2, 17)
        )

    for particle in g["particles"]:
        particle.draw(screen)

    g["player"].draw(screen, now)

    draw_hud(screen, g)

    # 關卡轉換畫面
    if g["transition"] > 0:
        overlay = pygame.Surface(
            (WIDTH, HEIGHT),
            pygame.SRCALPHA
        )

        overlay.fill(
            (0, 0, 0, min(170, g["transition"] * 5))
        )

        screen.blit(overlay, (0, 0))

        draw_text(
            screen,
            STAGE_NAMES[g["stage"]],
            BIG,
            CYAN,
            (WIDTH / 2, HEIGHT / 2 - 15)
        )

        draw_text(
            screen,
            "區域轉換",
            FONT,
            WHITE,
            (WIDTH / 2, HEIGHT / 2 + 35)
        )


# -------------------- 上鍵技能 --------------------

def start_shield_or_dash(g, now, held_duration):
    p = g["player"]

    if p.energy < 25 or now < p.dash_cooldown:
        return

    # 長按：加速爆衝
    if held_duration >= 450:
        if p.energy >= 35:
            p.energy -= 35

            p.dash_until = now + 2000
            p.invulnerable = max(
                p.invulnerable,
                120
            )

            p.dash_cooldown = now + 3500

    # 短按：反彈護盾
    else:
        p.energy -= 25
        p.shield_until = now + 3000


# -------------------- 玩家射擊 --------------------

def fire_player(g, force=False):
    p = g["player"]

    if g["shoot_cooldown"] > 0 and not force:
        return

    g["bullets"].append(
        Bullet(p.x, p.y - 55, 0, -32, True)
    )

    g["particles"].append(
        Particle(p.x - 12, p.y - 38, YELLOW)
    )
    g["particles"].append(
        Particle(p.x + 12, p.y - 38, YELLOW)
    )

    play_sound("shoot")
    g["shoot_cooldown"] = 5


# -------------------- 更新遊戲 --------------------

def update_game(g, keys, now):
    global best_score

    p = g["player"]
    old_stage = g["stage"]

    p.move(
        keys,
        now,
        g["particles"]
    )

    # 分數隨生存時間增加
    if now - g["last_score_tick"] >= 1000:
        g["score"] += 5
        g["last_score_tick"] = now

    # 關卡判斷
    g["stage"] = stage_for(g["score"])

    if g["stage"] != old_stage:
        g["transition"] = 90

        if g["stage"] == 3 and not g["boss_spawned"]:
            g["boss"] = Boss(g["stage"], g["difficulty"])
            g["boss_spawned"] = True

    if g["transition"] > 0:
        g["transition"] -= 1

    # 玩家射擊
    if g["shoot_cooldown"] > 0:
        g["shoot_cooldown"] -= 1

    g["space_held"] = keys[pygame.K_SPACE]

    # 按住 Space 持續射擊
    if (
        (g["space_held"] or keys[pygame.K_SPACE])
        and g["shoot_cooldown"] <= 0
    ):
        fire_player(g)

    # 產生敵人
    g["spawn_timer"] -= 1

    if g["spawn_timer"] <= 0 and not g["boss"]:
        difficulty_config = DIFFICULTIES[g["difficulty"]]
        spawn_count = 1

        if g["difficulty"] == "hard":
            spawn_count = 2
            if g["stage"] >= 2:
                spawn_count = 3

            if len(g["enemies"]) >= 12:
                spawn_count = 1

        for _ in range(spawn_count):
            g["enemies"].append(
                Enemy(g["stage"], g["difficulty"])
            )

        g["spawn_timer"] = max(
            12,
            int(
                (72 - g["stage"] * 15)
                * difficulty_config["spawn"]
            )
        )

    # 更新敵人
    for enemy in g["enemies"][:]:
        enemy.update(
            p,
            g["enemy_bullets"],
            g["stage"],
            now,
            g["difficulty"]
        )

        if enemy.y > HEIGHT + 60:
            g["enemies"].remove(enemy)

    # 子彈移動
    for bullet_list in (
        g["bullets"],
        g["enemy_bullets"]
    ):
        for bullet in bullet_list[:]:
            bullet.update()

            if (
                bullet.y < -30
                or bullet.y > HEIGHT + 30
                or bullet.x < -30
                or bullet.x > WIDTH + 30
            ):
                bullet_list.remove(bullet)

    # 玩家子彈打敵人
    for bullet in g["bullets"][:]:
        hit = False

        for enemy in g["enemies"][:]:
            if bullet.rect.colliderect(enemy.rect):
                enemy.hp -= 1
                hit = True

                if enemy.hp <= 0:
                    explode(
                        g["particles"],
                        enemy.x,
                        enemy.y,
                        YELLOW
                    )

                    play_sound("explosion")

                    g["enemies"].remove(enemy)

                    g["score"] += (
                        20 if enemy.kind != "tank" else 35
                    )

                break

        # 玩家攻擊 Boss
        if (
            g["boss"]
            and bullet.rect.colliderect(g["boss"].rect)
        ):
            g["boss"].hp -= 1
            hit = True

            if g["boss"].hp <= 0:
                explode(
                    g["particles"],
                    g["boss"].x,
                    g["boss"].y,
                    PURPLE,
                    80
                )

                play_sound("explosion")

                g["boss"] = None
                g["victory"] = True

        if hit and bullet in g["bullets"]:
            g["bullets"].remove(bullet)

    # 護盾反彈敵方子彈
    shield_on = now < p.shield_until

    for bullet in g["enemy_bullets"][:]:

        if (
            shield_on
            and math.hypot(
                bullet.x - p.x,
                bullet.y - p.y
            ) < 48
        ):
            g["enemy_bullets"].remove(bullet)

            g["bullets"].append(
                Bullet(
                    bullet.x,
                    bullet.y,
                    0,
                    -9,
                    True
                )
            )

            continue

        if bullet.rect.colliderect(p.rect):
            g["enemy_bullets"].remove(bullet)

            if p.take_hit(now):
                explode(
                    g["particles"],
                    p.x,
                    p.y,
                    RED,
                    12
                )

    # 敵人撞到玩家
    for enemy in g["enemies"][:]:
        if enemy.rect.colliderect(p.rect):
            g["enemies"].remove(enemy)
            explode(
                g["particles"],
                enemy.x,
                enemy.y,
                YELLOW,
                24
            )
            play_sound("explosion")

            if p.take_hit(now):
                explode(
                    g["particles"],
                    p.x,
                    p.y,
                    RED,
                    15
                )

    # Boss 更新
    if g["boss"]:
        g["boss"].update(
            p,
            g["enemy_bullets"],
            g["stage"],
            g["difficulty"]
        )

    # 粒子更新
    for particle in g["particles"][:]:
        particle.update()

        if particle.life <= 0:
            g["particles"].remove(particle)

    # 遊戲結束
    if p.hp <= 0:
        g["game_over"] = True

        if not g["end_sound_played"]:
            play_sound("gameover")
            g["end_sound_played"] = True

    # 儲存最高分
    if g["score"] > best_score:
        best_score = g["score"]
        save_best(best_score)


# -------------------- 開始畫面 --------------------

def draw_menu():
    screen.fill((5, 8, 28))

    for i in range(65):
        x = (i * 137) % WIDTH

        y = (
            i * 83
            + pygame.time.get_ticks() // 25
        ) % HEIGHT

        pygame.draw.circle(
            screen,
            (90, 130, 190),
            (x, y),
            1 + (i % 2)
        )

    draw_text(
        screen,
        "COSMIC RIFT",
        TITLE,
        CYAN,
        (WIDTH / 2, 190)
    )

    draw_text(
        screen,
        "宇 宙 裂 隙",
        BIG,
        WHITE,
        (WIDTH / 2, 255)
    )

    draw_text(
        screen,
        "穿越星域，擊退怪物，擊敗宇宙守護者",
        FONT,
        (190, 210, 235),
        (WIDTH / 2, 325)
    )

    draw_text(
        screen,
        "按 ENTER 查看遊戲介紹",
        FONT,
        YELLOW,
        (WIDTH / 2, 425)
    )

    draw_text(
        screen,
        "← → 移動　Space 攻擊　↑ 短按護盾／長按加速",
        SMALL,
        WHITE,
        (WIDTH / 2, 490)
    )

    draw_text(
        screen,
        f"最高分：{best_score}",
        SMALL,
        CYAN,
        (WIDTH / 2, 535)
    )


def draw_intro():
    screen.fill((8, 12, 35))

    draw_text(
        screen,
        "任務簡介",
        BIG,
        CYAN,
        (WIDTH / 2, 95)
    )

    intro_lines = [
        ("任務目標", "穿越星域、躲避怪物與敵方子彈，擊敗宇宙守護者。"),
        ("← →", "控制飛船左右移動。"),
        ("Space", "按住空白鍵可持續無限連射。"),
        ("↑ 短按", "開啟護盾，可以抵擋敵方攻擊並反彈子彈。"),
        ("↑ 長按", "啟動加速爆衝，背景與怪物快速向下。"),
        ("關卡提示", "分數越高，怪物移動越快、射擊越密集、Boss 也會更強。"),
    ]

    y = 145
    for label, description in intro_lines:
        draw_text(
            screen,
            label,
            SMALL,
            YELLOW,
            (155, y)
        )
        draw_text(
            screen,
            description,
            SMALL,
            WHITE,
            (440, y)
        )
        y += 62

    draw_text(
        screen,
        "重要：進入遊戲後請先按一次 R 鍵才能開始射擊",
        SMALL,
        RED,
        (WIDTH / 2, 592)
    )

    draw_text(
        screen,
        "按 ENTER 選擇難度　｜　按 ESC 返回主選單",
        FONT,
        CYAN,
        (WIDTH / 2, 635)
    )


def draw_difficulty():
    screen.fill((8, 12, 35))

    draw_text(
        screen,
        "選擇遊戲難度",
        BIG,
        CYAN,
        (WIDTH / 2, 120)
    )

    buttons = [
        ("easy", "簡易", "怪物較慢、攻擊較少，適合新手"),
        ("medium", "中等", "平衡的怪物速度與攻擊密度"),
        ("hard", "困難", "怪物快速、射擊密集，Boss 更強"),
    ]

    y = 210
    colors = [
        (70, 170, 120),
        (210, 170, 70),
        (180, 70, 90),
    ]

    for index, (key, label, description) in enumerate(buttons):
        rect = pygame.Rect(WIDTH / 2 - 230, y, 460, 100)
        border_color = YELLOW if key == difficulty else colors[index]
        pygame.draw.rect(screen, border_color, rect, 3, border_radius=12)
        pygame.draw.rect(
            screen,
            (20, 25, 55),
            rect.inflate(-6, -6),
            border_radius=10
        )

        draw_text(
            screen,
            f"{index + 1}  {label}",
            FONT,
            border_color,
            (WIDTH / 2, y + 32)
        )

        draw_text(
            screen,
            description,
            SMALL,
            WHITE,
            (WIDTH / 2, y + 68)
        )
        y += 125

    draw_text(
        screen,
        "按 1 / 2 / 3 選擇，按 ENTER 開始　｜　按 ESC 返回介紹",
        SMALL,
        CYAN,
        (WIDTH / 2, 625)
    )


# -------------------- 結束畫面 --------------------

def draw_end(g):
    draw_game(g)

    overlay = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )

    overlay.fill((0, 0, 0, 185))
    screen.blit(overlay, (0, 0))

    if g["victory"]:
        draw_text(
            screen,
            "任務完成！",
            BIG,
            CYAN,
            (WIDTH / 2, 270)
        )

        draw_text(
            screen,
            "你擊敗了宇宙守護者",
            FONT,
            WHITE,
            (WIDTH / 2, 330)
        )

    else:
        draw_text(
            screen,
            "任務失敗",
            BIG,
            RED,
            (WIDTH / 2, 270)
        )

        draw_text(
            screen,
            "飛船失去所有生命值",
            FONT,
            WHITE,
            (WIDTH / 2, 330)
        )

    draw_text(
        screen,
        f"最終分數：{g['score']}",
        FONT,
        YELLOW,
        (WIDTH / 2, 390)
    )

    draw_text(
        screen,
        "按 R 查看任務介紹　｜　按 ESC 回到主選單",
        FONT,
        WHITE,
        (WIDTH / 2, 455)
    )


# -------------------- 主程式 --------------------

running = True

while running:
    dt = clock.tick(FPS)
    now = pygame.time.get_ticks()

    keys = pygame.key.get_pressed()

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN and mode == "difficulty":
            mouse_x, mouse_y = event.pos
            difficulty_buttons = [
                ("easy", pygame.Rect(WIDTH / 2 - 230, 210, 460, 100)),
                ("medium", pygame.Rect(WIDTH / 2 - 230, 335, 460, 100)),
                ("hard", pygame.Rect(WIDTH / 2 - 230, 460, 460, 100)),
            ]

            for key, rect in difficulty_buttons:
                if rect.collidepoint(mouse_x, mouse_y):
                    difficulty = key
                    game = new_game(difficulty)
                    mode = "playing"

        # 按下按鍵
        if event.type == pygame.KEYDOWN:

            if (
                mode == "menu"
                and event.key == pygame.K_RETURN
            ):
                mode = "intro"

            elif mode == "intro":

                if event.key == pygame.K_RETURN:
                    mode = "difficulty"

                elif event.key == pygame.K_ESCAPE:
                    mode = "menu"

            elif mode == "difficulty":

                if event.key == pygame.K_1:
                    difficulty = "easy"

                elif event.key == pygame.K_2:
                    difficulty = "medium"

                elif event.key == pygame.K_3:
                    difficulty = "hard"

                elif event.key == pygame.K_RETURN:
                    game = new_game(difficulty)
                    mode = "playing"

                elif event.key == pygame.K_ESCAPE:
                    mode = "intro"

            elif mode == "playing":

                if event.key == pygame.K_ESCAPE:
                    game["paused"] = not game["paused"]

                elif event.key == pygame.K_SPACE:
                    game["space_held"] = True
                    fire_player(game, force=True)

                elif event.key == pygame.K_UP:
                    game["up_started"] = now
                    game["up_used"] = False

            elif mode == "ended":

                if event.key == pygame.K_r:
                    mode = "intro"

                elif event.key == pygame.K_ESCAPE:
                    mode = "menu"

        if (
            event.type == pygame.KEYUP
            and event.key == pygame.K_SPACE
            and mode == "playing"
        ):
            game["space_held"] = False

        if (
            event.type == pygame.KEYUP
            and event.key == pygame.K_UP
        ):
            if (
                mode == "playing"
                and game["up_started"] is not None
            ):
                duration = now - game["up_started"]
                start_shield_or_dash(game, now, duration)
                game["up_started"] = None

        # 放開上鍵，判斷短按或長按

    # 主選單
    if mode == "menu":
        draw_menu()

    # 遊戲介紹
    elif mode == "intro":
        draw_intro()

    # 難度選擇
    elif mode == "difficulty":
        draw_difficulty()

    # 遊戲進行中
    elif mode == "playing":

        if not game["paused"]:
            update_game(
                game,
                keys,
                now
            )

        draw_game(game)

        # 暫停畫面
        if game["paused"]:
            shade = pygame.Surface(
                (WIDTH, HEIGHT),
                pygame.SRCALPHA
            )

            shade.fill((0, 0, 0, 160))
            screen.blit(shade, (0, 0))

            draw_text(
                screen,
                "暫停中",
                BIG,
                WHITE,
                (WIDTH / 2, HEIGHT / 2)
            )

            draw_text(
                screen,
                "按 ESC 繼續",
                FONT,
                CYAN,
                (WIDTH / 2, HEIGHT / 2 + 55)
            )

        if game["game_over"] or game["victory"]:
            mode = "ended"

    # 結束畫面
    elif mode == "ended":
        draw_end(game)

    pygame.display.flip()


# -------------------- 關閉遊戲 --------------------

if pygame.mixer.get_init():
    pygame.mixer.stop()

pygame.quit()
