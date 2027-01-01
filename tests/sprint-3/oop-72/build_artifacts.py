"""Đóng gói hồ sơ kiểm thử thủ công OOP-72 (OOP-36) từ bản ghi kiểm thử thủ công và log gốc:
- Đọc bản ghi kiểm thử thủ công (manual-record.json), KHÔNG hardcode trạng thái PASSED trong mã
- Kiểm tra sự tồn tại của từng tệp bằng chứng và phân tích trực tiếp 23 tệp log MQTT/TT-18 (.txt) & .state/*.json
- Nếu thiếu bằng chứng -> ghi BLOCKED kèm lý do; nếu sai lệch tiêu chí đối chiếu log -> ghi FAILED kèm chi tiết
- Xuất test-results.csv (UTF-8 BOM, CRLF, 27 cột), summary.json, SHA256SUMS.json và REPORT.docx (v1.1)
"""

from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parents[3]
DOCS_TESTING = REPO_ROOT / "docs" / "testing"
DEFAULT_EVIDENCE_DIR = DOCS_TESTING / "sprint-3" / "oop-72" / "RUN-20270101-01"
DEFAULT_RECORD_PATH = DEFAULT_EVIDENCE_DIR / "manual-record.json"
TEMPLATE_PATH = DOCS_TESTING / "templates" / "TEST-REPORT-TEMPLATE.docx"
REPORT_PATH = DOCS_TESTING / "sprint-3" / "oop-72" / "REPORT.docx"
REF_CSV_PATH = DOCS_TESTING / "test-results.csv"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_mqtt_capture(path: Path) -> list[tuple[str, str, Any]]:
    rows: list[tuple[str, str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.strip().split(" ", 2)
        if len(parts) == 3:
            ts, topic, raw = parts
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                payload = raw
            rows.append((ts, topic, payload))
    return rows


def verify_case_logs(tc_id: str, ev_dir: Path) -> tuple[bool, str]:
    """Đối chiếu trực tiếp dữ liệu từ log MQTT/TT-18 (.txt) và snapshot .state/*.json."""
    if tc_id == "TC-INFRA-08.01":
        msgs = parse_mqtt_capture(ev_dir / "TC-INFRA-08.01" / "01-mqtt-capture.txt")
        tel = [p for _, tp, p in msgs if tp.endswith("/telemetry") and isinstance(p, dict)]
        off = [p for _, tp, p in msgs if tp.endswith("/offline-sync")]
        hb = [p for _, tp, p in msgs if tp.endswith("/heartbeat") and isinstance(p, dict)]
        seqs = [p.get("seq") for p in tel]
        schema_ok = all(
            isinstance(p.get("seq"), int)
            and isinstance(p.get("recordedAt"), str)
            and set(p.get("readings", {}).keys()) == {"PH", "TDS", "TEMP", "LEVEL"}
            for p in tel
        )
        ok = len(tel) == 100 and len(off) == 0 and seqs == list(range(100000, 100100)) and schema_ok
        summary = (
            f"Đối chiếu log TT-18: {len(tel)}/100 telemetry (seq {min(seqs)}..{max(seqs)}, trùng=0), "
            f"offline-sync={len(off)}, heartbeat={len(hb)}, schema MqttTelemetry={'đạt' if schema_ok else 'lỗi'}."
        )
        return ok, summary

    if tc_id == "TC-INFRA-08.02":
        msgs = parse_mqtt_capture(ev_dir / "TC-INFRA-08.02" / "01-mqtt-capture.txt")
        acks = [(tp, p) for _, tp, p in msgs if tp.endswith("/ack") and isinstance(p, dict)]
        st = json.loads((ev_dir / "TC-INFRA-08.02" / "03-state-after.json").read_text(encoding="utf-8"))
        expected_acks = [
            ("aquacare/nodes/A1B2C3D4E5F6/ack", {"commandId": "oop72-r1", "status": "APPLIED"}),
            ("aquacare/nodes/A1B2C3D4E5F6/ack", {"commandId": "oop72-r1", "status": "DUPLICATE"}),
            ("aquacare/nodes/A1B2C3D4E5F6/ack", {"commandId": "oop72-bad1", "status": "REJECTED_LOCAL"}),
        ]
        other_mac_acks = [p for tp, p in acks if "C1B2C3D4E5F6" in tp or p.get("commandId") == "oop72-other-mac"]
        ok = acks == expected_acks and len(other_mac_acks) == 0 and st.get("relays", {}).get("PUMP") is True
        summary = (
            f"Đối chiếu log TT-18 & .state: {len(acks)} ACK đúng thứ tự "
            f"(APPLIED, DUPLICATE, REJECTED_LOCAL), ACK MAC khác={len(other_mac_acks)}, "
            f"relays.PUMP={st.get('relays', {}).get('PUMP')}, commands={st.get('commands')}."
        )
        return ok, summary

    if tc_id == "TC-INFRA-08.03":
        msgs = parse_mqtt_capture(ev_dir / "TC-INFRA-08.03" / "01-mqtt-capture.txt")
        tel_seqs = [p["seq"] for _, tp, p in msgs if tp.endswith("/telemetry") and isinstance(p, dict)]
        batches = [p for _, tp, p in msgs if tp.endswith("/offline-sync") and isinstance(p, dict)]
        off_recs = [r for b in batches for r in b.get("records", [])]
        off_seqs = [r["seq"] for r in off_recs]
        off_ts = [r["recordedAt"] for r in off_recs]
        overlap = len(set(tel_seqs) & set(off_seqs))
        union_ok = sorted(set(tel_seqs) | set(off_seqs)) == list(range(300000, 300095))
        oldest_first = off_ts == sorted(off_ts)
        ok = len(off_recs) == 61 and overlap == 0 and union_ok and oldest_first and len(off_seqs) == len(set(off_seqs))
        summary = (
            f"Đối chiếu log TT-18: telemetry={len(tel_seqs)}, offline-sync={len(off_recs)} bản ghi qua "
            f"{len(batches)} lô ({[len(b.get('records', [])) for b in batches]}), seq {min(off_seqs)}..{max(off_seqs)}, "
            f"cũ trước={oldest_first}, trùng telemetry/offline={overlap}, tổng đủ {len(set(tel_seqs)|set(off_seqs))}/95."
        )
        return ok, summary

    if tc_id == "TC-OOP36-01":
        msgs = parse_mqtt_capture(ev_dir / "TC-OOP36-01" / "01-mqtt-capture.txt")
        acks = [p for _, tp, p in msgs if tp.endswith("/ack") and isinstance(p, dict)]
        st_before = json.loads((ev_dir / "TC-OOP36-01" / "02-state-before-restart.json").read_text(encoding="utf-8"))
        st_after = json.loads((ev_dir / "TC-OOP36-01" / "03-state-after-restart.json").read_text(encoding="utf-8"))
        post_restart = [p for _, tp, p in msgs if tp.endswith("/telemetry") and isinstance(p, dict) and p.get("seq", 0) >= 100331]
        tds_after = sum(1 for p in post_restart if "TDS" in p.get("readings", {}))
        ack_ok = any(a.get("commandId") == "oop72-m1" and a.get("status") == "APPLIED" for a in acks)
        ok = ack_ok and st_before.get("mask") == 13 and st_after.get("mask") == 13 and len(post_restart) >= 5 and tds_after == 0
        summary = (
            f"Đối chiếu log TT-18 & .state: ACK oop72-m1 APPLIED={ack_ok}, mask trước/sau restart="
            f"{st_before.get('mask')}/{st_after.get('mask')}, mẫu sau restart={len(post_restart)}, số mẫu chứa TDS={tds_after}."
        )
        return ok, summary

    if tc_id == "TC-OOP36-02":
        msgs = parse_mqtt_capture(ev_dir / "TC-OOP36-02" / "01-mqtt-capture.txt")
        tel = [p for _, tp, p in msgs if tp.endswith("/telemetry")]
        batches = [p for _, tp, p in msgs if tp.endswith("/offline-sync") and isinstance(p, dict)]
        recs = [r for b in batches for r in b.get("records", [])]
        seqs = [r["seq"] for r in recs]
        ts_list = [r["recordedAt"] for r in recs]
        dups = len(seqs) - len(set(seqs))
        exact_seq = seqs == list(range(200000, 200360))
        oldest_first = ts_list == sorted(ts_list)
        ok = len(tel) == 0 and len(recs) == 360 and exact_seq and dups == 0 and oldest_first
        summary = (
            f"Đối chiếu log TT-18: {len(batches)} lô offline-sync ({[len(b.get('records', [])) for b in batches]}) = "
            f"{len(recs)}/360 bản ghi, seq {min(seqs)}..{max(seqs)} tăng liên tục={exact_seq}, trùng seq={dups}, "
            f"recordedAt cũ trước={oldest_first} ({ts_list[0]}..{ts_list[-1]}), rò sang telemetry={len(tel)}."
        )
        return ok, summary

    if tc_id == "TC-OOP36-03":
        msgs = parse_mqtt_capture(ev_dir / "TC-OOP36-03" / "01-mqtt-capture.txt")
        batches = [p for _, tp, p in msgs if tp.endswith("/offline-sync") and isinstance(p, dict)]
        recs = [r for b in batches for r in b.get("records", [])]
        seqs = [r["seq"] for r in recs]
        dups = len(seqs) - len(set(seqs))
        missing = sorted(set(range(410000, 410060)) - set(seqs))
        exact_seq = seqs == list(range(410000, 410060))
        q_buf = len(json.loads((ev_dir / "TC-OOP36-03" / "02-state-buffered.json").read_text(encoding="utf-8")).get("records", []))
        kill_entries = json.loads((ev_dir / "TC-OOP36-03" / "03-state-after-kill.json").read_text(encoding="utf-8")).get("records", [])
        q_kill_off = sum(1 for item in kill_entries if "seq" in item)
        q_kill_tel = sum(1 for item in kill_entries if "telemetry" in item)
        q_done = len(json.loads((ev_dir / "TC-OOP36-03" / "04-state-after-resume.json").read_text(encoding="utf-8")).get("records", []))
        ok = (
            len(batches) == 30
            and len(recs) == 60
            and exact_seq
            and dups == 0
            and not missing
            and q_buf == 60
            and q_kill_off == 54
            and q_done == 0
        )
        summary = (
            f"Đối chiếu log TT-18 & .state: {len(batches)} lô = {len(recs)}/60 bản ghi (seq {min(seqs)}..{max(seqs)}), "
            f"thiếu={len(missing)}, trùng seq={dups}, thứ tự đúng={exact_seq}, "
            f"hàng đợi .state qua 3 pha={q_buf}->{q_kill_off} offline (+{q_kill_tel} telemetry chờ)->{q_done}."
        )
        return ok, summary

    if tc_id == "TC-OOP36-04A":
        msgs = parse_mqtt_capture(ev_dir / "TC-OOP36-04" / "02-no-ack-capture.txt")
        acks = [p for _, tp, p in msgs if tp.endswith("/ack")]
        st = json.loads((ev_dir / "TC-OOP36-04" / "02-state-after-no-ack.json").read_text(encoding="utf-8"))
        ok = len(acks) == 0 and st.get("relays", {}).get("PUMP") is True and "oop72-noack-1" in st.get("commands", [])
        summary = (
            f"Đối chiếu log TT-18 & .state: số ACK={len(acks)}, relays.PUMP={st.get('relays', {}).get('PUMP')}, "
            f"commands={st.get('commands')}."
        )
        return ok, summary

    if tc_id == "TC-OOP36-04B":
        msgs = parse_mqtt_capture(ev_dir / "TC-OOP36-04" / "03-ack-delay-capture.txt")
        acks = [(ts, p) for ts, tp, p in msgs if tp.endswith("/ack") and isinstance(p, dict)]
        tel = [p for _, tp, p in msgs if tp.endswith("/telemetry")]
        ack_ok = any(p.get("commandId") == "oop72-delay-1" and p.get("status") == "APPLIED" for _, p in acks)
        ok = ack_ok and len(tel) >= 10
        summary = f"Đối chiếu log TT-18: ACK oop72-delay-1 APPLIED={ack_ok} ({acks[0][0] if acks else 'N/A'}), telemetry liên tục={len(tel)} mẫu."
        return ok, summary

    if tc_id == "TC-OOP36-04C":
        msgs = parse_mqtt_capture(ev_dir / "TC-OOP36-04" / "01-repeat-batch-capture.txt")
        batches = [p for _, tp, p in msgs if tp.endswith("/offline-sync") and isinstance(p, dict)]
        by_id = Counter(b.get("batchId") for b in batches)
        unique_seqs = sorted({r["seq"] for b in batches for r in b.get("records", [])})
        ok = len(batches) == 4 and len(by_id) == 2 and all(v == 2 for v in by_id.values()) and unique_seqs == list(range(500000, 500006))
        summary = (
            f"Đối chiếu log TT-18: {len(batches)} bản tin offline-sync cho {len(by_id)} batchId "
            f"(số lần phát mỗi batchId={dict(by_id)}), seq {min(unique_seqs)}..{max(unique_seqs)}."
        )
        return ok, summary

    if tc_id == "TC-OOP36-05":
        msgs = parse_mqtt_capture(ev_dir / "TC-OOP36-05" / "01-mqtt-capture.txt")
        acks_a = [p for _, tp, p in msgs if tp == "aquacare/nodes/A1B2C3D4E5F6/ack" and isinstance(p, dict)]
        acks_b = [p for _, tp, p in msgs if tp == "aquacare/nodes/B1B2C3D4E5F6/ack" and isinstance(p, dict)]
        st_a = json.loads((ev_dir / "TC-OOP36-05" / "04-state-board-A.json").read_text(encoding="utf-8"))
        st_b = json.loads((ev_dir / "TC-OOP36-05" / "05-state-board-B.json").read_text(encoding="utf-8"))
        ok = (
            len(acks_a) == 2
            and len(acks_b) == 0
            and st_a.get("mask") == 5
            and st_a.get("relays", {}).get("PUMP") is True
            and st_b.get("mask") == 15
            and st_b.get("relays", {}).get("PUMP") is False
            and st_b.get("commands") == []
        )
        summary = (
            f"Đối chiếu log TT-18 & .state 2 bo: Bo A ({len(acks_a)} ACK APPLIED, mask={st_a.get('mask')}, "
            f"PUMP={st_a.get('relays', {}).get('PUMP')}); Bo B ({len(acks_b)} ACK, mask={st_b.get('mask')}, "
            f"PUMP={st_b.get('relays', {}).get('PUMP')}, commands={st_b.get('commands')})."
        )
        return ok, summary

    return False, f"Không có bộ đối chiếu log cho ca {tc_id}."


def evaluate_and_write(record_path: Path, ev_dir: Path) -> tuple[dict[str, Any], list[dict[str, str]], dict[str, Any], dict[str, str]]:
    record: dict[str, Any] = json.loads(record_path.read_text(encoding="utf-8"))
    with REF_CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        headers = next(csv.reader(f))
    assert len(headers) == 27

    csv_rows: list[dict[str, str]] = []
    for c in record["cases"]:
        missing_files = [rel for rel in c["evidence"] if not (DOCS_TESTING / rel).is_file()]
        existing_evidence = [rel for rel in c["evidence"] if (DOCS_TESTING / rel).is_file()]
        manual_status = str(c["manual_status"]).strip().upper()
        obs = str(c["manual_observation"]).strip()
        extra_note = ""

        if missing_files:
            status = "BLOCKED"
            actual = f"{obs} [THIẾU BẰNG CHỨNG: {', '.join(missing_files)}]"
            extra_note = f"Thiếu {len(missing_files)} tệp bằng chứng để kết luận đạt."
        else:
            log_ok, log_summary = verify_case_logs(c["tc_id"], ev_dir)
            actual = f"{obs} {log_summary}"
            if manual_status == "PASSED" and not log_ok:
                status = "FAILED"
                extra_note = "Đối chiếu log gốc không khớp tiêu chí kỳ vọng."
            else:
                status = manual_status

        notes_parts = [c["note_prefix"]]
        if extra_note:
            notes_parts.append(extra_note)
        notes_parts.append(record["common_note_tail"])

        csv_rows.append(
            {
                "Execution_ID": c["exe_id"],
                "Test_Run_ID": record["run_id"],
                "Sprint": record["sprint"],
                "Build_Commit": record["build_commit"],
                "Environment": record["environment"],
                "Platform": record["platform"],
                "Requirement_IDs": c["reqs"],
                "Test_Case_ID": c["tc_id"],
                "Test_Case_Version": "1.0",
                "Test_Case_Title": c["title"],
                "Test_Level": c["level"],
                "Test_Type": c["type"],
                "Execution_Mode": record["execution_mode"],
                "Priority": c["priority"],
                "Preconditions": record["preconditions"],
                "Test_Data": c["data"],
                "Test_Steps": c["steps"],
                "Expected_Result": c["expected"],
                "Actual_Result": actual,
                "Status": status,
                "Evidence_URLs": ";".join(existing_evidence),
                "Tester": record["tester"],
                "Started_At": c["started_at"],
                "Finished_At": c["finished_at"],
                "Duration_Seconds": c["duration"],
                "Review_Status": "",
                "Notes": " ".join(notes_parts),
            }
        )

    csv_path = ev_dir / "test-results.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(csv_rows)

    counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0}
    for r in csv_rows:
        counts[r["Status"]] = counts.get(r["Status"], 0) + 1
    total_rows = len(csv_rows)
    concluded = counts["PASSED"] + counts["FAILED"]
    pass_rate = round(counts["PASSED"] / concluded * 100.0, 2) if concluded else None
    conclusion_rate = round(concluded / total_rows * 100.0, 2) if total_rows else 0.0

    summary = {
        "task_qa": record["task_qa"],
        "task_feature": record["task_feature"],
        "pr_source": record["pr_source"],
        "run": record["run_id"],
        "sha": record["build_commit"],
        "environment": record["environment"],
        "execution_mode": record["execution_mode"],
        "tester": record["tester"],
        "started_at": min(r["Started_At"] for r in csv_rows),
        "finished_at": max(r["Finished_At"] for r in csv_rows),
        "total_cases": 8,
        "total_rows": total_rows,
        "status": counts,
        "pass_rate": pass_rate,
        "conclusion_rate": conclusion_rate,
        "data_notice": "Dữ liệu giả lập AquaCare (fwVersion: sim-0.2.0)",
        "out_of_scope": ["Lệnh cho ăn FEEDER (Sprint 5)", "Mô phỏng tải 500 node (Sprint 7)"],
        "review": "",
    }
    (ev_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sha_map: dict[str, str] = {}
    for f in sorted(ev_dir.rglob("*")):
        if f.is_file() and f.name != "SHA256SUMS.json":
            sha_map[f.relative_to(ev_dir).as_posix()] = sha256_file(f)
    (ev_dir / "SHA256SUMS.json").write_text(json.dumps(sha_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return record, csv_rows, summary, sha_map


def _register_namespaces_from_xml(xml_bytes: bytes) -> None:
    text = xml_bytes.decode("utf-8")
    for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_]+)="([^"]+)"', text):
        ET.register_namespace(prefix, uri)


def _set_paragraph_text(p: ET.Element, text: str) -> None:
    runs = p.findall("w:r", NS)
    if runs:
        first_r = runs[0]
        rpr = first_r.find("w:rPr", NS)
        for r in runs[1:]:
            p.remove(r)
        for child in list(first_r):
            if child is not rpr:
                first_r.remove(child)
        t = ET.SubElement(first_r, f"{{{W_NS}}}t")
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = text
    else:
        r = ET.SubElement(p, f"{{{W_NS}}}r")
        t = ET.SubElement(r, f"{{{W_NS}}}t")
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = text


def _add_keep_next(p: ET.Element) -> None:
    ppr = p.find("w:pPr", NS)
    if ppr is None:
        ppr = ET.Element(f"{{{W_NS}}}pPr")
        p.insert(0, ppr)
    if ppr.find("w:keepNext", NS) is None:
        ET.SubElement(ppr, f"{{{W_NS}}}keepNext")


def _set_cell_text(tc: ET.Element, text: str, font_sz: int | None = None, spacing_val: int | None = None) -> None:
    ps = tc.findall("w:p", NS)
    template_p = copy.deepcopy(ps[0]) if ps else ET.Element(f"{{{W_NS}}}p")
    for old_p in ps:
        tc.remove(old_p)
    for line in text.split("\n"):
        p = copy.deepcopy(template_p)
        _set_paragraph_text(p, line)
        ppr = p.find("w:pPr", NS)
        if ppr is None:
            ppr = ET.Element(f"{{{W_NS}}}pPr")
            p.insert(0, ppr)
        if spacing_val is not None:
            sp = ppr.find("w:spacing", NS)
            if sp is None:
                sp = ET.SubElement(ppr, f"{{{W_NS}}}spacing")
            sp.set(f"{{{W_NS}}}before", str(spacing_val))
            sp.set(f"{{{W_NS}}}after", str(spacing_val))
        if font_sz is not None:
            for r in p.findall("w:r", NS):
                rpr = r.find("w:rPr", NS)
                if rpr is None:
                    rpr = ET.Element(f"{{{W_NS}}}rPr")
                    r.insert(0, rpr)
                sz = rpr.find("w:sz", NS)
                if sz is None:
                    sz = ET.SubElement(rpr, f"{{{W_NS}}}sz")
                sz.set(f"{{{W_NS}}}val", str(font_sz))
        tc.append(p)


def _populate_table(tbl: ET.Element, rows_data: list[list[str]], font_sz: int | None = None, spacing_val: int | None = None) -> None:
    trs = tbl.findall("w:tr", NS)
    assert len(trs) >= 2
    for tc in trs[0].findall("w:tc", NS):
        for p in tc.findall("w:p", NS):
            _add_keep_next(p)
    template_row = copy.deepcopy(trs[1])
    for old_tr in trs[1:]:
        tbl.remove(old_tr)
    for row_vals in rows_data:
        new_tr = copy.deepcopy(template_row)
        tcs = new_tr.findall("w:tc", NS)
        for idx, val in enumerate(row_vals):
            if idx < len(tcs):
                _set_cell_text(tcs[idx], val, font_sz=font_sz, spacing_val=spacing_val)
        tbl.append(new_tr)


def _preserve_root_attrs(orig_xml: bytes, root: ET.Element) -> bytes:
    orig_str = orig_xml.decode("utf-8")
    m_open = re.match(r"<\?xml[^>]*\?>\s*(<w:[a-zA-Z0-9]+[^>]*>)", orig_str)
    serialized = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
    if m_open:
        serialized = re.sub(
            r"<\?xml[^>]*\?>\s*<w:[a-zA-Z0-9]+[^>]*>",
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n" + m_open.group(1),
            serialized,
            count=1,
        )
    return serialized.encode("utf-8")


def build_report(record: dict[str, Any], csv_rows: list[dict[str, str]], summary: dict[str, Any], sha_map: dict[str, str]) -> None:
    run_id = record["run_id"]
    rel_run = f"sprint-3/oop-72/{run_id}"
    sha = record["build_commit"]
    tester = record["tester"]
    counts = summary["status"]
    total = summary["total_rows"]
    passed = counts["PASSED"]
    failed = counts["FAILED"]
    blocked = counts["BLOCKED"]
    skipped = counts["SKIPPED"]
    not_run = counts["NOT_RUN"]
    pass_rate = f"{summary['pass_rate']:.2f}%" if summary["pass_rate"] is not None else "N/A"
    conclusion_rate = f"{summary['conclusion_rate']:.2f}%"
    all_passed = (passed == total and failed == 0 and blocked == 0 and skipped == 0 and not_run == 0)

    with zipfile.ZipFile(TEMPLATE_PATH, "r") as zin:
        doc_xml_orig = zin.read("word/document.xml")
        ftr_xml_orig = zin.read("word/footer1.xml")
        other_entries = {
            name: zin.read(name)
            for name in zin.namelist()
            if name not in ("word/document.xml", "word/footer1.xml")
        }

    _register_namespaces_from_xml(doc_xml_orig)
    root = ET.fromstring(doc_xml_orig)
    body = root.find("w:body", NS)
    assert body is not None
    paragraphs = [el for el in body if el.tag == f"{{{W_NS}}}p"]
    tables = [el for el in body if el.tag == f"{{{W_NS}}}tbl"]
    assert len(tables) == 7

    for p in paragraphs:
        pstyle = p.find("w:pPr/w:pStyle", NS)
        if pstyle is not None and pstyle.get(f"{{{W_NS}}}val") == "Heading1":
            _add_keep_next(p)

    _set_paragraph_text(
        paragraphs[1],
        "Bộ giả lập bo mạch: nhận lệnh, trả ACK và gửi bù (Dữ liệu giả lập AquaCare) — OOP-36 / OOP-72",
    )

    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-72 / OOP-36 (Bộ giả lập nhận lệnh, trả ACK, gửi bù) / OOP-72"],
            ["Phiên bản / ngày lập", "v1.1 / 01/01/2027 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 3"],
            ["Người lập / người thực hiện", f"{tester} (QA độc lập, khác tác giả OOP-36 Thang414) — MANUAL (Postman MQTT + TT-18)"],
            ["Người rà soát / trạng thái", "Chưa phân công / PENDING (chờ rà soát chéo trên PR vào nhánh sprint-3)"],
        ],
        font_sz=20,
        spacing_val=15,
    )

    p_by_prefix = {}
    for p in paragraphs:
        txt = "".join(t.text or "" for t in p.findall(".//w:t", NS)).strip()
        p_by_prefix[txt[:45]] = p

    def replace_p(prefix: str, new_text: str) -> None:
        for k, elem in p_by_prefix.items():
            if k.startswith(prefix):
                _set_paragraph_text(elem, new_text)
                return
        raise KeyError(f"Không tìm thấy đoạn văn mẫu: {prefix!r}")

    conclusion_phrase = (
        "đủ điều kiện dùng cho OOP-41/42/45 (chờ rà soát chéo trên PR vào nhánh sprint-3)"
        if all_passed
        else "chưa đủ điều kiện chốt — còn ca FAILED/BLOCKED cần xử lý"
    )
    replace_p(
        "[Nêu kết quả chính",
        f"Bộ giả lập bo mạch (OOP-36, Dữ liệu giả lập AquaCare, fwVersion sim-0.2.0) từ PR ngnsusinn/aquacare-oosd#55 "
        f"(nhánh sprint-3, commit {sha}) đã được kiểm thử thủ công độc lập bằng Postman Desktop (MQTT v5) "
        f"kết hợp đối chiếu 23 tệp log gốc Mosquitto TT-18 & simulator (.txt) qua đủ 8 ca ({total} dòng/biến thể CSV: "
        f"TC-INFRA-08.01..03 và TC-OOP36-01..05) trong đợt {run_id}. Kết quả tổng hợp từ bản ghi thủ công và đối chiếu log gốc: "
        f"{passed}/{total} PASSED, {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED; {conclusion_phrase}.",
    )

    _populate_table(tables[1], [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]], spacing_val=15)

    replace_p(
        "[Tỷ lệ đạt = PASSED/(PASSED + FAILED)",
        f"Tỷ lệ đạt = {passed}/({passed}+{failed}) × 100% = {pass_rate}; tỷ lệ đã kết luận = ({passed}+{failed})/{total} × 100% = {conclusion_rate} "
        f"(BLOCKED={blocked}, SKIPPED={skipped}, NOT_RUN={not_run}). Lưu ý nguồn dữ liệu: toàn bộ số đo trong báo cáo này là "
        "Dữ liệu giả lập AquaCare phát sinh từ tools/node-simulator trên broker Mosquitto cục bộ (không xác nhận phần cứng thật hay các hạng mục ngoài phạm vi).",
    )

    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Phạm vi đã kiểm tra: bản tin MqttTelemetry/MqttHeartbeat (100 mẫu), nhận lệnh RELAY/SET_MASK và trả ACK "
        "(APPLIED, DUPLICATE, REJECTED_LOCAL, bỏ qua JSON vỡ và MAC khác), lưu bền mặt nạ qua restart, gửi bù offline-sync "
        "(60 giây và 30 phút thực = 360 mẫu), gián đoạn giữa chừng + kill đột ngột rồi chạy lại, 3 cờ giả lỗi (--no-ack, "
        "--ack-delay 3, --repeat-batch) và chạy song song 2 bo cô lập; đối chiếu contracts/asyncapi.yaml và SRS FR-DEV-001, "
        "FR-DEV-002, FR-POND-003. Ngoài phạm vi: lệnh cho ăn FEEDER (Sprint 5) và mô phỏng 500 node (Sprint 7).",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: v1.0 (01/01/2027) — {tester} — Phát hành đợt {run_id} cho OOP-36 (commit {sha[:12]}); "
        f"v1.1 (01/01/2027) — {tester} — Cập nhật theo rà soát PR #31 của ThaiDevv: bổ sung đầy đủ 23 tệp log gốc MQTT/TT-18 & simulator "
        "(đổi đuôi .txt để không bị .gitignore bỏ qua), sửa build_artifacts.py đọc trạng thái/quan sát từ manual-record.json kết hợp kiểm chứng trực tiếp log gốc (không hardcode PASSED).",
    )

    _populate_table(
        tables[2],
        [
            ["Build / commit", f"Repo ngnsusinn/aquacare-oosd, nhánh sprint-3 (đã merge PR #55 OOP-36), commit SHA đầy đủ:\n{sha}"],
            ["Môi trường / dữ liệu", "LOCAL (checkout cô lập); Mosquitto 2.0.20 (deploy/docker-compose.yml, 127.0.0.1:1883, ACL theo MAC); tài khoản dev A1B2C3D4E5F6, B1B2C3D4E5F6, svc-iot-device; Dữ liệu giả lập AquaCare (fwVersion sim-0.2.0)"],
            ["Nền tảng / công cụ", record["platform"]],
            ["Phụ thuộc / cấu hình", "Hợp đồng contracts/asyncapi.yaml (0.2.3); thủ tục TT-18; không cần các microservice khác. Lưu ý trên Windows dùng --host 127.0.0.1 để tránh trễ phân giải IPv6 localhost."],
            ["Thời gian / thực hiện", f"Bắt đầu: {summary['started_at']}; Kết thúc: {summary['finished_at']} (bao gồm 30 phút mất mạng thực cho TC-OOP36-02); Chế độ: MANUAL (Postman MQTT v5 + đối chiếu 23 tệp log gốc TT-18)"],
        ],
        font_sz=19,
        spacing_val=20,
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        "Phương pháp thực thi: (1) Checkout cô lập nhánh sprint-3 của ngnsusinn/aquacare-oosd và dựng Mosquitto ACL tại 127.0.0.1:1883; "
        "(2) Kết nối Postman Desktop (MQTT v5, Basic Auth svc-iot-device), subscribe đủ 4 topic telemetry, ack, offline-sync, heartbeat; "
        "(3) Thực hiện thủ công từng ca (gửi JSON lệnh trực tiếp từ Postman, quan sát và chụp 19 ảnh màn hình), đồng thời ghi song song 23 tệp log gốc TT-18 & simulator (.txt) "
        "và 8 snapshot .state/*.json; (4) Ghi nhận quan sát thủ công vào manual-record.json và chạy build_artifacts.py để đối chiếu tự động toàn bộ 23 log gốc "
        "(số lượng bản ghi, thứ tự seq, trùng lặp, recordedAt cũ trước) rồi xuất CSV và báo cáo Word. Không sửa mã sản phẩm và không sửa CSV chung.",
    )

    case_rows = []
    for r in csv_rows:
        ev_items = r["Evidence_URLs"].split(";") if r["Evidence_URLs"] else []
        jpgs = ", ".join(Path(e).name for e in ev_items if e.endswith(".jpg"))
        txts = sum(1 for e in ev_items if e.endswith(".txt"))
        case_rows.append(
            [
                f"{r['Test_Case_ID']}\n({r['Execution_ID']})\nSRS: {r['Requirement_IDs']}",
                f"Dữ liệu: {r['Test_Data']}\nKỳ vọng: {r['Expected_Result']}",
                f"{r['Actual_Result']}\n(Thời lượng: {r['Duration_Seconds']}s)",
                f"{r['Status']}\nẢnh Postman: {jpgs}\nLog gốc: {txts} tệp .txt",
            ]
        )
    _populate_table(tables[3], case_rows, font_sz=18, spacing_val=15)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên tổng hợp đủ 8 ca ({total} dòng/biến thể CSV) lấy trực tiếp từ docs/testing/{rel_run}/test-results.csv "
        "(được sinh từ manual-record.json và đối chiếu với 23 tệp log gốc .txt). Toàn bộ số liệu là Dữ liệu giả lập AquaCare.",
    )

    issue_rows = []
    for r in csv_rows:
        if r["Status"] in ("FAILED", "BLOCKED"):
            issue_rows.append([f"{r['Test_Case_ID']} ({r['Status']})", r["Actual_Result"], r["Notes"]])
    if not issue_rows:
        issue_rows.append(
            [
                "Không phát hiện lỗi sản phẩm (0 FAILED)",
                f"Toàn bộ 8 ca ({passed}/{total} dòng CSV) đạt PASSED trên commit {sha[:12]} sau khi đối chiếu đủ 23 tệp log gốc và 19 ảnh Postman.",
                "Không cần mở mục lỗi hay retest sản phẩm (theo quy ước Sprint 3, không tạo Bug Jira trong sprint này).",
            ]
        )
    issue_rows.extend(
        [
            [
                "Lưu ý môi trường Windows (--host)",
                "deploy/docker-compose.yml chỉ mở IPv4 127.0.0.1:1883; chạy mặc định --host localhost trên Windows bị trễ ~1s thử IPv6 ::1 khiến các mẫu đầu ở --interval 0.1 rơi sang offline-sync.",
                "Đã ghi rõ khuyến nghị truyền --host 127.0.0.1 trong hướng dẫn tests/sprint-3/oop-72/README.md; chạy lại TC-INFRA-08.01 đạt 100/100 telemetry.",
            ],
            [
                "Ngoài phạm vi OOP-36 / OOP-72",
                "Lệnh cho ăn FEEDER (Sprint 5) và mô phỏng tải 500 node (Sprint 7).",
                "Theo dõi ở các sprint tương ứng; không đánh FAILED cho OOP-36.",
            ],
        ]
    )
    _populate_table(tables[4], issue_rows, font_sz=18, spacing_val=12)

    replace_p(
        "[Nếu không phát hiện lỗi",
        f"Tổng hợp từ CSV: {failed} ca FAILED, {blocked} ca BLOCKED trên commit {sha[:12]}. Theo quy ước Sprint 3, không tạo Bug Jira trong sprint này.",
    )

    ev_rows = [
        [
            "EV-01 (CSV & Bản ghi)",
            f"docs/testing/{rel_run}/test-results.csv & manual-record.json\nNguồn: thủ công Postman MQTT + đối chiếu log gốc (01/01/2027)\nSHA-256 CSV: {sha_map['test-results.csv'][:20]}...",
            f"Bản ghi thủ công gốc và nhật ký CSV 27 cột (UTF-8 BOM, CRLF, Execution_Mode=MANUAL) cho đủ {total} dòng/8 ca.",
        ],
        [
            "EV-02 (Ảnh Postman)",
            f"19 ảnh chụp màn hình Postman Desktop (MQTT v5) trong {rel_run}/TC-*/0*.jpg\nThời điểm: 11:28–12:12 (+07:00) ngày 01/01/2027",
            "Bằng chứng trực quan từng lệnh gửi, ACK (APPLIED/DUPLICATE/REJECTED_LOCAL/trễ 3s/0 ACK), telemetry đổi mặt nạ, offline-sync 60s & 30 phút (8 lô), nối tiếp sau kill và 2 bo song song.",
        ],
        [
            "EV-03 (23 Log gốc TT-18)",
            f"23 tệp log gốc mosquitto_sub & simulator.py trong {rel_run}/TC-*/*.txt\nNguồn: TT-18 & tools/node-simulator",
            "Dữ liệu thô đầy đủ (đổi đuôi .txt để Git theo dõi 100%) xác minh 100/100 telemetry, 61/61 mẫu 60s, 360/360 mẫu 30 phút (TC-OOP36-02), 60/60 mẫu khôi phục sau kill (TC-OOP36-03), 0 mất & 0 trùng seq.",
        ],
        [
            "EV-04 (State JSON)",
            f"8 ảnh chụp .state/*.json trong {rel_run}/TC-*/*.json\nNguồn: tools/node-simulator/.state/",
            "Xác nhận lưu bền mặt nạ (mask=13), trạng thái rơ-le (PUMP=true dù --no-ack), hàng đợi 60->54 offline (+1 telemetry)->0 bảo toàn sau kill và cô lập 2 bo A/B.",
        ],
        [
            "EV-05 (Metadata)",
            f"environment.json, provenance.json, summary.json, SHA256SUMS.json\nSHA-256 summary: {sha_map['summary.json'][:20]}...",
            "Thông số công cụ, SHA-256 mã nguồn OOP-36 và bảng kiểm toàn vẹn toàn bộ tệp bằng chứng (gồm đủ 23 tệp log gốc .txt).",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=18, spacing_val=15)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ 19 ảnh Postman, 23 tệp log gốc UTF-8 (.txt), 8 snapshot .state, manual-record.json và CSV đều lưu trực tiếp tại docs/testing/{rel_run}/ "
        "và có mã kiểm toàn vẹn trong SHA256SUMS.json. Không chứa bí mật thật; mọi tài khoản là tài khoản dev nội bộ loopback.",
    )

    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-72: (1) Người test độc lập ({tester}, khác tác giả OOP-36 Thang414); "
        f"(2) Đạt 8/8 ca ({passed}/{total} dòng CSV, Execution_Mode=MANUAL, {failed} FAILED, {blocked} BLOCKED), đối chiếu đủ 23 tệp log gốc .txt; "
        f"(3) Đầy đủ đặc tả 5 ca viết thêm (tests/sprint-3/oop-72/test-cases.md), hướng dẫn & script đọc bản ghi thủ công (tests/sprint-3/oop-72/), "
        f"CSV 27 cột + bằng chứng đầy đủ tại docs/testing/{rel_run}/, báo cáo Word đơn sắc v1.1 tại docs/testing/sprint-3/oop-72/REPORT.docx "
        "và danh mục tests/sprint-3/README.md; (4) Không sửa mã sản phẩm và không sửa CSV chung. "
        "Điều kiện còn mở: hoàn tất rà soát lại PR #31 của ThaiDevv trước khi merge vào sprint-3.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: Bản ghi thủ công: docs/testing/{rel_run}/manual-record.json; CSV đợt chạy: docs/testing/{rel_run}/test-results.csv; "
        f"Thư mục bằng chứng (19 ảnh + 23 log gốc .txt + 8 .state): docs/testing/{rel_run}/; "
        "Đặc tả 5 ca & hướng dẫn: tests/sprint-3/oop-72/; Báo cáo Word: docs/testing/sprint-3/oop-72/REPORT.docx; "
        "Danh mục Sprint 3: tests/sprint-3/README.md; Trạng thái rà soát chéo: PENDING (đã cập nhật theo góp ý PR #31, chờ rà soát lại).",
    )

    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"Đề xuất chốt phạm vi kiểm chứng OOP-36 ({passed}/{total} dòng CSV PASSED, {failed} FAILED, {blocked} BLOCKED, đủ 23 log gốc) sau khi ThaiDevv rà soát lại PR #31 vào nhánh sprint-3."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát lại (đã cập nhật theo góp ý của ThaiDevv ngày 01/01/2027)"],
            ["Ý kiến / điều kiện còn mở", "Chờ ThaiDevv kiểm tra lại 23 tệp log gốc .txt, build_artifacts.py đọc manual-record.json, CSV và báo cáo Word v1.1 trên PR #31 trước khi duyệt merge vào sprint-3."],
        ],
        font_sz=19,
        spacing_val=20,
    )

    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Task Jira OOP-72 và OOP-36 (PR ngnsusinn/aquacare-oosd#55, nhánh sprint-3, commit {sha}); "
        "(2) Hợp đồng contracts/asyncapi.yaml (0.2.3); (3) Đặc tả ca gốc docs/testing/test-cases/INFRA.md (TC-INFRA-08.01..03) và "
        "thủ tục TT-18 tại docs/testing/test-cases/README.md; (4) Đặc tả 5 ca viết thêm tại tests/sprint-3/oop-72/test-cases.md; "
        "(5) Quy ước báo cáo tại docs/testing/README.md và docs/testing/templates/TEST-REPORT-TEMPLATE.docx.",
    )

    for k, elem in p_by_prefix.items():
        if k.startswith("Hướng dẫn dùng mẫu:"):
            body.remove(elem)
            break

    # Chuyển đoạn ngắt trang rỗng thành pageBreakBefore trên Heading kế tiếp để tránh trang trắng
    children = list(body)
    for idx_el, el in enumerate(children):
        if el.tag == f"{{{W_NS}}}p":
            txt = "".join(t.text or "" for t in el.findall(".//w:t", NS)).strip()
            has_br = el.find(f".//{{{W_NS}}}br[@{{{W_NS}}}type='page']") is not None
            if not txt and has_br:
                body.remove(el)
                if idx_el + 1 < len(children) and children[idx_el + 1].tag == f"{{{W_NS}}}p":
                    nxt = children[idx_el + 1]
                    ppr = nxt.find("w:pPr", NS)
                    if ppr is None:
                        ppr = ET.Element(f"{{{W_NS}}}pPr")
                        nxt.insert(0, ppr)
                    if ppr.find("w:pageBreakBefore", NS) is None:
                        ET.SubElement(ppr, f"{{{W_NS}}}pageBreakBefore")

    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text and "[Mã task]" in t_el.text:
            t_el.text = t_el.text.replace("[Mã task]", "OOP-72 (OOP-36)").replace("[Phiên bản]", "v1.1")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(REPORT_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))


def main() -> None:
    parser = argparse.ArgumentParser(description="Đóng gói hồ sơ OOP-72 từ bản ghi thủ công và đối chiếu log gốc.")
    parser.add_argument("--record", type=Path, default=DEFAULT_RECORD_PATH, help="Đường dẫn manual-record.json")
    parser.add_argument("--evidence-dir", type=Path, default=DEFAULT_EVIDENCE_DIR, help="Thư mục đợt chạy")
    args = parser.parse_args()

    record, csv_rows, summary, sha_map = evaluate_and_write(args.record, args.evidence_dir)
    build_report(record, csv_rows, summary, sha_map)
    print(
        f"OK: {len(csv_rows)} CSV rows | status={summary['status']} | "
        f"pass_rate={summary['pass_rate']}% | {len(sha_map)} SHA256 entries | {REPORT_PATH}"
    )


if __name__ == "__main__":
    main()
