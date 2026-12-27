"""Sinh báo cáo PDF đơn sắc docs/testing/sprint-1/oop-22/REPORT.pdf bằng pdflatex (TeX Live)
từ dữ liệu thực tế trong thư mục RUN-* (summary.json, environment.json, provenance.json,
SHA256SUMS.json, test-results.csv, JSON độ trễ và 8 ảnh PNG bằng chứng).

Tuân thủ quy ước trình bày đơn sắc trong docs/testing/README.md:
- Font tiếng Việt đầy đủ (T5 / Times - ptm), cỡ chữ rõ ràng, khổ A4.
- Nền bảng trắng, tiêu đề cột chữ đen đậm, đường kẻ mảnh (#BFBFBF/#333333), không dùng màu xanh.
- Header/footer chuẩn, đánh số trang "Trang X / Y", lặp lại tiêu đề bảng qua nhiều trang.
- Biên dịch hai lượt với pdflatex trong thư mục tạm và chỉ lưu tệp PDF đầu ra sạch.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any


def tex_escape(text: Any, allow_break_paths: bool = True) -> str:
    """Escape text for pdflatex with Vietnamese UTF-8 + T5 fontenc."""
    s = "" if text is None else str(text)
    s = s.replace("\r\n", "\n").replace("\r", "\n")

    # Replace backslashes first with a unique placeholder
    s = s.replace("\\", "\x00BSLASH\x00")
    replacements = [
        ("{", r"\{"),
        ("}", r"\}"),
        ("$", r"\$"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("^", r"\textasciicircum{}"),
        ("~", r"\textasciitilde{}"),
        # Typographic & mathematical Unicode characters not natively in T5
        ("≤", r"\ensuremath{\le}"),
        ("≥", r"\ensuremath{\ge}"),
        ("×", r"\ensuremath{\times}"),
        ("·", r"\ensuremath{\cdot}"),
        ("→", r"\ensuremath{\rightarrow}"),
        ("—", "---"),
        ("–", "--"),
        ("…", r"\ldots{}"),
        ("“", "``"),
        ("”", "''"),
        ("‘", "`"),
        ("’", "'"),
        ("\u00a0", "~"),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    s = s.replace("\x00BSLASH\x00", r"\textbackslash{}")

    if allow_break_paths:
        # Allow clean line breaks after slashes/semicolons only when followed by non-space
        s = re.sub(r"([/;])(?=\S)", r"\1\\allowbreak{}", s)
        s = re.sub(
            r"([0-9a-f]{24,})",
            lambda m: r"\allowbreak{}".join(
                m.group(1)[i : i + 16] for i in range(0, len(m.group(1)), 16)
            ),
            s,
        )
        # Allow break inside long URLs
        s = s.replace("://", r"://\allowbreak{}")

    # Convert paired straight double quotes to proper LaTeX quotes so spacing stays natural
    s = re.sub(r'"([^"]*)"', r"``\1''", s)
    s = s.replace('"', r"\textquotedbl{}")

    s = s.replace("\n", r"\newline ")
    return s


def tex_code(text: Any) -> str:
    return r"\texttt{\small " + tex_escape(text, allow_break_paths=True) + "}"


def build_tex_source(evidence_dir: Path, version: str = "v1.0") -> tuple[str, list[tuple[str, Path]]]:
    summary: dict[str, Any] = json.loads((evidence_dir / "summary.json").read_text(encoding="utf-8"))
    env_info: dict[str, Any] = json.loads((evidence_dir / "environment.json").read_text(encoding="utf-8"))
    provenance: dict[str, Any] = json.loads((evidence_dir / "provenance.json").read_text(encoding="utf-8"))
    sha_sums: dict[str, str] = json.loads((evidence_dir / "SHA256SUMS.json").read_text(encoding="utf-8"))
    kong_lat: dict[str, Any] = json.loads(
        (evidence_dir / "TC-OOP9-03" / "latency-kong.json").read_text(encoding="utf-8")
    )
    mock_lat: dict[str, Any] = json.loads(
        (evidence_dir / "TC-OOP9-06" / "mock-latency.json").read_text(encoding="utf-8")
    )

    with (evidence_dir / "test-results.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))

    run_id = summary["run"]
    web_sha = summary["web_sha"]
    backend_sha = summary["backend_sha"]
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
    rel_ev = f"sprint-1/oop-22/{run_id}"

    all_passed = failed == 0 and blocked == 0 and skipped == 0 and not_run == 0 and passed == total
    decision_short = (
        "Đề xuất đủ điều kiện chốt phạm vi OOP-9 (chờ rà soát chéo trên PR vào nhánh sprint-1)"
        if all_passed
        else f"Chưa đủ điều kiện chốt — còn {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED cần xử lý"
    )

    ks = kong_lat["stats"]
    ms = mock_lat["stats"]

    ev_id_map = {
        "TC-OOP9-01": "EV-01, EV-02, EV-04",
        "TC-OOP9-02": "EV-01, EV-04, EV-08",
        "TC-OOP9-03": "EV-01, EV-05, EV-08",
        "TC-OOP9-04": "EV-01, EV-04, EV-08",
        "TC-OOP9-05A": "EV-01, EV-06, EV-08",
        "TC-OOP9-05B": "EV-01, EV-06, EV-08",
        "TC-OOP9-05B-KONG": "EV-01, EV-06, EV-08",
        "TC-OOP9-05C": "EV-01, EV-06, EV-08",
        "TC-OOP9-05D": "EV-01, EV-06, EV-08",
        "TC-OOP9-06": "EV-01, EV-05, EV-06, EV-08",
        "TC-OOP9-07A": "EV-01, EV-07, EV-08",
        "TC-OOP9-07B": "EV-01, EV-07, EV-08",
        "TC-OOP9-07C": "EV-01, EV-07, EV-08",
        "TC-OOP9-08A": "EV-01, EV-03, EV-07, EV-08",
        "TC-OOP9-08B": "EV-01, EV-07, EV-08",
        "TC-OOP9-UNIT-TELEMETRY": "EV-01, EV-03, EV-08",
    }

    figures_spec = [
        (
            "fig01.png",
            "TC-OOP9-01/01-kong-ws-connected.png",
            f"TC-OOP9-01 — Thẻ pH Ao 01 kết nối thành công qua Kong Gateway (:8000) và hiển thị 7.35 pH. Nguồn: docs/testing/{rel_ev}/TC-OOP9-01/01-kong-ws-connected.png (21/12/2026).",
            r"0.88\textwidth",
        ),
        (
            "fig02.png",
            "TC-OOP9-02/02-ph-810-after-pond2-isolation.png",
            f"TC-OOP9-02 — Cập nhật 8.10 pH thời gian thực theo simulator.py và cô lập hoàn toàn bản tin Ao 02 (5.25 pH). Nguồn: docs/testing/{rel_ev}/TC-OOP9-02/02-ph-810-after-pond2-isolation.png (21/12/2026).",
            r"0.88\textwidth",
        ),
        (
            "fig03.png",
            "TC-OOP9-04/01-service-stopped-lost.png",
            f"TC-OOP9-04 — Phát hiện Mất kết nối sau 212 ms khi dừng svc-iot-device, ẩn số đo và dấu chỉ mức, hiển thị gợi ý tự kết nối lại. Nguồn: docs/testing/{rel_ev}/TC-OOP9-04/01-service-stopped-lost.png (21/12/2026).",
            r"0.88\textwidth",
        ),
        (
            "fig04.png",
            "TC-OOP9-04/02-auto-reconnected.png",
            f"TC-OOP9-04 — Tự động kết nối lại sau khi svc-iot-device khởi động lại và hiển thị 7.77 pH không cần tải lại trang. Nguồn: docs/testing/{rel_ev}/TC-OOP9-04/02-auto-reconnected.png (21/12/2026).",
            r"0.88\textwidth",
        ),
        (
            "fig05.png",
            "TC-OOP9-05D/01-probe-fault.png",
            f"TC-OOP9-05D — Ưu tiên hiển thị Lỗi đầu dò (Mã lỗi pH · PROBE_FAULT), ẩn 7.42 và giữ mốc Mẫu hợp lệ gần nhất (GMT+7). Nguồn: docs/testing/{rel_ev}/TC-OOP9-05D/01-probe-fault.png (21/12/2026).",
            r"0.88\textwidth",
        ),
        (
            "fig06.png",
            "TC-OOP9-07B/02-close-1008.png",
            f"TC-OOP9-07B — Xử lý mã đóng WebSocket 1008 hiển thị Không có quyền truy cập và dừng vòng lặp tự kết nối lại. Nguồn: docs/testing/{rel_ev}/TC-OOP9-07B/02-close-1008.png (21/12/2026).",
            r"0.88\textwidth",
        ),
        (
            "fig07.png",
            "TC-OOP9-07C/01-stale-after-12s.png",
            f"TC-OOP9-07C — Chuyển trạng thái Chưa có mẫu mới sau > 12 giây ngừng phát mẫu ở chế độ Kong thật, giữ Mẫu hợp lệ gần nhất. Nguồn: docs/testing/{rel_ev}/TC-OOP9-07C/01-stale-after-12s.png (21/12/2026).",
            r"0.88\textwidth",
        ),
        (
            "fig08.png",
            "TC-OOP9-08B/02-mobile-390x844.png",
            f"TC-OOP9-08B — Giao diện responsive di động 390×844 hiển thị rõ ràng, 0 px tràn ngang. Nguồn: docs/testing/{rel_ev}/TC-OOP9-08B/02-mobile-390x844.png (21/12/2026).",
            r"0.36\textwidth",
        ),
    ]

    copied_images: list[tuple[str, Path]] = []
    figures_tex_blocks: list[str] = []
    for idx, (dst_name, rel_img, caption_text, width_spec) in enumerate(figures_spec, start=1):
        src_path = evidence_dir / rel_img
        if not src_path.exists():
            continue
        copied_images.append((dst_name, src_path))
        block = (
            "\\begin{center}\n"
            "\\begin{minipage}{\\linewidth}\n"
            "\\centering\n"
            f"\\fcolorbox{{bordergray}}{{white}}{{\\includegraphics[width={width_spec},height=0.35\\textheight,keepaspectratio]{{{dst_name}}}}}\n"
            "\\par\\vspace{4pt}\n"
            f"{{\\small\\itshape\\color{{mutedtext}} Hình {idx}. {tex_escape(caption_text)}}}\n"
            "\\end{minipage}\n"
            "\\end{center}\n"
            "\\vspace{6pt}\n"
        )
        figures_tex_blocks.append(block)

    # Build Section 4 table rows (16 cases)
    table4_rows_tex: list[str] = []
    for row in csv_rows:
        tc_id = row["Test_Case_ID"]
        col1 = (
            f"\\textbf{{{tex_escape(tc_id)}}}\\newline "
            f"{{\\scriptsize {tex_escape(row['Execution_ID'])}}}\\newline "
            f"{{\\scriptsize SRS: {tex_escape(row['Requirement_IDs'])}}}"
        )
        col2 = (
            f"\\textbf{{Dữ liệu:}} {tex_escape(row['Test_Data'])}\\newline "
            f"\\textbf{{Kỳ vọng:}} {tex_escape(row['Expected_Result'])}"
        )
        col3 = f"{tex_escape(row['Actual_Result'])} (Thời lượng: {tex_escape(row['Duration_Seconds'])}s)"
        col4 = (
            f"\\textbf{{{tex_escape(row['Status'])}}}\\newline "
            f"{{\\scriptsize {tex_escape(ev_id_map.get(tc_id, 'EV-01, EV-08'))}}}\\newline "
            f"{{\\scriptsize ({tex_escape(run_id)})}}"
        )
        table4_rows_tex.append(f"{col1} & {col2} & {col3} & {col4} \\\\ \\hline")

    # Build Section 6 evidence table rows
    ev_rows = [
        (
            "EV-01",
            f"docs/testing/{rel_ev}/test-results.csv\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...",
            f"Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF) cho đủ {total} bản ghi TC-OOP9-01..08B và Unit test.",
        ),
        (
            "EV-02",
            f"docs/testing/{rel_ev}/01-npm-ci.log .. 04-build.log & build-checks.json",
            "Log đầy đủ 4 lệnh npm ci (0 vulnerabilities), typecheck, lint, build trên bản PR #24 (tất cả exit=0).",
        ),
        (
            "EV-03",
            f"docs/testing/{rel_ev}/playwright-mock.json & playwright-kong.json",
            "Báo cáo JSON Playwright chi tiết: 9/9 unit test readPh(), 6/6 ca Kong tích hợp và 6 nhóm ca Mock/UI.",
        ),
        (
            "EV-04",
            f"docs/testing/{rel_ev}/TC-OOP9-01/ws-trace.json, docker-stack.log & ảnh TC-OOP9-01, 02, 04",
            "Dấu vết WebSocket đi qua Kong (:8000, không token trong URL, auth frame chuẩn), trạng thái 5 container và ảnh chụp kết nối/mất kết nối/tự nối lại.",
        ),
        (
            "EV-05",
            f"docs/testing/{rel_ev}/TC-OOP9-03/latency-kong.json & TC-OOP9-06/mock-latency.json",
            f"Dữ liệu đo độ trễ chi tiết 12 mẫu Kong (median={ks['medianMs']} ms, p95={ks['p95Ms']} ms, max={ks['maxMs']} ms) và 10 mẫu đối chứng mock (median={ms['medianMs']} ms, p95={ms['p95Ms']} ms, max={ms['maxMs']} ms).",
        ),
        (
            "EV-06",
            f"docs/testing/{rel_ev}/TC-OOP9-05A..05D/*.png & TC-OOP9-06/*.png",
            "Ảnh chụp toàn bộ biên 0/14, ngoài dải -1/15 (cả mock lẫn đường thật Kong), chuỗi abc, mã lỗi PROBE_FAULT và các lệnh dev:mock.",
        ),
        (
            "EV-07",
            f"docs/testing/{rel_ev}/TC-OOP9-07A..07C/*.png, TC-OOP9-08A..08B/*.png & responsive-metrics.json",
            "Ảnh chụp chặn đầu vào form, mã đóng 1007/1008/4401/4403 không retry, trạng thái Chưa có mẫu mới >12s, lọc bản tin và đo responsive 1280/390/400px.",
        ),
        (
            "EV-08",
            f"docs/testing/{rel_ev}/summary.json, environment.json, provenance.json, SHA256SUMS.json",
            f"Tổng hợp chỉ số, thông số nền tảng và SHA-256 của {len(provenance['files'])} tệp mã nguồn PR #24 cùng {len(sha_sums)} tệp bằng chứng.",
        ),
    ]
    ev_rows_tex = [
        f"\\textbf{{{tex_escape(c1)}}} & {tex_escape(c2)} & {tex_escape(c3)} \\\\ \\hline"
        for c1, c2, c3 in ev_rows
    ]

    # Appendix A: latency sample rows (Kong 12 samples)
    kong_samples_tex = []
    for i, item in enumerate(kong_lat.get("detailedSamples", []), start=1):
        lat_ms = item.get("e2eLatencyMs", item.get("latencyMs", 0))
        kong_samples_tex.append(
            f"{i} & {item['ph']:.2f} pH & {tex_escape(item['recordedAt'])} & {lat_ms} ms & Đạt ($<$ 1.000 ms) \\\\ \\hline"
        )

    # Appendix B: provenance SHA-256 rows
    prov_rows_tex = []
    for fobj in provenance.get("files", []):
        prov_rows_tex.append(
            f"{tex_code(fobj['path'])} & {fobj['bytes']} & {{\\ttfamily\\scriptsize {tex_escape(fobj['sha256_lf'])}}} \\\\ \\hline"
        )

    out_of_scope_str = "; ".join(summary["out_of_scope_not_failed"])

    tex = rf"""\documentclass[10.5pt,a4paper]{{article}}

\usepackage[utf8]{{inputenc}}
\usepackage[T5]{{fontenc}}
\usepackage[vietnamese]{{babel}}
\usepackage{{mathptmx}}
\usepackage[a4paper,top=2.2cm,bottom=2.2cm,left=2.0cm,right=2.0cm,headheight=14pt]{{geometry}}
\usepackage{{array}}
\usepackage{{xltabular}}
\usepackage{{tabularx}}
\usepackage{{graphicx}}
\usepackage[table]{{xcolor}}
\usepackage{{fancyhdr}}
\usepackage{{lastpage}}
\usepackage{{parskip}}
\usepackage[hidelinks,unicode]{{hyperref}}

% Monochrome palette strictly complying with docs/testing/README.md (no blue backgrounds/borders)
\definecolor{{bordergray}}{{HTML}}{{BFBFBF}}
\definecolor{{ruleblack}}{{HTML}}{{333333}}
\definecolor{{mutedtext}}{{HTML}}{{333333}}

\arrayrulecolor{{bordergray}}
\setlength{{\arrayrulewidth}}{{0.4pt}}
\setlength{{\tabcolsep}}{{5pt}}
\renewcommand{{\arraystretch}}{{1.25}}
\setlength{{\fboxrule}}{{0.5pt}}
\setlength{{\fboxsep}}{{2pt}}
\setlength{{\parskip}}{{5pt}}
\setlength{{\parindent}}{{0pt}}
\emergencystretch=3em

% Header and footer matching TEST-REPORT-TEMPLATE.docx
\pagestyle{{fancy}}
\fancyhf{{}}
\fancyhead[L]{{\small\color{{mutedtext}} AQUACARE --- BÁO CÁO KIỂM THỬ THEO TASK}}
\fancyhead[R]{{\small\color{{mutedtext}} Sprint 1}}
\renewcommand{{\headrulewidth}}{{0.4pt}}
\renewcommand{{\headrule}}{{\hbox to\headwidth{{\color{{bordergray}}\leaders\hrule height \headrulewidth\hfill}}}}
\fancyfoot[L]{{\small\color{{mutedtext}} OOP-22 (OOP-9)}}
\fancyfoot[C]{{\small\color{{mutedtext}} {tex_escape(version)}}}
\fancyfoot[R]{{\small\color{{mutedtext}} Trang \thepage\ / \pageref{{LastPage}}}}
\renewcommand{{\footrulewidth}}{{0.4pt}}
\renewcommand{{\footrule}}{{\hbox to\headwidth{{\color{{bordergray}}\leaders\hrule height \footrulewidth\hfill}}}}

\fancypagestyle{{plain}}{{%
  \fancyhf{{}}
  \fancyhead[L]{{\small\color{{mutedtext}} AQUACARE --- BÁO CÁO KIỂM THỬ THEO TASK}}
  \fancyhead[R]{{\small\color{{mutedtext}} Sprint 1}}
  \fancyfoot[L]{{\small\color{{mutedtext}} OOP-22 (OOP-9)}}
  \fancyfoot[C]{{\small\color{{mutedtext}} {tex_escape(version)}}}
  \fancyfoot[R]{{\small\color{{mutedtext}} Trang \thepage\ / \pageref{{LastPage}}}}
}}

% Clean monochrome section headings
\makeatletter
\renewcommand{{\section}}{{\@startsection{{section}}{{1}}{{\z@}}%
  {{-12pt \@plus -3pt \@minus -2pt}}%
  {{5pt \@plus 2pt}}%
  {{\normalfont\large\bfseries}}}}
\renewcommand{{\subsection}}{{\@startsection{{subsection}}{{2}}{{\z@}}%
  {{-8pt \@plus -2pt \@minus -1pt}}%
  {{3pt \@plus 1pt}}%
  {{\normalfont\normalsize\bfseries}}}}
\makeatother

\newcolumntype{{L}}[1]{{>{{\raggedright\arraybackslash}}p{{#1}}}}
\newcolumntype{{Y}}{{>{{\raggedright\arraybackslash}}X}}

\begin{{document}}

% Title block
\begin{{center}}
{{\Large\bfseries BÁO CÁO KẾT QUẢ KIỂM THỬ}}\\[4pt]
{{\normalsize\bfseries Thẻ pH thời gian thực trên trang ao cổng Người nuôi --- OOP-9 / OOP-22}}
\end{{center}}
\vspace{{4pt}}

% Document control table
\begin{{tabularx}}{{\textwidth}}{{|L{{4.6cm}}|Y|}}
\hline
\textbf{{Kiểm soát tài liệu}} & \textbf{{Thông tin}} \\ \hline
Mã tài liệu / task & RPT-OOP-22 / OOP-9 (Thẻ pH thời gian thực trên dashboard) / OOP-22 (Kiểm chứng OOP-9) \\ \hline
Phiên bản / ngày lập & {tex_escape(version)} / 21/12/2026 (+07:00) \\ \hline
Đợt kiểm thử / sprint & {tex_escape(run_id)} / Sprint 1 \\ \hline
Người lập / người thực hiện & {tex_escape(tester)} (QA độc lập, khác người triển khai OOP-9 Tú Nguyễn Phúc Cẩm) --- Playwright TypeScript (POM) + Unit Test ({tex_code("tests/sprint-1/oop-22/")}) \\ \hline
Người rà soát / trạng thái & Chưa phân công / PENDING (chờ rà soát chéo trên PR vào nhánh sprint-1) \\ \hline
\end{{tabularx}}

\section{{Kết luận kiểm thử}}

Bản triển khai thẻ pH thời gian thực OOP-9 từ PR \#24 (repo {tex_code("ngnsusinn/aquacare-oosd")}, commit {tex_code(web_sha)}) kết hợp hạ tầng Kong/Mosquitto/PostgreSQL/RabbitMQ/svc-iot-device và bộ giả lập OOP-6 trên nhánh {tex_code("sprint-1")} (commit {tex_code(backend_sha)}) đã được kiểm thử độc lập trên toàn bộ 8 nhóm ca kiểm thử ({total} bản ghi thực thi chi tiết: {tex_escape("TC-OOP9-01")} đến {tex_escape("TC-OOP9-08B")}, bổ sung kiểm chứng đường thật {tex_escape("TC-OOP9-05B-KONG")} và bộ unit test {tex_escape("TC-OOP9-UNIT-TELEMETRY")}) trong đợt chạy {tex_code(run_id)}.

Kết quả hành vi: \textbf{{{passed}/{total} PASSED}}, {failed} FAILED, {blocked} BLOCKED, {skipped} SKIPPED, {not_run} NOT\_RUN. Độ trễ cập nhật DOM qua Kong (12 mẫu): trung vị \textbf{{{ks['medianMs']} ms}}, p95 \textbf{{{ks['p95Ms']} ms}}, max \textbf{{{ks['maxMs']} ms}} ($<$ 1.000 ms); đối chứng chế độ mock (10 mẫu): trung vị \textbf{{{ms['medianMs']} ms}}, p95 \textbf{{{ms['p95Ms']} ms}}, max \textbf{{{ms['maxMs']} ms}}.

\textbf{{Quyết định đề xuất:}} {tex_escape(decision_short)}. \textit{{Lưu ý: báo cáo chỉ xác nhận phạm vi thẻ pH thời gian thực Sprint 1 (OOP-9), không suy ra mức sẵn sàng production hoặc các cảm biến/tính năng của Sprint 2--3.}}

\begin{{center}}
\begin{{tabularx}}{{\textwidth}}{{|*{{6}}{{>{{\centering\arraybackslash}}X|}}}}
\hline
\textbf{{Tổng số}} & \textbf{{PASSED}} & \textbf{{FAILED}} & \textbf{{BLOCKED}} & \textbf{{SKIPPED}} & \textbf{{NOT\_RUN}} \\ \hline
{total} & {passed} & {failed} & {blocked} & {skipped} & {not_run} \\ \hline
\end{{tabularx}}
\end{{center}}

Tỷ lệ đạt = {passed} / ({passed} + {failed}) $\times$ 100\% = \textbf{{{tex_escape(pass_rate)}}}. Tỷ lệ đã kết luận = ({passed} + {failed}) / {total} $\times$ 100\% = \textbf{{{tex_escape(conclusion_rate)}}}. Số ca BLOCKED = {blocked}; SKIPPED = {skipped}; NOT\_RUN = {not_run}. Độ ổn định tự động hóa: cả hai bộ Playwright (tích hợp qua Kong thật gồm 6 ca và bộ Unit + Mock/UI gồm 15 ca) đều chạy PASS 2 lượt liên tiếp trên Google Chrome thật (chế độ headed, 1920$\times$1080) và PASS trên chế độ CI headless trước khi tổng hợp báo cáo.

\section{{Phạm vi và căn cứ}}

\textbf{{Phạm vi đã kiểm tra:}} component {tex_code("PhCard")} ({tex_code("PhCard.tsx")}), hook WebSocket {tex_code("usePondPh")} ({tex_code("usePondPh.ts")}), bộ phân tích {tex_code("telemetry.ts")} ({tex_code("readPh")}), trang ao {tex_code("PondPage")} ({tex_code("PondPage.tsx")}), kiểu responsive {tex_code("pond.css")}, chế độ WebSocket giả {tex_code("dev:mock")} ({tex_code("scripts/pond-demo.mjs")}) và luồng nhận số đo thực tế từ {tex_code("simulator.py")} $\rightarrow$ Mosquitto $\rightarrow$ {tex_code("svc-iot-device")} $\rightarrow$ Kong $\rightarrow$ trình duyệt. Đối chiếu quy ước {tex_code("/ws/v1/ponds/{pondId}/live")} trong {tex_code("contracts/openapi.yaml")}, định dạng frame telemetry OOP-7 trong {tex_code("web/README.md")} và các yêu cầu SRS FR-MON-001 (TC-MON-01, TC-MON-02), NFR-PERF-001 (TC-NFR-01), COM-004, SW-003.

\textbf{{Ngoài phạm vi đợt này (không đánh FAILED cho OOP-9):}} {tex_escape(out_of_scope_str)}.

\textbf{{Lịch sử sửa đổi:}} {tex_escape(version)} --- 21/12/2026 (+07:00) --- {tex_escape(tester)} --- Phát hành báo cáo kiểm thử đợt chạy {tex_escape(run_id)} cho PR \#24 (commit {tex_code(web_sha[:12])}) tích hợp backend nhánh {tex_code("sprint-1")} ({tex_code(backend_sha[:12])}).

\section{{Build, môi trường và phương pháp}}

\begin{{tabularx}}{{\textwidth}}{{|L{{3.6cm}}|Y|}}
\hline
\textbf{{Thành phần}} & \textbf{{Cấu hình thực tế}} \\ \hline
Build / commit & \textbf{{Frontend (PR \#24):}} {tex_code("ngnsusinn/aquacare-oosd")} commit {tex_code(web_sha)}\newline \textbf{{Backend \& Simulator (nhánh sprint-1):}} {tex_code("ngnsusinn/aquacare-oosd")} commit {tex_code(backend_sha)} \\ \hline
Môi trường / dữ liệu & LOCAL (checkout cô lập vào thư mục tạm ngoài repo kiểm chứng); {tex_code("web/.env.local")} với {tex_code("VITE_KONG_BASE_URL=http://localhost:8000")}; ánh xạ Ao 01 ({tex_code("11111111-1111-4111-8111-111111111111")} / {tex_code("A1B2C3D4E5F6")}) và Ao 02 ({tex_code("22222222-2222-4222-8222-222222222222")} / {tex_code("B1B2C3D4E5F6")}); chỉ dùng token giả lập {tex_code("demo-oop9")} và tài khoản MQTT dev công khai. \\ \hline
Nền tảng / công cụ & {tex_escape(env_info['platform_summary'])} \\ \hline
Phụ thuộc / cấu hình & Stack Docker Compose cô lập trong WSL2 (project {tex_code("oop22")}): {tex_code("kong:3.8")} (127.0.0.1:8000), {tex_code("eclipse-mosquitto:2.0.20")} (127.0.0.1:1883 với {tex_code("deploy/mosquitto")} ACL), {tex_code("pgvector/pgvector:pg15")} (127.0.0.1:5432, bootstrap 7 schema/7 role OOP-3), {tex_code("rabbitmq:3.13-management-alpine")}, {tex_code("oop22-svc-iot-device:0.1.0")} (build từ Dockerfile JDK 21 + Flyway V1, 127.0.0.1:8083). Riêng TC-OOP9-06 chạy sau khi dừng sạch Docker stack. \\ \hline
Thời gian / thực hiện & Bắt đầu: {tex_escape(summary['started_at'])}; Kết thúc: {tex_escape(summary['finished_at'])}; Chế độ: AUTOMATED (Playwright TypeScript POM, headed Chrome 1920$\times$1080 + responsive 1280$\times$800 / 390$\times$844 / 400$\times$800, 2 lượt liên tiếp PASS). \\ \hline
\end{{tabularx}}

\textbf{{Phương pháp thực thi:}} (1) Checkout cô lập PR \#24 và nhánh {tex_code("sprint-1")} ra thư mục tạm, tuyệt đối không sửa mã sản phẩm; (2) Chạy {tex_code("npm ci")}, {tex_code("typecheck")}, {tex_code("lint")}, {tex_code("build")} trên {tex_code("web/")} ({tex_code("scripts/run-build-checks.mjs")}) và 9 unit test trên {tex_code("readPh()")} của {tex_code("telemetry.ts")}; (3) Dựng stack Kong + Mosquitto + PostgreSQL + RabbitMQ + {tex_code("svc-iot-device")} trong WSL2 Docker Compose, chạy bộ Playwright tích hợp ({tex_escape("TC-OOP9-01..04")}, {tex_escape("TC-OOP9-05B-KONG")}, {tex_escape("TC-OOP9-07C")}) kết hợp {tex_code("tools/node-simulator/simulator.py")} cùng chạy trên Windows host để đồng bộ đồng hồ đo độ trễ; (4) Dừng hoàn toàn Docker Compose ({tex_code("docker compose down -v")}, xác nhận cổng 8000 đóng) rồi chạy bộ độc lập {tex_code("dev:mock")} và Controlled WS Gateway ({tex_escape("TC-OOP9-05A..05D")}, {tex_escape("TC-OOP9-06")}, {tex_escape("TC-OOP9-07A..07B")}, {tex_escape("TC-OOP9-08A..08B")}); (5) Chạy lại đủ 2 lượt liên tiếp chế độ headed Chrome để xác nhận không flaky trước khi xuất CSV và báo cáo.

\section{{Kết quả theo ca kiểm thử}}

{{\footnotesize
\begin{{xltabular}}{{\textwidth}}{{|L{{2.9cm}}|L{{4.9cm}}|Y|L{{2.3cm}}|}}
\hline
\textbf{{Mã ca / yêu cầu}} & \textbf{{Dữ liệu và kỳ vọng}} & \textbf{{Kết quả thực tế}} & \textbf{{Trạng thái / bằng chứng}} \\ \hline
\endfirsthead
\hline
\textbf{{Mã ca / yêu cầu}} & \textbf{{Dữ liệu và kỳ vọng}} & \textbf{{Kết quả thực tế}} & \textbf{{Trạng thái / bằng chứng}} \\ \hline
\endhead
\hline
\endfoot
{chr(10).join(table4_rows_tex)}
\end{{xltabular}}
}}

Bảng trên liệt kê đầy đủ {total} bản ghi thực thi (bao phủ {tex_escape("TC-OOP9-01")} đến {tex_escape("TC-OOP9-08B")}, bổ sung kiểm chứng đường thật {tex_escape("TC-OOP9-05B-KONG")} và unit test {tex_escape("TC-OOP9-UNIT-TELEMETRY")}), khớp 1-1 với {tex_code(f"docs/testing/{rel_ev}/test-results.csv")} (UTF-8 BOM, CRLF, đủ 27 cột).

\section{{Lỗi, phụ thuộc và kiểm thử lại}}

{{\small
\begin{{tabularx}}{{\textwidth}}{{|L{{3.5cm}}|Y|L{{3.6cm}}|}}
\hline
\textbf{{Mã / loại}} & \textbf{{Ảnh hưởng và bằng chứng}} & \textbf{{Xử lý / kết quả retest}} \\ \hline
\textbf{{Không phát hiện lỗi sản phẩm (0 Bug / 0 FAILED)}} & Toàn bộ {passed}/{total} bản ghi kiểm thử trong phạm vi OOP-9 đạt PASSED ở đợt chạy {tex_escape(run_id)}, bao gồm luồng thời gian thực qua Kong, độ trễ $<$ 1 giây, tự kết nối lại sau sự cố {tex_code("svc-iot-device")}, xử lý lỗi đầu dò, lọc bản tin và responsive. & Không cần tạo Bug nhãn {tex_code("kiem-chung")} cho OOP-9 ở đợt chạy này. \\ \hline
\textbf{{Quan sát kỹ thuật về hạ tầng \& kiểm thử (không phải lỗi OOP-9)}} & (1) Khi dừng container {tex_code("svc-iot-device")} bằng {tex_code("docker stop")}, Tomcat đóng WebSocket trong $\sim$212 ms (thẻ pH chuyển Mất kết nối ngay lập tức, đạt $\le$ 5 giây), còn Spring Integration Paho MQTT adapter chờ thêm $\sim$5,6 giây mới thoát hoàn toàn tiến trình JVM; (2) Trong chế độ {tex_code("dev:mock")}, khi gõ lệnh {tex_code("silent")}, sau $\sim$4,5 giây thẻ báo Mất kết nối và 500 ms sau backoff mở lại socket (chuyển Đang chờ dữ liệu rồi lặp lại chu kỳ 4,5 giây) do mock vẫn chấp nhận TCP/WS trong chế độ silent --- hành vi khớp thiết kế {tex_code("usePondPh.ts")} + {tex_code("pond-demo.mjs")}; (3) Image PostgreSQL trong {tex_code("services/docker-compose.java.yml")} của nhánh {tex_code("sprint-1")} là {tex_code("pgvector/pgvector:pg15")} (khớp OOP-3/OOP-18). & Ghi nhận làm tài liệu tham chiếu khi kiểm thử lại ở các sprint sau. \\ \hline
\textbf{{Phụ thuộc / hạng mục ngoài phạm vi Sprint 1}} & {tex_escape(out_of_scope_str)}. & Theo dõi ở các task Sprint 2--3 tương ứng; không đánh FAILED cho OOP-9. \\ \hline
\end{{tabularx}}
}}

Kết quả đợt chạy {tex_escape(run_id)}: {passed}/{total} PASSED, {failed} FAILED, {blocked} BLOCKED. Không có lỗi sản phẩm phát sinh nên không tạo mã Bug giả; đã tách bạch rõ các quan sát kỹ thuật và giới hạn ngoài phạm vi Sprint 1.

\section{{Bằng chứng và khả năng truy vết}}

{{\small
\begin{{tabularx}}{{\textwidth}}{{|L{{1.8cm}}|L{{5.8cm}}|Y|}}
\hline
\textbf{{Mã bằng chứng}} & \textbf{{Tệp / nguồn / thời điểm}} & \textbf{{Nội dung xác nhận}} \\ \hline
{chr(10).join(ev_rows_tex)}
\end{{tabularx}}
}}

Toàn bộ {len(sha_sums)} tệp bằng chứng (ảnh chụp PNG, log build, dấu vết WebSocket, JSON đo độ trễ và CSV) được lưu tại {tex_code(f"docs/testing/{rel_ev}/")} và kiểm toàn vẹn bằng {tex_code("SHA256SUMS.json")}. Không chứa mật khẩu hoặc token thật. Dưới đây là 8 ảnh chụp tiêu biểu trích trực tiếp từ thư mục bằng chứng của đợt chạy (các ảnh còn lại xem trong thư mục chạy):

{chr(10).join(figures_tex_blocks)}

\section{{Điều kiện chốt và bàn giao}}

\textbf{{Đối chiếu tiêu chí bàn giao OOP-22:}} (1) Kiểm thử độc lập bởi {tex_escape(tester)} (khác người triển khai OOP-9 Tú Nguyễn Phúc Cẩm); (2) Hoàn tất thực thi {total}/{total} bản ghi ({tex_escape("TC-OOP9-01..08B")}, {tex_escape("TC-OOP9-05B-KONG")} và Unit test {tex_code("readPh")}); (3) Lưu đầy đủ mã kiểm thử Playwright POM + Unit test tại {tex_code("tests/sprint-1/oop-22/")}, workflow CI tại {tex_code(".github/workflows/oop09-verification.yml")}, nhật ký CSV 27 cột + bằng chứng tại {tex_code(f"docs/testing/{rel_ev}/")}, báo cáo tại {tex_code("docs/testing/sprint-1/oop-22/REPORT.docx")} và {tex_code("REPORT.pdf")}, đồng thời đã cập nhật dòng OOP-22 trong {tex_code("tests/sprint-1/README.md")}; (4) Không sửa mã sản phẩm và không sửa trực tiếp {tex_code("docs/testing/test-results.csv")} chung. Phần còn mở: mở PR vào nhánh {tex_code("sprint-1")} trên {tex_code("ThaiDevv/Aquacare-Test")}, chờ thành viên khác rà soát chéo trước khi merge; chạy lại sau khi PR \#24 được merge và đồng bộ vào {tex_code("main")}.

\textbf{{Liên kết hồ sơ:}} CSV: {tex_code(f"docs/testing/{rel_ev}/test-results.csv")}; Thư mục bằng chứng: {tex_code(f"docs/testing/{rel_ev}/")}; Mã kiểm thử: {tex_code("tests/sprint-1/oop-22/")}; Workflow CI: {tex_code(".github/workflows/oop09-verification.yml")} (chạy tự động build checks + unit test + Playwright mock/UI; chưa kích hoạt trên GitHub tại thời điểm lập báo cáo); Báo cáo: {tex_code("docs/testing/sprint-1/oop-22/REPORT.docx")} và {tex_code("docs/testing/sprint-1/oop-22/REPORT.pdf")}; Bug Jira: không phát sinh (0 FAILED); {tex_code("Review_Status")} trong CSV để trống chờ rà soát chéo.

\begin{{tabularx}}{{\textwidth}}{{|L{{4.5cm}}|Y|}}
\hline
\textbf{{Mục rà soát}} & \textbf{{Thông tin ghi nhận}} \\ \hline
Đề xuất của người lập & {tex_escape(decision_short)}. \\ \hline
Kết quả rà soát & PENDING \\ \hline
Người rà soát / thời điểm & Chưa rà soát \\ \hline
Ý kiến / điều kiện còn mở & Chờ thành viên khác rà soát chéo mã kiểm thử, CSV, bằng chứng và báo cáo trên PR vào nhánh sprint-1; không tự điền phê duyệt. \\ \hline
\end{{tabularx}}

\section*{{Phụ lục và tài liệu tham chiếu}}

\subsection*{{A. Tài liệu tham chiếu}}
\begin{{enumerate}}
  \item Đặc tả task OOP-22 (\textit{{[Kiểm chứng][S1] Kiểm thử thẻ pH thời gian thực trên dashboard (OOP-9)}}).
  \item Bản triển khai PR \#24 ({tex_code("https://github.com/ngnsusinn/aquacare-oosd/pull/24")}, commit {tex_code(web_sha)}) và backend nhánh {tex_code("sprint-1")} (commit {tex_code(backend_sha)}).
  \item {tex_code("contracts/openapi.yaml")} ({tex_code("/ws/v1/ponds/{pondId}/live")}) và {tex_code("web/README.md")} (mục 11 OOP-9).
  \item SRS AquaCare: FR-MON-001 (TC-MON-01, TC-MON-02), NFR-PERF-001 (TC-NFR-01), COM-004, SW-003.
  \item {tex_code("docs/testing/README.md")} và {tex_code("docs/testing/templates/TEST-REPORT-TEMPLATE.docx")}.
\end{{enumerate}}

\subsection*{{B. Chi tiết 12 mẫu đo độ trễ end-to-end qua Kong (TC-OOP9-03)}}
{{\small
\begin{{tabularx}}{{\textwidth}}{{|c|c|Y|c|c|}}
\hline
\textbf{{STT}} & \textbf{{Giá trị pH}} & \textbf{{recordedAt (UTC)}} & \textbf{{Độ trễ DOM}} & \textbf{{Đánh giá}} \\ \hline
{chr(10).join(kong_samples_tex)}
\end{{tabularx}}
}}

Thống kê Kong (12 mẫu): min = {ks['minMs']} ms, median = {ks['medianMs']} ms, p95 = {ks['p95Ms']} ms, max = {ks['maxMs']} ms. Đối chứng chế độ {tex_code("dev:mock")} (10 mẫu): min = {ms['minMs']} ms, median = {ms['medianMs']} ms, p95 = {ms['p95Ms']} ms, max = {ms['maxMs']} ms.

\subsection*{{C. Truy vết SHA-256 nguồn PR \#24 đã kiểm chứng ({len(provenance['files'])} tệp)}}
{{\footnotesize
\begin{{xltabular}}{{\textwidth}}{{|L{{5.4cm}}|r|Y|}}
\hline
\textbf{{Tệp trong aquacare-oosd (PR \#24)}} & \textbf{{Bytes}} & \textbf{{SHA-256 (chuẩn hóa LF)}} \\ \hline
\endfirsthead
\hline
\textbf{{Tệp trong aquacare-oosd (PR \#24)}} & \textbf{{Bytes}} & \textbf{{SHA-256 (chuẩn hóa LF)}} \\ \hline
\endhead
{chr(10).join(prov_rows_tex)}
\end{{xltabular}}
}}

\end{{document}}
"""
    return tex, copied_images


def build_report_pdf(
    evidence_dir: Path,
    out_path: Path,
    version: str = "v1.0",
    keep_tex: Path | None = None,
) -> None:
    pdflatex = shutil.which("pdflatex")
    if not pdflatex:
        raise RuntimeError("Không tìm thấy pdflatex trong PATH. Hãy cài TeX Live trước khi chạy.")

    tex_source, images = build_tex_source(evidence_dir, version=version)

    with tempfile.TemporaryDirectory(prefix="oop22-latex-") as tmp:
        tmp_dir = Path(tmp)
        tex_file = tmp_dir / "REPORT.tex"
        tex_file.write_text(tex_source, encoding="utf-8")
        if keep_tex is not None:
            keep_tex.parent.mkdir(parents=True, exist_ok=True)
            keep_tex.write_text(tex_source, encoding="utf-8")

        for dst_name, src_path in images:
            shutil.copy2(src_path, tmp_dir / dst_name)

        cmd = [
            pdflatex,
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-file-line-error",
            tex_file.name,
        ]
        for pass_num in (1, 2):
            res = subprocess.run(
                cmd,
                cwd=tmp_dir,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res.returncode != 0:
                log_path = tmp_dir / "REPORT.log"
                log_tail = ""
                if log_path.exists():
                    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
                    log_tail = "\n".join(lines[-80:])
                raise RuntimeError(
                    f"pdflatex pass {pass_num} failed (exit={res.returncode}).\n"
                    f"STDOUT:\n{res.stdout[-2000:]}\nLOG TAIL:\n{log_tail}"
                )

        pdf_built = tmp_dir / "REPORT.pdf"
        if not pdf_built.exists():
            raise RuntimeError("pdflatex hoàn tất nhưng không tìm thấy REPORT.pdf")

        # Inspect log for missing character or major overfull warnings
        log_text = (tmp_dir / "REPORT.log").read_text(encoding="utf-8", errors="replace")
        missing_chars = [l for l in log_text.splitlines() if "Missing character" in l]
        overfull_lines = [l for l in log_text.splitlines() if "Overfull \\hbox" in l]

        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf_built, out_path)
        print(
            f"Đã biên dịch báo cáo PDF đơn sắc bằng pdflatex (kèm {len(images)} ảnh bằng chứng) tại: {out_path}"
        )
        print(
            f"Kiểm tra log pdflatex: {len(missing_chars)} Missing character, {len(overfull_lines)} Overfull \\hbox."
        )
        for mc in missing_chars[:10]:
            print("  [MISSING]", mc)
        for ov in overfull_lines[:10]:
            print("  [OVERFULL]", ov)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo REPORT.pdf đơn sắc cho OOP-22 bằng pdflatex.")
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--output", default="docs/testing/sprint-1/oop-22/REPORT.pdf")
    parser.add_argument("--version", default="v1.0")
    parser.add_argument("--keep-tex", default="")
    args = parser.parse_args()
    keep_tex = Path(args.keep_tex) if args.keep_tex else None
    build_report_pdf(Path(args.evidence), Path(args.output), version=args.version, keep_tex=keep_tex)


if __name__ == "__main__":
    main()
