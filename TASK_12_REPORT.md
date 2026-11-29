# TASK 12 REPORT: Video-to-Disassembly Graph AI

**Project:** EcoReclaim AI Enterprise  
**Student:** Azhar Fareed Mulla | USN: 2SA25MC002  
**Guide:** Dr. Nisha S Amin  
**Date:** 2026-11-16  

---

## 1. Features Implemented

### 1.1 Video Upload & Validation
| Feature | Details |
|---------|---------|
| Supported formats | MP4, MOV, AVI, MKV, WEBM |
| Max file size | 200 MB |
| Validation | File type, size, empty check |

### 1.2 Frame Extraction (OpenCV)
| Feature | Details |
|---------|---------|
| Engine | OpenCV 4.13.0 (`cv2.VideoCapture`) |
| Interval control | User-adjustable 0.5–10s slider |
| Max frames | Configurable up to 60 frames |
| Auto-adjust | Short videos get smaller intervals automatically |
| Output | Base64 JPEG thumbnails + timestamps |

### 1.3 Frame Difference Analysis
| Feature | Details |
|---------|---------|
| Method | Gaussian blur + absolute difference between consecutive gray frames |
| Key frame detection | change_score > 0.03 threshold |
| Color analysis | Dominant hue, brightness, saturation, skin-tone ratio |
| Hand detection | HSV skin-color range detection for manual handling |
| PCB detection | Green channel dominance heuristic |

### 1.4 Component Detection (Heuristic)
| Feature | Details |
|---------|---------|
| Method | Frame-difference + sequential position heuristic |
| Components DB | 30 known component types with icons |
| Confidence levels | 0.15–0.50 (heuristic baseline) |
| Status labels | VERIFIED (≥70%), ESTIMATED (40–70%), NOT VERIFIED (<40%) |
| Safety flags | 4 hazardous components (battery, glass, power, capacitor) |
| Tool recognition DB | 13 tool types defined |
| Honest labeling | All heuristic results marked as "NOT VERIFIED" or "ESTIMATED" |

### 1.5 Disassembly Graph
| Feature | Details |
|---------|---------|
| Structure | Directed graph — nodes (components) + edges (removal order) |
| Nodes | Component name, icon, step number, confidence, hazard flag |
| Edges | From→To with step label and confidence |
| Visual rendering | Horizontal flow graph with colored borders |
| Summary stats | Total/Verified/Estimated/Unverified counts |

### 1.6 Disassembly Timeline
| Feature | Details |
|---------|---------|
| Layout | Vertical timeline with evidence frame thumbnails |
| Step cards | Component icon, name, action, confidence bar, timestamp |
| Safety warnings | Red hazard badges for batteries, capacitors, glass |
| Evidence frames | Clickable thumbnails linked to video timestamp |

### 1.7 Key Frames Gallery
| Feature | Details |
|---------|---------|
| Display | 4-column grid of key frames with timestamps |
| Change score | Visual delta percentage per frame |
| Max display | 16 key frames |

### 1.8 Report Generation & Export
| Feature | Details |
|---------|---------|
| Format | Markdown (.md) download |
| Sections | Video metadata, Disassembly sequence, Graph summary, Safety warnings, Dependency graph |
| Disclaimers | "Frame-difference heuristics, not trained object detector" |

### 1.9 Cross-Module Integration
| Feature | Details |
|---------|---------|
| Session state | Results stored in `st.session_state['video_analysis_result']` |
| Autopsy link | `last_autopsy_category` accessible from video results |
| Safety module | Uses same hazard component definitions |

---

## 2. Files Changed

| File | Action | Size | Description |
|------|--------|------|-------------|
| `app/video_disassembly.py` | **CREATED** | 35,381 bytes | Complete video analysis module |
| `app/streamlit_app.py` | **MODIFIED** | 329,182 bytes | Added import, 2 nav entries, page route |
| `assets/test_videos/test_disassembly.mp4` | **CREATED** | 1,970,509 bytes | Synthetic test video (10s, 10fps) |

### Unchanged:
- ❌ ML models, 3D Lab, Intelligence Engine, Digital Autopsy — all untouched
- ❌ Datasets — untouched
- ❌ No new packages installed (OpenCV already available)

---

## 3. Architecture

```
User uploads MP4/MOV/AVI
        │
        ▼
┌──────────────────┐
│ validate_video()  │──→ Reject invalid files
└───────┬──────────┘
        │
        ▼  (save to temp file)
┌──────────────────┐
│ extract_video_    │──→ FPS, resolution, duration
│ metadata()        │
└───────┬──────────┘
        │
        ▼
┌──────────────────┐
│ extract_frames() │──→ Sample at N-second intervals
│ (OpenCV)         │    → Base64 JPEG thumbnails
└───────┬──────────┘
        │
        ▼
┌──────────────────────┐
│ compute_frame_       │──→ Gray + blur + absdiff
│ difference()         │    → Key frame detection
└───────┬──────────────┘
        │
        ▼
┌──────────────────────┐
│ detect_components_   │──→ Heuristic component guess
│ heuristic()          │    → Confidence + safety flags
└───────┬──────────────┘
        │
        ▼
┌──────────────────────┐
│ build_disassembly_   │──→ Nodes + Edges graph
│ graph()              │
└───────┬──────────────┘
        │
        ├──→ _display_results() → Full UI
        ├──→ _render_graph_visual() → Flow chart
        ├──→ _render_step_card() → Timeline
        └──→ generate_disassembly_report_md() → Download
```

---

## 4. Component Knowledge Base

| Category | Count | Examples |
|----------|-------|---------|
| Device parts | 30 | Battery, Screen, Motherboard, Camera, Speaker, Frame, etc. |
| Hazardous components | 4 | Battery, Glass, Power Supply, Capacitor |
| Tools | 13 | Screwdriver, Spudger, Suction Cup, Tweezers, Heat Gun, etc. |

---

## 5. Tests & Results

### Test Execution
```
Date: 2026-11-16
Test video: assets/test_videos/test_disassembly.mp4 (10s, 10fps, 320x240, synthetic)
Result: 14/14 PASSED, 0 WARN, 0 FAIL
```

### Detailed Results

| # | Test | Status | Details |
|---|------|--------|---------|
| 1.1 | Compile | ✅ PASS | Both .py files compile OK |
| 1.2 | Module Import | ✅ PASS | 30 components, 13 tools, 5 video types |
| 1.3 | Streamlit Integration | ✅ PASS | var, route, nav all present (3 refs) |
| 2.1 | Create Test Video | ✅ PASS | 1.9MB synthetic MP4, 10fps |
| 3.1 | Video Metadata | ✅ PASS | fps=10, frames=100, 10.0s, 320x240 |
| 3.2 | Frame Extraction | ✅ PASS | 10 frames, 00:00–00:09 |
| 3.3 | Frame Difference | ✅ PASS | 10 key frames, max_change=0.1957 |
| 3.4 | Color Analysis | ✅ PASS | brightness=0.247, hands=False |
| 4.1 | Component Detection | ✅ PASS | 10 steps, first=Complete Device |
| 4.2 | Safety Warnings | ✅ PASS | 4 hazardous: battery, glass, power, capacitor |
| 5.1 | Graph Building | ✅ PASS | 7 nodes, 7 edges, 1 hazardous |
| 6.1 | Report Generation | ✅ PASS | 2,232 chars markdown |
| 7.1 | File Validation | ✅ PASS | 4/4 checks (null, wrong type, valid, oversized) |
| 8.1 | Full Pipeline | ✅ PASS | 0.22s total pipeline time |

### Streamlit Server Test
| Check | Status |
|-------|--------|
| Server starts on 8501 | ✅ PASS |
| Health check HTTP 200 | ✅ PASS |

---

## 6. Detection Method & Honesty Disclosure

| Aspect | Current Implementation | Future Improvement |
|--------|----------------------|-------------------|
| Object detection | Frame-difference heuristic | YOLO/Faster R-CNN trained on e-waste |
| Component ID | Sequential position guess | Vision model per-component classifier |
| Tool detection | Keyword DB only | Tool detection CNN |
| Action recognition | Change score threshold | Temporal action recognition (I3D/SlowFast) |
| Tracking | Frame order only | DeepSORT / ByteTrack multi-object tracker |
| Confidence | Fixed low baselines (15–50%) | Model-trained calibrated scores |

> **All current detections are clearly labeled as NOT VERIFIED or ESTIMATED.**
> The system does not fabricate component identities or removal sequences.

---

## 7. Limitations & Next Steps

| Limitation | Impact | Future Solution |
|-----------|--------|----------------|
| No trained object detector | Components are guessed, not detected | Train YOLO on e-waste component dataset |
| No real disassembly video tested | Only synthetic test video | Test with real iFixit teardown videos |
| No audio analysis | Cannot detect tool sounds or narration | Add speech-to-text for instruction extraction |
| No OCR on components | Cannot read labels/part numbers | Add OCR pipeline (Tesseract/EasyOCR) |
| No temporal action model | Cannot recognize specific actions | Train I3D/SlowFast on disassembly actions |
| Heuristic confidence is low | All results 15–50% confidence | Train proper detector for higher confidence |
| No persistent storage | Results lost on refresh | Save to database for history |
| No multi-device support | One video at a time | Batch video processing |

---

## 8. Safety Implementation

| Rule | Implementation |
|------|---------------|
| Battery warnings | Flagged as HAZARDOUS with fire/explosion safety note |
| Capacitor warnings | "May hold dangerous charge" safety note |
| Glass warnings | "Sharp edges — cut risk" safety note |
| Power supply warnings | "Capacitors may hold charge" safety note |
| Disclaimer | "This is a planning/analysis tool, not instructions to disassemble" |
| Professional handling | Red warning badge for all hazardous components |

---

## 9. Summary

| Metric | Value |
|--------|-------|
| New files created | 2 (video_disassembly.py + test_video.mp4) |
| Files modified | 1 (streamlit_app.py) |
| Total new code | ~35 KB |
| Functions created | 12 (extract, analyze, detect, graph, report, render, validate) |
| Component DB entries | 30 components + 13 tools |
| Tests passed | 14/14 (100%) |
| Pipeline speed | 0.22s for 10-second video |
| External packages added | 0 (OpenCV already installed) |
| Existing modules preserved | ALL ✅ |

**Task 12: COMPLETE ✅**
