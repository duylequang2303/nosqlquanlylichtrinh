# CHƯƠNG 3. ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS)

Chương này mô tả phạm vi, yêu cầu chức năng, yêu cầu phi chức năng tài liệu và các mẫu truy cập dữ liệu của ứng dụng. Các mã yêu cầu trong chương được dùng xuyên suốt từ thiết kế ở Chương 4 đến kiểm thử ở Chương 7.

## 3.1. Giới thiệu

### 3.1.1. Mục đích tài liệu

Tài liệu đặc tả yêu cầu phần mềm (SRS) là căn cứ thống nhất giữa hai thành viên khi thiết kế và kiểm thử. Tài liệu ghi rõ chức năng, chỉ tiêu chất lượng, mẫu truy cập dữ liệu và ràng buộc của hệ thống. Các chương sau tham chiếu trực tiếp mã yêu cầu trong tài liệu này.

### 3.1.2. Định nghĩa và từ viết tắt

Trong báo cáo, SRS là đặc tả yêu cầu phần mềm; FR là yêu cầu chức năng; NFR là yêu cầu phi chức năng; AP là mẫu truy cập dữ liệu; UC là ca sử dụng. TTL là thời gian sống của dữ liệu; p95 là phân vị độ trễ thứ 95; JWT là mã token xác thực; OTP là mật khẩu dùng một lần.

### 3.1.3. Tài liệu tham chiếu

Tài liệu dựa trên khuyến nghị IEEE Std 830-1998 cho đặc tả yêu cầu và IEEE Std 1016-2009 cho mô tả thiết kế. Tài liệu kỹ thuật của MongoDB, Redis, Cassandra, Neo4j và Spring Boot được dùng khi đối chiếu lệnh và cấu hình. Kết quả kiểm thử được đối chiếu ở Chương 7.

## 3.2. Mô tả tổng quan

### 3.2.1. Bối cảnh sản phẩm

Hệ thống là ứng dụng web quản lý lịch trình cá nhân. Người dùng tạo sự kiện, đặt nhắc nhở, ghi chú, xem lịch sử hoạt động và nhận gợi ý sự kiện theo sở thích. Phạm vi giới hạn ở lịch của một người, không có lịch nhóm, chia sẻ sự kiện hay đồng bộ với lịch bên ngoài.

Ứng dụng gồm giao diện React, backend Spring Boot và bốn CSDL NoSQL. Giao diện gọi API qua tiền tố `/api`; backend xử lý nghiệp vụ và ghi vào MongoDB, Redis, Cassandra, Neo4j theo đúng vai trò từng CSDL.

### 3.2.2. Tác nhân

Hệ thống có ba tác nhân. Người dùng cuối (`USER`) thao tác trên giao diện web và dùng các API cần đăng nhập. Quản trị viên (`ADMIN`) gọi nhóm API sao lưu, khôi phục, xuất và nhập dữ liệu. Tiến trình nền chạy mỗi 60 giây để quét nhắc nhở đến hạn và phát thông báo.

### 3.2.3. Ràng buộc và giả định

Hệ thống chỉ dùng bốn hệ quản trị NoSQL, không dùng CSDL quan hệ. Backend dùng Java 17 và Spring Boot 3.3.5, cổng 3001. Frontend dùng React với proxy `/api`. Bốn CSDL chạy một nút bằng Docker Compose; Cassandra dùng `SimpleStrategy` với hệ số sao chép 1.

Nhóm em giả định dữ liệu nằm trên một máy, không có cụm phân tán hay mạng bị chia cắt. Các thông số bí mật như khoá JWT và mật khẩu quản trị đọc từ biến môi trường. Hệ thống không cam kết chịu lỗi khi MongoDB hoặc Redis ngừng hoạt động vì hai thành phần này nắm dữ liệu gốc và phiên đăng nhập.

## 3.3. Yêu cầu chức năng

Hệ thống có 15 yêu cầu chức năng (`FR-01` đến `FR-15`), từ xác thực đến nhắc nhở tự động, liệt kê ở Bảng 3.1. Mỗi yêu cầu gắn với một hoặc vài mẫu truy cập dữ liệu (`AP`) ở mục 3.6.

**Bảng 3.1. Danh sách 15 yêu cầu chức năng**

| Mã | Tên yêu cầu | Mô tả nghiệp vụ | AP |
|---|---|---|---|
| FR-01 | Đăng ký tài khoản | Kiểm tra trùng `username` và `email`, băm mật khẩu BCrypt, tạo người dùng role `USER`, đồng bộ nút `User` sang Neo4j và ghi log đăng ký. | AP-12 |
| FR-02 | Đăng nhập, phiên và đăng xuất | Đối chiếu mật khẩu, ghi `login_logs`, cấp JWT hạn 86.400 giây và lưu phiên trên Redis. Đăng xuất xoá khoá phiên; API bảo vệ kiểm tra cả chữ ký JWT và phiên Redis. | AP-13 |
| FR-03 | Sinh và kiểm tra OTP | Sinh mã 6 chữ số, lưu `otp:{email}` trên Redis với TTL 300 giây. Xác minh đúng thì xoá khoá; sai hoặc hết hạn trả lỗi. | AP-14 |
| FR-04 | Xem, lọc và tìm sự kiện | Trả tối đa 200 sự kiện của người dùng, lọc theo thời gian, trạng thái, nhãn, từ khoá và sắp theo `startAt`. Truy vấn không lọc đọc từ cache Redis, cache trượt thì đọc MongoDB. | AP-01, AP-02 |
| FR-05 | Xem chi tiết sự kiện | Tìm sự kiện theo cặp `_id` và `userId` để cách ly dữ liệu từng người. | AP-04 |
| FR-06 | Tạo sự kiện kèm nhắc và nhãn | Lưu MongoDB, xoá cache, đưa nhắc nhở vào Redis, đồng bộ đồ thị Neo4j, ghi log Cassandra. | AP-05, AP-23 |
| FR-07 | Sửa sự kiện | Huỷ nhắc cũ, cập nhật sự kiện, xoá cache, lập nhắc mới, thay quan hệ nhãn trên Neo4j và ghi log. | AP-06 |
| FR-08 | Hoàn thành và cộng điểm | Cập nhật nguyên tử với điều kiện `status != done`. Lần đầu cộng 15, 10 hoặc 5 điểm theo mức ưu tiên vào bảng xếp hạng Redis. | AP-07, AP-18 |
| FR-09 | Xoá sự kiện | Xoá bản ghi MongoDB, xoá cache, huỷ nhắc Redis, xoá nút `Event` trên Neo4j và ghi log. | AP-08 |
| FR-10 | Quản lý ghi chú | Tạo, xem, sửa, xoá ghi chú; ghim ghi chú lên đầu danh sách; lọc theo nhãn, sự kiện hoặc từ khoá. | AP-09, AP-10, AP-11 |
| FR-11 | Thống kê sự kiện | Gom nhóm bằng `$group` trên MongoDB để đếm sự kiện theo trạng thái và mức ưu tiên. | AP-03 |
| FR-12 | Lịch sử hoạt động và thống kê ngày | Đọc Cassandra theo tháng, lọc theo loại hành động và đọc bảng đếm theo ngày. Ba bảng log có TTL 90 ngày. | AP-15, AP-16, AP-17 |
| FR-13 | Bảng xếp hạng | Đọc điểm từ Redis, ghép tên hiển thị từ MongoDB. Bảng xếp hạng công khai; điểm cá nhân cần đăng nhập. | AP-18 |
| FR-14 | Gợi ý và kết nối đồ thị | Gợi ý sự kiện theo nhãn quan tâm, tìm người dùng chung sở thích, tìm sự kiện liên quan và đường kết nối ngắn nhất tối đa 3 bước. | AP-19, AP-20, AP-21, AP-22 |
| FR-15 | Nhắc nhở tự động | Cron chạy mỗi 60 giây, giành khoá Redis, đọc nhắc đến hạn, ghi log và phát WebSocket. | AP-23 |

Hình 3.1 tóm tắt các ca sử dụng theo tác nhân. Các ca sử dụng quản lý sự kiện, ghi chú và gợi ý thuộc nhóm người dùng; ca quét nhắc nhở do tiến trình nền chạy; nhóm quản trị gồm sao lưu, khôi phục, xuất và nhập dữ liệu.

```mermaid
flowchart TB
    U["Người dùng USER"]
    A["Quản trị viên ADMIN"]
    J["Tiến trình nền"]
    subgraph H["Hệ thống quản lý lịch trình"]
        UC1(["Đăng ký, đăng nhập, OTP"])
        UC2(["Quản lý sự kiện"])
        UC3(["Quản lý ghi chú"])
        UC4(["Xem lịch sử và thống kê"])
        UC5(["Xem bảng xếp hạng"])
        UC6(["Gợi ý và kết nối đồ thị"])
        UC7(["Quản lý dữ liệu"])
        UC8(["Quét nhắc nhở tự động"])
    end
    U --> UC1
    U --> UC2
    U --> UC3
    U --> UC4
    U --> UC5
    U --> UC6
    A --> UC7
    J --> UC8
```

**Hình 3.1. Sơ đồ ca sử dụng tổng quát của hệ thống**

### 3.3.1. Đặc tả ca sử dụng UC-05 — Tạo sự kiện kèm nhắc nhở

Tác nhân là người dùng đã đăng nhập. Tiền điều kiện là phiên Redis hợp lệ; hậu điều kiện là sự kiện lưu ở MongoDB, nhắc nhở nằm ở Redis, nút và cạnh đồ thị được đồng bộ sang Neo4j, log ghi vào Cassandra. Người dùng nhập tiêu đề, thời gian, nhãn, mức ưu tiên và số phút nhắc trước; giao diện gửi `POST /api/events` kèm token.

Backend kiểm tra tiêu đề và thời gian bắt đầu, lưu tài liệu mới với trạng thái `pending`, xoá cache sự kiện và đưa nhắc nhở vào hàng đợi Redis. Sau đó backend đồng bộ nút `Event`, `Tag` sang Neo4j, ghi log và phát thông điệp WebSocket. Thiếu dữ liệu trả 400; lỗi MongoDB trả 500 và dừng luồng; lỗi Neo4j hoặc Cassandra chỉ ghi cảnh báo.

### 3.3.2. Đặc tả ca sử dụng UC-07 — Hoàn thành sự kiện

Tác nhân là người dùng sở hữu sự kiện. Hậu điều kiện là trạng thái chuyển sang `done` và điểm chỉ được cộng một lần. Giao diện gửi `PATCH /api/events/{id}/complete`.

Backend thực hiện cập nhật nguyên tử với điều kiện `_id`, `userId` và `status != done`. Nếu sự kiện đã hoàn thành, API trả `points = 0` và cờ `alreadyDone`. Khi cập nhật thành công, backend xoá cache, cộng 15, 10 hoặc 5 điểm theo mức ưu tiên vào bảng xếp hạng Redis, ghi log Cassandra và phát WebSocket.

## 3.4. Yêu cầu phi chức năng

Bảng 3.2 nêu 10 chỉ tiêu phi chức năng có số đo. Các ngưỡng đặt cho cấu hình bốn CSDL chạy trên một máy. Vì chạy một nút, hệ thống không cam kết chịu lỗi khi MongoDB hoặc Redis ngừng hoạt động.

**Bảng 3.2. Danh sách 10 yêu cầu phi chức năng**

| Mã | Nhóm | Chỉ tiêu đo được | Phương pháp kiểm chứng |
|---|---|---|---|
| NFR-01 | Hiệu năng đọc | `GET /api/events` với 10.000 sự kiện đạt p95 ≤ 500 ms khi đọc MongoDB và ≤ 100 ms khi trúng cache, ở tải 50 yêu cầu/giây trong 5 phút, lỗi dưới 1%. | Đo độ trễ API và kiểm thử tải |
| NFR-02 | Hiệu năng ghi | `POST /api/events` đạt p95 ≤ 800 ms ở tải 20 yêu cầu/giây trong 5 phút, lỗi dưới 1%. | Đo độ trễ API |
| NFR-03 | Đồng thời | 50 phiên đồng thời trong 10 phút, hỗn hợp đọc và ghi, lỗi dưới 1%, không trùng bản ghi. | Kiểm thử tải 50 người dùng ảo |
| NFR-04 | Độ sẵn sàng | API chính đạt tỷ lệ sẵn sàng ≥ 99% trong 60 phút, gián đoạn dưới 36 giây. | Gọi `/api/health` định kỳ |
| NFR-05 | Chịu lỗi | Khi dừng Cassandra hoặc Neo4j, ít nhất 19/20 lần ghi sự kiện vẫn trả 201 và đọc danh sách trả 200. | Dừng container phụ rồi gọi lặp API |
| NFR-06 | Nhất quán | Đọc sau ghi thấy ngay bản ghi mới. Cache cũ tối đa 120 giây. Log Cassandra xuất hiện trong 5 giây. | Ghi rồi đọc lại và kiểm tra CSDL |
| NFR-07 | Bảo mật | 100% API bảo vệ trả 401 khi thiếu token. Người dùng thường gọi API quản trị trả 403. Mật khẩu băm BCrypt. JWT hạn 86.400 giây. | Bộ kịch bản kiểm thử API |
| NFR-08 | Vòng đời log | Ba bảng log Cassandra có `default_time_to_live` bằng 7.776.000 giây, tức 90 ngày. | Truy vấn `system_schema.tables` |
| NFR-09 | Sao lưu và khôi phục | Sao lưu và khôi phục MongoDB tới 100 MB hoàn tất trong 10 phút, số bản ghi khớp hoàn toàn. | Chạy `mongodump` và `mongorestore` |
| NFR-10 | Triển khai | Backend khởi động trong 60 giây khi bốn container đã sẵn sàng và không dùng CSDL quan hệ. | Đo thời gian từ khi chạy JAR đến khi health trả 200 |

## 3.5. Yêu cầu dữ liệu đặc thù NoSQL

Dữ liệu của hệ thống khác nhau về khối lượng, tốc độ ghi, kiểu cấu trúc và vòng đời. Bảng 3.3 tóm tắt theo bốn góc nhìn volume, velocity, variety và TTL cho từng nhóm dữ liệu. Các con số là ước tính thiết kế cho quy mô khoảng 1.000 người dùng.

**Bảng 3.3. Yêu cầu dữ liệu theo volume, velocity, variety và vòng đời**

| Nhóm dữ liệu | Volume | Velocity | Variety | Vòng đời, TTL |
|---|---|---|---|---|
| Nghiệp vụ trên MongoDB: `users`, `events`, `notes` | 1.000 người dùng, 10.000 sự kiện (~20 MB), 5.000 ghi chú | Đọc 50 yêu cầu/giây, ghi 20 yêu cầu/giây | Tài liệu lồng nhau, trường thay đổi theo tính năng | Lưu vĩnh viễn, không TTL |
| Phiên, OTP, cache trên Redis | Vài nghìn khoá nhỏ, mỗi khoá vài trăm byte | Đọc mỗi yêu cầu API; ghi khi đăng nhập, đổi sự kiện | Chuỗi văn bản và JSON danh sách sự kiện | Phiên 1 ngày, OTP 5 phút, cache 120 giây |
| Hàng đợi nhắc và bảng xếp hạng | 1 đến vài nhắc mỗi sự kiện; 1.000 phần tử hạng | Ghi khi tạo sự kiện; quét nhắc mỗi 60 giây; đọc xếp hạng | Sorted set theo thời gian và theo điểm | Payload nhắc 7 ngày; bảng hạng không TTL |
| Nhật ký trên Cassandra | 5.000 dòng/ngày cho ba bảng log và bảng đếm | Ghi nối tiếp; đọc theo tháng hoặc theo hành động | Bản ghi phẳng: `action`, `target_id`, `metadata` | Log chi tiết 90 ngày; bảng đếm giữ lâu dài |
| Đồ thị trên Neo4j | 11.100 nút, 30.000 quan hệ | Ghi khi sự kiện, nhãn hoặc theo dõi đổi | Nút và cạnh có hướng, có thuộc tính riêng | Lưu vĩnh viễn, đồng bộ theo MongoDB |

## 3.6. Mẫu truy cập dữ liệu

Thiết kế lược đồ NoSQL bắt đầu từ 23 mẫu truy cập dữ liệu (`Access Pattern`) ở Bảng 3.4. Mỗi mẫu ghi rõ loại đọc hoặc ghi, tần suất sử dụng và độ trễ mục tiêu.

**Bảng 3.4. Danh sách 23 mẫu truy cập dữ liệu**

| Mã | Mẫu truy cập | Loại | Tần suất | Độ trễ mục tiêu |
|---|---|---|---|---|
| AP-01 | Đọc danh sách sự kiện qua cache | Đọc | Mở tab Lịch trình | p95 ≤ 100 ms |
| AP-02 | Lọc và tìm sự kiện theo thời gian, trạng thái, nhãn, từ khoá | Đọc | Khi lọc hoặc tìm kiếm | p95 ≤ 500 ms |
| AP-03 | Đếm sự kiện theo trạng thái và ưu tiên | Đọc | Khi gọi thống kê | p95 ≤ 500 ms |
| AP-04 | Đọc chi tiết sự kiện theo mã | Đọc | Khi xem chi tiết | p95 ≤ 200 ms |
| AP-05 | Tạo sự kiện kèm nhắc nhở và nhãn | Ghi | Khi thêm sự kiện | p95 ≤ 800 ms |
| AP-06 | Sửa sự kiện, thay nhắc nhở và nhãn | Ghi | Khi sửa lịch | p95 ≤ 800 ms |
| AP-07 | Hoàn thành sự kiện và cộng điểm | Ghi | Khi bấm Hoàn thành | p95 ≤ 500 ms |
| AP-08 | Xoá sự kiện, huỷ nhắc và xoá nút đồ thị | Ghi | Khi bấm Xoá | p95 ≤ 800 ms |
| AP-09 | Danh sách và lọc ghi chú | Đọc | Mở tab Ghi chú | p95 ≤ 500 ms |
| AP-10 | Tạo ghi chú mới | Ghi | Khi lưu ghi chú | p95 ≤ 500 ms |
| AP-11 | Sửa hoặc xoá ghi chú | Ghi | Khi sửa hoặc xoá ghi chú | p95 ≤ 500 ms |
| AP-12 | Đăng ký tài khoản | Ghi | Khi đăng ký | p95 ≤ 800 ms |
| AP-13 | Đăng nhập và tạo phiên | Đọc, ghi | Mỗi lần đăng nhập | p95 ≤ 500 ms |
| AP-14 | Sinh và kiểm tra OTP | Đọc, ghi | Khi dùng OTP | p95 ≤ 100 ms |
| AP-15 | Lịch sử hoạt động theo tháng | Đọc | Mở tab Lịch sử | p95 ≤ 500 ms |
| AP-16 | Lịch sử theo loại hành động | Đọc | Khi lọc hành động | p95 ≤ 500 ms |
| AP-17 | Đếm hoạt động theo ngày | Đọc | Mở tab Lịch sử | p95 ≤ 500 ms |
| AP-18 | Đọc bảng xếp hạng và tên hiển thị | Đọc | Mở tab Xếp hạng | p95 ≤ 300 ms |
| AP-19 | Gợi ý sự kiện theo sở thích | Đọc | Mở tab Gợi ý | p95 ≤ 500 ms |
| AP-20 | Tìm người dùng cùng sở thích | Đọc | Mở tab Gợi ý | p95 ≤ 500 ms |
| AP-21 | Tìm sự kiện chia sẻ nhãn | Đọc | Khi gọi API liên quan | p95 ≤ 500 ms |
| AP-22 | Đường kết nối ngắn nhất | Đọc | Khi gọi API kết nối | p95 ≤ 500 ms |
| AP-23 | Quét nhắc nhở đến hạn | Đọc, ghi | Mỗi 60 giây | Chu kỳ ≤ 60 giây |

## 3.7. Ma trận truy vết yêu cầu

Bảng 3.5 nối từng yêu cầu chức năng với ca sử dụng, mẫu truy cập, cấu trúc dữ liệu đáp ứng và mã kiểm thử ở Chương 7.

**Bảng 3.5. Ma trận truy vết FR, UC, AP, CSDL và kiểm thử**

| FR | UC | AP | CSDL và cấu trúc đáp ứng | Kiểm thử |
|---|---|---|---|---|
| FR-01 | UC-01 | AP-12 | Mongo `users` với chỉ mục unique; Neo4j `User`; Cassandra `activity_logs` | TC-06, TC-45 |
| FR-02 | UC-02, UC-03 | AP-13 | Mongo `users`; Redis `session:{token}`; Cassandra `login_logs`; Neo4j `User` | TC-02 đến TC-05, TC-40 đến TC-42 |
| FR-03 | UC-15 | AP-14 | Redis `otp:{email}` TTL 300 giây | TC-38, TC-39 |
| FR-04 | UC-04 | AP-01, AP-02 | Redis `cache:events:{userId}`; Mongo `events` với chỉ mục ghép, nhãn và text | TC-07 đến TC-10 |
| FR-05 | UC-04 | AP-04 | Mongo `events` lọc theo `_id` và `userId` | TC-11 đến TC-13 |
| FR-06 | UC-05 | AP-05, AP-23 | Mongo `events`; Redis sorted set và payload; Neo4j `Event`, `Tag`; Cassandra log | TC-14 đến TC-16 |
| FR-07 | UC-06 | AP-06 | Mongo `events`; Redis nhắc nhở; Neo4j `TAGGED_WITH`; Cassandra log | TC-17 |
| FR-08 | UC-07 | AP-07, AP-18 | Mongo `events.status`; Redis `leaderboard:productivity`; Cassandra log | TC-18, TC-19 |
| FR-09 | UC-08 | AP-08 | Mongo `events`; Redis cache và nhắc; Neo4j xoá nút; Cassandra log | TC-20, TC-21 |
| FR-10 | UC-09 | AP-09 đến AP-11 | Mongo `notes` với chỉ mục người dùng, sự kiện, nhãn, text; Cassandra log | TC-23 đến TC-26 |
| FR-11 | UC-10 | AP-03 | Mongo `events` gom nhóm theo trạng thái và ưu tiên | TC-22 |
| FR-12 | UC-11 | AP-15 đến AP-17 | Cassandra `activity_logs`, `activity_by_action`, `daily_activity_stats` | TC-27 đến TC-29 |
| FR-13 | UC-12 | AP-18 | Redis `leaderboard:productivity`; Mongo `users`; Neo4j `User` | TC-30, TC-31 |
| FR-14 | UC-13 | AP-19 đến AP-22 | Neo4j `INTERESTED_IN`, `TAGGED_WITH`, `CREATED`, `FOLLOWS` | TC-32 đến TC-37 |
| FR-15 | UC-14 | AP-23 | Redis `reminders:due`, `reminder:payload:{id}`, khoá cron; Cassandra log | TC-46 |

## 3.8. Tổng kết chương 3

Chương này chốt 15 yêu cầu chức năng, 10 yêu cầu phi chức năng có số đo và 23 mẫu truy cập dữ liệu. Ma trận ở Bảng 3.5 là căn cứ đối chiếu khi thiết kế bốn CSDL ở Chương 4 và khi kiểm thử ở Chương 7. Các mã FR, AP và TC giữ nguyên trong toàn báo cáo.
