import json
from database.models import SystemConfig

class ScoringEngine:
    """Transparent hybrid recommendation engine computing explainable multi-component branch suitability scores."""

    DEFAULT_WEIGHTS = {
        "academic": 0.25,
        "aptitude": 0.30,
        "domain": 0.25,
        "interest": 0.20
    }

    # Branch-specific category weighting for general aptitude
    BRANCH_APTITUDE_WEIGHTS = {
        "CSE": {"logical": 0.30, "problem_solving": 0.25, "analytical": 0.25, "numerical": 0.10, "pattern": 0.10},
        "IT": {"logical": 0.30, "problem_solving": 0.25, "analytical": 0.25, "numerical": 0.20},
        "ECE": {"analytical": 0.25, "numerical": 0.25, "problem_solving": 0.25, "spatial": 0.15, "pattern": 0.10},
        "EEE": {"numerical": 0.35, "analytical": 0.25, "problem_solving": 0.25, "spatial": 0.15},
        "MECH": {"spatial": 0.35, "problem_solving": 0.25, "numerical": 0.25, "analytical": 0.15},
        "CIVIL": {"spatial": 0.35, "analytical": 0.25, "numerical": 0.25, "problem_solving": 0.15},
        "CHEM": {"analytical": 0.35, "numerical": 0.30, "problem_solving": 0.25, "pattern": 0.10},
        "AERO": {"spatial": 0.30, "numerical": 0.30, "analytical": 0.25, "problem_solving": 0.15},
        "BME": {"analytical": 0.30, "problem_solving": 0.25, "logical": 0.25, "numerical": 0.20},
        "BIOTECH": {"analytical": 0.35, "logical": 0.25, "pattern": 0.20, "problem_solving": 0.20}
    }

    # Domain assessment code mappings to branches
    BRANCH_DOMAIN_MAP = {
        "CSE": "CSE",
        "IT": "CSE",
        "ECE": "ECE",
        "EEE": "EEE",
        "MECH": "MECH",
        "CIVIL": "CIVIL",
        "CHEM": "CHEM",
        "AERO": "AERO",
        "BME": "BME",
        "BIOTECH": "BIOTECH"
    }

    @classmethod
    def get_configured_weights(cls) -> dict:
        """Retrieves active scoring weights from database configuration or defaults."""
        cfg = SystemConfig.query.filter_by(key="scoring_weights").first()
        if cfg:
            try:
                weights = json.loads(cfg.value_json)
                # Verify weights sum approximately to 1.0
                total = sum(weights.values())
                if 0.99 <= total <= 1.01:
                    return weights
            except Exception:
                pass
        return cls.DEFAULT_WEIGHTS

    @classmethod
    def compute_branch_aptitude_score(cls, branch_code: str, category_scores: dict) -> float:
        """Computes tailored aptitude contribution for a specific branch based on required cognitive skills."""
        weights = cls.BRANCH_APTITUDE_WEIGHTS.get(branch_code, {c: 1.0/6.0 for c in category_scores})
        score = 0.0
        for cat, w in weights.items():
            score += category_scores.get(cat, 50.0) * w
        return round(score, 1)

    @classmethod
    def calculate_branch_suitability(
        cls,
        branch_code: str,
        academic_affinities: dict,
        category_aptitude_scores: dict,
        domain_scores: dict,
        interest_scores: dict
    ) -> dict:
        """Calculates a transparent 0-100 suitability score with component-level attribution."""
        weights = cls.get_configured_weights()

        academic_comp = academic_affinities.get(branch_code, 50.0)
        aptitude_comp = cls.compute_branch_aptitude_score(branch_code, category_aptitude_scores)
        
        domain_key = cls.BRANCH_DOMAIN_MAP.get(branch_code, branch_code)
        domain_comp = domain_scores.get(domain_key, domain_scores.get("CSE", 50.0))
        
        interest_comp = interest_scores.get(branch_code, 50.0)

        # Weighted composite calculation
        w_acad = weights["academic"]
        w_apt = weights["aptitude"]
        w_dom = weights["domain"]
        w_int = weights["interest"]

        final_score = round(
            (w_acad * academic_comp) +
            (w_apt * aptitude_comp) +
            (w_dom * domain_comp) +
            (w_int * interest_comp),
            1
        )
        final_score = min(100.0, max(0.0, final_score))

        return {
            "branch_code": branch_code,
            "final_score": final_score,
            "components": {
                "academic": round(academic_comp, 1),
                "aptitude": round(aptitude_comp, 1),
                "domain": round(domain_comp, 1),
                "interest": round(interest_comp, 1)
            },
            "weighted_contributions": {
                "academic": round(w_acad * academic_comp, 1),
                "aptitude": round(w_apt * aptitude_comp, 1),
                "domain": round(w_dom * domain_comp, 1),
                "interest": round(w_int * interest_comp, 1)
            }
        }

    @classmethod
    def score_all_branches(
        cls,
        academic_affinities: dict,
        category_aptitude_scores: dict,
        domain_scores: dict,
        interest_scores: dict
    ) -> list:
        """Scores and ranks all 10 engineering branches."""
        branches = ["CSE", "ECE", "EEE", "MECH", "CIVIL", "CHEM", "AERO", "BME", "BIOTECH", "IT"]
        results = []
        for b in branches:
            res = cls.calculate_branch_suitability(
                b, academic_affinities, category_aptitude_scores, domain_scores, interest_scores
            )
            results.append(res)
        
        # Sort descending by final suitability score
        results.sort(key=lambda x: x["final_score"], reverse=True)
        return results

    @classmethod
    def score_cse_specializations(
        cls,
        cse_base_score: float,
        academic_indices: dict,
        aptitude_categories: dict,
        domain_scores: dict,
        interest_ratings: dict
    ) -> list:
        """Ranks 11 CSE Specializations based on mathematical, algorithmic, and domain sub-specialty signals."""
        math_strength = academic_indices.get("computational_index", 50.0)
        logical_apt = aptitude_categories.get("logical", 50.0)
        pattern_apt = aptitude_categories.get("pattern", 50.0)
        problem_apt = aptitude_categories.get("problem_solving", 50.0)
        analytical_apt = aptitude_categories.get("analytical", 50.0)
        spatial_apt = aptitude_categories.get("spatial", 50.0)

        # Raw interest ratings (1 to 5)
        ai_int = ((interest_ratings.get("ai_systems", 3) - 1) / 4.0) * 100.0
        data_int = ((interest_ratings.get("data_analysis", 3) - 1) / 4.0) * 100.0
        cyber_int = ((interest_ratings.get("cyber_security", 3) - 1) / 4.0) * 100.0
        sw_int = ((interest_ratings.get("software_coding", 3) - 1) / 4.0) * 100.0
        cloud_int = ((interest_ratings.get("clouds_networking", 3) - 1) / 4.0) * 100.0
        iot_int = ((interest_ratings.get("circuits_chips", 3) - 1) / 4.0) * 100.0
        mech_int = ((interest_ratings.get("machines_robotics", 3) - 1) / 4.0) * 100.0

        specs = [
            {
                "code": "AIML",
                "name": "Artificial Intelligence and Machine Learning",
                "score": round(0.35 * cse_base_score + 0.35 * ai_int + 0.15 * math_strength + 0.15 * pattern_apt, 1)
            },
            {
                "code": "DSA",
                "name": "Data Science and Analytics",
                "score": round(0.35 * cse_base_score + 0.35 * data_int + 0.15 * analytical_apt + 0.15 * math_strength, 1)
            },
            {
                "code": "CYBER",
                "name": "Cybersecurity and Information Assurance",
                "score": round(0.35 * cse_base_score + 0.35 * cyber_int + 0.15 * logical_apt + 0.15 * domain_scores.get("CYBER", 50.0), 1)
            },
            {
                "code": "SE",
                "name": "Software Engineering & Architecture",
                "score": round(0.40 * cse_base_score + 0.30 * sw_int + 0.15 * problem_apt + 0.15 * logical_apt, 1)
            },
            {
                "code": "CLOUD",
                "name": "Cloud Computing and Virtualization",
                "score": round(0.40 * cse_base_score + 0.35 * cloud_int + 0.15 * logical_apt + 0.10 * analytical_apt, 1)
            },
            {
                "code": "IOT",
                "name": "Internet of Things (IoT)",
                "score": round(0.35 * cse_base_score + 0.30 * iot_int + 0.20 * domain_scores.get("ECE", 50.0) + 0.15 * problem_apt, 1)
            },
            {
                "code": "NETWORKS",
                "name": "Computer Networks and Distributed Systems",
                "score": round(0.40 * cse_base_score + 0.30 * cloud_int + 0.15 * logical_apt + 0.15 * problem_apt, 1)
            },
            {
                "code": "BLOCKCHAIN",
                "name": "Blockchain Technology and Decentralized Systems",
                "score": round(0.35 * cse_base_score + 0.25 * cyber_int + 0.20 * math_strength + 0.20 * logical_apt, 1)
            },
            {
                "code": "CV",
                "name": "Computer Vision",
                "score": round(0.35 * cse_base_score + 0.25 * ai_int + 0.20 * spatial_apt + 0.20 * pattern_apt, 1)
            },
            {
                "code": "NLP",
                "name": "Natural Language Processing",
                "score": round(0.35 * cse_base_score + 0.25 * ai_int + 0.20 * analytical_apt + 0.20 * pattern_apt, 1)
            },
            {
                "code": "ROBOTICS",
                "name": "Robotics and Intelligent Systems",
                "score": round(0.35 * cse_base_score + 0.25 * mech_int + 0.20 * spatial_apt + 0.20 * domain_scores.get("MECH", 50.0), 1)
            }
        ]

        specs.sort(key=lambda s: s["score"], reverse=True)
        return specs
