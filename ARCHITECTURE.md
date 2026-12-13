# Kiến trúc codebase — Quản lý lịch trình (NoSQL)

> File này là bản đồ duy nhất cần đọc đầu mỗi việc. Đọc thêm đúng file liên quan đến việc đang làm. Không quét toàn bộ repo.
> Thư mục gốc project: `nosqlquanlylichtrinh/`. Bỏ qua khi đọc: `node_modules/`, `.git/`, `dist/`, `backups/`, ảnh trong `docs/anh/`, các file báo cáo `.docx/.pdf/.pptx` ở gốc.

## 1. Tổng quan

Ứng dụng quản lý lịch trình cá nhân và nhắc nhở. Dùng 4 CSDL NoSQL, mỗi CSDL một vai trò cố định:

| CSDL | Vai trò | Dữ liệu chính |
|---|---|---|
| MongoDB `schedule_reminder` | Nghiệp vụ chính | users, events, notes |
| Redis | Cache, session, OTP, hàng đợi nhắc, xếp hạng | `session:{token}`, `otp:{email}`, `cache:events:{userId}`, sorted set `reminders:due`, `leaderboard:productivity` |
| Cassandra `schedule_reminder` | Log, lịch sử theo thời gian | activity_logs, activity_by_action, login_logs, daily_activity_stats |
| Neo4j | Quan hệ, gợi ý | User → Event → Tag, sở thích, theo dõi |

Luồng chính: Frontend → `/api` → Backend → 4 CSDL. Tạo/sửa event ghi Mongo, xóa cache Redis, ghi log Cassandra, đồng bộ Neo4j. Cron mỗi phút lấy nhắc đến hạn từ Redis.

## 2. Cây thư mục cần nhớ

```
docker-compose.yml        4 CSDL + RedisInsight(8001), Kassandra(8002), mongo-express(8083)
backend/                  Node.js + Express (ESM) — bản tham chiếu, chạy cổng 3001
backend/src/config/       Kết nối: mongodb.js, redis.js, cassandra.js, neo4j.js, auth.js
backend/src/models/       User.js, Event.js, Note.js (Mongoose)
backend/src/services/     redisService, cassandraService, graphService, reminderService
backend/src/routes/       auth, events, notes, graph, logs, leaderboard, ai
backend/src/middleware/   auth.js (JWT)
backend/src/jobs/         reminderJob.js (cron mỗi phút, có khoá phân tán Redis)
backend/scripts/          seed-mongo/redis/cassandra/neo4j.js, rebuild-*.js
backend-java/             Spring Boot 3.3.5 + JDK 17 + Maven — cùng API, cổng 3001, thêm WebSocket + Admin
frontend/                 React + Vite + Tailwind, cổng 5173, proxy /api -> localhost:3001
frontend/src/pages/       Login, Events, Notes, Suggestions, Activity
frontend/src/services/    api.js (gọi API)
frontend/src/components/  ui.jsx | lib/format.js | App.jsx (điều hướng tab)
database/cassandra/schema.cql   database/neo4j/seed.cypher
docs/                     PLAN.md, thiết kế, khảo sát — chỉ đọc khi làm báo cáo
scripts/                  mongo-indexes.js, cassandra-ttl.cql, db-admin.sh (dùng cho bản Java)
tools/                    Script kiểm thử API và tạo báo cáo
```

## 3. Hai backend — tránh sửa nhầm

- `backend/` (Node): bản gốc/tham chiếu. `backend-java/README.md` ghi rõ không sửa bản Node khi làm bản Java.
- `backend-java/`: Spring Boot, `web/` (Controller), `service/`, `domain/` chia theo mongo/cassandra/neo4j/redis, `repository/` (Mongo), `security/` (JWT), `config/` (Security, Jackson, WebSocket), `StartupRunner` tạo admin. WebSocket tại `ws://localhost:3001/ws`, backup/import-export qua `/api/admin/...` bằng `scripts/db-admin.sh`.
- Hai bản dùng chung frontend, chung 4 CSDL, chỉ chạy một bản tại cổng 3001 mỗi lần.
- Khác biệt API: bản Node có thêm `POST /api/ai/suggestions` và `GET /api/graph/tags`; bản Java không có hai route này, nhưng có thêm `GET /api/leaderboard` (danh sách xếp hạng) và 4 route `/api/admin/{backup,restore,export,import}/{database}`. Frontend gọi cả nhóm AI/tags nên khi chạy bản Java, hai phần đó báo lỗi.

## 4. Thiết kế dữ liệu

**MongoDB** — quan hệ bằng chuỗi `userId`/`eventId`, không `$lookup`.
- `users`: username, email, passwordHash, fullName, avatarUrl, timezone, settings, tags. Unique: username, email.
- `events`: userId, title, description, location, startAt, endAt, allDay, categoryId, tags, priority, status, recurrence, reminders[], checklist[], attachments[]. Index: userId, startAt, `{userId,startAt}`, text title/description.
- `notes`: userId, eventId, title, content, mood, tags, pinned, images.

**Redis** — `session:{token}` TTL 1 ngày; `otp:{email}` TTL 5 phút; `cache:events:{userId}` TTL mặc định 300s nhưng route events truyền 120s khi ghi (sửa/xóa event thì xóa cache); `reminders:due` sorted set, điểm = thời gian đến hạn, lấy bằng Lua script claim nguyên tử; `reminder:payload:{id}` TTL 7 ngày; `leaderboard:productivity` sorted set; `lock:job:{name}` khoá cron `SET NX EX` 25s + heartbeat gia hạn. `cache:user:{id}` chỉ khai báo/sseed, runtime không dùng.

**Cassandra** — ghi nhiều, đọc theo khóa phân vùng, không lọc toàn bảng.
- `activity_logs`: PK `((user_id, year_month), event_time, action)` giảm dần.
- `activity_by_action`: PK `((user_id, action), year_month, event_time)`.
- `login_logs`: PK `(user_id, login_date, event_time)`.
- `daily_activity_stats`: PK `(user_id, day, action)`, cột đếm `total` (counter).

**Neo4j** — nút `User`, `Event`, `Tag`. Quan hệ: `(:User)-[:CREATED]->(:Event)`, `(:Event)-[:TAGGED_WITH]->(:Tag)`, `(:User)-[:INTERESTED_IN]->(:Tag)`, `(:User)-[:FOLLOWS]->(:User)`. Unique: user_id, event_id, tag name. Dùng cho: gợi ý event, người dùng tương tự, event liên quan, `shortestPath` tối đa 3 bước.

## 5. API (tiền tố `/api`)

Bản Node (`server.js` + `routes/`): **30 endpoint gồm health**, đếm từ `router.<method>` và `app.get('/api/health')`. Auth: register, login, logout, me, otp/request, otp/verify (6). Events: list, stats, get, create, update, complete, delete (7). Notes: list, create, update, delete (4). Graph: tags, suggest-events, similar-users, related-events, interest, follow, connection (7). Logs: history, history theo action, daily-stats (3). Leaderboard: chỉ `GET /leaderboard/me` — điểm của tôi, không có danh sách xếp hạng (1). AI: `POST /ai/suggestions` (1). Health: 1. Tổng: 6+7+4+7+3+1+1+1 = 30.

Bản Java (`web/*Controller.java`): **33 endpoint gồm health**, đếm từ các annotation `@Get/@Post/@Put/@Patch/@DeleteMapping`. Auth 6, Events 7, Notes 4, Graph 6 (không có `/tags`), Logs 3, Leaderboard 2 (thêm danh sách), Admin 4 (`POST /api/admin/{backup,restore,export,import}/{database}`), Health 1. Tổng: 6+7+4+6+3+2+4+1 = 33. Không có `/ai/suggestions` và `/graph/tags`.

Xác thực: JWT hai lớp — chữ ký + session Redis còn hạn (logout xóa session thì token bị chặn dù chữ ký còn đúng); `JWT_SECRET` bắt buộc từ env, không dùng giá trị mẫu. OTP chỉ in/trả mã khi bật `OTP_RETURN_CODE=1` và không ở production. Tài khoản demo seed: `an` / `password123`; bản Java thêm admin `admin` / `admin123` (đổi bằng `ADMIN_USERNAME`/`ADMIN_PASSWORD`, tạo lúc khởi động).

## 6. Cổng và lệnh chạy

| Dịch vụ | Cổng | Dịch vụ | Cổng |
|---|---|---|---|
| Frontend Vite | 5173 | Backend (Node/Java) | 3001 |
| MongoDB | 27017 | Redis | 6379 |
| Cassandra | 9042 | Neo4j HTTP/Bolt | 7474 / 7687 |
| RedisInsight / Kassandra / mongo-express | 8001 / 8002 / 8083 | | |

```bash
docker compose up -d                                  # ở thư mục nosqlquanlylichtrinh/
cd backend && npm install && npm run seed:all && npm run dev     # Node, JWT_SECRET phải đặt trong backend/.env
cd backend-java && mvn -q -DskipTests package && SERVER_PORT=3001 java -jar target/nosql-schedule-0.0.1-SNAPSHOT.jar
cd frontend && npm install && npm run dev
```

Seed Node: `seed:all` chạy mongo → redis → cassandra → neo4j; seed Mongo upsert 4 user demo (an, binh, chi, dung, mật khẩu `password123`) theo username nên giữ nguyên ObjectId, ghi `database/seed-demo.json` làm mã chuan cho 3 seed còn lại.

Biến môi trường: xem `backend/.env.example` (PORT, JWT_SECRET, MONGO_URI, REDIS_URL, CASSANDRA_*, NEO4J_*, AI_*). Không commit `.env`.

## 7. Quy tắc đọc code cho AI (để tiết kiệm thời gian/token)

1. Chỉ đọc file này + `AGENTS.md` đầu mỗi việc. Đây đã đủ bản đồ.
2. Chỉ mở file/d thư mục đúng phần việc. Ví dụ: sửa nhắc việc → `reminderService.js` + `reminderJob.js` + `redisService.js`.
3. Không glob/đọc lại toàn repo, không đọc `docs/`, báo cáo Word/PDF, `node_modules` trừ khi người dùng yêu cầu làm báo cáo.
4. Không dùng CSDL quan hệ. Giữ đúng vai trò 4 CSDL ở mục 1. Không sửa bản Node khi việc thuộc `backend-java/` và ngược lại.
5. Khi thêm tính năng: API ở `routes/`/`web/`, logic ở `services/`/`service/`, kết nối DB ở `config/`. Frontend thêm trang vào `frontend/src/pages/` và nối `services/api.js`.
