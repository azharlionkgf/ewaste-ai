"""
Automated Tests for Upload & Auto-Train Dataset Pipeline (app/auto_ml_pipeline.py)
and Sidebar/Dashboard integration in app/streamlit_app.py.
"""

import io
import os
import sys
import zipfile
from types import SimpleNamespace

import numpy as np
import pandas as pd
from PIL import Image

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.auto_ml_pipeline import (
    auto_clean_dataset,
    auto_preprocess_dataset,
    predict_single_row,
    read_uploaded_dataset,
    run_end_to_end_pipeline,
)


def _make_dirty_ewaste_df(n: int = 80) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    cats = rng.choice(["Laptop", "Mobile Phone", "PCB Board"], size=n)
    weights = [f"{round(w, 2)} kg" for w in rng.uniform(0.2, 5.0, size=n)]
    values = [f"${round(v, 2):,.2f}" for v in rng.uniform(5.0, 250.0, size=n)]
    eff = [f"{round(p, 1)}%" for p in rng.uniform(45.0, 98.0, size=n)]
    gold_mg = np.where(cats == "PCB Board", rng.uniform(180, 350, size=n), rng.uniform(15, 90, size=n))
    df = pd.DataFrame({
        "record_id": [f"REC-{i}" for i in range(n)],
        "weight": weights,
        "est_value": values,
        "recovery_pct": eff,
        "gold_mg": np.round(gold_mg, 2),
        "brand": rng.choice(["Dell", "Apple", "Samsung", "HP"], size=n),
        "device_category": cats,
    })
    # Inject missing values & exact duplicates & an outlier
    df.loc[0, "gold_mg"] = np.nan
    df.loc[1, "brand"] = np.nan
    df.loc[2, "gold_mg"] = 999999.0
    df = pd.concat([df, df.iloc[[3, 4]]], ignore_index=True)
    return df


def test_read_csv_latin1_semicolon_and_zip():
    csv_bytes = b"board_name;weight_kg;category\r\nBoard_1;0.45;PCB\r\nCaf\xe9_PC;2.1;Laptop\r\n"
    df_csv, stem = read_uploaded_dataset(SimpleNamespace(name="dirty_semi.csv", getvalue=lambda: csv_bytes))
    assert stem == "dirty_semi"
    assert list(df_csv.columns) == ["board_name", "weight_kg", "category"]
    assert len(df_csv) == 2

    # Build tiny Image ZIP in memory
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        for cls_name, rgb in [("laptop", (200, 40, 40)), ("phone", (40, 200, 40))]:
            for idx in range(6):
                img = Image.new("RGB", (24, 24), color=rgb)
                ibuf = io.BytesIO()
                img.save(ibuf, format="PNG")
                zf.writestr(f"imgs/{cls_name}/sample_{idx}.png", ibuf.getvalue())
    df_zip, zstem = read_uploaded_dataset(SimpleNamespace(name="ewaste_imgs.zip", getvalue=lambda: zbuf.getvalue()))
    assert zstem == "ewaste_imgs"
    assert len(df_zip) == 12
    assert set(df_zip["class_label"].unique()) == {"laptop", "phone"}


def test_auto_clean_and_classification_pipeline():
    df_dirty = _make_dirty_ewaste_df(90)
    res = run_end_to_end_pipeline(df_dirty, dataset_name="dirty_ewaste", run_cv=True)
    cr = res["clean_report"]
    prep = res["prep"]
    tr = res["train"]

    assert cr["dups_removed"] == 2
    assert cr["missing_fixed"] >= 2
    assert cr["outliers_capped"] >= 1
    assert cr["remaining_nulls"] == 0
    assert cr["raw_score"] > 0 and cr["clean_score"] > cr["raw_score"]
    assert pd.api.types.is_numeric_dtype(res["df_clean"]["weight"])
    assert pd.api.types.is_numeric_dtype(res["df_clean"]["est_value"])
    assert pd.api.types.is_numeric_dtype(res["df_clean"]["recovery_pct"])

    assert prep["can_train"] is True
    assert prep["task_type"] == "classification"
    assert prep["target_col"] == "device_category"
    assert "record_id" not in prep["feature_cols"]

    assert tr is not None
    assert len(tr["leaderboard"]) == 7
    assert tr["confusion_matrix"] is not None
    assert len(tr["cls_report_rows"]) >= 2
    assert len(tr["sample_predictions"]) > 0

    pred = predict_single_row(prep, tr["best_model"], prep["feature_defaults"])
    assert pred in prep["class_labels"]


def test_regression_and_single_class_edge_cases():
    rng = np.random.default_rng(7)
    df_reg = pd.DataFrame({
        "weight_kg": rng.uniform(0.5, 5.0, 75),
        "pcb_ratio": rng.uniform(0.1, 0.9, 75),
        "gold_mg": rng.uniform(20.0, 250.0, 75),
    })
    df_reg["estimated_value_usd"] = (
        df_reg["weight_kg"] * 4.5 + df_reg["gold_mg"] * 0.08 + rng.normal(0, 0.5, 75)
    )
    res_reg = run_end_to_end_pipeline(df_reg, dataset_name="reg_test", target_col="estimated_value_usd")
    assert res_reg["prep"]["task_type"] == "regression"
    assert res_reg["train"] is not None
    assert len(res_reg["train"]["leaderboard"]) == 7
    assert res_reg["train"]["best_metrics"]["Test R²"] > 0.7

    pred_val = predict_single_row(res_reg["prep"], res_reg["train"]["best_model"], res_reg["prep"]["feature_defaults"])
    assert isinstance(pred_val, float)

    # Tiny single-class dataset should still clean without crashing
    df_single = pd.DataFrame({
        "weight_kg": [0.4, 0.5, 0.6, 0.5, 0.45],
        "category": ["PCB"] * 5,
    })
    res_tiny = run_end_to_end_pipeline(df_single, dataset_name="tiny_single", target_col="category")
    assert res_tiny["clean_report"]["remaining_nulls"] == 0
    assert res_tiny["prep"]["can_train"] is False
    assert res_tiny["train"] is None


def test_streamlit_sidebar_order_and_auto_pipeline_ui():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(PROJECT_ROOT, "app", "streamlit_app.py"), default_timeout=60)
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # Enter as Guest
    guest_btn = [b for b in at.button if b.key == "btn_guest_main"][0]
    guest_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # Verify Upload & Auto-Train Dataset is the 1st option after Dashboard ("🏠 Command Center")
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    assert nav_radio.options[0] == "🏠 Command Center"
    assert nav_radio.options[1] == "📤 Upload & Auto-Train Dataset"
    assert "Digital Autopsy" not in " ".join(nav_radio.options)

    # Verify Dashboard shows original student identity & USN before USN removal
    dash_html = "\n".join(m.value for m in at.markdown)
    assert "AZHAR FAREED MULLA" in dash_html
    assert "2SA25MC002" in dash_html

    # Test Dashboard button navigation + sidebar radio sync
    dash_btn = [b for b in at.button if b.key == "dash_btn_3d"][0]
    dash_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["current_page"] == "🔬 3D Disassembly Lab"

    # Navigate to Upload & Auto-Train Dataset via sidebar radio
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📤 Upload & Auto-Train Dataset")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["current_page"] == "📤 Upload & Auto-Train Dataset"

    # Trigger built-in dataset load & full automatic pipeline
    load_btn = [b for b in at.button if b.key == "btn_auto_load_builtin"][0]
    load_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    res1 = at.session_state["auto_ds_result"]
    assert res1 is not None
    assert res1["clean_report"]["remaining_nulls"] == 0
    assert res1["train"] is not None
    assert len(res1["train"]["leaderboard"]) == 7

    # Switch dataset in the SAME continuous session (ensure no widget state collision)
    rng = np.random.default_rng(11)
    at.session_state["auto_ds_gen"] = int(at.session_state["auto_ds_gen"]) + 1
    at.session_state["auto_ds_raw"] = pd.DataFrame({
        "weight_kg": rng.uniform(0.5, 4.0, 60),
        "copper_g": rng.uniform(10.0, 120.0, 60),
        "estimated_value_usd": rng.uniform(10.0, 90.0, 60),
    })
    at.session_state["auto_ds_name"] = "switched_reg_dataset"
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    res2 = at.session_state["auto_ds_result"]
    assert res2["dataset_name"] == "switched_reg_dataset"
    assert res2["prep"]["task_type"] == "regression"
    assert res2["train"] is not None
