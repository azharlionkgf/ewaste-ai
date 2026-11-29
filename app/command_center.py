"""
Industrial Command Center & Predictive Analytics AI
EcoReclaim AI Enterprise — Task 22

Centralized industrial dashboard combining all E-Waste AI modules
with historical analytics, anomaly detection and data-supported predictions.
"""

import os, json, pathlib
from datetime import datetime

import pandas as pd
import numpy as np

# ── paths ────────────────────────────────────────────────────────────────
_BASE = pathlib.Path(__file__).resolve().parent.parent
_DEVICE_CSV = _BASE / "data" / "ewaste_dataset_4000.csv"
_RECYCLING_CSV = _BASE / "data" / "ewaste_recycling_analytics.csv"
_PRICING_CSV = _BASE / "data" / "material_recovery_pricing.csv"

# ══════════════════════════════════════════════════════════════════════════
# DATA LOADERS
# ══════════════════════════════════════════════════════════════════════════

_device_df = None
_recycling_df = None
_pricing_df = None


def _load_devices():
    global _device_df
    if _device_df is None and _DEVICE_CSV.exists():
        _device_df = pd.read_csv(_DEVICE_CSV)
    return _device_df


def _load_recycling():
    global _recycling_df
    if _recycling_df is None and _RECYCLING_CSV.exists():
        _recycling_df = pd.read_csv(_RECYCLING_CSV)
    return _recycling_df


def _load_pricing():
    global _pricing_df
    if _pricing_df is None and _PRICING_CSV.exists():
        _pricing_df = pd.read_csv(_PRICING_CSV)
    return _pricing_df


# ══════════════════════════════════════════════════════════════════════════
# KPI ENGINE
# ══════════════════════════════════════════════════════════════════════════

def get_kpi_summary():
    """Return key performance indicators from all available datasets."""
    dev = _load_devices()
    rec = _load_recycling()
    pri = _load_pricing()

    kpis = {"data_sources": [], "generated_at": datetime.now().isoformat()}

    # ── Device dataset KPIs ──
    if dev is not None and not dev.empty:
        kpis["data_sources"].append("ewaste_dataset_4000.csv")
        kpis["total_devices_registered"] = int(len(dev))
        kpis["device_categories"] = int(dev["device_category"].nunique())
        kpis["conditions"] = dev["condition"].dropna().unique().tolist()
        kpis["total_weight_kg"] = round(float(dev["weight_grams"].sum()) / 1000, 2)
        kpis["total_co2_saved_kg"] = round(float(dev["co2_saved_kg"].sum()), 2)
        kpis["total_energy_recovered_kwh"] = round(float(dev["energy_recovered_kwh"].sum()), 2)
        kpis["avg_recyclable_pct"] = round(float(dev["recyclable_percentage"].mean()), 1)
        kpis["total_recovery_value_usd"] = round(float(dev["total_recovery_value_usd"].sum()), 2)

        # Material totals
        kpis["total_copper_g"] = round(float(dev["copper_content_g"].sum()), 2)
        kpis["total_gold_mg"] = round(float(dev["gold_content_mg"].sum()), 2)
        kpis["total_silver_mg"] = round(float(dev["silver_content_mg"].sum()), 2)
        kpis["total_lithium_g"] = round(float(dev["lithium_g"].sum()), 2)
        kpis["total_cobalt_g"] = round(float(dev["cobalt_g"].sum()), 2)

        # Category distribution
        kpis["category_distribution"] = (
            dev["device_category"].value_counts().to_dict()
        )
        kpis["condition_distribution"] = (
            dev["condition"].value_counts().to_dict()
        )
    else:
        kpis["total_devices_registered"] = 0

    # ── Recycling analytics KPIs ──
    if rec is not None and not rec.empty:
        kpis["data_sources"].append("ewaste_recycling_analytics.csv")
        kpis["recycling_records"] = int(len(rec))
        kpis["total_input_kg"] = round(float(rec["input_kg"].sum()), 2)
        kpis["total_processed_kg"] = round(float(rec["processed_kg"].sum()), 2)
        kpis["total_waste_kg"] = round(float(rec["waste_kg"].sum()), 2)
        kpis["avg_efficiency_pct"] = round(float(rec["efficiency_pct"].mean()), 1)
        kpis["total_devices_processed"] = int(rec["devices_processed"].sum())
        kpis["total_electricity_kwh"] = round(float(rec["electricity_kwh"].sum()), 2)
        kpis["total_water_liters"] = round(float(rec["water_liters"].sum()), 2)
        kpis["total_hazardous_waste_kg"] = round(float(rec["hazardous_waste_kg"].sum()), 2)
        kpis["total_safety_incidents"] = int(rec["safety_incidents"].sum())
        kpis["facility_cities"] = int(rec["city"].nunique())
        kpis["avg_environmental_score"] = round(float(rec["environmental_score"].mean()), 1)
        kpis["recycling_co2_saved_kg"] = round(float(rec["co2_saved_kg"].sum()), 2)

    # ── Pricing KPIs ──
    if pri is not None and not pri.empty:
        kpis["data_sources"].append("material_recovery_pricing.csv")
        kpis["metals_tracked"] = int(pri["metal"].nunique()) if "metal" in pri.columns else 0
        kpis["pricing_records"] = int(len(pri))

    return kpis


# ══════════════════════════════════════════════════════════════════════════
# HISTORICAL TREND ANALYSIS
# ══════════════════════════════════════════════════════════════════════════

def get_historical_trends():
    """Return time-series trends from recycling analytics."""
    rec = _load_recycling()
    if rec is None or rec.empty:
        return {"error": "Recycling analytics data not available"}

    # Group by year-quarter
    if "year" in rec.columns and "quarter" in rec.columns:
        grouped = rec.groupby(["year", "quarter"]).agg({
            "input_kg": "sum",
            "processed_kg": "sum",
            "waste_kg": "sum",
            "efficiency_pct": "mean",
            "devices_processed": "sum",
            "co2_saved_kg": "sum",
            "electricity_kwh": "sum",
            "water_liters": "sum",
            "safety_incidents": "sum",
            "revenue_inr": "sum",
            "operating_cost_inr": "sum",
            "profit_inr": "sum",
        }).reset_index()

        grouped["period"] = grouped["year"].astype(str) + "-Q" + grouped["quarter"].astype(str)

        trends = []
        for _, row in grouped.iterrows():
            trends.append({
                "period": row["period"],
                "year": int(row["year"]),
                "quarter": int(row["quarter"]),
                "input_kg": round(float(row["input_kg"]), 2),
                "processed_kg": round(float(row["processed_kg"]), 2),
                "waste_kg": round(float(row["waste_kg"]), 2),
                "avg_efficiency_pct": round(float(row["efficiency_pct"]), 1),
                "devices_processed": int(row["devices_processed"]),
                "co2_saved_kg": round(float(row["co2_saved_kg"]), 2),
                "electricity_kwh": round(float(row["electricity_kwh"]), 2),
                "revenue_inr": round(float(row["revenue_inr"]), 2),
                "profit_inr": round(float(row["profit_inr"]), 2),
            })

        return {
            "periods": len(trends),
            "trends": sorted(trends, key=lambda x: (x["year"], x["quarter"])),
            "source": "ewaste_recycling_analytics.csv",
        }
    return {"error": "Year/quarter columns not found"}


# ══════════════════════════════════════════════════════════════════════════
# CATEGORY COMPARISON
# ══════════════════════════════════════════════════════════════════════════

def get_category_comparison():
    """Compare device categories across key metrics."""
    dev = _load_devices()
    if dev is None or dev.empty:
        return {"error": "Device data not available"}

    comparison = []
    for cat in sorted(dev["device_category"].unique()):
        sub = dev[dev["device_category"] == cat]
        comparison.append({
            "category": str(cat),
            "count": int(len(sub)),
            "avg_weight_g": round(float(sub["weight_grams"].mean()), 1),
            "avg_co2_saved": round(float(sub["co2_saved_kg"].mean()), 3),
            "avg_energy_kwh": round(float(sub["energy_recovered_kwh"].mean()), 3),
            "avg_recyclable_pct": round(float(sub["recyclable_percentage"].mean()), 1),
            "avg_recovery_value": round(float(sub["total_recovery_value_usd"].mean()), 2),
            "total_recovery_value": round(float(sub["total_recovery_value_usd"].sum()), 2),
            "total_copper_g": round(float(sub["copper_content_g"].sum()), 2),
        })

    return {
        "categories": len(comparison),
        "data": comparison,
        "source": "ewaste_dataset_4000.csv",
    }


# ══════════════════════════════════════════════════════════════════════════
# FACILITY PERFORMANCE
# ══════════════════════════════════════════════════════════════════════════

def get_facility_performance():
    """Compare facility performance across cities."""
    rec = _load_recycling()
    if rec is None or rec.empty:
        return {"error": "Recycling analytics not available"}

    perf = []
    for city in sorted(rec["city"].unique()):
        sub = rec[rec["city"] == city]
        perf.append({
            "city": str(city),
            "records": int(len(sub)),
            "avg_efficiency_pct": round(float(sub["efficiency_pct"].mean()), 1),
            "total_processed_kg": round(float(sub["processed_kg"].sum()), 2),
            "total_devices": int(sub["devices_processed"].sum()),
            "avg_env_score": round(float(sub["environmental_score"].mean()), 1),
            "total_co2_saved": round(float(sub["co2_saved_kg"].sum()), 2),
            "total_incidents": int(sub["safety_incidents"].sum()),
            "avg_workers": round(float(sub["workers"].mean()), 0),
        })

    return {
        "facilities": len(perf),
        "data": perf,
        "source": "ewaste_recycling_analytics.csv",
    }


# ══════════════════════════════════════════════════════════════════════════
# BOTTLENECK DETECTION
# ══════════════════════════════════════════════════════════════════════════

def detect_bottlenecks():
    """Identify operational bottlenecks from recycling data."""
    rec = _load_recycling()
    if rec is None or rec.empty:
        return {"error": "Data not available"}

    bottlenecks = []

    # 1. Low efficiency facilities (below 1 std dev from mean)
    mean_eff = rec["efficiency_pct"].mean()
    std_eff = rec["efficiency_pct"].std()
    threshold = mean_eff - std_eff
    low_eff = rec[rec["efficiency_pct"] < threshold]
    if len(low_eff) > 0:
        bottlenecks.append({
            "type": "Low Efficiency",
            "description": "Facilities operating below 1 std deviation from mean efficiency",
            "threshold": round(float(threshold), 1),
            "mean_efficiency": round(float(mean_eff), 1),
            "affected_records": int(len(low_eff)),
            "affected_cities": low_eff["city"].unique().tolist(),
            "severity": "MEDIUM",
            "method": "Statistical (mean - 1σ)",
        })

    # 2. High waste ratio
    rec_copy = rec.copy()
    rec_copy["waste_ratio"] = rec_copy["waste_kg"] / rec_copy["input_kg"].replace(0, np.nan)
    mean_wr = rec_copy["waste_ratio"].mean()
    std_wr = rec_copy["waste_ratio"].std()
    high_waste = rec_copy[rec_copy["waste_ratio"] > mean_wr + std_wr]
    if len(high_waste) > 0:
        bottlenecks.append({
            "type": "High Waste Ratio",
            "description": "Facilities with waste ratio above 1 std deviation from mean",
            "threshold": round(float(mean_wr + std_wr), 3),
            "mean_waste_ratio": round(float(mean_wr), 3),
            "affected_records": int(len(high_waste)),
            "severity": "HIGH",
            "method": "Statistical (mean + 1σ)",
        })

    # 3. Capacity utilization
    rec_copy["utilization"] = rec_copy["input_kg"] / rec_copy["capacity_kg"].replace(0, np.nan)
    over_cap = rec_copy[rec_copy["utilization"] > 0.95]
    if len(over_cap) > 0:
        bottlenecks.append({
            "type": "Capacity Overload",
            "description": "Facilities operating above 95% capacity utilization",
            "threshold": 0.95,
            "affected_records": int(len(over_cap)),
            "severity": "HIGH",
            "method": "Threshold (>95% utilization)",
        })

    # 4. Safety incidents
    high_safety = rec[rec["safety_incidents"] > rec["safety_incidents"].mean() + rec["safety_incidents"].std()]
    if len(high_safety) > 0:
        bottlenecks.append({
            "type": "Safety Concern",
            "description": "Facilities with above-average safety incidents",
            "affected_records": int(len(high_safety)),
            "severity": "HIGH",
            "method": "Statistical (mean + 1σ)",
        })

    return {
        "bottlenecks_found": len(bottlenecks),
        "bottlenecks": bottlenecks,
        "total_records_analyzed": int(len(rec)),
        "source": "ewaste_recycling_analytics.csv",
    }


# ══════════════════════════════════════════════════════════════════════════
# ANOMALY DETECTION
# ══════════════════════════════════════════════════════════════════════════

def detect_anomalies():
    """Detect statistical anomalies using Z-score method."""
    rec = _load_recycling()
    if rec is None or rec.empty:
        return {"error": "Data not available"}

    numeric_cols = ["efficiency_pct", "input_kg", "processed_kg", "waste_kg",
                    "co2_saved_kg", "electricity_kwh", "water_liters"]
    anomalies = []

    for col in numeric_cols:
        if col not in rec.columns:
            continue
        series = rec[col].dropna()
        if len(series) < 10:
            continue
        mean = series.mean()
        std = series.std()
        if std == 0:
            continue

        z_scores = ((series - mean) / std).abs()
        outliers = z_scores[z_scores > 2.5]

        if len(outliers) > 0:
            anomalies.append({
                "metric": col,
                "anomaly_count": int(len(outliers)),
                "z_threshold": 2.5,
                "mean": round(float(mean), 2),
                "std": round(float(std), 2),
                "max_z_score": round(float(z_scores.max()), 2),
                "method": "Z-score (|z| > 2.5)",
            })

    return {
        "anomalies_found": len(anomalies),
        "anomalies": anomalies,
        "total_records": int(len(rec)),
        "source": "ewaste_recycling_analytics.csv",
    }


# ══════════════════════════════════════════════════════════════════════════
# PREDICTIVE ANALYTICS
# ══════════════════════════════════════════════════════════════════════════

def get_predictions():
    """
    Generate data-supported predictions using linear trend extrapolation.
    Only predicts when sufficient historical data exists (≥4 periods).
    """
    trends = get_historical_trends()
    if "error" in trends or not trends.get("trends"):
        return {"error": "NOT ENOUGH DATA for predictions"}

    data = trends["trends"]
    if len(data) < 4:
        return {
            "error": "NOT ENOUGH DATA — need at least 4 periods",
            "available_periods": len(data),
        }

    predictions = {}

    metrics = ["input_kg", "processed_kg", "devices_processed", "co2_saved_kg"]
    for metric in metrics:
        values = [d[metric] for d in data if metric in d]
        if len(values) < 4:
            predictions[metric] = {"status": "NOT ENOUGH DATA"}
            continue

        # Simple linear regression
        x = np.arange(len(values), dtype=float)
        y = np.array(values, dtype=float)
        n = len(x)
        sum_x = x.sum()
        sum_y = y.sum()
        sum_xy = (x * y).sum()
        sum_x2 = (x * x).sum()

        denom = n * sum_x2 - sum_x * sum_x
        if denom == 0:
            predictions[metric] = {"status": "NOT ENOUGH DATA — no variance"}
            continue

        slope = (n * sum_xy - sum_x * sum_y) / denom
        intercept = (sum_y - slope * sum_x) / n

        # Predict next period
        next_val = slope * n + intercept
        # R-squared
        y_pred = slope * x + intercept
        ss_res = ((y - y_pred) ** 2).sum()
        ss_tot = ((y - y.mean()) ** 2).sum()
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        trend_dir = "INCREASING" if slope > 0 else "DECREASING" if slope < 0 else "STABLE"

        predictions[metric] = {
            "status": "PREDICTED",
            "type": "ESTIMATE",
            "next_period_estimate": round(float(max(0, next_val)), 2),
            "trend_direction": trend_dir,
            "slope_per_period": round(float(slope), 2),
            "r_squared": round(float(r_squared), 4),
            "confidence": "HIGH" if r_squared > 0.7 else "MEDIUM" if r_squared > 0.4 else "LOW",
            "data_points_used": len(values),
            "method": "Linear regression (OLS)",
            "disclaimer": "Prediction is a statistical estimate, not a guaranteed outcome.",
        }

    return {
        "predictions": predictions,
        "methodology": (
            "Simple linear regression on quarterly aggregated data. "
            "R² indicates how well the trend line fits historical data. "
            "Predictions are estimates and should not be treated as guaranteed outcomes."
        ),
        "source": "ewaste_recycling_analytics.csv",
    }


# ══════════════════════════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════════════════════════

def export_command_center_data(fmt="csv"):
    """Export command center data as CSV or JSON."""
    kpis = get_kpi_summary()
    if fmt == "json":
        return json.dumps(kpis, indent=2, default=str)

    # CSV — flatten KPIs
    rows = []
    for k, v in kpis.items():
        if isinstance(v, (str, int, float)):
            rows.append({"metric": k, "value": v})
        elif isinstance(v, dict):
            for sk, sv in v.items():
                rows.append({"metric": k + "." + str(sk), "value": sv})
    if not rows:
        return "NO DATA"
    return pd.DataFrame(rows).to_csv(index=False)


def generate_report_data():
    """Generate complete command center report data."""
    return {
        "kpis": get_kpi_summary(),
        "trends": get_historical_trends(),
        "categories": get_category_comparison(),
        "facilities": get_facility_performance(),
        "bottlenecks": detect_bottlenecks(),
        "anomalies": detect_anomalies(),
        "predictions": get_predictions(),
        "generated_at": datetime.now().isoformat(),
    }


# ══════════════════════════════════════════════════════════════════════════
# STREAMLIT UI
# ══════════════════════════════════════════════════════════════════════════

def render_command_center():
    """Main Streamlit UI for Industrial Command Center."""
    try:
        import streamlit as st
    except ImportError:
        return

    st.markdown("""
    <style>
    .cmd-card {
        background: linear-gradient(135deg, #1a237e 0%, #283593 100%);
        border-radius: 12px; padding: 18px; margin: 6px 0;
        color: white; text-align: center;
    }
    .cmd-metric {
        font-size: 1.6rem; font-weight: 700; color: #64ffda;
    }
    .cmd-label {
        font-size: 0.7rem; color: #b0bec5; text-transform: uppercase;
        letter-spacing: 1px; margin-top: 4px;
    }
    .cmd-alert {
        background: #fff3e0; padding: 10px 14px; border-radius: 8px;
        font-size: 0.8rem; color: #e65100; margin: 6px 0;
        border-left: 3px solid #ff9800;
    }
    .cmd-ok {
        background: #e8f5e9; padding: 10px 14px; border-radius: 8px;
        font-size: 0.8rem; color: #2e7d32; margin: 6px 0;
        border-left: 3px solid #4caf50;
    }
    </style>
    """, unsafe_allow_html=True)

    tabs = st.tabs([
        "🏭 Command Overview",
        "📈 Trends & Analytics",
        "🔍 Bottlenecks & Anomalies",
        "🔮 Predictions",
        "📋 Report & Export",
    ])

    with tabs[0]:
        _render_overview(st)
    with tabs[1]:
        _render_trends(st)
    with tabs[2]:
        _render_bottlenecks(st)
    with tabs[3]:
        _render_predictions(st)
    with tabs[4]:
        _render_report_tab(st)


def _kpi_card(st, label, value, cols_container=None):
    """Render a single KPI card."""
    html = (
        '<div class="cmd-card"><div class="cmd-metric">'
        + str(value)
        + '</div><div class="cmd-label">'
        + str(label)
        + "</div></div>"
    )
    if cols_container:
        cols_container.markdown(html, unsafe_allow_html=True)
    else:
        st.markdown(html, unsafe_allow_html=True)


def _render_overview(st):
    """Render command center overview."""
    st.markdown("### 🏭 Industrial Command Center")

    kpis = get_kpi_summary()
    if not kpis.get("total_devices_registered"):
        st.error("No data available for command center.")
        return

    st.markdown(
        '<div class="cmd-alert">'
        "📊 All values sourced from project datasets. "
        "Sources: " + ", ".join(kpis.get("data_sources", []))
        + "</div>",
        unsafe_allow_html=True,
    )

    # ── Row 1: Core KPIs ──
    st.markdown("#### Core Metrics")
    c1, c2, c3, c4 = st.columns(4)
    _kpi_card(st, "Devices Registered", "{:,}".format(kpis.get("total_devices_registered", 0)), c1)
    _kpi_card(st, "Device Categories", str(kpis.get("device_categories", 0)), c2)
    _kpi_card(st, "Total Weight (kg)", "{:,.1f}".format(kpis.get("total_weight_kg", 0)), c3)
    _kpi_card(st, "Recovery Value (USD)", "${:,.2f}".format(kpis.get("total_recovery_value_usd", 0)), c4)

    # ── Row 2: Environmental ──
    st.markdown("#### Environmental Impact")
    c1, c2, c3, c4 = st.columns(4)
    _kpi_card(st, "CO₂ Saved (Devices)", "{:,.1f} kg".format(kpis.get("total_co2_saved_kg", 0)), c1)
    _kpi_card(st, "Energy Recovered", "{:,.1f} kWh".format(kpis.get("total_energy_recovered_kwh", 0)), c2)
    _kpi_card(st, "Avg Recyclable %", str(kpis.get("avg_recyclable_pct", 0)) + "%", c3)
    _kpi_card(st, "Metals Tracked", str(kpis.get("metals_tracked", 0)), c4)

    # ── Row 3: Facility KPIs ──
    if kpis.get("recycling_records"):
        st.markdown("#### Facility Operations")
        c1, c2, c3, c4 = st.columns(4)
        _kpi_card(st, "Total Processed (kg)", "{:,.1f}".format(kpis.get("total_processed_kg", 0)), c1)
        _kpi_card(st, "Avg Efficiency", str(kpis.get("avg_efficiency_pct", 0)) + "%", c2)
        _kpi_card(st, "Devices Processed", "{:,}".format(kpis.get("total_devices_processed", 0)), c3)
        _kpi_card(st, "Facility Cities", str(kpis.get("facility_cities", 0)), c4)

        c1, c2, c3, c4 = st.columns(4)
        _kpi_card(st, "Safety Incidents", str(kpis.get("total_safety_incidents", 0)), c1)
        _kpi_card(st, "Hazardous Waste (kg)", "{:,.1f}".format(kpis.get("total_hazardous_waste_kg", 0)), c2)
        _kpi_card(st, "Electricity (kWh)", "{:,.0f}".format(kpis.get("total_electricity_kwh", 0)), c3)
        _kpi_card(st, "Env Score", str(kpis.get("avg_environmental_score", 0)), c4)

    # ── Material Summary ──
    st.markdown("#### Material Recovery Summary")
    mat_data = {
        "Copper": "{:,.1f} g".format(kpis.get("total_copper_g", 0)),
        "Gold": "{:,.1f} mg".format(kpis.get("total_gold_mg", 0)),
        "Silver": "{:,.1f} mg".format(kpis.get("total_silver_mg", 0)),
        "Lithium": "{:,.1f} g".format(kpis.get("total_lithium_g", 0)),
        "Cobalt": "{:,.1f} g".format(kpis.get("total_cobalt_g", 0)),
    }
    mat_df = pd.DataFrame([{"Material": k, "Total": v} for k, v in mat_data.items()])
    st.dataframe(mat_df, use_container_width=True, hide_index=True)

    # ── Category distribution chart ──
    st.markdown("#### Device Category Distribution")
    cat_dist = kpis.get("category_distribution", {})
    if cat_dist:
        cd = pd.DataFrame([{"Category": k, "Count": v} for k, v in cat_dist.items()])
        cd = cd.set_index("Category").sort_values("Count", ascending=True)
        st.bar_chart(cd)

    # ── Condition distribution ──
    st.markdown("#### Device Condition Distribution")
    cond_dist = kpis.get("condition_distribution", {})
    if cond_dist:
        cond_df = pd.DataFrame([{"Condition": k, "Count": v} for k, v in cond_dist.items()])
        cond_df = cond_df.set_index("Condition").sort_values("Count", ascending=True)
        st.bar_chart(cond_df)


def _render_trends(st):
    """Render historical trends and category comparison."""
    st.markdown("### 📈 Historical Trends & Category Comparison")

    tab_a, tab_b, tab_c = st.tabs(["Quarterly Trends", "Category Comparison", "Facility Performance"])

    with tab_a:
        trends = get_historical_trends()
        if "error" in trends:
            st.error(trends["error"])
        else:
            data = trends["trends"]
            df = pd.DataFrame(data).set_index("period")

            st.markdown("#### Processing Volume Over Time")
            st.line_chart(df[["input_kg", "processed_kg"]])

            st.markdown("#### CO₂ Saved Over Time")
            st.line_chart(df[["co2_saved_kg"]])

            st.markdown("#### Devices Processed Over Time")
            st.bar_chart(df[["devices_processed"]])

            st.markdown("#### Efficiency Trend")
            st.line_chart(df[["avg_efficiency_pct"]])

            with st.expander("📊 Raw Trend Data"):
                st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)

    with tab_b:
        comp = get_category_comparison()
        if "error" in comp:
            st.error(comp["error"])
        else:
            comp_df = pd.DataFrame(comp["data"])
            st.dataframe(comp_df, use_container_width=True, hide_index=True)

            st.markdown("#### Recovery Value by Category")
            chart_d = comp_df.set_index("category")[["total_recovery_value"]].sort_values(
                "total_recovery_value", ascending=True
            )
            st.bar_chart(chart_d)

            st.markdown("#### Avg CO₂ Saved by Category")
            co2_d = comp_df.set_index("category")[["avg_co2_saved"]].sort_values(
                "avg_co2_saved", ascending=True
            )
            st.bar_chart(co2_d)

    with tab_c:
        fperf = get_facility_performance()
        if "error" in fperf:
            st.error(fperf["error"])
        else:
            fdf = pd.DataFrame(fperf["data"])
            st.dataframe(fdf, use_container_width=True, hide_index=True)

            st.markdown("#### Efficiency by City")
            eff_d = fdf.set_index("city")[["avg_efficiency_pct"]].sort_values(
                "avg_efficiency_pct", ascending=True
            )
            st.bar_chart(eff_d)


def _render_bottlenecks(st):
    """Render bottleneck detection and anomaly analysis."""
    st.markdown("### 🔍 Bottleneck Detection & Anomaly Analysis")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### ⚠️ Operational Bottlenecks")
        bn = detect_bottlenecks()
        if "error" in bn:
            st.error(bn["error"])
        elif bn["bottlenecks_found"] == 0:
            st.markdown(
                '<div class="cmd-ok">✅ No significant bottlenecks detected.</div>',
                unsafe_allow_html=True,
            )
        else:
            for b in bn["bottlenecks"]:
                sev_color = "#c62828" if b["severity"] == "HIGH" else "#ef6c00"
                st.markdown(
                    '<div class="cmd-alert">'
                    "<b>" + b["type"] + "</b> "
                    "[" + b["severity"] + "]<br>"
                    + b["description"]
                    + "<br><small>Method: " + b["method"]
                    + " | Records: " + str(b["affected_records"])
                    + "</small></div>",
                    unsafe_allow_html=True,
                )

    with col2:
        st.markdown("#### 🔎 Anomaly Detection")
        anom = detect_anomalies()
        if "error" in anom:
            st.error(anom["error"])
        elif anom["anomalies_found"] == 0:
            st.markdown(
                '<div class="cmd-ok">✅ No significant anomalies detected.</div>',
                unsafe_allow_html=True,
            )
        else:
            for a in anom["anomalies"]:
                st.markdown(
                    '<div class="cmd-alert">'
                    "<b>" + a["metric"] + "</b>: "
                    + str(a["anomaly_count"]) + " anomalous records"
                    + "<br><small>Method: " + a["method"]
                    + " | Max Z-score: " + str(a["max_z_score"])
                    + "</small></div>",
                    unsafe_allow_html=True,
                )

    st.markdown("---")
    st.info(
        "**Bottleneck Detection:** Statistical thresholds (mean ± 1σ) and capacity checks.\n\n"
        "**Anomaly Detection:** Z-score method (|z| > 2.5) on numeric metrics.\n\n"
        "Both methods identify records that deviate significantly from the dataset average. "
        "Results should be reviewed by facility operators."
    )


def _render_predictions(st):
    """Render predictive analytics."""
    st.markdown("### 🔮 Predictive Analytics")
    st.markdown(
        '<div class="cmd-alert">'
        "⚠️ All predictions are statistical estimates using linear regression. "
        "They are NOT guaranteed outcomes. Confidence is based on R² fit."
        "</div>",
        unsafe_allow_html=True,
    )

    preds = get_predictions()
    if "error" in preds:
        st.warning(preds["error"])
        return

    for metric, pred in preds.get("predictions", {}).items():
        if pred.get("status") == "NOT ENOUGH DATA":
            st.warning("**" + metric + ":** NOT ENOUGH DATA for prediction")
            continue

        label = metric.replace("_", " ").title()
        conf = pred.get("confidence", "LOW")
        conf_color = "#2e7d32" if conf == "HIGH" else "#ef6c00" if conf == "MEDIUM" else "#c62828"

        st.markdown(
            "**" + label + "** — Next period estimate: **"
            + str(pred["next_period_estimate"]) + "**"
        )
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Trend", pred["trend_direction"])
        c2.metric("R²", str(pred["r_squared"]))
        c3.metric("Confidence", conf)
        c4.metric("Data Points", str(pred["data_points_used"]))
        st.caption(
            "Method: " + pred["method"]
            + " | Slope: " + str(pred["slope_per_period"])
            + " per period"
        )
        st.markdown("---")

    with st.expander("📐 Prediction Methodology"):
        st.markdown(preds.get("methodology", ""))


def _render_report_tab(st):
    """Render report and export tab."""
    st.markdown("### 📋 Industrial Command Center Report")

    kpis = get_kpi_summary()

    report_lines = [
        "# Industrial Command Center Report",
        "",
        "**Generated:** " + datetime.now().strftime("%Y-%m-%d %H:%M"),
        "**Sources:** " + ", ".join(kpis.get("data_sources", [])),
        "",
        "## Key Performance Indicators",
        "",
        "| KPI | Value |",
        "|-----|-------|",
        "| Total Devices Registered | {:,} |".format(kpis.get("total_devices_registered", 0)),
        "| Device Categories | {} |".format(kpis.get("device_categories", 0)),
        "| Total Weight | {:,.1f} kg |".format(kpis.get("total_weight_kg", 0)),
        "| Total CO2 Saved | {:,.1f} kg |".format(kpis.get("total_co2_saved_kg", 0)),
        "| Total Energy Recovered | {:,.1f} kWh |".format(kpis.get("total_energy_recovered_kwh", 0)),
        "| Avg Recyclable % | {}% |".format(kpis.get("avg_recyclable_pct", 0)),
        "| Total Recovery Value | ${:,.2f} |".format(kpis.get("total_recovery_value_usd", 0)),
    ]

    if kpis.get("recycling_records"):
        report_lines.extend([
            "",
            "## Facility Operations",
            "",
            "| KPI | Value |",
            "|-----|-------|",
            "| Recycling Records | {:,} |".format(kpis.get("recycling_records", 0)),
            "| Total Processed | {:,.1f} kg |".format(kpis.get("total_processed_kg", 0)),
            "| Avg Efficiency | {}% |".format(kpis.get("avg_efficiency_pct", 0)),
            "| Devices Processed | {:,} |".format(kpis.get("total_devices_processed", 0)),
            "| Safety Incidents | {} |".format(kpis.get("total_safety_incidents", 0)),
            "| Env Score | {} |".format(kpis.get("avg_environmental_score", 0)),
        ])

    report_lines.extend([
        "",
        "## Disclaimer",
        "",
        "All values sourced from project datasets. Not independently audited.",
    ])

    report_text = "\n".join(report_lines)
    st.markdown(report_text)

    st.markdown("---")
    st.markdown("#### 📥 Export")
    c1, c2, c3 = st.columns(3)
    with c1:
        csv_data = export_command_center_data("csv")
        st.download_button(
            "📥 CSV Export",
            data=csv_data,
            file_name="command_center_" + datetime.now().strftime("%Y%m%d") + ".csv",
            mime="text/csv",
        )
    with c2:
        json_data = export_command_center_data("json")
        st.download_button(
            "📥 JSON Export",
            data=json_data,
            file_name="command_center_" + datetime.now().strftime("%Y%m%d") + ".json",
            mime="application/json",
        )
    with c3:
        st.download_button(
            "📥 Report (MD)",
            data=report_text,
            file_name="command_center_report_" + datetime.now().strftime("%Y%m%d") + ".md",
            mime="text/markdown",
        )
