package vn.duy.nosqlschedule.domain.cassandra;

import java.time.Instant;

public record ActivityByAction(
        String userId,
        String action,
        String yearMonth,
        Instant eventTime,
        String targetId,
        String metadata
) {
}
