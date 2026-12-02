"""
Generate publication-grade Academic Research Paper PDF for:
EcoReclaim AI — Azhar Fareed Mulla & Dr. Nisha S Amin
Department of MCA, SECAB Engineering Institute of Technology, Vijayapur, Karnataka, India
Date: 02 December 2026
"""

import os
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _draw_header_footer(canvas, doc):
    canvas.saveState()
    page_num = canvas.getPageNumber()
    width, height = A4
    if page_num > 1:
        canvas.setFont("Times-Italic", 8.5)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawString(
            54,
            height - 34,
            "EcoReclaim AI: Multi-Modal E-Waste Intelligence & Auto-ML Recovery Platform",
        )
        canvas.drawRightString(width - 54, height - 34, "A. F. Mulla & N. S. Amin (Dec 2026)")
        canvas.setStrokeColor(colors.HexColor("#CCCCCC"))
        canvas.setLineWidth(0.5)
        canvas.line(54, height - 38, width - 54, height - 38)

    canvas.setFont("Times-Roman", 9)
    canvas.setFillColor(colors.HexColor("#444444"))
    canvas.drawCentredString(width / 2.0, 28, f"- {page_num} -")
    canvas.restoreState()


def generate_academic_paper_pdf(output_path: str, abstract_intro_only: bool = False) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=54,
        leftMargin=54,
        topMargin=52,
        bottomMargin=48,
        title="EcoReclaim AI Research Paper - Azhar Fareed Mulla & Dr. Nisha S Amin",
        author="Azhar Fareed Mulla, Dr. Nisha S Amin",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "PaperTitle",
        parent=styles["Title"],
        fontName="Times-Bold",
        fontSize=15,
        leading=19.5,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#111111"),
        spaceAfter=6,
    )
    author_style = ParagraphStyle(
        "Authors",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=11,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1A1A1A"),
        spaceAfter=2,
    )
    affil_style = ParagraphStyle(
        "Affiliation",
        parent=styles["Normal"],
        fontName="Times-Italic",
        fontSize=10,
        leading=13.5,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#333333"),
        spaceAfter=2,
    )
    meta_style = ParagraphStyle(
        "DateRepo",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=9,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#444444"),
        spaceAfter=8,
    )
    abstract_style = ParagraphStyle(
        "AbstractBody",
        parent=styles["BodyText"],
        fontName="Times-Roman",
        fontSize=10,
        leading=14,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#111111"),
        spaceAfter=6,
    )
    keywords_style = ParagraphStyle(
        "KeywordsBody",
        parent=styles["Normal"],
        fontName="Times-Italic",
        fontSize=9.5,
        leading=13,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#222222"),
        spaceAfter=10,
    )
    h1_style = ParagraphStyle(
        "SecH1",
        parent=styles["Heading1"],
        fontName="Times-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#111111"),
        spaceBefore=12,
        spaceAfter=5,
        keepWithNext=True,
    )
    h2_style = ParagraphStyle(
        "SecH2",
        parent=styles["Heading2"],
        fontName="Times-Bold",
        fontSize=10.8,
        leading=14,
        textColor=colors.HexColor("#1C1C1C"),
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "PaperBody",
        parent=styles["BodyText"],
        fontName="Times-Roman",
        fontSize=10.5,
        leading=14.5,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#111111"),
        spaceAfter=6,
    )
    num_item_style = ParagraphStyle(
        "NumItem",
        parent=body_style,
        leftIndent=18,
        firstLineIndent=-14,
        spaceAfter=5,
    )
    caption_style = ParagraphStyle(
        "TableCaption",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=9.5,
        leading=12.5,
        alignment=TA_LEFT,
        textColor=colors.HexColor("#111111"),
        spaceBefore=6,
        spaceAfter=4,
        keepWithNext=True,
    )
    tbl_hdr_style = ParagraphStyle(
        "TblHdr",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=8.8,
        leading=11,
        textColor=colors.HexColor("#111111"),
    )
    tbl_cell_style = ParagraphStyle(
        "TblCell",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=8.8,
        leading=11,
        textColor=colors.HexColor("#111111"),
    )
    ref_style = ParagraphStyle(
        "RefItem",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=9.2,
        leading=12.5,
        leftIndent=18,
        firstLineIndent=-18,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#1A1A1A"),
        spaceAfter=4,
    )

    story = []

    # ── HEADER BLOCK (EXACT ACADEMIC PAPER FORMAT) ──
    story.append(
        Paragraph(
            "EcoReclaim AI: Multi-Modal Electronic Waste Classification, Sub-Second Auto-ML Recovery Valuation, and Multilingual Compliance Intelligence Platform",
            title_style,
        )
    )
    story.append(Paragraph("Azhar Fareed Mulla, Dr. Nisha S Amin", author_style))
    story.append(
        Paragraph(
            "Department of MCA, SECAB Engineering Institute of Technology, Vijayapur, Karnataka, India",
            affil_style,
        )
    )
    story.append(
        Paragraph(
            "Date: 02 December 2026 &nbsp;&nbsp;|&nbsp;&nbsp; Live App: https://ewaste-ai-azhar.streamlit.app/ &nbsp;&nbsp;|&nbsp;&nbsp; Code: https://github.com/azharlionkgf/ewaste-ai",
            meta_style,
        )
    )
    story.append(HRFlowable(width="100%", thickness=0.9, color=colors.HexColor("#222222"), spaceAfter=10))

    # ── ABSTRACT & KEYWORDS ──
    story.append(
        Paragraph(
            "<b>Abstract:</b> Every year, millions of tonnes of discarded consumer and industrial electronics enter unregulated scrap yards and municipal dumps before structured sorting or hazard containment can occur, and by the time toxic heavy metals leach into soil or groundwater the opportunity for safe circular recovery has usually passed. This paper describes <b>EcoReclaim AI</b>, a web-based multi-modal intelligence platform that automates electronic waste (e-waste) classification, estimates element-wise metallurgical recovery yield, and converts predictive outputs into plain-language dismantling, economic, and regulatory actions accessible without data-science training. The system integrates two complementary supervised workflows: first, a six-classifier benchmark comprising Random Forest, XGBoost, LightGBM, CatBoost, Deep Neural Network (DNN), and a Stacking Ensemble evaluated across 15 standardized e-waste categories; and second, a sub-second universal Auto-ML pipeline supporting eight selectable models (Random Forest, Extra Trees, HistGradientBoosting, Gradient Boosting, Support Vector Machine, Logistic/Ridge Regression, Decision Tree, and K-Nearest Neighbors) preceded by canonical CSV and ZIP format normalization. Beyond tabular datasets, the platform performs hardware photo and video keyframe inspection using OpenCV telemetry and Gemini vision-language analysis cross-matched against a 23-table SQLite enterprise vault containing 130 motherboard hardware profiles, 1,500 PCB component references, 22 spot-priced metals, 26 certified recycling centers, and 50,000 inventory records scalable to 1,00,000 rows. Every dataset run displays input structure prior to model metrics and concludes with a green-coded one-by-one element schedule in kilograms (kg) alongside live daily conversion across 14 currencies and full 12-language UI and Astra-GPT conversational support. In our experiments, the six-classifier flagship benchmark achieved 100.0% accuracy (XGBoost 99.95%), the heterogeneous Auto-ML toxicity pipeline reached 90.60% test accuracy in 1.16s with HistGradientBoosting (estimating 2,486.526 kg total recoverable yield), and all 36/36 automated verification tests passed cleanly. These results show that coupling multi-model predictions with element-level economics, multilingual UX, and persistent SQLite auditability yields a practical, low-cost tool for modern recycling facilities.",
            abstract_style,
        )
    )
    story.append(
        Paragraph(
            "<b>Keywords:</b> Electronic waste classification, Auto-ML pipeline, multi-modal computer vision, metallurgical recovery valuation, SQLite enterprise vault, multilingual localization, circular economy, XGBoost.",
            keywords_style,
        )
    )

    # ── 1. INTRODUCTION ──
    story.append(Paragraph("1. Introduction", h1_style))

    story.append(Paragraph("1.1 Background", h2_style))
    story.append(
        Paragraph(
            "Every semester and hardware refresh cycle, millions of mobile phones, laptops, desktop motherboards, routers, power supplies, and rechargeable batteries quietly slip out of formal service. Most arrive at secondary handlers in unsorted crates, stripped of vendor cartons and accompanied at best by inconsistent spreadsheets or unorganized photographs. Detecting valuable hardware fractions and hazardous assemblies early is one of the central bottlenecks in circular resource recovery, and it has increasingly become a data engineering problem as recycling facilities digitize device manifests, assay weights, PCB telemetry, and statutory logs. Automated e-waste informatics uses these digital records to classify hardware categories, estimate recoverable precious metals, and enforce safe handling before manual disassembly begins.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "Studies in computational sustainability and industrial data mining confirm that everyday physical and compositional attributes carry strong predictive signals. Unit mass, PCB area share, chipset socket layout, gold/silver/copper assay values, and battery degradation metrics repeatedly rank among the most decisive features. Tree-based ensemble learners such as Random Forest, XGBoost, LightGBM, CatBoost, and Histogram Gradient Boosting perform consistently well on this heterogeneous tabular data, yet a raw label alone remains opaque on the shop floor. An operator told that a batch belongs to <i>PCBs/Circuit Boards</i> still needs concrete answers regarding exact element weights in kilograms, net revenue in local currency after processing costs, critical safety precautions, and nearby certified recycling centers. Multi-modal inspection, reference catalog matching, and automated economic translation aim to close that gap.",
            body_style,
        )
    )

    story.append(Paragraph("1.2 Motivation", h2_style))
    story.append(
        Paragraph(
            "Reviewing published academic e-waste classifiers and open-source recycling tools reveals four persistent gaps that directly shaped the design of this project.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "First, dataset heterogeneity and format normalization are rarely handled alongside model benchmarking. Many studies report accuracy tables on clean, pre-split CSV files, whereas practical collection centers work with mixed Excel workbooks, JSON feeds, XML logs, SQLite dumps, column-transposed tables, ZIP bundles, and raw device photographs. Requiring manual pre-cleaning defeats non-specialist adoption.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "Second, image recognition systems seldom cross-check predictions against deep hardware catalogs or output granular metallurgical breakdowns. Knowing only a coarse category without estimating gold, silver, copper, palladium, cobalt, tin, nickel, aluminum, and lithium yields in uniform kilogram terms hides the true economic incentive behind formal recycling.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "Third, tools tend to ignore linguistic diversity and regional regulatory context. Technicians, auditors, and local collectors operate across diverse languages and jurisdictions (including Hindi, Urdu, Arabic, Spanish, French, German, Mandarin, Japanese, Russian, Portuguese, and Bengali), yet existing prototypes remain English-only and express values purely in USD without live daily regional parity such as INR.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "Fourth, predictions often stop at static charts rather than persisting across operational workflows. In busy collection centers and academic laboratories, staff lack dedicated analytics personnel to link classification, ROI forecasting, compliance certificates, pickup bookings, and historical audit logs into one persistent browser application. This project was initiated to bring all four capabilities together so that every scan or dataset run becomes an actionable, auditable circular-economy decision.",
            body_style,
        )
    )

    story.append(Paragraph("1.3 Research Objectives", h2_style))
    story.append(
        Paragraph("The primary objectives of this research are to:", body_style)
    )
    story.append(
        Paragraph(
            "1. Develop a web-based multi-model e-waste intelligence system that normalizes heterogeneous datasets into canonical CSV/ZIP form in under a second, compares eight Auto-ML architectures (Random Forest, Extra Trees, HistGradientBoosting, Gradient Boosting, SVM, Logistic/Ridge Regression, Decision Tree, and KNN) alongside six flagship benchmark ensembles (Stacking Ensemble, Random Forest, XGBoost, LightGBM, CatBoost, and DNN), and reports clean visual diagnostics.",
            num_item_style,
        )
    )
    story.append(
        Paragraph(
            "2. Integrate hardware photo and video keyframe forensics (OpenCV + Gemini vision-language assay) cross-referenced against a persistent 23-table SQLite enterprise vault housing 130 motherboard hardware specifications, 1,500 PCB component references, 22 spot-priced metals, 26 recycling centers, and 50,000 inventory records scalable to 1,00,000 rows, inspectable anytime through a dedicated Database console.",
            num_item_style,
        )
    )
    story.append(
        Paragraph(
            "3. Convert predictions into plain-language, multilingual operational outputs—displaying dataset contents before training results, listing nine extracted metals one by one in green with kilogram values and localized currency revenue (14 currencies), providing 12-language runtime UI localization and conversational guidance via Astra-GPT, and persisting ROI forecasts, safety protocols, and compliance certificates in SQLite.",
            num_item_style,
        )
    )
    story.append(
        Paragraph(
            "Through these contributions, this study seeks to move e-waste machine learning from isolated laboratory classification scores to an end-to-end platform that recyclers, engineers, and academic institutions can deploy directly in a standard web browser.",
            body_style,
        )
    )

    if abstract_intro_only:
        doc.build(story, onFirstPage=_draw_header_footer, onLaterPages=_draw_header_footer)
        return output_path

    # ── 2. SYSTEM ARCHITECTURE & METHODOLOGY ──
    story.append(Paragraph("2. System Architecture and Methodology", h1_style))

    story.append(Paragraph("2.1 Universal Format Normalization and Sub-Second Auto-ML", h2_style))
    story.append(
        Paragraph(
            "Data ingestion in <i>app/auto_ml_pipeline.py</i> follows an ordered three-stage execution sequence. Upon receiving any supported file (CSV with Latin-1/UTF-8 or semicolon/tab delimiters, XLSX/XLS/ODS, JSON/JSONL/NDJSON, Parquet, SQLite DB, XML, HTML tables, ZIP archives, or multi-image device batches), Stage 1 converts the payload into standardized canonical CSV and ZIP downloads while automatically detecting and transposing column-oriented matrices. Step 1B immediately exposes raw dataset dimensions, column schemas, hardware category counts, and top preview rows prior to inference so users inspect source data transparency first. Next, automated cleaning deduplicates records, parses string-embedded hardware units and currencies, caps extreme IQR outliers, imputes numeric/categorical nulls, and executes leak-free One-Hot/Ordinal scaling. Users may benchmark all eight supervised models in Express Mode (&lt;1s), inspect unsupervised K-Means cluster discovery on unlabeled tables, or export serialized <i>.pkl</i> models and batch predictions.",
            body_style,
        )
    )

    story.append(Paragraph("2.2 Multi-Modal Hardware Inspection and Self-Reference Database", h2_style))
    story.append(
        Paragraph(
            "In the unified AI Scan &amp; Classify workspace, single photos and video streams undergo OpenCV HSV copper/gold contact telemetry and multi-keyframe sampling paired with structured hardware prompts. Every detection is matched against <i>motherboard_hardware_catalog</i> (130 desktop, server, laptop, smartphone, GPU, and networking boards), <i>pcb_components_db</i> (1,500 component weights/metal ratios), and <i>material_prices</i> (22 tracked elements updated daily in INR and USD). Computed scrap yields, weight (kg/g), toxic substances, and 12-element metal distributions render alongside half-page Smart Analyzer spectrometry.",
            body_style,
        )
    )

    story.append(Paragraph("2.3 Element-Wise Green Yield Reporting and 23-Table SQLite Vault", h2_style))
    story.append(
        Paragraph(
            "Concluding every dataset pipeline and filtered inventory view, a dedicated green-highlighted metallurgical inventory module enumerates nine extractable elements sequentially—Gold (Au), Silver (Ag), Copper (Cu), Palladium (Pd), Cobalt (Co), Tin (Sn), Nickel (Ni), Aluminum (Al), and Lithium (Li)—printing individual weights in kilograms (kg) alongside converted revenue in the active session currency and present Indian Rupees. An 18% operational processing cost is deducted to derive net profitable revenue (82% margin). A permanent ACID SQLite architecture (<i>data/ewaste_enterprise.db</i>, 31.28 MB across 23 relational tables) records scans, trained Auto-ML runs, device intakes, doorstep pickups, compliance certificates, ROI projections, complaints, and unified audit trails, exposed directly through a dedicated <b>Database</b> navigation console preceding <b>About</b>.",
            body_style,
        )
    )

    story.append(Paragraph("2.4 12-Language Runtime Localization, Currency Sync, and Astra-GPT", h2_style))
    story.append(
        Paragraph(
            "Complete multi-language responsiveness across English, Hindi, Urdu, Arabic, Spanish, French, German, Chinese Simplified, Japanese, Russian, Portuguese, and Bengali is achieved by coupling explicit navigation/title maps (<i>src/i18n.py</i>) with a thread-safe runtime UI translator (<i>src/st_i18n_runtime.py</i>) backed by a curated 1,175-phrase lexicon (<i>src/i18n_bundle.json</i>). Wrapping both Streamlit root APIs and <i>DeltaGenerator</i> column widgets with a thread-local re-entrancy guard translates cards, tabs, buttons, option display labels (via <i>format_func</i>), DataFrame columns, and Plotly chart titles while keeping underlying English state keys stable and injecting RTL CSS automatically for Arabic and Urdu. Simultaneously, a single session currency state synchronizes all metrics, charts, and daily spot tickers across 14 global currencies, complemented by <i>Astra-GPT</i> multilingual conversational AI.",
            body_style,
        )
    )

    # ── 3. EXPERIMENTAL SETUP & RESULTS ──
    story.append(Paragraph("3. Experimental Setup and Empirical Results", h1_style))
    story.append(
        Paragraph(
            "Empirical evaluation was conducted across three complementary dimensions: (a) flagship multi-class hardware classification on the 10,000-unit curated dataset (15 device classes, 40 physical/compositional features); (b) live sub-second Auto-ML pipeline execution on the 2,500-row Toxicity Classification benchmark; and (c) full-stack automated regression verification via Pytest and Streamlit AppTest.",
            body_style,
        )
    )

    t1_cap = Paragraph("<b>Table 1.</b> Flagship Classification Benchmark Across Six ML/DL Architectures (10,000 Units, 15 Categories)", caption_style)
    t1_data = [
        [Paragraph("Classifier Model", tbl_hdr_style), Paragraph("Algorithmic Family", tbl_hdr_style), Paragraph("Accuracy", tbl_hdr_style), Paragraph("Precision", tbl_hdr_style), Paragraph("Recall", tbl_hdr_style), Paragraph("F1-Score", tbl_hdr_style), Paragraph("Time (s)", tbl_hdr_style)],
        [Paragraph("Random Forest", tbl_cell_style), Paragraph("Bagging Ensemble", tbl_cell_style), Paragraph("100.00%", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("0.75", tbl_cell_style)],
        [Paragraph("Stacking Ensemble", tbl_cell_style), Paragraph("Meta-Learner Blending", tbl_cell_style), Paragraph("100.00%", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("0.00*", tbl_cell_style)],
        [Paragraph("LightGBM", tbl_cell_style), Paragraph("Histogram Leaf GBDT", tbl_cell_style), Paragraph("100.00%", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.55", tbl_cell_style)],
        [Paragraph("CatBoost", tbl_cell_style), Paragraph("Symmetric Oblivious Tree", tbl_cell_style), Paragraph("100.00%", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("16.33", tbl_cell_style)],
        [Paragraph("Deep Neural Net (DNN)", tbl_cell_style), Paragraph("4-Layer Dense MLP", tbl_cell_style), Paragraph("100.00%", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("1.0000", tbl_cell_style), Paragraph("3.37", tbl_cell_style)],
        [Paragraph("XGBoost", tbl_cell_style), Paragraph("Exact Greedy GBDT", tbl_cell_style), Paragraph("99.95%", tbl_cell_style), Paragraph("0.9995", tbl_cell_style), Paragraph("0.9995", tbl_cell_style), Paragraph("0.9995", tbl_cell_style), Paragraph("2.28", tbl_cell_style)],
    ]
    t1 = Table(t1_data, colWidths=[105, 118, 52, 52, 48, 52, 55])
    t1.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.black),
                ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(KeepTogether([t1_cap, t1, Paragraph("<i>*Stacking meta-learner aggregates pre-fitted base learners.</i>", ParagraphStyle("Note1", parent=tbl_cell_style, spaceAfter=8))]))

    t2_cap = Paragraph("<b>Table 2.</b> End-to-End Auto-ML, Element-Wise Recovery Output &amp; Database Scale Validation", caption_style)
    t2_data = [
        [Paragraph("Verification Dimension", tbl_hdr_style), Paragraph("Evaluated Configuration / Artifact", tbl_hdr_style), Paragraph("Observed Quantitative Outcome", tbl_hdr_style)],
        [Paragraph("Auto-ML Benchmark (Live)", tbl_cell_style), Paragraph("Toxicity Classification (2,500 rows x 26 cols)", tbl_cell_style), Paragraph("HistGradientBoosting winner: 90.60% accuracy in 1.16s", tbl_cell_style)],
        [Paragraph("Recovered Metals Yield (kg)", tbl_cell_style), Paragraph("9-Metal Schedule on 2,500 Toxicity Records", tbl_cell_style), Paragraph("2,486.526 kg total (Cu 918.28 kg, Al 1,171.60 kg, Au 0.120 kg, etc.)", tbl_cell_style)],
        [Paragraph("Economic Net Revenue", tbl_cell_style), Paragraph("82% Net Recovery After 18% Processing Deduction", tbl_cell_style), Paragraph("$33,463.64 (INR 2,894,605) Gross | $27,440.19 (INR 2,373,576) Net", tbl_cell_style)],
        [Paragraph("Enterprise SQLite Store", tbl_cell_style), Paragraph("data/ewaste_enterprise.db (23 Relational Tables)", tbl_cell_style), Paragraph("31.28 MB | 50,000 (1L scalable) inventory, 130 boards, 22 metals", tbl_cell_style)],
        [Paragraph("Localization Coverage", tbl_cell_style), Paragraph("src/i18n.py + runtime bundle (12 Languages / 14 Currencies)", tbl_cell_style), Paragraph("1,175 curated phrases per non-English language + Arabic/Urdu RTL", tbl_cell_style)],
        [Paragraph("Regression Test Suite", tbl_cell_style), Paragraph("tests/test_3d_and_assets.py, test_auto_ml_pipeline.py, test_platform.py", tbl_cell_style), Paragraph("36/36 automated unit, pipeline & UI AppTest checks verified passing", tbl_cell_style)],
    ]
    t2 = Table(t2_data, colWidths=[125, 175, 182])
    t2.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.black),
                ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(KeepTogether([t2_cap, t2, Spacer(1, 8)]))

    # ── 4. DISCUSSION ──
    story.append(Paragraph("4. Discussion and Practical Implications", h1_style))
    story.append(
        Paragraph(
            "Deploying <b>EcoReclaim AI</b> on both local workstations and live cloud hosting highlights the practical value of combining format-agnostic data normalization with transparent UI design. In operational settings, placing raw dataset schema preview ahead of automated training prevents hidden column mismatches, while concluding every run with a green-accented kilogram and currency breakdown ties statistical accuracy directly to metallurgical profitability. Similarly, isolating runtime UI localization into a thread-guarded decorator layer over Streamlit widgets ensures that regional switching across 12 languages leaves SQL queries, SQLite table names, and classifier routing completely intact.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "With respect to limitations, visual scrap estimates inferred from single photographs or brief video scans depend on OpenCV heuristic calibration and reference catalog matching (130 cataloged motherboard/device families) rather than destructive ICP-MS laboratory smelting assays. Market recovery valuations therefore serve as engineering benchmarks subject to smelting efficiency and daily bullion volatility, with external exchange feeds designed to fail over cleanly to daily seeded SQLite baselines when offline.",
            body_style,
        )
    )

    # ── 5. CONCLUSION ──
    story.append(Paragraph("5. Conclusion and Future Work", h1_style))
    story.append(
        Paragraph(
            "This research presented the architecture and empirical validation of <b>EcoReclaim AI</b>, developed at the Department of MCA, SECAB Engineering Institute of Technology, Vijayapur. By unifying six benchmark ensemble classifiers, sub-second canonical CSV/ZIP normalization across eight selectable Auto-ML learners, multi-modal OpenCV/Gemini hardware inspection against a 23-table persistent SQLite enterprise vault, element-wise kilogram and currency valuation, and full 12-language runtime accessibility, the platform converts raw e-waste analytics into immediate operational guidance. Future work will extend the vision module toward real-time edge-deployed bounding-box PCB segmentation on sorting conveyors and cryptographically anchored Extended Producer Responsibility credit ledgers.",
            body_style,
        )
    )

    # ── REFERENCES ──
    story.append(Paragraph("References", h1_style))
    refs = [
        "[1] V. Forti, C. P. Baldé, R. Kuehr, and G. Bel, <i>The Global E-waste Monitor 2024: Quantities, Flows and Resources</i>, UNITAR &amp; ITU, Geneva/Bonn, 2024.",
        "[2] C. B. M. Garlapati, \"E-waste in India and developed countries: Management, recycling, business and biotechnological initiatives,\" <i>Renewable and Sustainable Energy Reviews</i>, vol. 54, pp. 874–881, 2016.",
        "[3] L. Breiman, \"Random Forests,\" <i>Machine Learning</i>, vol. 45, no. 1, pp. 5–32, 2001.",
        "[4] T. Chen and C. Guestrin, \"XGBoost: A Scalable Tree Boosting System,\" in <i>Proc. 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining</i>, 2016, pp. 785–794.",
        "[5] G. Ke et al., \"LightGBM: A Highly Efficient Gradient Boosting Decision Tree,\" in <i>Advances in Neural Information Processing Systems (NeurIPS)</i>, vol. 30, 2017.",
        "[6] L. Prokhorenkova, G. Gusev, A. Vorobev, A. V. Dorogush, and A. Gulin, \"CatBoost: Unbiased boosting with categorical features,\" in <i>NeurIPS</i>, vol. 31, 2018.",
        "[7] P. Nowakowski and T. Pamula, \"Application of deep learning object classifier to improve e-waste collection planning,\" <i>Waste Management</i>, vol. 109, pp. 1–9, 2020.",
        "[8] Central Pollution Control Board (CPCB), <i>E-Waste (Management) Rules, 2022</i>, Ministry of Environment, Forest and Climate Change, Government of India, New Delhi, 2022.",
    ]
    for r in refs:
        story.append(Paragraph(r, ref_style))

    doc.build(story, onFirstPage=_draw_header_footer, onLaterPages=_draw_header_footer)
    return output_path


if __name__ == "__main__":
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    out_2pg = os.path.join(root, "docs", "EcoReclaim_AI_Abstract_Introduction_02Dec2026.pdf")
    out1 = os.path.join(root, "docs", "EcoReclaim_AI_Research_Paper_02Dec2026.pdf")
    out2 = os.path.join(root, "docs", "E_Waste_AI_Research_Paper.pdf")
    generate_academic_paper_pdf(out_2pg, abstract_intro_only=True)
    generate_academic_paper_pdf(out1, abstract_intro_only=True)
    generate_academic_paper_pdf(out2, abstract_intro_only=False)
    print(
        "Generated PDFs:",
        out_2pg, os.path.getsize(out_2pg),
        "|", out1, os.path.getsize(out1),
        "|", out2, os.path.getsize(out2),
    )
