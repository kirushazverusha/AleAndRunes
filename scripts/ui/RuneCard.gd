extends Button

const Type := preload("res://scripts/ui/BattleType.gd")
const STONE := preload("res://assets/images/rune-card-stone.png")
const RELIC := preload("res://assets/images/rune-card-relic.png")
const LEVELS := ["I", "II", "III", "IV", "V"]
const ICE := Color("#a3e6e2")
const PAPER := Color("#e3e8ec")
const INK := Color("#03070cec")

static var _glow: GradientTexture2D
var _padding := StyleBoxEmpty.new()
var _frame := Control.new()
var _selected: bool
var _hover_tween: Tween
var _selection_tween: Tween
var _hover := 0.0:
	set(value):
		_hover = value
		_frame.queue_redraw()
var _light := 0.0:
	set(value):
		_light = value
		_frame.queue_redraw()
var _material: Texture2D

func _init(rune_name: String, level: int, art: Texture2D, selected: bool, special: bool) -> void:
	_selected = selected
	_light = float(selected)
	_material = RELIC if special else STONE
	text = rune_name
	icon = art
	expand_icon = true
	vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
	icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	focus_mode = Control.FOCUS_NONE
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	custom_minimum_size = Vector2(120, 108)
	add_theme_font_override("font", Type.serif())
	add_theme_font_size_override("font_size", 17)
	add_theme_constant_override("outline_size", 3)
	add_theme_constant_override("icon_max_width", 65)
	add_theme_color_override("font_outline_color", INK)
	add_theme_color_override("font_color", Color("#cefffa") if selected else PAPER)
	add_theme_color_override("font_hover_color", Color("#edffff"))
	add_theme_color_override("font_pressed_color", ICE)
	resized.connect(_fit_content)
	for state in ["normal", "hover", "pressed"]:
		add_theme_stylebox_override(state, _padding)

	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.show_behind_parent = true
	_frame.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(_frame)
	_frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_frame.draw.connect(_draw_frame)
	mouse_entered.connect(_fade_hover.bind(1.0))
	mouse_exited.connect(_fade_hover.bind(0.0))
	button_down.connect(_frame.queue_redraw)
	button_up.connect(_frame.queue_redraw)

	var badge := Label.new()
	badge.name = "Level"
	badge.text = LEVELS[level - 1] if level >= 1 and level <= LEVELS.size() else str(level)
	badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	badge.add_theme_font_override("font", Type.serif())
	badge.add_theme_font_size_override("font_size", 15)
	badge.add_theme_color_override("font_color", ICE if selected else PAPER)
	badge.add_theme_color_override("font_outline_color", INK)
	badge.add_theme_constant_override("outline_size", 3)
	badge.position = Vector2(75, 14)
	badge.size = Vector2(32, 20)
	add_child(badge)

func _fade_hover(target: float) -> void:
	if _hover_tween:
		_hover_tween.kill()
	_hover_tween = create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_hover_tween.tween_property(self, "_hover", target, 0.14)

func set_selected(selected: bool) -> void:
	if selected == _selected:
		return
	_selected = selected
	add_theme_color_override("font_color", Color("#cefffa") if selected else PAPER)
	$Level.add_theme_color_override("font_color", ICE if selected else PAPER)
	if _selection_tween:
		_selection_tween.kill()
	_selection_tween = create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	if selected:
		_selection_tween.tween_property(self, "_light", 1.65, 0.10)
		_selection_tween.tween_property(self, "_light", 1.0, 0.25)
	else:
		_selection_tween.tween_property(self, "_light", 0.0, 0.15)

func _fit_content() -> void:
	var compact := size.y < 95
	_padding.content_margin_top = 8 if compact else 13
	_padding.content_margin_bottom = 7 if compact else 12
	add_theme_constant_override("v_separation", 1 if compact else 4)
	$Level.position.y = 8 if compact else 14

func _draw_frame() -> void:
	var strength := minf(1.0, _light)
	var pulse := maxf(0.0, _light - 1.0) / 0.65
	var tint := Color(1.23, 1.26, 1.29).lerp(Color(1.02, 1.54, 1.52), strength)
	tint *= Color.WHITE.lerp(Color(1.12, 1.21, 1.24), _hover)
	tint += Color(0.38, 0.45, 0.45, 0) * pulse
	if is_pressed():
		tint *= Color(0.76, 0.83, 0.85)
	_frame.draw_texture_rect(_material, Rect2(Vector2.ZERO, size), false, tint)
	if _light <= 0.0 and _hover <= 0.0:
		return
	if _glow == null:
		_glow = GradientTexture2D.new()
		_glow.width = 256
		_glow.height = 256
		_glow.fill = GradientTexture2D.FILL_RADIAL
		_glow.fill_from = Vector2(0.5, 0.5)
		_glow.fill_to = Vector2(1, 0.5)
		_glow.gradient = Gradient.new()
		_glow.gradient.colors = PackedColorArray([Color("#64ffefaa"), Color("#29cdcf00")])
	var halo := Rect2(5, 2, size.x - 10, size.y - 17)
	halo = halo.grow_individual(4 * pulse, 2 * pulse, 4 * pulse, 6 * pulse)
	var glow_color := Color(1.0 + pulse, 1, 1, minf(1.0, _light + _hover * 0.32))
	_frame.draw_texture_rect(_glow, halo, false, glow_color)
	if strength <= 0.0:
		return
	var y := size.y * 0.5
	for edge: float in [7.0, size.x - 7.0]:
		var inward := 5 if edge < size.x * 0.5 else -5
		var tip := Vector2(edge + inward * (1.0 + pulse), y)
		var points := PackedVector2Array([Vector2(edge, y - 10), tip, Vector2(edge, y + 10)])
		_frame.draw_polyline(points, Color(ICE, strength), 2, true)
		if pulse > 0.0:
			_frame.draw_circle(tip, 2.5 * pulse, Color(Color.WHITE, pulse), true, -1.0, true)
