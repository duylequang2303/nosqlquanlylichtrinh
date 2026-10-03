# Kế hoạch Đồ án - Ứng dụng Quản lý Lịch trình Cá nhân & Nhắc nhở

> Học phần: **Dữ liệu NoSQL**
> Hướng đồ án: **Xây dựng ứng dụng hoàn toàn NoSQL** (không dùng CSDL quan hệ làm nền tảng chính)

---

## 1. Mục tiêu và phạm vi

- Xây dựng ứng dụng web quản lý lịch trình cá nhân: tạo/sửa/xóa sự kiện, nhắc nhở theo thời gian, ghi chú, gợi ý thông minh.
- Sử dụng **4 loại CSDL NoSQL**, mỗi loại đảm nhiệm một vai trò rõ ràng:
  - **MongoDB** - Document database: dữ liệu nghiệp vụ chính.
  - **Redis** - Key-value store: cache, session, OTP, hàng đợi nhắc nhở, leaderboard.
  - **Cassandra** - Column-family store: log hoạt động / lịch sử / time-series.
  - **Neo4j** - Graph database: quan hệ người dùng - sự kiện - tag, gợi ý & kết nối.
- Xử lý **>= 4 loại dữ liệu khác nhau**: document, key-value, time-series/column, graph.
- Bổ sung tài liệu **SRS**, **SDS/Database Model**, kiểm thử và báo cáo.

## 2. Kiến trúc hệ thống

```mermaid
graph TD
    A["Frontend React (Vite, port 5173)"] -->|"/api (reverse proxy)"| B["Backend Node.js/Express (port 3001)"]
    B --> C["MongoDB - du lieu chinh"]
    B --> D["Redis - cache/session/OTP/queue/leaderboard"]
    B --> E["Cassandra - log/lich su/time-series"]
    B --> F["Neo4j - quan he/goi y"]
    B --> G["Cron job - xu ly nhac nho moi phut"]
    G --> D
    G --> E
```

**Luồng dữ liệu tiêu biểu:**
- Tạo sự kiện -> ghi MongoDB -> xóa cache Redis -> tạo node/edge Neo4j -> đẩy nhắc nhở vào Redis sorted set.
- Cron mỗi phút -> lấy nhắc nhở đến hạn từ Redis -> gửi -> ghi log Cassandra.
- Hoàn thành sự kiện -> cộng điểm vào Redis leaderboard -> ghi log Cassandra.

## 3. Thiết kế dữ liệu (Database Model)

### 3.1 MongoDB (document)
| Collection | Mục đích | Trường chính |
|---|---|---|
| `users` | Tài khoản, hồ sơ mở rộng, cài đặt | username, email, passwordHash, settings, tags |
| `events` | Sự kiện lịch trình | title, startAt, endAt, tags, priority, status, recurrence, reminders[], checklist[] |
| `notes` | Ghi chú/nhật ký kèm sự kiện | title, content, eventId, tags, images |

- Có index: `userId+startAt`, text index cho `title/description`.
- Đáp ứng: >= 2 collection, CRUD, lọc/tìm kiếm/sắp xếp/thống kê (aggregation).

### 3.2 Redis (key-value)
| Nhóm key | Kiểu | TTL | Vai trò |
|---|---|---|---|
| `session:*` | string | 1 ngày | Phiên đăng nhập |
| `otp:*` | string | 5 phút | Mã OTP |
| `cache:events:*` | string(JSON) | 2 phút | Cache danh sách sự kiện |
| `reminders:due` | sorted set | - | Hàng đợi nhắc nhở (score = timestamp) |
| `leaderboard:productivity` | sorted set | - | Bảng xếp hạng năng suất |

### 3.3 Cassandra (column-family)
Keyspace: `schedule_reminder`
| Table | Partition key | Clustering key | Mục đích |
|---|---|---|---|
| `activity_logs` | `(user_id, year_month)` | `event_time`, `action` | Log hành động theo user/tháng |
| `login_logs` | `user_id` | `login_date`, `event_time` | Lịch sử đăng nhập |
| `daily_activity_stats` | `user_id` | `day`, `action` | Thống kê theo ngày (counter) |

- Truy vấn: theo user + tháng, theo loại hành động, thống kê theo ngày.

### 3.4 Neo4j (graph)
- **Node:** `User`, `Event`, `Tag`.
- **Quan hệ:** `CREATED` (User->Event), `TAGGED_WITH` (Event->Tag), `INTERESTED_IN` (User->Tag), `FOLLOWS` (User->User).
- **Truy vấn:** gợi ý sự kiện theo sở thích, người dùng tương tự, sự kiện liên quan, tìm đường kết nối (shortestPath).

## 4. Danh sách API chính

| Nhóm | Endpoint | Mô tả |
|---|---|---|
| Auth | `POST /api/auth/register`, `login`, `logout`, `GET /me` | Xác thực |
| Auth | `POST /api/auth/otp/request`, `otp/verify` | OTP qua Redis |
| Events | `GET/POST/PUT/DELETE /api/events`, `GET /events/stats`, `PATCH /events/:id/complete` | CRUD + thống kê + cache |
| Notes | `GET/POST/PUT/DELETE /api/notes` | Ghi chú |
| Graph | `GET /api/graph/suggest-events`, `similar-users`, `related-events/:id`, `connection/:id`, `POST /graph/interest`, `follow/:id` | Gợi ý |
| Logs | `GET /api/logs/history`, `history/:action`, `daily-stats` | Lịch sử Cassandra |
| Leaderboard | `GET /api/leaderboard`, `GET /api/leaderboard/me` | Xếp hạng |

## 5. Lộ trình theo mốc thời gian

| Tuần | Mốc nộp | Công việc |
|---|---|---|
| 1-4 | - | Khảo sát, chọn đề tài, dựng skeleton, kết nối 4 DB |
| 5 | - | Hoàn thiện chức năng cơ bản (CRUD, auth, cache, log, graph) |
| **6** | **Nộp SRS** | Viết đặc tả yêu cầu chức năng/phi chức năng, use case, actor |
| **7** | **Nộp Database Model** | Hoàn thiện schema 4 CSDL, sơ đồ ER/graph/schema CQL, script seed |
| 8-10 | - | Hoàn thiện UI, kiểm thử, tối ưu, bổ sung tính năng nâng cao |
| **11** | **Báo cáo** | Slide, demo, báo cáo kết quả, báo cáo hoạt động nhóm |

## 6. Phân công nhóm (2-3 người)

| Thành viên | Phụ trách chính |
|---|---|
| SV A | MongoDB (models, CRUD, thống kê), API Events/Notes |
| SV B | Redis + Cron nhắc nhở + Cassandra (log/lịch sử) |
| SV C | Neo4j (graph, gợi ý), Frontend React, tài liệu SRS/SDS |

> Với nhóm 2 người: gộp vai trò Neo4j + Frontend vào 1 người, Redis + Cassandra vào người còn lại.

## 7. Sản phẩm cần nộp

- [ ] Source code (frontend + backend)
- [ ] Script cho từng CSDL: `database/cassandra/schema.cql`, `database/neo4j/seed.cypher`, `backend/scripts/seed-*.js`
- [ ] Tài liệu đặc tả: SRS, SDS/Database Model
- [ ] Tài liệu kiểm thử (test cases + kết quả)
- [ ] Báo cáo kết quả đồ án
- [ ] Báo cáo hoạt động nhóm

## 8. Kiểm thử dự kiến

- Kiểm thử API bằng Postman/curl cho từng nhóm chức năng.
- Kiểm thử tích hợp: tạo sự kiện -> cache invalidate -> nhắc nhở -> log.
- Kiểm thử tải nhẹ với Cassandra (nhiều bản ghi log).
- Kiểm thử truy vấn graph nhiều cấp.

## 9. Rủi ro & giảm thiểu

| Rủi ro | Giảm thiểu |
|---|---|
| 4 DB chạy nặng trên máy yếu | Dùng docker-compose, giới hạn heap Cassandra/Neo4j |
| Mất kết nối DB | Backend khởi động không chặn, log trạng thái từng DB |
| Nhắc nhở trùng lặp khi nhiều instance | Dùng lock Redis (`SET NX EX`) trong cron |
| Thời gian gấp ở tuần 6-7 | Ưu tiên hoàn thành schema + seed trước |
