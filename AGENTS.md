# AGENTS.md — Quy tắc làm việc cho AI

Đọc `ARCHITECTURE.md` (cùng thư mục) trước mỗi việc. File đó là bản đồ codebase đầy đủ: luồng xử lý, thiết kế 4 CSDL, API, cổng, lệnh chạy. File này chỉ ghi quy tắc làm việc — không lặp lại nội dung của ARCHITECTURE.md.

## Nguyên tắc bắt buộc

- Không dùng CSDL quan hệ. Chỉ MongoDB, Redis, Cassandra, Neo4j, mỗi CSDL đúng vai trò đã ghi trong ARCHITECTURE.md.
- Giữ tiền tố `/api`. Frontend proxy `/api` → `http://localhost:3001`.
- Không commit `.env` hay `node_modules`.
- Backend Node dùng ESM, không thêm comment thừa.

## Đọc code tiết kiệm token

1. Chỉ đọc ARCHITECTURE.md + file này ở đầu việc. Không quét toàn repo.
2. Chỉ mở đúng thư mục/file của phần việc đang làm (đối chiếu cây thư mục trong ARCHITECTURE.md).
3. Không đọc `docs/`, báo cáo `.docx/.pdf/.pptx`, `node_modules`, `.git` trừ khi người dùng yêu cầu làm báo cáo.
4. Không sửa `backend/` (Node) khi việc thuộc `backend-java/` và ngược lại.
5. Khi thêm tính năng: API ở `routes/` hoặc `web/`, logic ở `services/` hoặc `service/`, kết nối DB ở `config/`. Frontend: thêm trang ở `frontend/src/pages/`, gọi API qua `frontend/src/services/api.js`.

## Skill sẵn trong `.opencode/skills/` (khi dùng OpenCode, đã kiểm tra tồn tại)

Thư mục `.opencode/skills/` có 5 skill, mỗi skill có file `SKILL.md`:

- `project-setup/SKILL.md` — cài đặt, chạy, reset, xử lý sự cố.
- `nosql-feature-development/SKILL.md` — thêm/sửa tính năng trên 4 CSDL.
- `database-scripts/SKILL.md` — schema và seed Mongo/Redis/Cassandra/Neo4j.
- `deploy-preview/SKILL.md` — chạy và preview bằng một cổng.
- `course-docs/SKILL.md` — SRS, mô hình CSDL, báo cáo theo tuần.
