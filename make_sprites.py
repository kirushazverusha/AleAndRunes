import pygame

pygame.init()

def draw_draugr(surf):
    # Тёмно-серый силуэт викинга
    pygame.draw.circle(surf, (60, 60, 70), (12, 10), 8) # Голова
    pygame.draw.rect(surf, (50, 50, 60), (4, 16, 16, 10)) # Тело
    # Щит (стальной)
    pygame.draw.circle(surf, (180, 180, 190), (6, 18), 6)
    pygame.draw.circle(surf, (80, 80, 90), (6, 18), 2)
    # Меч (стальной клинок)
    pygame.draw.line(surf, (200, 200, 210), (18, 18), (24, 10), 3)
    pygame.draw.rect(surf, (100, 100, 110), (18, 18, 4, 4)) # Рукоять
    # Глаза (красные, чтобы читались)
    pygame.draw.circle(surf, (255, 40, 40), (10, 9), 1)
    pygame.draw.circle(surf, (255, 40, 40), (14, 9), 1)

def draw_troll(surf):
    # Горбатый тролль, тёмно-зелёный
    pygame.draw.circle(surf, (50, 70, 40), (12, 10), 9) # Голова
    pygame.draw.rect(surf, (40, 60, 30), (2, 16, 20, 12)) # Тело
    # Дубина (коричневая)
    pygame.draw.line(surf, (100, 60, 40), (22, 18), (28, 8), 4)
    pygame.draw.circle(surf, (80, 40, 20), (28, 8), 4)
    # Глаза (жёлтые)
    pygame.draw.circle(surf, (255, 220, 40), (10, 9), 2)
    pygame.draw.circle(surf, (255, 220, 40), (14, 9), 2)

def draw_dragon(surf):
    # Красный дракон, профиль
    # Тело
    pygame.draw.ellipse(surf, (180, 40, 40), (4, 12, 16, 8))
    # Крыло (тёмное)
    pygame.draw.polygon(surf, (80, 20, 20), [(12, 8), (20, 12), (16, 20)])
    # Голова и шея
    pygame.draw.circle(surf, (160, 30, 30), (8, 10), 5)
    pygame.draw.line(surf, (160, 30, 30), (8, 10), (2, 14), 4)
    # Хвост (тонкий)
    pygame.draw.line(surf, (180, 40, 40), (20, 16), (26, 10), 3)
    # Глаз (белый с чёрной точкой)
    pygame.draw.circle(surf, (255, 255, 255), (7, 9), 2)
    pygame.draw.circle(surf, (0, 0, 0), (7, 9), 1)

def save_sprite(name, draw_func):
    size = (24, 24)
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0)) # Прозрачный фон
    draw_func(surf)
    pygame.image.save(surf, name)
    print(f"✅ Создан: {name}")

# Генерация
save_sprite("draugr.png", draw_draugr)
save_sprite("troll.png", draw_troll)
save_sprite("dragon.png", draw_dragon)

print("Готово! Теперь замени функцию get_enemy_sprite_fuzzy в main.py.")
