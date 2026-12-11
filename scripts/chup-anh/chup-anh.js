const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const OUT = path.resolve(__dirname, '../../docs/anh');
const BASE = 'http://127.0.0.1:3001';
const MONGO = 'http://127.0.0.1:8083';
const REDIS = 'http://127.0.0.1:8001';
const CASSANDRA = 'http://127.0.0.1:8002';
const NEO4J = 'http://127.0.0.1:7474/browser/';
const UID = '6b101321e1a14d7b8da5af50';
const MONGO_AUTH = { username: 'mongo', password: 'mongo-express-2026' };
const VIEWPORT = { width: 1440, height: 900 };

fs.mkdirSync(OUT, { recursive: true });

function out(name) {
  return path.join(OUT, name);
}

async function shot(page, name, fullPage = false) {
  await page.screenshot({ path: out(name), fullPage });
  console.log('shot', name);
}

async function mongoGoto(page, query, projection, aggregate = false) {
  const url = new URL(`${MONGO}/db/schedule_reminder/events`);
  if (query) url.searchParams.set('query', JSON.stringify(query));
  if (projection) url.searchParams.set('projection', JSON.stringify(projection));
  if (aggregate) url.searchParams.set('runAggregate', 'on');
  await page.goto(url.toString(), { waitUntil: 'networkidle' });
  await page.waitForTimeout(800);
}

async function redisAccept(page) {
  await page.goto(REDIS, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  const submit = page.getByRole('button', { name: 'Submit' });
  if (await submit.count()) {
    for (const id of ['recommended', 'analytics', 'notifications', 'eula']) {
      const sw = page.locator(`[data-testid="switch-option-${id}"]`);
      if (await sw.count() && (await sw.getAttribute('aria-checked')) !== 'true') await sw.click();
    }
    if (!(await submit.isDisabled())) {
      await submit.click();
      await page.waitForTimeout(3000);
    }
  }
}

async function redisDbId() {
  const res = await fetch(`${REDIS}/api/databases`);
  const list = await res.json();
  let db = list.find((x) => x.name === 'schedule_reminder');
  if (!db) {
    const r = await fetch(`${REDIS}/api/databases`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: 'schedule_reminder', host: 'redis', port: 6379, db: 0 }),
    });
    db = await r.json();
  }
  return db.id;
}

async function kassandraConnect(page) {
  await page.goto(CASSANDRA, { waitUntil: 'networkidle' });
  const cont = page.getByRole('button', { name: 'Continue' });
  if (await cont.count()) {
    await cont.click();
    await page.waitForTimeout(1200);
  }
  let connect = page.getByRole('button', { name: 'Connect', exact: true });
  if (await connect.count() && await connect.isDisabled()) {
    await page.getByText('Manage connections', { exact: true }).click();
    await page.waitForTimeout(600);
    await page.getByRole('button', { name: '+ New profile' }).click();
    await page.waitForTimeout(600);
    const ins = page.locator('input');
    await ins.nth(0).fill('schedule_reminder');
    await ins.nth(1).fill('cassandra');
    await ins.nth(2).fill('9042');
    await ins.nth(3).fill('schedule_reminder');
    await page.getByRole('button', { name: 'Create', exact: true }).click();
    await page.waitForTimeout(1500);
    connect = page.getByRole('button', { name: 'Connect', exact: true });
  }
  if (await connect.count() && !(await connect.isDisabled())) {
    await connect.click();
    await page.waitForTimeout(6000);
  }
  await page.locator('.monaco-editor').waitFor({ timeout: 15000 });
}

async function cql(page, sql) {
  await page.locator('.monaco-editor').click();
  await page.keyboard.press('Control+A');
  await page.keyboard.insertText(sql);
  await page.getByRole('button', { name: 'Execute Query' }).click();
  await page.waitForTimeout(2200);
}

async function neo4jConnect(page) {
  await page.goto(NEO4J, { waitUntil: 'networkidle' });
  await page.getByText('Connect to instance', { exact: true }).first().click();
  await page.waitForTimeout(500);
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
  const context = (extra = {}) => browser.newContext({ viewport: VIEWPORT, ignoreHTTPSErrors: true, ...extra });

  // 5.1 - danh sach 3 su kien cua an
  {
    const ctx = await context({ httpCredentials: MONGO_AUTH });
    const page = await ctx.newPage();
    await mongoGoto(page,
      { userId: UID },
      { title: 1, startAt: 1, status: 1, priority: 1 });
    await page.getByText(/3 documents retrieved/).waitFor({ timeout: 10000 });
    await shot(page, 'hinh-5-1.png');
    await ctx.close();
  }

  // 5.2 - dem theo status
  {
    const ctx = await context({ httpCredentials: MONGO_AUTH });
    const page = await ctx.newPage();
    await mongoGoto(page,
      [{ $group: { _id: '$status', count: { $sum: 1 } } }, { $sort: { count: -1 } }],
      null, true);
    await page.getByText(/1 documents retrieved/).waitFor({ timeout: 10000 });
    await shot(page, 'hinh-5-2.png');
    await ctx.close();
  }

  // 5.3 - full-text NoSQL
  {
    const ctx = await context({ httpCredentials: MONGO_AUTH });
    const page = await ctx.newPage();
    await mongoGoto(page,
      { $text: { $search: 'NoSQL' } },
      { title: 1, score: { $meta: 'textScore' } });
    await page.getByText(/2 documents retrieved/).waitFor({ timeout: 10000 });
    await shot(page, 'hinh-5-3.png');
    await ctx.close();
  }

  // 5.4 - danh sach index cua events
  {
    const ctx = await context({ httpCredentials: MONGO_AUTH });
    const page = await ctx.newPage();
    await mongoGoto(page);
    await page.locator('#indexes').waitFor({ timeout: 10000 });
    await page.evaluate(() => {
      document.querySelector('#indexes').scrollIntoView({ block: 'start' });
      window.scrollBy(0, -70);
    });
    await page.waitForTimeout(700);
    await shot(page, 'hinh-5-4.png');
    await ctx.close();
  }

  // 5.5 + 5.6 - RedisInsight CLI
  {
    const ctx = await context();
    const page = await ctx.newPage();
    await redisAccept(page);
    const id = await redisDbId();
    await page.goto(`${REDIS}/${id}/browser`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(3000);
    await page.getByText('CLI', { exact: true }).first().click();
    await page.waitForTimeout(1200);
    const input = page.locator('[data-testid=cli-command]');
    const run = async (cmd) => {
      await input.evaluate((el) => el.focus());
      await page.keyboard.insertText(cmd);
      await page.keyboard.press('Enter');
      await page.waitForTimeout(1300);
    };
    await run('SCAN 0 MATCH session:* COUNT 100');
    const txt = await page.locator('body').innerText();
    const key = (txt.match(/"((?:session:)[^"]+)"/) || [])[1];
    if (key) await run(`TTL ${key}`);
    await shot(page, 'hinh-5-5.png');
    await run('ZREVRANGE leaderboard:productivity 0 4 WITHSCORES');
    await shot(page, 'hinh-5-6.png');
    await ctx.close();
  }

  // 5.7 + 5.8 - Kassandra
  {
    const ctx = await context();
    const page = await ctx.newPage();
    await kassandraConnect(page);
    await cql(page,
      "SELECT event_time, action, target_id FROM schedule_reminder.activity_logs WHERE user_id = '6b101321e1a14d7b8da5af50' AND year_month = '2026-12' LIMIT 5;");
    await shot(page, 'hinh-5-7.png');
    await cql(page,
      "SELECT table_name, default_time_to_live FROM system_schema.tables WHERE keyspace_name = 'schedule_reminder';");
    await shot(page, 'hinh-5-8.png');
    await ctx.close();
  }

  // 5.9 + 5.10 - Neo4j Browser
  {
    const ctx = await context();
    const page = await ctx.newPage();
    await neo4jConnect(page);
    await cypher(page,
      "MATCH (u:User {username:'an'})-[:CREATED]->(e:Event) OPTIONAL MATCH (e)-[:TAGGED_WITH]->(t:Tag) RETURN u,e,t");
    const zoom = page.getByTitle('Zoom in');
    if (await zoom.count()) {
      for (let i = 0; i < 3; i++) { await zoom.first().click(); await page.waitForTimeout(300); }
    }
    await shot(page, 'hinh-5-9.png');
    await cypher(page,
      "MATCH (u:User {username:'an'})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event) WHERE NOT (u)-[:CREATED]->(e) RETURN e.title AS title, collect(t.name) AS matchedTags, count(t) AS score ORDER BY score DESC LIMIT 5");
    const table = page.locator('[data-testid=result-view-table]').last();
    if (await table.count()) await table.click();
    await page.waitForTimeout(800);
    await shot(page, 'hinh-5-10.png');
    await ctx.close();
  }

  // 6.1 - dang nhap
  {
    const ctx = await context();
    const page = await ctx.newPage();
    await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
    await page.getByText('Tài khoản dùng thử:').waitFor({ timeout: 10000 });
    await shot(page, 'hinh-6-1.png');
    await ctx.close();
  }

  // 6.2 - collection events tren mongo-express
  {
    const ctx = await context({ httpCredentials: MONGO_AUTH });
    const page = await ctx.newPage();
    await mongoGoto(page, {}, { title: 1, startAt: 1, status: 1, priority: 1 });
    await page.getByText(/8 documents retrieved/).waitFor({ timeout: 10000 });
    await shot(page, 'hinh-6-2.png', true);
    await ctx.close();
  }

  // 6.3 - 6.6 - giao dien React
  {
    const ctx = await context();
    const page = await ctx.newPage();
    await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
    const ins = page.locator('input');
    await ins.nth(0).fill('an');
    await ins.nth(1).fill('password123');
    await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
    await page.getByText('Danh sách sự kiện').waitFor({ timeout: 10000 });
    await page.waitForTimeout(1000);
    await shot(page, 'hinh-6-3.png', true);

    await page.getByRole('button', { name: 'Ghi chú' }).click();
    await page.getByText('Ý tưởng đồ án').waitFor({ timeout: 10000 });
    await shot(page, 'hinh-6-4.png', true);

    await page.getByRole('button', { name: 'Gợi ý' }).click();
    await page.getByText('Gợi ý sự kiện theo sở thích').waitFor({ timeout: 10000 });
    await page.waitForTimeout(800);
    await shot(page, 'hinh-6-5.png', true);

    await page.getByRole('button', { name: 'Lịch sử' }).click();
    await page.getByText('Thống kê hoạt động theo ngày').waitFor({ timeout: 10000 });
    await page.waitForTimeout(800);
    await shot(page, 'hinh-6-6.png', true);
    await ctx.close();
  }

  await browser.close();
  console.log('DONE', OUT);
})();
