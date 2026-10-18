from security.input_validation import InputValidator
from services.academic_analyzer import AcademicAnalyzer

class DummyRecord:
    def __init__(self, board="CBSE", c10=90.0, math=95.0, phys=90.0, chem=85.0, bio=0.0, cs=98.0, overall=92.0):
        self.board = board
        self.class10_percentage = c10
        self.class12_math = math
        self.class12_physics = phys
        self.class12_chemistry = chem
        self.class12_biology = bio
        self.class12_cs = cs
        self.class12_overall = overall

def test_mark_validation():
    valid, val, _ = InputValidator.validate_mark(95.5)
    assert valid
    assert val == 95.5

    v_high, _, err = InputValidator.validate_mark(105)
    assert not v_high
    assert "between 0 and 100" in err

    v_neg, _, _ = InputValidator.validate_mark(-5)
    assert not v_neg

    v_str, _, _ = InputValidator.validate_mark("NotANumber")
    assert not v_str

def test_academic_analyzer_indices_and_affinities():
    rec = DummyRecord(math=96.0, phys=90.0, chem=80.0, cs=98.0, overall=92.0)
    analysis = AcademicAnalyzer.analyze_record(rec)

    indices = analysis["indices"]
    # Computational index should be high (Math + CS average = 97.0)
    assert indices["computational_index"] == 97.0
    # Quantitative index (0.6*96 + 0.4*90 = 57.6 + 36.0 = 93.6)
    assert indices["quantitative_index"] == 93.6

    affinities = analysis["branch_affinities"]
    # CSE affinity should be higher than Civil or Chemical
    assert affinities["CSE"] > affinities["CIVIL"]
    assert affinities["CSE"] > affinities["CHEM"]
    assert "Exceptional Mathematical & Algorithmic Foundation" in analysis["strengths"]
