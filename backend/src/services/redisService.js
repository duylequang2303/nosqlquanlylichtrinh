import { getRedis } from '../config/redis.js';

const PREFIX = {
  session: 'session:',
  otp: 'otp:',
  cacheEvents: 'cache:events:',
  cacheUser: 'cache:user:',
  leaderboard: 'leaderboard:productivity',
  remindersDue: 'reminders:due',
  jobLock: 'lock:job:',
};

export const redisService = {
  PREFIX,

  // ---- Session (TTL) ----
  async setSession(token, userId, ttlSeconds = 60 * 60 * 24) {
    await getRedis().set(PREFIX.session + token, userId, 'EX', ttlSeconds);
  },
  async getSession(token) {
    return getRedis().get(PREFIX.session + token);
  },
  async destroySession(token) {
    return getRedis().del(PREFIX.session + token);
  },

  // ---- OTP (TTL) ----
  async setOtp(email, code, ttlSeconds = 300) {
    await getRedis().set(PREFIX.otp + email, code, 'EX', ttlSeconds);
  },
  async verifyOtp(email, code) {
    const stored = await getRedis().get(PREFIX.otp + email);
    return stored && stored === code;
  },
  async deleteOtp(email) {
    return getRedis().del(PREFIX.otp + email);
  },

  // ---- Cache (TTL) ----
  async cacheEvents(userId, events, ttlSeconds = 300) {
    await getRedis().set(PREFIX.cacheEvents + userId, JSON.stringify(events), 'EX', ttlSeconds);
  },
  async getCachedEvents(userId) {
    const raw = await getRedis().get(PREFIX.cacheEvents + userId);
    return raw ? JSON.parse(raw) : null;
  },
  async invalidateEvents(userId) {
    return getRedis().del(PREFIX.cacheEvents + userId);
  },

  // ---- Reminder queue (Sorted Set, score = timestamp ms) ----
  async scheduleReminder(reminderId, runAtMs, payload) {
    await getRedis()
      .multi()
      .zadd(PREFIX.remindersDue, runAtMs, reminderId)
      .set(`reminder:payload:${reminderId}`, JSON.stringify(payload), 'EX', 60 * 60 * 24 * 7)
      .exec();
  },
  async getDueReminders(nowMs) {
    const ids = await getRedis().zrangebyscore(PREFIX.remindersDue, 0, nowMs);
    const result = [];
    for (const id of ids) {
      const raw = await getRedis().get(`reminder:payload:${id}`);
      result.push({ id, payload: raw ? JSON.parse(raw) : null });
    }
    return result;
  },
  async removeReminder(reminderId) {
    await getRedis().multi().zrem(PREFIX.remindersDue, reminderId).del(`reminder:payload:${reminderId}`).exec();
  },

  // ---- Leaderboard (Sorted Set) ----
  async addProductivityPoints(userId, points) {
    await getRedis().zincrby(PREFIX.leaderboard, points, userId);
  },
  async getLeaderboard(top = 10) {
    const rows = await getRedis().zrevrange(PREFIX.leaderboard, 0, top - 1, 'WITHSCORES');
    const out = [];
    for (let i = 0; i < rows.length; i += 2) {
      out.push({ userId: rows[i], points: Number(rows[i + 1]) });
    }
    return out;
  },

  // ---- Distributed job lock ----
  async acquireLock(name, ttlSeconds = 30) {
    const res = await getRedis().set(PREFIX.jobLock + name, '1', 'NX', 'EX', ttlSeconds);
    return res === 'OK';
  },
};

export default redisService;
