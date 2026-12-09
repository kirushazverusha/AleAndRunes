# ============================================================
#  FLOATING_TEXT.PY — всплывающие числа урона
#  Показывает урон над врагами
# ============================================================

import pygame
from game.core.config import get_font


class FloatingText:
    """
    Всплывающий текст (например, урон).
    Летит вверх и исчезает.
    """

    def __init__(self, x, y, text, color=(255, 255, 255), duration=60):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.duration = duration
        self.timer = duration
        self.alive = True
        self.speed = 0.5
        self._surf = get_font(16, bold=True).render(self.text, True, self.color)

    def update(self, game_speed):
        self.y -= self.speed * game_speed
        self.timer -= game_speed
        if self.timer <= 0:
            self.alive = False

    def draw(self, surface):
        alpha = max(0, min(255, int(255 * (self.timer / self.duration))))
        self._surf.set_alpha(alpha)
        rect = self._surf.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(self._surf, rect)
