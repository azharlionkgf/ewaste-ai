"""
+============================================================================+
|           SMART RECYCLING FACILITY OPTIMIZATION AI                          |
|                  EcoReclaim AI Enterprise v7.5                              |
|                                                                             |
|  Inventory · Batch processing · Workflow · Bottleneck analysis              |
|  Student: Azhar Fareed Mulla | USN: 2SA25MC002 | Guide: Dr. Nisha S Amin   |
+============================================================================+
"""

import streamlit as st
import json, os, hashlib
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from collections import OrderedDict, Counter

# --- Paths --------------------------------------------------------------------

_BASE = Path(os.path.dirname(os.path.abspath(__file__))).parent
_DATASET_PATH = _BASE / "data" / "ewaste_dataset_4000.csv"
_RECYCLING_PATH = _BASE / "data" / "ewaste_recycling_analytics.csv"
_PRICING_PATH = _BASE / "data" / "material_recovery_pricing.csv"

# --- Processing Categories ----------------------------------------------------

PROCESSING_STAGES = OrderedDict({
    "inspection": {
        "name": "Inspection & Sorting",
        "icon": "🔍",
        "color": "#00ccff",
        "description": "Visual inspection, testing, classification and sorting.",
        "applies_to": "all",
        "priority": 1,
        "hazard_level": "low",
    },
    "reuse_refurb": {
        "name": "Reuse & Refurbishment",
        "icon": "♻️",
        "color": "#00ff88",
        "description": "Clean, repair and prepare working devices for resale or donation.",
        "applies_to": "working",
        "priority": 2,
        "hazard_level": "low",
    },
    "component_harvest": {
        "name": "Component Harvesting",
        "icon": "🔧",
        "color": "#ffa502",
        "description": "Disassemble and recover usable components (screens, PCBs, RAM, etc.).",
        "applies_to": "repairable",
        "priority": 3,
        "hazard_level": "medium",
    },
    "battery_safe": {
        "name": "Battery-Safe Handling",
        "icon": "🔋",
        "color": "#ff6b6b",
        "description": "Specialized lithium battery removal, storage and safe processing.",
        "applies_to": "battery_devices",
        "priority": 2,
        "hazard_level": "high",
    },
    "mechanical_sep": {
        "name": "Mechanical Separation",
        "icon": "⚙️",
        "color": "#a55eea",
        "description": "Shredding, crushing, magnetic/eddy-current separation of materials.",
        "applies_to": "end_of_life",
        "priority": 4,
        "hazard_level": "medium",
    },
    "material_recovery": {
        "name": "Material Recovery",
        "icon": "💎",
        "color": "#eccc68",
        "description": "Chemical/thermal extraction of precious metals and raw materials.",
        "applies_to": "end_of_life",
        "priority": 5,
        "hazard_level": "high",
    },
    "hazardous_waste": {
        "name": "Authorized Hazardous-Waste Processing",
        "icon": "☣️",
        "color": "#ff4757",
        "description": "Safe containment and certified disposal of toxic/hazardous materials.",
        "applies_to": "hazardous",
        "priority": 2,
        "hazard_level": "critical",
    },
})

# --- Category to processing workflow mapping ----------------------------------

CATEGORY_WORKFLOWS = {
    "Mobile Phone": ["inspection", "battery_safe", "reuse_refurb", "component_harvest",
                     "mechanical_sep", "material_recovery"],
    "Laptop": ["inspection", "battery_safe", "reuse_refurb", "component_harvest",
               "mechanical_sep", "material_recovery"],
    "Tablet": ["inspection", "battery_safe", "reuse_refurb", "component_harvest",
               "mechanical_sep", "material_recovery"],
    "Desktop Computer": ["inspection", "reuse_refurb", "component_harvest",
                         "mechanical_sep", "material_recovery"],
    "Television": ["inspection", "hazardous_waste", "component_harvest",
                   "mechanical_sep", "material_recovery"],
    "Monitor": ["inspection", "hazardous_waste", "component_harvest",
                "mechanical_sep", "material_recovery"],
    "Printer": ["inspection", "reuse_refurb", "component_harvest",
                "mechanical_sep", "material_recovery"],
    "Camera": ["inspection", "battery_safe", "reuse_refurb", "component_harvest",
               "material_recovery"],
    "Gaming Console": ["inspection", "reuse_refurb", "component_harvest",
                       "mechanical_sep", "material_recovery"],
    "Router/Modem": ["inspection", "reuse_refurb", "component_harvest",
                     "mechanical_sep", "material_recovery"],
    "Smartwatch/Wearable": ["inspection", "battery_safe", "reuse_refurb",
                            "component_harvest", "material_recovery"],
    "Washing Machine": ["inspection", "component_harvest", "mechanical_sep",
                        "material_recovery"],
    "Air Conditioner": ["inspection", "hazardous_waste", "component_harvest",
                        "mechanical_sep", "material_recovery"],
    "Refrigerator": ["inspection", "hazardous_waste", "component_harvest",
                     "mechanical_sep", "material_recovery"],
    "Battery Pack": ["inspection", "battery_safe", "material_recovery"],
    "PCB/Circuit Board": ["inspection", "component_harvest", "material_recovery"],
}

# --- Condition routing --------------------------------------------------------

CONDITION_ROUTING = {
    "Working": "reuse_refurb",
    "Cosmetic Damage Only": "reuse_refurb",
    "Minor Fault": "component_harvest",
    "Screen Cracked": "component_harvest",
    "Major Fault": "mechanical_sep",
    "Dead/BER": "mechanical_sep",
    "Water Damaged": "hazardous_waste",
}

# --- Data Loading -------------------------------------------------------------

_cache = {}

def _load_devices():
    if "dev" not in _cache:
        if _DATASET_PATH.exists():
            try:
                _cache["dev"] = pd.read_csv(_DATASET_PATH)
            except Exception:
                _cache["dev"] = None
        else:
            _cache["dev"] = None
    return _cache["dev"]

def _load_facilities():
    if "fac" not in _cache:
        if _RECYCLING_PATH.exists():
            try:
                _cache["fac"] = pd.read_csv(_RECYCLING_PATH)
            except Exception:
                _cache["fac"] = None
        else:
            _cache["fac"] = None
    return _cache["fac"]

def get_device_categories():
    df = _load_devices()
    return sorted(df["device_category"].dropna().unique().tolist()) if df is not None else []

def get_conditions():
    df = _load_devices()
    return sorted(df["condition"].dropna().unique().tolist()) if df is not None else []


# --- Batch Classification Engine ---------------------------------------------

def classify_inventory(inventory):
    """
    Classify a list of inventory items into processing batches.

    Args:
        inventory: list of dicts with keys: category, condition, quantity, weight_kg

    Returns:
        dict with batches, workflow, priorities, bottlenecks
    """
    batches = {}
    total_items = 0
    total_weight = 0
    stage_loads = Counter()
    hazard_items = 0

    for item in inventory:
        cat = item.get("category", "Unknown")
        cond = item.get("condition", "Unknown")
        qty = item.get("quantity", 1)
        wt = item.get("weight_kg", 0)
        total_items += qty
        total_weight += wt * qty

        # Get workflow for this category
        workflow = CATEGORY_WORKFLOWS.get(cat, ["inspection", "mechanical_sep", "material_recovery"])

        # Determine primary routing based on condition
        primary_stage = CONDITION_ROUTING.get(cond, "mechanical_sep")

        # Check if device has hazardous materials
        has_hazard = cat in ("Television", "Air Conditioner", "Refrigerator") or cond == "Water Damaged"
        has_battery = cat in ("Mobile Phone", "Laptop", "Tablet", "Camera",
                              "Smartwatch/Wearable", "Battery Pack")
        if has_hazard:
            hazard_items += qty

        # Build batch key
        batch_key = f"{cat}_{cond}"
        if batch_key not in batches:
            batches[batch_key] = {
                "category": cat,
                "condition": cond,
                "quantity": 0,
                "total_weight_kg": 0,
                "workflow": workflow,
                "primary_stage": primary_stage,
                "has_battery": has_battery,
                "has_hazard": has_hazard,
                "priority": _compute_priority(cat, cond, has_hazard, has_battery),
            }
        batches[batch_key]["quantity"] += qty
        batches[batch_key]["total_weight_kg"] += wt * qty

        # Accumulate stage loads
        for stage in workflow:
            stage_loads[stage] += qty

    # Sort batches by priority
    sorted_batches = sorted(batches.values(), key=lambda b: b["priority"], reverse=True)

    # Identify bottlenecks
    bottlenecks = _identify_bottlenecks(stage_loads, total_items)

    return {
        "batches": sorted_batches,
        "total_items": total_items,
        "total_weight_kg": round(total_weight, 2),
        "hazard_items": hazard_items,
        "stage_loads": dict(stage_loads),
        "bottlenecks": bottlenecks,
        "batch_count": len(sorted_batches),
    }


def _compute_priority(category, condition, has_hazard, has_battery):
    """Compute processing priority (0-100). Higher = process sooner."""
    score = 50

    # Hazardous items get highest priority (safety first)
    if has_hazard:
        score += 30
    if has_battery:
        score += 15

    # Working devices should be processed soon (value preservation)
    if condition in ("Working", "Cosmetic Damage Only"):
        score += 10
    elif condition in ("Water Damaged",):
        score += 20  # Urgent — corrosion risk

    # Large appliances take space
    if category in ("Washing Machine", "Air Conditioner", "Refrigerator"):
        score += 5

    return min(100, score)


def _identify_bottlenecks(stage_loads, total_items):
    """Identify processing stages with disproportionate loads."""
    if total_items == 0:
        return []
    bottlenecks = []
    avg_load = total_items  # Each item passes through ~3-4 stages on average
    for stage_id, load in stage_loads.items():
        stage = PROCESSING_STAGES.get(stage_id, {})
        ratio = load / total_items
        if ratio > 0.8:
            bottlenecks.append({
                "stage": stage.get("name", stage_id),
                "stage_id": stage_id,
                "load": load,
                "ratio": round(ratio, 2),
                "severity": "high" if ratio > 0.95 else "medium",
                "suggestion": _get_bottleneck_suggestion(stage_id, ratio),
            })
    return bottlenecks


def _get_bottleneck_suggestion(stage_id, ratio):
    """Get improvement suggestion for a bottleneck."""
    suggestions = {
        "inspection": "Consider adding a pre-sorting station or automated scanner to reduce inspection queue.",
        "battery_safe": "Ensure dedicated battery handling staff and fire-safe storage are available. Do NOT mix with general processing.",
        "component_harvest": "Add disassembly stations or trained technicians to increase throughput.",
        "mechanical_sep": "Check shredder capacity and maintenance schedule. Consider parallel processing lines.",
        "material_recovery": "Verify chemical/smelting capacity. Batch similar materials for efficient processing.",
        "hazardous_waste": "Ensure certified hazardous waste handlers are available. Never process without proper PPE and containment.",
        "reuse_refurb": "Add testing stations to speed up quality assessment for reusable devices.",
    }
    return suggestions.get(stage_id, "Review stage capacity and staffing levels.")


def get_workflow_for_category(category):
    """Get the recommended processing workflow for a device category."""
    stage_ids = CATEGORY_WORKFLOWS.get(category,
                                        ["inspection", "mechanical_sep", "material_recovery"])
    return [{"stage_id": sid, **PROCESSING_STAGES[sid]} for sid in stage_ids
            if sid in PROCESSING_STAGES]


def get_facility_stats():
    """Get aggregated facility performance statistics from recycling analytics."""
    df = _load_facilities()
    if df is None:
        return None
    stats = {
        "total_records": len(df),
        "facility_types": df["facility_type"].value_counts().to_dict(),
        "avg_efficiency": round(df["efficiency_pct"].mean(), 1),
        "avg_capacity_kg": round(df["capacity_kg"].mean(), 0),
        "avg_workers": round(df["workers"].mean(), 0),
        "total_devices_processed": int(df["devices_processed"].sum()),
        "avg_safety_incidents": round(df["safety_incidents"].mean(), 2),
        "certifications": df["primary_cert"].value_counts().to_dict(),
        "avg_environmental_score": round(df["environmental_score"].mean(), 1),
        "avg_revenue_inr": round(df["revenue_inr"].mean(), 0),
        "avg_profit_inr": round(df["profit_inr"].mean(), 0),
    }
    # Per facility type
    by_type = df.groupby("facility_type").agg({
        "capacity_kg": "mean",
        "efficiency_pct": "mean",
        "devices_processed": "mean",
        "workers": "mean",
        "profit_inr": "mean",
    }).round(1)
    stats["by_type"] = by_type.to_dict("index")
    return stats


def generate_facility_report(classification, facility_stats=None):
    """Generate structured facility optimization report."""
    return {
        "generated_at": datetime.now().isoformat(),
        "inventory_summary": {
            "total_items": classification["total_items"],
            "total_weight_kg": classification["total_weight_kg"],
            "hazard_items": classification["hazard_items"],
            "batch_count": classification["batch_count"],
        },
        "batches": classification["batches"],
        "stage_loads": classification["stage_loads"],
        "bottlenecks": classification["bottlenecks"],
        "facility_stats": facility_stats,
        "methodology": ("Rule-based classification using device category and condition mapping. "
                        "Workflows derived from industry-standard e-waste processing sequences. "
                        "Facility stats from ewaste_recycling_analytics.csv (2,000 records)."),
        "disclaimer": ("Recommendations are based on standard processing workflows. "
                       "Actual facility operations depend on equipment, staffing, certifications "
                       "and local regulations. No processing times or costs are fabricated."),
    }


# --- CSS ----------------------------------------------------------------------

_CSS = """
<style>
.fo-card{background:linear-gradient(135deg,#0a0a0a 0%,#1a1a2e 50%,#0a0a0a 100%);
 border:1px solid rgba(0,255,136,.15);border-radius:12px;padding:24px;margin:12px 0;
 box-shadow:0 4px 24px rgba(0,255,136,.06)}
.fo-stat{text-align:center;padding:16px}
.fo-stat .num{font-size:2.2rem;font-weight:800;background:linear-gradient(135deg,#00ff88,#00ccff);
 -webkit-background-clip:text;-webkit-text-fill-color:transparent;font-family:'Courier New',monospace}
.fo-stat .lbl{font-size:.7rem;letter-spacing:2px;color:#888;margin-top:4px;text-transform:uppercase}
.fo-header{font-size:1.1rem;font-weight:700;color:#00ff88;letter-spacing:1.5px;
 border-bottom:1px solid rgba(0,255,136,.2);padding-bottom:8px;margin-bottom:16px}
.fo-batch{border:1px solid rgba(255,255,255,.1);border-radius:10px;padding:16px;
 margin:8px 0;background:linear-gradient(135deg,#0d0d0d,#1a1a2e)}
.fo-batch-hazard{border-color:rgba(255,71,87,.4);box-shadow:0 0 12px rgba(255,71,87,.1)}
.fo-stage{display:inline-block;padding:4px 12px;border-radius:16px;font-size:.72rem;
 font-weight:700;margin:3px;letter-spacing:.5px}
.fo-flow-arrow{color:#666;margin:0 4px;font-size:.8rem}
.fo-bottleneck{background:rgba(255,71,87,.08);border:1px solid rgba(255,71,87,.3);
 border-radius:8px;padding:12px;margin:6px 0}
</style>
"""


# --- Streamlit UI -------------------------------------------------------------

def render_facility_optimizer():
    """Main render function."""
    st.markdown(_CSS, unsafe_allow_html=True)

    st.markdown("""
    <div class="fo-card">
        <div style="text-align:center">
            <div style="font-size:2.6rem;font-weight:900;
                 background:linear-gradient(135deg,#00ff88,#00ccff,#a55eea);
                 -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                 letter-spacing:3px">&#127981; FACILITY OPTIMIZATION AI</div>
            <div style="color:#888;font-size:.78rem;letter-spacing:2px;margin-top:6px">
                BATCH PROCESSING &middot; WORKFLOW ENGINE &middot; BOTTLENECK ANALYSIS
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    tabs = st.tabs([
        "&#128230; Inventory & Batches",
        "&#128736; Processing Workflows",
        "&#128202; Facility Analytics",
        "&#128203; Report",
    ])

    with tabs[0]:
        _render_inventory()
    with tabs[1]:
        _render_workflows()
    with tabs[2]:
        _render_analytics()
    with tabs[3]:
        _render_report_tab()


def _render_inventory():
    """Inventory input and batch classification."""
    st.markdown('<div class="fo-header">&#128230; INCOMING E-WASTE INVENTORY</div>',
                unsafe_allow_html=True)

    mode = st.radio("Input Mode", ["Quick Entry", "Load from Dataset"], horizontal=True)

    inventory = []

    if mode == "Quick Entry":
        st.info("Add devices to the incoming inventory for processing classification.")

        categories = list(CATEGORY_WORKFLOWS.keys())
        conditions = list(CONDITION_ROUTING.keys())

        # Dynamic entry rows
        n_rows = st.number_input("Number of item types", 1, 20, 3, key="inv_rows")

        for i in range(n_rows):
            c1, c2, c3, c4 = st.columns([3, 3, 2, 2])
            with c1:
                cat = st.selectbox("Category", categories, key=f"cat_{i}")
            with c2:
                cond = st.selectbox("Condition", conditions, key=f"cond_{i}")
            with c3:
                qty = st.number_input("Qty", 1, 1000, 10, key=f"qty_{i}")
            with c4:
                wt = st.number_input("Wt(kg)", 0.1, 500.0, 1.0, key=f"wt_{i}")
            inventory.append({
                "category": cat, "condition": cond,
                "quantity": qty, "weight_kg": wt
            })

        if st.button("&#9881; Classify & Create Batches", use_container_width=True):
            result = classify_inventory(inventory)
            st.session_state["fo_classification"] = result
            st.session_state["fo_inventory"] = inventory

    else:
        df = _load_devices()
        if df is None:
            st.error("Dataset not found.")
            return

        st.info(f"Load a sample from the dataset ({len(df)} device records).")
        sample_n = st.slider("Sample size", 10, 200, 50)

        if st.button("&#128194; Load & Classify Sample", use_container_width=True):
            sample = df.sample(n=min(sample_n, len(df)), random_state=42)
            # Build inventory from sample
            grouped = sample.groupby(["device_category", "condition"]).agg(
                quantity=("uid", "count"),
                avg_weight=("weight_grams", "mean")
            ).reset_index()

            for _, row in grouped.iterrows():
                inventory.append({
                    "category": row["device_category"],
                    "condition": row["condition"],
                    "quantity": int(row["quantity"]),
                    "weight_kg": round(row["avg_weight"] / 1000, 2),
                })

            result = classify_inventory(inventory)
            st.session_state["fo_classification"] = result
            st.session_state["fo_inventory"] = inventory

    # Display classification results
    result = st.session_state.get("fo_classification")
    if result is None:
        return

    # Summary stats
    st.markdown("---")
    sc1, sc2, sc3, sc4 = st.columns(4)
    with sc1:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{result["total_items"]}</div>'
                    f'<div class="lbl">Total Items</div></div></div>',
                    unsafe_allow_html=True)
    with sc2:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{result["total_weight_kg"]:.0f}</div>'
                    f'<div class="lbl">Total Weight (kg)</div></div></div>',
                    unsafe_allow_html=True)
    with sc3:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{result["batch_count"]}</div>'
                    f'<div class="lbl">Batches</div></div></div>',
                    unsafe_allow_html=True)
    with sc4:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{result["hazard_items"]}</div>'
                    f'<div class="lbl">Hazard Items</div></div></div>',
                    unsafe_allow_html=True)

    # Stage load distribution
    st.markdown("---")
    st.markdown('<div class="fo-header">&#128200; STAGE LOAD DISTRIBUTION</div>',
                unsafe_allow_html=True)
    stage_data = []
    for sid, load in sorted(result["stage_loads"].items(),
                            key=lambda x: x[1], reverse=True):
        stage = PROCESSING_STAGES.get(sid, {})
        stage_data.append({
            "Stage": stage.get("name", sid),
            "Items": load,
            "Load %": round(load / max(result["total_items"], 1) * 100, 1),
            "Hazard": stage.get("hazard_level", "N/A"),
        })
    if stage_data:
        st.dataframe(pd.DataFrame(stage_data), use_container_width=True, hide_index=True)

    # Bottlenecks
    if result["bottlenecks"]:
        st.markdown('<div class="fo-header">&#9888;&#65039; BOTTLENECK ANALYSIS</div>',
                    unsafe_allow_html=True)
        for bn in result["bottlenecks"]:
            sev_color = "#ff4757" if bn["severity"] == "high" else "#ffa502"
            st.markdown(f"""
            <div class="fo-bottleneck">
                <div style="font-weight:700;color:{sev_color}">
                    &#9888;&#65039; {bn['stage']} — {bn['load']} items ({bn['ratio']:.0%} of total)
                </div>
                <div style="color:#aaa;font-size:.82rem;margin-top:6px">
                    {bn['suggestion']}
                </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.success("&#9989; No significant bottlenecks detected in current inventory distribution.")

    # Batch details
    st.markdown("---")
    st.markdown('<div class="fo-header">&#128230; PROCESSING BATCHES (Priority Order)</div>',
                unsafe_allow_html=True)

    for batch in result["batches"]:
        card_cls = "fo-batch fo-batch-hazard" if batch["has_hazard"] else "fo-batch"
        pri_color = "#ff4757" if batch["priority"] > 80 else (
            "#ffa502" if batch["priority"] > 60 else "#00ff88")

        # Workflow arrow
        workflow_html = ""
        for j, sid in enumerate(batch["workflow"]):
            stage = PROCESSING_STAGES.get(sid, {})
            bg = "rgba(255,71,87,.2)" if sid == batch["primary_stage"] else "rgba(255,255,255,.05)"
            border = stage.get("color", "#888")
            workflow_html += (f'<span class="fo-stage" style="background:{bg};'
                              f'border:1px solid {border};color:{border}">'
                              f'{stage.get("icon","")} {stage.get("name", sid)}</span>')
            if j < len(batch["workflow"]) - 1:
                workflow_html += '<span class="fo-flow-arrow">&#8594;</span>'

        badges = ""
        if batch["has_battery"]:
            badges += '<span class="fo-stage" style="background:rgba(255,107,107,.15);border:1px solid #ff6b6b;color:#ff6b6b">&#128267; BATTERY</span> '
        if batch["has_hazard"]:
            badges += '<span class="fo-stage" style="background:rgba(255,71,87,.15);border:1px solid #ff4757;color:#ff4757">&#9888;&#65039; HAZARDOUS</span> '

        st.markdown(f"""
        <div class="{card_cls}">
            <div style="display:flex;justify-content:space-between;align-items:center">
                <div>
                    <span style="font-weight:700;color:#00ccff;font-size:1rem">
                        {batch['category']}</span>
                    <span style="color:#888;margin-left:8px">({batch['condition']})</span>
                </div>
                <div>
                    <span style="color:{pri_color};font-weight:800;font-size:1.1rem">
                        P{batch['priority']}</span>
                    <span style="color:#666;font-size:.72rem;margin-left:6px">
                        {batch['quantity']} items &middot;
                        {batch['total_weight_kg']:.1f} kg</span>
                </div>
            </div>
            <div style="margin-top:8px">{badges}</div>
            <div style="margin-top:10px;overflow-x:auto">{workflow_html}</div>
        </div>
        """, unsafe_allow_html=True)


def _render_workflows():
    """Display processing workflows by device category."""
    st.markdown('<div class="fo-header">&#128736; PROCESSING WORKFLOWS BY CATEGORY</div>',
                unsafe_allow_html=True)

    categories = list(CATEGORY_WORKFLOWS.keys())
    sel_cat = st.selectbox("Select Device Category", categories)

    workflow = get_workflow_for_category(sel_cat)
    if not workflow:
        st.warning("No workflow defined for this category.")
        return

    st.markdown(f"**{sel_cat}** — {len(workflow)} processing stages:")

    for i, stage in enumerate(workflow):
        st.markdown(f"""
        <div class="fo-card" style="border-left:4px solid {stage['color']}">
            <div style="display:flex;justify-content:space-between;align-items:center">
                <div>
                    <span style="font-size:1.3rem">{stage['icon']}</span>
                    <span style="font-weight:700;color:{stage['color']};margin-left:8px;
                     font-size:1rem">Stage {i+1}: {stage['name']}</span>
                </div>
                <span class="fo-stage" style="background:rgba(255,255,255,.05);
                 border:1px solid {'#ff4757' if stage['hazard_level'] in ('high','critical') else '#888'};
                 color:{'#ff4757' if stage['hazard_level'] in ('high','critical') else '#888'}">
                 Hazard: {stage['hazard_level'].upper()}</span>
            </div>
            <div style="color:#aaa;font-size:.82rem;margin-top:8px">{stage['description']}</div>
        </div>
        """, unsafe_allow_html=True)

    # Safety warnings for hazardous stages
    hazard_stages = [s for s in workflow if s["hazard_level"] in ("high", "critical")]
    if hazard_stages:
        st.warning("&#9888;&#65039; **SAFETY NOTICE:** This workflow includes high-hazard stages. "
                   "Ensure proper PPE, certifications and trained personnel before processing.")


def _render_analytics():
    """Facility performance analytics from recycling dataset."""
    st.markdown('<div class="fo-header">&#128202; FACILITY PERFORMANCE ANALYTICS</div>',
                unsafe_allow_html=True)

    stats = get_facility_stats()
    if stats is None:
        st.error("Recycling analytics dataset not found.")
        return

    # Summary
    sc1, sc2, sc3, sc4, sc5 = st.columns(5)
    with sc1:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{stats["total_records"]}</div>'
                    f'<div class="lbl">Records</div></div></div>',
                    unsafe_allow_html=True)
    with sc2:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{stats["avg_efficiency"]}%</div>'
                    f'<div class="lbl">Avg Efficiency</div></div></div>',
                    unsafe_allow_html=True)
    with sc3:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{stats["avg_workers"]:.0f}</div>'
                    f'<div class="lbl">Avg Workers</div></div></div>',
                    unsafe_allow_html=True)
    with sc4:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{stats["avg_safety_incidents"]}</div>'
                    f'<div class="lbl">Avg Incidents</div></div></div>',
                    unsafe_allow_html=True)
    with sc5:
        st.markdown(f'<div class="fo-card"><div class="fo-stat">'
                    f'<div class="num">{stats["avg_environmental_score"]}</div>'
                    f'<div class="lbl">Env Score</div></div></div>',
                    unsafe_allow_html=True)

    # Facility type performance
    st.subheader("Performance by Facility Type")
    if stats.get("by_type"):
        ft_df = pd.DataFrame(stats["by_type"]).T
        ft_df.columns = ["Avg Capacity (kg)", "Avg Efficiency %", "Avg Devices",
                         "Avg Workers", "Avg Profit (INR)"]
        st.dataframe(ft_df.round(1), use_container_width=True)

    # Charts
    df = _load_facilities()
    if df is not None:
        st.subheader("Efficiency Distribution by Facility Type")
        eff_data = df.groupby("facility_type")["efficiency_pct"].mean()
        st.bar_chart(eff_data)

        st.subheader("Certifications Distribution")
        cert_data = df["primary_cert"].value_counts()
        st.bar_chart(cert_data)

        st.subheader("Revenue vs Operating Cost (Avg by Type)")
        fin_data = df.groupby("facility_type")[["revenue_inr", "operating_cost_inr"]].mean()
        st.bar_chart(fin_data)

        st.subheader("Material Recovery Performance")
        mat_cols = ["copper_recovered_kg", "gold_recovered_g", "silver_recovered_g",
                    "plastic_recovered_kg", "iron_recovered_kg", "aluminum_recovered_kg"]
        existing_cols = [c for c in mat_cols if c in df.columns]
        if existing_cols:
            mat_avg = df[existing_cols].mean().round(2)
            mat_df = pd.DataFrame({"Material": [c.replace("_recovered_kg", "").replace("_recovered_g", " (g)").replace("_", " ").title()
                                                 for c in existing_cols],
                                   "Avg Recovery": mat_avg.values})
            st.dataframe(mat_df, use_container_width=True, hide_index=True)

    st.caption("*Data from ewaste_recycling_analytics.csv (2,000 facility records).*")


def _render_report_tab():
    """Report generation and export."""
    st.markdown('<div class="fo-header">&#128203; FACILITY OPTIMIZATION REPORT</div>',
                unsafe_allow_html=True)

    result = st.session_state.get("fo_classification")
    if result is None:
        st.info("Create an inventory classification first (Tab 1) to generate a report.")
        return

    stats = get_facility_stats()
    report = generate_facility_report(result, stats)
    st.session_state["fo_report"] = report

    inv = report["inventory_summary"]
    st.markdown(f"""
    <div class="fo-card">
        <div style="text-align:center">
            <div style="font-size:.7rem;letter-spacing:3px;color:#888">
                FACILITY OPTIMIZATION REPORT</div>
            <div style="font-size:1.3rem;font-weight:800;color:#00ff88;margin:8px 0">
                {inv['total_items']} Items &middot; {inv['total_weight_kg']:.0f} kg &middot;
                {inv['batch_count']} Batches</div>
            <div style="color:#aaa;font-size:.78rem">
                Generated: {report['generated_at'][:16]} &middot;
                Hazardous: {inv['hazard_items']} items
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Batch summary table
    st.subheader("Processing Batches")
    batch_rows = []
    for b in report["batches"]:
        batch_rows.append({
            "Category": b["category"],
            "Condition": b["condition"],
            "Qty": b["quantity"],
            "Weight (kg)": round(b["total_weight_kg"], 1),
            "Priority": b["priority"],
            "Primary Stage": PROCESSING_STAGES.get(b["primary_stage"], {}).get("name", b["primary_stage"]),
            "Battery": "Yes" if b["has_battery"] else "No",
            "Hazard": "Yes" if b["has_hazard"] else "No",
        })
    st.dataframe(pd.DataFrame(batch_rows), use_container_width=True, hide_index=True)

    # Stage loads
    st.subheader("Stage Load Summary")
    stage_rows = []
    for sid, load in sorted(report["stage_loads"].items(), key=lambda x: x[1], reverse=True):
        stage = PROCESSING_STAGES.get(sid, {})
        stage_rows.append({
            "Stage": stage.get("name", sid),
            "Items": load,
            "Hazard Level": stage.get("hazard_level", "N/A"),
        })
    st.dataframe(pd.DataFrame(stage_rows), use_container_width=True, hide_index=True)

    # Bottlenecks
    if report["bottlenecks"]:
        st.subheader("Bottlenecks Identified")
        for bn in report["bottlenecks"]:
            st.warning(f"**{bn['stage']}** — {bn['load']} items ({bn['ratio']:.0%}) — {bn['suggestion']}")

    # Methodology
    st.subheader("Methodology")
    st.caption(report["methodology"])
    st.warning(report["disclaimer"])

    # Export
    st.markdown("---")
    report_json = json.dumps(report, indent=2, ensure_ascii=False, default=str)
    st.download_button(
        "Download Report (JSON)",
        report_json,
        file_name=f"facility_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        mime="application/json",
        use_container_width=True,
    )
