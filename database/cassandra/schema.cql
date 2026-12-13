-- ============================================================
-- Cassandra schema - Column-family store
-- Vai tro: luu log hoat dong / lich su / time-series
-- Partition key: (user_id, year_month)  |  Clustering key: event_time
-- ============================================================

CREATE KEYSPACE IF NOT EXISTS schedule_reminder
  WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE schedule_reminder;

-- Bang log hoat dong chinh: truy van nhanh theo user + thang, sap xep theo thoi gian
CREATE TABLE IF NOT EXISTS activity_logs (
    user_id     text,
    year_month  text,          -- 'YYYY-MM' (bucket theo thang, tranh partition qua lon)
    event_time  timestamp,
    action      text,
    target_id   text,
    metadata    text,
    PRIMARY KEY ((user_id, year_month), event_time, action)
) WITH CLUSTERING ORDER BY (event_time DESC, action ASC);

-- Bang phu theo chieu hanh dong: moi (user, action) la mot phan vung rieng nen doc
-- "50 lan dang nhap gan nhat" la doc truc tiep partition, khong loc trong ma ung dung.
CREATE TABLE IF NOT EXISTS activity_by_action (
    user_id     text,
    action      text,
    year_month  text,
    event_time  timestamp,
    target_id   text,
    metadata    text,
    PRIMARY KEY ((user_id, action), year_month, event_time)
) WITH CLUSTERING ORDER BY (year_month DESC, event_time DESC);

-- Bang log dang nhap rieng (time-series, partition theo ngay)
CREATE TABLE IF NOT EXISTS login_logs (
    user_id     text,
    login_date  date,
    event_time  timestamp,
    ip          text,
    device      text,
    success     boolean,
    PRIMARY KEY ((user_id), login_date, event_time)
) WITH CLUSTERING ORDER BY (login_date DESC, event_time DESC);

-- Bang thong ke theo ngay (counter hoac aggregate)
CREATE TABLE IF NOT EXISTS daily_activity_stats (
    user_id     text,
    day         date,
    action      text,
    total       counter,
    PRIMARY KEY ((user_id), day, action)
);
