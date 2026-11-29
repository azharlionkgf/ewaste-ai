"""
+============================================================================+
|            INTELLIGENT E-WASTE RECOVERY OPTIMIZATION AI                     |
|                   EcoReclaim AI Enterprise v7.5                             |
|                                                                             |
|  Rule-based decision engine · Strategy ranking · Cost analysis              |
|  Student: Azhar Fareed Mulla | USN: 2SA25MC002 | Guide: Dr. Nisha S Amin   |
+============================================================================+
"""

import streamlit as st
import json
import os
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from collections import OrderedDict

# --- Constants ----------------------------------------------------------------

_BASE = Path(os.path.dirname(os.path.abspath(__file__))).parent
_DATASET_PATH = _BASE / "data" / "ewaste_dataset_4000.csv"
_PRICING_PATH = _BASE / "data" / "material_recovery_pricing.csv"
_RECYCLING_PATH = _BASE / "data" / "ewaste_recycling_analytics.csv"

# --- Recovery Strategies Definition -------------------------------------------

STRATEGIES = OrderedDict({
    "repair": {
        "name": "Repair & Return to Service",
        "icon": "wrench",
        "color": "#00ff88",
        "description": "Fix the device and return it to working condition.",
        "best_for": "Working or minor-damage devices with repairable faults.",
        "priority_base": 100,
    },
    "reuse": {
        "name": "Direct Reuse / Resale",
        "icon": "recycle",
        "color": "#00ccff",
        "description": "Clean, test and resell or donate the device as-is.",
        "best_for": "Working devices in good condition.",
        "priority_base": 95,
    },
    "refurbish": {
        "name": "Refurbishment",
        "icon": "tools",
        "color": "#ffa502",
        "description": "Restore the device to like-new condition with component replacement.",
        "best_for": "Devices with moderate wear that can be restored.",
        "priority_base": 85,
    },
    "parts_harvest": {
        "name": "Parts Harvesting",
        "icon": "cpu",
        "color": "#ff6b6b",
        "description": "Disassemble and recover individual usable components.",
        "best_for": "Non-repairable devices with salvageable components.",
        "priority_base": 70,
    },
    "material_recovery": {
        "name": "Material Recovery",
        "icon": "gem",
        "color": "#a55eea",
        "description": "Extract valuable raw materials (gold, silver, copper, etc.).",
        "best_for": "End-of-life devices with valuable material content.",
        "priority_base": 55,
    },
    "recycling": {
        "name": "Safe Recycling & Disposal",
        "icon": "trash-2",
        "color": "#888",
        "description": "Process through certified recycling for safe material separation.",
        "best_for": "Severely damaged or hazardous devices.",
        "priority_base": 40,
    },
})

# --- Condition Scoring --------------------------------------------------------

CONDITION_SCORES = {
    "Working": 1.0,
    "Good": 0.85,
    "Fair": 0.65,
    "Poor": 0.40,
    "Damaged": 0.20,
    "Non-functional": 0.10,
    "Broken": 0.05,
}

# --- Device Category Profiles -------------------------------------------------

DEVICE_PROFILES = {
    "Smartphone": {
        "repair_feasibility": 0.7, "reuse_value": 0.8,
        "refurb_cost_factor": 0.3, "parts_value": 0.6,
        "material_density": 0.5, "hazard_level": 0.3,
        "typical_components": ["Battery", "Display", "PCB", "Camera", "Speaker", "Connector"],
    },
    "Laptop": {
        "repair_feasibility": 0.8, "reuse_value": 0.75,
        "refurb_cost_factor": 0.35, "parts_value": 0.7,
        "material_density": 0.6, "hazard_level": 0.3,
        "typical_components": ["Battery", "Display", "PCB", "Keyboard", "RAM", "Storage", "Fan"],
    },
    "Tablet": {
        "repair_feasibility": 0.6, "reuse_value": 0.7,
        "refurb_cost_factor": 0.3, "parts_value": 0.5,
        "material_density": 0.4, "hazard_level": 0.25,
        "typical_components": ["Battery", "Display", "PCB", "Camera", "Speaker"],
    },
    "Desktop PC": {
        "repair_feasibility": 0.9, "reuse_value": 0.6,
        "refurb_cost_factor": 0.25, "parts_value": 0.8,
        "material_density": 0.7, "hazard_level": 0.2,
        "typical_components": ["PCB", "PSU", "RAM", "Storage", "GPU", "CPU", "Fan", "Case"],
    },
    "Monitor": {
        "repair_feasibility": 0.5, "reuse_value": 0.5,
        "refurb_cost_factor": 0.4, "parts_value": 0.3,
        "material_density": 0.4, "hazard_level": 0.4,
        "typical_components": ["Display Panel", "PCB", "Power Board", "Frame", "Stand"],
    },
    "Printer": {
        "repair_feasibility": 0.6, "reuse_value": 0.4,
        "refurb_cost_factor": 0.5, "parts_value": 0.4,
        "material_density": 0.5, "hazard_level": 0.35,
        "typical_components": ["PCB", "Motor", "Print Head", "Frame", "Toner/Ink"],
    },
    "Television": {
        "repair_feasibility": 0.4, "reuse_value": 0.4,
        "refurb_cost_factor": 0.5, "parts_value": 0.3,
        "material_density": 0.5, "hazard_level": 0.5,
        "typical_components": ["Display Panel", "PCB", "Power Board", "Speaker", "Frame"],
    },
    "Gaming Console": {
        "repair_feasibility": 0.7, "reuse_value": 0.7,
        "refurb_cost_factor": 0.3, "parts_value": 0.6,
        "material_density": 0.5, "hazard_level": 0.2,
        "typical_components": ["PCB", "GPU", "CPU", "Fan", "PSU", "Optical Drive", "Storage"],
    },
    "Washing Machine": {
        "repair_feasibility": 0.7, "reuse_value": 0.5,
        "refurb_cost_factor": 0.4, "parts_value": 0.5,
        "material_density": 0.8, "hazard_level": 0.3,
        "typical_components": ["Motor", "PCB", "Drum", "Pump", "Frame", "Wiring"],
    },
    "Battery Pack": {
        "repair_feasibility": 0.2, "reuse_value": 0.3,
        "refurb_cost_factor": 0.6, "parts_value": 0.3,
        "material_density": 0.9, "hazard_level": 0.8,
        "typical_components": ["Battery Cells", "BMS PCB", "Connector", "Casing"],
    },
    "default": {
        "repair_feasibility": 0.5, "reuse_value": 0.5,
        "refurb_cost_factor": 0.4, "parts_value": 0.4,
        "material_density": 0.5, "hazard_level": 0.3,
        "typical_components": ["PCB", "Frame", "Wiring", "Connector"],
    },
}

# --- Data Loading -------------------------------------------------------------

_dataset_cache = {}

def _load_dataset():
    """Load the main ewaste dataset."""
    if "main" not in _dataset_cache:
        if _DATASET_PATH.exists():
            try:
                _dataset_cache["main"] = pd.read_csv(_DATASET_PATH)
            except Exception:
                _dataset_cache["main"] = None
        else:
            _dataset_cache["main"] = None
    return _dataset_cache["main"]


def _load_pricing():
    """Load material recovery pricing dataset."""
    if "pricing" not in _dataset_cache:
        if _PRICING_PATH.exists():
            try:
                _dataset_cache["pricing"] = pd.read_csv(_PRICING_PATH)
            except Exception:
                _dataset_cache["pricing"] = None
        else:
            _dataset_cache["pricing"] = None
    return _dataset_cache["pricing"]


def _load_recycling():
    """Load recycling analytics dataset."""
    if "recycling" not in _dataset_cache:
        if _RECYCLING_PATH.exists():
            try:
                _dataset_cache["recycling"] = pd.read_csv(_RECYCLING_PATH)
            except Exception:
                _dataset_cache["recycling"] = None
        else:
            _dataset_cache["recycling"] = None
    return _dataset_cache["recycling"]


def get_device_record(uid):
    """Get a specific device record by UID."""
    df = _load_dataset()
    if df is None:
        return None
    matches = df[df["uid"] == uid]
    if len(matches) == 0:
        return None
    return matches.iloc[0].to_dict()


def get_device_categories():
    """Get unique device categories from dataset."""
    df = _load_dataset()
    if df is None:
        return []
    return sorted(df["device_category"].dropna().unique().tolist())


def get_sample_devices(category, limit=10):
    """Get sample devices of a given category."""
    df = _load_dataset()
    if df is None:
        return []
    filtered = df[df["device_category"] == category].head(limit)
    return filtered.to_dict("records")


# --- Decision Engine ----------------------------------------------------------

def evaluate_strategies(device_info):
    """
    Core decision engine: evaluates all recovery strategies for a device.
    Returns ranked list of strategies with scores and explanations.

    Args:
        device_info: dict with keys like device_category, condition,
                     age_years, weight_grams, gold_content_mg, etc.

    Returns:
        list of dicts, each with strategy_id, name, score, rank,
        explanation, factors, confidence
    """
    category = device_info.get("device_category", "Unknown")
    condition = device_info.get("condition", "Unknown")
    age = device_info.get("age_years", None)
    weight = device_info.get("weight_grams", None)

    # Get profile
    profile = DEVICE_PROFILES.get(category, DEVICE_PROFILES["default"])
    cond_score = CONDITION_SCORES.get(condition, 0.5)

    # Material values from dataset
    total_recovery = device_info.get("total_recovery_value_usd", 0)
    gold_mg = device_info.get("gold_content_mg", 0)
    silver_mg = device_info.get("silver_content_mg", 0)
    copper_g = device_info.get("copper_content_g", 0)
    recyclable_pct = device_info.get("recyclable_percentage", 50)
    hazardous = device_info.get("primary_hazardous_material", "")

    results = []
    factors_used = []

    for strat_id, strat in STRATEGIES.items():
        score = strat["priority_base"]
        explanation_parts = []
        confidence_factors = []

        # ── REPAIR scoring
        if strat_id == "repair":
            # High condition = high repair score
            score *= cond_score * profile["repair_feasibility"]
            explanation_parts.append(
                f"Condition '{condition}' (score {cond_score:.2f}) "
                f"x repair feasibility {profile['repair_feasibility']:.2f}"
            )
            if cond_score < 0.3:
                score *= 0.2
                explanation_parts.append("Very poor condition reduces repair viability")
            if age is not None and age > 8:
                score *= 0.5
                explanation_parts.append(f"Device age ({age}y) reduces parts availability")
            confidence_factors.append(("condition", True))

        # ── REUSE scoring
        elif strat_id == "reuse":
            score *= cond_score * profile["reuse_value"]
            explanation_parts.append(
                f"Condition '{condition}' x reuse value {profile['reuse_value']:.2f}"
            )
            if cond_score >= 0.85:
                score *= 1.3
                explanation_parts.append("Good/Working condition boosts reuse potential")
            elif cond_score < 0.4:
                score *= 0.1
                explanation_parts.append("Poor condition makes direct reuse unlikely")
            if age is not None and age > 6:
                score *= 0.6
                explanation_parts.append(f"Age ({age}y) reduces resale value")
            confidence_factors.append(("condition", True))

        # ── REFURBISH scoring
        elif strat_id == "refurbish":
            refurb_score = cond_score * 0.6 + (1 - profile["refurb_cost_factor"]) * 0.4
            score *= refurb_score
            explanation_parts.append(
                f"Condition factor {cond_score:.2f} x cost factor "
                f"{1 - profile['refurb_cost_factor']:.2f}"
            )
            if cond_score >= 0.5 and cond_score < 0.85:
                score *= 1.2
                explanation_parts.append("Mid-range condition ideal for refurbishment")
            if cond_score < 0.2:
                score *= 0.3
                explanation_parts.append("Severely damaged — refurbishment not cost-effective")
            confidence_factors.append(("condition", True))

        # ── PARTS HARVESTING scoring
        elif strat_id == "parts_harvest":
            score *= profile["parts_value"]
            explanation_parts.append(
                f"Parts value factor: {profile['parts_value']:.2f}"
            )
            if cond_score < 0.5:
                score *= 1.3
                explanation_parts.append("Poor condition favours parts harvesting")
            if cond_score >= 0.85:
                score *= 0.5
                explanation_parts.append("Working device — harvesting wastes reuse potential")
            n_comps = len(profile.get("typical_components", []))
            if n_comps > 5:
                score *= 1.1
                explanation_parts.append(f"{n_comps} harvestable components identified")
            confidence_factors.append(("component_count", True))

        # ── MATERIAL RECOVERY scoring
        elif strat_id == "material_recovery":
            score *= profile["material_density"]
            explanation_parts.append(
                f"Material density factor: {profile['material_density']:.2f}"
            )
            if total_recovery and total_recovery > 0:
                if total_recovery > 50:
                    score *= 1.4
                    explanation_parts.append(
                        f"High recovery value (${total_recovery:.2f}) boosts material recovery"
                    )
                elif total_recovery > 10:
                    score *= 1.1
                    explanation_parts.append(
                        f"Moderate recovery value (${total_recovery:.2f})"
                    )
                confidence_factors.append(("recovery_value", True))
            else:
                explanation_parts.append("No recovery value data — using profile estimate")
                confidence_factors.append(("recovery_value", False))

            if cond_score >= 0.7:
                score *= 0.6
                explanation_parts.append("Good condition — material recovery is wasteful")

        # ── RECYCLING scoring
        elif strat_id == "recycling":
            score *= (1 - cond_score) * 0.5 + profile["hazard_level"] * 0.5
            explanation_parts.append(
                f"Damage factor {1 - cond_score:.2f} x hazard level {profile['hazard_level']:.2f}"
            )
            if hazardous and hazardous not in ("None", "N/A", ""):
                score *= 1.3
                explanation_parts.append(
                    f"Hazardous material ({hazardous}) — safe recycling recommended"
                )
            if cond_score <= 0.1:
                score *= 1.5
                explanation_parts.append("Severely damaged — recycling is safest option")

        # Normalize score 0-100
        score = max(0, min(100, score))

        # Calculate confidence
        known = sum(1 for _, present in confidence_factors if present)
        total_f = max(len(confidence_factors), 1)
        data_fields_present = sum(1 for k in [
            "condition", "age_years", "weight_grams",
            "total_recovery_value_usd", "gold_content_mg"
        ] if device_info.get(k) is not None)
        confidence = min(0.95, 0.3 + data_fields_present * 0.12 + known * 0.05)

        results.append({
            "strategy_id": strat_id,
            "name": strat["name"],
            "icon": strat["icon"],
            "color": strat["color"],
            "description": strat["description"],
            "best_for": strat["best_for"],
            "score": round(score, 2),
            "explanation": explanation_parts,
            "confidence": round(confidence, 2),
        })

    # Rank by score descending
    results.sort(key=lambda x: x["score"], reverse=True)
    for i, r in enumerate(results):
        r["rank"] = i + 1

    return results


def get_material_summary(device_info):
    """Extract material information from device record."""
    materials = []
    mat_fields = {
        "gold_content_mg": ("Gold", "mg"),
        "silver_content_mg": ("Silver", "mg"),
        "copper_content_g": ("Copper", "g"),
        "palladium_mg": ("Palladium", "mg"),
        "lithium_g": ("Lithium", "g"),
        "cobalt_g": ("Cobalt", "g"),
        "aluminum_g": ("Aluminium", "g"),
        "steel_g": ("Steel", "g"),
        "plastic_g": ("Plastic", "g"),
        "glass_g": ("Glass", "g"),
    }
    for field, (name, unit) in mat_fields.items():
        val = device_info.get(field)
        if val is not None and val > 0:
            materials.append({"material": name, "amount": round(val, 4), "unit": unit})
    return materials


def get_recovery_value_details(device_info):
    """Extract recovery value breakdown from device record."""
    fields = {
        "gold_recovery_usd": "Gold",
        "silver_recovery_usd": "Silver",
        "copper_recovery_usd": "Copper",
        "palladium_recovery_usd": "Palladium",
        "cobalt_recovery_usd": "Cobalt",
    }
    details = []
    for field, name in fields.items():
        val = device_info.get(field)
        if val is not None and val > 0:
            details.append({"material": name, "value_usd": round(val, 3)})
    total = device_info.get("total_recovery_value_usd", 0)
    return details, round(total, 2) if total else 0


def generate_report_data(device_info, strategies):
    """Generate structured report data."""
    materials = get_material_summary(device_info)
    recovery_details, total_recovery = get_recovery_value_details(device_info)
    profile = DEVICE_PROFILES.get(
        device_info.get("device_category", ""), DEVICE_PROFILES["default"]
    )
    return {
        "generated_at": datetime.now().isoformat(),
        "device": {
            "uid": device_info.get("uid", "N/A"),
            "category": device_info.get("device_category", "Unknown"),
            "brand": device_info.get("brand", "N/A"),
            "model": device_info.get("model", "N/A"),
            "condition": device_info.get("condition", "Unknown"),
            "age_years": device_info.get("age_years", "N/A"),
            "weight_grams": device_info.get("weight_grams", "N/A"),
            "recyclable_pct": device_info.get("recyclable_percentage", "N/A"),
            "hazardous_material": device_info.get("primary_hazardous_material", "N/A"),
        },
        "recommended_strategy": strategies[0] if strategies else None,
        "all_strategies": strategies,
        "materials": materials,
        "recovery_value": {"details": recovery_details, "total_usd": total_recovery},
        "components": profile.get("typical_components", []),
        "methodology": "Rule-based scoring using device condition, category profile, "
                       "material content, age, and hazard data from ewaste_dataset_4000.csv.",
        "disclaimer": ("Recommendations are rule-based estimates. Actual recovery outcomes "
                       "depend on local facility capabilities, market prices, and device "
                       "inspection. Values shown are from dataset records, not live market data."),
    }


# --- CSS ----------------------------------------------------------------------

_CSS = """
<style>
.ro-card{background:linear-gradient(135deg,#0a0a0a 0%,#1a1a2e 50%,#0a0a0a 100%);
 border:1px solid rgba(0,255,136,.15);border-radius:12px;padding:24px;margin:12px 0;
 box-shadow:0 4px 24px rgba(0,255,136,.06)}
.ro-stat{text-align:center;padding:16px}
.ro-stat .num{font-size:2.2rem;font-weight:800;background:linear-gradient(135deg,#00ff88,#00ccff);
 -webkit-background-clip:text;-webkit-text-fill-color:transparent;font-family:'Courier New',monospace}
.ro-stat .lbl{font-size:.7rem;letter-spacing:2px;color:#888;margin-top:4px;text-transform:uppercase}
.ro-header{font-size:1.1rem;font-weight:700;color:#00ff88;letter-spacing:1.5px;
 border-bottom:1px solid rgba(0,255,136,.2);padding-bottom:8px;margin-bottom:16px}
.ro-strat{border:1px solid rgba(255,255,255,.1);border-radius:10px;padding:18px;
 margin:8px 0;transition:all .3s}
.ro-strat:hover{border-color:rgba(0,255,136,.4)}
.ro-strat-top{border-color:rgba(0,255,136,.5);box-shadow:0 0 20px rgba(0,255,136,.1);
 background:linear-gradient(135deg,#0d1a0d 0%,#1a2e1a 100%)}
.ro-badge{display:inline-block;padding:3px 12px;border-radius:20px;font-size:.72rem;
 font-weight:700;letter-spacing:1px}
.ro-score-bar{height:8px;border-radius:4px;background:#1a1a2e;overflow:hidden;margin:6px 0}
.ro-score-fill{height:100%;border-radius:4px;transition:width .6s}
.ro-mat-row{display:flex;justify-content:space-between;padding:6px 12px;
 border-bottom:1px solid rgba(255,255,255,.05);font-size:.82rem}
</style>
"""


# --- Streamlit UI -------------------------------------------------------------

def render_recovery_optimizer():
    """Main render function for the Recovery Optimization module."""
    st.markdown(_CSS, unsafe_allow_html=True)

    # Header
    st.markdown("""
    <div class="ro-card">
        <div style="text-align:center">
            <div style="font-size:2.6rem;font-weight:900;
                 background:linear-gradient(135deg,#00ff88,#ffa502,#ff6b6b);
                 -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                 letter-spacing:3px">&#9881; RECOVERY OPTIMIZATION AI</div>
            <div style="color:#888;font-size:.78rem;letter-spacing:2px;margin-top:6px">
                INTELLIGENT STRATEGY RANKING &middot; DECISION ENGINE &middot; COST ANALYSIS
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    df = _load_dataset()
    if df is None:
        st.error("Dataset not found: data/ewaste_dataset_4000.csv")
        return

    tabs = st.tabs([
        "&#9881; Analyze Device",
        "&#128202; Strategy Dashboard",
        "&#128203; Report",
    ])

    with tabs[0]:
        _render_analyze(df)
    with tabs[1]:
        _render_dashboard(df)
    with tabs[2]:
        _render_report()


def _render_analyze(df):
    """Device analysis and strategy recommendation."""
    st.markdown('<div class="ro-header">&#9881; SELECT DEVICE FOR RECOVERY ANALYSIS</div>',
                unsafe_allow_html=True)

    mode = st.radio("Input Mode", ["Select from Dataset", "Manual Entry"],
                    horizontal=True)

    device_info = None

    if mode == "Select from Dataset":
        categories = get_device_categories()
        col1, col2 = st.columns(2)
        with col1:
            cat = st.selectbox("Device Category", categories)
        with col2:
            devices = get_sample_devices(cat, 50)
            if devices:
                options = {f"{d['uid']} - {d['brand']} {d['model']} ({d['condition']})": d
                           for d in devices}
                sel = st.selectbox("Select Device", list(options.keys()))
                device_info = options[sel]
            else:
                st.warning("No devices found in this category.")

    else:
        with st.form("manual_device"):
            c1, c2, c3 = st.columns(3)
            with c1:
                m_cat = st.selectbox("Device Category",
                                     list(DEVICE_PROFILES.keys())[:-1])
                m_cond = st.selectbox("Condition", list(CONDITION_SCORES.keys()))
            with c2:
                m_brand = st.text_input("Brand", "Unknown")
                m_model = st.text_input("Model", "Unknown")
            with c3:
                m_age = st.number_input("Age (years)", 0, 30, 3)
                m_weight = st.number_input("Weight (grams)", 0, 200000, 500)

            if st.form_submit_button("Analyze", use_container_width=True):
                device_info = {
                    "uid": "MANUAL",
                    "device_category": m_cat,
                    "brand": m_brand,
                    "model": m_model,
                    "condition": m_cond,
                    "age_years": m_age,
                    "weight_grams": m_weight,
                    "total_recovery_value_usd": None,
                    "gold_content_mg": None,
                    "silver_content_mg": None,
                    "copper_content_g": None,
                    "recyclable_percentage": None,
                    "primary_hazardous_material": None,
                }

    if device_info is None:
        return

    # Store in session
    st.session_state["ro_device"] = device_info

    # Run decision engine
    strategies = evaluate_strategies(device_info)
    st.session_state["ro_strategies"] = strategies
    st.session_state["ro_report"] = generate_report_data(device_info, strategies)

    # Device summary
    st.markdown("---")
    st.markdown('<div class="ro-header">&#128196; DEVICE SUMMARY</div>',
                unsafe_allow_html=True)

    dc1, dc2, dc3, dc4 = st.columns(4)
    with dc1:
        st.markdown(f'<div class="ro-card"><div class="ro-stat">'
                    f'<div class="num">{device_info.get("device_category", "N/A")}</div>'
                    f'<div class="lbl">Category</div></div></div>',
                    unsafe_allow_html=True)
    with dc2:
        cond = device_info.get("condition", "N/A")
        st.markdown(f'<div class="ro-card"><div class="ro-stat">'
                    f'<div class="num">{cond}</div>'
                    f'<div class="lbl">Condition</div></div></div>',
                    unsafe_allow_html=True)
    with dc3:
        age_val = device_info.get("age_years", "N/A")
        st.markdown(f'<div class="ro-card"><div class="ro-stat">'
                    f'<div class="num">{age_val}y</div>'
                    f'<div class="lbl">Device Age</div></div></div>',
                    unsafe_allow_html=True)
    with dc4:
        trv = device_info.get("total_recovery_value_usd")
        trv_str = f"${trv:.2f}" if trv and trv > 0 else "N/A"
        st.markdown(f'<div class="ro-card"><div class="ro-stat">'
                    f'<div class="num">{trv_str}</div>'
                    f'<div class="lbl">Recovery Value</div></div></div>',
                    unsafe_allow_html=True)

    # Strategy Rankings
    st.markdown("---")
    st.markdown('<div class="ro-header">&#127942; RECOVERY STRATEGY RANKING</div>',
                unsafe_allow_html=True)

    for i, s in enumerate(strategies):
        card_cls = "ro-strat ro-strat-top" if i == 0 else "ro-strat"
        rank_label = "&#127942; RECOMMENDED" if i == 0 else f"#{s['rank']}"
        pct = min(100, max(0, s["score"]))
        conf_pct = int(s["confidence"] * 100)

        st.markdown(f"""
        <div class="{card_cls}">
            <div style="display:flex;justify-content:space-between;align-items:center">
                <div>
                    <span class="ro-badge" style="background:rgba(0,0,0,.3);
                     border:1px solid {s['color']};color:{s['color']}">{rank_label}</span>
                    <span style="font-size:1.05rem;font-weight:700;color:{s['color']};
                     margin-left:10px">{s['name']}</span>
                </div>
                <span style="font-size:1.3rem;font-weight:800;color:{s['color']}">{pct:.1f}</span>
            </div>
            <div class="ro-score-bar">
                <div class="ro-score-fill" style="width:{pct}%;background:{s['color']}"></div>
            </div>
            <div style="color:#aaa;font-size:.78rem;margin-top:6px">{s['description']}</div>
            <div style="color:#666;font-size:.7rem;margin-top:4px">
                Confidence: {conf_pct}% &middot; Best for: {s['best_for']}
            </div>
        </div>
        """, unsafe_allow_html=True)

        with st.expander(f"Decision Explanation — {s['name']}", expanded=(i == 0)):
            for exp in s["explanation"]:
                st.markdown(f"- {exp}")

    # Hazard warning
    haz = device_info.get("primary_hazardous_material", "")
    if haz and haz not in ("None", "N/A", "", "nan"):
        st.warning(f"&#9888;&#65039; **HAZARDOUS MATERIAL DETECTED:** {haz}. "
                   f"Follow safety protocols for handling, storage and disposal. "
                   f"Do NOT disassemble without proper training and PPE.")

    # Material summary
    materials = get_material_summary(device_info)
    if materials:
        st.markdown("---")
        st.markdown('<div class="ro-header">&#128142; MATERIAL CONTENT</div>',
                    unsafe_allow_html=True)
        mat_html = ""
        for m in materials:
            mat_html += (f'<div class="ro-mat-row">'
                         f'<span style="color:#ccc">{m["material"]}</span>'
                         f'<span style="color:#00ccff;font-weight:600">'
                         f'{m["amount"]:.4f} {m["unit"]}</span></div>')
        st.markdown(f'<div class="ro-card">{mat_html}</div>', unsafe_allow_html=True)

    # Recovery value
    rv_details, rv_total = get_recovery_value_details(device_info)
    if rv_details:
        st.markdown('<div class="ro-header">&#128176; RECOVERY VALUE BREAKDOWN</div>',
                    unsafe_allow_html=True)
        rv_html = ""
        for rv in rv_details:
            rv_html += (f'<div class="ro-mat-row">'
                        f'<span style="color:#ccc">{rv["material"]}</span>'
                        f'<span style="color:#00ff88;font-weight:600">'
                        f'${rv["value_usd"]:.3f}</span></div>')
        rv_html += (f'<div class="ro-mat-row" style="border-top:2px solid rgba(0,255,136,.3);'
                    f'font-weight:700;padding-top:10px">'
                    f'<span style="color:#fff">TOTAL</span>'
                    f'<span style="color:#00ff88;font-size:1.1rem">${rv_total:.2f}</span></div>')
        st.markdown(f'<div class="ro-card">{rv_html}</div>', unsafe_allow_html=True)

        st.caption("*Values from ewaste_dataset_4000.csv records. "
                   "Actual market values may differ.*")


def _render_dashboard(df):
    """Dataset-level strategy analytics."""
    st.markdown('<div class="ro-header">&#128202; RECOVERY STRATEGY ANALYTICS</div>',
                unsafe_allow_html=True)

    st.info("Aggregate insights from the E-Waste dataset (4,200 device records).")

    # Condition distribution
    st.subheader("Device Condition Distribution")
    cond_counts = df["condition"].value_counts()
    cc1, cc2 = st.columns([2, 1])
    with cc1:
        st.bar_chart(cond_counts)
    with cc2:
        for cond, cnt in cond_counts.items():
            pct = cnt / len(df) * 100
            st.metric(str(cond), f"{cnt} ({pct:.1f}%)")

    # Category distribution
    st.subheader("Device Category Distribution")
    cat_counts = df["device_category"].value_counts()
    st.bar_chart(cat_counts)

    # Recovery value statistics
    st.subheader("Recovery Value Statistics by Category")
    if "total_recovery_value_usd" in df.columns:
        rv_stats = df.groupby("device_category")["total_recovery_value_usd"].agg(
            ["mean", "median", "min", "max", "count"]
        ).round(2)
        rv_stats.columns = ["Mean ($)", "Median ($)", "Min ($)", "Max ($)", "Count"]
        st.dataframe(rv_stats, use_container_width=True)
    else:
        st.info("Recovery value column not found in dataset.")

    # Recyclable percentage
    st.subheader("Recyclable Percentage by Category")
    if "recyclable_percentage" in df.columns:
        rp_stats = df.groupby("device_category")["recyclable_percentage"].agg(
            ["mean", "min", "max"]
        ).round(1)
        rp_stats.columns = ["Avg %", "Min %", "Max %"]
        st.dataframe(rp_stats, use_container_width=True)

    # Hazardous materials
    st.subheader("Hazardous Materials Found")
    if "primary_hazardous_material" in df.columns:
        haz_counts = df["primary_hazardous_material"].value_counts().head(10)
        st.bar_chart(haz_counts)

    # Batch strategy simulation
    st.markdown("---")
    st.subheader("Batch Strategy Simulation")
    sim_cat = st.selectbox("Select Category for Simulation",
                           get_device_categories(), key="sim_cat")
    sim_n = st.slider("Sample Size", 5, 50, 10)

    if st.button("Run Batch Simulation", use_container_width=True):
        samples = df[df["device_category"] == sim_cat].sample(
            n=min(sim_n, len(df[df["device_category"] == sim_cat])),
            random_state=42
        )
        rec_counts = {}
        rows = []
        for _, row in samples.iterrows():
            strats = evaluate_strategies(row.to_dict())
            top = strats[0]
            rec_counts[top["name"]] = rec_counts.get(top["name"], 0) + 1
            rows.append({
                "UID": row["uid"],
                "Brand": row.get("brand", "N/A"),
                "Condition": row.get("condition", "N/A"),
                "Recommended": top["name"],
                "Score": top["score"],
                "Confidence": f"{top['confidence']:.0%}",
            })

        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        st.subheader("Strategy Distribution")
        dist_df = pd.DataFrame(
            [{"Strategy": k, "Count": v} for k, v in rec_counts.items()]
        ).sort_values("Count", ascending=False)
        st.bar_chart(dist_df.set_index("Strategy"))


def _render_report():
    """Display and export the recovery optimization report."""
    st.markdown('<div class="ro-header">&#128203; RECOVERY OPTIMIZATION REPORT</div>',
                unsafe_allow_html=True)

    report = st.session_state.get("ro_report")
    if report is None:
        st.info("Analyze a device first (tab 1) to generate a report.")
        return

    dev = report["device"]
    top = report["recommended_strategy"]
    strats = report["all_strategies"]

    # Header section
    st.markdown(f"""
    <div class="ro-card">
        <div style="text-align:center">
            <div style="font-size:.7rem;letter-spacing:3px;color:#888">RECOVERY OPTIMIZATION REPORT</div>
            <div style="font-size:1.4rem;font-weight:800;color:#00ff88;margin:8px 0">
                {dev['category']} &mdash; {dev['brand']} {dev['model']}</div>
            <div style="color:#aaa;font-size:.78rem">
                UID: {dev['uid']} &middot; Condition: {dev['condition']} &middot;
                Age: {dev['age_years']}y &middot;
                Generated: {report['generated_at'][:16]}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Recommendation
    if top:
        st.subheader("Recommended Strategy")
        st.success(f"**{top['name']}** — Score: {top['score']:.1f} — "
                   f"Confidence: {top['confidence']:.0%}")
        st.markdown("**Decision Factors:**")
        for exp in top["explanation"]:
            st.markdown(f"- {exp}")

    # All strategies table
    st.subheader("All Strategies Ranked")
    strat_rows = [{
        "Rank": s["rank"],
        "Strategy": s["name"],
        "Score": s["score"],
        "Confidence": f"{s['confidence']:.0%}",
    } for s in strats]
    st.dataframe(pd.DataFrame(strat_rows), use_container_width=True, hide_index=True)

    # Materials
    if report["materials"]:
        st.subheader("Material Content")
        st.dataframe(pd.DataFrame(report["materials"]),
                     use_container_width=True, hide_index=True)

    # Recovery value
    rv = report["recovery_value"]
    if rv["details"]:
        st.subheader("Recovery Value")
        st.dataframe(pd.DataFrame(rv["details"]),
                     use_container_width=True, hide_index=True)
        st.metric("Total Recovery Value", f"${rv['total_usd']:.2f}")

    # Components
    if report["components"]:
        st.subheader("Typical Components")
        comp_text = " | ".join(report["components"])
        st.info(comp_text)

    # Methodology
    st.subheader("Methodology")
    st.caption(report["methodology"])

    # Disclaimer
    st.warning(report["disclaimer"])

    # Export
    st.markdown("---")
    report_json = json.dumps(report, indent=2, ensure_ascii=False, default=str)
    st.download_button(
        "Download Report (JSON)",
        report_json,
        file_name=f"recovery_report_{dev['uid']}_{datetime.now().strftime('%Y%m%d')}.json",
        mime="application/json",
        use_container_width=True,
    )
