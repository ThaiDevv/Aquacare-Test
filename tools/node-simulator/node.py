import json
import logging
import os
import time
from uuid import uuid4

log = logging.getLogger("node-simulator")
CHANNEL_BITS = {"PH": 1, "TDS": 2, "TEMP": 4, "LEVEL": 8}


def reject_constant(value):
    raise ValueError(f"Hằng số ngoài chuẩn JSON: {value}")


class Node:
    """Một luồng ghi trạng thái, bao gồm cả lô đang chờ PUBACK."""

    def __init__(
        self, directory, mac, seq_start=None, *, max_records=4096, max_commands=4096
    ):
        self.max_records = max_records
        self.max_commands = max_commands
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / f"{mac}.json"
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf8"))
        else:
            legacy = directory / f"{mac}.seq"
            seq = int(legacy.read_text()) if legacy.exists() else int(time.time())
            self.data = {
                "seq": seq,
                "mask": 15,
                "relays": {"PUMP": False, "AERATOR": False},
                "commands": [],
                "records": [],
                "batch": None,
            }
        if seq_start is not None:
            if self.data["records"] and seq_start < self.data["seq"]:
                raise ValueError("Không thể lùi seq khi còn số đo chờ gửi")
            self.data["seq"] = seq_start

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, allow_nan=False), encoding="utf8")
        # Windows có thể tạm khóa file đích khi tiến trình khác đang đọc.
        for attempt in range(6):
            try:
                os.replace(tmp, self.path)
                return
            except PermissionError:
                if attempt == 5:
                    raise
                time.sleep(0.01 * 2**attempt)

    def command(self, raw):
        try:
            cmd = json.loads(raw, parse_constant=reject_constant)
        except (ValueError, RecursionError):
            log.warning("Lệnh không phải JSON hợp lệ")
            return
        cid = cmd.get("commandId") if isinstance(cmd, dict) else None
        if not isinstance(cid, str) or not cid.strip():
            log.warning("Thiếu commandId hợp lệ")
            return
        mask, relay, on = cmd.get("adcMask"), cmd.get("relay"), cmd.get("on")
        if cid in self.data["commands"]:
            return {"commandId": cid, "status": "DUPLICATE"}
        if len(self.data["commands"]) >= self.max_commands or len(cid) > 256:
            return {
                "commandId": cid,
                "status": "REJECTED_LOCAL",
                "detail": "Command history full or commandId exceeds 256 characters",
            }
        status = "APPLIED"
        if cmd.get("cmd") == "SET_MASK" and type(mask) is int and 0 <= mask <= 15:
            self.data["mask"] = mask
        elif (
            cmd.get("cmd") == "RELAY"
            and relay in ("PUMP", "AERATOR")
            and isinstance(on, bool)
        ):
            self.data["relays"][relay] = on
        else:
            status = "REJECTED_LOCAL"
        self.data["commands"].append(cid)
        self.save()
        return {"commandId": cid, "status": status}

    def sample(self, readings, timestamp, *, online=False):
        active = {
            k: v for k, v in readings.items() if self.data["mask"] & CHANNEL_BITS[k]
        }
        if not active:
            return None
        if len(self.data["records"]) >= self.max_records:
            log.warning("Bộ đệm đầy, tạm ngừng lấy mẫu đến khi gửi bù được")
            return None
        record = {"seq": self.data["seq"], "recordedAt": timestamp, "readings": active}
        self.data["seq"] += 1
        # Giữ topic qua restart. Mẫu cũ chưa có nhãn vẫn được gửi bù.
        self.data["records"].append({"telemetry": record} if online else record)
        self.save()
        return record

    def batch(self, size):
        if not self.data["batch"]:
            records = []
            for record in self.data["records"][:size]:
                if "telemetry" in record:
                    break
                records.append(record)
            if not records:
                raise ValueError("Không có mẫu ngoại tuyến ở đầu hàng đợi")
            self.data["batch"] = {
                "batchId": str(uuid4()),
                "records": records,
            }
            self.save()
        return self.data["batch"]

    def confirm(self):
        batch = self.data["batch"]
        del self.data["records"][: len(batch["records"]) if batch else 1]
        self.data["batch"] = None
        self.save()
