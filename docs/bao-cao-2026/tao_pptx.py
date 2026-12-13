#!/usr/bin/env python3
"""Tạo slide thuyết trình trên mẫu slide chính thức của HUIT (16:9)."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TEMPLATE = os.path.join(HERE, "template_huit_16x9.pptx")
OUT = os.path.join(ROOT, "Thuyet_Minh_Do_An_NoSQL_LeQuangDuy.pptx")

# Màu và font lấy từ bộ nhận diện HUIT / theme của mẫu
BLUE = RGBColor(0x04, 0x4F, 0x9E)
MID = RGBColor(0x20, 0x72, 0xB7)
RED = RGBColor(0xE8, 0x1F, 0x26)
YELLOW = RGBColor(0xFE, 0xC0, 0x1D)
DARK = RGBColor(0x1A, 0x1A, 0x1A)
GREY = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0xEA, 0xF2, 0xFB)
PALE_RED = RGBColor(0xFD, 0xEE, 0xEE)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BODY_FONT = "Calibri"
TITLE_FONT = "Calibri Light"

prs = Presentation(TEMPLATE)
# bỏ toàn bộ slide mẫu, giữ master, layout, theme
sld_ids = prs.slides._sldIdLst
for sid in list(sld_ids):
    prs.part.drop_rel(sid.rId)
    sld_ids.remove(sid)

L_TITLE_ONLY = 5
L_TITLE = 0


def tx(slide, text, l, t, w, h, size=16, bold=False, color=DARK,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False,
       font=BODY_FONT, spacing=1.0):
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(3)
        r = p.add_run()
        r.text = line
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
    return box


def shape(slide, kind, l, t, w, h, fill, line=None, line_w=1.0, radius=None):
    s = slide.shapes.add_shape(kind, Inches(l), Inches(t), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    return s


def base(title, num):
    s = prs.slides.add_slide(prs.slide_layouts[L_TITLE_ONLY])
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    tx(s, title.upper(), 0.9, 0.95, 11.3, 0.85, size=27, bold=True,
       color=BLUE, font=TITLE_FONT)
    shape(s, MSO_SHAPE.RECTANGLE, 0.9, 1.72, 0.9, 0.055, RED)
    tx(s, str(num), 11.9, 7.02, 0.6, 0.28, size=10, color=GREY,
       align=PP_ALIGN.RIGHT)
    return s


def card(s, l, t, w, h, head, role, body, fill=LIGHT, head_color=BLUE):
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h, fill, MID, 1.25, 0.045)
    tx(s, head, l + 0.28, t + 0.2, w - 0.56, 0.42, size=20, bold=True,
       color=head_color)
    tx(s, role, l + 0.28, t + 0.66, w - 0.56, 0.3, size=12, bold=True,
       color=RED, italic=True)
    tx(s, body, l + 0.28, t + 1.02, w - 0.56, h - 1.15, size=15, spacing=1.2)


def figure(s, path, l, t, w, h):
    full = os.path.join(HERE, path)
    im = Image.open(full)
    ratio = im.size[0] / im.size[1]
    if w / h > ratio:
        hh, ww = h, h * ratio
    else:
        ww, hh = w, w / ratio
    s.shapes.add_picture(full, Inches(l + (w - ww) / 2), Inches(t + (h - hh) / 2),
                         width=Inches(ww))


# 1. Bìa (layout Title Slide có ảnh trường và dải xanh)
s = prs.slides.add_slide(prs.slide_layouts[L_TITLE])
tx(s, "KHOA CÔNG NGHỆ THÔNG TIN", 0.5, 1.05, 12.33, 0.35, size=14, bold=True,
   color=BLUE, align=PP_ALIGN.CENTER)
tx(s, "BÁO CÁO ĐỒ ÁN MÔN HỌC", 0.5, 1.45, 12.33, 0.35, size=13, bold=True,
   color=GREY, align=PP_ALIGN.CENTER)
tx(s, "HỆ THỐNG QUẢN LÝ LỊCH TRÌNH CÁ NHÂN\nVÀ NHẮC NHỞ VỚI BỐN HỆ QUẢN TRỊ NoSQL",
   0.7, 1.95, 11.93, 1.5, size=30, bold=True, color=BLUE,
   font=TITLE_FONT, align=PP_ALIGN.CENTER)
shape(s, MSO_SHAPE.RECTANGLE, 5.92, 3.55, 1.5, 0.05, RED)
tx(s, "GVHD: Ngô Minh Anh Thư", 0.5, 3.95, 12.33, 0.35, size=15,
   align=PP_ALIGN.CENTER)
tx(s, "SVTH: Lê Quang Duy – 2001230123  ·  Đặng Nguyễn Minh Đăng – 2001230175",
   0.5, 4.32, 12.33, 0.35, size=15, align=PP_ALIGN.CENTER)
tx(s, "Lớp 14DHTH06 – Khóa 2023–2027  ·  TP. HCM, tháng 12/2026",
   0.5, 4.7, 12.33, 0.35, size=13, color=GREY, align=PP_ALIGN.CENTER)

# 2. Bài toán
s = base("Bài toán và mục tiêu", 2)
tx(s, "Bốn nhu cầu dữ liệu khác nhau trong cùng một ứng dụng", 0.9, 1.95, 11.3, 0.35,
   size=15, italic=True, color=GREY)
items = [
    ("Lịch và ghi chú", "Nhiều trường tuỳ chọn, sửa liên tục", "MongoDB"),
    ("Đọc nhanh, nhắc đúng giờ", "Phiên, bộ nhớ đệm, hàng đợi", "Redis"),
    ("Nhật ký hoạt động", "Ghi nhiều, đọc theo người dùng và tháng", "Cassandra"),
    ("Gợi ý theo sở thích", "Quan hệ nhiều bước giữa người, nhãn, việc", "Neo4j"),
]
for i, (h1, h2, db) in enumerate(items):
    top = 2.45 + i * 1.02
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.9, top, 8.15, 0.85, LIGHT, None, 0, 0.09)
    tx(s, h1, 1.15, top + 0.1, 3.9, 0.3, size=15, bold=True)
    tx(s, h2, 1.15, top + 0.45, 4.9, 0.3, size=12, color=GREY)
    tx(s, db, 6.5, top + 0.23, 2.3, 0.4, size=16, bold=True, color=RED,
       align=PP_ALIGN.RIGHT)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 9.45, 2.45, 2.95, 3.45, WHITE, MID, 1.4, 0.06)
tx(s, "MỤC TIÊU", 9.7, 2.62, 2.5, 0.35, size=14, bold=True, color=BLUE)
tx(s, "Quản lý lịch, ghi chú\nNhắc nhở tự động\nGợi ý việc bằng AI\nBốn CSDL, một API\n33 kịch bản kiểm thử",
   9.7, 3.05, 2.5, 2.8, size=14, spacing=1.55)
tx(s, "Một cơ sở dữ liệu quan hệ duy nhất sẽ phải chịu thiệt ở một trong bốn nhu cầu trên.",
   0.9, 6.45, 11.3, 0.35, size=12, italic=True, color=GREY)

# 3. Kiến trúc
s = base("Kiến trúc tổng thể", 3)
figure(s, "hinh/hinh_01_kien_truc.png", 0.9, 1.95, 11.3, 4.85)

# 4. MongoDB + Redis
s = base("MongoDB và Redis: dữ liệu chính và tốc độ", 4)
card(s, 0.9, 1.95, 5.65, 4.35, "MongoDB", "Cơ sở dữ liệu tài liệu",
     "Lưu: người dùng, sự kiện, ghi chú.\n"
     "Sự kiện có nhãn, nhắc trước, lặp lại.\n\n"
     "Vì sao:\n"
     "•  Nhiều trường tuỳ chọn, không cần migration\n"
     "•  Truy vấn theo tháng: userId + startAt\n"
     "•  Đọc đúng dữ liệu vừa ghi")
card(s, 6.75, 1.95, 5.45, 4.35, "Redis", "Khoá – giá trị trong bộ nhớ",
     "Lưu: phiên đăng nhập, cache 120 giây,\nđiểm năng suất, hàng đợi nhắc.\n\n"
     "Vì sao:\n"
     "•  Đọc danh sách sự kiện rất nhanh\n"
     "•  TTL tự xoá dữ liệu cũ\n"
     "•  SET NX EX làm khoá cho cron\n"
     "•  ZINCRBY cộng điểm an toàn",
     fill=PALE_RED, head_color=RED)
tx(s, "Ghi vào MongoDB thì xoá cache:events:{userId} của đúng người dùng.",
   0.9, 6.45, 11.3, 0.35, size=12, italic=True, color=GREY)

# 5. Cassandra + Neo4j
s = base("Cassandra và Neo4j: nhật ký và quan hệ", 5)
card(s, 0.9, 1.95, 5.65, 4.35, "Cassandra", "Cơ sở dữ liệu họ cột",
     "Lưu: nhật ký hoạt động, thống kê ngày.\n\n"
     "Khoá phân vùng activity_logs:\n(user_id, year_month)\nKhoá sắp xếp: event_time DESC\n\n"
     "Vì sao:\n"
     "•  Ghi nối tiếp với khối lượng lớn\n"
     "•  Truy vấn luôn đi đúng một phân vùng\n"
     "•  Ghi best-effort, không chặn MongoDB")
card(s, 6.75, 1.95, 5.45, 4.35, "Neo4j", "Cơ sở dữ liệu đồ thị",
     "Lưu: User – Tag – Event.\n\n"
     "Cạnh: CREATED, TAGGED_WITH,\nINTERESTED_IN, FOLLOWS.\n\n"
     "Vì sao:\n"
     "•  Gợi ý nhãn bằng cách đi hai bước\n"
     "•  Tìm người dùng có nhãn chung\n"
     "•  Không cần nối bảng",
     fill=PALE_RED, head_color=RED)
tx(s, "Mỗi loại dữ liệu chỉ có một nguồn sự thật; các hệ còn lại là bản sao hoặc chỉ mục.",
   0.9, 6.45, 11.3, 0.35, size=12, italic=True, color=GREY)

# 6. AI
s = base("Gợi ý công việc bằng AI", 6)
figure(s, "hinh/hinh_06_luong_goi_y_ai.png", 0.75, 1.95, 6.85, 4.35)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 7.8, 1.95, 4.35, 4.55, LIGHT, MID, 1.25, 0.05)
tx(s, "Cách hoạt động", 8.05, 2.12, 3.9, 0.35, size=16, bold=True, color=BLUE)
tx(s, "1. Gom ngữ cảnh: việc chưa xong và ghi chú\n    gần đây từ MongoDB\n"
      "2. Gửi lời nhắc tới mô hình\n"
      "3. Kiểm tra từng mục trả về\n"
      "4. Người dùng thêm vào lịch",
   8.05, 2.6, 3.9, 2.1, size=13, spacing=1.2)
shape(s, MSO_SHAPE.RECTANGLE, 8.05, 4.78, 0.6, 0.045, YELLOW)
tx(s, "2,1 – 2,6 giây\n3 gợi ý mỗi lần", 8.05, 5.0, 3.9, 0.8,
   size=18, bold=True, color=RED)
tx(s, "Mục có thời gian trong quá khứ hoặc sai định dạng bị loại trước khi trả về.",
   0.9, 6.5, 6.6, 0.6, size=11, italic=True, color=GREY)

# 7. Kết quả
s = base("Kết quả và hướng phát triển", 7)
stats = [("31/33", "kịch bản API đạt (19/19 lõi)"), ("< 50 ms", "đọc danh sách từ cache"),
         ("4", "cơ sở dữ liệu chạy cùng"), ("1 lần", "cộng điểm cho mỗi việc")]
for i, (big, small) in enumerate(stats):
    left = 0.9 + i * 2.92
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, left, 2.0, 2.75, 1.5, LIGHT, None, 0, 0.08)
    tx(s, big, left + 0.08, 2.12, 2.6, 0.7, size=28, bold=True, color=BLUE,
       align=PP_ALIGN.CENTER)
    tx(s, small, left + 0.08, 2.82, 2.6, 0.5, size=11.5, color=GREY,
       align=PP_ALIGN.CENTER)
tx(s, "Đã làm được", 0.9, 3.85, 6, 0.35, size=16, bold=True, color=BLUE)
tx(s, "•  Đăng nhập, sự kiện, lặp lại, ghi chú, nhắc nhở, AI\n"
      "•  Cache, khoá phân tán và đồng bộ Neo4j chạy đúng\n"
      "•  Bộ kiểm thử 33 kịch bản, tự khôi phục dữ liệu",
   1.1, 4.25, 5.4, 1.6, size=13, spacing=1.25)
tx(s, "Hạn chế và hướng phát triển", 6.9, 3.85, 5.3, 0.35, size=16, bold=True,
   color=RED)
tx(s, "•  Chưa gửi email hay thông báo đẩy thật\n"
      "•  Chưa có công cụ dựng lại đồ thị từ dữ liệu cũ\n"
      "•  Đồng bộ nhiều thiết bị theo thời gian thực",
   7.1, 4.25, 5.1, 1.6, size=13, spacing=1.25)
shape(s, MSO_SHAPE.RECTANGLE, 0.9, 6.15, 11.3, 0.02, RGBColor(0xD9, 0xD9, 0xD9))
tx(s, "Bốn cơ sở dữ liệu, bốn vai trò rõ ràng, một API thống nhất.",
   0.9, 6.32, 11.3, 0.4, size=16, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

# 8. Cảm ơn
s = prs.slides.add_slide(prs.slide_layouts[L_TITLE_ONLY])
for ph in list(s.placeholders):
    ph._element.getparent().remove(ph._element)
tx(s, "CẢM ƠN THẦY CÔ VÀ CÁC BẠN", 0.5, 2.55, 12.33, 0.8,
   size=32, bold=True, color=BLUE, font=TITLE_FONT, align=PP_ALIGN.CENTER)
tx(s, "Nhóm sẵn sàng trả lời câu hỏi", 0.5, 3.35, 12.33, 0.45,
   size=18, color=GREY, align=PP_ALIGN.CENTER)
shape(s, MSO_SHAPE.RECTANGLE, 5.92, 4.1, 1.5, 0.05, RED)
tx(s, "Lê Quang Duy · Đặng Nguyễn Minh Đăng", 0.5, 4.4, 12.33, 0.4,
   size=15, align=PP_ALIGN.CENTER)
tx(s, "Lớp 14DHTH06", 0.5, 4.8, 12.33, 0.4, size=13, color=GREY,
   align=PP_ALIGN.CENTER)

prs.save(OUT)
print("đã lưu", OUT, "-", len(prs.slides._sldIdLst), "slide")
