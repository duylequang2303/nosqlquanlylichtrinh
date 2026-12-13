package vn.duy.nosqlschedule.domain.redis;

public final class RedisKeys {
    public static final String SESSION = "session:";
    public static final String OTP = "otp:";
    public static final String CACHE_EVENTS = "cache:events:";
    public static final String LEADERBOARD = "leaderboard:productivity";
    public static final String REMINDERS_DUE = "reminders:due";
    public static final String REMINDER_PAYLOAD = "reminder:payload:";
    public static final String JOB_LOCK = "lock:job:";

    private RedisKeys() {
    }
}
