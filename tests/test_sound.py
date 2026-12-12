import importlib.util
import sys
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


class SoundTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.channels = [Mock() for _ in range(8)]
        self.pygame = SimpleNamespace(
            mixer=Mock(), error=RuntimeError,
            time=SimpleNamespace(get_ticks=lambda: self.now),
        )
        self.pygame.mixer.Channel.side_effect = self.channels
        self.pygame.mixer.Sound.return_value.get_length.return_value = 42.667
        config = SimpleNamespace(MUSIC_DIR=str(ROOT / 'assets/music'),
                                 SOUNDS_DIR=str(ROOT / 'assets/sounds'))
        with patch.dict(sys.modules, {'pygame': self.pygame, 'game.core.config': config}):
            spec = importlib.util.spec_from_file_location('audio_under_test', ROOT / 'game/media/sound.py')
            self.module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.module)
            self.sound = self.module.SoundManager()

    def test_unique_voices_and_assets(self):
        voices = list(self.module.RUNE_VOICES.values()) + [
            key for key in self.module.RECIPES if key not in self.module.SILENT_RECIPES]
        self.assertEqual(len(voices), len(set(voices)))
        contents = set()
        for voice in voices:
            prefix = 'aura' if voice in self.module.AURA_VOICES else 'attack'
            file = ROOT / 'assets/sounds' / f'{prefix}_{voice}.wav'
            contents.add(file.read_bytes())
            self.assertIn(f'{prefix}_{voice}', self.sound.sounds)
            with wave.open(str(file)) as audio:
                self.assertGreater(audio.getnframes(), 0)
        self.assertEqual(len(contents), len(voices))

    def test_rune_without_voice_still_confirms_stun(self):
        self.sound.play = Mock()
        self.sound.play_impact(SimpleNamespace(source_type='rune', source_key='unvoiced_rune'), stunned=True)
        self.sound.play.assert_called_once_with('effect_stun', unittest.mock.ANY)

    def test_music_is_stereo_with_distinct_themes(self):
        files = ['menu_theme', 'battle_theme', 'battle_theme_2', 'battle_theme_3', 'boss_theme']
        contents = set()
        for name in files:
            file = ROOT / 'assets/music' / f'{name}.wav'
            contents.add(file.read_bytes())
            with wave.open(str(file)) as audio:
                self.assertEqual(audio.getnchannels(), 2)
                self.assertEqual(audio.getsampwidth(), 2)
                self.assertEqual(audio.getframerate(), 48000 if name == 'menu_theme' else 32000)
                self.assertGreater(audio.getnframes() / audio.getframerate(), 40)
        self.assertEqual(len(contents), len(files))

    def test_new_recipes_are_silent_even_when_they_stun(self):
        self.sound.play = Mock()
        for key in self.module.SILENT_RECIPES:
            self.sound.play_attack('recipe', key, 0)
            self.sound.play_impact(SimpleNamespace(source_type='recipe', source_key=key), True, True)
            self.assertNotIn('attack_' + key, self.sound.sounds)
            self.assertNotIn('impact_' + key, self.sound.sounds)
        self.sound.play.assert_not_called()

    def test_playlist_crossfade_and_mute(self):
        self.sound.update_music('battle')
        self.sound.update_music('battle')  # Same tick must not stop the incoming track.
        self.channels[1].stop.assert_not_called()
        self.sound.update_music('battle_rest')
        self.assertEqual(self.sound.current_music, 'battle')
        self.assertEqual(self.sound.music_scene_gain, 0.38)
        self.now = 1500
        self.sound.update_music('battle')
        self.channels[1].set_volume.assert_called_with(0.25)
        self.now = 40000
        self.sound.update_music('battle')
        self.assertEqual(self.sound.playlist_index, 1)
        self.assertEqual(self.sound.current_music, 'battle')
        self.now = 44000
        self.sound.update_music('boss')
        self.assertEqual(self.sound.current_music, 'boss')
        self.assertIn('boss_theme', self.sound.music_tracks)
        self.sound.toggle()
        self.pygame.mixer.stop.assert_called_once()
        self.sound.update_music('boss')
        self.assertIsNone(self.sound.current_music)

    def test_attack_routing_and_cooldown(self):
        self.sound.play = Mock()
        self.sound.play_attack('rune', 'Уруз', 0)
        self.sound.play.assert_called_with('attack_uruz', 0)
        self.sound.play_attack('recipe', 'ice_hammer', 0)
        self.sound.play.assert_called_with('attack_ice_hammer', 0)
        del self.sound.play
        effect = Mock()
        self.sound.sounds['attack_uruz'] = effect
        self.sound.play('attack_uruz', 0)
        self.sound.play('attack_uruz', 100)
        effect.play.assert_called_once()

    def test_effect_is_dropped_when_no_mixer_channel_is_free(self):
        effect = Mock()
        self.sound.sounds['attack_uruz'] = effect
        self.sound.effect_channels = [Mock()]
        self.sound.effect_channels[0].get_busy.return_value = True
        self.sound.play('attack_uruz', 0)
        effect.play.assert_not_called()
        self.assertEqual(self.sound.last_played['attack_uruz'], -130)

    def test_enemy_reaction_is_sparse_and_family_specific(self):
        self.sound.play = Mock()
        enemy = SimpleNamespace(type_key='wolf', max_hp=100, hp=80)
        self.sound.play_enemy_hit(enemy, 10)
        self.sound.play.assert_called_once_with('enemy_hit_beast', 0)
        self.sound.play_enemy_hit(enemy, 10)
        self.assertEqual(self.sound.play.call_count, 1)
        self.now = 300
        self.sound.play_enemy_hit(enemy, 2)
        self.assertEqual(self.sound.play.call_count, 1)

    def test_tavern_hit_has_priority_and_deaths_are_thinned(self):
        self.sound.play('tavern_hit', 0)
        self.channels[7].play.assert_called_once_with(self.sound.sounds['tavern_hit'])
        effect = Mock()
        self.sound.sounds['death'] = effect
        self.sound.play('death', 0)
        self.sound.play('death', 150)
        self.sound.play('death', 200)
        self.assertEqual(effect.play.call_count, 2)

    def test_aura_fades_without_restarting_and_stops(self):
        channel = self.sound.aura_channels['isa']
        self.now = 125
        self.sound.update_auras({('rune', 'Иса')})
        self.assertEqual(self.sound.aura_levels['isa'], 0)
        channel.play.assert_not_called()
        self.now = 250
        self.sound.update_auras({('rune', 'Иса')})
        channel.play.assert_not_called()
        self.assertEqual(self.sound.aura_levels['isa'], 0)
        self.now = 375
        self.sound.update_auras(set())
        self.assertEqual(self.sound.aura_levels['isa'], 0)
        self.now = 500
        self.sound.update_auras(set())
        self.assertEqual(self.sound.aura_levels['isa'], 0)
        channel.stop.assert_called()

    def test_all_loaded_audio_exists_and_sowilo_is_short(self):
        for name in self.sound.volumes:
            self.assertTrue((ROOT / 'assets/sounds' / f'{name}.wav').is_file(), name)
        for name in ('attack_sowilo', 'impact_sowilo'):
            with wave.open(str(ROOT / 'assets/sounds' / f'{name}.wav')) as audio:
                self.assertLess(audio.getnframes() / audio.getframerate(), 0.18)


if __name__ == '__main__':
    unittest.main()
