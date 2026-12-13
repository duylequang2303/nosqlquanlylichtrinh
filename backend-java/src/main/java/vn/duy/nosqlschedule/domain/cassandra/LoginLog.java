package vn.duy.nosqlschedule.domain.cassandra;

import java.time.Instant;
import java.time.LocalDate;

public record LoginLog(
        String userId,
        LocalDate loginDate,
        Instant eventTime,
        String ip,
        String device,
        boolean success
) {
}
