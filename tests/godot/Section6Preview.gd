extends Node

const BATTLE_SCENE := preload("res://scenes/battle/Battle.tscn")
const PATRON_FX := preload("res://scripts/ui/PatronFx.gd")
const BOSS_FX := preload("res://scripts/ui/BossFx.gd")
var failures: Array[String] = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not OS.get_cmdline_user_args().has("--test"):
		_fail("Section6Preview requires --test")
		_finish()
		return
	SaveManager.data = SaveManager.make_empty_save()
	MatchState.reset_for_new_run()
	AudioManager.enabled = false
	var battle := BATTLE_SCENE.instantiate()
	add_child(battle)
	await get_tree().process_frame
	_test_tavern(battle.navigation)
	MatchState.tavern_hp = 25
	battle.navigation.update_tavern()
	await _capture(battle, "section6-tavern-damaged")
	MatchState.tavern_hp = 100
	battle.navigation.update_tavern()
	_test_patron_fx(battle)
	var visible_fx = battle.get_node("FieldContainer/FxLayer/PatronFx")
	visible_fx.set_patron("thor")
	visible_fx.record_thor_hit(Vector2(650, 380))
	visible_fx.record_loki_crit(Vector2(760, 420))
	visible_fx.record_freya_heal(battle.navigation.porch, 5)
	await _capture(battle, "section6-patrons")
	_test_snapshot_compatibility(battle)
	await _test_boss_intro(battle)
	await _capture(battle, "section6-active")
	battle.queue_free()
	_finish()

func _test_tavern(nav: Node) -> void:
	MatchState.max_tavern_hp = 100
	for pair in [[100, 0], [75, 1], [50, 2], [25, 3], [0, 4], [100, 0]]:
		MatchState.tavern_hp = pair[0]
		nav.update_tavern()
		if nav.stage != pair[1] or nav.clearing.visible != (pair[1] > 0) or nav.tavern.visible != (pair[1] > 0):
			_fail("tavern stage %d expected %d" % [pair[0], pair[1]])

func _test_patron_fx(battle: Node) -> void:
	var fx := PATRON_FX.new()
	battle.fx_layer.add_child(fx)
	fx.set_patron("thor")
	seed(12345)
	var expected := randi()
	seed(12345)
	for i in range(20):
		fx.record_thor_hit(Vector2(100 + i, 100))
	if fx.effects.size() != 16 or randi() != expected:
		_fail("patron effects are not capped or changed RNG")
	fx.set_patron("loki")
	fx.record_loki_crit(Vector2(200, 200))
	fx.set_patron("freya")
	fx.record_freya_heal(Vector2(300, 300), 5)
	if fx.snapshot().size() != 16:
		_fail("patron snapshot limit is not 16")
	fx.queue_free()

func _test_snapshot_compatibility(battle: Node) -> void:
	var snapshot := FieldSnapshot.capture(battle)
	if not snapshot.has("patron_view") or snapshot.patron_view.effects.size() > 16:
		_fail("snapshot lacks bounded patron_view")
	var fx := battle.get_node("FieldContainer/FxLayer/PatronFx")
	fx.apply_snapshot(snapshot.patron_view.effects)
	var event_count: int = fx.effects.size()
	fx.apply_snapshot(snapshot.patron_view.effects)
	if fx.effects.size() != event_count:
		_fail("repeated patron snapshot duplicated effects")
	var old := snapshot.duplicate(true)
	old.erase("patron_view")
	fx.set_patron("thor")
	fx.apply_snapshot(old.get("patron_view", {}).get("effects", []))
	if fx.patron_id != "thor" or not fx.effects.is_empty():
		_fail("snapshot without patron_view changed local patron state")

func _test_boss_intro(battle: Node) -> void:
	for boss_key in ["hel", "dragon", "aegir"]:
		BOSS_FX.show_intro(battle, boss_key)
		var banner := battle.get_node_or_null("BossIntro")
		if banner == null:
			_fail("boss intro banner missing: %s" % boss_key)
		await get_tree().process_frame
		if battle.get_node_or_null("BossIntroDim") == null:
			_fail("boss intro dim layer missing: %s" % boss_key)
		await get_tree().create_timer(0.25, true, false, true).timeout
		await _capture(battle, "section6-boss-%s" % boss_key)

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
		print("Section6Preview: PASS; FINAL_MARKER=SECTION6_PREVIEW_DONE")
		get_tree().quit(0)
	else:
		print("Section6Preview: FAILURES=%s" % failures)
		get_tree().quit(1)
