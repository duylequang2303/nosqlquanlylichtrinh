-- TTL 90 ngày cho các bảng log (7776000 giây).
-- Bảng counter daily_activity_stats không đặt TTL để không mất số liệu tổng.
ALTER TABLE schedule_reminder.activity_logs
  WITH default_time_to_live = 7776000;

ALTER TABLE schedule_reminder.activity_by_action
  WITH default_time_to_live = 7776000;

ALTER TABLE schedule_reminder.login_logs
  WITH default_time_to_live = 7776000;
