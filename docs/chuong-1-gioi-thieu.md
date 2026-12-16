# CHƯƠNG 1. GIỚI THIỆU VÀ KẾ HOẠCH DỰ ÁN

Chương này trình bày lý do chọn đề tài, mục tiêu, phạm vi, công nghệ và kế hoạch thực hiện đồ án. Nội dung làm cơ sở đối chiếu kết quả ở Chương 8.

## 1.1. Bối cảnh và lý do chọn đề tài

Nhu cầu quản lý lịch cá nhân trên web tăng nhanh, kéo theo yêu cầu lưu dữ liệu linh hoạt và truy xuất nhanh theo từng mẫu sử dụng. Một ứng dụng lịch trình cần ghi sự kiện, giữ phiên đăng nhập, xếp hàng nhắc nhở, ghi lịch sử hoạt động và gợi ý theo sở thích. Các bài toán này khác nhau về đặc điểm đọc, ghi, vòng đời dữ liệu và kiểu quan hệ.

Cơ sở dữ liệu quan hệ khó đáp ứng gọn cả năm nhóm việc trên khi dùng chung một lược đồ. Tài liệu lồng nhau như danh sách nhắc và checklist không khớp với bảng phẳng. Phiên, OTP hay cache cần thời gian sống ngắn và tốc độ rất cao. Log hoạt động tăng liên tục theo ngày. Gợi ý theo nhãn chung cần duyệt nhiều bước quan hệ.

Đề tài chọn bốn hệ quản trị NoSQL, mỗi hệ một vai trò, để giải quyết đúng bài toán con. Cách chia này cho phép nhóm em so sánh trực tiếp ưu điểm của từng mô hình dữ liệu trên cùng một ứng dụng.

## 1.2. Mục tiêu của đồ án

Nhóm em đặt năm mục tiêu đo được, ghi ở Bảng 1.1. Các mục tiêu này được đối chiếu lại bằng số liệu ở Chương 8.

**Bảng 1.1. Mục tiêu và tiêu chí đo được của đồ án**

| Mã | Mục tiêu | Tiêu chí đo được |
|---|---|---|
| M1 | Xây dựng ứng dụng quản lý lịch trình trên bốn CSDL NoSQL | Có 33 endpoint, 4 nhóm chức năng chính và 16 ca sử dụng trên dữ liệu thật. |
| M2 | Thiết kế lược đồ theo mẫu truy cập dữ liệu | Đáp ứng 23 mẫu truy cập, 15 chỉ mục MongoDB, 4 bảng Cassandra và mô hình đồ thị Neo4j. |
| M3 | Kiểm chứng chức năng và hiệu năng | Đạt ít nhất 45/46 kịch bản kiểm thử và hoàn thành 5 phép đo hiệu năng, mỗi phép 20 mẫu. |
| M4 | Triển khai nhập, xuất, sao lưu, khôi phục | Xuất và nhập lại đủ dữ liệu trên cả bốn CSDL; khôi phục MongoDB đúng số bản ghi. |
| M5 | Hoàn thiện tài liệu đồ án | Báo cáo đủ 9 chương, tài liệu tham khảo IEEE, hai phụ lục minh chứng và kịch bản video. |

## 1.3. Phạm vi đề tài

Trong phạm vi, hệ thống phục vụ một người dùng quản lý lịch cá nhân. Người dùng tạo, sửa, xoá sự kiện, đặt nhắc nhở, ghi chú, xem lịch sử, xem bảng xếp hạng và nhận gợi ý sự kiện. Quản trị viên có bốn API sao lưu, khôi phục, xuất và nhập dữ liệu cho từng CSDL.

Ngoài phạm vi, hệ thống chưa có lịch nhóm, chia sẻ sự kiện, đồng bộ với lịch bên ngoài, gửi email hoặc SMS thật. Bốn CSDL chạy một nút trên cùng máy bằng Docker Compose, không triển khai cụm phân tán. Giao diện hiển thị lịch dưới dạng danh sách thẻ, chưa có lưới lịch tuần hoặc tháng.

## 1.4. Phương pháp thực hiện

Nhóm em khảo sát trước cách các chức năng sẽ được dùng, sau đó mới chọn cấu trúc dữ liệu cho từng CSDL. Mỗi chức năng đi qua đủ chu trình: phân tích yêu cầu, thiết kế lược đồ, lập trình backend, nối giao diện và kiểm thử bằng dữ liệu thật. Kết quả truy vấn được đối chiếu trên cả CLI lẫn giao diện quản trị.

Các phép đo hiệu năng lặp 20 mẫu cho mỗi cấu hình. Dữ liệu thử đều có tiền tố riêng và được xoá sau khi chạy để không làm lệch số liệu báo cáo.

## 1.5. Công nghệ sử dụng

Backend dùng Java 17 và Spring Boot 3.3.5. Các thành phần truy cập dữ liệu gồm Spring Data MongoDB, Spring Data Cassandra, Spring Data Redis và Neo4j Client. Xác thực dùng JWT, mật khẩu băm BCrypt, phiên lưu trên Redis. WebSocket phát thông báo nhắc nhở và cập nhật sự kiện.

Frontend dùng React 18 và Vite 5, gọi API qua tiền tố `/api` với proxy sang cổng backend 3001. Bốn CSDL chạy bằng Docker Compose: MongoDB 7, Redis 7, Cassandra 4.1 và Neo4j 5.26. Cơ sở dữ liệu quan hệ không được dùng trong hệ thống.

## 1.6. Kế hoạch dự án

### 1.6.1. Cơ cấu tổ chức và vai trò

Nhóm em có hai thành viên. Lê Quang Duy (2001230123) là nhóm trưởng, phụ trách backend xác thực, sự kiện, ghi chú, bảng xếp hạng; phụ trách MongoDB và Redis; tổng hợp báo cáo. Đặng Nguyễn Minh Đăng (2001230175) phụ trách backend log Cassandra, đồ thị Neo4j, cron nhắc nhở; phụ trách giao diện React; phụ trách Cassandra và Neo4j; dựng ảnh minh chứng và video demo.

Hai thành viên cùng chốt yêu cầu, cùng thiết kế lược đồ và cùng chạy kiểm thử. Nhóm em chia việc theo từng CSDL để mỗi người nắm sâu một nhóm công cụ, sau đó rà soát chéo trước khi ghép vào ứng dụng.

### 1.6.2. Phân công nhiệm vụ

Bảng 1.2 ghi 10 nhiệm vụ từ `T01` đến `T10`, thời gian thực hiện và sản phẩm bàn giao. Tất cả nhiệm vụ đã hoàn thành ở thời điểm nộp báo cáo.

**Bảng 1.2. Phân công nhiệm vụ của nhóm**

| Mã | Công việc | Người thực hiện | Bắt đầu | Kết thúc | Sản phẩm bàn giao | Trạng thái |
|---|---|---|---|---|---|---|
| T01 | Khảo sát, phân tích yêu cầu, mẫu truy cập | Duy, Đăng | 21/09/2026 | 04/10/2026 | Tài liệu SRS (Chương 3) | Hoàn thành |
| T02 | Thiết kế kiến trúc và lược đồ bốn CSDL | Duy, Đăng | 05/10/2026 | 18/10/2026 | Tài liệu SDS (Chương 4) | Hoàn thành |
| T03 | Dựng Docker Compose, chỉ mục và TTL | Duy, Đăng | 12/10/2026 | 18/10/2026 | Cấu hình bốn CSDL | Hoàn thành |
| T04 | Backend xác thực, sự kiện, ghi chú, xếp hạng | Duy chính, Đăng rà soát | 19/10/2026 | 01/11/2026 | Module Java và API | Hoàn thành |
| T05 | Backend log Cassandra, đồ thị Neo4j, cron nhắc | Đăng chính, Duy kiểm thử | 19/10/2026 | 08/11/2026 | Service Java và WebSocket | Hoàn thành |
| T06 | Giao diện React năm trang | Đăng chính, Duy nối API | 02/11/2026 | 15/11/2026 | Ứng dụng web | Hoàn thành |
| T07 | Nạp dữ liệu mẫu và đối chiếu bốn CSDL | Duy, Đăng | 09/11/2026 | 15/11/2026 | Dữ liệu mẫu và ảnh chụp | Hoàn thành |
| T08 | 20 truy vấn, xuất nhập, sao lưu, khôi phục | Duy, Đăng | 16/11/2026 | 22/11/2026 | Chương 5 và tệp xuất | Hoàn thành |
| T09 | Kiểm thử 46 kịch bản và 5 phép đo hiệu năng | Duy chính, Đăng đối chiếu | 16/11/2026 | 29/11/2026 | Chương 7 và bảng số liệu | Hoàn thành |
| T10 | Viết báo cáo, chụp ảnh, quay video demo | Duy, Đăng | 23/11/2026 | 13/12/2026 | Báo cáo và 16 ảnh minh chứng | Hoàn thành |

### 1.6.3. Quy trình phát triển

Nhóm em chọn quy trình phát triển lặp theo từng giai đoạn ngắn. Mỗi vòng gồm phân tích, thiết kế, lập trình và kiểm thử rồi tăng dần tính năng. Cách này phù hợp nhóm hai người và cho phép sửa lược đồ sớm khi thử dữ liệu thật.

Quy trình chia hai giai đoạn. Giai đoạn 1 từ tuần 1 đến tuần 6 gồm phân tích, thiết kế, dựng bốn CSDL, backend chính và giao diện cơ bản. Giai đoạn 2 từ tuần 7 đến tuần 12 gồm hoàn thiện chức năng, chạy 20 truy vấn, kiểm thử, đo hiệu năng, viết báo cáo và quay video. Các mốc chính rơi vào tuần 2 (xong SRS), tuần 4 (bốn CSDL chạy ổn định), tuần 6 (demo được chức năng chính), tuần 9 (xong kiểm thử) và tuần 12 (nộp báo cáo).

### 1.6.4. Công cụ sử dụng

Nhóm em dùng IntelliJ IDEA và VS Code để lập trình, Git để quản lý phiên bản, Docker Compose để chạy bốn CSDL. Công cụ quản trị gồm `mongosh` và Mongo Express cho MongoDB, `redis-cli` và RedisInsight cho Redis, `cqlsh` và Kassandra cho Cassandra, `cypher-shell` và Neo4j Browser cho Neo4j.

Kiểm thử API thực hiện bằng `curl` và Python `requests`. Sơ đồ trong báo cáo vẽ bằng Mermaid; các sơ đồ cần chỉnh tay có thể dùng draw.io.

### 1.6.5. Kế hoạch kiểm thử

Kế hoạch kiểm thử gồm ba phần. Phần một kiểm tra 46 kịch bản chức năng qua HTTP API và đối chiếu dữ liệu trên bốn CSDL. Phần hai đo năm phép hiệu năng, mỗi cấu hình lặp 20 mẫu. Phần ba đối chiếu kết quả với 10 yêu cầu phi chức năng ở Chương 3. Kết quả chi tiết nằm ở Chương 7.

## 1.7. Tổng kết chương 1

Chương này nêu lý do chọn bốn CSDL NoSQL cho bài toán lịch trình, năm mục tiêu đo được và phạm vi giới hạn của ứng dụng. Nhóm em chốt cơ cấu hai thành viên, 10 nhiệm vụ, hai giai đoạn phát triển và danh mục công cụ thực tế đã dùng. Các mục tiêu này được đối chiếu ở Chương 8.
