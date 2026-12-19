extends Button

const Type := preload("res://scripts/ui/BattleType.gd")

var artwork := TextureRect.new()
var title := Label.new()
var count := Label.new()
var hint := Label.new()
var progress := Vector2i.ZERO

func _ready() -> void:
	focus_mode = Control.FOCUS_NONE
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	tooltip_text = "Открыть книгу рецептов [R]"
	var frame := preload("res://scripts/ui/BattleSidebar.gd").frame()
	var hover := preload("res://scripts/ui/BattleSidebar.gd").frame()
	hover.modulate_color = Color(0.72, 1.32, 1.62)
	add_theme_stylebox_override("normal", frame)
	add_theme_stylebox_override("pressed", frame)
	add_theme_stylebox_override("hover", hover)

	artwork.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	artwork.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	artwork.position = Vector2(16, 14)
	artwork.size = Vector2(56, 62)
	artwork.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(artwork)
	var caption := Label.new()
	Type.title(caption, 14)
	caption.text = "РЕЦЕПТ  [R]"
	_place_label(caption, Rect2(80, 14, 132, 22), 13, Color("#a0eae8"))
	count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_place_label(count, Rect2(216, 14, 54, 22), 16, Color("#a0eae8"))
	title.add_theme_font_override("font", Type.serif())
	_place_label(title, Rect2(80, 35, 194, 44), 17, Color("#e6f4f7"))
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_place_label(hint, Rect2(21, 94, 250, 72), 16, UiTheme.COL_TEXT)
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

func _place_label(label: Label, rect: Rect2, font_size: int, color: Color) -> void:
	label.position = rect.position
	label.size = rect.size
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	add_child(label)

func show_recipe(key: String, current: Vector2i, step: String) -> void:
	progress = current
	artwork.texture = TowerVisual.icon_for_recipe(key)
	title.text = MatchState.recipe_stats[key].name
	count.text = "%d/%d" % [current.x, current.y]
	hint.text = step
	hint.add_theme_color_override("font_color", Color("#8ce696") if current.x == current.y else UiTheme.COL_TEXT)
	queue_redraw()

func _draw() -> void:
	if progress.y <= 0:
		return
	var gap := 5.0
	var width := (size.x - 42 - gap * (progress.y - 1)) / progress.y
	for i in range(progress.y):
		var bar := Rect2(21 + i * (width + gap), 84, width, 6)
		draw_rect(bar, Color("#101923"))
		draw_rect(bar.grow(-1), Color("#a0eae8") if i < progress.x else Color("#495461"))
