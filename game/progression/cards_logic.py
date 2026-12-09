# ============================================================
#  CARDS_LOGIC.PY — пул карточек бонусов и логика их применения
#  Расположение: game/cards/cards_logic.py
# ============================================================

import random
from game.core.config import MODE_CARD_SELECT, MODE_PLAYING


def _card_delta(st, key, requested, cap):
    bonuses = st.setdefault("card_bonuses", {})
    current = bonuses.get(key, 0)
    delta = max(0, min(requested, cap - current))
    bonuses[key] = current + delta
    return delta


def apply_damage_boost(st, amount=3):
    delta = _card_delta(st, "damage_percent", amount, 15)
    # Усиливаем руны
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "damage" in stats:
                stats["damage"] = max(1, int(stats["damage"] * (1 + delta / 100)))
    # Усиливаем рецепты (они в state["recipe_stats"])
    if "recipe_stats" in st:
        for rkey in st["recipe_stats"]:
            if "damage" in st["recipe_stats"][rkey]:
                st["recipe_stats"][rkey]["damage"] = max(
                    1, int(st["recipe_stats"][rkey]["damage"] * (1 + delta / 100))
                )


def apply_range_boost(st, amount=0.2):
    delta = _card_delta(st, "range", amount, 0.6)
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "range" in stats:
                stats["range"] += delta
    for recipe in st.get("recipe_stats", {}).values():
        if "range" in recipe:
            recipe["range"] += delta


def apply_speed_boost(st, amount=4):
    delta = _card_delta(st, "speed_percent", amount, 20)
    multiplier = 1 + delta / 100
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "attack_speed" in stats:
                stats["attack_speed"] *= multiplier
    for recipe in st.get("recipe_stats", {}).values():
        if "attack_speed" in recipe:
            recipe["attack_speed"] *= multiplier


def apply_tavern_heal(st, amount=15):
    st["tavern_hp"] = min(st["max_tavern_hp"], st["tavern_hp"] + amount)


def apply_tavern_regen(st, amount=2):
    delta = _card_delta(st, "tavern_regen", amount, 6)
    st["tavern_regen"] += delta


def apply_max_hp(st, amount=10):
    delta = _card_delta(st, "max_hp", amount, 30)
    st["max_tavern_hp"] = min(999, st["max_tavern_hp"] + delta)
    st["tavern_hp"] += delta
def apply_declarative_card(st, spec):
    """Универсальный обработчик карт, заданных словарём параметров."""
    stat = spec["stat"]
    mode = spec.get("mode", "add")  # "add" или "pct"
    amount = spec["amount"]
    cap = spec.get("cap")
    delta = _card_delta(st, spec.get("cap_key", stat), amount, cap) if cap is not None else amount
    if delta <= 0:
        return

    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if stat in stats and stats[stat] > 0:
                if mode == "pct":
                    val = stats[stat] * (1 + delta / 100)
                    stats[stat] = max(1, int(val)) if isinstance(stats[stat], int) else val
                else:
                    stats[stat] += delta

    for recipe in st.get("recipe_stats", {}).values():
        if stat in recipe and recipe[stat] > 0:
            if mode == "pct":
                val = recipe[stat] * (1 + delta / 100)
                recipe[stat] = max(1, int(val)) if isinstance(recipe[stat], int) else val
            else:
                recipe[stat] += delta


# Чтобы добавить новую карту, достаточно дописать кортеж в CARDS_POOL
# (можно передать функцию или словарь {"stat": ..., "mode": "pct"|"add", "amount": ..., "cap": ...})
CARDS_POOL = [
    ("Ярость Уруза",    "+3% урона всем башням (лимит +15%)",  apply_damage_boost, "permanent", 3),
    ("Взор Хеймдалля",  "+0.2 к радиусу башен (лимит +0.6)",  apply_range_boost,  "permanent", 0.2),
    ("Скорость Совело", "+4% к скорости атаки (лимит +20%)",  apply_speed_boost,  "permanent", 4),
    ("Милость Фрейи",   "+15 HP таверны",                    apply_tavern_heal,  "instant",   15),
    ("Стойкость Асов",  "+2 HP регена после волны (лимит +6)", apply_tavern_regen, "permanent", 2),
    ("Щит Валгаллы",    "+10 к макс. HP таверны (лимит +30)", apply_max_hp,       "permanent", 10),
]


def show_cards(st):
    st["active_cards"] = random.sample(CARDS_POOL, min(3, len(CARDS_POOL)))
    st["game_mode"] = MODE_CARD_SELECT


def pick_card(st, index):
    if 0 <= index < len(st["active_cards"]):
        name, desc, handler, ctype, amount = st["active_cards"][index]
        if isinstance(handler, dict):
            apply_declarative_card(st, handler)
        else:
            handler(st, amount)
    st["game_mode"] = MODE_PLAYING

def should_show_cards(wave_number):
    """Возвращает True на 5-й волне и далее каждые 10 волн (5, 15, 25, 35...)."""
    return wave_number % 10 == 5

