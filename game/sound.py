# sound.py — звуки эффектов + музыка меню.
# enabled — вкл/выкл (клавиша M).
# sfx_volume / music_volume — общая громкость игры, меняется ползунками
# в настройках (и из главного меню, и из меню паузы — значения одни и те же).

import os
import pygame

# Корень проекта — на уровень выше папки game/.
# Благодаря этому звуки находятся даже если игру запустили не из корня.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SoundManager:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        self.last_played = {}
        self.music_playing = False
        self.music_path = os.path.join(PROJECT_ROOT, "assets", "music", "menu_theme.wav")

        # Общая громкость (0..1) — стартуем с дефолта,
        # main.py сразу перезапишет значениями из сохранения
        self.sfx_volume = 0.8
        self.music_volume = 0.5

        # Базовая громкость каждого звука (0..1) — итог = базовая * sfx_volume
        self.volumes = {
            "click": 0.4,
            "shot": 0.5,
            "death": 0.6,
            "tavern_hit": 0.9,
            "coin": 0.6,
            "win": 0.8,
            "lose": 0.9,
        }

        # Кулдауны (мс) — анти-спам
        self.cooldown_ms = {
            "click": 100,
            "shot": 60,
            "death": 80,
            "tavern_hit": 100,
            "coin": 0,
            "win": 0,
            "lose": 0,
        }

        try:
            pygame.mixer.init()
        except Exception as e:
            print(f"[Sound] Микшер недоступен, звук отключён: {e}")
            return

        for name in ["click", "shot", "death", "tavern_hit", "coin", "win", "lose"]:
            path = os.path.join(PROJECT_ROOT, "assets", "sounds", f"{name}.wav")
            try:
                self.sounds[name] = pygame.mixer.Sound(path)
                self.sounds[name].set_volume(self.volumes.get(name, 1.0) * self.sfx_volume)
            except Exception as e:
                print(f"[Sound] Не загрузился {name}.wav: {e}")
                self.sounds[name] = None
            self.last_played[name] = 0

    def set_sfx_volume(self, value):
        """Общая громкость звуков (0..1). Применяется ко всем эффектам сразу."""
        self.sfx_volume = max(0.0, min(1.0, value))
        for name, snd in self.sounds.items():
            if snd is not None:
                snd.set_volume(self.volumes.get(name, 1.0) * self.sfx_volume)

    def set_music_volume(self, value):
        """Общая громкость музыки (0..1). Применяется сразу, даже пока играет."""
        self.music_volume = max(0.0, min(1.0, value))
        try:
            pygame.mixer.music.set_volume(self.music_volume)
        except Exception:
            pass

    def play(self, name, now_ms):
        """Проиграть звук name. now_ms — pygame.time.get_ticks()."""
        if not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is None:
            return
        cooldown = self.cooldown_ms.get(name, 0)
        if now_ms - self.last_played.get(name, 0) < cooldown:
            return
        try:
            snd.play()
            self.last_played[name] = now_ms
        except Exception:
            pass

    def update_music(self, should_play):
        """Включает/выключает музыку меню. Вызывай каждый кадр из main.py."""
        want = should_play and self.enabled
        if want == self.music_playing:
            return                      # состояние не изменилось — ничего не делаем
        try:
            if want:
                pygame.mixer.music.load(self.music_path)
                pygame.mixer.music.set_volume(self.music_volume)
                pygame.mixer.music.play(-1)          # -1 = бесконечный луп
            else:
                pygame.mixer.music.stop()
            self.music_playing = want
        except Exception as e:
            print(f"[Sound] Музыка недоступна: {e}")
            self.music_playing = False

    def toggle(self):
        """Вкл/выкл звук. Возвращает новое состояние."""
        self.enabled = not self.enabled
        return self.enabled
