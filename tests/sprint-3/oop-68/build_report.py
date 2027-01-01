#!/usr/bin/env python3
"""Sinh báo cáo Word đơn sắc docs/testing/sprint-3/oop-68/REPORT.docx từ mẫu chính thức
docs/testing/templates/TEST-REPORT-TEMPLATE.docx và dữ liệu thực tế của đợt chạy OOP-68.

Chỉ sử dụng thư viện chuẩn Python (zipfile + xml.etree.ElementTree), giữ nguyên hoàn toàn
style, font tiếng Việt, bảng đơn sắc, header và footer đánh số trang của mẫu Word.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}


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


def _add_keep_next_to_paragraph(p: ET.Element) -> None:
    ppr = p.find("w:pPr", NS)
    if ppr is None:
        ppr = ET.Element(f"{{{W_NS}}}pPr")
        p.insert(0, ppr)
    if ppr.find("w:keepNext", NS) is None:
        ET.SubElement(ppr, f"{{{W_NS}}}keepNext")


def _set_row_cant_split(tr: ET.Element) -> None:
    trpr = tr.find("w:trPr", NS)
    if trpr is None:
        trpr = ET.Element(f"{{{W_NS}}}trPr")
        tr.insert(0, trpr)
    if trpr.find("w:cantSplit", NS) is None:
        ET.SubElement(trpr, f"{{{W_NS}}}cantSplit")


def _set_header_repeat(tr: ET.Element) -> None:
    trpr = tr.find("w:trPr", NS)
    if trpr is None:
        trpr = ET.Element(f"{{{W_NS}}}trPr")
        tr.insert(0, trpr)
    if trpr.find("w:tblHeader", NS) is None:
        ET.SubElement(trpr, f"{{{W_NS}}}tblHeader")


def _set_cell_text(
    tc: ET.Element,
    text: str,
    font_sz: int | None = None,
    spacing_val: int | None = None,
) -> None:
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
                szcs = rpr.find("w:szCs", NS)
                if szcs is None:
                    szcs = ET.SubElement(rpr, f"{{{W_NS}}}szCs")
                szcs.set(f"{{{W_NS}}}val", str(font_sz))
        tc.append(p)


def _populate_table(
    tbl: ET.Element,
    rows_data: list[list[str]],
    font_sz: int | None = None,
    spacing_val: int | None = None,
) -> None:
    trs = tbl.findall("w:tr", NS)
    assert len(trs) >= 2
    _set_header_repeat(trs[0])
    for tc in trs[0].findall("w:tc", NS):
        for p in tc.findall("w:p", NS):
            _add_keep_next_to_paragraph(p)
    template_row = copy.deepcopy(trs[1])
    for old_tr in trs[1:]:
        tbl.remove(old_tr)
    for row_vals in rows_data:
        new_tr = copy.deepcopy(template_row)
        _set_row_cant_split(new_tr)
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


def build_report(template_path: Path, run_dir: Path, out_path: Path) -> None:
    run_id = run_dir.name
    rel_ev = f"sprint-3/oop-68/{run_id}"

    env_info: dict[str, Any] = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
    infra_ev: dict[str, Any] = json.loads((run_dir / "TC-INFRA-06.01" / "evidence.json").read_text(encoding="utf-8"))
    broker_ev: dict[str, Any] = json.loads((run_dir / "TC-OOP33-BROKER-01" / "evidence.json").read_text(encoding="utf-8"))
    ut_ev: dict[str, Any] = json.loads((run_dir / "UT-FW" / "evidence.json").read_text(encoding="utf-8"))
    sha_doc: dict[str, Any] = json.loads((run_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))
    sha_sums: dict[str, str] = sha_doc["files"]

    with (run_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))

    total = len(csv_rows)
    passed = sum(1 for r in csv_rows if r["Status"] == "PASSED")
    failed = sum(1 for r in csv_rows if r["Status"] == "FAILED")
    blocked = sum(1 for r in csv_rows if r["Status"] == "BLOCKED")
    skipped = sum(1 for r in csv_rows if r["Status"] == "SKIPPED")
    not_run = sum(1 for r in csv_rows if r["Status"] == "NOT_RUN")

    concluded = passed + failed
    pass_rate = f"{(passed / concluded * 100.0):.1f}%".replace(".", ",") if concluded > 0 else "N/A"
    conclusion_rate = f"{(concluded / total * 100.0):.1f}%".replace(".", ",") if total > 0 else "N/A"

    build = env_info["build"]
    host = env_info["host"]
    tester = env_info["tester"]
    sha = build["oosd_oop33_commit"]
    merge_sha = build["oosd_merge_commit"]
    sync_sha = build["aquacare_test_sync_commit"]
    fw_ver = build["firmware_version"]
    board = build["board_model"]

    ut_failed_row = next(r for r in csv_rows if r["Test_Case_ID"] == "UT-FW-HB-EDGE")
    ut_failed_exec_id = ut_failed_row["Execution_ID"]
    ut_repro_cmd = (
        f"python firmware/esp32-iot/tests/run_host_tests.py "
        f"--out-dir docs/testing/{rel_ev}/UT-FW"
    )

    with zipfile.ZipFile(template_path, "r") as zin:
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
            _add_keep_next_to_paragraph(p)

    # Subtitle
    _set_paragraph_text(
        paragraphs[1],
        "Kiểm thử ESP32: WiFi, MQTTS và heartbeat (OOP-33) — Task kiểm chứng OOP-68",
    )

    # Table 0: Kiểm soát tài liệu
    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-68 / Task tính năng: OOP-33 / Task kiểm thử: OOP-68"],
            ["Phiên bản / ngày lập", "v1.2 / 01/01/2027 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 3"],
            [
                "Người lập / người thực hiện",
                f"{tester} (kiểm thử độc lập, khác tác giả OOP-33: Trần Văn Thái, Trần Văn Ngọc Thắng); "
                "công cụ tự động: run_infra06_and_broker_oop33.py, run_host_tests.py",
            ],
            [
                "Người rà soát / trạng thái",
                "Trần Văn Thái / PENDING (đã cập nhật theo review PR #34 ngày 01/01/2027, chờ rà soát lại)",
            ],
        ],
        font_sz=20,
        spacing_val=20,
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

    # Mục 1: Kết luận kiểm thử
    replace_p(
        "[Nêu kết quả chính",
        f"Đợt chạy {run_id} kiểm thử độc lập commit OOP-33 ({sha}, firmware {fw_ver} trên {board}) đã hoàn tất toàn bộ "
        f"phần không cần phần cứng: hồi quy chứng chỉ TLS cổng 8883 (TC-INFRA-06.01: PASSED 4/4 biến thể), kiểm chứng "
        f"broker Mosquitto OOP-33 tài khoản theo MAC/ACL/SAN/AsyncAPI (TC-OOP33-BROKER-01: PASSED 7/7 hạng mục) và bộ "
        f"unit test C++17 biên dịch trực tiếp mã firmware trên máy tính (UT-FW-CORE: PASSED 9/9 mục). Tuy nhiên, unit "
        f"test giá trị biên UT-FW-HB-EDGE (UT-FW-07, {ut_failed_exec_id}) KHÔNG ĐẠT (FAILED): tại hb_sec=15s với TLS "
        f"handshake 3,0s + subscribe 0,2s, khoảng cách hai heartbeat đầu tiên chỉ còn 11,8s (< 15,0s theo contracts/asyncapi.yaml) "
        f"do esp32-iot.ino:669 gán gLastHeartbeatMs = now (chụp tại dòng 644 trước gMqtt.connect() dòng 660 và "
        f"gMqtt.subscribe() dòng 665). Sáu ca bắt buộc bo ESP32-S3 thật "
        f"(TC-DEV-04.02, TC-OOP33-01..05) bị BLOCKED do máy kiểm thử không có bo ESP32-S3 cắm USB và chưa có điểm phát "
        f"WiFi riêng. Quyết định đề xuất: chưa đủ điều kiện nghiệm thu hoàn chỉnh trên phần cứng thật; chốt có điều kiện "
        f"hồ sơ đợt 1 cho phạm vi hạ tầng/broker và unit test trong Sprint 3, chuyển lỗi UT-FW-HB-EDGE sang tạo task sửa "
        f"lỗi đầu Sprint 4 và mở lượt chạy lại trên bo thật khi có thiết bị.",
    )

    # Table 1: Bảng tổng hợp số lượng
    _populate_table(
        tables[1],
        [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]],
        font_sz=20,
        spacing_val=20,
    )

    replace_p(
        "[Tỷ lệ đạt = PASSED/(PASSED + FAILED)",
        f"Tỷ lệ đạt = {passed}/({passed} + {failed}) × 100% = {pass_rate}. Tỷ lệ đã kết luận = ({passed} + {failed})/{total} × 100% "
        f"= {conclusion_rate}. Số ca bị chặn (BLOCKED) = {blocked}/{total} (60,0%), SKIPPED = {skipped}, NOT_RUN = {not_run}. "
        "Phần bị chặn hoàn toàn do thiếu bo ESP32-S3 thật và điểm phát WiFi riêng (đã lưu bằng chứng dò cổng Win32_PnPEntity "
        "tại HARDWARE-BLOCKER/serial-probe.log). Báo cáo này chỉ xác nhận phạm vi đã thực thi, không suy ra firmware đã sẵn sàng production.",
    )

    # Mục 2: Phạm vi và căn cứ
    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Trong phạm vi: kiểm thử độc lập firmware ESP32-S3 kết nối WiFi, MQTTS cổng 8883 có TLS, tài khoản & ACL theo MAC "
        "trên Mosquitto và gửi heartbeat của OOP-33 (PR #44 repo OOSD); gồm 2 ca từ bộ chuẩn (TC-INFRA-06.01 trong "
        "docs/testing/test-cases/INFRA.md và TC-DEV-04.02 trong docs/testing/test-cases/DEV.md), 5 ca viết thêm từ tiêu chí "
        "nghiệm thu OOP-33 (TC-OOP33-01..05 tại tests/sprint-3/oop-68/test-cases.md), ca tích hợp broker TC-OOP33-BROKER-01 "
        "và 10 mục unit test firmware C++ trên máy tính (UT-FW-01..10 tại firmware/esp32-iot/tests/ theo README-TEST.md). "
        "Yêu cầu căn cứ: FR-DEV-002, FR-MON-001, NFR-SEC-001, SW-ENV-004, COM-001, COM-002, CON-MICRO-003, NFR-REL-003; "
        "hợp đồng contracts/asyncapi.yaml; quyết định V-14 (chốt 27/12/2026: giữ mốc 90 giây, chấp nhận báo Offline chậm tối đa "
        "5 giây tức <= 95 giây, trạng thái chỉ dựa vào heartbeat). An toàn phần cứng: chỉ cấp nguồn USB hoặc adapter 1, tháo "
        "adapter 2, không nối bơm/sục khí/máy cho ăn. Ngoài phạm vi: UART với STM32 (OOP-39), nhận lệnh, lưu đệm mất mạng, OTA, "
        "trang cài WiFi dành cho khách (OOP-53).",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: v1.0 (01/01/2027) — {tester} — Phát hành đợt chạy {run_id} (báo cáo Markdown ban đầu trên PR #34); "
        f"v1.1 (01/01/2027) — {tester} — Khắc phục 2 điểm review vòng 1 PR #34 của Trần Văn Thái: bổ sung REPORT.docx theo mẫu "
        "TEST-REPORT-TEMPLATE.docx (giữ UT-FW-HB-EDGE FAILED, bổ sung người theo dõi, Sprint 4, dẫn chiếu EXE-OOP-68-20270101-01-0004 "
        "và tham số --out-dir trong lệnh tái hiện); sửa run_host_tests.py trả mã thoát khác 0 khi test C++ thất bại và chạy xác minh lại; "
        f"v1.2 (01/01/2027) — {tester} — Khắc phục review vòng 2 PR #34 của Trần Văn Thái: đính chính chính xác số dòng mã nguồn "
        "firmware/esp32-iot/esp32-iot.ino (dòng 644/660/665/669 và 598–601) giữ nguyên tệp log UT-FW gốc, bổ sung lý do sửa và "
        "lý do lượt chạy lại 15:14 ghi đè CSV vào Notes, siết chặt kiểm tra số bản tin tối thiểu của hardware_verifier.py heartbeat-watch "
        "khớp TC-OOP33-02 và bổ sung lệnh con offline-watch phục vụ TC-DEV-04.02.",
    )

    # Table 2: Build, môi trường và phương pháp
    _populate_table(
        tables[2],
        [
            [
                "Build / commit",
                f"Commit OOSD OOP-33: {sha}\nMerge PR #44: {merge_sha}\n"
                f"Bản đồng bộ Aquacare-Test: {sync_sha}\nPhiên bản firmware: {fw_ver} ({board})",
            ],
            [
                "Môi trường / dữ liệu",
                "LOCAL (MT-1/MT-2) cho 4 ca tự động (TC-INFRA-06.01, TC-OOP33-BROKER-01, UT-FW-CORE, UT-FW-HB-EDGE); "
                "QA (MT-3) cho 6 ca phần cứng (BLOCKED). Dữ liệu dùng 2 MAC giả lập (441BF6FDCA24, 552CA7EDDB35) và mật khẩu "
                "sinh ngẫu nhiên trong RAM, không chứa bí mật thật.",
            ],
            [
                "Nền tảng / công cụ",
                f"{host['os']}; Docker Engine {host['docker_engine']}; Eclipse Mosquitto 2.0 (build từ infra/mosquitto/); "
                f"Python {host['python']} (paho-mqtt, PyYAML); {host['cpp_compiler']}",
            ],
            [
                "Phụ thuộc / cấu hình",
                "Mosquitto cô lập trên Docker network riêng, ánh xạ 127.0.0.1:<ephemeral>->8883, bật MQTT_NODE_ACCOUNTS "
                "(2 MAC) và MQTT_TLS_EXTRA_SAN=DNS:mqtt-qa.aquacare.local,IP:127.0.0.1. Tệp ca.crt tạm trích ra ngoài repo "
                "và xóa ngay sau khi chạy; không đưa khóa riêng hay mật khẩu vào git/log.",
            ],
            [
                "Thời gian / thực hiện",
                f"TC-INFRA-06.01: {infra_ev['started_at']} -> {infra_ev['finished_at']} ({infra_ev['duration_seconds']}s)\n"
                f"TC-OOP33-BROKER-01: {broker_ev['started_at']} -> {broker_ev['finished_at']} ({broker_ev['duration_seconds']}s)\n"
                f"UT-FW (xác minh lại mã thoát): {ut_ev['started_at']} -> {ut_ev['finished_at']} ({ut_ev['duration_seconds']}s, run_rc={ut_ev['run_returncode']})\n"
                "Chế độ: AUTOMATED (4 ca phần mềm/hạ tầng); MANUAL/HYBRID (6 ca bo thật — BLOCKED).",
            ],
        ],
        font_sz=19,
        spacing_val=20,
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        f"Phương pháp: (1) Chạy python tests/sprint-3/oop-68/run_infra06_and_broker_oop33.py --out-dir docs/testing/{rel_ev} "
        "để stage infra/mosquitto/ (chuẩn hóa LF tạm khi build Docker trên Windows mà không sửa mã sản phẩm), chạy mosquitto_pub, "
        "paho-mqtt và raw plain-TCP probe cho đủ 4 biến thể TC-INFRA-06.01 cùng 7 hạng mục TC-OOP33-BROKER-01, tự động che mật khẩu "
        "(***REDACTED***) và dọn container/network trong khối finally; (2) Chạy " + ut_repro_cmd + " biên dịch trực tiếp "
        "config_store.cpp, uart_bridge.cpp, serial_cli.cpp, portal_web.cpp và esp32-iot.ino bằng g++ -std=c++17 với bộ mock "
        "đồng hồ giả (không sleep, không sửa mã sản phẩm), kiểm tra runner trả mã thoát khác 0 (exit=1) khi UT-FW-07 thất bại; "
        "(3) Chạy python tests/sprint-3/oop-68/generate_artifacts.py --run-dir docs/testing/" + rel_ev + " dò cổng USB/Serial "
        "(Win32_PnPEntity), xuất test-results.csv (UTF-8 BOM, CRLF) và SHA256SUMS.json.",
    )

    # Table 3: Kết quả theo ca kiểm thử (10 dòng khớp 1-1 với CSV)
    ev_map = {
        "TC-INFRA-06.01": "EV-01, EV-02",
        "TC-OOP33-BROKER-01": "EV-03, EV-04, EV-05",
        "UT-FW-CORE": "EV-06, EV-07",
        "UT-FW-HB-EDGE": "EV-06, EV-07",
    }
    table4_rows: list[list[str]] = []
    for row in csv_rows:
        tc_id = row["Test_Case_ID"]
        tc_cell = f"{tc_id} ({row['Priority']})\n{row['Execution_ID']}\nYêu cầu: {row['Requirement_IDs']}"
        exp_cell = f"Dữ liệu: {row['Test_Data']}\nKỳ vọng: {row['Expected_Result']}"
        dur_txt = f" ({row['Duration_Seconds']}s)" if row["Duration_Seconds"] else ""
        act_cell = f"{row['Actual_Result']}{dur_txt}"
        st_cell = f"{row['Status']}\n{ev_map.get(tc_id, 'EV-08')}"
        table4_rows.append([tc_cell, exp_cell, act_cell, st_cell])

    _populate_table(tables[3], table4_rows, font_sz=18, spacing_val=30)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên gồm đủ {total} dòng tương ứng 1-1 với docs/testing/{rel_ev}/test-results.csv ({passed} PASSED, {failed} FAILED, "
        f"{blocked} BLOCKED). Chi tiết 10 mục unit test C++: UT-FW-01 (protocol_contract.h), UT-FW-02 (ConfigStore NVS), "
        "UT-FW-03 (SerialCli), UT-FW-04 (PortalWeb Digest Auth/no-store/XSS), UT-FW-05 (TLS=ca/MAC user/backoff), UT-FW-06 "
        "(heartbeat 600s ở hb_sec=20s), UT-FW-08 (UartBridge CRC-16), UT-FW-09 (WiFi 15s/30s/180s SoftAP), UT-FW-10 (NTP guard) "
        "đều PASSED; riêng UT-FW-07 (nhóm UT-FW-HB-EDGE) FAILED. Không đánh dấu PASSED cho bất kỳ bước nào chưa chạy trên bo thật.",
    )

    # Table 4: Lỗi, phụ thuộc và kiểm thử lại (bám sát 100% góp ý review #1)
    _populate_table(
        tables[4],
        [
            [
                f"Lỗi sản phẩm (FAILED)\nTask tính năng: OOP-33\nCa: UT-FW-HB-EDGE (UT-FW-07)\nCSV: {ut_failed_exec_id}",
                f"Tái hiện: chạy lệnh:\n{ut_repro_cmd}\n(chương trình test C++ và runner cùng thoát mã {ut_ev['run_returncode']}).\n"
                "Ảnh hưởng: khi cấu hình giá trị biên hợp lệ hb_sec=15s (contracts/asyncapi.yaml: 15–30s) và TLS RSA-2048 handshake "
                "mất 3,0s + subscribe 0,2s, HB#1 phát tại 13200 ms và HB#2 phát tại 25000 ms -> khoảng cách chỉ còn 11,8 giây (< 15,0s). "
                "Với mặc định hb_sec=20s, nếu handshake (timeout 8s) + subscribe > 5s thì cặp đầu tiên cũng vi phạm < 15s.\n"
                "Nguyên nhân đã xác minh: firmware/esp32-iot/esp32-iot.ino:644 chụp now=millis() trước hai lệnh mạng blocking "
                "gMqtt.connect(...) (dòng 660) và gMqtt.subscribe(...) (dòng 665), rồi dòng 669 gán gLastHeartbeatMs = now "
                "thay vì millis() sau publishHeartbeat().\n"
                f"Dẫn chiếu CSV & log: docs/testing/{rel_ev}/test-results.csv (dòng {ut_failed_exec_id}; đã ghi rõ lý do đính chính "
                "số dòng trong Notes và giữ nguyên các tệp log UT-FW gốc); "
                f"docs/testing/{rel_ev}/UT-FW/execution.log; docs/testing/{rel_ev}/UT-FW/evidence.json; docs/testing/{rel_ev}/UT-FW/results.json.",
                "Trạng thái: giữ FAILED (không tạo Bug Jira trong Sprint 3 theo docs/testing/README.md).\n"
                f"Người theo dõi: {tester} (QA phụ trách OOP-68; chuyển Test Lead Trần Văn Thái gom vào báo cáo tuần 3 để tạo task sửa lỗi trên repo aquacare-oosd).\n"
                "Sprint xử lý: Sprint 4 (sửa esp32-iot.ino:669 thành gLastHeartbeatMs = millis();).\n"
                "Điều kiện chạy lại: sau khi đồng bộ bản sửa từ OOSD, giữ nguyên hồ sơ đợt cũ và chạy lại lệnh "
                "python firmware/esp32-iot/tests/run_host_tests.py --out-dir docs/testing/sprint-3/oop-68/<RUN_MỚI>/UT-FW "
                f"(kỳ vọng mã thoát 0 và delta >= 15,0s), ghi dòng Execution_ID mới dẫn chiếu về {ut_failed_exec_id}.",
            ],
            [
                "Phụ thuộc bị chặn (BLOCKED — thiếu thiết bị phần cứng)\n6 ca: TC-DEV-04.02, TC-OOP33-01..05\nCSV: EXE-OOP-68-20270101-01-0005..0010",
                "Nguyên nhân: thiếu môi trường phần cứng tại máy kiểm thử — không có bo ESP32-S3-N16R8 thật cắm USB "
                "(dò Win32_PnPEntity chỉ có cổng Bluetooth Serial COM3/4/6/7 và Realtek RealManage COM1/2) và chưa có điểm phát WiFi riêng.\n"
                f"Bằng chứng: docs/testing/{rel_ev}/HARDWARE-BLOCKER/serial-probe.log và docs/testing/{rel_ev}/environment.json.\n"
                "Phân biệt rõ: đây là thiếu thiết bị phần cứng, không phải lỗi sản phẩm hay lỗi công cụ kiểm thử.",
                "Điều kiện tiếp tục: bàn giao 01 bo ESP32-S3-N16R8 nạp commit de6df9e (firmware esp32-0.1.0), cáp USB/adapter 1 "
                "(tháo adapter 2, không nối tải), 01 điểm phát WiFi 2.4 GHz riêng và WiFi phụ SSID_B cho TC-OOP33-05.\n"
                "Thực thi lượt retest RUN-OOP-68-<ngày>-02 bằng tests/sprint-3/oop-68/hardware_verifier.py và ghi dòng Execution_ID mới.",
            ],
            [
                "Lưu ý kỹ thuật qua rà soát tĩnh (theo dõi thêm khi chạy bo thật / Sprint 4)",
                "(1) firmware/esp32-iot/esp32-iot.ino:598–601: khi mất WiFi không chủ động gọi gMqtt.disconnect(), tiềm ẩn trễ nối lại MQTTS "
                "do half-open TCP socket khi tắt/bật WiFi ngắn (cần quan sát kỹ ở TC-OOP33-04).\n"
                "(2) infra/mosquitto/docker-entrypoint.sh:23: vòng lặp MQTT_NODE_ACCOUNTS không trim khoảng trắng sau dấu phẩy.\n"
                "(3) esp32-iot.ino:131: cảnh báo biên dịch GCC -Wformat-truncation trong formatIsoUtcNow().\n"
                "(4) CRLF trên Windows khi build infra/mosquitto/*.sh (nên thêm *.sh text eol=lf vào .gitattributes ở OOSD).",
                f"Người theo dõi: {tester}. Không đánh FAILED trong đợt chạy này; đối chiếu trực tiếp khi có bo thật và đề xuất cải thiện ở Sprint 4.",
            ],
        ],
        font_sz=18,
        spacing_val=28,
    )

    replace_p(
        "[Nếu không phát hiện lỗi",
        f"Tổng hợp lỗi và chặn: phát hiện 01 lỗi sản phẩm ở mức UNIT (UT-FW-HB-EDGE / UT-FW-07, dòng CSV {ut_failed_exec_id}, "
        f"trạng thái FAILED, người theo dõi: {tester}, dự kiến xử lý: Sprint 4, không tạo Bug Jira trong Sprint 3) và 06 ca hệ thống "
        "bị BLOCKED do thiếu bo ESP32-S3 thật và điểm phát WiFi riêng.",
    )

    # Table 5: Bằng chứng và khả năng truy vết
    ev_rows = [
        [
            "EV-01",
            f"docs/testing/{rel_ev}/TC-INFRA-06.01/execution.log\nThời điểm: {infra_ev['finished_at']}\nSHA-256: {sha_sums.get('TC-INFRA-06.01/execution.log', '')[:16]}...",
            "Nhật ký chạy mosquitto_pub, paho-mqtt, raw TCP probe và metadata chứng chỉ công khai cho 4 biến thể A/B/C/D của TC-INFRA-06.01.",
        ],
        [
            "EV-02",
            f"docs/testing/{rel_ev}/TC-INFRA-06.01/evidence.json\nThời điểm: {infra_ev['finished_at']}\nSHA-256: {sha_sums.get('TC-INFRA-06.01/evidence.json', '')[:16]}...",
            "Kết quả có cấu trúc toàn bộ mã thoát, stdout/stderr và kết luận 4/4 biến thể TC-INFRA-06.01 đạt PASSED.",
        ],
        [
            "EV-03",
            f"docs/testing/{rel_ev}/TC-OOP33-BROKER-01/execution.log\nThời điểm: {broker_ev['finished_at']}\nSHA-256: {sha_sums.get('TC-OOP33-BROKER-01/execution.log', '')[:16]}...",
            "Tóm tắt 7/7 hạng mục đạt của TC-OOP33-BROKER-01 (anonymous, sai mật khẩu, sai CA, SAN mở rộng, ACL 2 MAC, AsyncAPI, entrypoint).",
        ],
        [
            "EV-04",
            f"docs/testing/{rel_ev}/TC-OOP33-BROKER-01/evidence.json\nThời điểm: {broker_ev['finished_at']}\nSHA-256: {sha_sums.get('TC-OOP33-BROKER-01/evidence.json', '')[:16]}...",
            "Chi tiết ma trận ACL 2 MAC, CONNACK rc=5, SSLCertVerificationError, kiểm định 4 payload AsyncAPI và 3 mẫu MQTT_NODE_ACCOUNTS sai dạng.",
        ],
        [
            "EV-05",
            f"docs/testing/{rel_ev}/TC-OOP33-BROKER-01/mosquitto.log\nThời điểm: {broker_ev['finished_at']}\nSHA-256: {sha_sums.get('TC-OOP33-BROKER-01/mosquitto.log', '')[:16]}...",
            "Log Mosquitto broker đã lọc bí mật xác nhận kết nối theo MAC, từ chối not authorised, unknown ca và wrong version number (plain TCP trên 8883).",
        ],
        [
            "EV-06",
            f"docs/testing/{rel_ev}/UT-FW/execution.log\nThời điểm: {ut_ev['finished_at']}\nSHA-256: {sha_sums.get('UT-FW/execution.log', '')[:16]}...",
            f"Log biên dịch g++ -std=c++17 (compile_rc={ut_ev['compile_returncode']}) và chạy 10 mục UT-FW-01..10 (9 PASSED, 1 FAILED ở UT-FW-07, run_rc={ut_ev['run_returncode']}).",
        ],
        [
            "EV-07",
            f"docs/testing/{rel_ev}/UT-FW/evidence.json và results.json\nThời điểm: {ut_ev['finished_at']}\nSHA-256: {sha_sums.get('UT-FW/evidence.json', '')[:16]}...",
            "JSON chi tiết từng mục unit test C++, xác nhận thông số đo HB#1@13200ms, HB#2@25000ms -> delta=11,8s cho UT-FW-07.",
        ],
        [
            "EV-08",
            f"docs/testing/{rel_ev}/HARDWARE-BLOCKER/serial-probe.log và environment.json\nThời điểm: {env_info['hardware_probe']['checked_at']}\nSHA-256: {sha_sums.get('HARDWARE-BLOCKER/serial-probe.log', '')[:16]}...",
            "Bằng chứng dò Win32_PnPEntity xác nhận không có bo ESP32-S3 kết nối USB tại máy kiểm thử và hồ sơ môi trường/build đầy đủ.",
        ],
        [
            "EV-09",
            f"docs/testing/{rel_ev}/test-results.csv và SHA256SUMS.json\nThời điểm: {sha_doc['generated_at']}\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...",
            f"Nhật ký thực thi CSV 10 dòng chuẩn 27 cột (UTF-8 BOM, CRLF) và bảng kiểm toàn vẹn SHA-256 cho {len(sha_sums)} tệp bằng chứng.",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=18, spacing_val=28)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Tất cả {len(sha_sums)} tệp bằng chứng của lượt chạy {run_id} được lưu trực tiếp trong docs/testing/{rel_ev}/ và băm SHA-256 "
        "trong SHA256SUMS.json. Toàn bộ mật khẩu động đã được che (***REDACTED***); không có mật khẩu WiFi/MQTT hay chứng chỉ/khóa riêng "
        "trong git hoặc log. Đường dẫn Evidence_URLs trong CSV tính tương đối từ docs/testing/.",
    )

    # Mục 7: Điều kiện chốt và bàn giao
    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-68: (1) Đạt — người thực hiện kiểm thử ({tester}) khác tác giả OOP-33 (Trần Văn Thái, "
        "Trần Văn Ngọc Thắng); (2) Đạt — không sửa mã sản phẩm và không sửa docs/testing/test-results.csv chung; (3) Đạt — không có "
        "mật khẩu hay chứng chỉ riêng trong git/log; (4) Đạt — đủ hồ sơ REPORT.docx (từ TEST-REPORT-TEMPLATE.docx), REPORT.md đồng bộ, "
        f"CSV + bằng chứng tại docs/testing/{rel_ev}/, đặc tả 5 ca mới & mã test tại tests/sprint-3/oop-68/, unit test firmware C++ tại "
        "firmware/esp32-iot/tests/ (trả mã thoát khác 0 khi test thất bại); (5) Đạt — lỗi UT-FW-HB-EDGE giữ FAILED trong CSV và mô tả "
        "trong mục 5, không tạo Bug trong Sprint 3; (6) Còn mở — 6 ca cần bo ESP32-S3 thật và điểm phát WiFi riêng đang BLOCKED, cần cấp "
        "thiết bị để chạy lượt kế tiếp.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: Báo cáo Word: docs/testing/sprint-3/oop-68/REPORT.docx (bản Markdown đồng bộ: REPORT.md); "
        f"CSV đợt chạy: docs/testing/{rel_ev}/test-results.csv; Thư mục bằng chứng: docs/testing/{rel_ev}/; "
        "Đặc tả 5 ca mới & mã test tích hợp/hỗ trợ bo thật: tests/sprint-3/oop-68/; Unit test firmware C++: firmware/esp32-iot/tests/; "
        "PR: ThaiDevv/Aquacare-Test#34 (base: sprint-3); Bug Jira: không tạo trong Sprint 3 (chuyển tạo task sửa lỗi đầu Sprint 4); "
        "Trạng thái rà soát: PENDING (chờ Trần Văn Thái rà soát lại).",
    )

    # Table 6: Mục rà soát
    _populate_table(
        tables[6],
        [
            [
                "Đề xuất của người lập",
                f"Chốt có điều kiện hồ sơ đợt 1 ({run_id}: {passed} PASSED, {failed} FAILED, {blocked} BLOCKED) để duyệt PR #34 vào "
                "nhánh sprint-3; giữ mở 6 ca phần cứng cho lượt chạy khi cấp đủ bo ESP32-S3 thật và chuyển lỗi UT-FW-HB-EDGE "
                "(esp32-iot.ino:669) sang tạo task sửa lỗi đầu Sprint 4.",
            ],
            ["Kết quả rà soát", "PENDING"],
            [
                "Người rà soát / thời điểm",
                "Trần Văn Thái (đã gửi yêu cầu review vòng 2 ngày 01/01/2027; đã cập nhật v1.2 và gửi lại, chưa phê duyệt)",
            ],
            [
                "Ý kiến / điều kiện còn mở",
                "Đã khắc phục toàn bộ điểm review PR #34: đính chính số dòng esp32-iot.ino (644/660/665/669 và 598–601) giữ nguyên "
                "log UT-FW gốc, bổ sung lý do sửa và lý do ghi đè lượt 15:14 vào Notes của CSV, cập nhật hardware_verifier.py "
                "(ngưỡng tối thiểu bản tin cho heartbeat-watch và lệnh offline-watch). Chờ rà soát lại hồ sơ v1.2 và kế hoạch "
                "bàn giao bo ESP32-S3 thật.",
            ],
        ],
        font_sz=19,
        spacing_val=20,
    )

    # Phụ lục và tài liệu tham chiếu
    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        "Tài liệu tham chiếu: (1) Mô tả task OOP-68 và tính năng OOP-33 (PR ngnsusinn/aquacare-oosd#44, commit "
        f"{sha}, firmware {fw_ver}); (2) Bộ ca chuẩn docs/testing/test-cases/INFRA.md (TC-INFRA-06.01) và "
        "docs/testing/test-cases/DEV.md (TC-DEV-04.02); (3) Đặc tả 5 ca viết thêm & hướng dẫn chạy lại tại "
        "tests/sprint-3/oop-68/test-cases.md và tests/sprint-3/oop-68/README.md; (4) Unit test firmware C++ tại "
        "firmware/esp32-iot/tests/README.md; (5) Hợp đồng contracts/asyncapi.yaml, quyết định V-14 trong docs/testing/TEST-PLAN.md "
        "và quy ước ghi nhận tại docs/testing/README.md, README-TEST.md.",
    )

    # Xóa dòng hướng dẫn dùng mẫu ở cuối tài liệu
    for k, elem in p_by_prefix.items():
        if k.startswith("Hướng dẫn dùng mẫu:"):
            body.remove(elem)
            break

    # Cập nhật footer với mã task và phiên bản thực tế
    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text and ("[Mã task]" in t_el.text or "[Phiên bản]" in t_el.text):
            t_el.text = t_el.text.replace("[Mã task]", "OOP-68 (OOP-33)").replace("[Phiên bản]", "v1.2")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))

    print(f"Đã tạo báo cáo Word đơn sắc tại: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sinh REPORT.docx đơn sắc cho OOP-68 từ mẫu chính thức.")
    parser.add_argument("--template", default="docs/testing/templates/TEST-REPORT-TEMPLATE.docx")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--output", default="docs/testing/sprint-3/oop-68/REPORT.docx")
    args = parser.parse_args()
    build_report(Path(args.template), Path(args.run_dir), Path(args.output))


if __name__ == "__main__":
    main()
