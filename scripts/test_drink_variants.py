"""Prevent transferring a vegan verdict between similarly named bottles."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
catalog = json.loads((root / "_site/data/catalog.json").read_text(encoding="utf-8"))
records = {item["id"]: item for item in catalog["records"]}

horchata = records["g-licor-43-horchata"]
assert horchata["name"] == "Licor 43 Horchata"
assert horchata["status"] == "vegan" and horchata["abv"] == 16
assert any("Orochata" in note and "молочн" in note for note in horchata["assessment"]["scope"])
assert any(s["url"] == "https://licor43.com/faqs/" for s in horchata["sources"])
assert not any("licor 43 orochata" in r["name"].lower() and r["status"] == "vegan"
               for r in records.values())

for product, path in (("spiced", "spiced-rum"), ("coconut", "coconut")):
    card = records[f"g-dead-mans-fingers-{product}-rum"]
    assert card["country"] == "Великобритания" and card["abv"] == 37.5
    assert any("Halewood" in note for note in card["assessment"]["scope"])
    assert any(s["url"] == f"https://deadmansfingers.com/product/{path}/" for s in card["sources"])

# The January 2022 list does not include Black, Dark or White Rum.
for rid in ("vr3-96b5a9b44a", "prk-0624fcd31f", "vr3-5b735bb388"):
    if rid in records:
        assert any("/liquor/8752/" not in s["url"] for s in records[rid]["sources"]), rid
for card in records.values():
    if "dead man" in card["name"].lower() and "fingers" in card["name"].lower():
        assert "все ромы" not in card["assessment"]["rationale"].lower()
        assert card["country"] != "Россия" or any(
            "deadmansfingers.com/" not in s["url"] and "/liquor/8752/" not in s["url"]
            for s in card["sources"]
        )
print("Licor 43 and Dead Man's Fingers variants: passed")
