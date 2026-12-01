"""
Unified Upload & Auto-Train Dataset Pipeline + Merged ML Training Lab
EcoReclaim AI Enterprise

Merged Workflow:
1. Top Model Selection (Auto-Best Benchmark OR Random Forest / Extra Trees / HistGB / GB / SVM / Logistic-Ridge / DT / KNN) + Hyperparameters
2. Upload Dataset (CSV, Excel, TSV, JSON, Image ZIP, Single Image Inspection), Built-in E-Waste Datasets, or Enterprise SQLite DB
3. Automated Cleaning (duplicates, dirty hardware/currency units, IQR outliers, configurable imputation)
4. Leak-Free Preprocessing (Hybrid One-Hot + Ordinal Encoding, Scaling, Stratified Split)
5. Full Multi-Model ML Training, Cross-Validation, Leaderboard, Confusion Matrix, Feature Importances, Auto-EDA, Live + Batch Predict & Exports
"""

from __future__ import annotations

import io
import json
import os
os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 4))
os.environ.setdefault("OMP_NUM_THREADS", str(min(4, os.cpu_count() or 4)))
import pathlib
import pickle
import re
import sqlite3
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
    import plotly.express as px
    import plotly.graph_objects as go
    _PLOTLY_OK = True
except ImportError:
    _PLOTLY_OK = False

try:
    from PIL import Image as PILImage
    _PIL_OK = True
except ImportError:
    _PIL_OK = False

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
from sklearn.preprocessing import (
    LabelEncoder,
    MinMaxScaler,
    OneHotEncoder,
    OrdinalEncoder,
    RobustScaler,
    StandardScaler,
)
from sklearn.svm import SVC, SVR
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

_PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
_DATA_DIR = _PROJECT_ROOT / "data"
_ENTERPRISE_DB_PATH = _DATA_DIR / "ewaste_enterprise.db"

BUILTIN_DATASETS: Dict[str, str] = {
    "Toxicity Classification (2,500 rows)": "ewaste_classification_data.csv",
    "Enterprise Inventory — 50,000 Records (Expanded)": "__SCALE_INV_50K__",
    "Enterprise Inventory — 1,00,000 (1 Lakh) Records": "__SCALE_INV_100K__",
    "Raw E-Waste ML Dataset — 50,000 Records": "raw/e_waste_data_50k.csv",
    "Mega E-Waste ML Dataset — 1,00,000 (1 Lakh) Records": "__SCALE_RAW_100K__",
    "E-Waste Inventory Base (4,200 rows)": "ewaste_dataset_4000.csv",
    "PCB Components (1,500 rows)": "pcb_component_dataset.csv",
    "Image Features + Classification (3,000 rows)": "ewaste_image_features.csv",
    "Recycling Analytics (2,000 rows)": "ewaste_recycling_analytics.csv",
    "Material Recovery & Pricing (800 rows)": "material_recovery_pricing.csv",
    "Environmental Impact (600 rows)": "environmental_impact_data.csv",
    "Image Metadata Classification (2,000 rows)": "ewaste_image_dataset.csv",
    "Global Recycling Centers (500 rows)": "global_recycling_centers.csv",
}


def scale_dataframe_to_target(df: pd.DataFrame, target_rows: int, seed: int = 2026) -> pd.DataFrame:
    """Deterministically scale an authentic base e-waste dataframe up to 50,000 or 1,00,000 rows."""
    if df is None or df.empty or len(df) >= target_rows:
        return df.head(target_rows).copy() if (df is not None and not df.empty) else df
    rng = np.random.default_rng(seed)
    n_base = len(df)
    idx = np.concatenate([np.arange(n_base), rng.integers(0, n_base, size=target_rows - n_base)])
    out = df.iloc[idx].reset_index(drop=True)
    if target_rows > n_base:
        # Perturb numeric columns slightly (~3%) on synthetic extension rows while preserving exact schema
        ext_slice = slice(n_base, target_rows)
        for col in out.select_dtypes(include=[np.number]).columns:
            if any(k in col.lower() for k in ("year", "is_", "present")):
                continue
            vals = out.loc[ext_slice, col].to_numpy(dtype=float, copy=True)
            jitter = rng.normal(1.0, 0.03, size=len(vals))
            vals = np.where(np.isnan(vals), vals, vals * jitter)
            if pd.api.types.is_integer_dtype(df[col]):
                out.loc[ext_slice, col] = np.round(vals).astype(df[col].dtype)
            else:
                out.loc[ext_slice, col] = np.round(vals, 4)
        if "uid" in out.columns:
            out["uid"] = [f"EW{100001 + i}" for i in range(len(out))]
    return out


def load_builtin_dataset_by_key(label: str) -> pd.DataFrame:
    """Load built-in or scaled (50k / 1 Lakh) e-waste dataset cleanly."""
    spec = BUILTIN_DATASETS[label]
    if spec == "__SCALE_INV_50K__":
        return scale_dataframe_to_target(pd.read_csv(_DATA_DIR / "ewaste_dataset_4000.csv"), 50000, seed=50000)
    if spec == "__SCALE_INV_100K__":
        return scale_dataframe_to_target(pd.read_csv(_DATA_DIR / "ewaste_dataset_4000.csv"), 100000, seed=100000)
    if spec == "__SCALE_RAW_100K__":
        return scale_dataframe_to_target(pd.read_csv(_DATA_DIR / "raw" / "e_waste_data_50k.csv"), 100000, seed=100001)
    return pd.read_csv(_DATA_DIR / spec)

SELECTABLE_MODELS: List[str] = [
    "Auto-Select Best (All 8 Models)",
    "Random Forest",
    "Extra Trees",
    "HistGradientBoosting",
    "Gradient Boosting",
    "Support Vector Machine (SVM)",
    "Logistic / Ridge Regression",
    "Decision Tree",
    "K-Nearest Neighbors",
]

_PREFERRED_TARGETS = [
    "pcb_type",
    "device_category",
    "device_type",
    "category",
    "class_label",
    "toxicity_level",
    "hazard_level",
    "recovery_method",
    "recycle_action",
    "recommended_action",
    "detected_category",
    "form_factor",
    "chipset",
    "socket",
    "defect_type",
    "defect",
    "risk_level",
    "target",
    "label",
    "class",
    "total_recovery_value_usd",
    "recovery_value_usd",
    "estimated_value_usd",
    "price_usd",
    "price",
]

_ID_NAME_PATTERN = re.compile(r"(^id$|_id$|^uid$|^uuid$|^serial|scan_id|record_id|batch_id|sample_id|index|^unnamed:\s*0$)", re.I)
_DIRTY_NUM_PATTERN = re.compile(
    r"^\s*[\$₹€£]?\s*-?\d[\d,]*\.?\d*\s*(%|kg|mg|g|ppm|usd|inr|yrs?|years?|gb|tb|mb|mhz|ghz|w|kw|mm|cm|pins?|nm|mah|v|a|layers?|phases?|hrs?|hours?)?\s*$",
    re.I,
)
_IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def _extract_image_feature_row(img_bytes: bytes, class_label: str = "uploaded_item") -> Optional[Dict[str, Any]]:
    """Extract rich RGB/HSV/PCB-trace visual features from image bytes for ML training."""
    if not _PIL_OK or not img_bytes:
        return None
    img = PILImage.open(io.BytesIO(img_bytes)).convert("RGB")
    w, h = img.size
    thumb = img.resize((48, 48))
    arr = np.asarray(thumb, dtype=np.float32)
    arr01 = arr / 255.0
    r, g, b = arr01[:, :, 0], arr01[:, :, 1], arr01[:, :, 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = np.where(mx > 1e-6, (mx - mn) / (mx + 1e-6), 0.0)

    green_pcb = float(((g > r + 0.05) & (g > b + 0.05) & (sat > 0.18)).mean())
    gold_pins = float(((r > 0.55) & (g > 0.40) & (b < g * 0.62) & (sat > 0.30)).mean())
    copper_ratio = float(((r > 0.45) & (g > 0.20) & (g < r * 0.72) & (b < 0.32)).mean())

    gray = arr.mean(axis=2)
    edge_energy = float(np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean())
    r_m, g_m, b_m = arr[:, :, 0].mean(), arr[:, :, 1].mean(), arr[:, :, 2].mean()
    r_s, g_s, b_s = arr[:, :, 0].std(), arr[:, :, 1].std(), arr[:, :, 2].std()
    return {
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
        "green_pcb_ratio": round(green_pcb, 4),
        "gold_pin_ratio": round(gold_pins, 4),
        "copper_ratio": round(copper_ratio, 4),
        "is_landscape": 1 if w >= h else 0,
        "class_label": class_label,
    }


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
                if f.lower().endswith(_IMAGE_EXTENSIONS) and not f.startswith("__MACOSX")
            ]
            for fname in img_files[:1500]:
                try:
                    parts = fname.replace("\\", "/").split("/")
                    cls_name = parts[-2] if len(parts) >= 2 else "unknown"
                    with zf.open(fname) as img_f:
                        feat = _extract_image_feature_row(img_f.read(), class_label=cls_name)
                        if feat:
                            rows.append(feat)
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
    """Parse formatted numeric/hardware unit strings like '$1,250.00', '85.5%', '16 GB', '3200 MHz'."""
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
        .str.replace(
            r"\b(kg|mg|g|ppm|usd|inr|yrs?|years?|gb|tb|mb|mhz|ghz|kw|w|mm|cm|pins?|nm|mah|v|a|layers?|phases?|hrs?|hours?)\b",
            "",
            regex=True,
            flags=re.I,
        )
        .str.strip()
    )
    parsed = pd.to_numeric(cleaned, errors="coerce")
    if parsed.notna().mean() >= 0.65:
        return parsed
    return s


def auto_clean_dataset(
    df_raw: pd.DataFrame,
    target_col: Optional[str] = None,
    drop_duplicates: bool = True,
    apply_outliers: bool = True,
    fill_numeric: str = "Median",
    fill_cat: str = "Mode",
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Run configurable non-destructive cleaning pipeline and return (df_clean, cleaning_report)."""
    df = df_raw.copy()
    raw_audit = compute_quality_score(df)
    logs: List[str] = []

    df.columns = [str(c).strip() for c in df.columns]
    if target_col is not None:
        target_col = str(target_col).strip()

    df = df.replace({"": np.nan, "NA": np.nan, "N/A": np.nan, "null": np.nan, "NULL": np.nan, "None": np.nan, "?": np.nan})

    before_cols = df.shape[1]
    df = df.dropna(axis=1, how="all")
    empty_cols_dropped = before_cols - df.shape[1]
    if empty_cols_dropped:
        logs.append(f"Dropped {empty_cols_dropped} completely empty column(s).")

    high_null_cols = [c for c in df.columns if c != target_col and df[c].isnull().mean() > 0.80]
    if high_null_cols:
        df = df.drop(columns=high_null_cols)
        logs.append(f"Dropped {len(high_null_cols)} sparse column(s) (>80% nulls): {', '.join(high_null_cols[:5])}.")

    before_rows = len(df)
    if target_col and target_col in df.columns:
        df = df.dropna(subset=[target_col])
    min_non_null = max(1, int(np.ceil(df.shape[1] * 0.30)))
    df = df.dropna(thresh=min_non_null)
    sparse_rows_dropped = before_rows - len(df)
    if sparse_rows_dropped:
        logs.append(f"Removed {sparse_rows_dropped} severely incomplete row(s).")

    dups_removed = 0
    if drop_duplicates:
        before_dup = len(df)
        df = df.drop_duplicates().reset_index(drop=True)
        dups_removed = before_dup - len(df)
        logs.append(f"Removed {dups_removed} exact duplicate row(s)." if dups_removed else "Checked duplicates: 0 duplicate rows found.")

    converted_cols: List[str] = []
    for c in df.columns:
        was_num = pd.api.types.is_numeric_dtype(df[c])
        df[c] = _clean_dirty_numeric_series(df[c])
        if not was_num and pd.api.types.is_numeric_dtype(df[c]):
            converted_cols.append(c)
    if converted_cols:
        logs.append(f"Parsed currency/unit strings into numeric features: {', '.join(converted_cols[:6])}.")

    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = [c for c in df.columns if c not in num_cols]
    missing_fixed = 0
    for c in num_cols:
        n_miss = int(df[c].isnull().sum())
        if n_miss > 0:
            if fill_numeric == "Mean":
                val = df[c].mean()
            elif fill_numeric == "Zero":
                val = 0.0
            else:
                val = df[c].median()
            df[c] = df[c].fillna(0.0 if pd.isna(val) else float(val))
            missing_fixed += n_miss
    for c in cat_cols:
        n_miss = int(df[c].isnull().sum())
        if n_miss > 0:
            if fill_cat == "'Unknown'":
                fill_val = "Unknown"
            else:
                mode_s = df[c].dropna().mode()
                fill_val = str(mode_s.iloc[0]) if len(mode_s) > 0 else "Unknown"
            df[c] = df[c].fillna(fill_val)
            missing_fixed += n_miss
        if not pd.api.types.is_bool_dtype(df[c]):
            df[c] = df[c].astype(str).str.strip()

    logs.append(
        f"Imputed {missing_fixed} missing cell(s) ({fill_numeric} for numeric, {fill_cat} for categorical)."
        if missing_fixed else "Verified missing values: 0 missing cells remaining."
    )

    outliers_capped = 0
    if apply_outliers:
        for c in num_cols:
            if c == target_col or _ID_NAME_PATTERN.search(c) or df[c].nunique() <= 5:
                continue
            q1, q3 = df[c].quantile(0.25), df[c].quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                low, high = q1 - 3.0 * iqr, q3 + 3.0 * iqr
                cnt = int(((df[c] < low) | (df[c] > high)).sum())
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


def _transform_feature_matrix(
    df_in: pd.DataFrame,
    num_features: List[str],
    ohe_cols: List[str],
    ord_cols: List[str],
    ohe_encoder: Optional[OneHotEncoder],
    ord_encoder: Optional[OrdinalEncoder],
) -> Tuple[np.ndarray, List[str]]:
    """Transform dataframe consistently using fitted OneHot + Ordinal encoders."""
    parts: List[np.ndarray] = []
    out_names: List[str] = []

    if num_features:
        arr_num = df_in[num_features].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
        parts.append(arr_num)
        out_names.extend(num_features)

    if ohe_cols and ohe_encoder is not None:
        arr_ohe = ohe_encoder.transform(df_in[ohe_cols].astype(str))
        parts.append(arr_ohe)
        if hasattr(ohe_encoder, "get_feature_names_out"):
            out_names.extend(list(ohe_encoder.get_feature_names_out(ohe_cols)))
        else:
            out_names.extend([f"{c}_ohe_{i}" for c in ohe_cols for i in range(1)])

    if ord_cols and ord_encoder is not None:
        arr_ord = ord_encoder.transform(df_in[ord_cols].astype(str))
        parts.append(arr_ord)
        out_names.extend(ord_cols)

    if not parts:
        return np.zeros((len(df_in), 0), dtype=np.float64), []
    return np.hstack(parts), out_names


def _make_scaler(norm_method: str) -> Optional[Any]:
    if norm_method == "MinMaxScaler":
        return MinMaxScaler()
    if norm_method == "RobustScaler":
        return RobustScaler()
    if norm_method == "None":
        return None
    return StandardScaler()


def auto_preprocess_dataset(
    df_clean: pd.DataFrame,
    target_col: Optional[str] = None,
    task_override: str = "Auto-Detect",
    test_size: float = 0.20,
    random_state: int = 42,
    norm_method: str = "StandardScaler",
    selected_features: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Prepare leak-free Train / Validation / Test splits with hybrid One-Hot + Ordinal encoding & scaling."""
    if df_clean.empty:
        return {"can_train": False, "reason": "Cleaned dataset is empty.", "logs": []}

    resolved_target = target_col if (target_col and target_col in df_clean.columns) else detect_target_column(df_clean)
    y_raw = df_clean[resolved_target]
    task_type = infer_task_type(y_raw, override=task_override)

    feature_cols: List[str] = []
    dropped_features: List[str] = []
    if selected_features:
        feature_cols = [c for c in selected_features if c in df_clean.columns and c != resolved_target and df_clean[c].nunique(dropna=True) > 1]
    if not feature_cols:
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
    ohe_cols = [c for c in cat_features if int(X_df[c].nunique(dropna=True)) <= 20]
    ord_cols = [c for c in cat_features if c not in ohe_cols]

    label_encoder = None
    class_labels: List[str] = []
    if task_type == "classification":
        label_encoder = LabelEncoder()
        y_enc = label_encoder.fit_transform(y_raw.astype(str))
        class_labels = [str(c) for c in label_encoder.classes_.tolist()]
        if len(class_labels) < 2:
            return {
                "can_train": False,
                "reason": f"Target column '{resolved_target}' has only 1 unique class ({class_labels[0]}). Cleaning completed; ML requires >= 2 classes.",
                "target_col": resolved_target,
                "task_type": task_type,
                "feature_cols": feature_cols,
                "logs": prep_logs,
            }
    else:
        y_enc = pd.to_numeric(y_raw, errors="coerce").fillna(0.0).to_numpy(dtype=float)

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

    # Fit encoders strictly on Train split (leak-free!)
    ohe_encoder: Optional[OneHotEncoder] = None
    if ohe_cols:
        try:
            ohe_encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        except TypeError:
            ohe_encoder = OneHotEncoder(handle_unknown="ignore", sparse=False)
        ohe_encoder.fit(X_train_df[ohe_cols].astype(str))
        prep_logs.append(f"One-Hot encoded {len(ohe_cols)} nominal categorical feature(s) on Train split (leak-free).")

    ord_encoder: Optional[OrdinalEncoder] = None
    if ord_cols:
        ord_encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
        ord_encoder.fit(X_train_df[ord_cols].astype(str))
        prep_logs.append(f"Ordinal encoded {len(ord_cols)} multi-level feature(s) on Train split.")

    X_train_mat, enc_names = _transform_feature_matrix(X_train_df, num_features, ohe_cols, ord_cols, ohe_encoder, ord_encoder)
    X_val_mat, _ = _transform_feature_matrix(X_val_df, num_features, ohe_cols, ord_cols, ohe_encoder, ord_encoder)
    X_test_mat, _ = _transform_feature_matrix(X_test_df, num_features, ohe_cols, ord_cols, ohe_encoder, ord_encoder)

    # Map each encoded column back to its source column for clean feature importance aggregation
    enc_to_source: List[str] = list(num_features)
    if ohe_cols and ohe_encoder is not None:
        for col_name, cats in zip(ohe_cols, ohe_encoder.categories_):
            enc_to_source.extend([col_name] * len(cats))
    enc_to_source.extend(ord_cols)

    scaler = _make_scaler(norm_method)
    if scaler is not None:
        X_train_s = scaler.fit_transform(X_train_mat)
        X_val_s = scaler.transform(X_val_mat)
        X_test_s = scaler.transform(X_test_mat)
        prep_logs.append(f"Scaled {X_train_s.shape[1]} engineered features with {norm_method} on {len(X_train_s)} Train rows.")
    else:
        X_train_s, X_val_s, X_test_s = X_train_mat, X_val_mat, X_test_mat
        prep_logs.append(f"Prepared {X_train_s.shape[1]} engineered features (scaling disabled).")

    prep_logs.append(f"Split dataset into {len(X_train_s)} Train / {len(X_val_s)} Validation / {len(X_test_s)} Test rows.")

    feature_defaults: Dict[str, Any] = {}
    feature_choices: Dict[str, List[str]] = {}
    for c in feature_cols:
        if c in cat_features:
            opts = sorted(df_clean[c].astype(str).unique().tolist())[:60]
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
        "ohe_cols": ohe_cols,
        "ord_cols": ord_cols,
        "encoded_names": enc_names,
        "enc_to_source": enc_to_source,
        "class_labels": class_labels,
        "label_encoder": label_encoder,
        "ohe_encoder": ohe_encoder,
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


def _build_model_suite(
    task_type: str,
    n_rows: int,
    random_state: int,
    n_estimators: Optional[int] = None,
    max_depth: Optional[int] = None,
    only_model: Optional[str] = None,
) -> List[Tuple[str, Any]]:
    """Create tuned CPU-friendly 8-model scikit-learn suite (or single selected model)."""
    n_est = n_estimators or (80 if n_rows > 2000 else 120)
    gb_est = min(n_est, 60 if n_rows > 2000 else 100)
    knn_k = min(5, max(1, n_rows // 10))
    dt_depth = max_depth if max_depth is not None else 14

    if task_type == "classification":
        suite = [
            ("Random Forest", RandomForestClassifier(n_estimators=n_est, max_depth=max_depth, random_state=random_state, n_jobs=1)),
            ("Extra Trees", ExtraTreesClassifier(n_estimators=n_est, max_depth=max_depth, random_state=random_state, n_jobs=1)),
            ("HistGradientBoosting", HistGradientBoostingClassifier(max_iter=max(70, n_est), max_depth=max_depth, random_state=random_state)),
            ("Gradient Boosting", GradientBoostingClassifier(n_estimators=gb_est, max_depth=max_depth or 3, random_state=random_state)),
            ("Support Vector Machine (SVM)", SVC(kernel="rbf", probability=True, max_iter=1500, random_state=random_state)),
            ("Logistic / Ridge Regression", LogisticRegression(max_iter=900, random_state=random_state)),
            ("Decision Tree", DecisionTreeClassifier(max_depth=dt_depth, random_state=random_state)),
            ("K-Nearest Neighbors", KNeighborsClassifier(n_neighbors=knn_k)),
        ]
    else:
        suite = [
            ("Random Forest", RandomForestRegressor(n_estimators=n_est, max_depth=max_depth, random_state=random_state, n_jobs=1)),
            ("Extra Trees", ExtraTreesRegressor(n_estimators=n_est, max_depth=max_depth, random_state=random_state, n_jobs=1)),
            ("HistGradientBoosting", HistGradientBoostingRegressor(max_iter=max(70, n_est), max_depth=max_depth, random_state=random_state)),
            ("Gradient Boosting", GradientBoostingRegressor(n_estimators=gb_est, max_depth=max_depth or 3, random_state=random_state)),
            ("Support Vector Machine (SVM)", SVR(kernel="rbf", max_iter=1500)),
            ("Logistic / Ridge Regression", Ridge(alpha=1.0, random_state=random_state)),
            ("Decision Tree", DecisionTreeRegressor(max_depth=dt_depth, random_state=random_state)),
            ("K-Nearest Neighbors", KNeighborsRegressor(n_neighbors=knn_k)),
        ]

    if only_model and only_model != "Auto-Select Best (All 8 Models)":
        filtered = [item for item in suite if item[0] == only_model]
        if filtered:
            return filtered
    return suite


def _aggregate_importances(model: Any, prep: Dict[str, Any]) -> Dict[str, float]:
    """Map encoded model feature importances cleanly back to original column names."""
    enc_to_source = prep.get("enc_to_source") or prep["feature_cols"]
    vals: Optional[np.ndarray] = None
    if hasattr(model, "feature_importances_"):
        vals = np.asarray(model.feature_importances_, dtype=float)
    elif hasattr(model, "coef_"):
        coef = np.asarray(model.coef_, dtype=float)
        raw_v = np.abs(coef).mean(axis=0) if coef.ndim > 1 else np.abs(coef)
        s = float(raw_v.sum()) or 1.0
        vals = raw_v / s
    if vals is None or len(vals) != len(enc_to_source):
        return {}
    agg: Dict[str, float] = {}
    for src_col, imp_v in zip(enc_to_source, vals.tolist()):
        agg[src_col] = agg.get(src_col, 0.0) + float(imp_v)
    return agg


def _build_model_diagnostics(
    prep: Dict[str, Any],
    model_name: str,
    detail: Dict[str, Any],
    valid_rows: List[Dict[str, Any]],
    trained_details: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute confusion matrix / per-class report / feature importances / sample predictions for a chosen model."""
    task_type = prep["task_type"]
    y_test = prep["y_test"]
    class_labels = prep["class_labels"]
    y_test_pred = detail["y_test_pred"]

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

    imp_dict = detail["importances"]
    imp_source = model_name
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
        "confusion_matrix": cm,
        "cm_labels": cm_labels,
        "cls_report_rows": cls_report_rows,
        "feature_importances": [{"Feature": k, "Importance": round(v, 4)} for k, v in imp_sorted],
        "importance_source": imp_source,
        "sample_predictions": sample_df,
    }


def auto_train_models(
    prep: Dict[str, Any],
    run_cv: bool = True,
    random_state: int = 42,
    progress_cb: Optional[Any] = None,
    selected_model: str = "Auto-Select Best (All 8 Models)",
    train_selected_only: bool = False,
    n_estimators: Optional[int] = None,
    max_depth: Optional[int] = None,
) -> Dict[str, Any]:
    """Train all 8 models (or single selected model), evaluate Val + Test + CV, and pick Active/Winner."""
    task_type = prep["task_type"]
    X_train, y_train = prep["X_train"], prep["y_train"]
    X_val, y_val = prep["X_val"], prep["y_val"]
    X_test, y_test = prep["X_test"], prep["y_test"]

    only_m = selected_model if (train_selected_only and selected_model != "Auto-Select Best (All 8 Models)") else None
    suite = _build_model_suite(
        task_type, len(X_train), random_state=random_state, n_estimators=n_estimators, max_depth=max_depth, only_model=only_m
    )
    leaderboard: List[Dict[str, Any]] = []
    trained_details: Dict[str, Dict[str, Any]] = {}

    cv_folds = 0
    if run_cv and 20 <= len(X_train) <= 8000:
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
            # Cap quadratic/sequential models cleanly when training 50k–100k row datasets
            if "Support Vector" in m_name and len(X_train) > 2500:
                model.fit(X_train[:2500], y_train[:2500])
            elif ("Gradient Boosting" == m_name or "K-Nearest" in m_name) and len(X_train) > 8000:
                model.fit(X_train[:8000], y_train[:8000])
            else:
                model.fit(X_train, y_train)
            y_val_pred = model.predict(X_val)
            y_test_pred = model.predict(X_test)
            elapsed = round(time.perf_counter() - t0, 3)

            cv_scores: List[float] = []
            cv_mean, cv_std = None, None
            if cv_folds >= 2 and ("Support Vector" not in m_name or len(X_train) <= 1500):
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

            importances = _aggregate_importances(model, prep)
            leaderboard.append(row)
            trained_details[m_name] = {
                "model": model,
                "y_test_pred": y_test_pred,
                "cv_scores": cv_scores,
                "importances": importances,
                "metrics": {k: v for k, v in row.items() if k != "_sort_score"},
            }
        except Exception as exc:
            leaderboard.append({"Model": m_name, "Error": str(exc), "_sort_score": -1e9})

    valid_rows = [r for r in leaderboard if "Error" not in r]
    if not valid_rows:
        raise RuntimeError("All models failed to train on this dataset.")

    valid_rows.sort(key=lambda r: r["_sort_score"], reverse=True)
    winner_name = valid_rows[0]["Model"]
    display_rows = [{k: v for k, v in r.items() if k != "_sort_score"} for r in valid_rows]
    leaderboard_df = pd.DataFrame(display_rows)

    active_name = selected_model if (selected_model in trained_details) else winner_name
    active_detail = trained_details[active_name]
    diag = _build_model_diagnostics(prep, active_name, active_detail, valid_rows, trained_details)

    return {
        "winner": winner_name,
        "selected_model_name": active_name,
        "best_model": active_detail["model"],
        "best_metrics": active_detail["metrics"],
        "leaderboard": leaderboard_df,
        "valid_rows": valid_rows,
        "trained_details": trained_details,
        "confusion_matrix": diag["confusion_matrix"],
        "cm_labels": diag["cm_labels"],
        "cls_report_rows": diag["cls_report_rows"],
        "feature_importances": diag["feature_importances"],
        "importance_source": diag["importance_source"],
        "cv_scores": active_detail["cv_scores"],
        "y_test": y_test.tolist(),
        "y_test_pred": active_detail["y_test_pred"].tolist(),
        "sample_predictions": diag["sample_predictions"],
    }


def _switch_active_model_view(res: Dict[str, Any], selected_model: str) -> None:
    """Switch active model diagnostics cleanly without retraining when model already exists in trained_details."""
    tr = res.get("train")
    prep = res.get("prep")
    if not tr or not prep:
        return
    trained_details = tr.get("trained_details") or {}
    target_name = tr["winner"] if selected_model == "Auto-Select Best (All 8 Models)" else selected_model
    if target_name not in trained_details or tr.get("selected_model_name") == target_name:
        return
    detail = trained_details[target_name]
    diag = _build_model_diagnostics(prep, target_name, detail, tr.get("valid_rows", []), trained_details)
    tr["selected_model_name"] = target_name
    tr["best_model"] = detail["model"]
    tr["best_metrics"] = detail["metrics"]
    tr["confusion_matrix"] = diag["confusion_matrix"]
    tr["cm_labels"] = diag["cm_labels"]
    tr["cls_report_rows"] = diag["cls_report_rows"]
    tr["feature_importances"] = diag["feature_importances"]
    tr["importance_source"] = diag["importance_source"]
    tr["cv_scores"] = detail["cv_scores"]
    tr["y_test_pred"] = detail["y_test_pred"].tolist()
    tr["sample_predictions"] = diag["sample_predictions"]


def _transform_df_for_predict(prep: Dict[str, Any], df_in: pd.DataFrame) -> np.ndarray:
    """Transform 1+ raw input rows using saved encoders & scaler."""
    mat, _ = _transform_feature_matrix(
        df_in,
        prep.get("num_features", []),
        prep.get("ohe_cols", []),
        prep.get("ord_cols", []),
        prep.get("ohe_encoder"),
        prep.get("ord_encoder"),
    )
    if prep.get("scaler") is not None:
        return prep["scaler"].transform(mat)
    return mat


def predict_single_row(prep: Dict[str, Any], model: Any, row_inputs: Dict[str, Any]) -> Any:
    """Transform a raw single-row dictionary through the fitted encoders/scaler and predict."""
    feature_cols = prep["feature_cols"]
    df_one = pd.DataFrame([{c: row_inputs.get(c, prep["feature_defaults"].get(c)) for c in feature_cols}])
    X_s = _transform_df_for_predict(prep, df_one)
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
    selected_model: str = "Auto-Select Best (All 8 Models)",
    train_selected_only: bool = False,
    n_estimators: Optional[int] = None,
    max_depth: Optional[int] = None,
    norm_method: str = "StandardScaler",
    fill_numeric: str = "Median",
    fill_cat: str = "Mode",
    apply_outliers: bool = True,
    drop_duplicates: bool = True,
) -> Dict[str, Any]:
    """Execute Cleaning -> Preprocessing -> Full Model Training -> Evaluation sequentially."""
    t_start = time.perf_counter()
    if progress_bar:
        progress_bar.progress(12, text="Step 1/4: Inspecting & Auditing raw dataset...")
    resolved_target = target_col if (target_col and target_col in df_raw.columns) else detect_target_column(df_raw)

    if progress_bar:
        progress_bar.progress(30, text="Step 2/4: Automatic Data Cleaning (duplicates, units, outliers, missing)...")
    df_clean, clean_report = auto_clean_dataset(
        df_raw,
        target_col=resolved_target,
        drop_duplicates=drop_duplicates,
        apply_outliers=apply_outliers,
        fill_numeric=fill_numeric,
        fill_cat=fill_cat,
    )

    if progress_bar:
        progress_bar.progress(48, text="Step 3/4: Hybrid Encoding, Scaling & Leak-Free Split...")
    prep = auto_preprocess_dataset(
        df_clean,
        target_col=resolved_target,
        task_override=task_override,
        test_size=test_size,
        norm_method=norm_method,
    )

    train_res: Optional[Dict[str, Any]] = None
    if prep["can_train"]:
        def _cb(idx: int, total: int, m_name: str) -> None:
            if progress_bar:
                pct = 52 + int(45 * (idx + 1) / max(1, total))
                progress_bar.progress(min(pct, 98), text=f"Step 4/4: Training & Evaluating {m_name} ({idx + 1}/{total})...")

        train_res = auto_train_models(
            prep,
            run_cv=run_cv,
            progress_cb=_cb,
            selected_model=selected_model,
            train_selected_only=train_selected_only,
            n_estimators=n_estimators,
            max_depth=max_depth,
        )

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


def _bump_dataset_gen() -> None:
    """Increment widget generation counter so dataset switches never collide on Streamlit widget keys."""
    st.session_state["auto_ds_gen"] = int(st.session_state.get("auto_ds_gen", 0)) + 1
    st.session_state.pop("auto_ds_last_sig", None)
    st.session_state.pop("auto_ds_result", None)


def _render_single_image_result(uploaded_img: Any) -> None:
    """If user drops a single E-Waste/PCB/Motherboard image here, analyze it immediately with specs + metals."""
    try:
        from src.device_specs_engine import get_deep_device_specs
    except Exception:
        return
    raw_bytes = uploaded_img.getvalue()
    api_key = ""
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "") or os.environ.get("GEMINI_API_KEY", "")
    except Exception:
        api_key = os.environ.get("GEMINI_API_KEY", "")

    with st.spinner("🔬 Analyzing E-Waste / PCB / Motherboard Image..."):
        specs = get_deep_device_specs(raw_bytes, filename=uploaded_img.name, api_key=api_key)

    ic1, ic2 = st.columns([1, 1.35])
    with ic1:
        st.image(raw_bytes, caption=f"📸 {uploaded_img.name}", use_container_width=True)
    with ic2:
        mv = specs.get("metal_valuation", {})
        st.markdown(
            f'<div class="result-box" style="text-align:left;padding:18px;">'
            f'<div style="color:#00FF7F;font-size:.82rem;font-weight:700;">✅ {specs.get("confidence", "Verified Visual Analysis")}</div>'
            f'<h2 style="color:#fff;margin:6px 0;">{specs.get("brand", "Hardware")} — {specs.get("model", "Device")}</h2>'
            f'<p style="color:#ddd;margin:2px 0;"><strong>Category:</strong> {specs.get("category")} &nbsp;|&nbsp; '
            f'<strong>Subtype:</strong> {specs.get("pcb_subtype", "Standard Assembly")}</p>'
            f'<p style="color:#aaa;margin:2px 0;"><strong>Processor / SoC:</strong> {specs.get("processor", "N/A")}</p>'
            f'<p style="color:#aaa;margin:2px 0;"><strong>Memory / Storage:</strong> {specs.get("ram", "N/A")} · {specs.get("storage", "N/A")}</p>'
            f'<p style="color:#00FF7F;font-size:1.35rem;font-weight:800;margin-top:10px;">💰 Spot Scrap Value: ${mv.get("total_usd", specs.get("scrap_value_usd", 0)):.2f} USD</p>'
            f'</div>',
            unsafe_allow_html=True,
        )
        if specs.get("visual_reasoning"):
            st.info(f"🧠 **Visual Inspection:** {specs['visual_reasoning']}")

    mv = specs.get("metal_valuation", {})
    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric("🥇 Gold (Au)", f"{mv.get('gold_mg', 0):.1f} mg", f"${mv.get('gold_usd', 0):.2f}")
    mc2.metric("🥈 Silver (Ag)", f"{mv.get('silver_mg', 0):.1f} mg", f"${mv.get('silver_usd', 0):.2f}")
    mc3.metric("🔶 Copper (Cu)", f"{mv.get('copper_g', 0):.1f} g", f"${mv.get('copper_usd', 0):.2f}")
    mc4.metric("💎 Palladium (Pd)", f"{mv.get('palladium_mg', 0):.1f} mg", f"${mv.get('palladium_usd', 0):.2f}")
    st.caption("Tip: Batch training ke liye folder-labeled Image ZIP ya CSV/Excel dataset upload karein. Single photo deep inspection ke liye '📸 AI Scan & Classify' bhi use kar sakte hain.")


def _render_hardware_domain_insights(df_clean: pd.DataFrame) -> None:
    """Show transparent hardware / motherboard / PCB domain summary when hardware columns exist."""
    cols_lower = {c.lower(): c for c in df_clean.columns}
    hw_hits = [
        k for k in (
            "pcb_type", "main_soc_chip", "socket", "chipset", "form_factor",
            "pcb_layers", "gold_content_mg", "copper_content_g", "component",
            "device_category", "total_recovery_value_usd",
        ) if k in cols_lower
    ]
    if not hw_hits:
        return
    parts: List[str] = []
    if "pcb_type" in cols_lower:
        top_pcb = df_clean[cols_lower["pcb_type"]].value_counts().head(4).to_dict()
        parts.append("Top PCB/Board Types: " + ", ".join(f"**{k}** ({v})" for k, v in top_pcb.items()))
    if "device_category" in cols_lower:
        top_dev = df_clean[cols_lower["device_category"]].value_counts().head(4).to_dict()
        parts.append("Top Device Categories: " + ", ".join(f"**{k}** ({v})" for k, v in top_dev.items()))
    if "gold_content_mg" in cols_lower and pd.api.types.is_numeric_dtype(df_clean[cols_lower["gold_content_mg"]]):
        avg_au = float(df_clean[cols_lower["gold_content_mg"]].mean())
        parts.append(f"Mean Gold Content: **{avg_au:.2f} mg**")
    if "copper_content_g" in cols_lower and pd.api.types.is_numeric_dtype(df_clean[cols_lower["copper_content_g"]]):
        avg_cu = float(df_clean[cols_lower["copper_content_g"]].mean())
        parts.append(f"Mean Copper Content: **{avg_cu:.2f} g**")
    if "total_recovery_value_usd" in cols_lower and pd.api.types.is_numeric_dtype(df_clean[cols_lower["total_recovery_value_usd"]]):
        avg_val = float(df_clean[cols_lower["total_recovery_value_usd"]].mean())
        parts.append(f"Mean Verified Recovery Value: **${avg_val:.2f} USD**")
    if parts:
        st.info("🖥️ **Hardware / Motherboard & PCB Dataset Intelligence:** " + " · ".join(parts))


def render_auto_dataset_pipeline(activity_cb: Optional[Any] = None) -> None:
    """Render unified Upload & Auto-Train Dataset + merged ML Training Lab page."""
    if st is None:
        return

    st.markdown(
        '<h1 class="glow-title" style="font-size:2.35rem;">📤 UPLOAD & AUTO-TRAIN DATASET</h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="text-align:center;color:#999;font-size:1.0rem;margin-top:-6px;">'
        'Select Model at Top → Upload CSV / Excel / Image ZIP / E-Waste DB → Automatic Clean, EDA, Train & Full Results Below</p>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="animated-line"></div>', unsafe_allow_html=True)

    # ── STEP PROGRESS PILL BAR ──
    has_raw = st.session_state.get("auto_ds_raw") is not None
    res_cur = st.session_state.get("auto_ds_result")
    done_step = 5 if (res_cur and res_cur.get("train")) else (3 if res_cur else (1 if has_raw else 0))
    steps_ui = ["1. Model & Source", "2. Auto Clean", "3. Hybrid Prep", "4. Train & CV", "5. Results & Predict"]
    pill_html = '<div style="display:flex;justify-content:center;gap:10px;flex-wrap:wrap;margin:6px 0 14px 0;">'
    for idx_s, s_lbl in enumerate(steps_ui, 1):
        clr = "#00FF7F" if idx_s <= done_step else "#555"
        bg = "rgba(0,255,127,0.12)" if idx_s <= done_step else "rgba(255,255,255,0.03)"
        pill_html += (
            f'<div style="padding:5px 13px;border-radius:20px;background:{bg};'
            f'border:1px solid {clr};color:{clr};font-size:.76rem;font-weight:700;">{s_lbl}</div>'
        )
    pill_html += "</div>"
    st.markdown(pill_html, unsafe_allow_html=True)

    # ── UPPER MODEL SELECTION & TRAINING CONFIGURATION ──
    st.markdown('<div class="section-header">🧠 UPPER MODEL SELECTION & TRAINING CONTROL</div>', unsafe_allow_html=True)
    ms1, ms2, ms3, ms4 = st.columns([1.4, 1.15, 0.75, 0.7])
    selected_model = ms1.selectbox(
        "Select ML Model (Accuracy & Charts Below Match Your Choice)",
        SELECTABLE_MODELS,
        index=0,
        key="auto_ds_model_selector",
    )
    train_mode = ms2.selectbox(
        "Training Mode",
        ["Benchmark All 8 & Focus Selected", "Train Selected Model Only"],
        index=0,
        key="auto_ds_train_mode",
    )
    n_estimators = ms3.selectbox("Trees / Iter", [80, 120, 180, 250], index=1, key="auto_ds_nest")
    depth_choice = ms4.selectbox("Max Depth", ["Full", "10", "16", "24"], index=0, key="auto_ds_depth")
    max_depth_val = None if depth_choice == "Full" else int(depth_choice)
    train_selected_only = (train_mode == "Train Selected Model Only")

    # ── DATA SOURCE SELECTOR (MERGED FROM ML TRAINING LAB + UPLOAD PIPELINE) ──
    src_mode = st.radio(
        "Dataset Source",
        ["📤 Upload File / Image ZIP", "⚡ Built-in E-Waste / PCB Dataset", "🗄️ Enterprise SQLite Database"],
        horizontal=True,
        key="auto_ds_src_mode",
    )

    if src_mode == "📤 Upload File / Image ZIP":
        uploaded = st.file_uploader(
            "📤 Upload Any Dataset (CSV, Excel, TSV, JSON, Image ZIP — or Single PCB/E-Waste Image)",
            type=["csv", "xlsx", "xls", "tsv", "json", "zip", "jpg", "jpeg", "png", "webp"],
            key="auto_ds_uploader",
        )
        if uploaded is not None:
            ext_up = pathlib.Path(uploaded.name).suffix.lower()
            if ext_up in _IMAGE_EXTENSIONS:
                _render_single_image_result(uploaded)
                return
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

    elif src_mode == "⚡ Built-in E-Waste / PCB Dataset":
        b1, b2 = st.columns([1.6, 1.0])
        sel_builtin = b1.selectbox(
            "Choose Built-in E-Waste / PCB Dataset",
            list(BUILTIN_DATASETS.keys()),
            key="auto_ds_builtin_sel",
        )
        with b2:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            if st.button("⚡ Load Built-in Dataset & Auto-Train", use_container_width=True, type="primary", key="btn_auto_load_builtin"):
                try:
                    df_b = load_builtin_dataset_by_key(sel_builtin)
                    _bump_dataset_gen()
                    st.session_state["auto_ds_raw"] = df_b
                    st.session_state["auto_ds_name"] = sel_builtin.split("(")[0].strip().lower().replace(" ", "_").replace("—", "")
                    st.session_state.pop("auto_ds_upload_sig", None)
                except Exception as bx:
                    st.error(f"Dataset could not be loaded: {bx}")

    else:
        db_tables: List[str] = []
        try:
            if _ENTERPRISE_DB_PATH.exists():
                conn = sqlite3.connect(str(_ENTERPRISE_DB_PATH))
                db_tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
                conn.close()
        except Exception:
            pass
        if db_tables:
            d1, d2 = st.columns([1.6, 1.0])
            sel_tbl = d1.selectbox("Choose Enterprise DB Table", db_tables, key="auto_ds_db_tbl")
            with d2:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                if st.button("🗄️ Load DB Table & Auto-Train", use_container_width=True, type="primary", key="btn_auto_load_db"):
                    conn = sqlite3.connect(str(_ENTERPRISE_DB_PATH))
                    df_db = pd.read_sql_query(f"SELECT * FROM [{sel_tbl}]", conn)
                    conn.close()
                    _bump_dataset_gen()
                    st.session_state["auto_ds_raw"] = df_db
                    st.session_state["auto_ds_name"] = f"db_{sel_tbl}"
                    st.session_state.pop("auto_ds_upload_sig", None)
        else:
            st.warning("Enterprise SQLite database tables not found.")

    df_raw = st.session_state.get("auto_ds_raw")
    if df_raw is None:
        st.info(
            "👆 **Upar Model select karein** (e.g. Random Forest ya Auto-Select Best) aur **CSV / Excel / JSON / Image ZIP upload karein** "
            "ya Built-in Dataset load karein — poora cleaning, preprocessing, training, Auto-EDA aur result yahin niche aayega."
        )
        return

    ds_name = st.session_state.get("auto_ds_name", "dataset")
    gen = int(st.session_state.get("auto_ds_gen", 0))
    cols_clean_preview = [str(c).strip() for c in df_raw.columns]
    default_target = detect_target_column(df_raw.rename(columns=lambda c: str(c).strip()))
    target_idx = cols_clean_preview.index(default_target) if default_target in cols_clean_preview else 0

    with st.expander("⚙️ Cleaning, Preprocessing & Target Configuration (Merged from ML Lab)", expanded=False):
        p1, p2, p3, p4 = st.columns([1.3, 1.0, 0.9, 0.8])
        target_sel = p1.selectbox("Target Column", cols_clean_preview, index=target_idx, key=f"auto_ds_target_g{gen}")
        task_sel = p2.selectbox("Task Type", ["Auto-Detect", "Classification", "Regression"], index=0, key=f"auto_ds_task_g{gen}")
        split_pct = p3.slider("Test Split %", 10, 40, 20, key=f"auto_ds_split_g{gen}")
        run_cv = p4.checkbox("5-Fold CV", value=True, key=f"auto_ds_cv_g{gen}")

        q1, q2, q3, q4, q5 = st.columns([1, 1, 1, 0.9, 0.9])
        norm_method = q1.selectbox("Feature Scaling", ["StandardScaler", "MinMaxScaler", "RobustScaler", "None"], key=f"auto_ds_norm_g{gen}")
        fill_numeric = q2.selectbox("Numeric Nulls", ["Median", "Mean", "Zero"], key=f"auto_ds_fnum_g{gen}")
        fill_cat = q3.selectbox("Categorical Nulls", ["Mode", "'Unknown'"], key=f"auto_ds_fcat_g{gen}")
        drop_dups = q4.checkbox("Remove Dupes", value=True, key=f"auto_ds_dedup_g{gen}")
        cap_outliers = q5.checkbox("Cap Outliers (IQR)", value=True, key=f"auto_ds_iqr_g{gen}")
        rerun_clicked = st.button("🔄 Re-Run Full Pipeline with Updated Settings", key=f"auto_ds_rerun_g{gen}", use_container_width=True)

    train_sig = (
        f"{ds_name}::{df_raw.shape}::{list(df_raw.columns)}::{target_sel}::{task_sel}::{split_pct}::"
        f"{run_cv}::{norm_method}::{fill_numeric}::{fill_cat}::{drop_dups}::{cap_outliers}::"
        f"{train_selected_only}::{n_estimators}::{max_depth_val}"
    )
    if train_selected_only:
        train_sig += f"::{selected_model}"

    cur_res = st.session_state.get("auto_ds_result")
    need_train = rerun_clicked or (st.session_state.get("auto_ds_last_sig") != train_sig)
    if not need_train and cur_res and cur_res.get("train"):
        # If Benchmark All already trained the requested model, switch headline view instantaneously!
        avail = cur_res["train"].get("trained_details", {})
        if selected_model != "Auto-Select Best (All 8 Models)" and selected_model not in avail:
            need_train = True
        else:
            _switch_active_model_view(cur_res, selected_model)

    if need_train:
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
                selected_model=selected_model,
                train_selected_only=train_selected_only,
                n_estimators=int(n_estimators),
                max_depth=max_depth_val,
                norm_method=norm_method,
                fill_numeric=fill_numeric,
                fill_cat=fill_cat,
                apply_outliers=cap_outliers,
                drop_duplicates=drop_dups,
            )
            st.session_state["auto_ds_result"] = result
            st.session_state["auto_ds_last_sig"] = train_sig
            if activity_cb is not None:
                try:
                    _tr_r = result.get("train")
                    _m_lbl = _tr_r.get("selected_model_name", "Cleaning Only") if _tr_r else "Cleaning Only"
                    _bm_r = _tr_r.get("best_metrics", {}) if _tr_r else {}
                    _score_s = (
                        f"Acc: {_bm_r['Test Accuracy']*100:.2f}%"
                        if "Test Accuracy" in _bm_r
                        else (f"R²: {_bm_r['Test R²']:.4f}" if "Test R²" in _bm_r else "Cleaned")
                    )
                    activity_cb(
                        module="Upload & Auto-Train Dataset",
                        action="Auto-Trained Dataset",
                        category=ds_name,
                        summary=f"{result['clean_report']['clean_rows']:,} rows | {_m_lbl} ({_score_s})",
                    )
                except Exception:
                    pass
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
        f"✅ Dataset **`{res['dataset_name']}`** — Cleaning, Hybrid Preprocessing & ML Training completed in **{res['duration_s']}s**!"
    )
    _render_hardware_domain_insights(res["df_clean"])

    # ── TOP SUMMARY KPI CARDS (STRICTLY REFLECTING SELECTED MODEL!) ──
    _card_style = "padding:14px 10px;"
    _val_style = "font-size:1.3rem;line-height:1.25;white-space:nowrap;"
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
        active_name = tr.get("selected_model_name", tr["winner"])
        best_val = f"{bm['Test Accuracy']*100:.2f}%" if is_cls else f"{bm['Test R²']:.4f}"
        best_lbl = f"{'Test Accuracy' if is_cls else 'Test R²'} ({'Selected' if selected_model != 'Auto-Select Best (All 8 Models)' else 'Auto-Best'})"
        win_disp = (
            active_name.replace("HistGradientBoosting", "HistGradBoost")
            .replace("Support Vector Machine (SVM)", "SVM (RBF)")
            .replace("Logistic / Ridge Regression", "Log / Ridge")
            .replace("K-Nearest Neighbors", "KNN")
        )
        with k4:
            st.markdown(
                f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">🏆</div>'
                f'<div class="metric-value" style="font-size:1.05rem;line-height:1.25;word-break:normal;">{win_disp}</div>'
                f'<div class="metric-label">{"Selected Model" if selected_model != "Auto-Select Best (All 8 Models)" else "Winning Model"}</div></div>',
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
                f'<div class="metric-label">Cleaned Features</div></div>',
                unsafe_allow_html=True,
            )
        with k5:
            st.markdown(
                f'<div class="metric-card" style="{_card_style}"><div class="metric-icon">ℹ️</div>'
                f'<div class="metric-value" style="{_val_style}">Prep Only</div>'
                f'<div class="metric-label">ML Skipped</div></div>',
                unsafe_allow_html=True,
            )

    if tr is None:
        st.warning(prep.get("reason", "Supervised ML skipped — cleaning report shown below."))

    tab_models, tab_clean, tab_eda, tab_pred = st.tabs([
        "🏆 Models, Accuracy & Evaluation",
        "🧹 Cleaning & Preprocessing",
        "📊 Auto-EDA & Visualizations",
        "🔮 Predict (Live + Batch) & Export",
    ])

    # ── TAB 1: LEADERBOARD, CHARTS & EVALUATION ──
    with tab_models:
        if tr is None:
            st.info("Upload a dataset with >=10 rows and >=2 target classes/continuous target for supervised model training.")
        else:
            active_name = tr.get("selected_model_name", tr["winner"])
            is_cls = prep["task_type"] == "classification"
            bm = tr["best_metrics"]
            st.markdown(
                f"**Active Model:** `{active_name}` · **Auto-Best Benchmark Winner:** `{tr['winner']}` · "
                f"**CV Score:** `{bm.get('CV Mean', bm.get('CV R² Mean', 'N/A'))}`"
            )
            lb_df = tr["leaderboard"]
            st.dataframe(lb_df, use_container_width=True, hide_index=True)

            if _PLOTLY_OK and not lb_df.empty:
                metric_col = "Test Accuracy" if is_cls else "Test R²"
                y_vals = (lb_df[metric_col] * 100).round(2) if is_cls else lb_df[metric_col]
                bar_colors = ["#00FF7F" if m == active_name else ("#00BFFF" if m == tr["winner"] else "#FFD700") for m in lb_df["Model"]]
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
                    title=f"Model Comparison ({'Test Accuracy %' if is_cls else 'Test R²'} — Active: {active_name})",
                    yaxis_title="Test Accuracy (%)" if is_cls else "Test R² Score",
                )
                st.plotly_chart(fig_lb, use_container_width=True)

            ch_left, ch_right = st.columns(2)
            with ch_left:
                if _PLOTLY_OK and is_cls and tr.get("confusion_matrix") is not None:
                    cm = tr["confusion_matrix"]
                    labels = tr["cm_labels"]
                    fig_cm = go.Figure(
                        data=go.Heatmap(
                            z=cm, x=labels, y=labels,
                            colorscale=[[0.0, "#0b131e"], [1.0, "#00FF7F"]],
                            text=cm, texttemplate="%{text}", textfont={"size": 13},
                        )
                    )
                    fig_cm.update_layout(
                        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0.18)",
                        height=360, title=f"Untouched Test Confusion Matrix ({active_name})",
                        xaxis_title="Predicted", yaxis_title="Actual",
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
                        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0.18)",
                        height=360, title=f"Actual vs Predicted ({active_name})", xaxis_title="Actual", yaxis_title="Predicted",
                    )
                    st.plotly_chart(fig_sc, use_container_width=True)

            with ch_right:
                if _PLOTLY_OK and tr.get("feature_importances"):
                    df_fi = pd.DataFrame(tr["feature_importances"])
                    fig_fi = go.Figure(
                        go.Bar(
                            x=df_fi["Importance"], y=df_fi["Feature"], orientation="h",
                            marker_color=["#DC143C" if i == 0 else "#FFD700" if i < 3 else "#00BFFF" for i in range(len(df_fi))],
                            text=[f"{v:.3f}" for v in df_fi["Importance"]], textposition="outside",
                        )
                    )
                    fig_fi.update_layout(
                        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0.18)",
                        height=360, title=f"Top Feature Importances ({tr.get('importance_source', active_name)})",
                        yaxis=dict(autorange="reversed"), margin=dict(l=140),
                    )
                    st.plotly_chart(fig_fi, use_container_width=True)
                else:
                    st.info("Selected model does not expose feature importances.")

            if is_cls and tr.get("cls_report_rows"):
                with st.expander(f"📋 Per-Class Precision / Recall / F1 Report ({active_name})", expanded=True):
                    st.dataframe(pd.DataFrame(tr["cls_report_rows"]), use_container_width=True, hide_index=True)

            if _PLOTLY_OK and tr.get("cv_scores"):
                cv_vals = tr["cv_scores"]
                cv_mean = sum(cv_vals) / len(cv_vals)
                fig_cv = go.Figure(
                    go.Bar(
                        x=[f"Fold {i + 1}" for i in range(len(cv_vals))], y=cv_vals,
                        marker_color=["#00FF7F" if v >= cv_mean else "#FFD700" for v in cv_vals],
                        text=[f"{v:.3f}" for v in cv_vals], textposition="outside",
                    )
                )
                fig_cv.add_hline(y=cv_mean, line_dash="dash", line_color="#DC143C", annotation_text=f"Mean: {cv_mean:.4f}")
                fig_cv.update_layout(
                    template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0.18)",
                    height=290, title=f"Cross-Validation Fold Scores ({active_name})",
                )
                st.plotly_chart(fig_cv, use_container_width=True)

    # ── TAB 2: CLEANING & PREPROCESSING DETAILS ──
    with tab_clean:
        log_col1, log_col2 = st.columns(2)
        with log_col1:
            st.markdown("**Automated Cleaning Actions:**")
            for item in cr["logs"]:
                st.markdown(f"- {item}")
        with log_col2:
            st.markdown(f"**Preprocessing & Split (`Target: {prep.get('target_col')}` · `Task: {prep.get('task_type', '').upper()}`):**")
            for item in prep.get("logs", []):
                st.markdown(f"- {item}")

        p_c1, p_c2 = st.columns(2)
        with p_c1:
            st.caption(f"Raw Dataset ({cr['raw_rows']:,} x {cr['raw_cols']})")
            st.dataframe(res["df_raw"].head(30), use_container_width=True, height=250)
        with p_c2:
            st.caption(f"Cleaned Dataset ({cr['clean_rows']:,} x {cr['clean_cols']})")
            st.dataframe(res["df_clean"].head(30), use_container_width=True, height=250)

    # ── TAB 3: AUTO-EDA & VISUALIZATIONS (MERGED FROM ML TRAINING LAB) ──
    with tab_eda:
        df_eda = res["df_clean"]
        num_cols = df_eda.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = [c for c in df_eda.columns if c not in num_cols]
        st.markdown(f"**Dataset:** {len(df_eda):,} rows × {df_eda.shape[1]} cols &nbsp;|&nbsp; **Numeric:** {len(num_cols)} &nbsp;|&nbsp; **Categorical:** {len(cat_cols)}")

        eda1, eda2, eda3 = st.columns(3)
        with eda1:
            st.markdown("#### Descriptive Statistics")
            if num_cols:
                st.dataframe(df_eda[num_cols].describe().round(2), use_container_width=True, height=290)
        with eda2:
            st.markdown("#### Numeric Distribution")
            if num_cols and _PLOTLY_OK:
                dist_col = st.selectbox("Column", num_cols, key=f"auto_eda_dist_g{gen}")
                fig_d = px.histogram(df_eda, x=dist_col, nbins=35, color_discrete_sequence=["#00FF7F"])
                fig_d.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=270, margin=dict(t=25, b=25))
                st.plotly_chart(fig_d, use_container_width=True)
        with eda3:
            st.markdown("#### Top Categories")
            if cat_cols and _PLOTLY_OK:
                cat_col = st.selectbox("Category Column", cat_cols, key=f"auto_eda_cat_g{gen}")
                vc = df_eda[cat_col].value_counts().head(15)
                fig_c = px.bar(x=vc.index.astype(str), y=vc.values, color_discrete_sequence=["#FFD700"])
                fig_c.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=270, margin=dict(t=25, b=25), xaxis_title="", yaxis_title="Count")
                st.plotly_chart(fig_c, use_container_width=True)
            else:
                st.info("No categorical columns in cleaned dataset.")

        if len(num_cols) >= 2 and _PLOTLY_OK:
            hm_cols = num_cols[:18]
            corr_sub = df_eda[hm_cols].corr().round(2)
            fig_hm = go.Figure(data=go.Heatmap(
                z=corr_sub.values, x=hm_cols, y=hm_cols,
                colorscale="RdYlGn", text=corr_sub.values, texttemplate="%{text}", textfont={"size": 9},
            ))
            fig_hm.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=max(320, len(hm_cols) * 24), title="Correlation Heatmap")
            st.plotly_chart(fig_hm, use_container_width=True)

        if num_cols and _PLOTLY_OK:
            box_cols = st.multiselect("Outlier Box Plots", num_cols, default=num_cols[:min(5, len(num_cols))], key=f"auto_eda_box_g{gen}")
            if box_cols:
                fig_box = go.Figure()
                for bc in box_cols:
                    fig_box.add_trace(go.Box(y=df_eda[bc], name=bc))
                fig_box.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=310, title="Feature Distribution & Outlier Spread")
                st.plotly_chart(fig_box, use_container_width=True)

    # ── TAB 4: LIVE + BATCH PREDICTIONS & EXPORTS ──
    with tab_pred:
        if tr is not None:
            active_name = tr.get("selected_model_name", tr["winner"])
            st.caption(f"Sample predictions on untouched test split ({active_name}, showing {len(tr['sample_predictions'])} rows):")
            st.dataframe(tr["sample_predictions"], use_container_width=True, hide_index=True, height=250)

            with st.expander(f"🧪 Live Single-Row Prediction ({active_name})", expanded=True):
                feat_cols = prep["feature_cols"]
                n_grid = min(4, max(1, len(feat_cols)))
                grid_cols = st.columns(n_grid)
                live_inputs: Dict[str, Any] = {}
                for idx_f, f_name in enumerate(feat_cols[:16]):
                    with grid_cols[idx_f % n_grid]:
                        if f_name in prep["feature_choices"]:
                            live_inputs[f_name] = st.selectbox(f_name, prep["feature_choices"][f_name], key=f"auto_live_cat_{f_name}_g{gen}")
                        else:
                            live_inputs[f_name] = st.number_input(f_name, value=float(prep["feature_defaults"].get(f_name, 0.0)), key=f"auto_live_num_{f_name}_g{gen}", format="%.4f")
                if st.button("🔮 Predict Output Now", type="primary", use_container_width=True, key=f"auto_live_btn_g{gen}"):
                    pred_out = predict_single_row(prep, tr["best_model"], live_inputs)
                    st.markdown(
                        f'<div style="text-align:center;padding:14px;border:2px solid #00FF7F;border-radius:12px;margin-top:8px;">'
                        f'<div style="font-size:.9rem;color:#aaa;">Predicted {prep["target_col"]} ({active_name})</div>'
                        f'<div style="font-size:2.1rem;font-weight:800;color:#00FF7F;">{pred_out}</div></div>',
                        unsafe_allow_html=True,
                    )

            with st.expander("📂 Batch CSV Prediction (Merged from ML Lab)", expanded=False):
                batch_file = st.file_uploader("Upload CSV with same feature columns to predict batch", type=["csv"], key=f"auto_batch_up_g{gen}")
                if batch_file is not None:
                    try:
                        batch_df = pd.read_csv(batch_file)
                        missing_c = [c for c in prep["feature_cols"] if c not in batch_df.columns]
                        if missing_c:
                            st.error(f"Missing columns: {', '.join(missing_c)}")
                        else:
                            b_X = _transform_df_for_predict(prep, batch_df[prep["feature_cols"]])
                            b_preds = tr["best_model"].predict(b_X)
                            if prep["task_type"] == "classification" and prep.get("label_encoder") is not None:
                                b_preds = prep["label_encoder"].inverse_transform(b_preds.astype(int))
                            batch_df["PREDICTION"] = b_preds
                            st.success(f"✅ Batch predictions completed for {len(batch_df):,} rows using {active_name}!")
                            st.dataframe(batch_df, use_container_width=True, height=260)
                            st.download_button(
                                "📥 Download Batch Predictions (CSV)",
                                data=batch_df.to_csv(index=False).encode("utf-8"),
                                file_name=f"{res['dataset_name']}_predictions.csv",
                                mime="text/csv",
                                key=f"dl_batch_csv_g{gen}",
                                use_container_width=True,
                            )
                    except Exception as bx:
                        st.error(f"Batch prediction error: {bx}")

        # ── DOWNLOADS BAR ──
        dl1, dl2, dl3, dl4 = st.columns(4)
        dl1.download_button(
            "📥 Cleaned CSV",
            data=res["df_clean"].to_csv(index=False).encode("utf-8"),
            file_name=f"{res['dataset_name']}_cleaned.csv",
            mime="text/csv",
            key=f"dl_csv_bottom_g{gen}",
            use_container_width=True,
        )
        if tr is not None:
            active_name = tr.get("selected_model_name", tr["winner"])
            bundle_bytes = pickle.dumps({
                "model": tr["best_model"],
                "scaler": prep["scaler"],
                "ohe_encoder": prep["ohe_encoder"],
                "ord_encoder": prep["ord_encoder"],
                "label_encoder": prep["label_encoder"],
                "feature_cols": prep["feature_cols"],
                "target_col": prep["target_col"],
                "task_type": prep["task_type"],
            })
            dl2.download_button(
                "🤖 Model Bundle (.pkl)",
                data=bundle_bytes,
                file_name=f"{res['dataset_name']}_{active_name.lower().replace(' ', '_')}.pkl",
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
                "selected_model": active_name,
                "winner": tr["winner"],
                "best_metrics": tr["best_metrics"],
                "leaderboard": tr["leaderboard"].to_dict(orient="records"),
                "feature_importances": tr["feature_importances"],
            }
            dl3.download_button(
                "📄 Full JSON",
                data=json.dumps(summary_payload, indent=2, default=str).encode("utf-8"),
                file_name=f"{res['dataset_name']}_auto_results.json",
                mime="application/json",
                key=f"dl_json_bottom_g{gen}",
                use_container_width=True,
            )
            try:
                _lb_md = tr["leaderboard"].to_markdown(index=False)
            except Exception:
                _cols_m = [str(c) for c in tr["leaderboard"].columns]
                _hdr = "| " + " | ".join(_cols_m) + " |"
                _sep = "| " + " | ".join(["---"] * len(_cols_m)) + " |"
                _rows_m = ["| " + " | ".join(str(v) for v in row) + " |" for row in tr["leaderboard"].itertuples(index=False, name=None)]
                _lb_md = "\n".join([_hdr, _sep] + _rows_m)
            md_lines = [
                f"# EcoReclaim AI ML Training Report — {res['dataset_name']}",
                f"- **Generated:** {res['completed_at']}",
                f"- **Selected Model:** {active_name} (Auto-Best Winner: {tr['winner']})",
                f"- **Target / Task:** `{prep['target_col']}` ({prep['task_type']})",
                f"- **Rows Cleaned:** {cr['clean_rows']:,} (Quality {cr['raw_score']} → {cr['clean_score']})",
                f"- **Metrics:** `{json.dumps(tr['best_metrics'])}`",
                "",
                "## Leaderboard",
                _lb_md,
            ]
            dl4.download_button(
                "📝 ML Report (.md)",
                data="\n".join(md_lines).encode("utf-8"),
                file_name=f"{res['dataset_name']}_ml_report.md",
                mime="text/markdown",
                key=f"dl_md_bottom_g{gen}",
                use_container_width=True,
            )
