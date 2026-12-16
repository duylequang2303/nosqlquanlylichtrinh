# -*- coding: utf-8 -*-
"""Xuất báo cáo đồ án NoSQL từ docs/chuong-3..7.md (không có phụ lục).

Chạy: python3 tools/tao_bao_cao_word_final.py
Kết quả: docs/BaoCao_Do_An_NoSQL_QuanLyLichTrinh.docx
"""
import os
import re
import subprocess

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(BASE, "docs")
ANH = os.path.join(DOCS, "anh")
HINH = os.path.join(DOCS, "hinh")
OUT = os.path.join(DOCS, "BaoCao_Do_An_NoSQL_QuanLyLichTrinh.docx")
TMP = "/tmp/report_nosql"
MMDC = "/tmp/mmdc/node_modules/.bin/mmdc"
PUPPETEER = "/tmp/mmdc/puppeteer.json"

BLACK = RGBColor(0x00, 0x00, 0x00)

CHAPTERS = [
    "chuong-1-gioi-thieu.md",
    "chuong-2-nosql.md",
    "chuong-3-srs.md",
    "chuong-4-sds.md",
    "chuong-5-truy-van.md",
    "chuong-6-ung-dung.md",
    "chuong-7-kiem-thu.md",
    "chuong-8-ket-qua.md",
]

REFERENCES = [
    'MongoDB, Inc., "MongoDB Manual," 2026. [Online]. Available: https://www.mongodb.com/docs/manual/',
    'Redis Ltd., "Redis Documentation," 2026. [Online]. Available: https://redis.io/docs/',
    'Apache Software Foundation, "Apache Cassandra Documentation," 2026. [Online]. Available: https://cassandra.apache.org/doc/',
    'Neo4j, Inc., "Neo4j Documentation," 2026. [Online]. Available: https://neo4j.com/docs/',
    'Spring, "Spring Boot Reference Documentation," 2026. [Online]. Available: https://docs.spring.io/spring-boot/',
    'Meta Open Source, "React Documentation," 2026. [Online]. Available: https://react.dev/',
    'IEEE, "IEEE Recommended Practice for Software Requirements Specifications," IEEE Std 830-1998, 1998.',
    'IEEE, "IEEE Standard for Software Design Descriptions," IEEE Std 1016-2009, 2009.',
    'R. Elmasri and S. B. Navathe, Fundamentals of Database Systems, 7th ed. Hoboken, NJ, USA: Pearson, 2016.',
    'P. J. Sadalage and M. Fowler, NoSQL Distilled: A Brief Guide to the Emerging World of Polyglot Persistence. Boston, MA, USA: Addison-Wesley, 2012.',
]


# ---------------------------------------------------------------------------
# Tiện ích Word
# ---------------------------------------------------------------------------
def set_run_font(run, size=13, bold=False, italic=False, name="Times New Roman"):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = BLACK
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def add_field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = placeholder
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2); run._r.append(t); run._r.append(f3)


def update_fields_on_open(doc):
    el = OxmlElement("w:updateFields")
    el.set(qn("w:val"), "true")
    doc.settings.element.append(el)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def shade_cell(cell, fill="EDEDED"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def shade_paragraph(p, fill="F4F4F4"):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def set_cell_margins(table, left=0.09, right=0.09, top=0.05, bottom=0.05):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, val in (("left", left), ("right", right), ("top", top), ("bottom", bottom)):
        el = OxmlElement("w:" + side)
        el.set(qn("w:w"), str(int(val * 567)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def clean_text(text):
    text = text.replace("**", "").replace("`", "")
    text = re.sub(r"(?<!\*)\*(?!\*)", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _parse_no_bold(text, bold=False):
    out = []
    for part in re.split(r"(`[^`]*`)", text):
        if part.startswith("`") and part.endswith("`") and len(part) >= 2:
            out.append((part[1:-1], bold, False, True))
            continue
        for seg in re.split(r"(\*[^*]+\*)", part):
            if seg.startswith("*") and seg.endswith("*") and len(seg) >= 2:
                out.append((seg[1:-1], bold, True, False))
            elif seg:
                out.append((seg, bold, False, False))
    return out


def parse_inline(text):
    """Trả về list (text, bold, italic, code), hỗ trợ code/italic bên trong bold."""
    out = []
    bold_pat = re.compile(r"(\*\*(?:`[^`]*`|[^*]|(?<!\*)\*(?!\*))+?\*\*|`[^`]*`)")
    pos = 0
    for m in bold_pat.finditer(text):
        if m.start() > pos:
            out.extend(_parse_no_bold(text[pos:m.start()], bold=False))
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            out.extend(_parse_no_bold(tok[2:-2], bold=True))
        elif tok.startswith("`") and tok.endswith("`"):
            out.append((tok[1:-1], False, False, True))
        pos = m.end()
    if pos < len(text):
        out.extend(_parse_no_bold(text[pos:], bold=False))
    return out


# ---------------------------------------------------------------------------
# Đọc Markdown
# ---------------------------------------------------------------------------
def parse_markdown(path, text=None):
    lines = (text if text is not None else open(path, encoding="utf-8").read()).split("\n")
    blocks = []
    i = 0
    pending_table_caption = None
    while i < len(lines):
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1
            continue

        if s.startswith("```"):
            lang = s[3:].strip().lower()
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            text = "\n".join(buf)
            if lang == "mermaid":
                cap = None
                j = i
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j < len(lines):
                    m = re.match(r"^\*\*(Hình \d+\.\d+\. .+)\*\*$", lines[j].strip())
                    if m:
                        cap = m.group(1).strip()
                        i = j + 1
                blocks.append(("mermaid", text, cap))
            else:
                blocks.append(("code", text, lang))
            continue

        if s.startswith("# "):
            blocks.append(("h1", s[2:].strip()))
            i += 1
            continue
        if s.startswith("## "):
            blocks.append(("h2", s[3:].strip()))
            i += 1
            continue
        if s.startswith("### "):
            blocks.append(("h3", s[4:].strip()))
            i += 1
            continue
        if s.startswith("#### "):
            blocks.append(("h4", s[5:].strip()))
            i += 1
            continue

        m = re.match(r"^\*\*(Bảng \d+\.\d+\. .+)\*\*$", s)
        if m:
            pending_table_caption = m.group(1).strip()
            i += 1
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m:
            alt, src = m.group(1).strip(), m.group(2).strip()
            cap = alt
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                m2 = re.match(r"^\*(Hình \d+\.\d+\. .+)\*$", lines[j].strip())
                if m2:
                    cap = m2.group(1).strip()
                    i = j
            blocks.append(("image", src, cap))
            i += 1
            continue

        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            if len(rows) >= 2:
                headers = [c.strip() for c in rows[0].strip("|").split("|")]
                body = []
                for r in rows[2:]:
                    cells = [c.strip() for c in r.strip("|").split("|")]
                    if len(cells) < len(headers):
                        cells += [""] * (len(headers) - len(cells))
                    body.append(cells[:len(headers)])
                blocks.append(("table", pending_table_caption, headers, body))
                pending_table_caption = None
            continue

        if s.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(("ul", items))
            continue

        if re.match(r"^\d+\.\s", s):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            blocks.append(("ol", items))
            continue

        if s.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                buf.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(("quote", " ".join(buf)))
            continue

        if s == "---":
            i += 1
            continue

        buf = [s]
        i += 1
        while i < len(lines):
            t = lines[i].strip()
            if (not t or t.startswith(("#", "|", "```", "![", "- ", "> "))
                    or re.match(r"^\d+\.\s", t)
                    or re.match(r"^\*\*(Bảng|Sơ đồ) \d+\.\d+\.", t)
                    or re.match(r"^\*Hình \d+\.\d+\.", t)
                    or t == "---"):
                break
            buf.append(t)
            i += 1
        blocks.append(("p", " ".join(buf)))
    return blocks


def collect_toc(blocks):
    out = []
    for b in blocks:
        if b[0] in ("h1", "h2", "h3"):
            out.append((int(b[0][1]), clean_text(b[1])))
    return out


def collect_figures(blocks):
    out = []
    for b in blocks:
        if b[0] == "image":
            cap = clean_text(b[2])
            m = re.match(r"^(Hình \d+\.\d+)\.", cap)
            out.append((m.group(1) if m else "Hình", cap))
        elif b[0] == "mermaid":
            cap = clean_text(b[2] or "Hình")
            m = re.match(r"^(Hình \d+\.\d+)\.", cap)
            out.append((m.group(1) if m else "Hình", cap))
    return out


def collect_tables(blocks):
    out = []
    for b in blocks:
        if b[0] == "table" and b[1]:
            cap = clean_text(b[1])
            m = re.match(r"^(Bảng \d+\.\d+)\.", cap)
            out.append((m.group(1) if m else "Bảng", cap))
    return out


# ---------------------------------------------------------------------------
# Render Mermaid
# ---------------------------------------------------------------------------
def render_mermaid(blocks):
    os.makedirs(os.path.join(TMP, "diagrams"), exist_ok=True)
    idx = 0
    for i, b in enumerate(blocks):
        if b[0] != "mermaid":
            continue
        mmd = os.path.join(TMP, "diagrams", "d%d.mmd" % idx)
        png = os.path.join(TMP, "diagrams", "d%d.png" % idx)
        open(mmd, "w", encoding="utf-8").write(b[1])
        ok = False
        if os.path.exists(MMDC):
            cmd = [MMDC, "-i", mmd, "-o", png, "-p", PUPPETEER, "-b", "white",
                   "--size", "1400", "-s", "2", "-q"]
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                ok = r.returncode == 0 and os.path.exists(png)
                if not ok:
                    print("Mermaid lỗi d%d:" % idx, r.stderr.strip(), flush=True)
            except Exception as ex:
                print("Mermaid ngoại lệ d%d:" % idx, ex, flush=True)
                ok = False
        blocks[i] = (b[0], b[1], b[2], png if ok else None)
        idx += 1
    return blocks


def choose_table_widths(headers):
    ncol = len(headers)
    hs = [clean_text(h).lower() for h in headers]
    h0 = hs[0]
    if ncol == 2:
        if h0 == "bước kiểm tra":
            return [4.6, 11.2]
        return [4.6, 11.2]
    if ncol == 3:
        if h0 == "csdl" and "dữ liệu chính" in hs[1]:
            return [2.2, 5.2, 8.4]
        if h0 == "collection":
            return [2.2, 6.0, 7.6]
        if h0 == "thành phần":
            return [3.3, 5.8, 6.7]
        if h0 == "mã nfr":
            return [1.8, 7.6, 6.4]
        if h0 == "csdl" and "cách xuất" in hs[1]:
            return [2.2, 6.0, 7.6]
        if h0 == "mã":
            return [1.3, 5.0, 9.5]
        if h0 == "tiêu chí":
            return [3.0, 6.4, 6.4]
        return [3.6, 5.2, 7.0]
    if ncol == 4:
        if h0 == "mã" and "tên yêu cầu" in hs[1]:
            return [1.3, 3.0, 9.0, 2.5]
        if h0 == "mã" and hs[1] == "nhóm":
            return [1.5, 2.3, 7.2, 4.8]
        if h0 == "collection":
            return [2.1, 5.7, 4.1, 3.9]
        if h0 == "mẫu khoá":
            return [4.6, 2.2, 2.0, 7.0]
        if h0 == "csdl" and "phiên bản" in hs[1]:
            return [2.0, 3.0, 3.6, 7.2]
        if h0 == "nhóm":
            return [2.4, 7.4, 2.4, 3.6]
        if h0 == "tc":
            return [1.3, 5.4, 3.8, 5.3]
        if h0 == "phép đo":
            return [3.2, 4.8, 3.8, 4.0]
        if h0 == "mã" and "vấn đề" in hs[1]:
            return [1.3, 5.0, 6.6, 2.9]
        if h0 == "loại":
            return [2.4, 4.2, 4.8, 4.4]
        if h0 == "công cụ":
            return [2.4, 2.0, 4.6, 6.8]
        if h0 == "thành viên":
            return [2.8, 3.2, 7.8, 2.0]
        if h0 == "thời lượng":
            return [1.5, 3.4, 6.5, 4.4]
        return [3.2, 4.4, 4.2, 4.0]
    if ncol == 5:
        if h0 == "fr":
            return [1.3, 1.9, 2.2, 6.4, 4.0]
        if h0 == "mã":
            return [1.3, 5.2, 2.0, 3.4, 3.9]
        if h0 == "tên bảng":
            return [3.6, 2.3, 2.5, 3.8, 3.6]
        if h0 == "ap":
            return [1.2, 2.5, 4.4, 5.2, 2.5]
        if h0 == "csdl" and "trạng thái trước" in hs[1]:
            return [2.0, 2.4, 2.9, 3.6, 4.9]
        if h0 == "nhóm dữ liệu":
            return [2.8, 3.4, 3.2, 3.2, 3.2]
        return [3.1, 3.2, 3.2, 3.2, 3.1]
    if ncol == 6:
        if h0 == "stt":
            return [1.1, 2.4, 3.4, 4.4, 1.3, 3.2]
        return [2.6, 2.6, 2.6, 2.7, 2.6, 2.7]
    if ncol == 7:
        if h0 == "mã":
            return [1.0, 3.0, 2.2, 1.9, 1.9, 3.7, 2.1]
        return [15.8 / ncol] * ncol
    return [15.8 / ncol] * ncol


def is_numeric_cell(val):
    s = re.sub(r"[`*]", "", str(val)).strip()
    if not s or "<br>" in s:
        return False
    return bool(re.fullmatch(r"[0-9][0-9.,]*(?:\s*(?:ms|s|%|giây|dòng|nút|cạnh|KB|B|MB))?", s, re.I))


# ---------------------------------------------------------------------------
# Lớp dựng tài liệu
# ---------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.doc = Document()
        self._styles()
        self._section(self.doc.sections[0])

    def _styles(self):
        d = self.doc
        n = d.styles["Normal"]
        n.font.name = "Times New Roman"
        n.font.size = Pt(13)
        n.font.color.rgb = BLACK
        n.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        pf = n.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(6)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        heading_cfg = (
            ("Heading 1", 14, True, False),
            ("Heading 2", 13, True, False),
            ("Heading 3", 13, True, False),
            ("Heading 4", 12.5, True, False),
        )
        for name, size, bold, italic in heading_cfg:
            st = d.styles[name]
            st.font.name = "Times New Roman"
            st.font.size = Pt(size)
            st.font.bold = bold
            st.font.italic = italic
            st.font.color.rgb = BLACK
            rpr = st.element.get_or_add_rPr()
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = OxmlElement("w:rFonts")
                rpr.append(rfonts)
            for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                rfonts.set(qn(attr), "Times New Roman")
            st.paragraph_format.space_before = Pt(10)
            st.paragraph_format.space_after = Pt(4)
            st.paragraph_format.line_spacing = 1.2
            st.paragraph_format.keep_with_next = True
            st.paragraph_format.first_line_indent = Cm(0)

        cap = d.styles["Caption"]
        cap.font.name = "Times New Roman"
        cap.font.size = Pt(12)
        cap.font.bold = False
        cap.font.italic = True
        cap.font.color.rgb = BLACK
        cap.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        cap.paragraph_format.line_spacing = 1.15
        cap.paragraph_format.space_after = Pt(10)
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

        if "FrontTitle" not in [s.name for s in d.styles]:
            from docx.enum.style import WD_STYLE_TYPE
            ft = d.styles.add_style("FrontTitle", WD_STYLE_TYPE.PARAGRAPH)
            ft.base_style = d.styles["Normal"]
            ft.font.name = "Times New Roman"
            ft.font.size = Pt(14)
            ft.font.bold = True
            ft.font.color.rgb = BLACK
            ft.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            ft.paragraph_format.first_line_indent = Cm(0)
            ft.paragraph_format.space_before = Pt(0)
            ft.paragraph_format.space_after = Pt(12)
            ft.paragraph_format.keep_with_next = True

    def _section(self, s):
        s.page_width = Cm(21.0)
        s.page_height = Cm(29.7)
        s.top_margin = Cm(2.5)
        s.bottom_margin = Cm(2.5)
        s.left_margin = Cm(3.0)
        s.right_margin = Cm(2.0)

    def new_section(self):
        s = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._section(s)
        return s

    def footer_page_number(self, section, fmt="decimal", start=1):
        section.footer.is_linked_to_previous = False
        p = section.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        add_field(p, "PAGE", "1")
        for r in p.runs:
            set_run_font(r, 12)
        pg = OxmlElement("w:pgNumType")
        pg.set(qn("w:fmt"), fmt)
        pg.set(qn("w:start"), str(start))
        section._sectPr.append(pg)

    def front_title(self, text):
        p = self.doc.add_paragraph(style="FrontTitle")
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text)
        set_run_font(r, 14, bold=True)

    def heading(self, text, level, page_break=False):
        txt = clean_text(text)
        if level == 1:
            txt = txt.upper()
        h = self.doc.add_heading(txt, level=level)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
        h.paragraph_format.first_line_indent = Cm(0)
        h.paragraph_format.page_break_before = page_break
        h.paragraph_format.keep_with_next = True
        h.paragraph_format.space_before = Pt(0 if level == 1 else (10 if level == 2 else 7))
        h.paragraph_format.space_after = Pt(12 if level == 1 else 4)
        size = 14 if level == 1 else (12.5 if level == 4 else 13)
        for r in h.runs:
            set_run_font(r, size, bold=True, italic=False)
        return h

    def para(self, text, indent=True, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(1.0) if indent else Cm(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.5
        p.alignment = align
        for t, b, it, code in parse_inline(text):
            r = p.add_run(t)
            set_run_font(r, 11.5 if code else 13, bold=b, italic=it or italic,
                         name="Consolas" if code else "Times New Roman")
        return p

    def bullets(self, items, numbered=False):
        for k, it in enumerate(items, 1):
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(1.0)
            pf.first_line_indent = Cm(-0.5)
            pf.space_after = Pt(3)
            pf.line_spacing = 1.4
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            prefix = ("%d. " % k) if numbered else "\u2022  "
            r = p.add_run(prefix)
            set_run_font(r, 13)
            for t, b, is_it, code in parse_inline(it):
                r = p.add_run(t)
                set_run_font(r, 11.5 if code else 13, bold=b, italic=is_it,
                             name="Consolas" if code else "Times New Roman")

    def quote(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.5
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for t, b, it, code in parse_inline(text):
            r = p.add_run(t)
            set_run_font(r, 11.5 if code else 13, bold=b, italic=True,
                         name="Consolas" if code else "Times New Roman")

    def code(self, text, lang=""):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.4)
        pf.right_indent = Cm(0.2)
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(4)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.05
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        shade_paragraph(p)
        lines = text.split("\n")
        for k, ln in enumerate(lines):
            r = p.add_run(ln)
            set_run_font(r, 9.5, name="Consolas")
            if k < len(lines) - 1:
                r.add_break(WD_BREAK.LINE)
        return p

    def caption(self, text, above=False):
        p = self.doc.add_paragraph(style="Caption")
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(8 if above else 3)
        p.paragraph_format.space_after = Pt(3 if above else 10)
        p.paragraph_format.keep_with_next = above
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(clean_text(text))
        set_run_font(r, 12, italic=True)
        return p

    def figure(self, path, caption, max_w=14.0, max_h=12.0):
        if not os.path.exists(path):
            self.para("[Không tìm thấy ảnh: %s]" % os.path.basename(path), indent=False)
            return
        with Image.open(path) as im:
            w, h = im.size
        w_cm = max_w
        h_cm = w_cm * h / w
        if h_cm > max_h:
            h_cm = max_h
            w_cm = h_cm * w / h
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(path, width=Cm(w_cm), height=Cm(h_cm))
        self.caption(caption, above=False)

    def table(self, caption, headers, rows, widths=None, font=11.0):
        if caption:
            self.caption(caption, above=True)
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        t._tbl.tblPr.append(layout)
        margin_x = 0.06 if len(headers) >= 7 else 0.09
        set_cell_margins(t, left=margin_x, right=margin_x, top=0.03, bottom=0.03)

        hdr = t.rows[0]
        repeat_header(hdr)
        no_split(hdr)
        for i, htxt in enumerate(headers):
            c = hdr.cells[i]
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            shade_cell(c, "EDEDED")
            c.text = ""
            par = c.paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            par.paragraph_format.first_line_indent = Cm(0)
            par.paragraph_format.space_before = Pt(1)
            par.paragraph_format.space_after = Pt(1)
            par.paragraph_format.line_spacing = 1.1
            for tx, b, it, code in parse_inline(htxt):
                if code and not tx.startswith("http"):
                    tx = tx.replace("_", "_\u200b").replace(":", ":\u200b")
                r = par.add_run(tx)
                set_run_font(r, font, bold=True, italic=it,
                             name="Consolas" if code else "Times New Roman")

        for row in rows:
            cells = t.add_row().cells
            no_split(t.rows[-1])
            for i, val in enumerate(row):
                c = cells[i]
                c.text = ""
                par = c.paragraphs[0]
                par.paragraph_format.first_line_indent = Cm(0)
                par.paragraph_format.space_before = Pt(1)
                par.paragraph_format.space_after = Pt(1)
                par.paragraph_format.line_spacing = 1.05
                par.alignment = WD_ALIGN_PARAGRAPH.CENTER if is_numeric_cell(val) else WD_ALIGN_PARAGRAPH.LEFT
                parts = str(val).split("<br>")
                for k, part in enumerate(parts):
                    for tx, b, it, code in parse_inline(part):
                        if code and not tx.startswith("http"):
                            tx = tx.replace("_", "_\u200b").replace(":", ":\u200b")
                        r = par.add_run(tx)
                        set_run_font(r, font, bold=b, italic=it,
                                     name="Consolas" if code else "Times New Roman")
                    if k < len(parts) - 1:
                        par.add_run().add_break(WD_BREAK.LINE)

        if widths:
            for i, w in enumerate(widths):
                t.columns[i].width = Cm(w)
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)

        if len(t.rows) <= 10 and clean_text(headers[0]).strip().lower() != "thành phần":
            for row in t.rows[:-1]:
                for c in row.cells:
                    for par in c.paragraphs:
                        par.paragraph_format.keep_with_next = True

        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.first_line_indent = Cm(0)
        spacer.paragraph_format.space_before = Pt(0)
        spacer.paragraph_format.space_after = Pt(4)
        spacer.paragraph_format.line_spacing = 1.0
        set_run_font(spacer.add_run(""), 4)

    def toc(self, entries, pages):
        instr = 'TOC \\o "1-3" \\h \\z \\u'
        n = len(entries)
        for i, (level, text) in enumerate(entries):
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.left_indent = Cm({1: 0.0, 2: 0.65, 3: 1.3}.get(level, 0.0))
            pf.space_after = Pt(2 if level == 1 else 1)
            pf.space_before = Pt(2 if level == 1 and i > 0 else 0)
            pf.line_spacing = 1.0
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf.tab_stops.add_tab_stop(Cm(15.9), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            if i == 0:
                run = p.add_run()
                f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
                it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
                f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
                run._r.append(f1); run._r.append(it); run._r.append(f2)
            r1 = p.add_run(text)
            set_run_font(r1, 12, bold=(level == 1))
            pg = pages[i] if i < len(pages) and pages[i] != "" else "..."
            r2 = p.add_run("\t" + str(pg))
            set_run_font(r2, 12, bold=(level == 1))
            if i == n - 1:
                fe = OxmlElement("w:fldChar"); fe.set(qn("w:fldCharType"), "end")
                p.add_run()._r.append(fe)

    def list_entries(self, items, pages):
        for i, (_, text) in enumerate(items):
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.space_after = Pt(3)
            pf.line_spacing = 1.15
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf.tab_stops.add_tab_stop(Cm(15.9), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            r1 = p.add_run(text)
            set_run_font(r1, 12)
            pg = pages[i] if i < len(pages) and pages[i] != "" else "..."
            r2 = p.add_run("\t" + str(pg))
            set_run_font(r2, 12)


# ---------------------------------------------------------------------------
# Trang bìa
# ---------------------------------------------------------------------------
def cover(r):
    d = r.doc
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    logo = os.path.join(HINH, "logo_huit.png")
    if os.path.exists(logo):
        p.add_run().add_picture(logo, width=Cm(3.6))

    def line(text, size, bold=False, italic=False, after=2):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_after = Pt(after)
        pf.space_before = Pt(0)
        pf.line_spacing = 1.15
        r = p.add_run(text)
        set_run_font(r, size, bold=bold, italic=italic)

    line("BỘ CÔNG THƯƠNG", 14)
    line("TRƯỜNG ĐẠI HỌC CÔNG THƯƠNG THÀNH PHỐ HỒ CHÍ MINH", 14)
    line("KHOA CÔNG NGHỆ THÔNG TIN", 14, after=18)
    line("BÁO CÁO ĐỒ ÁN MÔN HỌC:", 16, bold=True, after=4)
    line("CƠ SỞ DỮ LIỆU NoSQL", 18, bold=True, after=18)
    line("ĐỀ TÀI:", 14, after=4)
    line("Xây dựng ứng dụng quản lý lịch trình", 15, bold=True, after=2)
    line("sử dụng cơ sở dữ liệu NoSQL", 15, bold=True, after=24)

    def info(label, value):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.left_indent = Cm(2.8)
        pf.first_line_indent = Cm(0)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.2
        r1 = p.add_run(label)
        set_run_font(r1, 13)
        r2 = p.add_run(value)
        set_run_font(r2, 13)

    info("Giảng viên hướng dẫn:  ", "ThS. Ngô Minh Anh Thư")
    info("Sinh viên thực hiện:  ", "Lê Quang Duy — 2001230123")
    info("", "Đặng Nguyễn Minh Đăng — 2001230175")
    info("Lớp:  ", "14DHTH06")
    info("Khóa:  ", "2023 – 2027")

    for _ in range(4):
        sp = d.add_paragraph()
        sp.paragraph_format.space_after = Pt(0)
    line("Thành phố Hồ Chí Minh, tháng 12 năm 2026", 14, italic=True)


# ---------------------------------------------------------------------------
# Dựng tài liệu
# ---------------------------------------------------------------------------
def build(blocks, toc_entries, figs, tables, pages_toc, pages_fig, pages_tab, out_path):
    r = Report()
    cover(r)

    # Bìa không đánh số. Phần mục lục dùng chữ số La Mã.
    sec = r.new_section()
    r.footer_page_number(sec, "lowerRoman", 1)

    r.front_title("MỤC LỤC")
    r.toc(toc_entries, pages_toc)
    r.doc.add_page_break()

    r.front_title("DANH MỤC HÌNH VẼ")
    r.list_entries(figs, pages_fig)
    r.doc.add_page_break()

    r.front_title("DANH MỤC BẢNG BIỂU")
    r.list_entries(tables, pages_tab)

    # Thân bài: đánh số Ả Rập bắt đầu từ 1
    sec_body = r.new_section()
    r.footer_page_number(sec_body, "decimal", 1)

    first_h1 = True
    for b in blocks:
        kind = b[0]
        if kind == "h1":
            r.heading(b[1], 1, page_break=not first_h1)
            first_h1 = False
        elif kind == "h2":
            r.heading(b[1], 2)
        elif kind == "h3":
            r.heading(b[1], 3, page_break=b[1].startswith("9.3.2."))
        elif kind == "h4":
            r.heading(b[1], 4)
        elif kind == "p":
            r.para(b[1])
        elif kind == "ul":
            r.bullets(b[1])
        elif kind == "ol":
            r.bullets(b[1], numbered=True)
        elif kind == "quote":
            r.quote(b[1])
        elif kind == "code":
            r.code(b[1], b[2])
        elif kind == "image":
            path = os.path.join(DOCS, b[1])
            if not os.path.exists(path):
                path = os.path.join(ANH, os.path.basename(b[1]))
            r.figure(path, b[2])
        elif kind == "mermaid":
            png = b[3] if len(b) > 3 else None
            if png and os.path.exists(png):
                r.figure(png, b[2] or "Sơ đồ")
            else:
                r.code(b[1], "mermaid")
                r.caption(b[2] or "Sơ đồ", above=False)
        elif kind == "table":
            cap, headers, rows = b[1], b[2], b[3]
            ncol = len(headers)
            widths = choose_table_widths(headers)
            r.table(cap, headers, rows, widths=widths, font=11.0)
        elif kind == "refs":
            for k, ref in enumerate(b[1], 1):
                p = r.doc.add_paragraph()
                pf = p.paragraph_format
                pf.left_indent = Cm(0.8)
                pf.first_line_indent = Cm(-0.8)
                pf.space_after = Pt(4)
                pf.line_spacing = 1.35
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                rr = p.add_run("[%d] %s" % (k, ref))
                set_run_font(rr, 12)

    update_fields_on_open(r.doc)
    r.doc.save(out_path)
    return out_path


def to_pdf(docx_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    cmd = ["libreoffice", "--headless",
           "-env:UserInstallation=file:///tmp/lo_profile_report_%d" % os.getpid(),
           "--convert-to", "pdf", "--outdir", outdir, docx_path]
    subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=300)
    return os.path.join(outdir, os.path.splitext(os.path.basename(docx_path))[0] + ".pdf")


def extract_pages(pdf_path, toc_entries, figs, tables):
    text = subprocess.check_output(["pdftotext", "-layout", pdf_path, "-"], text=True)
    pages = text.split("\f")
    norm = [re.sub(r"\s+", " ", p).lower() for p in pages]

    front_end = 0
    for i, p in enumerate(norm):
        if "danh mục bảng biểu" in p:
            front_end = i
            break

    body_start = None
    for i in range(front_end + 1, len(norm)):
        if "chương 1. giới thiệu" in norm[i][:220]:
            body_start = i
            break
    if body_start is None:
        body_start = front_end + 1

    def find(s, start=0):
        s = re.sub(r"\s+", " ", s).lower().strip()
        for n in (60, 40, 25):
            key = s[:n]
            if not key:
                continue
            for i in range(start, len(norm)):
                if key in norm[i]:
                    return i
        return None

    def page_of(s):
        i = find(s, body_start)
        return (i - body_start + 1) if i is not None else ""

    def page_of_caption(label, text):
        i = find(text, body_start)
        if i is None:
            i = find(label + ".", body_start)
        return (i - body_start + 1) if i is not None else ""

    def page_of_heading(level, text):
        key = re.sub(r"\s+", " ", text).lower().strip()
        if level == 1:
            for i in range(body_start, len(norm)):
                if key[:50] in norm[i][:220]:
                    return i - body_start + 1
        return page_of(text)

    toc_pages = [page_of_heading(level, t) for level, t in toc_entries]
    fig_pages = [page_of_caption(label, text) for label, text in figs]
    tab_pages = [page_of_caption(label, text) for label, text in tables]
    return toc_pages, fig_pages, tab_pages


def parse_appendix(name, table_caption, heading_prefix):
    text = open(os.path.join(DOCS, name), encoding="utf-8").read().replace("  \n", "\n\n")
    blocks = parse_markdown(os.path.join(DOCS, name), text=text)
    out = []
    first_h1 = True
    caption_done = False
    heading_idx = 0
    for b in blocks:
        if b[0] == "h1" and first_h1:
            first_h1 = False
            continue
        if b[0] == "h2":
            heading_idx += 1
            b = ("h3", "%s%d. %s" % (heading_prefix, heading_idx, b[1]))
        elif b[0] == "h3":
            b = ("h3", b[1])
        if b[0] == "table" and not caption_done and not b[1]:
            b = ("table", table_caption, b[2], b[3])
            caption_done = True
        out.append(b)
    return out


def main():
    os.makedirs(TMP, exist_ok=True)
    blocks = []
    for name in CHAPTERS:
        blocks.extend(parse_markdown(os.path.join(DOCS, name)))
    blocks.append(("h1", "CHƯƠNG 9. TÀI LIỆU THAM KHẢO VÀ PHỤ LỤC"))
    blocks.append(("h2", "9.1. Tài liệu tham khảo"))
    blocks.append(("refs", REFERENCES))
    blocks.append(("h2", "9.2. Phụ lục A. Bảng minh chứng đóng góp"))
    blocks.extend(parse_appendix("bang-minh-chung.md", "Bảng 9.1. Bảng minh chứng đóng góp", "9.2."))
    blocks.append(("h2", "9.3. Phụ lục B. Kịch bản video demo"))
    blocks.extend(parse_appendix("kich-ban-video.md", "Bảng 9.2. Kịch bản video demo", "9.3."))
    blocks = render_mermaid(blocks)

    toc_entries = collect_toc(blocks)
    figs = collect_figures(blocks)
    tables = collect_tables(blocks)

    pass1 = os.path.join(TMP, "pass1.docx")
    build(blocks, toc_entries, figs, tables,
          [""] * len(toc_entries), [""] * len(figs), [""] * len(tables), pass1)
    pdf1 = to_pdf(pass1, TMP)
    pages_toc, pages_fig, pages_tab = extract_pages(pdf1, toc_entries, figs, tables)

    build(blocks, toc_entries, figs, tables, pages_toc, pages_fig, pages_tab, OUT)
    pdf2 = to_pdf(OUT, TMP)

    info = subprocess.check_output(["pdfinfo", pdf2], text=True)
    pages = re.search(r"Pages:\s+(\d+)", info)
    print("Đã tạo:", OUT)
    print("PDF:", pdf2)
    print("Số trang:", pages.group(1) if pages else "?")
    print("Số mục lục:", len(toc_entries), "hình:", len(figs), "bảng:", len(tables))
    print("Mục lục trang:", pages_toc)
    print("Hình trang:", pages_fig)
    print("Bảng trang:", pages_tab)


if __name__ == "__main__":
    main()
