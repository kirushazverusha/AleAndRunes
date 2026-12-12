extends Node

const SOUNDS_DIR := "res://assets/sounds/"
const MUSIC_DIR := "res://assets/music/"

const RUNE_VOICES := {
	"Уруз": "uruz", "Иса": "isa", "Эйваз": "eihwaz",
	"Совело": "sowilo", "Альгиз": "algiz",
}
const SILENT_RECIPES := ["gungnir", "svartalf_twilight", "nidhogg_eye", "ragnarok"]

var enabled: bool = true
var sfx_volume: float = 0.8
var music_volume: float = 0.5

var _sound_cache: Dictionary = {}
var _last_played_ms: Dictionary = {}
var _sfx_players: Array[AudioStreamPlayer] = []
var _music_a: AudioStreamPlayer
var _music_b: AudioStreamPlayer
var _active_music_a: bool = true
var _current_scene: String = ""
var _battle_idx: int = 0
var _music_tween: Tween

func _ready() -> void:
	sfx_volume = SaveManager.data["settings"].get("sfx_volume", 0.8)
	music_volume = SaveManager.data["settings"].get("music_volume", 0.5)

	for i in range(16):
		var p := AudioStreamPlayer.new()
		add_child(p)
		_sfx_players.append(p)

	_music_a = AudioStreamPlayer.new()
	_music_b = AudioStreamPlayer.new()
	add_child(_music_a)
	add_child(_music_b)
	_music_a.finished.connect(func():
		if _music_a.stream != null and not _active_music_a:
			_music_a.play()
	)
	_music_b.finished.connect(func():
		if _music_b.stream != null and _active_music_a:
			_music_b.play()
	)

func play_sfx(sound_name: String, cooldown_ms: int = 100, base_gain: float = 0.5) -> void:
	if not enabled:
		return
	var now := Time.get_ticks_msec()
	if now - _last_played_ms.get(sound_name, -9999) < cooldown_ms:
		return

	var stream := _get_stream(SOUNDS_DIR + sound_name + ".wav")
	if stream == null:
		return

	for p in _sfx_players:
		if not p.playing:
			p.stream = stream
			p.volume_db = linear_to_db(clampf(base_gain * sfx_volume, 0.0001, 1.0))
			p.play()
			_last_played_ms[sound_name] = now
			return

func play_attack(source_type: String, source_key: String) -> void:
	if source_type == "recipe" and source_key in SILENT_RECIPES:
		return
	var voice: String = RUNE_VOICES.get(source_key, source_key) if source_type == "rune" else source_key
	play_sfx("attack_" + voice, 130, 0.4)

func play_impact(source_type: String, source_key: String) -> void:
	if source_type == "recipe" and source_key in SILENT_RECIPES:
		return
	var voice: String = RUNE_VOICES.get(source_key, source_key) if source_type == "rune" else source_key
	play_sfx("impact_" + voice, 100, 0.42)

func play_music(scene: String) -> void:
	if not enabled:
		_music_a.stop()
		_music_b.stop()
		_current_scene = ""
		return
	if scene == _current_scene and (_music_a.playing or _music_b.playing):
		return
	_current_scene = scene

	var track := "menu_theme"
	if scene == "boss":
		track = "boss_theme"
	elif scene == "battle":
		var tracks := ["battle_theme", "battle_theme_2", "battle_theme_3"]
		track = tracks[_battle_idx % tracks.size()]
		_battle_idx += 1

	var stream := _get_stream(MUSIC_DIR + track + ".wav")
	if stream == null:
		return

	var incoming := _music_a if _active_music_a else _music_b
	var outgoing := _music_b if _active_music_a else _music_a
	_active_music_a = not _active_music_a

	incoming.stream = stream
	incoming.volume_db = -40.0
	incoming.play()

	var target_db := linear_to_db(clampf(music_volume, 0.0001, 1.0))
	if _music_tween != null and _music_tween.is_valid():
		_music_tween.kill()
	var tw := create_tween().set_parallel(true)
	_music_tween = tw
	tw.tween_property(incoming, "volume_db", target_db, 2.0)
	if outgoing.playing:
		tw.tween_property(outgoing, "volume_db", -40.0, 2.0)
		tw.chain().tween_callback(outgoing.stop)

func set_music_volume(value: float) -> void:
	music_volume = clampf(value, 0.0, 1.0)
	if _music_tween != null and _music_tween.is_valid():
		_music_tween.kill()
	var current := _music_b if _active_music_a else _music_a
	var previous := _music_a if _active_music_a else _music_b
	if previous != null:
		previous.stop()
	if current != null:
		current.volume_db = linear_to_db(maxf(0.0001, music_volume))

func _get_stream(path: String) -> AudioStream:
	if _sound_cache.has(path):
		return _sound_cache[path]
	if not ResourceLoader.exists(path):
		_sound_cache[path] = null
		return null
	var res := load(path) as AudioStream
	_sound_cache[path] = res
	return res
