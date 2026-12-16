# CHƯƠNG 4. THIẾT KẾ PHẦN MỀM (SDS)

Chương này trình bày kiến trúc bốn tầng, thiết kế lược đồ cho bốn cơ sở dữ liệu NoSQL, các luồng xử lý chính và mô hình dữ liệu. Cuối chương là bảng ánh xạ 23 mẫu truy cập sang cấu trúc lưu trữ vật lý.

## 4.1. Kiến trúc tổng thể

Hệ thống gồm bốn tầng, minh hoạ ở Hình 4.1. Tầng giao diện là ứng dụng React gọi API qua tiền tố `/api` và kết nối WebSocket `/ws`. Tầng HTTP gồm bộ lọc xác thực JWT, các REST Controller và bộ phát thông báo. Tầng nghiệp vụ chứa các service xử lý sự kiện, ghi chú, xếp hạng, nhắc nhở. Tầng truy cập dữ liệu gồm repository MongoDB, `StringRedisTemplate`, `CqlSession` và `Neo4jClient`.

```mermaid
flowchart LR
    subgraph T1["Tầng 1 - Giao diện: React + Vite"]
        UI["Đăng nhập, Lịch trình, Ghi chú, Gợi ý, Lịch sử, Xếp hạng"]
        APIJS["services/api.js gọi /api và gắn Bearer token"]
        UI --> APIJS
    end
    subgraph T2["Tầng 2 - HTTP và bảo mật: Spring Boot"]
        SEC["JwtAuthFilter + SecurityConfig"]
        CTRL["REST Controller + WebSocket /ws"]
        SEC --> CTRL
    end
    subgraph T3["Tầng 3 - Nghiệp vụ"]
        SVC["AuthService, EventService, NoteService, LeaderboardService"]
        SVC2["RedisService, CassandraService, GraphService, ReminderService"]
        SVC --> SVC2
    end
    subgraph T4["Tầng 4 - Truy cập dữ liệu"]
        REPO["Mongo Repository"]
        REDIS["StringRedisTemplate"]
        CASS["CqlSession"]
        NEO["Neo4jClient"]
    end
    subgraph DB["Bốn CSDL NoSQL"]
        M[("MongoDB<br/>users, events, notes")]
        R[("Redis<br/>session, cache, nhắc, điểm")]
        C[("Cassandra<br/>bảng log")]
        N[("Neo4j<br/>User, Event, Tag")]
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
```

**Hình 4.1. Kiến trúc bốn tầng của hệ thống**

Bốn cơ sở dữ liệu chia vai theo đặc điểm truy cập, tóm tắt ở Bảng 4.1. Mỗi CSDL chỉ giữ loại dữ liệu phù hợp với thế mạnh của nó.

**Bảng 4.1. Vai trò và dữ liệu chính của bốn CSDL**

| CSDL | Dữ liệu chính | Lý do dùng trong hệ thống |
|---|---|---|
| MongoDB | `users`, `events`, `notes` | Tài liệu lồng nhau khớp với sự kiện có nhắc nhở, checklist và nhãn; có chỉ mục ghép và tìm kiếm toàn văn. |
| Redis | Phiên, OTP, cache, hàng đợi nhắc, bảng điểm, khoá cron | Cấu trúc key-value và sorted set có TTL, cộng điểm bằng `ZINCRBY` và quét nhắc theo mốc thời gian. |
| Cassandra | `activity_logs`, `activity_by_action`, `login_logs`, `daily_activity_stats` | Ghi nối tiếp nhanh, đọc theo phân vùng tháng hoặc hành động; có TTL 90 ngày và cột counter. |
| Neo4j | Nút `User`, `Event`, `Tag` và bốn loại quan hệ | Duyệt nhiều bước cho gợi ý theo nhãn chung và tìm đường kết nối bằng `shortestPath`. |

## 4.2. Tổ chức mã nguồn và nguyên tắc xử lý

Backend Java nằm trong package `vn.duy.nosqlschedule`, chia thành `config`, `domain`, `repository`, `security`, `service` và `web`. Gói `domain` tách theo bốn CSDL. Gói `repository` chỉ chứa repository MongoDB, còn ba CSDL còn lại được gọi qua service tương ứng.

Mã nguồn theo ba nguyên tắc. Controller lấy `userId` từ đối tượng xác thực rồi giao việc cho service; mọi truy vấn cá nhân trên MongoDB đều lọc theo `userId`. Thao tác ghi cập nhật MongoDB trước, sau đó mới gọi Redis, Neo4j và Cassandra. Lỗi ở Neo4j hoặc Cassandra chỉ ghi cảnh báo để không làm hỏng dữ liệu gốc trong MongoDB.

## 4.3. Thiết kế dữ liệu MongoDB

Cơ sở dữ liệu `schedule_reminder` có ba collection là `users`, `events` và `notes`, cấu trúc ở Bảng 4.2. Các phần phụ thuộc chặt như cấu hình cá nhân, quy tắc lặp, danh sách nhắc và checklist được nhúng vào tài liệu cha. Liên kết giữa ba collection dùng tham chiếu mềm dạng chuỗi `userId` và `eventId`.

**Bảng 4.2. Cấu trúc ba collection trong MongoDB**

| Collection | Trường chính | Kiểu, ràng buộc và phần nhúng |
|---|---|---|
| `users` | `_id`, `username`, `email`, `passwordHash`, `fullName`, `avatarUrl`, `timezone`, `tags`, `role`, `createdAt`, `updatedAt` | `username` và `email` unique; `passwordHash` băm BCrypt và ẩn khi trả JSON; `role` mặc định `USER`; nhúng `settings` gồm `theme`, `reminderChannels`, `dailyDigest`. |
| `events` | `_id`, `userId`, `title`, `description`, `location`, `startAt`, `endAt`, `allDay`, `categoryId`, `tags`, `priority`, `status`, `attachments`, `createdAt`, `updatedAt` | `userId` là chuỗi hex của `users._id`; `priority` nhận `low`, `medium`, `high`; `status` nhận `pending`, `done`, `cancelled`; nhúng `recurrence`, `reminders[]` và `checklist[]`. |
| `notes` | `_id`, `userId`, `eventId`, `title`, `content`, `mood`, `tags`, `pinned`, `images`, `createdAt`, `updatedAt` | `userId` bắt buộc; `eventId` có thể `null`; `pinned` mặc định `false`. |

Tài liệu sự kiện chứa mảng nhắc nhở và checklist được nhúng trực tiếp, như ví dụ sau:

```json
{
  "_id": "6750b2c3d4e5f60123456789",
  "userId": "6750a1b2c3d4e5f601234567",
  "title": "Họp nhóm đồ án",
  "startAt": "2026-12-12T01:00:00Z",
  "endAt": "2026-12-12T03:00:00Z",
  "tags": ["đồ án", "họp"],
  "priority": "high",
  "status": "pending",
  "recurrence": { "rule": "none", "until": null },
  "reminders": [{ "minutesBefore": 30, "channel": "push", "sent": false }],
  "checklist": [{ "text": "Mang bản in", "done": true }]
}
```

Hệ thống tắt tự tạo chỉ mục trong Spring Data và tạo 12 chỉ mục nghiệp vụ bằng mã khởi tạo, cùng 3 chỉ mục `_id_` mặc định. Bảng 4.3 liệt kê 15 chỉ mục và mẫu truy cập mà chúng phục vụ.

**Bảng 4.3. Danh sách 15 chỉ mục trên MongoDB**

| Collection | Tên chỉ mục | Trường và loại | AP phục vụ |
|---|---|---|---|
| `users` | `_id_` | `_id`, mặc định | AP-13, AP-18 |
| `users` | `username_1` | `username`, unique | AP-12, AP-13 |
| `users` | `email_1` | `email`, unique | AP-12, AP-13 |
| `events` | `_id_` | `_id`, mặc định | AP-04, AP-06, AP-07, AP-08 |
| `events` | `userId_1` | `userId`, đơn | AP-02, AP-03 |
| `events` | `startAt_1` | `startAt`, đơn | AP-02 |
| `events` | `categoryId_1` | `categoryId`, đơn | Dự phòng cho AP-02 |
| `events` | `tags_1` | `tags`, multikey | AP-02 |
| `events` | `userId_1_startAt_1` | `userId`, `startAt`, ghép | AP-01, AP-02 |
| `events` | `title_text_description_text` | `title`, `description`, text | AP-02 |
| `notes` | `_id_` | `_id`, mặc định | AP-11 |
| `notes` | `userId_1` | `userId`, đơn | AP-09 |
| `notes` | `eventId_1` | `eventId`, đơn | AP-09 |
| `notes` | `tags_1` | `tags`, multikey | AP-09 |
| `notes` | `title_text_content_text` | `title`, `content`, text | AP-09 |

## 4.4. Thiết kế Redis

Redis lưu dữ liệu tạm theo tám mẫu khoá ở Bảng 4.4. Khoá phiên và OTP tự huỷ bằng TTL. Cache danh sách chỉ dùng cho truy vấn không lọc và bị xoá ngay khi sự kiện thay đổi. Khoá `lock:job:reminder-job` dùng lệnh `SET NX EX 25` để ngăn hai chu kỳ cron chạy chồng lấn.

**Bảng 4.4. Các mẫu khoá dữ liệu trên Redis**

| Mẫu khoá | Kiểu | TTL | Nội dung và cách dùng |
|---|---|---|---|
| `session:{token}` | String | 86.400 giây | Lưu `userId` khi đăng nhập; bộ lọc JWT kiểm tra mỗi yêu cầu; đăng xuất xoá khoá. |
| `otp:{email}` | String | 300 giây | Mã OTP 6 chữ số; xoá sau khi xác minh đúng. |
| `cache:events:{userId}` | String JSON | 120 giây | Danh sách sự kiện không lọc theo kiểu cache-aside; xoá khi sự kiện thay đổi. |
| `cache:user:{id}` | String JSON | 300 giây | Hồ sơ người dùng dùng ở bước nạp dữ liệu mẫu, không đọc lúc chạy. |
| `reminders:due` | Sorted Set | Không | Phần tử là mã nhắc, điểm là mốc thời gian đến hạn; cron lấy phần tử đến hạn rồi xoá. |
| `reminder:payload:{id}` | String JSON | 7 ngày | Lưu `eventId`, `userId`, `title`, `channel`, `minutesBefore`; xoá sau khi gửi. |
| `leaderboard:productivity` | Sorted Set | Không | Phần tử là `userId`, điểm là điểm năng suất; tăng bằng `ZINCRBY`, đọc bằng `ZREVRANGE`. |
| `lock:job:reminder-job` | String | 25 giây | Khoá phân tán bằng `SET NX EX` cho chu kỳ quét nhắc nhở. |

## 4.5. Thiết kế Cassandra

Keyspace `schedule_reminder` dùng `SimpleStrategy` với hệ số sao chép 1 và mức nhất quán `LOCAL_QUORUM`. Bốn bảng thiết kế phi chuẩn hoá theo mẫu đọc, chi tiết ở Bảng 4.5. Bảng `activity_logs` gom phân vùng tháng để giới hạn kích thước phân vùng. Bảng `activity_by_action` tách phân vùng theo hành động để lọc nhanh. Bảng `daily_activity_stats` dùng cột counter và không đặt TTL để giữ số liệu dài hạn sau khi log chi tiết hết hạn.

**Bảng 4.5. Thiết kế bốn bảng trên Cassandra**

| Tên bảng | Partition key | Clustering key | Cột chính | Mục đích |
|---|---|---|---|---|
| `activity_logs` | `(user_id, year_month)` | `event_time DESC, action ASC` | `target_id`, `metadata`, TTL 90 ngày | Lịch sử hoạt động theo tháng |
| `activity_by_action` | `(user_id, action)` | `year_month DESC, event_time DESC` | `target_id`, `metadata`, TTL 90 ngày | Lọc lịch sử theo loại hành động |
| `login_logs` | `user_id` | `login_date DESC, event_time DESC` | `ip`, `device`, `success`, TTL 90 ngày | Lịch sử đăng nhập |
| `daily_activity_stats` | `user_id` | `day, action` | `total` kiểu counter, không TTL | Đếm hoạt động theo ngày |

```sql
CREATE TABLE schedule_reminder.activity_logs (
  user_id text, year_month text, event_time timestamp,
  action text, target_id text, metadata text,
  PRIMARY KEY ((user_id, year_month), event_time, action)
) WITH CLUSTERING ORDER BY (event_time DESC, action ASC)
  AND default_time_to_live = 7776000;
```

## 4.6. Thiết kế Neo4j

Đồ thị có ba nhãn nút và bốn loại quan hệ có hướng, chi tiết ở Bảng 4.6. Ba ràng buộc duy nhất trên `id` của nút `User`, `Event` và `name` của nút `Tag` được tạo lúc khởi động. Neo4j chỉ giữ bản sao quan hệ nên lỗi đồng bộ tạm thời không làm mất sự kiện trong MongoDB.

**Bảng 4.6. Mô hình nút và quan hệ trên Neo4j**

| Thành phần | Thuộc tính | Ý nghĩa xử lý |
|---|---|---|
| Nút `User` | `id`, `username`, `fullName` | Ràng buộc unique trên `id`, chỉ mục trên `username`. |
| Nút `Event` | `id`, `title`, `startAt` | Ràng buộc unique trên `id`. |
| Nút `Tag` | `name` | Ràng buộc unique trên `name`. |
| `CREATED` | `(:User)-[:CREATED]->(:Event)` | Tạo hoặc cập nhật khi ghi sự kiện. |
| `TAGGED_WITH` | `(:Event)-[:TAGGED_WITH]->(:Tag)` | Gán nhãn và thay thế nhãn khi sửa sự kiện. |
| `INTERESTED_IN` | `(:User)-[:INTERESTED_IN]->(:Tag)` | Lưu nhãn quan tâm của người dùng. |
| `FOLLOWS` | `(:User)-[:FOLLOWS]->(:User)` | Lưu quan hệ theo dõi giữa hai người dùng. |

## 4.7. Luồng xử lý chính

Luồng tạo sự kiện phối hợp cả bốn CSDL, minh hoạ ở Hình 4.2. Backend ghi MongoDB trước, sau đó xoá cache và đẩy nhắc vào Redis, đồng bộ đồ thị Neo4j, ghi log Cassandra và phát thông điệp WebSocket. Lỗi ở Neo4j được ghi cảnh báo rồi bỏ qua.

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
    F->>E: POST /api/events kèm token
    E->>S: create(userId, body)
    S->>M: save(Event status=pending)
    M-->>S: Event có _id
    S->>R: Xoá cache và ZADD reminders:due
    S->>N: MERGE Event, Tag và quan hệ
    alt Neo4j lỗi
        N-->>S: Exception
        S->>S: Ghi cảnh báo, bỏ qua
    end
    S->>C: Ghi activity_logs và tăng counter
    S->>W: Phát event_created
    S-->>E: Event
    E-->>F: HTTP 201 kèm Event
```

**Hình 4.2. Luồng tạo sự kiện đồng bộ bốn CSDL**

Luồng hoàn thành sự kiện dùng một lệnh cập nhật nguyên tử trên MongoDB với điều kiện `_id`, `userId` và `status != done`. Nếu sự kiện đã ở trạng thái `done`, API trả `points = 0` và cờ `alreadyDone`. Khi cập nhật thành công, backend xoá cache, cộng điểm bằng `ZINCRBY` vào `leaderboard:productivity`, ghi log và phát WebSocket.

## 4.8. Mô hình dữ liệu

Hình 4.3 thể hiện ba tài liệu chính `User`, `Event`, `Note`, các lớp nhúng `Settings`, `Recurrence`, `Reminder`, `ChecklistItem` và ba nút đồ thị. Các lớp ánh xạ bảng Cassandra lưu phẳng theo cột nên không có quan hệ miền trong hình này.

```mermaid
classDiagram
    direction LR
    class User {
        +String id
        +String username
        +String email
        +String fullName
        +Settings settings
        +List~String~ tags
        +String role
    }
    class Settings {
        +String theme
        +List~String~ reminderChannels
        +Boolean dailyDigest
    }
    class Event {
        +String id
        +String userId
        +String title
        +Instant startAt
        +Instant endAt
        +List~String~ tags
        +String priority
        +String status
        +Recurrence recurrence
        +List~Reminder~ reminders
        +List~ChecklistItem~ checklist
    }
    class Recurrence {
        +String rule
        +Instant until
    }
    class Reminder {
        +Integer minutesBefore
        +String channel
        +Boolean sent
    }
    class ChecklistItem {
        +String text
        +Boolean done
    }
    class Note {
        +String id
        +String userId
        +String eventId
        +String title
        +String content
        +List~String~ tags
        +Boolean pinned
    }
    class UserNode {
        +String id
        +String username
    }
    class EventNode {
        +String id
        +String title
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

**Hình 4.3. Mô hình dữ liệu và quan hệ giữa các thực thể**

## 4.9. Ánh xạ mẫu truy cập sang thiết kế

Bảng 4.7 ánh xạ 23 mẫu truy cập ở Chương 3 sang cấu trúc vật lý, khoá và chỉ mục cụ thể trên bốn CSDL.

**Bảng 4.7. Ma trận ánh xạ 23 AP sang thành phần lưu trữ vật lý**

| AP | CSDL | Cấu trúc lưu trữ | Khoá và chỉ mục sử dụng | Thao tác |
|---|---|---|---|---|
| AP-01 | Redis, MongoDB | `cache:events:{userId}`; `events` | Khoá cache; `userId_1_startAt_1` | Đọc |
| AP-02 | MongoDB | `events` | `userId_1_startAt_1`, `tags_1`, text index | Đọc |
| AP-03 | MongoDB | `events` gom nhóm | `userId_1` | Đọc |
| AP-04 | MongoDB | `events` | `_id_`, `userId_1` | Đọc |
| AP-05 | Cả bốn CSDL | `events`; sorted set; nút `Event`, `Tag`; `activity_logs` | `_id_`; điểm là thời gian nhắc; `event_id_unique`; phân vùng `(user_id, year_month)` | Ghi |
| AP-06 | Cả bốn CSDL | `events`; sorted set; nút `Event`, `Tag`; `activity_logs` | `_id_`; sorted set; `event_id_unique`; phân vùng tháng | Ghi |
| AP-07 | Mongo, Redis, Cassandra | `events`; `leaderboard:productivity`; `activity_logs` | `_id_`; phần tử là `userId`; phân vùng tháng | Ghi |
| AP-08 | Cả bốn CSDL | `events`; cache và sorted set; nút `Event`; `activity_logs` | `_id_`; khoá cache; `event_id_unique`; phân vùng tháng | Ghi |
| AP-09 | MongoDB | `notes` | `userId_1`, `tags_1`, `eventId_1`, text index | Đọc |
| AP-10 | MongoDB, Cassandra | `notes`; `activity_logs` | `_id_`; phân vùng tháng | Ghi |
| AP-11 | MongoDB | `notes` | `_id_`, `userId_1` | Ghi |
| AP-12 | Mongo, Neo4j, Cassandra | `users`; nút `User`; `activity_logs` | `username_1`, `email_1`; `user_id_unique`; phân vùng tháng | Ghi |
| AP-13 | Cả bốn CSDL | `users`; `session:{token}`; `login_logs`; nút `User` | `username_1`, `email_1`; khoá phiên; phân vùng `user_id` | Đọc, ghi |
| AP-14 | Redis | `otp:{email}` | Khoá OTP với TTL 300 giây | Đọc, ghi |
| AP-15 | Cassandra | `activity_logs` | Phân vùng `(user_id, year_month)`, `event_time DESC` | Đọc |
| AP-16 | Cassandra | `activity_by_action` | Phân vùng `(user_id, action)`, `year_month DESC` | Đọc |
| AP-17 | Cassandra | `daily_activity_stats` | Phân vùng `user_id`, clustering `day, action` | Đọc |
| AP-18 | Redis, Mongo, Neo4j | `leaderboard:productivity`; `users`; nút `User` | Phần tử là `userId`; `_id_`; `user_id_unique` | Đọc |
| AP-19 | Neo4j | `User`, `Tag`, `Event` | `user_id_unique`, `event_id_unique`, `tag_name_unique` | Đọc |
| AP-20 | Neo4j | `User`, `Tag` với `INTERESTED_IN` | `user_id_unique`, `tag_name_unique` | Đọc |
| AP-21 | Neo4j | `Event`, `Tag` với `TAGGED_WITH` | `event_id_unique`, `tag_name_unique` | Đọc |
| AP-22 | Neo4j | `User` với `FOLLOWS` | `user_id_unique`; `shortestPath` tối đa 3 bước | Đọc |
| AP-23 | Redis, Cassandra | `reminders:due`, payload, khoá cron; `activity_logs` | Điểm là mốc đến hạn; khoá lock; phân vùng tháng | Đọc, ghi |

## 4.10. Tổng kết chương 4

Chương này phân vai bốn CSDL theo mẫu truy cập và chốt lược đồ vật lý bám sát 23 mẫu truy cập ở Chương 3. Luồng ghi đi theo thứ tự MongoDB trước, ba CSDL phụ sau.
