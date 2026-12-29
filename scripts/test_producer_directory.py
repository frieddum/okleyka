"""Producer navigation: clean names, exact scope, and working detail pages."""
import json
import re
from pathlib import Path
from html import unescape
from producer_directory import company_name, entries, render_index
ROOT = Path(__file__).resolve().parent.parent
rows = entries(ROOT / 'data/producer_replies.json', ROOT / 'data/vlabel_additions.json')
assert len(rows) == len({r['page'] for r in rows}) == 23
assert any(r['page'] == 'santo-stefano.html' and r['kind'] == 'existing' for r in rows)
assert company_name('ОАО «Компания»') == 'Компания'
assert company_name('АО «Завод»') == 'Завод'
assert company_name('ПАО ООО «Компания»') == 'Компания'
page = (ROOT / '_site/producers.html').read_text(encoding='utf8')
index = re.search(r'<ul class="producer-index".*?</ul>', page, re.S).group()
assert len(re.findall('<li>', index)) == len(rows)
santo = (ROOT / '_site/santo-stefano.html').read_text(encoding='utf8')
assert 'https://veganrussian.ru/santo-stefano/' in santo and '2018' in santo and 'Zero' in santo
catalog = json.loads((ROOT / '_site/data/catalog.json').read_text(encoding='utf8'))['records']
assert set(re.findall(r'\?id=([^"]+)', santo)) == {r['id'] for r in catalog if r['id'].startswith('santo-stefano-')}
# Only the wine-based versions from the range covered by the 2018 reply.
historical = {r['id']: r for r in catalog if r['id'].startswith('santo-stefano-') and r['id'].endswith('-2018')}
assert set(historical) == {'santo-stefano-' + suffix + '-2018' for suffix in (
    'bianco-amabile-8', 'bianco-semisecco-8', 'rose-amabile-8',
    'rosso-amabile-8', 'matrimonio-siciliano-8', 'vermouth-bianco-135')}
for rid, r in historical.items():
    assert r['status'] == 'vegan' and not r['nonalcoholic'] and r['vintage'] is None
    assert r['abv'] == (13.5 if 'vermouth' in rid else 8) and '2018' in r['name']
    assert r['assessment']['evidence_date'] == '2018-12-27'
    assert any(s['url'] == 'https://veganrussian.ru/santo-stefano/' for s in r['sources'])
    assert r['name'] in unescape(santo)
assert not any(value in index for value in ('Ответ от', 'Область действия', '<p>', '<h2>', 'АО «', 'ОАО'))
assert not any('Массандра' in r['name'] for r in rows)
assert '&lt;script&gt;' in render_index([{'name':'<script>', 'page':'safe.html'}])
for row in rows:
    detail = (ROOT / '_site' / row['page']).read_text(encoding='utf8')
    assert 'producers.html' in detail and '<!-- PRODUCER_REPLIES -->' not in detail
    if row['kind'] == 'vlabel':
        items = json.loads((ROOT / 'data/vlabel_additions.json').read_text(encoding='utf8'))['items']
        own = [i for i in items if i['company'] == row['company']]
        linked = set(re.findall(r'\?id=([^"]+)', detail))
        assert linked == {i['id'] for i in own}
        for item in own:
            assert item['ref_url'] in unescape(detail)
            assert all(scope in unescape(detail) for scope in item['scope'])
verified = json.loads((ROOT / '_site/data/verified.json').read_text(encoding='utf8'))
# A scoped, dated summary must be reachable in both directions. No original mail is linked.
for producer, rid, price_scale in (
        ('bosio-family-estates.html', 'na-bruni-zero-sparkling', 'na_sparkling'),
        ('peter-mertes.html', 'na-deinhard-green-label-riesling', 'na_wine')):
    assert f'href="{producer}"' in index
    body = (ROOT / '_site' / producer).read_text(encoding='utf8')
    record = next(r for r in catalog if r['id'] == rid)
    assert record['status'] == 'vegan' and record['nonalcoholic']
    assert record['assessment']['evidence_date'] == '2026-12-28'
    assert record['sources'] == [{'type': 'producer_reply', 'url': 'https://okleika.win/' + producer}]
    linked = set(re.findall(r'\?id=([^"]+)', body))
    if producer == 'bosio-family-estates.html':
        family = {item['id']: item for item in catalog if item['producer'] == 'Bosio Family Estates'}
        assert linked == set(family)
        assert {k for k, item in family.items() if item['nonalcoholic']} == {rid}
        assert 'все вина производства Bosio Family Estates' in body
        assert 'Решение относится к Bruni Zero' not in body
        assert any(item['name'].startswith('Bruni Asti ') for item in family.values())
        assert any(item['name'].startswith('Bel Colle ') for item in family.values())
        assert not any('Caviro' in item['name'] or 'Alice Bel Colle' in item['name'] for item in family.values())
        for item in family.values():
            assert item['name'] in unescape(body)
            assert item['sources'] == record['sources'] and item['status'] == 'vegan'
            assert item['assessment']['evidence_date'] == '2026-12-28'
            if item['id'] != rid:
                assert 'виноградного сока' not in ' '.join(item['assessment']['scope'])
    else:
        assert record['name'] in unescape(body).split('pill st st-v')[0]
        assert linked == {rid}
    assert 'Оригинал ответа' not in body and 'mail.google' not in body and 'mailto:' not in body
    if producer == 'peter-mertes.html':
        assert all(name in body for name in ('Free Pass', 'Simply 0', 'Maybach'))
    assert verified['price_levels'][rid]['scale'] == price_scale

print('Producer index: clean names; 23 detail pages; all V-Label links and scopes preserved')

