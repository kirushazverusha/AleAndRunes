# ============================================================
#  NETWORK.PY — сетевой слой на asyncio (UPnP + Reconnect + Heartbeat)
#  Расположение: game/core/network.py
# ============================================================

import asyncio
import json
import queue
import socket
import struct
import threading
import time

DEFAULT_PORT = 25565
DISCOVERY_PORT = 25566


class NetworkManager:
    """Асинхронный сетевой менеджер для режима Хост-Клиент."""

    def __init__(self):
        self.role = None                 # "host" | "client" | None
        self.connected = False
        self.reconnecting = False
        self.reconnect_attempt = 0
        self.error = ""
        self.upnp_status = "Порт: стандартный (25565)"
        self.inbox = queue.Queue()

        self.host_lobby_info = {"name": "Лобби Игрока 1", "mode": "coop", "port": DEFAULT_PORT}
        self.discovered_lobbies = {}     # ip -> dict

        self._loop = None
        self._thread = None
        self._writer = None
        self._server = None
        self._stop_event = threading.Event()
        self._target_host = ""
        self._target_port = DEFAULT_PORT
        self._upnp_obj = None
        self._upnp_mapped_port = None

    def _ensure_loop(self):
        """Запускает фоновый поток с циклом событий asyncio."""
        if self._loop is not None and self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        ready = threading.Event()

        def _run():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._loop = loop
            ready.set()
            try:
                loop.run_forever()
            finally:
                try:
                    loop.close()
                except Exception:
                    pass

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()
        ready.wait(timeout=2.0)

    def _upnp_soap_request(self, control_url, service_type, action, body_xml):
        import urllib.request
        envelope = (
            '<?xml version="1.0"?>'
            '<s:Envelope xmlns:s="http://xmlsoap.org" '
            's:encodingStyle="http://xmlsoap.org">'
            f'<s:Body><u:{action} xmlns:u="{service_type}">{body_xml}</u:{action}></s:Body>'
            '</s:Envelope>'
        ).encode("utf-8")
        req = urllib.request.Request(
            control_url,
            data=envelope,
            headers={
                "Content-Type": 'text/xml; charset="utf-8"',
                "SOAPAction": f'"{service_type}#{action}"',
            },
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            return resp.read().decode("utf-8", errors="ignore")

    def _setup_upnp(self, port):
        """Открывает TCP-порт на роутере через UPnP на чистом Python (SSDP + SOAP)."""
        import re
        import urllib.parse
        import urllib.request

        ssdp_msg = (
            "M-SEARCH * HTTP/1.1\r\n"
            "HOST: 239.255.255.250:1900\r\n"
            'MAN: "ssdp:discover"\r\n'
            "MX: 2\r\n"
            "ST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n"
        ).encode("utf-8")

        try:
            udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp.settimeout(2.0)
            udp.sendto(ssdp_msg, ("239.255.255.250", 1900))
            data, _ = udp.recvfrom(4096)
            udp.close()

            loc_match = re.search(r"LOCATION:\s*(.+)", data.decode("utf-8", errors="ignore"), re.IGNORECASE)
            if not loc_match:
                raise RuntimeError("No LOCATION")
            desc_url = loc_match.group(1).strip()

            with urllib.request.urlopen(desc_url, timeout=2.5) as resp:
                xml_text = resp.read().decode("utf-8", errors="ignore")

            srv_match = re.search(
                r"<serviceType>\s*(urn:schemas-upnp-org:service:WAN(?:IP|PPP)Connection:\d+)\s*</serviceType>.*?"
                r"<controlURL>\s*([^<]+)\s*</controlURL>",
                xml_text,
                re.DOTALL | re.IGNORECASE,
            )
            if not srv_match:
                raise RuntimeError("No WANConnection service")

            service_type = srv_match.group(1).strip()
            control_url = urllib.parse.urljoin(desc_url, srv_match.group(2).strip())
            lan_ip = self.get_local_ip()

            body = (
                f"<NewRemoteHost></NewRemoteHost>"
                f"<NewExternalPort>{port}</NewExternalPort>"
                f"<NewProtocol>TCP</NewProtocol>"
                f"<NewInternalPort>{port}</NewInternalPort>"
                f"<NewInternalClient>{lan_ip}</NewInternalClient>"
                f"<NewEnabled>1</NewEnabled>"
                f"<NewPortMappingDescription>AleAndRunes</NewPortMappingDescription>"
                f"<NewLeaseDuration>0</NewLeaseDuration>"
            )
            self._upnp_soap_request(control_url, service_type, "AddPortMapping", body)
            self._upnp_obj = (control_url, service_type)
            self._upnp_mapped_port = port
            self.upnp_status = f"UPnP: порт {port} открыт автоматически"
            return
        except Exception:
            self.upnp_status = f"UPnP недоступен (нужен ручной проброс {port} или VPN)"

    def _cleanup_upnp(self):
        if self._upnp_obj and self._upnp_mapped_port:
            control_url, service_type = self._upnp_obj
            body = (
                f"<NewRemoteHost></NewRemoteHost>"
                f"<NewExternalPort>{self._upnp_mapped_port}</NewExternalPort>"
                f"<NewProtocol>TCP</NewProtocol>"
            )
            try:
                self._upnp_soap_request(control_url, service_type, "DeletePortMapping", body)
            except Exception:
                pass
        self._upnp_obj = None
        self._upnp_mapped_port = None
    def start_host(self, port=DEFAULT_PORT, lobby_name="Лобби Игрока 1", mp_mode="coop"):
        """Запускает TCP-сервер, UPnP-проброс и UDP-маяк обнаружения."""
        self.close()
        self.role = "host"
        self.host_lobby_info = {"name": lobby_name, "mode": mp_mode, "port": port}
        self._ensure_loop()

        # UPnP делаем в фоне, чтобы интерфейс не фризил при нажатии кнопки
        threading.Thread(target=self._setup_upnp, args=(port,), daemon=True).start()
        threading.Thread(target=self._discovery_responder_loop, daemon=True).start()

        fut = asyncio.run_coroutine_threadsafe(self._async_start_server(port), self._loop)
        try:
            ok, err = fut.result(timeout=3.0)
            if not ok:
                self.error = err
                self.close()
                return False
            return True
        except Exception as e:
            self.error = f"Ошибка запуска сервера: {e}"
            self.close()
            return False

    async def _async_start_server(self, port):
        try:
            self._server = await asyncio.start_server(self._handle_client_conn, "0.0.0.0", port)
            return True, ""
        except OSError as e:
            return False, f"Не удалось занять порт {port}: {e}"
    def connect_client(self, host_ip, port=DEFAULT_PORT):
        """Подключается к Хосту (поддерживает 'IP' и 'IP:ПОРТ')."""
        self.close()
        self.role = "client"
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

        self._target_host = target_ip
        self._target_port = target_port
        self._ensure_loop()

        fut = asyncio.run_coroutine_threadsafe(
            self._async_connect(target_ip, target_port, is_reconnect=False), self._loop
        )
        try:
            ok, err = fut.result(timeout=6.5)
            if not ok:
                self.error = err
                self.close()
                return False
            return True
        except Exception as e:
            self.error = f"Таймаут подключения к {target_ip}:{target_port} ({e})"
            self.close()
            return False

    async def _async_connect(self, ip, port, is_reconnect=False):
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, port), timeout=5.0)
            self._writer = writer
            self.connected = True
            self.reconnecting = False
            self.reconnect_attempt = 0
            if is_reconnect:
                self.inbox.put({"type": "system", "event": "peer_reconnected"})
            asyncio.create_task(self._read_loop(reader, writer))
            asyncio.create_task(self._heartbeat_loop(writer))
            return True, ""
        except Exception as e:
            return False, f"Не удалось подключиться к {ip}:{port} ({e})"

    async def _handle_client_conn(self, reader, writer):
        # Если уже есть активный клиент — отклоняем лишнего
        if self.connected and self._writer is not None:
            writer.close()
            return
        self._writer = writer
        self.connected = True
        self.reconnecting = False
        addr = writer.get_extra_info("peername")
        ip_str = addr[0] if addr else "unknown"
        self.inbox.put({"type": "system", "event": "peer_connected", "addr": ip_str})
        asyncio.create_task(self._read_loop(reader, writer))
        asyncio.create_task(self._heartbeat_loop(writer))

    async def _heartbeat_loop(self, writer):
        """Каждые 2 секунды шлёт ping для мгновенного обнаружения обрыва сети."""
        while not self._stop_event.is_set() and self.connected and self._writer is writer:
            await asyncio.sleep(2.0)
            if not self.connected or self._writer is not writer:
                break
            await self._async_send(writer, {"type": "ping"})

    async def _read_loop(self, reader, writer):
        try:
            while not self._stop_event.is_set():
                header = await reader.readexactly(4)
                msg_len = struct.unpack("!I", header)[0]
                if msg_len > 2_000_000:
                    break
                body = await reader.readexactly(msg_len)
                data = json.loads(body.decode("utf-8"))
                if data.get("type") == "ping":
                    await self._async_send(writer, {"type": "pong"})
                    continue
                if data.get("type") == "pong":
                    continue
                self.inbox.put(data)
        except Exception:
            pass
        finally:
            if self._writer is writer:
                self.connected = False
                self._writer = None
                try:
                    writer.close()
                except Exception:
                    pass
                if not self._stop_event.is_set():
                    self.inbox.put({"type": "system", "event": "peer_disconnected"})
                    if self.role == "client" and self._target_host:
                        asyncio.create_task(self._reconnect_loop())

    async def _reconnect_loop(self):
        """Фоновые попытки Клиента переподключиться при обрыве связи (до 60 сек)."""
        if self.reconnecting:
            return
        self.reconnecting = True
        self.reconnect_attempt = 0
        for attempt in range(1, 31):
            if self._stop_event.is_set() or self.connected or self.role != "client":
                break
            self.reconnect_attempt = attempt
            self.inbox.put({"type": "system", "event": "peer_reconnecting", "attempt": attempt})
            ok, _ = await self._async_connect(self._target_host, self._target_port, is_reconnect=True)
            if ok:
                return
            await asyncio.sleep(2.0)
        self.reconnecting = False

    async def _async_send(self, writer, payload):
        if writer is None:
            return
        try:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            writer.write(struct.pack("!I", len(raw)) + raw)
            await writer.drain()
        except Exception:
            pass

    def send(self, payload: dict):
        """Потокобезопасная отправка JSON-словаря из основного цикла Pygame."""
        if not self.connected or self._writer is None or self._loop is None:
            return False
        asyncio.run_coroutine_threadsafe(self._async_send(self._writer, payload), self._loop)
        return True

    def poll_messages(self):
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
        self.reconnecting = False
        self._cleanup_upnp()
        loop = self._loop
        writer = self._writer
        server = self._server
        self._writer = None
        self._server = None
        self._loop = None
        self.role = None
        if loop and loop.is_running():
            async def _async_shutdown():
                if writer:
                    try:
                        writer.close()
                        await writer.wait_closed()
                    except Exception:
                        pass
                if server:
                    try:
                        server.close()
                        await server.wait_closed()
                    except Exception:
                        pass
                for task in asyncio.all_tasks(loop):
                    if task is not asyncio.current_task(loop):
                        task.cancel()
                await asyncio.sleep(0)
                loop.stop()

            try:
                asyncio.run_coroutine_threadsafe(_async_shutdown(), loop)
            except RuntimeError:
                pass

    def _discovery_responder_loop(self):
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
        def _worker():
            udp = None
            try:
                udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                udp.settimeout(0.8)
                udp.sendto(b"ALE_RUNES_DISCOVER", ("255.255.255.255", DISCOVERY_PORT))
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
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"
