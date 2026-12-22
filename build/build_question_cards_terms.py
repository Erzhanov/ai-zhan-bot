# Сұрақ карталары v2: сөздіктен (terms.json), модельсіз. Барлық хаттама бірнеше секундта.
# 103 сұрақтары = экстренді госпитализация мәтінінен табылған терминдер (+ хаттаманың қауіпті терминдері)
# нақтылау    = хаттаманың ең салмақты, пациент жауап бере алатын терминдері
# Қолмен жазылған (written_by_*) карталар сақталады.
from _env import DATA, PROTOCOLS, AGENTS
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
T = {t['id']: t for t in json.load(open(os.path.join(DATA, 'terms.json'), encoding='utf-8'))}
for t in T.values(): t['_re'] = re.compile(t['pattern'], re.I)
URGENT = {'retrosternal_pain', 'suffocation', 'syncope', 'consciousness', 'seizures', 'hemoptysis', 'hematemesis', 'melena',
          'suicidal', 'face_asym', 'limb_weakness', 'speech', 'meningeal', 'dyspnea_rest', 'cyanosis', 'severe_headache',
          'oliguria', 'blood_stool', 'uterine_bleeding', 'hemorrhagic_rash'}
NOT_ASK = {'pain', 'intoxication', 'swelling_lump', 'trauma', 'deformity', 'skin_lesion', 'child_growth', 'infertility', 'substance', 'hallucinations'}
def q(t, L):
    if L == 'ru': return f"Есть ли у вас: «{t['syn_ru'][0] if t['syn_ru'] else t['term_ru']}»?"
    return f"Сізде мынадай белгі бар ма: «{t['syn_kk'][0]}»?" if t['syn_kk'] else None
def item(tid):
    t = T[tid]; kq = q(t, 'kk')
    if not kq: return None
    return {'term': tid, 'ru': q(t, 'ru'), 'kk': kq, 'sign_ru': t['term_ru'].split(' (')[0], 'sign_kk': t['syn_kk'][0]}
rows = json.load(open(os.path.join(DATA, 'disease_map.json'), encoding='utf-8'))
keep = {}
p = os.path.join(DATA, 'question_cards.jsonl')
if os.path.exists(p):
    for l in open(p, encoding='utf-8'):
        c = json.loads(l)
        pass   # қолмен жазылғандарды енді apply_gold.py қосады (gold/*.py)
out = []; n_rf = n_cl = empty = 0
for r in rows:
    if r['protocol_id'] in keep: out.append(keep[r['protocol_id']]); continue
    if r['agent'] == 'Ауқымнан тыс (бот жауап бермейді)': continue
    tw = r.get('term_weights', {})
    em = ' ; '.join(r['emergency_indications'])
    rf_ids = [tid for tid in T if tid in URGENT and T[tid]['_re'].search(em)]          # 103 — тек жалпы қауіпті белгілер
    rf_ids += [tid for tid in tw if tid in URGENT and tid not in rf_ids]
    rf_ids = [x for x in rf_ids if not any(a in rf_ids for a in [T[x]['broader']] if a)] or rf_ids
    cl_ids = [tid for tid, w in sorted(tw.items(), key=lambda z: -z[1]) if tid not in rf_ids and tid not in NOT_ASK and w >= 2]
    rf = [i for i in (item(x) for x in rf_ids) if i][:4]; cl = [i for i in (item(x) for x in cl_ids) if i][:3]
    if not rf and not cl: empty += 1; continue
    title = r['disease']
    when = '1-3 күн' if re.search(r'(?i)\bостр|инфекц|пневмон|у детей', title) else 'жоспарлы'
    out.append({'protocol_id': r['protocol_id'], 'disease': title, 'red_flags': rf, 'clarify': cl, 'if_no_red_flags': when,
                'review_status': 'auto_from_terms_requires_clinician_review'})
    n_rf += bool(rf); n_cl += bool(cl)
with open(p, 'w', encoding='utf-8') as f:
    for c in out: f.write(json.dumps(c, ensure_ascii=False) + '\n')
print(f'Карталар: {len(out)} (қолмен жазылған: {len(keep)}), 103 сұрағы бар: {n_rf}, нақтылау бар: {n_cl}, бос (жасалмады): {empty}')
