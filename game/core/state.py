# ============================================================
#  STATE.PY — состояние текущего матча (GameState)
#  Расположение: game/core/state.py
# ============================================================

from dataclasses import dataclass, field
from typing import Any
from game.core.config import MODE_PREPARE
from game.core.game_rules import (
    START_TAVERN_HP,
    START_MAX_WALLS,
    START_MAX_TOWERS,
    SPAWN_INTERVAL,
    UPGRADES,
)


@dataclass
class GameState:
    # Поле и постройки
    placed_runes: dict = field(default_factory=dict)
    hand_runes: list = field(default_factory=list)
    selected_rune_index: int = -1
    walls_placed: int = 0
    tower_placed: bool = False
    max_walls: int = START_MAX_WALLS
    max_towers: int = START_MAX_TOWERS
    tower_cooldowns: dict = field(default_factory=dict)

    # Таверна
    tavern_hp: int = START_TAVERN_HP
    max_tavern_hp: int = START_TAVERN_HP
    tavern_regen: int = 0
    tavern_flash: float = 0.0

    # Сущности на поле
    enemies: list = field(default_factory=list)
    projectiles: list = field(default_factory=list)
    splash_effects: list = field(default_factory=list)
    floating_texts: list = field(default_factory=list)
    lightning_effects: list = field(default_factory=list)

    # Статистика
    total_damage: float = 0.0

    # Волны и спавн
    wave_number: int = 0
    enemies_to_spawn: int = 0
    spawn_queue: list = field(default_factory=list)
    spawn_timer: float = 0.0
    spawn_interval: int = SPAWN_INTERVAL
    wave_message: str = ""
    wave_message_timer: int = 0
    wave_rewarded: bool = False
    wave_in_progress: bool = False
    wave_log: list = field(default_factory=list)
    wave_total: int = 0
    wave_tavern_damage: int = 0

    # Сообщения и управление временем
    error_message: str = ""
    error_message_timer: int = 0
    game_speed: float = 1.0
    speed_level_index: int = 0
    game_mode: str = MODE_PREPARE
    difficulty: str = "normal"
    patron_god: str = "none"
    active_weather: Any = None
    weather_effect_timer: float = 0.0
    reroll_used: bool = False

    # Бонусы и прокачка
    active_cards: list = field(default_factory=list)
    rune_stats: dict = field(default_factory=dict)
    recipe_stats: dict = field(default_factory=dict)
    meta_bonuses: dict = field(default_factory=dict)
    card_bonuses: dict = field(default_factory=dict)
    shop_upgrades: list = field(default_factory=lambda: list(UPGRADES.keys()))

    # Модификаторы от редких карточек
    bonus_rune_luck: int = 0
    aura_speed_multiplier: float = 1.0
    spawn_mark_duration: int = 0
    spawn_mark_factor: float = 1.2
    desperation_damage_bonus: float = 0.0
    strongest_target_bonus: float = 0.0

    # Состояние UI и панелей
    hovered_hud_button: int = -1
    hovered_menu_button: int = -1
    hovered_end_button: int = -1
    hovered_card: int = -1
    hovered_choice: int = -1
    hovered_shop: int = -1
    hovered_prepare: int = -1
    hovered_settings: int = -1

    choice_panel_open: bool = False
    choice_panel_cells: list = field(default_factory=list)
    choice_panel_selected: Any = None
    choice_panel_recipes: list = field(default_factory=list)
    choice_panel_rune_summary: str = ""

    info_panel_open: bool = False
    info_cell: Any = None

    recipe_book_selected: str = "mjoelnir"
    recipe_book_scroll: int = 0

    settings_from: str = "menu"
    volume_drag: Any = None
    resolution_open: bool = False
    resolution_scroll: int = 0

    bestiary_tab: str = "monsters"
    bestiary_selected: Any = None
    bestiary_scroll: int = 0


    debug_menu_open: bool = False
    debug_open: bool = False
    debug_scroll: int = 0
    debug_selected: Any = None
    debug_hovered: int = -1
    debug_items: list = field(default_factory=list)

    bestiary_wave_builder: bool = False
    debug_custom_wave: list = field(default_factory=list)
    debug_override_wave: Any = None


        # --- Статистика урона по башням (панель по клавише Q) ---
    damage_records: dict = field(default_factory=dict)   # {(cx,cy): {kind, key, level, waves: {...}}}
    damage_history: list = field(default_factory=list)   # архив: руны, израсходованные в рецепты
    dmg_panel_open: bool = False                         # открыта ли панель прямо сейчас
    dmg_panel_scroll: int = 0                            # сдвиг прокрутки списка в панели
    dmg_panel_wave_filter: int = 0                       # 0 — показывать все волны, иначе номер волны


    # Совместимость со старым синтаксисом state["ключ"] и проверки "ключ" in state
    def __contains__(self, key):
        return isinstance(key, str) and hasattr(self, key)

    def __getitem__(self, key):
        return getattr(self, key)

    def __setitem__(self, key, value):
        setattr(self, key, value)

    def get(self, key, default=None):
        return getattr(self, key, default)

    def setdefault(self, key, default=None):
        if not hasattr(self, key):
            setattr(self, key, default)
        return getattr(self, key)

