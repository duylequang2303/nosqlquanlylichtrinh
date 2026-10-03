import 'dotenv/config';
import { connectRedis, getRedis } from '../src/config/redis.js';

async function main() {
  const r = connectRedis();
  await r.ping();
  console.log('[Redis] connected');

  // 1) Cache mau
  await r.set('cache:user:u1', JSON.stringify({ id: 'u1', username: 'an' }), 'EX', 300);

  // 2) OTP mau (het han 5 phut)
  await r.set('otp:an@example.com', '123456', 'EX', 300);

  // 3) Session mau
  await r.set('session:demo-token', 'u1', 'EX', 86400);

  // 4) Leaderboard
  await r.del('leaderboard:productivity');
  await r.zadd('leaderboard:productivity', 120, 'u1', 95, 'u2', 140, 'u3');

  // 5) Hang doi nhac nho (sorted set, score = timestamp ms)
  await r.del('reminders:due');
  const now = Date.now();
  await r.zadd('reminders:due', now + 60000, 'demo:15', now + 120000, 'demo:30');

  console.log('[Redis] Seeded cache/otp/session/leaderboard/reminders');
  await getRedis().quit();
}

main().catch((err) => {
  console.error('[Redis] Seed failed:', err.message);
  process.exit(1);
});
