# Барлық агенттердің үзінділерін bge-m3 арқылы векторға айналдырады.
# Тоқтап қалса, қайта іске қосыңыз — жасалған жерінен жалғастырады.
from _env import DATA, PROTOCOLS, AGENTS
import json, os, sys, time, csv, glob, array, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
AG = AGENTS
META = os.path.join(DATA, 'index_meta.jsonl'); VEC = os.path.join(DATA, 'index_vectors.f32')
OUT_AGENT = 'Ауқымнан тыс (бот жауап бермейді)'
def embed(texts):
    req = urllib.request.Request('http://localhost:11434/api/embed', data=json.dumps({'model': 'bge-m3', 'input': texts}).encode(),
                                 headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())['embeddings']
# хаттама метадеректері (атауы, жасы, жынысы) — агенттердің index.csv файлдарынан
pmeta = {}
for f in glob.glob(os.path.join(AG, '[0-9][0-9] *', 'index.csv')):
    for r in csv.DictReader(open(f, encoding='utf-8-sig')):
        if r['Рөлі'] == 'негізгі':
            pmeta[r['protocol_id']] = {'title': r['Хаттама'], 'age': r['Жас тобы'], 'sex': r['Жыныс']}
sub = {}
for f in glob.glob(os.path.join(AG, '*', 'subagents', '*', 'index.csv')):
    s = os.path.basename(os.path.dirname(f))
    for r in csv.DictReader(open(f, encoding='utf-8-sig')):
        if r['Рөлі'] == 'негізгі': sub[r['protocol_id']] = s
chunks = []
for l in open(os.path.join(AG, 'all_chunks_with_agents.jsonl'), encoding='utf-8'):
    k = json.loads(l)
    if k['agent'] == OUT_AGENT or k['section_type'] == 'references': continue
    pid = k['protocol_id'].rsplit('_', 1)[1]; m = pmeta.get(pid, {})
    chunks.append({'chunk_id': k['chunk_id'], 'pid': pid, 'title': m.get('title', ''), 'age': m.get('age', ''), 'sex': m.get('sex', ''),
                   'agent': k['agent'], 'agents': k['agents'], 'subagent': sub.get(pid, ''), 'section_type': k['section_type'],
                   'section_title': k['section_title'], 'text': k['text']})
done = set()
if os.path.exists(META):
    n_meta = sum(1 for _ in open(META, encoding='utf-8')); n_vec = os.path.getsize(VEC) // (4 * 1024) if os.path.exists(VEC) else 0
    if n_meta != n_vec:  # үзілген жазбаны түзету
        n = min(n_meta, n_vec); lines = open(META, encoding='utf-8').readlines()[:n]
        open(META, 'w', encoding='utf-8').writelines(lines)
        with open(VEC, 'r+b') as fh: fh.truncate(n * 4 * 1024)
    done = {json.loads(l)['chunk_id'] for l in open(META, encoding='utf-8')}
todo = [c for c in chunks if c['chunk_id'] not in done]
print(f'Барлығы {len(chunks)} үзінді, жасалғаны {len(done)}, қалғаны {len(todo)}')
t0 = time.time(); n0 = 0
with open(META, 'a', encoding='utf-8') as fm, open(VEC, 'ab') as fv:
    for i in range(0, len(todo), 16):
        b = todo[i:i + 16]
        vecs = embed([f"{c['title']} | {c['section_title']}\n{c['text']}" for c in b])
        for c, v in zip(b, vecs):
            array.array('f', v).tofile(fv); fm.write(json.dumps(c, ensure_ascii=False) + '\n')
        fv.flush(); fm.flush(); n0 += len(b)
        el = time.time() - t0; left = el / n0 * (len(todo) - n0)
        print(f'  {n0}/{len(todo)}  өтті {el/60:.0f} мин, қалды ~{left/60:.0f} мин', flush=True)
print('Дайын.')
