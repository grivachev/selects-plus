# Timeline review: every photo in time order, grouped into "stops" (new stop after a 2-minute gap).
# Keep/reject decisions are forwarded to the running Selects server, so they land in Curated and the taste model.
# Run: python timeline_server.py   → open http://127.0.0.1:8766
import json, os, sqlite3, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime

W = os.path.expanduser('~/Downloads/Trolltunga_workflow')
DB = W + '/library/.selects/index.db'
SELECTS = 'http://127.0.0.1:8765'
GAP = 120  # seconds between stops

def active_db():
    # Follow whichever library is active in Selects, so the timeline matches where keeps are saved.
    try:
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        libs = json.load(op.open(f'{SELECTS}/api/libraries', timeout=5))
        lib = next(l for l in libs['libraries'] if l['id'] == libs['active_id'])
        return lib['path'] + '/.selects/index.db', lib['name']
    except Exception:
        return DB, 'library'

def load():
    path, _ = active_db()
    db = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    rows = db.execute("""select p.id, p.sha256, p.path, p.taken_at, s.decision
                         from photos p left join swipes s on s.photo_id=p.id
                         where p.sha256 is not null and p.taken_at is not null order by p.taken_at, p.path""").fetchall()
    stops, last = [], None
    for pid, sha, path, ts, dec in rows:
        t = datetime.fromisoformat(ts[:19])
        if last is None or (t - last).total_seconds() > GAP: stops.append([])
        stops[-1].append(dict(id=pid, sha=sha, name=os.path.basename(path), t=t.strftime('%a %d %b %H:%M:%S'), d=dec or ''))
        last = t
    return stops

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><title>Trolltunga timeline</title><style>
body{margin:0;font:14px -apple-system,Helvetica,sans-serif;background:#141414;color:#ddd}
header{position:sticky;top:0;z-index:5;background:#141414ee;padding:10px 18px;border-bottom:1px solid #333;display:flex;gap:18px;align-items:center}
header b{color:#fff} label{cursor:pointer} .help{opacity:.6;font-size:12px;margin-left:auto}
.stop{padding:10px 18px 4px} .stop h3{margin:6px 0 8px;font-weight:600;color:#fff;font-size:14px} .stop h3 span{opacity:.55;font-weight:400}
.grid{display:flex;flex-wrap:wrap;gap:6px}
.ph{position:relative;width:150px;height:150px;background:#222;border-radius:6px;overflow:hidden;cursor:pointer;outline:3px solid transparent}
.ph img{width:100%;height:100%;object-fit:cover} .ph.keep{outline-color:#3fbf5a} .ph.reject img{opacity:.35}
.ph.cur{box-shadow:0 0 0 3px #fff} .ph .b{position:absolute;left:5px;top:5px;font-size:11px;padding:1px 6px;border-radius:9px;background:#3fbf5a;color:#000;display:none}
.ph.keep .b{display:block}
body.keptonly .ph:not(.keep){display:none} body.keptonly .stop.nokeep{display:none}
#ov{position:fixed;inset:0;background:#000e;display:none;z-index:9;align-items:center;justify-content:center;flex-direction:column}
#ov img{max-width:94vw;max-height:86vh} #ov .cap{margin-top:8px;font-size:13px} #ov .cap b.k{color:#3fbf5a} #ov .cap b.r{color:#e55}
</style></head><body>
<header><b>Timeline</b><span id="cnt"></span><label><input type="checkbox" id="ko"> kept only</label>
<span class="help">click = keep / unkeep · double-click or Space = big view · ← → move · K keep · X reject · Esc close</span></header>
<div id="root"></div><div id="ov"><img id="big"><div class="cap" id="cap"></div></div>
<script>
const STOPS=__DATA__, S='__SELECTS__'; const flat=[]; let cur=0;
const root=document.getElementById('root');
STOPS.forEach((st,si)=>{const d=document.createElement('div');d.className='stop';d.id='s'+si;
  d.innerHTML=`<h3>${st[0].t.slice(0,-3)} <span>· ${st.length} photo${st.length>1?'s':''} · <i></i></span></h3><div class="grid"></div>`;
  const g=d.querySelector('.grid');
  st.forEach(p=>{p.si=si;p.i=flat.length;flat.push(p);const e=document.createElement('div');e.className='ph';p.el=e;
    e.innerHTML=`<img loading="lazy" src="${S}/api/thumb/${p.sha}"><span class="b">kept</span>`;
    e.onclick=()=>{cur=p.i;mark();set(p,p.d==='keep'?'reject':'keep')};
    e.ondblclick=()=>{cur=p.i;open_()};g.appendChild(e);paint(p)});
  root.appendChild(d)});
function paint(p){p.el.classList.toggle('keep',p.d==='keep');p.el.classList.toggle('reject',p.d==='reject')}
function stopInfo(){STOPS.forEach((st,si)=>{const k=st.filter(p=>p.d==='keep').length,e=document.getElementById('s'+si);
  e.querySelector('i').textContent=k?`${k} kept`:'none kept';e.classList.toggle('nokeep',!k)});
  document.getElementById('cnt').textContent=`${flat.filter(p=>p.d==='keep').length} kept of ${flat.length} · ${STOPS.length} stops`}
async function set(p,dec){const prev=p.d;p.d=dec;paint(p);stopInfo();cap();
  const r=await fetch('/swipe/'+p.sha,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({decision:dec})});
  if(!r.ok){p.d=prev;paint(p);stopInfo();cap();alert('Could not save — is Selects running?')}}
function mark(){document.querySelectorAll('.ph.cur').forEach(e=>e.classList.remove('cur'));flat[cur].el.classList.add('cur')}
const ov=document.getElementById('ov');
function cap(){if(ov.style.display!=='flex')return;const p=flat[cur];
  document.getElementById('cap').innerHTML=`${p.t} · ${p.name} · ${p.d==='keep'?'<b class=k>KEPT</b>':p.d==='reject'?'<b class=r>rejected</b>':'no decision'} · ${cur+1}/${flat.length}`}
function open_(){ov.style.display='flex';document.getElementById('big').src=S+'/api/preview/'+flat[cur].sha;mark();cap()}
function move(n){cur=Math.max(0,Math.min(flat.length-1,cur+n));
  if(document.body.classList.contains('keptonly'))while(flat[cur]&&flat[cur].d!=='keep'&&cur>0&&cur<flat.length-1)cur+=n;
  mark();flat[cur].el.scrollIntoView({block:'nearest'});if(ov.style.display==='flex')open_()}
ov.onclick=()=>ov.style.display='none';
document.getElementById('ko').onchange=e=>document.body.classList.toggle('keptonly',e.target.checked);
document.onkeydown=e=>{const k=e.key;
  if(k==='ArrowRight'){move(1);e.preventDefault()}else if(k==='ArrowLeft'){move(-1);e.preventDefault()}
  else if(k===' '){ov.style.display==='flex'?ov.style.display='none':open_();e.preventDefault()}
  else if(k==='Escape')ov.style.display='none';
  else if(k==='k'||k==='K'){set(flat[cur],'keep');move(1)}else if(k==='x'||k==='X'){set(flat[cur],'reject');move(1)}};
stopInfo();mark();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype):
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path not in ('/', '/index.html'): return self._send(404, b'not found', 'text/plain')
        html = PAGE.replace('__DATA__', json.dumps(load())).replace('__SELECTS__', SELECTS)
        self._send(200, html.encode(), 'text/html; charset=utf-8')
    def do_POST(self):
        if not self.path.startswith('/swipe/'): return self._send(404, b'', 'text/plain')
        sha = self.path.split('/')[-1]
        if len(sha) != 64 or not all(c in '0123456789abcdef' for c in sha): return self._send(400, b'bad id', 'text/plain')
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        dec = json.loads(body).get('decision')
        if dec not in ('keep', 'reject'): return self._send(400, b'bad decision', 'text/plain')
        req = urllib.request.Request(f'{SELECTS}/api/swipes/{sha}', data=json.dumps({'decision': dec}).encode(),
                                     headers={'Content-Type': 'application/json'}, method='POST')
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r: self._send(r.status, r.read(), 'application/json')
        except Exception as e: self._send(502, str(e).encode(), 'text/plain')

if __name__ == '__main__':
    print('Timeline on http://127.0.0.1:8766'); ThreadingHTTPServer(('127.0.0.1', 8766), H).serve_forever()
