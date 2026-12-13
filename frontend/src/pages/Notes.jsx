import { useEffect, useState } from 'react';
import api from '../services/api.js';
import { dinhDangNgay } from '../lib/format.js';
import { EmptyState, ErrorAlert, Field } from '../components/ui.jsx';

const formRong = { title: '', content: '', tags: '', eventId: '' };

export default function Notes() {
  const [items, setItems] = useState([]);
  const [events, setEvents] = useState([]);
  const [form, setForm] = useState(formRong);
  const [editingId, setEditingId] = useState('');
  const [error, setError] = useState('');

  async function load() {
    try {
      const [notes, ev] = await Promise.all([api.listNotes(), api.listEvents()]);
      setItems(notes);
      setEvents(ev.items || ev);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function save(e) {
    e.preventDefault();
    setError('');
    const payload = {
      title: form.title,
      content: form.content,
      eventId: form.eventId || null,
      tags: form.tags
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean),
    };
    try {
      if (editingId) await api.updateNote(editingId, payload);
      else await api.createNote(payload);
      setForm(formRong);
      setEditingId('');
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  function startEdit(n) {
    setEditingId(n._id);
    setForm({
      title: n.title || '',
      content: n.content || '',
      tags: (n.tags || []).join(', '),
      eventId: n.eventId || '',
    });
  }

  function cancelEdit() {
    setEditingId('');
    setForm(formRong);
  }

  async function togglePin(n) {
    try {
      await api.updateNote(n._id, { pinned: !n.pinned });
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(id) {
    if (!window.confirm('Xoá ghi chú này?')) return;
    try {
      await api.deleteNote(id);
      if (editingId === id) cancelEdit();
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  function tenSuKien(id) {
    const ev = events.find((e) => e._id === id);
    return ev ? ev.title : '';
  }

  return (
    <div className="grid gap-5 lg:grid-cols-[360px_1fr] lg:items-start">
      <div className="card p-5 max-lg:order-last lg:sticky lg:top-6">
        <h3 className="text-base font-bold text-slate-900">{editingId ? 'Sửa ghi chú' : 'Ghi chú mới'}</h3>
        <p className="mt-0.5 text-[13px] text-slate-500">
          {editingId ? 'Cập nhật nội dung rồi lưu lại.' : 'Lưu lại điều bạn cần nhớ.'}
        </p>

        <ErrorAlert className="mt-4">{error}</ErrorAlert>

        <form onSubmit={save} className="mt-4 space-y-3.5">
          <Field label="Tiêu đề">
            <input
              className="input"
              placeholder="Ví dụ: Ý tưởng đồ án"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              required
            />
          </Field>
          <Field label="Nội dung">
            <textarea
              className="textarea"
              rows={4}
              placeholder="Ghi lại điều cần nhớ…"
              value={form.content}
              onChange={(e) => setForm({ ...form, content: e.target.value })}
            />
          </Field>
          <Field label="Gắn với sự kiện (không bắt buộc)">
            <select
              className="select"
              value={form.eventId}
              onChange={(e) => setForm({ ...form, eventId: e.target.value })}
            >
              <option value="">Không gắn</option>
              {events.map((ev) => (
                <option key={ev._id} value={ev._id}>
                  {ev.title} · {dinhDangNgay(ev.startAt)}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Nhãn (cách nhau bằng dấu phẩy)">
            <input
              className="input"
              placeholder="hoc-tap, y-tuong"
              value={form.tags}
              onChange={(e) => setForm({ ...form, tags: e.target.value })}
            />
          </Field>

          <div className="flex gap-2 pt-1">
            <button className="btn btn-primary flex-1" type="submit">
              {editingId ? 'Lưu thay đổi' : 'Lưu ghi chú'}
            </button>
            {editingId && (
              <button className="btn btn-ghost" type="button" onClick={cancelEdit}>
                Huỷ
              </button>
            )}
          </div>
        </form>
      </div>

      <div>
        {items.length === 0 ? (
          <EmptyState text="Chưa có ghi chú nào." />
        ) : (
          <div className="grid gap-4">
            {items.map((n) => (
              <article key={n._id} className="card flex flex-col p-5 transition hover:shadow-[0_24px_48px_-24px_rgba(15,23,42,0.35)]">
                <div className="flex items-start justify-between gap-2">
                  <h4 className="min-w-0 font-display text-[15px] font-bold text-slate-900">
                    {n.title || '(không có tiêu đề)'}
                  </h4>
                  <button
                    type="button"
                    className={`grid size-8 shrink-0 place-items-center rounded-lg transition ${
                      n.pinned ? 'bg-brand-50 text-brand-600' : 'text-slate-300 hover:bg-slate-100 hover:text-slate-500'
                    }`}
                    onClick={() => togglePin(n)}
                    title={n.pinned ? 'Bỏ ghim' : 'Ghim lên đầu'}
                    aria-label={n.pinned ? 'Bỏ ghim' : 'Ghim lên đầu'}
                  >
                    <svg viewBox="0 0 24 24" width="15" height="15" fill={n.pinned ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M9 4h6l-1 6 3 3v2H7v-2l3-3-1-6z" />
                      <path d="M12 15v5" />
                    </svg>
                  </button>
                </div>

                {tenSuKien(n.eventId) && (
                  <p className="mt-1.5 text-xs text-brand-700">Sự kiện: {tenSuKien(n.eventId)}</p>
                )}

                {n.content && (
                  <p className="mt-2 line-clamp-4 text-[13px] leading-relaxed whitespace-pre-wrap text-slate-600">
                    {n.content}
                  </p>
                )}

                {(n.tags || []).length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {(n.tags || []).map((t) => (
                      <span className="tag" key={t}>
                        #{t}
                      </span>
                    ))}
                  </div>
                )}

                <div className="mt-3 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <span className="text-[11px] text-slate-400">{dinhDangNgay(n.updatedAt || n.createdAt)}</span>
                  <div className="flex gap-1">
                    <button className="icon-btn" onClick={() => startEdit(n)}>
                      Sửa
                    </button>
                    <button className="icon-btn hover:bg-rose-50 hover:text-rose-600" onClick={() => remove(n._id)}>
                      Xoá
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
