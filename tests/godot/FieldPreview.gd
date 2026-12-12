extends Node

func _ready() -> void:
	if not "--test" in OS.get_cmdline_user_args():
		get_tree().quit(2)
		return
	seed(42)
	MatchState.reset_for_new_run()
	AudioManager.enabled = false
	var battle = preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	await capture("empty")
	battle.net_apply_wall(Vector2i(6, 6))
	for c in [Vector2i(4, 5), Vector2i(6, 5), Vector2i(8, 5)]:
		battle.net_apply_wall(c)
		battle.net_apply_tower(c, "Совело", 1)
	battle._on_field_left_click(Vector2i(6, 5))
	await capture("selection")
	var recipe = battle.craft_box.get_child(1)
	recipe.mouse_entered.emit()
	await capture("recipe")
	recipe.mouse_exited.emit()
	battle.net_apply_merge(Vector2i(6, 5), Vector2i(4, 5))
	MatchState.damage_tavern(50)
	await capture("merge")
	MatchState.tavern_hp = MatchState.max_tavern_hp
	await capture("healed")
	get_tree().quit()

func capture(label: String) -> void:
	await get_tree().create_timer(1.2).timeout
	await RenderingServer.frame_post_draw
	var frame := get_viewport().get_texture().get_image()
	var file := "res://.godot/%s-%d.png" % [label, frame.get_width()]
	var result := frame.save_png(file)
	print(file, " ", result)
	if result != OK:
		get_tree().quit(1)
