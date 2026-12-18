"""Sinh báo cáo Word đơn sắc docs/testing/sprint-1/oop-18/REPORT.docx từ mẫu chính thức
docs/testing/templates/TEST-REPORT-TEMPLATE.docx và dữ liệu thực tế trong thư mục RUN-*.

Chỉ dùng thư viện chuẩn Python (zipfile + xml.etree.ElementTree), bảo toàn 100% trình bày
đơn sắc, font Times New Roman, bảng viền mảnh D9D9D9, header/footer và số trang của mẫu.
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
        serialized = re.sub(
            r"<\?xml[^>]*\?>\s*<w:[a-zA-Z0-9]+[^>]*>",
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n" + orig_open_tag,
            serialized,
            count=1,
        )
    return serialized.encode("utf-8")


def build_report(template_path: Path, evidence_dir: Path, out_path: Path, version: str = "v1.0") -> None:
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
    passed = counts.get("PASSED", 0)
    failed = counts.get("FAILED", 0)
    blocked = counts.get("BLOCKED", 0)
    skipped = counts.get("SKIPPED", 0)
    not_run = counts.get("NOT_RUN", 0)
    pass_rate = f"{summary['pass_rate']:.2f}%" if summary.get("pass_rate") is not None else "N/A"
    conclusion_rate = f"{summary['conclusion_rate']:.2f}%"
    rel_ev = f"sprint-1/oop-18/{run_id}"

    unittest_log = (evidence_dir / "unittest.log").read_text(encoding="utf-8")
    m_dur = re.search(r"Ran \d+ tests in ([0-9.]+)s", unittest_log)
    total_run_sec = m_dur.group(1) if m_dur else "N/A"

    all_passed = failed == 0 and blocked == 0 and skipped == 0 and not_run == 0 and passed == total
    decision_short = (
        "Đề xuất đủ điều kiện chốt phạm vi OOP-4 (chờ rà soát chéo trên PR vào nhánh sprint-1)"
        if all_passed
        else f"Chưa đủ điều kiện chốt — còn {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED cần xử lý"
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
    assert len(tables) == 7, f"Expected 7 tables in template, got {len(tables)}"

    for p in paragraphs:
        pstyle = p.find("w:pPr/w:pStyle", NS)
        if pstyle is not None and pstyle.get(f"{{{W_NS}}}val") == "Heading1":
            _add_keep_next(p)

    _set_paragraph_text(
        paragraphs[1],
        "Khuôn Spring Boot 3 (Java 21, Maven multi-module) và 5 dịch vụ Java — OOP-4 / OOP-18",
    )

    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-18 / OOP-4 (Khuôn Spring Boot 3 & 5 dịch vụ Java) / OOP-18 (Kiểm chứng OOP-4)"],
            ["Phiên bản / ngày lập", f"{version} / 18/12/2026 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{run_id} / Sprint 1"],
            ["Người lập / người thực hiện", f"{tester} (QA độc lập, khác tác giả OOP-4 Trần Duy Tân) — unittest + JUnit 5 (tests/sprint-1/oop-18/, services/svc-common/src/test/)"],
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
        raise KeyError(f"Không tìm thấy đoạn văn mẫu bắt đầu bằng: {prefix!r}")

    replace_p(
        "[Nêu kết quả chính",
        f"Khuôn Spring Boot 3 và 5 dịch vụ Java của OOP-4 trên nhánh {branch} (repo ngnsusinn/aquacare-oosd, "
        f"PR #15 đã merge, commit {sha}) đã được kiểm thử độc lập trên toàn bộ 10 nhóm ca kiểm thử "
        f"(12 bản ghi thực thi từ TC-OOP4-01 đến TC-OOP4-10, gồm 03A/03B/03C) trong đợt chạy {run_id}. "
        f"Kết quả hành vi: {passed}/{total} PASSED, {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED, {not_run} NOT_RUN. "
        f"Quyết định đề xuất: {decision_short}. "
        "Lưu ý: báo cáo chỉ xác nhận phạm vi khuôn nền tảng Spring Boot 3 và tích hợp cục bộ OOP-1/OOP-3, "
        "không suy ra mức sẵn sàng production hoặc nghiệp vụ các Sprint 2+.",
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
        "Giới hạn bằng chứng: chạy cục bộ trên Windows Docker Desktop (WSL2, SELinux=N/A), "
        "chưa chạy trên Supabase Cloud thật (chỉ kiểm tra cấu hình ENV và chế độ FLYWAY_ENABLED=false cục bộ); "
        "services/svc-common/pom.xml chưa khai báo spring-boot-starter-test nên runner chỉ thêm dependency scope=test trên bản sao tạm để chạy JUnit 5.",
    )

    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Phạm vi đã kiểm tra: POM cha Maven multi-module (services/pom.xml), module nền services/svc-common, "
        "5 dịch vụ Java (svc-identity:8081, svc-pond-config:8082, svc-iot-device:8083, svc-commerce-ops:8086, svc-notification:8087), "
        "Dockerfile multi-stage, services/docker-compose.java.yml, .env.example, docker-compose.yml gốc, "
        "tích hợp Kong (OOP-1) và PostgreSQL 7 schema/7 role + bảng telemetry_logs (OOP-3). "
        "Đối chiếu SRS CON-TECH-001, CON-MICRO-001, CON-MICRO-002, SW-002, SW-ENV-008, NFR-MAINT-002 (TC-NFR-15), "
        "NFR-MAINT-003 (TC-MICRO-03, TC-MICRO-04) và Phụ lục B.5.2. "
        "Ngoài phạm vi đợt này (không đánh FAILED cho OOP-4): " + "; ".join(summary.get("out_of_scope_not_failed", [])) + ".",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: {version} — 18/12/2026 (+07:00) — {tester} — Phát hành báo cáo kiểm thử đợt chạy {run_id} "
        f"cho commit {sha_short} (nhánh {branch}, PR #15 OOP-4 đã merge).",
    )

    _populate_table(
        tables[2],
        [
            ["Build / commit", f"Repo ngnsusinn/aquacare-oosd, nhánh {branch} (PR #15 OOP-4 đã merge), commit SHA đầy đủ: {sha}"],
            ["Môi trường / dữ liệu", "LOCAL (bản sao tạm cô lập qua mkdtemp); .env sinh ngẫu nhiên mật khẩu giả lập cho riêng lượt chạy (không dùng bí mật thật)"],
            [
                "Nền tảng / công cụ",
                f"{env_info['os']}; SELinux={env_info['selinux']}; Docker Engine {env_info['docker_server_version']} "
                f"(Client {env_info['docker_client_version']}); {env_info['compose_version']}; Python {env_info['python']}; "
                f"Maven/JDK: {env_info.get('maven_jdk', env_info['maven_image'])}",
            ],
            [
                "Phụ thuộc / cấu hình",
                f"Builder image: {env_info['maven_image']}; Runtime base: {env_info['runtime_base_image']}; "
                "Compose profile local-db gồm 9 container (api-gateway, event-bus, mqtt-broker, postgres + 5 dịch vụ Java) trên mạng aquacare-net",
            ],
            [
                "Thời gian / thực hiện",
                f"Bắt đầu: {summary['started_at']}; Kết thúc: {summary['finished_at']} (thời lượng unittest {total_run_sec}s); "
                "Chế độ: AUTOMATED (python tests/sprint-1/oop-18/run_oop04_verification.py)",
            ],
        ],
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        f"Phương pháp thực thi: sao chép cô lập các thư mục cần thiết từ nguồn kiểm chứng ({sha_short}) sang thư mục tạm, "
        "không sửa mã nguồn gốc trong aquacare-oosd hay trong repo test. Chạy Maven multi-module build và Checkstyle từng module con "
        "(kèm thử âm tính chèn AvoidStarImport), chạy riêng từng lớp JUnit 5 cho svc-common trên bản sao tạm, kiểm tra fail-fast thiếu/trống/unset .env, "
        "khởi chạy sạch 9 container Docker Compose, kiểm tra hardening + cấu hình build context ./services, outage/recovery Postgres, "
        "24 giao dịch qua Kong (20 GET /api/v1/alerts + 4 dịch vụ còn lại) đối chiếu JSON logstash, ma trận 5x5 cô lập quyền + "
        "FLYWAY_ENABLED=false (0 log FlywayExecutor) và force-recreate độc lập svc-identity. Toàn bộ container/volume/temp dir được dọn ở tearDownClass.",
    )

    ev_id_map = {
        "TC-OOP4-01": "EV-01, EV-02, EV-03, EV-08",
        "TC-OOP4-02": "EV-01, EV-02, EV-08",
        "TC-OOP4-03A": "EV-01, EV-02, EV-04, EV-08",
        "TC-OOP4-03B": "EV-01, EV-02, EV-04, EV-08",
        "TC-OOP4-03C": "EV-01, EV-02, EV-04, EV-08",
        "TC-OOP4-04": "EV-01, EV-02, EV-05, EV-06, EV-08",
        "TC-OOP4-05": "EV-01, EV-02, EV-05, EV-06, EV-08",
        "TC-OOP4-06": "EV-01, EV-02, EV-06, EV-08",
        "TC-OOP4-07": "EV-01, EV-02, EV-06, EV-08",
        "TC-OOP4-08": "EV-01, EV-02, EV-06, EV-07, EV-08",
        "TC-OOP4-09": "EV-01, EV-02, EV-06, EV-08",
        "TC-OOP4-10": "EV-01, EV-02, EV-06, EV-08",
    }
    table4_rows: list[list[str]] = []
    for row, case_obj in zip(csv_rows, results_doc["cases"]):
        tc_cell = f"{row['Test_Case_ID']} ({row['Execution_ID']})\nSRS: {row['Requirement_IDs']} [{case_obj['srs_ref']}]"
        exp_cell = f"Dữ liệu: {row['Test_Data']}\nKỳ vọng: {row['Expected_Result']}"
        act_cell = f"{row['Actual_Result']} (Thời lượng: {row['Duration_Seconds']}s)"
        ev_refs = ev_id_map.get(row["Test_Case_ID"], "EV-01, EV-02, EV-08")
        st_cell = f"{row['Status']}\n{ev_refs} ({run_id})"
        table4_rows.append([tc_cell, exp_cell, act_cell, st_cell])
    _populate_table(tables[3], table4_rows, font_sz=18, spacing_val=35)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên liệt kê đầy đủ {total} bản ghi (bao phủ TC-OOP4-01 đến TC-OOP4-10, tách riêng 03A/03B/03C), "
        f"khớp 1-1 với docs/testing/{rel_ev}/test-results.csv (UTF-8 BOM, CRLF, đủ 27 cột).",
    )

    # Phân biệt lỗi sản phẩm (nếu có) và quan sát/phụ thuộc ngoài phạm vi
    failed_cases = [c for c in results_doc["cases"] if c["status"] != "PASSED"]
    table5_rows: list[list[str]] = []
    if not failed_cases:
        table5_rows.append(
            [
                "Không phát hiện lỗi sản phẩm (0 Bug / 0 FAILED)",
                f"Toàn bộ {passed}/{total} bản ghi kiểm thử trong phạm vi OOP-4 đạt PASSED ở đợt chạy {run_id}.",
                "Không cần mở Bug Jira cho OOP-4 ở đợt chạy này.",
            ]
        )
    else:
        for fc in failed_cases:
            table5_rows.append(
                [
                    f"{fc['test_case_id']} ({fc['status']})",
                    fc["actual_result"],
                    "Cần rà soát nguyên nhân và mở Bug nhãn kiem-chung liên kết OOP-4 nếu là lỗi sản phẩm.",
                ]
            )

    table5_rows.append(
        [
            "Quan sát kỹ thuật (không chặn chốt OOP-4)",
            "(1) services/svc-common/pom.xml chưa khai báo spring-boot-starter-test (scope=test), nên runner/CI thêm tạm khi chạy JUnit 5; "
            "(2) CorrelationIdFilter gọi incomingHeader.trim() trước regex nên giá trị chỉ có CRLF ở cuối (ví dụ \"abc\\r\\n\") bị cắt thành \"abc\" thay vì sinh UUID v4 (trường hợp chèn \"abc\\r\\nX-Injected: 1\" vẫn bị chặn và sinh UUID v4); "
            "(3) DB_PASSWORD_FEEDING_VISION và DB_PASSWORD_AI_RAG trong services/docker-compose.java.yml dùng mặc định :-change_me_* (ngoài 5 dịch vụ Java); "
            "(4) Trên Windows có git core.autocrlf=true, aquacare-oosd/.gitattributes chưa khóa eol=lf cho infra/ (mới khóa deploy/mosquitto/* và db/init/*) nên file .sh trong infra/ bị checkout CRLF trên máy Windows dù blob Git là LF — runner đã chuẩn hóa LF trong bản sao tạm khi dựng Compose; "
            "(5) Trong lần chạy thử phát triển đầu tiên của bộ test, TC-OOP4-06 từng kiểm nhầm /health gốc phải bằng đúng {\"status\":\"UP\"} trong khi Spring Boot Actuator trả thêm mảng groups [live, liveness, readiness, ready] ở /health gốc (vẫn giữ show-details: never, không lộ components/details) — đã chỉnh assertion đúng đặc tả trước đợt chạy chính thức.",
            "Ghi nhận để nhóm cân nhắc cải thiện ở các sprint tiếp theo.",
        ]
    )
    table5_rows.append(
        [
            "Phụ thuộc / giới hạn ngoài phạm vi",
            "Nghiệp vụ REST Sprint 2+, Spring Security/JWT/RBAC, RabbitMQ/MQTT trong Java (OOP-7), "
            "Supabase Cloud thật, và đo bao phủ nghiệp vụ >= 80%; host Windows Docker Desktop (SELinux=N/A).",
            "Theo dõi ở các task/sprint tương ứng; không đánh FAILED cho OOP-4.",
        ]
    )
    _populate_table(tables[4], table5_rows, font_sz=19, spacing_val=40)

    replace_p(
        "[Nếu không phát hiện lỗi",
        f"Kết quả đợt chạy {run_id}: {passed}/{total} PASSED, {failed} FAILED, {blocked} BLOCKED. "
        "Báo cáo tách bạch rõ lỗi sản phẩm (nếu có), 5 quan sát kỹ thuật nhỏ (pom test dependency, .trim() với CRLF cuối chuỗi, "
        "default mật khẩu 2 service Python, .gitattributes infra/ CRLF trên Windows, nhóm groups trên /health gốc) và phần ngoài phạm vi Sprint 1.",
    )

    ev_rows = [
        ["EV-01", f"docs/testing/{rel_ev}/test-results.csv\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...", f"Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF) cho {total} bản ghi TC-OOP4-01..10."],
        ["EV-02", f"docs/testing/{rel_ev}/unittest.log\nSHA-256: {sha_sums.get('unittest.log', '')[:16]}...", f"Kết quả unittest TextTestRunner ({total} test, {total_run_sec}s)."],
        ["EV-03", f"docs/testing/{rel_ev}/maven-build.log & checkstyle-negative.log\nSHA-256: {sha_sums.get('maven-build.log', '')[:16]}...", "Log mvn -B -q package, checkstyle:check từ 6/6 module và thử âm tính AvoidStarImport."],
        ["EV-04", f"docs/testing/{rel_ev}/junit-svc-common.log\nSHA-256: {sha_sums.get('junit-svc-common.log', '')[:16]}...", "Log thực thi riêng từng lớp JUnit 5 cho svc-common (CorrelationIdFilterTest, DatabaseReadinessHealthIndicatorTest, FlywayEnvEnvironmentPostProcessorTest)."],
        ["EV-05", f"docs/testing/{rel_ev}/compose-build.log\nSHA-256: {sha_sums.get('compose-build.log', '')[:16]}...", "Log kiểm tra fail-fast thiếu .env và docker compose --profile local-db up -d --build build 5 image Java."],
        ["EV-06", f"docs/testing/{rel_ev}/containers.log & inspect-snapshots.json\nSHA-256: {sha_sums.get('containers.log', '')[:16]}...", "Log 9 container (gồm đoạn TC-OOP4-09 FLYWAY_ENABLED=false), snapshot hardening và compose ps cuối (9/9 healthy)."],
        ["EV-07", f"docs/testing/{rel_ev}/json-logs-sample.jsonl\nSHA-256: {sha_sums.get('json-logs-sample.jsonl', '')[:16]}...", "24 mẫu log JSON logstash đối chiếu qua Kong (20 GET /api/v1/alerts + 4 dịch vụ còn lại, TC-OOP4-08)."],
        ["EV-08", f"docs/testing/{rel_ev}/results.json, summary.json, environment.json, provenance.json, SHA256SUMS.json", f"Tổng hợp JSON, thông số môi trường và SHA-256 (working-tree + LF-normalized) của {len(provenance['files'])} tệp nguồn OOP-4 tại commit {sha_short}."],
    ]
    _populate_table(tables[5], ev_rows, font_sz=19, spacing_val=45)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ bằng chứng dạng log, JSON/JSONL và CSV được lưu tại docs/testing/{rel_ev}/ và xác minh toàn vẹn qua SHA256SUMS.json. "
        "Không chứa mật khẩu thật (toàn bộ mật khẩu trong kịch bản được sinh ngẫu nhiên tạm thời và đã kiểm tra 0 rò rỉ trong logs). "
        "Đường dẫn Evidence_URLs trong CSV ghi tương đối tính từ docs/testing/ theo quy ước docs/testing/README.md.",
    )

    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-18: (1) Kiểm thử độc lập bởi {tester} (khác tác giả OOP-4 Trần Duy Tân và không phải Nguyễn Phúc Cẩm Tú); "
        f"(2) Hoàn tất thực thi {total}/{total} bản ghi (TC-OOP4-01..10); "
        f"(3) Đã lưu mã kiểm thử tại tests/sprint-1/oop-18/, unit test JUnit 5 tại services/svc-common/src/test/java/..., "
        f"workflow CI tại .github/workflows/oop04-verification.yml, CSV 27 cột + bằng chứng tại docs/testing/{rel_ev}/ và REPORT.docx; "
        "(4) Không sửa mã sản phẩm trong aquacare-oosd và không sửa docs/testing/test-results.csv chung. "
        "Phần còn mở: mở PR vào nhánh sprint-1 trên ThaiDevv/Aquacare-Test, chờ rà soát chéo trước khi merge; chạy lại khi OOP-4 đồng bộ vào main.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: CSV: docs/testing/{rel_ev}/test-results.csv; Thư mục bằng chứng: docs/testing/{rel_ev}/; "
        "Mã kiểm thử: tests/sprint-1/oop-18/ và services/svc-common/src/test/java/; "
        "Workflow CI: .github/workflows/oop04-verification.yml (chưa chạy trên GitHub tại thời điểm lập báo cáo); "
        "Báo cáo Word: docs/testing/sprint-1/oop-18/REPORT.docx; Review_Status trong CSV để trống chờ rà soát chéo trên PR.",
    )

    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"{decision_short}."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát"],
            ["Ý kiến / điều kiện còn mở", "Chờ thành viên khác rà soát chéo mã kiểm thử, CSV, bằng chứng và báo cáo trên PR vào sprint-1; không tự điền phê duyệt."],
        ],
    )

    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Đặc tả task OOP-18 ([Kiểm chứng][S1] Kiểm thử khuôn Spring Boot 3 và 5 dịch vụ Java (OOP-4)); "
        f"(2) Mã nguồn triển khai ngnsusinn/aquacare-oosd nhánh {branch} (PR #15 đã merge, commit {sha}); "
        "(3) SRS AquaCare (CON-TECH-001, CON-MICRO-001, CON-MICRO-002, SW-002, SW-ENV-008, NFR-MAINT-002/TC-NFR-15, NFR-MAINT-003/TC-MICRO-03, TC-MICRO-04, Phụ lục B.5.2); "
        "(4) docs/testing/README.md và docs/testing/templates/TEST-REPORT-TEMPLATE.docx.",
    )

    for k, elem in p_by_prefix.items():
        if k.startswith("Hướng dẫn dùng mẫu:"):
            body.remove(elem)
            break

    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text and "[Mã task]" in t_el.text:
            t_el.text = t_el.text.replace("[Mã task]", "OOP-18 (OOP-4)").replace("[Phiên bản]", version)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))

    print(f"Đã tạo báo cáo Word đơn sắc tại: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo REPORT.docx đơn sắc cho OOP-18 từ mẫu chung.")
    parser.add_argument("--template", default="docs/testing/templates/TEST-REPORT-TEMPLATE.docx")
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--output", default="docs/testing/sprint-1/oop-18/REPORT.docx")
    parser.add_argument("--version", default="v1.0")
    args = parser.parse_args()
    build_report(Path(args.template), Path(args.evidence), Path(args.output), version=args.version)


if __name__ == "__main__":
    main()
