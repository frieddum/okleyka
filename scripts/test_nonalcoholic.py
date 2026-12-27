"""Reviewed NA identities, per-product retail evidence and dedicated-page metadata."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
read = lambda name: json.loads((root / name).read_text(encoding='utf-8'))
data = read('_site/data/verified.json')
meta = read('_site/data/meta.json')
rows = {r[0]: r for r in data['records']}
na = data['nonalcoholic']
nets = lambda rid: {meta['dicts']['networks'][i] for i in rows[rid][2]}
assert na and set(na) <= rows.keys()
assert {'7eacf7fe73', 'rfa-e3136e955b08', 'rfa-463c39c34182'} <= na.keys()
for rid, attrs in na.items():
    assert rows[rid][11] is None or rows[rid][11] <= 0.5, rid
    assert attrs.get('abv_max', 0) <= 0.5, rid

# Cabernet is independently priced at WineCantina, not restored at Pyaterochka.
for rid in ['eb88569786', 'edba5ca165']:
    assert rid in na and 'Пятёрочка' in nets(rid)
    assert rid in data['price_levels']
cab = '0b9fc1eb17'
assert cab in na and rows[cab][1] == 'v'
assert nets(cab) == {'WineCantina'} and data['price_levels'][cab]['scale'] == 'na_wine'
for rid in ['eb88569786', 'edba5ca165', cab]:
    assert meta['dicts']['countries'][rows[rid][6]] == 'Германия'
    assert meta['dicts']['producers'][rows[rid][5]] == 'Carl Jung GmbH'

assert 'Carl Jung Merlot ' in rows['eb88569786'][3]

# Original/Classic is one product across volumes and stores; old links survive.
original = '0bfedfa5c6'
for alias in ['2608d4481b', 'rfa-69c5f44b5e98']:
    assert alias not in rows and data['aliases'][alias] == original
assert {'ВкусВилл', 'Пятёрочка', 'Магнит', 'Ароматный Мир'} <= nets(original)
assert na[original]['abv_max'] == 0.5
# 0.0 is a separate Paulaner expression, not a rename of its older NA beer.
assert {'na-paulaner-weissbier-00', 'rfa-dd6823095d52'} <= na.keys()
assert rows['na-paulaner-weissbier-00'][11] == 0

for rid in ['na-clausthaler-dry-hopped', 'na-clausthaler-lemon',
            'na-clausthaler-grapefruit', 'na-paulaner-weissbier-00',
            'na-budvar-nealko', 'av-1008759']:
    assert rid in na and 'ВкусВилл' in nets(rid)
    assert rid in data['price_levels']
for rid in ['na-zhiguli-barnoe', 'na-gorkovskaya-ipa']:
    assert rid in rows and rid in na and rid in data['price_levels']
# Russian beer cards are allowed in the alcohol-free section only.
for r in rows.values():
    if meta['dicts']['categories'][r[8]] == 'Пиво' and r[6] >= 0 and meta['dicts']['countries'][r[6]] == 'Россия':
        assert r[0] in na, r[0]
assert data['nonalcoholic_only_networks'] == ['Яндекс Лавка', 'Самокат']
lavka, samokat = ({rid for rid in rows if n in nets(rid)} for n in data['nonalcoholic_only_networks'])
for group in [lavka, samokat]:
    assert group <= na.keys() and group <= data['price_levels'].keys()
assert {'na-abrau-light-zero-rose', 'na-vina-albali-sparkling-white', 'na-drinksome-semi',
        'na-zhiguli-barnoe', 'na-baltika-0', 'na-baltika-0-ipa'} <= lavka & samokat
assert {'na-drinksome-dry', 'na-drinksome-premium', 'na-drinksome-bellini',
        'na-drinksome-spritz', 'na-drinksome-tonic'} <= lavka
assert {'na-warsteiner-fresh', 'na-becks-blue-de', 'na-konix-moose-just-moose',
        'na-mjolnir-blackcurrant', 'alk-na-9797', '7eacf7fe73', 'alk-na-142188'} <= samokat
# A retailer vegan tag alone does not confirm the technology of the new Kasteel plant.
assert not {'alk-na-6369', 'alk-na-6375'} & rows.keys()
for suffix in ['71996', '72007', '72016', '72028']:
    rid = 'bv-product-' + suffix
    assert rid in na and rows[rid][9] == 440 and rows[rid][11] == 0.5
    assert meta['dicts']['categories'][rows[rid][8]] == 'Пиво' and not rows[rid][18]
    refs = data['assessments'][rows[rid][15]]['refs']
    assert {'manufacturer', 'Barnivore'} <= {ref['type'] for ref in refs}
assert rows['bv-product-71996'][3] == 'Cloudwater AF Margarita Gose'
corona = data['assessments'][rows['alk-na-142188'][15]]
assert corona['evidence_date'] == '2016-06'
assert {ref['type'] for ref in corona['refs']} == {'manufacturer', 'Barnivore', 'retailer'}
assert rows['na-mjolnir-blackcurrant'][1] == 'n'
assert {'na-baltika-0-slivochnoe', 'na-baltika-brew-antilager-kolsch', 'na-baltika-0-light',
        'na-baltika-0-wheat', 'na-krone-blanche', 'na-zatecky-gus',
        'na-tonys-garret-strawberry-guava'} <= samokat
assert na['na-baltika-0-slivochnoe']['abv_max'] == 0.5
assert rows['na-baltika-0-slivochnoe'][9] == 330 and rows['na-baltika-0-slivochnoe'][11] is None
assert rows['na-baltika-brew-antilager-kolsch'][11] == 0
assert 'na-krone-lager' not in samokat
assert {'na-pabst-blue-ribbon-best-select','na-khoffner-v-ritme-lager'} <= samokat
assert 'na-estrella-damm-00' in na and 'na-estrella-damm-00' not in samokat
assert 'Бирдекель' in nets('na-estrella-damm-00')
assert 'Winner' in nets('alk-na-93760')
for rid, band in data['price_levels'].items():
    assert band['scale'].startswith('na_') == (rid in na), rid
for suffix in ['71996', '72007', '72016', '72028']:
    rid = 'bv-product-' + suffix
    assert not nets(rid) and data['price_levels'][rid]['market_estimate']
posts = {rid: ref for rid, row in rows.items() for ref in data['assessments'][row[15]]['refs'] if ref['type']=='Telegram'}
punches = {'na-light-live-gluhpunsch-' + kind for kind in ('red', 'white', 'rose')}
assert set(posts) == punches | {'na-baltika-0-slivochnoe'}
for rid, post in posts.items():
    expected = 'nishevoeveganstvo/264' if rid in punches else 'womensveganfood/707'
    assert post['url'] == 'https://t.me/' + expected
    assert post['screenshot'] == 'images/' + expected.replace('/', '-') + '.webp'
    assert (root / '_site' / post['screenshot']).is_file()
    page = (root / '_site' / ('drink-' + rid + '.html')).read_text(encoding='utf-8')
    assert f'src="{post["screenshot"]}"' in page and f'href="{post["url"]}"' in page
    assert rid in na and rows[rid][1] == 'v'
    if rid in punches:
        assert rows[rid][11] == 0 and rows[rid][9] == 750
        assert 'Daily Wines' in nets(rid) and data['price_levels'][rid]['scale'] == 'na_cocktail'
for rid in ['santo-stefano-raspberry-coconut', 'santo-stefano-chocolate-hazelnut']:
    assert rows[rid][1] == 'n' and rows[rid][11] == 18.5 and rid not in na
for rid, size in [('na-drinksome-dry', 330), ('na-drinksome-semi', 750),
                  ('alk-na-9797', 450), ('na-abrau-light-zero-rose', 750)]:
    band = data['price_levels'][rid]
    assert band['volume_ml'] == size and 'estimated_for_ml' not in band
breweries = {b['name'] for b in read('_site/data/breweries.json')}
assert {'Московская пивоваренная компания', 'Горьковская пивоварня', 'Балтика'} <= breweries
assert 'ВкусВилл' not in nets('deda415bde'), '5% shelf Palm is not established as the 5.2% card'
assert not {'bembel-apfelwein-gold', 'bembel-apfelwein-pur'} & na.keys()
page = (root/'_site/nonalcoholic.html').read_text(encoding='utf8')
assert '<body data-section="nonalcoholic">' in page
assert '<title>Безалкогольное — Оклейка</title>' in page
assert 'href="nonalcoholic.html" aria-current="page"' in page
assert 'Безалкогольные аналоги' in page
content = (root/'_site/content-en.js').read_text(encoding='utf8')
assert json.loads(content.removeprefix('window.CONTENT_EN=').removesuffix(';'))['ВкусВилл'] == 'VkusVill'
print('NA subset, distinct expressions, merged aliases and priced retailer restoration: passed')
