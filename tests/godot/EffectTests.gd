extends RefCounted

# Exercise the real Tower -> shoot_requested -> Projectile path with live enemies.
# Chances are set to 0 or 1 to keep probability-dependent assertions deterministic.
static func run(suite: Node) -> void:
	var previous_mp: bool = NetworkManager.is_mp
	var previous_audio: bool = AudioManager.enabled
	var previous_patron: String = MatchState.patron_god
	NetworkManager.is_mp = false
	MatchState.patron_god = "none"
	MatchState.reset_for_new_run()
	MatchState.wave_in_progress = true
	AudioManager.enabled = false
	var previous_fx: bool = Projectile.CombatVisualsAPI.effects_enabled
	Projectile.CombatVisualsAPI.effects_enabled = false
	for recipe in ["stonebreaker", "ice_hammer", "gungnir", "svartalf_twilight", "nidhogg_eye", "skadi_bow", "ragnarok"]:
		_test_recipe(suite, recipe)
	_test_execute(suite)
	_test_single_effects(suite)
	_test_status_expiry_and_stun(suite)
	_test_stonebreaker(suite)
	Projectile.CombatVisualsAPI.effects_enabled = previous_fx
	AudioManager.enabled = previous_audio
	NetworkManager.is_mp = previous_mp
	MatchState.patron_god = previous_patron
	MatchState.reset_for_new_run()

static func _test_stonebreaker(suite: Node) -> void:
	MatchState.reset_for_new_run()
	var battle := preload("res://scenes/battle/Battle.tscn").instantiate()
	suite.add_child(battle)
	MatchState.wave_in_progress = true
	var stats: Dictionary = MatchState.recipe_stats.stonebreaker
	var enemies: Array[Enemy] = []
	for x in [0, 100, 110, 150]:
		var enemy := preload("res://scenes/entities/Enemy.tscn").instantiate() as Enemy
		battle.enemies_layer.add_child(enemy)
		enemy.setup("draugr", 1, Vector2(300 + x, 300))
		enemy.hp = 10000
		enemy.max_hp = enemy.hp
		enemy.abilities = ["armor"]
		enemies.append(enemy)
	var primary := enemies[0]
	var nearby := enemies[1]
	enemies[2].abilities = ["periodic_shield"]
	enemies[2].shield_active = 2.0
	for shot in range(4):
		battle._on_tower_shoot(Vector2.ZERO, primary, stats.damage, "recipe", "stonebreaker", "physical", stats)
		var projectile: Projectile = battle.projectiles_layer.get_child(0)
		projectile._on_impact()
		projectile.free()
		if shot == 0:
			suite.check(is_equal_approx(10000 - primary.hp, 44 * 0.85), "First hit pierces half armor, no self splash")
			suite.check(is_equal_approx(10000 - nearby.hp, 33 * 0.85), "Splash pierces armor before fracture")
			suite.check(primary.fracture_stacks == 1 and nearby.fracture_stacks == 1, "One fracture per target per impact")
			primary.fracture_timer = 0.1
	suite.check(primary.fracture_stacks == 3 and nearby.fracture_stacks == 3 and primary.fracture_timer == 4.0, "Fracture cap and refresh")
	for i in [2, 3]:
		suite.check(enemies[i].fracture_stacks == 0 and enemies[i].hp == 10000, "Shielded and distant enemies remain intact")
	primary.abilities.clear()
	suite.check(is_equal_approx(primary.take_damage(100), 124), "Physical allies benefit from fracture")
	suite.check(is_equal_approx(primary.take_damage(100, "magic"), 100), "Magic unaffected")
	suite.check(is_equal_approx(primary.take_damage(100, "hybrid"), 112), "Only physical half of hybrid benefits")
	suite.check(is_equal_approx(primary.take_damage(100, "poison", "poison"), 100), "Poison unaffected")
	primary._process(4.0)
	suite.check(primary.fracture_stacks == 0 and primary.take_damage(100) == 100, "Fracture expires after four game seconds")
	var before := nearby.hp
	battle._on_splash(nearby.global_position, 1.4, 100, "ice_hammer", primary, "magic", MatchState.recipe_stats.ice_hammer)
	suite.check(is_equal_approx(before - nearby.hp, 35.0), "Hammer splash retains half damage and normal armor reduction")
	battle.free()

static func _fixture(suite: Node, key: String, rune: bool = false) -> Dictionary:
	var root := Node2D.new()
	suite.add_child(root)
	var tower := preload("res://scenes/entities/Tower.tscn").instantiate() as Tower
	root.add_child(tower)
	if rune:
		tower.setup_rune(Vector2i.ZERO, key, 1)
	else:
		tower.setup_recipe(Vector2i.ZERO, key)
	tower.position = Vector2.ZERO
	var enemies: Array[Enemy] = []
	for i in range(3):
		var enemy := preload("res://scenes/entities/Enemy.tscn").instantiate() as Enemy
		root.add_child(enemy)
		enemy.setup("draugr", 1, Vector2(30 + i * 20, 0))
		enemy.max_hp = 10000.0
		enemy.hp = 10000.0
		enemies.append(enemy)
	var splash: Array = []
	var crits: Array = []
	var shots: Array = []
	tower.shoot_requested.connect(func(pos, target, damage, source_type, source_key, school, stats):
		var projectile := preload("res://scenes/entities/Projectile.tscn").instantiate() as Projectile
		root.add_child(projectile)
		projectile.setup(pos, target, damage, source_type, source_key, school, stats)
		projectile.splash_triggered.connect(func(at, radius, amount, recipe, excluded, damage_school):
			splash.append([at, radius, amount, recipe, excluded, damage_school])
		)
		projectile.critical_hit.connect(func(_enemy, amount, _type, _key): crits.append(amount))
		shots.append(stats)
		projectile._on_impact()
		projectile.free()
	)
	return {"root": root, "tower": tower, "enemies": enemies, "splash": splash, "crits": crits, "shots": shots}

static func _test_recipe(suite: Node, key: String) -> void:
	var f := _fixture(suite, key)
	var tower: Tower = f.tower
	var target: Enemy = f.enemies[0]
	# Force one target so chain and aura assertions are independent of target order.
	f.enemies[1].position = Vector2(140, 0)
	f.enemies[2].position = Vector2(200, 0)
	if key == "gungnir":
		target.abilities = ["wooden_shield"]
		MatchState.recipe_stats[key]["crit_chance"] = 0.0
	if key == "skadi_bow":
		target.abilities = ["armor"]
	if key == "ragnarok":
		MatchState.recipe_stats[key]["stun_chance"] = 1.0
	tower.target_mode = "Ближайший"
	tower._process(0.1)
	match key:
		"stonebreaker":
			suite.check(target.fracture_stacks == 1 and f.splash.size() == 1, "Stonebreaker tower passes fracture and splash to projectile")
		"ice_hammer":
			suite.check(is_equal_approx(target.slow_factor, 0.5) and is_equal_approx(target.slow_timer, 2.0), "Ice hammer slows for two seconds")
			suite.check(f.splash.size() == 1, "Ice hammer emits splash")
			if not f.splash.is_empty():
				suite.check(is_equal_approx(f.splash[0][1], 1.4) and is_equal_approx(f.splash[0][2], 100.0), "Ice hammer splash radius and source damage")
		"gungnir":
			suite.check(is_equal_approx(10000.0 - target.hp, 71.4), "Gungnir pierces 60 percent of wooden shield reduction without crit")
			MatchState.recipe_stats[key]["crit_chance"] = 1.0
			target.hp = 10000.0
			tower.cooldown = 0.0
			tower._process(0.1)
			suite.check(f.crits.size() == 1 and is_equal_approx(10000.0 - target.hp, 142.8), "Gungnir crit combines with piercing")
		"svartalf_twilight":
			suite.check(is_equal_approx(target.poison_dps, 24.0) and is_equal_approx(target.poison_timer, 12.0), "Svartalf applies poison")
			suite.check(is_equal_approx(target.mark_factor, 1.25) and is_equal_approx(target.mark_timer, 4.0), "Svartalf applies mark")
			suite.check(is_equal_approx(target.take_damage(8.0), 10.0), "Svartalf mark amplifies subsequent damage")
		"nidhogg_eye":
			suite.check(f.shots.is_empty(), "Nidhogg uses aura instead of projectiles")
			suite.check(is_equal_approx(target.aura_slow_factor, 0.45), "Nidhogg aura slows")
			suite.check(is_equal_approx(target.poison_dps, 16.0) and is_equal_approx(target.poison_timer, 3.0), "Nidhogg aura poisons")
			suite.check(is_equal_approx(10000.0 - target.hp, 2.8), "Nidhogg retains direct aura damage")
			target.position = Vector2(1000, 0)
			target.path_points.clear()
			target._process(0.2)
			suite.check(target.hp < 9997.2 and target.poison_timer > 0.0, "Nidhogg poison persists outside aura")
		"skadi_bow":
			suite.check(is_equal_approx(target.slow_factor, 0.65) and is_equal_approx(target.slow_timer, 2.0), "Skadi slows for two seconds")
			suite.check(is_equal_approx(10000.0 - target.hp, 46.904), "Skadi pierces 40 percent of armor reduction")
		"ragnarok":
			suite.check(is_equal_approx(target.stun_timer, 0.75), "Ragnarok stuns when chance succeeds")
			suite.check(f.splash.size() == 1, "Ragnarok emits splash")
			if not f.splash.is_empty():
				suite.check(is_equal_approx(f.splash[0][1], 1.6), "Ragnarok splash radius")
			suite.check(is_equal_approx(10000.0 - f.enemies[1].hp, 357.0), "Ragnarok first chain jump deals 85 percent")
			suite.check(is_equal_approx(10000.0 - f.enemies[2].hp, 303.45), "Ragnarok second chain jump decays again")
	f.root.free()
	MatchState.reset_for_new_run()
	MatchState.wave_in_progress = true

static func _test_execute(suite: Node) -> void:
	for hp in [34.0, 35.0, 36.0]:
		var f := _fixture(suite, "Турисаз", true)
		var target: Enemy = f.enemies[0]
		target.max_hp = 100.0
		target.hp = hp
		f.tower.target_mode = "Ближайший"
		f.tower._process(0.1)
		var expected := 32.0 if hp <= 35.0 else 16.0
		suite.check(is_equal_approx(hp - target.hp, expected), "Thurisaz execute boundary at %s HP" % hp)
		f.root.free()

static func _test_single_effects(suite: Node) -> void:
	var f := _fixture(suite, "fenrir_hunt")
	f.enemies[0].hp = 1000.0
	f.tower.target_mode = "Ближайший"
	f.tower._process(0.1)
	suite.check(is_equal_approx(f.enemies[0].hp, 916.0), "Single-string execute remains active")
	f.root.free()
	# Legacy plural effects must retain precedence over the singular field.
	MatchState.recipe_stats["plasma"]["effects"] = ["poison"]
	f = _fixture(suite, "plasma")
	f.tower.target_mode = "Ближайший"
	f.tower._process(0.1)
	suite.check(f.enemies[0].poison_dps > 0.0 and is_equal_approx(f.enemies[0].slow_factor, 1.0), "Plural effects remain supported and take precedence")
	f.root.free()

static func _test_status_expiry_and_stun(suite: Node) -> void:
	var f := _fixture(suite, "ice_hammer")
	var target: Enemy = f.enemies[0]
	target.apply_poison(24.0, 1.0, "recipe", "svartalf_twilight")
	target._process(0.4)
	suite.check(is_equal_approx(target.poison_timer, 0.6) and is_equal_approx(target.poison_dps, 24.0), "Poison remains active before expiry")
	target._process(0.8)
	suite.check(is_equal_approx(target.poison_timer, 0.0) and is_equal_approx(target.poison_dps, 0.0), "Poison clears DPS when expired")
	target.apply_poison(6.0, 1.0, "rune", "Эйваз")
	suite.check(is_equal_approx(target.poison_dps, 6.0), "Weaker poison can be applied after stronger poison expires")

	target.apply_slow(0.5, 2.0)
	target.apply_mark(2.0, 1.25)
	target.stun_timer = 0.5
	target._process(1.0)
	suite.check(is_equal_approx(target.stun_timer, 0.0), "Stun expires")
	suite.check(is_equal_approx(target.slow_timer, 1.0) and is_equal_approx(target.mark_timer, 1.0), "Slow and mark timers advance while stunned")
	target._process(1.0)
	suite.check(is_equal_approx(target.slow_factor, 1.0) and is_equal_approx(target.mark_factor, 1.0), "Slow and mark reset after expiry")
	f.root.free()
