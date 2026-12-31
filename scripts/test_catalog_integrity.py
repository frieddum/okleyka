"""End-to-end guards for known scope mistakes, identity merging and public links."""
import json,re,sys
from pathlib import Path
from functools import lru_cache
from html.parser import HTMLParser
from urllib.parse import urlsplit,parse_qs,unquote
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import merge_cards
from producer_rules import RULES, RULE_ALIASES
assert set(RULE_ALIASES.values()) <= RULES.keys()
assert not re.search(RULES[RULE_ALIASES['Green Mark']]['only'], 'Настойка Green Mark', re.I)
from wine_attrs import volume_from_name,abv_from_name
read=lambda p:json.loads((root/p).read_text(encoding='utf-8'))
data=read('_site/data/verified.json')
rows={r[0]:r for r in data['records']}
archive=read('_site/data/archive.json')
for group in (data, archive):
    assert {row[15] for row in group['records']} == set(range(len(group['assessments']))), 'Unreferenced assessment in published JSON'
all_ids=set(rows)|{r[0] for r in archive['records']}
aliases=data['aliases']
direct_ids={i['id'] for i in read('data/producer_replies.json')['items']}
assert len(rows)==len(data['records'])
from wine_attrs import color_from_name, sugar_from_name
assert color_from_name('Zonin Prosecco', True)[0] == 'Белое'
assert color_from_name('Prosecco Rosé', True)[0] == 'Розовое'
assert color_from_name('Martini Prosecco Rose', True)[0] == 'Розовое'
assert sugar_from_name("Dolcetto d’Alba") is None
assert sugar_from_name("Moscato Dolce") == "Сладкое"
white, pink = aliases['mt-0e709c9d6a'], aliases['dx-7069e5037f']
assert white != pink and rows[white][16] == 'Белое' and rows[pink][16] == 'Розовое'
assert rows[aliases['prk-beadbaedd7']][16:18] == ['Белое', 'Брют']
assert aliases['kb-cc5b8dd713'] == '499a3aaef3'
assert not any(k in aliases for k in ('7c707ef74e', 'mt-34ece083db', 'ln-d0537a521b', 'rfa-0bc97d077cf9'))
assert not (set(data.get('label_names', {})) - rows.keys())
for rid, row in rows.items():
    label = data.get('label_names', {}).get(rid, row[3])
    if re.search(r'\b(?:prosecco|просекко)\b', label, re.I) and re.search(r'\b(?:белое|white)\b', label, re.I):
        assert row[16] != 'Розовое', (rid, label)
    refs = ' '.join(x['url'] for x in data['assessments'][row[15]]['refs'])
    for wrong_source, unrelated in [
        ('wagner-vineyards', r'wagner[- ]stempel'),
        ('crane-family-vineyards', r'crane lake'),
        ('vincent-wine-company', r'vincent\s+(?:dancer|dauvissat|girardin|bliard)'),
        ('huber-vineyard', r'huber\s*(?:&|et)\s*bleger'),
        ('koehler-winery', r'koehler[- ]ruprecht'),
        ('maverick-estate-winery', r'steiner.*eden valley'),
        ('ozeki-sake-usa', r'osakaya|karatamba|yamada nishiki|mirin'),
        ('zonin-prosecco', r'zonin.*(?:ros[ée]\b|розов)'),
    ]:
        assert wrong_source not in refs or not re.search(unrelated, label, re.I), (rid, label)

# Strength is sometimes missing on the regular listing. It must not swallow a zero variant.
for regular, low in [('bv-product-59784','bv-product-56739'), ('mt-52cade7100','7eacf7fe73')]:
    assert regular in rows and low in rows
    assert regular not in data['nonalcoholic'] and low in data['nonalcoholic']
assert data['price_levels']['mt-52cade7100']['scale'] == 'beer'
assert data['price_levels']['7eacf7fe73']['scale'] == 'na_beer'
for alias in ('9bbb8913e6','prk-e4d8feeb6f','rfa-0b54e6394a1b','rfa-356c2cb017c0','kb-3cd5530858','sp-9829351b67'):
    assert aliases[alias]=='c7c5c81e44'
assert rows['rfa-01277202f1a0'][1] == rows['g-henhouse-10th-anniversary-oyster-stout'][1] == 'n'
for k, status, date in [('bv-product-7502','v','2018-12'),('bv-product-25327','n','2015-11'),('bv-product-54785','v','2020-05')]:
    assert rows[k][1] == status and data['assessments'][rows[k][15]]['evidence_date'] == date
for old,new in aliases.items():
    assert old not in rows and new in all_ids and new not in aliases
for r in rows.values():
    a=data['assessments'][r[15]]
    assert a['refs'] or r[0] in direct_ids, ('Missing status source',r[0])
    assert a['status']=={'v':'vegan','n':'nonvegan'}[r[1]]
    v=volume_from_name(r[3])
    assert not(v and r[9] and v!=r[9]), (r[0],r[3],v,r[9])
    if re.search(r'\d+(?:[.,]\d+)?\s*[-–—]\s*\d+(?:[.,]\d+)?\s*%',r[3]):
        assert isinstance(r[11],str) and '–' in r[11], (r[0],r[3],r[11])
for rid in ('bv-product-30841','bv-product-30842','bv-product-24751','bv-product-24752','prk-cb7b34e7f9'):
    assert rows[rid][18] == 1, rid
assert data['price_levels']['prk-cb7b34e7f9']['scale'] == 'sparkling'
for rid in ('reply-tat-62b4d44330f7','reply-tat-19a1fb1ae34a'):
    assert data['assessments'][rows[rid][15]]['reviewed_at'] == '2026-10-27'
assert aliases['mt-1c2f940b33'] == 'rfa-04d20050fa30'
orange = rows['rfa-04d20050fa30']
assert orange[9] == 100 and orange[11] == 28
assert {'Decanter','METRO'} <= {read('_site/data/meta.json')['dicts']['networks'][i] for i in orange[2]}
assert data['price_levels'][orange[0]]['volume_ml'] == 100
assert 'estimated_for_ml' not in data['price_levels'][orange[0]]
assert aliases['57fe84ed68'] == '177ea687a1'
assert not any(r[3].startswith(('Пиво Пиво ', 'Сидр Сидр ')) for r in rows.values())
cream=rows['rfa-8fc330d93f19']
assert cream[1]=='n'
assert data['assessments'][cream[15]]['refs']==[{'type':'manufacturer','url':'https://www.limoncello.com/en/crema/'}]
assert 'dx-81e6e11a32' not in rows  # Sparkling Lykhny is not covered by the still-wine source.
assert aliases['rfa-76301e4a3e2b']=='rfa-84e907b350d2'
assert rows['rfa-84e907b350d2'][18]==1
assert rows['reply-ararat-honey'][1]=='n' and 'мёда' in rows['reply-ararat-honey'][3]
assert len([r for r in rows.values() if r[0].startswith('reply-ararat-')])==25

# The newer Viu Manent statement covers two ranges, not the entire winery.
viu = [r for r in rows.values() if 'Viu Manent' in r[3]]
updated = [r for r in viu if re.search(r'\b(?:Gran Reserva|Secreto)\b', r[3], re.I)]
assert len(updated) == 18
for r in viu:
    a = data['assessments'][r[15]]
    covered = r in updated
    assert any('tienda.viumanent.cl' in ref['url'] for ref in a['refs']) == covered
    assert a['evidence_date'] == ('2022-11-22' if covered else '2016-10')

# Matching names must not collapse different strengths, ages or star ratings.
def row(i,name,volume=None,abv=None):
    return [i,'v',[0],name,-1,0,0,'f',0,volume,None,abv,None,'2026-10-28',1,0,None,None,0]
assessment=[{'refs':[{'type':'manufacturer','url':'source.html'}]}]
assert merge_cards.skeleton('ARARAT ***')!=merge_cards.skeleton('ARARAT *****')
out,_=merge_cards.merge([row('a','Spirit 3 stars 500мл',None,40),row('b','Spirit 3 stars',700,40)],assessment)
assert len(out)==1 and out[0][9] is None and volume_from_name(out[0][3]) is None
assert len(merge_cards.ALIASES)==1
small,big=row('small','Bottle 500мл',500,40),row('big','Bottle 700мл',700,40)
small[10]='500 мл'
out,_=merge_cards.merge([small,big],assessment)
assert out[0][9] is None and out[0][10] is None
out,_=merge_cards.merge([row('a','Spirit',None,40),row('unknown','Spirit'),row('b','Spirit',None,43)],assessment)
assert len(out)==2  # An unknown ABV must not bridge two different known strengths.
out,_=merge_cards.merge([row('a','Fruitage 3.4%'),row('b','Fruitage',None,3.9)],assessment)
assert len(out)==2
out,_=merge_cards.merge([row(s,'Farmhouse Draught Cider '+s,None,6) for s in ('Dry','Sweet','Medium')],assessment)
assert len(out)==3
out,_=merge_cards.merge([row('a','Spirit 40%'),row('b','Spirit 43%')],assessment)
assert len(out)==2
assert abv_from_name('Fruitage 3.4–3.9%') is None

# The generated pages share their navigation and assets. Check each distinct path once.
@lru_cache(maxsize=None)
def exists_local(path):
    return (root/'_site'/unquote(path or 'index.html')).resolve().exists()

class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if key not in ('href','src') or not value:continue
            u=urlsplit(value)
            if u.scheme or u.netloc or value.startswith('#'):continue
            assert exists_local(u.path), (self.page,value)
            rid=parse_qs(u.query).get('id',[None])[0]
            if rid:assert rid in all_ids or rid in aliases,(self.page,rid)
for page in (root/'_site').glob('*.html'):
    parser=Links();parser.page=page.name;parser.feed(page.read_text(encoding='utf-8'))
print(f"Catalog integrity: {len(rows)} cards, {len(aliases)} redirects, local links, scope, bottle sizes and ABV ranges passed")

