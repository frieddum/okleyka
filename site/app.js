'use strict';
(() => {
  const tr = s => window.I18N.t(s);
  const PAGE = 25;
  const ST_ORDER = ['v', 'n'];
  // Editorial order: everyday chains first, specialist shops afterwards.
  const NETWORK_ORDER = ['Магнит', 'Пятёрочка', 'ВкусВилл', 'Красное&Белое', 'Перекрёсток',
    'Лента', 'Дикси', 'METRO', 'SPAR', 'Ароматный Мир', 'КуулКлевер / ОТДОХНИ',
    'Азбука вкуса', 'Табрис', 'Градусы', 'Decanter', 'Joia', 'МАГНУМ-Винотека',
    'DASKO', 'Мастер вин', 'Пробки & Бутылки', 'Ласточка'];
  const STATUS = {
    v: { label: 'Веганское', group: 'Веганское' },
    n: { label: 'Невеганское', group: 'Невеганское' },
  };
  const NONE = '__none';

  // Подтипы по явным словам в названии; фильтр появляется, когда выбран один вид напитка.
  const SUBTYPES = {
    'Виски': [['Односолодовый', /односолод|single malt|сингл молт/], ['Солодовый', /солодов|blended malt|pure malt|пьюа? молт|пьюр молт/],
      ['Бурбон', /бурбон|bourbon/], ['Купажированный', /купаж|blended|блендед/], ['Зерновой', /зернов|grain/]],
    'Коньяк': [['XO', /(^|[^a-zа-я])(xo|хо)([^a-zа-я]|$)/], ['VSOP', /vsop/], ['VS', /(^|[^a-zа-я])vs([^a-zа-я]|$)|very special/],
      ['Марочный', /марочн|(^|[^а-я])(кс|кввк)([^а-я]|$)/], ['Выдержанный', /выдержанн|(^|[^а-я])кв([^а-я]|$)/],
      ['3 звезды', /тр[её]хлет|3-летн|3 года|3 звезд|три зв[её]здочк/], ['4 звезды', /четыр[её]хлет|4-летн|4 года|4 звезд/],
      ['5 звёзд', /пятилет|5-летн|5 лет|5 звезд|пять зв[её]здоч/]],
    'Ром': [['Тёмный', /т[её]мн|dark|black|negro|блэк/], ['Золотой', /золот|gold|dorado|дорадо|oro/], ['Светлый', /светл|white|уайт|blanco|бланко|бел|silver|platino/]],
    'Текила': [['Silver', /silver|сильвер|plata/], ['Blanco', /blanco|бланко/], ['Gold', /gold|голд|oro/], ['Reposado', /reposado|репосадо/], ['Añejo', /a[nñ]ejo|аньехо/]],
    'Настойка': [['Перцовая', /перц|перец/], ['Кедровая', /кедр/], ['Хлебная', /хлеб|рожь|ржан|пшени/],
      ['Ягодная', /клюкв|брусн|смородин|малин|вишн|черник|облепих|рябин|землян|клубник|ежевик|ягод/],
      ['Фруктовая', /яблок|яблоч|груш|лимон|абрикос|слив|апельсин|айв|манго|персик|цитрус/]],
  };
  function subtype(kind, name) {
    const rules = SUBTYPES[kind];
    if (!rules) return null;
    const s = name.toLowerCase().replace(/ё/g, 'е');
    const hit = rules.find(([, re]) => re.test(s));
    return hit ? hit[0] : null;
  }
  const GROUPS = [
    { key: 'coverage', title: 'Раздел', get: r => r.nets.length ? 'retail' : 'global', order: 'fixedList',
      list: ['retail', 'global'], label: v => v === 'retail' ? 'В каталогах сетей' : 'Без привязки к сетям' },
    { key: 'st', title: 'Статус', get: r => r.st,
      label: v => STATUS[v].group, order: 'fixed',
      hint: 'Здесь только позиции с сохранённым решением. Позиции каталогов без проверки не публикуются.' },
    { key: 'net', title: 'Сеть', get: r => r.nets, order: 'network', limit: 6, search: true },
    { key: 'price', title: 'Ценовой уровень', get: r => r.priceLevel, order: 'fixed',
      list: ['1', '2', '3', '4', '5', NONE],
      label: v => v === NONE ? 'Без цены' : '$'.repeat(Number(v)),
      ariaLabel: v => v === NONE ? tr('Без цены') : window.formatPriceBand({ level: Number(v) }, window.I18N.lang).label },
    { key: 'kind', title: 'Вид напитка', get: r => r.cat || NONE, label: v => v === NONE ? 'Вид не указан' : v, order: 'total', limit: 8 },
    { key: 'beer', title: 'Пиво: цвет и стиль', get: r => beerTags(r), order: 'total', limit: 9 },
    { key: 'sub', title: 'Тип', solo: true, get: r => r.sub, order: 'fixedList',
      list: Object.values(SUBTYPES).flatMap(t => t.map(x => x[0])),
      hint: 'По названию в карточке сети. Позиции без такого указания здесь не учитываются.' },
    { key: 'country', title: 'Страна', get: r => r.country || NONE,
      label: v => v === NONE ? 'Не указана' : v, order: 'total', limit: 8, search: true },
    { key: 'color', title: 'Цвет', wine: true, get: r => r.color, order: 'total' },
    { key: 'sugar', title: 'Сахар', wine: true, get: r => r.sugar, order: 'fixedList',
      list: ['Брют натюр', 'Экстра брют', 'Брют', 'Экстра драй', 'Сухое', 'Полусухое', 'Полусладкое', 'Сладкое'] },
    { key: 'sp', title: 'Тип', wine: true, get: r => r.cat === 'Вино' ? (r.sp ? 'Игристое' : 'Тихое') : null,
      order: 'fixedList', list: ['Тихое', 'Игристое'] },
    { key: 'vin', title: 'Урожай', wine: true, get: r => r.vin == null ? null : String(r.vin), order: 'desc' },
  ];
  const GROUP = Object.fromEntries(GROUPS.map(g => [g.key, g]));

  const $ = s => document.querySelector(s);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const lang = window.I18N.lang;
  const fmtInt = n => n.toLocaleString(lang);
  const plural = (n, one, few, many) => {
    const a = Math.abs(n) % 100, b = a % 10;
    if (a > 10 && a < 20) return many;
    if (b > 1 && b < 5) return few;
    if (b === 1) return one;
    return many;
  };
  const records_word = n => plural(n, 'запись', 'записи', 'записей');
  // Source dates can be precise to the year or month only.
  const dateLabel = s => {
    if (!/^\d{4}-\d\d(-\d\d)?$/.test(s)) return s;
    const day = s.length === 10 ? 'numeric' : undefined;
    return new Date(s).toLocaleDateString(lang, { year: 'numeric', month: 'long', day, timeZone: 'UTC' });
  };
  const fmtVolume = r => {
    if (r.volMl == null) return null;
    const litres = r.volMl >= 1000;
    const value = litres ? r.volMl / 1000 : r.volMl;
    const unit = lang === 'en' ? (litres ? 'L' : 'ml') : (litres ? 'л' : 'мл');
    return `${value.toLocaleString(lang, {maximumFractionDigits: 3})}\u00a0${unit}`;
  };
  const fmtAbv = r => r.abvMax != null ? `${tr('до')} ${r.abvMax.toLocaleString(window.I18N.lang)}\u202f%`
    : r.abv == null ? null : `${r.abv.toLocaleString(window.I18N.lang)}\u202f%`;

  /* ---------- Нормализация и поиск ---------- */
  const HOMO = { 'а': 'a', 'в': 'b', 'е': 'e', 'к': 'k', 'м': 'm', 'н': 'h', 'о': 'o', 'р': 'p', 'с': 'c', 'т': 't', 'у': 'y', 'х': 'x' };
  const TR = { 'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'i', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya' };
  const LAT = /[a-z]/, CYR = /[а-я]/;

  function tokenize(s) {
    if (!s) return [];
    const base = s.toLowerCase().replace(/ё/g, 'е').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .replace(/ß/g, 'ss').replace(/æ/g, 'ae').replace(/œ/g, 'oe').replace(/ø/g, 'o');
    const out = [];
    for (let t of base.split(/[^a-z0-9а-я]+/)) {
      if (!t) continue;
      if (LAT.test(t) && CYR.test(t)) {
        const fixed = t.replace(/[а-я]/g, c => HOMO[c] || c);
        if (!CYR.test(fixed)) t = fixed;
      }
      out.push(t);
    }
    return out;
  }
  function skeleton(t) {
    // Match the wine label Rosé and the common Russian spelling of the same word.
    if (t === 'розе' || t === 'розэ') return 'rose';
    // The tokenizer removes the breve on й, so полусладкий becomes полусладкии.
    t = t.replace(/^(полусладк|полусух|сладк|сух)(ии|ои|ое|ая)$/, '$1');
    let s = '';
    for (const c of t) s += TR[c] !== undefined ? TR[c] : c;
    return s.replace(/dzh/g, 'j').replace(/zh/g, 'j').replace(/sch/g, 'sh').replace(/ph/g, 'f').replace(/w/g, 'v')
      .replace(/ck/g, 'k').replace(/q/g, 'k').replace(/x/g, 'ks').replace(/c(?=[eiy])/g, 's').replace(/c/g, 'k')
      .replace(/kh/g, 'h').replace(/y/g, 'i').replace(/(.)\1+/g, '$1');
  }
  function editDistance(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let prev2 = null, prev = Array.from({ length: b.length + 1 }, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i];
      let rowMin = i;
      for (let j = 1; j <= b.length; j++) {
        let v = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (prev2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, prev2[j - 2] + 1);
        cur[j] = v;
        if (v < rowMin) rowMin = v;
      }
      if (rowMin > max) return max + 1;
      prev2 = prev; prev = cur;
    }
    return prev[b.length];
  }
  const FIELD_W = [1, 0.9, 0.6, 0.35];

  function buildIndex(recs) {
    const vocab = new Map(), skel = new Map(), skelRep = new Map();
    const add = (map, key, val) => { let a = map.get(key); if (!a) map.set(key, a = []); a.push(val); };
    recs.forEach((r, i) => {
      const fields = [r.name, r.brand, r.producer, [r.country, r.cat].filter(Boolean).join(' ')].map(s => s ? s + ' ' + window.I18N.en(s) : s);
      if (r.label && r.label !== r.name) fields[0] += ' ' + r.label + ' ' + window.I18N.en(r.label);
      // Preserve label searches when colour or sweetness moved out of the heading.
      for (const value of [r.color, r.sugar]) {
        if (value) fields[3] += ' ' + value + ' ' + window.I18N.en(value);
      }
      // Colloquial Russian search term only. Keep the label and appellation unchanged.
      if (r.cat === 'Вино' && r.sp) fields[3] += ' игристое шампанское';
      // Russian stores also list these alcohol-free punches as mulled wine.
      if (/glühpunsch/i.test(r.name)) fields[0] += ' глинтвейн глюпунш';
      fields.forEach((f, fi) => {
        const seen = new Set();
        for (const t of tokenize(f)) {
          if (seen.has(t)) continue;
          seen.add(t);
          add(vocab, t, i * 4 + fi);
          if (!/^\d+$/.test(t)) {
            const sk = skeleton(t);
            add(skel, sk, i * 4 + fi);
            if (!skelRep.has(sk) || (LAT.test(t) && !LAT.test(skelRep.get(sk)))) skelRep.set(sk, t);
          }
        }
      });
    });
    const vocabKeys = [...vocab.keys()].sort();
    const skelKeys = [...skel.keys()].sort();
    return { vocab, skel, skelRep, vocabKeys, skelKeys };
  }
  function prefixRange(keys, p) {
    let lo = 0, hi = keys.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (keys[m] < p) lo = m + 1; else hi = m; }
    const out = [];
    for (let i = lo; i < keys.length && keys[i].startsWith(p); i++) out.push(keys[i]);
    return out;
  }
  function search(qstr, index = INDEX) {
    const qtokens = [...new Set(tokenize(qstr))];
    if (!qtokens.length || !index) return null;
    const fuzzy = [];
    let acc = null;
    for (const qt of qtokens) {
      const hits = new Map();
      const put = (postings, score) => {
        for (const p of postings) {
          const ri = p >> 2, s = score * FIELD_W[p & 3];
          if ((hits.get(ri) || 0) < s) hits.set(ri, s);
        }
      };
      const isNum = /^\d+$/.test(qt);
      for (const k of prefixRange(index.vocabKeys, qt)) put(index.vocab.get(k), k === qt ? 10 : 7);
      if (!isNum && qt.length >= 4) {
        for (const k of index.vocabKeys) if (k.length > qt.length && !k.startsWith(qt) && k.includes(qt)) put(index.vocab.get(k), 4);
      }
      if (!isNum) {
        const qs = skeleton(qt);
        for (const k of prefixRange(index.skelKeys, qs)) put(index.skel.get(k), k === qs ? 6 : 5);
        if (!hits.size && qs.length >= 3) {
          const max = qs.length >= 7 ? 2 : 1;
          const found = [];
          for (const k of index.skelKeys) {
            if (k.length < qs.length - max) continue;
            const d = editDistance(qs, k, max);
            const dp = k.length > qs.length ? editDistance(qs, k.slice(0, qs.length), max) : max + 1;
            if (d <= max || dp <= max) { put(index.skel.get(k), 2); found.push(k); }
          }
          if (found.length) fuzzy.push({ q: qt, as: [...new Set(found.map(k => index.skelRep.get(k)))].slice(0, 4) });
        }
      }
      if (!acc) acc = hits;
      else {
        const next = new Map();
        for (const [ri, s] of hits) if (acc.has(ri)) next.set(ri, acc.get(ri) + s);
        acc = next;
      }
      if (!acc.size) break;
    }
    return { hits: acc || new Map(), fuzzy, tokens: qtokens };
  }

  /* ---------- Данные ---------- */
  let LABEL_NAMES = {};
  let META = null, RECS = [], BY_ID = new Map(), INDEX = null, ASSESS = [], PRICE_LEVELS = {}, NONALCOHOLIC = {}, NONALCOHOLIC_ONLY_NETWORKS = [];
  const NONALCOHOLIC_PAGE = document.body.dataset.section === 'nonalcoholic';
  let groupTotals = {};
  let otherSection = [], otherIndex = null;
  const collator = new Intl.Collator(window.I18N.lang, { sensitivity: 'base', numeric: true, ignorePunctuation: true });

  function unpack(arr) {
    const d = META.dicts;
    const at = (list, i) => i < 0 ? null : list[i];
    const networks = arr[2].map(i => d.networks[i]).filter(n => NONALCOHOLIC_PAGE || !NONALCOHOLIC_ONLY_NETWORKS.includes(n));
    const label = LABEL_NAMES[arr[0]] || arr[3];
    const attributes = window.splitDrinkName.attributes(label);
    const volMl = arr[9] ?? attributes.volumeMl;
    const band = PRICE_LEVELS[arr[0]];
    const showEstimate = Object.hasOwn(NONALCOHOLIC, arr[0]) && band?.market_estimate;
    const price = networks.length || showEstimate ? window.formatPriceBand(band, window.I18N.lang, volMl) : null;
    return {
      price,
      nonalcoholic: Object.hasOwn(NONALCOHOLIC, arr[0]),
      abvMax: NONALCOHOLIC[arr[0]]?.abv_max,
      priceLevel: price ? String(PRICE_LEVELS[arr[0]].level) : NONE,
      id: arr[0], st: arr[1], nets: networks, name: arr[3], brand: at(d.brands, arr[4]),
      producer: at(d.producers, arr[5]), country: at(d.countries, arr[6]), origin: arr[7], cat: at(d.categories, arr[8]),
      volMl, volRaw: arr[10], abv: arr[11] ?? attributes.abv,
      vin: arr[12], checked: arr[13], merged: arr[14],
      a: arr[15] >= 0 ? ASSESS[arr[15]] : null, color: arr[16], sugar: arr[17], sp: !!arr[18],
      label, sub: subtype(at(d.categories, arr[8]), label),
    };
  }
  function beerTags(r) {
    const tags = window.splitDrinkName.beerTags(r.label, r.cat);
    if (r.nonalcoholic && r.cat === 'Пиво' && !tags.includes('Безалкогольное')) tags.push('Безалкогольное');
    return tags;
  }
  function ingest(list) {
    for (const arr of list) {
      const record = unpack(arr);
      if (NONALCOHOLIC_PAGE ? record.nonalcoholic : !record.nonalcoholic) RECS.push(record);
    }
    RECS.forEach(r => { const display = window.splitDrinkName(window.splitDrinkName.withoutVolume(tr(r.name))); r.displayName = display.title; r.nameDetails = display.details; });
    RECS.sort((a, b) => collator.compare(a.displayName, b.displayName));
    RECS.forEach((r, i) => { r.rank = i; r.nameKey = tokenize(r.name).join(' '); r.brandKey = r.brand ? tokenize(r.brand).join(' ') : null; });
    BY_ID = new Map(RECS.map(r => [r.id, r]));
    INDEX = buildIndex(RECS);
    // Keep the sections separate. Consult the other one only when there are no direct hits here.
    otherSection = list.filter(row => Object.hasOwn(NONALCOHOLIC, row[0]) !== NONALCOHOLIC_PAGE);
    groupTotals = {};
    for (const g of GROUPS) {
      const m = new Map();
      for (const r of RECS) for (const v of values(g, r)) m.set(v, (m.get(v) || 0) + 1);
      groupTotals[g.key] = m;
    }
  }

  // Значения группы для записи: у сети их может быть несколько, у остальных групп одно или ни одного.
  function values(g, r) {
    const v = g.get(r);
    return Array.isArray(v) ? v : (v == null ? [] : [v]);
  }
  const passes = (g, r) => values(g, r).some(v => state.f[g.key].has(v));
  const bump = (m, g, r) => { for (const v of values(g, r)) m.set(v, (m.get(v) || 0) + 1); };

  /* ---------- Состояние и адрес ---------- */
  const state = { q: '', f: {}, sort: 'rel', p: 1, id: null, archive: false };
  GROUPS.forEach(g => state.f[g.key] = new Set());
  const DEFAULT_ST = ['v'];

  function readURL() {
    const sp = new URLSearchParams(location.search);
    state.archive = sp.get('archive') === '1';
    state.q = sp.get('q') || '';
    state.sort = ['rel', 'name'].includes(sp.get('sort')) ? sp.get('sort') : 'rel';
    state.p = Math.max(1, parseInt(sp.get('p'), 10) || 1);
    state.id = sp.get('id') || null;
    for (const g of GROUPS) {
      const raw = state.archive && g.key === 'price' ? null : sp.get(g.key);
      if (g.key === 'st') state.f.st = new Set(raw === null ? DEFAULT_ST : raw.split('').filter(c => STATUS[c]));
      else state.f[g.key] = new Set(raw ? raw.split('|').filter(v => v && (g.key !== 'price' || g.list.includes(v))) : []);
    }
    if (state.archive && sp.has('price')) writeURL(false);
  }
  function urlFor(over = {}) {
    const s = { ...state, ...over };
    const sp = new URLSearchParams();
    sp.set("lang", window.I18N.lang);
    if (s.archive) sp.set('archive', '1');
    if (s.q) sp.set('q', s.q);
    for (const g of GROUPS) {
      if (s.archive && g.key === 'price') continue;
      const set = (over.f && over.f[g.key]) || state.f[g.key];
      if (g.key === 'st') {
        const v = ST_ORDER.filter(c => set.has(c)).join('');
        if (v !== DEFAULT_ST.join('')) sp.set('st', v);
      } else if (set.size) sp.set(g.key, [...set].join('|'));
    }
    if (s.sort !== 'rel') sp.set('sort', s.sort);
    if (s.p > 1) sp.set('p', s.p);
    if (s.id) sp.set('id', s.id);
    const qs = sp.toString();
    return qs ? `?${qs}` : location.pathname;
  }
  function writeURL(push, entry = null) {
    const url = urlFor();
    if (url === location.search || (url === location.pathname && !location.search)) return;
    history[push ? 'pushState' : 'replaceState'](entry, '', url);
  }

  /* ---------- Выборка ---------- */
  let lastResult = null;
  function compute() {
    const sres = state.q.trim() ? search(state.q) : null;
    const base = sres ? [...sres.hits.keys()].map(i => RECS[i]) : RECS;
    const active = GROUPS.filter(g => state.f[g.key].size);
    const counts = {}, recover = {};
    GROUPS.forEach(g => { counts[g.key] = new Map(); recover[g.key] = 0; });
    const out = [];
    for (const r of base) {
      let failed = null, nfail = 0;
      for (const g of active) {
        if (!passes(g, r)) { nfail++; failed = g; if (nfail > 1) break; }
      }
      if (nfail > 1) continue;
      if (nfail === 0) {
        out.push(r);
        for (const g of GROUPS) bump(counts[g.key], g, r);
      } else {
        // A drink may have several retailers or beer styles. Count it once.
        recover[failed.key]++;
        bump(counts[failed.key], failed, r);
      }
    }
    // Счётчики для групп без выбора тоже должны учитывать только прошедшие записи; для выбранных — без своей группы.
    // Для невыбранных групп записи, отсеянные другой группой, не учитываются (выше это уже так).
    const score = r => sres ? sres.hits.get(r.rank) : 0;
    const stIdx = r => ST_ORDER.indexOf(r.st);
    out.sort((a, b) => {
      const group = Number(!a.nets.length) - Number(!b.nets.length);
      if (group) return group;
      if (!a.nets.length || state.sort === 'name') return a.rank - b.rank;
      return (score(b) - score(a)) || stIdx(a) - stIdx(b) || a.rank - b.rank;
    });
    lastResult = { out, counts, sres, recover };
    return lastResult;
  }

  /* ---------- Фильтры: построение и обновление ---------- */
  const groupEls = {};
  const expanded = new Set();
  function optionValues(g) {
    const totals = groupTotals[g.key] || new Map();
    let vals = [...totals.keys()];
    if (g.order === 'fixed') vals = (g.list || ST_ORDER).slice();
    else if (g.order === 'fixedList') vals = g.list.filter(v => totals.has(v));
    else if (g.order === 'network') {
      const rank = v => NETWORK_ORDER.includes(v) ? NETWORK_ORDER.indexOf(v) : NETWORK_ORDER.length;
      vals.sort((a, b) => rank(a) - rank(b) || collator.compare(a, b));
    }
    else if (g.order === 'desc') vals.sort((a, b) => b.localeCompare(a));
    else vals.sort((a, b) => (a === NONE) - (b === NONE) || totals.get(b) - totals.get(a) || collator.compare(a, b));
    return vals;
  }
  function buildFilters() {
    const body = $('#filters-body');
    body.innerHTML = '';
    let wineBox = null;
    // Keep URL order stable while bringing common choices within reach.
    for (const key of ['st', 'kind', 'sub', 'net', 'price', 'coverage', 'country', 'beer', 'color', 'sugar', 'sp', 'vin']) {
      const g = GROUP[key];
      if (state.archive && g.key === 'price') continue;
      const fs = document.createElement('fieldset');
      fs.className = 'fgroup';
      fs.dataset.group = g.key;
      if (g.wine) {
        if (!wineBox) {
          wineBox = document.createElement('fieldset');
          wineBox.className = 'fgroup';
          wineBox.id = 'wine-box';
          wineBox.innerHTML = '<legend>Вино</legend>';
          body.appendChild(wineBox);
        }
        fs.className = 'subgroup';
        fs.style.border = '0'; fs.style.padding = '0'; fs.style.margin = '';
        fs.innerHTML = `<legend class="sublegend">${esc(g.title)}</legend>`;
      } else {
        fs.innerHTML = `<legend>${esc(g.title)}</legend>`;
      }
      if (g.search) {
        fs.insertAdjacentHTML('beforeend', `<label class="visually-hidden" for="find-${g.key}">Найти в списке «${esc(g.title)}»</label><input class="inner-search" id="find-${g.key}" name="find-${g.key}" type="search" placeholder="${g.key === 'net' ? 'Найти сеть…' : 'Найти страну…'}" autocomplete="off" spellcheck="false">`);
      }
      const list = document.createElement('div');
      list.className = 'opts';
      fs.appendChild(list);
      const items = new Map();
      for (const v of optionValues(g)) {
        const id = `f-${g.key}-${items.size}`;
        const lab = document.createElement('label');
        lab.className = 'opt';
        lab.htmlFor = id;
        const sw = g.key === 'st' ? `<span class="swatch st-${v}" aria-hidden="true"></span>` : '';
        lab.innerHTML = `<input type="checkbox" name="${g.key}" id="${id}" value="${esc(v)}"${g.ariaLabel ? ` aria-label="${esc(g.ariaLabel(v))}"` : ''}>${sw}<span class="lab">${esc(g.label ? g.label(v) : v)}</span><span class="n"></span>`;
        list.appendChild(lab);
        items.set(v, lab);
      }
      if (g.search) fs.insertAdjacentHTML('beforeend', '<p hidden class="no-option hint" role="status">Нет совпадений</p>');
      if (g.limit && items.size > g.limit) {
        fs.insertAdjacentHTML('beforeend', `<button type="button" class="more-btn" data-more="${g.key}"></button>`);
      }
      if (g.hint) fs.insertAdjacentHTML('beforeend', `<p class="hint">${esc(g.hint)}</p>`);
      (g.wine ? wineBox : body).appendChild(fs);
      groupEls[g.key] = { fs, items, more: fs.querySelector('.more-btn'), find: fs.querySelector('.inner-search') };
    }
    if (wineBox) wineBox.insertAdjacentHTML('beforeend', '<p class="hint">Цвет и сахар — по карточке сети, названию или сорту винограда. Вина без этих сведений в фильтрах не участвуют.</p>');
    body.insertAdjacentHTML('afterbegin', '<div class="filters-title"><h2>Фильтры</h2><button type="button" class="reset-all" id="reset-all">Сбросить фильтры</button></div>');
  }

  function updateFilters(counts) {
    for (const g of GROUPS) {
      const el = groupEls[g.key];
      if (!el) continue;
      const sel = state.f[g.key];
      const c = counts[g.key];
      const findText = el.find ? tokenize(el.find.value).join(' ') : '';
      let shown = 0, hiddenByLimit = 0;
      const isOpen = expanded.has(g.key) || findText;
      for (const [v, lab] of el.items) {
        const n = c.get(v) || 0;
        const input = lab.firstElementChild;
        input.checked = sel.has(v);
        lab.classList.toggle('zero', n === 0);
        const nEl = lab.querySelector('.n');
        nEl.textContent = fmtInt(n);
        let visible = true;
        if (findText) {
          const label = g.label ? g.label(v) : v;
          visible = [label, window.I18N.en(label)].some(s => tokenize(s).join(' ').includes(findText));
        } else if (g.wine || g.solo || (g.limit && g.key !== 'net')) visible = n > 0 || sel.has(v);
        if (visible && g.limit && !isOpen && !sel.has(v)) {
          if (shown >= g.limit) { visible = false; hiddenByLimit++; }
        }
        lab.hidden = !visible;
        if (visible) shown++;
      }
      if (el.find) el.fs.querySelector('.no-option').hidden = !findText || !!shown;
      if (el.more) {
        const open = expanded.has(g.key);
        el.more.hidden = !!findText || (open ? shown <= g.limit : !hiddenByLimit);
        el.more.setAttribute('aria-expanded', String(open));
        el.more.textContent = tr(open ? 'Свернуть' : `Показать все (${shown + hiddenByLimit})`);
      }
      if (g.key === 'beer') el.fs.hidden = !shown;
      if (g.wine) el.fs.hidden = shown === 0;
      if (g.solo) {
        const kinds = [...state.f.kind];
        el.fs.hidden = !(kinds.length === 1 && SUBTYPES[kinds[0]] && shown > 0) && !sel.size;
        el.fs.querySelector('legend').textContent = tr(kinds.length === 1 ? `Тип: ${kinds[0].toLowerCase()}` : 'Тип');
      }
    }
    const wineBox = $('#wine-box');
    if (wineBox) wineBox.hidden = GROUPS.filter(g => g.wine).every(g => groupEls[g.key].fs.hidden);
  }

  /* ---------- Быстрые ряды (телефон) ---------- */
  function activeFilterCount() {
    let n = 0;
    for (const g of GROUPS) if (g.key !== 'st') n += state.f[g.key].size;
    return n;
  }
  function renderQuick(counts) {
    const st = state.f.st;
    $('#quick-status').innerHTML = ST_ORDER.map(c => {
      const n = fmtInt(counts.st.get(c) || 0);
      return `<button type="button" class="chip" data-quick="st" data-v="${c}" aria-pressed="${st.has(c)}"><span class="swatch st-${c}" style="width:9px;height:9px;border-radius:2px" aria-hidden="true"></span>${esc(STATUS[c].label)} <span class="n">${n}</span></button>`;
    }).join('');
    const extra = activeFilterCount();
    const badge = $('#open-filters .badge');
    badge.hidden = !extra;
    badge.textContent = String(extra);
    $('#open-filters').setAttribute('aria-label', tr('Все фильтры') + (extra ? ` (${extra})` : ''));
    $('#find-chain').classList.toggle('has-selection', !!state.f.net.size);
    $('#quick-kind').hidden = !!state.q.trim() || !groupTotals.kind.size;
    for (const button of document.querySelectorAll('#quick-kind [data-quick]')) {
      button.setAttribute('aria-pressed', String(state.f.kind.has(button.dataset.v)));
    }
  }

  // The silhouettes describe categories only. Individual drinks have no stock imagery.
  function buildShortcuts() {
    const icons = {
      'Вино': ['#fa8195', 'M6 4h16l1 9a9 9 0 0 1-18 0ZM14 22v8m-6 0h12', 'M7 12q4-2 7 0t7 0v1a7 7 0 0 1-14 0Z'],
      'Пиво': ['#ffc566', 'M4 10v17q0 2 2 2h13q2 0 2-2V10M21 13h3q2 0 2 2v6q0 2-2 2h-3M5 11a4 4 0 0 1 1-8q3-1 5 1a5 5 0 0 1 8 1 3 3 0 1 1 2 6Z', 'M6 13h3v13H6Zm5 0h3v13h-3Zm5 0h3v13h-3Z'],
      'Виски': ['#eea465', 'M3 9h22l-2 19H5ZM5 25h18M12 14l2-4 5 2-2 4Z', 'M6 16l6 1 5 2 5-2-.7 6H6.7Z'],
      'Коньяк': ['#ef8d5e', 'M7 7h14c0 3 3 6 3 10a10 7 0 0 1-20 0c0-4 3-7 3-10ZM14 24v5m-6 0h12', 'M6 16q5-2 9 0t7 0v1a8 5 0 0 1-16 0Z'],
      'Ликёр': ['#dea2ff', 'M5 6h18l-3 10q-1 4-6 4t-6-4ZM14 20v10m-5 0h10', 'M9 12h10l-1 4q-1 2-4 2t-4-2Z'],
      'Джин': ['#89dcd4', 'M5 5h18l-1 23H6ZM9 11l3-3 4 3-3 3Zm7 4 3-2 2 3-3 2Z', 'M8 16q4-2 6 1t6 2v7H8Z'],
    };
    const shortcuts = Object.entries(icons).filter(([name]) => groupTotals.kind.has(name));
    const shelf = $('#quick-kind');
    shelf.innerHTML = shortcuts.map(([name, [color, outline, inside]]) =>
      `<button type="button" data-quick="kind" data-v="${name}"><svg width="28" height="32" viewBox="0 0 28 32" aria-hidden="true"><path fill="${color}" d="${inside}"/><path fill="none" stroke="currentColor" stroke-width="1.45" stroke-linejoin="round" stroke-linecap="round" d="${outline}"/></svg>${name}</button>`).join('');
    if (shortcuts.length < groupTotals.kind.size || shortcuts.length > 4) {
      shelf.insertAdjacentHTML('beforeend', '<button type="button" id="all-kinds"><svg width="28" height="32" viewBox="0 0 28 32" fill="currentColor" aria-hidden="true"><circle cx="6" cy="16" r="2"/><circle cx="14" cy="16" r="2"/><circle cx="22" cy="16" r="2"/></svg>Все виды</button>');
    }
  }

  /* ---------- Выдача ---------- */
  function highlight(text, tokens) {
    if (!tokens || !tokens.length) return esc(text);
    const parts = tokens.filter(t => t.length > 1).map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/е/g, '[её]'));
    if (!parts.length) return esc(text);
    const re = new RegExp(`(${parts.join('|')})`, 'giu');
    return text.split(re).map((part, i) => i % 2 ? `<mark>${esc(part)}</mark>` : esc(part)).join('');
  }
  function pill(st) { return `<span class="pill st st-${st}">${esc(STATUS[st].label)}</span>`; }
  function factsHTML(r) {
    const f = [];
    if (r.cat) f.push(tr(r.cat === 'Вино' && r.sp ? 'Игристое вино' : r.cat));
    if (r.color) f.push(tr(r.color));
    if (r.sugar) f.push(tr(r.sugar));
    if (/глинтвейн|mulled wine/i.test(r.name)) f.push(tr('Глинтвейн'));
    f.push(...beerTags(r).map(tr));
    if (r.brand && !r.nameKey.includes(r.brandKey)) f.push(r.brand);
    if (r.producer && !r.displayName.endsWith(' — ' + tr(r.producer))) f.push(r.producer);
    if (r.country) f.push(r.country);
    const vol = fmtVolume(r); if (vol) f.push(vol);
    const abv = fmtAbv(r); if (abv) f.push(abv);
    if (r.vin) f.push(`урожай ${r.vin}`);
    return f.map(x => `<span>${esc(x)}</span>`).join('');
  }
  function rowHTML(r, tokens) {
    const where = [`<span class="net">${esc(r.nets.map(tr).join(', '))}</span>`];
    const facts = factsHTML(r);
    return `<li class="row"><a href="${esc(urlFor({ id: r.id, p: state.p }))}" data-id="${esc(r.id)}">
      <div class="status-col">${pill(r.st)}</div>
      ${!state.archive && r.price ? `<span class="price-band" aria-label="${esc(r.price.label)}">${r.price.symbols}</span>` : ''}
      <div class="body">
        <div class="name">${highlight(r.displayName, tokens)}</div>
        ${facts ? `<div class="facts">${facts}</div>` : ''}
        ${r.nets.length ? `<div class="where">${where.join('')}</div>` : ''}
        ${r.a && r.a.rationale ? `<div class="why">${esc(r.a.rationale)}</div>` : ''}
      </div></a></li>`;
  }
  function tagFor(g, v) {
    const label = g.key === 'st' ? STATUS[v].label : (g.label ? g.label(v) : v);
    const accessibleLabel = g.ariaLabel ? g.ariaLabel(v) : label;
    const name = g.title.toLowerCase();
    return `<button type="button" class="tag" data-remove="${g.key}" data-v="${esc(v)}" aria-label="Убрать фильтр ${esc(name)}: ${esc(accessibleLabel)}">${esc(label)}<span class="x" aria-hidden="true">×</span></button>`;
  }
  function renderApplied() {
    const tags = [];
    // The query already has its own persistent clear button in the search bar.
    for (const g of GROUPS) {
      if (g.key === 'st' && state.f.st.size === 1 && state.f.st.has('v')) continue;
      for (const v of state.f[g.key]) tags.push(tagFor(g, v));
    }
    if (!state.f.st.size) tags.unshift('<span class="all-statuses">Все статусы</span>');
    if (tags.length) tags.push('<button type="button" class="tag clear" data-remove="all">Сбросить всё</button>');
    $('#applied').innerHTML = tags.join('');
  }
  function otherSectionLink() {
    if (state.archive || !otherSection.length) return '';
    otherIndex ??= buildIndex(otherSection.map(unpack));
    const other = search(state.q, otherIndex);
    if (!other?.hits.size || other.fuzzy.length) return '';
    const link = NONALCOHOLIC_PAGE ? './' : 'nonalcoholic.html';
    const params = new URLSearchParams({ lang, q: state.q });
    const action = NONALCOHOLIC_PAGE ? 'Искать в основном справочнике' : 'Посмотреть безалкогольные напитки';
    return `<a class="other-section" href="${link}?${esc(params)}">${tr(action)}</a>`;
  }
  function renderNotices(res) {
    const notes = [];
    if (res.out.length && res.sres?.fuzzy.length) {
      const link = otherSectionLink();
      if (link) {
        notes.push(`<div class="notice">${link}. ${tr('В этом разделе нашлись только похожие названия.')}</div>`);
      } else {
        const parts = res.sres.fuzzy.map(f => `«${esc(f.q)}» → ${f.as.map(a => `<b>${esc(a)}</b>`).join(', ')}`);
        notes.push(`<div class="notice">Точного совпадения нет, показаны похожие написания: ${parts.join('; ')}. Похожее написание не означает, что это тот же напиток.</div>`);
      }
    }
    if (res.out.length && res.sres && res.recover.st) {
      const status = ST_ORDER.find(c => !state.f.st.has(c));
      notes.push(`<div class="notice">${tr(STATUS[status].label)} · ${entryCount(res.recover.st)}. <button type="button" data-action="all-statuses">Показать все статусы</button></div>`);
    }
    $('#notices').innerHTML = notes.join('');
  }
  function entryCount(n) {
    return fmtInt(n) + ' ' + (lang === 'en' ? (n === 1 ? 'entry' : 'entries') : records_word(n));
  }
  function renderEmpty(res) {
    const tips = [];
    const hidden = res.recover.st;
    const matches = res.sres ? res.sres.hits.size : RECS.length;
    let title = 'Ничего не нашлось';
    let detail = 'Попробуйте ввести только бренд или часть названия. Если напитка нет в справочнике, его веганский статус неизвестен.';
    const link = res.sres && (!matches || res.sres.fuzzy.length) && otherSectionLink();
    if (link) {
      title = 'Есть в другом разделе';
      detail = NONALCOHOLIC_PAGE ? 'Для этого запроса есть совпадения в основном справочнике.' : 'Для этого запроса есть совпадения в разделе «Безалкогольное».';
      tips.push(`<li>${link}</li>`);
    }
    if (hidden) {
      title = 'Совпадения скрыты фильтром';
      const other = ST_ORDER.find(c => !state.f.st.has(c));
      detail = `${tr(STATUS[other].label)} · ${entryCount(hidden)}`;
      tips.push('<li><button type="button" data-action="all-statuses">Показать все статусы</button></li>');
    } else if (matches && !link) {
      title = 'По этим фильтрам совпадений нет';
      detail = 'Уберите одно или несколько условий, чтобы расширить поиск.';
    }
    for (const g of GROUPS) {
      const n = res.recover[g.key];
      if (g.key === 'st' || !n) continue;
      tips.push(`<li><button type="button" data-remove="${g.key}" data-v="*">Убрать фильтр «${esc(g.title)}»</button> · ${entryCount(n)}</li>`);
    }
    if (!tips.length && activeFilterCount()) {
      tips.push('<li><button type="button" data-action="clear-filters">Сбросить фильтры</button></li>');
    }
    if (state.q.trim() && !hidden) tips.push('<li><button type="button" data-remove="q">Очистить поиск</button></li>');
    return `<li class="empty empty-with-fish"><img class="fish-puzzled" src="images/fish-mascot.webp" width="320" height="320" alt="" decoding="async"><div><h2>${esc(title)}</h2>
      <p>${esc(detail)}</p>${tips.length ? `<ul>${tips.join('')}</ul>` : ''}</div></li>`;
  }
  function pageLinks(total) {
    const pages = Math.max(1, Math.ceil(total / PAGE));
    if (state.p > pages) { state.p = pages; writeURL(false); }
    const from = total ? (state.p - 1) * PAGE + 1 : 0, to = Math.min(total, state.p * PAGE);
    let html = `<span class="range">${fmtInt(from)}–${fmtInt(to)} из ${fmtInt(total)}</span>`;
    if (pages <= 1) return total ? html : '';
    const link = (p, text, label) => p === state.p
      ? `<span class="cur" aria-current="page">${text}</span>`
      : `<a href="${esc(urlFor({ p }))}" data-page="${p}"${label ? ` aria-label="${label}"` : ''}>${text}</a>`;
    if (state.p > 1) html += link(state.p - 1, '←', 'Предыдущая страница');
    const set = new Set([1, pages, state.p - 1, state.p, state.p + 1].filter(p => p >= 1 && p <= pages));
    let prev = 0;
    for (const p of [...set].sort((a, b) => a - b)) {
      if (p - prev > 1) html += '<span class="gap">…</span>';
      html += link(p, fmtInt(p), `Страница ${p}`);
      prev = p;
    }
    if (state.p < pages) html += link(state.p + 1, '→', 'Следующая страница');
    return html;
  }

  function renderList() {
    const res = compute();
    const total = res.out.length;
    const retail = res.out.filter(r => r.nets.length).length, global = total - retail;
    const label = !total ? 'по выбранным условиям' : retail ? 'в каталогах сетей' : 'без привязки к сетям';
    $('#count').innerHTML = `${fmtInt(retail || global)} <span class="word">${esc(tr(label))}</span>`;
    $('.sort').hidden = total < 2;
    $('#global-count').innerHTML = global && retail ? `<a href="${esc(urlFor({f: {...state.f, coverage: new Set(['global'])}, p: 1}))}">${fmtInt(global)} ${esc(tr('без привязки к сетям'))}</a>` : '';
    $('#sort').value = state.sort;
    $('#pager').innerHTML = pageLinks(total);
    const slice = res.out.slice((state.p - 1) * PAGE, state.p * PAGE);
    const tokens = res.sres ? res.sres.tokens : null;
    $('#results').innerHTML = slice.length ? slice.map((r, i) => {
      const heading = !r.nets.length && (i === 0 || slice[i - 1].nets.length)
        ? `<li class="section-divider"><h2>${esc(tr('Без привязки к сетям'))}</h2><p>${esc(tr('Продажа в указанных сетях не подтверждена. Поиск и статус действуют как обычно.'))}</p></li>` : '';
      return heading + rowHTML(r, tokens);
    }).join('') : renderEmpty(res);
    updateFilters(res.counts);
    renderQuick(res.counts);
    renderApplied();
    renderNotices(res);
    $('#show-results').textContent = `${tr('Показать')} ${entryCount(total)}`;
  }

  /* ---------- Карточка ---------- */
  function kv(label, value, note) {
    if (value == null || value === '') return '';
    return `<dt>${esc(label)}</dt><dd>${esc(value)}${note ? `<span class="note">${esc(note)}</span>` : ''}</dd>`;
  }
  function renderCard() {
    const view = $('#card-view');
    const r = BY_ID.get(state.id);
    const backHref = urlFor({ id: null });
    const navigation = `<div class="card-nav"><a class="back" href="${esc(backHref)}" data-back>← К списку</a>${state.archive ? `<a class="archive-link" href="${esc(urlFor({ archive: false, id: null, p: 1 }))}">К справочнику</a>` : ''}</div>`;
    const archiveNotice = state.archive ? '<p class="notice archive-notice">Нет в наличии в проверенных сетях</p>' : '';
    if (!r) {
      document.title = 'Запись не найдена — Оклейка';
      view.innerHTML = `${navigation}${archiveNotice}
        <h1>Запись не найдена</h1><p class="sub">Возможно, данные обновились и этой записи больше нет. Позиции каталогов без проверенного решения в справочнике не публикуются. Попробуйте найти напиток через поиск.</p>`;
      return;
    }
    document.title = `${r.displayName} — ${tr('Оклейка')}`;
    const a = r.a;
    const vol = fmtVolume(r) || r.volRaw;
    let html = `${navigation}${archiveNotice}
      <div class="card-status">${pill(r.st)}${!state.archive && r.price ? ` <span class="price-band" aria-label="${esc(r.price.label)}">${r.price.symbols}</span>` : ''}</div>
      <h1>${esc(r.displayName)}</h1>
      ${r.nets.length ? `<p class="sub"><span>Замечен в продаже</span> · ${esc(r.nets.map(tr).join(', '))}</p>` : ''}`;
    const facts = `<div class="label-box"><dl class="kv">
        ${kv('Описание', r.nameDetails)}
        ${kv('Бренд', r.brand)}
        ${kv('Производитель', r.producer)}
        ${kv('Страна', r.country)}
        ${kv('Вид', r.sp && r.cat === 'Вино' ? 'Игристое вино' : r.cat)}
        ${kv('Объём', vol)}
        ${kv('Крепость', fmtAbv(r))}
        ${kv('Урожай', r.vin)}
        ${kv('Цвет', r.color)}
        ${kv('Сахар', r.sugar)}
        ${r.nets.length && r.checked ? kv('Дата проверки каталога магазина', dateLabel(r.checked)) : ''}
      </dl></div>`;
    if (a) {
      const was = { vegan: 'Веганское', nonvegan: 'Невеганское', unclear: 'Неясно', conflict: 'Противоречие' }[a.revised_from];
      const revised = was ? `<p class="note">Решение пересмотрено, раньше было «${was}».</p>` : '';
      if (a.rationale) html += `<section class="section"><h2>Почему</h2><p class="rationale">${esc(a.rationale)}</p>${revised}</section>`;
      const src = [], posts = [];
      for (const ref of a.refs) {
        if (ref.screenshot) {
          const telegram = ref.type === 'Telegram';
          const title = telegram ? ref.channel : ref.type === 'manufacturer' ? 'Сайт производителя' : ref.type;
          const stamp = telegram ? ref.published_at : ref.captured_at;
          const image = esc(ref.screenshot);
          posts.push(`<figure class="post-proof">
            <a href="${image}" target="_blank" rel="noopener" tabindex="-1" aria-hidden="true"><img src="${image}" alt="" loading="lazy"></a>
            <figcaption>
              <a href="${esc(ref.url)}" target="_blank" rel="noopener nofollow">${esc(title)}</a>
              <span><span>${telegram ? 'Пост в Telegram' : 'Снимок страницы'}</span> · <time datetime="${esc(stamp)}">${esc(dateLabel(stamp))}</time></span>
              <a href="${image}" target="_blank" rel="noopener">Открыть скриншот</a>
            </figcaption></figure>`);
          continue;
        }
        if (ref.type === 'producer_reply') {
          src.push(`<a href="${esc(ref.url)}?lang=${lang}">Ответ производителя</a>`);
        } else {
          const short = ref.url.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, '');
          src.push(`<a href="${esc(ref.url)}" rel="noopener nofollow" target="_blank">${esc(short)}</a>`);
        }
      }
      for (const path of META.reply_summaries?.[r.id] || []) {
        src.push(`<a href="${esc(path)}?lang=${lang}">Пересказ ответа производителя</a>`);
      }
      const dates = [['Дата подтверждения источника', a.evidence_date], ['Дата проверки записи', a.reviewed_at]]
        .filter(([, value]) => value)
        .map(([label, value]) => `<span>${tr(label)} · <time datetime="${esc(value)}">${esc(dateLabel(value))}</time></span>`);
      html += `<div class="source">${src.length ? `<div><span>Источник:</span> ${src.join(', ')}</div>` : posts.length ? '' : '<div>Публичная ссылка на исходный ответ отсутствует.</div>'}
        <div class="evidence-dates">${dates.join('')}</div>${posts.join('')}</div>`;
      if (a.scope.length) html += `<section class="section"><h2>Область действия</h2><ul>${a.scope.map(s => `<li>${esc(s)}</li>`).join('')}</ul></section>`;
      if (a.packaging && !/^Упаковка отдельно не проверена\.?$/.test(a.packaging)) html += `<section class="section"><h2>Упаковка</h2><p>${esc(a.packaging)}</p></section>`;
    }
    html += facts;
    const same = RECS.filter(x => x !== r && x.nameKey === r.nameKey && x.nets.some(n => r.nets.includes(n)));
    if (same.length) {
      html += `<section class="section"><h2>То же название в этой сети</h2>
        <p class="note">Статус между этими записями не переносится.</p>
        <ul class="related">${same.slice(0, 12).map(x => `<li>${pill(x.st)} <a href="${esc(urlFor({ id: x.id }))}" data-id="${esc(x.id)}">${esc(x.displayName)}</a> <span class="note">${esc([fmtVolume(x), fmtAbv(x)].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul></section>`;
    }
    if (!state.archive) html += `<p><a data-lang-link href="drink-${encodeURIComponent(r.id)}.html?lang=${window.I18N.lang}">${esc(tr('Постоянная ссылка с источниками'))}</a></p>`;
    view.innerHTML = html;
  }

  /* ---------- Переключение видов ---------- */
  // Remember the originating list when the card is revisited via Forward or Reload.
  let listScroll = history.state?.listScroll ?? null;
  function renderArchiveNavigation() {
    const link = $('#archive-link');
    link.href = urlFor({ archive: !state.archive, id: null, p: 1 });
    link.textContent = state.archive ? 'К справочнику' : 'Архив';
    link.hidden = !state.archive;
    $('#archive-notice').hidden = !state.archive;
  }
  function render() {
    renderArchiveNavigation();
    const inCard = !!state.id;
    const canonical = document.querySelector('link[rel="canonical"]');
    if (canonical) canonical.href = inCard && BY_ID.has(state.id) && !state.archive
      ? new URL('drink-' + encodeURIComponent(BY_ID.get(state.id).id) + '.html', location.href).href
      : new URL(NONALCOHOLIC_PAGE ? 'nonalcoholic.html' : './', location.href).href;
    $('#list-view').hidden = inCard;
    $('#open-filters').hidden = inCard;
    $('.skip').href = inCard ? '#card-view' : '#count';
    $('#card-view').hidden = !inCard;
    if (inCard) renderCard();
    else {
      document.title = state.archive ? tr('Архив — Оклейка') : NONALCOHOLIC_PAGE
        ? tr('Безалкогольное — Оклейка') : tr('Оклейка — справочник веганского статуса алкоголя');
      renderList();
    }
    window.I18N.apply();
    if ($('#q').value !== state.q && !typingTimer) $('#q').value = state.q;
    $('#clear-q').hidden = !state.q;
  }
  function update({ push = false, resetPage = true } = {}) {
    if (resetPage) state.p = 1;
    writeURL(push);
    if (!INDEX) return;
    render();
    if (resetPage && !$('#filters-dialog').open) showStart();
  }
  function showStart() {
    // When searching from deep in a list, leave the sticky search field in view.
    if ($('#results-col').getBoundingClientRect().top < $('#searchbar').getBoundingClientRect().bottom) {
      $('#results-col').scrollIntoView({block: 'start'});
    }
  }
  function openCard(id) {
    cancelTyping();
    listScroll = state.id ? null : window.scrollY;
    state.id = id;
    writeURL(true, { listScroll });
    render();
    window.scrollTo(0, 0);
    const h = $('#card-view h1');
    if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); }
  }
  function closeCard() {
    if (listScroll != null) { history.back(); return; }
    state.id = null;
    writeURL(false);
    render();
    $('#count').focus();
  }

  /* ---------- События ---------- */
  function toggle(key, v, on) {
    const set = state.f[key];
    if (on === undefined) on = !set.has(v);
    if (on) set.add(v); else set.delete(v);
  }
  const mobile = matchMedia('(max-width: 900px)');
  let typingTimer = null;
  function cancelTyping() {
    clearTimeout(typingTimer);
    typingTimer = null;
  }
  function runSearch(value, push = false) {
    cancelTyping();
    state.q = value;
    state.id = null;
    listScroll = null;
    update({ push });
  }
  function bind() {
    const q = $('#q');
    q.addEventListener('input', () => {
      cancelTyping();
      $('#clear-q').hidden = !q.value;
      typingTimer = setTimeout(() => runSearch(q.value), 140);
    });
    $('#search-form').addEventListener('submit', e => {
      e.preventDefault();
      runSearch(q.value, true);
      if (mobile.matches) q.blur();
    });
    $('#clear-q').addEventListener('click', () => { q.value = ''; runSearch(''); q.focus(); });
    document.addEventListener('keydown', e => {
      if ($('#filters-dialog').open || document.querySelector('.age-gate') || e.isComposing || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === '/' && !/^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); q.select(); }
      if (e.key === 'Escape' && document.activeElement === q && q.value) {
        e.preventDefault();
        q.value = '';
        runSearch('');
      }
    });
    $('#filters-body').addEventListener('change', e => {
      const t = e.target;
      if (t.type !== 'checkbox') return;
      const key = t.closest('[data-group]').dataset.group;
      toggle(key, t.value, t.checked);
      update();
    });
    $('#filters-body').addEventListener('input', e => {
      if (e.target.classList.contains('inner-search')) updateFilters(lastResult.counts);
    });
    $('#filters-body').addEventListener('click', e => {
      const more = e.target.closest('[data-more]');
      if (more) {
        const k = more.dataset.more;
        if (expanded.has(k)) expanded.delete(k); else expanded.add(k);
        updateFilters(lastResult.counts);
      }
      if (e.target.id === 'reset-all') resetFilters();
    });
    $('#reset-mobile').addEventListener('click', () => resetFilters());
    $('#sort').addEventListener('change', e => { state.sort = e.target.value; update(); });
    document.addEventListener('click', e => {
      const a = e.target.closest('a[data-id]');
      if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey && e.button === 0) { e.preventDefault(); openCard(a.dataset.id); return; }
      const back = e.target.closest('a[data-back]');
      if (back && !e.ctrlKey && !e.metaKey && e.button === 0) { e.preventDefault(); closeCard(); return; }
      const pg = e.target.closest('a[data-page]');
      if (pg && !e.ctrlKey && !e.metaKey && e.button === 0) {
        e.preventDefault();
        state.p = +pg.dataset.page;
        update({ push: true, resetPage: false });
        window.scrollTo(0, Math.max(0, $('#results-col').getBoundingClientRect().top + window.scrollY - 90));
        $('#count').focus({ preventScroll: true });
        return;
      }
      const rm = e.target.closest('[data-remove]');
      if (rm) {
        const k = rm.dataset.remove;
        if (k === 'q') { runSearch(''); q.focus(); return; }
        if (k === 'all') { resetFilters(true); $('#count').focus({preventScroll: true}); return; }
        else if (rm.dataset.v === '*') state.f[k].clear();
        else toggle(k, rm.dataset.v, false);
        update();
        $('#count').focus({preventScroll: true});
        return;
      }
      if (e.target.closest('[data-action="clear-filters"]')) { resetFilters(); $('#count').focus({preventScroll: true}); return; }
      const act = e.target.closest('[data-action="all-statuses"]');
      if (act) { state.f.st = new Set(ST_ORDER); update(); $('#count').focus({preventScroll: true}); return; }
      const qk = e.target.closest('[data-quick]');
      if (qk) {
        const k = qk.dataset.quick, v = qk.dataset.v;
        toggle(k, v);
        update();
        const again = document.querySelector(`[data-quick="${k}"][data-v="${CSS.escape(v)}"]`);
        if (again) again.focus({ preventScroll: true });
        return;
      }
      if (e.target.closest('#open-filters')) openFilters();
      if (e.target.closest('#find-chain')) openFilters('net');
      if (e.target.closest('#all-kinds')) openFilters('kind');
    });
    $('#close-filters').addEventListener('click', closeFilters);
    $('#show-results').addEventListener('click', () => {
      closeFilters();
      showStart();
      $('#count').focus({preventScroll: true});
    });
    const dialog = $('#filters-dialog');
    dialog.addEventListener('cancel', e => { e.preventDefault(); closeFilters(); });
    // Cycle between the two persistent controls even when the browser would focus its toolbar.
    dialog.addEventListener('keydown', e => {
      if (e.key !== 'Tab' || e.ctrlKey || e.altKey || e.metaKey) return;
      const first = $('#close-filters'), last = $('#show-results');
      if (e.target === (e.shiftKey ? first : last)) {
        e.preventDefault();
        (e.shiftKey ? last : first).focus({preventScroll: true});
      }
    });
    mobile.addEventListener('change', () => closeFilters());
    window.addEventListener('popstate', () => {
      cancelTyping();
      closeFilters();
      const previousId = state.id, previousScroll = listScroll;
      readURL();
      listScroll = history.state?.listScroll ?? null;
      if (!INDEX) return;
      render();
      if (previousId && !state.id) {
        const previous = document.querySelector(`#results a[data-id="${CSS.escape(previousId)}"]`);
        (previous || $('#count')).focus({ preventScroll: true });
        if (previousScroll != null) window.scrollTo(0, previousScroll);
      }
    });
  }

  function resetFilters(clearQuery = false) {
    if (clearQuery) { cancelTyping(); state.q = ''; $('#q').value = ''; state.sort = 'rel'; }
    for (const g of GROUPS) state.f[g.key] = new Set(g.key === 'st' ? DEFAULT_ST : []);
    for (const field of document.querySelectorAll('.inner-search')) field.value = '';
    expanded.clear();
    update();
    $('#filters-body').scrollTop = 0;
    $('#filters').scrollTop = 0;
  }
  function openFilters(group) {
    if (!lastResult) return;
    if (typingTimer) runSearch($('#q').value);
    const dialog = $('#filters-dialog');
    if (mobile.matches) {
      dialog.append($('#filters'));
      dialog.showModal();
      $('#filters-body').scrollTop = 0;
      $('#close-filters').focus({preventScroll: true});
    }
    if (!group) return;
    expanded.add(group);
    updateFilters(lastResult.counts);
    const el = groupEls[group];
    const scroller = mobile.matches ? $('#filters-body') : $('#filters');
    scroller.scrollTop += el.fs.getBoundingClientRect().top - scroller.getBoundingClientRect().top - 8;
    (el.find || el.fs.querySelector('label:not([hidden]) input') || el.more)?.focus({preventScroll: true});
  }
  function closeFilters() {
    const dialog = $('#filters-dialog');
    if (!dialog.open) return;
    dialog.close();
    $('#list-view').prepend($('#filters'));
    if (!mobile.matches) $('#q').focus({preventScroll: true});
  }

  /* ---------- Запуск ---------- */
  async function getJSON(url) {
    const res = await fetch(url, { cache: 'no-cache' });
    if (!res.ok) throw new Error(`${url}: ${res.status}`);
    return res.json();
  }
  async function start() {
    readURL();
    renderArchiveNavigation();
    $('#q').value = state.q;
    bind();
    try {
      META = await getJSON('data/meta.json');
      const ver = encodeURIComponent(META.snapshot_finished_utc || META.as_of);
      const verified = await getJSON(`data/${state.archive ? 'archive' : 'verified'}.json?v=${ver}`);
      LABEL_NAMES = verified.label_names || {};
      ASSESS = verified.assessments;
      PRICE_LEVELS = verified.price_levels || {};
      NONALCOHOLIC = verified.nonalcoholic || {};
      NONALCOHOLIC_ONLY_NETWORKS = verified.nonalcoholic_only_networks || [];
      // A shared link may point at the wrong section. Only redirect a known record.
      const linkedId = verified.aliases?.[state.id] || state.id;
      const isNA = Object.hasOwn(NONALCOHOLIC, linkedId);
      if (linkedId && isNA !== NONALCOHOLIC_PAGE && verified.records.some(row => row[0] === linkedId)) {
        const target = new URL(isNA ? 'nonalcoholic.html' : './', location.href);
        target.search = location.search;
        target.searchParams.set('id', linkedId);
        location.replace(target.href);
        return;
      }
      ingest(verified.records);
      if (state.id && verified.aliases?.[state.id]) {
        state.id = verified.aliases[state.id];
        writeURL(false);
      }
      const missingId = state.id;
      if (!state.archive && missingId && !BY_ID.has(missingId)) {
        try {
          const archive = await getJSON(`data/archive.json?v=${ver}`);
          if (state.id === missingId && !state.archive && archive.records.some(r => r[0] === missingId)) {
            location.replace(urlFor({ archive: true }));
            return;
          }
        } catch (_) {
          // An unavailable archive must not prevent the normal missing-entry view.
        }
      }
      buildFilters();
      buildShortcuts();
      render();
      $('#open-filters').disabled = false;
      $('#find-chain').disabled = false;
    } catch (err) {
      $('#q').disabled = true;
      $('#open-filters').disabled = true;
      $('#find-chain').disabled = true;
      $('#count').textContent = 'Не удалось загрузить данные';
      $('#results').innerHTML = '<li class="empty"><p>Файлы справочника не загрузились. Проверьте соединение и обновите страницу.</p><button type="button" id="retry">Повторить загрузку</button></li>';
      $('#retry').addEventListener('click', () => location.reload());
    }
    window.I18N.apply();
  }
  start();
})();
