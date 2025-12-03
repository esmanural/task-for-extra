import pygame
import random
import sys

WIDTH = 800
HEIGHT = 600
PLAYER_SIZE = 40
COIN_SIZE = 20
SPEED = 5
GAME_TIME_SECONDS = 60

class Player:
    def __init__(self, x, y, color, controls):
        self.rect = pygame.Rect(x, y, PLAYER_SIZE, PLAYER_SIZE)
        self.color = color
        self.controls = controls
        self.score = 0

    def update(self, keys):
        dx = 0
        dy = 0
        if keys[self.controls["left"]]:
            dx -= SPEED
        if keys[self.controls["right"]]:
            dx += SPEED
        if keys[self.controls["up"]]:
            dy -= SPEED
        if keys[self.controls["down"]]:
            dy += SPEED
        self.rect.x = max(0, min(WIDTH - PLAYER_SIZE, self.rect.x + dx))
        self.rect.y = max(0, min(HEIGHT - PLAYER_SIZE, self.rect.y + dy))

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)

def random_coin_rect():
    x = random.randint(0, WIDTH - COIN_SIZE)
    y = random.randint(0, HEIGHT - COIN_SIZE)
    return pygame.Rect(x, y, COIN_SIZE, COIN_SIZE)

def draw_coin(surface, rect):
    pygame.draw.ellipse(surface, (255, 215, 0), rect)

def draw_hud(surface, font, p1, p2, time_left):
    text = f"P1: {p1.score}    P2: {p2.score}    Time: {time_left}s"
    surf = font.render(text, True, (255, 255, 255))
    surface.blit(surf, (20, 20))

def draw_center_text(surface, font, text):
    surf = font.render(text, True, (255, 255, 255))
    rect = surf.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    surface.blit(surf, rect)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Simple Pygame Multiplayer")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 32)

    controls_p1 = {"up": pygame.K_w, "down": pygame.K_s, "left": pygame.K_a, "right": pygame.K_d}
    controls_p2 = {"up": pygame.K_UP, "down": pygame.K_DOWN, "left": pygame.K_LEFT, "right": pygame.K_RIGHT}

    p1 = Player(100, HEIGHT // 2, (200, 50, 50), controls_p1)
    p2 = Player(WIDTH - 140, HEIGHT // 2, (50, 50, 200), controls_p2)

    coin = random_coin_rect()
    start_ticks = pygame.time.get_ticks()
    game_over = False

    print("Controls: P1=WASD, P2=Arrow Keys. R=Restart, Esc=Quit")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if game_over and event.key == pygame.K_r:
                    p1 = Player(100, HEIGHT // 2, (200, 50, 50), controls_p1)
                    p2 = Player(WIDTH - 140, HEIGHT // 2, (50, 50, 200), controls_p2)
                    coin = random_coin_rect()
                    start_ticks = pygame.time.get_ticks()
                    game_over = False

        keys = pygame.key.get_pressed()
        if not game_over:
            p1.update(keys)
            p2.update(keys)
            if p1.rect.colliderect(coin):
                p1.score += 1
                coin = random_coin_rect()
            elif p2.rect.colliderect(coin):
                p2.score += 1
                coin = random_coin_rect()

        elapsed_ms = pygame.time.get_ticks() - start_ticks
        remaining = max(0, GAME_TIME_SECONDS - elapsed_ms // 1000)
        if remaining == 0 and not game_over:
            game_over = True

        screen.fill((20, 20, 20))
        draw_coin(screen, coin)
        p1.draw(screen)
        p2.draw(screen)
        draw_hud(screen, font, p1, p2, remaining)

        if game_over:
            if p1.score > p2.score:
                msg = "Time up! P1 wins. Press R to restart"
            elif p2.score > p1.score:
                msg = "Time up! P2 wins. Press R to restart"
            else:
                msg = "Time up! Draw. Press R to restart"
            draw_center_text(screen, font, msg)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()

