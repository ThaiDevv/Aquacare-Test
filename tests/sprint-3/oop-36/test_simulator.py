import itertools
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from queue import Empty, Queue
from unittest.mock import patch

import paho.mqtt.client as mqtt

SOURCE = Path(os.environ.get("AQUACARE_OOSD", Path(__file__).resolve().parents[3]))
ROOT = SOURCE.resolve() / "tools/node-simulator"
if not (ROOT / "node.py").is_file():
    raise RuntimeError("Set AQUACARE_OOSD to the OOSD checkout containing OOP-36")
sys.path.insert(0, str(ROOT))
from node import Node

MAC = "A1B2C3D4E5F6"
OTHER = "B1B2C3D4E5F6"
BROKER = os.getenv("MOSQUITTO") or shutil.which("mosquitto")


class StateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.node = Node(self.directory, MAC, 1)

    def test_temporary_file_lock(self):
        replace = os.replace
        with patch(
            "node.os.replace", side_effect=[PermissionError(), PermissionError(), None]
        ) as move:
            self.node.save()
            self.assertEqual(move.call_count, 3)
            replace(*move.call_args.args)
        self.assertEqual(Node(self.directory, MAC).data, self.node.data)

    def test_full_history_keeps_duplicate_protection(self):
        node = Node(self.directory, MAC, max_commands=1)
        cmd = '{"commandId":"a","cmd":"SET_MASK","adcMask":3}'
        self.assertEqual(node.command(cmd)["status"], "APPLIED")
        node = Node(self.directory, MAC, max_commands=1)
        other = '{"commandId":"b","cmd":"SET_MASK","adcMask":0}'
        self.assertEqual(node.command(other)["status"], "REJECTED_LOCAL")
        self.assertEqual(node.command(cmd)["status"], "DUPLICATE")
        self.assertEqual(node.data["commands"], ["a"])
        self.assertEqual(node.data["mask"], 3)

    def test_full_buffer_preserves_unconfirmed_batch(self):
        node = Node(self.directory, MAC, 1, max_records=2)
        node.sample({"PH": 7}, "2026-01-01T00:00:00Z")
        batch = node.batch(1)
        node.sample({"PH": 8}, "2026-01-01T00:00:05Z")
        self.assertIsNone(node.sample({"PH": 9}, "2026-01-01T00:00:10Z"))
        node = Node(self.directory, MAC, max_records=2)
        self.assertEqual(node.batch(2), batch)
        node.confirm()
        self.assertEqual(node.sample({"PH": 6}, "2026-01-01T00:00:15Z")["seq"], 3)
        self.assertEqual([r["seq"] for r in node.batch(2)["records"]], [2, 3])

    def test_invalid_json_constants(self):
        node = self.node
        for constant in ("NaN", "Infinity", "-Infinity"):
            raw = (
                '{"cmd":"RELAY","commandId":"bad","relay":"AERATOR",'
                '"on":true,"extra":[' + constant + "]}"
            )
            self.assertIsNone(node.command(raw))
            self.assertFalse(node.data["relays"]["AERATOR"])
            self.assertNotIn("bad", node.data["commands"])

    def test_commands(self):
        for raw in [b"{", b"[]", b"{}", b"\xff"]:
            self.assertIsNone(self.node.command(raw))
        for i, fields in enumerate(
            [{"cmd": "SET_MASK", "adcMask": v} for v in (-1, 16, True, 1.5)]
            + [{"cmd": "RELAY", "relay": "PUMP", "on": 1}, {"cmd": "FEED"}]
        ):
            ack = self.node.command(json.dumps(dict(fields, commandId=str(i))))
            self.assertEqual(ack["status"], "REJECTED_LOCAL")
        self.assertEqual(self.node.data["mask"], 15)
        for key in ("PUMP", "AERATOR"):
            cmd = {"cmd": "RELAY", "commandId": key, "relay": key, "on": True}
            self.assertEqual(self.node.command(json.dumps(cmd))["status"], "APPLIED")
            self.node = Node(self.directory, MAC)
            cmd["on"] = False
            self.assertEqual(self.node.command(json.dumps(cmd))["status"], "DUPLICATE")
            self.assertTrue(self.node.data["relays"][key])

    def test_30_minutes_and_restart_during_sync(self):
        self.node.command('{"cmd":"SET_MASK","commandId":"m","adcMask":5}')
        self.node = Node(self.directory, MAC)
        for sec in range(0, 1800, 5):
            record = self.node.sample(
                {"PH": 7, "TDS": 350, "TEMP": 28, "LEVEL": 80}, sec
            )
            self.assertEqual(record["readings"], {"PH": 7, "TEMP": 28})
        received = []
        while self.node.data["records"]:
            batch = self.node.batch(50)
            self.node = Node(self.directory, MAC)
            self.assertEqual(batch, self.node.batch(20))
            received.extend(batch["records"])
            self.node.confirm()
        self.assertEqual([r["seq"] for r in received], list(range(1, 361)))
        self.assertEqual([r["recordedAt"] for r in received], list(range(0, 1800, 5)))
        self.assertEqual(Node(self.directory, MAC).data["seq"], 361)


@unittest.skipUnless(BROKER, "Cần Mosquitto trên PATH hoặc biến MOSQUITTO")
class BrokerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name in ("node.py", "simulator.py"):
            shutil.copy(ROOT / name, self.dir)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.conf = self.dir / "test.conf"
        self.conf.write_text(
            f"listener {self.port} 127.0.0.1\nallow_anonymous false\npassword_file passwd\nacl_file acl\n"
        )
        for name in ("passwd", "acl"):
            shutil.copy(ROOT.parents[1] / "deploy/mosquitto" / name, self.dir)
        self.messages = Queue()
        self.start_broker()

    def launch(self, *args):
        proc = subprocess.Popen(args, cwd=self.dir, stdout=subprocess.DEVNULL)
        self.addCleanup(proc.wait, 5)
        self.addCleanup(proc.kill)
        return proc

    def start_broker(self):
        self.broker = self.launch(BROKER, "-c", "test.conf")
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv5
        )
        self.client.username_pw_set("svc-iot-device", "iot-dev-pass")
        self.acks = []

        def observe(c, u, msg):
            if msg.topic.endswith("/ack"):
                self.acks.append(msg.topic)
            self.messages.put((msg.topic, msg.payload))

        self.client.on_message = observe
        for _ in range(50):
            try:
                self.client.connect("127.0.0.1", self.port)
                break
            except ConnectionRefusedError:
                time.sleep(0.02)
        self.client.loop_start()
        self.addCleanup(self.client.loop_stop)
        self.addCleanup(self.client.disconnect)
        self.client.subscribe("aquacare/nodes/#", qos=1)

    def board(self, mac, *flags):
        return self.launch(
            sys.executable,
            "simulator.py",
            "--mac",
            mac,
            "--password",
            "sim-dev-pass",
            "--host",
            "127.0.0.1",
            "--port",
            str(self.port),
            "--interval",
            ".1",
            *flags,
        )

    def receive(self, suffix, mac=MAC, timeout=6):
        end = time.monotonic() + timeout
        while True:
            topic, payload = self.messages.get(timeout=max(0, end - time.monotonic()))
            if topic == f"aquacare/nodes/{mac}/{suffix}":
                return json.loads(payload)

    def send(self, raw, mac=MAC):
        self.client.publish(
            f"aquacare/nodes/{mac}/commands", raw, qos=1
        ).wait_for_publish(2)

    def test_all_channels_off(self):
        node = Node(self.dir / ".state", MAC, 1)
        node.command('{"commandId":"off","cmd":"SET_MASK","adcMask":0}')
        self.assertIsNone(node.sample({"PH": 7}, "2026-01-01T00:00:00Z"))
        self.assertFalse(node.data["records"])
        board = self.board(MAC, "--count", "1")
        self.receive("heartbeat")
        with self.assertRaises(Empty):
            self.messages.get(timeout=0.35)
        self.send('{"commandId":"on","cmd":"SET_MASK","adcMask":1}')
        self.assertEqual(self.receive("ack")["status"], "APPLIED")
        record = self.receive("telemetry")
        self.assertEqual(record["seq"], 1)
        self.assertEqual(set(record["readings"]), {"PH"})
        self.assertEqual(board.wait(5), 0)

    def test_mixed_queue_keeps_topics_after_restart(self):
        node = Node(self.dir / ".state", MAC, 1)
        for online in (False, True, False):
            node.sample({"PH": 7}, "2026-01-01T00:00:00Z", online=online)
        board = self.board(MAC, "--count", "1")
        for seq, expected in enumerate(
            ("offline-sync", "telemetry", "offline-sync", "telemetry"), 1
        ):
            topic, raw = self.messages.get(timeout=5)
            while topic.endswith("/heartbeat"):
                topic, raw = self.messages.get(timeout=5)
            self.assertEqual(topic, f"aquacare/nodes/{MAC}/{expected}")
            payload = json.loads(raw)
            records = payload["records"] if expected == "offline-sync" else [payload]
            self.assertEqual([r["seq"] for r in records], [seq])
        self.assertEqual(board.wait(5), 0)

    def test_fast_online_samples(self):
        board = self.board(
            MAC, "--interval", ".01", "--count", "70", "--seq-start", "1"
        )
        received = []
        while len(received) < 70:
            topic, raw = self.messages.get(timeout=5)
            if topic.endswith("/heartbeat"):
                continue
            self.assertEqual(topic, f"aquacare/nodes/{MAC}/telemetry")
            received.append(json.loads(raw)["seq"])
        self.assertEqual(received, list(range(1, 71)))
        self.assertEqual(board.wait(5), 0)

    def test_interrupt_after_one_puback(self):
        # Raise SIGINT in the main thread without interrupting the test runner.
        script = """
import signal
import simulator
confirm = simulator.Node.confirm
def interrupt(node):
    confirm(node)
    signal.raise_signal(signal.SIGINT)
simulator.Node.confirm = interrupt
simulator.main()
"""
        for count, expected in [(100, 2), (0, 0)]:
            board = self.launch(
                sys.executable,
                "-c",
                script,
                "--mac",
                MAC,
                "--host",
                "127.0.0.1",
                "--port",
                str(self.port),
                "--password",
                "sim-dev-pass",
                "--count",
                str(count),
            )
            self.receive("telemetry")
            self.assertEqual(board.wait(5), expected)

    def test_two_nodes_and_ack(self):
        board = self.board(MAC, "--ack-delay", ".2")
        self.board(OTHER, "--no-ack")
        self.receive("telemetry")
        self.receive("telemetry", OTHER)
        self.send("{")
        self.send('{"commandId":"bad","cmd":"SET_MASK","adcMask":16}')
        self.assertEqual(
            self.receive("ack"), {"commandId": "bad", "status": "REJECTED_LOCAL"}
        )
        cmd = '{"commandId":"r","cmd":"RELAY","relay":"PUMP","on":true}'
        for status in ("APPLIED", "DUPLICATE"):
            start = time.monotonic()
            self.send(cmd)
            self.assertEqual(self.receive("ack"), {"commandId": "r", "status": status})
            self.assertGreaterEqual(time.monotonic() - start, 0.19)
        mask = '{"commandId":"m","cmd":"SET_MASK","adcMask":1}'
        self.send(mask)
        self.assertEqual(self.receive("ack"), {"commandId": "m", "status": "APPLIED"})
        self.assertEqual(set(self.receive("telemetry")["readings"]), {"PH"})
        self.assertEqual(len(self.receive("telemetry", OTHER)["readings"]), 4)
        self.send(mask, OTHER)
        for _ in range(3):
            readings = self.receive("telemetry", OTHER)["readings"]
        self.assertEqual(set(readings), {"PH"})
        self.assertNotIn(f"aquacare/nodes/{OTHER}/ack", self.acks)
        board.kill()
        board.wait(5)
        self.board(MAC)
        self.assertEqual(set(self.receive("telemetry")["readings"]), {"PH"})

    def test_sampling_resumes_after_full_buffer(self):
        board = self.board(
            MAC,
            "--drop-after",
            "0",
            "--drop",
            ".45",
            "--max-records",
            "2",
            "--count",
            "3",
            "--seq-start",
            "1",
        )
        batch = self.receive("offline-sync")
        self.assertEqual([r["seq"] for r in batch["records"]], [1, 2])
        self.assertEqual(self.receive("telemetry")["seq"], 3)
        self.assertEqual(board.wait(5), 0)

    def test_restart_without_puback(self):
        node = Node(self.dir / ".state", MAC, 1)
        node.sample({"PH": 7}, "2026-01-01T00:00:00Z")
        original = node.batch(50)
        board = self.board(MAC, "--count", "1")
        self.assertEqual(self.receive("offline-sync"), original)
        self.assertEqual(self.receive("telemetry")["seq"], 2)
        self.assertEqual(board.wait(5), 0)

    def test_drop_and_repeat(self):
        board = self.board(
            MAC,
            "--drop-after",
            "0",
            "--drop",
            ".55",
            "--count",
            "6",
            "--batch-size",
            "2",
            "--repeat-batch",
            "--seq-start",
            "1",
        )
        records = []
        for _ in range(3):
            batch = self.receive("offline-sync")
            self.assertEqual(batch, self.receive("offline-sync"))
            records.extend(batch["records"])
        self.assertEqual([r["seq"] for r in records], list(range(1, 7)))
        self.assertEqual(board.wait(5), 0)

    def test_invalid_json_over_mqtt(self):
        self.board(MAC)
        self.receive("telemetry")
        for constant in ("NaN", "Infinity", "-Infinity"):
            self.send(
                '{"cmd":"RELAY","commandId":"r","relay":"AERATOR",'
                '"on":true,"extra":' + constant + "}"
            )
        self.send('{"cmd":"SET_MASK","commandId":"barrier","adcMask":15}')
        self.assertEqual(
            self.receive("ack"), {"commandId": "barrier", "status": "APPLIED"}
        )
        self.send('{"cmd":"RELAY","commandId":"r","relay":"AERATOR","on":true}')
        self.assertEqual(self.receive("ack"), {"commandId": "r", "status": "APPLIED"})

    def test_interrupted_sync(self):
        self.check_interrupted_sync(".12", ".6")

    def test_drop_longer_than_count_timeout(self):
        self.check_interrupted_sync(".05", "12")

    def check_interrupted_sync(self, after, duration):
        node = Node(self.dir / ".state", MAC, 1)
        for i in range(360):
            node.sample({"PH": 7}, f"2026-01-01T00:{i // 12:02}:{i % 12 * 5:02}Z")
        board = self.board(
            MAC,
            "--count",
            "1",
            "--drop-after",
            after,
            "--drop",
            duration,
            "--batch-size",
            "1",
        )
        received = []
        times = []
        while len(received) < 360:
            batch = self.receive("offline-sync", timeout=float(duration) + 6)
            times.append(time.monotonic())
            received.extend(r["seq"] for r in batch["records"])
        self.assertGreater(
            max(b - a for a, b in itertools.pairwise(times)), float(duration) - 0.15
        )
        self.assertEqual(received, list(range(1, 361)))
        self.assertEqual(self.receive("telemetry")["seq"], 361)
        self.assertEqual(board.wait(5), 0)
        self.assertFalse(Node(self.dir / ".state", MAC).data["records"])
