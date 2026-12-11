#!/usr/bin/env python3
"""Chay 19 kich ban kiem thu API tren he thong dang chay, co don dep du lieu demo.

Truoc khi chay: chup lai diem leaderboard, so dong activity_logs, so su kien/ghi chu.
Sau khi chay: xoa log phat sinh, tra diem ve gia tri cu, xoa su kien/ghi chu tam va
node Neo4j mo coi, roi doi chieu lai voi ban chup.

Dung: python3 tools/kiem_thu_api.py  (backend phai dang chay o 127.0.0.1:3001)
"""
import json
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = "http://127.0.0.1:3001"
USERNAME = "an"
PASSWORD = "password123"
ROWS = []


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"raw": raw.decode(errors="replace")}
        return err.code, payload


def redis(*args):
    out = subprocess.run(
        ["docker", "exec", "sr_redis", "redis-cli", *args],
        capture_output=True, text=True, check=False,
    )
    return out.stdout.strip()


def mongosh(js):
    out = subprocess.run(
        ["docker", "exec", "sr_mongodb", "mongosh", "schedule_reminder", "--quiet", "--eval", js],
        capture_output=True, text=True, check=False,
    )
    return out.stdout.strip()


def cql(query):
    return subprocess.run(
        ["docker", "exec", "sr_cassandra", "cqlsh", "-e", query],
        capture_output=True, text=True, check=False,
    ).stdout


def cql_count(user_id, ym):
    out = cql(f"SELECT count(*) FROM schedule_reminder.activity_logs "
              f"WHERE user_id='{user_id}' AND year_month='{ym}';")
    for line in out.splitlines():
        line = line.strip()
        if re.fullmatch(r"\d+", line):
            return int(line)
    return None


def cql_max_time(user_id, ym):
    out = cql(f"SELECT max(event_time) FROM schedule_reminder.activity_logs "
              f"WHERE user_id='{user_id}' AND year_month='{ym}';")
    m = re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+\+\d{4}", out)
    return m.group(0) if m else None


def cql_daily(user_id):
    """Bang dem theo ngay: {(day, action): total}."""
    out = cql(f"SELECT day, action, total FROM schedule_reminder.daily_activity_stats "
              f"WHERE user_id='{user_id}';")
    rows = {}
    for line in out.splitlines():
        m = re.match(r"\s*(\d{4}-\d{2}-\d{2})\s*\|\s*([A-Za-z_]+)\s*\|\s*(-?\d+)\s*$", line)
        if m and int(m.group(3)) != 0:
            rows[f"{m.group(1)}|{m.group(2)}"] = int(m.group(3))
    return rows


def cql_by_action(user_id):
    """Khoa cua bang phu theo hanh dong: 'action|year_month|event_time'."""
    out = cql(f"SELECT action, year_month, event_time FROM schedule_reminder.activity_by_action "
              f"WHERE user_id='{user_id}' ALLOW FILTERING;")
    rows = set()
    for line in out.splitlines():
        m = re.match(r"\s*([A-Za-z_]+)\s*\|\s*(\d{4}-\d{2})\s*\|\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+\+\d{4})\s*$", line)
        if m:
            rows.add(f"{m.group(1)}|{m.group(2)}|{m.group(3)}")
    return sorted(rows)


def cql_logins(user_id):
    """Cac cap (login_date, event_time) dang co de hoan nguyen bang login_logs."""
    out = cql(f"SELECT login_date, event_time FROM schedule_reminder.login_logs "
              f"WHERE user_id='{user_id}';")
    rows = set()
    for line in out.splitlines():
        m = re.match(r"\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+\+\d{4})\s*$", line)
        if m:
            rows.add((m.group(1), m.group(2)))
    return sorted(rows)


def neo4j_auth():
    env = subprocess.run(
        ["docker", "inspect", "sr_neo4j", "--format", "{{range .Config.Env}}{{println .}}{{end}}"],
        capture_output=True, text=True, check=False,
    ).stdout
    for line in env.splitlines():
        if line.startswith("NEO4J_AUTH="):
            value = line.split("=", 1)[1]
            user, _, password = value.partition("/")
            return user or "neo4j", password or "password123"
    return "neo4j", "password123"


def cypher(query):
    user, password = neo4j_auth()
    return subprocess.run(
        ["docker", "exec", "sr_neo4j", "cypher-shell", "-u", user, "-p", password, query],
        capture_output=True, text=True, check=False,
    )


def record(code, name, expect, actual, ok):
    ROWS.append({
        "ma": code,
        "kich_ban": name,
        "ky_vong": expect,
        "thuc_te": actual,
        "ket_qua": "Đạt" if ok else "Không đạt",
    })
    print(f"[{'PASS' if ok else 'FAIL'}] {code}: {actual}")


def neo4j_kt_nodes():
    out = cypher("MATCH (e:Event) WHERE e.title STARTS WITH 'KT-' RETURN count(e) AS n;").stdout
    nums = re.findall(r"^\s*(\d+)\s*$", out, flags=re.M)
    return int(nums[-1]) if nums else 0


def snapshot(user_id):
    now = datetime.now(timezone.utc)
    ym = f"{now.year}-{now.month:02d}"
    return {
        "ym": ym,
        "events": int(mongosh(f'db.events.countDocuments({{userId:"{user_id}"}})') or 0),
        "notes": int(mongosh(f'db.notes.countDocuments({{userId:"{user_id}"}})') or 0),
        "logs": cql_count(user_id, ym),
        "max_time": cql_max_time(user_id, ym),
        "points": redis("ZSCORE", "leaderboard:productivity", user_id),
        "kt_nodes": neo4j_kt_nodes(),
        "daily": cql_daily(user_id),
        "logins": cql_logins(user_id),
        "by_action": cql_by_action(user_id),
    }


def main():
    user_id = mongosh('db.users.findOne({username:"' + USERNAME + '"})._id.toString()')
    if not user_id:
        raise SystemExit("Không tìm thấy người dùng demo trong MongoDB")

    before = snapshot(user_id)
    print("Bản chụp trước khi chạy:", before)
    tokens = []
    created_events = []

    # T1
    status, login = call("POST", "/api/auth/login",
                         {"username": USERNAME, "password": PASSWORD})
    token = login.get("token", "")
    tokens.append(token)
    record("T1", "Đăng nhập đúng mật khẩu", "200, có token",
           f"{status}, có token" if token else f"{status}, không có token",
           status == 200 and bool(token))

    # T2
    status, body = call("POST", "/api/auth/login",
                        {"username": USERNAME, "password": "sai-mat-khau"})
    record("T2", "Đăng nhập sai mật khẩu", "401",
           f"{status} {body.get('error', '')}".strip(), status == 401)

    # T3
    status, body = call("GET", "/api/events")
    record("T3", "Gọi API sự kiện không có token", "401",
           f"{status} {body.get('error', '')}".strip(), status == 401)

    # T4
    status, body = call("POST", "/api/auth/register",
                        {"username": USERNAME, "email": "an-trung@example.com",
                         "password": PASSWORD, "fullName": "Trùng"})
    record("T4", "Đăng ký trùng tên đăng nhập", "409",
           f"{status} {body.get('error', '')}".strip(), status == 409)

    # T5
    redis("DEL", f"cache:events:{user_id}")
    status, body = call("GET", "/api/events", token=token)
    record("T5", "Đọc danh sách khi cache trống", "Đọc từ MongoDB",
           f"nguồn={body.get('source')}, {len(body.get('items', []))} sự kiện",
           status == 200 and body.get("source") == "mongodb")

    # T6
    status, body = call("GET", "/api/events", token=token)
    record("T6", "Đọc danh sách lần hai", "Đọc từ Redis",
           f"nguồn={body.get('source')}", body.get("source") == "redis-cache")

    start = (datetime.now(timezone.utc) + timedelta(days=2)).replace(
        hour=9, minute=0, second=0, microsecond=0)
    end = start + timedelta(hours=1)
    base_event = {"title": "KT-T7", "description": "Sự kiện kiểm thử",
                  "startAt": start.isoformat(), "endAt": end.isoformat()}

    # T7
    status, ev7 = call("POST", "/api/events", base_event, token=token)
    created_events.append(str(ev7.get("_id", "")))
    record("T7", "Tạo sự kiện không có nhãn", "201", str(status), status == 201)

    # T8
    status, ev8 = call("POST", "/api/events",
                       {**base_event, "title": "KT-T8", "tags": ["kiem-thu"]}, token=token)
    created_events.append(str(ev8.get("_id", "")))
    record("T8", "Tạo sự kiện có nhãn", "201", str(status), status == 201)
    event_id = str(ev8.get("_id", ""))

    # T9
    status, body = call("PUT", f"/api/events/{event_id}",
                        {"title": "KT-T8 sau sửa", "userId": "hacker-id"}, token=token)
    kept_owner = str(body.get("userId", "")) == user_id
    record("T9", "Cập nhật sự kiện kèm userId khác", "Bỏ qua trường userId",
           f"{status}, userId {'giữ nguyên' if kept_owner else 'đổi thành ' + str(body.get('userId'))}",
           status == 200 and kept_owner)

    # T10
    status, body = call("PUT", f"/api/events/{event_id}", {"status": "done"}, token=token)
    unchanged = body.get("status") == "pending"
    record("T10", "Cập nhật trạng thái trực tiếp", "Không cho phép qua PUT",
           f"{status}, trạng thái {'giữ nguyên ' + str(body.get('status')) if unchanged else 'đổi thành done'}",
           status == 200 and unchanged)

    # T11
    points_before = float(redis("ZSCORE", "leaderboard:productivity", user_id) or 0)
    s1, b1 = call("PATCH", f"/api/events/{event_id}/complete", {}, token=token)
    s2, b2 = call("PATCH", f"/api/events/{event_id}/complete", {}, token=token)
    points_after = float(redis("ZSCORE", "leaderboard:productivity", user_id) or 0)
    delta = points_after - points_before
    idempotent = delta == b1.get("points", -1) and b2.get("alreadyDone") is True and b2.get("points") == 0
    record("T11", "Đánh dấu hoàn thành hai lần", "Chỉ cộng điểm một lần",
           f"Điểm {points_before:.0f} → {points_after:.0f} (+{delta:.0f}), "
           f"lần hai alreadyDone={b2.get('alreadyDone')}",
           s1 == 200 and s2 == 200 and idempotent)

    # T12
    status, body = call("POST", "/api/graph/interest", {"tag": "hoc-tap"}, token=token)
    record("T12", "Khai báo sở thích một nhãn", "200", str(status), status == 200)

    # T13
    status, body = call("GET", "/api/graph/suggest-events", token=token)
    record("T13", "Gợi ý sự kiện", "200, danh sách gợi ý",
           f"{status}, {len(body) if isinstance(body, list) else 'lỗi'} gợi ý",
           status == 200 and isinstance(body, list) and len(body) > 0)

    # T14
    status, body = call("GET", "/api/graph/similar-users", token=token)
    record("T14", "Người dùng tương tự", "200, danh sách",
           f"{status}, {len(body) if isinstance(body, list) else 'lỗi'} người dùng",
           status == 200 and isinstance(body, list))

    # T15
    status, body = call("GET", "/api/logs/history", token=token)
    record("T15", "Đọc lịch sử hoạt động", "200, có dữ liệu",
           f"{status}, {len(body) if isinstance(body, list) else 'lỗi'} dòng",
           status == 200 and isinstance(body, list) and len(body) > 0)

    # T16
    status, body = call("GET", "/api/logs/daily-stats", token=token)
    record("T16", "Thống kê theo ngày", "200, có số liệu",
           f"{status}, {len(body) if isinstance(body, list) else 'lỗi'} ngày",
           status == 200 and isinstance(body, list))

    # T17
    status, body = call("GET", "/api/leaderboard", token=token)
    record("T17", "Đọc bảng xếp hạng", "200, có dữ liệu",
           f"{status}, {len(body) if isinstance(body, list) else 'lỗi'} dòng",
           status == 200 and isinstance(body, list) and len(body) > 0)

    # T18
    status, body = call("POST", "/api/auth/otp/request", {"email": "kt@example.com"})
    record("T18", "Yêu cầu mã OTP", "200, sinh mã",
           f"{status}, {'có devCode' if body.get('devCode') else 'không có mã'}",
           status == 200 and bool(body.get("devCode")))

    # T19
    status, body = call("GET", "/api/events/khong-phai-objectid", token=token)
    record("T19", "Đọc sự kiện với mã sai định dạng", "400",
           f"{status} {body.get('error', '')}".strip(), status == 400)

    # Kiem tra bo sung: nhac nho mo coi (P0.2)
    start2 = datetime.now(timezone.utc) + timedelta(hours=4)
    status, rem = call("POST", "/api/events", {
        "title": "KT-NhacNho",
        "startAt": start2.isoformat(),
        "endAt": (start2 + timedelta(hours=1)).isoformat(),
        "reminders": [{"minutesBefore": 30, "channel": "push"}],
    }, token=token)
    rem_id = str(rem.get("_id", ""))
    created_events.append(rem_id)
    queue = redis("ZRANGE", "reminders:due", "0", "-1").splitlines()
    first = [x for x in queue if x.startswith(rem_id)]
    call("PUT", f"/api/events/{rem_id}",
         {"reminders": [{"minutesBefore": 60, "channel": "push"}]}, token=token)
    queue2 = redis("ZRANGE", "reminders:due", "0", "-1").splitlines()
    second = [x for x in queue2 if x.startswith(rem_id)]
    call("DELETE", f"/api/events/{rem_id}", token=token)
    queue3 = redis("ZRANGE", "reminders:due", "0", "-1").splitlines()
    third = [x for x in queue3 if x.startswith(rem_id)]
    reminder_ok = first == [f"{rem_id}:30"] and second == [f"{rem_id}:60"] and third == []
    print(f"[{'PASS' if reminder_ok else 'FAIL'}] REMINDER: trước={first} sau={second} sau xoá={third}")

    # ---- Don dep ----
    for ev_id in created_events:
        if ev_id:
            call("DELETE", f"/api/events/{ev_id}", token=token)

    # Diem leaderboard: tra ve gia tri ban dau (Redis tra '' khi khong co diem)
    if not before["points"]:
        redis("ZREM", "leaderboard:productivity", user_id)
    else:
        redis("ZADD", "leaderboard:productivity", before["points"], user_id)

    # activity_logs: xoa moi dong phat sinh sau ban chup
    if before["max_time"]:
        cql(f"DELETE FROM schedule_reminder.activity_logs WHERE user_id='{user_id}' "
            f"AND year_month='{before['ym']}' AND event_time > '{before['max_time']}';")

    # daily_activity_stats: counter chi cong/tru duoc, nen tra ve bang cach bu phan chenh lech
    # (so am cung duoc chap nhan) thay vi gan lai gia tri.
    current_daily = cql_daily(user_id)
    for key in sorted(set(current_daily) | set(before["daily"])):
        day, action = key.split("|")
        delta = before["daily"].get(key, 0) - current_daily.get(key, 0)
        if delta > 0:
            cql(f"UPDATE schedule_reminder.daily_activity_stats SET total = total + {delta} "
                f"WHERE user_id='{user_id}' AND day='{day}' AND action='{action}';")
        elif delta < 0:
            cql(f"UPDATE schedule_reminder.daily_activity_stats SET total = total - {-delta} "
                f"WHERE user_id='{user_id}' AND day='{day}' AND action='{action}';")

    # activity_by_action: xoa cac dong phat sinh trong luc chay kiem thu (gop mot lan cqlsh)
    before_by_action = set(before["by_action"])
    extra_by_action = [k for k in cql_by_action(user_id) if k not in before_by_action]
    if extra_by_action:
        stmts = []
        for key in extra_by_action:
            action, ym_value, event_time = key.split("|")
            stmts.append(
                f"DELETE FROM schedule_reminder.activity_by_action WHERE user_id='{user_id}' "
                f"AND action='{action}' AND year_month='{ym_value}' AND event_time='{event_time}';"
            )
        cql(" ".join(stmts))

    # login_logs: xoa cac dong dang nhap phat sinh trong luc chay kiem thu
    before_logins = {tuple(x) for x in before["logins"]}
    for login_date, event_time in cql_logins(user_id):
        if (login_date, event_time) not in before_logins:
            cql(f"DELETE FROM schedule_reminder.login_logs WHERE user_id='{user_id}' "
                f"AND login_date='{login_date}' AND event_time='{event_time}';")

    # Node/edge do su kien kiem thu tao ra trong Neo4j
    if created_events:
        ids = ", ".join(f"'{i}'" for i in created_events if i)
        cypher(f"MATCH (e:Event) WHERE e.id IN [{ids}] DETACH DELETE e")
    cypher("MATCH (t:Tag {name:'kiem-thu'}) WHERE NOT (t)<-[]-() DELETE t")

    # Redis: phien dang nhap, OTP va cache do test tao
    for tok in tokens:
        if tok:
            redis("DEL", f"session:{tok}")
    redis("DEL", "otp:kt@example.com")
    redis("DEL", f"cache:events:{user_id}")

    after = snapshot(user_id)
    print("Bản chụp sau khi dọn dẹp:", after)
    daily_before = sum(before["daily"].values())
    daily_after = sum(after["daily"].values())
    restored = (
        before["events"] == after["events"]
        and before["notes"] == after["notes"]
        and before["logs"] == after["logs"]
        and before["points"] == after["points"]
        and before["kt_nodes"] == after["kt_nodes"]
        and before["daily"] == after["daily"]
        and before["logins"] == after["logins"]
        and before["by_action"] == after["by_action"]
    )
    print(f"[{'PASS' if restored else 'FAIL'}] DỮ LIỆU: sự kiện {after['events']}/{before['events']}, "
          f"ghi chú {after['notes']}/{before['notes']}, "
          f"log {after['logs']}/{before['logs']}, điểm {after['points']}/{before['points']}, "
          f"node KT- {after['kt_nodes']}/{before['kt_nodes']}, "
          f"counter {daily_after}/{daily_before}, "
          f"đăng nhập {len(after['logins'])}/{len(before['logins'])}, "
          f"theo hành động {len(after['by_action'])}/{len(before['by_action'])}")

    passed = sum(1 for r in ROWS if r["ket_qua"] == "Đạt")
    out = {
        "thoi_diem": datetime.now().isoformat(timespec="seconds"),
        "tong": len(ROWS),
        "dat": passed,
        "khong_dat": len(ROWS) - passed,
        "nhac_nho_mo_coi": reminder_ok,
        "du_lieu_truoc": before,
        "du_lieu_sau": after,
        "du_lieu_khoi_phuc": restored,
        "rows": ROWS,
    }
    path = Path(__file__).with_name("ket_qua_kiem_thu.json")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nTổng: {passed}/{len(ROWS)} đạt. Nhắc nhở mồ côi: {'OK' if reminder_ok else 'LỖI'}. "
          f"Dữ liệu khôi phục: {'OK' if restored else 'LỖI'}. Kết quả: {path}")
    if passed != len(ROWS) or not reminder_ok or not restored:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
