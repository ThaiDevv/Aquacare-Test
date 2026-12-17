"""Bộ kiểm thử tự động OOP-6 (task kiểm chứng OOP-16).

Kiểm thử độc lập bộ giả lập bo mạch (`tools/node-simulator/`) và cấu hình
Mosquitto ACL (`deploy/`) đối chiếu `contracts/asyncapi.yaml` cùng các yêu cầu
SRS: COM-001, COM-002, CON-MICRO-003, NFR-SEC-001 (TC-NFR-05), NFR-MAINT-002 (TC-NFR-15).

Cách chạy:
    AQUACARE_SRC=/path/to/aquacare-oosd python -m unittest discover -s tests/sprint-1/oop-16 -v
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import queue
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt
import yaml
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.properties import Properties

REPO_ROOT = Path(__file__).resolve().parents[3]
MQTT_HOST = "127.0.0.1"
MQTT_PORT = 1883

DEV_ACCOUNTS: dict[str, str] = {}

PHYSICAL_BOUNDS = {
    "PH": (0.0, 14.0),
    "TDS": (0.0, 2000.0),
    "TEMP": (0.0, 50.0),
    "LEVEL": (0.0, 100.0),
}

# Ghi lại chi tiết thực thi từng ca để runner xuất JSON/CSV/bằng chứng.
CASE_RECORDS: dict[str, dict[str, Any]] = {}


def detect_container_stack() -> tuple[str | None, list[str] | None, dict[str, str]]:
    """Phát hiện container runtime (docker hoặc podman) và công cụ compose khả dụng."""
    info: dict[str, str] = {}

    docker_bin = shutil.which("docker")
    podman_bin = shutil.which("podman")

    if docker_bin:
        ver = subprocess.run([docker_bin, "--version"], capture_output=True, text=True)
        if ver.returncode == 0:
            info["runtime"] = "docker"
            info["runtime_version"] = ver.stdout.strip()
            comp = subprocess.run([docker_bin, "compose", "version"], capture_output=True, text=True)
            if comp.returncode == 0:
                info["compose_cmd"] = "docker compose"
                info["compose_version"] = comp.stdout.strip()
                return docker_bin, [docker_bin, "compose"], info
            dc_bin = shutil.which("docker-compose")
            if dc_bin:
                dc_ver = subprocess.run([dc_bin, "--version"], capture_output=True, text=True)
                info["compose_cmd"] = "docker-compose"
                info["compose_version"] = dc_ver.stdout.strip()
                return docker_bin, [dc_bin], info

    if podman_bin:
        ver = subprocess.run([podman_bin, "--version"], capture_output=True, text=True)
        if ver.returncode == 0:
            info["runtime"] = "podman"
            info["runtime_version"] = ver.stdout.strip()
            # Ưu tiên podman-compose trong cùng venv (không resolve symlink python) hoặc PATH
            venv_pc = Path(sys.executable).parent / "podman-compose"
            pc_bin = str(venv_pc) if venv_pc.is_file() else shutil.which("podman-compose")
            if pc_bin:
                pc_ver = subprocess.run([pc_bin, "--version"], capture_output=True, text=True)
                info["compose_cmd"] = "podman-compose"
                info["compose_version"] = (pc_ver.stdout or pc_ver.stderr).strip().splitlines()[-1]
                return podman_bin, [pc_bin], info
            comp = subprocess.run([podman_bin, "compose", "version"], capture_output=True, text=True)
            if comp.returncode == 0:
                info["compose_cmd"] = "podman compose"
                info["compose_version"] = comp.stdout.strip()
                return podman_bin, [podman_bin, "compose"], info

    return None, None, info


def resolve_source_dir() -> Path:
    env_src = os.environ.get("AQUACARE_SRC")
    return Path(env_src).resolve() if env_src else REPO_ROOT


def wait_tcp(host: str, port: int, timeout: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.2)
    return False


def wait_tcp_closed(host: str, port: int, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                time.sleep(0.2)
        except OSError:
            return True
    return False


def get_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def iso_now() -> str:
    return datetime.now().astimezone().isoformat()


def load_dev_accounts_from_readme(readme_path: Path) -> dict[str, str]:
    """Đọc bảng tài khoản dev từ tools/node-simulator/README.md của bản nguồn (không hardcode mật khẩu trong repo test)."""
    accounts: dict[str, str] = {}
    text = readme_path.read_text(encoding="utf-8")
    for m in re.finditer(r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|$", text, flags=re.MULTILINE):
        user, cred = m.group(1).strip(), m.group(2).strip()
        if user in {"A1B2C3D4E5F6", "B1B2C3D4E5F6", "svc-iot-device"}:
            accounts[user] = cred
    return accounts


def load_simulator_module(sim_path: Path):
    spec = importlib.util.spec_from_file_location("oop06_simulator_under_test", sim_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class MqttCollector:
    """MQTT 5 subscriber/publisher tiện ích có đồng bộ hóa bằng threading.Event."""

    def __init__(
        self,
        client_id: str,
        username: str | None = None,
        password: str | None = None,
        clean_start: Any = True,
        session_expiry: int | None = None,
    ):
        self.client_id = client_id
        self.username = username
        self.password = password
        self.clean_start = clean_start
        self.session_expiry = session_expiry

        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            protocol=mqtt.MQTTv5,
        )
        if username is not None:
            self.client.username_pw_set(username, password)
        self.client.reconnect_delay_set(min_delay=1, max_delay=5)

        self.connected_event = threading.Event()
        self.connect_rc: Any = None
        self.sub_events: dict[int, tuple[threading.Event, list[Any]]] = {}
        self.pub_events: dict[int, tuple[threading.Event, Any]] = {}
        self._tracked_subs: list[tuple[str, int]] = []
        self.messages: list[dict[str, Any]] = []
        self._msg_queue: queue.Queue[dict[str, Any]] = queue.Queue()
        self._lock = threading.Lock()

        self.client.on_connect = self._on_connect
        self.client.on_subscribe = self._on_subscribe
        self.client.on_publish = self._on_publish
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        self.connect_rc = reason_code
        if not reason_code.is_failure:
            with self._lock:
                subs = list(self._tracked_subs)
            for topic, qos in subs:
                client.subscribe(topic, qos=qos)
        self.connected_event.set()

    def _on_subscribe(self, client, userdata, mid, reason_code_list, properties):
        with self._lock:
            entry = self.sub_events.get(mid)
            if entry:
                ev, store = entry
                store.extend(reason_code_list)
                ev.set()

    def _on_publish(self, client, userdata, mid, reason_code, properties):
        with self._lock:
            entry = self.pub_events.get(mid)
            if entry:
                ev, store = entry
                store["rc"] = reason_code
                ev.set()

    def _on_message(self, client, userdata, msg):
        item = {
            "topic": msg.topic,
            "qos": msg.qos,
            "payload_raw": msg.payload.decode("utf-8", errors="replace"),
            "received_monotonic": time.monotonic(),
            "received_at": iso_now(),
        }
        try:
            item["payload"] = json.loads(item["payload_raw"])
        except json.JSONDecodeError:
            item["payload"] = None
        with self._lock:
            self.messages.append(item)
        self._msg_queue.put(item)

    def connect(self, host: str = MQTT_HOST, port: int = MQTT_PORT, timeout: float = 5.0):
        self.connected_event.clear()
        props = None
        if self.session_expiry is not None:
            props = Properties(PacketTypes.CONNECT)
            props.SessionExpiryInterval = self.session_expiry
        self.client.connect(host, port, keepalive=60, clean_start=self.clean_start, properties=props)
        self.client.loop_start()
        ok = self.connected_event.wait(timeout)
        if not ok:
            self.close()
            raise TimeoutError(f"MQTT connect timeout for client {self.client_id}")
        return self.connect_rc

    def subscribe(self, topic: str, qos: int = 1, timeout: float = 5.0) -> list[Any]:
        ev = threading.Event()
        store: list[Any] = []
        with self._lock:
            if (topic, qos) not in self._tracked_subs:
                self._tracked_subs.append((topic, qos))
            rc, mid = self.client.subscribe(topic, qos=qos)
            assert rc == mqtt.MQTT_ERR_SUCCESS, f"subscribe() local rc={rc}"
            self.sub_events[mid] = (ev, store)
        if not ev.wait(timeout):
            raise TimeoutError(f"SUBACK timeout for {topic}")
        return store

    def publish(self, topic: str, payload: str, qos: int = 1, timeout: float = 5.0) -> Any:
        ev = threading.Event()
        store: dict[str, Any] = {}
        with self._lock:
            info = self.client.publish(topic, payload, qos=qos)
            self.pub_events[info.mid] = (ev, store)
        if not ev.wait(timeout):
            raise TimeoutError(f"PUBACK timeout for {topic}")
        return store.get("rc")

    def wait_messages(self, count: int, timeout: float, topic_filter: str | None = None) -> list[dict[str, Any]]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self._lock:
                matched = [
                    m for m in self.messages
                    if topic_filter is None or m["topic"] == topic_filter
                ]
                if len(matched) >= count:
                    return matched
            time.sleep(0.05)
        with self._lock:
            return [
                m for m in self.messages
                if topic_filter is None or m["topic"] == topic_filter
            ]

    def get_messages(self, topic_filter: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            return [
                m for m in self.messages
                if topic_filter is None or m["topic"] == topic_filter
            ]

    def close(self):
        try:
            self.client.disconnect()
        except Exception:
            pass
        try:
            self.client.loop_stop()
        except Exception:
            pass


class TestOOP6SimulatorAndMosquittoACL(unittest.TestCase):
    """Kiểm thử độc lập OOP-6 (TC-OOP6-01 đến TC-OOP6-07)."""

    runtime_bin: str
    compose_cmd: list[str]
    stack_info: dict[str, str]
    source_dir: Path
    work_dir: Path
    deploy_dir: Path
    sim_dir: Path
    sim_path: Path
    asyncapi_path: Path
    asyncapi: dict[str, Any]
    project_name: str = "oop06qa"
    broker_logs_archive: list[str]

    @classmethod
    def setUpClass(cls):
        runtime_bin, compose_cmd, stack_info = detect_container_stack()
        if not runtime_bin or not compose_cmd:
            raise unittest.SkipTest("Không tìm thấy Docker Compose hoặc Podman Compose khả dụng")

        src = resolve_source_dir()
        for rel in ("deploy/docker-compose.yml", "tools/node-simulator/simulator.py", "contracts/asyncapi.yaml"):
            if not (src / rel).is_file():
                raise unittest.SkipTest(f"Thiếu tệp nguồn {rel} trong {src} (đặt AQUACARE_SRC)")

        cls.runtime_bin = runtime_bin
        cls.compose_cmd = compose_cmd
        cls.stack_info = stack_info
        cls.source_dir = src
        cls.broker_logs_archive = []

        cls.work_dir = Path(tempfile.mkdtemp(prefix="oop06-qa-"))
        cls.deploy_dir = cls.work_dir / "deploy"
        cls.sim_dir = cls.work_dir / "tools" / "node-simulator"
        cls.sim_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src / "deploy", cls.deploy_dir)
        shutil.copytree(src / "tools" / "node-simulator", cls.sim_dir)
        cls.sim_path = cls.sim_dir / "simulator.py"
        cls.asyncapi_path = src / "contracts" / "asyncapi.yaml"
        cls.asyncapi = yaml.safe_load(cls.asyncapi_path.read_text(encoding="utf-8"))
        DEV_ACCOUNTS.clear()
        DEV_ACCOUNTS.update(load_dev_accounts_from_readme(cls.sim_dir / "README.md"))
        if not {"A1B2C3D4E5F6", "B1B2C3D4E5F6", "svc-iot-device"}.issubset(DEV_ACCOUNTS):
            raise RuntimeError("Không đọc đủ 3 tài khoản dev từ tools/node-simulator/README.md")

        # Dọn dẹp nếu lần chạy trước còn tồn đọng
        cls._compose(["down", "-v"], check=False)
        cls._compose(["up", "-d", "mqtt-broker"], check=True)
        if not wait_tcp(MQTT_HOST, MQTT_PORT, timeout=20.0):
            logs = cls._get_broker_logs()
            cls._compose(["down", "-v"], check=False)
            raise RuntimeError(f"mqtt-broker không mở cổng {MQTT_HOST}:{MQTT_PORT}:\n{logs}")

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "deploy_dir") and cls.deploy_dir.exists():
            try:
                cls.broker_logs_archive.append(cls._get_broker_logs())
            except Exception:
                pass
            cls._compose(["down", "-v"], check=False)
        if hasattr(cls, "work_dir") and cls.work_dir.exists():
            shutil.rmtree(cls.work_dir, ignore_errors=True)

    @classmethod
    def _compose(cls, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
        cmd = [*cls.compose_cmd, "-p", cls.project_name, "-f", str(cls.deploy_dir / "docker-compose.yml"), *args]
        return subprocess.run(cmd, cwd=cls.deploy_dir, capture_output=True, text=True, check=check)

    @classmethod
    def _container_id(cls) -> str:
        res = subprocess.run(
            [cls.runtime_bin, "ps", "-a", "--filter", f"name={cls.project_name}", "--format", "{{.ID}}"],
            capture_output=True,
            text=True,
            check=True,
        )
        ids = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        assert ids, f"Không tìm thấy container cho project {cls.project_name}"
        return ids[0]

    @classmethod
    def _get_broker_logs(cls) -> str:
        try:
            cid = cls._container_id()
            res = subprocess.run([cls.runtime_bin, "logs", cid], capture_output=True, text=True, check=False)
            return (res.stdout or "") + (res.stderr or "")
        except Exception as exc:
            return f"<không đọc được log broker: {exc}>"

    def _run_simulator(
        self,
        args: list[str],
        env_override: dict[str, str | None] | None = None,
        timeout: float = 30.0,
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.pop("MQTT_PASSWORD", None)
        if env_override:
            for k, v in env_override.items():
                if v is None:
                    env.pop(k, None)
                else:
                    env[k] = v
        cmd = [sys.executable, str(self.sim_path), *args]
        return subprocess.run(cmd, cwd=self.sim_dir, env=env, capture_output=True, text=True, timeout=timeout)

    def _record(self, case_id: str, **data: Any):
        CASE_RECORDS[case_id] = data

    # ------------------------------------------------------------------
    # TC-OOP6-01: Mosquitto startup, loopback bind, SELinux, perms, passwd
    # ------------------------------------------------------------------
    def test_01_mosquitto_startup_loopback_selinux_perms_and_add_user(self):
        started = iso_now()
        t0 = time.monotonic()
        cid = self._container_id()

        # 1. Kiểm tra trạng thái container và cấu hình compose :ro,z
        compose_text = (self.deploy_dir / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn(":ro,z", compose_text)
        self.assertIn("127.0.0.1:1883:1883", compose_text)

        insp = subprocess.run([self.runtime_bin, "inspect", cid], capture_output=True, text=True, check=True)
        inspect_data = json.loads(insp.stdout)[0]
        state_running = inspect_data["State"]["Running"]
        self.assertTrue(state_running, "Container mqtt-broker không ở trạng thái Running")

        # 2. Kiểm tra port mapping chỉ bind 127.0.0.1:1883 (không mở 0.0.0.0)
        ports_map = inspect_data["NetworkSettings"]["Ports"].get("1883/tcp") or []
        self.assertTrue(ports_map, "Không thấy port mapping 1883/tcp")
        for binding in ports_map:
            self.assertEqual(binding.get("HostIp"), "127.0.0.1", f"Cổng không bind loopback: {binding}")
            self.assertEqual(str(binding.get("HostPort")), "1883")

        ss_out = ""
        if shutil.which("ss"):
            ss_res = subprocess.run(["ss", "-tln"], capture_output=True, text=True, check=False)
            ss_lines = [l for l in ss_res.stdout.splitlines() if ":1883 " in l or l.rstrip().endswith(":1883")]
            ss_out = "\n".join(ss_lines)
            self.assertTrue(ss_lines, "ss -tln không thấy cổng 1883 đang lắng nghe")
            for line in ss_lines:
                self.assertIn("127.0.0.1:1883", line, f"Phát hiện listener không phải loopback: {line}")
                self.assertNotIn("0.0.0.0:1883", line)
                self.assertNotIn("*:1883", line)

        # 3. Kiểm tra allow_anonymous false trong mosquitto.conf nạp trong container
        conf_res = subprocess.run(
            [self.runtime_bin, "exec", cid, "cat", "/mosquitto/config/mosquitto.conf"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertRegex(conf_res.stdout, r"(?m)^\s*allow_anonymous\s+false\s*$")

        # 4. Kiểm tra quyền 0700 và chủ sở hữu mosquitto:mosquitto cho acl và passwd
        stat_res = subprocess.run(
            [self.runtime_bin, "exec", cid, "stat", "-c", "%a %U:%G %n", "/mosquitto/config/acl", "/mosquitto/config/passwd"],
            capture_output=True,
            text=True,
            check=True,
        )
        stat_lines = [l.strip() for l in stat_res.stdout.splitlines() if l.strip()]
        self.assertEqual(
            stat_lines,
            [
                "700 mosquitto:mosquitto /mosquitto/config/acl",
                "700 mosquitto:mosquitto /mosquitto/config/passwd",
            ],
        )

        # 5. Thêm tài khoản bo mạch mới bằng mosquitto_passwd -b /work/passwd với -v ./mosquitto:/work:z
        new_mac = "C1C2C3D4E5F6"
        new_cred = f"qa-node-{secrets.token_hex(6)}"
        add_res = self._compose(
            [
                "run", "--rm", "--no-deps",
                "-v", "./mosquitto:/work:z",
                "mqtt-broker",
                "mosquitto_passwd", "-b", "/work/passwd", new_mac, new_cred,
            ],
            check=True,
        )
        passwd_host = (self.deploy_dir / "mosquitto" / "passwd").read_text(encoding="utf-8")
        self.assertIn(f"{new_mac}:", passwd_host)

        # Restart broker và xác nhận tài khoản mới đăng nhập + publish thành công
        self._compose(["restart", "mqtt-broker"], check=True)
        self.assertTrue(wait_tcp(MQTT_HOST, MQTT_PORT, timeout=15.0), "Broker không lên lại sau restart")

        # Kiểm tra lại quyền 0700 sau restart
        stat_after = subprocess.run(
            [self.runtime_bin, "exec", cid, "stat", "-c", "%a %U:%G %n", "/mosquitto/config/acl", "/mosquitto/config/passwd"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("700 mosquitto:mosquitto /mosquitto/config/passwd", stat_after.stdout)

        client = MqttCollector("qa-new-node", new_mac, new_cred)
        try:
            rc = client.connect()
            self.assertFalse(rc.is_failure, f"Tài khoản mới không đăng nhập được: {rc}")
            pub_rc = client.publish(f"aquacare/nodes/{new_mac}/telemetry", json.dumps({"seq": 1}), qos=1)
            self.assertFalse(pub_rc.is_failure, f"Tài khoản mới không publish được: {pub_rc}")
        finally:
            client.close()

        self._record(
            "TC-OOP6-01",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "container_running": state_running,
                "port_bindings": ports_map,
                "ss_1883": ss_out,
                "stat_acl_passwd": stat_lines,
                "allow_anonymous_false": True,
                "add_account_rc": add_res.returncode,
                "new_account_connect_rc": str(rc),
                "new_account_publish_rc": str(pub_rc),
            },
            actual=(
                f"Container {self.stack_info.get('runtime')} chạy ổn định với :ro,z; "
                f"bind 127.0.0.1:1883 (không 0.0.0.0); allow_anonymous false; "
                f"acl & passwd = 700 mosquitto:mosquitto; thêm {new_mac} bằng mosquitto_passwd -b với -v ./mosquitto:/work:z, "
                f"restart broker và đăng nhập/publish thành công (CONNACK={rc}, PUBACK={pub_rc})."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-02A: Reject anonymous connection
    # ------------------------------------------------------------------
    def test_02a_reject_anonymous_mqtt(self):
        started = iso_now()
        t0 = time.monotonic()

        anon = MqttCollector("qa-anon-client", username=None, password=None)
        try:
            rc = anon.connect()
            self.assertTrue(rc.is_failure, f"Anonymous phải bị từ chối nhưng lại nhận: {rc}")
            self.assertIn(rc.value, {134, 135}, f"Mã CONNACK không thuộc lỗi xác thực/ủy quyền: {rc} ({rc.value})")
        finally:
            anon.close()

        self._record(
            "TC-OOP6-02A",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={"anon_connack": str(rc), "anon_connack_code": rc.value},
            actual=f"Kết nối anonymous (không username/password) bị Mosquitto từ chối với MQTT 5 CONNACK {rc.value} ({rc}).",
        )

    # ------------------------------------------------------------------
    # TC-OOP6-02B: Wrong password & nonexistent username -> exit 1, no infinite loop
    # ------------------------------------------------------------------
    def test_02b_reject_wrong_password_and_unknown_user(self):
        started = iso_now()
        t0 = time.monotonic()

        wrong_cred = f"invalid-{secrets.token_hex(6)}"
        t_wrong = time.monotonic()
        res_wrong = self._run_simulator(
            ["--mac", "A1B2C3D4E5F6", "--password", wrong_cred, "--count", "1"],
            timeout=10.0,
        )
        dur_wrong = round(time.monotonic() - t_wrong, 3)

        t_unknown = time.monotonic()
        res_unknown = self._run_simulator(
            ["--mac", "A1B2C3D4E5F6", "--username", "FFFFFFFFFFFF", "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"], "--count", "1"],
            timeout=10.0,
        )
        dur_unknown = round(time.monotonic() - t_unknown, 3)

        self.assertEqual(res_wrong.returncode, 1, f"Sai mật khẩu phải thoát 1, nhận {res_wrong.returncode}: {res_wrong.stderr}")
        self.assertEqual(res_unknown.returncode, 1, f"Username lạ phải thoát 1, nhận {res_unknown.returncode}: {res_unknown.stderr}")
        self.assertIn("Broker từ chối kết nối", res_wrong.stderr)
        self.assertIn("Broker từ chối kết nối", res_unknown.stderr)
        self.assertLess(dur_wrong, 5.0, "Giả lập không dừng ngay khi sai mật khẩu")
        self.assertLess(dur_unknown, 5.0, "Giả lập không dừng ngay khi sai username")

        # Xác nhận mã CONNACK thực tế từ broker bằng client trực tiếp (134 hoặc 135)
        c_wrong = MqttCollector("qa-bad-pass", "A1B2C3D4E5F6", wrong_cred)
        c_unk = MqttCollector("qa-unk-user", "FFFFFFFFFFFF", DEV_ACCOUNTS["A1B2C3D4E5F6"])
        try:
            rc_wrong = c_wrong.connect()
            rc_unk = c_unk.connect()
        finally:
            c_wrong.close()
            c_unk.close()
        self.assertIn(rc_wrong.value, {134, 135})
        self.assertIn(rc_unk.value, {134, 135})

        self._record(
            "TC-OOP6-02B",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "wrong_password": {
                    "exit_code": res_wrong.returncode,
                    "duration_sec": dur_wrong,
                    "connack_code": rc_wrong.value,
                    "connack_text": str(rc_wrong),
                    "stderr": res_wrong.stderr,
                },
                "unknown_username": {
                    "exit_code": res_unknown.returncode,
                    "duration_sec": dur_unknown,
                    "connack_code": rc_unk.value,
                    "connack_text": str(rc_unk),
                    "stderr": res_unknown.stderr,
                },
            },
            actual=(
                f"Sai mật khẩu: CONNACK={rc_wrong.value} ({rc_wrong}), simulator thoát mã 1 trong {dur_wrong}s; "
                f"Username không tồn tại: CONNACK={rc_unk.value} ({rc_unk}), simulator thoát mã 1 trong {dur_unknown}s (không lặp reconnect vô hạn)."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-03A: Cross-MAC publish denied by ACL
    # ------------------------------------------------------------------
    def test_03a_acl_deny_cross_mac_publish(self):
        started = iso_now()
        t0 = time.monotonic()

        sub = MqttCollector("qa-svc-03a", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(sub.connect().is_failure)
            sub_rcs = sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)
            self.assertFalse(sub_rcs[0].is_failure)

            res = self._run_simulator(
                [
                    "--mac", "A1B2C3D4E5F6",
                    "--username", "B1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["B1B2C3D4E5F6"],
                    "--count", "1",
                ],
                timeout=20.0,
            )
            time.sleep(0.5)
            received = sub.get_messages("aquacare/nodes/A1B2C3D4E5F6/telemetry")
        finally:
            sub.close()

        broker_logs = self._get_broker_logs()
        self.assertEqual(res.returncode, 2, f"Phải thoát mã 2, nhận {res.returncode}: {res.stderr}")
        self.assertEqual(len(received), 0, f"Subscriber phải nhận 0 bản tin, nhận {len(received)}")
        self.assertIn("Not authorized", res.stderr)
        self.assertIn("broker xác nhận 0, broker từ chối 1", res.stderr)
        self.assertIn("Denied PUBLISH", broker_logs)
        self.assertRegex(broker_logs, r"Denied PUBLISH.*aquacare/nodes/A1B2C3D4E5F6/telemetry")

        denied_lines = [l for l in broker_logs.splitlines() if "Denied PUBLISH" in l and "A1B2C3D4E5F6/telemetry" in l]
        self._record(
            "TC-OOP6-03A",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "exit_code": res.returncode,
                "subscriber_received": len(received),
                "simulator_stderr": res.stderr,
                "broker_denied_lines": denied_lines[-3:],
            },
            actual=(
                f"B1B2C3D4E5F6 publish vào aquacare/nodes/A1B2C3D4E5F6/telemetry bị ACL chặn: "
                f"Mosquitto ghi Denied PUBLISH ({len(denied_lines)} dòng), PUBACK Not authorized, "
                f"subscriber nhận 0 bản tin, simulator log 'broker xác nhận 0, broker từ chối 1' và thoát mã 2."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-03B: Node cannot publish to commands or subscribe other MAC
    # ------------------------------------------------------------------
    def test_03b_acl_node_cannot_publish_commands_or_subscribe_other_mac(self):
        started = iso_now()
        t0 = time.monotonic()

        node_a = MqttCollector("qa-node-a-03b", "A1B2C3D4E5F6", DEV_ACCOUNTS["A1B2C3D4E5F6"])
        node_b = MqttCollector("qa-node-b-03b", "B1B2C3D4E5F6", DEV_ACCOUNTS["B1B2C3D4E5F6"])
        svc = MqttCollector("qa-svc-03b", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(node_a.connect().is_failure)
            self.assertFalse(node_b.connect().is_failure)
            self.assertFalse(svc.connect().is_failure)

            # Node A subscribe commands của chính mình để xác minh publish trái phép không lọt
            self.assertFalse(node_a.subscribe("aquacare/nodes/A1B2C3D4E5F6/commands", qos=1)[0].is_failure)

            # 1. Node A thử publish vào aquacare/nodes/A1B2C3D4E5F6/commands -> phải bị Not authorized (135)
            pub_cmd_rc = node_a.publish(
                "aquacare/nodes/A1B2C3D4E5F6/commands",
                json.dumps({"cmd": "RELAY", "commandId": "unauth-1", "relay": "PUMP", "on": True}),
                qos=1,
            )
            self.assertTrue(pub_cmd_rc.is_failure, f"Bo mạch không được publish vào commands: {pub_cmd_rc}")
            self.assertEqual(pub_cmd_rc.value, 135)
            time.sleep(0.3)
            self.assertEqual(len(node_a.get_messages("aquacare/nodes/A1B2C3D4E5F6/commands")), 0)

            # 2. Node A thử subscribe commands và telemetry của MAC khác (B1B2C3D4E5F6)
            # Lưu ý thiết kế Mosquitto 2.0 với acl_file: broker vẫn trả SUBACK Granted để không lộ topic tồn tại,
            # nhưng chặn hoàn toàn việc phát tán (delivery) mọi bản tin vi phạm quyền read ACL.
            # Vì vậy kiểm chứng bằng đối chứng dương (B và svc nhận được) + đối chứng âm (A nhận 0 bản tin).
            self.assertFalse(node_b.subscribe("aquacare/nodes/B1B2C3D4E5F6/commands", qos=1)[0].is_failure)
            self.assertFalse(svc.subscribe("aquacare/nodes/B1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)

            sub_other_cmd = node_a.subscribe("aquacare/nodes/B1B2C3D4E5F6/commands", qos=1)[0]
            sub_other_tel = node_a.subscribe("aquacare/nodes/B1B2C3D4E5F6/telemetry", qos=1)[0]

            # Phát thật vào topic của B để xác nhận đối chứng dương nhận đủ và A nhận 0 bản tin
            self.assertFalse(
                svc.publish("aquacare/nodes/B1B2C3D4E5F6/commands", json.dumps({"cmd": "RELAY", "commandId": "b-only"}), qos=1).is_failure
            )
            self.assertFalse(
                node_b.publish("aquacare/nodes/B1B2C3D4E5F6/telemetry", json.dumps({"seq": 999}), qos=1).is_failure
            )
            b_got_cmd = node_b.wait_messages(1, timeout=3.0, topic_filter="aquacare/nodes/B1B2C3D4E5F6/commands")
            svc_got_tel = svc.wait_messages(1, timeout=3.0, topic_filter="aquacare/nodes/B1B2C3D4E5F6/telemetry")
            time.sleep(0.5)
            leaked_cmd = node_a.get_messages("aquacare/nodes/B1B2C3D4E5F6/commands")
            leaked_tel = node_a.get_messages("aquacare/nodes/B1B2C3D4E5F6/telemetry")
            self.assertEqual(len(b_got_cmd), 1, "Đối chứng dương: B phải nhận được lệnh của chính mình")
            self.assertEqual(len(svc_got_tel), 1, "Đối chứng dương: svc-iot-device phải nhận được telemetry của B")
            self.assertEqual(len(leaked_cmd), 0, f"A1B2C3D4E5F6 nhận lọt commands của B: {leaked_cmd}")
            self.assertEqual(len(leaked_tel), 0, f"A1B2C3D4E5F6 nhận lọt telemetry của B: {leaked_tel}")
        finally:
            node_a.close()
            node_b.close()
            svc.close()

        self._record(
            "TC-OOP6-03B",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "node_publish_commands_rc": f"{pub_cmd_rc.value} ({pub_cmd_rc})",
                "sub_other_mac_commands_suback": f"{sub_other_cmd.value} ({sub_other_cmd})",
                "sub_other_mac_telemetry_suback": f"{sub_other_tel.value} ({sub_other_tel})",
                "positive_control_b_cmd": len(b_got_cmd),
                "positive_control_svc_tel": len(svc_got_tel),
                "leaked_messages_to_node_a": len(leaked_cmd) + len(leaked_tel),
            },
            actual=(
                f"Bo mạch A1B2C3D4E5F6 publish vào commands bị chặn (PUBACK={pub_cmd_rc.value} {pub_cmd_rc}, 0 bản tin phát đi); "
                f"khi A subscribe commands/telemetry của B1B2C3D4E5F6 (Mosquitto acl_file chặn tại bước delivery), "
                f"đối chứng dương B & svc-iot-device nhận đủ 1/1 bản tin còn A nhận 0 bản tin rò rỉ."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-03C: svc-iot-device full read/write permissions & command isolation
    # ------------------------------------------------------------------
    def test_03c_acl_svc_iot_device_permissions_and_command_isolation(self):
        started = iso_now()
        t0 = time.monotonic()

        svc = MqttCollector("qa-svc-03c", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        node_a = MqttCollector("qa-node-a-03c", "A1B2C3D4E5F6", DEV_ACCOUNTS["A1B2C3D4E5F6"])
        node_b = MqttCollector("qa-node-b-03c", "B1B2C3D4E5F6", DEV_ACCOUNTS["B1B2C3D4E5F6"])
        try:
            self.assertFalse(svc.connect().is_failure)
            self.assertFalse(node_a.connect().is_failure)
            self.assertFalse(node_b.connect().is_failure)

            # 1. svc-iot-device subscribe đủ 4 wildcard topics
            svc_topics = [
                "aquacare/nodes/+/telemetry",
                "aquacare/nodes/+/heartbeat",
                "aquacare/nodes/+/ack",
                "aquacare/nodes/+/offline-sync",
            ]
            sub_results = {}
            for topic in svc_topics:
                rc = svc.subscribe(topic, qos=1)[0]
                sub_results[topic] = f"{rc.value} ({rc})"
                self.assertFalse(rc.is_failure, f"svc-iot-device không subscribe được {topic}: {rc}")

            # Bo mạch A publish lên cả 4 topic -> svc-iot-device nhận đủ cả 4
            test_pubs = [
                ("aquacare/nodes/A1B2C3D4E5F6/telemetry", {"seq": 1, "recordedAt": "2026-12-17T00:00:00Z", "readings": {"PH": 7.0}}, 1),
                ("aquacare/nodes/A1B2C3D4E5F6/heartbeat", {"uptimeSec": 1, "fwVersion": "sim-0.1.0", "rssi": -60}, 0),
                ("aquacare/nodes/A1B2C3D4E5F6/ack", {"commandId": "cmd-03c", "status": "APPLIED"}, 1),
                ("aquacare/nodes/A1B2C3D4E5F6/offline-sync", {"batchId": "batch-03c", "records": []}, 1),
            ]
            for topic, body, qos in test_pubs:
                pub_rc = node_a.publish(topic, json.dumps(body), qos=qos)
                if qos == 1:
                    self.assertFalse(pub_rc.is_failure, f"Node A không publish được {topic}: {pub_rc}")

            received_all = svc.wait_messages(4, timeout=5.0)
            received_topics = {m["topic"] for m in received_all}
            for topic, _, _ in test_pubs:
                self.assertIn(topic, received_topics, f"svc-iot-device không nhận được bản tin từ {topic}")

            # 2. Cả node A và node B subscribe commands của chính mình
            self.assertFalse(node_a.subscribe("aquacare/nodes/A1B2C3D4E5F6/commands", qos=1)[0].is_failure)
            self.assertFalse(node_b.subscribe("aquacare/nodes/B1B2C3D4E5F6/commands", qos=1)[0].is_failure)

            # svc-iot-device publish lệnh chỉ gửi cho A1B2C3D4E5F6
            cmd_payload = {"cmd": "RELAY", "commandId": "cmd-target-a", "relay": "AERATOR", "on": True}
            cmd_pub_rc = svc.publish("aquacare/nodes/A1B2C3D4E5F6/commands", json.dumps(cmd_payload), qos=1)
            self.assertFalse(cmd_pub_rc.is_failure, f"svc-iot-device publish commands lỗi: {cmd_pub_rc}")

            a_cmds = node_a.wait_messages(1, timeout=3.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/commands")
            time.sleep(0.4)
            b_cmds = node_b.get_messages("aquacare/nodes/B1B2C3D4E5F6/commands")

            self.assertEqual(len(a_cmds), 1)
            self.assertEqual(a_cmds[0]["payload"], cmd_payload)
            self.assertEqual(len(b_cmds), 0)
        finally:
            svc.close()
            node_a.close()
            node_b.close()

        self._record(
            "TC-OOP6-03C",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "svc_subscriptions": sub_results,
                "svc_received_topics": sorted(received_topics),
                "svc_command_publish_rc": str(cmd_pub_rc),
                "node_a_received_commands": len(a_cmds),
                "node_b_received_commands": len(b_cmds),
            },
            actual=(
                "svc-iot-device subscribe thành công cả 4 kênh +/telemetry, +/heartbeat, +/ack, +/offline-sync và nhận đủ 4/4 bản tin; "
                "publish vào aquacare/nodes/A1B2C3D4E5F6/commands thành công; chỉ A1B2C3D4E5F6 nhận lệnh (1 bản tin khớp payload), "
                "B1B2C3D4E5F6 nhận 0 bản tin."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-04A: MqttTelemetry contract (QoS 1, 100 msgs)
    # ------------------------------------------------------------------
    def test_04a_mqtt_telemetry_contract_100_messages(self):
        started = iso_now()
        t0 = time.monotonic()

        # Đọc schema trực tiếp từ contracts/asyncapi.yaml
        tel_schema = self.asyncapi["components"]["messages"]["MqttTelemetry"]["payload"]
        required_keys = set(tel_schema["required"])
        expected_channels = set(self.asyncapi["components"]["schemas"]["SensorChannel"]["enum"])
        mac_pattern = self.asyncapi["components"]["parameters"]["mac"]["schema"]["pattern"]
        self.assertEqual(required_keys, {"seq", "recordedAt", "readings"})
        self.assertEqual(expected_channels, {"PH", "TDS", "TEMP", "LEVEL"})
        self.assertRegex("A1B2C3D4E5F6", mac_pattern)

        sub = MqttCollector("qa-svc-04a", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(sub.connect().is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)

            res = self._run_simulator(
                [
                    "--mac", "A1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                    "--count", "100",
                    "--interval", "0.1",
                ],
                timeout=35.0,
            )
            msgs = sub.wait_messages(100, timeout=5.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
        finally:
            sub.close()

        self.assertEqual(res.returncode, 0, f"Simulator thoát mã {res.returncode}: {res.stderr}")
        self.assertIn("broker xác nhận 100, broker từ chối 0", res.stderr)
        self.assertEqual(len(msgs), 100, f"Subscriber nhận {len(msgs)}/100 bản tin")

        seqs = []
        for idx, m in enumerate(msgs):
            self.assertEqual(m["qos"], 1, f"Bản tin #{idx} không có QoS=1: {m['qos']}")
            p = m["payload"]
            self.assertIsInstance(p, dict)
            self.assertTrue(required_keys.issubset(p.keys()), f"Thiếu trường bắt buộc: {p}")

            seq = p["seq"]
            self.assertIsInstance(seq, int)
            self.assertNotIsInstance(seq, bool)
            seqs.append(seq)

            rec = p["recordedAt"]
            self.assertIsInstance(rec, str)
            self.assertTrue(rec.endswith("Z"), f"recordedAt không kết thúc bằng Z: {rec}")
            dt = datetime.fromisoformat(rec.replace("Z", "+00:00"))
            self.assertEqual(dt.tzinfo, timezone.utc)

            readings = p["readings"]
            self.assertIsInstance(readings, dict)
            self.assertEqual(set(readings.keys()), expected_channels)
            for ch, (lo, hi) in PHYSICAL_BOUNDS.items():
                val = readings[ch]
                self.assertIsInstance(val, (int, float))
                self.assertNotIsInstance(val, bool)
                self.assertTrue(math.isfinite(val), f"{ch} không hữu hạn: {val}")
                self.assertGreaterEqual(val, lo)
                self.assertLessEqual(val, hi)

        # Kiểm tra seq nguyên tăng liên tiếp từng bước +1
        for i in range(1, len(seqs)):
            self.assertEqual(seqs[i], seqs[i - 1] + 1, f"seq không liên tiếp tại {i}: {seqs[i-1]} -> {seqs[i]}")

        self._record(
            "TC-OOP6-04A",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "exit_code": res.returncode,
                "received_count": len(msgs),
                "seq_first": seqs[0],
                "seq_last": seqs[-1],
                "sample_first": msgs[0]["payload"],
                "sample_last": msgs[-1]["payload"],
                "all_qos_1": all(m["qos"] == 1 for m in msgs),
            },
            actual=(
                f"100/100 bản tin MqttTelemetry được broker xác nhận, simulator thoát mã 0; "
                f"subscriber nhận đủ 100 bản tin QoS=1 trên aquacare/nodes/A1B2C3D4E5F6/telemetry; "
                f"seq liên tiếp {seqs[0]}..{seqs[-1]}, recordedAt ISO-8601 UTC kết thúc Z, "
                f"readings đủ 4 kênh PH/TDS/TEMP/LEVEL hữu hạn trong dải vật lý theo contracts/asyncapi.yaml."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-04B: MqttHeartbeat contract (QoS 0, interval 15s ±1s)
    # ------------------------------------------------------------------
    def test_04b_mqtt_heartbeat_contract_15s(self):
        started = iso_now()
        t0 = time.monotonic()

        hb_schema = self.asyncapi["components"]["messages"]["MqttHeartbeat"]["payload"]
        required_keys = set(hb_schema["required"])
        self.assertEqual(required_keys, {"uptimeSec", "fwVersion"})

        sub = MqttCollector("qa-svc-04b", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        proc = None
        try:
            self.assertFalse(sub.connect().is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/heartbeat", qos=1)[0].is_failure)

            env = os.environ.copy()
            env.pop("MQTT_PASSWORD", None)
            proc = subprocess.Popen(
                [
                    sys.executable, str(self.sim_path),
                    "--mac", "A1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                    "--heartbeat", "15",
                    "--interval", "5",
                ],
                cwd=self.sim_dir,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            # Lưu ý: heartbeat đầu tiên lúc t=0 (QoS 0) có thể rơi do connect_async chưa xong handshake,
            # nên chờ tối đa 38s để nhận tối thiểu 2 heartbeat liên tiếp (t≈15s và t≈30s).
            hbs = sub.wait_messages(2, timeout=38.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/heartbeat")
        finally:
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            sub.close()

        self.assertGreaterEqual(len(hbs), 2, f"Phải nhận tối thiểu 2 heartbeat, nhận {len(hbs)}")
        gap = round(hbs[1]["received_monotonic"] - hbs[0]["received_monotonic"], 3)
        self.assertGreaterEqual(gap, 14.0, f"Giãn cách heartbeat quá ngắn: {gap}s")
        self.assertLessEqual(gap, 16.0, f"Giãn cách heartbeat quá dài: {gap}s")

        uptimes = []
        for idx, m in enumerate(hbs):
            self.assertEqual(m["qos"], 0, f"Heartbeat #{idx} phải có QoS=0, nhận {m['qos']}")
            p = m["payload"]
            self.assertIsInstance(p, dict)
            self.assertTrue(required_keys.issubset(p.keys()))
            self.assertIsInstance(p["uptimeSec"], int)
            self.assertNotIsInstance(p["uptimeSec"], bool)
            self.assertEqual(p["fwVersion"], "sim-0.1.0")
            self.assertIsInstance(p["rssi"], int)
            self.assertNotIsInstance(p["rssi"], bool)
            self.assertGreaterEqual(p["rssi"], -75)
            self.assertLessEqual(p["rssi"], -45)
            uptimes.append(p["uptimeSec"])

        self.assertGreater(uptimes[1], uptimes[0], f"uptimeSec không tăng dần: {uptimes}")

        self._record(
            "TC-OOP6-04B",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "received_count": len(hbs),
                "interval_observed_sec": gap,
                "payloads": [m["payload"] for m in hbs],
                "all_qos_0": all(m["qos"] == 0 for m in hbs),
            },
            actual=(
                f"Nhận {len(hbs)} bản tin MqttHeartbeat QoS=0 trên aquacare/nodes/A1B2C3D4E5F6/heartbeat, "
                f"giãn cách {gap}s (trong 15±1s); uptimeSec tăng dần ({uptimes[0]} -> {uptimes[1]}), "
                f"fwVersion='sim-0.1.0', rssi={[m['payload']['rssi'] for m in hbs]} trong [-75, -45]."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-05A: Forced sensor values (--ph and combined channels)
    # ------------------------------------------------------------------
    def test_05a_force_sensor_values(self):
        started = iso_now()
        t0 = time.monotonic()

        sub1 = MqttCollector("qa-svc-05a-1", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(sub1.connect().is_failure)
            self.assertFalse(sub1.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)
            res1 = self._run_simulator(
                [
                    "--mac", "A1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                    "--ph", "5.5",
                    "--count", "10",
                    "--interval", "0.1",
                ],
                timeout=20.0,
            )
            msgs1 = sub1.wait_messages(10, timeout=5.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
        finally:
            sub1.close()

        self.assertEqual(res1.returncode, 0)
        self.assertEqual(len(msgs1), 10)
        self.assertTrue(all(m["payload"]["readings"]["PH"] == 5.5 for m in msgs1))
        # Các kênh không ép vẫn dao động hợp lệ trong dải vật lý
        non_forced_varied = {
            ch: len({m["payload"]["readings"][ch] for m in msgs1})
            for ch in ("TDS", "TEMP", "LEVEL")
        }
        self.assertTrue(any(cnt > 1 for cnt in non_forced_varied.values()), f"Các kênh không ép không dao động: {non_forced_varied}")
        for m in msgs1:
            for ch, (lo, hi) in PHYSICAL_BOUNDS.items():
                v = m["payload"]["readings"][ch]
                self.assertTrue(lo <= v <= hi)

        # Kết hợp ép cả 4 kênh
        sub2 = MqttCollector("qa-svc-05a-2", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(sub2.connect().is_failure)
            self.assertFalse(sub2.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)
            res2 = self._run_simulator(
                [
                    "--mac", "A1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                    "--ph", "5.5",
                    "--tds", "1200",
                    "--temp", "35.5",
                    "--level", "25.0",
                    "--count", "5",
                    "--interval", "0.1",
                ],
                timeout=20.0,
            )
            msgs2 = sub2.wait_messages(5, timeout=5.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
        finally:
            sub2.close()

        self.assertEqual(res2.returncode, 0)
        self.assertEqual(len(msgs2), 5)
        for m in msgs2:
            self.assertEqual(m["payload"]["readings"], {"PH": 5.5, "TDS": 1200.0, "TEMP": 35.5, "LEVEL": 25.0})

        self._record(
            "TC-OOP6-05A",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "ph_only_count": len(msgs1),
                "non_forced_distinct_counts": non_forced_varied,
                "all_four_forced_count": len(msgs2),
                "all_four_sample": msgs2[0]["payload"]["readings"],
            },
            actual=(
                f"Ép --ph 5.5 (10 mẫu): 10/10 mẫu có PH=5.5, các kênh TDS/TEMP/LEVEL dao động hợp lệ (số giá trị phân biệt={non_forced_varied}); "
                f"ép kết hợp 4 kênh (5 mẫu): 5/5 mẫu giữ đúng PH=5.5, TDS=1200.0, TEMP=35.5, LEVEL=25.0."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-05B: MAC normalization & invalid MAC rejection
    # ------------------------------------------------------------------
    def test_05b_mac_normalization_and_validation(self):
        started = iso_now()
        t0 = time.monotonic()

        sim_mod = load_simulator_module(self.sim_path)
        valid_inputs = [
            "a1b2c3d4e5f6",
            "a1:b2:c3:d4:e5:f6",
            "A1-B2-C3-D4-E5-F6",
            "a1-b2:c3-d4:e5-f6",
        ]
        normalized = {raw: sim_mod.mac_arg(raw) for raw in valid_inputs}
        for raw, norm in normalized.items():
            self.assertEqual(norm, "A1B2C3D4E5F6", f"Chuẩn hóa sai cho {raw}: {norm}")
            self.assertRegex(norm, r"^[0-9A-F]{12}$")

        # Chạy thực tế qua CLI với dạng chữ thường có dấu :
        sub = MqttCollector("qa-svc-05b", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(sub.connect().is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)
            cli_ok = self._run_simulator(
                ["--mac", "a1:b2:c3:d4:e5:f6", "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"], "--count", "1", "--interval", "0.1"],
                timeout=15.0,
            )
            msgs = sub.wait_messages(1, timeout=4.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
        finally:
            sub.close()

        self.assertEqual(cli_ok.returncode, 0, cli_ok.stderr)
        self.assertEqual(len(msgs), 1)

        invalid_macs = ["12345", "ZZZZZZZZZZZZ", "A1B2C3D4E5F600", "", "A1B2C3D4E5G6"]
        invalid_results = {}
        for bad in invalid_macs:
            r = self._run_simulator(["--mac", bad, "--password", "x"], timeout=10.0)
            invalid_results[bad] = r.returncode
            self.assertEqual(r.returncode, 2, f"MAC sai '{bad}' phải thoát 2, nhận {r.returncode}")

        self._record(
            "TC-OOP6-05B",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "normalized_valid": normalized,
                "cli_colon_lowercase_exit": cli_ok.returncode,
                "invalid_mac_exits": invalid_results,
            },
            actual=(
                f"Chuẩn hóa 4/4 biến thể MAC chữ thường/:/- về A1B2C3D4E5F6 và chạy CLI với a1:b2:c3:d4:e5:f6 publish đúng topic (exit 0); "
                f"từ chối 5/5 MAC sai định dạng với mã thoát 2 ({invalid_results})."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-05C: Boundary/negative CLI args & encode(allow_nan=False)
    # ------------------------------------------------------------------
    def test_05c_cli_boundaries_nan_inf_and_encode_guard(self):
        started = iso_now()
        t0 = time.monotonic()

        sim_mod = load_simulator_module(self.sim_path)

        # Kiểm tra biên hợp lệ của --heartbeat (15 và 30)
        for edge in ("15", "30"):
            parsed = sim_mod.parse_args(["--mac", "A1B2C3D4E5F6", "--password", "x", "--heartbeat", edge])
            self.assertEqual(parsed.heartbeat, float(edge))

        # Danh sách tổ hợp không hợp lệ phải thoát mã 2
        invalid_cases: list[tuple[str, list[str]]] = [
            ("heartbeat_below_15", ["--mac", "A1B2C3D4E5F6", "--password", "x", "--heartbeat", "14.9"]),
            ("heartbeat_above_30", ["--mac", "A1B2C3D4E5F6", "--password", "x", "--heartbeat", "30.1"]),
            ("heartbeat_zero", ["--mac", "A1B2C3D4E5F6", "--password", "x", "--heartbeat", "0"]),
            ("interval_zero", ["--mac", "A1B2C3D4E5F6", "--password", "x", "--interval", "0"]),
            ("interval_negative", ["--mac", "A1B2C3D4E5F6", "--password", "x", "--interval", "-1"]),
            ("drop_zero", ["--mac", "A1B2C3D4E5F6", "--password", "x", "--drop", "0"]),
            ("drop_negative", ["--mac", "A1B2C3D4E5F6", "--password", "x", "--drop", "-5"]),
            ("missing_password", ["--mac", "A1B2C3D4E5F6"]),
        ]
        for flag in ("--ph", "--tds", "--temp", "--level", "--interval", "--drop", "--drop-after", "--heartbeat"):
            for bad_val in ("nan", "inf", "-inf"):
                invalid_cases.append(
                    (f"{flag.lstrip('-')}_{bad_val}", ["--mac", "A1B2C3D4E5F6", "--password", "x", f"{flag}={bad_val}"])
                )

        exit_map = {}
        for label, argv in invalid_cases:
            r = self._run_simulator(argv, env_override={"MQTT_PASSWORD": None}, timeout=10.0)
            exit_map[label] = r.returncode
            self.assertEqual(r.returncode, 2, f"Case {label} phải thoát 2, nhận {r.returncode}: {r.stderr}")

        # Kiểm tra trực tiếp hàm encode() chặn NaN / Inf / -Inf (allow_nan=False)
        encode_blocked = {}
        for name, val in (("nan", float("nan")), ("inf", float("inf")), ("neg_inf", float("-inf"))):
            with self.assertRaises(ValueError):
                sim_mod.encode({"readings": {"PH": val}})
            encode_blocked[name] = "ValueError"

        self._record(
            "TC-OOP6-05C",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "total_invalid_cli_cases": len(invalid_cases),
                "all_exit_2": all(code == 2 for code in exit_map.values()),
                "heartbeat_valid_edges": [15.0, 30.0],
                "encode_blocked": encode_blocked,
            },
            actual=(
                f"Toàn bộ {len(invalid_cases)}/{len(invalid_cases)} đầu vào CLI không hợp lệ "
                f"(--heartbeat ngoài [15,30], --interval<=0, --drop<=0, thiếu mật khẩu, nan/inf/-inf ở 8 tham số số) "
                f"đều bị từ chối với mã thoát 2; encode() ném ValueError cho nan/inf/-inf (allow_nan=False)."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-06A: Simulated network drop (--drop)
    # ------------------------------------------------------------------
    def test_06a_simulated_network_drop(self):
        started = iso_now()
        t0 = time.monotonic()

        sub = MqttCollector("qa-svc-06a", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(sub.connect().is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/heartbeat", qos=1)[0].is_failure)

            res = self._run_simulator(
                [
                    "--mac", "A1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                    "--interval", "0.2",
                    "--count", "10",
                    "--drop", "3",
                    "--drop-after", "0.5",
                ],
                timeout=25.0,
            )
            tels = sub.wait_messages(10, timeout=5.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
            hbs = sub.get_messages("aquacare/nodes/A1B2C3D4E5F6/heartbeat")
        finally:
            sub.close()

        self.assertEqual(res.returncode, 0, f"Phải thoát 0, nhận {res.returncode}: {res.stderr}")
        self.assertIn("Giả mất mạng 3.0s", res.stderr)
        self.assertIn("Hết giả mất mạng, kết nối lại", res.stderr)

        m_summary = re.search(
            r"Telemetry: sinh (\d+), bỏ do giả mất mạng (\d+), publish (\d+), broker xác nhận (\d+), broker từ chối (\d+)",
            res.stderr,
        )
        self.assertIsNotNone(m_summary, f"Không thấy dòng tổng kết telemetry: {res.stderr}")
        generated, dropped, published, acked, rejected = map(int, m_summary.groups())
        self.assertGreater(dropped, 0, "Phải có bản tin bị bỏ trong cửa sổ mất mạng")
        self.assertEqual(generated - dropped, 10)
        self.assertEqual(published, 10)
        self.assertEqual(acked, 10)
        self.assertEqual(rejected, 0)

        self.assertEqual(len(tels), 10, f"Subscriber phải nhận đủ 10 telemetry, nhận {len(tels)}")
        seqs = [m["payload"]["seq"] for m in tels]
        self.assertEqual(len(seqs), len(set(seqs)), f"Phát hiện trùng seq: {seqs}")
        # Do có bản tin bị bỏ, phải tồn tại bước nhảy seq > 1 tương ứng số bản tin bị bỏ
        max_seq_jump = max(seqs[i] - seqs[i - 1] for i in range(1, len(seqs)))
        self.assertGreater(max_seq_jump, 1, f"Không thấy khoảng nhảy seq qua cửa sổ mất mạng: {seqs}")

        # Kiểm tra khoảng lặng thời gian thực >= 2.5s trên kênh telemetry và không có heartbeat lọt vào khoảng lặng
        gaps = [
            (tels[i]["received_monotonic"] - tels[i - 1]["received_monotonic"], i - 1, i)
            for i in range(1, len(tels))
        ]
        max_gap, pre_idx, post_idx = max(gaps, key=lambda x: x[0])
        self.assertGreaterEqual(max_gap, 2.5, f"Khoảng lặng mất mạng quá ngắn: {max_gap:.3f}s")
        win_start = tels[pre_idx]["received_monotonic"] + 0.15
        win_end = tels[post_idx]["received_monotonic"] - 0.15
        hb_during_drop = [h for h in hbs if win_start < h["received_monotonic"] < win_end]
        self.assertEqual(len(hb_during_drop), 0, f"Phát hiện heartbeat trong cửa sổ mất mạng: {hb_during_drop}")

        self._record(
            "TC-OOP6-06A",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "exit_code": res.returncode,
                "generated": generated,
                "dropped": dropped,
                "published": published,
                "acked": acked,
                "rejected": rejected,
                "seqs": seqs,
                "max_silence_gap_sec": round(max_gap, 3),
                "heartbeat_during_drop": len(hb_during_drop),
            },
            actual=(
                f"sinh={generated}, bỏ do giả mất mạng={dropped} (không tính vào --count), publish=10, broker xác nhận=10, từ chối=0; "
                f"khoảng lặng thực tế={max_gap:.3f}s (0 telemetry & 0 heartbeat trong cửa sổ mất mạng); "
                f"nhận đủ 10/10 bản tin không trùng seq (nhảy bậc max={max_seq_jump}), thoát mã 0."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-06B: Broker container outage (6s) & auto-reconnect
    # ------------------------------------------------------------------
    def test_06b_broker_container_outage_and_reconnect(self):
        started = iso_now()
        t0 = time.monotonic()

        sub = MqttCollector(
            "qa-svc-06b",
            "svc-iot-device",
            DEV_ACCOUNTS["svc-iot-device"],
            clean_start=mqtt.MQTT_CLEAN_START_FIRST_ONLY,
            session_expiry=120,
        )
        proc = None
        outage_sec = 6.0
        try:
            self.assertFalse(sub.connect().is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)

            env = os.environ.copy()
            env.pop("MQTT_PASSWORD", None)
            proc = subprocess.Popen(
                [
                    sys.executable, str(self.sim_path),
                    "--mac", "A1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                    "--interval", "0.8",
                    "--count", "15",
                ],
                cwd=self.sim_dir,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            # Chờ giả lập gửi ít nhất 3 bản tin rồi mới dừng container mqtt-broker
            pre_msgs = sub.wait_messages(3, timeout=10.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
            self.assertGreaterEqual(len(pre_msgs), 3, "Giả lập chưa gửi đủ 3 bản tin trước khi dừng broker")

            stop_t0 = time.monotonic()
            self._compose(["stop", "mqtt-broker"], check=True)
            self.assertTrue(wait_tcp_closed(MQTT_HOST, MQTT_PORT, timeout=10.0), "Cổng 1883 vẫn mở sau khi stop broker")
            time.sleep(outage_sec)
            self._compose(["start", "mqtt-broker"], check=True)
            self.assertTrue(wait_tcp(MQTT_HOST, MQTT_PORT, timeout=15.0), "Broker không lên lại sau start")
            actual_outage = round(time.monotonic() - stop_t0, 3)

            stdout, stderr = proc.communicate(timeout=45.0)
            rc = proc.returncode
            # Chờ thêm ngắn để subscriber nhận hết bản tin còn trên đường truyền
            time.sleep(1.0)
            all_msgs = sub.get_messages("aquacare/nodes/A1B2C3D4E5F6/telemetry")
        finally:
            if proc and proc.poll() is None:
                proc.kill()
                proc.wait()
            sub.close()
            # Đảm bảo broker chắc chắn đang chạy cho các ca sau
            if not wait_tcp(MQTT_HOST, MQTT_PORT, timeout=3.0):
                self._compose(["start", "mqtt-broker"], check=False)
                wait_tcp(MQTT_HOST, MQTT_PORT, timeout=15.0)

        self.assertEqual(rc, 0, f"Giả lập không hoàn tất sau khi broker lên lại (exit {rc}):\n{stderr}")
        self.assertIn("Mất kết nối broker", stderr)
        self.assertGreaterEqual(stderr.count("Đã kết nối"), 2, f"Không thấy log tự kết nối lại:\n{stderr}")
        self.assertIn("broker xác nhận 15, broker từ chối 0", stderr)

        unique_seqs = sorted({m["payload"]["seq"] for m in all_msgs})
        # Xác nhận simulator đã nối lại và nhận đủ 15/15 PUBACK từ broker (và subscriber cũng nhận các bản tin sau khi broker lên lại)
        self.assertGreater(len(unique_seqs), len(pre_msgs), f"Subscriber không nhận thêm bản tin sau khi broker bật lại: {len(unique_seqs)}")

        self._record(
            "TC-OOP6-06B",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "exit_code": rc,
                "outage_duration_sec": actual_outage,
                "pre_outage_msgs": len(pre_msgs),
                "unique_seqs_received": len(unique_seqs),
                "connect_log_count": stderr.count("Đã kết nối"),
                "simulator_stderr": stderr,
            },
            actual=(
                f"Dừng container mqtt-broker {actual_outage}s rồi bật lại: simulator ghi nhận mất kết nối, "
                f"tự kết nối lại ({stderr.count('Đã kết nối')} lần kết nối) và hoàn tất 15/15 bản tin được broker xác nhận "
                f"(subscriber nhận {len(unique_seqs)} seq duy nhất), thoát mã 0."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-06C: Unreachable port -> ACK_TIMEOUT 10s, exit 2
    # ------------------------------------------------------------------
    def test_06c_unreachable_broker_ack_timeout_exit_2(self):
        started = iso_now()
        t0 = time.monotonic()

        dead_port = get_free_port()
        res = self._run_simulator(
            [
                "--mac", "A1B2C3D4E5F6",
                "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                "--host", "127.0.0.1",
                "--port", str(dead_port),
                "--count", "1",
            ],
            timeout=25.0,
        )
        elapsed = round(time.monotonic() - t0, 3)

        self.assertEqual(res.returncode, 2, f"Phải thoát mã 2, nhận {res.returncode}: {res.stderr}")
        self.assertGreaterEqual(elapsed, 9.5, f"Chưa chờ đủ ACK_TIMEOUT (10s): {elapsed}s")
        self.assertIn("broker xác nhận 0", res.stderr)
        self.assertIn("Chỉ 0/1 telemetry được broker xác nhận trong 10s", res.stderr)

        self._record(
            "TC-OOP6-06C",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=elapsed,
            details={
                "dead_port": dead_port,
                "exit_code": res.returncode,
                "elapsed_sec": elapsed,
                "simulator_stderr": res.stderr,
            },
            actual=(
                f"Chạy --count 1 tới cổng trống 127.0.0.1:{dead_port}: chờ hết ACK_TIMEOUT ({elapsed}s), "
                f"log 'Chỉ 0/1 telemetry được broker xác nhận trong 10s' và thoát mã 2."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-07A: Persistent seq across sequential runs
    # ------------------------------------------------------------------
    def test_07a_seq_persistence_across_runs(self):
        started = iso_now()
        t0 = time.monotonic()

        state_file = self.sim_dir / ".state" / "A1B2C3D4E5F6.seq"
        if state_file.exists():
            state_file.unlink()

        sub = MqttCollector("qa-svc-07a", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(sub.connect().is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)

            r1 = self._run_simulator(
                ["--mac", "A1B2C3D4E5F6", "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"], "--count", "5", "--interval", "0.1"],
                timeout=15.0,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertTrue(state_file.is_file(), "Thiếu tệp trạng thái .state/A1B2C3D4E5F6.seq sau lượt 1")
            saved_after_r1 = int(state_file.read_text(encoding="utf-8").strip())

            r2 = self._run_simulator(
                ["--mac", "A1B2C3D4E5F6", "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"], "--count", "5", "--interval", "0.1"],
                timeout=15.0,
            )
            self.assertEqual(r2.returncode, 0, r2.stderr)
            saved_after_r2 = int(state_file.read_text(encoding="utf-8").strip())

            msgs = sub.wait_messages(10, timeout=5.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
        finally:
            sub.close()

        self.assertEqual(len(msgs), 10)
        seqs = [m["payload"]["seq"] for m in msgs]
        run1_seqs = seqs[:5]
        run2_seqs = seqs[5:]

        self.assertEqual(len(set(seqs)), 10, f"Có seq trùng giữa 2 lượt: {seqs}")
        self.assertEqual(saved_after_r1, run1_seqs[-1] + 1)
        self.assertEqual(run2_seqs[0], saved_after_r1)
        self.assertEqual(saved_after_r2, run2_seqs[-1] + 1)
        for i in range(1, len(seqs)):
            self.assertEqual(seqs[i], seqs[i - 1] + 1)

        self._record(
            "TC-OOP6-07A",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "run1_seqs": run1_seqs,
                "saved_after_run1": saved_after_r1,
                "run2_seqs": run2_seqs,
                "saved_after_run2": saved_after_r2,
                "duplicates": len(seqs) - len(set(seqs)),
            },
            actual=(
                f"Lượt 1 phát seq {run1_seqs[0]}..{run1_seqs[-1]} (lưu .state={saved_after_r1}); "
                f"lượt 2 nối tiếp đúng từ {run2_seqs[0]}..{run2_seqs[-1]} (lưu .state={saved_after_r2}); "
                f"subscriber nhận 10 bản tin, 0 bản trùng seq."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-07B: SIGTERM safety & atomic .state/<MAC>.seq persistence
    # ------------------------------------------------------------------
    def test_07b_sigterm_atomic_state_no_replay(self):
        started = iso_now()
        t0 = time.monotonic()

        state_file = self.sim_dir / ".state" / "A1B2C3D4E5F6.seq"
        if state_file.exists():
            state_file.unlink()

        sub = MqttCollector("qa-svc-07b", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        proc = None
        try:
            self.assertFalse(sub.connect().is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)

            env = os.environ.copy()
            env.pop("MQTT_PASSWORD", None)
            proc = subprocess.Popen(
                [
                    sys.executable, str(self.sim_path),
                    "--mac", "A1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                    "--interval", "0.2",
                ],
                cwd=self.sim_dir,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            pre_msgs = sub.wait_messages(4, timeout=10.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
            self.assertGreaterEqual(len(pre_msgs), 3, "Chưa nhận đủ >= 3 bản tin trước khi gửi SIGTERM")

            proc.send_signal(signal.SIGTERM)
            _, stderr_sig = proc.communicate(timeout=5.0)
            time.sleep(0.3)

            before_msgs = sub.get_messages("aquacare/nodes/A1B2C3D4E5F6/telemetry")
            before_seqs = [m["payload"]["seq"] for m in before_msgs]

            # Kiểm tra tệp state không hỏng và lưu seq_cuối + 1
            self.assertTrue(state_file.is_file(), "Tệp .state/A1B2C3D4E5F6.seq không tồn tại sau SIGTERM")
            raw_state = state_file.read_text(encoding="utf-8").strip()
            self.assertRegex(raw_state, r"^\d+$", f"Tệp state bị hỏng sau SIGTERM: {raw_state!r}")
            saved_seq = int(raw_state)

            logged_seqs = [int(x) for x in re.findall(r"telemetry seq=(\d+)", stderr_sig)]
            max_before = max(before_seqs + logged_seqs)
            self.assertGreaterEqual(saved_seq, max_before + 1)

            # Chạy lại cùng MAC, xác nhận không phát lại bất kỳ seq cũ nào
            r_after = self._run_simulator(
                ["--mac", "A1B2C3D4E5F6", "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"], "--count", "3", "--interval", "0.1"],
                timeout=15.0,
            )
            self.assertEqual(r_after.returncode, 0, r_after.stderr)

            all_msgs = sub.wait_messages(len(before_msgs) + 3, timeout=5.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
            after_seqs = [m["payload"]["seq"] for m in all_msgs[len(before_msgs):]]
        finally:
            if proc and proc.poll() is None:
                proc.kill()
                proc.wait()
            sub.close()

        self.assertEqual(len(after_seqs), 3)
        self.assertEqual(after_seqs[0], saved_seq)
        replayed = set(before_seqs).intersection(after_seqs)
        self.assertEqual(len(replayed), 0, f"Phát lại seq cũ sau SIGTERM: {replayed}")

        self._record(
            "TC-OOP6-07B",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={
                "before_sigterm_seqs": before_seqs,
                "sigterm_returncode": proc.returncode,
                "state_file_value": saved_seq,
                "after_restart_seqs": after_seqs,
                "replayed_seqs": sorted(replayed),
            },
            actual=(
                f"Gửi SIGTERM sau {len(before_seqs)} bản tin (seq={before_seqs[0]}..{before_seqs[-1]}): "
                f".state/A1B2C3D4E5F6.seq hợp lệ = {saved_seq} (seq_cuối+1); "
                f"chạy lại phát {after_seqs}, không phát lại bất kỳ seq cũ nào (trùng=0)."
            ),
        )

    # ------------------------------------------------------------------
    # TC-OOP6-07C: Explicit --seq-start 1000
    # ------------------------------------------------------------------
    def test_07c_seq_start_override(self):
        started = iso_now()
        t0 = time.monotonic()

        sub = MqttCollector("qa-svc-07c", "svc-iot-device", DEV_ACCOUNTS["svc-iot-device"])
        try:
            self.assertFalse(sub.connect().is_failure)
            self.assertFalse(sub.subscribe("aquacare/nodes/A1B2C3D4E5F6/telemetry", qos=1)[0].is_failure)

            res = self._run_simulator(
                [
                    "--mac", "A1B2C3D4E5F6",
                    "--password", DEV_ACCOUNTS["A1B2C3D4E5F6"],
                    "--seq-start", "1000",
                    "--count", "3",
                    "--interval", "0.1",
                ],
                timeout=15.0,
            )
            msgs = sub.wait_messages(3, timeout=5.0, topic_filter="aquacare/nodes/A1B2C3D4E5F6/telemetry")
        finally:
            sub.close()

        self.assertEqual(res.returncode, 0, res.stderr)
        seqs = [m["payload"]["seq"] for m in msgs]
        self.assertEqual(seqs, [1000, 1001, 1002])

        self._record(
            "TC-OOP6-07C",
            status="PASSED",
            started_at=started,
            finished_at=iso_now(),
            duration=round(time.monotonic() - t0, 3),
            details={"exit_code": res.returncode, "seqs": seqs},
            actual=f"Truyền --seq-start 1000: bản tin đầu tiên mang đúng seq=1000, dãy nhận được {seqs}, thoát mã 0.",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
