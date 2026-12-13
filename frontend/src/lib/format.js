function pad(n) {
  return String(n).padStart(2, '0');
}

export function dinhDangNgay(v) {
  if (!v) return '—';
  return new Date(v).toLocaleString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function gioDayDu(v) {
  if (!v) return '—';
  return new Date(v).toLocaleString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

export function ngay(v) {
  if (!v) return '—';
  const [y, m, d] = String(v).split('-');
  return d ? `${d}/${m}/${y}` : v;
}

// Gia tri cho input type="datetime-local" (gio dia phuong, khong co giay).
export function giaTriNhap(v) {
  if (!v) return '';
  const d = new Date(v);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
