class ExplainabilityService:
    """Generates human-understandable explanations for branch and specialization recommendations."""

    BRANCH_KEY_TRAITS = {
        "CSE": {
            "key_drivers": ["Algorithmic Problem Solving", "Discrete Mathematics", "Software Logic"],
            "why_matched": "Strong affinity for computational thinking, high performance in mathematics/CS, and aptitude for systematic problem solving."
        },
        "IT": {
            "key_drivers": ["Enterprise Systems", "Cloud Services", "Network Architectures"],
            "why_matched": "Balanced alignment with applied computing, networking concepts, and enterprise software platforms."
        },
        "ECE": {
            "key_drivers": ["Circuit Design", "Signal Processing", "Microcontrollers"],
            "why_matched": "Solid analytical and physics foundation combined with curiosity about embedded hardware and communications."
        },
        "EEE": {
            "key_drivers": ["Electrical Power", "Electromagnetism", "Control Systems"],
            "why_matched": "Strong performance in electromagnetism physics, high numerical aptitude, and interest in power/energy systems."
        },
        "MECH": {
            "key_drivers": ["Spatial Mechanics", "Thermodynamics", "Physical Dynamics"],
            "why_matched": "High spatial visualization aptitude, strong physics intuition, and desire to design mechanical machinery."
        },
        "CIVIL": {
            "key_drivers": ["Structural Equilibrium", "Spatial Geometry", "Built Environment"],
            "why_matched": "Strong spatial reasoning, geometric modeling aptitude, and interest in infrastructure and structural design."
        },
        "CHEM": {
            "key_drivers": ["Molecular Thermodynamics", "Reaction Engineering", "Mass Balance"],
            "why_matched": "Strong chemistry mastery, analytical problem solving, and enthusiasm for chemical transformations."
        },
        "AERO": {
            "key_drivers": ["Aerodynamics", "Flight Propulsion", "Spatial Dynamics"],
            "why_matched": "Top-tier physics scores, high spatial aptitude, and enthusiasm for flight mechanics and aerospace vehicles."
        },
        "BME": {
            "key_drivers": ["Biomedical Instrumentation", "Biomechanics", "Biosignals"],
            "why_matched": "Unique interdisciplinary intersection of biology, medical sensors, and physical engineering principles."
        },
        "BIOTECH": {
            "key_drivers": ["Cellular Bioprocessing", "Genetic Engineering", "Bioinformatics"],
            "why_matched": "Exceptional biological sciences strength combined with quantitative problem solving and interest in living technologies."
        }
    }

    @classmethod
    def generate_branch_explanation(
        cls,
        branch_code: str,
        score_data: dict,
        academic_data: dict,
        aptitude_scores: dict
    ) -> dict:
        """Constructs narrative reasons, strengths, and exploration tips for a recommended branch."""
        traits = cls.BRANCH_KEY_TRAITS.get(branch_code, {
            "key_drivers": ["Engineering Problem Solving"],
            "why_matched": "Balanced multidimensional aptitude and academic preparation."
        })

        components = score_data.get("components", {})
        acad_comp = components.get("academic", 50.0)
        apt_comp = components.get("aptitude", 50.0)
        dom_comp = components.get("domain", 50.0)
        int_comp = components.get("interest", 50.0)

        # Identify strongest contributing factor
        factors = [
            ("Academic Preparation", acad_comp),
            ("Aptitude Profile", apt_comp),
            ("Domain Assessment", dom_comp),
            ("Interest Alignment", int_comp)
        ]
        factors.sort(key=lambda f: f[1], reverse=True)
        primary_factor = factors[0][0]

        reasons = [
            traits["why_matched"],
            f"Primary positive driver: {primary_factor} (Score: {factors[0][1]}/100).",
            f"Component breakdown: Academic: {acad_comp} | Aptitude: {apt_comp} | Domain: {dom_comp} | Interest: {int_comp}."
        ]

        # Top cognitive strength
        top_apt_cat = max(aptitude_scores.keys(), key=lambda c: aptitude_scores[c]) if aptitude_scores else "analytical"
        reasons.append(f"Cognitive synergy: Your high rating in {top_apt_cat.replace('_', ' ').title()} directly aligns with this branch.")

        return {
            "branch_code": branch_code,
            "suitability_score": score_data.get("final_score", 50.0),
            "primary_driver": primary_factor,
            "key_drivers": traits["key_drivers"],
            "narrative_reasons": reasons,
            "disclaimer": (
                "This recommendation is generated transparently from your verified academic records, "
                "adaptive aptitude performance, domain tests, and stated interests. It serves as an exploratory "
                "educational guide and does not guarantee professional success or university admission."
            )
        }
