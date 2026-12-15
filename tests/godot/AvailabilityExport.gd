extends Node

func _ready() -> void:
	call_deferred("_export")

func _export() -> void:
	if not "--test" in OS.get_cmdline_user_args():
		get_tree().quit(2)
		return
	var hands := {}
	var save = get_tree().root.get_node("SaveManager")
	for run_seed in range(5):
		var sequence: Array = []
		for wave in range(1,26):
			seed(100000+run_seed*100+wave)
			sequence.append(RuneManager.generate_hand(maxi(1,wave-1),0,0,save.get_unlocked_runes_list()))
		hands[str(run_seed)] = sequence
	var file := FileAccess.open("res://docs/research/available-hands.json",FileAccess.WRITE)
	file.store_string(JSON.stringify({"hands":hands},"\t"))
	get_tree().quit()
