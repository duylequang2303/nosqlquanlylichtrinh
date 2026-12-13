import { useEffect, useState } from 'react';
import api from '../services/api.js';
import { dinhDangNgay } from '../lib/format.js';
import { EmptyText, ErrorAlert, Panel, Table, icons } from '../components/ui.jsx';

export default function Suggestions() {
  const [events, setEvents] = useState([]);
  const [users, setUsers] = useState([]);
  const [tags, setTags] = useState([]);
  const [tag, setTag] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [aiText, setAiText] = useState('');
  const [aiItems, setAiItems] = useState([]);
  const [aiBusy, setAiBusy] = useState(false);
  const [aiError, setAiError] = useState('');
  const [daThem, setDaThem] = useState([]);
  const [dangThem, setDangThem] = useState(-1);
  const [dangThemTatCa, setDangThemTatCa] = useState(false);

  async function load() {
    try {
      const [ev, us, tg] = await Promise.all([
        api.suggestEvents(),
        api.similarUsers(),
        api.popularTags().catch(() => []),
      ]);
      setEvents(ev);
      setUsers(us);
      setTags(tg);
      setError('');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function themSoThich(giaTri) {
    const value = (giaTri || '').trim();
    if (!value) return;
    try {
      await api.addInterest(value);
      setTag('');
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function taoGoiY() {
    setAiBusy(true);
    setAiError('');
    setDaThem([]);
    try {
      const data = await api.aiSuggestions();
      setAiText(data.text);
      setAiItems(data.items || []);
    } catch (err) {
      setAiError(err.message);
    } finally {
      setAiBusy(false);
    }
  }

  async function taoSuKien(item) {
    const start = new Date(item.startAt);
    const end = new Date(start.getTime() + 60 * 60 * 1000);
    await api.createEvent({
      title: item.title,
      description: item.reason || '',
      startAt: start.toISOString(),
      endAt: end.toISOString(),
      priority: 'medium',
      tags: item.tags || [],
    });
  }

  async function themTuGoiY(item, index) {
    setDangThem(index);
    setAiError('');
    try {
      await taoSuKien(item);
      setDaThem((cu) => [...cu, index]);
    } catch (err) {
      setAiError(err.message);
    } finally {
      setDangThem(-1);
    }
  }

  async function themTatCa() {
    setDangThemTatCa(true);
    setAiError('');
    for (let i = 0; i < aiItems.length; i += 1) {
      if (daThem.includes(i)) continue;
      try {
        await taoSuKien(aiItems[i]);
        setDaThem((cu) => [...cu, i]);
      } catch (err) {
        setAiError(err.message);
        break;
      }
    }
    setDangThemTatCa(false);
  }

  return (
    <div className="space-y-5">
      <Panel
        title="Gợi ý bằng AI"
        desc="AI đọc việc đang mở và ghi chú gần đây, rồi đề xuất 3 việc nên thêm."
        badge="DeepSeek"
        actions={
          <>
            {aiItems.length > 0 && daThem.length < aiItems.length && (
              <button
                className="btn btn-ghost h-9 px-3 text-xs"
                type="button"
                onClick={themTatCa}
                disabled={dangThemTatCa || dangThem >= 0}
              >
                {dangThemTatCa ? 'Đang thêm…' : 'Thêm tất cả'}
              </button>
            )}
            <button
              className="btn btn-primary h-9 px-3 text-xs"
              type="button"
              onClick={taoGoiY}
              disabled={aiBusy || dangThemTatCa}
            >
              {aiBusy ? 'Đang tạo…' : 'Tạo gợi ý'}
            </button>
          </>
        }
      >
        <div className="p-5">
          {aiError && <ErrorAlert className="mb-3">{aiError}</ErrorAlert>}

          {aiItems.length > 0 ? (
            <ul className="space-y-2">
              {aiItems.map((item, i) => {
                const xong = daThem.includes(i);
                return (
                  <li
                    key={`${item.title}-${item.startAt}`}
                    className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-100 bg-slate-50/60 p-3"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-semibold text-slate-800">{item.title}</p>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {dinhDangNgay(item.startAt)}
                        {item.reason ? ` · ${item.reason}` : ''}
                      </p>
                      {(item.tags || []).length > 0 && (
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {(item.tags || []).map((t) => (
                            <span className="tag" key={t}>
                              #{t}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                    <button
                      className={`btn h-8 px-2.5 text-xs ${xong ? 'btn-ghost text-emerald-600' : 'btn-primary'}`}
                      type="button"
                      disabled={xong || dangThem === i || dangThemTatCa}
                      onClick={() => themTuGoiY(item, i)}
                    >
                      {xong ? 'Đã thêm' : dangThem === i ? 'Đang thêm…' : 'Thêm vào lịch'}
                    </button>
                  </li>
                );
              })}
            </ul>
          ) : aiText ? (
            <p className="text-sm leading-relaxed whitespace-pre-wrap text-slate-700">{aiText}</p>
          ) : (
            !aiBusy &&
            !aiError && (
              <p className="text-sm text-slate-500">
                Bấm “Tạo gợi ý” để nhận đề xuất. Mỗi lần gọi AI có thể mất vài giây.
              </p>
            )
          )}

          {aiBusy && (
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <span className="size-4 animate-spin rounded-full border-2 border-slate-200 border-t-brand-600" />
              AI đang đọc lịch của bạn…
            </div>
          )}

          {aiText && !aiBusy && (
            <button
              className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-brand-700 hover:text-brand-800"
              type="button"
              onClick={taoGoiY}
            >
              {icons.sparkles}
              Tạo lại
            </button>
          )}
        </div>
      </Panel>

      <details className="card group overflow-hidden">
        <summary className="flex cursor-pointer list-none flex-wrap items-center gap-3 px-5 py-4 transition [&::-webkit-details-marker]:hidden hover:bg-slate-50/70">
          <div className="min-w-0 flex-1">
            <h3 className="text-[15px] font-bold text-slate-900">Khám phá theo sở thích</h3>
            <p className="mt-0.5 text-xs text-slate-500">
              Việc của người khác có cùng nhãn với bạn. Chỉ để tham khảo, không phải gợi ý cho bạn.
            </p>
          </div>
          <span className="chip badge-source">Neo4j</span>
          <span className="text-slate-400 transition group-open:rotate-180">{icons.chevronDown}</span>
        </summary>

        <div className="border-t border-slate-100">
          <div className="border-b border-slate-100 p-5">
            <h4 className="text-sm font-semibold text-slate-800">Nhãn bạn quan tâm</h4>
            <p className="mt-0.5 text-xs text-slate-500">Dùng cho phần khám phá bên dưới.</p>

            <ErrorAlert className="mt-3">{error}</ErrorAlert>

            <form
              className="mt-3 flex flex-col gap-2 sm:flex-row"
              onSubmit={(e) => {
                e.preventDefault();
                themSoThich(tag);
              }}
            >
              <input
                className="input"
                placeholder="Ví dụ: hoc-tap, the-thao"
                value={tag}
                onChange={(e) => setTag(e.target.value)}
              />
              <button className="btn btn-ghost sm:w-auto" type="submit">
                Quan tâm
              </button>
            </form>

            {tags.length > 0 && (
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <span className="text-xs text-slate-500">Nhãn phổ biến:</span>
                {tags.map((t) => (
                  <button
                    key={t.tag}
                    type="button"
                    onClick={() => themSoThich(t.tag)}
                    className="rounded-full border border-slate-200 px-2.5 py-1 text-xs text-slate-600 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                  >
                    #{t.tag} <span className="text-slate-400">{t.count}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="border-b border-slate-100">
            <h4 className="px-5 pt-4 text-sm font-semibold text-slate-800">Sự kiện có nhãn trùng</h4>
            <Table
              columns={[
                { label: 'Tiêu đề sự kiện' },
                { label: 'Nhãn khớp' },
                { label: 'Điểm khớp', className: 'w-32' },
              ]}
            >
              {events.map((e) => (
                <tr key={e.eventId}>
                  <td className="font-medium text-slate-800">{e.title || e.eventId}</td>
                  <td>
                    <div className="flex flex-wrap gap-1.5">
                      {(e.matchedTags || []).map((t) => (
                        <span className="tag-brand" key={t}>
                          #{t}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="font-semibold text-slate-700">{e.score}</td>
                </tr>
              ))}
            </Table>
            {events.length === 0 && !loading && (
              <EmptyText>Chưa có việc nào cùng nhãn.</EmptyText>
            )}
          </div>

          <div>
            <h4 className="px-5 pt-4 text-sm font-semibold text-slate-800">Người dùng quan tâm giống bạn</h4>
            <Table
              columns={[
                { label: 'Tên đăng nhập' },
                { label: 'Nhãn chung' },
                { label: 'Số nhãn chung', className: 'hidden w-36 sm:table-cell' },
              ]}
            >
              {users.map((u) => (
                <tr key={u.userId}>
                  <td className="font-medium text-slate-800">{u.username}</td>
                  <td>
                    <div className="flex flex-wrap gap-1.5">
                      {(u.commonTags || []).map((t) => (
                        <span className="tag" key={t}>
                          #{t}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="hidden font-semibold text-slate-700 sm:table-cell">{u.common}</td>
                </tr>
              ))}
            </Table>
            {users.length === 0 && !loading && <EmptyText>Chưa có người dùng nào cùng sở thích.</EmptyText>}
          </div>
        </div>
      </details>
    </div>
  );
}
