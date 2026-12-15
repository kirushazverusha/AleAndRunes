extends "res://scripts/battle/Battle.gd"

# Keep isolated wave trials from granting rewards, cards or writing run statistics.
func _on_wave_finished() -> void:
	MatchState.wave_in_progress = false

func _on_game_over(_won: bool) -> void:
	_is_game_over = true
	MatchState.wave_in_progress = false
