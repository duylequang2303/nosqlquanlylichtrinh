export function Icon({ children, size = 18, className = '', strokeWidth = 1.7 }) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  );
}

export const icons = {
  calendar: (
    <Icon>
      <rect x="3" y="5" width="18" height="16" rx="3" />
      <path d="M16 3v4M8 3v4M3 11h18" />
    </Icon>
  ),
  note: (
    <Icon>
      <path d="M6 3h9l4 4v14H6z" />
      <path d="M14 3v5h5M10 13h5M10 17h5" />
    </Icon>
  ),
  sparkles: (
    <Icon>
      <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" />
      <path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z" />
    </Icon>
  ),
  activity: (
    <Icon>
      <path d="M3 12h4l3 8 4-16 3 8h4" />
    </Icon>
  ),
  logout: (
    <Icon size={16}>
      <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4" />
      <path d="M16 17l5-5-5-5M21 12H9" />
    </Icon>
  ),
  plus: (
    <Icon>
      <path d="M12 5v14M5 12h14" />
    </Icon>
  ),
  clock: (
    <Icon size={15}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </Icon>
  ),
  pin: (
    <Icon size={15}>
      <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 1116 0z" />
      <circle cx="12" cy="10" r="3" />
    </Icon>
  ),
  check: (
    <Icon>
      <path d="M20 6L9 17l-5-5" />
    </Icon>
  ),
  pencil: (
    <Icon size={14}>
      <path d="M12 20h9" />
      <path d="M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z" />
    </Icon>
  ),
  trash: (
    <Icon size={14}>
      <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" />
      <path d="M10 11v5M14 11v5" />
    </Icon>
  ),
  close: (
    <Icon size={18}>
      <path d="M18 6L6 18M6 6l12 12" />
    </Icon>
  ),
  bell: (
    <Icon size={15}>
      <path d="M18 8a6 6 0 10-12 0c0 7-3 8-3 8h18s-3-1-3-8" />
      <path d="M13.7 21a2 2 0 01-3.4 0" />
    </Icon>
  ),
  repeat: (
    <Icon size={14}>
      <path d="M17 2l4 4-4 4" />
      <path d="M3 11V9a4 4 0 014-4h14" />
      <path d="M7 22l-4-4 4-4" />
      <path d="M21 13v2a4 4 0 01-4 4H3" />
    </Icon>
  ),
  chevronDown: (
    <Icon size={14}>
      <path d="M6 9l6 6 6-6" />
    </Icon>
  ),
  inbox: (
    <Icon size={26}>
      <path d="M3 12h5l2 3h4l2-3h5" />
      <path d="M5 5h14l2 7v7H3v-7z" />
    </Icon>
  ),
};

export function BrandMark({ className = '' }) {
  return (
    <span
      className={`grid shrink-0 place-items-center rounded-xl bg-linear-to-br from-brand-400 to-emerald-500 text-white shadow-lg shadow-brand-900/30 ${className}`}
    >
      <svg
        viewBox="0 0 24 24"
        width="60%"
        height="60%"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7v5l3 2" />
      </svg>
    </span>
  );
}

export function ErrorAlert({ children, className = '' }) {
  if (!children) return null;
  return <div className={`alert-error ${className}`}>{children}</div>;
}

export function Field({ label, children, className = '' }) {
  return (
    <label className={`block ${className}`}>
      <span className="field-label">{label}</span>
      {children}
    </label>
  );
}

export function Panel({ title, desc, badge, actions, children }) {
  return (
    <section className="card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-5 py-4">
        <div>
          <h3 className="text-[15px] font-bold text-slate-900">{title}</h3>
          {desc && <p className="mt-0.5 text-xs text-slate-500">{desc}</p>}
        </div>
        {(actions || badge) && (
          <div className="flex items-center gap-2">
            {actions}
            {badge && <span className="chip badge-source">{badge}</span>}
          </div>
        )}
      </div>
      {children}
    </section>
  );
}

export function Table({ columns, children }) {
  return (
    <div className="overflow-x-auto">
      <table className="table-base">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.label} className={c.className || ''}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export function EmptyText({ children }) {
  return <p className="px-5 py-10 text-center text-sm text-slate-500">{children}</p>;
}

export function EmptyState({ text, action }) {
  return (
    <div className="card flex flex-col items-center gap-4 px-6 py-16 text-center">
      <span className="grid size-14 place-items-center rounded-2xl bg-slate-100 text-slate-400">
        {icons.inbox}
      </span>
      <p className="text-sm text-slate-500">{text}</p>
      {action}
    </div>
  );
}
