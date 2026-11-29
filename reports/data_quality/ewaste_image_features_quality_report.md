# E-WASTE DATASET QUALITY AUDIT REPORT
**Target Asset:** `ewaste_image_features`  
**Audit Timestamp:** `2026-11-19T06:59:18.449713`  
**Calibrated Quality Score:** **96.2 / 100**  
**Readiness Status:** `EXCELLENT — PRODUCTION READY`  

---

## 1. Structural Overview
- **Total Records (Rows):** 3,000
- **Feature Attributes (Columns):** 26
- **Completeness Ratio:** 100.0% (0 missing cells)
- **Uniqueness Ratio:** 100.0% (0 duplicates)

## 2. Feature Type Breakdown
- **Numeric Features (26):** `device_category, condition, dominant_color, source, width, height, total_pixels, megapixels, aspect_ratio, file_size_kb, brightness, red_mean`
- **Categorical Features (0):** ``

## 3. Statistical Anomalies & Outliers
| Column Name | Outlier Count (IQR > 2.5) |
|---|---|
| `total_pixels` | 1 |
| `megapixels` | 1 |
| `aspect_ratio` | 99 |
| `weight_kg` | 335 |
| `total_recovery_value_usd` | 348 |

## 4. Quality Findings & Remediation Advisory
- ⚠️ Outliers detected in columns: total_recovery_value_usd (348), weight_kg (335), aspect_ratio (99).

*Generated automatically by EcoReclaim AI Enterprise Feature Harmonization Pipeline.*