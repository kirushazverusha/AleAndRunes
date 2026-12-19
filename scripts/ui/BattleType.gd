extends RefCounted

static var _serif: SystemFont
static var _heading: FontVariation

static func serif() -> Font:
	if _serif == null:
		_serif = SystemFont.new()
		_serif.font_names = PackedStringArray(["Cambria", "Georgia", "Liberation Serif", "DejaVu Serif"])
		_serif.font_weight = 700
	return _serif

static func heading() -> Font:
	if _heading == null:
		_heading = FontVariation.new()
		_heading.base_font = serif()
		_heading.spacing_glyph = 1
	return _heading

static func title(label: Label, pixels := 18) -> void:
	label.add_theme_font_override("font", heading())
	label.add_theme_font_size_override("font_size", pixels)
	label.add_theme_color_override("font_color", Color("#ddfafa"))
	label.add_theme_color_override("font_shadow_color", Color("#040a10"))
	label.add_theme_constant_override("shadow_offset_y", 2)
	label.add_theme_constant_override("shadow_offset_x", 0)
