"""
Brick Blaster - a simple Breakout-style game using pygame.

Controls:
  - Left/Right arrows or A/D to move paddle
  - Space to launch the ball (when stuck)
  - R to restart after game over or win
  - Esc to quit

Dependencies:
  pip install pygame
"""

import pygame
import random
import sys

# --- Constants ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

PADDLE_WIDTH = 120
PADDLE_HEIGHT = 16
PADDLE_Y_OFFSET = 40
PADDLE_SPEED = 8

BALL_RADIUS = 8
BALL_SPEED = 5

BRICK_ROWS = 6
BRICK_COLUMNS = 10
BRICK_WIDTH = 72
BRICK_HEIGHT = 28
BRICK_PADDING = 8
BRICK_OFFSET_TOP = 60
BRICK_OFFSET_LEFT = 32

INITIAL_LIVES = 3

# Colors
WHITE = (255, 255, 255)
BLACK = (10, 10, 10)
GREY = (180, 180, 180)
RED = (220, 60, 60)
GREEN = (60, 180, 80)
BLUE = (60, 120, 220)
YELLOW = (240, 200, 40)
PURPLE = (160, 60, 200)
ORANGE = (255, 140, 0)
COLORS = [RED, ORANGE, YELLOW, GREEN, BLUE, PURPLE]


# --- Classes ---
class Paddle:
    def __init__(self, rect):
        self.rect = rect
        self.speed = PADDLE_SPEED

    def move(self, dx):
        self.rect.x += dx
        # keep inside screen
        self.rect.x = max(0, min(self.rect.x, SCREEN_WIDTH - self.rect.width))

    def draw(self, surface):
        pygame.draw.rect(surface, GREY, self.rect)
        pygame.draw.rect(surface, WHITE, self.rect, 2)


class Ball:
    def __init__(self, x, y, radius=BALL_RADIUS):
        self.x = x
        self.y = y
        self.radius = radius
        # velocity as floating point
        self.vx = 0
        self.vy = 0
        self.stuck = True  # stuck on paddle before launch

    def launch(self):
        if self.stuck:
            # randomize a bit on launch
            angle = random.uniform(-1.0, 1.0)
            self.vx = BALL_SPEED * angle
            self.vy = -abs(BALL_SPEED)
            self.stuck = False

    def update(self):
        if not self.stuck:
            self.x += self.vx
            self.y += self.vy

            # wall collisions (left/right)
            if self.x - self.radius <= 0:
                self.x = self.radius
                self.vx = -self.vx
            elif self.x + self.radius >= SCREEN_WIDTH:
                self.x = SCREEN_WIDTH - self.radius
                self.vx = -self.vx

            # top collision
            if self.y - self.radius <= 0:
                self.y = self.radius
                self.vy = -self.vy

    def rect(self):
        return pygame.Rect(int(self.x - self.radius), int(self.y - self.radius),
                           int(self.radius * 2), int(self.radius * 2))

    def draw(self, surface):
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, BLACK, (int(self.x), int(self.y)), self.radius, 2)


class Brick:
    def __init__(self, x, y, w, h, color, hits=1):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = color
        self.hits = hits  # how many hits required
        self.alive = True

    def hit(self):
        self.hits -= 1
        if self.hits <= 0:
            self.alive = False

    def draw(self, surface):
        if not self.alive:
            return
        pygame.draw.rect(surface, self.color, self.rect)
        pygame.draw.rect(surface, BLACK, self.rect, 2)


class BrickWall:
    def __init__(self, rows, cols):
        self.bricks = []
        for row in range(rows):
            for col in range(cols):
                x = BRICK_OFFSET_LEFT + col * (BRICK_WIDTH + BRICK_PADDING)
                y = BRICK_OFFSET_TOP + row * (BRICK_HEIGHT + BRICK_PADDING)
                color = COLORS[row % len(COLORS)]
                # optionally give top rows more hits
                hits = 1 + (row // 2)  # top rows stronger
                self.bricks.append(Brick(x, y, BRICK_WIDTH, BRICK_HEIGHT, color, hits))

    def draw(self, surface):
        for b in self.bricks:
            if b.alive:
                b.draw(surface)

    def remaining(self):
        return sum(1 for b in self.bricks if b.alive)


# --- Helper functions ---
def clamp(n, a, b):
    return max(a, min(n, b))


def ball_paddle_collision(ball: Ball, paddle: Paddle):
    # If ball overlaps paddle rect, reflect and adjust vx depending on hit position
    r = ball.rect()
    if r.colliderect(paddle.rect):
        # place ball above paddle
        ball.y = paddle.rect.top - ball.radius
        ball.vy = -abs(ball.vy)
        # adjust vx proportionally to where it hit the paddle
        offset = (ball.x - paddle.rect.centerx) / (paddle.rect.width / 2)
        ball.vx += offset * 2  # tweak factor for control
        # clamp horizontal speed so ball doesn't get too fast in x
        max_vx = 8
        ball.vx = clamp(ball.vx, -max_vx, max_vx)


def ball_brick_collision(ball: Ball, bricks):
    r = ball.rect()
    for brick in bricks:
        if brick.alive and r.colliderect(brick.rect):
            # Determine collision side
            overlap_left = r.right - brick.rect.left
            overlap_right = brick.rect.right - r.left
            overlap_top = r.bottom - brick.rect.top
            overlap_bottom = brick.rect.bottom - r.top

            # Find minimum overlap direction
            min_overlap = min(overlap_left, overlap_right, overlap_top, overlap_bottom)

            if min_overlap == overlap_left:
                # hit from left
                ball.x -= overlap_left
                ball.vx = -abs(ball.vx)
            elif min_overlap == overlap_right:
                ball.x += overlap_right
                ball.vx = abs(ball.vx)
            elif min_overlap == overlap_top:
                ball.y -= overlap_top
                ball.vy = -abs(ball.vy)
            else:
                ball.y += overlap_bottom
                ball.vy = abs(ball.vy)

            brick.hit()
            return True  # only one brick per frame
    return False


# --- Main Game ---
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Brick Blaster")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 24)
    big_font = pygame.font.SysFont("arial", 48)

    def new_game():
        paddle_rect = pygame.Rect((SCREEN_WIDTH - PADDLE_WIDTH) // 2,
                                  SCREEN_HEIGHT - PADDLE_Y_OFFSET,
                                  PADDLE_WIDTH, PADDLE_HEIGHT)
        paddle = Paddle(paddle_rect)
        ball = Ball(paddle.rect.centerx, paddle.rect.top - BALL_RADIUS - 1)
        ball.stuck = True
        wall = BrickWall(BRICK_ROWS, BRICK_COLUMNS)
        score = 0
        lives = INITIAL_LIVES
        return paddle, ball, wall, score, lives

    paddle, ball, wall, score, lives = new_game()
    running = True
    game_state = "start"  # start, playing, game_over, win

    while running:
        dt = clock.tick(FPS)
        # --- events ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    if game_state == "playing":
                        ball.launch()
                    elif game_state == "start":
                        game_state = "playing"
                        ball.launch()
                    elif game_state in ("game_over", "win"):
                        # restart
                        paddle, ball, wall, score, lives = new_game()
                        game_state = "start"
                elif event.key == pygame.K_r:
                    paddle, ball, wall, score, lives = new_game()
                    game_state = "start"

        # --- input ---
        keys = pygame.key.get_pressed()
        dx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -paddle.speed
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = paddle.speed
        paddle.move(dx)

        # if ball is stuck to paddle, follow paddle
        if ball.stuck:
            ball.x = paddle.rect.centerx
            ball.y = paddle.rect.top - ball.radius - 1

        # --- update ---
        if game_state == "playing":
            ball.update()
            ball_paddle_collision(ball, paddle)
            if ball_brick_collision(ball, wall.bricks):
                score += 10  # each brick hit worth 10
            # ball fell below screen
            if ball.y - ball.radius > SCREEN_HEIGHT:
                lives -= 1
                if lives <= 0:
                    game_state = "game_over"
                else:
                    # reset ball stuck to paddle
                    ball.stuck = True
                    ball.vx = 0
                    ball.vy = 0
                    ball.x = paddle.rect.centerx
                    ball.y = paddle.rect.top - ball.radius - 1

            if wall.remaining() == 0:
                game_state = "win"

        # --- draw ---
        screen.fill(BLACK)
        # draw HUD
        hud = font.render(f"Score: {score}   Lives: {lives}   Bricks: {wall.remaining()}", True, WHITE)
        screen.blit(hud, (16, 12))

        # draw game objects
        paddle.draw(screen)
        ball.draw(screen)
        wall.draw(screen)

        # center text overlays
        if game_state == "start":
            hint = big_font.render("Press SPACE to launch!", True, WHITE)
            screen.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))
        elif game_state == "game_over":
            over = big_font.render("GAME OVER", True, RED)
            s = font.render("Press R to restart or ESC to quit", True, WHITE)
            screen.blit(over, over.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30)))
            screen.blit(s, s.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20)))
            final = font.render(f"Final score: {score}", True, WHITE)
            screen.blit(final, final.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60)))
        elif game_state == "win":
            win = big_font.render("YOU WIN!", True, GREEN)
            s = font.render("Press R to play again or ESC to quit", True, WHITE)
            screen.blit(win, win.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30)))
            screen.blit(s, s.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20)))
            final = font.render(f"Final score: {score}", True, WHITE)
            screen.blit(final, final.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60)))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
