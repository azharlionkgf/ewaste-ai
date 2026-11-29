"""
AI Research Intelligence & Scientific Knowledge Engine
EcoReclaim AI Enterprise — Task 23

Research assistant for exploring e-waste technologies, scientific
knowledge, recycling methods and material recovery research using
available local datasets and project evidence.
"""

import os, json, pathlib, hashlib
from datetime import datetime

import pandas as pd
import numpy as np

# ── paths ────────────────────────────────────────────────────────────────
_BASE = pathlib.Path(__file__).resolve().parent.parent
_DATA = _BASE / "data"
_RESEARCH_DIR = _DATA / "research"
_RESEARCH_DIR.mkdir(parents=True, exist_ok=True)
_SAVED_REFS_FILE = _RESEARCH_DIR / "saved_references.json"
_SEARCH_HISTORY_FILE = _RESEARCH_DIR / "search_history.json"

# ══════════════════════════════════════════════════════════════════════════
# DATA SOURCE REGISTRY
# ══════════════════════════════════════════════════════════════════════════

_DATA_SOURCES = {
    "ewaste_dataset_4000.csv": {
        "description": "Primary e-waste device dataset with material composition, recycling and environmental data",
        "type": "Project Dataset",
        "records": None,  # loaded dynamically
        "topics": ["electronic_waste_classification", "material_recovery",
                    "environmental_impact", "battery_recycling", "component_identification"],
    },
    "pcb_component_dataset.csv": {
        "description": "PCB component detection dataset with metal content and recovery methods",
        "type": "Project Dataset",
        "records": None,
        "topics": ["pcb_recycling", "component_identification", "material_recovery",
                    "ai_waste_detection"],
    },
    "material_recovery_pricing.csv": {
        "description": "Material recovery pricing with 15 metals, recovery rates and methods",
        "type": "Project Dataset",
        "records": None,
        "topics": ["material_recovery", "critical_material_recovery",
                    "rare_earth_recovery", "circular_economy"],
    },
    "ewaste_recycling_analytics.csv": {
        "description": "Recycling facility analytics with efficiency, capacity and environmental scores",
        "type": "Project Dataset",
        "records": None,
        "topics": ["pcb_recycling", "environmental_impact", "circular_economy",
                    "emerging_technologies"],
    },
    "environmental_impact_data.csv": {
        "description": "Environmental impact records with CO2, water, energy savings by region and device type",
        "type": "Project Dataset",
        "records": None,
        "topics": ["environmental_impact", "circular_economy"],
    },
    "global_recycling_centers.csv": {
        "description": "Global recycling center directory with certifications and capacity",
        "type": "Project Dataset",
        "records": None,
        "topics": ["circular_economy", "pcb_recycling"],
    },
}

# ══════════════════════════════════════════════════════════════════════════
# RESEARCH TOPIC KNOWLEDGE BASE
# ══════════════════════════════════════════════════════════════════════════

_RESEARCH_TOPICS = {
    "electronic_waste_classification": {
        "title": "Electronic Waste Classification",
        "description": "Methods and standards for classifying electronic waste by device type, condition, material composition and recyclability.",
        "keywords": ["e-waste", "classification", "categorization", "device type", "WEEE", "waste electrical"],
        "project_evidence": {
            "dataset": "ewaste_dataset_4000.csv",
            "findings_method": "_get_classification_findings",
        },
    },
    "component_identification": {
        "title": "Electronic Component Identification",
        "description": "Techniques for identifying electronic components on PCBs including capacitors, resistors, ICs, connectors using computer vision and AI.",
        "keywords": ["component", "identification", "detection", "PCB", "IC", "capacitor", "resistor", "YOLO"],
        "project_evidence": {
            "dataset": "pcb_component_dataset.csv",
            "findings_method": "_get_component_findings",
        },
    },
    "pcb_recycling": {
        "title": "PCB Recycling Technologies",
        "description": "Methods for recycling printed circuit boards including mechanical separation, hydrometallurgical and pyrometallurgical processing.",
        "keywords": ["PCB", "recycling", "hydrometallurgical", "pyrometallurgical", "mechanical separation", "smelting"],
        "project_evidence": {
            "dataset": "pcb_component_dataset.csv",
            "findings_method": "_get_pcb_recycling_findings",
        },
    },
    "material_recovery": {
        "title": "Critical Material Recovery",
        "description": "Recovery of valuable materials from e-waste including copper, gold, silver, palladium and other precious metals.",
        "keywords": ["material recovery", "copper", "gold", "silver", "palladium", "precious metals", "metal extraction"],
        "project_evidence": {
            "dataset": "material_recovery_pricing.csv",
            "findings_method": "_get_material_recovery_findings",
        },
    },
    "battery_recycling": {
        "title": "Battery Recycling",
        "description": "Technologies and challenges in recycling lithium-ion, lead-acid and other battery types from electronic devices.",
        "keywords": ["battery", "lithium", "cobalt", "lead-acid", "lithium-ion", "battery pack", "energy storage"],
        "project_evidence": {
            "dataset": "ewaste_dataset_4000.csv",
            "findings_method": "_get_battery_findings",
        },
    },
    "rare_earth_recovery": {
        "title": "Rare Earth Element Recovery",
        "description": "Methods for recovering rare earth elements and critical minerals from electronic waste.",
        "keywords": ["rare earth", "indium", "gallium", "germanium", "tantalum", "platinum", "critical mineral"],
        "project_evidence": {
            "dataset": "material_recovery_pricing.csv",
            "findings_method": "_get_rare_earth_findings",
        },
    },
    "ai_waste_detection": {
        "title": "AI-Based Waste Detection",
        "description": "Application of computer vision, deep learning and machine learning for automated waste sorting and detection.",
        "keywords": ["AI", "deep learning", "computer vision", "YOLO", "CNN", "object detection", "image classification"],
        "project_evidence": {
            "dataset": "ewaste_classification_data.csv",
            "findings_method": "_get_ai_detection_findings",
        },
    },
    "environmental_impact": {
        "title": "Environmental Impact of E-Waste",
        "description": "Environmental effects of electronic waste including CO2 emissions, water contamination, soil pollution and health impacts.",
        "keywords": ["environmental", "CO2", "carbon", "pollution", "contamination", "health", "hazardous"],
        "project_evidence": {
            "dataset": "environmental_impact_data.csv",
            "findings_method": "_get_environmental_findings",
        },
    },
    "circular_economy": {
        "title": "Circular Economy for Electronics",
        "description": "Circular economy principles applied to electronics: design for recycling, repair, reuse, refurbishment and extended producer responsibility.",
        "keywords": ["circular economy", "reuse", "repair", "refurbishment", "EPR", "design for recycling", "sustainability"],
        "project_evidence": {
            "dataset": "ewaste_recycling_analytics.csv",
            "findings_method": "_get_circular_economy_findings",
        },
    },
    "robotic_disassembly": {
        "title": "Robotic Disassembly",
        "description": "Automated and robotic systems for e-waste disassembly, component separation and material sorting.",
        "keywords": ["robotic", "disassembly", "automation", "automated sorting", "robot"],
        "project_evidence": None,
    },
    "digital_twin": {
        "title": "Digital Twin Technologies",
        "description": "Digital twin and 3D modeling technologies for e-waste characterization and recycling process optimization.",
        "keywords": ["digital twin", "3D model", "simulation", "virtual", "modeling"],
        "project_evidence": None,
    },
    "emerging_technologies": {
        "title": "Emerging Recycling Technologies",
        "description": "Novel and emerging technologies in e-waste recycling including bioleaching, supercritical fluids, and plasma processing.",
        "keywords": ["bioleaching", "emerging", "novel", "supercritical", "plasma", "innovation", "electrochemical"],
        "project_evidence": {
            "dataset": "material_recovery_pricing.csv",
            "findings_method": "_get_emerging_tech_findings",
        },
    },
}

# ══════════════════════════════════════════════════════════════════════════
# DATA LOADERS (cached)
# ══════════════════════════════════════════════════════════════════════════

_cache = {}


def _load_csv(name):
    if name not in _cache:
        path = _DATA / name
        if path.exists():
            _cache[name] = pd.read_csv(path)
        else:
            _cache[name] = None
    return _cache[name]


# ══════════════════════════════════════════════════════════════════════════
# FINDINGS GENERATORS (project evidence from datasets)
# ══════════════════════════════════════════════════════════════════════════

def _get_classification_findings():
    df = _load_csv("ewaste_dataset_4000.csv")
    if df is None:
        return []
    cats = df["device_category"].value_counts().to_dict()
    conds = df["condition"].value_counts().to_dict()
    return [
        {"finding": "Device categories identified in dataset: " + ", ".join(sorted(cats.keys())),
         "evidence": f"{len(df)} devices across {len(cats)} categories",
         "source": "ewaste_dataset_4000.csv", "type": "Project Data"},
        {"finding": "Condition distribution: " + ", ".join(f"{k} ({v})" for k, v in sorted(conds.items(), key=lambda x: -x[1])),
         "evidence": f"{len(conds)} condition states identified",
         "source": "ewaste_dataset_4000.csv", "type": "Project Data"},
        {"finding": f"Average recyclable percentage: {df['recyclable_percentage'].mean():.1f}% (range {df['recyclable_percentage'].min()}-{df['recyclable_percentage'].max()}%)",
         "evidence": f"Calculated from {len(df)} records",
         "source": "ewaste_dataset_4000.csv", "type": "Project Data"},
    ]


def _get_component_findings():
    df = _load_csv("pcb_component_dataset.csv")
    if df is None:
        return []
    comps = df["component"].value_counts().head(10).to_dict()
    metals = df["primary_metal"].value_counts().to_dict()
    return [
        {"finding": f"Top components detected: {', '.join(list(comps.keys())[:8])}",
         "evidence": f"{len(df)} component records, {df['component'].nunique()} unique types",
         "source": "pcb_component_dataset.csv", "type": "Project Data"},
        {"finding": f"Primary metals in components: {', '.join(metals.keys())}",
         "evidence": f"Avg detection confidence: {df['detection_confidence'].mean():.2f}",
         "source": "pcb_component_dataset.csv", "type": "Project Data"},
    ]


def _get_pcb_recycling_findings():
    df = _load_csv("pcb_component_dataset.csv")
    if df is None:
        return []
    methods = df["recovery_method"].value_counts().to_dict()
    return [
        {"finding": f"Recovery methods in dataset: {', '.join(methods.keys())}",
         "evidence": f"Distribution: " + ", ".join(f"{k} ({v})" for k, v in methods.items()),
         "source": "pcb_component_dataset.csv", "type": "Project Data"},
        {"finding": f"Average metal content: {df['metal_content_pct'].mean():.2f}% per component",
         "evidence": f"Range: {df['metal_content_pct'].min():.1f}-{df['metal_content_pct'].max():.1f}%",
         "source": "pcb_component_dataset.csv", "type": "Project Data"},
    ]


def _get_material_recovery_findings():
    df = _load_csv("material_recovery_pricing.csv")
    if df is None:
        return []
    metals = df["metal"].unique().tolist()
    findings = [
        {"finding": f"Metals tracked: {', '.join(sorted(metals))} ({len(metals)} total)",
         "evidence": f"{len(df)} pricing records",
         "source": "material_recovery_pricing.csv", "type": "Project Data"},
    ]
    for metal in ["Gold", "Copper", "Silver"]:
        sub = df[df["metal"] == metal]
        if not sub.empty:
            findings.append({
                "finding": f"{metal}: avg price ${sub['market_price_usd_per_kg'].mean():.2f}/kg, avg recovery rate {sub['recovery_rate_pct'].mean():.1f}%",
                "evidence": f"{len(sub)} records, date range: {sub['date'].min()} to {sub['date'].max()}",
                "source": "material_recovery_pricing.csv", "type": "Project Data",
            })
    return findings


def _get_battery_findings():
    df = _load_csv("ewaste_dataset_4000.csv")
    if df is None:
        return []
    battery = df[df["device_category"] == "Battery Pack"]
    findings = []
    if not battery.empty:
        findings.append({
            "finding": f"Battery packs in dataset: {len(battery)} devices",
            "evidence": f"Avg lithium: {battery['lithium_g'].mean():.2f}g, Avg cobalt: {battery['cobalt_g'].mean():.2f}g",
            "source": "ewaste_dataset_4000.csv", "type": "Project Data",
        })
    li_total = df["lithium_g"].sum()
    co_total = df["cobalt_g"].sum()
    findings.append({
        "finding": f"Total lithium recoverable: {li_total:.1f}g, Total cobalt: {co_total:.1f}g across all devices",
        "evidence": f"Calculated from {len(df)} device records",
        "source": "ewaste_dataset_4000.csv", "type": "Project Data",
    })
    return findings


def _get_rare_earth_findings():
    df = _load_csv("material_recovery_pricing.csv")
    if df is None:
        return []
    rare = ["Indium", "Gallium", "Germanium", "Tantalum", "Platinum"]
    findings = []
    for metal in rare:
        sub = df[df["metal"] == metal]
        if not sub.empty:
            findings.append({
                "finding": f"{metal}: avg price ${sub['market_price_usd_per_kg'].mean():.2f}/kg, {len(sub)} records",
                "evidence": f"Recovery rate: {sub['recovery_rate_pct'].mean():.1f}%",
                "source": "material_recovery_pricing.csv", "type": "Project Data",
            })
    return findings


def _get_ai_detection_findings():
    df = _load_csv("ewaste_classification_data.csv")
    if df is None:
        return []
    findings = [
        {"finding": f"Classification dataset: {len(df)} records for AI training",
         "evidence": f"Columns: {', '.join(list(df.columns)[:8])}",
         "source": "ewaste_classification_data.csv", "type": "Project Data"},
    ]
    pcb = _load_csv("pcb_component_dataset.csv")
    if pcb is not None:
        findings.append({
            "finding": f"PCB component detection: {len(pcb)} annotated samples, avg confidence {pcb['detection_confidence'].mean():.3f}",
            "evidence": f"{pcb['component'].nunique()} component types, {pcb['pcb_type'].nunique()} PCB types",
            "source": "pcb_component_dataset.csv", "type": "Project Data",
        })
    return findings


def _get_environmental_findings():
    df = _load_csv("environmental_impact_data.csv")
    if df is None:
        return []
    return [
        {"finding": f"Total CO2 saved: {df['co2_saved_kg'].sum():.1f} kg across {len(df)} records",
         "evidence": f"Water saved: {df['water_saved_liters'].sum():.0f} liters, Landfill diverted: {df['landfill_diverted_kg'].sum():.1f} kg",
         "source": "environmental_impact_data.csv", "type": "Project Data"},
        {"finding": f"Energy saved: {df['energy_saved_kwh'].sum():.1f} kWh, Trees equivalent: {df['trees_equivalent'].sum():.0f}",
         "evidence": f"Regions: {df['region'].nunique()}, Device types: {df['device_type'].nunique()}",
         "source": "environmental_impact_data.csv", "type": "Project Data"},
    ]


def _get_circular_economy_findings():
    df = _load_csv("ewaste_recycling_analytics.csv")
    if df is None:
        return []
    return [
        {"finding": f"Recycling efficiency: avg {df['efficiency_pct'].mean():.1f}% across {df['city'].nunique()} facility cities",
         "evidence": f"Total processed: {df['processed_kg'].sum():.0f} kg from {df['input_kg'].sum():.0f} kg input",
         "source": "ewaste_recycling_analytics.csv", "type": "Project Data"},
        {"finding": f"Environmental score: avg {df['environmental_score'].mean():.1f}/100",
         "evidence": f"CO2 saved: {df['co2_saved_kg'].sum():.0f} kg, {len(df)} facility records",
         "source": "ewaste_recycling_analytics.csv", "type": "Project Data"},
    ]


def _get_emerging_tech_findings():
    df = _load_csv("material_recovery_pricing.csv")
    if df is None:
        return []
    if "recovery_method" in df.columns:
        methods = df["recovery_method"].value_counts().to_dict()
        return [
            {"finding": f"Recovery methods documented: {', '.join(methods.keys())}",
             "evidence": f"Distribution across {len(df)} pricing records",
             "source": "material_recovery_pricing.csv", "type": "Project Data"},
        ]
    return []


_FINDINGS_MAP = {
    "_get_classification_findings": _get_classification_findings,
    "_get_component_findings": _get_component_findings,
    "_get_pcb_recycling_findings": _get_pcb_recycling_findings,
    "_get_material_recovery_findings": _get_material_recovery_findings,
    "_get_battery_findings": _get_battery_findings,
    "_get_rare_earth_findings": _get_rare_earth_findings,
    "_get_ai_detection_findings": _get_ai_detection_findings,
    "_get_environmental_findings": _get_environmental_findings,
    "_get_circular_economy_findings": _get_circular_economy_findings,
    "_get_emerging_tech_findings": _get_emerging_tech_findings,
}


# ══════════════════════════════════════════════════════════════════════════
# SEARCH ENGINE
# ══════════════════════════════════════════════════════════════════════════

def search_research(query):
    """Search research topics and project evidence for a query."""
    query_lower = query.lower().strip()
    if not query_lower:
        return {"results": [], "query": query}

    results = []
    for topic_id, topic in _RESEARCH_TOPICS.items():
        score = 0
        # keyword matching
        for kw in topic["keywords"]:
            if kw.lower() in query_lower:
                score += 10
            elif any(w in kw.lower() for w in query_lower.split()):
                score += 3

        # title/description matching
        if query_lower in topic["title"].lower():
            score += 15
        for word in query_lower.split():
            if word in topic["description"].lower():
                score += 2

        if score > 0:
            entry = {
                "topic_id": topic_id,
                "title": topic["title"],
                "description": topic["description"],
                "relevance_score": score,
                "has_project_evidence": topic["project_evidence"] is not None,
            }
            # get findings if available
            if topic["project_evidence"]:
                method_name = topic["project_evidence"]["findings_method"]
                fn = _FINDINGS_MAP.get(method_name)
                if fn:
                    entry["findings"] = fn()
                    entry["dataset"] = topic["project_evidence"]["dataset"]
            results.append(entry)

    results.sort(key=lambda x: -x["relevance_score"])
    return {"query": query, "results_count": len(results), "results": results}


def get_topic_details(topic_id):
    """Get full details for a research topic including project evidence."""
    topic = _RESEARCH_TOPICS.get(topic_id)
    if not topic:
        return {"error": f"Topic '{topic_id}' not found"}

    result = {
        "topic_id": topic_id,
        "title": topic["title"],
        "description": topic["description"],
        "keywords": topic["keywords"],
        "findings": [],
        "data_sources": [],
        "knowledge_gaps": [],
    }

    if topic["project_evidence"]:
        method_name = topic["project_evidence"]["findings_method"]
        fn = _FINDINGS_MAP.get(method_name)
        if fn:
            result["findings"] = fn()
        result["data_sources"].append({
            "name": topic["project_evidence"]["dataset"],
            "type": "Project Dataset",
        })
    else:
        result["knowledge_gaps"].append(
            "No project dataset directly covers this topic. "
            "External research data would be needed."
        )

    return result


def get_all_topics():
    """Return list of all research topics with availability info."""
    topics = []
    for tid, t in _RESEARCH_TOPICS.items():
        topics.append({
            "topic_id": tid,
            "title": t["title"],
            "description": t["description"],
            "has_project_data": t["project_evidence"] is not None,
            "keyword_count": len(t["keywords"]),
        })
    return topics


def get_data_source_summary():
    """Return summary of all available data sources."""
    sources = []
    for name, info in _DATA_SOURCES.items():
        df = _load_csv(name)
        record_count = len(df) if df is not None else 0
        sources.append({
            "name": name,
            "description": info["description"],
            "type": info["type"],
            "records": record_count,
            "available": df is not None,
            "topics": info["topics"],
        })
    return sources


# ══════════════════════════════════════════════════════════════════════════
# SAVED REFERENCES
# ══════════════════════════════════════════════════════════════════════════

def save_reference(title, topic_id, notes="", findings=None):
    """Save a research reference."""
    refs = _load_saved_references()
    ref = {
        "id": hashlib.md5((title + topic_id + datetime.now().isoformat()).encode()).hexdigest()[:12],
        "title": title,
        "topic_id": topic_id,
        "notes": notes,
        "findings_count": len(findings) if findings else 0,
        "saved_at": datetime.now().isoformat(),
    }
    refs.append(ref)
    _SAVED_REFS_FILE.write_text(json.dumps(refs, indent=2), encoding="utf-8")
    return ref["id"]


def _load_saved_references():
    if _SAVED_REFS_FILE.exists():
        try:
            return json.loads(_SAVED_REFS_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def get_saved_references():
    """Return all saved references."""
    return _load_saved_references()


def delete_reference(ref_id):
    """Delete a saved reference by ID."""
    refs = _load_saved_references()
    refs = [r for r in refs if r["id"] != ref_id]
    _SAVED_REFS_FILE.write_text(json.dumps(refs, indent=2), encoding="utf-8")


# ══════════════════════════════════════════════════════════════════════════
# TECHNOLOGY COMPARISON
# ══════════════════════════════════════════════════════════════════════════

def compare_recovery_methods():
    """Compare recovery methods from available datasets."""
    pricing = _load_csv("material_recovery_pricing.csv")
    pcb = _load_csv("pcb_component_dataset.csv")

    comparisons = []

    if pricing is not None and "recovery_method" in pricing.columns:
        for method in pricing["recovery_method"].unique():
            sub = pricing[pricing["recovery_method"] == method]
            comparisons.append({
                "method": str(method),
                "avg_recovery_rate_pct": round(float(sub["recovery_rate_pct"].mean()), 1),
                "metals_applicable": sub["metal"].nunique(),
                "avg_price_usd_per_kg": round(float(sub["market_price_usd_per_kg"].mean()), 2),
                "records": int(len(sub)),
                "source": "material_recovery_pricing.csv",
            })

    return {
        "methods": len(comparisons),
        "data": sorted(comparisons, key=lambda x: -x["avg_recovery_rate_pct"]),
        "source": "material_recovery_pricing.csv",
        "note": "Recovery rates and prices from project dataset, not independently verified.",
    }


# ══════════════════════════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════════════════════════

def export_research_data(fmt="csv"):
    """Export research topic summaries."""
    topics = get_all_topics()
    if fmt == "json":
        return json.dumps(topics, indent=2, default=str)
    df = pd.DataFrame(topics)
    return df.to_csv(index=False)


def generate_research_report(topic_id=None):
    """Generate a research report for a topic or all topics."""
    lines = [
        "# AI Research Intelligence Report",
        "",
        "**Generated:** " + datetime.now().strftime("%Y-%m-%d %H:%M"),
        "**System:** EcoReclaim AI Enterprise",
        "",
    ]

    if topic_id:
        detail = get_topic_details(topic_id)
        if "error" in detail:
            return detail["error"]
        lines.append("## " + detail["title"])
        lines.append("")
        lines.append(detail["description"])
        lines.append("")
        if detail["findings"]:
            lines.append("### Project Evidence")
            lines.append("")
            for f in detail["findings"]:
                lines.append("- **" + f["finding"] + "**")
                lines.append("  - Evidence: " + f["evidence"])
                lines.append("  - Source: " + f["source"] + " (" + f["type"] + ")")
                lines.append("")
        if detail["knowledge_gaps"]:
            lines.append("### Knowledge Gaps")
            for g in detail["knowledge_gaps"]:
                lines.append("- " + g)
    else:
        lines.append("## Research Topics Overview")
        lines.append("")
        topics = get_all_topics()
        for t in topics:
            has_data = "✅" if t["has_project_data"] else "❌"
            lines.append("- **" + t["title"] + "** " + has_data)
            lines.append("  - " + t["description"])
            lines.append("")

    lines.extend([
        "",
        "---",
        "",
        "**Disclaimer:** All findings sourced from project datasets. "
        "No external research papers cited without verification. "
        "Project evidence should not be presented as peer-reviewed research.",
    ])

    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════════
# STREAMLIT UI
# ══════════════════════════════════════════════════════════════════════════

def render_research_intelligence():
    """Main Streamlit UI for Research Intelligence."""
    try:
        import streamlit as st
    except ImportError:
        return

    st.markdown("""
    <style>
    .research-card {
        background: linear-gradient(135deg, #f3e5f5 0%, #e1bee7 100%);
        border-radius: 12px; padding: 16px; margin: 8px 0;
        border-left: 4px solid #7b1fa2;
    }
    .finding-card {
        background: #f5f5f5; border-radius: 8px; padding: 12px;
        margin: 6px 0; border-left: 3px solid #1976d2;
    }
    .source-tag {
        display: inline-block; background: #e3f2fd; color: #1565c0;
        padding: 2px 8px; border-radius: 4px; font-size: 0.7rem;
        margin: 2px;
    }
    </style>
    """, unsafe_allow_html=True)

    tabs = st.tabs([
        "🔍 Research Search",
        "📚 Topic Explorer",
        "🔬 Technology Comparison",
        "💾 Saved References",
        "📋 Report & Export",
    ])

    with tabs[0]:
        _render_search(st)
    with tabs[1]:
        _render_topics(st)
    with tabs[2]:
        _render_comparison(st)
    with tabs[3]:
        _render_saved(st)
    with tabs[4]:
        _render_report_tab(st)


def _render_search(st):
    """Render research search interface."""
    st.markdown("### 🔍 Research Search")
    query = st.text_input("Enter research question or topic:", placeholder="e.g., copper recovery methods, PCB recycling, battery lithium")

    if query:
        results = search_research(query)
        st.markdown(f"**Found {results['results_count']} matching topics**")

        for r in results["results"]:
            with st.expander("📖 " + r["title"] + " (score: " + str(r["relevance_score"]) + ")", expanded=r["relevance_score"] > 10):
                st.markdown(r["description"])
                if r.get("findings"):
                    st.markdown("#### Project Evidence")
                    for f in r["findings"]:
                        st.markdown(
                            '<div class="finding-card">'
                            "<b>" + f["finding"] + "</b><br>"
                            "<small>Evidence: " + f["evidence"] + "</small><br>"
                            '<span class="source-tag">' + f["source"] + "</span> "
                            '<span class="source-tag">' + f["type"] + "</span>"
                            "</div>",
                            unsafe_allow_html=True,
                        )
                elif not r["has_project_evidence"]:
                    st.info("No project dataset directly covers this topic.")


def _render_topics(st):
    """Render topic explorer."""
    st.markdown("### 📚 Research Topic Explorer")

    sources = get_data_source_summary()
    st.markdown("#### 📊 Available Data Sources")
    src_rows = []
    for s in sources:
        src_rows.append({
            "Dataset": s["name"],
            "Records": s["records"],
            "Available": "✅" if s["available"] else "❌",
            "Topics Covered": len(s["topics"]),
        })
    st.dataframe(pd.DataFrame(src_rows), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("#### 📖 Research Topics")

    topics = get_all_topics()
    selected = st.selectbox("Select Topic", [t["title"] for t in topics])

    if selected:
        topic_id = [t["topic_id"] for t in topics if t["title"] == selected][0]
        detail = get_topic_details(topic_id)

        st.markdown("**" + detail["title"] + "**")
        st.markdown(detail["description"])
        st.markdown("**Keywords:** " + ", ".join(detail["keywords"]))

        if detail["findings"]:
            st.markdown("#### Project Evidence (" + str(len(detail["findings"])) + " findings)")
            for f in detail["findings"]:
                st.markdown(
                    '<div class="finding-card">'
                    "<b>" + f["finding"] + "</b><br>"
                    "<small>" + f["evidence"] + "</small><br>"
                    '<span class="source-tag">' + f["source"] + "</span>"
                    "</div>",
                    unsafe_allow_html=True,
                )

        if detail["knowledge_gaps"]:
            st.warning("**Knowledge Gaps:** " + " | ".join(detail["knowledge_gaps"]))


def _render_comparison(st):
    """Render technology comparison."""
    st.markdown("### 🔬 Recovery Method Comparison")

    comp = compare_recovery_methods()
    if comp["methods"] == 0:
        st.error("No recovery method data available.")
        return

    comp_df = pd.DataFrame(comp["data"])
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    st.markdown("#### Recovery Rate by Method")
    chart_df = comp_df.set_index("method")[["avg_recovery_rate_pct"]].sort_values("avg_recovery_rate_pct", ascending=True)
    st.bar_chart(chart_df)

    st.caption(comp["note"])


def _render_saved(st):
    """Render saved references."""
    st.markdown("### 💾 Saved Research References")
    refs = get_saved_references()
    if not refs:
        st.info("No saved references yet. Search and save references from the Research Search tab.")
    else:
        for r in refs:
            st.markdown(
                "- **" + r["title"] + "** (Topic: " + r["topic_id"]
                + ") — Saved: " + r["saved_at"][:10]
            )
            if r.get("notes"):
                st.caption(r["notes"])


def _render_report_tab(st):
    """Render report and export tab."""
    st.markdown("### 📋 Research Report")

    topics = get_all_topics()
    report_scope = st.selectbox(
        "Report Scope",
        ["All Topics"] + [t["title"] for t in topics],
    )

    topic_id = None
    if report_scope != "All Topics":
        topic_id = [t["topic_id"] for t in topics if t["title"] == report_scope][0]

    report_text = generate_research_report(topic_id)
    st.markdown(report_text)

    st.markdown("---")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button(
            "📥 Report (MD)", data=report_text,
            file_name="research_report_" + datetime.now().strftime("%Y%m%d") + ".md",
            mime="text/markdown",
        )
    with c2:
        csv_data = export_research_data("csv")
        st.download_button(
            "📥 Topics CSV", data=csv_data,
            file_name="research_topics_" + datetime.now().strftime("%Y%m%d") + ".csv",
            mime="text/csv",
        )
    with c3:
        json_data = export_research_data("json")
        st.download_button(
            "📥 Topics JSON", data=json_data,
            file_name="research_topics_" + datetime.now().strftime("%Y%m%d") + ".json",
            mime="application/json",
        )
