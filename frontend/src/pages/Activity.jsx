import { useEffect, useState } from 'react';
import api from '../services/api.js';
import { gioDayDu, ngay } from '../lib/format.js';
import { EmptyText, ErrorAlert, Panel, Table } from '../components/ui.jsx';

const HANH_DONG = {
  create_event: 'Tạo sự kiện',
  update_event: 'Cập nhật sự kiện',
  complete_event: 'Hoàn thành sự kiện',
  delete_event: 'Xoá sự kiện',
  list_events: 'Xem danh sách sự kiện',
  create_note: 'Tạo ghi chú',
  update_note: 'Cập nhật ghi chú',
  delete_note: 'Xoá ghi chú',
  login: 'Đăng nhập',
  logout: 'Đăng xuất',
  reminder_sent: 'Gửi nhắc nhở',
};

function mauHanhDong(action = '') {
  if (action.startsWith('delete')) return 'bg-rose-500';
  if (action.startsWith('complete')) return 'bg-emerald-500';
  if (action === 'reminder_sent') return 'bg-amber-500';
  if (action.startsWith('create')) return 'bg-brand-500';
  return 'bg-slate-300';
}

function homNayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

export default function Activity() {
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState([]);
  const [points, setPoints] = useState(0);
  const [action, setAction] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        setHistory(action ? await api.activityHistoryByAction(action, 15) : await api.activityHistory(15));
      } catch (err) {
        setError(err.message);
      }
    })();
  }, [action]);

  useEffect(() => {
    (async () => {
      try {
        const [s, me] = await Promise.all([api.dailyStats(), api.myPoints()]);
        setStats(s);
        setPoints(me.points || 0);
      } catch (err) {
        setError(err.message);
      }
    })();
  }, []);

  const homNay = stats.find((s) => s.day === homNayISO())?.count || 0;
  const tuanNay = stats.slice(-7).reduce((tong, s) => tong + s.count, 0);
  const ganNhat = stats.slice(-7).reverse();
  const caoNhat = Math.max(1, ...ganNhat.map((s) => s.count));

  const tomTat = [
    { label: 'Điểm năng suất', value: points, accent: 'text-brand-700 bg-brand-50' },
    { label: 'Hoạt động hôm nay', value: homNay, accent: 'text-amber-600 bg-amber-50' },
    { label: '7 ngày gần nhất', value: tuanNay, accent: 'text-emerald-600 bg-emerald-50' },
  ];

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-3 gap-3">
        {tomTat.map((s) => (
          <div key={s.label} className="card flex flex-col gap-2 p-4">
            <span className={`w-fit rounded-lg px-2 py-0.5 text-sm font-bold ${s.accent}`}>{s.value}</span>
            <span className="text-[11px] leading-tight font-medium text-slate-500 sm:text-xs">{s.label}</span>
          </div>
        ))}
      </div>

      <Panel
        title="Hoạt động gần đây"
        desc={`${history.length} mục gần nhất`}
        badge="Cassandra"
        actions={
          <select
            className="select h-9 w-auto pr-8 text-[13px]"
            value={action}
            onChange={(e) => setAction(e.target.value)}
            aria-label="Lọc theo hành động"
          >
            <option value="">Tất cả hành động</option>
            {Object.entries(HANH_DONG).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        }
      >
        <ErrorAlert className="m-5">{error}</ErrorAlert>
        <Table columns={[{ label: 'Thời gian', className: 'w-44' }, { label: 'Hành động' }]}>
          {history.map((r, i) => (
            <tr key={i}>
              <td className="text-slate-500 tabular-nums">{gioDayDu(r.event_time)}</td>
              <td>
                <div className="flex items-center gap-2">
                  <span className={`size-1.5 shrink-0 rounded-full ${mauHanhDong(r.action)}`} />
                  <span className="font-medium text-slate-800">{HANH_DONG[r.action] || r.action}</span>
                </div>
              </td>
            </tr>
          ))}
        </Table>
        {history.length === 0 && <EmptyText>Chưa có hoạt động nào được ghi nhận.</EmptyText>}
      </Panel>

      <Panel title="Nhịp hoạt động 7 ngày" badge="Cassandra">
        <div className="space-y-3 p-5">
          {ganNhat.map((s) => (
            <div key={s.day} className="flex items-center gap-3">
              <span className="w-20 shrink-0 text-xs text-slate-500 tabular-nums">{ngay(s.day)}</span>
              <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-linear-to-r from-brand-400 to-emerald-500"
                  style={{ width: `${Math.max(6, (s.count / caoNhat) * 100)}%` }}
                />
              </div>
              <span className="w-6 shrink-0 text-right text-xs font-semibold text-slate-600">{s.count}</span>
            </div>
          ))}
        </div>
        {ganNhat.length === 0 && <EmptyText>Chưa có thống kê.</EmptyText>}
      </Panel>
    </div>
  );
}
