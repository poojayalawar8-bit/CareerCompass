# Machine Learning & Deep Neural Network (DNN) Documentation

## 1. Machine Learning Architecture Overview

The recommendation engine leverages a hybrid structure combining an explainable multi-criteria scoring baseline with a 3-layer **Deep Neural Network (Multi-Layer Perceptron)** and a **Random Forest classification baseline**.

```
Input Features (30 Normalized Dimensions)
   │
   ├─► Academic Indices (4): Quantitative, Computational, Physical Science, Life Science
   ├─► Aptitude Cognitive Dimensions (6): Numerical, Logical, Analytical, Pattern, Spatial, Problem Solving
   ├─► Domain Exploratory Scores (10): CSE, ECE, EEE, MECH, CIVIL, CHEM, AERO, BME, BIOTECH, IT
   └─► Stated Discipline Interests (10): Normalized 0-100 Ratings
   │
   ▼
StandardScaler Pipeline (Zero Mean, Unit Variance)
   │
   ▼
Deep Neural Network (MLP Multi-Layer Perceptron)
   ├─► Layer 1: 128 units (ReLU activation)
   ├─► Layer 2: 64 units (ReLU activation)
   ├─► Layer 3: 32 units (ReLU activation)
   ├─► Regularization: L2 Weight Decay (alpha=0.001) + Early Stopping (15% validation split)
   └─► Output Layer: 10 units (Softmax probability distribution over 10 Engineering Branches)
```

---

## 2. Comparative Model Evaluation Results

Both models were evaluated on a completely held-out, stratified test dataset of 1,000 synthetic student evaluations (`ml/evaluate_models.py`):

| Evaluation Metric | Random Forest Baseline | Deep Neural Network (MLP) |
| :--- | :--- | :--- |
| **Top-1 Accuracy** | **75.10%** | **76.10%** |
| **Top-3 Accuracy** | **99.30%** | **99.50%** |
| **Macro F1-Score** | **0.7508** | **0.7578** |
| **Final Loss** | N/A (Gini Impurity) | **0.0503 (Cross-Entropy)** |
| **Convergence** | 120 Estimators | 28 Iterations (Early Stopping) |

> **Key Observation:** Because engineering career guidance presents a ranked consideration set (Top 3 branches) rather than a single forced choice, the **Top-3 Accuracy of 99.50%** provides students with a highly dependable set of aligned disciplines to explore.

---

## 3. Training & Validation Execution Guide

### Generate Dataset & Train Baseline Model
```powershell
python -m ml.train_baseline
```
Output artifacts:
- `ml/saved_models/baseline_rf.joblib`: Serialized Random Forest model artifact.
- `ml/saved_models/scaler.joblib`: Standard scaler transformation parameters.
- `ml/saved_models/rf_metadata.json`: Model version, hyperparameters, and evaluation metrics.

### Train Deep Neural Network
```powershell
python -m ml.train_dnn
```
Output artifacts:
- `ml/saved_models/dnn_model.joblib`: Trained Deep Neural Network MLP artifact.
- `ml/saved_models/dnn_metadata.json`: Training history, loss curves, and validation scores.

### Run Comparative Evaluation
```powershell
python -m ml.evaluate_models
```
Evaluates both models on held-out test records and outputs comparative precision, recall, top-1, and top-3 accuracy metrics.

---

## 4. Zero-Downtime Fallback Architecture

If the DNN model artifact (`dnn_model.joblib`) or scaler (`scaler.joblib`) is missing, corrupted, or incompatible during production inference, `RecommendationEngine` automatically catches the exception:
1. Sets `is_fallback = True`.
2. Sets `model_version_used = "transparent_baseline_fallback"`.
3. Seamlessly generates recommendations using the deterministic, transparent 4-component weighted scoring engine.
4. Alerts the administrator via the Security Dashboard without interrupting the student's session.
