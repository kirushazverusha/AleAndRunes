# ============================================================
#  DAMAGE_STATS.PY — учёт урона по каждой башне
#  Расположение: game/core/damage_stats.py
# ============================================================
"""
Хранит урон каждой башни (рунной и рецептной) по волнам и типам врагов.

Структура state.damage_records:
    {(cx, cy): {                      # ключ — клетка башни на поле
        "kind":  "rune" | "recipe",   # руна или сборка-рецепт
        "key":   "Уруз" | "plasma",   # имя руны или ключ рецепта
        "level": 3,                   # уровень руны (у рецептов всегда 1)
        "waves": {                    # разбивка по волнам
            1: {                      # номер волны
                "total":   123.0,     # суммарный урон за волну
                "kills":   4,         # скольких врагов добила эта башня
                "targets": {"draugr": 80.0, "wolf": 43.0},  # урон по типам врагов
            }
        }
    }}

Ключ записи — клетка башни. Если на клетке появилась ДРУГАЯ башня
(например, собрали рецепт поверх руны) — счёт начинается заново,
чтобы панель не показывала «мёртвые» башни.
"""


def _tower_identity(state, source_cell):
    """Определяет, что стоит на клетке-стрелке сейчас: руна или рецепт-башня.

    Возвращает пару (kind, key):
        ("rune",   "Уруз")   — обычная башня из руны;
        ("recipe", "plasma") — башня, собранная из рецепта;
        (None, None)         — клетка пустая или это стена/таверна.
    Нужна, чтобы отличать «сменилась башня на клетке» от «та же башня».
    """
    data = state.placed_runes.get(source_cell)      # что стоит на клетке
    if not data:
        return None, None                           # клетки нет — атрибуции нет
    if data.get("type") == "recipe_tower":
        return "recipe", data.get("recipe")         # рецепт-башня: ключ = имя рецепта
    if data.get("type") == "tower":
        return "rune", data.get("rune")             # рунная башня: ключ = имя руны
    return None, None                               # стены и прочее урон не наносят


def record_damage(state, damage, source_type, source_key, source_cell, target=None):
    """Главная «воронка»: сюда стекается ВЕСЬ урон игры.

    state       — GameState (текущий забег);
    damage      — сколько урона реально прошло (после брони/иммунитетов);
    source_type — "rune" или "recipe" (то же, что в damage_callback);
    source_key  — "Уруз" / "plasma" (имя руны или ключ рецепта);
    source_cell — (cx, cy) клетки башни-стрелка. None = источник неизвестен
                  (такой урон в панель не попадает, чтобы не врать);
    target      — объект Enemy или None (если цель неизвестна).
    """
    if not damage or damage <= 0 or source_cell is None:
        return                                      # пустышки и «анонимный» урон не пишем

    kind, key = _tower_identity(state, source_cell) # кто сейчас стоит на клетке

    rec = state.damage_records.get(source_cell)
    if rec is not None and (rec["key"] != key or rec["kind"] != kind):
        # Башня на клетке сменилась (например, Уруз собран в Плазму).
        # Старую статистику НЕ стираем — переносим в архив с пометкой,
        # что теперь стоит на её месте
        rec["cell"] = source_cell
        rec["absorbed_by"] = key                     # ключ новой башни ("plasma") или None
        state.damage_history.append(rec)             # уходи в архив, заслужила
        rec = None                                   # для новой башни счёт начнётся с нуля

    if rec is None:
        if key is None:                             # клетка пустая (например, рецепт съел руны и сам исчез из placed_runes)
            return
        rec = {"kind": kind, "key": key, "level": 1, "waves": {}}
        state.damage_records[source_cell] = rec     # заводим новую запись

    # Обновляем уровень в записи: у рунной башни он берётся из placed_runes,
    # у рецепта всегда 1 (сила рецепта зависит от рун, а не от "уровня" самой башни)
    data = state.placed_runes.get(source_cell, {})
    rec["level"] = data.get("level", 1) if data.get("type") == "tower" else 1

    # Урон пишем на ТЕКУЩУЮ волну (даже если враг пришёл из прошлой —
    # тик яда, добивший врага в новой волне, честно уйдёт в новую)
    wave = max(1, state.wave_number)                # на 0-й (подготовка) считаем как волну 1
    wave_rec = rec["waves"].setdefault(wave, {"total": 0.0, "kills": 0, "targets": {}})
    wave_rec["total"] += damage                     # копим общий урон за волну

    if target is not None:                          # если знаем, КОГО били
        etype = getattr(target, "type_key", None) or "неизвестно"  # тип врага ("draugr", ...)
        wave_rec["targets"][etype] = wave_rec["targets"].get(etype, 0) + damage
        # Добивающий удар: take_damage уже вычла HP до нуля, проверяем
        if getattr(target, "hp", 1) <= 0:
            wave_rec["kills"] += 1                  # убийство засчитывается башне, чей удар оказался смертельным


def get_aggregated_stats(state):
    """Возвращает (sources, total_damage) из единой базы damage_records + damage_history.
    sources — список (display_name, damage, color), отсортированный по убыванию урона."""
    from game.towers.towers_setup import RECIPES, RUNE_COLORS

    totals = {}
    all_records = list(state.damage_records.values()) + list(state.damage_history)
    for rec in all_records:
        kind = rec.get("kind")
        key = rec.get("key")
        if not key:
            continue
        dmg = sum(w.get("total", 0.0) for w in rec.get("waves", {}).values())
        if dmg <= 0:
            continue
        totals[(kind, key)] = totals.get((kind, key), 0.0) + dmg

    sources = []
    for (kind, key), dmg in totals.items():
        if kind == "recipe":
            recipe = RECIPES.get(key, {})
            name = recipe.get("name", key)
            color = recipe.get("color", (255, 220, 100))
        else:
            name = key
            color = RUNE_COLORS.get(key, (200, 200, 200))
        sources.append((name, dmg, color))

    sources.sort(key=lambda x: x[1], reverse=True)
    return sources, state.total_damage


