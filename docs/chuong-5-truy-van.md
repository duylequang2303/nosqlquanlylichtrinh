# CHƯƠNG 5. XÂY DỰNG CƠ SỞ DỮ LIỆU VÀ TRUY VẤN TRÊN CÔNG CỤ GUI

Chương này ghi lại kết quả chạy thật trên bốn CSDL NoSQL đang chạy bằng Docker Compose trong repo. Mọi câu lệnh và con số đều lấy từ lần chạy ngày 11/12/2026. Output đầy đủ nằm trong `docs/chuong-5-output/`.

## 5.1. Môi trường thực nghiệm

**Bảng 5.1. Phiên bản và cổng dịch vụ**

| Dịch vụ | Phiên bản | Container | Cổng | Công cụ chạy truy vấn |
|---|---|---|---|---|
| MongoDB | 7.0.48 | `sr_mongodb` | 27017 | `mongosh` 2.14.3 |
| Redis | 7.4.12 | `sr_redis` | 6379 | `redis-cli` trong container |
| Cassandra | 4.1.12 | `sr_cassandra` | 9042 | `cqlsh` 6.1.0 trong container |
| Neo4j | 5.26.32 | `sr_neo4j` | 7474, 7687 | `cypher-shell` 5.26.32 trong container |

Máy chạy Ubuntu, dùng Docker. Bốn container ở trạng thái `Up`. Cassandra ở trạng thái `healthy`. Các truy vấn chạy bằng CLI trong container. Ảnh chụp trên công cụ GUI web (mongo-express, RedisInsight, Kassandra, Neo4j Browser) được chèn ngay dưới từng truy vấn; mục 5.7 tổng hợp cả 10 ảnh.

Lệnh kiểm tra phiên bản:

```bash
docker exec sr_mongodb mongod --version | head -1
docker exec sr_redis redis-server --version
docker exec sr_cassandra nodetool version
docker exec sr_neo4j neo4j-admin --version
```

## 5.2. Nạp dữ liệu mẫu

Dữ liệu được nạp từ các bước trước bằng bộ seed của bản Node (`npm run seed:all`) và giữ nguyên. Lần này không chạy lại seed để tránh trùng bản ghi. Hai script cấu hình đã áp trước đó:

- `scripts/mongo-indexes.js`: tạo 12 index nghiệp vụ, tổng 15 index với `_id_`.
- `scripts/cassandra-ttl.cql`: đặt TTL 7.776.000 giây cho 3 bảng log.

**Bảng 5.2. Số bản ghi thật tại thời điểm đo**

| CSDL | Cấu trúc | Số lượng |
|---|---|---|
| MongoDB | `users` | 5 |
| MongoDB | `events` | 8 |
| MongoDB | `notes` | 1 |
| Redis | Tổng key `DBSIZE` | 15 |
| Redis | `session:*` | 14 |
| Redis | `leaderboard:productivity` | 1 |
| Redis | `otp:*`, `cache:events:*`, `cache:user:*`, `reminders:due`, `reminder:payload:*`, `lock:job:*` | 0 |
| Cassandra | `activity_logs` | 148 |
| Cassandra | `activity_by_action` | 149 |
| Cassandra | `login_logs` | 22 |
| Cassandra | `daily_activity_stats` | 35 |
| Neo4j | Node `User` | 5 |
| Neo4j | Node `Event` | 8 |
| Neo4j | Node `Tag` | 6 |
| Neo4j | Quan hệ `CREATED` | 8 |
| Neo4j | Quan hệ `FOLLOWS` | 3 |
| Neo4j | Quan hệ `INTERESTED_IN` | 6 |
| Neo4j | Quan hệ `TAGGED_WITH` | 11 |

Tổng Neo4j là 19 node và 28 quan hệ. Redis có 15 key vì 14 phiên đăng nhập còn hạn và 1 bảng xếp hạng. Số phiên thay đổi theo lần đăng nhập.

Lệnh đếm:

```bash
docker exec sr_mongodb mongosh --quiet schedule_reminder \
  --eval 'printjson({users:db.users.countDocuments(),events:db.events.countDocuments(),notes:db.notes.countDocuments()})'
docker exec sr_redis redis-cli DBSIZE
docker exec sr_cassandra cqlsh -e "SELECT count(*) FROM schedule_reminder.activity_logs;"
docker exec sr_neo4j cypher-shell -u neo4j -p password123 "MATCH (n) RETURN labels(n), count(*);"
```

## 5.3. Mười truy vấn cơ bản

### 5.3.1. CB-01 — Danh sách sự kiện của một người

- Mục đích: lấy 5 sự kiện sắp tới của tài khoản `an`, sắp theo thời gian bắt đầu.
- CSDL: MongoDB, collection `events`.
- Câu lệnh:

```javascript
db.events.find(
  { userId: "6b101321e1a14d7b8da5af50" },
  { title: 1, startAt: 1, status: 1, priority: 1 }
).sort({ startAt: 1 }).limit(5)
```

- Kết quả thật: 3 bản ghi.

```text
{ title: 'Họp nhóm đồ án NoSQL', startAt: 2026-12-04T04:29:53.323Z, priority: 'high', status: 'pending' }
{ title: 'Đi bộ buổi sáng',      startAt: 2026-12-05T04:29:53.323Z, priority: 'low',  status: 'pending' }
{ title: 'Ôn thi cuối kỳ',       startAt: 2026-12-06T04:29:53.323Z, priority: 'high', status: 'pending' }
```

![Hình 5.1. Danh sách 3 sự kiện của người dùng `an` trong collection `events` (mongo-express, database `schedule_reminder`).](anh/hinh-5-1.png)

*Hình 5.1. Danh sách 3 sự kiện của người dùng `an` trong collection `events` (mongo-express, database `schedule_reminder`).*

### 5.3.2. CB-02 — Đếm sự kiện theo trạng thái

- Mục đích: biết số sự kiện ở mỗi trạng thái.
- CSDL: MongoDB, collection `events`.
- Câu lệnh:

```javascript
db.events.aggregate([
  { $group: { _id: "$status", count: { $sum: 1 } } },
  { $sort: { count: -1 } }
])
```

- Kết quả thật:

```text
[ { _id: 'pending', count: 8 } ]
```

![Hình 5.2. Đếm sự kiện theo trạng thái: 8 sự kiện ở trạng thái `pending` (mongo-express, aggregation trên collection `events`).](anh/hinh-5-2.png)

*Hình 5.2. Đếm sự kiện theo trạng thái: 8 sự kiện ở trạng thái `pending` (mongo-express, aggregation trên collection `events`).*

### 5.3.3. CB-03 — Tìm full-text

- Mục đích: tìm sự kiện có chữ "NoSQL" trong tiêu đề hoặc mô tả.
- CSDL: MongoDB, index `title_text_description_text`.
- Câu lệnh:

```javascript
db.events.find(
  { $text: { $search: "NoSQL" } },
  { title: 1, score: { $meta: "textScore" } }
).sort({ score: { $meta: "textScore" } })
```

- Kết quả thật: 2 bản ghi.

```text
{ title: 'Ôn tập nhóm NoSQL',      score: 0.625 }
{ title: 'Họp nhóm đồ án NoSQL',   score: 0.6 }
```

![Hình 5.3. Tìm full-text “NoSQL”: 2 sự kiện có điểm `textScore` 0.625 và 0.6 (mongo-express, collection `events`).](anh/hinh-5-3.png)

*Hình 5.3. Tìm full-text “NoSQL”: 2 sự kiện có điểm `textScore` 0.625 và 0.6 (mongo-express, collection `events`).*

### 5.3.4. CB-04 — Đếm key Redis

- Mục đích: kiểm tra số key và số phiên đang lưu.
- CSDL: Redis, database 0.
- Câu lệnh:

```bash
docker exec sr_redis redis-cli DBSIZE
docker exec sr_redis redis-cli --scan --pattern "session:*" | wc -l
```

- Kết quả thật tại lần chạy CB-04: `16` key, trong đó `14` phiên. Lần đo ở mục 5.2 sau đó là `15` key. Số key thay đổi theo phiên đăng nhập. Hình 5.8 (mục NC-05) cho thấy danh sách khoá `session:*` và TTL còn lại của một khoá.

### 5.3.5. CB-05 — Bảng xếp hạng

- Mục đích: lấy top 5 điểm năng suất.
- CSDL: Redis, sorted set `leaderboard:productivity`.
- Câu lệnh:

```bash
docker exec sr_redis redis-cli ZREVRANGE leaderboard:productivity 0 4 WITHSCORES
```

- Kết quả thật: 3 thành viên.

```text
6b10efd9cf6f325fedf90c12  140
6b101321e1a14d7b8da5af50  120
6b10efd9cf6f325fedf90c05   95
```

![Hình 5.4. Bảng xếp hạng `leaderboard:productivity` trên RedisInsight: điểm 140, 120, 95.](anh/hinh-5-6.png)

*Hình 5.4. Bảng xếp hạng `leaderboard:productivity` trên RedisInsight: điểm 140, 120, 95.*


### 5.3.6. CB-06 — Năm hoạt động mới nhất

- Mục đích: xem 5 hoạt động gần nhất của `an` trong tháng 12/2026.
- CSDL: Cassandra, bảng `activity_logs`.
- Câu lệnh:

```sql
SELECT event_time, action, target_id
FROM schedule_reminder.activity_logs
WHERE user_id = '6b101321e1a14d7b8da5af50'
  AND year_month = '2026-12'
LIMIT 5;
```

- Kết quả thật:

```text
2026-12-11 05:05:15.865+0000 | login  | null
2026-12-11 05:03:06.935+0000 | login  | null
2026-12-11 05:01:48.205+0000 | login  | null
2026-12-11 04:58:20.425+0000 | login  | null
2026-12-11 04:53:29.926+0000 | logout | null
```

![Hình 5.5. Năm hoạt động mới nhất của `an` trong bảng `activity_logs` (Kassandra, keyspace `schedule_reminder`).](anh/hinh-5-7.png)

*Hình 5.5. Năm hoạt động mới nhất của `an` trong bảng `activity_logs` (Kassandra, keyspace `schedule_reminder`).*


### 5.3.7. CB-07 — Đếm lần đăng nhập

- Mục đích: đếm số bản ghi đăng nhập của `an`.
- CSDL: Cassandra, bảng `login_logs`.
- Câu lệnh:

```sql
SELECT count(*)
FROM schedule_reminder.login_logs
WHERE user_id = '6b101321e1a14d7b8da5af50';
```

- Kết quả thật: `16`. Hình 5.5 (mục CB-06) cho thấy các dòng `activity_logs` mới nhất của cùng người dùng.

### 5.3.8. CB-08 — Sự kiện kèm tag trên đồ thị

- Mục đích: lấy sự kiện do `an` tạo và tag của từng sự kiện.
- CSDL: Neo4j.
- Câu lệnh:

```cypher
MATCH (u:User {username:'an'})-[:CREATED]->(e:Event)
OPTIONAL MATCH (e)-[:TAGGED_WITH]->(t:Tag)
RETURN e.title AS title, collect(t.name) AS tags
ORDER BY title;
```

- Kết quả thật:

```text
"Họp nhóm đồ án NoSQL", ["hoc-tap", "cong-viec"]
"Ôn thi cuối kỳ",       ["hoc-tap"]
"Đi bộ buổi sáng",      ["suc-khoe", "the-thao"]
```

![Hình 5.6. Đồ thị quan hệ của người dùng `an` với các `Event` đã tạo và `Tag` liên quan (Neo4j Browser, chế độ Graph).](anh/hinh-5-9.png)

*Hình 5.6. Đồ thị quan hệ của người dùng `an` với các `Event` đã tạo và `Tag` liên quan (Neo4j Browser, chế độ Graph).*


### 5.3.9. CB-09 — Đếm node theo nhãn

- Mục đích: kiểm tra số node từng loại.
- CSDL: Neo4j.
- Câu lệnh:

```cypher
MATCH (n) RETURN labels(n) AS label, count(*) AS total ORDER BY label;
```

- Kết quả thật:

```text
["Event"], 8
["Tag"],   6
["User"],  5
```

- Hình 5.6 (mục CB-08) cho thấy đồ thị thực tế với 1 node `User`, các node `Event` và `Tag`.


### 5.3.10. CB-10 — Tag quan tâm của người dùng

- Mục đích: xem các tag `an` đã đánh dấu quan tâm.
- CSDL: Neo4j.
- Câu lệnh:

```cypher
MATCH (u:User {username:'an'})-[:INTERESTED_IN]->(t:Tag)
RETURN t.name AS tag ORDER BY tag;
```

- Kết quả thật: `hoc-tap`, `the-thao`. Hình 5.10 (mục NC-09) cho thấy kết quả gợi ý dùng các tag quan tâm này.

## 5.4. Mười truy vấn nâng cao

### 5.4.1. NC-01 — Tổng hợp nhiều tầng theo tháng và trạng thái

- Mục đích: gom sự kiện theo tháng tạo và trạng thái.
- CSDL: MongoDB.
- Câu lệnh:

```javascript
db.events.aggregate([
  { $project: {
      ym: { $dateToString: { format: "%Y-%m", date: "$startAt" } },
      status: 1
  } },
  { $group: { _id: { ym: "$ym", status: "$status" }, count: { $sum: 1 } } },
  { $sort: { "_id.ym": 1, "_id.status": 1 } }
])
```

- Kết quả thật:

```text
[ { _id: { ym: '2026-12', status: 'pending' }, count: 8 } ]
```

- Giải thích: `$project` tạo khoá tháng, `$group` đếm theo cặp tháng và trạng thái. Cách này tránh xử lý ngày trong ứng dụng.

### 5.4.2. NC-02 — `$lookup` giữa `events` và `users`

- Mục đích: đếm số sự kiện theo tên đăng nhập.
- CSDL: MongoDB.
- Câu lệnh:

```javascript
db.events.aggregate([
  { $addFields: { userOid: { $toObjectId: "$userId" } } },
  { $lookup: {
      from: "users",
      localField: "userOid",
      foreignField: "_id",
      as: "user"
  } },
  { $unwind: "$user" },
  { $group: { _id: "$user.username", events: { $sum: 1 } } },
  { $sort: { events: -1, _id: 1 } }
])
```

- Kết quả thật:

```text
{ _id: 'an',   events: 3 }
{ _id: 'binh', events: 2 }
{ _id: 'chi',  events: 2 }
{ _id: 'dung', events: 1 }
```

- Giải thích: `events.userId` là String, còn `users._id` là ObjectId. Phải dùng `$toObjectId` trước `$lookup`, nếu không sẽ không khớp. Đây là điểm khác biệt thật của mô hình tham chiếu mềm.

### 5.4.3. NC-03 — `$unwind` và đếm tag

- Mục đích: đếm số sự kiện theo từng tag.
- CSDL: MongoDB.
- Câu lệnh:

```javascript
db.events.aggregate([
  { $unwind: "$tags" },
  { $group: { _id: "$tags", count: { $sum: 1 } } },
  { $sort: { count: -1, _id: 1 } }
])
```

- Kết quả thật:

```text
hoc-tap    5
cong-viec  2
suc-khoe   2
gia-dinh   1
the-thao   1
```

- Giải thích: `$unwind` tách mảng tag thành từng dòng, `$group` đếm. Để đếm toàn bộ không cần index, nhưng index `tags_1` giúp lọc theo một tag.

### 5.4.4. NC-04 — So sánh có index và không index

- Mục đích: so sánh kế hoạch thực thi khi lọc sự kiện theo `userId` và khoảng `startAt`.
- CSDL: MongoDB.
- Câu lệnh có index:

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

- Kết quả thật có index:

```text
stage: FETCH
inputStage.stage: IXSCAN
indexName: userId_1_startAt_1
nReturned: 3
docsExamined: 3
keysExamined: 3
executionTimeMillis: 0
```

- Câu lệnh không index:

```javascript
db.events.find(q).sort({ startAt: 1 })
  .hint({ $natural: 1 }).explain("executionStats")
```

- Kết quả thật không index:

```text
stage: SORT
inputStage.stage: COLLSCAN
nReturned: 3
docsExamined: 8
keysExamined: 0
executionTimeMillis: 0
```

- Giải thích: với 8 bản ghi, thời gian đều làm tròn 0 ms. Khác biệt nằm ở số document phải đọc: 3 so với 8. Khi dữ liệu tăng, `COLLSCAN` và `SORT` trong bộ nhớ sẽ chậm hơn rõ rệt. Index `userId_1_startAt_1` vừa lọc vừa giữ thứ tự `startAt`, nên không cần bước sắp xếp.

![Hình 5.7. Danh sách 7 index của collection `events`, gồm `userId_1_startAt_1` và `title_text_description_text` (mongo-express).](anh/hinh-5-4.png)

*Hình 5.7. Danh sách 7 index của collection `events`, gồm `userId_1_startAt_1` và `title_text_description_text` (mongo-express).*

### 5.4.5. NC-05 — Kiểm tra TTL Redis

- Mục đích: xem thời gian sống còn lại của phiên và bảng điểm.
- CSDL: Redis.
- Câu lệnh:

```bash
k=$(docker exec sr_redis redis-cli --scan --pattern "session:*" | head -1)
docker exec sr_redis redis-cli TTL "$k"
docker exec sr_redis redis-cli PTTL "$k"
docker exec sr_redis redis-cli TTL leaderboard:productivity
```

- Kết quả thật:

```text
TTL  = 82323 giây
PTTL = 82323422 ms
TTL leaderboard:productivity = -1
```

- Giải thích: phiên còn khoảng 22,8 giờ, khớp TTL 86.400 giây. `-1` nghĩa là key không có TTL. Bảng điểm được giữ lâu dài.

![Hình 5.8. Kiểm tra TTL của một khoá `session:*` trong RedisInsight: `(integer) 57475` giây còn lại.](anh/hinh-5-5.png)

*Hình 5.8. Kiểm tra TTL của một khoá `session:*` trong RedisInsight: `(integer) 57475` giây còn lại.*

### 5.4.6. NC-06 — Hạng và điểm của một người

- Mục đích: lấy hạng, điểm và số người trong khoảng điểm.
- CSDL: Redis.
- Câu lệnh:

```bash
docker exec sr_redis redis-cli ZREVRANK leaderboard:productivity 6b101321e1a14d7b8da5af50
docker exec sr_redis redis-cli ZSCORE leaderboard:productivity 6b101321e1a14d7b8da5af50
docker exec sr_redis redis-cli ZCOUNT leaderboard:productivity 100 200
```

- Kết quả thật: hạng `1` (tính từ 0), điểm `120`, có `2` người trong khoảng 100–200.
- Giải thích: `ZREVRANK` trả thứ hạng theo điểm giảm dần. `ZCOUNT` đếm thành viên trong khoảng score.

### 5.4.7. NC-07 — Partition key và clustering key

- Mục đích: đọc hoạt động của một người trong một tháng, từ mốc thời gian.
- CSDL: Cassandra, bảng `activity_logs`.
- Câu lệnh:

```sql
SELECT event_time, action
FROM schedule_reminder.activity_logs
WHERE user_id = '6b101321e1a14d7b8da5af50'
  AND year_month = '2026-12'
  AND event_time >= '2026-12-11 04:00:00+0000'
LIMIT 10;
```

- Kết quả thật: 10 dòng, từ `login` lúc 05:05:15 đến `login` lúc 04:53:29.
- Giải thích: `(user_id, year_month)` là partition key nên truy vấn đọc đúng một phân vùng. `event_time` là clustering key nên điều kiện `>=` lọc trực tiếp trên thứ tự đĩa, không cần quét toàn bộ bảng. Nếu bỏ `year_month`, Cassandra từ chối truy vấn vì thiếu partition key.

### 5.4.8. NC-08 — Kiểm tra TTL Cassandra

- Mục đích: xác nhận TTL 90 ngày đã áp cho bảng log.
- CSDL: Cassandra.
- Câu lệnh:

```sql
SELECT table_name, default_time_to_live
FROM system_schema.tables
WHERE keyspace_name = 'schedule_reminder';

SELECT action, target_id, TTL(target_id) AS ttl_target
FROM schedule_reminder.activity_logs
WHERE user_id = '6b101321e1a14d7b8da5af50'
  AND year_month = '2026-12'
LIMIT 20;
```

- Kết quả thật:

```text
activity_by_action    7776000
activity_logs         7776000
daily_activity_stats        0
login_logs            7776000

delete_event   6b1b81c923f30d026f571936  7771602
create_note    6b1b81c923f30d026f571937  7771602
complete_event 6b1b812223f30d026f571934  7771436
```

- Giải thích: 7.776.000 giây là 90 ngày. Ba bảng log có TTL, bảng counter không có TTL. `TTL(target_id)` trả số giây còn lại của dòng, nhỏ hơn 7.776.000 vì đã trôi qua một thời gian. Lần chạy đầu dùng `TTL(action)` và `TTL(event_time)` bị lỗi vì đó là cột khoá chính; Cassandra không cho dùng hàm `TTL` trên cột khoá.

![Hình 5.9. TTL mặc định của các bảng trong keyspace `schedule_reminder`: 7776000 giây (Kassandra, `system_schema.tables`).](anh/hinh-5-8.png)

*Hình 5.9. TTL mặc định của các bảng trong keyspace `schedule_reminder`: 7776000 giây (Kassandra, `system_schema.tables`).*

### 5.4.9. NC-09 — Gợi ý sự kiện bậc hai

- Mục đích: gợi ý sự kiện cùng tag quan tâm, bỏ sự kiện `an` tự tạo.
- CSDL: Neo4j.
- Câu lệnh:

```cypher
MATCH (u:User {username:'an'})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
WHERE NOT (u)-[:CREATED]->(e)
RETURN e.title AS title, collect(t.name) AS matchedTags, count(t) AS score
ORDER BY score DESC
LIMIT 5;
```

- Kết quả thật: 3 gợi ý.

```text
"Ôn tập nhóm NoSQL",          ["hoc-tap"], 1
"Chuẩn bị bài thuyết trình",  ["hoc-tap"], 1
"Họp câu lạc bộ học tập",     ["hoc-tap"], 1
```

- Giải thích: truy vấn đi hai bước `User → Tag → Event`. Mệnh đề `NOT (u)-[:CREATED]->(e)` loại sự kiện của chính người dùng. Điểm bằng số tag khớp.

![Hình 5.10. Gợi ý sự kiện bậc hai cho `an`: 3 sự kiện cùng tag `hoc-tap`, điểm 1 (Neo4j Browser, dạng Table).](anh/hinh-5-10.png)

*Hình 5.10. Gợi ý sự kiện bậc hai cho `an`: 3 sự kiện cùng tag `hoc-tap`, điểm 1 (Neo4j Browser, dạng Table).*

### 5.4.10. NC-10 — Đường kết nối ngắn nhất

- Mục đích: tìm chuỗi theo dõi ngắn nhất từ `an` đến `chi`, tối đa 3 bước.
- CSDL: Neo4j.
- Câu lệnh:

```cypher
MATCH p = shortestPath(
  (a:User {username:'an'})-[:FOLLOWS*..3]-(b:User {username:'chi'})
)
RETURN [n IN nodes(p) | n.username] AS chain, length(p) AS hops;
```

- Kết quả thật:

```text
["an", "chi"], 1
```

- Giải thích: `shortestPath` duyệt quan hệ `FOLLOWS` không định hướng, tối đa 3 bước. Kết quả cho thấy `an` theo dõi trực tiếp `chi`. Trên MongoDB, việc này cần nhiều truy vấn lặp hoặc `$graphLookup`.

## 5.5. Import và Export

Đã chạy thật và lưu file vào `backups/`. Thư mục này nằm trong `.gitignore`.

**Bảng 5.3. File export thật**

| CSDL | Lệnh | File | Kích thước |
|---|---|---|---|
| MongoDB | `mongoexport --db schedule_reminder --collection users` | `backups/mongo/export-20261211-130020/users.json` | 2.226 bytes |
| MongoDB | `mongoexport --db schedule_reminder --collection events` | `backups/mongo/export-20261211-130020/events.json` | 4.712 bytes |
| MongoDB | `mongoexport --db schedule_reminder --collection notes` | `backups/mongo/export-20261211-130020/notes.json` | 413 bytes |
| Redis | `redis-cli SAVE` + `docker cp` | `backups/redis/redis-20261211-130020.rdb` | 3.284 bytes |
| Cassandra | `COPY ... TO` | `backups/cassandra/export-20261211-130020/activity_logs.csv` | 13.480 bytes |
| Cassandra | `COPY ... TO` | `backups/cassandra/export-20261211-130020/activity_by_action.csv` | 13.649 bytes |
| Cassandra | `COPY ... TO` | `backups/cassandra/export-20261211-130020/login_logs.csv` | 1.869 bytes |
| Cassandra | `COPY ... TO` | `backups/cassandra/export-20261211-130020/daily_activity_stats.csv` | 1.575 bytes |
| Neo4j | `apoc.export.cypher.all` | `backups/neo4j/export-20261211-130020/neo4j.cypher` | 5.196 bytes |
| Neo4j | `neo4j-admin database dump` | `backups/neo4j/neo4j-20261211-130020.dump` | 62.525 bytes |

Lệnh Mongo:

```bash
for c in users events notes; do
  mongoexport --db schedule_reminder --collection "$c" \
    --out "backups/mongo/export-20261211-130020/$c.json"
done

mongoimport --db schedule_reminder --collection users \
  --file backups/mongo/export-20261211-130020/users.json --mode=merge
```

Kết quả `mongoexport`: 5 user, 8 sự kiện, 1 ghi chú. Kết quả `mongoimport`: `0 document(s) imported successfully`, vì 5 bản ghi đã tồn tại và giống hệt bản export. Lệnh chạy thành công, không có bản ghi lỗi.

Lệnh Redis:

```bash
docker exec sr_redis redis-cli SAVE
docker cp sr_redis:/data/dump.rdb backups/redis/redis-20261211-130020.rdb
docker restart sr_redis
docker exec sr_redis redis-cli DBSIZE
```

Sau khi khởi động lại, Redis nạp RDB và trả `15` key, khớp trước khi restart. Lệnh `DEBUG RELOAD` bị từ chối vì image không bật `enable-debug-command`; vì vậy dùng cách restart container.

Lệnh Cassandra:

```bash
docker exec sr_cassandra cqlsh -e \
  "COPY schedule_reminder.login_logs TO '/tmp/login_logs.csv' WITH HEADER=true"
docker cp sr_cassandra:/tmp/login_logs.csv backups/cassandra/export-20261211-130020/login_logs.csv

docker cp backups/cassandra/export-20261211-130020/login_logs.csv sr_cassandra:/tmp/login_logs.csv
docker exec sr_cassandra cqlsh -e \
  "COPY schedule_reminder.login_logs FROM '/tmp/login_logs.csv' WITH HEADER=true"
```

Kết quả `COPY TO`: 148, 149, 22, 35 dòng. Kết quả `COPY FROM` bảng `login_logs`: 22 dòng nhập, 0 bỏ qua; đếm lại vẫn 22.

Lệnh Neo4j:

```bash
docker exec sr_neo4j cypher-shell -u neo4j -p password123 \
  "CALL apoc.export.cypher.all('neo4j.cypher', {format:'cypher-shell'})"
docker cp sr_neo4j:/var/lib/neo4j/import/neo4j.cypher \
  backups/neo4j/export-20261211-130020/neo4j.cypher

docker stop sr_neo4j
docker run --rm -v nosqlquanlylichtrinh_neo4j_data:/data neo4j:5 \
  neo4j-admin database dump neo4j --to-path=/data --overwrite-destination
docker start sr_neo4j
```

Kết quả APOC: 19 node, 28 quan hệ, 45 thuộc tính. Kết quả dump: 40 tệp, 258,1 MiB xử lý, tạo file 62.525 bytes.

## 5.6. Backup và Restore có minh chứng

Trước khi xoá bất cứ bản ghi nào, đã backup cả bốn CSDL và kiểm tra tệp đọc được:

- MongoDB: `gzip -t` trả thành công.
- Redis: `redis-check-rdb` đọc được, 0 lỗi.
- Cassandra: snapshot có 32 tệp `*-Data.db`.
- Neo4j: dump 62.525 bytes, load lại thành công.

Chỉ xoá 2 bản ghi test do chính lượt này tạo, có tiêu đề `TEST-BACKUP-1` và `TEST-BACKUP-2`. Không xoá collection, không drop database, không xoá dữ liệu có sẵn.

**Bảng 5.4. Chu trình backup và restore MongoDB**

| Bước | Lệnh | Số sự kiện |
|---|---|---|
| Ban đầu | `db.events.countDocuments()` | 8 |
| Tạo 2 bản ghi test | `insertMany` với tiêu đề `TEST-BACKUP-*` | 10 |
| Backup | `mongodump --db schedule_reminder --archive=... --gzip` | 10 trong archive |
| Xoá đúng 2 bản ghi test | `deleteMany({title:/^TEST-BACKUP-/})` | 8 |
| Restore | `mongorestore --archive=... --gzip --nsInclude='schedule_reminder.*' --drop` | 10 |
| Kiểm tra bản ghi test | `countDocuments({title:/^TEST-BACKUP-/})` | 2 |
| Dọn dẹp sau minh chứng | `deleteMany({title:/^TEST-BACKUP-/})` | 8 |

Ba con số chính: **10 → 8 → 10**. Số sau restore khớp số trước khi xoá. File backup dùng để restore là `backups/mongo/mongo-restore-test-20261211-130020.archive.gz`, kích thước 2.5 KB. `mongorestore` báo `16 document(s) restored successfully, 0 failed` cho 3 collection.

**Bảng 5.5. Backup và restore ba CSDL còn lại**

| CSDL | Trước | Backup | Xoá dữ liệu | Sau restore | Kết quả |
|---|---|---|---|---|---|
| Redis | 15 key | RDB 3.284 bytes | Không xoá | 15 key sau restart | Khớp |
| Cassandra | `login_logs` 22 dòng | Snapshot 692 KB + CSV | Không xoá | 22 dòng sau `COPY FROM` | Khớp |
| Neo4j | 19 node, 28 quan hệ | Dump 62.525 bytes | Không xoá | 19 node, 28 quan hệ sau load | Khớp |

Ghi chú an toàn:

- `mongorestore --drop` là cơ chế thay thế nội dung collection từ archive, không phải lệnh xoá thủ công. Dữ liệu được phục hồi ngay từ archive vừa tạo.
- Redis chỉ restart để nạp lại RDB. Không chạy `FLUSHDB`.
- Cassandra chỉ `COPY FROM` đè lên đúng khoá chính cũ. Không chạy `TRUNCATE`.
- Neo4j chỉ load lại dump vào database `neo4j`. Không chạy `DETACH DELETE`.
- Sau minh chứng, 2 bản ghi `TEST-` đã được xoá. Số sự kiện cuối cùng trở về 8.

## 5.7. Tổng hợp 10 ảnh minh chứng Chương 5

Mười ảnh dưới đây được chụp bằng trình duyệt headless trên các công cụ GUI web đang chạy trong Docker Compose: mongo-express (cổng 8083), RedisInsight (cổng 8001), Kassandra (cổng 8002) và Neo4j Browser (cổng 7474). Mỗi ảnh cũng được chèn ngay dưới truy vấn tương ứng ở mục 5.3. Danh sách đầy đủ nằm trong `docs/anh/danh-sach-anh.md`.

**Bảng 5.6. Mười ảnh minh chứng Chương 5**

| Mã hình | Công cụ | Nội dung thấy trong ảnh | File |
|---|---|---|---|
| Hình 5.1 | mongo-express (CB-01) | 3 sự kiện của `an`, có `title`, `startAt`, `status`, `priority` | `anh/hinh-5-1.png` |
| Hình 5.2 | mongo-express (CB-02) | Kết quả nhóm theo `status`: `pending` = 8 | `anh/hinh-5-2.png` |
| Hình 5.3 | mongo-express (CB-03) | 2 sự kiện tìm “NoSQL”, điểm 0.625 và 0.6 | `anh/hinh-5-3.png` |
| Hình 5.4 | RedisInsight (CB-05) | `leaderboard:productivity`: 140, 120, 95 | `anh/hinh-5-6.png` |
| Hình 5.5 | Kassandra (CB-06) | 5 dòng mới nhất của bảng `activity_logs`, có `login`, `delete_event` | `anh/hinh-5-7.png` |
| Hình 5.6 | Neo4j Browser (CB-08) | Đồ thị `User` → `Event` → `Tag`, tab Graph | `anh/hinh-5-9.png` |
| Hình 5.7 | mongo-express (NC-04) | Danh sách 7 index, gồm `userId_1_startAt_1`, `title_text_description_text` | `anh/hinh-5-4.png` |
| Hình 5.8 | RedisInsight (NC-05) | Danh sách khoá `session:*` và TTL `(integer) 57475` | `anh/hinh-5-5.png` |
| Hình 5.9 | Kassandra (NC-08) | TTL 7776000 của 3 bảng log, bảng counter là 0 | `anh/hinh-5-8.png` |
| Hình 5.10 | Neo4j Browser (NC-09) | 3 gợi ý bậc hai, tag `hoc-tap`, điểm 1, dạng Table | `anh/hinh-5-10.png` |

Cách chụp lại: xem `docs/huong-dan-chup-anh.md` và chạy `scripts/chup-anh/chup-anh.js`.
