class_name TowerVisual
extends RefCounted

const LEVEL_SHEETS := {
	"uruz": ["levels-uruz-isa.png", 0], "isa": ["levels-uruz-isa.png", 1],
	"eihwaz": ["levels-eihwaz-sowilo.png", 0], "sowilo": ["levels-eihwaz-sowilo.png", 1],
	"algiz": ["levels-algiz-thurisaz.png", 0], "thurisaz": ["levels-algiz-thurisaz.png", 1],
}
static var cache: Dictionary = {}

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
