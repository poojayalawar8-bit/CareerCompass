class AcademicAnalyzer:
    """Analyzes Class 10 and 12 academic performance with subject-level strength extraction.
    
    Normalizes marks and computes quantitative, computational, and science affinity indices.
    """

    BOARD_SCALING_FACTORS = {
        "CBSE": 1.0,
        "ICSE": 1.0,
        "State Board": 1.0,
        "IB": 1.0,
        "Cambridge": 1.0,
        "Other": 1.0
    }

    @classmethod
    def analyze_record(cls, record) -> dict:
        """Processes an AcademicRecord and produces normalized subject strengths and branch affinities."""
        if not record:
            return {
                "overall_academic_score": 0.0,
                "strengths": [],
                "indices": {},
                "branch_affinities": {},
                "disclaimer": cls.get_disclaimer()
            }

        scale = cls.BOARD_SCALING_FACTORS.get(record.board, 1.0)

        math = min(100.0, max(0.0, (record.class12_math or 0.0) * scale))
        physics = min(100.0, max(0.0, (record.class12_physics or 0.0) * scale))
        chemistry = min(100.0, max(0.0, (record.class12_chemistry or 0.0) * scale))
        biology = min(100.0, max(0.0, (record.class12_biology or 0.0) * scale))
        cs = min(100.0, max(0.0, (record.class12_cs or 0.0) * scale))
        overall = min(100.0, max(0.0, (record.class12_overall or 0.0) * scale))

        # Core indices
        quantitative_index = (0.6 * math) + (0.4 * physics)
        computational_index = (0.5 * math) + (0.5 * cs) if cs > 0 else math
        physical_science_index = (0.5 * physics) + (0.5 * chemistry)
        life_science_index = (0.5 * chemistry) + (0.5 * biology) if biology > 0 else chemistry * 0.7

        # Overall composite academic score (0 to 100)
        overall_academic_score = round(
            (0.3 * overall) + (0.35 * math) + (0.25 * physics) + (0.1 * chemistry), 1
        )

        # Strengths detection
        strengths = []
        if math >= 85:
            strengths.append("Exceptional Mathematical & Algorithmic Foundation")
        elif math >= 75:
            strengths.append("Solid Analytical & Calculus Aptitude")

        if physics >= 85:
            strengths.append("High Mechanics & Electromagnetism Mastery")
        elif physics >= 75:
            strengths.append("Strong Classical Physics Intuition")

        if cs >= 85:
            strengths.append("Advanced Computational & Coding Fluency")

        if chemistry >= 85:
            strengths.append("Deep Molecular & Reaction Kinetics Knowledge")

        if biology >= 80:
            strengths.append("Strong Cellular & Biosystem Understanding")

        # Academic branch suitability affinities (0 to 100)
        affinities = {
            "CSE": round((0.45 * computational_index) + (0.35 * quantitative_index) + (0.2 * overall), 1),
            "IT": round((0.45 * computational_index) + (0.35 * quantitative_index) + (0.2 * overall), 1),
            "ECE": round((0.45 * quantitative_index) + (0.35 * physical_science_index) + (0.2 * overall), 1),
            "EEE": round((0.5 * quantitative_index) + (0.3 * physics) + (0.2 * overall), 1),
            "MECH": round((0.45 * physics) + (0.35 * math) + (0.2 * overall), 1),
            "CIVIL": round((0.4 * physics) + (0.4 * math) + (0.2 * overall), 1),
            "CHEM": round((0.5 * chemistry) + (0.3 * math) + (0.2 * physics), 1),
            "AERO": round((0.5 * physics) + (0.35 * math) + (0.15 * overall), 1),
            "BME": round((0.35 * life_science_index) + (0.35 * physics) + (0.3 * math), 1),
            "BIOTECH": round((0.55 * life_science_index) + (0.25 * chemistry) + (0.2 * math), 1),
        }

        return {
            "overall_academic_score": overall_academic_score,
            "strengths": strengths,
            "indices": {
                "quantitative_index": round(quantitative_index, 1),
                "computational_index": round(computational_index, 1),
                "physical_science_index": round(physical_science_index, 1),
                "life_science_index": round(life_science_index, 1)
            },
            "branch_affinities": affinities,
            "disclaimer": cls.get_disclaimer()
        }

    @staticmethod
    def get_disclaimer() -> str:
        return (
            "Academic suitability is an exploratory indicator derived from subject strengths and "
            "does not guarantee university admission, seat cutoffs, or entrance examination ranking."
        )
