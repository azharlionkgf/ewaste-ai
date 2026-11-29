"""
Material DNA Intelligence AI Module
Analyzes electronic devices and identifies recoverable materials,
material categories and recycling potential.
Part of EcoReclaim AI Enterprise.
"""

import streamlit as st
import pandas as pd
import numpy as np
import os
import json
from datetime import datetime

# ---- Paths ----
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_DIR, "data")

# ---- Import existing Material DB from intelligence engine ----
try:
    from app.intelligence_engine import MATERIAL_DB, COMP_TO_MATERIAL
except ImportError:
    try:
        from intelligence_engine import MATERIAL_DB, COMP_TO_MATERIAL
    except ImportError:
        MATERIAL_DB = {}
        COMP_TO_MATERIAL = {}

# ---- Reference Material Data ----
MATERIAL_CATEGORIES = {
    "Precious Metal": {"icon": "\U0001f947", "color": "#FFD700", "priority": 1},
    "Critical Metal": {"icon": "\U0001f48e", "color": "#00f0ff", "priority": 2},
    "Base Metal": {"icon": "\u2699\ufe0f", "color": "#C0C0C0", "priority": 3},
    "Toxic Metal": {"icon": "\u2620\ufe0f", "color": "#ff0055", "priority": 4},
    "Semiconductor": {"icon": "\U0001f4a0", "color": "#7B68EE", "priority": 5},
    "Polymer": {"icon": "\U0001f4e6", "color": "#8B4513", "priority": 6},
    "Glass": {"icon": "\U0001f4a7", "color": "#87CEEB", "priority": 7},
    "Composite": {"icon": "\U0001f9f1", "color": "#696969", "priority": 8},
    "Non-Metal": {"icon": "\u26ab", "color": "#555555", "priority": 9},
    "Chemical": {"icon": "\u2697\ufe0f", "color": "#FF4500", "priority": 10},
    "Hazardous Chemical": {"icon": "\u26a0\ufe0f", "color": "#FF0000", "priority": 11},
}

# Device type presets for quick analysis
DEVICE_PRESETS = {
    "smartphone": {
        "name": "Smartphone",
        "icon": "\U0001f4f1",
        "typical_weight_g": 180,
        "components": ["battery", "motherboard", "display", "camera", "frame", "back_cover"],
    },
    "laptop": {
        "name": "Laptop Computer",
        "icon": "\U0001f4bb",
        "typical_weight_g": 2000,
        "components": ["battery", "motherboard", "display", "frame", "back_cover"],
    },
    "tablet": {
        "name": "Tablet",
        "icon": "\U0001f4f2",
        "typical_weight_g": 450,
        "components": ["battery", "motherboard", "display", "camera", "frame"],
    },
    "desktop": {
        "name": "Desktop PC",
        "icon": "\U0001f5a5\ufe0f",
        "typical_weight_g": 8000,
        "components": ["motherboard", "frame", "back_cover"],
    },
    "pcb_board": {
        "name": "PCB / Circuit Board",
        "icon": "\U0001f4df",
        "typical_weight_g": 200,
        "components": ["motherboard"],
    },
    "monitor": {
        "name": "Monitor",
        "icon": "\U0001f5b5\ufe0f",
        "typical_weight_g": 4000,
        "components": ["display", "motherboard", "frame", "back_cover"],
    },
}


def load_pricing_data():
    """Load material recovery pricing dataset."""
    csv_path = os.path.join(DATA_DIR, "material_recovery_pricing.csv")
    if os.path.isfile(csv_path):
        try:
            return pd.read_csv(csv_path)
        except Exception:
            pass
    return None


def analyze_device_materials(device_type, components=None):
    """
    Analyze materials for a device type using MATERIAL_DB.
    Returns structured material analysis.
    """
    preset = DEVICE_PRESETS.get(device_type)
    if preset is None:
        preset = DEVICE_PRESETS.get("smartphone")

    comp_list = components or preset.get("components", [])
    typical_weight = preset.get("typical_weight_g", 200)

    all_materials = []
    component_details = []
    safety_warnings = []

    for comp_id in comp_list:
        mat_key = COMP_TO_MATERIAL.get(comp_id, comp_id)
        mat_data = MATERIAL_DB.get(mat_key, MATERIAL_DB.get("default", {}))

        if not mat_data:
            continue

        comp_materials = mat_data.get("materials", [])
        safety_class = mat_data.get("safety_class", "UNKNOWN")
        safety_notes = mat_data.get("safety_notes", [])

        comp_detail = {
            "component": comp_id,
            "material_key": mat_key,
            "safety_class": safety_class,
            "material_count": len(comp_materials),
            "materials": comp_materials,
        }
        component_details.append(comp_detail)

        for mat in comp_materials:
            mat_entry = dict(mat)
            mat_entry["source_component"] = comp_id
            all_materials.append(mat_entry)

        for note in safety_notes:
            if note not in safety_warnings:
                safety_warnings.append(note)

    # Aggregate by material name
    aggregated = {}
    for m in all_materials:
        name = m["name"]
        if name not in aggregated:
            aggregated[name] = {
                "name": name,
                "category": m.get("category", "Unknown"),
                "total_weight_pct": 0,
                "hazardous": m.get("hazardous", False),
                "recoverable": m.get("recoverable", False),
                "price_usd_kg": m.get("price_usd_kg", 0),
                "confidence": m.get("confidence", "LOW"),
                "evidence": [],
                "source_components": [],
            }
        aggregated[name]["total_weight_pct"] += m.get("weight_pct", 0)
        if m.get("evidence"):
            aggregated[name]["evidence"].append(m["evidence"])
        aggregated[name]["source_components"].append(m.get("source_component", ""))
        # Keep highest confidence
        conf_order = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
        if conf_order.get(m.get("confidence", "LOW"), 0) > conf_order.get(aggregated[name]["confidence"], 0):
            aggregated[name]["confidence"] = m["confidence"]

    materials_list = sorted(aggregated.values(), key=lambda x: -x["price_usd_kg"])

    # Calculate recovery value
    total_value = 0
    for m in materials_list:
        if m["recoverable"] and m["price_usd_kg"] > 0:
            est_grams = typical_weight * m["total_weight_pct"] / 100
            est_kg = est_grams / 1000
            total_value += est_kg * m["price_usd_kg"]

    # Category breakdown
    category_breakdown = {}
    for m in materials_list:
        cat = m["category"]
        if cat not in category_breakdown:
            category_breakdown[cat] = {"weight_pct": 0, "count": 0, "hazardous": False}
        category_breakdown[cat]["weight_pct"] += m["total_weight_pct"]
        category_breakdown[cat]["count"] += 1
        if m["hazardous"]:
            category_breakdown[cat]["hazardous"] = True

    return {
        "device_type": device_type,
        "device_name": preset.get("name", device_type),
        "typical_weight_g": typical_weight,
        "components_analyzed": len(comp_list),
        "materials": materials_list,
        "component_details": component_details,
        "category_breakdown": category_breakdown,
        "safety_warnings": safety_warnings,
        "estimated_recovery_value_usd": round(total_value, 2),
        "total_materials_found": len(materials_list),
        "hazardous_count": sum(1 for m in materials_list if m["hazardous"]),
        "recoverable_count": sum(1 for m in materials_list if m["recoverable"]),
    }


def get_pricing_stats(metal_name):
    """Get pricing statistics from dataset for a specific metal."""
    df = load_pricing_data()
    if df is None:
        return None
    filtered = df[df["metal"].str.lower().str.contains(metal_name.lower().split()[0])]
    if filtered.empty:
        return None
    return {
        "avg_price": round(float(filtered["market_price_usd_per_kg"].mean()), 2),
        "avg_content_g": round(float(filtered["content_grams"].mean()), 2),
        "avg_recovery_rate": round(float(filtered["recovery_rate_pct"].mean()), 1),
        "records": len(filtered),
        "methods": filtered["recovery_method"].unique().tolist()[:3],
    }


def generate_material_report(analysis):
    """Generate Material DNA report as markdown."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    a = analysis

    report = "# \U0001f9ec Material DNA Intelligence Report\n\n"
    report += "**Generated:** " + ts + "\n"
    report += "**Device:** " + a["device_name"] + "\n"
    report += "**Typical Weight:** " + str(a["typical_weight_g"]) + "g\n"
    report += "**Components Analyzed:** " + str(a["components_analyzed"]) + "\n"
    report += "**Materials Identified:** " + str(a["total_materials_found"]) + "\n"
    report += "**Hazardous Materials:** " + str(a["hazardous_count"]) + "\n"
    report += "**Estimated Recovery Value:** $" + str(a["estimated_recovery_value_usd"]) + "\n\n"

    report += "> **\u26a0\ufe0f DISCLAIMER:** Material compositions are based on industry reference\n"
    report += "> data and verified sources (USGS, IEC standards). Actual composition varies\n"
    report += "> by manufacturer, model year and specific design. Quantities shown are\n"
    report += "> estimates based on typical weight for this device category.\n\n---\n\n"

    report += "## Material Breakdown\n\n"
    report += "| Material | Category | Weight % | Hazardous | Recoverable | Price (USD/kg) | Confidence |\n"
    report += "|----------|----------|----------|-----------|-------------|---------------|------------|\n"
    for m in a["materials"]:
        haz = "\u26a0\ufe0f Yes" if m["hazardous"] else "\u2705 No"
        rec = "\u2705 Yes" if m["recoverable"] else "\u274c No"
        price = "${:.2f}".format(m["price_usd_kg"]) if m["price_usd_kg"] > 0 else "-"
        report += "| " + m["name"] + " | " + m["category"] + " | " + str(round(m["total_weight_pct"], 2))
        report += "% | " + haz + " | " + rec + " | " + price + " | " + m["confidence"] + " |\n"

    report += "\n---\n\n## Category Summary\n\n"
    for cat, info in sorted(a["category_breakdown"].items(), key=lambda x: -x[1]["weight_pct"]):
        haz_note = " \u26a0\ufe0f" if info["hazardous"] else ""
        report += "- **" + cat + ":** " + str(round(info["weight_pct"], 1)) + "% (" + str(info["count"]) + " materials)" + haz_note + "\n"

    if a["safety_warnings"]:
        report += "\n---\n\n## Safety Warnings\n\n"
        for w in a["safety_warnings"]:
            report += "- \u26a0\ufe0f " + w + "\n"

    report += "\n---\n\n## Evidence Sources\n\n"
    for m in a["materials"]:
        if m["evidence"]:
            report += "- **" + m["name"] + ":** " + "; ".join(m["evidence"]) + "\n"

    report += "\n---\n\n*Generated by EcoReclaim AI Enterprise \u2014 Material DNA Intelligence*\n"
    return report


def render_material_dna():
    """Main Streamlit render function for Material DNA Intelligence."""

    # ---- CSS ----
    st.markdown("""<style>
    .md-header{background:linear-gradient(135deg,rgba(10,25,45,.95),rgba(6,14,26,.95));
    border:1px solid #00f0ff;border-radius:12px;padding:20px 24px;margin-bottom:20px;
    box-shadow:0 0 30px rgba(0,240,255,.15)}
    .md-title{font-size:2rem;font-weight:800;background:linear-gradient(135deg,#FFD700,#00f0ff);
    -webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:0}
    .md-sub{color:#94a3b8;font-size:.85rem;margin-top:4px}
    .md-card{background:rgba(10,20,35,.9);border:1px solid rgba(0,240,255,.15);
    border-radius:10px;padding:16px;margin-bottom:12px}
    .md-stat{display:inline-block;background:rgba(0,240,255,.08);border:1px solid rgba(0,240,255,.3);
    color:#00f0ff;font-size:.75rem;font-weight:600;padding:4px 12px;border-radius:12px;margin:4px 4px 0 0}
    .md-badge{display:inline-block;font-size:.65rem;font-weight:700;padding:2px 8px;
    border-radius:10px;letter-spacing:.5px;margin:2px}
    .md-high{background:rgba(0,255,127,.12);border:1px solid #00ff7f;color:#00ff7f}
    .md-med{background:rgba(255,215,0,.12);border:1px solid #ffd700;color:#ffd700}
    .md-low{background:rgba(255,99,71,.12);border:1px solid #ff6347;color:#ff6347}
    .md-haz{background:rgba(255,0,85,.12);border:1px solid #ff0055;color:#ff0055}
    .md-val{font-size:1.8rem;font-weight:800;color:#FFD700}
    </style>""", unsafe_allow_html=True)

    # ---- Header ----
    st.markdown("""<div class="md-header">
    <div class="md-title">\U0001f9ec MATERIAL DNA INTELLIGENCE</div>
    <div class="md-sub">AI-powered material composition analysis for electronic device recycling</div>
    </div>""", unsafe_allow_html=True)

    # ---- Tabs ----
    tab_analyze, tab_dashboard, tab_pricing, tab_report = st.tabs([
        "\U0001f50d Analyze Device",
        "\U0001f4ca Material Dashboard",
        "\U0001f4b0 Market Pricing",
        "\U0001f4cb Report"
    ])

    with tab_analyze:
        st.markdown('<div class="md-card">', unsafe_allow_html=True)
        st.markdown("### \U0001f4f1 Select Device Type")

        cols = st.columns(3)
        for i, (dev_id, dev_info) in enumerate(DEVICE_PRESETS.items()):
            with cols[i % 3]:
                st.markdown(
                    '<div class="md-card" style="text-align:center;padding:12px">'
                    '<div style="font-size:1.5rem">' + dev_info["icon"] + '</div>'
                    '<div style="font-size:.85rem;font-weight:700;color:#f8fafc">' + dev_info["name"] + '</div>'
                    '<div style="font-size:.65rem;color:#94a3b8">' + str(dev_info["typical_weight_g"]) + 'g typical</div>'
                    '<div style="font-size:.6rem;color:#00f0ff">' + str(len(dev_info["components"])) + ' components</div>'
                    '</div>', unsafe_allow_html=True
                )

        device_type = st.selectbox(
            "Choose device type for analysis",
            list(DEVICE_PRESETS.keys()),
            format_func=lambda x: DEVICE_PRESETS[x]["icon"] + " " + DEVICE_PRESETS[x]["name"],
            key="md_device"
        )

        if st.button("\U0001f9ec Analyze Material DNA", type="primary", use_container_width=True):
            with st.spinner("\U0001f916 Analyzing material composition..."):
                analysis = analyze_device_materials(device_type)
                st.session_state["md_analysis"] = analysis
                st.session_state["md_done"] = True

            st.success("\u2705 Material analysis complete! Found " + str(analysis["total_materials_found"]) + " materials.")
            st.info("\U0001f449 Switch to **Material Dashboard** tab for detailed results.")

        st.markdown('</div>', unsafe_allow_html=True)

        # Quick info about material DB
        st.markdown("### \U0001f4da Material Intelligence Database")
        st.markdown(
            '<span class="md-stat">\U0001f4ca ' + str(len(MATERIAL_DB)) + ' component profiles</span>'
            '<span class="md-stat">\U0001f517 ' + str(len(COMP_TO_MATERIAL)) + ' component mappings</span>'
            '<span class="md-stat">\U0001f4b0 Industry pricing data</span>'
            '<span class="md-stat">\U0001f4dc USGS / IEC verified sources</span>',
            unsafe_allow_html=True
        )

    with tab_dashboard:
        if not st.session_state.get("md_done"):
            st.info("\U0001f50d Select a device in the **Analyze Device** tab first.")
            return

        a = st.session_state["md_analysis"]

        # ---- Stats Bar ----
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown('<div class="md-card" style="text-align:center">'
                '<div style="font-size:.7rem;color:#94a3b8">MATERIALS FOUND</div>'
                '<div style="font-size:1.5rem;font-weight:800;color:#00f0ff">' + str(a["total_materials_found"]) + '</div>'
                '</div>', unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="md-card" style="text-align:center">'
                '<div style="font-size:.7rem;color:#94a3b8">EST. RECOVERY VALUE</div>'
                '<div class="md-val">$' + str(a["estimated_recovery_value_usd"]) + '</div>'
                '</div>', unsafe_allow_html=True)
        with c3:
            st.markdown('<div class="md-card" style="text-align:center">'
                '<div style="font-size:.7rem;color:#94a3b8">HAZARDOUS</div>'
                '<div style="font-size:1.5rem;font-weight:800;color:#ff0055">' + str(a["hazardous_count"]) + '</div>'
                '</div>', unsafe_allow_html=True)
        with c4:
            st.markdown('<div class="md-card" style="text-align:center">'
                '<div style="font-size:.7rem;color:#94a3b8">RECOVERABLE</div>'
                '<div style="font-size:1.5rem;font-weight:800;color:#00ff7f">' + str(a["recoverable_count"]) + '</div>'
                '</div>', unsafe_allow_html=True)

        st.markdown("---")

        # ---- Material Composition Chart (bar) ----
        st.markdown("### \U0001f4ca Material Composition")
        mat_df = pd.DataFrame([
            {"Material": m["name"], "Weight %": m["total_weight_pct"],
             "Category": m["category"], "Value (USD/kg)": m["price_usd_kg"]}
            for m in a["materials"] if m["total_weight_pct"] > 0.001
        ])
        if not mat_df.empty:
            st.bar_chart(mat_df.set_index("Material")["Weight %"])

        # ---- Category Breakdown ----
        st.markdown("### \U0001f3f7\ufe0f Category Breakdown")
        cat_cols = st.columns(3)
        for i, (cat, info) in enumerate(sorted(a["category_breakdown"].items(), key=lambda x: -x[1]["weight_pct"])):
            cat_meta = MATERIAL_CATEGORIES.get(cat, {"icon": "\u2753", "color": "#888"})
            with cat_cols[i % 3]:
                haz_badge = ' <span class="md-badge md-haz">\u26a0\ufe0f HAZ</span>' if info["hazardous"] else ""
                st.markdown(
                    '<div class="md-card">'
                    '<div style="font-size:.8rem;font-weight:700;color:' + cat_meta["color"] + '">'
                    + cat_meta["icon"] + ' ' + cat + haz_badge + '</div>'
                    '<div style="font-size:1.2rem;font-weight:800;color:#f8fafc">'
                    + str(round(info["weight_pct"], 1)) + '%</div>'
                    '<div style="font-size:.65rem;color:#94a3b8">'
                    + str(info["count"]) + ' materials</div></div>', unsafe_allow_html=True
                )

        st.markdown("---")

        # ---- Material Detail Cards ----
        st.markdown("### \U0001f9e9 Material Details")

        conf_filter = st.multiselect("Filter by confidence",
            ["HIGH", "MEDIUM", "LOW"], default=["HIGH", "MEDIUM", "LOW"], key="md_conf_filter")

        for m in a["materials"]:
            if m["confidence"] not in conf_filter:
                continue

            conf_class = {"HIGH": "md-high", "MEDIUM": "md-med", "LOW": "md-low"}.get(m["confidence"], "md-low")
            haz_str = '<span class="md-badge md-haz">\u26a0\ufe0f HAZARDOUS</span>' if m["hazardous"] else ""
            rec_str = "\u2705 Recoverable" if m["recoverable"] else "\u274c Not recoverable"
            price_str = "${:.2f}/kg".format(m["price_usd_kg"]) if m["price_usd_kg"] > 0 else "No market value"

            # Estimated quantity
            est_g = a["typical_weight_g"] * m["total_weight_pct"] / 100
            est_str = "{:.2f}g (estimated)".format(est_g) if est_g > 0.001 else "<0.01g"

            cat_meta = MATERIAL_CATEGORIES.get(m["category"], {"icon": "\u2753", "color": "#888"})

            with st.expander(cat_meta["icon"] + " " + m["name"] + " \u2014 " + m["category"] +
                             " (" + m["confidence"] + ")", expanded=False):
                ec1, ec2 = st.columns([1, 1])
                with ec1:
                    st.markdown("**Category:** " + m["category"])
                    st.markdown("**Weight %:** " + str(round(m["total_weight_pct"], 3)) + "%")
                    st.markdown("**Est. Quantity:** " + est_str)
                    st.markdown("**Market Price:** " + price_str)
                    st.markdown("**Recovery:** " + rec_str)
                with ec2:
                    st.markdown('<span class="md-badge ' + conf_class + '">' + m["confidence"] + ' CONFIDENCE</span> '
                                + haz_str, unsafe_allow_html=True)
                    st.markdown("**Source Components:** " + ", ".join(set(m["source_components"])))
                    if m["evidence"]:
                        st.markdown("**Evidence:** " + "; ".join(m["evidence"]))

                    # Pricing data from dataset
                    pricing = get_pricing_stats(m["name"])
                    if pricing:
                        st.markdown("---")
                        st.markdown("**\U0001f4b0 Dataset Pricing (" + str(pricing["records"]) + " records):**")
                        st.markdown("- Avg Price: ${:.2f}/kg".format(pricing["avg_price"]))
                        st.markdown("- Avg Content: {:.1f}g".format(pricing["avg_content_g"]))
                        st.markdown("- Avg Recovery: {:.0f}%".format(pricing["avg_recovery_rate"]))
                        st.markdown("- Methods: " + ", ".join(pricing["methods"]))

        # ---- Safety Warnings ----
        if a["safety_warnings"]:
            st.markdown("---")
            st.markdown("### \u26a0\ufe0f Safety Warnings")
            for w in a["safety_warnings"]:
                st.warning("\u26a0\ufe0f " + w)

    with tab_pricing:
        st.markdown("### \U0001f4b0 Material Recovery Market Pricing")
        df = load_pricing_data()
        if df is not None:
            st.markdown(
                '<span class="md-stat">\U0001f4ca ' + str(len(df)) + ' pricing records</span>'
                '<span class="md-stat">\U0001f4b0 ' + str(df["metal"].nunique()) + ' metals tracked</span>'
                '<span class="md-stat">\U0001f4f1 ' + str(df["device_type"].nunique()) + ' device types</span>',
                unsafe_allow_html=True
            )
            st.markdown("---")

            # Metal price summary
            metal_summary = df.groupby("metal").agg(
                avg_price=("market_price_usd_per_kg", "mean"),
                avg_content=("content_grams", "mean"),
                avg_recovery=("recovery_rate_pct", "mean"),
                records=("record_id", "count")
            ).round(2).sort_values("avg_price", ascending=False)

            st.markdown("#### \U0001f4ca Average Market Prices by Metal")
            st.dataframe(metal_summary, use_container_width=True)

            # Price chart
            st.markdown("#### \U0001f4c8 Price Distribution")
            top_metals = metal_summary.head(10)
            st.bar_chart(top_metals["avg_price"])

            # Device type breakdown
            st.markdown("#### \U0001f4f1 Recovery by Device Type")
            device_summary = df.groupby("device_type").agg(
                avg_recovery=("recovery_rate_pct", "mean"),
                metals_tracked=("metal", "nunique"),
                records=("record_id", "count")
            ).round(1).sort_values("avg_recovery", ascending=False)
            st.dataframe(device_summary, use_container_width=True)

            # Raw data explorer
            with st.expander("\U0001f50d Raw Data Explorer"):
                st.dataframe(df, use_container_width=True)
        else:
            st.warning("\U0001f4c1 Pricing dataset not found at: data/material_recovery_pricing.csv")

    with tab_report:
        if st.session_state.get("md_done"):
            a = st.session_state["md_analysis"]
            report = generate_material_report(a)
            st.markdown(report)

            st.download_button(
                label="\U0001f4e5 Download Report (Markdown)",
                data=report,
                file_name="material_dna_report_" + a["device_type"] + ".md",
                mime="text/markdown",
                use_container_width=True
            )

            # JSON export
            export = dict(a)
            export["timestamp"] = datetime.now().isoformat()
            export["disclaimer"] = "Material compositions are reference estimates, not exact measurements."
            st.download_button(
                label="\U0001f4e5 Export Analysis (JSON)",
                data=json.dumps(export, indent=2, default=str),
                file_name="material_dna_" + a["device_type"] + ".json",
                mime="application/json",
                use_container_width=True
            )
        else:
            st.info("\U0001f50d Run a device analysis first to generate the report.")
