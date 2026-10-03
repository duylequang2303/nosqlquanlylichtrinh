# Ứng dụng Quản lý Lịch trình Cá nhân & Nhắc nhở

Đồ án cuối kỳ học phần **Dữ liệu NoSQL**. Ứng dụng dùng **4 CSDL NoSQL**:

| CSDL | Loại | Vai trò |
|---|---|---|
| MongoDB | Document | Dữ liệu nghiệp vụ chính (users, events, notes) |
| Redis | Key-Value | Cache, session, OTP, hàng đợi nhắc nhở, leaderboard |
| Cassandra | Column-family | Log hoạt động, lịch sử, time-series |
| Neo4j | Graph | Quan hệ & gợi ý (sở thích, người dùng tương tự) |

Xem kế hoạch chi tiết tại `docs/PLAN.md`.

## Cấu trúc

```
backend/    Node.js + Express (API, cron nhắc nhở)
frontend/   React + Vite (reverse proxy /api -> backend)
database/   Schema/seed cho Cassandra, Neo4j, MongoDB, Redis
docs/       Tài liệu kế hoạch, SRS, SDS
docker-compose.yml   Khởi chạy 4 database
```

## Yêu cầu

- Node.js >= 18
- Docker + Docker Compose (để chạy 4 database)

## Khởi chạy

```bash
# 1) Khoi dong 4 database
docker compose up -d

# 2) Backend
cd backend
cp .env.example .env
npm install
npm run seed:all
npm run dev
```

```bash
# 3) Frontend (mo tab khac)
cd frontend
npm install
npm run dev
```

Truy cập: `http://localhost:5173` - tài khoản demo `an / password123`.

## Ghi chú

- Frontend proxy `/api` sang `http://localhost:3001` (xem `frontend/vite.config.js`).
- Nhắc nhở được xử lý bởi cron mỗi phút (Redis sorted set + log Cassandra).
- Nếu chưa có Docker, có thể cài đặt từng database riêng và cập nhật `backend/.env`.
