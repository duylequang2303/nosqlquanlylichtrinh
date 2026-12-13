package vn.duy.nosqlschedule.domain.cassandra;

import java.time.LocalDate;

public record DailyActivityStat(
        String userId,
        LocalDate day,
        String action,
        long total
) {
}
