"""
Environmental Impact & Carbon Intelligence AI
EcoReclaim AI Enterprise — Task 21

Estimates environmental impact of e-waste collection, reuse,
refurbishment and recycling using verified dataset values.
"""

import os, json, pathlib, hashlib
from datetime import datetime

import pandas as pd
import numpy as np

# ── paths ────────────────────────────────────────────────────────────────
_BASE = pathlib.Path(__file__).resolve().parent.parent
_DEVICE_CSV = _BASE / "data" / "ewaste_dataset_4000.csv"
_PRICING_CSV = _BASE / "data" / "material_recovery_pricing.csv"
_HISTORY_DIR = _BASE / "data" / "environmental"
_HISTORY_DIR.mkdir(parents=True, exist_ok=True)
_HISTORY_FILE = _HISTORY_DIR / "impact_history.json"
_FACTORS_FILE = _HISTORY_DIR / "custom_factors.json"

# ══════════════════════════════════════════════════════════════════════════
# DATA LOADERS
# ══════════════════════════════════════════════════════════════════════════

_device_df = None
_pricing_df = None


def _load_devices():
    global _device_df
    if _device_df is None:
        if _DEVICE_CSV.exists():
            _device_df = pd.read_csv(_DEVICE_CSV)
    return _device_df


def _load_pricing():
    global _pricing_df
    if _pricing_df is None:
        if _PRICING_CSV.exists():
            _pricing_df = pd.read_csv(_PRICING_CSV)
    return _pricing_df


# ══════════════════════════════════════════════════════════════════════════
# DEFAULT ENVIRONMENTAL FACTORS  (from dataset averages, documented)
# ══════════════════════════════════════════════════════════════════════════

def _get_dataset_factors():
    """Derive environmental factors from ewaste_dataset_4000.csv averages."""
    df = _load_devices()
    if df is None or df.empty:
        return {}

    factors = {}
    categories = df["device_category"].dropna().unique()
    for cat in categories:
        sub = df[df["device_category"] == cat]
        factors[cat] = {
            "avg_co2_saved_kg": round(float(sub["co2_saved_kg"].mean()), 3),
            "avg_energy_recovered_kwh": round(float(sub["energy_recovered_kwh"].mean()), 3),
            "avg_weight_grams": round(float(sub["weight_grams"].mean()), 1),
            "avg_recyclable_pct": round(float(sub["recyclable_percentage"].mean()), 1),
            "sample_count": int(len(sub)),
            "source": "ewaste_dataset_4000.csv (dataset average)",
            "factor_date": datetime.now().strftime("%Y-%m-%d"),
        }
    return factors


def get_environmental_factors():
    """Return environmental factors — custom overrides merged with dataset defaults."""
    base = _get_dataset_factors()
    # merge any custom factors
    if _FACTORS_FILE.exists():
        try:
            custom = json.loads(_FACTORS_FILE.read_text(encoding="utf-8"))
            for cat, vals in custom.items():
                if cat in base:
                    base[cat].update(vals)
                else:
                    base[cat] = vals
        except Exception:
            pass
    return base


def save_custom_factors(factors_dict):
    """Save custom environmental factors (authorized user override)."""
    _FACTORS_FILE.write_text(
        json.dumps(factors_dict, indent=2, default=str), encoding="utf-8"
    )


# ══════════════════════════════════════════════════════════════════════════
# SINGLE DEVICE IMPACT
# ══════════════════════════════════════════════════════════════════════════

def calculate_device_impact(uid):
    """
    Calculate environmental impact for a single device by UID.

    Returns dict with:
        - co2_saved_kg, energy_recovered_kwh, recyclable_pct
        - waste_diverted_kg, material_recovery_kg
        - recovery_strategy_comparison
        - data_source, confidence, missing_fields
    """
    df = _load_devices()
    if df is None or df.empty:
        return {"error": "Device dataset not available"}

    row = df[df["uid"] == uid]
    if row.empty:
        return {"error": f"Device {uid} not found"}

    row = row.iloc[0]
    result = {
        "uid": uid,
        "device_category": str(row.get("device_category", "Unknown")),
        "brand": str(row.get("brand", "Unknown")),
        "model": str(row.get("model", "Unknown")),
        "condition": str(row.get("condition", "Unknown")),
        "weight_grams": None,
        "co2_saved_kg": None,
        "energy_recovered_kwh": None,
        "recyclable_percentage": None,
        "waste_diverted_grams": None,
        "material_recovery_grams": {},
        "hazardous_material": None,
        "recycling_method": None,
        "data_source": "ewaste_dataset_4000.csv",
        "confidence": "HIGH",
        "missing_fields": [],
        "calculation_notes": [],
    }

    # ── direct dataset values ──
    weight = row.get("weight_grams")
    if pd.notna(weight) and weight > 0:
        result["weight_grams"] = round(float(weight), 2)
    else:
        result["missing_fields"].append("weight_grams")

    co2 = row.get("co2_saved_kg")
    if pd.notna(co2) and co2 > 0:
        result["co2_saved_kg"] = round(float(co2), 3)
        result["calculation_notes"].append(
            "CO2 saved value sourced directly from dataset record."
        )
    else:
        result["missing_fields"].append("co2_saved_kg")

    energy = row.get("energy_recovered_kwh")
    if pd.notna(energy) and energy > 0:
        result["energy_recovered_kwh"] = round(float(energy), 3)
        result["calculation_notes"].append(
            "Energy recovered value sourced directly from dataset record."
        )
    else:
        result["missing_fields"].append("energy_recovered_kwh")

    recyclable = row.get("recyclable_percentage")
    if pd.notna(recyclable):
        result["recyclable_percentage"] = round(float(recyclable), 1)
    else:
        result["missing_fields"].append("recyclable_percentage")

    # waste diverted
    if result["weight_grams"] and result["recyclable_percentage"]:
        diverted = result["weight_grams"] * (result["recyclable_percentage"] / 100.0)
        result["waste_diverted_grams"] = round(diverted, 2)
        result["calculation_notes"].append(
            "Waste diverted = weight_grams x (recyclable_percentage / 100)."
        )

    # material recovery
    mat_cols = {
        "Gold": ("gold_content_mg", 0.001),      # mg → g
        "Silver": ("silver_content_mg", 0.001),
        "Copper": ("copper_content_g", 1.0),
        "Palladium": ("palladium_mg", 0.001),
        "Lithium": ("lithium_g", 1.0),
        "Cobalt": ("cobalt_g", 1.0),
        "Aluminium": ("aluminum_g", 1.0),
        "Iron/Steel": ("steel_g", 1.0),
    }
    for metal, (col, factor) in mat_cols.items():
        val = row.get(col)
        if pd.notna(val) and float(val) > 0:
            result["material_recovery_grams"][metal] = round(float(val) * factor, 4)

    hazard = row.get("primary_hazardous_material")
    if pd.notna(hazard):
        result["hazardous_material"] = str(hazard)

    method = row.get("recycling_method")
    if pd.notna(method):
        result["recycling_method"] = str(method)

    if result["missing_fields"]:
        result["confidence"] = "MEDIUM" if len(result["missing_fields"]) <= 2 else "LOW"

    return result


# ══════════════════════════════════════════════════════════════════════════
# BATCH IMPACT
# ══════════════════════════════════════════════════════════════════════════

def calculate_batch_impact(uids):
    """
    Aggregate environmental impact for a list of device UIDs.

    Returns dict with totals, averages and per-device breakdown.
    """
    results = []
    for uid in uids:
        r = calculate_device_impact(uid)
        if "error" not in r:
            results.append(r)

    if not results:
        return {"error": "No valid devices found", "device_count": 0}

    total_co2 = sum(r["co2_saved_kg"] or 0 for r in results)
    total_energy = sum(r["energy_recovered_kwh"] or 0 for r in results)
    total_weight = sum(r["weight_grams"] or 0 for r in results)
    total_diverted = sum(r["waste_diverted_grams"] or 0 for r in results)

    # aggregate materials
    all_mats = {}
    for r in results:
        for metal, grams in r.get("material_recovery_grams", {}).items():
            all_mats[metal] = all_mats.get(metal, 0) + grams

    return {
        "device_count": len(results),
        "total_co2_saved_kg": round(total_co2, 3),
        "total_energy_recovered_kwh": round(total_energy, 3),
        "total_weight_grams": round(total_weight, 2),
        "total_waste_diverted_grams": round(total_diverted, 2),
        "total_material_recovery_grams": {k: round(v, 4) for k, v in all_mats.items()},
        "avg_co2_per_device": round(total_co2 / len(results), 3) if results else 0,
        "avg_recyclable_pct": round(
            np.mean([r["recyclable_percentage"] for r in results if r["recyclable_percentage"]]), 1
        ),
        "category_distribution": _count_field(results, "device_category"),
        "condition_distribution": _count_field(results, "condition"),
        "data_source": "ewaste_dataset_4000.csv",
        "calculation_notes": [
            "All CO2 and energy values sourced directly from dataset records.",
            "Waste diverted = weight × (recyclable_percentage / 100) per device.",
            "Material recovery = sum of per-device material columns.",
        ],
    }


def _count_field(results, field):
    counts = {}
    for r in results:
        val = r.get(field, "Unknown")
        counts[val] = counts.get(val, 0) + 1
    return counts


# ══════════════════════════════════════════════════════════════════════════
# CATEGORY STATISTICS
# ══════════════════════════════════════════════════════════════════════════

def get_category_impact_stats():
    """
    Environmental impact statistics grouped by device category.
    Returns dict[category] → stats.
    """
    df = _load_devices()
    if df is None or df.empty:
        return {}

    stats = {}
    for cat in df["device_category"].dropna().unique():
        sub = df[df["device_category"] == cat]
        stats[str(cat)] = {
            "count": int(len(sub)),
            "total_co2_saved_kg": round(float(sub["co2_saved_kg"].sum()), 2),
            "avg_co2_saved_kg": round(float(sub["co2_saved_kg"].mean()), 3),
            "total_energy_kwh": round(float(sub["energy_recovered_kwh"].sum()), 2),
            "avg_energy_kwh": round(float(sub["energy_recovered_kwh"].mean()), 3),
            "avg_weight_grams": round(float(sub["weight_grams"].mean()), 1),
            "avg_recyclable_pct": round(float(sub["recyclable_percentage"].mean()), 1),
            "total_weight_kg": round(float(sub["weight_grams"].sum()) / 1000, 2),
            "source": "ewaste_dataset_4000.csv",
        }
    return stats


# ══════════════════════════════════════════════════════════════════════════
# RECOVERY STRATEGY COMPARISON
# ══════════════════════════════════════════════════════════════════════════

def compare_recovery_strategies(uid):
    """
    Compare environmental impact of different recovery strategies for a device.

    Uses dataset averages for the device's category to estimate impact
    under repair, reuse, refurbishment, and recycling scenarios.

    Assumptions documented in output.
    """
    df = _load_devices()
    if df is None or df.empty:
        return {"error": "Dataset not available"}

    row = df[df["uid"] == uid]
    if row.empty:
        return {"error": f"Device {uid} not found"}

    row = row.iloc[0]
    cat = str(row.get("device_category", "Unknown"))
    weight = float(row.get("weight_grams", 0))
    co2 = float(row.get("co2_saved_kg", 0))
    recyclable = float(row.get("recyclable_percentage", 0))

    if weight <= 0 or co2 <= 0:
        return {
            "uid": uid,
            "error": "NOT ENOUGH DATA — weight or CO2 data missing",
        }

    # ── Strategy multipliers (documented assumptions) ──
    # These are relative impact multipliers based on waste hierarchy principles:
    #   Repair/Reuse > Refurbish > Parts Harvest > Material Recovery > Recycling
    # The base CO2 value from dataset represents the recycling scenario.
    strategies = {
        "Repair & Reuse": {
            "description": "Extend device life — highest environmental benefit",
            "co2_multiplier": 2.5,
            "waste_diversion_pct": 95.0,
            "assumption": "Reuse avoids ~2.5x the CO2 of recycling by extending product life (EPA waste hierarchy).",
        },
        "Refurbishment": {
            "description": "Restore device to working condition with part replacement",
            "co2_multiplier": 2.0,
            "waste_diversion_pct": 90.0,
            "assumption": "Refurbishment avoids ~2x the CO2 of recycling (partial reuse + component reuse).",
        },
        "Parts Harvesting": {
            "description": "Extract reusable components for other devices",
            "co2_multiplier": 1.5,
            "waste_diversion_pct": 70.0,
            "assumption": "Parts harvesting avoids ~1.5x CO2 (component-level reuse).",
        },
        "Material Recovery": {
            "description": "Extract and recover raw materials",
            "co2_multiplier": 1.2,
            "waste_diversion_pct": float(recyclable) if recyclable > 0 else 75.0,
            "assumption": "Material recovery slightly exceeds basic recycling CO2 savings.",
        },
        "Recycling": {
            "description": "Standard recycling process",
            "co2_multiplier": 1.0,
            "waste_diversion_pct": float(recyclable) if recyclable > 0 else 70.0,
            "assumption": "Baseline — CO2 value directly from dataset.",
        },
    }

    comparison = []
    for name, info in strategies.items():
        est_co2 = round(co2 * info["co2_multiplier"], 3)
        est_diverted = round(weight * (info["waste_diversion_pct"] / 100.0), 2)
        comparison.append({
            "strategy": name,
            "description": info["description"],
            "estimated_co2_avoided_kg": est_co2,
            "waste_diversion_pct": info["waste_diversion_pct"],
            "waste_diverted_grams": est_diverted,
            "is_estimate": True,
            "assumption": info["assumption"],
            "baseline_co2_kg": co2,
            "multiplier_used": info["co2_multiplier"],
        })

    return {
        "uid": uid,
        "device_category": cat,
        "weight_grams": weight,
        "baseline_co2_saved_kg": co2,
        "strategies": comparison,
        "methodology": (
            "Strategies ranked by waste hierarchy (EPA). "
            "CO2 estimates = dataset baseline × strategy multiplier. "
            "Multipliers are documented assumptions, NOT measured values. "
            "Baseline CO2 from ewaste_dataset_4000.csv."
        ),
        "data_source": "ewaste_dataset_4000.csv",
    }


# ══════════════════════════════════════════════════════════════════════════
# AGGREGATE STATISTICS
# ══════════════════════════════════════════════════════════════════════════

def get_overall_stats():
    """Return aggregate environmental impact stats from the full dataset."""
    df = _load_devices()
    if df is None or df.empty:
        return {}

    return {
        "total_devices": int(len(df)),
        "total_co2_saved_kg": round(float(df["co2_saved_kg"].sum()), 2),
        "avg_co2_saved_kg": round(float(df["co2_saved_kg"].mean()), 3),
        "total_energy_recovered_kwh": round(float(df["energy_recovered_kwh"].sum()), 2),
        "avg_energy_recovered_kwh": round(float(df["energy_recovered_kwh"].mean()), 3),
        "total_weight_kg": round(float(df["weight_grams"].sum()) / 1000, 2),
        "avg_recyclable_pct": round(float(df["recyclable_percentage"].mean()), 1),
        "total_waste_diverted_kg": round(
            float((df["weight_grams"] * df["recyclable_percentage"] / 100).sum()) / 1000, 2
        ),
        "device_categories": int(df["device_category"].nunique()),
        "recycling_methods": int(df["recycling_method"].nunique()),
        "conditions": df["condition"].dropna().unique().tolist(),
        "co2_range": {
            "min": round(float(df["co2_saved_kg"].min()), 3),
            "max": round(float(df["co2_saved_kg"].max()), 3),
        },
        "energy_range": {
            "min": round(float(df["energy_recovered_kwh"].min()), 3),
            "max": round(float(df["energy_recovered_kwh"].max()), 3),
        },
        "data_source": "ewaste_dataset_4000.csv",
        "record_date": datetime.now().strftime("%Y-%m-%d"),
    }


# ══════════════════════════════════════════════════════════════════════════
# HISTORY
# ══════════════════════════════════════════════════════════════════════════

def save_impact_record(record):
    """Append an impact record to history."""
    history = []
    if _HISTORY_FILE.exists():
        try:
            history = json.loads(_HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            history = []
    record["timestamp"] = datetime.now().isoformat()
    record["record_id"] = hashlib.md5(
        json.dumps(record, default=str).encode()
    ).hexdigest()[:12]
    history.append(record)
    _HISTORY_FILE.write_text(
        json.dumps(history, indent=2, default=str), encoding="utf-8"
    )
    return record["record_id"]


def get_impact_history():
    """Return all saved impact records."""
    if _HISTORY_FILE.exists():
        try:
            return json.loads(_HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


# ══════════════════════════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════════════════════════

def export_impact_data(fmt="csv"):
    """Export category impact stats as CSV or JSON string."""
    stats = get_category_impact_stats()
    if fmt == "json":
        return json.dumps(stats, indent=2, default=str)
    # CSV
    rows = []
    for cat, s in stats.items():
        row = {"category": cat}
        row.update(s)
        rows.append(row)
    if not rows:
        return "NO DATA"
    df = pd.DataFrame(rows)
    return df.to_csv(index=False)


# ══════════════════════════════════════════════════════════════════════════
# STREAMLIT UI
# ══════════════════════════════════════════════════════════════════════════

def render_environmental_impact():
    """Main Streamlit UI for Environmental Impact Intelligence."""
    try:
        import streamlit as st
    except ImportError:
        return

    st.markdown("""
    <style>
    .env-card {
        background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
        border-radius: 12px; padding: 20px; margin: 8px 0;
        border-left: 4px solid #2e7d32;
    }
    .env-metric {
        font-size: 1.8rem; font-weight: 700; color: #1b5e20;
    }
    .env-label {
        font-size: 0.75rem; color: #555; text-transform: uppercase;
        letter-spacing: 1px;
    }
    .env-note {
        background: #fff3e0; padding: 10px 14px; border-radius: 8px;
        font-size: 0.8rem; color: #e65100; margin: 6px 0;
        border-left: 3px solid #ff9800;
    }
    </style>
    """, unsafe_allow_html=True)

    tabs = st.tabs([
        "🌍 Impact Overview",
        "📊 Category Analysis",
        "🔄 Strategy Comparison",
        "📋 Report & Export",
    ])

    # ── TAB 1: Overview ──
    with tabs[0]:
        _render_overview(st)

    # ── TAB 2: Category Analysis ──
    with tabs[1]:
        _render_category_analysis(st)

    # ── TAB 3: Strategy Comparison ──
    with tabs[2]:
        _render_strategy_comparison(st)

    # ── TAB 4: Report & Export ──
    with tabs[3]:
        _render_report(st)


def _render_overview(st):
    """Render the impact overview tab."""
    stats = get_overall_stats()
    if not stats:
        st.error("Environmental data not available.")
        return

    st.markdown("### 🌍 Environmental Impact Overview")
    st.markdown(
        '<div class="env-note">'
        "⚠️ All values sourced from ewaste_dataset_4000.csv. "
        "CO2 and energy values are dataset-recorded, not independently measured."
        "</div>",
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            '<div class="env-card"><div class="env-label">Total CO₂ Saved</div>'
            '<div class="env-metric">'
            + str(stats["total_co2_saved_kg"])
            + " kg</div></div>",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="env-card"><div class="env-label">Energy Recovered</div>'
            '<div class="env-metric">'
            + str(stats["total_energy_recovered_kwh"])
            + " kWh</div></div>",
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            '<div class="env-card"><div class="env-label">Waste Diverted</div>'
            '<div class="env-metric">'
            + str(stats["total_waste_diverted_kg"])
            + " kg</div></div>",
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            '<div class="env-card"><div class="env-label">Total Devices</div>'
            '<div class="env-metric">'
            + str(stats["total_devices"])
            + "</div></div>",
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # Detail metrics
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Avg CO₂ Saved / Device", str(stats["avg_co2_saved_kg"]) + " kg")
        st.metric("Avg Recyclable %", str(stats["avg_recyclable_pct"]) + "%")
        st.metric("Device Categories", str(stats["device_categories"]))
    with col2:
        st.metric("Avg Energy / Device", str(stats["avg_energy_recovered_kwh"]) + " kWh")
        st.metric("Total Weight Processed", str(stats["total_weight_kg"]) + " kg")
        st.metric("Recycling Methods", str(stats["recycling_methods"]))

    st.markdown("---")
    st.markdown("#### 📐 Calculation Methodology")
    st.info(
        "**CO₂ Saved:** Direct value from dataset `co2_saved_kg` column.\n\n"
        "**Energy Recovered:** Direct value from dataset `energy_recovered_kwh` column.\n\n"
        "**Waste Diverted:** `weight_grams × (recyclable_percentage / 100)`.\n\n"
        "**Material Recovery:** Sum of material columns (gold_mg, silver_mg, copper_g, etc.).\n\n"
        "**Source:** ewaste_dataset_4000.csv | **Records:** " + str(stats["total_devices"])
    )


def _render_category_analysis(st):
    """Render category-wise environmental impact analysis."""
    st.markdown("### 📊 Category-wise Environmental Impact")

    cat_stats = get_category_impact_stats()
    if not cat_stats:
        st.error("Category statistics not available.")
        return

    # Summary table
    rows = []
    for cat, s in sorted(cat_stats.items()):
        rows.append({
            "Category": cat,
            "Devices": s["count"],
            "Total CO₂ (kg)": s["total_co2_saved_kg"],
            "Avg CO₂ (kg)": s["avg_co2_saved_kg"],
            "Total Energy (kWh)": s["total_energy_kwh"],
            "Avg Energy (kWh)": s["avg_energy_kwh"],
            "Avg Weight (g)": s["avg_weight_grams"],
            "Avg Recyclable %": s["avg_recyclable_pct"],
            "Total Weight (kg)": s["total_weight_kg"],
        })
    table_df = pd.DataFrame(rows)
    st.dataframe(table_df, use_container_width=True, hide_index=True)

    # Charts
    st.markdown("#### CO₂ Saved by Category")
    chart_df = table_df.set_index("Category")[["Total CO₂ (kg)"]].sort_values(
        "Total CO₂ (kg)", ascending=True
    )
    st.bar_chart(chart_df)

    st.markdown("#### Energy Recovered by Category")
    energy_df = table_df.set_index("Category")[["Total Energy (kWh)"]].sort_values(
        "Total Energy (kWh)", ascending=True
    )
    st.bar_chart(energy_df)

    st.markdown("#### Average Recyclable Percentage")
    recycle_df = table_df.set_index("Category")[["Avg Recyclable %"]].sort_values(
        "Avg Recyclable %", ascending=True
    )
    st.bar_chart(recycle_df)


def _render_strategy_comparison(st):
    """Render recovery strategy environmental comparison."""
    st.markdown("### 🔄 Recovery Strategy Environmental Comparison")

    st.markdown(
        '<div class="env-note">'
        "⚠️ Strategy multipliers are documented assumptions based on waste hierarchy "
        "principles (EPA). They are NOT independently measured values. "
        "Baseline CO₂ is from the dataset."
        "</div>",
        unsafe_allow_html=True,
    )

    df = _load_devices()
    if df is None or df.empty:
        st.error("Device data not available.")
        return

    uids = df["uid"].dropna().unique().tolist()
    selected_uid = st.selectbox("Select Device UID", uids[:200], index=0)

    if st.button("Compare Strategies", type="primary"):
        result = compare_recovery_strategies(selected_uid)
        if "error" in result:
            st.error(result["error"])
            return

        st.markdown(
            "**Device:** " + result["device_category"]
            + " | **Weight:** " + str(result["weight_grams"]) + "g"
            + " | **Baseline CO₂:** " + str(result["baseline_co2_saved_kg"]) + " kg"
        )

        # Table
        strat_rows = []
        for s in result["strategies"]:
            strat_rows.append({
                "Strategy": s["strategy"],
                "Est. CO₂ Avoided (kg)": s["estimated_co2_avoided_kg"],
                "Waste Diversion %": s["waste_diversion_pct"],
                "Waste Diverted (g)": s["waste_diverted_grams"],
                "Multiplier": s["multiplier_used"],
                "Type": "ESTIMATE",
            })
        strat_df = pd.DataFrame(strat_rows)
        st.dataframe(strat_df, use_container_width=True, hide_index=True)

        # Chart
        st.markdown("#### CO₂ Avoided by Strategy")
        chart_d = strat_df.set_index("Strategy")[["Est. CO₂ Avoided (kg)"]]
        st.bar_chart(chart_d)

        # Assumptions
        with st.expander("📐 Assumptions & Methodology"):
            st.markdown(result["methodology"])
            for s in result["strategies"]:
                st.markdown(
                    "- **" + s["strategy"] + ":** " + s["assumption"]
                )


def _render_report(st):
    """Render report & export tab."""
    st.markdown("### 📋 Environmental Impact Report")

    stats = get_overall_stats()
    if not stats:
        st.error("No data available for report.")
        return

    # Report content
    report_lines = [
        "# Environmental Impact Report",
        "",
        "**Generated:** " + datetime.now().strftime("%Y-%m-%d %H:%M"),
        "**Source:** ewaste_dataset_4000.csv",
        "**Total Devices:** " + str(stats["total_devices"]),
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        "| Total CO₂ Saved | " + str(stats["total_co2_saved_kg"]) + " kg |",
        "| Avg CO₂ / Device | " + str(stats["avg_co2_saved_kg"]) + " kg |",
        "| Total Energy Recovered | " + str(stats["total_energy_recovered_kwh"]) + " kWh |",
        "| Avg Energy / Device | " + str(stats["avg_energy_recovered_kwh"]) + " kWh |",
        "| Total Weight Processed | " + str(stats["total_weight_kg"]) + " kg |",
        "| Total Waste Diverted | " + str(stats["total_waste_diverted_kg"]) + " kg |",
        "| Avg Recyclable % | " + str(stats["avg_recyclable_pct"]) + "% |",
        "",
        "## Methodology",
        "",
        "- CO₂ and energy values from dataset records (not independently measured).",
        "- Waste diverted = weight × recyclable percentage.",
        "- Strategy comparisons use documented multiplier assumptions.",
        "- No values are invented or fabricated.",
        "",
        "## Disclaimer",
        "",
        "All environmental impact values are sourced from the project dataset. "
        "They should not be used as certified environmental claims without "
        "independent verification.",
    ]
    report_text = "\n".join(report_lines)

    st.markdown(report_text)

    st.markdown("---")
    st.markdown("#### 📥 Export Options")

    col1, col2, col3 = st.columns(3)
    with col1:
        csv_data = export_impact_data("csv")
        st.download_button(
            "📥 Download CSV",
            data=csv_data,
            file_name="environmental_impact_" + datetime.now().strftime("%Y%m%d") + ".csv",
            mime="text/csv",
        )
    with col2:
        json_data = export_impact_data("json")
        st.download_button(
            "📥 Download JSON",
            data=json_data,
            file_name="environmental_impact_" + datetime.now().strftime("%Y%m%d") + ".json",
            mime="application/json",
        )
    with col3:
        st.download_button(
            "📥 Download Report",
            data=report_text,
            file_name="environmental_report_" + datetime.now().strftime("%Y%m%d") + ".md",
            mime="text/markdown",
        )

    # Impact history
    st.markdown("---")
    st.markdown("#### 📜 Impact History")
    history = get_impact_history()
    if history:
        st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
    else:
        st.info("No impact records saved yet. Records are created when impact assessments are performed.")
