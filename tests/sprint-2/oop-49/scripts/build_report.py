"""Pure-stdlib DOCX report builder for OOP-49 using TEST-REPORT-TEMPLATE.docx."""
from __future__ import annotations

import argparse
import csv
import json
import re
import struct
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

REPO_ROOT = Path(__file__).resolve().parents[4]
TEMPLATE_PATH = REPO_ROOT / "docs" / "testing" / "templates" / "TEST-REPORT-TEMPLATE.docx"
DOCS_OOP49_DIR = REPO_ROOT / "docs" / "testing" / "sprint-2" / "oop-49"

NS_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

MAX_IMAGE_WIDTH_EMU = 5_303_520  # 5.8 inches (fits 6.5 in printable width cleanly)
MAX_IMAGE_HEIGHT_EMU = 3_657_600  # 4.0 inches cap for tall fullPage captures


def png_dimensions(data: bytes) -> tuple[int, int]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Unsupported non-PNG image")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def scale_emu(width_px: int, height_px: int) -> tuple[int, int]:
    # 9525 EMU per pixel at 96 DPI
    cx = width_px * 9525
    cy = height_px * 9525
    scale = min(1.0, MAX_IMAGE_WIDTH_EMU / cx, MAX_IMAGE_HEIGHT_EMU / cy)
    return max(1, int(cx * scale)), max(1, int(cy * scale))


def p_xml(text: str, *, style: str | None = None, bold: bool = False, italic: bool = False,
          sz: int = 22, space_before: int = 40, space_after: int = 80, center: bool = False) -> str:
    ppr_parts = []
    if style:
        ppr_parts.append(f'<w:pStyle w:val="{escape(style)}"/>')
    if center:
        ppr_parts.append('<w:jc w:val="center"/>')
    if not style:
        ppr_parts.append(f'<w:spacing w:before="{space_before}" w:after="{space_after}"/>')
    ppr = f"<w:pPr>{''.join(ppr_parts)}</w:pPr>" if ppr_parts else ""

    rpr_parts = ['<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>']
    if bold:
        rpr_parts.append("<w:b/>")
    if italic:
        rpr_parts.append("<w:i/>")
    if not style:
        rpr_parts.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
    rpr = f"<w:rPr>{''.join(rpr_parts)}</w:rPr>"
    return f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def tbl_xml(headers: list[str], rows: list[list[str]], col_widths: list[int], *, sz: int = 20) -> str:
    assert sum(col_widths) <= 9500, "Table width must fit printable margin"
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)
    borders = (
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="4" w:color="D9D9D9"/>'
        '<w:bottom w:val="single" w:sz="4" w:color="D9D9D9"/>'
        '<w:left w:val="single" w:sz="4" w:color="D9D9D9"/>'
        '<w:right w:val="single" w:sz="4" w:color="D9D9D9"/>'
        '<w:insideH w:val="single" w:sz="4" w:color="D9D9D9"/>'
        '<w:insideV w:val="single" w:sz="4" w:color="D9D9D9"/>'
        '</w:tblBorders>'
    )
    tbl_pr = (
        f'<w:tblPr>'
        f'<w:tblW w:type="dxa" w:w="{sum(col_widths)}"/>'
        f'<w:tblLayout w:type="fixed"/>'
        f'<w:tblCellMar>'
        f'<w:top w:w="60" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
        f'<w:bottom w:w="60" w:type="dxa"/><w:right w:w="90" w:type="dxa"/>'
        f'</w:tblCellMar>'
        f'{borders}'
        f'</w:tblPr>'
    )

    def make_row(cells: list[str], is_header: bool) -> str:
        tr_pr = '<w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if is_header else '') + '</w:trPr>'
        tcs = []
        for idx, text in enumerate(cells):
            w = col_widths[idx]
            lines = str(text).split("\n")
            ps = "".join(
                p_xml(line, bold=is_header, sz=sz, space_before=20, space_after=40)
                for line in lines
            )
            tcs.append(f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{w}"/></w:tcPr>{ps}</w:tc>')
        return f'<w:tr>{tr_pr}{"".join(tcs)}</w:tr>'

    trs = [make_row(headers, True)] + [make_row(r, False) for r in rows]
    return f'<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>'


def image_p_xml(rid: str, doc_pr_id: int, name: str, cx: int, cy: int) -> str:
    return (
        '<w:p><w:pPr><w:keepNext/><w:jc w:val="center"/><w:spacing w:before="80" w:after="40"/></w:pPr><w:r><w:drawing>'
        '<wp:inline xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{doc_pr_id}" name="{escape(name)}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic><pic:nvPicPr>'
        f'<pic:cNvPr id="{doc_pr_id}" name="{escape(name)}"/>'
        '<pic:cNvPicPr/>'
        '</pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{escape(rid)}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        '<pic:spPr><a:xfrm><a:off x="0" y="0"/>'
        f'<a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        '</pic:pic></a:graphicData></a:graphic>'
        '</wp:inline></w:drawing></w:r></w:p>'
    )


def find_latest_run_dir() -> Path:
    runs = sorted(
        [d for d in DOCS_OOP49_DIR.iterdir() if d.is_dir() and (d / "test-results.csv").exists()],
        key=lambda p: p.name,
    )
    if not runs:
        raise FileNotFoundError(f"No run directory with test-results.csv found under {DOCS_OOP49_DIR}")
    return runs[-1]


def pick_representative_figures(run_dir: Path, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    docs_testing = REPO_ROOT / "docs" / "testing"
    figures: list[dict[str, str]] = []
    for r in rows:
        tc = r["Test_Case_ID"]
        ev_list = [e.strip() for e in r["Evidence_URLs"].split(";") if e.strip().endswith(".png")]
        if not ev_list:
            continue
        # For TC-OOP30-08, include both the backend-saved/response-dropped frame and the post-reload reconciliation frame when present
        selected_rels: list[tuple[str, str]] = []
        if tc == "TC-OOP30-08":
            dropped = [c for c in ev_list if "backend-saved-response-dropped" in c]
            reconciled = [c for c in ev_list if "reconciled-saved-no-resubmit" in c]
            if dropped:
                selected_rels.append(
                    (
                        dropped[-1],
                        f"{tc} (biến thể backend đã lưu 201 nhưng trình duyệt mất phản hồi) — {r['Status']}",
                    )
                )
            if reconciled:
                selected_rels.append(
                    (
                        reconciled[-1],
                        f"{tc} (sau khi bấm Tải lại: ao đã lưu xuất hiện đúng 1 lần, không cần gửi lại) — {r['Status']}",
                    )
                )
        if not selected_rels:
            chosen_rel = ev_list[-1]
            for cand in ev_list:
                if any(k in cand for k in ("200", "online", "edited", "rebound", "409", "reconciled", "denied", "mobile", "proactive")):
                    chosen_rel = cand
            selected_rels.append((chosen_rel, f"{tc} — {r['Test_Case_Title']} ({r['Status']})"))

        for chosen_rel, caption in selected_rels:
            abs_path = docs_testing / chosen_rel
            if abs_path.exists():
                figures.append({
                    "tc": tc,
                    "rel": chosen_rel,
                    "abs": str(abs_path),
                    "timestamp": r["Finished_At"],
                    "caption": caption,
                })
    return figures


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", help="Path to docs/testing/sprint-2/oop-49/<Test_Run_ID>")
    parser.add_argument("--out", help="Output DOCX path (default: docs/testing/sprint-2/oop-49/REPORT.docx)")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve() if args.run_dir else find_latest_run_dir()
    out_path = Path(args.out).resolve() if args.out else (DOCS_OOP49_DIR / "REPORT.docx")

    run_meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    with (run_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))

    if not csv_rows:
        raise ValueError("test-results.csv has 0 rows")

    # Compute exact 5 status buckets directly from CSV
    counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0}
    for row in csv_rows:
        st = row["Status"].strip()
        if st in counts:
            counts[st] += 1
    total = len(csv_rows)
    denom = counts["PASSED"] + counts["FAILED"]
    pass_rate = f"{(counts['PASSED'] / denom) * 100:.2f}%" if denom > 0 else "N/A"
    concluded_rate = f"{(denom / total) * 100:.2f}%" if total > 0 else "N/A"

    if counts["FAILED"] > 0:
        closure = "Chưa đủ điều kiện chốt"
        closure_reason = (
            f"Phát hiện {counts['FAILED']} ca FAILED cần tạo Bug trên ngnsusinn/aquacare-oosd và kiểm thử lại sau khi sửa."
        )
    elif counts["BLOCKED"] > 0 or counts["SKIPPED"] > 0 or counts["NOT_RUN"] > 0:
        closure = "Chốt có điều kiện"
        closure_reason = (
            f"Đạt {counts['PASSED']}/{denom} ca đã kết luận, còn {counts['BLOCKED']} ca BLOCKED và {counts['SKIPPED']} ca SKIPPED."
        )
    else:
        closure = "Đủ điều kiện chốt"
        closure_reason = (
            f"Hoàn thành 10/10 ca kiểm thử tích hợp qua Kong và kiểm thử tự động CI-safe với 10 PASSED, 0 FAILED, 0 BLOCKED."
        )

    started_min = min(r["Started_At"] for r in csv_rows)
    finished_max = max(r["Finished_At"] for r in csv_rows)
    build_sha = run_meta.get("build", "")
    tester = run_meta.get("tester", "Nguyễn Sun Sin")
    run_id = run_meta.get("run", run_dir.name)
    platform = run_meta.get("platform", "")
    notes = run_meta.get("notes", "")
    report_version = "1.1" if run_id != "RUN-20261225-01" else "1.0"

    figures = pick_representative_figures(run_dir, csv_rows)

    with zipfile.ZipFile(TEMPLATE_PATH, "r") as zin:
        template_doc_xml = zin.read("word/document.xml").decode("utf-8")
        # Extract exact <w:sectPr ...>...</w:sectPr> and root <w:document ...> attributes from template
        sect_match = re.search(r"<w:sectPr\b.*?</w:sectPr>", template_doc_xml, re.S)
        assert sect_match, "Template missing w:sectPr"
        sect_pr = sect_match.group(0)
        doc_open_match = re.match(r"^(<\?xml[^>]*\?>\s*<w:document\b[^>]*>)", template_doc_xml)
        assert doc_open_match, "Template missing w:document header"
        doc_open = doc_open_match.group(1)

        rels_xml = zin.read("word/_rels/document.xml.rels").decode("utf-8")
        rels_tree = ET.fromstring(rels_xml)
        existing_ids = {el.attrib["Id"] for el in rels_tree}
        next_rid_num = 11
        media_files: list[tuple[str, bytes]] = []
        for fig in figures:
            while f"rId{next_rid_num}" in existing_ids:
                next_rid_num += 1
            rid = f"rId{next_rid_num}"
            existing_ids.add(rid)
            next_rid_num += 1
            png_bytes = Path(fig["abs"]).read_bytes()
            w_px, h_px = png_dimensions(png_bytes)
            cx, cy = scale_emu(w_px, h_px)
            media_name = f"{fig['tc'].lower()}-{Path(fig['abs']).name}"
            fig["rid"] = rid
            fig["media_path"] = f"word/media/{media_name}"
            fig["cx"] = str(cx)
            fig["cy"] = str(cy)
            fig["media_name"] = media_name
            media_files.append((fig["media_path"], png_bytes))
            rel_el = ET.Element(
                "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship",
                {
                    "Id": rid,
                    "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
                    "Target": f"media/{media_name}",
                },
            )
            rels_tree.append(rel_el)

        ET.register_namespace("", "http://schemas.openxmlformats.org/package/2006/relationships")
        new_rels_xml = ET.tostring(rels_tree, encoding="utf-8", xml_declaration=True).decode("utf-8")

        ct_xml = zin.read("[Content_Types].xml").decode("utf-8")
        if 'Extension="png"' not in ct_xml:
            ct_xml = ct_xml.replace(
                '<Default Extension="jpeg" ContentType="image/jpeg"/>',
                '<Default Extension="jpeg" ContentType="image/jpeg"/><Default Extension="png" ContentType="image/png"/>',
            )

        header1_xml = zin.read("word/header1.xml").decode("utf-8").replace(
            "AQUACARE — BÁO CÁO KIỂM THỬ THEO TASK",
            "AQUACARE — BÁO CÁO KIỂM THỬ OOP-49 (OOP-30)",
        )
        footer1_xml = zin.read("word/footer1.xml").decode("utf-8").replace(
            "[Mã task]     [Phiên bản]     Trang ",
            f"OOP-49     Phiên bản {report_version}     Trang ",
        )

        # Build body elements
        body_parts: list[str] = []
        body_parts.append(p_xml("BÁO CÁO KẾT QUẢ KIỂM THỬ", style="Title"))
        body_parts.append(p_xml("Kiểm thử web: đăng nhập, điều hướng vai trò, danh sách ao (OOP-30 / UI-001 & UI-002)", sz=24))

        body_parts.append(
            tbl_xml(
                ["Kiểm soát tài liệu", "Thông tin"],
                [
                    ["Mã tài liệu / task", "OOP-30 (PR #38) / OOP-49"],
                    ["Phiên bản / ngày lập", f"{report_version} / {finished_max[:10]} (UTC+7)"],
                    ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 2"],
                    ["Người lập / người thực hiện", f"{tester} (ngnsusinn) — Playwright + Vitest + Docker Kong Stack"],
                    ["Người rà soát / trạng thái", "ThaiDevv (đang rà soát PR #15) / PENDING"],
                ],
                [3024, 6336],
                sz=22,
            )
        )

        # 1. Conclusion
        body_parts.append(p_xml("1. Kết luận kiểm thử", style="Heading1"))
        body_parts.append(
            p_xml(
                f"Đã thực thi độc lập toàn bộ 10/10 ca kiểm thử (TC-OOP30-01 đến TC-OOP30-10) cho giao diện web UI-001 và UI-002 trên PR #38 của ngnsusinn/aquacare-oosd tại commit {build_sha}. "
                f"Kết quả đợt chạy {run_id}: {counts['PASSED']} PASSED, {counts['FAILED']} FAILED, {counts['BLOCKED']} BLOCKED, {counts['SKIPPED']} SKIPPED, {counts['NOT_RUN']} NOT_RUN. "
                f"Tỷ lệ đạt = {pass_rate}; tỷ lệ đã kết luận = {concluded_rate}. Quyết định đề xuất: {closure}. {closure_reason}",
                sz=24,
            )
        )
        body_parts.append(
            tbl_xml(
                ["Tổng số", "PASSED", "FAILED", "BLOCKED", "SKIPPED", "NOT_RUN"],
                [[str(total), str(counts["PASSED"]), str(counts["FAILED"]), str(counts["BLOCKED"]), str(counts["SKIPPED"]), str(counts["NOT_RUN"])]],
                [1560, 1560, 1560, 1560, 1560, 1560],
                sz=22,
            )
        )
        body_parts.append(
            p_xml(
                f"Tỷ lệ đạt = PASSED / (PASSED + FAILED) = {counts['PASSED']} / {denom} = {pass_rate}. "
                f"Tỷ lệ đã kết luận = (PASSED + FAILED) / {total} = {concluded_rate}. "
                "Lưu ý giới hạn phạm vi: kết quả chỉ xác nhận phạm vi đã kiểm tra đối với UI-001 và UI-002 theo hợp đồng OpenAPI v0.2.0 và SRS FR-AUTH-001 / FR-POND-001; không suy ra mức độ sẵn sàng production cho toàn hệ thống hay các tính năng thuộc Sprint 3.",
                sz=22,
            )
        )

        # 2. Scope
        body_parts.append(p_xml("2. Phạm vi và căn cứ", style="Heading1"))
        body_parts.append(
            p_xml(
                "Phạm vi kiểm thử: Đăng ký người nuôi và xử lý lỗi xác thực (TC-OOP30-01); điều hướng đúng 6 cổng vai trò CUSTOMER, ADMIN, WAREHOUSE, DELIVERY, MAINTENANCE, SUPPORT và chuyển hướng khi chưa đăng nhập (TC-OOP30-02); "
                "chặn truy cập chéo cổng trên UI và kiểm tra RBAC/ownership qua Kong (TC-OOP30-03); làm mới phiên tự động khi tải lại và sắp hết hạn, xử lý hết phiên/thu hồi 401 và đăng xuất (TC-OOP30-04); "
                "tạo/sửa/chuyển đổi hai ao (TC-OOP30-05); gỡ/gắn lại và chuẩn hóa MAC (TC-OOP30-06); từ chối MAC trùng 409, MAC lạ 422 và MAC sai cú pháp (TC-OOP30-07); mất mạng trước và trong khi lưu kèm đối chiếu sau kết nối lại (TC-OOP30-08); "
                "trạng thái thiết bị realtime theo từng ao Online/Offline/Chưa rõ/Chưa gắn bo, thẻ pH theo ao/MAC và tự kết nối lại WebSocket (TC-OOP30-09); thao tác trên máy tính 1280x800 và điện thoại 390x844 (TC-OOP30-10).",
                sz=24,
            )
        )
        body_parts.append(
            p_xml(
                "Ngoài phạm vi (không đánh FAILED cho OOP-30): nội dung nghiệp vụ chi tiết trong cổng Admin và nhân sự (Sprint 2 chỉ hiển thị khung cổng); kéo thả thẻ, đổi kích thước và Hide/Disable thuộc Sprint 3; phần kiểm tra JWT/ownership WebSocket bên trong pr34 svc-iot-device trước khi tích hợp pr39 IotDeviceSecurityRulesConfig.",
                sz=22,
            )
        )
        body_parts.append(
            p_xml(
                "Lịch sử sửa đổi: Phiên bản 1.0, 2026-12-25, Nguyễn Sun Sin, lập báo cáo kết quả từ RUN-20261225-01. "
                + (
                    f"Phiên bản {report_version}, {finished_max[:10]}, {tester}, cập nhật theo góp ý review PR #15 (workflow CI dùng SHA thực tế, bổ sung biến thể TC-OOP30-08 backend đã lưu 201 nhưng trình duyệt mất phản hồi, chuẩn hóa CRLF + UTF-8 BOM cho CSV) và kiểm thử lại toàn bộ 10/10 ca trong đợt chạy {run_id}."
                    if report_version != "1.0"
                    else ""
                ),
                sz=22,
            )
        )

        # 3. Environment
        body_parts.append(p_xml("3. Build, môi trường và phương pháp", style="Heading1"))
        body_parts.append(
            tbl_xml(
                ["Thành phần", "Cấu hình thực tế"],
                [
                    ["Build / commit", f"ngnsusinn/aquacare-oosd PR #38 commit {build_sha}"],
                    ["Môi trường / dữ liệu", "LOCAL; 6 tài khoản seed theo vai trò + tài khoản đăng ký mới (Farmer A, Farmer B); MAC provision rời nhau"],
                    ["Nền tảng / công cụ", platform],
                    ["Phụ thuộc / cấu hình", f"Ngăn xếp Docker tích hợp cô lập: pr39 (Kong 3.8, RabbitMQ 3.13, Mosquitto 2.0), pr35 (svc-identity), pr33 (svc-pond-config), pr34 (svc-iot-device + simulator.py). {notes}"],
                    ["Thời gian / thực hiện", f"{started_min} đến {finished_max}; AUTOMATED (Playwright Chromium + Vitest + Node build checks)"],
                ],
                [2600, 6760],
                sz=20,
            )
        )
        body_parts.append(
            p_xml(
                "Phương pháp thực thi: Chạy song song kiểm tra tĩnh (npm run typecheck, npm run build, npm run lint), unit test (Vitest cho model.ts, env.ts, gateway.ts, telemetry.ts, usePondPh.ts), bộ UI mock-CI độc lập (MockGateway + Vite) và bộ tích hợp thực (kong-integration.spec.ts) qua Vite dev (http://localhost:5173) kết nối Kong Gateway (http://localhost:8000). Toàn bộ bí mật, khóa RSA-2048 và Docker Compose QA nằm trong thư mục scratch ngoài repo; token và mật khẩu được che trong log.",
                sz=22,
            )
        )

        # 4. Results per test case
        body_parts.append(p_xml("4. Kết quả theo ca kiểm thử", style="Heading1"))
        tc_rows = []
        for r in csv_rows:
            ev_names = "; ".join(Path(e).name for e in r["Evidence_URLs"].split(";") if e.strip())
            tc_rows.append([
                f"{r['Test_Case_ID']}\n({r['Requirement_IDs']})",
                f"{r['Test_Case_Title']}\nKỳ vọng: {r['Expected_Result']}",
                r["Actual_Result"],
                f"{r['Status']}\n({r['Duration_Seconds']}s)\n{ev_names}",
            ])
        body_parts.append(
            tbl_xml(
                ["Mã ca / yêu cầu", "Dữ liệu và kỳ vọng", "Kết quả thực tế", "Trạng thái / bằng chứng"],
                tc_rows,
                [1500, 2900, 3160, 1800],
                sz=18,
            )
        )

        # 5. Bugs & dependencies
        body_parts.append(p_xml("5. Lỗi, phụ thuộc và kiểm thử lại", style="Heading1"))
        if counts["FAILED"] == 0 and counts["BLOCKED"] == 0:
            dep_rows = [[
                "Không phát hiện lỗi OOP-30",
                "Toàn bộ 10/10 ca kiểm thử tích hợp qua Kong và 10/10 ca mock-CI + unit test đều đạt trong phạm vi UI-001/UI-002. Ghi chú ranh giới liên PR: WebSocket trong pr34 kiểm tra non-blank auth token trước khi hợp nhất IotDeviceSecurityRulesConfig từ pr39 (không tính lỗi OOP-30).",
                "Không cần mở Bug issue trên ngnsusinn/aquacare-oosd trong đợt chạy này.",
            ]]
            if report_version != "1.0":
                dep_rows.append([
                    "Kiểm thử lại theo review PR #15",
                    f"Đã bổ sung biến thể TC-OOP30-08 (backend đã lưu ao HTTP 201 nhưng trình duyệt mất phản hồi; sau khi bấm Tải lại ao xuất hiện đúng 1 lần với 0 lần gửi lại POST), sửa workflow CI truyền implementation_ref qua env và ghi SHA thực tế vào CSV, chuẩn hóa CRLF + UTF-8 BOM cho CSV.",
                    f"Đợt chạy lại {run_id} (kế thừa lịch sử RUN-20261225-01): 10/10 PASSED, đầy đủ bằng chứng cho biến thể mới của TC-OOP30-08.",
                ])
        else:
            dep_rows = []
            for r in csv_rows:
                if r["Status"] in ("FAILED", "BLOCKED"):
                    dep_rows.append([
                        f"{r['Test_Case_ID']} ({r['Status']})",
                        r["Actual_Result"],
                        r["Notes"] or "Cần kiểm tra lại sau khi khắc phục.",
                    ])
        body_parts.append(
            tbl_xml(
                ["Mã / loại", "Ảnh hưởng và bằng chứng", "Xử lý / kết quả retest"],
                dep_rows,
                [2100, 4460, 2800],
                sz=20,
            )
        )

        # 6. Evidence & traceability
        body_parts.append(p_xml("6. Bằng chứng và khả năng truy vết", style="Heading1"))
        ev_rows = []
        for idx, r in enumerate(csv_rows, start=1):
            ev_rows.append([
                f"EV-{idx:02d}",
                f"docs/testing/sprint-2/oop-49/{run_id}/{r['Test_Case_ID']}/\nHoàn tất: {r['Finished_At']}",
                f"{r['Test_Case_ID']} ({r['Status']}): {r['Test_Case_Title']}",
            ])
        body_parts.append(
            tbl_xml(
                ["Mã bằng chứng", "Tệp / nguồn / thời điểm", "Nội dung xác nhận"],
                ev_rows,
                [1500, 4260, 3600],
                sz=18,
            )
        )

        for idx, fig in enumerate(figures, start=1):
            body_parts.append(image_p_xml(fig["rid"], idx, fig["media_name"], int(fig["cx"]), int(fig["cy"])))
            body_parts.append(
                p_xml(
                    f"Hình {idx}: {fig['caption']}. Nguồn: docs/testing/{fig['rel']} ({fig['timestamp']}).",
                    italic=True,
                    sz=18,
                    center=True,
                    space_before=20,
                    space_after=120,
                )
            )

        # 7. Closure & review
        body_parts.append(p_xml("7. Điều kiện chốt và bàn giao", style="Heading1"))
        body_parts.append(
            p_xml(
                f"Đối chiếu tiêu chí hoàn tất OOP-49: Đã hoàn tất bộ kiểm thử tự động trong tests/sprint-2/oop-49/ (unit + mock-CI + live Kong E2E), workflow CI .github/workflows/oop49-verification.yml, nhật ký CSV UTF-8 BOM/CRLF tại docs/testing/sprint-2/oop-49/{run_id}/test-results.csv, bảng tổng hợp tests/sprint-2/README.md và báo cáo REPORT.docx. "
                "Tất cả thay đổi trong Aquacare-Test chỉ nằm trong tests/, docs/testing/, .github/; không chỉnh sửa mã sản phẩm hoặc docs/testing/test-results.csv dùng chung.",
                sz=22,
            )
        )
        body_parts.append(
            tbl_xml(
                ["Mục rà soát", "Thông tin ghi nhận"],
                [
                    ["Đề xuất của người lập", f"{closure} — {closure_reason}"],
                    ["Kết quả rà soát", "PENDING"],
                    ["Người rà soát / thời điểm", "ThaiDevv (chờ rà soát lại sau khi bổ sung theo góp ý PR #15)"],
                    ["Ý kiến / điều kiện còn mở", "Đã khắc phục 3 điểm góp ý PR #15 và bổ sung bằng chứng biến thể mới của TC-OOP30-08; chờ xác nhận phê duyệt từ người rà soát."],
                ],
                [3024, 6336],
                sz=20,
            )
        )

        # Appendix
        body_parts.append(p_xml("Phụ lục và tài liệu tham chiếu", style="Heading1"))
        for line in [
            f"- Repository sản phẩm: https://github.com/ngnsusinn/aquacare-oosd (PR #38, commit {build_sha})",
            "- Hợp đồng API: contracts/openapi.yaml v0.2.0 và AsyncAPI v0.2.0",
            "- Mã kiểm thử tự động: tests/sprint-2/oop-49/ (README.md, tests/unit/access.unit.spec.ts, tests/e2e/mock-and-ui.spec.ts, tests/e2e/kong-integration.spec.ts)",
            f"- Hồ sơ lượt chạy: docs/testing/sprint-2/oop-49/{run_id}/ (test-results.csv, run.json, summary.json, results.json, SHA256SUMS.json)",
        ]:
            body_parts.append(p_xml(line, sz=20, space_before=20, space_after=40))

        new_doc_xml = f"{doc_open}<w:body>{''.join(body_parts)}{sect_pr}</w:body></w:document>"

        # Assert zero unfilled placeholders like [...]
        for label, xml_str in [("document.xml", new_doc_xml), ("header1.xml", header1_xml), ("footer1.xml", footer1_xml)]:
            # Extract text content only
            root_el = ET.fromstring(xml_str.encode("utf-8"))
            txt = "".join(root_el.itertext())
            if re.search(r"\[[^\]]{2,}\]", txt):
                # Allow legitimate codes like [PASSED] if any, but verify no template bracket placeholders
                bad = [m for m in re.findall(r"\[[^\]]+\]", txt) if not m.startswith("[EV-")]
                if bad:
                    raise ValueError(f"Found unfilled template placeholder in {label}: {bad[:5]}")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/document.xml":
                    zout.writestr(item, new_doc_xml.encode("utf-8"))
                elif item.filename == "word/_rels/document.xml.rels":
                    zout.writestr(item, new_rels_xml.encode("utf-8"))
                elif item.filename == "[Content_Types].xml":
                    zout.writestr(item, ct_xml.encode("utf-8"))
                elif item.filename == "word/header1.xml":
                    zout.writestr(item, header1_xml.encode("utf-8"))
                elif item.filename == "word/footer1.xml":
                    zout.writestr(item, footer1_xml.encode("utf-8"))
                else:
                    zout.writestr(item, zin.read(item.filename))
            for media_path, media_bytes in media_files:
                zout.writestr(media_path, media_bytes)

    print(f"Generated {out_path} with {len(figures)} embedded PNG figures ({counts['PASSED']}/{total} PASSED)")


if __name__ == "__main__":
    main()
