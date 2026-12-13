import Event from '../models/Event.js';
import redisService from './redisService.js';
import { logActivity } from './cassandraService.js';

// dat lich nhac nho cho 1 event (Mongo) -> day vao Redis sorted set
export async function scheduleEventReminders(event) {
  const startAt = new Date(event.startAt).getTime();
  const created = [];
  for (const r of event.reminders || []) {
    const runAt = startAt - r.minutesBefore * 60 * 1000;
    if (runAt <= Date.now()) continue;
    const reminderId = `${event._id}:${r.minutesBefore}`;
    await redisService.scheduleReminder(reminderId, runAt, {
      eventId: String(event._id),
      userId: event.userId,
      title: event.title,
      channel: r.channel,
      minutesBefore: r.minutesBefore,
    });
    created.push({ reminderId, runAt: new Date(runAt).toISOString() });
  }
  return created;
}

export async function cancelEventReminders(event) {
  for (const r of event.reminders || []) {
    await redisService.removeReminder(`${event._id}:${r.minutesBefore}`);
  }
}

// Gia han khoa khi luot xu ly dai (1 Lua call nen at-least-once khong lam mat khoa)
const LOCK_TTL_SECONDS = 25;
const HEARTBEAT_MS = 10000;

// Xu ly cac nhac nho den han: gui + ghi log Cassandra + xoa khoi queue
export async function processDueReminders(now = new Date()) {
  const lock = await redisService.acquireLock('reminder-job', LOCK_TTL_SECONDS);
  if (!lock) return { skipped: true, processed: 0 };

  const heartbeat = setInterval(() => {
    redisService.extendLock('reminder-job', lock, LOCK_TTL_SECONDS).catch((err) => {
      console.warn('[REMINDER] khong gia han duoc khoa:', err.message);
    });
  }, HEARTBEAT_MS);
  heartbeat.unref?.();

  try {
    const due = await redisService.getDueReminders(now.getTime());
    let processed = 0;

    for (const item of due) {
      const payload = item.payload;
      // Phan tu thieu/khong doc duoc payload da bi claim: bo luon, khong dua lai hang doi.
      if (!payload || typeof payload !== 'object' || !payload.userId || !payload.eventId) {
        console.warn(`[REMINDER] Bo qua ${item.id}: payload thieu userId/eventId hoac khong doc duoc`);
        continue;
      }

      try {
        // TODO: tich hop kenh gui that (email/push/sms). Hien ghi log va danh dau trang thai da nhac.
        console.log(`[REMINDER] -> user=${payload.userId} "${payload.title}" (truoc ${payload.minutesBefore}p)`);
        const ev = await Event.findOne({ _id: payload.eventId, userId: payload.userId });
        if (ev && Array.isArray(ev.reminders)) {
          let changed = false;
          for (const r of ev.reminders) {
            if (r.minutesBefore === payload.minutesBefore) {
              r.sent = true;
              r.sentAt = new Date();
              changed = true;
            }
          }
          if (changed) {
            await ev.save();
            await redisService.invalidateEvents(payload.userId);
          }
        }

        await logActivity({
          userId: payload.userId,
          action: 'reminder_sent',
          targetId: payload.eventId,
          metadata: { channel: payload.channel, title: payload.title, minutesBefore: payload.minutesBefore },
        });
      } catch (err) {
        console.error('[REMINDER] loi ghi nhat ky', item.id, err.message);
      }

      processed += 1;
    }
    return { skipped: false, processed };
  } finally {
    clearInterval(heartbeat);
    try {
      await redisService.releaseLock('reminder-job', lock);
    } catch (err) {
      console.error('[REMINDER] loi giai phong khoa:', err.message);
    }
  }
}
