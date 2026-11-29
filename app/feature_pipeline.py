"""
Feature Harmonization Pipeline
EcoReclaim AI Enterprise — Task 27

Universal feature processing engine that automatically detects, validates,
harmonizes, and prepares heterogeneous e-waste datasets for AI/ML model training.

Key Capabilities:
1. Automatic column category detection (Image features, Metals, Physical/Chemical,
   Recovery/Economic, Hazard/Environmental, Device Specs, Metadata).
2. Intelligent semantic synonym matching across disparate column naming conventions.
3. Unit normalization (grams <-> kg, mg <-> g, ppm, currencies).
4. Robust data cleaning (stripping dirty units, currency symbols, percentages).
5. Domain-aware missing value imputation and deduplication.
6. Categorical encoding (Label, One-Hot, Ordinal domain hierarchies).
7. Feature scaling (StandardScaler, MinMaxScaler, RobustScaler, None).
8. Comprehensive Data Quality Auditing (Completeness, Uniqueness, Validity, Consistency).
9. Non-destructive processing: Raw datasets are never touched; clean versions are saved
   to data/processed/ with transformation logs and quality reports.
10. Streamlit UI Console for interactive dataset harmonization and ML Lab handoff.
"""

import os
import io
import re
import json
import time
import math
import pickle
import hashlib
import pathlib
import logging
from typing import Dict, List, Tuple, Any, Optional, Union
from datetime import datetime

import numpy as np
import pandas as pd

# Optional Streamlit UI import
try:
    import streamlit as st
except ImportError:
    st = None

# Configure logger
logger = logging.getLogger("FeatureHarmonizer")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [FeatureHarmonizer] %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# Base Paths
_PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
_DATA_DIR = _PROJECT_ROOT / "data"
_PROCESSED_DIR = _DATA_DIR / "processed"
_REPORTS_DIR = _PROJECT_ROOT / "reports" / "data_quality"
_MODELS_DIR = _PROJECT_ROOT / "models"

_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
_REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ══════════════════════════════════════════════════════════════════════════════
# 1. CANONICAL SYNONYM DICTIONARY & UNIT MULTIPLIERS
# ══════════════════════════════════════════════════════════════════════════════

CANONICAL_SYNONYMS: Dict[str, Dict[str, Any]] = {
    # ── WEIGHT / MASS (Canonical: weight_kg) ──
    "weight_kg": {
        "category": "physical_chemical",
        "synonyms": ["weight_kg", "weight_kilograms", "item_weight_kg", "mass_kg", "net_weight_kg"],
        "unit_multipliers": {
            "weight_g": 0.001,
            "weight_grams": 0.001,
            "weight_mg": 0.000001,
            "mass_g": 0.001,
        },
        "default_unit": "kg",
    },
    # ── GOLD CONTENT (Canonical: gold_content_mg) ──
    "gold_content_mg": {
        "category": "material_metals",
        "synonyms": ["gold_content_mg", "gold_mg", "gold_content", "gold_ppm", "gold"],
        "unit_multipliers": {
            "gold_recovered_g": 1000.0,
            "gold_g": 1000.0,
            "gold_kg": 1000000.0,
        },
        "default_unit": "mg",
    },
    # ── SILVER CONTENT (Canonical: silver_content_mg) ──
    "silver_content_mg": {
        "category": "material_metals",
        "synonyms": ["silver_content_mg", "silver_mg", "silver_content", "silver_ppm", "silver"],
        "unit_multipliers": {
            "silver_recovered_g": 1000.0,
            "silver_g": 1000.0,
            "silver_kg": 1000000.0,
        },
        "default_unit": "mg",
    },
    # ── COPPER CONTENT (Canonical: copper_content_g) ──
    "copper_content_g": {
        "category": "material_metals",
        "synonyms": ["copper_content_g", "copper_g", "copper_content", "copper_ppm", "copper"],
        "unit_multipliers": {
            "copper_recovered_kg": 1000.0,
            "copper_kg": 1000.0,
            "copper_mg": 0.001,
        },
        "default_unit": "g",
    },
    # ── PALLADIUM (Canonical: palladium_mg) ──
    "palladium_mg": {
        "category": "material_metals",
        "synonyms": ["palladium_mg", "palladium_content_mg", "palladium_content", "palladium_g", "palladium"],
        "unit_multipliers": {
            "palladium_g": 1000.0,
        },
        "default_unit": "mg",
    },
    # ── PLATINUM (Canonical: platinum_mg) ──
    "platinum_mg": {
        "category": "material_metals",
        "synonyms": ["platinum_mg", "platinum_content_mg", "platinum_content", "platinum_g", "platinum"],
        "unit_multipliers": {
            "platinum_g": 1000.0,
        },
        "default_unit": "mg",
    },
    # ── LITHIUM (Canonical: lithium_g) ──
    "lithium_g": {
        "category": "material_metals",
        "synonyms": ["lithium_g", "lithium_content_g", "lithium_content", "lithium_mg", "lithium"],
        "unit_multipliers": {
            "lithium_mg": 0.001,
        },
        "default_unit": "g",
    },
    # ── COBALT (Canonical: cobalt_g) ──
    "cobalt_g": {
        "category": "material_metals",
        "synonyms": ["cobalt_g", "cobalt_content_g", "cobalt_content", "cobalt_mg", "cobalt"],
        "unit_multipliers": {
            "cobalt_mg": 0.001,
        },
        "default_unit": "g",
    },
    # ── ALUMINUM (Canonical: aluminum_g) ──
    "aluminum_g": {
        "category": "material_metals",
        "synonyms": ["aluminum_g", "aluminum_content_g", "aluminium_g", "aluminum", "aluminium"],
        "unit_multipliers": {
            "aluminum_recovered_kg": 1000.0,
            "aluminium_recovered_kg": 1000.0,
            "aluminum_kg": 1000.0,
        },
        "default_unit": "g",
    },
    # ── STEEL / IRON (Canonical: steel_g) ──
    "steel_g": {
        "category": "material_metals",
        "synonyms": ["steel_g", "steel_content_g", "iron_g", "steel", "iron"],
        "unit_multipliers": {
            "iron_recovered_kg": 1000.0,
            "steel_recovered_kg": 1000.0,
            "steel_kg": 1000.0,
        },
        "default_unit": "g",
    },
    # ── PLASTIC (Canonical: plastic_g) ──
    "plastic_g": {
        "category": "material_metals",
        "synonyms": ["plastic_g", "plastic_content_g", "plastics_g", "plastic"],
        "unit_multipliers": {
            "plastic_recovered_kg": 1000.0,
            "plastic_kg": 1000.0,
        },
        "default_unit": "g",
    },
    # ── GLASS (Canonical: glass_g) ──
    "glass_g": {
        "category": "material_metals",
        "synonyms": ["glass_g", "glass_content_g", "glass"],
        "unit_multipliers": {
            "glass_recovered_kg": 1000.0,
        },
        "default_unit": "g",
    },
    # ── DEVICE CATEGORY (Canonical: device_category) ──
    "device_category": {
        "category": "device_spec",
        "synonyms": ["device_category", "category", "device_type", "item_type", "type", "product_category", "equipment_category", "material"],
        "unit_multipliers": {},
        "default_unit": None,
    },
    # ── BRAND (Canonical: brand) ──
    "brand": {
        "category": "device_spec",
        "synonyms": ["brand", "manufacturer", "make", "oem", "brand_name", "company"],
        "unit_multipliers": {},
        "default_unit": None,
    },
    # ── MODEL (Canonical: model) ──
    "model": {
        "category": "device_spec",
        "synonyms": ["model", "model_name", "device_model", "product_model"],
        "unit_multipliers": {},
        "default_unit": None,
    },
    # ── CONDITION (Canonical: condition) ──
    "condition": {
        "category": "device_spec",
        "synonyms": ["condition", "item_condition", "physical_condition", "device_condition", "functional_status", "status"],
        "unit_multipliers": {},
        "default_unit": None,
    },
    # ── AGE (Canonical: age_years) ──
    "age_years": {
        "category": "device_spec",
        "synonyms": ["age_years", "age", "device_age", "years_old"],
        "unit_multipliers": {},
        "default_unit": "years",
    },
    # ── TOXICITY (Canonical: toxicity_level) ──
    "toxicity_level": {
        "category": "hazard_environmental",
        "synonyms": ["toxicity_level", "toxicity", "hazard_level", "hazard_rating", "hazard_score"],
        "unit_multipliers": {},
        "default_unit": None,
    },
    # ── RECYCLABLE PERCENTAGE (Canonical: recyclable_percentage) ──
    "recyclable_percentage": {
        "category": "recovery_economic",
        "synonyms": ["recyclable_percentage", "recyclability_pct", "recyclability_percentage", "recovery_efficiency_pct", "efficiency_pct", "recovery_rate_pct"],
        "unit_multipliers": {
            "is_recyclable": 100.0,
        },
        "default_unit": "%",
    },
    # ── TOTAL RECOVERY VALUE (USD) (Canonical: total_recovery_value_usd) ──
    "total_recovery_value_usd": {
        "category": "recovery_economic",
        "synonyms": ["total_recovery_value_usd", "recovery_value_usd", "value_usd", "estimated_value_usd", "recovery_usd"],
        "unit_multipliers": {
            "recovery_value_inr": 0.012048,  # 1 / 83.0
        },
        "default_unit": "USD",
    },
    # ── REVENUE (INR) (Canonical: revenue_inr) ──
    "revenue_inr": {
        "category": "recovery_economic",
        "synonyms": ["revenue_inr", "revenue"],
        "unit_multipliers": {},
        "default_unit": "INR",
    },
    # ── PROFIT (INR) (Canonical: profit_inr) ──
    "profit_inr": {
        "category": "recovery_economic",
        "synonyms": ["profit_inr", "profit", "net_profit_inr"],
        "unit_multipliers": {},
        "default_unit": "INR",
    },
    # ── OPERATING COST (INR) (Canonical: operating_cost_inr) ──
    "operating_cost_inr": {
        "category": "recovery_economic",
        "synonyms": ["operating_cost_inr", "operating_cost", "operational_cost_inr", "disposal_cost_inr"],
        "unit_multipliers": {},
        "default_unit": "INR",
    },
    # ── CO2 SAVED (Canonical: co2_saved_kg) ──
    "co2_saved_kg": {
        "category": "hazard_environmental",
        "synonyms": ["co2_saved_kg", "co2_avoided_kg", "carbon_offset_kg", "co2_reduction_kg", "co2_saved"],
        "unit_multipliers": {},
        "default_unit": "kg",
    },
    # ── ENERGY RECOVERED (Canonical: energy_recovered_kwh) ──
    "energy_recovered_kwh": {
        "category": "hazard_environmental",
        "synonyms": ["energy_recovered_kwh", "energy_kwh", "electricity_kwh", "energy_recovered"],
        "unit_multipliers": {},
        "default_unit": "kWh",
    },
    # ── BATTERY CAPACITY (Canonical: battery_capacity_mah) ──
    "battery_capacity_mah": {
        "category": "device_spec",
        "synonyms": ["battery_capacity_mah", "battery_capacity", "battery_mah", "capacity_mah"],
        "unit_multipliers": {},
        "default_unit": "mAh",
    },
    # ── PCB LAYERS (Canonical: pcb_layers) ──
    "pcb_layers": {
        "category": "device_spec",
        "synonyms": ["pcb_layers", "layer_count", "layers"],
        "unit_multipliers": {},
        "default_unit": "layers",
    },
    # ── IDENTIFIER (Canonical: record_id) ──
    "record_id": {
        "category": "metadata",
        "synonyms": ["record_id", "id", "uid", "scan_id", "item_id", "serial_no", "device_id"],
        "unit_multipliers": {},
        "default_unit": None,
    },
}

IMAGE_FEATURE_ATTRIBUTES = [
    "brightness", "contrast", "sharpness", "edge_density", "texture_score",
    "dominant_color", "red_mean", "green_mean", "blue_mean", "aspect_ratio",
    "megapixels", "total_pixels", "color_variance", "is_landscape", "file_size_kb",
    "width", "height"
]

ORDINAL_HIERARCHIES: Dict[str, Dict[str, int]] = {
    "condition": {
        "scrap": 0, "damaged": 1, "faulty": 1, "non-functional": 1,
        "cosmetic damage only": 2, "cosmetic damage": 2, "minor damage": 2, "fair": 2,
        "working": 3, "good": 3, "refurbished": 3, "excellent": 4, "pristine": 4
    },
    "toxicity_level": {
        "safe": 0, "non-toxic": 0, "none": 0,
        "low": 1, "mild": 1,
        "medium": 2, "moderate": 2,
        "high": 3, "severe": 3,
        "critical": 4, "hazardous": 4, "extreme": 4
    },
    "energy_rating": {
        "d": 0, "c": 1, "b": 2, "a": 3, "a+": 4, "a++": 5, "a+++": 6
    },
    "damage_level": {
        "none": 0, "minor": 1, "moderate": 2, "severe": 3, "destroyed": 4
    }
}


# ══════════════════════════════════════════════════════════════════════════════
# 2. DATASET QUALITY AUDITOR
# ══════════════════════════════════════════════════════════════════════════════

class DatasetQualityAuditor:
    """
    Evaluates dataset hygiene, completeness, uniqueness, consistency, and ML readiness.
    Generates a calibrated 0-100 Quality Score and Markdown audit reports.
    """

    @staticmethod
    def audit_dataframe(df: pd.DataFrame, dataset_name: str = "Dataset") -> Dict[str, Any]:
        if df.empty:
            return {
                "dataset_name": dataset_name,
                "rows": 0, "columns": 0, "quality_score": 0.0,
                "status": "EMPTY DATASET", "issues": ["Dataset contains zero records."]
            }

        rows, cols = df.shape
        total_cells = rows * cols
        null_cells = int(df.isnull().sum().sum())
        completeness_pct = round(((total_cells - null_cells) / total_cells) * 100.0, 2) if total_cells > 0 else 0.0

        dupe_rows = int(df.duplicated().sum())
        uniqueness_pct = round(((rows - dupe_rows) / rows) * 100.0, 2) if rows > 0 else 0.0

        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = [c for c in df.columns if c not in num_cols]

        outlier_counts: Dict[str, int] = {}
        for col in num_cols:
            col_series = df[col].dropna()
            if len(col_series) >= 10:
                q25 = float(col_series.quantile(0.25))
                q75 = float(col_series.quantile(0.75))
                iqr = q75 - q25
                if iqr > 0:
                    outliers = int(((col_series < (q25 - 2.5 * iqr)) | (col_series > (q75 + 2.5 * iqr))).sum())
                    if outliers > 0:
                        outlier_counts[col] = outliers

        class_entropy: Dict[str, float] = {}
        for col in cat_cols:
            val_counts = df[col].value_counts(normalize=True)
            if 1 < len(val_counts) <= 50:
                entropy = float(-np.sum(val_counts * np.log2(val_counts + 1e-9)))
                class_entropy[col] = round(entropy, 3)

        comp_score = completeness_pct
        uniq_score = uniqueness_pct
        type_score = 100.0 if (len(num_cols) + len(cat_cols) == cols) else 80.0
        outlier_penalty = min(25.0, (sum(outlier_counts.values()) / max(1, rows)) * 100.0)
        stab_score = max(50.0, 100.0 - outlier_penalty)

        quality_score = round(
            0.40 * comp_score +
            0.25 * uniq_score +
            0.20 * type_score +
            0.15 * stab_score,
            1
        )
        quality_score = max(5.0, min(100.0, quality_score))

        issues: List[str] = []
        if completeness_pct < 85.0:
            issues.append(f"High missing values ({round(100.0 - completeness_pct, 2)}% missing). Imputation needed.")
        if dupe_rows > 0:
            issues.append(f"Found {dupe_rows} duplicate rows ({round(100.0 - uniqueness_pct, 2)}%).")
        if outlier_counts:
            top_outliers = sorted(outlier_counts.items(), key=lambda x: x[1], reverse=True)[:3]
            issues.append(f"Outliers detected in columns: {', '.join([f'{k} ({v})' for k, v in top_outliers])}.")
        if not num_cols:
            issues.append("Zero numerical feature columns found. Numerical models cannot be trained.")

        if quality_score >= 85.0:
            status = "EXCELLENT — PRODUCTION READY"
        elif quality_score >= 70.0:
            status = "GOOD — MINOR HARMONIZATION NEEDED"
        elif quality_score >= 50.0:
            status = "FAIR — PREPROCESSING MANDATORY"
        else:
            status = "POOR — CRITICAL QUALITY DEFECTS"

        return {
            "dataset_name": dataset_name,
            "rows": rows,
            "columns": cols,
            "total_cells": total_cells,
            "null_cells": null_cells,
            "completeness_pct": completeness_pct,
            "duplicate_rows": dupe_rows,
            "uniqueness_pct": uniqueness_pct,
            "numeric_columns": num_cols,
            "categorical_columns": cat_cols,
            "outlier_counts": outlier_counts,
            "class_entropy": class_entropy,
            "quality_score": quality_score,
            "status": status,
            "issues": issues,
            "timestamp": datetime.now().isoformat()
        }

    @staticmethod
    def generate_markdown_report(audit_result: Dict[str, Any]) -> str:
        ds_name = audit_result.get("dataset_name", "Dataset")
        score = audit_result.get("quality_score", 0.0)
        status = audit_result.get("status", "Unknown")

        report = f"""# E-WASTE DATASET QUALITY AUDIT REPORT
**Target Asset:** `{ds_name}`  
**Audit Timestamp:** `{audit_result.get('timestamp')}`  
**Calibrated Quality Score:** **{score} / 100**  
**Readiness Status:** `{status}`  

---

## 1. Structural Overview
- **Total Records (Rows):** {audit_result.get('rows', 0):,}
- **Feature Attributes (Columns):** {audit_result.get('columns', 0):,}
- **Completeness Ratio:** {audit_result.get('completeness_pct', 0.0)}% ({audit_result.get('null_cells', 0):,} missing cells)
- **Uniqueness Ratio:** {audit_result.get('uniqueness_pct', 0.0)}% ({audit_result.get('duplicate_rows', 0):,} duplicates)

## 2. Feature Type Breakdown
- **Numeric Features ({len(audit_result.get('numeric_columns', []))}):** `{', '.join(audit_result.get('numeric_columns', [])[:12])}`
- **Categorical Features ({len(audit_result.get('categorical_columns', []))}):** `{', '.join(audit_result.get('categorical_columns', [])[:12])}`

## 3. Statistical Anomalies & Outliers
"""
        outliers = audit_result.get("outlier_counts", {})
        if outliers:
            report += "| Column Name | Outlier Count (IQR > 2.5) |\n|---|---|\n"
            for col, count in list(outliers.items())[:10]:
                report += f"| `{col}` | {count:,} |\n"
        else:
            report += "✅ No extreme IQR statistical anomalies detected.\n"

        report += "\n## 4. Quality Findings & Remediation Advisory\n"
        issues = audit_result.get("issues", [])
        if issues:
            for issue in issues:
                report += f"- ⚠️ {issue}\n"
        else:
            report += "- ✅ Zero critical data quality defects detected.\n"

        report += "\n*Generated automatically by EcoReclaim AI Enterprise Feature Harmonization Pipeline.*"
        return report


# ══════════════════════════════════════════════════════════════════════════════
# 3. CORE FEATURE HARMONIZER ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class FeatureHarmonizer:
    """
    Production-grade Feature Harmonization Pipeline for E-Waste AI.
    Understands, standardizes, balances, and transforms heterogeneous datasets.
    """

    def __init__(
        self,
        impute_strategy: str = "median",
        scale_method: str = "none",
        encode_method: str = "label",
        normalize_units: bool = True,
        remove_duplicates: bool = True,
        drop_id_cols: bool = True
    ):
        self.impute_strategy = impute_strategy.lower()
        self.scale_method = scale_method.lower()
        self.encode_method = encode_method.lower()
        self.normalize_units = normalize_units
        self.remove_duplicates = remove_duplicates
        self.drop_id_cols = drop_id_cols

        # Fitted Parameters & State
        self.is_fitted = False
        self.column_mapping_: Dict[str, str] = {}
        self.unit_multipliers_: Dict[str, float] = {}
        self.imputation_values_: Dict[str, Any] = {}
        self.label_encoders_: Dict[str, Dict[str, int]] = {}
        self.ordinal_encoders_: Dict[str, Dict[str, int]] = {}
        self.scaler_params_: Dict[str, Dict[str, float]] = {}
        self.dropped_cols_: List[str] = []
        self.final_feature_columns_: List[str] = []
        self.audit_log_: List[str] = []
        self.transformation_history_: Dict[str, Any] = {}

    def log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"[{timestamp}] {message}"
        self.audit_log_.append(entry)
        logger.info(message)

    # ── 3.1 Feature & Category Detection ──
    @staticmethod
    def detect_feature_categories(df: pd.DataFrame) -> Dict[str, List[str]]:
        categories = {
            "image_features": [],
            "material_metals": [],
            "physical_chemical": [],
            "recovery_economic": [],
            "hazard_environmental": [],
            "device_spec": [],
            "metadata": [],
            "other_numeric": [],
            "other_categorical": []
        }

        for col in df.columns:
            c_low = col.lower().strip()

            if any(attr in c_low for attr in ["brightness", "contrast", "sharpness", "edge_density", "texture", "dominant_color", "red_mean", "green_mean", "blue_mean", "megapixels", "aspect_ratio"]):
                categories["image_features"].append(col)
            elif any(metal in c_low for metal in ["gold", "silver", "copper", "palladium", "platinum", "lithium", "cobalt", "aluminum", "aluminium", "steel", "iron", "plastic", "glass", "pcb_layers", "metal_pct"]):
                categories["material_metals"].append(col)
            elif any(prop in c_low for prop in ["weight", "mass", "ph_", "temp", "density", "conductivity", "melting", "hardness", "corrosion", "leachability", "half_life", "dimension", "volume"]):
                categories["physical_chemical"].append(col)
            elif any(econ in c_low for econ in ["recovery_value", "revenue", "cost", "price", "profit", "efficiency", "recyclable", "roi"]):
                categories["recovery_economic"].append(col)
            elif any(haz in c_low for haz in ["toxicity", "hazard", "co2", "radiation", "emission", "energy_recovered", "electricity", "safety"]):
                categories["hazard_environmental"].append(col)
            elif any(spec in c_low for spec in ["brand", "model", "category", "condition", "year", "age", "chip", "standard", "channel"]):
                categories["device_spec"].append(col)
            elif any(meta in c_low for meta in ["id", "uid", "filename", "folder", "timestamp", "date", "source", "city", "country", "state"]):
                categories["metadata"].append(col)
            elif pd.api.types.is_numeric_dtype(df[col]):
                categories["other_numeric"].append(col)
            else:
                categories["other_categorical"].append(col)

        return categories

    # ── 3.2 Semantic Synonym Mapping ──
    @staticmethod
    def identify_synonyms(df: pd.DataFrame) -> Tuple[Dict[str, str], Dict[str, float]]:
        mapping: Dict[str, str] = {}
        multipliers: Dict[str, float] = {}
        assigned_targets: Dict[str, int] = {}

        for raw_col in df.columns:
            c_norm = re.sub(r"[^a-zA-Z0-9_]", "_", raw_col.strip().lower())
            c_norm = re.sub(r"_+", "_", c_norm).strip("_")

            target_canonical = None
            multiplier = None

            for canonical_name, config in CANONICAL_SYNONYMS.items():
                synonyms = config["synonyms"]
                unit_mults = config.get("unit_multipliers", {})

                if c_norm in synonyms or c_norm == canonical_name:
                    target_canonical = canonical_name
                    break

                for alt_unit_col, mult_val in unit_mults.items():
                    if c_norm == alt_unit_col or alt_unit_col in c_norm:
                        target_canonical = canonical_name
                        multiplier = mult_val
                        break

                if target_canonical:
                    break

            if not target_canonical:
                target_canonical = c_norm

            # Guarantee unique column names
            if target_canonical in assigned_targets:
                assigned_targets[target_canonical] += 1
                unique_target = f"{target_canonical}_{assigned_targets[target_canonical]}"
            else:
                assigned_targets[target_canonical] = 1
                unique_target = target_canonical

            mapping[raw_col] = unique_target
            if multiplier is not None:
                multipliers[raw_col] = multiplier

        return mapping, multipliers

    # ── 3.3 String & Numeric Format Cleaning ──
    @staticmethod
    def clean_format_values(series: pd.Series) -> pd.Series:
        if pd.api.types.is_numeric_dtype(series):
            return series

        if pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series):
            sample = series.dropna().astype(str).str.strip()
            if sample.empty:
                return series

            has_currency = sample.str.contains(r"^[\$€₹£]", regex=True).mean() > 0.5
            has_percent = sample.str.contains(r"%$", regex=True).mean() > 0.5
            has_unit = sample.str.contains(r"\b(?:mg|g|kg|ppm|cm|mm|kwh|mah)\b", case=False, regex=True).mean() > 0.5

            if has_currency or has_percent or has_unit:
                cleaned = sample.str.replace(r"[^\d.-]", "", regex=True)
                try:
                    num_series = pd.to_numeric(cleaned, errors="coerce")
                    if num_series.notna().sum() > len(sample) * 0.7:
                        return num_series
                except Exception:
                    pass

            bool_map = {
                "true": 1, "yes": 1, "y": 1, "t": 1, "1": 1,
                "false": 0, "no": 0, "n": 0, "f": 0, "0": 0
            }
            lower_sample = sample.str.lower()
            if lower_sample.isin(bool_map.keys()).mean() > 0.8:
                return lower_sample.map(bool_map).fillna(0).astype(int)

        return series

    # ── 3.4 Fit Pipeline ──
    def fit(self, df: pd.DataFrame, target_col: Optional[str] = None) -> "FeatureHarmonizer":
        self.log(f"Starting Feature Harmonizer FIT on dataset shape {df.shape}...")
        start_time = time.time()
        self.audit_log_ = []

        if self.remove_duplicates:
            dupes = df.duplicated().sum()
            self.log(f"Identified {dupes} duplicate rows in raw input.")

        col_mapping, multipliers = self.identify_synonyms(df)
        self.column_mapping_ = col_mapping
        self.unit_multipliers_ = multipliers
        self.log(f"Mapped {len(col_mapping)} columns to canonical dictionary.")

        df_work = df.copy()

        # Apply Unit Multipliers
        if self.normalize_units:
            for raw_col, mult in multipliers.items():
                if raw_col in df_work.columns:
                    try:
                        clean_num = self.clean_format_values(df_work[raw_col])
                        df_work[raw_col] = clean_num.astype(float) * mult
                        self.log(f"Normalized units for '{raw_col}' (x{mult}) -> '{col_mapping[raw_col]}'.")
                    except Exception as e:
                        self.log(f"Unit conversion warning for '{raw_col}': {str(e)}")

        df_work = df_work.rename(columns=col_mapping)

        # Clean format values
        for c in df_work.columns:
            df_work[c] = self.clean_format_values(df_work[c])

        # Exclude metadata
        dropped = []
        if self.drop_id_cols:
            for c in df_work.columns:
                if c == target_col:
                    continue
                c_low = c.lower()
                if c_low in ("record_id", "id", "uid", "scan_id", "serial_no", "filename", "image_filename", "unnamed_0"):
                    dropped.append(c)
                elif pd.api.types.is_string_dtype(df_work[c]) and df_work[c].nunique() > len(df_work) * 0.95 and len(df_work) > 50:
                    dropped.append(c)

            self.dropped_cols_ = dropped
            if dropped:
                df_work = df_work.drop(columns=dropped, errors="ignore")
                self.log(f"Flagged metadata columns for exclusion: {dropped}")

        # Fit Imputers
        self.imputation_values_ = {}
        for c in df_work.columns:
            if c == target_col:
                continue

            if pd.api.types.is_numeric_dtype(df_work[c]):
                if self.impute_strategy == "median":
                    val = float(df_work[c].median()) if df_work[c].notna().sum() > 0 else 0.0
                elif self.impute_strategy == "mean":
                    val = float(df_work[c].mean()) if df_work[c].notna().sum() > 0 else 0.0
                elif self.impute_strategy == "zero":
                    val = 0.0
                else:
                    val = None

                if any(m in c.lower() for m in ["gold", "silver", "copper", "palladium", "platinum", "hazard"]):
                    val = 0.0

                if val is not None and not math.isnan(val):
                    self.imputation_values_[c] = val
            else:
                modes = df_work[c].dropna().mode()
                val = str(modes.iloc[0]) if len(modes) > 0 else "Unknown"
                self.imputation_values_[c] = val

        self.log(f"Calculated imputation values for {len(self.imputation_values_)} features.")

        # Fit Encoders
        self.label_encoders_ = {}
        self.ordinal_encoders_ = {}
        num_set = set(df_work.select_dtypes(include=[np.number]).columns)
        cat_cols = [c for c in df_work.columns if c not in num_set]

        for c in cat_cols:
            if c == target_col:
                continue

            c_low = c.lower()
            matched_hierarchy = None
            for hier_key, hier_map in ORDINAL_HIERARCHIES.items():
                if hier_key in c_low:
                    matched_hierarchy = hier_map
                    break

            if matched_hierarchy and self.encode_method in ("ordinal", "label"):
                self.ordinal_encoders_[c] = matched_hierarchy
                self.log(f"Fitted domain ordinal hierarchy for '{c}'.")
            elif self.encode_method in ("label", "ordinal"):
                unique_vals = sorted([str(x) for x in df_work[c].dropna().unique()])
                enc_dict = {val: idx for idx, val in enumerate(unique_vals)}
                self.label_encoders_[c] = enc_dict

        # Fit Scalers (StandardScaler ddof=0)
        self.scaler_params_ = {}
        if self.scale_method in ("standard", "minmax", "robust"):
            num_cols = df_work.select_dtypes(include=[np.number]).columns.tolist()
            for c in num_cols:
                if c == target_col:
                    continue
                series = df_work[c].dropna()
                if len(series) > 0:
                    mean_val = float(series.mean())
                    std_val = float(series.std(ddof=0)) if series.std(ddof=0) > 1e-6 else 1.0
                    min_val = float(series.min())
                    max_val = float(series.max()) if (series.max() - series.min()) > 1e-6 else min_val + 1.0
                    median_val = float(series.median())
                    q25 = float(series.quantile(0.25))
                    q75 = float(series.quantile(0.75))
                    iqr = q75 - q25 if (q75 - q25) > 1e-6 else 1.0

                    self.scaler_params_[c] = {
                        "mean": mean_val, "std": std_val,
                        "min": min_val, "max": max_val,
                        "median": median_val, "iqr": iqr
                    }
            self.log(f"Fitted {self.scale_method.upper()} scaler on {len(self.scaler_params_)} numerical features.")

        self.final_feature_columns_ = [c for c in df_work.columns if c not in self.dropped_cols_]
        self.is_fitted = True
        elapsed = round(time.time() - start_time, 3)
        self.log(f"Feature Harmonizer fit completed in {elapsed}s.")

        return self

    # ── 3.5 Transform Pipeline ──
    def transform(self, df: pd.DataFrame, target_col: Optional[str] = None) -> pd.DataFrame:
        if not self.is_fitted:
            raise ValueError("FeatureHarmonizer must be fitted before calling transform()!")

        self.log(f"Applying Feature Harmonization transform on shape {df.shape}...")
        df_out = df.copy()

        # Deduplication
        if self.remove_duplicates:
            before_len = len(df_out)
            df_out = df_out.drop_duplicates()
            dupes_removed = before_len - len(df_out)
            if dupes_removed > 0:
                self.log(f"Deduplication: Dropped {dupes_removed} duplicate rows.")

        # Unit Multipliers
        if self.normalize_units and hasattr(self, "unit_multipliers_"):
            for raw_col, mult in self.unit_multipliers_.items():
                if raw_col in df_out.columns:
                    try:
                        clean_num = self.clean_format_values(df_out[raw_col])
                        df_out[raw_col] = clean_num.astype(float) * mult
                    except Exception:
                        pass

        # Synonym Renaming
        mapped_cols = {}
        for raw_c in df_out.columns:
            if raw_c in self.column_mapping_:
                mapped_cols[raw_c] = self.column_mapping_[raw_c]
        df_out = df_out.rename(columns=mapped_cols)

        # Ensure unique columns
        cols = pd.Series(df_out.columns)
        if cols.duplicated().any():
            for dup in cols[cols.duplicated()].unique():
                dup_indices = cols[cols == dup].index.tolist()
                for i, idx in enumerate(dup_indices):
                    if i > 0:
                        cols.iloc[idx] = f"{dup}_{i+1}"
            df_out.columns = cols

        # Clean format values
        for c in df_out.columns:
            df_out[c] = self.clean_format_values(df_out[c])

        # Drop metadata
        if self.dropped_cols_:
            cols_to_drop = [c for c in self.dropped_cols_ if c in df_out.columns and c != target_col]
            if cols_to_drop:
                df_out = df_out.drop(columns=cols_to_drop)

        # Imputations
        for c, imp_val in self.imputation_values_.items():
            if c in df_out.columns and c != target_col:
                col_data = df_out[c]
                if isinstance(col_data, pd.Series):
                    if col_data.isnull().any():
                        df_out[c] = col_data.fillna(imp_val)

        # Categorical Encodings
        for c, hier_map in self.ordinal_encoders_.items():
            if c in df_out.columns and c != target_col:
                df_out[c] = df_out[c].astype(str).str.lower().map(hier_map).fillna(0).astype(int)

        for c, enc_map in self.label_encoders_.items():
            if c in df_out.columns and c != target_col:
                df_out[c] = df_out[c].astype(str).map(enc_map).fillna(-1).astype(int)

        if self.encode_method == "onehot":
            cat_remaining = df_out.select_dtypes(include=["object"]).columns.tolist()
            if target_col in cat_remaining:
                cat_remaining.remove(target_col)
            if cat_remaining:
                df_out = pd.get_dummies(df_out, columns=cat_remaining, drop_first=True)

        # Numerical Scaling
        if self.scale_method != "none" and self.scaler_params_:
            for c, params in self.scaler_params_.items():
                if c in df_out.columns and c != target_col:
                    if self.scale_method == "standard":
                        df_out[c] = (df_out[c] - params["mean"]) / params["std"]
                    elif self.scale_method == "minmax":
                        df_out[c] = (df_out[c] - params["min"]) / (params["max"] - params["min"])
                    elif self.scale_method == "robust":
                        df_out[c] = (df_out[c] - params["median"]) / params["iqr"]

        self.log(f"Harmonization transform finished. Result shape: {df_out.shape}.")
        return df_out

    # ── 3.6 Fit & Transform ──
    def fit_transform(self, df: pd.DataFrame, target_col: Optional[str] = None) -> pd.DataFrame:
        return self.fit(df, target_col=target_col).transform(df, target_col=target_col)

    # ── 3.7 Non-Destructive Export & Logging ──
    def export_processed_dataset(
        self,
        df_harmonized: pd.DataFrame,
        dataset_name: str,
        output_dir: Optional[Union[str, pathlib.Path]] = None
    ) -> Tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
        target_dir = pathlib.Path(output_dir) if output_dir else _PROCESSED_DIR
        target_dir.mkdir(parents=True, exist_ok=True)
        rep_dir = _REPORTS_DIR
        rep_dir.mkdir(parents=True, exist_ok=True)

        base_name = re.sub(r"[^a-zA-Z0-9_-]", "_", dataset_name).strip("_")
        if base_name.endswith(".csv"):
            base_name = base_name[:-4]

        csv_path = target_dir / f"{base_name}_harmonized.csv"
        log_path = target_dir / f"{base_name}_transformation_log.json"
        rep_path = rep_dir / f"{base_name}_quality_report.md"

        df_harmonized.to_csv(csv_path, index=False)
        self.log(f"Saved standardized dataset to '{csv_path}'.")

        manifest = {
            "dataset_name": dataset_name,
            "export_timestamp": datetime.now().isoformat(),
            "output_rows": int(df_harmonized.shape[0]),
            "output_columns": int(df_harmonized.shape[1]),
            "output_column_names": df_harmonized.columns.tolist(),
            "configuration": {
                "impute_strategy": self.impute_strategy,
                "scale_method": self.scale_method,
                "encode_method": self.encode_method,
                "normalize_units": self.normalize_units,
                "remove_duplicates": self.remove_duplicates,
                "drop_id_cols": self.drop_id_cols,
            },
            "column_mapping": self.column_mapping_,
            "dropped_columns": self.dropped_cols_,
            "imputation_values": self.imputation_values_,
            "encoders_fitted": {
                "ordinal": list(self.ordinal_encoders_.keys()),
                "label": list(self.label_encoders_.keys()),
            },
            "scalers_fitted": list(self.scaler_params_.keys()),
            "audit_trail": self.audit_log_
        }

        with open(log_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
        self.log(f"Saved transformation manifest to '{log_path}'.")

        audit = DatasetQualityAuditor.audit_dataframe(df_harmonized, dataset_name=base_name)
        report_md = DatasetQualityAuditor.generate_markdown_report(audit)
        with open(rep_path, "w", encoding="utf-8") as f:
            f.write(report_md)
        self.log(f"Saved quality audit report to '{rep_path}'.")

        return csv_path, log_path, rep_path

    # ── 3.8 Serialization ──
    def save(self, filepath: Union[str, pathlib.Path]) -> None:
        with open(filepath, "wb") as f:
            pickle.dump(self, f)
        self.log(f"Saved fitted FeatureHarmonizer pipeline to '{filepath}'.")

    @classmethod
    def load(cls, filepath: Union[str, pathlib.Path]) -> "FeatureHarmonizer":
        with open(filepath, "rb") as f:
            pipeline = pickle.load(f)
        return pipeline


# ══════════════════════════════════════════════════════════════════════════════
# 4. HIGH-LEVEL PIPELINE HELPER FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def harmonize_dataset(
    dataset_path_or_df: Union[str, pathlib.Path, pd.DataFrame],
    dataset_name: Optional[str] = None,
    impute_strategy: str = "median",
    scale_method: str = "none",
    encode_method: str = "label",
    normalize_units: bool = True,
    remove_duplicates: bool = True,
    save_output: bool = True
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    if isinstance(dataset_path_or_df, (str, pathlib.Path)):
        p = pathlib.Path(dataset_path_or_df)
        name = dataset_name or p.name
        if p.suffix.lower() in (".xlsx", ".xls"):
            df_raw = pd.read_excel(p)
        else:
            df_raw = pd.read_csv(p)
    else:
        df_raw = dataset_path_or_df
        name = dataset_name or "Uploaded_Dataset"

    harmonizer = FeatureHarmonizer(
        impute_strategy=impute_strategy,
        scale_method=scale_method,
        encode_method=encode_method,
        normalize_units=normalize_units,
        remove_duplicates=remove_duplicates
    )

    df_clean = harmonizer.fit_transform(df_raw)

    if save_output:
        csv_p, log_p, rep_p = harmonizer.export_processed_dataset(df_clean, name)
        logger.info(f"Harmonized dataset exported: {csv_p}")

    audit_summary = DatasetQualityAuditor.audit_dataframe(df_clean, dataset_name=name)
    audit_summary["column_mapping"] = harmonizer.column_mapping_
    audit_summary["audit_log"] = harmonizer.audit_log_

    return df_clean, audit_summary


# ══════════════════════════════════════════════════════════════════════════════
# 5. STREAMLIT INTERACTIVE CONSOLE
# ══════════════════════════════════════════════════════════════════════════════

def render_feature_harmonization_console():
    if st is None:
        return

    st.markdown("""
    <div style="background:linear-gradient(135deg, rgba(0,255,127,0.12) 0%, rgba(212,175,55,0.08) 50%, rgba(0,180,216,0.1) 100%);
                border:1px solid rgba(0,255,127,0.3);border-radius:14px;padding:24px;margin-bottom:24px;">
        <div style="display:flex;align-items:center;gap:16px;">
            <div style="font-size:2.8rem;">🔄</div>
            <div>
                <h2 style="margin:0;font-family:Orbitron, sans-serif;color:#00FF7F;font-size:1.9rem;letter-spacing:1px;">
                    FEATURE HARMONIZATION & QUALITY ENGINE
                </h2>
                <div style="color:#aaa;font-size:.95rem;margin-top:4px;">
                    Task 27: Universal Schema Matching • Semantic Synonym Resolution • Unit Normalization • Quality Auditing
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    catalog = {
        "E-Waste Classification & Toxicity (2,500 rows)": "ewaste_classification_data.csv",
        "Image Features & Classification (3,000 rows)": "ewaste_image_features.csv",
        "Recycling Analytics & Recovery (2,000 rows)": "ewaste_recycling_analytics.csv",
        "E-Waste Master Inventory (4,200 rows)": "ewaste_dataset_4000.csv",
        "PCB Components & Detection (1,500 rows)": "pcb_component_dataset.csv",
        "Material Recovery & Metal Pricing (800 rows)": "material_recovery_pricing.csv"
    }

    c_source1, c_source2 = st.columns([2, 1])
    with c_source1:
        sel_catalog = st.selectbox("Select Target Dataset from Enterprise Archive", list(catalog.keys()), key="harm_cat_sel")
    with c_source2:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        btn_load = st.button("📂 Load Selected Dataset", use_container_width=True, type="primary")

    if "harm_df_raw" not in st.session_state or btn_load:
        csv_file = catalog[sel_catalog]
        csv_path = _DATA_DIR / csv_file
        if csv_path.exists():
            st.session_state.harm_df_raw = pd.read_csv(csv_path)
            st.session_state.harm_dataset_name = csv_file
            st.session_state.harm_df_clean = None
            st.session_state.harm_audit = None
        else:
            st.error(f"File not found: {csv_path}")

    custom_upload = st.file_uploader("Or Upload Custom / Unseen E-Waste CSV for Harmonization", type=["csv", "xlsx"], key="harm_custom_upload")
    if custom_upload:
        if custom_upload.name.endswith(".xlsx"):
            st.session_state.harm_df_raw = pd.read_excel(custom_upload)
        else:
            st.session_state.harm_df_raw = pd.read_csv(custom_upload)
        st.session_state.harm_dataset_name = custom_upload.name
        st.session_state.harm_df_clean = None
        st.session_state.harm_audit = None

    if "harm_df_raw" in st.session_state and st.session_state.harm_df_raw is not None:
        df_raw = st.session_state.harm_df_raw
        ds_name = st.session_state.get("harm_dataset_name", "Dataset")

        h_tab1, h_tab2, h_tab3, h_tab4 = st.tabs([
            "🔍 Schema & Semantic Inspection",
            "⚙️ Harmonization Controls & Config",
            "🚀 Execute & Quality Scorecard",
            "📋 Audit Trail & Transformation Manifest"
        ])

        with h_tab1:
            st.markdown(f"### Raw Dataset Inspection: `{ds_name}`")
            st.markdown(f"**Dimensions:** `{df_raw.shape[0]:,}` rows × `{df_raw.shape[1]}` columns | **Total Cells:** `{df_raw.size:,}`")

            categories = FeatureHarmonizer.detect_feature_categories(df_raw)
            cat_counts = {k.replace("_", " ").title(): len(v) for k, v in categories.items() if v}
            
            p_cols = st.columns(len(cat_counts))
            for p_idx, (cat_label, count) in enumerate(cat_counts.items()):
                with p_cols[p_idx % len(p_cols)]:
                    st.metric(cat_label, f"{count} cols")

            st.markdown("#### Detected Semantic Columns & Data Types")
            col_info = []
            for col in df_raw.columns:
                dtype = str(df_raw[col].dtype)
                nulls = int(df_raw[col].isnull().sum())
                uniques = int(df_raw[col].nunique())
                sample = str(df_raw[col].dropna().iloc[0])[:30] if df_raw[col].notna().sum() > 0 else ""
                
                assigned_cat = "Unknown"
                for cat_k, cat_cols in categories.items():
                    if col in cat_cols:
                        assigned_cat = cat_k.replace("_", " ").title()
                        break

                col_info.append({
                    "Attribute Name": col,
                    "Semantic Domain": assigned_cat,
                    "Data Type": dtype,
                    "Non-Null Count": len(df_raw) - nulls,
                    "Missing": nulls,
                    "Unique Values": uniques,
                    "Sample Value": sample
                })

            st.dataframe(pd.DataFrame(col_info), use_container_width=True, height=350)
            st.dataframe(df_raw.head(10), use_container_width=True)

        with h_tab2:
            st.markdown("### Configure Harmonization Parameters")
            cf1, cf2, cf3 = st.columns(3)
            with cf1:
                st.markdown("#### Missing Value Imputation")
                cfg_impute = st.selectbox("Numerical Imputation Strategy", ["Median", "Mean", "Zero", "None"], index=0)
                cfg_dedup = st.checkbox("Remove Duplicate Rows", value=True)
                cfg_dropid = st.checkbox("Exclude ID & High-Cardinality Metadata", value=True)

            with cf2:
                st.markdown("#### Units & Normalization")
                cfg_units = st.checkbox("Auto-Normalize Units (g -> kg, mg -> g, ppm)", value=True)
                cfg_clean_str = st.checkbox("Clean Dirty Currency ($/₹) & Percentage (%) Strings", value=True)
                cfg_scale = st.selectbox("Numerical Feature Scaler", ["None (Keep physical units)", "Standard (Z-Score)", "Min-Max (0-1)", "Robust (Median-IQR)"], index=0)

            with cf3:
                st.markdown("#### Categorical Encoding")
                cfg_encode = st.selectbox("Categorical Transformation", ["Label Encoding (Integer Maps)", "Domain Ordinal (Condition/Toxicity Hierarchy)", "One-Hot Encoding (Dummies)", "None"], index=0)

            st.markdown("#### Live Semantic Synonym Matching Preview")
            syn_map, unit_mults = FeatureHarmonizer.identify_synonyms(df_raw)
            preview_rows = []
            for raw_c, can_c in syn_map.items():
                conv_note = f"⚡ Unit Conversion (x{unit_mults[raw_c]})" if raw_c in unit_mults else ("✅ Exact Match" if raw_c.lower() == can_c.lower() else "🔄 Synonym Mapped")
                preview_rows.append({
                    "Input Column": raw_c,
                    "Canonical Harmonized Target": can_c,
                    "Resolution Mechanism": conv_note
                })
            st.dataframe(pd.DataFrame(preview_rows), use_container_width=True, height=250)

        with h_tab3:
            st.markdown("### Run Standardization & Quality Assessment")
            scale_map = {"None (Keep physical units)": "none", "Standard (Z-Score)": "standard", "Min-Max (0-1)": "minmax", "Robust (Median-IQR)": "robust"}
            encode_map = {"Label Encoding (Integer Maps)": "label", "Domain Ordinal (Condition/Toxicity Hierarchy)": "ordinal", "One-Hot Encoding (Dummies)": "onehot", "None": "none"}

            if st.button("🚀 EXECUTE FEATURE HARMONIZATION PIPELINE", type="primary", use_container_width=True):
                with st.spinner("Processing schema mapping, normalizing units, and auditing quality..."):
                    harmonizer = FeatureHarmonizer(
                        impute_strategy=cfg_impute.lower(),
                        scale_method=scale_map[cfg_scale],
                        encode_method=encode_map[cfg_encode],
                        normalize_units=cfg_units,
                        remove_duplicates=cfg_dedup,
                        drop_id_cols=cfg_dropid
                    )
                    df_clean = harmonizer.fit_transform(df_raw)
                    audit = DatasetQualityAuditor.audit_dataframe(df_clean, dataset_name=ds_name)
                    csv_p, log_p, rep_p = harmonizer.export_processed_dataset(df_clean, ds_name)

                    st.session_state.harm_df_clean = df_clean
                    st.session_state.harm_audit = audit
                    st.session_state.harm_paths = (str(csv_p), str(log_p), str(rep_p))
                    st.session_state.harm_harmonizer = harmonizer

            if st.session_state.get("harm_df_clean") is not None:
                df_clean = st.session_state.harm_df_clean
                audit = st.session_state.harm_audit

                st.success("✅ Harmonization completed successfully! Original dataset preserved untouched.")
                
                q_col1, q_col2, q_col3, q_col4, q_col5 = st.columns(5)
                with q_col1:
                    st.metric("Quality Score", f"{audit['quality_score']}/100")
                with q_col2:
                    st.metric("Completeness", f"{audit['completeness_pct']}%")
                with q_col3:
                    st.metric("Uniqueness", f"{audit['uniqueness_pct']}%")
                with q_col4:
                    st.metric("Final Columns", len(df_clean.columns))
                with q_col5:
                    st.metric("Final Rows", len(df_clean))

                st.markdown(f"#### Readiness Status: `{audit['status']}`")

                b_col, a_col = st.columns(2)
                with b_col:
                    st.markdown("##### 📁 Raw Input Dataset Preview")
                    st.dataframe(df_raw.head(5), use_container_width=True)
                with a_col:
                    st.markdown("##### ⚡ Standardized Harmonized Dataset Preview")
                    st.dataframe(df_clean.head(5), use_container_width=True)

                btn_d1, btn_d2 = st.columns(2)
                with btn_d1:
                    csv_data = df_clean.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="📥 Download Standardized Dataset (CSV)",
                        data=csv_data,
                        file_name=f"{ds_name.replace('.csv','')}_harmonized.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                with btn_d2:
                    if st.button("🧠 Send Harmonized Dataset Directly to ML Training Lab", use_container_width=True, type="primary"):
                        st.session_state.ml_df_raw = df_clean
                        st.session_state.ml_df_clean = df_clean
                        st.session_state.current_page = "🧠 ML Training Lab"
                        st.success("Handoff successful! Navigating to ML Training Lab...")
                        time.sleep(0.5)
                        st.rerun()

        with h_tab4:
            st.markdown("### Transformation Audit Trail & Manifest")
            if st.session_state.get("harm_harmonizer") is not None:
                h = st.session_state.harm_harmonizer
                st.markdown("#### Pipeline Activity Logs")
                for entry in h.audit_log_:
                    st.code(entry, language="text")

                if st.session_state.get("harm_paths"):
                    csv_p, log_p, rep_p = st.session_state.harm_paths
                    st.info(f"**Standardized CSV:** `{csv_p}`\n\n**Audit Manifest:** `{log_p}`\n\n**Quality Report:** `{rep_p}`")
            else:
                st.info("Execute the pipeline in Tab 3 to view generated audit trail.")
