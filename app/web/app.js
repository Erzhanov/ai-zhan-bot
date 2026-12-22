'use strict';
const T = {
  kk: {trial: 'Сынақ нұсқасы. Ол дәрігердің орнын баспайды, сұрақтар мен кеңестерді дәрігер әлі тексерген жоқ. Жағдай ауыр болса, күтпей 103-ке қоңырау шалыңыз.',
    whoTitle: 'Кім ауырып тұр?', whoHint: 'Балаңыз не жақыныңыз үшін сұрасаңыз, соның жасы мен жынысын жазыңыз.', age: 'Жасы', ageHint: 'Туған жылын жазуға да болады. 1 жасқа толмаған балаға 0 деп жазыңыз.',
    sex: 'Жынысы', female: 'Әйел', male: 'Ер', pregnant: 'Жүкті', next: 'Жалғастыру', ageErr: 'Жасын санмен жазыңыз, мысалы 34.', sexErr: 'Жынысын таңдаңыз.',
    emptyTitle: 'Не мазалайды?', emptyHint: 'Өз сөзіңізбен жазыңыз: қай жер, қашаннан бері, тағы не байқадыңыз. Мысалдар:', sayLabel: 'Шағым', ph: 'Мысалы: екі күннен бері тамағым ауырады', phBusy: 'Алдымен жоғарыдағы сұраққа жауап беріңіз',
    send: 'Жіберу', patient: (a, s) => `${a} жас, ${s === 'ер' ? 'ер' : 'әйел'}. Өзгерту`, infant: s => `1 жасқа толмаған, ${s === 'ер' ? 'ұл' : 'қыз'}. Өзгерту`,
    yes: 'Иә', no: 'Жоқ', dk: 'Білмеймін', wait: 'Хаттамаларды қарап жатырмын', waitLong: 'Модель жұмыс істеп жатыр, бұл бірнеше минутқа созылуы мүмкін', stop: 'Тоқтату',
    stopped: 'Тоқтатылды. Төменге жаңа шағым жаза аласыз.', error: 'Қате шықты. Бағдарлама терезесіндегі хабарды қараңыз да, шағымды қайта жіберіңіз. Жағдай ауыр болса, 103-ке қоңырау шалыңыз.',
    lost: 'Бағдарламамен байланыс үзілді. web.py жұмыс істеп тұрғанын тексеріп, бетті жаңартыңыз. Жағдай ауыр болса, 103-ке қоңырау шалыңыз.',
    scale: ['103, дереу', 'Бүгін', '1–3 күн', 'Жоспарлы'], call: '103-ке қоңырау шалу', sources: 'Дереккөздер: ҚР ДСМ хаттамалары', copy: 'Дәрігерге көрсету үшін көшіру', copied: 'Көшірілді', copyFail: 'Көшірілмеді, мәтінді белгілеп көшіріңіз',
    loading: 'База жүктеліп жатыр', loadErr: 'База жүктелмеді. Бағдарлама терезесіндегі хабарды қараңыз.', full: 'Жазғаныңыз осы компьютерден шықпайды.', off: 'Ollama қосылмаған: бот тек дайын карталармен жұмыс істейді. Жазғаныңыз осы компьютерден шықпайды.',
    ex: ['көзім қышиды', 'екі күннен бері белім ауырады', 'кіші дәретке барғанда ашып ауырады', 'ГЭРБ деген не?']},
  ru: {trial: 'Тестовая версия. Она не заменяет врача, вопросы и советы врач пока не проверял. Если состояние тяжёлое, не ждите, звоните 103.',
    whoTitle: 'Кто болеет?', whoHint: 'Если спрашиваете за ребёнка или близкого, укажите его возраст и пол.', age: 'Возраст', ageHint: 'Можно написать год рождения. Для ребёнка младше года напишите 0.',
    sex: 'Пол', female: 'Женский', male: 'Мужской', pregnant: 'Беременна', next: 'Продолжить', ageErr: 'Напишите возраст числом, например 34.', sexErr: 'Выберите пол.',
    emptyTitle: 'Что беспокоит?', emptyHint: 'Напишите своими словами: где, с какого времени, что ещё заметили. Примеры:', sayLabel: 'Жалоба', ph: 'Например: второй день болит горло', phBusy: 'Сначала ответьте на вопрос выше',
    send: 'Отправить', patient: (a, s) => `Возраст ${a}, пол ${s === 'ер' ? 'мужской' : 'женский'}. Изменить`, infant: s => `Младше года, ${s === 'ер' ? 'мальчик' : 'девочка'}. Изменить`,
    yes: 'Да', no: 'Нет', dk: 'Не знаю', wait: 'Смотрю протоколы', waitLong: 'Модель работает, это может занять несколько минут', stop: 'Остановить',
    stopped: 'Остановлено. Ниже можно написать новую жалобу.', error: 'Произошла ошибка. Посмотрите сообщение в окне программы и отправьте жалобу ещё раз. Если состояние тяжёлое, звоните 103.',
    lost: 'Связь с программой прервалась. Проверьте, что web.py запущен, и обновите страницу. Если состояние тяжёлое, звоните 103.',
    scale: ['103, срочно', 'Сегодня', '1–3 дня', 'Планово'], call: 'Позвонить 103', sources: 'Источники: протоколы МЗ РК', copy: 'Скопировать, чтобы показать врачу', copied: 'Скопировано', copyFail: 'Не скопировалось, выделите текст вручную',
    loading: 'База загружается', loadErr: 'База не загрузилась. Посмотрите сообщение в окне программы.', full: 'Написанное не покидает этот компьютер.', off: 'Ollama не запущена: бот работает только по готовым карточкам. Написанное не покидает этот компьютер.',
    ex: ['глаз красный и гноится', 'болит желудок натощак уже месяц', 'кашель и температура третий день', 'что такое гастроскопия']}
};
const LEVEL = {'103': 0, 'бүгін': 1, '1-3 күн': 2, 'жоспарлы': 3}, LC = ['l103', 'l0', 'l1', 'l2'];
const $ = s => document.querySelector(s);
let lang = 'kk', prof = null, job = null, status = null;
function el(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) k in e ? e[k] = v : e.setAttribute(k, v);
  e.append(...kids.filter(k => k !== null && k !== undefined)); return e;
}
// **қалың** мен сілтемелерді ғана түсінеді, HTML ретінде ештеңе қойылмайды
function rich(s) {
  return s.split(/(\*\*[^*]+\*\*|https?:\/\/[^\s)]+)/).filter(Boolean).map(p =>
    p.startsWith('**') ? el('b', {}, p.slice(2, -2)) : /^https?:/.test(p) ? el('a', {href: p, target: '_blank', rel: 'noopener noreferrer'}, p) : p);
}
async function api(path, body) {
  const r = await fetch(path, body ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {});
  const d = await r.json(); if (!r.ok) throw Object.assign(new Error(d.error), {code: d.error}); return d;
}
function paint() {
  const t = T[lang]; document.documentElement.lang = lang;
  document.querySelectorAll('[data-t]').forEach(e => { e.textContent = t[e.dataset.t]; });
  document.querySelectorAll('[data-lang]').forEach(b => b.setAttribute('aria-pressed', b.dataset.lang === lang));
  $('#ageErr').textContent = $('#sexErr').textContent = '';
  $('#patient').hidden = !prof || !$('#who').hidden; if (prof) $('#patient').textContent = +prof.age < 1 ? t.infant(prof.sex) : t.patient(prof.years, prof.sex);
  $('#examples').replaceChildren(...t.ex.map(x => el('li', {}, el('button', {type: 'button', onclick: () => start(x)}, x))));
  busy(); showStatus();
}
function busy() { $('#q').disabled = !!job; $('#say .go').disabled = !!job; $('#q').placeholder = job ? T[lang].phBusy : T[lang].ph; }
function showStatus() { const t = T[lang]; $('#state').textContent = !status ? '' : status.error ? t.loadErr : !status.ready ? t.loading : status.ollama ? t.full : t.off; }
async function poll() {
  try { status = await api('/api/status'); } catch { status = null; }
  showStatus(); setTimeout(poll, status && status.ready ? 20000 : 1500);
}
function years(raw) {
  const m = /^\s*(\d{1,4}(?:[.,]\d+)?)\s*$/.exec(raw); if (!m) return null;
  let a = parseFloat(m[1].replace(',', '.')); const y = new Date().getFullYear();
  if (a >= 1900 && a <= y) a = y - Math.floor(a);
  return a <= 120 ? a : null;
}
function pregRow() {
  const a = years($('#age').value), s = $('[name=sex]:checked'), show = s && s.value === 'әйел' && a !== null && a >= 14 && a <= 50;
  $('#pregRow').hidden = !show; if (!show) $('#preg').checked = false;
}
$('#who').addEventListener('input', e => { pregRow(); $(e.target.id === 'age' ? '#ageErr' : '#sexErr').textContent = ''; });
$('#who').addEventListener('submit', e => {
  e.preventDefault(); const t = T[lang], a = years($('#age').value), s = $('[name=sex]:checked');
  $('#ageErr').textContent = a === null ? t.ageErr : ''; $('#sexErr').textContent = s ? '' : t.sexErr;
  if (a === null) return $('#age').focus(); if (!s) return $('[name=sex]').focus();
  prof = {age: String(a), years: a, sex: s.value, pregnant: $('#preg').checked};
  $('#who').hidden = true; $('#say').hidden = false; $('#log').hidden = false; $('#empty').hidden = !!$('#log').children.length; paint(); $('#q').focus();
});
$('#patient').addEventListener('click', () => {
  if (job) stop(job); $('#who').hidden = false; $('#say').hidden = $('#empty').hidden = $('#log').hidden = true; paint(); $('#age').focus();
});
document.querySelectorAll('[data-lang]').forEach(b => b.addEventListener('click', () => { lang = b.dataset.lang; paint(); }));
$('#say').addEventListener('submit', e => { e.preventDefault(); const q = $('#q').value.trim(); if (q) start(q); });
$('#q').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); $('#say').requestSubmit(); } });
$('#q').addEventListener('input', () => { const q = $('#q'); q.style.height = 'auto'; q.style.height = q.scrollHeight + 2 + 'px'; });

async function start(q) {
  if (job) return;
  const box = el('article', {className: 'talk'}, el('h2', {className: 'said'}, q)), asked = el('ul', {className: 'asked', hidden: true}), now = el('div', {}, );
  now.setAttribute('aria-live', 'polite'); box.append(asked, now); $('#log').append(box); $('#empty').hidden = true;
  const j = job = {q, asked, now, box, qa: [], n: 0, seen: 0, lang, off: false}; busy(); $('#q').value = ''; $('#q').style.height = 'auto'; waiting(j); box.scrollIntoView();
  try { const r = await api('/api/start', {q, prof}); j.id = r.id; j.lang = r.lang; if (j.off) return api('/api/cancel', {id: j.id}); waiting(j); }
  catch { return end(j, T[lang].lost); }
  let fails = 0;
  while (!j.off) {
    let ev;
    try { ev = (await api(`/api/next?id=${j.id}&after=${j.seen}`)).events; fails = 0; }
    catch { if (++fails > 3) return end(j, T[j.lang].lost); await new Promise(r => setTimeout(r, 1000)); continue; }
    if (j.off) return;
    for (const e of ev) {
      j.seen++;
      if (e.type === 'ask') question(j, e);
      else if (e.type === 'done') { result(j, e); return end(j); }
      else if (e.type === 'cancelled') return end(j, T[j.lang].stopped);
      else return end(j, T[j.lang].error);
    }
  }
}
function end(j, msg) {
  clearInterval(j.tick); if (msg) j.now.replaceChildren(el('p', {}, msg));
  if (job === j) { job = null; busy(); }
}
function stop(j) { j.off = true; if (j.id) api('/api/cancel', {id: j.id}).catch(() => {}); end(j, T[j.lang].stopped); $('#q').focus(); }
function waiting(j) {
  clearInterval(j.tick); const t = T[j.lang], s = el('span', {}, t.wait), t0 = Date.now();
  j.now.replaceChildren(el('p', {className: 'wait'}, s, el('button', {type: 'button', className: 'link', onclick: () => stop(j)}, t.stop)));
  j.tick = setInterval(() => { if (Date.now() - t0 > 12000) { s.textContent = t.waitLong; clearInterval(j.tick); } }, 1000);
}
function question(j, e) {
  clearInterval(j.tick); const t = T[j.lang]; j.n++; const n = j.n;
  const pick = (label, a) => el('button', {type: 'button', className: a === 'dk' ? 'dk' : '', onclick: async () => {
    if (j.sent === n) return; j.sent = n;
    j.qa.push([e.text, label]); j.asked.hidden = false; j.asked.append(el('li', {}, el('span', {}, e.text), el('b', {}, label))); waiting(j);
    try { await api('/api/answer', {id: j.id, n, a: label.toLowerCase()}); } catch { j.off = true; end(j, t.lost); }
  }}, label);
  j.now.replaceChildren(el('section', {className: 'ask', tabIndex: -1}, el('p', {}, e.text), el('div', {}, pick(t.yes, 'y'), pick(t.no, 'n'), pick(t.dk, 'dk'),
    el('button', {type: 'button', className: 'link', style: 'min-width:0;border:0', onclick: () => stop(j)}, t.stop))));
  j.now.firstChild.scrollIntoView({block: 'nearest'}); j.now.firstChild.focus({preventScroll: true});   // «Иә» әдейі таңдалмайды: кездейсоқ Enter жауап болып кетпесін
}
function blocks(list) {
  const out = []; let ul = null;
  for (const b of list) {
    if (b.t === 'li') { if (!ul) out.push(ul = el('ul')); ul.append(el('li', {}, ...rich(b.x))); }
    else { ul = null; out.push(el('p', {className: b.t === 'small' ? 'small' : ''}, ...rich(b.x))); }
  }
  return out;
}
function result(j, e) {
  const t = T[j.lang], v = e.view, i = LEVEL[v.level], body = el('div', {className: 'body'}), sheet = el('section', {className: 'sheet ' + (LC[i] || '')});
  if (i !== undefined) sheet.append(el('ol', {className: 'scale'}, ...t.scale.map((x, k) => { const li = el('li', {className: k === i ? 'on' : ''}, x); if (k === i) li.setAttribute('aria-current', 'true'); return li; })));
  if (v.kind === 'emergency') body.append(el('p', {className: 'when'}, v.head), el('a', {className: 'call', href: 'tel:103'}, t.call));
  if (v.when) body.append(el('p', {className: 'when'}, v.when), el('p', {className: 'doctor'}, v.doctor));
  const order = ['signs', 'why', 'home', 'exams', 'other'], secs = v.kind === 'result' ? [...v.sections].sort((a, b) => order.indexOf(a.kind) - order.indexOf(b.kind)) : v.sections;
  for (const s of secs) body.append(el('div', {className: s.kind}, s.title ? el('h2', {}, s.title) : null, ...blocks(s.blocks)));
  if (v.sources.length || v.note) body.append(el('div', {className: 'foot'}, v.sources.length ? el('h2', {}, t.sources) : null,
    v.sources.length ? el('ul', {}, ...v.sources.map(s => el('li', {}, el('a', {href: s.url, target: '_blank', rel: 'noopener noreferrer'}, s.title), s.note ? ` (${s.note})` : ''))) : null,
    v.note ? el('p', {className: 'small'}, v.note) : null));
  const copy = el('button', {type: 'button', className: 'link'}, t.copy);
  copy.addEventListener('click', async () => {
    const who = j.lang === 'kk' ? `Жасы: ${prof.years}, жынысы: ${prof.sex}` : `Возраст: ${prof.years}, пол: ${prof.sex === 'ер' ? 'мужской' : 'женский'}`;
    const txt = [who, j.q, ...j.qa.map(([q, a]) => `${q} ${a}`), '', e.text.replace(/\*\*/g, '').replace(/^_(.*)_$/gm, '$1')].join('\n');
    try { await navigator.clipboard.writeText(txt); copy.textContent = t.copied; } catch { copy.textContent = t.copyFail; }
    setTimeout(() => { copy.textContent = t.copy; }, 2500);
  });
  if (v.kind !== 'text') body.append(el('div', {className: 'acts'}, copy));
  sheet.append(body); j.now.replaceChildren(sheet); sheet.scrollIntoView({block: 'start'});
}
paint(); poll(); $('#age').focus();
