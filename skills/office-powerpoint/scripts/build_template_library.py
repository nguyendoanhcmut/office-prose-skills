#!/usr/bin/env python3
"""Build and index the curated Academic & Research PPTX Template Library.

Packages:
1. `hcmut-minimal-canva.pptx` — 14-slide master archetype template cloned from the HCMUT/VNU-HCM
   reference deck (`Vận hành hệ thống MTR - CNXL CTR&KT.pdf`), complete with VNU/HCMUT logos,
   5-row illustrated agenda, 5 section dividers, Z-order `#FFF1A8` borderless bleed backdrop,
   pure-white `#D9D9D9` and `#000000` bordered tables, 2-column pros/cons, and thank-you slide.
2. `conference-oral-research.pptx` — 8-slide IEEE/ACM/NeurIPS/OSDI Structured Argument conference
   talk template (action titles, ghost-deck spine, figure-left results, booktabs table, dark sandwich).
3. Real university/professor `.pptx` templates downloaded from GitHub:
   - `rpi-asclab-research.pptx` (Rensselaer Polytechnic Institute — ASCLab Research Presentation)
   - `tu-darmstadt-es-research.pptx` (TU Darmstadt Real-Time Systems Lab — English Research Talk)
   - `aarhus-university-seminar.pptx` (Aarhus University — Academic Lecture & Seminar Deck)
   - `sjtu-thesis-defense-navy.pptx` (Shanghai Jiao Tong University — Deep Navy Thesis Defense)
   - `seu-minimal-academic.pptx` (Southeast University — Minimalist Academic Defense)
4. Generates `templates/registry.json` and `templates/CATALOG.md`.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from pptx_helpers import (  # noqa: E402
    add_bleed_backdrop,
    add_minimal_table,
    add_natural_paragraphs,
    add_pic_fit,
    audit_template_dna,
    ensure_google_fonts,
    save_pptx_safe,
    set_cell_border,
)

SKILL_DIR = SCRIPT_DIR.parent
TEMPLATES_DIR = SKILL_DIR / "templates"
HCMUT_ASSETS_DIR = TEMPLATES_DIR / "assets" / "hcmut-minimal-canva"
SCRATCH_RO_DIR = Path(r"~/.gemini\antigravity\scratch\ro_household_presentation")


def copy_hcmut_assets() -> None:
    """Copy extracted HCMUT template assets into `templates/assets/hcmut-minimal-canva/`."""
    HCMUT_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    src_tpl = SCRATCH_RO_DIR / "assets" / "template"
    src_vis = SCRATCH_RO_DIR / "assets" / "slides_clean"

    if src_tpl.exists():
        for png in src_tpl.glob("*.png"):
            shutil.copy2(str(png), str(HCMUT_ASSETS_DIR / png.name))

    # Also copy or synthesize clean placeholder visuals for the master template
    sample_map = {
        "sample_photo.jpg": src_vis / "v04_pipe_clean.jpg",
        "sample_equipment.png": src_vis / "v07_ro_unit.png",
        "sample_schematic.png": src_vis / "v12_ro_schematic.png",
        "sample_diagram.png": src_vis / "v15_ro_membrane_visual.png",
    }
    for dest_name, src_file in sample_map.items():
        dest_path = HCMUT_ASSETS_DIR / dest_name
        if src_file.is_file():
            shutil.copy2(str(src_file), str(dest_path))
        elif not dest_path.exists():
            img = Image.new("RGB", (800, 600), color=(240, 246, 252))
            draw = ImageDraw.Draw(img)
            draw.rectangle([10, 10, 790, 590], outline=(0, 74, 173), width=3)
            img.save(str(dest_path))


def _add_named_textbox(
    slide,
    name: str,
    x_pt: float,
    y_pt: float,
    w_pt: float,
    h_pt: float,
    text: str,
    size_pt: float = 28.0,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = RGBColor(0, 0, 0),
    align=PP_ALIGN.LEFT,
    v_anchor=MSO_ANCHOR.TOP,
    font_name: str = "Cabin",
):
    tb = slide.shapes.add_textbox(Pt(x_pt), Pt(y_pt), Pt(w_pt), Pt(h_pt))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = v_anchor
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size_pt)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def build_hcmut_minimal_canva_template() -> Path:
    """Build the 14-slide `hcmut-minimal-canva.pptx` master template."""
    copy_hcmut_assets()
    ensure_google_fonts(["Cabin", "Calistoga"])

    prs = Presentation()
    prs.slide_width = Pt(1440)   # 20.0 in (16:9 widescreen, exact reference PDF coordinate system)
    prs.slide_height = Pt(810)   # 11.25 in
    blank = prs.slide_layouts[6]

    C_DARK_BLUE = RGBColor(0x00, 0x4A, 0xAD)
    C_NAVY_SUB = RGBColor(0x2A, 0x4C, 0x9B)
    C_AGENDA_RED = RGBColor(0xFB, 0x0C, 0x37)
    C_RED = RGBColor(0xF6, 0x12, 0x12)
    C_LIGHT_BLUE = RGBColor(0x38, 0xB6, 0xFF)
    C_BLACK = RGBColor(0x00, 0x00, 0x00)
    C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)

    # 1. Cover Slide (archetype: cover)
    s1 = prs.slides.add_slide(blank)
    logos_p = HCMUT_ASSETS_DIR / "logos_top.png"
    if logos_p.is_file():
        pic = s1.shapes.add_picture(str(logos_p), Pt(460), Pt(15), Pt(500), Pt(150))
        pic.name = "tpl_logos"
    _add_named_textbox(s1, "tpl_univ_top", 200, 176, 1040, 42, "VIETNAM NATIONAL UNIVERSITY HO CHI MINH", 31.8, False, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s1, "tpl_univ_sub", 200, 220, 1040, 42, "HO CHI MINH CITY UNIVERSITY OF TECHNOLOGY", 31.8, False, False, C_BLACK, PP_ALIGN.CENTER)
    banner_p = HCMUT_ASSETS_DIR / "title_banner_bg.png"
    if banner_p.is_file():
        b_pic = s1.shapes.add_picture(str(banner_p), Pt(0), Pt(300), Pt(1440), Pt(175))
        b_pic.name = "tpl_banner_bg"
    _add_named_textbox(s1, "tpl_course_title", 80, 315, 1280, 62, "TÊN HỌC PHẦN / CHUYÊN ĐỀ NGHIÊN CỨU", 46, True, True, C_DARK_BLUE, PP_ALIGN.CENTER)
    _add_named_textbox(s1, "tpl_title", 60, 392, 1320, 62, "TÊN ĐỀ TÀI THUYẾT TRÌNH KHOA HỌC KỸ THUẬT", 40, True, True, C_DARK_BLUE, PP_ALIGN.CENTER)
    _add_named_textbox(s1, "tpl_students", 360, 494, 340, 170, "Group 1 - Students:\nSinh viên thực hiện 1\nSinh viên thực hiện 2\nSinh viên thực hiện 3", 27, False, False, C_BLACK, PP_ALIGN.LEFT)
    _add_named_textbox(s1, "tpl_lecturer", 695, 494, 560, 60, "LECTURER: PGS.TS. Giảng viên hướng dẫn", 27, True, False, C_BLACK, PP_ALIGN.LEFT)
    _add_named_textbox(s1, "tpl_date", 450, 745, 540, 40, "Ho Chi Minh City, October 2026", 27, False, False, C_BLACK, PP_ALIGN.CENTER)

    # 2. Agenda Slide (archetype: agenda)
    s2 = prs.slides.add_slide(blank)
    _add_named_textbox(s2, "tpl_title", 420, 12, 600, 65, "NỘI DUNG", 50, True, False, C_AGENDA_RED, PP_ALIGN.CENTER)
    agenda_coords = [
        (1, 317.9, 78.7, 833.4, 120.7, "Đặt vấn đề và mục tiêu nghiên cứu"),
        (2, 317.9, 200.9, 833.4, 120.7, "Tổng quan cơ sở lý thuyết và điều kiện biên"),
        (3, 317.9, 323.1, 839.3, 120.7, "Cấu tạo và nguyên lý vận hành hệ thống"),
        (4, 317.9, 445.3, 833.4, 120.7, "Đánh giá hiệu quả kỹ thuật và kinh tế"),
        (5, 323.8, 567.5, 833.4, 120.7, "Kết luận và kiến nghị triển khai"),
    ]
    for idx, rx, ry, rw, rh, label in agenda_coords:
        row_img = HCMUT_ASSETS_DIR / f"agenda_row_{idx}.png"
        if row_img.is_file():
            s2.shapes.add_picture(str(row_img), Pt(rx), Pt(ry), Pt(rw), Pt(rh)).name = f"tpl_agenda_bg_{idx}"
        _add_named_textbox(s2, f"tpl_agenda_{idx}", rx + 125, ry + 28, rw - 135, 65, label, 35, False, False, C_WHITE, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    _add_named_textbox(s2, "tpl_pagenum", 1330, 742, 70, 34, "2", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 3. Section Divider 1 (archetype: section_divider)
    s3 = prs.slides.add_slide(blank)
    sec1_img = HCMUT_ASSETS_DIR / "section_bg_1.png"
    if sec1_img.is_file():
        s3.shapes.add_picture(str(sec1_img), Pt(0), Pt(0), Pt(1440), Pt(810)).name = "tpl_section_bg"
    _add_named_textbox(s3, "tpl_title", 430, 195, 930, 390, "Đặt vấn đề và\nmục tiêu nghiên cứu", 88, True, False, C_DARK_BLUE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    _add_named_textbox(s3, "tpl_pagenum", 1330, 742, 70, 34, "3", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 4. Page 12 Signature Z-Order Bleed Backdrop + Top-Right Overlapping Photo (archetype: bleed_split_photo)
    s4 = prs.slides.add_slide(blank)
    _add_named_textbox(s4, "tpl_title", 60, 8, 1320, 54, "1. ĐẶT VẤN ĐỀ VÀ MỤC TIÊU NGHIÊN CỨU", 38, True, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s4, "tpl_subtitle", 62, 68, 1316, 48, "1.1. Thực trạng hệ thống và tính cấp thiết của đề tài", 32, True, False, C_LIGHT_BLUE, PP_ALIGN.LEFT)
    add_bleed_backdrop(s4, x_pt=125.9, y_top_pt=482.0, w_pt=1166.5, slide_height_pt=810.0, bleed_bottom_pt=50.0, fill_hex="FFF1A8", radius=0.14, send_back=False)
    sample_photo = HCMUT_ASSETS_DIR / "sample_photo.jpg"
    if sample_photo.is_file():
        pic4 = s4.shapes.add_picture(str(sample_photo), Pt(810), Pt(105), Pt(565), Pt(405))
        pic4.name = "tpl_photo"
    body4 = add_natural_paragraphs(s4, 58, 122, 725, 355, [
        ("sub_bold", "Các thông số đầu vào và vấn đề kỹ thuật cần giải quyết:"),
        ("bullet", "Luận điểm phân tích thực trạng thứ nhất với số liệu định lượng cụ thể tại hiện trường."),
        ("bullet", "Luận điểm phân tích thứ hai trình bày bằng font Cabin Regular tự nhiên, không bôi đậm đầu dòng."),
        ("bullet", "Luận điểm phân tích thứ ba làm rõ giới hạn của phương pháp xử lý truyền thống."),
    ], font_name="Cabin", default_size_pt=25.0)
    body4.name = "tpl_body"
    bleed_tb4 = add_natural_paragraphs(s4, 155, 512, 1110, 275, [
        ("bullet", "Điểm nhấn kỹ thuật 1 (trong nền vàng #FFF1A8 không viền): Tóm tắt nguyên nhân cốt lõi hoặc yêu cầu thiết kế."),
        ("bullet", "Điểm nhấn kỹ thuật 2: Đề xuất giải pháp công nghệ đáp ứng quy chuẩn kỹ thuật quốc gia."),
    ], font_name="Cabin", default_size_pt=24.5)
    bleed_tb4.name = "tpl_bleed_text"
    _add_named_textbox(s4, "tpl_pagenum", 1330, 742, 70, 34, "4", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 5. Page 22 Pure-White Card-Free Academic Hierarchy (archetype: pure_white_narrative)
    s5 = prs.slides.add_slide(blank)
    _add_named_textbox(s5, "tpl_title", 60, 8, 1320, 54, "1. ĐẶT VẤN ĐỀ VÀ MỤC TIÊU NGHIÊN CỨU", 38, True, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s5, "tpl_subtitle", 62, 68, 1316, 48, "1.2. Mục tiêu và phạm vi nghiên cứu của đề tài", 32, True, False, C_RED, PP_ALIGN.LEFT)
    body5 = add_natural_paragraphs(s5, 65, 130, 1310, 600, [
        ("lead_navy", "Nội dung nghiên cứu tập trung vào 3 mục tiêu chính:"),
        {"runs": [{"text": "•  Mục tiêu 1: ", "bold": True, "size": 26}, {"text": "Khảo sát quy mô công suất, điều kiện biên lắp đặt và tính toán chi phí sản xuất thực tế.", "bold": False, "size": 26}]},
        {"runs": [{"text": "•  Mục tiêu 2: ", "bold": True, "size": 26}, {"text": "Phân tích cấu tạo vật liệu và cơ chế lý – hóa của từng bậc xử lý trong dây chuyền công nghệ.", "bold": False, "size": 26}]},
        {"runs": [{"text": "•  Mục tiêu 3: ", "bold": True, "size": 26}, {"text": "Xây dựng quy trình vận hành tự động, lịch bảo trì định kỳ và đối sánh hiệu quả công nghệ.", "bold": False, "size": 26}]},
        ("lead_navy", "Chú ý: Toàn bộ bố cục đặt trực tiếp trên nền trắng tinh khiết (#FFFFFF), không dùng hộp thẻ card AI."),
    ], font_name="Cabin", default_size_pt=26.0, space_after_pt=12.0)
    body5.name = "tpl_body"
    _add_named_textbox(s5, "tpl_pagenum", 1330, 742, 70, 34, "5", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 6. Section Divider 2 (archetype: section_2)
    s6 = prs.slides.add_slide(blank)
    sec2_img = HCMUT_ASSETS_DIR / "section_bg_2.png"
    if sec2_img.is_file():
        s6.shapes.add_picture(str(sec2_img), Pt(0), Pt(0), Pt(1440), Pt(810)).name = "tpl_section_bg"
    _add_named_textbox(s6, "tpl_title", 430, 195, 930, 390, "Điều kiện vận hành\nvà thông số thiết kế", 84, True, False, C_DARK_BLUE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    _add_named_textbox(s6, "tpl_pagenum", 1330, 742, 70, 34, "6", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 7. Page 4 Left Equipment Photo + Right Minimalist White Table (archetype: photo_plus_white_table)
    s7 = prs.slides.add_slide(blank)
    _add_named_textbox(s7, "tpl_title", 60, 8, 1320, 54, "2. ĐIỀU KIỆN VẬN HÀNH VÀ THÔNG SỐ THIẾT KẾ", 38, True, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s7, "tpl_subtitle", 62, 68, 1316, 48, "2.1. Thông số kỹ thuật định mức và quy mô thiết bị", 32, True, False, C_RED, PP_ALIGN.LEFT)
    equip_img = HCMUT_ASSETS_DIR / "sample_equipment.png"
    if equip_img.is_file():
        pic7 = add_pic_fit(s7, equip_img, 65, 135, 500, 580)
        if pic7:
            pic7.name = "tpl_photo"
    tbl7 = add_minimal_table(
        s7, 590, 130, 790, 590,
        ["Thông số kỹ thuật", "Giá trị tiêu chuẩn", "Ý nghĩa thiết kế và vận hành"],
        [
            ["Công suất định mức", "10 – 20 Lít/giờ", "Đáp ứng nhu cầu sử dụng liên tục tại điểm tiêu thụ."],
            ["Áp suất làm việc", "4.8 – 6.9 bar", "Duy trì động lực tách màng vượt áp suất thẩm thấu."],
            ["Hiệu suất thu hồi", "35 – 50%", "Tối ưu giữa lưu lượng dòng thấm và tuổi thọ màng lọc."],
            ["Công suất điện", "24VDC – 30 W", "An toàn điện áp thấp và tiết kiệm năng lượng vận hành."],
        ],
        col_widths_pt=[220, 200, 370],
        font_name="Cabin",
        header_size_pt=21.0,
        body_size_pt=19.5,
        border_hex="D9D9D9",
    )
    tbl7.name = "tpl_table"
    _add_named_textbox(s7, "tpl_pagenum", 1330, 742, 70, 34, "7", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 8. Page 30 Full-Width Minimal White Table + Bottom Summary Note (archetype: white_table_with_note)
    s8 = prs.slides.add_slide(blank)
    _add_named_textbox(s8, "tpl_title", 60, 8, 1320, 54, "2. ĐIỀU KIỆN VẬN HÀNH VÀ THÔNG SỐ THIẾT KẾ", 38, True, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s8, "tpl_subtitle", 62, 68, 1316, 48, "2.2. Bảng đối chiếu tiêu chuẩn chất lượng đầu ra", 32, True, False, C_RED, PP_ALIGN.CENTER)
    tbl8 = add_minimal_table(
        s8, 65, 128, 1310, 495,
        ["Chỉ tiêu đánh giá", "Quy chuẩn cơ sở", "Quy chuẩn đầu ra", "Kết quả thực nghiệm tại hệ thống"],
        [
            ["1. Độ đục (NTU)", "<= 2.0 NTU", "Trong suốt", "< 0.1 NTU (Hiệu suất tách hạt keo lơ lửng đạt 99.9%)."],
            ["2. Tổng chất rắn hòa tan", "<= 1.000 mg/L", "<= 500 mg/L", "15 – 35 mg/L sau bậc tái khoáng kiểm soát."],
            ["3. Kim loại nặng (As, Pb)", "<= 0.01 mg/L", "<= 0.01 mg/L", "Hiệu suất khử ion hóa trị II, III đạt 97 – 99.5%."],
            ["4. Vi sinh (E. coli)", "< 1 CFU/100mL", "0 CFU/250mL", "0 CFU/250mL (Bảo vệ kép bằng màng bán thấm và UV-C)."],
        ],
        col_widths_pt=[280, 230, 230, 570],
        font_name="Cabin",
        header_size_pt=21.0,
        body_size_pt=19.5,
        border_hex="D9D9D9",
    )
    tbl8.name = "tpl_table"
    _add_named_textbox(
        s8, "tpl_note", 65, 640, 1310, 85,
        "Nhận xét tổng hợp: Bảng dữ liệu sử dụng nền trắng tinh khiết (#FFFFFF) cho cả tiêu đề và nội dung, viền mảnh #D9D9D9 chuẩn học thuật.",
        25.0, True, False, C_NAVY_SUB, PP_ALIGN.LEFT,
    )
    _add_named_textbox(s8, "tpl_pagenum", 1330, 742, 70, 34, "8", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 9. Section Divider 3 (archetype: section_3)
    s9 = prs.slides.add_slide(blank)
    sec3_img = HCMUT_ASSETS_DIR / "section_bg_3.png"
    if sec3_img.is_file():
        s9.shapes.add_picture(str(sec3_img), Pt(0), Pt(0), Pt(1440), Pt(810)).name = "tpl_section_bg"
    _add_named_textbox(s9, "tpl_title", 430, 195, 930, 390, "Cấu tạo và nguyên lý\nhệ thống công nghệ", 86, True, False, C_DARK_BLUE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    _add_named_textbox(s9, "tpl_pagenum", 1330, 742, 70, 34, "9", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 10. Page 7 Full-Canvas Technical Schematic (archetype: full_schematic)
    s10 = prs.slides.add_slide(blank)
    _add_named_textbox(s10, "tpl_title", 60, 8, 1320, 54, "3. CẤU TẠO VÀ NGUYÊN LÝ HOẠT ĐỘNG HỆ THỐNG", 38, True, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s10, "tpl_subtitle", 62, 68, 1316, 48, "3.1. Sơ đồ cấu trúc tổng thể dây chuyền công nghệ", 32, True, False, C_RED, PP_ALIGN.CENTER)
    schem_img = HCMUT_ASSETS_DIR / "sample_schematic.png"
    if schem_img.is_file():
        pic10 = add_pic_fit(s10, schem_img, 50, 120, 1340, 620)
        if pic10:
            pic10.name = "tpl_photo"
    _add_named_textbox(s10, "tpl_pagenum", 1330, 742, 70, 34, "10", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 11. Page 18 Split Text Analysis + Right Technical Diagram (archetype: split_text_diagram)
    s11 = prs.slides.add_slide(blank)
    _add_named_textbox(s11, "tpl_title", 60, 8, 1320, 54, "3. CẤU TẠO VÀ NGUYÊN LÝ HOẠT ĐỘNG HỆ THỐNG", 38, True, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s11, "tpl_subtitle", 62, 68, 1316, 48, "3.2. Phân tích cấu tạo vật liệu và cơ chế hoạt động thành phần", 32, True, False, C_RED, PP_ALIGN.LEFT)
    body11 = add_natural_paragraphs(s11, 62, 125, 640, 610, [
        ("lead_navy", "Cấu tạo và vật liệu chế tạo:"),
        ("bullet", "Mô tả chi tiết lớp vật liệu chức năng thứ nhất cùng kích thước hình học đặc trưng."),
        ("bullet", "Mô tả lớp vật liệu đệm chịu áp và kết cấu mô-đun dòng chảy bên trong thiết bị."),
        ("lead_navy", "Cơ chế lý – hóa và mục tiêu xử lý:"),
        ("bullet", "Phân tích phương trình động học hoặc cơ chế sàng phân tử / hấp phụ bề mặt."),
        ("bullet", "Chỉ rõ hiệu suất tách lọc (%) và vai trò bảo vệ các công đoạn phía sau."),
    ], font_name="Cabin", default_size_pt=23.5, space_after_pt=8.0)
    body11.name = "tpl_body"
    diag_img = HCMUT_ASSETS_DIR / "sample_diagram.png"
    if diag_img.is_file():
        pic11 = add_pic_fit(s11, diag_img, 720, 125, 660, 600)
        if pic11:
            pic11.name = "tpl_photo"
    _add_named_textbox(s11, "tpl_pagenum", 1330, 742, 70, 34, "11", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 12. Page 25 Crisp Black-Bordered Diagnostic Matrix (archetype: black_bordered_table)
    s12 = prs.slides.add_slide(blank)
    _add_named_textbox(s12, "tpl_title", 60, 8, 1320, 54, "3. CẤU TẠO VÀ NGUYÊN LÝ HOẠT ĐỘNG HỆ THỐNG", 38, True, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s12, "tpl_subtitle", 62, 68, 1316, 48, "3.3. Chẩn đoán sự cố thường gặp và biện pháp khắc phục", 32, True, False, C_RED, PP_ALIGN.LEFT)
    tbl12 = add_minimal_table(
        s12, 65, 130, 1310, 595,
        ["Hiện tượng / Sự cố", "Nguyên nhân kỹ thuật", "Biện pháp kiểm tra và khắc phục"],
        [
            ["1. Áp suất vận hành suy giảm", "• Tắc nghẽn tầng lọc tiền xử lý.\n• Suy giảm hiệu suất bơm cao áp.", "• Kiểm tra độ chênh áp qua từng cấp lọc.\n• Thay thế vật liệu lọc định kỳ."],
            ["2. Chất lượng đầu ra biến động", "• Rò rỉ gioăng làm kín mô-đun.\n• Vật liệu hấp phụ đạt trạng thái bão hòa.", "• Đo kiểm chỉ số dẫn điện / TDS trực tuyến.\n• Hoàn nguyên hoặc thay mới lõi chức năng."],
            ["3. Hệ thống đóng ngắt liên tục", "• Sai lệch ngưỡng rơ-le áp suất.\n• Mất áp suất đệm khí nén tại bình tích áp.", "• Hiệu chuẩn lại tiếp điểm công tắc áp suất.\n• Bơm bổ sung khí nén đạt 0.4 – 0.5 bar."],
        ],
        col_widths_pt=[310, 500, 500],
        font_name="Cabin",
        header_size_pt=22.5,
        body_size_pt=19.8,
        border_hex="000000",
        border_width_pt=1.5,
    )
    tbl12.name = "tpl_table"
    _add_named_textbox(s12, "tpl_pagenum", 1330, 742, 70, 34, "12", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 13. Page 28 Pure-White 2-Column Comparison (archetype: two_col_pros_cons)
    s13 = prs.slides.add_slide(blank)
    _add_named_textbox(s13, "tpl_title", 60, 8, 1320, 54, "4. ĐÁNH GIÁ HIỆU QUẢ CÔNG NGHỆ", 38, True, False, C_BLACK, PP_ALIGN.CENTER)
    _add_named_textbox(s13, "tpl_left_header", 70, 95, 620, 48, "Ưu điểm", 34, True, False, C_RED, PP_ALIGN.CENTER)
    left13 = add_natural_paragraphs(s13, 65, 155, 630, 560, [
        ("bullet", "Hiệu suất xử lý vượt trội, đáp ứng các tiêu chuẩn chất lượng khắt khe nhất."),
        ("bullet", "Thích ứng linh hoạt với sự biến động của chất lượng nguồn đầu vào."),
        ("bullet", "Cơ chế vận hành tự động hóa hoàn toàn, chi phí vận hành trên mỗi đơn vị sản phẩm thấp."),
    ], font_name="Cabin", default_size_pt=25.0, space_after_pt=12.0)
    left13.name = "tpl_left_body"

    _add_named_textbox(s13, "tpl_right_header", 750, 95, 620, 48, "Nhược điểm", 34, True, False, C_RED, PP_ALIGN.CENTER)
    right13 = add_natural_paragraphs(s13, 745, 155, 630, 560, [
        ("bullet", "Phát sinh dòng xả đậm đặc cần có phương án thu hồi hoặc tái sử dụng hợp lý."),
        ("bullet", "Phụ thuộc vào nguồn cấp điện động lực cho bơm cao áp và van điều khiển."),
        ("bullet", "Đòi hỏi tuân thủ nghiêm ngặt chu kỳ bảo trì định kỳ các cấp tiền xử lý."),
    ], font_name="Cabin", default_size_pt=25.0, space_after_pt=12.0)
    right13.name = "tpl_right_body"
    _add_named_textbox(s13, "tpl_pagenum", 1330, 742, 70, 34, "13", 20, True, False, C_BLACK, PP_ALIGN.RIGHT)

    # 14. Page 32 Thank You Slide (archetype: thank_you)
    s14 = prs.slides.add_slide(blank)
    ty_img = HCMUT_ASSETS_DIR / "thank_you_slide.png"
    if ty_img.is_file():
        s14.shapes.add_picture(str(ty_img), Pt(0), Pt(0), Pt(1440), Pt(810)).name = "tpl_thank_you_bg"

    out_path = TEMPLATES_DIR / "hcmut-minimal-canva.pptx"
    save_pptx_safe(prs, out_path)
    return out_path


def build_conference_oral_template() -> Path:
    """Build `conference-oral-research.pptx` (IEEE/ACM/NeurIPS/OSDI Structured Argument template)."""
    ensure_google_fonts(["Cabin", "Source Sans 3"])
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    C_NAVY = RGBColor(0x00, 0x33, 0x66)
    C_ACCENT = RGBColor(0xCC, 0x00, 0x00)
    C_BODY = RGBColor(0x1E, 0x29, 0x3B)
    C_MUTED = RGBColor(0x64, 0x74, 0x8B)
    C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)

    # Slide 1: Dark Sandwich Cover
    s1 = prs.slides.add_slide(blank)
    bg1 = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    bg1.fill.solid()
    bg1.fill.fore_color.rgb = C_NAVY
    bg1.line.fill.background()
    bg1.name = "Slide Backdrop"
    _add_named_textbox(s1, "tpl_title", 65, 130, 820, 140, "Paper Title: Assertive Statement of Core Research Contribution", 34, True, False, C_WHITE, PP_ALIGN.LEFT, font_name="Cabin")
    _add_named_textbox(s1, "tpl_subtitle", 65, 280, 820, 50, "Conference Venue (OSDI / NeurIPS / IEEE) • Oral Session", 20, False, False, RGBColor(0x93, 0xC5, 0xFD), PP_ALIGN.LEFT, font_name="Cabin")
    _add_named_textbox(s1, "tpl_authors", 65, 360, 820, 80, "First Author¹, Second Author¹, Senior Author²\n¹University Research Lab   ²Institute of Technology", 18, False, False, C_WHITE, PP_ALIGN.LEFT, font_name="Cabin")

    # Slide 2: Context & Gap (Action Title + Natural Bullets + Citation Footer)
    s2 = prs.slides.add_slide(blank)
    _add_named_textbox(s2, "tpl_title", 50, 28, 860, 55, "Existing systems incur 3.4x tail-latency overhead under skewed workloads", 26, True, False, C_NAVY, PP_ALIGN.LEFT, font_name="Cabin")
    add_natural_paragraphs(s2, 50, 105, 860, 360, [
        ("lead_navy", "1. Key Bottleneck in Prior Architectures:"),
        ("bullet", "Static partitioning fails when dynamic request skew exceeds 15% of cluster capacity."),
        ("bullet", "Cross-node coordination introduces 42 ms synchronization stalls per epoch."),
        ("lead_red", "2. Key Insight of Our Approach:"),
        ("bullet", "Decoupling metadata consensus from data-plane forwarding eliminates lock contention."),
    ], font_name="Cabin", default_size_pt=20.0).name = "tpl_body"
    _add_named_textbox(s2, "tpl_citation", 50, 495, 860, 28, "Source: Benchmark evaluation across 128 production traces [Smith et al., SOSP 2025]", 13, False, True, C_MUTED, PP_ALIGN.LEFT, font_name="Cabin")

    # Slide 3: Methodology / System Architecture (2-Column)
    s3 = prs.slides.add_slide(blank)
    _add_named_textbox(s3, "tpl_title", 50, 28, 860, 55, "Two-phase adaptive routing bounds worst-case queue depth within O(log N)", 26, True, False, C_NAVY, PP_ALIGN.LEFT, font_name="Cabin")
    add_natural_paragraphs(s3, 50, 105, 415, 380, [
        ("lead_navy", "Phase 1: Local Telemetry Probe"),
        ("bullet", "Samples queue occupancy every 100 µs using zero-copy ring buffers."),
        ("bullet", "Piggybacks load gradients onto existing ACK packets."),
    ], font_name="Cabin", default_size_pt=19.5).name = "tpl_left_body"
    add_natural_paragraphs(s3, 495, 105, 415, 380, [
        ("lead_red", "Phase 2: Speculative Rebalancing"),
        ("bullet", "Redirects bursty flows to underutilized replicas in a single round-trip."),
        ("bullet", "Preserves strict serializability via epoch-stamped version vectors."),
    ], font_name="Cabin", default_size_pt=19.5).name = "tpl_right_body"

    # Slide 4: Quantitative Results (Minimal White Table + Callout)
    s4 = prs.slides.add_slide(blank)
    _add_named_textbox(s4, "tpl_title", 50, 28, 860, 55, "Proposed system reduces P99 latency by 68% while improving throughput by 2.4x", 25, True, False, C_NAVY, PP_ALIGN.LEFT, font_name="Cabin")
    tbl4 = add_minimal_table(
        s4, 50, 105, 860, 310,
        ["System Baseline", "Throughput (k req/s)", "Median Latency (ms)", "P99 Tail Latency (ms)", "Memory Overhead"],
        [
            ["Baseline-Static (SOSP '23)", "142.0", "4.8 ms", "89.4 ms", "1.00x"],
            ["Chord-Replicated (OSDI '24)", "198.5", "3.9 ms", "61.2 ms", "1.35x"],
            ["Our System (Adaptive)", "341.2 (2.4x)", "1.9 ms", "28.5 ms (-68%)", "1.04x"],
        ],
        col_widths_pt=[230, 165, 165, 175, 125],
        font_name="Cabin",
        header_size_pt=16.5,
        body_size_pt=15.5,
        border_hex="D9D9D9",
    )
    tbl4.name = "tpl_table"
    _add_named_textbox(s4, "tpl_note", 50, 440, 860, 50, "Key Takeaway: Gains hold across Zipfian skew parameters alpha = 0.6 to 1.4 without extra memory.", 18, True, False, C_ACCENT, PP_ALIGN.LEFT, font_name="Cabin")

    # Slide 5: Dark Sandwich Conclusions (stays up during Q&A)
    s5 = prs.slides.add_slide(blank)
    bg5 = s5.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    bg5.fill.solid()
    bg5.fill.fore_color.rgb = C_NAVY
    bg5.line.fill.background()
    bg5.name = "Slide Backdrop"
    _add_named_textbox(s5, "tpl_title", 65, 60, 820, 50, "CONCLUSIONS & OPEN ARTIFACTS", 24, True, False, RGBColor(0x93, 0xC5, 0xFD), PP_ALIGN.LEFT, font_name="Cabin")
    _add_named_textbox(
        s5, "tpl_body", 65, 135, 820, 290,
        "1. Problem: Skewed workloads cause severe synchronization stalls in static engines.\n\n"
        "2. Method: Two-phase adaptive routing decouples telemetry probing from data forwarding.\n\n"
        "3. Results: 2.4x higher throughput and 68% lower P99 latency across 128 production workloads.",
        21, False, False, C_WHITE, PP_ALIGN.LEFT, font_name="Cabin"
    )
    _add_named_textbox(s5, "tpl_footer", 65, 465, 820, 40, "Code & Reproducibility Artifact: github.com/org/project  |  Contact: author@university.edu", 16, True, False, RGBColor(0xFF, 0xF1, 0xA8), PP_ALIGN.LEFT, font_name="Cabin")

    out_path = TEMPLATES_DIR / "conference-oral-research.pptx"
    save_pptx_safe(prs, out_path)
    return out_path


TEMPLATE_METADATA: List[Dict[str, Any]] = [
    {
        "id": "hcmut-minimal-canva",
        "name": "HCMUT / VNU-HCM Minimalist Canva Academic Template",
        "file": "hcmut-minimal-canva.pptx",
        "origin": "Cloned from Vận hành hệ thống MTR - CNXL CTR&KT.pdf (VNU-HCM / HCMUT)",
        "recommended_for": [
            "Đồ án môn học / Khóa luận tốt nghiệp ĐH Bách Khoa TP.HCM (HCMUT - VNU-HCM)",
            "Báo cáo chuyên đề kỹ thuật, môi trường, hóa học, cơ khí, điện - điện tử",
            "Thuyết trình học thuật tiếng Việt cần bố cục Canva mềm mại, không dùng card AI",
        ],
        "highlights": [
            "Trang bìa chuẩn ĐHQG TP.HCM - ĐH Bách Khoa (logos_top.png + banner nghiêng xanh đậm #004AAD)",
            "Trang Nội dung 5 hàng minh họa + 5 trang chuyển chương (Section Dividers)",
            "Bố cục đặc trưng Trang 12: Khối nền vàng nhạt #FFF1A8 bo góc KHÔNG VIỀN nằm dưới Z-order, tràn mép dưới, ảnh chụp đè lên góc trên bên phải",
            "Bảng dữ liệu trắng tinh khiết (#FFFFFF toàn bộ ô), chữ Cabin đen, viền mảnh #D9D9D9 hoặc #000000",
        ],
        "archetypes": {
            "cover": 1,
            "agenda": 2,
            "section_1": 3,
            "bleed_split_photo": 4,
            "pure_white_narrative": 5,
            "section_2": 6,
            "photo_plus_white_table": 7,
            "white_table_with_note": 8,
            "section_3": 9,
            "full_schematic": 10,
            "split_text_diagram": 11,
            "black_bordered_table": 12,
            "two_col_pros_cons": 13,
            "thank_you": 14,
        },
    },
    {
        "id": "conference-oral-research",
        "name": "IEEE / NeurIPS / OSDI Structured Argument Conference Talk",
        "file": "conference-oral-research.pptx",
        "origin": "Adapted from orchestra-research/ai-research-skills & academic-slide-package Structured Argument standard",
        "recommended_for": [
            "International conference oral talks (IEEE, ACM, NeurIPS, ICML, OSDI, SOSP)",
            "English research seminars and quantitative paper defenses",
        ],
        "highlights": [
            "Dark-Sandwich visual framing (Navy cover & conclusion slide that stays up during Q&A)",
            "Action-title spine (complete sentence titles stating the quantitative takeaway)",
            "Pure-white minimal booktabs data table + citation footers",
        ],
        "archetypes": {
            "cover": 1,
            "context_gap": 2,
            "methodology_two_col": 3,
            "results_table": 4,
            "conclusions_qa": 5,
        },
    },
    {
        "id": "rpi-asclab-research",
        "name": "RPI ASCLab University Research Presentation Template",
        "file": "rpi-asclab-research.pptx",
        "origin": "GitHub: asclab-rpi/lab-templates (Rensselaer Polytechnic Institute — Prof. Sandeep Singh Lab)",
        "recommended_for": [
            "Engineering & physical sciences lab seminars, graduate research updates, technical reports",
        ],
        "highlights": [
            "8-slide structured research flow: Title, Outline, Motivation, Background, Methodology, Results, Conclusion, Thank You",
            "Clean university lab footer and structured figure/plot placeholders",
        ],
        "archetypes": {
            "cover": 1,
            "outline": 2,
            "motivation": 3,
            "background": 4,
            "methodology": 5,
            "results": 6,
            "conclusion": 7,
            "thank_you": 8,
        },
    },
    {
        "id": "tu-darmstadt-es-research",
        "name": "TU Darmstadt Real-Time Systems Lab Template (16:9 English)",
        "file": "tu-darmstadt-es-research.pptx",
        "origin": "GitHub: Echtzeitsysteme/slide-templates (TU Darmstadt Corporate Design)",
        "recommended_for": [
            "European university thesis defenses, computer science & systems engineering talks",
        ],
        "highlights": [
            "Crisp German academic typographic grid with clean header/footer rules",
            "Pre-configured slide layouts in Slide Master for rapid native cloning",
        ],
        "archetypes": {
            "cover": 1,
            "content": 2,
        },
    },
    {
        "id": "aarhus-university-seminar",
        "name": "Aarhus University Official Academic Lecture & Seminar Deck",
        "file": "aarhus-university-seminar.pptx",
        "origin": "GitHub: NicklasVraa/AU-LibreOffice-Templates (Aarhus University Style Guidelines)",
        "recommended_for": [
            "University lectures, multi-part academic seminars, and European faculty presentations",
        ],
        "highlights": [
            "10 curated academic slide layouts including section dividers, 2-column comparisons, and figure showcases",
            "Minimalist Nordic academic blue/white palette",
        ],
        "archetypes": {
            "cover": 1,
            "section": 2,
            "content": 3,
            "two_column": 4,
            "figure": 5,
        },
    },
    {
        "id": "sjtu-thesis-defense-navy",
        "name": "Shanghai Jiao Tong University (SJTU) Deep Navy Thesis Defense",
        "file": "sjtu-thesis-defense-navy.pptx",
        "origin": "GitHub: 42shy6wt7y-hash/sjtu-proposal-defense-ppt-template",
        "recommended_for": [
            "Thesis proposal defenses, dissertation defenses, and structured milestone reviews (16 slides)",
        ],
        "highlights": [
            "Complete 16-slide academic defense progression: Cover, Outline, Background, Literature Review, Objectives, Methodology, Feasibility, Schedule, Expected Contributions, Thank You",
            "Refined deep-navy academic visual hierarchy",
        ],
        "archetypes": {
            "cover": 1,
            "agenda": 2,
            "section": 3,
            "background": 4,
            "literature_review": 6,
            "methodology": 10,
            "schedule": 13,
            "thank_you": 15,
        },
    },
    {
        "id": "seu-minimal-academic",
        "name": "Southeast University (SEU) Minimalist Academic Defense Template",
        "file": "seu-minimal-academic.pptx",
        "origin": "GitHub: CeylanLiu/Southeast-University-PPT-Template",
        "recommended_for": [
            "20-slide comprehensive engineering project defenses, SRTP defenses, and thesis presentations",
        ],
        "highlights": [
            "Warm minimalist academic aesthetic with 20 varied slide layouts (tables, timelines, architecture diagrams, multi-column comparisons)",
        ],
        "archetypes": {
            "cover": 1,
            "agenda": 2,
            "section": 3,
            "content": 4,
            "comparison": 8,
            "thank_you": 20,
        },
    },
]


def build_registry_and_catalog() -> Dict[str, Any]:
    """Audit all templates in `templates/` and write `registry.json` and `CATALOG.md`."""
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    build_hcmut_minimal_canva_template()
    build_conference_oral_template()

    entries: List[Dict[str, Any]] = []
    for meta in TEMPLATE_METADATA:
        pptx_file = TEMPLATES_DIR / meta["file"]
        if not pptx_file.is_file():
            continue
        dna = audit_template_dna(pptx_file, max_pages=30)
        entry = {
            "id": meta["id"],
            "name": meta["name"],
            "file": meta["file"],
            "path": str(pptx_file.resolve()),
            "origin": meta["origin"],
            "total_slides": dna["total_slides"],
            "dimensions": dna["dimensions"],
            "fonts": [f["family"] for f in dna.get("fonts", [])[:5]],
            "dominant_text_colors": [c["hex"] for c in dna.get("text_colors", [])[:5]],
            "dominant_fill_colors": [c["hex"] for c in dna.get("fill_colors", [])[:5]],
            "recommended_for": meta["recommended_for"],
            "highlights": meta["highlights"],
            "archetypes": meta["archetypes"],
        }
        entries.append(entry)

    registry = {
        "default_template": "hcmut-minimal-canva",
        "total_templates": len(entries),
        "templates": entries,
    }

    reg_path = TEMPLATES_DIR / "registry.json"
    reg_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build human/agent readable CATALOG.md
    md_lines = [
        "# Office PowerPoint — Curated Academic & Research Template Catalog",
        "",
        "> **Agent Rule**: Always present this template menu to the user (or select `hcmut-minimal-canva` for Vietnamese university/engineering decks and `conference-oral-research` / `rpi-asclab-research` for English research talks) instead of generating dark AI-slop dashboard cards.",
        "",
        "| # | Template ID | Name | Slides | Canvas Size | Primary Fonts | Best For |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, e in enumerate(entries, start=1):
        dims = e["dimensions"]
        fonts_str = ", ".join(e["fonts"][:3]) or "System / Master"
        best_for = e["recommended_for"][0] if e["recommended_for"] else ""
        md_lines.append(
            f"| {idx} | `{e['id']}` | **{e['name']}** | {e['total_slides']} | "
            f"`{dims['width_inches']}x{dims['height_inches']} in` | `{fonts_str}` | {best_for} |"
        )

    md_lines.append("")
    for idx, e in enumerate(entries, start=1):
        dims = e["dimensions"]
        md_lines.extend([
            f"## {idx}. `{e['id']}` — {e['name']}",
            f"- **File**: [`templates/{e['file']}`](file:///{Path(e['path']).as_posix()})",
            f"- **Origin**: {e['origin']}",
            f"- **Dimensions**: `{dims['width_pt']} x {dims['height_pt']} pt` (`{dims['width_inches']} x {dims['height_inches']} in`, {dims['aspect_ratio']})",
            f"- **Fonts**: `{', '.join(e['fonts']) or 'Slide Master Default'}`",
            f"- **Text Colors**: `{', '.join(e['dominant_text_colors']) or 'Master Default'}`",
            f"- **Fill Colors**: `{', '.join(e['dominant_fill_colors']) or 'Pure White #FFFFFF'}`",
            "- **Recommended Use Cases**:",
        ])
        for rec in e["recommended_for"]:
            md_lines.append(f"  - {rec}")
        md_lines.append("- **Visual Highlights**:")
        for hl in e["highlights"]:
            md_lines.append(f"  - {hl}")
        arch_str = ", ".join(f"`{k}` (slide {v})" for k, v in e["archetypes"].items())
        md_lines.append(f"- **Clonable Slide Archetypes**: {arch_str}")
        md_lines.append("")

    cat_path = TEMPLATES_DIR / "CATALOG.md"
    cat_path.write_text("\n".join(md_lines), encoding="utf-8")
    return registry


if __name__ == "__main__":
    reg = build_registry_and_catalog()
    print(f"Built template library with {reg['total_templates']} templates in {TEMPLATES_DIR}")
