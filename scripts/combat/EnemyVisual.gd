class_name EnemyVisual
extends RefCounted

const WALK_ROWS := {
	"berserker": [1, 0], "aptergang": [1, 1], "haugbui": [1, 2], "einherjar": [1, 3],
	"warg": [2, 0], "fossegrim": [2, 1], "nix": [2, 2], "lindworm": [2, 3],
	"valkyrie": [3, 0], "fenrir_spawn": [3, 1], "aegir": [3, 2],
}
static var cache: Dictionary = {}

const RAT_FRAMES := {
	"small_rat": [Rect2(842, 568, 372, 160), Rect2(8, 970, 360, 160)],
	"big_rat": [Rect2(375, 902, 450, 250), Rect2(832, 902, 414, 250)],
}

static func texture_for(kind: String, frame: int = 0, animation: String = "walk") -> Texture2D:
	var key := "%s:%s:%d" % [kind, animation, frame % 4]
	if cache.has(key):
		return cache[key]
	var path := ""
	var row: int = int({"idle": 0, "walk": 1, "hit": 2, "death": 3}.get(animation, 0))
	var bounds := Rect2()
	if RAT_FRAMES.has(kind):
		path = "res://assets/images/recipe-towers-rats.png"
		bounds = RAT_FRAMES[kind][frame % 2]
	elif WALK_ROWS.has(kind):
		var info: Array = WALK_ROWS[kind]
		path = "res://assets/images/enemy-walk-%d.png" % int(info[0])
		if ResourceLoader.exists(path):
			var texture := load(path) as Texture2D
			var edges: Array = [0, 314, 576, 931, 1254] if int(info[0]) == 3 else [0, 312, 622, 936, 1254]
			row = 3 if kind == "aegir" and animation == "death" else int(info[1])
			var top := float(edges[row]) / 1254.0 * texture.get_height()
			var bottom := float(edges[row + 1]) / 1254.0 * texture.get_height()
			bounds = Rect2((frame % 4) * texture.get_width() / 4.0, top, texture.get_width() / 4.0, bottom - top)
	else:
		for suffix in ["-sheet-v2.png", "-sheet.png"]:
			var candidate: String = "res://assets/images/" + kind + suffix
			if ResourceLoader.exists(candidate):
				path = candidate
				var texture := load(path) as Texture2D
				bounds = Rect2((frame % 4) * texture.get_width() / 4.0, row * texture.get_height() / 4.0, texture.get_width() / 4.0, texture.get_height() / 4.0)
				break
	if not path.is_empty() and ResourceLoader.exists(path):
		var atlas := AtlasTexture.new()
		atlas.atlas = load(path)
		atlas.region = bounds
		cache[key] = atlas
		return atlas
	for suffix in ["-v2.png", ".png"]:
		path = "res://assets/images/" + kind + suffix
		if ResourceLoader.exists(path):
			cache[key] = load(path)
			return cache[key]
	cache[key] = null
	return null

static func icon_for(kind: String) -> Texture2D:
	var tex := texture_for(kind, 0, "idle")
	if tex != null:
		return tex
	if kind in ["small_rat", "big_rat"]:
		return texture_for("skeleton", 0, "idle")
	return null
