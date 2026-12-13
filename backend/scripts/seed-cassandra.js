import 'dotenv/config';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import cassandra from 'cassandra-driver';

// Nhat ky demo dung ma chuan cua user trong MongoDB (ObjectId), lay tu seed-demo.json.
// Dong thoi don cac dong cua bo seed cu (user_id='u1') de khong con ban ghi mo coi.
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEMO_FILE = path.resolve(__dirname, '../../database/seed-demo.json');
const KEYSPACE = process.env.CASSANDRA_KEYSPACE || 'schedule_reminder';

const client = new cassandra.Client({
  contactPoints: [(process.env.CASSANDRA_CONTACT_POINTS || 'localhost').split(',')[0]],
  localDataCenter: process.env.CASSANDRA_DATACENTER || 'datacenter1',
});

function loadDemo() {
  if (!fs.existsSync(DEMO_FILE)) {
    throw new Error('Thiếu database/seed-demo.json — chạy npm run seed:mongo trước');
  }
  return JSON.parse(fs.readFileSync(DEMO_FILE, 'utf-8'));
}

function splitStatements(cql) {
  return cql
    .replace(/--.*$/gm, '')
    .split(';')
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
}

// Marker de nhan dien cac dong do seed sinh ra, phuc vu chay lai nhieu lan khong nhan doi
const SEED_META = JSON.stringify({ seed: true });

const dayOf = (d) => cassandra.types.LocalDate.fromString(
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
);

async function removeLegacyUser(legacyId) {
  const logs = await client.execute(
    'SELECT user_id, year_month, event_time, action FROM activity_logs WHERE user_id = ? ALLOW FILTERING',
    [legacyId]
  );
  for (const row of logs.rows) {
    await client.execute(
      'DELETE FROM activity_logs WHERE user_id = ? AND year_month = ? AND event_time = ? AND action = ?',
      [row.user_id, row.year_month, row.event_time, row.action],
      { prepare: true }
    );
  }

  const byAction = await client.execute(
    'SELECT user_id, action, year_month, event_time FROM activity_by_action WHERE user_id = ? ALLOW FILTERING',
    [legacyId]
  );
  for (const row of byAction.rows) {
    await client.execute(
      'DELETE FROM activity_by_action WHERE user_id = ? AND action = ? AND year_month = ? AND event_time = ?',
      [row.user_id, row.action, row.year_month, row.event_time],
      { prepare: true }
    );
  }

  const logins = await client.execute(
    'SELECT user_id, login_date, event_time FROM login_logs WHERE user_id = ?',
    [legacyId]
  );
  for (const row of logins.rows) {
    await client.execute(
      'DELETE FROM login_logs WHERE user_id = ? AND login_date = ? AND event_time = ?',
      [row.user_id, row.login_date, row.event_time],
      { prepare: true }
    );
  }

  // Counter chi cong/tru duoc: tru dung so dang co de dua ve 0
  const stats = await client.execute(
    'SELECT day, action, total FROM daily_activity_stats WHERE user_id = ? ALLOW FILTERING',
    [legacyId]
  );
  for (const row of stats.rows) {
    const total = typeof row.total?.toNumber === 'function' ? row.total.toNumber() : Number(row.total);
    if (!total) continue;
    await client.execute(
      'UPDATE daily_activity_stats SET total = total - ? WHERE user_id = ? AND day = ? AND action = ?',
      [cassandra.types.Long.fromNumber(total), legacyId, row.day, row.action],
      { prepare: true }
    );
  }

  const removed = logs.rows.length + byAction.rows.length + logins.rows.length;
  if (removed > 0) console.log(`[Cassandra] Đã dọn ${removed} dòng của mã demo cũ '${legacyId}'`);
}

// Xoa cac dong do lan seed truoc sinh ra (co metadata {seed:true} / device 'seed')
async function removeSeedSamples(userId, ym) {
  const logs = await client.execute(
    'SELECT event_time, action, metadata FROM activity_logs WHERE user_id = ? AND year_month = ?',
    [userId, ym]
  );
  let removed = 0;
  for (const row of logs.rows) {
    if (row.metadata !== SEED_META) continue;
    await client.execute(
      'DELETE FROM activity_logs WHERE user_id = ? AND year_month = ? AND event_time = ? AND action = ?',
      [userId, ym, row.event_time, row.action],
      { prepare: true }
    );
    await client.execute(
      'DELETE FROM activity_by_action WHERE user_id = ? AND action = ? AND year_month = ? AND event_time = ?',
      [userId, row.action, ym, row.event_time],
      { prepare: true }
    );
    await client.execute(
      'UPDATE daily_activity_stats SET total = total - 1 WHERE user_id = ? AND day = ? AND action = ?',
      [userId, dayOf(new Date(row.event_time)), row.action],
      { prepare: true }
    );
    removed += 1;
  }

  const logins = await client.execute(
    'SELECT login_date, event_time, device FROM login_logs WHERE user_id = ?',
    [userId]
  );
  for (const row of logins.rows) {
    if (row.device !== 'seed') continue;
    await client.execute(
      'DELETE FROM login_logs WHERE user_id = ? AND login_date = ? AND event_time = ?',
      [userId, row.login_date, row.event_time],
      { prepare: true }
    );
    removed += 1;
  }

  if (removed) console.log(`[Cassandra] Đã xoá ${removed} dòng seed của lần chạy trước`);
}

async function main() {
  const demo = loadDemo();
  const an = demo.users.find((u) => u.username === 'an');
  if (!an) throw new Error('seed-demo.json không có người dùng an');

  const cqlPath = path.resolve(__dirname, '../../database/cassandra/schema.cql');
  const statements = splitStatements(fs.readFileSync(cqlPath, 'utf-8'));

  console.log(`[Cassandra] Executing ${statements.length} statements...`);
  for (const stmt of statements) {
    await client.execute(stmt);
  }
  console.log('[Cassandra] Schema created.');

  await client.execute(`USE ${KEYSPACE}`);
  await removeLegacyUser('u1');

  const now = new Date();
  const ym = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
  await removeSeedSamples(an.id, ym);

  // Du lieu mau: 5 dong log cho nguoi dung demo, dung ma chuan cua MongoDB.
  // Chi dung cac action ma ung dung that su ghi (xem logActivity trong cassandraService.js);
  // 'list_events' la action cua bo seed cu, route doc khong con ghi log nen bo khoi mau.
  const samples = [
    ['login', an.id.slice(-6)],
    ['create_event', an.id.slice(-6)],
    ['update_event', an.id.slice(-6)],
    ['complete_event', an.id.slice(-6)],
    ['reminder_sent', an.id.slice(-6)],
  ];

  // Giong logActivity: log + bang phu trong mot batch, counter trong batch rieng
  // (Cassandra khong cho tron lenh counter voi lenh thuong trong cung mot batch).
  const logBatch = [];
  const counterBatch = [];
  for (let i = 0; i < samples.length; i++) {
    const t = new Date(now.getTime() - (samples.length - i) * 3600 * 1000);
    logBatch.push(
      {
        query: `INSERT INTO activity_logs (user_id, year_month, event_time, action, target_id, metadata)
         VALUES (?, ?, ?, ?, ?, ?)`,
        params: [an.id, ym, t, samples[i][0], samples[i][1], SEED_META],
      },
      {
        query: `INSERT INTO activity_by_action (user_id, action, year_month, event_time, target_id, metadata)
         VALUES (?, ?, ?, ?, ?, ?)`,
        params: [an.id, samples[i][0], ym, t, samples[i][1], SEED_META],
      }
    );
    counterBatch.push({
      query: `UPDATE daily_activity_stats SET total = total + 1
         WHERE user_id = ? AND day = ? AND action = ?`,
      params: [an.id, dayOf(t), samples[i][0]],
    });
  }
  await client.batch(logBatch, { prepare: true });
  await client.batch(counterBatch, { prepare: true });
  console.log(`[Cassandra] Seeded ${samples.length} log + counter cho ${an.username} (${an.id}).`);

  const loginAt = new Date(now.getTime() - (samples.length + 1) * 3600 * 1000);
  await client.execute(
    `INSERT INTO login_logs (user_id, login_date, event_time, ip, device, success)
     VALUES (?, ?, ?, ?, ?, ?)`,
    [an.id, dayOf(loginAt), loginAt, '127.0.0.1', 'seed', true],
    { prepare: true }
  );
  console.log('[Cassandra] Seeded một dòng login_logs cho người dùng demo.');

  await client.shutdown();
}

main().catch((err) => {
  console.error('[Cassandra] Seed failed:', err.message);
  process.exit(1);
});
