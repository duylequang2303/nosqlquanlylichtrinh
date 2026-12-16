# CHƯƠNG 7. KIỂM THỬ VÀ ĐÁNH GIÁ

Chương này trình bày 46 kịch bản kiểm thử chức năng, năm phép đo hiệu năng và đánh giá mức đáp ứng yêu cầu phi chức năng. Cuối chương là các hạn chế còn lại và dòng chờ link video demo.

## 7.1. Chiến lược và môi trường kiểm thử

Nhóm em kiểm thử tích hợp đầu cuối qua HTTP API thật bằng `curl` và Python `requests`. Sau mỗi lệnh, nhóm em đối chiếu dữ liệu trực tiếp trên `mongosh`, `redis-cli`, `cqlsh` và `cypher-shell`. Môi trường chạy trên một máy Linux với bốn container CSDL và backend ở cổng 3001, dữ liệu gốc gồm 5 người dùng, 8 sự kiện và 1 ghi chú.

Dữ liệu thử có tiền tố `TEST-` và `BENCH-` được xoá sau khi chạy; điểm Redis của `an` được đưa về 120. Mỗi phép đo hiệu năng lặp 20 mẫu và lấy p95 tại hạng 19. Để đo quét khi không dùng chỉ mục mà vẫn giữ chỉ mục, nhóm em dùng gợi ý `hint({ $natural: 1 })`.

## 7.2. Kiểm thử chức năng

Bộ kiểm thử có 46 kịch bản từ `TC-01` đến `TC-46`, phủ 15 yêu cầu chức năng, phân quyền, chịu lỗi và nhắc nhở tự động. Kết quả chi tiết ở Bảng 7.1. Nhóm em đạt 45/46 kịch bản; kịch bản không đạt là `TC-43` vì bộ lọc xác thực phụ thuộc Redis, nên khi dừng Redis thì yêu cầu chờ tới 60 giây rồi trả 401.

**Bảng 7.1. Kết quả 46 kịch bản kiểm thử chức năng**

| TC | Kịch bản và điều kiện | Mong đợi | Kết quả |
|---|---|---|---|
| TC-01 | Health khi backend đang chạy | 200, `status=ok` | Đạt, 200 |
| TC-02 | Đăng nhập `an` / `password123` | 200, có JWT | Đạt, 200 |
| TC-03 | Đăng nhập sai mật khẩu | 401 | Đạt, 401 |
| TC-04 | Hồ sơ `/me` với token `an` | 200, đúng `an` | Đạt, 200 |
| TC-05 | `/me` không có token | 401 | Đạt, 401 |
| TC-06 | Đăng ký thiếu trường | 400 | Đạt, 400 |
| TC-07 | Danh sách sự kiện không có token | 401 | Đạt, 401 |
| TC-08 | Danh sách sự kiện của `an` | 200, có nguồn dữ liệu | Đạt, `source=mongodb` |
| TC-09 | Lọc sự kiện `status=pending` | 200, chỉ việc chờ | Đạt, 3 bản ghi |
| TC-10 | Tìm kiếm `q=NoSQL` | 200, có kết quả khớp | Đạt, 200 |
| TC-11 | Chi tiết sự kiện có thật | 200, đúng tài liệu | Đạt, 200 |
| TC-12 | Chi tiết mã không tồn tại | 404 | Đạt, 404 |
| TC-13 | Mã sự kiện sai định dạng | 400 | Đạt, 400 |
| TC-14 | Tạo sự kiện thiếu tiêu đề | 400 | Đạt, 400 |
| TC-15 | Tạo sự kiện thiếu thời gian | 400 | Đạt, 400 |
| TC-16 | Tạo sự kiện mới `TEST-API-EVENT` | 201 | Đạt, 201 |
| TC-17 | Sửa tiêu đề và giờ sự kiện | 200 | Đạt, 200 |
| TC-18 | Hoàn thành sự kiện mức `high` lần 1 | 200, cộng 15 điểm | Đạt, điểm 120 lên 135 |
| TC-19 | Hoàn thành lại sự kiện đã `done` | 200, `alreadyDone` | Đạt, điểm giữ 135 |
| TC-20 | Xoá sự kiện thử | 200, `ok=true` | Đạt, 200 |
| TC-21 | Xoá lại sự kiện đã xoá | 404 | Đạt, 404 |
| TC-22 | Thống kê sự kiện của `an` | 200, có `byStatus` | Đạt, `pending=3` |
| TC-23 | Danh sách ghi chú của `an` | 200 | Đạt, có ghi chú mẫu |
| TC-24 | Tạo ghi chú `TEST-API-NOTE` | 201 | Đạt, 201 |
| TC-25 | Sửa ghi chú | 200 | Đạt, 200 |
| TC-26 | Xoá ghi chú thử | 200, `ok=true` | Đạt, 200 |
| TC-27 | Lịch sử hoạt động `limit=3` | 200, tối đa 3 dòng | Đạt, 3 dòng |
| TC-28 | Lọc lịch sử `action=login` | 200, chỉ hành động `login` | Đạt, 200 |
| TC-29 | Thống kê hoạt động theo ngày | 200, có ngày và số đếm | Đạt, 3 ngày |
| TC-30 | Bảng xếp hạng công khai | 200, điểm giảm dần | Đạt, `chi` 140, `an` 120 |
| TC-31 | Điểm cá nhân của `an` | 200, 120 điểm | Đạt, 120 |
| TC-32 | Gợi ý sự kiện `limit=3` | 200, có điểm khớp | Đạt, 3 kết quả |
| TC-33 | Người dùng tương tự `limit=3` | 200 | Đạt, 3 kết quả |
| TC-34 | Sự kiện liên quan `limit=3` | 200 | Đạt, 3 kết quả |
| TC-35 | Thêm sở thích `hoc-tap` | 200, `ok=true` | Đạt, 200 |
| TC-36 | Theo dõi người dùng `chi` | 200, `ok=true` | Đạt, 200 |
| TC-37 | Đường kết nối tới `chi` | 200, có chuỗi và số bước | Đạt, `an` tới `chi`, 1 bước |
| TC-38 | Yêu cầu OTP cho `an@example.com` | 200, có mã | Đạt, 200 |
| TC-39 | Xác minh OTP sai | 400 | Đạt, 400 |
| TC-40 | Người dùng thường gọi API quản trị | 403 | Đạt, 403 |
| TC-41 | Token hết hạn | 401 | Đạt, 401 |
| TC-42 | Đăng xuất | 200, `ok=true` | Đạt, 200 |
| TC-43 | Dừng Redis rồi đọc sự kiện | 200, đọc MongoDB | Không đạt, chờ 60 giây rồi trả 401 |
| TC-44 | Health sau khi bật lại Redis | 200 | Đạt, 200 |
| TC-45 | Đăng ký tài khoản mới | 201, role `USER`, BCrypt | Đạt, 201 |
| TC-46 | Nhắc nhở tự động sau 1 phút | Có log `reminder_sent` | Đạt, log sau khoảng 65 giây |

## 7.3. Benchmark hiệu năng

Năm phép đo A đến E so sánh các lựa chọn lưu trữ, mỗi cấu hình lặp 20 lần. Phép B nạp tạm 3.000 bản ghi vào `events` rồi dọn sạch. Bảng `activity_logs` có 148 dòng tại thời điểm đo. Kết quả trung bình và p95 ở Bảng 7.2.

**Bảng 7.2. Kết quả năm phép đo hiệu năng (20 mẫu mỗi cấu hình)**

| Phép đo | Cấu hình thực thi | Trung bình | p95 |
|---|---|---|---|
| A. Đọc danh sách sự kiện | MongoDB khi cache trống | 11,49 ms | 13,58 ms |
| A. Đọc danh sách sự kiện | Redis khi trúng cache | 6,68 ms | 8,71 ms |
| B. Lọc 3.000 bản ghi | Có chỉ mục `userId_1_startAt_1` | 0,40 ms | 1,00 ms |
| B. Lọc 3.000 bản ghi | Không dùng chỉ mục, quét toàn bộ | 2,20 ms | 3,00 ms |
| C. Gợi ý sự kiện | Neo4j duyệt hai bước | 6,56 ms | 8,62 ms |
| C. Gợi ý sự kiện | MongoDB dùng `$lookup` | 2,40 ms | 3,74 ms |
| D. Ghi sự kiện mới | Qua API, đồng bộ bốn CSDL | 62,88 ms | 100,20 ms |
| D. Ghi sự kiện mới | Chỉ ghi trực tiếp MongoDB | 0,48 ms | 0,91 ms |
| E. Đọc 50 dòng Cassandra | Theo partition key | 2,80 ms | 4,20 ms |
| E. Đọc 50 dòng Cassandra | Quét toàn bảng 148 dòng | 3,22 ms | 4,86 ms |

Cache Redis giảm độ trễ đọc trung bình từ 11,49 ms xuống 6,68 ms, tức 41,9%. Chỉ mục ghép giảm số tài liệu đọc từ 3.008 xuống 125 và giảm độ trễ từ 2,20 ms xuống 0,40 ms. Với đồ thị nhỏ 19 nút và 28 cạnh, Neo4j mất 6,56 ms, chậm hơn `$lookup` 2,40 ms do chi phí giao thức và dữ liệu chưa đủ lớn. Ghi qua bốn CSDL mất 62,88 ms, gấp khoảng 131 lần ghi thuần MongoDB 0,48 ms. Đọc Cassandra theo phân vùng nhanh hơn quét bảng khoảng 13% ở quy mô 148 dòng.

## 7.4. Đối chiếu yêu cầu phi chức năng

Bảng 7.3 đối chiếu kết quả đo với 10 chỉ tiêu ở Bảng 3.2. Các chỉ tiêu về nhất quán, bảo mật, vòng đời log và khởi động đạt. Các chỉ tiêu cần tải đồng thời ở quy mô lớn chưa được đo đủ.

**Bảng 7.3. Kết quả đối chiếu 10 yêu cầu phi chức năng**

| Mã NFR | Kết quả đo | Đánh giá |
|---|---|---|
| NFR-01 | p95 13,58 ms khi đọc MongoDB và 8,71 ms khi trúng cache, 20 mẫu tuần tự | Đạt độ trễ trên tập mẫu; chưa đo tải 50 yêu cầu/giây |
| NFR-02 | p95 100,20 ms cho 20 lần ghi, không lỗi | Đạt độ trễ trên tập mẫu; chưa đo tải 20 yêu cầu/giây |
| NFR-03 | Chưa chạy 50 phiên đồng thời trong 10 phút | Chưa kiểm chứng |
| NFR-04 | Các lần gọi health đều trả 200 | Chưa đo liên tục 60 phút |
| NFR-05 | Chưa dừng Cassandra và Neo4j; khi dừng Redis thì trả 401 sau 60 giây | Chưa đủ; phụ thuộc Redis ở tầng xác thực |
| NFR-06 | Đọc sau ghi thấy ngay; log Cassandra trong 0,035 giây; TTL cache 120 giây | Đạt |
| NFR-07 | Thiếu token trả 401, người dùng thường gọi quản trị trả 403, mật khẩu băm BCrypt, JWT hạn 86.400 giây | Đạt |
| NFR-08 | Ba bảng log có TTL 7.776.000 giây | Đạt |
| NFR-09 | Sao lưu và khôi phục đúng số bản ghi trên dữ liệu mẫu | Đạt trên tập mẫu; chưa thử tới 100 MB |
| NFR-10 | Khởi động khoảng 11 giây khi bốn container đã sẵn sàng | Đạt |

## 7.5. Hạn chế còn lại

Quá trình kiểm thử ghi nhận bốn điểm cần xử lý thêm, tóm tắt ở Bảng 7.4. Hai điểm đầu ảnh hưởng tới độ ổn định khi một CSDL phụ ngừng hoạt động.

**Bảng 7.4. Các hạn chế còn lại và hướng xử lý**

| Mã | Vấn đề | Hướng xử lý | Trạng thái |
|---|---|---|---|
| L-01 | Dừng Redis làm yêu cầu chờ 60 giây rồi trả 401 | Đặt timeout ngắn và trả 503 khi không đọc được phiên | Chưa sửa |
| L-02 | WebSocket phát tới mọi phiên đang mở | Ánh xạ phiên theo `userId` | Chưa sửa |
| L-03 | Redis lỗi sau khi MongoDB đã đổi trạng thái thì điểm chưa được cộng | Thêm cơ chế ghi bù điểm | Chưa sửa |
| L-04 | Xoá sự kiện để lại nút `Tag` không còn cạnh | Dọn tag mồ côi định kỳ | Đã dọn thủ công |

## 7.6. Tổng kết chương 7

Nhóm em đạt 45/46 kịch bản chức năng; kịch bản không đạt cho thấy tầng xác thực phụ thuộc cứng vào Redis. Năm phép đo cho thấy cache, chỉ mục ghép và phân vùng Cassandra đều có tác dụng rõ rệt, còn ghi bốn CSDL tốn thêm khoảng 62 ms mỗi lần. Các chỉ tiêu tải đồng thời ở quy mô lớn cần được đo bổ sung.

Video demo: ................................................................
