#!/usr/bin/env python3
"""Vẽ 9 sơ đồ của báo cáo theo đúng mã nguồn đang chạy.

Use case theo UML, kiến trúc 3 tầng, sơ đồ thành phần, sơ đồ tuần tự cho các
luồng nhiều tiến trình, mô hình dữ liệu Cassandra (Chebotko) và Neo4j
(nút - cạnh), sơ đồ trạng thái cho vòng đời sự kiện.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle

plt.rcParams["font.family"] = "DejaVu Sans"

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hinh")
os.makedirs(OUT, exist_ok=True)

NAVY = "#0b3b52"
TEAL = "#0f766e"
TEAL_SOFT = "#ccfbf1"
BLUE_SOFT = "#e0f2fe"
AMBER_SOFT = "#fef3c7"
ROSE_SOFT = "#ffe4e6"
SLATE_SOFT = "#f1f5f9"
WHITE = "#ffffff"
INK = "#0f172a"
MUTED = "#475569"
GREY = "#94a3b8"


def canvas(w=12.8, h=7.6):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(WHITE)
    return fig, ax


def box(ax, x, y, w, h, title, sub="", fc=BLUE_SOFT, ec=NAVY, tsize=11.5,
        ssize=9, lw=1.5, ls="solid", radius=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle=f"round,pad=0.35,rounding_size={radius}",
                                linewidth=lw, edgecolor=ec, facecolor=fc,
                                linestyle=ls, zorder=3))
    if sub:
        ax.text(x + w / 2, y + h / 2 + h * 0.2, title, ha="center", va="center",
                fontsize=tsize, fontweight="bold", color=INK, zorder=4)
        ax.text(x + w / 2, y + h / 2 - h * 0.22, sub, ha="center", va="center",
                fontsize=ssize, color=MUTED, zorder=4, linespacing=1.35)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=tsize, fontweight="bold", color=INK, zorder=4)


def arrow(ax, p1, p2, label="", color=NAVY, ls="solid", rad=0.0, lsize=8.4,
          loff=(0, 1.2), style="-|>", lw=1.3):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=13,
                                 linewidth=lw, color=color,
                                 connectionstyle=f"arc3,rad={rad}",
                                 linestyle=ls, zorder=2,
                                 shrinkA=0, shrinkB=0))
    if label:
        mx = (p1[0] + p2[0]) / 2 + loff[0]
        my = (p1[1] + p2[1]) / 2 + loff[1]
        ax.text(mx, my, label, ha="center", va="bottom", fontsize=lsize,
                color=MUTED, style="italic", zorder=6,
                bbox=dict(facecolor=WHITE, edgecolor="none", pad=1))


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    print("saved", path)


def sequence(ax, actors, xs, msgs, title_alt="", alt_text="", top=95, bottom=7):
    for name, x in zip(actors, xs):
        box(ax, x - 6.2, top - 5, 12.4, 8.5, name, tsize=9.4, fc=SLATE_SOFT,
            radius=0.7, lw=1.2)
        ax.plot([x, x], [top - 5, bottom + 8], color=GREY, lw=1.0,
                ls=(0, (4, 3)), zorder=1)
    for f, t, y, text, dashed in msgs:
        x1, x2 = xs[actors.index(f)], xs[actors.index(t)]
        if f == t:
            ax.annotate("", xy=(x1 + 2, y - 3), xytext=(x1 + 2, y + 2),
                        arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.2,
                                        connectionstyle="arc3,rad=-1.5"))
            ax.text(x1 + 4, y - 3, text, fontsize=8, color=MUTED,
                    style="italic", va="center", zorder=6)
            continue
        ls = (0, (4, 3)) if dashed else "solid"
        arrow(ax, (x1, y), (x2, y), "", ls=ls)
        ax.text((x1 + x2) / 2, y + 0.9, text, ha="center", fontsize=8.3,
                color=INK if not dashed else MUTED, va="bottom",
                bbox=dict(facecolor=WHITE, edgecolor="none", pad=1.2), zorder=6)
    if title_alt:
        ax.add_patch(Rectangle((1.5, bottom), 97, 8, facecolor="#fff5f5",
                               edgecolor="#b91c1c", lw=1.2, zorder=4))
        ax.text(3, bottom + 6.4, "alt  " + title_alt, fontsize=8.8,
                fontweight="bold", color="#b91c1c", va="center", zorder=6)
        ax.text(3, bottom + 3.4, alt_text, fontsize=8.2, color="#7f1d1d",
                va="center", zorder=6)


# ------------------------------------------------------- Hình 3.1: ca sử dụng
def hinh_usecase():
    fig, ax = canvas()
    ax.add_patch(Rectangle((27, 7), 46, 86, fill=False, edgecolor=NAVY, lw=1.6))
    ax.text(50, 95.5, "Hệ thống quản lý lịch trình", ha="center", fontsize=12,
            fontweight="bold", color=NAVY)

    ax.add_patch(plt.Circle((12, 59), 1.8, fill=False, edgecolor=INK, lw=1.6))
    ax.plot([12, 12], [57.2, 52.4], color=INK, lw=1.6)
    ax.plot([9.6, 14.4], [55.9, 55.9], color=INK, lw=1.6)
    ax.plot([12, 10.0], [52.4, 49.2], color=INK, lw=1.6)
    ax.plot([12, 14.0], [52.4, 49.2], color=INK, lw=1.6)
    ax.text(12, 45.8, "Người dùng", ha="center", fontsize=10, fontweight="bold")

    ax.add_patch(plt.Circle((88, 59), 1.8, fill=False, edgecolor=INK, lw=1.6))
    ax.plot([88, 88], [57.2, 52.4], color=INK, lw=1.6)
    ax.plot([85.6, 90.4], [55.9, 55.9], color=INK, lw=1.6)
    ax.plot([88, 86.0], [52.4, 49.2], color=INK, lw=1.6)
    ax.plot([88, 90.0], [52.4, 49.2], color=INK, lw=1.6)
    ax.text(88, 45.8, "Bộ lập lịch", ha="center", fontsize=10, fontweight="bold")

    rows = [
        (86, "Đăng ký / Đăng nhập"),
        (77, "Xem lịch theo tháng"),
        (68, "Tạo / sửa / xoá sự kiện"),
        (59, "Hoàn thành sự kiện"),
        (50, "Quản lý ghi chú"),
        (41, "Nhận gợi ý từ AI"),
        (32, "Thêm gợi ý vào lịch"),
        (23, "Xem hoạt động cá nhân"),
    ]
    for y, name in rows:
        ax.add_patch(Ellipse((50, y), 26, 7.2, facecolor=TEAL_SOFT,
                             edgecolor=NAVY, lw=1.2, zorder=2))
        ax.text(50, y, name, ha="center", va="center", fontsize=9.2, zorder=3)
        ax.plot([14.2, 37], [55, y], color=GREY, lw=0.9, zorder=1)

    # «include»: thêm gợi ý vào lịch thì phải tạo sự kiện
    ax.annotate("", xy=(62.6, 68), xytext=(62.6, 32),
                arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.1,
                                linestyle=(0, (4, 3)), connectionstyle="arc3,rad=-0.45"))
    ax.text(69.5, 50, "«include»", fontsize=8, color=TEAL, style="italic",
            rotation=90, va="center")

    ax.add_patch(Ellipse((57, 12), 26, 7.2, facecolor=AMBER_SOFT,
                         edgecolor=NAVY, lw=1.2, zorder=2))
    ax.text(57, 12, "Gửi nhắc nhở", ha="center", va="center", fontsize=9.2, zorder=3)
    ax.plot([86.2, 70.2], [55, 12], color=GREY, lw=0.9, zorder=1)
    ax.text(50, 2.2, "Mọi ca sử dụng đều yêu cầu đăng nhập, trừ Đăng ký.",
            ha="center", fontsize=8.5, color=MUTED, style="italic")
    save(fig, "hinh_02_usecase.png")


# ------------------------------------------------------- Hình 3.2: kiến trúc
def hinh_kien_truc():
    fig, ax = canvas()
    for y, h, label in ((82, 14, "TẦNG TRÌNH BÀY"), (50, 30, "TẦNG ỨNG DỤNG"),
                        (4, 40, "TẦNG DỮ LIỆU")):
        ax.add_patch(Rectangle((0.5, y), 99, h, facecolor="#f8fafc",
                               edgecolor="#e2e8f0", lw=1.0, zorder=0))
        ax.text(1.6, y + h - 2.4, label, fontsize=8.6, color=GREY,
                fontweight="bold", va="center")

    box(ax, 5, 84, 20, 9, "Người dùng", "trình duyệt web", fc=BLUE_SOFT)
    box(ax, 30, 84, 26, 9, "Frontend React 18", "Vite 5 · cổng 5173", fc=TEAL_SOFT)
    arrow(ax, (25.5, 88.5), (29.5, 88.5))
    ax.text(27.5, 89.4, "HTTPS", ha="center", fontsize=7.6, color=MUTED, style="italic")

    box(ax, 22, 58, 46, 16, "Backend API — Node.js + Express 4",
        "REST /api · JWT · kiểm tra userId từ token · cổng 3001",
        fc=BLUE_SOFT, tsize=11.5, ssize=8.8)
    box(ax, 5, 58, 14, 16, "Cron nhắc nhở", "node-cron\nmỗi phút", fc=AMBER_SOFT,
        tsize=9.2, ssize=7.8)
    box(ax, 74, 58, 21, 16, "Dịch vụ AI", "TokenHarbor\nDeepSeek V4.1 Flash",
        fc=ROSE_SOFT, ls=(0, (4, 3)), ssize=8.0)
    arrow(ax, (43, 83.5), (43, 74.5), "HTTPS / JSON", loff=(7, -1.2))
    arrow(ax, (68.5, 66), (73.5, 66), "HTTPS", ls=(0, (4, 3)), style="<|-|>")
    arrow(ax, (12, 74.5), (22, 70), "")
    ax.text(16.5, 71.0, "đọc sự kiện,\nđặt nhắc", fontsize=7.4, color=MUTED,
            style="italic", ha="center", va="bottom")

    box(ax, 8, 34, 84, 10, "Dịch vụ truy cập dữ liệu",
        "Mongoose models · redisService · reminderService · cassandraService · graphService",
        fc=SLATE_SOFT, tsize=10, ssize=8.0)
    arrow(ax, (45, 57.5), (45, 44.5), "")

    dbs = [
        (3, "MongoDB", "tài liệu\ntài khoản · sự kiện · ghi chú", TEAL_SOFT, "mongoose"),
        (28, "Redis", "khoá – giá trị\nphiên · cache · điểm · hàng đợi", AMBER_SOFT, "ioredis"),
        (53, "Cassandra", "họ cột\nnhật ký · đếm theo ngày", BLUE_SOFT, "cassandra-driver"),
        (78, "Neo4j", "đồ thị\nngười – nhãn – sự kiện", SLATE_SOFT, "Cypher / driver"),
    ]
    for x, name, sub, fc, drv in dbs:
        box(ax, x, 9, 20, 15, name, sub, fc=fc, tsize=11, ssize=7.8)
        ax.text(x + 10, 6.2, drv, ha="center", fontsize=7.2, color=GREY)
        arrow(ax, (x + 10, 33.5), (x + 10, 24.5), "")

    ax.text(50, 1.2, "Không client nào kết nối trực tiếp cơ sở dữ liệu; backend là nơi duy nhất giữ thông tin kết nối.",
            ha="center", fontsize=7.8, color=MUTED, style="italic")
    save(fig, "hinh_01_kien_truc.png")


# ------------------------------------------------------- Hình 3.3: thành phần
def hinh_thanh_phan():
    fig, ax = canvas()

    def row(y, label, items, w, fc):
        ax.text(2, y + 11.4, label, fontsize=8.2, color=GREY, fontweight="bold",
                va="center")
        n = len(items)
        gap = (96 - n * w) / (n + 1)
        for i, name in enumerate(items):
            x = gap + i * (w + gap)
            box(ax, x, y, w, 9, name, tsize=8.8, fc=fc, radius=0.7, lw=1.2)

    ax.text(50, 95, "«component» Sơ đồ thành phần và phụ thuộc",
            ha="center", fontsize=10.5, color=NAVY, fontweight="bold")

    row(80, "Trình bày", ["Đăng nhập", "Lịch trình", "Ghi chú", "Hoạt động", "Gợi ý AI"],
        16.5, TEAL_SOFT)
    row(59, "API", ["authRoutes", "eventRoutes", "noteRoutes", "logRoutes", "graphRoutes", "aiRoutes"],
        13.8, BLUE_SOFT)
    row(38, "Nghiệp vụ", ["models", "redisService", "cassandraService", "graphService"],
        20.5, BLUE_SOFT)
    row(13, "Lưu trữ", ["MongoDB", "Redis", "Cassandra", "Neo4j"], 19.5, SLATE_SOFT)

    arrow(ax, (50, 79.5), (50, 68.5), "REST /api (JSON, JWT)")
    arrow(ax, (50, 58.5), (50, 47.5), "gọi hàm service")

    pairs = [("models", "MongoDB", "Mongoose"), ("redisService", "Redis", "cache · ZSET"),
             ("cassandraService", "Cassandra", "CQL"), ("graphService", "Neo4j", "Cypher")]
    xs = {"models": 5.5, "redisService": 28.5, "cassandraService": 51.5, "graphService": 74.5,
          "MongoDB": 12.75, "Redis": 37.25, "Cassandra": 61.75, "Neo4j": 86.25}
    for svc, db, lab in pairs:
        arrow(ax, (xs[svc], 37.5), (xs[db], 22.5), lab, lsize=7.4, loff=(0, 1.0))

    ax.text(50, 4.5, "Mũi tên là quan hệ phụ thuộc: mô-đun trên gọi mô-đun dưới, không có chiều ngược lại.",
            ha="center", fontsize=8, color=MUTED, style="italic")
    save(fig, "hinh_03_thanh_phan.png")


# ------------------------------------------------------- Hình 3.4: Cassandra
def hinh_cassandra():
    fig, ax = canvas()
    ax.text(50, 96, "Mô hình dữ liệu Cassandra: một bảng cho mỗi truy vấn (ký hiệu Chebotko)",
            ha="center", fontsize=10, color=MUTED, style="italic")

    def table(x, y, w, name, cols, q):
        h = 4.6 + len(cols) * 3.3 + 2.4
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.8",
                                    facecolor=WHITE, edgecolor=NAVY, lw=1.3, zorder=3))
        ax.add_patch(FancyBboxPatch((x, y + h - 4.6), w, 4.6,
                                    boxstyle="round,pad=0.3,rounding_size=0.8",
                                    facecolor=BLUE_SOFT, edgecolor=NAVY, lw=1.3, zorder=4))
        ax.text(x + w / 2, y + h - 2.3, name, ha="center", va="center",
                fontsize=9.4, fontweight="bold", family="monospace", zorder=5)
        for i, (mark, col) in enumerate(cols):
            yy = y + h - 7.2 - i * 3.3
            ax.text(x + 1.4, yy, mark, fontsize=7.4, color=TEAL,
                    fontweight="bold", family="monospace", zorder=5)
            ax.text(x + 4.6, yy, col, fontsize=8.0, color=INK,
                    family="monospace", zorder=5)
        ax.text(x, y - 3.0, q, fontsize=7.4, color=MUTED, style="italic", va="center")

    table(5, 60, 41, "activity_logs",
          [("K", "user_id"), ("K", "year_month"), ("C↓", "event_time"),
           ("C", "action"), ("", "target_id"), ("", "metadata")],
          "Q1: lịch sử của một người trong tháng, mới nhất trước")
    table(54, 60, 41, "activity_by_action",
          [("K", "user_id"), ("K", "action"), ("C", "year_month"),
           ("C↓", "event_time"), ("", "target_id"), ("", "metadata")],
          "Q2: lọc lịch sử theo loại hành động")
    table(5, 24, 41, "daily_activity_stats",
          [("K", "user_id"), ("C", "day"), ("C", "action"),
           ("", "total (counter)")],
          "Q3: đếm số hành động theo ngày trong tháng")
    table(54, 24, 41, "login_logs",
          [("K", "user_id"), ("C", "login_date"), ("C↓", "event_time"),
           ("", "ip"), ("", "device"), ("", "success")],
          "Q4: lịch sử đăng nhập, gồm cả lần thất bại")

    ax.add_patch(FancyBboxPatch((3, 3), 94, 8.5, boxstyle="round,pad=0.3,rounding_size=0.8",
                                facecolor=SLATE_SOFT, edgecolor="#cbd5e1", lw=1.0))
    ax.text(5, 9.0, "Quy tắc", fontsize=8.6, fontweight="bold", color=INK)
    ax.text(5, 5.6, "K = khoá phân vùng, C = khoá sắp xếp (↓ giảm dần). Truy vấn phải chỉ định đủ "
                    "khoá phân vùng; cần lọc theo hành động thì đọc activity_by_action thay vì quét activity_logs.",
            fontsize=7.5, color=MUTED, va="center")
    save(fig, "hinh_07_cassandra_khoa.png")


# ------------------------------------------------------- Hình 3.5: Neo4j
def hinh_neo4j():
    fig, ax = canvas()
    ax.text(50, 96, "Mô hình đồ thị Neo4j: nút, cạnh có nhãn và truy vấn gợi ý",
            ha="center", fontsize=10, color=MUTED, style="italic")

    box(ax, 4, 58, 26, 18, "User", "id · username\nfullName", fc=TEAL_SOFT)
    box(ax, 37, 58, 26, 18, "Event", "id · title · startAt", fc=BLUE_SOFT)
    box(ax, 70, 58, 26, 18, "Tag", "name", fc=AMBER_SOFT)

    arrow(ax, (30, 67), (36.5, 67), "CREATED", lsize=7.6, loff=(0, 1.0))
    arrow(ax, (63, 67), (69.5, 67), "TAGGED_WITH", lsize=7.0, loff=(0, 1.0))
    ax.add_patch(FancyArrowPatch((17, 76.4), (83, 76.4), arrowstyle="-|>",
                                 mutation_scale=13, lw=1.3, color=NAVY,
                                 connectionstyle="arc3,rad=-0.32", zorder=2))
    ax.text(50, 88.5, "INTERESTED_IN", fontsize=7.8, color=MUTED, style="italic",
            ha="center")
    ax.text(50, 92.2, "Ràng buộc UNIQUE: User.id · Event.id · Tag.name",
            fontsize=7.6, color=MUTED, ha="center")

    ax.add_patch(FancyBboxPatch((2, 4), 47, 40, boxstyle="round,pad=0.4,rounding_size=1.0",
                                facecolor=SLATE_SOFT, edgecolor="#cbd5e1", lw=1.0))
    ax.text(4, 40, "Gợi ý sự kiện", fontsize=8.4, fontweight="bold", color=INK)
    ax.text(4, 22, "MATCH (u:User {id:$id})-[:INTERESTED_IN]->(t:Tag)\n"
                   "      <-[:TAGGED_WITH]-(e:Event)\n"
                   "WHERE NOT (u)-[:CREATED]->(e)\n"
                   "RETURN e.id, e.title, count(t) AS score\n"
                   "ORDER BY score DESC LIMIT $limit",
            fontsize=6.4, family="monospace", color=MUTED, va="center")

    ax.add_patch(FancyBboxPatch((51, 4), 47, 40, boxstyle="round,pad=0.4,rounding_size=1.0",
                                facecolor=SLATE_SOFT, edgecolor="#cbd5e1", lw=1.0))
    ax.text(53, 40, "Người dùng tương tự", fontsize=8.4, fontweight="bold", color=INK)
    ax.text(53, 22, "MATCH (u:User {id:$id})-[:INTERESTED_IN]->(t:Tag)\n"
                    "      <-[:INTERESTED_IN]-(o:User)\n"
                    "WHERE o.id <> $id\n"
                    "RETURN o.username, collect(t.name), count(t) AS common\n"
                    "ORDER BY common DESC LIMIT $limit",
            fontsize=6.4, family="monospace", color=MUTED, va="center")
    save(fig, "hinh_08_neo4j.png")


# ------------------------------------------------------- Hình 3.6: tạo sự kiện
def hinh_tao_su_kien():
    fig, ax = canvas()
    actors = ["Người dùng", "React SPA", "Express API", "MongoDB", "Redis", "Neo4j", "Cassandra"]
    xs = [6.5, 21.5, 36.5, 54, 67, 80, 93]
    msgs = [
        ("Người dùng", "React SPA", 85, "POST /api/events (JWT)", False),
        ("React SPA", "Express API", 79, "POST /api/events", False),
        ("Express API", "Express API", 73, "lọc trường, kiểm tra ngày", False),
        ("Express API", "MongoDB", 66, "insertOne(events)", False),
        ("MongoDB", "Express API", 60, "trả _id", True),
        ("Express API", "Redis", 53, "DEL cache:events:{userId}", False),
        ("Express API", "Redis", 46, "ZADD reminders:due + SET payload", False),
        ("Express API", "Neo4j", 39, "MERGE Event · CREATED · TAGGED_WITH", True),
        ("Express API", "Cassandra", 32, "INSERT activity_logs", True),
        ("Express API", "React SPA", 25, "201 + sự kiện", True),
        ("React SPA", "Người dùng", 19, "hiển thị trong lịch", True),
    ]
    sequence(ax, actors, xs, msgs, "lỗi ở Neo4j hoặc Cassandra",
             "Chỉ ghi cảnh báo; sự kiện đã lưu trong MongoDB và nhắc đã vào hàng đợi.", bottom=6)
    save(fig, "hinh_04_luong_tao_su_kien.png")


# ------------------------------------------------------- Hình 3.7: cron
def hinh_nhac_nho():
    fig, ax = canvas()
    actors = ["node-cron", "Redis", "Cassandra"]
    xs = [18, 52, 84]
    msgs = [
        ("node-cron", "Redis", 82, "SET lock:job:reminder-job 1 NX EX 25", False),
        ("Redis", "node-cron", 75, "OK / nil", True),
        ("node-cron", "Redis", 66, "ZRANGEBYSCORE reminders:due 0 now", False),
        ("Redis", "node-cron", 59, "danh sách reminderId", True),
        ("node-cron", "node-cron", 51, "kiểm tra payload", False),
        ("node-cron", "Cassandra", 43, "INSERT activity_logs reminder_sent", False),
        ("node-cron", "Redis", 35, "ZREM + DEL reminder:payload", False),
    ]
    sequence(ax, actors, xs, msgs, "không lấy được khoá hoặc payload hỏng",
             "Bỏ qua vòng chạy; payload hỏng bị xoá khỏi hàng đợi để cron không kẹt.", bottom=6)
    save(fig, "hinh_05_luong_nhac_nho.png")


# ------------------------------------------------------- Hình 3.8: AI
def hinh_goi_y_ai():
    fig, ax = canvas()
    actors = ["Người dùng", "React SPA", "Express API", "MongoDB", "Dịch vụ AI"]
    xs = [9, 28, 47, 66, 85]
    msgs = [
        ("Người dùng", "React SPA", 85, "bấm Tạo gợi ý", False),
        ("React SPA", "Express API", 79, "POST /api/ai/suggestions", False),
        ("Express API", "MongoDB", 72, "find events (chưa xong, 20) + notes (8)", False),
        ("MongoDB", "Express API", 65, "tài liệu", True),
        ("Express API", "Dịch vụ AI", 57, "POST /chat/completions (prompt)", False),
        ("Dịch vụ AI", "Express API", 50, "văn bản 3 dòng", True),
        ("Express API", "Express API", 43, "parseSuggestions + lọc giờ quá khứ", False),
        ("Express API", "React SPA", 35, "items: title · startAt · reason · tags", True),
        ("Người dùng", "React SPA", 27, "Thêm vào lịch", False),
        ("React SPA", "Express API", 20, "POST /api/events", False),
        ("Express API", "MongoDB", 13, "insertOne(events)", False),
    ]
    sequence(ax, actors, xs, msgs, "AI lỗi, quá hạn hoặc trả rỗng",
             "Trả 502/504; không ghi gì vào lịch, người dùng thử lại.", bottom=6)
    save(fig, "hinh_06_luong_goi_y_ai.png")


# ------------------------------------------------------- Hình 3.9: trạng thái
def hinh_hoan_thanh():
    fig, ax = canvas()

    def state(x, y, w, h, name, fc=BLUE_SOFT, size=11):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=3.5",
                                    facecolor=fc, edgecolor=NAVY, lw=1.6, zorder=3))
        ax.text(x + w / 2, y + h / 2, name, ha="center", va="center",
                fontsize=size, fontweight="bold", color=INK, zorder=4)

    ax.add_patch(plt.Circle((12, 58), 1.6, color=INK, zorder=4))
    state(30, 51, 22, 14, "pending")
    state(64, 51, 22, 14, "done", fc=TEAL_SOFT)
    state(47, 14, 24, 14, "lần kế tiếp\n(pending)", fc=AMBER_SOFT)

    arrow(ax, (13.8, 58), (29.5, 58))
    arrow(ax, (52.5, 58), (63.5, 58), "PATCH /:id/complete")
    ax.text(58, 61.5, "cộng điểm 1 lần", fontsize=7.8, color=MUTED, style="italic",
            ha="center")
    arrow(ax, (75, 50.5), (70, 28.5))
    ax.text(77.5, 40, "rule ≠ none\nvà next ≤ until", fontsize=8, color=MUTED,
            style="italic", va="center")
    ax.text(60, 21.5, "tạo sự kiện mới, đặt nhắc,\nđồng bộ Neo4j, ghi log",
            fontsize=7.6, color=MUTED, style="italic", va="center")

    ax.add_patch(FancyBboxPatch((3, 2), 94, 8, boxstyle="round,pad=0.4,rounding_size=0.8",
                                facecolor=SLATE_SOFT, edgecolor="#cbd5e1", lw=1.0))
    ax.text(5, 7.2, "Quy tắc nghiệp vụ", fontsize=8.6, fontweight="bold", color=INK)
    ax.text(5, 4.0, "Chỉ cộng điểm khi trạng thái đổi từ pending sang done: high 15, medium 10, low 5. "
                    "Lược đồ có status cancelled nhưng chưa có endpoint đổi sang trạng thái này.",
            fontsize=7.5, color=MUTED, va="center")
    save(fig, "hinh_09_hoan_thanh.png")


if __name__ == "__main__":
    hinh_usecase()
    hinh_kien_truc()
    hinh_thanh_phan()
    hinh_cassandra()
    hinh_neo4j()
    hinh_tao_su_kien()
    hinh_nhac_nho()
    hinh_goi_y_ai()
    hinh_hoan_thanh()
