import { useEffect, useState } from 'react';
import api from '../services/api.js';

export default function Logs() {
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        setHistory(await api.activityHistory());
        setStats(await api.dailyStats());
      } catch (err) {
        setError(err.message);
      }
    })();
  }, []);

  return (
    <div>
      <div className="card">
        <h3>Lich su hoat dong (Cassandra)</h3>
        {error && <div className="error">{error}</div>}
        <table>
          <thead>
            <tr>
              <th>Thoi gian</th>
              <th>Hanh dong</th>
              <th>Doi tuong</th>
            </tr>
          </thead>
          <tbody>
            {history.map((r, i) => (
              <tr key={i}>
                <td>{new Date(r.event_time).toLocaleString('vi-VN')}</td>
                <td>{r.action}</td>
                <td>{r.target_id || '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {history.length === 0 && <p className="muted">Chua co log.</p>}
      </div>

      <div className="card">
        <h3>Thong ke theo ngay</h3>
        <table>
          <thead>
            <tr>
              <th>Ngay</th>
              <th>So hoat dong</th>
            </tr>
          </thead>
          <tbody>
            {stats.map((s) => (
              <tr key={s.day}>
                <td>{s.day}</td>
                <td>{s.count}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {stats.length === 0 && <p className="muted">Chua co thong ke.</p>}
      </div>
    </div>
  );
}
