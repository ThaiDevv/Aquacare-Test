#!/usr/bin/env python3
"""Kiểm hồ sơ test case trong docs/testing/.

Cách dùng (chạy ở đâu cũng được, chỉ cần Python 3.11, không cài thêm gì):

    python3 tests/tools/check_test_cases.py
    python3 tests/tools/check_test_cases.py --srs <đường dẫn SRS.md bản khác>
    python3 tests/tools/check_test_cases.py --root <thư mục gốc của một bản chép repo>

Mã thoát: 0 = không có lỗi (cảnh báo không tính), 1 = có lỗi, 2 = thiếu tệp nên không kiểm được.

Kiểm: mã ca trùng hoặc sai dạng, trường thiếu, giá trị ngoài danh mục của
docs/testing/README.md, FR/NFR, tiêu chí nghiệm thu và mã TC-* của SRS bị bỏ sót,
liên kết và mã tham chiếu hỏng, bảng danh mục và bảng đếm lệch với nội dung.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

CATALOG = {
    "Test_Level": {"UNIT", "INTEGRATION", "SYSTEM", "ACCEPTANCE"},
    "Execution_Mode": {"MANUAL", "AUTOMATED", "HYBRID"},
    "Priority": {"P1", "P2", "P3", "P4"},
    "Environment": {
        "LOCAL (MT-1)", "LOCAL (MT-2)", "QA (MT-3)", "QA (MT-4)", "STAGING (MT-5)",
    },
}
# Các trường này nhận nhiều giá trị, tách bằng dấu chấm phẩy.
CATALOG_MULTI = {
    "Test_Type": {
        "FUNCTIONAL", "CONTRACT", "PERFORMANCE", "SECURITY", "RELIABILITY",
        "USABILITY", "ACCESSIBILITY", "COMPATIBILITY", "MAINTAINABILITY",
    },
    "Mức sẵn sàng": {
        "Sẵn sàng", "Chờ tính năng", "Chờ thiết bị", "Chờ chốt yêu cầu", "Chờ đồng bộ",
    },
}
FIELDS = [
    "Test_Case_Version", "Ca gốc SRS", "Requirement_IDs", "Acceptance Criteria",
    "Test_Level", "Test_Type", "Execution_Mode", "Priority", "Sprint",
    "Environment", "Mức sẵn sàng", "Kỹ thuật thiết kế",
]
SECTIONS = ["Preconditions", "Test_Data", "Test_Steps", "Expected_Result", "Bằng chứng", "Dọn dẹp"]
# Ca chưa chạy thì không được có trường kết quả.
RESULT_FIELDS = ["Status", "Actual_Result", "Executed_At", "Executed_By", "Review_Status"]
# Nhóm do bộ test đặt, SRS không có mã tương ứng.
OWN_GROUPS = {"INFRA"}
VAGUE = re.compile(r"hoạt động đúng|hoạt động bình thường|hiển thị bình thường|chạy ổn", re.I)

RE_CASE = re.compile(r"TC-([A-Z]+)-(\d\d)\.(\d\d)")
RE_REQ = re.compile(r"(?:FR|NFR)-[A-Z]+-\d{3}")
RE_OTHER_REQ = re.compile(
    r"^\| \*\*((?:SYS-INT|SW-ENV|UI|HW|SW|COM|CON)-(?:[A-Z]+-)?\d{3})\*\* \|", re.M)
RE_HEADING = re.compile(r"^(#{1,6}) (.+?)\s*$", re.M)


@dataclass
class Case:
    code: str
    title: str
    path: str
    line: int
    row: dict[str, str]
    sections: dict[str, str]
    body: str

    @property
    def group(self) -> str:
        return self.code.split("-")[1]

    @property
    def parent(self) -> str:
        return self.code[:-3]


@dataclass
class Srs:
    version: tuple[int, ...]
    reqs: dict[str, int]                 # mã FR/NFR -> số tiêu chí nghiệm thu
    others: set[str]                     # UI, HW, SW, COM, CON, ...
    tc: dict[str, str]                   # mã TC-* -> mã yêu cầu


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def err(self, where: str, msg: str) -> None:
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.warnings.append(f"{where}: {msg}")


# ---------------------------------------------------------------- đọc tệp

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def no_code(text: str) -> str:
    """Xóa khối mã nhưng giữ số dòng."""
    return re.sub(r"^```.*?^```", lambda m: "\n" * m[0].count("\n"), text, flags=re.S | re.M)


def slug(heading: str) -> str:
    """Tên neo theo cách GitHub sinh từ tiêu đề."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>|[`*]", "", text).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def anchors(text: str) -> set[str]:
    clean = no_code(text)
    out = set(re.findall(r'<a id="([^"]+)"', clean))
    seen: Counter[str] = Counter()
    for m in RE_HEADING.finditer(clean):
        name = slug(m[2])
        out.add(f"{name}-{seen[name]}" if seen[name] else name)
        seen[name] += 1
    return out


def parse_srs(text: str) -> Srs:
    m = re.search(r"\*\*Phiên bản tài liệu\*\* \| (\d+(?:\.\d+)*)", text)
    version = tuple(int(x) for x in m[1].split(".")) if m else (0,)
    reqs: dict[str, int] = {}
    current, in_ac = None, False
    for line in text.split("\n"):
        h = re.match(r"^#{1,4} (?:((?:FR|NFR)-[A-Z]+-\d{3}):)?", line)
        if h:
            current, in_ac = h[1], False
            if current:
                reqs[current] = 0
        elif current and line.startswith("**Tiêu chí nghiệm thu"):
            in_ac = True
        elif current and in_ac and line.startswith("- [ ] "):
            reqs[current] += 1
    tc: dict[str, str] = {}
    for m in re.finditer(r"^\| \*\*((?:FR|NFR)-[A-Z]+-\d{3})\*\* \| ([^|]*TC-[^|]*)\|", text, re.M):
        for code in re.findall(r"TC-[A-Z]+-\d\d", m[2]):
            tc[code] = m[1]
    return Srs(version, reqs, set(RE_OTHER_REQ.findall(text)), tc)


def parse_cases(rel: str, text: str, rep: Report) -> list[Case]:
    clean = no_code(text)
    heads = [m for m in RE_HEADING.finditer(clean) if len(m[1]) <= 4]
    cases = []
    for i, h in enumerate(heads):
        if len(h[1]) != 4:
            continue
        line = line_of(clean, h.start())
        m = re.fullmatch(r"(TC-[A-Z]+-\d\d\.\d\d) · (.+)", h[2])
        if not m:
            rep.err(f"{rel}:{line}", f"tiêu đề ca sai dạng `TC-NHÓM-00.00 · Tên`: {h[2]!r}")
            continue
        body = clean[h.end():heads[i + 1].start() if i + 1 < len(heads) else len(clean)]
        body = re.sub(r'<a id="[^"]*"></a>', "", body)  # neo của ca kế tiếp nằm cuối đoạn này
        row: dict[str, str] = {}
        for a, b, c, d in re.findall(r"^\| ([^|]*) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$", body, re.M):
            row[a.strip()], row[c.strip()] = b.strip(), d.strip()
        parts = re.split(r"^\*\*([^*:]+):?\*\*", body, flags=re.M)
        sections = {parts[k].strip(): parts[k + 1].strip() for k in range(1, len(parts) - 1, 2)}
        cases.append(Case(m[1], m[2], rel, line, row, sections, body))
    return cases


# ---------------------------------------------------------------- các phép kiểm

def check_case(c: Case, text: str, srs: Srs, rep: Report) -> None:
    where = f"{c.path}:{c.line} {c.code}"
    if c.group != Path(c.path).stem:
        rep.err(where, f"mã ca không thuộc tệp {Path(c.path).name}")
    if f'<a id="{c.code.lower().replace(".", "")}"' not in text:
        rep.err(where, "thiếu neo trước tiêu đề ca")

    for name in FIELDS:
        if not c.row.get(name):
            rep.err(where, f"thiếu trường {name}")
    for name in SECTIONS:
        if not c.sections.get(name):
            rep.err(where, f"thiếu mục {name}")
    for name in RESULT_FIELDS:
        if name in c.row or name in c.sections:
            rep.err(where, f"ca thiết kế không được có trường kết quả {name}")

    for name, allowed in CATALOG.items():
        value = c.row.get(name)
        if value and value not in allowed:
            rep.err(where, f"{name} = {value!r} ngoài danh mục")
    for name, allowed in CATALOG_MULTI.items():
        values = [v.strip() for v in c.row.get(name, "").split(";") if v.strip()]
        for value in values:
            if value not in allowed:
                rep.err(where, f"{name} = {value!r} ngoài danh mục")
        if len(set(values)) != len(values):
            rep.err(where, f"{name} lặp giá trị")
    sprint = c.row.get("Sprint")
    if sprint and not re.fullmatch(r"Sprint [1-8]", sprint):
        rep.err(where, f"Sprint = {sprint!r}, phải từ Sprint 1 đến Sprint 8")

    ready = c.row.get("Mức sẵn sàng", "").split(";")
    if "Sẵn sàng" in ready and len(ready) > 1:
        rep.err(where, "'Sẵn sàng' không đi cùng mức khác")
    env = c.row.get("Environment", "")
    if "MT-1" in env and c.row.get("Test_Level") not in {"UNIT", "INTEGRATION"}:
        rep.err(where, "MT-1 chỉ dùng cho UNIT và INTEGRATION")
    if re.search(r"MT-[34]", env) and "Cảnh báo an toàn" not in c.body:
        rep.err(where, "ca chạy trên phần cứng thiếu cảnh báo an toàn")

    steps = [int(n) for n in re.findall(r"^(\d+)\. ", c.sections.get("Test_Steps", ""), re.M)]
    if c.sections.get("Test_Steps") and steps != list(range(1, len(steps) + 1)):
        rep.err(where, "Test_Steps không đánh số liên tục từ 1")
    if c.sections.get("Test_Steps") and not steps:
        rep.err(where, "Test_Steps không có bước đánh số")
    expected = c.sections.get("Expected_Result", "")
    if VAGUE.search(expected):
        rep.err(where, f"Expected_Result không đo được: {VAGUE.search(expected)[0]!r}")
    if "CHƯA XÁC ĐỊNH" in expected and "Chờ chốt yêu cầu" not in ready:
        rep.err(where, "Expected_Result có 'CHƯA XÁC ĐỊNH' nhưng mức sẵn sàng thiếu 'Chờ chốt yêu cầu'")
    if "Chờ chốt yêu cầu" in ready and not re.search(r"(?<![\w-])V-\d\d", c.body):
        rep.err(where, "'Chờ chốt yêu cầu' nhưng không nêu mã vấn đề V-xx")

    reqs = [r.strip() for r in c.row.get("Requirement_IDs", "").split(";") if r.strip()]
    for r in reqs:
        if r not in srs.reqs and r not in srs.others:
            rep.err(where, f"Requirement_IDs có mã {r} không có trong SRS")
    if c.parent in srs.tc and srs.tc[c.parent] not in reqs:
        rep.err(where, f"Requirement_IDs thiếu {srs.tc[c.parent]}, yêu cầu của {c.parent} trong SRS")

    ac = c.row.get("Acceptance Criteria", "")
    m = re.fullmatch(r"([A-Z][A-Z0-9-]+-\d{3}): (.+)", ac)
    if ac and not m:
        rep.err(where, f"Acceptance Criteria sai dạng `MÃ: AC1` : {ac!r}")
    elif m:
        if m[1] not in reqs:
            rep.err(where, f"Acceptance Criteria ghi {m[1]} nhưng Requirement_IDs không có")
        for item in re.split(r"[,;] ?", m[2]):
            if not re.fullmatch(r"AC[1-9]\d?|Quy tắc|Chỉ tiêu", item):
                rep.err(where, f"Acceptance Criteria có giá trị lạ {item!r}")


def ac_items(c: Case) -> tuple[str, set[int]]:
    req, _, rest = c.row.get("Acceptance Criteria", "").partition(": ")
    return req, {int(n) for n in re.findall(r"\bAC(\d+)", rest)}


def check_index(rel: str, text: str, cases: list[Case], rep: Report) -> None:
    """Bảng danh mục ở đầu tệp phải trùng với nội dung từng ca."""
    index = {}
    for m in re.finditer(r"^\| \[(TC-[A-Z]+-\d\d\.\d\d)\]\([^)]*\) \| (.+) \|$", text, re.M):
        index[m[1]] = [x.strip() for x in m[2].split(" | ")]
    for c in cases:
        want = [c.title, *(c.row.get(k, "") for k in ("Test_Level", "Execution_Mode", "Priority")),
                c.row.get("Sprint", "").removeprefix("Sprint "), c.row.get("Mức sẵn sàng", "")]
        got = index.pop(c.code, None)
        if got is None:
            rep.err(rel, f"bảng danh mục thiếu {c.code}")
        elif got != want:
            diff = [f"{g!r} khác {w!r}" for g, w in zip(got, want) if g != w] or ["số cột khác"]
            rep.err(rel, f"bảng danh mục lệch ở {c.code}: {'; '.join(diff)}")
    for code in index:
        rep.err(rel, f"bảng danh mục có {code} nhưng không có nội dung ca")


def check_counts(files: dict[str, str], cases: list[Case], rep: Report) -> None:
    """Bảng số ca trong README.md và TEST-PLAN.md phải khớp số đếm thật."""
    by = defaultdict(list)
    for c in cases:
        by[c.group].append(c)
    names = {"Mã `TC-*`": lambda cs: len({c.parent for c in cs}),
             "Số ca con": len, "Số ca": len}
    for v in CATALOG["Test_Level"]:
        names[v] = lambda cs, v=v: sum(c.row.get("Test_Level") == v for c in cs)
    for v in CATALOG["Priority"]:
        names[v] = lambda cs, v=v: sum(c.row.get("Priority") == v for c in cs)
    for v in CATALOG_MULTI["Mức sẵn sàng"]:
        names[v] = lambda cs, v=v: sum(v in c.row.get("Mức sẵn sàng", "").split(";") for c in cs)
    for rel, text in files.items():
        for table in re.findall(r"(?:^\|.*\|\n)+", text, re.M):
            lines = [[x.strip() for x in ln.strip("|\n ").split("|")] for ln in table.strip().split("\n")]
            head, rows = lines[0], lines[2:]
            groups = [re.match(r"\[([A-Z]+)\]\((?:test-cases/)?\1\.md\)", r[0]) for r in rows]
            if len([g for g in groups if g]) < 2 or not any(h in names for h in head[1:]):
                continue
            listed = {g[1] for g in groups if g}
            for g in sorted(set(by) - listed):
                rep.err(rel, f"bảng số ca thiếu nhóm {g}")
            for r, g in zip(rows, groups):
                if not g and "Tổng" not in r[0]:
                    continue
                subset = by[g[1]] if g else cases
                for h, cell in zip(head[1:], r[1:]):
                    num = re.sub(r"[*\s.]", "", cell)
                    if h in names and num.isdigit() and int(num) != names[h](subset):
                        rep.err(rel, f"bảng số ca, hàng {g[1] if g else 'Tổng'}, cột {h}: "
                                     f"ghi {num}, đếm được {names[h](subset)}")


def check_coverage(cases: list[Case], srs: Srs, base: tuple[int, ...], trace: str | None,
                   rep: Report) -> dict[str, tuple[int, int]]:
    used = {r.strip() for c in cases for r in c.row.get("Requirement_IDs", "").split(";")}
    parents = {c.parent for c in cases}
    same = srs.version == base
    note = f"SRS trong repo là v{fmt(srs.version)}, bộ ca viết theo v{fmt(base)}"
    for r in srs.reqs:
        if r not in used:
            rep.err("docs/SRS.md", f"yêu cầu {r} chưa có ca nào")
    for code in srs.tc:
        if code not in parents:
            rep.err("docs/SRS.md", f"mã {code} của Phụ lục C.2 chưa có ca nào")
    extra = sorted(p for p in parents if p not in srs.tc and p.split("-")[1] not in OWN_GROUPS)
    if extra and srs.version < base:
        rep.warn("docs/SRS.md", f"{', '.join(extra)} chưa có trong Phụ lục C.2 ({note}), chờ đồng bộ")
    else:
        for p in extra:
            rep.err("docs/SRS.md", f"mã {p} không có trong Phụ lục C.2")

    covered: dict[str, set[int]] = defaultdict(set)
    for c in cases:
        req, items = ac_items(c)
        covered[req] |= items
        if same and req in srs.reqs and items and max(items) > srs.reqs[req]:
            rep.err(f"{c.path}:{c.line} {c.code}", f"{req} chỉ có {srs.reqs[req]} tiêu chí")
    total = sum(srs.reqs.values())
    done = 0
    for r, n in srs.reqs.items():
        for k in range(1, n + 1):
            if k in covered[r]:
                done += 1
            elif same:
                rep.err("docs/SRS.md", f"tiêu chí {r} AC{k} chưa có ca nào")
    if not same:
        rep.warn("docs/SRS.md", f"{note}. Độ phủ tiêu chí nghiệm thu chỉ tính khi hai bản trùng nhau, "
                                "dùng --srs để chỉ tới đúng bản")
    if trace is not None:
        for r in srs.reqs:
            if r not in trace:
                rep.err("docs/testing/TRACEABILITY.md", f"thiếu yêu cầu {r}")
        for c in cases:
            if RE_REQ.fullmatch(ac_items(c)[0]) and c.group not in OWN_GROUPS \
                    and f"#{c.code.lower().replace('.', '')})" not in trace:
                rep.err("docs/testing/TRACEABILITY.md", f"thiếu ca {c.code}")
    return {
        "Yêu cầu FR": (sum(r in used for r in srs.reqs if r.startswith("FR")),
                       sum(r.startswith("FR") for r in srs.reqs)),
        "Yêu cầu NFR": (sum(r in used for r in srs.reqs if r.startswith("NFR")),
                        sum(r.startswith("NFR") for r in srs.reqs)),
        "Mã TC-* của SRS": (sum(t in parents for t in srs.tc), len(srs.tc)),
        **({"Tiêu chí nghiệm thu": (done, total)} if same else {}),
    }


def check_links(root: Path, files: dict[str, str], cases: list[Case], rep: Report) -> int:
    codes = {c.code for c in cases}
    parents = {c.parent for c in cases}
    plan = files.get("docs/testing/TEST-PLAN.md", "")
    common = files.get("docs/testing/test-cases/README.md", "")
    issues = set(re.findall(r'<a id="v-(\d\d)"', plan))
    procs = set(re.findall(r'<a id="tt-(\d\d)"', common))
    cache = {(root / rel).resolve(): anchors(t) for rel, t in files.items()}
    count = 0
    for rel, text in files.items():
        clean = no_code(text)
        here = (root / rel).resolve()
        for m in re.finditer(r"\]\(<?([^)\s>]+)>?\)", clean):
            url = m[1]
            where = f"{rel}:{line_of(clean, m.start())}"
            if re.match(r"[a-z][a-z0-9+.-]*:", url):
                continue
            count += 1
            path, _, name = url.partition("#")
            target = (here.parent / path).resolve() if path else here
            if not target.exists():
                rep.err(where, f"liên kết hỏng: {url}")
                continue
            if name and target.suffix == ".md":
                if target not in cache:
                    cache[target] = anchors(read(target))
                if name not in cache[target]:
                    rep.err(where, f"liên kết tới neo không có: {url}")
        for m in re.finditer(r"TC-(?:%s)-\d\d(?:\.\d\d)?(?![\d.]*\d)" % "|".join(
                sorted({c.group for c in cases})), clean):
            if m[0] not in codes and m[0] not in parents:
                rep.err(f"{rel}:{line_of(clean, m.start())}", f"nhắc tới ca không có: {m[0]}")
        for pattern, known, what in ((r"(?<![\w-])V-(\d\d)(?!\d)", issues, "V"),
                                     (r"(?<![\w-])TT-(\d\d)(?!\d)", procs, "TT")):
            for m in re.finditer(pattern, clean):
                if m[1] not in known:
                    place = "TEST-PLAN.md" if what == "V" else "test-cases/README.md"
                    rep.err(f"{rel}:{line_of(clean, m.start())}", f"{what}-{m[1]} chưa định nghĩa ở {place}")
    dup = [k for k, n in Counter(re.findall(r'<a id="(v-\d\d)"', plan)).items() if n > 1]
    for k in dup:
        rep.err("docs/testing/TEST-PLAN.md", f"mã {k.upper()} định nghĩa hai lần")
    return count


# ---------------------------------------------------------------- chạy

def fmt(version: tuple[int, ...]) -> str:
    return ".".join(map(str, version))


def main() -> int:
    ap = argparse.ArgumentParser(description="Kiểm hồ sơ test case trong docs/testing/.")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2],
                    help="thư mục gốc của repo (mặc định: repo chứa script này)")
    ap.add_argument("--srs", type=Path, help="tệp SRS.md khác với bản trong repo")
    args = ap.parse_args()

    root = args.root.resolve()
    base_dir = root / "docs/testing"
    case_dir = base_dir / "test-cases"
    srs_path = args.srs or root / "docs/SRS.md"
    needed = [srs_path, base_dir / "TEST-PLAN.md", base_dir / "TRACEABILITY.md", case_dir / "README.md"]
    missing = [str(p) for p in needed if not p.is_file()]
    if missing:
        print("Không kiểm được, thiếu tệp:", ", ".join(missing), file=sys.stderr)
        return 2

    rep = Report()
    srs = parse_srs(read(srs_path))
    if not srs.reqs or not srs.tc:
        print(f"Không đọc được yêu cầu hoặc mã TC-* từ {srs_path}", file=sys.stderr)
        return 2

    files = {str(p.relative_to(root)): read(p)
             for p in [base_dir / "TEST-PLAN.md", base_dir / "TRACEABILITY.md", *sorted(case_dir.glob("*.md"))]}
    m = re.search(r"SRS v(\d+(?:\.\d+)*)", files["docs/testing/TRACEABILITY.md"])
    base = tuple(int(x) for x in m[1].split(".")) if m else srs.version

    cases: list[Case] = []
    for rel, text in files.items():
        if "/test-cases/" not in rel or rel.endswith("README.md"):
            continue
        found = parse_cases(rel, text, rep)
        if not found:
            rep.err(rel, "không đọc được ca nào")
        for c in found:
            check_case(c, text, srs, rep)
        check_index(rel, text, found, rep)
        cases += found
    seen: dict[str, Case] = {}
    for c in cases:
        if c.code in seen:
            rep.err(f"{c.path}:{c.line}", f"mã {c.code} trùng với {seen[c.code].path}:{seen[c.code].line}")
        seen.setdefault(c.code, c)

    check_counts(files, cases, rep)
    cover = check_coverage(cases, srs, base, files["docs/testing/TRACEABILITY.md"], rep)
    # Kế hoạch tuần, unit test, báo cáo tuần: chỉ kiểm liên kết và mã được nhắc tới.
    extra = {str(p.relative_to(root)): read(p)
             for p in [base_dir / "WEEKLY-PLAN.md", base_dir / "UNIT-TESTS.md",
                       *sorted((base_dir / "weekly").glob("*.md"))] if p.is_file()}
    links = check_links(root, {**files, **extra}, cases, rep)

    for w in rep.warnings:
        print("CẢNH BÁO", w)
    for e in rep.errors:
        print("LỖI", e)
    print(f"Đã kiểm {len(cases)} ca trong {len({c.path for c in cases})} nhóm, "
          f"{links} liên kết nội bộ, SRS v{fmt(srs.version)}.")
    print("Độ phủ: " + "; ".join(f"{k} {a}/{b}" for k, (a, b) in cover.items()) + ".")
    print(f"Kết quả: {len(rep.errors)} lỗi, {len(rep.warnings)} cảnh báo.")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
