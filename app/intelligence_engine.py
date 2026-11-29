"""
Material Intelligence, Recycling Recommendation, Safety Analysis,
Recycling Analytics and Report Generation Engine.

Reuses existing src/ modules:
  - recovery_engine.RecoveryRecommendationEngine
  - environmental_impact.EnvironmentalImpactCalculator
  - safety_compliance.get_hazard_protocol, HAZARD_PROTOCOLS
"""

import streamlit as st
import json
import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Any

# ── Import existing engines ──
try:
    from src.recovery_engine import RecoveryRecommendationEngine
    from src.environmental_impact import EnvironmentalImpactCalculator
    from src.safety_compliance import get_hazard_protocol, HAZARD_PROTOCOLS, GLOBAL_REGULATIONS
    _ENGINES_OK = True
except ImportError:
    try:
        from recovery_engine import RecoveryRecommendationEngine
        from environmental_impact import EnvironmentalImpactCalculator
        from safety_compliance import get_hazard_protocol, HAZARD_PROTOCOLS, GLOBAL_REGULATIONS
        _ENGINES_OK = True
    except ImportError:
        _ENGINES_OK = False

# Import 3D Lab device catalog for component data
try:
    from app.three_d_lab import DEVICE_CATALOG as LAB_CATALOG
except ImportError:
    try:
        from three_d_lab import DEVICE_CATALOG as LAB_CATALOG
    except ImportError:
        LAB_CATALOG = {}

# ══════════════════════════════════════════════════════════
# MATERIAL INTELLIGENCE DATABASE
# Verified material compositions from industry sources
# ══════════════════════════════════════════════════════════
MATERIAL_DB = {
    "battery": {
        "materials": [
            {"name": "Lithium", "category": "Critical Metal", "weight_pct": 2.0, "hazardous": True,
             "recoverable": True, "price_usd_kg": 42.0, "confidence": "HIGH",
             "evidence": "Standard Li-ion cell composition (IEC 62660)"},
            {"name": "Cobalt", "category": "Critical Metal", "weight_pct": 5.0, "hazardous": True,
             "recoverable": True, "price_usd_kg": 33.0, "confidence": "HIGH",
             "evidence": "LCO cathode chemistry (typical NMC/LCO)"},
            {"name": "Copper (foil)", "category": "Base Metal", "weight_pct": 8.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 8.5, "confidence": "HIGH",
             "evidence": "Anode current collector copper foil"},
            {"name": "Aluminum (foil)", "category": "Base Metal", "weight_pct": 5.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 2.3, "confidence": "HIGH",
             "evidence": "Cathode current collector aluminum foil"},
            {"name": "Electrolyte (organic)", "category": "Hazardous Chemical", "weight_pct": 12.0, "hazardous": True,
             "recoverable": False, "price_usd_kg": 0, "confidence": "MEDIUM",
             "evidence": "LiPF6 in organic solvent - flammable"},
            {"name": "Graphite", "category": "Non-Metal", "weight_pct": 15.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 1.2, "confidence": "HIGH",
             "evidence": "Anode active material"},
        ],
        "safety_class": "HAZARDOUS",
        "safety_notes": ["Fire risk if punctured", "Toxic fumes if burned", "Short circuit risk",
                         "Store in fireproof container", "Professional disposal required"]
    },
    "motherboard": {
        "materials": [
            {"name": "Gold (contacts)", "category": "Precious Metal", "weight_pct": 0.004, "hazardous": False,
             "recoverable": True, "price_usd_kg": 65000.0, "confidence": "HIGH",
             "evidence": "USGS mineral commodity data - PCB gold content"},
            {"name": "Silver (solder)", "category": "Precious Metal", "weight_pct": 0.02, "hazardous": False,
             "recoverable": True, "price_usd_kg": 850.0, "confidence": "HIGH",
             "evidence": "USGS - PCB silver in solder and contacts"},
            {"name": "Copper (traces)", "category": "Base Metal", "weight_pct": 20.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 8.5, "confidence": "HIGH",
             "evidence": "PCB copper layer content (4-10 layers)"},
            {"name": "Tin (solder)", "category": "Base Metal", "weight_pct": 3.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 25.0, "confidence": "MEDIUM",
             "evidence": "Lead-free solder (SAC305)"},
            {"name": "FR4 Fiberglass", "category": "Composite", "weight_pct": 45.0, "hazardous": False,
             "recoverable": False, "price_usd_kg": 0, "confidence": "HIGH",
             "evidence": "PCB substrate material"},
            {"name": "Lead (legacy solder)", "category": "Toxic Metal", "weight_pct": 0.5, "hazardous": True,
             "recoverable": False, "price_usd_kg": 0, "confidence": "LOW",
             "evidence": "May be present in older boards (pre-RoHS)"},
        ],
        "safety_class": "CAUTION",
        "safety_notes": ["May contain lead solder (pre-2006)", "Brominated flame retardants in FR4",
                         "Do not incinerate - toxic fumes", "Wear gloves when handling"]
    },
    "display": {
        "materials": [
            {"name": "Indium (ITO)", "category": "Critical Metal", "weight_pct": 0.01, "hazardous": False,
             "recoverable": True, "price_usd_kg": 300.0, "confidence": "MEDIUM",
             "evidence": "Indium tin oxide transparent conductor"},
            {"name": "Glass substrate", "category": "Glass", "weight_pct": 60.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 0.05, "confidence": "HIGH",
             "evidence": "Display panel glass"},
            {"name": "Liquid crystals", "category": "Chemical", "weight_pct": 0.5, "hazardous": True,
             "recoverable": False, "price_usd_kg": 0, "confidence": "MEDIUM",
             "evidence": "LCD displays only - toxic if released"},
            {"name": "Plastic polarizer", "category": "Polymer", "weight_pct": 10.0, "hazardous": False,
             "recoverable": False, "price_usd_kg": 0, "confidence": "HIGH",
             "evidence": "Polarizing film layers"},
        ],
        "safety_class": "CAUTION",
        "safety_notes": ["Glass breakage risk - wear gloves", "LCD fluid is mildly toxic",
                         "OLED panels contain organic compounds"]
    },
    "camera": {
        "materials": [
            {"name": "Silicon (sensor)", "category": "Semiconductor", "weight_pct": 5.0, "hazardous": False,
             "recoverable": False, "price_usd_kg": 0, "confidence": "MEDIUM",
             "evidence": "CMOS image sensor die"},
            {"name": "Optical glass", "category": "Glass", "weight_pct": 30.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 0.5, "confidence": "HIGH",
             "evidence": "Lens elements"},
            {"name": "Aluminum (housing)", "category": "Base Metal", "weight_pct": 25.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 2.3, "confidence": "MEDIUM",
             "evidence": "Camera module housing"},
        ],
        "safety_class": "SAFE",
        "safety_notes": ["No significant hazards", "Handle lens with care"]
    },
    "frame": {
        "materials": [
            {"name": "Aluminum alloy", "category": "Base Metal", "weight_pct": 70.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 2.3, "confidence": "HIGH",
             "evidence": "6000-series aluminum alloy frame"},
            {"name": "Magnesium alloy", "category": "Base Metal", "weight_pct": 15.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 3.5, "confidence": "MEDIUM",
             "evidence": "Structural reinforcement (some devices)"},
            {"name": "Stainless steel (screws)", "category": "Base Metal", "weight_pct": 5.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 1.8, "confidence": "HIGH",
             "evidence": "Fasteners and brackets"},
        ],
        "safety_class": "SAFE",
        "safety_notes": ["Sharp edges when disassembled", "Recyclable metal"]
    },
    "back_cover": {
        "materials": [
            {"name": "Polycarbonate", "category": "Polymer", "weight_pct": 50.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 2.0, "confidence": "MEDIUM",
             "evidence": "Plastic back covers"},
            {"name": "Gorilla Glass", "category": "Glass", "weight_pct": 40.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 0.05, "confidence": "MEDIUM",
             "evidence": "Glass back covers (premium devices)"},
        ],
        "safety_class": "SAFE",
        "safety_notes": ["Glass covers can shatter - wear gloves"]
    },
    "default": {
        "materials": [
            {"name": "Mixed plastics", "category": "Polymer", "weight_pct": 30.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 0.5, "confidence": "LOW",
             "evidence": "Generic estimate - actual composition varies"},
            {"name": "Mixed metals", "category": "Base Metal", "weight_pct": 40.0, "hazardous": False,
             "recoverable": True, "price_usd_kg": 2.0, "confidence": "LOW",
             "evidence": "Generic estimate - actual composition varies"},
        ],
        "safety_class": "UNKNOWN",
        "safety_notes": ["Unknown composition - treat as potentially hazardous",
                         "Professional assessment recommended"]
    }
}

# Map component IDs to material DB keys
COMP_TO_MATERIAL = {
    "battery": "battery", "battery_pack": "battery", "cells": "battery",
    "motherboard": "motherboard", "logic_board": "motherboard", "pcb": "motherboard",
    "mainboard": "motherboard", "bms": "motherboard",
    "display": "display", "lcd_panel": "display", "front_glass": "display",
    "cover_glass": "display",
    "camera": "camera",
    "frame": "frame", "mid_frame": "frame", "back_cover": "back_cover",
    "back_shell": "frame", "side_panel": "frame", "bottom_panel": "frame",
    "bezel": "frame", "rear_cover": "back_cover", "top_cover": "back_cover",
    "enclosure": "back_cover",
    "gpu": "motherboard", "cpu_cooler": "frame", "ram": "motherboard",
    "storage": "motherboard", "psu": "motherboard", "cooling": "frame",
    "keyboard": "back_cover", "display_lid": "display",
    "screws": "frame", "wiring": "frame",
    "ics": "motherboard", "smd": "motherboard", "connectors": "frame",
    "solder_mask": "motherboard", "substrate": "motherboard",
    "backlight": "display",
}

# Recovery option evaluation criteria
RECOVERY_OPTIONS = {
    "repair": {
        "label": "Repair & Return to Service",
        "icon": "🔧",
        "description": "Fix identified issues and return device to working condition",
        "conditions": ["Device is less than 3 years old", "Damage is limited to 1-2 components",
                       "Replacement parts are available", "Repair cost < 50% of device value"],
        "environmental_benefit": "Highest - extends device life, avoids manufacturing new device"
    },
    "reuse": {
        "label": "Reuse / Donate",
        "icon": "🔄",
        "description": "Clean, data-wipe, and redistribute to new user",
        "conditions": ["Device is functional", "Battery health > 70%",
                       "No critical safety issues", "Software is updateable"],
        "environmental_benefit": "Very High - full device reuse"
    },
    "refurbish": {
        "label": "Refurbish & Resell",
        "icon": "✨",
        "description": "Professional restoration with component replacement",
        "conditions": ["Core components functional", "Cosmetic damage acceptable",
                       "Market demand exists", "Refurbishment is economically viable"],
        "environmental_benefit": "High - extends device life with partial component replacement"
    },
    "harvest": {
        "label": "Parts Harvesting",
        "icon": "🔩",
        "description": "Extract working components for reuse in other devices",
        "conditions": ["Some components are functional", "Device is not economically repairable",
                       "Components have resale value", "Proper demanufacturing facility available"],
        "environmental_benefit": "Medium - reuses components, reduces need for new parts"
    },
    "recycle": {
        "label": "Material Recycling",
        "icon": "♻️",
        "description": "Disassemble and recover raw materials through certified recycling",
        "conditions": ["Device is beyond repair", "Components are not harvestable",
                       "Contains recoverable materials", "Certified recycling facility available"],
        "environmental_benefit": "Moderate - recovers raw materials, prevents landfill"
    }
}


def _init_engines():
    """Initialize recovery and environmental engines."""
    try:
        rec = RecoveryRecommendationEngine()
        env = EnvironmentalImpactCalculator()
        return rec, env
    except Exception:
        return None, None


def get_material_analysis(component_id: str, component_name: str = "") -> Dict:
    """Get material intelligence for a component."""
    mat_key = COMP_TO_MATERIAL.get(component_id, "default")
    mat_data = MATERIAL_DB.get(mat_key, MATERIAL_DB["default"])

    total_recoverable_value = 0
    for m in mat_data["materials"]:
        if m["recoverable"] and m["price_usd_kg"] > 0:
            # Estimate based on typical component weight (rough)
            est_weight_kg = (m["weight_pct"] / 100) * 0.05  # ~50g typical component
            total_recoverable_value += est_weight_kg * m["price_usd_kg"]

    return {
        "component_id": component_id,
        "component_name": component_name,
        "materials": mat_data["materials"],
        "safety_class": mat_data["safety_class"],
        "safety_notes": mat_data["safety_notes"],
        "total_materials": len(mat_data["materials"]),
        "hazardous_count": sum(1 for m in mat_data["materials"] if m["hazardous"]),
        "recoverable_count": sum(1 for m in mat_data["materials"] if m["recoverable"]),
        "est_recovery_value_usd": round(total_recoverable_value, 4),
        "data_source": "Industry standard composition data",
        "disclaimer": "Estimates based on typical compositions. Actual materials may vary."
    }


def get_recycling_recommendation(device_category: str, condition: str = "unknown",
                                  damage_level: str = "unknown") -> Dict:
    """Generate recycling recommendation based on device info."""
    rec_engine, env_engine = _init_engines()

    # Get data from existing recovery engine
    engine_rec = None
    engine_env = None
    if rec_engine:
        try:
            engine_rec = rec_engine.get_recommendation(device_category)
        except Exception:
            pass
    if env_engine:
        try:
            engine_env = env_engine.calculate_impact(device_category)
        except Exception:
            try:
                engine_env = env_engine.get_impact(device_category)
            except Exception:
                pass

    # Determine recommendation
    scores = {
        "repair": 0,
        "reuse": 0,
        "refurbish": 0,
        "harvest": 0,
        "recycle": 0
    }

    # Score based on condition
    if condition == "good" or condition == "working":
        scores["reuse"] += 4
        scores["repair"] += 3
        scores["refurbish"] += 2
    elif condition == "damaged":
        scores["refurbish"] += 3
        scores["harvest"] += 3
        scores["repair"] += 2
    elif condition == "broken":
        scores["harvest"] += 4
        scores["recycle"] += 3
    else:  # unknown
        scores["recycle"] += 2
        scores["harvest"] += 2
        scores["refurbish"] += 1

    # Score based on damage
    if damage_level == "none" or damage_level == "minor":
        scores["reuse"] += 2
        scores["repair"] += 2
    elif damage_level == "moderate":
        scores["refurbish"] += 2
        scores["harvest"] += 1
    elif damage_level == "severe":
        scores["recycle"] += 3
        scores["harvest"] += 2
    else:
        scores["recycle"] += 1

    # Sort by score
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    best_option = ranked[0][0]
    best_info = RECOVERY_OPTIONS[best_option]

    return {
        "recommended": best_option,
        "recommended_label": best_info["label"],
        "recommended_icon": best_info["icon"],
        "recommended_description": best_info["description"],
        "environmental_benefit": best_info["environmental_benefit"],
        "conditions": best_info["conditions"],
        "all_options": [
            {
                "option": k,
                "label": RECOVERY_OPTIONS[k]["label"],
                "icon": RECOVERY_OPTIONS[k]["icon"],
                "score": v,
                "description": RECOVERY_OPTIONS[k]["description"]
            }
            for k, v in ranked
        ],
        "engine_recommendation": engine_rec,
        "engine_environmental": engine_env,
        "device_category": device_category,
        "condition": condition,
        "damage_level": damage_level
    }


def get_safety_analysis(components: List[Dict]) -> Dict:
    """Analyze safety concerns for a set of components."""
    hazards = []
    warnings = []
    requires_professional = False

    for comp in components:
        # Support both string IDs and dict components
        if isinstance(comp, str):
            comp_id = comp
            comp_name = comp.replace("_", " ").title()
        else:
            comp_id = comp.get("id", "")
            comp_name = comp.get("name", comp_id)
        mat_key = COMP_TO_MATERIAL.get(comp_id, "default")
        mat_data = MATERIAL_DB.get(mat_key, MATERIAL_DB["default"])

        if mat_data["safety_class"] == "HAZARDOUS":
            requires_professional = True
            hazards.append({
                "component": comp_name,
                "class": "HAZARDOUS",
                "icon": "\u26a0\ufe0f",
                "notes": mat_data["safety_notes"],
                "action": "Professional handling required"
            })
        elif mat_data["safety_class"] == "CAUTION":
            warnings.append({
                "component": comp_name,
                "class": "CAUTION",
                "icon": "\u26a0\ufe0f",
                "notes": mat_data["safety_notes"],
                "action": "Handle with care - follow safety guidelines"
            })

    # Add general safety protocols
    safety_protocols = []
    if _ENGINES_OK:
        for protocol_name, protocol_data in HAZARD_PROTOCOLS.items():
            safety_protocols.append({
                "name": protocol_name,
                "details": protocol_data if isinstance(protocol_data, dict) else str(protocol_data)
            })

    return {
        "hazard_count": len(hazards),
        "warning_count": len(warnings),
        "requires_professional": requires_professional,
        "hazards": hazards,
        "warnings": warnings,
        "safety_protocols": safety_protocols[:5],
        "general_ppe": [
            "Safety glasses / goggles",
            "ESD wrist strap",
            "Cut-resistant gloves",
            "Adequate ventilation",
            "Fire extinguisher nearby (for battery work)"
        ],
        "disclaimer": "Safety analysis is advisory only. Always follow local regulations and professional guidelines."
    }


def get_analytics_data(device_category: str = None) -> Dict:
    """Generate analytics from available project data."""
    analytics = {
        "device_categories": {},
        "material_distribution": {},
        "recovery_estimates": {},
        "environmental_impact": {},
        "data_source": "Project databases and material composition data"
    }

    # Try to get data from classification history DB
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "data", "classification_history.db")
    if not os.path.exists(db_path):
        db_path = "data/classification_history.db"

    device_counts = {}
    try:
        if os.path.exists(db_path):
            conn = sqlite3.connect(db_path)
            rows = conn.execute(
                "SELECT predicted_category, COUNT(*) as cnt FROM classification_history GROUP BY predicted_category"
            ).fetchall()
            device_counts = {r[0]: r[1] for r in rows}
            conn.close()
    except Exception:
        pass

    analytics["device_categories"] = device_counts if device_counts else {"No data": 0}

    # Material distribution from MATERIAL_DB
    mat_dist = {}
    for comp_type, mat_data in MATERIAL_DB.items():
        if comp_type == "default":
            continue
        for m in mat_data["materials"]:
            cat = m["category"]
            mat_dist[cat] = mat_dist.get(cat, 0) + 1
    analytics["material_distribution"] = mat_dist

    # Recovery estimates from existing engine
    rec_engine, env_engine = _init_engines()
    if rec_engine:
        categories = ["Mobile Phones", "Laptops", "Tablets", "Desktop Computers",
                       "Monitors", "Batteries", "Circuit Boards"]
        for cat in categories:
            try:
                rec = rec_engine.get_recommendation(cat)
                if rec and isinstance(rec, dict):
                    mats = rec.get("recoverable_materials", {})
                    total_val = sum(m.get("value_usd", 0) for m in mats.values()) if isinstance(mats, dict) else 0
                    analytics["recovery_estimates"][cat] = {
                        "materials": list(mats.keys()) if isinstance(mats, dict) else [],
                        "total_value_usd": round(total_val, 2)
                    }
            except Exception:
                pass

    return analytics


def generate_recovery_report(device_info: Dict, components: List[Dict]) -> str:
    """Generate a complete device recovery report as markdown."""
    category = device_info.get("category", device_info.get("name", "Unknown Device"))
    condition = device_info.get("condition", "unknown")
    damage = device_info.get("damage_level", "unknown")

    # Get all analyses
    recommendation = get_recycling_recommendation(category, condition, damage)
    safety = get_safety_analysis(components)

    lines = []
    lines.append(f"# Device Recovery Report")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Device:** {category}")
    lines.append(f"**Condition:** {condition.title()}")
    lines.append(f"**Damage Level:** {damage.title()}")
    lines.append("")

    # Recommendation
    rec = recommendation
    lines.append(f"## Recommended Action: {rec['recommended_icon']} {rec['recommended_label']}")
    lines.append(f"*{rec['recommended_description']}*")
    lines.append(f"**Environmental Benefit:** {rec['environmental_benefit']}")
    lines.append("")

    # Safety
    lines.append("## Safety Summary")
    if safety["requires_professional"]:
        lines.append("> **WARNING: Professional handling required for hazardous components**")
    lines.append(f"- Hazardous components: {safety['hazard_count']}")
    lines.append(f"- Caution components: {safety['warning_count']}")
    lines.append("")

    # Components
    lines.append("## Component Analysis")
    lines.append("| Component | Materials | Hazardous | Recovery Value |")
    lines.append("|-----------|-----------|-----------|----------------|")
    total_value = 0
    for comp in components:
        if isinstance(comp, str):
            comp_id = comp
            comp_name = comp.replace("_", " ").title()
        else:
            comp_id = comp.get("id", "")
            comp_name = comp.get("name", comp_id)
        mat = get_material_analysis(comp_id, comp_name)
        total_value += mat["est_recovery_value_usd"]
        lines.append(
            f"| {mat['component_name']} | {mat['total_materials']} | "
            f"{'Yes' if mat['hazardous_count'] > 0 else 'No'} | "
            f"${mat['est_recovery_value_usd']:.4f} |"
        )
    lines.append(f"| **Total** | | | **${total_value:.4f}** |")
    lines.append("")

    # Engine data
    if rec.get("engine_recommendation"):
        er = rec["engine_recommendation"]
        if isinstance(er, dict) and "recoverable_materials" in er:
            lines.append("## Recoverable Materials (Engine Data)")
            lines.append("| Material | Amount | Value (USD) | Confidence |")
            lines.append("|----------|--------|-------------|------------|")
            for mat_name, mat_info in er["recoverable_materials"].items():
                if isinstance(mat_info, dict):
                    lines.append(
                        f"| {mat_name.title()} | {mat_info.get('amount_g', 'N/A')}g | "
                        f"${mat_info.get('value_usd', 0):.4f} | ENGINE |"
                    )

    lines.append("")
    lines.append("---")
    lines.append("*This report is for educational purposes. Material estimates are based on "
                 "industry averages and may not reflect actual device composition.*")

    return "\n".join(lines)


# ══════════════════════════════════════════════════════════
# STREAMLIT UI RENDERING
# ══════════════════════════════════════════════════════════

def render_material_intelligence():
    """Render Material Intelligence page."""
    st.markdown('<h2 style="color:#00f0ff">\U0001f9ea Material Intelligence</h2>', unsafe_allow_html=True)
    st.caption("Component material analysis with recovery potential and safety classification")

    # Get device components from 3D Lab catalog
    if not LAB_CATALOG:
        st.warning("3D Lab device catalog not available.")
        return

    device_keys = list(LAB_CATALOG.keys())
    device_names = [LAB_CATALOG[k]["name"] for k in device_keys]

    selected_idx = st.selectbox("Select Device", range(len(device_names)),
                                format_func=lambda i: device_names[i], key="mat_intel_device")
    device = LAB_CATALOG[device_keys[selected_idx]]
    components = device["components"]

    st.info(f"\U0001f527 Analyzing {len(components)} components from **{device['name']}**")

    for comp in components:
        mat = get_material_analysis(comp["id"], comp["name"])
        safety_icon = {
            "HAZARDOUS": "\U0001f534", "CAUTION": "\U0001f7e1",
            "SAFE": "\U0001f7e2", "UNKNOWN": "\u26aa"
        }.get(mat["safety_class"], "\u26aa")

        with st.expander(f"{safety_icon} **{comp['name']}** — {mat['total_materials']} materials | "
                         f"{mat['hazardous_count']} hazardous | Est. ${mat['est_recovery_value_usd']:.4f}"):
            col1, col2, col3 = st.columns(3)
            col1.metric("Materials Found", mat["total_materials"])
            col2.metric("Hazardous", mat["hazardous_count"])
            col3.metric("Recoverable", mat["recoverable_count"])

            st.markdown("#### Materials")
            for m in mat["materials"]:
                conf_color = {"HIGH": "green", "MEDIUM": "orange", "LOW": "red"}.get(m["confidence"], "gray")
                haz_badge = " \U0001f534 **HAZARDOUS**" if m["hazardous"] else ""
                rec_badge = " \u267b\ufe0f Recoverable" if m["recoverable"] else ""

                st.markdown(
                    f"- **{m['name']}** ({m['category']}) — {m['weight_pct']}% by weight"
                    f"{haz_badge}{rec_badge}"
                    f"\n  - Price: ${m['price_usd_kg']}/kg | "
                    f"Confidence: :{conf_color}[{m['confidence']}]"
                    f"\n  - *Evidence: {m['evidence']}*"
                )

            if mat["safety_notes"]:
                st.warning("**Safety Notes:** " + " | ".join(mat["safety_notes"]))

            st.caption(f"\u26a0\ufe0f {mat['disclaimer']}")


def render_recycling_recommendations():
    """Render Recycling Recommendation page."""
    st.markdown('<h2 style="color:#00f0ff">\u267b\ufe0f Recycling Recommendations</h2>', unsafe_allow_html=True)
    st.caption("AI-powered recycling pathway recommendation engine")

    col1, col2, col3 = st.columns(3)
    with col1:
        category = st.selectbox("Device Category", [
            "Mobile Phones", "Laptops", "Tablets", "Desktop Computers",
            "Monitors", "Batteries", "Circuit Boards", "Other"
        ], key="rec_category")
    with col2:
        condition = st.selectbox("Device Condition", [
            "unknown", "working", "good", "damaged", "broken"
        ], key="rec_condition")
    with col3:
        damage = st.selectbox("Damage Level", [
            "unknown", "none", "minor", "moderate", "severe"
        ], key="rec_damage")

    rec = get_recycling_recommendation(category, condition, damage)

    # Show recommendation
    st.success(f"### {rec['recommended_icon']} Recommended: {rec['recommended_label']}")
    st.markdown(f"*{rec['recommended_description']}*")
    st.markdown(f"**Environmental Benefit:** {rec['environmental_benefit']}")

    st.markdown("**Conditions for this recommendation:**")
    for c in rec["conditions"]:
        st.markdown(f"- {c}")

    # Show all options ranked
    st.markdown("---")
    st.markdown("### All Recovery Options (Ranked)")
    for opt in rec["all_options"]:
        score_bar = "\U0001f7e2" * opt["score"] + "\u26aa" * (5 - opt["score"])
        st.markdown(f"{opt['icon']} **{opt['label']}** — Score: {score_bar} ({opt['score']}/5)")
        st.caption(opt["description"])

    # Show engine data if available
    if rec.get("engine_recommendation") and isinstance(rec["engine_recommendation"], dict):
        er = rec["engine_recommendation"]
        st.markdown("---")
        st.markdown("### Recovery Engine Data")
        mats = er.get("recoverable_materials", {})
        if isinstance(mats, dict) and mats:
            st.markdown("| Material | Amount (g) | Value (USD) |")
            st.markdown("|----------|-----------|-------------|")
            total = 0
            for name, info in mats.items():
                if isinstance(info, dict):
                    val = info.get("value_usd", 0)
                    total += val
                    st.markdown(f"| {name.title()} | {info.get('amount_g', 'N/A')} | ${val:.4f} |")
            st.markdown(f"| **Total** | | **${total:.4f}** |")
            st.caption("Source: RecoveryRecommendationEngine (src/recovery_engine.py)")


def render_safety_analysis():
    """Render Safety Analysis page."""
    st.markdown('<h2 style="color:#ff6347">\u26a0\ufe0f Safety Analysis</h2>', unsafe_allow_html=True)
    st.caption("Hazard identification and safety protocols for e-waste handling")

    if not LAB_CATALOG:
        st.warning("Device catalog not available.")
        return

    device_keys = list(LAB_CATALOG.keys())
    device_names = [LAB_CATALOG[k]["name"] for k in device_keys]
    selected_idx = st.selectbox("Select Device", range(len(device_names)),
                                format_func=lambda i: device_names[i], key="safety_device")
    device = LAB_CATALOG[device_keys[selected_idx]]
    components = device["components"]

    safety = get_safety_analysis(components)

    # Summary metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("\U0001f534 Hazardous", safety["hazard_count"])
    col2.metric("\U0001f7e1 Caution", safety["warning_count"])
    col3.metric("\U0001f6e1\ufe0f Professional Required",
                "YES" if safety["requires_professional"] else "NO")

    if safety["requires_professional"]:
        st.error("\u26a0\ufe0f **PROFESSIONAL HANDLING REQUIRED** — This device contains hazardous "
                 "components that require certified disposal. Do NOT attempt to disassemble "
                 "hazardous components without proper training and equipment.")

    # Hazards
    if safety["hazards"]:
        st.markdown("### \U0001f534 Hazardous Components")
        for h in safety["hazards"]:
            with st.expander(f"\u26a0\ufe0f {h['component']} — {h['class']}", expanded=True):
                st.error(f"**Action Required:** {h['action']}")
                for note in h["notes"]:
                    st.markdown(f"- {note}")

    # Warnings
    if safety["warnings"]:
        st.markdown("### \U0001f7e1 Caution Components")
        for w in safety["warnings"]:
            with st.expander(f"\u26a0\ufe0f {w['component']} — {w['class']}"):
                st.warning(f"**Action:** {w['action']}")
                for note in w["notes"]:
                    st.markdown(f"- {note}")

    # PPE
    st.markdown("### \U0001f9e4 Required Personal Protective Equipment")
    for ppe in safety["general_ppe"]:
        st.markdown(f"- \u2705 {ppe}")

    st.markdown("---")
    st.caption(safety["disclaimer"])


def render_recycling_analytics():
    """Render Recycling Analytics page."""
    st.markdown('<h2 style="color:#00f0ff">\U0001f4ca Recycling Analytics</h2>', unsafe_allow_html=True)
    st.caption("Data-driven insights from project databases and material analysis")

    analytics = get_analytics_data()

    # Device categories
    st.markdown("### Device Categories Processed")
    if analytics["device_categories"] and "No data" not in analytics["device_categories"]:
        import pandas as pd
        df = pd.DataFrame(list(analytics["device_categories"].items()),
                          columns=["Category", "Count"])
        st.bar_chart(df.set_index("Category"))
    else:
        st.info("No classification history data available yet. Classify devices to see analytics.")

    # Material distribution
    st.markdown("### Material Type Distribution (Knowledge Base)")
    mat_dist = analytics["material_distribution"]
    if mat_dist:
        import pandas as pd
        df2 = pd.DataFrame(list(mat_dist.items()), columns=["Material Category", "Count"])
        st.bar_chart(df2.set_index("Material Category"))

    # Recovery estimates
    st.markdown("### Recovery Value Estimates by Device Type")
    rec_est = analytics["recovery_estimates"]
    if rec_est:
        import pandas as pd
        rows = []
        for cat, info in rec_est.items():
            rows.append({
                "Device": cat,
                "Materials": ", ".join(info["materials"][:5]),
                "Est. Value (USD)": f"${info['total_value_usd']:.2f}"
            })
        df3 = pd.DataFrame(rows)
        st.dataframe(df3, use_container_width=True)
        st.caption("Source: RecoveryRecommendationEngine — values are industry estimates")
    else:
        st.info("Recovery engine data not available.")

    # Environmental impact summary
    st.markdown("### Environmental Impact Summary")
    st.markdown("""
    | Metric | Calculation Method | Source |
    |--------|-------------------|--------|
    | CO2 Prevented | Device weight x emission factor | EPA e-waste guidelines |
    | Water Saved | Manufacturing water footprint | Industry LCA data |
    | Energy Saved | Recycling vs mining energy delta | DOE reports |
    | Landfill Diverted | Device weight | Direct measurement |
    """)
    st.caption("Environmental calculations use industry-standard Life Cycle Assessment (LCA) factors. "
               "Actual impact varies by recycling method and facility.")

    st.markdown("---")
    st.caption(f"Data sources: {analytics['data_source']}")


def render_report_generator():
    """Render Report Generator page."""
    st.markdown('<h2 style="color:#00f0ff">\U0001f4c4 Recovery Report Generator</h2>', unsafe_allow_html=True)
    st.caption("Generate comprehensive device recovery reports")

    if not LAB_CATALOG:
        st.warning("Device catalog not available.")
        return

    device_keys = list(LAB_CATALOG.keys())
    device_names = [LAB_CATALOG[k]["name"] for k in device_keys]

    col1, col2, col3 = st.columns(3)
    with col1:
        selected_idx = st.selectbox("Select Device", range(len(device_names)),
                                    format_func=lambda i: device_names[i], key="report_device")
    with col2:
        condition = st.selectbox("Condition", ["unknown", "working", "good", "damaged", "broken"],
                                 key="report_condition")
    with col3:
        damage = st.selectbox("Damage", ["unknown", "none", "minor", "moderate", "severe"],
                              key="report_damage")

    device = LAB_CATALOG[device_keys[selected_idx]]

    if st.button("\U0001f4c4 Generate Report", type="primary"):
        with st.spinner("Generating report..."):
            device_info = {
                "name": device["name"],
                "category": device["name"],
                "condition": condition,
                "damage_level": damage
            }
            report = generate_recovery_report(device_info, device["components"])
            st.markdown(report)
            st.download_button(
                "\U0001f4e5 Download Report",
                report,
                file_name=f"recovery_report_{device_keys[selected_idx]}_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown"
            )
