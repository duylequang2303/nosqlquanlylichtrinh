import { useEffect, useState } from 'react';
import api from '../services/api.js';
import { dinhDangNgay } from '../lib/format.js';
import { EmptyState, ErrorAlert, Field, TagSelector } from '../components/ui.jsx';

const formRong = { title: '', content: '', tags: [], eventId: '' };

export default function Notes() {
  const [items, setItems] = useState([]);
  const [events, setEvents] = useState([]);
  const [popularTags, setPopularTags] = useState([]);
  const [form, setForm] = useState(formRong);
  const [editingId, setEditingId] = useState('');
  const [error, setError] = useState('');
  const [confirmDeleteId, setConfirmDeleteId] = useState('');
  const [tagFilter, setTagFilter] = useState('');

  async function load() {
    try {
      const [notes, ev, pop] = await Promise.all([
        api.listNotes(),
        api.listEvents(),
        api.popularTags().catch(() => []),
      ]);
      setItems(notes);
      setEvents(ev.items || ev);
      setPopularTags((pop || []).map((t) => t.tag).filter(Boolean));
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
      tags: Array.isArray(form.tags) ? form.tags : [],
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
      tags: Array.isArray(n.tags) ? n.tags : [],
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
    if (confirmDeleteId !== id) {
      setConfirmDeleteId(id);
      return;
    }
    try {
      await api.deleteNote(id);
      setConfirmDeleteId('');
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

  const attachedEvent = events.find((e) => e._id === form.eventId);
  const availableTags = Array.from(
    new Set([
      ...(attachedEvent?.tags || []),
      ...popularTags,
      ...events.flatMap((e) => e.tags || []),
      ...items.flatMap((n) => n.tags || []),
    ])
  );

  const usedNoteTags = Array.from(new Set(items.flatMap((n) => n.tags || [])));
  const filteredItems = tagFilter ? items.filter((n) => (n.tags || []).includes(tagFilter)) : items;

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
          <div>
            <span className="field-label">Nhãn (bấm để chọn)</span>
            <TagSelector
              selected={form.tags}
              available={availableTags}
              onChange={(nextTags) => setForm({ ...form, tags: nextTags })}
            />
          </div>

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

      <div className="space-y-4">
        {usedNoteTags.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => setTagFilter('')}
              className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                !tagFilter
                  ? 'border-brand-400 bg-brand-50 text-brand-700'
                  : 'border-slate-200 bg-white text-slate-500 hover:text-slate-800'
              }`}
            >
              Tất cả ({items.length})
            </button>
            {usedNoteTags.map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTagFilter(tagFilter === t ? '' : t)}
                className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                  tagFilter === t
                    ? 'border-brand-400 bg-brand-50 text-brand-700'
                    : 'border-slate-200 bg-white text-slate-500 hover:text-slate-800'
                }`}
              >
                #{t}
              </button>
            ))}
          </div>
        )}

        {filteredItems.length === 0 ? (
          <EmptyState
            text={tagFilter ? `Không có ghi chú nào mang nhãn #${tagFilter}.` : 'Chưa có ghi chú nào.'}
            action={
              tagFilter && (
                <button className="btn btn-ghost" type="button" onClick={() => setTagFilter('')}>
                  Xem tất cả
                </button>
              )
            }
          />
        ) : (
          <div className="grid gap-4">
            {filteredItems.map((n) => (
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
                      <button
                        type="button"
                        onClick={() => setTagFilter(tagFilter === t ? '' : t)}
                        className="tag transition hover:bg-brand-50 hover:text-brand-700"
                        key={t}
                      >
                        #{t}
                      </button>
                    ))}
                  </div>
                )}

                <div className="mt-3 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <span className="text-[11px] text-slate-400">{dinhDangNgay(n.updatedAt || n.createdAt)}</span>
                  <div className="flex gap-1">
                    <button className="icon-btn" onClick={() => startEdit(n)}>
                      Sửa
                    </button>
                    {confirmDeleteId === n._id ? (
                      <>
                        <button
                          className="icon-btn bg-rose-50 text-rose-600 hover:bg-rose-100"
                          onClick={() => remove(n._id)}
                        >
                          Xác nhận
                        </button>
                        <button className="icon-btn" onClick={() => setConfirmDeleteId('')}>
                          Huỷ
                        </button>
                      </>
                    ) : (
                      <button className="icon-btn hover:bg-rose-50 hover:text-rose-600" onClick={() => remove(n._id)}>
                        Xoá
                      </button>
                    )}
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
