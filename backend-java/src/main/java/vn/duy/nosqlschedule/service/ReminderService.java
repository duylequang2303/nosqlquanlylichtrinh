package vn.duy.nosqlschedule.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import vn.duy.nosqlschedule.domain.mongo.Event;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Slf4j
@Service
@RequiredArgsConstructor
public class ReminderService {

    private final RedisService redisService;
    private final CassandraService cassandraService;
    private final NotificationWebSocketHandler notifier;
    private final ObjectMapper objectMapper;

    public void scheduleEventReminders(Event event) {
        if (event.getStartAt() == null || event.getReminders() == null) return;
        long startAt = event.getStartAt().toEpochMilli();
        for (Event.Reminder reminder : event.getReminders()) {
            if (reminder.getMinutesBefore() == null) continue;
            long runAt = startAt - reminder.getMinutesBefore() * 60_000L;
            if (runAt <= System.currentTimeMillis()) continue;
            String reminderId = event.getId().toHexString() + ":" + reminder.getMinutesBefore();
            Map<String, Object> payload = new LinkedHashMap<>();
            payload.put("eventId", event.getId().toHexString());
            payload.put("userId", event.getUserId());
            payload.put("title", event.getTitle());
            payload.put("channel", reminder.getChannel() == null ? "push" : reminder.getChannel());
            payload.put("minutesBefore", reminder.getMinutesBefore());
            redisService.scheduleReminder(reminderId, runAt, payload);
        }
    }

    public void cancelEventReminders(Event event) {
        if (event.getReminders() == null) return;
        for (Event.Reminder reminder : event.getReminders()) {
            if (reminder.getMinutesBefore() == null) continue;
            redisService.removeReminder(event.getId().toHexString() + ":" + reminder.getMinutesBefore());
        }
    }

    @Scheduled(fixedDelay = 60_000, initialDelay = 30_000)
    public void processDueReminders() {
        try {
            boolean locked = redisService.acquireLock("reminder-job", 25);
            if (!locked) return;

            List<String> due = redisService.dueReminderIds(System.currentTimeMillis());
            int processed = 0;
            for (String reminderId : due) {
                String raw = redisService.getReminderPayload(reminderId);
                Map<String, Object> payload = null;
                if (raw != null) {
                    try {
                        payload = objectMapper.readValue(raw, new TypeReference<>() {
                        });
                    } catch (Exception ignored) {
                    }
                }
                if (payload == null || payload.get("userId") == null || payload.get("eventId") == null) {
                    redisService.removeReminder(reminderId);
                    log.warn("[REMINDER] bo qua {}: payload thieu userId/eventId", reminderId);
                    continue;
                }

                String userId = String.valueOf(payload.get("userId"));
                String eventId = String.valueOf(payload.get("eventId"));
                String title = payload.get("title") == null ? "" : String.valueOf(payload.get("title"));
                log.info("[REMINDER] -> user={} \"{}\" (truoc {}p)", userId, title, payload.get("minutesBefore"));

                try {
                    cassandraService.logActivity(userId, "reminder_sent", eventId,
                            Map.of("channel", String.valueOf(payload.get("channel")), "title", title));
                } catch (Exception e) {
                    log.warn("[REMINDER] loi ghi nhat ky: {}", e.getMessage());
                }

                Map<String, Object> message = new LinkedHashMap<>();
                message.put("type", "reminder_due");
                message.put("eventId", eventId);
                message.put("userId", userId);
                message.put("title", title);
                message.put("minutesBefore", payload.get("minutesBefore"));
                message.put("at", Instant.now().toString());
                notifier.broadcast(message);

                redisService.removeReminder(reminderId);
                processed++;
            }
            if (processed > 0) log.info("[CRON] da xu ly {} nhac nho", processed);
        } catch (Exception e) {
            log.warn("[CRON] loi xu ly nhac nho: {}", e.getMessage());
        }
    }
}
