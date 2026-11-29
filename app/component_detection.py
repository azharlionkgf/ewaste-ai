"""
Advanced Electronic Component Detection AI Module
Detects and identifies electronic components from uploaded e-waste images.
Uses OpenCV contour analysis with heuristic classification.
Part of EcoReclaim AI Enterprise.
"""

import streamlit as st
import cv2
import numpy as np
import os
import json
import base64
import time
from datetime import datetime
from io import BytesIO

# ---- Constants ----
MAX_FILE_SIZE_MB = 15
ALLOWED_IMAGE_EXT = ["jpg", "jpeg", "png", "webp", "bmp"]
ALLOWED_VIDEO_EXT = ["mp4", "avi", "mov", "mkv"]

COMPONENT_CATEGORIES = {
    "battery": {"color": (0, 0, 200), "icon": "\U0001f50b", "hazardous": True},
    "circuit_board": {"color": (0, 180, 0), "icon": "\U0001f4df", "hazardous": True},
    "processor_ic": {"color": (200, 100, 0), "icon": "\U0001f9e0", "hazardous": False},
    "display": {"color": (200, 200, 0), "icon": "\U0001f4f1", "hazardous": False},
    "camera_module": {"color": (0, 200, 200), "icon": "\U0001f4f7", "hazardous": False},
    "speaker": {"color": (200, 0, 200), "icon": "\U0001f50a", "hazardous": False},
    "connector": {"color": (100, 100, 255), "icon": "\U0001f50c", "hazardous": False},
    "charging_port": {"color": (255, 165, 0), "icon": "\u26a1", "hazardous": False},
    "cable_wire": {"color": (128, 128, 0), "icon": "\U0001f517", "hazardous": False},
    "metal_frame": {"color": (192, 192, 192), "icon": "\U0001f6e1\ufe0f", "hazardous": False},
    "plastic_housing": {"color": (160, 82, 45), "icon": "\U0001f4e6", "hazardous": False},
    "component_unknown": {"color": (128, 128, 128), "icon": "\u2753", "hazardous": False},
}

CATEGORY_LABELS = {
    "battery": "Battery",
    "circuit_board": "Circuit Board (PCB)",
    "processor_ic": "Processor / IC",
    "display": "Display Panel",
    "camera_module": "Camera Module",
    "speaker": "Speaker",
    "connector": "Connector",
    "charging_port": "Charging Port",
    "cable_wire": "Cable / Wire",
    "metal_frame": "Metal Frame",
    "plastic_housing": "Plastic Housing",
    "component_unknown": "Unknown Component",
}


def _classify_contour_heuristic(contour, img_gray, img_h, img_w):
    """
    Classify a contour region using heuristic rules based on shape, size, position and intensity.
    Returns (category, confidence).
    NOTE: This is a heuristic approximation, NOT a trained model detection.
    """
    x, y, w, h = cv2.boundingRect(contour)
    area = cv2.contourArea(contour)
    perimeter = cv2.arcLength(contour, True)
    aspect_ratio = w / max(h, 1)
    extent = area / max(w * h, 1)
    solidity_hull = cv2.convexHull(contour)
    hull_area = cv2.contourArea(solidity_hull)
    solidity = area / max(hull_area, 1)

    # Region intensity
    roi = img_gray[y:y+h, x:x+w]
    if roi.size == 0:
        return "component_unknown", 0.10

    mean_intensity = float(np.mean(roi))
    std_intensity = float(np.std(roi))

    rel_area = area / max(img_h * img_w, 1)
    rel_x = (x + w / 2) / img_w
    rel_y = (y + h / 2) / img_h

    # Heuristic classification rules
    # Large dark rectangular region at center -> likely display
    if rel_area > 0.15 and mean_intensity < 80 and 0.8 < aspect_ratio < 2.5:
        return "display", 0.30

    # Large region covering most of the image -> housing/frame
    if rel_area > 0.25:
        if mean_intensity > 150:
            return "metal_frame", 0.25
        else:
            return "plastic_housing", 0.22

    # Very small square-ish dark region -> could be IC/processor
    if rel_area < 0.02 and 0.7 < aspect_ratio < 1.4 and mean_intensity < 100 and solidity > 0.8:
        return "processor_ic", 0.25

    # Small rectangular region with moderate intensity -> connector
    if rel_area < 0.03 and (aspect_ratio > 2.5 or aspect_ratio < 0.4):
        return "connector", 0.20

    # Green-tinted region (higher green channel in color) -> circuit board
    # We only have grayscale, so use moderate intensity + texture
    if 0.03 < rel_area < 0.20 and 60 < mean_intensity < 160 and std_intensity > 30:
        return "circuit_board", 0.28

    # Small region at bottom center -> charging port
    if rel_area < 0.015 and rel_y > 0.8 and 0.3 < rel_x < 0.7:
        return "charging_port", 0.18

    # Small circular region near top -> camera module
    circularity = 4 * np.pi * area / max(perimeter * perimeter, 1)
    if rel_area < 0.02 and circularity > 0.6 and rel_y < 0.3:
        return "camera_module", 0.22

    # Elongated thin region -> cable/wire
    if aspect_ratio > 4.0 or aspect_ratio < 0.25:
        if rel_area < 0.05:
            return "cable_wire", 0.18

    # Medium dark region -> could be battery
    if 0.05 < rel_area < 0.25 and mean_intensity < 100 and solidity > 0.75:
        return "battery", 0.22

    # Small region with high intensity -> speaker or LED
    if rel_area < 0.01 and mean_intensity > 180:
        return "speaker", 0.15

    return "component_unknown", 0.12


def detect_components_opencv(image_bytes):
    """
    Detect electronic components using OpenCV contour analysis.
    Returns list of detections: [{category, label, confidence, bbox, verified, condition}]
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        return [], None, "Failed to decode image"

    img_h, img_w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Preprocessing
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    # Adaptive threshold for component edges
    thresh = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY_INV, 11, 2)
    # Morphological operations to clean up
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=2)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=1)

    # Find contours
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # Filter contours by area (remove noise)
    min_area = img_h * img_w * 0.005  # At least 0.5% of image
    max_area = img_h * img_w * 0.80   # At most 80% of image
    valid_contours = [c for c in contours if min_area < cv2.contourArea(c) < max_area]

    # Sort by area (largest first), limit to top 20
    valid_contours.sort(key=cv2.contourArea, reverse=True)
    valid_contours = valid_contours[:20]

    detections = []
    annotated = img.copy()

    for i, contour in enumerate(valid_contours):
        category, confidence = _classify_contour_heuristic(contour, gray, img_h, img_w)
        x, y, w, h = cv2.boundingRect(contour)

        label = CATEGORY_LABELS.get(category, "Unknown")
        cat_info = COMPONENT_CATEGORIES.get(category, COMPONENT_CATEGORIES["component_unknown"])
        color_bgr = cat_info["color"]

        detection = {
            "id": i + 1,
            "category": category,
            "label": label,
            "confidence": round(confidence, 2),
            "bbox": [int(x), int(y), int(w), int(h)],
            "verified": False,
            "verification_status": "HEURISTIC - NOT VERIFIED",
            "condition": "Unknown (visual inspection needed)",
            "hazardous": cat_info["hazardous"],
            "icon": cat_info["icon"],
            "area_pct": round(cv2.contourArea(contour) / (img_h * img_w) * 100, 1),
        }
        detections.append(detection)

        # Draw bounding box on annotated image
        cv2.rectangle(annotated, (x, y), (x + w, y + h), color_bgr, 2)
        # Label background
        label_text = label + " " + str(int(confidence * 100)) + "%"
        (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        cv2.rectangle(annotated, (x, y - th - 8), (x + tw + 6, y), color_bgr, -1)
        cv2.putText(annotated, label_text, (x + 3, y - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

    # Encode annotated image
    _, buf = cv2.imencode(".png", annotated)
    annotated_bytes = buf.tobytes()

    return detections, annotated_bytes, None


def detect_components_from_video_frame(video_bytes, frame_idx=0):
    """Extract a frame from video and run component detection."""
    import tempfile
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp.write(video_bytes)
            tmp_path = tmp.name

        cap = cv2.VideoCapture(tmp_path)
        if not cap.isOpened():
            return [], None, "Failed to open video"

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        target = min(frame_idx, total_frames - 1)
        cap.set(cv2.CAP_PROP_POS_FRAMES, target)
        ret, frame = cap.read()
        cap.release()

        if not ret:
            return [], None, "Failed to read video frame"

        _, buf = cv2.imencode(".png", frame)
        return detect_components_opencv(buf.tobytes())
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def generate_detection_report(detections, filename, annotated_b64=None):
    """Generate component detection report as markdown."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total = len(detections)
    hazardous = sum(1 for d in detections if d.get("hazardous"))
    categories_found = set(d["category"] for d in detections)

    report = "# \U0001f50d Electronic Component Detection Report\n\n"
    report += "**Generated:** " + ts + "\n"
    report += "**Source:** " + filename + "\n"
    report += "**Detection Method:** OpenCV Contour Analysis (Heuristic)\n"
    report += "**Total Components Detected:** " + str(total) + "\n"
    report += "**Hazardous Components:** " + str(hazardous) + "\n"
    report += "**Categories Found:** " + str(len(categories_found)) + "\n\n"

    report += "> **\u26a0\ufe0f IMPORTANT DISCLAIMER:** All detections are based on heuristic\n"
    report += "> contour analysis, NOT a trained object detection model. Results are\n"
    report += "> approximations and should be verified by manual inspection.\n"
    report += "> Confidence scores reflect heuristic certainty, not model accuracy.\n\n"

    report += "---\n\n## Detection Results\n\n"
    report += "| # | Component | Category | Confidence | Area % | Hazardous | Status |\n"
    report += "|---|-----------|----------|-----------|--------|-----------|--------|\n"

    for d in detections:
        haz_str = "\u26a0\ufe0f YES" if d["hazardous"] else "\u2705 No"
        report += "| " + str(d["id"]) + " | " + d["icon"] + " " + d["label"]
        report += " | " + d["category"] + " | " + str(int(d["confidence"] * 100)) + "%"
        report += " | " + str(d["area_pct"]) + "% | " + haz_str
        report += " | " + d["verification_status"] + " |\n"

    report += "\n---\n\n## Category Summary\n\n"
    cat_counts = {}
    for d in detections:
        cat_counts[d["label"]] = cat_counts.get(d["label"], 0) + 1
    for label, count in sorted(cat_counts.items(), key=lambda x: -x[1]):
        report += "- **" + label + ":** " + str(count) + " detected\n"

    report += "\n---\n\n## Methodology\n\n"
    report += "1. Image preprocessed with Gaussian blur and adaptive thresholding\n"
    report += "2. Morphological operations applied to reduce noise\n"
    report += "3. External contours extracted using OpenCV\n"
    report += "4. Contours filtered by area (0.5% - 80% of image)\n"
    report += "5. Each contour classified using heuristic rules based on:\n"
    report += "   - Shape (aspect ratio, solidity, circularity)\n"
    report += "   - Size (relative area)\n"
    report += "   - Position (relative x, y coordinates)\n"
    report += "   - Intensity (mean and standard deviation)\n"
    report += "6. Bounding boxes drawn with category-specific colors\n\n"

    report += "---\n\n## Limitations\n\n"
    report += "- No trained object detection model (YOLO/SSD) is available\n"
    report += "- Classification is based on shape heuristics, not learned features\n"
    report += "- Internal components cannot be detected from external images\n"
    report += "- Confidence scores are heuristic estimates, not model probabilities\n"
    report += "- Overlapping or obscured components may be missed\n"
    report += "- A trained component detection model would significantly improve accuracy\n\n"

    report += "---\n\n*Generated by EcoReclaim AI Enterprise \u2014 Component Detection Module*\n"
    return report


def _get_confidence_color(conf):
    """Return color class for confidence level."""
    if conf >= 0.5:
        return "#00ff7f"
    elif conf >= 0.25:
        return "#ffd700"
    else:
        return "#ff6347"


def render_component_detection():
    """Main Streamlit render function for Component Detection module."""

    # ---- CSS ----
    st.markdown("""<style>
    .cd-header{background:linear-gradient(135deg,rgba(10,25,45,.95),rgba(6,14,26,.95));
    border:1px solid #00f0ff;border-radius:12px;padding:20px 24px;margin-bottom:20px;
    box-shadow:0 0 30px rgba(0,240,255,.15)}
    .cd-title{font-size:2rem;font-weight:800;background:linear-gradient(135deg,#00f0ff,#00ff7f);
    -webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:0}
    .cd-sub{color:#94a3b8;font-size:.85rem;margin-top:4px}
    .cd-card{background:rgba(10,20,35,.9);border:1px solid rgba(0,240,255,.15);
    border-radius:10px;padding:16px;margin-bottom:12px}
    .cd-badge{display:inline-block;background:rgba(255,99,71,.12);border:1px solid #ff6347;
    color:#ff6347;font-size:.7rem;font-weight:700;padding:3px 10px;border-radius:12px;
    letter-spacing:1px;margin-top:8px}
    .cd-stat{display:inline-block;background:rgba(0,240,255,.08);border:1px solid rgba(0,240,255,.3);
    color:#00f0ff;font-size:.75rem;font-weight:600;padding:4px 12px;border-radius:12px;margin:4px 4px 0 0}
    .cd-comp{background:rgba(10,20,35,.88);border:1px solid rgba(0,240,255,.12);border-radius:8px;
    padding:12px;margin-bottom:8px;cursor:pointer;transition:all .2s}
    .cd-comp:hover{border-color:#00f0ff;transform:translateY(-1px)}
    </style>""", unsafe_allow_html=True)

    # ---- Header ----
    st.markdown("""<div class="cd-header">
    <div class="cd-title">\U0001f50d ADVANCED COMPONENT DETECTION AI</div>
    <div class="cd-sub">Upload an e-waste image \u2192 AI detects and identifies electronic components</div>
    <div class="cd-badge">\u26a0\ufe0f HEURISTIC DETECTION \u2014 NO TRAINED MODEL AVAILABLE</div>
    </div>""", unsafe_allow_html=True)

    # ---- Tabs ----
    tab_detect, tab_results, tab_report = st.tabs([
        "\U0001f4f7 Upload & Detect",
        "\U0001f9e9 Detection Results",
        "\U0001f4cb Report"
    ])

    with tab_detect:
        st.markdown('<div class="cd-card">', unsafe_allow_html=True)
        st.markdown("### \U0001f4e4 Upload E-Waste Image or Video")

        col_mode, _ = st.columns([1, 2])
        with col_mode:
            input_mode = st.radio("Input Type", ["Image", "Video Frame"], horizontal=True, key="cd_mode")

        if input_mode == "Image":
            uploaded = st.file_uploader(
                "Choose an e-waste image",
                type=ALLOWED_IMAGE_EXT,
                key="cd_upload_img",
                help="Supported: " + ", ".join(ALLOWED_IMAGE_EXT) + " | Max " + str(MAX_FILE_SIZE_MB) + "MB"
            )
        else:
            uploaded = st.file_uploader(
                "Choose a video file",
                type=ALLOWED_VIDEO_EXT,
                key="cd_upload_vid",
                help="Supported: " + ", ".join(ALLOWED_VIDEO_EXT) + " | Max " + str(MAX_FILE_SIZE_MB) + "MB"
            )

        if uploaded:
            file_bytes = uploaded.read()
            uploaded.seek(0)
            size_mb = len(file_bytes) / (1024 * 1024)

            if size_mb > MAX_FILE_SIZE_MB:
                st.error("\u274c File too large: {:.1f}MB (max {}MB)".format(size_mb, MAX_FILE_SIZE_MB))
                st.markdown('</div>', unsafe_allow_html=True)
                return

            ext = uploaded.name.rsplit(".", 1)[-1].lower() if "." in uploaded.name else ""

            st.markdown("---")

            if input_mode == "Image":
                st.image(file_bytes, caption="\U0001f4f7 " + uploaded.name, use_container_width=True)
            else:
                st.video(file_bytes)

            st.markdown("---")

            # Detection info
            st.markdown("""<div class="cd-card">
            <div style="font-size:.85rem;font-weight:700;color:#ffd700">\u26a0\ufe0f Detection Method: OpenCV Heuristic Contour Analysis</div>
            <div style="font-size:.72rem;color:#94a3b8;margin-top:4px">
            No trained object detection model (YOLO/SSD) is available. Detections are based on
            contour shape analysis and heuristic rules. Results should be verified by manual inspection.
            All detections are marked as NOT VERIFIED.
            </div></div>""", unsafe_allow_html=True)

            if st.button("\U0001f50d Run Component Detection", type="primary", use_container_width=True):
                with st.spinner("\U0001f916 Analyzing image for electronic components..."):
                    if input_mode == "Image":
                        detections, annotated_bytes, error = detect_components_opencv(file_bytes)
                    else:
                        frame_idx = st.session_state.get("cd_frame_idx", 0)
                        detections, annotated_bytes, error = detect_components_from_video_frame(file_bytes, frame_idx)

                if error:
                    st.error("\u274c Detection failed: " + str(error))
                else:
                    st.session_state["cd_detections"] = detections
                    st.session_state["cd_annotated"] = annotated_bytes
                    st.session_state["cd_filename"] = uploaded.name
                    st.session_state["cd_done"] = True

                    # Show quick summary
                    st.success("\u2705 Detection complete! Found " + str(len(detections)) + " component regions.")
                    if annotated_bytes:
                        st.image(annotated_bytes, caption="\U0001f50d Annotated Image with Bounding Boxes", use_container_width=True)

                    st.info("\U0001f449 Switch to the **Detection Results** tab for detailed component information.")

            # Video frame selector
            if input_mode == "Video":
                st.number_input("Frame index to analyze", min_value=0, max_value=9999,
                                value=0, key="cd_frame_idx",
                                help="Select which frame to extract and analyze")

        st.markdown('</div>', unsafe_allow_html=True)

        # Supported categories
        st.markdown("### \U0001f4cb Detectable Component Categories")
        cat_cols = st.columns(4)
        for i, (cat_id, cat_info) in enumerate(COMPONENT_CATEGORIES.items()):
            with cat_cols[i % 4]:
                label = CATEGORY_LABELS.get(cat_id, cat_id)
                haz = "\u26a0\ufe0f" if cat_info["hazardous"] else "\u2705"
                r, g, b = cat_info["color"]
                st.markdown(
                    '<div class="cd-card" style="text-align:center;padding:10px">'
                    '<div style="font-size:1.3rem">' + cat_info["icon"] + '</div>'
                    '<div style="font-size:.78rem;font-weight:700;color:#f8fafc;margin-top:2px">' + label + '</div>'
                    '<div style="font-size:.6rem;color:rgb(' + str(r) + ',' + str(g) + ',' + str(b) + ');margin-top:2px">'
                    + haz + '</div></div>', unsafe_allow_html=True
                )

    with tab_results:
        if st.session_state.get("cd_done"):
            detections = st.session_state.get("cd_detections", [])
            annotated_bytes = st.session_state.get("cd_annotated")

            # Stats bar
            total = len(detections)
            hazardous_count = sum(1 for d in detections if d.get("hazardous"))
            cats_found = len(set(d["category"] for d in detections))

            st.markdown(
                '<span class="cd-stat">\U0001f9e9 Total: ' + str(total) + ' components</span>'
                '<span class="cd-stat">\u26a0\ufe0f Hazardous: ' + str(hazardous_count) + '</span>'
                '<span class="cd-stat">\U0001f4ca Categories: ' + str(cats_found) + '</span>'
                '<span class="cd-stat">\U0001f50d Method: OpenCV Heuristic</span>',
                unsafe_allow_html=True
            )

            st.markdown("---")

            # Annotated image
            if annotated_bytes:
                st.image(annotated_bytes, caption="\U0001f50d Detection Results with Bounding Boxes",
                         use_container_width=True)

            st.markdown("---")

            # Category filter
            all_cats = sorted(set(d["category"] for d in detections))
            cat_labels = [CATEGORY_LABELS.get(c, c) for c in all_cats]
            selected = st.multiselect("Filter by category", cat_labels, default=cat_labels, key="cd_filter")

            # Component cards
            filtered = [d for d in detections if CATEGORY_LABELS.get(d["category"], d["category"]) in selected]

            for det in filtered:
                conf_color = _get_confidence_color(det["confidence"])
                haz_badge = (' <span style="color:#ff6347;font-weight:700">\u26a0\ufe0f HAZARDOUS</span>'
                             if det["hazardous"] else '')

                with st.expander(det["icon"] + " #" + str(det["id"]) + " \u2014 " + det["label"] +
                                 " (" + str(int(det["confidence"] * 100)) + "% confidence)", expanded=False):
                    c1, c2 = st.columns([1, 1])
                    with c1:
                        st.markdown("**Category:** " + det["label"])
                        st.markdown("**Bounding Box:** x=" + str(det["bbox"][0]) + " y=" + str(det["bbox"][1]) +
                                    " w=" + str(det["bbox"][2]) + " h=" + str(det["bbox"][3]))
                        st.markdown("**Area:** " + str(det["area_pct"]) + "% of image")
                        st.markdown("**Condition:** " + det["condition"])
                    with c2:
                        st.markdown(
                            '<div style="margin-bottom:8px">'
                            '<span style="font-size:.8rem;font-weight:700">Confidence:</span> '
                            '<span style="color:' + conf_color + ';font-weight:800;font-size:1.1rem">'
                            + str(int(det["confidence"] * 100)) + '%</span></div>'
                            '<div style="height:8px;background:rgba(255,255,255,.05);border-radius:4px;overflow:hidden">'
                            '<div style="width:' + str(int(det["confidence"] * 100)) + '%;height:100%;background:'
                            + conf_color + ';border-radius:4px"></div></div>'
                            + haz_badge +
                            '<div class="cd-badge" style="margin-top:8px">' + det["verification_status"] + '</div>',
                            unsafe_allow_html=True
                        )

            # Export JSON
            if detections:
                export_data = {
                    "filename": st.session_state.get("cd_filename", "unknown"),
                    "timestamp": datetime.now().isoformat(),
                    "method": "OpenCV Heuristic Contour Analysis",
                    "disclaimer": "All detections are heuristic approximations. NOT VERIFIED.",
                    "total_components": len(detections),
                    "detections": detections
                }
                st.download_button(
                    label="\U0001f4e5 Export Detection Results (JSON)",
                    data=json.dumps(export_data, indent=2),
                    file_name="component_detections.json",
                    mime="application/json",
                    use_container_width=True
                )

                # Export annotated image
                if annotated_bytes:
                    st.download_button(
                        label="\U0001f5bc\ufe0f Download Annotated Image",
                        data=annotated_bytes,
                        file_name="annotated_detection.png",
                        mime="image/png",
                        use_container_width=True
                    )

        else:
            st.info("\U0001f4f7 Upload an image in the **Upload & Detect** tab first and run detection.")

    with tab_report:
        if st.session_state.get("cd_done"):
            detections = st.session_state.get("cd_detections", [])
            filename = st.session_state.get("cd_filename", "unknown")

            report = generate_detection_report(detections, filename)
            st.markdown(report)

            st.download_button(
                label="\U0001f4e5 Download Report (Markdown)",
                data=report,
                file_name="component_detection_report.md",
                mime="text/markdown",
                use_container_width=True
            )
        else:
            st.info("\U0001f4f7 Run component detection first to see the report.")
