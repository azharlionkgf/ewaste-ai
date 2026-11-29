"""
E-Waste AI Backend — Comprehensive Tests
Tests all API endpoints without running a server (uses TestClient).
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from backend.api import app

client = TestClient(app)
PASS = 0
FAIL = 0
RESULTS = []

def test(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        RESULTS.append(f"  PASS: {name}")
        print(f"  ✅ PASS: {name}")
    else:
        FAIL += 1
        RESULTS.append(f"  FAIL: {name} — {detail}")
        print(f"  ❌ FAIL: {name} — {detail}")

# ============================================================
# TEST 1: Health Check
# ============================================================
print("\n--- TEST GROUP 1: Health Check ---")
r = client.get("/api/health")
test("GET /api/health returns 200", r.status_code == 200, f"got {r.status_code}")
data = r.json()
test("Health status is 'healthy'", data.get("status") == "healthy", f"got {data.get('status')}")
test("Health has models_available > 0", data.get("models_available", 0) > 0, f"got {data.get('models_available')}")
test("Health has timestamp", "timestamp" in data, "missing timestamp")
test("Health has version", data.get("version") == "1.0.0", f"got {data.get('version')}")

# ============================================================
# TEST 2: List Models
# ============================================================
print("\n--- TEST GROUP 2: List Models ---")
r = client.get("/api/models")
test("GET /api/models returns 200", r.status_code == 200, f"got {r.status_code}")
data = r.json()
test("Models response has 'total' field", "total" in data, "missing total")
test("Total models = 15", data.get("total") == 15, f"got {data.get('total')}")
test("Models response has 'models' list", isinstance(data.get("models"), list), "not a list")

models = data.get("models", [])
if models:
    m = models[0]
    test("Model has model_id", "model_id" in m, "missing model_id")
    test("Model has name", "name" in m, "missing name")
    test("Model has type", "type" in m, "missing type")
    test("Model has file_exists", "file_exists" in m, "missing file_exists")
    test("Model has is_best", "is_best" in m, "missing is_best")

    best_models = [m for m in models if m.get("is_best")]
    test("At least 1 best model flagged", len(best_models) >= 1, f"found {len(best_models)}")

# ============================================================
# TEST 3: Model Metrics
# ============================================================
print("\n--- TEST GROUP 3: Model Metrics ---")

# Classification metrics
r = client.get("/api/models/toxicity_lr/metrics")
test("GET toxicity_lr metrics returns 200", r.status_code == 200, f"got {r.status_code}")
data = r.json()
test("Has accuracy metric", "accuracy" in data.get("metrics", {}), "missing accuracy")
test("Has f1_score metric", "f1_score" in data.get("metrics", {}), "missing f1_score")
test("Has precision metric", "precision" in data.get("metrics", {}), "missing precision")
test("Accuracy is between 0 and 1", 0 <= data.get("metrics", {}).get("accuracy", -1) <= 1, f"got {data.get('metrics',{}).get('accuracy')}")
test("Is marked as classification", data.get("type") == "classification", f"got {data.get('type')}")
test("Has dataset_info", "dataset_info" in data, "missing dataset_info")

# Regression metrics
r = client.get("/api/models/revenue_ridge/metrics")
test("GET revenue_ridge metrics returns 200", r.status_code == 200, f"got {r.status_code}")
data = r.json()
test("Has R² metric", "r2" in data.get("metrics", {}), "missing r2")
test("Has MAE metric", "mae" in data.get("metrics", {}), "missing mae")
test("Has RMSE metric", "rmse" in data.get("metrics", {}), "missing rmse")
test("R² > 0.9", data.get("metrics", {}).get("r2", 0) > 0.9, f"got {data.get('metrics',{}).get('r2')}")
test("Is best model", data.get("is_best") == True, f"got {data.get('is_best')}")

# 404 for unknown model
r = client.get("/api/models/nonexistent/metrics")
test("Unknown model returns 404", r.status_code == 404, f"got {r.status_code}")

# ============================================================
# TEST 4: Model Features
# ============================================================
print("\n--- TEST GROUP 4: Model Features ---")
r = client.get("/api/models/toxicity_lr/features")
test("GET features returns 200", r.status_code == 200, f"got {r.status_code}")
data = r.json()
test("Has required_features list", isinstance(data.get("required_features"), list), "not a list")
test("Has feature_count > 0", data.get("feature_count", 0) > 0, f"got {data.get('feature_count')}")

# ============================================================
# TEST 5: Predictions
# ============================================================
print("\n--- TEST GROUP 5: Predictions ---")

# Get features for toxicity model first
r = client.get("/api/models/toxicity_lr/features")
features_list = r.json().get("required_features", [])

# Build dummy features
import pandas as pd
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
df = pd.read_csv(os.path.join(DATA_DIR, "cleaned_ewaste_classification_data.csv"))
sample = df.drop(columns=["toxicity_level"], errors="ignore").iloc[0].to_dict()
# Convert numpy types to python types
clean_sample = {}
for k, v in sample.items():
    if k in features_list:
        if hasattr(v, 'item'):
            clean_sample[k] = v.item()
        else:
            clean_sample[k] = v

r = client.post("/api/predict", json={"model_id": "toxicity_lr", "features": clean_sample})
test("POST /api/predict classification returns 200", r.status_code == 200, f"got {r.status_code}: {r.text[:200]}")
if r.status_code == 200:
    data = r.json()
    test("Prediction has 'prediction' field", "prediction" in data, "missing prediction")
    test("Prediction has model_name", "model_name" in data, "missing model_name")
    test("Prediction type is classification", data.get("type") == "classification", f"got {data.get('type')}")
    test("Has top_predictions", "top_predictions" in data and data["top_predictions"] is not None, "missing top_predictions")

# Regression prediction
df_e = pd.read_csv(os.path.join(DATA_DIR, "cleaned_ewaste_recycling_analytics.csv"))
r2 = client.get("/api/models/revenue_ridge/features")
feat_e = r2.json().get("required_features", [])
sample_e = df_e.drop(columns=["revenue_inr"], errors="ignore").iloc[0].to_dict()
clean_sample_e = {}
for k, v in sample_e.items():
    if k in feat_e:
        clean_sample_e[k] = v.item() if hasattr(v, 'item') else v

r = client.post("/api/predict", json={"model_id": "revenue_ridge", "features": clean_sample_e})
test("POST /api/predict regression returns 200", r.status_code == 200, f"got {r.status_code}: {r.text[:200]}")
if r.status_code == 200:
    data = r.json()
    test("Regression prediction is numeric", isinstance(data.get("prediction"), (int, float)), f"got {type(data.get('prediction'))}")
    test("Regression has unit", data.get("unit") in ["USD", "INR"], f"got {data.get('unit')}")

# Missing features
r = client.post("/api/predict", json={"model_id": "toxicity_lr", "features": {"weight": 1.5}})
test("Missing features returns 422", r.status_code == 422, f"got {r.status_code}")

# Unknown model
r = client.post("/api/predict", json={"model_id": "fake_model", "features": {}})
test("Unknown model predict returns 404", r.status_code == 404, f"got {r.status_code}")

# ============================================================
# TEST 6: Dataset Profile
# ============================================================
print("\n--- TEST GROUP 6: Dataset Profile ---")
csv_path = os.path.join(DATA_DIR, "cleaned_ewaste_classification_data.csv")
with open(csv_path, "rb") as f:
    r = client.post("/api/datasets/profile", files={"file": ("test.csv", f, "text/csv")})
test("POST /api/datasets/profile returns 200", r.status_code == 200, f"got {r.status_code}")
if r.status_code == 200:
    data = r.json()
    test("Profile has rows", data.get("rows", 0) > 0, f"got {data.get('rows')}")
    test("Profile has columns", data.get("columns", 0) > 0, f"got {data.get('columns')}")
    test("Profile has column_names", isinstance(data.get("column_names"), list), "not a list")
    test("Profile has missing_values", "missing_values" in data, "missing")
    test("Profile has duplicate_rows", "duplicate_rows" in data, "missing")
    test("Profile has numeric_summary", "numeric_summary" in data, "missing")

# Non-CSV file
r = client.post("/api/datasets/profile", files={"file": ("test.txt", b"hello", "text/plain")})
test("Non-CSV file returns 422", r.status_code == 422, f"got {r.status_code}")

# ============================================================
# TEST 7: Root Endpoint
# ============================================================
print("\n--- TEST GROUP 7: Root ---")
r = client.get("/")
test("GET / returns 200", r.status_code == 200, f"got {r.status_code}")
data = r.json()
test("Root has docs link", "docs" in data, "missing docs")

# ============================================================
# SUMMARY
# ============================================================
print(f"\n{'='*50}")
print(f"RESULTS: {PASS} PASSED / {FAIL} FAILED / {PASS+FAIL} TOTAL")
print(f"{'='*50}")

if FAIL > 0:
    print("\nFailed tests:")
    for r in RESULTS:
        if "FAIL" in r:
            print(r)

# Save results to file
with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports", "task4", "backend_test_results.txt"), "w") as f:
    f.write(f"Backend Test Results\n{'='*50}\n")
    f.write(f"PASSED: {PASS}\nFAILED: {FAIL}\nTOTAL: {PASS+FAIL}\n\n")
    for r in RESULTS:
        f.write(r + "\n")

print(f"\n{'✅ ALL TESTS PASSED!' if FAIL == 0 else '❌ SOME TESTS FAILED'}")
