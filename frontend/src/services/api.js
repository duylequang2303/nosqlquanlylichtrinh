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
  eventStats: () => request('/events/stats'),
  createEvent: (payload) => request('/events', { method: 'POST', body: payload }),
  updateEvent: (id, payload) => request(`/events/${id}`, { method: 'PUT', body: payload }),
  completeEvent: (id) => request(`/events/${id}/complete`, { method: 'PATCH' }),
  deleteEvent: (id) => request(`/events/${id}`, { method: 'DELETE' }),

  listNotes: () => request('/notes'),
  createNote: (payload) => request('/notes', { method: 'POST', body: payload }),
  updateNote: (id, payload) => request(`/notes/${id}`, { method: 'PUT', body: payload }),
  deleteNote: (id) => request(`/notes/${id}`, { method: 'DELETE' }),

  suggestEvents: () => request('/graph/suggest-events'),
  similarUsers: () => request('/graph/similar-users'),
  addInterest: (tag) => request('/graph/interest', { method: 'POST', body: { tag } }),

  activityHistory: (limit = 50) => request(`/logs/history?limit=${limit}`),
  activityHistoryByAction: (action, limit = 50) =>
    request(`/logs/history/${encodeURIComponent(action)}?limit=${limit}`),
  dailyStats: () => request('/logs/daily-stats'),

  myPoints: () => request('/leaderboard/me'),

  popularTags: () => request('/graph/tags'),
  aiSuggestions: () => request('/ai/suggestions', { method: 'POST' }),
};

export default api;
