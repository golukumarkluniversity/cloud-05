"""Local progressive-delivery lab using two loopback HTTP servers."""
import argparse
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

from service import Handler


class Candidate(Handler):
    def do_GET(self):
        self.send_response(503 if self.server.fault else 200)
        self.end_headers()
        self.wfile.write(b"candidate")


def probe(server):
    try:
        with urlopen(f"http://127.0.0.1:{server.server_port}/", timeout=2) as r:
            return r.status
    except HTTPError as error:
        error.close()
        return error.code
    except OSError:
        return 0


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CLOUD-05 release lab</title><style>
body{font:18px/1.55 system-ui;background:#edf2f4;color:#173041;margin:8vh auto;padding:20px;max-width:760px}
main{background:white;padding:32px;border-radius:16px}button{padding:12px;margin:4px;background:#155e65;color:white;border:0;border-radius:5px;cursor:pointer}
pre{white-space:pre-wrap}small{color:#39646b}</style><main><small>CLOUD-05 / Local simulation</small>
<h1>Progressive delivery lab</h1><p>Start each trial on the baseline. Send one in five requests to the candidate, then check which release serves the final requests.</p>
<button onclick="trial('healthy')">Deploy healthy release</button>
<button onclick="trial('fault')">Deploy faulty release</button>
<pre id="result" aria-live="polite">Ready for a trial.</pre></main>
<script>async function trial(mode){
const buttons=document.querySelectorAll('button');buttons.forEach(b=>b.disabled=true);
const out=document.getElementById('result');out.textContent='Sending requests...';
try{const r=await fetch('/trial/'+mode,{method:'POST'});if(!r.ok)throw Error(r.status);
const d=await r.json();out.textContent=d.decision+'\\nCandidate responses: '+d.candidate.join(', ')+
'\\nBaseline responses: '+d.baseline.join(', ')+'\\nFinal route: '+d.route+
'\\nFinal responses: '+d.final.join(', ')}catch(e){out.textContent='Trial failed: '+e}
finally{buttons.forEach(b=>b.disabled=false)}}</script></html>"""


class Lab(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE.encode())

    def do_POST(self):
        if self.path not in ("/trial/fault", "/trial/healthy"):
            return self.send_error(404)
        with ThreadingHTTPServer(("127.0.0.1", 0), Candidate) as candidate:
            candidate.fault = self.path.endswith("/fault")
            threading.Thread(target=candidate.serve_forever, daemon=True).start()
            baseline, sample = [], []
            try:
                for i in range(10):
                    if i % 5 == 0:
                        sample.append(probe(candidate))
                    else:
                        baseline.append(probe(self.server.baseline))
                promote = all(code == 200 for code in sample + baseline)
                active = candidate if promote else self.server.baseline
                data = dict(decision="Promoted" if promote else "Rolled back",
                            candidate=sample, baseline=baseline,
                            route="candidate" if promote else "baseline",
                            final=[probe(active) for _ in range(3)])
            finally:
                candidate.shutdown()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as baseline:
        threading.Thread(target=baseline.serve_forever, daemon=True).start()
        with ThreadingHTTPServer(("127.0.0.1", args.port), Lab) as lab:
            lab.baseline = baseline
            url = f"http://127.0.0.1:{lab.server_port}/"
            print(f"Open {url}  |  Keep this window open during the demo.", flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            lab.serve_forever()
