# CHƯƠNG 2. TỔNG QUAN NOSQL VÀ TÌM HIỂU CÔNG CỤ

Chương này tóm tắt các khái niệm NoSQL cần cho đồ án và đi sâu bốn hệ quản trị đang dùng. Cuối chương là các công cụ giao diện hỗ trợ kiểm tra dữ liệu.

## 2.1. Tổng quan NoSQL

### 2.1.1. Khái niệm và so sánh với RDBMS

NoSQL là nhóm hệ quản trị không dùng mô hình bảng quan hệ làm trung tâm. Mỗi hệ chọn một mô hình dữ liệu riêng như tài liệu, key-value, cột hoặc đồ thị. Thuật ngữ này xuất hiện khi các ứng dụng web cần lưu lượng dữ liệu lớn, mô hình thay đổi nhanh và độ trễ đọc ghi thấp. Cách thiết kế của NoSQL bắt đầu từ truy vấn thực tế thay vì chuẩn hoá bảng trước.

Cơ sở dữ liệu quan hệ lưu dữ liệu trong bảng có lược đồ cố định và liên kết bằng khoá ngoại. Hệ quản trị NoSQL linh hoạt hơn ở cấu trúc từng bản ghi, nhưng phải trả giá bằng việc tự quản lý trùng lặp dữ liệu. Bảng 2.1 so sánh các điểm khác biệt chính giữa hai nhóm. Đây là cơ sở để nhóm em chọn bốn hệ cho bốn vai trò khác nhau trong ứng dụng.

Lược đồ trong RDBMS được xác định trước khi ghi dữ liệu, nên mọi hàng trong bảng có cùng tập cột. NoSQL thường theo hướng đọc lược đồ: cấu trúc dữ liệu nằm ngay trong tài liệu và ứng dụng tự xử lý khi trường mới xuất hiện. Cách này giúp thêm trường nhanh nhưng dễ sinh dữ liệu không thống nhất nếu thiếu quy ước. Nhóm em vì vậy vẫn ghi rõ cấu trúc cần có cho từng collection và dùng chỉ mục để bảo vệ truy vấn chính.

**Bảng 2.1. So sánh RDBMS và NoSQL**

| Tiêu chí | RDBMS | NoSQL |
|---|---|---|
| Mô hình dữ liệu | Bảng, hàng, cột, khoá ngoại | Tài liệu, key-value, cột, đồ thị |
| Lược đồ | Cố định, thay đổi cần migration | Linh hoạt hoặc thiết kế theo truy vấn |
| Mở rộng | Chủ yếu nâng cấu hình máy | Dễ chia dữ liệu ngang qua nhiều nút |
| Giao dịch | ACID đầy đủ, phạm vi nhiều bảng | Thường BASE hoặc ACID cục bộ theo tài liệu, bản ghi |
| Truy vấn kết nối | Phép JOIN mạnh, tối ưu tốt | Hạn chế JOIN; dữ liệu thường lồng hoặc phi chuẩn hoá |
| Phù hợp nhất | Nghiệp vụ nhiều quan hệ, cần nhất quán chặt | Dữ liệu lớn, đọc ghi nhanh, mô hình thay đổi |

### 2.1.2. Ưu điểm và nhược điểm

Ưu điểm chính của NoSQL là linh hoạt lược đồ, dễ mở rộng ngang và tối ưu theo mẫu truy cập. Hệ thống có thể chọn công cụ đúng cho từng loại dữ liệu như cache, log hay đồ thị. Nhiều hệ có sẵn TTL, cột đếm hoặc truy vấn đường dẫn giúp mã nguồn gọn hơn. Khi dữ liệu tăng, việc thêm nút vào cụm thường đơn giản hơn nâng cấu hình một máy chủ lớn.

Nhược điểm là nhất quán thường yếu hơn SQL nếu chạy nhiều nút. Việc thiếu JOIN đặt áp lực lên khâu thiết kế lược đồ và đồng bộ dữ liệu giữa các hệ. Vận hành nhiều CSDL cũng tốn công cấu hình, sao lưu và theo dõi hơn một hệ duy nhất. Với dữ liệu vừa và ít quan hệ, một CSDL quan hệ có thể đơn giản hơn. Nhóm em chọn NoSQL cho đồ án vì bài toán có cả log tăng liên tục, dữ liệu tạm TTL ngắn và quan hệ nhiều bước, khó gom vào một lược đồ bảng gọn gàng.

NoSQL không thay thế hoàn toàn RDBMS trong mọi bài toán. Hệ thống vẫn cần quy ước dữ liệu, kiểm tra đầu vào và cơ chế sao lưu như với CSDL quan hệ. Điểm khác là quy ước nằm ở tầng ứng dụng nhiều hơn và mỗi CSDL chỉ giữ phần dữ liệu đúng thế mạnh. Nhóm em chấp nhận đánh đổi này để luyện cách thiết kế lược đồ theo mẫu truy cập.

### 2.1.3. ACID, BASE và định lý CAP

ACID gồm bốn tính chất của giao dịch: nguyên tử, nhất quán, cô lập và bền vững. BASE nhấn mạnh trạng thái cơ bản luôn sẵn dùng, nhất quán mềm và nhất quán cuối cùng. Bảng 2.2 tóm tắt khác biệt giữa hai cách tiếp cận.

**Bảng 2.2. So sánh ACID và BASE**

| Đặc tính | ACID | BASE |
|---|---|---|
| Mục tiêu | Giao dịch đúng ngay sau khi cam kết | Hệ thống luôn phản hồi, dữ liệu hội tụ sau |
| Nhất quán | Chặt, tức thời | Mềm, cuối cùng |
| Phạm vi | Nhiều bảng hoặc nhiều bản ghi | Từng bản ghi hoặc từng phân vùng |
| Phù hợp | Tài chính, nghiệp vụ cần đúng tuyệt đối | Cache, log, mạng xã hội, gợi ý |

Nhất quán cuối cùng nghĩa là các bản sao có thể lệch nhau trong thời gian ngắn, sau đó tự hội tụ. Trong đồ án, cache Redis có thể cũ tối đa 120 giây, còn log Cassandra có thể xuất hiện chậm vài giây sau giao dịch chính. Đây là các trường hợp chấp nhận được vì người dùng không cần thấy log ngay lập tức.

Định lý CAP nêu rằng trong hệ phân tán, khi mạng bị chia cắt chỉ chọn được hai trong ba yếu tố: nhất quán, sẵn dùng và chịu phân vùng. Hệ không phân tán không gặp tình huống chia cắt mạng, nhưng vẫn phải chọn cách xử lý giữa nhất quán và độ trễ. Trong đồ án, bốn CSDL chạy một nút nên nhóm em dùng nhất quán mạnh cho MongoDB và Neo4j, dùng cấu hình TTL cho Redis, còn Cassandra đặt mức `LOCAL_QUORUM` trên từng truy vấn.

Các hệ trong đồ án ứng với ba hướng khác nhau của CAP khi mở rộng thành cụm. MongoDB và Neo4j ưu tiên nhất quán, phù hợp dữ liệu nghiệp vụ và đồ thị. Cassandra ưu tiên sẵn dùng và chịu phân vùng, phù hợp ghi log liên tục. Redis ưu tiên độ trễ thấp cho dữ liệu tạm, chấp nhận mất khoá phiên nếu kho dữ liệu gặp sự cố lớn.

## 2.2. Phân tán dữ liệu

Sharding chia dữ liệu thành nhiều phần theo khoá, mỗi phần nằm trên một nút hoặc cụm. Cách chia này tăng khả năng ghi và giảm kích thước mỗi phần. Có hai cách chia phổ biến là chia theo khoảng giá trị và chia theo hàm băm. Với Cassandra, khoá phân vùng quyết định dữ liệu nằm ở nút nào; thiết kế phân vùng theo tháng và người dùng giúp phân bố đều và tránh quét toàn bảng.

Replication sao chép dữ liệu sang nhiều nút để tăng độ sẵn sàng. Mức nhất quán quyết định câu lệnh cần bao nhiêu bản sao trả lời trước khi thành công. Ví dụ mức `ONE` chỉ cần một bản sao, mức `QUORUM` cần đa số bản sao. Cassandra trong đồ án dùng hệ số sao chép 1 và `LOCAL_QUORUM`, đủ cho môi trường một nút. Redis, MongoDB và Neo4j cũng chạy đơn nút nên chưa dùng sharding hay replica.

Khi có nhiều bản sao, hệ thống phải chọn cách xử lý xung đột ghi. Một số hệ dùng dấu thời gian để chọn bản mới nhất, số khác dùng bộ đếm phiên bản hoặc để ứng dụng tự quyết định. Đồ án chưa gặp xung đột vì chạy một nút, nhưng thiết kế khoá và trường `updatedAt` đã tính đến khả năng mở rộng sau này.

## 2.3. Bốn loại NoSQL

Bốn nhóm NoSQL chính được tóm tắt ở Bảng 2.3. Mỗi nhóm có mô hình dữ liệu và bài toán mạnh riêng.

**Bảng 2.3. Bốn loại cơ sở dữ liệu NoSQL**

| Loại | Mô hình dữ liệu | Mạnh nhất khi nào | Hệ quản trị tiêu biểu |
|---|---|---|---|
| Key-Value | Cặp khoá và giá trị | Cache, phiên, đếm nhanh, dữ liệu TTL ngắn | Redis, Memcached |
| Document | Tài liệu JSON hoặc BSON lồng nhau | Lược đồ thay đổi, dữ liệu phân cấp, tìm kiếm trên tài liệu | MongoDB, CouchDB |
| Column-family | Hàng thưa, cột gom theo họ cột | Ghi nhiều, đọc theo phân vùng và thời gian | Cassandra, HBase |
| Graph | Nút và cạnh có thuộc tính | Quan hệ nhiều bước, gợi ý, tìm đường | Neo4j, Amazon Neptune |

Mỗi loại phù hợp với một kiểu truy vấn chủ đạo. Key-Value tối ưu tra cứu theo khoá đơn, Document phù hợp đọc cả cụm dữ liệu liên quan, Column-family phù hợp ghi nối tiếp và Graph phù hợp duyệt quan hệ. Đồ án dùng Redis cho dữ liệu ngắn hạn, MongoDB cho dữ liệu nghiệp vụ, Cassandra cho log theo thời gian và Neo4j cho quan hệ gợi ý. Mỗi nhóm dữ liệu chỉ nằm ở hệ phù hợp nhất với nó.

Việc chọn bốn hệ cũng đặt ra yêu cầu đồng bộ giữa chúng. MongoDB là nơi lưu bản gốc của người dùng, sự kiện và ghi chú. Redis, Neo4j và Cassandra nhận bản sao hoặc dữ liệu dẫn xuất từ MongoDB. Khi một bước phụ lỗi, dữ liệu gốc vẫn còn và hệ thống ghi cảnh báo để xử lý lại. Cách phân vai này giúp giảm rủi ro mất dữ liệu so với việc ghi ngang nhiều kho.

## 2.4. Bốn hệ quản trị đồ án sử dụng

### 2.4.1. MongoDB

MongoDB lưu dữ liệu dạng tài liệu BSON, mỗi tài liệu có thể có cấu trúc lồng nhau khác nhau. Hệ hỗ trợ chỉ mục đơn, chỉ mục ghép, chỉ mục multikey cho mảng và chỉ mục text. Truy vấn nâng cao dùng aggregation pipeline với các bước như `$match`, `$group`, `$unwind`, `$lookup`. MongoDB còn hỗ trợ cập nhật nguyên tử trên một tài liệu, phù hợp cho thao tác đổi trạng thái sự kiện.

Trong đồ án, MongoDB cài bằng ảnh Docker `mongo:7.0`. Container mở cổng 27017, gắn ổ đĩa để giữ dữ liệu và có bước kiểm tra sức khoẻ trước khi backend kết nối. Tên database là `schedule_reminder`; chuỗi kết nối đọc từ biến môi trường. Backend tắt tự tạo chỉ mục để dùng đúng 15 chỉ mục đã thiết kế. Các lệnh chính nhóm em dùng gồm:

```javascript
use schedule_reminder
db.events.find({ userId: "..." }).sort({ startAt: 1 }).limit(5)
db.events.aggregate([{ $group: { _id: "$status", count: { $sum: 1 } } }])
db.events.find({ $text: { $search: "NoSQL" } })
db.events.find(q).sort({ startAt: 1 }).explain("executionStats")
```

Khi cần kiểm tra chỉ mục, nhóm em dùng `getIndexes()` và `explain("executionStats")`. Hai lệnh này cho biết truy vấn dùng `IXSCAN` hay quét `COLLSCAN` và đọc bao nhiêu tài liệu. Kết quả đo được trình bày ở Chương 5 và Chương 7.

### 2.4.2. Redis

Redis lưu dữ liệu trong bộ nhớ theo cấu trúc key-value. Ngoài chuỗi và băm, Redis có sorted set để xếp hạng, TTL để tự xoá khoá và lệnh `SET NX EX` để tạo khoá phân tán. Các thao tác đọc ghi đều chạy trên một luồng nên độ trễ thấp và dễ dự đoán. Redis cũng có cơ chế lưu xuống đĩa bằng RDB hoặc AOF để phục hồi sau khi khởi động lại.

Redis cài bằng ảnh Docker `redis:7.4`, mở cổng 6379 và gắn ổ đĩa cho tệp RDB. Container có bước kiểm tra sức khoẻ bằng lệnh `redis-cli ping`. Đồ án dùng Redis cho phiên, OTP, cache sự kiện, hàng đợi nhắc nhở và bảng xếp hạng. TTL được gán theo từng thao tác ghi: phiên 1 ngày, OTP 5 phút, cache 120 giây, payload nhắc 7 ngày. Các lệnh chính gồm:

```bash
SET session:{token} {userId} EX 86400
SET lock:job:reminder-job 1 NX EX 25
ZADD reminders:due {epochMs} {reminderId}
ZINCRBY leaderboard:productivity 15 {userId}
ZREVRANGE leaderboard:productivity 0 4 WITHSCORES
TTL session:{token}
```

Sorted set `reminders:due` lưu mã nhắc làm phần tử và mốc đến hạn làm điểm. Bộ lập lịch đọc các phần tử có điểm nhỏ hơn hoặc bằng thời gian hiện tại rồi xoá khỏi hàng đợi. Khoá `lock:job:reminder-job` ngăn hai chu kỳ cron chạy chồng lấn khi chu kỳ trước chưa xong.

### 2.4.3. Cassandra

Cassandra thuộc nhóm column-family, thiết kế cho ghi nối tiếp và đọc theo khoá phân vùng. Mỗi bảng có khoá phân vùng và khoá sắp xếp quyết định thứ tự đọc. Cassandra không khuyến khích lọc theo cột không nằm trong khoá chính và không hỗ trợ JOIN. Cột kiểu counter cho phép đếm nguyên tử mà không cần đọc rồi ghi lại. Thuộc tính `default_time_to_live` tự xoá dòng sau thời hạn đặt sẵn.

Cassandra cài bằng ảnh Docker `cassandra:4.1`, mở cổng 9042, gắn ổ đĩa cho thư mục dữ liệu và có bước kiểm tra sức khoẻ bằng `cqlsh` vì khởi động lâu. Keyspace `schedule_reminder` dùng `SimpleStrategy`, hệ số sao chép 1 và TTL mặc định 90 ngày cho ba bảng log. Ứng dụng tắt `schema-action` để không tự sửa lược đồ khi khởi động. Mức nhất quán `LOCAL_QUORUM` được gắn trên từng câu lệnh. Các lệnh CQL chính gồm:

```sql
CREATE TABLE activity_logs (
  user_id text, year_month text, event_time timestamp,
  action text, target_id text, metadata text,
  PRIMARY KEY ((user_id, year_month), event_time, action)
) WITH CLUSTERING ORDER BY (event_time DESC, action ASC)
  AND default_time_to_live = 7776000;

SELECT event_time, action FROM activity_logs
WHERE user_id = '...' AND year_month = '2026-12' LIMIT 5;

UPDATE daily_activity_stats SET total = total + 1
WHERE user_id = '...' AND day = '2026-12-11' AND action = 'login';
```

Mỗi truy vấn đọc Cassandra trong đồ án đều truyền đủ khoá phân vùng. Nhờ vậy truy vấn chỉ chạm một phân vùng thay vì quét toàn bảng, như kết quả đo ở Chương 7.

### 2.4.4. Neo4j

Neo4j lưu dữ liệu dạng đồ thị gồm nút, nhãn, quan hệ có hướng và thuộc tính. Ngôn ngữ truy vấn là Cypher, cho phép mô tả đường đi bằng ký hiệu mũi tên. Hàm `shortestPath` tìm đường ngắn nhất giữa hai nút theo số bước. Ràng buộc duy nhất trên thuộc tính nút giúp tránh tạo trùng bản ghi khi đồng bộ nhiều lần.

Neo4j cài bằng ảnh Docker `neo4j:5.26`, mở cổng 7474 cho giao diện web và cổng 7687 cho kết nối Bolt. Container gắn ổ đĩa cho dữ liệu và đặt mật khẩu qua biến môi trường. Đồ án dùng ba nhãn nút `User`, `Event`, `Tag` và bốn loại quan hệ. Ứng dụng tạo ba ràng buộc duy nhất lúc khởi động. Các lệnh Cypher chính gồm:

```cypher
CREATE CONSTRAINT user_id_unique IF NOT EXISTS
FOR (u:User) REQUIRE u.id IS UNIQUE;

MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
RETURN e.title, collect(t.name) AS tags, count(t) AS score
ORDER BY score DESC LIMIT 5;

MATCH p = shortestPath((a:User {id: $userA})-[:FOLLOWS*..3]-(b:User {id: $userB}))
RETURN [n IN nodes(p) | n.username] AS chain, length(p) AS hops;
```

Khi sửa nhãn sự kiện, ứng dụng xoá cạnh `TAGGED_WITH` cũ rồi tạo lại các cạnh mới. Khi xoá sự kiện, lệnh `DETACH DELETE` xoá nút và mọi cạnh liên quan. Lỗi đồng bộ đồ thị được ghi cảnh báo để không làm mất dữ liệu gốc trong MongoDB.

## 2.5. Công cụ giao diện quản trị

Nhóm em dùng công cụ giao diện để xem dữ liệu sau mỗi truy vấn và chụp ảnh minh chứng. Cả bốn công cụ đều chạy dạng container trong Docker Compose, không cần cài riêng trên máy. Bảng 2.4 liệt kê cổng truy cập và chức năng chính từng công cụ.

Bốn container được khai báo trong cùng tệp Docker Compose với bốn CSDL và backend. Nhờ cùng mạng Docker, công cụ gọi CSDL bằng tên container thay vì địa chỉ máy. Dữ liệu hiển thị là dữ liệu thật sau mỗi truy vấn hoặc thao tác trên ứng dụng. Khi chụp ảnh minh chứng, nhóm em mở sẵn bộ lọc để thấy đúng bản ghi cần đối chiếu.

**Bảng 2.4. Các công cụ giao diện đang dùng**

| Công cụ | CSDL | Truy cập | Chức năng chính |
|---|---|---|---|
| Mongo Express | MongoDB | Cổng 8083 | Xem collection, tài liệu, chỉ mục; chạy lệnh và aggregation |
| RedisInsight | Redis | Cổng 8001 | Xem danh sách khoá, giá trị, TTL; chạy lệnh Redis |
| Kassandra | Cassandra | Cổng 8002 | Xem bảng theo keyspace, xem dữ liệu và cấu trúc bảng |
| Neo4j Browser | Neo4j | Cổng 7474 | Chạy Cypher, xem bảng kết quả và đồ thị nút, cạnh |

### 2.5.1. Mongo Express

Mongo Express là giao diện web nhẹ cho MongoDB, chạy cùng container với thông tin đăng nhập đặt qua biến môi trường. Công cụ cho phép xem danh sách database, collection, tài liệu và chỉ mục. Nút lệnh trong từng collection hỗ trợ chạy biểu thức JSON và aggregation pipeline. Nhờ chạy trên trình duyệt, ảnh chụp màn hình dễ dùng làm minh chứng khi báo cáo.

Mongo Express hợp với đồ án nhỏ cần xem nhanh dữ liệu. Hạn chế là giao diện ít biểu đồ và không phân tích kế hoạch thực thi sâu như công cụ desktop. Khi cần giải thích chi tiết truy vấn, nhóm em dùng `mongosh` với `explain("executionStats")`. Công cụ này cũng phù hợp khi cần chụp nhanh collection sau mỗi lần nạp dữ liệu mẫu.

Tài khoản truy cập Mongo Express đặt qua biến môi trường và không ghi vào báo cáo. Khi xem collection `events`, nhóm em lọc theo `userId` để thấy đúng dữ liệu của tài khoản mẫu. Ô lệnh trong giao diện dùng được các biểu thức như `find` hoặc `aggregate`. Với thao tác dài, nhóm em vẫn chạy bằng `mongosh` rồi chỉ dùng giao diện để chụp kết quả.

### 2.5.2. RedisInsight

RedisInsight là giao diện web cho Redis, chạy ở cổng 8001 và kết nối vào Redis qua biến môi trường. Công cụ hiển thị danh sách khoá theo mẫu tìm kiếm, giá trị từng khoá và thời gian sống còn lại. Ô lệnh cho phép chạy trực tiếp các lệnh như `ZREVRANGE` hay `TTL`. Công cụ này hợp khi cần kiểm tra nhanh cấu trúc sorted set, chuỗi JSON và TTL của phiên.

RedisInsight cần khai báo địa chỉ Redis một lần khi mở lần đầu. Sau đó danh sách khoá cập nhật theo thao tác trên ứng dụng. Với khoá phiên, công cụ cho thấy TTL giảm dần theo thời gian. Với payload nhắc, công cụ hiển thị chuỗi JSON đã lưu để đối chiếu với MongoDB.

Nhóm em dùng bộ lọc theo mẫu `session:*`, `cache:events:*` hoặc `reminder:*` để tìm nhanh nhóm khoá. Với sorted set, giao diện liệt kê phần tử theo thứ tự điểm nên kiểm tra bảng xếp hạng thuận tiện. Khi cần xoá một khoá thử nghiệm, nhóm em dùng lệnh trên giao diện rồi đọc lại giá trị để xác nhận. Công cụ không thay thế được lệnh `redis-cli` khi cần chạy nhiều lệnh liên tiếp.

### 2.5.3. Kassandra

Kassandra là giao diện web cho Cassandra, chạy ở cổng 8002. Công cụ cho phép chọn keyspace, xem danh sách bảng và xem dữ liệu theo trang. Ô lệnh hỗ trợ chạy CQL như `SELECT` có giới hạn hoặc truy vấn bảng hệ thống. Kassandra hợp khi cần kiểm tra bảng log theo phân vùng tháng hoặc xem cấu hình TTL của bảng.

Kassandra kết nối tới Cassandra bằng địa chỉ container trong cùng mạng Docker. Muốn xem cấu trúc bảng, nhóm em chọn bảng trong cây keyspace rồi mở tab cột. Muốn xem log của một tháng, nhóm em nhập câu CQL có đủ `user_id` và `year_month`. Công cụ hiển thị kết quả theo bảng nên dễ đối chiếu với báo cáo.

Với bảng đếm `daily_activity_stats`, giao diện giúp xem giá trị `total` theo ngày. Với kiểm tra TTL, nhóm em đọc bảng `system_schema.tables` rồi so với thiết kế. Khi cần xuất dữ liệu hàng loạt sang tệp, nhóm em dùng `cqlsh` thay cho giao diện. Kassandra phù hợp cho việc kiểm tra nhanh hơn là phân tích chuyên sâu.

### 2.5.4. Neo4j Browser

Neo4j Browser đi kèm Neo4j, chạy ở cổng 7474. Công cụ có hai chế độ xem chính là bảng kết quả và đồ thị trực quan. Chế độ đồ thị hiển thị nút theo nhãn và cạnh theo loại quan hệ, thuận tiện khi kiểm tra đồng bộ `User`, `Event`, `Tag`. Công cụ hợp với việc kiểm tra đường đi và quan hệ nhiều bước.

Khi đăng nhập lần đầu, người dùng đổi mật khẩu mặc định đặt qua biến môi trường. Mỗi truy vấn Cypher được lưu lại trong lịch sử để chạy lại. Ảnh chụp kết quả đồ thị giúp minh chứng gợi ý theo nhãn và đường kết nối ngắn nhất.

Với đồ thị nhiều nút, chế độ bảng giúp đọc danh sách tên và điểm gọn hơn chế độ đồ thị. Chế độ đồ thị phù hợp khi cần kiểm tra một đường đi cụ thể hoặc quan hệ hai chiều giữa các nút. Nhóm em thường chạy truy vấn ở chế độ bảng trước rồi chuyển sang đồ thị để chụp ảnh. Công cụ không hỗ trợ sửa dữ liệu hàng loạt nên thao tác ghi vẫn thực hiện qua ứng dụng.

### 2.5.5. So sánh Mongo Express và MongoDB Compass

Mongo Express và MongoDB Compass đều là giao diện quản trị MongoDB. Mongo Express chạy dạng container web nhẹ, còn Compass là ứng dụng desktop đầy đủ hơn. Bảng 2.5 so sánh hai công cụ theo các tiêu chí nhóm em quan tâm.

**Bảng 2.5. So sánh Mongo Express và MongoDB Compass**

| Tiêu chí | Mongo Express | MongoDB Compass |
|---|---|---|
| Cách chạy | Container web, dùng chung với Docker Compose | Ứng dụng desktop cài trên máy |
| Tài nguyên | Nhẹ, mở nhanh | Nặng hơn, cần cài đặt riêng |
| Xem dữ liệu | Xem tài liệu, chạy lệnh, chạy aggregation cơ bản | Xem dữ liệu, phân tích chỉ mục, giải thích truy vấn sâu |
| Phù hợp với | Đồ án nhỏ, kiểm tra nhanh trên trình duyệt | Điều tra schema, chỉ mục và dữ liệu lớn hơn |

Mongo Express hợp với đồ án chạy Docker vì chỉ cần mở trình duyệt và gắn vào mạng container. Compass hợp khi cần phân tích chỉ mục hoặc theo dõi truy vấn ở dự án lớn. Với Redis, RedisInsight hợp để kiểm tra TTL và sorted set; với Cassandra, Kassandra hợp khi xem bảng theo phân vùng; với Neo4j, Neo4j Browser là lựa chọn chính vì hiển thị được đồ thị trực quan.

Nhóm em chọn bộ công cụ chạy trong Docker để cả nhóm dùng chung một cấu hình. Cổng truy cập được ghi trong tệp Docker Compose và tài liệu hướng dẫn. Khi cần thao tác hàng loạt hoặc đo thời gian, nhóm em dùng công cụ dòng lệnh tương ứng. Cách kết hợp này giữ giao diện gọn cho việc chụp ảnh và dùng lệnh cho việc kiểm tra chính xác.

## 2.6. Tổng kết chương 2

Chương này nêu khái niệm NoSQL, so sánh với RDBMS qua ACID, BASE và định lý CAP, rồi tóm tắt phân tán dữ liệu. Nhóm em đi sâu đặc điểm, cấu hình và cú pháp chính của MongoDB, Redis, Cassandra và Neo4j. Cuối chương là bốn công cụ giao diện đang dùng và so sánh Mongo Express với MongoDB Compass.
