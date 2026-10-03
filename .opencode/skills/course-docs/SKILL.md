---
name: course-docs
description: Use when creating or updating the course deliverables for this NoSQL final project: SRS, SDS/Database Model, test documentation, report, or group activity report. Triggers on "SRS", "dac ta", "database model", "SDS", "tai lieu", "bao cao", "khao sat", "use case", "tuan 6", "tuan 7", "tuan 11", "nop bai".
---

# Tai lieu do an mon Du lieu NoSQL

## Moc nop

| Tuan | San pham |
|---|---|
| Tuan 6 | **SRS** (Software Requirements Specification) |
| Tuan 7 | **Database Model** |
| Tuan 11 | **Bao cao** (bao cao ket qua + hoat dong nhom) |

## Huong do an da chon

**Xay dung ung dung hoan toan NoSQL** - khong dung CSDL quan he lam CSDL chinh. Xu ly >= 4 loai du lieu: document, key-value, column-family/time-series, graph.

## Cau truc SRS de xuat

1. Gioi thieu (muc tieu, pham vi, doi tuong su dung).
2. Mo ta tong quan he thong.
3. Yeu cau chuc nang (theo tung nhom: quan ly lich trinh, nhac nho, ghi chu, goi y, xep hang, xac thuc).
4. Yeu cau phi chuc nang (hieu nang, bao mat, kha nang mo rong).
5. Use case + actor (nguoi dung, he thong cron).
6. Mo hinh du lieu so bo.
7. Rang buoc & gia dinh.

## Cau truc Database Model de xuat

- **MongoDB**: 3 collection `users`, `events`, `notes` - mo ta truong, kieu, index.
- **Redis**: cac nhom key + kieu du lieu + TTL.
- **Cassandra**: keyspace `schedule_reminder`; bang `activity_logs`, `login_logs`, `daily_activity_stats`; partition key, clustering key.
- **Neo4j**: node `User`/`Event`/`Tag`; quan he `CREATED`/`TAGGED_WITH`/`INTERESTED_IN`/`FOLLOWS`; mau cau truy van Cypher.
- **Bang anh xa**: chuc nang -> CSDL su dung -> ly do chon.

## Nguon su that trong code

- Plan tong the: `docs/PLAN.md`
- Schema Cassandra: `database/cassandra/schema.cql`
- Seed/vi du Cypher: `database/neo4j/seed.cypher`
- Models Mongo: `backend/src/models/`
- Danh sach API: `backend/src/routes/` va `backend/src/server.js`

## Quy tac viet tai lieu

- Tieng Viet, van phong hoc thuat, ro rang.
- Moi CSDL phai neu ro **vai tro** va **ly do lua chon** trong he thong.
- Danh so hinh/bang; moi bang co tieu de.
- Tai lieu tao ra dat trong `docs/` (`docs/SRS.md`, `docs/DATABASE_MODEL.md`, `docs/REPORT.md`).
- Cap nhat `docs/PLAN.md` neu pham vi thay doi.
