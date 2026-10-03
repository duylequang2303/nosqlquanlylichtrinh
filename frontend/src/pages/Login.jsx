import { useState } from 'react';
import api from '../services/api.js';

export default function Login({ onLoggedIn }) {
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ username: '', email: '', password: '', fullName: '' });
  const [error, setError] = useState('');

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      if (mode === 'login') {
        await api.login({ username: form.username, password: form.password });
      } else {
        await api.register(form);
        await api.login({ username: form.username, password: form.password });
      }
      onLoggedIn();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="app" style={{ maxWidth: 420 }}>
      <div className="card">
        <h2>{mode === 'login' ? 'Dang nhap' : 'Dang ky'}</h2>
        {error && <div className="error">{error}</div>}
        <form onSubmit={submit}>
          <input
            placeholder="Username"
            value={form.username}
            onChange={(e) => setForm({ ...form, username: e.target.value })}
            required
          />
          {mode === 'register' && (
            <>
              <input
                placeholder="Email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                required
              />
              <input
                placeholder="Ho ten"
                value={form.fullName}
                onChange={(e) => setForm({ ...form, fullName: e.target.value })}
              />
            </>
          )}
          <input
            type="password"
            placeholder="Password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            required
          />
          <button className="primary" type="submit">
            {mode === 'login' ? 'Dang nhap' : 'Dang ky'}
          </button>
        </form>
        <p className="muted" style={{ marginTop: 12 }}>
          {mode === 'login' ? 'Chua co tai khoan?' : 'Da co tai khoan?'}{' '}
          <button className="ghost" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
            {mode === 'login' ? 'Dang ky' : 'Dang nhap'}
          </button>
        </p>
        <p className="muted">Tai khoan demo: an / password123</p>
      </div>
    </div>
  );
}
