# sound.py — звуки эффектов + музыка меню и боя.
# enabled — вкл/выкл (клавиша M).
# sfx_volume / music_volume — общая громкость игры, меняется ползунками
# в настройках (и из главного меню, и из меню паузы — значения одни и те же).

import os
import pygame
from game.core.config import MUSIC_DIR, SOUNDS_DIR
from game.towers.towers_setup import RECIPES

RUNE_VOICES = {"Уруз": "uruz", "Иса": "isa", "Эйваз": "eihwaz",
               "Совело": "sowilo", "Альгиз": "algiz"}
AURA_VOICES = ("isa", "algiz", "fimbulwinter", "rune_mark", "fire_shield")
# New recipes intentionally have no attack, impact, or status-confirmation sounds.
SILENT_RECIPES = {"gungnir", "svartalf_twilight", "nidhogg_eye", "ragnarok"}
ENEMY_HIT_VOICES = {
    "skeleton": "undead",
    "small_rat": "small", "big_rat": "large", "wolf": "beast", "warg": "beast",
    "fossegrim": "beast", "draugr": "undead", "aptergang": "undead",
    "haugbui": "undead", "einherjar": "undead", "seer": "undead", "nix": "undead",
    "jotun": "large", "troll": "large", "hel": "large", "dragon": "large",
    "lindworm": "large", "berserker": "large",
}


class SoundManager:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        self.last_played = {}
        self.last_enemy_hit = {}
        self.current_music = None
        self.music_tracks = {}
        self.music_channels = []
        self.effect_channels = []
        self.music_started = 0
        self.transition_started = 0
        self.active_channel = 0
        self.playlist_index = -1
        self.failed_tracks = set()
        self.aura_channels = {}
        self.alert_channel = None
        self.aura_levels = dict.fromkeys(AURA_VOICES, 0.0)
        self.aura_updated = pygame.time.get_ticks()

        # Общая громкость (0..1) — стартуем с дефолта,
        # main.py сразу перезапишет значениями из сохранения
        self.sfx_volume = 0.8
        self.music_volume = 0.5
        self.music_scene_gain = 1.0

        # Базовая громкость каждого звука (0..1) — итог = базовая * sfx_volume
        self.volumes = {
            "click": 0.4,
            "death": 0.6,
            "tavern_hit": 0.9,
            "coin": 0.6,
            "win": 0.8,
            "lose": 0.9,
            "wave_start": 0.55,
            "place": 0.42,
        }

        # Кулдауны (мс) — анти-спам
        self.cooldown_ms = {
            "click": 100,
            "death": 200,
            "tavern_hit": 100,
            "coin": 0,
            "win": 0,
            "lose": 0,
            "wave_start": 0,
            "place": 80,
        }

        for voice in list(RUNE_VOICES.values()) + [key for key in RECIPES if key not in SILENT_RECIPES]:
            if voice not in AURA_VOICES:
                name = "attack_" + voice
                self.volumes[name] = 0.4
                self.cooldown_ms[name] = 130
                self.volumes["impact_" + voice] = 0.42
                self.cooldown_ms["impact_" + voice] = 100
        for voice in AURA_VOICES:
            self.volumes["aura_" + voice] = 1.0
        for effect in ("stun", "mark", "execute"):
            self.volumes["effect_" + effect] = 0.35
            self.cooldown_ms["effect_" + effect] = 180
        for voice in ("small", "beast", "undead", "large"):
            self.volumes["enemy_hit_" + voice] = 0.22
            self.cooldown_ms["enemy_hit_" + voice] = 180
        self.volumes["impact_sowilo"] = 0.21
        self.volumes["attack_sowilo"] = 0.26
        self.volumes["attack_gridrvel"] = 0.27
        self.volumes["impact_gridrvel"] = 0.28
        self.volumes["attack_plasma"] = 0.27
        self.volumes["impact_plasma"] = 0.28
        self.cooldown_ms["impact_sowilo"] = 140
        self.cooldown_ms["impact_gridrvel"] = 140
        self.volumes["attack_mjoelnir"] = 0.20

        try:
            pygame.mixer.init()
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(8)
            self.music_channels = [pygame.mixer.Channel(0), pygame.mixer.Channel(1)]
            channel_count = pygame.mixer.get_num_channels()
            if isinstance(channel_count, int):
                self.effect_channels = [pygame.mixer.Channel(index)
                                        for index in range(8, channel_count)]
            self.aura_channels = {voice: pygame.mixer.Channel(index + 2)
                                  for index, voice in enumerate(AURA_VOICES)}
            self.alert_channel = pygame.mixer.Channel(7)
        except Exception as e:
            print(f"[Sound] Микшер недоступен, звук отключён: {e}")
            return

        for name in self.volumes:
            path = os.path.join(SOUNDS_DIR, f"{name}.wav")
            try:
                self.sounds[name] = pygame.mixer.Sound(path)
                self.sounds[name].set_volume(self.volumes.get(name, 1.0) * self.sfx_volume)
            except Exception as e:
                print(f"[Sound] Не загрузился {name}.wav: {e}")
                self.sounds[name] = None
            self.last_played[name] = -self.cooldown_ms.get(name, 0)

    def set_sfx_volume(self, value):
        """Общая громкость звуков (0..1). Применяется ко всем эффектам сразу."""
        self.sfx_volume = max(0.0, min(1.0, value))
        for name, snd in self.sounds.items():
            if snd is not None:
                snd.set_volume(self.volumes.get(name, 1.0) * self.sfx_volume)

    def set_music_volume(self, value):
        """Общая громкость музыки (0..1). Применяется сразу, даже пока играет."""
        self.music_volume = max(0.0, min(1.0, value))
        self._update_music_levels(pygame.time.get_ticks())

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
            if name == "tavern_hit" and self.alert_channel is not None:
                self.alert_channel.play(snd)
            else:
                # Use only a free non-reserved channel; dropping a low-priority
                # effect is preferable to cutting off a meaningful one.
                if self.effect_channels:
                    channel = next((candidate for candidate in self.effect_channels
                                    if not candidate.get_busy()), None)
                    if channel is None:
                        return
                    channel.play(snd)
                else:
                    # Lightweight mixer mocks used by the audio tests.
                    snd.play()
            self.last_played[name] = now_ms
        except Exception:
            pass

    def play_attack(self, source_type, source_key, now_ms):
        if source_type == "recipe" and source_key in SILENT_RECIPES:
            return
        voice = RUNE_VOICES.get(source_key) if source_type == "rune" else source_key
        if voice:
            self.play("attack_" + voice, now_ms)

    def play_enemy_hit(self, enemy, damage, delivery="projectile"):
        """Rare family reaction for meaningful direct and splash hits."""
        if delivery not in ("projectile", "splash") or not enemy or damage < enemy.max_hp * 0.08:
            return
        voice = ENEMY_HIT_VOICES.get(getattr(enemy, "type_key", ""))
        if voice is None:
            return
        now = pygame.time.get_ticks()
        key = (getattr(enemy, "type_key", ""), voice)
        if now - self.last_enemy_hit.get(key, -1000) < 280:
            return
        self.last_enemy_hit[key] = now
        self.play("enemy_hit_" + voice, now)

    def play_impact(self, projectile, empowered=False, stunned=False):
        if projectile.source_type == "recipe" and projectile.source_key in SILENT_RECIPES:
            return
        now = pygame.time.get_ticks()
        voice = RUNE_VOICES.get(projectile.source_key) if projectile.source_type == "rune" else projectile.source_key
        if voice:
            self.play("impact_" + voice, now)
        if stunned:
            self.play("effect_stun", now)
        if empowered:
            self.play("effect_execute", now)

    def update_auras(self, active):
        """Auras are visual/gameplay effects and intentionally remain silent."""
        self.aura_updated = pygame.time.get_ticks()
        for voice, channel in self.aura_channels.items():
            self.aura_levels[voice] = 0.0
            channel.stop()

    def _update_music_levels(self, now):
        blend = min(1.0, max(0.0, (now - self.transition_started) / 3000))
        for index, channel in enumerate(self.music_channels):
            gain = blend if index == self.active_channel else 1.0 - blend
            channel.set_volume(self.music_volume * self.music_scene_gain * gain)
            if index != self.active_channel and blend == 1:
                channel.stop()

    def update_music(self, scene):
        """Two reserved channels crossfade the playlist without interrupting effects."""
        if not self.music_channels:
            return
        now = pygame.time.get_ticks()
        self.music_scene_gain = 0.38 if scene == "battle_rest" else 1.0
        want = "battle" if scene == "battle_rest" else scene
        want = want if self.enabled else None
        if want is None:
            for channel in self.music_channels:
                channel.stop()
            self.current_music = None
            return
        self._update_music_levels(now)
        changed = want != self.current_music
        # Enter the next track on the final bar line, while the old phrase fades.
        bar_ms = 4 * 60000 / (78 if want == "menu" else 96)
        if not changed and now - self.music_started < self.music_length - bar_ms - 1500:
            return
        if changed and now - self.transition_started < 3000 and self.current_music:
            return  # Finish the current blend before reusing its outgoing channel.
        if want == "battle":
            self.playlist_index = (self.playlist_index + 1) % 3
            track = ("battle_theme", "battle_theme_2", "battle_theme_3")[self.playlist_index]
        else:
            track = "boss_theme" if want == "boss" else "menu_theme"
        if track in self.failed_tracks:
            return
        try:
            if track not in self.music_tracks:
                self.music_tracks[track] = pygame.mixer.Sound(os.path.join(MUSIC_DIR, track + ".wav"))
            music = self.music_tracks[track]
            self.active_channel = 1 - self.active_channel
            channel = self.music_channels[self.active_channel]
            channel.set_volume(0)
            channel.play(music)
            self.music_length = music.get_length() * 1000
            self.music_started = now
            self.transition_started = now
            self.current_music = want
        except pygame.error as error:
            self.failed_tracks.add(track)
            print(f"[Sound] Музыка недоступна: {error}")

    def toggle(self):
        self.enabled = not self.enabled
        if not self.enabled:
            if pygame.mixer.get_init():
                pygame.mixer.stop()
            self.current_music = None
            self.aura_levels = dict.fromkeys(AURA_VOICES, 0.0)
        return self.enabled
