# HƯỚNG DẪN CHỤP ẢNH MINH CHỨNG

Tài liệu này ghi cách chụp lại 16 ảnh minh chứng cho Chương 5 và Chương 6 bằng trình duyệt headless. Cả 16 ảnh đã chụp xong và nằm trong `docs/anh/` (`hinh-5-1.png` đến `hinh-5-10.png`, `hinh-6-1.png` đến `hinh-6-6.png`). Danh sách từng ảnh nằm trong `docs/anh/danh-sach-anh.md`.

### Chụp lại bằng script

Số Hình 5.1–5.10 trong Chương 5 đánh theo thứ tự xuất hiện và khớp nội dung từng truy vấn; tên file `hinh-5-*.png` giữ nguyên như lúc chụp. 16 ảnh hiện có được chụp bằng `scripts/chup-anh/chup-anh.js` chạy trong Docker Playwright. Lệnh chạy lại khi bốn CSDL, backend (cổng 3001) và frontend (cổng 5173) đang chạy:

```bash
docker compose up -d
# backend ở cổng 3001, frontend ở cổng 5173 (xem Chương 6)

mkdir -p /tmp/chupanh/node_modules
# (đã có sẵn nếu môi trường như lần chụp trước; nếu thiếu thì cài playwright@1.47.0 vào /tmp/chupanh)

docker run --rm --network host --ipc=host \
  -v "$PWD:/work" -v /tmp/chupanh/node_modules:/work/node_modules \
  -w /work -e PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
  mcr.microsoft.com/playwright:v1.47.0-jammy \
  node scripts/chup-anh/chup-anh.js
```

Kết quả ghi vào `docs/anh/`. Sau khi chạy, mở từng ảnh kiểm tra: phải thấy tên database hoặc collection hoặc bảng và dữ liệu thật; ảnh trắng hoặc ảnh lỗi phải chụp lại. Riêng `hinh-5-9.png` (đồ thị Neo4j) cần đóng hộp gợi ý autocomplete bằng phím Escape, dùng nút “Zoom to fit” và thu nhỏ panel phụ trước khi chụp; xem `scripts/chup-anh/chup-lai-59b.js`.

Chụp lại bằng script ở trên. Không xoá collection, không drop index, không sửa code backend khi chụp lại.

## 0. Trạng thái công cụ

| Công cụ | Phiên bản | Địa chỉ | Trạng thái |
|---|---|---|---|
| Neo4j Browser | Neo4j 5.26.32 | `http://localhost:7474` | Có sẵn, HTTP 200 |
| RedisInsight | 3.10.2 | `http://localhost:8001` | Đã cài, healthy, HTTP 200 |
| mongo-express | 1.0.2 (bao gồm trong `docker-compose.yml`) | `http://localhost:8083` (cần đăng nhập, xem `.env.example`) | Đã thêm vào Docker Compose, thay MongoDB Compass để chụp bằng trình duyệt headless |
| Kassandra | 1.6.0 | `http://localhost:8002` | Đã cài, healthy, HTTP 200 |

Bốn CSDL giữ nguyên cổng: MongoDB 27017, Redis 6379, Cassandra 9042, Neo4j 7474/7687. Không đổi cổng, không xoá dữ liệu.

Kết quả `docker compose ps` lần cuối: `sr_mongodb` Up, `sr_redis` Up, `sr_cassandra` Up (healthy), `sr_neo4j` Up, `sr_redisinsight` Up (healthy), `sr_kassandra` Up (healthy).

Ghi chú cài Compass: máy chủ tải AppImage chính thức trả HTTP 403; bản tar.gz chính thức từ GitHub tải quá chậm và bị ngắt. Vì vậy Compass được cài bằng gói Flatpak chính thức `com.mongodb.Compass` 1.53.4. Đã tạo file menu `~/.local/share/applications/mongodb-compass.desktop`. Không dùng `sudo`.

## 1. Bảng tổng hợp 16 ảnh

| Mã hình | Công cụ | Địa chỉ mở | Thời gian ước tính |
|---|---|---|---|
| Hình 5.1 | mongo-express | `mongodb://localhost:27017/schedule_reminder` | 4 phút |
| Hình 5.2 | mongo-express | như trên | 4 phút |
| Hình 5.3 | mongo-express | như trên | 4 phút |
| Hình 5.4 | mongo-express | như trên | 5 phút |
| Hình 5.5 | RedisInsight | `http://localhost:8001` | 4 phút |
| Hình 5.6 | RedisInsight | `http://localhost:8001` | 3 phút |
| Hình 5.7 | Kassandra | `http://localhost:8002` | 4 phút |
| Hình 5.8 | Kassandra | `http://localhost:8002` | 4 phút |
| Hình 5.9 | Neo4j Browser | `http://localhost:7474` | 4 phút |
| Hình 5.10 | Neo4j Browser | `http://localhost:7474` | 4 phút |
| Hình 6.1 | Frontend React | `http://127.0.0.1:5173` | 2 phút |
| Hình 6.2 | mongo-express | `mongodb://localhost:27017/schedule_reminder` | 3 phút |
| Hình 6.3 | Frontend React | `http://127.0.0.1:5173` | 3 phút |
| Hình 6.4 | Frontend React | `http://127.0.0.1:5173` | 3 phút |
| Hình 6.5 | Frontend React | `http://127.0.0.1:5173` | 3 phút |
| Hình 6.6 | Frontend React (thay thế) | `http://127.0.0.1:5173` | 3 phút |

Tổng thời gian ước tính: 60–70 phút, chưa tính thời gian mở công cụ lần đầu.

## 2. Chuẩn bị chung

```bash
# Ở thư mục gốc repo
docker compose up -d
docker compose ps

# Kiểm tra công cụ
curl -I http://localhost:7474
curl -I http://localhost:8001
curl -I http://localhost:8002
```

Mở frontend:

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Mở backend nếu chưa chạy:

```bash
cd backend-java
SERVER_PORT=3001 java -jar target/nosql-schedule-0.0.1-SNAPSHOT.jar
```

Đăng nhập frontend bằng `an` / `password123`.

## 3. Hình 5.1 — Danh sách sự kiện của `an` trên mongo-express

- Công cụ: mongo-express ở `http://127.0.0.1:8083` (đăng nhập bằng tài khoản trong `.env.example`).
- Kết nối: `mongodb://localhost:27017/schedule_reminder`.
- Mở database `schedule_reminder`, collection `events`.
- Gõ vào MongoSH hoặc filter:

```javascript
db.events.find(
  { userId: "6b101321e1a14d7b8da5af50" },
  { title: 1, startAt: 1, status: 1, priority: 1 }
).sort({ startAt: 1 }).limit(5)
```

- Cần thấy: 3 dòng, có `title`, `startAt`, `status`, `priority`. Thấy rõ "Họp nhóm đồ án NoSQL", "Đi bộ buổi sáng", "Ôn thi cuối kỳ".
- Tên file: `hinh-5-1.png`.

## 4. Hình 5.2 — Đếm sự kiện theo trạng thái

- Công cụ: mongo-express ở `http://127.0.0.1:8083` (đăng nhập bằng tài khoản trong `.env.example`).
- Kết nối: `mongodb://localhost:27017/schedule_reminder`.
- Mở tab Aggregations cho collection `events`.
- Dán pipeline:

```javascript
[
  { $group: { _id: "$status", count: { $sum: 1 } } },
  { $sort: { count: -1 } }
]
```

- Cần thấy: kết quả `{ _id: "pending", count: 8 }`.
- Tên file: `hinh-5-2.png`.

## 5. Hình 5.3 — Tìm full-text "NoSQL"

- Công cụ: mongo-express ở `http://127.0.0.1:8083` (đăng nhập bằng tài khoản trong `.env.example`).
- Kết nối: `mongodb://localhost:27017/schedule_reminder`.
- Mở MongoSH và chạy:

```javascript
db.events.find(
  { $text: { $search: "NoSQL" } },
  { title: 1, score: { $meta: "textScore" } }
).sort({ score: { $meta: "textScore" } })
```

- Cần thấy: 2 dòng "Ôn tập nhóm NoSQL" điểm 0.625 và "Họp nhóm đồ án NoSQL" điểm 0.6.
- Tên file: `hinh-5-3.png`.

## 6. Hình 5.4 — Explain có index và không index

- Công cụ: mongo-express ở `http://127.0.0.1:8083` (đăng nhập bằng tài khoản trong `.env.example`).
- Kết nối: `mongodb://localhost:27017/schedule_reminder`.
- Chạy câu có index trong MongoSH:

```javascript
const q = {
  userId: "6b101321e1a14d7b8da5af50",
  startAt: {
    $gte: ISODate("2026-12-01T00:00:00Z"),
    $lte: ISODate("2026-12-31T23:59:59Z")
  }
};
db.events.find(q).sort({ startAt: 1 }).explain("executionStats")
```

- Cần thấy: `IXSCAN`, `indexName: userId_1_startAt_1`, `docsExamined: 3`, `keysExamined: 3`.
- Chụp thêm cửa sổ Indexes nếu muốn thấy index `userId_1_startAt_1`.
- Tên file: `hinh-5-4.png`.

## 7. Hình 5.5 — TTL của phiên Redis

- Công cụ: RedisInsight.
- Kết nối: mở `http://localhost:8001`, bấm Add Redis Database.
- Nhập: Host `redis`, Port `6379`, Database Alias `schedule_reminder`, không nhập username/password, database 0. Bấm Add Database.
- Mở CLI của database vừa thêm và chạy:

```text
SCAN 0 MATCH session:* COUNT 100
```

- Sao chép một key `session:...`, rồi chạy:

```text
TTL <key>
PTTL <key>
```

- Cần thấy: danh sách key `session:*`, TTL khoảng 80.000–86.400 giây. Nên thấy cả key `leaderboard:productivity`.
- Tên file: `hinh-5-5.png`.

## 8. Hình 5.6 — Bảng xếp hạng trên RedisInsight

- Công cụ: RedisInsight.
- Kết nối: host `redis`, port `6379`.
- Mở CLI và chạy:

```text
ZREVRANGE leaderboard:productivity 0 4 WITHSCORES
```

- Cần thấy: `chi` 140, `an` 120, `binh` 95. Có thể mở dạng Sorted Set để thấy score.
- Tên file: `hinh-5-6.png`.

## 9. Hình 5.7 — Năm hoạt động mới nhất trên Kassandra

- Công cụ: Kassandra.
- Kết nối: mở `http://localhost:8002`, bấm tạo connection mới.
- Nhập: Host `cassandra`, Port `9042`, Datacenter `datacenter1`, Keyspace `schedule_reminder`. Không nhập username/password.
- Mở CQL Editor và chạy:

```sql
SELECT event_time, action, target_id
FROM schedule_reminder.activity_logs
WHERE user_id = '6b101321e1a14d7b8da5af50'
  AND year_month = '2026-12'
LIMIT 5;
```

- Cần thấy: 5 dòng mới nhất, gồm các lần `login` và `logout` ngày 11/12/2026.
- Tên file: `hinh-5-7.png`.

## 10. Hình 5.8 — TTL Cassandra

- Công cụ: Kassandra.
- Kết nối: host `cassandra`, port `9042`, datacenter `datacenter1`.
- Chạy:

```sql
SELECT table_name, default_time_to_live
FROM system_schema.tables
WHERE keyspace_name = 'schedule_reminder';
```

- Cần thấy: `activity_logs` 7776000, `activity_by_action` 7776000, `login_logs` 7776000, `daily_activity_stats` 0.
- Tên file: `hinh-5-8.png`.

## 11. Hình 5.9 — Đồ thị sự kiện của `an`

- Công cụ: Neo4j Browser.
- Kết nối: mở `http://localhost:7474`. Connect URL `bolt://localhost:7687`, username `neo4j`, password `password123`, database `neo4j`.
- Chạy:

```cypher
MATCH (u:User {username:'an'})-[:CREATED]->(e:Event)
OPTIONAL MATCH (e)-[:TAGGED_WITH]->(t:Tag)
RETURN u, e, t
```

- Cần thấy: node `an` nối tới 3 `Event`, mỗi `Event` nối tới `Tag`. Chuyển sang chế độ Graph.
- Tên file: `hinh-5-9.png`.

## 12. Hình 5.10 — Gợi ý sự kiện bậc hai

- Công cụ: Neo4j Browser.
- Kết nối: `bolt://localhost:7687`, `neo4j` / `password123`.
- Chạy:

```cypher
MATCH (u:User {username:'an'})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
WHERE NOT (u)-[:CREATED]->(e)
RETURN e.title AS title, collect(t.name) AS matchedTags, count(t) AS score
ORDER BY score DESC
LIMIT 5;
```

- Cần thấy: 3 dòng "Ôn tập nhóm NoSQL", "Chuẩn bị bài thuyết trình", "Họp câu lạc bộ học tập", tag `hoc-tap`, score 1.
- Tên file: `hinh-5-10.png`.

## 13. Hình 6.1 — Màn hình đăng nhập

- Công cụ: trình duyệt, frontend React.
- Mở: `http://127.0.0.1:5173`.
- Nếu đã đăng nhập, bấm Đăng xuất trước.
- Cần thấy: form Đăng nhập, nút Đăng ký, dòng "Tài khoản dùng thử: an / password123".
- Tên file: `hinh-6-1.png`.

## 14. Hình 6.2 — Collection `events` trên mongo-express (thay màn hình lịch tháng)

Lý do thay: code **không có màn hình lịch tháng/tuần**. Frontend chỉ có danh sách sự kiện dạng thẻ. Không thể chụp màn hình không tồn tại.

- Công cụ: mongo-express ở `http://127.0.0.1:8083` (đăng nhập bằng tài khoản trong `.env.example`).
- Kết nối: `mongodb://localhost:27017/schedule_reminder`.
- Mở collection `events`, chạy:

```javascript
db.events.find(
  {},
  { title: 1, startAt: 1, status: 1, priority: 1 }
).sort({ startAt: 1 }).limit(5)
```

- Cần thấy: database `schedule_reminder`, collection `events`, 8 document, 5 dòng đầu có thời gian bắt đầu.
- Tên file: `hinh-6-2.png`.
- Ghi chú khi viết báo cáo: "Hình 6.2 minh họa dữ liệu lịch; giao diện lịch tháng chưa có trong phiên bản này."

## 15. Hình 6.3 — Danh sách sự kiện

- Công cụ: trình duyệt, frontend React.
- Mở `http://127.0.0.1:5173`, đăng nhập `an` / `password123`.
- Bấm tab Lịch trình.
- Cần thấy: form "Thêm sự kiện mới", danh sách 3 sự kiện, nhãn nguồn `mongodb` hoặc `redis-cache`, nút Hoàn thành và Xoá.
- Tên file: `hinh-6-3.png`.

## 16. Hình 6.4 — Ghi chú

- Công cụ: trình duyệt, frontend React.
- Đăng nhập, bấm tab Ghi chú.
- Cần thấy: form "Ghi chú / nhật ký", ghi chú "Ý tưởng đồ án" có nhãn Ghim và tag `#hoc-tap`.
- Tên file: `hinh-6-4.png`.
- Ghi chú: không có màn hình chi tiết sự kiện. Ảnh này chỉ minh họa ghi chú.

## 17. Hình 6.5 — Gợi ý

- Công cụ: trình duyệt, frontend React.
- Đăng nhập, bấm tab Gợi ý.
- Cần thấy: ô thêm sở thích, bảng "Gợi ý sự kiện theo sở thích" có 3 dòng, bảng "Người dùng có cùng mối quan tâm" có `chi` và `binh`, tag `hoc-tap`.
- Tên file: `hinh-6-5.png`.

## 18. Hình 6.6 — Thay thế: tab Lịch sử

Lý do thay: code **không có màn hình thống kê sự kiện**. API `/api/events/stats` có, nhưng frontend không có tab hiển thị. Màn hình gần nhất là tab Lịch sử, có bảng hoạt động và bảng đếm theo ngày.

- Công cụ: trình duyệt, frontend React.
- Đăng nhập, bấm tab Lịch sử.
- Cần thấy: bảng "Lịch sử hoạt động" 15 dòng mới nhất, nhãn nguồn Cassandra; bảng "Thống kê hoạt động theo ngày" với các ngày 02/12, 03/12, 11/12.
- Tên file: `hinh-6-6.png`.
- Ghi chú khi viết báo cáo: "Hình 6.6 minh họa thống kê hoạt động; màn hình thống kê sự kiện chưa có."

## 19. Hai ảnh không có màn hình tương ứng

**Bảng 1. Hai ảnh cần thay nội dung**

| Hình gốc | Vấn đề | Cách thay đã chọn |
|---|---|---|
| Hình 6.2 — Lịch tháng | Không có lưới lịch tháng/tuần trong code | Dùng Compass collection `events` để minh họa dữ liệu lịch |
| Hình 6.6 — Thống kê | Không có màn hình thống kê sự kiện | Dùng tab Lịch sử, có bảng đếm hoạt động theo ngày |

Không nên tạo ảnh giả hoặc dùng ảnh từ nguồn ngoài. Nếu giảng viên bắt buộc đúng tên màn hình, cần bổ sung màn hình lịch tháng và màn hình thống kê vào code trước khi chụp. Đây là thay đổi chức năng, không thuộc phạm vi bước này.

## 20. Quay video demo

Thứ tự thao tác nên quay, chưa cần kịch bản chi tiết:

1. Mở terminal, chạy `docker compose ps`, thấy 4 CSDL và 2 công cụ web.
2. Mở `http://127.0.0.1:5173`, đăng nhập `an` / `password123`.
3. Mở tab Lịch trình, tạo một sự kiện mới có tag và nhắc trước.
4. Mở Compass, thấy document mới trong `events`.
5. Mở RedisInsight, thấy key cache bị xoá hoặc được tạo lại; mở Neo4j Browser, thấy node `Event` mới.
6. Quay lại frontend, tải lại tab Lịch trình, thấy nhãn `redis-cache`.
7. Bấm Hoàn thành một sự kiện; bấm lần hai để thấy không cộng điểm lần nữa.
8. Mở tab Ghi chú, tạo một ghi chú.
9. Mở tab Gợi ý, thêm tag quan tâm, xem gợi ý.
10. Mở tab Lịch sử và tab Xếp hạng, thấy log Cassandra và điểm Redis.
11. Kết thúc bằng `docker compose ps` và `curl http://localhost:3001/api/health`.

## 21. Lưu ý an toàn

- Không chạy `docker compose down -v`, không xoá volume.
- Không đổi cổng 27017, 6379, 9042, 7474/7687.
- Không sửa code backend trong lúc chụp.
- Compass nên mở ở chế độ chỉ đọc nếu chỉ chụp ảnh. Không bấm xoá document.
- RedisInsight chỉ dùng CLI đọc. Không chạy `FLUSHDB`.
- Kassandra chỉ chạy `SELECT`. Không chạy `TRUNCATE`, `DELETE` hoặc `DROP`.
