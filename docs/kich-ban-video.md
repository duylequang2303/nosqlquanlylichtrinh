# KỊCH BẢN VIDEO DEMO ĐỒ ÁN

**Đồ án:** Ứng dụng Quản lý Lịch trình Cá nhân & Nhắc nhở  
**Nhóm:** Lê Quang Duy (2001230123), Đặng Nguyễn Minh Đăng (2001230175) — Lớp 14DHTH06  
**Tổng thời lượng:** 6 phút 40 giây (00:00–06:40)  
**Định dạng:** quay màn hình 1920×1080, thu tiếng nói trực tiếp, không chèn nhạc nền.

**Người nói chính:** Lê Quang Duy. Nếu Đặng Nguyễn Minh Đăng nói, đổi câu mở đầu cho đúng tên người nói.  
**Tài khoản dùng trong video:** `an` / `password123` (tài khoản demo có sẵn trong MongoDB).  
**Dữ liệu dùng trong video:** sự kiện mẫu của `an`, ghi chú “Ý tưởng đồ án”, tag `hoc-tap`. Khi tạo mới, đặt tiêu đề `VIDEO-DEMO` và xoá sau khi quay để không làm lệch số liệu báo cáo.

## Câu mở đầu (đọc nguyên văn)

> Em chào thầy cô. Em là Lê Quang Duy, cùng bạn Đặng Nguyễn Minh Đăng làm đồ án Quản lý lịch trình cá nhân bằng bốn CSDL NoSQL: MongoDB, Redis, Cassandra và Neo4j. Video này demo các chức năng chính và cách bốn CSDL phối hợp.

## Kịch bản chi tiết

| Thời lượng | Cảnh quay (mở gì, bấm gì) | Lời thoại tiếng Việt | Ghi chú kỹ thuật |
|---|---|---|---|
| 00:00–00:25 | Mở slide bìa hoặc màn hình đăng nhập của ứng dụng. | “Em chào thầy cô. Em là Lê Quang Duy, cùng bạn Đặng Nguyễn Minh Đăng làm đồ án Quản lý lịch trình cá nhân bằng bốn CSDL NoSQL: MongoDB, Redis, Cassandra và Neo4j. Video này demo các chức năng chính và cách bốn CSDL phối hợp.” | Không mở terminal, không để lộ `.env`, token hay mật khẩu trong khung hình. |
| 00:25–00:55 | Mở sơ đồ kiến trúc trong báo cáo hoặc slide. Chỉ lần lượt vào 4 khối CSDL. | “MongoDB giữ người dùng, sự kiện và ghi chú. Redis giữ phiên đăng nhập, cache, hàng đợi nhắc và bảng điểm. Cassandra ghi log hoạt động. Neo4j giữ quan hệ và gợi ý. Frontend React gọi API qua cổng 3001.” | Dùng sơ đồ kiến trúc 6.1 trong báo cáo hoặc slide. |
| 00:55–01:20 | Mở `http://127.0.0.1:5173`. Nhập `an` / `password123`, bấm Đăng nhập. | “Em đăng nhập bằng tài khoản demo an. Sau khi đăng nhập, backend kiểm tra mật khẩu, tạo JWT và lưu phiên trong Redis. Phiên này là lớp kiểm tra thứ hai, nên đăng xuất là token bị chặn ngay.” | Ảnh tham chiếu: Hình 6.1. |
| 01:20–02:30 | Tab Lịch trình. Bấm vào form, nhập tiêu đề `VIDEO-DEMO`, chọn thời gian, nhãn `hoc-tap, cong-viec`, nhắc trước `30` phút. Bấm “Thêm sự kiện”. Chỉ vào thẻ mới và nhãn nguồn `mongodb`, sau đó tải lại để thấy `redis-cache`. | “Em tạo một sự kiện có nhắc và có nhãn. Khi bấm Thêm, sự kiện được ghi vào MongoDB trước. Sau đó backend xoá cache Redis, đưa nhắc vào hàng đợi, ghi log vào Cassandra và đồng bộ node sang Neo4j. Lần đọc đầu trả nguồn mongodb, lần sau trả redis-cache.” | Ảnh tham chiếu: Hình 6.3. Nếu muốn thấy cron gửi nhắc, đặt nhắc trước 1 phút và giữ tab 60–90 giây; nếu không, giữ 30 phút và chỉ vào key trong Redis ở cảnh sau. |
| 02:30–03:05 | Tab Ghi chú. Nhập tiêu đề “Ý tưởng đồ án”, nội dung ngắn, nhãn `hoc-tap`, bật Ghim. Bấm “Lưu ghi chú”. | “Sang tab Ghi chú, em tạo một ghi chú và bật Ghim. Ghi chú lưu trong MongoDB. Nhờ cờ pinned, ghi chú được đẩy lên đầu danh sách.” | Ảnh tham chiếu: Hình 6.4. Có thể dùng ghi chú mẫu đã có, không cần tạo mới. |
| 03:05–03:45 | Tab Lịch sử. Cuộn bảng “Lịch sử hoạt động”, chỉ vào các dòng Đăng nhập, Tạo sự kiện, Gửi nhắc nhở. Cuộn xuống bảng “Thống kê hoạt động theo ngày”. | “Tab Lịch sử đọc từ Cassandra. Em thấy các lần đăng nhập, tạo sự kiện và gửi nhắc nhở. Bảng thống kê theo ngày cũng lấy từ Cassandra, không phải MongoDB.” | Ảnh tham chiếu: Hình 6.6. Nếu dòng mới chưa hiện, đợi 2–3 giây rồi tải lại. |
| 03:45–04:25 | Tab Gợi ý. Nhập `hoc-tap` vào ô sở thích, bấm “Quan tâm”. Chỉ vào bảng “Gợi ý sự kiện theo sở thích” và bảng “Người dùng có cùng mối quan tâm”. | “Tab Gợi ý dùng Neo4j. Em thêm sở thích hoc-tap. Hệ thống đi theo quan hệ User → Tag → Event để tìm sự kiện cùng nhãn, và tìm người dùng có cùng mối quan tâm. Kết quả này không có trong MongoDB, mà đi theo đồ thị.” | Ảnh tham chiếu: Hình 6.5. Không cần tạo dữ liệu mới. |
| 04:25–05:35 | Mở nhanh 4 cửa sổ: Mongo Express, RedisInsight, Kassandra, Neo4j Browser. Mỗi cửa sổ chỉ vào đúng dữ liệu vừa tạo. | “Em mở nhanh bốn công cụ để thấy dữ liệu thật. Mongo Express: collection events có sự kiện vừa tạo. RedisInsight: key cache và bảng xếp hạng. Kassandra: bảng activity_logs có dòng create_event. Neo4j Browser: node Event mới nối với User an.” | Mongo Express `http://localhost:8083`, database `schedule_reminder`, collection `events`. RedisInsight `http://localhost:8001`. Kassandra `http://localhost:8002`, keyspace `schedule_reminder`. Neo4j Browser `http://localhost:7474`, `neo4j` / `password123`. Ảnh tham chiếu: Hình 5.1, Hình 5.6, Hình 5.7 và Hình 5.9. |
| 05:35–06:15 | Quay lại Mongo Express mục indexes; RedisInsight chạy `TTL`; Kassandra chạy `system_schema.tables`; Neo4j Browser chạy `SHOW CONSTRAINTS`. | “Phần tối ưu: MongoDB có index userId_1_startAt_1 cho truy vấn lịch và text index cho tìm kiếm. Redis đặt TTL cho session 86.400 giây và cache 120 giây. Cassandra đặt TTL 90 ngày cho ba bảng log. Neo4j có ràng buộc unique cho User, Event và Tag.” | Lệnh gợi ý: `db.events.getIndexes()`; `TTL session:<key>`; `SELECT table_name, default_time_to_live FROM system_schema.tables WHERE keyspace_name='schedule_reminder';`; `SHOW CONSTRAINTS`. Ảnh tham chiếu: Hình 5.4, Hình 5.5 và Hình 5.8. |
| 06:15–06:40 | Quay lại trang Lịch trình hoặc slide kết luận. | “Video đến đây là hết. Nhóm em cảm ơn thầy cô đã theo dõi. Nếu cần, nhóm em sẵn sàng giải thích thêm phần thiết kế và kết quả kiểm thử.” | Có thể hiện nhanh dòng “46 test case, 45 đạt” và “5 phép benchmark” trên slide. |

## Câu kết (đọc nguyên văn)

> Video đến đây là hết. Nhóm em cảm ơn thầy cô đã theo dõi. Nếu cần, nhóm em sẵn sàng giải thích thêm phần thiết kế và kết quả kiểm thử.

## Chuẩn bị trước khi quay

1. Bật 4 CSDL bằng `docker compose up -d`; kiểm tra `docker compose ps` thấy `sr_mongodb`, `sr_redis`, `sr_cassandra`, `sr_neo4j` đều Up.
2. Chạy backend Java ở cổng 3001 và frontend ở cổng 5173.
3. Mở sẵn 4 công cụ ở 4 tab: Mongo Express (8083), RedisInsight (8001), Kassandra (8002), Neo4j Browser (7474).
4. Đăng nhập sẵn bằng `an` / `password123` ở một tab, nhưng quay lại cảnh đăng nhập để bắt đầu video.
5. Tắt thông báo, để chế độ không làm phiền, ẩn bookmark bar; chuẩn bị sẵn sự kiện `VIDEO-DEMO` và ghi chú để thao tác nhanh.

## Lưu ý khi quay

- Nói chậm, mỗi câu một ý; chuyển tab thì dừng 1–2 giây.
- Không mở `.env`, token hay mật khẩu; không xoá dữ liệu thật.
