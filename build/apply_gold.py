# Қолмен жазылған карталарды (gold/*.py) question_cards.jsonl, home_care_kk.json, home_care_ru.json файлдарына қосады.
# Реті: python build_question_cards_terms.py  ->  python apply_gold.py
from _env import DATA, PROTOCOLS, AGENTS
import json, os, glob
HERE = os.path.dirname(os.path.abspath(__file__))
rows = {r['protocol_id']: r for r in json.load(open(os.path.join(DATA, 'disease_map.json'), encoding='utf-8'))}
cp = os.path.join(DATA, 'question_cards.jsonl')
cards = {c['protocol_id']: c for c in map(json.loads, open(cp, encoding='utf-8'))} if os.path.exists(cp) else {}
hk_p, hr_p = os.path.join(DATA, 'home_care_kk.json'), os.path.join(DATA, 'home_care_ru.json')
hk = {}   # тек gold/*.py ішіндегі кеңестер: ескі файлдан қалдық қалмайды
hr = {}
n = 0
for f in sorted(glob.glob(os.path.join(HERE, 'gold', '*.py'))):
    ns = {}; exec(open(f, encoding='utf-8').read(), ns)
    for g in ns['GOLD']:
        for pid in g['pids']:
            if pid not in rows: print('  ! жоқ хаттама:', pid, os.path.basename(f)); continue
            cards[pid] = {'protocol_id': pid, 'disease': rows[pid]['disease'], 'red_flags': g['red_flags'], 'clarify': g['clarify'],
                          'if_no_red_flags': g['if_no_red_flags'], 'triggers': sorted(g.get('triggers', [])), 'rule_out': bool(g.get('rule_out')), 'only_if_acute': bool(g.get('only_if_acute')), 'home_general': bool(g.get('home_general')), 'while_103_kk': g.get('while_103_kk', []), 'while_103_ru': g.get('while_103_ru', []), 'review_status': 'written_by_claude_requires_clinician_review'}
            h_ = (g.get('home_by_pid') or {}).get(pid)      # кеңес тек өз хаттамасынан
            if h_: hk[pid], hr[pid] = h_
            else:
                if g.get('home_kk'): hk[pid] = g['home_kk']
                if g.get('home_ru'): hr[pid] = g['home_ru']
            n += 1
# хаттамаға қосылатын белгілер (хаттаманың өз мәтінінде бар, бірақ парсер таппаған) -> disease_map.json
dm_p = os.path.join(DATA, 'disease_map.json'); dm = json.load(open(dm_p, encoding='utf-8')); byid = {r['protocol_id']: r for r in dm}; added = 0
for f in sorted(glob.glob(os.path.join(HERE, 'gold', '*.py'))):
    ns = {}; exec(open(f, encoding='utf-8').read(), ns)
    for g in ns['GOLD']:
        for pid in g['pids']:
            for t, w in (g.get('add_terms') or {}).items():
                r = byid.get(pid)
                if r is not None and r.setdefault('term_weights', {}).get(t, 0) < w:
                    r['term_weights'][t] = w; r.setdefault('terms_added_by_gold', []).append(t); added += 1
json.dump(dm, open(dm_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('Хаттамаларға қосылған белгі:', added)
with open(cp, 'w', encoding='utf-8') as f:
    for c in cards.values(): f.write(json.dumps(c, ensure_ascii=False) + '\n')
json.dump(hk, open(hk_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(hr, open(hr_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'Қолмен жазылған карта қосылды: {n} хаттама. Барлық карта: {len(cards)}')
