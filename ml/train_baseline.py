import os
import json
import joblib
import numpy as np
from datetime import datetime, timezone
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, classification_report
from ml.dataset_generator import generate_synthetic_dataset
from ml.data_preprocessing import DataPreprocessor

def utc_now():
    return datetime.now(timezone.utc)

def train_rf_baseline():
    """Trains a Random Forest classification baseline model on synthetic records."""
    print("Generating synthetic training dataset...")
    df = generate_synthetic_dataset(n_samples=2000, random_seed=42)

    print("Validating and preprocessing dataset...")
    X_train, X_test, y_train, y_test, scaler = DataPreprocessor.prepare_data(df)

    print("Training Random Forest Classifier...")
    model = RandomForestClassifier(
        n_estimators=120,
        max_depth=14,
        min_samples_split=4,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)

    # Evaluation
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)

    acc = float(accuracy_score(y_test, y_pred))
    macro_f1 = float(f1_score(y_test, y_pred, average="macro"))

    # Top-3 Accuracy
    top3_correct = 0
    classes = list(model.classes_)
    for idx, true_label in enumerate(y_test):
        top3_indices = np.argsort(y_proba[idx])[-3:]
        top3_classes = [classes[i] for i in top3_indices]
        if true_label in top3_classes:
            top3_correct += 1
    top3_acc = float(top3_correct / len(y_test))

    print(f"Random Forest Evaluation Results:")
    print(f" - Top-1 Accuracy: {acc * 100:.2f}%")
    print(f" - Top-3 Accuracy: {top3_acc * 100:.2f}%")
    print(f" - Macro F1-Score: {macro_f1:.4f}")

    # Save artifacts
    save_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), "saved_models")
    os.makedirs(save_dir, exist_ok=True)

    rf_path = os.path.join(save_dir, "baseline_rf.joblib")
    scaler_path = os.path.join(save_dir, "scaler.joblib")

    joblib.dump(model, rf_path)
    joblib.dump(scaler, scaler_path)
    print(f"Saved Random Forest model artifact to: {rf_path}")
    print(f"Saved Scaler artifact to: {scaler_path}")

    metadata = {
        "model_name": "Random Forest Baseline",
        "version": "rf_v1.0.0",
        "algorithm": "sklearn.ensemble.RandomForestClassifier",
        "training_samples": len(df),
        "features_count": X_train.shape[1],
        "top1_accuracy": round(acc, 4),
        "top3_accuracy": round(top3_acc, 4),
        "macro_f1": round(macro_f1, 4),
        "trained_at": utc_now().isoformat(),
        "notes": "Trained on synthetic educational data. Prototype only."
    }

    meta_path = os.path.join(save_dir, "rf_metadata.json")
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)

    return model, metadata

if __name__ == "__main__":
    train_rf_baseline()
