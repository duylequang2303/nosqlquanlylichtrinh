package vn.duy.nosqlschedule.domain.cassandra;

import java.time.Instant;

public record ActivityLog(
        String userId,
        String yearMonth,
        Instant eventTime,
        String action,
        String targetId,
        String metadata
) {
}
