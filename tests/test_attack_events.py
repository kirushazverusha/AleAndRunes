import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AttackEventTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(sys.modules, {'pygame': Mock(), 'game.core.config': SimpleNamespace(CELL=77)}):
            self.effects = load('effects_under_test', 'game/towers/tower_effects.py')
            with patch.dict(sys.modules, {'game.towers.tower_effects': self.effects}):
                self.projectiles = load('projectiles_under_test', 'game/towers/projectiles.py')
        self.enemy = SimpleNamespace(x=100, y=0, alive=True, hp=100, max_hp=100,
                                     stun_timer=0, mark_timer=0)
        def damage(amount, *args, **kwargs):
            self.enemy.hp -= amount
            return amount
        self.enemy.take_damage = damage
        self.enemy.apply_stun = lambda duration: setattr(self.enemy, 'stun_timer', duration)
        self.enemy.apply_mark = lambda duration, factor: setattr(self.enemy, 'mark_timer', duration)
        self.hit = Mock()

    def projectile(self, key):
        return self.projectiles.Projectile(0, 0, self.enemy, (255, 255, 255), 10, 'recipe', key)

    def test_audio_callback_preserves_critical_damage_and_armor_piercing(self):
        stats = {'effect': ['crit', 'armor_pierce'], 'crit_chance': 1,
                 'crit_mult': 2, 'armor_pierce': 0.5}
        projectile = self.projectiles.Projectile(100, 0, self.enemy, (255, 255, 255),
                                                10, 'recipe', 'gungnir', combat_stats=stats)
        self.enemy.take_damage = Mock(return_value=20)
        projectile.update(1, [], Mock(), Mock(), hit_callback=self.hit)
        self.enemy.take_damage.assert_called_once_with(20, 'physical', delivery='projectile', armor_pierce=0.5)
        self.hit.assert_called_once_with(projectile, False, False)

    def test_impact_only_when_projectile_reaches_target(self):
        projectile = self.projectile('stonebreaker')
        projectile.update(1, [], Mock(), Mock(), hit_callback=self.hit)
        self.hit.assert_not_called()
        projectile.x = self.enemy.x
        projectile.update(1, [], Mock(), Mock(), hit_callback=self.hit)
        self.hit.assert_called_once_with(projectile, False, False)

    def test_dead_or_blocked_target_does_not_confirm_hit(self):
        for dead in (True, False):
            projectile = self.projectile('stonebreaker')
            projectile.x = self.enemy.x
            self.enemy.alive = not dead
            self.enemy.take_damage = lambda *a, **k: 0
            projectile.update(1, [], Mock(), Mock(), hit_callback=self.hit)
        self.hit.assert_not_called()

    def test_empowered_attack_and_stun_immunity(self):
        self.enemy.hp = 30
        projectile = self.projectile('fenrir_hunt')
        projectile.x = 100
        projectile.update(1, [], Mock(), Mock(), hit_callback=self.hit)
        self.hit.assert_called_with(projectile, True, False)
        self.assertEqual(self.enemy.hp, 10)
        for immune in (False, True):
            self.enemy.hp = 100
            self.enemy.stun_timer = 0
            self.enemy.apply_stun = lambda duration: None if immune else setattr(self.enemy, 'stun_timer', duration)
            projectile = self.projectile('gridrvel')
            projectile.x = 100
            with patch.object(self.effects.random, 'random', return_value=0):
                projectile.update(1, [], Mock(), Mock(), hit_callback=self.hit)
            self.hit.assert_called_with(projectile, False, not immune)

    def test_mark_confirmation_is_not_repeated_by_aura_refresh(self):
        recipe = {'attack_mode': 'aura', 'effect': 'mark', 'range': 2, 'damage': 0}
        for _ in range(3):
            self.effects.process_aura_tick(100, 0, 'recipe', 'rune_mark', None, recipe,
                                          [self.enemy], Mock(), 1, effect_callback=self.hit)
        self.hit.assert_called_once_with('mark')


if __name__ == '__main__':
    unittest.main()
