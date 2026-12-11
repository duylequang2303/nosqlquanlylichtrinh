"""Tính số trang của từng mục để nhúng vào mục lục tự động.

Cách dùng: sinh .docx -> chuyển sang PDF bằng LibreOffice -> chạy script này với
đường dẫn PDF. Script đọc lại các heading trong .docx (theo đúng thứ tự xuất hiện),
dò số trang thật trong PDF rồi ghi ra tools/muc_luc.json. Lần sinh .docx kế tiếp sẽ
dùng danh sách này làm kết quả cache của field TOC.

Số trang in = chỉ số trang PDF - 1 (trang bìa không đánh số).
"""
import json
import os
import re
import subprocess
import sys
import unicodedata

import docx

HERE = os.path.dirname(os.path.abspath(__file__))
DOCX = os.path.join(HERE, "..", "Bao_Cao_Do_An_NoSQL_LeQuangDuy.docx")
OUT = os.path.join(HERE, "muc_luc.json")
OUT_HB = os.path.join(HERE, "trang_hinh_bang.json")


def norm(s):
    s = unicodedata.normalize("NFC", s)
    s = s.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


FRONT_SKIP = {"LỜI CẢM ƠN", "LỜI CAM ĐOAN", "MỤC LỤC", "DANH MỤC TỪ VIẾT TẮT", "DANH MỤC HÌNH VẼ", "DANH MỤC BẢNG BIỂU", "BẢNG PHÂN CÔNG CÔNG VIỆC"}


def read_headings():
    d = docx.Document(DOCX)
    out = []
    started = False
    for p in d.paragraphs:
        m = re.match(r"Heading (\d)", p.style.name)
        if m and p.text.strip():
            txt = p.text.strip()
            if txt in FRONT_SKIP:
                continue
            out.append((int(m.group(1)), txt))
    return out


def read_pages(pdf):
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"],
                         capture_output=True, text=True, check=True).stdout
    return txt.split("\f")


def main(pdf):
    headings = read_headings()
    pages = [norm(p) for p in read_pages(pdf)]
    print("Tong so trang PDF:", len(pages), "| So heading:", len(headings))

    body_start = 0
    for i, p in enumerate(pages):
        # trang thân bài đầu chứa đoạn mở đầu 1.1 (phân biệt với dòng liệt kê trong mục lục)
        if "một sự kiện lịch trình không chỉ" in p:
            body_start = i
            break
    print("Bat dau phan than bai tu trang PDF", body_start + 1)

    entries, pointer, missing = [], body_start, []
    for level, text in headings:
        needle = norm(text)
        found = None
        for i in range(pointer, len(pages)):
            if needle in pages[i]:
                found = i
                break
        if found is None:
            missing.append(text)
            continue
        entries.append({"level": level, "text": text, "page": found - body_start + 1})  # số trang Ả-rập của thân bài
        pointer = found

    if missing:
        print("KHONG TIM THAY:", missing)

    # --- số trang cho từng Hình / Bảng (tìm "Hình 3.1." / "Bảng 3.1." trong PDF) ---
    hb = {}
    for i, pg in enumerate(pages):
        if i < body_start:
            continue
        txt = pg
        for m in re.finditer(r"hình\s+(\d+\.\d+)\.", txt):
            hb.setdefault("H" + m.group(1), i - body_start + 1)  # số trang Ả-rập của thân bài
        for m in re.finditer(r"bảng\s+([0-9a-z]+\.\d+)\.", txt):
            hb.setdefault("B" + m.group(1).upper(), i - body_start + 1)  # số trang Ả-rập của thân bài
    with open(OUT_HB, "w", encoding="utf-8") as f:
        json.dump(hb, f, ensure_ascii=False, indent=1)
    print("Da ghi", OUT_HB, "voi", len(hb), "muc Hinh/Bang")

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"entries": entries}, f, ensure_ascii=False, indent=1)
    print("Da ghi", OUT, "voi", len(entries), "muc")
    for e in entries[:6]:
        print("   ", e["level"], e["page"], e["text"][:60])


if __name__ == "__main__":
    main(sys.argv[1])
