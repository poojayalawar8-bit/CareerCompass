import json
from services.scoring_engine import ScoringEngine
from services.academic_analyzer import AcademicAnalyzer
from services.interest_profiler import InterestProfiler

class SyntheticStudent:
    def __init__(self, name, board, math, phys, chem, bio, cs, overall, apt_dict, domain_dict, interest_ratings):
        self.name = name
        self.board = board
        self.class10_percentage = 90.0
        self.class12_math = math
        self.class12_physics = phys
        self.class12_chemistry = chem
        self.class12_biology = bio
        self.class12_cs = cs
        self.class12_overall = overall
        self.apt_dict = apt_dict
        self.domain_dict = domain_dict
        self.interest_ratings = interest_ratings

class DummyInterestProfile:
    def __init__(self, ratings):
        self.ratings = ratings
    def get_ratings(self):
        return self.ratings

def test_distinct_student_profiles_produce_divergent_recommendations(app):
    with app.app_context():
        # Profile 1: Computer Science & Algorithmic Prodigy
        student_alpha = SyntheticStudent(
            name="Alpha (CS Focus)",
            board="CBSE",
            math=98.0, phys=90.0, chem=80.0, bio=0.0, cs=99.0, overall=94.0,
            apt_dict={"logical": 98.0, "problem_solving": 95.0, "analytical": 90.0, "numerical": 85.0, "pattern": 90.0, "spatial": 50.0},
            domain_dict={"CSE": 100.0, "ECE": 60.0, "MECH": 30.0, "CIVIL": 30.0, "CHEM": 30.0, "AERO": 40.0, "BME": 30.0, "BIOTECH": 30.0},
            interest_ratings={"software_coding": 5, "ai_systems": 5, "machines_robotics": 2, "materials_chem": 1, "biotech_healthcare": 1, "structures_cities": 1}
        )

        # Profile 2: Mechanical & Aerodynamics Thinker
        student_beta = SyntheticStudent(
            name="Beta (Mechanical Focus)",
            board="CBSE",
            math=90.0, phys=98.0, chem=82.0, bio=0.0, cs=40.0, overall=91.0,
            apt_dict={"spatial": 98.0, "problem_solving": 90.0, "numerical": 88.0, "analytical": 80.0, "logical": 60.0, "pattern": 70.0},
            domain_dict={"MECH": 100.0, "AERO": 95.0, "CSE": 40.0, "ECE": 50.0, "CIVIL": 60.0, "CHEM": 40.0, "BME": 30.0, "BIOTECH": 20.0},
            interest_ratings={"machines_robotics": 5, "software_coding": 2, "ai_systems": 2, "materials_chem": 2, "biotech_healthcare": 1, "structures_cities": 4}
        )

        # Profile 3: Biotechnology & Life Sciences Innovator
        student_gamma = SyntheticStudent(
            name="Gamma (Biotech Focus)",
            board="ICSE",
            math=82.0, phys=84.0, chem=96.0, bio=98.0, cs=0.0, overall=93.0,
            apt_dict={"analytical": 95.0, "logical": 85.0, "pattern": 85.0, "problem_solving": 80.0, "numerical": 75.0, "spatial": 55.0},
            domain_dict={"BIOTECH": 100.0, "BME": 95.0, "CHEM": 85.0, "CSE": 30.0, "MECH": 20.0, "ECE": 20.0, "CIVIL": 20.0, "AERO": 20.0},
            interest_ratings={"biotech_healthcare": 5, "materials_chem": 4, "software_coding": 1, "machines_robotics": 1, "structures_cities": 1}
        )

        def score_student(s):
            acad = AcademicAnalyzer.analyze_record(s)
            interests = InterestProfiler.compute_branch_interest_scores(DummyInterestProfile(s.interest_ratings))
            ranked = ScoringEngine.score_all_branches(
                academic_affinities=acad["branch_affinities"],
                category_aptitude_scores=s.apt_dict,
                domain_scores=s.domain_dict,
                interest_scores=interests
            )
            return ranked

        ranked_alpha = score_student(student_alpha)
        ranked_beta = score_student(student_beta)
        ranked_gamma = score_student(student_gamma)

        # Verify Student Alpha's top branch is CSE
        assert ranked_alpha[0]["branch_code"] in ("CSE", "IT")
        assert ranked_alpha[0]["final_score"] > 80.0

        # Verify Student Beta's top branch is MECH or AERO
        assert ranked_beta[0]["branch_code"] in ("MECH", "AERO")
        assert ranked_beta[0]["final_score"] > 80.0

        # Verify Student Gamma's top branch is BIOTECH or BME
        assert ranked_gamma[0]["branch_code"] in ("BIOTECH", "BME")
        assert ranked_gamma[0]["final_score"] > 80.0

        # Confirm that recommendations are strictly derived from diverse student inputs
        assert ranked_alpha[0]["branch_code"] != ranked_beta[0]["branch_code"]
        assert ranked_beta[0]["branch_code"] != ranked_gamma[0]["branch_code"]
