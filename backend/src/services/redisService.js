import { randomUUID } from 'node:crypto';
import { getRedis } from '../config/redis.js';

const RELEASE_LOCK_SCRIPT = `
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
`;

const EXTEND_LOCK_SCRIPT = `
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('EXPIRE', KEYS[1], tonumber(ARGV[2]))
end
return 0
`;

// Lay cac nhac den han va xoa khoi sorted set trong cung mot lan chay:
// hai tien trinh cron khong the cung claim mot phan tu.
const CLAIM_DUE_SCRIPT = `
local ids = redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1], 'LIMIT', 0, tonumber(ARGV[2]))
local out = {}
for i = 1, #ids do
  local id = ids[i]
  redis.call('ZREM', KEYS[1], id)
  local payloadKey = KEYS[2] .. id
  local raw = redis.call('GET', payloadKey)
  if raw then
    redis.call('DEL', payloadKey)
  end
  out[#out + 1] = id
  out[#out + 1] = raw or ''
end
return out
`;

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
  async getDueReminders(nowMs, limit = 100) {
    const flat = await getRedis().eval(
      CLAIM_DUE_SCRIPT,
      2,
      PREFIX.remindersDue,
      'reminder:payload:',
      String(nowMs),
      String(limit)
    );
    const result = [];
    for (let i = 0; i < flat.length; i += 2) {
      const id = flat[i];
      const raw = flat[i + 1];
      let payload = null;
      if (raw) {
        try {
          payload = JSON.parse(raw);
        } catch (err) {
          // Payload hong: tra null de tang xu ly co the loai bo an toan
          payload = null;
        }
      }
      result.push({ id, payload });
    }
    return result;
  },
  async removeReminder(reminderId) {
    await getRedis().multi().zrem(PREFIX.remindersDue, reminderId).del(`reminder:payload:${reminderId}`).exec();
  },

  // ---- Diem nang suat ca nhan (Sorted Set) ----
  async addProductivityPoints(userId, points) {
    await getRedis().zincrby(PREFIX.leaderboard, points, userId);
  },
  async getPoints(userId) {
    const diem = await getRedis().zscore(PREFIX.leaderboard, userId);
    return Number(diem) || 0;
  },

  // ---- Distributed job lock ----
  async acquireLock(name, ttlSeconds = 30) {
    const value = randomUUID();
    const res = await getRedis().set(PREFIX.jobLock + name, value, 'NX', 'EX', ttlSeconds);
    return res === 'OK' ? value : null;
  },
  // Chi xoa khoa neu value con dung la cua minh: khoa da het han va tien trinh khac
  // vua lay duoc thi khong bi xoa nham.
  async releaseLock(name, value) {
    if (!value) return false;
    const res = await getRedis().eval(RELEASE_LOCK_SCRIPT, 1, PREFIX.jobLock + name, value);
    return res === 1;
  },
  async extendLock(name, value, ttlSeconds = 30) {
    if (!value) return false;
    const res = await getRedis().eval(EXTEND_LOCK_SCRIPT, 1, PREFIX.jobLock + name, value, String(ttlSeconds));
    return res === 1;
  },
};

export default redisService;
