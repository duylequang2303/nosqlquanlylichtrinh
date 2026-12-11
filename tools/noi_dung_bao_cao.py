# -*- coding: utf-8 -*-
"""Ghép toàn bộ nội dung báo cáo theo thứ tự."""

from noi_dung_1 import chuong_1, chuong_2, chuong_3
from noi_dung_2 import chuong_4, chuong_5, chuong_6, phu_luc, tai_lieu


def write_chuong(bc):
    chuong_1(bc)
    chuong_2(bc)
    chuong_3(bc)
    chuong_4(bc)
    chuong_5(bc)
    chuong_6(bc)
    tai_lieu(bc)
    phu_luc(bc)
