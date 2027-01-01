"""Sinh báo cáo Word đơn sắc docs/testing/sprint-3/oop-63/REPORT.docx từ mẫu
docs/testing/templates/TEST-REPORT-TEMPLATE.docx, chỉ dùng thư viện chuẩn Python
(zipfile + xml.etree.ElementTree). Nhúng toàn bộ ảnh bằng chứng PNG trong RUN-*/TC-*/*.png
vào word/media/ với chú thích đơn sắc và liệt kê từng bằng chứng EV-NN ở Bảng 6.
"""

from __future__ import annotations

import argparse
import copy
import csv
import hashlib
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
IMG_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
NS = {"w": W_NS}


def _register_namespaces(xml_bytes: bytes) -> None:
    text = xml_bytes.decode("utf-8")
    for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_]+)="([^"]+)"', text):
        ET.register_namespace(prefix, uri)
    ET.register_namespace("r", R_NS)
    ET.register_namespace("wp", WP_NS)
    ET.register_namespace("a", A_NS)
    ET.register_namespace("pic", PIC_NS)


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return (1280, 720)
    w, h = struct.unpack(">II", data[16:24])
    return (max(1, w), max(1, h))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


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


def _make_text_para(text: str, *, bold: bool = False, size_half_pt: int = 19, keep_next: bool = False, space_before: int = 60, space_after: int = 60) -> ET.Element:
    p = ET.Element(f"{{{W_NS}}}p")
    ppr = ET.SubElement(p, f"{{{W_NS}}}pPr")
    sp = ET.SubElement(ppr, f"{{{W_NS}}}spacing")
    sp.set(f"{{{W_NS}}}before", str(space_before))
    sp.set(f"{{{W_NS}}}after", str(space_after))
    if keep_next:
        ET.SubElement(ppr, f"{{{W_NS}}}keepNext")
    r = ET.SubElement(p, f"{{{W_NS}}}r")
    rpr = ET.SubElement(r, f"{{{W_NS}}}rPr")
    fonts = ET.SubElement(rpr, f"{{{W_NS}}}rFonts")
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(f"{{{W_NS}}}{attr}", "Times New Roman")
    if bold:
        ET.SubElement(rpr, f"{{{W_NS}}}b")
    color = ET.SubElement(rpr, f"{{{W_NS}}}color")
    color.set(f"{{{W_NS}}}val", "000000")
    sz = ET.SubElement(rpr, f"{{{W_NS}}}sz")
    sz.set(f"{{{W_NS}}}val", str(size_half_pt))
    szcs = ET.SubElement(rpr, f"{{{W_NS}}}szCs")
    szcs.set(f"{{{W_NS}}}val", str(size_half_pt))
    t = ET.SubElement(r, f"{{{W_NS}}}t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    return p


def _make_image_para(rid: str, doc_pr_id: int, img_name: str, cx: int, cy: int) -> ET.Element:
    xml = (
        f'<w:p xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
        '<w:pPr><w:jc w:val="center"/><w:spacing w:before="40" w:after="40"/><w:keepNext/></w:pPr>'
        '<w:r><w:drawing>'
        '<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{doc_pr_id}" name="{img_name}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic>'
        f'<pic:nvPicPr><pic:cNvPr id="{doc_pr_id}" name="{img_name}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        '<a:ln w="6350"><a:solidFill><a:srgbClr val="D9D9D9"/></a:solidFill></a:ln>'
        '</pic:spPr>'
        '</pic:pic></a:graphicData></a:graphic>'
        '</wp:inline></w:drawing></w:r></w:p>'
    )
    return ET.fromstring(xml)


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
                for tag in ("sz", "szCs"):
                    el = rpr.find(f"w:{tag}", NS)
                    if el is None:
                        el = ET.SubElement(rpr, f"{{{W_NS}}}{tag}")
                    el.set(f"{{{W_NS}}}val", str(font_sz))
        tc.append(p)


def _populate_table(tbl: ET.Element, rows_data: list[list[str]], font_sz: int = 16, spacing_val: int = 30) -> None:
    trs = tbl.findall("w:tr", NS)
    assert len(trs) >= 2, "Mẫu Word phải có hàng tiêu đề và ít nhất 1 hàng dữ liệu"
    for tc in trs[0].findall("w:tc", NS):
        for p in tc.findall("w:p", NS):
            _add_keep_next(p)
    tr_pr0 = trs[0].find("w:trPr", NS)
    if tr_pr0 is None:
        tr_pr0 = ET.Element(f"{{{W_NS}}}trPr")
        trs[0].insert(0, tr_pr0)
    if tr_pr0.find("w:tblHeader", NS) is None:
        ET.SubElement(tr_pr0, f"{{{W_NS}}}tblHeader")
    if tr_pr0.find("w:cantSplit", NS) is None:
        ET.SubElement(tr_pr0, f"{{{W_NS}}}cantSplit")

    template_row = copy.deepcopy(trs[1])
    for old_tr in trs[1:]:
        tbl.remove(old_tr)
    for row_vals in rows_data:
        new_tr = copy.deepcopy(template_row)
        tr_pr = new_tr.find("w:trPr", NS)
        if tr_pr is None:
            tr_pr = ET.Element(f"{{{W_NS}}}trPr")
            new_tr.insert(0, tr_pr)
        if tr_pr.find("w:cantSplit", NS) is None:
            ET.SubElement(tr_pr, f"{{{W_NS}}}cantSplit")
        tcs = new_tr.findall("w:tc", NS)
        for idx, val in enumerate(row_vals):
            if idx < len(tcs):
                _set_cell_text(tcs[idx], val, font_sz=font_sz, spacing_val=spacing_val)
        tbl.append(new_tr)


def _preserve_root_attrs(orig_xml: bytes, root: ET.Element, extra_ns: dict[str, str] | None = None) -> bytes:
    orig_text = orig_xml.decode("utf-8")
    m = re.search(r"<([A-Za-z0-9_:]+)(\s+[^>]*)>", orig_text)
    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    if not m:
        return xml_bytes
    tag = m.group(1)
    orig_attrs = m.group(2)
    extra = ""
    if extra_ns:
        for prefix, uri in extra_ns.items():
            if f'xmlns:{prefix}=' not in orig_attrs:
                extra += f' xmlns:{prefix}="{uri}"'
    new_open = f"<{tag}{orig_attrs}{extra}>"
    return re.sub(
        rb"<" + tag.encode("utf-8") + rb"(\s+[^>]*)?>",
        new_open.encode("utf-8"),
        xml_bytes,
        count=1,
    )


def _para_text(p: ET.Element) -> str:
    return "".join(t.text or "" for t in p.findall(".//w:t", NS))


def _replace_section_body(body: ET.Element, heading_text: str, new_text: str) -> None:
    children = list(body)
    for idx, el in enumerate(children):
        if el.tag == f"{{{W_NS}}}p" and heading_text in _para_text(el):
            _add_keep_next(el)
            if idx + 1 < len(children) and children[idx + 1].tag == f"{{{W_NS}}}p":
                _set_paragraph_text(children[idx + 1], new_text)
                return


def build_report(template_path: Path, run_dir: Path, out_docx: Path) -> None:
    run_meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    with (run_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    sha_map: dict[str, str] = json.loads((run_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))

    # Thu thập ảnh PNG theo thứ tự TC-*
    png_files = sorted(run_dir.glob("TC-*/*.png"))
    log_files = sorted(run_dir.glob("TC-*/*.log"))
    bug_files = sorted(run_dir.glob("bugs/*.md"))

    build_sha = str(run_meta["build"])
    run_id = str(run_meta["run"])
    tester = str(run_meta["tester"])
    created_at = str(run_meta["created_at"])
    report_date = created_at[:10]
    platform = str(run_meta["platform"])
    env_name = str(run_meta["environment"])

    with zipfile.ZipFile(template_path, "r") as zin:
        doc_xml = zin.read("word/document.xml")
        footer_xml = zin.read("word/footer1.xml")
        rels_xml = zin.read("word/_rels/document.xml.rels")
        ct_xml = zin.read("[Content_Types].xml")
        other_items = {
            name: zin.read(name)
            for name in zin.namelist()
            if name not in ("word/document.xml", "word/footer1.xml", "word/_rels/document.xml.rels", "[Content_Types].xml")
        }

    _register_namespaces(doc_xml)
    root = ET.fromstring(doc_xml)
    body = root.find("w:body", NS)
    assert body is not None

    # Cập nhật tiêu đề, dòng phụ và loại bỏ hướng dẫn mẫu
    for p in list(body.findall("w:p", NS)):
        txt = _para_text(p)
        if "[Tên task" in txt or "[Mã task" in txt:
            _set_paragraph_text(p, f"Báo cáo kiểm thử OOP-63 (kiểm chứng OOP-41) — {run_id}")
        elif "Hướng dẫn dùng mẫu" in txt:
            body.remove(p)

    # Cập nhật văn bản tóm tắt theo heading
    passed = int(summary["PASSED"])
    failed = int(summary["FAILED"])
    blocked = int(summary["BLOCKED"])
    skipped = int(summary["SKIPPED"])
    not_run = int(summary["NOT_RUN"])
    total = int(summary["total"])
    conclusion = (
        f"Đã thực thi {total} ca kiểm thử (gồm {len(rows)} bản ghi dòng biến thể/lượt) cho OOP-63 kiểm chứng OOP-41 "
        f"(PR #58, commit {build_sha[:12]}…) trên cụm Docker Compose cô lập LOCAL với dữ liệu giả lập AquaCare: "
        f"{passed} PASSED, {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED, {not_run} NOT_RUN "
        f"(tỷ lệ đạt {summary['pass_rate']}, tỷ lệ kết luận {summary['concluded_rate']}). "
        "Các lỗi phát hiện được ghi nhận trung thực trong Bảng 5 và tệp bugs/TC-*.md; không tạo Bug Jira trong Sprint 3 "
        "theo quy trình tuần. Báo cáo chưa xác nhận sẵn sàng production và đang ở trạng thái PENDING chờ rà soát chéo."
    )
    _replace_section_body(body, "Kết luận kiểm thử", conclusion)
    _replace_section_body(
        body,
        "Phạm vi",
        "Trong phạm vi: lệnh điều khiển rơ-le thủ công PUMP/AERATOR (POST /api/v1/ponds/{pondId}/relays/{relay}), "
        "lệnh SET_MASK khi đổi isSamplingEnabled, đồng bộ bù mặt nạ khi bo offline / service restart, "
        "xử lý ACK và timeout 3 giây qua WebSocket /ws/v1/ponds/{pondId}/live, tính toán 16 tổ hợp adcMask, "
        "kiểm tra độ trễ 20 lệnh liên tiếp (TC-OOP41-01) và chống ACK lệnh cũ (TC-OOP41-02). "
        "Ngoài phạm vi: lệnh cho ăn (Sprint 5), lịch hẹn giờ rơ-le và rơ-le thật (Sprint 4), công tắc trên web (OOP-45).",
    )
    _replace_section_body(
        body,
        "Điều kiện chốt task",
        "Chốt hồ sơ OOP-63 khi thành viên khác (không phải người chạy ca) rà soát xong bằng chứng, CSV, REPORT.docx "
        "và chấp thuận PR vào nhánh sprint-3. Các ca FAILED được Test Lead gom vào báo cáo tuần 3 (LOI-03-*) để tạo "
        "task sửa lỗi ở Sprint 4. Không sửa mã sản phẩm và không sửa docs/testing/test-results.csv chung.",
    )

    tables = body.findall("w:tbl", NS)
    assert len(tables) >= 7, f"Cần 7 bảng mẫu, thực tế tìm thấy {len(tables)}"

    # Bảng 1: Kiểm soát tài liệu
    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", f"OOP-63 (kiểm chứng OOP-41, PR #58)"],
            ["Phiên bản / ngày", f"1.0 — {report_date}"],
            ["Đợt chạy / Sprint", f"{run_id} — Sprint 3"],
            ["Người lập / chạy", tester],
            ["Người rà soát / trạng thái", "Chưa rà soát — PENDING"],
        ],
        font_sz=17,
        spacing_val=35,
    )

    # Bảng 2: Tổng hợp số liệu
    _populate_table(
        tables[1],
        [
            [str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)],
        ],
        font_sz=17,
        spacing_val=40,
    )

    # Bảng 3: Build, môi trường và phương pháp
    _populate_table(
        tables[2],
        [
            ["Build / commit", f"ngnsusinn/aquacare-oosd PR #58 merged sprint-3: {build_sha}"],
            ["Môi trường / dữ liệu", f"{env_name} (Docker Compose cô lập aquacare-oop63); Dữ liệu giả lập AquaCare (GL-NODE OOP-36, JWT/DB/MQTT mật khẩu sinh ngẫu nhiên mỗi lượt, đã che trong ảnh và log)"],
            ["Nền tảng / công cụ", platform],
            ["Phụ thuộc / cấu hình", "Kong 3.8, PostgreSQL 15 + pgvector, RabbitMQ 3.13, Mosquitto 2.0, svc-identity, svc-pond-config, svc-iot-device (PR #58), timeout ACK 3000 ms, timeout offline 90 s (mặc định)"],
            ["Thời gian / thực hiện", f"Bắt đầu lượt chạy: {created_at}; chế độ HYBRID (harness tự động + xác minh GUI Postman / Brave / PowerShell)"],
        ],
        font_sz=16,
        spacing_val=30,
    )

    # Bảng 4: Kết quả theo ca kiểm thử (1:1 với CSV)
    t4_rows = []
    for r in rows:
        t4_rows.append(
            [
                f"{r['Test_Case_ID']}\n({r['Execution_ID']})\n{r['Requirement_IDs']}",
                f"{r['Test_Case_Title']}\nDữ liệu: {r['Test_Data'][:180]}\nKỳ vọng: {r['Expected_Result'][:220]}",
                r["Actual_Result"],
                f"{r['Status']}\n({r['Execution_Mode']})\n{r['Evidence_URLs'].replace(';', '\n')}",
            ]
        )
    _populate_table(tables[3], t4_rows, font_sz=14, spacing_val=24)

    # Bảng 5: Lỗi, phụ thuộc và kiểm thử lại
    t5_rows: list[list[str]] = []
    for bf in bug_files:
        text = bf.read_text(encoding="utf-8")
        first_lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")][:4]
        t5_rows.append([f"{bf.stem}\n(Lỗi sản phẩm / hợp đồng)", " ".join(first_lines)[:380], "Ghi FAILED; không tạo Bug Jira trong Sprint 3. Test Lead gom vào báo cáo tuần 3 để tạo task sửa lỗi ở Sprint 4."])
    if not t5_rows:
        t5_rows.append(["Không ghi nhận", "Không có ca FAILED trong lượt chạy này.", "Theo dõi rà soát chéo."])
    # Ghi chú các hạn chế / phạm vi
    t5_rows.append([
        "Ghi chú phạm vi\n(Ngoài phạm vi)",
        "Không kiểm tra rơ-le vật lý, lệnh cho ăn (Sprint 5), lịch hẹn giờ rơ-le (Sprint 4) và công tắc web (OOP-45). Các ca được thực thi hoàn toàn trên bộ giả lập OOP-36.",
        "Chạy kiểm thử phần cứng và UI web ở các task tương ứng (OOP-71, Sprint 4/5).",
    ])
    t5_rows.append([
        "Tiến độ ca bổ sung\n(TC-OOP41-01/02)",
        "Hai ca viết thêm từ tiêu chí nghiệm thu OOP-41 được thực thi trong lượt chạy này; chưa có xác nhận duyệt trước khi chạy.",
        "Người rà soát xác nhận tính đầy đủ trong PR OOP-63.",
    ])
    _populate_table(tables[4], t5_rows, font_sz=15, spacing_val=26)

    # Bảng 6: Bằng chứng và khả năng truy vết
    t6_rows: list[list[str]] = []
    ev_idx = 1
    meta_files = [run_dir / name for name in ("run.json", "summary.json", "steps.jsonl", "test-results.csv")]
    for mf in meta_files:
        if mf.exists():
            rel = mf.relative_to(run_dir).as_posix()
            digest = sha_map.get(rel, _sha256_file(mf))[:12]
            t6_rows.append([f"EV-{ev_idx:02d}", f"{run_id}/{rel}\nsha256:{digest}…", "Hồ sơ lượt chạy / dữ liệu truy vết JSON/CSV"])
            ev_idx += 1
    for lf in log_files:
        rel = lf.relative_to(run_dir).as_posix()
        digest = sha_map.get(rel, _sha256_file(lf))[:12]
        t6_rows.append([f"EV-{ev_idx:02d}", f"{run_id}/{rel}\nsha256:{digest}…", f"Log thực thi gốc cho {lf.parent.name}"])
        ev_idx += 1
    for pf in png_files:
        rel = pf.relative_to(run_dir).as_posix()
        digest = sha_map.get(rel, _sha256_file(pf))[:12]
        t6_rows.append([f"EV-{ev_idx:02d}", f"{run_id}/{rel}\nsha256:{digest}…", f"Ảnh chụp màn hình thật cho {pf.parent.name} ({pf.name})"])
        ev_idx += 1
    for bf in bug_files:
        rel = bf.relative_to(run_dir).as_posix()
        digest = sha_map.get(rel, _sha256_file(bf))[:12]
        t6_rows.append([f"EV-{ev_idx:02d}", f"{run_id}/{rel}\nsha256:{digest}…", f"Mô tả lỗi chi tiết cho {bf.stem}"])
        ev_idx += 1
    _populate_table(tables[5], t6_rows, font_sz=14, spacing_val=22)

    # Bảng 7: Mục rà soát
    _populate_table(
        tables[6],
        [
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát", "Chưa rà soát"],
            ["Ngày rà soát", "Chưa rà soát"],
            ["Ghi chú rà soát", "Cần thành viên khác kiểm tra độc lập bằng chứng ảnh/log, 27 cột CSV, SHA256SUMS.json và phạm vi lỗi trước khi merge vào sprint-3."],
        ],
        font_sz=16,
        spacing_val=30,
    )

    # Nhúng ảnh PNG vào cuối phần thân (trước sectPr)
    rels_root = ET.fromstring(rels_xml)
    ct_root = ET.fromstring(ct_xml)
    # Đảm bảo Default extension png tồn tại trong [Content_Types].xml
    has_png_ct = any(
        el.tag == f"{{{CT_NS}}}Default" and el.attrib.get("Extension") == "png"
        for el in ct_root
    )
    if not has_png_ct:
        ET.SubElement(ct_root, f"{{{CT_NS}}}Default", {"Extension": "png", "ContentType": "image/png"})

    used_rids = {el.attrib.get("Id", "") for el in rels_root}
    next_rid_num = 1
    def alloc_rid() -> str:
        nonlocal next_rid_num
        while f"rId{next_rid_num}" in used_rids:
            next_rid_num += 1
        rid = f"rId{next_rid_num}"
        used_rids.add(rid)
        return rid

    sect_pr = body.find("w:sectPr", NS)
    insert_pos = list(body).index(sect_pr) if sect_pr is not None else len(list(body))

    def append_before_sect(el: ET.Element) -> None:
        nonlocal insert_pos
        body.insert(insert_pos, el)
        insert_pos += 1

    append_before_sect(_make_text_para("Phụ lục A — Ảnh chụp màn hình bằng chứng (Dữ liệu giả lập AquaCare)", bold=True, size_half_pt=24, keep_next=True, space_before=180, space_after=80))

    media_blobs: dict[str, bytes] = {}
    doc_pr_id = 100
    max_width_emu = 5_760_000  # ~6.3 inch = vừa trang A4 lề chuẩn
    max_height_emu = 3_900_000

    for pf in png_files:
        doc_pr_id += 1
        rid = alloc_rid()
        media_name = f"media/oop63_{doc_pr_id}.png"
        media_blobs[f"word/{media_name}"] = pf.read_bytes()
        ET.SubElement(rels_root, f"{{{REL_NS}}}Relationship", {"Id": rid, "Type": IMG_REL_TYPE, "Target": media_name})
        pw, ph = _png_size(pf)
        scale = min(max_width_emu / pw, max_height_emu / ph)
        cx = int(pw * scale)
        cy = int(ph * scale)
        rel = pf.relative_to(run_dir).as_posix()
        digest = sha_map.get(rel, _sha256_file(pf))[:12]
        append_before_sect(_make_image_para(rid, doc_pr_id, pf.name, cx, cy))
        append_before_sect(_make_text_para(f"{pf.parent.name} — {pf.name} (sha256: {digest}…, thời điểm: {report_date})", size_half_pt=16, space_before=10, space_after=100))

    # Cập nhật footer
    footer_root = ET.fromstring(footer_xml)
    for t in footer_root.findall(".//w:t", NS):
        if t.text:
            t.text = t.text.replace("[Mã task]", "OOP-63").replace("[Phiên bản]", "1.0")

    out_doc_xml = _preserve_root_attrs(
        doc_xml,
        root,
        extra_ns={"r": R_NS, "wp": WP_NS, "a": A_NS, "pic": PIC_NS},
    )
    out_footer_xml = _preserve_root_attrs(footer_xml, footer_root)
    out_rels_xml = ET.tostring(rels_root, encoding="utf-8", xml_declaration=True)
    out_ct_xml = ET.tostring(ct_root, encoding="utf-8", xml_declaration=True)

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, blob in other_items.items():
            zout.writestr(name, blob)
        zout.writestr("word/document.xml", out_doc_xml)
        zout.writestr("word/footer1.xml", out_footer_xml)
        zout.writestr("word/_rels/document.xml.rels", out_rels_xml)
        zout.writestr("[Content_Types].xml", out_ct_xml)
        for mpath, mbytes in media_blobs.items():
            zout.writestr(mpath, mbytes)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build monochrome REPORT.docx for OOP-63")
    parser.add_argument("--template", required=True, type=Path)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build_report(args.template, args.run_dir, args.out)
    print(f"Built {args.out}")


if __name__ == "__main__":
    main()
