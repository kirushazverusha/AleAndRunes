class_name UiTheme
extends RefCounted

const COL_BG := Color("#111722")
const COL_PANEL := Color("#192230")
const COL_PANEL_DARK := Color("#121824")
const COL_BORDER := Color("#4f657a")
const COL_GOLD := Color("#dab770")
const COL_TEXT := Color("#e1e6eb")
const COL_DIM := Color("#96a3b0")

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

static func style_panel(panel: Control, bg := COL_PANEL, border := COL_BORDER, radius: int = 8) -> void:
	panel.add_theme_stylebox_override("panel", make_box(bg, border, 2, radius, 12))
