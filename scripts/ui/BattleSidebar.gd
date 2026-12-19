extends Panel

const Type := preload("res://scripts/ui/BattleType.gd")
const GLYPHS := preload("res://assets/images/hud-glyphs.svg")
# Square cells, left to right in hud-glyphs.svg.
enum Glyph { BOOK, BANNER, HORN, SPEED, HAMMER, EYE, AXE, BOLT, CASK, FLASK }
const STEEL := preload("res://assets/images/hud-steel.svg")
const HALL := preload("res://assets/images/menu-hall.png")
const FROST := Color("#9ee8e6")
const INK := Color("#0c131a")

var _tabs: Array[Button] = []
var _damage: Node2D
var _tracker: Button
var _health: Label
var _ratio := 1.0
var _title := Label.new()

@onready var _info: ScrollContainer = $InfoPanel

static func frame() -> StyleBoxTexture:
	var box := UiTheme.carved_box()
	box.modulate_color = Color(0.53, 0.96, 1.36)
	return box

static func _steel(tint: Color, pressed := false, padding := 4) -> StyleBoxTexture:
	var box := StyleBoxTexture.new()
	box.texture = STEEL
	box.set_texture_margin_all(12)
	box.modulate_color = tint
	box.set_content_margin_all(7)
	box.content_margin_top = padding + int(pressed)
	box.content_margin_bottom = padding - int(pressed)
	return box

static func style_action(button: Button, accent := false, glyph := -1) -> void:
	if glyph >= 0:
		var icon := AtlasTexture.new()
		var side := GLYPHS.get_height()
		icon.atlas = GLYPHS
		icon.region = Rect2(glyph * side, 0, side, side)
		icon.filter_clip = true
		button.icon = icon
		button.add_theme_constant_override("h_separation", 6)
		button.add_theme_color_override("icon_normal_color", Color("#eeffff") if accent else Color("#b6f3ff"))
		button.add_theme_color_override("icon_hover_color", Color("#d3fffb"))
		button.add_theme_color_override("icon_pressed_color", Color("#baf3ed"))
		button.add_theme_color_override("icon_disabled_color", Color("#8b9fad"))
	button.focus_mode = Control.FOCUS_NONE
	button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	button.add_theme_font_override("font", Type.serif())
	button.add_theme_font_size_override("font_size", 17)
	button.add_theme_constant_override("outline_size", 3)
	button.add_theme_color_override("font_shadow_color", Color("#030a12"))
	button.add_theme_constant_override("shadow_offset_x", 0)
	button.add_theme_constant_override("shadow_offset_y", 2)
	button.add_theme_color_override("font_outline_color", Color("#040b13f0"))
	var padding := 9 if button.vertical_icon_alignment == VERTICAL_ALIGNMENT_TOP else 4
	var base := Color(0.46, 1.54, 1.31) if accent else Color(0.94, 1.0, 1.04)
	button.add_theme_stylebox_override("normal", _steel(base, false, padding))
	button.add_theme_stylebox_override("hover", _steel(Color(0.94, 1.73, 1.62), false, padding))
	button.add_theme_stylebox_override("pressed", _steel(Color(0.48, 1.05, 1.04), true, padding))
	button.add_theme_stylebox_override("disabled", _steel(Color(0.49, 0.54, 0.59), false, padding))
	button.add_theme_color_override("font_color", Color("#cbfcf4") if accent else Color("#f4faff"))
	button.add_theme_color_override("font_hover_color", Color("#eeffff"))
	button.add_theme_color_override("font_pressed_color", FROST)
	button.add_theme_color_override("font_disabled_color", Color("#939fa8"))

func setup(health: Label, damage: Node2D, tracker: Button) -> void:
	_health = health
	_health.add_theme_font_override("font", Type.serif())
	_damage = damage
	_tracker = tracker

	_health.position = Vector2(12, 118)
	_health.size = Vector2(276, 30)
	_health.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_health.add_theme_color_override("font_color", Color("#e6f4f7"))
	_health.add_theme_font_size_override("font_size", 19)
	_health.add_theme_constant_override("outline_size", 5)
	add_child(_damage)
	_damage.position.y = 222
	add_child(_tracker)
	_tracker.position = Vector2(4, 832)
	_tracker.size = Vector2(292, 184)
	var group := ButtonGroup.new()
	for i in range(2):
		var tab := Button.new()
		tab.text = ["Осмотр", "Урон"][i]
		tab.position = Vector2(14 + i * 139, 177)
		tab.size = Vector2(133, 38)
		tab.toggle_mode = true
		tab.button_group = group
		style_action(tab, false, Glyph.EYE if i == 0 else Glyph.AXE)
		tab.add_theme_font_size_override("font_size", 19)
		tab.add_theme_stylebox_override("pressed", _steel(Color(0.48, 1.48, 1.32)))
		tab.add_theme_stylebox_override("hover_pressed", _steel(Color(0.7, 1.55, 1.43)))
		tab.add_theme_color_override("font_pressed_color", Color("#d4fffa"))
		tab.pressed.connect(show_page.bind(i))
		add_child(tab)
		_tabs.append(tab)
	_info.position = Vector2(6, 226)
	_info.add_theme_stylebox_override("panel", UiTheme.make_box(Color("#172938da"), Color.TRANSPARENT, 0, 0, 12))
	$InfoPanel/VBox.add_theme_constant_override("separation", 12)
	$InfoPanel/VBox/InfoLabel.add_theme_constant_override("line_spacing", 6)
	Type.title(_title, 19)
	_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	$InfoPanel/VBox.add_child(_title)
	$InfoPanel/VBox.move_child(_title, 0)
	show_page(0)

func set_title(text: String) -> void:
	if _title.text != text:
		_info.scroll_vertical = 0
	_title.text = text

func show_page(index: int) -> void:
	_tabs[index].button_pressed = true
	_info.visible = index == 0
	_damage.visible = index == 1
	_damage.queue_redraw()
	queue_redraw()

func reserve_recipe(pinned: bool) -> void:
	_tracker.visible = pinned
	_info.size = Vector2(288, 596 if pinned else 788)

func set_health(hp: int, maximum: int) -> void:
	_health.text = "ТАВЕРНА    %d / %d" % [hp, maximum]
	_ratio = clampf(float(hp) / maxi(1, maximum), 0.0, 1.0)
	queue_redraw()

func _draw() -> void:
	if not _tabs.is_empty():
		var x := _tabs[0 if _info.visible else 1].get_rect().get_center().x
		draw_line(Vector2(x - 52, 216), Vector2(x + 52, 216), FROST, 2)
		draw_colored_polygon(PackedVector2Array([Vector2(x-5, 216), Vector2(x, 212), Vector2(x+5, 216), Vector2(x, 221)]), Color("#baf2ec"))
	var banner := Rect2(10, 10, 280, 155)
	draw_texture_rect(HALL, banner, false)
	for i in range(80):
		draw_rect(Rect2(10, 85 + i, 280, 1), Color(INK, i / 79.0))
	draw_rect(Rect2(22, 151, 256, 10), INK)
	draw_rect(Rect2(23, 152, 254, 8), Color("#492427"))
	draw_rect(Rect2(23, 152, 254 * _ratio, 8), Color("#ec543f") if _ratio <= 0.3 else Color("#b33732"))
	draw_rect(Rect2(23, 152, 254 * _ratio, 2), Color("#ffad77"))
	for i in range(1, 10):
		draw_rect(Rect2(23 + roundf(25.4 * i), 152, 1, 8), INK)
	for x in [18, 282]:
		draw_colored_polygon(PackedVector2Array([Vector2(x, 150), Vector2(x+4, 156), Vector2(x, 162), Vector2(x-4, 156)]), FROST)

func show_scouts(list: VBoxContainer, plan: Dictionary) -> void:
	var counts := {}
	for key: String in plan.queue:
		counts[key] = int(counts.get(key, 0)) + 1
	var title := Label.new()
	Type.title(title, 16)
	title.text = "ВОЛНА %d    ·    ВРАГОВ %d" % [plan.wave, plan.queue.size()]
	title.add_theme_color_override("font_color", FROST)
	list.add_child(title)
	var weather: Dictionary = GameData.WEATHER_EVENTS.get(str(plan.weather), {})
	if not weather.is_empty():
		var event := Label.new()
		event.text = str(weather.name)
		event.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		event.tooltip_text = str(weather.get("desc", ""))
		list.add_child(event)
	for key: String in counts:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		list.add_child(row)
		var portrait := TextureRect.new()
		portrait.custom_minimum_size = Vector2(54, 54)
		portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		portrait.texture = EnemyVisual.icon_for(key)
		row.add_child(portrait)
		var enemy := Label.new()
		enemy.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		enemy.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		enemy.text = str(GameData.enemy_types.get(key, {}).get("name", key))
		row.add_child(enemy)
		var amount := Label.new()
		amount.text = "×%d" % counts[key]
		amount.add_theme_color_override("font_color", FROST)
		row.add_child(amount)
