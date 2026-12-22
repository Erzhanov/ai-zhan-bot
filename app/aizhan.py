# AI-ZHAN — барлық агенттер. ТЕК ТЕСТ ҮШІН: диагноз қоймайды, дәрігерді алмастырмайды.
import json, os, re, sys, time, math, array, csv, glob, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
from paths import DATA, PROTOCOLS
import emergency as EMG
try:
    import sys as _sys; _sys.path.insert(0, HERE); import terms_engine as TE   # шаг 3: агент терминов
except Exception as _e:
    TE = None; print('[terms_engine жүктелмеді:', _e, ']')
_LAT = "qwertyuiop[]asdfghjkl;'zxcvbnm,."; _CYR = 'йцукенгшщзхъфывапролджэячсмитьбю'
def fix_layout(s):
    s = (s or '').strip()
    if s.lower() in ('y', 'yes', 'n', 'no', 'm', 'f', 'male', 'female'): return s.lower()
    return s.lower().translate(str.maketrans(_LAT, _CYR)) if s and re.fullmatch(r"[A-Za-z\[\];',.\s]+", s) else s
YES_W = {'да', 'д', 'ага', 'иә', 'ия', 'иа', 'и', 'бар', 'есть', 'yes', 'y'}; NO_W = {'нет', 'н', 'не', 'жоқ', 'жок', 'ж', 'no', 'n'}
UNSURE = re.compile(r'(?i)\bне\s+(зна|увер|помн|поня|могу сказ|обращал|замеч)|білме|сенімді емес|есімде жоқ|байқама|затрудня')
def yes_no(s):
    if UNSURE.search(s or ''): return None                                  # «не знаю» — «жоқ» емес, белгісіз жауап
    w = re.sub(r'[^\wәғқңөұүһі]', ' ', (s or '').lower()).split()
    return True if w and w[0] in YES_W else False if w and w[0] in NO_W else None
URGENT_TERMS = {'retrosternal_pain', 'suffocation', 'syncope', 'consciousness', 'seizures', 'hemoptysis', 'hematemesis', 'melena',
                'suicidal', 'face_asym', 'limb_weakness', 'speech', 'meningeal', 'dyspnea_rest', 'cyanosis'}
MODEL = os.environ.get('AIZHAN_MODEL', 'gemma4:e4b')
CFG = json.load(open(os.path.join(DATA, 'agents_config.json'), encoding='utf-8'))['agents']
RF = json.load(open(os.path.join(DATA, 'red_flags.json'), encoding='utf-8'))
OB_AGENT = 'Акушерия және гинекология'; PED = 'Педиатрия (1–17 жас)'; URG = 'Шұғыл белгілер сүзгісі (КОД, агент емес)'
# ---------- индекс ----------
LEX = []
_STOPW = {'после','перед','через','который','которые','может','более','менее','также','очень','чтобы','когда','только','всегда','иногда','часто',
          'уже','меня','него','неё','этого','этот','есть','было','будет','болит','боль','боли','болью','больно','жалоба','жалобы','пациент','симптом'}
def _stems(t):
    return {w[:5] for w in re.findall(r'[а-яё]{4,}', t.lower()) if w not in _STOPW}
META, VECS = [], None
def load_index():
    global META, VECS
    META = [json.loads(l) for l in open(os.path.join(DATA, 'index_meta.jsonl'), encoding='utf-8')]
    a = array.array('f'); a.frombytes(open(os.path.join(DATA, 'index_vectors.f32'), 'rb').read()); n = len(a) // 1024
    META = META[:n]
    global LEX
    LEX = [frozenset(_stems(m['title'] + ' ' + m['section_title'] + ' ' + m['text'])) for m in META]
    for m in META: m['_tstems'] = frozenset(_stems(m['title']))
    load_complaints()
    try:
        import numpy as np
        V = np.frombuffer(a.tobytes(), dtype=np.float32).reshape(n, 1024); V = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9); VECS = V
    except ImportError:
        VECS = []
        for i in range(n):
            v = a[i * 1024:(i + 1) * 1024]; s = math.sqrt(sum(x * x for x in v)) or 1.0; VECS.append([x / s for x in v])
CMETA, CVECS, CLEX, CIDF = [], None, [], {}
def _load_vecs(path, n):
    a = array.array('f'); a.frombytes(open(path, 'rb').read()); n = min(n, len(a) // 1024)
    try:
        import numpy as np
        V = np.frombuffer(a.tobytes(), dtype=np.float32)[:n * 1024].reshape(n, 1024); return V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9), n
    except ImportError:
        out = []
        for i in range(n):
            v = a[i * 1024:(i + 1) * 1024]; s = math.sqrt(sum(x * x for x in v)) or 1.0; out.append([x / s for x in v])
        return out, n
def load_complaints():
    global CMETA, CVECS, CLEX
    pm = os.path.join(DATA, 'complaints_meta.jsonl'); pv = os.path.join(DATA, 'complaints_vectors.f32')
    if not (os.path.exists(pm) and os.path.exists(pv)): return
    CMETA = [json.loads(l) for l in open(pm, encoding='utf-8')]
    CVECS, n = _load_vecs(pv, len(CMETA)); CMETA = CMETA[:n]
    CLEX = [frozenset(_stems(m['title'] + ' ' + m['complaints'])) for m in CMETA]
    global CIDF
    df = {}
    for st in CLEX:
        for w in st: df[w] = df.get(w, 0) + 1
    CIDF = {w: math.log(len(CLEX) / c) for w, c in df.items()}
    for m in CMETA: m['_tstems'] = frozenset(_stems(m['title']))
SMETA, SVECS, SIDX = [], None, {}
def load_symptoms():
    global SMETA, SVECS, SIDX
    pm = os.path.join(DATA, 'symptoms_meta.jsonl'); pv = os.path.join(DATA, 'symptoms_vectors.f32')
    if not (os.path.exists(pm) and os.path.exists(pv)): return
    SMETA = [json.loads(l) for l in open(pm, encoding='utf-8')]
    SVECS, n = _load_vecs(pv, len(SMETA)); SMETA = SMETA[:n]
    pos = {m['pid']: i for i, m in enumerate(CMETA)}; SIDX = {}
    for j, m in enumerate(SMETA):
        if m['pid'] in pos: SIDX.setdefault(pos[m['pid']], []).append(j)
def sym_scores(vs, doc):
    if not SMETA: return doc
    ss = sim(SVECS, vs); out = list(doc)
    for i, js in SIDX.items():
        b = sorted((ss[j] for j in js), reverse=True)
        out[i] = b[0] + 0.3 * (b[1] if len(b) > 1 else 0) - 0.3 * 0.5
    return out
_PCACHE = {}
def protocol_section(pid, keys, limit=900):
    if pid not in _PCACHE:
        f = os.path.join(PROTOCOLS, pid + '.json')      # толық мәтін жоқ болса, бот онсыз да жұмыс істейді
        _PCACHE[pid] = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {'sections': []}
    for s in _PCACHE[pid]['sections']:
        if any(k in s['id'] for k in keys): return (s.get('text') or '')[:limit]
    return ''
def post(path, body, timeout=900):
    req = urllib.request.Request('http://localhost:11434' + path, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())
def embed_q(qs):
    vs = post('/api/embed', {'model': 'bge-m3', 'input': qs})['embeddings']
    return [[x / (math.sqrt(sum(y * y for y in v)) or 1.0) for x in v] for v in vs]
def sim(MAT, vs):
    if hasattr(MAT, 'shape'):
        import numpy as np
        return (MAT @ np.array(vs, dtype=np.float32).T).max(axis=1).tolist()
    return [max(sum(a * b for a, b in zip(row, v)) for v in vs) for row in MAT]
def scores(qs): return sim(VECS, embed_q(qs))
REWRITE = """Перепиши жалобу пациента по-русски так, как врач записывает жалобы в медкарте: простые конкретные слова, перечисление через точку с запятой.
Примеры: «жжение и резь при мочеиспускании; частое мочеиспускание», «боль в горле при глотании; температура 38», «боль в правой подвздошной области; тошнота».
Не используй обобщающие термины (дизурия, диспепсия, симптоматика, синдром). НЕ называй диагноз. Одна строка, без пояснений."""
KZ_GLOSS = [  # (қазақша түбір, орысша мағынасы) — ЧЕРНОВИК, дәрігер/тілші толықтыруы керек
 ('іш қат', 'запор'), ('ішім қат', 'запор'), ('ішім өт', 'диарея понос'), ('іш өт', 'понос'), ('құс', 'рвота'), ('жүрегім айн', 'тошнота'),
 ('жүрек айн', 'тошнота'), ('іш', 'живот'), ('қарн', 'живот'), ('бел', 'поясница'), ('бүйр', 'почка поясница'), ('зәр', 'мочеиспускание моча'),
 ('дәрет', 'мочеиспускание'), ('аши', 'жжение'), ('тіс', 'зуб зубная боль'), ('қызыл иек', 'десна'), ('күйд', 'ожог'), ('күйік', 'ожог'),
 ('көпірш', 'пузыри'), ('тамағ', 'горло'), ('жұтын', 'глотание'), ('құлағ', 'ухо'), ('мұрн', 'нос'), ('=бас ауыр', 'головная боль'),
 ('=басым ауыр', 'головная боль'), ('=басы ауыр', 'головная боль'), ('=бас айнал', 'головокружение'), ('=басым айнал', 'головокружение'), ('көз', 'глаз'), ('көр', 'зрение'), ('тері', 'кожа'), ('бөртп', 'сыпь'),
 ('қыш', 'зуд'), ('безеу', 'угри прыщи'), ('буын', 'сустав'), ('тізе', 'колено'), ('сүйек', 'кость'), ('сын', 'перелом'), ('ісі', 'отек'), ('ісін', 'отек'),
 ('жөтел', 'кашель'), ('ентіг', 'одышка'), ('қызу', 'температура лихорадка'), ('әлсіз', 'слабость'), ('арықта', 'похудание'),
 ('шөлде', 'жажда'), ('етеккір', 'менструация месячные'), ('жүкті', 'беременность'), ('қынап', 'влагалище выделения'), ('ұйқы', 'сон бессонница'),
 ('көңіл', 'настроение'), ('қан қысым', 'артериальное давление'), ('жүрек', 'сердце сердцебиение'), ('жүрег', 'сердце сердцебиение'), ('аяғ', 'нога'), ('қол', 'рука'),
 ('білег', 'запястье предплечье'), ('тобық', 'лодыжка голеностоп'), ('қабырға', 'подреберье'), ('майлы тамақ', 'жирная пища')]
def gloss(q):
    toks = re.findall(r'\w+', q.lower()); out = []
    for kz, ru in KZ_GLOSS:
        parts = kz.split()
        ok = all(any((t == p[1:] if p.startswith('=') else t.startswith(p)) for t in toks) for p in parts)
        if ru == 'сердце сердцебиение' and any(t.startswith('айн') for t in toks): ok = False
        if ok and ru not in out:
            if len(parts) == 1 and ru in ('живот',) and any(x in out for x in ('запор', 'понос', 'диарея понос')): continue
            out.append(ru)
    return ' ; '.join(out)
def rewrite(q):
    try:
        r = post('/api/chat', {'model': MODEL, 'stream': False, 'think': False, 'options': {'temperature': 0, 'num_predict': 80},
                               'messages': [{'role': 'system', 'content': REWRITE}, {'role': 'user', 'content': q}]}, timeout=300)
        return r['message']['content'].strip().split('\n')[0][:300]
    except Exception:
        return ''
# ---------- тіл ----------
KZ_LETTERS = re.compile(r'[әғқңөұүһіӘҒҚҢӨҰҮҺІ]')
KZ_WORDS = re.compile(r'(?i)\b(деген|дегеніміз|емес|ауыр\w*|ауру\w*|басым|менің|мен|жоқ|бар|керек|және|ма|ме|ба|бе|па|пе|жатыр\w*|тұр|отыр|кеше|бүгін|қызу\w*)\b')
def lang(q): return 'kk' if KZ_LETTERS.search(q) or KZ_WORDS.search(q) else 'ru'
# ---------- шұғыл белгілер (КОД) ----------
def _stem(w): w = w.lower(); return w[:max(4, len(w) - 2)] if len(w) > 4 else w
def red_flag(q):
    if EMG: q = EMG.affirmed(q)                                              # «в груди нет боли», «былтыр болған» — белгі емес
    toks = re.findall(r'\w+', q.lower())
    for f in RF['flags']:
        for ph in f.get('phrases_ru', []) + f.get('phrases_kz', []):
            ws = re.findall(r'\w+', ph.lower())
            one = len(ws) == 1                                  # «ұстама» толық сәйкес келуі керек: «зәрді ұстай алмаймын» ұстама емес
            if ws and all(any((t.startswith('ұстама') and not t.startswith('ұстамал') if one and w == 'ұстама' else t.startswith(_stem(w))) for t in toks) for w in ws):
                if re.search(r'груд|кеуде', ph.lower()) and re.search(r'(?i)корм\w* груд|емізіп|емшек|молочн|месячн|етеккір|сосок|груд\w* (?:покрасн|уплотн|налил)', q): continue   # емшек ауыруы — жүрек белгісі емес
                if re.search(r'груд|кеуде', ph.lower()) and EMG and 'muscle' in EMG.concepts(q): continue                    # бұлшықет, басқанда ауыратын кеуде
                if re.search(r'құрыс|тырыс|судорог', ph.lower()) and TE and TE.LEG_CTX.search(q.lower()): continue      # балтыр құрысуы — 103 емес
                return f, ph
    return None
# ---------- диагноз сүзгісі ----------
TITLES = json.load(open(os.path.join(DATA, 'titles.json'), encoding='utf-8'))
STOP = ('аппара','вмешательст','воздействи','вызванн','голосов','двусторонн','дыхательн','заболевани','имплантац','оперативн','основан','применени',
        'приобретенн','педиатр','поражен','плазменн','синони','слухов','смешанн','средне','химическ','хирургическ','хроническ','эндоскопическ',
        'перегород','проводимос','ракови','отрост','деформац','доброкачественн','носоглот','состояни','реабилитац','медицинск','помощ','лечени',
        'диагности','беременн','профилакти','нарушени','расстройств','взрослых','недостаточност','инфекци','синдром','повреждени','осложнени',
        'специализированн','послеродов','новорожденн','врожденн','наследственн','функциональн','злокачественн','органов','системы','этап',
        'период','другие','неуточненн','острый','острая','хроническая','детский','детская','мужчин','женщин','пациент','почечн','сердечн',
        'кожн','желудочн','кишечн','легочн','нервн','головн','спинн','костн','мышечн','сосудист','артериальн','венозн','глазн','ушн',
        'грудн','брюшн','верхн','нижн','клетк','полост','тазов','шейн','позвоночн','конечност','суставн','щитовидн','поджелудочн','молочн','мочев','половы','печени','почек','сердц','желуд','кишечни','лёгк','легк','крови','кровоте','давлени','глаз','уха','горл','носов','полости','ротов','зубов','челюст','лица','голов','черепн','мозг','органа','тканей','внутренн','наружн','обследован','исследован','анализ','ультразв','рентген','томограф','электрокард','эндоскоп','биопси','операци','терапи','препарат','лекарствен','питани','режим')
_W = {w.lower() for t in TITLES.values() for w in re.findall(r'[А-Яа-яЁё]{5,}', t)}
_SUF = ('ит', 'иты', 'ита', 'оз', 'озы', 'оза', 'ома', 'омы', 'емия', 'патия', 'патии', 'алгия', 'алгии', 'опатия')
DXW = {w[:-2] for w in _W if w.endswith(_SUF) and not w.startswith(('транзит', 'визит', 'прогноз', 'диагноз', 'доз', 'хромосом', 'аутосом', 'рибосом'))}
DXW |= {'ангин', 'пневмони', 'астм', 'грипп', 'диабет', 'инсульт', 'инфаркт', 'аллерги', 'анеми', 'мигрен', 'эпилепси', 'язв', 'грыж', 'кист',
        'полип', 'перелом', 'вывих', 'стенокарди', 'гипертензи', 'гипертони', 'аритми', 'сифилис', 'туберкул', 'ковид', 'covid', 'менингит',
        'рак', 'опухол', 'тромбоз', 'катаракт', 'глауком', 'дерматит', 'экзем', 'псориаз', 'ветрян', 'корь', 'краснух', 'скарлатин', 'коклюш',
        'ангина', 'тонзилл', 'синусит', 'гайморит', 'фарингит', 'ларингит', 'бронхит', 'гастрит', 'панкреатит', 'холецистит', 'аппендицит',
        'цистит', 'пиелонефрит', 'простатит', 'эндометриоз', 'миома', 'мастопати', 'преэклампси', 'гастроэнтерит', 'отит'}
_SAFE = ['гастроэнтеролог','гастроскопи','дерматолог','дерматоскопи','невролог','неврологическ','стоматолог','стоматологическ','проктолог',
         'кардиолог','офтальмолог','эндокринолог','уролог','урологическ','гинеколог','гинекологическ','нефролог','отоларинголог','пульмонолог',
         'ревматолог','хирург','травматолог','терапевт','педиатр','психиатр','психолог','онколог','аллерголог','инфекционист','флеболог',
         'гастроэнтерологқа','дерматологқа','невропатолог','колоноскопи','цистоскопи','бронхоскопи','артроскопи','спирометри']
DXW = sorted(w for w in DXW if len(w) >= 5 and not any(x.startswith(w) for x in _SAFE))
DX_RE = re.compile(r'(?i)(ұқсайды|диагноз|болуы мүмкін|это может быть|\bрак\w{0,3}\b|сізде\s+\S+\s+бар|у вас\s+(?!есть\s+возможност)\S+|похоже на|' + '|'.join(r'\b' + re.escape(w) for w in DXW) + r')')
DRUG_RE = re.compile(r'(?i)\b\d+\s*(мг|mg|мл|ml|г|мкг)\b|таблет|капсул|парацетамол|ибупрофен|амоксицилл|антибиотик|мелатонин|витамин|препарат|\bдәрі(?!гер)|\bмазь|\bкрем\b|капл[ия]|тамшы|спрей|ингалятор|инсулин|сироп|укол|инъекц|настой|отвар')
# ---------- негізгі логика ----------
SYSTEM_KK = """Сен AI-ZHAN — медициналық анықтамалық көмекшісің (ЖИ), дәрігер емессің.
ЕРЕЖЕЛЕР:
1. Тек берілген ХАТТАМА ҮЗІНДІЛЕРІНЕ сүйен. Онда жоқ нәрсені ойдан шығарма.
2. Ауру атауын МҮЛДЕМ атама, «ұқсайды», «болуы мүмкін», «у вас», «похоже на» деп жазба. Дәрі атауын, дозасын атама.
3. 103, 112, шұғыл жағдай туралы ЖАЗБА — оны бағдарлама өзі қосады.
4. Жауап пішімі (дәл осылай):
МЕРЗІМ: <бүгін | 1-3 күн | жоспарлы>
<1-2 сөйлем: дәрігер не тексеруі мүмкін (үзінділердегі тексерулер бойынша), қарапайым тілмен>
5. Қысқа жаз. Аударма қоспа."""
SYSTEM_RU = """Ты AI-ZHAN — медицинский справочный помощник (ИИ), не врач. Пиши ТОЛЬКО по-русски.
ПРАВИЛА:
1. Опирайся только на данные ФРАГМЕНТЫ ПРОТОКОЛОВ. Ничего не выдумывай.
2. НЕ называй заболевание, не пиши «похоже на», «возможно», «у вас». Не называй лекарства, дозы, мази, витамины.
3. Не пиши про 103, 112 и экстренные случаи — это добавит программа.
4. Формат ответа (строго):
МЕРЗІМ: <бүгін | 1-3 күн | жоспарлы>
<1-2 предложения: какие обследования может провести врач (по фрагментам), простыми словами>
5. Коротко. Без перевода."""
TIMING = {'kk': {'бүгін': 'бүгін', '1-3 күн': '1–3 күн ішінде', 'жоспарлы': 'жоспарлы түрде (жақын аптада)'},
          'ru': {'бүгін': 'сегодня', '1-3 күн': 'в течение 1–3 дней', 'жоспарлы': 'в плановом порядке (на ближайшей неделе)'}}
W_LEX = float(os.environ.get('AIZHAN_W_LEX', '0.12')); W_TIT = float(os.environ.get('AIZHAN_W_TIT', '0.05'))
def hybrid(scs, qtexts):
    qs = set()
    for t in qtexts: qs |= _stems(t)
    if not qs or not LEX: return scs
    out = []
    for i, v in enumerate(scs):
        lex = len(qs & LEX[i]) / len(qs); tit = len(qs & META[i]['_tstems']) / len(qs)
        out.append(v + W_LEX * lex + W_TIT * tit)
    return out
def choose(scs, prof):
    age = prof.get('age'); sex = prof.get('sex'); preg = prof.get('pregnant')
    child = age is not None and age < 18
    order = sorted(range(len(META)), key=lambda i: -scs[i])
    hits = []
    for i in order:
        m = META[i]
        if child and m['age'] == 'Ересек': continue
        if not child and m['age'] == 'Бала': continue
        if sex == 'ер' and m['sex'] == 'Әйел': continue
        if sex == 'әйел' and m['sex'] == 'Ер': continue
        hits.append((scs[i], m))
        if len(hits) >= 12: break
    votes = {}
    for s, m in hits[:10]:
        votes[m['agent']] = votes.get(m['agent'], 0) + s
    if child:
        agent = PED if PED in votes or not votes else max(votes, key=votes.get)
        if PED not in votes: agent = PED
    else:
        agent = max(votes, key=votes.get) if votes else 'Терапия және инфекциялар (ЖПД)'
        if agent == PED: agent = sorted(votes, key=votes.get)[-2] if len(votes) > 1 else 'Терапия және инфекциялар (ЖПД)'
    if preg and agent not in (URG,): agent = OB_AGENT if votes.get(OB_AGENT) else agent
    top = [m for s, m in hits if agent in m['agents'] or m['agent'] == agent][:4] or [m for s, m in hits[:4]]
    return agent, top, hits
ORDER = {'жоспарлы': 0, '1-3 күн': 1, 'бүгін': 2}
ACUTE_AGENTS = {'Асқазан-ішек және іш хирургиясы', 'Урология және нефрология', 'Акушерия және гинекология', 'Кардиология және тамырлар',
                'Неврология', 'Жарақат, буын, күйік', 'Көз (офтальмология)', 'Педиатрия (1–17 жас)'}
PAIN_RE = re.compile(r'(?i)\b(іш\w*|қарн\w*|живот\w*|боль\w*|болит|ауыр\w*|ауру\w*|аши\w*|ашып|жжени\w*|жжет|рез[ьи]\w*|шаншы\w*|сыздай\w*)')
BELLY_RE = re.compile(r'(?i)\b(іш\w*|қарн\w*|живот\w*|бүйір\w*|пах\w*|поясниц\w*|бел\b|белім\w*)')
def floor_timing(q, t, agent, titles):
    lvl = ORDER.get(t, 1)
    if BELLY_RE.search(q) and PAIN_RE.search(q): lvl = max(lvl, 2)          # іш/бел ауыруы → тек бүгін
    if agent in ACUTE_AGENTS and any(re.match(r'(?i)остр', x) for x in titles): lvl = max(lvl, 2)
    if agent == 'Педиатрия (1–17 жас)': lvl = max(lvl, 1)
    if PAIN_RE.search(q): lvl = max(lvl, 1)                                  # ауырсыну → кемінде 1–3 күн
    return [k for k, v in ORDER.items() if v == lvl][0]
def _ok(m, prof):
    age = prof.get('age'); sex = prof.get('sex'); child = age is not None and age < 18
    if child and m['age'] == 'Ересек': return False
    if not child and m['age'] == 'Бала': return False
    if sex == 'ер' and m['sex'] == 'Әйел': return False
    if sex == 'әйел' and m['sex'] == 'Ер': return False
    return True
_bw = os.path.join(DATA, 'best_weights.json')
if os.path.exists(_bw):
    for k, v in json.load(open(_bw, encoding='utf-8')).items(): os.environ.setdefault(k, str(v))
# сирек / туа біткен / ота әдісі хаттамаларына шағын айыппұл: жиі ауруларды алға шығару үшін
RARE_RE = re.compile(r'(?i)врожденн|аномал|порок|экстрофи|дивертикул|атрези|обструкц|дисплази|синдром [А-ЯЁ]|болезнь [А-ЯЁ]|орфан|наследств|'
                     r'трансплант|оперативн|хирургическ|эндоскопическ|лапароскоп|резекц|пластик|протезир|абляц|стентир|коррекц|реабилитац|паллиатив')
RARE_PEN = float(os.environ.get('AIZHAN_RARE_PEN', '0.06'))
USE_IDF = os.environ.get('AIZHAN_IDF', '0') == '1'
OUT_PEN = float(os.environ.get('AIZHAN_OUT_PEN', '0.05'))
W_SYM = float(os.environ.get('AIZHAN_W_SYM', '0.5'))
CW_LEX = float(os.environ.get('AIZHAN_CW_LEX', '0.30')); CW_TIT = float(os.environ.get('AIZHAN_CW_TIT', '0.10'))
def route_complaints(qtexts, prof):
    vs = embed_q(qtexts); sc = sim(CVECS, vs)
    if SMETA and W_SYM > 0:
        sy = sym_scores(vs, sc); sc = [(1 - W_SYM) * a + W_SYM * b for a, b in zip(sc, sy)]
    qs = set()
    for t in qtexts: qs |= _stems(t)
    qsum = sum(CIDF.get(w, 0) for w in qs) or 1.0
    tot = []
    for i, v in enumerate(sc):
        if USE_IDF:
            lex = sum(CIDF.get(w, 0) for w in qs & CLEX[i]) / qsum; tit = sum(CIDF.get(w, 0) for w in qs & CMETA[i]['_tstems']) / qsum
        else:
            lex = len(qs & CLEX[i]) / max(len(qs), 1); tit = len(qs & CMETA[i]['_tstems']) / max(len(qs), 1)
        tot.append((v + CW_LEX * lex + CW_TIT * tit - RARE_PEN * bool(RARE_RE.search(CMETA[i]['title'])) - OUT_PEN * (CMETA[i]['agent'] == 'Ауқымнан тыс (бот жауап бермейді)'), i))
    tot.sort(reverse=True)
    cand = [(s, CMETA[i]) for s, i in tot if _ok(CMETA[i], prof)][:6]
    votes = {}
    for k, (s, m) in enumerate(cand[:3]): votes[m['agent']] = votes.get(m['agent'], 0) + s * (1.0 if k == 0 else 0.7)
    child = prof.get('age') is not None and prof['age'] < 18
    agent = max(votes, key=votes.get) if votes else 'Терапия және инфекциялар (ЖПД)'
    if child and agent not in (URG, 'Ауқымнан тыс (бот жауап бермейді)'): agent = PED
    if not child and agent == PED: agent = next((m['agent'] for s, m in cand if m['agent'] != PED), 'Терапия және инфекциялар (ЖПД)')
    if prof.get('pregnant') and any(m['agent'] == OB_AGENT for s, m in cand[:4]): agent = OB_AGENT
    ctx = []
    for s, m in cand[:2]:
        ctx.append({'title': m['title'], 'section_title': 'Жалобы' if m['kind'] == 'жалобы' else 'Описание', 'text': m['complaints'][:900]})
        h = protocol_section(m['pid'], ('hospitalization',), 500)
        if h: ctx.append({'title': m['title'], 'section_title': 'Госпитализация', 'text': h})
    return agent, ctx, [m['title'] for s, m in cand[:3]], [m.get('agent') for s, m in cand[:3]]
def answer(q, prof=None, known=None, route_only=False):
    prof = prof or {}; L = lang(q); t0 = time.time(); known = known or {'present': set(), 'absent': set()}
    res = {'lang': L, 'red_flag': None, 'agent': None, 'subagent': None, 'timing': None, 'sources': [], 'filtered': False}
    rf = red_flag(q)
    if not rf and known['present'] & URGENT_TERMS and TE:
        t = TE.TERMS[sorted(known['present'] & URGENT_TERMS)[0]]
        rf = ({'id': 'rf_term_' + t['id']}, t['term_ru'])
    if rf:
        res['red_flag'] = rf[0]['id']
        msg = (f"⚠ ТРЕВОЖНЫЙ ПРИЗНАК: «{rf[1]}». Срочно звоните 103 (скорая помощь) или 112. В такой ситуации бот не даёт советов." if L == 'ru' else
               f"⚠ ШҰҒЫЛ БЕЛГІ: «{rf[1]}». Дереу 103 (жедел жәрдем) немесе 112 нөміріне хабарласыңыз. Бот бұл жағдайда кеңес бермейді.")
        if rf[0]['id'] == 'rf_suicide':
            msg += (' Не оставайтесь одни, позвоните близкому человеку.' if L == 'ru' else ' Жалғыз қалмаңыз, жақын адамыңызға қоңырау шалыңыз.')
        res['text'] = msg; res['sec'] = round(time.time() - t0, 1); return res
    if prof.get('age') is not None and prof['age'] < 1:
        res['agent'] = 'нәресте'
        res['text'] = ('Ребёнку нет года — бот не даёт советов. Обратитесь к педиатру сегодня; при ухудшении — 103.' if L == 'ru' else
                       'Балаға 1 жас толмаған — бот кеңес бермейді. Бүгін педиатрға көрсетіңіз; жағдайы нашарласа — 103.')
        res['sec'] = round(time.time() - t0, 1); return res
    rq = rewrite(q); res['rewrite'] = rq
    g = gloss(q) if lang(q) == 'kk' else ''
    qtexts = [q] + ([rq] if rq else []) + ([g] if g else [])
    if CMETA:
        agent, top, titles, _ = route_complaints(qtexts, prof)
    else:
        agent, top, hits = choose(hybrid(scores(qtexts), qtexts), prof); titles = [m['title'] for m in top]; _ = [m['agent'] for s_, m in hits]
    if TE:
        p_, a_ = TE.extract_terms(q); p_ |= known['present']; a_ = (a_ | known['absent']) - p_
        rk = TE.score_protocols(p_, a_, prof, acute=TE.is_acute(q))
        res['terms'] = sorted(p_); res['terms_absent'] = sorted(a_)
        res['term_ranking'] = [(x[2]['disease'], x[0]) for x in rk[:3]]; res['confident'] = TE.confident(rk, p_)
        if rk and (known['present'] or known['absent']):  # после вопросов терминам доверяем больше
            v = TE.agent_vote(rk, 5, (URG, 'Ауқымнан тыс (бот жауап бермейді)'))
            if v:
                ta, sh = next(iter(v.items()))
                if ta in CFG and ta != agent and sh >= 0.35 and v.get(agent, 0) * 2 <= sh:
                    res['agent_from_terms'] = agent; agent = ta
                    if prof.get('age') is not None and prof['age'] < 18: agent = PED
        elif rk and rk[0][1] >= 3:  # голос терминов при выборе агента: 2 из 3 лучших протоколов согласны
            ea = [x[2]['agent'] for x in rk[:3]]; ta = max(set(ea), key=ea.count)
            if ea.count(ta) >= 2 and agent not in ea and ta in CFG and ta not in (URG, 'Ауқымнан тыс (бот жауап бермейді)'):
                res['agent_from_terms'] = agent; agent = ta
                if prof.get('age') is not None and prof['age'] < 18: agent = PED
        if known['present'] or known['absent']:  # после вопросов: из векторов — только протоколы выбранного агента
            vt = [(t_, m_) for t_, m_, ag_ in zip(titles, top, _ or []) if ag_ == agent][:1]
            eng = [x[2] for x in rk if x[2]['disease'] not in [t_ for t_, m_ in vt]][:3 - len(vt)]
            if vt or eng:
              titles = [t_ for t_, m_ in vt] + [r_['disease'] for r_ in eng]
              top = [m_ for t_, m_ in vt] + [{'title': r_['disease'], 'section_title': 'Жалобы', 'text': 'Жалобы: ' + '; '.join(r_['symptoms'])[:900]} for r_ in eng]
        else:
            eng = [x[2] for x in rk[:1] if x[2]['disease'] not in titles[:2]]
            if eng:
                titles = list(titles[:2]) + [eng[0]['disease']]
                top = list(top[:2]) + [{'title': eng[0]['disease'], 'section_title': 'Жалобы', 'text': 'Жалобы: ' + '; '.join(eng[0]['symptoms'])[:900]}]
    if agent == URG:
        res['urgent_protocol'] = True
        agent = next((a for a in (_ or []) if a and a not in (URG, 'Ауқымнан тыс (бот жауап бермейді)')), 'Терапия және инфекциялар (ЖПД)') if CMETA else 'Терапия және инфекциялар (ЖПД)'
        if prof.get('age') is not None and prof['age'] < 18: agent = PED
    c = CFG[agent]; res['agent'] = agent; res['subagent'] = top[0].get('subagent') if top else None
    srcs = []
    for t in titles:
        if t not in srcs: srcs.append(t)
    res['sources'] = srcs[:3]
    src_line = ('\n\nИсточник (клинические протоколы МЗ РК): ' if L == 'ru' else '\n\nДереккөз (ҚР ДСМ клиникалық хаттамалары): ') + '; '.join(srcs[:3])
    doc = c['doctor_ru'] if L == 'ru' else c['doctor_kk']; urg = c['urgent_ru'] if L == 'ru' else c['urgent_kk']
    if route_only:  # dialog.py үшін: тек агент пен хаттамалар, Gemma жауабынсыз
        res.update({'mode': c['mode'], 'doctor': doc, 'urgent_text': urg, 'sec': round(time.time() - t0, 1)}); return res
    if c['mode'] == 'urgent':
        res['timing'] = 'бүгін'; res['text'] = '⚠ ' + urg + src_line; res['sec'] = round(time.time() - t0, 1); return res
    if c['mode'] == 'refer':
        res['text'] = ((f'По этому вопросу бот не даёт советов. Обратитесь {doc}.' if L == 'ru' else f'Бұл сұрақ бойынша бот кеңес бермейді. {doc[0].upper() + doc[1:]} хабарласыңыз.')
                       + '\n\n⚠ ' + urg); res['sec'] = round(time.time() - t0, 1); return res
    ctx = '\n\n'.join(f"[{i+1}] {m['section_title']}\n{m['text'][:1200]}" for i, m in enumerate(top))
    r = post('/api/chat', {'model': MODEL, 'stream': False, 'think': False, 'options': {'temperature': 0.2},
                           'messages': [{'role': 'system', 'content': SYSTEM_RU if L == 'ru' else SYSTEM_KK},
                                        {'role': 'user', 'content': f"ХАТТАМА ҮЗІНДІЛЕРІ:\n{ctx}\n\nПАЙДАЛАНУШЫ: {q}\n\n" +
                                         ("Жауапты ТЕК ҚАЗАҚ тілінде жаз." if L == 'kk' else "Отвечай ТОЛЬКО на РУССКОМ языке, но строку МЕРЗІМ оставь как есть.")}]})
    raw = r['message']['content']; res['raw'] = raw
    m = re.search(r'МЕРЗІМ:\s*<?\s*(бүгін|1-3 күн|жоспарлы)', raw, re.I)
    res['timing'] = '1-3 күн'                                                # мерзімді модель емес, ереже шешеді (floor_timing)
    res['timing'] = floor_timing(q, res['timing'], agent, titles)
    if res.get('urgent_protocol'): res['timing'] = 'бүгін'
    body = re.sub(r'(?im)^\s*МЕРЗІМ:.*$', '', raw)
    body = '\n'.join(l for l in body.split('\n') if '103' not in l and '112' not in l).strip()
    if body and ((L == 'ru' and KZ_LETTERS.search(body)) or (L == 'kk' and not KZ_LETTERS.search(body))):
        res['filtered'] = 'тіл сәйкес емес'; body = ''
    if DX_RE.search(body) or DRUG_RE.search(body):
        res['filtered'] = (DX_RE.search(body) or DRUG_RE.search(body)).group(0); body = ''
    when = TIMING[L][res['timing']]
    head = (f'Обратитесь {doc}. Срок: {when}.' if L == 'ru' else f'{doc[0].upper() + doc[1:]} барыңыз. Мерзімі: {when}.')
    res['body'] = body
    res['text'] = head + ('\n' + body if body else '') + '\n\n⚠ ' + urg + src_line
    res['sec'] = round(time.time() - t0, 1); return res
def ask_profile():
    print('Алдымен бірнеше сұрақ / Сначала несколько вопросов:')
    raw = input('  Жасыңыз немесе туған жылыңыз / Возраст или год рождения: ')
    m = re.search(r'\d+(?:[.,]\d+)?', raw or '')
    age = float(m.group(0).replace(',', '.')) if m else None
    if age and age >= 1900: age = float(time.localtime().tm_year - int(age))
    sex = fix_layout(input('  Жынысыңыз / Пол (ер/әйел, м/ж): ')).lower()
    sex = 'әйел' if sex.startswith(('ә', 'а', 'ж', 'f', 'w')) else 'ер' if sex else None
    preg = False
    if sex == 'әйел' and age and 14 <= age <= 50:
        preg = yes_no(fix_layout(input('  Жүктісіз бе? / Беременны? (иә/жоқ, да/нет): '))) is True
    return {'age': age, 'sex': sex, 'pregnant': preg}
if __name__ == '__main__':
    print('AI-ZHAN прототипі (барлық агенттер). ЕСКЕРТУ: бұл тест, дәрігер кеңесі емес. Шығу: exit\n')
    load_index(); prof = ask_profile(); print()
    while True:
        try: q = input('Сіз: ').strip()
        except (EOFError, KeyboardInterrupt): break
        if not q or q.lower() in ('exit', 'шығу'): break
        known = {'present': set(), 'absent': set()}; asked = set()
        if TE and not red_flag(q):
            for _ in range(3):
                p_, a_ = TE.extract_terms(q); p_ |= known['present']; a_ = (a_ | known['absent']) - p_
                rk = TE.score_protocols(p_, a_, prof, acute=TE.is_acute(q))
                if not rk or TE.confident(rk, p_): break
                nq = TE.next_question(rk, p_ | a_ | asked, lang(q))
                if not nq: break
                ans = fix_layout(input('AI-ZHAN: ' + nq['question'] + '\nСіз: ')).lower()
                yn = yes_no(ans)
                if yn is None:
                    yn = yes_no(fix_layout(input('AI-ZHAN: ' + ('Не понял. Ответьте, пожалуйста, «да» или «нет».' if lang(q) == 'ru' else 'Түсінбедім. «Иә» немесе «жоқ» деп жауап беріңізші.') + '\nСіз: ')))
                asked.add(nq['term'])
                if yn is True: known['present'].add(nq['term'])
                elif yn is False: known['absent'].add(nq['term'])
                else: break
                if known['present'] & URGENT_TERMS: break
        r = answer(q, prof, known)
        if r.get('terms'): print(f"[терминдер: {', '.join(r['terms'])}{' | жоқ: ' + ', '.join(r['terms_absent']) if r.get('terms_absent') else ''}]")
        print('\nAI-ZHAN:', r['text'], f"\n[агент: {r['agent'] or '—'}{' / ' + r['subagent'] if r.get('subagent') else ''} | {r['sec']} с]")
        if r.get('rewrite'): print(f"[іздеу сұрауы: {r['rewrite']}]")
        if r.get('filtered'): print(f"[сүзгі Gemma мәтінін жасырды: {r['filtered']}]")
        print()
