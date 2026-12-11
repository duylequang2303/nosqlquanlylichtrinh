# -*- coding: utf-8 -*-
"""Sinh báo cáo đồ án môn Dữ liệu NoSQL (định dạng .docx theo thể thức HUIT).

Chạy: python3 tools/tao_bao_cao_word.py
Kết quả: Bao_Cao_Do_An_NoSQL_LeQuangDuy.docx ở thư mục gốc repo.
"""
import json
import os

from noi_dung_bao_cao import write_chuong

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HINH = os.path.join(BASE, "docs", "hinh")
ANH = os.path.join(BASE, "docs", "anh")
OUT = os.path.join(BASE, "Bao_Cao_Do_An_NoSQL_LeQuangDuy.docx")
MUC_LUC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "muc_luc.json")
TRANG_HB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trang_hinh_bang.json")

BLACK = RGBColor(0x00, 0x00, 0x00)  # one text colour for the whole report
GREY = BLACK
DB_FILL = ""  # no fill colour for tables
CODE_FILL = ""  # no fill for code blocks

# ---------------------------------------------------------------------------
# Danh mục hình / bảng (một nguồn duy nhất, dùng cho cả chương và mục lục hình)
# ---------------------------------------------------------------------------
FIG = {
    "3.1": ("hinh_01_kien_truc.png", "Kiến trúc tổng thể của hệ thống với bốn hệ quản trị CSDL NoSQL"),
    "3.2": ("hinh_03_cassandra_partition.png", "Thiết kế khoá của bảng activity_logs theo người dùng và tháng"),
    "3.3": ("hinh_04_neo4j_graph.png", "Mô hình đồ thị Neo4j: nút, quan hệ và hướng truy vấn"),
    "3.4": ("hinh_02_luong_tao_su_kien.png", "Luồng xử lý khi tạo một sự kiện đi qua bốn CSDL"),
    "3.5": ("hinh_05_luong_nhac_nho.png", "Luồng xử lý nhắc nhở của cron job mỗi phút"),
    "4.1": ("ui_01_dang_nhap.png", "Giao diện đăng nhập của ứng dụng"),
    "4.2": ("ui_02_lich_trinh.png", "Trang Lịch trình với nhãn nguồn dữ liệu redis-cache"),
    "4.3": ("ui_03_ghi_chu.png", "Trang Ghi chú (dữ liệu trong MongoDB)"),
    "4.4": ("ui_04_lich_su.png", "Trang Lịch sử hoạt động đọc từ Cassandra"),
    "4.5": ("ui_05_xep_hang.png", "Trang Bảng xếp hạng đọc từ Redis sorted set"),
    "4.6": ("ui_06_neo4j_browser.png", "Đồ thị dữ liệu thực tế hiển thị trên Neo4j Browser"),
    "5.1": ("hinh-5-1.png", "Danh sách 3 sự kiện của người dùng an trong collection events (mongo-express, database schedule_reminder)"),
    "5.2": ("hinh-5-2.png", "Đếm sự kiện theo trạng thái: 8 sự kiện ở trạng thái pending (mongo-express, aggregation trên collection events)"),
    "5.3": ("hinh-5-3.png", "Tìm full-text NoSQL: 2 sự kiện có điểm textScore 0.625 và 0.6 (mongo-express, collection events)"),
    "5.4": ("hinh-5-6.png", "Bảng xếp hạng leaderboard:productivity trên RedisInsight: điểm 140, 120, 95 (CB-05)"),
    "5.5": ("hinh-5-7.png", "Năm hoạt động mới nhất của an trong bảng activity_logs (Kassandra, keyspace schedule_reminder) (CB-06)"),
    "5.6": ("hinh-5-9.png", "Đồ thị quan hệ của người dùng an với các Event đã tạo và Tag liên quan (Neo4j Browser, chế độ Graph) (CB-08)"),
    "5.7": ("hinh-5-4.png", "Danh sách 7 index của collection events, gồm userId_1_startAt_1 và title_text_description_text (mongo-express) (NC-04)"),
    "5.8": ("hinh-5-5.png", "Kiểm tra TTL của một khoá session:* trong RedisInsight: (integer) 57475 giây còn lại (NC-05)"),
    "5.9": ("hinh-5-8.png", "TTL mặc định của các bảng trong keyspace schedule_reminder: 7776000 giây (Kassandra, system_schema.tables) (NC-08)"),
    "5.10": ("hinh-5-10.png", "Gợi ý sự kiện bậc hai cho an: 3 sự kiện cùng tag hoc-tap, điểm 1 (Neo4j Browser, dạng Table) (NC-09)"),
    "6.1": ("hinh-6-1.png", "Màn hình đăng nhập gồm tên đăng nhập, mật khẩu, nút Đăng nhập, nút Đăng ký và dòng tài khoản dùng thử an / password123"),
    "6.2": ("hinh-6-2.png", "Collection events trên mongo-express (database schedule_reminder): 8 document với tiêu đề, thời gian bắt đầu, trạng thái và mức ưu tiên. Code chưa có màn hình lịch tháng/tuần"),
    "6.3": ("hinh-6-3.png", "Tab Lịch trình: form Thêm sự kiện mới và danh sách 3 sự kiện của an, có nhãn nguồn redis-cache, nút Hoàn thành và nút Xoá"),
    "6.4": ("hinh-6-4.png", "Tab Ghi chú: form Ghi chú / nhật ký và ghi chú Ý tưởng đồ án có nhãn Ghim và tag #hoc-tap"),
    "6.5": ("hinh-6-5.png", "Tab Gợi ý: ô thêm sở thích, bảng gợi ý sự kiện theo sở thích và bảng người dùng có cùng mối quan tâm"),
    "6.6": ("hinh-6-6.png", "Tab Lịch sử: bảng lịch sử hoạt động gồm 15 mục mới nhất và bảng thống kê hoạt động theo ngày, nguồn Cassandra. Code chưa có màn hình thống kê sự kiện riêng"),
}

TBL = {
    "1.1": "Bốn hệ quản trị CSDL và vai trò trong hệ thống",
    "2.1": "So sánh mô hình cơ sở dữ liệu quan hệ và NoSQL",
    "2.2": "Bốn mô hình dữ liệu NoSQL và hệ quản trị đại diện",
    "2.3": "Đặc điểm của bốn hệ quản trị CSDL được lựa chọn",
    "3.1": "Yêu cầu chức năng của hệ thống",
    "3.2": "Yêu cầu phi chức năng của hệ thống",
    "3.3": "Actor và các use case chính",
    "3.4": "Cấu trúc collection users trong MongoDB",
    "3.5": "Cấu trúc collection events trong MongoDB",
    "3.6": "Cấu trúc collection notes trong MongoDB",
    "3.7": "Các index của MongoDB và lý do thiết kế",
    "3.8": "Nhóm khoá Redis: kiểu dữ liệu, thời gian sống và vai trò",
    "3.9": "Các bảng Cassandra: khoá chính và mục đích",
    "3.10": "Nút và quan hệ trong mô hình đồ thị Neo4j",
    "3.11": "Ánh xạ chức năng sang hệ quản trị CSDL",
    "3.12": "Danh sách API chính của hệ thống",
    "4.1": "Docker image và cổng của bốn hệ quản trị CSDL",
    "4.2": "Cấu trúc thư mục mã nguồn",
    "5.1": "Môi trường kiểm thử",
    "5.2": "Kết quả 19 kịch bản kiểm thử API",
    "5.3": "Kết quả kiểm thử cơ chế cache của Redis",
    "5.4": "Các lỗi phát hiện trong quá trình kiểm thử",
    "5.5": "Đánh giá ưu điểm và hạn chế của hệ thống",
    "6.1": "Lộ trình cải tiến đề xuất trong hai tuần",
    "A.1": "Các biến môi trường của backend",
    "B.1": "Danh mục API đầy đủ",
}


# ---------------------------------------------------------------------------
# Hàm tiện ích
# ---------------------------------------------------------------------------
def set_cell_bg(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def shade_paragraph(p, fill):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    trPr.append(cant)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    f2 = OxmlElement("w:fldChar")
    f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = placeholder
    f3 = OxmlElement("w:fldChar")
    f3.set(qn("w:fldCharType"), "end")
    run._r.append(f1)
    run._r.append(it)
    run._r.append(f2)
    run._r.append(t)
    run._r.append(f3)


def add_seq_field(paragraph, seq_name, cache_text, reset_to=None):
    """Chèn mã trường SEQ cho chú thích Hình/Bảng. reset_to dùng ở hình/bảng đầu mỗi chương."""
    instr = " SEQ " + seq_name + (" \\r " + str(reset_to) if reset_to else "") + " \\* ARABIC "
    r1 = paragraph.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    r1._r.append(f1); r1._r.append(it); r1._r.append(f2)
    r2 = paragraph.add_run(cache_text)
    r3 = paragraph.add_run()
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    r3._r.append(f3)
    return r2


def update_fields_on_open(doc):
    settings = doc.settings.element
    el = OxmlElement("w:updateFields")
    el.set(qn("w:val"), "true")
    settings.append(el)


# ---------------------------------------------------------------------------
# Lớp dựng tài liệu
# ---------------------------------------------------------------------------
class BaoCao:
    def __init__(self):
        self.doc = Document()
        self._setup_styles()
        self._setup_section(self.doc.sections[0])

    # -- thiết lập chung ---------------------------------------------------
    def _setup_styles(self):
        d = self.doc
        normal = d.styles["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(13)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        pf = normal.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(6)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        cap = d.styles["Caption"]
        cap.font.name = "Times New Roman"
        cap.font.size = Pt(12)
        cap.font.bold = False
        cap.font.italic = False
        cap.font.color.rgb = BLACK
        cap.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        cap.paragraph_format.line_spacing = 1.15
        cap.paragraph_format.space_after = Pt(10)
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

        for name, size in (("Heading 1", 14), ("Heading 2", 13), ("Heading 3", 13)):
            st = d.styles[name]
            st.font.name = "Times New Roman"
            st.font.size = Pt(size)
            st.font.bold = False
            st.font.italic = False
            st.font.color.rgb = BLACK
            st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
            st.paragraph_format.space_before = Pt(10)
            st.paragraph_format.space_after = Pt(4)
            st.paragraph_format.line_spacing = 1.15
            st.paragraph_format.keep_with_next = True

    def _setup_section(self, s):
        s.page_width = Cm(21.0)
        s.page_height = Cm(29.7)
        s.top_margin = Cm(2.5)
        s.bottom_margin = Cm(2.5)
        s.left_margin = Cm(3.0)
        s.right_margin = Cm(2.0)

    def new_section(self):
        s = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._setup_section(s)
        return s

    def footer_page_number(self, section, fmt="lowerRoman", start=1):
        section.footer.is_linked_to_previous = False
        p = section.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        add_field(p, "PAGE", "1")
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)
        sectPr = section._sectPr
        pg = OxmlElement("w:pgNumType")
        pg.set(qn("w:fmt"), fmt)
        pg.set(qn("w:start"), str(start))
        sectPr.append(pg)

    # -- khối văn bản ------------------------------------------------------
    def para(self, text="", bold=False, italic=False, size=None, align=None,
             indent=True, space_after=6, color=None, space_before=0):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Cm(1) if indent else Cm(0)
        pf.space_after = Pt(space_after)
        pf.space_before = Pt(space_before)
        pf.line_spacing = 1.5
        if align is not None:
            p.alignment = align
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if text:
            r = p.add_run(text)
            r.bold = False
            r.italic = italic
            if size:
                r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color
        return p

    def rich(self, parts, indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6):
        """parts: list of (text, bold, italic)."""
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(1) if indent else Cm(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.5
        p.alignment = align
        for text, b, i in parts:
            r = p.add_run(text)
            r.bold = False
            r.italic = i
        return p

    def bullets(self, items, numbered=False):
        for it in items:
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(1.0)
            pf.first_line_indent = Cm(-0.5)
            pf.space_after = Pt(3)
            pf.line_spacing = 1.35
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            r = p.add_run(("\u2022  " if not numbered else "") + it)

    def chapter(self, title, page_break=True):
        if page_break:
            self.doc.add_page_break()
        h = self.doc.add_heading(title, level=1)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h.paragraph_format.space_before = Pt(0)
        h.paragraph_format.space_after = Pt(12)
        return h

    def h2(self, text):
        h = self.doc.add_heading(text, level=2)
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT
        return h

    def h3(self, text):
        h = self.doc.add_heading(text, level=3)
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT
        return h

    def code(self, text, size=9.5):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.8)
        pf.right_indent = Cm(0.3)
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(4)
        pf.space_after = Pt(8)
        pf.line_spacing = 1.0
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        lines = text.split("\n")
        for i, ln in enumerate(lines):
            r = p.add_run(ln)
            r.font.name = "Consolas"
            r.font.size = Pt(size)
            r.font.color.rgb = BLACK
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
            if i < len(lines) - 1:
                r.add_break(WD_BREAK.LINE)
        return p

    def caption(self, key, cap_text, label="Hình", seq="Figure"):
        p = self.doc.add_paragraph(style="Caption")
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(2)
        pf.space_after = Pt(10)
        pf.line_spacing = 1.15
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        parts = key.rsplit(".", 1)
        chap, num = parts[0], parts[1]
        r0 = p.add_run(label + " " + chap + ".")
        r0.bold = False; r0.font.size = Pt(12); r0.font.color.rgb = BLACK
        r1 = add_seq_field(p, seq, num, reset_to=int(num) if num == "1" else None)
        r1.bold = False; r1.font.size = Pt(12); r1.font.color.rgb = BLACK
        r2 = p.add_run(". " + cap_text)
        r2.bold = False; r2.font.size = Pt(12); r2.font.color.rgb = BLACK
        return p

    def figure(self, key, width_cm=15.5):
        fname, cap = FIG[key]
        path = os.path.join(ANH, fname) if fname.startswith("hinh-") else os.path.join(HINH, fname)
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        if os.path.exists(path):
            p.add_run().add_picture(path, width=Cm(width_cm))
        else:
            r = p.add_run("[Không tìm thấy ảnh: " + fname + "]")
            r.font.color.rgb = BLACK
        self.caption(key, cap, label="Hình", seq="Figure")

    def table(self, key, headers, rows, widths=None, font=10.5, note=None):
        if key:
            cap = TBL[key]
            p = self.doc.add_paragraph(style="Caption")
            pf = p.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.space_before = Pt(8)
            pf.space_after = Pt(3)
            pf.line_spacing = 1.15
            pf.keep_with_next = True
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _parts = key.rsplit(".", 1)
            _chap, _num = _parts[0], _parts[1]
            r0 = p.add_run("Bảng " + _chap + ".")
            r0.bold = False; r0.font.size = Pt(12); r0.font.color.rgb = BLACK
            r1 = add_seq_field(p, "Table", _num, reset_to=int(_num) if _num == "1" else None)
            r1.bold = False; r1.font.size = Pt(12); r1.font.color.rgb = BLACK
            r2 = p.add_run(". " + cap)
            r2.bold = False; r2.font.size = Pt(12); r2.font.color.rgb = BLACK
            _tc = p.add_run()
            _c1 = OxmlElement("w:fldChar"); _c1.set(qn("w:fldCharType"), "begin")
            _itc = OxmlElement("w:instrText"); _itc.set(qn("xml:space"), "preserve")
            _itc.text = ' TC "Bảng ' + key + '. ' + cap.replace('"', "'") + '" \\f T \\l "2" \\w '
            _c2 = OxmlElement("w:fldChar"); _c2.set(qn("w:fldCharType"), "separate")
            _c3 = OxmlElement("w:fldChar"); _c3.set(qn("w:fldCharType"), "end")
            _tc._r.append(_c1); _tc._r.append(_itc); _tc._r.append(_c2); _tc._r.append(_c3)

        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = t.rows[0]
        repeat_header(hdr)
        no_split(hdr)
        for i, htxt in enumerate(headers):
            c = hdr.cells[i]
            c.text = ""
            par = c.paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            par.paragraph_format.space_after = Pt(2)
            par.paragraph_format.line_spacing = 1.1
            run = par.add_run(htxt)
            run.bold = False
            run.font.size = Pt(font)
            run.font.color.rgb = BLACK

        for idx, row in enumerate(rows):
            cells = t.add_row().cells
            no_split(t.rows[-1])
            for i, val in enumerate(row):
                c = cells[i]
                c.text = ""
                par = c.paragraphs[0]
                par.paragraph_format.space_after = Pt(2)
                par.paragraph_format.line_spacing = 1.1
                par.alignment = WD_ALIGN_PARAGRAPH.LEFT
                txt = "" if val is None else str(val)
                mono = txt.startswith("`") and txt.endswith("`")
                if mono:
                    txt = txt[1:-1]
                run = par.add_run(txt)
                run.font.size = Pt(font)
                if mono:
                    run.font.name = "Consolas"
                    run.font.size = Pt(font - 1)

        if widths:
            t.autofit = False
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)

        if note:
            pn = self.doc.add_paragraph()
            pn.paragraph_format.first_line_indent = Cm(0)
            pn.paragraph_format.space_before = Pt(2)
            pn.paragraph_format.space_after = Pt(10)
            pn.alignment = WD_ALIGN_PARAGRAPH.LEFT
            rn = pn.add_run(note)
            rn.italic = True
            rn.font.size = Pt(10.5)
            rn.font.color.rgb = GREY
        else:
            self.doc.add_paragraph().paragraph_format.space_after = Pt(4)

    def save(self, path):
        self.doc.save(path)


# ---------------------------------------------------------------------------
# TRANG BÌA
# ---------------------------------------------------------------------------
def bia(bc, co_logo=True):
    d = bc.doc
    if co_logo:
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        logo = os.path.join(HINH, "logo_huit.png")
        if os.path.exists(logo):
            p.add_run().add_picture(logo, width=Cm(3.6))

    def line(text, size, bold=False, space_after=2, italic=False, caps=False):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_after = Pt(space_after)
        pf.space_before = Pt(0)
        pf.line_spacing = 1.15
        r = p.add_run(text.upper() if caps else text)
        r.bold = False
        r.italic = italic
        r.font.size = Pt(size)
        return p

    line("BỘ CÔNG THƯƠNG", 14)
    line("TRƯỜNG ĐẠI HỌC CÔNG THƯƠNG", 14)
    line("THÀNH PHỐ HỒ CHÍ MINH", 14)
    line("KHOA CÔNG NGHỆ THÔNG TIN", 14, space_after=18)

    line("BÁO CÁO ĐỒ ÁN MÔN HỌC", 16, space_after=4)
    line("DỮ LIỆU NoSQL", 18, space_after=18)

    line("ĐỀ TÀI:", 14, space_after=4)
    line("XÂY DỰNG ỨNG DỤNG QUẢN LÝ LỊCH TRÌNH CÁ NHÂN", 14, space_after=2)
    line("VÀ NHẮC NHỞ VỚI BỐN HỆ QUẢN TRỊ CƠ SỞ DỮ LIỆU NoSQL", 14, space_after=24)

    # Khối thông tin sinh viên / giảng viên (canh phải)
    def info(label, value):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.left_indent = Cm(3.2)
        pf.first_line_indent = Cm(0)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.2
        r1 = p.add_run(label)
        r1.bold = False
        r1.font.size = Pt(13)
        r2 = p.add_run(value)
        r2.bold = False
        r2.font.size = Pt(13)

    info("Giảng viên hướng dẫn:  ", "ThS. ………………")
    info("Sinh viên thực hiện:  ", "LÊ QUANG DUY — 2001230123")
    info("", "ĐẶNG NGUYỄN MINH ĐĂNG — 2001230175")
    info("Lớp:  ", "…………………………")
    info("Khóa:  ", "2023 – 2027")

    for _ in range(4):
        p = d.add_paragraph()
        p.paragraph_format.space_after = Pt(0)

    line("Thành phố Hồ Chí Minh, tháng 12 năm 2026", 14, bold=False, italic=True)


# ---------------------------------------------------------------------------
# PHẦN ĐẦU
# ---------------------------------------------------------------------------
def moc_luc_tu_dong(d):
    """Chèn field TOC có sẵn kết quả cache để mục lục hiển thị đúng ngay khi mở.

    Số trang lấy từ tools/muc_luc.json (do tools/cap_nhat_muc_luc.py sinh ra từ PDF).
    Field vẫn là field thật nên bấm F9 trong Word sẽ cập nhật lại.
    """
    entries = None
    if os.path.exists(MUC_LUC):
        with open(MUC_LUC, encoding="utf-8") as f:
            entries = json.load(f).get("entries")

    if not entries:
        p = d.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        add_field(p, 'TOC \\o "1-3" \\h \\z \\u',
                  "Mục lục tự động: bấm chuột phải vào đây và chọn Update Field (hoặc F9).")
        for r in p.runs:
            r.font.size = Pt(13)
        return

    instr = 'TOC \\o "1-3" \\h \\z \\u'
    n = len(entries)
    for i, e in enumerate(entries):
        p = d.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.left_indent = Cm({1: 0.0, 2: 0.7, 3: 1.4}.get(e["level"], 0.0))
        pf.space_after = Pt(2)
        pf.line_spacing = 1.15
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.tab_stops.add_tab_stop(Cm(15.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if i == 0:
            run = p.add_run()
            f1 = OxmlElement("w:fldChar")
            f1.set(qn("w:fldCharType"), "begin")
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = instr
            f2 = OxmlElement("w:fldChar")
            f2.set(qn("w:fldCharType"), "separate")
            run._r.append(f1)
            run._r.append(it)
            run._r.append(f2)
        r1 = p.add_run(e["text"])
        r1.bold = False
        r1.font.size = Pt(12.5)
        r2 = p.add_run("\t" + str(e["page"]))
        r2.bold = False
        r2.font.size = Pt(12.5)
        if i == n - 1:
            fe = OxmlElement("w:fldChar")
            fe.set(qn("w:fldCharType"), "end")
            p.add_run()._r.append(fe)


def danh_muc_tu_dong(d, kind, items):
    try:
        _hb = json.load(open(TRANG_HB, encoding="utf-8"))
    except Exception:
        _hb = {}
    instr = 'TOF \\c "Figure" \\h \\z' if kind == "H" else 'TC \\l "2" \\f T \\w'
    n = len(items)
    for i, (so, nd, _unused) in enumerate(items):
        pg = _hb.get(kind + so, "")
        p = d.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_after = Pt(2)
        pf.line_spacing = 1.15
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.tab_stops.add_tab_stop(Cm(15.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if i == 0:
            run = p.add_run()
            f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
            f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
            run._r.append(f1); run._r.append(it); run._r.append(f2)
        label = ("Hình " if kind == "H" else "Bảng ") + so
        r1 = p.add_run(label + ". " + nd)
        r1.bold = False; r1.font.size = Pt(12.5); r1.font.color.rgb = BLACK
        r2 = p.add_run("\t" + str(pg))
        r2.bold = False; r2.font.size = Pt(12.5); r2.font.color.rgb = BLACK
        if i == n - 1:
            fe = OxmlElement("w:fldChar"); fe.set(qn("w:fldCharType"), "end")
            p.add_run()._r.append(fe)


def trang_phan_cong(bc):
    d = bc.doc
    d.add_page_break()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    p.style = d.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("BẢNG PHÂN CÔNG CÔNG VIỆC")
    r.bold = False
    r.font.size = Pt(14)
    r.font.color.rgb = BLACK

    viec_duy = ("Chương 1: Lý do chọn đề tài, mục tiêu, phạm vi (mục 1.1 đến 1.3)\n"
                "Chương 2: Khái niệm NoSQL, định lý CAP, bốn mô hình dữ liệu (mục 2.1 đến 2.3)\n"
                "Chương 3: Thiết kế dữ liệu trên MongoDB và Redis (mục 3.5, 3.6)\n"
                "Chương 4: Backend MongoDB, Redis; màn hình Lịch trình và Ghi chú\n"
                "Chương 5: Kịch bản kiểm thử API, kiểm thử cache (mục 5.1 đến 5.4)\n"
                "Chương 5: Chụp ảnh truy vấn Hình 5.1 đến 5.10\n"
                "Chương 6: Kết quả đạt được, hạn chế (mục 6.1, 6.2)\n"
                "Chương 6: Chụp ảnh giao diện Hình 6.1 đến 6.6\n"
                "Tổng hợp, định dạng file Word, cập nhật mục lục")
    viec_dang = ("Chương 1: Đối tượng sử dụng, phương pháp, bố cục báo cáo (mục 1.4 đến 1.6)\n"
                 "Chương 2: Polyglot persistence, lựa chọn hệ quản trị (mục 2.4 đến 2.6)\n"
                 "Chương 3: Thiết kế dữ liệu trên Cassandra và Neo4j (mục 3.7, 3.8); vẽ sơ đồ Hình 3.1 đến 3.5\n"
                 "Chương 4: Backend Cassandra, Neo4j; màn hình Lịch sử và Gợi ý\n"
                 "Chương 5: Kiểm thử Cassandra và Neo4j (mục 5.5 đến 5.7)\n"
                 "Chương 6: Hướng phát triển, bài học kinh nghiệm (mục 6.3, 6.4)\n"
                 "Viết phụ lục A đến D, soát lỗi chính tả")
    bc.table(None, ["Tên sinh viên", "Công việc"], [
        ["Lê Quang Duy\n2001230123", viec_duy],
        ["Đặng Nguyễn Minh Đăng\n2001230175", viec_dang],
    ], widths=[4.5, 11.0], font=11)


def phan_dau(bc):
    d = bc.doc
    trang_phan_cong(bc)
    d.add_page_break()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    p.style = d.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("LỜI CẢM ƠN")
    r.bold = False
    r.font.size = Pt(14)
    r.font.color.rgb = BLACK

    bc.para("Nhóm em xin cảm ơn quý thầy cô Khoa Công nghệ thông tin, Trường Đại học Công Thương "
            "Thành phố Hồ Chí Minh đã truyền đạt kiến thức nền tảng về cơ sở dữ liệu và hệ phân tán "
            "trong học kỳ vừa qua. Kiến thức đó là cơ sở để nhóm hoàn thành đồ án này.")
    bc.para("Nhóm em cảm ơn giảng viên hướng dẫn đã định hướng đề tài và góp ý về phạm vi thực hiện. "
            "Nhất là câu hỏi xuyên suốt đồ án: vì sao chọn hệ quản trị này cho loại dữ liệu này, thay "
            "vì dùng một hệ duy nhất cho mọi việc?")
    bc.para("Thời gian làm đồ án còn ngắn, kinh nghiệm còn hạn chế nên báo cáo còn thiếu sót. Nhóm em "
            "mong nhận góp ý của quý thầy cô để hoàn thiện sản phẩm và hiểu rõ hơn thiết kế cơ sở dữ "
            "liệu phân tán.")
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("Sinh viên thực hiện\nLê Quang Duy — 2001230123\nĐặng Nguyễn Minh Đăng — 2001230175")
    r.italic = True

    # Lời cam đoan
    d.add_page_break()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    p.style = d.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("LỜI CAM ĐOAN")
    r.bold = False
    r.font.size = Pt(14)
    r.font.color.rgb = BLACK

    bc.para("Nhóm em cam đoan báo cáo này do nhóm thực hiện dưới sự hướng dẫn của giảng viên bộ môn. "
            "Mã nguồn, cấu trúc dữ liệu, kịch bản kiểm thử và kết quả đo được nhóm xây dựng và chạy "
            "trên máy cá nhân. Số liệu ở Chương 5 là kết quả chạy thật, không phải số liệu mô phỏng.")
    bc.para("Tài liệu và mã nguồn tham khảo từ bên ngoài được trích dẫn trong Tài liệu tham khảo. "
            "Nhóm không sao chép mã nguồn hay kết quả của đồ án khác.")
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("Sinh viên thực hiện\nLê Quang Duy — 2001230123\nĐặng Nguyễn Minh Đăng — 2001230175")
    r.italic = True

    # Mục lục
    d.add_page_break()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    p.style = d.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("MỤC LỤC")
    r.bold = False
    r.font.size = Pt(14)
    r.font.color.rgb = BLACK

    moc_luc_tu_dong(d)

    # Danh mục từ viết tắt
    d.add_page_break()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    p.style = d.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("DANH MỤC TỪ VIẾT TẮT")
    r.bold = False
    r.font.size = Pt(14)
    r.font.color.rgb = BLACK

    bc.table(None, ["Từ viết tắt", "Diễn giải"], [
        ["API", "Application Programming Interface – giao diện lập trình ứng dụng"],
        ["ACID", "Atomicity, Consistency, Isolation, Durability – bốn tính chất của giao dịch quan hệ"],
        ["BASE", "Basically Available, Soft state, Eventual consistency"],
        ["CAP", "Consistency, Availability, Partition tolerance"],
        ["CRUD", "Create, Read, Update, Delete"],
        ["CQL", "Cassandra Query Language"],
        ["ESM", "ECMAScript Modules – cơ chế module của JavaScript hiện đại"],
        ["JWT", "JSON Web Token"],
        ["NoSQL", "Not only SQL – cơ sở dữ liệu phi quan hệ"],
        ["OTP", "One-Time Password – mật khẩu dùng một lần"],
        ["REST", "Representational State Transfer"],
        ["SPA", "Single Page Application"],
        ["TTL", "Time To Live – thời gian sống của một khoá"],
        ["UUID", "Universally Unique Identifier"],
    ], widths=[3.2, 12.3], font=11)

    # Danh mục hình vẽ
    d.add_page_break()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    p.style = d.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("DANH MỤC HÌNH VẼ")
    r.bold = False
    r.font.size = Pt(14)
    r.font.color.rgb = BLACK
    danh_muc_tu_dong(d, "H", [(k, v[1], "") for k, v in FIG.items()])

    # Danh mục bảng biểu
    d.add_page_break()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    p.style = d.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("DANH MỤC BẢNG BIỂU")
    r.bold = False
    r.font.size = Pt(14)
    r.font.color.rgb = BLACK
    danh_muc_tu_dong(d, "B", [(k, v, "") for k, v in TBL.items()])


def main():
    bc = BaoCao()
    bia(bc, co_logo=True)

    # ---- Bìa lót (trang i, đánh số La Mã) ----
    sec = bc.new_section()
    bc.footer_page_number(sec, fmt="lowerRoman", start=1)
    bia(bc, co_logo=False)

    phan_dau(bc)

    # ---- Thân bài: section mới, đánh số Ả-rập từ 1 ----
    sec_body = bc.new_section()
    bc.footer_page_number(sec_body, fmt="decimal", start=1)
    write_chuong(bc)

    update_fields_on_open(bc.doc)
    bc.save(OUT)
    print("Đã tạo:", OUT)


if __name__ == "__main__":
    main()
