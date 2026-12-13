class_name TowerVisual
extends RefCounted

const LEVEL_SHEETS := {
	"uruz": ["levels-uruz-isa.png", 0], "isa": ["levels-uruz-isa.png", 1],
	"eihwaz": ["levels-eihwaz-sowilo.png", 0], "sowilo": ["levels-eihwaz-sowilo.png", 1],
	"algiz": ["levels-algiz-thurisaz.png", 0], "thurisaz": ["levels-algiz-thurisaz.png", 1],
}
static var cache: Dictionary = {}

const RECIPE_REGIONS := {
	"gungnir": Rect2(70, 0, 306, 413),
	"svartalf_twilight": Rect2(489, 0, 282, 418),
	"nidhogg_eye": Rect2(888, 0, 284, 418),
	"skadi_bow": Rect2(53, 414, 332, 425),
	"ragnarok": Rect2(451, 418, 350, 423),
}

static func recipe_texture(key: String) -> Texture2D:
	if not RECIPE_REGIONS.has(key):
		var path := "res://assets/images/tower-%s.png" % key
		return load(path) if ResourceLoader.exists(path) else null
	if not cache.has(key):
		var tile := AtlasTexture.new()
		tile.atlas = preload("res://assets/images/recipe-towers-rats.png")
		tile.region = RECIPE_REGIONS[key]
		tile.filter_clip = true
		cache[key] = tile
	return cache[key]

static func rune_texture(kind: String, level: int) -> Texture2D:
	var key := "%s:%d" % [kind, level]
	if cache.has(key):
		return cache[key]
	if not LEVEL_SHEETS.has(kind):
		return null
	var sheet_info: Array = LEVEL_SHEETS[kind]
	var path := "res://assets/images/" + str(sheet_info[0])
	if not ResourceLoader.exists(path):
		return null
	var sheet := load(path) as Texture2D
	var columns: Array = [0, 350, 680, 1026, 1382, 1774]
	var rows: Array = [0, 439, 887]
	var column := clampi(level - 1, 0, 4)
	var row := int(sheet_info[1])
	var atlas := AtlasTexture.new()
	atlas.atlas = sheet
	atlas.region = Rect2(float(columns[column]) / 1774.0 * sheet.get_width(), float(rows[row]) / 887.0 * sheet.get_height(), float(columns[column + 1] - columns[column]) / 1774.0 * sheet.get_width(), float(rows[row + 1] - rows[row]) / 887.0 * sheet.get_height())
	var image := atlas.get_image()
	if image != null:
		# Match Pygame's min_alpha=48 without changing the displayed texture.
		image.convert(Image.FORMAT_RGBA8)
		var pixels := image.get_data()
		for i in range(3, pixels.size(), 4):
			if pixels[i] < 48:
				pixels[i] = 0
		image.set_data(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8, pixels)
		var used := image.get_used_rect()
		if used.has_area():
			atlas.region = Rect2(atlas.region.position + Vector2(used.position), Vector2(used.size))
	cache[key] = atlas
	return atlas

static func icon_for_rune(rune_name: String, level: int = 1) -> Texture2D:
	var cfg: Dictionary = GameData.RUNES_CONFIG.get(rune_name, {})
	var kind := str(cfg.get("kind", "uruz"))
	var tex := rune_texture(kind, level)
	if tex != null:
		return tex
	for path in [
		"res://assets/images/tower-%s.png" % kind,
		"res://assets/images/" + str(cfg.get("sprite", ""))
	]:
		if ResourceLoader.exists(path):
			return load(path)
	return null

static func icon_for_recipe(recipe_key: String) -> Texture2D:
	var path := "res://assets/images/tower-%s.png" % recipe_key
	return load(path) if ResourceLoader.exists(path) else null

static func create_rune_button(rune_name: String, level: int = 1, selected: bool = false, compact: bool = false) -> Button:
	var cfg: Dictionary = GameData.RUNES_CONFIG.get(rune_name, {})
	var r_col: Color = cfg.get("color", UiTheme.COL_BORDER)
	var btn := Button.new()
	btn.custom_minimum_size = Vector2(265, 42) if compact else Vector2(116, 78)
	btn.add_theme_font_size_override("font_size", 16)
	btn.add_theme_stylebox_override("normal", UiTheme.make_box(Color("#2a3748") if selected else Color("#1c2533"), UiTheme.COL_GOLD if selected else r_col, 2, 8, 6))
	btn.add_theme_stylebox_override("hover", UiTheme.make_box(Color("#324256"), UiTheme.COL_GOLD, 2, 8, 6))
	btn.add_theme_stylebox_override("pressed", UiTheme.make_box(Color("#1a232e"), UiTheme.COL_GOLD, 2, 8, 6))

	var tex := icon_for_rune(rune_name, level)
	if compact:
		btn.text = "%s  ·  Ур.%d" % [rune_name, level]
		if tex != null:
			btn.icon = tex
			btn.expand_icon = true
	else:
		btn.text = rune_name
		btn.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
		btn.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		if tex != null:
			btn.icon = tex
			btn.expand_icon = true
		var lvl_lbl := Label.new()
		lvl_lbl.text = "Ур.%d" % level
		lvl_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		lvl_lbl.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
		lvl_lbl.offset_left = -46
		lvl_lbl.offset_top = 4
		lvl_lbl.offset_right = -6
		lvl_lbl.offset_bottom = 24
		lvl_lbl.add_theme_font_size_override("font_size", 13)
		lvl_lbl.add_theme_color_override("font_color", UiTheme.COL_GOLD)
		lvl_lbl.add_theme_color_override("font_outline_color", Color("#0b1018"))
		lvl_lbl.add_theme_constant_override("outline_size", 4)
		lvl_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		btn.add_child(lvl_lbl)
	return btn
