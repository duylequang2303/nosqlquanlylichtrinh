# CHƯƠNG 4. THIẾT KẾ PHẦN MỀM (SDS)

Tài liệu này thiết kế hệ thống Quản lý lịch trình cá nhân, phiên bản backend Java Spring Boot. Nội dung bám theo `docs/01-thiet-ke-thuc-te.md`, `docs/chuong-3-srs.md` và mã nguồn trong `backend-java/`. Tài liệu không thêm chức năng, bảng hay quan hệ chưa có trong mã nguồn.

## 4.1. Kiến trúc tổng thể

Hệ thống chia thành bốn tầng. Tầng giao diện là ứng dụng React. Tầng HTTP và bảo mật là Spring Boot. Tầng nghiệp vụ chứa các service. Tầng truy cập dữ liệu gồm repository MongoDB và ba service truy cập Redis, Cassandra, Neo4j.

### 4.1.1. Sơ đồ kiến trúc

```mermaid
flowchart TB
    subgraph T1["Tầng 1 - Giao diện: React 18 + Vite"]
        UI["6 màn hình: Đăng nhập, Lịch trình, Ghi chú, Gợi ý, Lịch sử, Xếp hạng"]
        APIJS["services/api.js - gọi /api, gắn Bearer token"]
        UI --> APIJS
    end

    subgraph T2["Tầng 2 - HTTP và bảo mật: Spring Boot 3.3.5"]
        SEC["JwtAuthFilter + SecurityConfig"]
        CTRL["7 REST Controller + WebSocket /ws"]
        SEC --> CTRL
    end

    subgraph T3["Tầng 3 - Nghiệp vụ"]
        SVC["AuthService, EventService, NoteService, LeaderboardService"]
        SVC2["CassandraService, GraphService, RedisService, ReminderService"]
        SVC --> SVC2
    end

    subgraph T4["Tầng 4 - Truy cập dữ liệu"]
        REPO["UserRepository, EventRepository, NoteRepository"]
        REDIS["StringRedisTemplate"]
        CASS["CqlSession"]
        NEO["Neo4jClient"]
    end

    subgraph DB["Bốn CSDL NoSQL"]
        M[("MongoDB 27017<br/>users, events, notes")]
        R[("Redis 6379<br/>session, cache, queue, điểm")]
        C[("Cassandra 9042<br/>4 bảng log")]
        N[("Neo4j 7687<br/>User, Event, Tag")]
    end

    APIJS -->|"HTTP JSON /api"| SEC
    APIJS -.->|"WebSocket /ws"| CTRL
    CTRL --> SVC
    SVC --> REPO
    SVC2 --> REDIS
    SVC2 --> CASS
    SVC2 --> NEO
    REPO --> M
    REDIS --> R
    CASS --> C
    NEO --> N
    SVC2 -.->|"broadcast sự kiện"| CTRL
```

**Hình 4.1. Kiến trúc bốn tầng của hệ thống**

### 4.1.2. Vai trò từng CSDL

**Bảng 4.1. Vai trò bốn CSDL**

| CSDL | Vai trò | Dữ liệu chính | Lý do chọn |
|---|---|---|---|
| MongoDB | Dữ liệu nghiệp vụ chính | `users`, `events`, `notes` | Tài liệu lồng nhau phù hợp sự kiện có nhắc nhở, checklist, tag; truy vấn theo người dùng và thời gian |
| Redis | Dữ liệu tạm, tốc độ cao | Phiên, OTP, cache sự kiện, hàng đợi nhắc nhở, bảng điểm, khoá cron | Cấu trúc key-value và sorted set phù hợp TTL, đếm điểm và hàng đợi theo thời gian |
| Cassandra | Nhật ký và thống kê | `activity_logs`, `activity_by_action`, `login_logs`, `daily_activity_stats` | Ghi nhiều, đọc theo vùng phân hoạch; TTL 90 ngày; counter cho đếm ngày |
| Neo4j | Quan hệ và gợi ý | Nhãn `User`, `Event`, `Tag`; quan hệ `CREATED`, `TAGGED_WITH`, `INTERESTED_IN`, `FOLLOWS` | Truy vấn nhiều bước trên đồ thị như gợi ý theo tag chung và đường kết nối |

### 4.1.3. Thành phần theo tầng

**Bảng 4.2. Thành phần và trách nhiệm**

| Tầng | Thành phần | Trách nhiệm |
|---|---|---|
| 1 | `frontend/src/pages` | Hiển thị 6 màn hình; gọi API qua `services/api.js`; Vite proxy `/api` sang cổng 3001 |
| 2 | `SecurityConfig`, `JwtAuthFilter` | Kiểm tra JWT, kiểm tra phiên Redis, gán quyền `ROLE_USER` hoặc `ROLE_ADMIN` |
| 2 | 7 REST Controller | Nhận request, lấy `userId` từ `Authentication`, trả JSON |
| 2 | `NotificationWebSocketHandler` | Gửi 5 loại thông điệp WebSocket cho client đang mở |
| 3 | `AuthService`, `EventService`, `NoteService`, `LeaderboardService` | Xử lý nghiệp vụ, điều phối nhiều CSDL |
| 3 | `CassandraService`, `GraphService`, `RedisService`, `ReminderService` | Truy cập Cassandra, Neo4j, Redis; cron nhắc nhở |
| 4 | `UserRepository`, `EventRepository`, `NoteRepository` | Truy vấn MongoDB bằng Spring Data |
| 4 | `StringRedisTemplate`, `CqlSession`, `Neo4jClient` | Driver của Redis, Cassandra, Neo4j |

## 4.2. Thiết kế lớp xử lý nghiệp vụ

### 4.2.1. Cấu trúc package

Package gốc là `vn.duy.nosqlschedule`. Mã nguồn có 42 tệp Java.

**Bảng 4.3. Cấu trúc package backend**

| Package | Tệp chính | Vai trò |
|---|---|---|
| `config` | `SecurityConfig`, `WebSocketConfig`, `JacksonConfig` | Cấu hình bảo mật, WebSocket, JSON |
| `domain.mongo` | `User`, `Event`, `Note` | Tài liệu MongoDB |
| `domain.cassandra` | `ActivityLog`, `ActivityByAction`, `LoginLog`, `DailyActivityStat` | Bản ghi Cassandra |
| `domain.neo4j` | `UserNode`, `EventNode`, `TagNode` | Node Neo4j |
| `domain.redis` | `RedisKeys` | Hằng số 7 tiền tố key |
| `repository` | `UserRepository`, `EventRepository`, `NoteRepository` | Truy cập MongoDB |
| `service` | `AuthService`, `EventService`, `NoteService`, `LeaderboardService`, `CassandraService`, `GraphService`, `RedisService`, `ReminderService`, `AdminService`, `StartupRunner` | Nghiệp vụ và truy cập ba CSDL còn lại |
| `security` | `JwtService`, `JwtAuthFilter` | Sinh, đọc và kiểm tra JWT |
| `web` | 7 controller, `ApiException`, `GlobalExceptionHandler`, `dto.ApiRequests` | Điểm vào HTTP |
| `service.NotificationWebSocketHandler` | WebSocket handler | Gửi thông điệp thời gian thực |

Luồng gọi chuẩn là `Controller → Service → Repository` với MongoDB. Với Redis, Cassandra và Neo4j, service gọi trực tiếp driver qua `RedisService`, `CassandraService`, `GraphService`. Không có repository riêng cho ba CSDL này.

### 4.2.2. Danh sách 29 API theo 6 màn hình

**Bảng 4.4. 29 API nhóm theo màn hình**

| Nhóm màn hình | # | Method và đường dẫn | Controller | Nghiệp vụ chính |
|---|---|---|---|---|
| Đăng nhập và khung ứng dụng | 1 | `GET /api/health` | `HealthController` | Trả trạng thái sống |
| Đăng nhập và khung ứng dụng | 2 | `POST /api/auth/register` | `AuthController` | Tạo tài khoản, node User, log |
| Đăng nhập và khung ứng dụng | 3 | `POST /api/auth/login` | `AuthController` | Kiểm tra mật khẩu, cấp JWT, tạo phiên |
| Đăng nhập và khung ứng dụng | 4 | `POST /api/auth/logout` | `AuthController` | Xoá phiên Redis, ghi log |
| Đăng nhập và khung ứng dụng | 5 | `GET /api/auth/me` | `AuthController` | Trả hồ sơ, ẩn `passwordHash` |
| Đăng nhập và khung ứng dụng | 6 | `POST /api/auth/otp/request` | `AuthController` | Sinh OTP 6 số, TTL 300 giây |
| Đăng nhập và khung ứng dụng | 7 | `POST /api/auth/otp/verify` | `AuthController` | Kiểm tra và xoá OTP |
| Lịch trình | 8 | `GET /api/events` | `EventController` | Danh sách, lọc, tìm, cache |
| Lịch trình | 9 | `GET /api/events/stats` | `EventController` | Đếm theo trạng thái và ưu tiên |
| Lịch trình | 10 | `GET /api/events/{id}` | `EventController` | Chi tiết sự kiện |
| Lịch trình | 11 | `POST /api/events` | `EventController` | Tạo sự kiện, nhắc nhở, tag, log |
| Lịch trình | 12 | `PUT /api/events/{id}` | `EventController` | Sửa sự kiện, thay nhắc nhở và tag |
| Lịch trình | 13 | `PATCH /api/events/{id}/complete` | `EventController` | Hoàn thành, cộng điểm một lần |
| Lịch trình | 14 | `DELETE /api/events/{id}` | `EventController` | Xoá sự kiện và dữ liệu liên quan |
| Ghi chú | 15 | `GET /api/notes` | `NoteController` | Danh sách, lọc, tìm ghi chú |
| Ghi chú | 16 | `POST /api/notes` | `NoteController` | Tạo ghi chú, ghi log |
| Ghi chú | 17 | `PUT /api/notes/{id}` | `NoteController` | Sửa ghi chú |
| Ghi chú | 18 | `DELETE /api/notes/{id}` | `NoteController` | Xoá ghi chú |
| Gợi ý | 19 | `GET /api/graph/suggest-events` | `GraphController` | Gợi ý sự kiện theo tag quan tâm |
| Gợi ý | 20 | `GET /api/graph/similar-users` | `GraphController` | Người dùng có tag chung |
| Gợi ý | 21 | `GET /api/graph/related-events/{eventId}` | `GraphController` | Sự kiện chia sẻ tag |
| Gợi ý | 22 | `POST /api/graph/interest` | `GraphController` | Thêm quan hệ `INTERESTED_IN` |
| Gợi ý | 23 | `POST /api/graph/follow/{userId}` | `GraphController` | Thêm quan hệ `FOLLOWS` |
| Gợi ý | 24 | `GET /api/graph/connection/{userId}` | `GraphController` | Đường kết nối ngắn nhất, tối đa 3 bước |
| Lịch sử | 25 | `GET /api/logs/history` | `LogController` | Log theo tháng |
| Lịch sử | 26 | `GET /api/logs/history/{action}` | `LogController` | Log theo loại hành động |
| Lịch sử | 27 | `GET /api/logs/daily-stats` | `LogController` | Đếm hoạt động theo ngày |
| Xếp hạng | 28 | `GET /api/leaderboard` | `LeaderboardController` | Top điểm công khai |
| Xếp hạng | 29 | `GET /api/leaderboard/me` | `LeaderboardController` | Điểm của người đang đăng nhập |

Ngoài 29 API trên, hệ thống có 4 endpoint quản trị `/api/admin/{backup|restore|export|import}/{database}`. Bốn endpoint này không thuộc màn hình người dùng; chúng được mô tả ở mục 4.10.

### 4.2.3. Quy ước xử lý

- Controller không chứa nghiệp vụ. Controller lấy `userId` từ `Authentication.getName()` và chuyển cho service.
- Service ném `ApiException` với mã HTTP. `GlobalExceptionHandler` đổi thành JSON `{error}`.
- Ghi MongoDB trước. Ghi Redis, Neo4j, Cassandra sau. Lỗi Neo4j và Cassandra được bắt và ghi cảnh báo, không làm hỏng giao dịch chính.
- Mọi truy vấn MongoDB đều có điều kiện `userId`, trừ đăng nhập, đăng ký và bảng xếp hạng.

## 4.3. Thiết kế dữ liệu MongoDB

Database là `schedule_reminder`. Có 3 collection: `users`, `events`, `notes`. Không có collection danh mục; `categoryId` chỉ là chuỗi tham chiếu mềm.

### 4.3.1. Collection `users`

**Bảng 4.5. Cấu trúc `users`**

| Trường | Kiểu BSON | Bắt buộc | Mặc định | Ghi chú |
|---|---|---|---|---|
| `_id` | ObjectId | Có | tự sinh | Khoá chính |
| `username` | String | Có | — | Unique |
| `email` | String | Có | — | Unique |
| `passwordHash` | String | Có | — | BCrypt; ẩn khi trả JSON |
| `fullName` | String | Không | `""` | Tên hiển thị |
| `avatarUrl` | String | Không | `""` | Ảnh đại diện |
| `timezone` | String | Không | `Asia/Ho_Chi_Minh` | Múi giờ |
| `settings.theme` | String | Không | `light` | `light` hoặc `dark` |
| `settings.reminderChannels` | Array String | Không | `["push"]` | Kênh nhắc nhở |
| `settings.dailyDigest` | Boolean | Không | `true` | Tổng hợp ngày |
| `tags` | Array String | Không | `[]` | Tag quan tâm |
| `role` | String | Không | `USER` | `USER` hoặc `ADMIN` |
| `createdAt` | Date | Có | tự sinh | Thời điểm tạo |
| `updatedAt` | Date | Có | tự sinh | Thời điểm sửa |

Mẫu tài liệu:

```json
{
  "_id": { "$oid": "6750a1b2c3d4e5f601234567" },
  "username": "an",
  "email": "an@example.com",
  "passwordHash": "$2a$10$Q9m8...",
  "fullName": "Nguyễn Văn An",
  "avatarUrl": "",
  "timezone": "Asia/Ho_Chi_Minh",
  "settings": {
    "theme": "light",
    "reminderChannels": ["push"],
    "dailyDigest": true
  },
  "tags": ["học tập", "thể thao"],
  "role": "USER",
  "createdAt": { "$date": "2026-11-20T08:00:00Z" },
  "updatedAt": { "$date": "2026-12-01T09:30:00Z" }
}
```

### 4.3.2. Collection `events`

**Bảng 4.6. Cấu trúc `events`**

| Trường | Kiểu BSON | Bắt buộc | Mặc định | Ghi chú |
|---|---|---|---|---|
| `_id` | ObjectId | Có | tự sinh | Khoá chính |
| `userId` | String | Có | — | Chuỗi hex của `users._id` |
| `title` | String | Có | — | Tiêu đề |
| `description` | String | Không | `""` | Mô tả |
| `location` | String | Không | `""` | Địa điểm |
| `startAt` | Date | Có | — | Bắt đầu |
| `endAt` | Date | Có | bằng `startAt` | Kết thúc |
| `allDay` | Boolean | Không | `false` | Sự kiện cả ngày |
| `categoryId` | String hoặc null | Không | `null` | Không có collection danh mục |
| `tags` | Array String | Không | `[]` | Nhãn |
| `priority` | String | Không | `medium` | `low`, `medium`, `high` |
| `status` | String | Không | `pending` | `pending`, `done`, `cancelled` |
| `recurrence.rule` | String | Không | `none` | `none`, `daily`, `weekly`, `monthly` |
| `recurrence.until` | Date hoặc null | Không | `null` | Ngày kết thúc lặp |
| `reminders[]` | Array Object | Không | `[]` | Mảng nhúng |
| `reminders[].minutesBefore` | Integer | Không | — | Số phút nhắc trước |
| `reminders[].channel` | String | Không | `push` | `push`, `email`, `sms` |
| `reminders[].sent` | Boolean | Không | `false` | Đã gửi |
| `reminders[].sentAt` | Date hoặc null | Không | `null` | Thời điểm gửi |
| `checklist[]` | Array Object | Không | `[]` | Mảng nhúng |
| `checklist[].text` | String | Không | — | Nội dung mục |
| `checklist[].done` | Boolean | Không | `false` | Đã xong |
| `attachments` | Array String | Không | `[]` | Đường dẫn tệp |
| `createdAt` | Date | Có | tự sinh | Thời điểm tạo |
| `updatedAt` | Date | Có | tự sinh | Thời điểm sửa |

Mẫu tài liệu:

```json
{
  "_id": { "$oid": "6750b2c3d4e5f60123456789" },
  "userId": "6750a1b2c3d4e5f601234567",
  "title": "Họp nhóm đồ án",
  "description": "Chốt thiết kế chương 4",
  "location": "Thư viện tầng 3",
  "startAt": { "$date": "2026-12-12T01:00:00Z" },
  "endAt": { "$date": "2026-12-12T03:00:00Z" },
  "allDay": false,
  "categoryId": null,
  "tags": ["đồ án", "họp"],
  "priority": "high",
  "status": "pending",
  "recurrence": { "rule": "none", "until": null },
  "reminders": [
    { "minutesBefore": 30, "channel": "push", "sent": false, "sentAt": null }
  ],
  "checklist": [
    { "text": "Mang bản in", "done": true },
    { "text": "Chuẩn bị câu hỏi", "done": false }
  ],
  "attachments": [],
  "createdAt": { "$date": "2026-12-10T10:00:00Z" },
  "updatedAt": { "$date": "2026-12-10T10:00:00Z" }
}
```

### 4.3.3. Collection `notes`

**Bảng 4.7. Cấu trúc `notes`**

| Trường | Kiểu BSON | Bắt buộc | Mặc định | Ghi chú |
|---|---|---|---|---|
| `_id` | ObjectId | Có | tự sinh | Khoá chính |
| `userId` | String | Có | — | Chuỗi hex của `users._id` |
| `eventId` | String hoặc null | Không | `null` | Tham chiếu mềm tới `events._id` |
| `title` | String | Không | `""` | Tiêu đề |
| `content` | String | Không | `""` | Nội dung |
| `mood` | String | Không | `""` | Cảm xúc |
| `tags` | Array String | Không | `[]` | Nhãn |
| `pinned` | Boolean | Không | `false` | Ghim lên đầu |
| `images` | Array String | Không | `[]` | Đường dẫn ảnh |
| `createdAt` | Date | Có | tự sinh | Thời điểm tạo |
| `updatedAt` | Date | Có | tự sinh | Thời điểm sửa |

Mẫu tài liệu:

```json
{
  "_id": { "$oid": "6750c3d4e5f6012345678901" },
  "userId": "6750a1b2c3d4e5f601234567",
  "eventId": "6750b2c3d4e5f60123456789",
  "title": "Ý chính buổi họp",
  "content": "Chốt 4 tầng kiến trúc và bảng AP.",
  "mood": "tập trung",
  "tags": ["đồ án"],
  "pinned": true,
  "images": [],
  "createdAt": { "$date": "2026-12-10T11:00:00Z" },
  "updatedAt": { "$date": "2026-12-10T11:00:00Z" }
}
```

### 4.3.4. Mười lăm index

**Bảng 4.8. Mười lăm index MongoDB**

| # | Collection | Tên index | Trường | Loại | Lý do | AP phục vụ |
|---|---|---|---|---|---|---|
| 1 | `users` | `_id_` | `_id` | Mặc định | Tra cứu người dùng theo id | AP-13, AP-18 |
| 2 | `users` | `username_1` | `username` | Unique | Chặn trùng tên đăng nhập; đăng nhập nhanh | AP-12, AP-13 |
| 3 | `users` | `email_1` | `email` | Unique | Chặn trùng email; đăng nhập bằng email | AP-12, AP-13 |
| 4 | `events` | `_id_` | `_id` | Mặc định | Chi tiết, sửa, xoá, hoàn thành | AP-04, AP-06, AP-07, AP-08 |
| 5 | `events` | `userId_1` | `userId` | Single | Lọc sự kiện theo chủ sở hữu | AP-02, AP-03 |
| 6 | `events` | `startAt_1` | `startAt` | Single | Sắp xếp và lọc theo thời gian | AP-02 |
| 7 | `events` | `categoryId_1` | `categoryId` | Single | Dự phòng lọc theo danh mục; API hiện chưa dùng | AP-02 |
| 8 | `events` | `tags_1` | `tags` | Multikey | Lọc sự kiện theo một tag | AP-02 |
| 9 | `events` | `userId_1_startAt_1` | `userId`, `startAt` | Compound | Truy vấn chính: sự kiện của một người, sắp theo thời gian | AP-01, AP-02 |
| 10 | `events` | `title_text_description_text` | `title`, `description` | Text | Tìm full-text theo tiêu đề và mô tả | AP-02 |
| 11 | `notes` | `_id_` | `_id` | Mặc định | Sửa và xoá ghi chú | AP-11 |
| 12 | `notes` | `userId_1` | `userId` | Single | Danh sách ghi chú của một người | AP-09 |
| 13 | `notes` | `eventId_1` | `eventId` | Single | Lọc ghi chú gắn với một sự kiện | AP-09 |
| 14 | `notes` | `tags_1` | `tags` | Multikey | Lọc ghi chú theo tag | AP-09 |
| 15 | `notes` | `title_text_content_text` | `title`, `content` | Text | Tìm full-text trong ghi chú | AP-09 |

Spring Data tắt tự tạo index (`auto-index-creation: false`). Script `scripts/mongo-indexes.js` tạo 12 index nghiệp vụ; 3 index `_id_` do MongoDB tự tạo.

## 4.4. Thiết kế Redis

Redis giữ dữ liệu tạm và dữ liệu cần tốc độ cao. Mã Java khai báo 7 tiền tố key trong `RedisKeys`. Bảng dưới có 8 dòng: 7 key đang dùng và 1 key `cache:user:{id}` chỉ tồn tại trong script seed của bản Node, runtime Java không đọc ghi.

**Bảng 4.9. Tám mẫu key Redis**

| # | Key pattern | Kiểu | TTL | Nội dung | Ghi bởi | Đọc bởi |
|---|---|---|---|---|---|---|
| 1 | `session:{token}` | String | 86.400 giây | `userId` | `AuthService.login` | `JwtAuthFilter` mỗi request; `AuthService.logout` xoá |
| 2 | `otp:{email}` | String | 300 giây | Mã 6 số | `AuthService.requestOtp` | `AuthService.verifyOtp`; xoá sau khi đúng |
| 3 | `cache:events:{userId}` | String JSON | 120 giây | Mảng sự kiện | `EventService.list` khi cache trượt | `EventService.list`; xoá khi tạo, sửa, hoàn thành, xoá |
| 4 | `cache:user:{id}` | String JSON | 300 giây | Hồ sơ người dùng | Chỉ script seed bản Node | Không đọc trong runtime Java |
| 5 | `reminders:due` | Sorted Set | Không TTL | `member=reminderId`, `score=epoch ms` | `ReminderService.scheduleEventReminders` | `ReminderService.processDueReminders` |
| 6 | `reminder:payload:{id}` | String JSON | 604.800 giây (7 ngày) | `eventId`, `userId`, `title`, `channel`, `minutesBefore` | `ReminderService.scheduleEventReminders` | Cron khi đến hạn; xoá sau khi xử lý |
| 7 | `leaderboard:productivity` | Sorted Set | Không TTL | `member=userId`, `score=điểm` | `EventService.complete` bằng `ZINCRBY` | `LeaderboardService` |
| 8 | `lock:job:reminder-job` | String | 25 giây | `"1"` | Cron bằng `SET NX EX` | Cron kiểm tra khoá |

Quy ước:

- Key phiên và OTP dùng TTL để tự xoá. Không có cơ chế gia hạn phiên.
- Cache sự kiện là cache-aside. Chỉ danh sách không lọc mới dùng cache. Mọi thao tác ghi đều xoá cache của người dùng.
- `reminders:due` không có TTL. Phần tử được xoá sau khi cron xử lý. Payload có TTL 7 ngày để tránh rác nếu phần tử zset bị bỏ sót.
- Bảng điểm không có TTL. Điểm chỉ tăng, không giảm.
- Khoá cron dùng `SET NX EX 25` để một tiến trình không chạy chồng.

## 4.5. Thiết kế Cassandra

Keyspace là `schedule_reminder`, dùng `SimpleStrategy` với hệ số sao chép 1. Mọi câu lệnh đặt consistency `LOCAL_QUORUM` ở tầng `BoundStatement`.

### 4.5.1. Bốn bảng

**Bảng 4.10. Bốn bảng Cassandra**

| Bảng | Partition key | Clustering key | Cột | TTL | Mục đích |
|---|---|---|---|---|---|
| `activity_logs` | `(user_id, year_month)` | `event_time DESC, action ASC` | `user_id`, `year_month`, `event_time`, `action`, `target_id`, `metadata` | 7.776.000 giây | Lịch sử hoạt động theo tháng |
| `activity_by_action` | `(user_id, action)` | `year_month DESC, event_time DESC` | như trên | 7.776.000 giây | Lọc lịch sử theo loại hành động |
| `login_logs` | `user_id` | `login_date DESC, event_time DESC` | thêm `ip`, `device`, `success` | 7.776.000 giây | Lịch sử đăng nhập |
| `daily_activity_stats` | `user_id` | `day, action` | `total counter` | Không TTL | Đếm hoạt động theo ngày |

Lý do chọn khoá:

- `activity_logs` gom theo người dùng và tháng để một phân vùng không quá lớn. Clustering `event_time DESC` cho phép lấy 50 dòng mới nhất mà không cần sắp xếp trong ứng dụng.
- `activity_by_action` gom theo cặp người dùng và hành động. Nhờ vậy truy vấn "50 lần đăng nhập gần nhất" đọc trực tiếp một phân vùng.
- `login_logs` tách riêng vì có cột `ip`, `device`, `success` và tần suất đọc khác.
- `daily_activity_stats` dùng counter. Không đặt TTL để không mất số liệu tổng.

### 4.5.2. Mẫu CQL

```sql
CREATE KEYSPACE IF NOT EXISTS schedule_reminder
  WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

CREATE TABLE IF NOT EXISTS schedule_reminder.activity_logs (
    user_id     text,
    year_month  text,
    event_time  timestamp,
    action      text,
    target_id   text,
    metadata    text,
    PRIMARY KEY ((user_id, year_month), event_time, action)
) WITH CLUSTERING ORDER BY (event_time DESC, action ASC)
  AND default_time_to_live = 7776000;

CREATE TABLE IF NOT EXISTS schedule_reminder.activity_by_action (
    user_id     text,
    action      text,
    year_month  text,
    event_time  timestamp,
    target_id   text,
    metadata    text,
    PRIMARY KEY ((user_id, action), year_month, event_time)
) WITH CLUSTERING ORDER BY (year_month DESC, event_time DESC)
  AND default_time_to_live = 7776000;

CREATE TABLE IF NOT EXISTS schedule_reminder.login_logs (
    user_id     text,
    login_date  date,
    event_time  timestamp,
    ip          text,
    device      text,
    success     boolean,
    PRIMARY KEY ((user_id), login_date, event_time)
) WITH CLUSTERING ORDER BY (login_date DESC, event_time DESC)
  AND default_time_to_live = 7776000;

CREATE TABLE IF NOT EXISTS schedule_reminder.daily_activity_stats (
    user_id  text,
    day      date,
    action   text,
    total    counter,
    PRIMARY KEY ((user_id), day, action)
);
```

Câu truy vấn mẫu:

```sql
-- AP-15: 50 hoạt động mới nhất trong tháng
SELECT user_id, event_time, action, target_id, metadata
FROM schedule_reminder.activity_logs
WHERE user_id = ? AND year_month = ?
LIMIT 50;

-- AP-16: 50 hoạt động theo loại
SELECT user_id, action, year_month, event_time, target_id, metadata
FROM schedule_reminder.activity_by_action
WHERE user_id = ? AND action = ? AND year_month = ?
LIMIT 50;

-- AP-17: đếm hoạt động từng ngày trong tháng
SELECT day, action, total
FROM schedule_reminder.daily_activity_stats
WHERE user_id = ? AND day >= ? AND day <= ?;

-- Ghi log
INSERT INTO schedule_reminder.activity_logs
  (user_id, year_month, event_time, action, target_id, metadata)
VALUES (?, ?, ?, ?, ?, ?);

-- Tăng đếm ngày
UPDATE schedule_reminder.daily_activity_stats
SET total = total + 1
WHERE user_id = ? AND day = ? AND action = ?;
```

TTL 90 ngày được áp bằng `scripts/cassandra-ttl.cql`. Bảng counter không đặt TTL.

## 4.6. Thiết kế Neo4j

Neo4j lưu quan hệ giữa người dùng, sự kiện và tag. Có 3 nhãn và 4 loại quan hệ.

### 4.6.1. Nhãn và thuộc tính

**Bảng 4.11. Ba nhãn node Neo4j**

| Nhãn | Thuộc tính | Ràng buộc hoặc index |
|---|---|---|
| `User` | `id`, `username`, `fullName` | `user_id_unique` trên `id`; index `user_username` |
| `Event` | `id`, `title`, `startAt` | `event_id_unique` trên `id` |
| `Tag` | `name` | `tag_name_unique` trên `name` |

**Bảng 4.12. Bốn quan hệ Neo4j**

| Quan hệ | Ý nghĩa | Nơi tạo |
|---|---|---|
| `(:User)-[:CREATED]->(:Event)` | Người dùng tạo sự kiện | `GraphService.upsertEvent` |
| `(:Event)-[:TAGGED_WITH]->(:Tag)` | Sự kiện mang tag | `GraphService.replaceEventTags`, `linkEventTag` |
| `(:User)-[:INTERESTED_IN]->(:Tag)` | Người dùng quan tâm tag | `GraphService.interestedIn` |
| `(:User)-[:FOLLOWS]->(:User)` | Người dùng theo dõi người dùng | `GraphService.follow` |

Mẫu node và quan hệ:

```cypher
MERGE (u:User {id: "6750a1b2c3d4e5f601234567"})
SET u.username = "an", u.fullName = "Nguyễn Văn An";

MERGE (e:Event {id: "6750b2c3d4e5f60123456789"})
SET e.title = "Họp nhóm đồ án", e.startAt = "2026-12-12T01:00:00Z";

MATCH (u:User {id: "6750a1b2c3d4e5f601234567"}),
      (e:Event {id: "6750b2c3d4e5f60123456789"})
MERGE (u)-[:CREATED]->(e);

MERGE (t:Tag {name: "đồ án"});
MATCH (e:Event {id: "6750b2c3d4e5f60123456789"}), (t:Tag {name: "đồ án"})
MERGE (e)-[:TAGGED_WITH]->(t);
```

### 4.6.2. Cypher cho gợi ý

```cypher
// AP-19: gợi ý sự kiện theo tag người dùng quan tâm, bỏ sự kiện tự tạo
MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
WHERE NOT (u)-[:CREATED]->(e)
RETURN e.id AS eventId, e.title AS title,
       collect(t.name) AS matchedTags, count(t) AS score
ORDER BY score DESC
LIMIT $limit;

// AP-20: người dùng có tag chung
MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:INTERESTED_IN]-(other:User)
WHERE other.id <> $userId
RETURN other.id AS userId, other.username AS username,
       collect(t.name) AS commonTags, count(t) AS common
ORDER BY common DESC
LIMIT $limit;

// AP-21: sự kiện chia sẻ tag
MATCH (e:Event {id: $eventId})-[:TAGGED_WITH]->(t:Tag)<-[:TAGGED_WITH]-(other:Event)
WHERE other.id <> $eventId
RETURN other.id AS eventId, other.title AS title,
       collect(t.name) AS sharedTags, count(t) AS score
ORDER BY score DESC
LIMIT $limit;

// AP-22: đường kết nối ngắn nhất, tối đa 3 bước
MATCH path = shortestPath(
  (a:User {id: $userA})-[:FOLLOWS*..3]-(b:User {id: $userB})
)
RETURN [n IN nodes(path) | n.username] AS chain, length(path) AS hops;
```

### 4.6.3. Lý do dùng đồ thị

- Gợi ý cần duyệt nhiều bước: người dùng → tag → sự kiện, hoặc người dùng → tag → người dùng khác. Trên MongoDB, mỗi bước là một truy vấn riêng hoặc `$lookup`, khó mở rộng.
- Đường kết nối ngắn nhất dùng `shortestPath` có sẵn trong Neo4j. Mã không tự viết thuật toán duyệt.
- Quan hệ `FOLLOWS` và `INTERESTED_IN` là dữ liệu thưa, phù hợp lưu cạnh thay vì mảng trong tài liệu.
- Neo4j chỉ giữ bản sao quan hệ. Dữ liệu gốc vẫn ở MongoDB. Lỗi đồng bộ Neo4j không làm hỏng sự kiện.

## 4.7. Sơ đồ tuần tự cho năm luồng chính

### 4.7.1. Luồng đăng nhập

```mermaid
sequenceDiagram
    autonumber
    actor U as Người dùng
    participant F as React
    participant A as AuthController
    participant S as AuthService
    participant M as MongoDB
    participant R as Redis
    participant C as Cassandra
    participant G as Neo4j

    U->>F: Nhập username và password
    F->>A: POST /api/auth/login
    A->>S: login(req)
    S->>M: findFirstByUsernameOrEmail
    M-->>S: User kèm passwordHash
    S->>S: BCrypt.matches(password, hash)
    alt Sai tài khoản hoặc mật khẩu
        S->>C: logLogin(success=false)
        S-->>A: ApiException 401
        A-->>F: 401 {error}
    else Hợp lệ
        S->>C: logLogin(success=true)
        S->>S: JwtService.generate(userId, role)
        S->>R: SET session:{token} = userId EX 86400
        S->>G: MERGE (u:User {id})
        S->>C: logActivity("login")
        S-->>A: {token, user}
        A-->>F: 200 {token, user}
        F-->>U: Mở màn hình Lịch trình
    end
```

**Hình 4.2. Sơ đồ tuần tự luồng đăng nhập**

### 4.7.2. Luồng tạo sự kiện ghi bốn CSDL

```mermaid
sequenceDiagram
    autonumber
    actor U as Người dùng
    participant F as React
    participant E as EventController
    participant S as EventService
    participant M as MongoDB
    participant R as Redis
    participant N as Neo4j
    participant C as Cassandra
    participant W as WebSocket

    U->>F: Nhập sự kiện và số phút nhắc
    F->>E: POST /api/events (Bearer token)
    E->>S: create(userId, body)
    S->>S: Kiểm tra title và startAt
    S->>M: save(Event status=pending)
    M-->>S: Event có _id
    S->>R: DEL cache:events:{userId}
    S->>R: ZADD reminders:due runAt reminderId
    S->>R: SET reminder:payload:{id} EX 7 ngày
    S->>N: MERGE Event, CREATED, Tag, TAGGED_WITH
    alt Neo4j lỗi
        N-->>S: Exception
        S->>S: Ghi cảnh báo, bỏ qua
    end
    S->>C: INSERT activity_logs + activity_by_action + counter
    S->>W: broadcast event_created
    S-->>E: Event
    E-->>F: 201 Event
    F-->>U: Hiển thị sự kiện mới
```

**Hình 4.3. Sơ đồ tuần tự luồng tạo sự kiện ghi bốn CSDL**

### 4.7.3. Luồng xem lịch có cache

```mermaid
sequenceDiagram
    autonumber
    actor U as Người dùng
    participant F as React
    participant E as EventController
    participant S as EventService
    participant R as Redis
    participant M as MongoDB

    U->>F: Mở tab Lịch trình
    F->>E: GET /api/events
    E->>S: list(userId, không bộ lọc)
    S->>R: GET cache:events:{userId}
    alt Cache trúng
        R-->>S: JSON mảng sự kiện
        S-->>E: {source: "redis-cache", items}
    else Cache trượt
        R-->>S: null
        S->>M: find({userId}).sort(startAt).limit(200)
        M-->>S: Danh sách sự kiện
        S->>R: SET cache:events:{userId} EX 120
        S-->>E: {source: "mongodb", items}
    end
    E-->>F: 200 {source, items}
    F-->>U: Hiển thị danh sách và nguồn dữ liệu
```

**Hình 4.4. Sơ đồ tuần tự luồng xem lịch có cache**

### 4.7.4. Luồng hoàn thành chống cộng điểm trùng

```mermaid
sequenceDiagram
    autonumber
    actor U as Người dùng
    participant F as React
    participant E as EventController
    participant S as EventService
    participant M as MongoDB
    participant R as Redis
    participant C as Cassandra
    participant W as WebSocket

    U->>F: Bấm Hoàn thành
    F->>E: PATCH /api/events/{id}/complete
    E->>S: complete(userId, id)
    S->>M: findAndModify({_id, userId, status != done}, status=done)
    alt Cập nhật được
        M-->>S: Event mới
        S->>R: DEL cache:events:{userId}
        S->>S: points = 15 / 10 / 5 theo priority
        S->>R: ZINCRBY leaderboard:productivity points userId
        S->>C: logActivity("complete_event", points)
        S->>W: broadcast event_status_changed
        S-->>E: {event, points}
        E-->>F: 200 {event, points}
    else Đã done từ trước
        M-->>S: null
        S->>M: findByIdAndUserId
        M-->>S: Event hiện có
        S-->>E: {event, points: 0, alreadyDone: true}
        E-->>F: 200 {event, points: 0, alreadyDone: true}
    end
    F-->>U: Hiển thị trạng thái và điểm
```

**Hình 4.5. Sơ đồ tuần tự luồng hoàn thành chống cộng điểm trùng**

### 4.7.5. Luồng gợi ý sự kiện

```mermaid
sequenceDiagram
    autonumber
    actor U as Người dùng
    participant F as React
    participant G as GraphController
    participant S as GraphService
    participant N as Neo4j

    U->>F: Mở tab Gợi ý
    F->>G: GET /api/graph/suggest-events?limit=10
    G->>S: suggestEvents(userId, limit)
    S->>N: MATCH (u)-[:INTERESTED_IN]->(t)<-[:TAGGED_WITH]-(e)
    N-->>S: eventId, title, matchedTags, score
    S-->>G: Danh sách gợi ý
    G-->>F: 200 [...]
    F-->>U: Hiển thị sự kiện gợi ý
```

**Hình 4.6. Sơ đồ tuần tự luồng gợi ý sự kiện**

## 4.8. Sơ đồ lớp và mô hình miền

### 4.8.1. Sơ đồ lớp

```mermaid
classDiagram
    class User {
        +ObjectId id
        +String username
        +String email
        +String passwordHash
        +String fullName
        +String avatarUrl
        +String timezone
        +Settings settings
        +List~String~ tags
        +String role
        +Instant createdAt
        +Instant updatedAt
    }

    class Settings {
        +String theme
        +List~String~ reminderChannels
        +Boolean dailyDigest
    }

    class Event {
        +ObjectId id
        +String userId
        +String title
        +String description
        +String location
        +Instant startAt
        +Instant endAt
        +Boolean allDay
        +String categoryId
        +List~String~ tags
        +String priority
        +String status
        +Recurrence recurrence
        +List~Reminder~ reminders
        +List~ChecklistItem~ checklist
        +List~String~ attachments
        +Instant createdAt
        +Instant updatedAt
    }

    class Recurrence {
        +String rule
        +Instant until
    }

    class Reminder {
        +Integer minutesBefore
        +String channel
        +Boolean sent
        +Instant sentAt
    }

    class ChecklistItem {
        +String text
        +Boolean done
    }

    class Note {
        +ObjectId id
        +String userId
        +String eventId
        +String title
        +String content
        +String mood
        +List~String~ tags
        +Boolean pinned
        +List~String~ images
        +Instant createdAt
        +Instant updatedAt
    }

    class UserNode {
        +String id
        +String username
        +String fullName
    }

    class EventNode {
        +String id
        +String title
        +String startAt
    }

    class TagNode {
        +String name
    }

    User "1" --> "*" Event : userId
    User "1" --> "*" Note : userId
    Event "1" --> "*" Note : eventId
    User *-- "1" Settings
    Event *-- "1" Recurrence
    Event *-- "*" Reminder
    Event *-- "*" ChecklistItem
    UserNode "1" --> "*" EventNode : CREATED
    EventNode "*" --> "*" TagNode : TAGGED_WITH
    UserNode "*" --> "*" TagNode : INTERESTED_IN
    UserNode "*" --> "*" UserNode : FOLLOWS
```

**Hình 4.7. Sơ đồ lớp miền và quan hệ**

### 4.8.2. Ghi chú mô hình miền

- `User`, `Event`, `Note` là lớp tài liệu MongoDB. `Settings`, `Recurrence`, `Reminder`, `ChecklistItem` là lớp lồng nhau, không có collection riêng.
- `Event.userId` và `Note.userId` là `String`, không phải `ObjectId`. Quan hệ với `User` là tham chiếu mềm, không có ràng buộc khoá ngoại.
- `Note.eventId` là tham chiếu mềm, có thể null.
- `UserNode`, `EventNode`, `TagNode` là lớp ánh xạ node Neo4j. Chúng không được lưu trong MongoDB.
- Bốn lớp Cassandra (`ActivityLog`, `ActivityByAction`, `LoginLog`, `DailyActivityStat`) ánh xạ trực tiếp bốn bảng, không tham gia sơ đồ lớp nghiệp vụ.

## 4.9. Thiết kế bảo mật

### 4.9.1. Xác thực JWT

- `JwtService` tạo khoá HMAC bằng cách băm SHA-256 chuỗi `JWT_SECRET`, sau đó dùng `Keys.hmacShaKeyFor`.
- Token có `subject=userId`, claim `role`, thời điểm phát hành và hạn `JWT_TTL_SECONDS`, mặc định 86.400 giây.
- `JwtAuthFilter` đọc header `Authorization: Bearer <token>`, xác minh chữ ký, lấy `userId`, rồi so với giá trị `session:{token}` trong Redis. Chỉ khi hai giá trị bằng nhau mới gán quyền.
- Nhờ kiểm tra Redis, đăng xuất có hiệu lực ngay. Token còn hạn nhưng phiên đã xoá thì bị từ chối.
- Token thiếu hoặc phiên không hợp lệ trả 401 JSON `{"error":"Thiếu token hoặc phiên không hợp lệ"}`.

### 4.9.2. Phân quyền

- Có hai role: `USER` và `ADMIN`. Đăng ký mới luôn tạo `USER`.
- `StartupRunner` tạo tài khoản quản trị nếu chưa có, dùng `ADMIN_USERNAME` và `ADMIN_PASSWORD`.
- `/api/admin/**` yêu cầu `ROLE_ADMIN`. Tài khoản `USER` nhận 403 JSON `{"error":"Không có quyền truy cập"}`.
- Công khai: `/api/health`, `/api/auth/register`, `/api/auth/login`, `/api/auth/otp/**`, `GET /api/leaderboard`, `/ws`.
- Các đường dẫn còn lại yêu cầu đăng nhập.

### 4.9.3. Mật khẩu và cấu hình

- Mật khẩu băm bằng `BCryptPasswordEncoder`. Không lưu mật khẩu gốc.
- `passwordHash` có `@JsonInclude(NON_NULL)`. `/api/auth/me` đặt trường này bằng null trước khi trả.
- CORS cho phép mọi origin trong môi trường phát triển. CSRF tắt vì API dùng token, không dùng cookie phiên.
- Session Spring ở chế độ `STATELESS`. Không tạo `HttpSession`.

**Bảng 4.13. Kiểm soát bảo mật**

| Mã | Kiểm soát | Cài đặt |
|---|---|---|
| SEC-01 | Băm mật khẩu | BCrypt, cost mặc định của Spring Security |
| SEC-02 | Token | JWT HS256, hạn 86.400 giây |
| SEC-03 | Kiểm tra phiên | Redis `session:{token}` phải khớp `userId` |
| SEC-04 | Phân quyền | `USER` và `ADMIN`; `/api/admin/**` chỉ `ADMIN` |
| SEC-05 | Ẩn dữ liệu nhạy cảm | `passwordHash` không trả trong JSON |
| SEC-06 | Bí mật cấu hình | `JWT_SECRET`, `ADMIN_PASSWORD` đọc từ biến môi trường |
| SEC-07 | Cô lập dữ liệu | Mọi truy vấn sự kiện, ghi chú đều lọc theo `userId` |

## 4.10. Thiết kế triển khai

### 4.10.1. Thành phần triển khai

`docker-compose.yml` khai báo 4 CSDL. Backend và frontend chạy ngoài compose bằng lệnh. Đây là hiện trạng mã nguồn; tài liệu không thêm dịch vụ vào compose.

**Bảng 4.14. Dịch vụ và cổng**

| Dịch vụ | Cách chạy | Cổng | Ghi chú |
|---|---|---|---|
| MongoDB 7 | `docker compose up -d mongodb` | 27017 | Container `sr_mongodb`, volume `mongo_data` |
| Redis 7 | `docker compose up -d redis` | 6379 | Container `sr_redis`, bật `appendonly`, volume `redis_data` |
| Cassandra 4.1 | `docker compose up -d cassandra` | 9042 | Container `sr_cassandra`, DC `datacenter1`, heap 512 MB |
| Neo4j 5 | `docker compose up -d neo4j` | 7474, 7687 | Container `sr_neo4j`, APOC bật, volume `neo4j_data` |
| Backend Spring Boot | `java -jar target/nosql-schedule-0.0.1-SNAPSHOT.jar` | 3001 | Biến `SERVER_PORT=3001`; WebSocket `/ws` |
| Frontend React/Vite | `npm run dev` | 5173 | Proxy `/api` sang `http://localhost:3001` |

Lệnh chạy:

```bash
# 1. Bốn CSDL
docker compose up -d

# 2. Index, TTL
docker exec -i sr_mongodb mongosh schedule_reminder < scripts/mongo-indexes.js
docker exec -i sr_cassandra cqlsh < scripts/cassandra-ttl.cql

# 3. Backend
cd backend-java
mvn -q -DskipTests package
SERVER_PORT=3001 java -jar target/nosql-schedule-0.0.1-SNAPSHOT.jar

# 4. Frontend
cd ../frontend
npm install
npm run dev
```

### 4.10.2. Script vận hành

**Bảng 4.15. Ba script vận hành**

| Script | Việc làm | Cách gọi |
|---|---|---|
| `scripts/mongo-indexes.js` | Tạo 12 index nghiệp vụ, tổng 15 index với `_id_` | `docker exec -i sr_mongodb mongosh schedule_reminder < scripts/mongo-indexes.js` |
| `scripts/cassandra-ttl.cql` | Đặt TTL 7.776.000 giây cho 3 bảng log | `docker exec -i sr_cassandra cqlsh < scripts/cassandra-ttl.cql` |
| `scripts/db-admin.sh` | Sao lưu, khôi phục, xuất, nhập 4 CSDL | `bash scripts/db-admin.sh <action> <db>` hoặc qua 4 endpoint admin |

`db-admin.sh` dùng `mongodump`/`mongorestore`, RDB của Redis, `nodetool snapshot` và `COPY` của Cassandra, APOC export/import của Neo4j. Kết quả ghi vào `backups/<db>/`. Endpoint admin chạy script với thời gian tối đa 180 giây.

### 4.10.3. Luồng khởi động

1. Docker Compose dựng 4 container.
2. Script index và TTL chạy một lần trên máy mới.
3. Backend khởi động, `StartupRunner` kiểm tra 4 kết nối và ghi log `[BOOTSTRAP] Database status`.
4. `StartupRunner` tạo constraint Neo4j và tài khoản `ADMIN` nếu chưa có.
5. Frontend khởi động, Vite proxy `/api` sang cổng 3001.
6. Cron nhắc nhở bắt đầu sau 30 giây, chạy mỗi 60 giây.

## 4.11. Ma trận AP → thiết kế

**Bảng 4.16. Ma trận 23 AP → thiết kế**

| AP | Mục đích | CSDL | Cấu trúc cụm | Khoá hoặc index dùng | Thao tác | Tần suất ước tính |
|---|---|---|---|---|---|---|
| AP-01 | Đọc danh sách sự kiện qua cache | Redis, MongoDB | `cache:events:{userId}`; collection `events` | Key `cache:events:{userId}`; index `userId_1_startAt_1` | Đọc | Mỗi lần mở tab Lịch trình |
| AP-02 | Lọc và tìm sự kiện | MongoDB | Collection `events` | `userId_1_startAt_1`, `tags_1`, `title_text_description_text` | Đọc | Khi người dùng lọc hoặc tìm |
| AP-03 | Đếm sự kiện theo trạng thái và ưu tiên | MongoDB | Collection `events`, pipeline `$group` | `userId_1` | Đọc | Khi gọi API thống kê |
| AP-04 | Đọc một sự kiện theo id | MongoDB | Collection `events` | `_id_`, `userId_1` | Đọc | Khi mở chi tiết |
| AP-05 | Tạo sự kiện, nhắc nhở và tag | MongoDB, Redis, Neo4j, Cassandra | `events`; `reminders:due`; `reminder:payload:{id}`; node `Event`, `Tag`; bảng `activity_logs` | `_id_`; zset score `runAt`; `event_id_unique`, `tag_name_unique`; partition `(user_id, year_month)` | Ghi | Khi bấm Thêm sự kiện |
| AP-06 | Sửa sự kiện, thay nhắc nhở và tag | MongoDB, Redis, Neo4j, Cassandra | `events`; zset và payload; node `Event`, `Tag`; `activity_logs` | `_id_`; zset score; `event_id_unique`; partition `(user_id, year_month)` | Ghi | Khi gọi PUT sự kiện |
| AP-07 | Hoàn thành sự kiện và cộng điểm | MongoDB, Redis, Cassandra | `events`; zset `leaderboard:productivity`; `activity_logs` | `_id_`; member `userId`; partition `(user_id, year_month)` | Ghi | Khi bấm Hoàn thành |
| AP-08 | Xoá sự kiện, huỷ nhắc và xoá node | MongoDB, Redis, Neo4j, Cassandra | `events`; cache, zset, payload; node `Event`; `activity_logs` | `_id_`; key cache; `event_id_unique`; partition `(user_id, year_month)` | Ghi | Khi bấm Xoá |
| AP-09 | Danh sách và lọc ghi chú | MongoDB | Collection `notes` | `userId_1`, `tags_1`, `eventId_1`, `title_text_content_text` | Đọc | Mỗi lần mở tab Ghi chú |
| AP-10 | Tạo ghi chú | MongoDB, Cassandra | `notes`; `activity_logs` | `_id_`; partition `(user_id, year_month)` | Ghi | Khi lưu ghi chú |
| AP-11 | Sửa hoặc xoá ghi chú | MongoDB | Collection `notes` | `_id_`, `userId_1` | Ghi | Khi gọi PUT hoặc DELETE ghi chú |
| AP-12 | Đăng ký tài khoản | MongoDB, Neo4j, Cassandra | `users`; node `User`; `activity_logs` | `username_1`, `email_1` unique; `user_id_unique`; partition `(user_id, year_month)` | Ghi | Khi đăng ký |
| AP-13 | Đăng nhập và tạo phiên | MongoDB, Redis, Cassandra, Neo4j | `users`; `session:{token}`; `login_logs`; `activity_logs`; node `User` | `username_1`, `email_1`; key session; partition `user_id`; `user_id_unique` | Đọc và ghi | Mỗi lần đăng nhập |
| AP-14 | Sinh và kiểm tra OTP | Redis | Key `otp:{email}` | Key `otp:{email}`, TTL 300 giây | Đọc và ghi | Khi dùng OTP |
| AP-15 | Lịch sử hoạt động theo tháng | Cassandra | Bảng `activity_logs` | Partition `(user_id, year_month)`, clustering `event_time DESC, action ASC` | Đọc | Mỗi lần mở tab Lịch sử |
| AP-16 | Lịch sử theo loại hành động | Cassandra | Bảng `activity_by_action` | Partition `(user_id, action)`, clustering `year_month DESC, event_time DESC` | Đọc | Khi lọc hành động |
| AP-17 | Đếm hoạt động theo ngày | Cassandra | Bảng `daily_activity_stats` | Partition `user_id`, clustering `day, action` | Đọc | Mỗi lần mở tab Lịch sử |
| AP-18 | Đọc bảng xếp hạng và tên hiển thị | Redis, MongoDB, Neo4j | Zset `leaderboard:productivity`; `users`; node `User` | Member `userId`; `_id_`; `user_id_unique` | Đọc | Mỗi lần mở tab Xếp hạng |
| AP-19 | Gợi ý sự kiện theo sở thích | Neo4j | Node `User`, `Tag`, `Event`; quan hệ `INTERESTED_IN`, `TAGGED_WITH`, `CREATED` | `user_id_unique`, `event_id_unique`, `tag_name_unique` | Đọc | Mỗi lần mở tab Gợi ý |
| AP-20 | Người dùng cùng sở thích | Neo4j | Node `User`, `Tag`; quan hệ `INTERESTED_IN` hai chiều | `user_id_unique`, `tag_name_unique` | Đọc | Mỗi lần mở tab Gợi ý |
| AP-21 | Sự kiện chia sẻ tag | Neo4j | Node `Event`, `Tag`; quan hệ `TAGGED_WITH` hai chiều | `event_id_unique`, `tag_name_unique` | Đọc | Khi gọi API sự kiện liên quan |
| AP-22 | Đường kết nối ngắn nhất | Neo4j | Node `User`; quan hệ `FOLLOWS` | `user_id_unique`; `shortestPath` tối đa 3 bước | Đọc | Khi gọi API kết nối |
| AP-23 | Quét nhắc nhở đến hạn | Redis, Cassandra | Zset `reminders:due`; payload; lock; `activity_logs` | Score `epoch ms`; key lock; partition `(user_id, year_month)` | Đọc và ghi | Mỗi 60 giây |

Không có ô trống. Mỗi AP ánh xạ tới ít nhất một cấu trúc cụm và một khoá hoặc index.

## 4.12. Truy vết thiết kế

**Bảng 4.17. Truy vết FR → AP → thành phần thiết kế**

| FR | Tên yêu cầu | AP | Thành phần thiết kế | Mục |
|---|---|---|---|---|
| FR-01 | Đăng ký tài khoản | AP-12 | `AuthService.register`; `users`; node `User`; `activity_logs` | 4.2, 4.3, 4.6, 4.9 |
| FR-02 | Đăng nhập, phiên, đăng xuất | AP-13 | `AuthService`; `JwtService`; `session:{token}`; `login_logs` | 4.2, 4.3, 4.4, 4.5, 4.9 |
| FR-03 | Sinh và kiểm tra OTP | AP-14 | `AuthService.requestOtp`, `verifyOtp`; `otp:{email}` | 4.2, 4.4 |
| FR-04 | Xem, lọc, tìm sự kiện | AP-01, AP-02 | `EventService.list`; `events`; 4 index; cache 120 giây | 4.3, 4.4, 4.8 |
| FR-05 | Xem chi tiết sự kiện | AP-04 | `EventService.get`; `events` theo `_id` và `userId` | 4.2, 4.3 |
| FR-06 | Tạo sự kiện, nhắc nhở, tag | AP-05, AP-23 | `EventService.create`; `ReminderService`; 4 CSDL | 4.3, 4.4, 4.5, 4.6, 4.7 |
| FR-07 | Sửa sự kiện | AP-06 | `EventService.update`; thay nhắc nhở và `TAGGED_WITH` | 4.3, 4.4, 4.5, 4.6 |
| FR-08 | Hoàn thành và cộng điểm | AP-07, AP-18 | `EventService.complete`; `findAndModify`; `ZINCRBY` | 4.3, 4.4, 4.5, 4.7 |
| FR-09 | Xoá sự kiện | AP-08 | `EventService.delete`; cache, zset, `DETACH DELETE` | 4.3, 4.4, 4.6 |
| FR-10 | Quản lý ghi chú | AP-09, AP-10, AP-11 | `NoteService`; `notes`; 4 index; log khi tạo | 4.2, 4.3, 4.5, 4.8 |
| FR-11 | Thống kê sự kiện | AP-03 | `EventService.stats`; aggregate `$group` | 4.2, 4.3 |
| FR-12 | Lịch sử và đếm theo ngày | AP-15, AP-16, AP-17 | `CassandraService`; 3 bảng log và counter | 4.2, 4.5 |
| FR-13 | Bảng xếp hạng | AP-18 | `LeaderboardService`; zset; `users`; node `User` dự phòng | 4.2, 4.3, 4.4, 4.6 |
| FR-14 | Gợi ý và kết nối | AP-19, AP-20, AP-21, AP-22 | `GraphService`; 4 quan hệ; 4 Cypher | 4.2, 4.6 |
| FR-15 | Nhắc nhở tự động | AP-23 | `ReminderService`; cron 60 giây; lock; payload; log | 4.4, 4.5, 4.7 |

Mọi FR đều có ít nhất một AP và một mục thiết kế. Không có FR thiếu thiết kế.

## Ghi chú định dạng HUIT

Khi xuất tài liệu này sang DOCX, áp các thông số sau:

- Khổ giấy A4 (210 × 297 mm), in một mặt.
- Lề trên 2,5 cm, lề dưới 2,5 cm, lề trái 3,0 cm, lề phải 2,0 cm.
- Font Times New Roman 13, giãn dòng 1,5, căn đều hai bên.
- Tên chương dùng Heading 1, cỡ 14, in đậm, chữ hoa, căn trái, không thụt đầu dòng.
- Chú thích bảng nằm trên bảng, dạng "Bảng 4.x".
- Chú thích hình nằm dưới hình, dạng "Hình 4.x".
- Đánh số trang ở footer giữa. Phần mở đầu dùng i, ii, iii. Phần nội dung dùng 1, 2, 3.
- Tối đa 150 trang cho phần nội dung.
- Không dùng header.
- Tài liệu tham khảo theo chuẩn IEEE.
