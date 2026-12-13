import 'dotenv/config';
import cassandra from 'cassandra-driver';

// Doi chieu bang phu activity_by_action voi activity_logs (nguon su that).
// Ghi lai moi dong log con thieu va xoa dong thua. Chay lai nhieu lan khong doi ket qua.
// Chay: node scripts/rebuild-activity-by-action.js

const KEYSPACE = process.env.CASSANDRA_KEYSPACE || 'schedule_reminder';

const client = new cassandra.Client({
  contactPoints: [(process.env.CASSANDRA_CONTACT_POINTS || 'localhost').split(',')[0]],
  localDataCenter: process.env.CASSANDRA_DATACENTER || 'datacenter1',
  keyspace: KEYSPACE,
});

const timeOf = (value) => (value instanceof Date ? value.getTime() : new Date(value).getTime());
const keyOf = (row) => `${row.user_id}|${row.action}|${row.year_month}|${timeOf(row.event_time)}`;

async function main() {
  const logs = await client.execute(
    'SELECT user_id, action, year_month, event_time, target_id, metadata FROM activity_logs'
  );

  const wanted = new Map();
  for (const row of logs.rows) wanted.set(keyOf(row), row);

  for (const row of wanted.values()) {
    await client.execute(
      `INSERT INTO activity_by_action (user_id, action, year_month, event_time, target_id, metadata)
       VALUES (?, ?, ?, ?, ?, ?)`,
      [row.user_id, row.action, row.year_month, row.event_time, row.target_id, row.metadata],
      { prepare: true }
    );
  }

  const existing = await client.execute(
    'SELECT user_id, action, year_month, event_time FROM activity_by_action'
  );
  let removed = 0;
  for (const row of existing.rows) {
    if (wanted.has(keyOf(row))) continue;
    await client.execute(
      `DELETE FROM activity_by_action
       WHERE user_id = ? AND action = ? AND year_month = ? AND event_time = ?`,
      [row.user_id, row.action, row.year_month, row.event_time],
      { prepare: true }
    );
    removed += 1;
  }

  console.log(`[Rebuild] activity_logs: ${logs.rows.length} dong -> activity_by_action: ${wanted.size}, xoa ${removed} dong thua.`);
  await client.shutdown();
}

main().catch((err) => {
  console.error('[Rebuild] That bai:', err.message);
  process.exit(1);
});
