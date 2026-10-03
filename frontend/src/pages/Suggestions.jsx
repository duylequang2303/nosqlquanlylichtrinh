import { useEffect, useState } from 'react';
import api from '../services/api.js';

export default function Suggestions() {
  const [events, setEvents] = useState([]);
  const [users, setUsers] = useState([]);
  const [tag, setTag] = useState('');
  const [error, setError] = useState('');

  async function load() {
    try {
      setEvents(await api.suggestEvents());
      setUsers(await api.similarUsers());
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function addInterest(e) {
    e.preventDefault();
    if (!tag.trim()) return;
    await api.addInterest(tag.trim());
    setTag('');
    load();
  }

  return (
    <div>
      <div className="card">
        <h3>Them so thich (Neo4j graph)</h3>
        {error && <div className="error">{error}</div>}
        <form className="row" onSubmit={addInterest}>
          <input placeholder="VD: hoc-tap, the-thao" value={tag} onChange={(e) => setTag(e.target.value)} />
          <button className="primary" type="submit">
            Quan tam
          </button>
        </form>
      </div>

      <div className="card">
        <h3>Goi y su kien theo so thich</h3>
        <table>
          <thead>
            <tr>
              <th>Tieu de</th>
              <th>Tag khop</th>
              <th>Diem</th>
            </tr>
          </thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.eventId}>
                <td>{e.title || e.eventId}</td>
                <td>{(e.matchedTags || []).join(', ')}</td>
                <td>{e.score}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {events.length === 0 && <p className="muted">Chua co goi y.</p>}
      </div>

      <div className="card">
        <h3>Nguoi dung tuong tu</h3>
        <table>
          <thead>
            <tr>
              <th>Username</th>
              <th>Tag chung</th>
              <th>So tag chung</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.userId}>
                <td>{u.username}</td>
                <td>{(u.commonTags || []).join(', ')}</td>
                <td>{u.common}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {users.length === 0 && <p className="muted">Chua co du lieu.</p>}
      </div>
    </div>
  );
}
