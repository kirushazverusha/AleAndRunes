# ============================================================
#  DISCORD_RPC.PY — статус игры в профиле Discord (Rich Presence)
#  Расположение: game/media/discord_rpc.py
# ============================================================

import time

try:
    from pypresence import Presence
except ImportError:
    Presence = None


class DiscordRPC:
    def __init__(self, client_id):
        self.client_id = str(client_id).strip()
        self.rpc = None
        self.connected = False
        self.start_time = int(time.time())
        self.last_update = 0.0
        self.last_payload = None

        if Presence is None or not self.client_id or self.client_id == "YOUR_CLIENT_ID":
            return

        try:
            self.rpc = Presence(self.client_id)
            self.rpc.connect()
            self.connected = True
        except Exception:
            self.rpc = None
            self.connected = False

    def update(self, state):
        """Обновляет статус в Discord не чаще раза в 5 секунд."""
        if not self.connected or self.rpc is None:
            return

        now = time.time()
        if now - self.last_update < 5.0:
            return
        self.last_update = now

        mode = state.game_mode
        if mode == "prepare":
            details = "В главном меню"
            status_text = "Готовится к защите таверны"
        elif mode == "shop":
            details = "В лавке"
            status_text = "Улучшает руны и таверну"
        elif mode == "bestiary":
            details = "Читает Бестиарий"
            status_text = "Изучает монстров и рецепты"
        elif mode == "win":
            details = "Победа! Таверна выстояла"
            status_text = f"Пройдено волн: {state.wave_number}"
        elif mode == "lose":
            details = "Поражение — таверна пала"
            status_text = f"Дошёл до волны {state.wave_number}"
        else:
            details = f"Волна {state.wave_number} | Таверна: {state.tavern_hp}/{state.max_tavern_hp} HP"
            status_text = "Обороняет таверну" if state.wave_in_progress else "Расставляет руны"

        payload = (details, status_text)
        if payload == self.last_payload:
            return
        self.last_payload = payload

        try:
            self.rpc.update(
                details=details,
                state=status_text,
                start=self.start_time,
                large_image="3097122",
                large_text="Ale & Runes",
            )
        except Exception:
            self.connected = False

    def close(self):
        if self.connected and self.rpc is not None:
            try:
                self.rpc.close()
            except Exception:
                pass
            self.connected = False
