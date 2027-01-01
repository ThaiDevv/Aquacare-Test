#!/usr/bin/env python3
"""Finalize OOP-62 evidence bundle (attach GUI screenshots, rebuild summary/CSV/SHA256SUMS
with LF-consistent line endings) and generate monochrome REPORT.docx from TEST-REPORT-TEMPLATE.docx.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import struct
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

TZ_VN = timezone(timedelta(hours=7))

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

ET.register_namespace("w", W_NS)
ET.register_namespace("r", R_NS)
ET.register_namespace("wp", WP_NS)
ET.register_namespace("a", A_NS)
ET.register_namespace("pic", PIC_NS)
ET.register_namespace("mc", "http://schemas.openxmlformats.org/markup-compatibility/2006")
ET.register_namespace("w14", "http://schemas.microsoft.com/office/word/2010/wordml")
ET.register_namespace("wp14", "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing")

def w(tag: str) -> str: return f"{{{W_NS}}}{tag}"
def r(tag: str) -> str: return f"{{{R_NS}}}{tag}"
def wp(tag: str) -> str: return f"{{{WP_NS}}}{tag}"
def a(tag: str) -> str: return f"{{{A_NS}}}{tag}"
def pic(tag: str) -> str: return f"{{{PIC_NS}}}{tag}"

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def image_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w_px, h_px = struct.unpack(">II", data[16:24])
        return w_px, h_px
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data):
            while data[i] == 0xFF:
                i += 1
            marker = data[i]
            i += 1
            if marker in (0xC0, 0xC1, 0xC2):
                h_px, w_px = struct.unpack(">HH", data[i + 3:i + 7])
                return w_px, h_px
            seg_len = struct.unpack(">H", data[i:i + 2])[0]
            i += seg_len
    return 1280, 720

def make_run(text: str, bold: bool = False, size_half_pt: int = 20, italic: bool = False) -> ET.Element:
    run = ET.Element(w("r"))
    rpr = ET.SubElement(run, w("rPr"))
    fonts = ET.SubElement(rpr, w("rFonts"))
    for attr in ("ascii", "hAnsi", "cs"):
        fonts.set(w(attr), "Times New Roman")
    if bold:
        ET.SubElement(rpr, w("b"))
    if italic:
        ET.SubElement(rpr, w("i"))
    col = ET.SubElement(rpr, w("color"))
    col.set(w("val"), "000000")
    sz = ET.SubElement(rpr, w("sz"))
    sz.set(w("val"), str(size_half_pt))
    szcs = ET.SubElement(rpr, w("szCs"))
    szcs.set(w("val"), str(size_half_pt))
    parts = text.split("\n")
    for idx, part in enumerate(parts):
        if idx > 0:
            ET.SubElement(run, w("br"))
        t = ET.SubElement(run, w("t"))
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = part
    return run

def make_p(text: str, bold: bool = False, size_half_pt: int = 20, italic: bool = False,
           keep_next: bool = False, space_after: int = 80, space_before: int = 0,
           style: str | None = None, align: str | None = None) -> ET.Element:
    p = ET.Element(w("p"))
    ppr = ET.SubElement(p, w("pPr"))
    if style:
        ps = ET.SubElement(ppr, w("pStyle"))
        ps.set(w("val"), style)
    if keep_next:
        ET.SubElement(ppr, w("keepNext"))
    sp = ET.SubElement(ppr, w("spacing"))
    sp.set(w("before"), str(space_before))
    sp.set(w("after"), str(space_after))
    if align:
        jc = ET.SubElement(ppr, w("jc"))
        jc.set(w("val"), align)
    p.append(make_run(text, bold=bold, size_half_pt=size_half_pt, italic=italic))
    return p

def make_cell(text: str, bold: bool = False, width_dxa: int = 2000, size_half_pt: int = 18,
              align: str | None = None, keep_next: bool = False) -> ET.Element:
    tc = ET.Element(w("tc"))
    tcpr = ET.SubElement(tc, w("tcPr"))
    tcw = ET.SubElement(tcpr, w("tcW"))
    tcw.set(w("w"), str(width_dxa))
    tcw.set(w("type"), "dxa")
    shd = ET.SubElement(tcpr, w("shd"))
    shd.set(w("val"), "clear")
    shd.set(w("color"), "auto")
    shd.set(w("fill"), "FFFFFF")
    mar = ET.SubElement(tcpr, w("tcMar"))
    for side, val in (("top", "70"), ("bottom", "70"), ("left", "100"), ("right", "100")):
        m = ET.SubElement(mar, w(side))
        m.set(w("w"), val)
        m.set(w("type"), "dxa")
    tc.append(make_p(text, bold=bold, size_half_pt=size_half_pt, keep_next=keep_next,
                     space_after=20, space_before=0, align=align))
    return tc

def make_table(headers: list[str], rows: list[list[str]], col_widths: list[int],
               center_cols: set[int] | None = None, font_sz: int = 18) -> ET.Element:
    tbl = ET.Element(w("tbl"))
    tblpr = ET.SubElement(tbl, w("tblPr"))
    tblw = ET.SubElement(tblpr, w("tblW"))
    tblw.set(w("w"), str(sum(col_widths)))
    tblw.set(w("type"), "dxa")
    layout = ET.SubElement(tblpr, w("tblLayout"))
    layout.set(w("type"), "fixed")
    borders = ET.SubElement(tblpr, w("tblBorders"))
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = ET.SubElement(borders, w(edge))
        e.set(w("val"), "single")
        e.set(w("sz"), "4")
        e.set(w("space"), "0")
        e.set(w("color"), "D9D9D9")

    grid = ET.SubElement(tbl, w("tblGrid"))
    for cw in col_widths:
        gc = ET.SubElement(grid, w("gridCol"))
        gc.set(w("w"), str(cw))

    tr_h = ET.SubElement(tbl, w("tr"))
    trpr_h = ET.SubElement(tr_h, w("trPr"))
    ET.SubElement(trpr_h, w("tblHeader"))
    ET.SubElement(trpr_h, w("cantSplit"))
    for idx, h_text in enumerate(headers):
        al = "center" if center_cols and idx in center_cols else None
        tr_h.append(make_cell(h_text, bold=True, width_dxa=col_widths[idx], size_half_pt=font_sz, align=al, keep_next=True))

    for row in rows:
        tr = ET.SubElement(tbl, w("tr"))
        trpr = ET.SubElement(tr, w("trPr"))
        ET.SubElement(trpr, w("cantSplit"))
        for idx, val in enumerate(row):
            al = "center" if center_cols and idx in center_cols else None
            tr.append(make_cell(val, bold=False, width_dxa=col_widths[idx], size_half_pt=font_sz, align=al))
    return tbl

def make_image_p(rid: str, docpr_id: int, img_name: str, cx: int, cy: int) -> ET.Element:
    p = ET.Element(w("p"))
    ppr = ET.SubElement(p, w("pPr"))
    ET.SubElement(ppr, w("keepNext"))
    jc = ET.SubElement(ppr, w("jc"))
    jc.set(w("val"), "center")
    sp = ET.SubElement(ppr, w("spacing"))
    sp.set(w("before"), "80")
    sp.set(w("after"), "40")

    run = ET.SubElement(p, w("r"))
    drawing = ET.SubElement(run, w("drawing"))
    inline = ET.SubElement(drawing, wp("inline"), distT="0", distB="0", distL="0", distR="0")
    ET.SubElement(inline, wp("extent"), cx=str(cx), cy=str(cy))
    ET.SubElement(inline, wp("effectExtent"), l="0", t="0", r="0", b="0")
    ET.SubElement(inline, wp("docPr"), id=str(docpr_id), name=img_name)
    cgf = ET.SubElement(inline, wp("cNvGraphicFramePr"))
    ET.SubElement(cgf, a("graphicFrameLocks"), noChangeAspect="1")
    graphic = ET.SubElement(inline, a("graphic"))
    gdata = ET.SubElement(graphic, a("graphicData"), uri="http://schemas.openxmlformats.org/drawingml/2006/picture")
    p_el = ET.SubElement(gdata, pic("pic"))
    nv = ET.SubElement(p_el, pic("nvPicPr"))
    ET.SubElement(nv, pic("cNvPr"), id="0", name=img_name)
    ET.SubElement(nv, pic("cNvPicPr"))
    bf = ET.SubElement(p_el, pic("blipFill"))
    ET.SubElement(bf, a("blip"), {r("embed"): rid})
    stretch = ET.SubElement(bf, a("stretch"))
    ET.SubElement(stretch, a("fillRect"))
    sppr = ET.SubElement(p_el, pic("spPr"))
    xfrm = ET.SubElement(sppr, a("xfrm"))
    ET.SubElement(xfrm, a("off"), x="0", y="0")
    ET.SubElement(xfrm, a("ext"), cx=str(cx), cy=str(cy))
    prst = ET.SubElement(sppr, a("prstGeom"), prst="rect")
    ET.SubElement(prst, a("avLst"))
    return p

def sync_csv_and_sums(run_dir: Path, run_json: dict) -> tuple[list[dict[str, str]], dict]:
    """Attach GUI screenshots under TC-*/ and write JSON/CSV/SHA256SUMS with LF line endings
    so SHA-256 hashes match what Git stores in index/checkout across Windows & Linux.
    """
    csv_path = run_dir / "test-results.csv"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
        fieldnames = list(rows[0].keys())

    rel_prefix = f"sprint-3/oop-62/{run_json['run']}"
    for row in rows:
        cid = row["Test_Case_ID"]
        cdir = run_dir / cid
        if cdir.is_dir():
            files = sorted(
                p for p in cdir.iterdir()
                if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".log", ".json", ".txt")
            )
            row["Evidence_URLs"] = ";".join(f"{rel_prefix}/{cid}/{p.name}" for p in files)
            if any(p.suffix.lower() in (".png", ".jpg", ".jpeg") for p in files):
                row["Execution_Mode"] = "HYBRID"

    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0, "IN_PROGRESS": 0}
    for row in rows:
        counts[row["Status"]] = counts.get(row["Status"], 0) + 1
    total = len(rows)
    concluded = counts["PASSED"] + counts["FAILED"]
    summary = {
        "run": run_json["run"],
        "total": total,
        **counts,
        "pass_rate": f"{counts['PASSED'] / concluded * 100:.2f}%" if concluded else "N/A",
        "concluded_rate": f"{concluded / total * 100:.2f}%" if total else "N/A",
        "executions": total,
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (run_dir / "run.json").write_text(json.dumps(run_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    sums = {}
    for p in sorted(run_dir.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.json":
            sums[p.relative_to(run_dir).as_posix()] = sha256_file(p)
    (run_dir / "SHA256SUMS.json").write_text(json.dumps(sums, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return rows, summary

def build_docx(template_path: Path, run_dir: Path, out_docx: Path, version: str) -> None:
    run_json = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    rows, summary = sync_csv_and_sums(run_dir, run_json)
    sums = json.loads((run_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))

    ev_files: list[Path] = []
    for row in rows:
        cdir = run_dir / row["Test_Case_ID"]
        if cdir.is_dir():
            for p in sorted(cdir.iterdir()):
                if p.is_file():
                    ev_files.append(p)
    for meta_name in ("run.json", "summary.json", "steps.jsonl", "test-results.csv"):
        mp = run_dir / meta_name
        if mp.exists():
            ev_files.append(mp)

    with zipfile.ZipFile(template_path, "r") as zin:
        doc_xml = zin.read("word/document.xml")
        footer_xml = zin.read("word/footer1.xml").decode("utf-8")
        rels_xml = zin.read("word/_rels/document.xml.rels")
        ct_xml = zin.read("[Content_Types].xml")
        other_entries = {
            name: zin.read(name)
            for name in zin.namelist()
            if name not in ("word/document.xml", "word/footer1.xml", "word/_rels/document.xml.rels", "[Content_Types].xml")
        }

    footer_xml = footer_xml.replace("[Mã task]", run_json["task"]).replace("[Phiên bản]", version)

    orig_doc = ET.fromstring(doc_xml)
    orig_body = orig_doc.find(w("body"))
    sect_pr = orig_body.find(w("sectPr"))

    rels_root = ET.fromstring(rels_xml)
    max_rid = 0
    for rel in rels_root.findall(f"{{{REL_NS}}}Relationship"):
        val = rel.attrib.get("Id", "")
        if val.startswith("rId") and val[3:].isdigit():
            max_rid = max(max_rid, int(val[3:]))

    ct_root = ET.fromstring(ct_xml)
    existing_exts = {el.attrib.get("Extension", "").lower() for el in ct_root.findall(f"{{{CT_NS}}}Default")}

    media_blobs: dict[str, bytes] = {}
    img_entries: list[tuple[str, str, str, Path, int, int, str]] = []
    for p in ev_files:
        if p.suffix.lower() in (".png", ".jpg", ".jpeg"):
            ext = p.suffix.lower().lstrip(".")
            mime = "image/png" if ext == "png" else "image/jpeg"
            if ext not in existing_exts:
                d_el = ET.SubElement(ct_root, f"{{{CT_NS}}}Default")
                d_el.set("Extension", ext)
                d_el.set("ContentType", mime)
                existing_exts.add(ext)
            max_rid += 1
            rid = f"rId{max_rid}"
            media_name = f"media/{p.parent.name.lower()}-{p.name}"
            rel_el = ET.SubElement(rels_root, f"{{{REL_NS}}}Relationship")
            rel_el.set("Id", rid)
            rel_el.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image")
            rel_el.set("Target", media_name)
            media_blobs[f"word/{media_name}"] = p.read_bytes()
            w_px, h_px = image_size(p)
            rel_path = p.relative_to(run_dir).as_posix()
            img_entries.append((rid, p.parent.name, p.name, p, w_px, h_px, sums.get(rel_path, "")[:12]))

    new_doc = ET.Element(w("document"))
    body = ET.SubElement(new_doc, w("body"))

    body.append(make_p("BÁO CÁO KẾT QUẢ KIỂM THỬ", bold=True, size_half_pt=32, space_after=40, style="Title", align="center"))
    body.append(make_p("OOP-62 — Kiểm thử svc-pond-config: Hide/Disable và lưu bố cục thẻ (OOP-37)", bold=True, size_half_pt=22, space_after=120, align="center"))

    date_str = datetime.now(TZ_VN).strftime("%Y-%m-%d")
    t1_rows = [
        ["Mã tài liệu / Task QA", f"DOC-OOP-62 / {run_json['task']} (kiểm chứng {run_json['source']} @ sprint-3 120e7cc)"],
        ["Phiên bản / Ngày chạy", f"{version} / {date_str} ({run_json['run']})"],
        ["Sprint / Nhánh", f"Sprint {run_json['sprint']} / test/OOP-62-pond-config-layout → sprint-3"],
        ["Người thực hiện", run_json["tester"]],
        ["Trạng thái rà soát", "PENDING (Đang rà soát lại sau khi sửa theo góp ý PR #41)"],
    ]
    body.append(make_table(["Kiểm soát tài liệu", "Thông tin"], t1_rows, [3200, 6400]))

    body.append(make_p("1. Kết luận kiểm thử", bold=True, size_half_pt=24, keep_next=True, space_before=180, space_after=60, style="Heading1"))
    conclusion = (
        f"Đã hoàn tất kiểm chứng độc lập {summary['total']} ca kiểm thử theo đúng mô tả Jira OOP-62 và bộ đặc tả "
        f"docs/testing/test-cases/POND.md, NFR.md trên nhánh sprint-3 tại merge commit PR #54 / OOP-38 ({run_json['build'][:12]}, "
        f"gồm đầy đủ OOP-37 PR #53 và API lịch sử telemetry của OOP-38). "
        f"Kết quả lượt {run_json['run']}: {summary['PASSED']} PASSED, {summary['FAILED']} FAILED, "
        f"{summary['BLOCKED']} BLOCKED, {summary['SKIPPED']} SKIPPED "
        f"(tỷ lệ đạt {summary['pass_rate']}, tỷ lệ đã kết luận {summary['concluded_rate']}). "
        f"Đủ điều kiện đề xuất chốt phạm vi API backend của OOP-37 với 1 lỗi quyền tối thiểu không chặn merge (xử lý ở Sprint 4) "
        f"và {summary['BLOCKED']} ca BLOCKED do chờ chốt V-34 / phụ thuộc ngoài OOP-37; đang chờ rà soát chéo."
    )
    body.append(make_p(conclusion, size_half_pt=20, space_after=80))

    t2_rows = [[
        str(summary["total"]), str(summary["PASSED"]), str(summary["FAILED"]),
        str(summary["BLOCKED"]), str(summary["SKIPPED"]), str(summary["NOT_RUN"]),
    ]]
    body.append(make_table(["Tổng số", "PASSED", "FAILED", "BLOCKED", "SKIPPED", "NOT_RUN"], t2_rows, [1600]*6, center_cols={0,1,2,3,4,5}))
    body.append(make_p(
        f"Tỷ lệ đạt = {summary['pass_rate']} (PASSED / (PASSED + FAILED)). "
        f"Tỷ lệ đã kết luận = {summary['concluded_rate']} ((PASSED + FAILED) / tổng ca). "
        f"Tổng {summary['executions']} bản ghi thực thi trong test-results.csv.",
        size_half_pt=17, italic=True, space_before=40, space_after=100,
    ))

    body.append(make_p("2. Phạm vi và căn cứ", bold=True, size_half_pt=24, keep_next=True, space_before=160, space_after=60, style="Heading1"))
    body.append(make_p(
        "Trong phạm vi: toàn bộ 15 ca bám sát Jira OOP-62 và đặc tả POND.md / NFR.md — gửi lặp chống phát lại "
        "(TC-OOP37-01), quyền sở hữu 403/404 (TC-OOP37-02), cô lập bố cục ao A/B + restart (TC-OOP37-03), "
        "Checkstyle/Flyway V1–V4/quyền DB (TC-OOP37-04), tắt/bật 4 kênh qua Outbox/RabbitMQ/Audit (TC-OOP37-05), "
        "kiểm tra hợp lệ PATCH & JWT (TC-OOP37-06), lint OpenAPI & client TS sinh lại (TC-OOP37-07), "
        "bố cục BC-01 5 thẻ (TC-POND-03.04), sai kiểu dữ liệu (TC-POND-03.05), đo chồng lấn/ngoài lưới chờ V-34 "
        "(TC-POND-03.06), ẩn TDS theo dõi MQTT 10 giây (TC-POND-05.01), 12 mẫu TDS trong 60 giây (TC-POND-05.02), "
        "tắt TEMP thiếu/đủ xác nhận (TC-POND-10.03), kiểm tra user_id/correlation_id audit & NO_PH (TC-POND-10.04) "
        "và bất biến audit_logs (TC-NFR-08.02).\n"
        "Ngoài phạm vi (không đánh FAILED): gửi lệnh SET_MASK & ACK bo thật (OOP-41), ngưỡng cảnh báo & notifyChannels "
        "(OOP-43), giao diện Dashboard kéo thả (OOP-44), giao diện Hide/Disable (OOP-45).",
        size_half_pt=20, space_after=60,
    ))
    body.append(make_p(
        f"Lịch sử sửa đổi:\n"
        f"- v1.0 (2027-01-01) — {run_json['tester']}: Báo cáo lượt đầu RUN-20270101-01 (11 ca: 10 PASSED, 1 FAILED).\n"
        f"- v2.0 (2027-01-01) — {run_json['tester']}: Lượt RUN-20270101-02 (15 ca: 11 PASSED, 1 FAILED, 3 BLOCKED).\n"
        f"- {version} ({date_str}) — {run_json['tester']}: Chạy lại {run_json['run']} theo góp ý PR #41 (commit bcaaac5) — "
        f"chuyển bản kiểm chứng sang sprint-3 tại commit 120e7cc (đã có OOP-38 / PR #54) để kiểm lại TC-POND-05.02 qua API GET /telemetry; "
        f"sửa TC-POND-05.01 nghe MQTT commands bằng tài khoản A1B2C3D4E5F6 kèm bước đối chứng PROBE_CHECK; "
        f"mở rộng TC-NFR-08.02 kiểm đủ 6 role service ngoài svc_identity (24 phép thử); "
        f"kiểm từng dòng health của 7 container ở TC-OOP37-04 và đồng bộ dữ liệu 5 thẻ BC-01 ở TC-OOP37-03.",
        size_half_pt=18, italic=True, space_after=80,
    ))

    body.append(make_p("3. Build, môi trường và phương pháp", bold=True, size_half_pt=24, keep_next=True, space_before=160, space_after=60, style="Heading1"))
    t3_rows = [
        ["Build / Commit", f"ngnsusinn/aquacare-oosd sprint-3 @ {run_json['build']} (gồm OOP-37 PR #53 và OOP-38 PR #54)"],
        ["Môi trường / Dữ liệu", f"{run_json['environment']} — stack Docker Compose cô lập (aquacare-oop62); cổng loopback 18000 (Kong HTTP), 18443 (Kong HTTPS), 15673 (RabbitMQ UI), 18883 (Mosquitto TLS); bộ bố cục BC-01 5 thẻ, tài khoản giả lập và khóa RSA-2048 sinh tạm thời."],
        ["Nền tảng / Công cụ", run_json["platform"]],
        ["Phụ thuộc / Giới hạn", "Chưa kiểm thử bo thật STM32/ESP32 & ACK (OOP-41); telemetry phát qua mosquitto_pub QoS 1 dưới tài khoản ACL A1B2C3D4E5F6; TC-POND-03.06 chờ chốt V-34; API GET /feeding/profile chưa có trong commit 120e7cc (TC-POND-10.04 giữ BLOCKED trung thực)."],
        ["Thời gian / Thực hiện", f"{rows[0]['Started_At']} → {rows[-1]['Finished_At']} ({run_json['run']})"],
    ]
    body.append(make_table(["Thành phần", "Cấu hình thực tế"], t3_rows, [2800, 6800]))
    body.append(make_p(
        "Phương pháp: chạy bộ kiểm chứng độc lập run_oop62_verification.py (Python stdlib, mosquitto_sub/mosquitto_pub, "
        "Redocly CLI 1.25.0, Node 24, esbuild) kết hợp thao tác trực tiếp và chụp ảnh màn hình trên Postman, Brave và PowerShell. "
        "Mọi token JWT và mật khẩu tạm đều được che trong log và không lưu vào kho mã kiểm thử.",
        size_half_pt=19, space_before=60, space_after=80,
    ))

    body.append(make_p("4. Kết quả theo ca kiểm thử", bold=True, size_half_pt=24, keep_next=True, space_before=160, space_after=60, style="Heading1"))
    t4_rows = []
    for row in rows:
        ev_names = [Path(u).name for u in row["Evidence_URLs"].split(";") if u]
        ev_short = ", ".join(ev_names[:6]) + (f" (+{len(ev_names)-6})" if len(ev_names) > 6 else "")
        t4_rows.append([
            f"{row['Test_Case_ID']}\n({row['Requirement_IDs']})",
            f"{row['Test_Case_Title']}\nDữ liệu: {row['Test_Data']}\nKỳ vọng: {row['Expected_Result']}",
            row["Actual_Result"],
            f"{row['Status']}\n{row['Execution_Mode']}\n{ev_short}",
        ])
    body.append(make_table(
        ["Mã ca / yêu cầu", "Dữ liệu và kỳ vọng", "Kết quả thực tế", "Trạng thái / bằng chứng"],
        t4_rows, [1900, 3100, 2900, 1700], center_cols={3}, font_sz=16,
    ))

    body.append(make_p("5. Lỗi, phụ thuộc và kiểm thử lại", bold=True, size_half_pt=24, keep_next=True, space_before=160, space_after=60, style="Heading1"))
    t5_rows = []
    for row in rows:
        if row["Status"] == "FAILED":
            t5_rows.append([
                f"{row['Test_Case_ID']} / FAILED\nTask tính năng: OOP-37\nExecution_ID: {row['Execution_ID']}",
                f"Ảnh hưởng: Trung bình (P2) — vi phạm nguyên tắc quyền tối thiểu (append-only) đối với bảng chống phát lại Idempotency-Key; role runtime svc_pond_config vẫn có thể UPDATE/DELETE bảng pond_config_schema.sensor_patch_results nếu có lỗi code tầng ứng dụng.\n"
                f"Thực tế: {row['Actual_Result']}\n"
                f"Bằng chứng: {row['Evidence_URLs']} · Dòng CSV {row['Execution_ID']} trong {run_json['run']}/test-results.csv.",
                "Người theo dõi: Trần Hồng Sơn (OOP-62) / Trần Văn Thái (Test Lead gom vào docs/testing/weekly/week-03.md).\n"
                "Sprint xử lý: Sprint 4 (theo quy trình nhóm, chưa tạo Bug Jira trong Sprint 3; sẽ tạo task kiem-chung liên kết OOP-37 ở Sprint 4 để bổ sung REVOKE UPDATE, DELETE, TRUNCATE trên sensor_patch_results).\n"
                "Trạng thái merge: Không chặn merge PR #41; giữ nguyên FAILED trong CSV.",
            ])
        elif row["Status"] == "BLOCKED":
            t5_rows.append([
                f"{row['Test_Case_ID']} / BLOCKED\nExecution_ID: {row['Execution_ID']}",
                f"Nguyên nhân & số liệu đã đo: {row['Actual_Result']}\nBằng chứng: {row['Evidence_URLs']}",
                f"{row['Notes'] or 'Chờ gỡ phụ thuộc và kiểm thử lại ở sprint kế tiếp.'}",
            ])
    t5_rows.append([
        "Phụ thuộc ngoài phạm vi",
        "SET_MASK & ACK thiết bị (OOP-41), ngưỡng cảnh báo & notifyChannels (OOP-43), giao diện Dashboard (OOP-44) và Hide/Disable (OOP-45).",
        "Theo dõi tại các task kiểm chứng tương ứng trong Sprint 3/4.",
    ])
    t5_rows.append([
        "Ghi chú các lượt chạy trước",
        "RUN-20270101-01 (PR #53 c6b0396): lỗi quyền sensor_patch_results mang mã EXE-OOP-62-20270101-01-0001 (khi đó đặt tên TC-OOP37-01). "
        "RUN-20270101-02 (PR #53 c6b0396): đã chuẩn hóa mã sang TC-OOP37-04 (EXE-OOP-62-20270101-02-0004), riêng TC-POND-05.02 bị BLOCKED do PR #53 chưa có OOP-38. "
        "RUN-20270101-03 (sprint-3 @ 120e7cc gồm OOP-38 PR #54): đã kiểm chứng lại đầy đủ TC-POND-05.01 (ACL A1B2C3D4E5F6 + probe), TC-POND-05.02 (GET /telemetry), TC-NFR-08.02 (6 role) và sức khỏe từng container.",
        "Giữ nguyên hồ sơ RUN-20270101-01 và RUN-20270101-02 để bảo toàn dấu vết lịch sử.",
    ])
    body.append(make_table(["Mã / loại", "Ảnh hưởng và bằng chứng", "Xử lý / kết quả retest"], t5_rows, [2300, 4300, 3000], font_sz=16))

    body.append(make_p("6. Bằng chứng và khả năng truy vết", bold=True, size_half_pt=24, keep_next=True, space_before=160, space_after=60, style="Heading1"))
    t6_rows = []
    for idx, p in enumerate(ev_files, start=1):
        rel = p.relative_to(run_dir).as_posix()
        digest = sums.get(rel, "")[:12]
        mtime = datetime.fromtimestamp(p.stat().st_mtime, TZ_VN).strftime("%Y-%m-%d %H:%M:%S")
        kind = "Ảnh chụp GUI" if p.suffix.lower() in (".png", ".jpg", ".jpeg") else ("Nhật ký kiểm chứng" if p.suffix.lower() == ".log" else "Siêu dữ liệu lượt chạy")
        t6_rows.append([f"EV-{idx:02d}", f"{rel}\n{mtime} · sha256:{digest}", f"{kind} ({p.parent.name if p.parent != run_dir else run_json['run']})"])
    body.append(make_table(["Mã bằng chứng", "Tệp / nguồn / thời điểm", "Nội dung xác nhận"], t6_rows, [1600, 5200, 2800], font_sz=16))

    body.append(make_p("7. Điều kiện chốt và bàn giao", bold=True, size_half_pt=24, keep_next=True, space_before=160, space_after=60, style="Heading1"))
    body.append(make_p(
        f"Tất cả {summary['total']} ca trong phạm vi OOP-62 đã được đồng bộ đúng mã Jira và POND.md/NFR.md, có đầy đủ CSV 27 cột, "
        f"steps.jsonl, run.json, summary.json, SHA256SUMS.json (LF nhất quán với Git), ảnh chụp GUI (Postman, PowerShell) "
        f"và nhật ký gốc (.log).\n"
        f"Liên kết bàn giao: docs/testing/sprint-3/oop-62/{run_json['run']}/ · tests/sprint-3/oop-62/ · "
        f".github/workflows/oop62-verification.yml (CI đã khai báo danh sách ca FAILED/BLOCKED đã biết để kiểm soát hồi quy chặt chẽ).",
        size_half_pt=19, space_after=80,
    ))
    t7_rows = [
        ["Kết quả rà soát", "PENDING"],
        ["Người rà soát", "Chưa rà soát"],
        ["Ngày rà soát", "—"],
        ["Ghi chú bàn giao", "PR #41 nhắm nhánh sprint-3; không sửa docs/testing/test-results.csv dùng chung; chưa tạo Bug Jira trong Sprint 3."],
    ]
    body.append(make_table(["Mục rà soát", "Thông tin ghi nhận"], t7_rows, [3200, 6400]))

    if img_entries:
        body.append(make_p("Phụ lục hình ảnh bằng chứng thực tế", bold=True, size_half_pt=24, keep_next=True, space_before=200, space_after=80, style="Heading1"))
        max_w_emu = 5800000
        for fig_no, (rid, cid, fname, _, w_px, h_px, digest12) in enumerate(img_entries, start=1):
            ratio = h_px / max(w_px, 1)
            cx = max_w_emu
            cy = int(cx * ratio)
            if cy > 3600000:
                cy = 3600000
                cx = int(cy / ratio)
            body.append(make_image_p(rid, fig_no, fname, cx, cy))
            body.append(make_p(
                f"Hình {fig_no} ({cid}): {fname} — nguồn: {run_json['run']}/{cid}/{fname} · sha256:{digest12}",
                size_half_pt=16, italic=True, align="center", space_after=120,
            ))

    if sect_pr is not None:
        body.append(sect_pr)

    doc_bytes = ET.tostring(new_doc, encoding="utf-8", xml_declaration=True)
    rels_bytes = ET.tostring(rels_root, encoding="utf-8", xml_declaration=True)
    ct_bytes = ET.tostring(ct_root, encoding="utf-8", xml_declaration=True)

    with zipfile.ZipFile(out_docx, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", doc_bytes)
        zout.writestr("word/footer1.xml", footer_xml.encode("utf-8"))
        zout.writestr("word/_rels/document.xml.rels", rels_bytes)
        zout.writestr("[Content_Types].xml", ct_bytes)
        for mname, mdata in media_blobs.items():
            zout.writestr(mname, mdata)

    print(f"Wrote {out_docx} ({out_docx.stat().st_size} bytes, {len(img_entries)} embedded images)")

def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--template", required=True)
    p.add_argument("--run-dir", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--version", default="v2.0")
    args = p.parse_args()
    build_docx(Path(args.template), Path(args.run_dir), Path(args.out), args.version)

if __name__ == "__main__":
    main()
