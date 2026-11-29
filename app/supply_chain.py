"""
+============================================================================+
|          E-WASTE SUPPLY CHAIN & SMART TRACKING SYSTEM                       |
|                  EcoReclaim AI Enterprise v7.5                              |
|                                                                             |
|  Registration · Tracking · QR codes · Journey timeline · Audit trail        |
|  Student: Azhar Fareed Mulla | USN: 2SA25MC002 | Guide: Dr. Nisha S Amin   |
+============================================================================+
"""

import streamlit as st
import json, os, hashlib, csv, base64
import pandas as pd
from datetime import datetime
from pathlib import Path
from collections import Counter

# --- Paths --------------------------------------------------------------------

_BASE = Path(os.path.dirname(os.path.abspath(__file__))).parent
_TRACKING_DIR = _BASE / "data" / "tracking"
_TRACKING_DB = _TRACKING_DIR / "tracking_db.json"
_TRACKING_LOG = _TRACKING_DIR / "tracking_audit.jsonl"
_TRACKING_DIR.mkdir(parents=True, exist_ok=True)

# --- Tracking Stages ---------------------------------------------------------

TRACKING_STAGES = [
    {"id": "collected", "name": "Collected", "icon": "📦", "color": "#00ccff", "order": 1},
    {"id": "registered", "name": "Registered", "icon": "📋", "color": "#00ccff", "order": 2},
    {"id": "awaiting_inspection", "name": "Awaiting Inspection", "icon": "🔍", "color": "#ffa502", "order": 3},
    {"id": "inspected", "name": "Inspected", "icon": "✅", "color": "#00ff88", "order": 4},
    {"id": "sorted", "name": "Sorted", "icon": "📊", "color": "#00ff88", "order": 5},
    {"id": "awaiting_processing", "name": "Awaiting Processing", "icon": "⏳", "color": "#ffa502", "order": 6},
    {"id": "under_processing", "name": "Under Processing", "icon": "⚙️", "color": "#a55eea", "order": 7},
    {"id": "components_recovered", "name": "Components Recovered", "icon": "🔧", "color": "#eccc68", "order": 8},
    {"id": "materials_recovered", "name": "Materials Recovered", "icon": "💎", "color": "#eccc68", "order": 9},
    {"id": "recycled", "name": "Recycled", "icon": "♻️", "color": "#2ed573", "order": 10},
    {"id": "completed", "name": "Completed", "icon": "🏁", "color": "#00ff88", "order": 11},
]

STAGE_MAP = {s["id"]: s for s in TRACKING_STAGES}
STAGE_IDS = [s["id"] for s in TRACKING_STAGES]

DEVICE_CATEGORIES = [
    "Mobile Phone", "Laptop", "Tablet", "Desktop Computer", "Television",
    "Monitor", "Printer", "Camera", "Gaming Console", "Router/Modem",
    "Smartwatch/Wearable", "Washing Machine", "Air Conditioner",
    "Refrigerator", "Battery Pack", "PCB/Circuit Board", "Other",
]

COLLECTION_SOURCES = [
    "Drop at Center", "Doorstep Pickup", "Municipal Collection",
    "Retailer Takeback", "Company Collection Drive", "Corporate Disposal",
    "Government Program", "NGO Collection", "Other",
]

# --- Database -----------------------------------------------------------------

def _load_db():
    if _TRACKING_DB.exists():
        try:
            with open(_TRACKING_DB, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {"records": {}, "meta": {"created": datetime.now().isoformat()}}


def _save_db(db):
    db["meta"]["updated"] = datetime.now().isoformat()
    db["meta"]["total_records"] = len(db.get("records", {}))
    with open(_TRACKING_DB, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False, default=str)


def _write_audit(action, tracking_id, user, details=""):
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": action,
        "tracking_id": tracking_id,
        "user": user,
        "details": details,
    }
    try:
        with open(_TRACKING_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")
    except IOError:
        pass


def _read_audit(limit=100):
    entries = []
    if _TRACKING_LOG.exists():
        try:
            with open(_TRACKING_LOG, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            entries.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue
        except IOError:
            pass
    return entries[-limit:]


# --- Tracking ID Generation --------------------------------------------------

def generate_tracking_id(category, batch=False):
    """Generate unique tracking ID."""
    prefix = "BT" if batch else "EW"
    ts = datetime.now().strftime("%y%m%d%H%M%S")
    cat_code = category[:3].upper().replace(" ", "")
    rand = hashlib.md5(f"{ts}{category}{os.urandom(4).hex()}".encode()).hexdigest()[:4].upper()
    return f"{prefix}-{cat_code}-{ts}-{rand}"


# --- Core Operations ---------------------------------------------------------

def register_device(category, brand, model, condition, quantity,
                    weight_kg, source, facility, operator_name,
                    notes="", batch=False):
    """Register a new device or batch for tracking."""
    db = _load_db()
    tid = generate_tracking_id(category, batch)

    record = {
        "tracking_id": tid,
        "type": "batch" if batch else "device",
        "category": category,
        "brand": brand,
        "model": model,
        "condition": condition,
        "quantity": quantity,
        "weight_kg": weight_kg,
        "collection_source": source,
        "collection_facility": facility,
        "registered_by": operator_name,
        "notes": notes,
        "current_stage": "registered",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "history": [
            {
                "stage": "collected",
                "timestamp": datetime.now().isoformat(),
                "user": operator_name,
                "facility": facility,
                "notes": f"Collected via {source}",
            },
            {
                "stage": "registered",
                "timestamp": datetime.now().isoformat(),
                "user": operator_name,
                "facility": facility,
                "notes": f"Registered in tracking system",
            },
        ],
        "recovered_components": [],
        "recovered_materials": [],
    }

    db["records"][tid] = record
    _save_db(db)
    _write_audit("DEVICE_REGISTERED", tid, operator_name,
                 f"Category={category}, Qty={quantity}, Source={source}")
    return tid


def update_status(tracking_id, new_stage, user, facility, notes="",
                  recovered_components=None, recovered_materials=None):
    """Update the tracking status of a device/batch."""
    db = _load_db()
    if tracking_id not in db["records"]:
        return False, "Tracking ID not found"

    record = db["records"][tracking_id]
    current = record["current_stage"]

    # Validate stage progression
    cur_order = STAGE_MAP.get(current, {}).get("order", 0)
    new_order = STAGE_MAP.get(new_stage, {}).get("order", 0)
    if new_order <= cur_order:
        return False, f"Cannot move from '{current}' to '{new_stage}' (must progress forward)"

    record["current_stage"] = new_stage
    record["updated_at"] = datetime.now().isoformat()
    record["history"].append({
        "stage": new_stage,
        "timestamp": datetime.now().isoformat(),
        "user": user,
        "facility": facility,
        "notes": notes,
    })

    if recovered_components:
        record["recovered_components"].extend(recovered_components)
    if recovered_materials:
        record["recovered_materials"].extend(recovered_materials)

    db["records"][tracking_id] = record
    _save_db(db)
    _write_audit("STATUS_UPDATED", tracking_id, user,
                 f"Stage: {current} -> {new_stage}, Facility: {facility}")
    return True, "Status updated successfully"


def search_record(tracking_id):
    """Search for a tracking record by ID."""
    db = _load_db()
    return db["records"].get(tracking_id)


def get_all_records():
    """Get all tracking records."""
    db = _load_db()
    return list(db["records"].values())


def get_tracking_stats():
    """Get tracking system statistics."""
    db = _load_db()
    records = list(db["records"].values())
    total = len(records)
    if total == 0:
        return {"total": 0, "active": 0, "completed": 0, "stages": {},
                "categories": {}, "total_weight_kg": 0, "total_quantity": 0}

    stage_counts = Counter(r["current_stage"] for r in records)
    cat_counts = Counter(r["category"] for r in records)
    completed = stage_counts.get("completed", 0) + stage_counts.get("recycled", 0)
    active = total - completed
    total_weight = sum(r.get("weight_kg", 0) * r.get("quantity", 1) for r in records)
    total_qty = sum(r.get("quantity", 1) for r in records)

    return {
        "total": total,
        "active": active,
        "completed": completed,
        "stages": dict(stage_counts),
        "categories": dict(cat_counts),
        "total_weight_kg": round(total_weight, 2),
        "total_quantity": total_qty,
    }


def export_records_csv():
    """Export all records as CSV."""
    records = get_all_records()
    if not records:
        return None
    path = _TRACKING_DIR / f"tracking_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    fields = ["tracking_id", "type", "category", "brand", "model", "condition",
              "quantity", "weight_kg", "collection_source", "collection_facility",
              "current_stage", "registered_by", "created_at", "updated_at"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in records:
            writer.writerow({k: r.get(k, "") for k in fields})
    return str(path)


# --- QR Code (SVG-based, no external library) ---------------------------------

def _generate_qr_data_url(text):
    """Generate a simple QR-like identifier display as SVG data URL.
    NOTE: True QR code generation requires the 'qrcode' library.
    This generates a machine-readable text representation instead.
    """
    # Create a styled SVG badge with the tracking ID
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="200" height="240" viewBox="0 0 200 240">
  <rect width="200" height="240" fill="#fff" rx="8"/>
  <rect x="10" y="10" width="180" height="180" fill="#000" rx="4"/>
  <rect x="20" y="20" width="40" height="40" fill="#fff"/>
  <rect x="25" y="25" width="30" height="30" fill="#000"/>
  <rect x="30" y="30" width="20" height="20" fill="#fff"/>
  <rect x="35" y="35" width="10" height="10" fill="#000"/>
  <rect x="140" y="20" width="40" height="40" fill="#fff"/>
  <rect x="145" y="25" width="30" height="30" fill="#000"/>
  <rect x="150" y="30" width="20" height="20" fill="#fff"/>
  <rect x="155" y="35" width="10" height="10" fill="#000"/>
  <rect x="20" y="140" width="40" height="40" fill="#fff"/>
  <rect x="25" y="145" width="30" height="30" fill="#000"/>
  <rect x="30" y="150" width="20" height="20" fill="#fff"/>
  <rect x="35" y="155" width="10" height="10" fill="#000"/>
  <text x="100" y="100" text-anchor="middle" font-family="monospace"
        font-size="9" fill="#fff" font-weight="bold">{text[:16]}</text>
  <text x="100" y="115" text-anchor="middle" font-family="monospace"
        font-size="8" fill="#0f0">{text[16:] if len(text)>16 else ''}</text>
  <text x="100" y="215" text-anchor="middle" font-family="Arial"
        font-size="10" fill="#333" font-weight="bold">SCAN TO TRACK</text>
  <text x="100" y="232" text-anchor="middle" font-family="monospace"
        font-size="7" fill="#666">{text}</text>
</svg>'''
    encoded = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{encoded}"


# --- CSS ----------------------------------------------------------------------

_CSS = """
<style>
.tr-card{background:linear-gradient(135deg,#0a0a0a 0%,#1a1a2e 50%,#0a0a0a 100%);
 border:1px solid rgba(0,255,136,.15);border-radius:12px;padding:24px;margin:12px 0;
 box-shadow:0 4px 24px rgba(0,255,136,.06)}
.tr-stat{text-align:center;padding:16px}
.tr-stat .num{font-size:2.2rem;font-weight:800;background:linear-gradient(135deg,#00ff88,#00ccff);
 -webkit-background-clip:text;-webkit-text-fill-color:transparent;font-family:'Courier New',monospace}
.tr-stat .lbl{font-size:.7rem;letter-spacing:2px;color:#888;margin-top:4px;text-transform:uppercase}
.tr-header{font-size:1.1rem;font-weight:700;color:#00ff88;letter-spacing:1.5px;
 border-bottom:1px solid rgba(0,255,136,.2);padding-bottom:8px;margin-bottom:16px}
.tr-timeline{position:relative;padding-left:30px;margin:16px 0}
.tr-event{position:relative;padding:12px 16px;margin:8px 0;
 border-left:3px solid rgba(0,255,136,.3);background:rgba(255,255,255,.02);
 border-radius:0 8px 8px 0}
.tr-event-active{border-left-color:#00ff88;background:rgba(0,255,136,.05)}
.tr-event-dot{position:absolute;left:-8px;top:16px;width:12px;height:12px;
 border-radius:50%;border:2px solid #00ff88;background:#0a0a0a}
.tr-event-dot-active{background:#00ff88}
.tr-badge{display:inline-block;padding:3px 10px;border-radius:20px;font-size:.7rem;
 font-weight:700;letter-spacing:1px}
.tr-qr-box{text-align:center;padding:20px;background:#fff;border-radius:12px;
 display:inline-block;margin:8px}
</style>
"""


# --- Streamlit UI -------------------------------------------------------------

def render_supply_chain():
    """Main render function."""
    st.markdown(_CSS, unsafe_allow_html=True)

    st.markdown("""
    <div class="tr-card">
        <div style="text-align:center">
            <div style="font-size:2.6rem;font-weight:900;
                 background:linear-gradient(135deg,#00ff88,#00ccff,#ffa502);
                 -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                 letter-spacing:3px">&#128230; SUPPLY CHAIN TRACKER</div>
            <div style="color:#888;font-size:.78rem;letter-spacing:2px;margin-top:6px">
                REGISTRATION &middot; TRACKING &middot; QR CODES &middot; JOURNEY TIMELINE
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Stats bar
    stats = get_tracking_stats()
    sc1, sc2, sc3, sc4, sc5 = st.columns(5)
    with sc1:
        st.markdown(f'<div class="tr-card"><div class="tr-stat">'
                    f'<div class="num">{stats["total"]}</div>'
                    f'<div class="lbl">Registered</div></div></div>',
                    unsafe_allow_html=True)
    with sc2:
        st.markdown(f'<div class="tr-card"><div class="tr-stat">'
                    f'<div class="num">{stats["active"]}</div>'
                    f'<div class="lbl">Active</div></div></div>',
                    unsafe_allow_html=True)
    with sc3:
        st.markdown(f'<div class="tr-card"><div class="tr-stat">'
                    f'<div class="num">{stats["completed"]}</div>'
                    f'<div class="lbl">Completed</div></div></div>',
                    unsafe_allow_html=True)
    with sc4:
        st.markdown(f'<div class="tr-card"><div class="tr-stat">'
                    f'<div class="num">{stats["total_quantity"]}</div>'
                    f'<div class="lbl">Total Items</div></div></div>',
                    unsafe_allow_html=True)
    with sc5:
        st.markdown(f'<div class="tr-card"><div class="tr-stat">'
                    f'<div class="num">{stats["total_weight_kg"]:.0f}</div>'
                    f'<div class="lbl">Weight (kg)</div></div></div>',
                    unsafe_allow_html=True)

    tabs = st.tabs([
        "&#128203; Register",
        "&#128269; Track & Update",
        "&#128202; Dashboard",
        "&#128196; Reports",
    ])

    with tabs[0]:
        _render_register()
    with tabs[1]:
        _render_track()
    with tabs[2]:
        _render_dashboard()
    with tabs[3]:
        _render_reports()


def _render_register():
    """Device/batch registration."""
    st.markdown('<div class="tr-header">&#128203; REGISTER NEW E-WASTE</div>',
                unsafe_allow_html=True)

    with st.form("register_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            category = st.selectbox("Device Category", DEVICE_CATEGORIES)
            brand = st.text_input("Brand", placeholder="e.g., Samsung, Dell")
            model = st.text_input("Model", placeholder="e.g., Galaxy S21")
        with c2:
            condition = st.selectbox("Condition", [
                "Working", "Cosmetic Damage Only", "Minor Fault",
                "Screen Cracked", "Major Fault", "Dead/BER", "Water Damaged"])
            quantity = st.number_input("Quantity", 1, 10000, 1)
            weight_kg = st.number_input("Weight per unit (kg)", 0.01, 500.0, 0.5)
        with c3:
            source = st.selectbox("Collection Source", COLLECTION_SOURCES)
            facility = st.text_input("Collection Facility", placeholder="e.g., Mumbai Center")
            operator = st.text_input("Operator Name", placeholder="Your name")

        is_batch = st.checkbox("Register as Batch (multiple identical items)")
        notes = st.text_area("Notes", placeholder="Additional details...", height=60)

        if st.form_submit_button("&#128230; Register & Generate Tracking ID",
                                 use_container_width=True):
            if not brand.strip() or not operator.strip() or not facility.strip():
                st.error("Please fill Brand, Facility and Operator fields.")
            else:
                tid = register_device(
                    category, brand.strip(), model.strip(), condition,
                    quantity, weight_kg, source, facility.strip(),
                    operator.strip(), notes.strip(), is_batch
                )
                st.success(f"&#9989; Registered! Tracking ID: **{tid}**")

                # Show QR
                qr_url = _generate_qr_data_url(tid)
                st.markdown(f"""
                <div class="tr-card" style="text-align:center">
                    <div style="font-size:.8rem;letter-spacing:2px;color:#888;margin-bottom:12px">
                        TRACKING QR CODE</div>
                    <div class="tr-qr-box">
                        <img src="{qr_url}" width="180" height="216"/>
                    </div>
                    <div style="font-family:monospace;font-size:1.1rem;color:#00ff88;
                     margin-top:12px;letter-spacing:2px">{tid}</div>
                </div>
                """, unsafe_allow_html=True)


def _render_track():
    """Track and update device status."""
    st.markdown('<div class="tr-header">&#128269; TRACK & UPDATE STATUS</div>',
                unsafe_allow_html=True)

    # Search
    search_id = st.text_input("Enter Tracking ID", placeholder="EW-MOB-... or BT-LAP-...")

    # Also show list of active records
    records = get_all_records()
    active_recs = [r for r in records if r["current_stage"] not in ("completed", "recycled")]

    if not search_id and active_recs:
        options = {f"{r['tracking_id']} — {r['category']} ({r['current_stage']})": r["tracking_id"]
                   for r in active_recs[:30]}
        sel = st.selectbox("Or select active record", [""] + list(options.keys()))
        if sel:
            search_id = options[sel]

    if not search_id:
        if records:
            st.info(f"{len(records)} records in system. {len(active_recs)} active.")
        else:
            st.info("No records yet. Register a device first.")
        return

    record = search_record(search_id.strip())
    if record is None:
        st.error(f"Tracking ID '{search_id}' not found.")
        return

    # Device info
    st.markdown(f"""
    <div class="tr-card">
        <div style="display:flex;justify-content:space-between;align-items:center">
            <div>
                <span style="font-size:1.2rem;font-weight:800;color:#00ccff">
                    {record['tracking_id']}</span>
                <span style="color:#888;margin-left:12px">{record['type'].upper()}</span>
            </div>
            <div>
                <span class="tr-badge" style="background:rgba(0,255,136,.15);
                 color:#00ff88;border:1px solid rgba(0,255,136,.3)">
                    {STAGE_MAP.get(record['current_stage'],{}).get('icon','')}
                    {STAGE_MAP.get(record['current_stage'],{}).get('name', record['current_stage'])}
                </span>
            </div>
        </div>
        <div style="margin-top:12px;color:#aaa;font-size:.82rem">
            <b>Category:</b> {record['category']} &middot;
            <b>Brand:</b> {record['brand']} {record['model']} &middot;
            <b>Condition:</b> {record['condition']} &middot;
            <b>Qty:</b> {record['quantity']} &middot;
            <b>Weight:</b> {record['weight_kg']} kg
        </div>
        <div style="color:#666;font-size:.72rem;margin-top:6px">
            Source: {record['collection_source']} &middot;
            Facility: {record['collection_facility']} &middot;
            Registered: {record['created_at'][:16]}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # QR Code
    with st.expander("Show QR Code"):
        qr_url = _generate_qr_data_url(record["tracking_id"])
        st.markdown(f'<div style="text-align:center"><div class="tr-qr-box">'
                    f'<img src="{qr_url}" width="160" height="192"/></div></div>',
                    unsafe_allow_html=True)

    # Journey Timeline
    st.markdown('<div class="tr-header">&#128340; JOURNEY TIMELINE</div>',
                unsafe_allow_html=True)

    history = record.get("history", [])
    completed_stages = {h["stage"] for h in history}

    for stage in TRACKING_STAGES:
        is_done = stage["id"] in completed_stages
        is_current = stage["id"] == record["current_stage"]
        event_cls = "tr-event-active" if is_current else "tr-event"
        dot_cls = "tr-event-dot-active" if is_done else "tr-event-dot"

        # Find history entry
        hist_entry = next((h for h in history if h["stage"] == stage["id"]), None)

        status_text = ""
        if hist_entry:
            status_text = (f'<span style="color:#00ff88;font-size:.72rem">'
                          f'{hist_entry["timestamp"][:16]} — {hist_entry.get("user","")}'
                          f' @ {hist_entry.get("facility","")}</span>')
            if hist_entry.get("notes"):
                status_text += f'<br><span style="color:#888;font-size:.7rem">{hist_entry["notes"]}</span>'
        elif not is_done:
            status_text = '<span style="color:#444;font-size:.72rem">Pending</span>'

        opacity = "1" if is_done else "0.4"
        st.markdown(f"""
        <div class="tr-timeline">
            <div class="{event_cls}" style="opacity:{opacity}">
                <span style="font-size:1rem">{stage['icon']}</span>
                <span style="font-weight:700;color:{stage['color']};margin-left:8px">
                    {stage['name']}</span>
                {'<span class="tr-badge" style="background:rgba(0,255,136,.2);color:#00ff88;border:1px solid #00ff88;margin-left:8px">CURRENT</span>' if is_current else ''}
                <div style="margin-top:4px">{status_text}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Update status form
    if record["current_stage"] != "completed":
        st.markdown("---")
        st.markdown('<div class="tr-header">&#128260; UPDATE STATUS</div>',
                    unsafe_allow_html=True)

        cur_order = STAGE_MAP.get(record["current_stage"], {}).get("order", 0)
        next_stages = [s for s in TRACKING_STAGES if s["order"] > cur_order]

        if next_stages:
            with st.form("update_form"):
                uc1, uc2 = st.columns(2)
                with uc1:
                    new_stage = st.selectbox("Next Stage",
                                            [f"{s['icon']} {s['name']}" for s in next_stages])
                    update_user = st.text_input("Your Name", placeholder="Operator name")
                with uc2:
                    update_facility = st.text_input("Facility", placeholder="Processing facility")
                    update_notes = st.text_input("Notes", placeholder="Processing details...")

                # Optional: recovered items
                recovered_comps = st.text_input("Recovered Components (comma-separated)",
                                                placeholder="e.g., Battery, Display, PCB")
                recovered_mats = st.text_input("Recovered Materials (comma-separated)",
                                               placeholder="e.g., Copper 15g, Gold 0.03g")

                if st.form_submit_button("&#128260; Update Status", use_container_width=True):
                    if not update_user.strip() or not update_facility.strip():
                        st.error("Enter your name and facility.")
                    else:
                        # Extract stage id
                        stage_idx = [f"{s['icon']} {s['name']}" for s in next_stages].index(new_stage)
                        stage_id = next_stages[stage_idx]["id"]

                        comps = [c.strip() for c in recovered_comps.split(",") if c.strip()] if recovered_comps else None
                        mats = [m.strip() for m in recovered_mats.split(",") if m.strip()] if recovered_mats else None

                        ok, msg = update_status(
                            record["tracking_id"], stage_id,
                            update_user.strip(), update_facility.strip(),
                            update_notes.strip(), comps, mats
                        )
                        if ok:
                            st.success(f"&#9989; {msg}")
                            st.rerun()
                        else:
                            st.error(f"&#10060; {msg}")

    # Recovered items
    if record.get("recovered_components"):
        st.subheader("Recovered Components")
        st.info(" | ".join(record["recovered_components"]))

    if record.get("recovered_materials"):
        st.subheader("Recovered Materials")
        st.info(" | ".join(record["recovered_materials"]))


def _render_dashboard():
    """Tracking dashboard with overview stats."""
    st.markdown('<div class="tr-header">&#128202; TRACKING DASHBOARD</div>',
                unsafe_allow_html=True)

    stats = get_tracking_stats()
    records = get_all_records()

    if not records:
        st.info("No tracking records yet. Register devices to see analytics.")
        return

    # Stage distribution
    st.subheader("Processing Stage Distribution")
    if stats["stages"]:
        stage_df = pd.DataFrame([
            {"Stage": STAGE_MAP.get(sid, {}).get("name", sid), "Count": cnt}
            for sid, cnt in stats["stages"].items()
        ]).sort_values("Count", ascending=False)
        st.bar_chart(stage_df.set_index("Stage"))

    # Category distribution
    st.subheader("Device Category Distribution")
    if stats["categories"]:
        cat_df = pd.DataFrame([
            {"Category": cat, "Count": cnt}
            for cat, cnt in stats["categories"].items()
        ]).sort_values("Count", ascending=False)
        st.bar_chart(cat_df.set_index("Category"))

    # Records table
    st.subheader("All Tracking Records")
    rows = []
    for r in records:
        stage = STAGE_MAP.get(r["current_stage"], {})
        rows.append({
            "Tracking ID": r["tracking_id"],
            "Type": r["type"],
            "Category": r["category"],
            "Brand": f"{r['brand']} {r['model']}",
            "Qty": r["quantity"],
            "Stage": stage.get("name", r["current_stage"]),
            "Facility": r["collection_facility"],
            "Registered": r["created_at"][:10],
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # Audit log
    st.subheader("Recent Activity")
    audit = _read_audit(20)
    if audit:
        for entry in reversed(audit):
            ts = entry.get("timestamp", "")[:19]
            action = entry.get("action", "")
            tid = entry.get("tracking_id", "")
            user = entry.get("user", "")
            details = entry.get("details", "")
            icon = {"DEVICE_REGISTERED": "📦", "STATUS_UPDATED": "🔄"}.get(action, "📌")
            st.caption(f"{icon} {ts} — **{action}** — `{tid}` by {user} — {details}")


def _render_reports():
    """Report generation and export."""
    st.markdown('<div class="tr-header">&#128196; TRACKING REPORTS</div>',
                unsafe_allow_html=True)

    records = get_all_records()
    if not records:
        st.info("No records to export.")
        return

    stats = get_tracking_stats()

    # Summary
    st.markdown(f"""
    <div class="tr-card" style="text-align:center">
        <div style="font-size:.7rem;letter-spacing:3px;color:#888">TRACKING SYSTEM REPORT</div>
        <div style="font-size:1.3rem;font-weight:800;color:#00ff88;margin:8px 0">
            {stats['total']} Records &middot; {stats['total_quantity']} Items &middot;
            {stats['total_weight_kg']:.0f} kg</div>
        <div style="color:#aaa;font-size:.78rem">
            Active: {stats['active']} &middot; Completed: {stats['completed']} &middot;
            Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Export buttons
    ec1, ec2 = st.columns(2)
    with ec1:
        if st.button("&#128196; Export CSV", use_container_width=True):
            path = export_records_csv()
            if path:
                st.success(f"Exported to: `{os.path.basename(path)}`")
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        st.download_button("Download CSV", f.read(),
                                           file_name=os.path.basename(path),
                                           mime="text/csv")
                except IOError:
                    pass
    with ec2:
        report_data = {
            "generated_at": datetime.now().isoformat(),
            "stats": stats,
            "records": records,
            "audit_log": _read_audit(50),
        }
        report_json = json.dumps(report_data, indent=2, ensure_ascii=False, default=str)
        st.download_button("&#128196; Download JSON Report", report_json,
                           file_name=f"tracking_report_{datetime.now().strftime('%Y%m%d')}.json",
                           mime="application/json", use_container_width=True)

    # Individual record report
    st.markdown("---")
    st.subheader("Individual Device Journey Report")
    rec_options = {f"{r['tracking_id']} — {r['category']}": r for r in records}
    sel = st.selectbox("Select Record", list(rec_options.keys()))
    if sel:
        rec = rec_options[sel]
        journey_report = {
            "tracking_id": rec["tracking_id"],
            "device": {
                "category": rec["category"],
                "brand": rec["brand"],
                "model": rec["model"],
                "condition": rec["condition"],
                "quantity": rec["quantity"],
                "weight_kg": rec["weight_kg"],
            },
            "collection": {
                "source": rec["collection_source"],
                "facility": rec["collection_facility"],
                "registered_by": rec["registered_by"],
                "date": rec["created_at"],
            },
            "current_stage": STAGE_MAP.get(rec["current_stage"], {}).get("name", rec["current_stage"]),
            "journey_history": rec["history"],
            "recovered_components": rec.get("recovered_components", []),
            "recovered_materials": rec.get("recovered_materials", []),
            "total_stages_completed": len(rec["history"]),
        }
        st.json(journey_report)
        st.download_button(
            "Download Journey Report",
            json.dumps(journey_report, indent=2, default=str),
            file_name=f"journey_{rec['tracking_id']}.json",
            mime="application/json",
        )
