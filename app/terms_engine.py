# Шаг 3: агент терминов + движок баллов + уточняющие вопросы (работает без LLM; Gemma — опционально)
import json, os, re, math
from paths import DATA
TERMS = {t['id']: t for t in json.load(open(os.path.join(DATA, 'terms.json'), encoding='utf-8'))}
for t in TERMS.values(): t['_re'] = re.compile(t['pattern'], re.I)
DMAP = [dict(r, term_weights=r.get('term_weights') or {}) for r in json.load(open(os.path.join(DATA, 'disease_map.json'), encoding='utf-8')) if r.get('term_weights') or r.get('hallmarks')]
OUT_AGENT = 'Ауқымнан тыс (бот жауап бермейді)'
RARE_RE = re.compile(r'(?i)врожденн|аномал|порок|экстрофи|атрези|дисплази|наследств|орфан|синдром [А-ЯЁ]|болезнь [А-ЯЁ]|новорожд|недоношен')

def ancestors(tid):
    out = []; b = TERMS[tid]['broader']
    while b: out.append(b); b = TERMS[b]['broader']
    return out
CHILDREN = {}
for tid in TERMS:
    for a in ancestors(tid): CHILDREN.setdefault(a, set()).add(tid)

STOP = {'у','меня','в','на','и','с','по','уже','всё','все','как','когда','после','при','не','нет','бар','жоқ','мен','менің','және','өте','тұр','жатыр','ма','ме','бе','па','пе','что','это','или','бір','екі','уш','күн','день','дня','дней'}
def _words(s): return re.findall(r'[a-zа-яёәғқңөұүһі]+', s.lower())
KZL = re.compile(r'[әғқңөұүһі]')
def _stem(w):
    if len(w) <= 4: return w
    return w[:max(4, len(w) - (2 if KZL.search(w) else 3))]
PHRASES = []  # (term_id, [stems])
for tid, t in TERMS.items():
    for ph in t['syn_ru'] + t['syn_kk']:
        ws = [_stem(w) for w in _words(ph) if w not in STOP and len(w) >= 2]
        if len(ws) == 1:                                  # бір сөздік синоним: дерлік толық сөз керек («күйік» ≠ «күйім»)
            w = [w for w in _words(ph) if w not in STOP and len(w) >= 2][0]
            ws = [w if len(w) <= 5 or KZL.search(w) else w[:-1] if len(w) <= 7 else w[:-2]]
        if ws: PHRASES.append((tid, ws))
from patient_words import WORDS   # науқас сөздерінің анық үлгілері (бұрынғы «бір түбірден болжау» жалған белгі беретін)
NEG = re.compile(r'(?i)(\bнет\b|\bне\b|\bбез\b|\bжоқ(?:пын|пыз|сыз|сың)?\b|\bемес(?:пін|піз)?\b|нормальн|в норме|қалыпты)')
NEG_INSIDE = {'retention', 'incontinence'}
# термин тек осы сөз клаузада болса ғана саналады (жалған сәйкестіктерден қорғаныс)
REQUIRE = {'frequency': re.compile(r'жиі|част|учащ|поллаки|императив'),
           'paroxysm_cough': re.compile(r'жөтел|кашл|коклюш'),
           'palpitations': re.compile(r'жүре|сердц|сердеч|сердцеб|пульс|ритм|перебо|тахикард|колот|дүрсіл|аритм|выпрыг|замира'),
           'hemoptysis': re.compile(r'қан|кров|гемопт'),
           'barking_cough': re.compile(r'лающ|соба|ит|үр'),
           'incontinence': re.compile(r'зәр|несеп|моч|энурез|дәрет|сиі|сие|сий')}
# --- көз туралы клауза: жалпы сөздер (қышу, ірің, қызару) көз белгілеріне айналады, жалған сәйкестіктер алынады
EYE_CTX = re.compile(r'(?<!\w)көз(?! алд)|глаз|(?<!\w)век(?:о|и|а|у|ах)(?!\w)|қабағ|қабақ|зрени|(?<!\w)көру|(?<!\w)вижу|видеть|теріскен|ячмен')
EYE_ALD = re.compile(r'көз алд\w*[^,.;]{0,25}(ұшқын|жарқыл|шіркей|перде|дақ)|перед глаз\w*[^,.;]{0,25}(мушк|вспыш|молни|искр|завес|пятн)')
EYE_MAP = [('eye_itch', r'қыши|чеш|зуд'), ('lacrimation', r'ірің|жасаур|жас ағ|жасы ағ|гно|слез|слёз|слипа|жабыс'),
           ('eyelid_swelling', r'ісін|ісіп|опух|отек|отёк|ячмен|теріскен'), ('foreign_body_eye', r'түсіп|түсті|кіріп кет|попал|соринк|стружк|құм|песок|песк|инородн'),
           ('eye_red', r'қызар|красн|покрасн'), ('eye_pain', r'ауыр|бол(?:ит|ь|ят)|ашып|ашыды|жжет|жжёт|режет|резь'),
           ('vision_loss', r'көру\w*[^,.;]{0,15}(?:нашар|төмен|бұзыл)|нашар көр|көрмей|бұлдыр|тұман|расплыв|плохо виж|хуже виж|хуже вид|зрение[^,.;]{0,15}(?:упал|ухудш|сниз|сел|пропал)|упало[^,.;]{0,10}зрен|пелен|мутн'),
           ('flashes', r'ұшқын|жарқыл|шіркей|мушк|вспыш|молни|искр|перде|завес'), ('eye_trauma', r'соғ|соқ|тиіп кет|тиді|удар|жарақат|порез|шанш|ткнул')]
EYE_MAP = [(t, re.compile(p)) for t, p in EYE_MAP]
EYE_DROP = {'itch', 'rash', 'seizures', 'memory', 'ear_discharge', 'retention', 'trauma', 'face_edema', 'edema', 'joint_swelling', 'pain', 'skin_redness', 'cyanosis', 'face_asym', 'consciousness', 'diarrhea', 'foreign_body_eye', 'eye_red'}
CHEM = re.compile(r'сілті|қышқыл|хлор|ізбес|(?<!\w)әк(?!\w)|хими|желім|қайнаған|щелоч|щёлоч|кислот|известь|белизн|кипят|клей|уксус|сірке')
LEG_CTX = re.compile(r'аяқ|аяғ|балтыр|(?<!\w)ног(?:и|у|ах|а|е)|икр|саусақ|пальц')
URINE_CTX = re.compile(r'кіші|зәр|несеп|моч|сиі|сие|сий')
CLAUSE = re.compile(r'[,.;!?\n]|\s(?:но|а|бірақ|алайда)\s')

def extract_terms(text):
    """Возвращает (present, absent): множества id терминов, найденных в тексте пациента."""
    present, absent = set(), set(); prev_eye = False
    for cl in CLAUSE.split(text.lower()):
        if not cl.strip(): continue
        ws = _words(cl); hits = set()
        for tid, stems in PHRASES:
            if len(stems) == 1 and len(stems[0]) <= 3:      # қысқа сөз (жар, сыпь) — тек толық сөз
                if stems[0] in ws: hits.add(tid)
                continue
            m = sum(any(w.startswith(s) or (len(w) >= 4 and s.startswith(w)) for w in ws) for s in stems)
            if m == len(stems): hits.add(tid)
        for tid, t in TERMS.items():
            if t['_re'].search(cl): hits.add(tid)
        own_neg = set()      # терістеу шағымның өз сөзінде: «не могу уснуть», «ұйықтай алмаймын», «месячных нет»
        for tid, rx in WORDS:
            m_ = rx.search(cl)
            if tid in TERMS and m_:
                hits.add(tid)
                if NEG.search(m_.group(0)) and not NEG.search(cl[:m_.start()] + ' ' + cl[m_.end():]): own_neg.add(tid)
        hits = {h for h in hits if h not in REQUIRE or REQUIRE[h].search(cl)}
        if 'seizures' in hits and LEG_CTX.search(cl): hits = (hits - {'seizures'}) | {'cramps'}      # «түнде аяғым құрысады» — ұстама емес
        if URINE_CTX.search(cl): hits.discard('constipation')
        if 'leg_edema' in hits and not re.search(r'буын|сустав|колен|тізе|тобық|лодыж', cl): hits.discard('joint_swelling')
        if 'palpitations' in hits and not re.search(r'айн|тошн|лоқсы', cl): hits.discard('nausea')      # «кіші дәретке бара алмай» — іш қату емес
        eye_ = bool(EYE_CTX.search(cl) or EYE_ALD.search(cl))
        if not eye_ and prev_eye and re.search(r'ірің|гно|жас ағ|слез|слёз|қыши|чеш|қызар|красн', cl) and not re.search(r'құла|(?<!\w)ух|тері|кож|дене|тел[оеа]|тамақ|горл|мұрын|нос|қол|аяқ|рук|ног', cl): eye_ = True   # «көзім қызарды, ірің ағады»
        prev_eye = eye_
        if eye_:
            hits = {h for h in hits if h not in EYE_DROP} | {t for t, r in EYE_MAP if r.search(cl)}
            if CHEM.search(cl): hits = (hits - {'foreign_body_eye', 'eye_trauma'}) | {'eye_burn'}
            hits = {h for h in hits if h in TERMS}
        anc = {a for h in hits for a in ancestors(h)}
        hits -= anc
        if NEG.search(cl):
            present.update(hits & (NEG_INSIDE | own_neg)); absent.update(hits - NEG_INSIDE - own_neg)   # «не могу помочиться» — терістеу терминнің өзінде
        else:
            present.update(hits)
    if URINE_CTX.search(text.lower()) and 'diarrhea' in present and not re.search(r'(?i)понос|диаре|іш өт|сұйық', text): present.discard('diarrhea')
    if 'itch' in present and present & {'vaginal_discharge', 'curd_discharge'}: present = (present - {'itch', 'night_itch'}) | {'genital_itch'}   # бөлінділермен бірге айтылған қышу
    absent -= present
    present -= {a for h in present for a in ancestors(h)}
    absent -= {a for h in present for a in ancestors(h)}
    return present, absent

def _profile_ok(r, prof):
    age = prof.get('age'); sex = (prof.get('sex') or '').lower()
    if r['agent'] == OUT_AGENT: return False
    if age is not None:
        if age < 18 and r['age_group'] == 'Ересек': return False
        if age >= 18 and r['age_group'] == 'Бала': return False
    if sex.startswith('ер') and r['sex'] == 'Әйел': return False
    if sex.startswith('әй') and r['sex'] == 'Ер': return False
    if not prof.get('pregnant') and re.search(r'(?i)HELLP|акушер|антенатал|беременн|родов|роды|родоразреш|послеродов|(?<!бес)плод', r['disease']): return False
    return True

ACUTE_RE = re.compile(r'(?i)резк|остр|внезапн|нестерпим|кинжал|кенеттен|қатты|шыдатпай')
def is_acute(text): return bool(ACUTE_RE.search(text or ''))
GENERIC_T = {'pain', 'weakness', 'fatigue', 'intoxication'}
def _match(t, tw, down, up):
    """Пациенттің термині t хаттаманың салмақтар кестесінде бар ма: өзі, нақтырақ түрі (down) немесе жалпы түрі (up)."""
    if t in tw: return tw[t]
    kids = [tw[c] for c in CHILDREN.get(t, ()) if c in tw]
    if kids: return down * max(kids)
    ancs = [tw[a] for a in ancestors(t) if a in tw]
    return up * ancs[0] if ancs else 0
def score_protocols(present, absent, prof=None, top=10, acute=False):
    """Екі балл қосылады: хаттама мәтінінен автоматты табылған белгілер және жиі ауруларға тән белгілер (build/common.py)."""
    prof = prof or {}; out = []
    if not present: return out
    spec = (present - GENERIC_T) or present
    for r in DMAP:
        if not _profile_ok(r, prof): continue
        tw = r['term_weights']; raw = 0.0; matched = 0; why = []
        for t in present:
            g = _match(t, tw, 0.5, 0.8)
            if g: raw += g; matched += 1; why.append(t)
        hw = r.get('hallmarks'); hs = 0.0; hm = 0
        if hw:
            for t in present:
                g = _match(t, hw, 0.35, 0.7)
                if g:
                    hs += g; hm += t in spec
                    if t not in why: why.append(t)
        if not matched and not hs: continue
        for t in absent:
            if t in tw: raw -= 0.25 * tw[t]
            if hw and t in hw: hs -= 0.5 * hw[t]
        s = raw * (0.4 + 0.6 * matched / len(present)) / (1 + 0.02 * sum(tw.values()))
        if RARE_RE.search(r['disease']): s *= 0.6
        s = 0.5 * s + max(hs, 0) * (0.4 + 0.6 * hm / len(spec)) if hw else 0.8 * s
        if acute and re.search(r'(?i)хроническ', r['disease']): s *= 0.6
        if prof.get('pregnant') and re.search(r'(?i)беременн|антенатал', r['disease']): s *= 1.6
        out.append((round(s, 3), raw + hs, r, why))
    out.sort(key=lambda x: -x[0])
    return out[:top]

def confident(ranked, present):
    if not ranked or len(present) < 2: return False
    s1, raw1 = ranked[0][0], ranked[0][1]
    s2 = ranked[1][0] if len(ranked) > 1 else 0
    return raw1 >= 5 and s1 >= 1.25 * s2

DF = {}
for _r in DMAP:
    for _t in _r['term_weights']: DF[_t] = DF.get(_t, 0) + 1
SIMILAR = [{'frequency', 'polyuria', 'nocturia'}, {'thirst', 'dry_mouth'}, {'weakness', 'fatigue', 'muscle_weakness'}, {'nausea', 'vomiting'}, {'cough', 'dry_cough', 'wet_cough'}]
ASK_SKIP = {'pain', 'weakness', 'fatigue', 'appetite_loss', 'sleep', 'low_mood', 'irritability', 'anxiety', 'body_aches', 'intoxication'}
def next_question(ranked, known, lang='ru', k=8):
    """Вопрос о симптоме, типичном для самой вероятной системы органов (агента) и редком у остальных лидеров."""
    cands = ranked[:k]
    if not cands: return None
    known = set(known); blocked = known | {a for t in known for a in ancestors(t)} | {c for t in known for c in CHILDREN.get(t, ())}
    blocked |= {x for g in SIMILAR if g & known for x in g}
    v = agent_vote(cands, k); lead = next(iter(v)) if v else None
    best = None
    for t in {t for c in cands for t in c[2]['term_weights']} - blocked:
        if t in ASK_SKIP or DF.get(t, 0) > 150: continue
        pos = sum(max(c[0], 0.01) * c[2]['term_weights'].get(t, 0) for c in cands if c[2]['agent'] == lead)
        neg = sum(max(c[0], 0.01) * c[2]['term_weights'].get(t, 0) for c in cands if c[2]['agent'] != lead)
        val = pos - 0.5 * neg + 0.3 * cands[0][2]['term_weights'].get(t, 0)
        if pos > 0 and (not best or val > best[0]): best = (val, t)
    if not best: return None
    t = TERMS[best[1]]; name = t['term_ru'].split(' (')[0]
    q = (f'Уточните, пожалуйста, есть ли у вас такой симптом: «{name}»? (да/нет)' if lang == 'ru'
         else f'Нақтылап айтыңызшы, сізде мына белгі бар ма: «{t["syn_kk"][0] if t["syn_kk"] else name}»? (иә/жоқ)')
    return {'term': t['id'], 'question': q}

def agent_vote(ranked, k=5, skip=()):
    """Взвешенное голосование агентов по k лучшим протоколам: {агент: доля}."""
    v = {}
    for sc, raw, r, why in ranked[:k]:
        if r['agent'] in skip: continue
        v[r['agent']] = v.get(r['agent'], 0) + max(sc, 0)
    tot = sum(v.values()) or 1
    return {a: x / tot for a, x in sorted(v.items(), key=lambda z: -z[1])}

LLM_PROMPT = """Ниже текст пациента и список медицинских терминов-кандидатов (id: термин).
Выбери ТОЛЬКО те, о которых пациент прямо говорит. Если пациент говорит, что симптома НЕТ, укажи его в absent.
Не добавляй терминов не из списка. Ответ строго JSON: {"present": ["id", ...], "absent": ["id", ...]}
Текст пациента: %s
Кандидаты:
%s"""
def llm_refine(text, chat_fn, extra_candidates=()):
    """Опционально: Gemma выбирает термины из кандидатов. chat_fn(prompt)->str. Ответ проверяется кодом."""
    p, a = extract_terms(text)
    cands = list(dict.fromkeys(list(p) + list(a) + list(extra_candidates)))[:30]
    if not cands: return p, a
    lst = '\n'.join(f'{c}: {TERMS[c]["term_ru"]}' for c in cands)
    try:
        m = re.search(r'\{.*\}', chat_fn(LLM_PROMPT % (text, lst)), re.S); j = json.loads(m.group(0))
        P = {x for x in j.get('present', []) if x in TERMS and x in cands}; A = {x for x in j.get('absent', []) if x in TERMS and x in cands}
        return (P or p), (A - P)
    except Exception:
        return p, a

if __name__ == '__main__':
    import sys
    prof = {'age': 35, 'sex': 'ер'}
    q = ' '.join(sys.argv[1:]) or 'көп су ішемін, жиі зәр шығарамын, арықтадым'
    p, a = extract_terms(q); r = score_protocols(p, a, prof)
    print('present:', p, 'absent:', a)
    for s, raw, row, why in r[:5]: print(f'{s:6.2f} {raw:5.1f}  {row["disease"]} [{",".join(row["icd10_main"])}]  ← {why}')
    print('уверен:', confident(r, p)); print(next_question(r, p | a, 'kk'))
