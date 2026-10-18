import json
from datetime import datetime, timezone
from database.db import db
from database.models import DomainAssessmentResult

def utc_now():
    return datetime.now(timezone.utc)

class DomainAssessmentService:
    """Delivers introductory, exploratory engineering domain scenarios across all 11 fields."""

    DOMAIN_QUESTIONS = [
        {
            "domain": "CSE",
            "title": "Algorithmic Thinking & Control Flow",
            "primer": "An algorithm is a step-by-step set of instructions. In a loop, an operation repeats until a condition is met.",
            "question": "A loop starts with X = 1. In each step, X is replaced by (X * 2) + 1. What is X after 3 iterations?",
            "options": ["15", "7", "31", "12"],
            "correct": "15",
            "explanation": "Iteration 1: (1*2)+1 = 3. Iteration 2: (3*2)+1 = 7. Iteration 3: (7*2)+1 = 15."
        },
        {
            "domain": "AIML",
            "title": "Pattern Generalization & Learning",
            "primer": "Machine learning systems find decision boundaries that separate data classes based on observed features.",
            "question": "If an email classification model predicts 'Spam' whenever the word 'Prize' appears and the sender is unknown, what is this rule called?",
            "options": ["A Decision Boundary Rule", "A Random Guess", "An Overfitting Glitch", "Data Normalization"],
            "correct": "A Decision Boundary Rule",
            "explanation": "A rule or hyper-plane that partitions the input space based on features is a decision boundary."
        },
        {
            "domain": "DSA",
            "title": "Data Interpretation & Statistics",
            "primer": "Data analytics uses descriptive statistics like mean, median, and variance to summarize datasets.",
            "question": "A website's page load times (in seconds) are: 1, 2, 2, 3, 20. Which metric best represents the experience of most typical visitors?",
            "options": ["Median (2 seconds)", "Mean (5.6 seconds)", "Maximum (20 seconds)", "Variance"],
            "correct": "Median (2 seconds)",
            "explanation": "The median is robust against extreme outliers (like 20s), reflecting the typical user experience."
        },
        {
            "domain": "CYBER",
            "title": "Information Security & Defense",
            "primer": "Confidentiality ensures that only authorized entities can read sensitive data.",
            "question": "To securely transmit confidential messages over an open public Wi-Fi network, which technique should be applied?",
            "options": ["End-to-End Encryption (e.g. TLS/AES)", "Increasing Wi-Fi transmission power", "Hiding the file extension", "Clearing browser history"],
            "correct": "End-to-End Encryption (e.g. TLS/AES)",
            "explanation": "Strong authenticated encryption protects message payloads against eavesdropping and tampering on untrusted networks."
        },
        {
            "domain": "ECE",
            "title": "Circuits & Signal Processing",
            "primer": "Ohm's Law states Voltage (V) = Current (I) * Resistance (R).",
            "question": "A 12V battery is connected across a 4 Ohm resistor. What current flows through the circuit?",
            "options": ["3 Amperes", "48 Amperes", "0.33 Amperes", "8 Amperes"],
            "correct": "3 Amperes",
            "explanation": "Current I = V / R = 12 / 4 = 3 Amperes."
        },
        {
            "domain": "EEE",
            "title": "Power & Energy Systems",
            "primer": "Electrical power is given by Power (Watts) = Voltage (Volts) * Current (Amperes).",
            "question": "An electric vehicle motor draws 50 Amps at 400 Volts. What electrical power is delivered to the motor?",
            "options": ["20,000 Watts (20 kW)", "8 Watts", "450 Watts", "80,000 Watts"],
            "correct": "20,000 Watts (20 kW)",
            "explanation": "Power P = V * I = 400 * 50 = 20,000 W = 20 kW."
        },
        {
            "domain": "MECH",
            "title": "Mechanical Mechanisms & Levers",
            "primer": "In mechanical equilibrium, Torque = Force * Distance from Pivot (Torque = F * d).",
            "question": "A 50N downward force is applied on a lever 2 meters from the fulcrum. To balance it, what force must be applied at a distance of 1 meter on the opposite side?",
            "options": ["100 N", "25 N", "50 N", "200 N"],
            "correct": "100 N",
            "explanation": "Equilibrium: 50 N * 2 m = F2 * 1 m -> F2 = 100 N."
        },
        {
            "domain": "CIVIL",
            "title": "Structural Equilibrium & Geometry",
            "primer": "Triangular truss configurations are inherently stable because their geometry cannot deform without changing member lengths.",
            "question": "Why are structural bridge trusses engineered primarily using triangular interconnected frameworks rather than rectangular ones?",
            "options": ["Triangles are geometrically rigid under tension/compression", "Triangles use less steel than any other shape", "Rectangles cannot hold bolts", "Triangles prevent paint erosion"],
            "correct": "Triangles are geometrically rigid under tension/compression",
            "explanation": "A triangle is geometrically stable under vertex loads; its angles cannot change without changing side lengths."
        },
        {
            "domain": "CHEM",
            "title": "Chemical Mass Balance & Reactions",
            "primer": "Conservation of Mass: In a steady-state continuous reactor, Mass In = Mass Out + Mass Consumed.",
            "question": "If 100 kg/hr of Reactant A enters a continuous reactor and 80 kg/hr of Product B is collected with zero accumulation, what is the unreacted effluent rate?",
            "options": ["20 kg/hr", "180 kg/hr", "80 kg/hr", "0 kg/hr"],
            "correct": "20 kg/hr",
            "explanation": "Total In (100) = Product (80) + Effluent. Effluent = 100 - 80 = 20 kg/hr."
        },
        {
            "domain": "BME_BIOTECH",
            "title": "Biological Systems & Instrumentation",
            "primer": "Biosensors measure biological reactions by generating signals proportional to analyte concentration (like glucose).",
            "question": "An electrochemical glucose monitor measures electrical current produced when glucose oxidase oxidizes blood sugar. What type of sensor is this?",
            "options": ["An Enzymatic Biosensor", "A Hydraulic Strain Gauge", "An Optical Radar", "A Seismic Transducer"],
            "correct": "An Enzymatic Biosensor",
            "explanation": "It couples a biological catalyst (enzyme) to an electrochemical transducer, the definition of an enzymatic biosensor."
        },
        {
            "domain": "AERO",
            "title": "Aerodynamics & Lift Generation",
            "primer": "Bernoulli's Principle: When fluid/air velocity increases over a curved surface, its static pressure decreases.",
            "question": "An airplane wing's upper surface is curved, causing airflow over the top to move faster than the air underneath. What net force does this generate?",
            "options": ["Upward Aerodynamic Lift", "Downward Gravity Spike", "Backward Thrust", "Rotational Vortex Drag only"],
            "correct": "Upward Aerodynamic Lift",
            "explanation": "Lower pressure above the wing and higher pressure below creates a net upward force called lift."
        }
    ]

    @classmethod
    def get_assessment_payload(cls) -> list:
        """Returns domain questions stripped of correct answers for frontend rendering."""
        payload = []
        for idx, q in enumerate(cls.DOMAIN_QUESTIONS):
            payload.append({
                "index": idx,
                "domain": q["domain"],
                "title": q["title"],
                "primer": q["primer"],
                "question": q["question"],
                "options": q["options"]
            })
        return payload

    @classmethod
    def grade_assessment(cls, student_id: int, answers_dict: dict) -> DomainAssessmentResult:
        """Scores domain answers and updates the student's DomainAssessmentResult."""
        domain_scores = {}
        for q in cls.DOMAIN_QUESTIONS:
            key = str(cls.DOMAIN_QUESTIONS.index(q))
            user_choice = answers_dict.get(key, "").strip()
            score = 100.0 if user_choice == q["correct"] else 25.0  # 25% baseline for attempt
            domain_scores[q["domain"]] = score

        # Map combined BME_BIOTECH to separate branch codes
        if "BME_BIOTECH" in domain_scores:
            bme_score = domain_scores["BME_BIOTECH"]
            domain_scores["BME"] = bme_score
            domain_scores["BIOTECH"] = bme_score

        # Identify primary domain interest
        top_domain = max(domain_scores.keys(), key=lambda k: domain_scores[k])

        existing = DomainAssessmentResult.query.filter_by(student_id=student_id).first()
        if existing:
            existing.domain_scores_json = json.dumps(domain_scores)
            existing.primary_domain_interest = top_domain
            res = existing
        else:
            res = DomainAssessmentResult(
                student_id=student_id,
                domain_scores_json=json.dumps(domain_scores),
                primary_domain_interest=top_domain
            )
            db.session.add(res)

        db.session.commit()
        return res
