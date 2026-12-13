import { useEffect, useState } from 'react';
import api from './services/api.js';
import Login from './pages/Login.jsx';
import Events from './pages/Events.jsx';
import Notes from './pages/Notes.jsx';
import Suggestions from './pages/Suggestions.jsx';
import Activity from './pages/Activity.jsx';
import { BrandMark, icons } from './components/ui.jsx';
import { gioDayDu } from './lib/format.js';

const TABS = [
  { key: 'events', label: 'Lịch trình', desc: 'Sự kiện, nhắc nhở và mức ưu tiên', icon: 'calendar', component: Events },
  { key: 'notes', label: 'Ghi chú', desc: 'Ghi chú gắn với lịch trình', icon: 'note', component: Notes },
  { key: 'suggest', label: 'Gợi ý', desc: 'Việc nên làm tiếp theo, do AI đề xuất', icon: 'sparkles', component: Suggestions },
  { key: 'activity', label: 'Hoạt động', desc: 'Lịch sử riêng của bạn', icon: 'activity', component: Activity },
];

const homNay = new Date().toLocaleDateString('vi-VN', {
  weekday: 'long',
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
});

export default function App() {
  const [authed, setAuthed] = useState(false);
  const [user, setUser] = useState(null);
  const [tab, setTab] = useState('events');
  const [checking, setChecking] = useState(true);
  const [reminders, setReminders] = useState([]);
  const [bellOpen, setBellOpen] = useState(false);
  const [seenCount, setSeenCount] = useState(0);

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

  useEffect(() => {
    if (!authed) {
      setReminders([]);
      setBellOpen(false);
      return;
    }
    let cancelled = false;
    async function fetchReminders() {
      try {
        const rows = await api.activityHistoryByAction('reminder_sent', 10);
        if (!cancelled && Array.isArray(rows)) setReminders(rows);
      } catch {
        // Ignore background polling errors
      }
    }
    fetchReminders();
    const timer = setInterval(fetchReminders, 30000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [authed]);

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

  if (checking) {
    return (
      <div className="grid min-h-screen place-items-center bg-[#07201e] text-slate-400">
        <div className="flex flex-col items-center gap-3">
          <span className="size-9 animate-spin rounded-full border-2 border-white/15 border-t-brand-400" />
          <p className="text-sm">Đang kiểm tra phiên đăng nhập…</p>
        </div>
      </div>
    );
  }

  if (!authed) return <Login onLoggedIn={handleLoggedIn} />;

  const active = TABS.find((t) => t.key === tab) || TABS[0];
  const Active = active.component;
  const ten = user?.fullName || user?.username || 'bạn';
  const initials = (ten.trim()[0] || '?').toUpperCase();

  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 flex-col overflow-hidden bg-[#07201e] px-4 py-6 lg:flex">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -left-16 size-64 rounded-full bg-brand-500/20 blur-3xl"
        />

        <div className="relative flex items-center gap-3 px-2">
          <BrandMark className="size-10" />
          <div>
            <p className="font-display text-[15px] font-bold text-white">Lịch trình</p>
            <p className="text-[11px] tracking-wide text-slate-400">Nhắc nhở cá nhân</p>
          </div>
        </div>

        <nav className="relative mt-8 flex flex-col gap-1">
          {TABS.map((t) => {
            const isActive = tab === t.key;
            return (
              <button
                key={t.key}
                type="button"
                onClick={() => setTab(t.key)}
                className={`group relative flex h-11 items-center gap-3 rounded-xl px-3 text-sm transition ${
                  isActive
                    ? 'bg-white/10 font-semibold text-white'
                    : 'font-medium text-slate-400 hover:bg-white/5 hover:text-slate-100'
                }`}
              >
                {isActive && (
                  <span className="absolute top-1/2 left-0 h-5 w-0.5 -translate-y-1/2 rounded-full bg-linear-to-b from-brand-400 to-emerald-400" />
                )}
                <span className={isActive ? 'text-brand-300' : 'text-slate-500 group-hover:text-slate-300'}>
                  {icons[t.icon]}
                </span>
                {t.label}
              </button>
            );
          })}
        </nav>

        <div className="relative mt-auto rounded-2xl border border-white/10 bg-white/5 p-3">
          <div className="flex items-center gap-3">
            <span className="grid size-9 shrink-0 place-items-center rounded-full bg-linear-to-br from-brand-400 to-emerald-500 text-sm font-bold text-white">
              {initials}
            </span>
            <div className="min-w-0">
              <p className="truncate text-[13px] font-semibold text-white">{ten}</p>
              <p className="text-[11px] text-slate-400">Đã đăng nhập</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="mt-3 flex h-9 w-full items-center justify-center gap-2 rounded-xl bg-white/5 text-xs font-semibold text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            {icons.logout}
            Đăng xuất
          </button>
        </div>
      </aside>

      <div className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/85 backdrop-blur-xl lg:hidden">
        <div className="flex items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-2.5">
            <BrandMark className="size-9" />
            <div>
              <p className="font-display text-sm font-bold text-slate-900">Lịch trình</p>
              <p className="text-[11px] text-slate-500">{ten}</p>
            </div>
          </div>
          <button type="button" onClick={handleLogout} className="btn btn-ghost h-9 px-3 text-xs">
            {icons.logout}
            Đăng xuất
          </button>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-2 [scrollbar-width:none]">
          {TABS.map((t) => (
            <button
              key={t.key}
              type="button"
              onClick={() => setTab(t.key)}
              className={`tab shrink-0 px-2.5 text-[13px] ${tab === t.key ? 'tab-active' : ''}`}
            >
              <span className="hidden sm:inline-flex">{icons[t.icon]}</span>
              {t.label}
            </button>
          ))}
        </nav>
      </div>

      <div className="lg:pl-64">
        <header className="mx-auto flex max-w-5xl flex-wrap items-end justify-between gap-3 px-4 pt-8 pb-6 sm:px-6 lg:px-8 lg:pt-12">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900 sm:text-[32px]">{active.label}</h1>
            <p className="mt-1 text-sm text-slate-500">{active.desc}</p>
          </div>
          <div className="flex items-center gap-2">
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  const next = !bellOpen;
                  setBellOpen(next);
                  if (next) setSeenCount(reminders.length);
                }}
                className="relative inline-flex h-8 items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 text-xs font-medium text-slate-600 shadow-sm transition hover:border-slate-300 hover:text-slate-900"
                aria-label="Thông báo nhắc nhở"
              >
                {icons.bell}
                <span>Nhắc nhở</span>
                {reminders.length > seenCount && (
                  <span className="inline-flex size-4 items-center justify-center rounded-full bg-rose-500 text-[10px] font-bold text-white">
                    {reminders.length - seenCount}
                  </span>
                )}
              </button>
              {bellOpen && (
                <div className="card absolute right-0 z-50 mt-2 w-80 overflow-hidden border border-slate-200 bg-white p-0 shadow-xl">
                  <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5">
                    <span className="text-xs font-bold text-slate-800">Nhắc nhở đã gửi</span>
                    <button
                      type="button"
                      className="text-[11px] font-medium text-slate-400 hover:text-slate-700"
                      onClick={() => setBellOpen(false)}
                    >
                      Đóng
                    </button>
                  </div>
                  <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
                    {reminders.length === 0 ? (
                      <p className="px-4 py-6 text-center text-xs text-slate-500">Chưa có nhắc nhở nào được kích hoạt.</p>
                    ) : (
                      reminders.map((r, idx) => {
                        let meta = {};
                        try {
                          meta = r.metadata ? JSON.parse(r.metadata) : {};
                        } catch {
                          meta = {};
                        }
                        return (
                          <div key={idx} className="px-4 py-2.5 text-xs">
                            <p className="font-semibold text-slate-800">
                              {meta.title || `Sự kiện #${r.target_id || ''}`}
                            </p>
                            <p className="mt-0.5 text-slate-500">
                              {meta.minutesBefore ? `Nhắc trước ${meta.minutesBefore} phút` : 'Đã gửi nhắc nhở'}
                              {meta.channel ? ` · ${meta.channel}` : ''}
                            </p>
                            <p className="mt-0.5 text-[11px] text-slate-400">{gioDayDu(r.event_time)}</p>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              )}
            </div>
            <span className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-500 capitalize shadow-sm">
              {homNay}
            </span>
          </div>
        </header>

        <main className="mx-auto max-w-5xl px-4 pb-16 sm:px-6 lg:px-8">
          <Active />
        </main>
      </div>
    </div>
  );
}
