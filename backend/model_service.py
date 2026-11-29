"""
E-Waste AI Backend — Model Service Layer
Loads trained models and provides prediction/metrics functionality.
"""
import os
import json
import pickle
from typing import Dict, List, Optional, Any

# Base paths (relative to project root)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models", "task4")
REPORTS_DIR = os.path.join(BASE_DIR, "reports", "task4")

# Model registry: maps model_id to metadata
MODEL_REGISTRY = {
    "device_type_lr": {
        "task": "taskA", "algorithm": "LR", "name": "Device Type Classifier (Logistic Regression)",
        "target": "device_type", "type": "classification", "dataset": "e_waste_data_10k",
        "description": "Classifies e-waste into 15 device types based on device attributes."
    },
    "device_type_rf": {
        "task": "taskA", "algorithm": "RF", "name": "Device Type Classifier (Random Forest)",
        "target": "device_type", "type": "classification", "dataset": "e_waste_data_10k",
        "description": "Random Forest classifier for 15 e-waste device types."
    },
    "device_type_gb": {
        "task": "taskA", "algorithm": "GB", "name": "Device Type Classifier (Gradient Boosting)",
        "target": "device_type", "type": "classification", "dataset": "e_waste_data_10k",
        "description": "Gradient Boosting classifier for 15 e-waste device types."
    },
    "toxicity_lr": {
        "task": "taskB", "algorithm": "LR", "name": "Toxicity Level Classifier (Logistic Regression)",
        "target": "toxicity_level", "type": "classification", "dataset": "ewaste_classification_data",
        "description": "Classifies e-waste toxicity into 5 levels based on material composition."
    },
    "toxicity_rf": {
        "task": "taskB", "algorithm": "RF", "name": "Toxicity Level Classifier (Random Forest)",
        "target": "toxicity_level", "type": "classification", "dataset": "ewaste_classification_data",
        "description": "Random Forest classifier for 5 toxicity levels."
    },
    "toxicity_gb": {
        "task": "taskB", "algorithm": "GB", "name": "Toxicity Level Classifier (Gradient Boosting)",
        "target": "toxicity_level", "type": "classification", "dataset": "ewaste_classification_data",
        "description": "Gradient Boosting classifier for 5 toxicity levels."
    },
    "category_lr": {
        "task": "taskC", "algorithm": "LR", "name": "Image Category Classifier (Logistic Regression)",
        "target": "category", "type": "classification", "dataset": "ewaste_image_features",
        "description": "Classifies e-waste images into 24 categories from extracted features."
    },
    "category_rf": {
        "task": "taskC", "algorithm": "RF", "name": "Image Category Classifier (Random Forest)",
        "target": "category", "type": "classification", "dataset": "ewaste_image_features",
        "description": "Random Forest classifier for 24 image categories."
    },
    "category_gb": {
        "task": "taskC", "algorithm": "GB", "name": "Image Category Classifier (Gradient Boosting)",
        "target": "category", "type": "classification", "dataset": "ewaste_image_features",
        "description": "Gradient Boosting classifier for 24 image categories."
    },
    "recovery_ridge": {
        "task": "taskD", "algorithm": "Ridge", "name": "Gold Recovery Value Predictor (Ridge)",
        "target": "gold_recovery_usd", "type": "regression", "dataset": "ewaste_dataset_4000",
        "description": "Predicts gold recovery value in USD from e-waste processing data."
    },
    "recovery_rf": {
        "task": "taskD", "algorithm": "RF", "name": "Gold Recovery Value Predictor (Random Forest)",
        "target": "gold_recovery_usd", "type": "regression", "dataset": "ewaste_dataset_4000",
        "description": "Random Forest regressor for gold recovery value prediction."
    },
    "recovery_gb": {
        "task": "taskD", "algorithm": "GB", "name": "Gold Recovery Value Predictor (Gradient Boosting)",
        "target": "gold_recovery_usd", "type": "regression", "dataset": "ewaste_dataset_4000",
        "description": "Gradient Boosting regressor for gold recovery value prediction."
    },
    "revenue_ridge": {
        "task": "taskE", "algorithm": "Ridge", "name": "Revenue Predictor (Ridge)",
        "target": "revenue_inr", "type": "regression", "dataset": "ewaste_recycling_analytics",
        "description": "Predicts recycling revenue in INR from operational data."
    },
    "revenue_rf": {
        "task": "taskE", "algorithm": "RF", "name": "Revenue Predictor (Random Forest)",
        "target": "revenue_inr", "type": "regression", "dataset": "ewaste_recycling_analytics",
        "description": "Random Forest regressor for recycling revenue prediction."
    },
    "revenue_gb": {
        "task": "taskE", "algorithm": "GB", "name": "Revenue Predictor (Gradient Boosting)",
        "target": "revenue_inr", "type": "regression", "dataset": "ewaste_recycling_analytics",
        "description": "Gradient Boosting regressor for recycling revenue prediction."
    },
}

# Cache for loaded models
_model_cache: Dict[str, Any] = {}
_features_cache: Dict[str, List[str]] = {}
_label_encoder_cache: Dict[str, Any] = {}
_training_results: Optional[Dict] = None


def _load_pickle(path: str):
    """Load a pickle file safely."""
    with open(path, "rb") as f:
        return pickle.load(f)


def get_training_results() -> Dict:
    """Load and cache training results JSON."""
    global _training_results
    if _training_results is None:
        path = os.path.join(REPORTS_DIR, "all_training_results.json")
        if os.path.exists(path):
            with open(path, "r") as f:
                _training_results = json.load(f)
        else:
            _training_results = {}
    return _training_results


def load_model(model_id: str):
    """Load a trained model pipeline from disk."""
    if model_id in _model_cache:
        return _model_cache[model_id]

    if model_id not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model_id: {model_id}")

    meta = MODEL_REGISTRY[model_id]
    task = meta["task"]
    algo = meta["algorithm"]

    model_path = os.path.join(MODELS_DIR, f"{task}_{algo}.pkl")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file not found: {task}_{algo}.pkl")

    model = _load_pickle(model_path)
    _model_cache[model_id] = model
    return model


def load_features(model_id: str) -> List[str]:
    """Load the feature column list for a model."""
    meta = MODEL_REGISTRY[model_id]
    task = meta["task"]

    if task in _features_cache:
        return _features_cache[task]

    path = os.path.join(MODELS_DIR, f"{task}_features.pkl")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Features file not found: {task}_features.pkl")

    features = _load_pickle(path)
    _features_cache[task] = features
    return features


def load_label_encoder(model_id: str):
    """Load label encoder for classification models."""
    meta = MODEL_REGISTRY[model_id]
    task = meta["task"]

    if task in _label_encoder_cache:
        return _label_encoder_cache[task]

    path = os.path.join(MODELS_DIR, f"{task}_label_encoder.pkl")
    if not os.path.exists(path):
        return None

    le = _load_pickle(path)
    _label_encoder_cache[task] = le
    return le


def get_model_metrics(model_id: str) -> Dict:
    """Get actual evaluation metrics for a model."""
    if model_id not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model_id: {model_id}")

    meta = MODEL_REGISTRY[model_id]
    task = meta["task"]
    algo = meta["algorithm"]
    results = get_training_results()

    if task not in results:
        raise ValueError(f"No training results for task: {task}")

    task_results = results[task]
    model_metrics = task_results.get(algo, {})
    info = task_results.get("_info", {})
    best = task_results.get("_best", "")

    response = {
        "model_id": model_id,
        "name": meta["name"],
        "type": meta["type"],
        "target": meta["target"],
        "is_best": algo == best,
        "dataset_info": {
            "rows": info.get("rows"),
            "features": info.get("features"),
            "train_size": info.get("train"),
            "test_size": info.get("test"),
        },
        "metrics": {},
    }

    if meta["type"] == "classification":
        response["metrics"] = {
            "accuracy": model_metrics.get("accuracy"),
            "precision": model_metrics.get("precision"),
            "recall": model_metrics.get("recall"),
            "f1_score": model_metrics.get("f1"),
        }
        response["dataset_info"]["n_classes"] = info.get("classes")
        response["dataset_info"]["class_names"] = info.get("class_names", [])
        if algo == best:
            response["cross_validation"] = {
                "cv_f1_mean": task_results.get("_cv_f1"),
                "cv_f1_std": task_results.get("_cv_std"),
            }
    else:
        response["metrics"] = {
            "mae": model_metrics.get("mae"),
            "rmse": model_metrics.get("rmse"),
            "r2": model_metrics.get("r2"),
        }
        response["dataset_info"]["target_range"] = {
            "min": info.get("min"),
            "max": info.get("max"),
            "mean": info.get("mean"),
        }
        if algo == best:
            response["cross_validation"] = {
                "cv_r2_mean": task_results.get("_cv_r2"),
                "cv_r2_std": task_results.get("_cv_std"),
            }

    response["training_time_seconds"] = model_metrics.get("time")
    return response


def predict(model_id: str, features: Dict[str, Any]) -> Dict:
    """Make a prediction using a trained model."""
    if model_id not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model_id: {model_id}")

    meta = MODEL_REGISTRY[model_id]
    model = load_model(model_id)
    expected_features = load_features(model_id)

    # Build input DataFrame with correct column order
    import pandas as pd
    input_data = {}
    missing_features = []

    for feat in expected_features:
        if feat in features:
            input_data[feat] = [features[feat]]
        else:
            missing_features.append(feat)

    if missing_features:
        raise ValueError(
            f"Missing required features: {missing_features}. "
            f"Expected {len(expected_features)} features: {expected_features[:10]}..."
        )

    df = pd.DataFrame(input_data)

    # Make prediction
    prediction = model.predict(df)

    result = {
        "model_id": model_id,
        "model_name": meta["name"],
        "type": meta["type"],
        "target": meta["target"],
    }

    if meta["type"] == "classification":
        le = load_label_encoder(model_id)
        predicted_class_idx = int(prediction[0])
        if le is not None:
            predicted_label = le.inverse_transform([predicted_class_idx])[0]
        else:
            predicted_label = str(predicted_class_idx)
        result["prediction"] = predicted_label
        result["predicted_class_index"] = predicted_class_idx

        # Try to get probabilities
        if hasattr(model, "predict_proba"):
            try:
                proba = model.predict_proba(df)[0]
                if le is not None:
                    top_indices = proba.argsort()[-5:][::-1]
                    result["top_predictions"] = [
                        {"class": le.inverse_transform([i])[0], "probability": round(float(proba[i]), 4)}
                        for i in top_indices
                    ]
                else:
                    result["probabilities"] = [round(float(p), 4) for p in proba]
            except Exception:
                pass
    else:
        result["prediction"] = round(float(prediction[0]), 4)
        result["unit"] = "USD" if "usd" in meta["target"] else "INR"

    return result


def list_available_models() -> List[Dict]:
    """List all available models with their status."""
    models = []
    for model_id, meta in MODEL_REGISTRY.items():
        task = meta["task"]
        algo = meta["algorithm"]
        model_path = os.path.join(MODELS_DIR, f"{task}_{algo}.pkl")

        results = get_training_results()
        task_results = results.get(task, {})
        best = task_results.get("_best", "")

        models.append({
            "model_id": model_id,
            "name": meta["name"],
            "type": meta["type"],
            "target": meta["target"],
            "description": meta["description"],
            "is_best": algo == best,
            "file_exists": os.path.exists(model_path),
            "file_size_kb": round(os.path.getsize(model_path) / 1024, 1) if os.path.exists(model_path) else 0,
        })
    return models
