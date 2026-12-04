"""
Build a polished 12-Slide MCA III Semester Project Progress Presentation (.pptx)
strictly aligned with the SECAB Institute of Engineering & Technology, Vijayapur Notice.

Student : Azhar Fareed Mulla (USN: 2SA25MC002)
Guide   : Dr. Nisha S. Amin (Project Guide, Coordinator & HOD, Dept. of MCA)
Project : EcoReclaim AI — Intelligent E-Waste Classification, Multi-Modal Generative AI & Recovery Recommendation
"""

import os
import shutil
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
    "hero": os.path.join(ARTIFACTS_DIR, "hero_ewaste_1796411168618.jpg"),
    "thankyou": os.path.join(ARTIFACTS_DIR, "thankyou_emblem_1796411102350.jpg"),
    "problem": os.path.join(ASSETS_DIR, "problem_chart.png"),
    "arch": os.path.join(ASSETS_DIR, "arch_diagram.png"),
    "workflow": os.path.join(ASSETS_DIR, "workflow_diagram.png"),
    "model_perf": os.path.join(ASSETS_DIR, "model_perf_chart.png"),
    "db_schema": os.path.join(ASSETS_DIR, "db_schema_diagram.png"),
    "progress": os.path.join(ASSETS_DIR, "progress_chart.png"),
    "ss_scan": os.path.join(ARTIFACTS_DIR, "browser_evidence", "6da57057-3939-40bf-a2a2-efde60e08ec1", "final_step_32.png"),
    "ss_automl": os.path.join(ARTIFACTS_DIR, "browser_evidence", "170c5050-9143-49c2-af5c-0c5fe4482399", "final_step_51.png"),
    "ss_green": os.path.join(ARTIFACTS_DIR, "browser_evidence", "297c8c58-5f8e-482b-a503-06e93e144569", "final_step_32.png"),
    "ss_astra": os.path.join(ARTIFACTS_DIR, "browser_evidence", "6da57057-3939-40bf-a2a2-efde60e08ec1", "final_step_20.png"),
}

# Palette
C_BG = RGBColor(248, 250, 252)       # Pearl Slate #F8FAFC
C_WHITE = RGBColor(255, 255, 255)
C_NAVY = RGBColor(15, 23, 42)        # Deep Navy #0F172A
C_SLATE = RGBColor(71, 85, 105)      # #475569
C_BORDER = RGBColor(203, 213, 225)   # #CBD5E1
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


def _set_bg(slide, color=C_BG):
    bg = slide.background
    fill = bg.fill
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


def _textbox(slide, x, y, w, h, text="", font_size=12, bold=False, color=C_NAVY, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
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
    # Top tricolor/institutional bar
    _rect(slide, 0.0, 0.0, 6.666, 0.065, fill_rgb=C_EMERALD)
    _rect(slide, 6.666, 0.0, 6.667, 0.065, fill_rgb=C_MAROON)

    # Number pill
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

    # Slide title & notice subtitle
    _textbox(slide, 1.12, 0.12, 8.85, 0.36, title, font_size=21, bold=True, color=C_NAVY)
    _textbox(slide, 1.12, 0.47, 8.85, 0.28, subtitle, font_size=11, bold=True, color=C_EMERALD)

    # Right college tag
    _textbox(
        slide, 9.95, 0.15, 2.93, 0.50,
        "SECAB SIET, Vijayapur\nDept. of MCA (III Semester)",
        font_size=9.5, bold=True, color=C_SLATE, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE
    )
    _rect(slide, 0.45, 0.80, 12.433, 0.02, fill_rgb=C_BORDER)

    # Consistent Footer Bar across ALL 12 Slides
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
        f"EcoReclaim AI  |  Slide {slide_num} / {TOTAL_SLIDES}",
        font_size=10.5, bold=True, color=C_MINT, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE
    )


def _add_bullets(slide, x, y, w, h, bullets, font_size=12.5, space_after=6, text_color=C_NAVY):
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
        r0.text = "▪  " + lead
        r0.font.name = FONT_MAIN
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = C_EMERALD if text_color == C_NAVY else text_color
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
    _add_chrome(s1, 1, "Project Title & Introduction", "Project Progress Presentation  |  MCA III Semester (Notice Component #1)")

    # Institutional Banner Card
    _rect(s1, 0.45, 0.94, 7.50, 0.88, fill_rgb=C_SOFT_SLATE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
    _rect(s1, 0.45, 0.94, 0.12, 0.88, fill_rgb=C_MAROON)
    _textbox(
        s1, 0.65, 0.98, 7.20, 0.80,
        "SECAB Association's SECAB INSTITUTE OF ENGINEERING & TECHNOLOGY, VIJAYAPUR\n"
        "Approved by AICTE, New Delhi  ·  Affiliated to VTU, Belagavi  ·  Department of MCA",
        font_size=11.2, bold=True, color=C_MAROON, valign=MSO_ANCHOR.MIDDLE
    )

    # Full Project Title
    _textbox(
        s1, 0.45, 1.94, 7.50, 1.24,
        "EcoReclaim AI: Intelligent E-Waste Classification, Multi-Modal Generative AI & Recovery Recommendation Using Data Science",
        font_size=21, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )

    # Concise Project Introduction Card
    _rect(s1, 0.45, 3.26, 7.50, 2.02, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.2, rounded=True)
    _textbox(s1, 0.62, 3.33, 7.15, 0.30, "PROJECT INTRODUCTION", font_size=12, bold=True, color=C_EMERALD)
    _add_bullets(s1, 0.60, 3.65, 7.20, 1.56, [
        ("Unified AI Platform:", "Converts e-waste photos, teardown videos & heterogeneous spreadsheets into actionable recovery schedules."),
        ("Multi-Model Intelligence:", "Combines 6 benchmark classifiers (RF, XGBoost, LightGBM, CatBoost, DNN, Stacking) & 8 live Auto-ML models."),
        ("End-to-End Operations:", "Delivers 9-metal kilogram (kg) valuation, 2-way voice Astra-GPT Pro, 3D PCB Twin & CPCB/WEEE compliance."),
    ], font_size=11.5, space_after=5)

    # Presenter & Guide Cards
    _rect(s1, 0.45, 5.40, 3.66, 1.40, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
    _rect(s1, 0.45, 5.40, 3.66, 0.32, fill_rgb=C_NAVY)
    _textbox(s1, 0.55, 5.41, 3.45, 0.30, "PRESENTED BY", font_size=10, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _textbox(
        s1, 0.55, 5.76, 3.45, 0.98,
        "Azhar Fareed Mulla\nUSN: 2SA25MC002  |  MCA III Semester\nDate: 05 Dec 2026 (10 Min + 2 Min Q&A)",
        font_size=11.2, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )

    _rect(s1, 4.29, 5.40, 3.66, 1.40, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
    _rect(s1, 4.29, 5.40, 3.66, 0.32, fill_rgb=C_MAROON)
    _textbox(s1, 4.39, 5.41, 3.45, 0.30, "GUIDED & COORDINATED BY", font_size=10, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _textbox(
        s1, 4.39, 5.76, 3.45, 0.98,
        "Dr. Nisha S. Amin\nProject Guide, Coordinator & HOD (MCA)\nSIET Vijayapur · VTU Belagavi",
        font_size=11.2, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )

    # Right Hero Artwork
    _add_picture_fit(s1, IMAGES["hero"], 8.15, 0.94, 4.73, 5.18, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.10)
    _rect(s1, 8.15, 6.22, 4.73, 0.58, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s1, 8.22, 6.24, 4.59, 0.54,
        "15 Classes  ·  9 Metals (kg)  ·  23 SQLite Tables  ·  12 Languages",
        font_size=10.5, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # ── SLIDE 2: PROBLEM STATEMENT ────────────────────────────────────────────
    s2 = prs.slides.add_slide(blank)
    _add_chrome(s2, 2, "Problem Statement", "Notice Component #2  |  Global E-Waste Crisis, Yield Loss & Toxic Risk")

    _add_picture_fit(s2, IMAGES["problem"], 0.45, 0.95, 6.35, 5.82, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.10)

    problems = [
        ("1. Unsystematic & Slow Manual Triage", C_RED,
         "Over 77.7% (48.2 Mt) of global e-waste bypasses formal recycling. Yard staff sort PCBs, batteries, and CRTs manually without data-driven triage."),
        ("2. Precious Metal Economic Loss (18–30%)", C_GOLD,
         "Manual sorting misjudges true element yields of Gold (Au), Palladium (Pd), Silver (Ag), Copper (Cu), Cobalt (Co) & Lithium (Li)."),
        ("3. Severe Toxic & Safety Hazards", C_MAROON,
         "Informal burning and acid baths leach Lead (Pb), Mercury (Hg), Cadmium (Cd) & BFRs into groundwater without automated PPE warnings."),
        ("4. Data Fragmentation & Language Gap", C_BLUE,
         "Facilities receive messy CSV/XLSX/JSON/ZIP files and hardware photos with no SQLite audit trail or regional-language voice guidance."),
    ]
    y_cur = 0.95
    for p_title, p_col, p_desc in problems:
        _rect(s2, 6.98, y_cur, 5.90, 1.34, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s2, 6.98, y_cur, 0.14, 1.34, fill_rgb=p_col)
        _textbox(s2, 7.22, y_cur + 0.08, 5.55, 0.34, p_title, font_size=13.5, bold=True, color=p_col)
        _textbox(s2, 7.22, y_cur + 0.44, 5.55, 0.82, p_desc, font_size=11.5, bold=False, color=C_NAVY)
        y_cur += 1.49

    # ── SLIDE 3: OBJECTIVES ───────────────────────────────────────────────────
    s3 = prs.slides.add_slide(blank)
    _add_chrome(s3, 3, "Objectives", "Notice Component #3  |  SMART Research & Engineering Goals")

    _rect(s3, 0.45, 0.94, 12.43, 0.52, fill_rgb=C_BLUE_LT, line_rgb=C_BLUE, line_pt=1.0, rounded=True)
    _textbox(
        s3, 0.60, 0.98, 12.13, 0.44,
        "Primary Objective: Convert raw e-waste images, videos, and heterogeneous datasets into verified yield valuation, hazard audits & circular dispatch.",
        font_size=12, bold=True, color=C_BLUE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    objs = [
        ("01", "Dual Vision & Ensemble Classification", C_EMERALD,
         "Benchmark 6 pre-trained classifiers (RF, Stacking, XGBoost, LightGBM, CatBoost, DNN) alongside OpenCV & Gemini Vision across 15 categories."),
        ("02", "Sub-Second Universal Auto-ML", C_BLUE,
         "Ingest CSV, Excel, JSON, SQLite, Parquet, XML & ZIP; standardize schemas and rank 8 selectable Auto-ML models (<1.2s Express training)."),
        ("03", "Element-Wise Green Yield (kg & INR)", C_EMERALD,
         "Report raw dataset preview first, pipeline metrics second, and 9 recoverable metals in kilograms (kg) & 14 currencies with daily ₹ INR rates."),
        ("04", "Astra-GPT Pro Voice & 3D PCB Twin", C_GOLD,
         "Deploy 2-way multilingual voice STT/TTS + 7 live SQLite tools alongside an interactive Three.js WebGL 3D PCB Digital Twin."),
        ("05", "Enterprise SQLite & CPCB Ledger", C_MAROON,
         "Persist every scan, intake, pickup, ROI forecast & SHA-256 certificate across 23 relational SQLite tables aligned with CPCB/WEEE/RoHS."),
        ("06", "Full 12-Language UI Accessibility", C_PURPLE,
         "Provide seamless runtime localization in Hindi, Urdu, Arabic (RTL), and 9 global languages with zero English-only backend lock-in."),
    ]
    for idx, (num, title, col, desc) in enumerate(objs):
        col_i = idx % 3
        row_i = idx // 3
        cx = 0.45 + col_i * 4.22
        cy = 1.64 + row_i * 2.62
        cw, ch = 3.98, 2.44
        _rect(s3, cx, cy, cw, ch, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s3, cx, cy, cw, 0.44, fill_rgb=col)
        _textbox(s3, cx + 0.14, cy + 0.04, cw - 0.28, 0.36, f"{num}  ·  {title}", font_size=12, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
        _textbox(s3, cx + 0.16, cy + 0.56, cw - 0.32, ch - 0.70, desc, font_size=12, bold=False, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE)

    # ── SLIDE 4: EXISTING SYSTEM vs PROPOSED SYSTEM ───────────────────────────
    s4 = prs.slides.add_slide(blank)
    _add_chrome(s4, 4, "Existing System vs. Proposed System", "Notice Components #4 & #5  |  Comparative Advantage of EcoReclaim AI")

    # Left: Existing System
    _rect(s4, 0.45, 0.96, 6.08, 4.74, fill_rgb=C_ROSE_LT, line_rgb=C_RED, line_pt=1.3, rounded=True)
    _rect(s4, 0.45, 0.96, 6.08, 0.52, fill_rgb=C_RED)
    _textbox(s4, 0.62, 1.00, 5.74, 0.44, "EXISTING SYSTEM  (Manual & Legacy Limitations)", font_size=14, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _add_bullets(s4, 0.65, 1.62, 5.68, 3.94, [
        ("Manual Visual Triage:", "Subjective operator inspection leads to slow throughput and high misclassification across shifts."),
        ("Static Rule Lookups:", "Fixed disposal heuristics (e.g., all batteries treated identically) ignore component-level alloys."),
        ("Single-Format Pipeline:", "Academic scripts accept only clean static CSVs; fail on XLSX, JSON, SQLite, XML, or ZIP batches."),
        ("Opaque Prediction Output:", "Emits only a label without kilogram metal yield breakdown, currency revenue, or ROI timeline."),
        ("Zero Multimodal / Voice UX:", "No 2-way voice assistant, 3D board visualization, or non-English regional worker support."),
        ("No Persistent Vault:", "Analysis results vanish after session exit with no SHA-256 certificate or CPCB compliance link."),
    ], font_size=11.8, space_after=8, text_color=C_NAVY)

    # Right: Proposed System
    _rect(s4, 6.80, 0.96, 6.08, 4.74, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.3, rounded=True)
    _rect(s4, 6.80, 0.96, 6.08, 0.52, fill_rgb=C_EMERALD)
    _textbox(s4, 6.97, 1.00, 5.74, 0.44, "PROPOSED SYSTEM  (EcoReclaim AI Enterprise)", font_size=14, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _add_bullets(s4, 7.00, 1.62, 5.68, 3.94, [
        ("Dual Vision + 130-Board Match:", "OpenCV + ResNet50V2/YOLOv8 + Gemini Vision cross-matched with 1,500 PCB parts & 130 boards."),
        ("6 Ensembles + 8 Auto-ML:", "Benchmark ensembles (99.95–100%) plus Express Auto-ML (HistGradientBoosting 90.60% in 1.16s)."),
        ("Universal Format Normalizer:", "Auto-transposes and cleans CSV, XLSX, JSON, Parquet, SQLite, XML, ZIP & teardown videos."),
        ("Green 9-Metal Schedule:", "Strictly displays Raw Preview -> Pipeline Result -> Green #00FF7F kg yield in 14 currencies."),
        ("Astra-GPT Pro Voice & 3D:", "2-way voice STT/TTS in any language + 7 live SQLite tools + Three.js WebGL 3D PCB Twin."),
        ("23-Table SQLite & CPCB:", "Permanent CRUD vault (31.28 MB), Explorer Console, 26 recycling hubs & SHA-256 certificates."),
    ], font_size=11.8, space_after=8, text_color=C_NAVY)

    # Bottom KPI bar
    _rect(s4, 0.45, 5.84, 12.43, 0.94, fill_rgb=C_NAVY, rounded=True)
    kpis = [
        ("1.16s Latency", "End-to-End Auto-ML"),
        ("9 Metals in kg", "Au, Ag, Cu, Pd, Co, Sn, Ni, Al, Li"),
        ("12 Languages + RTL", "Voice + Full App Runtime UI"),
        ("23 SQLite Tables", "SHA-256 Compliance & Explorer"),
    ]
    for i, (k_val, k_sub) in enumerate(kpis):
        kx = 0.65 + i * 3.05
        _textbox(s4, kx, 5.91, 2.85, 0.36, k_val, font_size=14, bold=True, color=C_MINT, align=PP_ALIGN.CENTER)
        _textbox(s4, kx, 6.29, 2.85, 0.38, k_sub, font_size=10, bold=False, color=C_WHITE, align=PP_ALIGN.CENTER)

    # ── SLIDE 5: BLOCK DIAGRAM / SYSTEM ARCHITECTURE (MANDATORY) ──────────────
    s5 = prs.slides.add_slide(blank)
    _add_chrome(s5, 5, "Block Diagram & System Architecture  (Mandatory)", "Notice Component #6  |  Modular Layered Pipeline & Data-Flow Architecture")

    _add_picture_fit(s5, IMAGES["arch"], 0.45, 0.92, 12.43, 4.92, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.06)

    callouts = [
        ("Layer 1: Multimodal Capture", C_BLUE, "Ingests images, video, 2-way voice mic & mixed files in 12 languages."),
        ("Layer 2: Prep & Dual AI", C_EMERALD, "Standardizes schemas, removes noise & runs 6 Ensembles / 8 Auto-ML."),
        ("Layer 3: Copilot & Assay", C_GOLD, "Executes 7 live SQLite tools, 3D PCB Twin & 9-metal kg valuation."),
        ("Layer 4: Vault & CPCB", C_PURPLE, "Persists 23 SQLite tables, 26 pickup hubs & SHA-256 certificates."),
    ]
    for i, (ct, cc, cd) in enumerate(callouts):
        cx = 0.45 + i * 3.16
        _rect(s5, cx, 5.93, 2.95, 0.90, fill_rgb=C_WHITE, line_rgb=cc, line_pt=1.2, rounded=True)
        _textbox(s5, cx + 0.10, 5.97, 2.75, 0.28, ct, font_size=10.5, bold=True, color=cc)
        _textbox(s5, cx + 0.10, 6.26, 2.75, 0.52, cd, font_size=9.5, bold=False, color=C_NAVY)

    # ── SLIDE 6: METHODOLOGY / WORKFLOW ───────────────────────────────────────
    s6 = prs.slides.add_slide(blank)
    _add_chrome(s6, 6, "Methodology & End-to-End Workflow", "Notice Component #7  |  6-Stage Processing Pipeline & Empirical Benchmarks")

    _add_picture_fit(s6, IMAGES["workflow"], 0.45, 0.92, 12.43, 2.16, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.05)
    _add_picture_fit(s6, IMAGES["model_perf"], 0.45, 3.16, 12.43, 2.86, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.06)

    _rect(s6, 0.45, 6.10, 12.43, 0.72, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.2, rounded=True)
    _textbox(
        s6, 0.60, 6.14, 12.13, 0.64,
        "Verified 2,500-Row Toxicity Auto-ML Run:  HistGradientBoosting 90.60% in 1.16s  ->  "
        "2,486.526 kg Total Recoverable Yield (Au 0.120 kg, Cu 918.277 kg, Al 1,171.595 kg, Li 28.498 kg...)  ->  "
        "$27,440.19 (₹2,373,576) Net Revenue (82% Margin)",
        font_size=11.0, bold=True, color=C_EMERALD, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # ── SLIDE 7: TECHNOLOGIES AND TOOLS USED ──────────────────────────────────
    s7 = prs.slides.add_slide(blank)
    _add_chrome(s7, 7, "Technologies & Tools Used", "Notice Component #8  |  Full-Stack AI, Voice, 3D WebGL, Database & QA Stack")

    tech_cards = [
        ("1. Machine Learning & Computer Vision", C_EMERALD, C_EMERALD_LT, [
            ("Core Language:", "Python 3.12 · NumPy · Pandas · SciPy"),
            ("Deep Vision:", "TensorFlow / Keras (ResNet50V2) · Ultralytics YOLOv8 · OpenCV"),
            ("Tabular Ensembles:", "Scikit-Learn · XGBoost · LightGBM · CatBoost · MLP DNN"),
            ("Feature Pipeline:", "Leak-free Train/Val/Test split, IQR capping, StandardScaler"),
        ]),
        ("2. Generative AI & Bidirectional Voice", C_GOLD, C_GOLD_LT, [
            ("SDK & Models:", "Google GenAI SDK · Gemini Flash Vision & Audio STT"),
            ("Speech Synthesis:", "Gemini 3.8 Flash TTS (24kHz mono 16-bit RIFF WAV)"),
            ("Agentic Tools:", "7 Live SQLite Query & ROI Calculator Function Tools"),
            ("Offline Continuity:", "Web Speech API (window.speechSynthesis) + Offline Fallback"),
        ]),
        ("3. Frontend, 3D Visualization & i18n", C_BLUE, C_BLUE_LT, [
            ("Web Framework:", "Streamlit v1.64 Enterprise Portal (13 Interactive Modules)"),
            ("3D Digital Twin:", "Three.js WebGL Interactive PCB Hologram Component Inspector"),
            ("Analytics Plots:", "Plotly Interactive Charts · Matplotlib (300 DPI) · Seaborn"),
            ("Localization:", "Thread-safe Runtime Wrapper (1,192 terms · 12 Langs · RTL)"),
        ]),
        ("4. Database, Documents, Security & QA", C_MAROON, C_ROSE_LT, [
            ("Relational DB:", "SQLite3 Enterprise Vault (31.28 MB · 23 Tables · SQL Console)"),
            ("Security & Ledger:", "SHA-256 Cryptographic Audit Hashing · Isolated Vault CRUD"),
            ("Doc Generators:", "ReportLab (IEEE Research PDFs & Certs) · python-pptx · OpenPyXL"),
            ("QA & Hosting:", "Pytest + Streamlit AppTest (37/37 Pass) · Streamlit Cloud"),
        ]),
    ]
    for idx, (tc_title, tc_col, tc_bg, tc_bullets) in enumerate(tech_cards):
        ci = idx % 2
        ri = idx // 2
        tx = 0.45 + ci * 6.35
        ty = 0.95 + ri * 2.52
        tw, th = 6.08, 2.36
        _rect(s7, tx, ty, tw, th, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s7, tx, ty, tw, 0.44, fill_rgb=tc_col)
        _textbox(s7, tx + 0.14, ty + 0.04, tw - 0.28, 0.36, tc_title, font_size=12.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
        _add_bullets(s7, tx + 0.14, ty + 0.52, tw - 0.28, th - 0.62, tc_bullets, font_size=11.0, space_after=5)

    _rect(s7, 0.45, 5.98, 12.43, 0.82, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s7, 0.65, 6.04, 12.03, 0.70,
        "Repository Architecture:  src/ (9 Domain Engines)  ·  app/ (UI, Auto-ML & 3D Twin)  ·  data/ (23-Table SQLite DB)  ·  "
        "docs/ (IEEE Research PDFs & Deck)  ·  tests/ (37 Automated Tests)",
        font_size=11.2, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # ── SLIDE 8: DATABASE DESIGN ──────────────────────────────────────────────
    s8 = prs.slides.add_slide(blank)
    _add_chrome(s8, 8, "Database Design  (Relational Schema & Vault)", "Notice Component #9  |  ewaste_enterprise.db (23 Tables · 31.28 MB) & Live SQL Console")

    _add_picture_fit(s8, IMAGES["db_schema"], 0.45, 0.94, 8.05, 5.84, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.06)

    # Right DB Stats Stack
    _rect(s8, 8.68, 0.94, 4.20, 1.50, fill_rgb=C_NAVY, rounded=True)
    _textbox(s8, 8.82, 1.02, 3.92, 0.32, "ENTERPRISE SQLITE STORAGE", font_size=11, bold=True, color=C_GOLD_TXT)
    _textbox(
        s8, 8.82, 1.36, 3.92, 1.00,
        "• ewaste_enterprise.db: 31.28 MB\n"
        "• 23 Relational Tables (8 Core + 8 Vault)\n"
        "• Secondary Log Store: ewaste_history.db",
        font_size=11.2, bold=True, color=C_WHITE
    )

    _rect(s8, 8.68, 2.58, 4.20, 2.26, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
    _rect(s8, 8.68, 2.58, 4.20, 0.40, fill_rgb=C_BLUE)
    _textbox(s8, 8.80, 2.60, 3.96, 0.36, "VERIFIED TABLE VOLUME", font_size=11.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _add_bullets(s8, 8.80, 3.06, 3.96, 1.72, [
        ("Inventory:", "50,000 rows (scales to 1,00,000)."),
        ("Logs & PCB:", "5,000 logs + 1,500 PCB parts."),
        ("Boards Catalog:", "130 indexed motherboard specs."),
        ("Ref Tables:", "26 Hubs · 22 Metals · 14 Toxins · 12 Laws."),
    ], font_size=11.0, space_after=4)

    _rect(s8, 8.68, 4.98, 4.20, 1.80, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.2, rounded=True)
    _textbox(s8, 8.82, 5.04, 3.92, 0.34, "LIVE DATABASE CONSOLE & AUDIT", font_size=11.2, bold=True, color=C_EMERALD)
    _add_bullets(s8, 8.80, 5.40, 3.96, 1.30, [
        ("Database Page:", "Dedicated sidebar explorer before About."),
        ("Interactive SQL:", "Read-only query runner & CSV export."),
        ("Audit Security:", "SHA-256 hashed certificates & pickups."),
    ], font_size=10.8, space_after=4)

    # ── SLIDE 9: IMPLEMENTATION DETAILS ───────────────────────────────────────
    s9 = prs.slides.add_slide(blank)
    _add_chrome(s9, 9, "Implementation Details", "Notice Component #10  |  Core Engineering Modules & Production Workflows")

    modules = [
        ("app/auto_ml_pipeline.py", "Universal Format & Auto-ML Engine", C_EMERALD, [
            ("Canonical Converter:", "Normalizes CSV, XLSX, JSON, Parquet, XML & ZIP; auto-transposes tables."),
            ("Ordered UI Flow:", "Raw Preview -> Model Leaderboard -> Green #00FF7F 9-Metal kg Revenue."),
        ]),
        ("src/astra_ai_engine.py", "Astra-GPT Pro (Voice + 7 Live Tools)", C_GOLD, [
            ("Bidirectional Voice:", "st.audio_input STT + Gemini 3.8 Flash 24kHz WAV TTS + Web Speech fallback."),
            ("7 Live DB Tools:", "Queries inventory, metal rates, boards, hubs, toxins, CPCB laws & ROI."),
        ]),
        ("src/st_i18n_runtime.py", "12-Language Runtime Localization", C_BLUE, [
            ("Zero-Mutation Wrap:", "Intercepts Streamlit widgets & HTML with thread-local guard (1,192 terms)."),
            ("Global RTL + LTR:", "Instant UI switch across Hindi, Urdu, Arabic RTL & 9 other languages."),
        ]),
        ("app/three_d_viewer.py", "3D PCB Twin & Hardware Assay", C_PURPLE, [
            ("Three.js WebGL:", "Interactive 3D holographic PCB inspection of BGA, gold pins & capacitors."),
            ("130-Board Matcher:", "Maps photo/video detections against verified gold/copper/palladium specs."),
        ]),
        ("src/centers_engine.py", "Hub Dispatch & Safety Compliance", C_MAROON, [
            ("Nearest Hubs:", "Haversine locator for 26 certified recycling centers + doorstep pickup."),
            ("Stop-Work Audits:", "Enforces Pb/Hg/Cd PPE rules & CPCB/WEEE/RoHS SHA-256 certificates."),
        ]),
        ("app/streamlit_app.py", "Enterprise Portal & Database Explorer", C_NAVY, [
            ("13-Page Workspace:", "Dual Vision Scanner, Auto-ML, ROI Forecaster, Activity & Database UI."),
            ("Resilient Design:", "Dual Guest/Account vault persistence & graceful offline API continuity."),
        ]),
    ]
    for idx, (fname, mtitle, col, mb) in enumerate(modules):
        ci = idx % 3
        ri = idx // 3
        mx = 0.45 + ci * 4.22
        my = 0.96 + ri * 2.94
        mw, mh = 3.98, 2.76
        _rect(s9, mx, my, mw, mh, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s9, mx, my, mw, 0.56, fill_rgb=col)
        _textbox(s9, mx + 0.14, my + 0.03, mw - 0.28, 0.25, fname, font_size=10.5, bold=True, color=C_GOLD_TXT if col == C_NAVY else C_WHITE)
        _textbox(s9, mx + 0.14, my + 0.27, mw - 0.28, 0.26, mtitle, font_size=11.5, bold=True, color=C_WHITE)
        _add_bullets(s9, mx + 0.12, my + 0.66, mw - 0.24, mh - 0.78, mb, font_size=11.0, space_after=7)

    # ── SLIDE 10: SCREENSHOTS / WORKING MODEL DEMONSTRATION ───────────────────
    s10 = prs.slides.add_slide(blank)
    _add_chrome(s10, 10, "Screenshots & Working Model Demonstration", "Notice Component #11  |  Live Production Verification at https://ewaste-ai-azhar.streamlit.app/")

    _rect(s10, 0.45, 0.90, 12.43, 0.36, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s10, 0.60, 0.92, 12.13, 0.32,
        "Live Cloud URL: https://ewaste-ai-azhar.streamlit.app/   |   Local Server: http://localhost:8505   |   0 Runtime Errors Verified",
        font_size=10.5, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    shots = [
        (IMAGES["ss_scan"], "1. AI Scan & Classify: Stacking Ensemble (100% Accuracy) & Video Scanner", C_BLUE),
        (IMAGES["ss_automl"], "2. Auto-ML Pipeline Leaderboard: HistGradientBoosting 90.60% (2,500 Rows)", C_EMERALD),
        (IMAGES["ss_green"], "3. Green 9-Metal kg Yield Breakdown ($27,440 / ₹23.73L) in Hindi UI", C_EMERALD),
        (IMAGES["ss_astra"], "4. Astra-GPT Pro: 2-Way Voice Copilot & Live 23-Table SQLite Tool Query", C_MAROON),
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
        _textbox(s10, sx + 0.10, sy + sh - 0.30, sw - 0.20, 0.29, cap, font_size=9.8, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # ── SLIDE 11: CURRENT PROGRESS & EXPECTED OUTCOMES ────────────────────────
    s11 = prs.slides.add_slide(blank)
    _add_chrome(s11, 11, "Current Progress (~96% Done) & Expected Outcomes", "Notice Component #12  |  Exceeds 90% Department Completion Requirement")

    _add_picture_fit(s11, IMAGES["progress"], 0.45, 0.94, 6.45, 4.94, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.08)
    _rect(s11, 0.45, 5.96, 6.45, 0.84, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s11, 0.60, 6.00, 6.15, 0.76,
        "Verified Completion: ~96% Overall (Threshold: >= 90%)\n"
        "Automated Test Suite: 37 / 37 Pytest Tests Passing · Cloud Live",
        font_size=11.5, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    outcomes = [
        ("Environmental & Safety Outcomes", C_EMERALD, C_EMERALD_LT, [
            ("Toxic Diversion:", "Prevents open-pit leaching of Lead (Pb), Mercury (Hg), Cadmium (Cd) & BFRs."),
            ("Certified Dispatch:", "Routes hazard-graded waste directly to 26 authorized CPCB/WEEE hubs."),
        ]),
        ("Economic & Circular Recovery Outcomes", C_GOLD, C_GOLD_LT, [
            ("Yield Transparency:", "Recoverable kg schedules across 9 elements curb 18–30% informal value loss."),
            ("Investor Viability:", "Multi-month CAPEX/OPEX ROI forecasting across 14 localized currencies."),
        ]),
        ("Operational & Research Contributions", C_BLUE, C_BLUE_LT, [
            ("Zero-Jargon Voice UX:", "Non-technical yard teams operate the platform in 12 languages via Astra-GPT Pro."),
            ("Auditable Provenance:", "Persistent 23-table SQLite records + SHA-256 certificates + published paper."),
        ]),
    ]
    oy = 0.94
    for ot, oc, obg, ob in outcomes:
        _rect(s11, 7.12, oy, 5.76, 1.84, fill_rgb=C_WHITE, line_rgb=C_BORDER, line_pt=1.0, rounded=True)
        _rect(s11, 7.12, oy, 0.14, 1.84, fill_rgb=oc)
        _textbox(s11, 7.36, oy + 0.08, 5.38, 0.34, ot, font_size=13, bold=True, color=oc)
        _add_bullets(s11, 7.34, oy + 0.44, 5.42, 1.32, ob, font_size=11.3, space_after=6)
        oy += 1.98

    # ── SLIDE 12: THANK YOU & QUESTIONNAIRES (Q&A) ────────────────────────────
    s12 = prs.slides.add_slide(blank)
    _add_chrome(s12, 12, "Thank You & Questionnaires (Q&A)", "Project Progress Presentation Complete  |  10-Minute Talk + 2-Minute Questionnaires")

    # Left Hero Thank You Banner
    _rect(s12, 0.45, 0.98, 7.75, 1.82, fill_rgb=C_NAVY, rounded=True)
    _rect(s12, 0.45, 0.98, 7.75, 0.10, fill_rgb=C_EMERALD)
    _textbox(
        s12, 0.70, 1.15, 7.25, 0.68,
        "Thank You!",
        font_size=34, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )
    _textbox(
        s12, 0.70, 1.88, 7.25, 0.76,
        "Questions & Live Working Model Demonstration Welcome\n"
        "Allotted Format: 10 Minutes Presentation + 2 Minutes Questionnaires",
        font_size=12.5, bold=True, color=C_MINT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # Live Access & Verification Card
    _rect(s12, 0.45, 2.94, 7.75, 1.78, fill_rgb=C_EMERALD_LT, line_rgb=C_EMERALD, line_pt=1.2, rounded=True)
    _textbox(s12, 0.65, 3.02, 7.35, 0.32, "LIVE DEPLOYMENT & VERIFICATION REPOSITORY", font_size=12, bold=True, color=C_EMERALD)
    _add_bullets(s12, 0.65, 3.38, 7.35, 1.26, [
        ("Live Web Application:", "https://ewaste-ai-azhar.streamlit.app/"),
        ("GitHub Source Code:", "https://github.com/azharlionkgf/ewaste-ai (Branch: main)"),
        ("Automated Quality Gate:", "37 / 37 Pytest End-to-End Tests Passed  |  23 SQLite Tables (31.28 MB)"),
    ], font_size=11.8, space_after=6)

    # Student, Guide & College Card
    _rect(s12, 0.45, 4.86, 7.75, 1.94, fill_rgb=C_WHITE, line_rgb=C_MAROON, line_pt=1.4, rounded=True)
    _rect(s12, 0.45, 4.86, 7.75, 0.38, fill_rgb=C_MAROON)
    _textbox(s12, 0.65, 4.88, 7.35, 0.34, "ACADEMIC ATTRIBUTION  ·  SECAB INSTITUTE OF ENGINEERING & TECHNOLOGY, VIJAYAPUR", font_size=10.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    _textbox(
        s12, 0.65, 5.32, 3.60, 1.38,
        "Presented By:\nAzhar Fareed Mulla\nUSN: 2SA25MC002\nMCA — III Semester",
        font_size=12.5, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )
    _textbox(
        s12, 4.35, 5.32, 3.65, 1.38,
        "Project Guide & Coordinator / HOD:\nDr. Nisha S. Amin\nHead, Department of MCA\nSIET Vijayapur (VTU Belagavi)",
        font_size=12.5, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE
    )

    # Right Emblem Visual
    _add_picture_fit(s12, IMAGES["thankyou"], 8.40, 0.98, 4.48, 5.10, frame_bg=C_WHITE, frame_border=C_BORDER, pad=0.14)
    _rect(s12, 8.40, 6.18, 4.48, 0.62, fill_rgb=C_NAVY, rounded=True)
    _textbox(
        s12, 8.48, 6.20, 4.32, 0.58,
        "EcoReclaim AI  ·  Circular Economy × Data Science",
        font_size=11, bold=True, color=C_GOLD_TXT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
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
