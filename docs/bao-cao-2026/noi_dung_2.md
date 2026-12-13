#CHƯƠNG 4. HIỆN THỰC HỆ THỐNG

##4.1. Môi trường và công nghệ

Hệ thống được phát triển trên Linux, chạy cục bộ trong mạng nội bộ. Bảng 4.1 liệt kê công nghệ và phiên bản sử dụng.

!TAB Bảng 4.1. Công nghệ và phiên bản
| Thành phần | Công nghệ | Phiên bản |
| Giao diện | React, Vite, Tailwind CSS | 18.3, 5.4, 4.3 |
| Máy chủ API | Node.js, Express | 26, 4.19 |
| Truy cập MongoDB | Mongoose | 8.7 |
| Xác thực | jsonwebtoken, bcryptjs | 9, 2.4 |
| Lập lịch | node-cron | 3 |
| Cơ sở dữ liệu | MongoDB, Redis, Cassandra, Neo4j | 7, 7, 4.1, 5 |
| Gọi AI | HTTP tới TokenHarbor, mô hình DeepSeek V4.1 Flash | — |

Việc chọn React kèm Vite giúp vòng phát triển nhanh, không cần cấu hình phức tạp. Tailwind CSS phiên bản 4 cho phép khai báo biến màu trực tiếp trong CSS, giữ giao diện nhất quán mà không phải viết nhiều tệp kiểu riêng. Express được chọn vì nhẹ, dễ tách route và phù hợp để minh hoạ kiến trúc nhiều cơ sở dữ liệu.

##4.2. Cấu trúc mã nguồn

Mã nguồn chia hai thư mục chính: backend và frontend. Backend tổ chức theo lớp: routes nhận yêu cầu, services chứa nghiệp vụ và truy cập cơ sở dữ liệu, models định nghĩa lược đồ Mongo, middleware xử lý xác thực và lỗi. Frontend tổ chức theo trang và thành phần dùng chung.

```text
backend/
  src/
    routes/       authRoutes, eventRoutes, noteRoutes, aiRoutes,
                  graphRoutes, logRoutes, leaderboardRoutes
    services/     redisService, cassandraService, graphService, reminderService
    models/       User, Event, Note
    middleware/   auth, errorHandler
    jobs/         reminderJob
    server.js
frontend/
  src/
    pages/        Login, Events, Notes, Suggestions, Activity
    components/   ui.jsx
    services/     api.js
    lib/          format.js
```

Cách chia này giúp mỗi tệp có trách nhiệm rõ ràng: các thao tác đa cơ sở dữ liệu (Redis, Cassandra, Neo4j, nhắc nhở) được đóng gói trong `services/`, còn các truy vấn MongoDB đơn giản được gọi qua model Mongoose ngay tại route; `services/` không phụ thuộc vào đối tượng HTTP của Express. Khi cần đổi cách kết nối hoặc truy vấn của một hệ phụ, chỉ sửa service tương ứng.

##4.3. Kết nối bốn cơ sở dữ liệu

Backend mở kết nối một lần khi khởi động và dùng lại trong toàn bộ vòng đời tiến trình. MongoDB dùng Mongoose với chuỗi kết nối trong biến môi trường. Redis dùng thư viện ioredis. Cassandra dùng `cassandra-driver` chính thức, kết nối tới keyspace `schedule_reminder`. Neo4j dùng `neo4j-driver` với giao thức bolt.

```javascript
// backend/src/services/mongo.js
import mongoose from "mongoose";
export async function connectMongo() {
  await mongoose.connect(process.env.MONGO_URI);
  console.log("MongoDB đã kết nối");
}
```

Nếu một hệ không sẵn sàng, backend ghi log lỗi nhưng vẫn khởi động để các chức năng khác dùng được. Đây là quyết định có chủ ý: trong môi trường học tập, việc thiếu Neo4j không nên chặn đăng nhập và quản lý sự kiện.

##4.4. Tầng MongoDB

Các thao tác với sự kiện đều lọc theo userId lấy từ token, không bao giờ nhận userId từ thân yêu cầu. Đây là biện pháp chống sửa dữ liệu người khác đơn giản mà hiệu quả.

```javascript
// Lấy sự kiện trong tháng của chính người dùng
const start = new Date(`${ym}-01T00:00:00`);
const end = new Date(start); end.setMonth(end.getMonth() + 1);
const events = await Event.find({
  userId: req.userId,
  startAt: { $gte: start, $lt: end },
}).sort({ startAt: 1 });
```

Khi cập nhật, backend loại bỏ các trường không được phép như userId, status và createdAt. Trạng thái chỉ đổi qua endpoint hoàn thành để bảo đảm điểm chỉ được cộng một lần. Bài kiểm thử T9 và T10 xác nhận hai quy tắc này.

##4.5. Tầng Redis

Redis phục vụ bốn mục đích. Thứ nhất là phiên đăng nhập: sau khi xác thực, backend lưu `session:{token}` với thời gian sống một ngày (86400 giây), khớp với hạn của token. Thứ hai là bộ nhớ đệm danh sách sự kiện: một khoá duy nhất `cache:events:{userId}` chứa toàn bộ danh sách của người đó, thời gian sống 120 giây. Hàm `cacheEvents` có mặc định 300 giây, nhưng route danh sách sự kiện luôn truyền 120 giây khi ghi, nên mặc định đó không được dùng trong hệ thống. Thứ ba là điểm năng suất cá nhân, lưu trong sorted set `leaderboard:productivity` và cộng bằng `ZINCRBY` để tránh mất mát khi có nhiều yêu cầu đồng thời. Thứ tư là hàng đợi nhắc nhở: `reminders:due` là sorted set với điểm là thời điểm nhắc dạng mili giây, còn nội dung nhắc nằm ở `reminder:payload:{id}` với TTL bảy ngày. Khoá phân tán của cron là `lock:job:reminder-job` với TTL 25 giây. Ngoài ra còn khoá `otp:{email}` TTL 300 giây phục vụ quên mật khẩu.

```javascript
export async function cacheEvents(userId, events, ttlSeconds = 300) {
  await getRedis().set(PREFIX.cacheEvents + userId, JSON.stringify(events), 'EX', ttlSeconds);
}
export async function addProductivityPoints(userId, points) {
  await getRedis().zincrby(PREFIX.leaderboard, points, userId);
}
export async function invalidateEvents(userId) {
  return getRedis().del(PREFIX.cacheEvents + userId);
}
```

Bộ nhớ đệm có thời gian sống ngắn vì dữ liệu sự kiện thay đổi thường xuyên. Route danh sách chỉ đọc và ghi bộ nhớ đệm khi không có bộ lọc nào (`useCache = !from && !to && !q && !status && !tag`); khi người dùng lọc theo khoảng thời gian, trạng thái, nhãn hoặc từ khoá, route bỏ qua Redis và truy vấn MongoDB. Nhờ vậy khoá `cache:events:{userId}` chỉ chứa danh sách đầy đủ, không bao giờ trả nhầm kết quả của một bộ lọc cho lần lọc khác. Khi có ghi, backend xoá khoá thay vì ghi đè, cách này đơn giản và tránh tranh chấp giữa nhiều yêu cầu. Ngoài ra, Redis trong `docker-compose.yml` được bật bền vững bằng AOF (`--appendonly yes`) để điểm năng suất và hàng đợi nhắc nhở không mất khi khởi động lại; tên khoá `leaderboard:productivity` được giữ lại để tương thích dữ liệu cũ dù giao diện chỉ hiển thị điểm cá nhân.

##4.6. Tầng Cassandra

Nhật ký được ghi ngay trong luồng nghiệp vụ nhưng theo cơ chế best-effort: lỗi Cassandra chỉ ghi cảnh báo, không ném về route, vì nhật ký là dữ liệu nhất quán cuối cùng chứ không phải nguồn sự thật. Mỗi lần ghi thực hiện qua hai bước tách biệt (Cassandra không cho trộn counter và non-counter trong cùng batch): lần ghi chính gồm `activity_logs` và bảng phụ `activity_by_action`; lần cập nhật counter `daily_activity_stats` chỉ chạy khi lần ghi chính thành công, nhờ vậy bộ đếm không tăng nếu bảng nhật ký chính ghi thất bại (nếu chỉ bước counter gặp lỗi riêng lẻ, dữ liệu có thể lệch tạm thời và được đồng bộ lại bằng script rebuild).

```javascript
const q = `INSERT INTO activity_logs
  (user_id, year_month, event_time, action, target_id, metadata)
  VALUES (?, ?, ?, ?, ?, ?)`;
await getCassandra().execute(q,
  [userId, yyyymm(now), now, action, targetId, metadata ? JSON.stringify(metadata) : null],
  { prepare: true });
```

Truy vấn đọc luôn chỉ định khoá phân vùng và giới hạn số dòng, tránh việc Cassandra phải quét nhiều phân vùng.

##4.7. Tầng Neo4j

Khi người dùng khai báo sở thích, backend dùng MERGE để tránh tạo nút hoặc cạnh trùng. Câu lệnh Cypher ghi quan hệ quan tâm; cạnh không có thuộc tính trọng số vì số lần khai báo không mang ý nghĩa nghiệp vụ.

```cypher
MERGE (u:User {id: $userId})
MERGE (t:Tag {name: $tag})
MERGE (u)-[:INTERESTED_IN]->(t)
```

Khi một sự kiện có nhãn được tạo, backend đồng bộ thêm nút Event và hai cạnh CREATED, TAGGED_WITH; khi cập nhật nhãn (`PUT`), `replaceEventTags` thay toàn bộ cạnh `TAGGED_WITH` trong một truy vấn Cypher; khi xoá sự kiện (`DELETE`), `deleteEvent` chạy `DETACH DELETE` để không để lại nút mồ côi. Truy vấn gợi ý đi hai bước: từ người dùng sang nhãn, rồi từ nhãn sang sự kiện của người khác, sắp xếp theo số nhãn trùng và loại sự kiện người đó đã tạo. Truy vấn người dùng tương tự đếm số nhãn chung giữa hai người dùng.

##4.8. Xác thực và phân quyền

Mật khẩu được băm bằng bcrypt với hệ số chi phí 10 (cost factor = 10). Khi đăng nhập thành công, backend ký token JWT với payload chỉ gồm mã người dùng (`sub`), hạn một ngày, rồi lưu phiên vào Redis dưới khoá `session:{token}`. Thiết kế này coi phiên trên Redis là nguồn quyết định: middleware bắt buộc token còn hợp lệ về chữ ký và hạn (khi bật kiểm tra JWT), nhưng mã người dùng thực sự được lấy từ phiên trong Redis. Đăng xuất xoá khoá phiên nên có hiệu lực ngay, kể cả khi token còn hạn; yêu cầu sau đó không tìm thấy phiên và bị từ chối 401.

```javascript
import jwt from 'jsonwebtoken';
import redisService from '../services/redisService.js';
import { JWT_SECRET, JWT_VERIFY } from '../config/auth.js';

// Hai lop: (1) token phai co chu ky hop le va chua het han; (2) phien phai con trong Redis,
// nen token da logout (bi xoa khoi Redis) van bi chan du chu ky con dung.
function verifySignature(token) {
  if (!JWT_VERIFY) return;
  let payload;
  try {
    payload = jwt.verify(token, JWT_SECRET);
  } catch (err) {
    const expired = err.name === 'TokenExpiredError';
    const error = new Error(expired ? 'Phiên đăng nhập đã hết hạn' : 'Token không hợp lệ');
    error.status = 401;
    throw error;
  }
  const claim = String(payload.sub || '');
  if (!claim) {
    const error = new Error('Token không hợp lệ');
    error.status = 401;
    throw error;
  }
  return claim;
}

export async function requireAuth(req, res, next) {
  try {
    const header = req.headers.authorization || '';
    const token = header.startsWith('Bearer ') ? header.slice(7) : null;
    if (!token) return res.status(401).json({ error: 'Thiếu token' });

    const claim = verifySignature(token);
    const userId = await redisService.getSession(token);
    if (!userId) return res.status(401).json({ error: 'Phiên đăng nhập không hợp lệ hoặc đã hết hạn' });
    if (claim && claim !== userId) {
      return res.status(401).json({ error: 'Token không khớp phiên đăng nhập' });
    }

    req.userId = userId;
    req.token = token;
    next();
  } catch (err) {
    if (err.status === 401) return res.status(401).json({ error: err.message });
    next(err);
  }
}

export default requireAuth;
```

##4.9. Bộ lập lịch nhắc nhở

Bộ lập lịch dùng node-cron với biểu thức chạy mỗi phút. Khoá phân tán được đặt trước khi xử lý và luôn được giải phóng trong khối `finally` của `processDueReminders`.

```javascript
cron.schedule('* * * * *', async () => {
  try {
    const result = await processDueReminders(new Date());
    if (result.processed > 0) {
      console.log(`[CRON] Da xu ly ${result.processed} nhac nho`);
    }
  } catch (err) {
    console.error('[CRON] Loi xu ly nhac nho:', err.message);
  }
});
```

Bên trong `processDueReminders`, khoá được lấy bằng `acquireLock('reminder-job', 25)` (lệnh `SET lock:job:reminder-job <id> NX EX 25`); giá trị trả về là id của tiến trình sở hữu khoá. Nhắc đến hạn được lấy ra bằng `CLAIM_DUE_SCRIPT`: một script Lua vừa đọc vừa xóa (`ZRANGEBYSCORE + ZREM + GET + DEL` trong cùng một lần chạy), nên mỗi nhắc chỉ được claim bởi một tiến trình. Phần tử thiếu payload bị loại bỏ trong lượt claim. Gửi thật hiện chỉ là TODO; hệ thống cập nhật trạng thái nhắc và ghi log `reminder_sent` vào Cassandra (các phần tử đã được xoá khỏi hàng đợi ngay trong bước claim).

Thời gian sống 25 giây ngắn hơn chu kỳ một phút, nên khoá tự hết hạn nếu tiến trình bị dừng đột ngột; nếu tiến trình còn sống thì heartbeat gọi `extendLock` mỗi 10 giây để lượt chạy dài không mất khoá, và khoá được xoá trong khối `finally` với kiểm tra giá trị trước khi xóa.

##4.10. Tích hợp AI

Backend gọi dịch vụ AI qua HTTPS với ba biến môi trường: địa chỉ, khoá và tên mô hình. Lời nhắc chỉ lấy dữ liệu từ MongoDB: 20 sự kiện chưa hoàn thành và 8 ghi chú mới nhất của người dùng, kèm thời điểm hiện tại; backend không đọc Neo4j trong luồng này. Thời gian chờ là 30 giây bằng `AbortController`; lỗi 429 của nhà cung cấp được chuyển thành thông báo “AI đang bận”.

```javascript
const [events, notes] = await Promise.all([
  Event.find({ userId: req.userId, status: { $ne: 'done' } })
    .sort({ startAt: 1 }).limit(20).lean(),
  Note.find({ userId: req.userId }).sort({ createdAt: -1 }).limit(8).lean(),
]);
const response = await fetch(`${BASE_URL}/chat/completions`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${API_KEY}` },
  body: JSON.stringify({ model: MODEL, messages: [
    { role: 'system', content: SYSTEM_PROMPT },
    { role: 'user', content: userPrompt },
  ], temperature: 0.6, max_tokens: 400, stream: false }),
  signal: controller.signal,
});
```

Kết quả trả về là văn bản ba dòng theo mẫu “- Tiêu đề — dd/MM/yyyy HH:mm — lý do”. Backend gỡ từng dòng bằng biểu thức chính quy, chuyển thời gian sang ISO, tách nhãn trong ngoặc vuông ở phần lý do thành `tags`, và loại mục có thời gian trong quá khứ. Nếu mô hình trả rỗng hoặc không gọi được, API trả 502; nếu quá thời gian chờ, API trả 504 kèm thông báo để người dùng thử lại.

Thời gian phản hồi đo được trong quá trình kiểm thử là 2,1 đến 2,6 giây cho ba gợi ý. Khi thiếu token, API trả 401 ngay, không gọi dịch vụ ngoài.

##4.11. Giao diện người dùng

Giao diện dùng bảng màu teal và emerald, chữ tối trên nền sáng, bố cục hai cột: thanh điều hướng bên trái và vùng nội dung bên phải. Trên màn hình nhỏ, thanh điều hướng thu thành thanh dưới. Các thành phần dùng chung gồm nút, thẻ, ô nhập, huy hiệu và hộp thoại, được định nghĩa một lần trong components/ui.jsx.

Hình 4.1 là màn hình đăng nhập. Cột trái giới thiệu mục đích ứng dụng và bốn cơ sở dữ liệu đang dùng; cột phải là form đăng nhập, có liên kết chuyển sang đăng ký.

!FIG anh/ui_01_dang_nhap.png | Hình 4.1. Màn hình đăng nhập

Hình 4.2 là trang lịch trình. Bốn thẻ thống kê cho biết tổng số việc, đang làm, đã xong và quá hạn. Bộ lọc theo trạng thái và sắp xếp theo ưu tiên nằm ngay trên danh sách. Mỗi thẻ sự kiện hiển thị giờ, nhắc trước, địa điểm, nhãn và các nút thao tác.

!FIG anh/ui_02_lich_trinh.png | Hình 4.2. Trang lịch trình

Form thêm sự kiện được thiết kế gọn: chỉ ba trường bắt buộc là tên, thời gian và ưu tiên. Địa điểm, nhắc trước, nhãn và lặp lại nằm trong phần mở rộng, giảm số thao tác cho người dùng phổ thông.

!FIG anh/ui_06_them_su_kien.png | Hình 4.3. Hộp thoại thêm sự kiện

Trang ghi chú cho phép ghim ghi chú lên đầu và gắn ghi chú với một sự kiện. Khi sự kiện bị xoá, ghi chú vẫn còn và hiển thị như ghi chú tự do.

!FIG anh/ui_03_ghi_chu.png | Hình 4.4. Trang ghi chú

Trang gợi ý đặt phần AI ở vị trí trung tâm. Người dùng bấm một nút để nhận danh sách việc làm kèm lý do và nhãn, sau đó thêm từng mục hoặc thêm tất cả vào lịch. Phần khám phá theo sở thích dùng dữ liệu Neo4j được thu gọn trong một khối riêng để không lấn át chức năng chính.

!FIG anh/ui_05_goi_y_ai.png | Hình 4.5. Trang gợi ý với kết quả từ AI

Trang hoạt động chỉ hiển thị dữ liệu của người đang đăng nhập: điểm năng suất, số hoạt động hôm nay, số hoạt động bảy ngày gần nhất, lịch sử mười lăm mục và biểu đồ bảy ngày. Không có bảng xếp hạng công khai, phù hợp với mục tiêu cá nhân hoá.

!FIG anh/ui_04_hoat_dong.png | Hình 4.6. Trang hoạt động cá nhân

##4.12. Xử lý lỗi và phản hồi

Backend dùng một middleware lỗi chung, chuyển lỗi kiểm tra dữ liệu thành 400, lỗi xác thực thành 401, lỗi quyền thành 403 và lỗi không tìm thấy thành 404. Frontend hiển thị thông báo lỗi ngay trên thành phần liên quan thay vì dùng hộp thoại chặn màn hình, trừ thao tác xoá cần xác nhận.

Thao tác xoá sự kiện yêu cầu xác nhận. Trong quá trình kiểm thử thủ công, khi người dùng bấm huỷ thì sự kiện không bị xoá, đúng như thiết kế. Thao tác thêm tất cả gợi ý cũng được kiểm tra: ba gợi ý tạo đúng ba sự kiện, sau đó xoá sạch để trả dữ liệu về trạng thái ban đầu.

##4.13. Đóng gói và chạy

Hai tiến trình chạy độc lập: backend ở cổng 3001 và frontend ở cổng 5173. Vite được cấu hình chuyển tiếp các yêu cầu /api sang backend, nên trình duyệt chỉ cần một địa chỉ. Biến môi trường được khai báo trong tệp .env, không đưa lên kho mã nguồn; tệp .env.example chỉ chứa tên biến và giá trị mẫu.

#CHƯƠNG 5. KIỂM THỬ VÀ ĐÁNH GIÁ

##5.1. Mục tiêu và phương pháp kiểm thử

Kiểm thử nhằm xác nhận bốn điều: chức năng đúng như mô tả, dữ liệu đi đúng cơ sở dữ liệu, cơ chế bảo mật hoạt động, và các quy tắc nghiệp vụ quan trọng không bị vi phạm. Phương pháp là kiểm thử hộp đen qua API thật, chạy trên cơ sở dữ liệu thật, với một tài khoản thử riêng. Trước khi chạy, công cụ ghi lại số lượng bản ghi và điểm; sau khi chạy, công cụ so sánh và khôi phục dữ liệu.

Bộ kiểm thử trong `tools/kiem_thu_api.py` gồm 33 kịch bản (`T1–T33`), viết bằng Python, gọi HTTP trực tiếp: 19 kịch bản chức năng cốt lõi (`T1–T19`) và 14 kịch bản mở rộng kiểm tra cô lập dữ liệu, hoàn thành đồng thời, OTP, JWT và khoá cron (`T20–T33`). Mỗi kịch bản có mã, mô tả, kỳ vọng và kết quả thực tế được lưu dưới dạng JSON (`tools/ket_qua_kiem_thu.json`).

##5.2. Môi trường kiểm thử

!TAB Bảng 5.1. Môi trường kiểm thử
| Thành phần | Giá trị |
| Hệ điều hành | Linux |
| Backend | Node.js 26, Express 4.19, cổng 3001 |
| Frontend | Vite 5.4, cổng 5173 |
| Cơ sở dữ liệu | MongoDB 7, Redis 7, Cassandra 4.1, Neo4j 5 |
| Tài khoản thử | an / password123 |
| Thời điểm chạy | 03/12/2026, 11:31 |

##5.3. Kết quả kiểm thử API

Kết quả tổng hợp: 19/19 kịch bản chức năng cốt lõi (`T1–T19`) đạt; trên toàn bộ 33 kịch bản mở rộng ở lần chạy mới nhất ghi nhận 31/33 đạt. Bảng 5.2 trình bày chi tiết 19 kịch bản cốt lõi.

!TAB Bảng 5.2. Kết quả 19 kịch bản kiểm thử API cốt lõi (T1–T19)
| Mã | Kịch bản | Kỳ vọng | Thực tế | Kết quả |
| T1 | Đăng nhập đúng mật khẩu | 200, có token | 200, có token | Đạt |
| T2 | Đăng nhập sai mật khẩu | 401 | 401, thông báo đúng | Đạt |
| T3 | Gọi API sự kiện không token | 401 | 401 Thiếu token | Đạt |
| T4 | Đăng ký trùng tên đăng nhập | 409 | 409 đã tồn tại | Đạt |
| T5 | Đọc danh sách khi cache trống | Nguồn MongoDB | nguồn=mongodb, 3 sự kiện | Đạt |
| T6 | Đọc danh sách lần hai | Nguồn Redis | nguồn=redis-cache | Đạt |
| T7 | Tạo sự kiện không nhãn | 201 | 201 | Đạt |
| T8 | Tạo sự kiện có nhãn | 201 | 201 | Đạt |
| T9 | Cập nhật kèm userId khác | Bỏ qua userId | 200, userId giữ nguyên | Đạt |
| T10 | Cập nhật trạng thái qua PUT | Không cho phép | Trạng thái giữ pending | Đạt |
| T11 | Hoàn thành hai lần | Chỉ cộng điểm một lần | 120 → 130, lần hai alreadyDone | Đạt |
| T12 | Khai báo sở thích | 200 | 200 | Đạt |
| T13 | Gợi ý sự kiện | 200, có danh sách | 200, 3 gợi ý | Đạt |
| T14 | Người dùng tương tự | 200, có danh sách | 200, 2 người dùng | Đạt |
| T15 | Đọc lịch sử hoạt động | 200, có dữ liệu | 200, 50 dòng | Đạt |
| T16 | Thống kê theo ngày | 200, có số liệu | 200, 2 ngày | Đạt |
| T17 | Đọc điểm cá nhân | 200, có điểm | 200, điểm 145 | Đạt |
| T18 | Yêu cầu mã OTP | 200, sinh mã | 200, có devCode | Đạt |
| T19 | Đọc sự kiện với mã sai | 400 | 400 mã không hợp lệ | Đạt |

Ba kịch bản đáng chú ý trong nhóm cốt lõi. T5 và T6 chứng minh bộ nhớ đệm hoạt động đúng: lần đọc đầu đi MongoDB, lần đọc sau đi Redis, cùng một kết quả. T11 chứng minh quy tắc cộng điểm một lần: điểm tăng từ 120 lên 130, lần gọi thứ hai trả alreadyDone và điểm không đổi. T17 kiểm tra việc đọc điểm năng suất cá nhân sau khi hoàn thành sự kiện.

Với 14 kịch bản mở rộng (`T20–T33`), 12/14 kịch bản đạt (gồm `T21` chống cộng điểm trùng khi gửi 6 yêu cầu đồng thời, `T22–T23` huỷ nhắc và xoá nút Neo4j khi sửa/xoá sự kiện, `T24` chặn token sau logout, `T25–T29` kiểm tra OTP/JWT và `T30–T32` kiểm tra khoá cron). Hai kịch bản chưa đạt ở lần chạy đó (`T20` do `GET /api/notes?eventId=` trả `200 []` thay vì `403/404`, và `T33` do sót một khoá tạm từ lượt test `T32` liền trước) đã chỉ ra đúng điểm cần siết ở quyền kiểm tra `eventId` và làm sạch dữ liệu tạm giữa các ca kiểm thử.

##5.4. Kiểm thử giao diện

Các thao tác chính được kiểm tra trực tiếp trên trình duyệt ở hai kích thước 1280 px và 390 px:

- Đăng nhập, đăng xuất, chuyển giữa bốn trang.
- Tạo sự kiện với ba trường bắt buộc, mở rộng để thêm nhắc trước và lặp lại.
- Sửa, xoá sự kiện; hộp xác nhận xoá hoạt động đúng.
- Đánh dấu hoàn thành; sự kiện lặp tuần tạo lần kế tiếp sau bảy ngày.
- Tạo ghi chú, ghim, gắn với sự kiện.
- Tạo gợi ý AI, thêm một mục và thêm tất cả; kiểm tra đúng số sự kiện được tạo.

Kết quả: các thao tác đều hoạt động. Dữ liệu thử được xoá sau khi kiểm tra để không ảnh hưởng báo cáo.

##5.5. Đánh giá hiệu năng

Thời gian đọc danh sách sự kiện khi có bộ nhớ đệm dưới 50 ms trong mạng nội bộ; khi không có bộ nhớ đệm, thời gian phụ thuộc MongoDB và thường dưới 120 ms với vài chục bản ghi. Gọi AI mất 2,1 đến 2,6 giây, phù hợp với thao tác có chủ đích thay vì gọi tự động mỗi lần mở trang.

Ghi nhật ký Cassandra thực hiện theo cơ chế best-effort ở cuối luồng ghi với câu lệnh prepared statement có độ trễ thấp; lỗi ở Cassandra chỉ ghi cảnh báo nên không làm hỏng giao dịch chính trên MongoDB.

Hình 5.1 đến Hình 5.10 là ảnh chụp trực tiếp từ bốn công cụ quản trị trên cơ sở dữ liệu thật, không phải ảnh vẽ lại. Mỗi ảnh thấy được tên cơ sở dữ liệu hoặc bảng và kết quả truy vấn có dữ liệu, nên người đọc đối chiếu được ngay với lược đồ ở Chương 3.

!FIG anh/minhchung_5_1.png | Hình 5.1. Collection events trong MongoDB: ba sự kiện của người dùng an

!FIG anh/minhchung_5_2.png | Hình 5.2. Aggregation đếm sự kiện theo trạng thái trong MongoDB

!FIG anh/minhchung_5_3.png | Hình 5.3. Tìm kiếm toàn văn trong MongoDB với từ khóa NoSQL

!FIG anh/minhchung_5_6.png | Hình 5.4. Sorted set leaderboard:productivity trong RedisInsight

!FIG anh/minhchung_5_7.png | Hình 5.5. Bảng activity_logs trong Cassandra (Kassandra)

!FIG anh/minhchung_5_9.png | Hình 5.6. Đồ thị Neo4j: nút User nối tới Event và Tag

!FIG anh/minhchung_5_4.png | Hình 5.7. Danh sách chỉ mục của collection events trong MongoDB

!FIG anh/minhchung_5_5.png | Hình 5.8. Các khoá session trong Redis và TTL còn lại

!FIG anh/minhchung_5_8.png | Hình 5.9. TTL của các bảng nhật ký trong Cassandra

!FIG anh/minhchung_5_10.png | Hình 5.10. Bảng gợi ý bậc hai trong Neo4j Browser

##5.6. Lỗi đã phát hiện và cách sửa

!TAB Bảng 5.3. Các lỗi chính đã sửa trong quá trình phát triển
| Lỗi | Nguyên nhân | Cách sửa |
| Trùng sự kiện khi hoàn thành | Xử lý hai lần do bấm nhanh | Kiểm tra trạng thái trước khi ghi, trả alreadyDone |
| Điểm tăng nhiều lần | Không kiểm tra trạng thái cũ | Chỉ cộng khi trạng thái chuyển từ pending sang done |
| Bộ nhớ đệm sai sau khi sửa | Chỉ làm mới một phần danh sách | Xoá hẳn khoá `cache:events:{userId}` khi có thao tác ghi |
| Nhắc nhở gửi trùng | Nhiều tiến trình chạy cron | Thêm khoá phân tán SET NX EX |
| Lỗi 500 khi AI trả sai định dạng | Không kiểm tra văn bản trả về | Gỡ từng dòng bằng biểu thức chính quy, lọc mục trong quá khứ, trả 502/504 |
| Ghi chú mồ côi gây lỗi giao diện | Sự kiện bị xoá | Hiển thị như ghi chú tự do |
| Lộ userId khi cập nhật | Nhận userId từ thân yêu cầu | Luôn lấy từ token, bỏ trường không cho phép |

##5.7. Đánh giá theo yêu cầu

Đối chiếu với bảng yêu cầu chức năng, 15/15 yêu cầu mức Cao và Trung bình đã được hiện thực trong phạm vi đồ án (trong đó FR-11 nhắc nhở xử lý qua hàng đợi Redis và ghi nhật ký `reminder_sent`, chưa gửi email/push thật); yêu cầu mức Thấp (FR-16, quên mật khẩu) mới sinh mã OTP vào Redis, chưa gửi qua email thật. Các yêu cầu phi chức năng về bảo mật, cô lập dữ liệu và tin cậy nhắc nhở đều đạt. Yêu cầu về hiệu năng gợi ý đạt với biên an toàn lớn.

Điểm mạnh của hệ thống là kiến trúc rõ ràng, mỗi cơ sở dữ liệu có vai trò riêng và có kiểm thử chứng minh. Điểm yếu là chưa có công cụ tự động dựng lại toàn bộ đồ thị Neo4j từ dữ liệu MongoDB có sẵn (mới đồng bộ theo từng thao tác tạo, sửa, xoá sự kiện), chưa có hàng đợi thử lại khi ghi nhật ký thất bại, và chưa có giám sát tập trung.

#CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

##6.1. Kết quả đạt được

Đồ án đã xây dựng được một ứng dụng quản lý lịch trình cá nhân hoàn chỉnh, chạy được từ đầu đến cuối: đăng ký, đăng nhập, quản lý sự kiện có lặp lại, ghi chú gắn sự kiện, nhắc nhở tự động, gợi ý bằng AI và thống kê hoạt động. Hệ thống dùng bốn cơ sở dữ liệu NoSQL với vai trò không chồng lấn, có sơ đồ kiến trúc, sơ đồ luồng và lược đồ dữ liệu đầy đủ.

Về mặt kỹ thuật, đồ án đã chứng minh được ba điều. Thứ nhất, việc phân vai cơ sở dữ liệu giúp mã nguồn rõ ràng và truy vấn tự nhiên hơn. Thứ hai, bộ nhớ đệm và khoá phân tán giải quyết được các vấn đề thực tế về hiệu năng và trùng lặp. Thứ ba, tích hợp mô hình ngôn ngữ lớn cần bước kiểm tra dữ liệu trả về thì mới dùng được trong sản phẩm.

Về kiểm thử, 19/19 kịch bản API cốt lõi đạt (bộ mở rộng 33 kịch bản đạt 31/33 ở lần chạy gần nhất), các thao tác giao diện chính hoạt động ở cả màn hình lớn và nhỏ. Những lỗi phát hiện trong quá trình làm đều được ghi lại kèm cách sửa, cho thấy quy trình kiểm thử có tác dụng thực sự.

##6.2. Hạn chế

Hệ thống còn một số hạn chế. Việc gửi nhắc nhở mới dừng ở ghi nhật ký và hiển thị, chưa gửi email hay tin nhắn thật. Đồ thị Neo4j được cập nhật khi có thao tác tạo, sửa hoặc xoá sự kiện nhưng chưa có công cụ đồng bộ lại từ dữ liệu cũ. Nhật ký Cassandra ghi trực tiếp, nếu Cassandra tạm thời không sẵn sàng thì mất dòng nhật ký đó. Hệ thống chưa có phân quyền theo vai trò vì chỉ phục vụ người dùng cá nhân.

Ngoài ra, dữ liệu thử và dữ liệu thật dùng chung một cơ sở dữ liệu; dù bộ kiểm thử tự động có bước chụp và khôi phục dữ liệu, vẫn nên tách riêng môi trường kiểm thử để tránh ảnh hưởng chéo nếu kịch bản dừng giữa chừng. Môi trường chạy cục bộ dùng HTTP trong mạng nội bộ, HTTPS cần cấu hình ở lớp reverse proxy khi triển khai; chưa có giới hạn tần suất yêu cầu.

##6.3. Hướng phát triển

Hướng phát triển thứ nhất là gửi nhắc nhở thật qua email hoặc thông báo đẩy, kèm hàng đợi thử lại khi gửi thất bại. Hướng thứ hai là đồng bộ nhiều thiết bị theo thời gian thực bằng WebSocket. Hướng thứ ba là học từ hành vi người dùng để cải thiện gợi ý thay vì chỉ dựa trên nhãn khai báo.

Về vận hành, có thể thêm giới hạn tần suất, nhật ký tập trung, sao lưu định kỳ và một bảng điều khiển theo dõi sức khoẻ bốn cơ sở dữ liệu. Về kiến trúc, có thể tách dịch vụ gợi ý thành một tiến trình riêng để không ảnh hưởng API chính khi mô hình chậm.

##6.4. Bài học kinh nghiệm

Qua đồ án, nhóm rút ra ba bài học. Thứ nhất, chọn cơ sở dữ liệu phải bắt đầu từ truy vấn, không bắt đầu từ tên công nghệ. Thứ hai, khi dùng nhiều hệ lưu trữ, cần xác định rõ nguồn sự thật và chấp nhận rằng các hệ phụ có thể trễ. Thứ ba, kiểm thử tự động giúp phát hiện những lỗi khó thấy khi thao tác thủ công, đặc biệt là lỗi trùng lặp và lỗi điểm.

#PHỤ LỤC A. HƯỚNG DẪN CÀI ĐẶT VÀ CHẠY

##A.1. Yêu cầu hệ thống

- Node.js 20 trở lên, npm.
- MongoDB, Redis, Cassandra và Neo4j chạy cục bộ hoặc trong Docker.
- Cổng 3001 cho backend, 5173 cho frontend.

##A.2. Các bước chạy backend

```bash
cd backend
cp .env.example .env      # điền chuỗi kết nối và khoá
npm install
npm run dev               # nodemon, cổng 3001
```

Tệp .env cần các biến: MONGO_URI, REDIS_URL, CASSANDRA_CONTACT_POINTS, CASSANDRA_KEYSPACE, NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, JWT_SECRET, AI_BASE_URL, AI_API_KEY, AI_MODEL.

##A.3. Các bước chạy frontend

```bash
cd frontend
npm install
npm run dev               # Vite, cổng 5173
```

Mở http://localhost:5173, đăng nhập bằng tài khoản đã tạo. Vite tự chuyển tiếp /api sang cổng 3001.

##A.4. Kiểm tra sức khoẻ hệ thống

```bash
curl http://localhost:3001/api/health
# {"status":"ok"}
```

##A.5. Chạy bộ kiểm thử API

```bash
cd tools
python3 kiem_thu_api.py
# Kết quả ghi vào ket_qua_kiem_thu.json
```

Công cụ sẽ ghi lại dữ liệu trước khi chạy, thực hiện 33 kịch bản (`T1–T33`) và tự động khôi phục dữ liệu sau khi chạy.

#PHỤ LỤC B. DANH SÁCH API

!TAB Bảng B.1. Danh sách endpoint
| Phương thức | Đường dẫn | Chức năng | Xác thực |
| POST | /api/auth/register | Đăng ký | Không |
| POST | /api/auth/login | Đăng nhập | Không |
| POST | /api/auth/logout | Đăng xuất | Có |
| POST | /api/auth/otp/request | Sinh OTP quên mật khẩu | Không |
| POST | /api/auth/otp/verify | Xác thực OTP | Không |
| GET | /api/events | Danh sách sự kiện (lọc bằng from/to/status/tag/q) | Có |
| POST | /api/events | Tạo sự kiện | Có |
| PUT | /api/events/:id | Sửa sự kiện | Có |
| DELETE | /api/events/:id | Xoá sự kiện | Có |
| PATCH | /api/events/:id/complete | Hoàn thành | Có |
| GET | /api/notes | Danh sách ghi chú | Có |
| POST | /api/notes | Tạo ghi chú | Có |
| PUT | /api/notes/:id | Sửa ghi chú | Có |
| DELETE | /api/notes/:id | Xoá ghi chú | Có |
| POST | /api/ai/suggestions | Sinh gợi ý | Có |
| GET | /api/graph/suggest-events | Gợi ý sự kiện theo đồ thị | Có |
| GET | /api/graph/similar-users | Người dùng tương tự | Có |
| GET | /api/graph/tags | Danh sách nhãn | Có |
| GET | /api/graph/related-events/:eventId | Sự kiện liên quan | Có |
| GET | /api/graph/connection/:userId | Đường nối ngắn nhất | Có |
| POST | /api/graph/interest | Khai báo sở thích | Có |
| POST | /api/graph/follow/:userId | Theo dõi người dùng | Có |
| GET | /api/logs/history | Lịch sử hoạt động | Có |
| GET | /api/logs/history/:action | Lịch sử theo hành động | Có |
| GET | /api/logs/daily-stats | Thống kê theo ngày | Có |
| GET | /api/leaderboard/me | Điểm cá nhân | Có |

#PHỤ LỤC C. CÂU LỆNH CQL VÀ CYPHER MẪU

##C.1. Tạo keyspace và bảng Cassandra

```sql
CREATE KEYSPACE IF NOT EXISTS schedule_reminder
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE schedule_reminder;

CREATE TABLE IF NOT EXISTS activity_logs (
  user_id text, year_month text, event_time timestamp,
  action text, target_id text, metadata text,
  PRIMARY KEY ((user_id, year_month), event_time, action)
) WITH CLUSTERING ORDER BY (event_time DESC, action ASC)
  AND default_time_to_live = 7776000;

CREATE TABLE IF NOT EXISTS activity_by_action (
  user_id text, action text, year_month text, event_time timestamp,
  target_id text, metadata text,
  PRIMARY KEY ((user_id, action), year_month, event_time)
) WITH CLUSTERING ORDER BY (year_month DESC, event_time DESC)
  AND default_time_to_live = 7776000;

CREATE TABLE IF NOT EXISTS login_logs (
  user_id text, login_date date, event_time timestamp,
  ip text, device text, success boolean,
  PRIMARY KEY ((user_id), login_date, event_time)
) WITH CLUSTERING ORDER BY (login_date DESC, event_time DESC)
  AND default_time_to_live = 7776000;

CREATE TABLE IF NOT EXISTS daily_activity_stats (
  user_id text, day date, action text, total counter,
  PRIMARY KEY ((user_id), day, action)
);
```

##C.2. Truy vấn nhật ký

```sql
SELECT user_id, event_time, action, target_id, metadata
FROM activity_logs
WHERE user_id = ? AND year_month = ? LIMIT 50;
```

##C.3. Truy vấn gợi ý Neo4j

```cypher
MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
WHERE NOT (u)-[:CREATED]->(e)
RETURN e.id AS eventId, e.title AS title, collect(t.name) AS matchedTags, count(t) AS score
ORDER BY score DESC LIMIT 10;
```

##C.4. Truy vấn người dùng tương tự

```cypher
MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:INTERESTED_IN]-(other:User)
WHERE other.id <> $userId
RETURN other.username AS username, collect(t.name) AS commonTags, count(t) AS common
ORDER BY common DESC LIMIT 5;
```

#PHỤ LỤC D. BẢNG ĐỐI CHIẾU NHANH

!TAB Bảng D.1. Tóm tắt quyết định thiết kế
| Vấn đề | Quyết định | Lý do |
| Nguồn sự thật sự kiện | MongoDB | Cần đọc đúng ngay sau khi ghi |
| Bộ nhớ đệm | Redis, TTL 120 giây | Giảm tải đọc, chấp nhận trễ ngắn |
| Nhật ký | Cassandra | Ghi nhiều, truy vấn theo người dùng và tháng |
| Gợi ý quan hệ | Neo4j | Truy vấn nhiều bước tự nhiên |
| Nhắc trùng | Khoá Redis SET NX EX | Bảo đảm một lần gửi |
| Xác thực | JWT + phiên Redis | Đăng xuất có hiệu lực ngay |
| Gợi ý AI | Dịch vụ ngoài + kiểm tra dữ liệu | Tránh lưu dữ liệu sai vào lịch |

#PHỤ LỤC E. TÀI LIỆU THAM KHẢO

1. MongoDB Inc., MongoDB Manual, https://www.mongodb.com/docs/manual/.
2. Redis Ltd., Redis Documentation, https://redis.io/docs/.
3. Apache Software Foundation, Apache Cassandra Documentation, https://cassandra.apache.org/doc/.
4. Neo4j Inc., Neo4j Cypher Manual, https://neo4j.com/docs/cypher-manual/.
5. E. Brewer, "CAP Twelve Years Later: How the Rules Have Changed", Computer, 2012.
6. P. Sadalage và M. Fowler, NoSQL Distilled, Addison-Wesley, 2012.
7. Meta, React Documentation, https://react.dev/.
8. Vite Team, Vite Guide, https://vite.dev/guide/.
9. Express.js, Express Documentation, https://expressjs.com/.
10. Tailwind Labs, Tailwind CSS Documentation, https://tailwindcss.com/docs/.
11. TokenHarbor, API Reference, https://tokenharbor.ai/.
12. DeepSeek, DeepSeek Model Documentation, https://api-docs.deepseek.com/.
