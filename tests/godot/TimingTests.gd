extends RefCounted

static func run(suite: Node) -> void:
	var old_audio: bool = AudioManager.enabled
	var old_mp: bool = NetworkManager.is_mp
	AudioManager.enabled = false
	NetworkManager.is_mp = false
	MatchState.reset_for_new_run()
	MatchState.wave_in_progress = true
	var root := Node2D.new()
	suite.add_child(root)
	var enemy := preload("res://scenes/entities/Enemy.tscn").instantiate() as Enemy
	root.add_child(enemy)
	enemy.setup("draugr", 1, Vector2(30, 0))
	var tower := preload("res://scenes/entities/Tower.tscn").instantiate() as Tower
	root.add_child(tower)
	var shots := [0]
	tower.shoot_requested.connect(func(_pos, _target, _damage, _type, _key, _school, _stats): shots[0] += 1)
	for recipe in ["uruz", "squall"]:
		if recipe == "uruz":
			tower.setup_rune(Vector2i.ZERO, "Уруз", 1)
		else:
			tower.setup_recipe(Vector2i.ZERO, recipe)
		var rate: float = tower.get_stats()["attack_speed"]
		for fps in [30, 60, 144]:
			for speed in [1.0, 2.0, 3.0, 5.0]:
				MatchState.game_speed = speed
				tower.cooldown = 0.0
				shots[0] = 0
				var frames := int(round(60.0 * fps / speed))
				for frame in range(frames):
					tower._process(1.0 / fps)
				suite.check(absf(float(shots[0]) - (60.0 * rate + 1.0)) <= 1.0, "%s fires at configured rate, %d FPS x%s (%d shots)" % [recipe, fps, speed, shots[0]])
		var one_x: int = 0
		var five_x: int = 0
		for speed_case in [1.0, 5.0]:
			MatchState.game_speed = speed_case
			tower.cooldown = 0.0
			shots[0] = 0
			for frame in range(int(round(60.0 * 60.0 / speed_case))):
				tower._process(1.0 / 60.0)
			if speed_case == 1.0:
				one_x = shots[0]
			else:
				five_x = shots[0]
		suite.check(absf(float(five_x - one_x)) / maxi(1.0, float(one_x)) <= 0.05, "%s keeps attack count within 5%% at 1x/5x (%d vs %d)" % [recipe, one_x, five_x])
	tower.setup_recipe(Vector2i.ZERO, "squall")
	MatchState.game_speed = 1.0
	shots[0] = 0
	tower._process(1.0)
	suite.check(shots[0] == 3, "Long frame preserves three scheduled Squall volleys")
	enemy.position = Vector2(10000, 0)
	tower.cooldown = 0.0
	tower._process(30.0)
	enemy.position = Vector2(30, 0)
	shots[0] = 0
	tower._process(0.01)
	suite.check(shots[0] == 1, "Idle tower does not bank volleys")
	MatchState.wave_in_progress = false
	shots[0] = 0
	tower._process(5.0)
	suite.check(shots[0] == 0, "No shots between waves")
	MatchState.wave_in_progress = true
	tower.disable_for(1.0)
	tower._process(0.5)
	suite.check(shots[0] == 0, "Disabled tower cannot fire")
	root.free()
	AudioManager.enabled = old_audio
	NetworkManager.is_mp = old_mp
	MatchState.reset_for_new_run()
