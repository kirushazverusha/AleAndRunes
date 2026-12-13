extends Node2D

const POSES := [["idle", 0], ["hit", 0], ["dead", 0], ["walk", 0], ["walk", 1], ["walk", 2]]
const LABELS := ["idle · покой", "hit · удар", "dead · гибель", "walk · левая", "walk · перенос", "walk · правая"]
var page := 0

func _ready() -> void:
	get_window().mode = Window.MODE_WINDOWED
	get_window().size = Vector2i(1280, 720)
	for first in range(0, EnemyVisual.SHEETS.size(), 5):
		page = first
		queue_redraw()
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		image.save_png("res://.godot/enemy-gallery-%d.png" % first)
	get_tree().quit()

func _draw() -> void:
	draw_rect(Rect2(0, 0, 1920, 1080), Color("#101923"))
	for i in POSES.size():
		draw_string(ThemeDB.fallback_font, Vector2(322 + i * 265, 55), LABELS[i], HORIZONTAL_ALIGNMENT_CENTER, 260, 28, Color("#efd295"))
	for j in mini(5, EnemyVisual.SHEETS.size() - page):
		var key: String = EnemyVisual.SHEETS.keys()[page + j]
		var y := 82 + 197 * j
		draw_rect(Rect2(10, y, 1900, 193), Color("#1e3040") if j % 2 == 0 else Color("#182735"))
		draw_string(ThemeDB.fallback_font, Vector2(30, y + 100), GameData.enemy_types[key].name, HORIZONTAL_ALIGNMENT_LEFT, 300, 27, Color.WHITE)
		var scale_factor := 1.0
		for pose in POSES:
			var size := EnemyVisual.texture_for(key, pose[1], pose[0]).get_size()
			scale_factor = minf(scale_factor, minf(240 / size.x, 170 / size.y))
		for i in POSES.size():
			var tex := EnemyVisual.texture_for(key, POSES[i][1], POSES[i][0])
			var size := tex.get_size() * scale_factor
			draw_texture_rect(tex, Rect2(452 + i * 265 - size.x / 2, y + 180 - size.y, size.x, size.y), false)
