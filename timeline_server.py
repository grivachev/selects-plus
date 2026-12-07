# selects-plus Timeline server: every photo in time order, grouped into "stops" (new stop after a 2-minute gap).
# Keep/reject decisions are forwarded to the running Selects server, so they land in Curated and the taste model.
# Also keeps the favourites shared with the Selects add-on, exports them, and renames libraries.
# Usually started by launch.sh, which reads config.env. Run by hand: python timeline_server.py → http://127.0.0.1:8766
import json, os, sqlite3, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
# Folders come from config.env via launch.sh; these are the defaults.
DATA = os.path.expanduser(os.environ.get('SELECTS_PLUS_DATA') or '~/Library/Application Support/selects-plus')
EXPORTS = os.path.expanduser(os.environ.get('SELECTS_PLUS_EXPORTS') or '~/Pictures/Selects favourites')
os.makedirs(DATA, exist_ok=True)
SELECTS = 'http://127.0.0.1:8765'
GAP = 120  # seconds between stops
ORIENT_CACHE = DATA + '/orientation_cache.json'   # sha -> 'v' | 'h' | 's'

def orientation(path, sha, cache):
    if sha in cache: return cache[sha]
    try:
        from PIL import Image
        try:
            import pillow_heif; pillow_heif.register_heif_opener()
        except Exception: pass
        with Image.open(path) as im:
            w, h = im.size
            if im.getexif().get(274, 1) in (5, 6, 7, 8): w, h = h, w   # rotated JPEGs
        o = 'h' if w > h * 1.05 else 'v' if h > w * 1.05 else 's'
    except Exception:
        o = 's'
    cache[sha] = o; return o

FAV_FILE = DATA + '/favourites.json'   # list of sha256; kept apart from Selects' own database
PATHS = {}
LIB = {'name': 'library'}                                     # sha -> original path, filled by load()

def favs():
    try: return set(json.load(open(FAV_FILE)))
    except Exception: return set()

import threading; FAV_LOCK = threading.Lock()   # clicks arrive on parallel threads

def save_favs(s):
    tmp = f'{FAV_FILE}.{threading.get_ident()}.tmp'; json.dump(sorted(s), open(tmp, 'w')); os.replace(tmp, FAV_FILE)

def export_favs(shas, tag):
    # Full-resolution JPEG copies in time order; original colour, uncropped. Originals are only read.
    from PIL import Image, ImageOps
    try:
        import pillow_heif; pillow_heif.register_heif_opener()
    except Exception: pass
    out = f"{EXPORTS}/favourites_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}{tag}"
    os.makedirs(out)
    for i, sha in enumerate(shas, 1):
        src = PATHS[sha]
        with Image.open(src) as im:
            exif = im.info.get('exif'); icc = im.info.get('icc_profile'); im = ImageOps.exif_transpose(im).convert('RGB')
        kw = dict(quality=95, subsampling=0)
        if exif:
            e = Image.Exif(); e.load(exif); e[0x0112] = 1; kw['exif'] = e.tobytes()
        if icc: kw['icc_profile'] = icc
        im.save(f"{out}/{i:02d}_{os.path.splitext(os.path.basename(src))[0]}.jpg", **kw)
    return out

REGISTRY = os.path.expanduser('~/.selects/libraries.json')

def rename_library(new):
    # Selects keeps the registry in memory and rewrites it on changes, so stop it, edit the file, start it again.
    import subprocess, time, shutil
    new = ' '.join(new.split())
    if not new or len(new) > 60 or any(ord(c) < 32 for c in new): raise ValueError('name must be 1-60 characters')
    pid = subprocess.run(['/usr/sbin/lsof', '-ti', 'tcp:8765', '-sTCP:LISTEN'], capture_output=True, text=True).stdout.split()
    pid += subprocess.run(['/usr/bin/pgrep', '-f', 'selects serve --host 127.0.0.1 --port 8765'], capture_output=True, text=True).stdout.split()
    pids = {int(x) for x in pid}
    def alive(p):
        try: os.kill(p, 0); return True
        except OSError: return False
    for x in pids: os.kill(x, 15)   # includes stray copies that aren't serving
    for _ in range(40):              # Selects can ignore a normal stop while busy: wait, then force
        if not any(alive(x) for x in pids): break
        time.sleep(.25)
    for x in pids:
        if alive(x): os.kill(x, 9)
    reg = json.load(open(REGISTRY))
    shutil.copy2(REGISTRY, REGISTRY + '.bak-' + datetime.now().strftime('%Y%m%d-%H%M%S'))
    for l in reg['libraries']:
        if l['id'] == reg['active_id']: l['name'] = new
    tmp = REGISTRY + '.tmp'; json.dump(reg, open(tmp, 'w'), indent=2); os.replace(tmp, REGISTRY)
    subprocess.run(['/bin/zsh', HERE + '/launch.sh', 'start'], timeout=40)
    return new

def active_db():
    # Follow whichever library is active in Selects, so the timeline matches where keeps are saved.
    try:
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        libs = json.load(op.open(f'{SELECTS}/api/libraries', timeout=5))
        lib = next(l for l in libs['libraries'] if l['id'] == libs['active_id'])
        return lib['path'] + '/.selects/index.db', lib['name']
    except Exception:
        return None, None   # Selects isn't running

def load():
    path, name = active_db(); LIB['name'] = name
    db = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    rows = db.execute("""select p.id, p.sha256, p.path, p.taken_at, s.decision
                         from photos p left join swipes s on s.photo_id=p.id
                         where p.sha256 is not null and p.taken_at is not null order by p.taken_at, p.path""").fetchall()
    try: cache = json.load(open(ORIENT_CACHE))
    except Exception: cache = {}
    n0 = len(cache); stops, last = [], None; fv = favs()
    for pid, sha, path, ts, dec in rows:
        PATHS[sha] = path
        t = datetime.fromisoformat(ts[:19])
        if last is None or (t - last).total_seconds() > GAP: stops.append([])
        stops[-1].append(dict(id=pid, sha=sha, name=os.path.basename(path), t=t.strftime('%a %d %b %H:%M:%S'), d=dec or '', o=orientation(path, sha, cache), f=sha in fv))
        last = t
    if len(cache) != n0: json.dump(cache, open(ORIENT_CACHE, 'w'))
    return stops

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><title>__LIB__ · Timeline</title><style>
body{margin:0;font:14px -apple-system,Helvetica,sans-serif;background:#141414;color:#ddd}
header{position:sticky;top:0;z-index:5;background:#141414ee;padding:10px 18px;border-bottom:1px solid #333;display:flex;gap:18px;align-items:center}
header b{color:#fff} label{cursor:pointer} .help{opacity:.6;font-size:12px;margin-left:auto}
.stop{padding:10px 18px 4px} .stop h3{margin:6px 0 8px;font-weight:600;color:#fff;font-size:14px} .stop h3 span{opacity:.55;font-weight:400}
.grid{display:flex;flex-wrap:wrap;gap:6px}
.ph{position:relative;height:150px;background:#222;border-radius:6px;overflow:hidden;cursor:pointer;outline:3px solid transparent}
.ph.oh{width:200px} .ph.ov{width:113px} .ph.os{width:150px} .ph img{width:100%;height:100%;object-fit:cover} .ph.keep{outline-color:#3fbf5a} .ph.reject img{opacity:.35}
.ph.cur{box-shadow:0 0 0 3px #fff} .ph .b{position:absolute;left:5px;top:5px;font-size:11px;padding:1px 6px;border-radius:9px;background:#3fbf5a;color:#000;display:none}
.ph.keep .b{display:block}
body.keptonly .ph:not(.keep){display:none} body.favonly .ph:not(.fav){display:none}
.ph .st{position:absolute;right:4px;top:2px;font-size:20px;line-height:1;color:#fff;text-shadow:0 0 3px #000;opacity:0;padding:2px}
.ph:hover .st{opacity:.75} .ph.fav .st{opacity:1;color:#ffcc33} #ex{background:#ffcc33;color:#000;border:0;border-radius:7px;padding:4px 11px;font:inherit;font-weight:600;cursor:pointer} #ex:disabled{opacity:.4;cursor:default} .ph.hid{display:none} .stop.empty{display:none}
.seg{display:inline-flex;border:1px solid #444;border-radius:7px;overflow:hidden} .seg button{background:none;border:0;color:#bbb;padding:4px 11px;font:inherit;cursor:pointer}
.seg button.on{background:#3a3a3a;color:#fff} .ph .o{position:absolute;right:5px;bottom:5px;font-size:10px;padding:0 5px;border-radius:7px;background:#000a;color:#ccc}
#ov{position:fixed;inset:0;background:#000e;display:none;z-index:9;align-items:center;justify-content:center;flex-direction:column}
#ov img{max-width:94vw;max-height:86vh} #ov .cap{margin-top:8px;font-size:13px} #ov .cap b.k{color:#3fbf5a} #ov .cap b.r{color:#e55}
</style></head><body>
<header><b id="lib" title="Click to rename this library" style="cursor:pointer">__LIB__ ✎</b><span id="cnt"></span><span class="seg" id="seg"><button data-f="all">All</button><button data-f="v">Vertical</button><button data-f="h">Horizontal</button></span><label><input type="checkbox" id="ko"> kept only</label><label><input type="checkbox" id="fo"> ★ favourites only</label><button id="ex">Export ★</button>
<span class="help">click = keep / unkeep · ☆ or F = favourite · hover + Space = big view · ← → move · K keep · X reject · A / V / H = all, vertical, horizontal · Esc close</span></header>
<div id="root"></div><div id="ov"><img id="big"><div class="cap" id="cap"></div></div>
<script>
const STOPS=__DATA__, S='__SELECTS__'; const flat=[]; let cur=0, hov=null; let F=localStorage.getItem('tl_filter')||'all';
const fits=p=>F==='all'||p.o===F||p.o==='s';   // square photos show in both
const shown=p=>fits(p)&&(!document.body.classList.contains('keptonly')||p.d==='keep')&&(!document.body.classList.contains('favonly')||p.f);
const root=document.getElementById('root');
STOPS.forEach((st,si)=>{const d=document.createElement('div');d.className='stop';d.id='s'+si;
  d.innerHTML=`<h3>${st[0].t.slice(0,-3)} <span>· ${st.length} photo${st.length>1?'s':''} · <i></i></span></h3><div class="grid"></div>`;
  const g=d.querySelector('.grid');
  st.forEach(p=>{p.si=si;p.i=flat.length;flat.push(p);const e=document.createElement('div');e.className='ph o'+p.o;p.el=e;
    e.innerHTML=`<img loading="lazy" src="${S}/api/thumb/${p.sha}"><span class="b">kept</span><span class="st" title="Favourite (F)">★</span><span class="o">${p.o==='h'?'H':p.o==='v'?'V':'□'}</span>`;
    e.onclick=()=>{cur=p.i;mark();set(p,p.d==='keep'?'reject':'keep')};
    e.querySelector('.st').onclick=ev=>{ev.stopPropagation();cur=p.i;mark();fav(p)};
    e.ondblclick=()=>{cur=p.i;open_()};e.onmouseenter=()=>hov=p;e.onmouseleave=()=>{if(hov===p)hov=null};g.appendChild(e);paint(p)});
  root.appendChild(d)});
function paint(p){p.el.classList.toggle('fav',!!p.f);p.el.classList.toggle('keep',p.d==='keep');p.el.classList.toggle('reject',p.d==='reject')}
function stopInfo(){const ko=document.body.classList.contains('keptonly'),fo=document.body.classList.contains('favonly');
  STOPS.forEach((st,si)=>{const vis=st.filter(fits),k=vis.filter(p=>p.d==='keep').length,e=document.getElementById('s'+si);
    st.forEach(p=>p.el.classList.toggle('hid',!fits(p)));
    e.querySelector('span').firstChild.textContent=`· ${vis.length} photo${vis.length===1?'':'s'} · `;
    e.querySelector('i').textContent=k?`${k} kept`:'none kept';e.classList.toggle('empty',!vis.length||(ko&&!k)||(fo&&!vis.some(p=>p.f&&(!ko||p.d==='keep'))))});
  const kept=flat.filter(p=>p.d==='keep'),kv=kept.filter(p=>p.o!=='h').length,kh=kept.filter(p=>p.o!=='v').length;
  document.getElementById('cnt').textContent=`${kept.length} kept (${kv} vertical · ${kh} horizontal) of ${flat.length} · ${STOPS.length} stops · ★ ${flat.filter(p=>p.f).length}`;
  const nx=flat.filter(p=>p.f&&fits(p)).length,ex=document.getElementById('ex');ex.disabled=!nx;
  ex.textContent=`Export ★ ${nx}${F==='v'?' vertical':F==='h'?' horizontal':''}`;
  document.querySelectorAll('#seg button').forEach(b=>b.classList.toggle('on',b.dataset.f===F))}
function setF(f){F=f;localStorage.setItem('tl_filter',f);stopInfo();if(!shown(flat[cur]))move(1)}
document.querySelectorAll('#seg button').forEach(b=>b.onclick=()=>setF(b.dataset.f));
async function set(p,dec){const prev=p.d;p.d=dec;paint(p);stopInfo();cap();
  const r=await fetch('/swipe/'+p.sha,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({decision:dec})});
  if(!r.ok){p.d=prev;paint(p);stopInfo();cap();alert('Could not save — is Selects running?')}}
async function fav(p){p.f=!p.f;paint(p);stopInfo();cap();
  const r=await fetch('/fav/'+p.sha,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({on:p.f})});
  if(!r.ok){p.f=!p.f;paint(p);stopInfo();cap();alert('Could not save favourite')}}
document.getElementById('ex').onclick=async()=>{const sel=flat.filter(p=>p.f&&fits(p)),b=document.getElementById('ex');if(!sel.length)return;
  b.disabled=true;b.textContent=`Exporting ${sel.length}…`;
  const r=await fetch('/export',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({shas:sel.map(p=>p.sha),filter:F})});
  if(r.ok){const j=await r.json();alert(`Exported ${j.count} photos to\n${j.folder}`)}else alert('Export failed: '+await r.text());stopInfo()};
document.getElementById('fo').onchange=e=>{document.body.classList.toggle('favonly',e.target.checked);stopInfo();if(!shown(flat[cur]))move(1)};
function mark(){document.querySelectorAll('.ph.cur').forEach(e=>e.classList.remove('cur'));flat[cur].el.classList.add('cur')}
const ov=document.getElementById('ov');
function cap(){if(ov.style.display!=='flex')return;const p=flat[cur];
  document.getElementById('cap').innerHTML=`${p.t} · ${p.name} · ${p.f?'<b style="color:#ffcc33">★</b> ':''}${p.d==='keep'?'<b class=k>KEPT</b>':p.d==='reject'?'<b class=r>rejected</b>':'no decision'} · ${cur+1}/${flat.length}`}
function open_(){ov.style.display='flex';document.getElementById('big').src=S+'/api/preview/'+flat[cur].sha;mark();cap()}
function move(n){let c=cur+n;while(c>=0&&c<flat.length&&!shown(flat[c]))c+=n;
  if(c<0||c>=flat.length){if(shown(flat[cur]))return;c=flat.findIndex(shown);if(c<0)return}cur=c;
  mark();flat[cur].el.scrollIntoView({block:'nearest'});if(ov.style.display==='flex')open_()}
ov.onclick=()=>ov.style.display='none';
document.getElementById('ko').onchange=e=>{document.body.classList.toggle('keptonly',e.target.checked);stopInfo()};
document.onkeydown=e=>{const k=e.key;
  if(k==='ArrowRight'){move(1);e.preventDefault()}else if(k==='ArrowLeft'){move(-1);e.preventDefault()}
  else if(k===' '){if(ov.style.display==='flex')ov.style.display='none';else{if(hov&&shown(hov)){cur=hov.i;mark()}open_()}e.preventDefault()}
  else if(k==='Escape')ov.style.display='none';
  else if(k==='a'||k==='A')setF('all');else if(k==='v'||k==='V')setF('v');else if(k==='h'||k==='H')setF('h');
  else if(k==='f'||k==='F'){fav(flat[cur])}
  else if(k==='k'||k==='K'){set(flat[cur],'keep');move(1)}else if(k==='x'||k==='X'){set(flat[cur],'reject');move(1)}};
document.getElementById('lib').onclick=async()=>{const cur_=LIBNAME,n=prompt('Rename this library (Selects restarts for a few seconds):',cur_);
  if(!n||n.trim()===cur_)return;document.getElementById('lib').textContent='Renaming…';
  const r=await fetch('/rename',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:n})});
  if(r.ok)location.reload();else{alert('Rename failed: '+await r.text());location.reload()}};
// Catch up with keeps / favourites changed in Selects (or another tab).
async function refresh(){try{const r=await fetch('/state');if(!r.ok)return;const s=await r.json();
  if(s.lib!==LIBNAME){location.reload();return}
  const fv=new Set(s.favs);let ch=false;
  flat.forEach(p=>{const d=s.decisions[p.sha]||'',f=fv.has(p.sha);if(d!==p.d||f!==!!p.f){p.d=d;p.f=f;paint(p);ch=true}});
  if(ch){stopInfo();cap()}}catch(e){}}
const LIBNAME=document.getElementById('lib').textContent.replace(' ✎','');
addEventListener('focus',refresh);addEventListener('message',e=>{if(e.data==='tl-refresh')refresh()});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});setInterval(()=>{if(!document.hidden)refresh()},10000);
stopInfo();mark();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    # Only these pages may call the API: the Timeline itself and Selects (for the shared favourites).
    ORIGINS = ('http://127.0.0.1:8766', 'http://localhost:8766', 'http://127.0.0.1:8765', 'http://localhost:8765')
    def _send(self, code, body, ctype):
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        o = self.headers.get('Origin')
        if o in self.ORIGINS: self.send_header('Access-Control-Allow-Origin', o); self.send_header('Vary', 'Origin')
        self.end_headers(); self.wfile.write(body)
    def do_OPTIONS(self):
        o = self.headers.get('Origin')
        self.send_response(204 if o in self.ORIGINS else 403)
        if o in self.ORIGINS:
            self.send_header('Access-Control-Allow-Origin', o); self.send_header('Access-Control-Allow-Methods', 'GET, POST')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type'); self.send_header('Vary', 'Origin')
        self.send_header('Content-Length', '0'); self.end_headers()
    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/favs': return self._send(200, json.dumps(sorted(favs())).encode(), 'application/json')
        if path == '/state':   # current keeps + favourites, so an open page can catch up with changes made elsewhere
            dbp, name = active_db()
            if dbp is None: return self._send(503, b'Selects is not running', 'text/plain')
            with sqlite3.connect(f'file:{dbp}?mode=ro', uri=True) as db:
                dec = dict(db.execute('select p.sha256, s.decision from photos p join swipes s on s.photo_id=p.id').fetchall())
            return self._send(200, json.dumps({'lib': name, 'decisions': dec, 'favs': sorted(favs())}).encode(), 'application/json')
        if path not in ('/', '/index.html'): return self._send(404, b'not found', 'text/plain')
        if active_db()[0] is None:
            return self._send(503, '<body style="font:16px -apple-system;background:#141414;color:#ddd;padding:40px">Selects isn\'t running. Start it (launch.sh selects, or the Selects app) and reload.</body>'.encode(), 'text/html; charset=utf-8')
        data = json.dumps(load()); import html as _h
        html = PAGE.replace('__DATA__', data).replace('__SELECTS__', SELECTS).replace('__LIB__', _h.escape(LIB['name']))
        self._send(200, html.encode(), 'text/html; charset=utf-8')
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        o = self.headers.get('Origin')
        if (o and o not in self.ORIGINS) or not self.headers.get('Content-Type', '').startswith('application/json'):
            return self._send(403, b'forbidden', 'text/plain')   # blocks other websites from poking this local server
        ok = lambda s: len(s) == 64 and all(c in '0123456789abcdef' for c in s)
        if self.path.startswith('/fav/'):
            sha = self.path.split('/')[-1]
            if not ok(sha): return self._send(400, b'bad id', 'text/plain')
            with FAV_LOCK: s = favs(); (s.add if json.loads(body).get('on') else s.discard)(sha); save_favs(s)
            return self._send(200, json.dumps({'count': len(s)}).encode(), 'application/json')
        if self.path == '/rename':
            try: n = rename_library(str(json.loads(body).get('name', '')))
            except Exception as e: return self._send(400, str(e).encode(), 'text/plain')
            return self._send(200, json.dumps({'name': n}).encode(), 'application/json')
        if self.path == '/export':
            req = json.loads(body); shas = req.get('shas', [])
            if not shas or not all(ok(s) and s in PATHS for s in shas): return self._send(400, b'nothing to export', 'text/plain')
            tag = {'v': '_vertical', 'h': '_horizontal'}.get(req.get('filter'), '')
            try: out = export_favs(shas, tag)
            except Exception as e: return self._send(500, str(e).encode(), 'text/plain')
            os.system(f'open "{out}"')
            return self._send(200, json.dumps({'folder': out, 'count': len(shas)}).encode(), 'application/json')
        if not self.path.startswith('/swipe/'): return self._send(404, b'', 'text/plain')
        sha = self.path.split('/')[-1]
        if not ok(sha): return self._send(400, b'bad id', 'text/plain')
        dec = json.loads(body).get('decision')
        if dec not in ('keep', 'reject'): return self._send(400, b'bad decision', 'text/plain')
        req = urllib.request.Request(f'{SELECTS}/api/swipes/{sha}', data=json.dumps({'decision': dec}).encode(),
                                     headers={'Content-Type': 'application/json'}, method='POST')
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r: self._send(r.status, r.read(), 'application/json')
        except Exception as e: self._send(502, str(e).encode(), 'text/plain')

if __name__ == '__main__':
    print('Timeline on http://127.0.0.1:8766'); ThreadingHTTPServer(('127.0.0.1', 8766), H).serve_forever()
