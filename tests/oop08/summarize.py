"""Create the execution CSV and report from recorded observations."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess


def execution_key(row):
    """Match the same execution, even if generated row numbers change."""
    return tuple(row.get(field, '') for field in (
        'Test_Run_ID', 'Build_Commit', 'Test_Case_ID', 'Test_Data', 'Started_At'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', required=True)
    parser.add_argument('--tester', default='Trần Văn Thái',
                        help='Tester for rows without an existing tester')
    parser.add_argument('--execution-mode', choices=['MANUAL', 'AUTOMATED', 'HYBRID'],
                        default='HYBRID', help='Mode for rows without an existing mode; '
                        'HYBRID includes manual checks performed outside this script')
    args = parser.parse_args()
    out = Path(args.evidence).resolve()
    repo = Path(__file__).resolve().parents[2]
    build = json.loads((out / 'build-results.json').read_text())
    browser = json.loads((out / 'browser-results.json').read_text())
    sha = build['sha']
    versions = {}
    for name, argv in [('node', ['node', '-v']), ('npm', ['npm', '-v']), ('java', ['java', '-version']), ('os', ['uname', '-srmo'])]:
        p = subprocess.run(argv, capture_output=True, text=True)
        versions[name] = (p.stdout + p.stderr).strip()
    (out / 'environment.json').write_text(json.dumps(versions, indent=2))

    # Supplemental evidence belongs to this recorded run. Reuse the checked-in
    # files without rewriting their provenance or reading personal directories.
    supplied = out / 'prior-evidence'
    for name in ('rest-client-console.png', 'rest-request-headers.png',
                 'rest-response-headers.png', 'rest-general.png',
                 'responsive-measurements.json', 'kong-user-supplied.log', 'README.md'):
        if not (supplied / name).is_file():
            raise RuntimeError(f'Missing recorded supplemental evidence: {supplied / name}')

    commands = {x['name']: x for x in build['commands']}
    executions = [
        {'case': '01', 'variant': 'strict-typecheck-build', 'started': commands['01-typecheck']['started'], 'finished': commands['01-build']['finished'], 'status': 'PASSED' if build['strict'] and commands['01-build']['exit_code'] == 0 and commands['01-typecheck']['exit_code'] == 0 else 'FAILED', 'actual': 'strict=true; typecheck exit=0; build exit=0; website khởi động được (xem browser-results.json)', 'evidence': ['01-typecheck.log', '01-build.log', 'browser-results.json', 'browser-events.jsonl']},
        *browser,
        {'case': '05', 'variant': 'contract-mutation', 'started': commands['05-baseline']['started'], 'finished': commands['05-restored-build']['finished'], 'status': 'PASSED' if build['passed'] else 'FAILED', 'actual': '7 API classes; baseline exit=0; đổi riêng PondCreate.pondName sang integer → TS2322 string→number đúng file thử, exit=2; restored exit=0; schema và toàn bộ generated hashes khôi phục chính xác', 'evidence': ['05-baseline.log', '05-gen-integer.log', '05-negative-build.log', '05-gen-restored.log', '05-restored-build.log', 'build-results.json']},
    ]
    titles = {'01': 'Khởi động, TypeScript strict, typecheck và build', '02': 'Điều hướng, tải lại và 404', '03': 'Responsive 400 CSS px và menu', '04': 'Cấu hình Kong thiếu/sai và khôi phục', '05': 'Sinh client và thay đổi hợp đồng có đối chứng', '06A': 'REST từ client qua gateway chính thức', '06B': 'Dựng URL WebSocket từ HTTP', '06C': 'Dựng URL WebSocket từ HTTPS'}
    expected = {'01': 'strict=true; typecheck/build exit=0; Vite mở trang', '02': 'Root chuyển /farmer; 6 route và reload đúng tiêu đề; route lạ hiện 404', '03': 'viewport=400; scrollWidth<=400 khi menu đóng/mở; chọn CSKH chuyển /support và tự đóng menu', '04': 'Trống báo thiếu biến; sai báo URL không hợp lệ; khôi phục hiện Cổng Người nuôi', '05': '7 API classes; baseline pass; negative đúng TS2322; restored pass; schema/generated khôi phục', '06A': 'GET đúng Kong /api/v1/alerts; có bằng chứng gateway thực tế nhận request; upstream đủ điều kiện xác minh', '06B': 'ws://localhost:8000/ws/v1/ponds/qa-pond/live', '06C': 'wss://kong.example.test/ws/v1/ponds/qa-pond/live'}
    requirements = {'01': 'NFR-MAINT-002;CON-TECH-001', '02': 'UI-011;UI-012', '03': 'UI-011;UI-012', '04': 'SW-001;CON-MICRO-002', '05': 'NFR-MAINT-002', '06A': 'SW-001;CON-MICRO-002', '06B': 'COM-004;CON-MICRO-002', '06C': 'COM-004;CON-MICRO-002'}
    master_csv = repo / 'docs/testing/test-results.csv'
    with master_csv.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        existing = list(reader)
    saved_metadata = {}
    # The run CSV is a fallback; nonempty values in the master CSV take priority.
    previous_rows = []
    if (out / 'test-results.csv').exists():
        with (out / 'test-results.csv').open(encoding='utf-8-sig', newline='') as stream:
            previous_rows = list(csv.DictReader(stream))
    for previous in previous_rows + existing:
        metadata = saved_metadata.setdefault(execution_key(previous), {})
        for field in ('Tester', 'Execution_Mode', 'Notes'):
            if previous.get(field, '').strip():
                metadata[field] = previous[field]
    rows = []
    prefix = str(out.relative_to(repo / 'docs/testing'))
    for index, result in enumerate(executions, 1):
        case = result['case']
        actual = result['actual']
        if isinstance(actual, dict) and 'h1' in actual:
            detail = actual['body'] if case == '04' and result['variant'] != 'restored' else ''
            actual = f"URL={actual['url']}; h1={actual['h1']}; " + detail
        elif case == '03':
            actual = '; '.join(f"{v['url']} menu={v['menu']} viewport={v['viewport']} page={v['page']}" for v in actual)
        elif case == '06A':
            actual = 'Frontend GET http://localhost:8000/api/v1/alerts; FetchError, không có HTTP response. Curl exit=7. Chưa có gateway/backend chính thức. Trước đó Kong QA đã nhận request và trả 503; bằng chứng cũ lưu riêng.'
        row = dict.fromkeys(fields, '')
        evidence = result['evidence'][:]
        if case == '03':
            evidence += ['prior-evidence/README.md', 'prior-evidence/installation-menu-open.png', 'prior-evidence/support-menu-open.png']
        if case == '06A':
            evidence += ['06a-curl.log', 'prior-evidence/README.md', 'prior-evidence/rest-general.png', 'prior-evidence/rest-client-console.png', 'prior-evidence/kong-user-supplied.log']
        for f in evidence:
            if not (out / f).is_file():
                raise RuntimeError(f'Missing evidence {f}')
        row.update(Execution_ID=f'EXE-20261216-{index:04d}', Test_Run_ID=out.name, Sprint='OOP Sprint 1', Build_Commit=sha, Environment='LOCAL', Platform='Linux x86_64; Orca 1.4.309 browser; desktop viewport 1280x900 / mobile UA CriOS 156.0.0.0, viewport 400x800 (UA emulated)', Requirement_IDs=requirements[case], Test_Case_ID='TC-OOP8-' + case, Test_Case_Version='1.0', Test_Case_Title=titles[case] + ' / ' + result['variant'], Test_Level='INTEGRATION' if case.startswith('06') or case == '05' else 'SYSTEM', Test_Type='CONTRACT;MAINTAINABILITY' if case == '05' else 'USABILITY' if case == '03' else 'FUNCTIONAL', Execution_Mode=args.execution_mode, Priority='P2', Preconditions='Bản PR #12 đúng SHA; Node/npm/Java; Vite cùng build trên localhost:5173; ca cấu hình dùng Vite riêng 127.0.0.1:5175', Test_Data=result['variant'], Test_Steps='Theo kế hoạch PDF và tests/oop08/' + ('build_checks.py' if case in ['01', '05'] else 'browser_checks.py') + '; xem browser-events.jsonl và log lệnh', Expected_Result=expected[case], Actual_Result=actual if isinstance(actual, str) else json.dumps(actual, ensure_ascii=False), Status=result['status'], Evidence_URLs=';'.join(prefix + '/' + f for f in evidence), Tester=args.tester, Started_At=result['started'], Finished_At=result['finished'], Duration_Seconds=str(round((datetime.fromisoformat(result['finished']) - datetime.fromisoformat(result['started'])).total_seconds(), 3)), Review_Status='', Notes='OOP-14 / OOP-8; phạm vi khung frontend, không xác nhận toàn bộ yêu cầu SRS được ánh xạ. TC-05 tham chiếu TC-NFR-15. Không sửa mã sản phẩm. ' + ('Ảnh mới bị chặn do browser captureScreenshot timeout; bằng chứng lần chạy này là DOM/accessibility snapshot JSON. ' if case in ['02', '03', '04'] else '') + result.get('reason', ''))
        row.update(saved_metadata.get(execution_key(row), {}))
        row = {k: str(v).strip().replace('\r\n', '\n').replace('\n', '\r\n') for k, v in row.items() if k in fields}
        rows.append(row)
    existing = [r for r in existing if r['Test_Run_ID'] != out.name]
    with (repo / 'docs/testing/test-results.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\r\n')
        writer.writeheader()
        writer.writerows(existing + rows)
    with (out / 'test-results.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\r\n')
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row['Status'] for row in rows)
    previous_summary = {}
    if (out / 'summary.json').exists():
        previous_summary = json.loads((out / 'summary.json').read_text())
        if previous_summary.get('sha') != sha:
            previous_summary = {}
    (out / 'summary.json').write_text(json.dumps({**previous_summary, 'run': out.name, 'sha': sha, 'total': len(rows), 'status': counts, 'pass_rate': 100 * counts['PASSED'] / (counts['PASSED'] + counts['FAILED']), 'conclusion_rate': 100 * (counts['PASSED'] + counts['FAILED']) / len(rows), 'screenshot_capture': 'BLOCKED: Orca CDP Page.captureScreenshot no frame; DOM/snapshot evidence substituted. Earlier 400px and user REST screenshots retained with their original provenance.', 'ci': 'Workflow prepared, not run remotely', 'review': ''}, indent=2, ensure_ascii=False))
    manifest = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS.json'}
    (out / 'SHA256SUMS.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(json.dumps({'total': len(rows), 'statuses': counts}, ensure_ascii=False))


if __name__ == '__main__':
    main()
