# ============================================================
#  FLOATING_TEXT.PY — всплывающие числа урона
#  Показывает урон над врагами
# ============================================================

import pygame


class FloatingText:
    """
    Всплывающий текст (например, урон).
    Летит вверх и исчезает.
    """

    def __init__(self, x, y, text, color=(255, 255, 255), duration=60):
        """
        x, y     — стартовая позиция (пиксели).
        text     — текст (например, "15").
        color    — цвет.
        duration — сколько кадров живёт (по умолчанию 1 секунда).
        """
        self.x = x                          # X
        self.y = y                          # Y
        self.text = text                    # текст
        self.color = color                  # цвет
        self.duration = duration            # сколько кадров живёт
        self.timer = duration               # текущий таймер
        self.alive = True                   # жив?

        # Скорость полёта вверх (пикселей за кадр)
        self.speed = 0.5

        # Шрифт
        self.font = pygame.font.SysFont("arial", 16, bold=True)

    def update(self, game_speed):
        """Обновляет текст за кадр."""
        # Двигаем вверх
        self.y -= self.speed * game_speed

        # Уменьшаем таймер
        self.timer -= game_speed

        # Если время вышло — умирает
        if self.timer <= 0:
            self.alive = False

    def draw(self, surface):
        """Рисует текст с прозрачностью."""
        # Прозрачность зависит от оставшегося времени
        alpha = int(255 * (self.timer / self.duration))
        if alpha < 0:
            alpha = 0
        if alpha > 255:
            alpha = 255

        # Рендерим текст
        surf = self.font.render(self.text, True, self.color)
        surf.set_alpha(alpha)

        # Центрируем
        rect = surf.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(surf, rect)