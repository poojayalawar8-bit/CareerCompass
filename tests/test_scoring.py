from services.scoring_engine import ScoringEngine

def test_transparent_scoring_formula(app):
    with app.app_context():
        # Equal inputs of 80 across all 4 components should yield 80.0
        res = ScoringEngine.calculate_branch_suitability(
            branch_code="CSE",
            academic_affinities={"CSE": 80.0},
            category_aptitude_scores={c: 80.0 for c in ["logical", "analytical", "problem_solving", "numerical", "pattern", "spatial"]},
            domain_scores={"CSE": 80.0},
            interest_scores={"CSE": 80.0}
        )
        assert res["final_score"] == 80.0
        assert res["components"]["academic"] == 80.0
        assert res["components"]["aptitude"] == 80.0
        assert res["components"]["domain"] == 80.0
        assert res["components"]["interest"] == 80.0

def test_branch_specific_aptitude_divergence(app):
    with app.app_context():
        # High spatial score (95) vs low logical score (40)
        category_scores = {
            "spatial": 95.0,
            "logical": 40.0,
            "analytical": 50.0,
            "problem_solving": 50.0,
            "numerical": 50.0,
            "pattern": 50.0
        }
        mech_apt = ScoringEngine.compute_branch_aptitude_score("MECH", category_scores)
        cse_apt = ScoringEngine.compute_branch_aptitude_score("CSE", category_scores)

        # Mechanical heavily weights spatial (35%), whereas CSE weights logical (30%) and doesn't heavily weight spatial
        assert mech_apt > cse_apt

def test_cse_specialization_scoring(app):
    with app.app_context():
        specs = ScoringEngine.score_cse_specializations(
            cse_base_score=85.0,
            academic_indices={"computational_index": 90.0},
            aptitude_categories={"logical": 90.0, "pattern": 95.0, "analytical": 85.0, "problem_solving": 85.0, "spatial": 70.0},
            domain_scores={"CYBER": 50.0, "ECE": 50.0, "MECH": 50.0},
            interest_ratings={"ai_systems": 5, "data_analysis": 3, "cyber_security": 2, "software_coding": 4}
        )
        assert len(specs) == 11
        # Top specialization should be AIML due to 5/5 interest and high pattern/math scores
        assert specs[0]["code"] == "AIML"
