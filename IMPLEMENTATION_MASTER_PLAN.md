# E-WASTE AI — FINAL IMPLEMENTATION MASTER PLAN
**Project Name:** EcoReclaim AI Enterprise  
**Academic Registration / USN:** 2SA25MC002  
**Student:** Azhar Fareed Mulla  
**Project Guide:** Dr. Nisha S Amin  
**Date of Plan:** 2026-11-19  
**Status:** Architecture Master Plan — Ready for Review & Approval  
**Development Methodology:** Sequential Multi-Tier Pipeline (**DATASET → TRAINING → BACKEND → FRONTEND**)  

---

## EXECUTIVE SUMMARY
This master plan outlines the comprehensive engineering, scientific, and architectural roadmap for transforming **EcoReclaim AI Enterprise** into a research-backed, industrial-grade e-waste recycling and circular economy intelligence platform. 

Based on the verified audit findings from `PROJECT_AUDIT_REPORT.md` (187 files, 13 directories, 8 datasets, 21 models, 13 SQLite tables, and 34 sidebar modules), this plan establishes the corrective procedures to eliminate synthetic 100% accuracy, decouple mathematical target leakage, balance extreme class skews, replace OpenCV contour heuristics with deep object detection, and institute local Explainable AI (XAI).

---

## 1. CURRENT VERIFIED PROJECT STATUS

### 1.1 Structural Inventory
* **Total Workspace Files:** 187 active files across 13 top-level directories (`.streamlit`, `app`, `assets`, `backend`, `data`, `docs`, `logs`, `models`, `reports`, `scratch`, `scripts`, `src`, `tests`).
* **Presentation Tier:** Streamlit interactive application (`app/streamlit_app.py`, 5,161 lines) coupled with 22 modular domain engines in `app/`.
* **Service Tier:** FastAPI application (`backend/api.py`, 220 lines) and Model Dispatcher (`backend/model_service.py`, 334 lines) running on port 8000 with OpenAPI documentation at `/api/docs`.
* **Persistence Tier:** ACID-safe SQLite database (`data/ewaste_enterprise.db`, 2.75 MB, 13 relational tables), 8 CSV datasets (14,600+ records), and serialized model pipelines.
* **Development Milestones:** Completed Tasks 1 through 26 (including Task 24 Benchmarking Lab, Task 25 Security & Health System, and Task 26 Validation & Trust Intelligence).

### 1.2 Module Operational Categorization (34 Sidebar Modules)
```
+---------------------------------------------------------------------------------------------------------+
|                                    MODULE VERIFIED AUDIT MATRIX                                         |
+-----------------------------------+-------+-------------------------------------------------------------+
| Operational Status                | Count | Modules Included                                            |
+-----------------------------------+-------+-------------------------------------------------------------+
| 🟢 Fully Operational               |  16   | Dashboard, Datasets, ML Train Lab, Benchmark Lab,           |
|                                   |       | Security Center, AI Validation, Universal Upload Hub,       |
|                                   |       | Device Intake, Compliance Hub, Safety, Centers, Analytics,  |
|                                   |       | ROI Forecaster, Market Intel, Audit Logs, About             |
| 🟡 Partially Operational          |  16   | Component AI (OpenCV heuristics), Disassembly Graph,        |
|    (Heuristic / Preset CAD / Rule)|       | 3D Lab (Preset CAD), 3D Model Gen, Material DNA (Static),   |
|                                   |       | Material Intel, Smart Analyzer, Recovery AI, Recovery Adv,  |
|                                   |       | Recycling Engine, Supply Chain, Facility AI, Eco Impact,    |
|                                   |       | Report Gen, PCB Scanner (Green mask), Digital Autopsy       |
| 🔵 Not Independently Verified     |   2   | AI Scan & Classify (image) & Chatbot (AI Assistant)         |
|    (External API Dependent)       |       | — Dependent on active Google Gemini Vision & Chat API keys  |
| 🔴 Not Operational                |   0   | Zero broken modules. All 34 compile and route cleanly.      |
+-----------------------------------+-------+-------------------------------------------------------------+
```

---

## 2. CRITICAL TECHNICAL PROBLEMS REQUIRING CORRECTION

```mermaid
graph TD
    subgraph DefectCatalog ["Identified Scientific & Architectural Gaps"]
        D1["Defect 1: Target Leakage in Task D<br>(gold_content * price = gold_recovery_usd, R²=1.0)"]
        D2["Defect 2: Class Imbalance in Task B<br>(88.64% 'Critical' toxicity, biased baseline)"]
        D3["Defect 3: Synthetic 100% Accuracy in Task A<br>(Unrealistic separable feature boundaries)"]
        D4["Defect 4: Semantic Insufficiency in Task C<br>(Color moments predict 24 categories with 35.8% Acc)"]
        D5["Defect 5: 72-Feature Pipeline Mismatch<br>(Raw CSV uploads lack engineered feature columns)"]
        D6["Defect 6: Heuristic Computer Vision<br>(OpenCV contours classify components with 0.20-0.30 conf)"]
        D7["Defect 7: Local Explainability Gap<br>(Missing per-prediction SHAP waterfall plots)"]
    end

    subgraph RemediationPipeline ["Sequential Remediation Engine"]
        R1["Stage 1: DATASET Harmonization & De-Leakage"]
        R2["Stage 2: Honest TRAINING with Stratified 5-Fold CV"]
        R3["Stage 3: BACKEND API Alignment & Pydantic V2"]
        R4["Stage 4: FRONTEND Deepening & Classic Enterprise UI"]
    end

    D1 & D2 & D5 --> R1
    D3 & D4 & D7 --> R2
    R1 & R2 --> R3
    D6 & R3 --> R4
```

### Specific Technical Defects:
1. **Mathematical Target Leakage in Task D:** In `ewaste_dataset_4000.csv`, the target variable `gold_recovery_usd` is an exact mathematical product of feature `gold_content_mg` and static gold price. Ridge regression achieves an artificial $R^2 = 1.0000$ and $MAE = \$0.0088$.
2. **Extreme Class Imbalance in Task B:** In `ewaste_classification_data.csv`, 2,216 of 2,500 rows (**88.64%**) are labelled `Critical`. High reported accuracy (90.2%) is an artifact of majority-class prediction.
3. **Synthetic Perfection in Task A & Legacy Ensembles:** Random Forest, LightGBM, CatBoost, DNN, and Stacking Classifiers report **100.0% accuracy** due to perfectly separable synthetic feature boundaries.
4. **Semantic Feature Deficit in Task C:** Color moments, brightness, and edge density in `ewaste_image_features.csv` fail to represent device geometry, causing accuracy to collapse to **35.8%**.
5. **Feature Transformer Disconnect:** Main pickled models require 72 engineered features (`feature_names.pkl`). Raw user CSV uploads contain only 15–45 columns, causing runtime evaluation errors unless bypassed.
6. **Contour-Based Component Vision:** `component_detection.py` uses heuristic OpenCV bounding boxes rather than a trained deep learning object detector (YOLOv8/ONNX).
7. **Absence of Local XAI:** Global feature importances exist as static tables, but individual predictions lack TreeSHAP attribution.

---

## 3. DATASET AND ML VALIDATION PRIORITIES

### Mandatory Pipeline Sequence:
$$\text{DATASET} \longrightarrow \text{TRAINING} \longrightarrow \text{BACKEND} \longrightarrow \text{FRONTEND}$$

```
+-------------------------------------------------------------------------------------------------------------+
|                                    DATASET & ML VALIDATION PRIORITIES                                       |
+----------+--------------------------------+----------------------------+------------------------------------+
| Priority | Target Dataset                 | Critical Issue             | Remediation Protocol               |
+----------+--------------------------------+----------------------------+------------------------------------+
| P0       | ewaste_dataset_4000.csv        | Exact target leakage       | Inject recovery variance & noise   |
| P0       | ewaste_classification_data.csv | 88.64% Critical imbalance  | Apply SMOTE / ADASYN oversampling  |
| P1       | Raw CSV Upload Pipeline        | Missing 72 engineered cols | Build on-the-fly feature pipeline  |
| P1       | ewaste_image_features.csv      | 35.8% accuracy collapse    | Train spatial CNN/ViT extractors   |
| P2       | ewaste_recycling_analytics.csv | 316 nulls in primary_cert  | Certified facility mode imputation |
| P2       | pcb_component_dataset.csv      | 309 nulls in toxicity      | Cross-reference CAS hazard table   |
+----------+--------------------------------+----------------------------+------------------------------------+
```

---

## 4. MODEL LEAKAGE AND CLASS IMBALANCE REMEDIATION

### 4.1 De-coupling Gold Recovery Target Leakage (Task D)
In the physical world, gold recovery is governed by hydrometallurgical leaching kinetics and pyrometallurgical smelting slag partition coefficients:
$$\text{Recovery}_{\text{actual}} = \text{Content}_{\text{mg}} \times \text{Price}_{\text{USD/mg}} \times \eta_{\text{chemical}} \times (1 - \epsilon_{\text{slag}}) + \mathcal{N}(0, \sigma^2_{\text{assay}})$$
* **Remediation Action:**
  1. Drop direct linear target computation.
  2. Synthesize non-linear chemical recovery efficiencies ($\eta \in [0.72, 0.96]$) depending on device age, solder oxidation, and leaching method.
  3. Re-train Ridge, Random Forest, and Gradient Boosting models to achieve realistic $R^2 \in [0.85, 0.93]$.

### 4.2 SMOTE Resampling for Toxicity Level (Task B)
* **Remediation Action:**
  1. Isolate the minority classes: `Safe` ($N=2$), `Low` ($N=23$), `Medium` ($N=78$), `High` ($N=181$) against `Critical` ($N=2,216$).
  2. Employ SMOTE (Synthetic Minority Over-sampling Technique) combined with Tomek Links undersampling.
  3. Rebalance dataset to achieve balanced representation ($N \approx 500$ per class) and evaluate with Balanced Accuracy and Macro $F_1$.

---

## 5. UNIVERSAL MULTI-MODAL INTAKE ROADMAP

The newly introduced **Universal Multi-Modal Upload Hub** (`app/universal_uploader.py`) will serve as the single primary ingestion gateway for all e-waste assets:

```mermaid
flowchart TD
    RawDrop["User Drops Any File into Universal Hub<br>(CSV, Excel, JPG, PNG, MP4, WAV, ZIP)"]
    Sniffer{"MIME & Magic Byte Sniffer"}
    SecurityCheck["Task 25 Security Validation<br>(Sanitization, Extension Blocklist, Size Limit)"]
    
    RawDrop --> Sniffer --> SecurityCheck
    
    subgraph MultiModalPipelines ["Intelligent Modal Routing"]
        P_DS["Dataset Pipeline (CSV/XLSX/JSON)"]
        P_IMG["Image Pipeline (JPG/PNG/WEBP)"]
        P_VID["Video Pipeline (MP4/AVI/MOV)"]
        P_AUD["Audio Pipeline (WAV/MP3/OGG)"]
        P_ZIP["Archive Pipeline (ZIP/TAR)"]
    end
    
    SecurityCheck -->|Tabular Data| P_DS
    SecurityCheck -->|Raster Image| P_IMG
    SecurityCheck -->|Video Footage| P_VID
    SecurityCheck -->|Acoustic Recording| P_AUD
    SecurityCheck -->|Compressed Bundle| P_ZIP

    P_DS --> DS_Out["Schema Audit + ML Readiness (0-100) + 'Push to ML Lab'"]
    P_IMG --> IMG_Out["Device Classifier + PCB Mask + Material DNA Estimate"]
    P_VID --> VID_Out["Temporal Disassembly Sequence + Keyframe Extraction"]
    P_AUD --> AUD_Out["Acoustic FFT Spectrum + Motor Bearing Health Diagnostic"]
    P_ZIP --> ZIP_Out["Archive Manifest + Multi-Asset Batch Ingestion"]

    DS_Out & IMG_Out & VID_Out & AUD_Out & ZIP_Out --> TrustEngine["Task 26 AI Validation & Trust Engine<br>(Assigns Status: VERIFIED / MODEL_PREDICTION / etc.)"]
```

---

## 6. AI DETECTION AND COMPONENT RECOGNITION ROADMAP

### Current Limitation vs Target Upgrade
* **Current:** OpenCV morphological thresholding and contour bounding boxes (`_classify_contour_heuristic`) returning heuristic labels with static low confidence ($0.10 - 0.30$).
* **Target Architecture:** Dual-engine computer vision architecture:
  1. **Tier 1 (Fast Macro Ingestion):** High-speed OpenCV color/edge mask for instant boundary detection.
  2. **Tier 2 (Deep PCB & Component Detector):** Lightweight ONNX-format deep vision model (YOLOv8-Nano / MobileNetV3-SSD) trained to recognize:
     - Printed Circuit Boards (Motherboards, Logic Boards, Power Supplies)
     - Integrated Circuits (QFP, BGA, DIP microchips)
     - High-capacity Electrolytic Capacitors & Transformers
     - Lithium-Ion Pouch & Cylindrical Battery Cells
     - Heat Sinks, Connectors, and Gold-Plated Edge Fingers

---

## 7. MATERIAL ASSESSMENT & EVIDENCE-BASED INTELLIGENCE

### Strict Scientific Guardrails:
1. **No Image-Only Material Fabrication:** An image cannot reveal internal gold thickness or copper wire gauge. All visual material assessments must carry the mandatory disclaimer:
   *`"Visual estimate derived from OEM reference bill-of-materials. Certified recovery quantities require physical assay or X-ray fluorescence (XRF) spectroscopy."`*
2. **Integration with Task 26 Validation Engine:**
   - Visual estimation without assay $\rightarrow$ `ESTIMATED` status.
   - Raw model prediction without independent source $\rightarrow$ `MODEL_PREDICTION` status.
   - Physical lab assay uploaded or human expert approved $\rightarrow$ `VERIFIED` status.
   - Conflicting module predictions (e.g., Image says "Laptop" but weight indicates 50g) $\rightarrow$ `NEEDS_REVIEW` status.

---

## 8. 3D DISASSEMBLY AND ENGINEERING ROADMAP

* **Three.js Disassembly Viewer (`app/three_d_viewer.py`):**
  - Interactive explosion slider with component rotation, zoom, and wireframe views.
  - Integration with step-by-step disassembly graph (`app/video_disassembly.py`).
* **Procedural 3D Geometry Generator (`app/three_d_lab.py`):**
  - Generates custom device CAD meshes based on physical dimension inputs (`length_cm`, `width_cm`, `height_cm`).
  - Color-codes hazardous battery compartments in amber/red and recyclable copper heatpipes in metallic bronze.

---

## 9. RECOVERY AND RECYCLING OPERATIONS

* **Metallurgical Optimization (`app/recovery_optimizer.py`):**
  - Formulates decision matrix comparing Hydrometallurgical acid leaching (low energy, high chemical waste) against Pyrometallurgical smelting (high energy, slag losses).
  - Calculates net environmental and financial recovery score per kilogram.
* **Geographical Recycler Dispatch (`app/streamlit_app.py`):**
  - Filters verified Indian and international facilities by certified standards (R2v3, e-Stewards, ISO 14001, CPCB authorized).
  - Computes shortest-distance reverse logistics dispatch routes.

---

## 10. BUSINESS, ROI AND ANALYTICS

* **Commodity Market Intelligence (`app/market_intelligence.py`):**
  - Connects metal price tables (Gold, Silver, Copper, Platinum, Palladium, Neodymium) with live conversion rates (USD $\leftrightarrow$ INR).
* **Enterprise ROI & Breakeven Modeling (`app/streamlit_app.py`):**
  - Simulates plant capital expenditures (CAPEX), operating costs (OPEX, electricity, labor, water), and projected payback periods in months.

---

## 11. SECURITY, GOVERNANCE AND COMPLIANCE

* **Task 25 Security Framework (`app/security_system.py`):**
  - Enforces strict file validation (16 allowed types, 24 blocked extensions, binary magic bytes).
  - Input sanitization against XSS, SQLi, and path traversal.
  - Automated SQLite database snapshot backups and one-click restoration.
  - 9-point system health monitor with live status indicators.
* **Statutory Compliance Tracking (`app/streamlit_app.py`):**
  - Enforces EU WEEE Directive ($>80\%$ recycling quota).
  - Enforces RoHS hazardous substance concentration limits (Lead, Mercury, Cadmium $< 0.1\%$).
  - Monitors Basel Convention transboundary shipment compliance.
  - Tracks India CPCB Extended Producer Responsibility (EPR) certificates.

---

## 12. AI ASSISTANT AND KNOWLEDGE BASE

* **Conversational AI Assistant:**
  - Dual-mode architecture: Uses Google Gemini API when configured, with seamless offline fallback to the local SQLite knowledge engine (`app/knowledge_engine.py`).
  - Strict system prompt guardrails preventing hallucination of non-electronic recycling queries.

---

## 13. PREMIUM CLASSIC ENTERPRISE UI REDESIGN

### Design System Tokens:
* **Background Foundation:** Deep Obsidian Charcoal (`#0B132B`) transitioning into Navy Slate (`#1C2541`).
* **Primary Accents:** Champagne Gold (`#D4AF37`) for premium highlights and executive KPI badges.
* **Success & Recovery:** Emerald Green (`#10B981`) for high recovery yields, certified statuses, and verified records.
* **Intelligence & AI:** Muted Cyber Cyan (`#00B4D8`) for model inference and neural statistics.
* **Hazard & Warnings:** Amber Flame (`#F59E0B`) and Crimson Hazard (`#EF4444`) for lithium batteries and toxic substances.
* **Typography:** `Orbitron` / `Inter` font pairings with high-contrast text ratios conforming to WCAG 2.1 AA accessibility standards.

---

## 14. RESEARCH PAPER AND EXPERIMENTAL VALIDATION PLAN

* **Target Academic Contribution:** Publishable framework on *"Multi-Modal AI Ingestion and Evidence-Based Trust Verification for Industrial E-Waste Recovery."*
* **Experimental Rigor:**
  - 5-Fold Stratified Cross-Validation on all tasks with zero target leakage.
  - Ablation studies comparing raw heuristic baselines vs. deep vision extractors.
  - Full confusion matrices, precision-recall curves, and ROC-AUC plots exported to LaTeX-ready tables.

---

## 15. TASK-BY-TASK DEVELOPMENT SEQUENCE (TASKS 27–34)

```mermaid
gantt
    title EcoReclaim AI Enterprise — Master Implementation Timeline
    dateFormat  YYYY-MM-DD
    section Stage 1: DATASET
    Task 27 - Feature Harmonization Pipeline :a1, 2026-11-20, 2d
    Task 28 - Balancing & Target De-Leakage :a2, after a1, 2d
    section Stage 2: TRAINING
    Task 29 - Clean Model Retraining :b1, after a2, 3d
    Task 30 - Explainable AI (SHAP) Engine :b2, after b1, 2d
    section Stage 3: BACKEND
    Task 31 - FastAPI Service Alignment :c1, after b2, 2d
    Task 32 - Async Multi-Modal Ingestion API :c2, after c1, 2d
    section Stage 4: FRONTEND
    Task 33 - Universal Hub & CV Deepening :d1, after c2, 2d
    Task 34 - Enterprise Polish & Final Signoff :d2, after d1, 2d
```

### Detailed Task Specifications:

#### ── STAGE 1: DATASET ──

##### TASK 27: DATASET HARMONIZATION & ON-THE-FLY FEATURE PIPELINE
* **Phase Alignment:** Phase 1 (Data Ingestion & Training)
* **Objective:** Bridge the disconnect between raw CSV uploads (15–45 columns) and the 72 engineered features required by downstream models.
* **Code Reuse:** Reuses `models/saved/feature_names.pkl`, `data/ewaste_dataset_4000.csv`.
* **New Code:** Create `app/feature_pipeline.py` with automated column mapper, unit normalizer (`weight_grams` $\rightarrow$ `weight_kg`), and missing column imputer.
* **Acceptance Criteria:** Any arbitrary CSV uploaded with minimal inputs generates the full 72-feature matrix without runtime errors.
* **Tests:** 12 unit tests validating column mapping, categorical encoding, scaling, and handling of corrupt headers.

##### TASK 28: DATASET BALANCING & TARGET DE-LEAKAGE REMEDIATION
* **Phase Alignment:** Phase 1 (Data Ingestion & Training)
* **Objective:** Remediate Task D target leakage in `ewaste_dataset_4000.csv` and balance Task B toxicity levels in `ewaste_classification_data.csv`.
* **Code Reuse:** Reuses existing raw datasets in `data/`.
* **New Code:** Create `scripts/balance_and_deleak_datasets.py`; save cleaned, de-leaked datasets to `data/processed/`.
* **Acceptance Criteria:** Task D gold recovery target decoupled from raw multiplication ($R^2 < 0.95$); Task B minority classes oversampled via SMOTE to at least 15% representation each.
* **Tests:** 14 automated verification tests cross-checking class distribution entropy, target correlation matrices, and zero data loss.

---

#### ── STAGE 2: TRAINING ──

##### TASK 29: CLEAN MODEL RETRAINING & ANTI-LEAKAGE CROSS-VALIDATION
* **Phase Alignment:** Phase 1 (Data Ingestion & Training)
* **Objective:** Retrain all models across Tasks A through E using clean 5-fold Stratified Cross-Validation on balanced, de-leaked datasets.
* **Code Reuse:** Reuses Scikit-learn pipeline structure from `models/task4/`.
* **New Code:** Save retrained models to `models/v2/`; update `reports/metrics/model_comparison.csv` with honest, uninflated metrics.
* **Acceptance Criteria:** Zero models report 100% accuracy; realistic metrics documented; models serialized with preprocessor transformers attached.
* **Tests:** 15 model loading, prediction, score extraction, and cross-validation integrity tests.

##### TASK 30: EXPLAINABLE AI (XAI) & TREESHAP ENGINE INTEGRATION
* **Phase Alignment:** Phase 1 & Phase 3 (AI Diagnostics)
* **Objective:** Implement instance-level explainability for every classifier and regressor prediction.
* **Code Reuse:** Utilizes existing tree-based estimators (Random Forest, LightGBM, CatBoost).
* **New Code:** Create `app/xai_engine.py` integrating TreeSHAP to generate feature contribution waterfall charts and summary plots.
* **Acceptance Criteria:** Every inference returns top-5 positive and negative contributing factors with numerical SHAP values.
* **Tests:** 10 tests verifying SHAP calculation speed, additivity property ($\sum \phi_i = f(x) - E[f(x)]$), and rendering.

---

#### ── STAGE 3: BACKEND ──

##### TASK 31: FASTAPI MODEL SERVICE ALIGNMENT & UNIFIED PREDICTION API
* **Phase Alignment:** Phase 1, Phase 2, Phase 6
* **Objective:** Align `backend/api.py` and `backend/model_service.py` with the newly retrained models and harmonized feature pipeline.
* **Code Reuse:** Reuses existing FastAPI setup, CORS, and Pydantic base classes.
* **New Code:** Implement versioned REST endpoints (`/api/v2/predict/device`, `/api/v2/predict/toxicity`, `/api/v2/predict/recovery`, `/api/v2/predict/revenue`).
* **Acceptance Criteria:** All endpoints accept JSON feature payloads, execute through `app/feature_pipeline.py`, and return predictions with calibrated trust scores.
* **Tests:** 16 automated endpoint tests (`backend/test_api_v2.py`) covering status codes, schema validation, latency $< 150\text{ms}$, and error handling.

##### TASK 32: ASYNCHRONOUS MULTI-MODAL INGESTION API & SECURITY VALIDATION
* **Phase Alignment:** Phase 2 (Universal Intake) & Phase 7 (Security)
* **Objective:** Provide robust programmatic API for multi-modal file uploads (CSV, Image, Video, Audio) with background processing and security sanitization.
* **Code Reuse:** Reuses security rules from `app/security_system.py` and MIME sniffer from `app/universal_uploader.py`.
* **New Code:** Expose `POST /api/v2/upload/multimodal` with asynchronous task dispatch and SHA-256 audit logging.
* **Acceptance Criteria:** Blocks dangerous file extensions (HTTP 400); sanitizes inputs; generates background task ID for large video/dataset processing.
* **Tests:** 12 security and ingestion tests validating file size thresholds, magic byte validation, and async task status polling.

---

#### ── STAGE 4: FRONTEND ──

##### TASK 33: UNIVERSAL MULTI-MODAL HUB DEEPENING & COMPUTER VISION INTEGRATION
* **Phase Alignment:** Phase 2 (Universal Intake), Phase 3 (AI Vision), Phase 4 (3D)
* **Objective:** Deepen the frontend Universal Upload Hub by integrating deep visual component detection, live XAI waterfall plots, and direct links to 3D explosion manuals.
* **Code Reuse:** Reuses `app/universal_uploader.py`, `app/three_d_viewer.py`, `app/validation_engine.py`.
* **New Code:** Integrate lightweight ONNX component detector into `app/component_detection.py`; render interactive SHAP explanations.
* **Acceptance Criteria:** Drag-and-drop of any file type displays instant visual preview, verified trust badge, SHAP factor breakdown, and 1-click routing to specialized sub-labs.
* **Tests:** 14 UI workflow tests verifying file upload states, session state persistence, and cross-module page navigation.

##### TASK 34: PREMIUM CLASSIC ENTERPRISE REDESIGN & ZERO-REGRESSION VALIDATION
* **Phase Alignment:** Phase 1 through Phase 8 (All 34 modules)
* **Objective:** Apply cohesive Classic Industrial Enterprise styling across all 34 modules, verify PDF report generation, and perform full end-to-end regression signoff.
* **Code Reuse:** Reuses all existing modules in `app/`.
* **New Code:** Create `assets/enterprise_theme.css` (Obsidian, Champagne Gold, Emerald, Cyan); comprehensive end-to-end regression test suite (`tests/test_full_suite.py`).
* **Acceptance Criteria:** All 34 modules render flawlessly with zero syntax or runtime errors; design system tokens consistent across all tabs; 100% pass on regression suite.
* **Tests:** 34 module render tests, PDF export validation, database connection stress test, and final production build verification.

---

## 16. ACCEPTANCE TESTING & QUALITY GATES

```
+-------------------------------------------------------------------------------------------------------------+
|                                        ENTERPRISE QUALITY GATES                                             |
+-------+-------------------------+-----------------------------------------+---------------------------------+
| Gate  | Milestone Stage         | Mandatory Quality Threshold             | Verification Mechanism          |
+-------+-------------------------+-----------------------------------------+---------------------------------+
| QG-1  | Stage 1: DATASET        | Zero target leakage; Balanced classes   | Pearson correlation & entropy   |
| QG-2  | Stage 2: TRAINING       | Zero 100% accuracy; Valid 5-fold CV     | Scikit-learn StratifiedKFold    |
| QG-3  | Stage 3: BACKEND        | Latency < 150ms; 100% Swagger schema ok | Pytest async client test suite  |
| QG-4  | Stage 4: FRONTEND       | 34/34 modules operational; Zero console | Automated Streamlit test runner |
+-------+-------------------------+-----------------------------------------+---------------------------------+
```

---

## 17. VERIFICATION & REPOSITORY INTEGRITY

* **Master Plan Location:** `C:\Users\HP\.gemini\antigravity\scratch\e_waste_project\IMPLEMENTATION_MASTER_PLAN.md`
* **Desktop Replica:** `C:\Users\HP\Desktop\azhar\IMPLEMENTATION_MASTER_PLAN.md`
* **Codebase Status:** **ZERO MODIFICATIONS APPLIED TO APPLICATION CODE, DATASETS, OR MODELS.**
* **Next Action:** Awaiting user review and formal approval to commence Stage 1 (Task 27).

*End of Implementation Master Plan.*
