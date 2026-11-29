"""
EcoReclaim AI — Device Identification Module
Uses Google Gemini Vision API to analyze uploaded e-waste images.
No CSV models are used — this is actual image recognition.
"""
import streamlit as st
import os
import sys
import json
import base64
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, PROJECT_ROOT)

# Supported file types and max size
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

ANALYSIS_PROMPT = """You are an expert e-waste identification AI. Analyze this image of an electronic waste item.

Respond ONLY in valid JSON format with these exact keys:
{
    "device_category": "one of: Mobile Phones, Laptops, Desktop Computers, Tablets, Monitors/Displays, Televisions, Printers, Batteries, PCBs/Circuit Boards, Cables & Wires, Small Appliances, Large Appliances, Lighting Equipment, Audio/Video Equipment, Networking Equipment, Unknown",
    "confidence": 0.85,
    "device_name": "specific device name if identifiable, e.g. 'Samsung Galaxy S21' or 'Generic Laptop'",
    "visible_components": ["list of components visible in the image"],
    "physical_condition": "Good / Fair / Damaged / Severely Damaged",
    "visible_damage": ["list of visible damage or 'None detected'],
    "missing_parts": ["list of obviously missing parts or 'Cannot determine from image'"],
    "hazardous_indicators": ["list of potentially hazardous visible components like batteries, CRT tubes, mercury lamps, or 'None visible'"],
    "recyclable_materials": ["list of recyclable materials visible like metal, plastic, glass, copper, etc."],
    "summary": "2-3 sentence summary of the device and its condition"
}

IMPORTANT RULES:
- Only describe what you can ACTUALLY SEE in the image.
- Do not guess internal components you cannot see.
- If you cannot identify the device, set category to 'Unknown' and confidence below 0.3.
- If the image is not an electronic device, say so clearly.
- Confidence should reflect your actual certainty (0.0 to 1.0).
- Be honest about limitations — distinguish observations from assumptions."""


def _get_gemini_vision_model():
    """Get a Gemini model that supports vision/image input."""
    try:
        key = ""
        try:
            key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            pass
        if not key:
            key = os.environ.get("GEMINI_API_KEY", "")
        if not key:
            key = st.session_state.get("gemini_key", "")
        if not key:
            # Fallback to app's default key
            try:
                key = base64.b64decode(
                    b'QVEuQWI4Uk42SmFyWGFtRzIwVXBzaTJIYVdfU2tybGdZTDlSbDBGZFZ2OUJxMXB1Y0JueGc='
                ).decode('utf-8')
            except Exception:
                pass
        if not key:
            return None, "No Gemini API key configured."

        import google.generativeai as genai
        genai.configure(api_key=key)

        # Try vision-capable models
        model_candidates = [
            "gemini-2.5-flash",
            "gemini-1.5-flash-latest",
            "gemini-1.5-pro-latest",
            "gemini-pro-vision",
        ]
        for m_name in model_candidates:
            try:
                model = genai.GenerativeModel(m_name)
                return model, None
            except Exception:
                continue

        return None, "No compatible Gemini vision model available."
    except ImportError:
        return None, "google-generativeai package not installed."
    except Exception as e:
        return None, f"Error initializing Gemini: {str(e)}"


def _analyze_image_with_gemini(model, image_bytes, mime_type):
    """Send image to Gemini Vision API for analysis."""
    try:
        import google.generativeai as genai

        image_part = {
            "mime_type": mime_type,
            "data": image_bytes
        }

        response = model.generate_content([ANALYSIS_PROMPT, image_part])

        if response and response.text:
            # Extract JSON from response
            text = response.text.strip()
            # Remove markdown code block if present
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            result = json.loads(text)
            return result, None
        else:
            return None, "Gemini returned empty response."

    except json.JSONDecodeError:
        # If JSON parsing fails, return raw text
        return {
            "device_category": "Unknown",
            "confidence": 0.0,
            "summary": response.text if response else "Failed to parse response.",
            "visible_components": [],
            "visible_damage": [],
            "physical_condition": "Unknown",
            "hazardous_indicators": [],
            "recyclable_materials": [],
            "missing_parts": [],
            "device_name": "Unknown",
        }, "Warning: Response was not valid JSON, extracted partial info."
    except Exception as e:
        return None, f"Gemini API error: {str(e)}"


def validate_upload(uploaded_file):
    """Validate uploaded file type and size."""
    if uploaded_file is None:
        return False, "No file uploaded."

    # Check file type
    ext = uploaded_file.name.rsplit('.', 1)[-1].lower() if '.' in uploaded_file.name else ''
    if ext not in ALLOWED_TYPES:
        return False, f"Invalid file type '.{ext}'. Allowed: {', '.join(ALLOWED_TYPES)}"

    # Check file size
    uploaded_file.seek(0, 2)  # Seek to end
    size = uploaded_file.tell()
    uploaded_file.seek(0)  # Reset

    if size > MAX_FILE_SIZE_BYTES:
        return False, f"File too large ({size / 1024 / 1024:.1f} MB). Maximum: {MAX_FILE_SIZE_MB} MB."

    if size == 0:
        return False, "File is empty."

    return True, "Valid"


def render_device_identification():
    """Render the AI Device Identification interface."""

    st.markdown('''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(0,191,255,0.3);
        border-radius:12px;padding:16px;margin-bottom:16px;text-align:center;">
        <div style="color:#00BFFF;font-size:1rem;font-weight:700;">🔍 AI-Powered Device Identification</div>
        <div style="color:#888;font-size:.82rem;margin-top:4px;">
            Upload an e-waste image → Gemini Vision AI identifies the device, components, damage and hazards.
        </div>
        <div style="color:#666;font-size:.72rem;margin-top:6px;">
            Supported: JPG, PNG, WEBP · Max 10MB · Real AI analysis (not form-based)
        </div>
    </div>''', unsafe_allow_html=True)

    # File uploader
    uploaded = st.file_uploader(
        "📷 Upload E-Waste Image",
        type=ALLOWED_TYPES,
        key="device_id_uploader",
        help=f"Supported formats: {', '.join(ALLOWED_TYPES).upper()} · Max size: {MAX_FILE_SIZE_MB}MB"
    )

    if uploaded is not None:
        # Validate
        is_valid, msg = validate_upload(uploaded)
        if not is_valid:
            st.error(f"❌ {msg}")
            return

        # Read image bytes
        img_bytes = uploaded.read()
        uploaded.seek(0)
        ext = uploaded.name.rsplit('.', 1)[-1].lower()
        mime_map = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'webp': 'image/webp'}
        mime_type = mime_map.get(ext, 'image/jpeg')

        # Show preview
        col_img, col_info = st.columns([1, 1])
        with col_img:
            st.markdown('<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:12px;">', unsafe_allow_html=True)
            st.image(img_bytes, caption=f"📷 {uploaded.name} ({len(img_bytes)/1024:.0f} KB)", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with col_info:
            st.markdown(f'''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(255,255,255,0.1);
                border-radius:12px;padding:16px;">
                <div style="color:#00FF7F;font-size:.85rem;font-weight:700;margin-bottom:8px;">📋 FILE INFO</div>
                <div style="color:#888;font-size:.8rem;line-height:1.8;">
                    📄 <b>Name:</b> {uploaded.name}<br>
                    📐 <b>Size:</b> {len(img_bytes)/1024:.1f} KB<br>
                    🔤 <b>Type:</b> {mime_type}<br>
                    ✅ <b>Status:</b> Valid — ready for analysis
                </div>
            </div>''', unsafe_allow_html=True)

            if st.button("🔍 IDENTIFY DEVICE", use_container_width=True, type="primary", key="btn_identify"):
                _run_identification(img_bytes, mime_type, uploaded.name)

    else:
        # Empty state
        st.markdown('''<div style="background:rgba(0,0,0,0.3);border:1px dashed rgba(0,191,255,0.3);
            border-radius:12px;padding:50px;text-align:center;margin:10px 0;">
            <div style="font-size:3.5rem;margin-bottom:12px;">📸</div>
            <h3 style="color:#00BFFF;">Upload an E-Waste Image</h3>
            <p style="color:#888;font-size:.9rem;">
                Take a photo of any electronic device or component.<br>
                AI will identify the device type, visible components, damage and hazardous materials.
            </p>
            <div style="color:#666;font-size:.75rem;margin-top:12px;">
                Phones · Laptops · Tablets · Batteries · PCBs · Cables · Monitors · Printers · Appliances
            </div>
        </div>''', unsafe_allow_html=True)


def _run_identification(img_bytes, mime_type, filename):
    """Run the AI identification pipeline."""

    with st.spinner("🤖 Analyzing image with Gemini Vision AI..."):
        # Get model
        model, err = _get_gemini_vision_model()
        if model is None:
            st.error(f"❌ Cannot initialize AI model: {err}")
            st.info("💡 Make sure your Gemini API key is configured in Settings or environment variable GEMINI_API_KEY.")
            return

        # Analyze
        result, warning = _analyze_image_with_gemini(model, img_bytes, mime_type)

    if result is None:
        st.error(f"❌ Analysis failed: {warning}")
        return

    if warning:
        st.warning(f"⚠️ {warning}")

    # Display results
    _display_results(result, filename)

    # Save to session state for other modules
    st.session_state['last_device_identification'] = result
    st.session_state['last_classified_device'] = result.get('device_category', 'Unknown')
    st.session_state['chatbot_device'] = result.get('device_category', 'Unknown')

    # Save to classification history
    try:
        import sqlite3
        DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'ewaste_history.db')
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "INSERT INTO classification_history (timestamp,user_type,input_method,predicted_category,confidence,recovery_value,recovery_method,environmental_co2,details) VALUES (?,?,?,?,?,?,?,?,?)",
            (datetime.now().isoformat(), st.session_state.get('role', 'user'), 'ai_vision',
             result.get('device_category', 'Unknown'), result.get('confidence', 0),
             0, 'AI Vision', 0, json.dumps(result, default=str))
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def _display_results(result, filename):
    """Display identification results in a professional layout."""

    category = result.get('device_category', 'Unknown')
    confidence = result.get('confidence', 0)
    device_name = result.get('device_name', 'Unknown Device')
    condition = result.get('physical_condition', 'Unknown')
    summary = result.get('summary', 'No summary available.')

    # Confidence color
    if confidence >= 0.85:
        conf_color = "#00FF7F"
        conf_label = "HIGH"
    elif confidence >= 0.6:
        conf_color = "#FFD700"
        conf_label = "MEDIUM"
    else:
        conf_color = "#FF6B6B"
        conf_label = "LOW"

    # ── Main Result Card ──
    st.markdown(f'''<div style="background:linear-gradient(135deg,rgba(0,0,0,0.5),rgba(0,30,20,0.5));
        border:2px solid {conf_color}44;border-radius:16px;padding:24px;margin:16px 0;text-align:center;">
        <div style="color:#888;font-size:.7rem;letter-spacing:3px;margin-bottom:6px;">🤖 AI IDENTIFICATION RESULT</div>
        <div style="color:{conf_color};font-size:2rem;font-weight:800;letter-spacing:1px;">{category}</div>
        <div style="color:#ccc;font-size:1rem;margin:6px 0;">{device_name}</div>
        <div style="margin:12px auto;width:200px;background:rgba(255,255,255,.05);border-radius:10px;height:24px;overflow:hidden;">
            <div style="width:{min(confidence*100,100):.0f}%;height:100%;background:{conf_color};border-radius:10px;
                display:flex;align-items:center;justify-content:center;">
                <span style="color:#000;font-weight:700;font-size:.75rem;">{confidence*100:.1f}%</span>
            </div>
        </div>
        <div style="color:{conf_color};font-size:.8rem;font-weight:700;letter-spacing:2px;">{conf_label} CONFIDENCE</div>
    </div>''', unsafe_allow_html=True)

    # ── Detail Cards ──
    c1, c2 = st.columns(2)

    with c1:
        # Visible Components
        components = result.get('visible_components', [])
        comp_html = ''.join([f'<div style="color:#ccc;font-size:.82rem;padding:2px 0;">• {c}</div>' for c in components]) if components else '<div style="color:#666;">None identified</div>'
        st.markdown(f'''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(0,191,255,0.2);border-radius:12px;padding:16px;min-height:160px;">
            <div style="color:#00BFFF;font-size:.85rem;font-weight:700;margin-bottom:8px;">🔧 VISIBLE COMPONENTS</div>
            {comp_html}
        </div>''', unsafe_allow_html=True)

    with c2:
        # Damage Assessment
        damage = result.get('visible_damage', [])
        dam_html = ''.join([f'<div style="color:#FF6B6B;font-size:.82rem;padding:2px 0;">⚠️ {d}</div>' for d in damage]) if damage and damage != ['None detected'] else '<div style="color:#00FF7F;">✅ No visible damage detected</div>'
        st.markdown(f'''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(255,107,107,0.2);border-radius:12px;padding:16px;min-height:160px;">
            <div style="color:#FF6B6B;font-size:.85rem;font-weight:700;margin-bottom:8px;">💥 DAMAGE ASSESSMENT</div>
            <div style="color:#888;font-size:.75rem;margin-bottom:6px;">Condition: <b style="color:#FFD700;">{condition}</b></div>
            {dam_html}
        </div>''', unsafe_allow_html=True)

    c3, c4 = st.columns(2)

    with c3:
        # Hazardous Indicators
        hazards = result.get('hazardous_indicators', [])
        haz_html = ''.join([f'<div style="color:#FF4444;font-size:.82rem;padding:2px 0;">☢️ {h}</div>' for h in hazards]) if hazards and hazards != ['None visible'] else '<div style="color:#00FF7F;">✅ No hazardous components visible</div>'
        st.markdown(f'''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(255,68,68,0.2);border-radius:12px;padding:16px;min-height:140px;">
            <div style="color:#FF4444;font-size:.85rem;font-weight:700;margin-bottom:8px;">⚠️ HAZARD INDICATORS</div>
            {haz_html}
        </div>''', unsafe_allow_html=True)

    with c4:
        # Recyclable Materials
        materials = result.get('recyclable_materials', [])
        mat_html = ''.join([f'<div style="color:#00FF7F;font-size:.82rem;padding:2px 0;">♻️ {m}</div>' for m in materials]) if materials else '<div style="color:#666;">None identified</div>'
        st.markdown(f'''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(0,255,127,0.2);border-radius:12px;padding:16px;min-height:140px;">
            <div style="color:#00FF7F;font-size:.85rem;font-weight:700;margin-bottom:8px;">♻️ RECYCLABLE MATERIALS</div>
            {mat_html}
        </div>''', unsafe_allow_html=True)

    # ── Summary ──
    st.markdown(f'''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(255,215,0,0.2);
        border-radius:12px;padding:16px;margin:12px 0;">
        <div style="color:#FFD700;font-size:.85rem;font-weight:700;margin-bottom:8px;">📝 AI SUMMARY</div>
        <div style="color:#ccc;font-size:.9rem;line-height:1.6;">{summary}</div>
        <div style="color:#666;font-size:.7rem;margin-top:8px;font-style:italic;">
            ⚠️ This analysis is based on visual inspection only. Internal components cannot be verified from external photos.
            Results are AI-generated predictions, not certified assessments.
        </div>
    </div>''', unsafe_allow_html=True)

    # ── Missing Parts ──
    missing = result.get('missing_parts', [])
    if missing and missing != ['Cannot determine from image']:
        st.markdown('<div style="color:#888;font-size:.85rem;margin:8px 0;"><b>Missing Parts:</b></div>', unsafe_allow_html=True)
        for m in missing:
            st.markdown(f'<div style="color:#FFD700;font-size:.82rem;padding:2px 0;">❓ {m}</div>', unsafe_allow_html=True)
