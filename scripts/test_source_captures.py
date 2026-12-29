"""Stable evidence on the product page and in the machine-readable catalogue."""
import json
from pathlib import Path
from html import unescape

root = Path(__file__).resolve().parents[1]
output = root / "_site"
read = lambda file: json.loads(file.read_text(encoding="utf-8"))
catalogue = {r["id"]: r for r in read(output / "data/catalog.json")["records"]}
manifest = read(root / "data/source_captures.json")
seen = set()
for entry in manifest:
    image = "images/evidence/" + entry["file"]
    assert (output / image).is_file()
    for rid in entry["cards"]:
        key = (rid, entry["url"])
        assert key not in seen
        seen.add(key)
        record = catalogue[rid]
        src = next(s for s in record["sources"] if s["url"] == entry["url"])
        assert src["screenshot"] == "https://okleika.win/" + image
        assert src["captured_at"] == entry["captured_at"]
        page = unescape((output / record["url"].split("/")[-1]).read_text(encoding="utf-8"))
        assert f'src="{image}"' in page and f'href="{image}"' in page
        assert f'href="{src["url"]}"' in page
        assert "Снимок страницы" in page
for rid, r in catalogue.items():
    for src in r["sources"]:
        assert ("captured_at" in src) == ((rid, src["url"]) in seen)
for page in ("index.html", "producers.html", "nonalcoholic.html"):
    assert "images/evidence/" not in (output / page).read_text(encoding="utf-8")
for rid in ("na-erdinger-alkoholfrei", "na-oddbird-gsm", "na-oddbird-spumante",
            "na-disfrutando-blanco", "na-dr-lo-still"):
    item = catalogue[rid]
    assert item["nonalcoholic"] and item["status"] == "vegan"
    assert any("screenshot" in s for s in item["sources"])
assert catalogue["na-oddbird-gsm"]["retail_observations"]["networks"] == []
assert catalogue["na-oddbird-gsm"]["country"] == "Франция"
assert catalogue["na-oddbird-spumante-rose"]["country"] == "Италия"
assert catalogue["na-oddbird-sparkling-rose"]["country"] == "Франция"
for winery in ("bosio", "luca-bosio", "truffle-hunter-leda", "antico-monastero"):
    assert all(f"bfe-{winery}-{n}-docg" in catalogue for n in ("gavi", "gavi-di-gavi"))
assert catalogue["bfe-luca-bosio-barbera-dasti-2024"]["category"] == "Вино"
print("Verified", len(seen), "preserved citations and product-specific facts.")
