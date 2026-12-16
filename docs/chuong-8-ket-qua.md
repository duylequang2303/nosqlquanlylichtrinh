# CHƯƠNG 8. KẾT QUẢ ĐẠT ĐƯỢC VÀ TỔNG KẾT HOẠT ĐỘNG NHÓM

Chương này đối chiếu kết quả với năm mục tiêu ở Chương 1, nêu hạn chế còn lại, hướng phát triển và tổng kết hoạt động nhóm.

## 8.1. Kết quả so với mục tiêu

Ứng dụng đã chạy trên dữ liệu thật với bốn CSDL. Bảng 8.1 đối chiếu từng mục tiêu với kết quả đo được ở Chương 5 và Chương 7.

**Bảng 8.1. Đối chiếu kết quả với mục tiêu đồ án**

| Mục tiêu | Kết quả đạt được | Số liệu đối chiếu |
|---|---|---|
| M1: ứng dụng trên bốn CSDL | Có đủ bốn nhóm chức năng, 33 endpoint và 16 ca sử dụng | 33 endpoint, 5 trang giao diện, 6 hình giao diện |
| M2: thiết kế theo mẫu truy cập | Lược đồ bám 23 AP, có chỉ mục, TTL và ràng buộc đồ thị | 15 chỉ mục MongoDB, 4 bảng Cassandra, 3 ràng buộc Neo4j |
| M3: kiểm chứng chức năng và hiệu năng | Đạt phần lớn kịch bản, hoàn thành 5 phép đo | 45/46 kịch bản đạt; 100 mẫu đo cho 5 cấu hình |
| M4: nhập, xuất, sao lưu, khôi phục | Chạy trọn vòng cho cả bốn CSDL | MongoDB 8 lên 10, xuống 8, về 10; Redis 15 khoá; Cassandra 22 dòng; Neo4j 19 nút, 28 cạnh |
| M5: hoàn thiện tài liệu | Báo cáo đủ 9 chương, tài liệu tham khảo IEEE và hai phụ lục | 9 chương, 10 tài liệu tham khảo, 2 phụ lục, 16 ảnh minh chứng |

## 8.2. Hạn chế còn lại

Kịch bản `TC-43` không đạt: khi dừng Redis, yêu cầu đọc sự kiện chờ 60 giây rồi trả 401 thay vì đọc MongoDB. Nguyên nhân là bộ lọc xác thực kiểm tra phiên Redis trên mọi yêu cầu. WebSocket hiện phát thông điệp tới mọi phiên đang mở, chưa lọc theo người dùng. Khi Redis lỗi ngay sau khi MongoDB đổi trạng thái sự kiện, điểm có thể chưa được cộng.

Giao diện hiển thị lịch dưới dạng danh sách thẻ, chưa có lưới lịch tháng hoặc tuần. Chức năng gợi ý bằng AI cần biến `AI_API_KEY` nên chưa hoạt động trong cấu hình hiện tại. Các chỉ tiêu tải đồng thời ở quy mô lớn như NFR-01 đến NFR-05 chưa được đo đủ.

## 8.3. Hướng phát triển

Nhóm em sẽ đặt timeout ngắn cho Redis và trả 503 khi không đọc được phiên, thay vì giữ yêu cầu chờ 60 giây. WebSocket sẽ ánh xạ phiên theo `userId` để chỉ gửi đúng người nhận. Phần ghi điểm sẽ có cơ chế ghi bù khi Redis lỗi sau khi MongoDB đã cập nhật.

Về giao diện, nhóm em sẽ bổ sung lưới lịch tuần và tháng dùng API danh sách sự kiện hiện có. Khi cấu hình khoá AI, chức năng gợi ý theo nội dung sẽ được bật cùng với gợi ý theo đồ thị. Bộ kiểm thử sẽ mở rộng thêm kiểm thử đơn vị và kiểm thử tải trên dữ liệu lớn.

## 8.4. Tổng kết hoạt động nhóm

Hai thành viên chia việc theo CSDL và theo tầng chức năng. Mỗi tuần nhóm em ghép mã nguồn và chạy lại các kịch bản chính để phát hiện lỗi sớm. Khi một bên sửa lược đồ, bên còn lại cập nhật truy vấn và đối chiếu dữ liệu trước khi chốt. Tỷ lệ đóng góp theo khối lượng công việc ở Bảng 8.2.

**Bảng 8.2. Tỷ lệ đóng góp của các thành viên**

| Thành viên | Vai trò chính | Nội dung phụ trách | Tỷ lệ |
|---|---|---|---|
| Lê Quang Duy | Nhóm trưởng | Backend xác thực, sự kiện, ghi chú, xếp hạng; MongoDB; Redis; tổng hợp báo cáo | 55% |
| Đặng Nguyễn Minh Đăng | Thành viên | Backend log Cassandra, đồ thị Neo4j, cron nhắc nhở; giao diện React; Cassandra; Neo4j; ảnh và video | 45% |

Qua đồ án, nhóm em rút ra ba bài học. Thiết kế lược đồ NoSQL phải bắt đầu từ mẫu truy cập và kết quả đo, không chép theo thói quen chuẩn hoá. Mỗi CSDL chỉ nên giữ loại dữ liệu đúng vai trò để tránh đồng bộ thừa. Kiểm thử bằng dữ liệu thật và ghi lại số đo giúp phát hiện lỗi sớm hơn đọc lại mã nguồn.

## 8.5. Tổng kết chương 8

Nhóm em đạt cả năm mục tiêu đặt ra, trong đó 45/46 kịch bản chức năng đạt và bốn CSDL chạy đúng vai trò. Các hạn chế tập trung ở phụ thuộc Redis, lọc WebSocket và giao diện lịch. Tỷ lệ đóng góp 55% cho Lê Quang Duy và 45% cho Đặng Nguyễn Minh Đăng khớp khối lượng công việc đã ghi.
