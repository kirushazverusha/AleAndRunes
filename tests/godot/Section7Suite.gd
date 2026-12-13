extends Node

# Scene entry point for Godot MCP, which cannot pass user arguments.
const PREVIEW := "res://tests/godot/Section7Preview.tscn"
var failed := false

func _ready() -> void:
	get_window().mode = Window.MODE_MINIMIZED
	await _run("tests", ["--headless", "res://tests/godot/TestRunner.tscn", "--", "--test"])
	for size in ["1920x1080", "1280x720"]:
		await _run(size, ["--windowed", "--resolution", size, "--fixed-fps", "60", PREVIEW, "--", "--test"])
	var host := _launch("host", ["--headless", PREVIEW, "--", "--test", "--loopback-host"])
	await _run("client", ["--headless", PREVIEW, "--", "--test", "--loopback-client"])
	await _check("host", host)
	print("Section7Suite: ", "FAIL" if failed else "PASS")
	get_tree().quit(1 if failed else 0)

func _launch(tag: String, args: Array) -> int:
	var options := ["--path", ProjectSettings.globalize_path("res://"),
		"--log-file", ProjectSettings.globalize_path("res://.godot/suite7-%s.log" % tag)]
	return OS.create_process(OS.get_executable_path(), options + args)

func _run(tag: String, args: Array) -> void:
	await _check(tag, _launch(tag, args))

func _check(tag: String, pid: int) -> void:
	var deadline := Time.get_ticks_msec() + 60000
	while pid > 0 and OS.is_process_running(pid):
		if Time.get_ticks_msec() >= deadline:
			OS.kill(pid)
			failed = true
			push_error("Timeout: " + tag)
			return
		await get_tree().create_timer(0.1).timeout
	var log_path := "res://.godot/suite7-%s.log" % tag
	var log_text := FileAccess.get_file_as_string(log_path) if FileAccess.file_exists(log_path) else ""
	if pid <= 0 or OS.get_process_exit_code(pid) != 0 or log_text.contains("ERROR:") or log_text.is_empty():
		failed = true
		push_error("%s failed: %s" % [tag, log_text.right(1200)])
	else:
		print(tag, ": PASS")
