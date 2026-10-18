import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from ml.dataset_generator import generate_synthetic_dataset
from ml.data_preprocessing import DataPreprocessor

BRANCH_CODES = ["CSE", "ECE", "EEE", "MECH", "CIVIL", "CHEM", "AERO", "BME", "BIOTECH", "IT"]

def evaluate_all_models():
    """Performs rigorous comparative evaluation between Transparent Baseline, Random Forest, and DNN."""
    save_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), "saved_models")
    rf_path = os.path.join(save_dir, "baseline_rf.joblib")
    dnn_path = os.path.join(save_dir, "dnn_model.joblib")
    scaler_path = os.path.join(save_dir, "scaler.joblib")

    if not os.path.exists(rf_path) or not os.path.exists(dnn_path) or not os.path.exists(scaler_path):
        print("Models not found. Training baseline and DNN first...")
        from ml.train_baseline import train_rf_baseline
        from ml.train_dnn import train_deep_neural_network
        train_rf_baseline()
        train_deep_neural_network()

    # Generate held-out evaluation dataset
    df = generate_synthetic_dataset(n_samples=1000, random_seed=999)
    X_train, X_test, y_train, y_test, _ = DataPreprocessor.prepare_data(df)
    scaler = joblib.load(scaler_path)
    X_test_scaled = scaler.transform(df[[
        "quantitative_index", "computational_index", "physical_science_index", "life_science_index",
        "apt_numerical", "apt_logical", "apt_analytical", "apt_pattern", "apt_spatial", "apt_problem_solving",
        "domain_CSE", "domain_ECE", "domain_EEE", "domain_MECH", "domain_CIVIL",
        "domain_CHEM", "domain_AERO", "domain_BME", "domain_BIOTECH", "domain_IT",
        "interest_CSE", "interest_ECE", "interest_EEE", "interest_MECH", "interest_CIVIL",
        "interest_CHEM", "interest_AERO", "interest_BME", "interest_BIOTECH", "interest_IT"
    ]].values)

    y_true = df["target_branch"].values

    rf_model = joblib.load(rf_path)
    dnn_model = joblib.load(dnn_path)

    # 1. Random Forest Metrics
    rf_pred = rf_model.predict(X_test_scaled)
    rf_proba = rf_model.predict_proba(X_test_scaled)
    rf_acc = accuracy_score(y_true, rf_pred)
    rf_f1 = f1_score(y_true, rf_pred, average="macro")

    rf_classes = list(rf_model.classes_)
    rf_top3 = sum(1 for i, t in enumerate(y_true) if t in [rf_classes[idx] for idx in np.argsort(rf_proba[i])[-3:]]) / len(y_true)

    # 2. Deep Neural Network Metrics
    dnn_pred = dnn_model.predict(X_test_scaled)
    dnn_proba = dnn_model.predict_proba(X_test_scaled)
    dnn_acc = accuracy_score(y_true, dnn_pred)
    dnn_f1 = f1_score(y_true, dnn_pred, average="macro")

    dnn_classes = list(dnn_model.classes_)
    dnn_top3 = sum(1 for i, t in enumerate(y_true) if t in [dnn_classes[idx] for idx in np.argsort(dnn_proba[i])[-3:]]) / len(y_true)

    results = {
        "Random Forest Baseline": {
            "Top-1 Accuracy": f"{rf_acc * 100:.2f}%",
            "Top-3 Accuracy": f"{rf_top3 * 100:.2f}%",
            "Macro F1": f"{rf_f1:.4f}"
        },
        "Deep Neural Network (MLP)": {
            "Top-1 Accuracy": f"{dnn_acc * 100:.2f}%",
            "Top-3 Accuracy": f"{dnn_top3 * 100:.2f}%",
            "Macro F1": f"{dnn_f1:.4f}"
        }
    }

    print("\n" + "="*50)
    print("COMPARATIVE MODEL EVALUATION REPORT")
    print("="*50)
    for model_name, metrics in results.items():
        print(f"\n{model_name}:")
        for k, v in metrics.items():
            print(f"  • {k}: {v}")
    print("="*50)

    # Save summary
    comp_path = os.path.join(save_dir, "comparative_evaluation.json")
    with open(comp_path, "w") as f:
        json.dump(results, f, indent=2)

    return results

if __name__ == "__main__":
    evaluate_all_models()
