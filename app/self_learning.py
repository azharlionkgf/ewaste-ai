"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    SELF-LEARNING AI WITH EXPERT VERIFICATION               ║
║                         EcoReclaim AI Enterprise v7.5                      ║
║                                                                            ║
║  Feedback collection · Expert review · Model versioning · Audit logging    ║
║  Student: Azhar Fareed Mulla | USN: 2SA25MC002 | Guide: Dr. Nisha S Amin  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import json
import os
import hashlib
import pickle
import csv
from datetime import datetime
from pathlib import Path
from collections import Counter

# ─── Constants ────────────────────────────────────────────────────────────────

_BASE = Path(os.path.dirname(os.path.abspath(__file__))).parent
_FEEDBACK_DIR = _BASE / "data" / "feedback"
_MODEL_VERSIONS_DIR = _BASE / "models" / "versions"
_AUDIT_LOG_FILE = _BASE / "data" / "feedback" / "audit_log.jsonl"
_FEEDBACK_DB_FILE = _BASE / "data" / "feedback" / "feedback_db.json"
_MODEL_REGISTRY_FILE = _BASE / "models" / "versions" / "model_registry.json"

# Ensure directories exist
_FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
_MODEL_VERSIONS_DIR.mkdir(parents=True, exist_ok=True)

VERDICT_OPTIONS = ["Correct", "Incorrect", "Partially Correct"]
MODULES = ["Device Identification", "Component Detection", "Material Analysis"]
REVIEWER_ROLES = ["User", "Expert", "Administrator"]

# ─── CSS ──────────────────────────────────────────────────────────────────────

_CSS = """
<style>
.sl-card{background:linear-gradient(135deg,#0a0a0a 0%,#1a1a2e 50%,#0a0a0a 100%);
 border:1px solid rgba(0,255,136,.15);border-radius:12px;padding:24px;margin:12px 0;
 box-shadow:0 4px 24px rgba(0,255,136,.06)}
.sl-stat{text-align:center;padding:16px}
.sl-stat .num{font-size:2.2rem;font-weight:800;background:linear-gradient(135deg,#00ff88,#00ccff);
 -webkit-background-clip:text;-webkit-text-fill-color:transparent;font-family:'Courier New',monospace}
.sl-stat .lbl{font-size:.7rem;letter-spacing:2px;color:#888;margin-top:4px;text-transform:uppercase}
.sl-badge{display:inline-block;padding:3px 10px;border-radius:20px;font-size:.7rem;font-weight:700;
 letter-spacing:1px;margin:2px}
.sl-badge-pending{background:rgba(255,193,7,.15);color:#ffc107;border:1px solid rgba(255,193,7,.3)}
.sl-badge-verified{background:rgba(0,255,136,.15);color:#00ff88;border:1px solid rgba(0,255,136,.3)}
.sl-badge-rejected{background:rgba(255,71,87,.15);color:#ff4757;border:1px solid rgba(255,71,87,.3)}
.sl-badge-correct{background:rgba(0,255,136,.15);color:#00ff88;border:1px solid rgba(0,255,136,.3)}
.sl-badge-incorrect{background:rgba(255,71,87,.15);color:#ff4757;border:1px solid rgba(255,71,87,.3)}
.sl-badge-partial{background:rgba(255,193,7,.15);color:#ffc107;border:1px solid rgba(255,193,7,.3)}
.sl-header{font-size:1.1rem;font-weight:700;color:#00ff88;letter-spacing:1.5px;
 border-bottom:1px solid rgba(0,255,136,.2);padding-bottom:8px;margin-bottom:16px}
.sl-audit{font-family:'Courier New',monospace;font-size:.72rem;color:#aaa;
 background:#0d0d0d;padding:8px 12px;border-left:3px solid #00ff88;margin:4px 0;border-radius:4px}
.sl-version-card{background:linear-gradient(135deg,#111 0%,#1a1a2e 100%);
 border:1px solid rgba(0,204,255,.2);border-radius:10px;padding:18px;margin:8px 0}
.sl-version-active{border-color:#00ff88;box-shadow:0 0 16px rgba(0,255,136,.12)}
</style>
"""

# ─── Feedback Database ────────────────────────────────────────────────────────

def _load_feedback_db():
    """Load feedback database from disk."""
    if _FEEDBACK_DB_FILE.exists():
        try:
            with open(_FEEDBACK_DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {"feedback": [], "meta": {"created": datetime.now().isoformat()}}
    return {"feedback": [], "meta": {"created": datetime.now().isoformat()}}


def _save_feedback_db(db):
    """Save feedback database to disk."""
    db["meta"]["updated"] = datetime.now().isoformat()
    db["meta"]["total_entries"] = len(db.get("feedback", []))
    with open(_FEEDBACK_DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False, default=str)


def _generate_feedback_id(module, prediction, timestamp):
    """Generate unique feedback ID."""
    raw = f"{module}:{prediction}:{timestamp}"
    return "FB-" + hashlib.md5(raw.encode()).hexdigest()[:10].upper()


def submit_feedback(module, prediction, confidence, verdict, correction,
                    evidence, reviewer_name, reviewer_role):
    """Submit a new feedback entry."""
    db = _load_feedback_db()
    ts = datetime.now().isoformat()
    fb_id = _generate_feedback_id(module, prediction, ts)

    entry = {
        "id": fb_id,
        "module": module,
        "original_prediction": prediction,
        "original_confidence": confidence,
        "verdict": verdict,
        "correction": correction if correction else None,
        "evidence": evidence if evidence else None,
        "reviewer_name": reviewer_name,
        "reviewer_role": reviewer_role,
        "status": "pending" if reviewer_role == "User" else "verified",
        "submitted_at": ts,
        "reviewed_at": None,
        "reviewed_by": None,
        "training_eligible": False,
        "training_approved": False,
    }

    # If submitted by Expert or Administrator, auto-verify
    if reviewer_role in ("Expert", "Administrator"):
        entry["status"] = "verified"
        entry["reviewed_at"] = ts
        entry["reviewed_by"] = reviewer_name
        entry["training_eligible"] = True

    db["feedback"].append(entry)
    _save_feedback_db(db)
    _write_audit("FEEDBACK_SUBMITTED", fb_id, reviewer_name,
                 f"Module={module}, Verdict={verdict}, Role={reviewer_role}")
    return fb_id


def verify_feedback(fb_id, reviewer_name, approve):
    """Expert verifies a pending feedback entry."""
    db = _load_feedback_db()
    for entry in db["feedback"]:
        if entry["id"] == fb_id:
            entry["status"] = "verified" if approve else "rejected"
            entry["reviewed_at"] = datetime.now().isoformat()
            entry["reviewed_by"] = reviewer_name
            entry["training_eligible"] = approve
            _save_feedback_db(db)
            action = "FEEDBACK_VERIFIED" if approve else "FEEDBACK_REJECTED"
            _write_audit(action, fb_id, reviewer_name, f"Approved={approve}")
            return True
    return False


def approve_for_training(fb_id, admin_name):
    """Admin approves a verified feedback entry for training."""
    db = _load_feedback_db()
    for entry in db["feedback"]:
        if entry["id"] == fb_id and entry["status"] == "verified":
            entry["training_approved"] = True
            _save_feedback_db(db)
            _write_audit("TRAINING_APPROVED", fb_id, admin_name,
                         "Feedback approved for training pipeline")
            return True
    return False


def get_feedback_stats(db=None):
    """Get feedback statistics."""
    if db is None:
        db = _load_feedback_db()
    fb = db.get("feedback", [])
    total = len(fb)
    pending = sum(1 for f in fb if f["status"] == "pending")
    verified = sum(1 for f in fb if f["status"] == "verified")
    rejected = sum(1 for f in fb if f["status"] == "rejected")
    training_ready = sum(1 for f in fb if f.get("training_approved", False))
    verdicts = Counter(f["verdict"] for f in fb)
    modules = Counter(f["module"] for f in fb)
    return {
        "total": total,
        "pending": pending,
        "verified": verified,
        "rejected": rejected,
        "training_ready": training_ready,
        "verdicts": dict(verdicts),
        "modules": dict(modules),
    }


# ─── Audit Log ────────────────────────────────────────────────────────────────

def _write_audit(action, entity_id, user, details=""):
    """Write an entry to the audit log."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": action,
        "entity_id": entity_id,
        "user": user,
        "details": details,
    }
    try:
        with open(_AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")
    except IOError:
        pass


def _read_audit_log(limit=50):
    """Read the most recent audit log entries."""
    entries = []
    if _AUDIT_LOG_FILE.exists():
        try:
            with open(_AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            entries.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue
        except IOError:
            pass
    return entries[-limit:] if entries else []


# ─── Model Registry ──────────────────────────────────────────────────────────

def _load_model_registry():
    """Load the model version registry."""
    if _MODEL_REGISTRY_FILE.exists():
        try:
            with open(_MODEL_REGISTRY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    # Initialize with current deployed models
    registry = {
        "versions": [],
        "active_version": None,
        "created": datetime.now().isoformat(),
    }
    # Detect existing models in models/saved/
    saved_dir = _BASE / "models" / "saved"
    if saved_dir.exists():
        existing = [f.stem for f in saved_dir.glob("*.pkl")
                    if f.stem not in ("scaler", "label_encoder", "feature_names",
                                       "class_names")]
        if existing:
            v = {
                "version_id": "v1.0.0",
                "name": "Baseline Production Model",
                "models": existing,
                "created_at": datetime.now().isoformat(),
                "status": "active",
                "training_data": "Original ewaste_dataset_4000.csv",
                "feedback_count": 0,
                "evaluation": {
                    "note": "Original training metrics — see models/saved/model_comparison.csv"
                },
                "approved_by": "System",
                "description": "Initial baseline models deployed at project start.",
            }
            registry["versions"].append(v)
            registry["active_version"] = "v1.0.0"
    _save_model_registry(registry)
    return registry


def _save_model_registry(registry):
    """Save the model version registry."""
    registry["updated"] = datetime.now().isoformat()
    with open(_MODEL_REGISTRY_FILE, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2, ensure_ascii=False, default=str)


def get_next_version(registry):
    """Generate the next version string."""
    versions = registry.get("versions", [])
    if not versions:
        return "v1.0.0"
    last = versions[-1]["version_id"]
    parts = last.replace("v", "").split(".")
    try:
        major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])
        return f"v{major}.{minor}.{patch + 1}"
    except (ValueError, IndexError):
        return f"v1.0.{len(versions)}"


def register_model_version(name, description, feedback_used, evaluation,
                           admin_name, status="candidate"):
    """Register a new model version (candidate until approved)."""
    registry = _load_model_registry()
    ver_id = get_next_version(registry)
    v = {
        "version_id": ver_id,
        "name": name,
        "models": [],
        "created_at": datetime.now().isoformat(),
        "status": status,
        "training_data": "Approved feedback entries",
        "feedback_count": feedback_used,
        "evaluation": evaluation,
        "approved_by": None,
        "description": description,
    }
    registry["versions"].append(v)
    _save_model_registry(registry)
    _write_audit("MODEL_REGISTERED", ver_id, admin_name,
                 f"Status={status}, Feedback={feedback_used}")
    return ver_id


def approve_model_version(version_id, admin_name):
    """Approve a candidate model and set it as active."""
    registry = _load_model_registry()
    for v in registry["versions"]:
        if v["version_id"] == version_id and v["status"] == "candidate":
            # Deactivate current active
            for vv in registry["versions"]:
                if vv["status"] == "active":
                    vv["status"] = "archived"
            v["status"] = "active"
            v["approved_by"] = admin_name
            registry["active_version"] = version_id
            _save_model_registry(registry)
            _write_audit("MODEL_APPROVED", version_id, admin_name,
                         "Model version activated")
            return True
    return False


def reject_model_version(version_id, admin_name):
    """Reject a candidate model version."""
    registry = _load_model_registry()
    for v in registry["versions"]:
        if v["version_id"] == version_id and v["status"] == "candidate":
            v["status"] = "rejected"
            _save_model_registry(registry)
            _write_audit("MODEL_REJECTED", version_id, admin_name,
                         "Model version rejected")
            return True
    return False


def rollback_model(version_id, admin_name):
    """Rollback to a previous model version."""
    registry = _load_model_registry()
    target = None
    for v in registry["versions"]:
        if v["version_id"] == version_id and v["status"] in ("archived", "active"):
            target = v
            break
    if target is None:
        return False
    for v in registry["versions"]:
        if v["status"] == "active":
            v["status"] = "archived"
    target["status"] = "active"
    registry["active_version"] = version_id
    _save_model_registry(registry)
    _write_audit("MODEL_ROLLBACK", version_id, admin_name,
                 f"Rolled back to {version_id}")
    return True


# ─── Training Dataset Export ──────────────────────────────────────────────────

def export_training_dataset(output_format="csv"):
    """Export approved feedback as a training dataset."""
    db = _load_feedback_db()
    approved = [f for f in db["feedback"] if f.get("training_approved", False)]
    if not approved:
        return None, 0

    export_path = _FEEDBACK_DIR / f"training_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    if output_format == "csv":
        export_path = export_path.with_suffix(".csv")
        fieldnames = ["id", "module", "original_prediction", "original_confidence",
                      "verdict", "correction", "evidence", "reviewer_name",
                      "reviewer_role", "submitted_at"]
        with open(export_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for fb in approved:
                row = {k: fb.get(k, "") for k in fieldnames}
                writer.writerow(row)
    else:
        export_path = export_path.with_suffix(".json")
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(approved, f, indent=2, ensure_ascii=False, default=str)

    _write_audit("DATASET_EXPORTED", str(export_path.name), "System",
                 f"Format={output_format}, Records={len(approved)}")
    return str(export_path), len(approved)


# ─── Simulated Model Evaluation ──────────────────────────────────────────────

def evaluate_model_candidate(feedback_count):
    """
    Build evaluation report for a model candidate.
    NOTE: This does NOT fabricate metrics. It reports what data is available
    and what would be needed for a real evaluation.
    """
    return {
        "status": "EVALUATION_PENDING",
        "feedback_entries_available": feedback_count,
        "note": ("Real evaluation requires retraining on approved feedback "
                 "with proper train/test split. No metrics are fabricated."),
        "requirements": [
            "Minimum 50 verified feedback entries recommended",
            "Proper train/test split (80/20)",
            "Cross-validation with k=5 folds",
            "Comparison against current baseline model",
        ],
        "current_baseline": "models/saved/model_comparison.csv",
        "timestamp": datetime.now().isoformat(),
    }


# ─── Streamlit UI ─────────────────────────────────────────────────────────────

def render_self_learning():
    """Main render function for the Self-Learning AI module."""
    st.markdown(_CSS, unsafe_allow_html=True)

    # ── Header
    st.markdown("""
    <div class="sl-card">
        <div style="text-align:center">
            <div style="font-size:2.6rem;font-weight:900;
                 background:linear-gradient(135deg,#00ff88,#00ccff,#ff6b6b);
                 -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                 letter-spacing:3px">🧠 SELF-LEARNING AI</div>
            <div style="color:#888;font-size:.78rem;letter-spacing:2px;margin-top:6px">
                EXPERT VERIFICATION · MODEL VERSIONING · AUDIT TRAIL
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Load data
    db = _load_feedback_db()
    stats = get_feedback_stats(db)
    registry = _load_model_registry()

    # ── Stats Row
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(f'<div class="sl-card"><div class="sl-stat">'
                    f'<div class="num">{stats["total"]}</div>'
                    f'<div class="lbl">Total Feedback</div></div></div>',
                    unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="sl-card"><div class="sl-stat">'
                    f'<div class="num">{stats["pending"]}</div>'
                    f'<div class="lbl">Pending Review</div></div></div>',
                    unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="sl-card"><div class="sl-stat">'
                    f'<div class="num">{stats["verified"]}</div>'
                    f'<div class="lbl">Verified</div></div></div>',
                    unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="sl-card"><div class="sl-stat">'
                    f'<div class="num">{stats["training_ready"]}</div>'
                    f'<div class="lbl">Training Ready</div></div></div>',
                    unsafe_allow_html=True)
    with c5:
        ver = registry.get("active_version", "N/A")
        st.markdown(f'<div class="sl-card"><div class="sl-stat">'
                    f'<div class="num">{ver}</div>'
                    f'<div class="lbl">Active Model</div></div></div>',
                    unsafe_allow_html=True)

    st.markdown("---")

    # ── Tabs
    tabs = st.tabs([
        "📝 Submit Feedback",
        "🔍 Expert Review",
        "📊 Dashboard",
        "🔄 Model Versioning",
        "📋 Audit Log",
    ])

    # ── TAB 1: Submit Feedback
    with tabs[0]:
        _render_submit_feedback()

    # ── TAB 2: Expert Review
    with tabs[1]:
        _render_expert_review()

    # ── TAB 3: Dashboard
    with tabs[2]:
        _render_dashboard()

    # ── TAB 4: Model Versioning
    with tabs[3]:
        _render_model_versioning()

    # ── TAB 5: Audit Log
    with tabs[4]:
        _render_audit_log()


def _render_submit_feedback():
    """Render the feedback submission form."""
    st.markdown('<div class="sl-header">📝 SUBMIT AI PREDICTION FEEDBACK</div>',
                unsafe_allow_html=True)

    st.info("⚠️ User feedback is stored as **PENDING** until verified by an Expert or Administrator. "
            "Only verified and approved feedback enters the training pipeline.")

    with st.form("feedback_form", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            module = st.selectbox("AI Module", MODULES,
                                  help="Which module produced this prediction?")
            prediction = st.text_input("Original AI Prediction",
                                       placeholder="e.g., Smartphone, Battery, Copper")
            confidence = st.slider("AI Confidence Score", 0.0, 1.0, 0.5, 0.01,
                                   help="The confidence score shown by the AI")

        with col2:
            verdict = st.selectbox("Your Verdict", VERDICT_OPTIONS,
                                   help="Was the AI prediction correct?")
            correction = st.text_input("Correct Answer (if incorrect)",
                                       placeholder="e.g., Tablet, Capacitor, Aluminium")
            evidence = st.text_area("Evidence / Notes",
                                    placeholder="Why you believe this correction is right...",
                                    height=80)

        st.markdown("---")
        rc1, rc2 = st.columns(2)
        with rc1:
            reviewer_name = st.text_input("Your Name", placeholder="Enter your name")
        with rc2:
            reviewer_role = st.selectbox("Your Role", REVIEWER_ROLES)

        submitted = st.form_submit_button("📤 Submit Feedback", use_container_width=True)

        if submitted:
            if not prediction.strip():
                st.error("❌ Please enter the original AI prediction.")
            elif not reviewer_name.strip():
                st.error("❌ Please enter your name.")
            elif verdict != "Correct" and not correction.strip():
                st.error("❌ Please provide the correct answer for incorrect/partial verdicts.")
            else:
                fb_id = submit_feedback(
                    module, prediction.strip(), confidence, verdict,
                    correction.strip(), evidence.strip(),
                    reviewer_name.strip(), reviewer_role
                )
                if reviewer_role == "User":
                    st.success(f"✅ Feedback **{fb_id}** submitted! Status: **PENDING** — "
                               f"awaiting expert verification.")
                else:
                    st.success(f"✅ Feedback **{fb_id}** submitted and **VERIFIED** by "
                               f"{reviewer_role}.")


def _render_expert_review():
    """Render the expert review panel."""
    st.markdown('<div class="sl-header">🔍 EXPERT REVIEW DASHBOARD</div>',
                unsafe_allow_html=True)

    db = _load_feedback_db()
    pending = [f for f in db["feedback"] if f["status"] == "pending"]

    if not pending:
        st.info("✅ No pending feedback entries. All reviews are up to date.")
        # Show recently verified
        verified = [f for f in db["feedback"] if f["status"] == "verified"]
        if verified:
            st.markdown(f"**{len(verified)}** verified entries in database.")
        return

    st.warning(f"⚠️ **{len(pending)}** feedback entries pending expert review.")

    reviewer_name = st.text_input("Expert Reviewer Name", key="expert_name",
                                  placeholder="Enter your name for verification")

    for i, fb in enumerate(pending):
        with st.expander(f"📋 {fb['id']} — {fb['module']} — {fb['original_prediction']}", expanded=False):
            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown(f"**Module:** {fb['module']}")
                st.markdown(f"**Prediction:** {fb['original_prediction']}")
                st.markdown(f"**Confidence:** {fb['original_confidence']:.2f}")
            with c2:
                badge_cls = "sl-badge-incorrect" if fb["verdict"] == "Incorrect" else (
                    "sl-badge-correct" if fb["verdict"] == "Correct" else "sl-badge-partial")
                st.markdown(f"**Verdict:** <span class='sl-badge {badge_cls}'>"
                            f"{fb['verdict']}</span>", unsafe_allow_html=True)
                if fb.get("correction"):
                    st.markdown(f"**Correction:** {fb['correction']}")
                if fb.get("evidence"):
                    st.markdown(f"**Evidence:** {fb['evidence']}")
            with c3:
                st.markdown(f"**Submitted by:** {fb['reviewer_name']} ({fb['reviewer_role']})")
                st.markdown(f"**Date:** {fb['submitted_at'][:16]}")

            bc1, bc2 = st.columns(2)
            with bc1:
                if st.button(f"✅ Approve", key=f"approve_{fb['id']}"):
                    if reviewer_name.strip():
                        verify_feedback(fb["id"], reviewer_name.strip(), True)
                        st.success(f"Feedback {fb['id']} VERIFIED ✅")
                        st.rerun()
                    else:
                        st.error("Enter your name first.")
            with bc2:
                if st.button(f"❌ Reject", key=f"reject_{fb['id']}"):
                    if reviewer_name.strip():
                        verify_feedback(fb["id"], reviewer_name.strip(), False)
                        st.warning(f"Feedback {fb['id']} REJECTED ❌")
                        st.rerun()
                    else:
                        st.error("Enter your name first.")


def _render_dashboard():
    """Render the analytics dashboard."""
    st.markdown('<div class="sl-header">📊 SELF-LEARNING ANALYTICS DASHBOARD</div>',
                unsafe_allow_html=True)

    db = _load_feedback_db()
    stats = get_feedback_stats(db)
    fb_list = db.get("feedback", [])

    if not fb_list:
        st.info("📭 No feedback data yet. Submit feedback from the first tab.")
        return

    # Module breakdown
    st.subheader("Module Feedback Distribution")
    mod_data = stats.get("modules", {})
    if mod_data:
        cols = st.columns(len(mod_data))
        for idx, (mod, cnt) in enumerate(mod_data.items()):
            with cols[idx]:
                st.metric(mod, cnt)

    # Verdict breakdown
    st.subheader("Verdict Distribution")
    verd = stats.get("verdicts", {})
    if verd:
        vc = st.columns(len(verd))
        for idx, (v, cnt) in enumerate(verd.items()):
            with vc[idx]:
                st.metric(v, cnt)

    # Status breakdown
    st.subheader("Feedback Status")
    sc1, sc2, sc3, sc4 = st.columns(4)
    sc1.metric("Pending", stats["pending"])
    sc2.metric("Verified", stats["verified"])
    sc3.metric("Rejected", stats["rejected"])
    sc4.metric("Training Ready", stats["training_ready"])

    # Feedback table
    st.subheader("All Feedback Entries")
    import pandas as pd
    rows = []
    for fb in fb_list:
        rows.append({
            "ID": fb["id"],
            "Module": fb["module"],
            "Prediction": fb["original_prediction"],
            "Confidence": f"{fb['original_confidence']:.2f}",
            "Verdict": fb["verdict"],
            "Correction": fb.get("correction", "—"),
            "Status": fb["status"].upper(),
            "Reviewer": fb["reviewer_name"],
            "Role": fb["reviewer_role"],
            "Date": fb["submitted_at"][:16],
        })
    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

    # Export section
    st.markdown("---")
    st.subheader("📤 Export Training Dataset")

    approved_count = stats["training_ready"]
    if approved_count == 0:
        st.info("No training-approved feedback entries yet. "
                "Verify and approve feedback entries first.")
    else:
        st.success(f"**{approved_count}** entries approved for training.")
        ec1, ec2 = st.columns(2)
        with ec1:
            fmt = st.selectbox("Export Format", ["csv", "json"])
        with ec2:
            if st.button("📥 Export Dataset", use_container_width=True):
                path, count = export_training_dataset(fmt)
                if path:
                    st.success(f"✅ Exported {count} entries to: `{os.path.basename(path)}`")
                    # Provide download
                    try:
                        with open(path, "r", encoding="utf-8") as ef:
                            st.download_button(
                                "⬇️ Download",
                                ef.read(),
                                file_name=os.path.basename(path),
                                mime="text/csv" if fmt == "csv" else "application/json",
                            )
                    except IOError:
                        pass


def _render_model_versioning():
    """Render model versioning panel."""
    st.markdown('<div class="sl-header">🔄 MODEL VERSION MANAGEMENT</div>',
                unsafe_allow_html=True)

    registry = _load_model_registry()
    versions = registry.get("versions", [])
    active = registry.get("active_version", "N/A")

    st.markdown(f"**Active Version:** `{active}` &nbsp;|&nbsp; "
                f"**Total Versions:** `{len(versions)}`")

    if not versions:
        st.info("No model versions registered yet.")
        return

    # Display each version
    for v in reversed(versions):
        is_active = v["status"] == "active"
        card_class = "sl-version-card sl-version-active" if is_active else "sl-version-card"
        badge_cls = ("sl-badge-verified" if v["status"] == "active"
                     else "sl-badge-pending" if v["status"] == "candidate"
                     else "sl-badge-rejected" if v["status"] == "rejected"
                     else "sl-badge-partial")

        st.markdown(f"""
        <div class="{card_class}">
            <div style="display:flex;justify-content:space-between;align-items:center">
                <div>
                    <span style="font-size:1.1rem;font-weight:700;color:#00ccff">
                        {v['version_id']}</span>
                    <span class="sl-badge {badge_cls}">{v['status'].upper()}</span>
                </div>
                <span style="color:#666;font-size:.7rem">{v['created_at'][:16]}</span>
            </div>
            <div style="color:#ccc;font-size:.82rem;margin-top:6px">{v['name']}</div>
            <div style="color:#888;font-size:.72rem;margin-top:4px">{v.get('description','')}</div>
            <div style="color:#666;font-size:.68rem;margin-top:6px">
                Feedback used: {v.get('feedback_count',0)} |
                Training data: {v.get('training_data','N/A')} |
                Approved by: {v.get('approved_by','—')}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Actions for candidate versions
        if v["status"] == "candidate":
            ac1, ac2 = st.columns(2)
            admin_name = st.text_input("Admin Name", key=f"admin_{v['version_id']}",
                                       placeholder="Enter admin name")
            with ac1:
                if st.button(f"✅ Approve {v['version_id']}", key=f"appv_{v['version_id']}"):
                    if admin_name.strip():
                        approve_model_version(v["version_id"], admin_name.strip())
                        st.success(f"Model {v['version_id']} APPROVED and ACTIVE ✅")
                        st.rerun()
            with ac2:
                if st.button(f"❌ Reject {v['version_id']}", key=f"rejv_{v['version_id']}"):
                    if admin_name.strip():
                        reject_model_version(v["version_id"], admin_name.strip())
                        st.warning(f"Model {v['version_id']} REJECTED ❌")
                        st.rerun()

        # Rollback for archived versions
        elif v["status"] == "archived":
            if st.button(f"⏪ Rollback to {v['version_id']}", key=f"roll_{v['version_id']}"):
                rollback_model(v["version_id"], "Administrator")
                st.success(f"Rolled back to {v['version_id']} ✅")
                st.rerun()

    # ── Register new candidate
    st.markdown("---")
    st.subheader("🆕 Register New Model Version")

    db = _load_feedback_db()
    stats = get_feedback_stats(db)
    ready = stats["training_ready"]

    if ready == 0:
        st.warning("⚠️ No training-approved feedback available. "
                   "Approve verified feedback first before creating a new model version.")
    else:
        st.info(f"**{ready}** approved feedback entries available for training.")

        with st.form("register_model_form"):
            mv_name = st.text_input("Version Name", placeholder="e.g., Retrained with PCB feedback")
            mv_desc = st.text_area("Description", placeholder="Describe what changed...", height=80)
            mv_admin = st.text_input("Administrator Name", placeholder="Your name")

            if st.form_submit_button("🚀 Register Candidate Model", use_container_width=True):
                if not mv_name.strip() or not mv_admin.strip():
                    st.error("Please fill in all fields.")
                else:
                    evaluation = evaluate_model_candidate(ready)
                    ver_id = register_model_version(
                        mv_name.strip(), mv_desc.strip(), ready,
                        evaluation, mv_admin.strip()
                    )
                    st.success(f"✅ Candidate model **{ver_id}** registered! "
                               f"Awaiting admin approval.")
                    st.warning("⚠️ **IMPORTANT:** This is a candidate registration only. "
                               "Actual model retraining requires running the training pipeline. "
                               "No metrics are fabricated — evaluation is PENDING.")
                    st.rerun()


def _render_audit_log():
    """Render the audit log viewer."""
    st.markdown('<div class="sl-header">📋 AUDIT TRAIL</div>',
                unsafe_allow_html=True)

    entries = _read_audit_log(100)
    if not entries:
        st.info("📭 No audit log entries yet. Actions will be recorded automatically.")
        return

    st.markdown(f"**{len(entries)}** audit entries (most recent shown)")

    # Filter
    actions = sorted(set(e.get("action", "") for e in entries))
    sel_action = st.multiselect("Filter by Action", actions, default=actions)

    filtered = [e for e in entries if e.get("action", "") in sel_action]

    for entry in reversed(filtered):
        action = entry.get("action", "")
        icon = {"FEEDBACK_SUBMITTED": "📝", "FEEDBACK_VERIFIED": "✅",
                "FEEDBACK_REJECTED": "❌", "TRAINING_APPROVED": "🎯",
                "MODEL_REGISTERED": "📦", "MODEL_APPROVED": "🚀",
                "MODEL_REJECTED": "🚫", "MODEL_ROLLBACK": "⏪",
                "DATASET_EXPORTED": "📤"}.get(action, "📌")

        ts = entry.get("timestamp", "")[:19]
        user = entry.get("user", "Unknown")
        entity = entry.get("entity_id", "")
        details = entry.get("details", "")

        st.markdown(f'<div class="sl-audit">'
                    f'{icon} <b>{ts}</b> &nbsp; {action} &nbsp; '
                    f'<span style="color:#00ccff">{entity}</span> &nbsp; '
                    f'by <span style="color:#00ff88">{user}</span>'
                    f'{" — " + details if details else ""}'
                    f'</div>', unsafe_allow_html=True)

    # Export audit log
    st.markdown("---")
    if st.button("📥 Download Audit Log"):
        log_text = "\n".join(json.dumps(e, default=str) for e in entries)
        st.download_button(
            "⬇️ Download JSONL",
            log_text,
            file_name=f"audit_log_{datetime.now().strftime('%Y%m%d')}.jsonl",
            mime="application/jsonl",
        )
