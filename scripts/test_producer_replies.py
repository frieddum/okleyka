"""Scope, privacy and publication checks for direct producer replies."""
import copy
import json
import re
import sys
from pathlib import Path
from privacy_guard import private_reference
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from producer_replies import load_replies, render_directory

source = ROOT / "data/producer_replies.json"
original = json.loads(source.read_text(encoding="utf-8"))
loaded = load_replies(source, ROOT / "site")
data = json.loads((ROOT / "_site/data/verified.json").read_text(encoding="utf-8"))
rows = {r[0]: r for r in data["records"]}
bosio = [i for i in loaded["items"] if i["reply_id"] == "bosio-2026-12-28"]
assert len(loaded["items"]) - len(bosio) == 266
assert len(bosio) == 176
assert sum(bool(i["chains"]) for i in bosio) == 38
assert all(i["id"] in data["price_levels"] for i in bosio if i["chains"])
assert all(i["status"] == "vegan" for i in bosio)
assert all((i["id"] in data["nonalcoholic"]) == (i["id"] == "na-bruni-zero-sparkling") for i in bosio)
ararat = [i for i in loaded["items"] if i["id"].startswith("reply-ararat-")]
assert len(ararat) == 25
assert sum(i["status"] == "vegan" for i in ararat) == 24
ararat_retail = [i for i in ararat if i["chains"]]
assert len(ararat_retail) == 15
assert all(i["id"] in data["price_levels"] for i in ararat_retail)
assert rows["reply-ararat-honey"][1] == "n"
assert rows["reply-ararat-3-stars"][3] != rows["reply-ararat-5-stars"][3]
ararat_page = (ROOT / "_site/ararat.html").read_text(encoding="utf-8")
assert "distillate derived from natural Armenian honey" in ararat_page
# JSON-LD reserves these keys; no other @ is allowed, including in JSON values.
privacy_page = re.sub(r'"@(context|type|id|graph)"\s*:', '"schema-key":', ararat_page)
assert not re.search(r"@|mail\.google|signitic", privacy_page)
assert not private_reference(privacy_page)
for item in loaded["items"]:
    row = rows[item["id"]]
    assessment = data["assessments"][row[15]]
    assert row[1] == {"vegan": "v", "nonvegan": "n"}[item["status"]]
    assert assessment["evidence_date"] == item["evidence_date"]
    if item["reply_id"].startswith("pjk-"):
        assert row[3].startswith("Peter Jakob Kühn ")
        assert row[9] == 750 and row[11] and row[16:18] == ["Белое", "Сухое"]
        assert assessment["refs"] == [{"type": "producer_reply", "url": "peter-jakob-kuehn.html"}]
    elif item["reply_id"].startswith("ararat-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "ararat.html"}]
    elif item["reply_id"].startswith("bash-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "bashspirt.html"}]
    elif item["reply_id"].startswith("myskhako-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "myskhako.html"}]
    elif item["reply_id"].startswith("gaia-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "gaia-wines.html"}]
        assert assessment["reviewed_at"] == "2026-11-15"
    elif item["reply_id"].startswith("alpha-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "alpha-estate.html"}]
    elif item["reply_id"].startswith("cert-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "chadwick-vlabel-2026.html"}]
        assert item["product_scope"][0] in assessment["scope"]
    elif item["reply_id"].startswith("alliance-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "alliance-1892.html"}]
    elif item["reply_id"].startswith("niva-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "niva.html"}]
    elif item["reply_id"].startswith("ragnaud-"):
        assert assessment["refs"] == [{"type": "producer_reply", "url": "ragnaud-sabourin.html"}]
    else:
        assert assessment["refs"] == []
assert rows["reply-pjk-quarzit-2016"][12] == 2016
assert rows["reply-kkz-lezginka-brandy"][8] != rows["reply-kkz-lezginka-kv"][8]
assert len(rows["reply-tat-bugulma"][2]) == 10
assert len([r for r in rows.values() if r[0].startswith("reply-tat-")]) == 20
assert len([i for i in loaded['items'] if i['reply_id']=='tat-other-2026-10-26']) == 14
for suffix in ('19a1fb1ae34a', '62b4d44330f7'):
    row = rows['reply-tat-' + suffix]
    assert row[1] == 'n'
    assert data['assessments'][row[15]]['refs'][0]['type'] == 'manufacturer'
    assert 'tatspirtprom.ru/catalog/' in data['assessments'][row[15]]['refs'][0]['url']
for row in rows.values():
    if row[0].startswith('reply-tat-'):
        assert row[0] in data['price_levels']
assert "reply-kkz-stars-kv" not in rows and "reply-kkz-stars-ks" not in rows
assert rows["reply-kkz-dagestan"][3] != rows["reply-kkz-dagestan-13"][3]

# Reject a missing page, external/private link, missing retail evidence and status override.
with TemporaryDirectory() as tmp:
    path = Path(tmp) / "replies.json"
    for change in (
        lambda d: d["replies"]["pjk-2026-10-26"].update(public_page="../private.html"),
        lambda d: d["replies"]["pjk-2026-10-26"].update(public_page="https://mail.example.invalid/"),
        lambda d: d["replies"]["pjk-2026-10-26"].update(public_page="missing.html"),
        lambda d: d["items"][0].update(chains=[]),
        lambda d: d["items"][0].update(status="vegan"),
        lambda d: d["replies"]["kkz-2026-10-26"].update(status="unclear"),
        lambda d: d["replies"]["massandra-gurzuf-2026-10-27"].update(public_page="peter-jakob-kuehn.html"),
    ):
        broken = copy.deepcopy(original)
        change(broken)
        path.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
        try:
            load_replies(path, ROOT / "site")
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid direct-reply record accepted")

public = source.read_text(encoding="utf-8") + (ROOT / "_site/peter-jakob-kuehn.html").read_text(encoding="utf-8")
assert not re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|mailto:|\b[A-Za-z]:[\\/]|\+\d[\d ()-]{8,}|₽|mail\.google", public, re.I)
assert not private_reference(public)
assert "Unsere Weine enthalten keine Zutaten tierischen Ursprungs" in public
print("Direct replies: scoped statuses, retail presence, local sources, wine attributes and privacy passed")

# The directory links every scoped product and does not expose extra private fields.
from html import unescape
from urllib.parse import urlsplit, parse_qs
page = (ROOT / "_site/producers.html").read_text(encoding="utf-8")
tat_page = (ROOT / "_site/tatspirtprom.html").read_text(encoding="utf-8")
assert 'data-producer-index' in page
assert "tatspirtprom.html" in page
assert "Tundra Authentic" not in page
assert '>ARARAT</a>' in page
assert 'href="ararat.html"' in page
assert "ARARAT CHARLES AZNAVOUR" not in page
bash_page = (ROOT / "_site/bashspirt.html").read_text(encoding="utf-8")
assert 'href="bashspirt.html"' in page
assert not re.search(r"(?<![\w-])\d{2,3}[- ‐‑–]\d{2}[- ‐‑–]\d{2}(?![\w-])|mailto:|сертификата|\.pdf", bash_page)
bash_items = [i for i in loaded["items"] if i["reply_id"].startswith("bash-")]
assert len(bash_items) == 11
assert sum(i["status"] == "vegan" for i in bash_items) == 7
for item in bash_items:
    assert f'?id={item["id"]}' in bash_page
    assert not item.get("publication_pending")
assert original["replies"]["massandra-gurzuf-2026-10-27"]["publication_pending"]
page += tat_page + ararat_page + bash_page
myskhako_page = (ROOT / "_site/myskhako.html").read_text(encoding="utf-8")
assert 'href="myskhako.html"' in page
assert 'Microcol Alpha' in myskhako_page
assert 'Ответ можно опубликовать' not in myskhako_page
assert 'не меняется. ?' not in myskhako_page
assert not re.search(r"mailto:|mail\.google|[\w.+-]+@|\+7", myskhako_page)
assert not private_reference(myskhako_page)
myskhako_items = [i for i in loaded["items"] if i["reply_id"] == "myskhako-2026-11-05"]
assert len(myskhako_items) == 48
assert sum(rows[i["id"]][18] for i in myskhako_items) == 18
networks = json.loads((ROOT / "_site/data/meta.json").read_text(encoding="utf-8"))["dicts"]["networks"]
assert [networks[n] for n in rows["vr-c8768ac50e"][2]] == ["Decanter"]
assert rows["vr-c8768ac50e"][16:18] == ["Розовое", "Сухое"]
assert rows["vr-c8768ac50e"][9] == 750 and rows["vr-c8768ac50e"][11] == 11.8
assert data["price_levels"]["vr-c8768ac50e"]["level"] == 3
assert rows["kb-a60236b901"][2] == []
assert "kb-a60236b901" not in data["price_levels"]
for item in myskhako_items:
    if item["chains"]:
        assert data["price_levels"][item["id"]]["observed_at"] == max(c["checked_at"] for c in item["chains"])
for item in myskhako_items:
    assert f'?id={item["id"]}' in myskhako_page
    assert data["assessments"][rows[item["id"]][15]]["evidence_date"] == "2026-11-05"
page += myskhako_page
page += (ROOT / "_site/gaia-wines.html").read_text(encoding="utf-8")
page += (ROOT / "_site/producer-peter-jakob-kuehn.html").read_text(encoding="utf-8")
page += (ROOT / "_site/kizlyar-brandy-factory.html").read_text(encoding="utf-8")
from producer_directory import entries
for entry in entries(source, ROOT / 'data/vlabel_additions.json'):
    if entry['kind'] == 'reply':
        page += (ROOT / '_site' / entry['page']).read_text(encoding='utf-8')
ids = {parse_qs(urlsplit(unescape(url)).query)["id"][0]
       for url in re.findall(r'href="([^"]+)"', page) if "?id=" in url}
assert ids == {item["id"] for item in original["items"]
               if not original["replies"][item["reply_id"]].get("publication_pending")}
pending = [item for item in loaded["items"] if item.get("publication_pending")]
assert len(pending) == 1
assert sum(item["status"] == "vegan" for item in pending) == 1
for item in pending:
    assert item["id"] not in ids
    if item['reply_id'] == 'massandra-gurzuf-2026-10-27':
        assert rows[item["id"]][9] and rows[item["id"]][11]
    if item.get("retail_optional"):
        assert rows[item["id"]][2] == [] and rows[item["id"]][13] is None
        assert item["id"] not in data["price_levels"]
    else:
        assert rows[item["id"]][2]
        assert data["price_levels"][item["id"]]["level"] in range(1, 6)
    assert data["assessments"][rows[item["id"]][15]]["refs"] == []
assert all(item_id in rows for item_id in ids)
assert "<!-- PRODUCER_REPLIES -->" not in page
assert not re.search(r"mail\.google|mailto:|(?<![A-Za-z])[A-Za-z]:[\\/]", page)
assert not private_reference(page)
translations = json.loads((ROOT / "data/translations_en.json").read_text(encoding="utf-8"))
with TemporaryDirectory() as tmp:
    synthetic = copy.deepcopy(original)
    synthetic["replies"]["pjk-2026-10-26"]["company"] = '<script>alert(1)</script>'
    synthetic["replies"]["pjk-2026-10-26"]["private_note"] = 'DO_NOT_PUBLISH_THIS_FIELD'
    path = Path(tmp) / "replies.json"
    path.write_text(json.dumps(synthetic), encoding="utf-8")
    rendered = render_directory(path, ROOT / "site", translations)
    assert '<script>' not in rendered and '&lt;script&gt;' in rendered
    assert 'DO_NOT_PUBLISH_THIS_FIELD' not in rendered
print("Producer directory: all product links resolve; HTML escaped; extra private fields excluded")

# Gaia confirmation covers all wines; certification is limited to the named twelve.
gaia = [i for i in loaded["items"] if i["reply_id"] == "gaia-2026-10-30"]
assert len(gaia) == 17
assert all(i["status"] == "vegan" for i in gaia)
gaia_page = (ROOT / "_site/gaia-wines.html").read_text(encoding="utf-8")
assert "only the following wines" in gaia_page and "permission to publish" in gaia_page
assert not re.search(r"[\w.+-]+@|mailto:", gaia_page)

# Retail presence enriches a single product; unavailable wines remain public.
assert len({i["name"] for i in gaia}) == 17
assert sum(bool(i["chains"]) for i in gaia) == 8
for item in gaia:
    row = rows[item["id"]]
    assert row[1] == "v"
    if item["chains"]:
        assert [networks[n] for n in row[2]] == ["Decanter"]
        assert row[13] == "2026-11-15"
        assert data["price_levels"][item["id"]]["volume_ml"] == row[9]
    else:
        assert row[2] == []
        assert item["id"] not in data["price_levels"]
assert rows["reply-gaia-monograph-assyrtiko"][2] == []
assert rows["reply-gaia-vinsanto-8-years"][9] == 500
assert rows["reply-gaia-anatolikos"][9] == 500
assert rows["rfa-eae20e4a65fe"][0] not in {i["id"] for i in gaia}
