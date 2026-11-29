# KNOWN ISSUES — EcoReclaim AI Enterprise

**Project:** EcoReclaim AI Enterprise  
**Student:** Azhar Fareed Mulla | USN: 2SA25MC002  
**Date:** 2026-11-09  

---

## Critical Issues

None. All modules pass functional tests.

---

## Known Limitations

### 1. Large Python File Sizes
| File | Size | Impact |
|------|------|--------|
| streamlit_app.py | 320KB | Slower initial parse; functional |
| three_d_lab.py | 314KB | Contains embedded HTML/CSS for 3D; functional |
| three_d_viewer.py | 62KB | Contains 3D viewer HTML; functional |
| knowledge_engine.py | 57KB | Contains knowledge base data; functional |

**Severity:** LOW  
**Workaround:** None needed — app works correctly  
**Future Fix:** Split into smaller modules with lazy loading

### 2. Material Data Is Estimated
- Material compositions are based on industry averages, not device-specific lab analysis
- Recovery values use approximate metal prices, not real-time market data
- All estimates clearly labelled with confidence levels (HIGH/MEDIUM/LOW)

**Severity:** LOW (by design)  
**Workaround:** All data marked with "AI Estimate" disclaimer

### 3. No Real-Time Metal Prices
- Gold, Silver, Copper prices are hardcoded industry averages
- Not connected to live commodity exchanges

**Severity:** LOW  
**Future Fix:** Integrate metals price API (metalpriceapi.com or similar)

### 4. Device Identification Requires Gemini API
- AI-powered device identification needs a valid Gemini API key
- Without key, identification falls back to heuristic analysis
- Heuristic results are less accurate

**Severity:** MEDIUM (for AI features)  
**Workaround:** Set GEMINI_API_KEY in .streamlit/secrets.toml

### 5. 3D Models Are Prototypes
- 3D viewer uses simplified prototype models (battery.glb, pcb.glb, iphone_15_pro.glb)
- Not exact replicas of every real device
- Models are clearly labelled as prototypes

**Severity:** LOW (by design)  
**Future Fix:** Add verified 3D models per device type

### 6. Classification History Database
- classification_history.db is created at runtime
- Not pre-populated — analytics show data after user interactions
- Lost if Streamlit Cloud resets the instance

**Severity:** LOW  
**Future Fix:** Use persistent cloud database (PostgreSQL/Supabase)

### 7. Streamlit Import Warning
- `import app.streamlit_app` via raw Python shows "ScriptRunContext missing" warnings
- This is normal Streamlit behavior — only runs properly via `streamlit run`
- No impact on production

**Severity:** NONE (expected behavior)

### 8. No Multi-Language Support
- UI and reports are English-only
- No i18n/l10n framework implemented

**Severity:** LOW  
**Future Fix:** Add i18n module (src/i18n.py exists but is not fully integrated)

### 9. No User Authentication
- No login/registration system
- All users see the same interface
- No role-based access control

**Severity:** MEDIUM (for enterprise deployment)  
**Future Fix:** Add Streamlit authentication or OAuth integration

### 10. Backend API Not Auto-Started
- FastAPI backend (backend/api.py) must be started separately
- Streamlit app works standalone without backend for most features

**Severity:** LOW  
**Workaround:** ML predictions work directly through model_service.py

---

## Browser Compatibility

| Browser | Status |
|---------|--------|
| Chrome 90+ | ✅ Fully supported |
| Firefox 88+ | ✅ Fully supported |
| Edge 90+ | ✅ Fully supported |
| Safari 14+ | ⚠️ WebGL may need enabling for 3D |
| IE 11 | ❌ Not supported |

---

## Resolved Issues (Fixed in Task 10)

| Issue | Resolution |
|-------|-----------|
| Safety analysis crashed on string IDs | Added isinstance check for str/dict |
| Report generation crashed on string components | Added isinstance check for str/dict |
| Test suite had wrong function signatures | Updated to match actual API |

---

## Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Gemini API rate limit | Medium | Medium | Fallback to heuristic analysis |
| Streamlit Cloud downtime | Low | High | GitHub repo enables quick redeploy |
| Model file corruption | Low | High | Models stored in Git LFS |
| Data privacy concern | Low | Medium | No personal data stored |
