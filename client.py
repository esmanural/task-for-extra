import socket
import threading
import json
import pygame
import sys

WIDTH = 800
HEIGHT = 600
PLAYER_SIZE = 40
COIN_SIZE = 20

class Client:
    def __init__(self, host="127.0.0.1", port=50007):
        self.host = host
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((self.host, self.port))
        self.player_id = None
        self.state = None
        self.state_lock = threading.Lock()
        self.running = True

    def recv_loop(self):
        buffer = b""
        while self.running:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    self.running = False
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    if not line:
                        continue
                    try:
                        msg = json.loads(line.decode())
                    except Exception:
                        continue
                    if msg.get("type") == "assign":
                        self.player_id = msg.get("player_id")
                    elif msg.get("type") == "state":
                        with self.state_lock:
                            self.state = msg
            except Exception:
                self.running = False
                break

    def send_input(self, up, down, left, right):
        try:
            msg = json.dumps({"type": "input", "up": up, "down": down, "left": left, "right": right}).encode() + b"\n"
            self.sock.sendall(msg)
        except Exception:
            self.running = False

    def send_restart(self):
        try:
            msg = json.dumps({"type": "restart"}).encode() + b"\n"
            self.sock.sendall(msg)
        except Exception:
            self.running = False

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass

def draw_coin(surface, rect):
    pygame.draw.ellipse(surface, (255, 215, 0), rect)

def draw_hud(surface, font, p1_score, p2_score, remaining):
    text = f"P1: {p1_score}    P2: {p2_score}    Time: {remaining}s"
    surf = font.render(text, True, (255, 255, 255))
    surface.blit(surf, (20, 20))

def draw_center_text(surface, font, text):
    surf = font.render(text, True, (255, 255, 255))
    rect = surf.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    surface.blit(surf, rect)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Pygame Client")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 32)

    client = Client()
    t = threading.Thread(target=client.recv_loop, daemon=True)
    t.start()

    controls_p1 = {"up": pygame.K_w, "down": pygame.K_s, "left": pygame.K_a, "right": pygame.K_d}
    controls_p2 = {"up": pygame.K_UP, "down": pygame.K_DOWN, "left": pygame.K_LEFT, "right": pygame.K_RIGHT}

    running = True
    while running and client.running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
        keys = pygame.key.get_pressed()
        if client.player_id == 0:
            up = keys[controls_p1["up"]]
            down = keys[controls_p1["down"]]
            left = keys[controls_p1["left"]]
            right = keys[controls_p1["right"]]
        else:
            up = keys[controls_p2["up"]]
            down = keys[controls_p2["down"]]
            left = keys[controls_p2["left"]]
            right = keys[controls_p2["right"]]
        client.send_input(bool(up), bool(down), bool(left), bool(right))

        screen.fill((20, 20, 20))
        with client.state_lock:
            st = client.state
        if st is None:
            draw_center_text(screen, font, "Baglaniyor...")
        else:
            p1 = st["players"][0]
            p2 = st["players"][1]
            coin = st["coin"]
            remaining = st["remaining"]
            game_over = st["game_over"]
            winner = st["winner"]
            pygame.draw.rect(screen, (200, 50, 50), pygame.Rect(p1["x"], p1["y"], PLAYER_SIZE, PLAYER_SIZE))
            pygame.draw.rect(screen, (50, 50, 200), pygame.Rect(p2["x"], p2["y"], PLAYER_SIZE, PLAYER_SIZE))
            draw_coin(screen, pygame.Rect(coin["x"], coin["y"], COIN_SIZE, COIN_SIZE))
            draw_hud(screen, font, p1["score"], p2["score"], remaining)
            if game_over:
                if winner == 1:
                    msg = "Sure doldu! P1 kazandi. R ile yeniden baslat"
                elif winner == 2:
                    msg = "Sure doldu! P2 kazandi. R ile yeniden baslat"
                else:
                    msg = "Sure doldu! Berabere. R ile yeniden baslat"
                draw_center_text(screen, font, msg)
                if keys[pygame.K_r]:
                    client.send_restart()

        pygame.display.flip()
        clock.tick(60)

    client.close()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()

