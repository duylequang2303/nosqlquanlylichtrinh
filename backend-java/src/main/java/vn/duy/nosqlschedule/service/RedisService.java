package vn.duy.nosqlschedule.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ZSetOperations;
import org.springframework.stereotype.Service;
import vn.duy.nosqlschedule.domain.redis.RedisKeys;

import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Service
@RequiredArgsConstructor
public class RedisService {

    private final StringRedisTemplate redis;
    private final ObjectMapper objectMapper;

    public void setSession(String token, String userId, long ttlSeconds) {
        redis.opsForValue().set(RedisKeys.SESSION + token, userId, Duration.ofSeconds(ttlSeconds));
    }

    public String getSession(String token) {
        return redis.opsForValue().get(RedisKeys.SESSION + token);
    }

    public void destroySession(String token) {
        redis.delete(RedisKeys.SESSION + token);
    }

    public void setOtp(String email, String code, long ttlSeconds) {
        redis.opsForValue().set(RedisKeys.OTP + email, code, Duration.ofSeconds(ttlSeconds));
    }

    public String getOtp(String email) {
        return redis.opsForValue().get(RedisKeys.OTP + email);
    }

    public void deleteOtp(String email) {
        redis.delete(RedisKeys.OTP + email);
    }

    public void cacheEvents(String userId, Object items, long ttlSeconds) {
        try {
            redis.opsForValue().set(RedisKeys.CACHE_EVENTS + userId,
                    objectMapper.writeValueAsString(items), Duration.ofSeconds(ttlSeconds));
        } catch (Exception ignored) {
        }
    }

    public String getCachedEvents(String userId) {
        return redis.opsForValue().get(RedisKeys.CACHE_EVENTS + userId);
    }

    public void invalidateEvents(String userId) {
        redis.delete(RedisKeys.CACHE_EVENTS + userId);
    }

    public void scheduleReminder(String reminderId, long runAtMs, Object payload) {
        try {
            redis.opsForZSet().add(RedisKeys.REMINDERS_DUE, reminderId, runAtMs);
            long ttlMs = Math.max(runAtMs - System.currentTimeMillis(), 60_000L) + 86_400_000L;
            redis.opsForValue().set(RedisKeys.REMINDER_PAYLOAD + reminderId,
                    objectMapper.writeValueAsString(payload), Duration.ofMillis(ttlMs));
        } catch (Exception ignored) {
        }
    }

    public List<String> dueReminderIds(long nowMs) {
        Set<String> ids = redis.opsForZSet().rangeByScore(RedisKeys.REMINDERS_DUE, 0, nowMs);
        return ids == null ? List.of() : new ArrayList<>(ids);
    }

    public String getReminderPayload(String reminderId) {
        return redis.opsForValue().get(RedisKeys.REMINDER_PAYLOAD + reminderId);
    }

    public void removeReminder(String reminderId) {
        redis.opsForZSet().remove(RedisKeys.REMINDERS_DUE, reminderId);
        redis.delete(RedisKeys.REMINDER_PAYLOAD + reminderId);
    }

    public void addPoints(String userId, int points) {
        redis.opsForZSet().incrementScore(RedisKeys.LEADERBOARD, userId, points);
    }

    public List<Map<String, Object>> leaderboard(int top) {
        if (top <= 0) return new ArrayList<>();
        top = Math.min(top, 1000);
        Set<ZSetOperations.TypedTuple<String>> tuples =
                redis.opsForZSet().reverseRangeWithScores(RedisKeys.LEADERBOARD, 0, top - 1);
        List<Map<String, Object>> out = new ArrayList<>();
        if (tuples == null) return out;
        for (ZSetOperations.TypedTuple<String> tuple : tuples) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("userId", tuple.getValue());
            row.put("points", tuple.getScore() == null ? 0L : tuple.getScore().longValue());
            out.add(row);
        }
        return out;
    }

    public boolean acquireLock(String name, long ttlSeconds) {
        Boolean ok = redis.opsForValue().setIfAbsent(RedisKeys.JOB_LOCK + name, "1", Duration.ofSeconds(ttlSeconds));
        return Boolean.TRUE.equals(ok);
    }
}
