extends Node

signal lobby_updated(status_text: String, peer_connected: bool)
signal lobbies_discovered(list: Array[Dictionary])
signal game_started(mp_mode: String)
signal command_received(cmd: Dictionary)
signal state_sync_received(payload: Dictionary)

const DEFAULT_PORT: int = 25565
const DISCOVERY_PORT: int = 25566

var is_mp: bool = false
var is_host: bool = false
var mp_mode: String = "coop"          # "coop" | "versus"
var peer_connected: bool = false
var status_text: String = ""

var _udp_server := UDPServer.new()
var _udp_broadcaster := PacketPeerUDP.new()
var _broadcast_timer: float = 0.0
var _discovered: Dictionary = {}      # ip -> Dictionary
var _host_port: int = DEFAULT_PORT

func _ready() -> void:
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected_to_server)
	multiplayer.connection_failed.connect(_on_connection_failed)
	multiplayer.server_disconnected.connect(_on_server_disconnected)

func start_host(selected_mode: String, port: int = DEFAULT_PORT) -> bool:
	disconnect_net()
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_server(port, 1)
	if err != OK:
		status_text = "Ошибка запуска сервера (порт %d занят)" % port
		emit_signal("lobby_updated", status_text, false)
		return false

	multiplayer.multiplayer_peer = peer
	is_mp = true
	is_host = true
	mp_mode = selected_mode
	_host_port = port
	peer_connected = false
	status_text = "Лобби открыто (порт %d). Ожидание второго игрока..." % port

	_udp_broadcaster.set_broadcast_enabled(true)
	_udp_broadcaster.set_dest_address("255.255.255.255", DISCOVERY_PORT)
	emit_signal("lobby_updated", status_text, false)
	return true

func join_server(ip_str: String, port: int = DEFAULT_PORT) -> bool:
	disconnect_net()
	var clean_ip := ip_str.strip_edges()
	if ":" in clean_ip:
		var parts := clean_ip.split(":")
		clean_ip = parts[0]
		port = int(parts[1])

	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(clean_ip, port)
	if err != OK:
		status_text = "Не удалось подключиться к %s:%d" % [clean_ip, port]
		emit_signal("lobby_updated", status_text, false)
		return false

	multiplayer.multiplayer_peer = peer
	is_mp = true
	is_host = false
	peer_connected = false
	status_text = "Подключение к %s:%d..." % [clean_ip, port]
	emit_signal("lobby_updated", status_text, false)
	return true

func disconnect_net() -> void:
	if multiplayer.multiplayer_peer != null:
		multiplayer.multiplayer_peer.close()
		multiplayer.multiplayer_peer = null
	_udp_server.stop()
	is_mp = false
	is_host = false
	peer_connected = false
	status_text = ""

func start_discovery() -> void:
	_discovered.clear()
	_udp_server.stop()
	_udp_server.listen(DISCOVERY_PORT)

func stop_discovery() -> void:
	_udp_server.stop()
	_discovered.clear()

func _process(delta: float) -> void:
	if is_mp and is_host and not peer_connected:
		_broadcast_timer -= delta
		if _broadcast_timer <= 0.0:
			_broadcast_timer = 1.5
			var msg := JSON.stringify({"game": "AleAndRunes", "mode": mp_mode, "port": _host_port})
			_udp_broadcaster.put_packet(msg.to_utf8_buffer())

	if _udp_server.is_listening():
		_udp_server.poll()
		if _udp_server.is_connection_available():
			var pkt := _udp_server.take_connection()
			var raw := pkt.get_packet().get_string_from_utf8()
			var parsed = JSON.parse_string(raw)
			if typeof(parsed) == TYPE_DICTIONARY and parsed.get("game") == "AleAndRunes":
				var sender_ip := pkt.get_packet_ip()
				_discovered[sender_ip] = {
					"ip": sender_ip,
					"port": int(parsed.get("port", DEFAULT_PORT)),
					"mode": str(parsed.get("mode", "coop")),
					"time": Time.get_ticks_msec(),
				}
				var list: Array[Dictionary] = []
				for v in _discovered.values():
					list.append(v)
				emit_signal("lobbies_discovered", list)

func get_local_ip() -> String:
	for addr in IP.get_local_addresses():
		if "." in addr and not addr.begins_with("127.") and not addr.begins_with("169.254."):
			return addr
	return "127.0.0.1"

func _on_peer_connected(_id: int) -> void:
	peer_connected = true
	if is_host:
		status_text = "Игрок 2 подключился! Можно начинать игру."
		_rpc_sync_lobby_mode.rpc(mp_mode)
	emit_signal("lobby_updated", status_text, true)

func _on_peer_disconnected(_id: int) -> void:
	peer_connected = false
	status_text = "Соперник отключился!"
	emit_signal("lobby_updated", status_text, false)

func _on_connected_to_server() -> void:
	peer_connected = true
	status_text = "Подключено к Хосту! Ожидание запуска матча..."
	emit_signal("lobby_updated", status_text, true)

func _on_connection_failed() -> void:
	disconnect_net()
	status_text = "Ошибка подключения: сервер недоступен"
	emit_signal("lobby_updated", status_text, false)

func _on_server_disconnected() -> void:
	disconnect_net()
	status_text = "Хост закрыл лобби"
	emit_signal("lobby_updated", status_text, false)

@rpc("authority", "reliable")
func _rpc_sync_lobby_mode(mode_name: String) -> void:
	mp_mode = mode_name

func host_launch_match() -> void:
	if is_host and peer_connected:
		_rpc_start_match.rpc(mp_mode)

@rpc("authority", "call_local", "reliable")
func _rpc_start_match(mode_name: String) -> void:
	mp_mode = mode_name
	emit_signal("game_started", mode_name)

func is_coop_client() -> bool:
	return is_mp and mp_mode == "coop" and not is_host

func send_command(cmd: Dictionary) -> void:
	if is_mp:
		_rpc_receive_command.rpc(cmd)

@rpc("any_peer", "reliable")
func _rpc_receive_command(cmd: Dictionary) -> void:
	emit_signal("command_received", cmd)

func send_state_sync(payload: Dictionary) -> void:
	if is_mp:
		_rpc_receive_state.rpc(payload)

@rpc("any_peer", "unreliable_ordered")
func _rpc_receive_state(payload: Dictionary) -> void:
	emit_signal("state_sync_received", payload)
