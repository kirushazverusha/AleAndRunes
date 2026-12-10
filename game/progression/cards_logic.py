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

def apply_damage_boost(st, amount=5):
    delta = _card_delta(st, "damage_percent", amount, 30)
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


def apply_range_boost(st, amount=0.25):
    delta = _card_delta(st, "range", amount, 1.0)
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "range" in stats:
                stats["range"] += delta
    for recipe in st.get("recipe_stats", {}).values():
        if "range" in recipe:
            recipe["range"] += delta


def apply_speed_boost(st, amount=6):
    delta = _card_delta(st, "speed_percent", amount, 30)
    multiplier = 1 + delta / 100
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "attack_speed" in stats:
                stats["attack_speed"] *= multiplier
    for recipe in st.get("recipe_stats", {}).values():
        if "attack_speed" in recipe:
            recipe["attack_speed"] *= multiplier


def apply_tavern_heal(st, amount=25):
    st["tavern_hp"] = min(st["max_tavern_hp"], st["tavern_hp"] + amount)


def apply_tavern_regen(st, amount=3):
    delta = _card_delta(st, "tavern_regen", amount, 12)
    st["tavern_regen"] += delta


def apply_max_hp(st, amount=15):
    delta = _card_delta(st, "max_hp", amount, 60)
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

# ============================================================
#  ОБРАБОТЧИКИ РЕДКИХ КАРТОЧЕК (модульно: 1 функция = 1 дар)
# ============================================================
def apply_brokkr_forge(st, amount=1):
    """Повышает уровень всех стоящих на поле рун-башен на +1 (до 5)."""
    for data in st.placed_runes.values():
        if data.get("type") == "tower":
            data["level"] = min(5, data.get("level", 1) + int(amount))


def apply_odin_eye(st, amount=0.25):
    """Башни с прицелом «Сильнейший» наносят +25% урона."""
    st.strongest_target_bonus += amount


def apply_mimir_wisdom(st, amount=30):
    """+30% к шансу выпадения рун более высокого уровня."""
    st.bonus_rune_luck += int(amount)


def apply_thor_wrath(st, amount=25):
    """+25% к урону всех башен из рецептов."""
    mult = 1 + amount / 100.0
    for recipe in st.recipe_stats.values():
        if "damage" in recipe and recipe["damage"] > 0:
            recipe["damage"] = max(1, int(recipe["damage"] * mult))


def apply_niflheim_breath(st, amount=0.15):
    """Усиливает все замедления на 15% (множитель скорости врага уменьшается)."""
    for levels in st.rune_stats.values():
        for stats in levels.values():
            for key in ("slow_factor", "aura_slow_factor"):
                if key in stats:
                    stats[key] = max(0.15, round(stats[key] - amount, 2))
    for recipe in st.recipe_stats.values():
        for key in ("slow_factor", "aura_slow_factor"):
            if key in recipe:
                recipe[key] = max(0.15, round(recipe[key] - amount, 2))


def apply_jormungandr_venom(st, amount=50):
    """+50% к урону и длительности любого яда."""
    mult = 1 + amount / 100.0
    for levels in st.rune_stats.values():
        for stats in levels.values():
            if "poison_dps" in stats:
                stats["poison_dps"] = max(1, int(stats["poison_dps"] * mult))
            if "poison_duration" in stats:
                stats["poison_duration"] = int(stats["poison_duration"] * mult)
    for recipe in st.recipe_stats.values():
        if "poison_dps" in recipe:
            recipe["poison_dps"] = max(1, int(recipe["poison_dps"] * mult))
        if "poison_duration" in recipe:
            recipe["poison_duration"] = int(recipe["poison_duration"] * mult)


def apply_loki_curse(st, amount=360):
    """Враги выходят на поле уже с Меткой (+20% входящего урона на 6 сек)."""
    st.spawn_mark_duration = max(st.spawn_mark_duration, int(amount))
    st.spawn_mark_factor = 1.2


def apply_valhalla_echo(st, amount=2.0):
    """Ауры ускорения (Альгиз) действуют в 2 раза сильнее."""
    st.aura_speed_multiplier *= amount


def apply_berserker_rune(st, amount=0.40):
    """До +40% урона всем башням пропорционально потерянному HP таверны."""
    st.desperation_damage_bonus = max(st.desperation_damage_bonus, amount)


def apply_thunder_hammer(st, amount=0.5):
    """+0.5 к радиусу сплэша и +0.5 сек (30 кадров) к оглушению."""
    for levels in st.rune_stats.values():
        for stats in levels.values():
            if "splash_radius" in stats:
                stats["splash_radius"] = round(stats["splash_radius"] + amount, 2)
            if "stun_duration" in stats:
                stats["stun_duration"] += int(amount * 60)
    for recipe in st.recipe_stats.values():
        if "splash_radius" in recipe:
            recipe["splash_radius"] = round(recipe["splash_radius"] + amount, 2)
        if "stun_duration" in recipe:
            recipe["stun_duration"] += int(amount * 60)


# Единый реестр карточек:
# Формат: (название, описание, обработчик, тип_действия, значение, редкость)
CARDS_POOL = [
    # --- Обычные дары ---
    ("Ярость Уруза",       "+5% урона всем башням (лимит +30%)",          apply_damage_boost,      "permanent", 5,    "common"),
    ("Взор Хеймдалля",     "+0.25 к радиусу башен (лимит +1.0)",         apply_range_boost,       "permanent", 0.25, "common"),
    ("Скорость Совело",    "+6% к скорости атаки (лимит +30%)",          apply_speed_boost,       "permanent", 6,    "common"),
    ("Милость Фрейи",      "+25 HP таверны",                            apply_tavern_heal,       "instant",   25,   "common"),
    ("Стойкость Асов",     "+3 HP регена после волны (лимит +12)",        apply_tavern_regen,      "permanent", 3,    "common"),
    ("Щит Валгаллы",       "+15 к макс. HP таверны (лимит +60)",         apply_max_hp,            "permanent", 15,   "common"),

    # --- Редкие дары (без увеличения лимитов стен, башен и размера руки) ---
    ("Кузница Брока",      "Повышает уровень всех рун на поле на +1",    apply_brokkr_forge,      "instant",   1,    "rare"),
    ("Око Одина",          "Башни в режиме «Сильнейший» бьют на 25% сильнее", apply_odin_eye,      "permanent", 0.25, "rare"),
    ("Мудрость Мимира",    "+30% к шансу рун более высокого уровня",      apply_mimir_wisdom,      "permanent", 30,   "rare"),
    ("Гнев Тора",          "+25% урона всем башням из рецептов",          apply_thor_wrath,        "permanent", 25,   "rare"),
    ("Дыхание Нифльхейма", "Замедления от рун и аур сильнее на 15%",      apply_niflheim_breath,   "permanent", 0.15, "rare"),
    ("Яд Мирового Змея",   "+50% к урону и длительности любого яда",      apply_jormungandr_venom, "permanent", 50,   "rare"),
    ("Проклятие Локи",     "Враги появляются с Меткой (+20% урона, 6с)", apply_loki_curse,        "permanent", 360,  "rare"),
    ("Эхо Вальгаллы",      "Ауры ускорения Альгиз сильнее в 2 раза",      apply_valhalla_echo,     "permanent", 2.0,  "rare"),
    ("Руна Берсерка",      "До +40% урона по мере потери HP таверны",     apply_berserker_rune,    "permanent", 0.40, "rare"),
    ("Молот Громовержца",  "+0.5 к радиусу сплэша и +0.5с к оглушению",   apply_thunder_hammer,    "permanent", 0.5,  "rare"),
]

RARE_CARD_CHANCE = 0.22  # 22% шанс на каждый слот при выборе дара
def show_cards(st):
    from game.progression.pantheon import PATRON_GODS
    god_cfg = PATRON_GODS.get(getattr(st, "patron_god", "none"), {})
    rare_chance = RARE_CARD_CHANCE + god_cfg.get("rare_card_bonus", 0.0)

    common_cards = [c for c in CARDS_POOL if (len(c) < 6 or c[5] == "common")]
    rare_cards = [c for c in CARDS_POOL if (len(c) >= 6 and c[5] == "rare")]

    chosen = []
    avail_common = list(common_cards)
    avail_rare = list(rare_cards)

    for _ in range(3):
        pick_rare = bool(avail_rare) and (random.random() < rare_chance or not avail_common)
        pool = avail_rare if pick_rare else avail_common
        if not pool:
            break
        card = random.choice(pool)
        pool.remove(card)
        chosen.append(card)

    st["active_cards"] = chosen
    st["game_mode"] = MODE_CARD_SELECT


def pick_card(st, index):
    if 0 <= index < len(st["active_cards"]):
        card = st["active_cards"][index]
        name, desc, handler, ctype, amount = card[:5]
        if isinstance(handler, dict):
            apply_declarative_card(st, handler)
        else:
            handler(st, amount)
    st["game_mode"] = MODE_PLAYING

def should_show_cards(wave_number):
    """Возвращает True на 5-й волне и далее каждые 10 волн (5, 15, 25, 35...)."""
    return wave_number % 10 == 5

