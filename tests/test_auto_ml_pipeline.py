"""
Automated Tests for Upload & Auto-Train Dataset Pipeline (app/auto_ml_pipeline.py)
and Sidebar/Dashboard integration in app/streamlit_app.py.
"""

import io
import os
os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 4))
os.environ.setdefault("OMP_NUM_THREADS", str(min(4, os.cpu_count() or 4)))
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
    assert len(tr["leaderboard"]) == 8
    assert tr["confusion_matrix"] is not None
    assert len(tr["cls_report_rows"]) >= 2
    assert len(tr["sample_predictions"]) > 0

    pred = predict_single_row(prep, tr["best_model"], prep["feature_defaults"])
    assert pred in prep["class_labels"]


def test_upper_model_selection_and_motherboard_dataset():
    from app.auto_ml_pipeline import _switch_active_model_view
    rng = np.random.default_rng(99)
    n = 90
    ff = rng.choice(["ATX", "Micro-ATX", "Mini-ITX"], size=n)
    layers = np.where(ff == "ATX", "8 layers", np.where(ff == "Micro-ATX", "6 layers", "4 layers"))
    gold = np.where(ff == "ATX", rng.uniform(190, 240, n), np.where(ff == "Micro-ATX", rng.uniform(120, 160, n), rng.uniform(60, 100, n)))
    df_mobo = pd.DataFrame({
        "brand": rng.choice(["ASUS", "MSI", "Gigabyte"], size=n),
        "socket": rng.choice(["LGA1700", "AM5", "AM4"], size=n),
        "pcb_layers": layers,
        "max_memory": [f"{int(x)} GB" for x in rng.choice([64, 128, 256], size=n)],
        "gold_mg": gold,
        "price": [f"${round(v, 2)}" for v in (gold * 1.1 + rng.uniform(10, 25, n))],
        "form_factor": ff,
    })

    res_rf = run_end_to_end_pipeline(
        df_mobo,
        dataset_name="mobo_specs_test",
        target_col="form_factor",
        selected_model="Random Forest",
        n_estimators=80,
    )
    assert res_rf["prep"]["task_type"] == "classification"
    assert res_rf["train"]["selected_model_name"] == "Random Forest"
    assert res_rf["train"]["best_metrics"]["Test Accuracy"] >= 0.90
    assert pd.api.types.is_numeric_dtype(res_rf["df_clean"]["pcb_layers"])
    assert pd.api.types.is_numeric_dtype(res_rf["df_clean"]["max_memory"])

    # Switching active model view updates headline metrics cleanly
    _switch_active_model_view(res_rf, "Extra Trees")
    assert res_rf["train"]["selected_model_name"] == "Extra Trees"


def test_pcb_and_motherboard_vision_cv_fallback():
    from src.device_specs_engine import get_deep_device_specs
    # Build synthetic green PCB circuit image with gold edge pins and dense grid traces (unnamed file)
    arr = np.zeros((160, 220, 3), dtype=np.uint8)
    arr[:, :] = [20, 115, 45]  # Emerald green FR-4 solder mask
    # Trace grid & white/silver silkscreen & copper lines
    arr[::8, :, :] = [180, 200, 190]
    arr[:, ::10, :] = [15, 65, 30]
    arr[40:100, 70:130] = [22, 22, 26]  # Dark BGA SoC / chipset package
    arr[140:156, 20:200] = [225, 185, 45]  # Hard-gold PCIe edge fingers
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")

    specs_anon = get_deep_device_specs(image_bytes=buf.getvalue(), filename="unknown_photo_99.png", api_key="")
    assert specs_anon["category"] == "PCBs/Circuit Boards"
    assert specs_anon["is_pcb_or_motherboard"] is True
    assert specs_anon["metal_valuation"]["gold_mg"] >= 50.0
    assert specs_anon["metal_valuation"]["total_usd"] > 5.0

    specs_asus = get_deep_device_specs(image_bytes=buf.getvalue(), filename="asus_rog_b550_motherboard.jpg", api_key="")
    assert specs_asus["brand"] == "ASUS"
    assert "B550" in specs_asus["model"]
    assert specs_asus["category"] == "PCBs/Circuit Boards"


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
    assert len(res_reg["train"]["leaderboard"]) == 8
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

    # Verify Upload & Auto-Train Dataset is 1st after Dashboard & removed modules are absent
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    assert nav_radio.options[0] == "🏠 Command Center"
    assert nav_radio.options[1] == "📤 Upload & Auto-Train Dataset"
    opts_joined = " | ".join(nav_radio.options)
    assert "ML Training Lab" not in opts_joined
    assert "PCB / Board Scanner" not in opts_joined
    assert "3D Disassembly Lab" not in opts_joined
    assert "Compliance Hub" not in opts_joined

    scale_sel = [s for s in at.selectbox if s.key == "sb_dataset_scale_picker"][0]
    assert "50,000 Records (50K)" in scale_sel.options
    assert "1,00,000 Records (1 Lakh)" in scale_sel.options

    # Verify prominent ECORECLAIM AI branding + small Azhar/Nisha S Amin credit (without USN) + Live Metal INR Ticker & SQLite DB panel
    dash_html = "\n".join(m.value for m in at.markdown)
    sb_html = "\n".join(m.value for m in at.sidebar.markdown)
    assert "ECORECLAIM AI" in dash_html
    assert "Developed by" in dash_html and "Azhar" in dash_html
    assert "Nisha S Amin" in dash_html
    assert "2SA25MC002" not in dash_html
    assert "AZHAR FAREED MULLA" not in dash_html
    assert "ENTERPRISE AI COMMAND TELEMETRY" not in dash_html
    assert "PRESENT METAL RATES" in sb_html and "₹" in sb_html
    assert "CONNECTED LIVE ENTERPRISE SQLITE DATABASE" in dash_html
    assert len([s for s in at.selectbox if s.key == "dash_db_tbl_picker"]) == 1
    assert all(b.key not in ("dash_quick_3d", "dash_btn_3d") for b in at.button)

    # Test Dashboard button navigation + sidebar radio sync (via Auto-Train Quick Start)
    dash_btn = [b for b in at.button if b.key == "dash_btn_auto_ds"][0]
    dash_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["current_page"] == "📤 Upload & Auto-Train Dataset"

    # Switch upper Model Selector to Random Forest
    model_sel = [s for s in at.selectbox if s.key == "auto_ds_model_selector"][0]
    model_sel.set_value("Random Forest")

    # Select Built-in E-Waste / PCB Dataset mode & trigger load + train
    src_radio = [r for r in at.radio if r.key == "auto_ds_src_mode"][0]
    src_radio.set_value("⚡ Built-in E-Waste / PCB Dataset")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    load_btn = [b for b in at.button if b.key == "btn_auto_load_builtin"][0]
    load_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    res1 = at.session_state["auto_ds_result"]
    assert res1 is not None
    assert res1["clean_report"]["remaining_nulls"] == 0
    assert res1["train"] is not None
    assert len(res1["train"]["leaderboard"]) == 8
    assert res1["train"]["selected_model_name"] == "Random Forest"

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

    # Navigate to unified 📸 AI Scan & Classify (merged with PCB / Board Scanner)
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📸 AI Scan & Classify")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["current_page"] == "📸 AI Scan & Classify"

    # Navigate to ℹ️ About -> test Compliance Hub + Complaint Submission
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("ℹ️ About")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    about_opt = [r for r in at.radio if r.key == "about_section_opt"][0]
    about_opt.set_value("📜 Compliance Hub (Regulations, Hazards & Certificates)")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    gen_cert_btn = [b for b in at.button if b.key == "btn_gen_comp"][0]
    gen_cert_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    about_opt = [r for r in at.radio if r.key == "about_section_opt"][0]
    about_opt.set_value("📝 Submit Complaint / Grievance")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    name_inp = [t for t in at.text_input if t.key == "cmp_name"][0]
    name_inp.set_value("Azhar Test")
    desc_inp = [t for t in at.text_area if t.key == "cmp_desc"][0]
    desc_inp.set_value("Test complaint for delayed battery pickup in sector 4.")
    sub_cmp_btn = [b for b in at.button if b.key == "btn_submit_complaint"][0]
    sub_cmp_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert len(at.session_state["session_complaints"]) >= 1

    # Navigate to 📋 My Activity and verify all recent actions are tracked
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📋 My Activity")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    feed_mods = [r["module"] for r in at.session_state["session_activity_feed"]]
    assert "Upload & Auto-Train Dataset" in feed_mods
    assert "About · Compliance Hub" in feed_mods
    assert "About · Complaints" in feed_mods


def test_50k_and_1_lakh_dataset_scaling():
    from app.auto_ml_pipeline import load_builtin_dataset_by_key
    df50 = load_builtin_dataset_by_key("Enterprise Inventory — 50,000 Records (Expanded)")
    assert len(df50) == 50000
    df100 = load_builtin_dataset_by_key("Enterprise Inventory — 1,00,000 (1 Lakh) Records")
    assert len(df100) == 100000


def test_ai_scan_half_page_smart_analyzer_merge():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(PROJECT_ROOT, "app", "streamlit_app.py"), default_timeout=45)
    at.run()
    assert len(at.exception) == 0

    guest_btns = [b for b in at.button if b.key == "btn_guest_main"]
    if guest_btns:
        guest_btns[0].click()
        at.run()

    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    opts_joined = "|".join(nav_radio.options)
    assert "Smart Analyzer" not in opts_joined
    assert "Compliance Hub" not in opts_joined
    assert "3D E-Waste" not in opts_joined

    nav_radio.set_value("📸 AI Scan & Classify")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    btn_smart = [b for b in at.button if b.key == "btn_half_smart_analyzer"]
    btn_scan = [b for b in at.button if b.key == "btn_half_ai_scanner"]
    assert len(btn_smart) == 1 and len(btn_scan) == 1

    # Switch to Smart Analyzer in half-page mode
    btn_smart[0].click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["ai_scan_mode"] == "analyzer"

    # Trigger manual spectrometry inside merged Smart Analyzer
    spec_btn = [b for b in at.button if b.key == "btn_run_spec_manual"]
    assert len(spec_btn) == 1
    spec_btn[0].click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # Switch back to Photo & Video AI Scanner cleanly
    [b for b in at.button if b.key == "btn_half_ai_scanner"][0].click()
    at.run()
    assert len(at.exception) == 0
    assert at.session_state["ai_scan_mode"] == "scanner"


def test_video_scan_keyframe_and_specs_extraction(tmp_path):
    import cv2
    import numpy as np
    from src.device_specs_engine import extract_video_keyframes, get_deep_device_specs

    vid_path = tmp_path / "asus_motherboard_scan.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(vid_path), fourcc, 10.0, (320, 240))
    for i in range(12):
        frame = np.full((240, 320, 3), (30, 120, 20), dtype=np.uint8)  # BGR dark PCB green
        cv2.rectangle(frame, (40 + i, 40), (140 + i, 120), (30, 30, 30), -1)  # BGA IC
        cv2.rectangle(frame, (170, 50), (260, 75), (0, 200, 220), -1)  # Gold contacts
        writer.write(frame)
    writer.release()

    vid_bytes = vid_path.read_bytes()
    assert len(vid_bytes) > 500

    meta = extract_video_keyframes(vid_bytes, filename="asus_motherboard_scan.mp4", max_frames=4)
    assert meta["best_frame_bytes"] is not None
    assert len(meta["keyframes"]) >= 1
    assert meta["frame_count"] >= 8
    assert meta["duration_s"] > 0

    specs = get_deep_device_specs(meta["best_frame_bytes"], filename="asus_motherboard_scan.mp4", api_key="")
    assert specs["estimated_weight_kg"] > 0
    assert specs["estimated_weight_g"] > 0
    assert "ASUS" in specs["brand"] or len(specs["brand"]) > 1
    assert isinstance(specs.get("components"), list) and len(specs["components"]) >= 3
    assert specs["scrap_value_usd"] > 0


def test_enterprise_powerful_database_and_vault_tables():
    import sqlite3
    from pathlib import Path

    db_path = Path("data/ewaste_enterprise.db")
    assert db_path.exists()
    conn = sqlite3.connect(str(db_path))
    tbls = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}

    expected_tables = {
        "ewaste_inventory", "processing_logs", "pcb_components_db", "motherboard_hardware_catalog",
        "compliance_standards", "hazardous_materials", "material_prices", "recycling_centers",
        "saved_scans", "saved_ml_models", "saved_intakes", "saved_pickups",
        "saved_certificates", "saved_roi_forecasts", "complaints", "user_activity_log",
    }
    assert expected_tables.issubset(tbls), f"Missing tables: {expected_tables - tbls}"
    assert conn.execute("SELECT COUNT(*) FROM ewaste_inventory").fetchone()[0] == 50000
    assert conn.execute("SELECT COUNT(*) FROM processing_logs").fetchone()[0] >= 5000
    assert conn.execute("SELECT COUNT(*) FROM pcb_components_db").fetchone()[0] == 1500
    assert conn.execute("SELECT COUNT(*) FROM motherboard_hardware_catalog").fetchone()[0] >= 10
    conn.close()


def test_all_db_modules_and_persistent_vault_writes():
    import sqlite3
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(PROJECT_ROOT, "app", "streamlit_app.py"), default_timeout=45)
    at.run()
    assert len(at.exception) == 0

    guest_btns = [b for b in at.button if b.key == "btn_guest_main"]
    if guest_btns:
        guest_btns[0].click()
        at.run()

    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]

    # 1. Recovery Advisor (verifies processing_status & kpi_metrics CO2 query)
    nav_radio.set_value("♻️ Recovery Advisor")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # 2. Enterprise Dataset & SQL Terminal (verifies 50K / 1L + material_prices SQL preset)
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📂 Enterprise Dataset")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    run_sql_btn = [b for b in at.button if b.key == "btn_run_sql"][0]
    run_sql_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # 3. Device Intake persistent DB write
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📥 Device Intake")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    [t for t in at.text_input if t.key == "di_brand"][0].set_value("PytestCleanOEM")
    [b for b in at.button if b.key == "btn_di_register"][0].click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # 4. ROI Forecaster persistent DB write
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("💹 ROI Forecaster")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    [b for b in at.button if b.key == "btn_save_roi_db"][0].click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # 5. Recycling Centers doorstep pickup page & persistent vault viewer
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📍 Recycling Centers")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📋 My Activity")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # Verify saved_intakes & saved_roi_forecasts actually persisted into ewaste_enterprise.db
    conn = sqlite3.connect("data/ewaste_enterprise.db")
    intake_cnt = conn.execute("SELECT COUNT(*) FROM saved_intakes WHERE brand='PytestCleanOEM'").fetchone()[0]
    roi_cnt = conn.execute("SELECT COUNT(*) FROM saved_roi_forecasts").fetchone()[0]
    conn.close()
    assert intake_cnt >= 1
    assert roi_cnt >= 1


def test_universal_any_format_and_orientation_datasets(tmp_path):
    import json
    import sqlite3
    from app.auto_ml_pipeline import (
        is_likely_transposed_matrix,
        read_multiple_images_as_dataset,
        read_uploaded_dataset,
        run_end_to_end_pipeline,
        transpose_dataframe,
    )

    # 1. Nested JSON with string currency/units
    records = []
    for i in range(40):
        records.append({
            "specs": {"weight": f"{0.4 + (i % 5) * 0.6:.1f} kg", "gold": f"${2.5 + (i % 4) * 3.0:.1f}"},
            "pcb_layers": 2 if i % 2 == 0 else 8,
            "grade": "Standard" if i % 2 == 0 else "Premium",
        })
    up_json = SimpleNamespace(name="nested_ewaste.json", getvalue=lambda: json.dumps({"records": records}).encode("utf-8"))
    df_json, stem_j = read_uploaded_dataset(up_json)
    assert stem_j == "nested_ewaste"
    res_j = run_end_to_end_pipeline(df_json, dataset_name=stem_j, target_col="grade", selected_model="Random Forest", train_selected_only=True)
    assert res_j["train"] is not None
    assert res_j["train"]["best_metrics"]["Test Accuracy"] >= 0.85

    # 2. SQLite .db dataset upload
    db_up_path = tmp_path / "custom_boards.db"
    conn = sqlite3.connect(str(db_up_path))
    conn.execute("CREATE TABLE hw (weight_g REAL, copper_g REAL, tier TEXT)")
    for i in range(45):
        conn.execute("INSERT INTO hw VALUES (?, ?, ?)", (200 + i * 10.0, 20 + (i % 3) * 45.0, "High" if i % 3 == 2 else "Low"))
    conn.commit()
    conn.close()
    up_db = SimpleNamespace(name="custom_boards.db", getvalue=lambda: db_up_path.read_bytes())
    df_db, stem_db = read_uploaded_dataset(up_db)
    assert len(df_db) == 45 and "hw" in stem_db
    res_db = run_end_to_end_pipeline(df_db, dataset_name=stem_db, target_col="tier", selected_model="Random Forest", train_selected_only=True)
    assert res_db["train"] is not None

    # 3. Column-oriented / Transposed Matrix ("rows ya columns me ho")
    cols_dict = {"attribute": ["weight_kg", "copper_g", "gold_mg", "layers"]}
    for s_i in range(24):
        cols_dict[f"sample_{s_i}"] = [0.2 + (s_i % 4), 10 + (s_i % 4) * 30, 15 + (s_i % 4) * 50, 2 + (s_i % 2) * 6]
    df_wide = pd.DataFrame(cols_dict)
    assert is_likely_transposed_matrix(df_wide) is True
    df_norm = transpose_dataframe(df_wide)
    assert len(df_norm) == 24 and "weight_kg" in df_norm.columns

    # 4. Multiple Unlabeled Raw Images directly (no ZIP!)
    img_uploads = []
    for i in range(16):
        buf = io.BytesIO()
        if i % 2 == 0:
            # Green PCB + gold fingers
            im = Image.new("RGB", (96, 64), (15, 135, 30))
            for x in range(10, 80, 6):
                im.putpixel((x, 58), (225, 195, 25))
            for y in range(20, 45):
                im.putpixel((40, y), (220, 190, 20))
        else:
            # Dark tall smartphone slate
            im = Image.new("RGB", (60, 110), (18, 18, 22))
        im.save(buf, format="PNG")
        b = buf.getvalue()
        img_uploads.append(SimpleNamespace(name=f"upload_{i}.png", size=len(b), getvalue=lambda data=b: data))
    df_imgs, _ = read_multiple_images_as_dataset(img_uploads)
    assert len(df_imgs) == 16 and df_imgs["class_label"].nunique() >= 2
    res_imgs = run_end_to_end_pipeline(df_imgs, dataset_name="direct_imgs", selected_model="Random Forest", train_selected_only=True)
    assert res_imgs["train"] is not None

    # 5. Pure-Text dataset (TF-IDF feature extraction) & Unsupervised Cluster Discovery fallback
    df_txt = pd.DataFrame({
        "hardware_notes": [
            f"asus rog motherboard gold socket cpu pin array batch_{i}" if i % 2 == 0
            else f"broken liion lithium phone battery swollen pouch cell lot_{i}"
            for i in range(60)
        ],
        "risk": ["Low" if i % 2 == 0 else "High" for i in range(60)],
    })
    res_txt = run_end_to_end_pipeline(df_txt, dataset_name="pure_text", target_col="risk", selected_model="Random Forest", train_selected_only=True)
    assert res_txt["train"] is not None and res_txt["train"]["best_metrics"]["Test Accuracy"] >= 0.85

    df_single_unsup = pd.DataFrame({
        "weight_g": [120, 130, 820, 850, 140, 810, 125, 840],
        "gold_mg": [15, 18, 190, 210, 14, 185, 16, 205],
        "category": ["Hardware"] * 8,
    })
    res_unsup = run_end_to_end_pipeline(df_single_unsup, dataset_name="unsup_test", target_col="category")
    assert res_unsup["train"] is None
    assert res_unsup["unsupervised"] is not None and res_unsup["unsupervised"]["n_clusters"] >= 2


def test_pure_photo_pcb_and_12_metals_without_filename_hint():
    from src.device_specs_engine import get_deep_device_specs

    # Create green + gold + high-edge BGA IC PCB photo with blind WhatsApp-style filename
    im = Image.new("RGB", (240, 180), (16, 125, 28))
    for y in range(40, 95):
        for x in range(50, 125):
            im.putpixel((x, y), (22, 22, 26))  # BGA socket/IC
    for y in range(150, 174):
        for x in range(15, 220, 3):
            im.putpixel((x, y), (235, 195, 30))  # Gold edge fingers
    buf = io.BytesIO()
    im.save(buf, format="PNG")

    specs = get_deep_device_specs(buf.getvalue(), filename="IMG_20261201_WA001.png", api_key="")
    assert specs["category"] == "PCBs/Circuit Boards"
    assert specs["is_pcb_or_motherboard"] is True
    assert specs["estimated_weight_kg"] > 0
    assert isinstance(specs.get("all_metals_breakdown"), list) and len(specs["all_metals_breakdown"]) >= 10
    metals_txt = " ".join(m["Metal / Element"] for m in specs["all_metals_breakdown"])
    assert "Gold" in metals_txt and "Copper" in metals_txt and "Aluminum" in metals_txt and "Silver" in metals_txt
    assert isinstance(specs.get("components"), list) and len(specs["components"]) >= 4
    assert specs["scrap_value_usd"] > 0


def test_global_currency_sync_and_links_across_pages():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(PROJECT_ROOT, "app", "streamlit_app.py"), default_timeout=60)
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    [b for b in at.button if b.key == "btn_guest_main"][0].click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # Verify GitHub and Streamlit live deployment links are rendered on screen
    html_home = "\n".join(m.value for m in at.markdown)
    assert "https://github.com/azharlionkgf/ewaste-ai" in html_home
    assert "https://ewaste-ai-azhar.streamlit.app/" in html_home

    # Switch to ROI Forecaster in USD, then switch Sidebar currency to INR and confirm global sync
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("💹 ROI Forecaster")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    curr_sel = [s for s in at.selectbox if s.key == "sb_currency_picker"][0]
    curr_sel.set_value("INR")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["app_curr"] == "INR"
    roi_html = "\n".join(m.value for m in at.markdown)
    assert "DB STATUS (INR)" in roi_html
    assert "Total Revenue (INR)" in roi_html
    assert "₹" in roi_html

    # Confirm INR propagates cleanly to Enterprise Dataset and My Activity too
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📂 Enterprise Dataset")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    ds_html = "\n".join(m.value for m in at.markdown)
    assert "Total Recovery (INR)" in ds_html

    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📋 My Activity")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    act_html = "\n".join(m.value for m in at.markdown)
    assert "Tracked Recovery (INR)" in act_html or "Sample Yield Value (2K · INR)" in act_html

    # Verify full-app Language switcher works (Hindi + RTL/Country sync) across UI & Sidebar
    lang_sel = [s for s in at.selectbox if s.key == "sb_language_picker"][0]
    lang_sel.set_value("hi")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["app_lang"] == "hi"
    hi_html = "\n".join(m.value for m in at.markdown)
    assert "मेरी गतिविधि" in hi_html

    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    assert "♻️ रिकवरी सलाहकार" in nav_radio.options
    nav_radio.set_value("♻️ रिकवरी सलाहकार")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    rec_hi_html = "\n".join(m.value for m in at.markdown)
    assert "रिकवरी सलाहकार" in rec_hi_html

    # Verify Country change cleanly updates BOTH Language and Currency without reverting!
    ctry_sel = [s for s in at.selectbox if s.key == "sb_country_picker"][0]
    ctry_sel.set_value("United Kingdom")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["app_lang"] == "en"
    assert at.session_state["app_curr"] == "GBP"
    gbp_html = "\n".join(m.value for m in at.markdown)
    assert "Value (GBP)" in gbp_html and "£" in gbp_html


def test_expanded_db_comparison_canonical_conversion_and_express_metals():
    import sqlite3
    from app.auto_ml_pipeline import convert_to_canonical_csv_and_zip
    from src.device_specs_engine import FLAGSHIP_CATALOG, get_deep_device_specs

    assert len(FLAGSHIP_CATALOG) >= 12
    db_p = os.path.join(PROJECT_ROOT, "data", "ewaste_enterprise.db")
    conn = sqlite3.connect(db_p)
    mobo_cnt = conn.execute("SELECT COUNT(*) FROM motherboard_hardware_catalog").fetchone()[0]
    mat_cnt = conn.execute("SELECT COUNT(*) FROM material_prices").fetchone()[0]
    conn.close()
    assert mobo_cnt >= 120
    assert mat_cnt >= 20

    # Verify DB comparison cross-match works on motherboard query
    specs = get_deep_device_specs(filename="asus_rog_strix_b550_f.jpg", api_key="")
    assert specs.get("db_verified_match") and "ASUS" in specs["db_verified_match"]
    assert int(specs.get("comparison_peers_count", 0)) >= 120

    # Verify canonical Stage-0 CSV/ZIP conversion + Express sub-second run
    df_sample = pd.DataFrame({
        "device_category": ["PCBs/Circuit Boards", "Laptops", "Mobile Phones"] * 25,
        "weight_kg": [0.85, 1.9, 0.21] * 25,
        "gold_content_mg": [190.0, 65.0, 32.0] * 25,
        "copper_content_g": [140.0, 55.0, 15.0] * 25,
    })
    pkg = convert_to_canonical_csv_and_zip(df_sample, "test_hw_batch", source_format="JSON")
    assert pkg["csv_bytes"].startswith(b"device_category,weight_kg")
    assert len(pkg["zip_bytes"]) > 100
    assert pkg["conv_ms"] < 2000.0
    res_fast = run_end_to_end_pipeline(pkg["df_norm"], dataset_name="fast_expr", target_col="device_category", express_mode=True)
    assert len(res_fast["train"]["leaderboard"]) == 8
    assert res_fast["duration_s"] < 5.0


def test_database_nav_before_about_green_metals_and_full_hindi_ui():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(PROJECT_ROOT, "app", "streamlit_app.py"), default_timeout=60)
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    [b for b in at.button if b.key == "btn_guest_main"][0].click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # 1. Verify "🗄️ Database" is placed RIGHT BEFORE "ℹ️ About" in sidebar navigation
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    opts = list(nav_radio.options)
    assert "🗄️ Database" in opts and "ℹ️ About" in opts
    assert opts.index("🗄️ Database") == opts.index("ℹ️ About") - 1

    # Verify Dashboard preserves classic gold ECORECLAIM AI box without USN / hero_badge
    dash_html = "\n".join(m.value for m in at.markdown)
    assert "ECORECLAIM AI" in dash_html and "Azhar" in dash_html and "Dr. Nisha S Amin" in dash_html
    assert "ENTERPRISE AI COMMAND TELEMETRY" not in dash_html

    # 2. Click "🗄️ Database" page and execute SQL query cleanly
    nav_radio.set_value("🗄️ Database")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    db_html = "\n".join(m.value for m in at.markdown)
    assert "LIVE SQLITE DATABASE" in db_html
    sql_btn = [b for b in at.button if b.key == "db_page_run_sql"][0]
    sql_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    # 3. Open Upload & Auto-Train Dataset -> confirm Dataset Preview FIRST -> Result SECOND -> Green Metals (kg) FINAL
    nav_radio = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav_radio.set_value("📤 Upload & Auto-Train Dataset")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    src_radio = [r for r in at.radio if r.key == "auto_ds_src_mode"][0]
    src_radio.set_value("⚡ Built-in E-Waste / PCB Dataset")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    load_btn = [b for b in at.button if b.key == "btn_auto_load_builtin"][0]
    load_btn.click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    ds_full_html = "\n".join(m.value for m in at.markdown)
    pos_what = ds_full_html.find("WHAT IS INSIDE YOUR DATASET")
    pos_res = ds_full_html.find("FULL AUTOMATIC PIPELINE RESULTS")
    pos_green = ds_full_html.find("COMPLETE RECOVERED METALS BREAKDOWN")
    assert pos_what != -1 and pos_res != -1 and pos_green != -1
    assert pos_what < pos_res < pos_green
    assert "#00FF7F" in ds_full_html and "Gold (Au)" in ds_full_html and "kg" in ds_full_html

    # 4. Switch Language to Hindi ('hi') and verify full-app translation (Dashboard, Nav, Auto-Train, Recovery)
    lang_sel = [s for s in at.selectbox if s.key == "sb_language_picker"][0]
    lang_sel.set_value("hi")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["app_lang"] == "hi"
    hi_ds_html = "\n".join(m.value for m in at.markdown)
    # Confirm English headings actually translated to Devanagari Hindi AND green color metals kept!
    assert "डेटासेट" in hi_ds_html and "#00FF7F" in hi_ds_html
    assert ("सोना" in hi_ds_html or "गोल्ड" in hi_ds_html or "Gold (Au)" in hi_ds_html)

    nav_hi = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    hi_opts = list(nav_hi.options)
    db_idx = [i for i, o in enumerate(hi_opts) if o.startswith("🗄️")][0]
    ab_idx = [i for i, o in enumerate(hi_opts) if o.startswith("ℹ️")][0]
    assert db_idx == ab_idx - 1

    nav_hi.set_value(hi_opts[0])  # Hindi Command Center / Dashboard
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    hi_home = "\n".join(m.value for m in at.markdown)
    assert "ECORECLAIM AI" in hi_home and "Azhar" in hi_home and "Dr. Nisha S Amin" in hi_home
    assert "डैशबोर्ड" in hi_home and ("वर्गीकरण" in hi_home or "क्लासिफिकेशन" in hi_home)


def test_astra_gpt_pro_voice_assistant_tools_and_ui():
    from streamlit.testing.v1 import AppTest
    from src.astra_ai_engine import (
        make_astra_tools,
        clean_text_for_speech,
        _ensure_wav_bytes,
        run_astra_turn,
        analyze_chat_attachment,
    )

    db_p = os.path.join(PROJECT_ROOT, "data", "ewaste_enterprise.db")
    tlist, tmap = make_astra_tools(db_p, curr_code="INR", curr_sym="₹", curr_rate=86.5, inr_rate=86.5)
    assert len(tlist) == 7

    rates_txt = tmap["get_live_metal_rates"]()
    assert "Gold" in rates_txt and "₹" in rates_txt
    db_txt = tmap["get_database_overview"]()
    assert "50,000" in db_txt and "130" in db_txt
    hw_txt = tmap["search_hardware_catalog"]("ASUS")
    assert "ASUS" in hw_txt
    cen_txt = tmap["search_recycling_centers"]("Bengaluru")
    assert "Bengaluru" in cen_txt or "Verified" in cen_txt
    roi_txt = tmap["estimate_ewaste_roi"]("Laptops", 20, 12)
    assert "Laptops" in roi_txt and "₹" in roi_txt
    safe_txt = tmap["check_safety_and_regulation"]("CPCB")
    assert "CPCB" in safe_txt
    pk_txt = tmap["book_doorstep_pickup_order"]("Laptops", "Bengaluru")
    assert "PKP-" in pk_txt

    wav_wrapped = _ensure_wav_bytes(b"\x01\x02" * 500, "audio/L16;rate=24000")
    assert wav_wrapped[:4] == b"RIFF" and len(wav_wrapped) == 1044
    assert "#" not in clean_text_for_speech("## Heading\n**Bold** https://example.com test")

    # Offline tool dispatch verification
    off_turn = run_astra_turn(
        user_text="What is today's gold metal rate?",
        api_key="",
        tools_list=tlist,
        tools_by_name=tmap,
        app_lang="en",
        curr_code="INR",
        curr_sym="₹",
        curr_rate=86.5,
    )
    assert "get_live_metal_rates" in off_turn["tools_used"] and "Gold" in off_turn["reply"]

    # CSV attachment analysis inside chat
    csv_att = analyze_chat_attachment(
        file_name="batch_test.csv",
        file_bytes=b"device_category,weight_kg\nLaptops,2.1\nMobile Phones,0.2\n",
        api_key="",
        app_lang="en",
        curr_code="USD",
        curr_rate=1.0,
        fmt_money_fn=lambda v: f"${v:,.2f}",
        extract_video_fn=lambda *a, **kw: {},
        deep_specs_fn=lambda *a, **kw: {},
    )
    assert csv_att["kind"] == "dataset" and "2" in csv_att["reply"]

    # Live Streamlit AppTest check on 💬 AI Assistant (Voice controls + Quick Actions + Hindi)
    at = AppTest.from_file(os.path.join(PROJECT_ROOT, "app", "streamlit_app.py"), default_timeout=60)
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    [b for b in at.button if b.key == "btn_guest_main"][0].click()
    at.run()
    assert len(at.exception) == 0

    nav = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav.set_value("💬 AI Assistant")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])

    assert len([t for t in at.toggle if t.key == "astra_voice_autospeak"]) == 1
    assert len([s for s in at.selectbox if s.key == "astra_voice_persona"]) == 1
    assert len([b for b in at.button if b.key == "astra_qa_db"]) == 1

    # Turn off auto-speak for fast offline/unit assertion cleanly, then trigger DB tool quick action
    [t for t in at.toggle if t.key == "astra_voice_autospeak"][0].set_value(False)
    [b for b in at.button if b.key == "astra_qa_db"][0].click()
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    chat_md = "\n".join(m.value for m in at.markdown)
    assert "50,000" in chat_md or "130" in chat_md or "SQLite" in chat_md

    # Switch UI language to Hindi inside Voice & AI Assistant
    [s for s in at.selectbox if s.key == "sb_language_picker"][0].set_value("hi")
    at.run()
    assert len(at.exception) == 0, str([e.message for e in at.exception])
    assert at.session_state["app_lang"] == "hi"


def test_mca_presentation_12slides_and_downloads():
    from pptx import Presentation
    from streamlit.testing.v1 import AppTest

    pptx_path = os.path.join(PROJECT_ROOT, "docs", "EcoReclaim_AI_Progress_Presentation_12Slides.pptx")
    assert os.path.exists(pptx_path) and os.path.getsize(pptx_path) > 500_000
    prs = Presentation(pptx_path)
    assert len(prs.slides) == 12

    required_topics = [
        "Title & Introduction",
        "Problem Statement",
        "Objectives",
        "Existing System",
        "Proposed System",
        "Block Diagram",
        "Methodology",
        "Technologies",
        "Database Design",
        "Implementation Details",
        "Screenshots",
        "Current Progress",
        "Expected Outcomes",
        "Thank You",
    ]
    full_text = []
    for idx, slide in enumerate(prs.slides, 1):
        stxt = "\n".join(sh.text for sh in slide.shapes if sh.has_text_frame)
        assert "Azhar Fareed Mulla" in stxt, f"Slide {idx} missing student name"
        assert "Dr. Nisha S. Amin" in stxt, f"Slide {idx} missing guide name"
        full_text.append(stxt)
    joined = "\n".join(full_text)
    for topic in required_topics:
        assert topic in joined, f"Presentation missing required topic: {topic}"
    assert "Three.js" not in joined and "YOLOv8" not in joined and "ResNet50" not in joined and "3D PCB" not in joined

    # Verify in-app PPTX & PDF download buttons render cleanly on Home & About
    at = AppTest.from_file(os.path.join(PROJECT_ROOT, "app", "streamlit_app.py"), default_timeout=45)
    at.run()
    assert len(at.exception) == 0
    guest_btns = [b for b in at.button if "Guest" in b.label]
    if guest_btns:
        guest_btns[0].click()
        at.run()
    assert len(at.exception) == 0
    home_md = "\n".join(m.value for m in at.markdown)
    assert "MCA PROJECT PRESENTATION" in home_md

    nav = [r for r in at.radio if r.key == "nav_radio_selection"][0]
    nav.set_value("ℹ️ About")
    at.run()
    assert len(at.exception) == 0
    about_md = "\n".join(m.value for m in at.markdown)
    assert "MCA PROJECT PRESENTATION" in about_md




