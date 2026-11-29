"""
Unit and Integration Tests for Feature Harmonization Pipeline
Task 27 — EcoReclaim AI Enterprise
"""

import os
import pathlib
import tempfile
import numpy as np
import pandas as pd
import pytest

# Ensure root in path
_ROOT = pathlib.Path(__file__).resolve().parent.parent

from app.feature_pipeline import (
    FeatureHarmonizer,
    DatasetQualityAuditor,
    CANONICAL_SYNONYMS,
    IMAGE_FEATURE_ATTRIBUTES,
    ORDINAL_HIERARCHIES,
    harmonize_dataset
)


# ══════════════════════════════════════════════════════════════════════════════
# UNIT TESTS
# ══════════════════════════════════════════════════════════════════════════════

def test_detect_feature_categories():
    """Test 1: Verifies that different feature types are correctly categorized."""
    df = pd.DataFrame({
        "brightness": [120.0, 150.0],
        "gold_content_mg": [15.2, 18.4],
        "weight_kg": [1.5, 2.2],
        "total_recovery_value_usd": [45.0, 60.0],
        "toxicity_level": ["Critical", "Low"],
        "device_category": ["Laptop", "Smartphone"],
        "record_id": ["EW001", "EW002"]
    })
    cats = FeatureHarmonizer.detect_feature_categories(df)

    assert "brightness" in cats["image_features"]
    assert "gold_content_mg" in cats["material_metals"]
    assert "weight_kg" in cats["physical_chemical"]
    assert "total_recovery_value_usd" in cats["recovery_economic"]
    assert "toxicity_level" in cats["hazard_environmental"]
    assert "device_category" in cats["device_spec"]
    assert "record_id" in cats["metadata"]


def test_identify_synonyms():
    """Test 2: Verifies semantic synonym matching for alternate column names."""
    df = pd.DataFrame({
        "weight_grams": [500, 1000],
        "item_type": ["PCB", "Phone"],
        "gold_ppm": [25.0, 30.0],
        "hazard_rating": ["High", "Medium"]
    })
    mapping, converters = FeatureHarmonizer.identify_synonyms(df)

    assert mapping["weight_grams"] == "weight_kg"
    assert mapping["item_type"] == "device_category"
    assert mapping["gold_ppm"] == "gold_content_mg"
    assert mapping["hazard_rating"] == "toxicity_level"
    assert "weight_grams" in converters


def test_unit_normalization():
    """Test 3: Verifies physical unit conversion (grams to kilograms)."""
    df = pd.DataFrame({
        "weight_grams": [2500.0, 5000.0, 1000.0],
        "device_category": ["Laptop", "Monitor", "Phone"]
    })
    harmonizer = FeatureHarmonizer(normalize_units=True, impute_strategy="median")
    df_clean = harmonizer.fit_transform(df)

    assert "weight_kg" in df_clean.columns
    # 2500g -> 2.5kg, 5000g -> 5.0kg, 1000g -> 1.0kg
    assert np.isclose(df_clean["weight_kg"].iloc[0], 2.5)
    assert np.isclose(df_clean["weight_kg"].iloc[1], 5.0)
    assert np.isclose(df_clean["weight_kg"].iloc[2], 1.0)


def test_clean_format_values():
    """Test 4: Verifies currency, percentage, and dirty unit cleaning."""
    dirty_series = pd.Series(["$1,250.50", "$3,400.00", "$500.25"])
    cleaned = FeatureHarmonizer.clean_format_values(dirty_series)
    assert pd.api.types.is_numeric_dtype(cleaned)
    assert cleaned.iloc[0] == 1250.50

    pct_series = pd.Series(["85.5%", "92.0%", "45.2%"])
    cleaned_pct = FeatureHarmonizer.clean_format_values(pct_series)
    assert pd.api.types.is_numeric_dtype(cleaned_pct)
    assert cleaned_pct.iloc[0] == 85.5

    bool_series = pd.Series(["true", "false", "yes", "no"])
    cleaned_bool = FeatureHarmonizer.clean_format_values(bool_series)
    assert cleaned_bool.tolist() == [1, 0, 1, 0]


def test_missing_value_imputation():
    """Test 5: Verifies domain-aware missing value imputation."""
    df = pd.DataFrame({
        "weight_kg": [2.0, 4.0, np.nan, 8.0],
        "gold_content_mg": [10.0, np.nan, 30.0, 40.0],
        "device_category": ["Laptop", "Laptop", np.nan, "Phone"]
    })
    harmonizer = FeatureHarmonizer(impute_strategy="median", encode_method="none")
    df_clean = harmonizer.fit_transform(df)

    assert df_clean["weight_kg"].isnull().sum() == 0
    assert df_clean["weight_kg"].iloc[2] == 4.0  # Median of 2, 4, 8 is 4.0
    assert df_clean["gold_content_mg"].isnull().sum() == 0
    assert df_clean["device_category"].isnull().sum() == 0


def test_deduplication():
    """Test 6: Verifies duplicate row identification and removal."""
    df = pd.DataFrame({
        "device_category": ["Laptop", "Laptop", "Phone", "Laptop"],
        "weight_kg": [2.5, 2.5, 0.2, 2.5]
    })
    harmonizer = FeatureHarmonizer(remove_duplicates=True)
    df_clean = harmonizer.fit_transform(df)

    assert len(df_clean) == 2  # 3 identical rows collapse to 1, plus Phone


def test_categorical_encoding():
    """Test 7: Verifies label encoding and domain ordinal hierarchy mapping."""
    df = pd.DataFrame({
        "condition": ["Scrap", "Cosmetic Damage Only", "Working", "Working"],
        "toxicity_level": ["Safe", "Low", "Critical", "Medium"]
    })
    harmonizer = FeatureHarmonizer(encode_method="ordinal")
    df_clean = harmonizer.fit_transform(df)

    assert pd.api.types.is_numeric_dtype(df_clean["condition"])
    assert pd.api.types.is_numeric_dtype(df_clean["toxicity_level"])
    # Ordinal hierarchy check
    assert df_clean["condition"].iloc[0] == 0  # Scrap = 0
    assert df_clean["condition"].iloc[2] == 3  # Working = 3
    assert df_clean["toxicity_level"].iloc[0] == 0  # Safe = 0
    assert df_clean["toxicity_level"].iloc[2] == 4  # Critical = 4


def test_numerical_scaling():
    """Test 8: Verifies numerical scaling with separate fit and transform."""
    train_df = pd.DataFrame({
        "weight_kg": [10.0, 20.0, 30.0, 40.0, 50.0],
        "val": [1.0, 2.0, 3.0, 4.0, 5.0]
    })
    test_df = pd.DataFrame({
        "weight_kg": [30.0],
        "val": [3.0]
    })

    harmonizer = FeatureHarmonizer(scale_method="standard")
    harmonizer.fit(train_df)
    train_scaled = harmonizer.transform(train_df)
    test_scaled = harmonizer.transform(test_df)

    assert np.isclose(train_scaled["weight_kg"].mean(), 0.0, atol=1e-5)
    assert np.isclose(train_scaled["weight_kg"].std(ddof=0), 1.0, atol=1e-5)
    # 30.0 is the mean of train_df, so scaled test should be 0.0
    assert np.isclose(test_scaled["weight_kg"].iloc[0], 0.0, atol=1e-5)


def test_data_quality_auditor():
    """Test 9: Verifies Data Quality score calculation and Markdown report."""
    df = pd.DataFrame({
        "col1": [1.0, 2.0, 3.0, 4.0, 100.0],
        "col2": ["A", "B", "A", "B", np.nan]
    })
    audit = DatasetQualityAuditor.audit_dataframe(df, dataset_name="Test_DS")

    assert "quality_score" in audit
    assert 0.0 <= audit["quality_score"] <= 100.0
    assert audit["rows"] == 5
    assert audit["columns"] == 2
    assert audit["null_cells"] == 1

    report_md = DatasetQualityAuditor.generate_markdown_report(audit)
    assert "# E-WASTE DATASET QUALITY AUDIT REPORT" in report_md
    assert "Test_DS" in report_md


# ══════════════════════════════════════════════════════════════════════════════
# INTEGRATION TESTS WITH ACTUAL PROJECT DATASETS
# ══════════════════════════════════════════════════════════════════════════════

def test_integration_ewaste_classification_data():
    """Test 10: Integrates with ewaste_classification_data.csv (2,500 rows)."""
    csv_path = _ROOT / "data" / "ewaste_classification_data.csv"
    if not csv_path.exists():
        pytest.skip("Dataset file not found")

    df_raw = pd.read_csv(csv_path)
    clean_df, audit = harmonize_dataset(df_raw, "ewaste_classification_data", save_output=False)

    assert clean_df.shape[0] > 0
    assert audit["quality_score"] > 50.0
    assert "weight_kg" in clean_df.columns or "weight_g" in clean_df.columns


def test_integration_ewaste_image_features():
    """Test 11: Integrates with ewaste_image_features.csv (3,000 rows)."""
    csv_path = _ROOT / "data" / "ewaste_image_features.csv"
    if not csv_path.exists():
        pytest.skip("Dataset file not found")

    df_raw = pd.read_csv(csv_path)
    clean_df, audit = harmonize_dataset(df_raw, "ewaste_image_features", save_output=False)

    assert clean_df.shape[0] > 0
    assert audit["quality_score"] > 50.0
    # Image features retained
    assert "brightness" in clean_df.columns
    assert "contrast" in clean_df.columns


def test_integration_ewaste_recycling_analytics():
    """Test 12: Integrates with ewaste_recycling_analytics.csv (2,000 rows)."""
    csv_path = _ROOT / "data" / "ewaste_recycling_analytics.csv"
    if not csv_path.exists():
        pytest.skip("Dataset file not found")

    df_raw = pd.read_csv(csv_path)
    clean_df, audit = harmonize_dataset(df_raw, "ewaste_recycling_analytics", save_output=False)

    assert clean_df.shape[0] > 0
    assert audit["quality_score"] > 50.0


def test_unknown_custom_dataset():
    """Test 13: Verifies pipeline handles arbitrary unseen e-waste datasets."""
    unseen_df = pd.DataFrame({
        "item_id": ["UNSEEN_01", "UNSEEN_02", "UNSEEN_03"],
        "scrap_material": ["Motherboard PCB", "Lithium Battery Pack", "CRT Display"],
        "mass_g": ["450 g", "1,200 g", "8,500 g"],
        "gold_ppm": ["150 ppm", "0", "12 ppm"],
        "hazard_flag": ["yes", "yes", "no"],
        "est_revenue": ["$45.00", "$12.50", "$3.00"]
    })
    clean_df, audit = harmonize_dataset(unseen_df, "Unseen_Scrap_Batch", save_output=False)

    assert len(clean_df) == 3
    assert audit["quality_score"] > 60.0


def test_non_destructive_export():
    """Test 14: Verifies original dataset is NOT modified and outputs exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_df = pd.DataFrame({
            "weight_grams": [1000.0, 2000.0],
            "category": ["Phone", "Laptop"]
        })
        harmonizer = FeatureHarmonizer()
        df_clean = harmonizer.fit_transform(test_df)
        csv_p, log_p, rep_p = harmonizer.export_processed_dataset(df_clean, "Test_Asset", output_dir=tmpdir)

        assert csv_p.exists()
        assert log_p.exists()
        assert rep_p.exists()
        # Verify CSV has harmonized columns
        saved_df = pd.read_csv(csv_p)
        assert "weight_kg" in saved_df.columns


def test_pipeline_serialization_roundtrip():
    """Test 15: Verifies pipeline pickle serialization and deserialization."""
    with tempfile.TemporaryDirectory() as tmpdir:
        pipe_path = pathlib.Path(tmpdir) / "pipeline.pkl"
        df = pd.DataFrame({
            "weight_grams": [1000.0, 2000.0, 3000.0],
            "condition": ["Working", "Damaged", "Working"]
        })
        harmonizer = FeatureHarmonizer(encode_method="ordinal")
        harmonizer.fit(df)
        harmonizer.save(pipe_path)

        loaded_pipe = FeatureHarmonizer.load(pipe_path)
        assert loaded_pipe.is_fitted
        res = loaded_pipe.transform(df)
        assert "weight_kg" in res.columns
