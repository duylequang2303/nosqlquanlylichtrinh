# CHƯƠNG 6. KẾT NỐI ỨNG DỤNG VÀ DEMO HỆ THỐNG

Chương này ghi lại việc chạy thật backend Java, frontend React và bốn CSDL NoSQL trong repo. Mọi mã trả về và thời gian đều lấy từ lần chạy ngày 11/12/2026. Output đầy đủ nằm trong `docs/chuong-6-output.txt`.

## 6.1. Kiến trúc triển khai thực tế

### 6.1.1. Sơ đồ triển khai

```mermaid
flowchart LR
    B["Trình duyệt<br/>http://127.0.0.1:5173"]
    subgraph FE["Frontend React 18 + Vite 5"]
        V["Vite dev server<br/>cổng 5173"]
        P["Proxy /api"]
        V --> P
    end
    subgraph BE["Backend Spring Boot 3.3.5"]
        S["Tomcat<br/>cổng 3001"]
        W["WebSocket /ws"]
    end
    subgraph DB["Docker Compose"]
        M[("MongoDB 7.0.48<br/>27017")]
        R[("Redis 7.4.12<br/>6379")]
        C[("Cassandra 4.1.12<br/>9042")]
        N[("Neo4j 5.26.32<br/>7474, 7687")]
    end
    B -->|"HTTP"| V
    P -->|"http://localhost:3001"| S
    B -.->|"WebSocket"| W
    S --> M
    S --> R
    S --> C
    S --> N
```

**Sơ đồ 6.1. Kiến trúc triển khai thực tế**

### 6.1.2. Lệnh khởi động đã dùng

```bash
# 1. Bốn CSDL
docker compose up -d

# 2. Build backend
cd backend-java
mvn -q -DskipTests package

# 3. Chạy backend
SERVER_PORT=3001 java -jar target/nosql-schedule-0.0.1-SNAPSHOT.jar

# 4. Chạy frontend
cd ../frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Kết quả thật:

| Bước | Kết quả |
|---|---|
| `mvn -q -DskipTests package` | `BUILD=0` |
| Backend khởi động | `Started NosqlScheduleApplication in 10.875 seconds` |
| Tomcat | `Tomcat started on port 3001 (http)` |
| Bootstrap 4 CSDL | `{mongo=ok (5 users), redis=ok, cassandra=ok, neo4j=ok}` |
| `GET /api/health` | HTTP 200, `{"status":"ok","service":"schedule-reminder-backend","time":"2026-12-11T06:17:28Z"}` |
| Vite | `VITE v5.4.21 ready in 315 ms`, `http://127.0.0.1:5173/` |
| `GET /` qua Vite | HTTP 200, tiêu đề `Quản lý lịch trình & nhắc nhở` |
| `GET /api/health` qua Vite proxy | HTTP 200, cùng JSON health |
| `POST /api/auth/login` qua Vite proxy | HTTP 200, trả `token` |

Lệnh kiểm tra:

```bash
curl http://127.0.0.1:3001/api/health
curl http://127.0.0.1:5173/api/health
curl -X POST http://127.0.0.1:5173/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"an","password":"password123"}'
```

Frontend đã chạy được với backend Java trong lần kiểm tra này. Vite proxy chuyển `/api` sang cổng 3001. Đăng nhập qua proxy trả token thật.

## 6.2. Kết nối bốn CSDL

### 6.2.1. MongoDB

- Thư viện: `spring-boot-starter-data-mongodb`, dùng Spring Data MongoDB.
- Cấu hình trong `application.yml`:

```yaml
spring:
  data:
    mongodb:
      uri: ${MONGO_URI:mongodb://localhost:27017/schedule_reminder}
      auto-index-creation: false
```

- `.env.example`: `MONGO_URI=mongodb://localhost:27017/schedule_reminder`.
- Index: không tạo khi khởi động. `auto-index-creation: false`. 12 index nghiệp vụ được tạo bằng `scripts/mongo-indexes.js`.
- TTL: không dùng TTL index cho dữ liệu nghiệp vụ.
- Xử lý lỗi: `StartupRunner` đếm user và ghi `mongo=ok` hoặc `mongo=fail`. Lỗi truy vấn Mongo ném ra `GlobalExceptionHandler`, trả HTTP 500 JSON `{error}`.

### 6.2.2. Redis

- Thư viện: `spring-boot-starter-data-redis`, dùng Lettuce (mặc định của Spring Boot). Không dùng Jedis.
- Cấu hình:

```yaml
spring:
  data:
    redis:
      host: ${REDIS_HOST:localhost}
      port: ${REDIS_PORT:6379}
```

- `.env.example`: `REDIS_HOST=localhost`, `REDIS_PORT=6379`. Redis không có mật khẩu.
- TTL: đặt khi ghi từng key trong `RedisService`. Session 86.400 giây, OTP 300 giây, cache sự kiện 120 giây, payload nhắc nhở 7 ngày, khoá cron 25 giây. Không có TTL khởi động.
- Xử lý lỗi: `cacheEvents`, `scheduleReminder` bắt lỗi và bỏ qua. `JwtAuthFilter` đọc `session:{token}`; nếu Redis lỗi, filter xoá ngữ cảnh và request bị coi là chưa đăng nhập, trả 401. `StartupRunner` ghi `redis=ok` hoặc `redis=fail`.

### 6.2.3. Cassandra

- Thư viện: `spring-boot-starter-data-cassandra`, dùng DataStax Java driver 4.x.
- Cấu hình:

```yaml
spring:
  cassandra:
    contact-points: ${CASSANDRA_CONTACT_POINTS:127.0.0.1}
    port: ${CASSANDRA_PORT:9042}
    local-datacenter: ${CASSANDRA_DATACENTER:datacenter1}
    keyspace-name: ${CASSANDRA_KEYSPACE:schedule_reminder}
    schema-action: none
    request:
      consistency: LOCAL_QUORUM
```

- `.env.example`: `CASSANDRA_CONTACT_POINTS=127.0.0.1`, `CASSANDRA_PORT=9042`, `CASSANDRA_DATACENTER=datacenter1`, `CASSANDRA_KEYSPACE=schedule_reminder`.
- Index/TTL: không tạo khi khởi động. `schema-action: none`. TTL 7.776.000 giây áp bằng `scripts/cassandra-ttl.cql`. `CassandraService` đặt `LOCAL_QUORUM` trên từng `BoundStatement`.
- Xử lý lỗi: ghi log hoạt động và log đăng nhập được bọc `try/catch`, chỉ ghi cảnh báo. Lỗi đọc lịch sử ném ra ngoài và trả HTTP 500. `StartupRunner` ghi `cassandra=ok` hoặc `cassandra=fail`.

### 6.2.4. Neo4j

- Thư viện: `spring-boot-starter-data-neo4j`, dùng Neo4j Java driver qua `Neo4jClient`.
- Cấu hình:

```yaml
spring:
  neo4j:
    uri: ${NEO4J_URI:bolt://localhost:7687}
    authentication:
      username: ${NEO4J_USER:neo4j}
      password: ${NEO4J_PASSWORD:password123}
```

- `.env.example`: `NEO4J_URI=bolt://localhost:7687`, `NEO4J_USER=neo4j`, `NEO4J_PASSWORD=password123`.
- Index/ràng buộc: tạo khi khởi động. `StartupRunner` gọi `graphService.ensureConstraints()` để tạo `user_id_unique`, `event_id_unique`, `tag_name_unique` và index `user_username`.
- Xử lý lỗi: `EventService.syncGraph` bọc `try/catch`, ghi cảnh báo, không làm hỏng sự kiện trong Mongo. Lỗi truy vấn gợi ý trả HTTP 500. `StartupRunner` ghi `neo4j=ok` hoặc `neo4j=fail`.

### 6.2.5. Tổng hợp tạo index và TTL

**Bảng 6.1. Index và TTL theo CSDL**

| CSDL | Tạo khi khởi động | Công cụ | Ghi chú |
|---|---|---|---|
| MongoDB | Không | `scripts/mongo-indexes.js` | 15 index, gồm 3 `_id_` |
| Redis | Không | `RedisService` | TTL đặt khi ghi từng key |
| Cassandra | Không | `scripts/cassandra-ttl.cql` | TTL 90 ngày cho 3 bảng log |
| Neo4j | Có | `StartupRunner` + `GraphService.ensureConstraints` | 3 ràng buộc unique, 1 index |

Lưu ý cấu hình: `application.yml` đọc cổng từ `SERVER_PORT`, nhưng `.env.example` ghi `PORT=3001`. Khi chạy phải đặt `SERVER_PORT=3001`, không dùng `PORT`.

## 6.3. Bốn nhóm chức năng theo tiêu chí 9

### 6.3.1. Nhóm 1 — Đăng nhập, đăng ký, phân quyền

- Màn hình: Đăng nhập / Đăng ký (`Login.jsx`), khung ứng dụng (`App.jsx`).
- API: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `POST /api/auth/otp/request`, `POST /api/auth/otp/verify`.
- CSDL: MongoDB `users`; Redis `session:{token}`, `otp:{email}`; Neo4j node `User`; Cassandra `login_logs`, `activity_logs`.
- Phân quyền: role `USER` và `ADMIN`. `/api/admin/**` chỉ `ADMIN`. JWT ký HS256, hạn 86.400 giây. Mỗi request kiểm tra thêm phiên Redis.
- Minh chứng đã chạy:
  - Đăng nhập `an/password123` qua Vite proxy: HTTP 200, có `token`.
  - Gọi `/api/events` không token: HTTP 401.
  - Gọi `POST /api/admin/backup/mongo` bằng token `USER`: HTTP 403.
  - Đăng ký: có API và form; lượt này không tạo tài khoản mới để tránh thêm dữ liệu.

### 6.3.2. Nhóm 2 — Quản lý sự kiện và ghi chú

- Màn hình: Lịch trình (`Events.jsx`), Ghi chú (`Notes.jsx`).
- API: 7 API sự kiện (`GET`, `GET /stats`, `GET /{id}`, `POST`, `PUT /{id}`, `PATCH /{id}/complete`, `DELETE /{id}`) và 4 API ghi chú (`GET`, `POST`, `PUT /{id}`, `DELETE /{id}`).
- CSDL: MongoDB `events`, `notes`; Redis cache và bảng điểm; Neo4j `Event`, `Tag`; Cassandra log.
- CRUD sự kiện: backend có đủ tạo, đọc, sửa, xoá. Frontend chỉ gọi tạo, danh sách, hoàn thành, xoá. Không có màn hình sửa hoặc chi tiết sự kiện.
- CRUD ghi chú: backend có đủ tạo, đọc, sửa, xoá. Frontend chỉ gọi tạo và danh sách. Không có màn hình sửa hoặc xoá ghi chú.
- Danh mục: code chỉ có trường `categoryId` trong `events`, không có collection `categories`, không có API danh mục, không có màn hình danh mục. Vì vậy nhóm này chưa có chức năng danh mục.
- Chống cộng điểm trùng: `EventService.complete` dùng `findAndModify` với điều kiện `_id`, `userId`, `status != done`. Lần hai trả `points=0`, `alreadyDone=true`. Lượt này không tạo sự kiện mới để thử vì sẽ làm tăng điểm thật.
- Minh chứng đã chạy: `GET /api/events` trả 3 sự kiện của `an`, `source=mongodb`; `GET /api/notes` trả 1 ghi chú; `GET /api/events/stats` trả `pending=3`, `low=1`, `high=2`.

### 6.3.3. Nhóm 3 — Xem lịch và nhắc việc

- Màn hình: tab Lịch trình (`Events.jsx`), tab Lịch sử (`Logs.jsx`).
- API: `GET /api/events`, `GET /api/logs/history`, `GET /api/logs/daily-stats`, WebSocket `/ws`.
- CSDL: MongoDB `events`; Redis `cache:events:{userId}`, `reminders:due`, `reminder:payload:{id}`; Cassandra `activity_logs`, `daily_activity_stats`; Neo4j không tham gia.
- Lịch tháng/tuần: **không có trong code**. Frontend chỉ hiển thị danh sách sự kiện dạng thẻ, không có lưới lịch tháng hoặc tuần.
- Cache Redis: lần đọc đầu trả `source=mongodb`; lần hai trả `source=redis-cache`; TTL đo được 120 giây. Đã xoá key cache của `an` rồi gọi lại để kiểm tra.
- Log truy cập Cassandra: `GET /api/logs/history` trả bản ghi `login` mới nhất; `GET /api/logs/daily-stats` trả các ngày 02/12, 03/12, 11/12.
- WebSocket: bắt tay `GET /ws` với header Upgrade trả `HTTP/1.1 101`. Backend gửi 5 loại thông điệp: `event_created`, `event_updated`, `event_status_changed`, `event_deleted`, `reminder_due`.
- Nhắc việc: cron chạy mỗi 60 giây, lấy khoá Redis, quét `reminders:due`, ghi Cassandra và gửi WebSocket. Không gửi email, push hay SMS.

### 6.3.4. Nhóm 4 — Gợi ý và tìm kiếm

- Màn hình: Gợi ý (`Suggestions.jsx`), Lịch sử (`Logs.jsx`), Xếp hạng (`Leaderboard.jsx`).
- API: `GET /api/graph/suggest-events`, `GET /api/graph/similar-users`, `GET /api/graph/related-events/{eventId}`, `POST /api/graph/interest`, `POST /api/graph/follow/{userId}`, `GET /api/graph/connection/{userId}`, `GET /api/events?q=`, `GET /api/events/stats`.
- CSDL: Neo4j cho gợi ý và quan hệ; MongoDB cho tìm kiếm full-text và thống kê; Redis cho bảng xếp hạng; Cassandra cho thống kê hoạt động.
- Minh chứng đã chạy:
  - `GET /api/graph/suggest-events?limit=3` trả 3 sự kiện: "Ôn tập nhóm NoSQL", "Chuẩn bị bài thuyết trình", "Họp câu lạc bộ học tập".
  - `GET /api/graph/similar-users?limit=3` trả `chi` và `binh`, cùng tag `hoc-tap`.
  - `GET /api/events?q=NoSQL` trả sự kiện "Họp nhóm đồ án NoSQL".
  - `GET /api/events/stats` trả thống kê theo trạng thái và ưu tiên.
  - `GET /api/leaderboard` trả 3 người: chi 140, an 120, binh 95.
- Thống kê sự kiện: có API `/api/events/stats` nhưng không có màn hình riêng. Tab Lịch sử chỉ hiển thị thống kê hoạt động theo ngày.

## 6.4. Kỹ thuật nâng cao đã dùng

**Bảng 6.2. Kỹ thuật nâng cao và vị trí trong mã**

| Kỹ thuật | Tệp Java | Tác dụng |
|---|---|---|
| Cache-aside với Redis, TTL 120 giây | `EventService.list`, `RedisService.cacheEvents`, `invalidateEvents` | Giảm đọc Mongo cho danh sách không lọc; xoá cache khi tạo, sửa, hoàn thành, xoá |
| TTL 90 ngày trên Cassandra | `scripts/cassandra-ttl.cql`, `CassandraService` | Tự xoá log cũ, giữ dung lượng ổn định |
| Ghi song song bốn CSDL | `EventService.create/update/delete`, `AuthService` | Mongo ghi trước; Redis, Neo4j, Cassandra ghi sau |
| Chịu lỗi khi một CSDL phụ lỗi | `EventService.syncGraph`, `CassandraService.logActivity` | Lỗi Neo4j hoặc Cassandra chỉ ghi cảnh báo, không làm hỏng sự kiện |
| WebSocket realtime | `NotificationWebSocketHandler`, `WebSocketConfig`, `ReminderService` | Đẩy sự kiện mới, trạng thái, nhắc nhở tới client đang mở |
| Index có chọn lọc | `scripts/mongo-indexes.js`, `EventService.list` | Index `userId_1_startAt_1`, `tags_1`, text index cho truy vấn chính |
| Idempotent khi cộng điểm | `EventService.complete` | `findAndModify` chỉ cập nhật khi `status != done`; lần hai không cộng điểm |
| Phân quyền bằng JWT filter | `JwtService`, `JwtAuthFilter`, `SecurityConfig` | Kiểm tra chữ ký, role và phiên Redis trước khi vào controller |

Ghi chú về transaction: hệ thống **không dùng transaction phân tán** giữa bốn CSDL. Cộng điểm là thao tác một tài liệu Mongo nguyên tử, sau đó `ZINCRBY` trên Redis. Nếu Redis lỗi sau khi Mongo đã đổi trạng thái, điểm có thể chưa cộng. Đây là điểm không nhất quán đã biết.

## 6.5. Bảng 29 API

**Bảng 6.3. Danh sách 29 API**

| Mã | Phương thức | Đường dẫn | Quyền | CSDL liên quan | Màn hình dùng |
|---|---|---|---|---|---|
| API-01 | GET | `/api/health` | Công khai | Không | Không có |
| API-02 | POST | `/api/auth/register` | Công khai | Mongo, Neo4j, Cassandra | Đăng nhập |
| API-03 | POST | `/api/auth/login` | Công khai | Mongo, Redis, Neo4j, Cassandra | Đăng nhập |
| API-04 | POST | `/api/auth/logout` | Đã đăng nhập | Redis, Cassandra | Khung ứng dụng |
| API-05 | GET | `/api/auth/me` | Đã đăng nhập | Mongo | Khung ứng dụng |
| API-06 | POST | `/api/auth/otp/request` | Công khai | Redis | Không có |
| API-07 | POST | `/api/auth/otp/verify` | Công khai | Redis | Không có |
| API-08 | GET | `/api/events` | Đã đăng nhập | Redis, Mongo | Lịch trình |
| API-09 | GET | `/api/events/stats` | Đã đăng nhập | Mongo | Không có |
| API-10 | GET | `/api/events/{id}` | Đã đăng nhập | Mongo | Không có |
| API-11 | POST | `/api/events` | Đã đăng nhập | Mongo, Redis, Neo4j, Cassandra | Lịch trình |
| API-12 | PUT | `/api/events/{id}` | Đã đăng nhập | Mongo, Redis, Neo4j, Cassandra | Không có |
| API-13 | PATCH | `/api/events/{id}/complete` | Đã đăng nhập | Mongo, Redis, Cassandra | Lịch trình |
| API-14 | DELETE | `/api/events/{id}` | Đã đăng nhập | Mongo, Redis, Neo4j, Cassandra | Lịch trình |
| API-15 | GET | `/api/notes` | Đã đăng nhập | Mongo | Ghi chú |
| API-16 | POST | `/api/notes` | Đã đăng nhập | Mongo, Cassandra | Ghi chú |
| API-17 | PUT | `/api/notes/{id}` | Đã đăng nhập | Mongo | Không có |
| API-18 | DELETE | `/api/notes/{id}` | Đã đăng nhập | Mongo | Không có |
| API-19 | GET | `/api/graph/suggest-events` | Đã đăng nhập | Neo4j | Gợi ý |
| API-20 | GET | `/api/graph/similar-users` | Đã đăng nhập | Neo4j | Gợi ý |
| API-21 | GET | `/api/graph/related-events/{eventId}` | Đã đăng nhập | Neo4j | Không có |
| API-22 | POST | `/api/graph/interest` | Đã đăng nhập | Neo4j | Gợi ý |
| API-23 | POST | `/api/graph/follow/{userId}` | Đã đăng nhập | Neo4j | Không có |
| API-24 | GET | `/api/graph/connection/{userId}` | Đã đăng nhập | Neo4j | Không có |
| API-25 | GET | `/api/logs/history` | Đã đăng nhập | Cassandra | Lịch sử |
| API-26 | GET | `/api/logs/history/{action}` | Đã đăng nhập | Cassandra | Không có |
| API-27 | GET | `/api/logs/daily-stats` | Đã đăng nhập | Cassandra | Lịch sử |
| API-28 | GET | `/api/leaderboard` | Công khai | Redis, Mongo, Neo4j | Xếp hạng |
| API-29 | GET | `/api/leaderboard/me` | Đã đăng nhập | Redis, Mongo | Xếp hạng |

Ngoài 29 API trên còn 4 endpoint quản trị: `POST /api/admin/backup/{db}`, `POST /api/admin/restore/{db}`, `POST /api/admin/export/{db}`, `POST /api/admin/import/{db}`. Cả bốn yêu cầu `ROLE_ADMIN`.

## 6.6. Ảnh giao diện ứng dụng

Sáu ảnh dưới đây được chụp bằng trình duyệt headless trên frontend đang chạy ở `http://127.0.0.1:5173`. Hình 6.1 là màn hình đăng nhập. Hình 6.2 minh họa dữ liệu lịch trong collection `events` trên mongo-express, vì code chưa có màn hình lịch tháng/tuần. Hình 6.6 là tab Lịch sử, vì code chưa có màn hình thống kê sự kiện riêng.

![Hình 6.1. Màn hình đăng nhập gồm tên đăng nhập, mật khẩu, nút Đăng nhập, nút Đăng ký và dòng tài khoản dùng thử `an / password123`.](anh/hinh-6-1.png)

*Hình 6.1. Màn hình đăng nhập gồm tên đăng nhập, mật khẩu, nút Đăng nhập, nút Đăng ký và dòng tài khoản dùng thử `an / password123`.*

![Hình 6.2. Collection `events` trên mongo-express (database `schedule_reminder`): 8 document với tiêu đề, thời gian bắt đầu, trạng thái và mức ưu tiên. Code chưa có màn hình lịch tháng/tuần.](anh/hinh-6-2.png)

*Hình 6.2. Collection `events` trên mongo-express (database `schedule_reminder`): 8 document với tiêu đề, thời gian bắt đầu, trạng thái và mức ưu tiên. Code chưa có màn hình lịch tháng/tuần.*

![Hình 6.3. Tab Lịch trình: form Thêm sự kiện mới và danh sách 3 sự kiện của `an`, có nhãn nguồn `redis-cache`, nút Hoàn thành và nút Xoá.](anh/hinh-6-3.png)

*Hình 6.3. Tab Lịch trình: form Thêm sự kiện mới và danh sách 3 sự kiện của `an`, có nhãn nguồn `redis-cache`, nút Hoàn thành và nút Xoá.*

![Hình 6.4. Tab Ghi chú: form Ghi chú / nhật ký và ghi chú “Ý tưởng đồ án” có nhãn Ghim và tag `#hoc-tap`.](anh/hinh-6-4.png)

*Hình 6.4. Tab Ghi chú: form Ghi chú / nhật ký và ghi chú “Ý tưởng đồ án” có nhãn Ghim và tag `#hoc-tap`.*

![Hình 6.5. Tab Gợi ý: ô thêm sở thích, bảng gợi ý sự kiện theo sở thích và bảng người dùng có cùng mối quan tâm.](anh/hinh-6-5.png)

*Hình 6.5. Tab Gợi ý: ô thêm sở thích, bảng gợi ý sự kiện theo sở thích và bảng người dùng có cùng mối quan tâm.*

![Hình 6.6. Tab Lịch sử: bảng lịch sử hoạt động gồm 15 mục mới nhất và bảng thống kê hoạt động theo ngày, nguồn Cassandra. Code chưa có màn hình thống kê sự kiện riêng.](anh/hinh-6-6.png)

*Hình 6.6. Tab Lịch sử: bảng lịch sử hoạt động gồm 15 mục mới nhất và bảng thống kê hoạt động theo ngày, nguồn Cassandra. Code chưa có màn hình thống kê sự kiện riêng.*

**Bảng 6.4. Sáu ảnh giao diện**

| Mã hình | Màn hình | Nội dung thấy trong ảnh | File |
|---|---|---|---|
| Hình 6.1 | Đăng nhập | Form đăng nhập, nút Đăng ký, tài khoản dùng thử `an / password123` | `anh/hinh-6-1.png` |
| Hình 6.2 | Dữ liệu lịch (`events`) | 8 document trong collection `events`; chưa có lưới lịch tháng/tuần | `anh/hinh-6-2.png` |
| Hình 6.3 | Danh sách sự kiện | Form thêm sự kiện, 3 sự kiện của `an`, nhãn nguồn `redis-cache` | `anh/hinh-6-3.png` |
| Hình 6.4 | Ghi chú | Form ghi chú và ghi chú “Ý tưởng đồ án” đã ghim | `anh/hinh-6-4.png` |
| Hình 6.5 | Gợi ý | Bảng gợi ý sự kiện và bảng người dùng cùng quan tâm | `anh/hinh-6-5.png` |
| Hình 6.6 | Lịch sử | Lịch sử hoạt động 15 mục, thống kê theo ngày từ Cassandra | `anh/hinh-6-6.png` |

## 6.7. Rủi ro và hạn chế đã biết

**Bảng 6.5. Rủi ro và hạn chế**

| Mã | Rủi ro | Ảnh hưởng | Hiện trạng trong code |
|---|---|---|---|
| R-01 | MongoDB mất kết nối | Không đọc hoặc ghi được người dùng, sự kiện, ghi chú | Lỗi trả HTTP 500; `StartupRunner` ghi `mongo=fail` |
| R-02 | Redis mất kết nối | Không kiểm tra được phiên; API bảo vệ trả 401; mất cache, điểm, nhắc nhở | `JwtAuthFilter` bỏ qua request khi không đọc được phiên |
| R-03 | Cassandra mất kết nối | Không ghi được log; đọc lịch sử trả lỗi | Ghi log bọc `try/catch`; đọc không bọc |
| R-04 | Neo4j mất kết nối | Không có gợi ý, không đồng bộ node | `EventService.syncGraph` bọc `try/catch`; API gợi ý trả 500 |
| R-05 | Cache lệch Mongo | Danh sách có thể cũ tối đa 120 giây | Xoá cache khi ghi; TTL 120 giây |
| R-06 | Cộng điểm lỗi sau khi Mongo đã đổi trạng thái | Sự kiện `done` nhưng điểm chưa tăng | Không có transaction phân tán, không có retry |
| R-07 | Chưa gửi email, push, SMS | Người dùng chỉ thấy nhắc nhở khi mở WebSocket | `ReminderService` chỉ ghi log, gửi WebSocket, ghi Cassandra |
| R-08 | WebSocket broadcast cho mọi client | Một client có thể thấy thông điệp của người khác | `NotificationWebSocketHandler` gửi cho toàn bộ session, không lọc theo user |
| R-09 | Thiếu màn hình lịch tháng/tuần | Không đáp ứng đầy đủ phần xem lịch | Chỉ có danh sách sự kiện |
| R-10 | Thiếu màn hình danh mục | Không quản lý được danh mục | Chỉ có trường `categoryId`, không có API hoặc collection |
| R-11 | Thiếu màn hình sửa sự kiện, chi tiết, sửa/xoá ghi chú | Người dùng chỉ dùng được một phần API | API có, frontend không gọi |
| R-12 | Sai tên biến cổng trong `.env.example` | Chạy theo mẫu có thể không đổi cổng | File ghi `PORT`, code đọc `SERVER_PORT` |

Frontend đã chạy được với backend Java qua Vite proxy. Giao diện đã được kiểm tra bằng trình duyệt thật qua 6 ảnh ở mục 6.6.
