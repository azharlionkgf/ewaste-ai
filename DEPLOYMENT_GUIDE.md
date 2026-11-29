# DEPLOYMENT GUIDE — EcoReclaim AI Enterprise

**Project:** EcoReclaim AI Enterprise  
**Student:** Azhar Fareed Mulla | USN: 2SA25MC002  
**Date:** 2026-11-09  

---

## 1. Prerequisites

| Requirement | Version | Purpose |
|-------------|---------|---------|
| Python | 3.9+ | Runtime |
| pip | Latest | Package manager |
| Git | 2.x+ | Version control |
| Streamlit Account | Free tier | Cloud deployment |

---

## 2. Local Development Setup

### Clone Repository
```bash
git clone https://github.com/azharlionkgf/ewaste-ai.git
cd ewaste-ai
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Required Packages (requirements.txt)
```
streamlit
pandas
numpy
plotly
seaborn
matplotlib
Pillow
scikit-learn
joblib
scipy
tabulate
google-generativeai
```

### Configure Secrets
```bash
# Create .streamlit/secrets.toml
mkdir -p .streamlit
```

Edit `.streamlit/secrets.toml`:
```toml
[general]
GEMINI_API_KEY = "your-gemini-api-key-here"
```

> ⚠️ **Never commit secrets.toml to Git**

### Run Locally
```bash
streamlit run app/streamlit_app.py --server.port 8501
```

Open browser: `http://localhost:8501`

---

## 3. Streamlit Cloud Deployment

### Step 1: Push to GitHub
```bash
git add .
git commit -m "EcoReclaim AI Enterprise - Production Ready"
git push origin main
```

### Step 2: Deploy on Streamlit Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Click **"New app"**
3. Select repository: `azharlionkgf/ewaste-ai`
4. Branch: `main`
5. Main file path: `app/streamlit_app.py`
6. Click **"Deploy"**

### Step 3: Configure Secrets on Cloud
1. In Streamlit Cloud dashboard → **Settings** → **Secrets**
2. Add:
```toml
[general]
GEMINI_API_KEY = "your-actual-gemini-api-key"
```

---

## 4. Project Structure

```
ewaste-ai/
├── app/
│   ├── streamlit_app.py        # Main Streamlit application (entry point)
│   ├── dashboard.py            # Overview dashboard module
│   ├── device_identifier.py    # AI device identification
│   ├── three_d_lab.py          # 3D disassembly lab
│   ├── three_d_viewer.py       # 3D viewer component
│   ├── intelligence_engine.py  # Material/recycling intelligence
│   └── knowledge_engine.py     # Knowledge base engine
├── backend/
│   ├── api.py                  # FastAPI backend
│   ├── model_service.py        # ML model service
│   └── test_api.py             # API tests
├── src/
│   ├── recovery_engine.py      # Recovery recommendation engine
│   ├── environmental_impact.py # Environmental impact calculator
│   ├── safety_compliance.py    # Safety protocols
│   ├── ai_reasoning_engine.py  # AI reasoning
│   ├── device_specs_engine.py  # Device specifications
│   ├── centers_engine.py       # Recycling centers
│   └── feature_engineering.py  # Feature engineering
├── data/
│   ├── ewaste_classification_data.csv
│   ├── ewaste_image_features.csv
│   ├── ewaste_recycling_analytics.csv
│   └── environmental_impact_data.csv
├── models/
│   ├── task4/                  # Trained ML models (A-E)
│   └── saved/                  # Saved model checkpoints
├── assets/
│   └── 3d_models/              # GLB 3D model assets
├── .streamlit/
│   ├── config.toml             # Streamlit configuration
│   └── secrets.toml            # API keys (DO NOT COMMIT)
├── requirements.txt
├── config.py
├── main.py
└── README.md
```

---

## 5. Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| GEMINI_API_KEY | Yes (for AI features) | Google Gemini API key |

> Note: App works without Gemini key — AI identification features will show fallback results.

---

## 6. Database

- **Type:** SQLite (classification_history.db)
- **Location:** `data/classification_history.db`
- **Creation:** Auto-created at first run
- **No external database required**

---

## 7. Performance Notes

| Resource | Size | Note |
|----------|------|------|
| ML Models | ~64MB | Loaded on demand |
| 3D Assets | ~8MB | Loaded in browser via Three.js |
| Datasets | ~1.4MB | Cached by Streamlit |
| App Code | ~800KB | Large due to embedded HTML/3D |

### Streamlit Cloud Limits
- Memory: 1GB (free tier)
- Storage: Included
- Bandwidth: Fair use
- Sleep: After 7 days inactivity

---

## 8. Live Deployment

| Item | URL |
|------|-----|
| Live App | https://ewaste-ai-azhar.streamlit.app/ |
| GitHub | https://github.com/azharlionkgf/ewaste-ai |

---

## 9. Troubleshooting

| Issue | Solution |
|-------|----------|
| "Module not found" | Run `pip install -r requirements.txt` |
| Gemini API error | Check GEMINI_API_KEY in secrets.toml |
| Port already in use | Change port: `--server.port 8502` |
| Large model loading slow | Normal — 64MB models need time on cold start |
| 3D viewer not loading | Check browser WebGL support |
| Database locked | Restart Streamlit server |
