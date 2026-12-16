# CHƯƠNG 5. XÂY DỰNG CƠ SỞ DỮ LIỆU VÀ TRUY VẤN

Chương này trình bày dữ liệu mẫu, 20 truy vấn kiểm chứng trên bốn cơ sở dữ liệu NoSQL và quy trình nhập, xuất, sao lưu, khôi phục. Mười truy vấn cơ bản ở mục 5.2, mười truy vấn nâng cao ở mục 5.3.

## 5.1. Môi trường và dữ liệu mẫu

Bốn CSDL chạy bằng Docker Compose trên một máy Linux. Sau khi nạp dữ liệu mẫu, áp dụng 15 chỉ mục cho MongoDB và TTL 90 ngày cho ba bảng log Cassandra, số lượng bản ghi ban đầu ghi ở Bảng 5.1.

**Bảng 5.1. Phiên bản, công cụ và dữ liệu mẫu trên bốn CSDL**

| CSDL | Phiên bản và cổng | Công cụ | Dữ liệu mẫu |
|---|---|---|---|
| MongoDB | 7.0.48, cổng 27017 | `mongosh`, Mongo Express cổng 8083 | `users` 5, `events` 8, `notes` 1; 15 chỉ mục |
| Redis | 7.4.12, cổng 6379 | `redis-cli`, RedisInsight cổng 8001 | 15 khoá, gồm 14 khoá `session:*` và 1 bảng xếp hạng |
| Cassandra | 4.1.12, cổng 9042 | `cqlsh`, Kassandra cổng 8002 | `activity_logs` 148, `activity_by_action` 149, `login_logs` 22, `daily_activity_stats` 35 dòng |
| Neo4j | 5.26.32, cổng 7474 và 7687 | `cypher-shell`, Neo4j Browser | 19 nút gồm 5 `User`, 8 `Event`, 6 `Tag`; 28 cạnh |

## 5.2. Mười truy vấn cơ bản

### 5.2.1. CB-01 — Danh sách sự kiện của một người dùng

Mục đích: lấy tối đa 5 sự kiện sắp tới của tài khoản `an`, sắp tăng dần theo `startAt`.

```javascript
db.events.find(
  { userId: "6b101321e1a14d7b8da5af50" },
  { title: 1, startAt: 1, status: 1, priority: 1 }
).sort({ startAt: 1 }).limit(5)
```

Kết quả trả về 3 sự kiện của `an`, gồm “Họp nhóm đồ án NoSQL”, “Đi bộ buổi sáng” và “Ôn thi cuối kỳ”.

![Hình 5.1. Danh sách sự kiện của an trong collection events (Mongo Express).](anh/hinh-5-1.png)

*Hình 5.1. Danh sách sự kiện của an trong collection events (Mongo Express).*

### 5.2.2. CB-02 — Đếm sự kiện theo trạng thái

Mục đích: đếm số sự kiện theo từng giá trị `status` bằng aggregation trên MongoDB.

```javascript
db.events.aggregate([
  { $group: { _id: "$status", count: { $sum: 1 } } },
  { $sort: { count: -1 } }
])
```

Kết quả có một dòng `{ _id: "pending", count: 8 }`.

![Hình 5.2. Kết quả đếm sự kiện theo trạng thái (Mongo Express).](anh/hinh-5-2.png)

*Hình 5.2. Kết quả đếm sự kiện theo trạng thái (Mongo Express).*

### 5.2.3. CB-03 — Tìm kiếm toàn văn

Mục đích: dùng chỉ mục text `title_text_description_text` để tìm sự kiện chứa từ khoá “NoSQL” và sắp theo điểm khớp.

```javascript
db.events.find(
  { $text: { $search: "NoSQL" } },
  { title: 1, score: { $meta: "textScore" } }
).sort({ score: { $meta: "textScore" } })
```

Kết quả trả về 2 sự kiện: “Ôn tập nhóm NoSQL” đạt 0,625 và “Họp nhóm đồ án NoSQL” đạt 0,6.

![Hình 5.3. Tìm kiếm toàn văn từ khoá NoSQL (Mongo Express).](anh/hinh-5-3.png)

*Hình 5.3. Tìm kiếm toàn văn từ khoá NoSQL (Mongo Express).*

### 5.2.4. CB-04 — Đếm khoá và phiên trên Redis

Mục đích: kiểm tra tổng số khoá trong Redis và số phiên đang hoạt động theo tiền tố `session:*`.

```bash
docker exec sr_redis redis-cli DBSIZE
docker exec sr_redis redis-cli --scan --pattern "session:*" | wc -l
```

Kết quả: `DBSIZE` trả 15 khoá và có 14 khoá `session:*`.

### 5.2.5. CB-05 — Đọc bảng xếp hạng trên Redis

Mục đích: lấy top 5 thành viên có điểm cao nhất trong sorted set `leaderboard:productivity`.

```bash
docker exec sr_redis redis-cli ZREVRANGE leaderboard:productivity 0 4 WITHSCORES
```

Kết quả trả về 3 người dùng với 140, 120 và 95 điểm.

![Hình 5.4. Bảng xếp hạng leaderboard:productivity trên RedisInsight.](anh/hinh-5-6.png)

*Hình 5.4. Bảng xếp hạng leaderboard:productivity trên RedisInsight.*

### 5.2.6. CB-06 — Năm hoạt động gần nhất trên Cassandra

Mục đích: lấy 5 hoạt động mới nhất của `an` trong tháng 12 năm 2026 từ bảng `activity_logs`.

```sql
SELECT event_time, action, target_id
FROM schedule_reminder.activity_logs
WHERE user_id = '6b101321e1a14d7b8da5af50' AND year_month = '2026-12'
LIMIT 5;
```

Kết quả trả về 5 dòng mới nhất, gồm các hành động `login`, `logout` và `delete_event`.

![Hình 5.5. Năm hoạt động mới nhất của an trong bảng activity_logs (Kassandra).](anh/hinh-5-7.png)

*Hình 5.5. Năm hoạt động mới nhất của an trong bảng activity_logs (Kassandra).*

### 5.2.7. CB-07 — Đếm lượt đăng nhập trên Cassandra

Mục đích: đếm số bản ghi đăng nhập của `an` trong phân vùng `login_logs`.

```sql
SELECT count(*) FROM schedule_reminder.login_logs
WHERE user_id = '6b101321e1a14d7b8da5af50';
```

Kết quả trả về 16 lượt đăng nhập.

### 5.2.8. CB-08 — Sự kiện kèm nhãn trên Neo4j

Mục đích: lấy các sự kiện do `an` tạo cùng danh sách nhãn theo cạnh `TAGGED_WITH`.

```cypher
MATCH (u:User {username:'an'})-[:CREATED]->(e:Event)
OPTIONAL MATCH (e)-[:TAGGED_WITH]->(t:Tag)
RETURN e.title AS title, collect(t.name) AS tags ORDER BY title;
```

Kết quả trả về 3 sự kiện: “Họp nhóm đồ án NoSQL” với `["hoc-tap", "cong-viec"]`, “Ôn thi cuối kỳ” với `["hoc-tap"]`, “Đi bộ buổi sáng” với `["suc-khoe", "the-thao"]`.

![Hình 5.6. Đồ thị User, Event và Tag của an trên Neo4j Browser.](anh/hinh-5-9.png)

*Hình 5.6. Đồ thị User, Event và Tag của an trên Neo4j Browser.*

### 5.2.9. CB-09 — Đếm nút theo nhãn trên Neo4j

Mục đích: kiểm tra tổng số nút của từng nhãn để đối chiếu với dữ liệu MongoDB.

```cypher
MATCH (n) RETURN labels(n) AS label, count(*) AS total ORDER BY label;
```

Kết quả: nhãn `Event` có 8 nút, `Tag` có 6 nút, `User` có 5 nút.

### 5.2.10. CB-10 — Nhãn quan tâm của người dùng

Mục đích: lấy danh sách nhãn mà `an` đã đánh dấu `INTERESTED_IN`.

```cypher
MATCH (u:User {username:'an'})-[:INTERESTED_IN]->(t:Tag)
RETURN t.name AS tag ORDER BY tag;
```

Kết quả trả về hai nhãn `hoc-tap` và `the-thao`.

## 5.3. Mười truy vấn nâng cao

### 5.3.1. NC-01 — Tổng hợp sự kiện theo tháng và trạng thái

Mục đích: tách chuỗi năm-tháng từ `startAt` và gom nhóm hai chiều theo tháng, trạng thái.

```javascript
db.events.aggregate([
  { $project: { ym: { $dateToString: { format: "%Y-%m", date: "$startAt" } }, status: 1 } },
  { $group: { _id: { ym: "$ym", status: "$status" }, count: { $sum: 1 } } },
  { $sort: { "_id.ym": 1, "_id.status": 1 } }
])
```

Kết quả có một nhóm `{ _id: { ym: "2026-12", status: "pending" }, count: 8 }`.

### 5.3.2. NC-02 — Kết nối `events` và `users` bằng `$lookup`

Mục đích: nối `events` với `users` qua `userId` và đếm số sự kiện của từng tài khoản.

```javascript
db.events.aggregate([
  { $addFields: { userOid: { $toObjectId: "$userId" } } },
  { $lookup: { from: "users", localField: "userOid", foreignField: "_id", as: "user" } },
  { $unwind: "$user" },
  { $group: { _id: "$user.username", events: { $sum: 1 } } },
  { $sort: { events: -1, _id: 1 } }
])
```

Kết quả: `an` có 3 sự kiện, `binh` có 2, `chi` có 2 và `dung` có 1.

### 5.3.3. NC-03 — Tách mảng nhãn và đếm tần suất

Mục đích: trải phẳng mảng `tags` trong `events` để thống kê số lần dùng từng nhãn.

```javascript
db.events.aggregate([
  { $unwind: "$tags" },
  { $group: { _id: "$tags", count: { $sum: 1 } } },
  { $sort: { count: -1, _id: 1 } }
])
```

Kết quả: `hoc-tap` 5 lần, `cong-viec` 2, `suc-khoe` 2, `gia-dinh` 1, `the-thao` 1.

### 5.3.4. NC-04 — So sánh kế hoạch thực thi có và không có chỉ mục

Mục đích: đối chiếu `explain("executionStats")` giữa chỉ mục ghép `userId_1_startAt_1` và quét tuần tự bằng `hint({ $natural: 1 })`.

```javascript
const q = {
  userId: "6b101321e1a14d7b8da5af50",
  startAt: { $gte: ISODate("2026-12-01T00:00:00Z"), $lte: ISODate("2026-12-31T23:59:59Z") }
};
db.events.find(q).sort({ startAt: 1 }).explain("executionStats")
db.events.find(q).sort({ startAt: 1 }).hint({ $natural: 1 }).explain("executionStats")
```

Kết quả: khi dùng chỉ mục, truy vấn thực hiện `IXSCAN`, trả 3 tài liệu, đọc 3 khoá, không cần bước sắp xếp. Khi ép quét, truy vấn thực hiện `COLLSCAN` và `SORT`, đọc 8 tài liệu.

![Hình 5.7. Danh sách 7 chỉ mục của collection events (Mongo Express).](anh/hinh-5-4.png)

*Hình 5.7. Danh sách 7 chỉ mục của collection events (Mongo Express).*

### 5.3.5. NC-05 — Kiểm tra TTL khoá Redis

Mục đích: xác minh thời gian hết hạn của khoá phiên và bảng xếp hạng không đặt hạn.

```bash
k=$(docker exec sr_redis redis-cli --scan --pattern "session:*" | head -1)
docker exec sr_redis redis-cli TTL "$k"
docker exec sr_redis redis-cli PTTL "$k"
docker exec sr_redis redis-cli TTL leaderboard:productivity
```

Kết quả: khoá phiên còn khoảng 57.475 giây và giảm dần theo thời gian; `leaderboard:productivity` trả về -1, tức không đặt hạn.

![Hình 5.8. Thời gian sống còn lại của khoá phiên trên RedisInsight.](anh/hinh-5-5.png)

*Hình 5.8. Thời gian sống còn lại của khoá phiên trên RedisInsight.*

### 5.3.6. NC-06 — Thứ hạng, điểm và đếm theo khoảng điểm

Mục đích: lấy thứ hạng, điểm của `an` và số thành viên có điểm từ 100 đến 200.

```bash
docker exec sr_redis redis-cli ZREVRANK leaderboard:productivity 6b101321e1a14d7b8da5af50
docker exec sr_redis redis-cli ZSCORE leaderboard:productivity 6b101321e1a14d7b8da5af50
docker exec sr_redis redis-cli ZCOUNT leaderboard:productivity 100 200
```

Kết quả: `an` xếp hạng 1 tính từ 0, có 120 điểm và có 2 người đạt từ 100 đến 200 điểm.

### 5.3.7. NC-07 — Truy vấn theo partition key và clustering key

Mục đích: đọc tối đa 10 hoạt động của `an` trong tháng 12 từ một phân vùng duy nhất.

```sql
SELECT event_time, action FROM schedule_reminder.activity_logs
WHERE user_id = '6b101321e1a14d7b8da5af50'
  AND year_month = '2026-12'
  AND event_time >= '2026-12-11 04:00:00+0000'
LIMIT 10;
```

Kết quả trả về 10 dòng mới nhất trong phân vùng, không cần quét phân vùng khác.

### 5.3.8. NC-08 — Kiểm tra TTL bảng và TTL từng dòng

Mục đích: xác nhận TTL mặc định 90 ngày của ba bảng log và thời gian sống còn lại của dữ liệu.

```sql
SELECT table_name, default_time_to_live FROM system_schema.tables
WHERE keyspace_name = 'schedule_reminder';

SELECT action, target_id, TTL(target_id) AS ttl_target FROM schedule_reminder.activity_logs
WHERE user_id = '6b101321e1a14d7b8da5af50' AND year_month = '2026-12' LIMIT 20;
```

Kết quả: `activity_logs`, `activity_by_action`, `login_logs` có TTL 7.776.000, còn `daily_activity_stats` bằng 0. Giá trị `TTL(target_id)` giảm dần theo thời gian, ví dụ 7.771.602 giây.

![Hình 5.9. Cấu hình default_time_to_live của bốn bảng (Kassandra).](anh/hinh-5-8.png)

*Hình 5.9. Cấu hình default_time_to_live của bốn bảng (Kassandra).*

### 5.3.9. NC-09 — Gợi ý sự kiện bậc hai trên Neo4j

Mục đích: duyệt đường `User → Tag ← Event` để gợi ý sự kiện cùng nhãn quan tâm và không do chính người dùng tạo.

```cypher
MATCH (u:User {username:'an'})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
WHERE NOT (u)-[:CREATED]->(e)
RETURN e.title AS title, collect(t.name) AS matchedTags, count(t) AS score
ORDER BY score DESC LIMIT 5;
```

Kết quả trả về 3 sự kiện “Ôn tập nhóm NoSQL”, “Chuẩn bị bài thuyết trình”, “Họp câu lạc bộ học tập”, cùng khớp nhãn `hoc-tap` với điểm 1.

![Hình 5.10. Gợi ý sự kiện bậc hai cho an trên Neo4j Browser.](anh/hinh-5-10.png)

*Hình 5.10. Gợi ý sự kiện bậc hai cho an trên Neo4j Browser.*

### 5.3.10. NC-10 — Đường kết nối ngắn nhất

Mục đích: tìm chuỗi theo dõi ngắn nhất tối đa 3 bước giữa `an` và `chi`.

```cypher
MATCH p = shortestPath((a:User {username:'an'})-[:FOLLOWS*..3]-(b:User {username:'chi'}))
RETURN [n IN nodes(p) | n.username] AS chain, length(p) AS hops;
```

Kết quả trả về chuỗi `["an", "chi"]` với 1 bước.

## 5.4. Nhập và xuất dữ liệu

Mỗi CSDL dùng công cụ chuẩn của nền tảng để xuất và nhập lại: `mongoexport` và `mongoimport` cho MongoDB, `redis-cli SAVE` cho Redis, `COPY TO` và `COPY FROM` cho Cassandra, APOC và công cụ dump cho Neo4j. Kết quả ở Bảng 5.2.

**Bảng 5.2. Kết quả xuất và nhập dữ liệu trên bốn CSDL**

| CSDL | Cách xuất và nhập | Kết quả |
|---|---|---|
| MongoDB | Xuất ba collection `users`, `events`, `notes` ra JSON; nhập lại bằng `mongoimport --mode=merge` | Ba tệp 2.226 B, 4.712 B, 413 B; nhập lại không lỗi |
| Redis | `SAVE` tạo tệp RDB rồi sao chép ra ngoài; khởi động lại container để nạp | Tệp 3.284 B; nạp lại đủ 15 khoá |
| Cassandra | `COPY <bảng> TO` ra CSV có tiêu đề; nhập lại bằng `COPY FROM` | Bốn tệp CSV; nhập lại `login_logs` đủ 22 dòng |
| Neo4j | `apoc.export.cypher.all` và `neo4j-admin database dump` | Tệp Cypher 5.196 B với 19 nút, 28 cạnh; tệp dump 62.525 B |

## 5.5. Sao lưu và khôi phục

Trước khi khôi phục, nhóm em kiểm tra tính toàn vẹn của tệp: `gzip -t` hợp lệ, `redis-check-rdb` không lỗi, snapshot Cassandra đủ tệp dữ liệu và dump Neo4j đọc được. Với MongoDB, nhóm em thêm 2 sự kiện tạm, sao lưu bằng `mongodump --gzip`, xoá 2 sự kiện rồi phục hồi bằng `mongorestore --drop`. Số sự kiện đi từ 8 lên 10, xuống 8 và trở lại 10, sau đó xoá 2 bản ghi tạm để về 8. Kết quả bốn CSDL ở Bảng 5.3.

**Bảng 5.3. Kết quả sao lưu và khôi phục trên bốn CSDL**

| CSDL | Trạng thái trước | Tệp sao lưu | Phục hồi | Kết quả |
|---|---|---|---|---|
| MongoDB | 8 sự kiện | Tệp nén 2,5 KB | `mongorestore --drop` | 16 tài liệu khôi phục, 0 lỗi; trùng khớp |
| Redis | 15 khoá | RDB 3.284 B | Khởi động lại container nạp RDB | 15 khoá, trùng khớp |
| Cassandra | `login_logs` 22 dòng | Snapshot 692 KB và CSV | `COPY FROM` nạp từ CSV | 22 dòng, trùng khớp |
| Neo4j | 19 nút, 28 cạnh | Dump 62.525 B | Nạp lại database dump | 19 nút, 28 cạnh, trùng khớp |

## 5.6. Tổng kết chương 5

Chương này kiểm chứng lược đồ bằng 20 truy vấn trên dữ liệu thật và 10 hình chụp công cụ quản trị. Các truy vấn cho thấy chỉ mục ghép, chỉ mục text, TTL và cấu trúc phân vùng hoạt động đúng thiết kế. Quy trình xuất, nhập, sao lưu và khôi phục đã chạy trọn vòng cho cả bốn CSDL.
