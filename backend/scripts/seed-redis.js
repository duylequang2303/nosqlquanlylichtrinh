import 'dotenv/config';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { connectRedis, getRedis } from '../src/config/redis.js';

// Moi khoa cua Redis deu dung ma chuan (ObjectId cua user trong MongoDB),
// lay tu database/seed-demo.json do seed-mongo.js ghi ra.
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEMO_FILE = path.resolve(__dirname, '../../database/seed-demo.json');

function loadDemo() {
  if (!fs.existsSync(DEMO_FILE)) {
    throw new Error('Thiếu database/seed-demo.json — chạy npm run seed:mongo trước');
  }
  return JSON.parse(fs.readFileSync(DEMO_FILE, 'utf-8'));
}

async function main() {
  const demo = loadDemo();
  const byName = new Map(demo.users.map((u) => [u.username, u]));
  const an = byName.get('an');
  if (!an) throw new Error('seed-demo.json không có người dùng an');

  const r = connectRedis();
  await r.ping();
  console.log('[Redis] connected');

  // 1) Cache mau + phien mau (dung ma chuan)
  await r.set(`cache:user:${an.id}`, JSON.stringify({ id: an.id, username: an.username }), 'EX', 300);
  await r.set('session:demo-token', an.id, 'EX', 86400);

  // 2) OTP mau (het han 5 phut)
  await r.set('otp:an@example.com', '123456', 'EX', 300);

  // 3) Bang xep hang: cung ba nguoi dung demo, cung ma chuan
  await r.del('leaderboard:productivity');
  const diem = { an: 120, binh: 95, chi: 140 };
  for (const [username, points] of Object.entries(diem)) {
    const user = byName.get(username);
    if (user) await r.zadd('leaderboard:productivity', points, user.id);
  }

  // 4) Hang doi nhac nho: lay dung su kien that cua an (co reminders) lam payload
  await r.del('reminders:due');
  await r.del('reminder:payload:e1:30', 'reminder:payload:e2:15');
  await r.del('cache:user:u1');

  const now = Date.now();
  const anReminders = demo.events
    .filter((e) => e.userId === an.id && (e.reminders || []).length > 0)
    .flatMap((e) => e.reminders.map((rem) => ({ event: e, rem })))
    .slice(0, 2);

  let offset = 1;
  for (const { event, rem } of anReminders) {
    const reminderId = `${event.id}:${rem.minutesBefore}`;
    await r
      .multi()
      .zadd('reminders:due', now + offset * 60000, reminderId)
      .set(
        `reminder:payload:${reminderId}`,
        JSON.stringify({
          eventId: event.id,
          userId: an.id,
          title: event.title,
          channel: rem.channel || 'push',
          minutesBefore: rem.minutesBefore,
        }),
        'EX',
        60 * 60 * 24 * 7
      )
      .exec();
    offset += 1;
  }

  console.log(
    `[Redis] Seeded cache/session/otp, leaderboard ${Object.keys(diem).length} người dùng, ${anReminders.length} nhắc nhở của ${an.username}`
  );
  await getRedis().quit();
}

main().catch((err) => {
  console.error('[Redis] Seed failed:', err.message);
  process.exit(1);
});
