# Backend Java — nosql-schedule

Spring Boot 3.3.5, JDK 17, Maven. Cổng 3001. Frontend React giữ nguyên, gọi `/api` qua Vite proxy.

## Chạy

```bash
# 1) Bốn CSDL (ở thư mục gốc repo)
docker compose up -d

# 2) Build
cd backend-java
mvn -q -DskipTests package

# 3) Chạy
SERVER_PORT=3001 java -jar target/nosql-schedule-0.0.1-SNAPSHOT.jar
```

Hoặc `mvn spring-boot:run` (đặt `SERVER_PORT=3001`).

## Tài khoản demo

- Người dùng: `an` / `password123` (dữ liệu seed cũ trong MongoDB).
- Quản trị: `admin` / `admin123` (tạo tự động khi khởi động, đổi bằng `ADMIN_USERNAME`/`ADMIN_PASSWORD`).

## Kiểm tra nhanh

```bash
curl http://localhost:3001/api/health
curl -X POST http://localhost:3001/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"an","password":"password123"}'
```

## Ghi chú

- Cấu hình: `src/main/resources/application.yml`, mẫu biến môi trường: `.env.example`.
- Index MongoDB: `../scripts/mongo-indexes.js`; TTL Cassandra: `../scripts/cassandra-ttl.cql`.
- Backup/restore/import/export: `../scripts/db-admin.sh` (4 endpoint `/api/admin/...`).
- WebSocket: `ws://localhost:3001/ws`.
- Không sửa bản Node trong `backend/`; bản đó là tham chiếu.

## Công cụ xem dữ liệu

Chạy `docker compose up -d` ở thư mục gốc để bật RedisInsight và Kassandra.

| Công cụ | Địa chỉ | Kết nối | Tài khoản |
|---|---|---|---|
| MongoDB Compass 1.53.4 | mở từ menu hoặc `flatpak run com.mongodb.Compass` | `mongodb://localhost:27017/schedule_reminder` | không cần |
| RedisInsight 3.10.2 | `http://localhost:8001` | host `redis`, port `6379`, database 0 | không cần |
| Kassandra 1.6.0 | `http://localhost:8002` | host `cassandra`, port `9042`, datacenter `datacenter1` | không cần |
| Neo4j Browser | `http://localhost:7474` | `bolt://localhost:7687` | `neo4j` / giá trị `NEO4J_PASSWORD` |

Hướng dẫn chụp ảnh: `../docs/huong-dan-chup-anh.md`.
