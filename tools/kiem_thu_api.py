#!/usr/bin/env python3
"""Chay 34 kich ban kiem thu API tren he thong dang chay, co don dep du lieu demo.

Truoc khi chay: chup lai diem leaderboard, so dong activity_logs, so su kien/ghi chu.
Sau khi chay: xoa log phat sinh, tra diem ve gia tri cu, xoa su kien/ghi chu tam va
node Neo4j mo coi, roi doi chieu lai voi ban chup.

Dung: python3 tools/kiem_thu_api.py  (backend phai dang chay o 127.0.0.1:3001)
Mot so kich ban can doc trang thai Redis/Neo4j qua docker exec va giet/warmup cron
nhac nho, nen backend cung phai chay tren may co docker compose up -d.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = "http://127.0.0.1:3001"
USERNAME = "an"
PASSWORD = "password123"
OTHER_USERNAME = "binh"
ADMIN_USERNAME = "admin"
USER_B_PASSWORD = "kt-user-b-2026"
OTP_EMAIL = "kt@example.com"
OTP_EMAIL_B = "kt-b@example.com"
LOCK_KEY = "lock:job:reminder-job"
ROWS = []
RUN_TAG = datetime.now().strftime("%H%M%S")
TEMP_REMINDERS = {}


def call(method, path, body=None, token=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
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


def redis_time_ms():
    sec, _, micro = redis("TIME").partition("\n")
    return int(sec) * 1000 + int(micro) // 1000


def with_temp_reminder(reminder_id, score, payload="{}"):
    """Them mot nhac nho tam vao hang doi Redis va ghi nho de don dep ve sau."""
    redis("ZADD", "reminders:due", str(score), reminder_id)
    redis("SET", f"reminder:payload:{reminder_id}", payload, "EX", "300")
    TEMP_REMINDERS[reminder_id] = f"reminder:payload:{reminder_id}"


def cleanup_temp_reminders():
    for reminder_id, payload_key in TEMP_REMINDERS.items():
        redis("ZREM", "reminders:due", reminder_id)
        redis("DEL", payload_key)


def fire_parallel(call_args_list):
    """Gui cac request cung luc tren nhieu ket noi (moi request mot luong)."""
    with ThreadPoolExecutor(max_workers=len(call_args_list)) as pool:
        return list(pool.map(lambda args: call(*args), call_args_list))


def wait_cron_idle(timeout=75):
    """Cho luot cron hien tai (neu dang chay) xong de phan tich khoa khong bi nhieu."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if redis("EXISTS", LOCK_KEY) == "0":
            return True
        time.sleep(0.5)
    return False


def warm_cron():
    """Cron chay moi phut: gui mot su kien den han roi cho no duoc xu ly de lo khoa
    lai bi giu ma khong xoa (tuong duong luot cron chua chay)."""
    if not wait_cron_idle():
        return False
    marker = RUN_TAG + "-cron"
    with_temp_reminder(f"{marker}:0", redis_time_ms() - 1000)
    deadline = time.time() + 90
    while time.time() < deadline:
        if redis("ZSCORE", "reminders:due", f"{marker}:0") == "":
            break
        time.sleep(0.5)
    else:
        return False
    return wait_cron_idle()


def admin_token():
    status, body = call("POST", "/api/auth/login",
                        {"username": ADMIN_USERNAME, "password": PASSWORD})
    return body.get("token") if status == 200 else None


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


def b64url(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def make_token(user_id):
    """Phien dang nhap tam dat thang vao Redis cho user moi tao qua API (khong co timestamps nen
    snapshot va bang login_logs khong bi lech). Token van phai co chu ky hop le de di qua buoc
    kiem tra JWT cua backend."""
    now = int(time.time())
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = b64url(json.dumps({"sub": user_id, "iat": now, "exp": now + 3600},
                                separators=(",", ":")).encode())
    signature = hmac.new(backend_jwt_secret().encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest()
    token = f"{header}.{payload}.{b64url(signature)}"
    redis("SET", f"session:{token}", user_id, "EX", "3600")
    return token


def backend_jwt_secret():
    """Doc JWT_SECRET ma tien trinh backend dang chay thuc su dung (uu tien bien moi truong cua
    tien trinh, sau do file .env cua backend)."""
    pid = subprocess.run(["pgrep", "-f", "node src/server.js"], capture_output=True, text=True).stdout.split()
    for proc in reversed(pid):
        try:
            env = Path(f"/proc/{proc}/environ").read_bytes().split(b"\0")
        except OSError:
            continue
        for item in env:
            if item.startswith(b"JWT_SECRET="):
                return item.split(b"=", 1)[1].decode()
    env_file = Path(__file__).resolve().parents[1] / "backend" / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("JWT_SECRET="):
                return line.split("=", 1)[1].strip()
    return ""


def ensure_user_b():
    """User B: dung tai khoan demo binh neu co (mat khau seed), chua co thi tao kem phien tam.
    Tra ve (user_id, tao_moi, token)."""
    user_id = mongosh('db.users.findOne({username:"' + OTHER_USERNAME + '"})._id.toString()')
    if user_id:
        for password in (USER_B_PASSWORD, PASSWORD):
            st, body = call("POST", "/api/auth/login",
                            {"username": OTHER_USERNAME, "password": password})
            if st == 200 and body.get("token"):
                return user_id, False, body["token"]
        return user_id, False, ""
    st, body = call("POST", "/api/auth/register",
                    {"username": OTHER_USERNAME, "email": "kt-b@example.com",
                     "password": USER_B_PASSWORD, "fullName": "KT B"})
    if st != 201:
        return "", False, ""
    new_id = str(body.get("id", ""))
    return new_id, True, make_token(new_id)


def snapshot_user(user_id, notes=False):
    now = datetime.now(timezone.utc)
    ym = f"{now.year}-{now.month:02d}"
    data = {
        "ym": ym,
        "logs": cql_count(user_id, ym),
        "max_time": cql_max_time(user_id, ym),
        "points": redis("ZSCORE", "leaderboard:productivity", user_id),
        "daily": cql_daily(user_id),
        "logins": cql_logins(user_id),
        "by_action": cql_by_action(user_id),
    }
    if notes:
        data["notes"] = int(mongosh(f'db.notes.countDocuments({{userId:"{user_id}"}})') or 0)
    return data


def parallel_claims(limits):
    """Nhieu tien trinh Node claim cung hang doi mot luc (rao chan qua Redis):
    moi tien trinh mo ket noi rieng, doi khoa "GO" roi cung goi getDueReminders. Tra ve danh sach id."""
    go_key = f"kt:go:{RUN_TAG}"
    script = (
        "import 'dotenv/config';"
        "import redisService from './src/services/redisService.js';"
        "import { getRedis } from './src/config/redis.js';"
        "const [limit, now, goKey] = JSON.parse(process.argv[1]);"
        "const r = getRedis();"
        "while (!(await r.exists(goKey))) await new Promise((res) => setTimeout(res, 5));"
        "const due = await redisService.getDueReminders(now, limit);"
        "await r.quit();"
        "console.log('KT_CLAIMS=' + JSON.stringify(due.map((d) => d.id)));"
    )
    backend = Path(__file__).resolve().parents[1] / "backend"
    procs = []
    for limit in limits:
        args = json.dumps([limit, redis_time_ms(), go_key])
        procs.append(subprocess.Popen(
            ["node", "--input-type=module", "-e", script, args],
            cwd=backend, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            env={**os.environ, "JWT_SECRET": backend_jwt_secret() or "kt-runner"},
        ))
    time.sleep(2)
    redis("SET", go_key, "1", "EX", "30")
    claimed, outputs = [], []
    for proc in procs:
        out, err = proc.communicate(timeout=60)
        if err.strip() and not out.strip():
            outputs.append(err.strip().splitlines()[-1])
            continue
        found = [line for line in out.splitlines() if line.startswith("KT_CLAIMS=")]
        if not found:
            outputs.append(f"không thấy kết quả (mã thoát {proc.returncode})")
            continue
        ids = json.loads(found[-1][len("KT_CLAIMS="):])
        claimed.extend(ids)
        outputs.append(len(ids))
    redis("DEL", go_key)
    return claimed, outputs


def check_otp_request(email):
    """Ma OTP doc tu Redis (otp:{email}); response chi duoc phep chua devCode khi backend
    tuong minh bat OTP_RETURN_CODE=1 va NODE_ENV khac production (khong suy ra tu response)."""
    st, body = call("POST", "/api/auth/otp/request", {"email": email})
    code = redis("GET", f"otp:{email}")
    pid = subprocess.run(["pgrep", "-f", "node src/server.js"], capture_output=True, text=True).stdout.split()
    node_env, opt_in = None, False
    for proc in reversed(pid):
        try:
            env = Path(f"/proc/{proc}/environ").read_bytes().split(b"\0")
        except OSError:
            continue
        for item in env:
            if item.startswith(b"NODE_ENV="):
                node_env = item.split(b"=", 1)[1].decode()
            if item.startswith(b"OTP_RETURN_CODE="):
                opt_in = item.split(b"=", 1)[1].decode() == "1"
        break
    expect_dev = opt_in and node_env != "production"
    return st, body, code, (bool(body.get("devCode")) or "devCode" in body) == expect_dev


def neo4j_event_exists(event_id):
    out = cypher(f"MATCH (e:Event {{id:'{event_id}'}}) RETURN count(e) AS n;").stdout
    nums = re.findall(r"^\s*(\d+)\s*$", out, flags=re.M)
    return bool(nums) and int(nums[-1]) > 0


def delete_user_everywhere(user_id, username):
    mongosh(f'db.notes.deleteMany({{userId:"{user_id}"}}); '
            f'db.events.deleteMany({{userId:"{user_id}"}}); '
            f'db.users.deleteOne({{_id:ObjectId("{user_id}")}})')
    cypher(f"MATCH (u:User) WHERE u.id = '{user_id}' "
           f"OPTIONAL MATCH (u)-[:CREATED]->(e:Event) DETACH DELETE e, u")
    cypher(f"MATCH (u:User {{username:'{username}'}}) DETACH DELETE u")
    for key in ("cache:events:", "cache:user:"):
        redis("DEL", key + user_id)
    redis("ZREM", "leaderboard:productivity", user_id)


def main():
    user_id = mongosh('db.users.findOne({username:"' + USERNAME + '"})._id.toString()')
    if not user_id:
        raise SystemExit("Không tìm thấy người dùng demo trong MongoDB")

    before = snapshot(user_id)
    print("Bản chụp trước khi chạy:", before)
    tokens = []
    created_events = []
    created_events_b = []
    created_notes_b = []

    # User B: tao si truoc khi chup de du lieu cua no khong lam lech ban chup
    user_b, user_b_created, token_b = ensure_user_b()
    if token_b:
        tokens.append(token_b)
    account_before = snapshot_user(user_b, notes=True) if user_b else None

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

    # T17 - điểm năng suất của chính người đăng nhập (bảng xếp hạng công khai đã bỏ)
    status, body = call("GET", "/api/leaderboard/me", token=token)
    diem = body.get("points") if isinstance(body, dict) else None
    record("T17", "Đọc điểm năng suất cá nhân", "200, có điểm",
           f"{status}, {diem} điểm",
           status == 200 and isinstance(diem, (int, float)))

    # T18
    status, body, otp_code, otp_gate_ok = check_otp_request(OTP_EMAIL)
    record("T18", "Yêu cầu mã OTP", "200, sinh mã vào Redis",
           f"{status}, {'có mã trong Redis, có devCode' if body.get('devCode') else 'có mã trong Redis, không trả devCode'}",
           status == 200 and bool(otp_code))

    # T19
    status, body = call("GET", "/api/events/khong-phai-objectid", token=token)
    record("T19", "Đọc sự kiện với mã sai định dạng", "400",
           f"{status} {body.get('error', '')}".strip(), status == 400)

    # T20 - co lap du lieu giua hai nguoi dung
    start_b = (datetime.now(timezone.utc) + timedelta(days=3)).replace(
        hour=8, minute=0, second=0, microsecond=0)
    st_ev_b, ev_b = call("POST", "/api/events",
                         {**base_event, "title": "KT-T20 cua B",
                          "startAt": start_b.isoformat(),
                          "endAt": (start_b + timedelta(hours=1)).isoformat()},
                         token=token_b)
    st_note_b, note_b = call("POST", "/api/notes",
                             {"title": "KT-T20 ghi chu cua B",
                              "content": "Chi user B duoc doc"}, token=token_b)
    event_b = str(ev_b.get("_id", ""))
    note_b_id = str(note_b.get("_id", ""))
    if event_b:
        created_events_b.append(event_b)
    if note_b_id:
        created_notes_b.append(note_b_id)
    if token_b and event_b and note_b_id:
        leak = []
        for method, path, payload in [
            ("GET", f"/api/events/{event_b}", None),
            ("PUT", f"/api/events/{event_b}", {"title": "KT-bi-sua"}),
            ("PATCH", f"/api/events/{event_b}/complete", {}),
            ("GET", f"/api/notes?eventId={event_b}", None),
            ("PUT", f"/api/notes/{note_b_id}", {"content": "KT-bi-sua"}),
            ("DELETE", f"/api/notes/{note_b_id}", None),
        ]:
            st, bd = call(method, path, payload, token=token)
            text = json.dumps(bd, ensure_ascii=False)
            if st not in (403, 404) or event_b in text or note_b_id in text:
                leak.append(f"{method} {path.split('?')[0]}->{st}")
        st_get, bd_get = call("GET", f"/api/events/{event_b}", token=token_b)
        st_list, bd_list = call("GET", "/api/notes", token=token_b)
        listed = [n for n in bd_list if isinstance(n, dict)] if isinstance(bd_list, list) else []
        b_ok = st_get == 200 and st_list == 200 and all(n.get("userId") == user_b for n in listed)
        record("T20", "User A dùng id của user B", "403/404, không lộ dữ liệu",
               "tất cả bị chặn" if not leak and b_ok
               else f"lộ/thiếu: {leak or 'danh sách của B chứa dữ liệu lạ'}",
               not leak and b_ok)
    else:
        record("T20", "User A dùng id của user B", "403/404, không lộ dữ liệu",
               f"không chuẩn bị được user B ({st_ev_b}/{st_note_b})", False)

    # T21 - hai luot hoan thanh chay dong thoi
    start3 = (datetime.now(timezone.utc) + timedelta(days=4)).replace(
        hour=10, minute=0, second=0, microsecond=0)
    st, ev21 = call("POST", "/api/events",
                    {**base_event, "title": "KT-T21 song song",
                     "startAt": start3.isoformat(),
                     "endAt": (start3 + timedelta(hours=1)).isoformat()}, token=token)
    event_21 = str(ev21.get("_id", ""))
    created_events.append(event_21)
    points_before = float(redis("ZSCORE", "leaderboard:productivity", user_id) or 0)
    results = fire_parallel([("PATCH", f"/api/events/{event_21}/complete", {}, token)] * 6)
    points_after = float(redis("ZSCORE", "leaderboard:productivity", user_id) or 0)
    awarded = [r for _, r in results if r.get("points")]
    delta = points_after - points_before
    record("T21", "Hoàn thành đồng thời 6 request", "Chỉ cộng điểm một lần",
           f"Điểm {points_before:.0f} → {points_after:.0f} (+{delta:.0f}), "
           f"{len(awarded)} request được cộng điểm",
           all(st == 200 for st, _ in results) and len(awarded) == 1
           and delta == awarded[0].get("points", -1))

    # T22 - doi gio bat dau va nhac nho: nhac cu huy, nhac moi vao hang doi
    start4 = datetime.now(timezone.utc) + timedelta(hours=5)
    st, ev22 = call("POST", "/api/events", {
        "title": "KT-T22 nhac nho",
        "startAt": start4.isoformat(),
        "endAt": (start4 + timedelta(hours=1)).isoformat(),
        "reminders": [{"minutesBefore": 30, "channel": "push"}],
    }, token=token)
    event_22 = str(ev22.get("_id", ""))
    created_events.append(event_22)
    start5 = datetime.now(timezone.utc) + timedelta(hours=6)
    call("PUT", f"/api/events/{event_22}", {
        "startAt": start5.isoformat(),
        "endAt": (start5 + timedelta(hours=1)).isoformat(),
        "reminders": [{"minutesBefore": 45, "channel": "email"}],
    }, token=token)
    queue = redis("ZRANGE", "reminders:due", "0", "-1").splitlines()
    old_items = [x for x in queue if x == f"{event_22}:30"]
    new_items = [x for x in queue if x == f"{event_22}:45"]
    old_key = redis("EXISTS", f"reminder:payload:{event_22}:30")
    new_score = redis("ZSCORE", "reminders:due", f"{event_22}:45")
    expect_score = int((start5 - timedelta(minutes=45)).timestamp() * 1000)
    record("T22", "Đổi startAt và nhắc nhở", "Huỷ nhắc cũ, thêm nhắc mới",
           f"cũ={old_items or 'đã huỷ'} (payload còn: {old_key}), mới={new_items}",
           old_items == [] and old_key == "0" and len(new_items) == 1
           and new_score == str(expect_score))

    # T23 - xoa su kien: het nhac nho, het node Neo4j
    start6 = datetime.now(timezone.utc) + timedelta(hours=7)
    st, ev23 = call("POST", "/api/events", {
        "title": "KT-T23 xoa",
        "startAt": start6.isoformat(),
        "endAt": (start6 + timedelta(hours=1)).isoformat(),
        "tags": ["kiem-thu"],
        "reminders": [{"minutesBefore": 15, "channel": "push"}],
    }, token=token)
    event_23 = str(ev23.get("_id", ""))
    created_events.append(event_23)
    had_queue = f"{event_23}:15" in redis("ZRANGE", "reminders:due", "0", "-1").splitlines()
    had_node = neo4j_event_exists(event_23)
    st_del, _ = call("DELETE", f"/api/events/{event_23}", token=token)
    queue = redis("ZRANGE", "reminders:due", "0", "-1").splitlines()
    left_queue = [x for x in queue if x.startswith(event_23)]
    left_payload = redis("EXISTS", f"reminder:payload:{event_23}:15")
    node_left = neo4j_event_exists(event_23)
    record("T23", "Xoá sự kiện có nhắc nhở", "Không còn trong Redis và Neo4j",
           f"{st_del}, trước có queue/node={had_queue}/{had_node}, "
           f"sau: queue={left_queue or 'rỗng'}, payload={left_payload}, node={'còn' if node_left else 'đã xoá'}",
           st_del == 200 and had_queue and had_node and not left_queue
           and left_payload == "0" and not node_left)

    # T24 - dang xuat roi dung lai token cu
    st, login_b2 = call("POST", "/api/auth/login",
                        {"username": USERNAME, "password": PASSWORD})
    token_old = login_b2.get("token", "")
    if token_old:
        tokens.append(token_old)
    st_before, _ = call("GET", "/api/auth/me", token=token_old)
    st_logout, _ = call("POST", "/api/auth/logout", {}, token=token_old)
    st_after, body_after = call("GET", "/api/auth/me", token=token_old)
    session_left = redis("EXISTS", f"session:{token_old}")
    record("T24", "Logout rồi gọi lại bằng token cũ", "401",
           f"trước {st_before} → logout {st_logout} → sau {st_after}, session key còn: {session_left}",
           st_before == 200 and st_logout == 200 and st_after == 401 and session_left == "0")

    # T25 - OTP sai
    st_req, _, code_a, _ = check_otp_request(OTP_EMAIL)
    wrong = "000000" if code_a != "000000" else "111111"
    st_wrong, body_wrong = call("POST", "/api/auth/otp/verify",
                                {"email": OTP_EMAIL, "code": wrong})
    st_right, _ = call("POST", "/api/auth/otp/verify", {"email": OTP_EMAIL, "code": code_a})
    st_reuse, _ = call("POST", "/api/auth/otp/verify", {"email": OTP_EMAIL, "code": code_a})
    record("T25", "Xác thực OTP sai", "400, không dùng được",
           f"mã sai → {st_wrong}; mã đúng → {st_right}; dùng lại mã đã dùng → {st_reuse}",
           st_req == 200 and len(code_a) == 6 and st_wrong == 400
           and st_right == 200 and st_reuse == 400)

    # T26 - OTP het han
    st_req, _, code_b, _ = check_otp_request(OTP_EMAIL_B)
    redis("DEL", f"otp:{OTP_EMAIL_B}")
    st_expired, body_expired = call("POST", "/api/auth/otp/verify",
                                    {"email": OTP_EMAIL_B, "code": code_b})
    record("T26", "Xác thực OTP hết hạn", "400",
           f"{st_expired} {body_expired.get('error', '')}".strip(),
           st_req == 200 and len(code_b) == 6 and st_expired == 400)

    # T27 - ma OTP chi tra khi bat tuong minh va khong o production
    record("T27", "Mã OTP không trả qua API", "Chỉ trả devCode khi OTP_RETURN_CODE=1",
           f"{status}, {'có devCode' if body.get('devCode') else 'không trả devCode'}",
           otp_gate_ok)

    # T28 - request thieu chu ky JWT
    st, bd = call("GET", "/api/auth/me", token="khong.phai.jwt")
    record("T28", "Token sai chu ký JWT", "401", f"{st} {bd.get('error', '')}".strip(), st == 401)

    # T29 - phiên Redis có nhưng JWT da het han
    now_ts = int(time.time())
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = b64url(json.dumps({"sub": user_id, "iat": now_ts - 7200, "exp": now_ts - 3600},
                                separators=(",", ":")).encode())
    sig = hmac.new(backend_jwt_secret().encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest()
    expired_token = f"{header}.{payload}.{b64url(sig)}"
    redis("SET", f"session:{expired_token}", user_id, "EX", "3600")
    st, bd = call("GET", "/api/auth/me", token=expired_token)
    record("T29", "JWT hết hạn nhưng phiên vẫn còn", "401",
           f"{st} {bd.get('error', '')}".strip(), st == 401)

    # T30 - cron nhac nho chay xong thi nha khoa
    cron_ok = warm_cron()
    health_st, health = call("GET", "/api/health") if cron_ok else (None, {})
    lock_left = redis("GET", LOCK_KEY)
    record("T30", "Cron nhắc nhở nhả khoá sau lượt chạy", "Khoá còn TTL, backend vẫn phục vụ",
           f"cron đã xử lý, khoá còn: {lock_left or 'không'}, health {health_st}" if cron_ok
           else "không quan sát được cron (chờ 90s không thấy lượt chạy)",
           cron_ok and health_st == 200 and health.get("status") == "ok")

    # T31 - khoa cua tien trinh khac khong bi xoa nham
    wait_cron_idle()
    foreign = "kt-foreign-" + RUN_TAG
    redis("SET", LOCK_KEY, foreign, "EX", "20")
    call("GET", "/api/auth/me", token="khong.phai.jwt")
    lock_now = redis("GET", LOCK_KEY)
    redis("DEL", LOCK_KEY)
    record("T31", "Xác thực khi khoá cron của người khác đang giữ", "Khoá ngoài không bị xoá",
           f"khoá sau request: {lock_now or 'bị xoá'}", lock_now == foreign)

    # T32 - cron bo qua khi khoa dang bi giu
    cron_ok2 = warm_cron()
    foreign = "kt-hold-" + RUN_TAG
    redis("SET", LOCK_KEY, foreign, "EX", "20")
    marker = f"{RUN_TAG}-skip:0"
    with_temp_reminder(marker, redis_time_ms() - 1000)
    deadline = time.time() + 75
    while time.time() < deadline:
        if redis("ZSCORE", "reminders:due", marker) != "":
            break
        time.sleep(1)
    redis("DEL", LOCK_KEY)
    still_queued = redis("ZSCORE", "reminders:due", marker) != ""
    record("T32", "Cron chạy khi khoá đang bị giữ", "Bỏ qua lượt, không xử lý nhắc",
           f"nhắc vẫn chờ trong queue: {still_queued}", cron_ok2 and still_queued)

    # T33 - hai tien trinh claim queue dong thoi: moi nhac chi mot ben nhan
    prefix = f"{RUN_TAG}-race"
    for i in range(5):
        with_temp_reminder(f"{prefix}:{i}", redis_time_ms() - 1000,
                           json.dumps({"eventId": f"kt-race-{i}", "userId": user_id}))
    claimed, per_process = parallel_claims([2, 2, 2])
    unique_claimed = sorted(set(claimed))
    expected = sorted(f"{prefix}:{i}" for i in range(5))
    left_in_queue = [x for x in redis("ZRANGE", "reminders:due", "0", "-1").splitlines()
                     if x.startswith(prefix)]
    payload_left = [k for k in TEMP_REMINDERS if k.startswith(prefix)
                    and redis("EXISTS", f"reminder:payload:{k}") != "0"]
    extra = [x for x in unique_claimed if x not in expected]
    record("T33", "Ba tiến trình claim queue đồng thời", "Mỗi nhắc chỉ một bên nhận",
           f"mỗi tiến trình nhận {per_process}, tổng {len(claimed)} (duy nhất {len(unique_claimed)}), "
           f"còn lại {len(left_in_queue)} trong queue, {len(payload_left)} payload"
           + (f", lạ: {extra}" if extra else ""),
           unique_claimed == expected and len(claimed) == len(unique_claimed)
           and not left_in_queue and not payload_left)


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
    for ev_id in created_events_b:
        if ev_id:
            call("DELETE", f"/api/events/{ev_id}", token=token_b)
    for note_id in created_notes_b:
        if note_id:
            call("DELETE", f"/api/notes/{note_id}", token=token_b)
    if user_b_created and user_b:
        delete_user_everywhere(user_b, OTHER_USERNAME)
    cleanup_temp_reminders()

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
    redis("DEL", f"otp:{OTP_EMAIL}", f"otp:{OTP_EMAIL_B}")
    redis("DEL", f"cache:events:{user_id}")
    if user_b:
        redis("DEL", f"cache:user:{user_b}", f"cache:events:{user_b}")

    after = snapshot(user_id)
    after_account = snapshot_user(user_b, notes=True) if user_b else None
    if user_b_created:
        account_restored = after_account is not None and (after_account["notes"] == 0)
    else:
        account_restored = after_account == account_before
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
        and account_restored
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
        "otp_khong_lo_ma": otp_gate_ok,
        "user_b_du_lieu_phuc_hoi": account_restored,
        "du_lieu_truoc": before,
        "du_lieu_sau": after,
        "du_lieu_khoi_phuc": restored,
        "rows": ROWS,
    }
    path = Path(__file__).with_name("ket_qua_kiem_thu.json")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nTổng: {passed}/{len(ROWS)} đạt. Nhắc nhở mồ côi: {'OK' if reminder_ok else 'LỖI'}. "
          f"Dữ liệu khôi phục: {'OK' if restored else 'LỖI'}. Kết quả: {path}")
    if passed != len(ROWS) or not reminder_ok or not otp_gate_ok or not restored:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
