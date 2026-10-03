import { useEffect, useState } from 'react';
import api from '../services/api.js';

export default function Notes() {
  const [items, setItems] = useState([]);
  const [form, setForm] = useState({ title: '', content: '', tags: '' });

  async function load() {
    setItems(await api.listNotes());
  }

  useEffect(() => {
    load();
  }, []);

  async function create(e) {
    e.preventDefault();
    await api.createNote({
      title: form.title,
      content: form.content,
      tags: form.tags.split(',').map((t) => t.trim()).filter(Boolean),
    });
    setForm({ title: '', content: '', tags: '' });
    load();
  }

  return (
    <div>
      <div className="card">
        <h3>Ghi chu / nhat ky</h3>
        <form onSubmit={create}>
          <input placeholder="Tieu de" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
          <textarea
            placeholder="Noi dung"
            rows={3}
            value={form.content}
            onChange={(e) => setForm({ ...form, content: e.target.value })}
          />
          <input placeholder="Tags (phay)" value={form.tags} onChange={(e) => setForm({ ...form, tags: e.target.value })} />
          <button className="primary" type="submit">
            Luu ghi chu
          </button>
        </form>
      </div>

      <div className="grid">
        {items.map((n) => (
          <div className="card" key={n._id} style={{ margin: 0 }}>
            <strong>{n.title || '(khong tieu de)'}</strong>
            {n.pinned && <span className="badge">Ghim</span>}
            <p>{n.content}</p>
            <div>
              {(n.tags || []).map((t) => (
                <span className="badge" key={t}>
                  #{t}
                </span>
              ))}
            </div>
          </div>
        ))}
        {items.length === 0 && <p className="muted">Chua co ghi chu.</p>}
      </div>
    </div>
  );
}
