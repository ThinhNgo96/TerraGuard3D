"""Generate the 14-slide IE402 presentation for TerraGuard3D (Trà Leng).

Usage:
    backend/.venv/bin/python scripts/build_presentation.py \
        --assets-dir /path/to/slide_assets \
        --shot-molave /path/to/shot1.png \
        --shot-demo /path/to/shot2.png \
        --out docs/TerraGuard3D_IE402_Presentation.pptx
"""

from __future__ import annotations

import argparse
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]

# Palette — consistent with TerraGuard3D cartographic outputs
NAVY = RGBColor(0x13, 0x31, 0x5C)
NAVY_DARK = RGBColor(0x0B, 0x1F, 0x3A)
TEAL = RGBColor(0x0F, 0x6D, 0x66)
RUST = RGBColor(0xB8, 0x49, 0x32)
AMBER = RGBColor(0xB4, 0x65, 0x1D)
INK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)
BG_SOFT = RGBColor(0xF1, 0xF5, 0xF9)
BG_TEAL = RGBColor(0xEC, 0xF6, 0xF4)
BG_RUST = RGBColor(0xFD, 0xF2, 0xEF)
BG_NAVY = RGBColor(0xEE, 0xF3, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_HEAD = "Georgia"
FONT_BODY = "DejaVu Sans"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
MARGIN_X = Inches(0.55)
TOTAL_SLIDES = 14


def set_slide_bg(slide, color=WHITE):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill=None, line_color=None, line_pt=0.75, rounded=False):
    stype = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(stype, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = 0.04
        except Exception:
            pass
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line_color is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    shp.shadow.inherit = False
    return shp


def add_textbox(slide, x, y, w, h, text="", font_name=FONT_BODY, size=12, color=INK,
                bold=False, italic=False, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP,
                line_spacing=1.22):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(1)
    tf.margin_bottom = Pt(1)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    if text:
        run = p.add_run()
        run.text = text
        run.font.name = font_name
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.bold = bold
        run.font.italic = italic
    return tb


def add_rich_paragraphs(slide, x, y, w, h, items, line_spacing=1.24, space_after=6, valign=MSO_ANCHOR.TOP):
    """items: list of list of tuples (text, dict_of_style)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    tf.vertical_anchor = valign
    for i, runs in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        for text, style in runs:
            r = p.add_run()
            r.text = text
            r.font.name = style.get("font", FONT_BODY)
            r.font.size = Pt(style.get("size", 11.5))
            r.font.color.rgb = style.get("color", INK)
            r.font.bold = style.get("bold", False)
            r.font.italic = style.get("italic", False)
    return tb


def add_image_fit(slide, img_path: Path, x, y, max_w, max_h, border=False):
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    fw = iw * ratio
    fh = ih * ratio
    fx = x + (max_w - fw) / 2.0
    fy = y + (max_h - fh) / 2.0
    pic = slide.shapes.add_picture(str(img_path), Inches(fx), Inches(fy), Inches(fw), Inches(fh))
    if border:
        pic.line.color.rgb = BORDER
        pic.line.width = Pt(0.8)
    return pic, (fx, fy, fw, fh)


def add_chrome(slide, title: str, kicker: str, page_num: int):
    set_slide_bg(slide, WHITE)
    # Top accent strip
    add_rect(slide, 0, 0, 13.333, 0.08, fill=NAVY)
    add_rect(slide, 0, 0, 3.2, 0.08, fill=TEAL)
    # Kicker
    add_textbox(slide, 0.55, 0.22, 11.5, 0.26, kicker.upper(),
                font_name=FONT_BODY, size=8.5, color=TEAL, bold=True)
    # Title
    add_textbox(slide, 0.55, 0.44, 12.23, 0.54, title,
                font_name=FONT_HEAD, size=22.5, color=NAVY, bold=True, line_spacing=1.08)
    # Divider line
    add_rect(slide, 0.55, 1.03, 12.23, 0.022, fill=BORDER)
    # Footer
    add_rect(slide, 0.55, 7.06, 12.23, 0.014, fill=BORDER)
    add_textbox(slide, 0.55, 7.11, 9.8, 0.28,
                "TerraGuard3D · IE402 – Hệ thống Thông tin Địa lý 3 chiều · Trà Leng, Nam Trà My, Quảng Nam",
                font_name=FONT_BODY, size=8.2, color=MUTED)
    add_textbox(slide, 11.5, 7.11, 1.28, 0.28,
                f"{page_num} / {TOTAL_SLIDES}",
                font_name=FONT_BODY, size=8.5, color=NAVY, bold=True, align=PP_ALIGN.RIGHT)


def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_size=10.5,
              header_bg=NAVY, align_cols=None, bold_last_row=False):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    tshape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tshape.table
    tbl.first_row = True
    tbl.horz_banding = False
    if col_widths:
        for ci, cw in enumerate(col_widths):
            tbl.columns[ci].width = Inches(cw)

    def style_cell(cell, text, bg, fg, bold=False, align=PP_ALIGN.LEFT, sz=font_size):
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Pt(7)
        cell.margin_right = Pt(7)
        cell.margin_top = Pt(4)
        cell.margin_bottom = Pt(4)
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = 1.12
        r = p.add_run()
        r.text = str(text)
        r.font.name = FONT_BODY
        r.font.size = Pt(sz)
        r.font.color.rgb = fg
        r.font.bold = bold

    for ci, htext in enumerate(headers):
        al = align_cols[ci] if align_cols else PP_ALIGN.LEFT
        style_cell(tbl.cell(0, ci), htext, header_bg, WHITE, bold=True, align=al, sz=font_size)

    for ri, rdata in enumerate(rows, start=1):
        is_last = bold_last_row and ri == len(rows)
        bg = BG_NAVY if is_last else (BG_SOFT if ri % 2 == 1 else WHITE)
        for ci, val in enumerate(rdata):
            al = align_cols[ci] if align_cols else PP_ALIGN.LEFT
            style_cell(tbl.cell(ri, ci), val, bg, NAVY if is_last else INK, bold=is_last, align=al, sz=font_size)
    return tshape


def add_callout(slide, x, y, w, h, title, body, bg=BG_NAVY, accent=NAVY, title_color=None, body_size=10.5):
    add_rect(slide, x, y, w, h, fill=bg, line_color=BORDER, line_pt=0.6)
    add_rect(slide, x, y, 0.08, h, fill=accent)
    tc = title_color if title_color else accent
    if title:
        add_textbox(slide, x + 0.2, y + 0.1, w - 0.3, 0.28, title,
                    font_name=FONT_BODY, size=10.5, color=tc, bold=True)
        add_textbox(slide, x + 0.2, y + 0.38, w - 0.3, h - 0.46, body,
                    font_name=FONT_BODY, size=body_size, color=INK, line_spacing=1.22)
    else:
        add_textbox(slide, x + 0.2, y + 0.1, w - 0.3, h - 0.18, body,
                    font_name=FONT_BODY, size=body_size, color=INK, line_spacing=1.22,
                    valign=MSO_ANCHOR.MIDDLE)


def build_deck(assets_dir: Path, shot_molave: Path, shot_demo: Path, out_path: Path):
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    n1_cs = ROOT / "nguoi_1_dia_hinh_3d/outputs/tra_leng_cross_section.png"
    n3_rain = ROOT / "nguoi_3_mua_sat_lo/outputs/bieu_do_mua_thang10_2020.png"
    n3_zoom = ROOT / "nguoi_3_mua_sat_lo/outputs/chi_tiet_vet.png"

    dem_img = assets_dir / "dem_carto.png"
    tin_img = assets_dir / "tin_25d.png"
    lith_img = assets_dir / "lithology_carto.png"
    lsi_img = assets_dir / "lsi_2ky_carto.png"
    auc_img = assets_dir / "auc_factors.png"

    # =========================================================================
    # SLIDE 1: COVER WITH FULL METADATA
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, WHITE)
    add_rect(s, 0, 0, 13.333, 0.22, fill=NAVY)
    add_rect(s, 0, 0.22, 4.44, 0.08, fill=TEAL)
    add_rect(s, 4.44, 0.22, 4.44, 0.08, fill=NAVY)
    add_rect(s, 8.88, 0.22, 4.453, 0.08, fill=RUST)
    add_rect(s, 0, 7.36, 13.333, 0.14, fill=NAVY)

    # Top university header + subtle geometric badge
    badge = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(6.22), Inches(0.62), Inches(0.9), Inches(0.9))
    badge.fill.solid()
    badge.fill.fore_color.rgb = BG_NAVY
    badge.line.color.rgb = NAVY
    badge.line.width = Pt(2.0)
    tf_b = badge.text_frame
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_b = tf_b.paragraphs[0]
    p_b.alignment = PP_ALIGN.CENTER
    r_b = p_b.add_run()
    r_b.text = "UIT"
    r_b.font.name = FONT_HEAD
    r_b.font.size = Pt(18)
    r_b.font.bold = True
    r_b.font.color.rgb = NAVY

    add_textbox(s, 0.8, 1.62, 11.733, 0.36,
                "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN – ĐHQG TP.HCM",
                font_name=FONT_BODY, size=12.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    add_textbox(s, 0.8, 1.98, 11.733, 0.32,
                "ĐỒ ÁN MÔN HỌC  ·  IE402 – HỆ THỐNG THÔNG TIN ĐỊA LÝ 3 CHIỀU",
                font_name=FONT_BODY, size=11, color=TEAL, bold=True, align=PP_ALIGN.CENTER)

    add_textbox(s, 0.9, 2.58, 11.533, 1.48,
                "ỨNG DỤNG GIS 3D TRONG ĐÁNH GIÁ\nNGUY CƠ SẠT LỞ ĐẤT VÀ CẢNH BÁO THIÊN TAI TẠI TRÀ LENG",
                font_name=FONT_HEAD, size=28, color=NAVY_DARK, bold=True,
                align=PP_ALIGN.CENTER, line_spacing=1.22)
    add_rect(s, 4.4, 4.18, 4.533, 0.04, fill=TEAL)
    add_textbox(s, 1.0, 4.35, 11.333, 0.4,
                "TerraGuard3D  ·  Xã Trà Leng, Nam Trà My, Quảng Nam  ·  Hệ quy chiếu EPSG:32648 (30 m)",
                font_name=FONT_BODY, size=12.5, color=MUTED, italic=True, align=PP_ALIGN.CENTER)

    # Metadata card
    add_rect(s, 1.35, 5.02, 10.633, 1.92, fill=BG_SOFT, line_color=BORDER, line_pt=1.0, rounded=True)
    add_rect(s, 1.35, 5.02, 0.1, 1.92, fill=NAVY)
    add_rich_paragraphs(s, 1.7, 5.18, 10.05, 1.65, [
        [("Giảng viên hướng dẫn:  ", {"bold": True, "color": NAVY, "size": 12}),
         ("NCS.ThS Trần Phương Duy", {"color": INK, "size": 12})],
        [("Nhóm thực hiện:  ", {"bold": True, "color": NAVY, "size": 12}),
         ("Ngô Thanh Thịnh (24730068)  ·  Phạm Ngọc Sỹ (24730063)  ·  Ngô Văn Tuấn (24730077)", {"color": INK, "size": 11.6})],
        [("Phân công:  ", {"bold": True, "color": NAVY, "size": 11.2}),
         ("Người 1 – Địa hình 2.5D/3D   |   Người 2 – Địa chất & MCDA   |   Người 3 – Mưa & Kiểm chứng", {"color": MUTED, "size": 10.8})],
        [("Ngăn xếp kỹ thuật:  ", {"bold": True, "color": TEAL, "size": 11.0}),
         ("DEM/TIN 2.5D  ·  B-Rep/UDM LOD1  ·  Map Algebra (AHP)  ·  PostGIS 3.5  ·  QGIS 3D  ·  CesiumJS + FastAPI", {"color": MUTED, "size": 10.4})],
    ], line_spacing=1.22, space_after=8)

    # =========================================================================
    # SLIDE 2: STUDY AREA & 3-PERSON GRID CONTRACT
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Khu vực nghiên cứu Trà Leng & Hợp đồng lưới 3 thành viên",
               "IE402 Chương 8 · Bước 1 & Bước 2 · Dữ liệu dùng chung", 2)

    add_image_fit(s, dem_img, 0.52, 1.18, 5.65, 5.65, border=True)

    # KPI strip
    kpis = [
        ("128,925 km²", "Diện tích khung DEM"),
        ("382 × 375 ô", "Độ phân giải 30 m"),
        ("162–1.712 m", "Cao độ (dốc TB 23,9°)"),
    ]
    for i, (val, lbl) in enumerate(kpis):
        kx = 6.45 + i * 2.13
        add_rect(s, kx, 1.24, 1.98, 0.92, fill=BG_NAVY, line_color=BORDER, line_pt=0.7, rounded=True)
        add_textbox(s, kx + 0.08, 1.33, 1.82, 0.42, val, size=15.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        add_textbox(s, kx + 0.08, 1.75, 1.82, 0.3, lbl, size=8.8, color=MUTED, align=PP_ALIGN.CENTER)

    add_textbox(s, 6.45, 2.34, 6.3, 0.3, "Cấu trúc mô-đun độc lập theo 3 thành viên (cùng lưới EPSG:32648)",
                size=11, color=NAVY, bold=True)

    add_table(
        s, 6.45, 2.68, 6.33, 2.75,
        ["Thành viên", "Đầu vào / Công việc", "Sản phẩm bàn giao"],
        [
            ["Người 1\nĐịa hình 2.5D/3D\n(Thịnh)",
             "Copernicus GLO-30 DEM, Overture Maps, mặt cắt Thôn 1",
             "DEM, độ dốc (1–5), TIN 3.471 tam giác, hạ tầng 3D, mặt cắt, .qgs"],
            ["Người 2\nĐịa chất & MCDA\n(Sỹ)",
             "Mô phỏng thạch học, SoilGrids, trọng số AHP 40/30/30",
             "Raster đá (2–5), mưa mẫu, mô hình QGIS (.model3), 3 bản đồ LSI"],
            ["Người 3\nMưa & Kiểm chứng\n(Tuấn)",
             "Open-Meteo ERA5 (10/2020), kiểm kê Molave S1 (Das 2024)",
             "2 raster mưa cùng ngưỡng, 115 đa giác/PointZ, ROC-AUC, báo cáo"],
        ],
        col_widths=[1.52, 2.28, 2.53],
        font_size=9.5,
    )

    add_callout(
        s, 6.45, 5.64, 6.33, 1.15,
        "Phạm vi không gian & Chuẩn đồng bộ",
        "Khung nghiên cứu là hình chữ nhật theo DEM quanh xã Trà Leng (nhỏ hơn toàn huyện Nam Trà My). "
        "Mọi raster của 3 người đều khóa cứng vào hợp đồng shared/grid_contract.py (WGS 84 / UTM 48N – EPSG:32648, 30 m).",
        bg=BG_TEAL, accent=TEAL, body_size=9.9,
    )

    # =========================================================================
    # SLIDE 3: TERRAIN 2.5D (DEM/TIN) & CROSS-SECTION (NGUOI 1)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Địa hình 2.5D (DEM / TIN Delaunay) & Mặt cắt Trà Leng",
               "Người 1 · Phân biệt mô hình 2.5D và đối tượng 3D (IE402 Chương 3–5)", 3)

    add_image_fit(s, tin_img, 0.52, 1.18, 5.95, 4.35, border=True)
    add_callout(
        s, 0.52, 5.64, 5.95, 1.24,
        "Phân loại mô hình theo bài giảng IE402",
        "• 2.5D (1 giá trị Z / cặp X,Y): DEM Copernicus GLO-30 & TIN Delaunay (1.791 đỉnh, 3.471 tam giác).\n"
        "• 3D B-Rep / UDM (LOD1): 1.200 khối công trình (PolyhedralSurfaceZ) + 79 đoạn đường (LineStringZ) + 106 thủy văn.",
        bg=BG_NAVY, accent=NAVY, body_size=9.8,
    )

    add_image_fit(s, n1_cs, 6.72, 1.18, 6.06, 4.02, border=True)
    add_table(
        s, 6.72, 5.34, 6.06, 1.54,
        ["Thông số tuyến mặt cắt A–B", "Giá trị", "Ghi chú"],
        [
            ["Chiều dài tuyến & số mẫu", "2.315,7 m · 80 mẫu", "Cắt qua sườn trượt Thôn 1"],
            ["Cao độ đầu A / đầu B", "923,0 m / 819,9 m", "Lấy trực tiếp ô DEM 30 m"],
            ["Điểm thấp nhất trên tuyến", "706,4 m", "Vùng trũng hội tụ dòng chảy"],
        ],
        col_widths=[2.25, 1.85, 1.96],
        font_size=9.6,
    )

    # =========================================================================
    # SLIDE 4: SIMULATED LITHOLOGY (NGUOI 2)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Lớp thạch học mô phỏng từ địa hình (Người 2)",
               "Người 2 · Dữ liệu đầu vào giả định & cảnh báo đa cộng tuyến", 4)

    add_image_fit(s, lith_img, 0.52, 1.16, 5.68, 5.72, border=True)

    add_table(
        s, 6.48, 1.26, 6.3, 2.52,
        ["Mã lớp", "Quy ước mô phỏng", "Điểm"],
        [
            ["Q_al", "Trầm tích thấp (phân vị cao độ < 22%)", "2"],
            ["PR_kd", "Đá phiến (cao độ cao, độ dốc < 27°)", "3"],
            ["PZ_bg", "Granitoid phong hóa (vùng chuyển tiếp)", "4"],
            ["FZ_tm", "Đới dập vỡ kiến tạo (ngưỡng dốc ≥ 27°)", "5"],
        ],
        col_widths=[1.1, 4.35, 0.85],
        align_cols=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.CENTER],
        font_size=10.2,
    )

    add_callout(
        s, 6.48, 3.98, 6.3, 1.28,
        "Thực trạng dữ liệu địa chất",
        "Nhóm chưa có bản đồ địa chất khảo sát tỷ lệ lớn cho Trà Leng. "
        "Lớp lithology_tra_leng.gpkg được sinh tự động bằng cách làm trơn DEM và ngưỡng dốc 27°. "
        "Hàm lượng sét tham chiếu ISRIC SoilGrids (38,1%) không tham gia công thức tính LSI.",
        bg=BG_NAVY, accent=NAVY, body_size=9.9,
    )

    add_callout(
        s, 6.48, 5.44, 6.3, 1.40,
        "Hạn chế khoa học: Tác động kép của độ dốc",
        "Vì nhóm FZ_tm (5 điểm – màu nâu đỏ) được gán trực tiếp từ ngưỡng độ dốc ≥ 27°, "
        "nhân tố độ dốc xuất hiện cả trong lớp địa hình (40%) lẫn lớp thạch học mô phỏng (30%). "
        "Khung raster được gắn cờ SIMULATED_FROM_DEM_AND_SLOPE để dễ thay bằng bản đồ địa chất thật.",
        bg=BG_RUST, accent=RUST, title_color=RUST, body_size=9.8,
    )

    # =========================================================================
    # SLIDE 5: MAP ALGEBRA / AHP & THRESHOLDS
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Chồng lớp Raster đa tiêu chí (Map Algebra – AHP)",
               "IE402 Chương 8 · Bước 3 · Trọng số, ngưỡng phân cấp & ví dụ tính tay", 5)

    # Formula banner
    add_rect(s, 0.55, 1.24, 12.23, 0.92, fill=BG_TEAL, line_color=TEAL, line_pt=1.3, rounded=True)
    add_textbox(s, 0.75, 1.33, 11.83, 0.44,
                "LSI  =  0,40 × Điểm Độ dốc  +  0,30 × Điểm Thạch học  +  0,30 × Điểm Mưa 3 ngày",
                font_name=FONT_HEAD, size=20, color=TEAL, bold=True, align=PP_ALIGN.CENTER)
    add_textbox(s, 0.75, 1.79, 11.83, 0.28,
                "Kiểm tra nhất quán AHP: CR = 0,000 (< 0,10)  ·  Ma trận so sánh dựng trực tiếp từ tỷ số trọng số",
                size=9.8, color=MUTED, italic=True, align=PP_ALIGN.CENTER)

    # Left: Threshold tables
    add_textbox(s, 0.55, 2.38, 5.9, 0.3, "Ngưỡng chấm điểm đầu vào (1–5) & phân cấp LSI",
                size=11.5, color=NAVY, bold=True)
    add_table(
        s, 0.55, 2.72, 5.9, 1.72,
        ["Điểm", "Độ dốc (°)", "Mưa 3 ngày (mm)"],
        [
            ["1", "≤ 10°", "≤ 25 mm"],
            ["2", "10° – 20°", "25 – 75 mm"],
            ["3", "20° – 30°", "75 – 150 mm"],
            ["4", "30° – 40°", "150 – 250 mm"],
            ["5", "> 40°", "> 250 mm"],
        ],
        col_widths=[1.0, 2.3, 2.6],
        align_cols=[PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=9.6,
    )

    add_table(
        s, 0.55, 4.74, 5.9, 1.98,
        ["Cấp nguy cơ", "Ngưỡng LSI", "Màu bản đồ"],
        [
            ["Thấp", "LSI < 2,2", "Xanh nhạt (#dbeadf)"],
            ["Trung bình", "2,2 ≤ LSI < 3,0", "Vàng kem (#efdfb8)"],
            ["Cao", "3,0 ≤ LSI < 3,8", "Cam (#e59754)"],
            ["Rất cao", "LSI ≥ 3,8", "Đỏ gạch (#b84932)"],
        ],
        col_widths=[1.8, 2.0, 2.1],
        align_cols=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=9.6,
    )

    # Right: Worked example #3632
    add_textbox(s, 6.75, 2.38, 6.03, 0.3, "Ví dụ kiểm chứng tại điểm đại diện vết #3632",
                size=11.5, color=NAVY, bold=True)
    add_table(
        s, 6.75, 2.72, 6.03, 2.52,
        ["Thành phần (108,0175°Đ, 15,2573°B)", "Ít mưa\n22–24/10", "Bão Molave\n26–28/10"],
        [
            ["Điểm độ dốc (trọng số 0,40)", "3", "3"],
            ["Điểm thạch học mô phỏng (0,30)", "4", "4"],
            ["Điểm mưa 3 ngày (0,30)", "1", "5"],
            ["Chỉ số LSI tổng hợp", "2,70", "3,90"],
            ["Cấp nguy cơ", "Trung bình", "Rất cao"],
        ],
        col_widths=[3.23, 1.4, 1.4],
        align_cols=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=10.2,
        bold_last_row=True,
    )

    add_callout(
        s, 6.75, 5.44, 6.03, 1.28,
        "Nhận xét cơ học",
        "Khi giữ nguyên địa hình và thạch học, việc điểm mưa nhảy từ 1 lên 5 cộng đúng "
        "0,30 × (5 − 1) = +1,20 điểm vào LSI. Quy ước dùng chung lsi_classes() trên mọi module "
        "để tránh sai lệch làm tròn float32 / float64 tại đúng biên 2,2 · 3,0 · 3,8.",
        bg=BG_NAVY, accent=NAVY, body_size=9.8,
    )

    # =========================================================================
    # SLIDE 6: TWO-PERIOD SNAPSHOT COMPARISON
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "So sánh 2 kỳ Snapshot: Vùng nguy cơ cao tăng 2,81 lần",
               "IE402 Chương 6 (Chiều thời gian Snapshot) & Chương 8 · Bước 4", 6)

    add_image_fit(s, lsi_img, 0.55, 1.16, 12.23, 4.95, border=False)

    add_table(
        s, 0.55, 6.18, 12.23, 0.78,
        ["Kỳ Snapshot", "Mưa TB 3 ngày", "LSI TB", "Thấp (<2,2)", "Trung bình", "Cao (3–3,8)", "Rất cao (≥3,8)", "Cao + Rất cao"],
        [
            ["Ít mưa (22–24/10)", "0,6 mm", "2,587", "33,921 km²", "53,945 km²", "37,148 km²", "3,911 km²", "41,059 km² (31,85%)"],
            ["Molave (26–28/10)", "277,6 mm", "3,785", "0,000 km²", "13,705 km²", "52,395 km²", "62,825 km²", "115,220 km² (89,37%)"],
        ],
        col_widths=[1.88, 1.25, 0.9, 1.28, 1.28, 1.28, 1.38, 2.98],
        align_cols=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER,
                    PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=9.2,
        header_bg=NAVY,
        bold_last_row=False,
    )

    # =========================================================================
    # SLIDE 7: RAINFALL OCT 2020 & SATURATION (NGUOI 3)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Lượng mưa tháng 10/2020 & Hiện tượng bão hòa điểm mưa",
               "Người 3 · Open-Meteo ERA5 (UTC+7) & Ngưỡng mưa dùng chung", 7)

    add_image_fit(s, n3_rain, 0.52, 1.28, 7.25, 4.35, border=True)
    add_textbox(s, 0.55, 5.72, 7.2, 0.6,
                "Cột: mưa ngày tại vị trí giữa khung. Đường: trung bình 6 ô nguồn ERA5 khác nhau (loại trùng từ lưới truy vấn 3×3). "
                "Ngày 28/10 đạt 271,0 mm, chiếm gần 94% tổng mưa ba ngày 26–28/10.",
                size=9.4, color=MUTED, italic=True)

    add_textbox(s, 8.0, 1.26, 4.78, 0.3, "Tổng lượng mưa 3 ngày (mm)", size=11.5, color=NAVY, bold=True)
    add_table(
        s, 8.0, 1.62, 4.78, 2.02,
        ["Cách tính", "22–24/10", "26–28/10"],
        [
            ["Điểm giữa khung", "0,6 mm", "289,0 mm"],
            ["TB 6 ô ERA5 gốc", "0,62 mm", "280,08 mm"],
            ["Raster IDW + độ cao", "0,6 mm", "277,6 mm"],
        ],
        col_widths=[2.28, 1.2, 1.3],
        align_cols=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
        font_size=9.8,
    )

    add_callout(
        s, 8.0, 3.88, 4.78, 1.48,
        "Bão hòa ngưỡng > 250 mm",
        "Dùng chung ngưỡng 25 / 75 / 150 / 250 mm:\n"
        "• Kỳ ít mưa: 143.250/143.250 ô = 1 điểm.\n"
        "• Bão Molave: 142.366/143.250 ô (99,4%) = 5 điểm; chỉ 884 ô = 4 điểm.",
        bg=BG_RUST, accent=RUST, title_color=RUST, body_size=9.8,
    )

    add_callout(
        s, 8.0, 5.56, 4.78, 1.18,
        "Lưu ý về độ phân giải & thời điểm",
        "Dữ liệu mưa gốc chỉ có 6 ô ERA5, thô hơn nhiều so với lưới 30 m. "
        "Tổng mưa hết 28/10 gồm cả phần mưa sau thời điểm xảy ra trượt lở.",
        bg=BG_NAVY, accent=NAVY, body_size=9.5,
    )

    # =========================================================================
    # SLIDE 8: 115 LANDSLIDES SUB-PIXEL ANALYSIS (NGUOI 3)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Kiểm kê 115 vết sạt lở Molave & Diện tích dưới mức pixel",
               "Người 3 · Phụ lục S1, Das và cộng sự (2024) PLOS ONE", 8)

    add_image_fit(s, n3_zoom, 0.52, 1.22, 6.95, 5.1, border=True)
    add_textbox(s, 0.55, 6.38, 6.9, 0.45,
                "Vết lớn nhất #5378 cắt qua nhiều ô 30 m: điểm đại diện (trắng) tăng LSI từ 3,4 lên 4,6 (Cao → Rất cao).",
                size=9.2, color=MUTED, italic=True)

    add_table(
        s, 7.75, 1.26, 5.03, 2.58,
        ["Thuộc tính bộ kiểm kê S1", "Giá trị"],
        [
            ["Tổng bản ghi trong khung DEM", "121 đa giác"],
            ["Giữ lại (Landslide = 1)", "115 đa giác"],
            ["Sửa hình học không hợp lệ", "6 đa giác"],
            ["Tổng diện tích hợp các vết", "86.728 m²"],
            ["Diện tích trung vị / vết", "263 m² (vs ô 900 m²)"],
        ],
        col_widths=[3.18, 1.85],
        align_cols=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT],
        font_size=9.8,
    )

    add_callout(
        s, 7.75, 4.08, 5.03, 1.38,
        "Vì sao phải tính giao đa giác–pixel?",
        "Vì diện tích trung vị một vết (263 m²) nhỏ hơn 1 ô raster 30 m (900 m²), "
        "chỉ đếm tâm ô sẽ bỏ sót vết nhỏ. Nhóm lấy giao chính xác giữa từng đa giác và từng ô lưới, "
        "đồng thời tạo 1 điểm đại diện PointZ nằm trong vết cho WebGIS 3D.",
        bg=BG_TEAL, accent=TEAL, body_size=9.7,
    )

    add_callout(
        s, 7.75, 5.66, 5.03, 1.12,
        "Nguồn trích dẫn",
        "Das và cộng sự (2024), PLOS ONE – Phụ lục S1\nDOI: 10.1371/journal.pone.0308494.s002\n"
        "6 bản ghi mã 0 cũng bị loại khỏi tập nền để tránh nhiễu.",
        bg=BG_SOFT, accent=NAVY, body_size=9.3,
    )

    # =========================================================================
    # SLIDE 9: ROC-AUC & WHY 109/115 IS NOT ENOUGH
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Kiểm chứng ROC-AUC: Vì sao 109/115 điểm vẫn chưa đủ?",
               "IE402 Chương 8 · Bước 5 · So 115 điểm vết với 142.740 ô nền", 9)

    add_table(
        s, 0.55, 1.28, 5.65, 2.55,
        ["Chỉ tiêu kiểm chứng", "Ít mưa\n22–24/10", "Bão Molave\n26–28/10"],
        [
            ["Diện tích khung có LSI ≥ 3", "31,85%", "89,37%"],
            ["Điểm vết có LSI ≥ 3", "46/115 (40,0%)", "109/115 (94,78%)"],
            ["Diện tích vết có LSI ≥ 3", "46,61%", "96,84%"],
            ["ROC-AUC (ngẫu nhiên = 0,50)", "0,5628", "0,5630"],
        ],
        col_widths=[2.75, 1.38, 1.52],
        align_cols=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=9.9,
        bold_last_row=True,
    )

    add_callout(
        s, 0.55, 4.04, 5.65, 1.55,
        "4 nguyên nhân gốc rễ khiến AUC = 0,5630 (< 0,70)",
        "1. Bão hòa điểm mưa: 99,4% ô đạt điểm 5 → cộng đều +1,2, thứ hạng không đổi.\n"
        "2. Địa hình dốc đều: độ dốc trung vị tại vết (25,5°) gần bằng nền (24,1°).\n"
        "3. Thạch học mô phỏng: phụ thuộc DEM/dốc, thiếu thông tin địa chất độc lập.\n"
        "4. Lệch tỷ lệ: vết trung vị 263 m² vs ô 30 m (900 m²), nhiều cặp đồng hạng.",
        bg=BG_RUST, accent=RUST, title_color=RUST, body_size=9.5,
    )

    add_image_fit(s, auc_img, 6.45, 1.24, 6.33, 4.35, border=True)

    add_callout(
        s, 0.55, 5.8, 12.23, 1.02,
        "Kết luận thống kê quan trọng",
        "Bao phủ 94,78% điểm (109/115) chỉ chênh 5,41 điểm % so với diện tích phải khoanh (89,37% khung). "
        "Mọi lớp đầu vào đều có AUC riêng ≤ 0,5715 nên đổi trọng số AHP không thể nâng AUC lên 0,70 — cần bổ sung đặc trưng không gian độc lập. "
        "Bản AUC = 0,96 cũ chỉ do chọn 10 điểm mẫu và lọc nền < 22°.",
        bg=BG_NAVY, accent=NAVY, body_size=9.8,
    )

    # =========================================================================
    # SLIDE 10: WEBGIS 3D LIVE SCREENSHOT (MOLAVE) + BUFFER
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "WebGIS 3D (CesiumJS + FastAPI) & Phân tích vùng đệm Buffer",
               "IE402 Chương 8 · Bước 6 · Giao diện thực tế phiên bản hiện tại (115 vết Molave)", 10)

    add_image_fit(s, shot_molave, 0.52, 1.22, 8.15, 5.22, border=True)
    add_textbox(s, 0.52, 6.50, 8.15, 0.36,
                "Ảnh chụp trực tiếp từ TerraGuard3D (1440×900): Bão Molave 26–28/10/2020, 115 vết PointZ, khối nhà LOD1 và thẻ tra cứu điểm.",
                size=8.8, color=MUTED, italic=True)

    add_textbox(s, 8.92, 1.24, 3.86, 0.3, "Thống kê Buffer trên EPSG:32648", size=11.2, color=NAVY, bold=True)
    add_table(
        s, 8.92, 1.60, 3.86, 2.32,
        ["Tiêu chí (đệm 150 m / 90 m)", "Ít mưa", "Molave"],
        [
            ["Nhà giao đệm & LSI ≥ 2,8", "9", "709"],
            ["Tổng số công trình LOD1", "1.200", "1.200"],
            ["Đường LSI ≥ 3,0 (tâm đoạn)", "8,16 km", "28,06 km"],
            ["Cấp mô phỏng WebGIS", "Cấp 1", "Cấp 4"],
        ],
        col_widths=[2.12, 0.87, 0.87],
        align_cols=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=9.1,
    )

    add_callout(
        s, 8.92, 4.14, 3.86, 1.32,
        "Kiểm chứng tra cứu 100%",
        "Đối chiếu 230/230 lượt gọi /api/inspect (115 vết × 2 kỳ) với GeoTIFF gốc: "
        "khớp tuyệt đối cao độ, độ dốc, LSI và cấp nguy cơ. Sửa proxy /static-outputs mở đủ 5/5 ảnh.",
        bg=BG_TEAL, accent=TEAL, body_size=9.3,
    )

    add_callout(
        s, 8.92, 5.66, 3.86, 0.98,
        "Lưu ý diễn giải",
        "709/1.200 công trình là kết quả sàng lọc theo ngưỡng mô hình, không phải thiệt hại thực tế.",
        bg=BG_SOFT, accent=NAVY, body_size=9.2,
    )

    # =========================================================================
    # SLIDE 11: ARCHITECTURE, POSTGIS & QGIS 3D
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Kiến trúc WebGIS 3D 3 lớp, PostGIS & QGIS 3D",
               "IE402 Chương 7 · Kiến trúc hệ thống & CSDL không gian 3 chiều", 11)

    # 3-Tier Diagram
    tiers = [
        (0.55, "LỚP TRÌNH BÀY", "CesiumJS 3D  ·  React + Vite\n& 3 dự án QGIS 3D (.qgs)", TEAL, BG_TEAL,
         "Hiển thị DEM/TIN 2.5D, khối LOD1,\n115 PointZ, Buffer & mặt cắt A–B"),
        (4.78, "LỚP NGHIỆP VỤ", "FastAPI  ·  Rasterio / GeoPandas\nMap Algebra (AHP) thời gian thực", NAVY, BG_NAVY,
         "API /api/bundle, /api/analyze,\n/api/inspect, /api/cross-section"),
        (9.01, "LỚP DỮ LIỆU", "PostgreSQL 17 + PostGIS 3.5 + SFCGAL\nGeoTIFF & GeoPackage (EPSG:32648)", RUST, BG_RUST,
         "Chỉ mục GiST R-Tree, PolyhedralSurfaceZ,\nđồng bộ lưới 382 × 375 (30 m)"),
    ]
    for i, (tx, heading, tech, col, bg, desc) in enumerate(tiers):
        add_rect(s, tx, 1.32, 3.77, 1.72, fill=bg, line_color=col, line_pt=1.5, rounded=True)
        add_rect(s, tx, 1.32, 3.77, 0.38, fill=col)
        add_textbox(s, tx + 0.12, 1.37, 3.53, 0.28, heading, size=10.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
        add_textbox(s, tx + 0.16, 1.80, 3.45, 0.56, tech, size=10.2, color=INK, bold=True, align=PP_ALIGN.CENTER)
        add_textbox(s, tx + 0.16, 2.38, 3.45, 0.56, desc, size=9.1, color=MUTED, align=PP_ALIGN.CENTER)
        if i < 2:
            arr = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(tx + 3.84), Inches(2.02), Inches(0.32), Inches(0.32))
            arr.fill.solid()
            arr.fill.fore_color.rgb = NAVY
            arr.line.fill.background()

    # Bottom Left: PostGIS spatial queries
    add_textbox(s, 0.55, 3.30, 5.95, 0.3, "Kiểm thử truy vấn OGC ST_* trên PostGIS 3.5 + SFCGAL",
                size=11.5, color=NAVY, bold=True)
    add_table(
        s, 0.55, 3.66, 5.95, 2.25,
        ["Truy vấn SQL (sql/02_spatial_queries.sql)", "Kết quả"],
        [
            ["[1] ST_DWithin + ST_Intersects + ST_Volume\n(đệm 150 m / 90 m, giao TIN dốc ≥ 20°)", "150 công trình"],
            ["[2] SFCGAL ST_3DIntersects\n(khối nhà B-Rep giao tam giác TIN ≥ 30°)", "2 cặp giao cắt 3D"],
            ["[3] ST_Within (PointZ trong Polygon)\n(115 vết Molave trên 4 nhóm đá mô phỏng)", "FZ_tm 46 · PZ_bg 44\nQ_al 13 · PR_kd 12"],
        ],
        col_widths=[4.25, 1.70],
        align_cols=[PP_ALIGN.LEFT, PP_ALIGN.CENTER],
        font_size=9.5,
    )
    add_textbox(s, 0.55, 6.02, 5.95, 0.65,
                "Toàn bộ 6 bảng hình học đều có chỉ mục R-Tree (USING GIST). Nạp dữ liệu bằng sql/load_data.py qua giao dịch COPY an toàn (1 transaction, chặn bảng đã có dữ liệu).",
                size=9.2, color=MUTED, italic=True)

    # Bottom Right: Verification summary
    add_textbox(s, 6.78, 3.30, 6.0, 0.3, "Tổng hợp hạng mục & kiểm thử tự động",
                size=11.5, color=NAVY, bold=True)
    add_table(
        s, 6.78, 3.66, 6.0, 2.98,
        ["Hạng mục", "Trạng thái / Số lượng"],
        [
            ["Địa hình & TIN 2.5D", "3.471 tam giác · DEM 382×375 (30 m)"],
            ["Hạ tầng 3D & thủy văn", "1.200 nhà LOD1 · 79 đường · 106 sông suối"],
            ["QGIS bàn giao", "3 dự án .qgs + mô hình .model3 (3 lớp)"],
            ["Kiểm thử tự động (pytest)", "12 / 12 đạt (test_tra_leng_project.py)"],
            ["Kiểm tra độc lập Người 3", "Đạt (kiem_tra.py · U-stat & diện tích)"],
            ["Build Frontend", "pnpm build thành công (TypeScript + Vite)"],
        ],
        col_widths=[2.55, 3.45],
        font_size=9.5,
    )

    # =========================================================================
    # SLIDE 12: LIVE DEMO WALKTHROUGH
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Kịch bản Demo trực tiếp trên TerraGuard3D",
               "Hướng dẫn thao tác khi bảo vệ đồ án (http://127.0.0.1:5173)", 12)

    add_image_fit(s, shot_demo, 0.52, 1.22, 7.95, 5.18, border=True)
    add_textbox(s, 0.52, 6.46, 7.95, 0.38,
                "Chế độ DEM + TIN trên kỳ ít mưa (22–24/10/2020) kèm biểu đồ mặt cắt A–B (2.315,7 m) và tab bàn giao Người 1.",
                size=8.8, color=MUTED, italic=True)

    steps = [
        ("1", "So sánh Snapshot thời gian",
         "Chuyển qua lại giữa Kỳ ít mưa ↔ Bão Molave ở thanh trên cùng.\nQuan sát vùng nguy cơ cao tăng 41,06 → 115,22 km² (2,81×).", TEAL),
        ("2", "Chuyển đổi mô hình 2.5D / 3D",
         "Bật/tắt DEM 2.5D, DEM + TIN (lưới tam giác Delaunay), khối nhà B-Rep LOD1 và kéo phóng đại độ cao Z.", NAVY),
        ("3", "Tra cứu điểm & Mặt cắt A–B",
         "Bấm trực tiếp vào vết #3632 (LSI 2,7 → 3,9), mở Mặt cắt Trà Leng để thấy vùng trũng 706,4 m giữa hai đỉnh.", AMBER),
        ("4", "Điều chỉnh AHP & Vùng đệm",
         "Kéo trọng số AHP (xem CR < 0,10), đổi bán kính Buffer (EPSG:32648) và xem lại 6/115 vết nằm ngoài LSI ≥ 3.", RUST),
    ]
    sy = 1.26
    for num, stitle, sdesc, col in steps:
        add_rect(s, 8.74, sy, 4.04, 1.22, fill=BG_SOFT, line_color=BORDER, line_pt=0.7, rounded=True)
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(8.88), Inches(sy + 0.34), Inches(0.52), Inches(0.52))
        circ.fill.solid()
        circ.fill.fore_color.rgb = col
        circ.line.fill.background()
        tf_c = circ.text_frame
        tf_c.vertical_anchor = MSO_ANCHOR.MIDDLE
        pc = tf_c.paragraphs[0]
        pc.alignment = PP_ALIGN.CENTER
        rc = pc.add_run()
        rc.text = num
        rc.font.name = FONT_BODY
        rc.font.size = Pt(14)
        rc.font.bold = True
        rc.font.color.rgb = WHITE
        add_textbox(s, 9.52, sy + 0.14, 3.12, 0.3, stitle, size=10.6, color=col, bold=True)
        add_textbox(s, 9.52, sy + 0.44, 3.12, 0.72, sdesc, size=8.9, color=INK, line_spacing=1.18)
        sy += 1.38

    # =========================================================================
    # SLIDE 13: STRENGTHS & LIMITATIONS
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Ưu điểm & Hạn chế của TerraGuard3D",
               "Đánh giá trung thực kết quả thực nghiệm tại Trà Leng", 13)

    # Left card: Strengths
    add_rect(s, 0.55, 1.32, 5.95, 4.48, fill=BG_TEAL, line_color=TEAL, line_pt=1.2, rounded=True)
    add_rect(s, 0.55, 1.32, 5.95, 0.48, fill=TEAL)
    add_textbox(s, 0.78, 1.41, 5.5, 0.32, "ƯU ĐIỂM ĐÃ ĐẠT ĐƯỢC", size=12.5, color=WHITE, bold=True)
    add_rich_paragraphs(s, 0.78, 1.98, 5.48, 3.65, [
        [("•  Trực quan hóa 2.5D/3D đầy đủ: ", {"bold": True, "color": NAVY, "size": 11.2}),
         ("Xoay DEM/TIN, khối nhà LOD1 và mặt cắt A–B cho thấy vùng trũng 706,4 m mà số đo hai đầu bỏ qua.", {"size": 10.9})],
        [("•  Minh bạch & tái lập phép tính: ", {"bold": True, "color": NAVY, "size": 11.2}),
         ("Kiểm tra độc lập 230/230 lượt tra cứu WebGIS khớp tuyệt đối GeoTIFF; 12/12 kiểm thử tự động đạt.", {"size": 10.9})],
        [("•  Kiến trúc mô-đun theo 3 người: ", {"bold": True, "color": NAVY, "size": 11.2}),
         ("Dùng chung hợp đồng lưới EPSG:32648 nên thay lớp địa chất hoặc mưa thật không phải sửa toàn hệ thống.", {"size": 10.9})],
        [("•  Kiểm chứng trung thực: ", {"bold": True, "color": NAVY, "size": 11.2}),
         ("Lọc lại 115 đa giác Molave thật, tính diện tích giao dưới mức pixel và soi riêng 6/115 điểm ngoài vùng LSI ≥ 3.", {"size": 10.9})],
    ], line_spacing=1.25, space_after=11)

    # Right card: Limitations
    add_rect(s, 6.83, 1.32, 5.95, 4.48, fill=BG_RUST, line_color=RUST, line_pt=1.2, rounded=True)
    add_rect(s, 6.83, 1.32, 5.95, 0.48, fill=RUST)
    add_textbox(s, 7.06, 1.41, 5.5, 0.32, "HẠN CHẾ & PHẦN CHƯA HOÀN THÀNH", size=12.5, color=WHITE, bold=True)
    add_rich_paragraphs(s, 7.06, 1.98, 5.48, 3.65, [
        [("•  Độ phân giải & địa hình: ", {"bold": True, "color": RUST, "size": 11.2}),
         ("Ô DEM 30 m (900 m²) quá thô so với vết trượt trung vị 263 m²; toàn khung dốc đều (23,9°).", {"size": 10.9})],
        [("•  Lớp địa chất mô phỏng: ", {"bold": True, "color": RUST, "size": 11.2}),
         ("Chưa có bản đồ địa chất khảo sát; lớp đá phụ thuộc DEM/dốc nên dễ cộng dồn ảnh hưởng.", {"size": 10.9})],
        [("•  Dữ liệu mưa & thời điểm: ", {"bold": True, "color": RUST, "size": 11.2}),
         ("Chỉ 6 ô nguồn ERA5; chưa nhận mưa thời gian thực; tổng mưa hết 28/10 gồm cả phần sau khi trượt.", {"size": 10.9})],
        [("•  Chưa đủ cơ sở cảnh báo sớm: ", {"bold": True, "color": RUST, "size": 11.2}),
         ("Mới kiểm chứng 1 đợt bão duy nhất; chưa hiệu chỉnh trọng số trên dữ liệu thực địa độc lập.", {"size": 10.9})],
    ], line_spacing=1.25, space_after=11)

    add_callout(
        s, 0.55, 6.02, 12.23, 0.84,
        "",
        "AUC Molave đạt 0,5630 (dưới mục tiêu 0,70). TerraGuard3D hiện được định vị là công cụ phân tích hồi cứu & minh họa quy trình GIS 3D IE402, chưa dùng để phát cảnh báo sớm thực tế.",
        bg=BG_NAVY, accent=RUST, body_size=11.0,
    )

    # =========================================================================
    # SLIDE 14: FUTURE WORK & CONCLUSION
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "Hướng phát triển & Kết luận",
               "Tổng kết đồ án môn học IE402 – Hệ thống Thông tin Địa lý 3 chiều", 14)

    cols = [
        (0.55, "1. Bổ sung dữ liệu thực địa", TEAL,
         "• Bản đồ địa chất khảo sát & đới đứt gãy.\n• DEM độ phân giải cao (LiDAR / 5–12 m).\n• Lớp phủ thực vật (Sentinel-2 NDVI), độ ẩm đất.\n• Khoảng cách tới sông suối (59% vết ≤ 300 m)."),
        (4.78, "2. Cải tiến mô hình & mưa", NAVY,
         "• Dùng mưa theo giờ trước thời điểm sạt lở.\n• Tách nguy cơ nền tĩnh khỏi ngưỡng kích hoạt mưa.\n• Giảm hiệu ứng bão hòa ở mốc > 250 mm.\n• So sánh AHP với Logistic / Random Forest."),
        (9.01, "3. Kiểm chứng đa sự kiện", RUST,
         "• Huấn luyện và thử trên nhiều đợt bão khác nhau.\n• Báo cáo đủ AUC, diện tích khoanh vùng, báo sai.\n• Đo thời gian cảnh báo trước (lead time).\n• Kết nối trực tiếp API mưa thời gian thực."),
    ]
    for cx, ctitle, col, cbody in cols:
        add_rect(s, cx, 1.38, 3.77, 2.55, fill=BG_SOFT, line_color=BORDER, line_pt=0.9, rounded=True)
        add_rect(s, cx, 1.38, 3.77, 0.08, fill=col)
        add_textbox(s, cx + 0.22, 1.58, 3.33, 0.36, ctitle, size=12.5, color=col, bold=True)
        add_textbox(s, cx + 0.22, 2.02, 3.33, 1.72, cbody, size=10.6, color=INK, line_spacing=1.42)

    add_rect(s, 0.55, 4.28, 12.23, 1.62, fill=BG_TEAL, line_color=TEAL, line_pt=1.2, rounded=True)
    add_rect(s, 0.55, 4.28, 0.1, 1.62, fill=TEAL)
    add_textbox(s, 0.85, 4.46, 11.6, 0.32, "KẾT LUẬN", size=11.5, color=TEAL, bold=True)
    add_textbox(s, 0.85, 4.82, 11.6, 0.9,
                "TerraGuard3D hiện thực đầy đủ quy trình GIS 3D IE402 từ DEM/TIN 2.5D, B-Rep/UDM LOD1, "
                "Map Algebra (AHP), Snapshot thời gian, Buffer EPSG:32648 đến PostGIS 3.5, QGIS 3D và WebGIS CesiumJS. "
                "Hệ thống tái hiện trực quan đợt bão Molave tại Trà Leng và giải thích minh bạch vì sao vùng nguy cơ mở rộng 2,81× nhưng AUC vẫn chỉ đạt 0,5630.",
                size=11.5, color=INK, line_spacing=1.32)

    add_textbox(s, 0.55, 6.24, 12.23, 0.55,
                "Nhóm em xin cảm ơn thầy và các bạn đã lắng nghe.",
                font_name=FONT_HEAD, size=20, color=NAVY, bold=True, align=PP_ALIGN.CENTER)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    print(f"Saved {len(prs.slides)} slides -> {out_path} ({out_path.stat().st_size:,} bytes)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets-dir", type=Path, required=True)
    parser.add_argument("--shot-molave", type=Path, required=True)
    parser.add_argument("--shot-demo", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=ROOT / "docs/TerraGuard3D_IE402_Presentation.pptx")
    args = parser.parse_args()
    build_deck(args.assets_dir, args.shot_molave, args.shot_demo, args.out)


if __name__ == "__main__":
    main()
