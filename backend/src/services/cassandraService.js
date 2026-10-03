import { getCassandra } from '../config/cassandra.js';
import cassandra from 'cassandra-driver';

const KEYSPACE = process.env.CASSANDRA_KEYSPACE || 'schedule_reminder';

// Ghi log hanh dong (time-series). Partition theo user + thang, clustering theo thoi gian.
export async function logActivity({ userId, action, targetId = null, metadata = null }) {
  const now = new Date();
  const yyyymm = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
  const q = `INSERT INTO activity_logs
      (user_id, year_month, event_time, action, target_id, metadata)
      VALUES (?, ?, ?, ?, ?, ?)`;
  await getCassandra().execute(
    q,
    [userId, yyyymm, now, action, targetId, metadata ? JSON.stringify(metadata) : null],
    { prepare: true }
  );
}

// Truy van lich su theo user + thang
export async function getActivityHistory(userId, yearMonth, limit = 50) {
  const q = `SELECT user_id, event_time, action, target_id, metadata
      FROM activity_logs WHERE user_id = ? AND year_month = ?
      LIMIT ?`;
  const res = await getCassandra().execute(q, [userId, yearMonth, limit], { prepare: true });
  return res.rows;
}

// Truy van theo loai hanh dong (can ALLOW FILTERING hoac bang phu). O day dung bang log
// voi partition (user_id, year_month) nen loc action o tang ung dung cho gon.
export async function getActivityByAction(userId, yearMonth, action, limit = 50) {
  const q = `SELECT user_id, event_time, action, target_id, metadata
      FROM activity_logs WHERE user_id = ? AND year_month = ?
      LIMIT ?`;
  const res = await getCassandra().execute(q, [userId, yearMonth, limit], { prepare: true });
  return res.rows.filter((r) => r.action === action);
}

// Thong ke so luong hanh dong theo ngay trong thang
export async function getDailyCounts(userId, yearMonth) {
  const rows = await getActivityHistory(userId, yearMonth, 1000);
  const counts = {};
  for (const r of rows) {
    const t = r.event_time instanceof Date ? r.event_time : new Date(r.event_time);
    const day = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')}`;
    counts[day] = (counts[day] || 0) + 1;
  }
  return Object.entries(counts)
    .map(([day, count]) => ({ day, count }))
    .sort((a, b) => a.day.localeCompare(b.day));
}

export { cassandra, KEYSPACE };
export default { logActivity, getActivityHistory, getActivityByAction, getDailyCounts };
