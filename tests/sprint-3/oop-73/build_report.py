#!/usr/bin/env python3
"""Sinh báo cáo Word đơn sắc docs/testing/sprint-3/oop-73/REPORT.docx trực tiếp từ mẫu chuẩn
docs/testing/templates/TEST-REPORT-TEMPLATE.docx và dữ liệu thực tế của đợt chạy OOP-73.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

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


def _ensure_tr_props(tr: ET.Element, header: bool = False) -> None:
    trpr = tr.find("w:trPr", NS)
    if trpr is None:
        trpr = ET.Element(f"{{{W_NS}}}trPr")
        tr.insert(0, trpr)
    if trpr.find("w:cantSplit", NS) is None:
        ET.SubElement(trpr, f"{{{W_NS}}}cantSplit")
    if header and trpr.find("w:tblHeader", NS) is None:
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
                for tag in ("w:sz", "w:szCs"):
                    sz = rpr.find(tag, NS)
                    if sz is None:
                        sz = ET.SubElement(rpr, f"{{{W_NS}}}{tag.split(':')[1]}")
                    sz.set(f"{{{W_NS}}}val", str(font_sz))
        tc.append(p)


def _populate_table(
    tbl: ET.Element,
    rows_data: list[list[str]],
    font_sz: int | None = None,
    spacing_val: int | None = None,
) -> None:
    trs = tbl.findall("w:tr", NS)
    assert len(trs) >= 2
    _ensure_tr_props(trs[0], header=True)
    for tc in trs[0].findall("w:tc", NS):
        for p in tc.findall("w:p", NS):
            _add_keep_next_to_paragraph(p)
    template_row = copy.deepcopy(trs[1])
    for old_tr in trs[1:]:
        tbl.remove(old_tr)
    for row_vals in rows_data:
        new_tr = copy.deepcopy(template_row)
        _ensure_tr_props(new_tr, header=False)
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
    summary: dict[str, Any] = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    env_info: dict[str, Any] = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
    sha_sums: dict[str, str] = json.loads((run_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))

    with (run_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))

    run_id = summary["test_run_id"]
    sha = summary["build_commit"]
    sha_short = sha[:12]
    oop43_sha_short = summary["oop43_merge_commit"][:12]
    tester = summary["tester"]
    counts = summary["status"]
    total = summary["total"]
    passed = counts["PASSED"]
    failed = counts["FAILED"]
    blocked = counts["BLOCKED"]
    skipped = counts["SKIPPED"]
    not_run = counts["NOT_RUN"]
    pass_rate = f"{summary['pass_rate']:.2f}%" if summary["pass_rate"] is not None else "N/A"
    conclusion_rate = f"{summary['conclusion_rate']:.2f}%"
    rel_ev = f"sprint-3/oop-73/{run_id}"

    all_passed = failed == 0 and blocked == 0 and skipped == 0 and not_run == 0 and passed == total
    decision_short = (
        "Đề xuất đạt điều kiện chốt phạm vi kiểm chứng OOP-43 trên nhánh sprint-3 (chờ rà soát chéo trên PR)"
        if all_passed
        else f"Còn {failed} ca FAILED — giữ trạng thái FAILED trong CSV và bàn giao danh sách lỗi để tạo task sửa lỗi đầu Sprint 4"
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

    _set_paragraph_text(
        paragraphs[1],
        "Ngưỡng cảnh báo và phát hiện vượt ngưỡng (svc-pond-config & svc-iot-device) — OOP-43 / OOP-73",
    )

    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-73 / OOP-43 (Ngưỡng cảnh báo & phát hiện vượt ngưỡng) / OOP-73"],
            ["Phiên bản / ngày lập", "v1.1 / 01/01/2027 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 3"],
            [
                "Người lập / người thực hiện",
                f"{tester} (QA độc lập, khác người viết OOP-43: Trần Hồng Sơn / trnhongson) — tự động hóa",
            ],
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

    replace_p(
        "[Nêu kết quả chính",
        f"Tính năng lưu ngưỡng, kiểm tra hợp lệ, so ngưỡng theo thời gian duy trì đối xứng và phát sự kiện vượt/phục hồi "
        f"của OOP-43 (PR #57 merge {oop43_sha_short}, bản sprint-3 commit {sha_short}) đã được kiểm thử độc lập trên cụm "
        f"Docker Compose 7 dịch vụ và unit test đồng hồ giả cho đủ {total} ca ở đợt {run_id}: {passed}/{total} PASSED, "
        f"{failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED. Kết luận: {decision_short}.",
    )

    _populate_table(
        tables[1],
        [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]],
        spacing_val=15,
    )

    replace_p(
        "[Tỷ lệ đạt = PASSED/(PASSED + FAILED)",
        f"Tỷ lệ đạt = {passed}/({passed}+{failed}) × 100% = {pass_rate}; tỷ lệ đã kết luận = {conclusion_rate} "
        f"(BLOCKED={blocked}, SKIPPED={skipped}, NOT_RUN={not_run}). Báo cáo chỉ xác nhận phạm vi đã kiểm tra của OOP-43 "
        "(lưu ngưỡng, đồng bộ bản sao ngưỡng, so ngưỡng và phát sự kiện trên RabbitMQ aquacare.events); không xác nhận phần "
        "gửi cảnh báo svc-notification, API GET /api/v1/alerts hay màn hình cài ngưỡng web (Sprint 4).",
    )

    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Trong phạm vi: (1) Lưu ngưỡng độc lập từng ao, áp dụng tức thì không khởi động lại, kiểm tra min < max / dải vật lý / "
        "kiểu số / holdSeconds >= 0 và đọc lại notifyChannels trên svc-pond-config (FR-POND-004); (2) Đồng bộ threshold_projection, "
        "xử lý lũy đẳng trùng eventId (TC-OOP43-01, NFR-REL-004), so ngưỡng theo holdSeconds đối xứng và phát sự kiện đúng "
        "contracts/asyncapi.yaml trên aquacare.events (FR-MON-002); (3) Kênh ẩn vẫn báo động, kênh tắt không báo giả kể cả lúc chờ đồng bộ/offline-sync (FR-POND-003). "
        "Ngoài phạm vi (Sprint 4): svc-notification, GET /api/v1/alerts, màn hình cài ngưỡng web (không chạy TC-MON-03.06, TC-MON-03.12, TC-POND-09.05).",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: v1.0 (01/01/2027) — {tester} — Phát hành báo cáo kiểm chứng độc lập OOP-73 đợt {run_id} trên build {sha_short}. "
        f"v1.1 (01/01/2027) — {tester} — Cập nhật theo rà soát PR #40 của Trần Văn Thái (ThaiDevv): ghi nhận quyết định chốt một phần "
        "V-35 và V-36 ngày 01/01/2027 (người chốt: Trần Văn Thái), nâng Test_Case_Version của TC-POND-08.05 và TC-POND-09.03 lên 1.1, "
        "bổ sung lý do TC-MON-03.03 chạy mức UNIT và chuẩn hóa mã băm SHA256SUMS.json theo LF khớp Git blob.",
    )

    _populate_table(
        tables[2],
        [
            [
                "Build / commit",
                f"Repo ngnsusinn/aquacare-oosd, nhánh sprint-3, commit SHA đầy đủ: {sha}\n"
                f"(bao gồm merge commit OOP-43 PR #57: {summary['oop43_merge_commit']})",
            ],
            [
                "Môi trường / dữ liệu",
                "LOCAL (Docker Compose cô lập từ bản xuất sạch aquacare-oosd@13895a7): PostgreSQL 15, RabbitMQ 3.13 "
                "(gắn hàng đợi test qa.oop73.events vào aquacare.events), Mosquitto 2.0 TLS 8883, Kong 3.8, svc-identity, "
                "svc-pond-config, svc-iot-device; 10 MAC mẫu Flyway V2; mật khẩu & cặp khóa RSA-2048 sinh động tạm thời.",
            ],
            [
                "Nền tảng / công cụ",
                f"{env_info['os']}; {env_info['docker']}; {env_info['compose']}; {env_info['openssl']}; "
                f"Python {env_info['python']} (paho-mqtt); {env_info['jdk']}.",
            ],
            [
                "Phụ thuộc / cấu hình",
                "Hợp đồng contracts/openapi.yaml (0.2.4/0.2.5) và contracts/asyncapi.yaml (0.2.3); "
                "hàng đợi test qa.oop73.events bind 5 routing keys (pond.threshold.updated, device.threshold.breached, "
                "device.threshold.recovered, pond.sensor-mask.changed, device.sensor-mask.applied); "
                "V-35 (dải TDS 0–1000 ppm, nhiệt độ 0–60 °C, mực nước 0–100 %) và V-36 (API đọc ao trả lại notifyChannels) "
                "đã chốt phần liên quan ngày 01/01/2027 (người chốt: Trần Văn Thái); phần còn mở của V-35/V-36 thuộc phạm vi sau OOP-43.",
            ],
            [
                "Thời gian / thực hiện",
                f"Bắt đầu: {summary['started_at']}; Kết thúc: {summary['finished_at']} "
                f"(Unit: {summary['unit_duration_seconds']}s; Integration 18 ca gồm 2 cửa sổ thực 5 phút song song: "
                f"{summary['integration_duration_seconds']}s); Chế độ: AUTOMATED.",
            ],
        ],
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        f"Phương pháp thực thi: (1) Xuất sạch mã nguồn ngnsusinn/aquacare-oosd@{sha_short} ra thư mục tạm ngoài Git, dựng cụm "
        "Docker Compose 7 dịch vụ kèm cổng RabbitMQ Management nội bộ 127.0.0.1:15672; "
        "(2) Chạy bộ unit test Java thuần đồng hồ giả (tests/sprint-3/oop-73/run_unit_tests.py) biên dịch trực tiếp cùng "
        "ThresholdEvaluator.java trong container Maven/JDK 21 cho TC-MON-03.02 và TC-MON-03.03 (riêng TC-MON-03.03 được MON.md "
        "ghi mức INTEGRATION nhưng thực thi ở mức UNIT vì ca yêu cầu đồng hồ giả để kiểm tra chính xác biên giây holdSeconds=60 "
        "như 59s/61s và chuỗi 50s–5s–50s reset bộ đếm mà không bị nhiễu trễ thời gian thực, trong khi cụm Docker không có cổng tiêm "
        "đồng hồ giả và repo test chưa đồng bộ mã Sprint 3/Testcontainers; luồng tích hợp MQTT→PostgreSQL→RabbitMQ của holdSeconds=60 "
        "đã được kiểm chứng ở TC-MON-03.01, TC-MON-03.05 và TC-MON-04.02); "
        "(3) Chạy bộ tích hợp 18 ca (tests/sprint-3/oop-73/run_oop43_integration.py) đi qua Kong + Mosquitto TLS 8883 + "
        "PostgreSQL 15 + RabbitMQ aquacare.events (Phase A 9 ca tuần tự, Phase B 9 ca giữ ngưỡng thời gian thực chạy song song "
        "trên 7 luồng cô lập bằng các MAC riêng, gồm đủ cửa sổ 5 phút cho TC-POND-06.03 và TC-MON-03.10); "
        "(4) Toàn bộ mật khẩu/JWT bị che (***REDACTED***) trước khi lưu log, dọn sạch hàng đợi test, xóa ao thử và hạ container sau chạy.",
    )

    table4_rows: list[list[str]] = []
    for row in csv_rows:
        tc_cell = (
            f"{row['Test_Case_ID']} v{row['Test_Case_Version']} ({row['Execution_ID']})\n"
            f"[{row['Test_Level']} · {row['Priority']}] {row['Requirement_IDs']}"
        )
        exp_cell = f"Dữ liệu: {row['Test_Data']}\nKỳ vọng: {row['Expected_Result']}"
        act_cell = f"{row['Actual_Result']} (Thời lượng: {row['Duration_Seconds']}s)"
        ev_tag = "EV-02 (UNIT)" if row["Test_Level"] == "UNIT" else "EV-03..05 (INTEGRATION)"
        st_cell = f"{row['Status']}\n{ev_tag}"
        table4_rows.append([tc_cell, exp_cell, act_cell, st_cell])

    _populate_table(tables[3], table4_rows, font_sz=18, spacing_val=20)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên tổng hợp đủ {total} ca kiểm thử trong phạm vi OOP-73 (19 ca từ POND.md/MON.md và 1 ca bổ sung TC-OOP43-01), "
        f"khớp 1-1 với nhật ký thực thi docs/testing/{rel_ev}/test-results.csv (UTF-8 BOM, CRLF, đủ 27 cột). "
        "Mọi giá trị HTTP, bản ghi PostgreSQL và bản tin RabbitMQ đều thu từ lượt chạy thực tế.",
    )

    failed_rows = [r for r in csv_rows if r["Status"] == "FAILED"]
    defect_table_rows: list[list[str]] = []
    if failed_rows:
        for fr in failed_rows:
            defect_table_rows.append([
                f"{fr['Test_Case_ID']} ({fr['Execution_ID']}) — FAILED / OOP-43",
                f"Ảnh hưởng: {fr['Actual_Result']}\nTái hiện: xem cột Test_Steps/Evidence_URLs trong CSV ({rel_ev}/test-results.csv).",
                "Người theo dõi: Nguyễn Sun Sin (ngnsusinn) — Đề xuất tạo task sửa lỗi đầu Sprint 4 (không tạo Bug Jira trong Sprint 3).",
            ])
    else:
        defect_table_rows.append([
            "Không phát hiện lỗi sản phẩm trong phạm vi OOP-43 (0 FAILED / 0 Bug)",
            f"Toàn bộ {passed}/{total} ca kiểm thử đạt PASSED ở đợt {run_id}, không phát sinh bản tin DLQ và không có container restart.",
            "Không cần tạo task sửa lỗi cho phạm vi OOP-43; không tạo Bug Jira trong Sprint 3.",
        ])

    defect_table_rows.extend([
        [
            "V-35 (chốt một phần ngày 01/01/2027 — Trần Văn Thái): Đã chốt dải cảm biến; mã lỗi đầu dò còn mở",
            "Phần đã chốt (01/01/2027, người chốt: Trần Văn Thái): dải TDS 0–1000 ppm và nhiệt độ 0–60 °C theo SRS HW-001..003; "
            "mực nước tính bằng phần trăm, dải 0–100. svc-pond-config (SensorChannel.java) áp dụng đúng các dải này nên "
            "TC-POND-09.02 (v1.0) và TC-POND-09.03 (v1.1) giữ PASSED. Bộ giả lập hiện vẫn dùng TDS 0–2000 và TEMP 0–50. "
            "Phần còn mở của V-35: danh sách mã lỗi đầu dò và giá trị value khi lỗi.",
            "Đồng bộ bộ giả lập theo dải đã chốt (TDS 0–1000 ppm, TEMP 0–60 °C) và tiếp tục chốt phần mã lỗi đầu dò / value khi lỗi cho các ca liên quan (không ảnh hưởng OOP-43).",
        ],
        [
            "V-36 (chốt một phần ngày 01/01/2027 — Trần Văn Thái) & phạm vi Sprint 4 (svc-notification / Web UI)",
            "Phần đã chốt (01/01/2027, người chốt: Trần Văn Thái): API đọc ao phải trả lại notifyChannels đã lưu; "
            "OOP-43 đã bổ sung notifyChannels vào SensorChannelConfig (OpenAPI 0.2.4) nên TC-POND-08.05 (v1.1) giữ PASSED. "
            "Phần còn mở của V-36 để Sprint 4: đưa kênh nhận và tên ao vào sự kiện ngưỡng cho svc-notification. "
            "Ngoài ra, lưu/đọc GET /api/v1/alerts, gửi cảnh báo đa kênh và màn hình cài ngưỡng web thuộc Sprint 4 "
            "(chưa chạy TC-MON-03.06, TC-MON-03.12, TC-POND-09.05); svc-pond-config chưa có consumer device.sensor-mask.applied nên "
            "sensor_configs.syncStatus vẫn giữ PENDING_SYNC trong khi svc-iot-device đã cập nhật mask_sync_status=SYNCED (ghi nhận ở TC-POND-06.03).",
            "Theo dõi phần còn mở của V-36 (đưa kênh nhận & tên ao vào sự kiện), svc-notification, đồng bộ trạng thái syncStatus và giao diện web ở các task Sprint 4; không đánh FAILED cho OOP-43.",
        ],
        [
            "Ghi nhận mức thực thi TC-MON-03.03 (UNIT so với INTEGRATION trong MON.md)",
            "MON.md ghi TC-MON-03.03 ở mức INTEGRATION (LOCAL MT-1, đồng hồ giả). Trong OOP-73 ca được chạy ở mức UNIT bằng đồng hồ giả trực tiếp trên "
            "ThresholdEvaluator.evaluateTransition(...) để kiểm tra chính xác biên 59s/61s và chuỗi 50s–5s–50s reset bộ đếm không bị nhiễu thời gian thực, "
            "vì cụm Docker không có cổng tiêm đồng hồ giả và repo test chưa đồng bộ mã Sprint 3/Testcontainers.",
            "Luồng tích hợp MQTT→PostgreSQL→RabbitMQ cho holdSeconds=60 đã được phủ ở TC-MON-03.01, TC-MON-03.05 và TC-MON-04.02; sẽ chuyển lớp unit test vào services/svc-iot-device/src/test/java khi repo test đồng bộ mã Sprint 3.",
        ],
    ])
    _populate_table(tables[4], defect_table_rows, font_sz=19, spacing_val=35)

    if failed_rows:
        failed_ids = ", ".join(f"{r['Test_Case_ID']} ({r['Execution_ID']})" for r in failed_rows)
        replace_p(
            "[Nếu không phát hiện lỗi",
            f"Phát hiện {len(failed_rows)} ca FAILED: {failed_ids}. Theo quy định Sprint 3, giữ FAILED trong CSV, không tạo Bug Jira và bàn giao vào đầu Sprint 4 (người theo dõi: Nguyễn Sun Sin).",
        )
    else:
        replace_p(
            "[Nếu không phát hiện lỗi",
            f"Không phát hiện lỗi sản phẩm (0 FAILED, 0 BLOCKED, 0 Bug) trong toàn bộ {passed}/{total} ca đã thực thi trên commit {sha_short}. "
            "Quyết định chốt một phần V-35, V-36 ngày 01/01/2027 (Trần Văn Thái), các phần còn mở/ngoài phạm vi Sprint 3 (mã lỗi đầu dò của V-35, "
            "đưa kênh nhận & tên ao vào sự kiện của V-36, svc-notification, syncStatus phía svc-pond-config) và lý do TC-MON-03.03 chạy mức UNIT đã được ghi nhận rõ ở bảng trên.",
        )

    ev_rows = [
        [
            "EV-01",
            f"docs/testing/{rel_ev}/test-results.csv\nNguồn: generate_artifacts.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...",
            f"Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF) cho đủ {total} ca kiểm thử OOP-73 (TC-POND-08.05 & TC-POND-09.03 phiên bản 1.1).",
        ],
        [
            "EV-02",
            f"docs/testing/{rel_ev}/UNIT/{{unit-results.json,evidence.json,execution.log}}\nNguồn: run_unit_tests.py (JDK 21 / Maven 3.9.9)\nSHA-256 unit-results.json: {sha_sums.get('UNIT/unit-results.json', '')[:16]}...",
            "Bằng chứng unit test đồng hồ giả cho TC-MON-03.02 (6 điểm biên) và TC-MON-03.03 (3 chuỗi holdSeconds A/B/C; chạy mức UNIT thay vì INTEGRATION như MON.md để kiểm chính xác biên 59s/61s và 50s–5s–50s).",
        ],
        [
            "EV-03",
            f"docs/testing/{rel_ev}/INTEGRATION/integration-results.json\nNguồn: run_oop43_integration.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('INTEGRATION/integration-results.json', '')[:16]}...",
            "Kết quả chi tiết 18 ca tích hợp gồm bảng HTTP 9 cặp (09.02), 6 biến thể (09.04), trạng thái DB, PID container và độ trễ phát sự kiện.",
        ],
        [
            "EV-04",
            f"docs/testing/{rel_ev}/INTEGRATION/events.jsonl\nNguồn: hàng đợi RabbitMQ qa.oop73.events ({summary['finished_at']})\nSHA-256: {sha_sums.get('INTEGRATION/events.jsonl', '')[:16]}...",
            "Toàn bộ bản tin JSON thu trực tiếp từ exchange aquacare.events (ThresholdUpdated, ThresholdBreached, ThresholdRecovered, SensorMaskChanged, SensorMaskApplied).",
        ],
        [
            "EV-05",
            f"docs/testing/{rel_ev}/INTEGRATION/{{execution.log,containers.log}}\nNguồn: runner & docker logs đã che bí mật\nSHA-256 execution.log: {sha_sums.get('INTEGRATION/execution.log', '')[:16]}...",
            "Nhật ký thực thi theo thời gian thực có dấu giờ +07:00 và log dịch vụ svc-pond-config, svc-iot-device (đã loại bỏ hoàn toàn mật khẩu/JWT).",
        ],
        [
            "EV-06",
            f"docs/testing/{rel_ev}/{{environment.json,summary.json,SHA256SUMS.json}}\nNguồn: generate_artifacts.py ({summary['finished_at']})",
            f"Thông số môi trường chạy (OS, Docker, Compose, Python, JDK 21) và mã băm SHA-256 chuẩn hóa LF khớp 100% Git blob cho toàn bộ {len(sha_sums)} tệp bằng chứng.",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=19, spacing_val=38)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ bằng chứng dạng CSV, JSON, JSONL và log dịch vụ được lưu trong docs/testing/{rel_ev}/ "
        "và kiểm chứng tính toàn vẹn qua SHA256SUMS.json. Không chứa mật khẩu, JWT hay chứng chỉ riêng. "
        "Mọi đường dẫn Evidence_URLs trong CSV tính tương đối từ docs/testing/.",
    )

    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-73: (1) Kiểm thử độc lập bởi {tester} (khác người viết OOP-43: Trần Hồng Sơn); "
        f"(2) Thực thi đủ {total} ca theo danh mục (19 ca POND/MON + 1 ca bổ sung TC-OOP43-01), đạt {passed}/{total} PASSED, {failed} FAILED; "
        "(3) Bàn giao đầy đủ đặc tả ca và mã kiểm thử trong tests/sprint-3/oop-73/, CSV 27 cột + bằng chứng tại "
        f"docs/testing/{rel_ev}/, báo cáo Word đơn sắc docs/testing/sprint-3/oop-73/REPORT.docx và cập nhật tests/sprint-3/README.md; "
        "(4) Không sửa mã sản phẩm và không sửa docs/testing/test-results.csv chung. "
        "Điều kiện còn mở: hoàn tất rà soát chéo trên PR vào nhánh sprint-3 của ThaiDevv/Aquacare-Test và duyệt ca bổ sung TC-OOP43-01.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: CSV đợt chạy: docs/testing/{rel_ev}/test-results.csv; Thư mục bằng chứng: docs/testing/{rel_ev}/; "
        "Mã kiểm thử & đặc tả: tests/sprint-3/oop-73/; Báo cáo Word: docs/testing/sprint-3/oop-73/REPORT.docx; "
        "Danh mục Sprint 3: tests/sprint-3/README.md; Bug Jira: Không tạo trong Sprint 3; Trạng thái rà soát: PENDING.",
    )

    _populate_table(
        tables[6],
        [
            [
                "Đề xuất của người lập",
                f"Đề xuất chốt kết quả kiểm chứng OOP-73 cho OOP-43 ({passed}/{total} PASSED, {failed} FAILED, {blocked} BLOCKED) "
                "sau khi hoàn tất rà soát chéo PR trên nhánh sprint-3.",
            ],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát lại (đã cập nhật hồ sơ v1.1 theo góp ý PR #40 của Trần Văn Thái ngày 01/01/2027)"],
            [
                "Ý kiến / điều kiện còn mở",
                "Chờ Trần Văn Thái (ThaiDevv) rà soát lại hồ sơ v1.1 (CSV, SHA256SUMS.json khớp LF, báo cáo Word, README và đặc tả TC-OOP43-01) trên PR #40 trước khi merge vào sprint-3; không tự điền phê duyệt.",
            ],
        ],
    )

    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Đặc tả task OOP-73 ([Kiểm chứng][S3] Kiểm thử ngưỡng cảnh báo và phát hiện vượt ngưỡng (OOP-43)) và Jira OOP-43; "
        f"(2) Bản mã ngnsusinn/aquacare-oosd nhánh sprint-3 commit {sha} (gồm PR #57 merge {oop43_sha_short}); "
        "(3) Bộ đặc tả ca docs/testing/test-cases/POND.md (v1.1 cho TC-POND-08.05, TC-POND-09.03), docs/testing/test-cases/MON.md và đặc tả bổ sung tests/sprint-3/oop-73/test-cases.md; "
        "(4) Quyết định chốt một phần V-35, V-36 ngày 01/01/2027 (Trần Văn Thái) trong docs/testing/TEST-PLAN.md; hợp đồng contracts/openapi.yaml (0.2.4/0.2.5) và contracts/asyncapi.yaml (0.2.3); "
        "(5) Quy ước ghi nhận và mẫu báo cáo tại docs/testing/README.md và docs/testing/templates/TEST-REPORT-TEMPLATE.docx.",
    )

    for k, elem in p_by_prefix.items():
        if k.startswith("Hướng dẫn dùng mẫu:"):
            body.remove(elem)
            break

    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text and "[Mã task]" in t_el.text:
            t_el.text = t_el.text.replace("[Mã task]", "OOP-73 (OOP-43)").replace("[Phiên bản]", "v1.1")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))

    print(f"Đã tạo báo cáo Word đơn sắc tại: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sinh báo cáo Word đơn sắc cho OOP-73.")
    parser.add_argument("--template", default="docs/testing/templates/TEST-REPORT-TEMPLATE.docx")
    parser.add_argument("--run-dir", required=True, help="Thư mục đợt chạy docs/testing/sprint-3/oop-73/<Test_Run_ID>")
    parser.add_argument("--output", default="docs/testing/sprint-3/oop-73/REPORT.docx")
    args = parser.parse_args()
    build_report(Path(args.template), Path(args.run_dir), Path(args.output))


if __name__ == "__main__":
    main()
