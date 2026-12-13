import 'dotenv/config';
import cassandra from 'cassandra-driver';

// Tinh lai bang dem daily_activity_stats tu activity_logs (nguon su that).
// Dung khi moi bat bang dem, hoac khi nghi ngo so lieu bi lech.
// Chay: node scripts/rebuild-daily-stats.js

const KEYSPACE = process.env.CASSANDRA_KEYSPACE || 'schedule_reminder';

const client = new cassandra.Client({
  contactPoints: [(process.env.CASSANDRA_CONTACT_POINTS || 'localhost').split(',')[0]],
  localDataCenter: process.env.CASSANDRA_DATACENTER || 'datacenter1',
  keyspace: KEYSPACE,
});

function dayOf(value) {
  const d = value instanceof Date ? value : new Date(value);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

async function main() {
  const wanted = new Map();

  const logs = await client.execute('SELECT user_id, year_month, event_time, action FROM activity_logs');
  for (const row of logs.rows) {
    const key = `${row.user_id}|${dayOf(row.event_time)}|${row.action}`;
    wanted.set(key, (wanted.get(key) || 0) + 1);
  }

  // Counter cua Cassandra chi cong/tru duoc, khong gan gia tri: dua tung khoa ve so mong
  // muon bang cach cong phan chenh lech (co the am).
  const current = new Map();
  const existing = await client.execute('SELECT user_id, day, action, total FROM daily_activity_stats');
  for (const row of existing.rows) {
    const total = typeof row.total?.toNumber === 'function' ? row.total.toNumber() : Number(row.total);
    current.set(`${row.user_id}|${String(row.day)}|${row.action}`, total);
  }

  const keys = new Set([...wanted.keys(), ...current.keys()]);
  let adjusted = 0;
  for (const key of keys) {
    const delta = (wanted.get(key) || 0) - (current.get(key) || 0);
    if (delta === 0) continue;
    const [userId, day, action] = key.split('|');
    await client.execute(
      'UPDATE daily_activity_stats SET total = total + ? WHERE user_id = ? AND day = ? AND action = ?',
      [cassandra.types.Long.fromNumber(delta), userId, cassandra.types.LocalDate.fromString(day), action],
      { prepare: true }
    );
    adjusted += 1;
  }

  console.log(`[Rebuild] ${logs.rows.length} dong log -> ${wanted.size} counter, chinh ${adjusted} khoa.`);
  await client.shutdown();
}

main().catch((err) => {
  console.error('[Rebuild] That bai:', err.message);
  process.exit(1);
});
