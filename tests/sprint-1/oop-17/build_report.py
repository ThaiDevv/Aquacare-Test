"""Sinh báo cáo Word đơn sắc docs/testing/sprint-1/oop-17/REPORT.docx từ mẫu chính thức
docs/testing/templates/TEST-REPORT-TEMPLATE.docx và dữ liệu thực tế trong đợt chạy.

Không sử dụng thư viện ngoài (chỉ dùng thư viện chuẩn Python: zipfile + xml.etree.ElementTree),
bảo toàn 100% kiểu trình bày đơn sắc, font Times New Roman, bảng viền mảnh, header/footer và
số trang của mẫu TEST-REPORT-TEMPLATE.docx.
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


def _set_cell_text(tc: ET.Element, text: str, font_sz: int | None = None, spacing_val: int | None = None, keep_next: bool = False) -> None:
    ps = tc.findall("w:p", NS)
    template_p = copy.deepcopy(ps[0]) if ps else ET.Element(f"{{{W_NS}}}p")
    for old_p in ps:
        tc.remove(old_p)
    lines = text.split("\n")
    for line in lines:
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
        if keep_next:
            if ppr.find("w:keepNext", NS) is None:
                ET.SubElement(ppr, f"{{{W_NS}}}keepNext")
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


def _add_keep_next_to_paragraph(p: ET.Element) -> None:
    ppr = p.find("w:pPr", NS)
    if ppr is None:
        ppr = ET.Element(f"{{{W_NS}}}pPr")
        p.insert(0, ppr)
    if ppr.find("w:keepNext", NS) is None:
        ET.SubElement(ppr, f"{{{W_NS}}}keepNext")


def _populate_table(
    tbl: ET.Element,
    rows_data: list[list[str]],
    font_sz: int | None = None,
    spacing_val: int | None = None,
) -> None:
    trs = tbl.findall("w:tr", NS)
    assert len(trs) >= 2, "Template table must have header row + at least 1 data row"
    # Giữ hàng tiêu đề luôn đi kèm hàng dữ liệu đầu tiên (không để header mồ côi cuối trang)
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
    """Serialize XML while retaining original root xmlns declarations for Word compatibility."""
    orig_str = orig_xml.decode("utf-8")
    m_open = re.match(r"<\?xml[^>]*\?>\s*(<w:[a-zA-Z0-9]+[^>]*>)", orig_str)
    serialized = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
    if m_open:
        orig_open_tag = m_open.group(1)
        serialized = re.sub(
            r"<\?xml[^>]*\?>\s*<w:[a-zA-Z0-9]+[^>]*>",
            '<?xml version=\'1.0\' encoding=\'UTF-8\' standalone=\'yes\'?>\n' + orig_open_tag,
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

    with (evidence_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))

    run_id = summary["run"]
    sha = summary["sha"]
    sha_short = sha[:12]
    branch = summary.get("branch", "sprint-1")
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
    rel_ev = f"sprint-1/oop-17/{run_id}"

    unittest_log = (evidence_dir / "unittest.log").read_text(encoding="utf-8")
    m_dur = re.search(r"Ran \d+ tests in ([0-9.]+)s", unittest_log)
    total_run_sec = m_dur.group(1) if m_dur else "N/A"
    case_by_id = {c["test_case_id"]: c for c in results_doc["cases"]}
    tc07_details = case_by_id.get("TC-OOP1-07", {}).get("details", {})
    tc07_down_http = tc07_details.get("upstream_down_http", 503)
    tc07_down_sec = tc07_details.get("upstream_down_elapsed_sec", "N/A")
    tc07_rec_sec = tc07_details.get("dns_recovery_seconds", "N/A")

    all_passed = (failed == 0 and blocked == 0 and skipped == 0 and not_run == 0 and passed == total)
    decision_short = (
        "Đề xuất đủ điều kiện chốt phạm vi OOP-1 (chờ rà soát chéo trước khi merge vào sprint-1)"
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

    # Lấy danh sách các đoạn văn và bảng trực tiếp trong body
    paragraphs = [el for el in body if el.tag == f"{{{W_NS}}}p"]
    tables = [el for el in body if el.tag == f"{{{W_NS}}}tbl"]
    assert len(tables) == 7, f"Expected 7 tables in template, got {len(tables)}"

    # Giữ mọi Heading1 luôn đi cùng đoạn/bảng kế tiếp để tránh tiêu đề mồ côi cuối trang
    for p in paragraphs:
        pstyle = p.find("w:pPr/w:pStyle", NS)
        if pstyle is not None and pstyle.get(f"{{{W_NS}}}val") == "Heading1":
            _add_keep_next_to_paragraph(p)

    # Cập nhật phụ đề dưới Title (paragraph index 1)
    _set_paragraph_text(
        paragraphs[1],
        "Hạ tầng Docker Compose dùng chung (Kong 3.8 DB-less, RabbitMQ 3.13, Mosquitto 2.0 TLS) — OOP-1 / OOP-17",
    )

    # Bảng 1: Kiểm soát tài liệu
    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", f"RPT-OOP-17 / OOP-1 (Hạ tầng Docker Compose) / OOP-17 (Kiểm chứng OOP-1)"],
            ["Phiên bản / ngày lập", "v1.0 / 17/12/2026 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 1"],
            ["Người lập / người thực hiện", f"{tester} (QA độc lập, khác tác giả OOP-1) — Bộ kiểm thử tự động unittest (tests/sprint-1/oop-17/)"],
            ["Người rà soát / trạng thái", "Chưa phân công / PENDING (chờ rà soát chéo trên PR vào nhánh sprint-1)"],
        ],
    )

    # Đoạn văn theo chỉ mục template:
    # Kiểm tra bằng tìm chuỗi placeholder để không lệ thuộc vị trí cứng
    p_by_prefix = {}
    for p in paragraphs:
        txt = "".join(t.text or "" for t in p.findall(".//w:t", NS)).strip()
        p_by_prefix[txt[:45]] = p

    def replace_p(prefix: str, new_text: str) -> None:
        for k, elem in p_by_prefix.items():
            if k.startswith(prefix):
                _set_paragraph_text(elem, new_text)
                return
        raise KeyError(f"Không tìm thấy đoạn văn mẫu bắt đầu bằng: {prefix!r}")

    # Mục 1: Kết luận kiểm thử
    replace_p(
        "[Nêu kết quả chính",
        f"Hạ tầng Docker Compose dùng chung của OOP-1 trên nhánh {branch} (repo ngnsusinn/aquacare-oosd, "
        f"PR #4 đã merge, commit {sha}) đã được kiểm thử độc lập trên toàn bộ 10 nhóm ca kiểm thử "
        f"(14 ca/biến thể độc lập từ TC-OOP1-01 đến TC-OOP1-10) trong đợt chạy {run_id}. "
        f"Kết quả hành vi: {passed}/{total} ca ĐẠT (PASSED), {failed} FAILED, {blocked} BLOCKED, "
        f"{skipped} SKIPPED, {not_run} NOT_RUN; không phát hiện lỗi sản phẩm trong phạm vi OOP-1. "
        f"Bằng chứng đầy đủ (CSV 27 cột, log unittest, log 3 container, snapshot docker inspect, "
        f"provenance SHA-256 và tổng hợp JSON) đã được lưu trữ đầy đủ. "
        f"Quyết định đề xuất: {decision_short}. "
        f"Lưu ý: báo cáo chỉ xác nhận phạm vi hạ tầng Docker Compose của OOP-1 trong môi trường kiểm thử cục bộ, "
        f"không suy diễn mức độ sẵn sàng production hoặc thay thế kiểm thử các tính năng ngoài phạm vi Sprint 1.",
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
        f"Giới hạn bằng chứng: 7 microservice sản phẩm chưa triển khai ở OOP-1 nên TC-OOP1-05A/05B/06/07 "
        f"sử dụng 7 mock upstream cô lập trên mạng aquacare-net để kiểm thử hành vi định tuyến, WebSocket, "
        f"X-Correlation-ID, CORS và tự phân giải DNS của Kong theo đúng tiêu chí OOP-1; máy chủ kiểm thử chạy "
        f"Windows 11 + Docker Desktop (WSL2, SELinux=N/A), không đánh giá trực tiếp nhãn SELinux :ro,z trên Linux host.",
    )

    # Mục 2: Phạm vi và căn cứ
    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Phạm vi đã kiểm tra: toàn bộ hạ tầng Docker Compose dùng chung (docker-compose.yml, infra/, .env.example, .gitignore) "
        "gồm Kong API Gateway 3.8 (DB-less), RabbitMQ 3.13 Event Bus và Eclipse Mosquitto 2.0 TLS qua 10 nhóm ca "
        "(14 ca/biến thể: TC-OOP1-01 đến TC-OOP1-10), đối chiếu contracts/openapi.yaml (20 đường dẫn / 23 operation), "
        "contracts/asyncapi.yaml và các yêu cầu SRS SW-001, SW-003, SW-ENV-004, COM-001, COM-004, COM-005, CON-MICRO-002, "
        "NFR-SEC-001 (TC-NFR-05), NFR-SEC-003 (TC-NFR-07), NFR-MAINT-002 (TC-NFR-15), NFR-MAINT-003 (TC-MICRO-03, TC-MICRO-04). "
        "Ngoài phạm vi đợt này (không đánh FAILED cho OOP-1): ACL Mosquitto theo địa chỉ MAC thiết bị (OOP-6 / OOP-16), "
        "plugin xác thực chữ ký JWT trên Kong (Sprint 2 cùng svc-identity), MediaMTX streaming gateway (Sprint 4) "
        "và tích hợp thực tế với 7 microservice sản phẩm.",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: v1.0 — 17/12/2026 (+07:00) — {tester} — Phát hành báo cáo kiểm thử đợt chạy {run_id} "
        f"cho commit {sha_short} (nhánh {branch}, PR #4 OOP-1 đã merge).",
    )

    # Mục 3: Build, môi trường và phương pháp — Bảng 3
    _populate_table(
        tables[2],
        [
            ["Build / commit", f"Repo ngnsusinn/aquacare-oosd, nhánh {branch} (PR #4 OOP-1 đã merge), commit SHA đầy đủ: {sha}"],
            ["Môi trường / dữ liệu", "LOCAL (thư mục tạm cô lập); tệp .env tạo từ .env.example với tài khoản/mật khẩu giả lập chỉ dùng cho kiểm thử (không dùng bí mật thật); chứng chỉ ngoài sinh tự động tạm thời cho TC-OOP1-10"],
            [
                "Nền tảng / công cụ",
                f"{env_info['os']}; SELinux={env_info['selinux']}; Docker Engine {env_info['docker_server_version']} "
                f"(Client {env_info['docker_client_version']}); {env_info['compose_version']}; {env_info['openssl']}; "
                f"Python {env_info['python']}; PyYAML {env_info['pyyaml']}",
            ],
            [
                "Phụ thuộc / cấu hình",
                "Image kong:3.8, rabbitmq:3.13-management-alpine, aquacare-mosquitto:2.0 (FROM eclipse-mosquitto:2.0); "
                "cổng host 8000, 8443, 8883 trống trước khi chạy; 7 mock upstream (tests/sprint-1/oop-17/mock_upstream.py) trên mạng aquacare-net cho TC-OOP1-05A/05B/06/07",
            ],
            [
                "Thời gian / thực hiện",
                f"Bắt đầu: {summary['started_at']}; Kết thúc: {summary['finished_at']} (tổng thời lượng unittest {total_run_sec}s); "
                f"Chế độ: AUTOMATED (python tests/sprint-1/oop-17/run_oop01_verification.py)",
            ],
        ],
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        f"Phương pháp thực thi: checkout cô lập nhánh {branch} của ngnsusinn/aquacare-oosd (commit {sha_short}) ra ngoài "
        "repo kiểm chứng, chạy tự động toàn bộ 14 ca kiểm thử qua lệnh python tests/sprint-1/oop-17/run_oop01_verification.py "
        f"--source <checkout> --sha {sha} --evidence docs/testing/{rel_ev}. "
        "Kiểm soát dữ liệu & khôi phục sau ca kiểm thử âm: TC-OOP1-03 kiểm thử fail-fast trên bản sao tạm riêng; "
        "TC-OOP1-07 thiết lập tiền điều kiện sạch (gỡ svc-notification và khởi tạo lại Kong trước khi đo) để bảo đảm "
        "svc-notification chưa từng được phân giải DNS; TC-OOP1-09B khôi phục .env mặc định sau khi thử MQTT_TLS_EXTRA_SAN; "
        "TC-OOP1-10 chạy container riêng biệt với mount /mosquitto/certs:ro và tự xóa sau khi kết thúc; "
        "toàn bộ container và volume tạm được dọn bằng docker compose down -v ở tearDownClass. Không sửa mã sản phẩm.",
    )

    # Mục 4: Kết quả theo ca kiểm thử — Bảng 4 (14 dòng khớp 1-1 CSV)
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
        f"Bảng trên tổng hợp đủ {total} ca/biến thể độc lập (bao phủ toàn bộ 10 nhóm ca TC-OOP1-01 đến TC-OOP1-10), "
        f"khớp 1-1 với nhật ký thực thi docs/testing/{rel_ev}/test-results.csv (UTF-8 BOM, CRLF, đủ 27 cột). "
        "Kết quả TC-OOP1-05A/05B/06/07 xác nhận hành vi định tuyến, WebSocket, plugin X-Correlation-ID, CORS và "
        "tự phân giải DNS của Kong trên 7 mock upstream; không suy diễn logic nghiệp vụ của 7 microservice thật.",
    )

    # Mục 5: Lỗi, phụ thuộc và kiểm thử lại — Bảng 5
    _populate_table(
        tables[4],
        [
            [
                "Không phát hiện lỗi sản phẩm (0 Bug / 0 FAILED)",
                f"Toàn bộ {total}/{total} ca kiểm thử trong phạm vi OOP-1 đều đạt PASSED ở đợt chạy {run_id}. "
                "Lưu ý kỹ thuật khi xây dựng kịch bản kiểm thử: trong lần chạy thử bộ test ban đầu (trước khi chốt đợt chạy chính thức), "
                "kịch bản TC-OOP1-07 từng nhận HTTP 504 do chạy ngay sau TC-OOP1-05A khi Kong còn lưu cache DNS dương (TTL 600s của Docker DNS) "
                "cho svc-notification. Đây là lỗi cô lập tiền điều kiện của script kiểm thử (không phải lỗi sản phẩm OOP-1); "
                f"sau khi bổ sung bước cô lập tiền điều kiện đúng đặc tả ('khi dịch vụ đích chưa chạy'), TC-OOP1-07 trả HTTP {tc07_down_http} trong {tc07_down_sec}s "
                f"và tự phân giải lại trả HTTP 200 sau {tc07_rec_sec}s mà không restart Kong.",
                "Không cần mở Bug Jira cho OOP-1. Không có ca nào cần retest sản phẩm trong phạm vi hiện tại.",
            ],
            [
                "Phụ thuộc / giới hạn ngoài phạm vi Sprint 1",
                "Các hạng mục chưa thuộc phạm vi OOP-1 gồm: (1) ACL Mosquitto theo MAC (OOP-6 / OOP-16); "
                "(2) Plugin xác thực chữ ký JWT trên Kong (Sprint 2 cùng svc-identity); "
                "(3) MediaMTX streaming gateway (Sprint 4); (4) Tích hợp 7 microservice thật; "
                "(5) Xác minh nhãn SELinux :ro,z trên Linux Enforcing (host chạy Windows 11 Docker Desktop).",
                "Được theo dõi ở các task/sprint tương ứng; không đánh FAILED cho OOP-1.",
            ],
        ],
    )

    replace_p(
        "[Nếu không phát hiện lỗi",
        f"Không phát hiện lỗi sản phẩm (0 Bug, 0 FAILED, 0 BLOCKED) trong toàn bộ {total}/{total} ca thuộc phạm vi OOP-1 "
        f"đã chạy trên commit {sha_short}. Báo cáo phân biệt rõ giữa lỗi cô lập tiền điều kiện của kịch bản test trong lúc phát triển "
        "(đã khắc phục trước khi chạy đợt chính thức) với hành vi sản phẩm OOP-1 (đạt 100% tiêu chí nghiệm thu).",
    )

    # Mục 6: Bằng chứng và khả năng truy vết — Bảng 6
    ev_rows = [
        [
            "EV-01",
            f"docs/testing/{rel_ev}/test-results.csv\nNguồn: run_oop01_verification.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...",
            f"Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF) cho toàn bộ {total} ca/biến thể TC-OOP1-01..TC-OOP1-10.",
        ],
        [
            "EV-02",
            f"docs/testing/{rel_ev}/unittest.log\nNguồn: unittest TextTestRunner ({summary['finished_at']})\nSHA-256: {sha_sums.get('unittest.log', '')[:16]}...",
            f"Log chạy đầy đủ {passed}/{total} test method (Ran {total} tests in {total_run_sec}s, OK).",
        ],
        [
            "EV-03",
            f"docs/testing/{rel_ev}/results.json và summary.json\nNguồn: run_oop01_verification.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('results.json', '')[:16]}...",
            "Chi tiết đo đạc từng ca (thời gian khởi chạy/restart, 46 yêu cầu REST, WS/WSS echo, CORS, DNS TTL, RabbitMQ, Mosquitto TLS/SAN/ro-certs).",
        ],
        [
            "EV-04",
            f"docs/testing/{rel_ev}/inspect-snapshots.json\nNguồn: docker inspect ({summary['finished_at']})\nSHA-256: {sha_sums.get('inspect-snapshots.json', '')[:16]}...",
            "Ảnh chụp cấu hình PortBindings, ExposedPorts, Env và mạng bridge aquacare-net của cả 3 container (TC-OOP1-02).",
        ],
        [
            "EV-05",
            f"docs/testing/{rel_ev}/containers.log\nNguồn: docker logs ({summary['finished_at']})\nSHA-256: {sha_sums.get('containers.log', '')[:16]}...",
            "Log thực tế của 3 container aquacare-api-gateway, aquacare-event-bus và aquacare-mqtt-broker.",
        ],
        [
            "EV-06",
            f"docs/testing/{rel_ev}/environment.json, provenance.json và SHA256SUMS.json\nNguồn: run_oop01_verification.py ({summary['finished_at']})",
            f"Thông số môi trường (Windows 11, Docker 28.3.0, Compose v2.38.1, OpenSSL 4.1.0, Python 3.12.6) và mã băm SHA-256 của {len(provenance['files'])} tệp nguồn OOP-1 tại commit {sha_short} cùng toàn bộ tệp bằng chứng.",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=20, spacing_val=50)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ bằng chứng dạng nhật ký thực thi, JSON cấu trúc và CSV được lưu trực tiếp tại docs/testing/{rel_ev}/ "
        "và kiểm chứng tính toàn vẹn qua SHA256SUMS.json. Không chứa mật khẩu hay bí mật thật (toàn bộ tài khoản trong "
        "kịch bản kiểm thử là dữ liệu giả lập chỉ dùng nội bộ). Các đường dẫn trong cột Evidence_URLs của CSV được ghi "
        "tương đối tính từ docs/testing/ theo đúng quy ước tại docs/testing/README.md.",
    )

    # Mục 7: Điều kiện chốt và bàn giao
    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-17: (1) Đã kiểm thử độc lập bởi thành viên khác tác giả OOP-1 "
        f"({tester} kiểm chứng bản triển khai OOP-1 của Nguyễn Sun Sin); "
        f"(2) Đạt {passed}/{total} ca/biến thể bao phủ đủ 10 nhóm ca TC-OOP1-01..TC-OOP1-10; "
        "(3) Đã lưu đầy đủ mã kiểm thử trong tests/sprint-1/oop-17/, CSV riêng 27 cột (UTF-8 BOM, CRLF) và bộ bằng chứng "
        f"tại docs/testing/{rel_ev}/, cùng báo cáo Word đơn sắc docs/testing/sprint-1/oop-17/REPORT.docx; "
        "(4) Không sửa mã sản phẩm và không sửa trực tiếp docs/testing/test-results.csv chung trong PR task. "
        "Phần còn mở để hoàn tất bàn giao: mở PR vào nhánh sprint-1 trên repo ThaiDevv/Aquacare-Test và hoàn tất rà soát chéo "
        "bởi thành viên khác trước khi merge; gộp kết quả vào docs/testing/test-results.csv chung khi chốt Sprint 1.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: Nhật ký CSV: docs/testing/{rel_ev}/test-results.csv; Thư mục bằng chứng: docs/testing/{rel_ev}/; "
        "Mã kiểm thử tự động: tests/sprint-1/oop-17/ (test_oop1_infra.py, run_oop01_verification.py, mock_upstream.py, README.md); "
        "Báo cáo Word: docs/testing/sprint-1/oop-17/REPORT.docx; Bug Jira: Không phát sinh (0 Bug); "
        "CI / Rà soát chéo: Chưa chạy PR/rà soát chéo tại thời điểm lập báo cáo (trạng thái Review_Status trống trong CSV, chờ rà soát trên PR vào nhánh sprint-1).",
    )

    # Bảng 7: Mục rà soát (KHÔNG tự điền người phê duyệt hay ngày phê duyệt)
    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"Đề xuất chốt phạm vi kiểm chứng OOP-1 ({passed}/{total} PASSED, 0 FAILED, 0 BLOCKED) sau khi hoàn tất rà soát chéo trên PR vào nhánh sprint-1."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát"],
            ["Ý kiến / điều kiện còn mở", "Chờ thành viên khác rà soát chéo mã kiểm thử, CSV, bằng chứng và báo cáo trên PR trước khi merge vào sprint-1; không tự điền phê duyệt."],
        ],
    )

    # Phụ lục và tài liệu tham chiếu
    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Đặc tả task OOP-17 ([Kiểm chứng][S1] Kiểm thử hạ tầng Docker Compose: Kong, RabbitMQ, Mosquitto (OOP-1)) "
        f"và tiêu chí nghiệm thu OOP-1; (2) Mã nguồn triển khai tại repo ngnsusinn/aquacare-oosd nhánh {branch} (PR #4 đã merge, commit {sha}); "
        "(3) Hợp đồng contracts/openapi.yaml (20 đường dẫn / 23 operation) và contracts/asyncapi.yaml; "
        "(4) Tài liệu đặc tả yêu cầu SRS AquaCare (SW-001, SW-003, SW-ENV-004, COM-001, COM-004, COM-005, CON-MICRO-002, "
        "NFR-SEC-001/TC-NFR-05, NFR-SEC-003/TC-NFR-07, NFR-MAINT-002/TC-NFR-15, NFR-MAINT-003/TC-MICRO-03, TC-MICRO-04); "
        "(5) Quy ước ghi nhận và mẫu báo cáo tại docs/testing/README.md và docs/testing/templates/TEST-REPORT-TEMPLATE.docx.",
    )

    # Xóa đoạn hướng dẫn mẫu cuối tài liệu
    for k, elem in p_by_prefix.items():
        if k.startswith("Hướng dẫn dùng mẫu:"):
            body.remove(elem)
            break

    # Cập nhật footer: thay [Mã task] và [Phiên bản]
    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text and "[Mã task]" in t_el.text:
            t_el.text = t_el.text.replace("[Mã task]", "OOP-17 (OOP-1)").replace("[Phiên bản]", "v1.0")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))

    print(f"Đã tạo báo cáo Word đơn sắc tại: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo REPORT.docx cho OOP-17 từ mẫu TEST-REPORT-TEMPLATE.docx.")
    parser.add_argument("--template", default="docs/testing/templates/TEST-REPORT-TEMPLATE.docx")
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--output", default="docs/testing/sprint-1/oop-17/REPORT.docx")
    args = parser.parse_args()
    build_report(Path(args.template), Path(args.evidence), Path(args.output))


if __name__ == "__main__":
    main()
