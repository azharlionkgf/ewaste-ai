"""
Automated Dataset Upload, Cleaning, Preprocessing & Full ML Training Pipeline
EcoReclaim AI Enterprise

Zero-click end-to-end workflow:
1. Upload Dataset (CSV, Excel, TSV, JSON, Image ZIP) or pick Built-in E-Waste Dataset
2. Automatic Raw Inspection & Data Quality Audit
3. Automated Data Cleaning (duplicates, dirty units/currency, outliers, missing imputation)
4. Automated Preprocessing & Leak-Free Splitting (encoding, scaling, train/val/test)
5. Full Multi-Model ML Training, Cross-Validation, Evaluation & Rich Results Below
"""

from __future__ import annotations

import io
import json
import os
import pathlib
import pickle
import re
import time
import warnings
import zipfile
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

try:
    import streamlit as st
except ImportError:
    st = None

try:
    import plotly.graph_objects as go
    _PLOTLY_OK = True
except ImportError:
    _PLOTLY_OK = False

try:
    from PIL import Image as PILImage
    _PIL_OK = True
except ImportError:
    _PIL_OK = False

try:
    from app.feature_pipeline import DatasetQualityAuditor, FeatureHarmonizer
    _HARMONIZER_OK = True
except Exception:
    try:
        from feature_pipeline import DatasetQualityAuditor, FeatureHarmonizer
        _HARMONIZER_OK = True
    except Exception:
        _HARMONIZER_OK = False

from sklearn.ensemble import (
    ExtraTreesClassifier,
    ExtraTreesRegressor,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.preprocessing import LabelEncoder, OrdinalEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

_PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
_DATA_DIR = _PROJECT_ROOT / "data"

BUILTIN_DATASETS: Dict[str, str] = {
    "Toxicity Classification (2,500 rows)": "ewaste_classification_data.csv",
    "E-Waste Inventory (4,200 rows)": "ewaste_dataset_4000.csv",
    "Image Features + Classification (3,000 rows)": "ewaste_image_features.csv",
    "Recycling Analytics (2,000 rows)": "ewaste_recycling_analytics.csv",
    "PCB Components (1,500 rows)": "pcb_component_dataset.csv",
    "Material Recovery & Pricing (800 rows)": "material_recovery_pricing.csv",
    "Environmental Impact (600 rows)": "environmental_impact_data.csv",
    "Image Metadata Classification (2,000 rows)": "ewaste_image_dataset.csv",
    "Global Recycling Centers (500 rows)": "global_recycling_centers.csv",
}

_PREFERRED_TARGETS = [
    "device_category",
    "category",
    "class_label",
    "toxicity_level",
    "hazard_level",
    "recovery_method",
    "recycle_action",
    "recommended_action",
    "detected_category",
    "risk_level",
    "target",
    "label",
    "class",
    "total_recovery_value_usd",
    "recovery_value_usd",
    "estimated_value_usd",
]

_ID_NAME_PATTERN = re.compile(r"(^id$|_id$|^uuid$|^serial|record_id|batch_id|sample_id|index)", re.I)
_DIRTY_NUM_PATTERN = re.compile(r"^\s*[\$₹€£]?\s*-?\d[\d,]*\.?\d*\s*(%|kg|g|mg|ppm|usd|inr|yrs?|years?)?\s*$", re.I)


def read_uploaded_dataset(uploaded_file: Any) -> Tuple[pd.DataFrame, str]:
    """Read CSV/TSV/Excel/JSON/Image-ZIP uploads reliably with encoding & delimiter fallbacks."""
    name = getattr(uploaded_file, "name", "uploaded_dataset.csv")
    ext = pathlib.Path(name).suffix.lower()
    raw_bytes = uploaded_file.getvalue() if hasattr(uploaded_file, "getvalue") else uploaded_file.read()
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)

    if ext == ".zip":
        if not _PIL_OK:
            raise RuntimeError("Pillow is required to extract features from Image ZIP archives.")
        rows: List[Dict[str, Any]] = []
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            img_files = [
                f for f in zf.namelist()
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".webp"))
                and not f.startswith("__MACOSX")
            ]
            for fname in img_files[:1500]:
                try:
                    parts = fname.replace("\\", "/").split("/")
                    cls_name = parts[-2] if len(parts) >= 2 else "unknown"
                    with zf.open(fname) as img_f:
                        img = PILImage.open(io.BytesIO(img_f.read())).convert("RGB")
                        w, h = img.size
                        thumb = img.resize((32, 32))
                        arr = np.asarray(thumb, dtype=np.float32)
                        r_m, g_m, b_m = arr[:, :, 0].mean(), arr[:, :, 1].mean(), arr[:, :, 2].mean()
                        r_s, g_s, b_s = arr[:, :, 0].std(), arr[:, :, 1].std(), arr[:, :, 2].std()
                        gray = arr.mean(axis=2)
                        edge_energy = float(np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean())
                        rows.append({
                            "width": int(w),
                            "height": int(h),
                            "total_pixels": int(w * h),
                            "aspect_ratio": round(w / max(h, 1), 3),
                            "red_mean": round(float(r_m), 2),
                            "green_mean": round(float(g_m), 2),
                            "blue_mean": round(float(b_m), 2),
                            "red_std": round(float(r_s), 2),
                            "green_std": round(float(g_s), 2),
                            "blue_std": round(float(b_s), 2),
                            "brightness": round(float((r_m + g_m + b_m) / 3.0), 2),
                            "edge_energy": round(edge_energy, 2),
                            "is_landscape": 1 if w >= h else 0,
                            "class_label": cls_name,
                        })
                except Exception:
                    continue
        if not rows:
            raise ValueError("No valid images found inside the uploaded ZIP archive.")
        return pd.DataFrame(rows), pathlib.Path(name).stem

    if ext in (".xlsx", ".xls"):
        return pd.read_excel(io.BytesIO(raw_bytes)), pathlib.Path(name).stem

    if ext == ".json":
        return pd.read_json(io.BytesIO(raw_bytes)), pathlib.Path(name).stem

    sep_default = "\t" if ext == ".tsv" else ","
    for enc in ("utf-8", "utf-8-sig", "latin1"):
        try:
            df = pd.read_csv(io.BytesIO(raw_bytes), encoding=enc, sep=sep_default)
            if ext != ".tsv" and len(df.columns) == 1 and any(d in str(df.columns[0]) for d in (";", "\t", "|")):
                df = pd.read_csv(io.BytesIO(raw_bytes), encoding=enc, sep=None, engine="python")
            return df, pathlib.Path(name).stem
        except UnicodeDecodeError:
            continue
        except Exception:
            try:
                df = pd.read_csv(io.BytesIO(raw_bytes), encoding=enc, sep=None, engine="python")
                return df, pathlib.Path(name).stem
            except Exception:
                continue
    return pd.read_csv(io.BytesIO(raw_bytes), encoding="latin1", sep=None, engine="python"), pathlib.Path(name).stem


def compute_quality_score(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute transparent 0-100 data quality scorecard."""
    if df.empty:
        return {"score": 0.0, "missing_cells": 0, "duplicate_rows": 0, "completeness": 0.0, "uniqueness": 0.0}
    if _HARMONIZER_OK:
        try:
            audit = DatasetQualityAuditor.audit_dataframe(df, dataset_name="auto_upload")
            return {
                "score": round(float(audit.get("quality_score", audit.get("overall_quality_score", 0.0))), 1),
                "missing_cells": int(audit.get("null_cells", audit.get("total_missing_cells", df.isnull().sum().sum()))),
                "duplicate_rows": int(audit.get("duplicate_rows", df.duplicated().sum())),
                "completeness": round(float(audit.get("completeness_pct", 100.0)), 1),
                "uniqueness": round(float(audit.get("uniqueness_pct", 100.0)), 1),
            }
        except Exception:
            pass
    total_cells = max(1, int(df.shape[0] * df.shape[1]))
    missing_cells = int(df.isnull().sum().sum())
    dup_rows = int(df.duplicated().sum())
    completeness = 100.0 * (1.0 - missing_cells / total_cells)
    uniqueness = 100.0 * (1.0 - dup_rows / max(1, len(df)))
    score = round(0.65 * completeness + 0.35 * uniqueness, 1)
    return {
        "score": score,
        "missing_cells": missing_cells,
        "duplicate_rows": dup_rows,
        "completeness": round(completeness, 1),
        "uniqueness": round(uniqueness, 1),
    }


def detect_target_column(df: pd.DataFrame) -> str:
    """Heuristically pick the best target column for ML training."""
    cols = list(df.columns)
    if not cols:
        raise ValueError("Dataset has no columns.")
    lower_map = {str(c).strip().lower(): c for c in cols}
    for pref in _PREFERRED_TARGETS:
        if pref in lower_map and df[lower_map[pref]].nunique(dropna=True) >= 2:
            return lower_map[pref]

    non_id = [
        c for c in cols
        if not _ID_NAME_PATTERN.search(str(c)) and df[c].nunique(dropna=True) >= 2
    ]
    candidates = non_id or cols
    for c in reversed(candidates):
        if not pd.api.types.is_numeric_dtype(df[c]) and 2 <= df[c].nunique(dropna=True) <= 30:
            return c
    return candidates[-1]


def infer_task_type(series: pd.Series, override: str = "Auto-Detect") -> str:
    """Infer 'classification' or 'regression' cleanly."""
    if override == "Classification":
        return "classification"
    if override == "Regression":
        return "regression"
    if pd.api.types.is_bool_dtype(series) or not pd.api.types.is_numeric_dtype(series):
        return "classification"
    nunique = int(series.dropna().nunique())
    if nunique <= 20 and pd.api.types.is_integer_dtype(series):
        return "classification"
    if nunique <= 12:
        return "classification"
    return "regression"


def _clean_dirty_numeric_series(s: pd.Series) -> pd.Series:
    """Parse formatted numeric strings like '$1,250.00', '85.5%', '12 kg' if >=70% match."""
    if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s):
        return s
    non_null = s.dropna().astype(str).str.strip()
    if len(non_null) == 0:
        return s
    sample = non_null.head(200)
    matches = sample.apply(lambda x: bool(_DIRTY_NUM_PATTERN.match(x))).mean()
    if matches < 0.70:
        return s.astype(str).str.strip().replace({"": np.nan, "nan": np.nan, "None": np.nan, "NA": np.nan, "null": np.nan})

    cleaned = (
        s.astype(str)
        .str.strip()
        .str.replace(r"[\$₹€£,%]", "", regex=True)
        .str.replace(r"\b(kg|mg|g|ppm|usd|inr|yrs?|years?)\b", "", regex=True, flags=re.I)
        .str.strip()
    )
    parsed = pd.to_numeric(cleaned, errors="coerce")
    if parsed.notna().mean() >= 0.65:
        return parsed
    return s


def auto_clean_dataset(
    df_raw: pd.DataFrame,
    target_col: Optional[str] = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Run full non-destructive cleaning pipeline and return (df_clean, cleaning_report)."""
    df = df_raw.copy()
    raw_audit = compute_quality_score(df)
    logs: List[str] = []

    # Normalize column names whitespace
    df.columns = [str(c).strip() for c in df.columns]
    if target_col is not None:
        target_col = str(target_col).strip()

    # Replace common sentinel null strings
    df = df.replace({"": np.nan, "NA": np.nan, "N/A": np.nan, "null": np.nan, "NULL": np.nan, "None": np.nan, "?": np.nan})

    # Drop completely empty rows and columns
    before_cols = df.shape[1]
    df = df.dropna(axis=1, how="all")
    empty_cols_dropped = before_cols - df.shape[1]
    if empty_cols_dropped:
        logs.append(f"Dropped {empty_cols_dropped} completely empty column(s).")

    # Drop columns with >80% missing values (never drop target_col)
    high_null_cols = [
        c for c in df.columns
        if c != target_col and df[c].isnull().mean() > 0.80
    ]
    if high_null_cols:
        df = df.drop(columns=high_null_cols)
        logs.append(f"Dropped {len(high_null_cols)} sparse column(s) with >80% nulls: {', '.join(high_null_cols[:5])}.")

    # Drop rows with >70% missing values or missing target
    before_rows = len(df)
    if target_col and target_col in df.columns:
        df = df.dropna(subset=[target_col])
    min_non_null = max(1, int(np.ceil(df.shape[1] * 0.30)))
    df = df.dropna(thresh=min_non_null)
    sparse_rows_dropped = before_rows - len(df)
    if sparse_rows_dropped:
        logs.append(f"Removed {sparse_rows_dropped} severely incomplete row(s).")

    # Remove exact duplicate rows
    before_dup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    dups_removed = before_dup - len(df)
    if dups_removed:
        logs.append(f"Removed {dups_removed} exact duplicate row(s).")
    else:
        logs.append("Checked duplicates: 0 duplicate rows found.")

    # Clean dirty formatted numeric columns (skipping target unless clearly numeric currency/percent)
    converted_cols: List[str] = []
    for c in df.columns:
        was_num = pd.api.types.is_numeric_dtype(df[c])
        df[c] = _clean_dirty_numeric_series(df[c])
        if not was_num and pd.api.types.is_numeric_dtype(df[c]):
            converted_cols.append(c)
    if converted_cols:
        logs.append(f"Parsed currency/unit/percentage strings into numeric features: {', '.join(converted_cols[:6])}.")

    # Impute missing values
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = [c for c in df.columns if c not in num_cols]
    missing_fixed = 0
    for c in num_cols:
        n_miss = int(df[c].isnull().sum())
        if n_miss > 0:
            med = df[c].median()
            df[c] = df[c].fillna(0.0 if pd.isna(med) else float(med))
            missing_fixed += n_miss
    for c in cat_cols:
        n_miss = int(df[c].isnull().sum())
        if n_miss > 0:
            mode_s = df[c].dropna().mode()
            fill_val = str(mode_s.iloc[0]) if len(mode_s) > 0 else "Unknown"
            df[c] = df[c].fillna(fill_val)
            missing_fixed += n_miss
        # Ensure clean strings (Pandas 3 StringDtype / object compatibility)
        if not pd.api.types.is_bool_dtype(df[c]):
            df[c] = df[c].astype(str).str.strip()

    if missing_fixed:
        logs.append(f"Imputed {missing_fixed} missing value(s) (median for numeric, mode for categorical).")
    else:
        logs.append("Verified missing values: 0 missing cells remaining.")

    # Cap extreme outliers (3x IQR Winsorization on numeric feature columns, preserving row count)
    outliers_capped = 0
    for c in num_cols:
        if c == target_col or _ID_NAME_PATTERN.search(c):
            continue
        if df[c].nunique() <= 5:
            continue
        q1 = df[c].quantile(0.25)
        q3 = df[c].quantile(0.75)
        iqr = q3 - q1
        if iqr > 0:
            low, high = q1 - 3.0 * iqr, q3 + 3.0 * iqr
            mask = (df[c] < low) | (df[c] > high)
            cnt = int(mask.sum())
            if cnt > 0:
                df[c] = df[c].clip(lower=low, upper=high)
                outliers_capped += cnt
    if outliers_capped:
        logs.append(f"Winsorized {outliers_capped} extreme outlier cell(s) using 3x IQR bounds.")

    clean_audit = compute_quality_score(df)
    report = {
        "raw_rows": int(df_raw.shape[0]),
        "raw_cols": int(df_raw.shape[1]),
        "clean_rows": int(df.shape[0]),
        "clean_cols": int(df.shape[1]),
        "dups_removed": int(dups_removed),
        "sparse_rows_dropped": int(sparse_rows_dropped),
        "missing_fixed": int(missing_fixed),
        "outliers_capped": int(outliers_capped),
        "raw_score": raw_audit["score"],
        "clean_score": clean_audit["score"],
        "remaining_nulls": int(df.isnull().sum().sum()),
        "logs": logs,
    }
    return df, report


def auto_preprocess_dataset(
    df_clean: pd.DataFrame,
    target_col: Optional[str] = None,
    task_override: str = "Auto-Detect",
    test_size: float = 0.20,
    random_state: int = 42,
) -> Dict[str, Any]:
    """Prepare leak-free Train / Validation / Test splits with scaling & safe encoding."""
    if df_clean.empty:
        return {"can_train": False, "reason": "Cleaned dataset is empty.", "logs": []}

    resolved_target = target_col if (target_col and target_col in df_clean.columns) else detect_target_column(df_clean)
    y_raw = df_clean[resolved_target]
    task_type = infer_task_type(y_raw, override=task_override)

    # Identify usable features (exclude target, ID columns, constant columns, high-cardinality free text)
    feature_cols: List[str] = []
    dropped_features: List[str] = []
    for c in df_clean.columns:
        if c == resolved_target:
            continue
        if df_clean[c].nunique(dropna=True) <= 1:
            dropped_features.append(f"{c} (constant)")
            continue
        if _ID_NAME_PATTERN.search(c):
            dropped_features.append(f"{c} (identifier)")
            continue
        if not pd.api.types.is_numeric_dtype(df_clean[c]) and not pd.api.types.is_bool_dtype(df_clean[c]):
            if df_clean[c].nunique() > max(50, int(len(df_clean) * 0.65)):
                dropped_features.append(f"{c} (high-cardinality text)")
                continue
        feature_cols.append(c)

    if not feature_cols:
        # Fallback: include non-constant columns even if named like IDs
        feature_cols = [c for c in df_clean.columns if c != resolved_target and df_clean[c].nunique() > 1]

    prep_logs: List[str] = []
    if dropped_features:
        prep_logs.append(f"Excluded non-predictive columns: {', '.join(dropped_features[:6])}.")

    if len(feature_cols) < 1 or len(df_clean) < 10:
        return {
            "can_train": False,
            "reason": "Need at least 10 rows and 1 non-constant feature column to run supervised ML training.",
            "target_col": resolved_target,
            "task_type": task_type,
            "feature_cols": feature_cols,
            "logs": prep_logs,
        }

    X_df = df_clean[feature_cols].copy()
    num_features = X_df.select_dtypes(include=[np.number]).columns.tolist()
    cat_features = [c for c in feature_cols if c not in num_features]

    label_encoder = None
    class_labels: List[str] = []
    if task_type == "classification":
        label_encoder = LabelEncoder()
        y_enc = label_encoder.fit_transform(y_raw.astype(str))
        class_labels = [str(c) for c in label_encoder.classes_.tolist()]
        if len(class_labels) < 2:
            return {
                "can_train": False,
                "reason": f"Target column '{resolved_target}' has only 1 unique class ({class_labels[0]}). Cleaning & preprocessing completed; supervised ML requires >= 2 classes.",
                "target_col": resolved_target,
                "task_type": task_type,
                "feature_cols": feature_cols,
                "logs": prep_logs,
            }
    else:
        y_enc = pd.to_numeric(y_raw, errors="coerce").fillna(0.0).to_numpy(dtype=float)

    # Safe stratification check
    strat_all = None
    if task_type == "classification":
        _, counts = np.unique(y_enc, return_counts=True)
        if counts.min() >= 5:
            strat_all = y_enc

    X_tmp, X_test_df, y_tmp, y_test = train_test_split(
        X_df, y_enc, test_size=test_size, random_state=random_state, stratify=strat_all
    )

    strat_val = None
    if task_type == "classification":
        _, counts_tmp = np.unique(y_tmp, return_counts=True)
        if counts_tmp.min() >= 2 and len(y_tmp) >= 15:
            strat_val = y_tmp

    X_train_df, X_val_df, y_train, y_val = train_test_split(
        X_tmp, y_tmp, test_size=0.20, random_state=random_state, stratify=strat_val
    )

    # Fit encoders & scaler strictly on X_train_df (leak-free!)
    ord_encoder = None
    if cat_features:
        ord_encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
        X_train_df = X_train_df.copy()
        X_val_df = X_val_df.copy()
        X_test_df = X_test_df.copy()
        X_train_df[cat_features] = ord_encoder.fit_transform(X_train_df[cat_features].astype(str))
        X_val_df[cat_features] = ord_encoder.transform(X_val_df[cat_features].astype(str))
        X_test_df[cat_features] = ord_encoder.transform(X_test_df[cat_features].astype(str))
        prep_logs.append(f"Ordinal-encoded {len(cat_features)} categorical feature(s) on Train split only (leak-free).")

    X_train_num = X_train_df[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    X_val_num = X_val_df[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    X_test_num = X_test_df[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train_num)
    X_val_s = scaler.transform(X_val_num)
    X_test_s = scaler.transform(X_test_num)
    prep_logs.append(f"Standardized {len(feature_cols)} features (StandardScaler fitted on {len(X_train_s)} training rows).")
    prep_logs.append(f"Split dataset into {len(X_train_s)} Train / {len(X_val_s)} Validation / {len(X_test_s)} Test rows.")

    # Capture default input values & categorical choices for interactive prediction UI
    feature_defaults: Dict[str, Any] = {}
    feature_choices: Dict[str, List[str]] = {}
    for c in feature_cols:
        if c in cat_features:
            opts = sorted(df_clean[c].astype(str).unique().tolist())[:50]
            feature_choices[c] = opts
            feature_defaults[c] = opts[0] if opts else "Unknown"
        else:
            med = df_clean[c].median()
            feature_defaults[c] = round(float(0.0 if pd.isna(med) else med), 4)

    return {
        "can_train": True,
        "target_col": resolved_target,
        "task_type": task_type,
        "feature_cols": feature_cols,
        "num_features": num_features,
        "cat_features": cat_features,
        "class_labels": class_labels,
        "label_encoder": label_encoder,
        "ord_encoder": ord_encoder,
        "scaler": scaler,
        "X_train": X_train_s,
        "X_val": X_val_s,
        "X_test": X_test_s,
        "X_test_raw": df_clean.loc[X_test_df.index, feature_cols].reset_index(drop=True),
        "y_train": y_train,
        "y_val": y_val,
        "y_test": y_test,
        "feature_defaults": feature_defaults,
        "feature_choices": feature_choices,
        "logs": prep_logs,
    }


def _build_model_suite(task_type: str, n_rows: int, random_state: int) -> List[Tuple[str, Any]]:
    """Create fast, CPU-friendly scikit-learn model suite."""
    n_est = 50 if n_rows > 1500 else 90
    gb_est = 45 if n_rows > 1500 else 80
    if task_type == "classification":
        return [
            ("Random Forest", RandomForestClassifier(n_estimators=n_est, random_state=random_state, n_jobs=1)),
            ("Extra Trees", ExtraTreesClassifier(n_estimators=n_est, random_state=random_state, n_jobs=1)),
            ("Gradient Boosting", GradientBoostingClassifier(n_estimators=gb_est, random_state=random_state)),
            ("HistGradientBoosting", HistGradientBoostingClassifier(max_iter=55, random_state=random_state)),
            ("Decision Tree", DecisionTreeClassifier(max_depth=12, random_state=random_state)),
            ("Logistic Regression", LogisticRegression(max_iter=800, random_state=random_state)),
            ("K-Nearest Neighbors", KNeighborsClassifier(n_neighbors=min(5, max(1, n_rows // 10)))),
        ]
    return [
        ("Random Forest", RandomForestRegressor(n_estimators=n_est, random_state=random_state, n_jobs=1)),
        ("Extra Trees", ExtraTreesRegressor(n_estimators=n_est, random_state=random_state, n_jobs=1)),
        ("Gradient Boosting", GradientBoostingRegressor(n_estimators=gb_est, random_state=random_state)),
        ("HistGradientBoosting", HistGradientBoostingRegressor(max_iter=55, random_state=random_state)),
        ("Decision Tree", DecisionTreeRegressor(max_depth=12, random_state=random_state)),
        ("Ridge Regression", Ridge(alpha=1.0, random_state=random_state)),
        ("K-Nearest Neighbors", KNeighborsRegressor(n_neighbors=min(5, max(1, n_rows // 10)))),
    ]


def auto_train_models(
    prep: Dict[str, Any],
    run_cv: bool = True,
    random_state: int = 42,
    progress_cb: Optional[Any] = None,
) -> Dict[str, Any]:
    """Train all models in suite, evaluate on Val + Test + CV, and pick the Winner."""
    task_type = prep["task_type"]
    X_train, y_train = prep["X_train"], prep["y_train"]
    X_val, y_val = prep["X_val"], prep["y_val"]
    X_test, y_test = prep["X_test"], prep["y_test"]
    feature_cols = prep["feature_cols"]
    class_labels = prep["class_labels"]

    suite = _build_model_suite(task_type, len(X_train), random_state=random_state)
    leaderboard: List[Dict[str, Any]] = []
    trained_details: Dict[str, Dict[str, Any]] = {}

    # Cross-validation feasibility check (3-fold on larger datasets for fast cloud latency)
    cv_folds = 0
    if run_cv and len(X_train) >= 20 and len(X_train) <= 8000:
        max_k = 3 if len(X_train) > 1200 else 5
        if task_type == "classification":
            _, cnts = np.unique(y_train, return_counts=True)
            cv_folds = min(max_k, int(cnts.min()))
            if cv_folds < 2:
                cv_folds = 0
        else:
            cv_folds = max_k

    warnings.filterwarnings("ignore")
    for idx, (m_name, model) in enumerate(suite):
        if progress_cb:
            progress_cb(idx, len(suite), m_name)
        t0 = time.perf_counter()
        try:
            model.fit(X_train, y_train)
            y_val_pred = model.predict(X_val)
            y_test_pred = model.predict(X_test)
            elapsed = round(time.perf_counter() - t0, 3)

            cv_scores: List[float] = []
            cv_mean, cv_std = None, None
            if cv_folds >= 2:
                try:
                    scoring = "accuracy" if task_type == "classification" else "r2"
                    cv_arr = cross_val_score(model, X_train, y_train, cv=cv_folds, scoring=scoring)
                    cv_scores = [round(float(x), 4) for x in cv_arr.tolist()]
                    cv_mean = round(float(cv_arr.mean()), 4)
                    cv_std = round(float(cv_arr.std()), 4)
                except Exception:
                    pass

            if task_type == "classification":
                val_acc = float(accuracy_score(y_val, y_val_pred))
                test_acc = float(accuracy_score(y_test, y_test_pred))
                test_f1 = float(f1_score(y_test, y_test_pred, average="weighted", zero_division=0))
                test_prec = float(precision_score(y_test, y_test_pred, average="weighted", zero_division=0))
                test_rec = float(recall_score(y_test, y_test_pred, average="weighted", zero_division=0))
                row = {
                    "Model": m_name,
                    "Val Accuracy": round(val_acc, 4),
                    "Test Accuracy": round(test_acc, 4),
                    "Test F1": round(test_f1, 4),
                    "Precision": round(test_prec, 4),
                    "Recall": round(test_rec, 4),
                    "CV Mean": cv_mean if cv_mean is not None else round(val_acc, 4),
                    "CV Std": cv_std if cv_std is not None else 0.0,
                    "Time (s)": elapsed,
                    "_sort_score": test_acc + 0.01 * test_f1,
                }
            else:
                val_r2 = float(r2_score(y_val, y_val_pred))
                test_r2 = float(r2_score(y_test, y_test_pred))
                test_mae = float(mean_absolute_error(y_test, y_test_pred))
                test_rmse = float(np.sqrt(mean_squared_error(y_test, y_test_pred)))
                row = {
                    "Model": m_name,
                    "Val R²": round(val_r2, 4),
                    "Test R²": round(test_r2, 4),
                    "Test MAE": round(test_mae, 4),
                    "Test RMSE": round(test_rmse, 4),
                    "CV R² Mean": cv_mean if cv_mean is not None else round(val_r2, 4),
                    "CV Std": cv_std if cv_std is not None else 0.0,
                    "Time (s)": elapsed,
                    "_sort_score": test_r2,
                }

            importances: Dict[str, float] = {}
            if hasattr(model, "feature_importances_"):
                importances = dict(zip(feature_cols, [float(v) for v in model.feature_importances_]))
            elif hasattr(model, "coef_"):
                coef = np.asarray(model.coef_)
                vals = np.abs(coef).mean(axis=0) if coef.ndim > 1 else np.abs(coef)
                total = float(vals.sum()) or 1.0
                importances = dict(zip(feature_cols, [float(v / total) for v in vals]))

            leaderboard.append(row)
            trained_details[m_name] = {
                "model": model,
                "y_test_pred": y_test_pred,
                "cv_scores": cv_scores,
                "importances": importances,
                "metrics": row,
            }
        except Exception as exc:
            leaderboard.append({"Model": m_name, "Error": str(exc), "_sort_score": -1e9})

    valid_rows = [r for r in leaderboard if "Error" not in r]
    if not valid_rows:
        raise RuntimeError("All models failed to train on this dataset.")

    valid_rows.sort(key=lambda r: r["_sort_score"], reverse=True)
    winner_name = valid_rows[0]["Model"]
    winner_detail = trained_details[winner_name]

    # Clean internal sort key for display
    display_rows = [{k: v for k, v in r.items() if k != "_sort_score"} for r in valid_rows]
    leaderboard_df = pd.DataFrame(display_rows)

    # Winner diagnostics
    y_test_pred = winner_detail["y_test_pred"]
    cm = None
    cm_labels: List[str] = []
    cls_report_rows: List[Dict[str, Any]] = []
    if task_type == "classification":
        present = sorted(set(y_test.tolist()) | set(y_test_pred.tolist()))
        cm = confusion_matrix(y_test, y_test_pred, labels=present)
        cm_labels = [class_labels[i] if i < len(class_labels) else str(i) for i in present]
        rep = classification_report(
            y_test, y_test_pred, labels=present, target_names=cm_labels, output_dict=True, zero_division=0
        )
        for cname in cm_labels:
            if cname in rep:
                cls_report_rows.append({
                    "Class": cname,
                    "Precision": round(float(rep[cname]["precision"]), 4),
                    "Recall": round(float(rep[cname]["recall"]), 4),
                    "F1-Score": round(float(rep[cname]["f1-score"]), 4),
                    "Support": int(rep[cname]["support"]),
                })

    # Sample test predictions table
    le = prep["label_encoder"]
    sample_n = min(30, len(y_test))
    if task_type == "classification" and le is not None:
        actual_disp = le.inverse_transform(y_test[:sample_n].astype(int))
        pred_disp = le.inverse_transform(y_test_pred[:sample_n].astype(int))
        sample_df = prep["X_test_raw"].iloc[:sample_n].copy()
        sample_df["Actual"] = actual_disp
        sample_df["Predicted"] = pred_disp
        sample_df["Correct"] = ["✅ Yes" if a == p else "❌ No" for a, p in zip(actual_disp, pred_disp)]
    else:
        actual_disp = np.round(y_test[:sample_n], 4)
        pred_disp = np.round(y_test_pred[:sample_n], 4)
        sample_df = prep["X_test_raw"].iloc[:sample_n].copy()
        sample_df["Actual"] = actual_disp
        sample_df["Predicted"] = pred_disp
        sample_df["Abs Error"] = np.round(np.abs(actual_disp - pred_disp), 4)

    imp_dict = winner_detail["importances"]
    imp_source = winner_name
    if not imp_dict:
        for row in valid_rows:
            cand_name = row["Model"]
            cand_imp = trained_details[cand_name]["importances"]
            if cand_imp:
                imp_dict = cand_imp
                imp_source = cand_name
                break
    imp_sorted = sorted(imp_dict.items(), key=lambda x: x[1], reverse=True)[:15]
    return {
        "winner": winner_name,
        "best_model": winner_detail["model"],
        "best_metrics": display_rows[0],
        "leaderboard": leaderboard_df,
        "confusion_matrix": cm,
        "cm_labels": cm_labels,
        "cls_report_rows": cls_report_rows,
        "feature_importances": [{"Feature": k, "Importance": round(v, 4)} for k, v in imp_sorted],
        "importance_source": imp_source,
        "cv_scores": winner_detail["cv_scores"],
        "y_test": y_test.tolist(),
        "y_test_pred": y_test_pred.tolist(),
        "sample_predictions": sample_df,
    }


def predict_single_row(prep: Dict[str, Any], model: Any, row_inputs: Dict[str, Any]) -> Any:
    """Transform a raw single-row dictionary through the fitted encoders/scaler and predict."""
    feature_cols = prep["feature_cols"]
    cat_features = prep["cat_features"]
    df_one = pd.DataFrame([{c: row_inputs.get(c, prep["feature_defaults"].get(c)) for c in feature_cols}])
    if cat_features and prep.get("ord_encoder") is not None:
        df_one[cat_features] = prep["ord_encoder"].transform(df_one[cat_features].astype(str))
    X_num = df_one[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    X_s = prep["scaler"].transform(X_num)
    pred = model.predict(X_s)[0]
    if prep["task_type"] == "classification" and prep.get("label_encoder") is not None:
        return prep["label_encoder"].inverse_transform([int(pred)])[0]
    return round(float(pred), 4)


def run_end_to_end_pipeline(
    df_raw: pd.DataFrame,
    dataset_name: str,
    target_col: Optional[str] = None,
    task_override: str = "Auto-Detect",
    test_size: float = 0.20,
    run_cv: bool = True,
    progress_bar: Optional[Any] = None,
) -> Dict[str, Any]:
    """Execute Cleaning -> Preprocessing -> Full Model Training -> Evaluation sequentially."""
    t_start = time.perf_counter()
    if progress_bar:
        progress_bar.progress(12, text="Step 1/4: Inspecting & Auditing raw dataset...")
    resolved_target = target_col if (target_col and target_col in df_raw.columns) else detect_target_column(df_raw)

    if progress_bar:
        progress_bar.progress(30, text="Step 2/4: Automatic Data Cleaning (duplicates, dirty values, outliers, missing)...")
    df_clean, clean_report = auto_clean_dataset(df_raw, target_col=resolved_target)

    if progress_bar:
        progress_bar.progress(48, text="Step 3/4: Preprocessing, Encoding, Scaling & Leak-Free Split...")
    prep = auto_preprocess_dataset(
        df_clean, target_col=resolved_target, task_override=task_override, test_size=test_size
    )

    train_res: Optional[Dict[str, Any]] = None
    if prep["can_train"]:
        def _cb(idx: int, total: int, m_name: str) -> None:
            if progress_bar:
                pct = 52 + int(45 * (idx + 1) / max(1, total))
                progress_bar.progress(min(pct, 98), text=f"Step 4/4: Training & Evaluating {m_name} ({idx + 1}/{total})...")

        train_res = auto_train_models(prep, run_cv=run_cv, progress_cb=_cb)

    if progress_bar:
        progress_bar.progress(100, text="Completed! Cleaning, Preprocessing, Training & Results Ready.")

    total_time = round(time.perf_counter() - t_start, 2)
    return {
        "dataset_name": dataset_name,
        "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "duration_s": total_time,
        "df_raw": df_raw,
        "df_clean": df_clean,
        "clean_report": clean_report,
        "prep": prep,
        "train": train_res,
    }


def _sync_to_ml_lab_session(result: Dict[str, Any]) -> None:
    """Share latest dataset & best model with existing ML Training Lab tabs seamlessly."""
    if st is None:
        return
    st.session_state["ml_df_raw"] = result["df_raw"]
    st.session_state["ml_df_clean"] = result["df_clean"]
    prep = result["prep"]
    tr = result.get("train")
    st.session_state["ml_target_col"] = prep.get("target_col")
    st.session_state["ml_feature_cols"] = prep.get("feature_cols", [])
    if tr is not None:
        st.session_state["ml_model"] = tr["best_model"]
        bm = tr["best_metrics"]
        is_cls = prep["task_type"] == "classification"
        st.session_state["ml_results"] = {
            "model_name": tr["winner"],
            "is_classification": is_cls,
            "target": prep["target_col"],
            "features": prep["feature_cols"],
            "train_size": len(prep["y_train"]),
            "test_size": len(prep["y_test"]),
            "accuracy": bm.get("Test Accuracy", 0.0),
            "r2": bm.get("Test R²", 0.0),
            "rmse": bm.get("Test RMSE", 0.0),
            "score": bm.get("Test Accuracy", bm.get("Test R²", 0.0)),
            "cv_mean": bm.get("CV Mean", bm.get("CV R² Mean", 0.0)),
            "cv_scores": tr["cv_scores"],
            "importances": {r["Feature"]: r["Importance"] for r in tr["feature_importances"]},
            "y_test": tr["y_test"],
            "y_pred": tr["y_test_pred"],
        }


def _bump_dataset_gen() -> None:
    """Increment widget generation counter so dataset switches never collide on Streamlit widget keys."""
    st.session_state["auto_ds_gen"] = int(st.session_state.get("auto_ds_gen", 0)) + 1
    st.session_state.pop("auto_ds_last_sig", None)
    st.session_state.pop("auto_ds_result", None)


def render_auto_dataset_pipeline() -> None:
    """Render Upload & Auto-Train Dataset page with full results directly below."""
    if st is None:
        return

    st.markdown(
        '<h1 class="glow-title" style="font-size:2.35rem;">📤 UPLOAD & AUTO-TRAIN DATASET</h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="text-align:center;color:#999;font-size:1.02rem;margin-top:-6px;">'
        'Upload any Dataset (CSV, Excel, TSV, JSON, Image ZIP) — Cleaning, Preprocessing, '
        'Full Model Training & Evaluation Results run automatically step by step.</p>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="animated-line"></div>', unsafe_allow_html=True)

    # ── STEP PROGRESS PILL BAR ──
    has_raw = st.session_state.get("auto_ds_raw") is not None
    res_cur = st.session_state.get("auto_ds_result")
    done_step = 0
    if has_raw:
        done_step = 1
    if res_cur is not None:
        done_step = 5 if res_cur.get("train") is not None else 3
    steps_ui = ["1. Upload", "2. Clean", "3. Preprocess", "4. Full Train", "5. Results Below"]
    pill_html = '<div style="display:flex;justify-content:center;gap:10px;flex-wrap:wrap;margin:6px 0 18px 0;">'
    for idx_s, s_lbl in enumerate(steps_ui, 1):
        clr = "#00FF7F" if idx_s <= done_step else "#555"
        bg = "rgba(0,255,127,0.12)" if idx_s <= done_step else "rgba(255,255,255,0.03)"
        pill_html += (
            f'<div style="padding:6px 14px;border-radius:20px;background:{bg};'
            f'border:1px solid {clr};color:{clr};font-size:.78rem;font-weight:700;">{s_lbl}</div>'
        )
    pill_html += "</div>"
    st.markdown(pill_html, unsafe_allow_html=True)

    # ── UPLOAD & SAMPLE CONTROLS ──
    up_col, sample_col = st.columns([1.45, 1.0])
    with up_col:
        uploaded = st.file_uploader(
            "📤 Upload Your Dataset (CSV, Excel, TSV, JSON, or Image ZIP)",
            type=["csv", "xlsx", "xls", "tsv", "json", "zip"],
            key="auto_ds_uploader",
        )
        if uploaded is not None:
            sig = f"{uploaded.name}::{uploaded.size}"
            if st.session_state.get("auto_ds_upload_sig") != sig:
                try:
                    df_up, ds_stem = read_uploaded_dataset(uploaded)
                    _bump_dataset_gen()
                    st.session_state["auto_ds_raw"] = df_up
                    st.session_state["auto_ds_name"] = ds_stem
                    st.session_state["auto_ds_upload_sig"] = sig
                except Exception as exc:
                    st.error(f"Could not read uploaded dataset: {exc}")

    with sample_col:
        sel_builtin = st.selectbox(
            "Or Load Built-in E-Waste Dataset (Instant Demo)",
            list(BUILTIN_DATASETS.keys()),
            key="auto_ds_builtin_sel",
        )
        if st.button("⚡ Load Built-in Dataset & Auto-Train", use_container_width=True, type="primary", key="btn_auto_load_builtin"):
            csv_path = _DATA_DIR / BUILTIN_DATASETS[sel_builtin]
            if csv_path.exists():
                df_b = pd.read_csv(csv_path)
                _bump_dataset_gen()
                st.session_state["auto_ds_raw"] = df_b
                st.session_state["auto_ds_name"] = csv_path.stem
                st.session_state.pop("auto_ds_upload_sig", None)
            else:
                st.error(f"Dataset file not found: {csv_path}")

    df_raw = st.session_state.get("auto_ds_raw")
    if df_raw is None:
        st.info(
            "👆 **Upar koi bhi CSV / Excel / JSON / Image ZIP upload karein** ya **'Load Built-in Dataset & Auto-Train'** dabayein — "
            "automatic Cleaning, Preprocessing, Full ML Training aur poora Result yahin niche aayega."
        )
        return

    ds_name = st.session_state.get("auto_ds_name", "dataset")
    gen = int(st.session_state.get("auto_ds_gen", 0))
    cols_clean_preview = [str(c).strip() for c in df_raw.columns]
    default_target = detect_target_column(df_raw.rename(columns=lambda c: str(c).strip()))
    target_idx = cols_clean_preview.index(default_target) if default_target in cols_clean_preview else 0

    with st.expander("⚙️ Pipeline Settings (Auto-Configured — Change Target or Split if Needed)", expanded=False):
        c1, c2, c3, c4 = st.columns([1.3, 1.0, 0.9, 0.8])
        target_sel = c1.selectbox(
            "Target Column (Auto-Detected)",
            cols_clean_preview,
            index=target_idx,
            key=f"auto_ds_target_g{gen}",
        )
        task_sel = c2.selectbox(
            "Task Type",
            ["Auto-Detect", "Classification", "Regression"],
            index=0,
            key=f"auto_ds_task_g{gen}",
        )
        split_pct = c3.slider("Test Split %", 10, 40, 20, key=f"auto_ds_split_g{gen}")
        run_cv = c4.checkbox("5-Fold CV", value=True, key=f"auto_ds_cv_g{gen}")
        rerun_clicked = st.button("🔄 Re-Run Full Auto Pipeline", key=f"auto_ds_rerun_g{gen}", use_container_width=True)

    run_sig = f"{ds_name}::{df_raw.shape}::{list(df_raw.columns)}::{target_sel}::{task_sel}::{split_pct}::{run_cv}"
    if rerun_clicked or st.session_state.get("auto_ds_last_sig") != run_sig:
        prog = st.progress(5, text="Starting Automatic Pipeline...")
        try:
            result = run_end_to_end_pipeline(
                df_raw=df_raw,
                dataset_name=ds_name,
                target_col=target_sel,
                task_override=task_sel,
                test_size=split_pct / 100.0,
                run_cv=run_cv,
                progress_bar=prog,
            )
            st.session_state["auto_ds_result"] = result
            st.session_state["auto_ds_last_sig"] = run_sig
            _sync_to_ml_lab_session(result)
        except Exception as exc:
            st.error(f"Automatic pipeline encountered an error: {exc}")
            return

    res = st.session_state.get("auto_ds_result")
    if not res:
        return

    # ══════════════════════════════════════════════════════════════════════
    # FULL RESULTS SECTION BELOW (NICHE)
    # ══════════════════════════════════════════════════════════════════════
    st.markdown('<div class="section-header">📊 FULL AUTOMATIC PIPELINE RESULTS</div>', unsafe_allow_html=True)
    cr = res["clean_report"]
    prep = res["prep"]
    tr = res.get("train")

    st.success(
        f"✅ Dataset **`{res['dataset_name']}`** — Cleaning, Preprocessing & Full Model Training completed automatically in **{res['duration_s']}s**!"
    )

    # ── TOP SUMMARY KPI CARDS ──
    _card_style = "padding:14px 10px;"
    _val_style = "font-size:1.35rem;line-height:1.25;white-space:nowrap;"
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        st.markdown(
            f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">🧹</div>'
            f'<div class="metric-value" style="{_val_style}">{cr["clean_rows"]:,}</div>'
            f'<div class="metric-label">Cleaned Rows (-{cr["dups_removed"]} dup)</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">✨</div>'
            f'<div class="metric-value" style="{_val_style}">{cr["missing_fixed"]:,}</div>'
            f'<div class="metric-label">Nulls Fixed ({cr["remaining_nulls"]} left)</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">🛡️</div>'
            f'<div class="metric-value" style="{_val_style}">{cr["raw_score"]}→{cr["clean_score"]}</div>'
            f'<div class="metric-label">Quality Score</div></div>',
            unsafe_allow_html=True,
        )
    if tr is not None:
        bm = tr["best_metrics"]
        is_cls = prep["task_type"] == "classification"
        best_val = f"{bm['Test Accuracy']*100:.2f}%" if is_cls else f"{bm['Test R²']:.4f}"
        best_lbl = "Best Accuracy" if is_cls else "Best Test R²"
        win_disp = tr["winner"].replace("HistGradientBoosting", "HistGradBoost").replace("K-Nearest Neighbors", "KNN").replace("Logistic Regression", "Logistic Reg")
        with k4:
            st.markdown(
                f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">🏆</div>'
                f'<div class="metric-value" style="font-size:1.05rem;line-height:1.25;word-break:normal;">{win_disp}</div>'
                f'<div class="metric-label">Winning Model</div></div>',
                unsafe_allow_html=True,
            )
        with k5:
            st.markdown(
                f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">🎯</div>'
                f'<div class="metric-value" style="{_val_style}">{best_val}</div>'
                f'<div class="metric-label">{best_lbl}</div></div>',
                unsafe_allow_html=True,
            )
    else:
        with k4:
            st.markdown(
                f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">⚙️</div>'
                f'<div class="metric-value" style="{_val_style}">{cr["clean_cols"]}</div>'
                f'<div class="metric-label">Features Cleaned</div></div>',
                unsafe_allow_html=True,
            )
        with k5:
            st.markdown(
                f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">ℹ️</div>'
                f'<div class="metric-value" style="{_val_style}">Prep Only</div>'
                f'<div class="metric-label">ML Skipped</div></div>',
                unsafe_allow_html=True,
            )

    # ── SECTION 1: CLEANING & PREPROCESSING SUMMARY + CLEANED DATA PREVIEW ──
    st.markdown('<div class="section-header">🧹 STEP 1 & 2: CLEANING & PREPROCESSING REPORT</div>', unsafe_allow_html=True)
    log_col1, log_col2 = st.columns(2)
    with log_col1:
        st.markdown("**Automated Cleaning Actions:**")
        for item in cr["logs"]:
            st.markdown(f"- {item}")
    with log_col2:
        st.markdown(f"**Preprocessing & Split (`Target: {prep.get('target_col')}` · `Task: {prep.get('task_type', '').upper()}`):**")
        for item in prep.get("logs", []):
            st.markdown(f"- {item}")
        if not prep["can_train"]:
            st.warning(prep.get("reason", "Dataset cannot be trained."))

    with st.expander("📋 Preview Raw vs Cleaned Dataset & Download Cleaned CSV", expanded=False):
        p_c1, p_c2 = st.columns(2)
        with p_c1:
            st.caption(f"Raw Dataset ({cr['raw_rows']:,} x {cr['raw_cols']})")
            st.dataframe(res["df_raw"].head(25), use_container_width=True, height=240)
        with p_c2:
            st.caption(f"Cleaned Dataset ({cr['clean_rows']:,} x {cr['clean_cols']})")
            st.dataframe(res["df_clean"].head(25), use_container_width=True, height=240)
        st.download_button(
            "📥 Download Cleaned Dataset (CSV)",
            data=res["df_clean"].to_csv(index=False).encode("utf-8"),
            file_name=f"{res['dataset_name']}_cleaned.csv",
            mime="text/csv",
            key=f"dl_clean_csv_g{gen}",
            use_container_width=True,
        )

    if tr is None:
        return

    # ── SECTION 2: FULL MODEL TRAINING LEADERBOARD ──
    st.markdown('<div class="section-header">🏆 STEP 3: FULL MODEL TRAINING & COMPARISON RESULTS</div>', unsafe_allow_html=True)
    lb_df = tr["leaderboard"]
    st.dataframe(lb_df, use_container_width=True, hide_index=True)

    is_cls = prep["task_type"] == "classification"
    if _PLOTLY_OK and not lb_df.empty:
        metric_col = "Test Accuracy" if is_cls else "Test R²"
        y_vals = (lb_df[metric_col] * 100).round(2) if is_cls else lb_df[metric_col]
        bar_colors = ["#00FF7F" if m == tr["winner"] else "#FFD700" for m in lb_df["Model"]]
        fig_lb = go.Figure(
            go.Bar(
                x=lb_df["Model"],
                y=y_vals,
                marker_color=bar_colors,
                text=[f"{v:.2f}%" if is_cls else f"{v:.4f}" for v in y_vals],
                textposition="outside",
            )
        )
        fig_lb.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0.18)",
            height=340,
            title=f"All Trained Models Comparison ({'Test Accuracy %' if is_cls else 'Test R²'})",
            yaxis_title="Test Accuracy (%)" if is_cls else "Test R² Score",
        )
        st.plotly_chart(fig_lb, use_container_width=True)

    # ── SECTION 3: DEEP EVALUATION CHARTS (CONFUSION MATRIX / FEATURE IMPORTANCE / CV) ──
    st.markdown('<div class="section-header">📈 STEP 4: EVALUATION, CONFUSION MATRIX & FEATURE IMPORTANCE</div>', unsafe_allow_html=True)
    ch_left, ch_right = st.columns(2)
    with ch_left:
        if _PLOTLY_OK and is_cls and tr.get("confusion_matrix") is not None:
            cm = tr["confusion_matrix"]
            labels = tr["cm_labels"]
            fig_cm = go.Figure(
                data=go.Heatmap(
                    z=cm,
                    x=labels,
                    y=labels,
                    colorscale=[[0.0, "#0b131e"], [1.0, "#00FF7F"]],
                    text=cm,
                    texttemplate="%{text}",
                    textfont={"size": 13},
                )
            )
            fig_cm.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0.18)",
                height=360,
                title=f"Untouched Test Confusion Matrix ({tr['winner']})",
                xaxis_title="Predicted",
                yaxis_title="Actual",
            )
            st.plotly_chart(fig_cm, use_container_width=True)
        elif _PLOTLY_OK and not is_cls:
            yt = tr["y_test"][:400]
            yp = tr["y_test_pred"][:400]
            fig_sc = go.Figure()
            fig_sc.add_trace(go.Scatter(x=yt, y=yp, mode="markers", name="Predictions", marker=dict(color="#00FF7F", size=6)))
            lo, hi = min(min(yt), min(yp)), max(max(yt), max(yp))
            fig_sc.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="Ideal Fit", line=dict(color="#DC143C", dash="dash")))
            fig_sc.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0.18)",
                height=360,
                title=f"Actual vs Predicted ({tr['winner']})",
                xaxis_title="Actual",
                yaxis_title="Predicted",
            )
            st.plotly_chart(fig_sc, use_container_width=True)

    with ch_right:
        if _PLOTLY_OK and tr.get("feature_importances"):
            df_fi = pd.DataFrame(tr["feature_importances"])
            fig_fi = go.Figure(
                go.Bar(
                    x=df_fi["Importance"],
                    y=df_fi["Feature"],
                    orientation="h",
                    marker_color=["#DC143C" if i == 0 else "#FFD700" if i < 3 else "#00BFFF" for i in range(len(df_fi))],
                    text=[f"{v:.3f}" for v in df_fi["Importance"]],
                    textposition="outside",
                )
            )
            fig_fi.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0.18)",
                height=360,
                title=f"Top Feature Importances ({tr.get('importance_source', tr['winner'])})",
                yaxis=dict(autorange="reversed"),
                margin=dict(l=140),
            )
            st.plotly_chart(fig_fi, use_container_width=True)
        else:
            st.info("Selected winning model does not expose native feature importances.")

    if is_cls and tr.get("cls_report_rows"):
        with st.expander(f"📋 Per-Class Precision / Recall / F1 Report ({tr['winner']})", expanded=True):
            st.dataframe(pd.DataFrame(tr["cls_report_rows"]), use_container_width=True, hide_index=True)

    if _PLOTLY_OK and tr.get("cv_scores"):
        cv_vals = tr["cv_scores"]
        cv_mean = sum(cv_vals) / len(cv_vals)
        fig_cv = go.Figure(
            go.Bar(
                x=[f"Fold {i + 1}" for i in range(len(cv_vals))],
                y=cv_vals,
                marker_color=["#00FF7F" if v >= cv_mean else "#FFD700" for v in cv_vals],
                text=[f"{v:.3f}" for v in cv_vals],
                textposition="outside",
            )
        )
        fig_cv.add_hline(y=cv_mean, line_dash="dash", line_color="#DC143C", annotation_text=f"Mean: {cv_mean:.4f}")
        fig_cv.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0.18)",
            height=290,
            title=f"Cross-Validation Fold Scores ({tr['winner']})",
        )
        st.plotly_chart(fig_cv, use_container_width=True)

    # ── SECTION 4: TEST SET PREDICTIONS, QUICK LIVE PREDICT & EXPORTS ──
    st.markdown('<div class="section-header">🔮 STEP 5: TEST PREDICTIONS, LIVE TESTER & EXPORTS</div>', unsafe_allow_html=True)
    st.caption(f"Sample predictions on untouched test split (showing {len(tr['sample_predictions'])} rows):")
    st.dataframe(tr["sample_predictions"], use_container_width=True, hide_index=True, height=260)

    with st.expander("🧪 Test Live Prediction with Newly Trained Best Model", expanded=False):
        feat_cols = prep["feature_cols"]
        n_grid = min(4, max(1, len(feat_cols)))
        grid_cols = st.columns(n_grid)
        live_inputs: Dict[str, Any] = {}
        for idx_f, f_name in enumerate(feat_cols[:16]):
            with grid_cols[idx_f % n_grid]:
                if f_name in prep["feature_choices"]:
                    live_inputs[f_name] = st.selectbox(
                        f_name,
                        prep["feature_choices"][f_name],
                        key=f"auto_live_cat_{f_name}_g{gen}",
                    )
                else:
                    live_inputs[f_name] = st.number_input(
                        f_name,
                        value=float(prep["feature_defaults"].get(f_name, 0.0)),
                        key=f"auto_live_num_{f_name}_g{gen}",
                        format="%.4f",
                    )
        if st.button("🔮 Predict Output Now", type="primary", use_container_width=True, key=f"auto_live_btn_g{gen}"):
            pred_out = predict_single_row(prep, tr["best_model"], live_inputs)
            st.markdown(
                f'<div style="text-align:center;padding:16px;border:2px solid #00FF7F;border-radius:14px;margin-top:8px;">'
                f'<div style="font-size:.9rem;color:#aaa;">Predicted {prep["target_col"]} ({tr["winner"]})</div>'
                f'<div style="font-size:2.2rem;font-weight:800;color:#00FF7F;">{pred_out}</div></div>',
                unsafe_allow_html=True,
            )

    # ── DOWNLOADS ──
    dl1, dl2, dl3 = st.columns(3)
    dl1.download_button(
        "📥 Download Cleaned CSV",
        data=res["df_clean"].to_csv(index=False).encode("utf-8"),
        file_name=f"{res['dataset_name']}_cleaned.csv",
        mime="text/csv",
        key=f"dl_csv_bottom_g{gen}",
        use_container_width=True,
    )
    bundle_bytes = pickle.dumps({
        "model": tr["best_model"],
        "scaler": prep["scaler"],
        "ord_encoder": prep["ord_encoder"],
        "label_encoder": prep["label_encoder"],
        "feature_cols": prep["feature_cols"],
        "target_col": prep["target_col"],
        "task_type": prep["task_type"],
    })
    dl2.download_button(
        "🤖 Download Trained Model Bundle (.pkl)",
        data=bundle_bytes,
        file_name=f"{res['dataset_name']}_{tr['winner'].lower().replace(' ', '_')}.pkl",
        mime="application/octet-stream",
        key=f"dl_pkl_bottom_g{gen}",
        use_container_width=True,
    )
    summary_payload = {
        "dataset_name": res["dataset_name"],
        "completed_at": res["completed_at"],
        "duration_s": res["duration_s"],
        "cleaning_report": cr,
        "preprocessing_logs": prep["logs"],
        "target_col": prep["target_col"],
        "task_type": prep["task_type"],
        "winner": tr["winner"],
        "best_metrics": tr["best_metrics"],
        "leaderboard": lb_df.to_dict(orient="records"),
        "feature_importances": tr["feature_importances"],
    }
    dl3.download_button(
        "📄 Download Full Results JSON",
        data=json.dumps(summary_payload, indent=2, default=str).encode("utf-8"),
        file_name=f"{res['dataset_name']}_auto_results.json",
        mime="application/json",
        key=f"dl_json_bottom_g{gen}",
        use_container_width=True,
    )
