# ============================================================
#  SAVE.PY — сохранение и загрузка прогресса
#  Работа с файлом save.json (Серебро, апгрейды)
# ============================================================

# Импортируем json — стандартная библиотека для работы с JSON
import json

# Импортируем os — для проверки существования файла
import os

# Импортируем настройки из config
from game.core.config import DEBUG, PROJECT_ROOT
from game.core.game_rules import UPGRADES


# ---------- ПУТЬ К ФАЙЛУ СОХРАНЕНИЯ ----------
# Файл всегда лежит в корне проекта AleAndRunes
SAVE_FILE = os.path.join(PROJECT_ROOT, "save.json")



# ---------- СОЗДАНИЕ ПУСТОГО СОХРАНЕНИЯ ----------
def make_empty_save():
    """
    Возвращает словарь с начальным (пустым) сохранением.
    Используется, если файла нет или он повреждён.
    """
    return {
        "silver": 0,                            # всего Серебра
        "upgrades": {                           # уровни апгрейдов
            key: 0 for key in UPGRADES          # все на 0
        },
        "stats": {                              # общая статистика
            "total_waves_passed": 0,            # всего пройдено волн
            "total_wins": 0,                    # всего побед
            "total_losses": 0,                  # всего поражений
            "total_damage": 0,                  # всего нанесено урона
            "best_endless_wave": 0,             # рекорд волн в Бесконечном Рагнарёке
        },
        "settings": {                           # НАСТРОЙКИ
            "fullscreen": False,                # полноэкранный режим
        },
    }


# ---------- ЗАГРУЗКА ----------
def load_save():
    """
    Загружает сохранение из файла save.json.
    Если файла нет — возвращает пустое сохранение.
    Если файл повреждён — тоже возвращает пустое.
    """
    # Если файла нет — сразу возвращаем пустое
    if not os.path.exists(SAVE_FILE):
        if DEBUG:
            print("Сохранение не найдено. Создано новое.")
        return make_empty_save()

    try:
        # Открываем файл на чтение
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)                 # читаем JSON

        # Проверяем, что в сохранении есть все нужные поля
        # Если чего-то нет — добавляем
        if "silver" not in data:
            data["silver"] = 0
        if "upgrades" not in data:
            data["upgrades"] = {key: 0 for key in UPGRADES}
        if "stats" not in data:
            data["stats"] = {
                "total_waves_passed": 0,
                "total_wins": 0,
                "total_losses": 0,
                "total_damage": 0,
                "best_endless_wave": 0,
            }
        elif "best_endless_wave" not in data["stats"]:
            data["stats"]["best_endless_wave"] = 0
        if "settings" not in data:                  # если нет настроек
            data["settings"] = {"fullscreen": False}  # создаём

        # Проверяем, что все апгрейды из UPGRADES есть в сохранении
        for key in UPGRADES:
            if key not in data["upgrades"]:
                data["upgrades"][key] = 0           # добавляем новый апгрейд

        if DEBUG:
            print(f"Сохранение загружено. Серебро: {data['silver']}")
        return data

    except (json.JSONDecodeError, IOError) as e:
        # Если файл повреждён — возвращаем пустое сохранение
        print(f"Ошибка загрузки сохранения: {e}. Создано новое.")  # ошибка — показываем всегда
        return make_empty_save()


# ---------- СОХРАНЕНИЕ ----------
def save_game(data):
    """
    Сохраняет данные в файл save.json.
    data — словарь сохранения.
    """
    try:
        # Открываем файл на запись
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            # Записываем JSON с отступами (для читаемости)
            # ensure_ascii=False — чтобы русские буквы сохранялись нормально
            json.dump(data, f, ensure_ascii=False, indent=2)

        if DEBUG:
            print(f"Сохранение записано. Серебро: {data['silver']}")

    except IOError as e:
        # Если не удалось записать — сообщаем об ошибке
        print(f"Ошибка сохранения: {e}")  # ошибка — показываем всегда
# ---------- ДОБАВИТЬ СЕРЕБРО ----------
def add_silver(data, amount):
    """
    Добавляет Серебро в сохранение.
    Возвращает новое количество.
    """
    data["silver"] += amount                    # добавляем
    return data["silver"]                       # возвращаем новое значение


def update_endless_record(data, wave_number):
    """Обновляет рекорд пройденных волн в Бесконечном Рагнарёке."""
    stats = data.setdefault("stats", {})
    prev = stats.get("best_endless_wave", 0)
    if wave_number > prev:
        stats["best_endless_wave"] = wave_number
        save_game(data)
        return True
    return False

# ---------- ПОКУПКА АПГРЕЙДА ----------
def buy_upgrade(data, upgrade_key):
    """
    Пытается купить один уровень апгрейда.
    Возвращает True, если покупка успешна, False — если нет.
    """
    # Проверяем, что такой апгрейд существует
    if upgrade_key not in UPGRADES:
        return False

    upgrade = UPGRADES[upgrade_key]             # данные апгрейда
    current_level = data["upgrades"].get(upgrade_key, 0)  # текущий уровень

    # Проверяем, не достигнут ли максимум
    if current_level >= upgrade["max_level"]:
        return False                            # уже максимум

    # Считаем цену: базовая × 1.5^(уровень)
    # Например: 100, 150, 225, 337, 506
    price = int(upgrade["base_price"] * (1.5 ** current_level))

    # Проверяем, хватает ли Серебра
    if data["silver"] < price:
        return False                            # не хватает

    # Списываем Серебро
    data["silver"] -= price

    # Увеличиваем уровень
    data["upgrades"][upgrade_key] = current_level + 1

    # Сохраняем
    save_game(data)

    if DEBUG:
        print(f"Куплен апгрейд {upgrade['name']} уровня {current_level + 1}")
    return True


# ---------- ПОЛУЧИТЬ ЦЕНУ АПГРЕЙДА ----------
def get_upgrade_price(data, upgrade_key):
    """
    Возвращает цену следующего уровня апгрейда.
    Если максимум — возвращает None.
    """
    upgrade = UPGRADES[upgrade_key]             # данные апгрейда
    current_level = data["upgrades"].get(upgrade_key, 0)  # текущий уровень

    # Если достигнут максимум
    if current_level >= upgrade["max_level"]:
        return None

    # Считаем цену
    price = int(upgrade["base_price"] * (1.5 ** current_level))
    return price


# ---------- ПОЛУЧИТЬ ЭФФЕКТЫ АПГРЕЙДОВ ----------
def get_upgrade_bonuses(data):
    """
    Возвращает словарь со всеми активными бонусами от апгрейдов.
    Используется при старте забега.
    """
    bonuses = {
        "max_hp": 0,            # +HP таверны
        "extra_rune": 0,        # +рун в руке
        "damage_percent": 0,    # +% урона
        "tavern_regen": 0,      # +реген
        "rune_luck": 0,         # +% шанс высокого уровня
        "extra_walls": 0,       # +стен за волну
        "extra_towers": 0,      # +макс. башен на поле
    }

    # Проходим по всем апгрейдам
    for key, level in data["upgrades"].items():
        if level == 0:
            continue                            # не куплен — пропускаем

        upgrade = UPGRADES[key]                 # данные апгрейда
        effect = upgrade["effect"]              # тип эффекта
        amount = upgrade["amount"]              # величина за уровень

        # Добавляем бонус в общий словарь
        if effect in bonuses:
            bonuses[effect] += amount * level   # amount × уровень

    return bonuses