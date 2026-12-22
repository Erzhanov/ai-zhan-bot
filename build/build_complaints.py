# Әр хаттамадан «Жалобы» тармағын (толық бастапқы мәтіннен) алып, векторға айналдырады. ~15–25 мин.
from _env import DATA, PROTOCOLS, AGENTS
import json, os, re, csv, glob, array, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(DATA, '..')
PROT = PROTOCOLS; AG = AGENTS
OUTM = os.path.join(DATA, 'complaints_meta.jsonl'); OUTV = os.path.join(DATA, 'complaints_vectors.f32')
END = re.compile(r'\n\s*(Анамнез|Физикальн|Лабораторн|Инструментальн|Показания для консультац|Диагностический алгоритм|Объективн|Осмотр|Перечень основных)', re.I)
def complaints(p):
    for s in p['sections']:
        t = s.get('text') or ''
        i = t.find('Жалоб')
        if i >= 0:
            seg = t[i:i + 2500]; m = END.search(seg, 20)
            seg = seg[:m.start()] if m else seg[:1200]
            seg = re.sub(r'\[\d+(?:[,\-–]\s*\d+)*\]', '', seg)
            return re.sub(r'\n{2,}', '\n', seg).strip()[:1200], 'жалобы'
    for s in p['sections']:
        t = s.get('text') or ''
        for key in ('Определение', 'Краткое описание'):
            i = t.find(key)
            if i >= 0: return t[i:i + 600].strip(), 'анықтама'
    return '', 'жоқ'
info = {}
for f in glob.glob(os.path.join(AG, '[0-9][0-9] *', 'index.csv')):
    for r in csv.DictReader(open(f, encoding='utf-8-sig')):
        d = info.setdefault(r['protocol_id'], {'agents': []})
        agent = os.path.basename(os.path.dirname(f))[3:]
        if r['Рөлі'] == 'негізгі': d.update(agent=agent, title=r['Хаттама'], age=r['Жас тобы'], sex=r['Жыныс'], icd=r['АХЖ-10'])
        if agent not in d['agents']: d['agents'].append(agent)
names = json.load(open(os.path.join(AG, 'agents.json'), encoding='utf-8'))
fold2name = {x['folder'][3:]: x['agent'] for x in names}
rows = []
for pid, d in info.items():
    p = json.load(open(os.path.join(PROT, pid + '.json'), encoding='utf-8'))
    c, kind = complaints(p)
    rows.append({'pid': pid, 'title': d['title'], 'agent': fold2name.get(d['agent'], d['agent']), 'agents': [fold2name.get(a, a) for a in d['agents']],
                 'age': d['age'], 'sex': d['sex'], 'icd': d['icd'], 'kind': kind, 'complaints': c})
print(f"{len(rows)} хаттама: жалобы={sum(r['kind']=='жалобы' for r in rows)}, анықтама={sum(r['kind']=='анықтама' for r in rows)}, жоқ={sum(r['kind']=='жоқ' for r in rows)}")
def embed(texts):
    req = urllib.request.Request('http://localhost:11434/api/embed', data=json.dumps({'model': 'bge-m3', 'input': texts}).encode(), headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())['embeddings']
if __name__ == '__main__':
    t0 = time.time()
    with open(OUTM, 'w', encoding='utf-8') as fm, open(OUTV, 'wb') as fv:
        for i in range(0, len(rows), 16):
            b = rows[i:i + 16]
            for r, v in zip(b, embed([f"{r['title']}\n{r['complaints']}" for r in b])):
                array.array('f', v).tofile(fv); fm.write(json.dumps(r, ensure_ascii=False) + '\n')
            n = min(i + 16, len(rows)); el = time.time() - t0
            print(f'  {n}/{len(rows)}  өтті {el/60:.0f} мин, қалды ~{el/n*(len(rows)-n)/60:.0f} мин', flush=True)
    print('Дайын.')
