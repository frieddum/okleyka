"""Собирает статический сайт из публичного снимка каталога.

Запуск: python scripts/build.py [путь_к_json] [папка_вывода]
По умолчанию: data/snapshot.json -> _site/

Подготовка нового снимка: python scripts/build.py --trim путь_к_новому.json
записывает его в data/snapshot.json без раздела unmatched.

Скрипт переносит в публикуемые данные только записи с сохранённым решением
и только поля из белого списка, проверяет исходный файл на приватные данные
и останавливается при находке. Непроверенные позиции каталогов (unmatched)
не публикуются и не используются.
"""
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import privacy_guard  # noqa: E402
import wine_attrs as wa  # noqa: E402
from producer_rules import RULES, RULE_ALIASES, color_key, has_product_reply  # noqa: E402
import merge_cards  # noqa: E402
from producer_replies import load_replies  # noqa: E402
from producer_directory import write_pages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TRIM = len(sys.argv) > 1 and sys.argv[1] == "--trim"
ARGS = sys.argv[2:] if TRIM else sys.argv[1:]
SRC = Path(ARGS[0]) if ARGS else ROOT / "data" / "snapshot.json"
OUT = Path(ARGS[1]) if len(ARGS) > 1 else ROOT / "_site"
OVERRIDES = ROOT / "data" / "overrides.json"
EXTRA = ROOT / "data" / "catalog_extra.json"
COMPANIES = ROOT / "data" / "barnivore_companies.json"
# Производитель для ссылок на сайты самих производителей (не Barnivore).
MANUFACTURER_COUNTRY = {"williamgrant.com": "Шотландия", "hofbraeu-muenchen.de": "Германия"}
# Производители, у которых на Barnivore нет адреса со страной.
PRODUCER_COUNTRY = {
    "Bodega Catena Zapata": "Аргентина", "Ciroc": "Франция", "Cutty Sark": "Шотландия",
    "Feudi di San Gregorio": "Италия", "González Byass": "Испания", "ЗАО «Игристые вина»": "Россия",
    "Chairman's Reserve Rum": "Сент-Люсия", "Taittinger": "Франция", "Dooleys Toffee Cream Liqueur": "Германия",
    "Piccini 1882": "Италия", "La Marca": "Италия", "Sula Vineyards": "Индия",
    "The Old Bushmills Distillery": "Великобритания", "Martini & Rossi": "Италия",
}
MANUFACTURER_SITES = {"williamgrant.com": "William Grant & Sons", "hofbraeu-muenchen.de": "Hofbräu München"}
EXTRA_CATEGORY = {"Вино": "Вино", "Игристое и шампанское": "Игристое вино", "Пиво": "Пиво",
                  "Ликёры, настойки, биттеры": "Ликёр", "Вермут и креплёные вина": "Вермут и креплёное вино",
                  "Крепкие напитки": "Крепкий алкоголь", "Сидр, перри, медовуха": "Сидр", "Прочее": "Напитки"}

# Ссылки на доказательства публикуются только из assessment.references[].url
# и только с этих типов источников.
ALLOWED_REF_TYPES = {"Barnivore", "manufacturer", "VeganRussian"}

# Организации из карточек сетей, которые сами производят алкоголь в России (в том числе по лицензии).
# Ответ зарубежного производителя к такой бутылке не относится, поэтому эти записи не публикуются.
# Импортёры и поставщики (Симпл, Бакарди Рус, Перно Рикар Русь и т. п.) сюда не входят.
RU_PRODUCERS = {"АБ ИнБев Эфес", "ОПХ", "Калужский ЛВЗ Кристалл", "Татспиртпром"}

STATUS_CODE = {"vegan": "v", "nonvegan": "n", "unclear": "u", "conflict": "c"}

PRIVACY_PATTERNS = [
    ("адрес почты", re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I)),
    ("путь Windows", re.compile(r"\b[A-Za-z]:\\\\")),
    ("путь Unix", re.compile(r"/(?:home|Users|tmp|mnt|var)/")),
    ("токен", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{10,}|sk-[A-Za-z0-9]{10,}|xox[bp]-)")),
    ("mailto", re.compile(r"mailto:", re.I)),
    ("телефон", re.compile(r"\+7[\s(-]*\d{3}")),
]


def fail(msg):
    if privacy_guard.issue(str(msg)):
        msg = "Обнаружены приватные данные. Подробности скрыты."
    print("ОШИБКА:", msg, file=sys.stderr)
    sys.exit(1)


def privacy_check(raw, data):
    for label, pat in PRIVACY_PATTERNS:
        m = pat.search(raw)
        if m:
            fail(f"в исходном JSON найдено похожее на «{label}». Значение скрыто.")
    allowed_urls = set()
    for r in data.get("verified", []):
        for ref in (r.get("assessment") or {}).get("references") or []:
            allowed_urls.add(ref.get("url"))
    for url in re.findall(r"https?://[^\s\"]+", raw):
        if url not in allowed_urls:
            fail("ссылка вне поля источников. Значение скрыто.")


def clean(s):
    if s is None:
        return None
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s or None


# Хвост с ценой и кнопкой из карточки магазина: «… Цена за 1 шт С Картой №1 799,99 ₽ … В корзину».
PRICE_TAIL = re.compile(r"\s*(?:Цена за |С Картой|\d[\d\s]*,\d{2}\s*(?:₽|руб)).*$", re.S)


# Подарочная упаковка и всё, что идёт в наборе с бутылкой: в названии не нужно.
GIFT = [re.compile(p, re.I) for p in (
    r",?\s*\+\s*(?:\d+\s*)?(?:тоник|коктейльн\w*\s+бокал|бокал|стакан|кружк|танкард|стопк|шот)(?:[^,]|,\d)*",
    r",?\s*(?:с|со)\s+(?:\d+\s*(?:-?мя\s*)?)?(?:подарочн\w*\s+)?(?:бокал|стакан|шот)\w*",
    r",?\s*(?:в\s+)?(?:подарочн\w*\s+|промо\s*)?набор\w*(?:\s+(?:со?)\s+(?:\d+\s+)?\w+)?",
    r"\s*промонабор",
    r",?\s*(?:в\s+)?подарочн\w*\s+(?:упаковк|коробк)\w*",
    r"\s+п/[ку]\b|\s+туба\b")]


def clean_name(s):
    s = clean(s)
    if not s:
        return s
    s = PRICE_TAIL.sub("", s)
    for g in GIFT:
        s = g.sub("", s)
    s = re.sub(r"[\s,/]+(?:без)?[\s,/]*$", "", s)  # хвост от «п/у / без п/у»
    s = re.sub(r"\s+,", ",", re.sub(r",\s*,", ",", s))
    return clean(s.strip(" ,"))


def norm_category(c):
    c = clean(c)
    if not c:
        return None
    c = c[0].upper() + c[1:]
    return c.replace("Ликер", "Ликёр")


# Вид берётся из названия, если в нём прямо назван напиток; иначе из категории каталога.
# Порядок важен: «вино игристое» раньше «вина», «пивной напиток» раньше общего «напитка».
KIND_WORDS = [
    ("Игристое вино", r"игрист\w*|шампанск\w*"),
    ("Игристое вино", r"просекко|prosecco|креман\w*|франчакорт\w*"),
    ("Вермут", r"вермут\w*"),
    ("Портвейн", r"портвейн\w*"),
    ("Сакэ", r"саке|сакэ"),
    ("Писко", r"писко"),
    ("Херес", r"херес\w*"),
    ("Вино", r"вин(?:о|а|ный|ное)"),
    ("Пиво", r"пив(?:о|а|ной|ное)"),
    ("Сидр", r"сидр\w*|пуаре"),
    ("Коньяк", r"коньяк\w*|арманьяк\w*"),
    ("Бренди", r"бренди|кальвадос\w*|граппа"),
    ("Виски", r"виски|бурбон\w*|spicebox"),
    ("Водка", r"водк\w*"),
    ("Ром", r"ром|рон|ron|на основе рома|dead man.s fingers"),
    ("Вермут", r"(?:martini|мартини) (?:bianco|бьянко|fiero|фиеро|extra dry|экстра драй|rosso|россо|rosato|розато)"),
    ("Соджу", r"соджу|soju"),
    ("Джин", r"джин"),
    ("Текила", r"текил\w*|мескал\w*"),
    ("Ликёр", r"лик[её]р\w*|limoncello|лимончелло|curacao|кюрасао|умешу|umeshu|амаро|amaro|giffard|tennessee apple"),
    ("Аперитив", r"аперитив\w*|биттер\w*|bitters?|aperol|апероль|sarti"),
    ("Настойка", r"настойк\w*|бальзам\w*|balsam"),
    ("Медовуха", r"медовух\w*"),
    ("Напитки", r"напит\w*"),
]


GENERIC_CATS = {"Вермут и креплёное вино", "Крепкий алкоголь", "Напиток", "Спиртной", "Пиво / сидр", "Алкогольный напиток, категория не уточнена"}


def kind_from_name(name, category):
    low = name.lower().replace("ё", "е")
    cat = norm_category(category)
    for label, pat in KIND_WORDS:
        if re.search(rf"(?<![а-яa-z])(?:{pat.replace('ё', 'е')})(?![а-яa-z])", low):
            # «Напиток» в названии слишком общий: конкретная категория каталога точнее.
            if label == "Напитки" and cat and cat not in GENERIC_CATS:
                return cat
            return label
    return cat


WINE_NOISE = re.compile(r"\b(вино|игристое|шампанское|красное|белое|розовое|оранжевое|сухое|полусухое|полусладкое|сладкое|брют|экстра|натюр|"
                        r"кр|бел|роз|сух|п|сл|doc|docg|igt|aoc|aop|do|doca|igp|dop|подарочной|упаковке|коробке|в|с|и)\b")


def wine_core(name):
    """Название вина без типа, цвета, сахара, объёма и урожая — чтобы узнать то же вино в другой сети."""
    t = re.sub(r"[^a-zа-я0-9]+", " ", (name or "").lower().replace("ё", "е"))
    t = re.sub(r"\d+[.,]?\d*\s*(мл|л|%)?", " ", t)
    return " ".join(sorted(set(WINE_NOISE.sub(" ", t).split())))


def norm_country(c):
    c = clean(c)
    if not c:
        return None
    if c.isupper() and len(c) > 3:
        c = c.capitalize()
    return COUNTRY_ALIASES.get(c.lower(), c)


# Длинные и старые названия стран из каталогов сетей приводятся к привычным.
COUNTRY_ALIASES = {
    "соединённое корол-во великобритании и сев.ирландии": "Великобритания",
    "соединенное корол-во великобритании и сев.ирландии": "Великобритания",
    "соединённое королевство": "Великобритания", "англия": "Великобритания", "уэльс": "Великобритания",
    "тринидад и тобаго": "Тринидад и Тобаго", "южная африка": "ЮАР", "голландия": "Нидерланды",
}


def num(x):
    if x is None:
        return None
    x = float(x)
    return int(x) if x.is_integer() else round(x, 2)


def date_only(s):
    s = clean(s)
    if not s:
        return None
    m = re.match(r"\d{4}-\d{2}-\d{2}", s)
    return m.group(0) if m else s


WINE_CATS = re.compile(r"вин|шампан|игрист", re.I)
COLOR_WORDS = [
    ("Красное", r"красн(?:ое|ый|ая|ые)"),
    ("Белое", r"бел(?:ое|ый|ая|ые)"),
    ("Розовое", r"розов(?:ое|ый|ая)"),
    ("Оранжевое", r"оранжев(?:ое|ый|ая)"),
]
SUGAR_WORDS = [
    ("Брют", r"(?:экстра\s+)?брют|brut"),
    ("Полусухое", r"полусух(?:ое|ой|ая)|п/сух\w*"),
    ("Полусладкое", r"полуслад(?:кое|кий|кая)|п/слад\w*"),
    ("Сухое", r"сух(?:ое|ой|ая)"),
    ("Сладкое", r"слад(?:кое|кий|кая)"),
]


def wine_attrs(name, category):
    """Цвет и сахар берутся только из явных слов в названии карточки."""
    low = name.lower().replace("ё", "е")
    if not (WINE_CATS.search(category or "") or re.search(r"\bвино\b|игрист|шампанск", low)):
        return None, None, False
    color = next((lab for lab, p in COLOR_WORDS if re.search(rf"(?<![а-яa-z]){p}(?![а-яa-z])", low)), None)
    sugar = None
    for lab, p in SUGAR_WORDS:
        if re.search(rf"(?<![а-яa-z/]){p}(?![а-яa-z])", low):
            sugar = lab
            break
    # Barbera d’Asti is a still red wine. The appellation alone does not mean sparkling Asti.
    style_text = re.sub(r"\b(?:barbera|барбера)\s+(?:d|д)[’\x27\s-]*(?:asti|асти)\b", "", low)
    sparkling = bool(re.search(r"игрист|шампанск|газированн|шипуч|фризанте|frizzante|spumante|спуманте|просекко|prosecco|"
                               r"\b(?:sparkling|alta langa)\b|креман|cremant|cava|кава|асти|(?<![a-z])asti(?![a-z])|ламбруско|lambrusco|petillant|петнат|pet.nat",
                               style_text + " " + (category or "").lower()))
    return color, sugar, sparkling


class Dict:
    def __init__(self):
        self.items, self.index = [], {}

    def __call__(self, v):
        if v is None:
            return -1
        if v not in self.index:
            self.index[v] = len(self.items)
            self.items.append(v)
        return self.index[v]


def main():
    raw = SRC.read_text(encoding="utf-8")
    data = json.loads(raw)
    for key in ("as_of", "counts", "verified"):
        if key not in data:
            fail(f"в JSON нет поля {key}")
    # Непроверенные позиции не используются: раздел отбрасывается до любых проверок и сборки.
    data.pop("unmatched", None)
    raw = json.dumps(data, ensure_ascii=False)
    privacy_check(raw, data)
    if TRIM:
        dest = ROOT / "data" / "snapshot.json"
        dest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Записан {dest.relative_to(ROOT)}: {len(data['verified'])} записей с решением, раздел unmatched удалён.")
        return

    nets, prods, countries, cats, brands = Dict(), Dict(), Dict(), Dict(), Dict()
    assessments, assess_index = [], {}
    groups = {}

    # Пересмотренные решения: data/overrides.json, запись ищется по сети и точному названию из снимка.
    overrides = {}
    if OVERRIDES.exists():
        for number, o in enumerate(json.loads(OVERRIDES.read_text(encoding="utf-8")).get("overrides", []), 1):
            if o.get("status") not in STATUS_CODE:
                fail(f"overrides.json: неизвестный статус в записи {number}")
            for ref in o.get("refs") or []:
                if ref.get("type") not in ALLOWED_REF_TYPES or not str(ref.get("url", "")).startswith("https://"):
                    fail(f"overrides.json: недопустимый источник в записи {number}")
            overrides[(o["network"], o["name"])] = o
    used_overrides = set()
    skipped = {"unclear": 0}
    company_by_url = json.loads(COMPANIES.read_text(encoding="utf-8")) if COMPANIES.exists() else {}
    cc_path = ROOT / "data" / "company_countries.json"
    country_by_url = json.loads(cc_path.read_text(encoding="utf-8")) if cc_path.exists() else {}

    def producer_of(refs):
        """Производитель — компания, ответившая на запрос (Barnivore или сайт производителя), а не поставщик из карточки сети."""
        for ref in refs:
            if ref["url"] in company_by_url:
                return company_by_url[ref["url"]]
            host = re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", ref["url"])
            if host in MANUFACTURER_SITES:
                return MANUFACTURER_SITES[host]
        return None

    def add(r, kind):
        a = r.get("assessment")
        if not a:
            fail("запись без решения в разделе verified")
        o = overrides.get((r.get("network"), r.get("name")))
        if o:
            used_overrides.add((r.get("network"), r.get("name")))
            a = dict(a, status=o["status"], rationale=o.get("rationale") or a.get("rationale"),
                     scope_and_exceptions=o.get("scope") or a.get("scope_and_exceptions"),
                     references=o.get("refs") or a.get("references"), revised_from=a["status"])
        status = STATUS_CODE.get(a["status"])
        if not status:
            fail("неизвестный статус в разделе verified")
        # «Неясно» и «Противоречие» не публикуются: на сайте только позиции с однозначным ответом производителя.
        if status in ("u", "c"):
            skipped["unclear"] += 1
            return
        name = clean_name(r.get("name"))
        if not name:
            fail("запись без названия")
        cat = kind_from_name(name, r.get("category"))
        color, sugar, sparkling = wine_attrs(name, cat)
        ai = -1
        if a:
            refs = []
            for ref in a.get("references") or []:
                if ref.get("type") not in ALLOWED_REF_TYPES:
                    fail("неизвестный тип источника в разделе verified")
                refs.append({"type": ref["type"], "url": ref["url"]})
            pub = {
                "status": a["status"],
                "reviewed_at": date_only(a.get("reviewed_at")),
                "evidence_date": clean(a.get("evidence_date")),
                "evidence_date_precision": clean(a.get("evidence_date_precision")),
                "rationale": clean(a.get("rationale")),
                "scope": [clean(x) for x in a.get("scope_and_exceptions") or [] if clean(x)],
                "identity": clean(a.get("identity_scope")),
                "packaging": clean(a.get("packaging")),
                "caveats": [clean(x) for x in a.get("caveats") or [] if clean(x)],
                "refs": refs,
            }
            if a.get("revised_from"):
                pub["revised_from"] = a["revised_from"]
            k = json.dumps(pub, ensure_ascii=False, sort_keys=True)
            if k not in assess_index:
                assess_index[k] = len(assessments)
                assessments.append(pub)
            ai = assess_index[k]
        vol_ml = num(r.get("volume_ml"))
        rec = [
            None,  # id
            status,
            [nets(clean(r.get("network")))],
            name,
            brands(clean(r.get("brand"))),
            prods(producer_of(refs)),
            countries(norm_country(r.get("country_as_reported"))),
            "f" if r.get("origin_classification") == "foreign" else "u",
            cats(cat),
            vol_ml,
            None if vol_ml is not None else clean(r.get("volume_as_reported")),
            num(r.get("abv_percent")),
            r.get("vintage_as_reported"),
            date_only(r.get("catalog_checked_at")),
            1,  # сколько одинаковых строк объединено
            ai,
            color,
            sugar,
            1 if sparkling else 0,
        ]
        # Объединяются только строки, совпадающие во всех полях.
        key = json.dumps([kind, r.get("network"), r.get("name"), r.get("brand"), r.get("producer_as_reported"),
                          r.get("country_as_reported"), r.get("origin_classification"), r.get("category"),
                          r.get("volume_ml"), r.get("volume_as_reported"), r.get("abv_percent"),
                          r.get("vintage_as_reported"), r.get("catalog_checked_at"), ai], ensure_ascii=False)
        if key in groups:
            groups[key][14] += 1
            return
        rec[0] = hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]
        groups[key] = rec

    skipped_ru = 0
    for r in data["verified"]:
        if clean(r.get("producer_as_reported")) in RU_PRODUCERS:
            skipped_ru += 1
            continue
        add(r, "v")

    # Сводный каталог сетей (уже отобранный scripts/import_catalog.py): одна запись может быть в нескольких сетях.
    extra_count = 0
    direct_attrs = {}
    # data/manual_additions.json — позиции, проверенные вручную по письмам производителей (тот же формат).
    for extra_path in (EXTRA, ROOT / "data" / "manual_additions.json", ROOT / "data" / "coolclever_additions.json", ROOT / "data" / "producer_replies.json", ROOT / "data" / "azbuka_additions.json", ROOT / "data" / "global_vegan.json", ROOT / "data" / "vlabel_additions.json", ROOT / "data" / "store_photo_additions.json", ROOT / "data" / "lavka_additions.json"):
      if not extra_path.exists():
        continue
      direct = extra_path.name == "producer_replies.json"
      extra = load_replies(extra_path, ROOT / "site") if direct else json.loads(extra_path.read_text(encoding="utf-8"))
      if True:
        for it in extra["items"]:
            if extra_path.name == "global_vegan.json" and (it["status"] != "vegan" or not it.get("scope_reviewed") or it.get("chains")):
                fail(f"global_vegan: требуется проверенное веганское решение без привязки к сети {it['id']}")
            if direct or extra_path.name == "azbuka_additions.json" or it.get("attributes_reviewed") is True:
                direct_attrs[it["id"]] = it
            name = clean_name(it["name"])
            if direct:
                refs = it["refs"]
            elif it.get("refs"):
                refs = it["refs"]
                # Retain this exact retailer listing alongside the producer's evidence.
                corona_listing = {"type": "retailer", "url": "https://www.colruyt.be/nl/producten/2212"}
                if any((ref.get("type") not in ALLOWED_REF_TYPES
                        and not (it["id"] == "alk-na-142188" and ref == corona_listing))
                       or not str(ref.get("url", "")).startswith("https://") for ref in refs):
                    fail(f"Недопустимый источник для {it['id']}")
            else:
                refs = [{"type": it.get("ref_type", "Barnivore"), "url": it.get("ref_url") or it["barnivore_url"]}]
            pub = {"status": it["status"], "reviewed_at": date_only(it.get("reviewed_at") or extra.get("copied_at")), "evidence_date": clean(it.get("evidence_date")),
                   "evidence_date_precision": clean(it.get("evidence_date_precision")), "rationale": clean(it["rationale"]),
                   "scope": [clean(x)[0].upper() + clean(x)[1:] for x in it.get("scope") or [] if clean(x)], "identity": None,
                   "packaging": clean(it.get("packaging")), "caveats": [], "refs": refs}
            k = json.dumps(pub, ensure_ascii=False, sort_keys=True)
            if k not in assess_index:
                assess_index[k] = len(assessments)
                assessments.append(pub)
            # Reviewed direct-reply types take priority over words in brand names
            # (e.g. Bitter in Tundra liqueur is not an aperitif classification).
            cat = norm_category(it["category"]) if direct else kind_from_name(name, EXTRA_CATEGORY.get(it["category"], it["category"]))
            color, sugar, sparkling = wine_attrs(name, cat)
            chains = it["chains"]
            groups["x:" + it["id"]] = [
                it["id"], STATUS_CODE[it["status"]], [nets(c["network"]) for c in chains], name, -1,
                prods(it.get("company")), countries(norm_country(it.get("country"))), "f" if it.get("country") else "u",
                cats(cat), it.get("volume_ml"), None, it.get("abv"), it.get("vintage"), max((date_only(c["checked_at"]) for c in chains), default=None), 1, assess_index[k],
                it.get("color") or color, it.get("sugar") or sugar, 1 if sparkling else 0]
            extra_count += 1

    # Признаки вина и правила производителей, у которых ответ зависит от цвета, линейки или урожая.
    attrs_path = ROOT / "data" / "wine_attrs.json"
    card_attrs = json.loads(attrs_path.read_text(encoding="utf-8")) if attrs_path.exists() else {}
    WINE_KINDS = {"Вино", "Игристое вино", "Портвейн", "Херес", "Вермут", "Вермут и креплёное вино"}
    dropped_by_rule = 0
    # То же вино в другой сети: признаки берутся оттуда, если у этой карточки их нет.
    def card_of(name):
        return card_attrs.get(re.sub(r"[^a-zа-я0-9]+", " ", name.lower().replace("ё", "е")).strip(), {})

    same_wine = {}
    for rec in groups.values():
        kind = cats.items[rec[8]] if rec[8] >= 0 else None
        if kind not in WINE_KINDS:
            continue
        c = card_of(rec[3])
        got = {"color": c.get("color") or wa.color_from_name(rec[3], kind == "Игристое вино")[0],
               "sugar": c.get("sugar") or wa.sugar_from_name(rec[3]),
               "abv": c.get("abv") or wa.abv_from_name(rec[3])}
        k = (wine_core(rec[3]), wa.vintage_from_name(rec[3]))
        slot = same_wine.setdefault(k, {})
        for f, v in got.items():
            if v is not None:
                slot.setdefault(f, set()).add(v)
    filled_from_other = 0

    filled_country = 0
    for key, rec in list(groups.items()):
        name, kind = rec[3], cats.items[rec[8]] if rec[8] >= 0 else None
        # Страны нет в карточке сети: берётся страна производителя — сначала из списка вручную
        # (адрес на Barnivore бывает адресом головного офиса, а не производства), потом по адресу.
        if rec[6] < 0 and rec[5] >= 0 and prods.items[rec[5]] in PRODUCER_COUNTRY:
            rec[6] = countries(PRODUCER_COUNTRY[prods.items[rec[5]]])
            filled_country += 1
        if rec[6] < 0 and rec[15] >= 0:
            for ref in assessments[rec[15]]["refs"]:
                host = re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", ref["url"])
                c = country_by_url.get(ref["url"]) or MANUFACTURER_COUNTRY.get(host)
                if c:
                    rec[6] = countries(c)
                    filled_country += 1
                    break
        if rec[6] < 0 and rec[5] >= 0 and prods.items[rec[5]] in PRODUCER_COUNTRY:
            rec[6] = countries(PRODUCER_COUNTRY[prods.items[rec[5]]])
            filled_country += 1
        is_wine = kind in WINE_KINDS
        if is_wine:
            card = card_attrs.get(re.sub(r"[^a-zа-я0-9]+", " ", name.lower().replace("ё", "е")).strip(), {})
            rec[16] = direct_attrs.get(rec[0], {}).get("color") or card.get("color") or wa.color_from_name(name, kind == "Игристое вино")[0]
            rec[17] = direct_attrs.get(rec[0], {}).get("sugar") or card.get("sugar") or wa.sugar_from_name(name)
            if rec[11] is None:
                rec[11] = card.get("abv") or wa.abv_from_name(name)
            if rec[9] is None:
                rec[9] = card.get("volume_ml") or wa.volume_from_name(name)
            if rec[12] is None:
                rec[12] = wa.vintage_from_name(name)
            other = same_wine.get((wine_core(name), rec[12]), {})
            for i, f in ((16, "color"), (17, "sugar"), (11, "abv")):
                if rec[i] is None and len(other.get(f, ())) == 1:
                    rec[i] = next(iter(other[f]))
                    filled_from_other += 1
        company = prods.items[rec[5]] if rec[5] >= 0 else None
        rule = RULES.get(RULE_ALIASES.get(company, company))
        if not rule or has_product_reply(rec[0], company, name, assessments[rec[15]]):
            continue
        status = {"v": "vegan", "n": "nonvegan"}[rec[1]]
        new = status
        ok = not rule.get("drop")
        if ok and rule.get("only"):
            ok = re.search(rule["only"], name, re.I) is not None
        if ok and any(k in rule for k in ("red", "white", "rose")):
            ck = color_key(rec[16])
            new = rule.get(ck) if ck else None
            ok = new is not None
            if ok and ck == "red" and rule.get("min_vintage_red") and rec[12] and rec[12] < rule["min_vintage_red"]:
                ok = False
        if ok and "status" in rule:
            new = rule["status"]
        if ok and rule.get("min_vintage") and rec[12] and rec[12] < rule["min_vintage"]:
            ok = False
        if not ok:
            del groups[key]
            dropped_by_rule += 1
            continue
        pub = dict(assessments[rec[15]])
        if rule.get("note"):
            pub["rationale"] = rule["note"]
        if new != status:
            pub["status"], pub["revised_from"] = new, status
        k = json.dumps(pub, ensure_ascii=False, sort_keys=True)
        if k not in assess_index:
            assess_index[k] = len(assessments)
            assessments.append(pub)
        rec[15] = assess_index[k]
        rec[1] = STATUS_CODE[new]
    unknown_rules = set(RULES) - {RULE_ALIASES.get(name, name) for name in prods.items}
    if unknown_rules:
        print("Внимание: правила для компаний, которых нет в данных:", ", ".join(sorted(unknown_rules)))

    # Reviewed corrections are applied before identity merging; unknown products stay private.
    corrections_path = ROOT / 'data/card_corrections.json'
    corrections = json.loads(corrections_path.read_text(encoding='utf-8')) if corrections_path.exists() else {}
    by_correction_id = {r[0]: (key, r) for key, r in groups.items()}
    for rid, correction in corrections.items():
        if rid not in by_correction_id:
            fail(f'card_corrections: missing card {rid}')
        key, rec = by_correction_id[rid]
        if rec[3] != correction['expected_name']:
            fail(f'card_corrections: changed identity {rid}')
        if correction.get('exclude'):
            del groups[key]
            continue
        if 'category' in correction:
            rec[8] = cats(correction['category'])
        if 'name' in correction:
            rec[3] = correction['name']
        if 'volume_ml' in correction:
            ml = correction['volume_ml']
            if not isinstance(ml, (float, int)) or not 0 < ml < 100000 or wa.volume_from_name(rec[3]) != ml:
                fail(f'card_corrections: inconsistent corrected volume {rid}')
            rec[9], rec[10] = ml, None
        if 'sparkling' in correction:
            if type(correction['sparkling']) is not bool:
                fail(f'card_corrections: invalid sparkling flag {rid}')
            rec[18] = int(correction['sparkling'])
        if 'abv' in correction:
            abv = correction['abv']
            if not isinstance(abv, (int, float)) or not 0 <= abv <= 100:
                fail(f'card_corrections: invalid strength {rid}')
            rec[11] = abv
        if 'producer' in correction:
            rec[5] = prods(correction['producer'])
        if 'country' in correction:
            rec[6] = countries(norm_country(correction['country']))
        if 'assessment' in correction:
            assessment = {**assessments[rec[15]], **correction['assessment']}
            rec[1] = STATUS_CODE[assessment['status']]
            assessments.append(assessment)
            rec[15] = len(assessments) - 1

    # Retailers may report a strength range; its upper endpoint is not an exact ABV.
    for rec in groups.values():
        strength_range = re.search(r'(\d+(?:[.,]\d+)?)\s*[-–—]\s*(\d+(?:[.,]\d+)?)\s*%', rec[3])
        if strength_range:
            rec[11] = '–'.join(x.replace(',', '.') for x in strength_range.groups())
    reviewed_na = json.loads((ROOT / "data/nonalcoholic.json").read_text(encoding="utf-8"))
    records, merged_cards = merge_cards.merge(list(groups.values()), assessments, nonalcoholic=reviewed_na)
    ids = [r[0] for r in records]
    if len(ids) != len(set(ids)):
        fail("совпадение идентификаторов записей")
    # Reviewed retailer observations attach to final cards without duplicating products.
    # Fail on stale IDs/names so a later merge cannot silently change the match.
    match_path = ROOT / "data" / "retailer_matches.json"
    if match_path.exists():
        by_id = {r[0]: r for r in records}
        seen_matches = set()
        direct_reply_ids = {x["id"] for x in load_replies(ROOT / "data/producer_replies.json", ROOT / "site")["items"]}
        for match in json.loads(match_path.read_text(encoding="utf-8")):
            rid, network = match["record_id"], match["network"]
            rec = by_id.get(merge_cards.ALIASES.get(rid, rid))
            original = next((r for r in groups.values() if r[0] == rid), None)
            if rec is None or (rec[3] != match["expected_name"] and (original is None or original[3] != match["expected_name"])):
                fail(f"retailer_matches: требуется пересмотр сопоставления {rid}")
            if rec[1] not in ("v", "n") or (not assessments[rec[15]]["refs"] and rid not in direct_reply_ids):
                fail(f"retailer_matches: нет подтверждённого решения для {rid}")
            checked = match["checked_at"]
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked):
                fail(f"retailer_matches: неверная дата для {rid}")
            if (rid, network) in seen_matches:
                fail(f"retailer_matches: повтор сопоставления {rid}")
            seen_matches.add((rid, network))
            ni = nets(network)
            if ni not in rec[2]:
                rec[2].append(ni)
            rec[13] = max(rec[13] or "", checked)
    verified = records
    # Russian beer cards are allowed only in the reviewed alcohol-free subset.
    for rec in verified:
        if rec[8] >= 0 and cats.items[rec[8]] == 'Пиво' and rec[6] >= 0 and countries.items[rec[6]] == 'Россия' and rec[0] not in reviewed_na:
            fail(f"Российское пиво публикуется только в справочнике пивоварен, не отдельной карточкой: {rec[0]}")
    for key in set(overrides) - used_overrides:
        print(f"Внимание: пересмотр не применён, записи нет в снимке: {key[0]} / {key[1]}")

    c = data["counts"]
    if len(data["verified"]) != c.get("verified_assessments"):
        fail("число записей с решением не совпадает с counts.verified_assessments")

    # Игристое показывается внутри «Вина»; отдельный фильтр на сайте — по признаку sparkling.
    if "Игристое вино" in cats.items:
        sp_i, wine_i = cats.items.index("Игристое вино"), cats("Вино")
        for rec in verified:
            if rec[8] == sp_i:
                rec[8], rec[18] = wine_i, 1

    meta = {
        "title": clean(data.get("title")),
        "as_of": data["as_of"],
        "partial": bool(data.get("partial")),
        "snapshot_started_utc": data.get("snapshot_started_utc"),
        "snapshot_finished_utc": data.get("snapshot_finished_utc"),
        "notes": {k: clean(data.get(k)) for k in (
            "collection_note", "inclusion_note", "review_note", "identity_note", "producer_note",
            "detail_note", "country_note", "date_note", "coverage_note") if data.get(k)},
        "counts": c,
        "networks_declared": data.get("networks_with_accepted_observations") or [],
        "rows": {"verified": len(data["verified"]), "verified_after_merge": len(verified)},
        "dicts": {"networks": nets.items, "producers": prods.items, "countries": countries.items,
                  "categories": cats.items, "brands": brands.items},
        "fields": ["id", "status", "network", "name", "brand", "producer", "country", "origin", "category",
                   "volume_ml", "volume_raw", "abv", "vintage", "catalog_checked_at", "merged_rows",
                   "assessment", "wine_color", "wine_sugar", "sparkling"],
    }

    for asset in (ROOT / "site").rglob("*"):
        if asset.is_file() or asset.is_symlink():
            privacy_guard.check_source(asset.relative_to(ROOT))
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "site", OUT)
    translations = json.loads((ROOT / "data/translations_en.json").read_text(encoding="utf-8"))
    write_pages(ROOT / "data/producer_replies.json", ROOT / "data/vlabel_additions.json",
                ROOT / "site", OUT, translations)
    # Same catalogue and stable card IDs; the dedicated page selects a reviewed subset.
    nonalc_page = (OUT / "index.html").read_text(encoding="utf-8")
    nonalc_page = nonalc_page.replace('<body>', '<body data-section="nonalcoholic">')
    nonalc_page = nonalc_page.replace('<title>Оклейка — веганский статус алкоголя в российских сетях</title>',
                                    '<title>Безалкогольное — Оклейка</title>')
    nonalc_page = nonalc_page.replace('Независимый справочник: веганский и невеганский алкоголь в каталогах российских сетей. Решения с датой, областью действия и источником.',
                                    'Безалкогольные аналоги пива, вина, сидра и крепких напитков с проверенным веганским статусом.')
    nonalc_page = nonalc_page.replace('href="./" aria-current="page"', 'href="./"')
    nonalc_page = nonalc_page.replace('href="nonalcoholic.html"', 'href="nonalcoholic.html" aria-current="page"')
    nonalc_page = nonalc_page.replace('<section aria-labelledby="count" id="results-col">',
        '<section aria-labelledby="count" id="results-col"><div class="section-intro">'
        '<h1>Безалкогольные аналоги</h1></div>')
    (OUT / "nonalcoholic.html").write_text(nonalc_page, encoding="utf-8")
    # Display changes cannot influence identity, source matching or automatic merges.
    label_names = {}
    for row in verified:
        display = corrections.get(row[0], {}).get('display_name')
        if display:
            label_names[row[0]] = row[3]
            row[3] = display
    visible = set()
    def collect(value):
        if isinstance(value, str) and re.search(r"[А-Яа-яЁё]", value): visible.add(value)
        elif isinstance(value, list):
            for v in value: collect(v)
    for row in verified:
        for i in (3, 7, 10, 16, 17): collect(row[i])
    for values in meta["dicts"].values(): collect(values)
    for assessment in assessments:
        for key in ("rationale", "scope", "packaging", "identity", "caveats"): collect(assessment.get(key))
    for b in json.loads((ROOT / "data/ru_breweries.json").read_text(encoding="utf-8"))["breweries"]:
        for key in ("name", "city", "note", "kind"): collect(b.get(key))
    missing = visible - translations.keys()
    if missing: fail(f"English translations missing: {len(missing)}")
    (OUT / "content-en.js").write_text("window.CONTENT_EN=" + json.dumps(translations, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
    # Версия в ссылках на скрипты и стили: после обновления браузер не возьмёт старый файл из кэша.
    for page in OUT.glob("*.html"):
        html = page.read_text(encoding="utf-8")
        for asset in ("price-format.js", "name-format.js", "content-en.js", "app.js", "age.js", "top.js", "i18n.js", "style.css"):
            ver = hashlib.sha1((OUT / asset).read_bytes()).hexdigest()[:8]
            html = html.replace(f'"{asset}"', f'"{asset}?v={ver}"')
        page.write_text(html, encoding="utf-8")
    (OUT / "data").mkdir(exist_ok=True)

    def dump(name, obj):
        (OUT / "data" / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    archive_path = ROOT / "data/archived.json"
    archived = json.loads(archive_path.read_text(encoding="utf-8")) if archive_path.exists() else {}
    all_ids = {r[0] for r in verified}
    from datetime import date
    for rid, decision in archived.items():
        if rid not in all_ids or set(decision) != {"checked_at", "reason"} or decision["reason"] != "out_of_stock_all_checked_networks":
            fail(f"archived: неверное решение или неизвестная карточка {rid}")
        date.fromisoformat(decision["checked_at"])
    # A retailer stock decision must not hide a confirmed vegan product worldwide.
    restored = {r[0] for r in verified if r[0] in archived and r[1] == "v"}
    for r in verified:
        if r[0] in restored:
            r[2], r[13] = [], None
    # Reviewed cross-language duplicates, applied after retailer checks and before export.
    aliases = dict(merge_cards.ALIASES)
    merge_file = ROOT / "data/card_merges.json"
    merge_decisions = json.loads(merge_file.read_text(encoding="utf-8")) if merge_file.exists() else []
    by_merge_id = {r[0]: r for r in verified}
    for decision in merge_decisions:
        keep = by_merge_id[decision["keep"]]
        for rid in decision["remove"]:
            other = by_merge_id[rid]
            if any(keep[i] != other[i] for i in (1, 5, 8, 12, 16, 17, 18)):
                fail(f"card_merges: conflicting identity {rid}")
            if keep[11] and other[11] and keep[11] != other[11]:
                fail(f"card_merges: conflicting strength {rid}")
            if (rid in reviewed_na) != (keep[0] in reviewed_na):
                fail(f"card_merges: conflicting alcohol sections {rid}")
            keep[2] = list(dict.fromkeys(keep[2] + other[2]))
            keep[13] = max(filter(None, [keep[13], other[13]]), default=None)
            keep[14] += other[14]
            if keep[9] and other[9] and keep[9] != other[9]:
                keep[9], keep[10] = None, None
                keep[3] = re.sub(r",?\s*\d+(?:[.,]\d+)?\s*(?:мл|л|ml|l)(?![a-zа-я])", "", keep[3]).strip(" ,")
            elif keep[9] is None: keep[9] = other[9]
            volumes = merge_cards.VOLUMES.get(keep[0], set()) | merge_cards.VOLUMES.get(rid, set())
            merge_cards.VOLUMES[keep[0]] = volumes
            if len(volumes) > 1:
                keep[9], keep[10] = None, None
                keep[3] = re.sub(r",?\s*\d+(?:[.,]\d+)?\s*(?:мл|л|ml|l)(?![a-zа-я])", "", keep[3]).strip(" ,")
            if keep[11] is None: keep[11] = other[11]
            combined = dict(assessments[keep[15]])
            for field in ("scope", "caveats"):
                combined[field] = list(dict.fromkeys(combined.get(field, []) + assessments[other[15]].get(field, [])))
            combined["refs"] = list({(x["type"],x["url"]):x for x in combined["refs"] + assessments[other[15]]["refs"]}.values())
            assessments.append(combined)
            keep[15] = len(assessments)-1
            aliases[rid] = keep[0]
    for old in aliases:
        seen = {old}
        while aliases[old] in aliases:
            if aliases[old] in seen: fail(f'card_merges: alias cycle {old}')
            seen.add(aliases[old])
            aliases[old] = aliases[aliases[old]]
    verified = [r for r in verified if r[0] not in aliases]
    # Reviewed withdrawals affect only the named retailer, not vegan status.
    withdrawals_path = ROOT / 'data/retailer_withdrawals.json'
    withdrawals = json.loads(withdrawals_path.read_text(encoding='utf-8')) if withdrawals_path.exists() else []
    withdrawal_records = {r[0]: r for r in verified}
    for decision in withdrawals:
        rid = aliases.get(decision['id'], decision['id'])
        record = withdrawal_records.get(rid)
        network = decision['network']
        if record is None or network not in nets.items or not decision.get('reason'):
            fail(f'retailer_withdrawals: invalid decision {rid}')
        from datetime import date
        date.fromisoformat(decision['checked_at'])
        network_id = nets.items.index(network)
        if network_id not in record[2]:
            fail(f'retailer_withdrawals: absent retailer {rid}: {network}')
        record[2].remove(network_id)
        if not record[2]: record[13] = None
    # Retail decisions are per product: official non-alcoholic listings and shelf
    # observations remain valid even when a chain has no online alcohol catalogue.
    active_records = [r for r in verified if r[0] not in archived or r[0] in restored]
    archived_records = [r for r in verified if r[0] in archived and r[0] not in restored]
    meta["rows"]["verified_after_merge"] = len(active_records)
    meta["rows"]["archived"] = len(archived_records)
    meta["rows"]["with_retail_observations"] = sum(bool(r[2]) for r in active_records)
    meta["rows"]["without_retail_observations"] = sum(not r[2] for r in active_records)
    dump("meta.json", meta)
    price_path = ROOT / "data/price_levels.json"
    prices = json.loads(price_path.read_text(encoding="utf-8")) if price_path.exists() else {}
    for rid, correction in corrections.items():
        if correction.get('exclude'): prices.pop(rid, None)
    for old, new in aliases.items():
        if old in prices:
            if new not in prices or (prices[old]["observed_at"] or "") > (prices[new]["observed_at"] or ""):
                prices[new] = prices[old]
            del prices[old]
    by_id = {r[0]: r for r in verified}
    nonalcoholic = {}
    for rid, attrs in reviewed_na.items():
        final_id = aliases.get(rid, rid)
        if final_id not in by_id or not isinstance(attrs, dict) or set(attrs) - {"abv_max"}:
            fail(f"nonalcoholic: unknown card or fields {rid}")
        if cats.items[by_id[final_id][8]] not in {"Пиво", "Вино", "Игристое вино", "Сидр", "Джин", "Ром", "Виски", "Аперитив", "Водка", "Текила", "Ликёр", "Коктейль", "Медовуха"}:
            fail(f"nonalcoholic: not an alcohol alternative {rid}")
        if by_id[final_id][11] is not None and by_id[final_id][11] > 0.5:
            fail(f"nonalcoholic: alcoholic strength on card {rid}")
        if attrs.get("abv_max") is not None and (type(attrs["abv_max"]) not in (int, float) or not 0 <= attrs["abv_max"] <= 0.5):
            fail(f"nonalcoholic: invalid maximum strength {rid}")
        if final_id in nonalcoholic and nonalcoholic[final_id] != attrs:
            fail(f"nonalcoholic: conflicting merged attributes {rid}")
        nonalcoholic[final_id] = attrs
    from price_levels import ordinary_volume, category
    for rid, band in prices.items():
        required = {"level", "scale", "volume_ml", "observed_at"}
        if rid not in by_id or not required <= set(band) <= required | {"estimated_for_ml", "gift_set", "market_estimate"}:
            fail(f"price_levels: неизвестная карточка или лишние поля {rid}")
        if type(band["level"]) is not int or not 1 <= band["level"] <= 5:
            fail(f"price_levels: неверный уровень {rid}")
        expected = category(cats.items[by_id[rid][8]], bool(by_id[rid][18]), rid in nonalcoholic)
        estimated = band.get('estimated_for_ml')
        gift = band.get('gift_set', False)
        if 'market_estimate' in band and band['market_estimate'] is not True:
            fail(f"price_levels: invalid market estimate flag {rid}")
        if ('gift_set' in band and gift is not True) or (gift and estimated is not None):
            fail(f"price_levels: conflicting price basis {rid}")
        if type(band['volume_ml']) not in (int, float) or not 0 < band['volume_ml'] <= 30000:
            fail(f"price_levels: invalid observed volume {rid}")
        if estimated is not None:
            from price_levels import reference_volume
            if type(estimated) is not int or estimated != reference_volume(expected):
                fail(f"price_levels: invalid reference volume {rid}")
        if band["scale"] != expected or (not gift and not ordinary_volume(estimated or band["volume_ml"], expected, by_id[rid][3])):
            fail(f"price_levels: неверная шкала или объём {rid}")
        from datetime import date
        if band["observed_at"] is not None: date.fromisoformat(band["observed_at"])
    retailer_scope = json.loads((ROOT / "data/retailer_scope.json").read_text(encoding="utf-8"))
    delivery_only = retailer_scope["nonalcoholic_only"]
    for rec in verified:
        if any(nets.items[n] in delivery_only for n in rec[2]) and rec[0] not in nonalcoholic:
            fail(f"Магазин только с доставкой допустим лишь для б/а позиции: {rec[0]}")
    # Public post screenshots supplement reviewed sources on individual cards only.
    # Attach after merges. The same assessment may be shared by unrelated variants.
    post_sources = json.loads((ROOT / "data/card_posts.json").read_text(encoding="utf-8"))
    active_ids = {row[0] for row in active_records}
    for post in post_sources:
        match = re.fullmatch(r"https://t[.]me/([a-zA-Z0-9_]+)/([1-9][0-9]*)", post["url"])
        if not match or not post["channel"].strip() or not post["cards"]:
            fail("card_posts: invalid public post")
        image = f"images/{match[1]}-{match[2]}.webp"
        if not (OUT / image).is_file():
            fail(f"card_posts: missing screenshot {image}")
        ref = dict(type="Telegram", url=post["url"], channel=post["channel"], screenshot=image,
                   published_at=date.fromisoformat(post["published_at"]).isoformat())
        for rid in post["cards"]:
            if rid not in active_ids:
                fail(f"card_posts: unknown active product {rid}")
            row = by_id[rid]
            base = assessments[row[15]]
            if not any(x["type"] == "manufacturer" for x in base["refs"]) or ref in base["refs"]:
                fail(f"card_posts: missing producer source or duplicate post on {rid}")
            row[15] = len(assessments)
            assessments.append(dict(base, refs=[*base["refs"], ref]))
    # Attach a dated capture only to an existing reviewed URL on the specified cards.
    captures = json.loads((ROOT / "data/source_captures.json").read_text(encoding="utf-8"))
    seen_images = set()
    for shot in captures:
        filename = shot["file"]
        if (not re.fullmatch(r"[a-z0-9][a-z0-9-]*[.]webp", filename)
                or filename in seen_images or not shot["cards"]
                or len(set(shot["cards"])) != len(shot["cards"])):
            fail(f"source_captures: invalid screenshot {filename}")
        seen_images.add(filename)
        image = f"images/evidence/{filename}"
        image_path = OUT / image
        if not image_path.is_file() or image_path.read_bytes()[8:12] != b"WEBP":
            fail(f"source_captures: invalid file {image}")
        stamp = date.fromisoformat(shot["captured_at"]).isoformat()
        for rid in shot["cards"]:
            if rid not in active_ids:
                fail(f"source_captures: unknown product {rid}")
            row = by_id[rid]
            base = assessments[row[15]]
            links = [dict(x) for x in base["refs"]]
            match = [x for x in links if x["url"] == shot["url"] and (x["type"] in ("manufacturer", "Barnivore")
                     or (x["type"] == "VeganRussian" and x["url"].startswith("https://veganrussian.ru/")))]
            if len(match) != 1 or "screenshot" in match[0] or not shot["url"].startswith("https://"):
                fail(f"source_captures: link mismatch on {rid} for {filename}")
            match[0].update(screenshot=image, captured_at=stamp)
            row[15] = len(assessments)
            assessments.append(dict(base, refs=links))
    # Каждый файл включает только обоснования своих карточек.
    # Порядок индексов локален для выгрузки, исходные записи остаются неизменными.
    from urllib.parse import urlsplit

    def public_section(rows):
        used = sorted({row[15] for row in rows})
        if any(index < 0 or index >= len(assessments) for index in used):
            fail("у карточки отсутствует обоснование")
        for index in used:
            for ref in assessments[index]["refs"]:
                url = ref.get("url")
                if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f\x7f]", url):
                    fail(f"некорректная ссылка в обосновании {index}")
                if ref.get("type") == "producer_reply":
                    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.html", url) or not (OUT / url).is_file():
                        fail(f"producer_reply: invalid local page in assessment {index}")
                    continue
                try:
                    parsed = urlsplit(url)
                    valid = (parsed.scheme == "https" and parsed.hostname and "." in parsed.hostname
                             and parsed.username is None and parsed.port in (None, 443))
                except ValueError:
                    valid = False
                if not valid:
                    fail(f"требуется HTTPS-ссылка на внешний источник в обосновании {index}")
        index_map = {old: new for new, old in enumerate(used)}
        records = [row[:15] + [index_map[row[15]]] + row[16:] for row in rows]
        return {"records": records, "assessments": [assessments[index] for index in used]}

    current = public_section(active_records)
    past = public_section(archived_records)
    dump("verified.json", {**current, "aliases": aliases,
                           "label_names": {rid: label for rid, label in label_names.items() if rid in active_ids},
                           "nonalcoholic_only_networks": delivery_only,
                           "nonalcoholic": {rid: a for rid, a in nonalcoholic.items() if rid in active_ids},
                           "price_levels": {rid: band for rid, band in prices.items() if rid not in archived
                                            and (by_id[rid][2] or (rid in nonalcoholic and band.get("market_estimate")))}})
    dump("archive.json", {**past, "price_levels": {}, "archived": archived,
                          "nonalcoholic_only_networks": delivery_only,
                          "nonalcoholic": {rid: a for rid, a in nonalcoholic.items() if rid in {r[0] for r in archived_records}}})
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    brew = ROOT / "data" / "ru_breweries.json"
    dump("breweries.json", json.loads(brew.read_text(encoding="utf-8"))["breweries"] if brew.exists() else [])

    for rec in verified:
        if re.search(r"₽|руб\.?(?:\s|$)|В корзину|Цена за ", rec[3]):
            fail("в названии осталась цена")

    from search_pages import write_search_pages
    search_urls = write_search_pages(OUT)

    # Финальная проверка: в публикуемых файлах нет ссылок, кроме разрешённых источников.
    allowed = {ref["url"] for group in (current, past) for a in group["assessments"] for ref in a["refs"]}
    # Пивоварни: допускаются только ссылки на записи VeganRussian.
    for b in (json.loads(brew.read_text(encoding="utf-8"))["breweries"] if brew.exists() else []):
        if not b["url"].startswith("https://"):
            fail("ru_breweries.json: ссылка на источник должна быть https")
        allowed.add(b["url"])
    allowed |= {"https://veganrussian.ru/", "https://www.barnivore.com/", "https://www.barnivore.com/terms", "http://www.w3.org/2000/svg"}
    # Manufacturer catalogues linked from the reviewed producer summaries.
    allowed.update({"https://www.alliance1892.ru/collections/", "https://www.nivaspb.ru/catalog/liker/"})
    allowed |= search_urls
    allowed.add("https://t.me/okleikawin")  # Project channel supplied by the owner.
    allowed_files = {".html", ".js", ".css", ".json", ".woff2", ".svg", ".webp", ".txt", ".xml", ""}

    def check_file(f):
        rel = f.relative_to(OUT)
        privacy_guard.enforce(rel, privacy_guard.file_issue(rel))
        if f.is_symlink():
            fail("символическая ссылка в сборке")
        if f.is_dir():
            return
        if not f.suffix and rel.as_posix() not in {".nojekyll", "CNAME"}:
            fail("неизвестный файл без расширения в сборке")
        if f.suffix not in allowed_files and f != OUT / "favicon.ico":
            fail(f"неожиданный файл в публикации: {f.relative_to(OUT)}")
        if f.suffix in {".json", ".html", ".js", ".css", ".svg", ".txt", ".xml", ""}:
            text = f.read_text(encoding="utf-8")
            privacy_guard.enforce(rel, privacy_guard.issue(text, rel.as_posix() == "method.html"))
            for url in re.findall(r"https?://[^\s\"'<>)`]+", text):
                if url not in allowed and not url.startswith("https://github.com/"):
                    fail(f"{f.name}: неожиданная ссылка. Значение скрыто.")

    # Check every finished file on disk. Overlap the many small reads on Windows.
    with ThreadPoolExecutor(max_workers=6) as pool:
        for _ in pool.map(check_file, OUT.rglob("*")):
            pass

    print(f"Снимок {meta['as_of']}: решений {len(data['verified'])} -> {len(verified)} записей; "
          f"сетей с решениями {len(nets.items)}; российское производство исключено: {skipped_ru}; "
          f"без однозначного ответа исключено: {skipped['unclear']}; "
          f"пересмотрено решений: {len(used_overrides)}; из сводного каталога сетей: {extra_count}; снято по правилам производителей: {dropped_by_rule}; страна по производителю: {filled_country}; признаки вина из другой сети: {filled_from_other}.")


if __name__ == "__main__":
    main()
