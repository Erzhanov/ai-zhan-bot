# Шаг 1: парсер протоколов -> disease_map.json (коды МКБ, возраст, симптомы, экстренные показания)
# Запуск: python build_disease_map.py   (без Ollama, ~1 мин)
from _env import DATA, PROTOCOLS, AGENTS
import json, os, re, glob, math, collections
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = PROTOCOLS
CYR = str.maketrans('АВЕКМНОРСТХаеоср', 'ABEKMHOPCTXaeocp')

def norm_code(c):
    c = re.sub(r'\s+', '', c).translate(CYR).upper()
    return c

CODE_RE = re.compile(r'(?<![A-Za-zА-Яа-я0-9])([A-ZА-Я])\s?(\d{2})(?:\s?\.\s?(\d{1,2}))?(?![\d])')
def icd_codes(d):
    txt = (d.get('metadata') or {}).get('icd_source_text') or ''
    gi = next((s['text'] for s in d['sections'] if s['id'] == 'general_information'), '')
    i = gi.find('МКБ')
    if i >= 0:
        block = gi[i:i + 3000]
        j = re.search(r'Дата разработки|Сокращения|Пользователи протокола', block)
        txt += '\n' + (block[:j.start()] if j else block[:1500])
    out = []
    for m in CODE_RE.finditer(txt):
        L = m.group(1).translate(CYR).upper()
        if not ('A' <= L <= 'Z'): continue
        code = L + m.group(2) + ('.' + m.group(3) if m.group(3) else '')
        if code not in out: out.append(code)
    return out

def section(d, key):
    return '\n'.join(s['text'] for s in d['sections'] if s['id'].startswith(key))

def hosp(d):
    h = section(d, 'hospitalization')
    em, pl = [], []
    cur = None
    for l in h.split('\n'):
        l = l.strip(); low = l.lower()
        if 'экстренн' in low and 'показан' in low: cur = em; l = re.split(r':', l, 1)[1] if ':' in l else ''
        elif 'планов' in low and 'показан' in low: cur = pl; l = re.split(r':', l, 1)[1] if ':' in l else ''
        elif low.startswith('показания') or low.startswith('госпитализация'): cur = None; continue
        l = l.strip(' .;-•–')
        if cur is not None and len(l) > 3 and not re.fullmatch(r'(?i)нет|не проводится|не показана', l): cur.append(l)
    return em[:20], pl[:20]

NOISE = re.compile(r'(?i)http|image|\[|анамнез|как правило|таблиц|рисунок|^\d|см\.|приложени|могут отсутствовать|может отсутствовать|бессимптомн|в зависимости от')
PREF = re.compile(r'(?i)^(жалобы на|на|могут быть|возможны|возможно|характерны|отмечается|отмечаются|появление|наличие|выраженн\w+ )\s+')
def atoms(text):
    t = re.sub(r'(?i)жалобы( и анамнез)?\s*(на)?\s*[:.]?', '\n', text)
    out = []
    for p in re.split(r'\n|;|•|·|▪|◦|–\s|—\s|\s-\s|\d+\)\s', t):
        p = re.sub(r'\([^)]{0,80}\)', '', p)
        p = re.sub(r'^\s*\*.*', '', p)
        for q in split_and(p):
            q = re.sub(r'\s+', ' ', q).strip(' .,:;-–—*').lower()
            q = re.sub(r'^[^:]{0,45}:\s*', '', q)
            q = PREF.sub('', q).strip()
            if 3 <= len(q) <= 80 and not NOISE.search(q): out.append(normalize(q))
    seen = []
    for q in out:
        if q not in seen: seen.append(q)
    return seen

ADJ = re.compile(r'(ый|ий|ой|ая|яя|ое|ее|ые|ие)$')
def split_and(p):
    out = []
    for part in re.split(r',\s*|/', p):
        pieces = re.split(r'\s+и\s+', part)
        if len(pieces) == 2:
            L, R = pieces[0].strip().split(), pieces[1].strip().split()
            if len(L) == 1 and ADJ.search(L[0]) and len(R) >= 2:      # кожный и влагалищный зуд
                out += [L[0] + ' ' + ' '.join(R[1:]), ' '.join(R)]; continue
            if R and re.search(r'(ей|ов|ев|ах|ях)$', R[0]) and len(L) >= 2:  # изменения кожи и ногтей
                out.append(part); continue
        out += pieces
    return out

def normalize(q):
    q = re.sub(r'^головные боли', 'головная боль', q)
    w = q.split(' ')
    for k, t in enumerate(w):
        if t in ('боли', 'болей'): w[k] = 'боль'
        elif t.endswith('ую') and len(t) > 4: w[k] = t[:-2] + 'ая'
        elif k == 0 and re.search(r'[тдкгрнвшжчщзсбпл]у$', t) and len(t) >= 5: w[k] = t[:-1] + 'а'
    return ' '.join(w).replace('ё', 'е')

END_RE = re.compile(r'\n\s*(Физикальн\w*\s+(обследован|данн|исследован)|Лабораторн\w* (исследован|диагност)|Инструментальн|Показания для консультац|Диагностический алгоритм|Дифференциальн)', re.I)
def complaints_from_source(d):
    dg = '\n'.join(s['text'] for s in d['sections'] if s['id'].startswith('diagnos'))
    m = re.search(r'Жалоб', dg)
    if m:
        t = dg[m.start():]; e = END_RE.search(t, 40)
        return 'жалобы', t[:e.start() if e else 3000][:3500]
    m = re.search(r'(Диагностические критерии|Клиническ\w* (картин|проявлен|признак)|Критерии диагностики)', dg)
    if m:
        t = dg[m.start():]; e = END_RE.search(t, 40)
        return 'критерии', t[:e.start() if e else 2500][:2500]
    return None, ''

def population(d):
    lines = ' '.join((d.get('metadata') or {}).get('patient_population_source_lines') or [])
    return lines[:200]

recs = [json.loads(l) for l in open(os.path.join(DATA, 'complaints_meta.jsonl'), encoding='utf-8')]
rows, df = [], collections.Counter()
for r in recs:
    f = os.path.join(SRC, r['pid'] + '.json')
    if not os.path.exists(f): continue
    d = json.load(open(f, encoding='utf-8'))
    kind, ctext = complaints_from_source(d)
    if not kind and r['kind'] == 'жалобы': kind, ctext = 'жалобы', r['complaints']
    syms = atoms(ctext) if kind else []
    em, pl = hosp(d)
    codes = icd_codes(d)
    rows.append({'protocol_id': r['pid'], 'disease': r['title'], 'icd10': codes,
                 'icd10_main': sorted({c.split('.')[0] for c in codes}),
                 'icd11': None, 'agent': r['agent'], 'age_group': r['age'], 'sex': r['sex'],
                 'population': population(d), 'symptoms_source': kind or 'нет',
                 'symptoms': syms, 'emergency_indications': em, 'planned_indications': pl,
                 'version': (d.get('metadata') or {}).get('version_label'),
                 'review_status': 'auto_parsed_requires_clinician_review'})
    for s in set(syms): df[s] += 1
N = len(rows)
for row in rows:  # предварительные веса: редкий симптом = 3, частый = 1
    w = {}
    for s in row['symptoms']:
        idf = math.log(N / df[s])
        w[s] = 3 if idf > 4.5 else 2 if idf > 3 else 1
    row['symptom_weights'] = w
    row['weights_status'] = 'auto_idf_requires_review'
json.dump(rows, open(os.path.join(DATA, 'disease_map.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
terms = [{'term': s, 'protocols': df[s]} for s, _ in df.most_common()]
json.dump(terms, open(os.path.join(DATA, 'symptom_terms_raw.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# отчёт
noicd = [r for r in rows if not r['icd10']]
nosym = [r for r in rows if not r['symptoms']]
noem = [r for r in rows if not r['emergency_indications']]
rep = [f'# Отчёт парсера disease_map\n', f'Протоколов: {N}', f'С кодами МКБ-10: {N-len(noicd)}', f'С симптомами из «Жалоб»: {N-len(nosym)}',
       f'С показаниями к экстренной госпитализации: {N-len(noem)}', f'Уникальных симптомов (до словаря): {len(df)}', '',
       '## Топ-40 симптомов', *[f'- {t["term"]} — {t["protocols"]}' for t in terms[:40]], '', '## Без кодов МКБ',
       *[f'- {r["protocol_id"]} {r["disease"]}' for r in noicd]]
open(os.path.join(DATA, 'disease_map_report.md'), 'w', encoding='utf-8').write('\n'.join(rep))
print('\n'.join(rep[:8]))
