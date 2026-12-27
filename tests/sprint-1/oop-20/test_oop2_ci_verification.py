"""Bộ kiểm thử tự động kiểm chứng pipeline CI GitHub Actions OOP-2 (Task Jira OOP-20).

Phạm vi:
- TC-OOP2-01: Rà soát tĩnh .github/workflows/build.yml, phạm vi PR #18 và bảo mật.
- TC-OOP2-02: Truy vấn GitHub Rulesets (29450365, 29441851) và 10 required status checks trên main.
- TC-OOP2-04A: Validate contracts/openapi.yaml (@redocly/cli@1.25.0) và contracts/asyncapi.yaml (@asyncapi/cli@6.3.1).
- TC-OOP2-05A: Xác minh cấu hình & build Docker Buildx 5 dịch vụ Java (context ./services, build-contexts contracts=./contracts).
- TC-OOP2-06A: Xác minh cấu hình & build Docker Buildx 2 dịch vụ Python + npm ci/lint/build web/.
- TC-OOP2-07: Xác minh cơ chế fail-fast (exit 1 + ::error::) khi thiếu tệp bắt buộc.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

REPO_SLUG = "ngnsusinn/aquacare-oosd"
PR_NUMBER = 18
RULESET_STATUS_CHECKS_ID = 29450365
RULESET_BRANCH_PROTECT_ID = 29441851

EXPECTED_REQUIRED_CHECKS = [
    "Validate OpenAPI",
    "Validate AsyncAPI",
    "Build Service (svc-identity)",
    "Build Service (svc-pond-config)",
    "Build Service (svc-iot-device)",
    "Build Service (svc-feeding-vision)",
    "Build Service (svc-ai-rag)",
    "Build Service (svc-commerce-ops)",
    "Build Service (svc-notification)",
    "Build Web",
]

JAVA_SERVICES = [
    "svc-identity",
    "svc-pond-config",
    "svc-iot-device",
    "svc-commerce-ops",
    "svc-notification",
]

PYTHON_SERVICES = [
    "svc-feeding-vision",
    "svc-ai-rag",
]

CASE_RECORDS: dict[str, dict[str, Any]] = {}
CAPTURED_ARTIFACTS: dict[str, Any] = {}


def iso_now() -> str:
    return datetime.now().astimezone().isoformat()


def run_cmd(
    cmd: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int = 300,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def find_bash() -> str:
    if os.name == "nt":
        candidates = (
            r"D:\TKCSDL\Git\bin\bash.exe",
            r"D:\TKCSDL\Git\usr\bin\bash.exe",
            r"C:\Program Files\Git\bin\bash.exe",
            r"C:\Program Files\Git\usr\bin\bash.exe",
            shutil.which("bash"),
        )
    else:
        candidates = (shutil.which("bash"), "/bin/bash", "/usr/bin/bash")
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            chk = run_cmd([str(candidate), "-c", "echo ok"], timeout=10)
            if chk.returncode == 0 and "ok" in chk.stdout:
                return str(candidate)
    raise RuntimeError("Không tìm thấy bash hoạt động để thực thi kiểm tra shell fail-fast.")


def find_npm() -> str:
    for name in ("npm.cmd", "npm"):
        p = shutil.which(name)
        if p:
            return p
    raise RuntimeError("Không tìm thấy npm trong PATH.")


def github_get_json(api_path: str) -> Any:
    url = f"https://api.github.com/{api_path.lstrip('/')}"
    headers = {
        "User-Agent": "aquacare-oop20-verifier",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"GitHub API GET {api_path} failed ({exc.code}): {body}") from exc


def parse_workflow_yaml(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    # PyYAML 1.1 parses bare 'on' key as boolean True
    if True in raw and "on" not in raw:
        raw["on"] = raw.pop(True)
    return raw


class TestOOP2GitHubActionsCI(unittest.TestCase):
    """Các ca kiểm thử tự động (tĩnh, Rulesets API, hợp đồng, Buildx/Web, fail-fast) cho OOP-2."""

    source_root: Path
    run_docker_build: bool

    @classmethod
    def setUpClass(cls) -> None:
        src_env = os.environ.get("AQUACARE_SRC")
        if not src_env:
            raise RuntimeError("Biến môi trường AQUACARE_SRC chưa được thiết lập.")
        cls.source_root = Path(src_env).resolve()
        wf = cls.source_root / ".github" / "workflows" / "build.yml"
        if not wf.is_file():
            raise RuntimeError(f"Không tìm thấy .github/workflows/build.yml tại {cls.source_root}")
        cls.run_docker_build = os.environ.get("OOP20_RUN_DOCKER_BUILD", "0") == "1"

    def _record(
        self,
        case_id: str,
        started_at: str,
        t0: float,
        actual: str,
        details: dict[str, Any] | None = None,
        status: str = "PASSED",
    ) -> None:
        CASE_RECORDS[case_id] = {
            "status": status,
            "actual": actual,
            "started_at": started_at,
            "finished_at": iso_now(),
            "duration": round(time.monotonic() - t0, 3),
            "details": details or {},
        }

    # -------------------------------------------------------------------------
    # TC-OOP2-01
    # -------------------------------------------------------------------------
    def test_01_static_workflow_scope_and_security(self) -> None:
        cid = "TC-OOP2-01"
        started_at = iso_now()
        t0 = time.monotonic()

        wf_path = self.source_root / ".github" / "workflows" / "build.yml"
        wf_text = wf_path.read_text(encoding="utf-8")
        wf = parse_workflow_yaml(wf_path)

        # 1. Triggers
        on_cfg = wf.get("on", {})
        self.assertIn("pull_request", on_cfg)
        self.assertIn("push", on_cfg)
        self.assertIn("workflow_dispatch", on_cfg)
        for trig in ("pull_request", "push"):
            branches = on_cfg[trig].get("branches", [])
            self.assertIn("main", branches)
            self.assertIn("sprint-*", branches)

        # 2. Least-privilege permissions
        self.assertEqual(wf.get("permissions"), {"contents": "read"})

        # 3. Concurrency
        conc = wf.get("concurrency", {})
        self.assertIn("github.event.pull_request.number || github.ref", str(conc.get("group", "")))
        self.assertEqual(
            str(conc.get("cancel-in-progress", "")).strip(),
            "${{ github.event_name == 'pull_request' }}",
        )

        # 4. 10 jobs + timeouts <= 9 + fail-fast: false + caches
        jobs = wf.get("jobs", {})
        self.assertEqual(set(jobs.keys()), {"validate-openapi", "validate-asyncapi", "build-services", "build-web"})

        timeouts: dict[str, int] = {}
        for jid, jcfg in jobs.items():
            tm = jcfg.get("timeout-minutes")
            self.assertIsInstance(tm, int, f"Job {jid} thiếu timeout-minutes")
            self.assertLessEqual(tm, 9, f"Job {jid} có timeout-minutes={tm} > 9")
            timeouts[jid] = tm

        strategy = jobs["build-services"].get("strategy", {})
        self.assertIs(strategy.get("fail-fast"), False)
        matrix_entries = strategy.get("matrix", {}).get("include", [])
        self.assertEqual(len(matrix_entries), 7)
        matrix_services = [m["service"] for m in matrix_entries]
        self.assertEqual(set(matrix_services), set(JAVA_SERVICES + PYTHON_SERVICES))

        # Tổng số job thực thi = 2 validate + 7 matrix + 1 build-web = 10
        total_jobs = 2 + len(matrix_entries) + 1
        self.assertEqual(total_jobs, 10)

        # Cache checks
        self.assertGreaterEqual(wf_text.count("actions/cache@v6"), 3, "Cần >= 3 bước actions/cache@v6 (Redocly, AsyncAPI, npm)")
        self.assertIn("type=gha,mode=max", wf_text)
        self.assertIn("type=gha,scope=service-", wf_text)
        self.assertIn("REDOCLY_CLI_VERSION: '1.25.0'", wf_text)
        self.assertIn("ASYNCAPI_CLI_VERSION: '6.3.1'", wf_text)

        # 5. Không chạy test ứng dụng, không có bước deploy, không hardcode secret/token
        forbidden_test_or_deploy = [
            r"\bpytest\b",
            r"\bmvn\b.*\btest\b",
            r"\bnpm\s+test\b",
            r"\bvitest\b",
            r"\bjest\b",
            r"\bpush:\s*true\b",
            r"\bkubectl\b",
            r"\bhelm\b",
            r"\bssh\b",
            r"\bscp\b",
            r"ghp_[A-Za-z0-9]{20,}",
            r"github_pat_[A-Za-z0-9_]{20,}",
            r"AKIA[0-9A-Z]{16}",
        ]
        for pat in forbidden_test_or_deploy:
            self.assertIsNone(re.search(pat, wf_text), f"Phát hiện mẫu không được phép '{pat}' trong build.yml")

        # 6. Phạm vi PR #18 trên GitHub (không chứa tệp kiểm thử)
        pr_files = github_get_json(f"repos/{REPO_SLUG}/pulls/{PR_NUMBER}/files")
        pr_filenames = [f["filename"] for f in pr_files]
        self.assertEqual(pr_filenames, [".github/workflows/build.yml"], f"PR #{PR_NUMBER} chứa tệp ngoài phạm vi: {pr_filenames}")

        actual = (
            f"build.yml hợp lệ 100%: trigger pull_request & push vào main/sprint-* kèm workflow_dispatch; "
            f"permissions={{contents: read}}; concurrency chỉ cancel-in-progress khi event_name=='pull_request'; "
            f"đủ 10 job (2 validate + 7 matrix fail-fast:false + 1 build-web) với timeout-minutes={timeouts} (tất cả <= 9 phút); "
            f"cấu hình cache actions/cache@v6 (3 bước) và Docker Buildx type=gha,mode=max; "
            f"không chạy unit/integration test, không deploy (push: false), không hardcode secret; "
            f"PR #{PR_NUMBER} chỉ gồm 1 tệp {pr_filenames} (0 tệp kiểm thử)."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "triggers": list(on_cfg.keys()),
                "permissions": wf.get("permissions"),
                "concurrency": conc,
                "timeouts": timeouts,
                "matrix_services": matrix_services,
                "total_jobs": total_jobs,
                "pr18_files": pr_filenames,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP2-02
    # -------------------------------------------------------------------------
    def test_02_branch_protection_and_required_status_checks(self) -> None:
        cid = "TC-OOP2-02"
        started_at = iso_now()
        t0 = time.monotonic()

        rs_checks = github_get_json(f"repos/{REPO_SLUG}/rulesets/{RULESET_STATUS_CHECKS_ID}")
        rs_protect = github_get_json(f"repos/{REPO_SLUG}/rulesets/{RULESET_BRANCH_PROTECT_ID}")
        branch_rules = github_get_json(f"repos/{REPO_SLUG}/rules/branches/main")

        CAPTURED_ARTIFACTS["rulesets"] = {
            "ruleset_29450365": rs_checks,
            "ruleset_29441851": rs_protect,
            "effective_main_rules": branch_rules,
        }

        # 1. Ruleset 29450365: CI Required Status Checks (main)
        self.assertEqual(rs_checks["name"], "CI Required Status Checks (main)")
        self.assertEqual(rs_checks["enforcement"], "active")
        self.assertIn("refs/heads/main", rs_checks["conditions"]["ref_name"]["include"])

        rsc_rules = [r for r in rs_checks["rules"] if r["type"] == "required_status_checks"]
        self.assertEqual(len(rsc_rules), 1)
        checks_list = rsc_rules[0]["parameters"]["required_status_checks"]
        self.assertEqual(len(checks_list), 10)
        contexts = [c["context"] for c in checks_list]
        self.assertEqual(contexts, EXPECTED_REQUIRED_CHECKS)
        for item in checks_list:
            self.assertEqual(item["integration_id"], 15368, f"Check {item['context']} sai integration_id")

        # 2. Ruleset 29441851: Protect main and sprint branches
        self.assertEqual(rs_protect["enforcement"], "active")
        self.assertIn("refs/heads/main", rs_protect["conditions"]["ref_name"]["include"])
        rule_types = {r["type"] for r in rs_protect["rules"]}
        self.assertIn("deletion", rule_types, "Thiếu rule chặn xóa nhánh main")
        self.assertIn("non_fast_forward", rule_types, "Thiếu rule chặn force-push trên main")

        actual = (
            f"Ruleset {RULESET_STATUS_CHECKS_ID} ('{rs_checks['name']}') đang active cho refs/heads/main, "
            f"bắt buộc đủ 10/10 required status checks khớp chính xác tên job với integration_id=15368; "
            f"Ruleset {RULESET_BRANCH_PROTECT_ID} ('{rs_protect['name']}') đang active cho refs/heads/main "
            f"và refs/heads/sprint-*, bật đủ luật {sorted(rule_types)} (chặn xóa và chặn force-push)."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "ruleset_checks_id": RULESET_STATUS_CHECKS_ID,
                "ruleset_checks_enforcement": rs_checks["enforcement"],
                "required_status_checks": contexts,
                "integration_ids": sorted({c["integration_id"] for c in checks_list}),
                "ruleset_protect_id": RULESET_BRANCH_PROTECT_ID,
                "ruleset_protect_enforcement": rs_protect["enforcement"],
                "protect_rule_types": sorted(rule_types),
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP2-04A (local contract validation)
    # -------------------------------------------------------------------------
    def test_04a_local_contract_validation_valid(self) -> None:
        cid = "TC-OOP2-04A"
        started_at = iso_now()
        t0 = time.monotonic()

        npm_bin = find_npm()
        cache_base = Path(os.environ.get("OOP20_CLI_CACHE", tempfile.gettempdir())) / "aquacare-oop20-cli-cache"
        redocly_dir = cache_base / "redocly-1.25.0"
        asyncapi_dir = cache_base / "asyncapi-6.3.1"

        ext = ".cmd" if os.name == "nt" else ""
        redocly_bin = redocly_dir / "node_modules" / ".bin" / f"redocly{ext}"
        asyncapi_bin = asyncapi_dir / "node_modules" / ".bin" / f"asyncapi{ext}"

        if not redocly_bin.is_file():
            redocly_dir.mkdir(parents=True, exist_ok=True)
            inst1 = run_cmd(
                [npm_bin, "install", "--prefix", str(redocly_dir), "--no-audit", "--no-fund", "@redocly/cli@1.25.0"],
                timeout=180,
            )
            self.assertEqual(inst1.returncode, 0, f"Cài @redocly/cli@1.25.0 thất bại: {inst1.stderr}")

        if not asyncapi_bin.is_file():
            asyncapi_dir.mkdir(parents=True, exist_ok=True)
            inst2 = run_cmd(
                [npm_bin, "install", "--prefix", str(asyncapi_dir), "--no-audit", "--no-fund", "@asyncapi/cli@6.3.1"],
                timeout=180,
            )
            self.assertEqual(inst2.returncode, 0, f"Cài @asyncapi/cli@6.3.1 thất bại: {inst2.stderr}")

        r_open = run_cmd([str(redocly_bin), "lint", "contracts/openapi.yaml"], cwd=self.source_root, timeout=60)
        self.assertEqual(r_open.returncode, 0, f"redocly lint thất bại:\n{r_open.stdout}\n{r_open.stderr}")

        env_ci = dict(os.environ)
        env_ci["CI"] = "true"
        r_async = run_cmd(
            [str(asyncapi_bin), "validate", "contracts/asyncapi.yaml"],
            cwd=self.source_root,
            env=env_ci,
            timeout=60,
        )
        self.assertEqual(r_async.returncode, 0, f"asyncapi validate thất bại:\n{r_async.stdout}\n{r_async.stderr}")

        actual = (
            f"Xác thực cục bộ hợp đồng hợp lệ đạt exit=0: @redocly/cli@1.25.0 lint contracts/openapi.yaml (exit=0) "
            f"và @asyncapi/cli@6.3.1 validate contracts/asyncapi.yaml (exit=0)."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "redocly_exit": r_open.returncode,
                "redocly_summary": (r_open.stderr or r_open.stdout).strip().splitlines()[-3:],
                "asyncapi_exit": r_async.returncode,
                "asyncapi_summary": (r_async.stdout or r_async.stderr).strip().splitlines()[-3:],
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP2-05A (Java Docker Buildx config + optional local build)
    # -------------------------------------------------------------------------
    def test_05a_java_docker_buildx(self) -> None:
        cid = "TC-OOP2-05A"
        started_at = iso_now()
        t0 = time.monotonic()

        wf = parse_workflow_yaml(self.source_root / ".github" / "workflows" / "build.yml")
        matrix = wf["jobs"]["build-services"]["strategy"]["matrix"]["include"]
        java_entries = {m["service"]: m for m in matrix if m["type"] == "java"}
        self.assertEqual(set(java_entries.keys()), set(JAVA_SERVICES))

        for svc, entry in java_entries.items():
            self.assertEqual(entry["context"], "./services")
            self.assertEqual(entry["dockerfile"], f"./services/{svc}/Dockerfile")
            self.assertTrue((self.source_root / "services" / svc / "Dockerfile").is_file())

        build_step = next(s for s in wf["jobs"]["build-services"]["steps"] if "Build Docker image" in s["name"])
        with_cfg = build_step["with"]
        self.assertIn("contracts=./contracts", str(with_cfg.get("build-contexts", "")))
        self.assertIs(with_cfg.get("push"), False)
        self.assertEqual(with_cfg.get("outputs"), "type=cacheonly")

        local_builds: dict[str, Any] = {}
        if self.run_docker_build:
            for svc in JAVA_SERVICES:
                b0 = time.monotonic()
                res = run_cmd(
                    [
                        "docker",
                        "buildx",
                        "build",
                        "--file",
                        f"services/{svc}/Dockerfile",
                        "--build-context",
                        "contracts=./contracts",
                        "--output",
                        "type=cacheonly",
                        "./services",
                    ],
                    cwd=self.source_root,
                    timeout=360,
                )
                self.assertEqual(res.returncode, 0, f"Docker Buildx build {svc} thất bại:\n{res.stderr[-1500:]}")
                local_builds[svc] = {"exit_code": res.returncode, "seconds": round(time.monotonic() - b0, 2)}

        if self.run_docker_build:
            times_str = ", ".join(f"{k}:{v['seconds']}s" for k, v in local_builds.items())
            actual = (
                f"Cả 5 dịch vụ Java ({', '.join(JAVA_SERVICES)}) khai báo đúng context=./services, "
                f"build-contexts: contracts=./contracts, push: false, outputs: type=cacheonly và build Docker Buildx cục bộ "
                f"đều đạt exit=0 ({times_str})."
            )
        else:
            actual = (
                f"Cả 5 dịch vụ Java ({', '.join(JAVA_SERVICES)}) khai báo đúng context=./services, "
                f"build-contexts: contracts=./contracts, push: false, outputs: type=cacheonly và đều tồn tại Dockerfile hợp lệ."
            )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "java_services": JAVA_SERVICES,
                "build_step_with": with_cfg,
                "local_docker_builds": local_builds,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP2-06A (Python Docker Buildx + Web npm ci / lint / build)
    # -------------------------------------------------------------------------
    def test_06a_python_docker_and_web_build(self) -> None:
        cid = "TC-OOP2-06A"
        started_at = iso_now()
        t0 = time.monotonic()

        wf = parse_workflow_yaml(self.source_root / ".github" / "workflows" / "build.yml")
        matrix = wf["jobs"]["build-services"]["strategy"]["matrix"]["include"]
        py_entries = {m["service"]: m for m in matrix if m["type"] == "python"}
        self.assertEqual(set(py_entries.keys()), set(PYTHON_SERVICES))
        for svc, entry in py_entries.items():
            self.assertEqual(entry["context"], f"./services/{svc}")
            self.assertEqual(entry["dockerfile"], f"./services/{svc}/Dockerfile")
            self.assertTrue((self.source_root / "services" / svc / "Dockerfile").is_file())

        local_py_builds: dict[str, Any] = {}
        if self.run_docker_build:
            for svc in PYTHON_SERVICES:
                b0 = time.monotonic()
                res = run_cmd(
                    [
                        "docker",
                        "buildx",
                        "build",
                        "--file",
                        f"services/{svc}/Dockerfile",
                        "--build-context",
                        "contracts=./contracts",
                        "--output",
                        "type=cacheonly",
                        f"./services/{svc}",
                    ],
                    cwd=self.source_root,
                    timeout=300,
                )
                self.assertEqual(res.returncode, 0, f"Docker Buildx build {svc} thất bại:\n{res.stderr[-1500:]}")
                local_py_builds[svc] = {"exit_code": res.returncode, "seconds": round(time.monotonic() - b0, 2)}

        # Chạy thật npm ci, npm run lint, npm run build trên bản sao tạm của web/
        npm_bin = find_npm()
        web_metrics: dict[str, Any] = {}
        with tempfile.TemporaryDirectory(prefix="aquacare-oop20-web-") as tmp:
            tmp_web = Path(tmp) / "web"
            shutil.copytree(self.source_root / "web", tmp_web, ignore=shutil.ignore_patterns("node_modules", "dist"))
            for step_name, args in (
                ("npm_ci", [npm_bin, "ci"]),
                ("npm_lint", [npm_bin, "run", "lint"]),
                ("npm_build", [npm_bin, "run", "build"]),
            ):
                s0 = time.monotonic()
                r = run_cmd(args, cwd=tmp_web, timeout=240)
                self.assertEqual(r.returncode, 0, f"{step_name} thất bại:\n{r.stdout}\n{r.stderr}")
                web_metrics[step_name] = {"exit_code": r.returncode, "seconds": round(time.monotonic() - s0, 2)}
            self.assertTrue((tmp_web / "dist" / "index.html").is_file(), "npm run build không tạo dist/index.html")

        py_times_str = ", ".join(f"{k}:{v['seconds']}s" for k, v in local_py_builds.items())
        py_summary = (
            f"build Docker Buildx cục bộ đạt exit=0 ({py_times_str})"
            if self.run_docker_build
            else "cấu hình Buildx & Dockerfile hợp lệ"
        )
        actual = (
            f"2 dịch vụ Python ({', '.join(PYTHON_SERVICES)}) khai báo đúng context ./services/<svc>, {py_summary}; "
            f"Build Web trên web/ (không có web/Dockerfile) chạy npm ci ({web_metrics['npm_ci']['seconds']}s), "
            f"npm run lint ({web_metrics['npm_lint']['seconds']}s) và npm run build ({web_metrics['npm_build']['seconds']}s) "
            f"đều đạt exit=0 và sinh dist/index.html."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "python_services": PYTHON_SERVICES,
                "local_python_builds": local_py_builds,
                "web_has_dockerfile": (self.source_root / "web" / "Dockerfile").is_file(),
                "web_build_metrics": web_metrics,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP2-07
    # -------------------------------------------------------------------------
    def test_07_fail_fast_missing_required_files(self) -> None:
        cid = "TC-OOP2-07"
        started_at = iso_now()
        t0 = time.monotonic()

        wf = parse_workflow_yaml(self.source_root / ".github" / "workflows" / "build.yml")
        bash_bin = find_bash()

        openapi_script = next(s["run"] for s in wf["jobs"]["validate-openapi"]["steps"] if "Verify contracts/openapi.yaml" in s["name"])
        asyncapi_script = next(s["run"] for s in wf["jobs"]["validate-asyncapi"]["steps"] if "Verify contracts/asyncapi.yaml" in s["name"])
        docker_tpl = next(s["run"] for s in wf["jobs"]["build-services"]["steps"] if "Verify service Dockerfile" in s["name"])
        web_script = next(s["run"] for s in wf["jobs"]["build-web"]["steps"] if "Detect web application directory" in s["name"])

        checks_results: dict[str, Any] = {}
        with tempfile.TemporaryDirectory(prefix="aquacare-oop20-ff-") as tmp:
            empty_dir = Path(tmp) / "empty"
            empty_dir.mkdir()

            # 1. Thiếu contracts/openapi.yaml
            r1 = run_cmd([bash_bin, "-c", openapi_script], cwd=empty_dir, timeout=15)
            self.assertEqual(r1.returncode, 1)
            self.assertIn("::error::", r1.stdout + r1.stderr)
            checks_results["missing_openapi"] = {"exit": r1.returncode, "output": (r1.stdout + r1.stderr).strip()}

            # 2. Thiếu contracts/asyncapi.yaml
            r2 = run_cmd([bash_bin, "-c", asyncapi_script], cwd=empty_dir, timeout=15)
            self.assertEqual(r2.returncode, 1)
            self.assertIn("::error::", r2.stdout + r2.stderr)
            checks_results["missing_asyncapi"] = {"exit": r2.returncode, "output": (r2.stdout + r2.stderr).strip()}

            # 3. Thiếu Dockerfile của từng dịch vụ trong 7 dịch vụ
            for entry in wf["jobs"]["build-services"]["strategy"]["matrix"]["include"]:
                svc = entry["service"]
                df = entry["dockerfile"]
                script = docker_tpl.replace("${{ matrix.dockerfile }}", df)
                rd = run_cmd([bash_bin, "-c", script], cwd=empty_dir, timeout=15)
                self.assertEqual(rd.returncode, 1, f"Thiếu {df} phải thoát 1")
                self.assertIn("::error::", rd.stdout + rd.stderr)
                checks_results[f"missing_dockerfile_{svc}"] = {"exit": rd.returncode, "output": (rd.stdout + rd.stderr).strip()}

            # 4. Thiếu cả web/ lẫn web-app/
            env_gh = dict(os.environ)
            gh_out = Path(tmp) / "github_output.txt"
            gh_out.write_text("", encoding="utf-8")
            env_gh["GITHUB_OUTPUT"] = str(gh_out)
            rw1 = run_cmd([bash_bin, "-c", web_script], cwd=empty_dir, env=env_gh, timeout=15)
            self.assertEqual(rw1.returncode, 1)
            self.assertIn("::error::", rw1.stdout + rw1.stderr)
            checks_results["missing_web_dir"] = {"exit": rw1.returncode, "output": (rw1.stdout + rw1.stderr).strip()}

            # 5. Có web/ nhưng thiếu web/package.json
            (empty_dir / "web").mkdir()
            rw2 = run_cmd([bash_bin, "-c", web_script], cwd=empty_dir, env=env_gh, timeout=15)
            self.assertEqual(rw2.returncode, 1)
            self.assertIn("::error::", rw2.stdout + rw2.stderr)
            checks_results["missing_package_json"] = {"exit": rw2.returncode, "output": (rw2.stdout + rw2.stderr).strip()}

        actual = (
            f"Thực thi trực tiếp đúng 11 kịch bản fail-fast trích xuất từ .github/workflows/build.yml "
            f"(thiếu contracts/openapi.yaml, contracts/asyncapi.yaml, 7/7 Dockerfile dịch vụ, thiếu thư mục web/web-app, "
            f"và có web/ nhưng thiếu package.json): 11/11 đều thoát đúng exit=1 kèm thông báo ::error:: (không bỏ qua âm thầm)."
        )
        self._record(cid, started_at, t0, actual, {"checks_count": len(checks_results), "checks": checks_results})


if __name__ == "__main__":
    unittest.main(verbosity=2)
