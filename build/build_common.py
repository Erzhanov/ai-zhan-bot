# common.py кестесін disease_map.json ішіне қосады (hallmarks) және атауынан көрініп тұрған жынысты түзетеді.
import json, os, re
from _env import DATA
from common import COMMON, MALE_TITLE, FEMALE_TITLE
p = os.path.join(DATA, 'disease_map.json'); rows = json.load(open(p, encoding='utf-8')); byid = {r['protocol_id']: r for r in rows}
terms = {t['id'] for t in json.load(open(os.path.join(DATA, 'terms.json'), encoding='utf-8'))}
for r in rows: r.pop('hallmarks', None)
for name, pids, hw in COMMON:
    bad = set(hw) - terms
    assert not bad, (name, 'белгісіз термин', bad)
    for pid in pids:
        assert pid in byid, (name, 'хаттама жоқ', pid)
        cur = byid[pid].setdefault('hallmarks', {})
        for t, w in hw.items(): cur[t] = max(w, cur.get(t, 0))
fixed = 0
for r in rows:
    if r['sex'] != 'Екеуі' or re.search(r'(?i)новорожд|плода и', r['disease']): continue
    new = 'Ер' if re.search(MALE_TITLE, r['disease']) else 'Әйел' if re.search(FEMALE_TITLE, r['disease']) else None
    if new: r['sex'] = new; fixed += 1
json.dump(rows, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('Тән белгісі бар хаттама:', sum('hallmarks' in r for r in rows), '| жынысы түзетілді:', fixed)
