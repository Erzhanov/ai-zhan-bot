# Бот шағымға дұрыс хаттаманы таба ма (dialog.py-дың нақты жолы, Ollama өшік).
# python tests/eval_protocols.py          — даму жинағы (scenarios.json), қателерімен
# python tests/eval_protocols.py holdout  — бақылау жинағы: тек сан, қателерін қарамаңыз
import _env, json, os, re, sys
import dialog as D
def _down(*a, **k): raise OSError('тест')
D.A.post = _down
HERE = os.path.dirname(os.path.abspath(__file__))
def dev():
    S = json.load(open(os.path.join(HERE, 'scenarios.json'), encoding='utf-8'))
    for s in S['scenarios']:
        if 'protocol' in s['expect']:
            p = dict(S[s['p']]); p.update(s.get('profile_override', {})); yield s['q'], p, s['expect']['protocol']
def holdout():
    from holdout import H
    for q, a, s, p, rx in H: yield q, {'age': a, 'sex': s, 'pregnant': bool(p)}, rx
def measure(cases, show=False):
    n = t1 = t3 = none = em = 0; orig = D.collect_questions; cap = {}
    def cq(t, *a, **k): cap['t'] = list(t); return orig(t, *a, **k)
    D.collect_questions = cq
    try:
        for q, prof, rx in cases:
            cap.clear(); o = D.run(q, prof, lambda s: 'жоқ' if D.A.lang(q) == 'kk' else 'нет'); ts = cap.get('t', [])[:3]
            n += 1; a = bool(ts and re.search(rx, ts[0])); b = any(re.search(rx, t) for t in ts); t1 += a; t3 += b
            e = o.startswith(('🚨', '⚠ ШҰҒЫЛ БЕЛГІ', '⚠ ТРЕВОЖНЫЙ')) and not ts; em += e; none += 'таба алмадым' in o or 'не могу подобрать' in o
            if show and not a: print('  ', '~' if b else '✗', q[:60], prof.get('age'), '|', rx[:30], '|', ts, sorted(D.A.TE.extract_terms(q)[0]), '103' if e else '')
    finally: D.collect_questions = orig
    return {'барлығы': n, 'бірінші дұрыс': t1, 'үштікте дұрыс': t3, 'бірден 103': em, 'табылмады': none}
if __name__ == '__main__':
    h = 'holdout' in sys.argv; print(('Бақылау' if h else 'Даму') + ' жинағы:', measure(holdout() if h else dev(), show=not h or '--show' in sys.argv))
