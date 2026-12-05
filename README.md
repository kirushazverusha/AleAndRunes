# Ale & Runes

Tower-defense на pygame: руны, рецепты, волны врагов.

## Структура проекта

```
AleAndRunes/
├── main.py                  # точка входа: окно, цикл игры, события, экраны
├── game/                    # вся игровая логика
|   ├── waves/waves_setup.py # Тут можно построить любую волну
│   ├── config.py            # константы: раскладка, цены, цвета, загрузка enemies.json/waves.json
│   ├── logic.py             # BFS-путь, волны, спавн, создание башен из рецептов
│   ├── enemies.py           # класс Enemy: движение, замедление/яд/оглушение/горение
│   ├── towers.py            # снаряды, стрельба, ауры, цепная молния
│   ├── runes.py             # рука рун, случайные уровни, поиск рецептов
│   ├── meta.py              # мета-прогрессия: апгрейды, начисление Серебра
│   ├── save.py              # сохранение/загрузка save.json
│   ├── sound.py             # звуки и музыка меню (пути — от корня проекта)
│   ├── sprites_loader.py    # ВСЯ загрузка картинок: руны, враги, таверна, стены
│   └── floating_text.py     # всплывающие числа урона
├── ui/
│   └── ui.py                # весь интерфейс: HUD, панели, кнопки, экраны меню
├── assets/
│   ├── images/              # спрайты (генерируются make_sprites.py)
│   ├── sounds/              # click/shot/death/tavern_hit/coin/win/lose.wav
│   └── music/               # menu_theme.wav
├── tools/                   # вспомогательные скрипты
├── enemies.json             # параметры врагов (читается config.py из корня)
├── waves.json               # состав волн
├── save.json                # сейв игрока — в .gitignore, в репозиторий не попадает
└── .gitignore
```

## Правила доработки

- Новая механика башен/снарядов — `game/towers.py`
- Новые враги или эффекты на них — `game/enemies.py` + `enemies.json`
- Рецепты, уровни рун — `game/runes.py` + `game/config.py` (RECIPES)
- Апгрейды за Серебро — `game/meta.py` + `game/save.py`
- Любая картинка — через `game/sprites_loader.py` (не грузи pygame.image напрямую)
- Любой звук — через `game/sound.py`
- Интерфейс — только в `ui/ui.py`
- `main.py` — запуск и склейка; новые фичи туда добавляем только если без них никак

## Запуск

```
python main.py
```
