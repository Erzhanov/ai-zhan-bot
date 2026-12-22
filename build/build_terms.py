# Шаг 2: словарь терминов. Сводит сырые симптомы из disease_map.json к стандартным терминам из terms/seed_*.py
# Запуск: python build_terms.py  -> terms.json, disease_map.json (добавляет term_weights), terms_report.md
from _env import DATA, PROTOCOLS, AGENTS
import json, os, re, glob, math, collections
HERE = os.path.dirname(os.path.abspath(__file__))
SEED = []
for f in sorted(glob.glob(os.path.join(HERE, 'terms', 'seed_*.py'))):
    ns = {}; exec(open(f, encoding='utf-8').read(), ns); SEED += ns['SEED']
T = {}
for tid, ru, system, pat, syn_ru, syn_kk, broader in SEED:
    assert tid not in T, tid
    T[tid] = {'id': tid, 'term_ru': ru, 'system': system, 'pattern': pat, 're': re.compile(pat, re.I),
              'syn_ru': syn_ru, 'syn_kk': syn_kk, 'broader': broader}
for t in T.values(): assert t['broader'] in (None, *T), t['id']

def ancestors(tid):
    out = set(); b = T[tid]['broader']
    while b: out.add(b); b = T[b]['broader']
    return out

def map_phrase(p):
    hit = {tid for tid, t in T.items() if t['re'].search(p)}
    anc = set().union(*[ancestors(h) for h in hit]) if hit else set()
    return sorted(hit - anc)

NOISE = re.compile(r'(?i)medelement|upload|^(т\.?п|т\.?д|др\.?\)?|нет|так|реже|редко|затем|а затем|общие|формы|признаки|симптомы|возможные|снижение|увеличение|пациента|женщины|мужчины|у женщин|нозология|длительность|отсутствуют|жалоб нет|начальный период)$|физикальн|физического|факторы риска|диагност|исследовани|в тяжелых случаях|при тяжелом течении|у детей раннего')
def resolve(phrases):
    out, prev = [], None
    phrases = list(phrases)
    for k, p in enumerate(phrases):
        if len(p.split()) == 1 and re.search(r'(ое|ая|ый|ий|ые|ие)$', p) and k + 1 < len(phrases) and len(phrases[k + 1].split()) >= 2:
            p = p + ' ' + phrases[k + 1].split()[-1]
        if NOISE.search(p) or len(re.sub(r'[^а-я]', '', p)) < 3: continue
        ids = map_phrase(p)
        if not ids and prev and len(p.split()) <= 3:
            w = prev.split()
            for cand in (' '.join(w[:-1] + [p]), ' '.join(w[:1] + [p]), ' '.join(w[:2] + [p])):
                ids = map_phrase(cand)
                if ids: p = cand; break
        out.append((p, ids))
        if ids: prev = p
    return out

rows = json.load(open(os.path.join(DATA, 'disease_map.json'), encoding='utf-8'))
mentions = mapped = 0; unmapped = collections.Counter(); df = collections.Counter()
for r in rows:
    terms = {}
    res = resolve(r['symptoms'])
    for p, ids in res:
        mentions += 1
        if ids: mapped += 1
        else: unmapped[p] += 1
        for i in ids: terms.setdefault(i, []).append(p)
    r['terms'] = {i: v for i, v in terms.items()}
    r['unmapped_symptoms'] = [p for p, ids in res if not ids]
    r['needs_manual_symptoms'] = len(terms) < 2
    for i in terms: df[i] += 1
# Шаг 2.1: пациент сам замечает эти признаки, а в протоколах они часто записаны в осмотре или анализах, не в жалобах
OBSERVABLE = ['hematuria', 'dark_urine', 'pale_stool', 'jaundice', 'edema', 'leg_edema', 'face_edema',
              'fever', 'cyanosis', 'pallor', 'lymph_nodes', 'melena', 'hematemesis', 'vomiting',
              'weight_loss', 'oliguria', 'polyuria', 'thirst', 'eye_red', 'joint_swelling', 'epistaxis']
SRCDIR = PROTOCOLS
NEGS = re.compile(r'(?i)отсутств|\bнет\b|\bне\s|\bбез\b|исключ|норм|отрицател|дифференц')
for r in rows:
    r['extra_terms'] = {}
    f = os.path.join(SRCDIR, r['protocol_id'] + '.json')
    if not os.path.exists(f): continue
    d = json.load(open(f, encoding='utf-8'))
    dg = '\n'.join(s_['text'] for s_ in d['sections'] if s_['id'].startswith('diagnos') and 'differ' not in s_['id'])
    for sent in re.split(r'(?<=[.;:\n])\s*', dg):
        if NEGS.search(sent) or len(sent) > 400: continue
        for tid in OBSERVABLE:
            if tid in r['terms'] or tid in r['extra_terms']: continue
            if any(a in r['terms'] for a in ancestors(tid)) and False: continue
            if T[tid]['re'].search(sent): r['extra_terms'][tid] = sent.strip()[:160]
    for tid in r['extra_terms']: df[tid] += 0
N = sum(1 for r in rows if r['symptoms'])
for r in rows:  # веса по редкости термина среди протоколов: 3 редкий, 2 средний, 1 частый
    r['term_weights'] = {}
    for i in r['terms']:
        idf = math.log(N / df[i])
        r['term_weights'][i] = 3 if idf > 3.5 else 2 if idf > 2.2 else 1
    for i in r.get('extra_terms', {}):  # признаки из осмотра/анализов — вес 1–2 (ниже жалоб)
        if i not in r['term_weights']:
            r['term_weights'][i] = 2 if df.get(i, 0) and math.log(N / max(df[i], 1)) > 3.5 else 1
json.dump(rows, open(os.path.join(DATA, 'disease_map.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
out = [{k: v for k, v in t.items() if k != 're'} | {'protocols': df[t['id']], 'snomed': None,
       'review_status': 'draft_requires_clinician_review'} for t in T.values()]
json.dump(out, open(os.path.join(DATA, 'terms.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cov = 100 * mapped / mentions
rep = ['# Отчёт словаря терминов', f'Терминов: {len(T)}', f'Упоминаний симптомов: {mentions}, сведено к терминам: {mapped} ({cov:.1f}%)',
       f'Протоколов с симптомами: {N}', f'Нужно дополнить вручную (<2 терминов): {sum(r["needs_manual_symptoms"] for r in rows)}', '', '## Термины по числу протоколов',
       *[f'- {t["term_ru"]} — {df[t["id"]]}' for t in sorted(T.values(), key=lambda t: -df[t['id']])], '',
       '## Топ-150 несведённых фраз', *[f'- {p} — {c}' for p, c in unmapped.most_common(150)]]
open(os.path.join(DATA, 'terms_report.md'), 'w', encoding='utf-8').write('\n'.join(rep))
print('\n'.join(rep[:4]))
print('нулевые термины:', [t for t in T if df[t] == 0])
print(' | '.join(f'{p}:{c}' for p, c in unmapped.most_common(120)))
