"""Execute the OOP-08 browser plan through the documented Orca CLI."""
import argparse
from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time
import urllib.request


def now():
    return datetime.now().astimezone().isoformat()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', required=True)
    parser.add_argument('--evidence', required=True)
    parser.add_argument('--cli', default=os.environ.get('ORCA_CLI_COMMAND', 'orca-ide'))
    parser.add_argument('--no-screenshots', action='store_true', help='Save DOM/snapshot evidence when renderer capture is unavailable')
    args = parser.parse_args()
    out = Path(args.evidence).resolve()
    out.mkdir(parents=True, exist_ok=True)
    results = []
    events = out / 'browser-events.jsonl'

    def call(*argv):
        started = now()
        completed = subprocess.run([args.cli, *argv, '--json'], text=True, stdout=subprocess.PIPE)
        response = json.loads(completed.stdout)
        with events.open('a') as stream:
            stream.write(json.dumps({'started': started, 'finished': now(), 'argv': argv, 'response': response}, ensure_ascii=False) + '\n')
        if not response.get('ok'):
            raise RuntimeError(response)
        return response['result']

    page = call('tab', 'create', '--url', 'http://localhost:5173/')['browserPageId']

    def action(*argv):
        return call(*argv, '--page', page)

    def evaluate(expression):
        value = action('eval', '--expression', expression)['result']
        return json.loads(value) if isinstance(value, str) else value

    def observe():
        return evaluate('JSON.stringify({url:location.href,title:document.title,h1:document.querySelector("h1")?.textContent,body:document.body.innerText,viewport:document.documentElement.clientWidth,page:document.documentElement.scrollWidth,menu:document.querySelector(".menu-toggle")?.getAttribute("aria-expanded"),userAgent:navigator.userAgent})')

    def capture(name):
        measurement = observe()
        # call() records the full snapshot in browser-events.jsonl.
        action('snapshot')
        if args.no_screenshots:
            return measurement
        panel_text = json.dumps(f"QA | {measurement['url']}\nviewport={measurement['viewport']} | page={measurement['page']} | menu={measurement.get('menu')}\n{now()}")
        evaluate('JSON.stringify((()=>{const p=document.createElement("pre");p.id="qa-evidence";p.textContent=' + panel_text + ';p.style.cssText="position:fixed;bottom:8px;left:8px;right:8px;margin:0;padding:10px;box-sizing:border-box;z-index:2147483647;pointer-events:none;white-space:pre-wrap;overflow-wrap:anywhere;background:#102a43;color:white;font:12px/1.5 monospace;";document.body.append(p);return true})())')
        shot = action('screenshot')
        shutil.copy2(shot['path'], out / f'{name}.png')
        evaluate('JSON.stringify(document.querySelector("#qa-evidence")?.remove() ?? null)')
        return measurement

    def record(case, variant, started, actual, passed, evidence):
        evidence = list(dict.fromkeys(
            'browser-events.jsonl' if p.endswith('.png') and not (out / p).exists() else p
            for p in evidence))
        if case in {'02', '03', '04'}:
            evidence = list(dict.fromkeys([*evidence, 'browser-results.json']))
        row = {'case': case, 'variant': variant, 'started': started, 'finished': now(), 'actual': actual,
               'status': 'PASSED' if passed else 'FAILED', 'evidence': evidence}
        results.append(row)
        (out / 'browser-results.json').write_text(json.dumps(results, indent=2, ensure_ascii=False))
        print(json.dumps({k: row[k] for k in ['case', 'variant', 'status']}, ensure_ascii=False), flush=True)

    action('viewport', '--width', '1280', '--height', '900', '--scale', '1')
    action('snapshot')
    started = now()
    root = capture('02-root-redirect')
    record('02', 'root', started, root, root['url'].endswith('/farmer') and root['h1'] == 'Cổng Người nuôi', ['02-root-redirect.png'])
    portals = {'farmer': 'Người nuôi', 'admin': 'Quản trị', 'warehouse': 'Kho',
               'installation': 'KTV lắp đặt', 'maintenance': 'KTV bảo trì', 'support': 'CSKH'}
    for route, title in portals.items():
        for reload_page in [False, True]:
            started = now()
            if reload_page:
                action('reload')
            else:
                action('goto', '--url', f'http://localhost:5173/{route}')
            variant = f'{route}-' + ('reload' if reload_page else 'direct')
            current = capture('02-' + variant)
            record('02', variant, started, current, current['h1'] == f'Cổng {title}' and current['url'].endswith('/' + route), ['02-' + variant + '.png'])
    started = now()
    action('goto', '--url', 'http://localhost:5173/qa-not-found')
    unknown = capture('02-not-found')
    record('02', '404', started, unknown, '404' in unknown['body'], ['02-not-found.png'])

    started = now()
    action('viewport', '--width', '400', '--height', '800', '--scale', '1', '--mobile')
    action('goto', '--url', 'http://localhost:5173/installation')
    action('snapshot')
    measurements = []
    for route in ['installation', 'support']:
        if route == 'support':
            action('click', '--selector', '#portal-navigation a[href="/support"]')
        measurements.append(capture('03-' + route + '-closed'))
        action('click', '--selector', '.menu-toggle')
        measurements.append(capture('03-' + route + '-open'))
    action('click', '--selector', '.menu-toggle')
    passed = all(x['viewport'] == 400 and x['page'] <= 400 for x in measurements)
    passed = passed and [x['menu'] for x in measurements] == ['false', 'true', 'false', 'true']
    passed = passed and measurements[2]['url'].endswith('/support') and measurements[2]['h1'] == 'Cổng CSKH'
    record('03', '400px-menu', started, measurements, passed, ['03-' + route + '-' + state + '.png' for route in ['installation', 'support'] for state in ['closed', 'open']])

    started = now()
    action('capture', 'start')
    rest = evaluate('''(async()=>{const started=new Date().toISOString();try{const {api}=await import('/src/api/client.ts');await api.notification.getAlerts();return JSON.stringify({started,finished:new Date().toISOString(),success:true})}catch(e){return JSON.stringify({started,finished:new Date().toISOString(),success:false,error:String(e),status:e.response?.status})}})()''')
    network = action('network', '--limit', '100')
    console = action('console', '--limit', '30')
    (out / '06a-rest-observation.json').write_text(json.dumps({'call': rest, 'network': network, 'console': console}, indent=2, ensure_ascii=False))
    results.append({'case': '06A', 'variant': 'official-gateway', 'started': started, 'finished': now(), 'status': 'BLOCKED', 'actual': rest, 'evidence': ['06a-rest-observation.json'], 'reason': 'No official Kong/backend deployed. See supplemental user-supplied QA Kong evidence.'})

    started = now()
    ws = evaluate('(async()=>JSON.stringify((await import("/src/api/gateway.ts")).buildWebSocketUrl("/ws/v1/ponds/qa-pond/live")))()')
    (out / '06b-websocket-http.json').write_text(json.dumps({'at': now(), 'url': ws}, indent=2))
    record('06B', 'http', started, ws, ws == 'ws://localhost:8000/ws/v1/ponds/qa-pond/live', ['06b-websocket-http.json'])

    @contextmanager
    def server(value, name):
        env = {**os.environ, 'VITE_KONG_BASE_URL': value}
        log = (out / (name + '-vite.log')).open('w')
        proc = subprocess.Popen(['npm', 'run', 'dev', '--', '--host', '127.0.0.1', '--port', '5175', '--strictPort'], cwd=Path(args.source).resolve() / 'web', env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError(f'Vite exited; see {name}-vite.log')
                try:
                    urllib.request.urlopen('http://127.0.0.1:5175', timeout=1)
                    break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError('Vite did not start')
            yield
        finally:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(timeout=10)
            log.close()

    for name, value, expected in [('missing', '', 'Thiếu biến môi trường VITE_KONG_BASE_URL'), ('invalid', 'not-a-url', 'VITE_KONG_BASE_URL không phải địa chỉ URL hợp lệ.')]:
        started = now()
        with server(value, '04-' + name):
            action('goto', '--url', 'http://127.0.0.1:5175/')
            action('wait', '--selector', '[role="alert"]')
            current = capture('04-' + name)
            record('04', name, started, current, expected in current['body'] and 'Lỗi khởi động ứng dụng' in current['body'], ['04-' + name + '.png', '04-' + name + '-vite.log'])
    started = now()
    with server('http://localhost:8000', '04-restored'):
        action('goto', '--url', 'http://127.0.0.1:5175/')
        action('wait', '--selector', 'h1')
        current = capture('04-restored')
        record('04', 'restored', started, current, current['h1'] == 'Cổng Người nuôi', ['04-restored.png', '04-restored-vite.log'])
    started = now()
    with server('https://kong.example.test', '06c-https'):
        action('goto', '--url', 'http://127.0.0.1:5175/')
        action('wait', '--selector', 'h1')
        url = evaluate('(async()=>JSON.stringify((await import("/src/api/gateway.ts")).buildWebSocketUrl("/ws/v1/ponds/qa-pond/live")))()')
        (out / '06c-websocket-https.json').write_text(json.dumps({'at': now(), 'url': url}, indent=2))
        record('06C', 'https', started, url, url == 'wss://kong.example.test/ws/v1/ponds/qa-pond/live', ['06c-websocket-https.json', '06c-https-vite.log'])
    action('goto', '--url', 'http://localhost:5173/farmer')
    action('viewport', '--reset')
    (out / 'browser-results.json').write_text(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
