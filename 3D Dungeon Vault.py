import math
import random
import sys
import time

from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
from OpenGL.GLUT import GLUT_BITMAP_HELVETICA_18, GLUT_BITMAP_9_BY_15


WINDOW_W, WINDOW_H = 1180, 770
ARENA_HALF = 560.0
PLAYER_RADIUS = 16.0
SENTINEL_RADIUS = 22.0
PLAYER_SPEED = 245.0
TURN_SPEED = 165.0
BULLET_SPEED = 670.0
MAX_LIVES = 5
MAX_STAGES = 3

# [Member 2 - SK Mohsen | Feature 3: Multi-Stage Progression & States]
STAGE_CONFIG = {
    1: {
        "name": "EASY",
        "alert_range": 235.0,
        "alert_speed_mult": 1.08,
        "alert_memory": 1.8,
        "base_speed": 76.0,
        "stun_duration": 6.5,
        "hp": 2,
    },
    2: {
        "name": "NORMAL",
        "alert_range": 315.0,
        "alert_speed_mult": 1.24,
        "alert_memory": 3.0,
        "base_speed": 102.0,
        "stun_duration": 5.2,
        "hp": 2,
    },
    3: {
        "name": "HARD",
        "alert_range": 415.0,
        "alert_speed_mult": 1.42,
        "alert_memory": 4.6,
        "base_speed": 130.0,
        "stun_duration": 4.0,
        "hp": 3,
    },
}

# Game states: "PLAYING", "PAUSED", "STAGE_CLEAR", "VICTORY", "GAME_OVER"
game_state = "PLAYING"
stage_num = 1

# Timing
last_time = 0.0
elapsed_time = 0.0
stage_banner_timer = 0.0

# Player state
player_pos = [0.0, -440.0]
player_angle = 90.0
lives = MAX_LIVES
shield_timer = 0.0
invuln_timer = 0.0
dash_timer = 0.0
dash_direction = (0.0, 1.0)
dash_cooldown = 0.0
fire_cooldown = 0.0
score = 0
combo = 0
combo_timer = 0.0
sentinels_stunned = 0
recoil_anim = 0.0
damage_flash = 0.0

# Toggles & Camera
first_person = False
cheat_mode = False
cheat_fire_cd = 0.0
cheat_target_label = "IDLE"
cheat_locked_target = False
stuck_timer = 0.0
unstuck_timer = 0.0
unstuck_turn_dir = 1.0
last_cheat_pos = [0.0, -440.0]

cam_yaw = 0.0
cam_dist = 365.0
cam_height = 295.0

# Input state
keys_down = set()
held_actions = set()

# Shared quadric (Lab 3 style)
quadric = None

# World entities
patrol_graph = {}
walls = []       # [cx, cy, half_w, half_d, height]
relics = []      # [x, y, collected, phase, idx]
pickups = []     # [x, y, kind, active, phase]
sentinels = []   # dict list
bullets = []     # [x, y, angle, life]
particles = []   # [x, y, z, vx, vy, vz, life, color]
rings = []       # [x, y, radius, max_radius, life, color]
portal = [0.0, 445.0, False, 0.0]


def normalize_angle(deg):
    return (deg + 180.0) % 360.0 - 180.0


def dist_xy(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 1: 3D Arena & Stage Architecture]
def build_stage(stage):
    global walls, relics, pickups, sentinels, bullets, particles, rings, portal
    global player_pos, player_angle, stuck_timer, unstuck_timer, last_cheat_pos
    global cheat_locked_target, cheat_target_label, dash_timer, patrol_graph

    cheat_locked_target = False
    cheat_target_label = "IDLE"
    dash_timer = 0.0
    bullets = []
    particles = []
    rings = []
    player_pos = [0.0, -440.0]
    player_angle = 90.0
    last_cheat_pos = [player_pos[0], player_pos[1]]
    stuck_timer = 0.0
    unstuck_timer = 0.0
    portal = [0.0, 445.0, False, 0.0]

    if stage == 1:
        walls = [
            [-230.0, -180.0, 62.0, 34.0, 95.0],
            [230.0, -180.0, 62.0, 34.0, 95.0],
            [0.0, 0.0, 52.0, 52.0, 120.0],
            [-240.0, 210.0, 48.0, 62.0, 95.0],
            [240.0, 210.0, 48.0, 62.0, 95.0],
        ]
        relic_coords = [(-390, -330), (390, -330), (-390, 340), (390, 340), (0, 235)]
        pickup_coords = [(0, -230, "HEAL"), (-390, 0, "SHIELD")]
        patrol_sets = [
            [(-350, -80), (-130, -80), (-130, 90), (-350, 90)],
            [(350, -80), (130, -80), (130, 90), (350, 90)],
            [(-150, 340), (150, 340), (150, 175), (-150, 175)],
        ]
    elif stage == 2:
        walls = [
            [-280.0, -240.0, 70.0, 34.0, 105.0],
            [280.0, -240.0, 70.0, 34.0, 105.0],
            [-135.0, 30.0, 44.0, 86.0, 120.0],
            [135.0, 30.0, 44.0, 86.0, 120.0],
            [0.0, -260.0, 52.0, 34.0, 90.0],
            [-270.0, 280.0, 65.0, 38.0, 105.0],
            [270.0, 280.0, 65.0, 38.0, 105.0],
        ]
        relic_coords = [(-445, -385), (445, -385), (0, -90), (-435, 130), (435, 130), (-260, 430), (260, 430)]
        pickup_coords = [(380, -60, "HEAL"), (-380, -60, "SHIELD"), (0, 340, "HEAL")]
        patrol_sets = [
            [(-420, -130), (-120, -130), (-120, -350), (-420, -350)],
            [(420, -130), (120, -130), (120, -350), (420, -350)],
            [(-340, 150), (0, 220), (340, 150), (0, -10)],
            [(-400, 420), (-110, 420), (-110, 210), (-400, 210)],
        ]
    else:
        walls = [
            [-210.0, -280.0, 58.0, 42.0, 115.0],
            [210.0, -280.0, 58.0, 42.0, 115.0],
            [-350.0, -20.0, 44.0, 82.0, 125.0],
            [350.0, -20.0, 44.0, 82.0, 125.0],
            [0.0, -30.0, 74.0, 42.0, 130.0],
            [-190.0, 240.0, 60.0, 42.0, 115.0],
            [190.0, 240.0, 60.0, 42.0, 115.0],
        ]
        relic_coords = [(-455, -420), (455, -420), (-220, -90), (220, -90), (-445, 320), (445, 320), (0, 160), (0, -360)]
        pickup_coords = [(0, -210, "SHIELD"), (-340, -240, "HEAL"), (340, 240, "HEAL")]
        patrol_sets = [
            [(-420, -260), (-70, -260), (-70, -430), (-420, -430)],
            [(420, -260), (70, -260), (70, -430), (420, -430)],
            [(-230, 110), (230, 110), (230, -180), (-230, -180)],
            [(-420, 420), (420, 420), (420, 130), (-420, 130)],
            [(0, 350), (-272, 350), (-272, 60), (0, 60)],
        ]

    patrol_graph = build_patrol_graph()
    relics = [[float(x), float(y), False, random.uniform(0, 6.28), i + 1] for i, (x, y) in enumerate(relic_coords)]
    pickups = [[float(x), float(y), kind, True, random.uniform(0, 6.28)] for x, y, kind in pickup_coords]

    cfg = STAGE_CONFIG[stage]
    total_s = len(patrol_sets)
    sentinels = []
    for i, wps in enumerate(patrol_sets):
        sx, sy = wps[0]
        flank_angle = (i - (total_s - 1) * 0.5) * 0.65
        sentinels.append({
            "id": i,
            "x": float(sx),
            "y": float(sy),
            "angle": 0.0,
            "state": "PATROL",
            "hp": cfg["hp"],
            "max_hp": cfg["hp"],
            "speed": cfg["base_speed"] + (i % 2) * 10.0,
            "stun_timer": 0.0,
            "stun_duration": cfg["stun_duration"],
            "alert_timer": 0.0,
            "flank_offset": flank_angle,
            "scale": 1.0,
            "scale_dir": 1.0,
            "waypoints": wps,
            "detour": None,
            "wp_idx": 1 % len(wps),
        })


# [Member 2 - SK Mohsen | Feature 3: Multi-Stage Progression & States]
# [Member 3 - Muntasir Mubeen | Feature 3: Cheat Mode
def reset_game():
    global game_state, stage_num, elapsed_time, stage_banner_timer
    global lives, shield_timer, invuln_timer, dash_timer, dash_cooldown
    global fire_cooldown, cheat_fire_cd, score, combo, combo_timer
    global sentinels_stunned, recoil_anim, damage_flash
    global last_time, cheat_mode, first_person, cam_yaw, cam_dist, cam_height

    keys_down.clear()
    held_actions.clear()
    cheat_mode = False
    first_person = False
    cam_yaw, cam_dist, cam_height = 0.0, 365.0, 295.0
    last_time = 0.0
    stage_num = 1
    elapsed_time = 0.0
    stage_banner_timer = 2.0
    lives = MAX_LIVES
    shield_timer = 0.0
    invuln_timer = 0.0
    dash_timer = 0.0
    dash_cooldown = 0.0
    fire_cooldown = 0.0
    cheat_fire_cd = 0.0
    score = 0
    combo = 0
    combo_timer = 0.0
    sentinels_stunned = 0
    recoil_anim = 0.0
    damage_flash = 0.0
    game_state = "PLAYING"
    build_stage(stage_num)


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 4: 3D Entities & Visual FX]
def spawn_burst(x, y, z, color, count=10, speed=140.0):
    for _ in range(count):
        ang = random.uniform(0.0, 2.0 * math.pi)
        spd = random.uniform(0.3, 1.0) * speed
        particles.append([
            x, y, z,
            math.cos(ang) * spd,
            math.sin(ang) * spd,
            random.uniform(35.0, 120.0),
            random.uniform(0.25, 0.55),
            color,
        ])


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 4: 3D Entities & Visual FX]
def spawn_ring(x, y, max_radius, color):
    rings.append([x, y, 12.0, max_radius, 0.42, color])


# [Member 3 - Muntasir Mubeen | Feature 1: Sentinel AI & Anti-Clumping]
def resolve_wall_collision(pos, radius):
    limit = ARENA_HALF - radius
    if pos[0] < -limit:
        pos[0] = -limit
    elif pos[0] > limit:
        pos[0] = limit
    if pos[1] < -limit:
        pos[1] = -limit
    elif pos[1] > limit:
        pos[1] = limit

    for cx, cy, hw, hd, _ in walls:
        closest_x = max(cx - hw, min(pos[0], cx + hw))
        closest_y = max(cy - hd, min(pos[1], cy + hd))
        dx = pos[0] - closest_x
        dy = pos[1] - closest_y
        d2 = dx * dx + dy * dy
        if d2 < radius * radius:
            dist = math.sqrt(d2)
            if dist > 1e-5:
                overlap = radius - dist
                pos[0] += (dx / dist) * overlap
                pos[1] += (dy / dist) * overlap
            else:
                pen_x = (hw + radius) - abs(pos[0] - cx)
                pen_y = (hd + radius) - abs(pos[1] - cy)
                if pen_x < pen_y:
                    pos[0] += pen_x if pos[0] >= cx else -pen_x
                else:
                    pos[1] += pen_y if pos[1] >= cy else -pen_y


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 2: Boundary Sightline Cutout]
def box_entry(x0, y0, x1, y1, cx, cy, hw, hd):
    near, far = 0.0, 1.0
    for start, delta, center, half in ((x0, x1 - x0, cx, hw), (y0, y1 - y0, cy, hd)):
        if abs(delta) < 1e-9:
            if abs(start - center) > half:
                return None
            continue
        a = (center - half - start) / delta
        b = (center + half - start) / delta
        near = max(near, min(a, b))
        far = min(far, max(a, b))
        if near > far:
            return None
    return near


# [Member 3 - Muntasir Mubeen | Feature 1: Sentinel AI & Anti-Clumping]
def segment_hits_wall(x0, y0, x1, y1, pad=0.0):
    for cx, cy, hw, hd, _ in walls:
        if box_entry(x0, y0, x1, y1, cx, cy, hw + pad, hd + pad) is not None:
            return True
    return False


# [Member 3 - Muntasir Mubeen | Feature 2: Graph-Based Patrol Navigation]
def patrol_clear(a, b):
    return not segment_hits_wall(*a, *b, SENTINEL_RADIUS - 0.01)


# [Member 3 - Muntasir Mubeen | Feature 2: Graph-Based Patrol Navigation]
def build_patrol_graph():
    graph = {}
    margin = SENTINEL_RADIUS + 12.0
    for x, y, w, d, _ in walls:
        for dx in (-w - margin, w + margin):
            for dy in (-d - margin, d + margin):
                pt = (x + dx, y + dy)
                if not point_in_wall(*pt, SENTINEL_RADIUS):
                    graph[pt] = []
    for a in graph:
        for b in graph:
            if a < b and patrol_clear(a, b):
                length = dist_xy(*a, *b)
                graph[a].append((b, length))
                graph[b].append((a, length))
    return graph


# [Member 3 - Muntasir Mubeen | Feature 2: Graph-Based Patrol Navigation]
def patrol_target(s, goal):
    pos = (s["x"], s["y"])
    if patrol_clear(pos, goal):
        s["detour"] = None
        return goal
    turn = s["detour"]
    if turn and dist_xy(*pos, *turn) > 8.0 and patrol_clear(pos, turn):
        return turn

    costs = {p: dist_xy(*p, *goal) for p in patrol_graph if patrol_clear(p, goal)}
    visited = set()
    best = float("inf")
    turn = None
    while costs:
        p = min(costs, key=costs.get)
        cost = costs.pop(p)
        if cost >= best:
            break
        visited.add(p)
        distance = dist_xy(*pos, *p)
        if distance > 8.0 and cost + distance < best and patrol_clear(pos, p):
            turn, best = p, cost + distance
        for other, length in patrol_graph[p]:
            if other not in visited and cost + length < costs.get(other, float("inf")):
                costs[other] = cost + length
    if turn is None:
        turn = min(patrol_graph, key=lambda p: dist_xy(*pos, *p), default=goal)
    s["detour"] = turn
    return turn


def point_in_wall(x, y, pad=0.0):
    for cx, cy, hw, hd, _ in walls:
        if (cx - hw - pad) <= x <= (cx + hw + pad) and (cy - hd - pad) <= y <= (cy + hd + pad):
            return True
    return False


# [Member 2 - SK Mohsen | Feature 1: Movement, Dash & Combat]
def fire_bullet():
    global fire_cooldown, recoil_anim
    if game_state != "PLAYING" or fire_cooldown > 0.0:
        return
    rad = math.radians(player_angle)
    bx = player_pos[0] + math.cos(rad) * 28.0
    by = player_pos[1] + math.sin(rad) * 28.0
    bullets.append([bx, by, player_angle, 1.35])
    fire_cooldown = 0.20
    recoil_anim = 1.0
    spawn_burst(bx, by, 26.0, (0.35, 0.96, 1.0), count=5, speed=90.0)


# [Member 2 - SK Mohsen | Feature 1: Movement, Dash & Combat]
def trigger_dash():
    global dash_timer, dash_cooldown, invuln_timer, dash_direction
    if game_state != "PLAYING" or dash_cooldown > 0.0:
        return
    dx, dy = movement_direction()
    length = math.hypot(dx, dy)
    if length < 1e-6 or cheat_mode:
        rad = math.radians(player_angle)
        dash_direction = (math.cos(rad), math.sin(rad))
    else:
        dash_direction = (dx / length, dy / length)
    dash_timer = 0.18
    dash_cooldown = 1.15
    invuln_timer = max(invuln_timer, 0.34)
    spawn_ring(player_pos[0], player_pos[1], 72.0, (0.35, 0.95, 1.0))
    spawn_burst(player_pos[0], player_pos[1], 18.0, (0.45, 0.95, 1.0), count=10, speed=150.0)


# [Member 2 - SK Mohsen | Feature 2: Relics, Pickups & Anti-Waste Logic]
def damage_player():
    global lives, invuln_timer, shield_timer, combo, game_state, damage_flash
    if invuln_timer > 0.0 or dash_timer > 0.0 or game_state != "PLAYING":
        return
    if shield_timer > 0.0:
        shield_timer = 0.0
        invuln_timer = 1.0
        spawn_ring(player_pos[0], player_pos[1], 95.0, (0.25, 0.85, 1.0))
        spawn_burst(player_pos[0], player_pos[1], 28.0, (0.2, 0.78, 1.0), count=14, speed=180.0)
        return
    lives -= 1
    combo = 0
    invuln_timer = 1.35
    damage_flash = 1.0
    spawn_ring(player_pos[0], player_pos[1], 88.0, (1.0, 0.28, 0.28))
    spawn_burst(player_pos[0], player_pos[1], 28.0, (1.0, 0.25, 0.25), count=16, speed=190.0)
    if lives <= 0:
        lives = 0
        game_state = "GAME_OVER"


# [Member 3 - Muntasir Mubeen | Feature 3: Cheat Mode
def update_cheat_mode(dt, now):
    global player_angle, cheat_fire_cd, cheat_target_label, cheat_locked_target
    global stuck_timer, unstuck_timer, unstuck_turn_dir, last_cheat_pos

    moved = dist_xy(player_pos[0], player_pos[1], last_cheat_pos[0], last_cheat_pos[1])
    if moved < 8.0 * dt:
        stuck_timer += dt
        if stuck_timer > 0.95 and unstuck_timer <= 0.0:
            unstuck_timer = 0.55
            unstuck_turn_dir = 1.0 if random.random() > 0.5 else -1.0
            stuck_timer = 0.0
    else:
        stuck_timer = max(0.0, stuck_timer - dt * 2.0)
        last_cheat_pos = [player_pos[0], player_pos[1]]

    if unstuck_timer > 0.0:
        unstuck_timer -= dt
        cheat_locked_target = False
        cheat_target_label = "UNSTUCK"
        player_angle = (player_angle + unstuck_turn_dir * TURN_SPEED * 2.1 * dt) % 360.0
        rad = math.radians(player_angle)
        player_pos[0] -= math.cos(rad) * PLAYER_SPEED * 0.75 * dt
        player_pos[1] -= math.sin(rad) * PLAYER_SPEED * 0.75 * dt
        resolve_wall_collision(player_pos, PLAYER_RADIUS)
        return

    remaining = [r for r in relics if not r[2]]
    if remaining:
        target = min(remaining, key=lambda r: dist_xy(player_pos[0], player_pos[1], r[0], r[1]))
        tx, ty = target[0], target[1]
        cheat_target_label = f"RELIC #{target[4]}"
    else:
        tx, ty = portal[0], portal[1]
        cheat_target_label = "PORTAL"

    vx = tx - player_pos[0]
    vy = ty - player_pos[1]
    d = math.hypot(vx, vy)
    if d > 1e-5:
        vx /= d
        vy /= d

    nearest_threat = 9999.0
    for s in sentinels:
        if s["state"] != "STUNNED":
            dx = player_pos[0] - s["x"]
            dy = player_pos[1] - s["y"]
            sd = math.hypot(dx, dy)
            nearest_threat = min(nearest_threat, sd)
            if sd < 165.0 and sd > 1e-5:
                rep = ((165.0 - sd) / 165.0) * 1.55
                vx += (dx / sd) * rep
                vy += (dy / sd) * rep
                cheat_target_label = "EVADE+RELIC" if remaining else "EVADE+PORTAL"

    for ang_off in (-55.0, -25.0, 0.0, 25.0, 55.0):
        rad = math.radians(player_angle + ang_off)
        wx = player_pos[0] + math.cos(rad) * 68.0
        wy = player_pos[1] + math.sin(rad) * 68.0
        if point_in_wall(wx, wy, pad=18.0) or abs(wx) > ARENA_HALF - 36.0 or abs(wy) > ARENA_HALF - 36.0:
            weight = 2.1 if ang_off == 0.0 else 1.35
            vx -= math.cos(rad) * weight
            vy -= math.sin(rad) * weight

    desired_angle = math.degrees(math.atan2(vy, vx))
    diff = normalize_angle(desired_angle - player_angle)
    max_turn = TURN_SPEED * 1.9 * dt
    if abs(diff) <= max_turn:
        player_angle = desired_angle % 360.0
    else:
        player_angle = (player_angle + (max_turn if diff > 0 else -max_turn)) % 360.0

    speed_mult = 2.15 if dash_timer > 0.0 else 1.0
    rad = math.radians(player_angle)
    player_pos[0] += math.cos(rad) * PLAYER_SPEED * speed_mult * dt
    player_pos[1] += math.sin(rad) * PLAYER_SPEED * speed_mult * dt
    resolve_wall_collision(player_pos, PLAYER_RADIUS)

    if nearest_threat < 115.0 and dash_cooldown <= 0.0:
        trigger_dash()

    aim_rad = math.radians(player_angle)
    fx, fy = math.cos(aim_rad), math.sin(aim_rad)
    best_s = None
    best_dot = 0.78
    for s in sentinels:
        if s["state"] == "STUNNED":
            continue
        dx = s["x"] - player_pos[0]
        dy = s["y"] - player_pos[1]
        sd = math.hypot(dx, dy)
        if sd < 440.0 and sd > 1e-5:
            dot = (dx / sd) * fx + (dy / sd) * fy
            if dot > best_dot and not segment_hits_wall(player_pos[0], player_pos[1], s["x"], s["y"]):
                best_dot = dot
                best_s = s

    cheat_locked_target = best_s is not None
    if best_s is not None:
        to_s = math.degrees(math.atan2(best_s["y"] - player_pos[1], best_s["x"] - player_pos[0]))
        s_diff = normalize_angle(to_s - player_angle)
        player_angle = (player_angle + s_diff * min(1.0, 12.0 * dt)) % 360.0
        if abs(s_diff) < 18.0 and now - cheat_fire_cd > 0.22:
            fire_bullet()
            cheat_fire_cd = now


# [Member 2 - SK Mohsen | Feature 1: Movement, Dash & Combat]
def movement_direction():
    forward = (b"w" in keys_down) - (b"s" in keys_down)
    side = ((b"e" in keys_down) - (b"q" in keys_down)) * 0.85 if first_person else 0.0
    rad = math.radians(player_angle)
    fx, fy = math.cos(rad), math.sin(rad)
    return forward * fx + side * fy, forward * fy - side * fx


# [Member 2 - SK Mohsen | Feature 1: Movement, Dash & Combat]
def update_player_manual(dt):
    global player_angle
    turn = (b"a" in keys_down) - (b"d" in keys_down)
    player_angle = (player_angle + turn * TURN_SPEED * dt) % 360.0
    dx, dy = movement_direction()
    boost = min(dt, dash_timer)
    player_pos[0] += PLAYER_SPEED * (dx * (dt - boost) + dash_direction[0] * 2.2 * boost)
    player_pos[1] += PLAYER_SPEED * (dy * (dt - boost) + dash_direction[1] * 2.2 * boost)
    resolve_wall_collision(player_pos, PLAYER_RADIUS)


# [Member 2 - SK Mohsen | Features 2, 3, 4] & [Member 3 - Muntasir Mubeen | Feature 1: Sentinel AI & Anti-Clumping]
def update_game():
    global last_time, elapsed_time, stage_banner_timer, stage_num, game_state
    global lives, shield_timer, invuln_timer, dash_timer, dash_cooldown, fire_cooldown
    global score, combo, combo_timer, sentinels_stunned, recoil_anim, damage_flash

    now = time.time()
    if last_time == 0.0:
        last_time = now
    dt = max(0.0, min(now - last_time, 0.05))
    last_time = now

    if game_state == "STAGE_CLEAR":
        stage_banner_timer -= dt
        if stage_banner_timer <= 0.0:
            if stage_num < MAX_STAGES:
                stage_num += 1
                stage_banner_timer = 2.0
                game_state = "PLAYING"
                build_stage(stage_num)
            else:
                game_state = "VICTORY"
        return

    if game_state != "PLAYING":
        return

    elapsed_time += dt
    if stage_banner_timer > 0.0:
        stage_banner_timer -= dt

    shield_timer = max(0.0, shield_timer - dt)
    invuln_timer = max(0.0, invuln_timer - dt)
    dash_cooldown = max(0.0, dash_cooldown - dt)
    fire_cooldown = max(0.0, fire_cooldown - dt)
    recoil_anim = max(0.0, recoil_anim - dt * 5.0)
    damage_flash = max(0.0, damage_flash - dt * 2.4)
    if combo_timer > 0.0:
        combo_timer -= dt
        if combo_timer <= 0.0:
            combo = 0

    if cheat_mode:
        dash_timer = max(0.0, dash_timer - dt)
        update_cheat_mode(dt, now)
    else:
        update_player_manual(dt)
        dash_timer = max(0.0, dash_timer - dt)

    # [Member 2 - SK Mohsen | Feature 2: Relics, Pickups & Anti-Waste Logic]
    for r in relics:
        r[3] += 2.8 * dt
        if not r[2]:
            if dist_xy(player_pos[0], player_pos[1], r[0], r[1]) < 36.0:
                r[2] = True
                combo += 1
                combo_timer = 4.0
                score += 150 * max(1, combo)
                spawn_ring(r[0], r[1], 74.0, (1.0, 0.86, 0.22))
                spawn_burst(r[0], r[1], 28.0, (1.0, 0.88, 0.2), count=14, speed=150.0)

    # [Member 2 - SK Mohsen | Feature 2: Relics, Pickups & Anti-Waste Logic]
    for p in pickups:
        p[4] += 2.2 * dt
        if p[3] and dist_xy(player_pos[0], player_pos[1], p[0], p[1]) < 36.0:
            if p[2] == "HEAL" and lives >= MAX_LIVES:
                continue
            p[3] = False
            if p[2] == "HEAL":
                lives = min(MAX_LIVES, lives + 1)
                score += 100
                spawn_ring(p[0], p[1], 68.0, (0.2, 1.0, 0.55))
                spawn_burst(p[0], p[1], 24.0, (0.2, 1.0, 0.50), count=12, speed=130.0)
            else:
                shield_timer = 8.5
                score += 100
                spawn_ring(p[0], p[1], 68.0, (0.28, 0.84, 1.0))
                spawn_burst(p[0], p[1], 24.0, (0.28, 0.80, 1.0), count=12, speed=130.0)

    # [Member 2 - SK Mohsen | Feature 3: Multi-Stage Progression & States]
    portal[2] = all(r[2] for r in relics)
    portal[3] += 3.4 * dt
    if portal[2] and dist_xy(player_pos[0], player_pos[1], portal[0], portal[1]) < 48.0:
        score += 500 * stage_num + int(lives * 100)
        stage_banner_timer = 2.0
        game_state = "STAGE_CLEAR"
        spawn_ring(portal[0], portal[1], 140.0, (0.18, 1.0, 0.86))
        spawn_burst(portal[0], portal[1], 34.0, (0.18, 1.0, 0.88), count=24, speed=220.0)
        return

    # [Member 2 - SK Mohsen | Feature 4: Score Integrity & Combo System]
    for b in bullets[:]:
        rad = math.radians(b[2])
        b[0] += math.cos(rad) * BULLET_SPEED * dt
        b[1] += math.sin(rad) * BULLET_SPEED * dt
        b[3] -= dt

        if b[3] <= 0.0 or abs(b[0]) > ARENA_HALF or abs(b[1]) > ARENA_HALF or point_in_wall(b[0], b[1], 0.0):
            spawn_burst(b[0], b[1], 24.0, (0.4, 0.92, 1.0), count=4, speed=70.0)
            bullets.remove(b)
            continue

        hit = False
        for s in sentinels:
            if s["state"] == "STUNNED":
                continue
            if dist_xy(b[0], b[1], s["x"], s["y"]) < 30.0 * s["scale"]:
                hit = True
                s["hp"] -= 1
                score += 75
                spawn_burst(b[0], b[1], 26.0, (1.0, 0.65, 0.18), count=8, speed=140.0)
                if s["hp"] <= 0:
                    s["state"] = "STUNNED"
                    s["stun_timer"] = s["stun_duration"]
                    s["hp"] = s["max_hp"]
                    sentinels_stunned += 1
                    combo += 1
                    combo_timer = 4.0
                    score += 250 * max(1, combo)
                    spawn_ring(s["x"], s["y"], 82.0, (0.30, 0.80, 1.0))
                break
        if hit:
            bullets.remove(b)

    # [Member 3 - Muntasir Mubeen | Features 1 & 2: Sentinel AI, Anti-Clumping & Patrol Graph]
    cfg = STAGE_CONFIG[stage_num]
    for s in sentinels:
        s["scale"] += s["scale_dir"] * 0.55 * dt
        if s["scale"] > 1.20:
            s["scale"] = 1.20
            s["scale_dir"] = -1.0
        elif s["scale"] < 0.86:
            s["scale"] = 0.86
            s["scale_dir"] = 1.0

        if s["state"] == "STUNNED":
            s["stun_timer"] -= dt
            if s["stun_timer"] <= 0.0:
                s["state"] = "PATROL"
            continue

        d_player = dist_xy(s["x"], s["y"], player_pos[0], player_pos[1])
        has_los = d_player < cfg["alert_range"] and not segment_hits_wall(s["x"], s["y"], player_pos[0], player_pos[1])

        if has_los:
            s["detour"] = None
            s["state"] = "ALERT"
            s["alert_timer"] = cfg["alert_memory"]

        if s["state"] == "ALERT":
            s["alert_timer"] -= dt
            base_ang = math.atan2(player_pos[1] - s["y"], player_pos[0] - s["x"])
            flank_ang = base_ang + s["flank_offset"] * 0.35
            standoff = 76.0 if d_player > 95.0 else 0.0
            tx = player_pos[0] - math.cos(flank_ang) * standoff
            ty = player_pos[1] - math.sin(flank_ang) * standoff
            spd = s["speed"] * cfg["alert_speed_mult"]
            if s["alert_timer"] <= 0.0 and not has_los:
                s["state"] = "PATROL"
        else:
            tx, ty = s["waypoints"][s["wp_idx"]]
            spd = s["speed"]
            if dist_xy(s["x"], s["y"], tx, ty) < 28.0:
                s["wp_idx"] = (s["wp_idx"] + 1) % len(s["waypoints"])
                s["detour"] = None
            tx, ty = patrol_target(s, s["waypoints"][s["wp_idx"]])

        vx = tx - s["x"]
        vy = ty - s["y"]
        d = math.hypot(vx, vy)
        if d > 1e-5:
            vx /= d
            vy /= d

        sep_x, sep_y = 0.0, 0.0
        min_sep = 66.0
        for other in sentinels:
            if other["id"] == s["id"]:
                continue
            odx = s["x"] - other["x"]
            ody = s["y"] - other["y"]
            od = math.hypot(odx, ody)
            if od < min_sep:
                if od > 1e-4:
                    push = ((min_sep - od) / min_sep) * 1.85
                    sep_x += (odx / od) * push
                    sep_y += (ody / od) * push
                else:
                    ang = (s["id"] * 2.1) % (2.0 * math.pi)
                    sep_x += math.cos(ang) * 1.8
                    sep_y += math.sin(ang) * 1.8

        move_x = vx + sep_x
        move_y = vy + sep_y
        md = math.hypot(move_x, move_y)
        if md > 1e-5:
            move_x /= md
            move_y /= md
            look_dx = player_pos[0] - s["x"] if s["state"] == "ALERT" else move_x
            look_dy = player_pos[1] - s["y"] if s["state"] == "ALERT" else move_y
            s["angle"] = math.degrees(math.atan2(look_dy, look_dx))
            s["x"] += move_x * spd * dt
            s["y"] += move_y * spd * dt

        pos_tmp = [s["x"], s["y"]]
        resolve_wall_collision(pos_tmp, SENTINEL_RADIUS)
        s["x"], s["y"] = pos_tmp[0], pos_tmp[1]

        if dist_xy(s["x"], s["y"], player_pos[0], player_pos[1]) < 34.0:
            damage_player()
            rad = math.radians(s["angle"])
            s["x"] -= math.cos(rad) * 52.0
            s["y"] -= math.sin(rad) * 52.0
            pos_tmp = [s["x"], s["y"]]
            resolve_wall_collision(pos_tmp, SENTINEL_RADIUS)
            s["x"], s["y"] = pos_tmp

    # [Member 3 - Muntasir Mubeen | Feature 1: Sentinel AI & Anti-Clumping]
    for i in range(len(sentinels)):
        for j in range(i + 1, len(sentinels)):
            a, b = sentinels[i], sentinels[j]
            dx = b["x"] - a["x"]
            dy = b["y"] - a["y"]
            d = math.hypot(dx, dy)
            min_d = 54.0
            if d < min_d:
                if d > 1e-4:
                    nx, ny = dx / d, dy / d
                else:
                    nx, ny = 1.0, 0.0
                half_push = (min_d - d) * 0.5
                a["x"] -= nx * half_push
                a["y"] -= ny * half_push
                b["x"] += nx * half_push
                b["y"] += ny * half_push
                pa, pb = [a["x"], a["y"]], [b["x"], b["y"]]
                resolve_wall_collision(pa, SENTINEL_RADIUS)
                resolve_wall_collision(pb, SENTINEL_RADIUS)
                a["x"], a["y"] = pa[0], pa[1]
                b["x"], b["y"] = pb[0], pb[1]

    # [Member 1 - Kazi Arafat Bin Ibrahim | Feature 4: 3D Entities & Visual FX]
    for rg in rings[:]:
        rg[2] += (rg[3] - rg[2]) * min(1.0, 9.0 * dt)
        rg[4] -= dt
        if rg[4] <= 0.0:
            rings.remove(rg)

    for pt in particles[:]:
        pt[0] += pt[3] * dt
        pt[1] += pt[4] * dt
        pt[2] = max(2.0, pt[2] + pt[5] * dt)
        pt[5] -= 260.0 * dt
        pt[6] -= dt
        if pt[6] <= 0.0:
            particles.remove(pt)


# -----------------------------
# Camera & Rendering 
# -----------------------------
# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 3: FP/TP Camera System]
def first_person_eye():
    rad = math.radians(player_angle)
    fx, fy = math.cos(rad), math.sin(rad)
    ex = player_pos[0] + fx * 10.0
    ey = player_pos[1] + fy * 10.0
    ez = 56.0
    return ex, ey, ez, ex + fx * 140.0, ey + fy * 140.0, ez - 4.0


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 3: FP/TP Camera System]
def using_first_person():
    return first_person and game_state in ("PLAYING", "PAUSED", "STAGE_CLEAR")


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 3: FP/TP Camera System]
def camera_xy():
    rad = math.radians(player_angle + cam_yaw)
    return player_pos[0] - math.cos(rad) * cam_dist, player_pos[1] - math.sin(rad) * cam_dist


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 2: Boundary Sightline Cutout]
def visible_boundary_height(cx, cy, hw, hd, height):
    if using_first_person():
        return height
    entry = box_entry(*player_pos, *camera_xy(), cx, cy, hw + 13.0, hd + 13.0)
    if entry is None:
        return height
    return max(12.0, min(height, entry * (cam_height - 24.0) - 12.0))


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 3: FP/TP Camera System]
def setup_camera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(65.0, WINDOW_W / float(WINDOW_H), 4.0, 2600.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    if using_first_person():
        ex, ey, ez, lx, ly, lz = first_person_eye()
        gluLookAt(ex, ey, ez, lx, ly, lz, 0.0, 0.0, 1.0)
    else:
        cx, cy = camera_xy()
        gluLookAt(cx, cy, cam_height, player_pos[0], player_pos[1], 24.0, 0.0, 0.0, 1.0)


# [Member 1 - Kazi Arafat Bin Ibrahim | Features 1 & 2: 3D Arena & Boundary Sightline Cutout]
def draw_arena():
    step = 80.0
    glBegin(GL_QUADS)
    i = -ARENA_HALF
    xi = 0
    while i < ARENA_HALF:
        j = -ARENA_HALF
        yi = 0
        while j < ARENA_HALF:
            if (xi + yi) % 2 == 0:
                glColor3f(0.09, 0.12, 0.18)
            else:
                glColor3f(0.07, 0.09, 0.14)
            glVertex3f(i, j, 0.0)
            glVertex3f(i + step, j, 0.0)
            glVertex3f(i + step, j + step, 0.0)
            glVertex3f(i, j + step, 0.0)
            j += step
            yi += 1
        i += step
        xi += 1
    glEnd()

    glBegin(GL_LINES)
    glColor3f(0.16, 0.24, 0.34)
    k = -ARENA_HALF
    while k <= ARENA_HALF:
        glVertex3f(k, -ARENA_HALF, 0.6)
        glVertex3f(k, ARENA_HALF, 0.6)
        glVertex3f(-ARENA_HALF, k, 0.6)
        glVertex3f(ARENA_HALF, k, 0.6)
        k += step
    glEnd()

    thick = 24.0
    outer = [
        (0.0, ARENA_HALF + thick * 0.5, ARENA_HALF + thick, thick * 0.5, (0.14, 0.18, 0.27)),
        (0.0, -ARENA_HALF - thick * 0.5, ARENA_HALF + thick, thick * 0.5, (0.14, 0.18, 0.27)),
        (-ARENA_HALF - thick * 0.5, 0.0, thick * 0.5, ARENA_HALF, (0.12, 0.16, 0.24)),
        (ARENA_HALF + thick * 0.5, 0.0, thick * 0.5, ARENA_HALF, (0.12, 0.16, 0.24)),
    ]
    for cx, cy, hw, hd, col in outer:
        wall_h = visible_boundary_height(cx, cy, hw, hd, 110.0)
        glPushMatrix()
        glTranslatef(cx, cy, wall_h * 0.5)
        glScalef(hw * 2.0, hd * 2.0, wall_h)
        glColor3f(*col)
        glutSolidCube(1.0)
        glPopMatrix()

        glPushMatrix()
        glTranslatef(cx, cy, wall_h + 2.5)
        glScalef(hw * 2.0, hd * 2.0, 5.0)
        glColor3f(0.24, 0.42, 0.58)
        glutSolidCube(1.0)
        glPopMatrix()

    band_col = (0.18, 0.78, 0.88) if stage_num == 3 else (0.86, 0.62, 0.22)
    for cx, cy, hw, hd, h in walls:
        glPushMatrix()
        glTranslatef(cx, cy, h * 0.5)
        glScalef(hw * 2.0, hd * 2.0, h)
        glColor3f(0.28, 0.25, 0.34)
        glutSolidCube(1.0)
        glPopMatrix()

        glPushMatrix()
        glTranslatef(cx, cy, h * 0.55)
        glScalef(hw * 2.0 + 3.0, hd * 2.0 + 3.0, 8.0)
        glColor3f(*band_col)
        glutSolidCube(1.0)
        glPopMatrix()

        glPushMatrix()
        glTranslatef(cx, cy, h + 3.5)
        glScalef(hw * 2.0 + 6.0, hd * 2.0 + 6.0, 7.0)
        glColor3f(0.76, 0.60, 0.28)
        glutSolidCube(1.0)
        glPopMatrix()


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 4: 3D Entities & Visual FX]
def draw_relics_and_portal():
    for x, y, collected, phase, _ in relics:
        if collected:
            glPushMatrix()
            glTranslatef(x, y, 4.0)
            glScalef(22.0, 22.0, 8.0)
            glColor3f(0.18, 0.23, 0.30)
            glutSolidCube(1.0)
            glPopMatrix()
            continue

        glPushMatrix()
        glTranslatef(x, y, 5.0)
        glScalef(26.0, 26.0, 10.0)
        glColor3f(0.68, 0.52, 0.22)
        glutSolidCube(1.0)
        glPopMatrix()

        glBegin(GL_LINES)
        glColor3f(1.0, 0.86, 0.28)
        glVertex3f(x, y, 10.0)
        glVertex3f(x, y, 155.0)
        glEnd()

        glPushMatrix()
        glTranslatef(x, y, 34.0 + math.sin(phase) * 7.0)
        glRotatef(math.degrees(phase), 0.0, 0.0, 1.0)
        glColor3f(1.0, 0.80, 0.16)
        gluSphere(quadric, 13.0, 14, 14)

        for k in range(4):
            glPushMatrix()
            glRotatef(k * 90.0, 0.0, 0.0, 1.0)
            glTranslatef(20.0, 0.0, 0.0)
            glColor3f(0.35, 0.95, 1.0)
            glutSolidCube(7.5)
            glPopMatrix()
        glPopMatrix()

    for x, y, kind, active, phase in pickups:
        if not active:
            continue
        glPushMatrix()
        glTranslatef(x, y, 22.0 + math.sin(phase) * 4.0)
        glRotatef(math.degrees(phase * 0.7), 0.0, 0.0, 1.0)
        if kind == "HEAL":
            glColor3f(0.18, 0.96, 0.56)
            glutSolidCube(18.0)
        else:
            glColor3f(0.24, 0.84, 1.0)
            gluSphere(quadric, 13.0, 14, 14)
        glPopMatrix()

    px, py, unlocked, phase = portal
    glBegin(GL_LINES)
    glColor3f(0.15, 0.98, 0.84) if unlocked else glColor3f(0.95, 0.28, 0.34)
    glVertex3f(px, py, 2.0)
    glVertex3f(px, py, 210.0)
    glEnd()

    glPushMatrix()
    glTranslatef(px, py, 36.0)
    glRotatef(math.degrees(phase), 0.0, 0.0, 1.0)
    glColor3f(0.12, 0.95, 0.82) if unlocked else glColor3f(0.90, 0.24, 0.30)
    gluCylinder(quadric, 38.0, 38.0, 16.0, 22, 1)
    glTranslatef(0.0, 0.0, 8.0)
    glColor3f(0.86, 1.0, 0.96) if unlocked else glColor3f(1.0, 0.58, 0.22)
    gluSphere(quadric, 15.0, 16, 16)
    glPopMatrix()


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 4: 3D Entities & Visual FX]
def draw_sentinels():
    for s in sentinels:
        glPushMatrix()
        glTranslatef(s["x"], s["y"], 28.0)
        glRotatef(s["angle"], 0.0, 0.0, 1.0)
        glScalef(s["scale"], s["scale"], s["scale"])

        if s["state"] == "STUNNED":
            body_col = (0.22, 0.68, 1.0)
            fin_col = (0.72, 0.94, 1.0)
            eye_col = (0.94, 0.99, 1.0)
        elif s["state"] == "ALERT":
            body_col = (0.96, 0.24, 0.28)
            fin_col = (1.0, 0.68, 0.16)
            eye_col = (1.0, 0.96, 0.28)
        else:
            body_col = (0.60, 0.32, 0.88)
            fin_col = (0.86, 0.58, 1.0)
            eye_col = (0.35, 0.96, 0.90)

        glPushMatrix()
        glTranslatef(0.0, 0.0, -25.0)
        glColor3f(*fin_col)
        gluCylinder(quadric, 24.0, 24.0, 3.0, 18, 1)
        glPopMatrix()

        glColor3f(*body_col)
        gluSphere(quadric, 18.5, 16, 16)

        glPushMatrix()
        glTranslatef(15.5, 0.0, 2.0)
        glColor3f(*eye_col)
        gluSphere(quadric, 7.5, 12, 12)
        glPopMatrix()

        for side in (-1.0, 1.0):
            glPushMatrix()
            glTranslatef(-2.0, side * 22.0, 0.0)
            glScalef(12.0, 8.0, 5.0)
            glColor3f(*fin_col)
            glutSolidCube(1.0)
            glPopMatrix()

        if s["state"] == "STUNNED":
            for k in range(3):
                glPushMatrix()
                glRotatef(k * 120.0 + elapsed_time * 240.0, 0.0, 0.0, 1.0)
                glTranslatef(26.0, 0.0, 22.0)
                glColor3f(0.78, 0.97, 1.0)
                glutSolidCube(6.5)
                glPopMatrix()

        glPopMatrix()


# [Member 1 - Kazi Arafat Bin Ibrahim | Features 3 & 4: FP Emitter & 3D Entities]
def draw_fp_emitter():
    ex, ey, ez, _, _, _ = first_person_eye()
    rad = math.radians(player_angle)
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = math.sin(rad), -math.cos(rad)
    recoil_back = recoil_anim * 7.0

    glPushMatrix()
    glTranslatef(
        ex + fx * (28.0 - recoil_back) + rx * 12.0,
        ey + fy * (28.0 - recoil_back) + ry * 12.0,
        ez - 10.0,
    )
    glRotatef(player_angle, 0.0, 0.0, 1.0)

    glPushMatrix()
    glScalef(28.0, 8.0, 8.0)
    glColor3f(0.20, 0.90, 1.0) if cheat_mode else glColor3f(0.80, 0.86, 0.92)
    glutSolidCube(1.0)
    glPopMatrix()

    glPushMatrix()
    glTranslatef(-10.0, -3.0, -4.0)
    glScalef(12.0, 8.0, 8.0)
    glColor3f(0.95, 0.80, 0.68)
    glutSolidCube(1.0)
    glPopMatrix()

    glPopMatrix()


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 4: 3D Entities & Visual FX]
def draw_player():
    if using_first_person():
        draw_fp_emitter()
        return

    if game_state == "PLAYING" and invuln_timer > 0.0 and int(elapsed_time * 16.0) % 2 == 0:
        return

    glPushMatrix()
    glTranslatef(player_pos[0], player_pos[1], 24.0)
    glRotatef(player_angle, 0.0, 0.0, 1.0)
    if game_state == "GAME_OVER":
        glRotatef(-90.0, 0.0, 1.0, 0.0)

    glPushMatrix()
    glScalef(26.0, 20.0, 34.0)
    glColor3f(0.16, 0.82, 0.94) if cheat_mode else glColor3f(0.24, 0.64, 0.48)
    glutSolidCube(1.0)
    glPopMatrix()

    glPushMatrix()
    glTranslatef(0.0, 0.0, 28.0)
    glColor3f(0.95, 0.80, 0.68)
    gluSphere(quadric, 11.0, 14, 14)
    glPopMatrix()

    glPushMatrix()
    glTranslatef(20.0 - recoil_anim * 4.0, 0.0, 6.0)
    glScalef(24.0, 7.0, 7.0)
    glColor3f(0.94, 0.78, 0.34)
    glutSolidCube(1.0)
    glPopMatrix()

    for side in (-1.0, 1.0):
        glPushMatrix()
        glTranslatef(6.0, side * 12.0, 8.0)
        glRotatef(85.0, 0.0, 1.0, 0.0)
        glColor3f(0.95, 0.80, 0.68)
        gluCylinder(quadric, 5.0, 4.0, 15.0, 10, 10)
        glPopMatrix()

        glPushMatrix()
        glTranslatef(0.0, side * 7.0, -17.0)
        glRotatef(180.0, 1.0, 0.0, 0.0)
        glColor3f(0.20, 0.48, 0.86)
        gluCylinder(quadric, 7.0, 5.5, 18.0, 12, 12)
        glPopMatrix()

    if shield_timer > 0.0:
        glPushMatrix()
        glTranslatef(0.0, 0.0, 10.0)
        glColor3f(0.26, 0.88, 1.0)
        gluCylinder(quadric, 34.0, 34.0, 4.0, 20, 1)
        glPopMatrix()

    glPopMatrix()


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 4: 3D Entities & Visual FX]
def draw_bullets_rings_and_particles():
    for bx, by, ang, _ in bullets:
        glPushMatrix()
        glTranslatef(bx, by, 26.0)
        glRotatef(ang, 0.0, 0.0, 1.0)
        glScalef(16.0, 7.0, 7.0)
        glColor3f(0.26, 0.98, 1.0)
        glutSolidCube(1.0)
        glPopMatrix()

    for x, y, rad, _, life, col in rings:
        glPushMatrix()
        glTranslatef(x, y, 2.5)
        glColor3f(col[0] * (life / 0.42), col[1] * (life / 0.42), col[2] * (life / 0.42))
        gluCylinder(quadric, rad, rad, 2.0, 24, 1)
        glPopMatrix()

    for x, y, z, _, _, _, life, col in particles:
        glPushMatrix()
        glTranslatef(x, y, z)
        sz = max(3.0, life * 16.0)
        glScalef(sz, sz, sz)
        glColor3f(*col)
        glutSolidCube(1.0)
        glPopMatrix()


# [Member 3 - Muntasir Mubeen | Feature 4: 2D HUD, Bars, Radar & Input Guard]
def draw_text(x, y, text, font=GLUT_BITMAP_9_BY_15):
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))


# [Member 3 - Muntasir Mubeen | Feature 4: 2D HUD, Bars, Radar & Input Guard]
def draw_bar(x, y, w, h, ratio, fg_col, bg_col=(0.13, 0.17, 0.25)):
    ratio = max(0.0, min(1.0, ratio))
    glBegin(GL_QUADS)
    glColor3f(*bg_col)
    glVertex2f(x, y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x, y + h)

    glColor3f(*fg_col)
    glVertex2f(x, y)
    glVertex2f(x + w * ratio, y)
    glVertex2f(x + w * ratio, y + h)
    glVertex2f(x, y + h)
    glEnd()


# [Member 3 - Muntasir Mubeen | Feature 4: 2D HUD, Bars, Radar & Input Guard]
def draw_radar():
    size = 154.0
    pad = 18.0
    x0 = WINDOW_W - size - pad
    y0 = WINDOW_H - size - pad
    scale = size / (ARENA_HALF * 2.0)

    def to_map(wx, wy):
        return x0 + (wx + ARENA_HALF) * scale, y0 + (wy + ARENA_HALF) * scale

    glBegin(GL_QUADS)
    glColor3f(0.05, 0.07, 0.12)
    glVertex2f(x0, y0)
    glVertex2f(x0 + size, y0)
    glVertex2f(x0 + size, y0 + size)
    glVertex2f(x0, y0 + size)
    glEnd()

    glBegin(GL_QUADS)
    glColor3f(0.34, 0.38, 0.48)
    for cx, cy, hw, hd, _ in walls:
        mx0, my0 = to_map(cx - hw, cy - hd)
        mx1, my1 = to_map(cx + hw, cy + hd)
        glVertex2f(mx0, my0)
        glVertex2f(mx1, my0)
        glVertex2f(mx1, my1)
        glVertex2f(mx0, my1)
    glEnd()

    px, py = to_map(portal[0], portal[1])
    glBegin(GL_QUADS)
    glColor3f(0.15, 0.98, 0.84) if portal[2] else glColor3f(0.95, 0.28, 0.34)
    glVertex2f(px - 4, py - 4)
    glVertex2f(px + 4, py - 4)
    glVertex2f(px + 4, py + 4)
    glVertex2f(px - 4, py + 4)
    glEnd()

    glBegin(GL_QUADS)
    glColor3f(1.0, 0.84, 0.22)
    for rx, ry, collected, _, _ in relics:
        if collected:
            continue
        mx, my = to_map(rx, ry)
        glVertex2f(mx - 3, my - 3)
        glVertex2f(mx + 3, my - 3)
        glVertex2f(mx + 3, my + 3)
        glVertex2f(mx - 3, my + 3)
    glEnd()

    glBegin(GL_QUADS)
    for s in sentinels:
        mx, my = to_map(s["x"], s["y"])
        if s["state"] == "STUNNED":
            glColor3f(0.26, 0.78, 1.0)
        elif s["state"] == "ALERT":
            glColor3f(1.0, 0.26, 0.28)
        else:
            glColor3f(0.78, 0.44, 1.0)
        glVertex2f(mx - 3.5, my - 3.5)
        glVertex2f(mx + 3.5, my - 3.5)
        glVertex2f(mx + 3.5, my + 3.5)
        glVertex2f(mx - 3.5, my + 3.5)
    glEnd()

    plx, ply = to_map(player_pos[0], player_pos[1])
    remaining = [r for r in relics if not r[2]]
    if portal[2]:
        gx, gy = px, py
    elif remaining:
        nr = min(remaining, key=lambda r: dist_xy(player_pos[0], player_pos[1], r[0], r[1]))
        gx, gy = to_map(nr[0], nr[1])
    else:
        gx, gy = plx, ply

    glBegin(GL_LINES)
    glColor3f(0.2, 0.95, 0.82) if portal[2] else glColor3f(0.95, 0.82, 0.25)
    glVertex2f(plx, ply)
    glVertex2f(gx, gy)
    glEnd()

    glBegin(GL_QUADS)
    glColor3f(0.25, 1.0, 0.55)
    glVertex2f(plx - 4, ply - 4)
    glVertex2f(plx + 4, ply - 4)
    glVertex2f(plx + 4, ply + 4)
    glVertex2f(plx - 4, ply + 4)
    glEnd()

    rad = math.radians(player_angle)
    glBegin(GL_LINES)
    glColor3f(0.95, 1.0, 0.75)
    glVertex2f(plx, ply)
    glVertex2f(plx + math.cos(rad) * 14.0, ply + math.sin(rad) * 14.0)
    glEnd()

    glBegin(GL_LINES)
    glColor3f(0.55, 0.70, 0.88)
    glVertex2f(x0, y0)
    glVertex2f(x0 + size, y0)
    glVertex2f(x0 + size, y0)
    glVertex2f(x0 + size, y0 + size)
    glVertex2f(x0 + size, y0 + size)
    glVertex2f(x0, y0 + size)
    glVertex2f(x0, y0 + size)
    glVertex2f(x0, y0)
    glEnd()


# [Member 3 - Muntasir Mubeen | Feature 4: 2D HUD, Bars, Radar & Input Guard]
def draw_hud():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0.0, WINDOW_W, 0.0, WINDOW_H)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glDisable(GL_DEPTH_TEST)

    if damage_flash > 0.0:
        glBegin(GL_QUADS)
        glColor3f(0.58 * damage_flash, 0.05, 0.05)
        glVertex2f(0.0, 0.0)
        glVertex2f(WINDOW_W, 0.0)
        glVertex2f(WINDOW_W, 24.0)
        glVertex2f(0.0, 24.0)
        glEnd()

    cfg = STAGE_CONFIG[stage_num]
    collected_cnt = sum(1 for r in relics if r[2])
    mode_str = "FP" if first_person else "TP"
    cheat_str = f"ON ({cheat_target_label})" if cheat_mode else "OFF"
    portal_str = "UNLOCKED" if portal[2] else "LOCKED"

    draw_bar(18, WINDOW_H - 96, 130, 10, lives / float(MAX_LIVES), (0.24, 0.94, 0.54))
    draw_bar(158, WINDOW_H - 96, 130, 10, shield_timer / 8.5, (0.26, 0.84, 1.0))
    draw_bar(298, WINDOW_H - 96, 130, 10, max(0.0, 1.0 - dash_cooldown / 1.15), (1.0, 0.78, 0.24))
    draw_bar(438, WINDOW_H - 96, 130, 10, collected_cnt / float(max(1, len(relics))), (1.0, 0.86, 0.22))

    glColor3f(0.93, 0.97, 1.0)
    draw_text(18, WINDOW_H - 28, f"STAGE: {stage_num}/{MAX_STAGES} [{cfg['name']}]   LIVES: {lives}/{MAX_LIVES}   SHIELD: {shield_timer:.1f}s   DASH: {'RDY' if dash_cooldown<=0 else f'{dash_cooldown:.1f}s'}")
    draw_text(18, WINDOW_H - 50, f"RELICS: {collected_cnt}/{len(relics)}   PORTAL: {portal_str}   SCORE: {score}   COMBO: x{max(1, combo)}   TIME: {elapsed_time:.1f}s")
    draw_text(18, WINDOW_H - 72, f"VIEW: {mode_str} [V]   CHEAT: {cheat_str} [C]   STUNNED: {sentinels_stunned}   PAUSE [P]   RESET [R]")

    draw_radar()

    if first_person and game_state == "PLAYING":
        cx, cy = WINDOW_W * 0.5, WINDOW_H * 0.5
        glBegin(GL_LINES)
        glColor3f(1.0, 0.3, 0.3) if cheat_mode and cheat_locked_target else glColor3f(0.3, 0.95, 1.0)
        glVertex2f(cx - 12, cy)
        glVertex2f(cx + 12, cy)
        glVertex2f(cx, cy - 12)
        glVertex2f(cx, cy + 12)
        glEnd()

    if game_state == "STAGE_CLEAR":
        glColor3f(0.2, 1.0, 0.85)
        draw_text(WINDOW_W * 0.5 - 150, WINDOW_H * 0.5 + 15, f"VAULT STAGE {stage_num} ({cfg['name']}) CLEARED!", GLUT_BITMAP_HELVETICA_18)
    elif game_state == "PAUSED":
        glColor3f(1.0, 0.88, 0.30)
        draw_text(WINDOW_W * 0.5 - 55, WINDOW_H * 0.5 + 15, "PAUSED", GLUT_BITMAP_HELVETICA_18)
    elif game_state == "VICTORY":
        glColor3f(0.25, 1.0, 0.55)
        draw_text(WINDOW_W * 0.5 - 155, WINDOW_H * 0.5 + 25, "ALL VAULTS ESCAPED - VICTORY!", GLUT_BITMAP_HELVETICA_18)
        draw_text(WINDOW_W * 0.5 - 120, WINDOW_H * 0.5 - 8, f"FINAL SCORE: {score}   TIME: {elapsed_time:.1f}s  [R]", GLUT_BITMAP_9_BY_15)
    elif game_state == "GAME_OVER":
        glColor3f(1.0, 0.32, 0.32)
        draw_text(WINDOW_W * 0.5 - 75, WINDOW_H * 0.5 + 25, "GAME OVER", GLUT_BITMAP_HELVETICA_18)
        draw_text(WINDOW_W * 0.5 - 120, WINDOW_H * 0.5 - 8, f"SCORE: {score}   PRESS [R] TO RESTART", GLUT_BITMAP_9_BY_15)

    glEnable(GL_DEPTH_TEST)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    setup_camera()
    draw_arena()
    draw_relics_and_portal()
    draw_sentinels()
    draw_player()
    draw_bullets_rings_and_particles()
    draw_hud()
    glutSwapBuffers()


def idle():
    update_game()
    glutPostRedisplay()


# [Member 3 - Muntasir Mubeen | Feature 4: 2D HUD, Bars, Radar & Input Guard]
def keyboard_down(key, x, y):
    global first_person, cheat_mode, game_state, cam_dist
    global cheat_locked_target, cheat_target_label, stuck_timer, unstuck_timer, last_cheat_pos
    key = key.lower()
    if key in (b"v", b"c", b"p", b"r"):
        if key in held_actions:
            return
        held_actions.add(key)
    if key in (b"w", b"a", b"s", b"d", b"q", b"e"):
        keys_down.add(key)

    if key == b"v":
        first_person = not first_person
    elif key == b"c":
        cheat_mode = not cheat_mode
        cheat_locked_target = False
        cheat_target_label = "IDLE"
        stuck_timer = unstuck_timer = 0.0
        last_cheat_pos = player_pos[:]
    elif key == b"p":
        if game_state == "PLAYING":
            game_state = "PAUSED"
        elif game_state == "PAUSED":
            game_state = "PLAYING"
    elif key == b"r":
        reset_game()
    elif key == b"f":
        fire_bullet()
    elif key in (b"-", b"_"):
        cam_dist = min(640.0, cam_dist + 30.0)
    elif key in (b"=", b"+"):
        cam_dist = max(190.0, cam_dist - 30.0)
    elif key == b"\x1b":
        sys.exit(0)


# [Member 3 - Muntasir Mubeen | Feature 4: 2D HUD, Bars, Radar & Input Guard]
def keyboard_up(key, x, y):
    key = key.lower()
    keys_down.discard(key)
    held_actions.discard(key)


# [Member 1 - Kazi Arafat Bin Ibrahim | Feature 3: FP/TP Camera System]
def special_keys(key, x, y):
    global cam_yaw, cam_height
    if key == GLUT_KEY_LEFT:
        cam_yaw = (cam_yaw + 12.0) % 360.0
    elif key == GLUT_KEY_RIGHT:
        cam_yaw = (cam_yaw - 12.0) % 360.0
    elif key == GLUT_KEY_UP:
        cam_height = min(620.0, cam_height + 25.0)
    elif key == GLUT_KEY_DOWN:
        cam_height = max(110.0, cam_height - 25.0)


def mouse_listener(button, state, x, y):
    if state == GLUT_DOWN:
        if button == GLUT_LEFT_BUTTON:
            fire_bullet()
        elif button == GLUT_RIGHT_BUTTON:
            trigger_dash()


def main():
    global quadric
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_W, WINDOW_H)
    glutCreateWindow(b"3D Dungeon Vault: Relic Hunt & Sentinel Patrol")

    glClearColor(0.03, 0.04, 0.08, 1.0)
    glEnable(GL_DEPTH_TEST)
    quadric = gluNewQuadric()

    reset_game()

    glutDisplayFunc(showScreen)
    glutIdleFunc(idle)
    glutKeyboardFunc(keyboard_down)
    glutKeyboardUpFunc(keyboard_up)
    glutSpecialFunc(special_keys)
    glutMouseFunc(mouse_listener)

    glutMainLoop()


if __name__ == "__main__":
    main()