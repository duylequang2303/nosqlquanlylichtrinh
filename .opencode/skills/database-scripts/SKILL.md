---
name: database-scripts
description: Use when writing, editing, or running schema and seed scripts for MongoDB, Redis, Cassandra, or Neo4j in this project. Triggers on "schema", "seed", "du lieu mau", "CQL", "cypher", "keyspace", "collection", "index", "script database", "tao bang", "khoi tao du lieu".
---

# Script schema & seed cho 4 CSDL

## Vi tri

| CSDL | Schema | Seed script |
|---|---|---|
| MongoDB | Mongoose models trong `backend/src/models/` | `backend/scripts/seed-mongo.js` |
| Cassandra | `database/cassandra/schema.cql` | `backend/scripts/seed-cassandra.js` |
| Neo4j | `database/neo4j/seed.cypher` | `backend/scripts/seed-neo4j.js` |
| Redis | (khong co schema) | `backend/scripts/seed-redis.js` |

Chay tat ca: `cd backend && npm run seed:all`.

## Yeu cau toi thieu cua do an (bat buoc)

- **MongoDB**: >= 2 collection (`users`, `events`, `notes`), CRUD, loc/tim kiem/sap xep/thong ke.
- **Redis**: >= 2 nhom key (`cache:*`, `otp:*`, `session:*`, `leaderboard:*`, `reminders:due`) va co TTL cho du lieu tam.
- **Cassandra**: keyspace rieng `schedule_reminder`; >= 1 bang log (`activity_logs`); co partition key `(user_id, year_month)` va clustering key `(event_time, action)`; truy van theo user/thang/loai hanh dong.
- **Neo4j**: >= 2 loai node (`User`, `Event`, `Tag`); >= 3 loai quan he (`CREATED`, `TAGGED_WITH`, `INTERESTED_IN`, `FOLLOWS`).

## Quy uoc Cassandra

- Partition key nen gom `user_id` + bucket thoi gian (`year_month`) de tranh partition qua lon.
- Luon dung prepared statement: `client.execute(query, params, { prepare: true })`.
- Counter table (`daily_activity_stats`) chi chua cot counter + primary key.
- Comment trong `.cql` bang `--`.

## Quy uoc Neo4j / Cypher

- Dung `MERGE` thay `CREATE` de idempotent.
- Node demo dat thuoc tinh `demo = true` de de don dep.
- Quan he viet hoa: `:CREATED`, `:TAGGED_WITH`, `:INTERESTED_IN`, `:FOLLOWS`.
- Truy van goi y dung `MATCH ... RETURN ... ORDER BY ... LIMIT`.

## Khi sua schema

1. Cap nhat file `.cql`/`.cypher` tuong ung.
2. Cap nhat seed script neu can du lieu mau moi.
3. Cap nhat service doc du lieu (`cassandraService.js`, `graphService.js`) cho khop truong.
4. Chay lai `npm run seed:all` va kiem tra bang truy van.

## Luu y

- Cassandra khong ho tro `JOIN`; thiet ke bang theo truy van (query-first).
- Redis dat TTL cho moi key tam (`EX`), tranh ro ri bo nho.
- Khong luu du lieu nghiep vu chinh vao Redis/Cassandra; chung chi phu tro.
