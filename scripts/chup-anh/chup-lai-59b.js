const { chromium } = require('playwright');
const path = require('path');
const OUT = path.resolve(__dirname, '../../docs/anh');
(async () => {
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, ignoreHTTPSErrors: true });
  const page = await ctx.newPage();
  await page.goto('http://127.0.0.1:7474/browser/', { waitUntil: 'networkidle' });
  await page.locator('input[name=hostname]').fill('127.0.0.1:7687');
  await page.locator('input[name=username]').fill('neo4j');
  await page.locator('input[name=password]').fill('password123');
  await page.getByRole('button', { name: 'Connect', exact: true }).click();
  await page.waitForTimeout(5000);
  const dismiss = page.getByRole('button', { name: 'Dismiss' });
  if (await dismiss.count()) await dismiss.first().click();
  await page.waitForTimeout(500);
  const ed = page.locator('[contenteditable=true]').last();
  await ed.click();
  await page.keyboard.press('Control+A');
  await page.keyboard.insertText("MATCH p=(u:User {username:'an'})-[:CREATED]->(e:Event) OPTIONAL MATCH q=(e)-[:TAGGED_WITH]->(t:Tag) RETURN p,q");
  await page.keyboard.press('Control+Enter');
  await page.waitForTimeout(5000);
  await page.keyboard.press('Escape');
  // list close-ish buttons
  const btns = await page.evaluate(() => Array.from(document.querySelectorAll('button')).map(b => ({label: b.getAttribute('aria-label'), title: b.title, text: (b.innerText||'').trim().slice(0,30)})).filter(x => /close|collapse|zoom|fit|expand/i.test((x.label||'')+' '+(x.title||''))));
  console.log(JSON.stringify(btns, null, 1));
  // try close welcome frame: buttons with aria-label Close frame, click the one in section containing :welcome (last)
  const closes = page.locator('[aria-label="Close frame"]');
  const n = await closes.count();
  console.log('close frames:', n);
  if (n > 1) { await closes.last().click(); await page.waitForTimeout(600); }
  // collapse sidebar if present
  const collapse = page.locator('[aria-label="Collapse Sidebar"], [title="Collapse Sidebar"]');
  if (await collapse.count()) await collapse.first().click();
  await page.waitForTimeout(400);
  const fit = page.locator('[aria-label="Zoom to fit"]');
  if (await fit.count()) await fit.first().click();
  await page.waitForTimeout(900);
  await page.screenshot({ path: path.join(OUT, 'hinh-5-9.png') });
  console.log('shot');
  await ctx.close(); await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
