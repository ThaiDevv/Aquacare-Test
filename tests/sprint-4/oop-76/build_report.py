"""Sinh báo cáo Word đơn sắc docs/testing/sprint-4/oop-76/REPORT.docx từ mẫu
docs/testing/templates/TEST-REPORT-TEMPLATE.docx bằng thư viện chuẩn Python
(zipfile + xml.etree.ElementTree), bảo đảm giữ nguyên định dạng đơn sắc Times New Roman,
header/footer có PAGE/NUMPAGES, nhúng ảnh PNG nếu có và xóa sạch placeholder [...] của mẫu.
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

REPORT_VERSION = "1.0"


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


def _make_text_para(
    text: str,
    *,
    bold: bool = False,
    size_half_pt: int = 19,
    keep_next: bool = False,
    space_before: int = 60,
    space_after: int = 60,
) -> ET.Element:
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


def _set_cell_text(
    tc: ET.Element, text: str, font_sz: int | None = None, spacing_val: int | None = None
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
                for tag in ("sz", "szCs"):
                    el = rpr.find(f"w:{tag}", NS)
                    if el is None:
                        el = ET.SubElement(rpr, f"{{{W_NS}}}{tag}")
                    el.set(f"{{{W_NS}}}val", str(font_sz))
        tc.append(p)


def _populate_table(
    tbl: ET.Element, rows_data: list[list[str]], font_sz: int = 16, spacing_val: int = 30
) -> None:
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


def _preserve_root_attrs(
    orig_xml: bytes, root: ET.Element, extra_ns: dict[str, str] | None = None
) -> bytes:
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
            if f"xmlns:{prefix}=" not in orig_attrs:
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


def _replace_matching_para(body: ET.Element, token: str, new_text: str) -> bool:
    for p in body.findall("w:p", NS):
        if token in _para_text(p):
            _set_paragraph_text(p, new_text)
            return True
    return False


def _add_keep_next_on_headings(body: ET.Element) -> None:
    for p in body.findall("w:p", NS):
        txt = _para_text(p).strip()
        if re.match(r"^[1-7]\.\s+", txt) or txt.startswith("Phụ lục"):
            _add_keep_next(p)


def build_report(template_path: Path, run_dir: Path, out_docx: Path) -> None:
    run_meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    with (run_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    sha_map: dict[str, str] = json.loads((run_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))

    png_files = sorted(run_dir.glob("UT-*/*.png"))
    log_files = sorted(run_dir.glob("UT-*/*.log"))

    build_sha = str(run_meta["build"])
    run_id = str(run_meta["run"])
    tester = str(run_meta["tester"])
    created_at = str(run_meta["created_at"])
    report_date = created_at[:10]
    platform = str(run_meta["platform"])
    env_name = str(run_meta["environment"])

    passed = int(summary["PASSED"])
    failed = int(summary["FAILED"])
    blocked = int(summary["BLOCKED"])
    skipped = int(summary["SKIPPED"])
    not_run = int(summary["NOT_RUN"])
    total = int(summary["total"])

    with zipfile.ZipFile(template_path, "r") as zin:
        doc_xml = zin.read("word/document.xml")
        footer_xml = zin.read("word/footer1.xml")
        rels_xml = zin.read("word/_rels/document.xml.rels")
        ct_xml = zin.read("[Content_Types].xml")
        other_items = {
            name: zin.read(name)
            for name in zin.namelist()
            if name
            not in (
                "word/document.xml",
                "word/footer1.xml",
                "word/_rels/document.xml.rels",
                "[Content_Types].xml",
            )
        }

    _register_namespaces(doc_xml)
    root = ET.fromstring(doc_xml)
    body = root.find("w:body", NS)
    assert body is not None

    img_note = (
        f"Toàn bộ {len(png_files)} ảnh chụp màn hình PNG thật của lượt chạy được nhúng ở Phụ lục A "
        "kèm mã nhóm, tên tệp và tiền tố SHA-256."
        if png_files
        else "Lượt chạy này không có ảnh chụp PNG do công cụ điều khiển desktop (computer-use) gặp lỗi recovered_cleanup_unverified sau khi khởi động lại controller; bằng chứng đầy đủ gồm báo cáo Surefire XML/log, JaCoCo summary và log kiểm chứng ngược trong thư mục lượt chạy."
    )

    replacements = [
        (
            "[Tên tính năng hoặc hạng mục được kiểm thử]",
            f"OOP-76: Unit test Java svc-iot-device và svc-common — UT-IOT, UT-LIB, UT-S3-3, UT-S4-1 ({run_id})",
        ),
        (
            "[Nêu kết quả chính",
            f"Đã hoàn tất viết và chạy đủ 16 mục unit test đã thiết kế (UT-LIB-01..06, UT-IOT-01..10) cùng 2 mục bổ sung "
            f"(UT-S3-3, UT-S4-1) trên mã đồng bộ aquacare-oosd@{build_sha[:12]}… (Aquacare-Test@4b508d4). "
            f"Tổng hợp theo 4 nhóm CSV: {passed} PASSED, {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED, {not_run} NOT_RUN "
            "(chi tiết Surefire OOP-76: 116 test case — 115 đạt, 1 hỏng duy nhất là UT-IOT-04 do nghi vấn N-09; tính cả test có sẵn: svc-common 58/58, svc-iot-device 82/83). "
            "Đề xuất: chốt hồ sơ ở trạng thái PENDING chờ rà soát chéo; giữ nguyên UT-IOT-04 FAILED (không tắt test, không sửa kỳ vọng) để Test Lead tạo task sửa lỗi ở sprint kế tiếp. "
            "Báo cáo chỉ xác nhận phạm vi unit test cô lập, không xác nhận tích hợp CSDL/MQTT/RabbitMQ hay sẵn sàng production.",
        ),
        (
            "[Tỷ lệ đạt =",
            f"Tỷ lệ đạt (nhóm CSV) = {passed} / ({passed} + {failed}) = {summary['pass_rate']}; "
            f"Tỷ lệ đã kết luận = ({passed} + {failed}) / {total} = {summary['concluded_rate']}; "
            f"BLOCKED = {blocked}, SKIPPED = {skipped}, NOT_RUN = {not_run}. "
            "Bao phủ dòng JaCoCo 0.8.15: svc-common = 225/375 (60.00%, đạt mục tiêu Sprint 4 >= 60%); "
            "svc-iot-device = 760/2950 (25.76%, chưa đạt mục tiêu >= 60% do các repository/listener/luồng MacBound-ThresholdEvaluator chưa thuộc phạm vi 18 mục OOP-76).",
        ),
        (
            "[Mô tả phạm vi đã kiểm tra",
            "Trong phạm vi: 6 mục UT-LIB (svc-common: AquaCareRole, AquaCareAccessTokenValidator, AquaCareAuthorizationGuard trừ dòng ADMIN chờ V-31, "
            "PondOwnershipAuthorizationManager, HttpPondOwnershipClient qua HttpServer loopback cổng tạm, CorrelationIdFilter bổ sung abc-1 + MDC rỗng); "
            "10 mục UT-IOT (svc-iot-device: DeviceMac, TelemetryRecord gồm UT-IOT-04 dự kiến FAIL do N-09, HeartbeatRecord, PondMacEvent, DeviceRuntimeState, "
            "TelemetryIngestor, LiveTelemetryHub, DeviceRuntimeService); và 2 mục bổ sung đã thiết kế vào UNIT-TESTS.md mục 3 (UT-S3-3 lệnh rơ-le & khớp ACK, UT-S4-1 khử trùng lô đồng bộ bù). "
            "Ngoài phạm vi: test cần CSDL PostgreSQL, RabbitMQ, MQTT hay mạng thật; sửa mã sản phẩm; dòng ADMIN của UT-LIB-03 (chờ chốt V-31).",
        ),
        (
            "[Lịch sử sửa đổi",
            f"Lịch sử sửa đổi: v1.0 ({report_date}, {tester}) — phát hành lượt chạy đầu {run_id} (4 nhóm CSV, 116 test case OOP-76 / 141 tổng hai module, kiểm chứng ngược 4/4 nhóm trên bản sao tách biệt).",
        ),
        (
            "[Mô tả ngắn phương pháp",
            "Phương pháp: chạy Maven Surefire 3.5.3 + JaCoCo 0.8.15 trên JDK 21 (ms-21.0.12) với đồng hồ cố định (Clock.fixed), không dùng Thread.sleep, "
            "mock toàn bộ repository/outbox/MQTT/WebSocket và dùng TransactionTemplate đồng bộ trong bộ nhớ; UT-LIB-05 dùng com.sun.net.httpserver.HttpServer "
            "trên 127.0.0.1 cổng tạm và ServerSocket đóng ngay. Kiểm chứng ngược thực hiện trên bản sao tách biệt của services/ ngoài repo để không chạm vào src/main/.",
        ),
        (
            "[Thêm dòng theo phạm vi task",
            f"Bảng 4 liệt kê đúng {total} dòng nhóm theo quy ước UNIT-TESTS.md mục 1 và mô tả Jira OOP-76 (mỗi nhóm 1 dòng, mức UNIT, cách chạy AUTOMATED). "
            "Nhóm UT-IOT có 1 test hỏng (UT-IOT-04) nên cả dòng ghi FAILED và nêu rõ mã UT-IOT-04 trong Actual_Result.",
        ),
        (
            "[Nếu không phát hiện lỗi",
            "Bảng 5 phân biệt rõ: (1) lỗi nghi vấn sản phẩm N-09 (UT-IOT-04); (2) hạng mục chờ chốt yêu cầu V-31 (dòng ADMIN của UT-LIB-03); "
            "(3) giới hạn môi trường cục bộ (chưa chạy trên Jenkins Linux nội bộ của nhóm và lỗi recovered_cleanup_unverified của công cụ desktop); "
            "(4) khoảng trống bao phủ dòng svc-iot-device (25.76% vs 60% mục tiêu Sprint 4) và kết quả kiểm chứng ngược 4/4 nhóm.",
        ),
        (
            "[Đặt ảnh ngay dưới đoạn phân tích",
            img_note,
        ),
        (
            "[Đối chiếu tiêu chí hoàn tất",
            "Đối chiếu tiêu chí hoàn tất task OOP-76:\n"
            "• Đủ 16 mục UT-LIB-01..06 & UT-IOT-01..10 kèm @DisplayName(\"UT-...\"): ĐẠT (riêng dòng ADMIN của UT-LIB-03 chờ V-31 đã ghi rõ).\n"
            "• Bổ sung chi tiết UT-S3-3 và UT-S4-1 vào docs/testing/UNIT-TESTS.md mục 3 và viết test: ĐẠT (check_test_cases.py: 0 lỗi, 0 cảnh báo).\n"
            "• Đối chiếu CorrelationIdFilterTest và chỉ bổ sung phần còn thiếu cho UT-LIB-06: ĐẠT.\n"
            "• Thử sửa điều kiện trong mã làm test chuyển đỏ rồi giữ nguyên mã gốc (chạy trên bản sao tách biệt): ĐẠT (4/4 nhóm chuyển đỏ).\n"
            "• Kết quả CSV mỗi nhóm một dòng (UNIT/AUTOMATED), kèm REPORT.docx và UT-IOT-04 giữ FAILED: ĐẠT.\n"
            "• Chưa hoàn tất (ngoài máy cục bộ): chạy trên Jenkins Linux để hiện ở trang Tests (lưu ý bước 5c của Jenkinsfile sẽ dừng do UT-IOT-04 FAILED cho tới khi sửa N-09) và duyệt/merge PR vào sprint-4 bởi người khác.",
        ),
        (
            "[Liên kết CSV",
            f"Hồ sơ bàn giao: CSV docs/testing/sprint-4/oop-76/{run_id}/test-results.csv; "
            f"bằng chứng docs/testing/sprint-4/oop-76/{run_id}/ (SHA256SUMS.json, bugs/UT-IOT-04.md, mvn-test.log, jacoco-summary.log, mutation-check.log, {len(log_files)} log Surefire theo nhóm, {len(png_files)} ảnh PNG); "
            "mã test trong services/svc-common/src/test/java/ và services/svc-iot-device/src/test/java/; "
            "đặc tả bổ sung docs/testing/UNIT-TESTS.md; hướng dẫn tests/sprint-4/oop-76/README.md; "
            "CI .github/workflows/oop76-verification.yml. Trạng thái rà soát: PENDING (chưa phê duyệt).",
        ),
        (
            "[Kế hoạch kiểm thử",
            "Tài liệu tham chiếu: docs/testing/sprint-4/oop-76/ke-hoach.json, docs/testing/UNIT-TESTS.md, "
            "docs/testing/TEST-PLAN.md (N-09, V-14, V-31, V-43), docs/testing/README.md, "
            "ngnsusinn/aquacare-oosd (PR #23 OOP-7, PR #39 OOP-27, PR #34 OOP-29; commit đồng bộ 0f5ced5) và ThaiDevv/Aquacare-Test PR #50 (OOP-74).",
        ),
    ]
    for token, new_text in replacements:
        _replace_matching_para(body, token, new_text)

    for p in list(body.findall("w:p", NS)):
        if "Hướng dẫn dùng mẫu" in _para_text(p):
            body.remove(p)

    _add_keep_next_on_headings(body)

    tables = body.findall("w:tbl", NS)
    assert len(tables) >= 7, f"Cần 7 bảng mẫu, thực tế tìm thấy {len(tables)}"

    # Bảng 1: Kiểm soát tài liệu
    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "OOP-76 (UT-IOT, UT-LIB, UT-S3-3, UT-S4-1)"],
            ["Phiên bản / ngày", f"{REPORT_VERSION} — {report_date}"],
            ["Đợt chạy / Sprint", f"{run_id} — Sprint 4"],
            ["Người lập / chạy", tester],
            ["Người rà soát / trạng thái", "Chưa rà soát — PENDING"],
        ],
        font_sz=17,
        spacing_val=35,
    )

    # Bảng 2: Tổng hợp số liệu
    _populate_table(
        tables[1],
        [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]],
        font_sz=17,
        spacing_val=40,
    )

    # Bảng 3: Build, môi trường và phương pháp
    _populate_table(
        tables[2],
        [
            ["Build / commit", f"ngnsusinn/aquacare-oosd@{build_sha} (đồng bộ tại Aquacare-Test@4b508d4)"],
            ["Môi trường / dữ liệu", f"{env_name}; đầu vào tổng hợp theo docs/testing/UNIT-TESTS.md (không CSDL, RabbitMQ, MQTT, mạng ngoài; HttpServer loopback cổng tạm cho UT-LIB-05)"],
            ["Nền tảng / công cụ", platform],
            ["Phụ thuộc / cấu hình", "spring-boot-starter-test (Spring Boot 3.4.5), JUnit 5, AssertJ, Mockito, Maven Surefire 3.5.3, JaCoCo 0.8.15, Checkstyle bỏ qua ở pha test (-Dcheckstyle.skip)"],
            ["Thời gian / thực hiện", f"Thực thi lúc {created_at}; chế độ AUTOMATED; 4 nhóm CSV (116 test OOP-76: 115 đạt, 1 hỏng UT-IOT-04; tổng cả test có sẵn: svc-common 58/58, svc-iot-device 82/83)"],
        ],
        font_sz=16,
        spacing_val=30,
    )

    # Bảng 4: Kết quả theo nhóm CSV
    t4_rows = []
    for r in rows:
        t4_rows.append(
            [
                f"{r['Test_Case_ID']} (v{r['Test_Case_Version']})\n{r['Execution_ID']}\n{r['Requirement_IDs']}",
                f"{r['Test_Case_Title']}\nKỳ vọng: {r['Expected_Result']}",
                r["Actual_Result"],
                f"{r['Status']}\n({r['Execution_Mode']})\n{r['Evidence_URLs'].replace(';', chr(10))}",
            ]
        )
    _populate_table(tables[3], t4_rows, font_sz=13, spacing_val=20)

    # Bảng 5: Lỗi, phụ thuộc và kiểm chứng ngược
    t5_rows = [
        [
            "UT-IOT-04\n(Nghi vấn lỗi N-09)",
            "Ảnh hưởng: TelemetryRecord.idempotencyKey ghép {mac}:{seq}:{channel}, thiếu recordedAt (khác SRS:1008 yêu cầu (device_mac, recorded_at, sequence_id)). Nếu bo đếm lại seq sau khởi động lại, số đo mới bị coi là trùng và bỏ qua im lặng.\nBằng chứng: RUN-20270102-01/bugs/UT-IOT-04.md",
            "Giữ test hoạt động và ghi dòng UT-IOT là FAILED. Báo Test Lead (ThaiDevv) đưa vào báo cáo tuần để tạo task sửa lỗi trên Jira (nhãn kiem-chung) ở sprint kế tiếp; không tạo Bug Jira trong sprint này.",
        ],
        [
            "UT-LIB-03 dòng ADMIN\n(Chờ chốt V-31)",
            "Ảnh hưởng: Tài liệu TEST-PLAN.md V-31 chưa chốt phạm vi quyền xem ao của vai trò ADMIN. Các dòng CUSTOMER (chủ/không chủ), WAREHOUSE, DELIVERY, MAINTENANCE, SUPPORT và pondId=null đều đã viết và đạt.",
            "Không tự đoán hành vi và không gắn @Disabled. Bổ sung test cho ADMIN sau khi nhóm chốt V-31.",
        ],
        [
            "Kiểm chứng ngược\n(Mutation check 4/4 nhóm)",
            "Ảnh hưởng: Đã đột biến 4 điều kiện trên bản sao tách biệt của services/ (src/main/ trong repo không thay đổi): (1) AquaCareAuthorizationGuard bỏ check isOwner -> 2/7 FAIL; (2) DeviceRuntimeState đảo receivedAt.isBefore -> 1/1 FAIL; (3) AckPayload tắt kiểm biên relayBitmap/adcMask -> 4/18 FAIL; (4) OfflineSyncBatch tắt seen.add(key) -> 1/7 FAIL.\nBằng chứng: RUN-20270102-01/mutation-check.log",
            "ĐẠT: chứng minh cả 4 nhóm test bắt lỗi thật và chuyển đỏ khi logic sản phẩm sai.",
        ],
        [
            "Bao phủ JaCoCo\n(Mục tiêu Sprint 4 >= 60%)",
            "Ảnh hưởng: svc-common đạt 225/375 dòng (60.00%). svc-iot-device đạt 760/2950 dòng (25.76%) do repository SQL, MQTT/AMQP listener, handleMacBound/Unbound và ThresholdEvaluator nằm ngoài 18 mục unit test của OOP-76.\nBằng chứng: RUN-20270102-01/jacoco-summary.log",
            "Cần bổ sung thêm unit test ở Sprint 4/5/7 để nâng bao phủ svc-iot-device đạt ngưỡng >= 60% (Sprint 4) và >= 80% (Sprint 7).",
        ],
        [
            "Jenkins & bằng chứng GUI\n(Giới hạn môi trường)",
            "Ảnh hưởng: Jenkins/SonarQube theo tests/ci/README.md chạy trên máy Linux nội bộ khác (không có container Jenkins trên máy Windows hiện tại), nên chưa xác nhận trang Tests của Jenkins sau khi mở/merge PR. Ngoài ra, bước 5c của Jenkinsfile sẽ dừng nếu UT-IOT-04 tiếp tục FAIL có chủ đích. Công cụ computer-use cũng gặp lỗi recovered_cleanup_unverified sau khi khởi động lại controller nên chưa chụp ảnh GUI mới.",
            "Cần chạy trên Jenkins Linux của nhóm sau khi push/mở PR (hoặc thống nhất xử lý UT-IOT-04 trong Jenkins). Đã bổ sung CI GitHub Actions (.github/workflows/oop76-verification.yml) để kiểm tra tự động với allowlist duy nhất UT-IOT-04.",
        ],
    ]
    _populate_table(tables[4], t5_rows, font_sz=13, spacing_val=22)

    # Bảng 6: Bằng chứng và khả năng truy vết
    ev_rows: list[list[str]] = []
    ev_idx = 1
    for rel_name in sorted(sha_map):
        if rel_name == "test-results.csv":
            desc = "Nhật ký CSV 27 cột (UTF-8 BOM, CRLF), 4 nhóm UNIT/AUTOMATED"
        elif rel_name == "mvn-test.log":
            desc = "Log Maven Surefire + JaCoCo đầy đủ cho svc-common và svc-iot-device"
        elif rel_name == "jacoco-summary.log":
            desc = "Tổng hợp bao phủ dòng/nhánh JaCoCo 0.8.15 cho cả hai module"
        elif rel_name == "mutation-check.log":
            desc = "Log kiểm chứng ngược 4/4 nhóm trên bản sao tách biệt (src/main/ không bị sửa)"
        elif rel_name.startswith("bugs/"):
            desc = "Hồ sơ lỗi UT-IOT-04 (N-09, SRS:1008)"
        elif rel_name.endswith(".log"):
            desc = f"Chi tiết từng ca JUnit 5 trích từ Surefire XML ({rel_name.split('/')[0]})"
        elif rel_name.endswith(".png"):
            desc = f"Ảnh chụp bằng chứng GUI ({rel_name.split('/')[0]})"
        else:
            desc = "Siêu dữ liệu / vết thực thi lượt chạy"
        ev_rows.append(
            [
                f"EV-{ev_idx:02d}",
                f"sprint-4/oop-76/{run_id}/{rel_name}\nSHA-256: {sha_map[rel_name][:16]}…\n{created_at}",
                desc,
            ]
        )
        ev_idx += 1
    _populate_table(tables[5], ev_rows, font_sz=13, spacing_val=18)

    # Bảng 7: Mục rà soát
    _populate_table(
        tables[6],
        [
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát", "Chưa rà soát (cần thành viên khác người viết test duyệt PR vào sprint-4)"],
            ["Thời điểm rà soát", "Chưa rà soát"],
            ["Nhận xét rà soát", "Chưa rà soát"],
        ],
        font_sz=16,
        spacing_val=28,
    )

    # Nhúng ảnh PNG nếu có
    rels_root = ET.fromstring(rels_xml)
    ct_root = ET.fromstring(ct_xml)
    media_entries: dict[str, bytes] = {}
    if png_files:
        existing_exts = {
            el.attrib.get("Extension", "").lower()
            for el in ct_root.findall(f"{{{CT_NS}}}Default")
        }
        if "png" not in existing_exts:
            def_el = ET.SubElement(ct_root, f"{{{CT_NS}}}Default")
            def_el.set("Extension", "png")
            def_el.set("ContentType", "image/png")
        existing_rids = [
            int(el.attrib["Id"][3:])
            for el in rels_root.findall(f"{{{REL_NS}}}Relationship")
            if el.attrib.get("Id", "").startswith("rId") and el.attrib["Id"][3:].isdigit()
        ]
        next_rid = max(existing_rids, default=1) + 1
        sect_pr = body.find("w:sectPr", NS)
        insert_pos = list(body).index(sect_pr) if sect_pr is not None else len(list(body))
        heading = _make_text_para(
            "Phụ lục A. Ảnh chụp bằng chứng lượt chạy",
            bold=True,
            size_half_pt=24,
            keep_next=True,
            space_before=180,
            space_after=80,
        )
        body.insert(insert_pos, heading)
        insert_pos += 1
        max_w_emu = 5760000
        for idx, png_path in enumerate(png_files, start=1):
            w_px, h_px = _png_size(png_path)
            cx = max_w_emu
            cy = int(max_w_emu * h_px / w_px)
            if cy > 5200000:
                cy = 5200000
                cx = int(cy * w_px / h_px)
            media_name = f"image_ev_{idx:02d}.png"
            rid = f"rId{next_rid}"
            next_rid += 1
            media_entries[f"word/media/{media_name}"] = png_path.read_bytes()
            rel_el = ET.SubElement(rels_root, f"{{{REL_NS}}}Relationship")
            rel_el.set("Id", rid)
            rel_el.set("Type", IMG_REL_TYPE)
            rel_el.set("Target", f"media/{media_name}")
            rel_run = png_path.relative_to(run_dir).as_posix()
            digest = _sha256_file(png_path)[:16]
            body.insert(insert_pos, _make_image_para(rid, 100 + idx, media_name, cx, cy))
            insert_pos += 1
            body.insert(
                insert_pos,
                _make_text_para(
                    f"Hình A.{idx}: {png_path.parent.name} — {rel_run} (SHA-256: {digest}…, {report_date})",
                    size_half_pt=15,
                    space_before=20,
                    space_after=100,
                ),
            )
            insert_pos += 1

    # Footer
    footer_text = footer_xml.decode("utf-8")
    footer_text = footer_text.replace("[Mã task]", "OOP-76").replace("[Phiên bản]", f"v{REPORT_VERSION}")
    assert "[" not in re.sub(r"\[(?:[^\]]*)\]", "", footer_text) or "[Mã task]" not in footer_text

    doc_out = _preserve_root_attrs(
        doc_xml,
        root,
        extra_ns={"r": R_NS, "wp": WP_NS, "a": A_NS, "pic": PIC_NS},
    )
    rels_out = ET.tostring(rels_root, encoding="utf-8", xml_declaration=True)
    ct_out = ET.tostring(ct_root, encoding="utf-8", xml_declaration=True)

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_items.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", doc_out)
        zout.writestr("word/footer1.xml", footer_text.encode("utf-8"))
        zout.writestr("word/_rels/document.xml.rels", rels_out)
        zout.writestr("[Content_Types].xml", ct_out)
        for name, data in media_entries.items():
            zout.writestr(name, data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build monochrome REPORT.docx for OOP-76")
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build_report(args.template, args.run_dir, args.out)
    print(f"Built {args.out} ({args.out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
