// Invoked by refresh_screenshots.py against its isolated temporary Flask server.
const assert = require('node:assert/strict');
const path = require('node:path');
const [base, packagePath, executablePath, output] = process.argv.slice(2);
const {chromium} = require(packagePath);

async function main() {
  const browser = await chromium.launch({headless: true, args: ['--no-sandbox'],
    ...(executablePath ? {executablePath} : {})});
  try {
    const context = await browser.newContext({viewport: {width: 1440, height: 1100}, reducedMotion: 'reduce'});
    const page = await context.newPage();
    const errors = [], external = [];
    page.on('pageerror', error => errors.push(String(error)));
    page.on('request', req => { if (new URL(req.url()).hostname !== '127.0.0.1') external.push(req.url()); });
    const go = async route => {
      const response = await page.goto(base + route);
      assert.equal(response.status(), 200, route);
      await page.evaluate(() => document.fonts.ready);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'Page overflow');
    };
    await go('/login');
    await page.getByRole('button', {name: 'Continue as Alice', exact: true}).click();
    await go('/');
    await page.screenshot({path: path.join(output, 'overview.png'), fullPage: true, animations: 'disabled'});
    await go('/lab');
    const ids = await page.locator('[data-challenge-id]').evaluateAll(nodes => nodes.map(node => Number(node.dataset.challengeId)));
    assert.deepEqual(ids, Array.from({length: 13}, (_, index) => index + 1));
    assert.match(await page.locator('[data-challenge-id="12"]').innerText(), /The Hidden Training Prompt/);
    assert.match(await page.locator('[data-challenge-id="13"]').innerText(), /Who Granted the Staff Role/);
    assert.equal(await page.locator('.level-card-progress strong').allTextContents().then(values => values.join('|')),
      '0 / 2 solved|0 / 4 solved|0 / 7 solved');
    await page.screenshot({path: path.join(output, 'mission-board.png'), fullPage: true, animations: 'disabled'});
    assert.deepEqual(errors, []);
    assert.deepEqual(external, []);
    console.log('Captured the current UI: 13 guided challenges, tracks 2/4/7, and challenges 12–13 present.');
    await context.close();
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
