---
name: deploy-preview
description: Use when starting, previewing, deploying for local preview, or exposing the backend/frontend of this project, or when the user asks to "chay", "preview", "xem giao dien", "mo web", "deploy", "khoi dong server". Handles the single-port reverse-proxy setup.
---

# Chay & Preview ung dung

Ung dung co 2 service: backend Express (3001) va frontend Vite (5173). Moi truong preview chi mo **mot port**, nen frontend phai **reverse proxy** `/api` sang backend.

## Chay theo thu tu

```bash
# 1) Database (bat buoc co Docker)
docker compose up -d
```

```bash
# 2) Backend - chay nen
cd backend && npm run dev
```

```bash
# 3) Frontend - day la port duoc preview
cd frontend && npm run dev
```

Port preview mac dinh: **5173**.

## Reverse proxy (da cau hinh)

`frontend/vite.config.js`:

```js
export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    allowedHosts: ['.monkeycode-ai.live'],
    proxy: { '/api': { target: 'http://localhost:3001', changeOrigin: true } },
  },
});
```

- Moi request `/api/*` duoc chuyen toi backend 3001.
- `allowedHosts` cho phep truy cap qua domain preview `*.monkeycode-ai.live`.

## Quy tac

- Luon chay backend **truoc** frontend de proxy hoat dong.
- Khong doi port frontend neu khong cap nhat lai preview.
- Khi them bien moi truong, cap nhat `backend/.env.example` (khong commit `.env`).
- Dung terminal nen cho server dai han; khong dung `&`/`timeout` cho server.
- Neu preview bao loi host, kiem tra `allowedHosts` trong `vite.config.js`.

## Kiem tra nhanh

```bash
curl http://localhost:3001/api/health
```

Ket qua mong doi: `{"status":"ok",...}`.
