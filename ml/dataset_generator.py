import os
import random
import numpy as np
import pandas as pd

BRANCH_CODES = ["CSE", "ECE", "EEE", "MECH", "CIVIL", "CHEM", "AERO", "BME", "BIOTECH", "IT"]

def generate_synthetic_dataset(n_samples: int = 1500, random_seed: int = 42) -> pd.DataFrame:
    """Generates synthetic student performance records for training recommendation models.
    
    DISCLAIMER: This dataset is entirely synthetic and created for educational prototype
    demonstration and model evaluation. It does not contain real student personal records.
    """
    random.seed(random_seed)
    np.random.seed(random_seed)

    rows = []

    for i in range(n_samples):
        # Choose a target archetype with some noise
        archetype = random.choice(BRANCH_CODES)

        # Baseline noise (normal distribution around 60)
        quant = np.clip(np.random.normal(60, 15), 20, 100)
        comp = np.clip(np.random.normal(55, 18), 20, 100)
        phys = np.clip(np.random.normal(58, 15), 20, 100)
        life = np.clip(np.random.normal(50, 16), 20, 100)

        apt_num = np.clip(np.random.normal(60, 15), 20, 100)
        apt_log = np.clip(np.random.normal(60, 15), 20, 100)
        apt_ana = np.clip(np.random.normal(60, 15), 20, 100)
        apt_pat = np.clip(np.random.normal(55, 15), 20, 100)
        apt_spa = np.clip(np.random.normal(55, 15), 20, 100)
        apt_prob = np.clip(np.random.normal(60, 15), 20, 100)

        domain_scores = {b: np.clip(np.random.normal(50, 15), 20, 100) for b in BRANCH_CODES}
        interest_scores = {b: np.clip(np.random.normal(50, 18), 20, 100) for b in BRANCH_CODES}

        # Boost specific features based on archetype to create realistic correlations
        if archetype in ("CSE", "IT"):
            comp += random.uniform(20, 35)
            quant += random.uniform(15, 25)
            apt_log += random.uniform(15, 25)
            apt_prob += random.uniform(15, 25)
            domain_scores["CSE"] += random.uniform(25, 45)
            interest_scores["CSE"] += random.uniform(30, 45)
            interest_scores["IT"] += random.uniform(20, 40)
        elif archetype == "MECH":
            phys += random.uniform(20, 35)
            apt_spa += random.uniform(25, 40)
            apt_prob += random.uniform(15, 25)
            domain_scores["MECH"] += random.uniform(25, 45)
            interest_scores["MECH"] += random.uniform(30, 45)
        elif archetype == "AERO":
            phys += random.uniform(25, 40)
            quant += random.uniform(20, 30)
            apt_spa += random.uniform(25, 40)
            domain_scores["AERO"] += random.uniform(25, 45)
            interest_scores["AERO"] += random.uniform(30, 45)
        elif archetype == "ECE":
            quant += random.uniform(15, 30)
            phys += random.uniform(15, 30)
            apt_ana += random.uniform(15, 25)
            domain_scores["ECE"] += random.uniform(25, 45)
            interest_scores["ECE"] += random.uniform(30, 45)
        elif archetype == "EEE":
            quant += random.uniform(20, 35)
            phys += random.uniform(20, 35)
            apt_num += random.uniform(20, 30)
            domain_scores["EEE"] += random.uniform(25, 45)
            interest_scores["EEE"] += random.uniform(30, 45)
        elif archetype == "CIVIL":
            phys += random.uniform(15, 25)
            apt_spa += random.uniform(25, 40)
            apt_ana += random.uniform(15, 25)
            domain_scores["CIVIL"] += random.uniform(25, 45)
            interest_scores["CIVIL"] += random.uniform(30, 45)
        elif archetype == "CHEM":
            phys += random.uniform(10, 20)
            quant += random.uniform(15, 25)
            apt_ana += random.uniform(20, 35)
            domain_scores["CHEM"] += random.uniform(25, 45)
            interest_scores["CHEM"] += random.uniform(30, 45)
        elif archetype in ("BME", "BIOTECH"):
            life += random.uniform(25, 45)
            apt_ana += random.uniform(15, 25)
            domain_scores["BME"] += random.uniform(20, 40)
            domain_scores["BIOTECH"] += random.uniform(20, 40)
            interest_scores["BME"] += random.uniform(25, 45)
            interest_scores["BIOTECH"] += random.uniform(25, 45)

        # Clip all features to [0, 100]
        row = {
            "synthetic_id": f"SYN_{i:05d}",
            "quantitative_index": np.clip(quant, 0, 100),
            "computational_index": np.clip(comp, 0, 100),
            "physical_science_index": np.clip(phys, 0, 100),
            "life_science_index": np.clip(life, 0, 100),
            "apt_numerical": np.clip(apt_num, 0, 100),
            "apt_logical": np.clip(apt_log, 0, 100),
            "apt_analytical": np.clip(apt_ana, 0, 100),
            "apt_pattern": np.clip(apt_pat, 0, 100),
            "apt_spatial": np.clip(apt_spa, 0, 100),
            "apt_problem_solving": np.clip(apt_prob, 0, 100)
        }
        for b in BRANCH_CODES:
            row[f"domain_{b}"] = np.clip(domain_scores[b], 0, 100)
        for b in BRANCH_CODES:
            row[f"interest_{b}"] = np.clip(interest_scores[b], 0, 100)

        row["target_branch"] = archetype
        rows.append(row)

    df = pd.DataFrame(rows)
    return df

if __name__ == "__main__":
    out_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), "data")
    os.makedirs(out_dir, exist_ok=True)
    out_csv = os.path.join(out_dir, "synthetic_students.csv")
    df = generate_synthetic_dataset(1500)
    df.to_csv(out_csv, index=False)
    print(f"Generated {len(df)} synthetic student records saved to: {out_csv}")
