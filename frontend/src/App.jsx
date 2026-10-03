import { useEffect, useState } from 'react';
import api from './services/api.js';
import Login from './pages/Login.jsx';
import Events from './pages/Events.jsx';
import Notes from './pages/Notes.jsx';
import Suggestions from './pages/Suggestions.jsx';
import Logs from './pages/Logs.jsx';
import Leaderboard from './pages/Leaderboard.jsx';

const TABS = [
  { key: 'events', label: 'Lich trinh', component: Events },
  { key: 'notes', label: 'Ghi chu', component: Notes },
  { key: 'suggest', label: 'Goi y', component: Suggestions },
  { key: 'logs', label: 'Lich su', component: Logs },
  { key: 'leaderboard', label: 'Xep hang', component: Leaderboard },
];

export default function App() {
  const [authed, setAuthed] = useState(false);
  const [user, setUser] = useState(null);
  const [tab, setTab] = useState('events');
  const [checking, setChecking] = useState(true);

  async function bootstrap() {
    if (!localStorage.getItem('token')) {
      setChecking(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
      setAuthed(true);
    } catch {
      localStorage.removeItem('token');
    } finally {
      setChecking(false);
    }
  }

  useEffect(() => {
    bootstrap();
  }, []);

  async function handleLoggedIn() {
    const me = await api.me();
    setUser(me);
    setAuthed(true);
  }

  async function handleLogout() {
    await api.logout();
    setAuthed(false);
    setUser(null);
  }

  if (checking) return <div className="app">Dang kiem tra dang nhap...</div>;

  if (!authed) return <Login onLoggedIn={handleLoggedIn} />;

  const Active = TABS.find((t) => t.key === tab)?.component || Events;

  return (
    <div className="app">
      <div className="header">
        <h1>Quan ly lich trinh & nhac nho</h1>
        <div className="row">
          <span>{user?.fullName || user?.username}</span>
          <button className="ghost" onClick={handleLogout}>
            Dang xuat
          </button>
        </div>
      </div>

      <div className="tabs">
        {TABS.map((t) => (
          <button key={t.key} className={tab === t.key ? 'active' : ''} onClick={() => setTab(t.key)}>
            {t.label}
          </button>
        ))}
      </div>

      <Active />
    </div>
  );
}
