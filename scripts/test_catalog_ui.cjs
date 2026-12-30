// Run against the public build only. No outbound traffic or personal browsing profile.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '../_site');
const origin = 'http://okleika.test/';
const data = JSON.parse(fs.readFileSync(path.join(root, 'data/verified.json')));
const meta = JSON.parse(fs.readFileSync(path.join(root, 'data/meta.json')));
const multi = data.records.find(r => r[1] === 'v' && r[2].length > 1 && !data.nonalcoholic[r[0]]);
const noChain = meta.dicts.networks.find(n => !data.nonalcoholic_only_networks.includes(n)
  && data.records.some(r => !data.nonalcoholic[r[0]] && r[2].includes(meta.dicts.networks.indexOf(n)))
  && !multi[2].includes(meta.dicts.networks.indexOf(n)));

(async () => {
  const browser = await chromium.launch({channel: process.env.BROWSER_CHANNEL || 'msedge'});
  try {
    for (const lang of ['ru', 'en']) {
      const page = await browser.newPage({viewport: {width: 390, height: 844}});
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('**/*', route => {
        const url = new URL(route.request().url());
        if (url.origin !== new URL(origin).origin) return route.abort();
        const file = path.resolve(root, '.' + (url.pathname === '/' ? '/index.html' : url.pathname));
        if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) return route.fulfill({status:404, body:''});
        return route.fulfill({path:file});
      });
      const load = async (params = {}, section = '') => {
        await page.goto(origin + section + '?' + new URLSearchParams({lang, ...params}));
        await page.locator(params.id ? '#card-view h1' : '#results li').first().waitFor({state:'attached'});
      };
      const get = key => new URL(page.url()).searchParams.get(key);
      const focus = () => page.evaluate(() => document.activeElement.id);
      const fits = async () => assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, page.url());
      const query = async value => {
        await page.fill('#q', value);
        await page.press('#q', 'Enter');
        assert.equal(get('q'), value);
      };
      await load();
      await page.click('.age-yes');
      await page.click('#quick-kind [data-v="Вино"]');
      assert.equal(get('kind'), 'Вино');
      assert.equal(await page.locator('[data-group="kind"] [value="Вино"]').isChecked(), true);
      await page.click('#all-kinds');
      assert.equal(await page.locator('#filters-dialog').isVisible(), true);
      await page.keyboard.press('Escape');
      assert.equal(await focus(), 'all-kinds');
      await query('Rioja');
      await page.click('#find-chain');
      assert.equal(await focus(), 'find-net');
      assert.ok((await page.locator('#close-filters').boundingBox()).y >= 0);
      await page.fill('#find-net', lang === 'ru' ? 'Magnit' : 'Магнит');
      assert.equal(await page.locator('[data-group="net"] .opt:visible').count(), 1);
      await page.check('[data-group="net"] [value="Магнит"]');
      assert.equal(get('net'), 'Магнит');
      await page.click('#reset-mobile');
      assert.equal(await page.inputValue('#find-net'), '');
      assert.equal(get('net'), null);
      assert.equal(get('kind'), null);
      assert.equal(get('q'), 'Rioja');
      await page.click('#show-results');
      assert.equal(await page.inputValue('#q'), 'Rioja');
      await page.click('#open-filters');
      await page.keyboard.press('Shift+Tab');
      assert.equal(await focus(), 'show-results');
      await page.keyboard.press('Tab');
      assert.equal(await focus(), 'close-filters');
      await page.keyboard.press('Escape');
      assert.equal(await focus(), 'open-filters');
      await page.click('#open-filters');
      await page.setViewportSize({width:1024,height:740});
      await page.locator('dialog').waitFor({state:'hidden'});
      assert.equal(await page.locator('#list-view > #filters:visible').count(), 1);
      await page.check('[data-group="st"] [value="n"]');
      await page.click('#reset-all');
      assert.equal(get('q'), 'Rioja');
      assert.equal(get('st'), null);
      await query('Арарат мёд');
      assert.equal(await page.locator('[data-action="all-statuses"]').count(), 1);
      assert.match(await page.innerText('.empty'), lang === 'ru' ? /Невеганское.*1 запись/ : /Not vegan.*1 entry/);
      await page.click('.empty [data-action="all-statuses"]');
      await page.click('[data-id="reply-ararat-honey"]');
      assert.ok(await page.isVisible('.card-status .st-n'));
      await page.click('[data-back]');
      await page.locator('#list-view').waitFor({state:'visible'});
      assert.equal(await page.evaluate(() => document.activeElement.dataset.id), 'reply-ararat-honey');
      await page.click('[data-id="reply-ararat-honey"]');
      await page.click('#clear-q');
      assert.equal(get('id'), null);
      assert.equal(get('q'), null);
      assert.ok(await page.isVisible('#results'));
      await page.setViewportSize({width:320,height:640});
      await query('x'.repeat(160));
      await fits();
      // One matching product may appear in several retail chains.
      await load({q:multi[3], net:noChain});
      const tip = page.locator('.empty [data-remove="net"]');
      const count = Number((await tip.locator('..').innerText()).match(/\d+/)[0]);
      await tip.click();
      assert.equal(count, Number((await page.innerText('#pager .range')).split(' ').pop()));
      await load({id:'499a3aaef3'});
      assert.equal(await page.locator('.evidence-dates [datetime="2016-01"]').count(), 1);
      await fits();
      await load({id:'reply-kkz-dagestan-13'});
      assert.equal(await page.locator('.source a[href^="kizlyar-brandy-factory.html"]').count(), 1);
      // Narrow cards must fit without breaking a one-word field label across lines.
      const labels = page.locator('#card-view dl.kv dt');
      await page.evaluate(() => document.fonts.ready);
      assert.ok(await labels.count());
      assert.deepEqual(await labels.evaluateAll(nodes => nodes.filter(dt => {
        const range = document.createRange();
        range.selectNodeContents(dt);
        return !/\s/.test(dt.textContent.trim()) && range.getClientRects().length > 1;
      }).map(dt => dt.textContent)), []);
      await fits();
      await load({id:'7eacf7fe73'}, 'nonalcoholic.html');
      assert.match(await page.innerText('.card-status .price-band'), /330/);
      await fits();
      await load({q:'Carl Jung Merlot'});
      await page.click('.other-section');
      await page.locator('[data-id="eb88569786"]').waitFor();
      assert.equal(get('q'), 'Carl Jung Merlot');
      assert.equal(get('lang'), lang);
      assert.equal(new URL(page.url()).pathname, '/nonalcoholic.html');
      await load({p:'99999'});
      assert.equal(get('p'), (await page.innerText('#pager .cur')).replace(/\D/g, ''));
      for (const q of ['Цица белое шампанское', 'белое шампанское цица']) {
        await query(q);
        const wine = page.locator('#results a[data-id="g-vagrus-tsitsa-sparkling-white-semisweet"]');
        assert.equal(await wine.count(), 1, q);
        assert.doesNotMatch(await wine.locator('.name').innerText(), /шампанское|champagne/i);
        assert.equal(await page.locator('#results a[data-id="kb-27640007b8"]').count(), 0, q);
      }
      assert.deepEqual(errors, []);
      await page.close();
      console.log(lang + ' catalogue: category shortcuts, search, reset, modal, hidden matches, focus, recovery counts, sources, prices, URLs passed');
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
