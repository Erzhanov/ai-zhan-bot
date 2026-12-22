# extra_protocols.json (қолмен енгізілген жаңа хаттамалардың фактілері) -> disease_map.json. build_disease_map.py-дан кейін.
from _env import DATA, PROTOCOLS, AGENTS
import json, os
H = os.path.dirname(os.path.abspath(__file__)); p = os.path.join(DATA, 'disease_map.json')
dm = json.load(open(p, encoding='utf-8')); ex = json.load(open(os.path.join(DATA, 'extra_protocols.json'), encoding='utf-8'))
ids = {x['protocol_id'] for x in ex}; dm = [r for r in dm if r['protocol_id'] not in ids] + ex
json.dump(dm, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Қосымша хаттама:', len(ex), '| барлығы:', len(dm))
