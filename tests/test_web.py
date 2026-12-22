# Чат-бет тесті: python test_web.py  — беттің жауабы dialog.py жауабымен бірдей ме (Ollama керек емес).
import _env, json, re, threading, urllib.request, urllib.error
import web as W, dialog as D
D.A.post = lambda *a, **k: (_ for _ in ()).throw(OSError('тест: Ollama өшік'))
W.READY.set()
srv = W.Server(('127.0.0.1', 0), W.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
B = f'http://127.0.0.1:{srv.server_port}'
def call(path, body=None, headers=None):
    r = urllib.request.Request(B + path, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json', **(headers or {})})
    try:
        with urllib.request.urlopen(r, timeout=60) as f: return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
def talk(q, prof, ans):
    j = call('/api/start', {'q': q, 'prof': prof})[1]; seen = n = 0; it = iter(ans); asked = []
    while True:
        for e in call(f"/api/next?id={j['id']}&after={seen}")[1]['events']:
            seen += 1
            if e['type'] != 'ask': return e, asked
            n += 1; no = 'жоқ' if j['lang'] == 'kk' else 'нет'; asked.append(e['text']); call('/api/answer', {'id': j['id'], 'n': n, 'a': no if e['text'] in SCR else next(it, no)})
SCR = (D.EMG.SCREEN['kk'], D.EMG.SCREEN['ru'])
X = []
def chk(name, c): X.append(bool(c)); print('✓' if c else '✗', name)
F, M = {'age': '30', 'sex': 'әйел'}, {'age': '45', 'sex': 'ер'}
CASES = [('көзім қышиды', F, [], 'result', '1-3 күн'), ('глаз красный и гноится', M, [], 'result', '1-3 күн'), ('белім ауырады, екі күн болды', M, ['иә'], 'emergency', '103'),
 ('белім ауырады, екі күн болды', M, ['білмеймін'], 'result', 'бүгін'), ('болит желудок натощак уже месяц', M, ['не знаю'], 'result', 'бүгін'), ('көзіме сілті тиіп кетті', M, [], 'emergency', '103'),
 ('кеудем ауырады', M, [], 'emergency', '103'), ('баламның іші ауырып тұр', {'age': '2', 'sex': 'ер'}, [], 'emergency', '103'), ('ГЭРБ деген не?', F, [], 'text', None), ('шашым түседі', M, [], 'result', 'жоспарлы'),
 ('көруім біртіндеп нашарлап барады', {'age': '1956', 'sex': 'ер'}, [], 'result', 'жоспарлы'), ('в глаз попала стружка', M, [], 'result', 'бүгін'), ('абракадабра', M, [], 'text', None), ('баламның қызуы бар', {'age': '0', 'sex': 'ер'}, [], 'text', None),
 ('үш күн бойы қызуым бар, жөтел', F, [], 'result', '1-3 күн'), ('қан қысымым 170-ке көтерілді', M, [], 'result', 'жоспарлы'), ('жүрегім қатты соғып тұр', M, ['жоқ', 'иә'], None, None),
 ('жүктімін, басым ауырып, көз алдым бұлдырап тұр', F, [], 'emergency', '103'), ('жүктімін, белім аздап ауырады', F, [], 'result', '1-3 күн'), ('күйеуім ұрады', F, [], 'text', None), ('ничего не радует, плачу', F, ['да'], 'emergency', '103')]
flat = lambda s: re.sub(r'[\s*_🚨⚠]+', '', s)
for q, prof, ans, kind, level in CASES:
    e, asked = talk(q, prof, ans); it = iter(ans); L = D.A.lang(q); last = ['']
    def ask(s):
        if s in SCR: return 'жоқ' if L == 'kk' else 'нет'
        if s.startswith(W.REASK) and last[0] in W.UNKNOWN: return last[0]
        last[0] = next(it, 'жоқ' if L == 'kk' else 'нет'); return last[0]
    ref = D.run(q, W.profile(prof), ask); v = e.get('view', {})
    ok = e.get('text') == ref and (kind is None or v['kind'] == kind and v['level'] == level)
    # бетте ештеңе жоғалмауы керек: мәтіннің әр жолы көріністе бар
    shown = flat(json.dumps(v, ensure_ascii=False)); lost = []
    for l in ref.split('\n'):
        l = re.sub(r'https?://\S+|·|\([^)]*редакция[^)]*\)', '', l.strip()); l = l[2:] if l.startswith('- ') else l
        if re.match(r'\*\*(Қорытынды|Итог|Мерзімі|Срок|Дереккөздер|Источники)', l): continue
        for s in re.split(r':\*\*', l):                                     # «**Тексерулер:** мәтін» беттe тақырып пен мәтінге бөлінеді
            s = flat(s).rstrip(':.')
            if s and json.dumps(s, ensure_ascii=False)[1:-1] not in shown: lost.append(l)
    n_links = len(re.findall(r'https?://', ref)); got = shown.count('http')
    chk(f'{q[:38]:38} {prof["age"]:>4} | {v.get("kind")} {v.get("level")} | сұрақ {len(asked)}', ok and not lost and got >= n_links)
    if lost: print('    жоғалды:', lost)
    if not ok: print('    алынды:', (e.get('text') or str(e))[:150].replace('\n', ' / '))
    if v.get('kind') == 'result': chk('    мерзім, дәрігер, дереккөз бар', v['when'] and v['doctor'] and v['sources'] and v['note'] and not any('Дж' in b['x'] for s in v['sections'] for b in s['blocks']))
chk('жасы бос -> қате', call('/api/start', {'q': 'x', 'prof': {'sex': 'ер'}})[0] == 400)
chk('жасы 500 -> қате', call('/api/start', {'q': 'x', 'prof': {'age': '500', 'sex': 'ер'}})[0] == 400)
chk('бөтен Origin -> 403', call('/api/start', {'q': 'x', 'prof': F}, {'Origin': 'http://evil.example'})[0] == 403)
chk('бөтен Host -> 403', call('/api/status', None, {'Host': 'evil.example'})[0] == 403)
chk('тізімнен тыс файл ашылмайды', call('/../dialog.py')[0] == 404 and call('/dialog.py')[0] == 404)
j = call('/api/start', {'q': 'көзім қышиды', 'prof': F})[1]['id']; call(f'/api/next?id={j}&after=0')
r = [call('/api/answer', {'id': j, 'n': 1, 'a': 'жоқ'})[1]['ok'] for _ in range(2)]; chk('екі рет басу келесі сұраққа өтпейді', r == [True, False])
call('/api/cancel', {'id': j}); ev = call(f'/api/next?id={j}&after=0')[1]['events']
if ev[-1]['type'] != 'cancelled': ev += call(f'/api/next?id={j}&after={len(ev)}')[1]['events']
chk('тоқтату', ev[-1]['type'] == 'cancelled')
print(f'\nЧат-бет: {sum(X)}/{len(X)}'); raise SystemExit(0 if all(X) else 1)
