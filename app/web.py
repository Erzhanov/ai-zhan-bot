# AI-ZHAN чат-беті. Іске қосу: python web.py   (браузер өзі ашылады; тоқтату: Ctrl+C)
# Логика түгел dialog.py ішінде, бұл файл тек сұрақ-жауапты браузерге жеткізеді. Тек осы компьютерден ашылады, шағымдар сақталмайды.
import json, os, re, sys, threading, time, traceback, uuid, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import dialog as D
A = D.A
HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.join(HERE, 'web')
PORT = int(os.environ.get('AIZHAN_PORT', '8765'))
FILES = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css; charset=utf-8'),
         **{f'/golos-{s}.woff2': (f'golos-{s}.woff2', 'font/woff2') for s in ('cyrillic-ext', 'cyrillic', 'latin')}}
READY = threading.Event(); LOAD_ERR = []
PID2T = {r['protocol_id']: r['disease'] for r in D.DM.values()}
UNKNOWN = {'білмеймін', 'не знаю'}
REASK = ('Түсінбедім.', 'Не понял.')

# ---------- мәтінді бөлімдерге бөлу ----------
def _links(line):
    out = []
    for m in re.finditer(r'https?://[^\s·)]+(?: \(([^)]*)\))?', line):
        url = m.group(0).split(' ')[0]; pid = url.rstrip('/').split('/')[-1]
        out.append({'url': url, 'title': PID2T.get(pid, url) if '/disease/' in url else url, 'note': m.group(1) or ''})
    return out
def _kind(h):
    if '🚨' in h: return 'signs'
    if h.startswith(('Неге', 'Почему')): return 'why'
    if h.startswith(('Дәрігерге барғанша', 'До визита')): return 'home'
    if h.startswith(('Дәрігер тағайындауы', 'Что может назначить', 'Тексерулер', 'Обследования')): return 'exams'
    return 'other'
def parse(text):
    """dialog.py мәтіні -> беттің бөлімдері. Танылмаған жол жоғалмайды: ол жай мәтін болып шығады."""
    lines = [l.rstrip() for l in text.strip().split('\n')]
    first = lines[0] if lines else ''
    if first.startswith(('🚨', '⚠ ШҰҒЫЛ БЕЛГІ', '⚠ ТРЕВОЖНЫЙ ПРИЗНАК')):
        kind, level, head = 'emergency', '103', re.sub(r'^[🚨⚠\s]+', '', first); lines = lines[1:]
    elif re.match(r'\*\*(Қорытынды|Итог)', first): kind, level, head = 'result', None, ''; lines = lines[1:]
    else: kind, level, head = 'text', None, ''
    res = {'kind': kind, 'level': level, 'head': head, 'when': '', 'doctor': '', 'sections': [], 'sources': [], 'note': ''}
    cur = {'kind': 'other', 'title': '', 'blocks': []}
    def flush():
        if cur['title'] or cur['blocks']: res['sections'].append(dict(cur))
    for l in lines:
        s = l.strip()
        if not s: continue
        m = re.match(r'\*\*(?:Мерзімі|Срок):\*\* (.+?) — (?:обратитесь )?(.+?)\.?$', s)
        if m:
            res['when'], res['doctor'] = m.group(1), m.group(2)
            res['level'] = next((k for L in A.TIMING for k, v in A.TIMING[L].items() if v == m.group(1)), None); continue
        if re.match(r'\*\*(Дереккөздер|Источники):\*\*', s): res['source_names'] = s.split(':**', 1)[1].strip(); continue
        if kind == 'result' and s.startswith('https://'): res['sources'] += _links(s); continue
        if kind == 'result' and re.match(r'_(Бұл ақпараттық|Это справочный)', s): res['note'] = s.strip('_'); continue
        m = re.match(r'\*\*(.+?)\*\*\s*(.*)$', s)
        if m and (not m.group(2) or m.group(1).endswith(':')) and kind != 'text':
            flush(); h = m.group(1); cur = {'kind': _kind(h), 'title': re.sub(r'^🚨\s*', '', h).rstrip(':') + (':' if '🚨' in h else ''), 'blocks': []}
            if m.group(2): cur['blocks'].append({'t': 'p', 'x': m.group(2)})
            continue
        if s.startswith('- '): cur['blocks'].append({'t': 'li', 'x': s[2:]})
        elif s.startswith('_') and s.endswith('_'): cur['blocks'].append({'t': 'small', 'x': s.strip('_')})
        else: cur['blocks'].append({'t': 'p', 'x': s})
    flush(); return res

# ---------- сұхбат ----------
class Cancelled(Exception): pass
class Job:
    def __init__(self, q, prof):
        self.id = uuid.uuid4().hex; self.q = q; self.prof = prof; self.lang = A.lang(q); self.t = time.time()
        self.cv = threading.Condition(); self.events = []; self.answers = []; self.dead = False; self.last = ''
        threading.Thread(target=self.work, daemon=True).start()
    def emit(self, **e):
        with self.cv: self.events.append(e); self.cv.notify_all()
    def ask(self, s):
        if s.startswith(REASK) and self.last in UNKNOWN: return self.last    # «Білмеймін» батырмасы басылды — қайта сұрамаймыз
        n = len(self.answers); self.emit(type='ask', text=s, repeat=s.startswith(REASK))
        with self.cv:
            while len(self.answers) <= n and not self.dead:
                if not self.cv.wait(timeout=3600): self.dead = True
            if self.dead: raise Cancelled()
            self.last = self.answers[n]
        return self.last
    def work(self):
        try:
            READY.wait()
            if LOAD_ERR: raise RuntimeError('база жүктелмеді')
            text = D.run(self.q, self.prof, self.ask)
            self.emit(type='done', text=text, view=parse(text), sec=round(time.time() - self.t))
        except Cancelled: self.emit(type='cancelled')
        except Exception: traceback.print_exc(); self.emit(type='error')
    def answer(self, a, n):
        with self.cv:
            asked = sum(e['type'] == 'ask' for e in self.events)
            if n != asked or len(self.answers) >= asked: return False       # екі рет басылған батырма келесі сұраққа жауап болып кетпесін
            self.answers.append(a); self.cv.notify_all(); return True
    def cancel(self):
        with self.cv: self.dead = True; self.cv.notify_all()
    def next(self, after, wait=20):
        end = time.time() + wait
        with self.cv:
            while len(self.events) <= after and time.time() < end: self.cv.wait(timeout=max(0.05, end - time.time()))
            return self.events[after:]
JOBS = {}; JL = threading.Lock()
def new_job(q, prof):
    with JL:
        for k in sorted(JOBS, key=lambda k: JOBS[k].t)[:-19]: JOBS.pop(k).cancel()
        j = Job(q, prof); JOBS[j.id] = j; return j
def profile(p):
    """Беттен келген профиль -> aizhan.ask_profile() пішімі. Қате болса — ValueError."""
    m = re.fullmatch(r'\s*(\d{1,4}(?:[.,]\d+)?)\s*', str(p.get('age', '')))
    if not m: raise ValueError('age')
    age = float(m.group(1).replace(',', '.')); y = time.localtime().tm_year
    if 1900 <= age <= y: age = float(y - int(age))
    if not 0 <= age <= 120: raise ValueError('age')
    if p.get('sex') not in ('ер', 'әйел'): raise ValueError('sex')
    return {'age': age, 'sex': p['sex'], 'pregnant': bool(p.get('pregnant')) and p['sex'] == 'әйел' and 14 <= age <= 50}
def ollama_on():
    try: urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=1).read(); return True
    except Exception: return False

class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass                                         # шағымдар консольге де жазылмайды
    def send(self, code, body, ctype='application/json; charset=utf-8'):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff'); self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(b)
    def local(self):
        """Бөтен сайт осы бетке сұрау жібере алмасын."""
        hosts = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}; o = self.headers.get('Origin')
        return self.headers.get('Host') in hosts and (o is None or o in {'http://' + h for h in hosts})
    def do_GET(self):
        if not self.local(): return self.send(403, {'error': 'host'})
        u = urlparse(self.path)
        if u.path in FILES:
            f, t = FILES[u.path]; return self.send(200, open(os.path.join(WEB, f), 'rb').read(), t)
        if u.path == '/favicon.ico': return self.send(200, b'', 'image/x-icon')
        if u.path == '/api/status': return self.send(200, {'ready': READY.is_set(), 'error': bool(LOAD_ERR), 'ollama': ollama_on(), 'cards': len(D.CARDS)})
        if u.path == '/api/next':
            a = parse_qs(u.query); j = JOBS.get(a.get('id', [''])[0])
            if not j: return self.send(404, {'error': 'job'})
            try: after = max(0, int(a.get('after', ['0'])[0]))
            except ValueError: return self.send(400, {'error': 'after'})
            return self.send(200, {'events': j.next(after)})
        self.send(404, {'error': 'path'})
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); raw = self.rfile.read(n) if 0 <= n <= 20000 else None
        if raw is None: self.close_connection = True; return self.send(413, {'error': 'size'})
        if not self.local() or not (self.headers.get('Content-Type') or '').startswith('application/json'): return self.send(403, {'error': 'host'})
        try: d = json.loads(raw); assert isinstance(d, dict)
        except Exception: return self.send(400, {'error': 'json'})
        if self.path == '/api/start':
            q = str(d.get('q', '')).strip()[:1000]
            if not q: return self.send(400, {'error': 'q'})
            try: prof = profile(d.get('prof') or {})
            except ValueError as e: return self.send(400, {'error': str(e)})
            j = new_job(A.fix_layout(q), prof); return self.send(200, {'id': j.id, 'lang': j.lang})
        j = JOBS.get(str(d.get('id', '')))
        if not j: return self.send(404, {'error': 'job'})
        if self.path == '/api/answer': return self.send(200, {'ok': j.answer(str(d.get('a', ''))[:300], d.get('n'))})
        if self.path == '/api/cancel': j.cancel(); return self.send(200, {'ok': True})
        self.send(404, {'error': 'path'})
class Server(ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = os.name != 'nt'            # Windows-та екі көшірме бір портқа отырып қалмасын
def load():
    try: A.load_index()
    except Exception: traceback.print_exc(); LOAD_ERR.append(1)
    READY.set()
if __name__ == '__main__':
    srv = None
    for p in range(PORT, PORT + 10):
        try: srv = Server(('127.0.0.1', p), H); break
        except OSError: continue
    if not srv: sys.exit('Бос порт табылмады. AIZHAN_PORT айнымалысына басқа сан беріңіз.')
    threading.Thread(target=load, daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_port}/'
    print(f'AI-ZHAN беті ашылды: {url}\nБұл тест нұсқасы, дәрігер кеңесі емес. Тоқтату: Ctrl+C')
    if '--no-browser' not in sys.argv: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: print('\nТоқтады.')
