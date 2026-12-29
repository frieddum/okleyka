"""Search-readable pages generated exclusively from the public, filtered export."""
import json
import re
from collections import Counter
from html import escape, unescape
from urllib.parse import urljoin
from xml.etree.ElementTree import Element, SubElement, tostring

BASE = "https://okleika.win/"
SCHEMA = "https://schema.org"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
TITLE = "Оклейка — справочник веганского статуса алкоголя"
DESCRIPTION = "Веганский статус вина, пива и крепких напитков: основания решений, даты и источники. Ответы производителей и проверенные записи справочников."
STATUS = {"v": "Веганское", "n": "Невеганское"}
SOURCE_LABELS = {"producer_reply": "Ответ производителя", "manufacturer": "Сайт производителя", "retailer": "Описание товара в магазине"}


def json_script(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def page_name(rid):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", rid):
        raise ValueError("Unsafe public card ID")
    return f"drink-{rid}.html"


def section(label, values):
    if not values:
        return ""
    if isinstance(values, str):
        values = [values]
    return f"<section><h2>{escape(label)}</h2>" + "".join(f"<p>{escape(str(v))}</p>" for v in values) + "</section>"


def price_badge(band, bottle_ml):
    """Match the symbols and package qualifiers in site/price-format.js without JS."""
    if not band:
        return ""
    ml = band["volume_ml"]
    estimate = band.get("estimated_for_ml")
    approximate = band.get("market_estimate") and not estimate
    label = ("Ориентировочный " if approximate else "") + f'Ценовой уровень {band["level"]} из 5'
    symbols = ("≈ " if approximate else "") + "$" * band["level"]
    size = ""
    if estimate:
        size = f" · ≈ {estimate:g} мл"
    elif band.get("gift_set"):
        size = " · набор"
    elif (bottle_ml is not None and bottle_ml != ml) or ml < 330 or (band["scale"] in ("wine", "na_wine") and ml == 375):
        size = f" · {ml:g} мл"
    return f' <span class="price-band" aria-label="{label}{size}">{symbols}{size}</span>'


def post_figure(ref):
    image = escape(ref["screenshot"], quote=True)
    telegram = ref["type"] == "Telegram"
    day = ref["published_at"] if telegram else ref["captured_at"]
    label = ref["channel"] if telegram else ("Сайт производителя" if ref["type"] == "manufacturer" else ref["type"])
    caption = "Пост в Telegram" if telegram else "Снимок страницы"
    return (
        f'<figure class="post-proof"><a href="{image}" target="_blank" rel="noopener" tabindex="-1" aria-hidden="true">'
        f'<img src="{image}" alt="" loading="lazy"></a><figcaption>'
        f'<a href="{escape(ref["url"], quote=True)}" target="_blank" rel="noopener nofollow">{escape(label)}</a>'
        f'<span><span>{caption}</span> · <time datetime="{day}">{".".join(day.split("-")[::-1])}</time></span>'
        f'<a href="{image}" target="_blank" rel="noopener">Открыть скриншот</a></figcaption></figure>'
    )


def write_search_pages(out):
    """Returns the exact extra URL allowlist required by generated artifacts."""
    data = json.loads((out / "data/verified.json").read_text(encoding="utf-8"))
    meta = json.loads((out / "data/meta.json").read_text(encoding="utf-8"))
    dicts = meta["dicts"]
    records = sorted(data["records"], key=lambda r: (r[3].casefold(), r[0]))
    template = (out / "method.html").read_text(encoding="utf-8")
    template = template.replace('href="method.html" aria-current="page"', 'href="method.html"')
    # Distinguish same-name versions without changing the product names in the public data.
    name_counts = Counter(r[3].casefold() for r in records)
    labels = {}
    public = []
    # Some older direct replies have no refs in the compact export. Recover only
    # from the published producer pages that explicitly link this exact card ID.
    reply_pages = {}
    for path in out.glob("*.html"):
        source_html = path.read_text(encoding="utf-8")
        for rid in re.findall(r'href="\./\?id=([^"&]+)', source_html):
            reply_pages.setdefault(rid, []).append(BASE + path.name)

    # Write generated pages once, after adding the canonical URL and schema.
    generated = {}
    reply_summaries = {}

    def save(name, title, description, body):
        html = re.sub(r"<title>.*?</title>", lambda _: f"<title>{escape(title)}</title>", template, count=1, flags=re.S)
        html = re.sub(r'<meta name="description" content="[^"]*">', lambda _: f'<meta name="description" content="{escape(description, quote=True)}">', html, count=1)
        html = re.sub(r'<main\b.*?</main>', lambda _: f'<main class="wrap" id="main"><article class="prose search-page">{body}</article></main>', html, count=1, flags=re.S)
        # method.html has page-specific scripts after main; keep only the shared assets.
        html = re.sub(r"<script\b(?![^>]*\bsrc=)[^>]*>.*?</script>", "", html, flags=re.S)
        generated[out / name] = html

    def lookup(key, i):
        return dicts[key][i] if i >= 0 else None

    for r in records:
        a = data["assessments"][r[15]]
        name = page_name(r[0])
        url = BASE + name
        status = STATUS[r[1]]
        refs = [{"type": ref["type"], "url": urljoin(BASE, ref["url"])} for ref in a.get("refs", [])]
        for source, original in zip(refs, a.get("refs", [])):
            if original.get("captured_at"):
                source.update(screenshot=urljoin(BASE, original["screenshot"]), captured_at=original["captured_at"])
        if not refs:
            refs = [{"type": "producer_reply", "url": u} for u in reply_pages.get(r[0], [])]
            # An already published summary is not a link to the original letter.
            if refs:
                reply_summaries[r[0]] = [ref["url"].removeprefix(BASE) for ref in refs]
        facts = {
            "Бренд": lookup("brands", r[4]), "Производитель": lookup("producers", r[5]),
            "Страна": lookup("countries", r[6]), "Вид": lookup("categories", r[8]),
            "Объём, мл": r[9], "Крепость, %": r[11], "Урожай": r[12],
            "Цвет": r[16], "Сахар": r[17],
        }
        if r[18]:
            facts["Вид"] = "Игристое вино"
        maximum = data.get("nonalcoholic", {}).get(r[0], {}).get("abv_max")
        if r[0] in data.get("nonalcoholic", {}):
            facts["Безалкогольный аналог"] = "Да"
            if maximum is not None:
                facts["Крепость, %"] = f"до {maximum:g}".replace(".", ",")
        heading = r[3]
        if (name_counts[heading.casefold()] > 1 and maximum is None
                and isinstance(r[11], (int, float)) and '%' not in heading):
            strength = f"{r[11]:g}".replace(".", ",")
            heading += f" {strength}%"
        labels[r[0]] = heading
        desc = f'{heading} — {status.lower()}. {a.get("rationale") or "Основание и область действия решения — в карточке."}'
        is_na = r[0] in data.get("nonalcoholic", {})
        catalog = 'nonalcoholic-catalog.html' if is_na else 'catalog.html'
        label = 'Безалкогольные аналоги' if is_na else 'Все напитки'
        body = f'<p><a data-lang-link href="{catalog}">{label}</a></p><h1>{escape(heading)}</h1>'
        badge = price_badge(data["price_levels"].get(r[0]), r[9])
        body += f'<p><span class="pill st st-{r[1]}">{status}</span>{badge}</p>'
        body += section("Почему", a.get("rationale"))
        body += '<dl class="kv">' + "".join(f"<dt>{escape(k)}</dt><dd>{escape(str(v))}</dd>" for k, v in facts.items() if v is not None) + "</dl>"
        for label, key in [("Область действия", "scope"), ("Идентичность напитка", "identity"), ("Упаковка", "packaging"), ("Ограничения", "caveats")]:
            body += section(label, a.get(key))
        body += section("Дата подтверждения источника", a.get("evidence_date"))
        body += section("Дата проверки записи", a.get("reviewed_at"))
        body += "<h2>Источники</h2><ul>" + "".join(f'<li><a href="{escape(ref["url"], quote=True)}">{escape(SOURCE_LABELS.get(ref["type"], ref["type"]))} — {escape(ref["url"])}</a></li>' for ref in refs if ref["type"] != "Telegram") + "</ul>"
        body += "".join(post_figure(ref) for ref in a["refs"] if ref.get("screenshot"))
        if not refs:
            body += '<p>Публичная ссылка на исходный ответ отсутствует.</p>'
        if r[2]:
            body += section("Замечен в продаже", [lookup("networks", n) for n in r[2]])
            body += section("Дата проверки каталога магазина", r[13])
        body += '<p><a data-lang-link href="method.html">Как устроен справочник</a></p>'
        directory = 'nonalcoholic.html' if is_na else './'
        body += f'<p><a data-lang-link href="{directory}?id={escape(r[0])}">Открыть в справочнике с фильтрами</a></p>'
        save(name, f"{heading} — {status.lower()} | Оклейка", desc, body)
        public.append({
            "id": r[0], "url": url, "name": r[3], "status": a["status"],
            "brand": facts["Бренд"], "producer": facts["Производитель"],
            "country": facts["Страна"], "category": facts["Вид"],
            "volume_ml": r[9], "abv": r[11], "vintage": r[12],
            "nonalcoholic": is_na,
            **({"abv_max": maximum} if maximum is not None else {}),
            "assessment": {k: a[k] for k in ("rationale", "scope", "identity", "packaging", "caveats", "evidence_date", "evidence_date_precision", "reviewed_at") if k in a},
            "sources": refs,
            "retail_observations": {"networks": [lookup("networks", n) for n in r[2]], "checked_at": r[13]},
        })

    # Crawlable pagination, bounded page size, all records reachable from ordinary links.
    size = 100
    for is_na in (False, True):
        subset = [x for x in public if x['nonalcoholic'] == is_na]
        prefix = 'nonalcoholic-catalog' if is_na else 'catalog'
        label = 'Безалкогольные аналоги' if is_na else 'Все напитки'
        count = max(1, (len(subset) + size - 1) // size)
        def catalog_name(i):
            return f"{prefix}.html" if i == 1 else f"{prefix}-{i}.html"
        for i in range(1, count + 1):
            items = subset[(i - 1) * size:i * size]
            links = "".join(f'<li><a data-lang-link href="{escape(x["url"].removeprefix(BASE))}">{escape(labels[x["id"]])}</a> — {STATUS["v" if x["status"] == "vegan" else "n"]}</li>' for x in items)
            pager = '<nav aria-label="Страницы каталога">' + " · ".join(f'<a data-lang-link href="{catalog_name(j)}">{j}</a>' if j != i else f'<strong aria-current="page">{j}</strong>' for j in range(1, count + 1)) + "</nav>"
            save(catalog_name(i), f"{label} — страница {i} | Оклейка", f"Напитки с проверенным веганским статусом, страница {i}. Основания, ограничения и ссылки на источники.", f"<h1>{label}</h1><p>Страница {i} / {count}</p><ul>{links}</ul>{pager}")

    # Expose this path to people and crawlers, without changing existing filter behavior.
    for filename in ("index.html", "nonalcoholic.html"):
        path = out / filename
        html = path.read_text(encoding="utf-8")
        catalog = 'nonalcoholic-catalog.html' if filename == 'nonalcoholic.html' else 'catalog.html'
        # A text browser gets a real entry point, with an explicit 18+ acknowledgement.
        # The regular interface and its age.js prompt are unchanged when scripting is on.
        html = html.replace("</head>",
            '<link rel="alternate" type="application/json" href="data/catalog.json" title="Оклейка — данные справочника">\n'
            '<noscript><style>#searchbar,#list-view,.catalog-access{display:none}</style></noscript>\n</head>', 1)
        if filename == "index.html":
            heading = "Веганский статус алкогольных напитков"
            intro = "В «Оклейке» можно проверить вино, пиво, сидр и крепкие напитки. Для каждой позиции мы объясняем, как состав и способ производства влияют на её веганский статус."
        else:
            heading = "Веганский статус безалкогольных напитков"
            intro = "Здесь собраны безалкогольные аналоги пива, вина и других напитков. Сверьте название, крепость и производителя на этикетке с карточкой. У разных версий одного напитка состав может отличаться."
        fallback = (
            '<noscript><article class="prose">'
            f'<h1>{heading}</h1><p>{intro}</p>'
            '<p>В карточках указаны основания проверки и границы действия ответа. Если напитка в списке нет, его статус неизвестен.</p>'
            '<p><strong>18+. Справочник предназначен только для совершеннолетних. Чрезмерное употребление алкоголя вредит вашему здоровью.</strong></p>'
            '<details><summary>Мне есть 18 лет. Открыть разделы</summary>'
            '<nav aria-label="Разделы справочника"><ul>'
            '<li><a href="catalog.html">Алкогольные напитки</a></li>'
            '<li><a href="nonalcoholic-catalog.html">Безалкогольные напитки</a></li>'
            '<li><a href="method.html">Как мы проверяем напитки</a></li>'
            '<li><a href="producers.html">Ответы производителей</a></li>'
            '<li><a href="beer.html">Ответы российских производителей пива и сидра</a></li>'
            '</ul></nav></details></article></noscript>')
        html = re.sub(r"<main\b[^>]*>", lambda m: m.group() + fallback, html, count=1)
        html = html.replace("</main>", f'<p class="catalog-access"><a data-lang-link href="{catalog}">Все напитки с источниками</a></p>\n</main>', 1)
        if filename == "index.html":
            html = re.sub(r"<title>.*?</title>", f"<title>{TITLE}</title>", html, count=1)
            html = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{DESCRIPTION}">', html, count=1)
            html = html.replace('<section aria-labelledby="count" id="results-col">', '<section aria-labelledby="count" id="results-col"><h1 class="visually-hidden">Справочник веганского статуса алкоголя</h1>')
        path.write_text(html, encoding="utf-8")

    # Russian breweries also had no source text without JavaScript.
    breweries = json.loads((out / "data/breweries.json").read_text(encoding="utf-8"))
    brew_html = '<ul class="brew-list">' + "".join(
        f'<li><p class="brew-name"><b>{escape(b["name"])}</b> {escape(b.get("city") or "")}</p><p>{escape(b.get("note") or "")}</p><p><a href="{escape(b["url"], quote=True)}">Ответ пивоварни</a> {escape(b.get("date") or "")}</p></li>'
        for b in breweries) + "</ul>"
    path = out / "beer.html"
    html = path.read_text(encoding="utf-8").replace('<div id="breweries"><p>Загружаю…</p></div>', f'<div id="breweries">{brew_html}</div>')
    path.write_text(html, encoding="utf-8")

    (out / "data/catalog.json").write_text(json.dumps({
        "name": "Оклейка", "url": BASE, "methodology": BASE + "method.html",
        "description": DESCRIPTION, "records": public,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    meta["reply_summaries"] = reply_summaries
    (out / "data/meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    public_by_url = {x["url"]: x for x in public}
    allowed = {SCHEMA, NS, BASE + "#website", BASE + "#organization"}
    pages = sorted(set(out.glob("*.html")) | generated.keys())
    for path in pages:
        url = BASE + ("" if path.name == "index.html" else path.name)
        allowed.add(url)
        html = generated.pop(path) if path in generated else path.read_text(encoding="utf-8")
        title = unescape(re.search(r"<title>(.*?)</title>", html, re.S).group(1))
        match = re.search(r'<meta name="description" content="([^"]*)">', html)
        description = unescape(match.group(1)) if match else title + ". Веганский статус, опубликованные подтверждения и область действия решений в справочнике Оклейка."
        if not match:
            html = html.replace("</head>", f'<meta name="description" content="{escape(description, quote=True)}">\n</head>', 1)
        page = {"@type": "WebPage", "@id": url, "url": url, "name": title, "description": description,
                "inLanguage": "ru", "isPartOf": {"@id": BASE + "#website"}}
        if url in public_by_url:
            item = public_by_url[url]
            page["citation"] = [ref["url"] for ref in item["sources"]]
            page["about"] = {"@type": "Thing", "name": item["name"], "identifier": item["id"]}
        graph = [page, {"@type": "WebSite", "@id": BASE + "#website", "url": BASE,
                       "name": "Оклейка", "alternateName": "Okleika",
                       "publisher": {"@id": BASE + "#organization"}},
                 {"@type": "Organization", "@id": BASE + "#organization", "name": "Оклейка", "url": BASE}]
        tags = f'<link rel="canonical" href="{url}">\n<link rel="describedby" href="llms.txt">\n'
        tags += f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="Оклейка">\n<meta property="og:url" content="{url}">\n'
        tags += f'<meta property="og:title" content="{escape(title, quote=True)}">\n<meta property="og:description" content="{escape(description, quote=True)}">\n'
        tags += '<script type="application/ld+json">' + json_script({"@context": SCHEMA, "@graph": graph}) + "</script>\n"
        html = html.replace("</head>", tags + "</head>", 1)
        path.write_text(html, encoding="utf-8")

    # Bookmarks to the standalone HTML version must survive a merge as well as ?id= links.
    # Do this after building the page list, so an alias never becomes a second search result.
    current_ids = {row[0] for row in records}
    for previous, current in data.get("aliases", {}).items():
        if current not in current_ids:
            continue
        target = page_name(current)
        redirect = out / page_name(previous)
        if redirect.exists():
            raise ValueError(f"Redirect would overwrite an active page: {previous}")
        redirect.write_text(
            '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>Карточка переехала — Оклейка</title><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="{BASE}{target}">'
            f'<script>location.replace("{target}" + location.search + location.hash)</script>'
            f'<noscript><meta http-equiv="refresh" content="0;url={target}"></noscript>'
            f'</head><body><a href="{target}">Открыть карточку напитка</a></body></html>',
            encoding="utf-8")

    root = Element("urlset", xmlns=NS)
    # Keep one complete XML sitemap. Text maps allow separate diagnostics of
    # discovery of directory pages and individual records in Search Console.
    text_maps = {"sitemap-pages.txt": [], "sitemap-drinks.txt": []}
    for path in pages:
        url = BASE + ("" if path.name == "index.html" else path.name)
        SubElement(SubElement(root, "url"), "loc").text = url
        name = "sitemap-drinks.txt" if url in public_by_url else "sitemap-pages.txt"
        text_maps[name].append(url)
    for name, addresses in text_maps.items():
        (out / name).write_bytes("".join(url + "\n" for url in addresses).encode("utf-8"))
    (out / "sitemap.xml").write_bytes(tostring(root, encoding="utf-8", xml_declaration=True))
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    (out / "llms.txt").write_text(
        "# Оклейка / Okleika\n\n"
        "> Independent reference for the vegan status of alcoholic drinks and alcohol-free alternatives. "
        "Records include evidence, source dates, scope and limitations. The site is not a shop.\n\n"
        "## Sources and scope\n\n"
        "Vegan status, retail availability and price are separate facts. A record is not confirmation of every vintage, batch, market or licensed producer. "
        "Evidence dates can be historical; a review date is not a new manufacturer confirmation. "
        "Absence from the catalogue does not establish a drink's status. "
        "For a specific drink, the permanent record URL and its linked evidence provide the citable source.\n\n"
        f"- [Methodology]({BASE}method.html): how decisions and sources are evaluated.\n"
        f"- [Alcoholic drinks]({BASE}catalog.html): paginated HTML directory, readable without JavaScript.\n"
        f"- [Alcohol-free drinks]({BASE}nonalcoholic-catalog.html): separate HTML directory with sources.\n"
        f"- [Producer responses]({BASE}producers.html): published manufacturer confirmations and their scope.\n"
        f"- [Russian beer and cider]({BASE}beer.html): brewery-level source records.\n"
        f"- [Structured catalogue]({BASE}data/catalog.json): public records with named fields, permanent URLs and sources.\n"
        f"- [Sitemap]({BASE}sitemap.xml): canonical HTML pages.\n",
        encoding="utf-8")
    allowed |= {BASE + "sitemap.xml", BASE + "data/catalog.json"}
    allowed |= {ref["url"] for item in public for ref in item["sources"]}
    allowed |= {ref["screenshot"] for item in public for ref in item["sources"] if "screenshot" in ref}
    return allowed
