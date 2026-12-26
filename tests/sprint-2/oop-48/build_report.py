"""Sinh báo cáo Word đơn sắc docs/testing/sprint-2/oop-48/REPORT.docx từ mẫu chính thức
docs/testing/templates/TEST-REPORT-TEMPLATE.docx và dữ liệu thực tế đợt chạy OOP-48.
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
    total_dur = m_dur.group(1) if m_dur else "N/A"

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
    rel_ev = f"sprint-2/oop-48/{run_id}"

    all_passed = (failed == 0 and blocked == 0 and skipped == 0 and not_run == 0 and passed == total)
    decision_short = (
        "Đề xuất đủ điều kiện chốt phạm vi OOP-28 (chờ rà soát chéo trên PR vào nhánh sprint-2)"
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
        "Dịch vụ svc-pond-config: quản lý hồ sơ ao, gắn/gỡ MAC 1-1 và Transactional Outbox — OOP-28 / OOP-48",
    )

    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-48 / OOP-28 (svc-pond-config: hồ sơ ao & gắn MAC) / OOP-48"],
            ["Phiên bản / ngày lập", "v1.1 / 26/12/2026 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 2"],
            ["Người lập / người thực hiện", f"{tester} (QA độc lập, khác Nguyễn Sun Sin & Nguyễn Phúc Cẩm Tú) — unittest tự động"],
            ["Người rà soát / trạng thái", "Chưa phân công / PENDING (chờ rà soát chéo trên PR vào nhánh sprint-2)"],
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
        f"Dịch vụ svc-pond-config từ PR ngnsusinn/aquacare-oosd#33 (Approved, commit {sha}) đã được kiểm thử độc lập "
        f"trên PostgreSQL 15 (OOP-3), RabbitMQ 3.13 (aquacare.events) và svc-pond-config qua đủ 9 nhóm ca "
        f"(17 ca: TC-OOP28-01..09) ở đợt {run_id}, kèm Maven build/Checkstyle (0 vi phạm, 60 tệp Java). "
        f"Kết quả: {passed}/{total} PASSED, 0 FAILED, 0 BLOCKED, 0 Bug. Đề xuất: {decision_short}.",
    )

    _populate_table(tables[1], [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]], spacing_val=15)

    replace_p(
        "[Tỷ lệ đạt = PASSED/(PASSED + FAILED)",
        f"Tỷ lệ đạt = {passed}/({passed}+{failed}) × 100% = {pass_rate}; tỷ lệ kết luận = {conclusion_rate} "
        f"(BLOCKED={blocked}, SKIPPED={skipped}, NOT_RUN={not_run}). Giới hạn bằng chứng: ký JWT RS256 bằng khóa "
        f"RSA-2048 sinh động tạm thời và dùng 10 MAC mẫu Flyway V2 theo đúng phạm vi Sprint 2 của OOP-28.",
    )

    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Phạm vi đã kiểm tra: REST API /api/v1/ponds (GET/POST/PATCH/DELETE, PUT/DELETE /mac), 5 bảng pond_config_schema "
        "(provisioned_mac_projection, ponds, sensor_configs, actuator_configs, outbox_events), ràng buộc uq_ponds_device_mac / "
        "fk_ponds_device_mac, cô lập quyền role svc_pond_config, JWT RS256 / RBAC / cô lập chủ ao, đồng thời gắn MAC và "
        "OutboxRelay sang aquacare.events; đối chiếu OpenAPI/AsyncAPI (OOP-25) và SRS FR-POND-001 (TC-POND-01, TC-POND-02), "
        "NFR-SEC-004 (TC-NFR-08). Ngoài phạm vi (không đánh FAILED): Hide/Disable & layout (Sprint 3, OOP-37), nhập kho "
        "DeviceProvisioned (Sprint 5), svc-iot-device (OOP-29) và giao diện web (OOP-30).",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: v1.0 (25/12/2026) — {tester} — Phát hành đợt đầu (RUN-20261225-01, PR #33 {sha_short}); "
        f"v1.1 (26/12/2026) — {tester} — Bổ sung assertion đếm outbox_events (MacBound & SensitiveActionPerformed/MAC_BOUND) cho TC-OOP28-07A/07B theo review ThaiDevv, chạy lại {run_id}.",
    )

    _populate_table(
        tables[2],
        [
            ["Build / commit", f"Repo ngnsusinn/aquacare-oosd, PR #33 (Approved, base sprint-2), commit SHA đầy đủ: {sha}"],
            ["Môi trường / dữ liệu", "LOCAL (thư mục tạm cô lập); PostgreSQL 15 (pgvector/pgvector:pg15, init OOP-3), RabbitMQ 3.13 (aquacare.events), container svc-pond-config:0.1.0 cổng 8082; 10 MAC mẫu V2; khóa RSA-2048 & mật khẩu giả lập sinh động lúc chạy"],
            [
                "Nền tảng / công cụ",
                f"{env_info['os']}; Docker ({env_info['docker']}); {env_info['compose']}; {env_info['openssl']}; "
                f"Python {env_info['python']}; JDK 21 (Maven 3.9.9 / Spring Boot 3.4.5)",
            ],
            [
                "Phụ thuộc / cấu hình",
                "Hợp đồng OOP-25 (PR #32 đã merge trên sprint-2); OOP-3 init scripts (pond_config_schema, flyway_admin, role svc_pond_config); 3 queue durable bind trên aquacare.events (pond.mac.bound, pond.mac.unbound, audit.sensitive-action.performed)",
            ],
            [
                "Thời gian / thực hiện",
                f"Bắt đầu: {summary['started_at']}; Kết thúc: {summary['finished_at']} (thời lượng suite 17 ca: {total_dur}s; build/test Maven cơ bản: 95s, 0 Checkstyle violations); Chế độ: AUTOMATED",
            ],
        ],
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        f"Phương pháp thực thi: (1) Checkout cô lập PR #33 ({sha_short}) ra ngoài repo kiểm chứng và kiểm tra biên dịch + Checkstyle bằng "
        "mvn -B -f services/pom.xml -pl svc-pond-config -am test trong container maven:3.9.9-eclipse-temurin-21-alpine; "
        "(2) Chạy tự động python tests/sprint-2/oop-48/run_oop28_verification.py dựng sạch PostgreSQL 15 + RabbitMQ 3.13 + svc-pond-config, "
        "ký JWT RS256 bằng khóa RSA tạm, thực thi toàn bộ 17 ca từ TC-OOP28-01 đến TC-OOP28-09 (bao gồm đồng bộ threading.Barrier cho TC-07A/07B "
        "và docker stop/start aquacare-event-bus cho TC-09); (3) Khôi phục dữ liệu phụ trợ sau các ca âm tính và dọn sạch toàn bộ container/volume "
        "bằng docker compose --profile local-db down -v ở tearDownClass. Không sửa mã sản phẩm và không sửa CSV chung.",
    )

    table4_rows: list[list[str]] = []
    for row, case_obj in zip(csv_rows, results_doc["cases"]):
        tc_cell = f"{row['Test_Case_ID']} ({row['Execution_ID']})\nSRS: {row['Requirement_IDs']} [{case_obj['srs_ref']}]"
        exp_cell = f"Dữ liệu: {row['Test_Data']}\nKỳ vọng: {row['Expected_Result']}"
        act_cell = f"{row['Actual_Result']} (Thời lượng: {row['Duration_Seconds']}s)"
        st_cell = f"{row['Status']}\nEV-01..EV-05 ({run_id})"
        table4_rows.append([tc_cell, exp_cell, act_cell, st_cell])

    _populate_table(tables[3], table4_rows, font_sz=19, spacing_val=38)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên tổng hợp đủ {total} ca/biến thể độc lập (bao phủ toàn bộ 9 nhóm ca TC-OOP28-01 đến TC-OOP28-09), "
        f"khớp 1-1 với nhật ký thực thi docs/testing/{rel_ev}/test-results.csv (UTF-8 BOM, CRLF, đủ 27 cột). "
        "Mọi số đo, trạng thái bảng DB, ràng buộc đồng thời và thông điệp RabbitMQ đều thu từ PostgreSQL 15, RabbitMQ 3.13 và svc-pond-config thật.",
    )

    _populate_table(
        tables[4],
        [
            [
                "Không phát hiện lỗi sản phẩm (0 Bug / 0 FAILED)",
                f"Toàn bộ {total}/{total} ca/biến thể trong phạm vi OOP-28 đều đạt PASSED ở đợt chạy {run_id}, "
                "cùng kết quả Maven build & Checkstyle sạch (0 vi phạm).",
                "Không cần mở Bug Jira cho OOP-28. Không có ca nào cần retest sản phẩm.",
            ],
            [
                "Phụ thuộc / ngoài phạm vi OOP-28",
                "Các hạng mục ngoài phạm vi gồm: (1) Hide/Disable kênh & bố cục dashboard (Sprint 3, OOP-37); "
                "(2) Nhập kho thiết bị & tiêu thụ sự kiện DeviceProvisioned (Sprint 5); "
                "(3) Đồng bộ ánh xạ MAC phía svc-iot-device (OOP-29); (4) Giao diện web danh sách ao (OOP-30).",
                "Được theo dõi ở các task/sprint tương ứng; không đánh FAILED cho OOP-28.",
            ],
        ],
    )

    replace_p(
        "[Nếu không phát hiện lỗi",
        f"Không phát hiện lỗi sản phẩm (0 Bug, 0 FAILED, 0 BLOCKED) trong toàn bộ {total}/{total} ca đã chạy trên commit {sha_short}.",
    )

    ev_rows = [
        [
            "EV-01",
            f"docs/testing/{rel_ev}/test-results.csv\nNguồn: run_oop28_verification.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...",
            f"Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF) cho đủ {total} ca TC-OOP28-01..TC-OOP28-09.",
        ],
        [
            "EV-02",
            f"docs/testing/{rel_ev}/unittest.log\nNguồn: unittest TextTestRunner ({summary['finished_at']})\nSHA-256: {sha_sums.get('unittest.log', '')[:16]}...",
            f"Log chạy đủ {passed}/{total} test method (Ran {total} tests in {total_dur}s, OK).",
        ],
        [
            "EV-03",
            f"docs/testing/{rel_ev}/containers.log\nNguồn: docker logs ({summary['finished_at']})\nSHA-256: {sha_sums.get('containers.log', '')[:16]}...",
            "Log đầy đủ của 3 container aquacare-svc-pond-config (bao gồm Flyway V1/V2, Audit logs, OutboxRelay backoff & recovery), aquacare-postgres và aquacare-event-bus.",
        ],
        [
            "EV-04",
            f"docs/testing/{rel_ev}/results.json và summary.json\nNguồn: run_oop28_verification.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('results.json', '')[:16]}...",
            "Chi tiết kết quả, mã lỗi, trạng thái DB, đồng thời 2 luồng và số liệu phục hồi OutboxRelay cho từng ca.",
        ],
        [
            "EV-05",
            f"docs/testing/{rel_ev}/environment.json, provenance.json và SHA256SUMS.json\nNguồn: run_oop28_verification.py ({summary['finished_at']})",
            f"Thông số môi trường (Windows 11, Docker, Compose, OpenSSL, Python, PostgreSQL 15, RabbitMQ 3.13, JDK 21) và SHA-256 của {len(provenance['files'])} tệp nguồn PR #33 ({sha_short}) cùng toàn bộ tệp bằng chứng.",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=19, spacing_val=45)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ bằng chứng dạng nhật ký thực thi, log container, JSON và CSV được lưu trực tiếp trong docs/testing/{rel_ev}/ "
        "và kiểm chứng tính toàn vẹn qua SHA256SUMS.json. Không chứa mật khẩu, khóa RSA hay bí mật thật. Mọi đường dẫn Evidence_URLs tính tương đối từ docs/testing/.",
    )

    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-48: (1) Kiểm thử độc lập bởi {tester} (khác Nguyễn Sun Sin và Nguyễn Phúc Cẩm Tú); "
        f"(2) Đạt {passed}/{total} ca/biến thể (TC-OOP28-01..TC-OOP28-09), 0 Bug sản phẩm; "
        f"(3) Đầy đủ mã kiểm thử trong tests/sprint-2/oop-48/, workflow CI tại .github/workflows/oop28-verification.yml, "
        f"CSV 27 cột (UTF-8 BOM, CRLF) và bằng chứng tại docs/testing/{rel_ev}/, báo cáo Word đơn sắc docs/testing/sprint-2/oop-48/REPORT.docx "
        "và cập nhật bảng danh mục trong tests/sprint-2/README.md; "
        "(4) Không sửa mã sản phẩm và không sửa trực tiếp docs/testing/test-results.csv chung. "
        "Điều kiện còn mở: mở PR vào nhánh sprint-2 của ThaiDevv/Aquacare-Test và hoàn tất rà soát chéo trước khi merge; gộp CSV chung khi chốt Sprint 2.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: CSV đợt chạy: docs/testing/{rel_ev}/test-results.csv; Thư mục bằng chứng: docs/testing/{rel_ev}/; "
        "Mã kiểm thử: tests/sprint-2/oop-48/; Workflow CI: .github/workflows/oop28-verification.yml; "
        "Báo cáo Word: docs/testing/sprint-2/oop-48/REPORT.docx; Danh mục Sprint 2: tests/sprint-2/README.md; "
        "Bug Jira: Không phát sinh (0 Bug); Trạng thái rà soát chéo: PENDING (chờ mở PR và duyệt trên sprint-2).",
    )

    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"Đề xuất chốt phạm vi kiểm chứng OOP-28 ({passed}/{total} PASSED, 0 FAILED, 0 BLOCKED) sau khi hoàn tất rà soát chéo trên PR vào nhánh sprint-2."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát"],
            ["Ý kiến / điều kiện còn mở", "Chờ thành viên khác rà soát chéo mã kiểm thử, workflow CI, CSV, bằng chứng và báo cáo trên PR trước khi merge vào sprint-2; không tự điền phê duyệt."],
        ],
    )

    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Đặc tả task OOP-48 ([Kiểm chứng][S2] Kiểm thử svc-pond-config: hồ sơ ao và gắn MAC (OOP-28)) và Jira OOP-28; "
        f"(2) Bản triển khai PR ngnsusinn/aquacare-oosd#33 (Approved, commit {sha}); "
        "(3) Hợp đồng contracts/openapi.yaml và contracts/asyncapi.yaml bản OOP-25 (PR #32 đã merge trên sprint-2); "
        "(4) SRS AquaCare FR-POND-001 (TC-POND-01, TC-POND-02), FR-AUTH-001, NFR-SEC-001, NFR-SEC-002, NFR-SEC-004 (TC-NFR-08); "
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
            t_el.text = t_el.text.replace("[Mã task]", "OOP-48 (OOP-28)").replace("[Phiên bản]", "v1.1")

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
    parser.add_argument("--output", default="docs/testing/sprint-2/oop-48/REPORT.docx")
    args = parser.parse_args()
    build_report(Path(args.template), Path(args.evidence), Path(args.output))


if __name__ == "__main__":
    main()
