"""Search surfaces must preserve public evidence and expose every active record."""
import json
import re
from html import unescape
from pathlib import Path
from xml.etree import ElementTree as ET
from search_pages import BASE, page_name, json_script

OUT = Path(__file__).resolve().parents[1] / "_site"
data = json.loads((OUT / "data/verified.json").read_text(encoding="utf-8"))
export = json.loads((OUT / "data/catalog.json").read_text(encoding="utf-8"))
records = {r[0]: r for r in data["records"]}
summaries = json.loads((OUT / "data/meta.json").read_text(encoding="utf-8"))["reply_summaries"]
assert summaries.keys() <= records.keys()
assert {r["id"] for r in export["records"]} == records.keys()
sitemap = ET.parse(OUT / "sitemap.xml")
urls = [el.text for el in sitemap.findall(".//{*}loc")]
assert len(urls) == len(set(urls))
assert BASE in urls and BASE + "index.html" not in urls
assert sitemap.getroot().tag == "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset"
assert len(urls) <= 50000 and (OUT / "sitemap.xml").stat().st_size <= 50 * 1024 * 1024
drink_urls = {item["url"] for item in export["records"]}
for name, expected in (("sitemap-drinks.txt", drink_urls), ("sitemap-pages.txt", set(urls) - drink_urls)):
    raw = (OUT / name).read_bytes()
    lines = raw.decode("utf-8").splitlines()
    assert 0 < len(lines) == len(set(lines)) <= 50000 and set(lines) == expected
    assert raw.endswith(b"\n") and len(raw) <= 50 * 1024 * 1024
    assert all(url.startswith(BASE) and url.isascii() and not re.search(r"[\s?#]", url) for url in lines)
assert (OUT / "favicon.ico").read_bytes()[:4] == b"\x00\x00\x01\x00"
for previous, current in data['aliases'].items():
    if current not in records:
        continue
    alias = page_name(previous)
    target = page_name(current)
    redirect = (OUT / alias).read_text(encoding="utf-8")
    assert BASE + alias not in urls and 'content="noindex"' in redirect
    assert f'rel="canonical" href="{BASE}{target}"' in redirect
    assert f'content="0;url={target}"' in redirect and f'href="{target}"' in redirect
    assert f'location.replace("{target}" + location.search + location.hash)' in redirect
for filename, heading in [('index.html', 'алкогольных'), ('nonalcoholic.html', 'безалкогольных')]:
    entry = (OUT / filename).read_text(encoding="utf-8")
    assert re.search(r'<script src="age\.js(?:\?[^"]*)?"></script>', entry)
    assert '<link rel="alternate" type="application/json" href="data/catalog.json"' in entry
    text_page = re.search(r'<main\b[^>]*><noscript>(.*?)</noscript>', entry, re.S).group(1)
    assert f'Веганский статус {heading} напитков' in text_page and '18+' in text_page
    assert text_page.index('18+') < text_page.index('<details><summary>Мне есть 18 лет.')
    menu = re.search(r'</summary>(.*?)</details>', text_page, re.S).group(1)
    for link in ['catalog.html', 'nonalcoholic-catalog.html', 'method.html', 'producers.html', 'beer.html']:
        assert f'href="{link}"' in menu and (OUT / link).is_file()
    assert '<script' not in text_page
# Two pairs have identical names but different strengths. Preserve their original names in JSON.
variants = {'av-561611': '14%', 'av-561612': '12,5%', 'av-184967': '14%', 'av-505007': '11,5%'}
catalog_links = set()
for p in OUT.glob("catalog*.html"):
    catalog_links.update(re.findall(r'href="(drink-[^"?]+\.html)', p.read_text(encoding="utf-8")))
na_links = set()
for p in OUT.glob('nonalcoholic-catalog*.html'):
    na_links.update(re.findall(r'href="(drink-[^"?]+\.html)', p.read_text(encoding='utf-8')))
assert na_links == {page_name(rid) for rid in data['nonalcoholic']}
assert not catalog_links & na_links
assert catalog_links | na_links == {page_name(rid) for rid in records}
for item in export["records"]:
    row = records[item["id"]]
    a = data["assessments"][row[15]]
    assert item["status"] == a["status"]
    if a["refs"]:
        assert row[0] not in summaries
    else:
        assert summaries.get(row[0], []) == [ref["url"].removeprefix(BASE) for ref in item["sources"]]
        for ref in item["sources"]:
            assert ref["url"].startswith(BASE)
            evidence = (OUT / ref["url"].removeprefix(BASE)).read_text(encoding="utf-8")
            assert f'?id={item["id"]}"' in evidence
    assert item["assessment"] == {k: a[k] for k in ("rationale", "scope", "identity", "packaging", "caveats", "evidence_date", "evidence_date_precision", "reviewed_at") if k in a}
    html = (OUT / page_name(row[0])).read_text(encoding="utf-8")
    visible = unescape(re.sub(r"<script\b.*?</script>", "", html, flags=re.S))
    assert row[3] in visible
    if row[0] in variants:
        heading = row[3] + ' ' + variants[row[0]]
        assert item["name"] == row[3]
        assert f'<h1>{heading}</h1>' in visible and f'<title>{heading} — ' in visible
        assert f'<meta name="description" content="{heading} — ' in visible
    maximum = data['nonalcoholic'].get(row[0], {}).get('abv_max')
    if maximum is not None:
        assert item["abv_max"] == maximum
        assert f"до {maximum:g}".replace(".", ",") in visible
    assert item["abv"] == row[11]
    directory = 'nonalcoholic.html' if row[0] in data['nonalcoholic'] else './'
    assert f'href="{directory}?id={row[0]}"' in html
    if not item["sources"]:
        assert "Публичная ссылка на исходный ответ отсутствует." in visible
    for key in ("rationale", "scope", "identity", "packaging", "caveats", "evidence_date", "reviewed_at"):
        values = a.get(key) or []
        if isinstance(values, str):
            values = [values]
        assert all(v in visible for v in values), (row[0], key)
    assert item["url"] in urls
    assert all(ref["url"] in visible for ref in item["sources"])
    schemas = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    assert len(schemas) == 1
    graph = json.loads(schemas[0])["@graph"]
    assert graph[0]["citation"] == [ref["url"] for ref in item["sources"]]
    assert graph[0]["url"] == item["url"]
    if row[0] in variants:
        assert graph[0]["name"].startswith(heading + ' — ')
    assert "offers" not in schemas[0] and "aggregateRating" not in schemas[0]
for url in urls:
    path = OUT / (url.removeprefix(BASE) or "index.html")
    html = path.read_text(encoding="utf-8")
    assert html.count('rel="canonical"') == 1
    assert f'rel="canonical" href="{url}"' in html
    assert 'name="description"' in html, path.name
    assert 'noindex' not in html
assert "User-agent: *\nAllow: /" in (OUT / "robots.txt").read_text()
assert BASE + "sitemap.xml" in (OUT / "robots.txt").read_text()
beer = unescape((OUT / "beer.html").read_text(encoding="utf-8").split("<script>")[0])
for brewery in json.loads((OUT / "data/breweries.json").read_text(encoding="utf-8")):
    assert brewery["name"] in beer and brewery["url"] in beer
assert "</script>" not in json_script({"name": "</script><script>alert(1)</script>"})
try:
    page_name("../private")
    raise AssertionError("Unsafe ID accepted")
except ValueError:
    pass
print(f"Search: {len(records)} source-faithful cards; {len(urls)} sitemap URLs; all records linked; valid JSON-LD.")
