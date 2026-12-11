# Danh sách 16 ảnh minh chứng

16 ảnh dưới đây đã được chụp bằng trình duyệt headless (Playwright) trên dữ liệu thật. Mỗi ảnh đã được mở kiểm tra: phải thấy tên database hoặc collection hoặc bảng, và kết quả truy vấn có dữ liệu. Ảnh trắng, ảnh lỗi và ảnh giả đều không dùng.

| Mã hình | File | Công cụ và địa chỉ | Nội dung thấy trong ảnh | Trạng thái |
|---|---|---|---|---|
| Hình 5.1 | `hinh-5-1.png` | mongo-express `http://127.0.0.1:8083`, database `schedule_reminder`, collection `events` | 3 sự kiện của `an`: “Họp nhóm đồ án NoSQL”, “Đi bộ buổi sáng”, “Ôn thi cuối kỳ” | Đã chụp, đạt |
| Hình 5.2 | `hinh-5-2.png` | mongo-express, collection `events`, aggregation | 1 dòng kết quả: `_id: pending`, `count: 8` | Đã chụp, đạt |
| Hình 5.3 | `hinh-5-3.png` | mongo-express, collection `events` | 2 sự kiện tìm “NoSQL”: điểm 0.625 và 0.6 | Đã chụp, đạt |
| Hình 5.4 | `hinh-5-6.png` | RedisInsight (CB-05) | `ZREVRANGE leaderboard:productivity`: 140, 120, 95 | Đã chụp, đạt |
| Hình 5.5 | `hinh-5-7.png` | Kassandra `http://127.0.0.1:8002`, keyspace `schedule_reminder` (CB-06) | Bảng `activity_logs`: 5 dòng mới nhất, có `login` và `delete_event` | Đã chụp, đạt |
| Hình 5.6 | `hinh-5-9.png` | Neo4j Browser `http://127.0.0.1:7474` (CB-08) | Đồ thị tab Graph: node User `an` nối tới các Event và Tag, có nhãn `CREATED`, `TAGGED_WITH` | Đã chụp lại ngày 11/12/2026, đạt |
| Hình 5.7 | `hinh-5-4.png` | mongo-express, collection `events`, mục Indexes (NC-04) | Danh sách 7 index, gồm `userId_1_startAt_1`, `title_text_description_text`, `tags_1` | Đã chụp, đạt |
| Hình 5.8 | `hinh-5-5.png` | RedisInsight `http://127.0.0.1:8001`, database `schedule_reminder` (NC-05) | Danh sách khoá `session:*` và kết quả `TTL ... (integer) 57475` | Đã chụp, đạt |
| Hình 5.9 | `hinh-5-8.png` | Kassandra (NC-08) | `system_schema.tables`: TTL 7776000 của 3 bảng log, `daily_activity_stats` là 0 | Đã chụp, đạt |
| Hình 5.10 | `hinh-5-10.png` | Neo4j Browser (NC-09) | Bảng gợi ý bậc hai: 3 dòng, tag `hoc-tap`, score 1 | Đã chụp, đạt |
| Hình 6.1 | `hinh-6-1.png` | Frontend `http://127.0.0.1:5173` | Màn hình đăng nhập: tên đăng nhập `an`, mật khẩu, nút Đăng nhập, nút Đăng ký, dòng tài khoản dùng thử | Đã chụp lại ngày 11/12/2026, đạt |
| Hình 6.2 | `hinh-6-2.png` | mongo-express, collection `events` | 8 document, có tiêu đề, `startAt`, `status`, `priority` và bảng Indexes ở dưới | Đã chụp, đạt |
| Hình 6.3 | `hinh-6-3.png` | Frontend, tab Lịch trình | Form thêm sự kiện, 3 sự kiện, nhãn `redis-cache`, nút Hoàn thành, Xoá | Đã chụp, đạt |
| Hình 6.4 | `hinh-6-4.png` | Frontend, tab Ghi chú | Ghi chú “Ý tưởng đồ án”, nhãn Ghim, tag `#hoc-tap` | Đã chụp, đạt |
| Hình 6.5 | `hinh-6-5.png` | Frontend, tab Gợi ý | Bảng gợi ý sự kiện và bảng người dùng cùng quan tâm | Đã chụp, đạt |
| Hình 6.6 | `hinh-6-6.png` | Frontend, tab Lịch sử | Bảng lịch sử hoạt động 15 mục mới nhất và bảng thống kê theo ngày, nguồn Cassandra | Đã chụp, đạt |

## Ghi chú

- Số Hình 5.1–5.10 đánh theo thứ tự xuất hiện trong Chương 5 và khớp nội dung từng truy vấn (CB-.. / NC-.. ghi trong bảng). Tên file `hinh-5-*.png` giữ nguyên như lúc chụp, nên số hình có thể khác số trong tên file.

- Hình 6.2 thay cho màn hình lịch tháng/tuần vì giao diện chưa có lưới lịch tháng/tuần. Ảnh này minh họa dữ liệu lịch trong collection `events`.
- Hình 6.6 dùng tab Lịch sử vì giao diện chưa có màn hình thống kê sự kiện riêng. Tab này có bảng đếm hoạt động theo ngày.
- Cách chụp lại toàn bộ 16 ảnh: xem `docs/huong-dan-chup-anh.md`.
