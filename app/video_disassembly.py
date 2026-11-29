"""
EcoReclaim AI — Video-to-Disassembly Graph AI
Analyzes e-waste disassembly videos, extracts frames, detects components,
and builds a visual disassembly sequence graph.
"""
import streamlit as st
import os
import sys
import json
import base64
import tempfile
import hashlib
from datetime import datetime
from typing import List, Dict, Optional, Tuple

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

# ═══════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════

ALLOWED_VIDEO_TYPES = ["mp4", "mov", "avi", "mkv", "webm"]
MAX_VIDEO_SIZE_MB = 200
MAX_VIDEO_SIZE_BYTES = MAX_VIDEO_SIZE_MB * 1024 * 1024
DEFAULT_FRAME_INTERVAL_SEC = 2.0
MAX_FRAMES = 60

COMPONENT_KEYWORDS = {
    "battery": {"label": "Battery", "icon": "\U0001f50b", "hazard": True,
                "safety": "Lithium battery — fire/explosion risk if punctured. Professional handling required."},
    "screen": {"label": "Screen/Display", "icon": "\U0001f4f1", "hazard": False, "safety": ""},
    "display": {"label": "Display Panel", "icon": "\U0001f5a5", "hazard": False, "safety": ""},
    "motherboard": {"label": "Motherboard/PCB", "icon": "\U0001f4df", "hazard": False, "safety": "May contain lead solder."},
    "pcb": {"label": "Circuit Board", "icon": "\U0001f4df", "hazard": False, "safety": "May contain lead solder."},
    "camera": {"label": "Camera Module", "icon": "\U0001f4f7", "hazard": False, "safety": ""},
    "speaker": {"label": "Speaker", "icon": "\U0001f50a", "hazard": False, "safety": ""},
    "connector": {"label": "Connector/Port", "icon": "\U0001f50c", "hazard": False, "safety": ""},
    "cable": {"label": "Cable/Ribbon", "icon": "\U0001f517", "hazard": False, "safety": ""},
    "fan": {"label": "Cooling Fan", "icon": "\U0001f4a8", "hazard": False, "safety": ""},
    "heatsink": {"label": "Heat Sink", "icon": "\u2668\ufe0f", "hazard": False, "safety": "Can be very hot after operation."},
    "screw": {"label": "Screws/Fasteners", "icon": "\U0001f529", "hazard": False, "safety": ""},
    "frame": {"label": "Frame/Chassis", "icon": "\U0001f6e1\ufe0f", "hazard": False, "safety": ""},
    "keyboard": {"label": "Keyboard", "icon": "\u2328\ufe0f", "hazard": False, "safety": ""},
    "trackpad": {"label": "Trackpad", "icon": "\U0001f5b1\ufe0f", "hazard": False, "safety": ""},
    "ram": {"label": "RAM Module", "icon": "\U0001f4be", "hazard": False, "safety": "ESD sensitive."},
    "ssd": {"label": "SSD/Storage", "icon": "\U0001f4be", "hazard": False, "safety": ""},
    "hdd": {"label": "Hard Drive", "icon": "\U0001f4bf", "hazard": False, "safety": ""},
    "wifi": {"label": "WiFi Card", "icon": "\U0001f4f6", "hazard": False, "safety": ""},
    "antenna": {"label": "Antenna", "icon": "\U0001f4e1", "hazard": False, "safety": ""},
    "sim": {"label": "SIM Tray", "icon": "\U0001f4f2", "hazard": False, "safety": ""},
    "cover": {"label": "Back Cover", "icon": "\U0001f6e1\ufe0f", "hazard": False, "safety": ""},
    "glass": {"label": "Glass Panel", "icon": "\U0001fa9f", "hazard": True, "safety": "Sharp edges — cut risk."},
    "tape": {"label": "Adhesive/Tape", "icon": "\U0001f4ce", "hazard": False, "safety": ""},
    "charger": {"label": "Charging Port", "icon": "\u26a1", "hazard": False, "safety": ""},
    "power": {"label": "Power Supply", "icon": "\u26a1", "hazard": True, "safety": "Capacitors may hold charge."},
    "capacitor": {"label": "Capacitor", "icon": "\u26a1", "hazard": True, "safety": "May hold dangerous charge."},
    "motor": {"label": "Motor", "icon": "\u2699\ufe0f", "hazard": False, "safety": ""},
    "sensor": {"label": "Sensor", "icon": "\U0001f4e1", "hazard": False, "safety": ""},
    "led": {"label": "LED", "icon": "\U0001f4a1", "hazard": False, "safety": ""},
}

TOOL_KEYWORDS = {
    "screwdriver": "Screwdriver",
    "phillips": "Phillips Screwdriver",
    "torx": "Torx Driver",
    "pentalobe": "Pentalobe Driver",
    "spudger": "Spudger/Pry Tool",
    "pry": "Pry Tool",
    "suction": "Suction Cup",
    "tweezers": "Tweezers",
    "heat": "Heat Gun/Hair Dryer",
    "pliers": "Pliers",
    "opener": "Case Opener",
    "isopropyl": "Isopropyl Alcohol",
    "adhesive": "Adhesive Remover",
}

# ═══════════════════════════════════════════════════════════
# VIDEO PROCESSING (OpenCV)
# ═══════════════════════════════════════════════════════════

def extract_video_metadata(video_path: str) -> Dict:
    """Extract video metadata using OpenCV."""
    import cv2
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {"error": "Cannot open video file"}
    meta = {
        "fps": cap.get(cv2.CAP_PROP_FPS),
        "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "duration_sec": 0,
    }
    if meta["fps"] > 0:
        meta["duration_sec"] = meta["frame_count"] / meta["fps"]
    cap.release()
    return meta


def extract_frames(video_path: str, interval_sec: float = DEFAULT_FRAME_INTERVAL_SEC,
                   max_frames: int = MAX_FRAMES) -> List[Dict]:
    """Extract frames from video at regular intervals."""
    import cv2
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return []

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if fps <= 0:
        cap.release()
        return []

    duration = total_frames / fps
    # Adjust interval if video is short
    if duration < interval_sec * 3:
        interval_sec = max(duration / 10, 0.5)

    frame_interval = int(fps * interval_sec)
    if frame_interval < 1:
        frame_interval = 1

    frames = []
    frame_idx = 0

    while True:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if not ret or len(frames) >= max_frames:
            break

        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        timestamp = frame_idx / fps

        # Encode as JPEG for display
        _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        img_b64 = base64.b64encode(buffer).decode()

        frames.append({
            "index": len(frames),
            "frame_number": frame_idx,
            "timestamp_sec": round(timestamp, 2),
            "timestamp_str": f"{int(timestamp//60):02d}:{int(timestamp%60):02d}",
            "img_b64": img_b64,
            "width": frame.shape[1],
            "height": frame.shape[0],
        })

        frame_idx += frame_interval

    cap.release()
    return frames


def compute_frame_difference(frames: List[Dict], video_path: str) -> List[Dict]:
    """Compute visual difference between consecutive frames to detect scene changes."""
    import cv2
    import numpy as np

    if len(frames) < 2:
        for f in frames:
            f["change_score"] = 0.0
            f["is_key_frame"] = True
        return frames

    cap = cv2.VideoCapture(video_path)
    prev_gray = None
    for f in frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f["frame_number"])
        ret, frame = cap.read()
        if not ret:
            f["change_score"] = 0.0
            f["is_key_frame"] = False
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)

        if prev_gray is None:
            f["change_score"] = 0.0
            f["is_key_frame"] = True
        else:
            diff = cv2.absdiff(prev_gray, gray)
            score = float(np.mean(diff)) / 255.0
            f["change_score"] = round(score, 4)
            f["is_key_frame"] = score > 0.03  # Significant change threshold

        prev_gray = gray

    cap.release()
    return frames


def analyze_frame_colors(frame_b64: str) -> Dict:
    """Analyze dominant colors in a frame for component hints."""
    import cv2
    import numpy as np

    img_data = base64.b64decode(frame_b64)
    nparr = np.frombuffer(img_data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        return {"dominant_hue": "unknown", "brightness": 0}

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    avg_brightness = float(np.mean(hsv[:, :, 2])) / 255.0
    avg_saturation = float(np.mean(hsv[:, :, 1])) / 255.0

    # Detect if frame is mostly hands/tools (skin-tone detection)
    lower_skin = np.array([0, 20, 70], dtype=np.uint8)
    upper_skin = np.array([20, 255, 255], dtype=np.uint8)
    mask = cv2.inRange(hsv, lower_skin, upper_skin)
    skin_ratio = float(np.sum(mask > 0)) / mask.size

    # Detect green (PCB), metallic (gray), dark (battery)
    has_green = float(np.mean(img[:, :, 1])) > float(np.mean(img[:, :, 0])) + 20

    return {
        "brightness": round(avg_brightness, 3),
        "saturation": round(avg_saturation, 3),
        "skin_ratio": round(skin_ratio, 3),
        "has_hands": skin_ratio > 0.05,
        "has_green_pcb": has_green and avg_saturation > 0.3,
    }


# ═══════════════════════════════════════════════════════════
# COMPONENT DETECTION (Heuristic + Optional AI)
# ═══════════════════════════════════════════════════════════

def detect_components_heuristic(frames: List[Dict]) -> List[Dict]:
    """Detect likely disassembly steps from frame analysis (heuristic).
    This uses visual change detection, not true object detection.
    All findings are marked as ESTIMATED or NOT VERIFIED."""
    
    steps = []
    step_num = 0
    key_frames = [f for f in frames if f.get("is_key_frame", False)]
    
    if not key_frames:
        key_frames = frames[:min(10, len(frames))]

    for i, frame in enumerate(key_frames):
        step_num += 1
        change = frame.get("change_score", 0)
        colors = analyze_frame_colors(frame["img_b64"])

        # Infer likely action from visual cues
        action = "Disassembly action detected"
        confidence = 0.15  # Low baseline — heuristic only
        component_guess = "Unknown Component"
        component_id = "unknown"

        if i == 0:
            action = "Initial device state"
            component_guess = "Complete Device"
            component_id = "device"
            confidence = 0.5
        elif change > 0.08:
            action = "Major component removal detected"
            confidence = 0.25
            # Guess based on position in sequence
            common_order = ["cover", "battery", "connector", "pcb", "screen", "frame"]
            idx = min(i - 1, len(common_order) - 1)
            if idx >= 0:
                component_id = common_order[idx]
                comp_info = COMPONENT_KEYWORDS.get(component_id, {})
                component_guess = comp_info.get("label", component_id.title())
                confidence = 0.20
        elif change > 0.03:
            action = "Component manipulation detected"
            confidence = 0.18
        elif colors.get("has_hands", False):
            action = "Manual handling detected"
            confidence = 0.15

        comp_info = COMPONENT_KEYWORDS.get(component_id, {})
        steps.append({
            "step": step_num,
            "frame_index": frame["index"],
            "timestamp": frame["timestamp_str"],
            "timestamp_sec": frame["timestamp_sec"],
            "component_id": component_id,
            "component_name": component_guess,
            "component_icon": comp_info.get("icon", "\u2753"),
            "action": action,
            "confidence": confidence,
            "status": "NOT VERIFIED" if confidence < 0.4 else ("ESTIMATED" if confidence < 0.7 else "VERIFIED"),
            "is_hazardous": comp_info.get("hazard", False),
            "safety_note": comp_info.get("safety", ""),
            "change_score": change,
            "has_hands": colors.get("has_hands", False),
            "detection_method": "heuristic_frame_diff",
        })

    return steps


def build_disassembly_graph(steps: List[Dict]) -> Dict:
    """Build a directed graph of disassembly dependencies."""
    nodes = []
    edges = []
    seen = set()

    for step in steps:
        cid = step["component_id"]
        if cid not in seen:
            nodes.append({
                "id": cid,
                "label": step["component_name"],
                "icon": step["component_icon"],
                "step": step["step"],
                "confidence": step["confidence"],
                "status": step["status"],
                "is_hazardous": step["is_hazardous"],
                "safety_note": step["safety_note"],
            })
            seen.add(cid)

        # Add edge from previous step
        if step["step"] > 1:
            prev = steps[step["step"] - 2] if step["step"] - 2 >= 0 else None
            if prev and prev["component_id"] != cid:
                edges.append({
                    "from": prev["component_id"],
                    "to": cid,
                    "label": f"Step {step['step']}",
                    "confidence": min(step["confidence"], prev.get("confidence", 0)),
                })

    return {
        "nodes": nodes,
        "edges": edges,
        "total_steps": len(steps),
        "verified_steps": sum(1 for s in steps if s["status"] == "VERIFIED"),
        "estimated_steps": sum(1 for s in steps if s["status"] == "ESTIMATED"),
        "unverified_steps": sum(1 for s in steps if s["status"] == "NOT VERIFIED"),
        "hazardous_components": [s for s in steps if s["is_hazardous"]],
    }


# ═══════════════════════════════════════════════════════════
# REPORT GENERATION
# ═══════════════════════════════════════════════════════════

def generate_disassembly_report_md(metadata: Dict, steps: List[Dict], graph: Dict,
                                    filename: str) -> str:
    """Generate markdown disassembly analysis report."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# VIDEO DISASSEMBLY ANALYSIS REPORT",
        f"### EcoReclaim AI Enterprise — Disassembly Graph AI",
        "",
        "| Field | Value |",
        "|-------|-------|",
        f"| **Report ID** | VDA-{datetime.now().strftime('%Y%m%d%H%M%S')} |",
        f"| **Date** | {now} |",
        f"| **Source Video** | {filename} |",
        f"| **Duration** | {metadata.get('duration_sec', 0):.1f}s |",
        f"| **Resolution** | {metadata.get('width', 0)}x{metadata.get('height', 0)} |",
        f"| **FPS** | {metadata.get('fps', 0):.1f} |",
        f"| **Frames Analyzed** | {metadata.get('frames_extracted', 0)} |",
        f"| **Detection Method** | Frame difference + heuristic (no trained object detector) |",
        "",
        "## Disassembly Sequence",
        "",
        "| Step | Time | Component | Action | Confidence | Status |",
        "|------|------|-----------|--------|------------|--------|",
    ]

    for step in steps:
        lines.append(
            f"| {step['step']} | {step['timestamp']} | {step['component_name']} | "
            f"{step['action']} | {step['confidence']*100:.0f}% | {step['status']} |"
        )

    lines.append("")
    lines.append("## Graph Summary")
    lines.append(f"- **Total Steps:** {graph['total_steps']}")
    lines.append(f"- **Verified:** {graph['verified_steps']}")
    lines.append(f"- **Estimated:** {graph['estimated_steps']}")
    lines.append(f"- **Not Verified:** {graph['unverified_steps']}")
    lines.append("")

    if graph["hazardous_components"]:
        lines.append("## \u26a0\ufe0f Safety Warnings")
        for haz in graph["hazardous_components"]:
            lines.append(f"- **{haz['component_name']}**: {haz['safety_note']}")
        lines.append("")

    lines.append("## Dependency Graph")
    lines.append("```")
    for edge in graph["edges"]:
        lines.append(f"  [{edge['from']}] --> [{edge['to']}]  ({edge['label']})")
    lines.append("```")
    lines.append("")

    lines.append("---")
    lines.append("*This analysis uses frame-difference heuristics, not trained object detection.*")
    lines.append("*Component identifications are ESTIMATED and should be verified by a technician.*")
    lines.append("*This is an analysis tool — not instructions to physically disassemble hazardous devices.*")
    lines.append(f"\n*Generated by EcoReclaim AI Enterprise | {now}*")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════
# VALIDATION
# ═══════════════════════════════════════════════════════════

def validate_video(uploaded_file) -> Tuple[bool, str]:
    """Validate uploaded video file."""
    if uploaded_file is None:
        return False, "No file uploaded."
    ext = uploaded_file.name.rsplit(".", 1)[-1].lower() if "." in uploaded_file.name else ""
    if ext not in ALLOWED_VIDEO_TYPES:
        return False, f"Invalid type '.{ext}'. Allowed: {', '.join(ALLOWED_VIDEO_TYPES)}"
    uploaded_file.seek(0, 2)
    size = uploaded_file.tell()
    uploaded_file.seek(0)
    if size > MAX_VIDEO_SIZE_BYTES:
        return False, f"File too large ({size/1024/1024:.1f}MB). Max: {MAX_VIDEO_SIZE_MB}MB."
    if size == 0:
        return False, "File is empty."
    return True, "Valid"


# ═══════════════════════════════════════════════════════════
# UI RENDERING
# ═══════════════════════════════════════════════════════════

def render_video_disassembly():
    """Main render function for Video-to-Disassembly Graph page."""

    # Header
    st.markdown("""<div style="background:linear-gradient(135deg,rgba(0,20,40,0.95),rgba(20,0,30,0.95));
        border:1px solid rgba(0,191,255,0.4);border-radius:16px;padding:24px;margin-bottom:20px;text-align:center;">
        <div style="color:rgba(0,191,255,0.6);font-size:.7rem;letter-spacing:4px;margin-bottom:6px;">
            ADVANCED AI VIDEO ANALYSIS</div>
        <div style="color:#00BFFF;font-size:2rem;font-weight:800;letter-spacing:2px;">
            \U0001f3ac VIDEO-TO-DISASSEMBLY GRAPH</div>
        <div style="color:#999;font-size:.85rem;margin-top:8px;">
            Upload a disassembly video \u2192 AI extracts frames \u2192 Detects components \u2192 Builds sequence graph</div>
        <div style="color:#666;font-size:.72rem;margin-top:8px;">
            Supported: MP4, MOV, AVI, MKV, WEBM \u00b7 Max 200MB \u00b7 OpenCV + AI Analysis
        </div>
    </div>""", unsafe_allow_html=True)

    # Upload
    uploaded = st.file_uploader(
        "\U0001f3ac Upload Disassembly Video",
        type=ALLOWED_VIDEO_TYPES,
        key="video_disassembly_uploader",
        help=f"Supported: {', '.join(ALLOWED_VIDEO_TYPES).upper()} \u00b7 Max: {MAX_VIDEO_SIZE_MB}MB"
    )

    if uploaded is None:
        _render_empty_state()
        return

    # Validate
    is_valid, msg = validate_video(uploaded)
    if not is_valid:
        st.error(f"\u274c {msg}")
        return

    # Save to temp file (OpenCV needs file path)
    video_bytes = uploaded.read()
    uploaded.seek(0)

    tmp_dir = tempfile.gettempdir()
    video_hash = hashlib.md5(video_bytes[:4096]).hexdigest()[:8]
    tmp_path = os.path.join(tmp_dir, f"ewaste_video_{video_hash}.mp4")

    with open(tmp_path, "wb") as f:
        f.write(video_bytes)

    # Show video info
    metadata = extract_video_metadata(tmp_path)
    if "error" in metadata:
        st.error(f"\u274c {metadata['error']}")
        return

    _render_video_info(uploaded, metadata, video_bytes)

    # Controls
    col1, col2 = st.columns([1, 1])
    with col1:
        interval = st.slider("Frame extraction interval (seconds)", 0.5, 10.0, 
                            DEFAULT_FRAME_INTERVAL_SEC, 0.5, key="frame_interval")
    with col2:
        max_f = st.slider("Maximum frames to extract", 5, MAX_FRAMES, 30, 5, key="max_frames")

    if st.button("\U0001f3ac ANALYZE DISASSEMBLY VIDEO", use_container_width=True,
                 type="primary", key="btn_analyze_video"):
        _execute_analysis(tmp_path, uploaded.name, metadata, interval, max_f)
    elif "video_analysis_result" in st.session_state and st.session_state.get("video_filename") == uploaded.name:
        result = st.session_state["video_analysis_result"]
        _display_results(result["frames"], result["steps"], result["graph"],
                        result["metadata"], uploaded.name)


def _render_empty_state():
    """Render empty upload state."""
    st.markdown("""<div style="background:rgba(0,0,0,0.3);border:2px dashed rgba(0,191,255,0.3);
        border-radius:16px;padding:50px;text-align:center;margin:20px 0;">
        <div style="font-size:4rem;margin-bottom:16px;">\U0001f3ac</div>
        <h3 style="color:#00BFFF;">Upload a Disassembly Video</h3>
        <p style="color:#888;font-size:.9rem;max-width:550px;margin:12px auto;">
            The AI will extract key frames, detect components being removed,
            and build a visual disassembly sequence graph with component dependencies.
        </p>
        <div style="color:#666;font-size:.75rem;margin-top:16px;">
            Phone teardowns \u00b7 Laptop disassembly \u00b7 PCB component removal \u00b7 Battery extraction
        </div>
    </div>""", unsafe_allow_html=True)

    cols = st.columns(4)
    steps = [
        ("\U0001f4f9", "Upload Video", "MP4, MOV, AVI, MKV"),
        ("\U0001f3ac", "Extract Frames", "OpenCV frame sampling"),
        ("\U0001f50d", "Detect Components", "AI component analysis"),
        ("\U0001f4ca", "Build Graph", "Sequence & dependencies"),
    ]
    for col, (icon, title, desc) in zip(cols, steps):
        with col:
            st.markdown(f"""<div style="background:rgba(0,191,255,0.06);border:1px solid rgba(0,191,255,0.2);
                border-radius:12px;padding:16px;text-align:center;">
                <div style="font-size:1.8rem;">{icon}</div>
                <div style="color:#00BFFF;font-size:.85rem;font-weight:700;margin:6px 0;">{title}</div>
                <div style="color:#888;font-size:.72rem;">{desc}</div>
            </div>""", unsafe_allow_html=True)


def _render_video_info(uploaded, metadata, video_bytes):
    """Show video metadata card."""
    dur = metadata.get("duration_sec", 0)
    st.markdown(f"""<div style="background:rgba(0,0,0,0.35);border:1px solid rgba(0,191,255,0.3);
        border-radius:12px;padding:18px;margin:12px 0;">
        <div style="color:#00BFFF;font-size:.9rem;font-weight:700;margin-bottom:10px;">
            \U0001f4f9 VIDEO DETAILS</div>
        <div style="display:flex;flex-wrap:wrap;gap:20px;color:#aaa;font-size:.82rem;">
            <span>\U0001f4c4 <b>{uploaded.name}</b></span>
            <span>\U0001f4d0 {len(video_bytes)/1024/1024:.1f} MB</span>
            <span>\u23f1\ufe0f {int(dur//60):02d}:{int(dur%60):02d}</span>
            <span>\U0001f4f9 {metadata.get('width', 0)}x{metadata.get('height', 0)}</span>
            <span>\U0001f3ac {metadata.get('fps', 0):.1f} FPS</span>
            <span>\U0001f5bc\ufe0f {metadata.get('frame_count', 0):,} frames</span>
        </div>
    </div>""", unsafe_allow_html=True)


def _execute_analysis(video_path, filename, metadata, interval, max_f):
    """Execute the full video analysis pipeline."""
    progress = st.progress(0, text="Extracting frames...")

    # Step 1: Extract frames
    frames = extract_frames(video_path, interval, max_f)
    if not frames:
        st.error("\u274c Failed to extract frames from video.")
        return
    metadata["frames_extracted"] = len(frames)
    progress.progress(30, text=f"Extracted {len(frames)} frames. Computing differences...")

    # Step 2: Compute frame differences
    frames = compute_frame_difference(frames, video_path)
    progress.progress(50, text="Detecting components and actions...")

    # Step 3: Detect components
    steps = detect_components_heuristic(frames)
    progress.progress(75, text="Building disassembly graph...")

    # Step 4: Build graph
    graph = build_disassembly_graph(steps)
    progress.progress(100, text="\u2705 Analysis complete!")

    # Store results
    st.session_state["video_analysis_result"] = {
        "frames": frames, "steps": steps, "graph": graph, "metadata": metadata
    }
    st.session_state["video_filename"] = filename

    _display_results(frames, steps, graph, metadata, filename)


def _display_results(frames, steps, graph, metadata, filename):
    """Display full analysis results."""
    st.markdown("---")

    # ═══ SUMMARY CARD ═══
    st.markdown(f"""<div style="background:linear-gradient(135deg,rgba(0,20,40,0.8),rgba(0,10,30,0.9));
        border:2px solid rgba(0,191,255,0.3);border-radius:16px;padding:24px;margin:16px 0;text-align:center;">
        <div style="color:#666;font-size:.65rem;letter-spacing:4px;">VIDEO DISASSEMBLY ANALYSIS</div>
        <div style="color:#00BFFF;font-size:1.8rem;font-weight:800;margin:8px 0;">
            {len(steps)} Disassembly Steps Detected</div>
        <div style="display:flex;justify-content:center;gap:30px;margin-top:12px;">
            <div><span style="color:#00FF7F;font-size:1.3rem;font-weight:800;">{graph['verified_steps']}</span>
                 <div style="color:#888;font-size:.7rem;">Verified</div></div>
            <div><span style="color:#FFD700;font-size:1.3rem;font-weight:800;">{graph['estimated_steps']}</span>
                 <div style="color:#888;font-size:.7rem;">Estimated</div></div>
            <div><span style="color:#FF6B6B;font-size:1.3rem;font-weight:800;">{graph['unverified_steps']}</span>
                 <div style="color:#888;font-size:.7rem;">Not Verified</div></div>
        </div>
    </div>""", unsafe_allow_html=True)

    # ═══ SAFETY WARNINGS ═══
    if graph["hazardous_components"]:
        haz_html = "".join([
            f'<div style="color:#FF4444;font-size:.82rem;padding:4px 0;">'
            f'\u26a0\ufe0f <b>{h["component_name"]}</b>: {h["safety_note"]}</div>'
            for h in graph["hazardous_components"]
        ])
        st.markdown(f"""<div style="background:rgba(255,0,0,0.08);border:1px solid rgba(255,0,0,0.3);
            border-radius:12px;padding:16px;margin:12px 0;">
            <div style="color:#FF4444;font-size:.9rem;font-weight:700;margin-bottom:8px;">
                \u26a0\ufe0f SAFETY WARNINGS</div>
            {haz_html}
            <div style="color:#FF8C00;font-size:.72rem;margin-top:8px;font-style:italic;">
                This is a video analysis tool. Do not attempt hazardous disassembly without professional training.</div>
        </div>""", unsafe_allow_html=True)

    # ═══ DISASSEMBLY GRAPH (Visual) ═══
    st.markdown("""<div style="color:#00BFFF;font-size:1.1rem;font-weight:700;margin:24px 0 12px 0;
        letter-spacing:1px;">\U0001f4ca DISASSEMBLY SEQUENCE GRAPH</div>""", unsafe_allow_html=True)

    _render_graph_visual(graph)

    # ═══ TIMELINE ═══
    st.markdown("""<div style="color:#00BFFF;font-size:1.1rem;font-weight:700;margin:24px 0 12px 0;
        letter-spacing:1px;">\u23f0 DISASSEMBLY TIMELINE</div>""", unsafe_allow_html=True)

    for step in steps:
        _render_step_card(step, frames)

    # ═══ KEY FRAMES GALLERY ═══
    key_frames = [f for f in frames if f.get("is_key_frame", False)]
    if key_frames:
        st.markdown("""<div style="color:#00BFFF;font-size:1.1rem;font-weight:700;margin:24px 0 12px 0;
            letter-spacing:1px;">\U0001f5bc\ufe0f KEY FRAMES</div>""", unsafe_allow_html=True)

        cols_per_row = 4
        for i in range(0, min(len(key_frames), 16), cols_per_row):
            cols = st.columns(cols_per_row)
            for j, col in enumerate(cols):
                idx = i + j
                if idx >= len(key_frames):
                    break
                kf = key_frames[idx]
                with col:
                    st.markdown(f"""<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(0,191,255,0.2);
                        border-radius:8px;padding:8px;margin-bottom:8px;">
                        <img src="data:image/jpeg;base64,{kf['img_b64']}" 
                             style="width:100%;border-radius:6px;"/>
                        <div style="color:#00BFFF;font-size:.72rem;text-align:center;margin-top:4px;">
                            \u23f1\ufe0f {kf['timestamp_str']} | \u0394 {kf.get('change_score',0)*100:.1f}%</div>
                    </div>""", unsafe_allow_html=True)

    # ═══ DOWNLOAD ═══
    report_md = generate_disassembly_report_md(metadata, steps, graph, filename)
    st.download_button(
        label="\U0001f4c4 DOWNLOAD DISASSEMBLY REPORT (.md)",
        data=report_md,
        file_name=f"disassembly_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
        mime="text/markdown",
        use_container_width=True,
        key="download_disassembly_report"
    )

    # Disclaimer
    st.markdown("""<div style="color:#666;font-size:.72rem;margin-top:16px;padding:12px;
        border-top:1px solid rgba(255,255,255,0.05);text-align:center;font-style:italic;">
        \u26a0\ufe0f Component detection uses frame-difference heuristics. No trained object detector is used.
        All identifications are ESTIMATED and must be verified. This is a planning/analysis tool,
        not instructions to physically disassemble devices.
    </div>""", unsafe_allow_html=True)


def _render_graph_visual(graph):
    """Render the disassembly graph as a visual flow."""
    nodes = graph["nodes"]
    if not nodes:
        st.info("No graph nodes to display.")
        return

    # Build HTML flow graph
    node_html_parts = []
    for i, node in enumerate(nodes):
        conf = node["confidence"]
        if conf >= 0.7:
            border_color = "#00FF7F"
        elif conf >= 0.4:
            border_color = "#FFD700"
        else:
            border_color = "#FF6B6B"

        hazard_badge = ""
        if node["is_hazardous"]:
            hazard_badge = '<span style="color:#FF4444;font-size:.65rem;"> \u26a0\ufe0f</span>'

        node_html = f"""<div style="display:inline-block;background:rgba(0,0,0,0.4);
            border:2px solid {border_color}55;border-radius:12px;padding:12px 16px;
            text-align:center;min-width:100px;vertical-align:middle;">
            <div style="font-size:1.3rem;">{node['icon']}</div>
            <div style="color:#ddd;font-size:.78rem;font-weight:600;margin:4px 0;">
                {node['label']}{hazard_badge}</div>
            <div style="color:{border_color};font-size:.65rem;">
                Step {node['step']} | {node['status']}</div>
        </div>"""
        node_html_parts.append(node_html)

    # Join with arrows
    arrow = '<span style="color:#00BFFF;font-size:1.5rem;vertical-align:middle;margin:0 6px;">\u2192</span>'
    flow_html = arrow.join(node_html_parts)

    st.markdown(f"""<div style="background:rgba(0,0,0,0.25);border:1px solid rgba(0,191,255,0.15);
        border-radius:12px;padding:20px;overflow-x:auto;white-space:nowrap;margin:8px 0;">
        {flow_html}
    </div>""", unsafe_allow_html=True)


def _render_step_card(step, frames):
    """Render a single disassembly step card with evidence frame."""
    conf = step["confidence"]
    if conf >= 0.7:
        s_color, status = "#00FF7F", "VERIFIED"
    elif conf >= 0.4:
        s_color, status = "#FFD700", "ESTIMATED"
    else:
        s_color, status = "#FF6B6B", "NOT VERIFIED"

    # Get frame thumbnail
    frame = frames[step["frame_index"]] if step["frame_index"] < len(frames) else None
    thumb_html = ""
    if frame:
        thumb_html = f"""<img src="data:image/jpeg;base64,{frame['img_b64']}"
            style="width:120px;height:80px;object-fit:cover;border-radius:6px;
            border:1px solid rgba(255,255,255,0.1);"/>"""

    hazard_html = ""
    if step["is_hazardous"]:
        hazard_html = f"""<div style="background:rgba(255,0,0,0.1);border:1px solid rgba(255,0,0,0.3);
            border-radius:6px;padding:6px 10px;margin-top:6px;color:#FF4444;font-size:.72rem;">
            \u26a0\ufe0f {step['safety_note']}</div>"""

    st.markdown(f"""<div style="background:rgba(0,0,0,0.3);border-left:4px solid {s_color};
        border-radius:0 12px 12px 0;padding:14px 16px;margin-bottom:8px;
        display:flex;gap:14px;align-items:flex-start;">
        <div style="flex-shrink:0;">{thumb_html}</div>
        <div style="flex:1;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="color:#ddd;font-size:.9rem;font-weight:700;">
                    {step['component_icon']} Step {step['step']}: {step['component_name']}</span>
                <span style="color:{s_color};font-size:.65rem;font-weight:700;
                    background:{s_color}15;padding:2px 10px;border-radius:8px;
                    border:1px solid {s_color}33;">{status}</span>
            </div>
            <div style="color:#aaa;font-size:.8rem;margin-top:4px;">{step['action']}</div>
            <div style="color:#888;font-size:.72rem;margin-top:4px;">
                \u23f1\ufe0f {step['timestamp']} | Confidence: {conf*100:.0f}% |
                Change: {step['change_score']*100:.1f}%</div>
            {hazard_html}
        </div>
    </div>""", unsafe_allow_html=True)
