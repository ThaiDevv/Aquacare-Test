"""Sinh báo cáo Word đơn sắc docs/testing/sprint-3/oop-63/REPORT.docx từ mẫu
docs/testing/templates/TEST-REPORT-TEMPLATE.docx, chỉ dùng thư viện chuẩn Python
(zipfile + xml.etree.ElementTree). Nhúng toàn bộ ảnh bằng chứng PNG trong RUN-*/TC-*/*.png
vào word/media/ với chú thích đơn sắc, liệt kê EV-NN ở Bảng 6, nêu rõ ảnh hưởng từng lỗi
ở Bảng 5, hoàn thiện Mục 7 và bảo đảm không còn placeholder [...] của mẫu.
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

REPORT_VERSION = "1.1"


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


def _replace_matching_para(body: ET.Element, prefix_or_token: str, new_text: str) -> bool:
    for p in body.findall("w:p", NS):
        if prefix_or_token in _para_text(p):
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

    passed = int(summary["PASSED"])
    failed = int(summary["FAILED"])
    blocked = int(summary["BLOCKED"])
    skipped = int(summary["SKIPPED"])
    not_run = int(summary["NOT_RUN"])
    total = int(summary["total"])
    total_rows = len(rows)
    retest_rows = total_rows - total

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

    # Thay thế toàn bộ 10+ đoạn hướng dẫn trong ngoặc vuông của mẫu và xóa dòng hướng dẫn cuối
    replacements = [
        (
            "[Tên tính năng hoặc hạng mục được kiểm thử]",
            f"OOP-63 (kiểm chứng OOP-41, PR #58): svc-iot-device — lệnh rơ-le, mặt nạ kênh SET_MASK và ACK ({run_id})",
        ),
        (
            "[Nêu kết quả chính",
            f"Đã hoàn tất thực thi {total}/{total} ca kiểm thử (tổng {total_rows} dòng CSV gồm {retest_rows} dòng kiểm thử lại) "
            f"cho OOP-63 kiểm chứng OOP-41 (PR #58, commit {build_sha[:12]}…) trên cụm Docker Compose cô lập LOCAL với bộ giả lập OOP-36: "
            f"{passed} PASSED, {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED, {not_run} NOT_RUN. "
            "Đề xuất: chốt hồ sơ ở trạng thái PENDING chờ rà soát chéo; 5 ca FAILED (4 ca cùng nguyên nhân gốc thiếu consumer "
            "device.sensor-mask.applied trong svc-pond-config, 1 ca lệch tài liệu POND.md vs openapi.yaml) được chuyển sang Sprint 4 "
            "theo quy trình tuần, không tạo Bug Jira trong Sprint 3. Báo cáo không xác nhận sẵn sàng production.",
        ),
        (
            "[Tỷ lệ đạt =",
            f"Tỷ lệ đạt = {passed} / ({passed} + {failed}) = {summary['pass_rate']}; "
            f"Tỷ lệ đã kết luận = ({passed} + {failed}) / {total} = {summary['concluded_rate']}; "
            f"BLOCKED = {blocked}, SKIPPED = {skipped}, NOT_RUN = {not_run}. "
            f"Số liệu tính trên lần kết luận mới nhất của từng ca ({total} ca trong {total_rows} dòng CSV). "
            "Giới hạn bằng chứng: chạy trên bộ giả lập phần cứng OOP-36, chưa thử trên rơ-le và đầu dò vật lý (Sprint 4/5).",
        ),
        (
            "[Mô tả phạm vi đã kiểm tra",
            "Trong phạm vi: lệnh điều khiển rơ-le thủ công PUMP/AERATOR (POST /api/v1/ponds/{pondId}/relays/{relay}), "
            "lệnh SET_MASK khi đổi isSamplingEnabled, đồng bộ bù mặt nạ khi bo offline / đổi ý nhiều lần / restart hai service, "
            "xử lý ACK và timeout 3 giây qua WebSocket /ws/v1/ponds/{pondId}/live, unit test 16 tổ hợp adcMask (JUnit 5 JDK 21), "
            "độ trễ 20 lệnh liên tiếp (TC-OOP41-01) và bỏ qua ACK mang commandId cũ (TC-OOP41-02). "
            "Ngoài phạm vi: lệnh cho ăn (Sprint 5), lịch hẹn giờ rơ-le và rơ-le thật (Sprint 4), công tắc trên web (OOP-45). "
            "Căn cứ: SRS (FR-DEV-001, FR-POND-003, NFR-PERF-001), POND.md, DEV.md, contracts/openapi.yaml và contracts/asyncapi.yaml bản PR #58.",
        ),
        (
            "[Lịch sử sửa đổi",
            f"Lịch sử sửa đổi: v1.0 ({report_date}, {tester}) — phát hành lượt chạy đầu RUN-20270101-01 ({total} ca, 11 ảnh PNG). "
            f"v1.1 ({report_date}, {tester}) — xử lý phản hồi rà soát PR #48: thêm dòng lịch sử lỗi JAVA_HOME của TC-POND-06.02, "
            "chạy lại đủ 5 phút (300 giây) cho TC-DEV-01.06 (thêm dòng CSV mới và ảnh chụp PowerShell), sửa Test_Case_Version = 1.1 cho "
            "TC-DEV-01.01/01.03/01.06, bổ sung ảnh hưởng lỗi ở Bảng 5, hoàn thiện Mục 7, xóa toàn bộ placeholder mẫu, "
            "cố định byte CRLF bằng .gitattributes cho SHA256SUMS.json và sửa CI (.github/workflows/oop63-verification.yml).",
        ),
        (
            "[Mô tả ngắn phương pháp",
            "Phương pháp: chạy cụm Docker Compose cô lập (aquacare-oop63) sao chép từ bản checkout PR #58 sang thư mục tạm để không sửa repo nguồn; "
            "sinh ngẫu nhiên mật khẩu DB/RabbitMQ/MQTT/seed user và cặp khóa RSA-2048 JWT mỗi lượt; theo dõi MQTT đúng ACL Mosquitto, "
            "RabbitMQ Management API (queue tạm qa.oop63.events), PostgreSQL và WebSocket trực tiếp qua Kong; "
            "kết hợp kiểm chứng giao diện thật qua Brave (ws-monitor.html), PowerShell và Postman. "
            "Sau khi hoàn tất, dọn sạch container/volume/tệp chứa khóa tạm; mọi JWT/mật khẩu đều bị che trong ảnh và log.",
        ),
        (
            "[Thêm dòng theo phạm vi task",
            f"Bảng 4 liệt kê đầy đủ {total_rows} dòng khớp 1:1 với test-results.csv ({total} kết luận mới nhất + {retest_rows} dòng lịch sử lượt đầu trước khi retest: "
            "TC-POND-06.02 lỗi JAVA_HOME và TC-DEV-01.06 chưa chờ đủ 5 phút). Không đánh dấu PASSED cho bước chưa chạy.",
        ),
        (
            "[Nếu không phát hiện lỗi",
            "Phân loại rõ 3 nhóm trong Bảng 5: (1) lỗi sản phẩm / đồng bộ chéo service (TC-POND-06.01, 07.01, 07.02, 07.04); "
            "(2) sai lệch tài liệu đặc tả vs hợp đồng API (TC-POND-06.07); (3) lỗi môi trường/quy trình ở lượt đầu đã chạy lại đạt "
            "(TC-POND-06.02 do JAVA_HOME=jdk-26.0.2 và TC-DEV-01.06 lượt đầu chưa chờ đủ 5 phút). Không tạo Bug Jira trong Sprint 3.",
        ),
        (
            "[Đặt ảnh ngay dưới đoạn phân tích",
            f"Toàn bộ {len(png_files)} ảnh chụp màn hình PNG thật của lượt chạy hiện tại (Brave, PowerShell, Postman) được nhúng ở Phụ lục A "
            "với mã ca, tên tệp, tiền tố SHA-256 và ngày chụp. Không tái sử dụng ảnh từ đợt chạy khác; đã kiểm tra che/ẩn hoàn toàn JWT, mật khẩu và tab cá nhân.",
        ),
        (
            "[Đối chiếu tiêu chí hoàn tất",
            "Đối chiếu tiêu chí hoàn tất task OOP-63:\n"
            "• Đủ 16/16 ca theo mô tả Jira (7 ca mặt nạ kênh, 7 ca rơ-le bơm/sục khí, 2 ca viết thêm TC-OOP41-01/02): ĐẠT.\n"
            "• TC-DEV-01.06 chờ đủ 5 phút (300 giây) trước khi bật lại GL-NODE và lưu dòng CSV retest dẫn Execution_ID cũ: ĐẠT.\n"
            "• TC-POND-06.02 giữ nguyên dòng lượt đầu lỗi JAVA_HOME và thêm dòng retest JDK 21: ĐẠT.\n"
            "• Test_Case_Version khớp POND.md / DEV.md (1.1 cho TC-DEV-01.01, 01.03, 01.06): ĐẠT.\n"
            "• Không sửa mã sản phẩm (aquacare-oosd sạch), không sửa docs/testing/test-results.csv chung, không tạo Bug Jira trong Sprint 3: ĐẠT.\n"
            "• CI oop63-verification.yml truyền --plan, --known-failed và trả mã lỗi khác 0 khi có lỗi ngoài allowlist/error/skip/chưa chạy: ĐẠT.\n"
            "• Còn mở trước khi đóng task: chờ rà soát chéo từ Test Lead (ThaiDevv) trên PR #48 và duyệt 2 ca viết thêm TC-OOP41-01/02; 5 ca FAILED chuyển sang Sprint 4.",
        ),
        (
            "[Liên kết CSV",
            f"Hồ sơ bàn giao: CSV `docs/testing/sprint-3/oop-63/{run_id}/test-results.csv`; "
            f"bằng chứng `docs/testing/sprint-3/oop-63/{run_id}/` (kèm `SHA256SUMS.json`, `bugs/`, `unittest.log`, {len(log_files)} log, {len(png_files)} ảnh PNG); "
            "mã kiểm thử `tests/sprint-3/oop-63/` và `services/svc-iot-device/src/test/`; "
            "CI `.github/workflows/oop63-verification.yml`; PR `https://github.com/ThaiDevv/Aquacare-Test/pull/48` (base `sprint-3`). "
            "Trạng thái rà soát hiện tại: PENDING (chưa phê duyệt). Không tạo Bug Jira trong Sprint 3.",
        ),
        (
            "[Kế hoạch kiểm thử",
            "Tài liệu tham chiếu: `docs/testing/sprint-3/oop-63/ke-hoach.json`, `docs/testing/test-cases/POND.md`, "
            "`docs/testing/test-cases/DEV.md`, `docs/testing/README.md`, `docs/testing/WEEKLY-PLAN.md`, "
            "`ngnsusinn/aquacare-oosd` PR #58 (`13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`), "
            "`contracts/openapi.yaml`, `contracts/asyncapi.yaml` và Jira `OOP-63` / `OOP-41`.",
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
            ["Mã tài liệu / task", "OOP-63 (kiểm chứng OOP-41, PR #58)"],
            ["Phiên bản / ngày", f"{REPORT_VERSION} — {report_date}"],
            ["Đợt chạy / Sprint", f"{run_id} — Sprint 3"],
            ["Người lập / chạy", tester],
            ["Người rà soát / trạng thái", "Chưa rà soát — PENDING"],
        ],
        font_sz=17,
        spacing_val=35,
    )

    # Bảng 2: Tổng hợp số liệu (tính trên lần kết luận mới nhất của 16 ca)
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
            ["Build / commit", f"ngnsusinn/aquacare-oosd PR #58 merged sprint-3: {build_sha}"],
            ["Môi trường / dữ liệu", f"{env_name} (Docker Compose cô lập aquacare-oop63 & aquacare-oop63-r2); dữ liệu giả lập AquaCare (GL-NODE OOP-36, mật khẩu/JWT sinh ngẫu nhiên mỗi lượt, đã che trong ảnh và log)"],
            ["Nền tảng / công cụ", platform],
            ["Phụ thuộc / cấu hình", "Kong 3.8, PostgreSQL 15 + pgvector, RabbitMQ 3.13, Mosquitto 2.0, svc-identity, svc-pond-config, svc-iot-device (PR #58), timeout ACK 3000 ms, timeout offline 90 s (mặc định), chờ reconnect TC-DEV-01.06 đủ 300 s"],
            ["Thời gian / thực hiện", f"Bắt đầu lượt chạy: {created_at}; chế độ HYBRID (harness tự động + xác minh GUI Brave / PowerShell / Postman); {total_rows} dòng CSV ({total} ca duy nhất + {retest_rows} lượt retest)"],
        ],
        font_sz=16,
        spacing_val=30,
    )

    # Bảng 4: Kết quả theo ca kiểm thử (1:1 với toàn bộ dòng CSV)
    t4_rows = []
    for r in rows:
        t4_rows.append(
            [
                f"{r['Test_Case_ID']} (v{r['Test_Case_Version']})\n{r['Execution_ID']}\n{r['Requirement_IDs']}",
                f"{r['Test_Case_Title']}\nDữ liệu: {r['Test_Data'][:160]}\nKỳ vọng: {r['Expected_Result'][:200]}",
                r["Actual_Result"],
                f"{r['Status']}\n({r['Execution_Mode']})\n{r['Evidence_URLs'].replace(';', '\n')}",
            ]
        )
    _populate_table(tables[3], t4_rows, font_sz=13, spacing_val=20)

    # Bảng 5: Lỗi, phụ thuộc và kiểm thử lại (nêu rõ ảnh hưởng từng lỗi)
    impacts = {
        "TC-POND-06.01": (
            "Lỗi sản phẩm (đồng bộ chéo service, OOP-37 / OOP-41)",
            "Ảnh hưởng: Sau khi người dùng tắt kênh TDS và bo đã xác nhận ACK APPLIED (iot_device_schema.device_runtime_states = SYNCED, active_adc_mask=13), API GET /api/v1/ponds/{AO-A} và giao diện web vẫn hiển thị PENDING_SYNC vô hạn do svc-pond-config chưa có consumer cho sự kiện device.sensor-mask.applied. Gây nhầm lẫn trạng thái đồng bộ phần cứng cho người nuôi.",
            "Giữ FAILED; không tạo Bug Jira trong Sprint 3. Test Lead gom vào báo cáo tuần 3 để tạo task bổ sung consumer ở Sprint 4.",
        ),
        "TC-POND-07.01": (
            "Lỗi sản phẩm (cùng nguyên nhân gốc TC-POND-06.01)",
            "Ảnh hưởng: Khi bo từ OFFLINE nối lại mạng, lệnh SET_MASK(13) được gửi tự động và DB thiết bị chuyển SYNCED thành công, nhưng API GET /ponds/{AO-A} vẫn giữ PENDING_SYNC nên người dùng không biết cấu hình đã áp dụng xuống bo hay chưa.",
            "Giữ FAILED; gộp chung nguyên nhân gốc với TC-POND-06.01 để sửa ở Sprint 4.",
        ),
        "TC-POND-07.02": (
            "Lỗi sản phẩm (cùng nguyên nhân gốc TC-POND-06.01)",
            "Ảnh hưởng: Chuỗi 3 thay đổi khi offline hội tụ đúng mặt nạ cuối adcMask=7 trên GL-NODE và iot_device_schema, nhưng GET /ponds/{AO-A} vẫn giữ cả TDS và LEVEL ở trạng thái PENDING_SYNC thay vì APPLIED.",
            "Giữ FAILED; gộp chung nguyên nhân gốc với TC-POND-06.01 để sửa ở Sprint 4.",
        ),
        "TC-POND-07.04": (
            "Lỗi sản phẩm (cùng nguyên nhân gốc TC-POND-06.01)",
            "Ảnh hưởng: Sau khi restart cả svc-iot-device và svc-pond-config rồi nối lại bo, lệnh chờ SET_MASK(13) vẫn không bị mất và áp dụng đúng xuống bo, nhưng GET /ponds/{AO-A} vẫn giữ PENDING_SYNC.",
            "Giữ FAILED; gộp chung nguyên nhân gốc với TC-POND-06.01 để sửa ở Sprint 4.",
        ),
        "TC-POND-06.07": (
            "Sai lệch tài liệu đặc tả vs hợp đồng API (POND.md / OOP-37)",
            "Ảnh hưởng: Tài liệu POND.md v1.0 mô tả tắt kênh khi ao chưa gắn bo trả 200 PENDING_SYNC và tự đồng bộ khi gắn MAC sau; trong khi contracts/openapi.yaml PR #58 và PondService.java chủ động trả 409 NO_BOUND_DEVICE (0 lệnh MQTT). Gây lệch tiêu chí nghiệm thu giữa đội QA và đội phát triển.",
            "Giữ FAILED; cần Test Lead và Product chốt lại 1 hành vi thống nhất ở Sprint 4 (cập nhật POND.md hoặc đổi mã HTTP dịch vụ).",
        ),
    }
    t5_rows: list[list[str]] = []
    for bf in bug_files:
        tc_id = bf.stem
        kind, impact, action = impacts.get(
            tc_id,
            ("Lỗi sản phẩm", f"Ảnh hưởng: xem chi tiết trong {run_id}/bugs/{bf.name}.", "Giữ FAILED; xử lý ở Sprint 4."),
        )
        t5_rows.append([f"{tc_id}\n({kind})", f"{impact}\nBằng chứng: {run_id}/bugs/{bf.name}", action])
    t5_rows.append([
        "TC-POND-06.02\n(Lỗi môi trường + Retest)",
        "Ảnh hưởng: Lượt chạy đầu (EXE-OOP-63-20270101-01-0002) thất bại do biến môi trường JAVA_HOME trên máy Windows trỏ JDK 26 thay vì JDK 21 nên Maven dừng trước khi chạy JUnit 5. Không phải lỗi sản phẩm.",
        "Đã cố định JDK 21 (ms-21.0.12) + tham số Surefire trong harness; giữ dòng FAILED cũ và bổ sung dòng retest EXE-OOP-63-20270101-01-0017 đạt 16/16 (PASSED).",
    ])
    t5_rows.append([
        "TC-DEV-01.06\n(Bổ sung đủ bước + Retest)",
        "Ảnh hưởng: Lượt chạy đầu (EXE-OOP-63-20270101-01-0012) bật lại GL-NODE sớm sau vài giây thay vì chờ đủ 5 phút (300 giây) theo đặc tả DEV.md v1.1.",
        "Đã chạy lại đầy đủ 300 giây chờ trước khi bật lại GL-NODE trên cụm cô lập PR #58; giữ dòng cũ và bổ sung dòng retest EXE-OOP-63-20270101-01-0018 đạt (PASSED), kèm log 04-retest-5min.log và ảnh PowerShell.",
    ])
    t5_rows.append([
        "Ngoài phạm vi\n(Phụ thuộc sprint sau)",
        "Ảnh hưởng: Không kiểm tra rơ-le vật lý, lệnh cho ăn (Sprint 5), lịch hẹn giờ rơ-le (Sprint 4) và công tắc web (OOP-45).",
        "Kiểm chứng ở các task tương ứng (OOP-71, Sprint 4/5).",
    ])
    _populate_table(tables[4], t5_rows, font_sz=14, spacing_val=24)

    # Bảng 6: Bằng chứng và khả năng truy vết
    t6_rows: list[list[str]] = []
    ev_idx = 1
    for mf_name in ("run.json", "summary.json", "steps.jsonl", "test-results.csv", "unittest.log"):
        mf = run_dir / mf_name
        if mf.exists():
            rel = mf.relative_to(run_dir).as_posix()
            digest = sha_map.get(rel, _sha256_file(mf))[:12]
            t6_rows.append([f"EV-{ev_idx:02d}", f"{run_id}/{rel}\nsha256:{digest}…", "Hồ sơ lượt chạy / dữ liệu truy vết JSON/CSV/unittest"])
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
    _populate_table(tables[5], t6_rows, font_sz=13, spacing_val=20)

    # Bảng 7: Mục rà soát
    _populate_table(
        tables[6],
        [
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát", "Chưa rà soát"],
            ["Ngày rà soát", "Chưa rà soát"],
            ["Ghi chú rà soát", "Đang chờ Test Lead (ThaiDevv) rà soát lại PR #48 sau khi bổ sung retest 5 phút TC-DEV-01.06, lịch sử lượt đầu TC-POND-06.02, sửa CI (--plan & exit code), cập nhật Test_Case_Version, hoàn thiện báo cáo Word và cố định CRLF/hash."],
        ],
        font_sz=15,
        spacing_val=28,
    )

    # Nhúng toàn bộ ảnh PNG vào Phụ lục A
    rels_root = ET.fromstring(rels_xml)
    ct_root = ET.fromstring(ct_xml)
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

    append_before_sect(
        _make_text_para(
            "Phụ lục A — Ảnh chụp màn hình bằng chứng (Dữ liệu giả lập AquaCare)",
            bold=True,
            size_half_pt=24,
            keep_next=True,
            space_before=180,
            space_after=80,
        )
    )

    media_blobs: dict[str, bytes] = {}
    doc_pr_id = 100
    max_width_emu = 5_760_000
    max_height_emu = 3_900_000

    for fig_no, pf in enumerate(png_files, start=1):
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
        append_before_sect(
            _make_text_para(
                f"Hình {fig_no}: {pf.parent.name} — {pf.name} (nguồn: {run_id}/{rel}, sha256: {digest}…, ngày: {report_date})",
                size_half_pt=16,
                space_before=10,
                space_after=100,
            )
        )

    footer_root = ET.fromstring(footer_xml)
    for t in footer_root.findall(".//w:t", NS):
        if t.text:
            t.text = t.text.replace("[Mã task]", "OOP-63").replace("[Phiên bản]", REPORT_VERSION)

    # Kiểm tra cứng: không để sót bất kỳ đoạn hướng dẫn mẫu [...] nào trong tài liệu
    all_paras_text = "\n".join(_para_text(p) for p in body.findall(".//w:p", NS))
    footer_text = "".join(t.text or "" for t in footer_root.findall(".//w:t", NS))
    leftover_brackets = [
        m
        for m in re.findall(r"\[[^\]]{12,}\]", all_paras_text + "\n" + footer_text)
        if not m.startswith("[\"")
    ]
    assert not leftover_brackets, f"Còn placeholder mẫu trong REPORT.docx: {leftover_brackets}"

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
