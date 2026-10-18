import os
import json
import joblib
import numpy as np
from datetime import datetime, timezone
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score, f1_score, classification_report
from ml.dataset_generator import generate_synthetic_dataset
from ml.data_preprocessing import DataPreprocessor

def utc_now():
    return datetime.now(timezone.utc)

def train_deep_neural_network():
    """Trains a Deep Neural Network (MLP) for engineering branch recommendation.
    
    Architecture:
    - Input Layer: 30 standardized features
    - Hidden Layer 1: 128 units (ReLU)
    - Hidden Layer 2: 64 units (ReLU)
    - Hidden Layer 3: 32 units (ReLU)
    - Output Layer: 10 units (Softmax probabilities over branches)
    - Regularization: L2 weight decay (alpha=0.001), Early Stopping with validation split
    """
    print("Generating synthetic dataset for Deep Learning training...")
    df = generate_synthetic_dataset(n_samples=2500, random_seed=42)

    print("Validating dataset integrity...")
    X_train, X_test, y_train, y_test, scaler = DataPreprocessor.prepare_data(df)

    print("Configuring Deep Neural Network architecture (128 -> 64 -> 32)...")
    dnn = MLPClassifier(
        hidden_layer_sizes=(128, 64, 32),
        activation="relu",
        solver="adam",
        alpha=0.001,             # L2 penalty to combat overfitting
        batch_size=32,
        learning_rate_init=0.001,
        max_iter=300,
        early_stopping=True,      # Overfitting guard: monitors validation loss
        validation_fraction=0.15, # 15% validation split during training
        n_iter_no_change=15,
        random_state=42,
        verbose=False
    )

    print("Training DNN with Adam optimization and loss tracking...")
    dnn.fit(X_train, y_train)

    print(f"DNN training completed in {dnn.n_iter_} iterations.")
    print(f"Final training cross-entropy loss: {dnn.loss_:.4f}")

    # Evaluate on held-out test split
    y_pred = dnn.predict(X_test)
    y_proba = dnn.predict_proba(X_test)

    acc = float(accuracy_score(y_test, y_pred))
    macro_f1 = float(f1_score(y_test, y_pred, average="macro"))

    # Top-3 Accuracy
    top3_correct = 0
    classes = list(dnn.classes_)
    for idx, true_label in enumerate(y_test):
        top3_indices = np.argsort(y_proba[idx])[-3:]
        top3_classes = [classes[i] for i in top3_indices]
        if true_label in top3_classes:
            top3_correct += 1
    top3_acc = float(top3_correct / len(y_test))

    print(f"\nDeep Neural Network Evaluation Metrics:")
    print(f" - Top-1 Accuracy: {acc * 100:.2f}%")
    print(f" - Top-3 Accuracy: {top3_acc * 100:.2f}%")
    print(f" - Macro F1-Score: {macro_f1:.4f}")

    # Save artifacts
    save_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), "saved_models")
    os.makedirs(save_dir, exist_ok=True)

    dnn_path = os.path.join(save_dir, "dnn_model.joblib")
    scaler_path = os.path.join(save_dir, "scaler.joblib")

    joblib.dump(dnn, dnn_path)
    joblib.dump(scaler, scaler_path)

    metadata = {
        "model_name": "Deep Neural Network Recommender",
        "version": "dnn_v1.0.0",
        "architecture": "MLP (Input: 30 -> 128 -> 64 -> 32 -> Output: 10)",
        "algorithm": "sklearn.neural_network.MLPClassifier",
        "activation": "relu",
        "optimizer": "adam",
        "training_samples": len(df),
        "epochs_trained": dnn.n_iter_,
        "final_loss": round(float(dnn.loss_), 4),
        "top1_accuracy": round(acc, 4),
        "top3_accuracy": round(top3_acc, 4),
        "macro_f1": round(macro_f1, 4),
        "loss_curve": [round(float(l), 4) for l in dnn.loss_curve_[:20]],  # sample loss history
        "trained_at": utc_now().isoformat(),
        "disclaimer": "Trained on synthetic demonstration data. Evaluated for exploratory educational prototype."
    }

    meta_path = os.path.join(save_dir, "dnn_metadata.json")
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"Saved DNN model to: {dnn_path}")
    print(f"Saved DNN metadata to: {meta_path}")

    return dnn, metadata

if __name__ == "__main__":
    train_deep_neural_network()
