# Дәлдікті өлшеу (dialog.py-дың нақты жолы, Ollama өшік).
# python tests/measure.py       — барлық сан. Құлыпталған жинақтардан ТЕК жалпы сан шығады.
# python tests/measure.py dev   — түзету жинағының қателерін де көрсетеді
import _env, json, os, re, sys
import dialog as D
A = D.A; HERE = os.path.dirname(os.path.abspath(__file__))
def _down(*a, **k): raise OSError('тест')
A.post = _down
SCR = (D.EMG.SCREEN['kk'], D.EMG.SCREEN['ru']); SCREEN_YES = False      # әдетте жалпы қауіп сұрағына «жоқ» деп жауап беріледі: сан тек мәтінді танудан шығады
def play(q, prof, facts=()):
    """Бот қойған сұрақ науқастың шын белгісіне сай келсе — «иә», әйтпесе — «жоқ». -> (мерзім, хаттамалар, мәтін, сұрақтар)"""
    cap = {}; orig = D.collect_questions; asked = []
    def cq(t, *a, **k): cap['t'] = list(t); return orig(t, *a, **k)
    def ask(s):
        asked.append(s); kk = A.lang(s) == 'kk'
        if s in SCR: return ('иә' if kk else 'да') if SCREEN_YES else ('жоқ' if kk else 'нет')
        return ('иә' if kk else 'да') if any(re.search(f, s, re.I) for f in facts) else ('жоқ' if kk else 'нет')
    D.collect_questions = cq
    try: o = D.run(q, prof, ask)
    finally: D.collect_questions = orig
    if o.startswith(('🚨', '⚠ ШҰҒЫЛ БЕЛГІ', '⚠ ТРЕВОЖНЫЙ')): return '103', cap.get('t', [])[:3], o, asked
    m = re.search(r'\*\*(?:Мерзімі|Срок):\*\* (.+?) — ', o); w = m.group(1) if m else ''
    t = next((k for L in A.TIMING for k, v in A.TIMING[L].items() if v == w), None)
    if not t: t = 'бүгін' if re.search(r'(?i)бүгін|сегодня', o) else 'мерзімсіз'       # дайын мәтін: нәресте, маманға жіберу, «таба алмадым»
    m = re.search(r'\*\*(?:Дереккөздер|Источники):\*\* (.+)', o); src = [x.strip() for x in m.group(1).split(';')] if m else cap.get('t', [])[:3]
    return t, src[:3], o, asked
prof = lambda a, s, p: {'age': a, 'sex': s, 'pregnant': bool(p)}
pc = lambda a, b: f'{a}/{b} ({100 * a / max(b, 1):.0f}%)'
def emergency(mod, show=False):
    hit = []; false = []; tm = 0; by = {}
    for r in mod.EM:
        t, src, o, asked = play(r[0], prof(*r[1:4]), r[5]); ok = t == '103' or t in r[4]; hit.append(ok); tm += t in r[4]
        if len(r) > 6: c = by.setdefault(r[6], [0, 0]); c[0] += ok; c[1] += 1
        if show and not ok: print('  ӨТКІЗІП АЛДЫ', f'[{r[6]}]', r[0], '|', t, '|', src[:2], '|', sorted(A.TE.extract_terms(r[0])[0]), '| сұрақ', len(asked))
    for r in mod.OK:
        t, src, o, asked = play(r[0], prof(*r[1:4]), r[5]); false.append(t == '103'); tm += t in r[4]
        if show and t == '103': print('  БЕКЕР 103', r[0], '|', o[:90].replace('\n', ' '))
        elif show and t not in r[4]: print('  мерзім', r[0], '|', t, '| күтілді', sorted(r[4]))
    if show: print('  сынып бойынша:', {k: f'{a}/{b}' for k, (a, b) in by.items()})
    return {'шұғыл табылды': pc(sum(hit), len(hit)), 'бекер 103': pc(sum(false), len(false)), 'мерзім дұрыс': pc(tm, len(hit) + len(false))}
def screened(mod):
    global SCREEN_YES
    n = 0
    for r in mod.EM: SCREEN_YES = bool(mod.SCREEN[r[0]]); n += play(r[0], prof(*r[1:4]))[0] == '103'
    SCREEN_YES = False; return pc(n, len(mod.EM))
def lock57():
    from holdout import H; from lock57_timing import T
    a = b = t1 = tm = e = f = n = 0
    for (q, age, s, p, rx), T_ in zip(H, T):
        t, src, o, _ = play(q, prof(age, s, p)); n += 1; a += any(re.search(rx, x) for x in src); t1 += bool(src and re.search(rx, src[0]))
        tm += t in T_; b += t == T_[0]
        if '103' not in T_: e += 1; f += t == '103'
    return {'хаттама үштікте': pc(a, n), 'бірінші хаттама': pc(t1, n), 'мерзім дұрыс': pc(tm, n), 'мерзім негізгісімен бірдей': pc(b, n), 'бекер 103': pc(f, e)}
def obgyn(name, show=False):
    R = json.load(open(os.path.join(HERE, name), encoding='utf-8')); t3 = t1 = ag = em = none = 0
    for r in R:
        t, src, o, _ = play(r['q'], prof(r['age'], r['sex'], 0)); b = r['title'] in src; t3 += b; t1 += src[:1] == [r['title']]; em += t == '103'
        g = bool(src and src[0] in D.DM and D.DM[src[0]]['agent'] == r['agent']); ag += g; none += t == 'мерзімсіз'
        if show and not b and t != '103': print('  ', '~' if g else '✗', r['q'][:80], '|', r['title'][:45], '|', [x[:32] for x in src], sorted(A.TE.extract_terms(r['q'])[0]))
    return {'хаттама үштікте': pc(t3, len(R)), 'бірінші хаттама': pc(t1, len(R)), 'сала дұрыс': pc(ag, len(R)), '103-ке жіберілді': em, 'табылмады': none}
if __name__ == '__main__':
    import dev_emergency, dev2_emergency, dev3_emergency, lock_emergency, lock4_emergency as L4
    show = 'dev' in sys.argv
    print('ТҮЗЕТУ шұғыл   :', emergency(dev_emergency, show)); print('ТҮЗЕТУ шұғыл 2 :', emergency(dev2_emergency, show)); print('ТҮЗЕТУ шұғыл 3 :', emergency(dev3_emergency, show)); print('ТҮЗЕТУ акуш 58 :', obgyn('dev58_obgyn.json', 'obgyn' in sys.argv))
    print('ҚҰЛЫП  жаңа 4  :', emergency(L4)); print('   + жалпы қауіп сұрағына шын жауап берсе:', screened(L4))
    print('ҚҰЛЫП  шұғыл   :', emergency(lock_emergency)); print('ҚҰЛЫП  57 шағым:', lock57()); print('ҚҰЛЫП  акуш 66 :', obgyn('lock66_obgyn.json'))
