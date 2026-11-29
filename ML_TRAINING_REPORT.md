# ML TRAINING REPORT — E-WASTE AI
### Task 4: Machine Learning Model Training

**Student:** Azhar Fareed Mulla | **USN:** 2SA25MC002 | **Guide:** Dr. Nisha S Amin  
**Date:** 2026-11-07  
**Training Seed:** 42 | **Test Split:** 20%

---

## 1. Training Overview

| Task | Dataset | Rows | Target | Type | Models Trained |
|------|---------|------|--------|------|---------------|
| A | cleaned_e_waste_data_10k.csv | 10,000 | device_type (15 classes) | Classification | LR, RF, GB |
| B | cleaned_ewaste_classification_data.csv | 2,500 | toxicity_level (5 classes) | Classification | LR, RF, GB |
| C | cleaned_ewaste_image_features.csv | 3,000 | category (24 classes) | Classification | LR, RF, GB |
| D | cleaned_ewaste_dataset_4000.csv | 4,200 | gold_recovery_usd | Regression | Ridge, RF, GB |
| E | cleaned_ewaste_recycling_analytics.csv | 2,000 | revenue_inr | Regression | Ridge, RF, GB |

**Total: 5 tasks × 3 models = 15 trained models + 5 preprocessors + 3 label encoders + 5 feature lists = 28 files**

---

## 2. Classification Results

### Task A — Device Type Classification (10K rows, 15 classes)

| Model | Accuracy | Precision | Recall | F1-Score | Time |
|-------|----------|-----------|--------|----------|------|
| **Logistic Regression** ⭐ | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.5s |
| Random Forest | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.7s |
| Gradient Boosting | 0.9995 | 0.9995 | 0.9995 | 0.9995 | 110.4s |

- **Best Model:** Logistic Regression (fastest, perfect accuracy)
- **3-Fold CV F1:** 0.9999 ± 0.0001
- **Train/Test Split:** 8,000 / 2,000 (stratified)

> ⚠️ **WARNING:** Near-perfect scores (F1=1.0) suggest the synthetic dataset has highly separable features. This does NOT mean the model will perform perfectly on real-world e-waste data. The dataset was synthetically generated with clear patterns per device type.

---

### Task B — Toxicity Level Classification (2,500 rows, 5 classes)

| Model | Accuracy | Precision | Recall | F1-Score | Time |
|-------|----------|-----------|--------|----------|------|
| **Logistic Regression** ⭐ | 0.9020 | 0.8773 | 0.9020 | 0.8881 | 0.1s |
| Random Forest | 0.8880 | 0.8586 | 0.8880 | 0.8372 | 0.4s |
| Gradient Boosting | 0.8940 | 0.8564 | 0.8940 | 0.8717 | 8.6s |

- **Best Model:** Logistic Regression
- **3-Fold CV F1:** 0.9076 ± 0.0071
- **Train/Test Split:** 2,000 / 500 (stratified)
- **Note:** Class weights set to 'balanced' for LR and RF due to imbalanced toxicity levels
- **Assessment:** Good performance (~90% CV F1). Suitable for production use with periodic retraining.

---

### Task C — Image Category Classification (3,000 rows, 24 classes)

| Model | Accuracy | Precision | Recall | F1-Score | Time |
|-------|----------|-----------|--------|----------|------|
| Logistic Regression | 0.2067 | 0.1835 | 0.2067 | 0.1917 | 0.6s |
| Random Forest | 0.3283 | 0.3164 | 0.3283 | 0.3161 | 0.4s |
| **Gradient Boosting** ⭐ | 0.3583 | 0.3525 | 0.3583 | 0.3457 | 46.6s |

- **Best Model:** Gradient Boosting
- **3-Fold CV F1:** 0.2723 ± 0.0370
- **Train/Test Split:** 2,400 / 600 (stratified)

> ⚠️ **WARNING:** Poor performance (F1=0.35, CV=0.27). This is expected because:
> 1. **24 categories** with only 3,000 rows (~125 samples per class)
> 2. **Tabular features only** — no actual image pixel data
> 3. Random baseline for 24 classes would be ~4.2%, so 35% is still 8× better than random
> 
> **Recommendation:** This task needs actual CNN/Vision model with real image data, not tabular ML.

---

## 3. Regression Results

### Task D — Gold Recovery Value Prediction (4,200 rows)

| Model | MAE | RMSE | R² | Time |
|-------|-----|------|----|------|
| **Ridge Regression** ⭐ | 0.0088 | 0.0154 | 1.0000 | 3.6s |
| Random Forest | 0.0127 | 0.0742 | 0.9998 | 10.7s |
| Gradient Boosting | 0.0384 | 0.0686 | 0.9999 | 96.0s |

- **Best Model:** Ridge Regression
- **3-Fold CV R²:** 1.0000 ± 0.0000
- **Target Range:** \$0.00 — \$33.41 (Mean: \$3.29)
- **Train/Test Split:** 3,360 / 840

> ⚠️ **WARNING:** R²=1.0 with MAE=0.0088 suggests:
> 1. Target column may be a linear combination of input features (e.g., gold_weight × gold_price)
> 2. Synthetic data with deterministic formulas
> 3. Dropped profit/revenue columns to prevent obvious leakage, but formula-based leakage may still exist
> 
> **Recommendation:** Investigate which features drive the prediction. If `gold_weight_kg` and `gold_price_per_kg` exist, the target is trivially computable and the model is not learning anything useful.

---

### Task E — Revenue Prediction (2,000 rows)

| Model | MAE (INR) | RMSE (INR) | R² | Time |
|-------|-----------|------------|-----|------|
| **Ridge Regression** ⭐ | 43,777 | 88,653 | 0.9862 | 0.0s |
| Random Forest | 50,161 | 107,447 | 0.9798 | 0.6s |
| Gradient Boosting | 49,679 | 102,398 | 0.9816 | 1.4s |

- **Best Model:** Ridge Regression
- **3-Fold CV R²:** 0.9881 ± 0.0006
- **Target Range:** ₹1,728 — ₹53,30,269 (Mean: ₹5,04,683)
- **Train/Test Split:** 1,600 / 400
- **Dropped:** `profit_inr` (derived from revenue — would cause data leakage)
- **Assessment:** Excellent performance (R²=0.986). Mean error of ₹43,777 on a ₹5 lakh average is ~8.7% error. Production-ready.

---

## 4. Best Models Summary

| Task | Best Model | Key Metric | CV Score | Production Ready? |
|------|-----------|------------|----------|-------------------|
| A — Device Type | Logistic Regression | F1 = 1.0000 | CV = 0.9999 | ⚠️ Synthetic data — needs real-world validation |
| B — Toxicity Level | Logistic Regression | F1 = 0.8881 | CV = 0.9076 | ✅ Yes |
| C — Image Category | Gradient Boosting | F1 = 0.3457 | CV = 0.2723 | ❌ Needs CNN with real images |
| D — Recovery Value | Ridge Regression | R² = 1.0000 | CV = 1.0000 | ⚠️ Possibly formula-based |
| E — Revenue | Ridge Regression | R² = 0.9862 | CV = 0.9881 | ✅ Yes |

---

## 5. Saved Files

### Models (`models/task4/`)

| File | Size | Purpose |
|------|------|---------|
| taskA_preprocessor.pkl | 1.1 KB | StandardScaler + OneHotEncoder for Task A |
| taskA_label_encoder.pkl | 0.5 KB | LabelEncoder for device_type |
| taskA_features.pkl | 0.6 KB | Feature column names |
| taskA_LR.pkl | 10.7 KB | Logistic Regression pipeline ⭐ |
| taskA_RF.pkl | 429.8 KB | Random Forest pipeline |
| taskA_GB.pkl | 1,010.6 KB | Gradient Boosting pipeline |
| taskB_preprocessor.pkl | 1.0 KB | Preprocessor for Task B |
| taskB_label_encoder.pkl | 0.3 KB | LabelEncoder for toxicity_level |
| taskB_features.pkl | 0.4 KB | Feature columns |
| taskB_LR.pkl | 6.3 KB | Logistic Regression ⭐ |
| taskB_RF.pkl | 1,657.1 KB | Random Forest |
| taskB_GB.pkl | 342.2 KB | Gradient Boosting |
| taskC_preprocessor.pkl | 0.9 KB | Preprocessor for Task C |
| taskC_label_encoder.pkl | 0.5 KB | LabelEncoder for category |
| taskC_features.pkl | 0.4 KB | Feature columns |
| taskC_LR.pkl | 15.9 KB | Logistic Regression |
| taskC_RF.pkl | 23,837.3 KB | Random Forest |
| taskC_GB.pkl | 1,569.7 KB | Gradient Boosting ⭐ |
| taskD_preprocessor.pkl | 1.3 KB | Preprocessor for Task D |
| taskD_features.pkl | 0.7 KB | Feature columns |
| taskD_Ridge.pkl | 215.5 KB | Ridge Regression ⭐ |
| taskD_RF.pkl | 8,770.5 KB | Random Forest |
| taskD_GB.pkl | 230.9 KB | Gradient Boosting |
| taskE_preprocessor.pkl | 1.1 KB | Preprocessor for Task E |
| taskE_features.pkl | 0.5 KB | Feature columns |
| taskE_Ridge.pkl | 4.7 KB | Ridge Regression ⭐ |
| taskE_RF.pkl | 7,125.1 KB | Random Forest |
| taskE_GB.pkl | 78.5 KB | Gradient Boosting |

### Reports (`reports/task4/`)

| File | Purpose |
|------|---------|
| all_training_results.json | Complete metrics for all models |
| training_config.json | Training configuration and parameters |

---

## 6. Data Leakage Prevention

| Measure | Applied |
|---------|---------|
| Preprocessor fit on training data only | ✅ |
| Separate preprocessor per task | ✅ |
| Stratified splits for classification | ✅ |
| Dropped ID columns (device_id, serial_number) | ✅ |
| Dropped date columns (collection_date) | ✅ |
| Dropped profit_inr from Task E (derived from revenue) | ✅ |
| Dropped manufacturer/model from Task A (leaky identifiers) | ✅ |

---

## 7. Training Problems

| Problem | Details | Impact |
|---------|---------|--------|
| Task A near-perfect scores | Synthetic data with clear separable patterns | Model may not generalize to real data |
| Task C poor performance | 24 classes from tabular features, no image data | F1=0.35 — unusable for production |
| Task D R²=1.0 | Target likely computed from input features | Model not learning real patterns |
| GB training slow on 10K+ rows | Gradient Boosting took 110s on Task A | Used n_estimators=50 to reduce time |

---

## 8. Technical Configuration

```
Python: 3.x
scikit-learn: 1.8.0
XGBoost: 3.4.1 (available but not used in final run)
LightGBM: 4.7.0 (available but not used in final run)
Random Seed: 42
Test Size: 20%
Cross-Validation: 3-fold stratified (classification) / 3-fold (regression)
n_estimators: 50 (RF, GB)
```

---

## 9. Recommended Next Steps

1. **Task B (Toxicity) model is production-ready** — integrate into Streamlit app for real-time toxicity classification
2. **Task E (Revenue) model is production-ready** — can predict recycling revenue for business planning
3. **Task C needs deep learning** — replace tabular ML with CNN/ResNet for actual image classification
4. **Task A needs real data validation** — test with real-world e-waste device data
5. **Task D needs feature investigation** — check if target is trivially derived from inputs
6. **Add model versioning** — track which model version is deployed
7. **Create prediction API** — build Flask/FastAPI endpoint for model inference
8. **Monitor model drift** — set up periodic retraining schedule

---

## 10. Files Not Modified

- ✅ Original CSV datasets — UNCHANGED
- ✅ Cleaned CSV datasets — UNCHANGED
- ✅ Frontend (streamlit_app.py) — UNCHANGED
- ✅ Backend — UNCHANGED
- ✅ Existing models (models/saved/) — NOT OVERWRITTEN

---

*Report generated: 2026-11-07 | Task 4 COMPLETE*
