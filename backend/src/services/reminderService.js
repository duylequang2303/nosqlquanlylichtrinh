import { v4 as uuidv4 } from 'uuid';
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

// Xu ly cac nhac nho den han: gui + ghi log Cassandra + xoa khoi queue
export async function processDueReminders(now = new Date()) {
  const lock = await redisService.acquireLock('reminder-job', 25);
  if (!lock) return { skipped: true, processed: 0 };

  const due = await redisService.getDueReminders(now.getTime());
  let processed = 0;

  for (const item of due) {
    const payload = item.payload || {};
    try {
      // TODO: tich hop kenh gui that (email/push/sms). Hien ghi log mo phong.
      console.log(`[REMINDER] -> user=${payload.userId} "${payload.title}" (truoc ${payload.minutesBefore}p)`);

      await logActivity({
        userId: payload.userId,
        action: 'reminder_sent',
        targetId: payload.eventId,
        metadata: { channel: payload.channel, title: payload.title },
      });
      await redisService.removeReminder(item.id);
      processed += 1;
    } catch (err) {
      console.error('[REMINDER] error', item.id, err.message);
    }
  }
  return { skipped: false, processed };
}
