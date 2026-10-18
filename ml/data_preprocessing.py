import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "quantitative_index", "computational_index", "physical_science_index", "life_science_index",
    "apt_numerical", "apt_logical", "apt_analytical", "apt_pattern", "apt_spatial", "apt_problem_solving",
    "domain_CSE", "domain_ECE", "domain_EEE", "domain_MECH", "domain_CIVIL",
    "domain_CHEM", "domain_AERO", "domain_BME", "domain_BIOTECH", "domain_IT",
    "interest_CSE", "interest_ECE", "interest_EEE", "interest_MECH", "interest_CIVIL",
    "interest_CHEM", "interest_AERO", "interest_BME", "interest_BIOTECH", "interest_IT"
]

TARGET_COLUMN = "target_branch"

class DataPreprocessor:
    """Preprocesses and validates structured training datasets."""

    @classmethod
    def validate_dataset(cls, df: pd.DataFrame) -> tuple[bool, str]:
        """Validates schema, null counts, and value boundaries for training security."""
        # 1. Check required feature columns
        missing_cols = [c for c in FEATURE_COLUMNS if c not in df.columns]
        if missing_cols:
            return False, f"Missing required features: {missing_cols}"
            
        if TARGET_COLUMN not in df.columns:
            return False, f"Missing target column: '{TARGET_COLUMN}'"

        # 2. Check for PII columns that should NEVER enter ML pipeline
        forbidden_pii = ["name", "email", "password", "phone", "address", "ssn", "roll_number"]
        detected_pii = [c for c in df.columns if any(pii in c.lower() for pii in forbidden_pii)]
        if detected_pii:
            return False, f"Security Violation: PII columns detected in ML dataset: {detected_pii}"

        # 3. Check for missing / null values
        if df[FEATURE_COLUMNS].isnull().any().any():
            return False, "Dataset contains null or missing values in feature set."

        # 4. Check feature value boundaries (must be [0.0, 100.0])
        for col in FEATURE_COLUMNS:
            min_val = df[col].min()
            max_val = df[col].max()
            if min_val < -0.01 or max_val > 100.01:
                return False, f"Feature '{col}' values out of bounds [{min_val}, {max_val}]. Expected [0, 100]."

        return True, "Dataset passed all security and validation criteria."

    @classmethod
    def prepare_data(cls, df: pd.DataFrame, test_size: float = 0.2, random_state: int = 42):
        """Validates, splits, and scales data for machine learning and deep learning."""
        is_valid, msg = cls.validate_dataset(df)
        if not is_valid:
            raise ValueError(f"Dataset validation failed: {msg}")

        X = df[FEATURE_COLUMNS].values
        y = df[TARGET_COLUMN].values

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
        )

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        return X_train_scaled, X_test_scaled, y_train, y_test, scaler
