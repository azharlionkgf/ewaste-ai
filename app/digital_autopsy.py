"""
EcoReclaim AI — Digital Autopsy Module
Professional AI-powered e-waste forensic analysis.
Analyzes uploaded images to detect components, damage, and generates forensic reports.
"""
import streamlit as st
import os
import sys
import json
import base64
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, PROJECT_ROOT)

# ═══════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════

ALLOWED_TYPES = ['jpg', 'jpeg', 'png', 'webp']
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

EWASTE_CATEGORIES = [
    'Mobile Phones', 'Laptops', 'Desktop Computers', 'Tablets',
    'Monitors/Displays', 'Televisions', 'Printers', 'Batteries',
    'PCBs/Circuit Boards', 'Cables & Wires', 'Small Appliances',
    'Large Appliances', 'Lighting Equipment', 'Audio/Video Equipment',
    'Networking Equipment'
]

# Component knowledge base - what CAN be visible externally per category
VISIBLE_COMPONENT_DB = {
    "Mobile Phones": {
        "components": ["Screen/Display", "Back Cover", "Camera Lens", "Charging Port", "Speaker Grille",
                       "Volume Buttons", "Power Button", "SIM Tray", "Antenna Band", "Flash LED"],
        "internal_note": "Battery, motherboard, internal sensors are NOT visible from outside."
    },
    "Laptops": {
        "components": ["Screen/Display", "Keyboard", "Trackpad", "Hinges", "Chassis/Frame", "USB Ports",
                       "Power Jack", "Display Bezel", "Webcam", "Ventilation Grille", "Screws"],
        "internal_note": "RAM, SSD, CPU, battery are NOT visible without opening."
    },
    "Desktop Computers": {
        "components": ["Case/Chassis", "Power Supply Unit", "Front Panel", "USB Ports", "Power Button",
                       "Ventilation Fan", "Drive Bays", "Expansion Slots", "Rear I/O Panel"],
        "internal_note": "Motherboard, CPU, GPU, RAM are NOT visible from outside."
    },
    "Tablets": {
        "components": ["Screen/Display", "Back Cover", "Camera Lens", "Charging Port", "Speaker",
                       "Volume Buttons", "Home Button"],
        "internal_note": "Battery, processor are NOT visible from outside."
    },
    "PCBs/Circuit Boards": {
        "components": ["PCB Board", "Capacitors", "Resistors", "ICs/Chips", "Connectors",
                       "Solder Points", "Heat Sink", "Traces/Copper Paths"],
        "internal_note": "Component values and internal IC structures are not determinable from photos."
    },
    "Batteries": {
        "components": ["Battery Cell", "Casing", "Terminal Contacts", "Label/Rating", "Protection Circuit"],
        "internal_note": "Internal chemistry details require lab analysis."
    },
    "Monitors/Displays": {
        "components": ["Screen Panel", "Bezel/Frame", "Stand/Mount", "Power Button", "Input Ports",
                       "Ventilation", "Power Cord Port"],
        "internal_note": "Backlight, driver board, power supply are internal."
    },
    "default": {
        "components": ["Chassis/Housing", "Power Connection", "Buttons/Controls", "Ports/Connectors",
                       "Display/Indicator", "Ventilation"],
        "internal_note": "Internal components require physical disassembly to assess."
    }
}

DAMAGE_CATEGORIES = {
    "screen_damage": {"label": "Screen Damage", "icon": "📱", "severity": "HIGH",
                      "description": "Cracked, shattered, or non-functional display"},
    "physical_damage": {"label": "Physical Damage", "icon": "💥", "severity": "HIGH",
                        "description": "Dents, bends, broken parts"},
    "corrosion": {"label": "Corrosion/Oxidation", "icon": "🟤", "severity": "MEDIUM",
                  "description": "Rust, oxidation, or chemical damage"},
    "water_damage": {"label": "Water Damage", "icon": "💧", "severity": "HIGH",
                     "description": "Water stains, mineral deposits, swelling"},
    "burn_damage": {"label": "Burn/Heat Damage", "icon": "🔥", "severity": "CRITICAL",
                    "description": "Burn marks, melting, discoloration from heat"},
    "missing_parts": {"label": "Missing Parts", "icon": "❓", "severity": "MEDIUM",
                      "description": "Visibly absent components or covers"},
    "wear": {"label": "Normal Wear", "icon": "⏳", "severity": "LOW",
             "description": "Scratches, fading, worn surfaces"},
    "battery_swelling": {"label": "Battery Swelling", "icon": "⚠️", "severity": "CRITICAL",
                         "description": "Swollen or deformed battery - SAFETY HAZARD"},
    "none": {"label": "No Visible Damage", "icon": "✅", "severity": "NONE",
             "description": "Device appears intact"}
}

# ═══════════════════════════════════════════════════════════
# AUTOPSY PROMPT - Detailed forensic analysis prompt
# ═══════════════════════════════════════════════════════════

AUTOPSY_PROMPT = """You are a certified e-waste forensic analyst performing a Digital Autopsy on an electronic device.
Analyze this image with extreme precision. Report ONLY what you can actually observe.

Respond ONLY in valid JSON with these exact keys:
{
    "device_category": "one of: Mobile Phones, Laptops, Desktop Computers, Tablets, Monitors/Displays, Televisions, Printers, Batteries, PCBs/Circuit Boards, Cables & Wires, Small Appliances, Large Appliances, Lighting Equipment, Audio/Video Equipment, Networking Equipment, Unknown",
    "brand": "identified brand name or 'Unknown'",
    "model": "identified model or 'Unknown'",
    "confidence": 0.85,
    "overall_condition": "Excellent / Good / Fair / Poor / Critical / Non-functional",
    "condition_score": 7,
    "components_detected": [
        {
            "name": "component name",
            "condition": "Intact / Damaged / Missing / Degraded",
            "confidence": 0.9,
            "damage_type": "none / screen_damage / physical_damage / corrosion / water_damage / burn_damage / wear / battery_swelling",
            "notes": "specific observation about this component"
        }
    ],
    "damage_findings": [
        {
            "type": "damage type from: screen_damage, physical_damage, corrosion, water_damage, burn_damage, missing_parts, wear, battery_swelling, none",
            "location": "where on the device",
            "severity": "CRITICAL / HIGH / MEDIUM / LOW / NONE",
            "description": "detailed description of the damage"
        }
    ],
    "hazard_assessment": {
        "battery_visible": true,
        "battery_condition": "Normal / Swollen / Leaking / Damaged / Not visible",
        "hazardous_materials_visible": ["list of visible hazardous elements or 'None visible'"],
        "safety_risk_level": "CRITICAL / HIGH / MEDIUM / LOW / NONE",
        "safety_notes": "specific safety observations"
    },
    "recyclability_assessment": {
        "reuse_potential": "High / Medium / Low / None",
        "parts_harvest_potential": "High / Medium / Low",
        "recyclable_materials_visible": ["metal", "plastic", "glass", "copper", "etc."],
        "estimated_material_grade": "A / B / C / D"
    },
    "forensic_summary": "3-5 sentence professional forensic summary of the device's condition, notable findings, and recommended next steps",
    "evidence_quality": "Clear / Partially Clear / Poor - based on image quality"
}

CRITICAL FORENSIC RULES:
1. ONLY report what you can ACTUALLY SEE in the image.
2. NEVER claim to see internal components (RAM, CPU, battery internals) from an external photo.
3. If image quality is poor, lower all confidence scores.
4. If you cannot identify something, mark confidence below 0.3.
5. Battery observations: only if battery is VISIBLE (exposed, removed, or clearly swollen).
6. Distinguish between VERIFIED observations and ESTIMATED assessments.
7. condition_score: 1 (destroyed) to 10 (like new).
8. Be conservative - it is better to report uncertainty than to fabricate findings."""


# ═══════════════════════════════════════════════════════════
# GEMINI API INTEGRATION
# ═══════════════════════════════════════════════════════════

def _get_gemini_model():
    """Get Gemini vision model for autopsy analysis."""
    try:
        import google.generativeai as genai
        key = ""
        try:
            key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            pass
        if not key:
            key = os.environ.get("GEMINI_API_KEY", "")
        if not key:
            return None, "No Gemini API key configured."
        
        genai.configure(api_key=key)
        
        for model_name in ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro-vision"]:
            try:
                model = genai.GenerativeModel(model_name)
                return model, None
            except Exception:
                continue
        return None, "No compatible Gemini model available."
    except ImportError:
        return None, "google-generativeai package not installed."
    except Exception as e:
        return None, f"Gemini init error: {str(e)}"


def _run_autopsy_analysis(model, image_bytes, mime_type):
    """Send image to Gemini for forensic autopsy analysis."""
    try:
        import google.generativeai as genai
        image_part = {"mime_type": mime_type, "data": image_bytes}
        response = model.generate_content([AUTOPSY_PROMPT, image_part])
        
        if response and response.text:
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            result = json.loads(text)
            return result, None
        return None, "Gemini returned empty response."
    except json.JSONDecodeError:
        return {
            "device_category": "Unknown", "brand": "Unknown", "model": "Unknown",
            "confidence": 0.0, "overall_condition": "Unknown", "condition_score": 0,
            "components_detected": [], "damage_findings": [],
            "hazard_assessment": {"battery_visible": False, "battery_condition": "Not visible",
                                  "hazardous_materials_visible": [], "safety_risk_level": "Unknown",
                                  "safety_notes": "Analysis incomplete"},
            "recyclability_assessment": {"reuse_potential": "Unknown", "parts_harvest_potential": "Unknown",
                                        "recyclable_materials_visible": [], "estimated_material_grade": "D"},
            "forensic_summary": response.text if response else "Failed to parse response.",
            "evidence_quality": "Poor"
        }, "Warning: Response was not valid JSON."
    except Exception as e:
        return None, f"Gemini API error: {str(e)}"


def _generate_heuristic_autopsy(image_bytes):
    """Generate basic autopsy findings without AI when Gemini is unavailable."""
    size_kb = len(image_bytes) / 1024
    return {
        "device_category": "Unknown",
        "brand": "Unknown",
        "model": "Unknown",
        "confidence": 0.15,
        "overall_condition": "Unknown",
        "condition_score": 5,
        "components_detected": [
            {"name": "Device Housing/Chassis", "condition": "Unknown", "confidence": 0.2,
             "damage_type": "none", "notes": "AI analysis unavailable - visual inspection needed"}
        ],
        "damage_findings": [
            {"type": "none", "location": "Overall", "severity": "Unknown",
             "description": "Damage assessment requires AI analysis or manual inspection"}
        ],
        "hazard_assessment": {
            "battery_visible": False, "battery_condition": "Not visible",
            "hazardous_materials_visible": ["Cannot determine without AI analysis"],
            "safety_risk_level": "Unknown",
            "safety_notes": "Manual safety inspection recommended"
        },
        "recyclability_assessment": {
            "reuse_potential": "Unknown", "parts_harvest_potential": "Unknown",
            "recyclable_materials_visible": ["Cannot determine"], "estimated_material_grade": "D"
        },
        "forensic_summary": f"Image received ({size_kb:.0f}KB). AI analysis unavailable - Gemini API key not configured. "
                           "Manual forensic inspection recommended. Device category, damage, and component status "
                           "cannot be determined without AI vision analysis.",
        "evidence_quality": "Not Analyzed",
        "_heuristic": True
    }


# ═══════════════════════════════════════════════════════════
# VALIDATION
# ═══════════════════════════════════════════════════════════

def validate_upload(uploaded_file):
    """Validate uploaded file for autopsy."""
    if uploaded_file is None:
        return False, "No file uploaded."
    ext = uploaded_file.name.rsplit('.', 1)[-1].lower() if '.' in uploaded_file.name else ''
    if ext not in ALLOWED_TYPES:
        return False, f"Invalid file type '.{ext}'. Allowed: {', '.join(ALLOWED_TYPES)}"
    uploaded_file.seek(0, 2)
    size = uploaded_file.tell()
    uploaded_file.seek(0)
    if size > MAX_FILE_SIZE_BYTES:
        return False, f"File too large ({size/1024/1024:.1f}MB). Max: {MAX_FILE_SIZE_MB}MB."
    if size == 0:
        return False, "File is empty."
    return True, "Valid"


# ═══════════════════════════════════════════════════════════
# REPORT GENERATION
# ═══════════════════════════════════════════════════════════

def generate_autopsy_report_md(result, filename):
    """Generate a professional markdown autopsy report."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    category = result.get("device_category", "Unknown")
    brand = result.get("brand", "Unknown")
    model = result.get("model", "Unknown")
    confidence = result.get("confidence", 0)
    condition = result.get("overall_condition", "Unknown")
    score = result.get("condition_score", 0)
    summary = result.get("forensic_summary", "No summary.")
    evidence_q = result.get("evidence_quality", "Unknown")
    is_heuristic = result.get("_heuristic", False)

    lines = []
    lines.append("# DIGITAL AUTOPSY REPORT")
    lines.append(f"### EcoReclaim AI Enterprise — Forensic Analysis")
    lines.append("")
    lines.append(f"| Field | Value |")
    lines.append(f"|-------|-------|")
    lines.append(f"| **Report ID** | DA-{datetime.now().strftime('%Y%m%d%H%M%S')} |")
    lines.append(f"| **Date** | {now} |")
    lines.append(f"| **Source Image** | {filename} |")
    lines.append(f"| **Analysis Method** | {'Heuristic (No AI)' if is_heuristic else 'Gemini Vision AI'} |")
    lines.append(f"| **Evidence Quality** | {evidence_q} |")
    lines.append("")

    lines.append("## 1. Device Identification")
    lines.append(f"| Parameter | Value | Confidence |")
    lines.append(f"|-----------|-------|------------|")
    lines.append(f"| **Category** | {category} | {confidence*100:.0f}% |")
    lines.append(f"| **Brand** | {brand} | {'VERIFIED' if confidence > 0.7 else 'ESTIMATED'} |")
    lines.append(f"| **Model** | {model} | {'VERIFIED' if confidence > 0.8 else 'ESTIMATED'} |")
    lines.append(f"| **Condition** | {condition} | Score: {score}/10 |")
    lines.append("")

    # Components
    components = result.get("components_detected", [])
    lines.append("## 2. Component Analysis")
    if components:
        lines.append(f"| Component | Condition | Confidence | Damage | Status |")
        lines.append(f"|-----------|-----------|------------|--------|--------|")
        for comp in components:
            conf = comp.get("confidence", 0)
            status = "VERIFIED" if conf >= 0.7 else ("ESTIMATED" if conf >= 0.4 else "NOT VERIFIED")
            lines.append(f"| {comp.get('name', 'Unknown')} | {comp.get('condition', 'Unknown')} | "
                        f"{conf*100:.0f}% | {comp.get('damage_type', 'none')} | {status} |")
    else:
        lines.append("No components detected.")
    lines.append("")

    # Damage
    findings = result.get("damage_findings", [])
    lines.append("## 3. Damage Assessment")
    if findings:
        lines.append(f"| Type | Location | Severity | Description |")
        lines.append(f"|------|----------|----------|-------------|")
        for f_item in findings:
            lines.append(f"| {f_item.get('type', 'Unknown')} | {f_item.get('location', 'N/A')} | "
                        f"{f_item.get('severity', 'Unknown')} | {f_item.get('description', 'N/A')} |")
    else:
        lines.append("No damage findings recorded.")
    lines.append("")

    # Hazard
    hazard = result.get("hazard_assessment", {})
    lines.append("## 4. Hazard Assessment")
    lines.append(f"| Parameter | Finding |")
    lines.append(f"|-----------|---------|")
    lines.append(f"| **Battery Visible** | {'Yes' if hazard.get('battery_visible') else 'No'} |")
    lines.append(f"| **Battery Condition** | {hazard.get('battery_condition', 'N/A')} |")
    lines.append(f"| **Safety Risk Level** | {hazard.get('safety_risk_level', 'Unknown')} |")
    lines.append(f"| **Hazardous Materials** | {', '.join(hazard.get('hazardous_materials_visible', ['None']))} |")
    lines.append(f"| **Safety Notes** | {hazard.get('safety_notes', 'N/A')} |")
    lines.append("")

    # Recyclability
    recy = result.get("recyclability_assessment", {})
    lines.append("## 5. Recyclability Assessment")
    lines.append(f"| Parameter | Assessment |")
    lines.append(f"|-----------|-----------|")
    lines.append(f"| **Reuse Potential** | {recy.get('reuse_potential', 'Unknown')} |")
    lines.append(f"| **Parts Harvest** | {recy.get('parts_harvest_potential', 'Unknown')} |")
    lines.append(f"| **Material Grade** | {recy.get('estimated_material_grade', 'D')} |")
    lines.append(f"| **Recyclable Materials** | {', '.join(recy.get('recyclable_materials_visible', ['N/A']))} |")
    lines.append("")

    lines.append("## 6. Forensic Summary")
    lines.append(f"> {summary}")
    lines.append("")

    lines.append("---")
    lines.append("*This report is AI-generated based on visual analysis only. Internal component assessment ")
    lines.append("requires physical disassembly by certified technicians. Findings should be independently verified.*")
    lines.append("")
    lines.append(f"*Generated by EcoReclaim AI Enterprise | {now}*")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════
# UI RENDERING
# ═══════════════════════════════════════════════════════════

def render_digital_autopsy():
    """Main render function for the Digital Autopsy page."""

    # ── Header ──
    st.markdown("""<div style="background:linear-gradient(135deg,rgba(20,0,40,0.9),rgba(0,20,40,0.9));
        border:1px solid rgba(138,43,226,0.4);border-radius:16px;padding:24px;margin-bottom:20px;text-align:center;">
        <div style="color:rgba(138,43,226,0.6);font-size:.7rem;letter-spacing:4px;margin-bottom:6px;">
            FORENSIC ANALYSIS SYSTEM</div>
        <div style="color:#BB86FC;font-size:2rem;font-weight:800;letter-spacing:2px;">
            🔬 AI DIGITAL AUTOPSY</div>
        <div style="color:#999;font-size:.85rem;margin-top:8px;">
            Upload an e-waste image for comprehensive forensic component & damage analysis</div>
        <div style="color:#666;font-size:.72rem;margin-top:8px;">
            Supported: JPG, PNG, WEBP · Max 10MB · AI-powered forensic inspection
        </div>
    </div>""", unsafe_allow_html=True)

    # ── Upload Section ──
    uploaded = st.file_uploader(
        "🔬 Upload Device Image for Autopsy",
        type=ALLOWED_TYPES,
        key="autopsy_uploader",
        help=f"Supported: {', '.join(ALLOWED_TYPES).upper()} · Max: {MAX_FILE_SIZE_MB}MB"
    )

    if uploaded is None:
        # Empty state
        st.markdown("""<div style="background:rgba(0,0,0,0.3);border:2px dashed rgba(138,43,226,0.3);
            border-radius:16px;padding:50px;text-align:center;margin:20px 0;">
            <div style="font-size:4rem;margin-bottom:16px;">🔬</div>
            <h3 style="color:#BB86FC;">Upload an E-Waste Image for Forensic Analysis</h3>
            <p style="color:#888;font-size:.9rem;max-width:500px;margin:12px auto;">
                The Digital Autopsy AI will analyze your device image to detect components,
                assess damage, identify hazards, and generate a professional forensic report.
            </p>
            <div style="color:#666;font-size:.75rem;margin-top:16px;">
                📱 Phones · 💻 Laptops · 🖥️ Desktops · 🔋 Batteries · 🔌 PCBs · 📺 Monitors
            </div>
        </div>""", unsafe_allow_html=True)

        # Process overview
        cols = st.columns(4)
        steps = [
            ("📷", "Upload", "Upload e-waste image"),
            ("🤖", "AI Analysis", "Gemini Vision forensics"),
            ("📋", "Components", "Detect & assess parts"),
            ("📄", "Report", "Download autopsy report")
        ]
        for col, (icon, title, desc) in zip(cols, steps):
            with col:
                st.markdown(f"""<div style="background:rgba(138,43,226,0.08);border:1px solid rgba(138,43,226,0.2);
                    border-radius:12px;padding:16px;text-align:center;">
                    <div style="font-size:1.8rem;">{icon}</div>
                    <div style="color:#BB86FC;font-size:.85rem;font-weight:700;margin:6px 0;">{title}</div>
                    <div style="color:#888;font-size:.72rem;">{desc}</div>
                </div>""", unsafe_allow_html=True)
        return

    # ── Validate ──
    is_valid, msg = validate_upload(uploaded)
    if not is_valid:
        st.error(f"❌ {msg}")
        return

    # ── Read image ──
    img_bytes = uploaded.read()
    uploaded.seek(0)
    ext = uploaded.name.rsplit('.', 1)[-1].lower()
    mime_map = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'webp': 'image/webp'}
    mime_type = mime_map.get(ext, 'image/jpeg')
    img_b64 = base64.b64encode(img_bytes).decode()

    # ── Image preview + info ──
    col_img, col_info = st.columns([1, 1])
    with col_img:
        st.markdown(f"""<div style="background:rgba(0,0,0,0.4);border:1px solid rgba(138,43,226,0.3);
            border-radius:12px;padding:12px;">
            <div style="color:rgba(138,43,226,0.7);font-size:.7rem;letter-spacing:2px;margin-bottom:8px;
                text-align:center;">EVIDENCE IMAGE</div>
            <img src="data:{mime_type};base64,{img_b64}" style="width:100%;border-radius:8px;
                border:1px solid rgba(255,255,255,0.1);"/>
        </div>""", unsafe_allow_html=True)

    with col_info:
        st.markdown(f"""<div style="background:rgba(0,0,0,0.4);border:1px solid rgba(138,43,226,0.3);
            border-radius:12px;padding:20px;">
            <div style="color:#BB86FC;font-size:.85rem;font-weight:700;margin-bottom:12px;">
                📋 EVIDENCE FILE</div>
            <div style="color:#aaa;font-size:.82rem;line-height:2;">
                📄 <b>Name:</b> {uploaded.name}<br>
                📐 <b>Size:</b> {len(img_bytes)/1024:.1f} KB<br>
                🔤 <b>Type:</b> {mime_type}<br>
                📅 <b>Submitted:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}<br>
                ✅ <b>Validation:</b> PASSED
            </div>
        </div>""", unsafe_allow_html=True)

        analyze_btn = st.button("🔬 START DIGITAL AUTOPSY", use_container_width=True,
                                type="primary", key="btn_autopsy")

    # ── Run Analysis ──
    if analyze_btn:
        _execute_autopsy(img_bytes, mime_type, uploaded.name, img_b64)
    elif 'autopsy_result' in st.session_state and st.session_state.get('autopsy_filename') == uploaded.name:
        _display_autopsy_results(st.session_state['autopsy_result'], uploaded.name, img_b64, mime_type)


def _execute_autopsy(img_bytes, mime_type, filename, img_b64):
    """Execute the full autopsy pipeline."""
    with st.spinner("🔬 Performing Digital Autopsy — Analyzing components, damage & hazards..."):
        model, err = _get_gemini_model()
        if model is not None:
            result, warning = _run_autopsy_analysis(model, img_bytes, mime_type)
            if warning:
                st.warning(f"⚠️ {warning}")
        else:
            st.warning(f"⚠️ AI not available: {err}. Running heuristic analysis.")
            result = _generate_heuristic_autopsy(img_bytes)
            warning = None

    if result is None:
        st.error(f"❌ Autopsy failed: {warning}")
        return

    # Store in session state
    st.session_state['autopsy_result'] = result
    st.session_state['autopsy_filename'] = filename
    st.session_state['last_autopsy_category'] = result.get('device_category', 'Unknown')

    # Display
    _display_autopsy_results(result, filename, img_b64, mime_type)


def _display_autopsy_results(result, filename, img_b64, mime_type):
    """Display comprehensive autopsy results."""
    category = result.get("device_category", "Unknown")
    brand = result.get("brand", "Unknown")
    model_name = result.get("model", "Unknown")
    confidence = result.get("confidence", 0)
    condition = result.get("overall_condition", "Unknown")
    score = result.get("condition_score", 0)
    evidence_q = result.get("evidence_quality", "Unknown")
    is_heuristic = result.get("_heuristic", False)

    # Confidence color
    if confidence >= 0.8:
        conf_color, conf_label = "#00FF7F", "HIGH"
    elif confidence >= 0.5:
        conf_color, conf_label = "#FFD700", "MEDIUM"
    else:
        conf_color, conf_label = "#FF6B6B", "LOW"

    # Condition color
    cond_colors = {"Excellent": "#00FF7F", "Good": "#7FFF00", "Fair": "#FFD700",
                   "Poor": "#FF8C00", "Critical": "#FF4444", "Non-functional": "#FF0000"}
    cond_color = cond_colors.get(condition, "#888")

    # Score bar
    score_pct = min(score * 10, 100)
    score_color = "#00FF7F" if score >= 7 else ("#FFD700" if score >= 4 else "#FF4444")

    st.markdown("---")

    # ═══ IDENTIFICATION CARD ═══
    st.markdown(f"""<div style="background:linear-gradient(135deg,rgba(10,0,30,0.8),rgba(0,15,30,0.8));
        border:2px solid {conf_color}33;border-radius:16px;padding:28px;margin:16px 0;text-align:center;">
        <div style="color:#666;font-size:.65rem;letter-spacing:4px;margin-bottom:4px;">
            DIGITAL AUTOPSY IDENTIFICATION</div>
        <div style="color:{conf_color};font-size:2.2rem;font-weight:800;letter-spacing:1px;">
            {category}</div>
        <div style="color:#ccc;font-size:1.1rem;margin:4px 0;">
            {brand} {('— ' + model_name) if model_name != 'Unknown' else ''}</div>
        <div style="margin:14px auto;width:220px;background:rgba(255,255,255,.06);border-radius:12px;
            height:26px;overflow:hidden;">
            <div style="width:{min(confidence*100,100):.0f}%;height:100%;background:{conf_color};
                border-radius:12px;display:flex;align-items:center;justify-content:center;
                transition:width 1s ease;">
                <span style="color:#000;font-weight:700;font-size:.78rem;">{confidence*100:.1f}%</span>
            </div>
        </div>
        <div style="color:{conf_color};font-size:.78rem;font-weight:700;letter-spacing:2px;">
            {conf_label} CONFIDENCE {'(HEURISTIC)' if is_heuristic else ''}</div>
    </div>""", unsafe_allow_html=True)

    # ═══ CONDITION & SCORE ═══
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"""<div style="background:rgba(0,0,0,0.35);border:1px solid {cond_color}33;
            border-radius:12px;padding:18px;text-align:center;">
            <div style="color:#888;font-size:.7rem;letter-spacing:2px;">CONDITION</div>
            <div style="color:{cond_color};font-size:1.5rem;font-weight:800;margin:8px 0;">
                {condition}</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div style="background:rgba(0,0,0,0.35);border:1px solid {score_color}33;
            border-radius:12px;padding:18px;text-align:center;">
            <div style="color:#888;font-size:.7rem;letter-spacing:2px;">CONDITION SCORE</div>
            <div style="color:{score_color};font-size:1.5rem;font-weight:800;margin:8px 0;">
                {score}/10</div>
            <div style="background:rgba(255,255,255,.06);border-radius:6px;height:8px;overflow:hidden;margin-top:4px;">
                <div style="width:{score_pct}%;height:100%;background:{score_color};border-radius:6px;"></div>
            </div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div style="background:rgba(0,0,0,0.35);border:1px solid rgba(138,43,226,0.3);
            border-radius:12px;padding:18px;text-align:center;">
            <div style="color:#888;font-size:.7rem;letter-spacing:2px;">EVIDENCE QUALITY</div>
            <div style="color:#BB86FC;font-size:1.5rem;font-weight:800;margin:8px 0;">
                {evidence_q}</div>
        </div>""", unsafe_allow_html=True)

    # ═══ COMPONENT ANALYSIS ═══
    components = result.get("components_detected", [])
    st.markdown("""<div style="color:#BB86FC;font-size:1.1rem;font-weight:700;margin:24px 0 12px 0;
        letter-spacing:1px;">🔧 COMPONENT ANALYSIS</div>""", unsafe_allow_html=True)

    if components:
        cols_per_row = 3
        for i in range(0, len(components), cols_per_row):
            cols = st.columns(cols_per_row)
            for j, col in enumerate(cols):
                idx = i + j
                if idx >= len(components):
                    break
                comp = components[idx]
                c_name = comp.get("name", "Unknown")
                c_cond = comp.get("condition", "Unknown")
                c_conf = comp.get("confidence", 0)
                c_dmg = comp.get("damage_type", "none")
                c_notes = comp.get("notes", "")

                # Status
                if c_conf >= 0.7:
                    s_color, s_label = "#00FF7F", "VERIFIED"
                elif c_conf >= 0.4:
                    s_color, s_label = "#FFD700", "ESTIMATED"
                else:
                    s_color, s_label = "#FF6B6B", "NOT VERIFIED"

                # Condition icon
                cond_icons = {"Intact": "✅", "Damaged": "⚠️", "Missing": "❌", "Degraded": "🔶"}
                c_icon = cond_icons.get(c_cond, "❓")

                # Damage info
                dmg_info = DAMAGE_CATEGORIES.get(c_dmg, DAMAGE_CATEGORIES.get("none", {}))
                dmg_label = dmg_info.get("label", "None") if c_dmg != "none" else "None"

                with col:
                    st.markdown(f"""<div style="background:rgba(0,0,0,0.35);
                        border:1px solid {s_color}33;border-radius:12px;padding:14px;margin-bottom:8px;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span style="color:#ddd;font-size:.85rem;font-weight:600;">{c_icon} {c_name}</span>
                            <span style="color:{s_color};font-size:.65rem;font-weight:700;
                                background:{s_color}15;padding:2px 8px;border-radius:8px;">{s_label}</span>
                        </div>
                        <div style="color:#aaa;font-size:.75rem;margin-top:6px;">
                            Condition: <b style="color:{s_color};">{c_cond}</b></div>
                        <div style="margin:6px 0;background:rgba(255,255,255,.06);border-radius:6px;
                            height:6px;overflow:hidden;">
                            <div style="width:{min(c_conf*100,100):.0f}%;height:100%;background:{s_color};
                                border-radius:6px;"></div>
                        </div>
                        <div style="color:#888;font-size:.68rem;">Confidence: {c_conf*100:.0f}%</div>
                        {'<div style="color:#FF8C00;font-size:.72rem;margin-top:4px;">Damage: ' + dmg_label + '</div>' if c_dmg != 'none' else ''}
                        {'<div style="color:#777;font-size:.68rem;font-style:italic;margin-top:4px;">' + c_notes + '</div>' if c_notes else ''}
                    </div>""", unsafe_allow_html=True)
    else:
        st.info("No components detected. Image may not contain a recognizable electronic device.")

    # ═══ DAMAGE FINDINGS ═══
    findings = result.get("damage_findings", [])
    st.markdown("""<div style="color:#FF6B6B;font-size:1.1rem;font-weight:700;margin:24px 0 12px 0;
        letter-spacing:1px;">💥 DAMAGE FINDINGS</div>""", unsafe_allow_html=True)

    if findings:
        for f_item in findings:
            f_type = f_item.get("type", "none")
            f_sev = f_item.get("severity", "Unknown")
            f_loc = f_item.get("location", "N/A")
            f_desc = f_item.get("description", "N/A")

            dmg_meta = DAMAGE_CATEGORIES.get(f_type, {})
            d_icon = dmg_meta.get("icon", "❓")
            d_label = dmg_meta.get("label", f_type)

            sev_colors = {"CRITICAL": "#FF0000", "HIGH": "#FF4444", "MEDIUM": "#FF8C00",
                          "LOW": "#FFD700", "NONE": "#00FF7F"}
            sev_color = sev_colors.get(f_sev, "#888")

            st.markdown(f"""<div style="background:rgba(0,0,0,0.3);border-left:4px solid {sev_color};
                border-radius:0 12px 12px 0;padding:14px 16px;margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="color:#ddd;font-size:.88rem;font-weight:600;">
                        {d_icon} {d_label}</span>
                    <span style="color:{sev_color};font-size:.7rem;font-weight:700;
                        background:{sev_color}18;padding:2px 10px;border-radius:8px;
                        border:1px solid {sev_color}33;">{f_sev}</span>
                </div>
                <div style="color:#aaa;font-size:.78rem;margin-top:6px;">
                    📍 <b>Location:</b> {f_loc}</div>
                <div style="color:#999;font-size:.78rem;margin-top:4px;">
                    {f_desc}</div>
            </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""<div style="background:rgba(0,255,127,0.05);border:1px solid rgba(0,255,127,0.2);
            border-radius:12px;padding:16px;text-align:center;">
            <span style="color:#00FF7F;font-size:.9rem;">✅ No significant damage detected</span>
        </div>""", unsafe_allow_html=True)

    # ═══ HAZARD ASSESSMENT ═══
    hazard = result.get("hazard_assessment", {})
    risk_level = hazard.get("safety_risk_level", "Unknown")
    risk_colors = {"CRITICAL": "#FF0000", "HIGH": "#FF4444", "MEDIUM": "#FF8C00",
                   "LOW": "#FFD700", "NONE": "#00FF7F"}
    risk_color = risk_colors.get(risk_level, "#888")

    st.markdown("""<div style="color:#FF4444;font-size:1.1rem;font-weight:700;margin:24px 0 12px 0;
        letter-spacing:1px;">⚠️ HAZARD ASSESSMENT</div>""", unsafe_allow_html=True)

    h1, h2 = st.columns(2)
    with h1:
        bat_visible = hazard.get("battery_visible", False)
        bat_cond = hazard.get("battery_condition", "Not visible")
        bat_color = "#FF4444" if bat_cond in ["Swollen", "Leaking", "Damaged"] else (
            "#00FF7F" if bat_cond == "Normal" else "#888")
        st.markdown(f"""<div style="background:rgba(0,0,0,0.35);border:1px solid {bat_color}33;
            border-radius:12px;padding:16px;">
            <div style="color:{bat_color};font-size:.85rem;font-weight:700;margin-bottom:8px;">
                🔋 BATTERY STATUS</div>
            <div style="color:#aaa;font-size:.82rem;line-height:1.8;">
                Visible: <b>{'Yes' if bat_visible else 'No'}</b><br>
                Condition: <b style="color:{bat_color};">{bat_cond}</b>
            </div>
            {'<div style="background:rgba(255,0,0,0.1);border:1px solid rgba(255,0,0,0.3);border-radius:8px;padding:10px;margin-top:8px;color:#FF4444;font-size:.78rem;font-weight:600;">⚠️ SAFETY HAZARD — Professional handling required</div>' if bat_cond in ['Swollen', 'Leaking', 'Damaged'] else ''}
        </div>""", unsafe_allow_html=True)

    with h2:
        haz_mats = hazard.get("hazardous_materials_visible", [])
        safety_notes = hazard.get("safety_notes", "N/A")
        haz_html = "".join([f'<div style="color:#FF8C00;font-size:.8rem;padding:1px 0;">☢️ {h}</div>'
                           for h in haz_mats]) if haz_mats and haz_mats != ["None visible"] else \
            '<div style="color:#00FF7F;font-size:.8rem;">✅ No hazardous materials visible</div>'
        st.markdown(f"""<div style="background:rgba(0,0,0,0.35);border:1px solid {risk_color}33;
            border-radius:12px;padding:16px;">
            <div style="color:{risk_color};font-size:.85rem;font-weight:700;margin-bottom:8px;">
                ☢️ RISK LEVEL: {risk_level}</div>
            {haz_html}
            <div style="color:#777;font-size:.72rem;margin-top:8px;font-style:italic;">
                {safety_notes}</div>
        </div>""", unsafe_allow_html=True)

    # ═══ RECYCLABILITY ═══
    recy = result.get("recyclability_assessment", {})
    st.markdown("""<div style="color:#00FF7F;font-size:1.1rem;font-weight:700;margin:24px 0 12px 0;
        letter-spacing:1px;">♻️ RECYCLABILITY ASSESSMENT</div>""", unsafe_allow_html=True)

    r1, r2, r3, r4 = st.columns(4)
    recy_items = [
        (r1, "Reuse", recy.get("reuse_potential", "Unknown"), "🔄"),
        (r2, "Parts Harvest", recy.get("parts_harvest_potential", "Unknown"), "🔧"),
        (r3, "Material Grade", recy.get("estimated_material_grade", "D"), "📊"),
        (r4, "Materials", str(len(recy.get("recyclable_materials_visible", []))), "♻️"),
    ]
    for col, label, value, icon in recy_items:
        val_colors = {"High": "#00FF7F", "Medium": "#FFD700", "Low": "#FF8C00",
                      "None": "#FF4444", "A": "#00FF7F", "B": "#7FFF00",
                      "C": "#FFD700", "D": "#FF6B6B"}
        v_color = val_colors.get(value, "#BB86FC")
        with col:
            st.markdown(f"""<div style="background:rgba(0,0,0,0.35);border:1px solid {v_color}33;
                border-radius:12px;padding:14px;text-align:center;">
                <div style="font-size:1.4rem;">{icon}</div>
                <div style="color:#888;font-size:.68rem;letter-spacing:1px;margin:4px 0;">{label}</div>
                <div style="color:{v_color};font-size:1.1rem;font-weight:800;">{value}</div>
            </div>""", unsafe_allow_html=True)

    # Show recyclable materials list
    rec_mats = recy.get("recyclable_materials_visible", [])
    if rec_mats and rec_mats != ["Cannot determine"]:
        mat_chips = " ".join([
            f'<span style="background:rgba(0,255,127,0.1);border:1px solid rgba(0,255,127,0.2);'
            f'color:#00FF7F;font-size:.75rem;padding:4px 10px;border-radius:16px;margin:3px;'
            f'display:inline-block;">♻️ {m}</span>' for m in rec_mats
        ])
        st.markdown(f'<div style="margin:8px 0;">{mat_chips}</div>', unsafe_allow_html=True)

    # ═══ FORENSIC SUMMARY ═══
    summary = result.get("forensic_summary", "No summary available.")
    st.markdown(f"""<div style="background:linear-gradient(135deg,rgba(10,0,30,0.6),rgba(0,15,30,0.6));
        border:1px solid rgba(138,43,226,0.3);border-radius:12px;padding:20px;margin:20px 0;">
        <div style="color:#BB86FC;font-size:.9rem;font-weight:700;margin-bottom:10px;letter-spacing:1px;">
            📝 FORENSIC SUMMARY</div>
        <div style="color:#ccc;font-size:.9rem;line-height:1.7;">{summary}</div>
        <div style="color:#666;font-size:.7rem;margin-top:12px;font-style:italic;border-top:1px solid rgba(255,255,255,0.05);padding-top:10px;">
            ⚠️ This analysis is based on visual inspection only. Internal components cannot be verified from
            external photographs. All findings are AI-generated and should be independently verified by
            certified e-waste technicians.
        </div>
    </div>""", unsafe_allow_html=True)

    # ═══ DOWNLOAD REPORT ═══
    report_md = generate_autopsy_report_md(result, filename)
    st.download_button(
        label="📄 DOWNLOAD AUTOPSY REPORT (.md)",
        data=report_md,
        file_name=f"digital_autopsy_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
        mime="text/markdown",
        use_container_width=True,
        key="download_autopsy_report"
    )

    # Also store for cross-module integration
    st.session_state['last_autopsy_report'] = report_md
    st.session_state['last_device_identification'] = result
    st.session_state['last_classified_device'] = result.get('device_category', 'Unknown')
