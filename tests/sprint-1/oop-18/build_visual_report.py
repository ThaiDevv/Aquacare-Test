"""Sinh REPORT.docx đơn sắc cho OOP-18 từ thư mục RUN-* có steps.jsonl và ảnh PNG.

Tái sử dụng helper từ build_report.py (chỉ thư viện chuẩn Python), nhúng toàn bộ ảnh .png trong TC-*/
vào word/media/ kèm chú thích đơn sắc và liệt kê đủ EV-01..EV-NN tại Bảng 6.
"""

from __future__ import annotations

import argparse
import csv
import json
import struct
import sys
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_report import (  # noqa: E402
    NS,
    W_NS,
    _add_keep_next,
    _populate_table,
    _preserve_root_attrs,
    _register_namespaces_from_xml,
    _set_paragraph_text,
)

R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

MAX_IMG_CX = 5760000  # ~6.3 in
MAX_IMG_CY = 3850000  # ~4.2 in


def _png_size(data: bytes) -> tuple[int, int]:
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError("Invalid PNG header")
    w, h = struct.unpack(">II", data[16:24])
    return max(w, 1), max(h, 1)


def _scaled_emu(px_w: int, px_h: int) -> tuple[int, int]:
    # 96 dpi baseline; clamp inside page content bounds preserving aspect ratio
    cx = px_w * 9525
    cy = px_h * 9525
    scale = min(1.0, MAX_IMG_CX / cx, MAX_IMG_CY / cy)
    if cx < MAX_IMG_CX and cy < MAX_IMG_CY:
        scale = min(MAX_IMG_CX / cx, MAX_IMG_CY / cy, 1.5)
    return int(round(cx * scale)), int(round(cy * scale))


def _make_caption_p(text: str, bold: bool = False, keep_next: bool = False) -> ET.Element:
    p = ET.Element(f"{{{W_NS}}}p")
    ppr = ET.SubElement(p, f"{{{W_NS}}}pPr")
    sp = ET.SubElement(ppr, f"{{{W_NS}}}spacing")
    sp.set(f"{{{W_NS}}}before", "100" if bold else "40")
    sp.set(f"{{{W_NS}}}after", "40")
    if keep_next:
        ET.SubElement(ppr, f"{{{W_NS}}}keepNext")
    r = ET.SubElement(p, f"{{{W_NS}}}r")
    rpr = ET.SubElement(r, f"{{{W_NS}}}rPr")
    rfonts = ET.SubElement(rpr, f"{{{W_NS}}}rFonts")
    for attr in ("ascii", "hAnsi", "cs"):
        rfonts.set(f"{{{W_NS}}}{attr}", "Times New Roman")
    if bold:
        ET.SubElement(rpr, f"{{{W_NS}}}b")
    color = ET.SubElement(rpr, f"{{{W_NS}}}color")
    color.set(f"{{{W_NS}}}val", "000000")
    sz = ET.SubElement(rpr, f"{{{W_NS}}}sz")
    sz.set(f"{{{W_NS}}}val", "20" if bold else "18")
    t = ET.SubElement(r, f"{{{W_NS}}}t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    return p


def _make_image_p(rid: str, doc_pr_id: int, name: str, cx: int, cy: int) -> ET.Element:
    xml = (
        f'<w:p xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
        '<w:pPr><w:jc w:val="center"/><w:spacing w:before="20" w:after="100"/></w:pPr>'
        '<w:r><w:drawing>'
        '<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{doc_pr_id}" name="{name}"/>'
        '<wp:cNvGraphicFramePr>'
        '<a:graphicFrameLocks noChangeAspect="1"/>'
        '</wp:cNvGraphicFramePr>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic>'
        '<pic:nvPicPr>'
        f'<pic:cNvPr id="{doc_pr_id}" name="{name}"/>'
        '<pic:cNvPicPr/>'
        '</pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        '<pic:spPr>'
        f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        '</pic:spPr>'
        '</pic:pic>'
        '</a:graphicData></a:graphic>'
        '</wp:inline></w:drawing></w:r></w:p>'
    )
    return ET.fromstring(xml)


def _ensure_png_content_type(ct_xml: bytes) -> bytes:
    text = ct_xml.decode("utf-8")
    if 'Extension="png"' in text or "Extension='png'" in text:
        return ct_xml
    ET.register_namespace("", CT_NS)
    root = ET.fromstring(ct_xml)
    el = ET.Element(f"{{{CT_NS}}}Default")
    el.set("Extension", "png")
    el.set("ContentType", "image/png")
    root.insert(0, el)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _add_image_rels(rels_xml: bytes, additions: list[tuple[str, str]]) -> bytes:
    ET.register_namespace("", REL_NS)
    root = ET.fromstring(rels_xml)
    for rid, target in additions:
        rel = ET.SubElement(root, f"{{{REL_NS}}}Relationship")
        rel.set("Id", rid)
        rel.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image")
        rel.set("Target", target)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _replace_by_prefix(paragraphs: list[ET.Element], prefix: str, new_text: str) -> None:
    for p in paragraphs:
        txt = "".join(p.itertext()).strip()
        if txt.startswith(prefix):
            _set_paragraph_text(p, new_text)
            return


def build_visual_report(
    template_path: Path,
    evidence_dir: Path,
    out_path: Path,
    version: str = "v2.0",
) -> None:
    run_meta: dict[str, Any] = json.loads((evidence_dir / "run.json").read_text(encoding="utf-8"))
    summary: dict[str, Any] = json.loads((evidence_dir / "summary.json").read_text(encoding="utf-8"))
    sha_sums: dict[str, str] = json.loads((evidence_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))

    with (evidence_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))

    step_events: list[dict[str, Any]] = [
        json.loads(line)
        for line in (evidence_dir / "steps.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    step_desc: dict[str, str] = {}
    for ev in step_events:
        if ev.get("event") == "step":
            for fobj in ev.get("files", []):
                step_desc[fobj["path"]] = f"{ev['case']}: {ev['do']} -> {ev['actual']}"

    run_id = run_meta["run"]
    sha = run_meta["build"]
    sha_short = sha[:12]
    tester = run_meta["tester"]
    sprint_num = str(run_meta["sprint"])
    rel_ev = f"sprint-{sprint_num}/{run_meta['task'].lower()}/{run_id}"

    total = summary["total"]
    passed = summary["PASSED"]
    failed = summary["FAILED"]
    blocked = summary["BLOCKED"]
    skipped = summary["SKIPPED"]
    not_run = summary["NOT_RUN"]
    pass_rate = summary["pass_rate"]
    concluded_rate = summary["concluded_rate"]
    all_passed = failed == 0 and blocked == 0 and skipped == 0 and not_run == 0 and passed == total
    decision_short = (
        f"Đề xuất đủ điều kiện chốt phạm vi {run_meta['source']} (chờ rà soát chéo trên PR vào nhánh sprint-{sprint_num})"
        if all_passed
        else f"Chưa đủ điều kiện chốt — còn {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED cần xử lý"
    )

    started_times = sorted(r["Started_At"] for r in csv_rows if r.get("Started_At"))
    finished_times = sorted(r["Finished_At"] for r in csv_rows if r.get("Finished_At"))
    span = f"{started_times[0]} → {finished_times[-1]}" if started_times and finished_times else run_meta["created_at"]

    with zipfile.ZipFile(template_path, "r") as zin:
        doc_xml_orig = zin.read("word/document.xml")
        ftr_xml_orig = zin.read("word/footer1.xml")
        rels_xml_orig = zin.read("word/_rels/document.xml.rels")
        ct_xml_orig = zin.read("[Content_Types].xml")
        other_entries = {
            name: zin.read(name)
            for name in zin.namelist()
            if name not in ("word/document.xml", "word/footer1.xml", "word/_rels/document.xml.rels", "[Content_Types].xml")
        }

    _register_namespaces_from_xml(doc_xml_orig)
    ET.register_namespace("r", R_NS)
    ET.register_namespace("wp", WP_NS)
    ET.register_namespace("a", A_NS)
    ET.register_namespace("pic", PIC_NS)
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
        f"{run_meta['title']} — {run_meta['task']} / {run_meta['source']}",
    )

    # Table 1: Kiểm soát tài liệu
    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", f"{run_meta['task']} (kiểm chứng {run_meta['source']}, bổ sung ảnh chụp màn hình và steps.jsonl)"],
            ["Phiên bản / ngày lập", f"{version} — {run_meta['created_at'][:10]}"],
            ["Đợt chạy / sprint", f"{run_id} — Sprint {sprint_num}"],
            ["Người lập / thực hiện", f"{tester} (độc lập tác giả {run_meta['source']} Trần Duy Tân, không phải Nguyễn Phúc Cẩm Tú)"],
            ["Người rà soát / trạng thái", "Chưa rà soát — PENDING"],
        ],
    )

    # Table 2: Tổng hợp số liệu
    _populate_table(
        tables[1],
        [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]],
    )

    _replace_by_prefix(
        paragraphs,
        "[Tóm tắt 2–4 câu",
        f"Đợt chạy {run_id} thực hiện kiểm chứng lại {run_meta['source']} kèm ảnh chụp màn hình và nhật ký từng bước (steps.jsonl) "
        f"trên commit {sha_short} (PR #15 của ngnsusinn/aquacare-oosd). Kết quả đạt {passed}/{total} PASSED (tỷ lệ đạt {pass_rate}, tỷ lệ kết luận {concluded_rate}), "
        f"{failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED, {not_run} NOT_RUN. {decision_short}.",
    )
    _replace_by_prefix(
        paragraphs,
        "[Liệt kê trong phạm vi",
        "Trong phạm vi OOP-4: POM cha Maven multi-module (services/pom.xml), svc-common, 5 dịch vụ Java (8081/8082/8083/8086/8087), Checkstyle Google Java Style, "
        "JUnit 5 svc-common, Dockerfile multi-stage + hardening, fail-fast .env, Compose 9/9 container, Actuator probes (/health/live, /health/ready), DB outage/auto-recovery, "
        "X-Correlation-ID + logstash JSON logs qua Kong, cô lập schema/role + Flyway + FLYWAY_ENABLED=false và recreate độc lập svc-identity. "
        "Ngoài phạm vi (không đánh FAILED): endpoint REST nghiệp vụ (Sprint 2+), Spring Security/JWT/RBAC (Sprint 2), tích hợp RabbitMQ/MQTT trong Java (OOP-7), Supabase Cloud thật, độ bao phủ >= 80%.",
    )
    _replace_by_prefix(
        paragraphs,
        "[Nêu SRS, contract",
        "Căn cứ: SRS AquaCare (CON-TECH-001, CON-MICRO-001, CON-MICRO-002, SW-002, SW-ENV-008, NFR-MAINT-002/TC-NFR-15, NFR-MAINT-003/TC-MICRO-03, TC-MICRO-04, Phụ lục B.5.2), "
        "PR #15 trên ngnsusinn/aquacare-oosd, quy định bàn giao tại docs/testing/README.md và docs/testing/templates/TEST-REPORT-TEMPLATE.docx.",
    )

    # Table 3: Build, môi trường và phương pháp
    _populate_table(
        tables[2],
        [
            ["Build / commit", f"ngnsusinn/aquacare-oosd PR #15 (sprint-1)\n{sha}"],
            ["Môi trường / dữ liệu", f"{run_meta['environment']} — dữ liệu QA cục bộ, mật khẩu ngẫu nhiên tạm thời, đã che secret trong ảnh và log"],
            ["Nền tảng / công cụ", run_meta["platform"]],
            ["Phụ thuộc / cấu hình", "Docker Compose --profile local-db (Kong 3.8, RabbitMQ 3.13, Mosquitto 2.0, PostgreSQL 15 + pgvector, 5 dịch vụ Java), image maven:3.9.9-eclipse-temurin-21-alpine"],
            ["Thời gian / thực hiện", f"{span}\nPhương thức: HYBRID (bộ kiểm thử tự động OOP-18 + thao tác & chụp ảnh trực tiếp bằng computer-use trên Postman và Windows Terminal)"],
        ],
    )

    # Table 4: Kết quả theo ca kiểm thử (matching CSV 1:1)
    tc_rows: list[list[str]] = []
    for r in csv_rows:
        ev_list = [e.strip() for e in r["Evidence_URLs"].split(";") if e.strip()]
        short_ev = "\n".join(Path(e).parent.name + "/" + Path(e).name for e in ev_list[:6])
        if len(ev_list) > 6:
            short_ev += f"\n(+{len(ev_list) - 6} tệp khác)"
        tc_rows.append(
            [
                f"{r['Test_Case_ID']}\n{r['Requirement_IDs']}\n({r['Execution_Mode']})",
                f"Dữ liệu: {r['Test_Data']}\nKỳ vọng: {r['Expected_Result']}",
                r["Actual_Result"],
                f"{r['Status']}\n{short_ev}",
            ]
        )
    _populate_table(tables[3], tc_rows, font_sz=18, spacing_val=35)

    # Table 5: Lỗi, phụ thuộc và kiểm thử lại
    defect_rows: list[list[str]] = []
    if failed == 0 and blocked == 0:
        defect_rows.append(
            [
                "Không có lỗi sản phẩm (0 FAILED)",
                "Toàn bộ 12/12 ca trong phạm vi OOP-4 đạt PASSED trong đợt chạy lại trực tiếp kèm ảnh chụp Postman + Terminal.",
                "Giữ nguyên kết quả RUN-20261218-01; bổ sung đợt chạy mới RUN-20261228-01 (không ghi đè lịch sử).",
            ]
        )
    defect_rows.append(
        [
            "Ghi chú ngày chạy / Retest",
            f"Yêu cầu ghi nhãn RUN-20261221-01 nhưng đồng hồ máy thực tế là {run_meta['created_at'][:10]}; tuân thủ quy tắc không giả mạo thời gian nên đặt tên {run_id}.",
            "Đã giữ nguyên RUN-20261218-01 và tạo thư mục bằng chứng mới đúng ngày thực tế.",
        ]
    )
    defect_rows.append(
        [
            "Ghi chú pom.xml svc-common",
            "services/svc-common/pom.xml gốc chưa khai báo spring-boot-starter-test nên bản sao tạm gắn dependency scope test khi chạy JUnit 5.",
            "Không sửa mã nguồn sản phẩm trong aquacare-oosd.",
        ]
    )
    _populate_table(tables[4], defect_rows, font_sz=19, spacing_val=40)

    # Table 6: Bằng chứng và khả năng truy vết (EV-01..EV-NN)
    ev_files = sorted(sha_sums.keys())
    ev_rows: list[list[str]] = []
    for idx, rel_name in enumerate(ev_files, start=1):
        digest = sha_sums[rel_name]
        desc = step_desc.get(rel_name)
        if not desc:
            if rel_name == "run.json":
                desc = "Thông tin đợt chạy, build SHA, nền tảng và thời gian tạo."
            elif rel_name == "summary.json":
                desc = "Số liệu tổng hợp PASSED/FAILED/BLOCKED/SKIPPED và tỷ lệ đạt."
            elif rel_name == "steps.jsonl":
                desc = "Nhật ký từng bước plan/begin/step/end kèm SHA-256 của từng tệp bằng chứng."
            elif rel_name == "test-results.csv":
                desc = "Bảng kết quả 27 cột (UTF-8 BOM, CRLF) khớp 1:1 với 12 ca kiểm thử."
            else:
                desc = f"Tệp bằng chứng của ca {Path(rel_name).parent.name}."
        ev_rows.append(
            [
                f"EV-{idx:02d}",
                f"{rel_ev}/{rel_name}\nSHA-256: {digest[:16]}...",
                desc,
            ]
        )
    _populate_table(tables[5], ev_rows, font_sz=17, spacing_val=28)

    _replace_by_prefix(
        paragraphs,
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ bằng chứng (ảnh .png, log .log, steps.jsonl, run.json, summary.json, test-results.csv và SHA256SUMS.json) được lưu tại docs/testing/{rel_ev}/. "
        "Các ảnh chụp màn hình từ Postman và Windows Terminal cũng được nhúng trực tiếp ở phần Phụ lục ảnh chụp bên dưới để rà soát nhanh trong Word. "
        "Không chứa mật khẩu thật hoặc token nhạy cảm.",
    )
    _replace_by_prefix(
        paragraphs,
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao {run_meta['task']}: (1) Kiểm thử độc lập bởi {tester}; "
        f"(2) Thực thi {total}/{total} ca (TC-OOP4-01..10, gồm 03A/03B/03C) kèm ảnh chụp và nhật ký steps.jsonl; "
        f"(3) Lưu đầy đủ TC-*/, steps.jsonl, run.json, summary.json, SHA256SUMS.json, CSV 27 cột tại docs/testing/{rel_ev}/ và REPORT.docx nhúng ảnh; "
        "(4) Không sửa mã sản phẩm trong aquacare-oosd và không sửa docs/testing/test-results.csv chung.",
    )
    _replace_by_prefix(
        paragraphs,
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: CSV: docs/testing/{rel_ev}/test-results.csv; Thư mục bằng chứng: docs/testing/{rel_ev}/; "
        f"Kế hoạch: docs/testing/sprint-{sprint_num}/oop-18/ke-hoach.json; Postman collection: tests/sprint-{sprint_num}/oop-18/postman/OOP-18-OOP-4.postman_collection.json; "
        f"Báo cáo Word: docs/testing/sprint-{sprint_num}/oop-18/REPORT.docx; Review_Status để trống chờ rà soát chéo.",
    )

    # Table 7: Mục rà soát
    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"{decision_short}."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát"],
            ["Ý kiến / điều kiện còn mở", "Chờ thành viên khác rà soát chéo bộ ảnh chụp, steps.jsonl, CSV và REPORT.docx trên PR vào sprint-1; không tự điền phê duyệt."],
        ],
    )

    _replace_by_prefix(
        paragraphs,
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Task {run_meta['task']} / {run_meta['source']} (Sprint {sprint_num}); "
        f"(2) Mã nguồn ngnsusinn/aquacare-oosd PR #15 commit {sha}; "
        "(3) Quy định hồ sơ kiểm thử tại docs/testing/README.md; "
        "(4) docs/testing/README.md và docs/testing/templates/TEST-REPORT-TEMPLATE.docx.",
    )

    for p in list(body):
        if p.tag == f"{{{W_NS}}}p" and "".join(p.itertext()).strip().startswith("Hướng dẫn dùng mẫu:"):
            body.remove(p)

    # Embed all PNG screenshots from TC-*/ before sectPr
    sect_pr = body.find(f"{{{W_NS}}}sectPr")
    insert_idx = list(body).index(sect_pr) if sect_pr is not None else len(list(body))
    png_files = sorted(
        p for p in evidence_dir.glob("TC-*/*.png") if p.is_file()
    )
    media_entries: dict[str, bytes] = {}
    rel_additions: list[tuple[str, str]] = []
    img_elements: list[ET.Element] = []

    if png_files:
        pb = ET.Element(f"{{{W_NS}}}p")
        r = ET.SubElement(pb, f"{{{W_NS}}}r")
        ET.SubElement(r, f"{{{W_NS}}}br").set(f"{{{W_NS}}}type", "page")
        img_elements.append(pb)
        img_elements.append(_make_caption_p("Phụ lục ảnh chụp màn hình bằng chứng (Postman & Terminal)", bold=True, keep_next=True))

    for i, png_path in enumerate(png_files, start=1):
        rel_name = png_path.relative_to(evidence_dir).as_posix()
        data = png_path.read_bytes()
        px_w, px_h = _png_size(data)
        cx, cy = _scaled_emu(px_w, px_h)
        target_name = f"image{i}.png"
        rid = f"rIdQaImg{i}"
        media_entries[f"word/media/{target_name}"] = data
        rel_additions.append((rid, f"media/{target_name}"))
        digest = sha_sums.get(rel_name, "")[:12]
        cap = f"{rel_name} (SHA-256: {digest}...)"
        img_elements.append(_make_caption_p(cap, bold=False, keep_next=True))
        img_elements.append(_make_image_p(rid, 500 + i, f"qa_{i}", cx, cy))

    for offset, el in enumerate(img_elements):
        body.insert(insert_idx + offset, el)

    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text and "[Mã task]" in t_el.text:
            t_el.text = t_el.text.replace("[Mã task]", f"{run_meta['task']} ({run_meta['source']})").replace("[Phiên bản]", version)

    new_doc_xml = _preserve_root_attrs(doc_xml_orig, root)
    # Guarantee drawing namespaces are declared on root <w:document>
    doc_str = new_doc_xml.decode("utf-8")
    for pfx, uri in (("r", R_NS), ("wp", WP_NS), ("a", A_NS), ("pic", PIC_NS)):
        decl = f'xmlns:{pfx}="{uri}"'
        if decl not in doc_str.split(">", 2)[1]:
            doc_str = doc_str.replace("<w:document ", f"<w:document {decl} ", 1)
    new_doc_xml = doc_str.encode("utf-8")
    new_ftr_xml = _preserve_root_attrs(ftr_xml_orig, ftr_root)
    new_rels_xml = _add_image_rels(rels_xml_orig, rel_additions)
    new_ct_xml = _ensure_png_content_type(ct_xml_orig)

    # Assert zero template placeholders remain
    plain_doc = "".join(root.itertext())
    plain_ftr = "".join(ftr_root.itertext())
    leftovers = [p for p in ("[Mã task]", "[Phiên bản]", "[Tóm tắt", "[Liệt kê", "[Nêu SRS", "[Đặt ảnh", "[Đối chiếu", "[Liên kết", "[Kế hoạch") if p in plain_doc or p in plain_ftr]
    assert not leftovers, f"Template placeholders left: {leftovers}"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        for name, data in media_entries.items():
            zout.writestr(name, data)
        zout.writestr("[Content_Types].xml", new_ct_xml)
        zout.writestr("word/_rels/document.xml.rels", new_rels_xml)
        zout.writestr("word/document.xml", new_doc_xml)
        zout.writestr("word/footer1.xml", new_ftr_xml)

    print(f"Đã tạo REPORT.docx ({len(png_files)} ảnh nhúng, {len(ev_rows)} mục EV): {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo REPORT.docx đơn sắc nhúng ảnh bằng chứng cho OOP-18.")
    parser.add_argument("--template", default="docs/testing/templates/TEST-REPORT-TEMPLATE.docx")
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--output", default="docs/testing/sprint-1/oop-18/REPORT.docx")
    parser.add_argument("--version", default="v2.0")
    args = parser.parse_args()
    build_visual_report(Path(args.template), Path(args.evidence), Path(args.output), version=args.version)


if __name__ == "__main__":
    main()
