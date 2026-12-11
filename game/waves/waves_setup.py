# ============================================================
#  WAVES_SETUP.PY — настройка волн, этапов и бесконечного режима
#  Расположение: game/waves/waves_setup.py
# ============================================================

from game.core.config import ENEMY_TYPES

# Автоматический набор ключей боссов из enemies.json ("is_boss": true)
BOSS_TYPES = {key for key, data in ENEMY_TYPES.items() if data.get("is_boss", False)}

# ------------------------------------------------------------
# 1. РУЧНЫЕ ВОЛНЫ (обучающий этап: волны 1–10)
#    {враг: кол-во}   -> враги перемешаются, боссы выйдут В САМОМ КОНЦЕ.
#    [(враг, кол-во)] -> враги выйдут СТРОГО ПО ОЧЕРЕДИ (фазами).
# ------------------------------------------------------------
WAVE_CONFIG = {
    1:  {"small_rat": 6},
    2:  {"draugr": 4, "aptergang": 4},
    3:  {"big_rat": 4, "troll": 1},
    4:  {"berserker": 4, "haugbui": 2},
    5:  {"nix": 2, "fossegrim": 6},
    6:  {"einherjar": 8},
    7:  {"wolf": 8, "lindworm": 6},
    8:  {"warg": 6, "seer": 2, "troll": 2},
    9:  {"haugbui": 4, "berserker": 5, "aptergang": 4},
    10: {"jotun": 6, "dragon": 1, "hel": 1},
}

# ------------------------------------------------------------
# 2. ТЕМАТИЧЕСКИЕ ШАБЛОНЫ ЭТАПОВ (волны 11–40)
#    Для каждой волны выбирается одна из тематических связок врагов,
#    а на юбилейных волнах (milestone_bosses) в конце выходят боссы.
# ------------------------------------------------------------
WAVE_STAGE_TEMPLATES = [
    {
        "range": (11, 20),
        "base_count": 12,
        "count_per_wave": 1,
        "themes": [
            {"weights": {"small_rat": 5, "big_rat": 3, "wolf": 3}},
            {"weights": {"berserker": 4, "warg": 4, "einherjar": 3}},
            {"weights": {"haugbui": 3, "troll": 3, "seer": 2}},
            {"weights": {"nix": 2, "fossegrim": 5, "aptergang": 3}},
            {"weights": {"lindworm": 3, "jotun": 2, "berserker": 3}},
        ],
        "milestone_bosses": {
            15: {"dragon": 1},
            20: {"hel": 1, "dragon": 1},
        },
    },
    {
        "range": (21, 30),
        "base_count": 18,
        "count_per_wave": 1,
        "themes": [
            {"weights": {"warg": 5, "wolf": 4, "berserker": 4, "fenrir_spawn": 3}},
            {"weights": {"haugbui": 4, "troll": 4, "jotun": 3, "seer": 2}},
            {"weights": {"nix": 3, "fossegrim": 6, "einherjar": 4, "valkyrie": 3}},
            {"weights": {"lindworm": 4, "jotun": 3, "seer": 2, "valkyrie": 2}},
        ],
        "milestone_bosses": {
            25: {"dragon": 2},
            30: {"hel": 2, "dragon": 1},
        },
    },
    {
        "range": (31, 40),
        "base_count": 26,
        "count_per_wave": 1,
        "themes": [
            {"weights": {"warg": 5, "einherjar": 5, "berserker": 4, "seer": 2}},
            {"weights": {"jotun": 4, "lindworm": 4, "haugbui": 3, "troll": 3}},
            {"weights": {"nix": 3, "fossegrim": 6, "lindworm": 4, "seer": 2}},
        ],
        "milestone_bosses": {
            35: {"dragon": 2, "hel": 1},
            40: {"dragon": 3, "hel": 2},
        },
    },
]

# ------------------------------------------------------------
# 3. БЕСКОНЕЧНЫЙ РЕЖИМ (волны 41+ в «Бесконечном Рагнарёке»)
#    Новые враги из enemies.json подхватываются автоматически через
#    default_weight, если не указаны явно в weights.
# ------------------------------------------------------------
ENDLESS_WAVE_SETTINGS = {
    "base_count": 14,
    "default_weight": 10,
    "weights": {
        "draugr": 8,
        "small_rat": 10,
        "big_rat": 10,
        "aptergang": 10,
        "wolf": 12,
        "warg": 14,
        "berserker": 14,
        "einherjar": 14,
        "haugbui": 12,
        "troll": 10,
        "fossegrim": 10,
        "nix": 6,
        "seer": 8,
        "lindworm": 10,
        "jotun": 8,
        "valkyrie": 9,
        "fenrir_spawn": 9,
    },
}
