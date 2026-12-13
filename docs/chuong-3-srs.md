# CHƯƠNG 3. ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS)

Tài liệu này đặc tả hệ thống Quản lý lịch trình cá nhân, phiên bản backend Java Spring Boot. Nội dung bám theo thiết kế thực tế trong `docs/01-thiet-ke-thuc-te.md` và mã nguồn trong `backend-java/`. Tài liệu không mô tả chức năng chưa có trong mã nguồn.

## 3.1. Giới thiệu

### 3.1.1. Mục đích tài liệu

Tài liệu xác định yêu cầu chức năng, yêu cầu phi chức năng, yêu cầu dữ liệu và mẫu truy cập dữ liệu của hệ thống. Tài liệu là căn cứ để thiết kế ở Chương 4, xây dựng ở Chương 5 và 6, kiểm thử ở Chương 7.

### 3.1.2. Phạm vi sản phẩm

Hệ thống là ứng dụng web quản lý lịch trình cá nhân. Người dùng tạo sự kiện, đặt nhắc nhở, ghi chú, xem lịch sử hoạt động, xem bảng xếp hạng và nhận gợi ý sự kiện. Hệ thống dùng bốn CSDL NoSQL: MongoDB, Redis, Cassandra và Neo4j. Backend là Java Spring Boot, frontend là React.

Phạm vi nghiệp vụ là lịch trình **cá nhân**. Mã nguồn không có lịch nhóm, không có chia sẻ sự kiện cho nhóm và không có phân quyền theo nhóm. Quan hệ giữa các người dùng chỉ gồm theo dõi (`FOLLOWS`), quan tâm chung tag (`INTERESTED_IN`) và gợi ý. Vì vậy tài liệu không đặc tả lịch nhóm.

Ngoài phạm vi: đồng bộ với Google Calendar, gửi email/push/SMS thật, ứng dụng di động, thanh toán, đa tenant, cụm nhiều node và sharding.

### 3.1.3. Đối tượng sử dụng

| Đối tượng | Vai trò |
|---|---|
| Người dùng cuối (`USER`) | Quản lý sự kiện, ghi chú, nhắc nhở, xem lịch sử, xếp hạng và gợi ý |
| Quản trị viên (`ADMIN`) | Cùng quyền người dùng; thêm quyền gọi 4 endpoint backup/restore/export/import |
| Tiến trình nhắc nhở | Tác nhân hệ thống, chạy mỗi phút để xử lý nhắc nhở đến hạn |

### 3.1.4. Định nghĩa và từ viết tắt

| Từ viết tắt | Nghĩa |
|---|---|
| SRS | Software Requirements Specification — đặc tả yêu cầu phần mềm |
| FR | Functional Requirement — yêu cầu chức năng |
| NFR | Non-Functional Requirement — yêu cầu phi chức năng |
| AP | Access Pattern — mẫu truy cập dữ liệu |
| UC | Use Case — ca sử dụng |
| CSDL | Cơ sở dữ liệu |
| JWT | JSON Web Token — token xác thực |
| TTL | Time To Live — thời gian sống của dữ liệu |
| p95 | Phân vị 95 của độ trễ |

### 3.1.5. Tài liệu tham chiếu

- `docs/01-thiet-ke-thuc-te.md` — thiết kế thực tế đã chốt.
- `docs/02-index-va-cau-hinh.md` — index, TTL, cấu hình và phân quyền.
- Mã nguồn `backend-java/src/main/java/vn/duy/nosqlschedule/`.
- Template báo cáo của giảng viên, mục 3.1–3.8.

## 3.2. Mô tả tổng quan

### 3.2.1. Bối cảnh sản phẩm

```
Người dùng (trình duyệt, React)
        |
        | HTTP, JSON, /api, WebSocket /ws
        v
Backend Java Spring Boot (cổng 3001)
        |
        +-- MongoDB: users, events, notes
        +-- Redis: phiên, OTP, cache, nhắc nhở, điểm
        +-- Cassandra: log hoạt động, log đăng nhập, đếm ngày
        +-- Neo4j: quan hệ người dùng - sự kiện - tag
```

Frontend React chạy ở cổng 5173 trong môi trường phát triển và chuyển tiếp `/api` sang cổng 3001. Hệ thống không có máy chủ xác thực bên ngoài. Toàn bộ thành phần chạy trên một máy cá nhân.

### 3.2.2. Tác nhân

| Mã | Tác nhân | Mô tả |
|---|---|---|
| ACT-01 | Người dùng (`USER`) | Người đã đăng ký tài khoản, thao tác qua giao diện React |
| ACT-02 | Quản trị viên (`ADMIN`) | Tài khoản quản trị, dùng endpoint `/api/admin/**` để sao lưu và khôi phục |
| ACT-03 | Tiến trình nhắc nhở | Cron trong backend, chạy mỗi 60 giây, không phải con người |

### 3.2.3. Ràng buộc

- Chỉ dùng bốn CSDL NoSQL: MongoDB, Redis, Cassandra, Neo4j. Không dùng CSDL quan hệ.
- Backend Java 17, Spring Boot 3.3.5, Maven. Frontend React không đổi.
- API giữ tiền tố `/api`, cổng 3001. WebSocket ở `/ws`.
- Bốn CSDL chạy bằng Docker Compose trên một máy.
- Không cam kết cụm nhiều node: MongoDB, Redis, Neo4j là một nút; Cassandra dùng `SimpleStrategy` với hệ số sao chép 1.
- Không gửi thông báo ra ngoài. Nhắc nhở chỉ ghi log, gửi WebSocket và ghi Cassandra.

### 3.2.4. Giả định và phụ thuộc

- Máy chạy có JDK 17, Maven 3.9 trở lên và Docker.
- Bốn container đã lên trước khi backend khởi động.
- Dữ liệu mẫu đã có trong MongoDB; tài khoản demo `an` / `password123`.
- Tài khoản `ADMIN` được tạo khi khởi động nếu chưa có.
- Người dùng có kết nối mạng tới máy chủ backend.

## 3.3. Yêu cầu chức năng

### 3.3.1. Danh sách yêu cầu chức năng

Hệ thống có 15 yêu cầu chức năng. Mỗi yêu cầu tương ứng với hành vi có thật trong backend Java.

#### FR-01. Đăng ký tài khoản

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-01 |
| Tên | Đăng ký tài khoản |
| Mô tả | Người dùng gửi tên đăng nhập, email, mật khẩu và họ tên. Hệ thống kiểm tra trùng, băm mật khẩu bằng BCrypt, tạo tài khoản role `USER`, tạo node `User` trong Neo4j và ghi log `register`. Lỗi Neo4j hoặc Cassandra không chặn việc tạo tài khoản. |
| Tác nhân | Người dùng |
| Đầu vào | `username`, `email`, `password`, `fullName` (có thể rỗng) |
| Đầu ra | HTTP 201 `{id, username, email}`; HTTP 400 nếu thiếu trường; HTTP 409 nếu trùng username hoặc email |
| Điều kiện trước | Chưa đăng nhập; username và email chưa tồn tại |
| Điều kiện sau | Bản ghi `users` có role `USER`; phiên chưa được tạo |
| AP liên quan | AP-12 |

#### FR-02. Đăng nhập, duy trì phiên và đăng xuất

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-02 |
| Tên | Đăng nhập, duy trì phiên và đăng xuất |
| Mô tả | Người dùng đăng nhập bằng username hoặc email. Hệ thống kiểm tra mật khẩu BCrypt, ghi `login_logs`, tạo JWT hạn 86.400 giây, lưu phiên `session:{token}` trong Redis cùng hạn, đồng bộ node `User` và ghi log `login`. Mọi API bảo vệ kiểm tra token hợp lệ và phiên còn trong Redis. Đăng xuất xoá phiên. |
| Tác nhân | Người dùng |
| Đầu vào | `username` (hoặc email), `password`; header `Authorization: Bearer <token>` khi đăng xuất |
| Đầu ra | HTTP 200 `{token, user:{id, username, fullName}}`; HTTP 401 nếu sai tài khoản hoặc mật khẩu |
| Điều kiện trước | Tài khoản tồn tại |
| Điều kiện sau | Redis có `session:{token}`; người dùng nhận token dùng cho các API sau |
| AP liên quan | AP-13 |

#### FR-03. Sinh và kiểm tra OTP

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-03 |
| Tên | Sinh và kiểm tra OTP |
| Mô tả | Hệ thống sinh mã 6 số, lưu `otp:{email}` trong Redis với TTL 300 giây. API trả `devCode` để phục vụ demo; hệ thống không gửi email thật. Kiểm tra mã đúng thì xoá key. |
| Tác nhân | Người dùng |
| Đầu vào | `email`; sau đó `email` và `code` |
| Đầu ra | HTTP 200 `{ok:true, devCode}`; HTTP 400 nếu mã sai hoặc hết hạn |
| Điều kiện trước | Không cần đăng nhập |
| Điều kiện sau | Key OTP bị xoá sau khi xác thực thành công |
| AP liên quan | AP-14 |

#### FR-04. Xem, lọc và tìm kiếm sự kiện

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-04 |
| Tên | Xem, lọc và tìm kiếm sự kiện |
| Mô tả | Hệ thống trả danh sách sự kiện của người dùng hiện tại, tối đa 200 bản ghi, sắp xếp theo `startAt`. Có thể lọc theo khoảng thời gian, trạng thái, tag và tìm full-text. Khi không có bộ lọc, hệ thống đọc cache `cache:events:{userId}` trước; cache trúng thì trả `source=redis-cache`, cache trượt thì đọc MongoDB và ghi cache TTL 120 giây với `source=mongodb`. |
| Tác nhân | Người dùng |
| Đầu vào | `from`, `to`, `status`, `tag`, `q`, `sort` (mặc định `startAt`) |
| Đầu ra | HTTP 200 `{source, items:[...]}` |
| Điều kiện trước | Đã đăng nhập |
| Điều kiện sau | Cache được ghi nếu là truy vấn không lọc |
| AP liên quan | AP-01, AP-02 |

#### FR-05. Xem chi tiết một sự kiện

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-05 |
| Tên | Xem chi tiết một sự kiện |
| Mô tả | Hệ thống tìm sự kiện theo `_id` và `userId` của người đang đăng nhập. Không trả sự kiện của người khác. |
| Tác nhân | Người dùng |
| Đầu vào | `id` sự kiện |
| Đầu ra | HTTP 200 document sự kiện; HTTP 400 nếu id sai định dạng; HTTP 404 nếu không thấy |
| Điều kiện trước | Đã đăng nhập; sự kiện thuộc người dùng |
| Điều kiện sau | Không thay đổi dữ liệu |
| AP liên quan | AP-04 |

#### FR-06. Tạo sự kiện kèm nhắc nhở và tag

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-06 |
| Tên | Tạo sự kiện kèm nhắc nhở và tag |
| Mô tả | Hệ thống tạo sự kiện với `status=pending`, mặc định `priority=medium`. Các trường được phép ghi gồm tiêu đề, mô tả, địa điểm, thời gian, cả ngày, category, tag, ưu tiên, lặp lại, nhắc nhở, checklist, tệp đính kèm. Hệ thống xoá cache danh sách, đưa nhắc nhở vào Redis, đồng bộ node `Event` và quan hệ `CREATED`, `TAGGED_WITH` trong Neo4j, ghi log `create_event` và gửi WebSocket `event_created`. Lỗi Neo4j không làm hỏng sự kiện đã ghi trong MongoDB. |
| Tác nhân | Người dùng |
| Đầu vào | `title`, `startAt` (bắt buộc); các trường còn lại tuỳ chọn |
| Đầu ra | HTTP 201 document sự kiện; HTTP 400 nếu thiếu tiêu đề hoặc thời gian bắt đầu |
| Điều kiện trước | Đã đăng nhập |
| Điều kiện sau | MongoDB có sự kiện; Redis có cache bị xoá và nhắc nhở; Neo4j có node; Cassandra có log |
| AP liên quan | AP-05, AP-23 |

#### FR-07. Sửa sự kiện

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-07 |
| Tên | Sửa sự kiện |
| Mô tả | Hệ thống đọc sự kiện cũ, huỷ nhắc nhở cũ, cập nhật các trường cho phép, lưu lại, xoá cache, đặt lại nhắc nhở, thay toàn bộ quan hệ tag trong Neo4j và ghi log `update_event`. Trường `status` không được đổi qua API này; chỉ đổi qua FR-08. Người dùng chỉ sửa được sự kiện của mình. |
| Tác nhân | Người dùng |
| Đầu vào | `id` sự kiện và các trường cần sửa |
| Đầu ra | HTTP 200 document sau khi sửa; HTTP 400 nếu id sai; HTTP 404 nếu không thấy |
| Điều kiện trước | Đã đăng nhập; sự kiện thuộc người dùng |
| Điều kiện sau | Nhắc nhở cũ bị xoá; nhắc nhở mới được đặt; tag trong Neo4j khớp danh sách mới |
| AP liên quan | AP-06 |

#### FR-08. Đánh dấu hoàn thành và cộng điểm

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-08 |
| Tên | Đánh dấu hoàn thành và cộng điểm |
| Mô tả | Hệ thống chỉ cập nhật khi sự kiện chưa ở trạng thái `done`. Lần đầu cộng điểm theo ưu tiên: cao 15, trung bình 10, thấp 5 điểm vào `leaderboard:productivity`. Lần gọi thứ hai trả `points=0` và `alreadyDone=true`, không cộng thêm. Hệ thống xoá cache, ghi log `complete_event` và gửi WebSocket `event_status_changed`. |
| Tác nhân | Người dùng |
| Đầu vào | `id` sự kiện |
| Đầu ra | HTTP 200 `{event, points}` hoặc `{event, points:0, alreadyDone:true}`; HTTP 404 nếu không thấy |
| Điều kiện trước | Đã đăng nhập; sự kiện thuộc người dùng |
| Điều kiện sau | Trạng thái `done`; điểm chỉ tăng một lần |
| AP liên quan | AP-07, AP-18 |

#### FR-09. Xoá sự kiện

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-09 |
| Tên | Xoá sự kiện |
| Mô tả | Hệ thống xoá sự kiện theo `_id` và `userId`, xoá cache danh sách, huỷ nhắc nhở trong Redis, xoá node `Event` và các quan hệ liên quan trong Neo4j, ghi log `delete_event` và gửi WebSocket `event_deleted`. |
| Tác nhân | Người dùng |
| Đầu vào | `id` sự kiện |
| Đầu ra | HTTP 200 `{ok:true}`; HTTP 404 nếu không thấy |
| Điều kiện trước | Đã đăng nhập; sự kiện thuộc người dùng |
| Điều kiện sau | Sự kiện không còn trong MongoDB, Redis và Neo4j |
| AP liên quan | AP-08 |

#### FR-10. Quản lý ghi chú

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-10 |
| Tên | Quản lý ghi chú |
| Mô tả | Người dùng tạo, xem, sửa và xoá ghi chú. Danh sách sắp xếp ghim trước, sau đó theo `createdAt` giảm dần, tối đa 200 bản ghi. Có thể lọc theo tag, `eventId` và tìm full-text. Tạo ghi chú có ghi log `create_note`; sửa và xoá không ghi log. |
| Tác nhân | Người dùng |
| Đầu vào | `title`, `content`, `tags`, `eventId`, `mood`, `pinned`, `images` |
| Đầu ra | HTTP 200/201 document ghi chú; HTTP 404 khi sửa hoặc xoá ghi chú không tồn tại |
| Điều kiện trước | Đã đăng nhập |
| Điều kiện sau | Ghi chú thuộc đúng người dùng |
| AP liên quan | AP-09, AP-10, AP-11 |

#### FR-11. Thống kê sự kiện

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-11 |
| Tên | Thống kê sự kiện |
| Mô tả | Hệ thống đếm sự kiện của người dùng theo `status` và theo `priority` bằng aggregation của MongoDB. API này chưa có màn hình giao diện. |
| Tác nhân | Người dùng |
| Đầu vào | Không có tham số |
| Đầu ra | HTTP 200 `{byStatus:[{_id,count}], byPriority:[{_id,count}]}` |
| Điều kiện trước | Đã đăng nhập |
| Điều kiện sau | Không thay đổi dữ liệu |
| AP liên quan | AP-03 |

#### FR-12. Xem lịch sử hoạt động và thống kê theo ngày

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-12 |
| Tên | Xem lịch sử hoạt động và thống kê theo ngày |
| Mô tả | Hệ thống đọc Cassandra theo tháng hiện tại: 50 dòng gần nhất, lọc theo loại hành động, và đếm hoạt động từng ngày. Dữ liệu log có TTL 90 ngày. |
| Tác nhân | Người dùng |
| Đầu vào | `month` (YYYY-MM, mặc định tháng hiện tại), `action`, `limit` |
| Đầu ra | HTTP 200 mảng dòng log (snake_case) hoặc mảng `{day,count}` |
| Điều kiện trước | Đã đăng nhập; Cassandra đang chạy |
| Điều kiện sau | Không thay đổi dữ liệu |
| AP liên quan | AP-15, AP-16, AP-17 |

#### FR-13. Xem bảng xếp hạng

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-13 |
| Tên | Xem bảng xếp hạng |
| Mô tả | Hệ thống đọc top điểm từ Redis và lấy tên hiển thị từ MongoDB. Nếu MongoDB thiếu bản ghi, hệ thống lấy username từ Neo4j. Bảng xếp hạng công khai, không cần token. API `/me` trả điểm của người đang đăng nhập. |
| Tác nhân | Người dùng; khách chưa đăng nhập với bảng công khai |
| Đầu vào | `top` (mặc định 10) |
| Đầu ra | HTTP 200 mảng `{userId, points, username, displayName}`; `/me` trả `{userId, username, displayName, points}` |
| Điều kiện trước | Redis có dữ liệu điểm |
| Điều kiện sau | Không thay đổi dữ liệu |
| AP liên quan | AP-18 |

#### FR-14. Gợi ý sự kiện, người dùng và kết nối

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-14 |
| Tên | Gợi ý sự kiện, người dùng và kết nối |
| Mô tả | Hệ thống dùng Neo4j để gợi ý sự kiện theo tag quan tâm, tìm người dùng có tag chung, tìm sự kiện chia sẻ tag, thêm quan tâm, theo dõi người dùng và tìm đường kết nối ngắn nhất tối đa 3 bước. |
| Tác nhân | Người dùng |
| Đầu vào | `limit` (mặc định 10), `eventId`, `tag`, `userId` |
| Đầu ra | HTTP 200 mảng kết quả; HTTP 200 `{ok:true}` cho thao tác ghi |
| Điều kiện trước | Đã đăng nhập; Neo4j đang chạy |
| Điều kiện sau | Quan hệ `INTERESTED_IN` hoặc `FOLLOWS` có thể được thêm |
| AP liên quan | AP-19, AP-20, AP-21, AP-22 |

#### FR-15. Nhắc nhở tự động

| Thuộc tính | Nội dung |
|---|---|
| Mã | FR-15 |
| Tên | Nhắc nhở tự động |
| Mô tả | Cron chạy mỗi 60 giây. Tiến trình lấy khoá Redis `lock:job:reminder-job` bằng `SET NX EX 25`, đọc các phần tử đến hạn trong `reminders:due`, đọc payload, kiểm tra `userId` và `eventId`, ghi log `reminder_sent` vào Cassandra, gửi WebSocket `reminder_due` và xoá phần tử khỏi hàng đợi. Hệ thống không gửi email, push hoặc SMS. |
| Tác nhân | Tiến trình nhắc nhở |
| Đầu vào | Thời điểm hiện tại; các key `reminders:due`, `reminder:payload:{id}` |
| Đầu ra | Log Cassandra, thông điệp WebSocket; hàng đợi giảm |
| Điều kiện trước | Redis có nhắc nhở đến hạn; cron đang chạy |
| Điều kiện sau | Nhắc nhở đến hạn bị xoá khỏi Redis |
| AP liên quan | AP-23 |

### 3.3.2. Danh sách use case

| Mã UC | Tên use case | Tác nhân | FR liên quan |
|---|---|---|---|
| UC-01 | Đăng ký tài khoản | Người dùng | FR-01 |
| UC-02 | Đăng nhập | Người dùng | FR-02 |
| UC-03 | Đăng xuất | Người dùng | FR-02 |
| UC-04 | Xem, lọc và xem chi tiết sự kiện | Người dùng | FR-04, FR-05 |
| UC-05 | Tạo sự kiện kèm nhắc nhở | Người dùng | FR-06 |
| UC-06 | Sửa sự kiện | Người dùng | FR-07 |
| UC-07 | Đánh dấu hoàn thành sự kiện | Người dùng | FR-08 |
| UC-08 | Xoá sự kiện | Người dùng | FR-09 |
| UC-09 | Quản lý ghi chú | Người dùng | FR-10 |
| UC-10 | Xem thống kê sự kiện | Người dùng | FR-11 |
| UC-11 | Xem lịch sử hoạt động | Người dùng | FR-12 |
| UC-12 | Xem bảng xếp hạng | Người dùng, khách | FR-13 |
| UC-13 | Xem gợi ý và kết nối người dùng | Người dùng | FR-14 |
| UC-14 | Nhận nhắc nhở tự động | Tiến trình nhắc nhở | FR-15 |
| UC-15 | Yêu cầu và kiểm tra OTP | Người dùng | FR-03 |
| UC-16 | Sao lưu, khôi phục, xuất và nhập dữ liệu | Quản trị viên | Không thuộc 15 FR; kiểm chứng cho NFR-09 |

### 3.3.3. Đặc tả use case mẫu 1 — UC-05 Tạo sự kiện kèm nhắc nhở

| Thuộc tính | Nội dung |
|---|---|
| Mã | UC-05 |
| Tên | Tạo sự kiện kèm nhắc nhở |
| Tác nhân | Người dùng |
| Mục tiêu | Lưu một sự kiện mới, đặt nhắc nhở và cập nhật dữ liệu liên quan |
| Tiền điều kiện | Người dùng đã đăng nhập; token còn phiên trong Redis |
| Hậu điều kiện | Sự kiện có trong MongoDB; nhắc nhở có trong Redis; node và quan hệ có trong Neo4j; log có trong Cassandra |

**Luồng chính**

1. Người dùng mở tab Lịch trình và nhập tiêu đề, thời gian bắt đầu, thời gian kết thúc, địa điểm, tag, mức ưu tiên và số phút nhắc trước.
2. Frontend gửi `POST /api/events` kèm token.
3. Backend kiểm tra token và phiên Redis.
4. Backend kiểm tra tiêu đề và `startAt`; thiếu thì trả HTTP 400.
5. Backend tạo document `events` với `userId` lấy từ token, `status=pending`, các trường mặc định nếu thiếu.
6. Backend xoá `cache:events:{userId}`.
7. Backend tính thời điểm nhắc, ghi phần tử vào `reminders:due` và payload vào `reminder:payload:{id}` nếu thời điểm nhắc còn ở tương lai.
8. Backend ghi node `Event`, quan hệ `CREATED`, node `Tag` và quan hệ `TAGGED_WITH` trong Neo4j.
9. Backend ghi `activity_logs` và `activity_by_action`, tăng counter ngày trong Cassandra.
10. Backend gửi WebSocket `event_created`.
11. Backend trả HTTP 201 với document sự kiện.

**Luồng thay thế**

- 2a. Người dùng không nhập thời gian kết thúc: backend dùng `endAt = startAt`.
- 5a. Người dùng không nhập tag: sự kiện có mảng tag rỗng; không tạo quan hệ `TAGGED_WITH`.
- 5b. Người dùng không nhập nhắc nhở: không ghi vào Redis; cron không xử lý sự kiện này.
- 8a. Neo4j lỗi: backend ghi cảnh báo, không trả lỗi; sự kiện trong MongoDB vẫn hợp lệ. Gợi ý có thể thiếu node cho đến lần đồng bộ sau.
- 9a. Cassandra lỗi: backend ghi cảnh báo; API vẫn trả 201.

**Ngoại lệ**

- E1. Token thiếu hoặc phiên hết hạn: HTTP 401, không tạo dữ liệu.
- E2. `startAt` sai định dạng: HTTP 400, không tạo dữ liệu.
- E3. MongoDB lỗi: HTTP 500, không có sự kiện; Redis và Neo4j không được gọi.
- E4. Redis lỗi khi đặt nhắc nhở: sự kiện vẫn được tạo; nhắc nhở có thể không chạy.

**Dữ liệu đọc/ghi**

| CSDL | Đọc | Ghi |
|---|---|---|
| MongoDB | — | `events` |
| Redis | — | `cache:events:{userId}` (xoá), `reminders:due`, `reminder:payload:{id}` |
| Cassandra | — | `activity_logs`, `activity_by_action`, `daily_activity_stats` |
| Neo4j | `User` theo id | `Event`, `Tag`, `CREATED`, `TAGGED_WITH` |

**AP liên quan:** AP-05, AP-23.

### 3.3.4. Đặc tả use case mẫu 2 — UC-07 Đánh dấu hoàn thành sự kiện

| Thuộc tính | Nội dung |
|---|---|
| Mã | UC-07 |
| Tên | Đánh dấu hoàn thành sự kiện |
| Tác nhân | Người dùng |
| Mục tiêu | Chuyển sự kiện sang `done` và cộng điểm đúng một lần |
| Tiền điều kiện | Đã đăng nhập; sự kiện thuộc người dùng |
| Hậu điều kiện | `status=done`; điểm tăng một lần; log và WebSocket được ghi |

**Luồng chính**

1. Người dùng bấm nút Hoàn thành trên một sự kiện chưa xong.
2. Frontend gửi `PATCH /api/events/{id}/complete`.
3. Backend tìm và cập nhật nguyên tử với điều kiện `_id`, `userId`, `status != done`.
4. Backend xoá cache danh sách sự kiện.
5. Backend tính điểm theo ưu tiên: cao 15, trung bình 10, thấp 5.
6. Backend cộng điểm bằng `ZINCRBY` vào `leaderboard:productivity`.
7. Backend ghi log `complete_event` kèm số điểm.
8. Backend gửi WebSocket `event_status_changed`.
9. Backend trả HTTP 200 `{event, points}`.

**Luồng thay thế**

- 3a. Sự kiện đã `done`: backend không cập nhật, không cộng điểm; trả `{event, points:0, alreadyDone:true}`.
- 5a. Sự kiện không có `priority`: backend dùng mức trung bình, cộng 10 điểm.

**Ngoại lệ**

- E1. Không tìm thấy sự kiện hoặc sự kiện của người khác: HTTP 404.
- E2. id sai định dạng: HTTP 400.
- E3. Redis lỗi sau khi MongoDB đã cập nhật: API trả lỗi 500; trạng thái đã đổi nhưng điểm có thể chưa cộng. Đây là điểm không nhất quán đã biết giữa MongoDB và Redis.
- E4. Cassandra lỗi: log có thể thiếu; trạng thái và điểm vẫn đúng.

**Dữ liệu đọc/ghi**

| CSDL | Đọc | Ghi |
|---|---|---|
| MongoDB | `events` | `events.status`, `updatedAt` |
| Redis | — | `cache:events:{userId}` (xoá), `leaderboard:productivity` |
| Cassandra | — | `activity_logs`, `activity_by_action`, `daily_activity_stats` |
| Neo4j | — | Không ghi |

**AP liên quan:** AP-07, AP-18.

## 3.4. Yêu cầu phi chức năng

Các số đo dưới đây dùng cho máy cá nhân chạy bốn container trên cùng một máy. Chương 7 kiểm chứng bằng k6/JMeter, script kiểm thử API và lệnh hệ thống.

| Mã | Nhóm | Yêu cầu đo được | Cách kiểm chứng |
|---|---|---|---|
| NFR-01 | Hiệu năng đọc | `GET /api/events` với 10.000 sự kiện đạt p95 ≤ 500 ms khi không có cache và p95 ≤ 100 ms khi cache trúng, tải 50 yêu cầu/giây trong 5 phút, tỉ lệ lỗi < 1% | Chương 7, mục 7.2; k6 hoặc JMeter; chạy 3 lần, lấy trung vị |
| NFR-02 | Hiệu năng ghi | `POST /api/events` đạt p95 ≤ 800 ms ở tải 20 yêu cầu/giây trong 5 phút, tỉ lệ lỗi < 1% | Chương 7, mục 7.2; k6; đếm document trước và sau |
| NFR-03 | Số người dùng đồng thời | 50 phiên đồng thời chạy 10 phút với hỗn hợp đọc/ghi; tỉ lệ lỗi < 1%; không tạo sự kiện trùng | Chương 7, mục 7.2; k6 với 50 virtual user; đối chiếu số document |
| NFR-04 | Độ sẵn sàng | Trong 60 phút demo, độ sẵn sàng của API chính ≥ 99% (thời gian gián đoạn ≤ 36 giây) | Chương 7, mục 7.3; gọi health mỗi 10 giây, tính tỉ lệ thành công |
| NFR-05 | Chịu lỗi | Khi dừng Cassandra hoặc Neo4j, ít nhất 19/20 lần `POST /api/events` vẫn trả 201; API đọc danh sách sự kiện vẫn trả 200 | Chương 7, mục 7.3; dừng container, chạy 20 lần, ghi log |
| NFR-06 | Nhất quán | Sau khi tạo hoặc sửa sự kiện, lần đọc kế tiếp thấy dữ liệu mới (read-after-write). Cache danh sách cũ tối đa 120 giây. Log Cassandra xuất hiện trong vòng 5 giây sau thao tác ghi. | Chương 7, mục 7.1; gọi API và truy vấn Mongo/Cassandra ngay sau đó |
| NFR-07 | Bảo mật | 100% endpoint bảo vệ trả 401 khi không có token; tài khoản `USER` gọi `/api/admin/**` trả 403; mật khẩu lưu bằng BCrypt; JWT hết hạn sau 86.400 giây | Chương 7, mục 7.1; bộ test API và kiểm tra header |
| NFR-08 | Thời gian sống log | Ba bảng log Cassandra có `default_time_to_live = 7.776.000` giây (90 ngày) | Chương 7, mục 7.1; truy vấn `system_schema.tables` |
| NFR-09 | Sao lưu và khôi phục | Sao lưu và khôi phục MongoDB với dữ liệu ≤ 100 MB hoàn tất trong ≤ 10 phút; số bản ghi `users`, `events`, `notes` sau khôi phục bằng trước | Chương 7, mục 7.3; gọi endpoint admin, đếm bằng mongosh |
| NFR-10 | Khả năng triển khai | Backend khởi động trong ≤ 60 giây khi bốn container đã lên; chỉ dùng Docker Compose, không cần CSDL quan hệ | Chương 7, mục 7.1; đo từ lúc chạy `java -jar` đến khi `/api/health` trả 200 |

Ghi chú: NFR-04 và NFR-05 dùng mô hình một nút. Hệ thống không cam kết chịu lỗi khi MongoDB hoặc Redis dừng, vì hai CSDL này giữ dữ liệu chính và phiên.

## 3.5. Yêu cầu dữ liệu

### 3.5.1. Đặc tính dữ liệu

Khối lượng là ước tính thiết kế cho đồ án, không phải số đo trên máy hiện tại.

| Nhóm dữ liệu | Khối lượng ước tính | Tốc độ phát sinh | Tỉ lệ đọc/ghi | Nhất quán cần có | Thời gian sống | CSDL |
|---|---|---|---|---|---|---|
| Người dùng | 1.000 tài khoản, khoảng 1 KB/tài khoản | 10 tài khoản/ngày | Đọc nhiều, ghi ít | Đọc sau ghi tức thời | Vĩnh viễn | MongoDB `users` |
| Sự kiện | 10.000 sự kiện, khoảng 2 KB/sự kiện (khoảng 20 MB) | Cao nhất 20 sự kiện/giây khi kiểm thử | Đọc 50/giây, ghi 20/giây | Đọc sau ghi tức thời; cache có thể cũ 120 giây | Vĩnh viễn | MongoDB `events` |
| Ghi chú | 5.000 ghi chú, khoảng 2 KB/ghi chú | 1 ghi chú/giây | Đọc 10/giây | Đọc sau ghi tức thời | Vĩnh viễn | MongoDB `notes` |
| Phiên đăng nhập | 1.000 phiên, khoảng 1 KB/phiên | 10 phiên/phút | Đọc mọi request | Mạnh trong một nút Redis | 86.400 giây | Redis `session:{token}` |
| OTP | 100 mã/ngày | Khi người dùng yêu cầu | Đọc/ghi thấp | Mạnh trong một nút Redis | 300 giây | Redis `otp:{email}` |
| Cache sự kiện | 50 key, khoảng 1 MB | Khi đọc danh sách | Đọc 50/giây | Chấp nhận cũ 120 giây | 120 giây | Redis `cache:events:{userId}` |
| Hàng đợi nhắc nhở | 1.000 phần tử | Theo sự kiện tạo/sửa | Đọc mỗi phút | Chấp nhận trễ dưới 60 giây | Payload 7 ngày | Redis `reminders:due`, `reminder:payload:{id}` |
| Bảng xếp hạng | 1.000 thành viên | Khi sự kiện hoàn thành | Đọc nhiều | Chấp nhận trễ khi hiển thị | Không TTL | Redis `leaderboard:productivity` |
| Log hoạt động | 5.000 dòng/ngày; 450.000 dòng trong 90 ngày; khoảng 0,5 KB/dòng (khoảng 225 MB) | 5.000 dòng/ngày | Ghi nhiều, đọc theo user/tháng | Nhất quán sau (best-effort) | 90 ngày | Cassandra `activity_logs` |
| Log theo hành động | Bằng log hoạt động | 5.000 dòng/ngày | Đọc theo user/action/tháng | Nhất quán sau | 90 ngày | Cassandra `activity_by_action` |
| Log đăng nhập | 500 dòng/ngày; 45.000 dòng trong 90 ngày | 500 dòng/ngày | Đọc ít | Nhất quán sau | 90 ngày | Cassandra `login_logs` |
| Đếm hoạt động ngày | 1.000 người dùng × 10 hành động | Tăng mỗi hành động | Đọc theo tháng | Counter, không TTL | Vĩnh viễn | Cassandra `daily_activity_stats` |
| Đồ thị quan hệ | 1.000 `User`, 10.000 `Event`, 100 `Tag`; khoảng 30.000 quan hệ | Theo sự kiện và thao tác quan tâm | Đọc 20/giây | Nhất quán sau, đồng bộ best-effort | Vĩnh viễn | Neo4j |

### 3.5.2. Mô hình khái niệm

Các thực thể chính: Người dùng, Sự kiện, Ghi chú, Nhắc nhở, Tag, Nhật ký hoạt động, Điểm năng suất. Quan hệ:

- Một người dùng có nhiều sự kiện và nhiều ghi chú.
- Một sự kiện có nhiều nhắc nhở, nhiều tag và nhiều mục checklist.
- Một ghi chú có thể gắn với một sự kiện.
- Một người dùng có nhiều dòng log và một điểm năng suất.
- Một người dùng quan tâm nhiều tag, theo dõi nhiều người dùng, tạo nhiều sự kiện; sự kiện gắn với nhiều tag.

Mô hình vật lý cho từng CSDL nằm trong `docs/01-thiet-ke-thuc-te.md`.

## 3.6. Mẫu truy cập dữ liệu (Access Pattern)

Độ trễ mục tiêu dưới đây là mức thiết kế để Chương 7 kiểm chứng. Đây là quyết định của tài liệu SRS, không phải số đo.

| Mã | Mẫu truy cập | Đọc/Ghi | Tham số | Tần suất | Độ trễ mục tiêu | Nhất quán | Mục đích nghiệp vụ |
|---|---|---|---|---|---|---|---|
| AP-01 | Đọc danh sách sự kiện qua cache | Đọc | `userId`, `sort` | Mỗi lần mở tab Lịch trình | p95 ≤ 100 ms khi cache trúng | Cache có thể cũ 120 giây | Hiển thị lịch nhanh |
| AP-02 | Lọc/tìm sự kiện theo thời gian, trạng thái, tag, full-text | Đọc | `userId`, `from`, `to`, `status`, `tag`, `q`, `sort` | Khi người dùng lọc hoặc tìm | p95 ≤ 500 ms | Mongo một nút | Tìm đúng sự kiện |
| AP-03 | Đếm sự kiện theo trạng thái và ưu tiên | Đọc | `userId` | Khi gọi API thống kê | p95 ≤ 500 ms | Mongo một nút | Thống kê tiến độ |
| AP-04 | Đọc một sự kiện theo id | Đọc | `userId`, `eventId` | Khi mở chi tiết | p95 ≤ 200 ms | Mongo một nút | Xem chi tiết |
| AP-05 | Tạo sự kiện, nhắc nhở và tag | Ghi | `userId`, body sự kiện | Khi bấm Thêm sự kiện | p95 ≤ 800 ms | Mongo ghi trước; Redis, Neo4j, Cassandra ghi sau | Lưu lịch mới |
| AP-06 | Sửa sự kiện, thay nhắc nhở và tag | Ghi | `userId`, `eventId`, body | Khi gọi PUT | p95 ≤ 800 ms | Như AP-05 | Cập nhật lịch |
| AP-07 | Hoàn thành sự kiện và cộng điểm | Ghi | `userId`, `eventId` | Khi bấm Hoàn thành | p95 ≤ 500 ms | Mongo cập nhật trước, Redis sau | Ghi nhận tiến độ |
| AP-08 | Xoá sự kiện, huỷ nhắc và xoá node | Ghi | `userId`, `eventId` | Khi bấm Xoá | p95 ≤ 800 ms | Như AP-05 | Xoá lịch |
| AP-09 | Danh sách và lọc ghi chú | Đọc | `userId`, `tag`, `eventId`, `q` | Mỗi lần mở tab Ghi chú | p95 ≤ 500 ms | Mongo một nút | Xem ghi chú |
| AP-10 | Tạo ghi chú | Ghi | `userId`, body ghi chú | Khi lưu ghi chú | p95 ≤ 500 ms | Mongo ghi trước, log sau | Lưu ghi chú |
| AP-11 | Sửa hoặc xoá ghi chú | Ghi | `userId`, `noteId`, body | Khi gọi PUT/DELETE | p95 ≤ 500 ms | Mongo một nút | Sửa hoặc xoá ghi chú |
| AP-12 | Đăng ký tài khoản | Ghi | `username`, `email`, `password`, `fullName` | Khi đăng ký | p95 ≤ 800 ms | Mongo unique index | Tạo tài khoản |
| AP-13 | Đăng nhập và tạo phiên | Đọc/Ghi | `username` hoặc `email`, `password` | Mỗi lần đăng nhập | p95 ≤ 500 ms | Mongo đọc; Redis ghi phiên | Xác thực người dùng |
| AP-14 | Sinh và kiểm tra OTP | Đọc/Ghi | `email`, `code` | Khi dùng OTP | p95 ≤ 100 ms | Redis một nút | Xác thực phụ |
| AP-15 | Lịch sử hoạt động theo tháng | Đọc | `userId`, `month`, `limit` | Mỗi lần mở tab Lịch sử | p95 ≤ 500 ms | Cassandra `LOCAL_QUORUM` | Xem lịch sử |
| AP-16 | Lịch sử theo loại hành động | Đọc | `userId`, `month`, `action`, `limit` | Khi lọc hành động | p95 ≤ 500 ms | Cassandra `LOCAL_QUORUM` | Tra cứu hành động |
| AP-17 | Đếm hoạt động theo ngày | Đọc | `userId`, `month` | Mỗi lần mở tab Lịch sử | p95 ≤ 500 ms | Cassandra `LOCAL_QUORUM` | Xem thống kê ngày |
| AP-18 | Đọc bảng xếp hạng và tên hiển thị | Đọc | `top`, `userId` | Mỗi lần mở tab Xếp hạng | p95 ≤ 300 ms | Redis một nút; tên từ Mongo/Neo4j | Xem thi đua |
| AP-19 | Gợi ý sự kiện theo sở thích | Đọc | `userId`, `limit` | Mỗi lần mở tab Gợi ý | p95 ≤ 500 ms | Neo4j một nút | Gợi ý sự kiện |
| AP-20 | Người dùng cùng sở thích | Đọc | `userId`, `limit` | Mỗi lần mở tab Gợi ý | p95 ≤ 500 ms | Neo4j một nút | Tìm người tương tự |
| AP-21 | Sự kiện chia sẻ tag | Đọc | `eventId`, `limit` | Khi gọi API | p95 ≤ 500 ms | Neo4j một nút | Gợi ý sự kiện liên quan |
| AP-22 | Đường kết nối ngắn nhất giữa hai người dùng | Đọc | `userA`, `userB` | Khi gọi API | p95 ≤ 500 ms | Neo4j một nút | Tìm quan hệ |
| AP-23 | Quét nhắc nhở đến hạn | Đọc/Ghi | `now` | Mỗi 60 giây | Hoàn tất một chu kỳ trong ≤ 60 giây | Redis lock; log best-effort | Gửi nhắc nhở |

## 3.7. Ma trận truy vết yêu cầu

### 3.7.1. Ma trận FR → AP → CSDL/cấu trúc

| FR | AP | CSDL và cấu trúc đáp ứng |
|---|---|---|
| FR-01 | AP-12 | MongoDB `users` với unique `username_1`, `email_1`; Neo4j `User`; Cassandra `activity_logs` |
| FR-02 | AP-13 | MongoDB `users`; Redis `session:{token}` TTL 86.400 giây; Cassandra `login_logs`; Neo4j `User` |
| FR-03 | AP-14 | Redis `otp:{email}` TTL 300 giây |
| FR-04 | AP-01, AP-02 | Redis `cache:events:{userId}` TTL 120 giây; MongoDB `events` với `userId_1_startAt_1`, `tags_1`, `title_text_description_text` |
| FR-05 | AP-04 | MongoDB `events` theo `_id` và `userId` |
| FR-06 | AP-05, AP-23 | MongoDB `events`; Redis `reminders:due`, `reminder:payload:{id}`; Neo4j `Event`, `Tag`, `CREATED`, `TAGGED_WITH`; Cassandra log |
| FR-07 | AP-06 | MongoDB `events`; Redis zset và payload; Neo4j `TAGGED_WITH`; Cassandra log |
| FR-08 | AP-07, AP-18 | MongoDB `events.status`; Redis `leaderboard:productivity`; Cassandra log |
| FR-09 | AP-08 | MongoDB `events`; Redis cache và zset; Neo4j `DETACH DELETE`; Cassandra log |
| FR-10 | AP-09, AP-10, AP-11 | MongoDB `notes` với `userId_1`, `eventId_1`, `tags_1`, text index; Cassandra log khi tạo |
| FR-11 | AP-03 | MongoDB `events` aggregate `$group` theo `status`, `priority` |
| FR-12 | AP-15, AP-16, AP-17 | Cassandra `activity_logs`, `activity_by_action`, `daily_activity_stats` |
| FR-13 | AP-18 | Redis `leaderboard:productivity`; MongoDB `users`; Neo4j `User` dự phòng |
| FR-14 | AP-19, AP-20, AP-21, AP-22 | Neo4j `INTERESTED_IN`, `TAGGED_WITH`, `CREATED`, `FOLLOWS`; `shortestPath` |
| FR-15 | AP-23 | Redis `reminders:due`, `reminder:payload:{id}`, `lock:job:reminder-job`; Cassandra `activity_logs` |

### 3.7.2. Ma trận truy vết FR → UC → AP → kiểm thử

| FR | UC | AP | Chương/bảng kiểm thử |
|---|---|---|---|
| FR-01 | UC-01 | AP-12 | Chương 7, mục 7.1, TC-01 |
| FR-02 | UC-02, UC-03 | AP-13 | Chương 7, mục 7.1, TC-02 |
| FR-03 | UC-15 | AP-14 | Chương 7, mục 7.1, TC-03 |
| FR-04 | UC-04 | AP-01, AP-02 | Chương 7, mục 7.1, TC-04; mục 7.2 cho NFR-01 |
| FR-05 | UC-04 | AP-04 | Chương 7, mục 7.1, TC-05 |
| FR-06 | UC-05 | AP-05, AP-23 | Chương 7, mục 7.1, TC-06; mục 7.2 cho NFR-02 |
| FR-07 | UC-06 | AP-06 | Chương 7, mục 7.1, TC-07 |
| FR-08 | UC-07 | AP-07, AP-18 | Chương 7, mục 7.1, TC-08 |
| FR-09 | UC-08 | AP-08 | Chương 7, mục 7.1, TC-09 |
| FR-10 | UC-09 | AP-09, AP-10, AP-11 | Chương 7, mục 7.1, TC-10 |
| FR-11 | UC-10 | AP-03 | Chương 7, mục 7.1, TC-11 |
| FR-12 | UC-11 | AP-15, AP-16, AP-17 | Chương 7, mục 7.1, TC-12 |
| FR-13 | UC-12 | AP-18 | Chương 7, mục 7.1, TC-13 |
| FR-14 | UC-13 | AP-19, AP-20, AP-21, AP-22 | Chương 7, mục 7.1, TC-14 |
| FR-15 | UC-14 | AP-23 | Chương 7, mục 7.1, TC-15; mục 7.3 cho nhắc nhở |

Mọi FR đều có ít nhất một AP và một mã kiểm thử. Không có ô trống.

### 3.7.3. Truy vết NFR → kiểm thử

| NFR | Chương/bảng kiểm thử |
|---|---|
| NFR-01, NFR-02, NFR-03 | Chương 7, mục 7.2 — bảng benchmark |
| NFR-04, NFR-05, NFR-09 | Chương 7, mục 7.3 — kiểm thử chịu lỗi và khôi phục |
| NFR-06, NFR-07, NFR-08, NFR-10 | Chương 7, mục 7.1 — bộ test chức năng và kiểm tra cấu hình |

## 3.8. Ràng buộc thiết kế

| Mã | Ràng buộc | Nội dung |
|---|---|---|
| DC-01 | Không dùng CSDL quan hệ | Toàn bộ dữ liệu nằm trong MongoDB, Redis, Cassandra, Neo4j. Không có bảng, khoá ngoại hoặc SQL. |
| DC-02 | Backend Java | Java 17, Spring Boot 3.3.5, Maven, package `vn.duy.nosqlschedule`. Tầng `config`, `domain`, `repository`, `service`, `web`, `security`. |
| DC-03 | Frontend React | Giữ nguyên thư mục `frontend`, gọi `/api` qua Vite proxy tới `http://localhost:3001`. Không đổi URL hoặc hình dạng JSON. |
| DC-04 | Phân vai bốn CSDL | MongoDB: người dùng, sự kiện, ghi chú. Redis: phiên, OTP, cache, nhắc nhở, điểm. Cassandra: log và thống kê. Neo4j: quan hệ và gợi ý. |
| DC-05 | Docker | Bốn CSDL chạy bằng `docker-compose.yml`, cổng cố định 27017, 6379, 9042, 7474/7687. Cassandra và Neo4j có cấu hình bảo mật theo compose. |
| DC-06 | Cổng và giao thức | Backend cổng 3001; API tiền tố `/api`; WebSocket `/ws`; JSON UTF-8. |
| DC-07 | Bảo mật cấu hình | Không commit mật khẩu thật. Dùng `.env.example`; đổi `JWT_SECRET` và `ADMIN_PASSWORD` khi nộp. |
| DC-08 | Một nút | Không cam kết replica set, Sentinel, cụm Cassandra hoặc Neo4j cluster. Cassandra dùng `SimpleStrategy`, hệ số sao chép 1. |
| DC-09 | TTL và consistency | Ba bảng log Cassandra có TTL 90 ngày. Câu lệnh Cassandra đặt `LOCAL_QUORUM`. |
| DC-10 | Không gửi thông báo ngoài | Nhắc nhở chỉ ghi log, WebSocket và Cassandra. Không tích hợp email, push hoặc SMS. |
