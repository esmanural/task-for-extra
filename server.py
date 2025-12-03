import socket
import threading
import json
import time
import random

WIDTH = 800
HEIGHT = 600
PLAYER_SIZE = 40
COIN_SIZE = 20
SPEED = 5
GAME_TIME_SECONDS = 60

class Server:
    def __init__(self, host="0.0.0.0", port=50007):
        self.host = host
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((self.host, self.port))
        self.sock.listen(2)
        self.clients = []
        self.client_locks = {}
        self.inputs = [{"up": False, "down": False, "left": False, "right": False}, {"up": False, "down": False, "left": False, "right": False}]
        self.players = [{"x": 100, "y": HEIGHT // 2, "score": 0}, {"x": WIDTH - 140, "y": HEIGHT // 2, "score": 0}]
        self.coin = self.random_coin()
        self.game_over = False
        self.restart_requested = False
        self.start_time = time.time()
        self.state_lock = threading.Lock()

    def random_coin(self):
        return {"x": random.randint(0, WIDTH - COIN_SIZE), "y": random.randint(0, HEIGHT - COIN_SIZE)}

    def handle_client(self, conn, addr, player_id):
        try:
            assign_msg = json.dumps({"type": "assign", "player_id": player_id}).encode() + b"\n"
            conn.sendall(assign_msg)
            buffer = b""
            while True:
                chunk = conn.recv(4096)
                if not chunk:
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
                    if msg.get("type") == "input":
                        with self.state_lock:
                            for k in ("up", "down", "left", "right"):
                                v = bool(msg.get(k, False))
                                self.inputs[player_id][k] = v
                    elif msg.get("type") == "restart":
                        with self.state_lock:
                            self.restart_requested = True
        finally:
            with self.state_lock:
                try:
                    conn.close()
                except Exception:
                    pass
                self.clients = [c for c in self.clients if c[0] is not conn]

    def update_game(self):
        with self.state_lock:
            if not self.game_over:
                for i in range(2):
                    dx = 0
                    dy = 0
                    if self.inputs[i]["left"]:
                        dx -= SPEED
                    if self.inputs[i]["right"]:
                        dx += SPEED
                    if self.inputs[i]["up"]:
                        dy -= SPEED
                    if self.inputs[i]["down"]:
                        dy += SPEED
                    self.players[i]["x"] = max(0, min(WIDTH - PLAYER_SIZE, self.players[i]["x"] + dx))
                    self.players[i]["y"] = max(0, min(HEIGHT - PLAYER_SIZE, self.players[i]["y"] + dy))
                for i in range(2):
                    px = self.players[i]["x"]
                    py = self.players[i]["y"]
                    if px + PLAYER_SIZE > self.coin["x"] and px < self.coin["x"] + COIN_SIZE and py + PLAYER_SIZE > self.coin["y"] and py < self.coin["y"] + COIN_SIZE:
                        self.players[i]["score"] += 1
                        self.coin = self.random_coin()
                elapsed = int(time.time() - self.start_time)
                remaining = max(0, GAME_TIME_SECONDS - elapsed)
                if remaining == 0:
                    self.game_over = True
            else:
                if self.restart_requested:
                    self.players = [{"x": 100, "y": HEIGHT // 2, "score": 0}, {"x": WIDTH - 140, "y": HEIGHT // 2, "score": 0}]
                    self.inputs = [{"up": False, "down": False, "left": False, "right": False}, {"up": False, "down": False, "left": False, "right": False}]
                    self.coin = self.random_coin()
                    self.start_time = time.time()
                    self.game_over = False
                    self.restart_requested = False

    def current_state(self):
        with self.state_lock:
            elapsed = int(time.time() - self.start_time)
            remaining = max(0, GAME_TIME_SECONDS - elapsed)
            winner = None
            if self.game_over:
                if self.players[0]["score"] > self.players[1]["score"]:
                    winner = 1
                elif self.players[1]["score"] > self.players[0]["score"]:
                    winner = 2
            return {
                "type": "state",
                "players": self.players,
                "coin": self.coin,
                "remaining": remaining,
                "game_over": self.game_over,
                "winner": winner,
            }

    def broadcast_state(self):
        msg = json.dumps(self.current_state()).encode() + b"\n"
        dead = []
        for conn, pid in list(self.clients):
            try:
                conn.sendall(msg)
            except Exception:
                dead.append(conn)
        if dead:
            with self.state_lock:
                self.clients = [c for c in self.clients if c[0] not in dead]
                for d in dead:
                    try:
                        d.close()
                    except Exception:
                        pass

    def run(self):
        while len(self.clients) < 2:
            conn, addr = self.sock.accept()
            player_id = len(self.clients)
            self.clients.append((conn, player_id))
            t = threading.Thread(target=self.handle_client, args=(conn, addr, player_id), daemon=True)
            t.start()
        while True:
            self.update_game()
            self.broadcast_state()
            time.sleep(1 / 30)

if __name__ == "__main__":
    Server().run()

