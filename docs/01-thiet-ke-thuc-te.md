# 01 — Thiết kế thực tế (chốt từ code)

- Ngày: 2026-12-11
- Nguồn: code trong repo, dữ liệu đang chạy trong Docker, không suy diễn ngoài code
- Quy ước: mọi dòng có `file:dòng` là bằng chứng; chỗ code không đủ kết luận ghi **"chưa xác định"**
- Tài liệu này dùng lại cho Chương 3 (SRS), Chương 4 (SDS), Chương 5 và Chương 6

## 0. Tóm tắt số lượng

| Hạng mục | Số lượng |
|---|---|
| Collection MongoDB | 3 (`users`, `events`, `notes`) |
| Bảng Cassandra | 4 (`activity_logs`, `activity_by_action`, `login_logs`, `daily_activity_stats`) |
| Nhãn node Neo4j | 3 (`User`, `Event`, `Tag`) |
| Quan hệ Neo4j | 4 (`CREATED`, `TAGGED_WITH`, `INTERESTED_IN`, `FOLLOWS`) |
| Key pattern Redis | 8 (1 pattern chỉ dùng khi seed) |
| Endpoint API | 29 (gồm `/api/health`) |
| Màn hình giao diện | 6 màn hình + thanh tab |
| Access Pattern (AP) | 23 |
| Yêu cầu chức năng (FR) | 15 |

## 1. MongoDB

### 1.1. Collection và field

Database: `schedule_reminder` (`backend/src/config/mongodb.js:5`).

**`users`** — 4 bản ghi hiện tại (`backend/src/models/User.js:3-21`)

| Field | Kiểu | Ghi chú |
|---|---|---|
| `_id` | ObjectId | khoá chính |
| `username` | String | bắt buộc, unique |
| `email` | String | bắt buộc, unique |
| `passwordHash` | String | bắt buộc, bcrypt |
| `fullName` | String | mặc định `''` |
| `avatarUrl` | String | mặc định `''` |
| `timezone` | String | mặc định `Asia/Ho_Chi_Minh` |
| `settings.theme` | String enum | `light` / `dark` |
| `settings.reminderChannels` | [String] | mặc định `['push']` |
| `settings.dailyDigest` | Boolean | mặc định `true` |
| `tags` | [String] | mặc định `[]` |
| `createdAt`, `updatedAt` | Date | `timestamps: true` |

**`events`** — 8 bản ghi hiện tại (`backend/src/models/Event.js:3-43`)

| Field | Kiểu | Ghi chú |
|---|---|---|
| `_id` | ObjectId | khoá chính |
| `userId` | String | tham chiếu `users._id`, bắt buộc |
| `title` | String | bắt buộc |
| `description` | String | mặc định `''` |
| `location` | String | mặc định `''` |
| `startAt`, `endAt` | Date | bắt buộc |
| `allDay` | Boolean | mặc định `false` |
| `categoryId` | String | mặc định `null`, **không có collection danh mục** |
| `tags` | [String] | mặc định `[]` |
| `priority` | String enum | `low` / `medium` / `high` |
| `status` | String enum | `pending` / `done` / `cancelled` |
| `recurrence.rule` | String enum | `none` / `daily` / `weekly` / `monthly` |
| `recurrence.until` | Date | mặc định `null` |
| `reminders[]` | mảng nhúng | `minutesBefore: Number`, `channel: push/email/sms`, `sent: Boolean`, `sentAt: Date` (`Event.js:3-11`) |
| `checklist[]` | mảng nhúng | `text: String`, `done: Boolean` |
| `attachments` | [String] | mặc định `[]` |
| `createdAt`, `updatedAt` | Date | `timestamps: true` |

**`notes`** — 1 bản ghi hiện tại (`backend/src/models/Note.js:3-19`)

| Field | Kiểu | Ghi chú |
|---|---|---|
| `_id` | ObjectId | khoá chính |
| `userId` | String | tham chiếu `users._id` |
| `eventId` | String | tham chiếu `events._id`, mặc định `null` |
| `title` | String | mặc định `''` |
| `content` | String | mặc định `''` |
| `mood` | String | mặc định `''` |
| `tags` | [String] | mặc định `[]` |
| `pinned` | Boolean | mặc định `false` |
| `images` | [String] | mặc định `[]` |
| `createdAt`, `updatedAt` | Date | `timestamps: true` |

### 1.2. Index đang có (lấy từ MongoDB đang chạy)

| Collection | Tên index | Trường | Loại |
|---|---|---|---|
| `users` | `_id_` | `_id` | mặc định |
| `users` | `username_1` | `username` | unique |
| `users` | `email_1` | `email` | unique |
| `events` | `_id_` | `_id` | mặc định |
| `events` | `userId_1` | `userId` | single |
| `events` | `startAt_1` | `startAt` | single |
| `events` | `categoryId_1` | `categoryId` | single |
| `events` | `tags_1` | `tags` | multikey |
| `events` | `userId_1_startAt_1` | `userId`, `startAt` | compound |
| `events` | `title_text_description_text` | `title`, `description` | text |
| `notes` | `_id_` | `_id` | mặc định |
| `notes` | `userId_1` | `userId` | single |
| `notes` | `eventId_1` | `eventId` | single |
| `notes` | `tags_1` | `tags` | multikey |
| `notes` | `title_text_content_text` | `title`, `content` | text |

Nguồn khai báo: `backend/src/models/User.js:4-5,21`, `Event.js:14-37,40-41`, `Note.js:4-15,17`.
Không có `$jsonSchema` validation, không có TTL index.

### 1.3. Quyết định nhúng / tham chiếu thấy trong code

| Quan hệ | Cách làm | Bằng chứng |
|---|---|---|
| Event → reminders, checklist, attachments | **Nhúng** (mảng con trong document) | `Event.js:3-11,31-36` |
| User → settings | **Nhúng** (object con) | `User.js:10-14` |
| Note → event | **Tham chiếu** bằng chuỗi `eventId` | `Note.js:5`, `noteRoutes.js:34` |
| Event → user | **Tham chiếu** bằng chuỗi `userId` | `Event.js:15`, `eventRoutes.js:107` |
| Event → category | Chỉ có `categoryId`, không có collection `categories`, không populate | `Event.js:26` |
| Bất kỳ | Không dùng `$lookup`, `$graphLookup`, `DBRef`, populate | tìm cả `backend/src`: 0 kết quả |

## 2. Redis

Nguồn kết nối: `redis://localhost:6379` (`backend/src/config/redis.js:8`). Không có mật khẩu.

| Key pattern | Kiểu | TTL thật | Lệnh dùng | Nơi gọi |
|---|---|---|---|---|
| `session:{token}` | String (userId) | 86.400 giây (1 ngày), tham số mặc định | `SET key value EX 86400`, `GET`, `DEL` | `redisService.js:17-24`; gọi ở `authRoutes.js:58,75`; đọc ở `middleware/auth.js:12` |
| `otp:{email}` | String (mã 6 số) | 300 giây | `SET … EX 300`, `GET`, `DEL` | `redisService.js:28-37`; `authRoutes.js:97,108,111` |
| `cache:events:{userId}` | String JSON | 120 giây khi route gọi (`eventRoutes.js:65`); mặc định service 300 giây (`redisService.js:40`) | `SET … EX`, `GET`, `DEL` | `redisService.js:40-49`; `eventRoutes.js:59-65,108,148,186,200` |
| `cache:user:{id}` | String JSON | 300 giây (chỉ seed) | `SET … EX 300` | chỉ `backend/scripts/seed-redis.js`; **runtime không đọc/ghi** (`redisService.js:7` khai báo) |
| `reminders:due` | Sorted Set | không TTL | `ZADD`, `ZRANGEBYSCORE`, `ZREM`, `ZCARD` (script kiểm thử) | `redisService.js:52-79`; `reminderService.js:13,27,36,43,63` |
| `reminder:payload:{id}` | String JSON | 604.800 giây (7 ngày) | `SET … EX`, `GET`, `DEL` (trong `MULTI/EXEC`) | `redisService.js:52-58,63,78` |
| `leaderboard:productivity` | Sorted Set | không TTL | `ZINCRBY`, `ZREVRANGE … WITHSCORES`, `ZADD` (seed/test) | `redisService.js:82-92`; `eventRoutes.js:188`; `leaderboardRoutes.js:54` |
| `lock:job:{name}` | String | 25 giây khi cron gọi (`reminderService.js:33`); mặc định 30 giây (`redisService.js:95`) | `SET key 1 NX EX ttl` | `redisService.js:95-97`; `reminderService.js:33` |

Trạng thái hiện tại: `DBSIZE` = 1, chỉ còn `leaderboard:productivity` với 3 thành viên (140, 120, 95 điểm). Các key session/OTP/cache đã hết hạn.

## 3. Cassandra

- Keyspace: `schedule_reminder`
- Replication: `SimpleStrategy`, `replication_factor: 1` (`database/cassandra/schema.cql:7-8`)
- Consistency level: **chưa xác định** — code không đặt `consistency` cho bất kỳ câu lệnh nào (tìm cả backend: 0 kết quả)
- TTL: **không có** — không bảng nào có `default_time_to_live`, không câu lệnh nào dùng `USING TTL`

| Bảng | Partition key | Clustering key | Cột | TTL | Câu lệnh / nơi dùng |
|---|---|---|---|---|---|
| `activity_logs` | `(user_id, year_month)` | `event_time DESC, action ASC` | `user_id text`, `year_month text`, `event_time timestamp`, `action text`, `target_id text`, `metadata text` | không | `INSERT` (`cassandraService.js:30-40`); `SELECT` lịch sử (`:95-101`) |
| `activity_by_action` | `(user_id, action)` | `year_month DESC, event_time DESC` | như trên | không | `INSERT` (`:46-56`); `SELECT` theo hành động (`:105-112`) |
| `login_logs` | `user_id` | `login_date DESC, event_time DESC` | thêm `ip text`, `device text`, `success boolean` | không | `INSERT` (`:73-79`); gọi ở `authRoutes.js:45,51,55` |
| `daily_activity_stats` | `user_id` | `day, action` | `total counter` | không | `UPDATE … total = total + 1` (`:86-90`); `SELECT` theo khoảng ngày (`:125-129`) |

Định nghĩa bảng: `database/cassandra/schema.cql:13-52`.
Số dòng hiện tại: `activity_logs` 123, `activity_by_action` 124, `login_logs` 7, `daily_activity_stats` 26. Hai bảng log lệch 1 dòng, cần đối chiếu.

Câu lệnh đọc chi tiết:

| Mục đích | CQL | Dòng |
|---|---|---|
| Lịch sử theo user + tháng | `SELECT user_id, event_time, action, target_id, metadata FROM activity_logs WHERE user_id = ? AND year_month = ? LIMIT ?` | `cassandraService.js:95-99` |
| Lịch sử theo hành động | `SELECT … FROM activity_by_action WHERE user_id = ? AND action = ? AND year_month = ? LIMIT ?` | `cassandraService.js:105-110` |
| Đếm theo ngày trong tháng | `SELECT day, action, total FROM daily_activity_stats WHERE user_id = ? AND day >= ? AND day <= ?` | `cassandraService.js:125-129` |

## 4. Neo4j

Kết nối: `bolt://localhost:7687`, user `neo4j` (`backend/src/config/neo4j.js:9-16`).

### 4.1. Node, quan hệ, thuộc tính

| Thành phần | Tên | Thuộc tính | Ràng buộc / index |
|---|---|---|---|
| Node | `User` | `id`, `username`, `fullName` | `user_id_unique` (unique `id`), index `user_username` |
| Node | `Event` | `id`, `title`, `startAt` | `event_id_unique` (unique `id`) |
| Node | `Tag` | `name` | `tag_name_unique` (unique `name`) |
| Quan hệ | `(:User)-[:CREATED]->(:Event)` | — | — |
| Quan hệ | `(:Event)-[:TAGGED_WITH]->(:Tag)` | — | — |
| Quan hệ | `(:User)-[:INTERESTED_IN]->(:Tag)` | — | — |
| Quan hệ | `(:User)-[:FOLLOWS]->(:User)` | — | — |

Nguồn: `backend/src/services/graphService.js:40-55,61,78,106,115`; ràng buộc `database/neo4j/seed.cypher:14-17`.
Số node hiện tại: 4 `User`, 8 `Event`, 5 `Tag`.

### 4.2. Cypher có trong code

| Mục đích | Cypher (rút gọn) | Dòng |
|---|---|---|
| Tạo/cập nhật User | `MERGE (u:User {id:$id}) SET u.username=$, u.fullName=$` | `graphService.js:40-42` |
| Tạo/cập nhật Event + CREATED | `MERGE (e:Event {id:$id}) SET …; MATCH (u),(e) MERGE (u)-[:CREATED]->(e)` | `graphService.js:48-56` |
| Tạo Tag | `MERGE (t:Tag {name:$name})` | `graphService.js:61` |
| Xoá Event | `MATCH (e:Event {id:$eventId}) DETACH DELETE e` | `graphService.js:65-66` |
| Thay toàn bộ tag | `MATCH (e)-[r:TAGGED_WITH]->() DELETE r WITH e UNWIND $tags … MERGE (e)-[:TAGGED_WITH]->(t)` | `graphService.js:72-80` |
| Tạo constraint/index | 3 `CREATE CONSTRAINT … IS UNIQUE`, 1 `CREATE INDEX` | `graphService.js:84-92` |
| Gắn 1 tag | `MATCH (e:Event),(t:Tag) MERGE (e)-[:TAGGED_WITH]->(t)` | `graphService.js:95-99` |
| Theo dõi | `MATCH (a:User),(b:User) MERGE (a)-[:FOLLOWS]->(b)` | `graphService.js:103-107` |
| Quan tâm tag | `MERGE (t:Tag); MATCH (u),(t) MERGE (u)-[:INTERESTED_IN]->(t)` | `graphService.js:111-117` |
| Gợi ý sự kiện | `MATCH (u)-[:INTERESTED_IN]->(t)<-[:TAGGED_WITH]-(e) WHERE NOT (u)-[:CREATED]->(e) RETURN … ORDER BY score DESC LIMIT $limit` | `graphService.js:123-131` |
| Người dùng tương tự | `MATCH (u)-[:INTERESTED_IN]->(t)<-[:INTERESTED_IN]-(other) … ORDER BY common DESC LIMIT` | `graphService.js:135-143` |
| Sự kiện liên quan | `MATCH (e)-[:TAGGED_WITH]->(t)<-[:TAGGED_WITH]-(other) … ORDER BY score DESC LIMIT` | `graphService.js:147-155` |
| Lấy tên theo id | `MATCH (u:User) WHERE u.id IN $ids RETURN u.id, u.username` | `graphService.js:159-166` |
| Đường kết nối ≤ 3 bước | `MATCH path = shortestPath((a:User)-[:FOLLOWS*..3]-(b:User)) RETURN …` | `graphService.js:169-175` |

## 5. API

Tất cả dưới tiền tố `/api`, JSON. Cột "Màn hình" ghi tên file frontend gọi API; "không có" nghĩa là API tồn tại nhưng giao diện chưa dùng.

| # | Method + endpoint | Mô tả | CSDL tham gia | Màn hình gọi | Dòng |
|---|---|---|---|---|---|
| 1 | `GET /api/health` | kiểm tra backend sống | không | không (dùng khi vận hành) | `server.js:23` |
| 2 | `POST /api/auth/register` | tạo tài khoản | Mongo, Neo4j, Cassandra | `Login.jsx` | `authRoutes.js:13` |
| 3 | `POST /api/auth/login` | đăng nhập, cấp JWT + phiên Redis | Mongo, Redis, Neo4j, Cassandra | `Login.jsx` | `authRoutes.js:37` |
| 4 | `POST /api/auth/logout` | xoá phiên | Redis, Cassandra | `App.jsx` | `authRoutes.js:73` |
| 5 | `GET /api/auth/me` | hồ sơ người đang đăng nhập | Mongo | `App.jsx` | `authRoutes.js:83` |
| 6 | `POST /api/auth/otp/request` | sinh OTP (trả `devCode` để demo) | Redis | không có | `authRoutes.js:93` |
| 7 | `POST /api/auth/otp/verify` | kiểm tra OTP | Redis | không có | `authRoutes.js:105` |
| 8 | `GET /api/events` | danh sách + lọc + tìm + cache | Redis, Mongo | `Events.jsx` | `eventRoutes.js:45` |
| 9 | `GET /api/events/stats` | đếm theo status/priority | Mongo | không có | `eventRoutes.js:75` |
| 10 | `GET /api/events/:id` | chi tiết sự kiện | Mongo | không có | `eventRoutes.js:91` |
| 11 | `POST /api/events` | tạo sự kiện, đặt nhắc nhở, đồng bộ graph, ghi log | Mongo, Redis, Neo4j, Cassandra | `Events.jsx` | `eventRoutes.js:101` |
| 12 | `PUT /api/events/:id` | sửa sự kiện, thay nhắc nhở và tag | Mongo, Redis, Neo4j, Cassandra | không có | `eventRoutes.js:130` |
| 13 | `PATCH /api/events/:id/complete` | hoàn thành, cộng điểm (idempotent) | Mongo, Redis, Cassandra | `Events.jsx` | `eventRoutes.js:173` |
| 14 | `DELETE /api/events/:id` | xoá sự kiện, xoá node graph, huỷ nhắc | Mongo, Redis, Neo4j, Cassandra | `Events.jsx` | `eventRoutes.js:196` |
| 15 | `GET /api/notes` | danh sách/lọc ghi chú | Mongo | `Notes.jsx` | `noteRoutes.js:29` |
| 16 | `POST /api/notes` | tạo ghi chú | Mongo, Cassandra | `Notes.jsx` | `noteRoutes.js:43` |
| 17 | `PUT /api/notes/:id` | sửa ghi chú | Mongo | không có | `noteRoutes.js:53` |
| 18 | `DELETE /api/notes/:id` | xoá ghi chú | Mongo | không có | `noteRoutes.js:67` |
| 19 | `GET /api/graph/suggest-events` | gợi ý sự kiện theo sở thích | Neo4j | `Suggestions.jsx` | `graphRoutes.js:9` |
| 20 | `GET /api/graph/similar-users` | người dùng cùng sở thích | Neo4j | `Suggestions.jsx` | `graphRoutes.js:20` |
| 21 | `GET /api/graph/related-events/:eventId` | sự kiện chia sẻ tag | Neo4j | không có | `graphRoutes.js:31` |
| 22 | `POST /api/graph/interest` | thêm sở thích | Neo4j | `Suggestions.jsx` | `graphRoutes.js:42` |
| 23 | `POST /api/graph/follow/:userId` | theo dõi người dùng | Neo4j | không có | `graphRoutes.js:52` |
| 24 | `GET /api/graph/connection/:userId` | đường kết nối ngắn nhất | Neo4j | không có | `graphRoutes.js:62` |
| 25 | `GET /api/logs/history` | lịch sử theo tháng | Cassandra | `Logs.jsx` | `logRoutes.js:14` |
| 26 | `GET /api/logs/history/:action` | lọc lịch sử theo hành động | Cassandra | không có | `logRoutes.js:26` |
| 27 | `GET /api/logs/daily-stats` | đếm hoạt động theo ngày | Cassandra | `Logs.jsx` | `logRoutes.js:38` |
| 28 | `GET /api/leaderboard` | bảng xếp hạng công khai | Redis, Mongo, Neo4j (dự phòng) | `Leaderboard.jsx` | `leaderboardRoutes.js:52` |
| 29 | `GET /api/leaderboard/me` | điểm của người đang đăng nhập | Redis, Mongo | `Leaderboard.jsx` | `leaderboardRoutes.js:63` |

Xác thực: mọi route events/notes/graph/logs và 2 route auth (`logout`, `me`) dùng middleware `requireAuth`; middleware đọc token Bearer, tra `session:{token}` trong Redis (`backend/src/middleware/auth.js:3-18`).

## 6. Màn hình giao diện

| Màn hình | File | Người dùng làm được | API gọi |
|---|---|---|---|
| Đăng nhập / Đăng ký | `frontend/src/pages/Login.jsx` | đăng nhập bằng username hoặc email; tạo tài khoản; đổi chế độ form | `POST /auth/login`, `POST /auth/register` |
| Khung ứng dụng | `frontend/src/App.jsx` | kiểm tra phiên khi mở, đăng xuất, chuyển 5 tab | `GET /auth/me`, `POST /auth/logout` |
| Lịch trình | `Events.jsx` | thêm sự kiện (tiêu đề, mô tả, địa điểm, thời gian, tag, ưu tiên, số phút nhắc); xem danh sách; xem nguồn `mongodb`/`redis-cache`; đánh dấu hoàn thành; xoá | `GET/POST /events`, `PATCH /events/:id/complete`, `DELETE /events/:id` |
| Ghi chú | `Notes.jsx` | thêm ghi chú (tiêu đề, nội dung, tag); xem danh sách | `GET/POST /notes` |
| Gợi ý | `Suggestions.jsx` | thêm tag quan tâm; xem gợi ý sự kiện; xem người dùng tương tự | `GET /graph/suggest-events`, `GET /graph/similar-users`, `POST /graph/interest` |
| Lịch sử | `Logs.jsx` | xem 15 hoạt động mới nhất; xem bảng đếm theo ngày | `GET /logs/history`, `GET /logs/daily-stats` |
| Xếp hạng | `Leaderboard.jsx` | xem top 10, điểm của mình, hạng | `GET /leaderboard`, `GET /leaderboard/me` |

Không có màn hình: quản trị người dùng/phân quyền, sửa sự kiện, chi tiết sự kiện, sửa/xoá ghi chú, OTP, thống kê sự kiện, sự kiện liên quan, theo dõi, tìm đường kết nối, backup/restore, import/export.

## 7. Kiến trúc thực tế

```
React/Vite (5173) --/api--> Express (3001)
                              |-- MongoDB   : dữ liệu chính (users, events, notes)
                              |-- Redis     : phiên, OTP, cache sự kiện, hàng đợi nhắc, điểm
                              |-- Cassandra : log hoạt động, log đăng nhập, đếm ngày
                              |-- Neo4j     : quan hệ user-event-tag, gợi ý
                              `-- cron mỗi phút: quét nhắc nhở trong Redis
```

| Thành phần | Thực tế trong code |
|---|---|
| Tầng giao diện | `frontend/src` (React); gọi API qua `frontend/src/services/api.js`; Vite proxy `/api` → `http://localhost:3001` (`frontend/vite.config.js:10-13`) |
| Tầng HTTP | Express, khai báo route ở `backend/src/server.js:27-32` |
| Tầng nghiệp vụ | Nằm **trong route**, không có service riêng cho Mongo; service chỉ có Redis, Cassandra, graph, reminder |
| Tầng dữ liệu | Mongoose model (`backend/src/models`); driver thuần cho Cassandra/Neo4j; ioredis cho Redis |
| Kết nối | `backend/src/config/*.js`; lúc khởi động thử cả 4, in `[BOOTSTRAP] Database status` (`server.js:45-83`) |
| Xác thực | JWT ký bằng `JWT_SECRET`; nhưng nguồn kiểm tra phiên là Redis (`authRoutes.js:57-58`, `middleware/auth.js:12`) |
| Cache | Chỉ danh sách sự kiện: đọc cache trước, ghi cache 120 giây, xoá cache khi tạo/sửa/hoàn thành/xoá (`eventRoutes.js:58-65,108,148,186,200`) |
| Cron | `node-cron` mỗi phút (`jobs/reminderJob.js:4-17`); lấy lock Redis, quét `ZRANGEBYSCORE`, ghi log Cassandra, xoá khỏi zset (`reminderService.js:32-68`) |
| Gửi nhắc nhở thật | **Không có**. Code chỉ `console.log` và ghi Cassandra; có TODO tích hợp email/push/sms (`reminderService.js:50-54`) |
| Realtime | **Không có** WebSocket/SSE/Socket.IO (tìm cả repo: 0 kết quả) |
| Đồng bộ chéo CSDL | Ghi Mongo trước, sau đó gọi Neo4j/Cassandra; lỗi Neo4j bị bắt và chỉ cảnh báo (`eventRoutes.js:152-163,205-209`), log Cassandra là best-effort (`cassandraService.js:20-62`) |
| Hàng đợi/outbox | Không có; ghi trực tiếp, không có cơ chế bù khi một CSDL lỗi |

## 8. Bảng Access Pattern (AP)

Quy ước cột:
- **Tần suất**: theo thao tác thật trong UI/cron, không phải số đo.
- **Độ trễ mục tiêu**: **chưa xác định** — code và tài liệu hiện có không đặt NFR về độ trễ.
- **Nhất quán**: ghi đúng cấu hình đang có; "một nút" nghĩa là chưa có replica set/cụm.

| Mã | Mẫu truy cập | Đọc/Ghi | Tham số | Tần suất | Độ trễ mục tiêu | Nhất quán |
|---|---|---|---|---|---|---|
| AP-01 | Đọc danh sách sự kiện qua cache | Đọc | `userId`, `sort` | mỗi lần mở tab Lịch trình | chưa xác định | Redis một nút; cache có thể cũ tối đa 120 giây |
| AP-02 | Lọc/tìm sự kiện theo khoảng thời gian, trạng thái, tag, full-text | Đọc | `userId`, `from`, `to`, `status`, `tag`, `q`, `sort` | khi người dùng lọc/tìm | chưa xác định | Mongo một nút, không đặt read concern |
| AP-03 | Đếm sự kiện theo trạng thái và ưu tiên | Đọc | `userId` | khi gọi API thống kê | chưa xác định | Mongo một nút |
| AP-04 | Đọc một sự kiện theo id | Đọc | `userId`, `eventId` | khi mở chi tiết | chưa xác định | Mongo một nút |
| AP-05 | Tạo sự kiện + nhắc nhở + tag | Ghi | `userId`, body sự kiện | khi bấm "Thêm sự kiện" | chưa xác định | Mongo ghi trước; Redis/Neo4j/Cassandra ghi sau, không giao dịch chung |
| AP-06 | Sửa sự kiện, thay nhắc nhở và tag | Ghi | `userId`, `eventId`, body | khi gọi PUT | chưa xác định | như AP-05 |
| AP-07 | Hoàn thành sự kiện + cộng điểm | Ghi | `userId`, `eventId` | khi bấm "Hoàn thành" | chưa xác định | Mongo `findOneAndUpdate`; Redis `ZINCRBY` sau đó |
| AP-08 | Xoá sự kiện + huỷ nhắc + xoá node | Ghi | `userId`, `eventId` | khi bấm "Xoá" | chưa xác định | như AP-05 |
| AP-09 | Danh sách/lọc ghi chú | Đọc | `userId`, `tag`, `eventId`, `q` | mỗi lần mở tab Ghi chú | chưa xác định | Mongo một nút |
| AP-10 | Tạo ghi chú | Ghi | `userId`, body ghi chú | khi lưu ghi chú | chưa xác định | Mongo ghi trước, Cassandra log best-effort |
| AP-11 | Sửa/xoá ghi chú | Ghi | `userId`, `noteId`, body | khi gọi PUT/DELETE | chưa xác định | Mongo một nút |
| AP-12 | Đăng ký tài khoản | Ghi | `username`, `email`, `password`, `fullName` | khi đăng ký | chưa xác định | Mongo unique index; Neo4j/Cassandra ghi sau |
| AP-13 | Đăng nhập + tạo phiên | Đọc/Ghi | `username|email`, `password`, IP, thiết bị | mỗi lần đăng nhập | chưa xác định | Mongo đọc; Redis ghi phiên; Cassandra log |
| AP-14 | Sinh/kiểm tra OTP | Đọc/Ghi | `email`, `code` | khi gọi OTP | chưa xác định | Redis một nút |
| AP-15 | Lịch sử hoạt động theo tháng | Đọc | `userId`, `month`, `limit` | mỗi lần mở tab Lịch sử | chưa xác định | Cassandra, không đặt consistency |
| AP-16 | Lịch sử theo loại hành động | Đọc | `userId`, `month`, `action`, `limit` | khi lọc hành động | chưa xác định | Cassandra, không đặt consistency |
| AP-17 | Đếm hoạt động theo ngày trong tháng | Đọc | `userId`, `month` | mỗi lần mở tab Lịch sử | chưa xác định | Cassandra counter, không đặt consistency |
| AP-18 | Đọc bảng xếp hạng + tên hiển thị | Đọc | `top`, `userId` | mỗi lần mở tab Xếp hạng | chưa xác định | Redis một nút; Mongo/Neo4j chỉ để lấy tên |
| AP-19 | Gợi ý sự kiện theo sở thích | Đọc | `userId`, `limit` | mỗi lần mở tab Gợi ý | chưa xác định | Neo4j một nút |
| AP-20 | Người dùng có cùng sở thích | Đọc | `userId`, `limit` | mỗi lần mở tab Gợi ý | chưa xác định | Neo4j một nút |
| AP-21 | Sự kiện chia sẻ tag | Đọc | `eventId`, `limit` | khi gọi API | chưa xác định | Neo4j một nút |
| AP-22 | Đường kết nối ngắn nhất giữa 2 user | Đọc | `userA`, `userB` | khi gọi API | chưa xác định | Neo4j một nút |
| AP-23 | Quét nhắc nhở đến hạn | Đọc/Ghi | `now` (epoch ms) | mỗi phút (cron) | chưa xác định | Redis lock `SET NX`; log Cassandra best-effort |

Không tạo AP cho `cache:user:{id}` vì runtime không đọc/ghi key này; chỉ seed.

## 9. Ma trận FR → AP → CSDL/cấu trúc

| Mã FR | Yêu cầu chức năng | AP | CSDL / cấu trúc |
|---|---|---|---|
| FR-01 | Đăng ký tài khoản | AP-12 | Mongo `users` (unique `username`, `email`); Neo4j `User`; Cassandra `activity_logs` |
| FR-02 | Đăng nhập, duy trì phiên, đăng xuất | AP-13 | Mongo `users`; Redis `session:{token}`; Cassandra `login_logs`; Neo4j `User` |
| FR-03 | Sinh và kiểm tra OTP | AP-14 | Redis `otp:{email}` TTL 300 giây |
| FR-04 | Xem, lọc, tìm kiếm sự kiện | AP-01, AP-02 | Mongo `events` + index `userId_1_startAt_1`, text index; Redis `cache:events:{userId}` |
| FR-05 | Xem chi tiết sự kiện | AP-04 | Mongo `events` theo `_id` + `userId` |
| FR-06 | Tạo sự kiện kèm nhắc nhở và tag | AP-05, AP-23 | Mongo `events` (nhúng `reminders`, `tags`); Redis `reminders:due`, `reminder:payload:{id}`; Neo4j `Event`/`Tag`; Cassandra log |
| FR-07 | Sửa sự kiện, đổi nhắc nhở/tag | AP-06 | Mongo `events`; Redis zset + payload; Neo4j `TAGGED_WITH`; Cassandra log |
| FR-08 | Đánh dấu hoàn thành và cộng điểm | AP-07, AP-18 | Mongo `events.status`; Redis `leaderboard:productivity`; Cassandra log |
| FR-09 | Xoá sự kiện | AP-08 | Mongo `events`; Redis cache + zset; Neo4j `DETACH DELETE`; Cassandra log |
| FR-10 | Tạo, xem, sửa, xoá ghi chú | AP-09, AP-10, AP-11 | Mongo `notes` (tham chiếu `eventId`); Cassandra log khi tạo |
| FR-11 | Thống kê sự kiện theo trạng thái/ưu tiên | AP-03 | Mongo `events` aggregate `$group` |
| FR-12 | Xem lịch sử hoạt động và đếm theo ngày | AP-15, AP-16, AP-17 | Cassandra `activity_logs`, `activity_by_action`, `daily_activity_stats` |
| FR-13 | Xem bảng xếp hạng năng suất | AP-18 | Redis `leaderboard:productivity`; Mongo `users`; Neo4j `User` dự phòng |
| FR-14 | Gợi ý sự kiện, người tương tự, sự kiện liên quan, đường kết nối | AP-19, AP-20, AP-21, AP-22 | Neo4j `INTERESTED_IN`, `TAGGED_WITH`, `CREATED`, `FOLLOWS` |
| FR-15 | Nhắc nhở khi đến hạn | AP-23 | Redis `reminders:due` + payload; Cassandra `activity_logs` (action `reminder_sent`) |

Ghi chú FR-15: code **chưa gửi** thông báo ra ngoài. Chỉ ghi log server và Cassandra; TODO gửi email/push/sms nằm ở `backend/src/services/reminderService.js:50-54`.

## 10. Ma trận AP → thiết kế

| AP | CSDL | Cấu trúc đáp ứng | Câu lệnh / truy vấn thật | Dòng |
|---|---|---|---|---|
| AP-01 | Redis + Mongo | `cache:events:{userId}` TTL 120 giây → `events` + index `userId_1_startAt_1` | `GET cache:events:{id}`; nếu trống: `Event.find({userId}).sort({startAt:1}).limit(200).lean()`; `SET … EX 120` | `eventRoutes.js:59-65`; `redisService.js:40-49` |
| AP-02 | Mongo | `events`; index `userId_1_startAt_1`, `tags_1`, text index | `Event.find({userId, startAt:{$gte,$lte}, status, tags, $text:{ $search }})` | `eventRoutes.js:47-64` |
| AP-03 | Mongo | `events` aggregate | `Event.aggregate([{$match:{userId}},{$group:{_id:'$status',count:{$sum:1}}}])` và pipeline tương tự cho `priority` | `eventRoutes.js:77-88` |
| AP-04 | Mongo | `events` theo `_id` + `userId` | `Event.findOne({_id, userId})` | `eventRoutes.js:93` |
| AP-05 | Mongo + Redis + Neo4j + Cassandra | `events` (nhúng reminders/tags); `reminders:due`; `Event`/`Tag`; `activity_logs` | `Event.create(...)`; `ZADD reminders:due runAt reminderId` + `SET reminder:payload:{id} EX 7d`; `MERGE (e:Event)` + `MERGE (u)-[:CREATED]->(e)` + `MERGE (e)-[:TAGGED_WITH]->(t)`; `INSERT INTO activity_logs` | `eventRoutes.js:107-123`; `reminderService.js:6-23`; `graphService.js:46-56`; `cassandraService.js:30-60` |
| AP-06 | Mongo + Redis + Neo4j + Cassandra | như AP-05, thêm xoá nhắc cũ | `findOne` bản cũ; `findByIdAndUpdate`; `ZREM` nhắc cũ + `ZADD` nhắc mới; `replaceEventTags`; `INSERT` log | `eventRoutes.js:133-165`; `reminderService.js:25-28`; `graphService.js:72-80` |
| AP-07 | Mongo + Redis + Cassandra | `events.status`; `leaderboard:productivity` | `findOneAndUpdate({_id,userId,status:{$ne:'done'}},{$set:{status:'done'}})`; `ZINCRBY leaderboard:productivity points userId`; `INSERT` log | `eventRoutes.js:176-189`; `redisService.js:82-84` |
| AP-08 | Mongo + Redis + Neo4j + Cassandra | `events`; cache + zset; node Event; log | `findOneAndDelete`; `DEL cache:events:{id}`; `ZREM`; `DETACH DELETE e`; `INSERT` log | `eventRoutes.js:198-210`; `graphService.js:65-66` |
| AP-09 | Mongo | `notes`; index `userId_1`, `tags_1`, `eventId_1`, text | `Note.find({userId, tags, eventId, $text}).sort({pinned:-1, createdAt:-1}).limit(200)` | `noteRoutes.js:31-36` |
| AP-10 | Mongo + Cassandra | `notes`; `activity_logs` | `Note.create(...)`; `INSERT INTO activity_logs` | `noteRoutes.js:45-46` |
| AP-11 | Mongo | `notes` theo `_id` + `userId` | `Note.findOneAndUpdate(...)` / `findOneAndDelete(...)` | `noteRoutes.js:55-69` |
| AP-12 | Mongo + Neo4j + Cassandra | `users` unique; `User`; log | `findOne({$or:[{username},{email}]})`; `User.create`; `MERGE (u:User {id})`; `INSERT` log | `authRoutes.js:19-29` |
| AP-13 | Mongo + Redis + Neo4j + Cassandra | `users`; `session:{token}`; `login_logs`; log | `findOne({$or:[{username},{email}]})`; `SET session:{token} userId EX 86400`; `INSERT INTO login_logs`; `MERGE (u:User)` | `authRoutes.js:42-65`; `redisService.js:17-19`; `cassandraService.js:73-79` |
| AP-14 | Redis | `otp:{email}` | `SET otp:{email} code EX 300`; `GET`; `DEL` | `redisService.js:28-37`; `authRoutes.js:97,108,111` |
| AP-15 | Cassandra | `activity_logs` partition `(user_id, year_month)` | `SELECT … WHERE user_id=? AND year_month=? LIMIT ?` | `cassandraService.js:95-101` |
| AP-16 | Cassandra | `activity_by_action` partition `(user_id, action)` | `SELECT … WHERE user_id=? AND action=? AND year_month=? LIMIT ?` | `cassandraService.js:105-112` |
| AP-17 | Cassandra | `daily_activity_stats` partition `user_id`, clustering `day` | `SELECT day, action, total … WHERE user_id=? AND day>=? AND day<=?` | `cassandraService.js:125-136` |
| AP-18 | Redis + Mongo + Neo4j | zset `leaderboard:productivity`; `users`; `User` | `ZREVRANGE leaderboard:productivity 0 top-1 WITHSCORES`; `User.find({_id:{$in:ids}})`; dự phòng `MATCH (u:User) WHERE u.id IN $ids` | `redisService.js:86-92`; `leaderboardRoutes.js:18-20,54`; `graphService.js:159-166` |
| AP-19 | Neo4j | `INTERESTED_IN`, `TAGGED_WITH`, `CREATED` | `MATCH (u:User {id})-[…]->(t:Tag)<-[:TAGGED_WITH]-(e:Event) WHERE NOT (u)-[:CREATED]->(e) … LIMIT` | `graphService.js:123-131` |
| AP-20 | Neo4j | `INTERESTED_IN` 2 chiều | `MATCH (u)-[:INTERESTED_IN]->(t)<-[:INTERESTED_IN]-(other) … LIMIT` | `graphService.js:135-143` |
| AP-21 | Neo4j | `TAGGED_WITH` 2 chiều | `MATCH (e)-[:TAGGED_WITH]->(t)<-[:TAGGED_WITH]-(other) … LIMIT` | `graphService.js:147-155` |
| AP-22 | Neo4j | `FOLLOWS`, `shortestPath` | `MATCH path = shortestPath((a)-[:FOLLOWS*..3]-(b)) RETURN …` | `graphService.js:169-175` |
| AP-23 | Redis + Cassandra | `reminders:due`, `reminder:payload:{id}`, `lock:job:reminder-job`, `activity_logs` | `SET lock NX EX 25`; `ZRANGEBYSCORE reminders:due 0 now`; `GET reminder:payload:{id}`; `ZREM`; `INSERT` log | `reminderService.js:32-68`; `redisService.js:95-97` |

## 11. Chỗ chưa xác định hoặc thiếu trong code

| Nội dung | Trạng thái |
|---|---|
| Độ trễ mục tiêu (p50/p95/p99) cho mọi AP | **chưa xác định** — không có NFR, không có benchmark |
| Consistency level Cassandra | **chưa xác định** — không đặt trong code |
| Write concern / read preference MongoDB | **chưa xác định** — dùng mặc định driver, một nút |
| TTL 90 ngày cho log Cassandra | **không có** — plan nói có, schema không có |
| Gửi nhắc nhở thật (email/push/sms) | **không có** — chỉ log |
| Realtime | **không có** |
| Backup/restore, import/export | **không có** |
| Phân quyền/role | **không có** — một vai trò |
| Màn hình cho 9 API (mục 5) | **không có** |
| `cache:user:{id}` | chỉ seed, runtime không dùng |
| Đồng bộ chéo CSDL khi một CSDL lỗi | chỉ try/catch và cảnh báo, không retry/outbox |
