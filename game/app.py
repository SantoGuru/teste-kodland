import random
import math
from pgzero.builtins import Actor, keyboard, mouse, keys
from pygame import Rect
import pgzrun

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
ANIMATION_SPEED = 15
HERO_MOVEMENT_SPEED = 4
PROJECTILE_SPEED = 7
GHOST_BASE_SPEED = 2
DROP_CHANCE = 0.3
PHASE_DURATION = 30
INVULNERABILITY_TIME = 60
SPAWN_INTERVAL = 120
WAVE_SPAWN_COUNT = 3

WIDTH = WINDOW_WIDTH
HEIGHT = WINDOW_HEIGHT

current_game_state = "menu"
audio_enabled = True
player_score = 0
time_survived = 0
active_music = None
animation_counter = 0
spawn_timer = 0


class AnimatedCharacter:    
    def __init__(self, sprite_frames, initial_x, initial_y, scale=1.5):
        self.animation_frames = sprite_frames
        self.current_frame = 0
        self.sprite = Actor(sprite_frames[0])
        self.sprite.pos = (initial_x, initial_y)
        self.sprite.scale = scale
    
    def update_animation(self):
        self.current_frame = (self.current_frame + 1) % len(self.animation_frames)
        self.sprite.image = self.animation_frames[self.current_frame]
    
    def render(self):
        self.sprite.draw()


class WeaponSystem:
    
    WEAPON_TYPES = {
        "pistol": {
            "name": "Pistola",
            "fire_rate": 15,
            "bullet_speed": 7,
            "damage": 1,
            "bullet_count": 1,
            "spread_angle": 0,
            "color": "yellow"
        },
        "shotgun": {
            "name": "Escopeta",
            "fire_rate": 30,
            "bullet_speed": 6,
            "damage": 1,
            "bullet_count": 5,
            "spread_angle": 20,
            "color": "orange"
        },
        "machine_gun": {
            "name": "Metralhadora",
            "fire_rate": 5,
            "bullet_speed": 8,
            "damage": 1,
            "bullet_count": 1,
            "spread_angle": 0,
            "color": "red"
        },
        "laser": {
            "name": "Laser",
            "fire_rate": 8,
            "bullet_speed": 12,
            "damage": 2,
            "bullet_count": 1,
            "spread_angle": 0,
            "color": "cyan"
        }
    }
    
    def __init__(self):
        self.current_weapon = "pistol"
        self.cooldown_counter = 0
    
    def get_current_stats(self):
        return self.WEAPON_TYPES[self.current_weapon]
    
    def can_fire(self):
        return self.cooldown_counter <= 0
    
    def update_cooldown(self):
        if self.cooldown_counter > 0:
            self.cooldown_counter -= 1
    
    def fire(self):
        stats = self.get_current_stats()
        self.cooldown_counter = stats["fire_rate"]
    
    def change_weapon(self, weapon_type):
        if weapon_type in self.WEAPON_TYPES:
            self.current_weapon = weapon_type


class PerkSystem:
    
    PERK_TYPES = {
        "speed": {
            "name": "Velocidade",
            "duration": 300,
            "color": "green"
        },
        "shield": {
            "name": "Escudo",
            "duration": 180,
            "color": "blue"
        },
        "damage": {
            "name": "Dano Extra",
            "duration": 240,
            "color": "purple"
        }
    }
    
    def __init__(self):
        self.active_perks = {}
    
    def add_perk(self, perk_type):
        if perk_type in self.PERK_TYPES:
            self.active_perks[perk_type] = self.PERK_TYPES[perk_type]["duration"]
    
    def update_perks(self):
        expired_perks = []
        for perk_type, duration in self.active_perks.items():
            self.active_perks[perk_type] -= 1
            if self.active_perks[perk_type] <= 0:
                expired_perks.append(perk_type)
        
        for perk in expired_perks:
            del self.active_perks[perk]
    
    def has_perk(self, perk_type):
        return perk_type in self.active_perks
    
    def get_active_perks(self):
        return list(self.active_perks.keys())


class LevelSystem:
    
    def __init__(self):
        self.level = 1
        self.experience = 0
        self.experience_to_next_level = 5
        self.permanent_damage_bonus = 0
        self.permanent_speed_bonus = 0
        self.max_health_bonus = 0
    
    def add_experience(self, amount):
        self.experience += amount
        if self.experience >= self.experience_to_next_level:
            self.level_up()
            return True
        return False
    
    def level_up(self):
        self.experience -= self.experience_to_next_level
        self.level += 1
        self.experience_to_next_level = int(self.experience_to_next_level * 1.3)
    
    def get_experience_progress(self):
        if self.experience_to_next_level <= 0:
            return 0
        return min(1.0, self.experience / self.experience_to_next_level)
    
    def apply_permanent_damage(self):
        self.permanent_damage_bonus += 1
    
    def apply_permanent_speed(self):
        self.permanent_speed_bonus += 0.5
    
    def apply_max_health(self):
        self.max_health_bonus += 1
    
    def get_max_health(self):
        return 3 + self.max_health_bonus
    
    def reset(self):
        self.level = 1
        self.experience = 0
        self.experience_to_next_level = 5
        self.permanent_damage_bonus = 0
        self.permanent_speed_bonus = 0
        self.max_health_bonus = 0


class UpgradeOption:    
    UPGRADE_TYPES = {
        "damage": {
            "name": "Força Brutal",
            "description": "+1 Dano Permanente",
            "color": "red"
        },
        "speed": {
            "name": "Velocidade Suprema",
            "description": "+0.5 Velocidade Permanente",
            "color": "green"
        },
        "weapon_shotgun": {
            "name": "Escopeta",
            "description": "5 projéteis por disparo",
            "color": "orange"
        },
        "weapon_machine_gun": {
            "name": "Metralhadora",
            "description": "Disparo rápido",
            "color": "red"
        },
        "weapon_laser": {
            "name": "Laser",
            "description": "Dano dobrado",
            "color": "cyan"
        },
        "temp_invincible": {
            "name": "Escudo Temporal",
            "description": "3s de invencibilidade",
            "color": "blue"
        },
        "temp_rapid_fire": {
            "name": "Fogo Rápido",
            "description": "4s de disparo ultrarrápido",
            "color": "yellow"
        },
        "heal": {
            "name": "Cura",
            "description": "+1 Vida",
            "color": "pink"
        },
        "max_health": {
            "name": "Vida Máxima",
            "description": "+1 Vida Máxima Permanente",
            "color": "purple"
        }
    }
    
    def __init__(self, upgrade_type):
        self.type = upgrade_type
        self.data = self.UPGRADE_TYPES[upgrade_type]


class UpgradeMenu:    
    def __init__(self):
        self.active = False
        self.options = []
        self.option_rects = []
    
    def show(self, level):
        self.active = True
        self.options = self._generate_options(level)
        
        self.option_rects = []
        card_width = 220
        card_height = 140
        spacing = 30
        start_x = WINDOW_WIDTH // 2 - (card_width * 1.5 + spacing)
        start_y = WINDOW_HEIGHT // 2 - card_height // 2
        
        for i in range(3):
            rect = Rect(
                start_x + i * (card_width + spacing),
                start_y,
                card_width,
                card_height
            )
            self.option_rects.append(rect)
    
    def _generate_options(self, level):
        available = list(UpgradeOption.UPGRADE_TYPES.keys())
        selected = random.sample(available, min(3, len(available)))
        return [UpgradeOption(upgrade_type) for upgrade_type in selected]
    
    def hide(self):
        self.active = False
        self.options = []
        self.option_rects = []
    
    def render(self, screen):
        if not self.active:
            return
        
        for y in range(0, WINDOW_HEIGHT, 2):
            screen.draw.line((0, y), (WINDOW_WIDTH, y), (0, 0, 0))
        
        screen.draw.text(
            f"LEVEL UP!",
            center=(WINDOW_WIDTH // 2, 100),
            fontsize=48,
            color="yellow"
        )
        
        screen.draw.text(
            "Escolha um upgrade:",
            center=(WINDOW_WIDTH // 2, 150),
            fontsize=32,
            color="white"
        )
        
        for i, (option, rect) in enumerate(zip(self.options, self.option_rects)):
            screen.draw.filled_rect(rect, (40, 40, 40))
            
            border_color = option.data["color"]
            screen.draw.rect(rect, border_color)
            inner_rect = Rect(rect.x + 1, rect.y + 1, rect.width - 2, rect.height - 2)
            screen.draw.rect(inner_rect, border_color)
            inner_rect2 = Rect(rect.x + 2, rect.y + 2, rect.width - 4, rect.height - 4)
            screen.draw.rect(inner_rect2, border_color)
            
            screen.draw.text(
                option.data["name"],
                center=(rect.centerx, rect.centery - 30),
                fontsize=24,
                color=option.data["color"]
            )
            
            screen.draw.text(
                option.data["description"],
                center=(rect.centerx, rect.centery + 10),
                fontsize=18,
                color="white"
            )
            
            screen.draw.text(
                f"[{i+1}]",
                center=(rect.centerx, rect.centery + 45),
                fontsize=20,
                color="gray"
            )


class Player(AnimatedCharacter):    
    def __init__(self):
        self.direction_animations = {
            "up": ["hero_up1", "hero_up2"],
            "down": ["hero_down1", "hero_down2"],
            "left": ["hero_left1", "hero_left2"],
            "right": ["hero_right1", "hero_right2"]
        }
        self.current_direction = "down"
        initial_frames = self.direction_animations[self.current_direction]
        super().__init__(initial_frames, WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2, 1.8)
        self.base_speed = HERO_MOVEMENT_SPEED
        self.weapon_system = WeaponSystem()
        self.perk_system = PerkSystem()
        self.level_system = LevelSystem()
        self.lives = 3
        self.max_lives = 3
        self.invulnerable_timer = 0
        self.kill_count = 0
        self.rapid_fire_timer = 0
    
    def get_movement_speed(self):
        speed = self.base_speed + self.level_system.permanent_speed_bonus
        if self.perk_system.has_perk("speed"):
            speed *= 1.5
        return speed
    
    def handle_movement(self):
        is_moving = False
        new_direction = self.current_direction
        movement_speed = self.get_movement_speed()
        
        move_x = 0
        move_y = 0
        
        if keyboard.left or keyboard.a:
            move_x -= 1
            new_direction = "left"
            is_moving = True
        if keyboard.right or keyboard.d:
            move_x += 1
            new_direction = "right"
            is_moving = True
        if keyboard.up or keyboard.w:
            move_y -= 1
            new_direction = "up"
            is_moving = True
        if keyboard.down or keyboard.s:
            move_y += 1
            new_direction = "down"
            is_moving = True
        if move_x != 0 and move_y != 0:
            diagonal_factor = 0.707
            move_x *= diagonal_factor
            move_y *= diagonal_factor
        self.sprite.x += move_x * movement_speed
        self.sprite.y += move_y * movement_speed
        
        if new_direction != self.current_direction:
            self.current_direction = new_direction
            self.animation_frames = self.direction_animations[self.current_direction]
            self.current_frame = 0
            self.sprite.image = self.animation_frames[0]
        
        self.constrain_to_screen()
        return is_moving
    
    def constrain_to_screen(self):
        self.sprite.x = max(30, min(WINDOW_WIDTH - 30, self.sprite.x))
        self.sprite.y = max(30, min(WINDOW_HEIGHT - 30, self.sprite.y))
    
    def reset_position(self):
        self.sprite.pos = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
        self.current_direction = "down"
        self.weapon_system = WeaponSystem()
        self.perk_system = PerkSystem()
        self.level_system = LevelSystem()
        self.lives = 3
        self.max_lives = 3
        self.invulnerable_timer = 0
        self.kill_count = 0
        self.rapid_fire_timer = 0
    
    def take_damage(self):
        if self.invulnerable_timer > 0:
            return False
        
        if self.perk_system.has_perk("shield"):
            return False
        
        self.lives -= 1
        self.invulnerable_timer = INVULNERABILITY_TIME
        return True
    
    def knockback_enemies(self, enemies, knockback_distance=100):
        for enemy in enemies:
            dx = enemy.sprite.x - self.sprite.x
            dy = enemy.sprite.y - self.sprite.y
            distance = math.sqrt(dx * dx + dy * dy)
            
            if distance > 0.1 and distance < 200: 
                push_x = (dx / distance) * knockback_distance
                push_y = (dy / distance) * knockback_distance
                
                enemy.sprite.x += push_x
                enemy.sprite.y += push_y
            elif distance <= 0.1:
                angle = random.uniform(0, 2 * math.pi)
                enemy.sprite.x += math.cos(angle) * knockback_distance
                enemy.sprite.y += math.sin(angle) * knockback_distance
    
    def is_alive(self):
        return self.lives > 0
    
    def is_invulnerable(self):
        return self.invulnerable_timer > 0 or self.perk_system.has_perk("shield")
    
    def heal(self):
        self.lives = min(self.lives + 1, self.max_lives)
    
    def increase_max_health(self):
        self.max_lives += 1
    
    def activate_rapid_fire(self):
        self.rapid_fire_timer = 240
    
    def update_systems(self):
        if self.rapid_fire_timer > 0:
            self.rapid_fire_timer -= 1
            self.weapon_system.cooldown_counter = max(0, self.weapon_system.cooldown_counter - 1)
        
        self.weapon_system.update_cooldown()
        self.perk_system.update_perks()
        if self.invulnerable_timer > 0:
            self.invulnerable_timer -= 1
    
    def get_damage_multiplier(self):
        multiplier = 1 + self.level_system.permanent_damage_bonus
        if self.perk_system.has_perk("damage"):
            multiplier *= 2
        return multiplier


class Enemy(AnimatedCharacter):    
    ENEMY_TYPES = {
        "ghost1": {
            "health": 2,
            "speed": 2.0,
            "shoot_rate": 100,
            "drop_chance": 0.2,
            "scale": 1.8,
            "chase_speed": 1.3
        },
        "ghost2": {
            "health": 3,
            "speed": 1.5,
            "shoot_rate": 80,
            "drop_chance": 0.35,
            "scale": 2.0,
            "chase_speed": 1.1
        },
        "ghost3": {
            "health": 4,
            "speed": 1.0,
            "shoot_rate": 60,
            "drop_chance": 0.5,
            "scale": 2.2,
            "chase_speed": 0.9
        }
    }
    
    def __init__(self, enemy_type=None, is_boss=False, spawn_from_edge=True):
        if enemy_type is None:
            enemy_type = random.choice(['ghost1', 'ghost2', 'ghost3'])
        
        self.enemy_type = enemy_type
        self.is_boss = is_boss
        enemy_stats = self.ENEMY_TYPES[enemy_type]
        
        frames = [enemy_type, enemy_type]
        
        if spawn_from_edge:
            spawn_x, spawn_y = self.get_edge_spawn_position()
        else:
            spawn_x = WINDOW_WIDTH // 2
            spawn_y = 100
        
        scale = enemy_stats["scale"] * (2.5 if is_boss else 1.0)
        super().__init__(frames, spawn_x, spawn_y, scale)
        
        self.max_health = enemy_stats["health"] * (5 if is_boss else 1)
        self.health = self.max_health
        self.base_speed = enemy_stats["speed"] * (0.8 if is_boss else 1.0)
        self.chase_speed = enemy_stats["chase_speed"]
        self.shoot_cooldown = 0
        self.shoot_rate = enemy_stats["shoot_rate"]
        self.drop_chance = enemy_stats["drop_chance"] * (1.5 if is_boss else 1.0)
        self.can_shoot = is_boss
        
        self.velocity_x = 0
        self.velocity_y = 0
    
    def get_edge_spawn_position(self):
        edge = random.choice(['top', 'bottom', 'left', 'right'])
        
        if edge == 'top':
            return (random.randint(50, WINDOW_WIDTH - 50), -30)
        elif edge == 'bottom':
            return (random.randint(50, WINDOW_WIDTH - 50), WINDOW_HEIGHT + 30)
        elif edge == 'left':
            return (-30, random.randint(50, WINDOW_HEIGHT - 50))
        else:
            return (WINDOW_WIDTH + 30, random.randint(50, WINDOW_HEIGHT - 50))
    
    def chase_player(self, player_x, player_y):
        dx = player_x - self.sprite.x
        dy = player_y - self.sprite.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance > 0.1:
            self.velocity_x = (dx / distance) * self.chase_speed
            self.velocity_y = (dy / distance) * self.chase_speed
        else:
            self.velocity_x = 0
            self.velocity_y = 0
    
    def update_position(self, player_x, player_y):
        self.chase_player(player_x, player_y)
        
        self.sprite.x += self.velocity_x
        self.sprite.y += self.velocity_y
        
        self.sprite.x = max(-20, min(WINDOW_WIDTH + 20, self.sprite.x))
        self.sprite.y = max(-20, min(WINDOW_HEIGHT + 20, self.sprite.y))
    
    def can_shoot_now(self):
        return self.can_shoot and self.shoot_cooldown <= 0
    
    def shoot(self, target_x, target_y):
        self.shoot_cooldown = self.shoot_rate
        
        dx = target_x - self.sprite.x
        dy = target_y - self.sprite.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance > 0.1:
            return (dx / distance, dy / distance)
        return (0, -1)
    
    def update_shoot_cooldown(self):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
    
    def take_damage(self, damage):
        self.health -= damage
        return self.health <= 0
    
    def is_on_screen(self):
        margin = 50
        return (-margin < self.sprite.x < WINDOW_WIDTH + margin and
                -margin < self.sprite.y < WINDOW_HEIGHT + margin)


class Bullet:    
    def __init__(self, start_x, start_y, direction_x, direction_y, speed, damage, is_enemy=False):
        self.sprite = Actor('projectile')
        self.sprite.pos = (start_x, start_y)
        self.speed = speed
        self.damage = damage
        self.is_enemy = is_enemy
        
        self.velocity_x = direction_x * speed
        self.velocity_y = direction_y * speed
    
    def update_position(self):
        self.sprite.x += self.velocity_x
        self.sprite.y += self.velocity_y
    
    def is_off_screen(self):
        margin = 100
        return (self.sprite.x < -margin or self.sprite.x > WINDOW_WIDTH + margin or
                self.sprite.y < -margin or self.sprite.y > WINDOW_HEIGHT + margin)
    
    def render(self):
        self.sprite.draw()


class PlayerBullet(Bullet):    
    def __init__(self, start_x, start_y, fire_direction, weapon_stats, angle_offset=0, mouse_target=None):
        if mouse_target:
            dx = mouse_target[0] - start_x
            dy = mouse_target[1] - start_y
            distance = math.sqrt(dx * dx + dy * dy)
            
            if distance > 0:
                direction_x = dx / distance
                direction_y = dy / distance
            else:
                direction_x = 0
                direction_y = -1
            if angle_offset != 0:
                angle = math.atan2(direction_y, direction_x)
                angle += math.radians(angle_offset)
                direction_x = math.cos(angle)
                direction_y = math.sin(angle)
        else:
            direction_angles = {
                "up": -90,
                "down": 90,
                "left": 180,
                "right": 0
            }
            
            base_angle = direction_angles.get(fire_direction, -90)
            total_angle = math.radians(base_angle + angle_offset)
            
            direction_x = math.cos(total_angle)
            direction_y = math.sin(total_angle)
        
        super().__init__(
            start_x, start_y,
            direction_x, direction_y,
            weapon_stats["bullet_speed"],
            weapon_stats["damage"],
            False
        )


class Drop:    
    def __init__(self, x, y, drop_type, variant):
        self.type = drop_type
        self.variant = variant
        self.sprite = Actor('projectile')
        self.sprite.pos = (x, y)
        self.sprite.scale = 0.8
        self.lifetime = 300
    
    def update(self):
        self.lifetime -= 1
    
    def is_expired(self):
        return self.lifetime <= 0
    
    def render(self):
        pulse = 0.8 + 0.2 * math.sin(self.lifetime / 10)
        self.sprite.scale = pulse
        self.sprite.draw()


class PhaseManager:
    def __init__(self):
        self.current_phase = 1
        self.phase_time = 0
        self.boss_active = False
        self.boss_defeated = False
    
    def update(self, delta_time):
        self.phase_time += delta_time
    
    def should_spawn_boss(self):
        return self.phase_time >= PHASE_DURATION and not self.boss_active
    
    def activate_boss(self):
        self.boss_active = True
    
    def defeat_boss(self):
        self.boss_defeated = True
        self.boss_active = False
        self.current_phase += 1
        self.phase_time = 0
    
    def reset(self):
        self.current_phase = 1
        self.phase_time = 0
        self.boss_active = False
        self.boss_defeated = False
    
    def get_time_to_boss(self):
        remaining = max(0, PHASE_DURATION - self.phase_time)
        return int(remaining)


class GameManager:
    
    def __init__(self):
        self.player = Player()
        self.enemies = []
        self.bullets = []
        self.drops = []
        self.phase_manager = PhaseManager()
        self.upgrade_menu = UpgradeMenu()
        self.spawn_timer = 0
        self.paused_for_upgrade = False
        self.reset_game()
    
    def reset_game(self):
        global player_score, time_survived, spawn_timer
        player_score = 0
        time_survived = 0
        spawn_timer = 0
        self.enemies.clear()
        self.bullets.clear()
        self.drops.clear()
        self.player.reset_position()
        self.phase_manager.reset()
        self.spawn_timer = 0
        self.paused_for_upgrade = False
        self.upgrade_menu.hide()
    
    def spawn_enemy_wave(self):
        wave_size = WAVE_SPAWN_COUNT + (self.phase_manager.current_phase - 1)
        for _ in range(wave_size):
            self.enemies.append(Enemy(spawn_from_edge=True))
    
    def spawn_boss(self):
        boss_type = random.choice(['ghost1', 'ghost2', 'ghost3'])
        boss = Enemy(boss_type, is_boss=True, spawn_from_edge=False)
        boss.sprite.pos = (WINDOW_WIDTH // 2, 100)
        self.enemies.append(boss)
        self.phase_manager.activate_boss()
    
    def create_drop(self, x, y, drop_chance):
        if random.random() < (drop_chance * 0.3):
            drop_category = random.choice(["weapon", "perk"])
            
            if drop_category == "weapon":
                weapon_type = random.choice(list(WeaponSystem.WEAPON_TYPES.keys()))
                self.drops.append(Drop(x, y, "weapon", weapon_type))
            else:
                perk_type = random.choice(list(PerkSystem.PERK_TYPES.keys()))
                self.drops.append(Drop(x, y, "perk", perk_type))
    
    def fire_projectile(self, mouse_pos=None):
        if not self.player.weapon_system.can_fire():
            return
        
        weapon_stats = self.player.weapon_system.get_current_stats().copy()
        bullet_count = weapon_stats["bullet_count"]
        spread_angle = weapon_stats.get("spread_angle", 0)
        
        weapon_stats["damage"] = int(weapon_stats["damage"] * self.player.get_damage_multiplier())
        
        if bullet_count == 1:
            bullet = PlayerBullet(
                self.player.sprite.x,
                self.player.sprite.y,
                self.player.current_direction,
                weapon_stats,
                0,
                mouse_pos
            )
            self.bullets.append(bullet)
        else:
            for i in range(bullet_count):
                offset = (i - bullet_count // 2) * spread_angle
                bullet = PlayerBullet(
                    self.player.sprite.x,
                    self.player.sprite.y,
                    self.player.current_direction,
                    weapon_stats,
                    offset,
                    mouse_pos
                )
                self.bullets.append(bullet)
        
        self.player.weapon_system.fire()
        if audio_enabled:
            try:
                sounds.shoot.play()
            except:
                pass 
    
    def enemy_shoot(self, enemy):
        if not enemy.is_on_screen():
            return
        
        direction = enemy.shoot(self.player.sprite.x, self.player.sprite.y)
        bullet = Bullet(
            enemy.sprite.x,
            enemy.sprite.y,
            direction[0],
            direction[1],
            5,
            1,
            True
        )
        self.bullets.append(bullet)
    
    def check_collision_with_enemies(self):
        for enemy in self.enemies:
            if enemy.sprite.colliderect(self.player.sprite):
                if self.player.take_damage():
                    self.player.knockback_enemies(self.enemies)
                    return True
        return False
    
    def apply_upgrade(self, upgrade_index):
        if upgrade_index < 0 or upgrade_index >= len(self.upgrade_menu.options):
            return
        
        option = self.upgrade_menu.options[upgrade_index]
        upgrade_type = option.type
        
        if upgrade_type == "damage":
            self.player.level_system.apply_permanent_damage()
        elif upgrade_type == "speed":
            self.player.level_system.apply_permanent_speed()
        elif upgrade_type == "weapon_shotgun":
            self.player.weapon_system.change_weapon("shotgun")
        elif upgrade_type == "weapon_machine_gun":
            self.player.weapon_system.change_weapon("machine_gun")
        elif upgrade_type == "weapon_laser":
            self.player.weapon_system.change_weapon("laser")
        elif upgrade_type == "temp_invincible":
            self.player.invulnerable_timer = 180
        elif upgrade_type == "temp_rapid_fire":
            self.player.activate_rapid_fire()
        elif upgrade_type == "heal":
            self.player.heal()
        elif upgrade_type == "max_health":
            self.player.level_system.apply_max_health()
            self.player.increase_max_health()
        
        self.upgrade_menu.hide()
        self.paused_for_upgrade = False
    
    def update_entities(self):
        global time_survived, player_score, spawn_timer
        if self.paused_for_upgrade:
            return
        
        delta_time = 1 / 60
        time_survived += delta_time
        self.phase_manager.update(delta_time)
        
        if self.phase_manager.should_spawn_boss():
            self.spawn_boss()
        
        if not self.phase_manager.boss_active:
            spawn_timer += 1
            if spawn_timer >= SPAWN_INTERVAL:
                self.spawn_enemy_wave()
                spawn_timer = 0
        
        self.player.handle_movement()
        self.player.update_systems()
        
        for enemy in self.enemies[:]:
            enemy.update_position(self.player.sprite.x, self.player.sprite.y)
            enemy.update_shoot_cooldown()
            
            if enemy.can_shoot_now() and enemy.is_on_screen():
                distance = math.sqrt(
                    (enemy.sprite.x - self.player.sprite.x) ** 2 +
                    (enemy.sprite.y - self.player.sprite.y) ** 2
                )
                if distance < 400:
                    self.enemy_shoot(enemy)
        
        for bullet in self.bullets[:]:
            bullet.update_position()
            if bullet.is_off_screen():
                self.bullets.remove(bullet)
                continue
            
            if bullet.is_enemy:
                if bullet.sprite.colliderect(self.player.sprite):
                    if self.player.take_damage():
                        self.player.knockback_enemies(self.enemies)
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
            else:
                for enemy in self.enemies[:]:
                    if bullet.sprite.colliderect(enemy.sprite):
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
                        
                        if enemy.take_damage(bullet.damage):
                            drop_x, drop_y = enemy.sprite.pos
                            is_boss = enemy.is_boss
                            self.enemies.remove(enemy)
                            
                            if is_boss:
                                self.create_drop(drop_x, drop_y, enemy.drop_chance)
                            
                            points = 10 if is_boss else 1
                            player_score += points
                            self.player.kill_count += 1
                            
                            exp_gain = 5 if is_boss else 1
                            if self.player.level_system.add_experience(exp_gain):
                                self.paused_for_upgrade = True
                                self.upgrade_menu.show(self.player.level_system.level)
                            
                            if is_boss:
                                self.phase_manager.defeat_boss()
                        break
        
        self.check_collision_with_enemies()
        
        for drop in self.drops[:]:
            drop.update()
            if drop.is_expired():
                self.drops.remove(drop)
            elif drop.sprite.colliderect(self.player.sprite):
                if drop.type == "weapon":
                    self.player.weapon_system.change_weapon(drop.variant)
                elif drop.type == "perk":
                    self.player.perk_system.add_perk(drop.variant)
                self.drops.remove(drop)
    
    def check_game_over(self):
        return not self.player.is_alive()
    
    def animate_characters(self):
        self.player.update_animation()
        for enemy in self.enemies:
            enemy.update_animation()
    
    def render_all(self):
        if self.player.is_invulnerable() and (animation_counter // 5) % 2 == 0:
            pass
        else:
            self.player.render()
        
        for enemy in self.enemies:
            if enemy.is_on_screen():
                enemy.render()
                
                if enemy.is_boss:
                    screen.draw.text(
                        "★ BOSS ★",
                        center=(enemy.sprite.x, enemy.sprite.y - 50),
                        fontsize=20,
                        color="red"
                    )
                
                if enemy.is_boss or enemy.health < enemy.max_health:
                    health_bar_width = 80 if enemy.is_boss else 40
                    health_ratio = enemy.health / enemy.max_health
                    bar_y = enemy.sprite.y - 35 if enemy.is_boss else enemy.sprite.y - 30
                    
                    screen.draw.filled_rect(
                        Rect(
                            enemy.sprite.x - health_bar_width // 2,
                            bar_y,
                            health_bar_width,
                            5 if enemy.is_boss else 4
                        ),
                        "red"
                    )
                    screen.draw.filled_rect(
                        Rect(
                            enemy.sprite.x - health_bar_width // 2,
                            bar_y,
                            int(health_bar_width * health_ratio),
                            5 if enemy.is_boss else 4
                        ),
                        "green"
                    )
        
        for bullet in self.bullets:
            bullet.render()
        
        for drop in self.drops:
            drop.render()


game = GameManager()

start_game_button = Rect(WINDOW_WIDTH // 2 - 100, WINDOW_HEIGHT // 2 - 50, 200, 50)
audio_toggle_button = Rect(WINDOW_WIDTH // 2 - 100, WINDOW_HEIGHT // 2 + 20, 200, 50)


def manage_audio(track_name):
    global active_music
    if audio_enabled:
        try:
            if active_music:
                active_music.stop()
            active_music = getattr(sounds, track_name, None)
            if active_music:
                active_music.play(-1)
        except:
            pass


def toggle_audio():
    global audio_enabled, active_music
    audio_enabled = not audio_enabled
    
    if active_music:
        try:
            active_music.stop()
        except:
            pass
    
    if audio_enabled:
        if current_game_state == "menu":
            manage_audio('menu_music')
        elif current_game_state == "playing":
            manage_audio('game_music')


def begin_game():
    global current_game_state
    current_game_state = "playing"
    game.reset_game()
    manage_audio('game_music')


def return_to_menu():
    global current_game_state
    current_game_state = "menu"
    manage_audio('menu_music')


def update():
    global animation_counter, current_game_state
    
    if current_game_state != "playing":
        return
    
    animation_counter += 1
    
    game.update_entities()
    
    if game.check_game_over():
        current_game_state = "game_over"
        if active_music:
            try:
                active_music.stop()
            except:
                pass
    
    if animation_counter % ANIMATION_SPEED == 0:
        game.animate_characters()


def draw():
    screen.clear()
    
    if current_game_state == "menu":
        screen.blit('background_menu', (0, 0))
        
        screen.draw.filled_rect(start_game_button, "black")
        screen.draw.text(
            "Iniciar",
            center=start_game_button.center,
            fontsize=32,
            color="white"
        )
        
        screen.draw.filled_rect(audio_toggle_button, "black")
        audio_text = "Som: Ligado" if audio_enabled else "Som: Desligado"
        screen.draw.text(
            audio_text,
            center=audio_toggle_button.center,
            fontsize=32,
            color="white"
        )
    
    elif current_game_state == "playing":
        screen.blit('background_game', (0, 0))
        game.render_all()
        
        screen.draw.text(
            f"Pontos: {player_score}",
            (10, 10),
            fontsize=28,
            color="white"
        )
        
        screen.draw.text(
            f"Kills: {game.player.kill_count}",
            (10, 40),
            fontsize=24,
            color="yellow"
        )
        
        for i in range(game.player.lives):
            screen.draw.filled_circle(
                (WINDOW_WIDTH - 30 - i * 35, 25),
                12,
                "red"
            )
        
        screen.draw.text(
            f"Fase: {game.phase_manager.current_phase}",
            (10, 70),
            fontsize=26,
            color="cyan"
        )
        
        if not game.phase_manager.boss_active:
            time_to_boss = game.phase_manager.get_time_to_boss()
            screen.draw.text(
                f"Boss em: {time_to_boss}s",
                (10, 100),
                fontsize=24,
                color="yellow"
            )
        else:
            screen.draw.text(
                "!!! BOSS ATIVO !!!",
                (10, 100),
                fontsize=28,
                color="red"
            )
        
        level = game.player.level_system.level
        xp_progress = game.player.level_system.get_experience_progress()
        
        screen.draw.text(
            f"Level: {level}",
            (10, 130),
            fontsize=26,
            color="gold"
        )
        
        bar_x, bar_y = 10, 160
        bar_width, bar_height = 150, 12
        xp_bar_rect = Rect(bar_x, bar_y, bar_width, bar_height)
        xp_fill_rect = Rect(bar_x, bar_y, int(bar_width * xp_progress), bar_height)
        
        screen.draw.filled_rect(xp_bar_rect, "gray")
        screen.draw.filled_rect(xp_fill_rect, "gold")
        screen.draw.rect(xp_bar_rect, "white")
        
        weapon_name = game.player.weapon_system.get_current_stats()["name"]
        screen.draw.text(
            f"Arma: {weapon_name}",
            (10, 180),
            fontsize=24,
            color="yellow"
        )
        
        active_perks = game.player.perk_system.get_active_perks()
        if active_perks:
            perk_names = [PerkSystem.PERK_TYPES[p]["name"] for p in active_perks]
            screen.draw.text(
                f"Perks: {', '.join(perk_names)}",
                (10, 210),
                fontsize=22,
                color="cyan"
            )
        
        if game.player.level_system.permanent_damage_bonus > 0:
            screen.draw.text(
                f"+{game.player.level_system.permanent_damage_bonus} Dano",
                (10, 240),
                fontsize=20,
                color="red"
            )
        
        if game.player.level_system.permanent_speed_bonus > 0:
            screen.draw.text(
                f"+{game.player.level_system.permanent_speed_bonus:.1f} Vel",
                (10, 265),
                fontsize=20,
                color="green"
            )
        
        if game.player.rapid_fire_timer > 0:
            screen.draw.text(
                "FOGO RÁPIDO!",
                (WINDOW_WIDTH // 2 - 80, 50),
                fontsize=28,
                color="yellow"
            )
        
        enemy_count = len(game.enemies)
        screen.draw.text(
            f"Inimigos: {enemy_count}",
            (WINDOW_WIDTH - 150, 60),
            fontsize=22,
            color="white"
        )
        
        if game.paused_for_upgrade:
            game.upgrade_menu.render(screen)
    
    elif current_game_state == "game_over":
        screen.blit('background_game', (0, 0))
        
        screen.draw.text(
            "Fim de Jogo!",
            center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 100),
            fontsize=64,
            color="red"
        )
        screen.draw.text(
            f"Level Final: {game.player.level_system.level}",
            center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 40),
            fontsize=32,
            color="gold"
        )
        screen.draw.text(
            f"Fase Alcançada: {game.phase_manager.current_phase}",
            center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 10),
            fontsize=30,
            color="yellow"
        )
        screen.draw.text(
            f"Kills Totais: {game.player.kill_count}",
            center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 20),
            fontsize=30,
            color="cyan"
        )
        screen.draw.text(
            f"Pontos Finais: {player_score}",
            center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 50),
            fontsize=36,
            color="yellow"
        )
        screen.draw.text(
            f"Tempo Sobrevivido: {int(time_survived)}s",
            center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 80),
            fontsize=32,
            color="yellow"
        )
        screen.draw.text(
            center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 130),
            fontsize=28,
            color="white"
        )


def on_mouse_down(pos, button):
    if current_game_state == "menu":
        if start_game_button.collidepoint(pos):
            begin_game()
        elif audio_toggle_button.collidepoint(pos):
            toggle_audio()
    
    elif current_game_state == "playing":
        if game.paused_for_upgrade:
            for i, rect in enumerate(game.upgrade_menu.option_rects):
                if rect.collidepoint(pos):
                    game.apply_upgrade(i)
                    break
        else:
            if button == mouse.LEFT:
                game.fire_projectile(mouse_pos=pos)


def on_key_down(key):
    global current_game_state
    
    if current_game_state == "playing":
        if game.paused_for_upgrade:
            if key == keys.K_1:
                game.apply_upgrade(0)
            elif key == keys.K_2:
                game.apply_upgrade(1)
            elif key == keys.K_3:
                game.apply_upgrade(2)
        else:
            if key == keys.SPACE:
                game.fire_projectile()
    
    elif current_game_state == "game_over":
        if key == keys.RETURN:
            return_to_menu()


if audio_enabled:
    try:
        manage_audio('menu_music')
    except:
        audio_enabled = False 

pgzrun.go()