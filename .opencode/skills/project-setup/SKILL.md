---
name: project-setup
description: Use when setting up, installing, running, resetting, or troubleshooting this NoSQL schedule-reminder project locally. Triggers on "setup", "cai dat", "chay du an", "run project", "docker compose", "seed du lieu", "loi ket noi database", "reset database", or when the user asks how to start backend/frontend or seed sample data.
---

# Project Setup - Quan ly Lich trinh & Nhac nho (NoSQL)

Ung dung gom 4 CSDL NoSQL: **MongoDB, Redis, Cassandra, Neo4j**, backend Node.js/Express (port 3001), frontend React + Vite (port 5173).

## Kien truc thu muc

```
backend/            Node.js + Express; src/{config,models,routes,services,middleware,jobs}
frontend/           React + Vite; proxy /api -> http://localhost:3001
database/mongodb/   (seed qua backend/scripts/seed-mongo.js)
database/cassandra/schema.cql
database/neo4j/seed.cypher
database/redis/     (seed qua backend/scripts/seed-redis.js)
docker-compose.yml  4 database
```

## Quy trinh khoi chay day du

```bash
# 1) Khoi dong 4 database
docker compose up -d

# Doi Cassandra san sang (co the mat 30-60s)
docker compose ps
```

```bash
# 2) Backend
cd backend
cp .env.example .env
npm install
npm run seed:all
npm run dev
```

```bash
# 3) Frontend (terminal khac)
cd frontend
npm install
npm run dev
```

Mo `http://localhost:5173`, dang nhap demo: `an / password123`.

## Kiem tra nhanh

```bash
# Health backend
curl http://localhost:3001/api/health

# Trang thai tung database duoc in o log khi backend khoi dong: [BOOTSTRAP] Database status
```

## Xu ly su co thuong gap

| Trieu chung | Nguyen nhan | Cach xu ly |
|---|---|---|
| `[BOOTSTRAP] ... fail: connect ECONNREFUSED` | DB chua chay | `docker compose up -d`, doi them |
| Cassandra fail luc dau | Cassandra khoi dong cham | Doi 30-60s roi restart backend |
| `Cannot find module` | Chua `npm install` | Chay `npm install` trong thu muc backend/frontend |
| Frontend goi API 404/loi | Backend chua chay hoac sai port | Dam bao backend o 3001, kiem tra proxy trong `frontend/vite.config.js` |
| Port da bi chiem | Process cu | Doi `PORT` trong `backend/.env` |

## Reset du lieu

Chay lai seed se ghi de du lieu mau:

```bash
cd backend && npm run seed:all
```

Voi Cassandra/Neo4j co the xoa rieng bang `database/cassandra/schema.cql` va `database/neo4j/seed.cypher`.

## Luu y

- Khong commit file `.env` (da nam trong `.gitignore`).
- Backend khoi dong khong chan: HTTP server len truoc, ket noi DB sau, nen `/api/health` van OK du DB chua san sang.
- Neu khong co Docker, cai tung database rieng va cap nhat `backend/.env`.
