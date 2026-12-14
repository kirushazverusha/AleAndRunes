class_name EnemyVisual
extends RefCounted

# Each custom sheet has idle, hit and dead above the three walking poses.
# Both contact poses share the passing pose between steps.
const SHEETS := preload("res://scripts/combat/EnemyFrames.gd").REGIONS
const WALK := [3, 4, 5, 4]
const POSES := {"idle": 0, "hit": 1, "dead": 2, "death": 2}
const LEGACY_SHEETS := {
	"jotun": "jotun-sheet-v2.png", "draugr": "draugr-sheet-v2.png",
	"skeleton": "skeleton-sheet.png", "troll": "troll-sheet-v2.png",
	"hel": "hel-sheet-v2.png", "seer": "seer-sheet-v2.png",
	"dragon": "dragon-sheet-v2.png", "berserker": "enemy-walk-1.png",
}
const ANIMATED_ENEMIES := ["small_rat", "big_rat", "wolf", "aptergang", "haugbui", "einherjar", "warg", "fossegrim", "nix", "lindworm", "valkyrie", "fenrir_spawn", "aegir", "jotun", "draugr", "skeleton", "troll", "hel", "seer", "dragon", "berserker"]
static var cache: Dictionary = {}

static func has_animation_set(kind: String) -> bool:
	return SHEETS.has(kind) or LEGACY_SHEETS.has(kind)

static func faces_right(kind: String) -> bool:
	# The skeleton sheet is authored facing right while the other legacy sheets face left.
	return SHEETS.has(kind) or kind == "skeleton"

static func _sheet_pose(kind: String, pose: int) -> Texture2D:
	var key := "%s:%d" % [kind, pose]
	if not cache.has(key):
		var tile := AtlasTexture.new()
		tile.atlas = load("res://assets/images/enemies/%s.png" % kind)
		tile.region = SHEETS[kind][pose]
		tile.filter_clip = true
		cache[key] = tile
	return cache[key]

static func texture_for(kind: String, frame: int = 0, animation: String = "walk") -> Texture2D:
	if SHEETS.has(kind):
		var pose: int = WALK[frame % 4] if animation == "walk" else POSES.get(animation, 0)
		return _sheet_pose(kind, pose)
	if animation == "dead":
		animation = "death"
	var key := "%s:%s:%d" % [kind, animation, frame % 4]
	if cache.has(key):
		return cache[key]
	var path := ""
	var row: int = int({"idle": 0, "walk": 1, "hit": 2, "death": 3}.get(animation, 0))
	var bounds := Rect2()
	if kind == "berserker":
		path = "res://assets/images/enemy-walk-1.png"
		var sheet := load(path) as Texture2D
		var berserker_frame := frame % 4
		if animation == "hit":
			berserker_frame = 1
		elif animation == "dead" or animation == "death":
			berserker_frame = 2
		bounds = Rect2(berserker_frame * sheet.get_width() / 4.0, 0, sheet.get_width() / 4.0, sheet.get_height() * 312.0 / 1254.0)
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
	return texture_for(kind, 0, "idle")
