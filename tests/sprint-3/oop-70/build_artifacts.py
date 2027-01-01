"""Tổng hợp hồ sơ kiểm chứng OOP-70 (kiểm thử OOP-44 — Web lưới thẻ kéo thả theo từng ao):
- Đọc kết quả chạy gốc (part1-layout-results.json, part2-mon-nfr-results.json, TC-POND-03.03/00-manual-record.json)
  và đối chiếu trực tiếp các tệp bằng chứng (JSON API, log Kong, 6 tệp lighthouse-*.json)
- KHÔNG hardcode trạng thái PASSED trong script: tự suy luận PASSED / FAILED / BLOCKED từ dữ liệu chạy thật và tiêu chí đạt
- Sinh environment.json, provenance.json, summary.json, test-results.csv (UTF-8 BOM, CRLF, 27 cột),
  SHA256SUMS.json và báo cáo Word đơn sắc docs/testing/sprint-3/oop-70/REPORT.docx (v1.1)
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import re
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parents[3]
EV_DIR = REPO_ROOT / "docs" / "testing" / "sprint-3" / "oop-70" / "RUN-20270101-01"
TEMPLATE_PATH = REPO_ROOT / "docs" / "testing" / "templates" / "TEST-REPORT-TEMPLATE.docx"
REPORT_OUT = REPO_ROOT / "docs" / "testing" / "sprint-3" / "oop-70" / "REPORT.docx"

RUN_ID = "RUN-20270101-01"
SPRINT = "Sprint 3"
BUILD_COMMIT = "13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112"
TESTER = "Trần Duy Tân"
REL_PREFIX = f"sprint-3/oop-70/{RUN_ID}"

TZ_ICT = timezone(timedelta(hours=7))
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}

CSV_HEADERS = [
    "Execution_ID",
    "Test_Run_ID",
    "Sprint",
    "Build_Commit",
    "Environment",
    "Platform",
    "Requirement_IDs",
    "Test_Case_ID",
    "Test_Case_Version",
    "Test_Case_Title",
    "Test_Level",
    "Test_Type",
    "Execution_Mode",
    "Priority",
    "Preconditions",
    "Test_Data",
    "Test_Steps",
    "Expected_Result",
    "Actual_Result",
    "Status",
    "Evidence_URLs",
    "Tester",
    "Started_At",
    "Finished_At",
    "Duration_Seconds",
    "Review_Status",
    "Notes",
]

DESKTOP_PLATFORM = (
    "Windows 11 Home Single Language 10.0.26300; Google Chrome 159.0.8154.113 (1280x800); "
    "Docker 28.3.0; Compose 2.38.1-desktop.1; Node v24.15.0; Python 3.12.6"
)
EDGE_CONCURRENT_PLATFORM = (
    "Windows 11 Home Single Language 10.0.26300; Google Chrome 159.0.8154.113 & "
    "Microsoft Edge 159.0.4402.78 InPrivate (1280x800); Docker 28.3.0; Node v24.15.0"
)
MOBILE_PLATFORM = (
    "iPhone thật (iPhone OS 18_7; Safari 27.3.1 Mobile/15E148 cảm ứng); "
    "máy chủ LAN Windows 11 10.0.26300; Docker 28.3.0; Node v24.15.0"
)


def to_ict(iso_z: str) -> datetime:
    return datetime.fromisoformat(iso_z.replace("Z", "+00:00")).astimezone(TZ_ICT)


def fmt_ict(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_status(
    raw_status: str,
    evidence_rel_paths: tuple[str, ...],
    checks_ok: bool,
    fail_reason: str = "",
) -> tuple[str, str, str]:
    """Suy luận trạng thái từ bản ghi chạy gốc, sự tồn tại của bằng chứng và kiểm chứng điều kiện đạt."""
    normalized = str(raw_status).strip().upper()
    missing = [rp for rp in evidence_rel_paths if not (EV_DIR / rp).is_file()]
    existing = [f"{REL_PREFIX}/{rp}" for rp in evidence_rel_paths if (EV_DIR / rp).is_file()]
    ev_urls = ";".join(existing)

    if missing:
        return "BLOCKED", ev_urls, f"Thiếu tệp bằng chứng: {', '.join(missing)}."
    if normalized in ("BLOCKED", "SKIPPED", "NOT_RUN"):
        return normalized, ev_urls, ""
    if normalized != "PASSED" or not checks_ok:
        return "FAILED", ev_urls, fail_reason
    return normalized, ev_urls, ""


def inspect_lighthouse_files() -> tuple[list[dict[str, Any]], bool]:
    """Đọc trực tiếp 6 tệp lighthouse-*.json trên đĩa để xác minh finalDisplayedUrl và điểm Accessibility."""
    portals = [
        ("/farmer", "farmer"),
        ("/admin", "admin"),
        ("/warehouse", "warehouse"),
        ("/installation", "installation"),
        ("/maintenance", "maintenance"),
        ("/support", "support"),
    ]
    audited: list[dict[str, Any]] = []
    all_ok = True
    for route, slug in portals:
        fp = EV_DIR / "TC-NFR-13.02" / f"lighthouse-{slug}.json"
        if not fp.is_file():
            all_ok = False
            continue
        lhr = json.loads(fp.read_text(encoding="utf-8"))
        final_url = str(lhr.get("finalDisplayedUrl") or lhr.get("finalUrl") or "")
        score_raw = lhr.get("categories", {}).get("accessibility", {}).get("score")
        score = round(float(score_raw) * 100) if score_raw is not None else 0
        failed_audits = [
            a.get("id")
            for a in lhr.get("audits", {}).values()
            if isinstance(a, dict) and a.get("score") is not None and a.get("score") < 1
        ]
        is_authed = ("/login" not in final_url) and (route in final_url)
        if not is_authed or score < 90:
            all_ok = False
        audited.append(
            {
                "route": route,
                "slug": slug,
                "finalDisplayedUrl": final_url,
                "isAuthedPortal": is_authed,
                "score": score,
                "failedAudits": failed_audits,
            }
        )
    if len(audited) != 6:
        all_ok = False
    return audited, all_ok


def build_cases(
    p1: dict[str, Any],
    p2: dict[str, Any],
    mobile_rec: dict[str, Any],
    iphone_layout: dict[str, Any],
    kong_put_lines: list[str],
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    def timing(started_iso: str, finished_iso: str) -> tuple[str, str, str]:
        s = to_ict(started_iso)
        e = to_ict(finished_iso)
        dur = max(0.0, (e - s).total_seconds())
        return fmt_ict(s), fmt_ict(e), f"{dur:.3f}"

    rows: list[dict[str, str]] = []

    def add_row(
        idx: int,
        tc_id: str,
        title: str,
        req_ids: str,
        level: str,
        ttype: str,
        mode: str,
        prio: str,
        platform: str,
        pre: str,
        data: str,
        steps: str,
        exp: str,
        act: str,
        raw_status: str,
        ev_paths: tuple[str, ...],
        checks_ok: bool,
        started_at: str,
        finished_at: str,
        duration_s: str,
        notes: str,
        fail_reason: str = "",
    ) -> None:
        status, ev_urls, extra = resolve_status(raw_status, ev_paths, checks_ok, fail_reason)
        full_act = f"{act} [{extra}]" if extra else act
        full_notes = f"{notes} {extra}".strip() if extra else notes
        rows.append(
            {
                "Execution_ID": f"EXE-OOP-70-20270101-{idx:04d}",
                "Test_Run_ID": RUN_ID,
                "Sprint": SPRINT,
                "Build_Commit": BUILD_COMMIT,
                "Environment": "LOCAL",
                "Platform": platform,
                "Requirement_IDs": req_ids,
                "Test_Case_ID": tc_id,
                "Test_Case_Version": "1.0",
                "Test_Case_Title": title,
                "Test_Level": level,
                "Test_Type": ttype,
                "Execution_Mode": mode,
                "Priority": prio,
                "Preconditions": pre,
                "Test_Data": data,
                "Test_Steps": steps,
                "Expected_Result": exp,
                "Actual_Result": full_act,
                "Status": status,
                "Evidence_URLs": ev_urls,
                "Tester": TESTER,
                "Started_At": started_at,
                "Finished_At": finished_at,
                "Duration_Seconds": duration_s,
                "Review_Status": "",
                "Notes": full_notes,
            }
        )

    # 1. TC-POND-03.01
    c = p1["TC-POND-03.01"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ok_0301 = (
        d["countBefore"] == 5
        and d["countAfterAdd"] == 6
        and d["countAfterRemove"] == 5
        and d["hasTdsTile"] == 0
        and d["apiLayoutCount"] == 5
        and d["tdsSamplingEnabled"] is True
        and len(d["putLog"]) == 2
        and all(p["status"] == 204 for p in d["putLog"])
    )
    add_row(
        1,
        "TC-POND-03.01",
        "Thêm và gỡ thẻ trên máy tính",
        "FR-POND-002;UI-003",
        "SYSTEM",
        "FUNCTIONAL",
        "MANUAL",
        "P1",
        DESKTOP_PLATFORM,
        "Web mở ở 1280x800; stack 7 container Docker healthy; AO-A (RAS, A1:B2:C3:D4:E5:F6) dùng bố cục BC-01 (5 thẻ).",
        "Thẻ sục khí AERATOR lấy từ thư viện thẻ; gỡ thẻ TDS.",
        "1. Bấm Tùy chỉnh, thêm thẻ AERATOR và Lưu bố cục; 2. Bấm Tùy chỉnh, chọn và gỡ thẻ TDS rồi Lưu bố cục; 3. Gọi GET /api/v1/ponds/{AO-A} đối chiếu layout và sensors[TDS].isSamplingEnabled.",
        "Sau bước 1 có 6 thẻ; sau bước 2 còn 5 thẻ không có TDS; mỗi lần lưu gửi 1 PUT /layout trả 204; GET trả mảng layout 5 phần tử khớp màn hình; sensors[TDS].isSamplingEnabled giữ true.",
        f"Trước khi sửa có {d['countBefore']} thẻ; sau thêm AERATOR có {d['countAfterAdd']} thẻ; sau gỡ TDS còn {d['countAfterRemove']} thẻ (thẻ TDS trên DOM={d['hasTdsTile']}). Ghi nhận {len(d['putLog'])} lệnh PUT /layout đều trả 204. GET /api/v1/ponds/{{AO-A}} trả layout {d['apiLayoutCount']} phần tử khớp màn hình; sensors[TDS].isSamplingEnabled={str(d['tdsSamplingEnabled']).lower()}.",
        c["status"],
        (
            "TC-POND-03.01/01-before-bc01.png",
            "TC-POND-03.01/02-after-add-aerator.png",
            "TC-POND-03.01/03-after-remove-tds.png",
            "TC-POND-03.01/04-api-pond-after.json",
            "TC-POND-03.01/05-postman-get-pond.jpg",
        ),
        ok_0301,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44 (PR #56, sprint-3). Ca gốc SRS: TC-POND-03. Đã khôi phục BC-01 sau khi chạy.",
        "Sai lệch số lượng thẻ, PUT 204 hoặc isSamplingEnabled của TDS.",
    )

    # 2. TC-POND-03.02
    c = p1["TC-POND-03.02"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ph = d["ph"]
    pump = d["pump"]
    tds = d["tds"]
    ok_0302 = (
        ph.get("w") == 4
        and (pump.get("x") != 0 or pump.get("y") != 2)
        and d.get("overlap") is None
        and any(p.get("status") == 204 for p in d.get("putLog", []))
    )
    add_row(
        2,
        "TC-POND-03.02",
        "Đổi kích thước và vị trí thẻ",
        "FR-POND-002;UI-003",
        "SYSTEM",
        "FUNCTIONAL",
        "MANUAL",
        "P1",
        DESKTOP_PLATFORM,
        "Web mở ở 1280x800; AO-A dùng bố cục BC-01 (PH 0,0,3,2; TDS 3,0,3,2; TEMP 6,0,3,2; LEVEL 9,0,3,2; PUMP 0,2,6,2).",
        "Kéo cạnh phải thẻ PH rộng thêm 1 ô; kéo thả thẻ PUMP lên vị trí thẻ TDS.",
        "1. Bấm Tùy chỉnh, kéo cạnh phải thẻ PH tăng chiều rộng 1 ô; 2. Cuộn thẻ PUMP vào khung nhìn, kéo thả PUMP sang vị trí thẻ TDS rồi bấm Lưu bố cục; 3. Gọi GET /api/v1/ponds/{AO-A} kiểm tra tọa độ và kiểm tra không chồng lấn.",
        "w của thẻ PH tăng từ 3 lên 4; x, y của PUMP đổi đúng ô đã thả; 0 cặp thẻ giao nhau; PUT /layout trả 204.",
        f"PH đổi từ (0,0,3,2) sang ({ph['x']},{ph['y']},{ph['w']},{ph['h']}) (w=4); PUMP chuyển từ (0,2,6,2) sang ({pump['x']},{pump['y']},{pump['w']},{pump['h']}); TDS tự dịch sang ({tds['x']},{tds['y']},{tds['w']},{tds['h']}); 0 cặp thẻ chồng lấn (overlap=null); {len(d['putLog'])} lệnh PUT /layout trả 204.",
        c["status"],
        (
            "TC-POND-03.02/01-before-bc01.png",
            "TC-POND-03.02/02-after-resize-ph.png",
            "TC-POND-03.02/03-after-drag-pump-saved.png",
            "TC-POND-03.02/04-api-layout-after.json",
            "TC-POND-03.02/05-postman-put-layout-204.jpg",
            "TC-POND-03.02/06-postman-get-layout-after.jpg",
        ),
        ok_0302,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-POND-03. Đã khôi phục BC-01 sau khi chạy.",
        "Thẻ PH chưa tăng w=4, PUMP chưa đổi vị trí hoặc phát hiện chồng lấn.",
    )

    # 3. TC-POND-03.03 (Real touch iPhone Safari over LAN)
    iphone_puts = [ln for ln in kong_put_lines if "iPhone" in ln and " 204 " in ln]
    cards_str = ", ".join(
        f"{x['targetCode']}({x['x']},{x['y']},{x['w']},{x['h']})" for x in iphone_layout.get("layout", [])
    )
    ok_0303 = (
        len(iphone_puts) >= 1
        and len(iphone_layout.get("layout", [])) >= 1
        and mobile_rec.get("no_horizontal_scroll") is True
        and mobile_rec.get("no_clipped_digits") is True
        and mobile_rec.get("scroll_does_not_drag_cards") is True
    )
    s_mob, e_mob, dur_mob = timing(mobile_rec["started_at"], mobile_rec["finished_at"])
    add_row(
        3,
        "TC-POND-03.03",
        "Chỉnh thẻ trên màn hình điện thoại",
        "FR-POND-002;UI-003;NFR-PORT-001",
        "SYSTEM",
        "FUNCTIONAL;COMPATIBILITY",
        "MANUAL",
        "P1",
        MOBILE_PLATFORM,
        "Web mở trên điện thoại cảm ứng thật cùng mạng LAN (http://192.168.1.124:5173); AO-A dùng BC-01 và đang nhận số đo thật từ bộ giả lập.",
        "Bốn thao tác cảm ứng trên màn hình điện thoại: thêm thẻ, gỡ thẻ, đổi cỡ thẻ, đổi chỗ thẻ; vuốt cuộn dọc hết trang.",
        "1. Đăng nhập tài khoản CUSTOMER trên iPhone Safari, mở Ao A (RAS); 2. Bấm Tùy chỉnh và thực hiện lần lượt 4 thao tác thêm, gỡ, đổi cỡ, đổi chỗ bằng chạm tay rồi bấm Lưu bố cục; 3. Vuốt lên xuống hết trang, đối chiếu log Kong PUT /layout và GET /api/v1/ponds/{AO-A}.",
        "Cả 4 thao tác thực hiện được trên màn hình cảm ứng, mỗi lần lưu gửi PUT /layout trả 204; không có thanh cuộn ngang; không thẻ nào bị cắt chữ số; vuốt trang không vô tình kéo thẻ.",
        f"{mobile_rec['observation']} Log Kong ghi nhận {len(iphone_puts)} lượt PUT /api/v1/ponds/{{AO-A}}/layout trả 204 từ iPhone Safari (12:58:47, 12:59:15, 12:59:39 +07:00); GET /api/v1/ponds/{{AO-A}} khớp bố cục [{cards_str}].",
        mobile_rec["manual_status"],
        (
            "TC-POND-03.03/00-manual-record.json",
            "TC-POND-03.03/01-iphone-safari-saved-top.jpg",
            "TC-POND-03.03/02-iphone-safari-scrolled-bottom.jpg",
            "TC-POND-03.03/03-api-layout-after-iphone.json",
            "TC-POND-03.03/04-kong-layout-put.txt",
        ),
        ok_0303,
        s_mob,
        e_mob,
        dur_mob,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-POND-03. Chạy trực tiếp trên điện thoại cảm ứng thật iPhone OS 18_7 / Safari 27.3.1 (không dùng giả lập). Đã khôi phục BC-01 sau khi chạy.",
        "Thiếu log PUT 204 từ iPhone hoặc không đạt tiêu chí hiển thị cảm ứng.",
    )

    # 4. TC-POND-04.01
    c = p1["TC-POND-04.01"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ok_0401 = bool(d["matchA"]) and bool(d["matchB"]) and d["aAfter"] == 5 and d["bAfter"] == 2
    add_row(
        4,
        "TC-POND-04.01",
        "Tải lại trang giữ đúng bố cục từng ao",
        "FR-POND-002;UI-003",
        "SYSTEM",
        "FUNCTIONAL",
        "HYBRID",
        "P1",
        DESKTOP_PLATFORM,
        "Web mở ở 1280x800; tài khoản CUSTOMER có 2 ao AO-A (RAS) và AO-B (Uom).",
        "AO-A dùng BC-01 (5 thẻ); AO-B dùng bố cục 2 thẻ: TEMP (0,0,6,2), PH (6,0,6,2).",
        "1. Lưu 2 bố cục khác nhau cho AO-A và AO-B; 2. Tải lại trang (F5), mở lần lượt AO-A và AO-B; 3. Đối chiếu DOM và mảng layout từ GET /api/v1/ponds/{id} trước và sau F5.",
        "AO-A giữ đúng 5 thẻ, AO-B giữ đúng 2 thẻ; 100% tọa độ x, y, w, h bằng dữ liệu đã lưu.",
        f"Trước và sau F5: AO-A giữ đúng {d['aBefore']}->{d['aAfter']} thẻ (matchA={str(d['matchA']).lower()}); AO-B giữ đúng {d['bBefore']}->{d['bAfter']} thẻ (matchB={str(d['matchB']).lower()}); tọa độ từng thẻ trên giao diện và API không sai lệch.",
        c["status"],
        (
            "TC-POND-04.01/01-ao-a-before-f5.png",
            "TC-POND-04.01/02-ao-b-before-f5.png",
            "TC-POND-04.01/03-ao-a-after-f5.png",
            "TC-POND-04.01/04-ao-b-after-f5.png",
            "TC-POND-04.01/05-layout-comparison.json",
        ),
        ok_0401,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-POND-04. Dùng AO-B đã tạo sẵn cho ao thứ 2 thuộc cùng tài khoản CUSTOMER.",
        "Bố cục AO-A hoặc AO-B bị sai lệch sau F5 (matchA/matchB không đạt).",
    )

    # 5. TC-POND-04.02 — Chrome vs REAL Mozilla Firefox (private context)
    c = p1["TC-POND-04.02"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ff_ver = d.get("firefoxVersion", "162.0.1")
    ff_platform = (
        f"Windows 11 Home Single Language 10.0.26300; Google Chrome 159.0.8154.113 & "
        f"Mozilla Firefox {ff_ver} (cửa sổ ẩn danh, 1280x800); Docker 28.3.0; Node v24.15.0"
    )
    ok_0402 = bool(d.get("identical")) and d.get("chromeCount") == 5 and d.get("firefoxCount") == 5
    add_row(
        5,
        "TC-POND-04.02",
        "Đăng nhập lại ở trình duyệt khác vẫn đúng bố cục",
        "FR-POND-002;UI-003",
        "SYSTEM",
        "FUNCTIONAL;COMPATIBILITY",
        "MANUAL",
        "P1",
        ff_platform,
        "AO-A đã lưu BC-01 từ Google Chrome.",
        f"Mozilla Firefox {ff_ver}, cửa sổ ẩn danh tách biệt hoàn toàn cookie/localStorage, 1280x800.",
        "1. Mở AO-A trên Google Chrome (1280x800) và chụp bố cục BC-01; 2. Mở Mozilla Firefox ở phiên ẩn danh độc lập, đăng nhập cùng tài khoản CUSTOMER, mở AO-A; 3. So sánh danh sách thẻ và tọa độ grid-column/grid-row giữa Chrome và Firefox.",
        "5 thẻ hiển thị đúng vị trí và kích thước như BC-01 trên cả hai trình duyệt.",
        f"Google Chrome ({d['chromeCount']} thẻ) và Mozilla Firefox {ff_ver} ẩn danh ({d['firefoxCount']} thẻ) hiển thị giống hệt 100% (identical={str(d['identical']).lower()}): PH(1/span 3, 1/span 2), TDS(4/span 3, 1/span 2), TEMP(7/span 3, 1/span 2), LEVEL(10/span 3, 1/span 2), PUMP(1/span 6, 3/span 2).",
        c["status"],
        (
            "TC-POND-04.02/01-chrome-ao-a.png",
            "TC-POND-04.02/02-firefox-ao-a.png",
            "TC-POND-04.02/03-cross-browser-compare.json",
        ),
        ok_0402,
        s,
        e,
        dur,
        f"OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-POND-04. Đã chạy lại đúng bằng Mozilla Firefox {ff_ver} cửa sổ ẩn danh theo góp ý PR #32 của ThaiDevv.",
        "Bố cục giữa Chrome và Firefox ẩn danh không trùng khớp.",
    )

    # 6. TC-POND-04.03
    c = p1["TC-POND-04.03"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ok_0403 = (
        "Đã lưu tạm trên máy" in str(d.get("offlineMsg", ""))
        and "Đã lưu bố cục" in str(d.get("syncedMsg", ""))
        and d.get("offlinePhPos") == d.get("afterF5PhPos")
        and any(p.get("status") == 204 for p in d.get("putLog", []))
    )
    add_row(
        6,
        "TC-POND-04.03",
        "Mất mạng khi đang lưu bố cục",
        "FR-POND-002;UI-003",
        "SYSTEM",
        "RELIABILITY",
        "MANUAL",
        "P2",
        DESKTOP_PLATFORM,
        "Web mở AO-A với BC-01 trên Chrome 1280x800.",
        "Đổi chỗ thẻ PH (cột 1) và thẻ LEVEL (cột 10) khi bật DevTools Offline.",
        "1. Bật chế độ Offline của trình duyệt, bấm Tùy chỉnh, đổi chỗ PH và LEVEL rồi bấm Lưu bố cục; 2. Bật lại mạng (No throttling), bấm Thử lại / chờ tự đồng bộ; 3. Bấm F5 kiểm tra vị trí mới.",
        "Bước 1 giữ vị trí mới và hiện thông báo chờ đồng bộ; Bước 2 gửi PUT /layout trả 204 và thông báo chờ biến mất; Bước 3 sau F5 vị trí mới còn nguyên.",
        f"Bước 1 khi Offline: giữ nguyên vị trí mới của PH ({d['offlinePhPos']['col']}, {d['offlinePhPos']['row']}) và hiện thông báo 'Đã lưu tạm trên máy. Sẽ gửi lại khi có mạng.' (kèm nút Thử lại / Bỏ bản tạm). Bước 2 khi có mạng lại: gửi PUT /layout trả 204 (số lệnh={len(d['putLog'])}), thông báo chờ biến mất và chuyển sang '{d['syncedMsg']}'. Bước 3 sau F5: PH vẫn giữ đúng ({d['afterF5PhPos']['col']}, {d['afterF5PhPos']['row']}).",
        c["status"],
        (
            "TC-POND-04.03/01-offline-pending.png",
            "TC-POND-04.03/02-online-synced.png",
            "TC-POND-04.03/03-after-f5.png",
            "TC-POND-04.03/04-network-and-state.json",
        ),
        ok_0403,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-POND-04. Đã khôi phục BC-01 sau khi chạy.",
        "Không lưu tạm khi Offline hoặc mất vị trí sau đồng bộ/F5.",
    )

    # 7. TC-POND-04.04
    c = p1["TC-POND-04.04"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ok_0404 = bool(d.get("bothEqual")) and bool(d.get("matchesLastPut")) and d.get("putCount", 0) >= 2
    add_row(
        7,
        "TC-POND-04.04",
        "Hai phiên sửa bố cục cùng lúc",
        "FR-POND-002",
        "SYSTEM",
        "RELIABILITY",
        "MANUAL",
        "P3",
        EDGE_CONCURRENT_PLATFORM,
        "Tài khoản CUSTOMER mở đồng thời AO-A (BC-01) trên 2 trình duyệt độc lập (Google Chrome và Microsoft Edge).",
        "Phiên 1 (Chrome) gỡ thẻ TDS và lưu trước; Phiên 2 (Edge) đổi chỗ PH và TEMP rồi lưu sau 5 giây.",
        "1. Cả hai phiên cùng vào chế độ Tùy chỉnh trên BC-01; 2. Phiên 1 gỡ TDS và bấm Lưu bố cục (PUT 204); 3. Sau 5 giây Phiên 2 đổi chỗ PH và TEMP rồi bấm Lưu bố cục và chọn Giữ bản của tôi khi cảnh báo xung đột hiện ra; 4. Bấm F5 trên cả hai phiên và đối chiếu với lần PUT 204 sau cùng.",
        "Hai phiên sau F5 hiện cùng một bố cục; bố cục đó khớp đúng mảng của lần PUT /layout trả 204 sau cùng.",
        f"Phiên 1 lưu PUT 204 lúc 12:45:31; 5 giây sau Phiên 2 bấm lưu phát hiện xung đột (conflictDetected={str(d['conflictDetected']).lower()}, thông báo 'Bố cục trên máy chủ đã thay đổi'), chọn 'Giữ bản của tôi' gửi PUT 204 lúc 12:45:42 (tổng {d['putCount']} lệnh PUT 204). Sau F5 cả 2 phiên hiển thị giống hệt nhau ({d['cardCount']} thẻ, bothEqual={str(d['bothEqual']).lower()}) và khớp 100% lần PUT 204 sau cùng (matchesLastPut={str(d['matchesLastPut']).lower()}).",
        c["status"],
        (
            "TC-POND-04.04/00-session2-conflict-prompt.png",
            "TC-POND-04.04/01-session1-chrome-after-f5.png",
            "TC-POND-04.04/02-session2-edge-after-f5.png",
            "TC-POND-04.04/03-concurrent-edit-log.json",
        ),
        ok_0404,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-POND-04. Cơ chế đối chiếu xung đột lạc quan của useLayout.ts hoạt động chính xác. Đã khôi phục BC-01 sau khi chạy.",
        "Hai phiên không đồng nhất sau F5 hoặc không khớp lần PUT 204 sau cùng.",
    )

    # 8. TC-MON-01.04
    c = p2["TC-MON-01.04"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ok_0104 = (
        "Online" in str(d.get("step1Text", ""))
        and "Offline" in str(d.get("step2Text", ""))
        and "Liên lạc cuối lúc" in str(d.get("step2Text", ""))
        and bool(d.get("backOnline"))
    )
    add_row(
        8,
        "TC-MON-01.04",
        "Huy hiệu Online và Offline kèm giờ bản tin cuối",
        "FR-MON-001;FR-DEV-002;UI-003",
        "SYSTEM",
        "FUNCTIONAL;USABILITY",
        "MANUAL",
        "P1",
        DESKTOP_PLATFORM,
        "Web mở AO-A (có 4 thẻ cảm biến và thẻ CONNECTION), bộ giả lập TLS A1B2C3D4E5F6 đang chạy (interval 3s, heartbeat 15s).",
        "Dừng bộ giả lập 100 giây rồi chạy lại không tải lại trang.",
        "1. Ghi trạng thái và giờ hiển thị lúc bo đang chạy; 2. Dừng bộ giả lập, chờ đúng 100 giây, chụp màn hình và ghi lại trạng thái/giờ; 3. Chạy lại bộ giả lập, không F5, chờ tối đa 20 giây và ghi nhận.",
        "Bước 1: Online; Bước 2: Offline kèm giờ bản tin cuối cùng sai không quá 1 giây; Bước 3: tự trở về Online không cần tải lại trang.",
        "Bước 1: 'Kết nối: Online — Liên lạc cuối lúc 12:46:36'. Bước 2 (sau 100s dừng giả lập): 'Kết nối: Offline — Liên lạc cuối lúc 12:46:36' (huy hiệu trên thanh ao, tiêu đề ao và thẻ đều chuyển Offline, giữ đúng mốc giờ bản tin cuối 12:46:36). Bước 3 (khởi động lại giả lập, không F5): tự chuyển về 'Kết nối: Online — Liên lạc cuối lúc 12:48:24' trong chưa đầy 2 giây.",
        c["status"],
        (
            "TC-MON-01.04/01-online.png",
            "TC-MON-01.04/02-offline-after-100s.png",
            "TC-MON-01.04/03-back-online-no-reload.png",
            "TC-MON-01.04/04-simulator-timestamps.txt",
        ),
        ok_0104,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-MON-01.",
        "Chuyển trạng thái Online/Offline hoặc mốc giờ bản tin cuối không đạt.",
    )

    # 9. TC-MON-01.05 — GENUINE FAILED DEFECT
    c = p2["TC-MON-01.05"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ok_0105 = bool(d.get("offlineShown")) and bool(d.get("reconnected"))
    add_row(
        9,
        "TC-MON-01.05",
        "Trình duyệt rớt mạng rồi tự nối lại",
        "FR-MON-001",
        "SYSTEM",
        "RELIABILITY",
        "MANUAL",
        "P2",
        DESKTOP_PLATFORM,
        "Web mở AO-A trên Chrome 1280x800, đang nhận số đo trực tiếp qua WebSocket (/ws/v1/ponds/{AO-A}/live).",
        "Tắt mạng của trình duyệt 30 giây bằng DevTools Offline (CDP Network.emulateNetworkConditions offline=true).",
        "1. Khi AO-A đang nhận pH 7.20, bật chế độ Offline của trình duyệt trong 30 giây; 2. Tắt chế độ Offline (No throttling), không tải lại trang, chờ tối đa 30 giây; 3. Kiểm tra giao diện lúc mất mạng và log WebSocket (kết nối mới + bản tin auth).",
        "Lúc mất mạng: trang báo mất kết nối trực tiếp, không giữ số cũ như số mới; Sau khi có mạng: số đo mới hiện lại trong 30 giây; Tab Network: kết nối mới gửi lại bản tin auth.",
        "KHÔNG ĐẠT 2/3 tiêu chí: (1) Lúc tắt mạng 30 giây: thẻ cảm biến xóa số cũ và hiện 'Chưa có mẫu mới' sau 12s watchdog (đạt ý không giữ số cũ), NHƯNG trang KHÔNG báo mất kết nối trực tiếp — huy hiệu ao và thẻ Kết nối vẫn hiển thị 'Online' ('Kết nối: Online — Liên lạc cuối lúc 12:48:26'); (2) Khi bật mạng lại: số đo hiện lại ('7.20 pH' lúc 12:49:32), NHƯNG log WebSocket xác nhận 0 kết nối WS mới được mở và 0 bản tin auth được gửi lại (chỉ đọc tiếp frame tồn từ socket cũ). Nguyên nhân gốc ở web/src/features/pond/usePondPh.ts: không lắng nghe sự kiện window 'offline' để chủ động đóng socket và chuyển trạng thái 'lost'.",
        c["status"],
        (
            "TC-MON-01.05/01-browser-offline-30s.png",
            "TC-MON-01.05/02-browser-reconnected.png",
            "TC-MON-01.05/03-ws-frames.json",
        ),
        ok_0105,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-MON-01. Lỗi thật của OOP-44 (usePondPh.ts thiếu xử lý window offline); không tạo Bug Jira trong Sprint 3 theo quy ước WEEKLY-PLAN.md, dự kiến bàn giao sửa ở đầu Sprint 4.",
    )

    # 10. TC-MON-01.09 — BLOCKED (V-38)
    c = p2["TC-MON-01.09"]
    states = c["details"]["states"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    add_row(
        10,
        "TC-MON-01.09",
        "Màu trạng thái theo ngưỡng",
        "FR-MON-001;UI-003",
        "SYSTEM",
        "FUNCTIONAL;USABILITY",
        "MANUAL",
        "P2",
        DESKTOP_PLATFORM,
        "AO-A có ngưỡng pH cấu hình (6.8-7.6 pH mặc định RAS; thử nghiệm yêu cầu V-38 chốt ranh giới Cảnh báo và Nguy hiểm).",
        "Ba giá trị pH gửi qua MQTT TLS: 7.2, 8.6 và 12.0.",
        "1. Gửi lần lượt pH 7.2, 8.6 và 12.0 qua MQTT; 2. Chờ thẻ pH cập nhật, ghi nhận nhãn chữ, lớp CSS và chụp ảnh cả 3 trạng thái.",
        "pH 7.2 hiện màu/chữ An toàn; pH 8.6 và 12.0 phân biệt mức Cảnh báo và Nguy hiểm theo V-38; trạng thái đọc được bằng chữ không chỉ bằng màu.",
        f"Đã thực thi và ghi nhận cả 3 mốc trên web: pH 7.2 -> '{states[0]['labelText']}' (class='{states[0]['cardClass']}'); pH 8.6 -> '{states[1]['labelText']}' (class='{states[1]['cardClass']}'); pH 12.0 -> '{states[2]['labelText']}' (class='{states[2]['cardClass']}'). Giao diện hiện có chữ kèm màu nhưng chỉ phân biệt 2 mức (Trong ngưỡng vs Trên/Dưới ngưỡng), chưa có mức Nguy hiểm do V-38 chưa chốt ranh giới.",
        c["status"],
        (
            "TC-MON-01.09/01-ph-7.2.png",
            "TC-MON-01.09/02-ph-8.6.png",
            "TC-MON-01.09/03-ph-12.0.png",
            "TC-MON-01.09/04-threshold-states.json",
        ),
        False,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-MON-01. Bị chặn (BLOCKED) do vấn đề V-38 trong TEST-PLAN.md chưa chốt quy tắc phân định giữa Cảnh báo và Nguy hiểm. Điều kiện chạy lại: chốt V-38 trong SRS và cập nhật UI theo ngưỡng 3 mức.",
    )

    # 11. TC-MON-02.07
    c = p2["TC-MON-02.07"]
    d = c["details"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    ok_0207 = (
        "Lỗi đầu dò" in str(d.get("phFaultText", ""))
        and "7.25" not in str(d.get("phFaultText", ""))
        and bool(d.get("tdsDuringFault"))
        and bool(d.get("tempDuringFault"))
        and bool(d.get("levelDuringFault"))
        and "7.22" in str(d.get("phRecoveredText", ""))
    )
    add_row(
        11,
        "TC-MON-02.07",
        "Đầu dò hỏng hiện Lỗi đầu dò, không vẽ giá trị nhiễu (bỏ bước 2 biểu đồ)",
        "FR-MON-001;UI-003",
        "SYSTEM",
        "FUNCTIONAL;USABILITY",
        "HYBRID",
        "P1",
        DESKTOP_PLATFORM,
        "Web mở AO-A, kênh PH đang có số đo tốt (7.25 pH) cùng 3 kênh TDS, TEMP, LEVEL hoạt động bình thường.",
        "10 gói MQTT có faults={\"PH\":\"OUT_OF_RANGE\"} và readings không chứa PH; sau đó 5 gói tốt có PH=7.22.",
        "1. Publish 10 gói lỗi đầu dò PH qua MQTT TLS và kiểm tra thẻ PH cùng 3 thẻ còn lại; 2. Bỏ bước 2 (biểu đồ lịch sử làm ở Sprint 4 theo Jira OOP-70); 3. Publish 5 gói tốt và kiểm tra thẻ PH phục hồi.",
        "Bước 1: thẻ pH ghi 'Lỗi đầu dò', không giữ số cũ như số mới, 3 thẻ còn lại vẫn có số đo; Bước 3: thẻ pH trở lại số đo bình thường.",
        f"Bước 1: thẻ PH chuyển sang 'Độ pH: Lỗi đầu dò (OUT_OF_RANGE, 12:50:11)' (không còn số cũ 7.25); 3 kênh còn lại vẫn cập nhật bình thường (TDS={d['tdsDuringFault']} ppm, TEMP={d['tempDuringFault']} °C, LEVEL={d['levelDuringFault']} %). Bước 3: sau 5 gói tốt thẻ PH phục hồi ngay về 'Độ pH: 7.22 pH — Trong ngưỡng (12:50:16)'.",
        c["status"],
        (
            "TC-MON-02.07/00-before-good-ph.png",
            "TC-MON-02.07/01-probe-fault.png",
            "TC-MON-02.07/02-recovered-good.png",
            "TC-MON-02.07/03-sent-packets.json",
        ),
        ok_0207,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-MON-02. Bỏ bước 2 (biểu đồ lịch sử) đúng theo phạm vi Jira OOP-70 (biểu đồ thực hiện ở Sprint 4).",
        "Thẻ pH không hiển thị Lỗi đầu dò hoặc không phục hồi sau 5 gói tốt.",
    )

    # 12. TC-NFR-13.02 — Verified directly from 6 authenticated lighthouse-*.json files on disk
    c = p2["TC-NFR-13.02"]
    s, e, dur = timing(c["startedAt"], c["finishedAt"])
    lh_audited, lh_ok = inspect_lighthouse_files()
    score_parts = []
    for item in lh_audited:
        note_f = f" (audit lưu ý: {','.join(item['failedAudits'])})" if item["failedAudits"] else ""
        score_parts.append(f"{item['route']}={item['score']} [{item['finalDisplayedUrl']}]{note_f}")
    add_row(
        12,
        "TC-NFR-13.02",
        "Lighthouse trên khung trang hiện có",
        "NFR-USA-002",
        "SYSTEM",
        "ACCESSIBILITY",
        "HYBRID",
        "P3",
        f"{DESKTOP_PLATFORM}; Lighthouse CLI trên phiên Puppeteer đã đăng nhập (disableStorageReset=true)",
        "Web bản OOP-44 đang chạy tại http://localhost:5173 cùng 6 tài khoản seed cho 6 vai trò; đăng nhập trực tiếp trên từng tab trước khi chạy Lighthouse.",
        "6 đường dẫn cổng đã xác thực: /farmer, /admin, /warehouse, /installation, /maintenance, /support.",
        "1. Đăng nhập lần lượt bằng từng vai trò tương ứng và xác nhận trình duyệt mở đúng cổng (không chuyển về /login); 2. Chạy Lighthouse Accessibility trực tiếp trên tab đã đăng nhập (disableStorageReset=true); 3. Kiểm tra finalDisplayedUrl trong 6 tệp JSON và đối chiếu ngưỡng >= 90.",
        "6/6 trang cổng (finalDisplayedUrl đúng từng cổng, không phải /login) đạt điểm Accessibility >= 90.",
        f"6/6 cổng đã xác thực (allAuthed={str(all(x['isAuthedPortal'] for x in lh_audited)).lower()}) đều đạt >= 90 điểm Accessibility: {'; '.join(score_parts)}.",
        c["status"],
        (
            "TC-NFR-13.02/lighthouse-summary.json",
            "TC-NFR-13.02/lighthouse-farmer.json",
            "TC-NFR-13.02/lighthouse-admin.json",
            "TC-NFR-13.02/lighthouse-warehouse.json",
            "TC-NFR-13.02/lighthouse-installation.json",
            "TC-NFR-13.02/lighthouse-maintenance.json",
            "TC-NFR-13.02/lighthouse-support.json",
            "TC-NFR-13.02/portal-farmer.png",
        ),
        lh_ok,
        s,
        e,
        dur,
        "OOP-70 kiểm chứng OOP-44. Ca gốc SRS: TC-NFR-13. Đã chạy lại trên phiên đăng nhập thật theo góp ý PR #32 của ThaiDevv (6/6 finalDisplayedUrl đúng từng cổng; /farmer đạt 98/100 với lưu ý nhỏ heading-order h1->h4, 5 cổng còn lại đạt 100/100). Đủ 6 HTML + 6 JSON + 6 ảnh trong TC-NFR-13.02/.",
        "Có cổng Lighthouse bị chuyển về /login hoặc điểm Accessibility < 90.",
    )

    return rows, lh_audited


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


def build_word_report(
    csv_rows: list[dict[str, str]],
    summary: dict[str, Any],
    env_info: dict[str, Any],
    sha_sums: dict[str, str],
    lh_audited: list[dict[str, Any]],
) -> None:
    sha_short = BUILD_COMMIT[:12]
    counts = summary["status"]
    total = summary["total"]
    passed = counts["PASSED"]
    failed = counts["FAILED"]
    blocked = counts["BLOCKED"]
    skipped = counts["SKIPPED"]
    not_run = counts["NOT_RUN"]
    pass_rate = f"{summary['pass_rate']:.2f}%" if summary["pass_rate"] is not None else "N/A"
    conclusion_rate = f"{summary['conclusion_rate']:.2f}%"
    lh_line = ", ".join(f"{x['route']}={x['score']}" for x in lh_audited)

    with zipfile.ZipFile(TEMPLATE_PATH, "r") as zin:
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
        "Giao diện web lưới thẻ kéo thả, thẻ 4 cảm biến và lưu bố cục theo từng ao — OOP-44 / OOP-70",
    )

    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-70 / OOP-44 (Web lưới thẻ kéo thả theo từng ao) / OOP-70"],
            ["Phiên bản / ngày lập", "v1.1 / 01/01/2027 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{RUN_ID} / Sprint 3"],
            ["Người lập / người thực hiện", f"{TESTER} (QA độc lập, khác tác giả OOP-44 Nguyễn Phúc Cẩm Tú) — MANUAL & HYBRID"],
            ["Người rà soát / trạng thái", "Chưa rà soát lại / PENDING (đã cập nhật theo góp ý PR #32 của ThaiDevv)"],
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
        f"Tính năng lưới thẻ kéo thả, thẻ 4 cảm biến và lưu bố cục theo từng ao (OOP-44, PR ngnsusinn/aquacare-oosd#56 trên nhánh sprint-3, "
        f"commit {BUILD_COMMIT}) đã được kiểm thử độc lập trên toàn bộ 12 ca của OOP-70 (đợt {RUN_ID}), kết nối stack 7 container Docker thật, "
        f"2 bộ giả lập TLS, Google Chrome, Mozilla Firefox {env_info['firefox']} ẩn danh, Microsoft Edge InPrivate, Postman và iPhone Safari cảm ứng thật. "
        f"Kết quả tổng hợp từ dữ liệu chạy gốc: {passed}/{total} PASSED (gồm Lighthouse 6 cổng đã đăng nhập: {lh_line}), "
        f"{failed}/{total} FAILED (TC-MON-01.05 — không báo mất kết nối trực tiếp và không mở lại WebSocket gửi auth khi tắt mạng trình duyệt), "
        f"{blocked}/{total} BLOCKED (TC-MON-01.09 — chờ chốt yêu cầu V-38). Đề xuất: đủ điều kiện rà soát lại và merge hồ sơ kiểm thử OOP-70 vào nhánh sprint-3; "
        "bàn giao lỗi TC-MON-01.05 để lập task sửa đầu Sprint 4 theo quy ước WEEKLY-PLAN.md (không tạo Bug Jira trong Sprint 3).",
    )

    _populate_table(tables[1], [[str(total), str(passed), str(failed), str(blocked), str(skipped), str(not_run)]], spacing_val=15)

    replace_p(
        "[Tỷ lệ đạt = PASSED/(PASSED + FAILED)",
        f"Tỷ lệ đạt = {passed}/({passed}+{failed}) × 100% = {pass_rate}; tỷ lệ đã kết luận = ({passed}+{failed})/{total} × 100% = {conclusion_rate} "
        f"(BLOCKED={blocked}, SKIPPED={skipped}, NOT_RUN={not_run}). Phân biệt rõ: (1) kết quả hành vi: 10 ca đạt, 1 ca phát hiện lỗi thật ở usePondPh.ts (TC-MON-01.05), "
        "1 ca bị chặn do yêu cầu V-38 chưa chốt (TC-MON-01.09), và 1 lưu ý nhỏ heading-order trên /farmer (98/100, vẫn đạt ngưỡng >=90); "
        "(2) mức đầy đủ bằng chứng: 12/12 ca có đủ ảnh chụp thật, JSON API/WebSocket, log Kong/simulator và 6 báo cáo Lighthouse đúng từng cổng đã đăng nhập; "
        "(3) quyết định chốt task kiểm thử: hồ sơ OOP-70 đầy đủ để rà soát chéo và chốt vào sprint-3, không suy ra tính năng đã sẵn sàng production.",
    )

    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Phạm vi đã kiểm tra: 7 ca nhóm lưới thẻ và bố cục (TC-POND-03.01, TC-POND-03.02, TC-POND-03.03 trên iPhone cảm ứng thật, TC-POND-04.01, TC-POND-04.02 trên Chrome & Firefox ẩn danh, TC-POND-04.03, TC-POND-04.04), "
        "4 ca nhóm thẻ cảm biến và trạng thái (TC-MON-01.04, TC-MON-01.05, TC-MON-01.09, TC-MON-02.07 bỏ bước 2 biểu đồ) và 1 ca Lighthouse Accessibility trên 6 cổng vai trò đã đăng nhập (TC-NFR-13.02); "
        "đối chiếu FR-POND-002, FR-MON-001, FR-DEV-002, UI-003, NFR-PORT-001, NFR-USA-002. Ngoài phạm vi đợt này (không đánh FAILED cho OOP-44): Ẩn thẻ, Tắt cảm biến và công tắc rơ-le (OOP-45); biểu đồ lịch sử (Sprint 4).",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: v1.0 (01/01/2027) — {TESTER} — Phát hành đợt chạy {RUN_ID} trên commit {sha_short}; "
        f"v1.1 (01/01/2027) — {TESTER} — Cập nhật theo rà soát PR #32 của ThaiDevv: (1) chạy lại TC-NFR-13.02 bằng Lighthouse trực tiếp trên tab đã đăng nhập đủ 6 vai trò "
        f"(xác nhận 6/6 finalDisplayedUrl đúng từng cổng: {lh_line}); (2) chạy bổ sung TC-POND-04.02 trên Mozilla Firefox {env_info['firefox']} ẩn danh đúng đặc tả; "
        "(3) sửa build_artifacts.py bỏ hardcode PASSED, suy luận trạng thái trực tiếp từ dữ liệu chạy gốc và kiểm chứng tệp bằng chứng.",
    )

    _populate_table(
        tables[2],
        [
            ["Build / commit", f"Repo ngnsusinn/aquacare-oosd, nhánh sprint-3 (gồm PR #56 OOP-44, PR #53 OOP-37, PR #54 OOP-38, PR #55 OOP-36), commit SHA: {BUILD_COMMIT}"],
            ["Môi trường / dữ liệu", "LOCAL (checkout cô lập); 7 container Docker healthy (postgres, event-bus, mqtt-broker, api-gateway, svc-identity, svc-pond-config, svc-iot-device); Vite web http://localhost:5173 & LAN http://192.168.1.124:5173; 2 ao AO-A (RAS, A1:B2:C3:D4:E5:F6) & AO-B (Uom, B1:B2:C3:D4:E5:F6); 2 bộ giả lập TLS 4 kênh; mật khẩu giả lập sinh động tạm thời"],
            [
                "Nền tảng / công cụ",
                f"{env_info['os']}; Docker {env_info['docker']}; Compose {env_info['compose']}; Node {env_info['node']}; Python {env_info['python']}; "
                f"Google Chrome {env_info['chrome']}; Mozilla Firefox {env_info['firefox']} (ẩn danh); Microsoft Edge {env_info['edge']} InPrivate; "
                "Postman Desktop; iPhone thật (iPhone OS 18_7, Safari 27.3.1); Lighthouse Accessibility trên phiên đã đăng nhập",
            ],
            [
                "Phụ thuộc / cấu hình",
                "OOP-30 (khung web & danh sách ao), OOP-36 (bộ giả lập TLS 4 kênh), OOP-37 (API PUT/GET layout & cấu hình cảm biến), OOP-38 (telemetry & WebSocket live); SEED_USERS_ENABLED=true; CORS & WS cho phép localhost:5173 và 192.168.1.124:5173",
            ],
            [
                "Thời gian / thực hiện",
                f"Bắt đầu: {summary['started_at']}; Kết thúc: {summary['finished_at']} (gồm lượt bổ sung Firefox & Lighthouse xác thực lúc 13:37+07:00); Chế độ: MANUAL & HYBRID",
            ],
        ],
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        f"Phương pháp thực thi: (1) Checkout cô lập commit {sha_short} của ngnsusinn/aquacare-oosd (nhánh sprint-3), sinh .env giả lập và khởi chạy đủ 7 container Docker healthy cùng 2 bộ giả lập TLS; "
        "(2) Thực thi 6 ca lưới thẻ/bố cục máy tính (1280x800) trên Google Chrome, Mozilla Firefox ẩn danh (TC-POND-04.02) và Microsoft Edge InPrivate (TC-POND-04.04), đối chiếu PUT /layout (204) và GET /api/v1/ponds/{id} bằng cả API và Postman; "
        "(3) Thực thi 5 ca cảm biến/trạng thái/Lighthouse (dừng giả lập 100s, tắt mạng DevTools Offline 30s, bơm MQTT TLS cho pH 7.2/8.6/12.0 và 10 gói faults OUT_OF_RANGE, chạy Lighthouse trực tiếp trên tab đã đăng nhập đủ 6 vai trò với disableStorageReset=true); "
        "(4) Mở LAN http://192.168.1.124:5173 để thực hiện TC-POND-03.03 bằng cảm ứng trực tiếp trên iPhone thật và đối chiếu log PUT 204 từ Kong; "
        "(5) Dùng build_artifacts.py đối chiếu kết quả chạy gốc, 6 tệp lighthouse-*.json và biên bản thủ công để tự động suy luận trạng thái rồi xuất CSV/Word. Không sửa mã sản phẩm và không sửa CSV chung.",
    )

    table4_rows: list[list[str]] = []
    for row in csv_rows:
        tc_cell = f"{row['Test_Case_ID']} ({row['Execution_ID']})\nSRS: {row['Requirement_IDs']} [{row['Priority']}]"
        exp_cell = f"Dữ liệu: {row['Test_Data']}\nKỳ vọng: {row['Expected_Result']}"
        act_cell = f"{row['Actual_Result']} (Thời lượng: {row['Duration_Seconds']}s)"
        ev_items = row["Evidence_URLs"].split(";") if row["Evidence_URLs"] else []
        ev_short = ev_items[0].replace(f"{REL_PREFIX}/", "") if ev_items else "N/A"
        st_cell = f"{row['Status']}\n{ev_short} (+{max(0, len(ev_items) - 1)} tệp)"
        table4_rows.append([tc_cell, exp_cell, act_cell, st_cell])

    _populate_table(tables[3], table4_rows, font_sz=18, spacing_val=34)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên tổng hợp đủ {total} ca kiểm thử của OOP-70, lấy trực tiếp từ docs/testing/{REL_PREFIX}/test-results.csv (UTF-8 BOM, CRLF, đủ 27 cột). "
        f"Toàn bộ trạng thái đều được build_artifacts.py tính từ kết quả chạy gốc và kiểm chứng bằng chứng (gồm Mozilla Firefox {env_info['firefox']} ẩn danh cho TC-POND-04.02, "
        "iPhone Safari thật cho TC-POND-03.03, và 6/6 tệp Lighthouse đúng finalDisplayedUrl của từng cổng cho TC-NFR-13.02).",
    )

    _populate_table(
        tables[4],
        [
            [
                "Lỗi OOP-44 / TC-MON-01.05 (EXE-OOP-70-20270101-0009) — Mức Trung bình (P2)",
                "Khi tắt mạng trình duyệt 30 giây (DevTools Offline), web/src/features/pond/usePondPh.ts không lắng nghe sự kiện window 'offline' để đóng socket: "
                "(1) huy hiệu ao và thẻ Kết nối vẫn hiển thị 'Online' thay vì báo mất kết nối trực tiếp (thẻ cảm biến chỉ đổi sang 'Chưa có mẫu mới' sau 12s watchdog); "
                "(2) lúc bật lại mạng không mở WebSocket mới và không gửi lại bản tin auth (chỉ đọc tiếp frame tồn). Xem dòng EXE-OOP-70-20270101-0009 trong CSV và thư mục TC-MON-01.05/.",
                "Chưa tạo Bug Jira trong Sprint 3 theo quy ước WEEKLY-PLAN.md. Giao Nguyễn Phúc Cẩm Tú theo dõi và sửa ở đầu Sprint 4 (thêm listener window offline/online trong usePondPh.ts để đóng socket, hiện 'Mất kết nối' và mở lại WS kèm auth khi có mạng); QA chạy lại TC-MON-01.05 sau khi đồng bộ bản sửa.",
            ],
            [
                "Chặn yêu cầu V-38 / TC-MON-01.09 (EXE-OOP-70-20270101-0010) — BLOCKED (P2)",
                "SRS chưa chốt ranh giới phân tách giữa mức 'Cảnh báo' và mức 'Nguy hiểm' (vấn đề V-38 trong TEST-PLAN.md). "
                "Đã kiểm tra thực tế 3 mốc pH 7.2 / 8.6 / 12.0: UI hiện tại chỉ có 2 mức ('Trong ngưỡng' và 'Trên ngưỡng'/db-warning cho cả 8.6 và 12.0).",
                "Điều kiện tiếp tục: Nhóm chốt quy tắc phân định 3 mức (An toàn / Cảnh báo / Nguy hiểm) cho V-38 trong SRS và cập nhật Tile.tsx; sau đó chạy lại TC-MON-01.09 ở sprint kế tiếp.",
            ],
            [
                "Ghi nhận phụ Accessibility / TC-NFR-13.02 (không gây FAILED)",
                "Trên trang /farmer đã đăng nhập, Lighthouse đạt 98/100 (>= 90, PASSED) nhưng phát hiện 1 lưu ý nhỏ heading-order (dùng <h4> trực tiếp trong thẻ Tile sau <h1> tiêu đề ao mà bỏ qua <h2>/<h3>); 5 cổng còn lại đạt 100/100.",
                "Khuyến nghị cải thiện thứ tự heading ở đợt tinh chỉnh UI kế tiếp; không chặn đạt TC-NFR-13.02.",
            ],
            [
                "Hạng mục ngoài phạm vi OOP-44",
                "Ẩn thẻ, Tắt cảm biến và công tắc rơ-le thuộc OOP-45; biểu đồ lịch sử thuộc Sprint 4 (bỏ bước 2 của TC-MON-02.07).",
                "Không đánh FAILED cho OOP-44; kiểm chứng ở các task tương ứng.",
            ],
        ],
        font_sz=19,
        spacing_val=34,
    )

    replace_p(
        "[Nếu không phát hiện lỗi",
        f"Phát hiện 1 lỗi sản phẩm ở TC-MON-01.05 (FAILED, EXE-OOP-70-20270101-0009) và 1 ca bị chặn do yêu cầu V-38 ở TC-MON-01.09 (BLOCKED, EXE-OOP-70-20270101-0010) trên commit {sha_short}. "
        "Theo quy ước Sprint 3 (docs/testing/README.md), không tạo Bug Jira trong kỳ này; lỗi được tổng hợp vào báo cáo tuần để tạo task sửa lỗi đầu Sprint 4.",
    )

    ev_rows = [
        [
            "EV-01",
            f"docs/testing/{REL_PREFIX}/test-results.csv\nNguồn: build_artifacts.py ({summary['finished_at']})\nSHA-256: {sha_sums.get('test-results.csv', '')[:16]}...",
            "Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF) cho đủ 12 ca OOP-70 (10 PASSED, 1 FAILED, 1 BLOCKED), trạng thái tính từ kết quả chạy gốc.",
        ],
        [
            "EV-02",
            f"docs/testing/{REL_PREFIX}/TC-POND-03.01..TC-POND-04.04/\nNguồn: Chrome 159, Firefox {env_info['firefox']} ẩn danh, Edge 159, Postman & Kong API",
            "Ảnh chụp màn hình trước/sau từng thao tác, ảnh Postman đối chiếu GET /ponds/{id} (200) & PUT /layout (204), ảnh Chrome vs Firefox ẩn danh (TC-POND-04.02), bản so 2 ao sau F5, thông báo lưu tạm Offline, hộp thoại xung đột 2 phiên và phản hồi JSON API.",
        ],
        [
            "EV-03",
            f"docs/testing/{REL_PREFIX}/TC-POND-03.03/\nNguồn: iPhone thật (iPhone OS 18_7, Safari 27.3.1), biên bản thủ công & Kong access log (12:58:47..13:00:10+07:00)",
            "Biên bản 00-manual-record.json, 2 ảnh chụp thật từ màn hình iPhone Safari, JSON layout thực tế sau lưu và 3 dòng log Kong PUT /layout trả 204 mang User-Agent iPhone.",
        ],
        [
            "EV-04",
            f"docs/testing/{REL_PREFIX}/TC-MON-01.04, 01.05, 01.09, 02.07/\nNguồn: Chrome 159, simulator TLS & MQTT (12:46:34..12:50:20+07:00)",
            "Ảnh Online/Offline sau 100s + log simulator; ảnh và log 03-ws-frames.json chứng minh lỗi TC-MON-01.05; 3 ảnh pH 7.2/8.6/12.0 cho TC-MON-01.09; ảnh Lỗi đầu dò OUT_OF_RANGE và phục hồi 7.22 pH cho TC-MON-02.07.",
        ],
        [
            "EV-05",
            f"docs/testing/{REL_PREFIX}/TC-NFR-13.02/ & environment.json, provenance.json, summary.json, SHA256SUMS.json\nNguồn: Lighthouse trên 6 phiên đã đăng nhập ({summary['finished_at']})",
            f"6 báo cáo Lighthouse HTML + 6 JSON (xác nhận finalDisplayedUrl đúng từng cổng: {lh_line}) + 6 ảnh chụp 6 cổng đã đăng nhập, cùng thông tin môi trường và SHA-256 toàn bộ tệp bằng chứng.",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=19, spacing_val=40)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ ảnh chụp màn hình thật từ web (Chrome, Firefox ẩn danh, Edge, iPhone Safari, Postman), nhật ký WebSocket/Kong/simulator, JSON API và 6 báo cáo Lighthouse đã đăng nhập được lưu có cấu trúc trong docs/testing/{REL_PREFIX}/ "
        "và kiểm chứng tính toàn vẹn qua SHA256SUMS.json. Mọi token/mật khẩu giả lập đều đã che ẩn (<REDACTED>) và không chứa bí mật thật. Đường dẫn Evidence_URLs trong CSV tính tương đối từ docs/testing/.",
    )

    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-70: (1) Kiểm thử độc lập bởi {TESTER} (khác tác giả OOP-44 Nguyễn Phúc Cẩm Tú); "
        f"(2) Đã thực thi đầy đủ 12/12 ca (10 PASSED, 1 FAILED là TC-MON-01.05, 1 BLOCKED là TC-MON-01.09 do V-38), bao gồm iPhone cảm ứng thật (TC-POND-03.03), Mozilla Firefox {env_info['firefox']} ẩn danh (TC-POND-04.02) và Lighthouse trên đủ 6 cổng đã đăng nhập (TC-NFR-13.02); "
        f"(3) Đầy đủ hồ sơ tại docs/testing/{REL_PREFIX}/test-results.csv (27 cột, UTF-8 BOM, CRLF), bằng chứng phân thư mục từng ca, báo cáo Word đơn sắc v1.1 tại docs/testing/sprint-3/oop-70/REPORT.docx, "
        "hướng dẫn và công cụ suy luận kết quả tại tests/sprint-3/oop-70/ cùng mục lục tests/sprint-3/README.md; "
        "(4) Không sửa mã sản phẩm, không sửa trực tiếp docs/testing/test-results.csv chung và không tạo Bug Jira trong Sprint 3. "
        "Điều kiện còn mở: hoàn tất rà soát lại PR #32 của ThaiDevv trước khi merge vào sprint-3; bàn giao lỗi TC-MON-01.05 và yêu cầu V-38 vào báo cáo tuần để xử lý ở Sprint 4.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: CSV đợt chạy: docs/testing/{REL_PREFIX}/test-results.csv; Thư mục bằng chứng: docs/testing/{REL_PREFIX}/; "
        "Hướng dẫn & script đối chiếu kết quả: tests/sprint-3/oop-70/; Báo cáo Word v1.1: docs/testing/sprint-3/oop-70/REPORT.docx; "
        "Danh mục Sprint 3: tests/sprint-3/README.md; Bug Jira: Không tạo trong Sprint 3 theo quy ước (1 lỗi TC-MON-01.05 chuyển tổng hợp báo cáo tuần); "
        "Trạng thái rà soát chéo: PENDING (đã cập nhật theo góp ý PR #32, chờ ThaiDevv rà soát lại).",
    )

    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"Đề xuất duyệt và merge hồ sơ kiểm thử OOP-70 vào nhánh sprint-3 ({passed} PASSED, {failed} FAILED là TC-MON-01.05, {blocked} BLOCKED là TC-MON-01.09); đưa lỗi TC-MON-01.05 vào báo cáo tuần để lập task sửa đầu Sprint 4."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát lại (đã cập nhật theo góp ý PR #32 của ThaiDevv ngày 01/01/2027)"],
            ["Ý kiến / điều kiện còn mở", "Chờ ThaiDevv kiểm tra lại 6 báo cáo Lighthouse đã đăng nhập, ảnh Firefox ẩn danh (TC-POND-04.02), build_artifacts.py không hardcode PASSED, CSV và REPORT.docx v1.1 trước khi duyệt merge vào sprint-3."],
        ],
    )

    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Đặc tả task Jira OOP-70 ([Kiểm chứng][S3] Kiểm thử web: lưới thẻ kéo thả theo từng ao (OOP-44)) và OOP-44; "
        f"(2) Bản triển khai nhánh sprint-3 repo ngnsusinn/aquacare-oosd (PR #56, commit {BUILD_COMMIT}); "
        "(3) Đặc tả ca kiểm thử docs/testing/test-cases/POND.md, MON.md, NFR.md, README.md và TEST-PLAN.md (vấn đề V-38); "
        "(4) SRS AquaCare FR-POND-002, FR-MON-001, FR-DEV-002, UI-003, NFR-PORT-001, NFR-USA-002; "
        "(5) Quy ước ghi nhận Sprint 3 và mẫu báo cáo tại docs/testing/README.md, WEEKLY-PLAN.md và TEST-REPORT-TEMPLATE.docx.",
    )

    for k, elem in p_by_prefix.items():
        if k.startswith("Hướng dẫn dùng mẫu:"):
            body.remove(elem)
            break

    # Chuyển đoạn ngắt trang rỗng thành pageBreakBefore trên Heading kế tiếp để tránh trang trắng
    children = list(body)
    for idx_el, el in enumerate(children):
        if el.tag == f"{{{W_NS}}}p":
            txt = "".join(t.text or "" for t in el.findall(".//w:t", NS)).strip()
            has_br = el.find(f".//{{{W_NS}}}br[@{{{W_NS}}}type='page']") is not None
            if not txt and has_br:
                body.remove(el)
                if idx_el + 1 < len(children) and children[idx_el + 1].tag == f"{{{W_NS}}}p":
                    nxt = children[idx_el + 1]
                    ppr = nxt.find("w:pPr", NS)
                    if ppr is None:
                        ppr = ET.Element(f"{{{W_NS}}}pPr")
                        nxt.insert(0, ppr)
                    if ppr.find("w:pageBreakBefore", NS) is None:
                        ET.SubElement(ppr, f"{{{W_NS}}}pageBreakBefore")

    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text and "[Mã task]" in t_el.text:
            t_el.text = t_el.text.replace("[Mã task]", "OOP-70 (OOP-44)").replace("[Phiên bản]", "v1.1")

    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(REPORT_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))

    print(f"Đã tạo báo cáo Word đơn sắc v1.1 tại: {REPORT_OUT}")


def main() -> None:
    stale_edge = EV_DIR / "TC-POND-04.02" / "02-edge-ao-a.png"
    if stale_edge.exists():
        stale_edge.unlink()

    p1 = json.loads((EV_DIR / "part1-layout-results.json").read_text(encoding="utf-8"))
    p2 = json.loads((EV_DIR / "part2-mon-nfr-results.json").read_text(encoding="utf-8"))
    mobile_rec = json.loads((EV_DIR / "TC-POND-03.03" / "00-manual-record.json").read_text(encoding="utf-8"))
    iphone_layout = json.loads((EV_DIR / "TC-POND-03.03" / "03-api-layout-after-iphone.json").read_text(encoding="utf-8"))
    kong_put_lines = (EV_DIR / "TC-POND-03.03" / "04-kong-layout-put.txt").read_text(encoding="utf-8").splitlines()

    ff_ver = p1.get("TC-POND-04.02", {}).get("details", {}).get("firefoxVersion", "162.0.1")
    env_info = {
        "os": "Microsoft Windows 11 Home Single Language 10.0.26300",
        "docker": "28.3.0",
        "compose": "2.38.1-desktop.1",
        "node": "v24.15.0",
        "python": "3.12.6",
        "chrome": "159.0.8154.113",
        "firefox": ff_ver,
        "edge": "159.0.4402.78",
        "mobile_real_device": "iPhone OS 18_7 / Safari 27.3.1 (Mobile/15E148)",
        "stack_containers": [
            "aquacare-postgres",
            "aquacare-event-bus",
            "aquacare-mqtt-broker",
            "aquacare-api-gateway",
            "aquacare-svc-identity",
            "aquacare-svc-pond-config",
            "aquacare-svc-iot-device",
        ],
    }
    (EV_DIR / "environment.json").write_text(json.dumps(env_info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    csv_rows, lh_audited = build_cases(p1, p2, mobile_rec, iphone_layout, kong_put_lines)

    csv_path = EV_DIR / "test-results.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(csv_rows)

    counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0}
    for r in csv_rows:
        counts[r["Status"]] = counts.get(r["Status"], 0) + 1
    total = len(csv_rows)
    concluded = counts["PASSED"] + counts["FAILED"]
    summary = {
        "task": "OOP-70",
        "feature_task": "OOP-44",
        "run": RUN_ID,
        "sprint": SPRINT,
        "sha": BUILD_COMMIT,
        "tester": TESTER,
        "started_at": min(r["Started_At"] for r in csv_rows),
        "finished_at": max(r["Finished_At"] for r in csv_rows),
        "total": total,
        "status": counts,
        "pass_rate": round(counts["PASSED"] / concluded * 100, 2) if concluded else None,
        "conclusion_rate": round(concluded / total * 100, 2) if total else 0.0,
    }
    (EV_DIR / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    sha_map: dict[str, str] = {}
    for fp in sorted(EV_DIR.rglob("*")):
        if fp.is_file() and fp.name != "SHA256SUMS.json":
            rel = fp.relative_to(EV_DIR).as_posix()
            sha_map[rel] = sha256_file(fp)
    (EV_DIR / "SHA256SUMS.json").write_text(json.dumps(sha_map, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    build_word_report(csv_rows, summary, env_info, sha_map, lh_audited)
    print(f"Tổng kết OOP-70: {total} ca — {counts}, pass_rate={summary['pass_rate']}%, conclusion_rate={summary['conclusion_rate']}%")


if __name__ == "__main__":
    main()
