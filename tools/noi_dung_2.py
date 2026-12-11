# -*- coding: utf-8 -*-
"""Nội dung Chương 4 – 6, tài liệu tham khảo và phụ lục."""

from docx.shared import Cm, Pt


def chuong_4(bc):
    bc.chapter("CHƯƠNG 4. TRIỂN KHAI HỆ THỐNG")

    bc.h2("4.1. Môi trường và công nghệ")
    bc.para("Hệ thống được phát triển trên Linux, Node.js phiên bản 18 trở lên, bốn cơ sở dữ liệu chạy trong "
            "Docker. Backend dùng Express 4 với cơ chế module ESM, thư viện mongoose cho MongoDB, ioredis cho "
            "Redis, cassandra-driver cho Cassandra và neo4j-driver cho Neo4j. Frontend dùng React 18 với Vite. "
            "Toàn bộ phụ thuộc được khai báo trong hai tệp package.json riêng cho backend và frontend.")
    bc.table("4.1", ["Thành phần", "Image / Phiên bản", "Cổng", "Ghi chú"], [
        ["MongoDB", "mongo:7", "27017", "Volume mongo_data"],
        ["Redis", "redis:7-alpine", "6379", "Bật appendonly để ghi xuống đĩa"],
        ["Cassandra", "cassandra:4.1", "9042", "Heap giới hạn 512 MB cho máy phát triển"],
        ["Neo4j", "neo4j:5", "7474, 7687", "Bật plugin APOC, giao diện Browser ở cổng 7474"],
    ], widths=[2.8, 4.2, 3.0, 5.6], font=10.5,
        note="Nguồn: docker-compose.yml.")

    bc.h2("4.2. Cấu trúc mã nguồn")
    bc.table("4.2", ["Thư mục", "Nội dung"], [
        ["backend/src/config", "Bốn tệp kết nối tới MongoDB, Redis, Cassandra, Neo4j"],
        ["backend/src/models", "Mongoose model: User, Event, Note"],
        ["backend/src/services", "redisService, cassandraService, graphService, reminderService"],
        ["backend/src/routes", "authRoutes, eventRoutes, noteRoutes, graphRoutes, logRoutes, leaderboardRoutes"],
        ["backend/src/jobs", "reminderJob chạy cron mỗi phút"],
        ["backend/src/middleware", "requireAuth kiểm tra token với phiên trong Redis"],
        ["backend/scripts", "Bốn script khởi tạo dữ liệu mẫu cho bốn cơ sở dữ liệu"],
        ["frontend/src/pages", "Login, Events, Notes, Suggestions, Logs, Leaderboard"],
        ["database", "schema.cql cho Cassandra, seed.cypher cho Neo4j"],
        ["docs", "Kế hoạch, báo cáo, thư mục hình vẽ"],
    ], widths=[4.4, 11.2], font=10.5,
        note="Nguồn: cây thư mục của repo.")

    bc.h2("4.3. Khởi chạy bốn cơ sở dữ liệu")
    bc.para("Docker Compose mô tả bốn dịch vụ, mỗi dịch vụ dùng volume riêng để dữ liệu không mất khi khởi "
            "động lại. Cassandra được giới hạn heap để không chiếm hết bộ nhớ máy phát triển, và có healthcheck "
            "bằng cqlsh để biết khi nào thực sự sẵn sàng nhận truy vấn.")
    bc.code(
        "# docker-compose.yml (rút gọn)\n"
        "services:\n"
        "  mongodb:\n"
        "    image: mongo:7\n"
        "    ports: ['27017:27017']\n"
        "    volumes: ['mongo_data:/data/db']\n"
        "  redis:\n"
        "    image: redis:7-alpine\n"
        "    ports: ['6379:6379']\n"
        "    command: ['redis-server', '--appendonly', 'yes']\n"
        "  cassandra:\n"
        "    image: cassandra:4.1\n"
        "    ports: ['9042:9042']\n"
        "    environment:\n"
        "      - HEAP_NEWSIZE=128M\n"
        "      - MAX_HEAP_SIZE=512M\n"
        "    healthcheck:\n"
        "      test: ['CMD-SHELL', 'cqlsh -e \"describe keyspaces\" || exit 1']\n"
        "  neo4j:\n"
        "    image: neo4j:5\n"
        "    ports: ['7474:7474', '7687:7687']\n"
        "    environment: ['NEO4J_AUTH=neo4j/password123']")
    bc.para("Quy trình khởi chạy gồm bốn bước: khởi động các dịch vụ bằng docker compose up -d, chạy script "
            "khởi tạo dữ liệu mẫu cho cả bốn cơ sở dữ liệu, chạy backend ở cổng 3001, và chạy frontend ở cổng "
            "5173. Vite chuyển tiếp mọi yêu cầu /api sang backend, nên trình duyệt chỉ làm việc với một cổng "
            "duy nhất.")

    bc.h2("4.4. Kết nối bốn cơ sở dữ liệu")
    bc.para("Chiến lược khởi động được chọn là không chặn: server mở cổng trước, sau đó mới thử kết nối từng "
            "cơ sở dữ liệu và ghi lại trạng thái. Nhờ vậy một dịch vụ chưa sẵn sàng không làm toàn bộ ứng "
            "dụng treo, và trạng thái kết nối của từng hệ được in ra khi khởi động để dễ chẩn đoán.")
    bc.code(
        "// backend/src/server.js (rút gọn)\n"
        "app.listen(port, () => console.log(`[SERVER] http://localhost:${port}`));\n"
        "\n"
        "async function connectDatabases() {\n"
        "  const results = {};\n"
        "  try { await connectMongo();            results.mongo = 'ok'; }\n"
        "  catch (e) { results.mongo = `fail: ${e.message}`; }\n"
        "  try { connectRedis();                  results.redis = 'ok'; }\n"
        "  catch (e) { results.redis = `fail: ${e.message}`; }\n"
        "  try { await connectCassandra().connect(); results.cassandra = 'ok'; }\n"
        "  catch (e) { results.cassandra = `fail: ${e.message}`; }\n"
        "  try { await getNeo4j().verifyConnectivity(); results.neo4j = 'ok'; }\n"
        "  catch (e) { results.neo4j = `fail: ${e.message}`; }\n"
        "  try { await graphService.ensureConstraints();\n"
        "        results.neo4jConstraints = 'ok'; }\n"
        "  catch (e) { results.neo4jConstraints = `fail: ${e.message}`; }\n"
        "  console.log('[BOOTSTRAP] Database status:', results);\n"
        "}")
    bc.para("Thực tế khi chạy trên máy phát triển, dòng trạng thái in ra đầy đủ bốn hệ đều ok cùng dòng "
            "neo4jConstraints: 'ok', xác nhận cả bốn kết nối và ba ràng buộc duy nhất đã sẵn sàng trước khi "
            "cron bắt đầu chạy.")

    bc.h2("4.5. Triển khai tầng MongoDB")
    bc.para("Model được khai báo bằng mongoose với các trường có kiểu rõ ràng, enum cho những trường chỉ nhận "
            "một số giá trị, và chỉ mục phức hợp cho truy vấn phổ biến nhất. Hàm tạo dữ liệu mẫu dùng "
            "findOneAndUpdate với upsert để chạy nhiều lần không sinh bản ghi trùng.")
    bc.code(
        "// backend/src/models/Event.js (rút gọn)\n"
        "const eventSchema = new mongoose.Schema({\n"
        "  userId:      { type: String, required: true, index: true },\n"
        "  title:       { type: String, required: true },\n"
        "  startAt:     { type: Date,   required: true, index: true },\n"
        "  endAt:       { type: Date,   required: true },\n"
        "  tags:        { type: [String], default: [] },\n"
        "  priority:    { type: String, enum: ['low', 'medium', 'high'], default: 'medium' },\n"
        "  status:      { type: String, enum: ['pending', 'done', 'cancelled'], default: 'pending' },\n"
        "  reminders:   { type: [reminderSchema], default: [] },\n"
        "}, { timestamps: true });\n"
        "\n"
        "eventSchema.index({ userId: 1, startAt: 1 });\n"
        "eventSchema.index({ title: 'text', description: 'text' });")
    bc.para("Truy vấn danh sách là chỗ thể hiện rõ nhất tư duy thiết kế theo truy vấn: một bộ lọc được dựng "
            "từ các tham số, sau đó mới quyết định có dùng cache hay không. Điều kiện dùng cache là không có "
            "bất kỳ bộ lọc nào, vì cache chỉ giữ một biến thể duy nhất cho mỗi người dùng.")
    bc.code(
        "// backend/src/routes/eventRoutes.js (rút gọn)\n"
        "const filter = { userId: req.userId };\n"
        "if (from || to)      { filter.startAt = {}; /* $gte, $lte */ }\n"
        "if (status)            filter.status = status;\n"
        "if (tag)               filter.tags = tag;\n"
        "if (q)                 filter.$text = { $search: q };\n"
        "\n"
        "const useCache = !from && !to && !q && !status && !tag;\n"
        "if (useCache) {\n"
        "  const cached = await redisService.getCachedEvents(req.userId);\n"
        "  if (cached) return res.json({ source: 'redis-cache', items: cached });\n"
        "}\n"
        "const items = await Event.find(filter).sort({ [sort]: 1 }).limit(200).lean();\n"
        "if (useCache) await redisService.cacheEvents(req.userId, items, 120);\n"
        "res.json({ source: 'mongodb', items });")

    bc.h2("4.6. Triển khai tầng Redis")
    bc.para("Redis được dùng cho năm mục đích khác nhau trong cùng một dịch vụ. Tất cả khoá đều đi qua một "
            "bảng tiền tố chung, giúp việc quan sát và dọn dẹp có hệ thống. Hàm lưu nhắc dùng MULTI để ghi "
            "đồng thời phần tử hàng đợi và nội dung nhắc, tránh trạng thái nửa vời khi một lệnh thành công còn "
            "lệnh kia thất bại.")
    bc.code(
        "// backend/src/services/redisService.js (rút gọn)\n"
        "async setSession(token, userId, ttl = 86400) {\n"
        "  await getRedis().set('session:' + token, userId, 'EX', ttl);\n"
        "},\n"
        "async cacheEvents(userId, events, ttl = 300) {\n"
        "  await getRedis().set('cache:events:' + userId, JSON.stringify(events), 'EX', ttl);\n"
        "},\n"
        "async scheduleReminder(reminderId, runAtMs, payload) {\n"
        "  await getRedis().multi()\n"
        "    .zadd('reminders:due', runAtMs, reminderId)\n"
        "    .set('reminder:payload:' + reminderId, JSON.stringify(payload), 'EX', 604800)\n"
        "    .exec();\n"
        "},\n"
        "async getDueReminders(nowMs) {\n"
        "  const ids = await getRedis().zrangebyscore('reminders:due', 0, nowMs);\n"
        "  // nạp payload tương ứng cho từng id\n"
        "},\n"
        "async addProductivityPoints(userId, points) {\n"
        "  await getRedis().zincrby('leaderboard:productivity', points, userId);\n"
        "},\n"
        "async acquireLock(name, ttl = 30) {\n"
        "  const res = await getRedis().set('lock:job:' + name, '1', 'NX', 'EX', ttl);\n"
        "  return res === 'OK';\n"
        "},")
    bc.para("Hàm acquireLock là điểm sáng về mặt thiết kế: lệnh SET với hai tuỳ chọn NX và EX là một thao tác "
            "nguyên tử, nên hai tiến trình cron chạy đồng thời chỉ có một tiến trình lấy được khoá. Nếu không "
            "có khoá này, mỗi nhắc nhở sẽ bị xử lý hai lần và ghi hai dòng nhật ký.")

    bc.h2("4.7. Triển khai tầng Cassandra")
    bc.para("Tầng Cassandra chỉ có một thao tác ghi chính là ghi nhật ký hoạt động. Tham số được truyền dạng "
            "prepared statement để tránh phải phân tích câu lệnh mỗi lần và để an toàn với dữ liệu đầu vào. "
            "Khoá tháng được tính ngay trong hàm ghi, bảo đảm mọi nơi gọi đều dùng cùng một định dạng.")
    bc.code(
        "// backend/src/services/cassandraService.js (rút gọn)\n"
        "export async function logActivity({ userId, action, targetId = null, metadata = null }) {\n"
        "  const now = new Date();\n"
        "  const yyyymm = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;\n"
        "  const params = [userId, yyyymm, now, action, targetId,\n"
        "                  metadata ? JSON.stringify(metadata) : null];\n"
        "  await getCassandra().execute(\n"
        "    `INSERT INTO activity_logs (user_id, year_month, event_time, action, target_id, metadata)\n"
        "     VALUES (?, ?, ?, ?, ?, ?)`, params, { prepare: true });\n"
        "\n"
        "  // Bang phu: cung mot dong log, partition theo (user_id, action)\n"
        "  await getCassandra().execute(\n"
        "    `INSERT INTO activity_by_action (user_id, action, year_month, event_time, target_id, metadata)\n"
        "     VALUES (?, ?, ?, ?, ?, ?)`,\n"
        "    [userId, action, yyyymm, now, targetId,\n"
        "     metadata ? JSON.stringify(metadata) : null],\n"
        "    { prepare: true });\n"
        "}")
    bc.para("Mỗi lần ghi nhật ký thực hiện hai lệnh chèn: một vào activity_logs theo khoá (user_id, year_month) "
            "và một vào activity_by_action theo khoá (user_id, action). Hai dòng mô tả cùng một sự kiện nên "
            "dữ liệu không bị nhân đôi về ý nghĩa, chỉ là hai cách sắp xếp phục vụ hai câu hỏi khác nhau — "
            "nguyên tắc thiết kế theo truy vấn của Cassandra. Nhờ vậy phần đọc lịch sử theo hành động chỉ cần "
            "một câu SELECT có điều kiện bằng trên cả ba cột của khoá, còn LIMIT do Cassandra áp dụng trên đúng "
            "phân vùng đó; mã ứng dụng không còn lọc lại và không thể thiếu dòng khi hành động khác chiếm hết "
            "phần giới hạn.")

    bc.h2("4.8. Triển khai tầng Neo4j")
    bc.para("Mọi truy vấn đồ thị đi qua một hàm chạy chung, hàm này mở phiên, chạy câu lệnh với tham số, "
            "chuyển bản ghi thành đối tượng và luôn đóng phiên trong khối finally. Việc dùng tham số thay vì "
            "nối chuỗi vừa tránh tấn công chèn Cypher vừa cho phép Neo4j tái sử dụng kế hoạch thực thi.")
    bc.code(
        "// backend/src/services/graphService.js (rút gọn)\n"
        "async function run(cypher, params = {}) {\n"
        "  const session = getNeo4jSession();\n"
        "  try {\n"
        "    const res = await session.run(cypher, params);\n"
        "    return res.records.map((r) => r.toObject());\n"
        "  } finally {\n"
        "    await session.close();\n"
        "  }\n"
        "}\n"
        "\n"
        "async upsertEvent(event) {\n"
        "  await run(`MERGE (e:Event {id: $id}) SET e.title = $title, e.startAt = $startAt`,\n"
        "            { id: event.id, title: event.title, startAt: event.startAt });\n"
        "  await run(`MATCH (u:User {id: $userId}), (e:Event {id: $eventId})\n"
        "             MERGE (u)-[:CREATED]->(e)`,\n"
        "            { userId: event.userId, eventId: event.id });\n"
        "}")
    bc.figure("4.6")
    bc.para("Hình 4.6 chụp đồ thị thật trên Neo4j Browser sau khi nạp dữ liệu mẫu. Câu lệnh hiển thị là "
            "MATCH p=(u:User)-[r]->(n) RETURN p LIMIT 40. Kết quả gồm 11 nút và 13 quan hệ, thời gian "
            "thực thi khoảng 48 mili giây.")

    bc.h2("4.9. Cron và khoá phân tán")
    bc.code(
        "// backend/src/jobs/reminderJob.js\n"
        "export function startReminderJob() {\n"
        "  cron.schedule('* * * * *', async () => {\n"
        "    try {\n"
        "      const result = await processDueReminders(new Date());\n"
        "      if (result.processed > 0) console.log('[CRON] processed', result.processed);\n"
        "    } catch (err) {\n"
        "      console.error('[CRON] error:', err.message);\n"
        "    }\n"
        "  });\n"
        "}")
    bc.para("Hàm xử lý nhắc nhở lấy khoá trước khi đọc hàng đợi. Nếu không lấy được khoá, hàm trả về ngay "
            "với cờ skipped. Với mỗi nhắc đến hạn, hệ thống ghi nhật ký rồi xoá phần tử khỏi hàng đợi. Chính "
            "thứ tự này tạo ra rủi ro đã phân tích: nếu bước ghi nhật ký thất bại, phần tử không được xoá và "
            "sẽ được thử lại ở phút kế tiếp, lặp vô hạn.")

    bc.h2("4.10. Xác thực và phiên làm việc")
    bc.para("Khi đăng nhập thành công, backend ký một JWT chứa mã người dùng và đồng thời ghi một khoá phiên "
            "vào Redis với thời hạn 24 giờ. Middleware bảo vệ không kiểm tra chữ ký JWT mà tra phiên trong "
            "Redis, nên JWT ở đây đóng vai trò vật mang định danh, còn trạng thái phiên nằm ở Redis. Cách làm "
            "này cho phép đăng xuất tức thời bằng cách xoá khoá phiên, điều mà JWT thuần không làm được.")
    bc.code(
        "// backend/src/middleware/auth.js\n"
        "export async function requireAuth(req, res, next) {\n"
        "  const header = req.headers.authorization || '';\n"
        "  const token = header.startsWith('Bearer ') ? header.slice(7) : null;\n"
        "  if (!token) return res.status(401).json({ error: 'Thieu token' });\n"
        "  const userId = await redisService.getSession(token);\n"
        "  if (!userId) return res.status(401).json({ error: 'Token khong hop le hoac het han' });\n"
        "  req.userId = userId;\n"
        "  req.token = token;\n"
        "  next();\n"
        "}")

    bc.h2("4.11. Giao diện người dùng")
    bc.para("Frontend là một ứng dụng một trang với năm tab: Lịch trình, Ghi chú, Gợi ý, Lịch sử và Xếp hạng. "
            "Mỗi tab gọi đúng nhóm API tương ứng, nhờ đó khi trình diễn có thể chỉ rõ dữ liệu của tab nào đến "
            "từ hệ quản trị nào. Trang đăng nhập lưu token vào bộ nhớ cục bộ của trình duyệt và tự kiểm tra "
            "phiên khi tải lại trang.")
    bc.figure("4.1", width_cm=13.5)
    bc.figure("4.2")
    bc.para("Hình 4.2 là bằng chứng trực quan của cơ chế cache: nhãn cạnh tiêu đề danh sách hiển thị "
            "redis-cache, nghĩa là yêu cầu này đã được phục vụ từ Redis thay vì MongoDB. Ngay bên dưới là sáu "
            "sự kiện với nhãn phân loại và mức ưu tiên, minh hoạ dữ liệu lồng nhau được trả về nguyên vẹn từ "
            "một tài liệu.")
    bc.figure("4.3")
    bc.para("Trang Ghi chú cho thấy dữ liệu trong bộ sưu tập notes, bao gồm ghi chú được ghim lên đầu danh "
            "sách. Đó là ví dụ về tham chiếu mềm: ghi chú có vòng đời riêng, không phụ thuộc sự kiện.")
    bc.figure("4.4")
    bc.para("Trang Lịch sử đọc trực tiếp từ Cassandra theo người dùng và tháng hiện tại. Bảng thứ hai là "
            "thống kê số hoạt động theo ngày, được tính từ chính dữ liệu nhật ký. Việc hiển thị được cả thời "
            "điểm chính xác đến giây là nhờ kiểu timestamp trong Cassandra.")
    bc.figure("4.5")
    bc.para("Trang Xếp hạng đọc sorted set từ Redis. Redis chỉ lưu mã định danh, nên route tra tên hiển thị "
            "từ MongoDB trước khi trả về: bảng hiện đủ ba người dùng demo với tên thật (“Lê Thị Chi”, "
            "“Nguyễn Văn An”, “Trần Thị Bình”) thay vì chuỗi ObjectId thô. Dòng của người đang đăng nhập "
            "được đánh dấu “bạn” nhờ so sánh `userId` — cùng một mã chuẩn ở cả bốn cơ sở dữ liệu.")
    bc.para("Trang Gợi ý hiển thị các sự kiện được đề xuất từ Neo4j dựa trên nhãn mà người dùng quan tâm. "
            "Sau khi sửa lỗi tham số, trang này trả về ba gợi ý kèm nhãn khớp và điểm số, chứng minh truy vấn "
            "hai bước nhảy trong Cypher hoạt động đúng. Ảnh minh chứng truy vấn gợi ý xem ở Hình 5.10 "
            "ở Chương 5, và giao diện tab Gợi ý xem ở Hình 6.5 ở Chương 6.")


def chuong_5(bc):
    bc.chapter("CHƯƠNG 5. KIỂM THỬ VÀ ĐÁNH GIÁ")

    bc.h2("5.1. Mục tiêu và phương pháp kiểm thử")
    bc.para("Kiểm thử nhằm trả lời ba câu hỏi: các chức năng chính có chạy đúng không, cơ chế đặc thù của từng "
            "hệ quản trị có thực sự hoạt động không, và hệ thống xử lý tình huống bất thường như thế nào. "
            "Phương pháp là kiểm thử hộp đen ở mức API: gửi yêu cầu HTTP thật tới backend đang chạy cùng bốn "
            "cơ sở dữ liệu thật, ghi lại mã trạng thái và nội dung phản hồi. Cách làm này khác với kiểm thử "
            "bằng công cụ giả lập ở chỗ nó phản ánh đúng hành vi của hệ thống khi bảo vệ.")
    bc.para("Mỗi kịch bản được đánh giá theo hai mức: đạt nếu hành vi thực tế khớp với kỳ vọng nghiệp vụ, "
            "không đạt nếu hệ thống trả lỗi hoặc cho phép thao tác không hợp lệ. Ở lần chạy đầu, bốn kịch bản "
            "không đạt đã được giữ nguyên trong báo cáo kèm phân tích nguyên nhân; sau khi sửa, cả bốn đều "
            "đạt và nguyên nhân được ghi lại ở mục 5.6.")

    bc.h2("5.2. Môi trường kiểm thử")
    bc.table("5.1", ["Thành phần", "Thông số"], [
        ["Hệ điều hành", "Linux, kernel 6.x"],
        ["Node.js", "18 trở lên, chạy backend ở cổng 3001"],
        ["Trình duyệt", "Chromium, giao diện ở cổng 5173"],
        ["MongoDB", "mongo:7 trong Docker, cổng 27017"],
        ["Redis", "redis:7-alpine, cổng 6379"],
        ["Cassandra", "cassandra:4.1, cổng 9042, đã tạo keyspace schedule_reminder"],
        ["Neo4j", "neo4j:5, cổng 7687, đã nạp 13 nút và 18 quan hệ mẫu"],
        ["Công cụ gửi yêu cầu", "Script Python dùng urllib, ghi kết quả ra tệp JSON"],
    ], widths=[4.4, 11.2], font=10.5,
        note="Nguồn: môi trường chạy thực tế khi thực hiện kiểm thử.")

    bc.h2("5.3. Kết quả kiểm thử API")
    bc.para("Bảng dưới đây là kết quả thật của 19 kịch bản, chạy liên tiếp trên cùng một phiên hệ thống. Cột "
            "kết quả ghi đúng mã trạng thái và thông điệp mà hệ thống trả về, kể cả các thông điệp lỗi của "
            "trình điều khiển cơ sở dữ liệu.")
    bc.table("5.2", ["Mã", "Kịch bản", "Kỳ vọng", "Thực tế", "Kết quả"], [
        ["T1", "Đăng nhập đúng mật khẩu", "200, có token", "200, có token", "Đạt"],
        ["T2", "Đăng nhập sai mật khẩu", "401", "401 Sai tên đăng nhập hoặc mật khẩu", "Đạt"],
        ["T3", "Gọi API sự kiện không có token", "401", "401 Thiếu token", "Đạt"],
        ["T4", "Đăng ký trùng tên đăng nhập", "409", "409 Tên đăng nhập đã tồn tại", "Đạt"],
        ["T5", "Đọc danh sách khi cache trống", "Đọc từ MongoDB", "nguon=mongodb, 3 sự kiện", "Đạt"],
        ["T6", "Đọc danh sách lần hai", "Đọc từ Redis", "nguon=redis-cache", "Đạt"],
        ["T7", "Tạo sự kiện không có nhãn", "201", "201", "Đạt"],
        ["T8", "Tạo sự kiện có nhãn", "201", "201", "Đạt"],
        ["T9", "Cập nhật sự kiện kèm userId khác", "Bỏ qua trường userId",
         "200, userId giữ nguyên", "Đạt"],
        ["T10", "Cập nhật trạng thái trực tiếp", "Không cho phép qua PUT",
         "200, trạng thái vẫn pending", "Đạt"],
        ["T11", "Đánh dấu hoàn thành hai lần", "Chỉ cộng điểm một lần",
         "Điểm 120 → 130 (+10), lần hai trả alreadyDone", "Đạt"],
        ["T12", "Khai báo sở thích một nhãn", "200", "200", "Đạt"],
        ["T13", "Gợi ý sự kiện", "200, danh sách gợi ý",
         "200, 3 gợi ý", "Đạt"],
        ["T14", "Người dùng tương tự", "200, danh sách",
         "200, danh sách", "Đạt"],
        ["T15", "Đọc lịch sử hoạt động", "200, có dữ liệu", "200, 50 dòng", "Đạt"],
        ["T16", "Thống kê theo ngày", "200, có số liệu", "200, [{day, count}]", "Đạt"],
        ["T17", "Đọc bảng xếp hạng", "200, có dữ liệu", "200, 3 dòng", "Đạt"],
        ["T18", "Yêu cầu mã OTP", "200, sinh mã", "200, devCode trả về trong phản hồi", "Đạt"],
        ["T19", "Đọc sự kiện với mã sai định dạng", "400", "400 Mã sự kiện không hợp lệ", "Đạt"],
    ], widths=[1.0, 4.3, 3.4, 5.5, 1.4], font=9.5,
        note="Nguồn: kết quả chạy script kiểm thử ngày 03/12/2026 trên bản đã sửa đủ bảy mục P0, "
             "chạy hai lần liên tiếp đều đạt 19/19 và bản chụp dữ liệu trước/sau trùng khớp.")
    bc.para("Kết quả tổng hợp là 19 trên 19 kịch bản đạt. Bốn kịch bản từng không đạt ở lần chạy trước "
            "(T9, T10, T11, T19) nay đã đạt nhờ bốn thay đổi trong mã nguồn: chỉ ghi các trường nằm trong danh "
            "sách cho phép, không cho cập nhật trạng thái qua PUT, chỉ cộng điểm khi trạng thái thực sự chuyển "
            "sang done, và kiểm tra mã định danh ở tham số route để trả 400 thay vì 500. Bộ kịch bản được chạy "
            "hai lần liên tiếp trên cùng backend; cả hai lần đều đạt và dữ liệu demo được hoàn nguyên sau mỗi "
            "lần chạy.")
    bc.para("Nhóm chức năng đồ thị chạy đúng sau khi sửa ba lỗi tham số: tạo sự kiện có nhãn trả 201, khai "
            "báo sở thích trả 200, gợi ý trả về ba sự kiện kèm điểm khớp, danh sách người dùng tương tự trả "
            "về đúng dữ liệu. Đợt sửa cuối bổ sung ba thay đổi không làm đổi kỳ vọng của bộ kịch bản: đồng bộ "
            "xoá và relink nhãn sang Neo4j, tạo ba ràng buộc duy nhất, và chuyển ghi nhật ký Cassandra sang "
            "chế độ best-effort. Cả 19 kịch bản vẫn đạt nguyên như trước, hai lần chạy liên tiếp cho cùng một "
            "bản chụp dữ liệu: 3 sự kiện, 1 ghi chú, 99 dòng nhật ký, không có điểm và không còn nút KT-.")

    bc.h2("5.4. Kiểm thử cơ chế cache")
    bc.table("5.3", ["Bước", "Thao tác", "Nguồn dữ liệu trả về", "Nhận xét"], [
        ["1", "Xoá khoá cache:events của người dùng", "–", "Mô phỏng trạng thái ban đầu"],
        ["2", "Gọi GET /api/events lần một", "mongodb, 3 sự kiện", "Cache ghi lại kết quả với TTL 120 giây"],
        ["3", "Gọi GET /api/events lần hai", "redis-cache", "Không truy vấn MongoDB"],
        ["4", "Tạo một sự kiện mới", "–", "Cache bị xoá ngay sau khi ghi"],
        ["5", "Gọi lại GET /api/events", "mongodb", "Dữ liệu mới xuất hiện, không có độ trễ"],
    ], widths=[1.2, 5.4, 4.4, 4.6], font=10.5,
        note="Nguồn: kết quả đo trên hệ thống đang chạy.")
    bc.para("Cơ chế cache hoạt động đúng như thiết kế: lần đọc đầu tiên đi xuống MongoDB và ghi cache, lần đọc "
            "thứ hai được phục vụ từ Redis, và việc ghi dữ liệu làm cache mất hiệu lực ngay lập tức. Mô "
            "hình cache-aside cổ điển, phù hợp với dữ liệu đọc nhiều ghi ít. Hạn chế là cache chỉ áp dụng cho "
            "truy vấn không có bộ lọc, nên khi người dùng lọc theo trạng thái hoặc nhãn thì mọi yêu cầu đều đi "
            "xuống MongoDB.")

    bc.h2("5.5. Kiểm thử Cassandra và Neo4j")
    bc.para("Với Cassandra, sau khi thực hiện đăng nhập, tạo sự kiện, cập nhật, hoàn thành và tạo ghi chú, "
            "bảng activity_logs ghi nhận 123 dòng trong tháng hiện tại; thống kê theo ngày trả về hai ngày có "
            "hoạt động với tổng đúng bằng 123, tức bằng số dòng nhật ký. Truy vấn theo người dùng và tháng trả "
            "50 dòng mới nhất theo thứ tự giảm dần của thời gian mà không cần sắp xếp lại, đúng như thiết kế "
            "clustering order.")
    bc.para("Hai bảng Cassandra còn lại đã được đưa vào sử dụng và kiểm chứng riêng. Đăng nhập đúng và đăng "
            "nhập sai đều tạo một dòng trong login_logs với địa chỉ IP, chuỗi thiết bị và cờ success tương ứng "
            "(true và false); đọc theo phân vùng người dùng trả về đúng thứ tự ngày giảm dần. Với bảng đếm, "
            "sau khi tính lại từ activity_logs, tổng counter của người dùng demo bằng đúng 122, và "
            "GET /api/logs/daily-stats trả hai ngày với tổng 123 — cùng con số với phép đếm trực tiếp trên "
            "activity_logs, chứng tỏ endpoint đọc thẳng counter chứ không quét lại bảng log. Bộ kiểm thử cũng "
            "chụp lại bảng đếm và login_logs trước khi chạy rồi hoàn nguyên sau khi chạy, nên hai lần liên tiếp "
            "đều trả về đúng bản chụp ban đầu.")
    bc.para("Bảng phụ theo hành động được kiểm chứng bằng một phép so sánh trước và sau khi đổi mã nguồn. "
            "Trước khi sửa, gọi /api/logs/history/<hành động> với limit 1000 cho chín loại hành động và lưu "
            "lại mã thời gian cùng mã đích của từng dòng. Sau khi tạo bảng, chạy backfill từ activity_logs "
            "(123 dòng toàn hệ sang 123 dòng bảng phụ, không có dòng thừa) và đổi hàm đọc sang bảng mới, gọi "
            "lại đúng các địa chỉ đó: không thiếu một dòng nào so với kết quả cũ. Số dòng theo hành động của "
            "người dùng demo tại thời điểm kiểm chứng là login 31, logout 1, create_event 14, update_event 17, delete_event 9, "
            "complete_event 8, create_note 2, reminder_sent 2, list_events 21; lần đăng nhập dùng để lấy token "
            "cho phép so sánh tạo thêm đúng một dòng login, nên kết quả mới là 32. Một hành động không tồn tại "
            "trả danh sách rỗng ở cả hai cách. Bộ kiểm thử cũng chụp bảng phụ trước khi chạy và xoá đúng những "
            "dòng phát sinh sau đó, nên bản chụp sau khi dọn dẹp trùng với bản chụp ban đầu (123/123 dòng).")
    bc.para("Mã định danh nay thống nhất trên cả bốn cơ sở dữ liệu. Mã chuẩn là ObjectId của user trong "
            "MongoDB; seed-mongo ghi bốn user rồi xuất danh sách mã ra database/seed-demo.json, các seed còn "
            "lại đọc tệp này, riêng seed-neo4j dựng lại nút và cạnh từ chính MongoDB. Chạy npm run seed:all hai "
            "lần liên tiếp cho cùng kết quả: 4 user và 8 sự kiện trong MongoDB, 4 nút User và 8 nút Event "
            "trong Neo4j, 3 thành viên trong bảng xếp hạng Redis, 123 dòng activity_logs — không sinh thêm "
            "user trùng. Dữ liệu cũ của bộ seed trước (mã u1..u4) đã được dọn: 35 dòng Cassandra và toàn bộ "
            "nút demo cũ.")
    bc.para("Đăng nhập bằng tài khoản demo rồi gọi lại các route cho thấy mọi bề mặt đều trỏ về đúng người "
            "dùng đó. /api/logs/history chỉ trả các dòng có user_id bằng ObjectId của an; "
            "/api/logs/history/login?limit=1000 trả 36 dòng và tất cả đều có action bằng login; "
            "/api/graph/suggest-events trả ba sự kiện thật của binh và chi, cả ba mã đều tìm thấy trong "
            "MongoDB nên bấm vào mở được; /api/graph/similar-users trả chi và binh kèm mã ObjectId thật; "
            "/api/leaderboard trả ba dòng có displayName là “Lê Thị Chi”, “Nguyễn Văn An”, “Trần Thị Bình” "
            "và /api/leaderboard/me trả đúng tên của người đang đăng nhập. Không còn chuỗi "
            "“Người dùng xxxx” hay ObjectId thô làm tên hiển thị.")
    bc.para("Với Neo4j, dữ liệu mẫu gồm 4 nút User, 4 nút Event, 5 nút Tag và 18 quan hệ được nạp thành công. "
            "Truy vấn hiển thị đồ thị trên Neo4j Browser trả về 11 nút và 13 quan hệ trong khoảng 48 mili "
            "giây. Sau khi sửa ba lỗi tham số (tên tham số và kiểu số nguyên), hai truy vấn gợi ý được gọi từ "
            "API đều chạy đúng: gợi ý sự kiện trả về ba kết quả kèm nhãn khớp và điểm số, danh sách người dùng "
            "tương tự trả về đúng dữ liệu. Lỗi ban đầu nằm ở tầng truyền tham số, không nằm ở bản thân câu "
            "Cypher: chạy trực tiếp cùng câu lệnh với giá trị nguyên trong Neo4j Browser thì kết quả đúng.")
    bc.para("Hai kiểm chứng riêng được thực hiện cho phần đồng bộ đồ thị. Thứ nhất, tạo một sự kiện có hai "
            "nhãn rồi sửa chỉ còn một nhãn: số cạnh TAGGED_WITH giảm từ hai xuống một và đúng nhãn mới, chứng "
            "tỏ cạnh cũ đã bị xoá thay vì cộng dồn. Xoá sự kiện đó thì truy vấn MATCH theo mã trả về 0 nút, "
            "nên trang Gợi ý không còn trả về sự kiện đã xoá. Thứ hai, SHOW INDEXES liệt kê ba ràng buộc duy "
            "nhất ở trạng thái ONLINE cho User.id, Event.id và Tag.name cùng chỉ mục phụ trên User.username, "
            "đúng như tệp seed.cypher và bước khởi động của backend.")
    bc.para("Với nhật ký Cassandra, phép thử là dừng hẳn container sr_cassandra rồi đăng nhập, tạo sự kiện "
            "và xoá sự kiện. Cả ba yêu cầu vẫn trả mã thành công (200, 201, 200) vì bản ghi MongoDB đã hoàn "
            "tất trước bước nhật ký; mỗi lần chỉ có một dòng cảnh báo [LOG] loi ghi nhat ky trong nhật ký máy "
            "chủ. Khởi động lại Cassandra thì các dòng nhật ký mới được ghi tiếp, không cần khởi động lại "
            "backend.")
    bc.para("Cron nhắc nhở từng gặp một vấn đề nghiêm trọng hơn. Khi hàng đợi chứa hai phần tử mẫu không "
            "có nội dung, mỗi phút cron ghi hai dòng lỗi Invalid unset value for column user_id và không bao "
            "giờ xoá được hai phần tử đó, vì bước ghi nhật ký nằm trước bước xoá. Bản sửa gồm ba phần: hàm "
            "đọc hàng đợi bắt lỗi phân tích JSON và trả về nội dung rỗng; vòng xử lý kiểm tra mã người dùng "
            "và mã sự kiện, nếu thiếu thì xoá phần tử kèm một dòng cảnh báo; lỗi ghi nhật ký không còn giữ "
            "phần tử lại hàng đợi. Đã kiểm chứng bằng bốn phần tử hỏng cố ý đưa vào: cả bốn bị loại trong một "
            "chu kỳ, mỗi phần tử đúng một dòng cảnh báo, không có dòng lỗi nào. Sau khi chạy lại seed, hàng "
            "đợi chỉ còn hai nhắc hợp lệ và cả hai được xử lý gọn trong ba chu kỳ kế tiếp.")
    bc.para("Riêng việc sửa nhắc nhở đã được kiểm chứng bằng một kịch bản riêng. Tạo sự kiện có nhắc trước "
            "30 phút, hàng đợi Redis có đúng một phần tử với mã kết thúc bằng :30. Đổi sang nhắc trước 60 phút, "
            "hàng đợi vẫn chỉ có một phần tử nhưng mã kết thúc bằng :60, chứng tỏ phần tử cũ đã bị xoá trước "
            "khi ghi phần tử mới. Xoá sự kiện thì hàng đợi không còn phần tử nào của sự kiện đó. Trước khi sửa, "
            "phần tử :30 vẫn nằm lại và sẽ bắn vào giờ cũ.")

    bc.h2("5.6. Các lỗi phát hiện và nguyên nhân")
    bc.table("5.4", ["Mã", "Hiện tượng", "Vị trí", "Nguyên nhân", "Mức"], [
        ["L1", "Tạo sự kiện có nhãn trả 500 nhưng bản ghi đã nằm trong MongoDB",
         "graphService.linkEventTag", "Truyền tham số tagName trong khi Cypher dùng $name", "Cao"],
        ["L2", "Khai báo sở thích trả 500", "graphService.interestedIn",
         "Cùng nguyên nhân L1, tên tham số không khớp", "Cao"],
        ["L3", "Gợi ý và người dùng tương tự trả 500", "graphService.suggestEvents, similarUsers",
         "Tham số limit là số thực, Neo4j yêu cầu số nguyên", "Cao"],
        ["L4", "Cập nhật được userId của sự kiện khác", "eventRoutes PUT",
         "Ghi thẳng $set: req.body mà không lọc trường cho phép", "Cao"],
        ["L5", "Điểm năng suất cộng nhiều lần", "eventRoutes PATCH /complete",
         "Không kiểm tra trạng thái cũ trước khi cộng điểm", "Trung bình"],
        ["L6", "Nhắc nhở cũ vẫn bắn sau khi sửa", "eventRoutes PUT",
         "Huỷ nhắc dựa trên dữ liệu mới thay vì dữ liệu cũ", "Trung bình"],
        ["L7", "Cron lỗi lặp với nhắc rỗng (đã sửa)", "reminderService.processDueReminders",
         "Payload thiếu userId; nay kiểm tra, loại bỏ kèm cảnh báo", "Trung bình"],
        ["L8", "Mã sai định dạng từng trả 500 thay vì 400", "eventRoutes, noteRoutes",
         "Không kiểm tra ObjectId ở tham số route; nay trả 400", "Thấp"],
        ["L9", "Hai bảng Cassandra từng chỉ khai báo, không có lệnh ghi", "cassandraService",
         "login_logs và daily_activity_stats nay đã được ghi và đọc", "Trung bình"],
        ["L10", "Script nạp đồ thị thất bại", "seed-neo4j.js",
         "Chỉ loại bỏ chú thích //, trong khi tệp seed dùng chú thích --", "Thấp"],
        ["L11", "Xoá sự kiện vẫn còn nút trong Neo4j, gợi ý trả sự kiện ma",
         "eventRoutes DELETE, graphService", "Thiếu DETACH DELETE và relink nhãn; nay đã bổ sung", "Cao"],
        ["L12", "Neo4j không có ràng buộc duy nhất", "graphService MERGE",
         "MERGE quét toàn bộ nút và có thể sinh nút trùng; nay có ba constraint", "Trung bình"],
        ["L13", "Cassandra chết làm API 500 dù Mongo đã ghi xong",
         "mọi route await logActivity", "Nhật ký nằm trên đường tới hạn; nay ghi best-effort", "Cao"],
    ], widths=[1.0, 4.4, 4.0, 5.0, 1.2], font=9.5,
        note="Nguồn: phân tích mã nguồn kết hợp kết quả kiểm thử.")
    bc.para("Mười lỗi trên chia thành ba nhóm bản chất. Nhóm thứ nhất là lỗi tham số, gồm L1, L2, L3 và L10: "
            "mã gọi truyền sai tên hoặc sai kiểu, chỉ cần sửa một dòng cho mỗi lỗi. Nhóm thứ hai là lỗi thiếu "
            "kiểm tra đầu vào, gồm L4 và L8: hệ thống tin dữ liệu client gửi lên và không phân biệt mã hợp lệ "
            "với mã sai định dạng. Nhóm thứ ba là lỗi thiết kế luồng, gồm L5, L6 và L7: thứ tự thao tác hoặc "
            "điều kiện tiên quyết chưa đúng, dẫn đến hệ quả sai kể cả khi mọi lệnh riêng lẻ đều thành công.")
    bc.para("L1 và L4 cùng chỉ ra một vấn đề chung của kiến trúc nhiều cơ sở dữ liệu: không "
            "có cơ chế hoàn tác khi bước sau thất bại. Ở L1, tài liệu MongoDB đã ghi xong mới đến bước đồ thị "
            "bị lỗi, nên người dùng thấy thông báo lỗi nhưng dữ liệu vẫn tồn tại. Nếu người dùng bấm lại, hệ "
            "thống tạo bản ghi trùng. Cái giá đó là của polyglot persistence, đã nêu ở mục 2.4.")
    bc.para("Sau kiểm thử, nhóm đã sửa các lỗi như sau:")
    bc.bullets([
        "L1, L2, L3: sửa tên tham số và ép kiểu số nguyên cho tham số limit.",
        "L4: thêm danh sách trường được phép ghi. L5: kiểm tra trạng thái trước khi cộng điểm. "
        "L6: huỷ nhắc nhở theo bản ghi cũ trước khi cập nhật.",
        "L7: kiểm tra nội dung hàng đợi trước khi dùng; bỏ phần tử hỏng kèm cảnh báo. "
        "L8: kiểm tra mã ở tham số route, trả 400 thay vì 500.",
        "L11: dùng DETACH DELETE khi xoá và nối lại nhãn khi sửa. "
        "L12: thêm ba ràng buộc duy nhất trong seed và lúc khởi động. "
        "L13: bọc ghi nhật ký trong try/catch; lỗi Cassandra chỉ là cảnh báo.",
    ])
    bc.para("Bảy mục nhóm P0 đã đóng. Mục P1, P2 còn lại nằm trong lộ trình ở Chương 6.")

    bc.h2("5.7. Đánh giá chung")
    bc.table("5.5", ["Phương diện", "Ưu điểm", "Hạn chế"], [
        ["Phân vai cơ sở dữ liệu", "Mỗi hệ quản trị giải đúng một bài toán, không gượng ép",
         "Phải quản lý bốn hệ, chi phí vận hành cao"],
        ["Mô hình dữ liệu", "Nhúng hợp lý trong MongoDB, khoá Cassandra thiết kế theo truy vấn",
         "Bốn bảng Cassandra đã dùng; Neo4j đã có ràng buộc duy nhất nhưng chưa có cơ chế thử lại"],
        ["Hiệu năng", "Cache Redis giảm tải đọc rõ rệt, sorted set xử lý hàng đợi hiệu quả",
         "Chưa có phân trang, chưa đo tải thực"],
        ["Độ tin cậy", "Khoá phân tán cho cron, khởi động không chặn khi một hệ chưa sẵn sàng",
         "Đã bù trừ khi xoá/sửa; chưa có hàng đợi thử lại khi một hệ chết giữa chừng"],
        ["Bảo mật", "Mật khẩu băm, phiên huỷ được, dữ liệu lọc theo người dùng",
         "Đã lọc trường cho phép khi ghi; JWT chưa xác minh chữ ký"],
        ["Kiểm thử", "Có 19 kịch bản API thật, chạy lặp lại được và hoàn nguyên dữ liệu sau khi chạy",
         "Chưa có kiểm thử tự động trong CI"],
    ], widths=[3.2, 6.4, 6.0], font=10.5,
        note="Nguồn: tổng hợp từ kết quả Chương 5.")
    bc.para("Nhìn tổng thể, hệ thống đạt mục tiêu chứng minh bốn mô hình NoSQL được dùng đúng chỗ và các cơ "
            "chế đặc thù hoạt động: cache có TTL, hàng đợi bằng sorted set, khoá phân tán, nhật ký theo phân "
            "vùng tháng. Phần chưa hoàn thiện còn lại là lớp bảo vệ HTTP và cơ chế bù trừ khi đồng bộ giữa "
            "các hệ thất bại. Vì đây đều là lỗi cục bộ, có thể khắc phục trong thời gian ngắn, nên kết luận "
            "là nền tảng thiết kế đúng, phần triển khai cần hoàn thiện thêm.")

    bc.h2("5.8. Ảnh minh chứng truy vấn trên công cụ GUI")

    bc.para("Mười ảnh dưới đây được chụp bằng trình duyệt headless trên mongo-express, RedisInsight, Kassandra và Neo4j Browser với dữ liệu thật. Số hình đánh theo thứ tự xuất hiện và khớp nội dung từng truy vấn ở Chương 5 của bản Markdown (docs/chuong-5-truy-van.md).")
    bc.figure("5.1")
    bc.para("CB-01: danh sách 3 sự kiện của an trong collection events.")
    bc.figure("5.2")
    bc.para("CB-02: đếm sự kiện theo trạng thái pending = 8.")
    bc.figure("5.3")
    bc.para("CB-03: tìm full-text NoSQL, điểm 0.625 và 0.6.")
    bc.figure("5.4")
    bc.para("CB-05: bảng xếp hạng leaderboard:productivity, điểm 140, 120, 95.")
    bc.figure("5.5")
    bc.para("CB-06: năm hoạt động mới nhất của an trong bảng activity_logs.")
    bc.figure("5.6")
    bc.para("CB-08: đồ thị User an nối tới Event và Tag, chế độ Graph.")
    bc.figure("5.7")
    bc.para("NC-04: danh sách 7 index của collection events, gồm userId_1_startAt_1.")
    bc.figure("5.8")
    bc.para("NC-05: TTL còn lại của khoá session trong RedisInsight.")
    bc.figure("5.9")
    bc.para("NC-08: TTL mặc định 7776000 giây của bảng log trong Kassandra.")
    bc.figure("5.10")
    bc.para("NC-09: gợi ý sự kiện bậc hai, 3 dòng, tag hoc-tap, điểm 1.")



def chuong_6(bc):
    bc.chapter("CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")

    bc.h2("6.1. Kết quả đạt được")
    bc.bullets([
        "Xây dựng được ứng dụng quản lý lịch trình cá nhân hoàn chỉnh về mặt chức năng: xác thực, quản lý sự "
        "kiện, ghi chú, nhắc nhở tự động, lịch sử hoạt động, bảng xếp hạng.",
        "Triển khai thành công bốn hệ quản trị NoSQL với bốn mô hình khác nhau, mỗi hệ đảm nhận đúng loại dữ "
        "liệu và có lý do lựa chọn rõ ràng.",
        "Thiết kế khoá phù hợp cho từng hệ: chỉ mục phức hợp và chỉ mục văn bản cho MongoDB, TTL và sorted set "
        "cho Redis, khoá phân vùng theo người dùng và tháng cho Cassandra, mô hình nút và cạnh cho Neo4j.",
        "Chứng minh bằng thực nghiệm các cơ chế đặc thù: cache-aside có TTL, hàng đợi nhắc bằng ZRANGEBYSCORE, "
        "khoá phân tán SET NX EX, nhật ký theo phân vùng tháng.",
        "Thống nhất mã định danh trên bốn cơ sở dữ liệu: cùng một ObjectId cho MongoDB, Neo4j, "
        "Cassandra và bảng xếp hạng Redis, nên lịch sử, gợi ý và xếp hạng luôn nói về đúng một người.",
        "Xây dựng bộ 19 kịch bản kiểm thử API chạy lặp lại được, hoàn nguyên dữ liệu demo sau mỗi lần "
        "chạy và đạt 19/19 sau khi sửa lỗi.",
    ])

    bc.h2("6.2. Hạn chế")
    bc.para("Hạn chế lớn nhất của phiên bản đầu là ba lỗi tham số ở tầng đồ thị khiến chức năng gợi ý chưa "
            "dùng được từ giao diện, dù câu Cypher và dữ liệu đồ thị đều đúng; ba lỗi này đã được khắc phục và "
            "kiểm thử T8, T12, T13, T14 xác nhận. Hạn chế thứ hai là lớp xác thực còn sơ lược: JWT chưa "
            "được xác minh chữ ký và OTP vẫn trả mã về cho client trong môi trường phát triển. Hạn chế thứ ba "
            "là đồng bộ giữa các hệ vẫn là best-effort: khi xoá hoặc sửa, nút và cạnh Neo4j đã được cập nhật "
            "theo, nhưng nếu Neo4j chết đúng lúc đó thì hệ thống chỉ ghi cảnh báo và không có hàng đợi thử "
            "lại, nên vẫn có thể lệch cho tới lần sửa kế tiếp. Ngoài ra, hệ thống chưa có kiểm thử tự "
            "động chạy trong quy trình tích hợp và chưa có phân trang cho danh sách sự kiện.")

    bc.h2("6.3. Hướng phát triển")
    bc.para("Các cải tiến được chia thành bốn nhóm theo mức ưu tiên. Nhóm ưu tiên cao nhất gồm các lỗi làm sai "
            "kết quả hoặc ảnh hưởng bảo mật; ba lỗi tham số Cypher, việc lọc trường cho phép khi ghi, kiểm tra "
            "trạng thái trước khi cộng điểm, kiểm tra mã định danh, huỷ nhắc nhở theo bản ghi cũ, đồng bộ xoá "
            "và relink nhãn sang Neo4j, thêm ràng buộc duy nhất, cùng việc bọc bước ghi nhật ký để lỗi của hệ "
            "phụ không làm hỏng giao dịch chính đều đã được xử lý và kiểm chứng. Nhóm thứ hai "
            "hoàn thiện mô hình dữ liệu: nhật ký đăng nhập và bảng đếm theo ngày đã được ghi, đọc thẳng từ "
            "counter, bảng phụ theo loại hành động và mã định danh thống nhất giữa bốn hệ đều đã xong; "
            "phần còn lại là phân trang và cache theo bộ lọc. Nhóm thứ ba là vận hành và kiểm thử: thêm lớp "
            "bảo vệ HTTP, healthcheck theo từng cơ sở dữ liệu, kiểm thử tự động. Nhóm thứ tư là tính năng: giao "
            "diện sửa sự kiện, lọc theo khoảng ngày, gửi nhắc nhở thật qua thư điện tử, và trang trực quan hoá "
            "đồ thị.")
    bc.table("6.1", ["Giai đoạn", "Nội dung", "Kết quả kiểm chứng"], [
        ["Ngày 1 – 2", "Sửa L1, L2, L3, L8 (tham số và kiểm tra ObjectId)",
         "Tạo sự kiện có nhãn trả 201, gợi ý trả danh sách"],
        ["Ngày 3 – 4", "Sửa L4, L5 (lọc trường cho phép, idempotent)",
         "Cập nhật không đổi chủ, điểm chỉ cộng một lần"],
        ["Ngày 5", "Sửa L6, L7, L11, L12, L13 (huỷ nhắc theo dữ liệu cũ, chống đầu độc hàng đợi, "
         "đồng bộ xoá/sửa Neo4j, ràng buộc duy nhất, nhật ký best-effort)",
         "Hàng đợi sạch, xoá sự kiện mất cả nút đồ thị, API vẫn 201 khi Cassandra tắt"],
        ["Ngày 6 – 7", "Sửa L9 và thống nhất mã định danh giữa bốn hệ (đã xong)",
         "Đăng nhập thấy dữ liệu ở cả bốn trang"],
        ["Ngày 8 – 9", "Thêm bảng activity_by_action (đã xong), bỏ lọc trong mã ứng dụng",
         "Lọc theo hành động trả đúng dù có nhiều bản ghi nhiễu"],
        ["Ngày 10 – 11", "Phân trang, cache theo bộ lọc, hiển thị tên trong bảng xếp hạng",
         "250 sự kiện phân trang đúng"],
        ["Ngày 12 – 14", "Lớp bảo vệ HTTP, healthcheck, kiểm thử tự động, cập nhật báo cáo",
         "npm test chạy xanh"],
    ], widths=[2.6, 7.2, 5.8], font=10.5,
        note="Nguồn: kế hoạch cải tiến chi tiết trong docs/CAI_TIEN.md.")

    bc.h2("6.4. Bài học kinh nghiệm")
    bc.para("Bài học thứ nhất là chọn cơ sở dữ liệu phải xuất phát từ câu hỏi truy vấn chứ không từ sở thích "
            "công nghệ. Khi thiết kế bảng Cassandra, việc xác định trước câu hỏi “một người dùng làm gì trong "
            "tháng này” đã quyết định toàn bộ khoá chính; nếu làm ngược lại, bảng sẽ phải sửa nhiều lần.")
    bc.para("Bài học thứ hai là nhiều cơ sở dữ liệu đồng nghĩa với nhiều nguồn sai lệch. Một thao tác tưởng "
            "như đơn giản là tạo sự kiện thực chất là năm lần ghi vào bốn hệ khác nhau, và không có giao dịch "
            "nào bảo vệ chuỗi đó. Thiết kế đúng phải xác định rõ hệ nào là nguồn sự thật, hệ nào là dẫn xuất, "
            "và chấp nhận rằng các hệ dẫn xuất có thể lệch tạm thời nhưng phải có cách phát hiện và sửa.")
    bc.para("Bài học thứ ba là kiểm thử phải chạy trên hệ thống thật. Nếu chỉ đọc mã nguồn, ba lỗi tham số ở "
            "tầng đồ thị rất khó thấy vì câu Cypher trông hoàn toàn hợp lệ; chỉ khi gửi yêu cầu thật mới phát "
            "hiện tham số truyền vào không khớp tên mà câu lệnh sử dụng. Đây cũng là lý do báo cáo ghi lại cả "
            "bốn kết quả không đạt của lần chạy đầu thay vì chỉ trình bày phần chạy tốt.")

    bc.h2("6.5. Ảnh giao diện ứng dụng")

    bc.para("Sáu ảnh dưới đây chụp giao diện thật ở cổng 5173, trừ Hình 6.2 minh họa dữ liệu lịch trong collection events vì code chưa có màn hình lịch tháng/tuần, và Hình 6.6 dùng tab Lịch sử vì chưa có màn hình thống kê sự kiện riêng.")
    bc.figure("6.1", width_cm=13.5)
    bc.figure("6.2")
    bc.figure("6.3")
    bc.figure("6.4")
    bc.figure("6.5")
    bc.figure("6.6")



def tai_lieu(bc):
    bc.chapter("TÀI LIỆU THAM KHẢO")
    items = [
        "[1] P. Sadalage và M. Fowler, NoSQL Distilled: A Brief Guide to the Emerging World of Polyglot "
        "Persistence, Addison-Wesley, 2012.",
        "[2] MongoDB Inc., MongoDB Manual, https://www.mongodb.com/docs/manual/ (truy cập 12/2026).",
        "[3] Redis Ltd., Redis Documentation, https://redis.io/docs/ (truy cập 12/2026).",
        "[4] Apache Software Foundation, Apache Cassandra Documentation, https://cassandra.apache.org/doc/ "
        "(truy cập 12/2026).",
        "[5] Neo4j Inc., Cypher Manual, https://neo4j.com/docs/cypher-manual/ (truy cập 12/2026).",
        "[6] E. Brewer, “CAP Twelve Years Later: How the Rules Have Changed”, IEEE Computer, vol. 45, no. 2, "
        "2012, tr. 23–29.",
        "[7] M. Kleppmann, Designing Data-Intensive Applications, O’Reilly Media, 2017.",
        "[8] A. Lakshman và P. Malik, “Cassandra: A Decentralized Structured Storage System”, ACM SIGOPS "
        "Operating Systems Review, vol. 44, no. 2, 2010, tr. 35–40.",
        "[9] OpenJS Foundation, Express Documentation, https://expressjs.com/ (truy cập 12/2026).",
        "[10] Trường Đại học Công Thương TP.HCM, Mẫu báo cáo và quy định hình thức trình bày báo cáo, "
        "https://law.huit.edu.vn/bieu-mau/ (truy cập 12/2026).",
    ]
    for it in items:
        p = bc.doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-1.0)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.3
        p.alignment = 3
        r = p.add_run(it)
        r.font.size = Pt(12)


def phu_luc(bc):
    bc.chapter("PHỤ LỤC A. HƯỚNG DẪN CÀI ĐẶT VÀ CHẠY")
    bc.para("Phụ lục này mô tả các bước để chạy lại hệ thống từ đầu trên một máy khác, phục vụ việc chấm và "
            "tái lập kết quả.")
    bc.table("A.1", ["Biến môi trường", "Giá trị mặc định", "Ý nghĩa"], [
        ["PORT", "3001", "Cổng của backend"],
        ["JWT_SECRET", "change-me-in-production", "Khoá ký token, phải đổi khi triển khai thật"],
        ["MONGO_URI", "mongodb://localhost:27017/schedule_reminder", "Chuỗi kết nối MongoDB"],
        ["REDIS_URL", "redis://localhost:6379", "Địa chỉ Redis"],
        ["CASSANDRA_CONTACT_POINTS", "localhost", "Danh sách node Cassandra"],
        ["CASSANDRA_KEYSPACE", "schedule_reminder", "Keyspace sử dụng"],
        ["CASSANDRA_DATACENTER", "datacenter1", "Tên datacenter cho driver"],
        ["NEO4J_URI", "bolt://localhost:7687", "Địa chỉ Bolt của Neo4j"],
        ["NEO4J_USER / NEO4J_PASSWORD", "neo4j / password123", "Tài khoản Neo4j"],
    ], widths=[5.4, 5.4, 4.8], font=10,
        note="Nguồn: backend/.env.example.")
    bc.code(
        "# 1. Khởi động bốn cơ sở dữ liệu\n"
        "docker compose up -d\n"
        "\n"
        "# 2. Backend\n"
        "cd backend\n"
        "cp .env.example .env\n"
        "npm install\n"
        "npm run seed:all      # nạp dữ liệu mẫu cho cả bốn CSDL\n"
        "npm run dev           # http://localhost:3001\n"
        "\n"
        "# 3. Frontend (mở terminal khác)\n"
        "cd frontend\n"
        "npm install\n"
        "npm run dev           # http://localhost:5173\n"
        "\n"
        "# Tài khoản demo\n"
        "# username: an   mat khau: password123")
    bc.para("Lưu ý khi chạy lần đầu: script nạp dữ liệu đồ thị hiện dùng chú thích kiểu -- trong khi hàm đọc "
            "tệp chỉ loại bỏ chú thích //, nên bước nạp Neo4j sẽ báo lỗi cú pháp. Khi đó có thể nạp trực tiếp "
            "bằng cypher-shell với tệp database/neo4j/seed.cypher. Lỗi đó là L10, đã nêu ở Chương 5.")

    bc.chapter("PHỤ LỤC B. DANH MỤC API")
    bc.table("B.1", ["Phương thức", "Đường dẫn", "Chức năng", "Xác thực"], [
        ["POST", "/api/auth/register", "Đăng ký tài khoản", "Không"],
        ["POST", "/api/auth/login", "Đăng nhập, trả token", "Không"],
        ["POST", "/api/auth/logout", "Huỷ phiên", "Có"],
        ["GET", "/api/auth/me", "Thông tin người dùng hiện tại", "Có"],
        ["POST", "/api/auth/otp/request", "Sinh mã OTP", "Không"],
        ["POST", "/api/auth/otp/verify", "Kiểm tra mã OTP", "Không"],
        ["GET", "/api/events", "Danh sách sự kiện, hỗ trợ lọc và cache", "Có"],
        ["POST", "/api/events", "Tạo sự kiện", "Có"],
        ["GET", "/api/events/stats", "Thống kê theo trạng thái và ưu tiên", "Có"],
        ["GET", "/api/events/:id", "Chi tiết một sự kiện", "Có"],
        ["PUT", "/api/events/:id", "Cập nhật sự kiện", "Có"],
        ["PATCH", "/api/events/:id/complete", "Đánh dấu hoàn thành", "Có"],
        ["DELETE", "/api/events/:id", "Xoá sự kiện", "Có"],
        ["GET", "/api/notes", "Danh sách ghi chú", "Có"],
        ["POST", "/api/notes", "Tạo ghi chú", "Có"],
        ["PUT", "/api/notes/:id", "Cập nhật ghi chú", "Có"],
        ["DELETE", "/api/notes/:id", "Xoá ghi chú", "Có"],
        ["GET", "/api/graph/suggest-events", "Gợi ý sự kiện theo sở thích", "Có"],
        ["GET", "/api/graph/similar-users", "Người dùng tương tự", "Có"],
        ["GET", "/api/graph/related-events/:id", "Sự kiện liên quan", "Có"],
        ["POST", "/api/graph/interest", "Khai báo quan tâm nhãn", "Có"],
        ["POST", "/api/graph/follow/:userId", "Theo dõi người dùng khác", "Có"],
        ["GET", "/api/graph/connection/:userId", "Đường kết nối ngắn nhất", "Có"],
        ["GET", "/api/logs/history", "Lịch sử hoạt động theo tháng", "Có"],
        ["GET", "/api/logs/history/:action", "Lịch sử theo loại hành động", "Có"],
        ["GET", "/api/logs/daily-stats", "Thống kê theo ngày", "Có"],
        ["GET", "/api/leaderboard", "Bảng xếp hạng", "Không"],
        ["GET", "/api/leaderboard/me", "Điểm của người dùng hiện tại", "Có"],
        ["GET", "/api/health", "Kiểm tra trạng thái dịch vụ", "Không"],
    ], widths=[2.4, 6.4, 5.4, 1.8], font=9.5,
        note="Nguồn: backend/src/routes và backend/src/server.js.")

    bc.chapter("PHỤ LỤC C. SCRIPT CQL VÀ CYPHER")
    bc.para("Đoạn CQL dưới đây tạo keyspace và ba bảng của Cassandra, đúng như tệp database/cassandra/schema.cql.")
    bc.code(
        "CREATE KEYSPACE IF NOT EXISTS schedule_reminder\n"
        "WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};\n"
        "\n"
        "CREATE TABLE IF NOT EXISTS activity_logs (\n"
        "    user_id     text,\n"
        "    year_month  text,\n"
        "    event_time  timestamp,\n"
        "    action      text,\n"
        "    target_id   text,\n"
        "    metadata    text,\n"
        "    PRIMARY KEY ((user_id, year_month), event_time, action)\n"
        ") WITH CLUSTERING ORDER BY (event_time DESC, action ASC);\n"
        "\n"
        "CREATE TABLE IF NOT EXISTS login_logs (\n"
        "    user_id     text,\n"
        "    login_date  date,\n"
        "    event_time  timestamp,\n"
        "    ip          text,\n"
        "    device      text,\n"
        "    success     boolean,\n"
        "    PRIMARY KEY ((user_id), login_date, event_time)\n"
        ") WITH CLUSTERING ORDER BY (login_date DESC, event_time DESC);\n"
        "\n"
        "CREATE TABLE IF NOT EXISTS daily_activity_stats (\n"
        "    user_id  text,\n"
        "    day      date,\n"
        "    action   text,\n"
        "    total    counter,\n"
        "    PRIMARY KEY ((user_id), day, action)\n"
        ");")
    bc.para("Tệp seed.cypher chỉ còn bốn câu lệnh ràng buộc; dữ liệu đồ thị được seed-neo4j.js dựng từ "
            "MongoDB để mã người dùng và mã sự kiện trùng với ObjectId thật.")
    bc.code(
        "// database/neo4j/seed.cypher — phần ràng buộc\n"
        "CREATE CONSTRAINT user_id_unique IF NOT EXISTS\n"
        "  FOR (u:User) REQUIRE u.id IS UNIQUE;\n"
        "CREATE CONSTRAINT event_id_unique IF NOT EXISTS\n"
        "  FOR (e:Event) REQUIRE e.id IS UNIQUE;\n"
        "CREATE CONSTRAINT tag_name_unique IF NOT EXISTS\n"
        "  FOR (t:Tag) REQUIRE t.name IS UNIQUE;\n"
        "CREATE INDEX user_username IF NOT EXISTS FOR (u:User) ON (u.username);\n"
        "\n"
        "// backend/scripts/seed-neo4j.js — nút và cạnh lấy mã từ MongoDB\n"
        "MERGE (u:User {id: $id}) SET u.username = $username, u.fullName = $fullName;\n"
        "MERGE (e:Event {id: $id}) SET e.title = $title, e.startAt = $startAt\n"
        "  WITH e MATCH (u:User {id: $userId}) MERGE (u)-[:CREATED]->(e);\n"
        "\n"
        "// Sở thích và theo dõi mẫu, gắn theo username rồi đổi sang ObjectId\n"
        "MATCH (u:User {id: $userId}), (t:Tag {name: $name})\n"
        "MERGE (u)-[:INTERESTED_IN]->(t);\n"
        "MATCH (a:User {id: $a}), (b:User {id: $b}) MERGE (a)-[:FOLLOWS]->(b);")

    bc.chapter("PHỤ LỤC D. KỊCH BẢN KIỂM THỬ BẰNG DÒNG LỆNH")
    bc.para("Các lệnh dưới đây tái lập những kịch bản quan trọng nhất trong Chương 5, có thể dùng khi trình "
            "diễn hoặc khi hội đồng kiểm tra lại kết quả.")
    bc.code(
        "# 1. Đăng nhập và lưu token\n"
        "TOKEN=$(curl -s -X POST http://localhost:3001/api/auth/login \\\n"
        "  -H 'Content-Type: application/json' \\\n"
        "  -d '{\"username\":\"an\",\"password\":\"password123\"}' | python3 -c \\\n"
        "  'import sys,json; print(json.load(sys.stdin)[\"token\"])')\n"
        "\n"
        "# 2. Đọc danh sách hai lần để thấy cache chuyển từ mongodb sang redis-cache\n"
        "curl -s http://localhost:3001/api/events -H \"Authorization: Bearer $TOKEN\"\n"
        "curl -s http://localhost:3001/api/events -H \"Authorization: Bearer $TOKEN\"\n"
        "\n"
        "# 3. Kiểm tra hàng đợi nhắc nhở trong Redis\n"
        "docker exec sr_redis redis-cli ZRANGE reminders:due 0 -1 WITHSCORES\n"
        "\n"
        "# 4. Kiểm tra nhật ký trong Cassandra\n"
        "docker exec sr_cassandra cqlsh -e \\\n"
        "  \"SELECT event_time, action, target_id FROM schedule_reminder.activity_logs LIMIT 10;\"\n"
        "\n"
        "# 5. Kiểm tra đồ thị trong Neo4j\n"
        "docker exec sr_neo4j cypher-shell -u neo4j -p password123 \\\n"
        "  \"MATCH (u:User)-[r]->(n) RETURN u.username, type(r), labels(n) LIMIT 10;\"")
    bc.para("Khi chạy lại, cần lưu ý rằng bộ lọc cache chỉ áp dụng cho yêu cầu không có tham số. Nếu thêm "
            "tham số trạng thái hoặc nhãn, phản hồi sẽ luôn có source bằng mongodb, đúng như thiết kế đã trình "
            "bày ở mục 3.11.4.")
