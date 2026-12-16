# BẢNG PHÂN CÔNG VÀ MINH CHỨNG ĐÓNG GÓP

**Đồ án:** Ứng dụng Quản lý Lịch trình Cá nhân & Nhắc nhở  
**Học phần:** Dữ liệu NoSQL  
**Nhóm:** 2 thành viên — Lê Quang Duy (2001230123), Đặng Nguyễn Minh Đăng (2001230175)  
**Lớp:** 14DHTH06 — Khóa 2023–2027

Cột **Tỷ lệ đóng góp** ghi theo thứ tự **Duy / Đăng**. Mỗi dòng cộng lại đúng 100%.

| STT | Hạng mục công việc | Người thực hiện | Sản phẩm minh chứng | Tỷ lệ đóng góp (%) | Ghi chú |
|---|---|---|---|---|---|
| 1 | Khảo sát, phân tích và thiết kế | Lê Quang Duy; Đặng Nguyễn Minh Đăng | Đặc tả SRS, thiết kế SDS và bản vẽ kiến trúc | 50 / 50 | Cùng chốt phạm vi, 15 yêu cầu chức năng, 23 mẫu truy cập và mô hình 4 CSDL. |
| 2 | Backend: xác thực, sự kiện, ghi chú, xếp hạng | Lê Quang Duy (chính); Đặng Nguyễn Minh Đăng | Mã nguồn Java/Spring Boot cho bốn nhóm chức năng | 60 / 40 | Duy viết chính; Đăng rà soát, sửa lỗi tích hợp và kiểm thử API. |
| 3 | Backend: Cassandra, Neo4j, nhắc nhở | Đặng Nguyễn Minh Đăng (chính); Lê Quang Duy | Mã nguồn Java cho log, đồ thị, cron và WebSocket | 40 / 60 | Đăng viết chính; Duy kiểm thử API và đối chiếu dữ liệu. |
| 4 | Frontend React: 5 trang | Đặng Nguyễn Minh Đăng (chính); Lê Quang Duy | Mã nguồn React và lớp gọi API | 40 / 60 | Đăng dựng giao diện; Duy nối API, sửa lỗi hiển thị và kiểm thử luồng. |
| 5 | Thiết lập 4 CSDL, dữ liệu mẫu | Lê Quang Duy; Đặng Nguyễn Minh Đăng | Mã khởi tạo chỉ mục, TTL, lược đồ và dữ liệu mẫu | 50 / 50 | Duy phụ trách MongoDB, Redis; Đăng phụ trách Cassandra, Neo4j; cùng chạy lại và đối chiếu. |
| 6 | 20 truy vấn và import/export | Lê Quang Duy; Đặng Nguyễn Minh Đăng | Kết quả 10 truy vấn cơ bản, 10 truy vấn nâng cao và nhật ký backup | 50 / 50 | Mỗi người 5 câu cơ bản và 5 câu nâng cao; cùng kiểm tra kết quả trên GUI. |
| 7 | Kiểm thử API và benchmark | Lê Quang Duy (chính); Đặng Nguyễn Minh Đăng | Bộ 46 test case và kết quả 5 phép đo | 60 / 40 | Duy chạy 46 test case API và phép A, B; Đăng chạy phép C, D, E và đối chiếu Cassandra, Neo4j. |
| 8 | Viết và tổng hợp báo cáo | Lê Quang Duy (chính); Đặng Nguyễn Minh Đăng | Báo cáo Word cuối và các tệp nội dung nguồn | 60 / 40 | Duy tổng hợp Chương 1–7; Đăng viết Chương 8–9 và phụ lục, rà soát số liệu và định dạng HUIT. |
| 9 | Chụp 16 ảnh minh chứng | Lê Quang Duy; Đặng Nguyễn Minh Đăng | 16 ảnh chụp công cụ và giao diện kèm danh mục ảnh | 50 / 50 | Duy chụp 5 ảnh công cụ; Đăng chụp 5 ảnh còn lại và 6 ảnh giao diện; cùng kiểm tra từng ảnh. |
| 10 | Quay video demo | Lê Quang Duy; Đặng Nguyễn Minh Đăng | Kịch bản video và bản quay demo | 50 / 50 | Duy quay phần backend và 4 công cụ; Đăng quay phần giao diện; cùng dựng và kiểm tra. |
|  | **Tổng cộng** | Lê Quang Duy; Đặng Nguyễn Minh Đăng | Toàn bộ sản phẩm trong bảng | **55 / 45** | Tổng theo khối lượng công việc, khớp bảng phân công của nhóm; không phải trung bình cộng của 10 dòng. |

## Tự đánh giá mức độ hoàn thành

Nhóm đối chiếu kết quả thực tế với yêu cầu đề bài. Căn cứ gồm bảng truy vết FR → AP → kiểm thử ở Chương 3, kết quả Chương 7 và 16 ảnh minh chứng. Cả 15 yêu cầu chức năng đều có test case. Chương 7 chạy 46 test case API, đạt 45 và không đạt 1 (TC-43, dừng Redis). Chương 7 cũng chạy 5 phép benchmark, mỗi phép 20 mẫu.

Mức hoàn thành: nhóm đạt phần cốt lõi của đề bài. Hệ thống dùng đúng 4 CSDL NoSQL, mỗi CSDL đúng vai trò; có CRUD sự kiện và ghi chú, xác thực JWT kèm phiên Redis, cache, log Cassandra, gợi ý Neo4j, cron nhắc nhở, báo cáo 9 chương và bộ ảnh minh chứng.

Phần chưa đạt đầy đủ: NFR-03, NFR-04, NFR-05, NFR-09 và NFR-10 chưa đo đủ; TC-43 không đạt khi Redis dừng; giao diện chưa có màn hình lịch tháng và màn hình thống kê sự kiện; chưa có test tự động. Nhóm tự đánh giá khoảng 85–90% yêu cầu đề bài. Phần còn lại cần thêm thời gian cho kiểm thử tải và bổ sung màn hình.

Video demo: ....
