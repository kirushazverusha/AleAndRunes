# ============================================================
#  META.PY — мета-прогрессия
#  Применение апгрейдов к забегу, начисление Серебра
# ============================================================

# Импортируем настройки
from game.core.config import DEBUG  # флаг вывода отладочных сообщений в консоль
from game.core.game_rules import (
    UPGRADES,                                    # словарь всех постоянных улучшений из лавки
    SILVER_PER_WAVE,                             # награда серебром за каждую пройденную волну
    SILVER_WIN_BONUS,                            # бонус серебра за полную победу в забеге
    SILVER_LOSE_BONUS,                           # утешительный бонус серебра при поражении
    MAX_TAVERN_HP_CAP as MAX_TAVERN_HP_LIMIT,    # абсолютный предел прокачки макс. здоровья таверны
    MAX_WAVES,                                   # общее количество волн до победы
    DIFFICULTY_MODES,                            # модификаторы сложности забега
)

# Импортируем функции сохранения
from game.progression.save import add_silver, save_game, get_upgrade_bonuses, update_endless_record

# ---------- ПРИМЕНЕНИЕ БОНУСОВ К ЗАБЕГУ ----------
def apply_bonuses_to_state(state, save_data):
    """
    Применяет все бонусы от апгрейдов к состоянию забега.
    Вызывать ОДИН РАЗ при старте нового забега.
    """
    # Получаем все бонусы от купленных апгрейдов
    bonuses = get_upgrade_bonuses(save_data)

    # --- 1. HP таверны ---
    if bonuses["max_hp"] > 0:
        # Увеличиваем максимальное HP, но не выше лимита
        new_max = min(MAX_TAVERN_HP_LIMIT,
                      state["max_tavern_hp"] + bonuses["max_hp"])
        state["max_tavern_hp"] = new_max
        # И текущее HP тоже увеличиваем
        state["tavern_hp"] = new_max

    # --- 2. Дополнительные руны в руке ---
    # (обрабатывается при генерации руки в main)

    # --- 3. Процент урона ---
    if bonuses["damage_percent"] > 0:
        # Усиливаем руны: {руна: {уровень: {"damage": ..., ...}}}
        for rune_type in state["rune_stats"]:
            for lvl in state["rune_stats"][rune_type]:
                stats = state["rune_stats"][rune_type][lvl]
                if "damage" in stats:
                    stats["damage"] = int(
                        stats["damage"] * (1 + bonuses["damage_percent"] / 100)
                    )
        # И рецепты — так же, как карточка «урон» в main.py
        for rkey in state.get("recipe_stats", {}):
            if "damage" in state["recipe_stats"][rkey]:
                state["recipe_stats"][rkey]["damage"] = int(
                    state["recipe_stats"][rkey]["damage"]
                    * (1 + bonuses["damage_percent"] / 100)
                )

    # --- 4. Реген HP таверны ---
    if bonuses["tavern_regen"] > 0:
        state["tavern_regen"] += bonuses["tavern_regen"]

    # --- 5. Удача на руны ---
    # (обрабатывается при генерации руки в runes)

    # Сохраняем бонусы в state для дальнейшего использования
    state["meta_bonuses"] = bonuses

    if DEBUG:
        print(f"Бонусы применены: {bonuses}")


# ---------- НАЧИСЛЕНИЕ СЕРЕБРА ЗА ЗАБЕГ ----------
def calculate_silver_for_run(state):
    """
    Считает, сколько Серебра игрок заработал за забег.
    Возвращает число.
    """
    # --- 1. Серебро за пройденные волны ---
    # Если волна 5 — значит пройдено 4 волны (текущая ещё идёт)
    # Если победа (10/10) — все 10 пройдены
    waves_passed = state["wave_number"]                # пройдено волн
    silver_waves = waves_passed * SILVER_PER_WAVE      # 10 за каждую

    # --- 2. Бонус за победу/поражение ---
    silver_bonus = 0
    if state["game_mode"] == "win":                    # если победа
        silver_bonus = SILVER_WIN_BONUS                # +50
    elif state["game_mode"] == "lose":                 # если поражение
        silver_bonus = SILVER_LOSE_BONUS               # +0 (пока)

    # --- 3. Итого ---
    total = silver_waves + silver_bonus

    return total


# ---------- НАЧИСЛЕНИЕ ПОСЛЕ ЗАБЕГА ----------
def reward_after_run(state, save_data, won):
    """
    Начисляет Серебро после забега и сохраняет.
    won — True если победа, False если поражение.
    Возвращает количество начисленного Серебра.
    """
    # --- 1. Считаем Серебро ---
    waves_passed = state["wave_number"]                # сколько волн пройдено
    silver_waves = waves_passed * SILVER_PER_WAVE      # 10 за каждую

    # Бонус за победу
    silver_bonus = SILVER_WIN_BONUS if won else SILVER_LOSE_BONUS

    # Учитываем бонус сложности (например, Суровая зима даёт +30%)
    diff_cfg = DIFFICULTY_MODES.get(state.get("difficulty", "normal"), {})
    silver_mult = diff_cfg.get("silver_mult", 1.0)

    # Итого
    total_silver = int(round((silver_waves + silver_bonus) * silver_mult))

    # --- 2. Добавляем в сохранение ---
    add_silver(save_data, total_silver)

    # --- 3. Обновляем статистику ---
    if won:
        save_data["stats"]["total_wins"] += 1          # +1 победа
    else:
        save_data["stats"]["total_losses"] += 1        # +1 поражение

    save_data["stats"]["total_waves_passed"] += waves_passed   # +волны
    save_data["stats"]["total_damage"] += int(state["total_damage"])  # +урон
    if DIFFICULTY_MODES.get(state.get("difficulty", "normal"), {}).get("endless", False):
        update_endless_record(save_data, waves_passed)

    # --- 4. Сохраняем на диск ---
    save_game(save_data)

    if DEBUG:
        print(f"За забег начислено: {total_silver} Серебра "
              f"(волн: {waves_passed}, победа: {won})")

    return total_silver


# ---------- ДОПОЛНИТЕЛЬНЫЕ РУНЫ ОТ АПГРЕЙДА ----------
def get_extra_runes(save_data):
    """
    Возвращает количество дополнительных рун в руке
    (от апгрейда «Богатая рука»).
    """
    bonuses = get_upgrade_bonuses(save_data)
    return bonuses.get("extra_rune", 0)


# ---------- УДАЧА НА РУНЫ ----------
def get_rune_luck(save_data):
    """
    Возвращает бонус к шансу высокого уровня рун (в процентах).
    От апгрейда «Мудрость рун».
    """
    bonuses = get_upgrade_bonuses(save_data)
    return bonuses.get("rune_luck", 0)