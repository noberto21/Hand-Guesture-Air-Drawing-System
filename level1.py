import pygame
import random
import cv2
import mediapipe as mp

# ===================== INIT =====================
pygame.init()

RED = (220, 50, 50)
GREEN = (0, 200, 0)
BLUE = (20, 20, 60)
GRAY = (120, 120, 120)
WHITE = (255, 255, 255)

WIDTH, HEIGHT = 600, 600
GRID = 30

Snake_Window = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Gesture AI Snake Game")

Clock = pygame.time.Clock()
Font = pygame.font.SysFont("consolas", 26, bold=True)

# ===================== STATES =====================
PLAYING = "PLAYING"
PAUSED = "PAUSED"
GAME_OVER = "GAME_OVER"

# ===================== UI =====================
def text(msg, color, x, y):
    Snake_Window.blit(Font.render(msg, True, color), (x, y))

def draw_grid():
    for x in range(0, WIDTH, GRID):
        pygame.draw.line(Snake_Window, (30, 30, 90), (x, 50), (x, HEIGHT))
    for y in range(50, HEIGHT, GRID):
        pygame.draw.line(Snake_Window, (30, 30, 90), (0, y), (WIDTH, y))

def draw_snake(body):
    for x, y in body:
        pygame.draw.rect(Snake_Window, RED, [x, y, GRID, GRID], border_radius=8)

def draw_food(x, y):
    pygame.draw.circle(Snake_Window, GREEN, (x + 15, y + 15), 14)
    pygame.draw.circle(Snake_Window, WHITE, (x + 10, y + 10), 3)

# ===================== GESTURE AI =====================
def classify_gesture(lm):
    fingers = {
        "thumb": lm.landmark[4].x < lm.landmark[3].x,
        "index": lm.landmark[8].y < lm.landmark[6].y,
        "middle": lm.landmark[12].y < lm.landmark[10].y,
        "ring": lm.landmark[16].y < lm.landmark[14].y,
        "pinky": lm.landmark[20].y < lm.landmark[18].y,
    }

    if not any(fingers.values()):
        return "FIST"
    if all(fingers.values()):
        return "PALM"
    if fingers["index"] and not any([fingers["middle"], fingers["ring"], fingers["pinky"]]):
        return "POINT"
    if fingers["index"] and fingers["middle"] and not fingers["ring"]:
        return "VICTORY"
    if fingers["thumb"] and fingers["pinky"]:
        return "CALL"

    return "UNKNOWN"

# ===================== GAME LOOP =====================
def Game_loop():

    # -------- Game Data --------
    x, y = 100, 100
    dx, dy = 0, 0
    snake = []
    length = 1

    food_x = random.randint(2, 18) * GRID
    food_y = random.randint(2, 18) * GRID

    score = 0
    fps = 15
    dead_zone = 40
    direction = None

    state = PLAYING
    restart_cooldown = pygame.time.get_ticks()

    # -------- Camera --------
    cam = cv2.VideoCapture(0)
    mpHands = mp.solutions.hands.Hands(
        max_num_hands=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6
    )

    running = True

    while running:

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # ================= CAMERA & AI (ALWAYS RUNS) =================
        ret, img = cam.read()
        if not ret:
            continue

        image = cv2.flip(cv2.resize(img, (WIDTH, HEIGHT)), 1)
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        result = mpHands.process(rgb)

        gesture = "UNKNOWN"

        if result.multi_hand_landmarks:
            lm = result.multi_hand_landmarks[0]
            gesture = classify_gesture(lm)

            tip = lm.landmark[8]
            cx, cy = WIDTH // 2, HEIGHT // 2
            px, py = int(tip.x * WIDTH), int(tip.y * HEIGHT)
            ddx, ddy = px - cx, py - cy

            # -------- STATE TRANSITIONS --------
            if gesture == "FIST":
                state = PAUSED
            elif gesture == "PALM" and state == PAUSED:
                state = PLAYING
            elif gesture == "CALL" and state == GAME_OVER:
                if pygame.time.get_ticks() - restart_cooldown > 1200:
                    return Game_loop()

            # -------- DIRECTION CONTROL --------
            if gesture == "POINT" and state == PLAYING:
                if abs(ddx) > abs(ddy):
                    if ddx > dead_zone and direction != "RIGHT":
                        dx, dy = 3, 0
                        direction = "RIGHT"
                    elif ddx < -dead_zone and direction != "LEFT":
                        dx, dy = -3, 0
                        direction = "LEFT"
                else:
                    if ddy > dead_zone and direction != "UP":
                        dx, dy = 0, 3
                        direction = "UP"
                    elif ddy < -dead_zone and direction != "DOWN":
                        dx, dy = 0, -3
                        direction = "DOWN"

            if gesture == "VICTORY":
                fps = 40

        # ================= GAME LOGIC =================
        if state == PLAYING:
            x += dx
            y += dy

            if abs(x - food_x) < GRID and abs(y - food_y) < GRID:
                food_x = random.randint(2, 18) * GRID
                food_y = random.randint(2, 18) * GRID
                score += 5
                length += 5
                fps = min(15 + score // 10, 40)

            head = [x, y]
            snake.append(head)
            if len(snake) > length:
                del snake[0]

            if head in snake[:-1] or x < 0 or x > 570 or y < 50 or y > 570:
                state = GAME_OVER
                restart_cooldown = pygame.time.get_ticks()

        # ================= DRAW =================
        Snake_Window.fill(BLUE)
        draw_grid()

        hud = pygame.Surface((WIDTH, 50), pygame.SRCALPHA)
        hud.fill((0, 0, 0, 150))
        Snake_Window.blit(hud, (0, 0))

        text(f"Score: {score}", WHITE, 10, 12)
        text(f"Gesture: {gesture}", WHITE, 360, 12)

        draw_snake(snake)
        draw_food(food_x, food_y)

        if state == PAUSED:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            Snake_Window.blit(overlay, (0, 0))
            text("PAUSED ✊ → ✋", WHITE, 200, 300)

        if state == GAME_OVER:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(200)
            overlay.fill((0, 0, 0))
            Snake_Window.blit(overlay, (0, 0))
            text("GAME OVER", WHITE, 220, 260)
            text("🤙 CALL gesture to restart", WHITE, 160, 310)

        pygame.display.update()
        cv2.imshow("Hand", image)
        cv2.waitKey(1)
        Clock.tick(fps)

    cam.release()
    cv2.destroyAllWindows()
    pygame.quit()

# ===================== START =====================
Game_loop()
