"""Sinh báo cáo Word đơn sắc docs/testing/sprint-1/oop-22/REPORT.docx từ mẫu chính thức
docs/testing/templates/TEST-REPORT-TEMPLATE.docx và dữ liệu thực tế trong thư mục RUN-*.

Chỉ dùng thư viện chuẩn Python (zipfile + xml.etree.ElementTree + struct), bảo toàn 100%
trình bày đơn sắc, font Times New Roman, bảng viền mảnh D9D9D9, header/footer và số trang
của mẫu, đồng thời nhúng ảnh chụp bằng chứng PNG có số hình, chú thích và nguồn/thời điểm.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import struct
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
NS = {"w": W_NS}


def _register_namespaces_from_xml(xml_bytes: bytes) -> None:
    text = xml_bytes.decode("utf-8")
    for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_]+)="([^"]+)"', text):
        ET.register_namespace(prefix, uri)
    ET.register_namespace("wp", WP_NS)
    ET.register_namespace("a", A_NS)
    ET.register_namespace("pic", PIC_NS)
    ET.register_namespace("r", R_NS)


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
        tc.append(p)


def _populate_table(
    tbl: ET.Element,
    rows_data: list[list[str]],
    font_sz: int | None = None,
    spacing_val: int | None = None,
) -> None:
    trs = tbl.findall("w:tr", NS)
    assert len(trs) >= 2, "Template table must have header row + >= 1 data row"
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
        orig_open_tag = m_open.group(1)
        # Ensure drawingml namespaces exist on root if we embedded images
        for prefix, uri in [("wp", WP_NS), ("a", A_NS), ("pic", PIC_NS), ("r", R_NS)]:
            if f"xmlns:{prefix}=" not in orig_open_tag:
                orig_open_tag = orig_open_tag[:-1] + f' xmlns:{prefix}="{uri}">'
        serialized = re.sub(
            r"<\?xml[^>]*\?>\s*<w:[a-zA-Z0-9]+[^>]*>",
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n" + orig_open_tag,
            serialized,
            count=1,
        )
    return serialized.encode("utf-8")


def _png_dimensions(png_bytes: bytes) -> tuple[int, int]:
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n", "Not a PNG image"
    w, h = struct.unpack(">II", png_bytes[16:24])
    return w, h


def _make_image_paragraph(rel_id: str, doc_pr_id: int, name: str, cx: int, cy: int) -> ET.Element:
    xml = f"""
    <w:p xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">
      <w:pPr>
        <w:jc w:val="center"/>
        <w:spacing w:before="100" w:after="40"/>
        <w:keepNext/>
      </w:pPr>
      <w:r>
        <w:drawing>
          <wp:inline distT="0" distB="0" distL="0" distR="0">
            <wp:extent cx="{cx}" cy="{cy}"/>
            <wp:effectExtent l="0" t="0" r="0" b="0"/>
            <wp:docPr id="{doc_pr_id}" name="{name}"/>
            <wp:cNvGraphicFramePr>
              <a:graphicFrameLocks noChangeAspect="1"/>
            </wp:cNvGraphicFramePr>
            <a:graphic>
              <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                <pic:pic>
                  <pic:nvPicPr>
                    <pic:cNvPr id="{doc_pr_id}" name="{name}"/>
                    <pic:cNvPicPr/>
                  </pic:nvPicPr>
                  <pic:blipFill>
                    <a:blip r:embed="{rel_id}"/>
                    <a:stretch><a:fillRect/></a:stretch>
                  </pic:blipFill>
                  <pic:spPr>
                    <a:xfrm>
                      <a:off x="0" y="0"/>
                      <a:ext cx="{cx}" cy="{cy}"/>
                    </a:xfrm>
                    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                    <a:ln w="9525"><a:solidFill><a:srgbClr val="D9D9D9"/></a:solidFill></a:ln>
                  </pic:spPr>
                </pic:pic>
              </a:graphicData>
            </a:graphic>
          </wp:inline>
        </w:drawing>
      </w:r>
    </w:p>
    """
    return ET.fromstring(xml)


def _make_caption_paragraph(caption: str) -> ET.Element:
    xml = f"""
    <w:p xmlns:w="{W_NS}">
      <w:pPr>
        <w:jc w:val="center"/>
        <w:spacing w:before="20" w:after="160"/>
      </w:pPr>
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
          <w:i/>
          <w:sz w:val="19"/>
          <w:szCs w:val="19"/>
          <w:color w:val="333333"/>
        </w:rPr>
        <w:t xml:space="preserve"></w:t>
      </w:r>
    </w:p>
    """
    p = ET.fromstring(xml)
    p.find(".//w:t", NS).text = caption
    return p


def build_report(template_path: Path, evidence_dir: Path, out_path: Path, version: str = "v1.0") -> None:
    summary: dict[str, Any] = json.loads((evidence_dir / "summary.json").read_text(encoding="utf-8"))
    env_info: dict[str, Any] = json.loads((evidence_dir / "environment.json").read_text(encoding="utf-8"))
    provenance: dict[str, Any] = json.loads((evidence_dir / "provenance.json").read_text(encoding="utf-8"))
    sha_sums: dict[str, str] = json.loads((evidence_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))
    kong_lat: dict[str, Any] = json.loads(
        (evidence_dir / "TC-OOP9-03" / "latency-kong.json").read_text(encoding="utf-8")
    )
    mock_lat: dict[str, Any] = json.loads(
        (evidence_dir / "TC-OOP9-06" / "mock-latency.json").read_text(encoding="utf-8")
    )

    with (evidence_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))

    run_id = summary["run"]
    web_sha = summary["web_sha"]
    backend_sha = summary["backend_sha"]
    tester = summary["tester"]
    counts = summary["status"]
    total = summary["total"]
    passed = counts.get("PASSED", 0)
    failed = counts.get("FAILED", 0)
    blocked = counts.get("BLOCKED", 0)
    skipped = counts.get("SKIPPED", 0)
    not_run = counts.get("NOT_RUN", 0)
    pass_rate = f"{summary['pass_rate']:.2f}%" if summary.get("pass_rate") is not None else "N/A"
    conclusion_rate = f"{summary['conclusion_rate']:.2f}%"
    rel_ev = f"sprint-1/oop-22/{run_id}"

    all_passed = failed == 0 and blocked == 0 and skipped == 0 and not_run == 0 and passed == total
    decision_short = (
        "Đề xuất đủ điều kiện chốt phạm vi OOP-9 (chờ rà soát chéo trên PR vào nhánh sprint-1)"
        if all_passed
        else f"Chưa đủ điều kiện chốt — còn {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED cần xử lý"
    )

    with zipfile.ZipFile(template_path, "r") as zin:
        doc_xml_orig = zin.read("word/document.xml")
        ftr_xml_orig = zin.read("word/footer1.xml")
        hdr_xml_orig = zin.read("word/header1.xml")
        rels_xml_orig = zin.read("word/_rels/document.xml.rels")
        ct_xml_orig = zin.read("[Content_Types].xml")
        other_entries = {
            name: zin.read(name)
            for name in zin.namelist()
            if name
            not in (
                "word/document.xml",
                "word/footer1.xml",
                "word/header1.xml",
                "word/_rels/document.xml.rels",
                "[Content_Types].xml",
            )
        }

    _register_namespaces_from_xml(doc_xml_orig)
    root = ET.fromstring(doc_xml_orig)
    body = root.find("w:body", NS)
    assert body is not None

    paragraphs = [el for el in body if el.tag == f"{{{W_NS}}}p"]
    tables = [el for el in body if el.tag == f"{{{W_NS}}}tbl"]
    assert len(tables) == 7, f"Expected 7 tables in template, got {len(tables)}"

    for p in paragraphs:
        pstyle = p.find("w:pPr/w:pStyle", NS)
        if pstyle is not None and pstyle.get(f"{{{W_NS}}}val") == "Heading1":
            _add_keep_next(p)

    _set_paragraph_text(
        paragraphs[1],
        "Thẻ pH thời gian thực trên trang ao cổng Người nuôi — OOP-9 / OOP-22",
    )

    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-22 / OOP-9 (Thẻ pH thời gian thực trên dashboard) / OOP-22 (Kiểm chứng OOP-9)"],
            ["Phiên bản / ngày lập", f"{version} / 21/12/2026 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 1"],
            [
                "Người lập / người thực hiện",
                f"{tester} (QA độc lập, khác người triển khai OOP-9 Tú Nguyễn Phúc Cẩm) — Playwright TypeScript (POM) + Unit Test (tests/sprint-1/oop-22/)",
            ],
            ["Người rà soát / trạng thái", "Chưa phân công / PENDING (chờ rà soát chéo trên PR vào nhánh sprint-1)"],
        ],
    )

    p_by_prefix = {}
    for p in paragraphs:
        txt = "".join(t.text or "" for t in p.findall(".//w:t", NS)).strip()
        p_by_prefix[txt[:45]] = p

    def replace_p(prefix: str, new_text: str) -> ET.Element:
        for k, elem in p_by_prefix.items():
            if k.startswith(prefix):
                _set_paragraph_text(elem, new_text)
                return elem
        raise KeyError(f"Không tìm thấy đoạn văn mẫu bắt đầu bằng: {prefix!r}")

    ks = kong_lat["stats"]
    ms = mock_lat["stats"]
    replace_p(
        "[Nêu kết quả chính",
        f"Bản triển khai thẻ pH thời gian thực OOP-9 từ PR #24 (repo ngnsusinn/aquacare-oosd, commit {web_sha}) "
        f"kết hợp hạ tầng Kong/Mosquitto/PostgreSQL/RabbitMQ/svc-iot-device và bộ giả lập OOP-6 trên nhánh sprint-1 "
        f"(commit {backend_sha}) đã được kiểm thử độc lập trên toàn bộ 8 nhóm ca kiểm thử "
        f"(16 bản ghi thực thi chi tiết: TC-OOP9-01 đến TC-OOP9-08B, bổ sung kiểm chứng đường thật TC-OOP9-05B-KONG "
        f"và bộ unit test TC-OOP9-UNIT-TELEMETRY) trong đợt chạy {run_id}. "
        f"Kết quả hành vi: {passed}/{total} PASSED, {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED, {not_run} NOT_RUN. "
        f"Độ trễ cập nhật DOM qua Kong (12 mẫu): trung vị {ks['medianMs']} ms, p95 {ks['p95Ms']} ms, max {ks['maxMs']} ms (< 1.000 ms); "
        f"đối chứng chế độ mock (10 mẫu): trung vị {ms['medianMs']} ms, p95 {ms['p95Ms']} ms, max {ms['maxMs']} ms. "
        f"Quyết định đề xuất: {decision_short}. "
        "Lưu ý: báo cáo chỉ xác nhận phạm vi thẻ pH thời gian thực Sprint 1 (OOP-9), không suy ra mức sẵn sàng production hoặc các cảm biến/tính năng của Sprint 2–3.",
    )

    _populate_table(
        tables[1],
        [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]],
    )

    replace_p(
        "[Tỷ lệ đạt = PASSED/(PASSED + FAILED)",
        f"Tỷ lệ đạt = {passed} / ({passed} + {failed}) × 100% = {pass_rate}. "
        f"Tỷ lệ đã kết luận = ({passed} + {failed}) / {total} × 100% = {conclusion_rate}. "
        f"Số ca BLOCKED = {blocked}; SKIPPED = {skipped}; NOT_RUN = {not_run}. "
        "Độ ổn định tự động hóa: cả hai bộ Playwright (tích hợp qua Kong thật gồm 6 ca và bộ Unit + Mock/UI gồm 15 ca) "
        "đều chạy PASS 2 lượt liên tiếp trên Google Chrome thật (chế độ headed, 1920×1080) trước khi tổng hợp báo cáo.",
    )

    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Phạm vi đã kiểm tra: component PhCard (PhCard.tsx), hook WebSocket usePondPh (usePondPh.ts), "
        "bộ phân tích telemetry.ts (readPh), trang ao PondPage (PondPage.tsx), kiểu responsive pond.css, "
        "chế độ WebSocket giả dev:mock (scripts/pond-demo.mjs) và luồng nhận số đo thực tế từ simulator.py -> Mosquitto -> svc-iot-device -> Kong -> trình duyệt. "
        "Đối chiếu quy ước /ws/v1/ponds/{pondId}/live trong contracts/openapi.yaml, định dạng frame telemetry OOP-7 trong web/README.md "
        "và các yêu cầu SRS FR-MON-001 (TC-MON-01, TC-MON-02), NFR-PERF-001 (TC-NFR-01), COM-004, SW-003. "
        "Ngoài phạm vi đợt này (không đánh FAILED cho OOP-9): " + "; ".join(summary["out_of_scope_not_failed"]) + ".",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: {version} — 21/12/2026 (+07:00) — {tester} — Phát hành báo cáo kiểm thử đợt chạy {run_id} "
        f"cho PR #24 (commit {web_sha[:12]}) tích hợp backend nhánh sprint-1 ({backend_sha[:12]}).",
    )

    _populate_table(
        tables[2],
        [
            [
                "Build / commit",
                f"Frontend (PR #24): ngnsusinn/aquacare-oosd commit {web_sha}\n"
                f"Backend & Simulator (nhánh sprint-1): ngnsusinn/aquacare-oosd commit {backend_sha}",
            ],
            [
                "Môi trường / dữ liệu",
                "LOCAL (checkout cô lập vào thư mục tạm ngoài repo kiểm chứng); web/.env.local với VITE_KONG_BASE_URL=http://localhost:8000; "
                "ánh xạ Ao 01 (11111111-1111-4111-8111-111111111111 / A1B2C3D4E5F6) và Ao 02 (22222222-2222-4222-8222-222222222222 / B1B2C3D4E5F6); "
                "chỉ dùng token giả lập demo-oop9 và tài khoản MQTT dev công khai.",
            ],
            ["Nền tảng / công cụ", env_info["platform_summary"]],
            [
                "Phụ thuộc / cấu hình",
                "Stack Docker Compose cô lập trong WSL2 (project oop22): kong:3.8 (127.0.0.1:8000), eclipse-mosquitto:2.0.20 (127.0.0.1:1883 với deploy/mosquitto ACL), "
                "pgvector/pgvector:pg15 (127.0.0.1:5432, bootstrap 7 schema/7 role OOP-3), rabbitmq:3.13-management-alpine, "
                "oop22-svc-iot-device:0.1.0 (build từ Dockerfile JDK 21 + Flyway V1, 127.0.0.1:8083). Riêng TC-OOP9-06 chạy sau khi dừng sạch Docker stack.",
            ],
            [
                "Thời gian / thực hiện",
                f"Bắt đầu: {summary['started_at']}; Kết thúc: {summary['finished_at']}; "
                "Chế độ: AUTOMATED (Playwright TypeScript POM, headed Chrome 1920×1080 + responsive 1280×800 / 390×844 / 400×800, 2 lượt liên tiếp PASS).",
            ],
        ],
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        "Phương pháp thực thi: (1) Checkout cô lập PR #24 và nhánh sprint-1 ra thư mục tạm, tuyệt đối không sửa mã sản phẩm; "
        "(2) Chạy npm ci, typecheck, lint, build trên web/ (scripts/run-build-checks.mjs) và 9 unit test trên readPh() của telemetry.ts; "
        "(3) Dựng stack Kong + Mosquitto + PostgreSQL + RabbitMQ + svc-iot-device trong WSL2 Docker Compose, chạy bộ Playwright tích hợp "
        "(TC-OOP9-01..04, TC-OOP9-05B-KONG, TC-OOP9-07C) kết hợp tools/node-simulator/simulator.py cùng chạy trên Windows host để đồng bộ đồng hồ đo độ trễ; "
        "(4) Dừng hoàn toàn Docker Compose (docker compose down -v, xác nhận cổng 8000 đóng) rồi chạy bộ độc lập dev:mock và Controlled WS Gateway "
        "(TC-OOP9-05A..05D, TC-OOP9-06, TC-OOP9-07A..07B, TC-OOP9-08A..08B); "
        "(5) Chạy lại đủ 2 lượt liên tiếp chế độ headed Chrome để xác nhận không flaky trước khi xuất CSV và báo cáo Word.",
    )

    ev_id_map = {
        "TC-OOP9-01": "EV-01, EV-02, EV-04",
        "TC-OOP9-02": "EV-01, EV-04, EV-08",
        "TC-OOP9-03": "EV-01, EV-05, EV-08",
        "TC-OOP9-04": "EV-01, EV-04, EV-08",
        "TC-OOP9-05A": "EV-01, EV-06, EV-08",
        "TC-OOP9-05B": "EV-01, EV-06, EV-08",
        "TC-OOP9-05B-KONG": "EV-01, EV-06, EV-08",
        "TC-OOP9-05C": "EV-01, EV-06, EV-08",
        "TC-OOP9-05D": "EV-01, EV-06, EV-08",
        "TC-OOP9-06": "EV-01, EV-05, EV-06, EV-08",
        "TC-OOP9-07A": "EV-01, EV-07, EV-08",
        "TC-OOP9-07B": "EV-01, EV-07, EV-08",
        "TC-OOP9-07C": "EV-01, EV-07, EV-08",
        "TC-OOP9-08A": "EV-01, EV-03, EV-07, EV-08",
        "TC-OOP9-08B": "EV-01, EV-07, EV-08",
        "TC-OOP9-UNIT-TELEMETRY": "EV-01, EV-03, EV-08",
    }

    table4_rows: list[list[str]] = []
    for row in csv_rows:
        tc_id = row["Test_Case_ID"]
        tc_cell = f"{tc_id} ({row['Execution_ID']})\nSRS: {row['Requirement_IDs']}"
        exp_cell = f"Dữ liệu: {row['Test_Data']}\nKỳ vọng: {row['Expected_Result']}"
        act_cell = f"{row['Actual_Result']} (Thời lượng: {row['Duration_Seconds']}s)"
        st_cell = f"{row['Status']}\n{ev_id_map.get(tc_id, 'EV-01, EV-08')} ({run_id})"
        table4_rows.append([tc_cell, exp_cell, act_cell, st_cell])
    _populate_table(tables[3], table4_rows, font_sz=17, spacing_val=30)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên liệt kê đầy đủ {total} bản ghi thực thi (bao phủ TC-OOP9-01 đến TC-OOP9-08B, bổ sung kiểm chứng đường thật TC-OOP9-05B-KONG "
        f"và unit test TC-OOP9-UNIT-TELEMETRY), khớp 1-1 với docs/testing/{rel_ev}/test-results.csv (UTF-8 BOM, CRLF, đủ 27 cột).",
    )

    table5_rows: list[list[str]] = [
        [
            "Không phát hiện lỗi sản phẩm (0 Bug / 0 FAILED)",
            f"Toàn bộ {passed}/{total} bản ghi kiểm thử trong phạm vi OOP-9 đạt PASSED ở đợt chạy {run_id}, "
            "bao gồm luồng thời gian thực qua Kong, độ trễ < 1 giây, tự kết nối lại sau sự cố svc-iot-device, xử lý lỗi đầu dò, lọc bản tin và responsive.",
            "Không cần tạo Bug nhãn kiem-chung cho OOP-9 ở đợt chạy này.",
        ],
        [
            "Quan sát kỹ thuật về hạ tầng & kiểm thử (không phải lỗi OOP-9)",
            "(1) Khi dừng container svc-iot-device bằng docker stop, Tomcat đóng WebSocket trong ~212 ms (thẻ pH chuyển Mất kết nối ngay lập tức, đạt <= 5 giây), "
            "còn Spring Integration Paho MQTT adapter chờ thêm ~5,6 giây mới thoát hoàn toàn tiến trình JVM; "
            "(2) Trong chế độ dev:mock, khi gõ lệnh silent, sau ~4,5 giây thẻ báo Mất kết nối và 500 ms sau backoff mở lại socket (chuyển Đang chờ dữ liệu rồi lặp lại chu kỳ 4,5 giây) do mock vẫn chấp nhận TCP/WS trong chế độ silent — hành vi khớp thiết kế usePondPh.ts + pond-demo.mjs; "
            "(3) Image PostgreSQL trong services/docker-compose.java.yml của nhánh sprint-1 là pgvector/pgvector:pg15 (khớp OOP-3/OOP-18).",
            "Ghi nhận làm tài liệu tham chiếu khi kiểm thử lại ở các sprint sau.",
        ],
        [
            "Phụ thuộc / hạng mục ngoài phạm vi Sprint 1",
            "3 thẻ cảm biến còn lại (TDS, nhiệt độ, mực nước), Ẩn/Tắt thẻ, biểu đồ lịch sử (Sprint 3); "
            "xác minh chữ ký JWT và phân quyền sở hữu ao từ svc-identity (Sprint 2); "
            "heartbeat tầng ứng dụng trên WebSocket của svc-iot-device cho tình huống mạng im lặng mà socket chưa đóng ở chế độ Kong thật.",
            "Theo dõi ở các task Sprint 2–3 tương ứng; không đánh FAILED cho OOP-9.",
        ],
    ]
    _populate_table(tables[4], table5_rows, font_sz=18, spacing_val=35)

    replace_p(
        "[Nếu không phát hiện lỗi",
        f"Kết quả đợt chạy {run_id}: {passed}/{total} PASSED, {failed} FAILED, {blocked} BLOCKED. "
        "Không có lỗi sản phẩm phát sinh nên không tạo mã Bug giả; đã tách bạch rõ các quan sát kỹ thuật và giới hạn ngoài phạm vi Sprint 1.",
    )

    ev_rows = [
        [
            "EV-01",
            f"docs/testing/{rel_ev}/test-results.csv\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...",
            f"Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF) cho đủ {total} bản ghi TC-OOP9-01..08B và Unit test.",
        ],
        [
            "EV-02",
            f"docs/testing/{rel_ev}/01-npm-ci.log .. 04-build.log & build-checks.json",
            "Log đầy đủ 4 lệnh npm ci (0 vulnerabilities), typecheck, lint, build trên bản PR #24 (tất cả exit=0).",
        ],
        [
            "EV-03",
            f"docs/testing/{rel_ev}/playwright-mock.json & playwright-kong.json",
            "Báo cáo JSON Playwright chi tiết: 9/9 unit test readPh(), 6/6 ca Kong tích hợp và 6 nhóm ca Mock/UI.",
        ],
        [
            "EV-04",
            f"docs/testing/{rel_ev}/TC-OOP9-01/ws-trace.json, docker-stack.log & ảnh TC-OOP9-01, 02, 04",
            "Dấu vết WebSocket đi qua Kong (:8000, không token trong URL, auth frame chuẩn), trạng thái 5 container và ảnh chụp kết nối/mất kết nối/tự nối lại.",
        ],
        [
            "EV-05",
            f"docs/testing/{rel_ev}/TC-OOP9-03/latency-kong.json & TC-OOP9-06/mock-latency.json",
            f"Dữ liệu đo độ trễ chi tiết 12 mẫu Kong (median={ks['medianMs']}ms, p95={ks['p95Ms']}ms, max={ks['maxMs']}ms) và 10 mẫu đối chứng mock (median={ms['medianMs']}ms, p95={ms['p95Ms']}ms, max={ms['maxMs']}ms).",
        ],
        [
            "EV-06",
            f"docs/testing/{rel_ev}/TC-OOP9-05A..05D/*.png & TC-OOP9-06/*.png",
            "Ảnh chụp toàn bộ biên 0/14, ngoài dải -1/15 (cả mock lẫn đường thật Kong), chuỗi abc, mã lỗi PROBE_FAULT và các lệnh dev:mock.",
        ],
        [
            "EV-07",
            f"docs/testing/{rel_ev}/TC-OOP9-07A..07C/*.png, TC-OOP9-08A..08B/*.png & responsive-metrics.json",
            "Ảnh chụp chặn đầu vào form, mã đóng 1007/1008/4401/4403 không retry, trạng thái Chưa có mẫu mới >12s, lọc bản tin và đo responsive 1280/390/400px.",
        ],
        [
            "EV-08",
            f"docs/testing/{rel_ev}/summary.json, environment.json, provenance.json, SHA256SUMS.json",
            f"Tổng hợp chỉ số, thông số nền tảng và SHA-256 của {len(provenance['files'])} tệp mã nguồn PR #24 cùng {len(sha_sums)} tệp bằng chứng.",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=18, spacing_val=35)

    p_ev_note = replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ {len(sha_sums)} tệp bằng chứng (ảnh chụp PNG, log build, dấu vết WebSocket, JSON đo độ trễ và CSV) được lưu tại docs/testing/{rel_ev}/ "
        "và kiểm toàn vẹn bằng SHA256SUMS.json. Không chứa mật khẩu hoặc token thật. "
        "Dưới đây là 8 ảnh chụp tiêu biểu trích trực tiếp từ thư mục bằng chứng của đợt chạy (các ảnh còn lại xem trong thư mục chạy):",
    )

    # Embed 8 representative PNG screenshots right after p_ev_note
    figures = [
        (
            "TC-OOP9-01/01-kong-ws-connected.png",
            f"Hình 1. TC-OOP9-01 — Thẻ pH Ao 01 kết nối thành công qua Kong Gateway (:8000) và hiển thị 7.35 pH. Nguồn: docs/testing/{rel_ev}/TC-OOP9-01/01-kong-ws-connected.png (21/12/2026).",
            5_181_600,  # ~14.4 cm width
        ),
        (
            "TC-OOP9-02/02-ph-810-after-pond2-isolation.png",
            f"Hình 2. TC-OOP9-02 — Cập nhật 8.10 pH thời gian thực theo simulator.py và cô lập hoàn toàn bản tin Ao 02 (5.25 pH). Nguồn: docs/testing/{rel_ev}/TC-OOP9-02/02-ph-810-after-pond2-isolation.png (21/12/2026).",
            5_181_600,
        ),
        (
            "TC-OOP9-04/01-service-stopped-lost.png",
            f"Hình 3. TC-OOP9-04 — Phát hiện Mất kết nối sau 212 ms khi dừng svc-iot-device, ẩn số đo và dấu chỉ mức, hiển thị gợi ý tự kết nối lại. Nguồn: docs/testing/{rel_ev}/TC-OOP9-04/01-service-stopped-lost.png (21/12/2026).",
            5_181_600,
        ),
        (
            "TC-OOP9-04/02-auto-reconnected.png",
            f"Hình 4. TC-OOP9-04 — Tự động kết nối lại sau khi svc-iot-device khởi động lại và hiển thị 7.77 pH không cần tải lại trang. Nguồn: docs/testing/{rel_ev}/TC-OOP9-04/02-auto-reconnected.png (21/12/2026).",
            5_181_600,
        ),
        (
            "TC-OOP9-05D/01-probe-fault.png",
            f"Hình 5. TC-OOP9-05D — Ưu tiên hiển thị Lỗi đầu dò (Mã lỗi pH · PROBE_FAULT), ẩn 7.42 và giữ mốc Mẫu hợp lệ gần nhất (GMT+7). Nguồn: docs/testing/{rel_ev}/TC-OOP9-05D/01-probe-fault.png (21/12/2026).",
            5_181_600,
        ),
        (
            "TC-OOP9-07B/02-close-1008.png",
            f"Hình 6. TC-OOP9-07B — Xử lý mã đóng WebSocket 1008 hiển thị Không có quyền truy cập và dừng vòng lặp tự kết nối lại. Nguồn: docs/testing/{rel_ev}/TC-OOP9-07B/02-close-1008.png (21/12/2026).",
            5_181_600,
        ),
        (
            "TC-OOP9-07C/01-stale-after-12s.png",
            f"Hình 7. TC-OOP9-07C — Chuyển trạng thái Chưa có mẫu mới sau > 12 giây ngừng phát mẫu ở chế độ Kong thật, giữ Mẫu hợp lệ gần nhất. Nguồn: docs/testing/{rel_ev}/TC-OOP9-07C/01-stale-after-12s.png (21/12/2026).",
            5_181_600,
        ),
        (
            "TC-OOP9-08B/02-mobile-390x844.png",
            f"Hình 8. TC-OOP9-08B — Giao diện responsive di động 390×844 hiển thị rõ ràng, 0 px tràn ngang. Nguồn: docs/testing/{rel_ev}/TC-OOP9-08B/02-mobile-390x844.png (21/12/2026).",
            2_160_000,  # ~6.0 cm width for tall mobile screenshot
        ),
    ]

    ET.register_namespace("", REL_NS)
    rels_root = ET.fromstring(rels_xml_orig)
    existing_ids = [
        int(m.group(1))
        for r in rels_root.findall(f"{{{REL_NS}}}Relationship")
        if (m := re.match(r"rId(\d+)", r.get("Id", "")))
    ]
    next_rid = max(existing_ids, default=10) + 1
    media_entries: dict[str, bytes] = {}

    insert_idx = list(body).index(p_ev_note) + 1
    doc_pr_id = 100
    for fig_idx, (rel_img, caption, target_cx) in enumerate(figures, start=1):
        img_path = evidence_dir / rel_img
        if not img_path.exists():
            continue
        png_bytes = img_path.read_bytes()
        w_px, h_px = _png_dimensions(png_bytes)
        cy = int(target_cx * (h_px / w_px))
        media_name = f"media/oop22_fig{fig_idx:02d}.png"
        rel_id = f"rId{next_rid}"
        next_rid += 1
        doc_pr_id += 1

        media_entries[f"word/{media_name}"] = png_bytes
        rel_el = ET.SubElement(rels_root, f"{{{REL_NS}}}Relationship")
        rel_el.set("Id", rel_id)
        rel_el.set(
            "Type",
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
        )
        rel_el.set("Target", media_name)

        body.insert(insert_idx, _make_image_paragraph(rel_id, doc_pr_id, f"OOP22_Fig{fig_idx:02d}", target_cx, cy))
        insert_idx += 1
        body.insert(insert_idx, _make_caption_paragraph(caption))
        insert_idx += 1

    # Ensure png Default extension exists in [Content_Types].xml
    ET.register_namespace("", CT_NS)
    ct_root = ET.fromstring(ct_xml_orig)
    has_png_ct = any(
        d.get("Extension", "").lower() == "png" for d in ct_root.findall(f"{{{CT_NS}}}Default")
    )
    if not has_png_ct:
        d = ET.SubElement(ct_root, f"{{{CT_NS}}}Default")
        d.set("Extension", "png")
        d.set("ContentType", "image/png")

    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-22: (1) Kiểm thử độc lập bởi {tester} (khác người triển khai OOP-9 Tú Nguyễn Phúc Cẩm); "
        f"(2) Hoàn tất thực thi {total}/{total} bản ghi (TC-OOP9-01..08B, TC-OOP9-05B-KONG và Unit test readPh); "
        f"(3) Lưu đầy đủ mã kiểm thử Playwright POM + Unit test tại tests/sprint-1/oop-22/, workflow CI tại .github/workflows/oop09-verification.yml, "
        f"nhật ký CSV 27 cột + bằng chứng tại docs/testing/{rel_ev}/, báo cáo Word tại docs/testing/sprint-1/oop-22/REPORT.docx và đã cập nhật dòng OOP-22 trong tests/sprint-1/README.md; "
        "(4) Không sửa mã sản phẩm và không sửa trực tiếp docs/testing/test-results.csv chung. "
        "Phần còn mở: mở PR vào nhánh sprint-1 trên ThaiDevv/Aquacare-Test, chờ thành viên khác rà soát chéo trước khi merge; chạy lại sau khi PR #24 được merge và đồng bộ vào main.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: CSV: docs/testing/{rel_ev}/test-results.csv; Thư mục bằng chứng: docs/testing/{rel_ev}/; "
        "Mã kiểm thử: tests/sprint-1/oop-22/; Workflow CI: .github/workflows/oop09-verification.yml "
        "(chạy tự động build checks + unit test + Playwright mock/UI; chưa kích hoạt trên GitHub tại thời điểm lập báo cáo); "
        "Báo cáo Word: docs/testing/sprint-1/oop-22/REPORT.docx; Bug Jira: không phát sinh (0 FAILED); Review_Status trong CSV để trống chờ rà soát chéo.",
    )

    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"{decision_short}."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát"],
            [
                "Ý kiến / điều kiện còn mở",
                "Chờ thành viên khác rà soát chéo mã kiểm thử, CSV, bằng chứng và báo cáo trên PR vào nhánh sprint-1; không tự điền phê duyệt.",
            ],
        ],
    )

    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Đặc tả task OOP-22 ([Kiểm chứng][S1] Kiểm thử thẻ pH thời gian thực trên dashboard (OOP-9)); "
        f"(2) Bản triển khai PR #24 (https://github.com/ngnsusinn/aquacare-oosd/pull/24, commit {web_sha}) và backend nhánh sprint-1 (commit {backend_sha}); "
        "(3) contracts/openapi.yaml (/ws/v1/ponds/{pondId}/live) và web/README.md (mục 11 OOP-9); "
        "(4) SRS AquaCare: FR-MON-001 (TC-MON-01, TC-MON-02), NFR-PERF-001 (TC-NFR-01), COM-004, SW-003; "
        "(5) docs/testing/README.md và docs/testing/templates/TEST-REPORT-TEMPLATE.docx.",
    )

    for k, elem in p_by_prefix.items():
        if k.startswith("Hướng dẫn dùng mẫu:"):
            body.remove(elem)
            break

    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text:
            t_el.text = (
                t_el.text.replace("[Mã task]", "OOP-22 (OOP-9)")
                .replace("[Phiên bản]", version)
            )

    _register_namespaces_from_xml(hdr_xml_orig)
    hdr_root = ET.fromstring(hdr_xml_orig)
    for t_el in hdr_root.findall(".//w:t", NS):
        if t_el.text:
            t_el.text = (
                t_el.text.replace("[Mã task]", "OOP-22 (OOP-9)")
                .replace("[Phiên bản]", version)
            )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        for name, data in media_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))
        zout.writestr("word/header1.xml", _preserve_root_attrs(hdr_xml_orig, hdr_root))
        zout.writestr(
            "word/_rels/document.xml.rels",
            ET.tostring(rels_root, encoding="utf-8", xml_declaration=True),
        )
        zout.writestr(
            "[Content_Types].xml",
            ET.tostring(ct_root, encoding="utf-8", xml_declaration=True),
        )

    print(f"Đã tạo báo cáo Word đơn sắc (kèm {len(media_entries)} ảnh bằng chứng) tại: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo REPORT.docx đơn sắc cho OOP-22 từ mẫu chung.")
    parser.add_argument("--template", default="docs/testing/templates/TEST-REPORT-TEMPLATE.docx")
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--output", default="docs/testing/sprint-1/oop-22/REPORT.docx")
    parser.add_argument("--version", default="v1.0")
    args = parser.parse_args()
    build_report(Path(args.template), Path(args.evidence), Path(args.output), version=args.version)


if __name__ == "__main__":
    main()
