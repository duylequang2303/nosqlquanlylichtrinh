# CHƯƠNG 6. KẾT NỐI ỨNG DỤNG VÀ DEMO HỆ THỐNG

Chương này trình bày cách backend Spring Boot, giao diện React và bốn CSDL vận hành cùng nhau. Nội dung gồm kiểm tra khởi động, cấu hình kết nối, bốn nhóm chức năng, danh mục API và ảnh giao diện.

## 6.1. Triển khai và kiểm tra khởi động

Bốn CSDL chạy trong container Docker. Backend Spring Boot lắng nghe cổng 3001 và giao diện React chạy bằng Vite ở cổng 5173, proxy `/api` chuyển về cổng 3001. Nhóm em đóng gói backend bằng Maven, chạy tệp JAR, rồi kiểm tra qua Vite. Kết quả ở Bảng 6.1.

**Bảng 6.1. Kết quả khởi động và kiểm tra tích hợp**

| Bước kiểm tra | Kết quả |
|---|---|
| Đóng gói bằng Maven | Thành công, không lỗi biên dịch |
| Khởi động Spring Boot | Ứng dụng chạy tại cổng 3001 sau khoảng 11 giây |
| Kết nối bốn CSDL lúc khởi động | MongoDB, Redis, Cassandra và Neo4j đều ở trạng thái sẵn sàng |
| Gọi `GET /api/health` trực tiếp và qua Vite | HTTP 200, `status` là `ok` |
| Mở trang chủ qua Vite | HTTP 200, tiêu đề “Quản lý lịch trình & nhắc nhở” |
| Đăng nhập `an` qua proxy | HTTP 200, nhận token JWT hợp lệ |

## 6.2. Cấu hình kết nối bốn CSDL

MongoDB dùng Spring Data với `auto-index-creation` tắt để chỉ dùng danh sách chỉ mục cố định; lỗi truy vấn được bộ xử lý ngoại lệ chung trả về JSON kèm thông báo. Redis dùng driver Lettuce, TTL đặt theo từng thao tác ghi; lỗi Redis ở tầng cache hoặc nhắc nhở được bỏ qua, còn bộ lọc xác thực trả 401 khi không đọc được phiên.

Cassandra dùng driver DataStax với `schema-action` tắt và mức nhất quán `LOCAL_QUORUM` đặt trên từng câu lệnh. Lỗi khi ghi log Cassandra được ghi cảnh báo để không làm hỏng thao tác chính. Neo4j kết nối qua Bolt cổng 7687 và tạo ba ràng buộc duy nhất lúc khởi động; lỗi đồng bộ đồ thị cũng được bỏ qua sau khi ghi cảnh báo.

## 6.3. Bốn nhóm chức năng chính

Nhóm đăng nhập và phân quyền dùng sáu API `/api/auth/**` trên trang `Login.jsx`. Mật khẩu lưu dạng băm BCrypt trong MongoDB, phiên và OTP lưu trong Redis, nút `User` đồng bộ sang Neo4j và log xác thực ghi vào Cassandra. Khi thử với tài khoản `an`, đăng nhập trả 200 kèm token; gọi API không có token trả 401; tài khoản thường gọi API quản trị trả 403.

Nhóm quản lý sự kiện và ghi chú dùng bảy API sự kiện và bốn API ghi chú trên tab Lịch trình và tab Ghi chú. Giao diện có tạo, xem danh sách, hoàn thành và xoá sự kiện, cùng tạo và xem ghi chú. Lệnh hoàn thành dùng cập nhật nguyên tử nên mỗi sự kiện chỉ được cộng điểm một lần. Ghi chú ghim được sắp lên đầu danh sách.

Nhóm xem lịch và nhắc việc kết hợp MongoDB, cache Redis và log Cassandra. Danh sách sự kiện trả về nguồn `mongodb` ở lần đọc đầu và `redis-cache` ở lần sau, với TTL 120 giây. Bộ lập lịch chạy mỗi 60 giây, lấy nhắc đến hạn từ Redis, ghi log `reminder_sent` và phát thông điệp `reminder_due` qua WebSocket `/ws`.

Nhóm gợi ý, tìm kiếm và xếp hạng dùng tab Gợi ý và tab Lịch sử. Với tài khoản `an`, `suggest-events` trả 3 gợi ý theo nhãn `hoc-tap`, `similar-users` trả `chi` và `binh`, tìm kiếm `q=NoSQL` trả các sự kiện khớp. Bảng xếp hạng trả `chi` 140 điểm, `an` 120 điểm và `binh` 95 điểm.

## 6.4. Danh mục API

Backend Java cung cấp 33 endpoint gồm endpoint kiểm tra sức khoẻ, gom theo nhóm ở Bảng 6.2. Tất cả dùng tiền tố `/api`; nhóm quản trị yêu cầu vai trò `ADMIN`.

**Bảng 6.2. Danh mục 33 endpoint của backend**

| Nhóm | Endpoint | Quyền | CSDL tham gia |
|---|---|---|---|
| Health | `GET /api/health` | Công khai | Không |
| Auth | `POST /api/auth/register`, `login`, `logout`; `GET /api/auth/me`; `POST /api/auth/otp/request`, `otp/verify` | Công khai hoặc đã đăng nhập | Mongo, Redis, Neo4j, Cassandra |
| Events đọc | `GET /api/events`, `GET /api/events/stats`, `GET /api/events/{id}` | Đã đăng nhập | Redis, Mongo |
| Events ghi | `POST /api/events`; `PUT /api/events/{id}`; `PATCH /api/events/{id}/complete`; `DELETE /api/events/{id}` | Đã đăng nhập | Mongo, Redis, Neo4j, Cassandra |
| Notes | `GET /api/notes`; `POST /api/notes`; `PUT /api/notes/{id}`; `DELETE /api/notes/{id}` | Đã đăng nhập | Mongo, Cassandra |
| Graph | `GET /api/graph/suggest-events`, `similar-users`, `related-events/{eventId}`, `connection/{userId}`; `POST /api/graph/interest`, `follow/{userId}` | Đã đăng nhập | Neo4j |
| Logs | `GET /api/logs/history`, `history/{action}`, `daily-stats` | Đã đăng nhập | Cassandra |
| Leaderboard | `GET /api/leaderboard`, `GET /api/leaderboard/me` | Công khai hoặc đã đăng nhập | Redis, Mongo, Neo4j |
| Admin | `POST /api/admin/{backup,restore,export,import}/{database}` | `ADMIN` | Cả bốn CSDL |

## 6.5. Giao diện và dữ liệu minh họa

Sáu hình dưới đây ghi lại các màn hình chính của ứng dụng đang chạy và dữ liệu sự kiện trong MongoDB. Trang đăng nhập dùng tài khoản mẫu `an`, mật khẩu `password123`.

![Hình 6.1. Màn hình đăng nhập của ứng dụng.](anh/hinh-6-1.png)

*Hình 6.1. Màn hình đăng nhập của ứng dụng.*

![Hình 6.2. Dữ liệu sự kiện trong collection events trên Mongo Express.](anh/hinh-6-2.png)

*Hình 6.2. Dữ liệu sự kiện trong collection events trên Mongo Express.*

![Hình 6.3. Tab Lịch trình với form thêm sự kiện và danh sách sự kiện của an.](anh/hinh-6-3.png)

*Hình 6.3. Tab Lịch trình với form thêm sự kiện và danh sách sự kiện của an.*

![Hình 6.4. Tab Ghi chú với ghi chú đã ghim và nhãn hoc-tap.](anh/hinh-6-4.png)

*Hình 6.4. Tab Ghi chú với ghi chú đã ghim và nhãn hoc-tap.*

![Hình 6.5. Tab Gợi ý với sự kiện theo sở thích và người dùng cùng quan tâm.](anh/hinh-6-5.png)

*Hình 6.5. Tab Gợi ý với sự kiện theo sở thích và người dùng cùng quan tâm.*

![Hình 6.6. Tab Lịch sử với hoạt động gần nhất và thống kê theo ngày từ Cassandra.](anh/hinh-6-6.png)

*Hình 6.6. Tab Lịch sử với hoạt động gần nhất và thống kê theo ngày từ Cassandra.*

## 6.6. Hạn chế hiện tại

Hệ thống không dùng giao dịch phân tán hai pha giữa bốn CSDL. Cách ghi tuần tự MongoDB trước rồi mới cập nhật Redis, Neo4j và Cassandra có đánh đổi: nếu Redis lỗi ngay sau khi MongoDB đã chuyển sự kiện sang `done`, điểm có thể chưa được cộng. WebSocket hiện phát thông điệp tới mọi phiên đang mở, chưa lọc theo người dùng. Giao diện hiển thị lịch dưới dạng danh sách thẻ, chưa có lưới lịch tuần hoặc tháng.

## 6.7. Tổng kết chương 6

Chương này cho thấy ứng dụng React gọi 33 endpoint của backend Spring Boot và ghi đọc đúng bốn CSDL theo thiết kế. Bốn nhóm chức năng đã chạy trên dữ liệu mẫu với tài khoản `an`. Phần còn thiếu nằm ở giao dịch phân tán, lọc WebSocket theo người dùng và lưới lịch tuần, tháng.
