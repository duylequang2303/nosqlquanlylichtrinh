"""Sinh các sơ đồ minh hoạ cho báo cáo (thiết kế theo kích thước in A4).

Ảnh được vẽ ở 8.6 x 5.0 inch rồi chèn vào báo cáo với bề rộng 16 cm,
tương đương tỉ lệ thu nhỏ khoảng 73%, nên cỡ chữ hiệu dụng vẫn đọc được.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["axes.unicode_minus"] = False

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "hinh"))
os.makedirs(OUT, exist_ok=True)

NAVY = "#000000"
BLUE = "#000000"
LIGHT = "#FFFFFF"
GREEN = "#000000"
GREEN_L = "#FFFFFF"
ORANGE = "#000000"
ORANGE_L = "#FFFFFF"
RED = "#000000"
RED_L = "#FFFFFF"
GREY = "#000000"

T_TITLE = 13      # tiêu đề hình
T_BOX = 11        # tiêu đề ô
T_LINE = 9.2      # dòng mô tả
T_NOTE = 9.5      # ghi chú


def canvas(w=8.6, h=5.0):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title, lines=(), fc=LIGHT, ec=BLUE, tc=NAVY, ts=T_BOX, ls=T_LINE):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.35,rounding_size=1.0",
                                linewidth=1.3, edgecolor=ec, facecolor=fc, zorder=2))
    n = len(lines)
    if n == 0:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=ts, fontweight="bold", color=tc, zorder=3)
        return
    top = y + h * 0.70
    ax.text(x + w / 2, top, title, ha="center", va="center",
            fontsize=ts, fontweight="bold", color=tc, zorder=3)
    gap = (h * 0.52) / max(n, 1)
    for i, ln in enumerate(lines):
        ax.text(x + w / 2, top - gap * (i + 1), ln, ha="center", va="center",
                fontsize=ls, color=GREY, zorder=3)


def arrow(ax, p1, p2, color=BLUE, lw=1.4, label=None, lx=None, ly=None, fs=T_NOTE):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11,
                                 linewidth=lw, color=color, shrinkA=2, shrinkB=2, zorder=1))
    if label:
        mx = lx if lx is not None else (p1[0] + p2[0]) / 2
        my = ly if ly is not None else (p1[1] + p2[1]) / 2
        ax.text(mx, my, label, ha="center", va="center", fontsize=fs, color=GREY,
                style="italic", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"), zorder=4)


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white", pad_inches=0.15)
    plt.close(fig)
    print("saved", path)


def hinh_kien_truc():
    fig, ax = canvas()
    ax.text(50, 97, "Kiến trúc tổng thể với bốn hệ quản trị CSDL NoSQL",
            ha="center", fontsize=T_TITLE, fontweight="bold", color=NAVY)

    box(ax, 1, 54, 24, 22, "Frontend", ["React + Vite", "cổng 5173"])
    box(ax, 33, 54, 30, 22, "Backend", ["Node.js + Express", "cổng 3001"])

    arrow(ax, (25, 65), (33, 65), label="/api", ly=68.5)

    dbs = [
        (72, 74, "MongoDB", ["document", "dữ liệu chính"], GREEN, GREEN_L),
        (72, 48, "Redis", ["key-value", "cache, phiên", "hàng đợi"], RED, RED_L),
        (72, 26, "Cassandra", ["column-family", "nhật ký hoạt động"], ORANGE, ORANGE_L),
        (72, 2, "Neo4j", ["graph", "quan hệ và gợi ý"], BLUE, LIGHT),
    ]
    for x, y, t, lines, ec, fc in dbs:
        box(ax, x, y, 26, 19, t, lines, fc=fc, ec=ec, tc=ec)
        arrow(ax, (63, 65), (72, y + 9.5), color=ec, lw=1.1)

    box(ax, 33, 16, 30, 18, "Cron job", ["chạy mỗi phút", "khoá phân tán SET NX EX"],
        fc=ORANGE_L, ec=ORANGE, tc=ORANGE)
    arrow(ax, (48, 34), (48, 54), color=ORANGE, lw=1.1)
    save(fig, "hinh_01_kien_truc.png")


def hinh_luong_tao_su_kien():
    fig, ax = canvas(8.6, 5.2)
    ax.text(50, 97, "Luồng xử lý khi tạo một sự kiện",
            ha="center", fontsize=T_TITLE, fontweight="bold", color=NAVY)

    steps = [
        ("1", "Client gửi POST /api/events", "React → Express", BLUE, LIGHT),
        ("2", "Ghi tài liệu sự kiện", "MongoDB", GREEN, GREEN_L),
        ("3", "Xoá cache danh sách", "Redis DEL", RED, RED_L),
        ("4", "Đồng bộ nút và nhãn", "Neo4j MERGE", BLUE, LIGHT),
        ("5", "Đẩy nhắc nhở vào hàng đợi", "Redis ZADD", RED, RED_L),
        ("6", "Ghi nhật ký hoạt động", "Cassandra INSERT", ORANGE, ORANGE_L),
    ]
    y = 84
    for i, (n, title, db, ec, fc) in enumerate(steps):
        ax.add_patch(FancyBboxPatch((3, y - 3.4), 6, 8.6,
                                    boxstyle="round,pad=0.2,rounding_size=0.9",
                                    fc=NAVY, ec=NAVY, zorder=3))
        ax.text(6, y + 0.9, n, ha="center", va="center", color="white",
                fontsize=12, fontweight="bold", zorder=4)
        box(ax, 12, y - 4.2, 62, 10.2, title, [db], fc=fc, ec=ec, tc=ec)
        if i < len(steps) - 1:
            arrow(ax, (43, y - 4.6), (43, y - 8.4), lw=1.1)
        y -= 13.4

    ax.text(86, 55, "Nếu bước 3–6 lỗi,\nMongoDB đã ghi xong\n→ dữ liệu có thể lệch",
            ha="center", va="center", fontsize=T_NOTE, color=RED, style="italic",
            bbox=dict(boxstyle="round,pad=0.45", fc=RED_L, ec=RED, lw=0.9))
    save(fig, "hinh_02_luong_tao_su_kien.png")


def hinh_cassandra_partition():
    fig, ax = canvas(8.6, 4.9)
    ax.text(50, 96, "Khoá của bảng activity_logs", ha="center",
            fontsize=T_TITLE, fontweight="bold", color=NAVY)
    ax.text(50, 88, "PRIMARY KEY ((user_id, year_month), event_time, action)",
            ha="center", fontsize=T_NOTE, color=GREY, family="DejaVu Sans Mono")

    parts = [
        (4, "Phân vùng 1", ["user 1 · 2026-10"], ["30/10  create_event", "29/10  complete", "29/10  login"]),
        (35, "Phân vùng 2", ["user 1 · 2026-11"], ["30/11  reminder_sent", "30/11  list_events", "28/11  login"]),
        (66, "Phân vùng 3", ["user 2 · 2026-11"], ["30/11  create_note", "27/11  login", "25/11  delete"]),
    ]
    for x, title, key, rows in parts:
        ax.add_patch(FancyBboxPatch((x, 34), 30, 46, boxstyle="round,pad=0.35,rounding_size=1.0",
                                    fc="#FFFFFF", ec=ORANGE, lw=1.3, zorder=2))
        ax.text(x + 15, 75, title, ha="center", fontsize=T_BOX, fontweight="bold", color=ORANGE)
        ax.text(x + 15, 67, key[0], ha="center", fontsize=T_LINE, color=NAVY, family="DejaVu Sans Mono")
        ax.plot([x + 2, x + 28], [61, 61], color=ORANGE, lw=0.8, ls=":")
        for i, r in enumerate(rows):
            ax.text(x + 15, 55 - i * 7, r, ha="center", fontsize=T_LINE, color=GREY)

    ax.text(50, 26, "Mỗi phân vùng là một người dùng trong một tháng → kích thước bị chặn trên",
            ha="center", fontsize=T_LINE, color=NAVY)
    ax.text(50, 18, "Đánh đổi: không lọc hiệu quả theo action → cần bảng phụ",
            ha="center", fontsize=T_LINE, color=RED, style="italic")
    save(fig, "hinh_03_cassandra_partition.png")


def hinh_neo4j_graph():
    fig, ax = canvas(8.6, 4.9)
    ax.text(50, 96, "Mô hình đồ thị Neo4j", ha="center",
            fontsize=T_TITLE, fontweight="bold", color=NAVY)

    box(ax, 4, 58, 24, 18, "User", ["id, username"], fc="#FFFFFF", ec=GREEN, tc=GREEN)
    box(ax, 38, 58, 24, 18, "Event", ["id, title"], fc=LIGHT, ec=BLUE, tc=BLUE)
    box(ax, 72, 58, 24, 18, "Tag", ["name"], fc="#FFFFFF", ec=ORANGE, tc=ORANGE)

    arrow(ax, (28, 67), (38, 67), color=GREEN, label="CREATED", ly=70.5)
    arrow(ax, (62, 67), (72, 67), color=ORANGE, label="TAGGED_WITH", ly=70.5)

    arrow(ax, (16, 58), (16, 44), color=GREEN, lw=1.2)
    arrow(ax, (16, 44), (84, 44), color=GREEN, lw=1.2)
    arrow(ax, (84, 44), (84, 58), color=GREEN, lw=1.2)
    ax.text(50, 40, "INTERESTED_IN", ha="center", fontsize=T_NOTE, color=GREEN, style="italic")

    box(ax, 4, 10, 30, 20, "Người dùng khác", ["FOLLOWS *..3"], fc="#FFFFFF", ec=NAVY, tc=NAVY)
    box(ax, 40, 10, 56, 20, "Truy vấn gợi ý",
        ["MATCH (u)-[:INTERESTED_IN]->(t)<-[:TAGGED_WITH]-(e)",
         "WHERE NOT (u)-[:CREATED]->(e)  RETURN e, count(t)"],
        fc="#FFFFFF", ec=BLUE, tc=NAVY, ls=8.6)
    save(fig, "hinh_04_neo4j_graph.png")


def hinh_luong_nhac_nho():
    fig, ax = canvas(8.6, 4.6)
    ax.text(50, 96, "Luồng xử lý nhắc nhở của cron job", ha="center",
            fontsize=T_TITLE, fontweight="bold", color=NAVY)

    box(ax, 2, 74, 21, 18, "node-cron", ["mỗi phút"], fc="#FFFFFF", ec=ORANGE, tc=ORANGE)
    box(ax, 28, 74, 30, 18, "Lấy khoá", ["SET lock NX EX"], fc=RED_L, ec=RED, tc=RED)
    box(ax, 63, 74, 33, 18, "Đọc nhắc đến hạn", ["ZRANGEBYSCORE"], fc=RED_L, ec=RED, tc=RED)
    arrow(ax, (23, 83), (28, 83))
    arrow(ax, (58, 83), (63, 83))

    box(ax, 63, 48, 33, 18, "Nạp nội dung", ["GET reminder:payload"], fc=RED_L, ec=RED, tc=RED)
    arrow(ax, (79, 74), (79, 66))

    box(ax, 63, 26, 33, 18, "Ghi nhật ký", ["INSERT activity_logs"], fc=ORANGE_L, ec=ORANGE, tc=ORANGE)
    arrow(ax, (79, 48), (79, 44))

    box(ax, 28, 26, 30, 18, "Xoá khỏi hàng đợi", ["ZREM + DEL"], fc=RED_L, ec=RED, tc=RED)
    arrow(ax, (63, 35), (58, 35))
    arrow(ax, (28, 35), (23, 35), lw=1.1)
    box(ax, 2, 26, 21, 18, "Bỏ khoá", ["DEL lock"], fc=RED_L, ec=RED, tc=RED)

    box(ax, 2, 1, 90, 19, "Nhánh lỗi",
        ["payload thiếu userId → xoá ngay, không thử lại",
         "quá 3 lần → chuyển sang reminders:dead"],
        fc="#FFFFFF", ec=GREY, tc=RED, ts=10, ls=9)
    save(fig, "hinh_05_luong_nhac_nho.png")


if __name__ == "__main__":
    hinh_kien_truc()
    hinh_luong_tao_su_kien()
    hinh_cassandra_partition()
    hinh_neo4j_graph()
    hinh_luong_nhac_nho()
