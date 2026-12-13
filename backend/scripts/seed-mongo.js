import 'dotenv/config';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import bcrypt from 'bcryptjs';
import mongoose from 'mongoose';
import User from '../src/models/User.js';
import Event from '../src/models/Event.js';
import Note from '../src/models/Note.js';

// Nguon su that ve danh tinh nguoi dung demo: MongoDB.
// _id (ObjectId) cua tung user duoc dung lam ma chuan cho ca bon CSDL;
// file seed-demo.json chuyen ma do sang seed-redis / seed-cassandra / seed-neo4j.
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEMO_FILE = path.resolve(__dirname, '../../database/seed-demo.json');

const DEMO_USERS = [
  { username: 'an', email: 'an@example.com', fullName: 'Nguyễn Văn An' },
  { username: 'binh', email: 'binh@example.com', fullName: 'Trần Thị Bình' },
  { username: 'chi', email: 'chi@example.com', fullName: 'Lê Thị Chi' },
  { username: 'dung', email: 'dung@example.com', fullName: 'Phạm Văn Dũng' },
];

function eventsFor(username, base) {
  const hours = (n) => n * 3600 * 1000;
  const days = (n) => n * 24 * 3600 * 1000;
  if (username === 'an') {
    return [
      {
        title: 'Họp nhóm đồ án NoSQL',
        description: 'Thảo luận SRS và Database Model',
        location: 'Thư viện trường',
        startAt: new Date(base + days(1)),
        endAt: new Date(base + days(1) + hours(1)),
        tags: ['cong-viec', 'hoc-tap'],
        priority: 'high',
        reminders: [{ minutesBefore: 30, channel: 'push' }],
        checklist: [{ text: 'Chuẩn bị SRS', done: false }],
      },
      {
        title: 'Đi bộ buổi sáng',
        location: 'Công viên',
        startAt: new Date(base + days(2)),
        endAt: new Date(base + days(2) + hours(0.5)),
        tags: ['the-thao', 'suc-khoe'],
        priority: 'low',
        reminders: [{ minutesBefore: 15, channel: 'push' }],
      },
      {
        title: 'Ôn thi cuối kỳ',
        location: 'Nhà',
        startAt: new Date(base + days(3)),
        endAt: new Date(base + days(3) + hours(2)),
        tags: ['hoc-tap'],
        priority: 'high',
        reminders: [
          { minutesBefore: 60, channel: 'push' },
          { minutesBefore: 10, channel: 'email' },
        ],
      },
    ];
  }
  if (username === 'binh') {
    return [
      {
        title: 'Họp câu lạc bộ học tập',
        location: 'Phòng B204',
        startAt: new Date(base + days(2) + hours(2)),
        endAt: new Date(base + days(2) + hours(3)),
        tags: ['hoc-tap', 'cong-viec'],
        priority: 'medium',
      },
      {
        title: 'Chuẩn bị bài thuyết trình',
        location: 'Nhà',
        startAt: new Date(base + days(4)),
        endAt: new Date(base + days(4) + hours(1.5)),
        tags: ['hoc-tap'],
        priority: 'medium',
      },
    ];
  }
  if (username === 'chi') {
    return [
      {
        title: 'Khám sức khoẻ định kỳ',
        location: 'Bệnh viện quận',
        startAt: new Date(base + days(3) + hours(1)),
        endAt: new Date(base + days(3) + hours(2)),
        tags: ['suc-khoe'],
        priority: 'high',
      },
      {
        title: 'Ôn tập nhóm NoSQL',
        location: 'Thư viện trường',
        startAt: new Date(base + days(5)),
        endAt: new Date(base + days(5) + hours(2)),
        tags: ['hoc-tap'],
        priority: 'medium',
      },
    ];
  }
  return [
    {
      title: 'Về quê thăm gia đình',
      location: 'Quê nhà',
      startAt: new Date(base + days(6)),
      endAt: new Date(base + days(7)),
      tags: ['gia-dinh'],
      priority: 'low',
    },
  ];
}

async function main() {
  await mongoose.connect(process.env.MONGO_URI || 'mongodb://localhost:27017/schedule_reminder');
  console.log('[MongoDB] connected');

  const passwordHash = await bcrypt.hash('password123', 10);
  const base = Date.now();

  const users = [];
  const events = [];

  for (const demo of DEMO_USERS) {
    // upsert theo username: chay lai nhieu lan van giu nguyen _id, khong sinh user trung
    const user = await User.findOneAndUpdate(
      { username: demo.username },
      { ...demo, passwordHash },
      { upsert: true, new: true, setDefaultsOnInsert: true }
    );

    await Event.deleteMany({ userId: String(user._id) });
    await Note.deleteMany({ userId: String(user._id) });

    const created = await Event.insertMany(
      eventsFor(demo.username, base).map((e) => ({ ...e, userId: String(user._id) }))
    );

    if (demo.username === 'an') {
      await Note.insertMany([
        {
          userId: String(user._id),
          eventId: String(created[0]._id),
          title: 'Ý tưởng đồ án',
          content: 'Dùng MongoDB cho dữ liệu chính, Redis làm cache, Cassandra ghi log, Neo4j gợi ý.',
          tags: ['hoc-tap'],
          pinned: true,
        },
      ]);
    }

    users.push({ id: String(user._id), username: user.username, email: user.email, fullName: user.fullName });
    for (const ev of created) {
      events.push({
        id: String(ev._id),
        userId: String(ev.userId),
        title: ev.title,
        startAt: ev.startAt.toISOString(),
        tags: ev.tags,
        reminders: (ev.reminders || []).map((r) => ({ minutesBefore: r.minutesBefore, channel: r.channel })),
      });
    }

    console.log(`[MongoDB] ${user.username} (${user._id}): ${created.length} sự kiện`);
  }

  // Don ban ghi mo coi: su kien / ghi chu tro toi userId khong con trong bang users
  const allUserIds = (await User.find().select('_id').lean()).map((u) => String(u._id));
  const orphanEvents = await Event.deleteMany({ userId: { $nin: allUserIds } });
  const orphanNotes = await Note.deleteMany({ userId: { $nin: allUserIds } });
  if (orphanEvents.deletedCount || orphanNotes.deletedCount) {
    console.log(
      `[MongoDB] Đã dọn ${orphanEvents.deletedCount} sự kiện và ${orphanNotes.deletedCount} ghi chú mồ côi`
    );
  }

  fs.writeFileSync(
    DEMO_FILE,
    JSON.stringify({ generatedAt: new Date().toISOString(), users, events }, null, 2),
    'utf-8'
  );

  console.log(`[MongoDB] Đã ghi ${DEMO_FILE} (${users.length} người dùng, ${events.length} sự kiện)`);
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error('[MongoDB] Seed failed:', err.message);
  process.exit(1);
});
