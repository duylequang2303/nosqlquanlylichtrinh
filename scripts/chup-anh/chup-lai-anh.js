const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const OUT = path.resolve(__dirname, '../../docs/anh');
const NEO4J = 'http://127.0.0.1:7474/browser/';
const VIEWPORT = { width: 1440, height: 900 };

async function neo4jConnect(page) {
  await page.goto(NEO4J, { waitUntil: 'networkidle' });
  await page.locator('input[name=hostname]').fill('127.0.0.1:7687');
  await page.locator('input[name=username]').fill('neo4j');
  await page.locator('input[name=password]').fill('password123');
  await page.getByRole('button', { name: 'Connect', exact: true }).click();
  await page.waitForTimeout(5000);
  const dismiss = page.getByRole('button', { name: 'Dismiss' });
  if (await dismiss.count()) await dismiss.first().click();
  await page.waitForTimeout(500);
}

async function cypher(page, query) {
  const ed = page.locator('[contenteditable=true]').last();
  await ed.click();
  await page.keyboard.press('Control+A');
  await page.keyboard.insertText(query);
  await page.keyboard.press('Control+Enter');
  await page.waitForTimeout(5000);
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: VIEWPORT, ignoreHTTPSErrors: true });
  const page = await context.newPage();
  await neo4jConnect(page);

  // 5.9 - do thi an -> Event -> Tag, khong hop goi y, khong panel welcome
  await cypher(page,
    "MATCH p=(u:User {username:'an'})-[:CREATED]->(e:Event) OPTIONAL MATCH q=(e)-[:TAGGED_WITH]->(t:Tag) RETURN p,q");
  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);
  const fit = page.locator('[aria-label="Zoom to fit"]');
  if (await fit.count()) await fit.click();
  await page.waitForTimeout(800);
  const zoomIn = page.locator('[aria-label="Zoom in"]');
  if (await zoomIn.count()) { await zoomIn.click(); await page.waitForTimeout(300); }
  const collapse = page.locator('[title="Collapse Sidebar"]');
  if (await collapse.count()) await collapse.click();
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(OUT, 'hinh-5-9.png') });
  console.log('shot hinh-5-9.png');

  // 6.1 - man hinh dang nhap tron view (khong chua nhieu)
  const page2 = await context.newPage();
  await page2.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
  await page2.getByText('Tài khoản dùng thử:').waitFor({ timeout: 10000 });
  await page2.screenshot({ path: path.join(OUT, 'hinh-6-1.png') });
  console.log('shot hinh-6-1.png');

  await context.close();
  await browser.close();
  console.log('DONE');
})().catch((e) => { console.error(e); process.exit(1); });
