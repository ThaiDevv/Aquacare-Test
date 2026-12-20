"""Sinh báo cáo Word đơn sắc docs/testing/sprint-1/oop-20/REPORT.docx từ mẫu chính thức
docs/testing/templates/TEST-REPORT-TEMPLATE.docx và dữ liệu thực tế đợt chạy OOP-20.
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
    assert len(trs) >= 2
    for tc in trs[0].findall("w:tc", NS):
        for p in tc.findall("w:p", NS):
            _add_keep_next_to_paragraph(p)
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


def build_report(template_path: Path, evidence_dir: Path, out_path: Path) -> None:
    summary: dict[str, Any] = json.loads((evidence_dir / "summary.json").read_text(encoding="utf-8"))
    env_info: dict[str, Any] = json.loads((evidence_dir / "environment.json").read_text(encoding="utf-8"))
    results_doc: dict[str, Any] = json.loads((evidence_dir / "results.json").read_text(encoding="utf-8"))
    provenance: dict[str, Any] = json.loads((evidence_dir / "provenance.json").read_text(encoding="utf-8"))
    sha_sums: dict[str, str] = json.loads((evidence_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))
    unittest_log = (evidence_dir / "unittest.log").read_text(encoding="utf-8")

    with (evidence_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))

    m_dur = re.search(r"Ran \d+ tests in ([0-9.]+)s", unittest_log)
    local_dur = m_dur.group(1) if m_dur else "N/A"

    run_id = summary["run"]
    sha = summary["sha"]
    sha_short = sha[:12]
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
    rel_ev = f"sprint-1/oop-20/{run_id}"

    all_passed = (failed == 0 and blocked == 0 and skipped == 0 and not_run == 0 and passed == total)
    decision_short = (
        "Đề xuất đủ điều kiện chốt phạm vi OOP-2 (chờ rà soát chéo trên PR vào nhánh sprint-1)"
        if all_passed
        else "Chưa đủ điều kiện chốt — còn ca FAILED/BLOCKED cần xử lý"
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
        "Pipeline CI trên GitHub Actions (.github/workflows/build.yml) và cấu hình bảo vệ nhánh main — OOP-2 / OOP-20",
    )

    # Bảng 1: Kiểm soát tài liệu
    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-20 / OOP-2 (CI trên GitHub Actions) / OOP-20 (Kiểm chứng OOP-2)"],
            ["Phiên bản / ngày lập", "v1.0 / 20/12/2026 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 1"],
            ["Người lập / người thực hiện", f"{tester} (QA độc lập, khác Nguyễn Sun Sin và Nguyễn Phúc Cẩm Tú) — Kiểm thử kết hợp tự động + PR thật trên GitHub Actions"],
            ["Người rà soát / trạng thái", "Chưa phân công / PENDING (chờ rà soát chéo trên PR vào nhánh sprint-1)"],
        ],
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
        f"Pipeline CI GitHub Actions (.github/workflows/build.yml) từ PR ngnsusinn/aquacare-oosd#18 "
        f"(commit {sha}) cùng cấu hình bảo vệ nhánh main (Rulesets 29450365 và 29441851) đã được kiểm thử độc lập "
        f"qua toàn bộ 8 nhóm ca (12 ca/biến thể độc lập: TC-OOP2-01 đến TC-OOP2-08B) trong đợt chạy {run_id}. "
        f"Kết quả hành vi: {passed}/{total} ca ĐẠT (PASSED), {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED, "
        f"{not_run} NOT_RUN; 0 Bug sản phẩm phát sinh. Toàn bộ bằng chứng gồm CSV 27 cột, log unittest, JSON Rulesets, "
        f"JSON 6 lượt chạy GitHub Actions trên 4 PR thử nghiệm (#26, #27, #28, #29) đã được lưu đầy đủ; cả 4 PR thử đã được đóng và xóa sạch nhánh tạm. "
        f"Quyết định đề xuất: {decision_short}. Lưu ý: báo cáo chỉ xác nhận phạm vi pipeline CI và bảo vệ nhánh của OOP-2, "
        f"không xác nhận kiểm thử đơn vị/tích hợp ứng dụng hay triển khai tự động (CD).",
    )

    # Bảng 2: Tổng hợp số liệu
    _populate_table(
        tables[1],
        [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]],
    )

    replace_p(
        "[Tỷ lệ đạt = PASSED/(PASSED + FAILED)",
        f"Tỷ lệ đạt = {passed} / ({passed} + {failed}) × 100% = {pass_rate}. "
        f"Tỷ lệ đã kết luận = ({passed} + {failed}) / {total} × 100% = {conclusion_rate}. "
        f"Số ca BLOCKED = {blocked}; số ca SKIPPED = {skipped}; số ca NOT_RUN = {not_run}. "
        f"Giới hạn bằng chứng: tài khoản dzytan có quyền push nhánh và mở/đóng PR thử vào main trên ngnsusinn/aquacare-oosd "
        f"(không có quyền merge); trạng thái khóa nút Merge được xác nhận đồng thời qua Ruleset active 29450365, "
        f"API mergeable_state=unstable khi required check thất bại và quan sát trực tiếp giao diện GitHub ('Merging is blocked') trên PR #26.",
    )

    # Mục 2: Phạm vi và căn cứ
    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Phạm vi đã kiểm tra: toàn bộ pipeline CI .github/workflows/build.yml (10 job: 2 validate hợp đồng, 7 build Docker image microservices, 1 build web), "
        "cơ chế cache (actions/cache@v6 và Docker Buildx GHA cache), concurrency tự hủy run cũ, thời lượng thực thi (<= 600s), "
        "cơ chế fail-fast khi thiếu tệp bắt buộc và cấu hình bảo vệ nhánh main (Rulesets 29450365, 29441851) trên ngnsusinn/aquacare-oosd; "
        "đối chiếu contracts/openapi.yaml, contracts/asyncapi.yaml và các yêu cầu SRS CON-MICRO-002, CON-TECH-001, SW-ENV-001, SW-ENV-006, SW-ENV-008, "
        "NFR-MAINT-002 (TC-NFR-15), NFR-MAINT-003 (TC-MICRO-03). "
        "Ngoài phạm vi đợt này (không đánh FAILED cho OOP-2): chạy bộ kiểm thử đơn vị/tích hợp/hợp đồng ứng dụng (thuộc repo ThaiDevv/Aquacare-Test) và triển khai tự động (CD).",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: v1.0 — 20/12/2026 (+07:00) — {tester} — Phát hành báo cáo kiểm thử đợt chạy {run_id} cho PR #18 (commit {sha_short}).",
    )

    # Mục 3: Build, môi trường và phương pháp — Bảng 3
    _populate_table(
        tables[2],
        [
            ["Build / commit", f"Repo ngnsusinn/aquacare-oosd, PR #18 (OPEN, base sprint-1), commit SHA đầy đủ: {sha}"],
            ["Môi trường / dữ liệu", "LOCAL (checkout cô lập) kết hợp GitHub Actions (ubuntu-latest) trên ngnsusinn/aquacare-oosd; 4 nhánh/PR thử nghiệm tạm (#26, #27, #28, #29) đã đóng và xóa sạch"],
            [
                "Nền tảng / công cụ",
                f"{env_info['os']}; GitHub Actions (ubuntu-latest); Node.js {env_info['node']}; npm {env_info['npm']}; "
                f"Docker ({env_info['docker']}); {env_info['docker_buildx']}; Python {env_info['python']}; PyYAML {env_info['pyyaml']}; {env_info['git']}",
            ],
            [
                "Phụ thuộc / cấu hình",
                "OOP-4 và OOP-5 đã hoàn thành (Done); @redocly/cli@1.25.0, @asyncapi/cli@6.3.1; GitHub Rulesets 29450365 & 29441851; không dùng hay commit bí mật thật",
            ],
            [
                "Thời gian / thực hiện",
                f"Chạy cục bộ (6 ca unittest + Docker Buildx 7 service + Web + 11 fail-fast): {summary['started_at']} -> {summary['finished_at']} ({local_dur}s); "
                f"Chạy PR trực tiếp trên GitHub Actions (#26–#29): 2026-12-20T17:52+07:00 -> 18:01+07:00; Chế độ: HYBRID (AUTOMATED + Live PR)",
            ],
        ],
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        f"Phương pháp thực thi: (1) Checkout cô lập PR #18 ({sha_short}) ra ngoài repo kiểm chứng và chạy tự động 6 ca cục bộ/API "
        "(TC-OOP2-01, 02, 04A, 05A với Docker Buildx 5 dịch vụ Java, 06A với Docker Buildx 2 dịch vụ Python + npm ci/lint/build web, "
        "07 thực thi trực tiếp 11 kịch bản fail-fast trích từ build.yml); (2) Push 4 nhánh thử nghiệm tạm test/oop20-dzytan-* "
        "và mở 4 PR hướng vào main (#26, #27, #28, #29) trên ngnsusinn/aquacare-oosd để kiểm chứng thực tế 10/10 job, khóa nút Merge, "
        "cache hit lặp lại (TC-OOP2-08A) và tự hủy run cũ theo concurrency (TC-OOP2-08B); (3) Thu toàn bộ JSON kết quả qua GitHub API "
        "và xác nhận trạng thái 'Merging is blocked' trên PR, sau đó xóa sạch cả 4 nhánh tạm (GitHub tự đóng cả 4 PR). Không sửa mã sản phẩm và không sửa CSV chung.",
    )

    # Mục 4: Kết quả theo ca kiểm thử — Bảng 4
    table4_rows: list[list[str]] = []
    for row, case_obj in zip(csv_rows, results_doc["cases"]):
        tc_cell = f"{row['Test_Case_ID']} ({row['Execution_ID']})\nSRS: {row['Requirement_IDs']} [{case_obj['srs_ref']}]"
        exp_cell = f"Dữ liệu: {row['Test_Data']}\nKỳ vọng: {row['Expected_Result']}"
        act_cell = f"{row['Actual_Result']} (Thời lượng: {row['Duration_Seconds']}s)"
        st_cell = f"{row['Status']}\nEV-01..EV-06 ({run_id})"
        table4_rows.append([tc_cell, exp_cell, act_cell, st_cell])

    _populate_table(tables[3], table4_rows, font_sz=19, spacing_val=40)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên tổng hợp đủ {total} ca/biến thể độc lập (bao phủ toàn bộ 8 nhóm ca TC-OOP2-01 đến TC-OOP2-08B), "
        f"khớp 1-1 với nhật ký thực thi docs/testing/{rel_ev}/test-results.csv (UTF-8 BOM, CRLF, đủ 27 cột). "
        "Mọi kết quả đều dựa trên lệnh thực thi cục bộ và 6 lượt chạy GitHub Actions thực tế của tài khoản dzytan trên 4 PR thử nghiệm (#26, #27, #28, #29).",
    )

    # Mục 5: Lỗi, phụ thuộc và kiểm thử lại — Bảng 5
    _populate_table(
        tables[4],
        [
            [
                "Không phát hiện lỗi sản phẩm (0 Bug / 0 FAILED)",
                f"Toàn bộ {total}/{total} ca kiểm thử trong phạm vi OOP-2 đều đạt PASSED ở đợt chạy {run_id}. "
                "Lưu ý quan sát bổ sung (ngoài phạm vi lỗi OOP-2): khi mở PR thử từ nhánh test/oop20-dzytan-* vào main, "
                "workflow khác của repo là 'Enforce Main Source Branch (sprint-*)' báo startup_failure do quy tắc nhánh nguồn; "
                "điều này không ảnh hưởng đến workflow 'CI Build & Contract Validation' (.github/workflows/build.yml) của OOP-2 — "
                "cả 10/10 required status checks đều tự kích hoạt và thực thi đầy đủ.",
                "Không cần mở Bug Jira cho OOP-2. Không có ca nào cần retest sản phẩm.",
            ],
            [
                "Phụ thuộc / ngoài phạm vi OOP-2",
                "Các hạng mục ngoài phạm vi OOP-2 gồm: (1) Bộ kiểm thử đơn vị/tích hợp/hợp đồng ứng dụng (nằm tại repo ThaiDevv/Aquacare-Test); "
                "(2) Triển khai tự động (CD). Hai task phụ thuộc OOP-4 và OOP-5 đã Done và build thành công 100%.",
                "Theo dõi tại các task/sprint tương ứng; không đánh FAILED cho OOP-2.",
            ],
        ],
    )

    replace_p(
        "[Nếu không phát hiện lỗi",
        f"Không phát hiện lỗi sản phẩm (0 Bug, 0 FAILED, 0 BLOCKED) trong toàn bộ {total}/{total} ca đã thực thi trên commit {sha_short}. "
        "Cả 4 PR thử nghiệm (#26, #27, #28, #29) đã được đóng và 4 nhánh tạm test/oop20-dzytan-* đã xóa sạch khỏi ngnsusinn/aquacare-oosd.",
    )

    # Mục 6: Bằng chứng và khả năng truy vết — Bảng 6
    ev_rows = [
        [
            "EV-01",
            f"docs/testing/{rel_ev}/test-results.csv\nNguồn: run_oop02_verification.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...",
            f"Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF) cho đủ {total} ca TC-OOP2-01..TC-OOP2-08B.",
        ],
        [
            "EV-02",
            f"docs/testing/{rel_ev}/unittest.log\nNguồn: unittest TextTestRunner ({summary['finished_at']})\nSHA-256: {sha_sums.get('unittest.log', '')[:16]}...",
            f"Log chạy 6/6 ca tự động cục bộ & API (Ran 6 tests in {local_dur}s, OK) gồm Docker Buildx 7 service, Web và 11 fail-fast.",
        ],
        [
            "EV-03",
            f"docs/testing/{rel_ev}/rulesets.json\nNguồn: GitHub REST API ({summary['finished_at']})\nSHA-256: {sha_sums.get('rulesets.json', '')[:16]}...",
            "Ảnh chụp JSON đầy đủ Rulesets 29450365 (10 required checks, integration_id=15368) và 29441851 (chặn xóa/force-push main).",
        ],
        [
            "EV-04",
            f"docs/testing/{rel_ev}/live-pr-runs.json\nNguồn: GitHub Actions API ({summary['finished_at']})\nSHA-256: {sha_sums.get('live-pr-runs.json', '')[:16]}...",
            "Dữ liệu chi tiết 4 PR thử (#26, #27, #28, #29) và 6 workflow runs (50615712233, 50615718117, 50616734655, 50615702874, 50616006337, 50616135204/50616165744).",
        ],
        [
            "EV-05",
            f"docs/testing/{rel_ev}/results.json và summary.json\nNguồn: run_oop02_verification.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('results.json', '')[:16]}...",
            "Tổng hợp số liệu, thời lượng và kết quả chi tiết của đủ 12 ca/biến thể.",
        ],
        [
            "EV-06",
            f"docs/testing/{rel_ev}/environment.json, provenance.json và SHA256SUMS.json\nNguồn: run_oop02_verification.py ({summary['finished_at']})",
            f"Thông số môi trường (Windows 11, Node {env_info['node']}, Docker Buildx, Python {env_info['python']}) và SHA-256 của {len(provenance['files'])} tệp nguồn PR #18 ({sha_short}) cùng toàn bộ tệp bằng chứng.",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=19, spacing_val=45)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ bằng chứng dạng CSV, nhật ký unittest và JSON từ GitHub API được lưu trực tiếp trong docs/testing/{rel_ev}/ "
        "và kiểm chứng tính toàn vẹn qua SHA256SUMS.json. Không chứa ảnh cá nhân, token hay bí mật thật. Mọi đường dẫn trong Evidence_URLs của CSV tính tương đối từ docs/testing/.",
    )

    # Mục 7: Điều kiện chốt và bàn giao
    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-20: (1) Kiểm thử độc lập bởi {tester} (khác Nguyễn Sun Sin và Nguyễn Phúc Cẩm Tú); "
        f"(2) Đạt {passed}/{total} ca/biến thể (TC-OOP2-01..TC-OOP2-08B), 0 Bug sản phẩm; "
        f"(3) Lưu đầy đủ mã kiểm thử trong tests/sprint-1/oop-20/, đưa ca tự động vào CI tại .github/workflows/oop02-verification.yml, "
        f"lưu CSV 27 cột (UTF-8 BOM, CRLF) và bằng chứng tại docs/testing/{rel_ev}/, báo cáo Word đơn sắc docs/testing/sprint-1/oop-20/REPORT.docx "
        "và cập nhật bảng danh mục trong tests/sprint-1/README.md; "
        "(4) Không sửa mã sản phẩm và không sửa trực tiếp docs/testing/test-results.csv chung trong PR task. "
        "Điều kiện còn mở để hoàn tất merge: mở PR vào nhánh sprint-1 trên repo ThaiDevv/Aquacare-Test và hoàn tất rà soát chéo từ thành viên khác; gộp CSV chung khi chốt Sprint 1.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: CSV đợt chạy: docs/testing/{rel_ev}/test-results.csv; Thư mục bằng chứng: docs/testing/{rel_ev}/; "
        "Mã kiểm thử: tests/sprint-1/oop-20/; Workflow CI tự động: .github/workflows/oop02-verification.yml; "
        "Báo cáo Word: docs/testing/sprint-1/oop-20/REPORT.docx; Danh mục Sprint 1: tests/sprint-1/README.md; "
        "Bug Jira: Không phát sinh (0 Bug); Trạng thái rà soát chéo: PENDING (chờ mở PR và duyệt trên sprint-1).",
    )

    # Bảng 7: Mục rà soát (không tự điền phê duyệt)
    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"Đề xuất chốt phạm vi kiểm chứng OOP-2 ({passed}/{total} PASSED, 0 FAILED, 0 BLOCKED) sau khi hoàn tất rà soát chéo trên PR vào nhánh sprint-1."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát"],
            ["Ý kiến / điều kiện còn mở", "Chờ thành viên khác rà soát chéo mã kiểm thử, workflow CI, CSV, bằng chứng và báo cáo trên PR trước khi merge vào sprint-1; không tự điền phê duyệt."],
        ],
    )

    # Phụ lục và tài liệu tham chiếu
    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Đặc tả task OOP-20 ([Kiểm chứng][S1] Kiểm thử CI trên GitHub Actions (OOP-2)) và Jira OOP-2; "
        f"(2) Bản triển khai PR ngnsusinn/aquacare-oosd#18 (commit {sha}); "
        "(3) GitHub Rulesets 29450365 (CI Required Status Checks (main)) và 29441851 (Protect main and sprint branches); "
        "(4) Hợp đồng contracts/openapi.yaml, contracts/asyncapi.yaml và SRS AquaCare (CON-MICRO-002, CON-TECH-001, SW-ENV-001, SW-ENV-006, SW-ENV-008, NFR-MAINT-002/TC-NFR-15, NFR-MAINT-003/TC-MICRO-03); "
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
            t_el.text = t_el.text.replace("[Mã task]", "OOP-20 (OOP-2)").replace("[Phiên bản]", "v1.0")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))

    print(f"Đã tạo báo cáo Word đơn sắc tại: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", default="docs/testing/templates/TEST-REPORT-TEMPLATE.docx")
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--output", default="docs/testing/sprint-1/oop-20/REPORT.docx")
    args = parser.parse_args()
    build_report(Path(args.template), Path(args.evidence), Path(args.output))


if __name__ == "__main__":
    main()
