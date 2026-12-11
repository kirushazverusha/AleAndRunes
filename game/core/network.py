# ============================================================
#  NETWORK.PY — сетевой слой Хост / Клиент (TCP + JSON)
#  Расположение: game/core/network.py
# ============================================================

import json
import queue
import socket
import struct
import threading

DEFAULT_PORT = 25565
DISCOVERY_PORT = 25566

class NetworkManager:
    """Асинхронный сетевой менеджер для режима Хост-Клиент."""

    def __init__(self):
        self.role = None          # "host" | "client" | None
        self.sock = None
        self.client_conn = None
        self.connected = False
        self.error = ""
        self.inbox = queue.Queue()
        self._stop_event = threading.Event()
        self.host_lobby_info = {"name": "Лобби Игрока 1", "mode": "coop", "port": DEFAULT_PORT}
        self.discovered_lobbies = {}   # ip -> {"name": ..., "mode": ..., "ip": ..., "port": ..., "last_seen": ...}

    def start_host(self, port=DEFAULT_PORT, lobby_name="Лобби Игрока 1", mp_mode="coop"):
        """Запускает TCP-сервер игры и UDP-маяк обнаружения лобби."""
        self.close()
        self.role = "host"
        self.host_lobby_info = {"name": lobby_name, "mode": mp_mode, "port": port}
        self._stop_event.clear()
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind(("0.0.0.0", port))
            self.sock.listen(1)
            self.sock.settimeout(1.0)
            threading.Thread(target=self._accept_loop, daemon=True).start()
            threading.Thread(target=self._discovery_responder_loop, daemon=True).start()
            return True
        except OSError as e:
            self.error = f"Не удалось создать сервер: {e}"
            self.close()
            return False

    def connect_client(self, host_ip, port=DEFAULT_PORT):
        """Подключается к Хосту через интернет (поддерживает формат 'IP' или 'IP:ПОРТ')."""
        self.close()
        self.role = "client"
        self._stop_event.clear()
        raw = host_ip.strip()
        target_ip = raw
        target_port = port
        if ":" in raw:
            parts = raw.split(":", 1)
            target_ip = parts[0].strip()
            try:
                target_port = int(parts[1].strip())
            except ValueError:
                target_port = port

        try:
            conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            conn.settimeout(6.0)
            conn.connect((target_ip, target_port))
            conn.settimeout(None)
            self.client_conn = conn
            self.connected = True
            threading.Thread(target=self._recv_loop, args=(conn,), daemon=True).start()
            return True
        except OSError as e:
            self.error = f"Не удалось подключиться к {target_ip}:{target_port} ({e})"
            self.close()
            return False

    def _accept_loop(self):
        while not self._stop_event.is_set():
            try:
                conn, addr = self.sock.accept()
                conn.settimeout(None)
                self.client_conn = conn
                self.connected = True
                self.inbox.put({"type": "system", "event": "peer_connected", "addr": addr[0]})
                threading.Thread(target=self._recv_loop, args=(conn,), daemon=True).start()
                break
            except socket.timeout:
                continue
            except OSError:
                break

    def _recv_loop(self, conn):
        try:
            while not self._stop_event.is_set():
                header = self._recv_exact(conn, 4)
                if not header:
                    break
                msg_len = struct.unpack("!I", header)[0]
                if msg_len > 2_000_000:
                    break
                body = self._recv_exact(conn, msg_len)
                if not body:
                    break
                data = json.loads(body.decode("utf-8"))
                self.inbox.put(data)
        except (OSError, json.JSONDecodeError):
            pass
        finally:
            self.connected = False
            self.inbox.put({"type": "system", "event": "peer_disconnected"})

    @staticmethod
    def _recv_exact(conn, size):
        buf = bytearray()
        while len(buf) < size:
            chunk = conn.recv(size - len(buf))
            if not chunk:
                return None
            buf.extend(chunk)
        return bytes(buf)

    def send(self, payload: dict):
        """Отправляет словарь по сети (безопасно вызывать из главного потока)."""
        if not self.connected or self.client_conn is None:
            return False
        try:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            packet = struct.pack("!I", len(raw)) + raw
            self.client_conn.sendall(packet)
            return True
        except OSError:
            self.connected = False
            return False

    def poll_messages(self):
        """Забирает все накопившиеся входящие сообщения за текущий кадр."""
        msgs = []
        while not self.inbox.empty():
            try:
                msgs.append(self.inbox.get_nowait())
            except queue.Empty:
                break
        return msgs

    def close(self):
        self._stop_event.set()
        self.connected = False
        for s in (self.client_conn, self.sock):
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
        self.client_conn = None
        self.sock = None
        self.role = None

    _cached_ip = None
    _ip_fetching = False

    @classmethod
    def _fetch_ip_worker(cls):
        try:
            import urllib.request
            with urllib.request.urlopen("https://api.ipify.org", timeout=3.0) as resp:
                ip = resp.read().decode("utf-8").strip()
                socket.inet_aton(ip)  # Проверяем, что пришёл строго IPv4, а не HTML
                cls._cached_ip = ip
                return
        except Exception:
            pass
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                cls._cached_ip = s.getsockname()[0]
        except OSError:
            cls._cached_ip = "127.0.0.1"
    def _discovery_responder_loop(self):
        """Отвечает на широковещательные запросы поиска лобби (для LAN и Radmin VPN)."""
        udp = None
        try:
            udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            udp.bind(("0.0.0.0", DISCOVERY_PORT))
            udp.settimeout(1.0)
            while not self._stop_event.is_set() and not self.connected:
                try:
                    data, addr = udp.recvfrom(512)
                    if data == b"ALE_RUNES_DISCOVER":
                        reply = json.dumps({
                            "type": "lobby_beacon",
                            "name": self.host_lobby_info.get("name", "Лобби"),
                            "mode": self.host_lobby_info.get("mode", "coop"),
                            "port": self.host_lobby_info.get("port", DEFAULT_PORT),
                        }, ensure_ascii=False).encode("utf-8")
                        udp.sendto(reply, addr)
                except socket.timeout:
                    continue
                except OSError:
                    break
        except OSError:
            pass
        finally:
            if udp:
                try:
                    udp.close()
                except OSError:
                    pass

    def scan_lobbies(self):
        """Отправляет UDP-запрос поиска открытых лобби в локальной / VPN сети."""
        def _worker():
            udp = None
            try:
                udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                udp.settimeout(0.8)
                udp.sendto(b"ALE_RUNES_DISCOVER", ("255.255.255.255", DISCOVERY_PORT))
                import time
                deadline = time.time() + 1.2
                while time.time() < deadline:
                    try:
                        data, addr = udp.recvfrom(1024)
                        info = json.loads(data.decode("utf-8"))
                        if info.get("type") == "lobby_beacon":
                            ip = addr[0]
                            self.discovered_lobbies[ip] = {
                                "name": info.get("name", f"Лобби ({ip})"),
                                "mode": info.get("mode", "coop"),
                                "ip": ip,
                                "port": info.get("port", DEFAULT_PORT),
                                "source": "Сеть / VPN",
                            }
                    except socket.timeout:
                        break
                    except (OSError, json.JSONDecodeError):
                        break
            except OSError:
                pass
            finally:
                if udp:
                    try:
                        udp.close()
                    except OSError:
                        pass

        threading.Thread(target=_worker, daemon=True).start()

    @staticmethod
    def get_local_ip():
        """Мгновенно возвращает IPv4 компьютера (локальный или Radmin VPN) без внешних HTTP-запросов."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"

