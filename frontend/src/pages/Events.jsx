import { useEffect, useState } from 'react';
import api from '../services/api.js';

const emptyForm = {
  title: '',
  description: '',
  location: '',
  startAt: '',
  endAt: '',
  tags: '',
  priority: 'medium',
  reminderMinutes: 30,
};

export default function Events() {
  const [items, setItems] = useState([]);
  const [source, setSource] = useState('');
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState('');

  async function load() {
    try {
      const data = await api.listEvents();
      setItems(data.items || data);
      setSource(data.source || '');
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function create(e) {
    e.preventDefault();
    setError('');
    try {
      await api.createEvent({
        title: form.title,
        description: form.description,
        location: form.location,
        startAt: new Date(form.startAt).toISOString(),
        endAt: new Date(form.endAt || form.startAt).toISOString(),
        tags: form.tags.split(',').map((t) => t.trim()).filter(Boolean),
        priority: form.priority,
        reminders: [{ minutesBefore: Number(form.reminderMinutes), channel: 'push' }],
      });
      setForm(emptyForm);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function complete(id) {
    await api.completeEvent(id);
    load();
  }

  async function remove(id) {
    await api.deleteEvent(id);
    load();
  }

  return (
    <div>
      <div className="card">
        <h3>Them su kien moi</h3>
        {error && <div className="error">{error}</div>}
        <form onSubmit={create}>
          <input placeholder="Tieu de" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
          <input placeholder="Mo ta" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <input placeholder="Dia diem" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
          <div className="row">
            <input type="datetime-local" value={form.startAt} onChange={(e) => setForm({ ...form, startAt: e.target.value })} required />
            <input type="datetime-local" value={form.endAt} onChange={(e) => setForm({ ...form, endAt: e.target.value })} />
          </div>
          <div className="row">
            <input placeholder="Tags (phay)" value={form.tags} onChange={(e) => setForm({ ...form, tags: e.target.value })} />
            <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
              <option value="low">Thap</option>
              <option value="medium">Trung binh</option>
              <option value="high">Cao</option>
            </select>
            <input
              type="number"
              placeholder="Nhac truoc (phut)"
              value={form.reminderMinutes}
              onChange={(e) => setForm({ ...form, reminderMinutes: e.target.value })}
            />
          </div>
          <button className="primary" type="submit">
            Them
          </button>
        </form>
      </div>

      <div className="card">
        <h3>
          Danh sach su kien <span className="muted">(nguon: {source || 'dang tai'})</span>
        </h3>
        <div className="grid">
          {items.map((ev) => (
            <div key={ev._id} className="card" style={{ margin: 0 }}>
              <div className="row" style={{ justifyContent: 'space-between' }}>
                <strong>{ev.title}</strong>
                <span className="badge">{ev.priority}</span>
              </div>
              <p className="muted">{new Date(ev.startAt).toLocaleString('vi-VN')}</p>
              {ev.location && <p className="muted">Dia diem: {ev.location}</p>}
              <div>
                {(ev.tags || []).map((t) => (
                  <span className="badge" key={t}>
                    #{t}
                  </span>
                ))}
              </div>
              <div className="row" style={{ marginTop: 8 }}>
                <span className={`badge`}>{ev.status}</span>
                <button className="ghost" onClick={() => complete(ev._id)}>
                  Hoan thanh
                </button>
                <button className="ghost" onClick={() => remove(ev._id)}>
                  Xoa
                </button>
              </div>
            </div>
          ))}
          {items.length === 0 && <p className="muted">Chua co su kien.</p>}
        </div>
      </div>
    </div>
  );
}
