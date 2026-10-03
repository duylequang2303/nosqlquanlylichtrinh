const BASE = '/api';

function getToken() {
  return localStorage.getItem('token');
}

async function request(path, { method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(BASE + path, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

export const api = {
  register: (payload) => request('/auth/register', { method: 'POST', body: payload }),
  login: async (payload) => {
    const data = await request('/auth/login', { method: 'POST', body: payload });
    if (data.token) localStorage.setItem('token', data.token);
    return data;
  },
  logout: async () => {
    try {
      await request('/auth/logout', { method: 'POST' });
    } finally {
      localStorage.removeItem('token');
    }
  },
  me: () => request('/auth/me'),

  listEvents: () => request('/events'),
  createEvent: (payload) => request('/events', { method: 'POST', body: payload }),
  completeEvent: (id) => request(`/events/${id}/complete`, { method: 'PATCH' }),
  deleteEvent: (id) => request(`/events/${id}`, { method: 'DELETE' }),

  listNotes: () => request('/notes'),
  createNote: (payload) => request('/notes', { method: 'POST', body: payload }),

  suggestEvents: () => request('/graph/suggest-events'),
  similarUsers: () => request('/graph/similar-users'),
  addInterest: (tag) => request('/graph/interest', { method: 'POST', body: { tag } }),

  activityHistory: () => request('/logs/history'),
  dailyStats: () => request('/logs/daily-stats'),

  leaderboard: () => request('/leaderboard'),
  myPoints: () => request('/leaderboard/me'),
};

export default api;
