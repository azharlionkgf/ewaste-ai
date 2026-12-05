"""
Build a Simple, Clear, Viva-Ready 12-Slide MCA III Semester Project Progress Presentation (.pptx)
strictly aligned with:
- SECAB Institute of Engineering & Technology, Vijayapur Notice
- Project Title: E-Waste Classification and Recovery Recommendation Using Data Science (EcoReclaim AI)
- Present Working Application + Real E-Waste & Recovery Facility Images + Live App Screenshots

Student : Azhar Fareed Mulla (USN: 2SA25MC002)
Guide   : Dr. Nisha S. Amin (Project Guide, Coordinator & HOD, Dept. of MCA)
"""

import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ASSETS_DIR = r"C:\Users\HP\.gemini\antigravity\brain\c87b6351-1135-4d61-a4e6-94a026f64926\scratch\ppt_assets"
ARTIFACTS_DIR = r"C:\Users\HP\.gemini\antigravity\brain\c87b6351-1135-4d61-a4e6-94a026f64926"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IMAGES = {
    # 4 Clean Real-World E-Waste / Facility / Recovery Images (NO 3D PCB)
    "img_facility_bins": os.path.join(ARTIFACTS_DIR, "ewaste_recycling_facility_1796449800110.jpg"),
    "img_ewaste_yard": os.path.join(ARTIFACTS_DIR, "e_waste_collection_yard_1796449860179.jpg"),
    "img_company_ops": os.path.join(ARTIFACTS_DIR, "eco_ewaste_analyst_operations_1796449940375.jpg"),
    "img_metals_eco": os.path.join(ARTIFACTS_DIR, "ewaste_metal_recovery_studio_1796450029103.jpg"),
    "thankyou": os.path.join(ARTIFACTS_DIR, "thankyou_emblem_1796411102350.jpg"),
    # Clean Diagrams & Charts
    "arch": os.path.join(ASSETS_DIR, "arch_diagram.png"),
    "workflow": os.path.join(ASSETS_DIR, "workflow_diagram.png"),
    "model_perf": os.path.join(ASSETS_DIR, "model_perf_chart.png"),
    "db_schema": os.path.join(ASSETS_DIR, "db_schema_diagram.png"),
    "progress": os.path.join(ASSETS_DIR, "progress_chart.png"),
    # 4 Real Live App Screenshots
    "ss_scan": os.path.join(ARTIFACTS_DIR, "browser_evidence", "6da57057-3939-40bf-a2a2-efde60e08ec1", "final_step_32.png"),
    "ss_automl": os.path.join(ARTIFACTS_DIR, "browser_evidence", "170c5050-9143-49c2-af5c-0c5fe4482399", "final_step_51.png"),
    "ss_green": os.path.join(ARTIFACTS_DIR, "browser_evidence", "297c8c58-5f8e-482b-a503-06e93e144569", "final_step_32.png"),
    "ss_astra": os.path.join(ARTIFACTS_DIR, "browser_evidence", "6da57057-3939-40bf-a2a2-efde60e08ec1", "final_step_20.png"),
}

# Clean High-Contrast Academic Palette
C_BG = RGBColor(248, 250, 252)       # Pearl White-Slate #F8FAFC
C_WHITE = RGBColor(255, 255, 255)
C_NAVY = RGBColor(15, 23, 42)        # Deep Navy #0F172A
C_SLATE = RGBColor(71, 85, 105)      # Muted Slate #475569
C_BORDER = RGBColor(203, 213, 225)   # Subtle Border #CBD5E1
C_EMERALD = RGBColor(4, 120, 87)     # #047857
C_EMERALD_LT = RGBColor(236, 253, 245)
C_MINT = RGBColor(110, 231, 183)     # #6EE7B7
C_MAROON = RGBColor(139, 21, 56)     # SECAB Maroon #8B1538
C_ROSE_LT = RGBColor(254, 242, 242)
C_RED = RGBColor(220, 38, 38)
C_BLUE = RGBColor(29, 78, 216)       # #1D4ED8
C_BLUE_LT = RGBColor(239, 246, 255)
C_GOLD = RGBColor(217, 119, 6)       # #D97706
C_GOLD_LT = RGBColor(254, 243, 199)
C_GOLD_TXT = RGBColor(253, 230, 138)
C_PURPLE = RGBColor(109, 40, 217)
C_SOFT_SLATE = RGBColor(241, 245, 249)

FONT_MAIN = "Calibri"
TOTAL_SLIDES = 12
PROJECT_TITLE = "E-Waste Classification and Recovery Recommendation Using Data Science"


def _set_bg(slide, color=C_BG):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _rect(slide, x, y, w, h, fill_rgb=C_WHITE, line_rgb=None, line_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.04
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_rgb
    if line_rgb is not None:
        shp.line.color.rgb = line_rgb
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def _textbox(slide, x, y, w, h, text="", font_size=13, bold=False, color=C_NAVY, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT_MAIN
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def _add_picture_fit(slide, img_path, box_x, box_y, box_w, box_h, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.06):
    if frame_bg is not None:
        _rect(slide, box_x, box_y, box_w, box_h, fill_rgb=frame_bg, line_rgb=frame_border, line_pt=1.0, rounded=True)
    avail_w = box_w - 2 * pad
    avail_h = box_h - 2 * pad
    with Image.open(img_path) as im:
        iw, ih = im.size
    img_aspect = iw / ih
    box_aspect = avail_w / avail_h
    if img_aspect >= box_aspect:
        draw_w = avail_w
        draw_h = avail_w / img_aspect
    else:
        draw_h = avail_h
        draw_w = avail_h * img_aspect
    left = box_x + (box_w - draw_w) / 2.0
    top = box_y + (box_h - draw_h) / 2.0
    slide.shapes.add_picture(img_path, Inches(left), Inches(top), width=Inches(draw_w), height=Inches(draw_h))


def _add_chrome(slide, slide_num, title, subtitle):
    _set_bg(slide, C_BG)
    _rect(slide, 0.0, 0.0, 6.666, 0.065, fill_rgb=C_EMERALD)
    _rect(slide, 6.666, 0.0, 6.667, 0.065, fill_rgb=C_MAROON)

    pill = _rect(slide, 0.45, 0.16, 0.56, 0.52, fill_rgb=C_NAVY, rounded=True)
    tfp = pill.text_frame
    tfp.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tfp.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = f"{slide_num:02d}"
    r.font.name = FONT_MAIN
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = C_WHITE

    _textbox(slide, 1.12, 0.12, 8.85, 0.36, title, font_size=22, bold=True, color=C_NAVY)
    _textbox(slide, 1.12, 0.48, 8.85, 0.28, subtitle, font_size=11.5, bold=True, color=C_EMERALD)

    _textbox(
        slide, 9.95, 0.15, 2.93, 0.50,
        "SECAB SIET, Vijayapur\nDept. of MCA (III Semester)",
        font_size=9.8, bold=True, color=C_SLATE, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE
    )
    _rect(slide, 0.45, 0.80, 12.433, 0.02, fill_rgb=C_BORDER)

    # Consistent Branded Footer across ALL 12 Slides
    _rect(slide, 0.0, 6.94, 13.333, 0.03, fill_rgb=C_GOLD)
    _rect(slide, 0.0, 6.97, 13.333, 0.53, fill_rgb=C_NAVY)
    _textbox(
        slide, 0.45, 7.01, 5.20, 0.42,
        "Student: Azhar Fareed Mulla (USN: 2SA25MC002)  |  MCA III Sem",
        font_size=10.5, bold=False, color=C_WHITE, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE
    )
    _textbox(
        slide, 5.55, 7.01, 4.45, 0.42,
        "Guide: Dr. Nisha S. Amin (HOD, Dept. of MCA)",
        font_size=10.5, bold=True, color=C_GOLD_TXT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )
    _textbox(
        slide, 10.10, 7.01, 2.78, 0.42,
        f"E-Waste Data Science  |  Slide {slide_num} / {TOTAL_SLIDES}",
        font_size=10.5, bold=True, color=C_MINT, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE
    )


def _add_bullets(slide, x, y, w, h, bullets, font_size=13.5, space_after=8, text_color=C_NAVY, lead_color=C_EMERALD):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for i, (lead, rest) in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r0 = p.add_run()
        r0.text = "•  " + lead
        r0.font.name = FONT_MAIN
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = lead_color
        if rest:
            r1 = p.add_run()
            r1.text = " " + rest
            r1.font.name = FONT_MAIN
            r1.font.size = Pt(font_size)
            r1.font.bold = False
            r1.font.color.rgb = text_color
    return tb


def build_deck(out_paths):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.500)
    blank = prs.slide_layouts[6]

    # ── SLIDE 1: PROJECT TITLE & INTRODUCTION ─────────────────────────────────
    s1 = prs.slides.add_slide(blank)
    _add_chrome(s1, 1, "Project Title & Introduction", "MCA III Semester Project Progress Presentation  |  EcoReclaim AI")

    _rect(s1, 0.45, 0.94, 7.35, 0.86, fill_rgb=C_SOFT_SLATE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
    _rect(s1, 0.45, 0.94, 0.12, 0.86, fill_rgb=C_MAROON)
    _textbox(
        s1, 0.65, 0.97, 7.05, 0.80,
        "SECAB Association's SECAB INSTITUTE OF ENGINEERING AND TECHNOLOGY, VIJAYAPUR\n"
        "Approved by AICTE, New Delhi  ·  Affiliated to VTU, Belagavi  ·  Department of MCA",
        font_size=11.0, bold=True, color=C_MAROON, valign=MSO_ANCHOR.MIDDLE
    )

    # Exact Project Title requested by User
    _textbox(
        s1, 0.45, 1.92, 7.35, 1.18,
        PROJECT_TITLE,
        font_size=24, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )

    _rect(s1, 0.45, 3.18, 7.35, 2.12, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.2, rounded=True)
    _textbox(s1, 0.62, 3.24, 7.00, 0.30, "SIMPLE INTRODUCTION", font_size=12.5, bold=True, color=C_EMERALD)
    _add_bullets(s1, 0.60, 3.58, 7.05, 1.66, [
        ("Smart Classification:", "Identifies discarded phones, laptops, batteries & PCBs from datasets, photos & videos."),
        ("Metal Recovery Valuation:", "Calculates exact recoverable metals in kg (Gold, Silver, Copper...) & profit in ₹ INR."),
        ("Complete Guidance:", "Suggests safe handling steps, nearby recycling centers, SQLite history & 12-lang Voice AI."),
    ], font_size=12.8, space_after=6)

    # Student & Guide Cards
    _rect(s1, 0.45, 5.42, 3.58, 1.38, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
    _rect(s1, 0.45, 5.42, 3.58, 0.32, fill_rgb=C_NAVY)
    _textbox(s1, 0.55, 5.43, 3.38, 0.30, "PRESENTED BY", font_size=10, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _textbox(
        s1, 0.55, 5.78, 3.38, 0.96,
        "Azhar Fareed Mulla\nUSN: 2SA25MC002  |  MCA III Sem\nDate: 05 Dec 2026 (10 Min + 2 Min Q&A)",
        font_size=11.5, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )

    _rect(s1, 4.22, 5.42, 3.58, 1.38, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
    _rect(s1, 4.22, 5.42, 3.58, 0.32, fill_rgb=C_MAROON)
    _textbox(s1, 4.32, 5.43, 3.38, 0.30, "PROJECT GUIDE", font_size=10, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _textbox(
        s1, 4.32, 5.78, 3.38, 0.96,
        "Dr. Nisha S. Amin\nProject Coordinator & HOD (MCA)\nSIET Vijayapur (VTU Belagavi)",
        font_size=11.5, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )

    # Real Clean E-Waste Facility Photo (#1)
    _add_picture_fit(s1, IMAGES["img_facility_bins"], 8.00, 0.94, 4.88, 5.18, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.08)
    _rect(s1, 8.00, 6.22, 4.88, 0.58, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s1, 8.08, 6.24, 4.72, 0.54,
        "Smart Sorting  ·  Data Science  ·  EcoReclaim AI Platform",
        font_size=11, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # ── SLIDE 2: PROBLEM STATEMENT ────────────────────────────────────────────
    s2 = prs.slides.add_slide(blank)
    _add_chrome(s2, 2, "Problem Statement", "Why Do We Need Smart E-Waste Classification?")

    # Real E-Waste Collection Yard Photo (#2)
    _add_picture_fit(s2, IMAGES["img_ewaste_yard"], 0.45, 0.94, 6.20, 4.80, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.08)
    _rect(s2, 0.45, 5.84, 6.20, 0.96, fill_rgb=C_RED, rounded=True)
    _textbox(
        s2, 0.60, 5.88, 5.90, 0.88,
        "Global Crisis: 62 Million Tonnes/Year Generated\nOnly 22.3% Formally Recycled  |  77.7% Lost or Unregulated",
        font_size=12.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    problems = [
        ("1. Rapidly Growing E-Waste", C_RED,
         "Old phones, laptops, chargers, and batteries are thrown away daily in huge mixed piles."),
        ("2. Slow & Manual Sorting", C_GOLD,
         "Recycling centers sort devices by hand without software tools, causing delays and wrong sorting."),
        ("3. Toxic Health & Soil Hazards", C_MAROON,
         "Harmful materials like Lead, Mercury & Cadmium leak into soil and water if unsafe items aren't flagged."),
        ("4. Hidden Metal Value Loss", C_BLUE,
         "Without Data Science, recyclers cannot easily see exact Gold, Copper & Silver weights (kg) or nearby hubs."),
    ]
    y_cur = 0.94
    for p_title, p_col, p_desc in problems:
        _rect(s2, 6.86, y_cur, 6.02, 1.36, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s2, 6.86, y_cur, 0.14, 1.36, fill_rgb=p_col)
        _textbox(s2, 7.12, y_cur + 0.08, 5.65, 0.36, p_title, font_size=14.5, bold=True, color=p_col)
        _textbox(s2, 7.12, y_cur + 0.46, 5.65, 0.82, p_desc, font_size=12.5, bold=False, color=C_NAVY)
        y_cur += 1.50

    # ── SLIDE 3: OBJECTIVES ───────────────────────────────────────────────────
    s3 = prs.slides.add_slide(blank)
    _add_chrome(s3, 3, "Objectives", "Clear Project Goals Aligned with Research Paper & Present App")

    _rect(s3, 0.45, 0.94, 12.43, 0.54, fill_rgb=C_BLUE_LT, line_rgb=C_BLUE, line_pt=1.0, rounded=True)
    _textbox(
        s3, 0.60, 0.98, 12.13, 0.46,
        "Goal: Convert raw e-waste files and photos into fast classification, metal recovery (kg), and simple action steps.",
        font_size=13, bold=True, color=C_BLUE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # Left 4 Clean Simple Objective Cards
    objs = [
        ("1. Accurate ML Classification & Auto-ML", C_EMERALD,
         "Compare multiple ML models (Random Forest, XGBoost, LightGBM, HistGB) on 15 categories and auto-clean uploaded CSV/Excel/JSON/ZIP files in seconds."),
        ("2. Photo & Video Hardware Inspection", C_BLUE,
         "Analyze device photos & video frames with OpenCV and Gemini Vision, matching against 130 motherboard specs & 1,500 PCB parts."),
        ("3. Green Element-by-Element Metal Yield (kg)", C_GOLD,
         "Show dataset preview first, model results second, and list 9 recoverable metals in kg (Gold, Copper, Silver...) with ₹ INR value."),
        ("4. Database, Voice Copilot & 12 Languages", C_MAROON,
         "Store all history in a 23-table SQLite database, locate 26 recycling hubs, support 12 languages & answer via 2-way Voice AI."),
    ]
    oy = 1.64
    for ot, oc, od in objs:
        _rect(s3, 0.45, oy, 7.55, 1.18, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s3, 0.45, oy, 0.14, 1.18, fill_rgb=oc)
        _textbox(s3, 0.70, oy + 0.06, 7.20, 0.34, ot, font_size=13.5, bold=True, color=oc)
        _textbox(s3, 0.70, oy + 0.40, 7.20, 0.74, od, font_size=11.8, bold=False, color=C_NAVY)
        oy += 1.32

    # Right Clean Metal Recovery & Sustainability Photo (#4)
    _add_picture_fit(s3, IMAGES["img_metals_eco"], 8.20, 1.64, 4.68, 4.35, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.08)
    _rect(s3, 8.20, 6.08, 4.68, 0.72, fill_rgb=C_EMERALD, rounded=True)
    _textbox(
        s3, 8.28, 6.12, 4.52, 0.64,
        "Recoverable Metals: Gold, Silver, Copper,\nAluminum, Tin, Nickel, Cobalt, Palladium & Lithium",
        font_size=10.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # ── SLIDE 4: EXISTING SYSTEM vs PROPOSED SYSTEM ───────────────────────────
    s4 = prs.slides.add_slide(blank)
    _add_chrome(s4, 4, "Existing System vs. Proposed System", "How Our Smart Data Science Platform Improves Recycling Operations")

    # Left Column: Comparison Cards
    _rect(s4, 0.45, 0.94, 7.65, 2.78, fill_rgb=C_ROSE_LT, line_rgb=C_RED, line_pt=1.2, rounded=True)
    _rect(s4, 0.45, 0.94, 7.65, 0.46, fill_rgb=C_RED)
    _textbox(s4, 0.62, 0.97, 7.30, 0.40, "EXISTING SYSTEM  (Manual & Traditional Process)", font_size=13.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _add_bullets(s4, 0.62, 1.48, 7.35, 2.15, [
        ("Manual Inspection:", "Depends fully on human eyes — slow, tiring, and prone to mistakes."),
        ("Limited Data Support:", "Accepts only one clean file format; fails on mixed spreadsheets or photos."),
        ("No Metal Breakdown:", "Does not show exact metal weight (kg) or net ₹ INR profit per batch."),
        ("No Safety / DB Trail:", "Lacks English-friendly alternatives, toxic alerts, or saved database records."),
    ], font_size=12.0, space_after=6, lead_color=C_RED)

    _rect(s4, 0.45, 3.88, 7.65, 2.92, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.2, rounded=True)
    _rect(s4, 0.45, 3.88, 7.65, 0.46, fill_rgb=C_EMERALD)
    _textbox(s4, 0.62, 3.91, 7.30, 0.40, "PROPOSED SYSTEM  (EcoReclaim AI Platform)", font_size=13.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _add_bullets(s4, 0.62, 4.42, 7.35, 2.30, [
        ("Fast Automated ML:", "Runs multiple ML & Auto-ML models automatically in under 2 seconds."),
        ("Accepts Photos & Files:", "Works on device photos/videos plus CSV, Excel, JSON, SQLite & ZIP files."),
        ("Green 9-Metal Report:", "Shows raw data -> accuracy -> green list of 9 metals (kg) & live ₹ INR value."),
        ("All-in-One Guidance:", "Built-in 23-table SQLite DB, 26 hubs, safety alerts & 12-language Voice AI."),
    ], font_size=12.0, space_after=6, lead_color=C_EMERALD)

    # Right Clean Company & Analyst Operations Photo (#3)
    _add_picture_fit(s4, IMAGES["img_company_ops"], 8.30, 0.94, 4.58, 5.02, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.08)
    _rect(s4, 8.30, 6.06, 4.58, 0.74, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s4, 8.38, 6.10, 4.42, 0.66,
        "Modern E-Waste Enterprise Workflow\nFast Triage · Clean Valuation · Safer Workers",
        font_size=10.8, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # ── SLIDE 5: BLOCK DIAGRAM / SYSTEM ARCHITECTURE (MANDATORY) ──────────────
    s5 = prs.slides.add_slide(blank)
    _add_chrome(s5, 5, "Block Diagram / System Architecture  (Mandatory)", "Easy-to-Explain 6-Block Architecture Showing Complete Data Flow")

    _add_picture_fit(s5, IMAGES["arch"], 0.45, 0.94, 12.43, 4.78, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.08)

    cues = [
        ("1–2. Input & Cleaning", C_BLUE, "Accepts files/photos/voice, removes duplicates & scales values."),
        ("3. ML & AI Prediction", C_EMERALD, "Runs Random Forest, XGBoost, LightGBM, HistGB & OpenCV."),
        ("4–5. Yield & Advice", C_GOLD, "Outputs 9 metals in kg, ₹ value, safety rules & 26 hubs."),
        ("6. Database & Export", C_MAROON, "Saves all activity in 23 SQLite tables & exports reports."),
    ]
    for i, (ct, cc, cd) in enumerate(cues):
        cx = 0.45 + i * 3.16
        _rect(s5, cx, 5.84, 2.95, 0.96, fill_rgb=C_WHITE, line_rgb=cc, line_pt=1.3, rounded=True)
        _textbox(s5, cx + 0.12, 5.89, 2.71, 0.30, ct, font_size=11.5, bold=True, color=cc)
        _textbox(s5, cx + 0.12, 6.20, 2.71, 0.56, cd, font_size=10.2, bold=False, color=C_NAVY)

    # ── SLIDE 6: METHODOLOGY / WORKFLOW ───────────────────────────────────────
    s6 = prs.slides.add_slide(blank)
    _add_chrome(s6, 6, "Methodology & Workflow", "5-Step Data Science Process & Model Performance")

    _add_picture_fit(s6, IMAGES["workflow"], 0.45, 0.94, 12.43, 2.22, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.06)
    _add_picture_fit(s6, IMAGES["model_perf"], 0.45, 3.24, 12.43, 2.80, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.06)

    _rect(s6, 0.45, 6.12, 12.43, 0.70, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.2, rounded=True)
    _textbox(
        s6, 0.60, 6.16, 12.13, 0.62,
        "Live Experimental Result (2,500 E-Waste Rows): HistGradientBoosting reached 90.60% accuracy in 1.16s  |  "
        "Estimated Yield: 2,486.53 kg Metals  |  Net Profit: $27,440 (₹23.73 Lakhs)",
        font_size=11.5, bold=True, color=C_EMERALD, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # ── SLIDE 7: TECHNOLOGIES AND TOOLS USED ──────────────────────────────────
    s7 = prs.slides.add_slide(blank)
    _add_chrome(s7, 7, "Technologies and Tools Used", "Simple, Clean Breakdown of Present Software & AI Stack")

    tech_cards = [
        ("1. Programming Language & Web App", C_BLUE, [
            ("Python 3:", "Core language for data science, backend logic & AI processing."),
            ("Streamlit:", "Builds our clean 13-page interactive web app accessible in any browser."),
        ]),
        ("2. Data Science & Machine Learning", C_EMERALD, [
            ("Data Tools:", "Pandas, NumPy, SciPy & OpenPyXL for cleaning and analysis."),
            ("ML Models:", "Scikit-Learn, Random Forest, XGBoost, LightGBM, CatBoost & HistGradientBoosting."),
        ]),
        ("3. AI Vision, Voice & Charts", C_GOLD, [
            ("AI & Vision:", "OpenCV (photos/video frames) + Google Gemini AI & Voice Assistant (2-way speech)."),
            ("Visual Charts:", "Plotly & Matplotlib for clear charts, heatmaps & cost breakdowns."),
        ]),
        ("4. Database, Documents & Testing", C_MAROON, [
            ("Database:", "SQLite3 enterprise database (23 tables, 31.28 MB, live SQL Explorer)."),
            ("Docs & QA:", "ReportLab (PDF), python-pptx (Slides) & Pytest (38/38 Automated Tests Pass)."),
        ]),
    ]
    for idx, (tc_title, tc_col, tc_bullets) in enumerate(tech_cards):
        ci = idx % 2
        ri = idx // 2
        tx = 0.45 + ci * 6.35
        ty = 0.96 + ri * 2.52
        tw, th = 6.08, 2.34
        _rect(s7, tx, ty, tw, th, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s7, tx, ty, tw, 0.48, fill_rgb=tc_col)
        _textbox(s7, tx + 0.16, ty + 0.04, tw - 0.32, 0.40, tc_title, font_size=13.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
        _add_bullets(s7, tx + 0.16, ty + 0.60, tw - 0.32, th - 0.70, tc_bullets, font_size=12.5, space_after=10, lead_color=tc_col)

    _rect(s7, 0.45, 5.98, 12.43, 0.82, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s7, 0.65, 6.04, 12.03, 0.70,
        "Hosted Live on Streamlit Cloud  ·  Version-Controlled on GitHub  ·  Works Online & With Offline Fallbacks",
        font_size=12.5, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # ── SLIDE 8: DATABASE DESIGN ──────────────────────────────────────────────
    s8 = prs.slides.add_slide(blank)
    _add_chrome(s8, 8, "Database Design", "Structured SQLite Database Storing Master Catalogs & User Activity")

    _add_picture_fit(s8, IMAGES["db_schema"], 0.45, 0.94, 7.65, 5.84, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.08)

    _rect(s8, 8.32, 0.94, 4.56, 1.50, fill_rgb=C_NAVY, rounded=True)
    _textbox(s8, 8.48, 1.02, 4.24, 0.34, "DATABASE SUMMARY", font_size=12, bold=True, color=C_GOLD_TXT)
    _textbox(
        s8, 8.48, 1.38, 4.24, 0.96,
        "• Engine: SQLite3 (ewaste_enterprise.db)\n"
        "• Size & Scale: 31.28 MB · 23 Tables\n"
        "• Live Console: Database Page before About",
        font_size=12.2, bold=True, color=C_WHITE
    )

    _rect(s8, 8.32, 2.60, 4.56, 4.18, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
    _rect(s8, 8.32, 2.60, 4.56, 0.46, fill_rgb=C_EMERALD)
    _textbox(s8, 8.48, 2.63, 4.24, 0.40, "KEY TABLES INSIDE DATABASE", font_size=12.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _add_bullets(s8, 8.46, 3.18, 4.28, 3.48, [
        ("Inventory:", "50,000+ e-waste device records (scalable to 1,00,000)."),
        ("Hardware Specs:", "130 motherboards & 1,500 PCB components."),
        ("Rates & Hubs:", "22 live metal prices & 26 recycling centers."),
        ("Safety & Laws:", "14 toxic hazards & 12 CPCB / WEEE standards."),
        ("User History:", "Permanently saves scans, intakes, pickups, ROI & certs."),
    ], font_size=12.0, space_after=8, lead_color=C_EMERALD)

    # ── SLIDE 9: IMPLEMENTATION DETAILS ───────────────────────────────────────
    s9 = prs.slides.add_slide(blank)
    _add_chrome(s9, 9, "Implementation Details", "Key Working Modules Inside the Live Web Application")

    modules = [
        ("1. Auto-Train ML Pipeline", C_EMERALD, [
            ("Any Dataset Support:", "Uploads CSV, Excel, JSON or ZIP and cleans missing/duplicate rows."),
            ("3-Step Clear Display:", "Dataset Preview -> Model Comparison -> Green 9-Metal kg Profit."),
        ]),
        ("2. AI Scan & Classify", C_BLUE, [
            ("Photo & Video Scan:", "Analyzes e-waste images and video clips via OpenCV & Gemini Vision."),
            ("Hardware Matching:", "Identifies weight, category & extractable parts using 130+ boards DB."),
        ]),
        ("3. Recovery & ROI Forecaster", C_GOLD, [
            ("Metal Calculator:", "Estimates Gold, Silver, Copper, Aluminum & Lithium in kg & 14 currencies."),
            ("Plant Economics:", "Projects monthly revenue, operating margin & CO₂ emission savings."),
        ]),
        ("4. Recycling Centers & Safety", C_MAROON, [
            ("Center Locator:", "Finds nearest authorized CPCB hubs from 26 centers & books pickups."),
            ("Hazard Alerts:", "Shows required safety gear (PPE) for toxic Lead, Mercury & batteries."),
        ]),
        ("5. AI Voice Assistant (Astra-GPT)", C_PURPLE, [
            ("2-Way Voice Support:", "Speak into mic & listen to instant spoken replies (STT + WAV TTS)."),
            ("Live Database Query:", "Answers real questions directly from our 23-table SQLite database."),
        ]),
        ("6. 12-Language UI & Database View", C_NAVY, [
            ("Full Translation:", "Instant switch between English, Hindi, Urdu, Arabic & 8 more languages."),
            ("Database Explorer:", "Inspect any table, run queries, and download PPTX / PDF / CSV files."),
        ]),
    ]
    for idx, (mtitle, col, mb) in enumerate(modules):
        ci = idx % 3
        ri = idx // 3
        mx = 0.45 + ci * 4.22
        my = 0.96 + ri * 2.94
        mw, mh = 3.98, 2.76
        _rect(s9, mx, my, mw, mh, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s9, mx, my, mw, 0.48, fill_rgb=col)
        _textbox(s9, mx + 0.14, my + 0.04, mw - 0.28, 0.40, mtitle, font_size=12.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
        _add_bullets(s9, mx + 0.14, my + 0.58, mw - 0.28, mh - 0.68, mb, font_size=11.8, space_after=8, lead_color=col)

    # ── SLIDE 10: SCREENSHOTS / WORKING MODEL DEMONSTRATION ───────────────────
    s10 = prs.slides.add_slide(blank)
    _add_chrome(s10, 10, "Screenshots / Working Model Demonstration", "Actual Screenshots From Our Live Deployed Application")

    _rect(s10, 0.45, 0.90, 12.43, 0.36, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s10, 0.60, 0.92, 12.13, 0.32,
        "Live Cloud Demo: https://ewaste-ai-azhar.streamlit.app/   |   All 13 Pages Running With Zero Errors",
        font_size=11.0, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    shots = [
        (IMAGES["ss_scan"], "1. AI Scan & Classify (100% Stacking Ensemble & Photo/Video Scanner)", C_BLUE),
        (IMAGES["ss_automl"], "2. Auto-ML Cleaning & Model Comparison (HistGradientBoosting 90.60%)", C_EMERALD),
        (IMAGES["ss_green"], "3. Green 9-Metal kg Yield Breakdown ($27,440 / ₹23.73L) in Full Hindi UI", C_EMERALD),
        (IMAGES["ss_astra"], "4. AI Voice Assistant (Astra-GPT Pro) Reading Live 23-Table Database", C_MAROON),
    ]
    for idx, (sp, cap, col) in enumerate(shots):
        ci = idx % 2
        ri = idx // 2
        sx = 0.45 + ci * 6.32
        sy = 1.34 + ri * 2.76
        sw, sh = 6.10, 2.66
        _rect(s10, sx, sy, sw, sh, fill_rgb=C_NAVY, line_rgb=col, line_pt=1.4, rounded=True)
        _add_picture_fit(s10, sp, sx + 0.06, sy + 0.05, sw - 0.12, sh - 0.38, frame_bg=None, pad=0.02)
        _rect(s10, sx, sy + sh - 0.31, sw, 0.31, fill_rgb=col)
        _textbox(s10, sx + 0.10, sy + sh - 0.30, sw - 0.20, 0.29, cap, font_size=10.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # ── SLIDE 11: CURRENT PROGRESS & EXPECTED OUTCOMES ────────────────────────
    s11 = prs.slides.add_slide(blank)
    _add_chrome(s11, 11, "Current Progress & Expected Outcomes", "96% Work Completed (Exceeds 90% Notice Target)  |  Real-World Benefits")

    _add_picture_fit(s11, IMAGES["progress"], 0.45, 0.94, 6.45, 4.94, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.08)
    _rect(s11, 0.45, 5.96, 6.45, 0.84, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s11, 0.60, 6.00, 6.15, 0.76,
        "Current Progress: ~96% Completed (Notice Requirement: >= 90%)\n"
        "Quality Check: 38 / 38 Automated Tests Passing · Live Deployed",
        font_size=12.0, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    outcomes = [
        ("1. Cleaner & Safer Environment", C_EMERALD, [
            ("Stops Toxic Pollution:", "Identifies hazardous Lead, Mercury & Cadmium early to avoid unsafe dumping."),
            ("Safe Disposal Routing:", "Directs waste strictly to 26 authorized CPCB/WEEE recycling centers."),
        ]),
        ("2. Higher Metal Recovery & Profit", C_GOLD, [
            ("Clear kg & INR Value:", "Transparent breakdown of 9 recoverable metals stops hidden scrap value loss."),
            ("Better Decisions:", "Shows realistic plant ROI and profit margin across 14 currencies."),
        ]),
        ("3. Simple For Every User", C_BLUE, [
            ("12 Languages + Voice:", "Even non-technical staff can use voice & regional languages easily."),
            ("Complete Record Trail:", "Every prediction, pickup & certificate stays saved in SQLite."),
        ]),
    ]
    oy = 0.94
    for ot, oc, ob in outcomes:
        _rect(s11, 7.12, oy, 5.76, 1.84, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s11, 7.12, oy, 0.14, 1.84, fill_rgb=oc)
        _textbox(s11, 7.36, oy + 0.08, 5.38, 0.34, ot, font_size=13.5, bold=True, color=oc)
        _add_bullets(s11, 7.34, oy + 0.44, 5.42, 1.32, ob, font_size=12.0, space_after=6, lead_color=oc)
        oy += 1.98

    # ── SLIDE 12: THANK YOU & QUESTIONNAIRES (Q&A) ────────────────────────────
    s12 = prs.slides.add_slide(blank)
    _add_chrome(s12, 12, "Thank You & Questions (Q&A)", "10-Minute Presentation Complete  |  2-Minute Questionnaires Welcome")

    _rect(s12, 0.45, 0.96, 7.75, 1.84, fill_rgb=C_NAVY, rounded=True)
    _rect(s12, 0.45, 0.96, 7.75, 0.10, fill_rgb=C_EMERALD)
    _textbox(
        s12, 0.70, 1.12, 7.25, 0.70,
        "Thank You!",
        font_size=36, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )
    _textbox(
        s12, 0.70, 1.86, 7.25, 0.80,
        f"{PROJECT_TITLE}\nReady for Questionnaires (2 Min Q&A) & Live Working Demo",
        font_size=12.2, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    _rect(s12, 0.45, 2.94, 7.75, 1.76, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.2, rounded=True)
    _textbox(s12, 0.65, 3.02, 7.35, 0.32, "LIVE APPLICATION & SOURCE CODE", font_size=12.5, bold=True, color=C_EMERALD)
    _add_bullets(s12, 0.65, 3.38, 7.35, 1.24, [
        ("Live Web App:", "https://ewaste-ai-azhar.streamlit.app/"),
        ("GitHub Repository:", "https://github.com/azharlionkgf/ewaste-ai"),
        ("Verification:", "38 / 38 Automated Pytest Checks Passing  |  96% Project Complete"),
    ], font_size=12.2, space_after=6, lead_color=C_EMERALD)

    _rect(s12, 0.45, 4.84, 7.75, 1.96, fill_rgb=C_WHITE, line_rgb=C_MAROON, line_pt=1.4, rounded=True)
    _rect(s12, 0.45, 4.84, 7.75, 0.38, fill_rgb=C_MAROON)
    _textbox(s12, 0.65, 4.86, 7.35, 0.34, "SECAB INSTITUTE OF ENGINEERING AND TECHNOLOGY, VIJAYAPUR", font_size=11.0, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _textbox(
        s12, 0.65, 5.30, 3.60, 1.40,
        "Presented By:\nAzhar Fareed Mulla\nUSN: 2SA25MC002\nMCA — III Semester",
        font_size=13.0, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )
    _textbox(
        s12, 4.35, 5.30, 3.65, 1.40,
        "Guided & Coordinated By:\nDr. Nisha S. Amin\nHead, Department of MCA\nSIET Vijayapur (VTU Belagavi)",
        font_size=13.0, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )

    _add_picture_fit(s12, IMAGES["thankyou"], 8.40, 0.96, 4.48, 5.10, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.14)
    _rect(s12, 8.40, 6.16, 4.48, 0.64, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s12, 8.48, 6.18, 4.32, 0.60,
        "Circular Economy  ×  Data Science\nQuestions Welcome!",
        font_size=11.2, bold=True, color=C_GOLD_TXT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    assert len(prs.slides) == 12, f"Expected 12 slides, got {len(prs.slides)}"
    for p in out_paths:
        os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
        prs.save(p)
        print(f"SAVED PPTX ({len(prs.slides)} slides, {os.path.getsize(p):,} bytes): {p}")


if __name__ == "__main__":
    targets = [
        os.path.join(REPO_ROOT, "docs", "EcoReclaim_AI_Progress_Presentation_12Slides.pptx"),
        os.path.join(ARTIFACTS_DIR, "EcoReclaim_AI_Progress_Presentation_12Slides.pptx"),
    ]
    build_deck(targets)
