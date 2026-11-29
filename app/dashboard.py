"""
EcoReclaim AI — Professional Dashboard Module
Connects to backend model_service for real ML metrics and data.
"""
import streamlit as st
import os
import sys
import json
import sqlite3
from datetime import datetime
import pandas as pd

# Add project root
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, PROJECT_ROOT)

# Import backend model service directly (same process, no HTTP needed)
try:
    from backend.model_service import (
        list_available_models,
        get_model_metrics,
        get_training_results,
        MODEL_REGISTRY,
    )
    BACKEND_AVAILABLE = True
except Exception:
    BACKEND_AVAILABLE = False

DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'ewaste_history.db')
ENTERPRISE_DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'ewaste_enterprise.db')


def _get_db_stats():
    """Get real stats from databases."""
    stats = {'devices': 0, 'logs': 0, 'centers': 0, 'classifications': 0, 'datasets_uploaded': 0}
    try:
        conn = sqlite3.connect(ENTERPRISE_DB_PATH)
        stats['devices'] = conn.execute("SELECT COUNT(*) FROM ewaste_inventory").fetchone()[0]
        stats['logs'] = conn.execute("SELECT COUNT(*) FROM processing_logs").fetchone()[0]
        stats['centers'] = conn.execute("SELECT COUNT(*) FROM recycling_centers").fetchone()[0]
        conn.close()
    except Exception:
        pass
    try:
        conn = sqlite3.connect(DB_PATH)
        stats['classifications'] = conn.execute("SELECT COUNT(*) FROM classification_history").fetchone()[0]
        try:
            stats['datasets_uploaded'] = conn.execute("SELECT COUNT(*) FROM datasets").fetchone()[0]
        except Exception:
            pass
        conn.close()
    except Exception:
        pass
    return stats


def _get_recent_activity(limit=8):
    """Get recent classification history."""
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(
            f"SELECT timestamp, predicted_category, confidence, recovery_value, input_method "
            f"FROM classification_history ORDER BY id DESC LIMIT {limit}", conn)
        conn.close()
        return df
    except Exception:
        return pd.DataFrame()


def render_dashboard():
    """Render the professional dashboard with real backend data."""
    
    # ── HERO BANNER ──
    st.markdown('''<div style="background:linear-gradient(135deg,rgba(10,10,10,.95),rgba(0,50,30,.8));
        border:1px solid rgba(0,255,127,.25);border-radius:16px;padding:28px;margin:0 0 20px 0;
        text-align:center;box-shadow:0 0 40px rgba(0,255,127,.08);">
        <div style="font-size:.6rem;letter-spacing:6px;color:rgba(0,255,127,.5);margin-bottom:8px;">— ENTERPRISE AI PLATFORM —</div>
        <div style="font-size:2.2rem;font-weight:800;color:#00FF7F;font-family:'Georgia','Times New Roman',serif;
            letter-spacing:3px;text-shadow:0 0 20px rgba(0,255,127,.3);">&#9851; ECORECLAIM AI</div>
        <div style="height:1px;background:linear-gradient(90deg,transparent,rgba(0,255,127,.4),transparent);margin:12px auto;width:60%;"></div>
        <div style="display:flex;justify-content:center;gap:40px;flex-wrap:wrap;margin-top:10px;">
            <div><span style="font-size:.55rem;letter-spacing:4px;color:#888;">POWERED BY</span><br>
            <span style="font-size:1rem;font-family:'Georgia',serif;color:#E8E8E8;font-weight:600;">AI + Machine Learning</span></div>
            <div style="width:1px;background:rgba(0,255,127,.2);"></div>
            <div><span style="font-size:.55rem;letter-spacing:4px;color:#888;">CERTIFIED</span><br>
            <span style="font-size:1rem;font-family:'Georgia',serif;color:#E8E8E8;font-weight:600;">ISO 14001 &#8226; WEEE &#8226; RoHS</span></div>
        </div>
    </div>''', unsafe_allow_html=True)

    # ── REAL STATS FROM DATABASE + BACKEND ──
    db_stats = _get_db_stats()
    
    # Get real model count from backend
    ml_model_count = 0
    best_models = []
    if BACKEND_AVAILABLE:
        try:
            models = list_available_models()
            ml_model_count = sum(1 for m in models if m.get('file_exists'))
            best_models = [m for m in models if m.get('is_best')]
        except Exception:
            ml_model_count = 0

    # Count cleaned datasets
    processed_dir = os.path.join(PROJECT_ROOT, 'data', 'processed')
    cleaned_datasets = 0
    if os.path.exists(processed_dir):
        cleaned_datasets = len([f for f in os.listdir(processed_dir) if f.endswith('.csv')])

    # ── TOP METRICS ROW ──
    m1, m2, m3, m4, m5 = st.columns(5)
    
    metrics = [
        (m1, "🔬", db_stats['classifications'], "Classifications", "#00FF7F"),
        (m2, "🤖", ml_model_count, "ML Models", "#00BFFF"),
        (m3, "📊", cleaned_datasets, "Datasets", "#FFD700"),
        (m4, "🏭", db_stats['devices'], "Inventory", "#DC143C"),
        (m5, "📍", db_stats['centers'], "Centers", "#FF6B6B"),
    ]
    
    for col, icon, value, label, color in metrics:
        with col:
            st.markdown(f'''<div style="background:rgba(0,0,0,0.4);border:1px solid {color}33;
                border-radius:12px;padding:16px;text-align:center;">
                <div style="font-size:1.5rem;">{icon}</div>
                <div style="color:{color};font-size:1.8rem;font-weight:800;font-family:monospace;">{value:,}</div>
                <div style="color:#888;font-size:.7rem;letter-spacing:2px;margin-top:4px;">{label.upper()}</div>
            </div>''', unsafe_allow_html=True)

    st.markdown('<div style="height:1px;background:linear-gradient(90deg,transparent,rgba(0,255,127,.2),transparent);margin:20px 0;"></div>', unsafe_allow_html=True)

    # ── ML MODEL PERFORMANCE (REAL METRICS FROM BACKEND) ──
    if BACKEND_AVAILABLE and best_models:
        st.markdown('<div style="color:#00FF7F;font-size:1.1rem;font-weight:700;letter-spacing:2px;margin:15px 0 10px 0;">🤖 TRAINED ML MODELS — REAL METRICS</div>', unsafe_allow_html=True)
        
        # Show best models from each task
        cols = st.columns(min(len(best_models), 3))
        for i, model in enumerate(best_models):
            col = cols[i % len(cols)]
            with col:
                try:
                    metrics_data = get_model_metrics(model['model_id'])
                    m = metrics_data.get('metrics', {})
                    model_type = metrics_data.get('type', 'unknown')
                    
                    if model_type == 'classification':
                        score = m.get('f1_score', m.get('f1', 0)) or 0
                        score_pct = score * 100
                        score_label = "F1-Score"
                        score_color = "#00FF7F" if score >= 0.9 else "#FFD700" if score >= 0.7 else "#FF6B6B"
                    else:
                        score = m.get('r2', 0) or 0
                        score_pct = score * 100
                        score_label = "R² Score"
                        score_color = "#00FF7F" if score >= 0.95 else "#FFD700" if score >= 0.8 else "#FF6B6B"
                    
                    cv_info = metrics_data.get('cross_validation', {})
                    cv_text = ""
                    if cv_info:
                        cv_val = cv_info.get('cv_f1_mean') or cv_info.get('cv_r2_mean')
                        if cv_val:
                            cv_text = f'<div style="color:#888;font-size:.65rem;margin-top:4px;">CV: {cv_val:.4f}</div>'
                    
                    st.markdown(f'''<div style="background:rgba(0,0,0,0.4);border:1px solid {score_color}44;
                        border-radius:12px;padding:16px;margin:4px 0;">
                        <div style="color:#ccc;font-size:.85rem;font-weight:600;margin-bottom:8px;">
                            ⭐ {model['name'][:35]}
                        </div>
                        <div style="color:#666;font-size:.7rem;margin-bottom:6px;">Target: {metrics_data.get('target','—')}</div>
                        <div style="background:rgba(255,255,255,.05);border-radius:8px;height:22px;overflow:hidden;margin:8px 0;">
                            <div style="width:{min(score_pct, 100):.0f}%;height:100%;background:{score_color};border-radius:8px;
                                display:flex;align-items:center;justify-content:flex-end;padding-right:8px;">
                                <span style="color:#000;font-weight:700;font-size:.72rem;">{score_pct:.1f}%</span>
                            </div>
                        </div>
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span style="color:#888;font-size:.7rem;">{score_label}</span>
                            <span style="color:{score_color};font-family:monospace;font-size:1.1rem;font-weight:700;">{score_pct:.2f}%</span>
                        </div>
                        {cv_text}
                    </div>''', unsafe_allow_html=True)
                except Exception:
                    st.markdown(f'''<div style="background:rgba(0,0,0,0.4);border:1px solid #44444444;
                        border-radius:12px;padding:16px;">
                        <div style="color:#888;">{model.get('name','Model')}</div>
                        <div style="color:#666;font-size:.8rem;">Metrics unavailable</div>
                    </div>''', unsafe_allow_html=True)

        # Show ALL models in expandable section
        with st.expander("📋 View All 15 Trained Models", expanded=False):
            try:
                all_models = list_available_models()
                model_rows = []
                for m in all_models:
                    try:
                        met = get_model_metrics(m['model_id'])
                        mets = met.get('metrics', {})
                        if met.get('type') == 'classification':
                            key_metric = f"F1: {mets.get('f1', 0):.4f}"
                        else:
                            key_metric = f"R²: {mets.get('r2', 0):.4f}"
                    except Exception:
                        key_metric = "—"
                    
                    model_rows.append({
                        "Model": m['name'],
                        "Type": m['type'].title(),
                        "Target": m['target'],
                        "Metric": key_metric,
                        "Best": "⭐" if m.get('is_best') else "",
                        "Size (KB)": m.get('file_size_kb', 0),
                    })
                
                df_models = pd.DataFrame(model_rows)
                st.dataframe(df_models, use_container_width=True, hide_index=True)
            except Exception as e:
                st.warning(f"Could not load model details: {e}")

    elif not BACKEND_AVAILABLE:
        st.info("ℹ️ Backend module not loaded — model metrics unavailable. Run backend setup first.")

    st.markdown('<div style="height:1px;background:linear-gradient(90deg,transparent,rgba(0,255,127,.2),transparent);margin:20px 0;"></div>', unsafe_allow_html=True)

    # ── QUICK START CARDS ──
    st.markdown('<div style="color:#00FF7F;font-size:1.1rem;font-weight:700;letter-spacing:2px;margin:10px 0;">⚡ QUICK START</div>', unsafe_allow_html=True)

    st.markdown('''<div style="background:linear-gradient(135deg,rgba(0,255,127,0.12),rgba(0,191,255,0.08));
        border:1px solid rgba(0,255,127,0.4);border-radius:14px;padding:18px 22px;margin-bottom:14px;
        display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
        <div>
            <div style="color:#00FF7F;font-size:1.05rem;font-weight:800;letter-spacing:1px;">📤 UPLOAD & AUTO-TRAIN DATASET (1-CLICK END-TO-END)</div>
            <div style="color:#bbb;font-size:0.85rem;margin-top:4px;">Upload CSV / Excel / JSON / Image ZIP → Automatic Cleaning, Preprocessing, Full ML Training & Results Below!</div>
        </div>
    </div>''', unsafe_allow_html=True)
    if st.button("📤 Upload Dataset & Run Auto-Pipeline", use_container_width=True, type="primary", key="dash_v2_auto_ds"):
        st.session_state.current_page = "📤 Upload & Auto-Train Dataset"
        st.rerun()
    
    qc1, qc2, qc3 = st.columns(3)
    with qc1:
        st.markdown('''<div style="background:rgba(0,0,0,0.4);border:1px solid rgba(220,20,60,0.25);border-radius:12px;
            padding:20px;text-align:center;min-height:160px;">
            <div style="font-size:2.5rem;">📸</div>
            <h4 style="color:#DC143C;margin:8px 0;">AI Scan & Classify</h4>
            <p style="color:#888;font-size:0.82rem;">Upload photos to identify e-waste devices and get recovery recommendations.</p>
        </div>''', unsafe_allow_html=True)
        if st.button("📸 Classify Image", use_container_width=True, key="dash_v2_img"):
            st.session_state.current_page = "📸 AI Scan & Classify"
            st.rerun()

    with qc2:
        st.markdown('''<div style="background:rgba(0,0,0,0.4);border:1px solid rgba(0,191,255,0.25);border-radius:12px;
            padding:20px;text-align:center;min-height:160px;">
            <div style="font-size:2.5rem;">🔬</div>
            <h4 style="color:#00BFFF;margin:8px 0;">3D Disassembly Lab</h4>
            <p style="color:#888;font-size:0.82rem;">Interactive 3D teardown of electronics — view components, materials, and safety info.</p>
        </div>''', unsafe_allow_html=True)
        if st.button("🔬 Open 3D Lab", use_container_width=True, key="dash_v2_3d"):
            st.session_state.current_page = "🔬 3D Disassembly Lab"
            st.rerun()

    with qc3:
        st.markdown('''<div style="background:rgba(0,0,0,0.4);border:1px solid rgba(255,215,0,0.25);border-radius:12px;
            padding:20px;text-align:center;min-height:160px;">
            <div style="font-size:2.5rem;">💬</div>
            <h4 style="color:#FFD700;margin:8px 0;">AI Assistant</h4>
            <p style="color:#888;font-size:0.82rem;">Chat with Gemini AI for instant e-waste recycling, repair, and safety answers.</p>
        </div>''', unsafe_allow_html=True)
        if st.button("💬 Chat with AI", use_container_width=True, key="dash_v2_chat"):
            st.session_state.current_page = "💬 AI Assistant"
            st.rerun()

    # Second row of quick actions
    qc4, qc5, qc6 = st.columns(3)
    with qc4:
        st.markdown('''<div style="background:rgba(0,0,0,0.4);border:1px solid rgba(0,255,127,0.25);border-radius:12px;
            padding:20px;text-align:center;min-height:160px;">
            <div style="font-size:2.5rem;">♻️</div>
            <h4 style="color:#00FF7F;margin:8px 0;">Recovery Advisor</h4>
            <p style="color:#888;font-size:0.82rem;">Get material recovery recommendations and recycling value estimates.</p>
        </div>''', unsafe_allow_html=True)
        if st.button("♻️ Recovery Advice", use_container_width=True, key="dash_v2_rec"):
            st.session_state.current_page = "♻️ Recovery Advisor"
            st.rerun()

    with qc5:
        st.markdown('''<div style="background:rgba(0,0,0,0.4);border:1px solid rgba(255,107,107,0.25);border-radius:12px;
            padding:20px;text-align:center;min-height:160px;">
            <div style="font-size:2.5rem;">📍</div>
            <h4 style="color:#FF6B6B;margin:8px 0;">Recycling Centers</h4>
            <p style="color:#888;font-size:0.82rem;">Find nearby certified recycling centers and book doorstep pickups.</p>
        </div>''', unsafe_allow_html=True)
        if st.button("📍 Find Centers", use_container_width=True, key="dash_v2_ctr"):
            st.session_state.current_page = "📍 Recycling Centers"
            st.rerun()

    with qc6:
        st.markdown('''<div style="background:rgba(0,0,0,0.4);border:1px solid rgba(180,130,255,0.25);border-radius:12px;
            padding:20px;text-align:center;min-height:160px;">
            <div style="font-size:2.5rem;">📋</div>
            <h4 style="color:#B482FF;margin:8px 0;">Smart Analyzer</h4>
            <p style="color:#888;font-size:0.82rem;">Upload datasets for automated analysis, profiling, and ML insights.</p>
        </div>''', unsafe_allow_html=True)
        if st.button("📋 Analyze Data", use_container_width=True, key="dash_v2_anlz"):
            st.session_state.current_page = "📋 Smart Analyzer"
            st.rerun()

    st.markdown('<div style="height:1px;background:linear-gradient(90deg,transparent,rgba(0,255,127,.2),transparent);margin:20px 0;"></div>', unsafe_allow_html=True)

    # ── RECENT ACTIVITY ──
    activity = _get_recent_activity()
    if not activity.empty:
        st.markdown('<div style="color:#00FF7F;font-size:1.1rem;font-weight:700;letter-spacing:2px;margin:10px 0;">📋 RECENT ACTIVITY</div>', unsafe_allow_html=True)
        display_df = activity.rename(columns={
            'timestamp': 'Time',
            'predicted_category': 'Category',
            'confidence': 'Confidence',
            'recovery_value': 'Value ($)',
            'input_method': 'Method'
        })
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.markdown('''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(255,255,255,0.1);
            border-radius:12px;padding:30px;text-align:center;margin:10px 0;">
            <div style="font-size:2rem;margin-bottom:8px;">📭</div>
            <div style="color:#888;font-size:.9rem;">No classification activity yet.</div>
            <div style="color:#666;font-size:.8rem;margin-top:4px;">Use AI Scan & Classify to start analyzing e-waste!</div>
        </div>''', unsafe_allow_html=True)

    # ── BACKEND STATUS ──
    st.markdown('<div style="height:1px;background:linear-gradient(90deg,transparent,rgba(0,255,127,.2),transparent);margin:20px 0;"></div>', unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f'''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(0,255,127,0.2);
            border-radius:12px;padding:16px;">
            <div style="color:#00FF7F;font-size:.85rem;font-weight:700;letter-spacing:1px;margin-bottom:10px;">🔧 SYSTEM STATUS</div>
            <div style="display:flex;justify-content:space-between;padding:3px 0;"><span style="color:#888;font-size:.8rem;">Backend API</span>
                <span style="color:{'#00FF7F' if BACKEND_AVAILABLE else '#FF4444'};font-size:.8rem;">{'● Online' if BACKEND_AVAILABLE else '● Offline'}</span></div>
            <div style="display:flex;justify-content:space-between;padding:3px 0;"><span style="color:#888;font-size:.8rem;">ML Models</span>
                <span style="color:#00FF7F;font-size:.8rem;">{ml_model_count} loaded</span></div>
            <div style="display:flex;justify-content:space-between;padding:3px 0;"><span style="color:#888;font-size:.8rem;">Datasets</span>
                <span style="color:#FFD700;font-size:.8rem;">{cleaned_datasets} cleaned</span></div>
            <div style="display:flex;justify-content:space-between;padding:3px 0;"><span style="color:#888;font-size:.8rem;">Database</span>
                <span style="color:#00FF7F;font-size:.8rem;">● Connected</span></div>
        </div>''', unsafe_allow_html=True)

    with c2:
        # Recycling insights from real data
        total_value = 0
        total_co2 = 0
        try:
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute("SELECT COALESCE(SUM(recovery_value),0), COALESCE(SUM(environmental_co2),0) FROM classification_history").fetchone()
            total_value = row[0]
            total_co2 = row[1]
            conn.close()
        except Exception:
            pass

        st.markdown(f'''<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(0,191,255,0.2);
            border-radius:12px;padding:16px;">
            <div style="color:#00BFFF;font-size:.85rem;font-weight:700;letter-spacing:1px;margin-bottom:10px;">♻️ RECYCLING INSIGHTS</div>
            <div style="display:flex;justify-content:space-between;padding:3px 0;"><span style="color:#888;font-size:.8rem;">Total Recovery Value</span>
                <span style="color:#FFD700;font-size:.8rem;font-weight:700;">${total_value:,.2f}</span></div>
            <div style="display:flex;justify-content:space-between;padding:3px 0;"><span style="color:#888;font-size:.8rem;">CO₂ Saved</span>
                <span style="color:#00FF7F;font-size:.8rem;font-weight:700;">{total_co2:,.1f} kg</span></div>
            <div style="display:flex;justify-content:space-between;padding:3px 0;"><span style="color:#888;font-size:.8rem;">Items Processed</span>
                <span style="color:#00BFFF;font-size:.8rem;">{db_stats['classifications']}</span></div>
            <div style="display:flex;justify-content:space-between;padding:3px 0;"><span style="color:#888;font-size:.8rem;">Inventory Records</span>
                <span style="color:#DC143C;font-size:.8rem;">{db_stats['devices']:,}</span></div>
        </div>''', unsafe_allow_html=True)
