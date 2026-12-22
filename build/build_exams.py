# exams.json: әр хаттаманың «Диагностика» бөлімінен негізгі зерттеулер. python build_exams.py
from _env import DATA, PROTOCOLS, AGENTS
import json, re, os, glob, collections
from exams_vocab import EXAMS, INVASIVE, FIX
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = PROTOCOLS
VOC = [(i, re.compile(p, re.I)) for i, p, *_ in EXAMS]
HEAD_MAIN = re.compile(r'(?i)(основн\w+|обязательн\w+)[^\n]{0,160}(обследовани|исследовани|мероприяти|диагностическ)[^\n]*|^\s*основные\s*:', re.M)
HEAD_LAB = re.compile(r'(?im)^\W*(\d[\d.) ]*)?(лабораторн\w+|инструментальн\w+)\s+(исследовани|обследовани|данн)[^\n]*')
STOP = re.compile(r'(?i)дополнительн\w+[^\n]{0,120}|показани\w+ для консультаци|консультаци\w+ (узк|специалист)|диагностическ\w+ алгоритм|стационарн\w+ уровн|экстренн\w+ госпитализац|дифференциальн\w+ диагноз|перечень (обследован|исследован)[^\n]{0,60}госпитализ')
NONEED = re.compile(r'(?i)(дополнительн\w+ методы исследовани\w+[^.\n]{0,60}не требу\w+|основн\w+ (лабораторн\w+ |инструментальн\w+ )?исследовани\w+\s*:\s*нет)')
OPT = re.compile(r'(?i)по показани|при подозрени|при необходимост|при наличи|в случа|для исключени|при осложн')
def blocks(t):
    out = []
    for H in (HEAD_MAIN, HEAD_LAB):
        for m in H.finditer(t):
            if re.search(r'(?i)стационарн|дополнительн|экстренн|скорой', m.group(0)): continue
            b = t[m.end():m.end() + 1800]; s = STOP.search(b)
            if re.search(r'(?i)амбулатор', m.group(0)) and s and 'стацион' in s.group(0).lower(): b = b[:s.start()]
            elif s: b = b[:s.start()]
            out.append(m.group(0)[-1:] + b)
        if out: return out, ('main' if H is HEAD_MAIN else 'lab')
    return [], None
res = {}
for f in glob.glob(os.path.join(SRC, '*.json')):
    d = json.load(open(f, encoding='utf-8')); pid = str(d['protocol_id'])
    t = '\n'.join(s.get('text', '') for s in d['sections'] if s.get('id', '').startswith('diagnos')) 
    if not t: continue
    bl, kind = blocks(t)
    found, opt = [], []
    for b in bl:
        for line in b.split('\n'):
            for i, r in VOC:
                m = r.search(line)
                if m and i not in found and i not in opt:
                    (opt if OPT.search(line[:m.end() + 60]) else found).append(i)
    opt = [i for i in opt if i not in found]
    if 'biochem' in found: found = [i for i in found if i != 'creatinine']
    res[pid] = {'title': d['title'], 'main': found, 'optional': opt, 'source_kind': kind, 'no_tests_needed': bool(NONEED.search(t)) and not found}
for pid, ex in FIX.items():
    res.setdefault(pid, {'title': '', 'optional': [], 'no_tests_needed': False}).update(main=ex, source_kind='manual')
json.dump(res, open(os.path.join(DATA, 'exams.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('Зерттеулері бар хаттамалар:', sum(bool(v['main']) for v in res.values()), '/', len(res), collections.Counter(v['source_kind'] for v in res.values()))
