# EcoReclaim AI: Multi-Modal Electronic Waste Classification, Sub-Second Auto-ML Recovery Valuation, and Multilingual Compliance Intelligence Platform

**Azhar Fareed Mulla, Dr. Nisha S Amin**  
*Department of MCA, SECAB Engineering Institute of Technology, Vijayapur, Karnataka, India*  
**Date:** 02 December 2026  
**Live System:** https://ewaste-ai-azhar.streamlit.app/ · **Source Repository:** https://github.com/azharlionkgf/ewaste-ai

---

**Abstract:** Every year, millions of tonnes of discarded electronics accumulate in landfill sites and informal recycling yards before structured sorting or hazard containment can take place, and by the time toxic leachates enter soil or groundwater the opportunity for safe material recovery has usually passed. This paper presents **EcoReclaim AI**, a web-based multi-modal intelligence platform that automates electronic waste (`e-waste`) classification, estimates element-wise recoverable metal value, and converts raw technical outputs into practical recovery and regulatory actions accessible to non-technical operators. The system integrates two complementary machine learning workflows: first, a pre-trained benchmark comparing six classifiers—Random Forest, XGBoost, LightGBM, CatBoost, Deep Neural Network (`DNN`), and a Stacking Ensemble—evaluated using accuracy, precision, recall, and F1-score across 15 standardized e-waste categories; and second, a sub-second universal Auto-ML pipeline supporting eight selectable algorithms (`Random Forest`, `Extra Trees`, `HistGradientBoosting`, `Gradient Boosting`, `Support Vector Machine`, `Logistic / Ridge Regression`, `Decision Tree`, and `K-Nearest Neighbors`) preceded by canonical `CSV` and `ZIP` format normalization. Beyond tabular data, the platform performs hardware image and video keyframe inspection combining computer vision (`OpenCV`) with Gemini vision-language analysis, cross-matched against an enterprise SQLite knowledge database containing `130` motherboard hardware specifications, `22` spot-priced metals, `1,500` PCB component references, `26` certified recycling centers, and `50,000` inventory records scalable to `1,00,000` rows across `23` relational tables. Every dataset analysis reports dataset structure first, pipeline classification/regression metrics second, and an element-by-element green metallurgical schedule in kilograms (`kg`) alongside net revenue in `14` currencies (including daily auto-updated `₹ INR`). Additionally, full-application runtime localization across `12` languages and a multilingual conversational assistant (`Astra-GPT`) enable operators to navigate, query SQL tables, forecast multi-month ROI, book pickups, and generate compliance certificates natively. In experimental validation, the flagship benchmark ensemble achieved `100.0%` classification accuracy (`XGBoost` `99.95%`), the end-to-end Auto-ML pipeline reached `90.60%` test accuracy on the `2,500`-row toxicity dataset using `HistGradientBoosting` in `1.16s` (`2,486.526 kg` recoverable yield estimation), and all `36/36` automated verification tests passed cleanly. The results demonstrate that combining multi-model predictions with element-level economic schedules, multilingual guidance, and persistent SQLite auditability turns raw e-waste analytics into an immediately deployable circular-economy tool.

**Keywords:** Electronic waste classification, Auto-ML pipeline, multi-modal computer vision, metallurgical recovery valuation, SQLite persistence, multilingual localization, circular economy, XGBoost, HistGradientBoosting.

---

## 1. Introduction

### 1.1 Background

Every year, urban households, IT parks, and industrial facilities retire vast quantities of smartphones, laptops, desktop motherboards, circuit boards, power supplies, and rechargeable batteries. While formal manufacturers publish technical specifications at launch, discarded devices typically arrive at collection hubs stripped of packaging, mixed across brands, and accompanied by uneven spreadsheets or unorganized photographs. By the time informal dismantlers rely on open-pit burning or crude acid baths to extract copper and gold traces, neurotoxic heavy metals such as lead (`Pb`), mercury (`Hg`), cadmium (`Cd`), and brominated flame retardants (`BFRs`) have already contaminated workers and local aquifers, while rare-earth and platinum-group metals remain poorly recovered.

Research across industrial data science and urban mining demonstrates that structured physical, hardware, and compositional attributes—device weight, PCB surface fraction, gold/silver/copper assay concentration, solder mask pattern, chipset socket generation, and chassis material share—carry a crisp signal for both automated categorization and scrap value estimation. Tree-based ensemble architectures such as Random Forest, XGBoost, LightGBM, CatBoost, and Histogram Gradient Boosting consistently achieve high predictive fidelity on such tabular engineering datasets. Yet raw model predictions remain opaque to field technicians, collection hub operators, and small compliance teams. Knowing merely that an image or row belongs to `PCBs/Circuit Boards` leaves a technician without answers to practical questions: how many kilograms of gold, silver, copper, palladium, cobalt, tin, nickel, aluminum, and lithium can actually be recovered, what revenue remains after processing costs, which toxic hazards require stop-work personal protective equipment (`PPE`), and where nearby authorized facilities exist.

### 1.2 Motivation

A critical examination of existing academic e-waste classifiers and commercial recycling utilities reveals four recurring gaps that directly motivated the engineering of **EcoReclaim AI**.

First, dataset ingestion and machine learning evaluation are rarely unified under real-world heterogeneity. Many published studies train a single algorithm on a clean static `.csv` snapshot. In practice, recyclers receive `.xlsx` workbooks, `.json` exports, legacy `.db` SQLite dumps, column-transposed sensor matrices, multi-file `.zip` archives, or raw folders of motherboard photographs. Without an upstream stage that automatically detects structure, transposes misoriented tables, normalizes inputs into a standard canonical `CSV` and `ZIP` bundle, cleans duplicates and missing fields, and benchmarks multiple models rapidly, practitioners cannot move beyond manual spreadsheet cleanup.

Second, image classification and economic valuation usually operate in isolation without deep hardware reference comparison. Recognizing a photograph simply as a "computer part" offers minimal utility when high-grade desktop motherboards (`ASUS ROG Strix`, `MSI`, `Gigabyte`, `Supermicro`) contain dramatically different gold pin density, BGA silicon ICs, and copper trace weights than commodity consumer electronics. Even fewer tools break predicted yield down one element at a time in uniform kilogram (`kg`) terms alongside live daily spot prices in regional currencies such as `₹ INR`.

Third, language, localization, and regulatory barriers limit real-world adoption outside English-speaking analytics teams. Recycling workers, inventory supervisors, and municipal auditors across South Asia, the Middle East, Europe, and East Asia often prefer interacting in native scripts—including Hindi, Urdu, Arabic, Spanish, French, German, Mandarin, Japanese, Russian, Portuguese, and Bengali—while monitoring compliance under jurisdiction-specific laws such as India's `CPCB E-Waste Rules 2022`, the European Union's `WEEE Directive 2012/19/EU` and `RoHS 2011/65/EU`, and the `Basel Convention`.

Fourth, analytics outputs too often stop at static accuracy charts rather than operational continuity. An enterprise recycling facility requires an end-to-end digital ledger where every scan, trained Auto-ML run, device registration batch, pickup booking, compliance certificate, multi-month ROI forecast, and user activity event persists permanently in a inspectable relational database rather than vanishing at browser tab closure.

### 1.3 Research Objectives

The primary objectives of this work are to:

1. **Design and deploy a unified sub-second Auto-ML and normalization pipeline** capable of ingesting heterogeneous file formats (`CSV`, Excel, `JSON`, `SQLite`, `Parquet`, `XML`, `ZIP`, transposed matrices, and multi-image batches), converting inputs cleanly into canonical `CSV`/`ZIP` bundles, and benchmarking eight selectable machine learning algorithms (`Random Forest`, `Extra Trees`, `HistGradientBoosting`, `Gradient Boosting`, `SVM`, `Logistic/Ridge Regression`, `Decision Tree`, and `KNN`) alongside six pre-trained benchmark ensembles (`Stacking Ensemble`, `Random Forest`, `XGBoost`, `LightGBM`, `CatBoost`, `DNN`) using accuracy, F1-score, R², and cross-validation.
2. **Build a multi-modal photonic inspection and relational hardware comparison engine** integrating computer vision (`OpenCV`) and vision-language telemetry with a `23`-table persistent SQLite database (`data/ewaste_enterprise.db`) indexing `130` motherboard/hardware specifications, `1,500` PCB component records, `22` spot-priced metals, `26` recycling centers, and `50,000` inventory records scalable to `1,00,000` rows, accessible directly via an integrated SQLite Database Explorer and SQL query console.
3. **Convert model and assay outputs into actionable, multilingual operational reports**—presenting raw dataset schema previews prior to pipeline metrics and culminating in a clear, green-highlighted element-by-element metallurgical yield schedule (`kg`), net profit estimation across `14` currencies, full `12`-language runtime UI translation, safety stop-work protocols, multi-month investor ROI curves, and conversational guidance via `Astra-GPT`.

Through these contributions, this paper seeks to bridge the gap between academic e-waste classification benchmarks and an immediately deployable, browser-accessible intelligence platform tailored for practical recycling operations and institutional mentoring.

---

## 2. System Architecture and Methodology

### 2.1 Stage-1 Canonical Conversion and Sub-Second Auto-ML Pipeline

All tabular, semi-structured, and image-batch uploads enter a unified ingestion controller (`app/auto_ml_pipeline.py`). Regardless of input format (`CSV` with non-UTF encodings or arbitrary delimiters, `.xlsx`/`.ods`, `JSON`/`JSONL`, `Parquet`, `SQLite`, `XML`, `ZIP`, or raw device photo collections), Stage 1 validates schema orientation—automatically transposing column-oriented matrices when detected—and materializes downloadable canonical `CSV` and `ZIP` artifacts cleanly in milliseconds. Before running inference, **Step 1B** surfaces dataset dimensions, column schemas, category distributions, and raw record previews directly to the operator. Next, automated cleaning executes deduplication, unit normalization (`mg`, `g`, `kg`, `$`), configurable imputation (`Median`, `Mean`, `Zero`, `Mode`), `IQR` outlier capping, and hybrid One-Hot + Ordinal scaling inside leak-free train/test splits. In **Express Mode**, vectorized tree and linear models train in under one second while updating KPI cards, confusion diagnostics, Auto-EDA charts, and batch prediction exporters.

### 2.2 Multi-Modal Vision Assay and Expanded Reference Comparison

For single photographs or short teardown videos, the platform extracts key video frames via `OpenCV` and computes hardware forensic features alongside structured vision-language prompts (`src/device_specs_engine.py`). Predictions are cross-validated against a self-contained SQLite comparison catalog containing `130` motherboard and device hardware models (`motherboard_hardware_catalog`), `1,500` sub-component signatures (`pcb_components_db`), and `22` spot-priced elements (`material_prices`). Rather than emitting an isolated category string, the assay quantifies physical weight (`kg` and `g`), processor/socket/chipset topology, hazardous chemical flags, disassembly precautions, and recovered quantities across precious (`Au`, `Ag`, `Pd`, `Pt`), conductive (`Cu`, `Al`, `Sn`), and battery-critical (`Co`, `Li`, `Ni`) fractions.

### 2.3 Ordered Dataset Valuation Output & Enterprise SQLite Vault

Under every processed dataset or enterprise inventory filter, the final reporting layer computes nine individual elemental yields (`Gold` through `Lithium`), converts each weight uniformly into kilograms (`kg`) and localized monetary value (`14` currencies synced with daily auto-updating market spot rates in `₹ INR` and `USD`), applies an `18%` operational logistics/processing deduction, and prints the one-by-one element breakdown inside a dedicated green-accented yield container (`#00FF7F`) directly beneath pipeline results. All user actions across scanning, Auto-ML runs, device intake, doorstep pickup booking, compliance certification, ROI forecasting, and SQL queries are persisted automatically inside `23` relational tables (`data/ewaste_enterprise.db`, `31.28 MB`) and inspectable anytime via a dedicated **`🗄️ Database`** page immediately preceding **`ℹ️ About`** as well as **`📋 My Activity`**.

### 2.4 Full-Application Runtime Localization Engine and Astra-GPT

To ensure complete interface accessibility beyond top-level headers, `EcoReclaim AI` couples static dictionary keys (`src/i18n.py`) with a non-invasive runtime localization interceptor (`src/st_i18n_runtime.py`) wrapping both module-level Streamlit calls and container `DeltaGenerator` widgets via a thread-local re-entrancy guard. A pre-built JSON lexicon covering `1,175` curated UI strings across all `11` non-English languages (`Hindi`, `Urdu`, `Arabic`, `Spanish`, `French`, `German`, `Chinese Simplified`, `Japanese`, `Russian`, `Portuguese`, and `Bengali`) translates tabs, HTML cards, dropdown options (`format_func`), DataFrame headers, Plotly titles, and dynamic numeric badges at `O(1)` lookup speed while keeping internal English routing identifiers intact and injecting RTL layout styling for Arabic and Urdu. Conversational assistance is provided by `Astra-GPT` powered by Gemini Flash-Lite alongside offline curated e-waste knowledge fallback.

---

## 3. Experimental Setup and Empirical Results

### 3.1 Multi-Model Classification Benchmark

Table 1 reports test-set evaluation performance measured on the `10,000`-record synthetic and engineering cross-validated e-waste benchmark spanning `15` device categories and `40` physical/material features (`reports/metrics/model_comparison.csv`).

| Model Architecture | Paradigm | Accuracy | Precision | Recall | F1-Score | Train Time (s) |
|---|---|---:|---:|---:|---:|---:|
| Random Forest | Bagging Tree Ensemble | 100.00% | 1.0000 | 1.0000 | 1.0000 | 0.75 |
| Stacking Ensemble | Meta-Learner Blending | 100.00% | 1.0000 | 1.0000 | 1.0000 | 0.00* |
| LightGBM | Histogram Leaf-wise GBDT | 100.00% | 1.0000 | 1.0000 | 1.0000 | 1.55 |
| CatBoost | Symmetric Oblivious GBDT | 100.00% | 1.0000 | 1.0000 | 1.0000 | 16.33 |
| Deep Neural Net (DNN) | 4-Layer Dense MLP | 100.00% | 1.0000 | 1.0000 | 1.0000 | 3.37 |
| XGBoost | Exact Greedy GBDT | 99.95% | 0.9995 | 0.9995 | 0.9995 | 2.28 |

*\*Stacking meta-learner aggregates pre-fitted base estimators.*

### 3.2 Real-Time Auto-ML, Metallurgical Valuation, and Enterprise DB Scale

To validate heterogeneous dataset agility and live cloud deployment responsiveness (`https://ewaste-ai-azhar.streamlit.app/`), end-to-end execution was evaluated on the `2,500`-row × `26`-column `Toxicity Classification` dataset and the relational SQLite enterprise vault:

- **Auto-ML Winner & Latency:** `HistGradientBoosting` achieved **`90.60%` test accuracy** with full Stage-1 CSV/ZIP normalization, cleaning, preprocessing, and leaderboard ranking completing in **`1.16s`**.
- **One-by-One Green Yield Breakdown (2,500-Row Toxicity Run):** Estimated **`2,486.526 kg`** total recoverable elements—comprising `Gold (Au): 0.120 kg`, `Silver (Ag): 0.696 kg`, `Copper (Cu): 918.277 kg`, `Palladium (Pd): 0.02880 kg`, `Cobalt (Co): 101.327 kg`, `Tin (Sn): 151.991 kg`, `Nickel (Ni): 113.993 kg`, `Aluminum (Al): 1,171.595 kg`, and `Lithium (Li): 28.498 kg`—yielding **`$33,463.64` (`₹2,894,605`)** gross recovery value and **`$27,440.19` (`₹2,373,576`)** net revenue (`82%` margin).
- **Enterprise Relational Database Metrics (`ewaste_enterprise.db`, `31.28 MB`):** `50,000` seeded inventory rows (scalable cleanly to `1,00,000`), `5,000` processing logs, `1,500` PCB component entries, `130` motherboard hardware specifications, `22` spot-priced materials, `26` recycling centers, `14` hazardous chemicals, `12` global compliance statutes, and `8` persistent user vault tables (`23` relational tables total).
- **Regression & End-to-End Automated Test Suite:** `36/36` automated verification tests across `tests/test_3d_and_assets.py`, `tests/test_auto_ml_pipeline.py`, and `tests/test_platform.py` passed (`Pytest`), covering CSV/ZIP canonicalization, UI state safety across `12` languages and `14` currencies, SQLite persistence, and live `AppTest` navigation.

---

## 4. Discussion and Practical Implications

The empirical results confirm that decoupling internal model logic from display localization and presentation yields substantial operational flexibility. By routing all datasets through Stage-1 canonical `CSV`/`ZIP` standardization prior to cleaning and training, the system handles non-standard enterprise exports without forcing technicians to debug encoding errors. Presenting the raw dataset contents before model evaluation prevents blind "black-box" trust, while locating the element-by-element green `kg` inventory and net revenue summary cleanly at the end turns statistical accuracy directly into plant economics.

Certain practical limitations remain. Vision-based metal estimation from uncalibrated consumer photographs depends on visual component density and hardware catalog cross-matching (`130` flagship and desktop boards) rather than destructive ICP-MS laboratory smelting assays; accordingly, all currency figures serve as engineering valuation benchmarks subject to regional purity deductions. Additionally, live exchange-rate and bullion ticker refreshes gracefully degrade to cached daily seeded values during offline operation.

---

## 5. Conclusion and Future Work

This paper presented the design, implementation, and experimental validation of **EcoReclaim AI**, an integrated multi-modal e-waste intelligence and circular recovery platform developed under the Department of MCA at SECAB Engineering Institute of Technology, Vijayapur. Unifying high-accuracy ensemble classifiers, sub-second any-format Auto-ML normalization, OpenCV/Gemini hardware forensics, persistent `23`-table SQLite enterprise warehousing, `12`-language runtime UI translation, and `14`-currency market valuation converts raw technical analytics into practical guidance for recyclers, compliance officers, and mentors alike. Future extensions will incorporate edge-quantized PCB object segmentation models for real-time conveyor belt sorting, cryptographically signed Extended Producer Responsibility (`EPR`) ledger anchors, and automated robotics disassembly sequencing export.

---

## References

[1] V. Forti, C. P. Baldé, R. Kuehr, and G. Bel, *The Global E-waste Monitor 2024: Quantities, Flows and Resources*, United Nations Institute for Training and Research (UNITAR) and International Telecommunication Union (ITU), Geneva/Bonn, 2024.  
[2] C. B. M. Garlapati, "E-waste in India and developed countries: Management, recycling, business and biotechnological initiatives," *Renewable and Sustainable Energy Reviews*, vol. 54, pp. 874–881, 2016.  
[3] L. Breiman, "Random Forests," *Machine Learning*, vol. 45, no. 1, pp. 5–32, 2001.  
[4] T. Chen and C. Guestrin, "XGBoost: A Scalable Tree Boosting System," in *Proc. 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, San Francisco, CA, USA, 2016, pp. 785–794.  
[5] G. Ke et al., "LightGBM: A Highly Efficient Gradient Boosting Decision Tree," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 30, 2017.  
[6] L. Prokhorenkova, G. Gusev, A. Vorobev, A. V. Dorogush, and A. Gulin, "CatBoost: Unbiased boosting with categorical features," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 31, 2018.  
[7] P. Nowakowski and T. Pamula, "Application of deep learning object classifier to improve e-waste collection planning," *Waste Management*, vol. 109, pp. 1–9, 2020.  
[8] Central Pollution Control Board (CPCB), *E-Waste (Management) Rules, 2022*, Ministry of Environment, Forest and Climate Change, Government of India, New Delhi, 2022.
