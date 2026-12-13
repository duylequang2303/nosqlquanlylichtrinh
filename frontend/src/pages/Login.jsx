import { useState } from 'react';
import api from '../services/api.js';
import { BrandMark, ErrorAlert, Field } from '../components/ui.jsx';

const FEATURES = [
  'Thêm sự kiện nhanh, ít bước',
  'Ghi chú gắn với công việc hằng ngày',
  'Gợi ý theo sở thích của bạn',
  'Điểm năng suất cá nhân',
];

export default function Login({ onLoggedIn }) {
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ username: '', email: '', password: '', fullName: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      if (mode === 'login') {
        await api.login({ username: form.username, password: form.password });
      } else {
        await api.register(form);
        await api.login({ username: form.username, password: form.password });
      }
      await onLoggedIn();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function doiCheDo() {
    setMode(mode === 'login' ? 'register' : 'login');
    setError('');
  }

  const isLogin = mode === 'login';

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
      <section className="relative hidden overflow-hidden bg-[#07201e] p-12 lg:flex lg:flex-col lg:justify-between">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-32 -left-24 size-[30rem] rounded-full bg-brand-500/25 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 opacity-[0.06] [background-image:linear-gradient(#fff_1px,transparent_1px),linear-gradient(90deg,#fff_1px,transparent_1px)] [background-size:44px_44px]"
        />

        <div className="relative flex items-center gap-3">
          <BrandMark className="size-11" />
          <div>
            <p className="font-display text-lg font-bold text-white">Lịch trình</p>
            <p className="text-xs text-slate-400">Nhắc nhở cá nhân</p>
          </div>
        </div>

        <div className="relative max-w-md">
          <h1 className="font-display text-4xl leading-tight font-extrabold text-white">
            Sắp xếp ngày của bạn,
            <br />
            <span className="bg-linear-to-r from-brand-300 to-emerald-300 bg-clip-text text-transparent">
              nhẹ nhàng hơn.
            </span>
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-slate-400">
            Quản lý sự kiện, ghi chú và nhận gợi ý phù hợp với sở thích của bạn.
          </p>
          <ul className="mt-8 space-y-3">
            {FEATURES.map((f) => (
              <li key={f} className="flex items-center gap-3 text-sm text-slate-300">
                <span className="grid size-5 shrink-0 place-items-center rounded-full bg-brand-500/20 text-brand-300">
                  <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M20 6L9 17l-5-5" />
                  </svg>
                </span>
                {f}
              </li>
            ))}
          </ul>
        </div>

        <p className="relative text-xs text-slate-500">MongoDB · Redis · Cassandra · Neo4j</p>
      </section>

      <section className="flex items-center justify-center px-4 py-10 sm:px-8">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <BrandMark className="size-11" />
            <div>
              <p className="font-display text-lg font-bold text-slate-900">Lịch trình</p>
              <p className="text-xs text-slate-500">MongoDB · Redis · Cassandra · Neo4j</p>
            </div>
          </div>

          <div className="card p-6 sm:p-8">
            <h2 className="text-2xl font-extrabold text-slate-900">
              {isLogin ? 'Đăng nhập' : 'Tạo tài khoản'}
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              {isLogin ? 'Chào mừng bạn trở lại.' : 'Bắt đầu quản lý lịch trình của bạn.'}
            </p>

            <ErrorAlert className="mt-5">{error}</ErrorAlert>

            <form onSubmit={submit} className="mt-6 space-y-4">
              <Field label="Tên đăng nhập">
                <input
                  className="input"
                  placeholder="an"
                  value={form.username}
                  onChange={(e) => setForm({ ...form, username: e.target.value })}
                  required
                />
              </Field>

              {!isLogin && (
                <>
                  <Field label="Email">
                    <input
                      className="input"
                      type="email"
                      placeholder="an@example.com"
                      value={form.email}
                      onChange={(e) => setForm({ ...form, email: e.target.value })}
                      required
                    />
                  </Field>
                  <Field label="Họ và tên">
                    <input
                      className="input"
                      placeholder="Nguyễn Văn An"
                      value={form.fullName}
                      onChange={(e) => setForm({ ...form, fullName: e.target.value })}
                    />
                  </Field>
                </>
              )}

              <Field label="Mật khẩu">
                <input
                  className="input"
                  type="password"
                  placeholder="••••••••"
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  required
                />
              </Field>

              <button className="btn btn-primary w-full" type="submit" disabled={busy}>
                {busy ? 'Đang xử lý…' : isLogin ? 'Đăng nhập' : 'Đăng ký'}
              </button>
            </form>

            <p className="mt-5 text-center text-sm text-slate-500">
              {isLogin ? 'Chưa có tài khoản?' : 'Đã có tài khoản?'}{' '}
              <button
                type="button"
                className="font-semibold text-brand-700 hover:text-brand-800"
                onClick={doiCheDo}
              >
                {isLogin ? 'Đăng ký' : 'Đăng nhập'}
              </button>
            </p>
          </div>

          <p className="mt-5 text-center text-xs text-slate-400">
            Tài khoản dùng thử: <span className="font-semibold text-slate-500">an</span> /{' '}
            <span className="font-semibold text-slate-500">password123</span>
          </p>
        </div>
      </section>
    </div>
  );
}
