import { useEffect, useState } from 'react';
import api from '../services/api.js';
import { dinhDangNgay, giaTriNhap } from '../lib/format.js';
import { EmptyState, ErrorAlert, Field, Icon, TagSelector, icons } from '../components/ui.jsx';

const emptyForm = {
  title: '',
  description: '',
  location: '',
  startAt: '',
  endAt: '',
  tags: [],
  priority: 'medium',
  reminderMinutes: 30,
  recurrence: 'none',
};

const LAP = {
  daily: 'Hằng ngày',
  weekly: 'Hằng tuần',
  monthly: 'Hằng tháng',
};

const UU_TIEN = {
  high: { nhan: 'Cao', cham: 'bg-rose-500', thanh: 'from-rose-400 to-rose-500', badge: 'badge-high' },
  medium: { nhan: 'Trung bình', cham: 'bg-amber-500', thanh: 'from-amber-400 to-orange-500', badge: 'badge-medium' },
  low: { nhan: 'Thấp', cham: 'bg-slate-400', thanh: 'from-slate-300 to-slate-400', badge: 'badge-low' },
};

const TRANG_THAI = [
  { key: 'all', label: 'Tất cả' },
  { key: 'pending', label: 'Đang làm' },
  { key: 'done', label: 'Đã xong' },
];

export default function Events() {
  const [items, setItems] = useState([]);
  const [stats, setStats] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [showExtra, setShowExtra] = useState(false);
  const [statusFilter, setStatusFilter] = useState('all');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [confirmDeleteId, setConfirmDeleteId] = useState('');

  async function load() {
    try {
      const data = await api.listEvents();
      setItems(data.items || data);
      setStats(await api.eventStats());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    if (!modalOpen) return;
    function onKey(e) {
      if (e.key === 'Escape') closeModal();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [modalOpen, editingId]);

  function openCreate() {
    setEditingId('');
    setForm(emptyForm);
    setShowExtra(false);
    setError('');
    setModalOpen(true);
  }

  function startEdit(ev) {
    setEditingId(ev._id);
    setForm({
      title: ev.title || '',
      description: ev.description || '',
      location: ev.location || '',
      startAt: giaTriNhap(ev.startAt),
      endAt: giaTriNhap(ev.endAt),
      tags: Array.isArray(ev.tags) ? ev.tags : [],
      priority: ev.priority || 'medium',
      reminderMinutes: ev.reminders?.[0]?.minutesBefore ?? 30,
      recurrence: ev.recurrence?.rule || 'none',
    });
    setShowExtra(true);
    setError('');
    setModalOpen(true);
  }

  function closeModal() {
    setModalOpen(false);
    setEditingId('');
    setForm(emptyForm);
  }

  async function save(e) {
    e.preventDefault();
    setError('');
    if (!form.startAt) {
      setError('Vui lòng chọn thời gian bắt đầu');
      return;
    }
    const start = new Date(form.startAt);
    const end = form.endAt ? new Date(form.endAt) : start;
    if (end.getTime() < start.getTime()) {
      setError('Thời gian kết thúc phải sau thời gian bắt đầu');
      return;
    }
    const payload = {
      title: form.title,
      description: form.description,
      location: form.location,
      startAt: start.toISOString(),
      endAt: end.toISOString(),
      tags: Array.isArray(form.tags) ? form.tags : [],
      priority: form.priority,
      reminders: [{ minutesBefore: Math.max(0, Number(form.reminderMinutes) || 0), channel: 'push' }],
      recurrence: { rule: form.recurrence },
    };
    try {
      if (editingId) await api.updateEvent(editingId, payload);
      else await api.createEvent(payload);
      closeModal();
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function complete(id) {
    try {
      await api.completeEvent(id);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(id) {
    if (confirmDeleteId !== id) {
      setConfirmDeleteId(id);
      return;
    }
    try {
      await api.deleteEvent(id);
      setConfirmDeleteId('');
      if (editingId === id) closeModal();
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  function resetFilters() {
    setStatusFilter('all');
    setPriorityFilter('');
    setSearchQuery('');
  }

  const byStatus = Object.fromEntries((stats?.byStatus || []).map((s) => [s._id, s.count]));
  const fallbackDone = items.filter((ev) => ev.status === 'done').length;
  const doneCount = byStatus.done ?? fallbackDone;
  const pendingCount = byStatus.pending ?? items.length - fallbackDone;
  const counts = { all: doneCount + pendingCount, pending: pendingCount, done: doneCount };

  const qLower = searchQuery.trim().toLowerCase();
  const filtered = items.filter((ev) => {
    const statusOk =
      statusFilter === 'all' ||
      (statusFilter === 'pending' ? ev.status !== 'done' : ev.status === 'done');
    const priorityOk = !priorityFilter || (ev.priority || 'medium') === priorityFilter;
    const queryOk =
      !qLower ||
      (ev.title || '').toLowerCase().includes(qLower) ||
      (ev.description || '').toLowerCase().includes(qLower) ||
      (ev.tags || []).some((t) => t.toLowerCase().includes(qLower));
    return statusOk && priorityOk && queryOk;
  });

  const now = Date.now();
  const overdueCount = items.filter(
    (ev) => ev.status !== 'done' && new Date(ev.startAt).getTime() < now
  ).length;

  const statCards = [
    { label: 'Tổng sự kiện', value: counts.all, accent: 'text-brand-700 bg-brand-50' },
    { label: 'Đang làm', value: pendingCount, accent: 'text-amber-600 bg-amber-50' },
    { label: 'Đã xong', value: doneCount, accent: 'text-emerald-600 bg-emerald-50' },
    { label: 'Quá hạn', value: overdueCount, accent: 'text-rose-600 bg-rose-50' },
  ];

  return (
    <div>
      <div className="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {statCards.map((s) => (
          <div key={s.label} className="card flex items-center gap-3 p-4">
            <span className={`grid size-9 shrink-0 place-items-center rounded-xl text-sm font-bold ${s.accent}`}>
              {s.value}
            </span>
            <span className="text-xs font-medium text-slate-500">{s.label}</span>
          </div>
        ))}
      </div>

      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex gap-1 rounded-full border border-slate-200 bg-slate-50 p-1">
          {TRANG_THAI.map((t) => (
            <button
              key={t.key}
              type="button"
              className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm transition ${
                statusFilter === t.key
                  ? 'bg-white font-semibold text-slate-900 shadow-sm'
                  : 'font-medium text-slate-500 hover:text-slate-900'
              }`}
              onClick={() => setStatusFilter(t.key)}
            >
              {t.label}
              <span className="text-[11px] text-slate-400">{counts[t.key]}</span>
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            type="search"
            className="input h-10 w-44 sm:w-52"
            placeholder="Tìm sự kiện, nhãn…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            aria-label="Tìm kiếm sự kiện"
          />
          <span className="relative">
            <select
              className="select h-10 w-auto pr-9"
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
              aria-label="Lọc theo ưu tiên"
            >
              <option value="">Mọi ưu tiên</option>
              <option value="high">Cao</option>
              <option value="medium">Trung bình</option>
              <option value="low">Thấp</option>
            </select>
            <span className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-slate-400">
              {icons.chevronDown}
            </span>
          </span>
          <button className="btn btn-primary" type="button" onClick={openCreate}>
            {icons.plus}
            Thêm sự kiện
          </button>
        </div>
      </div>

      <ErrorAlert className="mb-4">{!modalOpen && error}</ErrorAlert>

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <div className="card space-y-3 p-5" key={i}>
              <div className="skeleton h-4 w-2/3" />
              <div className="skeleton h-3 w-1/2" />
              <div className="skeleton h-3 w-5/6" />
              <div className="skeleton h-8 w-full" />
            </div>
          ))}
        </div>
      ) : filtered.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {filtered.map((ev) => {
            const uuTien = UU_TIEN[ev.priority] || UU_TIEN.medium;
            const done = ev.status === 'done';
            const overdue = !done && new Date(ev.startAt).getTime() < now;
            return (
              <article
                key={ev._id}
                className="group card relative flex flex-col overflow-hidden p-5 transition duration-200 hover:-translate-y-0.5 hover:shadow-[0_24px_48px_-24px_rgba(15,23,42,0.35)]"
              >
                <span
                  aria-hidden="true"
                  className={`absolute inset-x-0 top-0 h-1 bg-linear-to-r ${
                    done ? 'from-emerald-400 to-teal-500' : uuTien.thanh
                  }`}
                />
                <div className="flex items-start gap-2">
                  <span className={`mt-1.5 size-2 shrink-0 rounded-full ${done ? 'bg-emerald-500' : uuTien.cham}`} />
                  <h4
                    className={`min-w-0 flex-1 font-display text-[15px] leading-snug font-bold ${
                      done ? 'text-slate-400' : 'text-slate-900'
                    }`}
                    title={ev.title}
                  >
                    {ev.title}
                  </h4>
                  <span className={`text-[11px] ${done ? 'badge-done' : uuTien.badge}`}>
                    {done ? 'Đã xong' : uuTien.nhan}
                  </span>
                </div>

                <div className={`mt-3 flex items-center gap-1.5 text-[13px] ${overdue ? 'text-rose-600' : 'text-slate-500'}`}>
                  <span className="text-slate-400">{icons.clock}</span>
                  <span>{dinhDangNgay(ev.startAt)}</span>
                  {overdue && <span className="ml-1 font-semibold">· Quá hạn</span>}
                </div>

                {(ev.reminders?.[0] || (ev.recurrence?.rule && ev.recurrence.rule !== 'none')) && (
                  <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-400">
                    {ev.reminders?.[0] && (
                      <span className="inline-flex items-center gap-1">
                        {icons.bell}
                        Nhắc trước {ev.reminders[0].minutesBefore} phút
                      </span>
                    )}
                    {ev.recurrence?.rule && ev.recurrence.rule !== 'none' && (
                      <span className="inline-flex items-center gap-1">
                        {icons.repeat}
                        {LAP[ev.recurrence.rule] || 'Lặp lại'}
                      </span>
                    )}
                  </div>
                )}

                {ev.location && (
                  <div className="mt-1.5 flex items-center gap-1.5 text-[13px] text-slate-500">
                    <span className="text-slate-400">{icons.pin}</span>
                    <span className="truncate">{ev.location}</span>
                  </div>
                )}

                {ev.description && (
                  <p className="mt-2.5 line-clamp-2 text-[13px] leading-relaxed text-slate-500">{ev.description}</p>
                )}

                {(ev.tags || []).length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {ev.tags.map((t) => (
                      <span className="tag" key={t}>
                        #{t}
                      </span>
                    ))}
                  </div>
                )}

                <footer className="mt-4 flex items-center gap-1 border-t border-slate-100 pt-3 opacity-70 transition group-hover:opacity-100 group-focus-within:opacity-100 max-lg:opacity-100">
                  <button
                    className="icon-btn"
                    onClick={() => complete(ev._id)}
                    disabled={done}
                    title={done ? 'Sự kiện đã hoàn thành' : 'Đánh dấu hoàn thành và cộng điểm'}
                  >
                    {icons.check}
                    Xong
                  </button>
                  <button className="icon-btn" onClick={() => startEdit(ev)}>
                    {icons.pencil}
                    Sửa
                  </button>
                  {confirmDeleteId === ev._id ? (
                    <div className="ml-auto flex items-center gap-1">
                      <button
                        className="icon-btn bg-rose-50 text-rose-600 hover:bg-rose-100"
                        onClick={() => remove(ev._id)}
                      >
                        {icons.trash}
                        Xác nhận xoá
                      </button>
                      <button className="icon-btn" onClick={() => setConfirmDeleteId('')}>
                        Huỷ
                      </button>
                    </div>
                  ) : (
                    <button
                      className="icon-btn ml-auto hover:bg-rose-50 hover:text-rose-600"
                      onClick={() => remove(ev._id)}
                    >
                      {icons.trash}
                      Xoá
                    </button>
                  )}
                </footer>
              </article>
            );
          })}
        </div>
      ) : (
        <EmptyState
          text={items.length === 0 ? 'Chưa có sự kiện nào.' : 'Không có sự kiện khớp bộ lọc.'}
          action={
            items.length === 0 ? (
              <button className="btn btn-primary" type="button" onClick={openCreate}>
                {icons.plus}
                Thêm sự kiện đầu tiên
              </button>
            ) : (
              <button className="btn btn-ghost" type="button" onClick={resetFilters}>
                Xoá bộ lọc
              </button>
            )
          }
        />
      )}

      {modalOpen && (
        <div
          className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-slate-950/50 p-4 backdrop-blur-sm"
          onMouseDown={(e) => e.target === e.currentTarget && closeModal()}
        >
          <div className="card my-auto w-full max-w-xl rounded-3xl p-6" role="dialog" aria-modal="true" aria-labelledby="modal-title">
            <div className="mb-5 flex items-center justify-between">
              <h2 id="modal-title" className="text-xl font-extrabold text-slate-900">
                {editingId ? 'Sửa sự kiện' : 'Thêm sự kiện'}
              </h2>
              <button
                className="grid size-9 place-items-center rounded-xl text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
                type="button"
                onClick={closeModal}
                aria-label="Đóng"
              >
                {icons.close}
              </button>
            </div>

            <ErrorAlert className="mb-4">{error}</ErrorAlert>

            <form onSubmit={save} className="space-y-4">
              <Field label="Việc cần làm">
                <input
                  className="input"
                  placeholder="Ví dụ: Họp nhóm đồ án NoSQL"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  autoFocus
                  required
                />
              </Field>

              <Field label="Bắt đầu">
                <input
                  className="input"
                  type="datetime-local"
                  value={form.startAt}
                  onChange={(e) => setForm({ ...form, startAt: e.target.value })}
                  required
                />
              </Field>

              <div>
                <span className="field-label">Ưu tiên</span>
                <div className="grid grid-cols-3 gap-2">
                  {Object.entries(UU_TIEN).map(([key, v]) => (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setForm({ ...form, priority: key })}
                      className={`h-10 rounded-xl border text-sm font-medium transition ${
                        form.priority === key
                          ? 'border-brand-500 bg-brand-50 text-brand-700'
                          : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                      }`}
                    >
                      {v.nhan}
                    </button>
                  ))}
                </div>
              </div>

              <button
                type="button"
                className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-brand-700 hover:text-brand-800"
                onClick={() => setShowExtra(!showExtra)}
              >
                <Icon size={14}>
                  <path d={showExtra ? 'M18 15l-6-6-6 6' : 'M6 9l6 6 6-6'} />
                </Icon>
                {showExtra ? 'Ẩn chi tiết' : 'Thêm chi tiết (địa điểm, nhãn, nhắc nhở)'}
              </button>

              {showExtra && (
                <div className="grid gap-4 border-t border-slate-100 pt-4 sm:grid-cols-2">
                  <Field label="Kết thúc">
                    <input
                      className="input"
                      type="datetime-local"
                      value={form.endAt}
                      onChange={(e) => setForm({ ...form, endAt: e.target.value })}
                    />
                  </Field>
                  <Field label="Địa điểm">
                    <input
                      className="input"
                      placeholder="Ví dụ: Thư viện trường"
                      value={form.location}
                      onChange={(e) => setForm({ ...form, location: e.target.value })}
                    />
                  </Field>
                  <div className="sm:col-span-2">
                    <span className="field-label">Nhãn (bấm để chọn)</span>
                    <TagSelector
                      selected={form.tags}
                      available={Array.from(new Set(items.flatMap((ev) => ev.tags || [])))}
                      onChange={(nextTags) => setForm({ ...form, tags: nextTags })}
                    />
                  </div>
                  <Field label="Nhắc trước (phút)">
                    <input
                      className="input"
                      type="number"
                      min="0"
                      value={form.reminderMinutes}
                      onChange={(e) => setForm({ ...form, reminderMinutes: e.target.value })}
                    />
                  </Field>
                  <Field label="Lặp lại" className="sm:col-span-2">
                    <select
                      className="select"
                      value={form.recurrence}
                      onChange={(e) => setForm({ ...form, recurrence: e.target.value })}
                    >
                      <option value="none">Không lặp</option>
                      <option value="daily">Hằng ngày</option>
                      <option value="weekly">Hằng tuần</option>
                      <option value="monthly">Hằng tháng</option>
                    </select>
                  </Field>
                  <Field label="Mô tả" className="sm:col-span-2">
                    <textarea
                      className="textarea"
                      rows={2}
                      placeholder="Nội dung cần chuẩn bị"
                      value={form.description}
                      onChange={(e) => setForm({ ...form, description: e.target.value })}
                    />
                  </Field>
                </div>
              )}

              <div className="flex justify-end gap-2 border-t border-slate-100 pt-5">
                <button className="btn btn-ghost" type="button" onClick={closeModal}>
                  Huỷ
                </button>
                <button className="btn btn-primary" type="submit">
                  {editingId ? 'Lưu thay đổi' : 'Thêm sự kiện'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
