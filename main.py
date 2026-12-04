"""Mini Shooter - INSTRUCTOR REFERENCE (Week 10, all three classes).

Arrow keys move, hold SPACE to fire. At 0 HP, press R to restart or ESC to quit.
Written for Arcade 3.x; sticks to API that also exists in Arcade 2.6.
"""
import math
import random
from pathlib import Path
import arcade

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
SCREEN_TITLE = "mini shooter"

PLAYER_IMAGE = ":resources:images/space_shooter/playerShip1_orange.png"
ENEMY_IMAGE = ":resources:images/space_shooter/playerShip2_orange.png"
BULLET_IMAGE = ":resources:images/space_shooter/laserBlue01.png"
ASTEROID_IMAGE = ":resources:images/space_shooter/meteorGrey_big1.png"
POWER_UP_IMAGE = ":resources:images/items/gemBlue.png"
MENU_MUSIC = ":resources:music/1918.mp3"
GAME_MUSIC = ":resources:music/funkyrobot.mp3"
PLAYER_SHOOT_SOUND = ":resources:sounds/laser1.wav"
ENEMY_SHOOT_SOUND = ":resources:sounds/laser2.wav"
BOSS_SHOOT_SOUND = ":resources:sounds/laser3.wav"
PLAYER_HIT_SOUND = ":resources:sounds/hurt1.wav"
ENEMY_HIT_SOUND = ":resources:sounds/hit1.wav"
ENEMY_DEFEAT_SOUND = ":resources:sounds/explosion1.wav"
BOSS_DEFEAT_SOUND = ":resources:sounds/explosion2.wav"
POWER_UP_SOUND = ":resources:sounds/upgrade1.wav"
BOSS_ARRIVAL_SOUND = ":resources:sounds/phaseJump1.wav"
GAME_OVER_SOUND = ":resources:sounds/gameover1.wav"

ENEMY_SPAWN_SECONDS = 1.5
ZIGZAG_ENEMY_SPAWN_SECONDS = 10.0
ZIGZAG_ENEMY_HEALTH = 2
HOVER_ENEMY_SPAWN_SECONDS = 8.0
HOVER_ENEMY_SHOT_SECONDS = 1.5
HOVER_ENEMY_HEALTH = 5
SPREAD_ENEMY_SPAWN_SECONDS = 15.0
SPREAD_ENEMY_SHOT_SECONDS = 2.5
SPREAD_ENEMY_HEALTH = 4
HEAVY_ENEMY_SPAWN_SECONDS = 12.0
HEAVY_ENEMY_HEALTH = 8
HEAVY_ENEMY_SHOT_SECONDS = 1.0
BOSS_SPAWN_SCORE = 5000
BOSS_SCORE_INTERVAL = 5000
BOSSES_TO_WIN = 5
BOSS_HEALTH = 300
BOSS_BONUS_POINTS = 1000
VICTORY_BONUS_POINTS = 5000
BOSS_SHOT_SECONDS = 1.0
BOSS_SPEED = 2.0
BOMB_COOLDOWN_SECONDS = 30.0
BOMB_BOSS_DAMAGE = 100
ENEMY_LASER_SPEED = 5
ASTEROID_SPAWN_MIN_SECONDS = 15
ASTEROID_SPAWN_MAX_SECONDS = 30
POWER_UP_SCORE_INTERVAL = 1000
POWER_UP_DURATION = 5.0
WAVE_SPAWN_REDUCTION = 0.10
MIN_WAVE_SPAWN_FACTOR = 0.8
HEALTH_KIT_SPAWN_SECONDS = 20.0
HEALTH_KIT_HEAL_AMOUNT = 25
EXPLOSION_DURATION = 0.4
MAX_HEALTH = 100
DAMAGE_PER_HIT = 20
BEST_SCORE_FILE = Path(__file__).with_name("mini_shooter_best.txt")


class HUD:
    """Compact in-game status display."""

    def __init__(self):
        self.score_text = arcade.Text(
            "Score: 0", 20, SCREEN_HEIGHT - 30,
            arcade.color.WHITE, 18)
        self.wave_text = arcade.Text(
            "Wave: 1", 20, SCREEN_HEIGHT - 58,
            arcade.color.CYAN, 16)
        self.best_text = arcade.Text(
            "Best: 0", 20, SCREEN_HEIGHT - 86,
            arcade.color.GOLD, 16)
        self.lives_text = arcade.Text(
            "Lives: 3", SCREEN_WIDTH - 20, SCREEN_HEIGHT - 30,
            arcade.color.WHITE, 18, anchor_x="right")
        self.health_label = arcade.Text(
            "Health", SCREEN_WIDTH - 20, SCREEN_HEIGHT - 58,
            arcade.color.WHITE, 16, anchor_x="right")
        self.health = MAX_HEALTH
        self.health_bar_width = 150
        self.health_bar_height = 14
        self.health_bar_right = SCREEN_WIDTH - 20
        self.health_bar_left = self.health_bar_right - self.health_bar_width
        self.health_bar_bottom = SCREEN_HEIGHT - 78
        self.health_bar_top = self.health_bar_bottom + self.health_bar_height

    def update(self, score, wave, best, lives, health):
        self.score_text.text = f"Score: {score}"
        self.wave_text.text = f"Wave: {wave}"
        self.best_text.text = f"Best: {best}"
        self.lives_text.text = f"Lives: {lives}"
        self.health = max(0, min(MAX_HEALTH, health))

    def draw(self):
        self.score_text.draw()
        self.wave_text.draw()
        self.best_text.draw()
        self.lives_text.draw()
        self.health_label.draw()
        arcade.draw_lrbt_rectangle_filled(
            self.health_bar_left, self.health_bar_right,
            self.health_bar_bottom, self.health_bar_top,
            arcade.color.DARK_GRAY)
        health_fraction = self.health / MAX_HEALTH
        if health_fraction > 0:
            if health_fraction > 0.5:
                health_color = arcade.color.GREEN
            elif health_fraction > 0.25:
                health_color = arcade.color.YELLOW
            else:
                health_color = arcade.color.RED
            arcade.draw_lrbt_rectangle_filled(
                self.health_bar_left,
                self.health_bar_left
                + self.health_bar_width * health_fraction,
                self.health_bar_bottom, self.health_bar_top,
                health_color)
        arcade.draw_lrbt_rectangle_outline(
            self.health_bar_left, self.health_bar_right,
            self.health_bar_bottom, self.health_bar_top,
            arcade.color.WHITE, 2)


class Player(arcade.Sprite):
    """The ship the player controls."""

    def __init__(self):
        super().__init__(PLAYER_IMAGE, scale=0.5)
        self.center_x = SCREEN_WIDTH / 2
        self.center_y = 60
        self.speed = 5
        self.health = MAX_HEALTH
        self.fire_cooldown = 0.25      # seconds between shots
        self.time_since_shot = 0.0
        self.power_up_active = False
        self.invulnerable_timer = 0.0

    @property
    def movement_speed(self):
        return self.speed * (1.1 if self.power_up_active else 1)

    def set_power_up_active(self, active):
        if self.power_up_active == active:
            return
        self.power_up_active = active
        if self.change_x:
            direction = 1 if self.change_x > 0 else -1
            self.change_x = direction * self.movement_speed

    def update(self, delta_time: float = 1 / 60):
        self.invulnerable_timer = max(0.0, self.invulnerable_timer - delta_time)
        super().update()               # Sprite moves us by change_x / change_y
        if self.left < 0:
            self.left = 0
        if self.right > SCREEN_WIDTH:
            self.right = SCREEN_WIDTH

    def take_damage(self, amount):
        if self.invulnerable_timer > 0:
            return False
        self.health = max(0, self.health - amount)
        if self.health == 0:
            self.invulnerable_timer = 2.0
        else:
            self.invulnerable_timer = 0.75
        return True

    def heal(self, amount):
        self.health = min(MAX_HEALTH, self.health + amount)

    # ---- Thursday (remote): firing ----
    def recharge(self, delta_time):
        self.time_since_shot += delta_time

    def shoot(self):
        """Return a new Bullet, or None if the gun is still cooling down."""
        cooldown = self.fire_cooldown * (0.9 if self.power_up_active else 1)
        if self.time_since_shot < cooldown:
            return None
        self.time_since_shot = 0.0
        return Bullet(self.center_x, self.top)


class Enemy(arcade.Sprite):
    """Dives from the top of the screen, drifting toward the player."""

    def __init__(self, target):
        super().__init__(ENEMY_IMAGE, scale=0.4)
        self.target = target
        self.speed = random.uniform(1.5, 3.0)
        self.center_x = random.randint(40, SCREEN_WIDTH - 40)
        self.center_y = SCREEN_HEIGHT + 40
        self.angle = 180               # nose points down

    def update(self, delta_time: float = 1 / 60):
        self.change_y = -self.speed
        if self.center_x < self.target.center_x:
            self.change_x = 1
        elif self.center_x > self.target.center_x:
            self.change_x = -1
        else:
            self.change_x = 0
        super().update()               # parent's update does the moving
        if self.top < 0:               # off the bottom: gone
            self.remove_from_sprite_lists()


class ZigzagEnemy(arcade.Sprite):
    """A two-hit enemy that weaves side to side while descending."""

    def __init__(self):
        super().__init__(":resources:images/space_shooter/playerShip1_blue.png",
                         scale=0.45)
        self.center_x = random.randint(50, SCREEN_WIDTH - 50)
        self.center_y = SCREEN_HEIGHT + self.height
        self.angle = 180
        self.health = ZIGZAG_ENEMY_HEALTH
        self.elapsed = random.uniform(0, 6)

    def update(self, delta_time: float = 1 / 60):
        self.elapsed += delta_time
        self.change_x = math.sin(self.elapsed * 3) * 3
        self.change_y = -2.5
        super().update()
        self.left = max(0, self.left)
        self.right = min(SCREEN_WIDTH, self.right)
        if self.top < 0:
            self.remove_from_sprite_lists()


class HoverEnemy(arcade.Sprite):
    """A tougher enemy that patrols near the top and fires at the player."""

    def __init__(self):
        super().__init__(":resources:images/space_shooter/playerShip3_orange.png",
                         scale=0.5)
        self.center_x = random.randint(60, SCREEN_WIDTH - 60)
        self.center_y = SCREEN_HEIGHT - 70
        self.angle = 180
        self.health = HOVER_ENEMY_HEALTH
        self.change_x = random.choice((-2.5, 2.5))
        self.shot_timer = 0.0

    def update(self, delta_time: float = 1 / 60):
        super().update()
        if self.left <= 0 or self.right >= SCREEN_WIDTH:
            self.change_x *= -1
            self.left = max(0, self.left)
            self.right = min(SCREEN_WIDTH, self.right)
        self.shot_timer += delta_time

    def shoot(self, target):
        if self.shot_timer < HOVER_ENEMY_SHOT_SECONDS:
            return None
        self.shot_timer = 0.0
        return EnemyLaser(self.center_x, self.bottom)


class SpreadEnemy(arcade.Sprite):
    """A strafing enemy that fires one aimed laser at a time."""

    def __init__(self):
        super().__init__(":resources:images/space_shooter/playerShip1_blue.png",
                         scale=0.5)
        self.center_x = random.randint(60, SCREEN_WIDTH - 60)
        self.center_y = SCREEN_HEIGHT - 70
        self.angle = 180
        self.health = SPREAD_ENEMY_HEALTH
        self.change_x = random.choice((-2.5, 2.5))
        self.shot_timer = 0.0

    def update(self, delta_time: float = 1 / 60):
        super().update()
        if self.left <= 0 or self.right >= SCREEN_WIDTH:
            self.change_x *= -1
            self.left = max(0, self.left)
            self.right = min(SCREEN_WIDTH, self.right)
        self.shot_timer += delta_time

    def shoot(self, target):
        if self.shot_timer < SPREAD_ENEMY_SHOT_SECONDS:
            return None
        self.shot_timer = 0.0
        return EnemyLaser(self.center_x, self.bottom)


class HeavyEnemy(arcade.Sprite):
    """A large enemy that tracks the player and fires red lasers."""

    def __init__(self):
        super().__init__(":resources:images/space_shooter/playerShip2_orange.png",
                         scale=0.8)
        self.center_x = random.randint(80, SCREEN_WIDTH - 80)
        self.center_y = SCREEN_HEIGHT - 90
        self.angle = 180
        self.health = HEAVY_ENEMY_HEALTH
        self.shot_timer = 0.0

    def update(self, delta_time: float = 1 / 60):
        self.shot_timer += delta_time

    def follow_player(self, target):
        self.change_x = max(-1.5, min(1.5, (target.center_x - self.center_x) * 0.02))
        super().update()
        self.left = max(0, self.left)
        self.right = min(SCREEN_WIDTH, self.right)

    def shoot(self, target):
        if self.shot_timer < HEAVY_ENEMY_SHOT_SECONDS:
            return None
        self.shot_timer = 0.0
        return EnemyLaser(self.center_x, self.bottom)


class Boss(arcade.Sprite):
    """A durable enemy that follows the player's horizontal position."""

    def __init__(self):
        super().__init__(":resources:images/space_shooter/playerShip3_orange.png",
                         scale=1.2)
        self.center_x = SCREEN_WIDTH / 2
        self.center_y = SCREEN_HEIGHT - 90
        self.target_x = self.center_x
        self.angle = 180
        self.health = BOSS_HEALTH
        self.shot_timer = 0.0

    def update(self, delta_time: float = 1 / 60):
        self.change_x = max(-BOSS_SPEED, min(
            BOSS_SPEED, (self.target_x - self.center_x) * 0.03))
        super().update()
        self.left = max(0, self.left)
        self.right = min(SCREEN_WIDTH, self.right)
        self.shot_timer += delta_time

    def follow_and_shoot(self, target):
        self.target_x = target.center_x
        if self.shot_timer < BOSS_SHOT_SECONDS:
            return None
        self.shot_timer = 0.0
        return EnemyLaser(self.center_x, self.bottom)


class Asteroid(arcade.Sprite):
    """An indestructible rock that drifts down through the playfield."""

    def __init__(self):
        super().__init__(ASTEROID_IMAGE, scale=0.6)
        self.center_x = random.randint(40, SCREEN_WIDTH - 40)
        self.center_y = SCREEN_HEIGHT + self.height
        self.speed = random.uniform(2.0, 3.5)
        self.change_angle = random.uniform(-2.0, 2.0)

    def update(self, delta_time: float = 1 / 60):
        self.change_y = -self.speed
        super().update()
        if self.top < 0:
            self.remove_from_sprite_lists()


class PowerUp(arcade.Sprite):
    """A collectible that falls from the top of the screen."""

    def __init__(self):
        super().__init__(POWER_UP_IMAGE, scale=0.6)
        self.center_x = random.randint(40, SCREEN_WIDTH - 40)
        self.center_y = SCREEN_HEIGHT + self.height
        self.speed = 1.5

    def update(self, delta_time: float = 1 / 60):
        self.change_y = -self.speed
        super().update()
        if self.top < 0:
            self.remove_from_sprite_lists()


class HealthKit(arcade.SpriteSolidColor):
    """A falling first-aid kit that restores player health."""

    def __init__(self):
        super().__init__(30, 30, color=arcade.color.GREEN)
        self.center_x = random.randint(40, SCREEN_WIDTH - 40)
        self.center_y = SCREEN_HEIGHT + self.height
        self.speed = 2.0

    def update(self, delta_time: float = 1 / 60):
        self.center_y -= self.speed
        if self.top < 0:
            self.remove_from_sprite_lists()


class Bullet(arcade.Sprite):
    """Flies straight up; disappears off the top of the screen."""

    def __init__(self, x, y):
        super().__init__(BULLET_IMAGE, scale=0.8)
        self.center_x = x
        self.bottom = y
        self.angle = 90
        self.change_x = 0
        self.change_y = 8

    def update(self, delta_time: float = 1 / 60):
        super().update()
        if self.bottom > SCREEN_HEIGHT:
            self.remove_from_sprite_lists()


class EnemyLaser(arcade.Sprite):
    """A red projectile that travels straight down."""

    def __init__(self, x, y):
        super().__init__(":resources:images/space_shooter/laserRed01.png")
        self.center_x = x
        self.center_y = y
        self.change_x = 0
        self.change_y = -ENEMY_LASER_SPEED
        self.angle = 180

    def update(self, delta_time: float = 1 / 60):
        super().update()
        if (self.top < 0 or self.bottom > SCREEN_HEIGHT
                or self.right < 0 or self.left > SCREEN_WIDTH):
            self.remove_from_sprite_lists()


class MiniShooter(arcade.Window):

    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        self.background_color = arcade.color.BLACK
        self.player = None
        self.player_list = None
        self.enemy_list = None
        self.zigzag_enemy_list = None
        self.hover_enemy_list = None
        self.spread_enemy_list = None
        self.heavy_enemy_list = None
        self.boss_list = None
        self.asteroid_list = None
        self.power_up_list = None
        self.health_kit_list = None
        self.bullet_list = None
        self.enemy_laser_list = None
        self.spawn_timer = 0.0
        self.zigzag_enemy_spawn_timer = 0.0
        self.hover_enemy_spawn_timer = 0.0
        self.spread_enemy_spawn_timer = 0.0
        self.heavy_enemy_spawn_timer = 0.0
        self.boss_spawned = False
        self.bosses_defeated = 0
        self.next_boss_score = BOSS_SPAWN_SCORE
        self.announcement_text = ""
        self.announcement_timer = 0.0
        self.asteroid_spawn_timer = 0.0
        self.asteroid_spawn_interval = random.uniform(
            ASTEROID_SPAWN_MIN_SECONDS, ASTEROID_SPAWN_MAX_SECONDS)
        self.next_power_up_score = POWER_UP_SCORE_INTERVAL
        self.power_up_timer = 0.0
        self.health_kit_spawn_timer = 0.0
        self.bomb_cooldown_remaining = 0.0
        self.score = 0
        self.best = self.load_best_score()
        self.firing = False
        self.game_state = "menu"
        self.level = 1
        self.victory = False
        self.menu_selection = 0
        self.menu_options = ("START GAME", "CONTROLS", "QUIT")
        self.victory_title_text = arcade.Text(
            "VICTORY!", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 65,
            arcade.color.YELLOW, 48, anchor_x="center")
        self.victory_bonus_text = arcade.Text(
            f"Wave 5 complete! +{VICTORY_BONUS_POINTS} bonus points",
            SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 5,
            arcade.color.WHITE, 22, anchor_x="center")
        self.victory_score_text = arcade.Text(
            "Final Score: 0", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 35,
            arcade.color.GOLD, 22, anchor_x="center")
        self.victory_controls_text = arcade.Text(
            "C: Keep Playing   M: Main Menu   R: Restart",
            SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 75,
            arcade.color.WHITE, 18, anchor_x="center")
        self.victory_keep_text = arcade.Text(
            "KEEP PLAYING", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 113,
            arcade.color.WHITE, 18, anchor_x="center")
        self.victory_menu_text = arcade.Text(
            "MAIN MENU", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 168,
            arcade.color.WHITE, 18, anchor_x="center")
        self.menu_music = arcade.load_sound(MENU_MUSIC)
        self.menu_music_player = None
        self.game_music = arcade.load_sound(GAME_MUSIC)
        self.game_music_player = None
        self.player_shoot_sound = arcade.load_sound(PLAYER_SHOOT_SOUND)
        self.enemy_shoot_sound = arcade.load_sound(ENEMY_SHOOT_SOUND)
        self.boss_shoot_sound = arcade.load_sound(BOSS_SHOOT_SOUND)
        self.player_hit_sound = arcade.load_sound(PLAYER_HIT_SOUND)
        self.enemy_hit_sound = arcade.load_sound(ENEMY_HIT_SOUND)
        self.enemy_defeat_sound = arcade.load_sound(ENEMY_DEFEAT_SOUND)
        self.boss_defeat_sound = arcade.load_sound(BOSS_DEFEAT_SOUND)
        self.power_up_sound = arcade.load_sound(POWER_UP_SOUND)
        self.boss_arrival_sound = arcade.load_sound(BOSS_ARRIVAL_SOUND)
        self.game_over_sound = arcade.load_sound(GAME_OVER_SOUND)

    def stop_menu_music(self):
        if self.menu_music_player is not None:
            arcade.stop_sound(self.menu_music_player)
            self.menu_music_player = None

    def stop_game_music(self):
        if self.game_music_player is not None:
            arcade.stop_sound(self.game_music_player)
            self.game_music_player = None

    def play_menu_music(self):
        if self.menu_music_player is None:
            self.menu_music_player = arcade.play_sound(
                self.menu_music, volume=0.35, loop=True
            )

    def play_game_music(self):
        if self.game_music_player is None:
            self.game_music_player = arcade.play_sound(
                self.game_music, volume=0.5, loop=True
            )

    def load_best_score(self):
        try:
            return max(0, int(BEST_SCORE_FILE.read_text(encoding="utf-8").strip()))
        except (FileNotFoundError, OSError, ValueError):
            return 0

    def save_best_score(self):
        try:
            BEST_SCORE_FILE.write_text(str(self.best), encoding="utf-8")
        except OSError:
            pass

    def lose_life(self):
        self.lives -= 1
        if self.lives > 0:
            self.player.health = MAX_HEALTH
            self.player.center_x = SCREEN_WIDTH / 2
            self.player.center_y = 60
            self.player.change_x = 0
            self.player.invulnerable_timer = 2.0
            for laser in list(self.enemy_laser_list):
                laser.remove_from_sprite_lists()
            self.announcement_text = (
                f"LIFE LOST! {self.lives} LIVES LEFT"
            )
            self.announcement_timer = 3.0
        else:
            self.game_over = True
            self.firing = False
            self.player.change_x = 0
            arcade.play_sound(self.game_over_sound, volume=0.7)

    def setup(self):
        self.stop_menu_music()
        self.stop_game_music()
        self.player = Player()
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player)
        self.enemy_list = arcade.SpriteList()
        self.zigzag_enemy_list = arcade.SpriteList()
        self.hover_enemy_list = arcade.SpriteList()
        self.spread_enemy_list = arcade.SpriteList()
        self.heavy_enemy_list = arcade.SpriteList()
        self.boss_list = arcade.SpriteList()
        self.asteroid_list = arcade.SpriteList()
        self.power_up_list = arcade.SpriteList()
        self.health_kit_list = arcade.SpriteList()
        self.bullet_list = arcade.SpriteList()
        self.enemy_laser_list = arcade.SpriteList()
        self.spawn_timer = 0.0
        self.zigzag_enemy_spawn_timer = 0.0
        self.hover_enemy_spawn_timer = 0.0
        self.spread_enemy_spawn_timer = 0.0
        self.heavy_enemy_spawn_timer = 0.0
        self.boss_spawned = False
        self.bosses_defeated = 0
        self.next_boss_score = BOSS_SPAWN_SCORE
        self.announcement_text = ""
        self.announcement_timer = 0.0
        self.asteroid_spawn_timer = 0.0
        self.asteroid_spawn_interval = random.uniform(
            ASTEROID_SPAWN_MIN_SECONDS, ASTEROID_SPAWN_MAX_SECONDS)
        self.next_power_up_score = POWER_UP_SCORE_INTERVAL
        self.power_up_timer = 0.0
        self.health_kit_spawn_timer = 0.0
        self.bomb_cooldown_remaining = 0.0
        self.score = 0
        self.firing = False
        self.game_over = False
        self.victory = False
        self.paused = False
        self.game_state = "playing"
        self.explosions = []
        self.wave = 1
        self.level = 1
        self.lives = 3
        self.hud = HUD()

    def on_draw(self):
        self.clear()
        if self.game_state == "menu":
            self.draw_menu_overlay("MINI SHOOTER", (
                (SCREEN_HEIGHT / 2 - 20, "START GAME"),
                (SCREEN_HEIGHT / 2 - 80, "CONTROLS"),
                (SCREEN_HEIGHT / 2 - 140, "QUIT"),
            ))
            return
        if self.game_state == "controls":
            self.draw_controls_screen()
            return

        self.enemy_list.draw()
        self.zigzag_enemy_list.draw()
        self.hover_enemy_list.draw()
        self.spread_enemy_list.draw()
        self.heavy_enemy_list.draw()
        self.boss_list.draw()
        self.asteroid_list.draw()
        self.power_up_list.draw()
        self.health_kit_list.draw()
        for health_kit in self.health_kit_list:
            arcade.draw_lrbt_rectangle_filled(
                health_kit.center_x - 3, health_kit.center_x + 3,
                health_kit.center_y - 10, health_kit.center_y + 10,
                arcade.color.WHITE)
            arcade.draw_lrbt_rectangle_filled(
                health_kit.center_x - 10, health_kit.center_x + 10,
                health_kit.center_y - 3, health_kit.center_y + 3,
                arcade.color.WHITE)
        self.bullet_list.draw()
        self.enemy_laser_list.draw()
        self.player_list.draw()
        for x, y, elapsed in self.explosions:
            progress = elapsed / EXPLOSION_DURATION
            alpha = int(255 * (1 - progress))
            radius = 8 + 30 * progress
            arcade.draw_circle_filled(x, y, radius, (255, 80, 0, alpha))
            arcade.draw_circle_filled(x, y, radius * 0.6,
                                      (255, 210, 30, alpha))
            arcade.draw_circle_filled(x, y, radius * 0.25,
                                      (255, 255, 220, alpha))
        self.hud.draw()
        bomb_status = (
            "Bomb: READY" if self.bomb_cooldown_remaining <= 0
            else f"Bomb: {math.ceil(self.bomb_cooldown_remaining)}s"
        )
        arcade.draw_text(bomb_status, 20, 72, arcade.color.WHITE, 16)
        if self.boss_list:
            boss = next(iter(self.boss_list))
            self.draw_boss_health_bar(boss)
        if self.announcement_timer > 0:
            arcade.draw_text(
                self.announcement_text,
                SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 110,
                arcade.color.YELLOW, 28, anchor_x="center")
        if self.victory:
            arcade.draw_lrbt_rectangle_filled(
                0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 210))
            self.victory_title_text.draw()
            self.victory_bonus_text.draw()
            self.victory_score_text.draw()
            self.victory_controls_text.draw()
            for button_bottom, label in (
                    (SCREEN_HEIGHT / 2 - 125, "KEEP PLAYING"),
                    (SCREEN_HEIGHT / 2 - 180, "MAIN MENU")):
                button_left = SCREEN_WIDTH / 2 - 120
                button_right = SCREEN_WIDTH / 2 + 120
                button_top = button_bottom + 42
                arcade.draw_lrbt_rectangle_filled(
                    button_left, button_right, button_bottom, button_top,
                    arcade.color.DARK_BLUE)
                arcade.draw_lrbt_rectangle_outline(
                    button_left, button_right, button_bottom, button_top,
                    arcade.color.WHITE, 2)
                if label == "KEEP PLAYING":
                    self.victory_keep_text.draw()
                else:
                    self.victory_menu_text.draw()
        elif self.game_over:
            arcade.draw_text("GAME OVER", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 40,
                             arcade.color.ORANGE_RED, 36, anchor_x="center")
            arcade.draw_text("R: Restart     ESC: Leave Game",
                             SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 10,
                             arcade.color.WHITE, 22, anchor_x="center")
        elif self.paused:
            self.draw_menu_overlay("PAUSED", (
                (SCREEN_HEIGHT / 2 + 5, "RESUME"),
                (SCREEN_HEIGHT / 2 - 55, "RESTART"),
                (SCREEN_HEIGHT / 2 - 115, "MAIN MENU"),
            ))

    def draw_boss_health_bar(self, boss):
        bar_width = 300
        bar_height = 18
        left = (SCREEN_WIDTH - bar_width) / 2
        bottom = SCREEN_HEIGHT - 90
        health_fraction = max(0, boss.health) / BOSS_HEALTH

        arcade.draw_text(
            f"BOSS  {max(0, boss.health)}/{BOSS_HEALTH}",
            SCREEN_WIDTH / 2, bottom + bar_height + 8,
            arcade.color.WHITE, 16, anchor_x="center")
        arcade.draw_lrbt_rectangle_filled(
            left, left + bar_width, bottom, bottom + bar_height,
            arcade.color.DARK_GRAY)
        if health_fraction > 0:
            arcade.draw_lrbt_rectangle_filled(
                left, left + bar_width * health_fraction, bottom,
                bottom + bar_height, arcade.color.RED)
        arcade.draw_lrbt_rectangle_outline(
            left, left + bar_width, bottom, bottom + bar_height,
            arcade.color.WHITE, 2)

    def draw_menu_overlay(self, title, buttons):
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 190))
        panel_left = SCREEN_WIDTH / 2 - 190
        panel_right = SCREEN_WIDTH / 2 + 190
        panel_bottom = SCREEN_HEIGHT / 2 - 155
        panel_top = SCREEN_HEIGHT / 2 + 115
        arcade.draw_lrbt_rectangle_filled(
            panel_left, panel_right, panel_bottom, panel_top,
            (25, 35, 55, 255))
        arcade.draw_lrbt_rectangle_outline(
            panel_left, panel_right, panel_bottom, panel_top,
            arcade.color.WHITE, 2)
        arcade.draw_text(title, SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 75,
                         arcade.color.YELLOW, 30, anchor_x="center")
        for button_bottom, label in buttons:
            button_left = SCREEN_WIDTH / 2 - 120
            button_right = SCREEN_WIDTH / 2 + 120
            button_top = button_bottom + 42
            arcade.draw_lrbt_rectangle_filled(
                button_left, button_right, button_bottom, button_top,
                arcade.color.DARK_BLUE)
            arcade.draw_lrbt_rectangle_outline(
                button_left, button_right, button_bottom, button_top,
                arcade.color.WHITE, 2)
            is_selected = (
                self.game_state == "menu"
                and self.menu_selection
                == self.menu_options.index(label)
            )
            display_label = f"> {label} <" if is_selected else label
            arcade.draw_text(
                display_label, SCREEN_WIDTH / 2, button_bottom + 12,
                arcade.color.GOLD if is_selected else arcade.color.WHITE,
                18, anchor_x="center")

    def draw_controls_screen(self):
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, arcade.color.BLACK)
        arcade.draw_lrbt_rectangle_filled(
            SCREEN_WIDTH / 2 - 230, SCREEN_WIDTH / 2 + 230,
            SCREEN_HEIGHT / 2 - 210, SCREEN_HEIGHT / 2 + 220,
            (25, 35, 55, 255))
        arcade.draw_lrbt_rectangle_outline(
            SCREEN_WIDTH / 2 - 230, SCREEN_WIDTH / 2 + 230,
            SCREEN_HEIGHT / 2 - 210, SCREEN_HEIGHT / 2 + 220,
            arcade.color.WHITE, 2)
        arcade.draw_text(
            "CONTROLS", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 175,
            arcade.color.YELLOW, 30, anchor_x="center")
        arcade.draw_text(
            "LEFT / RIGHT or A / D: Move\n"
            "SPACE: Shoot\n"
            "B: Use bomb\n"
            "P: Pause or resume\n"
            "R: Restart\n"
            "ESC: Return or quit",
            SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 105,
            arcade.color.WHITE, 20,
            width=420, anchor_x="center", multiline=True,
            align="center")
        button_bottom = SCREEN_HEIGHT / 2 - 175
        arcade.draw_lrbt_rectangle_filled(
            SCREEN_WIDTH / 2 - 120, SCREEN_WIDTH / 2 + 120,
            button_bottom, button_bottom + 42,
            arcade.color.DARK_BLUE)
        arcade.draw_lrbt_rectangle_outline(
            SCREEN_WIDTH / 2 - 120, SCREEN_WIDTH / 2 + 120,
            button_bottom, button_bottom + 42,
            arcade.color.WHITE, 2)
        arcade.draw_text(
            "BACK", SCREEN_WIDTH / 2, button_bottom + 12,
            arcade.color.WHITE, 18, anchor_x="center")

    def defeat_enemy(self, enemy):
        self.explosions.append([enemy.center_x, enemy.center_y, 0.0])
        enemy.remove_from_sprite_lists()
        if isinstance(enemy, Boss):
            arcade.play_sound(self.boss_defeat_sound, volume=0.8)
            self.score += BOSS_BONUS_POINTS
            self.bosses_defeated += 1
            if self.bosses_defeated >= BOSSES_TO_WIN:
                self.wave = BOSSES_TO_WIN
                self.score += VICTORY_BONUS_POINTS
                self.victory = True
                self.game_over = False
                self.firing = False
                self.player.change_x = 0
                self.announcement_timer = 0
                self.announcement_text = (
                    f"VICTORY! +{VICTORY_BONUS_POINTS} BONUS POINTS"
                )
                self.victory_score_text.text = f"Final Score: {self.score}"
                if self.score > self.best:
                    self.best = self.score
                    self.save_best_score()
                self.hud.update(
                    self.score, self.wave, self.best, self.lives,
                    self.player.health,
                )
            else:
                self.boss_spawned = False
                self.wave = self.bosses_defeated + 1
                self.announcement_text = f"WAVE {self.wave} STARTED!"
                self.announcement_timer = 3.0
        else:
            arcade.play_sound(self.enemy_defeat_sound, volume=0.45)
        if isinstance(enemy, HeavyEnemy):
            self.score += 100
        elif isinstance(enemy, ZigzagEnemy):
            self.score += 25
        elif isinstance(enemy, SpreadEnemy):
            self.score += 40
        elif isinstance(enemy, HoverEnemy):
            self.score += 50
        elif not isinstance(enemy, Boss):
            self.score += 10

    def use_bomb(self):
        if self.bomb_cooldown_remaining > 0:
            return False

        self.bomb_cooldown_remaining = BOMB_COOLDOWN_SECONDS
        for enemy_list in (
                self.enemy_list, self.zigzag_enemy_list, self.hover_enemy_list,
                self.spread_enemy_list, self.heavy_enemy_list):
            for enemy in list(enemy_list):
                self.defeat_enemy(enemy)

        for boss in list(self.boss_list):
            boss.health -= BOMB_BOSS_DAMAGE
            if boss.health <= 0:
                self.defeat_enemy(boss)
            else:
                self.explosions.append([boss.center_x, boss.center_y, 0.0])

        for laser in list(self.enemy_laser_list):
            laser.remove_from_sprite_lists()
        return True

    def on_update(self, delta_time):
        if self.game_state == "menu":
            self.stop_game_music()
            self.play_menu_music()
            return

        if (self.game_state != "playing" or self.game_over
                or self.victory or self.paused):
            self.stop_game_music()
            return

        self.stop_menu_music()
        self.play_game_music()

        if self.score >= 20:
            self.level = 2
        else:
            self.level = 1
        self.announcement_timer = max(
            0, self.announcement_timer - delta_time)
        wave_spawn_factor = max(
            MIN_WAVE_SPAWN_FACTOR,
            1.0 - (self.wave - 1) * WAVE_SPAWN_REDUCTION,
        )
        self.bomb_cooldown_remaining = max(
            0, self.bomb_cooldown_remaining - delta_time)
        self.spawn_timer += delta_time
        if self.spawn_timer >= ENEMY_SPAWN_SECONDS * wave_spawn_factor:
            self.spawn_timer = 0.0
            self.enemy_list.append(Enemy(self.player))

        self.zigzag_enemy_spawn_timer += delta_time
        if (self.zigzag_enemy_spawn_timer
                >= ZIGZAG_ENEMY_SPAWN_SECONDS * wave_spawn_factor):
            self.zigzag_enemy_spawn_timer = 0.0
            self.zigzag_enemy_list.append(ZigzagEnemy())

        self.hover_enemy_spawn_timer += delta_time
        if (self.hover_enemy_spawn_timer
                >= HOVER_ENEMY_SPAWN_SECONDS * wave_spawn_factor):
            self.hover_enemy_spawn_timer = 0.0
            self.hover_enemy_list.append(HoverEnemy())

        self.spread_enemy_spawn_timer += delta_time
        if (self.spread_enemy_spawn_timer
                >= SPREAD_ENEMY_SPAWN_SECONDS * wave_spawn_factor):
            self.spread_enemy_spawn_timer = 0.0
            self.spread_enemy_list.append(SpreadEnemy())

        self.heavy_enemy_spawn_timer += delta_time
        if (self.heavy_enemy_spawn_timer
                >= HEAVY_ENEMY_SPAWN_SECONDS * wave_spawn_factor):
            self.heavy_enemy_spawn_timer = 0.0
            self.heavy_enemy_list.append(HeavyEnemy())

        if (self.bosses_defeated < BOSSES_TO_WIN
                and self.score >= self.next_boss_score
                and not self.boss_spawned):
            self.boss_list.append(Boss())
            self.boss_spawned = True
            self.announcement_text = (
                f"BOSS {self.bosses_defeated + 1} INCOMING!"
            )
            self.announcement_timer = 3.0
            self.next_boss_score += BOSS_SCORE_INTERVAL
            arcade.play_sound(self.boss_arrival_sound, volume=0.8)

        self.asteroid_spawn_timer += delta_time
        if (self.asteroid_spawn_timer
                >= self.asteroid_spawn_interval * wave_spawn_factor):
            self.asteroid_spawn_timer = 0.0
            self.asteroid_list.append(Asteroid())
            self.asteroid_spawn_interval = random.uniform(
                ASTEROID_SPAWN_MIN_SECONDS, ASTEROID_SPAWN_MAX_SECONDS)

        if self.power_up_timer > 0:
            self.power_up_timer = max(0, self.power_up_timer - delta_time)
            if self.power_up_timer == 0:
                self.player.set_power_up_active(False)

        self.health_kit_spawn_timer += delta_time
        if self.health_kit_spawn_timer >= HEALTH_KIT_SPAWN_SECONDS:
            self.health_kit_spawn_timer = 0.0
            self.health_kit_list.append(HealthKit())

        self.player.recharge(delta_time)
        if self.firing:
            bullet = self.player.shoot()
            if bullet:
                self.bullet_list.append(bullet)
                arcade.play_sound(self.player_shoot_sound, volume=0.3)

        for hover_enemy in self.hover_enemy_list:
            laser = hover_enemy.shoot(self.player)
            if laser:
                self.enemy_laser_list.append(laser)
                arcade.play_sound(self.enemy_shoot_sound, volume=0.2)
        for spread_enemy in self.spread_enemy_list:
            laser = spread_enemy.shoot(self.player)
            if laser:
                self.enemy_laser_list.append(laser)
                arcade.play_sound(self.enemy_shoot_sound, volume=0.2)
        for heavy_enemy in self.heavy_enemy_list:
            laser = heavy_enemy.shoot(self.player)
            if laser:
                self.enemy_laser_list.append(laser)
                arcade.play_sound(self.enemy_shoot_sound, volume=0.3)
        for boss in self.boss_list:
            laser = boss.follow_and_shoot(self.player)
            if laser:
                self.enemy_laser_list.append(laser)
                arcade.play_sound(self.boss_shoot_sound, volume=0.4)

        self.player_list.update(delta_time)
        self.enemy_list.update()
        self.zigzag_enemy_list.update(delta_time)
        self.hover_enemy_list.update(delta_time)
        self.spread_enemy_list.update(delta_time)
        for heavy_enemy in self.heavy_enemy_list:
            heavy_enemy.update(delta_time)
            heavy_enemy.follow_player(self.player)
        self.boss_list.update(delta_time)
        self.asteroid_list.update()
        self.power_up_list.update()
        self.health_kit_list.update()
        self.bullet_list.update()
        self.enemy_laser_list.update()
        for explosion in self.explosions:
            explosion[2] += delta_time
        self.explosions = [
            explosion for explosion in self.explosions
            if explosion[2] < EXPLOSION_DURATION
        ]

        for enemy in arcade.check_for_collision_with_list(self.player, self.enemy_list):
            enemy.remove_from_sprite_lists()
            self.player.take_damage(DAMAGE_PER_HIT)
            arcade.play_sound(self.player_hit_sound, volume=0.6)
        for enemy in arcade.check_for_collision_with_list(
                self.player, self.zigzag_enemy_list):
            enemy.remove_from_sprite_lists()
            self.player.take_damage(DAMAGE_PER_HIT)
            arcade.play_sound(self.player_hit_sound, volume=0.6)
        for enemy in arcade.check_for_collision_with_list(
                self.player, self.hover_enemy_list):
            enemy.remove_from_sprite_lists()
            self.player.take_damage(DAMAGE_PER_HIT)
            arcade.play_sound(self.player_hit_sound, volume=0.6)
        for enemy in arcade.check_for_collision_with_list(
                self.player, self.spread_enemy_list):
            enemy.remove_from_sprite_lists()
            self.player.take_damage(DAMAGE_PER_HIT)
            arcade.play_sound(self.player_hit_sound, volume=0.6)
        for enemy in arcade.check_for_collision_with_list(
                self.player, self.heavy_enemy_list):
            enemy.remove_from_sprite_lists()
            self.player.take_damage(DAMAGE_PER_HIT)
            arcade.play_sound(self.player_hit_sound, volume=0.6)
        for boss in arcade.check_for_collision_with_list(
                self.player, self.boss_list):
            self.player.take_damage(DAMAGE_PER_HIT)
            self.explosions.append([boss.center_x, boss.center_y, 0.0])
            arcade.play_sound(self.player_hit_sound, volume=0.6)
        for laser in arcade.check_for_collision_with_list(
                self.player, self.enemy_laser_list):
            laser.remove_from_sprite_lists()
            self.player.take_damage(DAMAGE_PER_HIT)
            arcade.play_sound(self.player_hit_sound, volume=0.6)
        for asteroid in arcade.check_for_collision_with_list(
                self.player, self.asteroid_list):
            asteroid.remove_from_sprite_lists()
            self.player.take_damage(DAMAGE_PER_HIT)
            arcade.play_sound(self.player_hit_sound, volume=0.6)
        for power_up in arcade.check_for_collision_with_list(
                self.player, self.power_up_list):
            power_up.remove_from_sprite_lists()
            self.player.set_power_up_active(True)
            self.power_up_timer = POWER_UP_DURATION
            arcade.play_sound(self.power_up_sound, volume=0.6)
        for health_kit in arcade.check_for_collision_with_list(
                self.player, self.health_kit_list):
            health_kit.remove_from_sprite_lists()
            self.player.heal(HEALTH_KIT_HEAL_AMOUNT)
            arcade.play_sound(self.power_up_sound, volume=0.6)
        if self.player.health <= 0:
            self.lose_life()

        for bullet in self.bullet_list:
            if arcade.check_for_collision_with_list(bullet, self.asteroid_list):
                bullet.remove_from_sprite_lists()
                continue

            hits = arcade.check_for_collision_with_list(bullet, self.enemy_list)
            hits += arcade.check_for_collision_with_list(
                bullet, self.zigzag_enemy_list)
            hits += arcade.check_for_collision_with_list(
                bullet, self.hover_enemy_list)
            hits += arcade.check_for_collision_with_list(
                bullet, self.spread_enemy_list)
            hits += arcade.check_for_collision_with_list(
                bullet, self.heavy_enemy_list)
            hits += arcade.check_for_collision_with_list(bullet, self.boss_list)
            if hits:
                bullet.remove_from_sprite_lists()
                arcade.play_sound(self.enemy_hit_sound, volume=0.35)
                for enemy in hits:
                    if isinstance(enemy, (
                            ZigzagEnemy, HoverEnemy, SpreadEnemy, HeavyEnemy,
                            Boss)):
                        enemy.health -= 1
                        if enemy.health <= 0:
                            self.defeat_enemy(enemy)
                    else:
                        self.defeat_enemy(enemy)
        while self.score >= self.next_power_up_score:
            self.power_up_list.append(PowerUp())
            self.next_power_up_score += POWER_UP_SCORE_INTERVAL
        if self.score > self.best:
            self.best = self.score
            self.save_best_score()
        self.hud.update(self.score, self.wave, self.best, self.lives,
                        self.player.health)

    def on_key_press(self, key, modifiers):
        if self.game_state == "menu":
            if key == arcade.key.UP:
                self.menu_selection = (self.menu_selection - 1) % len(
                    self.menu_options)
            elif key == arcade.key.DOWN:
                self.menu_selection = (self.menu_selection + 1) % len(
                    self.menu_options)
            elif key in (arcade.key.ENTER, arcade.key.RETURN):
                choice = self.menu_options[self.menu_selection]
                if choice == "START GAME":
                    self.setup()
                elif choice == "CONTROLS":
                    self.game_state = "controls"
                else:
                    self.close()
            elif key == arcade.key.ESCAPE:
                self.close()
            return
        if self.game_state == "controls":
            if key in (
                    arcade.key.ESCAPE, arcade.key.M,
                    arcade.key.ENTER, arcade.key.RETURN):
                self.game_state = "menu"
            return

        if self.victory:
            if key == arcade.key.C:
                self.victory = False
            elif key == arcade.key.M:
                self.victory = False
                self.firing = False
                self.player.change_x = 0
                self.game_state = "menu"
            elif key == arcade.key.R:
                self.setup()
            elif key == arcade.key.ESCAPE:
                self.close()
            return

        if self.paused:
            if key == arcade.key.P:
                self.paused = False
            elif key == arcade.key.R:
                self.setup()
            elif key == arcade.key.ESCAPE:
                self.paused = False
                self.game_state = "menu"
            return

        if self.game_over:
            if key == arcade.key.R:
                self.setup()
            elif key == arcade.key.ESCAPE:
                self.close()
            return

        if key == arcade.key.P:
            self.paused = True
            self.firing = False
            self.player.change_x = 0
            return

        if key in (arcade.key.LEFT, arcade.key.A):
            self.player.change_x = -self.player.movement_speed
        elif key in (arcade.key.RIGHT, arcade.key.D):
            self.player.change_x = self.player.movement_speed
        elif key == arcade.key.SPACE:
            self.firing = True
        elif key == arcade.key.B:
            self.use_bomb()

    def on_mouse_press(self, x, y, button, modifiers):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return

        if self.victory:
            buttons = (
                (SCREEN_HEIGHT / 2 - 125, "KEEP PLAYING"),
                (SCREEN_HEIGHT / 2 - 180, "MAIN MENU"),
            )
        elif self.game_state == "controls":
            button_bottom = SCREEN_HEIGHT / 2 - 175
            if (SCREEN_WIDTH / 2 - 120 <= x <= SCREEN_WIDTH / 2 + 120
                    and button_bottom <= y <= button_bottom + 42):
                self.game_state = "menu"
            return
        elif self.game_state == "menu":
            buttons = (
                (SCREEN_HEIGHT / 2 - 20, "START GAME"),
                (SCREEN_HEIGHT / 2 - 80, "CONTROLS"),
                (SCREEN_HEIGHT / 2 - 140, "QUIT"),
            )
        elif self.paused:
            buttons = (
                (SCREEN_HEIGHT / 2 + 5, "RESUME"),
                (SCREEN_HEIGHT / 2 - 55, "RESTART"),
                (SCREEN_HEIGHT / 2 - 115, "MAIN MENU"),
            )
        else:
            return

        for button_bottom, label in buttons:
            if (SCREEN_WIDTH / 2 - 120 <= x <= SCREEN_WIDTH / 2 + 120
                    and button_bottom <= y <= button_bottom + 42):
                if label == "START GAME":
                    self.setup()
                elif label == "CONTROLS":
                    self.game_state = "controls"
                elif label == "KEEP PLAYING":
                    self.victory = False
                elif label == "MAIN MENU":
                    self.paused = False
                    self.victory = False
                    self.firing = False
                    self.player.change_x = 0
                    self.game_state = "menu"
                elif label == "RESUME":
                    self.paused = False
                elif label == "RESTART":
                    self.setup()
                elif label == "MAIN MENU":
                    self.paused = False
                    self.game_state = "menu"
                else:
                    self.close()
                return

    def on_key_release(self, key, modifiers):
        if key in (arcade.key.LEFT, arcade.key.RIGHT, arcade.key.A, arcade.key.D):
            self.player.change_x = 0
        elif key == arcade.key.SPACE:
            self.firing = False


def main():
    MiniShooter()
    arcade.run()


if __name__ == "__main__":
    main()