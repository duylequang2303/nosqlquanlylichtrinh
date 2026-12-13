# 00 — Khảo sát code hiện có

- Ngày khảo sát: 2026-12-11
- Phạm vi: toàn bộ repo `nosqlquanlylichtrinh` (trừ `node_modules`, `.git`)
- Mục đích: đối chiếu code thật với template báo cáo và thang điểm; **chưa viết chương báo cáo, chưa sửa code**
- Nguồn đối chiếu: `de-bai-template-srs-sds.md`, `de-bai-bang-minh-chung.md`, `nosqlquanlylichtrinh.md`

## 1. Kết luận nhanh

1. Code hiện có là ứng dụng **Node.js/Express + React/Vite**, không phải Java Spring Boot. Không có `pom.xml`, `build.gradle` hay thư mục `src/main/java`.
2. Nghiệp vụ đã chạy được ở mức demo: đăng nhập, CRUD sự kiện/ghi chú, nhắc nhở bằng cron, cache Redis, log Cassandra, gợi ý Neo4j, bảng xếp hạng.
3. Bốn CSDL trong `docker-compose.yml` đang chạy và có dữ liệu thật (kiểm tra ngày 2026-12-11).
4. Phần **báo cáo theo template còn thiếu rất nhiều**: bảng Access Pattern, hai ma trận truy vết, 10 truy vấn cơ bản + 10 nâng cao trên GUI tool, import/export, backup/restore, benchmark, bảng minh chứng, video.
5. File `Bao_Cao_Do_An_NoSQL_LeQuangDuy.docx` đã có nhưng chỉ 6 chương theo bố cục tự đặt, **không khớp 8 chương của template**. Không dùng lại nguyên trạng.

## 2. Trạng thái môi trường (đã kiểm tra thật)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Docker Compose | 4 container đang Up | `docker compose ps`: `sr_mongodb`, `sr_redis`, `sr_cassandra`, `sr_neo4j` |
| MongoDB 7 | Up, cổng 27017 | `mongo:7`; không có healthcheck trong compose |
| Redis 7 | Up, cổng 6379, AOF bật | `redis:7-alpine`, `--appendonly yes`; không có healthcheck |
| Cassandra 4.1 | Up, healthy, cổng 9042 | `cassandra:4.1`; **không phải bản 5** như plan ban đầu |
| Neo4j 5 | Up, cổng 7474/7687 | `neo4j:5`; không có healthcheck |
| Dữ liệu Mongo | 4 users, 8 events, 1 note | `mongosh … countDocuments()` |
| Dữ liệu Redis | 1 key: `leaderboard:productivity` | `redis-cli DBSIZE` = 1 |
| Dữ liệu Cassandra | `activity_logs` 123, `activity_by_action` 124, `login_logs` 7, `daily_activity_stats` 26 | `cqlsh SELECT count(*)` |
| Dữ liệu Neo4j | 4 User, 8 Event, 5 Tag | `cypher-shell MATCH (n) RETURN labels(n), count(*)` |
| Backend | **Không chạy** | không có cổng 3001; `curl /api/health` trả `000` |
| Frontend | **Không chạy** | không có cổng 5173 |
| Java | Có JDK 17 (`17.0.21.1`) | `java -version` |
| Maven | Chưa kiểm tra | repo không có file Maven |
| Git | Working tree bẩn: 27 file sửa, nhiều file mới chưa track | `git status --short` |

Lưu ý dữ liệu: `activity_logs` = 123 nhưng `activity_by_action` = 124. Hai bảng lệch 1 dòng, cần đối chiếu trước khi chụp minh chứng.

## 3. Thiết kế thực tế trong code

### 3.1. MongoDB — database `schedule_reminder`

| Collection | Trường chính | Index thực tế (lấy từ DB đang chạy) | Nguồn |
|---|---|---|---|
| `users` | username, email, passwordHash, fullName, avatarUrl, timezone, settings, tags | `username` unique, `email` unique | `backend/src/models/User.js:3,21` |
| `events` | userId, title, description, location, startAt, endAt, allDay, categoryId, tags, priority, status, recurrence, reminders[], checklist[], attachments[] | `userId`, `startAt`, `categoryId`, `tags`, `{userId:1,startAt:1}`, text `{title,description}` | `backend/src/models/Event.js:13,40,41` |
| `notes` | userId, eventId, title, content, mood, tags, pinned, images | `userId`, `eventId`, `tags`, text `{title,content}` | `backend/src/models/Note.js:3,17` |

Không có `$jsonSchema` validation. Quan hệ dùng tham chiếu bằng chuỗi `userId`/`eventId`, không dùng `$lookup`/`$graphLookup`.

### 3.2. Redis — key pattern và TTL thật

| Key pattern | Kiểu | TTL trong code | Dùng ở đâu | Nguồn |
|---|---|---|---|---|
| `session:{token}` | string | 86.400 giây (1 ngày) | phiên đăng nhập | `backend/src/services/redisService.js:4,17,18` |
| `otp:{email}` | string | 300 giây | OTP | `redisService.js:5,28,29` |
| `cache:events:{userId}` | string JSON | 120 giây khi route gọi; mặc định service 300 giây | cache danh sách sự kiện | `redisService.js:6,40,41`; `backend/src/routes/eventRoutes.js:58-65` |
| `cache:user:{id}` | string JSON | 300 giây (chỉ seed) | **khai báo nhưng không đọc/ghi trong runtime** | `redisService.js:7`; `backend/scripts/seed-redis.js` |
| `reminders:due` | sorted set | không TTL | hàng đợi nhắc nhở, score = epoch ms | `redisService.js:8,52-60` |
| `reminder:payload:{id}` | string JSON | 7 ngày | payload nhắc nhở | `redisService.js:56` |
| `leaderboard:productivity` | sorted set | không TTL | điểm năng suất | `redisService.js:8,82-86` |
| `lock:job:{name}` | string | 25–30 giây | khoá phân tán cho cron | `redisService.js:10,95,96`; `reminderService.js:33` |

Hiện Redis chỉ còn `leaderboard:productivity`; các key session/OTP/cache của lần seed trước đã hết hạn.

### 3.3. Cassandra — keyspace `schedule_reminder`

| Bảng | Partition key | Clustering key | Ghi chú | Nguồn |
|---|---|---|---|---|
| `activity_logs` | `(user_id, year_month)` | `event_time DESC, action ASC` | log hành động theo user/tháng | `database/cassandra/schema.cql:13-21` |
| `activity_by_action` | `(user_id, action)` | `year_month DESC, event_time DESC` | bảng phụ để lọc theo hành động | `schema.cql:25-33` |
| `login_logs` | `user_id` | `login_date DESC, event_time DESC` | lịch sử đăng nhập | `schema.cql:36-44` |
| `daily_activity_stats` | `user_id` | `day, action` | counter `total` | `schema.cql:47-52` |

Không bảng nào khai báo `default_time_to_live`. Plan nói TTL 90 ngày nhưng code **không có TTL**.

### 3.4. Neo4j — node, quan hệ, ràng buộc

| Thành phần | Tên | Thuộc tính | Nguồn |
|---|---|---|---|
| Node | `User` | id, username, fullName | `backend/src/services/graphService.js:40,41` |
| Node | `Event` | id, title, startAt | `graphService.js:48,49` |
| Node | `Tag` | name | `graphService.js:61` |
| Quan hệ | `(:User)-[:CREATED]->(:Event)` | — | `graphService.js:55` |
| Quan hệ | `(:Event)-[:TAGGED_WITH]->(:Tag)` | — | `graphService.js:78,98` |
| Quan hệ | `(:User)-[:INTERESTED_IN]->(:Tag)` | — | `graphService.js:115` |
| Quan hệ | `(:User)-[:FOLLOWS]->(:User)` | — | `graphService.js:106` |

Ràng buộc/index: `user_id_unique`, `event_id_unique`, `tag_name_unique`, index `user_username` (`database/neo4j/seed.cypher:14-17`).
Truy vấn đồ thị: gợi ý sự kiện 2 bước, người dùng tương tự, sự kiện liên quan, `shortestPath` tối đa 3 bước (`graphService.js:125-171`).

### 3.5. API thật (tiền tố `/api`)

| Nhóm | Endpoint | Dòng |
|---|---|---|
| Health | `GET /api/health` | `backend/src/server.js:23` |
| Auth | `POST /api/auth/register`, `POST /login`, `POST /logout`, `GET /me`, `POST /otp/request`, `POST /otp/verify` | `backend/src/routes/authRoutes.js:13,37,73,83,93,105` |
| Events | `GET /api/events`, `GET /stats`, `GET /:id`, `POST /`, `PUT /:id`, `PATCH /:id/complete`, `DELETE /:id` | `backend/src/routes/eventRoutes.js:45,75,91,101,130,173,196` |
| Notes | `GET /api/notes`, `POST /`, `PUT /:id`, `DELETE /:id` | `backend/src/routes/noteRoutes.js:29,43,53,67` |
| Graph | `GET /api/graph/suggest-events`, `GET /similar-users`, `GET /related-events/:eventId`, `POST /interest`, `POST /follow/:userId`, `GET /connection/:userId` | `backend/src/routes/graphRoutes.js:9,20,31,42,52,62` |
| Logs | `GET /api/logs/history`, `GET /history/:action`, `GET /daily-stats` | `backend/src/routes/logRoutes.js:14,26,38` |
| Leaderboard | `GET /api/leaderboard`, `GET /leaderboard/me` | `backend/src/routes/leaderboardRoutes.js:52,63` |

Tổng: 29 endpoint (gồm health). Không có endpoint quản trị người dùng, phân quyền, backup/restore, import/export.

### 3.6. Màn hình giao diện

| Màn hình | File | Ghi chú |
|---|---|---|
| Đăng nhập / đăng ký | `frontend/src/pages/Login.jsx` | 1 form, đổi chế độ login/register |
| Lịch trình | `frontend/src/pages/Events.jsx` | thêm, xem, hoàn thành, xoá sự kiện; hiện nguồn `mongodb`/`redis-cache` |
| Ghi chú | `frontend/src/pages/Notes.jsx` | thêm, xem ghi chú |
| Gợi ý | `frontend/src/pages/Suggestions.jsx` | gợi ý sự kiện, người dùng tương tự, thêm sở thích |
| Lịch sử | `frontend/src/pages/Logs.jsx` | lịch sử hoạt động + thống kê ngày |
| Xếp hạng | `frontend/src/pages/Leaderboard.jsx` | bảng xếp hạng Redis |
| Điều hướng | `frontend/src/App.jsx:11-15` | 5 tab sau đăng nhập |

Không có màn hình quản trị người dùng, phân quyền, backup, import/export, nhật ký đăng nhập.

## 4. Đối chiếu với template báo cáo

Ký hiệu: **Có** = đủ dùng; **Một phần** = có nội dung nhưng thiếu mục bắt buộc; **Thiếu** = không có.

| Mục trong template | Trạng thái | Bằng chứng / lý do |
|---|---|---|
| Chương 1 — Giới thiệu, kế hoạch nhóm | Một phần | `Bao_Cao_Do_An_NoSQL_LeQuangDuy.docx` có chương 1 (1.1–1.6) nhưng thiếu bảng phân công, tỷ lệ đóng góp, mốc tuần, SDLC |
| Chương 2 — Tổng quan NoSQL + GUI Tool | Một phần | Docx có 2.1–2.6 lý thuyết; **thiếu mục tìm hiểu GUI Tool 4 tiêu chí và bảng so sánh tool** |
| Chương 3 — SRS (3.1–3.8) | Một phần | Có FR, NFR, actor/use case, kiến trúc (docx ch.3); thiếu 3.5 đặc tính dữ liệu 3V, **3.6 bảng Access Pattern**, **3.8 ma trận truy vết FR→AP→CSDL**, BPMN, đặc tả use case chi tiết |
| Chương 4 — SDS (4.1–4.13) | Thiếu | Docx ch.4 là "Triển khai hệ thống", không theo 4.1–4.13; thiếu 4.2 ma trận chọn CSDL, 4.7 đồng bộ, 4.8 CAP, 4.9 backup/giám sát, **4.11 ma trận AP→thiết kế**, 4.12 class diagram/entity mapping, 4.13 kỹ thuật nâng cao |
| Chương 5 — Xây dựng CSDL + truy vấn trên GUI tool | Thiếu | Docx ch.5 là kiểm thử, không phải chương 5 của template; không có bảng **10 truy vấn cơ bản**, **10 truy vấn nâng cao**, ảnh Compass/cqlsh/RedisInsight; chỉ có 1 ảnh Neo4j Browser (`docs/hinh/ui_06_neo4j_browser.png`) |
| Chương 6 — Kết nối ứng dụng + demo | Một phần | Code + 7 ảnh UI; nhưng chưa trình bày theo **4 nhóm chức năng của tiêu chí 9**, thiếu realtime |
| Chương 7 — Kiểm thử | Một phần | `tools/kiem_thu_api.py` 19 kịch bản; `tools/ket_qua_kiem_thu.json` ghi 19/19 đạt ngày 2026-12-03. Thiếu unit test, Testcontainers, benchmark, kiểm thử chịu lỗi |
| Chương 8 — Kết quả, tổng kết nhóm | Một phần | Docx ch.6 có kết quả/hạn chế; thiếu bảng % hoàn thành, phân công, họp/review, rút kinh nghiệm nhóm |
| Chương 9 — Tài liệu tham khảo, phụ lục | Có | Docx có tài liệu tham khảo + phụ lục A–D |
| Bảng Access Pattern (3.6) | **Thiếu** | Không có mã `AP-xx` ở bất kỳ file nào (tìm cả repo: 0 kết quả) |
| Ma trận truy vết FR→AP→CSDL (3.8) | **Thiếu** | Không có bảng; code không có mã FR/AP |
| Ma trận AP→thiết kế (4.11) | **Thiếu** | Không có bảng; không có AP để ánh xạ |
| 10 truy vấn cơ bản | **Thiếu** | Không có danh sách truy vấn/ảnh GUI; 19 kịch bản API không thay thế được |
| 10 truy vấn nâng cao | Một phần | Năng lực có trong code: aggregation `$group` (`eventRoutes.js:75-88`), text search, counter Cassandra, `shortestPath`, sorted set; nhưng **chưa có bộ 10 truy vấn + ảnh chụp** |
| Import/export | **Thiếu** | Không có `mongoimport/mongoexport`, `COPY`, `LOAD CSV`, script export; chỉ có seed |
| Backup/restore | **Thiếu** | Không có `mongodump`, `nodetool snapshot`, `neo4j-admin`, `BGSAVE`; không có kịch bản xoá → restore → đếm lại |
| Nhóm 1: Quản trị người dùng | Một phần | Có đăng ký/đăng nhập/phiên/OTP; **không có role, admin, quản lý tài khoản, phân quyền** |
| Nhóm 2: Thao tác CSDL (thêm/xoá/sửa/backup) | Một phần | Có CRUD sự kiện/ghi chú; **không có backup, không có màn hình thao tác CSDL trực tiếp** |
| Nhóm 3: Quản lý nghiệp vụ | Có | Sự kiện, ghi chú, nhắc nhở, hoàn thành, cache (`eventRoutes.js`, `noteRoutes.js`, `reminderService.js`) |
| Nhóm 4: Chức năng hỗ trợ | Một phần | Thống kê, lịch sử, xếp hạng, gợi ý; **không có xuất file, không có realtime** |
| Kỹ thuật: đa luồng | **Thiếu** | Node.js đơn luồng; không `worker_threads`/cluster; chỉ có `Promise.all` ở frontend (`Suggestions.jsx:13`) |
| Kỹ thuật: realtime | **Thiếu** | Không WebSocket/Socket.IO/SSE; nhắc nhở chỉ ghi log server (`reminderService.js`) |
| Kỹ thuật: cache | Có | Cache-aside có TTL + invalidation (`eventRoutes.js:58-65,108`); đã có test T5/T6 đạt |
| Kỹ thuật: xử lý tranh chấp | Một phần | Khoá cron `SET NX EX` (`redisService.js:96`), `PATCH /complete` idempotent (`eventRoutes.js:173-194`), `findOneAndUpdate` nguyên tử; chưa có Lua script/tranh chấp tồn kho |
| Kiểm thử tự động | Một phần | Chỉ script Python gọi API thật, không có framework unit/integration; không có test trong `package.json` |
| Benchmark | **Thiếu** | Không có k6/JMeter, không có số p50/p95, không có so sánh cache/index |
| Bảng báo cáo minh chứng | **Thiếu** | Không có file điền `de-bai-bang-minh-chung.md`; không có thông tin nhóm, tỷ lệ đóng góp |
| Video demo 5–7 phút | **Thiếu** | Không có file video/kịch bản quay trong repo |

## 5. Chỗ code khác template

1. **Nghiệp vụ**: template lấy ví dụ sản phẩm/giỏ hàng/tồn kho; đồ án là lịch trình cá nhân (sự kiện, ghi chú, nhắc nhở). Các mã AP/Q mẫu trong template không dùng được, phải tự đặt lại theo nghiệp vụ.
2. **Công nghệ**: template gợi ý Java (Spring Boot) hoặc C# .NET; code là **Node.js/Express + React**. Nếu giảng viên bắt buộc Java/C#, đây là lệch lớn cần xử lý trước khi viết Chương 6.
3. **Cassandra**: compose dùng `cassandra:4.1`, plan ban đầu ghi Cassandra 5.
4. **MongoDB**: không có user/mật khẩu, không có auth trong compose; NFR bảo mật sẽ không đạt nếu báo cáo nói có xác thực CSDL.
5. **Healthcheck**: chỉ Cassandra có healthcheck; Mongo/Redis/Neo4j không có.
6. **TTL**: plan nói log Cassandra TTL 90 ngày; schema không khai báo TTL.
7. **Phân quyền**: chỉ có một vai trò người dùng; không có admin/role.
8. **Báo cáo hiện có**: 6 chương tự đặt (Tổng quan, Cơ sở lý thuyết, Phân tích & thiết kế, Triển khai, Kiểm thử, Kết luận), không phải 8 chương của template.

## 6. Việc phải bù (đề xuất thứ tự)

### Ưu tiên 1 — chặn nộp báo cáo

1. Chốt bảng Access Pattern thật từ 29 endpoint và các truy vấn đang có; đặt mã AP-01…AP-n.
2. Lập ma trận FR→AP→CSDL và ma trận AP→thiết kế (4.11).
3. Lập đúng 10 truy vấn cơ bản + 10 truy vấn nâng cao, mỗi câu ghi CSDL, câu lệnh, kết quả, ảnh GUI tool. Cần chạy thật trên Compass/cqlsh/RedisInsight/Neo4j Browser.
4. Viết và chạy kịch bản backup/restore cho 4 CSDL, chụp ảnh xoá → restore → đếm lại.
5. Viết và chạy kịch bản import/export cho 4 CSDL.
6. Đổi cấu trúc báo cáo sang 8 chương + tài liệu tham khảo/phụ lục của template.
7. Điền bảng minh chứng, thông tin nhóm, tỷ lệ đóng góp; làm kịch bản video và quay.

### Ưu tiên 2 — tăng điểm và tránh bị hỏi khó

8. Bổ sung minh chứng cho 4 nhóm chức năng; nếu không làm role/admin thì ghi rõ phạm vi "một vai trò" trong SRS.
9. Bổ sung benchmark: có cache vs không cache; có index vs không index (`explain()`); Neo4j vs Mongo `$graphLookup` nếu làm được.
10. Bổ sung kiểm thử chịu lỗi: tắt 1 container, đo thời gian và số request lỗi.
11. Sửa hoặc ghi đúng TTL Cassandra; thêm healthcheck cho 3 CSDL còn lại; thêm auth Mongo nếu báo cáo cam kết.
12. Đối chiếu `activity_logs` 123 vs `activity_by_action` 124 trước khi chụp minh chứng.
13. Chạy lại app + 19 kịch bản kiểm thử và chụp lại toàn bộ ảnh UI (ảnh hiện tại ngày 02/12, code sửa ngày 03/12 nên có thể lệch).

## 7. Phần chưa kiểm chứng được trong lượt này

- Không chạy backend/frontend: cổng 3001 và 5173 đóng. Không xác nhận được hành vi API hôm nay.
- `tools/ket_qua_kiem_thu.json` là kết quả lịch sử ngày 2026-12-03 11:31 (19/19 đạt), **chưa chạy lại**.
- Chỉ Cassandra ở trạng thái `healthy`; Mongo/Redis/Neo4j chỉ là `Up`, không có healthcheck để xác nhận sẵn sàng.
- Chưa kiểm chứng backup/restore, import/export, benchmark vì code/kịch bản chưa có.
- Ảnh UI trong `docs/hinh` có ngày 02/12, trước lần sửa code 03/12; chưa đối chiếu ảnh với giao diện hiện tại.

## 8. Ghi chú về file báo cáo hiện có

`Bao_Cao_Do_An_NoSQL_LeQuangDuy.docx` (2,0 MB, 434 đoạn, 29 bảng) do `tools/tao_bao_cao_word.py` sinh ra. Cấu trúc 6 chương không khớp template. Có thể tái dùng nội dung lý thuyết, mô tả thiết kế và ảnh, nhưng phải viết lại bố cục, bổ sung các mục bắt buộc ở mục 4 và 6 của file này.
