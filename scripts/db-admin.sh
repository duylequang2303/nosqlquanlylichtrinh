#!/usr/bin/env bash
# Backup / restore / export / import cho 4 CSDL cua do an.
# Dung: bash scripts/db-admin.sh <backup|restore|export|import> <mongo|redis|cassandra|neo4j>
set -euo pipefail

ACTION="${1:-}"
DB="${2:-}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TS="$(date +%Y%m%d-%H%M%S)"
OUT="$ROOT/backups/$DB"
MONGO_C=sr_mongodb
REDIS_C=sr_redis
CASS_C=sr_cassandra
NEO_C=sr_neo4j
NEO_USER="${NEO4J_USER:-neo4j}"
NEO_PASS="${NEO4J_PASSWORD:-password123}"
KS=schedule_reminder

usage() {
  echo "Usage: $0 <backup|restore|export|import> <mongo|redis|cassandra|neo4j>" >&2
  exit 2
}

latest() {
  local pattern="$1"
  ls -1t $pattern 2>/dev/null | head -1 || true
}

require_file() {
  if [ -z "${1:-}" ] || [ ! -e "$1" ]; then
    echo "Không tìm thấy bản sao lưu phù hợp. Chạy backup/export trước." >&2
    exit 1
  fi
}

[ -n "$ACTION" ] && [ -n "$DB" ] || usage
mkdir -p "$OUT"

case "$DB" in
  mongo)
    case "$ACTION" in
      backup)
        docker exec "$MONGO_C" mongodump --db "$KS" --archive=/tmp/dump.gz --gzip
        docker cp "$MONGO_C:/tmp/dump.gz" "$OUT/mongo-$TS.archive.gz"
        docker exec "$MONGO_C" rm -f /tmp/dump.gz
        echo "MongoDB backup: $OUT/mongo-$TS.archive.gz"
        ;;
      restore)
        FILE="$(latest "$OUT/mongo-*.archive.gz")"
        require_file "$FILE"
        docker cp "$FILE" "$MONGO_C:/tmp/restore.gz"
        docker exec "$MONGO_C" mongorestore --archive=/tmp/restore.gz --gzip --nsInclude="$KS.*" --drop
        docker exec "$MONGO_C" rm -f /tmp/restore.gz
        echo "MongoDB restore tu $FILE"
        ;;
      export)
        mkdir -p "$OUT/export-$TS"
        for c in users events notes; do
          docker exec "$MONGO_C" mongoexport --db "$KS" --collection "$c" --out="/tmp/$c.json"
          docker cp "$MONGO_C:/tmp/$c.json" "$OUT/export-$TS/$c.json"
          docker exec "$MONGO_C" rm -f "/tmp/$c.json"
        done
        echo "MongoDB export: $OUT/export-$TS"
        ;;
      import)
        DIR="$(latest "$OUT/export-*")"
        require_file "$DIR"
        for c in users events notes; do
          [ -f "$DIR/$c.json" ] || continue
          docker cp "$DIR/$c.json" "$MONGO_C:/tmp/$c.json"
          docker exec "$MONGO_C" mongoimport --db "$KS" --collection "$c" --file="/tmp/$c.json" --mode=upsert
          docker exec "$MONGO_C" rm -f "/tmp/$c.json"
        done
        echo "MongoDB import tu $DIR"
        ;;
      *) usage ;;
    esac
    ;;

  redis)
    case "$ACTION" in
      backup|export)
        docker exec "$REDIS_C" redis-cli SAVE >/dev/null
        docker cp "$REDIS_C:/data/dump.rdb" "$OUT/redis-$TS.rdb"
        echo "Redis RDB: $OUT/redis-$TS.rdb"
        ;;
      restore|import)
        FILE="$(latest "$OUT/redis-*.rdb")"
        require_file "$FILE"
        docker cp "$FILE" "$REDIS_C:/data/dump.rdb"
        docker restart "$REDIS_C" >/dev/null
        for _ in $(seq 1 20); do
          docker exec "$REDIS_C" redis-cli PING >/dev/null 2>&1 && break
          sleep 1
        done
        echo "Redis restore tu $FILE (da restart container)"
        ;;
      *) usage ;;
    esac
    ;;

  cassandra)
    case "$ACTION" in
      backup)
        docker exec "$CASS_C" nodetool snapshot -t "$TS" "$KS"
        mkdir -p "$OUT/snapshot-$TS"
        docker cp "$CASS_C:/var/lib/cassandra/data/$KS" "$OUT/snapshot-$TS/data"
        echo "Cassandra snapshot: $OUT/snapshot-$TS"
        ;;
      export)
        mkdir -p "$OUT/export-$TS"
        for t in activity_logs activity_by_action login_logs daily_activity_stats; do
          docker exec "$CASS_C" cqlsh -e "COPY $KS.$t TO '/tmp/$t.csv' WITH HEADER=true"
          docker cp "$CASS_C:/tmp/$t.csv" "$OUT/export-$TS/$t.csv"
          docker exec "$CASS_C" rm -f "/tmp/$t.csv"
        done
        echo "Cassandra export: $OUT/export-$TS"
        ;;
      import)
        DIR="$(latest "$OUT/export-*")"
        require_file "$DIR"
        for t in activity_logs activity_by_action login_logs; do
          [ -f "$DIR/$t.csv" ] || continue
          docker cp "$DIR/$t.csv" "$CASS_C:/tmp/$t.csv"
          docker exec "$CASS_C" cqlsh -e "COPY $KS.$t FROM '/tmp/$t.csv' WITH HEADER=true"
          docker exec "$CASS_C" rm -f "/tmp/$t.csv"
        done
        echo "Cassandra import tu $DIR"
        ;;
      restore)
        DIR="$(latest "$OUT/export-*")"
        require_file "$DIR"
        for t in activity_logs activity_by_action login_logs; do
          docker exec "$CASS_C" cqlsh -e "TRUNCATE $KS.$t"
          if [ -f "$DIR/$t.csv" ]; then
            docker cp "$DIR/$t.csv" "$CASS_C:/tmp/$t.csv"
            docker exec "$CASS_C" cqlsh -e "COPY $KS.$t FROM '/tmp/$t.csv' WITH HEADER=true"
            docker exec "$CASS_C" rm -f "/tmp/$t.csv"
          fi
        done
        echo "Cassandra restore tu $DIR (counter daily_activity_stats can chay lai rebuild)"
        ;;
      *) usage ;;
    esac
    ;;

  neo4j)
    case "$ACTION" in
      backup|export)
        mkdir -p "$OUT/export-$TS"
        docker exec "$NEO_C" cypher-shell -u "$NEO_USER" -p "$NEO_PASS" \
          "CALL apoc.export.cypher.all('neo4j.cypher', {format:'cypher-shell'})"
        docker cp "$NEO_C:/var/lib/neo4j/import/neo4j.cypher" "$OUT/export-$TS/neo4j.cypher"
        docker exec "$NEO_C" rm -f /var/lib/neo4j/import/neo4j.cypher
        echo "Neo4j dump: $OUT/export-$TS/neo4j.cypher"
        ;;
      restore|import)
        FILE="$(latest "$OUT"/export-*/neo4j.cypher)"
        require_file "$FILE"
        docker cp "$FILE" "$NEO_C:/var/lib/neo4j/import/import.cypher"
        if [ "$ACTION" = "restore" ]; then
          docker exec "$NEO_C" cypher-shell -u "$NEO_USER" -p "$NEO_PASS" "MATCH (n) DETACH DELETE n"
        fi
        docker exec "$NEO_C" cypher-shell -u "$NEO_USER" -p "$NEO_PASS" -f /var/lib/neo4j/import/import.cypher
        docker exec "$NEO_C" rm -f /var/lib/neo4j/import/import.cypher
        echo "Neo4j $ACTION tu $FILE"
        ;;
      *) usage ;;
    esac
    ;;

  *) usage ;;
esac
