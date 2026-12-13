# 02 — Index và cấu hình backend Java

- Ngày: 2026-12-11
- Backend: `backend-java/` (Spring Boot 3.3.5, JDK 17, Maven)
- Cổng: **3001** (`SERVER_PORT`), frontend React giữ nguyên gọi `/api` qua Vite proxy

## 1. 15 index MongoDB

Spring Data tắt tự tạo index (`spring.data.mongodb.auto-index-creation: false`) để giữ đúng tên index cũ. Database hiện có đủ 15 index:

| # | Collection | Tên index | Trường | Loại |
|---|---|---|---|---|
| 1 | `users` | `_id_` | `_id` | mặc định |
| 2 | `users` | `username_1` | `username` | unique |
| 3 | `users` | `email_1` | `email` | unique |
| 4 | `events` | `_id_` | `_id` | mặc định |
| 5 | `events` | `userId_1` | `userId` | single |
| 6 | `events` | `startAt_1` | `startAt` | single |
| 7 | `events` | `categoryId_1` | `categoryId` | single |
| 8 | `events` | `tags_1` | `tags` | multikey |
| 9 | `events` | `userId_1_startAt_1` | `userId`, `startAt` | compound |
| 10 | `events` | `title_text_description_text` | `title`, `description` | text |
| 11 | `notes` | `_id_` | `_id` | mặc định |
| 12 | `notes` | `userId_1` | `userId` | single |
| 13 | `notes` | `eventId_1` | `eventId` | single |
| 14 | `notes` | `tags_1` | `tags` | multikey |
| 15 | `notes` | `title_text_content_text` | `title`, `content` | text |

Tạo lại trên máy mới:

```bash
docker exec -i sr_mongodb mongosh schedule_reminder < scripts/mongo-indexes.js
```

Ví dụ explain cho AP-01/AP-02:

```js
db.events.find({ userId: "..." }).sort({ startAt: 1 }).explain("executionStats")
```

## 2. Redis — key và TTL

| Key | Kiểu | TTL | Ghi chú |
|---|---|---|---|
| `session:{token}` | String | 86.400 giây | phiên đăng nhập; JWT chỉ hợp lệ khi key còn |
| `otp:{email}` | String | 300 giây | OTP demo, trả `devCode` |
| `cache:events:{userId}` | String JSON | 120 giây | cache-aside danh sách sự kiện; xoá khi ghi |
| `reminders:due` | Sorted Set | không TTL | score = epoch ms |
| `reminder:payload:{id}` | String JSON | 7 ngày | payload nhắc nhở |
| `leaderboard:productivity` | Sorted Set | không TTL | điểm năng suất |
| `lock:job:reminder-job` | String | 25 giây | khoá cron bằng `SET NX EX` |

## 3. Cassandra — TTL và consistency

- Keyspace `schedule_reminder`; replication `SimpleStrategy`, RF = 1 (giữ nguyên của bản Node).
- **TTL 90 ngày** (`7776000` giây) đã bật cho 3 bảng log:

```bash
docker exec -i sr_cassandra cqlsh < scripts/cassandra-ttl.cql
docker exec sr_cassandra cqlsh -e "SELECT table_name, default_time_to_live FROM system_schema.tables WHERE keyspace_name='schedule_reminder';"
```

| Bảng | default_time_to_live |
|---|---|
| `activity_logs` | 7776000 |
| `activity_by_action` | 7776000 |
| `login_logs` | 7776000 |
| `daily_activity_stats` | 0 (counter, không TTL) |

- **Consistency**: mọi câu lệnh trong `CassandraService` đặt `LOCAL_QUORUM` ở tầng code (`BoundStatement.setConsistencyLevel`). Với RF = 1, LOCAL_QUORUM đọc/ghi đúng node local.

## 4. Neo4j

| Loại | Tên | Thuộc tính |
|---|---|---|
| Constraint | `user_id_unique` | `(:User).id` |
| Constraint | `event_id_unique` | `(:Event).id` |
| Constraint | `tag_name_unique` | `(:Tag).name` |
| Index | `user_username` | `(:User).username` |

Quan hệ: `CREATED`, `TAGGED_WITH`, `INTERESTED_IN`, `FOLLOWS`. Backend kiểm tra constraint khi khởi động (`StartupRunner`).

## 5. Xác thực và phân quyền

- JWT HS256, hạn 86.400 giây; token phải còn phiên trong Redis.
- 2 role: `ADMIN`, `USER`. Đăng ký mới luôn là `USER`.
- Tài khoản ADMIN tạo tự động khi khởi động nếu chưa có:
  - username: `${ADMIN_USERNAME:admin}`
  - password: `${ADMIN_PASSWORD:admin123}`
- Chặn quản trị: `/api/admin/**` yêu cầu `ROLE_ADMIN`. Người dùng thường nhận 403.
- Công khai: `/api/health`, `/api/auth/register`, `/api/auth/login`, `/api/auth/otp/**`, `GET /api/leaderboard`, `/ws`.

## 6. WebSocket

- Endpoint: `ws://localhost:3001/ws` (raw WebSocket, không STOMP).
- Sự kiện gửi đi:
  - `{"type":"event_created",...}`
  - `{"type":"event_updated",...}`
  - `{"type":"event_status_changed",...,"status":"done","points":15}`
  - `{"type":"event_deleted",...}`
  - `{"type":"reminder_due",...}` khi cron xử lý nhắc nhở.

## 7. Admin backup / export

4 endpoint (mỗi endpoint nhận 1 trong 4 giá trị `mongo|redis|cassandra|neo4j`):

| Method + path | Việc làm |
|---|---|
| `POST /api/admin/backup/{db}` | mongodump / Redis RDB / nodetool snapshot / APOC dump |
| `POST /api/admin/restore/{db}` | mongorestore / RDB + restart / COPY FROM / cypher-shell |
| `POST /api/admin/export/{db}` | mongoexport / RDB / COPY TO / APOC export |
| `POST /api/admin/import/{db}` | mongoimport / RDB / COPY FROM / cypher-shell |

Script: `scripts/db-admin.sh`. Kết quả ghi vào `backups/<db>/`. Endpoint chạy script bằng `bash`, thời gian tối đa 180 giây.

Neo4j cần bật APOC ghi/đọc file trong `docker-compose.yml`:

```yaml
- NEO4J_apoc_export_file_enabled=true
- NEO4J_apoc_import_file_enabled=true
```

APOC ghi file vào thư mục `import` của container (`/var/lib/neo4j/import`), không ghi vào `/tmp`.

## 8. Biến môi trường

| Biến | Mặc định |
|---|---|
| `SERVER_PORT` | `3001` |
| `JWT_SECRET` | chuỗi dev (đổi khi nộp) |
| `JWT_TTL_SECONDS` | `86400` |
| `MONGO_URI` | `mongodb://localhost:27017/schedule_reminder` |
| `REDIS_HOST`, `REDIS_PORT` | `localhost`, `6379` |
| `CASSANDRA_CONTACT_POINTS`, `CASSANDRA_PORT`, `CASSANDRA_DATACENTER`, `CASSANDRA_KEYSPACE` | `localhost`, `9042`, `datacenter1`, `schedule_reminder` |
| `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` | `bolt://localhost:7687`, `neo4j`, `password123` |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | `admin`, `admin123` |
| `BACKUP_SCRIPT` | `../scripts/db-admin.sh` |

Xem mẫu tại `backend-java/.env.example`. Không commit `.env` thật.

## 9. Chạy backend

```bash
cd backend-java
mvn -q -DskipTests package
SERVER_PORT=3001 java -jar target/nosql-schedule-0.0.1-SNAPSHOT.jar
```

Yêu cầu: JDK 17, Maven 3.9+, 4 container trong `docker-compose.yml` đang chạy.
