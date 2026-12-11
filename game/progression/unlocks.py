# ============================================================
#  UNLOCKS.PY — система достижений и разблокируемого контента
#  Расположение: game/progression/unlocks.py
# ============================================================

# ============================================================
#  1. РЕЕСТР ЗАБЛОКИРОВАННОГО КОНТЕНТА
#     Чтобы заблокировать существующую башню/рецепт/монстра или добавить
#     нового — достаточно добавить или удалить запись в этих словарях!
# ============================================================

# Монстры, открываемые за серебро: key -> {"price": int, "hint": str}
UNLOCKABLE_MONSTERS = {
    "valkyrie": {
        "price": 200,
        "hint": "Небесная воительница (Полёт + Сопр. магии 25%)",
    },
    "fenrir_spawn": {
        "price": 250,
        "hint": "Свирепый волк-вожак (Ярость + Сопр. физ. урону 25%)",
    },
}

# Т1-руны, открываемые за достижения: rune_name -> achievement_id
UNLOCKABLE_RUNES = {
    "Турисаз": "damage_100k",
}

# Рецепты, открываемые за достижения: recipe_key -> achievement_id
UNLOCKABLE_RECIPES = {
    "skadi_bow": "reach_wave_15",
}

# ============================================================
#  2. РЕЕСТР 10 ДОСТИЖЕНИЙ
#     Формат: id -> {name, desc, target, progress_fn(save_data, state), reward_text}
# ============================================================
ACHIEVEMENTS = {
    "first_blood": {
        "name": "Первая кровь",
        "desc": "Пройдите 5-ю волну в любом забеге",
        "target": 5,
        "progress_fn": lambda sd, st: max(sd.get("stats", {}).get("max_wave_reached", 0), getattr(st, "wave_number", 0) if st else 0),
        "reward_text": "Почёт защитника таверны",
    },
    "reach_wave_15": {
        "name": "Ледяной бастион",
        "desc": "Дойдите до 15-й волны",
        "target": 15,
        "progress_fn": lambda sd, st: max(sd.get("stats", {}).get("max_wave_reached", 0), getattr(st, "wave_number", 0) if st else 0),
        "reward_text": "Открывает рецепт: Лук Скади",
    },
    "reach_wave_30": {
        "name": "Стена щитов Асгарда",
        "desc": "Дойдите до 30-й волны",
        "target": 30,
        "progress_fn": lambda sd, st: max(sd.get("stats", {}).get("max_wave_reached", 0), getattr(st, "wave_number", 0) if st else 0),
        "reward_text": "Знак ветерана Мидгарда",
    },
    "first_victory": {
        "name": "Спаситель таверны",
        "desc": "Одержите первую полную победу (40 волн)",
        "target": 1,
        "progress_fn": lambda sd, st: sd.get("stats", {}).get("total_wins", 0),
        "reward_text": "Слава зала пиров",
    },
    "damage_100k": {
        "name": "Молот Сварога",
        "desc": "Нанесите 100 000 суммарного урона за все игры",
        "target": 100000,
        "progress_fn": lambda sd, st: int(sd.get("stats", {}).get("total_damage", 0) + (getattr(st, "total_damage", 0) if st else 0)),
        "reward_text": "Открывает руну: Турисаз",
    },
    "damage_1m": {
        "name": "Гнев Рагнарёка",
        "desc": "Нанесите 1 000 000 суммарного урона за все игры",
        "target": 1000000,
        "progress_fn": lambda sd, st: int(sd.get("stats", {}).get("total_damage", 0) + (getattr(st, "total_damage", 0) if st else 0)),
        "reward_text": "Титул Разрушителя орд",
    },
    "endless_20": {
        "name": "Бесконечная доблесть",
        "desc": "Дойдите до 20-й волны в «Бесконечном Рагнарёке»",
        "target": 20,
        "progress_fn": lambda sd, st: sd.get("stats", {}).get("best_endless_wave", 0),
        "reward_text": "Закалка вечной зимы",
    },
    "waves_100": {
        "name": "Страж перекрёстка",
        "desc": "Пройдите суммарно 100 волн за все забеги",
        "target": 100,
        "progress_fn": lambda sd, st: sd.get("stats", {}).get("total_waves_passed", 0),
        "reward_text": "Опыт старого воеводы",
    },
    "silver_hoarder": {
        "name": "Сокровищница гномов",
        "desc": "Накопите 500 серебра в казне одновременно",
        "target": 500,
        "progress_fn": lambda sd, st: sd.get("silver", 0),
        "reward_text": "Благословение Брока",
    },
    "master_builder": {
        "name": "Зодчий рун",
        "desc": "Купите суммарно 10 улучшений в Лавке",
        "target": 10,
        "progress_fn": lambda sd, st: sum(sd.get("upgrades", {}).values()),
        "reward_text": "Мастерство кузницы",
    },
}
# ============================================================
#  3. API ПРОВЕРКИ И РАЗБЛОКИРОВКИ (строго для save_data игрока)
# ============================================================
def ensure_unlock_fields(save_data):
    """Гарантирует наличие списков открытий в save_data конкретного игрока."""
    save_data.setdefault("unlocked_achievements", [])
    save_data.setdefault("unlocked_monsters", [])
    save_data.setdefault("unlocked_runes", [])
    save_data.setdefault("unlocked_recipes", [])
    stats = save_data.setdefault("stats", {})
    stats.setdefault("max_wave_reached", 0)


def is_monster_unlocked(save_data, monster_key):
    if monster_key not in UNLOCKABLE_MONSTERS:
        return True
    return monster_key in save_data.get("unlocked_monsters", [])


def is_rune_unlocked(save_data, rune_name):
    if rune_name not in UNLOCKABLE_RUNES:
        return True
    return rune_name in save_data.get("unlocked_runes", [])


def is_recipe_unlocked(save_data, recipe_key):
    if recipe_key not in UNLOCKABLE_RECIPES:
        return True
    return recipe_key in save_data.get("unlocked_recipes", [])


def get_unlocked_runes_set(save_data):
    """Возвращает множество всех доступных данному игроку Т1-рун."""
    from game.towers.towers_setup import RUNES_CONFIG
    return {r for r in RUNES_CONFIG if is_rune_unlocked(save_data, r)}


def get_unlocked_recipes_set(save_data):
    """Возвращает множество всех доступных данному игроку рецептов."""
    from game.towers.towers_setup import RECIPES
    return {k for k in RECIPES if is_recipe_unlocked(save_data, k)}


def buy_monster_unlock(save_data, monster_key):
    """Покупает открытие монстра за серебро в save_data конкретного игрока."""
    ensure_unlock_fields(save_data)
    cfg = UNLOCKABLE_MONSTERS.get(monster_key)
    if not cfg or is_monster_unlocked(save_data, monster_key):
        return False
    price = cfg["price"]
    if save_data.get("silver", 0) < price:
        return False
    save_data["silver"] -= price
    save_data["unlocked_monsters"].append(monster_key)
    from game.progression.save import save_game
    save_game(save_data)
    return True


def evaluate_achievements(save_data, state=None):
    """Проверяет все достижения для save_data и автоматически открывает награды.
    Возвращает список названий только что полученных достижений."""
    ensure_unlock_fields(save_data)
    if state is not None:
        w = getattr(state, "wave_number", 0)
        if w > save_data["stats"].get("max_wave_reached", 0):
            save_data["stats"]["max_wave_reached"] = w

    newly_unlocked = []
    done_set = set(save_data["unlocked_achievements"])

    for ach_id, cfg in ACHIEVEMENTS.items():
        if ach_id in done_set:
            continue
        cur_val = cfg["progress_fn"](save_data, state)
        if cur_val >= cfg["target"]:
            save_data["unlocked_achievements"].append(ach_id)
            done_set.add(ach_id)
            newly_unlocked.append(cfg["name"])

    # Синхронизируем разблокированные руны и рецепты с выполненными достижениями
    for rune_name, req_ach in UNLOCKABLE_RUNES.items():
        if req_ach in done_set and rune_name not in save_data["unlocked_runes"]:
            save_data["unlocked_runes"].append(rune_name)

    for rkey, req_ach in UNLOCKABLE_RECIPES.items():
        if req_ach in done_set and rkey not in save_data["unlocked_recipes"]:
            save_data["unlocked_recipes"].append(rkey)

    if newly_unlocked:
        from game.progression.save import save_game
        save_game(save_data)

    return newly_unlocked
