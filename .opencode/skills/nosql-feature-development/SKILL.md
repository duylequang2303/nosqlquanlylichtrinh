---
name: nosql-feature-development
description: Use when adding, changing, or debugging a feature in this project that touches the 4 NoSQL databases (MongoDB, Redis, Cassandra, Neo4j), such as CRUD APIs, caching, logging history, or graph suggestions. Triggers on "them chuc nang", "tinh nang moi", "CRUD", "cache", "log lich su", "goi y", "leaderboard", "reminder", "viet API", "sua service".
---

# Phat trien tinh nang tren 4 CSDL NoSQL

Moi tinh nang phai the hien ro vai tro cua tung CSDL. Khong dung CSDL quan he.

## Vai tro tung CSDL

| CSDL | Vai tro | File lien quan |
|---|---|---|
| MongoDB | Du lieu nghiep vu chinh (document) | `backend/src/models/*.js`, `backend/src/routes/*Routes.js` |
| Redis | cache, session, OTP, hang doi nhac nho, leaderboard (key-value + TTL) | `backend/src/services/redisService.js` |
| Cassandra | log hanh dong, lich su, time-series (column-family) | `backend/src/services/cassandraService.js` |
| Neo4j | quan he & goi y (graph) | `backend/src/services/graphService.js` |

## Mau luong du lieu chuan (event lifecycle)

1. Tao du lieu chinh vao **MongoDB** (`Event.create`).
2. **Xoa cache Redis** lien quan (`redisService.invalidateEvents(userId)`).
3. Day **nhac nho** vao Redis sorted set (`scheduleEventReminders`).
4. Dong bo **graph Neo4j**: tao node + quan he (`graphService.upsertEvent`, `linkEventTag`).
5. Ghi **log Cassandra** (`logActivity`).
6. Cap nhat **leaderboard** khi hoan thanh (`addProductivityPoints`).

## Checklist khi them tinh nang

- [ ] Xac dinh tinh nang thuoc CSDL nao; neu nhieu thi giu dung vai tro tung DB.
- [ ] Model/schema: Mongo dung Mongoose; Cassandra sua `database/cassandra/schema.cql`; Neo4j cap nhat `database/neo4j/seed.cypher`.
- [ ] Service: dat logic tai `backend/src/services/` (khong viet truc tiep vao route neu phuc tap).
- [ ] Route: dang ky trong `backend/src/server.js` (giu tien to `/api`).
- [ ] Auth: dung middleware `requireAuth` cho route can dang nhap.
- [ ] Log: moi hanh dong quan trong goi `logActivity({ userId, action, targetId })`.
- [ ] Cache: ghi/ doc cache cho du lieu hay dung; nho invalidate sau khi ghi.
- [ ] Frontend: them API vao `frontend/src/services/api.js` va trang trong `frontend/src/pages/`.
- [ ] Seed: them du lieu mau neu can, cap nhat `backend/scripts/seed-*.js`.

## Quy uoc code

- ESM (`import`/`export`), backend `"type": "module"`.
- Khong them comment thua; khong commit `.env`.
- Tham so hoa cau lenh Cassandra (`{ prepare: true }`), khong noi chuoi.
- Cypher dung `MERGE` de tranh trung node/quan he.
- Tra loi loi bang `next(err)` de di qua error handler chung.

## Vi du: them tinh nang "danh dau su kien yeu thich"

1. Mongo: them truong `favorite: Boolean` vao `Event` schema.
2. Route: `PATCH /api/events/:id/favorite` -> cap nhat Mongo, `invalidateEvents`, `logActivity`.
3. Redis: cache danh sach yeu thich (`cache:favorites:<userId>`, TTL 120s).
4. Neo4j: them quan he `(User)-[:FAVORITED]->(Event)`; bo sung truy van goi y.
5. Frontend: nut "Yeu thich" trong `Events.jsx`, API trong `api.js`.

## Kiem thu

- Dung curl/Postman voi token tu `POST /api/auth/login`.
- Kiem tra `GET /api/logs/history` de xac nhan log Cassandra.
- Kiem tra `GET /api/graph/suggest-events` de xac nhan graph.
