import pygame
import random
import math
SCREEN_W, SCREEN_H = 400, 600
FPS            = 60
GRAVITY        = 0.28
FLAP_STRENGTH  = -6.8
PIPE_SPEED     = 3
GAP_SIZE       = 165
PIPE_WIDTH     = 58
SKY_TOP, SKY_BTN = (10, 18, 40), (30, 55, 100)
PIPE_CLR, PIPE_EDGE, PIPE_CAP = (20, 200, 110), (10, 150, 80), (15, 220, 100)
BIRD_BODY, BIRD_WING = (255, 210, 40), (255, 170, 20)
PATH_CLR, DANGER_CLR = (80, 160, 255), (255, 60, 60)
def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))
def draw_rounded_rect(surf, color, rect, r, alpha=255):
    s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(s, (*color[:3], alpha), (0,0,rect[2],rect[3]), border_radius=r)
    surf.blit(s, (rect[0], rect[1]))
class Pipe:
    def __init__(self):
        gap_y = random.randint(120, SCREEN_H - 180 - GAP_SIZE)
        self.x = SCREEN_W + 80
        self.gap_top, self.gap_bottom = gap_y, gap_y + GAP_SIZE
        self.passed = False

    def update(self):
        self.x -= PIPE_SPEED

    def draw(self, surf):
        cap_h, cap_w = 18, PIPE_WIDTH + 10
        # Fix: Iterate through parts as (rect, is_top)
        parts = [((self.x, 0, PIPE_WIDTH, self.gap_top), True),
                 ((self.x, self.gap_bottom, PIPE_WIDTH, SCREEN_H - self.gap_bottom), False)]
        
        for (rx, ry, rw, rh), is_top in parts:
            pygame.draw.rect(surf, PIPE_CLR, (rx, ry, rw, rh))
            pygame.draw.rect(surf, PIPE_EDGE, (rx, ry, rw, rh), 2)
            # Draw Caps
            cx = rx - (cap_w - PIPE_WIDTH) // 2
            cy = (self.gap_top - cap_h) if is_top else self.gap_bottom
            pygame.draw.rect(surf, PIPE_CAP, (cx, cy, cap_w, cap_h), border_radius=4)
            pygame.draw.rect(surf, PIPE_EDGE, (cx, cy, cap_w, cap_h), 2, border_radius=4)

# --- BIRD CLASS ---
class Bird:
    def __init__(self):
        self.x, self.y, self.vy = 80, SCREEN_H // 2, 0
        self.angle = 0

    def flap(self): self.vy = FLAP_STRENGTH

    def update(self):
        self.vy += GRAVITY
        self.y += self.vy
        self.angle = max(-30, min(90, self.vy * 5))

    def draw(self, surf):
        # Simple bird rendering
        pygame.draw.circle(surf, BIRD_BODY, (int(self.x), int(self.y)), 15)
        pygame.draw.polygon(surf, (255, 100, 0), [(self.x+10, self.y-5), (self.x+22, self.y), (self.x+10, self.y+5)])

# --- AI ALGORITHM: FORWARD STATE PROJECTION ---
def draw_ai_path(surf, bird, pipes):
    ty, tv = bird.y, bird.vy
    pts_safe, pts_danger = [], []
    is_danger = False

    for i in range(1, 50): # Lookahead 50 frames
        tv += GRAVITY
        ty += tv
        px = bird.x + i * PIPE_SPEED
        
        # Check Collision in future state
        hit = (ty > SCREEN_H - 60 or ty < 0)
        for p in pipes:
            if p.x <= px <= p.x + PIPE_WIDTH:
                if ty < p.gap_top or ty > p.gap_bottom: hit = True
        
        if hit: is_danger = True
        
        if is_danger: pts_danger.append((int(px), int(ty)))
        else: pts_safe.append((int(px), int(ty)))

    if len(pts_safe) > 1: pygame.draw.lines(surf, PATH_CLR, False, pts_safe, 2)
    if len(pts_danger) > 1: pygame.draw.lines(surf, DANGER_CLR, False, pts_danger, 2)

# --- MAIN GAME ENGINE ---
class FlappyAI:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 24, bold=True)
        self.reset()

    def reset(self):
        self.bird = Bird()
        self.pipes = [Pipe()]
        self.score, self.active, self.dead = 0, False, False

    def run(self):
        while True:
            # Background Gradient
            for y in range(SCREEN_H):
                c = lerp_color(SKY_TOP, SKY_BTN, y/SCREEN_H)
                pygame.draw.line(self.screen, c, (0, y), (SCREEN_W, y))

            for event in pygame.event.get():
                if event.type == pygame.QUIT: return
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    if self.dead: self.reset()
                    else:
                        self.active = True
                        self.bird.flap()

            if self.active and not self.dead:
                self.bird.update()
                for p in self.pipes:
                    p.update()
                    if not p.passed and p.x < self.bird.x:
                        p.passed = True
                        self.score += 1
                    # Collision
                    t_rect, b_rect = pygame.Rect(p.x, 0, PIPE_WIDTH, p.gap_top), pygame.Rect(p.x, p.gap_bottom, PIPE_WIDTH, SCREEN_H)
                    if pygame.Rect(self.bird.x-12, self.bird.y-12, 24, 24).colliderect(t_rect) or \
                       pygame.Rect(self.bird.x-12, self.bird.y-12, 24, 24).colliderect(b_rect): self.dead = True

                if self.pipes[-1].x < SCREEN_W - 200: self.pipes.append(Pipe())
                self.pipes = [p for p in self.pipes if p.x > -PIPE_WIDTH]
                if self.bird.y > SCREEN_H or self.bird.y < 0: self.dead = True

                draw_ai_path(self.screen, self.bird, self.pipes)

            for p in self.pipes: p.draw(self.screen)
            self.bird.draw(self.screen)

            # UI
            score_txt = self.font.render(f"Score: {self.score}", True, (255, 255, 255))
            self.screen.blit(score_txt, (15, 15))
            if not self.active:
                msg = self.font.render("SPACE TO START", True, (255, 210, 40))
                self.screen.blit(msg, (SCREEN_W//2 - 80, SCREEN_H//2))

            pygame.display.flip()
            self.clock.tick(FPS)

if __name__ == "__main__":
    FlappyAI().run()