# AI-ZHAN диалогы: хаттама карталары бойынша нақтылау сұрақтары + құрылымды жауап (мерзімі, неге, 103, дереккөздер).
# Іске қосу: python dialog.py    (алдымен: python build_question_cards_terms.py)
import json, os, re, time, functools
import aizhan as A
from paths import DATA
CARDS = {}
_cp = os.path.join(DATA, 'question_cards.jsonl')
if os.path.exists(_cp):
    for l in open(_cp, encoding='utf-8'):
        c = json.loads(l); CARDS[c['protocol_id']] = c
DM = {r['disease']: r for r in json.load(open(os.path.join(DATA, 'disease_map.json'), encoding='utf-8'))}
A.rewrite = functools.lru_cache(maxsize=64)(A.rewrite)
ORDER = {'жоспарлы': 0, '1-3 күн': 1, 'бүгін': 2}
TR_PROMPT = ('Переведи на простой казахский язык каждый пункт, сохранив смысл. Ничего не добавляй, не называй лекарства. '
             'Ответ — только пункты, каждый с новой строки, начиная с «- ».\n')
_hk = os.path.join(DATA, 'home_care_kk.json')
HOME_KK = json.load(open(_hk, encoding='utf-8')) if os.path.exists(_hk) else {}
_hr = os.path.join(DATA, 'home_care_ru.json')
HOME_RU = json.load(open(_hr, encoding='utf-8')) if os.path.exists(_hr) else {}
import exams_vocab as EV, glossary as GL, pregnancy as PR, emergency as EMG
_ep = os.path.join(DATA, 'exams.json')
EXAMS_DB = json.load(open(_ep, encoding='utf-8')) if os.path.exists(_ep) else {}
EXN = {i: (ru, kk, dru, dkk) for i, _, ru, kk, dru, dkk in EV.EXAMS}
_EX_RANK = {'cbc': 5, 'urine': 5, 'biochem': 6, 'glucose': 6, 'coag': 8, 'worms': 8, 'creatinine': 6}
def exams_for(titles, L, trauma=False, urinary=False, k=4):
    """Дәрігер тағайындауы мүмкін зерттеулер — хаттаманың «Диагностика» бөлімінен (exams.json). -> (жолдар, дереккөз, қажет емес пе)"""
    for t in titles:
        r = DM.get(t); e = EXAMS_DB.get(r['protocol_id']) if r else None
        if not e: continue
        ids = [i for i in e['main'] if i in EXN]
        if trauma: ids = [i for i in ids if i in ('xray_bone', 'ct', 'mri')]
        if ids:
            ids = sorted(ids, key=lambda i: (0 if urinary and i == 'urine' else _EX_RANK.get(i, 7 if i in EV.INVASIVE else 1), e['main'].index(i)))[:k]
            return [f"{EXN[i][1]} — {EXN[i][3]}" if L == 'kk' else f"{EXN[i][0]} — {EXN[i][2]}" for i in ids], t, False
        if e.get('no_tests_needed'): return [], t, True
    return [], None, False
_uc = os.path.join(DATA, 'catalog_updates.json')
SUPERSEDED = json.load(open(_uc, encoding='utf-8')).get('superseded_by', {}) if os.path.exists(_uc) else {}
def source_lines(titles, L):
    """Дереккөз атаулары және MedElement беттеріне қысқа сілтемелер."""
    names, out = [], []
    for t in titles:
        r = DM.get(t); pid = r['protocol_id'] if r else None; names.append(t)
        if pid: out.append(f"https://diseases.medelement.com/disease/{pid}" + ((' (жаңа редакциясы шыққан, дәрігерден нақтылаңыз)' if L == 'kk' else ' (вышла новая редакция, уточните у врача)') if pid in SUPERSEDED else ''))
    return ['  ' + ' · '.join(out)] if out else []
# Пациент өзі жазса — сұрақсыз бірден 103. Тек нақты тіркестер (жалпы түбірлер емес): жалған дабыл да зиянды.
_G = r'[^,.;!?]{0,%d}'
DIRECT = [(re.compile(p, re.I), kk, ru, w) for p, kk, ru, w in [
 (r'(жөтел|қақыр)\w*' + _G % 25 + r'(?<!\w)қан(?!\w*ша)|(?<!\w)қан\w*' + _G % 15 + r'(түкір|қақыр|жөтел)|(кашл|кашел|мокрот|харка)\w*' + _G % 25 + r'кров|кров\w*' + _G % 20 + r'(кашл|кашел|мокрот)|кровохарк', 'жөтелгенде қан шығуы', 'кровь при кашле', None),
 (r'(?<!\w)қан(?!ша)\w*' + _G % 10 + r'құс(?!тама)|құс\w*' + _G % 15 + r'(?<!\w)қан(?!ша)|(рвот|рвет|рвёт|вырвал)\w*' + _G % 15 + r'(кров|кофейн)', 'қан құсу', 'рвота с кровью', None),
 (r'қара (нәжіс|дәрет)|(нәжіс|дәрет)\w*' + _G % 12 + r'(қап-қара|(?<!\w)қара(?!\w))|ч[её]рн\w*' + _G % 12 + r'(стул|(?<!\w)кал(?!\w))|(?<!\w)(стул|кал)(?!\w)' + _G % 10 + r'ч[её]рн', 'қара нәжіс (ішкі қан кету белгісі)', 'чёрный стул (признак внутреннего кровотечения)', None),
 (r'(?<!\w)(құрысып|құрысты|құрысу|тырысып қал|судорог|судорож)', 'құрысу', 'судороги', None),
 (r'есінен тан|ес-түссіз|есін біл(мей|меді)|без сознания|не приходит в себя|потерял\w* сознание', 'есінен тану', 'потеря сознания', None),
 (r'(?<!\w)(беті|бетім|бет-|аузы|ауызы|езуі)\w*' + _G % 15 + r'қисай|(лиц|рот(?!о)|угол\w* рта)\w*' + _G % 15 + r'(перекос|опусти)|перекос\w*' + _G % 12 + r'(лиц|рот)', 'беттің қисаюы (инсульт белгісі)', 'перекос лица (признак инсульта)', None),
 (r'(?<!\w)(ерн|ерін|тілі)\w*' + _G % 12 + r'көгер|губ\w*' + _G % 10 + r'(посин|сине|синю)|(посинел|синие|синюшн)\w*' + _G % 10 + r'губ', 'еріннің көгеруі', 'посинение губ', None),
 (r'(кенет|бірден|күрт)\w*' + _G % 35 + r'(көрмей (қал|кет)|соқыр бол|көру\w* жоғал)|көзім?' + _G % 12 + r'(кенет|бірден)' + _G % 15 + r'көрмей|(внезапно|резко|вдруг)' + _G % 30 + r'(ослеп|перестал\w* видеть|пропал\w* зрени|упал\w* зрени|потерял\w* зрени|не виж)', 'көрудің кенет жоғалуы', 'внезапная потеря зрения', None),
]]
LEG_CRAMP = re.compile(r'аяқ|аяғ|балтыр|ног|икр|саусақ|пальц|қолым', re.I)
WASH_KK = 'Көзді дереу салқын ағын сумен кемінде 20 минут шайыңыз, қабақты ашық ұстаңыз.'
WASH_RU = 'Сразу промывайте глаз прохладной проточной водой не меньше 20 минут, веки держите открытыми.'
def direct_103(q, p_, L):
    """-> дайын 103 мәтіні немесе None"""
    if 'eye_burn' in p_:
        return (f"🚨 СРОЧНО: в глаз попало едкое или горячее вещество.\n{WASH_RU}\nОдновременно звоните 103 или сразу после промывания — к офтальмологу.\n\nИсточник (протокол МЗ РК): Термические и химические ожоги, ограниченные областью глаза" if L == 'ru' else
                f"🚨 ШҰҒЫЛ: көзге күйдіретін немесе ыстық зат тиген.\n{WASH_KK}\nСонымен қатар 103-ке қоңырау шалыңыз немесе шайған соң бірден офтальмологқа барыңыз.\n\nДереккөз (ҚР ДСМ хаттамасы): Термические и химические ожоги, ограниченные областью глаза")
    for cl in A.TE.CLAUSE.split(q.lower()) if A.TE else [q.lower()]:
        if not cl or A.TE.NEG.search(re.sub(r'не приходит|не виж\w*|без сознания', '', cl)): continue
        for r, kk, ru, _ in DIRECT:
            if 'нәжіс' in kk and 'dark_ok' in EMG.concepts(q): continue      # темір препараты, көмір, қызылша нәжісті қарайтады
            if r.search(cl) and not (kk == 'құрысу' and LEG_CRAMP.search(cl)):
                return (f"🚨 СРОЧНО: {ru}. Немедленно звоните 103 (скорая помощь) или 112." if L == 'ru' else f"🚨 ШҰҒЫЛ: {kk}. Дереу 103 (жедел жәрдем) немесе 112 нөміріне хабарласыңыз.")
    return None
def route(q, prof, L):
    """A.answer(route_only) — Ollama өшік болса, тек терминдермен жұмыс істейді."""
    try: return A.answer(q, prof, route_only=True)
    except OSError:
        return {'mode': 'answer', 'agent': None, 'sources': [], 'offline': True, 'doctor': 'к врачу общей практики' if L == 'ru' else 'жалпы практика дәрігеріне (ЖПД)'}
def llm_answer(q, prof, L):
    try: return A.answer(q, prof)['text']
    except OSError:
        return ('Сейчас не могу подобрать протокол для этой жалобы. Обратитесь к врачу общей практики; если станет хуже — звоните 103.' if L == 'ru' else
                'Қазір бұл шағымға хаттама таба алмадым. Жалпы практика дәрігеріне қаралыңыз; жағдайыңыз нашарласа — 103-ке қоңырау шалыңыз.')
def gp_answer(q, L, known=True, unclear=False):
    """Сай хаттама жоқ: болжам жасалмайды, жалпы практика дәрігеріне жіберіледі. Мерзімді ереже береді."""
    if not known and len(q.split()) < 2:                                      # бір түсініксіз сөз: шағым деп санамаймыз
        return ('Не понял жалобу. Напишите подробнее: что беспокоит, где и сколько дней. Если вам очень плохо — звоните 103.' if L == 'ru' else
                'Шағымыңызды түсінбедім. Толығырақ жазыңызшы: не мазалайды, қай жеріңіз, неше күн болды. Жағдайыңыз өте нашар болса — 103-ке қоңырау шалыңыз.')
    w = A.TIMING[L][A.floor_timing(q, 'бүгін' if unclear else '1-3 күн', None, [])]   # қауіпті белгі анықталмаса — бүгін
    return (f'Для этой жалобы подходящий протокол не найден, поэтому я не буду гадать.\n**Срок:** {w} — обратитесь к врачу общей практики.\nЕсли станет резко хуже, трудно дышать или вы потеряете сознание — звоните 103.' if L == 'ru' else
            f'Бұл шағымға сай хаттама таба алмадым, сондықтан болжам айтпаймын.\n**Мерзімі:** {w} — жалпы практика дәрігеріне қаралыңыз.\nЖағдайыңыз күрт нашарласа, тыныс алу қиындаса немесе есіңізден тансаңыз — 103-ке қоңырау шалыңыз.')
def home_care(titles, L, k=4):
    """Хаттаманың дәрісіз ем бөлімінен кеңестер. Қазақшасы — тек қолмен тексерілген аударма, болмаса хаттаманың түпнұсқа мәтіні."""
    items, src, is_orig = [], [], False
    for t in titles:
        r = DM.get(t); pid = r['protocol_id'] if r else None
        cur = (HOME_KK if L == 'kk' else HOME_RU).get(pid)
        if not cur: continue   # тек қолмен жазылған кеңес: хаттамадан автоматты үзілген жол қауіпті болуы мүмкін
        kk = cur
        lst = cur
        for x in lst:
            if len(items) < k and x not in items:
                items.append(x); is_orig = is_orig or (L == 'kk' and not kk)
                if t not in src: src.append(t)
    return items, src, is_orig

def _st(t): return {w[:5] for w in re.findall(r'[а-яёәғқңөұүһі]{4,}', t.lower())}
CHILD_T = {'child_feeding', 'child_growth', 'child_cry', 'fontanelle'}
FEMALE_T = {'menstrual', 'vaginal_discharge', 'genital_itch', 'uterine_bleeding', 'dyspareunia', 'breast', 'infertility'}
MALE_T = {'erectile', 'scrotal'}
def _fits(it, prof):
    t = it.get('term'); age = prof.get('age'); sex = (prof.get('sex') or '')
    if t in CHILD_T and age is not None and age >= 18: return False
    if t in FEMALE_T and sex.startswith('ер'): return False
    if t in MALE_T and sex.startswith('әй'): return False
    if it.get('only_sex') and sex and not sex.startswith(it['only_sex'][:2]): return False
    return True
def collect_questions(titles, prof=None, max_rf=5, max_cl=3, known=(), acute=False):
    rf, cl = [], []; prof = prof or {}; known = set(known)
    def _ok(t):
        c = CARDS.get(DM[t]['protocol_id'], {}) if t in DM else {}
        if c.get('only_if_acute') and not acute: return False
        return c.get('review_status', '').startswith('written_by') and (not c.get('triggers') or bool(known & set(c['triggers'])))
    gold = [t for t in titles if _ok(t)]
    if gold and gold[0] == titles[0]: titles = gold          # ең сай хаттамаға қолмен жазылған карта бар болса — сұрақтар тек солардан
    for t in titles:
        r = DM.get(t); c = CARDS.get(r['protocol_id']) if r else None
        if not c: continue
        for key, lst in (('red_flags', rf), ('clarify', cl)):
            for it in c[key]:
                if not _fits(it, prof): continue
                if it.get('term') in known:
                    if key == 'red_flags': lst.insert(0, dict(it, src=t, auto_yes=True))   # қауіпті белгіні пациент өзі айтты
                    elif it.get('if_yes'): lst.append(dict(it, src=t, auto_yes=True))   # пациент өзі айтқан — қайта сұрамаймыз, «иә» деп есептейміз
                    continue
                s = _st(it['sign_ru'])
                if any(len(s & _st(x['sign_ru'])) / max(1, len(s | _st(x['sign_ru']))) >= 0.5 for x in rf + cl): continue
                lst.append(dict(it, src=t))
    return rf[:max_rf], cl[:max_cl]

KK_DX = re.compile(r'(?i)\bісі[кг]|обыр|қатерлі|\bрак|онколог')
REASON_PROMPT = {
 'kk': """Сен медициналық анықтамалық көмекшісің, дәрігер емессің. Тек төмендегі ХАТТАМА ҮЗІНДІЛЕРІНЕ сүйен.
Пациенттің шағымы мен сұрақтарға жауаптары берілген. Шешілген мерзім: {timing}.
2–3 қысқа тармақ жаз (әрқайсысы «- » белгісінен басталсын): неге осы мерзім және неге дәрігерге көрсету керек.
Әр тармақта қай хаттамаға сүйенгеніңді «хаттама атауы» түрінде көрсет. Пациентте қандай ауру бар деп ЖАЗБА, дәрі атама.
Тек ҚАЗАҚ тілінде жаз.""",
 'ru': """Ты медицинский справочный помощник, не врач. Опирайся только на ФРАГМЕНТЫ ПРОТОКОЛОВ ниже.
Даны жалоба пациента и ответы на вопросы. Решённый срок: {timing}.
Напиши 2–3 коротких пункта (каждый начинается с «- »): почему такой срок и зачем показаться врачу.
В каждом пункте укажи, на какой протокол опираешься, в виде «название протокола». НЕ утверждай, что у пациента есть болезнь, не называй лекарства.
Пиши только по-русски."""}

def reasons(q, prof, qa, titles, timing, L):
    ctx = []
    for t in titles:
        r = DM.get(t)
        if r: ctx.append(f"«{t}»\nЖалобы: {'; '.join(r['symptoms'])[:700]}\nЭкстренная госпитализация: {'; '.join(r['emergency_indications'])[:300] or '—'}")
    qa_txt = '\n'.join(f"- {x['q']} → {x['a']}" for x in qa) or '—'
    user = f"ХАТТАМА ҮЗІНДІЛЕРІ:\n" + '\n\n'.join(ctx) + f"\n\nПАЦИЕНТ ({prof.get('age') or '?'} жас): {q}\nСҰРАҚТАР МЕН ЖАУАПТАР:\n{qa_txt}"
    r = A.post('/api/chat', {'model': A.MODEL, 'stream': False, 'think': False, 'options': {'temperature': 0.2},
                             'messages': [{'role': 'system', 'content': REASON_PROMPT[L].format(timing=A.TIMING[L][timing])},
                                          {'role': 'user', 'content': user}]})
    txt = r['message']['content']
    lines = [l.strip() for l in txt.split('\n') if l.strip().startswith(('-', '•', '*'))][:3]
    check = '\n'.join(lines)
    for t in titles: check = check.replace(t, '')            # хаттама атауларын атауға рұқсат
    check = re.sub(r'«[^»]{3,120}»', '', check)
    bad = A.DX_RE.search(check) or A.DRUG_RE.search(check) or KK_DX.search(check) or '103' in check or '112' in check
    if bad or (L == 'kk' and not A.KZ_LETTERS.search(check)) or (L == 'ru' and A.KZ_LETTERS.search(check)):
        return [], (bad.group(0) if hasattr(bad, 'group') else 'тіл/103')
    return ['- ' + l.lstrip('-•* ').strip() for l in lines], None

LONG_RE = re.compile(r'біртіндеп|көптен|бұрыннан|жылдан|жыл бойы|ай(?:дан|лап| бойы)|созылмалы|постепенно|давно|месяц|полгода|\bлет\b|\bгод|хроническ')
def reasons_code(qa, titles, ruled_out, live, timing, L, prof, new60=False):
    """«Неге» бөлімі — кодпен, жауаптар мен хаттама атауларынан. Диагноз жоқ, Gemma жоқ."""
    out = []; kk = L == 'kk'
    no = [x for x in qa if x['rf'] and x['a'] in ('жоқ', 'нет') and x['it']['src']]
    if no and len(no) == sum(1 for x in qa if x['rf'] and x['it']['src']):
        signs = ', '.join(x['it']['sign_kk' if kk else 'sign_ru'] for x in no[:4]); src = no[0]['it']['src']
        out.append(f"Қауіпті белгілер жоқ ({signs} — «{src}» хаттамасы бойынша), сондықтан жедел жәрдем қажет емес." if kk else
                   f"Тревожных признаков нет ({signs} — по протоколу «{src}»), поэтому скорая помощь не нужна.")
    if live:
        t = live[0]
        out.append(f"Шағымыңыз «{t}» хаттамасында сипатталған белгілерге сай келеді, сондықтан себебін анықтау үшін дәрігердің тексеруі керек." if kk else
                   f"Жалобы совпадают с признаками, описанными в протоколе «{t}», поэтому нужен осмотр врача, чтобы выяснить причину.")
    if new60 and timing != 'жоспарлы':
        out.append("60 жастан асқанда жаңадан пайда болған шағымды кешіктірмей тексерген жөн." if kk else
                   "После 60 лет новую жалобу лучше проверить без отлагательств.")
    return ['- ' + x for x in out[:3]]

TR = re.compile(r'(?i)травм|перелом|вывих|ушиб|растяж|повреждени')
ARM = re.compile(r'(?i)\bқол|рук|плеч|білег|иығ|иық|кист|саусақ|локт|шынтақ'); LEG = re.compile(r'(?i)\bаяқ|ног|тізе|колен|тобық|тобығ|лодыж|бедр|сан\b|табан|стоп')
ARM_P = re.compile(r'(?i)плеч|предплеч|кист|запяст|ключиц|фаланг|пястн'); LEG_P = re.compile(r'(?i)голен|бедр|лодыж|стоп|колен|надколен|пяточ|таран')
GOLD_BOOST, REL_MIN = 1.35, 0.5
def wide(p_):
    """Белгілер + олардың жалпы түрлері (аш қарынға ауыру -> асқазан ауыруы -> іш ауыруы)."""
    return set(p_) | {a for t in p_ for a in A.TE.ancestors(t)}
def is_gold(r, p_, q):
    """Қолмен жазылған карта осы шағымға арналған ба (іске қосылу шарты сай ма)."""
    c = CARDS.get(r['protocol_id'], {})
    if not c.get('review_status', '').startswith('written_by'): return False
    if c.get('only_if_acute') and not A.TE.is_acute(q): return False
    return bool(wide(p_) & (set(c.get('triggers') or []) or set(r.get('term_weights', {}))))
def select(q, prof, p_, a_, k=3):
    """-> (дереккөздер, сақтық). Дереккөздер — шағымға ең сай хаттамалар, ең сайы бірінші.
    Сақтық — рейтингте төменірек, бірақ сол шағымға қолмен жазылған картасы бар хаттамалар: олардан тек сұрақ алынады, қауіпті белгі өткізіп алынбасын."""
    rk = A.TE.score_protocols(p_, a_, prof, top=150, acute=A.TE.is_acute(q)); part = None
    if 'trauma' in p_:   # жарақат себебі айтылса — тек жарақат хаттамалары, қай мүше екені ескеріледі
        part = ARM_P if ARM.search(q) else LEG_P if LEG.search(q) else None
        rk = [x for x in rk if TR.search(x[2]['disease']) or 'trauma' in x[2].get('term_weights', {})] or rk
    preg = p_ & {'pregnancy', 'postpartum'}; ob = preg and (p_ & PR.RISK or not p_ - preg)
    is_ob = lambda r: r['agent'] == A.OB_AGENT or bool(re.search(r'(?i)беременн', r['disease']))
    w_ = lambda r: 1.0 if not preg or is_ob(r) == bool(ob) else 0.3      # шағым жүктілікке қатысты болса — акушерлік хаттамалар, болмаса — өз саласы бірінші
    sc = sorted(((x[0] * w_(x[2]) * (GOLD_BOOST if is_gold(x[2], p_, q) else 1.0) * (3.0 if part and part.search(x[2]['disease']) else 1.0), x[2]['disease']) for x in rk if x[2]['disease'] in DM), key=lambda x: -x[0])
    if not sc: return [], []
    rel = [t for s, t in sc[:k] if s >= REL_MIN * sc[0][0]]        # біріншісінен екі есе әлсіз хаттама көрсетілмейді
    if preg: rel = rel[:1] + [t for t in rel[1:] if wide(p_ - preg) & (set(DM[t].get('hallmarks', {})) | set(DM[t].get('term_weights', {})))]   # тек «жүкті» дегені үшін артық хаттама қосылмайды
    return rel, [t for s, t in sc[:12] if t not in rel and is_gold(DM[t], p_, q)][:3]
def run(q, prof, ask):
    """ask(text) -> жауап жолы. Нәтиже: соңғы мәтін."""
    L = A.lang(q)
    ex_ = GL.explain(q, L)
    if ex_: return ex_
    p_, a_ = A.TE.extract_terms(q) if A.TE else (set(), set())
    if 'melena' in p_ and 'dark_ok' in EMG.concepts(q): p_ = p_ - {'melena'}   # темір, көмір, қызылша нәжісті қарайтады
    if 'violence' in p_: return PR.violence(L)
    ctx = PR.context(q, prof, p_)
    if not ctx and (prof.get('sex') or '').startswith('әй'):
        d_ = PR.ectopic(q, p_, L)
        if d_: return d_
    if ctx:                                                                   # жүкті не жақында босанған: алдымен осы кезеңнің қауіпті белгілері
        d_ = PR.direct(q, ctx, p_, L)
        if d_: return d_
        p_ = p_ | {ctx}; prof = dict(prof, pregnant=True)
    e_ = EMG.check(q, prof, L, DM)                                            # шұғыл жағдай ұғымдары мен олардың қосындысы (emergency.py)
    if e_: return e_
    r0 = route(q, prof, L)
    if r0.get('text'): return r0['text']                                 # қызыл белгі / нәресте
    if not CARDS: return llm_answer(q, prof, L)
    if r0.get('mode') in ('urgent', 'refer'): return llm_answer(q, prof, L)
    titles = r0['sources']
    dr = direct_103(q, p_, L)
    if dr: return dr
    safety = []
    if p_:
        rel, safety = select(q, prof, p_, a_)
        if rel:
            titles = rel
            ag = DM[rel[0]]['agent']
            if 'trauma' in p_: ag = 'Жарақат, буын, күйік'
            if ag in A.CFG and A.CFG[ag]['mode'] == 'answer' and (not ((prof.get('age') or 30) < 18 and ag != A.PED) or 'trauma' in p_):
                r0['agent'] = ag; r0['doctor'] = A.CFG[ag]['doctor_ru' if L == 'ru' else 'doctor_kk']
    rf, cl = collect_questions(titles + safety, prof, known=wide(p_) if A.TE else p_, acute=A.TE.is_acute(q) if A.TE else False)
    if (not rf and not cl or not any(DM[t]['agent'] in ('Көз (офтальмология)',) for t in titles if t in DM)) and (prof.get('age') or 30) < 18 and p_ & {'eye_trauma', 'vision_loss', 'eye_pain', 'flashes', 'foreign_body_eye'}:
        return ('Такую жалобу у ребёнка нужно показать офтальмологу сегодня. Не трите глаз и не доставайте застрявший предмет сами. Если ребёнок внезапно перестал видеть, глаз ранен или в него попало едкое вещество — звоните 103.\n\n_Отдельного протокола для этой жалобы у детей в базе нет, поэтому это осторожный общий совет._' if L == 'ru' else
                'Баладағы мұндай шағымды бүгін офтальмологқа көрсету керек. Көзді уқаламаңыз, қадалып тұрған затты өзіңіз алмаңыз. Бала кенет көрмей қалса, көзі жараланса немесе күйдіретін зат тисе — 103-ке қоңырау шалыңыз.\n\n_Базада балалардағы бұл шағымға бөлек хаттама жоқ, сондықтан бұл — сақтыққа негізделген жалпы кеңес._')
    known_top = bool(p_ and titles and titles[0] in DM and wide(p_) & set(DM[titles[0]].get('hallmarks', {})))
    gp = not rf and not cl and not known_top; known_q = bool(p_ or EMG.concepts(q))
    if gp and not known_q and len(q.split()) < 2: return gp_answer(q, L, False)
    rf = [EMG.SCREEN] + rf                                                    # жалпы қауіп сұрағы әр шағымда бірінші
    qa = []
    for it in rf + cl:
        qt = it['kk'] if L == 'kk' else it['ru']
        if it.get('auto_yes'):
            yn = True
        elif it.get('age_lt') is not None and prof.get('age') is not None:   # жауабы профильде бар — сұрамаймыз
            yn = prof['age'] < it['age_lt']
        else:
            yn = A.yes_no(A.fix_layout(ask(qt)))
        if yn is None: yn = A.yes_no(A.fix_layout(ask('Түсінбедім. «Иә» немесе «жоқ» деп жауап беріңізші.' if L == 'kk' else 'Не понял. Ответьте, пожалуйста, «да» или «нет».')))
        qa.append({'q': qt, 'a': ('иә' if L == 'kk' else 'да') if yn else ('жоқ' if L == 'kk' else 'нет') if yn is False else '?', 'it': it, 'rf': it in rf})
        if yn and it in rf:
            sign = it['sign_kk'] if L == 'kk' else it['sign_ru']
            c_ = CARDS.get(DM[it['src']]['protocol_id'], {}) if it['src'] in DM else {}
            w = it.get('while_kk' if L == 'kk' else 'while_ru') or c_.get('while_103_kk' if L == 'kk' else 'while_103_ru') or []
            wtxt = (('\n\n**Жедел жәрдем келгенше (хаттама бойынша):**\n' if L == 'kk' else '\n\n**До приезда скорой (по протоколу):**\n') + '\n'.join('- ' + x for x in w)) if w else ''
            return ((f"🚨 ШҰҒЫЛ: {sign}. Дереу 103 (жедел жәрдем) немесе 112 нөміріне хабарласыңыз." if L == 'kk' else
                     f"🚨 СРОЧНО: {sign}. Немедленно звоните 103 (скорая помощь) или 112.") + wtxt
                    + ('' if not it['src'] else f"\n\nДереккөз (ҚР ДСМ хаттамасы): {it['src']}" if L == 'kk' else f"\n\nИсточник (протокол МЗ РК): {it['src']}"))
    if gp: return gp_answer(q, L, known_q, any(x['rf'] and x['a'] == '?' for x in qa))
    # мерзім: карталар + қауіпсіздік еденi
    # қауіпті белгілерінің бәріне «жоқ» деп жауап берілген хаттамалар мерзімге қатыспайды (бірақ дереккөз ретінде қалады)
    ruled_out = {t for t in titles if t in DM and DM[t]['protocol_id'] in CARDS and CARDS[DM[t]['protocol_id']]['red_flags']
                 and (CARDS[DM[t]['protocol_id']].get('rule_out') or not CARDS[DM[t]['protocol_id']].get('review_status', '').startswith('written_by'))
                 and all(x['a'] in ('жоқ', 'нет') for x in qa if x['rf'] and x['it']['src'] == t)
                 and any(x['rf'] and x['it']['src'] == t for x in qa)}
    live = [t for t in titles if t not in ruled_out]
    _pt = wide(p_) if A.TE else set()
    _ac = A.TE.is_acute(q) if A.TE else False
    _on = [t for t in live if t in DM and set(CARDS.get(DM[t]['protocol_id'], {}).get('triggers') or []) & _pt
           and (_ac or not CARDS.get(DM[t]['protocol_id'], {}).get('only_if_acute'))]
    if _on: live = _on + [t for t in live if t not in _on and not CARDS.get(DM[t]['protocol_id'], {}).get('review_status', '').startswith('written_by')][:0]   # тақырыбына сай карталар ғана мерзімді анықтайды
    timing = max((CARDS[DM[t]['protocol_id']]['if_no_red_flags'] for t in live if t in DM and DM[t]['protocol_id'] in CARDS), key=ORDER.get, default='1-3 күн')
    LOC_PAIN = {'abd_pain', 'epigastric_pain', 'ruq_pain', 'luq_pain', 'rlq_pain', 'lower_abd_pain', 'flank_pain', 'chest_pain', 'retrosternal_pain', 'heart_pain'}
    if A.TE and wide(p_) & LOC_PAIN and not any(x['rf'] for x in qa): timing = max(timing, '1-3 күн', key=ORDER.get)
    elif A.TE and wide(p_) & LOC_PAIN: timing = max(timing, '1-3 күн', key=ORDER.get)   # нақты орны бар ауырсыну
    old_c = LONG_RE.search(q.lower()) or any(x['a'] in ('иә', 'да') and 'давно' in x['it']['ru'] for x in qa)
    new60 = (prof.get('age') or 0) >= 60 and not old_c
    if new60 and timing == 'жоспарлы': timing = '1-3 күн'   # 60+ жас және жаңа шағым (көптен бері екенін өзі айтпаған)
    for x in qa:
        if x['a'] in ('иә', 'да') and x['it'].get('if_yes'): timing = max(timing, x['it']['if_yes'], key=ORDER.get)
    # қауіпті белгі жоқ болса — «Инфаркт», «ТЭЛА» сияқты шұғыл диагноз атаулары түсіндірмеде бірінші тұрмасын
    EMERG_T = re.compile(r'(?i)инфаркт|коронарн|тромбоэмбол|криз|перфорат|ущемл|внематоч|панкреатит|аппендицит|кровоизлиян|инсульт')
    live = sorted(live, key=lambda t: bool(EMERG_T.search(t))); titles = sorted(titles, key=lambda t: bool(EMERG_T.search(t)))
    unclear = [x for x in qa if x['rf'] and x['a'] == '?']                # қауіпті белгі нақтыланбады — «жоқ» деп санауға болмайды
    if unclear: timing = max(timing, 'бүгін', key=ORDER.get)
    rs, filt = reasons_code(qa, titles, ruled_out, live, timing, L, prof, new60), None
    if unclear:
        sg = ', '.join(('дем алу, сана, қан кету сияқты белгілер' if L == 'kk' else 'дыхание, сознание, кровотечение и другие') if x['it'].get('screen') else x['it']['sign_kk' if L == 'kk' else 'sign_ru'] for x in unclear)
        rs = [f"- Қауіпті белгі бар-жоғы анықталмады ({sg}), сондықтан бүгін қаралған дұрыс. Бұл белгі бар болса — бірден 103." if L == 'kk' else
              f"- Не удалось уточнить тревожный признак ({sg}), поэтому лучше обратиться сегодня. Если он есть — сразу 103."] + rs
    # 103 белгілері — карталардан
    signs = []
    for t in titles:
        c = CARDS.get(DM[t]['protocol_id']) if t in DM else None
        for it in (c['red_flags'] if c else []):
            s = it['sign_kk'] if L == 'kk' else it['sign_ru']
            ss = set(re.findall(r'\w{4}', s.lower()))
            if s not in signs and not any(len(ss & set(re.findall(r'\w{4}', x.lower()))) / max(1, len(ss)) >= 0.6 for x in signs): signs.append(s)
    if not signs: signs = ['жағдайыңыз күрт нашарласа, тыныс алу қиындаса немесе есіңізден тансаңыз'] if L == 'kk' else ['состояние резко ухудшилось, трудно дышать или вы теряли сознание']
    pt = wide(p_) if A.TE else set()
    hc_titles = [t for t in (live or titles) if t in DM and (not pt or pt & set(DM[t].get('term_weights', {})))]
    if pt & {'eye_trauma', 'foreign_body_eye'}: hc_titles = [t for t in hc_titles if DM[t]['protocol_id'] == '14392']   # жарақатта қабақ компресі сияқты кеңес берілмейді
    hc, hc_src, hc_orig = home_care(hc_titles, L)
    hc_gen = bool(hc_src) and all(CARDS.get(DM[t]['protocol_id'], {}).get('home_general') for t in hc_src)   # хаттамада жоқ, жалпы сақтық шарасы
    doc = r0['doctor']; when = A.TIMING[L][timing]
    exl, ex_src, ex_none = exams_for(live or titles, L, trauma='trauma' in pt, urinary=bool(pt & {'dysuria', 'frequency', 'hematuria', 'flank_pain'}))
    if exl: ex_out = [('**Дәрігер тағайындауы мүмкін тексерулер:**' if L == 'kk' else '**Что может назначить врач:**')] + [f'- {x}' for x in exl] + [(f"_Дереккөз: {ex_src}. Қайсысы керегін дәрігер шешеді._" if L == 'kk' else f"_Источник: {ex_src}. Что именно нужно, решает врач._")]
    elif ex_none: ex_out = [f"**Тексерулер:** «{ex_src}» хаттамасы бойынша көбіне қосымша талдау керек емес, дәрігердің қарауы жеткілікті." if L == 'kk' else f"**Обследования:** по протоколу «{ex_src}» дополнительные анализы обычно не нужны, достаточно осмотра врача."]
    else: ex_out = []
    links = source_lines(titles, L)
    if L == 'kk':
        out = [f"**Қорытынды (ҚР ДСМ хаттамалары бойынша)**", f"**Мерзімі:** {when} — {doc}."]
        if rs: out += ['**Неге:**'] + rs
        if hc and hc_gen: out += ['**Дәрігерге барғанша (жалпы сақтық шарасы):**'] + [f'- {x}' for x in hc]
        elif hc: out += [f"**Дәрігерге барғанша үйде (хаттама бойынша, дәрісіз){' — хаттаманың түпнұсқа мәтіні' if hc_orig else ''}:**"] + [f'- {x}' for x in hc] + [f"_Дереккөз: {'; '.join(hc_src)}. Дәріні тек дәрігер тағайындайды._"]
        out += ex_out
        if signs: out += ['**🚨 Дереу 103-ке қоңырау шалыңыз, егер:**'] + [f'- {s}' for s in signs[:6]]
        out += [f"**Дереккөздер:** {'; '.join(titles)}"] + links + ['_Бұл ақпараттық көмекші, дәрігердің кеңесі емес._']
    else:
        out = [f"**Итог (по клиническим протоколам МЗ РК)**", f"**Срок:** {when} — обратитесь {doc}."]
        if rs: out += ['**Почему:**'] + rs
        if hc and hc_gen: out += ['**До визита к врачу (общие меры предосторожности):**'] + [f'- {x}' for x in hc]
        elif hc: out += ['**До визита к врачу дома (по протоколу, без лекарств):**'] + [f'- {x}' for x in hc] + [f"_Источник: {'; '.join(hc_src)}. Лекарства назначает только врач._"]
        out += ex_out
        if signs: out += ['**🚨 Срочно звоните 103, если:**'] + [f'- {s}' for s in signs[:6]]
        out += [f"**Источники:** {'; '.join(titles)}"] + links + ['_Это справочный помощник, не консультация врача._']
    if filt: out.append(f'[сүзгі: {filt}]')
    return '\n'.join(out)

if __name__ == '__main__':
    print(f'AI-ZHAN диалогы. Сұрақ карталары: {len(CARDS)}. ЕСКЕРТУ: бұл тест, дәрігер кеңесі емес. Шығу: exit\n')
    if not CARDS: print('! question_cards.jsonl жоқ — алдымен: python build_question_cards_terms.py\n')
    A.load_index(); prof = A.ask_profile(); print()
    while True:
        try: q = input('Сіз: ').strip()
        except (EOFError, KeyboardInterrupt): break
        if not q or q.lower() in ('exit', 'шығу'): break
        t0 = time.time()
        print('\nAI-ZHAN:\n' + run(q, prof, lambda s: input('AI-ZHAN: ' + s + '\nСіз: ')), f'\n[{time.time() - t0:.0f} с]\n')
