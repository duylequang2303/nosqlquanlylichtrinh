# CHƯƠNG 7. KIỂM THỬ VÀ ĐÁNH GIÁ

Chương này trình bày kiểm thử thực tế trên máy cá nhân. Mọi số đo trong chương lấy từ lần chạy ngày 11/12/2026. Phần không đo được ghi rõ là không đo được.

## 7.1. Chiến lược kiểm thử

### 7.1.1. Các mức kiểm thử đã làm

| Mức | Đã làm | Công cụ | Ghi chú |
|---|---|---|---|
| Unit test | Không | Maven, JUnit | Không có `backend-java/src/test/java`; `mvn test` báo `No tests to run` |
| Tích hợp | Có, qua API thật | `curl`, Python `requests` | Kiểm tra đồng thời MongoDB, Redis, Cassandra, Neo4j |
| API | Có, 46 test case | `curl -w`, Python | Gọi HTTP thật tới backend cổng 3001 |
| Giao diện | Không | — | Không kiểm thử giao diện trong lượt này |
| Thủ công | Có | `mongosh`, `cqlsh`, `cypher-shell`, `redis-cli` | Đối chiếu dữ liệu sau thao tác |

### 7.1.2. Môi trường

| Thành phần | Giá trị |
|---|---|
| Máy | Linux cá nhân, chạy Docker Compose một nút |
| JDK | 17 |
| Spring Boot | 3.3.5 |
| Backend | `http://127.0.0.1:3001` |
| Frontend | `http://127.0.0.1:5173`, không dùng trong lượt này |
| MongoDB | `localhost:27017`, database `schedule_reminder` |
| Redis | `localhost:6379` |
| Cassandra | `localhost:9042`, keyspace `schedule_reminder` |
| Neo4j | `bolt://localhost:7687` |
| Dữ liệu chính | 5 người dùng, 8 sự kiện, 1 ghi chú |
| Chỉ mục MongoDB | 15 chỉ mục trên 3 collection `users`, `events`, `notes` |

### 7.1.3. Dữ liệu kiểm thử

Dữ liệu thật không bị xoá. Dữ liệu test dùng tiền tố `TEST-`, `BENCH-`, `NFR06-` và được xoá sau khi chạy. Điểm Redis của tài khoản `an` được ghi lại trước test, hoàn lại 120 sau test. Sau khi kết thúc: 0 sự kiện test, 15 chỉ mục MongoDB, 19 node Neo4j, backend trả health 200.

### 7.1.4. Cách đo

- Mã HTTP và thời gian API đo bằng `curl -s -o /dev/null -w '%{http_code} %{time_total}'`.
- Benchmark dùng `scripts/benchmark.sh`, mỗi phép 20 mẫu, lấy trung bình và p95.
- p95 tính bằng cách sắp xếp 20 mẫu và lấy phần tử thứ `ceil(0,95 × 20) = 19`.
- Phép Mongo có index và không index dùng `hint({$natural:1})`, không drop chỉ mục, nên không cần backup và không có rủi ro thiếu chỉ mục.
- Kết quả thô lưu tại `docs/chuong-7-output/benchmark-raw.csv`; bảng tổng hợp lưu tại `docs/chuong-7-output/benchmark.txt`.

## 7.2. Kiểm thử chức năng

Bảng có 46 test case. Cột "Thật" ghi mã HTTP và kết quả chính.

| TC | Tên | FR/UC | Điều kiện trước | Các bước | Dữ liệu vào | Kết quả mong đợi | Kết quả thật | Đạt |
|---|---|---|---|---|---|---|---|---|
| TC-01 | Health | NFR-10 | Backend đang chạy | Gọi health | Không | 200, `status=ok` | 200, `status=ok`, 0,002301 s | Đạt |
| TC-02 | Đăng nhập đúng | FR-02, UC-02 | Tài khoản `an` tồn tại | POST login | `an` / `password123` | 200, có token | 200, có token, 0,102390 s | Đạt |
| TC-03 | Sai mật khẩu | FR-02 | Tài khoản `an` tồn tại | POST login | `an` / `sai` | 401 | 401, "Sai tên đăng nhập hoặc mật khẩu" | Đạt |
| TC-04 | Thông tin bản thân | FR-02 | Có token | GET me | Token `an` | 200, đúng username | 200, `an` | Đạt |
| TC-05 | Me thiếu token | FR-02, NFR-07 | Không token | GET me | Không | 401 | 401 | Đạt |
| TC-06 | Đăng ký thiếu trường | FR-01, UC-01 | Chưa đăng nhập | POST register | Chỉ `username` | 400 | 400, "Thiếu tên đăng nhập, email hoặc mật khẩu" | Đạt |
| TC-07 | Events thiếu token | FR-04, NFR-07 | Không token | GET events | Không | 401 | 401 | Đạt |
| TC-08 | Danh sách sự kiện | FR-04, UC-04 | Có token | GET events | Không | 200, `source` hợp lệ | 200, `source=mongodb` | Đạt |
| TC-09 | Lọc theo trạng thái | FR-04 | Có token | GET events có `status` | `status=pending` | 200, chỉ việc chưa xong | 200, 3 bản ghi `pending` | Đạt |
| TC-10 | Tìm full-text | FR-04 | Có token | GET events có `q` | `q=NoSQL` | 200, có kết quả khớp | 200, có kết quả | Đạt |
| TC-11 | Chi tiết sự kiện | FR-05, UC-04 | Sự kiện mẫu tồn tại | GET events/{id} | `6b10f04156f92a5aeddb5f41` | 200 | 200, đúng sự kiện | Đạt |
| TC-12 | Chi tiết không tồn tại | FR-05 | Có token | GET events/{id} | `000000000000000000000000` | 404 | 404 | Đạt |
| TC-13 | Id sai định dạng | FR-05 | Có token | GET events/{id} | `abc` | 400 | 400, "Mã sự kiện không hợp lệ" | Đạt |
| TC-14 | Tạo thiếu tiêu đề | FR-06 | Có token | POST events | Chỉ `startAt` | 400 | 400 | Đạt |
| TC-15 | Tạo thiếu thời gian | FR-06 | Có token | POST events | Chỉ `title` | 400 | 400 | Đạt |
| TC-16 | Tạo sự kiện test | FR-06, UC-05 | Có token | POST events | `TEST-API-EVENT`, 22/12/2026 | 201 | 201, 0,921717 s | Đạt |
| TC-17 | Sửa sự kiện test | FR-07, UC-06 | Sự kiện test tồn tại | PUT events/{id} | Tiêu đề mới, giờ mới | 200 | 200, 0,428818 s | Đạt |
| TC-18 | Hoàn thành lần 1 | FR-08, UC-07 | Sự kiện `high` chưa xong | PATCH complete | Id sự kiện test | 200, cộng 15 điểm | 200, Redis 120 → 135 | Đạt |
| TC-19 | Hoàn thành lần 2 | FR-08 | Sự kiện đã `done` | PATCH complete | Cùng id | 200, 0 điểm, `alreadyDone` | 200, Redis giữ 135 | Đạt |
| TC-20 | Xoá sự kiện test | FR-09, UC-08 | Sự kiện test tồn tại | DELETE events/{id} | Id sự kiện test | 200, `{ok:true}` | 200, 0,117135 s | Đạt |
| TC-21 | Xoá lại sự kiện | FR-09 | Sự kiện đã xoá | DELETE events/{id} | Cùng id | 404 | 404 | Đạt |
| TC-22 | Thống kê sự kiện | FR-11, UC-10 | Có token | GET events/stats | Không | 200, có `byStatus`, `byPriority` | 200, `pending=3` | Đạt |
| TC-23 | Danh sách ghi chú | FR-10, UC-09 | Có token | GET notes | Không | 200 | 200, có ghi chú mẫu | Đạt |
| TC-24 | Tạo ghi chú test | FR-10 | Có token | POST notes | `TEST-API-NOTE` | 201 | 201, 0,023746 s | Đạt |
| TC-25 | Sửa ghi chú test | FR-10 | Ghi chú test tồn tại | PUT notes/{id} | Tiêu đề mới | 200 | 200 | Đạt |
| TC-26 | Xoá ghi chú test | FR-10 | Ghi chú test tồn tại | DELETE notes/{id} | Id ghi chú test | 200 | 200, `{ok:true}` | Đạt |
| TC-27 | Lịch sử hoạt động | FR-12, UC-11 | Có token | GET logs/history | `limit=3` | 200, tối đa 3 dòng | 200, 3 dòng | Đạt |
| TC-28 | Lọc lịch sử theo hành động | FR-12 | Có token | GET logs/history/login | `limit=3` | 200, toàn `login` | 200, toàn `login` | Đạt |
| TC-29 | Thống kê ngày | FR-12 | Có token | GET logs/daily-stats | Không | 200, mảng `{day,count}` | 200, 3 ngày | Đạt |
| TC-30 | Bảng xếp hạng | FR-13, UC-12 | Redis có điểm | GET leaderboard | Không | 200, sắp giảm dần | 200, `chi=140`, `an=120` | Đạt |
| TC-31 | Điểm của tôi | FR-13 | Có token | GET leaderboard/me | Token `an` | 200, 120 điểm | 200, 120 điểm | Đạt |
| TC-32 | Gợi ý sự kiện | FR-14, UC-13 | Neo4j có dữ liệu | GET graph/suggest-events | `limit=3` | 200, có điểm khớp | 200, 3 kết quả | Đạt |
| TC-33 | Người dùng tương tự | FR-14 | Neo4j có dữ liệu | GET graph/similar-users | `limit=3` | 200 | 200, 3 kết quả | Đạt |
| TC-34 | Sự kiện liên quan | FR-14 | Sự kiện mẫu tồn tại | GET graph/related-events/{id} | Id mẫu, `limit=3` | 200 | 200, 3 kết quả | Đạt |
| TC-35 | Thêm quan tâm | FR-14 | Có token | POST graph/interest | `tag=hoc-tap` | 200, `{ok:true}` | 200 | Đạt |
| TC-36 | Theo dõi người dùng | FR-14 | Có token, user `chi` tồn tại | POST graph/follow/{id} | Id `chi` | 200, `{ok:true}` | 200 | Đạt |
| TC-37 | Đường kết nối | FR-14 | Có token, đã theo dõi | GET graph/connection/{id} | Id `chi` | 200, có `chain`, `hops` | 200, `["an","chi"]`, 1 bước | Đạt |
| TC-38 | Yêu cầu OTP | FR-03, UC-15 | Chưa đăng nhập | POST auth/otp/request | Email `an@example.com` | 200, có `devCode` | 200, `devCode=105374` | Đạt |
| TC-39 | OTP sai | FR-03 | Đã yêu cầu OTP | POST auth/otp/verify | Mã sai | 400 | 400, "Mã OTP không đúng hoặc đã hết hạn" | Đạt |
| TC-40 | User gọi API admin | FR-02, NFR-07 | Token `USER` | POST admin/backup/mongo | Token `an` | 403 | 403, "Không có quyền truy cập" | Đạt |
| TC-41 | Token hết hạn | FR-02, NFR-07 | Token có `exp` đã qua | GET events | Token hết hạn | 401 | 401 | Đạt |
| TC-42 | Đăng xuất | FR-02, UC-03 | Có token | POST auth/logout | Token `an` | 200 | 200, `{ok:true}` | Đạt |
| TC-43 | Mất kết nối Redis | FR-04, NFR-05 | Dừng container Redis | GET events | Token hợp lệ | 200, đọc MongoDB | 401 sau 60,008529 s | **Không đạt** |
| TC-44 | Health sau khi bật Redis | NFR-04 | Redis đã bật lại | GET health | Không | 200 | 200, 0,005308 s | Đạt |
| TC-45 | Đăng ký thành công | FR-01, UC-01 | Username, email chưa tồn tại | POST register | `test_fr01_...` / `Test1234` | 201, role `USER`, mật khẩu BCrypt | 201, role `USER`, hash `$2a$` | Đạt |
| TC-46 | Nhắc nhở tự động | FR-15, UC-14 | Có token; cron đang chạy | Tạo sự kiện có nhắc trước 1 phút, chờ cron | `startAt=now+2 phút`, `minutesBefore=1` | Có log `reminder_sent` | Có log sau 65,08 s | Đạt |

Kết quả: 46 test case, 45 đạt, 1 không đạt. Test case không đạt là TC-43.

## 7.3. Kiểm thử tự động

Repo không có thư mục `backend-java/src/test/java` và không có file `.java` trong `src/test`. Lệnh `mvn test` chạy thật:

```text
[INFO] --- maven-compiler-plugin:3.13.0:testCompile ---
[INFO] No sources to compile
[INFO] --- maven-surefire-plugin:3.2.5:test ---
[INFO] No tests to run.
[INFO] BUILD SUCCESS
[INFO] Total time:  1.816 s
```

| Chỉ số | Giá trị |
|---|---|
| Test đã chạy | 0 |
| Đạt | 0 |
| Hỏng | 0 |
| Bỏ qua | 0 |
| Thời gian Maven | 1,816 s |
| Thời gian thực thi lệnh | 3,13 s |

Vì chưa có test tự động, Chương 7 chỉ kiểm thử qua API và truy vấn trực tiếp CSDL. Đây là khoảng trống cần bổ sung.

## 7.4. Kết quả gọi API thật

Thời gian là `time_total` của `curl -w`, đơn vị giây.

| TC | Phương thức | Đường dẫn | HTTP thật | Thời gian thật | Nhận xét |
|---|---|---|---|---|---|
| TC-01 | GET | `/api/health` | 200 | 0,002301 | Health nhanh |
| TC-02 | POST | `/api/auth/login` | 200 | 0,102390 | Có băm BCrypt và ghi log |
| TC-03 | POST | `/api/auth/login` | 401 | 0,099633 | Sai mật khẩu bị chặn |
| TC-05 | GET | `/api/auth/me` | 401 | 0,002536 | Thiếu token bị chặn |
| TC-06 | POST | `/api/auth/register` | 400 | 0,004188 | Thiếu trường bị chặn |
| TC-07 | GET | `/api/events` | 401 | 0,001696 | Thiếu token bị chặn |
| TC-08 | GET | `/api/events` | 200 | 0,010324 | Đọc MongoDB, ghi cache |
| TC-10 | GET | `/api/events?q=NoSQL` | 200 | 0,012390 | Tìm full-text |
| TC-11 | GET | `/api/events/{id}` | 200 | 0,021786 | Chi tiết đúng chủ sở hữu |
| TC-12 | GET | `/api/events/000...000` | 404 | 0,011921 | Không lộ dữ liệu |
| TC-13 | GET | `/api/events/abc` | 400 | 0,008164 | Kiểm tra ObjectId |
| TC-14 | POST | `/api/events` | 400 | 0,014273 | Thiếu tiêu đề |
| TC-16 | POST | `/api/events` | 201 | 0,921717 | Lần tạo đầu chậm do mở kết nối Neo4j/Cassandra |
| TC-17 | PUT | `/api/events/{id}` | 200 | 0,428818 | Ghi lại nhiều CSDL |
| TC-18 | PATCH | `/api/events/{id}/complete` | 200 | 0,066081 | Cộng 15 điểm |
| TC-19 | PATCH | `/api/events/{id}/complete` | 200 | 0,012069 | Không cộng lần hai |
| TC-20 | DELETE | `/api/events/{id}` | 200 | 0,117135 | Xoá và đồng bộ |
| TC-21 | DELETE | `/api/events/{id}` | 404 | 0,009259 | Xoá lại bị chặn |
| TC-24 | POST | `/api/notes` | 201 | 0,023746 | Tạo ghi chú |
| TC-27 | GET | `/api/logs/history?limit=3` | 200 | 0,010690 | Đọc Cassandra |
| TC-30 | GET | `/api/leaderboard` | 200 | 0,007743 | Đọc Redis và Mongo |
| TC-32 | GET | `/api/graph/suggest-events?limit=3` | 200 | 0,021250 | Truy vấn Neo4j |
| TC-37 | GET | `/api/graph/connection/{id}` | 200 | 0,235848 | `shortestPath` chậm hơn đọc thường |
| TC-40 | POST | `/api/admin/backup/mongo` | 403 | 0,004715 | Phân quyền đúng |
| TC-41 | GET | `/api/events` | 401 | 0,008487 | Token hết hạn bị chặn |
| TC-43 | GET | `/api/events` | 401 | 60,008529 | Redis dừng làm mất phiên; không đọc MongoDB |
| TC-44 | GET | `/api/health` | 200 | 0,005308 | Redis bật lại, backend khỏe |

## 7.5. Benchmark

Script: `scripts/benchmark.sh`. Mỗi phép 20 mẫu. Chạy lúc 14:20:00 ngày 11/12/2026. Script dùng `/tmp/benchvenv/bin/python` với `pymongo`, `neo4j`, `cassandra-driver`, `requests`; nếu chưa có, tạo venv theo hướng dẫn in ra khi thiếu. Ba ngàn bản ghi chỉ dùng cho phép B và đã xoá sau đo.

| Phép đo | Cấu hình | Trung bình | p95 | Ghi chú |
|---|---|---:|---:|---|
| A. Danh sách sự kiện | MongoDB, cache trống | 11,49 ms | 13,58 ms | 20 lần, xoá cache trước mỗi lần |
| A. Danh sách sự kiện | Redis cache trúng | 6,68 ms | 8,71 ms | 20 lần, cùng một key |
| B. Lọc 3.000 bản ghi | Có index `userId_1_startAt_1` | 0,40 ms | 1,00 ms | Đọc 125 document |
| B. Lọc 3.000 bản ghi | Không index, `hint({$natural:1})` | 2,20 ms | 3,00 ms | Đọc 3.008 document |
| C. Gợi ý sự kiện | Neo4j, 2 bước | 6,56 ms | 8,62 ms | 20 truy vấn trong một session |
| C. Gợi ý sự kiện | MongoDB `$lookup` + unwind + group | 2,40 ms | 3,74 ms | Cùng 20 lần |
| D. Ghi sự kiện | API 4 CSDL | 62,88 ms | 100,20 ms | Tổng 1.257,59 ms cho 20 sự kiện |
| D. Ghi sự kiện | Chỉ MongoDB | 0,48 ms | 0,91 ms | Tổng 9,58 ms cho 20 sự kiện |
| E. Đọc 50 dòng Cassandra | Theo partition key | 2,80 ms | 4,20 ms | `user_id`, `year_month` |
| E. Đọc 50 dòng Cassandra | Quét toàn bảng | 3,22 ms | 4,86 ms | Bảng khoảng 245 dòng |

### 7.5.1. Nhận xét từng phép

**A. Cache Redis.** Cache trúng nhanh hơn Mongo khoảng 41,9% theo trung bình (11,49 ms còn 6,68 ms). Chênh lệch nhỏ vì dữ liệu ít và phần lớn thời gian là HTTP, xác thực, kiểm tra phiên Redis.

**B. Index MongoDB.** Có index đọc 125 document thay vì 3.008, thời gian trung bình 0,40 ms so với 2,20 ms. Chênh lệch thời gian nhỏ vì 3.000 bản ghi còn ít, nhưng số document đọc giảm khoảng 24 lần. Không drop index; dùng `hint` nên 15 chỉ mục vẫn còn nguyên sau benchmark.

**C. Neo4j và Mongo `$lookup`.** Neo4j chậm hơn Mongo `$lookup` trong phép đo này (6,56 ms so với 2,40 ms). Nguyên nhân là đồ thị nhỏ, dữ liệu Neo4j chỉ 19 node và 28 quan hệ; lợi thế của duyệt quan hệ chưa xuất hiện. Phép Mongo `$lookup` chỉ là cách mô phỏng gần đúng, không có quan hệ `FOLLOWS`/`INTERESTED_IN` như Neo4j.

**D. Ghi 4 CSDL.** API ghi 4 CSDL chậm hơn khoảng 131 lần so với chỉ ghi Mongo (62,88 ms so với 0,48 ms). API gồm HTTP, xác thực, ghi Mongo, xoá cache Redis, đặt nhắc nhở, đồng bộ Neo4j và ghi Cassandra. Phép chỉ ghi Mongo là `insert_one` bằng driver, không có HTTP, nên đây là so sánh chi phí thêm của kiến trúc đa CSDL, không phải so sánh cùng điều kiện.

**E. Cassandra.** Ở 245 dòng, đọc theo partition key nhanh hơn quét bảng khoảng 13% (2,80 ms so với 3,22 ms). Khác biệt nhỏ; ở dữ liệu lớn hơn, quét toàn bảng sẽ tăng theo số dòng, còn đọc partition key chỉ đọc một phân vùng.

## 7.6. Đánh giá yêu cầu phi chức năng

Bảng đối chiếu đúng mã NFR trong `docs/chuong-3-srs.md`.

| NFR | Ngưỡng ở Chương 3 | Số đo thật | Kết luận |
|---|---|---|---|
| NFR-01 | Đọc 10.000 sự kiện, p95 ≤ 500 ms không cache, ≤ 100 ms có cache; 50 yêu cầu/giây trong 5 phút; lỗi < 1% | p95 13,58 ms (Mongo) và 8,71 ms (cache); 20 mẫu tuần tự; dữ liệu 8 sự kiện | Đạt ngưỡng độ trễ; chưa đạt điều kiện 10.000 sự kiện và tải 50 yêu cầu/giây |
| NFR-02 | Tạo sự kiện p95 ≤ 800 ms ở 20 yêu cầu/giây trong 5 phút; lỗi < 1% | p95 100,20 ms; 20 lần tuần tự; lỗi 0/20 | Đạt ngưỡng độ trễ; chưa đo tải 20 yêu cầu/giây |
| NFR-03 | 50 phiên đồng thời trong 10 phút; lỗi < 1%; không trùng sự kiện | Không chạy tải đồng thời | Chưa đo |
| NFR-04 | 60 phút, API chính sẵn sàng ≥ 99%, gián đoạn ≤ 36 giây | Chỉ gọi health vài lần, đều 200; không chạy 60 phút | Chưa đo |
| NFR-05 | Dừng Cassandra hoặc Neo4j, ≥ 19/20 lần POST events trả 201; GET events trả 200 | Chưa dừng Cassandra/Neo4j. Riêng dừng Redis: GET events trả 401 sau 60,008529 s | Chưa đo phần Cassandra/Neo4j; Redis dừng là lỗi ở 7.7 |
| NFR-06 | Đọc sau ghi thấy dữ liệu mới; cache cũ tối đa 120 giây; log Cassandra trong 5 giây | Đọc sau ghi 12,06 ms, thấy bản ghi; log Cassandra 0,035 s; TTL cache 120 giây | Đạt |
| NFR-07 | Endpoint bảo vệ trả 401 khi thiếu token; `USER` gọi `/api/admin/**` trả 403; BCrypt; JWT 86.400 giây | 401 ở TC-05/07/41; 403 ở TC-40; hash `$2a$`; JWT `exp-iat=86400` | Đạt trên các endpoint đã gọi |
| NFR-08 | Ba bảng log có `default_time_to_live=7.776.000` | `activity_logs`, `activity_by_action`, `login_logs` đều 7.776.000 | Đạt |
| NFR-09 | Sao lưu và khôi phục ≤ 100 MB trong ≤ 10 phút; số bản ghi bằng trước | Chưa đo thời gian trong lượt này; dữ liệu nhỏ, chu trình sao lưu/khôi phục đã chạy ở Chương 5 | Chưa đủ dữ liệu |
| NFR-10 | Backend khởi động ≤ 60 giây khi 4 container đã lên | Không khởi động lại backend trong lượt này | Chưa đo lại |

Tổng hợp: NFR-06, NFR-07, NFR-08 đạt. NFR-01 và NFR-02 đạt ngưỡng độ trễ nhưng chưa đủ điều kiện tải và dữ liệu. NFR-03, NFR-04, NFR-05, NFR-09, NFR-10 chưa đo đủ.

## 7.7. Lỗi phát hiện và cách sửa

| Mã | Mô tả | Mức | Cách sửa | Trạng thái |
|---|---|---|---|---|
| L-01 | Dừng Redis: `GET /api/events` trả 401 sau 60,008529 s dù token còn hạn. Backend không đọc MongoDB và không trả lỗi 503 rõ ràng. | Cao | Bắt lỗi kết nối Redis trong `JwtAuthFilter`; cho phép xác thực bằng JWT khi Redis lỗi, hoặc trả 503; đặt timeout Redis ngắn hơn 60 giây | Chưa sửa |
| L-02 | Đặt `TTL` trên cột khoá chính Cassandra gây lỗi schema. | Cao | Bỏ `TTL` ở cột khoá chính; dùng `default_time_to_live` của bảng | Đã sửa; 3 bảng log có TTL 7.776.000 |
| L-03 | `.env.example` ghi `PORT` nhưng code đọc `SERVER_PORT`. | Trung bình | Đổi tài liệu và mẫu cấu hình sang `SERVER_PORT` | Đã sửa |
| L-04 | WebSocket gửi sự kiện cho mọi client, không lọc theo `userId`. | Trung bình | Lưu phiên theo người dùng và chỉ gửi cho client sở hữu sự kiện | Chưa sửa |
| L-05 | Thiếu màn hình lịch tháng trong giao diện. | Trung bình | Thêm chế độ lịch tháng, dùng dữ liệu `/api/events` | Chưa sửa |
| L-06 | Xoá sự kiện không xoá node `Tag` không còn quan hệ; test để lại tag `bench`, `bench-test`. | Thấp | Thêm bước xoá tag mồ côi sau khi xoá sự kiện, hoặc chạy job dọn định kỳ | Đã dọn thủ công; chưa sửa code |
| L-07 | Không có test tự động; `mvn test` chạy 0 test. | Cao | Thêm JUnit 5 và MockMvc cho service/controller; thêm test tích hợp với container | Chưa sửa |

## 7.8. Hạn chế còn lại và hướng khắc phục

1. **Chưa kiểm thử tải.** Không chạy k6/JMeter với 50 yêu cầu/giây, 20 yêu cầu/giây, 50 phiên đồng thời hoặc 60 phút sẵn sàng. Cần bổ sung để kết luận đầy đủ NFR-01 đến NFR-04.
2. **Dữ liệu benchmark nhỏ.** Danh sách sự kiện chỉ có 8 bản ghi; Cassandra khoảng 245 dòng; Neo4j 19 node, 28 quan hệ. Các phép so sánh cache, index, đồ thị và partition chưa đại diện cho dữ liệu 10.000 sự kiện.
3. **Neo4j chưa cho thấy ưu thế.** Với đồ thị nhỏ, Neo4j chậm hơn Mongo `$lookup`. Cần đo lại với đồ thị khoảng 10.000 sự kiện và 30.000 quan hệ.
4. **Cassandra chưa cho thấy ưu thế rõ.** Đọc partition key chỉ nhanh hơn quét bảng khoảng 13% ở 245 dòng. Cần đo lại với hàng trăm nghìn dòng.
5. **Redis là phụ thuộc cứng cho xác thực.** Khi Redis dừng, API trả 401 sau 60 giây. Hệ thống chưa có cơ chế dự phòng phiên hoặc trả lỗi 503 rõ ràng.
6. **Không có sao lưu tự động và đo thời gian khôi phục.** NFR-09 mới được kiểm tra thủ công với dữ liệu nhỏ.
7. **Không có test tự động.** Mọi kiểm thử chức năng đều qua API thật; chưa có regression test chạy trong CI.
8. **Một nút, không sao chép.** MongoDB, Redis, Neo4j là một nút; Cassandra dùng `SimpleStrategy` hệ số 1. Không có chịu lỗi khi MongoDB hoặc Redis dừng.
9. **WebSocket chưa lọc người nhận.** Thông điệp sự kiện có thể đến client không sở hữu sự kiện.
10. **Thiếu màn hình lịch tháng.** Giao diện chưa có chế độ xem tháng; API đã có dữ liệu cần thiết.

## 7.9. Kết luận chương

- Đã chạy 46 test case API thật: 45 đạt, 1 không đạt (TC-43, Redis dừng).
- Đã phủ 15 FR: FR-01 đến FR-15 đều có ít nhất một test case.
- Đã chạy 5 phép benchmark, mỗi phép 20 mẫu. Không phép nào không chạy được.
- NFR đạt: NFR-06, NFR-07, NFR-08.
- NFR đạt ngưỡng độ trễ nhưng chưa đủ điều kiện: NFR-01, NFR-02.
- NFR chưa đo đủ: NFR-03, NFR-04, NFR-05, NFR-09, NFR-10.
- Sau kiểm thử: 0 sự kiện test, 15 chỉ mục MongoDB, 19 node Neo4j, điểm Redis của `an` là 120, backend health 200.
