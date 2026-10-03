import { useEffect, useState } from 'react';
import api from '../services/api.js';

export default function Leaderboard() {
  const [board, setBoard] = useState([]);
  const [mine, setMine] = useState(0);

  useEffect(() => {
    (async () => {
      try {
        setBoard(await api.leaderboard());
        const me = await api.myPoints();
        setMine(me.points);
      } catch (err) {
        console.error(err);
      }
    })();
  }, []);

  return (
    <div className="card">
      <h3>Bang xep hang nang suat (Redis)</h3>
      <p className="muted">Diem cua ban: {mine}</p>
      <table>
        <thead>
          <tr>
            <th>Hang</th>
            <th>User</th>
            <th>Diem</th>
          </tr>
        </thead>
        <tbody>
          {board.map((b, i) => (
            <tr key={b.userId}>
              <td>{i + 1}</td>
              <td>{b.userId}</td>
              <td>{b.points}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {board.length === 0 && <p className="muted">Chua co du lieu.</p>}
    </div>
  );
}
