#!/usr/bin/env python3
"""Sinh báo cáo DOCX từ hai tệp nội dung Markdown có dấu hiệu."""
import json
import os
import re
import shutil
import subprocess
import sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "Bao_Cao_Do_An_NoSQL_LeQuangDuy_2026.docx")
FONT = "Times New Roman"
ACCENT = RGBColor(0, 0, 0)

FIGURES = [
    ("3.1", "Biểu đồ ca sử dụng tổng quát"),
    ("3.2", "Kiến trúc tổng thể của hệ thống"),
    ("3.3", "Sơ đồ thành phần và phụ thuộc giữa các mô-đun"),
    ("3.4", "Phân vùng và khoá truy vấn của Cassandra"),
    ("3.5", "Mô hình đồ thị và truy vấn gợi ý"),
    ("3.6", "Luồng xử lý khi tạo sự kiện"),
    ("3.7", "Luồng xử lý nhắc nhở của bộ lập lịch"),
    ("3.8", "Luồng gọi dịch vụ AI và kiểm tra kết quả"),
    ("3.9", "Luồng hoàn thành sự kiện và tạo lần lặp kế tiếp"),
    ("4.1", "Màn hình đăng nhập"),
    ("4.2", "Trang lịch trình"),
    ("4.3", "Hộp thoại thêm sự kiện"),
    ("4.4", "Trang ghi chú"),
    ("4.5", "Trang gợi ý với kết quả từ AI"),
    ("4.6", "Trang hoạt động cá nhân"),
    ("5.1", "Collection events trong MongoDB: ba sự kiện của người dùng an"),
    ("5.2", "Aggregation đếm sự kiện theo trạng thái trong MongoDB"),
    ("5.3", "Tìm kiếm toàn văn trong MongoDB với từ khóa NoSQL"),
    ("5.4", "Sorted set leaderboard:productivity trong RedisInsight"),
    ("5.5", "Bảng activity_logs trong Cassandra (Kassandra)"),
    ("5.6", "Đồ thị Neo4j: nút User nối tới Event và Tag"),
    ("5.7", "Danh sách chỉ mục của collection events trong MongoDB"),
    ("5.8", "Các khoá session trong Redis và TTL còn lại"),
    ("5.9", "TTL của các bảng nhật ký trong Cassandra"),
    ("5.10", "Bảng gợi ý bậc hai trong Neo4j Browser"),
]
TABLES = [
    ("2.1", "Vai trò của bốn hệ quản trị trong đồ án"),
    ("2.2", "Tiêu chí lựa chọn mô hình cho từng loại dữ liệu"),
    ("3.1", "Danh sách yêu cầu chức năng"),
    ("3.2", "Danh sách yêu cầu phi chức năng"),
    ("3.3", "Danh sách ca sử dụng chính"),
    ("3.4", "Cấu trúc tài liệu sự kiện trong MongoDB"),
    ("3.5", "Cấu trúc tài liệu ghi chú"),
    ("3.6", "Chỉ mục MongoDB và mục đích"),
    ("3.7", "Các khoá Redis và thời gian sống"),
    ("3.8", "Các bảng Cassandra"),
    ("3.9", "Mô hình đồ thị Neo4j"),
    ("3.10", "Ánh xạ chức năng sang cơ sở dữ liệu"),
    ("3.11", "Các nhóm API chính"),
    ("4.1", "Công nghệ và phiên bản"),
    ("5.1", "Môi trường kiểm thử"),
    ("5.2", "Kết quả 19 kịch bản kiểm thử API cốt lõi (T1–T19)"),
    ("5.3", "Các lỗi chính đã sửa trong quá trình phát triển"),
    ("B.1", "Danh sách endpoint"),
    ("D.1", "Tóm tắt quyết định thiết kế"),
]


def set_run_font(run, size=13, bold=None, italic=None, name=FONT, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def shade(cell, color="EDEDED"):
    tcPr = cell._tc.get_or_add_tcPr()
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:color"), "auto")
    el.set(qn("w:fill"), color)
    tcPr.append(el)


def add_field(paragraph, instr):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = instr
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = " "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)


def setup(doc):
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(13)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    pf = st.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)

    for i, size in ((1, 14), (2, 13), (3, 13)):
        h = doc.styles[f"Heading {i}"]
        h.font.name = FONT
        h.font.size = Pt(size)
        h.font.bold = True
        h.font.color.rgb = ACCENT
        h.font.italic = (i == 3)
        h.paragraph_format.alignment = (WD_ALIGN_PARAGRAPH.CENTER if i == 1
                                        else WD_ALIGN_PARAGRAPH.LEFT)
        h.paragraph_format.space_before = Pt(12 if i == 1 else 8)
        h.paragraph_format.space_after = Pt(10 if i == 1 else 6)
        h.paragraph_format.keep_with_next = True
        h.paragraph_format.line_spacing = 1.5
        rpr = h.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rfonts.set(qn(attr), FONT)

    from docx.enum.style import WD_STYLE_TYPE
    for name in ("HinhVe", "BangBieu"):
        st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles["Normal"]
        st.font.name = FONT
        st.font.size = Pt(12)
        st.font.bold = True
        st.font.italic = False
        st.font.color.rgb = ACCENT
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st.paragraph_format.line_spacing = 1.15
        st.paragraph_format.space_before = Pt(6)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.keep_with_next = (name == "BangBieu")

    for s in doc.sections:
        s.page_width = Cm(21.0)
        s.page_height = Cm(29.7)
        s.top_margin = Cm(2.5)
        s.bottom_margin = Cm(2.5)
        s.left_margin = Cm(3.0)
        s.right_margin = Cm(2.0)
        s.header_distance = Cm(1.2)
        s.footer_distance = Cm(1.2)
        s.different_first_page_header_footer = True


def footer(doc):
    for section in doc.sections:
        p = section.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("Trang ")
        set_run_font(r, 11.5)
        add_field(p, " PAGE ")
        r2 = p.add_run(" — Báo cáo đồ án NoSQL")
        set_run_font(r2, 11.5)


def inline(paragraph, text, size=13, bold_default=None):
    parts = re.split(r"(\*\*.+?\*\*|`.+?`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = paragraph.add_run(part[2:-2])
            set_run_font(r, size, bold=True)
        elif part.startswith("`") and part.endswith("`"):
            r = paragraph.add_run(part[1:-1])
            set_run_font(r, max(size - 1, 9.5), bold=bold_default, name="Consolas")
        else:
            r = paragraph.add_run(part)
            set_run_font(r, size, bold=bold_default)


def para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=13, first=1.27,
         space_after=6, italic=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.first_line_indent = Cm(first)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    inline(p, text, size)
    if italic:
        for r in p.runs:
            r.italic = True
    return p


def heading(doc, text, level, new_page=False):
    h = doc.add_heading(level=level)
    r = h.add_run(text)
    set_run_font(r, {1: 14, 2: 13, 3: 13}[level], bold=True, color=ACCENT,
                 italic=(level == 3))
    h.alignment = (WD_ALIGN_PARAGRAPH.CENTER if level == 1
                   else WD_ALIGN_PARAGRAPH.LEFT)
    if new_page:
        h.paragraph_format.page_break_before = True
    return h


def add_table(doc, caption, rows):
    cp = doc.add_paragraph(style="BangBieu")
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.keep_with_next = True
    r = cp.add_run(caption)
    set_run_font(r, 12, bold=True)

    cols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j in range(cols):
            cell = table.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.line_spacing = 1.15
            txt = row[j] if j < len(row) else ""
            inline(p, txt, 11 if cols >= 4 else 11.5, bold_default=(i == 0))
            if j == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if i == 0:
                shade(cell)
    # lặp dòng tiêu đề khi bảng sang trang
    trPr = table.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def trim_image(full):
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return full
    im = Image.open(full).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bbox = ImageChops.difference(im, bg).getbbox()
    if not bbox:
        return full
    pad = 12
    box = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
           min(im.size[0], bbox[2] + pad), min(im.size[1], bbox[3] + pad))
    if box == (0, 0, im.size[0], im.size[1]):
        return full
    out = os.path.join("/tmp", "trim_" + os.path.basename(full))
    im.crop(box).save(out)
    return out


def add_figure(doc, path, caption):
    full = os.path.join(HERE, path)
    if not os.path.exists(full):
        print("thiếu hình:", full)
        return
    if path.startswith("hinh/"):
        full = trim_image(full)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(full, width=Cm(16))
    cp = doc.add_paragraph(style="HinhVe")
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(10)
    r = cp.add_run(caption)
    set_run_font(r, 12, bold=True)


def add_code(doc, lines):
    for i, line in enumerate(lines):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.8)
        r = p.add_run(line if line else " ")
        set_run_font(r, 9.5, name="Consolas")
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F3F5F4")
        pPr.append(shd)


def cover(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("BỘ CÔNG THƯƠNG")
    set_run_font(r, 13, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("TRƯỜNG ĐẠI HỌC CÔNG THƯƠNG TP. HCM")
    set_run_font(r, 14, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("KHOA CÔNG NGHỆ THÔNG TIN")
    set_run_font(r, 14, bold=True)

    logo = os.path.join(HERE, "..", "..", "docs", "hinh", "logo_huit.png")
    if os.path.exists(logo):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(logo, width=Cm(4.2))

    def center(text, size, space=6, italic=False):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(space)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.2
        r = p.add_run(text)
        set_run_font(r, size, bold=True, italic=italic)

    center("BÁO CÁO ĐỒ ÁN MÔN HỌC", 18, 20)
    center("DỮ LIỆU NoSQL", 16, 0)
    center("XÂY DỰNG ỨNG DỤNG QUẢN LÝ LỊCH TRÌNH CÁ NHÂN\nVÀ NHẮC NHỞ VỚI BỐN HỆ QUẢN TRỊ CƠ SỞ DỮ LIỆU NoSQL", 16, 26)

    center("GIẢNG VIÊN HƯỚNG DẪN:", 13, 30)
    center("Ngô Minh Anh Thư", 13, 0)
    center("SINH VIÊN THỰC HIỆN:", 13, 14)
    center("2001230123 – Lê Quang Duy", 13, 0)
    center("2001230175 – Đặng Nguyễn Minh Đăng", 13, 0)
    center("Lớp 14DHTH06 – Khóa 2023–2027", 13, 0)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(34)
    r = p.add_run("TP. HỒ CHÍ MINH, THÁNG 12 NĂM 2026")
    set_run_font(r, 13, bold=True)


def page_break(doc):
    doc.add_page_break()


def toc_entries():
    entries = [(1, "LỜI CẢM ƠN"), (1, "LỜI CAM ĐOAN"),
               (1, "BẢNG PHÂN CÔNG CÔNG VIỆC"), (1, "DANH MỤC TỪ VIẾT TẮT"),
               (1, "DANH MỤC HÌNH"), (1, "DANH MỤC BẢNG")]
    for name in ("noi_dung_1.md", "noi_dung_2.md"):
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            in_code = False
            for raw in f:
                line = raw.rstrip()
                if line.startswith("```"):
                    in_code = not in_code
                    continue
                if in_code:
                    continue
                m = re.match(r"^(#{1,3})\s*(.+)$", line)
                if m:
                    entries.append((len(m.group(1)), m.group(2).strip()))
    return entries


def field_begin(p, instr, cached=None):
    r = p.add_run()
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    s = OxmlElement("w:fldChar")
    s.set(qn("w:fldCharType"), "separate")
    r._r.append(b)
    r._r.append(it)
    r._r.append(s)
    if cached:
        set_run_font(r, 13)


def field_end(p):
    r = p.add_run()
    e = OxmlElement("w:fldChar")
    e.set(qn("w:fldCharType"), "end")
    r._r.append(e)


def add_toc(doc, entries, pages):
    first = True
    last = None
    for level, text in entries:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.left_indent = Cm(0.7 * (level - 1))
        p.paragraph_format.tab_stops.add_tab_stop(Cm(15.8), 2, 1)
        if first:
            field_begin(p, 'TOC \\o "1-3" \\h \\z \\u')
            first = False
        r = p.add_run(text)
        set_run_font(r, 12.5, bold=(level == 1))
        r2 = p.add_run("\t" + str(pages.get(text, "")))
        set_run_font(r2, 12.5, bold=(level == 1))
        last = p
    if last is not None:
        field_end(last)


def add_field_list(doc, instr, items, pages):
    first = True
    last = None
    for text in items:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.2
        p.paragraph_format.tab_stops.add_tab_stop(Cm(15.8), 2, 1)
        if first:
            field_begin(p, instr)
            first = False
        r = p.add_run(text)
        set_run_font(r, 12.5)
        r2 = p.add_run("\t" + str(pages.get(text, "")))
        set_run_font(r2, 12.5)
        last = p
    if last is not None:
        field_end(last)


def all_entries():
    items = toc_entries()
    items += [(1, f"Hình {num}. {cap}") for num, cap in FIGURES]
    items += [(1, f"Bảng {num}. {cap}") for num, cap in TABLES]
    return items


def detect_pages(pdf, entries):
    n = int(re.search(r"Pages:\s+(\d+)",
                      subprocess.run(["pdfinfo", pdf], capture_output=True,
                                     text=True).stdout).group(1))
    texts = []
    for page in range(1, n + 1):
        out = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page),
                              "-layout", pdf, "-"], capture_output=True,
                             text=True).stdout
        texts.append(re.sub(r"\s+", " ", out))

    pages = {}
    # Trang muc luc co the tran sang trang tiep vi so muc lon; loai moi trang
    # chua dong co cham dai kem so trang (dang ".......... 12") de khong bat
    # trung chinh ghi muc luc, va loai ca trang co tieu de MUC LUC/DANH MUC.
    def is_list_page(t):
        return ("MỤC LỤC" in t or "DANH MỤC HÌNH" in t or "DANH MỤC BẢNG" in t
                or re.search(r"\.{8,}\s*\d+", t) is not None)

    for level, text in entries:
        key = re.sub(r"\s+", " ", text)[:40]
        for i in range(0, n):
            if "DANH MỤC TỪ VIẾT TẮT" in texts[i] and not key.startswith("DANH MỤC"):
                continue
            # Trang co ghi "DANH MUC" o dau chi la trang danh muc nao do (co the
            # la trang HINH tuc ten chua ten nay) nen van chet thuong.
            if key.startswith(("DANH MỤC", "MỤC LỤC")):
                head = re.search(r"(?<!\S)" + re.escape(key) + r"(?![\wÀ-ỹ])", texts[i])
                if head and not texts[i][head.end():head.end() + 24].lstrip().startswith("."):
                    pages[text] = i + 1
                    break
                continue
            if is_list_page(texts[i]):
                continue
            if key in texts[i]:
                pages[text] = i + 1
                break
    return pages


def front_matter(doc, pages):
    page_break(doc)
    heading(doc, "LỜI CẢM ƠN", 1)
    for t in [
        "Trong quá trình thực hiện đồ án môn Cơ sở dữ liệu NoSQL, nhóm chúng em đã nhận được nhiều sự hướng dẫn và hỗ trợ quý báu.",
        "Chúng em xin chân thành cảm ơn cô Ngô Minh Anh Thư, giảng viên hướng dẫn, đã định hướng đề tài, góp ý về kiến trúc dữ liệu và chỉ ra những điểm cần cải thiện trong quá trình làm. Những nhận xét của cô giúp chúng em hiểu rõ hơn khi nào nên dùng từng mô hình NoSQL thay vì chọn theo cảm tính.",
        "Chúng em cũng xin cảm ơn quý thầy cô Khoa Công nghệ Thông tin, Trường Đại học Công Thương Thành phố Hồ Chí Minh đã trang bị kiến thức nền tảng về cơ sở dữ liệu, phát triển ứng dụng web và phương pháp làm việc nhóm.",
        "Cuối cùng, chúng em cảm ơn gia đình và bạn bè đã động viên trong suốt thời gian học tập. Dù đã cố gắng, báo cáo vẫn có thể còn thiếu sót; chúng em mong nhận được góp ý để hoàn thiện hơn.",
    ]:
        para(doc, t)

    page_break(doc)
    heading(doc, "LỜI CAM ĐOAN", 1)
    for t in [
        "Chúng em cam đoan báo cáo này là kết quả làm việc của nhóm, các nội dung trình bày dựa trên mã nguồn và dữ liệu thực tế của hệ thống do nhóm xây dựng.",
        "Các đoạn tham khảo từ tài liệu, trang web hay mã nguồn bên ngoài đều được ghi rõ nguồn ở phần tài liệu tham khảo. Những số liệu kiểm thử trong báo cáo được lấy từ lần chạy thật của bộ kiểm thử đi kèm, không phải số liệu ước lượng.",
        "Nhóm không sao chép báo cáo hay mã nguồn của người khác dưới bất kỳ hình thức nào. Nếu phát hiện sai sót, nhóm xin chịu trách nhiệm trước giảng viên và nhà trường.",
    ]:
        para(doc, t)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("Thành phố Hồ Chí Minh, tháng 12 năm 2026\nNhóm thực hiện")
    set_run_font(r, 13, italic=True)

    page_break(doc)
    heading(doc, "BẢNG PHÂN CÔNG CÔNG VIỆC", 1)
    add_table(doc, "Bảng 0.1. Phân công công việc trong nhóm", [
        ["Thành viên", "MSSV", "Nội dung phụ trách", "Tỷ lệ"],
        ["Lê Quang Duy", "2001230123", "Kiến trúc hệ thống, backend Express, bốn dịch vụ lưu trữ, tích hợp AI, kiểm thử API", "60%"],
        ["Đặng Nguyễn Minh Đăng", "2001230175", "Giao diện React, biểu mẫu và luồng thao tác, kiểm thử giao diện, rà soát báo cáo", "40%"],
    ])
    para(doc, "Hai thành viên cùng tham gia thiết kế lược đồ dữ liệu, chạy kiểm thử và chỉnh sửa báo cáo. Phần trăm trên phản ánh khối lượng công việc chính, không phải mức đóng góp duy nhất.")

    page_break(doc)
    heading(doc, "MỤC LỤC", 1)
    add_toc(doc, toc_entries(), pages)

    page_break(doc)
    heading(doc, "DANH MỤC TỪ VIẾT TẮT", 1)
    add_table(doc, "Bảng 0.2. Từ viết tắt", [
        ["Từ viết tắt", "Tiếng Anh", "Nghĩa"],
        ["API", "Application Programming Interface", "Giao diện lập trình ứng dụng"],
        ["AI", "Artificial Intelligence", "Trí tuệ nhân tạo"],
        ["CAP", "Consistency, Availability, Partition tolerance", "Ba tính chất của hệ phân tán"],
        ["CRUD", "Create, Read, Update, Delete", "Bốn thao tác dữ liệu cơ bản"],
        ["JWT", "JSON Web Token", "Mã xác thực dạng JSON"],
        ["NoSQL", "Not only SQL", "Nhóm cơ sở dữ liệu phi quan hệ"],
        ["REST", "Representational State Transfer", "Phong cách thiết kế API"],
        ["TTL", "Time To Live", "Thời gian sống của khoá"],
    ])

    page_break(doc)
    heading(doc, "DANH MỤC HÌNH", 1)
    add_field_list(doc, 'TOC \\h \\z \\t "HinhVe,1"',
                   [f"Hình {num}. {cap}" for num, cap in FIGURES], pages)

    page_break(doc)
    heading(doc, "DANH MỤC BẢNG", 1)
    add_field_list(doc, 'TOC \\h \\z \\t "BangBieu,1"',
                   [f"Bảng {num}. {cap}" for num, cap in TABLES], pages)


def render(doc, path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        m = re.match(r"^(#{1,3})(?=[^#\s])", line)
        if m:
            line = m.group(1) + " " + line[len(m.group(1)):]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            add_code(doc, code)
            i += 1
            continue
        if line.startswith("# "):
            heading(doc, line[2:], 1, new_page=True)
        elif line.startswith("## "):
            heading(doc, line[3:], 2)
        elif line.startswith("### "):
            heading(doc, line[4:], 3)
        elif line.startswith("!FIG "):
            body = line[5:]
            img, cap = [x.strip() for x in body.split("|", 1)]
            add_figure(doc, img, cap)
        elif line.startswith("!TAB "):
            cap = line[5:].strip()
            rows = []
            i += 1
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            add_table(doc, cap, rows)
            continue
        elif line.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.line_spacing = 1.4
            p.paragraph_format.space_after = Pt(3)
            inline(p, line[2:])
        elif re.match(r"^\d+\. ", line):
            p = doc.add_paragraph(style="List Number")
            p.paragraph_format.line_spacing = 1.4
            p.paragraph_format.space_after = Pt(3)
            inline(p, re.sub(r"^\d+\. ", "", line))
        else:
            para(doc, line)
        i += 1


def build(pages):
    doc = Document()
    setup(doc)
    settings = doc.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)
    footer(doc)
    cover(doc)
    front_matter(doc, pages)
    for name in ("noi_dung_1.md", "noi_dung_2.md"):
        render(doc, os.path.join(HERE, name))
    doc.save(OUT)
    print("đã lưu", os.path.abspath(OUT))


def to_pdf():
    outdir = "/tmp/baocao"
    subprocess.run(["rm", "-rf", outdir])
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", outdir, OUT], capture_output=True)
    return os.path.join(outdir, os.path.basename(OUT).replace(".docx", ".pdf"))


def main():
    cache = os.path.join(HERE, "muc_luc.json")
    pages = {}
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as f:
            pages = json.load(f)
    build(pages)
    if shutil.which("soffice") and shutil.which("pdfinfo") and shutil.which("pdftotext"):
        pdf = to_pdf()
        for _ in range(3):
            new = detect_pages(pdf, all_entries())
            if new == pages:
                break
            pages = new
            with open(cache, "w", encoding="utf-8") as f:
                json.dump(pages, f, ensure_ascii=False, indent=1)
            build(pages)
            pdf = to_pdf()
            print("đã cập nhật mục lục:", len(pages), "mục")
        print("PDF:", pdf)
    else:
        print("bỏ qua cập nhật số trang PDF (không có soffice/pdfinfo)")


if __name__ == "__main__":
    main()
