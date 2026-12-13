extends Node

const BATTLE_SCENE := preload("res://scenes/battle/Battle.tscn")
const ENEMY_SCENE := preload("res://scenes/entities/Enemy.tscn")
const FX := preload("res://scripts/ui/CombatVisuals.gd")
var failures: Array[String] = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not OS.get_cmdline_user_args().has("--test"):
		_fail("Section5Preview requires --test")
		_finish()
		return
	SaveManager.data = SaveManager.make_empty_save()
	MatchState.reset_for_new_run()
	AudioManager.enabled = false
	FX.set_enabled(true)
	var battle := BATTLE_SCENE.instantiate()
	add_child(battle)
	for c in [Vector2i(3, 1), Vector2i(4, 1), Vector2i(5, 1), Vector2i(6, 1), Vector2i(7, 1)]:
		battle.net_apply_wall(c)
	battle.net_apply_tower(Vector2i(3, 1), "Уруз", 1)
	var place_event: Dictionary = (battle._tower_fx.get("events") as Dictionary)[Vector2i(3, 1)]
	if place_event["duration"] != 420.0:
		_fail("placement duration is not 420ms")
	await _capture(battle, "section5-place")
	battle.net_apply_tower(Vector2i(4, 1), "Уруз", 1)
	battle.net_apply_merge(Vector2i(3, 1), Vector2i(4, 1))
	var merge_event: Dictionary = (battle._tower_fx.get("events") as Dictionary)[Vector2i(3, 1)]
	if merge_event["duration"] != 800.0 or merge_event["sources"].size() != 1:
		_fail("merge duration or source binding is incorrect")
	await _capture(battle, "section5-merge-active")
	var recipe_cells: Array[Vector2i] = []
	recipe_cells.append(Vector2i(5, 1))
	recipe_cells.append(Vector2i(6, 1))
	recipe_cells.append(Vector2i(7, 1))
	battle._apply_recipe_craft("mjoelnir", recipe_cells, Vector2i(5, 1))
	var recipe_event: Dictionary = (battle._tower_fx.get("events") as Dictionary)[Vector2i(5, 1)]
	if recipe_event["duration"] != 1100.0 or recipe_event["sources"].size() != 2:
		_fail("recipe duration or source binding is incorrect")
	MatchState.game_speed = 2.0
	if (battle._tower_fx.get("events") as Dictionary)[Vector2i(5, 1)]["duration"] != 1100.0:
		_fail("game speed changed FX duration")
	await _capture(battle, "section5-recipe-active")
	await get_tree().create_timer(1.3, true, false, true).timeout
	if (battle._tower_fx.get("events") as Dictionary).size() != 0:
		_fail("tower FX events did not clean up")
	await _capture(battle, "section5-settled")
	MatchState.wave_in_progress = true
	var walker := ENEMY_SCENE.instantiate() as Enemy
	battle.enemies_layer.add_child(walker)
	walker.setup("skeleton", 1, Vector2(640, 380), -1)
	var boss := ENEMY_SCENE.instantiate() as Enemy
	battle.enemies_layer.add_child(boss)
	boss.setup("aegir", 10, Vector2(880, 500), -1)
	await get_tree().process_frame
	var frame_before := walker.animation_frame
	await get_tree().create_timer(0.35, true, false, true).timeout
	if walker.animation_frame == frame_before:
		_fail("walking animation did not advance")
	await _capture(battle, "section5-enemy-walk")
	walker.sprite.flip_h = true
	boss.sprite.flip_h = false
	await _capture(battle, "section5-enemy-facing")
	var hp_before := walker.hp
	get_tree().paused = true
	await get_tree().process_frame
	if walker.hp != hp_before:
		_fail("pause changed enemy logic")
	get_tree().paused = false
	battle.queue_free()
	_finish()

func _capture(_battle: Node, tag: String) -> void:
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var err := image.save_png("res://.godot/%s-%dx%d.png" % [tag, image.get_width(), image.get_height()])
	if err != OK:
		_fail("capture failed: %s" % tag)

func _fail(message: String) -> void:
	failures.append(message)
	push_error(message)

func _finish() -> void:
	if failures.is_empty():
		print("Section5Preview: PASS; FINAL_MARKER=SECTION5_PREVIEW_DONE")
		get_tree().quit(0)
	else:
		get_tree().quit(1)
