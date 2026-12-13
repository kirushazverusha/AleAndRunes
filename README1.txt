# ТЕХНИЧЕСКИЙ СЛЕПОК ПРОЕКТА: ALE & RUNES (GODOT 4.8)

Ты помогаешь в разработке 2D Tower Defense игры **«Ale & Runes»** (портированной с Python/Pygame, ветка `august`).
Введи себя в курс дела по архитектуре, структуре файлов и правилам работы ниже, после чего жди мою задачу.

---

## 1. СРЕДА И ТЕХНИЧЕСКИЕ ПАРАМЕТРЫ
* **Движок:** Godot 4.8 (`forward_plus` / D3D12, язык редактора — русский).
* **Язык программирования:** GDScript со строгой типизацией (`var x: int = 0`, `func foo() -> void:`).
* **Окно и масштабирование:** Базовое разрешение `1920x1080`, `window/stretch/mode="canvas_items"`, полноэкранный режим без рамок / `WINDOW_MODE_FULLSCREEN` через `SaveManager.apply_display_settings()`, фильтр текстур `Nearest`.
* **Игровое поле и карты:** Сетка, фон, препятствия и маршрут настраиваются визуально в сцене **`res://scenes/maps/MapDefault.tscn`** на родных узлах движка (`TextureRect` + `TileMapLayer` + `Path2D`) и считываются при старте боя через `MapTemplate.gd` -> `GameData.apply_map_template()`.
* **Сохранения:** `user://save.json` (поддерживается импорт старого `save.json` из Pygame через `SettingsPanel` / `SaveManager`).

---

## 2. СТРУКТУРА ФАЙЛОВ ПРОЕКТА

```text
res://
├── project.godot                      # Настройки проекта, ввода и Autoload
├── README.md                          # Документация проекта и команды запуска тестов
├── patch.txt                          # История изменений и патчноуты
├── assets/
│   ├── images/                        # Спрайты рун, башен (levels-*.png, tower-*.png), врагов (*-sheet.png, enemy-walk-*.png), карты, divine-gifts.png, run-results.png
│   ├── music/                         # Фоновые темы (.wav) + папка review/
│   └── sounds/                        # Звуковые эффекты (.wav) + папки attack_pairs/, previews/
├── autoload/                          # Глобальные синглтоны (СТРОГИЙ порядок загрузки сверху вниз!)
│   ├── GameData.gd                    # Конфиги 6 рун (1–5 ур.), 16 рецептов, 16 карт даров (GOD_CARDS), волны 1–40, боги, события волн, достижения, прайс Versus, динамические параметры карты
│   ├── SaveManager.gd                 # Чтение/запись user://save.json, настройки экрана/полного экрана, апгрейды Лавки, достижения и разблокировки
│   ├── AudioManager.gd                # Пул из 16 SFX-плееров с кулдаунами и кроссфейд музыки на 2 плеерах
│   ├── MatchState.gd                  # Состояние текущего забега, модифицируемые копии rune_stats/recipe_stats, применение 16 даров богов
│   └── NetworkManager.gd              # ENet мультиплеер (порт 25565), UDP автопоиск лобби (порт 25566), @rpc обмен командами и снапшотами
├── data/
│   └── enemies.json                   # База статов (HP, скорость, награда, радиус, цвет) и способностей всех 21 типов врагов и боссов
├── docs/
│   └── PYGAME_TO_GODOT.md             # Заметки по переносу с Pygame и оставшимся задачам
├── scenes/
│   ├── main_menu/
│   │   └── MainMenu.tscn              # Корневой Control -> MainMenu.gd
│   ├── battle/
│   │   └── Battle.tscn                # Корневой Control -> Battle.gd (FieldContainer привязан между HudTop, HandPanel, RightPanel и BottomBar)
│   ├── maps/
│   │   └── MapDefault.tscn            # Визуальная карта на родных узлах Godot: MapDefault (MapTemplate.gd) -> Background (TextureRect), GridLayer (TileMapLayer), RoutePath (Path2D)
│   └── entities/
│       ├── Enemy.tscn                 # Node2D (группа "enemies") -> Enemy.gd
│       ├── Tower.tscn                 # Node2D -> Tower.gd
│       ├── Projectile.tscn            # Node2D -> Projectile.gd
│       └── FloatingText.tscn          # Node2D -> FloatingText.gd
├── scripts/
│   ├── battle/
│   │   ├── Battle.gd                  # Главный контроллер боя: ввод, строительство, волны, крафт, слияние, понижение уровня башен, дары богов, события, синхронизация
│   │   ├── MapTemplate.gd             # Адаптер родных узлов карты (TextureRect, TileMapLayer, Path2D) для передачи сетки, препятствий и пути в GameData
│   │   ├── FieldSnapshot.gd           # Сериализация и применение снапшота поля/врагов/эффектов для Co-op и Versus
│   │   ├── MultiplayerBattleController.gd # Логика готовности, валидация бюджета/орды Versus, таймер подготовки, обработка RPC-команд боя (вкл. downgrade)
│   │   ├── Pathfinder.gd              # Обёртка над AStarGrid2D (проверка проходимости чекпоинтов, диагонали, полёт, blocked-тайлы из TileMapLayer)
│   │   ├── RuneManager.gd             # Генерация руки (5 слотов + бонусы), перековка (reroll), поиск ингредиентов рецептов и слияний
│   │   └── WaveBuilder.gd             # Генерация очереди врагов (волны 1–10, этапы 11–40, бесконечный режим 41+, милстоун-боссы)
│   ├── combat/
│   │   ├── Enemy.gd                   # Движение, резисты школ урона, способности, ступенчатый скейлинг HP (без роста на 1–6 волнах), модификаторы событий
│   │   ├── EnemyVisual.gd             # Нарезка и кеш AtlasTexture (idle, walk, hit, death), единый icon_for(kind) для UI и бестиария
│   │   ├── Tower.gd                   # Мультивыстрел (Совело 2/3 снаряда), ауры, кеш баффа Альгиз, дебафф Провидца, блокировка молнией
│   │   ├── TowerVisual.gd             # Нарезка атласов уровней рун 1–5, единые icon_for_rune(), icon_for_recipe() и create_rune_button()
│   │   ├── Projectile.gd              # Полёт снаряда, криты, добивание (Турисаз и рецепты), пробитие брони, сплэш, яд, цепная молния
│   │   └── FloatingText.gd            # Всплывающий текст урона (позиционируется в локальных координатах FxLayer)
│   └── ui/
│       ├── UiTheme.gd                 # Единая северная тема оформления (StyleBoxFlat / StyleBoxTexture, подсветка кнопок, шрифты, цвета)
│       ├── MainMenu.gd                # Главный экран и модальные экраны (Лавка, Бестиарий с вкладками Монстры / Башни и рецепты / Карты / События и боги + листание уровней рун 1–5, Достижения, Лобби)
│       ├── MenuVisualDirector.gd      # Динамическая смена палитры меню под сложность и бога-покровителя
│       ├── SettingsPanel.gd           # Окно настроек (разрешение, громкость музыки/SFX, полный экран, импорт сейва Pygame)
│       ├── PauseMenu.gd               # Меню паузы по ESC (PROCESS_MODE_ALWAYS)
│       ├── FieldNavigation.gd         # Линия маршрута и огоньки по пути, 4 стадии разрушения таверны (с автоподгонкой масштаба), индикаторы слияния/крафта и радиуса
│       ├── DamageStatsPanel.gd        # Процедурная отрисовка топ-8 источников урона в правой панели боя
│       ├── BattleOverlays.gd          # Книга рун и рецептов [R], Дебаг-панель башен [D], Конструктор волны с иконками врагов
│       ├── VersusOverlay.gd           # Панель найма/возврата орды сопернику [V] в Versus
│       ├── OpponentField.gd           # Полноэкранный просмотр поля соперника по Tab во время волны Versus
│       ├── BattleAtmosphere.gd        # Дым таверны, искры портала, погодные/событийные эффекты (туман, метель, гроза со вспышкой, кровавая луна)
│       ├── CombatVisuals.gd         # Статический менеджер боевых FX (флаг effects_enabled для детерминированных тестов)
│       ├── TowerFx.gd                 # Анимация установки (420мс), слияния (800мс) и крафта башен (1100мс)
│       ├── PatronFx.gd                # Визуальные вспышки благословений Тора, Локи и Фрейи (лимит 16, поддержка снапшотов)
│       ├── BossFx.gd                  # Затемнение и баннер выхода босса (hel, dragon, aegir)
│       ├── EnemyFx.gd                 # Тени врагов, фазы анимации, пульсирующие ауры боссов
│       └── ImpactBurst.gd             # Вспышка и лучи при попадании снаряда
├── tests/godot/                       # Headless-тесты и превью (-- --test)
│   ├── TestRunner.tscn / .gd          # Юнит- и интеграционные тесты логики, сейвов, волн, боя, UI и сети
│   ├── CombatPreview.tscn / .gd       # Проверка детерминизма боя с FX и без FX
│   ├── FieldPreview.tscn / .gd        # Скриншот-тесты UI боя
│   └── Section5..7Preview.tscn / .gd  # Интеграционные и e2e-тесты таймингов FX, UI, бенчмарка и loopback-мультиплеера
└── tools/                             # Python-утилиты сверки и миграции данных из ветки Pygame (main)
    ├── port_pygame_data.py
    └── check_port.py
```

---

## 3. УЗЛЫ СЦЕН И КЛЮЧЕВЫЕ СИГНАЛЫ
* **Иерархия ключевых сцен (`.tscn`):**
  * `Battle.tscn` (`Control`): `FieldContainer` (`MapDefault`, `EnemiesLayer`, `TowersLayer`, `ProjectilesLayer`, `FxLayer`), `HudTop` (`WaveLabel`, `TavernHpLabel`, `SpeedBtn`, `StartBtn`), `HandPanel` (`HandTitle`, `HandBox`, `StatusLabel`), `RightPanel` (`StatsLabel`, `InfoPanel/VBox` -> `InfoLabel`, `TargetBtn`, `CraftBox`, `DeleteBtn`), `BottomBar`, `MessageLabel`.
  * `MapDefault.tscn` (`Node2D` -> `MapTemplate.gd`): `Background` (`TextureRect`), `GridLayer` (`TileMapLayer`), `RoutePath` (`Path2D`).
  * `Enemy.tscn` (`Node2D`, группа `"enemies"`): `Sprite2D`, `HpBar` (`ProgressBar`), `HpLabel` (`Label`).
  * `Tower.tscn` (`Node2D`): `Sprite2D`, `LevelLabel` (`Label`).
  * `Projectile.tscn` (`Node2D`): `Sprite2D`.
  * `FloatingText.tscn` (`Node2D`): `Label`.
* **Порядок Autoload (критичен):** `GameData` -> `SaveManager` -> `AudioManager` -> `MatchState` -> `NetworkManager`.
* **Основные сигналы:**
  * `MatchState`: `state_changed`, `tavern_damaged(new_hp, max_hp)`, `game_over(won)`, `card_applied(card_id)`.
  * `Enemy`: `died(enemy)`, `reached_tavern(enemy)`, `spawn_minion_requested(type_key, world_pos, checkpoint_idx)`, `poison_damage_dealt(enemy, dealt, source_type, source_key)`.
  * `Tower`: `shoot_requested(start_pos, target, dmg, src_type, src_key, school, stats)`, `aura_damage_dealt(enemy, dealt, src_type, src_key)`.
  * `Projectile`: `hit_enemy`, `critical_hit`, `splash_triggered`, `lightning_triggered`.
  * `NetworkManager`: `peer_connected_ok`, `peer_disconnected_ok`, `connection_failed`, `command_received(cmd)`, `state_sync_received(payload)`, `lobby_discovered(info)`.

---


4. ИГРОВАЯ МЕХАНИКА, UI-ЕДИНООБРАЗИЕ И МУЛЬТИПЛЕЕР

• Строительство, слияние, понижение уровня и крафт:
	• Стены ставятся на ПКМ с проверкой пути через Pathfinder.is_path_valid(MatchState.placed_runes, cell).
	• Башни ставятся на ЛКМ только поверх стены.
	• Слияние двух одинаковых рун (ур. 1–4) повышает уровень целевой руны, а вторая клетка снова становится стеной.
	• Между волнами рунную башню 2–5 уровня можно понизить на 1 уровень кнопкой в правой панели (удобно для подгонки ингредиентов под рецепты).
	• Крафт рецепта преобразует целевую клетку в recipe_tower, а остальные клетки ингредиентов возвращает в состояние стены.
• События волн (шанс 10%):
	• В начале волны может запуститься одно из 6 событий (Набег берсерков, Грозовой фронт, Кровавая луна, Туман Хельхейма, Дар кузнецов Свартальфахейма, Теневой раскол) с плашкой в верхнем HUD.
• Единое UI-отображение сущностей:
	• Иконки и кнопки рун создаются централизованно через TowerVisual.icon_for_rune(), TowerVisual.icon_for_recipe() и TowerVisual.create_rune_button().
	• Иконки врагов получаются через EnemyVisual.icon_for().
	• FloatingText.setup() принимает локальные координаты внутри FxLayer (fx_layer.to_local(...)).
• Мультиплеер (Co-op и Versus):
	• Хост (NetworkManager.is_host) владеет симуляцией боя, экономикой и серебром; NetworkManager.is_coop_client() отключает локальный _process у Battle, Enemy и Tower, принимая состояние через FieldSnapshot и команды через MultiplayerBattleController.

5. ПРАВИЛА РАЗРАБОТКИ И ФОРМАТ ОТВЕТОВ

1. Приоритет родных инструментов и узлов движка Godot (без хардкода и костылей):
	• Всегда в первую очередь используй штатные узлы, ресурсы и возможности редактора Godot 4.8 (TileMapLayer, Path2D, Control с привязками Anchors, StyleBox, AnimationPlayer, GPUParticles2D, AudioStreamPlayer и т.д.), а не рисование геометрии/сеток/интерфейса хардкодом в _draw() или жёсткими пиксельными координатами.
	• Если задачу можно решить настройкой узла в Инспекторе или стандартным ресурсом движка — предлагай именно родной инструмент движка (учитывая, что интерфейс редактора на русском языке), а код пиши только как тонкую связку с игровой логикой.
2. Максимальная модульность (Data-Driven подход):
	• Не хардкодь логику под конкретных врагов, башни, эффекты, события или дары в Battle.gd или MainMenu.gd.
	• Новые враги, руны, рецепты, события и карты должны добавляться через словари конфигураций в GameData.gd / enemies.json и универсальные обработчики эффектов, чтобы добавление нового контента не требовало правки десятка файлов.
3. Формат выдачи правок в код:
	• Если ты ИИ в браузере (веб-чат): всегда указывай точные блоки Найти: и Заменить на: с указанием пути к файлу. Никогда не присылай огромные полотна кода одним куском — разбивай большие изменения на логические части, чтобы не ломалась разметка ответа. Не добавляй лишних общих рассуждений — сразу давай точные замены.
	• Если ты ИИ-агент в IDE (с прямым доступом к файлам): вноси изменения напрямую в файлы проекта без формата «Найти / Заменить на» (если я явно не попрошу обратного).
