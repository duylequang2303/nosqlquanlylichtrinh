import 'dotenv/config';
import bcrypt from 'bcryptjs';
import mongoose from 'mongoose';
import User from '../src/models/User.js';
import Event from '../src/models/Event.js';
import Note from '../src/models/Note.js';

async function main() {
  await mongoose.connect(process.env.MONGO_URI || 'mongodb://localhost:27017/schedule_reminder');
  console.log('[MongoDB] connected');

  const passwordHash = await bcrypt.hash('password123', 10);
  const user = await User.findOneAndUpdate(
    { username: 'an' },
    { username: 'an', email: 'an@example.com', passwordHash, fullName: 'Nguyen Van An' },
    { upsert: true, new: true }
  );

  await Event.deleteMany({ userId: String(user._id) });
  await Note.deleteMany({ userId: String(user._id) });

  const base = Date.now();
  const events = await Event.insertMany([
    {
      userId: String(user._id),
      title: 'Hop nhom do an NoSQL',
      description: 'Thao luan SRS va Database Model',
      location: 'Thu vien truong',
      startAt: new Date(base + 24 * 3600 * 1000),
      endAt: new Date(base + 24 * 3600 * 1000 + 3600 * 1000),
      tags: ['cong-viec', 'hoc-tap'],
      priority: 'high',
      reminders: [{ minutesBefore: 30, channel: 'push' }],
      checklist: [{ text: 'Chuan bi SRS', done: false }],
    },
    {
      userId: String(user._id),
      title: 'Di boi buoi sang',
      location: 'Cong vien',
      startAt: new Date(base + 2 * 24 * 3600 * 1000),
      endAt: new Date(base + 2 * 24 * 3600 * 1000 + 1800 * 1000),
      tags: ['the-thao', 'suc-khoe'],
      priority: 'low',
      reminders: [{ minutesBefore: 15, channel: 'push' }],
    },
    {
      userId: String(user._id),
      title: 'On thi cuoi ky',
      location: 'Nha',
      startAt: new Date(base + 3 * 24 * 3600 * 1000),
      endAt: new Date(base + 3 * 24 * 3600 * 1000 + 7200 * 1000),
      tags: ['hoc-tap'],
      priority: 'high',
      reminders: [
        { minutesBefore: 60, channel: 'push' },
        { minutesBefore: 10, channel: 'email' },
      ],
    },
  ]);

  await Note.insertMany([
    {
      userId: String(user._id),
      eventId: String(events[0]._id),
      title: 'Y tuong do an',
      content: 'Dung MongoDB cho du lieu chinh, Redis cache, Cassandra log, Neo4j goi y.',
      tags: ['hoc-tap'],
      pinned: true,
    },
  ]);

  console.log(`[MongoDB] Seeded user=${user.username}, ${events.length} events, 1 note`);
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error('[MongoDB] Seed failed:', err.message);
  process.exit(1);
});
