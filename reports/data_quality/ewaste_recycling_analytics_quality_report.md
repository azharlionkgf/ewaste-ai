# E-WASTE DATASET QUALITY AUDIT REPORT
**Target Asset:** `ewaste_recycling_analytics`  
**Audit Timestamp:** `2026-11-19T06:59:18.875497`  
**Calibrated Quality Score:** **96.2 / 100**  
**Readiness Status:** `EXCELLENT — PRODUCTION READY`  

---

## 1. Structural Overview
- **Total Records (Rows):** 2,000
- **Feature Attributes (Columns):** 30
- **Completeness Ratio:** 100.0% (0 missing cells)
- **Uniqueness Ratio:** 100.0% (0 duplicates)

## 2. Feature Type Breakdown
- **Numeric Features (30):** `city, facility_type, year, month, quarter, capacity_kg, input_kg, processed_kg, waste_kg, recyclable_percentage, copper_content_g, gold_content_mg`
- **Categorical Features (0):** ``

## 3. Statistical Anomalies & Outliers
| Column Name | Outlier Count (IQR > 2.5) |
|---|---|
| `capacity_kg` | 51 |
| `input_kg` | 92 |
| `processed_kg` | 104 |
| `waste_kg` | 169 |
| `copper_content_g` | 138 |
| `gold_content_mg` | 177 |
| `silver_content_mg` | 170 |
| `plastic_g` | 137 |
| `steel_g` | 131 |
| `aluminum_g` | 152 |

## 4. Quality Findings & Remediation Advisory
- ⚠️ Outliers detected in columns: gold_content_mg (177), silver_content_mg (170), waste_kg (169).

*Generated automatically by EcoReclaim AI Enterprise Feature Harmonization Pipeline.*