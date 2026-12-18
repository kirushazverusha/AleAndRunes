extends Node

const DEFAULT_MAP_PATH := "res://scenes/maps/MapDefault.tscn"

var GRID_COLS: int = 19
var GRID_ROWS: int = 13
var CELL_SIZE: int = 77
var GRID_ORIGIN := Vector2i.ZERO
var FIELD_OFFSET := Vector2(148.0, 58.0)

var SPAWN_CELL := Vector2i(2, 0)
var TAVERN_CELL := Vector2i(18, 12)
var CHECKPOINTS: Array[Vector2i] = [
	Vector2i(2, 2),
	Vector2i(2, 6),
	Vector2i(16, 6),
	Vector2i(16, 2),
	Vector2i(9, 2),
	Vector2i(9, 10),
	Vector2i(18, 12),
]

var BLOCKED_CELLS: Array[Vector2i] = []

func apply_map_template(map: MapTemplate) -> void:
	if map == null:
		return
	var rect := map.get_grid_rect()
	GRID_ORIGIN = rect.position
	GRID_COLS = rect.size.x
	GRID_ROWS = rect.size.y
	CELL_SIZE = map.get_cell_size()
	FIELD_OFFSET = map.position
	var route := map.get_route_cells()
	if route.size() >= 2:
		SPAWN_CELL = route[0]
		TAVERN_CELL = route[-1]
		CHECKPOINTS = route.slice(1)
	BLOCKED_CELLS = map.get_blocked_cells()


const MAX_WAVES: int = 40
const START_TAVERN_HP: int = 100
const MAX_TAVERN_HP_CAP: int = 999
const START_MAX_WALLS: int = 4
const START_MAX_TOWERS: int = 16
const STARTING_TOWERS_LIMIT: int = 1
const TAVERN_DAMAGE_PER_ENEMY: int = 10
const SPEED_LEVELS: Array[float] = [1.0, 2.0, 3.0, 5.0]
const TARGET_MODES: Array[String] = ["Авто", "Ближайший", "Сильнейший"]

const SILVER_PER_WAVE: int = 5
const SILVER_WIN_BONUS: int = 80
const SILVER_LOSE_BONUS: int = 0

var enemy_types: Dictionary = {}
var boss_types: Array[String] = []

const ELEMENTS := {
	"fire": {"name": "Огонь", "color": Color("#dc3c3c"), "desc": "Стихия огня"},
	"lightning": {"name": "Молния", "color": Color("#ffdc50"), "desc": "Стихия молнии"},
	"water": {"name": "Вода", "color": Color("#3c8cdc"), "desc": "Стихия воды"},
	"ice": {"name": "Лёд", "color": Color("#78c8ff"), "desc": "Стихия льда"},
	"poison": {"name": "Яд", "color": Color("#3cb450"), "desc": "Стихия яда"},
	"plasma": {"name": "Плазма", "color": Color("#ff8c3c"), "desc": "Стихия плазмы"},
	"ether": {"name": "Эфир", "color": Color("#a050c8"), "desc": "Стихия эфира"},
}

const ELEMENT_HUE_RANGES: Array[Array] = [
	[18.0, 42.0, "plasma"],
	[42.0, 75.0, "lightning"],
	[75.0, 175.0, "poison"],
	[175.0, 204.0, "ice"],
	[204.0, 250.0, "water"],
	[250.0, 340.0, "ether"],
]

func is_elemental_mode_active(diff_key: String) -> bool:
	return bool(DIFFICULTY_MODES.get(diff_key, {}).get("elemental", false))

func get_tower_color(kind: String, id_or_rune: String) -> Color:
	if kind == "recipe" or kind == "recipe_tower":
		return RECIPES.get(id_or_rune, {}).get("color", Color("#ffd700"))
	return RUNES_CONFIG.get(id_or_rune, {}).get("color", Color("#e1e6eb"))

func get_tower_element(kind: String, id_or_rune: String) -> Dictionary:
	var h: float = get_tower_color(kind, id_or_rune).h * 360.0
	var key: String = "fire"
	for rng: Array in ELEMENT_HUE_RANGES:
		if h >= float(rng[0]) and h < float(rng[1]):
			key = str(rng[2])
			break
	var info: Dictionary = ELEMENTS[key].duplicate()
	info["key"] = key
	return info

func format_tower_element_bbcode(kind: String, id_or_rune: String) -> String:
	var elem: Dictionary = get_tower_element(kind, id_or_rune)
	var col: Color = elem.get("color", Color.WHITE)
	return "[color=#%s]%s[/color]" % [col.to_html(false), str(elem.get("name", ""))]


func format_recipe_ingredients_bbcode(recipe_key: String, placed_runes: Dictionary = {}, show_on_field: bool = false) -> String:
	return str(_evaluate_recipe_items(recipe_key, placed_runes, show_on_field).get("bbcode", ""))

func get_recipe_field_progress(recipe_key: String, placed_runes: Dictionary) -> Vector2i:
	return _evaluate_recipe_items(recipe_key, placed_runes, true).get("progress", Vector2i.ZERO)

const RUNE_GRADES := ["", "I", "II", "III", "IV", "V"]

func get_recipe_hint(recipe_key: String, placed_runes: Dictionary, hand_runes: Array = [], max_towers: int = -1) -> String:
	if not RECIPES.has(recipe_key):
		return ""
	var missing := RuneManager.get_recipe_requirements(RECIPES[recipe_key])
	var spare: Array[Dictionary] = []
	var towers := 0
	for data: Dictionary in placed_runes.values():
		var token := RuneManager.cell_token(data)
		if token.is_empty():
			continue
		towers += 1
		if token in missing:
			missing.erase(token)
		elif token[0] == "rune":
			spare.append(data)
	if missing.is_empty():
		return "Готово к сборке"

	# Сначала используем точную руну в руке, если есть место для установки.
	var full := max_towers >= 0 and towers >= max_towers
	if not full:
		for req in missing:
			if req[0] == "rune" and _candidate_level(hand_runes, req, "type") == req[2]:
				return "Поставьте на стену руну %s %s" % [req[1], RUNE_GRADES[req[2]]]
	for req in missing:
		if req[0] != "rune":
			continue
		var level := _candidate_level(spare, req, "rune")
		if level > 0:
			return _lower_hint(req, level, false)

	# Остаток не содержит точных компонентов или подходящих рун для понижения.
	var counts := {}
	for data in spare:
		var level := int(data.get("level", 1))
		if level >= 5:
			continue
		var token := RuneManager.cell_token(data)
		counts[token] = int(counts.get(token, 0)) + 1
		if counts[token] < 2:
			continue
		var upgrade := ["rune", data.rune, level + 1]
		if full or upgrade in missing:
			var prefix := "Лимит башен. " if full else ""
			return prefix + "Слейте две руны %s %s в %s" % [data.rune, RUNE_GRADES[level], RUNE_GRADES[level + 1]]
	if full:
		return "Лимит башен. Освободите место, сохранив компоненты рецепта"
	for req in missing:
		if req[0] == "rune":
			var level := _candidate_level(hand_runes, req, "type")
			if level > 0:
				return _lower_hint(req, level, true)
	var first: Array = missing[0]
	if first[0] == "recipe":
		return "Сначала соберите башню «%s»" % RECIPES[first[1]].name
	return "Нужна руна %s %s" % [first[1], RUNE_GRADES[first[2]]]

func _candidate_level(runes: Array, req: Array, key: String) -> int:
	var best := 0
	for rune: Dictionary in runes:
		var level := int(rune.get("level", 1))
		if rune.get(key) == req[1] and level >= req[2] and (best == 0 or level < best):
			best = level
	return best

func _lower_hint(req: Array, level: int, from_hand: bool) -> String:
	var steps := level - int(req[2])
	var action := "Поставьте" if from_hand else "Выберите"
	var loss := "1 уровень" if steps == 1 else "%d уровня" % steps
	return "%s руну %s %s и понизьте до %s за %d шаг%s. Потеряете %s" % [
		action, req[1], RUNE_GRADES[level], RUNE_GRADES[req[2]], steps, "" if steps == 1 else "а", loss]

func _evaluate_recipe_items(recipe_key: String, placed_runes: Dictionary, check_field: bool) -> Dictionary:
	var rec: Dictionary = RECIPES.get(recipe_key, {})
	if rec.is_empty():
		return {"bbcode": "", "progress": Vector2i.ZERO}

	var items := RuneManager.get_recipe_requirements(rec)

	var parts: Array[String] = []
	var used_field := {}
	var have_count: int = 0

	for item in items:
		var is_recipe: bool = str(item[0]) == "recipe"
		var id_or_name: String = str(item[1])
		var lvl: int = 0 if is_recipe else int(item[2])
		var sig: String = id_or_name if is_recipe else "%s:%d" % [id_or_name, lvl]
		var display_name: String = str(RECIPES.get(id_or_name, {}).get("name", id_or_name)) if is_recipe else id_or_name
		var col_hex: String = get_tower_color("recipe" if is_recipe else "rune", id_or_name).to_html(false)
		var text: String = "[color=#%s]%s[/color]" % [col_hex, display_name] if is_recipe else "[color=#%s]%s[/color] %d ур" % [col_hex, display_name, lvl]

		if check_field:
			var need_idx: int = int(used_field.get(sig, 0)) + 1
			used_field[sig] = need_idx
			if _count_on_field(placed_runes, is_recipe, id_or_name, lvl) >= need_idx:
				have_count += 1
				text += " [color=#8ce696](на поле)[/color]"

		parts.append(text)

	return {"bbcode": " + ".join(parts), "progress": Vector2i(have_count, items.size())}

func _count_on_field(placed: Dictionary, is_recipe: bool, id_or_name: String, lvl: int) -> int:
	var c: int = 0
	for d in placed.values():
		if is_recipe:
			if d.get("type") == "recipe_tower" and d.get("recipe") == id_or_name:
				c += 1
		elif d.get("type") == "tower" and d.get("rune") == id_or_name and int(d.get("level", 1)) == lvl:
			c += 1
	return c

const UPGRADES := {
	"strong_tavern": {
		"name": "Крепкая таверна",
		"desc": "+20 к макс. HP таверны",
		"effect": "max_hp",
		"amount": 20,
		"base_price": 80,
		"max_level": 5,
		"icon": "🏠"
	},
	"ases_endurance": {
		"name": "Стойкость Асов",
		"desc": "+4 к здоровью таверны после каждой волны",
		"effect": "tavern_regen",
		"amount": 4,
		"base_price": 100,
		"max_level": 5,
		"icon": "🛡"
	},
	"ancestors_wrath": {
		"name": "Ярость предков",
		"desc": "+5% урона всем башням",
		"effect": "damage_percent",
		"amount": 5,
		"base_price": 140,
		"max_level": 5,
		"icon": "⚔"
	},
	"rune_wisdom": {
		"name": "Мудрость рун",
		"desc": "+10% к шансу получить руну более высокого уровня",
		"effect": "rune_luck",
		"amount": 10,
		"base_price": 180,
		"max_level": 5,
		"icon": "🔮"
	},
	"stone_masonry": {
		"name": "Каменная кладка",
		"desc": "+1 стена за волну",
		"effect": "extra_walls",
		"amount": 1,
		"base_price": 220,
		"max_level": 2,
		"icon": "🧱"
	},
	"rune_bastion": {
		"name": "Бастион рун",
		"desc": "+1 к макс. башням на поле",
		"effect": "extra_towers",
		"amount": 1,
		"base_price": 260,
		"max_level": 2,
		"icon": "🗼"
	},
	"rich_hand": {
		"name": "Богатая рука",
		"desc": "+1 руна в руке",
		"effect": "extra_rune",
		"amount": 1,
		"base_price": 300,
		"max_level": 3,
		"icon": "✋"
	}
}

const DIFFICULTY_MODES := {
	"normal": {
		"name": "Обычный",
		"desc": "Стандартные правила обороны",
		"enemy_speed_mult": 1.0,
		"slow_resist": 0.0,
		"silver_mult": 1.0,
		"endless": false
	},
	"harsh_winter": {
		"name": "Суровая зима",
		"desc": "Враги на 15% быстрее. Замедление слабее на 75%. Награда за забег выше на 30%.",
		"enemy_speed_mult": 1.15,
		"slow_resist": 0.75,
		"silver_mult": 1.3,
		"endless": false
	},
	"endless_ragnarok": {
		"name": "Бесконечный Рагнарёк",
		"desc": "Волны не кончаются — держись как можно дольше!",
		"enemy_speed_mult": 1.0,
		"slow_resist": 0.0,
		"silver_mult": 1.0,
		"endless": true
	},
	"elemental": {
		"name": "Стихийный режим",
		"desc": "Каждая башня обретает силу стихии в зависимости от своего цвета (Огонь, Молния, Вода, Лёд, Яд, Плазма, Эфир).",
		"enemy_speed_mult": 1.0,
		"slow_resist": 0.0,
		"silver_mult": 1.2,
		"endless": false,
		"elemental": true,
		"unlock_waves": 10
	}
}


const GOD_CARDS := [
	{"id": "damage_boost", "name": "Ярость Уруза", "desc": "+5% урона всем башням", "rare": false, "atlas_idx": 0},
	{"id": "range_boost", "name": "Взор Хеймдалля", "desc": "+0.25 к радиусу башен", "rare": false, "atlas_idx": 1},
	{"id": "speed_boost", "name": "Скорость Совело", "desc": "+6% к скорости атаки", "rare": false, "atlas_idx": 2},
	{"id": "tavern_heal", "name": "Милость Фрейи", "desc": "+25 HP таверны", "rare": false, "atlas_idx": 3},
	{"id": "tavern_regen", "name": "Стойкость Асов", "desc": "+3 HP регена после волны", "rare": false, "atlas_idx": 4},
	{"id": "max_hp", "name": "Щит Валгаллы", "desc": "+15 к макс. HP таверны", "rare": false, "atlas_idx": 5},
	{"id": "brokkr_forge", "name": "Кузница Брока", "desc": "Уровень до 3 случайных рун на поле +1", "rare": true, "atlas_idx": 6},
	{"id": "odin_eye", "name": "Око Одина", "desc": "+25% урона по боссам и врагам с >70% HP", "rare": true, "atlas_idx": 7},
	{"id": "mimir_wisdom", "name": "Мудрость Мимира", "desc": "+30% к шансу рун выше уровнем", "rare": true, "atlas_idx": 8},
	{"id": "thor_wrath", "name": "Гнев Тора", "desc": "+25% урона всем рецептным башням", "rare": true, "atlas_idx": 9},
	{"id": "niflheim_breath", "name": "Дыхание Нифльхейма", "desc": "Замедления сильнее на 15%", "rare": true, "atlas_idx": 10},
	{"id": "jormungandr_venom", "name": "Яд Мирового Змея", "desc": "+50% к урону и длительности яда", "rare": true, "atlas_idx": 11},
	{"id": "loki_curse", "name": "Проклятие Локи", "desc": "Враги выходят с Меткой (+20% урона)", "rare": true, "atlas_idx": 12},
	{"id": "valhalla_echo", "name": "Эхо Вальгаллы", "desc": "Ауры Альгиз сильнее в 2 раза", "rare": true, "atlas_idx": 13},
	{"id": "berserker_rune", "name": "Руна Берсерка", "desc": "До +40% урона при потере HP таверны", "rare": true, "atlas_idx": 14},
	{"id": "thunder_hammer", "name": "Молот Громовержца", "desc": "+0.5 рад. сплэша и +0.5с стана", "rare": true, "atlas_idx": 15},
]

const PATRON_GODS := {
	"none": {
		"name": "Без покровителя",
		"bonus_text": "Стандартные характеристики",
		"malus_text": "Без штрафов",
		"color": Color("#bec3cd")
	},
	"odin": {
		"name": "Один",
		"bonus_text": "+15% к радиусу всех башен",
		"malus_text": "-10% к скорости атаки башен",
		"color": Color("#82c3ff"),
		"range_mult": 1.15,
		"attack_speed_mult": 0.9
	},
	"thor": {
		"name": "Тор",
		"bonus_text": "+25% к урону всех башен",
		"malus_text": "-40% к силе всех замедлений",
		"color": Color("#ffd75a"),
		"damage_mult": 1.25,
		"slow_effectiveness": 0.6
	},
	"freya": {
		"name": "Фрейя",
		"bonus_text": "+5 к лечению таверны и +15% к шансу редкого дара",
		"malus_text": "-20% к макс. HP таверны",
		"color": Color("#f591d2"),
		"regen_bonus": 5,
		"rare_card_bonus": 0.15,
		"max_hp_mult": 0.8
	},
	"loki": {
		"name": "Локи",
		"bonus_text": "+15% к шансу крита всех башен",
		"malus_text": "+10% к скорости всех врагов",
		"color": Color("#7de691"),
		"global_crit_bonus": 0.15,
		"enemy_speed_mult": 1.1
	}
}

const WEATHER_CHANCE: float = 0.10
const WEATHER_EVENTS := {
	"berserker_raid": {
		"name": "Набег берсерков",
		"desc": "50% врагов выходят с 40% HP и Яростью (у берсерков ярость сразу); награда +1 стена",
		"color": Color("#ff7e47"),
		"berserk_chance": 0.5,
		"berserk_hp_ratio": 0.4,
		"bonus_walls_after": 1
	},
	"storm": {
		"name": "Грозовой фронт",
		"desc": "Каждые 3.5с молния бьёт врага (10% макс. HP) или отключает башню на 2с",
		"color": Color("#ffe16e"),
		"lightning_interval": 3.5,
		"lightning_hp_pct": 0.10,
		"tower_disable_sec": 2.0
	},
	"blood_moon": {
		"name": "Кровавая луна",
		"desc": "+20% шанс крита, но враги +15% ск. и +15% HP, нет регена после волны",
		"color": Color("#f55f5f"),
		"global_crit_bonus": 0.2,
		"enemy_speed_mult": 1.15,
		"enemy_hp_mult": 1.15,
		"disable_regen": true
	},
	"dense_fog": {
		"name": "Туман Хельхейма",
		"desc": "+40% урона от аур и яда, но радиус башен -20%",
		"color": Color("#96d2af"),
		"dot_aura_mult": 1.4,
		"tower_range_mult": 0.8
	},
	"svartalf_gift": {
		"name": "Дар кузнецов Свартальфахейма",
		"desc": "Враги получают +25% к сопротивлению урону",
		"color": Color("#d4a259"),
		"enemy_resist_bonus": 0.25
	},
	"shadow_split": {
		"name": "Теневой раскол",
		"desc": "Враги имеют 50% макс. HP, но после смерти распадаются на 3 копии (входящий урон по копиям 75%)",
		"color": Color("#b478ff"),
		"split_hp_mult": 0.5,
		"split_copies": 3,
		"split_incoming_mult": 0.75
	}
}


const UNLOCKABLE_MONSTERS := {
	"valkyrie": {"price": 200, "hint": "Небесная воительница (Полёт + Сопр. магии 25%)"},
	"fenrir_spawn": {"price": 250, "hint": "Свирепый волк-вожак (Ярость + Сопр. физ. урону 25%)"},
}

const UNLOCKABLE_RUNES := {"Турисаз": "damage_100k"}
const UNLOCKABLE_RECIPES := {"skadi_bow": "reach_wave_6"}

const ACHIEVEMENTS := {
	"first_blood": {"name": "Первая кровь", "desc": "Пройдите 5-ю волну в любом забеге", "target": 5, "stat_key": "max_wave_reached", "reward_text": "Почёт защитника таверны"},
	"reach_wave_6": {"name": "Ледяной след", "desc": "Дойдите до 6-й волны", "target": 6, "stat_key": "max_wave_reached", "reward_text": "Открывает рецепт: Лук Скади"},
	"reach_wave_15": {"name": "Ледяной бастион", "desc": "Дойдите до 15-й волны", "target": 15, "stat_key": "max_wave_reached", "reward_text": "Знак защитника бастиона"},
	"reach_wave_30": {"name": "Стена щитов Асгарда", "desc": "Дойдите до 30-й волны", "target": 30, "stat_key": "max_wave_reached", "reward_text": "Знак ветерана Мидгарда"},
	"first_victory": {"name": "Спаситель таверны", "desc": "Одержите первую полную победу (40 волн)", "target": 1, "stat_key": "total_wins", "reward_text": "Слава зала пиров"},
	"damage_100k": {"name": "Молот Сварога", "desc": "Нанесите 100 000 суммарного урона за все игры", "target": 100000, "stat_key": "total_damage", "reward_text": "Открывает руну: Турисаз"},
	"damage_1m": {"name": "Гнев Рагнарёка", "desc": "Нанесите 1 000 000 суммарного урона за все игры", "target": 1000000, "stat_key": "total_damage", "reward_text": "Титул Разрушителя орд"},
	"endless_20": {"name": "Бесконечная доблесть", "desc": "Дойдите до 20-й волны в «Бесконечном Рагнарёке»", "target": 20, "stat_key": "best_endless_wave", "reward_text": "Закалка вечной зимы"},
	"waves_100": {"name": "Страж перекрёстка", "desc": "Пройдите суммарно 100 волн за все забеги", "target": 100, "stat_key": "total_waves_passed", "reward_text": "Опыт старого воеводы"},
	"silver_hoarder": {"name": "Сокровищница гномов", "desc": "Накопите 500 серебра в казне одновременно", "target": 500, "stat_key": "silver", "reward_text": "Благословение Брока"},
	"master_builder": {"name": "Зодчий рун", "desc": "Купите суммарно 10 улучшений в Лавке", "target": 10, "stat_key": "upgrades_count", "reward_text": "Мастерство кузницы"},
}

const RUNES_CONFIG := {
	"Уруз": {
		"color": Color("#dc3c3c"),
		"sprite": "uruz.png",
		"kind": "uruz",
		"attack_mode": "projectile",
		"damage_school": "physical",
		"effect_desc": "Физический урон. Шанс двойного урона — 10%.",
		"levels": {
			1: {
				"damage": 10,
				"range": 1.5,
				"attack_speed": 1.0,
				"effect": "crit",
				"crit_chance": 0.1,
				"crit_mult": 2.0
			},
			2: {
				"damage": 16,
				"range": 1.8,
				"attack_speed": 1.1,
				"effect": "crit",
				"crit_chance": 0.1,
				"crit_mult": 2.0
			},
			3: {
				"damage": 32,
				"range": 2.1,
				"attack_speed": 1.2,
				"effect": "crit",
				"crit_chance": 0.1,
				"crit_mult": 2.0
			},
			4: {
				"damage": 58,
				"range": 2.4,
				"attack_speed": 1.3,
				"effect": "crit",
				"crit_chance": 0.1,
				"crit_mult": 2.0
			},
			5: {
				"damage": 95,
				"range": 2.7,
				"attack_speed": 1.4,
				"effect": "crit",
				"crit_chance": 0.1,
				"crit_mult": 2.0
			}
		}
	},
	"Иса": {
		"color": Color("#3c8cdc"),
		"sprite": "isa.png",
		"kind": "isa",
		"attack_mode": "aura",
		"damage_school": "magic",
		"effect_desc": "Аура холода наносит магический урон и замедляет врагов.",
		"levels": {
			1: {
				"damage": 2,
				"range": 1.5,
				"attack_speed": 0,
				"effect": "aura_slow",
				"slow_factor": 0.8,
				"aura_slow_factor": 0.8
			},
			2: {
				"damage": 4,
				"range": 1.8,
				"attack_speed": 0,
				"effect": "aura_slow",
				"slow_factor": 0.7,
				"aura_slow_factor": 0.7
			},
			3: {
				"damage": 8,
				"range": 2.1,
				"attack_speed": 0,
				"effect": "aura_slow",
				"slow_factor": 0.6,
				"aura_slow_factor": 0.6
			},
			4: {
				"damage": 16,
				"range": 2.4,
				"attack_speed": 0,
				"effect": "aura_slow",
				"slow_factor": 0.5,
				"aura_slow_factor": 0.5
			},
			5: {
				"damage": 32,
				"range": 2.7,
				"attack_speed": 0,
				"effect": "aura_slow",
				"slow_factor": 0.4,
				"aura_slow_factor": 0.4
			}
		}
	},
	"Эйваз": {
		"color": Color("#3cb450"),
		"sprite": "eihwaz.png",
		"kind": "eihwaz",
		"attack_mode": "projectile",
		"damage_school": "hybrid",
		"effect_desc": "Ядовитый снаряд. Половина урона физическая, половина — магическая.",
		"levels": {
			1: {
				"damage": 3,
				"range": 1.5,
				"attack_speed": 1.2,
				"effect": "poison",
				"poison_dps": 3,
				"poison_duration": 600
			},
			2: {
				"damage": 6,
				"range": 1.8,
				"attack_speed": 1.3,
				"effect": "poison",
				"poison_dps": 6,
				"poison_duration": 600
			},
			3: {
				"damage": 12,
				"range": 2.1,
				"attack_speed": 1.4,
				"effect": "poison",
				"poison_dps": 12,
				"poison_duration": 900
			},
			4: {
				"damage": 20,
				"range": 2.4,
				"attack_speed": 1.5,
				"effect": "poison",
				"poison_dps": 20,
				"poison_duration": 1200
			},
			5: {
				"damage": 32,
				"range": 2.7,
				"attack_speed": 1.6,
				"effect": "poison",
				"poison_dps": 32,
				"poison_duration": 1200
			}
		}
	},
	"Совело": {
		"kind": "sowilo",
		"sprite": "rune-sowilo.png",
		"color": Color("#ffbe46"),
		"attack_mode": "projectile",
		"damage_school": "magic",
		"effect": "multishot",
		"effect_desc": "Выпускает 2 снаряда (3 снаряда на 4–5 ур.) по разным целям",
		"levels": {
			1: {"damage": 7, "range": 1.6, "attack_speed": 1.0, "projectile_count": 2},
			2: {"damage": 13, "range": 1.7, "attack_speed": 1.05, "projectile_count": 2},
			3: {"damage": 22, "range": 1.8, "attack_speed": 1.1, "projectile_count": 2},
			4: {"damage": 30, "range": 2.0, "attack_speed": 1.15, "projectile_count": 3},
			5: {"damage": 46, "range": 2.2, "attack_speed": 1.25, "projectile_count": 3},
		}
	},
	"Альгиз": {
		"color": Color("#a050c8"),
		"sprite": "algiz.png",
		"kind": "algiz",
		"attack_mode": "aura",
		"damage_school": "magic",
		"effect_desc": "Аура ускорения союзных башен",
		"levels": {
			1: {
				"range": 1.5,
				"effect": "aura_speed",
				"aura_attack_speed": 0.1
			},
			2: {
				"range": 1.8,
				"effect": "aura_speed",
				"aura_attack_speed": 0.15
			},
			3: {
				"range": 2.1,
				"effect": "aura_speed",
				"aura_attack_speed": 0.2
			},
			4: {
				"range": 2.4,
				"effect": "aura_speed",
				"aura_attack_speed": 0.25
			},
			5: {
				"range": 2.7,
				"effect": "aura_speed",
				"aura_attack_speed": 0.3
			}
		}
	},
	"Турисаз": {
		"kind": "thurisaz",
		"sprite": "rune-thurisaz.png",
		"color": Color("#e65a5a"),
		"attack_mode": "projectile",
		"damage_school": "physical",
		"effect": "execute",
		"effect_desc": "Добивание врагов <35% HP (x2.0 урона)",
		"levels": {
			1: {"damage": 16, "range": 1.4, "attack_speed": 0.7, "execute_threshold": 0.35, "execute_multiplier": 2.0},
			2: {"damage": 29, "range": 1.5, "attack_speed": 0.75, "execute_threshold": 0.35, "execute_multiplier": 2.0},
			3: {"damage": 49, "range": 1.6, "attack_speed": 0.8, "execute_threshold": 0.35, "execute_multiplier": 2.0},
			4: {"damage": 80, "range": 1.7, "attack_speed": 0.85, "execute_threshold": 0.35, "execute_multiplier": 2.0},
			5: {"damage": 125, "range": 1.9, "attack_speed": 0.9, "execute_threshold": 0.35, "execute_multiplier": 2.0},
		}
	},
}

const WAVE_LEVEL_CHANCES := [
	{"min": 1, "max": 3, "chances": [[1, 100]]},
	{"min": 4, "max": 7, "chances": [[1, 88], [2, 12]]},
	{"min": 8, "max": 12, "chances": [[1, 70], [2, 26], [3, 4]]},
	{"min": 13, "max": 18, "chances": [[1, 48], [2, 38], [3, 12], [4, 2]]},
	{"min": 19, "max": 24, "chances": [[1, 28], [2, 42], [3, 22], [4, 7], [5, 1]]},
	{"min": 25, "max": 30, "chances": [[1, 14], [2, 34], [3, 34], [4, 14], [5, 4]]},
	{"min": 31, "max": 35, "chances": [[1, 5], [2, 22], [3, 40], [4, 24], [5, 9]]},
	{"min": 36, "max": 999, "chances": [[2, 12], [3, 35], [4, 35], [5, 18]]},
]

const RECIPES := {
	"mjoelnir": {
		"name": "Мьёльнир",
		"rune_types": ["Совело", "Совело", "Совело"],
		"rune_level": 1,
		"damage": 24,
		"range": 2.1,
		"attack_speed": 1.35,
		"color": Color("#ffdc50"),
		"attack_mode": "projectile",
		"damage_school": "magic",
		"effect": "chain_lightning",
		"chain_count": 2,
		"chain_range": 1.5,
		"chain_decay": 0.65
	},
	"fimbulwinter": {
		"name": "Фимбулвинтер",
		"rune_types": ["Иса", "Иса", "Иса"],
		"rune_level": 1,
		"damage": 26.0,
		"range": 2.3,
		"attack_speed": 0,
		"color": Color("#78c8ff"),
		"attack_mode": "aura",
		"damage_school": "magic",
		"effect": "aura_slow",
		"aura_slow_factor": 0.5
	},
	"jormungandr": {
		"name": "Яд Ёрмунганда",
		"rune_types": ["Эйваз", "Эйваз", "Эйваз"],
		"rune_level": 1,
		"damage": 16,
		"range": 2.1,
		"attack_speed": 1.25,
		"color": Color("#78dc78"),
		"attack_mode": "projectile",
		"damage_school": "hybrid",
		"effect": "poison",
		"poison_dps": 12,
		"poison_duration": 600
	},
	"gridrvel": {
		"name": "Гридрвель",
		"rune_types": ["Уруз", "Альгиз", "Альгиз"],
		"rune_level": 1,
		"damage": 38,
		"range": 2.8,
		"attack_speed": 1.38,
		"color": Color("#c878f0"),
		"attack_mode": "projectile",
		"damage_school": "physical",
		"effect": "stun",
		"stun_chance": 0.35,
		"stun_duration": 45
	},
	"plasma": {
		"name": "Плазма",
		"rune_types": ["Уруз", "Иса", "Совело"],
		"rune_level": 1,
		"damage": 48,
		"range": 2.8,
		"attack_speed": 1.5,
		"color": Color("#ff78dc"),
		"attack_mode": "projectile",
		"damage_school": "magic",
		"effect": "slow",
		"slow_factor": 0.75,
		"slow_duration": 90
	},
	"ice_hammer": {
		"name": "Ледяной молот",
		"rune_types": ["Уруз", "Уруз", "Иса"],
		"rune_level": 1,
		"damage": 100,
		"range": 2.8,
		"attack_speed": 0.55,
		"color": Color("#96c8ff"),
		"attack_mode": "projectile",
		"damage_school": "magic",
		"effect": ["slow", "splash"],
		"slow_factor": 0.5,
		"slow_duration": 120,
		"splash_radius": 1.4
	},
	"squall": {
		"name": "Шквал",
		"rune_types": ["Совело", "Совело", "Альгиз"],
		"rune_level": 1,
		"damage": 20,
		"range": 2.8,
		"attack_speed": 2.2,
		"color": Color("#f0f08c"),
		"attack_mode": "projectile",
		"damage_school": "magic",
		"effect": "stun",
		"stun_chance": 0.2,
		"stun_duration": 24
	},
	"stonebreaker": {
		"name": "Камнелом",
		"rune_types": ["Уруз", "Уруз", "Уруз"],
		"rune_level": 1,
		"damage": 44,
		"range": 2.5,
		"attack_speed": 0.95,
		"color": Color("#dc965a"),
		"attack_mode": "projectile",
		"damage_school": "physical",
		"effect": ["splash", "armor_pierce", "fracture"],
		"splash_radius": 1.6,
		"splash_factor": 0.75,
		"armor_pierce": 0.5,
		"fracture_bonus": 0.08,
		"fracture_limit": 3,
		"fracture_duration": 240
	},
	"fenrir_hunt": {
		"name": "Охота Фенрира",
		"rune_types": ["Уруз", "Уруз", "Эйваз"],
		"rune_level": 1,
		"damage": 42,
		"range": 2.2,
		"attack_speed": 1.0,
		"color": Color("#dc7878"),
		"attack_mode": "projectile",
		"damage_school": "physical",
		"effect": "execute",
		"execute_threshold": 0.35,
		"execute_multiplier": 2.0
	},
	"rune_mark": {
		"name": "Метка Норн",
		"rune_types": ["Иса", "Эйваз", "Альгиз"],
		"rune_level": 1,
		"damage": 6,
		"range": 2.3,
		"attack_speed": 0,
		"color": Color("#be6ee6"),
		"attack_mode": "aura",
		"damage_school": "magic",
		"effect": "mark",
		"mark_duration": 180,
		"mark_damage_factor": 1.2
	},
	"fire_shield": {
		"name": "Огненный щит",
		"rune_types": ["Уруз", "Эйваз", "Альгиз"],
		"rune_level": 2,
		"damage": 35,
		"range": 2.3,
		"attack_speed": 0,
		"color": Color("#ff8c3c"),
		"attack_mode": "aura",
		"damage_school": "magic",
		"effect": "aura_damage"
	},
	"gungnir": {
		"name": "Гунгнир",
		"rune_types": ["Уруз", "Совело", "Альгиз"],
		"rune_level": 2,
		"damage": 85,
		"range": 3.0,
		"attack_speed": 1.05,
		"color": Color("#ffd26e"),
		"attack_mode": "projectile",
		"damage_school": "physical",
		"effect": ["crit", "armor_pierce"],
		"crit_chance": 0.2,
		"crit_mult": 2.0,
		"armor_pierce": 0.6
	},
	"svartalf_twilight": {
		"name": "Сумерки Свартальфа",
		"rune_types": ["Уруз", "Эйваз", "Эйваз"],
		"rune_level": 2,
		"damage": 45,
		"range": 2.4,
		"attack_speed": 1.3,
		"color": Color("#a573d2"),
		"attack_mode": "projectile",
		"damage_school": "hybrid",
		"effect": ["poison", "mark"],
		"poison_dps": 24,
		"poison_duration": 720,
		"mark_duration": 240,
		"mark_damage_factor": 1.25
	},
	"nidhogg_eye": {
		"name": "Око Нидхёгга",
		"rune_types": ["Иса", "Иса", "Эйваз"],
		"rune_level": 2,
		"damage": 28,
		"range": 2.5,
		"attack_speed": 0,
		"color": Color("#5fe1b9"),
		"attack_mode": "aura",
		"damage_school": "magic",
		"effect": ["aura_slow", "poison"],
		"aura_slow_factor": 0.45,
		"poison_dps": 16,
		"poison_duration": 180
	},
	"skadi_bow": {
		"name": "Лук Скади",
		"rune_types": ["Иса", "Иса", "Альгиз"],
		"rune_level": 1,
		"damage": 57.2,
		"range": 3.5,
		"attack_speed": 1.15,
		"color": Color("#8ce1ff"),
		"attack_mode": "projectile",
		"damage_school": "physical",
		"effect": ["slow", "armor_pierce"],
		"slow_factor": 0.65,
		"slow_duration": 120,
		"armor_pierce": 0.4
	},
	"ragnarok": {
		"name": "Рагнарёк",
		"rune_types": ["Мьёльнир", "Камнелом", "Уруз", "Совело"],
		"rune_level": 5,
		"ingredients": [["recipe", "mjoelnir"], ["recipe", "stonebreaker"], ["rune", "Уруз", 5], ["rune", "Совело", 5]],
		"damage": 420,
		"range": 3.6,
		"attack_speed": 1.4,
		"color": Color("#ff5f78"),
		"attack_mode": "projectile",
		"damage_school": "magic",
		"effect": ["chain_lightning", "splash", "stun"],
		"chain_count": 5,
		"chain_range": 2.4,
		"chain_decay": 0.85,
		"splash_radius": 1.6,
		"stun_chance": 0.3,
		"stun_duration": 45
	}
}

const WAVE_CONFIG := {
	10: {
		"draugr": 5,
		"aptergang": 3,
		"skeleton": 2,
		"haugbui": 1,
		"hel": 1
	},
	20: {
		"warg": 6,
		"berserker": 5,
		"troll": 3,
		"jotun": 2,
		"dragon": 1
	},
	30: {
		"nix": 3,
		"fossegrim": 6,
		"einherjar": 5,
		"lindworm": 3,
		"hel": 1,
		"dragon": 1,
		"aegir": 1
	},
	40: {
		"jotun": 4,
		"lindworm": 4,
		"seer": 3,
		"berserker": 6,
		"dragon": 2,
		"hel": 2,
		"aegir": 1
	}
}


# Вес каждого противника берётся напрямую из VERSUS_MONSTER_COSTS (small_rat = 8 ... troll = 45, nix = 50).
# Утверждённый budget10, включая спутников. Повторно умножать не нужно.
const EARLY_WAVE_WEIGHT_BUDGETS := {
	1: 44,
	2: 61,
	3: 96,
	4: 123,
	5: 158,
	6: 189,
	7: 224,
	8: 264,
	9: 308,
}

# Старые цены обычной очереди для сетевой игры, бесконечного режима
# и архивных экспериментов. Одиночная кампания использует POWER_7S.
const CAMPAIGN_WAVE_BUDGETS := {
	1: 116, 2: 163, 3: 257, 4: 378, 5: 494, 6: 578, 7: 683, 8: 819, 9: 945,
	10: 630, 11: 1313, 12: 1470, 13: 1733, 14: 2048, 15: 1470, 16: 1470,
	17: 1418, 18: 1050, 19: 945, 20: 683, 21: 351, 22: 341, 23: 252,
	24: 375, 25: 346, 26: 320, 27: 330, 28: 360, 29: 400, 30: 645,
}

# Дополнительное ускорение всех врагов начиная с 7-й волны.
const POST_WAVE_6_ENEMY_SPEED_MULT := 1.10

# Одиночная кампания. Индекс 0 не используется. Эталон не зависит от игрока.
const POWER_7S := [
	0, 77, 154, 874, 951, 1028, 1335, 1422, 1535, 1733, 1896,
	2040, 2669, 2944, 3283, 3512, 3713, 3882, 4227, 4546, 4806,
	5596, 5966, 6266, 6574, 6814, 7421, 8198, 8804, 9831, 9975,
	10565, 10900, 11200, 11500, 11800, 12100, 12400, 12700, 13000, 13300,
]
const WAVE_LOAD := [
	0.0, 2.4, 1.8, 0.8, 1.5, 2.0, 2.1, 2.4, 2.6, 2.8, 2.6,
	3.0, 2.8, 3.0, 3.1, 3.3, 3.5, 3.8, 4.0, 4.2, 5.8,
	3.5, 3.8, 4.0, 4.2, 4.4, 3.7, 4.0, 4.2, 4.4, 12.0,
	3.5, 3.9, 4.1, 4.3, 4.5, 3.8, 4.2, 4.4, 4.6, 10.5,
]
const HP_REFERENCE_WAVE := 17
const POWER_HP_EXPONENT := 0.85
const HP_GROWTH_AFTER_PROFILE := 1.05
const ADAPTATION_EXPONENT := 0.25
const CAMPAIGN_BUDGET_MULT := 1.10
const WAVE_FEEDBACK := {
	"minimum": 0.75, "maximum": 1.30, "max_step": 0.08,
	"target": 0.30, "alpha": 0.35, "gain": 0.12,
	"damage_weight": 2.5, "leak_weight": 1.5,
	"critical_hp": 0.25, "clear_seconds": 40.0,
	"boost_from_wave": 6, "boost_cap": 0.12, "streak_length": 5,
	"streak_maximum": 1.80, "dominance_window": 5,
	"dominance_tiers": [[10, 0.25, 2.20], [15, 0.20, 2.60]],
	"depth_steps": [0.12, 0.09, 0.06, 0.04, 0.02, 0.01, 0.0, -0.02],
	"near_leak": 0.85, "near_leak_factor": 0.5,
	"hp_bonus": 0.25, "speed_bonus": 0.10, "elite_share": 0.15,
	"elite_slow_resistance": 0.25,
	"relief_bands": [[0.20, 1.0], [0.35, 0.97], [0.50, 0.93], [1.01, 0.90]],
	"leak_relief": 0.85,
	"boss_rhythm": {30: 0.82, 40: 0.82},
	"density_from_wave": 11,
	"density_bands": [[0.15, 0.70], [0.25, 0.80], [0.35, 0.90]],
	"rhythm": [1.0, 0.92, 1.0, 1.10, 1.0, 1.16, 0.90, 1.03, 1.14, 0.95],
}
const THREAT_MODIFIERS := {
	"regen": 1.10, "slow_immune": 1.10, "stun_immune": 1.05, "enrage": 1.15,
	"hex": 1.12, "periodic_shield": 1.20, "nix_bond": 1.20, "aegir_tide": 1.25,
	"lindworm_scales": 1.22, "poison_resist": 1.05,
}

# Ключ-враг не выйдет на поле без наличия в очереди хотя бы по 1 врагу из списка.
const ENEMY_COMPANION_RULES := {
	"nix": ["fossegrim"],
	"aegir": ["nix", "fossegrim"],
}

const VERSUS_MONSTER_COSTS := {
	"small_rat": 8,
	"draugr": 12,
	"wolf": 14,
	"aptergang": 18,
	"fossegrim": 20,
	"skeleton": 22,
	"warg": 24,
	"berserker": 28,
	"einherjar": 30,
	"seer": 32,
	"big_rat": 35,
	"haugbui": 38,
	"valkyrie": 40,
	"fenrir_spawn": 42,
	"troll": 45,
	"nix": 50,
	"lindworm": 75,
	"jotun": 90
}

static func get_versus_wave_income(wave_num: int) -> int:
	return 60 + maxi(1, wave_num) * 25


const WAVE_STAGE_TEMPLATES := [{
	"min": 11,
	"max": 19,
	"base_count": 14,
	"count_per_wave": 2
}, {
	"min": 21,
	"max": 29,
	"base_count": 26,
	"count_per_wave": 2
}, {
	"min": 31,
	"max": 39,
	"base_count": 38,
	"count_per_wave": 2
}]

static func fracture_description(stats: Dictionary) -> String:
	return "Раскол: +%d%% к входящему физ. урону за заряд (до %d, %s с)" % [
		roundi(stats.fracture_bonus * 100), stats.fracture_limit, String.num(stats.fracture_duration / 60.0, 1)]

static func get_effects(stats: Dictionary) -> Array:
	# Both historical field names are supported; plural takes precedence.
	var value: Variant = stats.get("effects", stats.get("effect", []))
	if value is Array:
		return value
	if value is String and not value.is_empty():
		return [value]
	return []

func _ready() -> void:
	_load_enemies()

func _load_enemies() -> void:
	var path := "res://data/enemies.json"
	if not FileAccess.file_exists(path):
		push_error("Не найден файл: " + path)
		return
	var file := FileAccess.open(path, FileAccess.READ)
	var parsed = JSON.parse_string(file.get_as_text())
	if typeof(parsed) == TYPE_DICTIONARY:
		enemy_types = parsed
		boss_types.clear()
		for key in enemy_types.keys():
			if enemy_types[key].get("is_boss", false):
				boss_types.append(key)

const RESOLUTIONS := [["3440x1440", 3440, 1440], ["2560x1440", 2560, 1440], ["1920x1440", 1920, 1440], ["1920x1200", 1920, 1200], ["1920x1080", 1920, 1080], ["1680x1050", 1680, 1050], ["1600x1200", 1600, 1200], ["1600x1024", 1600, 1024], ["1600x900", 1600, 900], ["1440x1080", 1440, 1080], ["1440x900", 1440, 900], ["1366x768", 1366, 768], ["1360x768", 1360, 768]]

const WAVE_SPAWN_INTERVALS := {
	2: 36,
	4: 48,
	6: 42,
	10: 48
}

const ENDLESS_WAVE_SETTINGS := {
	"base_count": 14,
	"default_weight": 10,
	"weights": {
		"draugr": 8,
		"skeleton": 10,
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
		"fenrir_spawn": 9
	}
}

const ABILITY_SETTINGS := {
	"wooden_shield": {
		"damage_multiplier": 0.6
	},
	"enrage": {
		"hp_threshold": 0.3,
		"speed_multiplier": 1.75,
		"slow_immune": false
	},
	"hex": {
		"range_cells": 2.0,
		"default_attack_factor": 0.7
	},
	"regen": {
		"hp_percent_per_sec": 0.01
	},
	"split_rats": {
		"spawn_type": "small_rat",
		"count": 3
	},
	"armor": {
		"damage_multiplier": 0.7
	},
	"evasive": {
		"dodge_chance": 0.2,
		"min_wave": 4
	},
	"poison_resist": {
		"damage_multiplier": 0.5
	},
	"periodic_shield": {
		"cooldown_frames": 360.0,
		"duration_frames": 60.0
	},
	"projectile_dodge_25": {
		"dodge_chance": 0.25
	},
	"phys_resist_25": {
		"damage_multiplier": 0.75
	},
	"magic_resist_25": {
		"damage_multiplier": 0.75
	},
	"flying": {
		"aura_damage_multiplier": 0.5
	},
	"nix_bond": {
		"heal_per_sec": 1.0
	},
	"aegir_tide": {
		"ward_types": ["nix", "fossegrim"]
	},
	"lindworm_scales": {
		"base_magic_mult": 0.75,
		"low_hp_threshold": 0.5,
		"low_hp_magic_mult": 0.5,
		"low_hp_splash_dodge": 0.25
	}
}
