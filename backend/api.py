"""
E-Waste AI Backend — FastAPI Application
API endpoints for model predictions, metrics, and dataset profiling.
"""
import os
import io
import sys
from datetime import datetime
from typing import Dict, Any, List, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel, Field

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.model_service import (
    list_available_models,
    get_model_metrics,
    predict,
    load_features,
    MODEL_REGISTRY,
)

# ── App Setup ──────────────────────────────────────────────
app = FastAPI(
    title="E-Waste AI API",
    description="Machine Learning API for E-Waste classification, toxicity analysis, and recycling value prediction.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

START_TIME = datetime.now()


# ── Pydantic Models ────────────────────────────────────────
class PredictionRequest(BaseModel):
    """Request body for making predictions."""
    model_id: str = Field(..., description="ID of the model to use (e.g., 'toxicity_lr', 'revenue_ridge')")
    features: Dict[str, Any] = Field(..., description="Dictionary of feature names and their values")

    model_config = {"json_schema_extra": {
        "examples": [{
            "model_id": "toxicity_lr",
            "features": {"weight_kg": 2.5, "age_years": 3, "material_type": "plastic"}
        }]
    }}


class PredictionResponse(BaseModel):
    """Response for a prediction."""
    model_id: str
    model_name: str
    type: str
    target: str
    prediction: Any
    predicted_class_index: Optional[int] = None
    top_predictions: Optional[List[Dict]] = None
    unit: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    service: str
    version: str
    uptime_seconds: float
    models_available: int
    timestamp: str


class ErrorResponse(BaseModel):
    """Error response."""
    error: str
    detail: str


# ── Endpoints ──────────────────────────────────────────────

@app.get("/api/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check backend health status."""
    models = list_available_models()
    active_models = sum(1 for m in models if m["file_exists"])
    uptime = (datetime.now() - START_TIME).total_seconds()

    return HealthResponse(
        status="healthy",
        service="E-Waste AI API",
        version="1.0.0",
        uptime_seconds=round(uptime, 1),
        models_available=active_models,
        timestamp=datetime.now().isoformat(),
    )


@app.get("/api/models", tags=["Models"])
async def get_models():
    """List all available trained models with their status."""
    models = list_available_models()
    return {
        "total": len(models),
        "models": models,
    }


@app.get("/api/models/{model_id}/metrics", tags=["Models"])
async def get_metrics(model_id: str):
    """Get actual evaluation metrics for a specific model."""
    if model_id not in MODEL_REGISTRY:
        available = list(MODEL_REGISTRY.keys())
        raise HTTPException(
            status_code=404,
            detail=f"Model '{model_id}' not found. Available models: {available}"
        )
    try:
        metrics = get_model_metrics(model_id)
        return metrics
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/models/{model_id}/features", tags=["Models"])
async def get_model_features(model_id: str):
    """Get the list of required input features for a model."""
    if model_id not in MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found.")
    try:
        features = load_features(model_id)
        meta = MODEL_REGISTRY[model_id]
        return {
            "model_id": model_id,
            "name": meta["name"],
            "target": meta["target"],
            "type": meta["type"],
            "required_features": features,
            "feature_count": len(features),
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/api/predict", tags=["Predictions"])
async def make_prediction(request: PredictionRequest):
    """Make a prediction using a selected trained model."""
    if request.model_id not in MODEL_REGISTRY:
        available = list(MODEL_REGISTRY.keys())
        raise HTTPException(
            status_code=404,
            detail=f"Model '{request.model_id}' not found. Available: {available}"
        )
    try:
        result = predict(request.model_id, request.features)
        return result
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.post("/api/datasets/profile", tags=["Datasets"])
async def profile_dataset(file: UploadFile = File(...)):
    """Upload a CSV file and get a data profile summary."""
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=422, detail="Only CSV files are supported.")

    try:
        import pandas as pd
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))

        # Build profile
        profile = {
            "filename": file.filename,
            "rows": len(df),
            "columns": len(df.columns),
            "column_names": df.columns.tolist(),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "missing_values": df.isnull().sum().to_dict(),
            "total_missing": int(df.isnull().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum()),
            "memory_usage_kb": round(df.memory_usage(deep=True).sum() / 1024, 1),
            "numeric_columns": df.select_dtypes(include=["int64", "float64"]).columns.tolist(),
            "categorical_columns": df.select_dtypes(include=["object"]).columns.tolist(),
            "numeric_summary": {},
        }

        # Numeric stats
        num_df = df.select_dtypes(include=["int64", "float64"])
        if not num_df.empty:
            desc = num_df.describe().round(4).to_dict()
            profile["numeric_summary"] = desc

        # Categorical value counts (top 5 per column)
        cat_cols = df.select_dtypes(include=["object"]).columns.tolist()
        profile["categorical_summary"] = {}
        for col in cat_cols[:10]:
            vc = df[col].value_counts().head(5).to_dict()
            profile["categorical_summary"][col] = vc

        return profile

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to profile dataset: {str(e)}")


# ── Root redirect ──────────────────────────────────────────
@app.get("/", tags=["System"])
async def root():
    """Redirect to API documentation."""
    return {
        "message": "E-Waste AI API",
        "docs": "/api/docs",
        "health": "/api/health",
    }
