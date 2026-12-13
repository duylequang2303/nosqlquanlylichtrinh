# Kế hoạch cải thiện — Ứng dụng Quản lý Lịch trình Cá nhân & Nhắc nhở

> Học phần: **Dữ liệu NoSQL** — Trường Đại học Công Thương TP.HCM (HUIT)
> Đối tượng rà soát: repo `nosqlquanlylichtrinh` (nhánh `main`), 4 CSDL NoSQL: MongoDB, Redis, Cassandra, Neo4j.
> Ngày rà soát: 02/12/2026. Tài liệu này là kế hoạch rà soát ban đầu; trạng thái thực hiện được ghi ngay dưới đây.
>
> **Trạng thái triển khai (03/12/2026):** toàn bộ 7 mục P0 (P0.1 – P0.7) và năm mục P1 (P1.1 – P1.5) đã được sửa trong mã nguồn và kiểm chứng trên hệ thống chạy thật; bộ 19 kịch bản kiểm thử chạy hai lần đều đạt 19/19, dữ liệu demo cùng bảng đếm, `login_logs` và bảng phụ được hoàn nguyên. Mục P1.6 (phân trang, cache theo bộ lọc, cache bảng xếp hạng) và P2 – P3 vẫn ở dạng kế hoạch.

---

## 0. Cách đọc tài liệu

Mỗi mục có 4 phần: **Hiện trạng** (dẫn chứng `file:dòng`), **Hậu quả**, **Cách sửa**, **Nghiệm thu** (làm sao biết đã xong).
Công sức ước lượng: `S` ≤ 30 phút, `M` ≤ 2 giờ, `L` ≤ 1 ngày.

Thứ tự ưu tiên:

| Mức | Ý nghĩa | Vì sao quan trọng với đồ án |
|---|---|---|
| **P0** | Sai kết quả hoặc lỗ hổng bảo mật | Hội đồng chấm thử sẽ phát hiện ngay; ảnh hưởng điểm "đúng đắn nghiệp vụ" |
| **P1** | Mô hình dữ liệu chưa nhất quán / chưa dùng hết thiết kế | Ảnh hưởng trực tiếp điểm "thiết kế CSDL NoSQL" — phần nặng nhất |
| **P2** | Vận hành, bảo mật, kiểm thử | Điểm "chất lượng kỹ thuật", giúp demo trơn tru |
| **P3** | Tính năng & tài liệu còn thiếu | Điểm "đầy đủ sản phẩm", làm sau cùng |

Tổng: **7 mục P0, 6 mục P1, 6 mục P2, 4 mục P3**.

---

## 1. Tóm tắt điều hành — 10 vấn đề nặng nhất

| # | Vấn đề | Vị trí | Mức |
|---|---|---|---|
| 1 | Client ghi đè được `userId` → chiếm dữ liệu người khác | `backend/src/routes/eventRoutes.js:71,98` | P0 |
| 2 | Sửa sự kiện để lại nhắc nhở mồ côi, cron vẫn bắn giờ cũ | `backend/src/routes/eventRoutes.js:103` | P0 |
| 3 | Bấm "Hoàn thành" nhiều lần cộng điểm nhiều lần | `backend/src/routes/eventRoutes.js:111-125` | P0 |
| 4 | Xoá sự kiện không xoá node Neo4j → gợi ý "ma" | `backend/src/routes/eventRoutes.js:130-140` | P0 |
| 5 | Seed Redis bơm nhắc nhở rỗng → cron lỗi lặp vô hạn | `backend/scripts/seed-redis.js:25` | P0 |
| 6 | Cassandra chết là toàn bộ API 500 dù Mongo đã ghi xong | mọi route `await logActivity(...)` | P0 |
| 7 | Neo4j không có ràng buộc UNIQUE | `backend/src/services/graphService.js:17,25` | P0 |
| 8 | `login_logs`, `daily_activity_stats` khai báo nhưng chưa bao giờ ghi | `database/cassandra/schema.cql:24,35` | P1 |
| 9 | Lọc theo `action` ở tầng ứng dụng thay vì thiết kế CQL | `backend/src/services/cassandraService.js:31-37` | P1 |
| 10 | 4 CSDL seed bằng 4 bộ ID khác nhau → gợi ý/xếp hạng/lịch sử lệch user thật (**đã sửa: P1.4**) | `seed-mongo.js`, `seed.cypher`, `seed-redis.js`, `seed-cassandra.js` | P1 |

---

## 2. P0 — Lỗi đúng/sai nghiệp vụ & bảo mật

### P0.1 — Mass assignment: client tự đổi `userId`, `status`, `_id`

**Hiện trạng**

```js
// backend/src/routes/eventRoutes.js:71
const event = await Event.create({ ...req.body, userId: req.userId });

// backend/src/routes/eventRoutes.js:96-100
const event = await Event.findOneAndUpdate(
  { _id: req.params.id, userId: req.userId },
  { $set: req.body },          // ← line 98
  { new: true }
);
```

Cùng lỗi ở `backend/src/routes/noteRoutes.js:25` (`Note.create`) và `:37` (`$set: req.body`).

**Hậu quả**
- `POST /api/events` với `{"userId": "<id người khác>", ...}`: object spread đặt `userId` của client **trước**, rồi bị `userId: req.userId` ghi đè → trường này an toàn. Nhưng các trường khác thì không: client set được `status: 'done'`, `createdAt`, thậm chí `_id` (Mongo trả lỗi 500 vì thiếu `VersionError`/duplicate).
- `PUT /api/events/:id` nghiêm trọng hơn: `$set: req.body` **ghi trực tiếp** `userId` → bản ghi chuyển sang chủ khác. Filter `{_id, userId}` chỉ bảo vệ *truy vấn*, không bảo vệ *dữ liệu ghi vào*. Người dùng B có thể "hiến" sự kiện cho A, hoặc tự đổi `_id`.
- Không có validate kiểu/định dạng: `startAt: "abc"` → Mongoose cast error 500; `reminders[].minutesBefore` âm → nhắc nhở sai.

**Cách sửa**
1. Thêm `zod` (hoặc `joi`), tạo `backend/src/schemas/eventSchema.js`:
   ```js
   export const createEventSchema = z.object({
     title: z.string().trim().min(1).max(200),
     description: z.string().max(2000).optional(),
     startAt: z.coerce.date(),
     endAt: z.coerce.date(),
     tags: z.array(z.string().max(40)).max(10).default([]),
     priority: z.enum(['low','medium','high']).default('medium'),
     reminders: z.array(z.object({
       minutesBefore: z.number().int().min(0).max(10080),
       channel: z.enum(['push','email','sms']).default('push'),
     })).max(5).default([]),
   }).refine((d) => d.endAt >= d.startAt, { message: 'endAt phải sau startAt' });
   export const updateEventSchema = createEventSchema.partial().omit({ userId: true, status: true });
   ```
   `status` chỉ đổi qua `PATCH /complete` / `PATCH /cancel` — không cho `PUT`.
2. Middleware `validate(schema)` trả 400 kèm danh sách lỗi thay vì 500.
3. Ở service, ghi bằng danh sách trường cho phép: `pick(req.body, Object.keys(updateEventSchema.shape))`.

**Nghiệm thu**
`curl -X PUT /api/events/<id> -d '{"userId":"khac","_id":"x"}'` → 400 (hoặc bỏ qua field), bản ghi không đổi chủ. `startAt:"abc"` → 400 kèm thông báo tiếng Việt.

**Công sức:** M

---

### P0.2 — Sửa sự kiện làm mồ côi nhắc nhở trong hàng đợi Redis

**Hiện trạng**

```js
// backend/src/routes/eventRoutes.js:96-104
const event = await Event.findOneAndUpdate({...}, { $set: req.body }, { new: true }); // đã là dữ liệu MỚI
await redisService.invalidateEvents(req.userId);
await cancelEventReminders(event);      // ← huỷ theo reminders MỚI (line 103)
await scheduleEventReminders(event);
```

`cancelEventReminders` xoá theo `${event._id}:${r.minutesBefore}` (`backend/src/services/reminderService.js:25-28`). Sau khi update, `event.reminders` đã là bản mới, nên **id cũ không bao giờ bị xoá**.

**Hậu quả**
Đổi nhắc nhở 30 phút → 60 phút: sorted set `reminders:due` còn `eventId:30` với payload cũ (`title` cũ, `channel` cũ). Cron vẫn bắn đúng 30 phút trước giờ **cũ**, cộng thêm 60 phút trước giờ mới. Người dùng nhận 2 nhắc nhở, một trong đó sai nội dung. Tương tự khi đổi `startAt` hoặc `channel`.

**Cách sửa**
Đọc bản ghi **trước** khi update để lấy snapshot:

```js
const before = await Event.findOne({ _id: req.params.id, userId: req.userId });
if (!before) return res.status(404).json({ error: 'Không tìm thấy' });
await cancelEventReminders(before);                       // huỷ theo reminders CŨ
const event = await Event.findByIdAndUpdate(before._id, { $set: clean }, { new: true });
await scheduleEventReminders(event);
```

Kèm theo: đặt TTL cho payload (`redisService.js:55-63` đã `EX 7 ngày` — giữ), và thêm **quét dọn định kỳ**: mỗi giờ `ZRANGEBYSCORE` các entry có payload `null` hoặc `eventId` không còn trong Mongo → `ZREM`.

**Nghiệm thu**
Kịch bản test (đưa vào Ch.5 báo cáo): tạo sự kiện nhắc 30 phút → `ZRANGE reminders:due WITHSCORES` thấy 1 entry → sửa thành 60 phút → vẫn đúng **1** entry, id `...:60`. Cron log không bắn nhắc cũ.

**Công sức:** S

---

### P0.3 — `PATCH /complete` không idempotent

**Hiện trạng**

```js
// backend/src/routes/eventRoutes.js:111-125
const event = await Event.findOneAndUpdate(
  { _id: req.params.id, userId: req.userId },
  { $set: { status: 'done' } },
  { new: true }
);
const points = event.priority === 'high' ? 15 : event.priority === 'low' ? 5 : 10;
await redisService.addProductivityPoints(req.userId, points);   // line 123: luôn cộng
```

**Hậu quả**
Gọi 5 lần → +50/75 điểm. Leaderboard (một trong 5 chức năng demo) mất ý nghĩa vì bảng xếp hạng đo *số lần bấm*, không đo năng suất. Đây là lỗi hội đồng dễ thử nhất.

**Cách sửa**
Chỉ cộng điểm khi có **chuyển trạng thái** thật:

```js
const event = await Event.findOneAndUpdate(
  { _id: req.params.id, userId: req.userId, status: { $ne: 'done' } },
  { $set: { status: 'done', doneAt: new Date() } },
  { new: true }
);
if (!event) {
  const existing = await Event.findOne({ _id: req.params.id, userId: req.userId });
  if (!existing) return res.status(404).json({ error: 'Không tìm thấy' });
  return res.json({ event: existing, points: 0, alreadyDone: true });
}
```

Thêm `ZSCORE` chống cộng trùng ở tầng Redis nếu vẫn muốn chắc: `reminderId = complete:${eventId}` trong một set phụ.

**Nghiệm thu**
Bấm "Hoàn thành" 3 lần → điểm chỉ tăng 1 lần; lần 2-3 trả `alreadyDone: true`.

**Công sức:** S

---

### P0.4 — Xoá / sửa sự kiện không đồng bộ sang Neo4j

**Hiện trạng**
`POST` có đồng bộ (`eventRoutes.js:75-86`: `upsertEvent`, `upsertTag`, `linkEventTag`), nhưng:
- `DELETE` (`eventRoutes.js:130-140`) chỉ xoá Mongo + Redis + log, **không xoá node `Event`** trong Neo4j. `graphService.js` cũng không có hàm `deleteEvent`.
- `PUT` không relink `TAGGED_WITH`: bỏ tag "học-tập" thì cạnh vẫn còn, thêm tag mới thì không có cạnh.

**Hậu quả**
Trang "Gợi ý" trả về sự kiện đã xoá (chỉ còn `eventId` + `title` trong graph, không có trong Mongo) → bấm vào không mở được. Gợi ý theo tag sai dần sau vài lần sửa. Đây là ví dụ kinh điển "polyglot persistence không có consistency" — nên chủ động nêu trong báo cáo như một hạn chế đã biết **và** đã xử lý.

**Cách sửa**
```js
// graphService.js
async deleteEvent(eventId) {
  await run(`MATCH (e:Event {id: $eventId}) DETACH DELETE e`, { eventId });
},
async replaceEventTags(eventId, tags) {
  await run(`MATCH (e:Event {id: $eventId})-[r:TAGGED_WITH]->() DELETE r`, { eventId });
  for (const tag of tags) { await this.upsertTag(tag); await this.linkEventTag(eventId, tag); }
}
```
Gọi `deleteEvent` ở route DELETE, `replaceEventTags` ở route PUT. Bọc try/catch để lỗi Neo4j không chặn thao tác chính (xem P0.7), và ghi log lỗi đồng bộ.

**Nghiệm thu**
Xoá 1 sự kiện → `MATCH (e:Event {id:'<id>'}) RETURN e` trả 0 dòng; trang Gợi ý không còn sự kiện đó. Sửa tag → số cạnh `TAGGED_WITH` khớp đúng danh sách tag mới.

**Công sức:** M

---

### P0.5 — Poison message trong hàng đợi nhắc nhở

**Hiện trạng**

```js
// backend/scripts/seed-redis.js:23-25
await r.del('reminders:due');
await r.zadd('reminders:due', now + 60000, 'demo:15', now + 120000, 'demo:30');
```
Không hề tạo key `reminder:payload:demo:15`. Trong `processDueReminders` (`reminderService.js:38-55`), `payload` thành `{}`, rồi:

```js
await logActivity({ userId: payload.userId /* undefined */, ... });
await redisService.removeReminder(item.id);   // line 51 chỉ chạy nếu không throw
```

**Hậu quả**
`INSERT INTO activity_logs` với `user_id = undefined` → driver ném lỗi → `catch` chỉ `console.error` → **item không bao giờ bị xoá**. Cron chạy mỗi phút, lỗi lặp mãi mãi, log Cassandra đầy rác nếu user_id là `null` cast được. Đây là lỗi "đầu độc hàng đợi" thật, rất đáng đưa vào báo cáo ở mục "xử lý lỗi".

**Cách sửa**
1. Trong `processDueReminders`, validate payload trước khi xử lý: thiếu `userId`/`eventId` → `ZREM` ngay + `console.warn`, không thử lại.
2. Đếm số lần thử: `HINCRBY reminder:retry:<id> attempts`; quá 3 lần → chuyển sang sorted set `reminders:dead` để điều tra, không chặn hàng đợi.
3. Sửa `seed-redis.js`: hoặc bỏ hẳn phần nhắc nhở giả, hoặc tạo payload tương ứng:
   ```js
   await r.set('reminder:payload:demo:15', JSON.stringify({ eventId:'demo', userId:'u1', title:'Demo', channel:'push', minutesBefore:15 }), 'EX', 86400);
   ```
4. `logActivity` phải bỏ qua khi `userId` rỗng (xem P0.7).

**Nghiệm thu**
Chạy cron 3 phút liền, log không còn dòng `[REMINDER] error`; `ZCARD reminders:due` giảm về 0 sau khi hết hạn.

**Công sức:** S

---

### P0.6 — Neo4j không có ràng buộc UNIQUE

**Hiện trạng**
`graphService.js:17` `MERGE (u:User {id: $id})`, `:25` `MERGE (e:Event {id: $id})`, `:37` `MERGE (t:Tag {name: $name})` — không có `CREATE CONSTRAINT`. File `database/neo4j/seed.cypher` cũng không tạo constraint.

**Hậu quả**
1. `MERGE` không có index trên thuộc tính `id` = **quét toàn bộ node** mỗi lần gọi. Mỗi lần tạo sự kiện gọi 3-4 lần (event + tag + edge) → chậm dần theo dữ liệu.
2. Hai request đồng thời cùng tạo tag mới → Neo4j có thể sinh **2 node Tag cùng tên** (MERGE không nguyên tử trên thuộc tính không unique). Khi đó `TAGGED_WITH` chia làm 2 nhánh, `count(t)` trong gợi ý bị nhân đôi.
3. Không có constraint thì không chứng minh được "hiểu ràng buộc toàn vẹn của graph DB" — mất điểm lý thuyết.

**Cách sửa**
Thêm vào `database/neo4j/seed.cypher` (và chạy một lần khi khởi tạo):
```cypher
CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE;
CREATE CONSTRAINT event_id_unique IF NOT EXISTS FOR (e:Event) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT tag_name_unique IF NOT EXISTS FOR (t:Tag) REQUIRE t.name IS UNIQUE;
CREATE INDEX user_username IF NOT EXISTS FOR (u:User) ON (u.username);
```

**Nghiệm thu**
`SHOW CONSTRAINTS` liệt kê 3 constraint; `PROFILE MATCH (u:User {id:'x'}) RETURN u` cho thấy `NodeUniqueIndexSeek` thay vì `AllNodesScan`.

**Công sức:** S

---

### P0.7 — Log Cassandra nằm trên đường tới hạn của mọi request

**Hiện trạng**
`await logActivity(...)` xuất hiện ở hầu hết route: `eventRoutes.js:35,87,105,124,137`, `authRoutes.js`, `noteRoutes.js:26`. Không có try/catch riêng.

**Hậu quả**
- Cassandra chậm 200 ms → mọi API chậm thêm 200 ms.
- Cassandra chết → `POST /api/events` **đã ghi Mongo xong** rồi ném lỗi → client nhận 500, người dùng bấm lại → **tạo sự kiện trùng**. Đây là lỗi dữ liệu do kiến trúc, không phải do người dùng.
- `GET /api/events` (`eventRoutes.js:35`) ghi 1 dòng log cho **mỗi lần đọc** → log phình nhanh, partition tháng đầy, và làm hỏng thống kê "hoạt động theo ngày" (đọc nhiều hơn ghi).

**Cách sửa**
1. Đổi `logActivity` thành "best-effort": bọc `try { ... } catch (e) { console.warn('[log]', action, e.message) }` **bên trong service**, để mọi caller không phải sửa. Hoặc xuất thêm `logActivitySafe`.
2. Không `await` ở route (fire-and-forget) — nhưng phải `.catch()` để không unhandled rejection.
3. Bỏ log ở `GET /api/events` (hoặc chỉ log khi `?debug=1`). Giữ log cho các hành động ghi: `register`, `login`, `create_event`, `update_event`, `complete_event`, `delete_event`, `reminder_sent`.
4. Đánh dấu rõ trong báo cáo: "log là hệ thống *eventual*, không tham gia giao dịch nghiệp vụ" — đây chính là minh hoạ **BASE** vs **ACID**.

**Nghiệm thu**
`docker stop sr_cassandra` → đăng nhập và tạo sự kiện vẫn 201; console có warning; `docker start sr_cassandra` → log tiếp tục. Đây là test case rất đẹp để chụp ảnh trong báo cáo.

**Công sức:** S

---

## 3. P1 — Nhất quán mô hình dữ liệu (phần nặng điểm nhất)

### P1.1 — `login_logs` và `daily_activity_stats`: khai báo nhưng chưa bao giờ ghi

**Hiện trạng** `database/cassandra/schema.cql:24-32` tạo `login_logs` (partition `user_id`, clustering `login_date, event_time`, có `ip`, `device`, `success`), `:35-41` tạo `daily_activity_stats` (counter theo `day, action`). Grep toàn repo: **không có** `INSERT INTO login_logs`, **không có** `UPDATE daily_activity_stats`. `seed-cassandra.js` cũng chỉ ghi `activity_logs`.

**Hậu quả**
Mô tả trong `docs/PLAN.md` (§3.3) hứa 3 bảng, code chỉ dùng 1. Hội đồng đối chiếu tài liệu với code sẽ thấy ngay. Mất điểm "thiết kế CSDL" và mất luôn 2 chức năng đáng demo (lịch sử đăng nhập, thống kê theo ngày dạng counter).

**Cách sửa**
```js
// cassandraService.js
export async function logLogin({ userId, ip, device, success }) {
  const now = new Date();
  await getCassandra().execute(
    `INSERT INTO login_logs (user_id, login_date, event_time, ip, device, success)
     VALUES (?, ?, ?, ?, ?, ?)`,
    [userId, ymd(now), now, ip, device, success],
    { prepare: true }
  );
}
export async function incrDailyStat(userId, day, action) {
  await getCassandra().execute(
    `UPDATE daily_activity_stats SET total = total + 1 WHERE user_id = ? AND day = ? AND action = ?`,
    [userId, day, action], { prepare: true }
  );
}
```
Gọi `logLogin` trong `authRoutes.js` `/login` (thành công và thất bại — `success:false` rất có giá trị bảo mật), `incrDailyStat` trong `logActivity` để counter luôn khớp. Sau đó `GET /api/logs/daily-stats` đọc thẳng counter, không gom nhóm trong app nữa.

**Nghiệm thu** `SELECT * FROM login_logs WHERE user_id='...'` có dòng sau khi đăng nhập; `daily-stats` trả cùng số với đếm tay từ `activity_logs`.

**Công sức:** M

---

### P1.2 — `getActivityByAction` lọc ở tầng ứng dụng

**Hiện trạng**
```js
// cassandraService.js:31-37
const q = `SELECT ... FROM activity_logs WHERE user_id = ? AND year_month = ? LIMIT ?`;
const res = await getCassandra().execute(q, [userId, yearMonth, limit], { prepare: true });
return res.rows.filter((r) => r.action === action);   // ← lọc sau khi đã đọc
```

**Hậu quả**
Đây là **anti-pattern CQL điển hình**: Cassandra không hỗ trợ lọc trên cột không thuộc primary key (trừ `ALLOW FILTERING`, càng tệ). Hệ quả: lấy 50 dòng gần nhất rồi lọc → trang "Lịch sử theo hành động" **thiếu dữ liệu một cách âm thầm** (nếu 50 dòng gần nhất toàn `list_events` thì lọc `complete_event` ra rỗng dù có). Comment trong code cũng tự thừa nhận.

**Cách sửa**
Thêm bảng truy vấn theo chiều hành động (query-first design — chính là tinh thần "thiết kế theo truy vấn" của Cassandra):
```cql
CREATE TABLE IF NOT EXISTS activity_by_action (
    user_id     text,
    action      text,
    year_month  text,
    event_time  timestamp,
    target_id   text,
    metadata    text,
    PRIMARY KEY ((user_id, action), year_month, event_time)
) WITH CLUSTERING ORDER BY (year_month DESC, event_time DESC);
```
Ghi song song ở `logActivity` (cùng một lần gọi, 2 INSERT). `getActivityByAction` đọc thẳng bảng mới, `LIMIT` do Cassandra lo.

**Nghiệm thu** Tạo 60 `list_events` rồi 1 `create_event`; gọi `/api/logs/history/create_event` vẫn trả đúng 1 dòng (trước khi sửa: rỗng).

**Trạng thái: đã triển khai (03/12/2026).**
- Bảng `activity_by_action` khai báo tại `database/cassandra/schema.cql:25-34` và đã tạo trong Cassandra đang chạy (`DESCRIBE TABLE schedule_reminder.activity_by_action`).
- `logActivity` ghi thêm bảng phụ ngay sau `activity_logs`, cùng một lần gọi (`backend/src/services/cassandraService.js:43-55`).
- `getActivityByAction` đọc thẳng partition `(user_id, action)` của bảng mới (`cassandraService.js:104-113`); route `backend/src/routes/logRoutes.js:30` chỉ chuyển tham số, không còn `filter` theo `action` trong Node.
- Seed ghi bảng phụ cho 5 dòng log mẫu (`backend/scripts/seed-cassandra.js:57-68`). Backfill: `backend/scripts/rebuild-activity-by-action.js` (ghi lại dòng thiếu, xoá dòng thừa, chạy lại không đổi kết quả).
- Số liệu thật: backfill 123 dòng `activity_logs` toàn hệ → 123 dòng bảng phụ, 0 dòng thừa; riêng người dùng `an` tháng 12/2026 là 106/106 tại thời điểm kiểm chứng (sau khi seed lại ở P1.4 là 123/123). So sánh với kết quả của cách lọc cũ (limit 1000, cùng tháng) cho 9 loại hành động: login 31 (thêm 1 dòng của lần đăng nhập dùng để kiểm tra), logout 1, create_event 14, update_event 17, delete_event 9, complete_event 8, create_note 2, reminder_sent 2, list_events 21 — không thiếu dòng nào, thứ tự giảm dần theo thời gian giữ nguyên.
- Bộ 19 kịch bản chạy lại hai lần đều đạt; bản chụp trước/sau có thêm `activity_by_action` (106/106) và được hoàn nguyên sau mỗi lần chạy.

**Công sức:** M — và đây là mục **nên viết thành một mục riêng trong Chương 3 báo cáo** ("thiết kế bảng theo truy vấn").

---

### P1.3 — `getDailyCounts` đọc 1000 dòng rồi gom nhóm

**Hiện trạng** `cassandraService.js:40-52`: `getActivityHistory(userId, ym, 1000)` rồi `counts[day]++` trong JS.

**Hậu quả** O(N) theo số hoạt động; tháng nhiều hoạt động thì cắt ở 1000 dòng → số liệu sai mà không báo. Trong khi bảng counter đã có sẵn (P1.1) — dùng sai công cụ.

**Cách sửa** Đọc từ `daily_activity_stats` (đã có sẵn 1 dòng cho mỗi `(day, action)`), `SELECT day, action, total FROM daily_activity_stats WHERE user_id = ?` rồi cộng theo `day` (**không** dùng counter cho phép cộng dồn nhiều action vì counter không `SUM` được trong CQL — cộng ở app chỉ trên vài chục dòng, chấp nhận được và nêu rõ lý do trong báo cáo).

**Trạng thái: đã triển khai (03/12/2026).** `getDailyCounts` (`backend/src/services/cassandraService.js`) đọc thẳng `daily_activity_stats` theo khoảng ngày của tháng (`WHERE user_id = ? AND day >= ? AND day <= ?`), cộng các `action` của cùng một ngày và bỏ ngày có tổng 0; không còn đọc 1.000 dòng log rồi gom nhóm.

**Công sức:** S

---

### P1.4 — Seed 4 CSDL dùng 4 bộ ID khác nhau

**Hiện trạng**

| CSDL | Script | ID tạo ra |
|---|---|---|
| MongoDB | `backend/scripts/seed-mongo.js` | 1 user `an`, id = **ObjectId** (`674...`) |
| Neo4j | `database/neo4j/seed.cypher` | user `u1..u4`, event `e1..e4` |
| Redis | `backend/scripts/seed-redis.js:20` | leaderboard `u1`, `u2`, `u3` |
| Cassandra | `backend/scripts/seed-cassandra.js` | `activity_logs` cho `user_id='u1'` |

**Hậu quả**
- Đăng nhập `an` (ObjectId) → Xếp hạng hiện `u1/u2/u3` cộng thêm dòng ObjectId của mình = 0 điểm → trông như lỗi.
- Lịch sử (Cassandra) của `an` rỗng vì log seed nằm ở `u1`.
- Gợi ý Neo4j: `an` là node riêng, không `INTERESTED_IN` gì → trang Gợi ý trống cho tới khi tự thêm tag. Demo phải "mồi" bằng tay mới có dữ liệu.
- Trong `graphService.upsertUser`, `an` (ObjectId) và `u1` (username `an`) là **hai node khác nhau cùng một người** → `similarUsers` có thể trả chính mình.

**Cách sửa**
Đổi `seed:all` thành một script điều phối `backend/scripts/seed-all.js`:
1. Tạo 4 user trong Mongo (`an`, `binh`, `chi`, `dung`) → lấy `String(_id)` thật.
2. Ghi Neo4j bằng chính các ID đó (`MERGE (u:User {id: $mongoId})`), kèm tag/sở thích/follow chéo.
3. Ghi leaderboard Redis bằng ID thật.
4. Ghi Cassandra log bằng ID thật.
5. Xoá `database/neo4j/seed.cypher` khỏi luồng seed (giữ làm tài liệu mẫu Cypher) hoặc sửa nó thành mẫu có tham số.

**Nghiệm thu** Đăng nhập `an`: Xếp hạng có điểm, Lịch sử có dòng, Gợi ý có 2-3 sự kiện của `binh/chi` cùng tag, Người dùng tương tự trả `binh`, `chi`.

**Trạng thái: đã triển khai (03/12/2026).**
- Mã chuẩn là `String(_id)` của user trong MongoDB. `seed-mongo.js:127` upsert bốn user theo `username` (chạy lại giữ nguyên `_id`, không sinh user trùng), rồi ghi `database/seed-demo.json:…` (4 user + 8 sự kiện) làm cầu nối cho các seed còn lại.
- `seed-neo4j.js:62-121` dựng lại nút/ cạnh từ chính MongoDB: `MERGE (u:User {id: $id})` với ObjectId thật, xoá nút Event không còn trong Mongo (`seed-neo4j.js:71`), gắn `CREATED`/`TAGGED_WITH`/`INTERESTED_IN`/`FOLLOWS` theo username → id. `database/neo4j/seed.cypher` chỉ còn bốn câu lệnh ràng buộc.
- `seed-redis.js:37-41` ghi leaderboard bằng ObjectId (`an` 120, `binh` 95, `chi` 140), session/cache/OTP và nhắc nhở cũng dùng id thật (`seed-redis.js:30,65`).
- `seed-cassandra.js` ghi 5 dòng log + counter + 1 dòng `login_logs` cho `an` với ObjectId thật; đồng thời dọn 35 dòng của mã demo cũ `u1` khỏi bốn bảng (`seed-cassandra.js:40-100,155`). Dòng seed được đánh dấu `metadata {"seed":true}` / `device='seed'` và bị xoá trước khi ghi lại, nên `seed:all` chạy hai lần cho cùng con số.
- `leaderboardRoutes.js:12-48` tra tên cho mọi mã từ MongoDB (Neo4j chỉ là dự phòng), trả `{userId, username, displayName, points}`; `/me` trả thêm `username`/`displayName`.
- Kiểm chứng: `seed:all` hai lần liên tiếp → Mongo 4 user / 8 sự kiện, Neo4j 4 User / 8 Event, leaderboard 3 thành viên, `activity_logs` 123 dòng (không đổi giữa hai lần). Đăng nhập `an` (id `6b101321e1a14d7b8da5af50`): `/api/logs/history` chỉ trả dòng của chính id đó, `/api/logs/history/login?limit=1000` trả 36 dòng đều `action=login`, gợi ý trả 3 sự kiện thật của `binh`/`chi` (cả ba id đều tồn tại trong Mongo), người dùng tương tự trả `chi` và `binh`, bảng xếp hạng trả “Lê Thị Chi”, “Nguyễn Văn An”, “Trần Thị Bình” — không còn chuỗi `Người dùng xxxx`.

**Công sức:** M — mục này **bắt buộc** phải làm trước khi chụp ảnh cho báo cáo.

---

### P1.5 — Leaderboard trả ObjectId thô, UI in ID

**Hiện trạng** `backend/src/routes/leaderboardRoutes.js:9-16` trả nguyên `zrevrange ... WITHSCORES`; `frontend/src/pages/Leaderboard.jsx:41` render `{b.userId}`.

**Hậu quả** Bảng xếp hạng hiện `674a3f...` thay vì tên người. Ảnh chụp trong báo cáo sẽ xấu và khó hiểu.

**Cách sửa** Trong route: lấy top N từ Redis, `User.find({_id: {$in: ids}}).select('username fullName')`, map vào kết quả; giữ `userId` để frontend highlight "bạn". Cache kết quả 30 s trong Redis (`cache:leaderboard`, TTL 30) để không đọc Mongo mỗi lần.

**Trạng thái: đã triển khai (03/12/2026) — phần tên hiển thị.** `leaderboardRoutes.js:12-48` trả `displayName` + `username` bên cạnh `userId`; frontend vốn đã ưu tiên `displayName`. Cache 30 giây cho bảng xếp hạng chưa làm, nằm lại trong P1.6.

**Công sức:** S

---

### P1.6 — Cache và phân trang

**Hiện trạng**
- `eventRoutes.js:32` `.limit(200)` cứng, không `skip`/cursor, không `total`.
- `eventRoutes.js:26-33`: cache chỉ dùng khi **không** có filter; key `cache:events:<userId>` không phân biệt query.
- `redisService.js:86` `acquireLock` TTL 25 s cho job có thể chạy quá 25 s (P2.4).

**Hậu quả** Danh sách > 200 sự kiện bị cắt im lặng. Thêm filter (frontend P3.1 sẽ cần) thì cache luôn miss → mất luôn giá trị demo của Redis. Không có "cache stampede" protection: 50 request đồng thời sau khi hết TTL đều đọc Mongo.

**Cách sửa**
1. Cursor pagination: `?limit=20&cursor=<startAt|_id>` (sort theo `startAt,_id`), trả `{ items, nextCursor }`.
2. Cache key = `cache:events:<userId>:<hash(query)>` với `crypto.createHash('md5')` trên object query đã chuẩn hoá; TTL 120 s.
3. Chống stampede: `SET cache:events:lock:<key> 1 NX EX 5` trước khi đọc Mongo; ai không lấy được lock thì đọc bản cũ (stale-while-revalidate).
4. Ghi `X-Cache: HIT|MISS` vào header để frontend hiển thị nhãn nguồn (thay vì chỉ dựa vào `source` trong body).

**Nghiệm thu** Tạo 250 sự kiện → `?limit=20` trả đúng 20 + `nextCursor`; gọi lại lần 2 (`X-Cache: HIT`) nhanh hơn rõ rệt; `?status=pending` cũng được cache riêng.

**Công sức:** M

---

## 4. P2 — Vận hành, bảo mật, kiểm thử

### P2.1 — Lớp bảo mật HTTP còn trống
**Hiện trạng** `server.js:19` `app.use(cors())` mở cho mọi origin; không `helmet`, không rate limit, không giới hạn body (`express.json()` mặc định 100 kb — chấp nhận được nhưng nên đặt rõ), không `compression`.
**Cách sửa** `helmet()`, `cors({ origin: process.env.CORS_ORIGIN ?? 'http://localhost:5173' })`, `express-rate-limit` cho `/api/auth/*` (10 req/phút/IP) và toàn cục (300 req/phút/IP), `express.json({ limit: '200kb' })`.
**Công sức:** S

### P2.2 — JWT không được verify, secret có fallback
**Hiện trạng** `middleware/auth.js:9` chỉ `redisService.getSession(token)` — JWT chỉ là chuỗi ngẫu nhiên, chữ ký và `exp` không được kiểm. `authRoutes.js:11` `JWT_SECRET || 'dev-secret'`.
**Hậu quả** Session sống 24 h theo Redis bất kể `exp` của JWT (nếu ai đó rút ngắn exp thì vô hiệu). Chạy production với secret mặc định = ai cũng ký được token. Về mặt bảo mật hiện tại **không bị khai thác** (vì Redis mới là nguồn tin cậy) nhưng thiết kế gây hiểu sai; trong báo cáo nên mô tả đúng: "JWT mang danh tính, Redis giữ trạng thái phiên — mô hình session tập trung".
**Cách sửa** `jwt.verify(token, JWT_SECRET)` trước khi tra Redis; fail-fast khi khởi động nếu thiếu `JWT_SECRET` ở `NODE_ENV=production`; thêm `POST /api/auth/refresh` (sliding session) nếu muốn.
**Công sức:** S

### P2.3 — OTP lộ mã ra response, không chống dò
**Hiện trạng** `authRoutes.js:74-83`: sinh mã 6 số bằng `Math.random()`, trả `devCode` cho client, không giới hạn số lần thử, không gắn OTP với user (chỉ theo `email` trong body → gửi OTP cho email bất kỳ).
**Cách sửa** Chỉ trả `devCode` khi `NODE_ENV !== 'production'`; dùng `crypto.randomInt(100000, 1000000)`; đếm `otp:attempts:<email>` (INCR + EXPIRE 300) chặn ở 5; xoá OTP khi verify sai quá số lần; gắn `otp:<email>:<purpose>`.
**Công sức:** S

### P2.4 — `/api/health` tĩnh, khoá job có thể hết hạn giữa chừng
**Hiện trạng** `server.js:22-24` trả `status:'ok'` vô điều kiện; `server.js:44-75` chỉ log trạng thái DB lúc boot. `reminderService.js:33` lock 25 s nhưng xử lý N nhắc nhở có thể lâu hơn (mỗi item 1 INSERT Cassandra) → 2 instance có thể chạy chồng.
**Cách sửa** `/api/health` ping từng DB (`mongoose.connection.readyState`, `redis.ping()`, `cassandra.execute('SELECT now() FROM system.local')`, `neo4j.verifyConnectivity()`), trả `{ mongo:{ok,ms}, ... }` + 503 nếu có cái chết. Lock: dùng "lock dài + heartbeat" (`EX 60`, gia hạn mỗi 20 s) hoặc chia lô 50 item/lần để thời gian xử lý luôn < TTL.
**Công sức:** M

### P2.5 — docker-compose thiếu ràng buộc khởi động
**Hiện trạng** `docker-compose.yml`: có healthcheck cho Cassandra, **không có** cho mongo/redis/neo4j; không `depends_on: condition: service_healthy`; `version: '3.8'` đã lỗi thời; `NEO4J_AUTH=neo4j/password123` hard-code.
**Cách sửa** Thêm healthcheck (`mongosh --eval 'db.runCommand({ping:1})'`, `redis-cli ping`, `wget -qO- localhost:7474`), `depends_on` có điều kiện, bỏ `version`, đưa mật khẩu sang `.env`. Thêm service `backend` (build Dockerfile) để `docker compose up` là chạy được cả hệ — tiện demo trên máy hội đồng.
**Công sức:** M

### P2.6 — Không có test, lint, CI
**Hiện trạng** `backend/package.json` chỉ có `dev/start/seed:*`; không ESLint/Prettier; không test; không CI.
**Cách sửa** `vitest` + `supertest`, 3 nhóm test tối thiểu (đủ để có bảng "kiểm thử tự động" trong báo cáo):
1. Unit: `reminderService.cancelEventReminders` xoá đúng id; tính điểm theo priority.
2. API (dùng DB thật trong docker): login → tạo event → list → complete 2 lần → điểm chỉ +1 lần; `PUT` đổi `userId` bị bỏ qua.
3. Tích hợp: tắt Cassandra (đã mock) → API vẫn 201.
Kèm `npm run lint` (ESLint flat config) và GitHub Actions chạy `npm ci && npm test`.
**Công sức:** L

---

## 5. P3 — Tính năng & tài liệu

### P3.1 — UI chưa dùng hết API đã có
**Hiện trạng** `frontend/src/services/api.js` **không có** `updateEvent`; `Events.jsx` không có form sửa, không lọc theo `from/to/status/tag/q`, không phân trang, không hiển thị lỗi validate.
**Cách sửa** Thêm nút "Sửa" mở form inline (dùng `PUT`), thanh lọc (khoảng ngày + trạng thái + tag + ô tìm kiếm dùng `$text`), hiển thị `nextCursor` → nút "Tải thêm". Đây là chỗ để chứng minh **text index** và **date range + compound index** của MongoDB hoạt động.
**Công sức:** L

### P3.2 — Nhắc nhở vẫn là `TODO`
**Hiện trạng** `reminderService.js:42` `// TODO: tich hop kenh gui that`. Hiện chỉ `console.log`.
**Cách sửa** Kênh email qua `nodemailer` + SMTP test (Ethereal/Mailpit trong docker-compose) — đủ để chụp ảnh hộp thư nhận nhắc nhở. Giữ `channel: 'push'` là mô phỏng có ghi chú rõ. Không cần SMS.
**Công sức:** M

### P3.3 — Thiếu trang trực quan hoá đồ thị
**Hiện trạng** Neo4j chỉ demo qua trang Gợi ý (bảng) và Neo4j Browser.
**Cách sửa** Thêm tab "Đồ thị" dùng `vis-network` hoặc Cytoscape, gọi `GET /api/graph/subgraph` trả nodes/edges quanh user hiện tại (1-2 bước). Ảnh chụp trang này là điểm cộng lớn khi bảo vệ.
**Công sức:** M

### P3.4 — Tài liệu nộp bài còn thiếu
**Hiện trạng** `docs/` chỉ có `PLAN.md` (và tài liệu này). `PLAN.md` §7 yêu cầu: SRS, SDS/Database Model, tài liệu kiểm thử, báo cáo kết quả, báo cáo hoạt động nhóm. `.opencode/skills/course-docs/SKILL.md` cũng quy định 3 mốc.
**Cách sửa** Sinh thêm `docs/SRS.md`, `docs/DATABASE_MODEL.md`, `docs/TESTING.md` (bảng test case + kết quả thật), và `Bao_Cao_Do_An_NoSQL_LeQuangDuy.docx` (đã có, sinh bởi `tools/tao_bao_cao_word.py`). Báo cáo hoạt động nhóm: nếu làm 1 người thì ghi rõ "cá nhân".
**Công sức:** M

---

## 6. Roadmap 2 tuần

| Ngày | Việc | Kết quả kiểm chứng được |
|---|---|---|
| D1 | P0.1, P0.3 (validate + idempotent complete) | 2 test case trong P0 chạy đúng |
| D2 | P0.2, P0.5 (nhắc nhở: snapshot cũ, payload validate) | `ZRANGE reminders:due` đúng sau khi sửa |
| D3 | P0.4, P0.6 (Neo4j delete/relink + constraint) | `SHOW CONSTRAINTS`; gợi ý không còn sự kiện ma |
| D4 | P0.7, P2.4 (log best-effort, health per-DB) | Tắt Cassandra: API vẫn 201 |
| D5 | P1.4 (seed hợp nhất 4 CSDL) | Đăng nhập `an`: xếp hạng/lịch sử/gợi ý đều có dữ liệu |
| D6 | P1.1, P1.2, P1.3 (Cassandra: login_logs, counter, bảng theo action) | `/logs/history/<action>` trả đúng |
| D7 | P1.5, P1.6 (leaderboard có tên, cursor + cache key) | 250 sự kiện phân trang đúng |
| D8 | P2.1, P2.2, P2.3 (helmet/cors/rate-limit, verify JWT, OTP) | `curl` bị 429 sau 10 lần login sai |
| D9 | P2.5 (compose healthcheck + service backend) | `docker compose up -d` rồi `curl /api/health` = 200 |
| D10 | P2.6 (vitest + supertest + lint) | `npm test` xanh |
| D11 | P3.1 (UI sửa + lọc + phân trang) | Ảnh chụp UI mới |
| D12 | P3.2 hoặc P3.3 (email thật **hoặc** đồ thị trực quan) | Ảnh hộp thư / ảnh đồ thị |
| D13 | P3.4 (SRS, DATABASE_MODEL, TESTING) | 3 file trong `docs/` |
| D14 | Chụp lại toàn bộ ảnh, cập nhật báo cáo, đóng gói | `.docx` + PDF, demo trơn 5 phút |

**Nếu chỉ có 3 ngày trước hạn:** làm P0.1 → P0.2 → P0.3 → P1.4 → P0.4. Đây là 5 mục hội đồng dễ thử nhất và sửa nhanh nhất.

---

## 7. Phụ thuộc giữa các mục

```
P1.4 (seed hợp nhất) ──► P1.1 (login_logs/counter cần user thật) ──► P1.3
        └──────────────► P3.1 (UI demo cần dữ liệu nhiều user)
P0.6 (constraint) ──► P0.4 (delete/relink chạy nhanh, không sinh trùng)
P0.7 (log best-effort) ──► P2.6.3 (test tắt Cassandra)
P1.2 (bảng activity_by_action) ──► P1.1 (cùng một chỗ ghi log)
```

Làm **P1.4 trước P1.1** vì nếu không, log/counter sẽ ghi vào ID giả rồi phải seed lại.

---

## 8. Những gì đang tốt — giữ nguyên, đừng "cải tiến"

Ghi lại để tránh refactor phá thứ đang chạy tốt, và để đưa vào phần "ưu điểm" của báo cáo:

- **Phân vai 4 CSDL rõ ràng, không gượng ép**: Mongo = nghiệp vụ, Redis = cache/session/queue/leaderboard, Cassandra = log/time-series, Neo4j = quan hệ/gợi ý. Mỗi CSDL giải đúng một bài toán mà CSDL khác làm dở. Đây là điểm mạnh nhất của đồ án.
- **Sorted set làm hàng đợi nhắc nhở** (`redisService.js:53-70`) với `score = timestamp`: đúng mô hình, `ZRANGEBYSCORE` O(log N), tốt hơn poll Mongo.
- **Partition key `(user_id, year_month)`** cho `activity_logs`: tránh partition nóng, đúng nguyên tắc Cassandra.
- **Khoá phân tán `SET NX EX`** cho cron (`redisService.js:86-89`): có ý thức về multi-instance, hiếm đồ án có.
- **Nhãn "nguồn: redis-cache / mongodb"** trong UI: biến cache thành thứ *nhìn thấy được* khi demo — cực kỳ hiệu quả khi bảo vệ.
- **Cypher gợi ý** (`graphService.js:66-100`) dùng `collect`, `count`, `shortestPath` đúng chỗ; `NOT (u)-[:CREATED]->(e)` loại sự kiện của chính mình — chi tiết tốt.
- **Không dùng CSDL quan hệ nào**, đúng yêu cầu hướng đồ án trong `PLAN.md`.

---

## 9. Checklist nghiệm thu tổng

- [ ] P0.1 Gửi `PUT` có `userId` khác → dữ liệu không đổi chủ, trả 400/200 nhưng bỏ field
- [ ] P0.2 Sửa nhắc 30→60 phút → `reminders:due` chỉ còn 1 entry `:60`
- [ ] P0.3 Bấm Hoàn thành 3 lần → điểm +1 lần
- [ ] P0.4 Xoá sự kiện → `MATCH (e:Event {id})` rỗng; Gợi ý không còn nó
- [ ] P0.5 Cron chạy 5 phút → 0 dòng `[REMINDER] error`
- [ ] P0.6 `SHOW CONSTRAINTS` có 3 constraint
- [ ] P0.7 Tắt Cassandra → login + tạo sự kiện vẫn thành công
- [ ] P1.1 `login_logs` có dòng; `daily-stats` khớp
- [ ] P1.2 Tạo 60 log nhiễu → lọc theo action vẫn đúng
- [x] P1.3 `/logs/daily-stats` không đọc 1000 dòng
- [x] P1.4 Đăng nhập `an` thấy dữ liệu ở cả 4 trang (Lịch trình/Lịch sử/Gợi ý/Xếp hạng)
- [x] P1.5 Xếp hạng hiện username
- [ ] P1.6 250 sự kiện phân trang đúng; header `X-Cache` hoạt động
- [ ] P2.1-2.3 `curl` bị 429; không còn `devCode` ở production mode
- [ ] P2.4 `/api/health` trả trạng thái từng DB; tắt 1 DB → 503
- [ ] P2.5 `docker compose up -d` một lệnh là đủ
- [ ] P2.6 `npm test` + `npm run lint` xanh
- [ ] P3.x UI sửa/lọc, email hoặc đồ thị, 3 tài liệu `docs/`

---

*Tài liệu này không thay đổi mã nguồn. Mọi thay đổi đề xuất nên làm trên nhánh riêng `feat/cai-tien-p0` và commit theo từng mục P0.x để dễ rollback.*
