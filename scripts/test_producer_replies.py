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
# Direct reply additions, 2026-12-30. Confirm product identity independently of retail availability.
# ID -> (reply, category, volume in ml, ABV, vintage, colour, sweetness).
additions = {
    'bfe-antico-monastero-barbera-dalba-doc': ('bosio-2026-12-28', 'Вино', None, 14, None, 'Красное', 'Сухое'),
    'bfe-antico-monastero-langhe-chardonnay-doc': ('bosio-2026-12-28', 'Вино', None, 13, None, 'Белое', 'Сухое'),
    'bfe-contrada-rivella-barbera-superiore': ('bosio-2026-12-28', 'Вино', None, None, None, 'Красное', 'Сухое'),
    'bfe-contrada-rivella-gavi': ('bosio-2026-12-28', 'Вино', None, None, None, 'Белое', 'Сухое'),
    'bfe-contrada-rivella-moscato-asti': ('bosio-2026-12-28', 'Игристое вино', None, None, None, 'Белое', 'Сладкое'),
    'bfe-contrada-rivella-nizza': ('bosio-2026-12-28', 'Вино', None, None, None, 'Красное', 'Сухое'),
    'bfe-contrada-rivella-piemonte-sauvignon': ('bosio-2026-12-28', 'Вино', None, None, None, 'Белое', 'Сухое'),
    'bfe-contrada-rivella-ruche': ('bosio-2026-12-28', 'Вино', None, None, None, 'Красное', 'Сухое'),
    'bfe-contrada-rivella-timorasso': ('bosio-2026-12-28', 'Вино', None, None, None, 'Белое', 'Сухое'),
    'reply-gaia-assyrtiko-clay': ('gaia-2026-10-30', 'Вино', None, None, None, 'Оранжевое', 'Сухое'),
    'reply-gaia-assyrtiko-wild-ferment': ('gaia-2026-10-30', 'Вино', None, None, None, 'Белое', 'Сухое'),
    'reply-gaia-nychteri': ('gaia-2026-10-30', 'Вино', None, None, None, 'Белое', 'Сухое'),
    'reply-gaia-optimus': ('gaia-2026-10-30', 'Вино', None, None, None, 'Красное', 'Сухое'),
    'reply-gaia-thalassitis': ('gaia-2026-10-30', 'Вино', None, None, None, 'Белое', 'Сухое'),
    'reply-gaia-thalassitis-cellar-aged': ('gaia-2026-10-30', 'Вино', None, None, None, 'Белое', 'Сухое'),
    'reply-gaia-thalassitis-submerged': ('gaia-2026-10-30', 'Вино', None, None, None, 'Белое', 'Сухое'),
    'reply-gaia-vinsanto-20-years': ('gaia-2026-10-30', 'Вино', None, None, None, 'Белое', 'Сладкое'),
    'reply-kkz-bagration-20': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-dagestan-12': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-friends-10': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-friends-15': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-friends-25': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-friends-3': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-friends-30': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-friends-35': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-friends-5': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-kazbek-3': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-kazbek-4': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-kazbek-5': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-kizlyar-3': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-kizlyar-5': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-kizlyarka-plum': ('kkz-2026-10-26', 'Водка', 500, 40, None, None, None),
    'reply-kkz-kizlyarskiy-3': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-kizlyarskiy-5': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-lezginka-5': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-petr-25': ('kkz-2026-10-26', 'Коньяк', 700, 40, None, None, None),
    'reply-kkz-saradzhev-35': ('kkz-2026-10-26', 'Коньяк', 500, 40, None, None, None),
    'reply-kkz-saradzhev-40': ('kkz-2026-10-26', 'Коньяк', 700, 40, None, None, None),
    'reply-kkz-saradzhev-45': ('kkz-2026-10-26', 'Коньяк', 700, 40, None, None, None),
    'reply-kkz-schnapps-apple': ('kkz-2026-10-26', 'Крепкий алкоголь', 500, 40, None, None, None),
    'reply-kkz-schnapps-apricot': ('kkz-2026-10-26', 'Крепкий алкоголь', 500, 40, None, None, None),
    'reply-myskhako-140840': ('myskhako-2026-11-05', 'Вино', 750, 14, None, 'Белое', 'Сухое'),
    'reply-myskhako-143401': ('myskhako-2026-11-05', 'Игристое вино', 750, 13, None, 'Белое', 'Брют'),
    'reply-myskhako-143402': ('myskhako-2026-11-05', 'Игристое вино', 750, 13, None, 'Белое', 'Брют'),
    'reply-myskhako-144191': ('myskhako-2026-11-05', 'Вино', 750, 13, None, 'Белое', 'Полусухое'),
    'reply-myskhako-144192': ('myskhako-2026-11-05', 'Вино', 750, 13.5, None, 'Белое', 'Сухое'),
    'reply-myskhako-5900': ('myskhako-2026-11-05', 'Вино', 750, 14, None, 'Белое', 'Сухое'),
    'reply-myskhako-64226': ('myskhako-2026-11-05', 'Игристое вино', 750, 13.5, None, 'Розовое', 'Полусухое'),
    'reply-myskhako-96604': ('myskhako-2026-11-05', 'Игристое вино', 750, 13, None, 'Белое', 'Полусухое'),
    'reply-myskhako-96606': ('myskhako-2026-11-05', 'Игристое вино', 750, 13, None, 'Розовое', 'Брют'),
    'reply-myskhako-96608': ('myskhako-2026-11-05', 'Игристое вино', 750, 13, None, 'Белое', 'Брют'),
    'reply-myskhako-96778': ('myskhako-2026-11-05', 'Вино', 750, 15, None, 'Красное', 'Сухое'),
    'reply-myskhako-96780': ('myskhako-2026-11-05', 'Вино', 750, 14.5, None, 'Красное', 'Сухое'),
    'reply-myskhako-96782': ('myskhako-2026-11-05', 'Вино', 750, 15, None, 'Красное', 'Сухое'),
    'reply-myskhako-barista-recioto': ('myskhako-2026-11-05', 'Вино', 750, 14.5, None, 'Красное', 'Сладкое'),
    'reply-myskhako-black-from-black': ('myskhako-2026-11-05', 'Вино', 750, 14.7, None, 'Красное', 'Сухое'),
    'reply-myskhako-black-from-red': ('myskhako-2026-11-05', 'Вино', 750, 14.7, None, 'Красное', 'Полусухое'),
    'reply-myskhako-black-out-cabernet': ('myskhako-2026-11-05', 'Вино', 750, 15.0, None, 'Красное', 'Полусухое'),
    'reply-myskhako-black-out-merlot': ('myskhako-2026-11-05', 'Вино', 750, 14.0, None, 'Красное', 'Сладкое'),
    'reply-myskhako-black-out-shiraz': ('myskhako-2026-11-05', 'Вино', 750, 15.0, None, 'Красное', 'Сухое'),
    'reply-myskhako-black-strike': ('myskhako-2026-11-05', 'Вино', 750, 15.6, None, 'Красное', 'Сухое'),
    'reply-myskhako-blanc-out-riesling': ('myskhako-2026-11-05', 'Вино', 750, 14.0, None, 'Белое', 'Сухое'),
    'reply-myskhako-blanc-out-sauvignon': ('myskhako-2026-11-05', 'Вино', 750, 13.8, None, 'Белое', 'Сухое'),
    'reply-myskhako-cabernet-franc': ('myskhako-2026-11-05', 'Вино', 750, 14.7, None, 'Красное', 'Сухое'),
    'reply-myskhako-craft-cf-caladoc': ('myskhako-2026-11-05', 'Вино', 750, 13.5, None, 'Красное', 'Сухое'),
    'reply-myskhako-craft-rose': ('myskhako-2026-11-05', 'Игристое вино', 750, 12.5, None, 'Розовое', 'Брют'),
    'reply-myskhako-craft-sb-chard': ('myskhako-2026-11-05', 'Вино', 750, 12.0, None, 'Белое', 'Сухое'),
    'reply-myskhako-cuvee-merlot-zinfandel': ('myskhako-2026-11-05', 'Вино', 750, 12.8, None, 'Розовое', 'Сухое'),
    'reply-myskhako-enzima-grenache': ('myskhako-2026-11-05', 'Вино', 750, 13.0, None, 'Красное', 'Сухое'),
    'reply-myskhako-enzima-grenache-brut': ('myskhako-2026-11-05', 'Игристое вино', 750, 12, None, 'Розовое', 'Брют'),
    'reply-myskhako-enzima-shiraz': ('myskhako-2026-11-05', 'Вино', 750, 13.0, None, 'Красное', 'Сухое'),
    'reply-myskhako-gewurztraminer': ('myskhako-2026-11-05', 'Вино', 750, 13.5, None, 'Белое', 'Сухое'),
    'reply-myskhako-green-cape-blau': ('myskhako-2026-11-05', 'Вино', 750, 15.0, None, 'Красное', 'Полусухое'),
    'reply-myskhako-green-cape-chard-brut': ('myskhako-2026-11-05', 'Игристое вино', 750, 12.5, None, 'Белое', 'Брют'),
    'reply-myskhako-green-cape-riesling': ('myskhako-2026-11-05', 'Вино', 750, 12.8, None, 'Белое', 'Сухое'),
    'reply-myskhako-green-cape-riesling-brut': ('myskhako-2026-11-05', 'Игристое вино', 750, 12.2, None, 'Белое', 'Брют'),
    'reply-myskhako-green-cape-sauvignon': ('myskhako-2026-11-05', 'Вино', 750, 12.5, None, 'Белое', 'Сухое'),
    'reply-myskhako-manno-glera': ('myskhako-2026-11-05', 'Игристое вино', 750, 12, None, 'Белое', 'Брют'),
    'reply-myskhako-mode-brut': ('myskhako-2026-11-05', 'Игристое вино', 750, 12, None, 'Белое', 'Брют'),
    'reply-myskhako-mode-merlot-cabernet': ('myskhako-2026-11-05', 'Вино', 750, 14.0, None, 'Красное', 'Сухое'),
    'reply-myskhako-mode-sauvignon-riesling': ('myskhako-2026-11-05', 'Вино', 750, 12.2, None, 'Белое', 'Сухое'),
    'reply-myskhako-noble-age-blau-pinot': ('myskhako-2026-11-05', 'Игристое вино', 750, 12.5, None, 'Красное', 'Брют'),
    'reply-myskhako-noble-age-chard-6': ('myskhako-2026-11-05', 'Вино', 750, 13.7, None, 'Белое', 'Сухое'),
    'reply-myskhako-noble-age-chard-brut': ('myskhako-2026-11-05', 'Игристое вино', 750, 12.5, None, 'Белое', 'Брют'),
    'reply-myskhako-noble-age-merlot-petit-verdot-6': ('myskhako-2026-11-05', 'Вино', 750, 14.2, None, 'Красное', 'Сухое'),
    'reply-myskhako-orange-from-white': ('myskhako-2026-11-05', 'Вино', 750, 12.7, None, 'Белое', 'Сухое'),
    'reply-myskhako-pinot-grigio-blush': ('myskhako-2026-11-05', 'Вино', 750, 12.9, None, 'Розовое', 'Сухое'),
    'reply-myskhako-quintessence-aligote': ('myskhako-2026-11-05', 'Вино', 750, 12.8, None, 'Белое', 'Сухое'),
    'reply-myskhako-quintessence-semillon': ('myskhako-2026-11-05', 'Вино', 750, 13.0, None, 'Белое', 'Сухое'),
    'reply-myskhako-rose-from-red': ('myskhako-2026-11-05', 'Вино', 750, 12.2, None, 'Розовое', 'Сухое'),
    'reply-myskhako-terpen-malvasia': ('myskhako-2026-11-05', 'Игристое вино', 750, 11, None, 'Белое', 'Брют'),
    'reply-myskhako-terpen-pinot-grigio': ('myskhako-2026-11-05', 'Вино', 750, 12.0, None, 'Белое', 'Сухое'),
    'reply-myskhako-thiol-riesling': ('myskhako-2026-11-05', 'Вино', 750, 12.0, None, 'Белое', 'Сухое'),
    'reply-myskhako-thiol-sauvignon': ('myskhako-2026-11-05', 'Вино', 750, 12.5, None, 'Белое', 'Сухое'),
    'reply-myskhako-touch-chard-sur-lie': ('myskhako-2026-11-05', 'Игристое вино', 750, 12.8, None, 'Белое', 'Брют'),
    'reply-myskhako-touch-riesling': ('myskhako-2026-11-05', 'Вино', 750, 12.6, None, 'Белое', 'Сухое'),
    'reply-myskhako-touch-riesling-sekt': ('myskhako-2026-11-05', 'Игристое вино', 750, 12.8, None, 'Белое', 'Брют'),
    'reply-myskhako-touch-sauvignon': ('myskhako-2026-11-05', 'Вино', 750, 12.5, None, 'Белое', 'Сухое'),
    'reply-pjk-alte-reben-2023': ('pjk-2026-10-26', 'Вино', 750, 12.5, 2023, 'Белое', 'Сухое'),
    'reply-pjk-alte-reben-2024': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2024, 'Белое', 'Сухое'),
    'reply-pjk-alte-reben-2025': ('pjk-2026-10-26', 'Вино', 750, 12, 2025, 'Белое', 'Сухое'),
    'reply-pjk-baiken-1g-2024': ('pjk-2026-10-26', 'Вино', 750, 12, 2024, 'Белое', 'Сухое'),
    'reply-pjk-baiken-auslese-2025': ('pjk-2026-10-26', 'Вино', 375, 8.5, 2025, 'Белое', None),
    'reply-pjk-blanc-de-blancs-sekt-2019': ('pjk-2026-10-26', 'Игристое вино', 750, 12.5, 2019, 'Белое', 'Брют'),
    'reply-pjk-blanc-de-blancs-sekt-2020': ('pjk-2026-10-26', 'Игристое вино', 750, 12, 2020, 'Белое', 'Брют'),
    'reply-pjk-blanc-de-noirs-sekt-2019': ('pjk-2026-10-26', 'Игристое вино', 750, 12.5, 2019, 'Белое', 'Брют'),
    'reply-pjk-blanc-de-noirs-sekt-2020': ('pjk-2026-10-26', 'Игристое вино', 750, 12, 2020, 'Белое', 'Брют'),
    'reply-pjk-doosberg-gg-2022': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2022, 'Белое', 'Сухое'),
    'reply-pjk-doosberg-gg-2023': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2023, 'Белое', 'Сухое'),
    'reply-pjk-doosberg-gg-2024': ('pjk-2026-10-26', 'Вино', 750, 12.5, 2024, 'Белое', 'Сухое'),
    'reply-pjk-fruehernberg-1g-2022': ('pjk-2026-10-26', 'Вино', 750, 13, 2022, 'Красное', 'Сухое'),
    'reply-pjk-fruehernberg-1g-2024': ('pjk-2026-10-26', 'Вино', 750, 12.5, 2024, 'Красное', 'Сухое'),
    'reply-pjk-hendelberg-1g-2022': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2022, 'Белое', 'Сухое'),
    'reply-pjk-hendelberg-1g-2023': ('pjk-2026-10-26', 'Вино', 750, 12.5, 2023, 'Белое', 'Сухое'),
    'reply-pjk-hendelberg-1g-2024': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2024, 'Белое', 'Сухое'),
    'reply-pjk-hendelberg-kabinett-2023': ('pjk-2026-10-26', 'Вино', 750, 10.5, 2023, 'Белое', 'Полусладкое'),
    'reply-pjk-hendelberg-kabinett-2024': ('pjk-2026-10-26', 'Вино', 750, 10, 2024, 'Белое', None),
    'reply-pjk-hendelberg-kabinett-2025': ('pjk-2026-10-26', 'Вино', 750, 9.5, 2025, 'Белое', None),
    'reply-pjk-jacobus-2024': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2024, 'Белое', 'Сухое'),
    'reply-pjk-jacobus-2025': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2025, 'Белое', 'Сухое'),
    'reply-pjk-klosterberg-1g-2022': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2022, 'Белое', 'Сухое'),
    'reply-pjk-klosterberg-1g-2023': ('pjk-2026-10-26', 'Вино', 750, 12, 2023, 'Белое', 'Сухое'),
    'reply-pjk-klosterberg-1g-2024': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2024, 'Белое', 'Сухое'),
    'reply-pjk-landgeflecht-2021': ('pjk-2026-10-26', 'Вино', 750, 12, 2021, 'Белое', 'Сухое'),
    'reply-pjk-lenchen-auslese-2018': ('pjk-2026-10-26', 'Вино', 375, 7.5, 2018, 'Белое', None),
    'reply-pjk-lenchen-auslese-2025': ('pjk-2026-10-26', 'Вино', 375, 8.5, 2025, 'Белое', None),
    'reply-pjk-lenchen-gg-2022': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2022, 'Белое', 'Сухое'),
    'reply-pjk-lenchen-kabinett-2024': ('pjk-2026-10-26', 'Вино', 750, 9, 2024, 'Белое', None),
    'reply-pjk-lenchen-kabinett-2025': ('pjk-2026-10-26', 'Вино', 750, 9.5, 2025, 'Белое', None),
    'reply-pjk-lenchen-spaetlese-2025': ('pjk-2026-10-26', 'Вино', 750, 8, 2025, 'Белое', None),
    'reply-pjk-quarzit-2023': ('pjk-2026-10-26', 'Вино', 750, 12, 2023, 'Белое', 'Сухое'),
    'reply-pjk-quarzit-2024': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2024, 'Белое', 'Сухое'),
    'reply-pjk-quarzit-2025': ('pjk-2026-10-26', 'Вино', 750, 12, 2025, 'Белое', 'Сухое'),
    'reply-pjk-riesling-sekt-2019': ('pjk-2026-10-26', 'Игристое вино', 750, 12.5, 2019, 'Белое', 'Брют'),
    'reply-pjk-riesling-sekt-2020': ('pjk-2026-10-26', 'Игристое вино', 750, 12, 2020, 'Белое', 'Брют'),
    'reply-pjk-sankt-nikolaus-gg-2022': ('pjk-2026-10-26', 'Вино', 750, 11.5, 2022, 'Белое', 'Сухое'),
    'reply-pjk-sankt-nikolaus-gg-2023': ('pjk-2026-10-26', 'Вино', 750, 12, 2023, 'Белое', 'Сухое'),
    'reply-pjk-sankt-nikolaus-gg-2024': ('pjk-2026-10-26', 'Вино', 750, 12, 2024, 'Белое', 'Сухое'),
    'reply-pjk-schlehdorn-2021': ('pjk-2026-10-26', 'Вино', 750, 12, 2021, 'Белое', 'Сухое'),
    'reply-pjk-spaetburgunder-2024': ('pjk-2026-10-26', 'Вино', 750, 12.5, 2024, 'Красное', 'Сухое'),
    'reply-pjk-spaetburgunder-rose-2025': ('pjk-2026-10-26', 'Вино', 750, 11, 2025, 'Розовое', 'Сухое'),
    'reply-pjk-weiss-in-weiss-2025': ('pjk-2026-10-26', 'Вино', 750, 12, 2025, 'Белое', 'Сухое'),
}
new_links = {
    'Перекрёсток': set("""
alk-myskhako-35430 alk-myskhako-35439 alk-myskhako-52971 alk-myskhako-76005 alk-myskhako-76651
alk-myskhako-78194 bfe-bruni-asti reply-myskhako-140840 reply-myskhako-143401 reply-myskhako-143402
reply-myskhako-144191 reply-myskhako-144192 reply-myskhako-5900 reply-myskhako-96604 reply-myskhako-96606
reply-myskhako-96608 reply-myskhako-96778 reply-myskhako-96780 reply-myskhako-96782
reply-myskhako-cabernet-franc reply-myskhako-cuvee-merlot-zinfandel reply-myskhako-gewurztraminer
reply-myskhako-quintessence-aligote reply-myskhako-quintessence-semillon reply-myskhako-rose-from-red
""".split()),
    'Ароматный Мир': set("""
bfe-bruni-asti reply-myskhako-green-cape-blau reply-myskhako-green-cape-riesling
reply-myskhako-green-cape-riesling-brut
""".split()),
    'Лента': set("""
bfe-bruni-asti reply-myskhako-craft-cf-caladoc reply-myskhako-craft-rose reply-myskhako-craft-sb-chard
""".split()),
    'BestWine24': set("""
reply-cert-rocas-de-sena reply-cert-sena reply-pjk-alte-reben-2023 reply-pjk-blanc-de-blancs-sekt-2019
reply-pjk-blanc-de-noirs-sekt-2019 reply-pjk-doosberg-gg-2022 reply-pjk-fruehernberg-1g-2022
reply-pjk-hendelberg-1g-2022 reply-pjk-hendelberg-kabinett-2023 reply-pjk-klosterberg-1g-2022
reply-pjk-landgeflecht-2021 reply-pjk-lenchen-gg-2022 reply-pjk-quarzit-2023 reply-pjk-riesling-sekt-2019
reply-pjk-sankt-nikolaus-gg-2022 reply-pjk-schlehdorn-2021
""".split()),
    'Decanter': set("""
reply-cert-sena reply-pjk-alte-reben-2023 reply-pjk-doosberg-gg-2022 reply-pjk-hendelberg-1g-2022
reply-pjk-hendelberg-kabinett-2023 reply-pjk-klosterberg-1g-2022 reply-pjk-landgeflecht-2021
reply-pjk-lenchen-gg-2022 reply-pjk-quarzit-2023 reply-pjk-sankt-nikolaus-gg-2022 reply-pjk-schlehdorn-2021
""".split()),
    'WineCantina': set("""
reply-cert-sena reply-kkz-bagration-20 reply-kkz-kazbek-3 reply-kkz-kizlyar-3 reply-kkz-kizlyarka-apricot
reply-kkz-kizlyarka-plum reply-kkz-kizlyarskiy-3 reply-kkz-kizlyarskiy-5 reply-kkz-lezginka-3
reply-kkz-petr-25 reply-kkz-rossiya-15 reply-pjk-alte-reben-2023 reply-pjk-doosberg-gg-2022
reply-pjk-fruehernberg-1g-2022 reply-pjk-hendelberg-1g-2022 reply-pjk-hendelberg-kabinett-2023
reply-pjk-klosterberg-1g-2022 reply-pjk-landgeflecht-2021 reply-pjk-lenchen-gg-2022 reply-pjk-quarzit-2023
reply-pjk-sankt-nikolaus-gg-2022 reply-pjk-schlehdorn-2021
""".split()),
    'Багратион': set("""
reply-kkz-bagration-20 reply-kkz-kizlyarka-apple reply-kkz-kizlyarka-apricot reply-kkz-kizlyarka-cornel
reply-kkz-kizlyarka-mulberry reply-kkz-kizlyarka-plum reply-kkz-kizlyarskiy-5 reply-kkz-petr-25
reply-kkz-saradzhev-35 reply-kkz-schnapps-apple reply-kkz-schnapps-apricot
""".split()),
    'Алкотека': set("""
reply-myskhako-140840 reply-myskhako-143401 reply-myskhako-143402 reply-myskhako-144191 reply-myskhako-144192
reply-myskhako-5900 reply-myskhako-64226 reply-myskhako-96604 reply-myskhako-96606 reply-myskhako-96608
reply-myskhako-96778 reply-myskhako-96780 reply-myskhako-96782 reply-niva-bardeco-cherry-and-chocolate
reply-niva-bardeco-creamy reply-niva-bardeco-dubai-chocolate reply-niva-bardeco-mango-and-maracuja
reply-niva-bardeco-salted-caramel reply-niva-coffee-nd reply-niva-niva-distillery-aperitivo
reply-niva-niva-distillery-blue-curacao reply-niva-niva-distillery-creme-de-cassis
reply-niva-niva-distillery-elderflower reply-niva-niva-distillery-herbal-bitter
reply-niva-niva-distillery-mint reply-niva-niva-distillery-sambuca reply-niva-niva-distillery-triple-sec
reply-niva-oasis-absinthe reply-tat-34dfcd31438e
""".split()),
    'Красное&Белое': set("""
reply-myskhako-black-from-black reply-myskhako-enzima-grenache-brut reply-myskhako-enzima-shiraz
reply-myskhako-manno-glera reply-myskhako-terpen-malvasia reply-myskhako-thiol-riesling
reply-myskhako-thiol-sauvignon
""".split()),
}
by_id = {item["id"]: item for item in loaded["items"]}
assert len(by_id) == len(loaded["items"]) == 442 + len(additions)
assert len(additions) == 142
legacy = [i for i in loaded["items"] if i["id"] not in additions]
assert len([i for i in legacy if i["reply_id"] != "bosio-2026-12-28"]) == 266
assert len([i for i in legacy if i["reply_id"] == "bosio-2026-12-28"]) == 176
meta = json.loads((ROOT / "_site/data/meta.json").read_text(encoding="utf-8"))["dicts"]
networks = meta["networks"]
for rid, attributes in additions.items():
    item, row = by_id[rid], rows[rid]
    assert tuple(item.get(k) for k in ("reply_id", "category", "volume_ml", "abv", "vintage", "color", "sugar")) == attributes, rid
    reply, category, volume, abv, vintage, color, sugar = attributes
    assert row[1] == "v" and item["status"] == "vegan", rid
    assert (row[9], row[11], row[12]) == (volume, abv, vintage), rid
    assert meta["categories"][row[8]] == ("Вино" if category == "Игристое вино" else category), rid
    assert bool(row[18]) == (category == "Игристое вино"), rid
    if color:
        assert row[16] == color, rid
    if sugar:
        assert row[17] == sugar, rid
    for scope in item.get("product_scope", []):
        assert scope in data["assessments"][row[15]]["scope"], rid
    expected = {name for name, members in new_links.items() if rid in members}
    assert {c["network"] for c in item["chains"]} == expected, rid
    assert bool(row[2]) == (rid in data["price_levels"]) == bool(expected), rid
    if not expected:
        assert row[13] is None and item.get("retail_optional") is True, rid
for name, members in new_links.items():
    for rid in members:
        assert name in {c["network"] for c in by_id[rid]["chains"]}, rid
        assert name in {networks[n] for n in rows[rid][2]}, rid
        assert data["price_levels"][rid]["level"] in range(1, 6), rid
assert len(bosio) == 185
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
        if item["id"] not in additions:
            assert row[9] == 750 and row[11] and row[16:18] == ["Белое", "Сухое"]
        else:
            assert row[9] in (375, 750) and row[11] and row[12], item["id"]
            assert str(row[12]) in row[3], item["id"]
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
legacy_myskhako = [i for i in myskhako_items if i["id"] not in additions]
assert len(legacy_myskhako) == 48
assert sum(rows[i["id"]][18] for i in legacy_myskhako) == 18
assert len(myskhako_items) == 105
assert sum(rows[i["id"]][18] for i in myskhako_items) == 35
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
legacy_gaia = [i for i in gaia if i["id"] not in additions]
assert len(legacy_gaia) == 17
assert len(gaia) == 25
assert all(i["status"] == "vegan" for i in gaia)
gaia_page = (ROOT / "_site/gaia-wines.html").read_text(encoding="utf-8")
assert "only the following wines" in gaia_page and "permission to publish" in gaia_page
assert not re.search(r"[\w.+-]+@|mailto:", gaia_page)

# Retail presence enriches a single product; unavailable wines remain public.
assert len({i["name"] for i in gaia}) == len(gaia)
assert sum(bool(i["chains"]) for i in legacy_gaia) == 8
assert sum(bool(i["chains"]) for i in gaia) == 8
certified_section = gaia_page.split("</blockquote>")[-1].split("</ul>")[0]
certified_gaia = set(re.findall(r'\?id=(reply-gaia-[A-Za-z0-9-]+)"', certified_section))
assert len(certified_gaia) == 12
assert certified_gaia.isdisjoint(additions)
for item in gaia:
    row = rows[item["id"]]
    assert row[1] == "v"
    if item["id"] in additions:
        assert not item["chains"] and not row[2]
    elif item["chains"]:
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
