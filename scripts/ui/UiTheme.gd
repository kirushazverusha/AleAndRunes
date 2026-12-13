class_name UiTheme
extends RefCounted

static var _ui_font: Font

const COL_BG := Color("#111722")
const COL_PANEL := Color("#192230")
const COL_PANEL_DARK := Color("#121824")
const COL_BORDER := Color("#4f657a")
const COL_GOLD := Color("#dab770")
const COL_TEXT := Color("#e1e6eb")
const COL_DIM := Color("#96a3b0")

static func ui_font() -> Font:
	if _ui_font == null:
		var system := SystemFont.new()
		system.font_names = PackedStringArray(["Arial", "Segoe UI", "Verdana"])
		_ui_font = system
	return _ui_font

static func make_box(bg: Color, border: Color, border_w: int = 2, radius: int = 8, pad: int = 10) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.set_content_margin_all(pad)
	return sb

static func style_button(btn: Button, accent := false) -> void:
	var norm_bg := Color("#2c3f34") if accent else Color("#243040")
	var hov_bg := Color("#3d5948") if accent else Color("#334459")
	var border := COL_GOLD if accent else COL_BORDER

	btn.add_theme_stylebox_override("normal", make_box(norm_bg, border, 2, 8, 8))
	btn.add_theme_stylebox_override("hover", make_box(hov_bg, COL_GOLD, 2, 8, 8))
	btn.add_theme_stylebox_override("pressed", make_box(Color("#1a232e"), COL_GOLD, 2, 8, 8))
	btn.add_theme_stylebox_override("disabled", make_box(Color("#1a1f28"), Color("#36404a"), 1, 8, 8))
	btn.add_theme_color_override("font_color", COL_TEXT)
	btn.add_theme_color_override("font_hover_color", COL_GOLD)
	btn.add_theme_color_override("font_disabled_color", COL_DIM)

static func _menu_art_box(gold: bool) -> StyleBoxTexture:
	var box := StyleBoxTexture.new()
	box.texture = preload("res://assets/images/menu-art.png")
	box.region_rect = Rect2(0, 770, 1254, 215) if gold else Rect2(0, 1018, 1254, 229)
	box.set_content_margin_all(4)
	return box

static func style_menu_button(btn: Button, accent := false) -> void:
	var hover := _menu_art_box(true)
	hover.modulate_color = Color(1.25, 1.18, 1.05)
	var pressed := _menu_art_box(true)
	pressed.modulate_color = Color(0.88, 0.85, 0.80)
	btn.add_theme_stylebox_override("normal", _menu_art_box(accent))
	btn.add_theme_stylebox_override("hover", hover)
	btn.add_theme_stylebox_override("pressed", pressed)
	btn.add_theme_color_override("font_color", Color("#fff1c8") if accent else COL_TEXT)
	btn.add_theme_color_override("font_hover_color", Color("#fff0bd"))
	btn.add_theme_color_override("font_pressed_color", COL_GOLD)
	btn.add_theme_color_override("font_disabled_color", COL_DIM)

static func style_panel(panel: Control, bg := COL_PANEL, border := COL_BORDER, radius: int = 8) -> void:
	panel.add_theme_stylebox_override("panel", make_box(bg, border, 2, radius, 12))

static var _frame: ImageTexture

static func carved_box() -> StyleBoxTexture:
	if _frame == null:
		var texture: Texture2D = preload("res://assets/images/menu-frame.png")
		var image := texture.get_image()
		image.resize(104, 104, Image.INTERPOLATE_LANCZOS)
		_frame = ImageTexture.create_from_image(image)
	var box := StyleBoxTexture.new()
	box.texture = _frame
	box.modulate_color = Color(0.76, 0.79, 0.86)
	box.set_texture_margin_all(18)
	box.set_content_margin_all(16)
	return box

static func style_carved_panel(panel: Control) -> void:
	panel.add_theme_stylebox_override("panel", carved_box())
