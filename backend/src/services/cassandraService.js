import { getCassandra } from '../config/cassandra.js';
import cassandra from 'cassandra-driver';

const KEYSPACE = process.env.CASSANDRA_KEYSPACE || 'schedule_reminder';
const { LocalDate } = cassandra.types;

// 'YYYY-MM-DD' va 'YYYY-MM' theo gio dia phuong cua may chu
function ymd(date = new Date()) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
}

function yyyymm(date = new Date()) {
  return ymd(date).slice(0, 7);
}

function toNumber(value) {
  return typeof value?.toNumber === 'function' ? value.toNumber() : Number(value);
}

// Ghi log hanh dong (time-series). Partition theo user + thang, clustering theo thoi gian.
// Best-effort: nhat ky la he thong eventual (BASE), khong duoc lam hong giao dich nghiep vu
// da ghi xong o MongoDB. Loi Cassandra chi canh bao, khong nem ra route (P0.7).
export async function logActivity({ userId, action, targetId = null, metadata = null }) {
  if (!userId) {
    console.warn(`[LOG] bo qua ${action}: thieu userId`);
    return;
  }
  const now = new Date();
  const yearMonth = yyyymm(now);
  const meta = metadata ? JSON.stringify(metadata) : null;

  // Cassandra khong cho tron lenh counter va lenh thuong trong cung mot batch
  // ("Counter and non-counter mutations cannot exist in the same batch"), nen dung hai batch:
  // (1) log chinh + bang phu theo hanh dong; (2) counter theo ngay, chi chay khi batch (1) thanh cong.
  // Loi o day chi canh bao, khong chan nghiep vu da ghi xong o MongoDB.
  try {
    await getCassandra().batch(
      [
        {
          query: `INSERT INTO activity_logs
            (user_id, year_month, event_time, action, target_id, metadata)
            VALUES (?, ?, ?, ?, ?, ?)`,
          params: [userId, yearMonth, now, action, targetId, meta],
        },
        {
          query: `INSERT INTO activity_by_action
            (user_id, action, year_month, event_time, target_id, metadata)
            VALUES (?, ?, ?, ?, ?, ?)`,
          params: [userId, action, yearMonth, now, targetId, meta],
        },
      ],
      { prepare: true }
    );
  } catch (err) {
    console.warn(`[LOG] loi ghi nhat ky ${action}: ${err.message}`);
    return;
  }

  try {
    await incrDailyStat(userId, ymd(now), action);
  } catch (err) {
    console.warn(`[STAT] loi cap nhat dem ngay ${action}: ${err.message}`);
  }
}

// Lich su dang nhap (thanh cong va that bai), partition theo user, clustering theo ngay + gio
export async function logLogin({ userId, ip = null, device = null, success = true }) {
  if (!userId) {
    console.warn('[LOGIN] bo qua: thieu userId');
    return;
  }
  try {
    const now = new Date();
    await getCassandra().execute(
      `INSERT INTO login_logs (user_id, login_date, event_time, ip, device, success)
       VALUES (?, ?, ?, ?, ?, ?)`,
      [userId, LocalDate.fromString(ymd(now)), now, ip, device, Boolean(success)],
      { prepare: true }
    );
  } catch (err) {
    console.warn(`[LOGIN] loi ghi lich su dang nhap: ${err.message}`);
  }
}

// Bang dem counter: cong 1 cho cap (nguoi dung, ngay, hanh dong). Tach khoi batch log vi
// Cassandra khong cho tron counter voi lenh thuong; logActivity goi ham nay sau khi log da ghi.
export async function incrDailyStat(userId, day, action) {
  await getCassandra().execute(
    `UPDATE daily_activity_stats SET total = total + 1
     WHERE user_id = ? AND day = ? AND action = ?`,
    [userId, LocalDate.fromString(day), action],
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

// Truy van theo loai hanh dong: doc thang partition (user_id, action) cua bang phu,
// khong doc activity_logs roi loc trong Node nua.
export async function getActivityByAction(userId, yearMonth, action, limit = 50) {
  const q = `SELECT user_id, action, year_month, event_time, target_id, metadata
      FROM activity_by_action WHERE user_id = ? AND action = ? AND year_month = ?
      LIMIT ?`;
  const res = await getCassandra().execute(
    q,
    [userId, action, yearMonth, limit],
    { prepare: true }
  );
  return res.rows;
}

// Thong ke so luong hanh dong theo ngay trong thang, doc thang tu bang dem counter
// (partition user_id, clustering day) thay vi doc 1000 dong log roi gom nhom.
export async function getDailyCounts(userId, yearMonth) {
  const [year, month] = yearMonth.split('-').map(Number);
  const lastDay = new Date(Date.UTC(year, month, 0)).getUTCDate();
  const start = LocalDate.fromString(`${yearMonth}-01`);
  const end = LocalDate.fromString(`${yearMonth}-${String(lastDay).padStart(2, '0')}`);

  const res = await getCassandra().execute(
    `SELECT day, action, total FROM daily_activity_stats
     WHERE user_id = ? AND day >= ? AND day <= ?`,
    [userId, start, end],
    { prepare: true }
  );

  const counts = {};
  for (const row of res.rows) {
    const day = String(row.day);
    counts[day] = (counts[day] || 0) + toNumber(row.total);
  }
  return Object.entries(counts)
    .filter(([, count]) => count > 0) // counter ve 0 sau khi hoan nguyen thi khong hien
    .map(([day, count]) => ({ day, count }))
    .sort((a, b) => a.day.localeCompare(b.day));
}

export { cassandra, KEYSPACE, ymd, yyyymm };
export default {
  logActivity, logLogin, incrDailyStat,
  getActivityHistory, getActivityByAction, getDailyCounts,
};
