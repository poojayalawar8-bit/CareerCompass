import pandas as pd
from ml.data_preprocessing import DataPreprocessor
from ml.dataset_generator import generate_synthetic_dataset
from services.recommendation_engine import RecommendationEngine

def test_data_preprocessor_validation():
    df = generate_synthetic_dataset(n_samples=50, random_seed=42)
    is_valid, msg = DataPreprocessor.validate_dataset(df)
    assert is_valid

    # Injecting PII should fail validation
    df_pii = df.copy()
    df_pii["student_email"] = "student@test.com"
    is_valid_pii, pii_msg = DataPreprocessor.validate_dataset(df_pii)
    assert not is_valid_pii
    assert "PII" in pii_msg

def test_recommendation_engine_fallback_behavior(app, monkeypatch):
    with app.app_context():
        # Point to a non-existent model path to test fallback
        monkeypatch.setattr(RecommendationEngine, "MODEL_DIR", "/non_existent_models_directory")
        report = RecommendationEngine.generate_recommendation(student_id=2)
        assert report is not None
        assert report.is_fallback is True
        assert "transparent_baseline" in report.model_version_used
