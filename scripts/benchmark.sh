#!/usr/bin/env bash
# Benchmark 5 nhom phep do cho Chuong 7.
# Yeu cau: 4 CSDL dang chay, backend cong 3001, token demo an/password123.
# Drivers Python: pymongo, neo4j, cassandra-driver, requests.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/docs/chuong-7-output"
mkdir -p "$OUT"
PY="${PYTHON_BIN:-/tmp/benchvenv/bin/python}"

if [ ! -x "$PY" ]; then
  echo "Khong thay $PY" >&2
  echo "Tao venv: python3 -m venv /tmp/benchvenv && /tmp/benchvenv/bin/pip install pymongo cassandra-driver neo4j requests" >&2
  exit 1
fi

"$PY" - "$ROOT" <<'PY'
import json, math, os, statistics, subprocess, sys, time
from datetime import datetime, timezone, timedelta

import requests
from pymongo import MongoClient
from neo4j import GraphDatabase
from cassandra.cluster import Cluster

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, "docs", "chuong-7-output")
BASE = "http://127.0.0.1:3001"
UID = "6b101321e1a14d7b8da5af50"
TAG = "bench-" + datetime.now().strftime("%H%M%S")
RAW = os.path.join(OUT, "benchmark-raw.csv")
REPORT = os.path.join(OUT, "benchmark.txt")

raw = []
def record(group, name, ms, note=""):
    raw.append((group, name, round(ms, 3), note))
    print(f"{group},{name},{ms:.3f},{note}")

def p95(vals):
    vals = sorted(vals)
    return vals[max(0, math.ceil(0.95 * len(vals)) - 1)]

def summary(name, vals, unit="ms"):
    return (f"{name}: n={len(vals)}, avg={statistics.mean(vals):.2f}{unit}, "
            f"p95={p95(vals):.2f}{unit}, min={min(vals):.2f}{unit}, max={max(vals):.2f}{unit}")

def now_ms():
    return time.perf_counter() * 1000.0

def cache_key():
    return f"cache:events:{UID}"

def redis_del(key):
    subprocess.run(["docker", "exec", "sr_redis", "redis-cli", "DEL", key],
                   check=True, stdout=subprocess.DEVNULL)

# ---------- dang nhap ----------
login = requests.post(BASE + "/api/auth/login",
                      json={"username": "an", "password": "password123"}, timeout=10)
login.raise_for_status()
token = login.json()["token"]
H = {"Authorization": "Bearer " + token}

lines = []
lines.append("BENCHMARK CHUONG 7 - " + datetime.now().isoformat(timespec="seconds"))
lines.append("Backend: " + BASE)
lines.append("")

# ---------- A. doc danh sach: Mongo vs cache Redis ----------
mongo_ms, cache_ms = [], []
for _ in range(20):
    redis_del(cache_key())
    t = now_ms()
    r = requests.get(BASE + "/api/events", headers=H, timeout=10)
    mongo_ms.append(now_ms() - t)
    r.raise_for_status()
    assert r.json().get("source") == "mongodb", r.text[:200]

redis_del(cache_key())
requests.get(BASE + "/api/events", headers=H, timeout=10).raise_for_status()
for _ in range(20):
    t = now_ms()
    r = requests.get(BASE + "/api/events", headers=H, timeout=10)
    cache_ms.append(now_ms() - t)
    r.raise_for_status()
    assert r.json().get("source") == "redis-cache", r.text[:200]

for v in mongo_ms: record("A", "mongo_list", v)
for v in cache_ms: record("A", "redis_cache_list", v)
lines.append("[A] Doc danh sach su kien")
lines.append(summary("Mongo (cache trong)", mongo_ms))
lines.append(summary("Redis cache (cache trung)", cache_ms))
lines.append("")

# ---------- B. Mongo co index vs khong index ----------
mc = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=5000)
db = mc.schedule_reminder
marker = {"bench": TAG, "userId": "bench-index-user"}
db.events.delete_many(marker)
base = datetime(2024, 1, 1, tzinfo=timezone.utc)
docs = []
for i in range(3000):
    docs.append({
        "bench": TAG,
        "userId": "bench-index-user",
        "title": f"BENCH-INDEX-{i}",
        "description": "ban ghi do hieu nang",
        "location": "",
        "startAt": base + timedelta(hours=6 * i),
        "endAt": base + timedelta(hours=6 * i + 1),
        "allDay": False,
        "categoryId": None,
        "tags": [],
        "priority": "low",
        "status": "pending",
        "recurrence": {"rule": "none", "until": None},
        "reminders": [],
        "checklist": [],
        "attachments": [],
        "createdAt": datetime.now(timezone.utc),
        "updatedAt": datetime.now(timezone.utc),
    })
try:
    db.events.insert_many(docs, ordered=False)
    q = {
        "userId": "bench-index-user",
        "startAt": {
            "$gte": datetime(2025, 1, 1, tzinfo=timezone.utc),
            "$lte": datetime(2025, 2, 1, tzinfo=timezone.utc),
        },
    }
    def explain_once(use_index):
        cmd = {"find": "events", "filter": q, "sort": {"startAt": 1}, "limit": 200}
        if not use_index:
            cmd["hint"] = {"$natural": 1}
        exp = db.command("explain", cmd, verbosity="executionStats")
        st = exp["executionStats"]
        return st["executionTimeMillis"], st["totalDocsExamined"], st["totalKeysExamined"]

    # khoi dong
    explain_once(True); explain_once(False)
    idx_ms, idx_docs = [], []
    scan_ms, scan_docs = [], []
    for _ in range(20):
        ms, d, k = explain_once(True)
        idx_ms.append(ms); idx_docs.append(d)
    for _ in range(20):
        ms, d, k = explain_once(False)
        scan_ms.append(ms); scan_docs.append(d)
    for v in idx_ms: record("B", "mongo_index_ms", v, f"docs={idx_docs[0]}")
    for v in scan_ms: record("B", "mongo_no_index_ms", v, f"docs={scan_docs[0]}")
    lines.append("[B] Loc su kien tren 3.000 ban ghi")
    lines.append(summary("Co index userId_1_startAt_1", idx_ms))
    lines.append(summary("Khong index (hint natural)", scan_ms))
    lines.append(f"Document doc duoc: co index={idx_docs[0]}, khong index={scan_docs[0]}")
finally:
    db.events.delete_many(marker)
lines.append("")

# ---------- C. Neo4j suggestions vs Mongo $lookup ----------
neo = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password123"))
cypher = """
MATCH (u:User {id: $uid})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
WHERE NOT (u)-[:CREATED]->(e)
RETURN e.id AS eventId, e.title AS title, collect(t.name) AS matchedTags, count(t) AS score
ORDER BY score DESC LIMIT $limit
"""
pipeline = [
    {"$addFields": {"userOid": {"$toObjectId": "$userId"}}},
    {"$lookup": {"from": "users", "localField": "userOid", "foreignField": "_id", "as": "user"}},
    {"$unwind": "$user"},
    {"$match": {"user._id": {"$ne": __import__("bson").ObjectId(UID)}}},
    {"$unwind": "$tags"},
    {"$match": {"tags": {"$in": ["hoc-tap", "the-thao"]}}},
    {"$group": {"_id": "$title", "score": {"$sum": 1}}},
    {"$sort": {"score": -1}},
    {"$limit": 5},
]
neo_ms, lookup_ms = [], []
try:
    with neo.session(database="neo4j") as s:
        list(s.run(cypher, uid=UID, limit=5))
        for _ in range(20):
            t = now_ms()
            list(s.run(cypher, uid=UID, limit=5))
            neo_ms.append(now_ms() - t)
    list(db.events.aggregate(pipeline))
    for _ in range(20):
        t = now_ms()
        list(db.events.aggregate(pipeline))
        lookup_ms.append(now_ms() - t)
finally:
    neo.close()
for v in neo_ms: record("C", "neo4j_suggest", v)
for v in lookup_ms: record("C", "mongo_lookup_suggest", v)
lines.append("[C] Goi y su kien: Neo4j vs Mongo $lookup")
lines.append(summary("Neo4j (2 buoc)", neo_ms))
lines.append(summary("Mongo $lookup + unwind + group", lookup_ms))
lines.append("")

# ---------- D. Ghi su kien: 4 CSDL vs chi Mongo ----------
api_ids = []
api_ms = []
for i in range(20):
    t = now_ms()
    r = requests.post(BASE + "/api/events", headers=H, json={
        "title": f"BENCH-API-{TAG}-{i}",
        "description": "benchmark write",
        "startAt": "2026-12-25T01:00:00Z",
        "endAt": "2026-12-25T02:00:00Z",
        "tags": ["bench"],
        "priority": "medium",
        "reminders": [],
    }, timeout=15)
    api_ms.append(now_ms() - t)
    r.raise_for_status()
    api_ids.append(r.json()["_id"])
api_total = sum(api_ms)
for v in api_ms:
    record("D", "api_4db_write", v)

db.events.delete_many({"bench": TAG})
mongo_ms = []
for i in range(20):
    doc = {
        "bench": TAG,
        "userId": UID,
        "title": f"BENCH-MONGO-{TAG}-{i}",
        "description": "benchmark write",
        "location": "",
        "startAt": datetime(2026, 12, 25, 1, tzinfo=timezone.utc),
        "endAt": datetime(2026, 12, 25, 2, tzinfo=timezone.utc),
        "allDay": False,
        "categoryId": None,
        "tags": ["bench"],
        "priority": "medium",
        "status": "pending",
        "recurrence": {"rule": "none", "until": None},
        "reminders": [],
        "checklist": [],
        "attachments": [],
        "createdAt": datetime.now(timezone.utc),
        "updatedAt": datetime.now(timezone.utc),
    }
    t = now_ms()
    db.events.insert_one(doc)
    mongo_ms.append(now_ms() - t)
mongo_total = sum(mongo_ms)
for v in mongo_ms:
    record("D", "mongo_only_write", v)
db.events.delete_many({"bench": TAG})
for eid in api_ids:
    requests.delete(BASE + f"/api/events/{eid}", headers=H, timeout=10)
lines.append("[D] Ghi 20 su kien")
lines.append(summary("API 4 CSDL", api_ms))
lines.append(summary("Chi Mongo", mongo_ms))
lines.append(f"API 4 CSDL: tong={api_total:.2f} ms")
lines.append(f"Chi Mongo: tong={mongo_total:.2f} ms")
lines.append("")

# ---------- E. Cassandra partition vs full scan ----------
cluster = Cluster(["127.0.0.1"], port=9042)
sess = cluster.connect("schedule_reminder")
part_ms, full_ms = [], []
try:
    ps = sess.prepare("SELECT event_time, action FROM activity_logs WHERE user_id=? AND year_month=? LIMIT 50")
    fs = sess.prepare("SELECT event_time, action FROM activity_logs LIMIT 50")
    list(sess.execute(ps, (UID, "2026-12")))
    list(sess.execute(fs))
    for _ in range(20):
        t = now_ms(); list(sess.execute(ps, (UID, "2026-12"))); part_ms.append(now_ms() - t)
    for _ in range(20):
        t = now_ms(); list(sess.execute(fs)); full_ms.append(now_ms() - t)
finally:
    cluster.shutdown()
for v in part_ms: record("E", "cassandra_partition", v)
for v in full_ms: record("E", "cassandra_full_scan", v)
lines.append("[E] Doc 50 dong Cassandra")
lines.append(summary("Theo partition key", part_ms))
lines.append(summary("Quet toan bang", full_ms))
lines.append("")

with open(REPORT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
with open(RAW, "w", encoding="utf-8") as f:
    f.write("group,metric,ms,note\n")
    for row in raw:
        f.write(",".join(str(x) for x in row) + "\n")

print("\n".join(lines))
print("RAW=" + RAW)
print("REPORT=" + REPORT)
PY
