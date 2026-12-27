// Exercise catalogue transitions against the local build, with no external requests.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const site = path.resolve(__dirname, '../_site');
const origin = 'http://okleika.test/';

(async () => {
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'msedge' });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 840 } });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== new URL(origin).origin) return route.abort();
      const file = path.resolve(site, '.' + (url.pathname === '/' ? '/index.html' : url.pathname));
      if (!file.startsWith(site + path.sep) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
      return route.fulfill({ path: file });
    });
    const open = async (q, lang = 'ru') => {
      await page.goto(origin + '?' + new URLSearchParams({ lang, q }));
      await page.locator('#results li').first().waitFor();
    };
    const chain = page.locator('#find-chain');
    const card = page.locator('#card-view h1');
    const list = page.locator('#list-view');
    const id = () => new URL(page.url()).searchParams.get('id');

    // Keep the chain shortcut inactive while a response is pending, then simulate failure.
    let release;
    const pending = new Promise(resolve => { release = resolve; });
    await page.route('**/data/verified.json*', async route => {
      await pending;
      await route.fulfill({ status: 503, body: 'Retry' });
    }, { times: 1 });
    try {
      await page.goto(origin + '?lang=ru', { waitUntil: 'domcontentloaded' });
      await page.click('.age-yes');
      assert.ok(await chain.isDisabled());
    } finally { release(); }
    await page.locator('#retry').waitFor();
    assert.ok(await chain.isDisabled());
    await page.click('#retry');
    await page.locator('#results a[data-id]').first().waitFor();
    assert.ok(await chain.isEnabled());
    await chain.click();
    await page.locator('#filters-dialog[open] [data-group="net"]').waitFor();
    await page.click('#close-filters');

    // The card's history entry must carry its list position through Back and Forward.
    await open('Санто Стефано');
    const fifth = page.locator('#results a[data-id]').nth(4);
    await fifth.evaluate(a => a.scrollIntoView({ block: 'center', behavior: 'instant' }));
    const previousY = await page.evaluate(() => window.scrollY);
    const previousId = await fifth.getAttribute('data-id');
    assert.ok(previousY > 0);
    await fifth.click();
    await card.waitFor();
    assert.equal(id(), previousId);
    await page.goBack();
    await list.waitFor();
    await page.goForward();
    await card.waitFor();
    await page.click('[data-back]');
    await list.waitFor();
    assert.equal(id(), null);
    assert.equal(await page.evaluate(() => document.activeElement.dataset.id), previousId);
    assert.ok(Math.abs((await page.evaluate(() => window.scrollY)) - previousY) < 3);
    await page.goBack();
    await list.waitFor();
    assert.equal(id(), null);

    // Direct match in the other section is useful even alongside fuzzy local hits.
    for (const lang of ['ru', 'en']) {
      await open('Балтика', lang);
      await page.locator('.other-section').click();
      await page.locator('#results [data-id="na-baltika-0-slivochnoe"]').waitFor();
      const target = new URL(page.url());
      assert.equal(target.pathname, '/nonalcoholic.html');
      assert.equal(target.searchParams.get('q'), 'Балтика');
      assert.equal(target.searchParams.get('lang'), lang);
    }
    await open('Санто Стефано розе');
    await page.locator('[data-id="santo-stefano-rose-amabile-8-2018"]').waitFor();
    await open('Санто Стефано полусладкое');
    assert.ok(await page.locator('[data-id="santo-stefano-bianco-amabile-8-2018"]').isVisible());

    for (const [section, key, expectedPath] of [
      ['nonalcoholic.html', previousId, '/'],
      ['', 'na-baltika-0-slivochnoe', '/nonalcoholic.html'],
      ['nonalcoholic.html', 'unknown-product-xyz', '/nonalcoholic.html'],
    ]) {
      await page.goto(origin + section + '?lang=ru&id=' + key);
      await card.waitFor();
      assert.equal(id(), key);
      assert.equal(new URL(page.url()).pathname, expectedPath);
      assert.equal((await card.innerText()).includes('Запись не найдена'), key === 'unknown-product-xyz');
    }
    assert.deepEqual(errors, []);
    console.log('Catalogue navigation: retry, history, cross-section matches, Russian spelling and deep links passed');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
