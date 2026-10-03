# AGENTS.md - Huong dan cho AI coding agent

Du an: **Ung dung Quan ly Lich trinh Ca nhan & Nhac nho** (do an mon Du lieu NoSQL).
Kien truc: 4 CSDL NoSQL + backend Node.js/Express + frontend React/Vite.

## Bo skill co san (`.opencode/skills/`)

- `project-setup` - cai dat, chay, reset, xu ly su co.
- `nosql-feature-development` - them/sua tinh nang tren 4 CSDL.
- `database-scripts` - schema & seed cho Mongo/Redis/Cassandra/Neo4j.
- `deploy-preview` - chay va preview (reverse proxy mot port).
- `course-docs` - SRS / Database Model / bao cao theo tuan.

## Nguyen tac bat buoc

- Khong dung CSDL quan he. Chi MongoDB, Redis, Cassandra, Neo4j.
- Moi CSDL dung dung vai tro: Mongo (nghiep vu chinh), Redis (cache/session/OTP/queue/leaderboard), Cassandra (log/lich su), Neo4j (quan he/goi y).
- Backend dung ESM, khong them comment thua.
- Khong commit `.env` hay `node_modules`.
- API giu tien to `/api`; frontend proxy `/api` -> `http://localhost:3001`.

## Lenh thuong dung

```bash
# Database
docker compose up -d

# Backend
cd backend && npm install && npm run seed:all && npm run dev

# Frontend
cd frontend && npm install && npm run dev
```

## Cau truc nhanh

```
backend/src/config/     ket noi 4 DB
backend/src/models/     Mongoose models
backend/src/services/   redisService, cassandraService, graphService, reminderService
backend/src/routes/     auth, events, notes, graph, logs, leaderboard
backend/src/jobs/       reminderJob (cron moi phut)
frontend/src/pages/     Events, Notes, Suggestions, Logs, Leaderboard, Login
database/               schema.cql, seed.cypher
docs/PLAN.md            ke hoach do an
```
