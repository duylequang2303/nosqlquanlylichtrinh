package vn.duy.nosqlschedule.service;

import com.datastax.oss.driver.api.core.CqlSession;
import com.datastax.oss.driver.api.core.DefaultConsistencyLevel;
import com.datastax.oss.driver.api.core.cql.BoundStatement;
import com.datastax.oss.driver.api.core.cql.PreparedStatement;
import com.datastax.oss.driver.api.core.cql.Row;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Slf4j
@Service
@RequiredArgsConstructor
public class CassandraService {

    private static final DefaultConsistencyLevel CONSISTENCY = DefaultConsistencyLevel.LOCAL_QUORUM;
    private static final DateTimeFormatter MONTH = DateTimeFormatter.ofPattern("yyyy-MM");

    private final CqlSession session;
    private final ObjectMapper objectMapper;

    private void execute(PreparedStatement statement, Object... values) {
        BoundStatement bound = statement.bind(values);
        bound.setConsistencyLevel(CONSISTENCY);
        session.execute(bound);
    }

    public void logActivity(String userId, String action, String targetId, Map<String, Object> metadata) {
        if (userId == null || userId.isBlank()) {
            log.warn("[LOG] bo qua {}: thieu userId", action);
            return;
        }
        Instant now = Instant.now();
        String yearMonth = MONTH.format(now.atZone(ZoneId.systemDefault()));
        String meta = toJson(metadata);

        try {
            execute(session.prepare("""
                    INSERT INTO activity_logs
                      (user_id, year_month, event_time, action, target_id, metadata)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """), userId, yearMonth, now, action, targetId, meta);
        } catch (Exception e) {
            log.warn("[LOG] loi ghi nhat ky {}: {}", action, e.getMessage());
            return;
        }

        try {
            execute(session.prepare("""
                    INSERT INTO activity_by_action
                      (user_id, action, year_month, event_time, target_id, metadata)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """), userId, action, yearMonth, now, targetId, meta);
        } catch (Exception e) {
            log.warn("[LOG] loi ghi activity_by_action {}: {}", action, e.getMessage());
        }

        try {
            incrDailyStat(userId, LocalDate.now(), action);
        } catch (Exception e) {
            log.warn("[STAT] loi cap nhat dem ngay {}: {}", action, e.getMessage());
        }
    }

    public void logLogin(String userId, String ip, String device, boolean success) {
        if (userId == null || userId.isBlank()) return;
        try {
            Instant now = Instant.now();
            execute(session.prepare("""
                    INSERT INTO login_logs (user_id, login_date, event_time, ip, device, success)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """), userId, LocalDate.now(), now, ip, device, success);
        } catch (Exception e) {
            log.warn("[LOGIN] loi ghi lich su dang nhap: {}", e.getMessage());
        }
    }

    public void incrDailyStat(String userId, LocalDate day, String action) {
        execute(session.prepare("""
                UPDATE daily_activity_stats SET total = total + 1
                WHERE user_id = ? AND day = ? AND action = ?
                """), userId, day, action);
    }

    public List<Map<String, Object>> getActivityHistory(String userId, String yearMonth, int limit) {
        BoundStatement bound = session.prepare("""
                SELECT user_id, event_time, action, target_id, metadata
                FROM activity_logs WHERE user_id = ? AND year_month = ?
                LIMIT ?
                """).bind(userId, yearMonth, limit);
        bound.setConsistencyLevel(CONSISTENCY);
        List<Map<String, Object>> out = new ArrayList<>();
        for (Row row : session.execute(bound)) {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("user_id", row.getString("user_id"));
            item.put("event_time", row.getInstant("event_time"));
            item.put("action", row.getString("action"));
            item.put("target_id", row.isNull("target_id") ? null : row.getString("target_id"));
            item.put("metadata", row.isNull("metadata") ? null : row.getString("metadata"));
            out.add(item);
        }
        return out;
    }

    public List<Map<String, Object>> getActivityByAction(String userId, String yearMonth, String action, int limit) {
        BoundStatement bound = session.prepare("""
                SELECT user_id, action, year_month, event_time, target_id, metadata
                FROM activity_by_action WHERE user_id = ? AND action = ? AND year_month = ?
                LIMIT ?
                """).bind(userId, action, yearMonth, limit);
        bound.setConsistencyLevel(CONSISTENCY);
        List<Map<String, Object>> out = new ArrayList<>();
        for (Row row : session.execute(bound)) {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("user_id", row.getString("user_id"));
            item.put("action", row.getString("action"));
            item.put("year_month", row.getString("year_month"));
            item.put("event_time", row.getInstant("event_time"));
            item.put("target_id", row.isNull("target_id") ? null : row.getString("target_id"));
            item.put("metadata", row.isNull("metadata") ? null : row.getString("metadata"));
            out.add(item);
        }
        return out;
    }

    public List<Map<String, Object>> getDailyCounts(String userId, String yearMonth) {
        LocalDate start = LocalDate.parse(yearMonth + "-01");
        LocalDate end = start.withDayOfMonth(start.lengthOfMonth());
        BoundStatement bound = session.prepare("""
                SELECT day, action, total FROM daily_activity_stats
                WHERE user_id = ? AND day >= ? AND day <= ?
                """).bind(userId, start, end);
        bound.setConsistencyLevel(CONSISTENCY);

        Map<String, Long> counts = new LinkedHashMap<>();
        for (Row row : session.execute(bound)) {
            String day = String.valueOf(row.getLocalDate("day"));
            long total = row.getLong("total");
            counts.merge(day, total, Long::sum);
        }
        List<Map<String, Object>> out = new ArrayList<>();
        counts.entrySet().stream()
                .filter(e -> e.getValue() > 0)
                .sorted(Map.Entry.comparingByKey())
                .forEach(e -> {
                    Map<String, Object> item = new LinkedHashMap<>();
                    item.put("day", e.getKey());
                    item.put("count", e.getValue());
                    out.add(item);
                });
        return out;
    }

    private String toJson(Map<String, Object> metadata) {
        if (metadata == null) return null;
        try {
            return objectMapper.writeValueAsString(metadata);
        } catch (Exception e) {
            return null;
        }
    }
}
