import json
from datetime import datetime, timezone
from database.db import db
from database.models import InterestProfile

def utc_now():
    return datetime.now(timezone.utc)

class InterestProfiler:
    """Manages student interest questionnaire, multi-field preferences, and dimensional scoring."""

    INTEREST_CATEGORIES = [
        {
            "id": "software_coding",
            "name": "Software Development & Coding",
            "branch_target": "CSE",
            "description": "Building computer programs, web applications, algorithms, and solving abstract logic puzzles."
        },
        {
            "id": "ai_systems",
            "name": "Artificial Intelligence & Smart Systems",
            "branch_target": "AIML",
            "description": "Exploring neural networks, automated recommendation engines, computer vision, and autonomous agents."
        },
        {
            "id": "data_analysis",
            "name": "Data Analytics & Statistics",
            "branch_target": "DSA",
            "description": "Uncovering trends in large data sets, statistical forecasting, and designing visual dashboards."
        },
        {
            "id": "cyber_security",
            "name": "Cybersecurity & Digital Defense",
            "branch_target": "CYBER",
            "description": "Ethical hacking, privacy engineering, protecting communications, and defending systems against intrusions."
        },
        {
            "id": "circuits_chips",
            "name": "Electronics & Microchips",
            "branch_target": "ECE",
            "description": "Designing circuit boards, microcontrollers, embedded hardware, and wireless communication links."
        },
        {
            "id": "energy_power",
            "name": "Electrical Energy & Clean Power",
            "branch_target": "EEE",
            "description": "Electric vehicles, solar/wind renewable grids, high-voltage equipment, and industrial motors."
        },
        {
            "id": "machines_robotics",
            "name": "Machines, Mechanisms & Robotics",
            "branch_target": "MECH",
            "description": "Designing 3D mechanical components, engine dynamics, thermal systems, and physical robotic arms."
        },
        {
            "id": "structures_cities",
            "name": "Infrastructure & Architecture",
            "branch_target": "CIVIL",
            "description": "Planning skyscrapers, bridges, sustainable smart cities, environmental water works, and highways."
        },
        {
            "id": "materials_chem",
            "name": "Chemistry & Advanced Materials",
            "branch_target": "CHEM",
            "description": "Developing polymers, pharmaceuticals, clean chemical processing, and nano-materials."
        },
        {
            "id": "biotech_healthcare",
            "name": "Biology & Medical Devices",
            "branch_target": "BME_BIOTECH",
            "description": "Genetic engineering, biomedical implants, prosthetic limbs, and healthcare biotechnology."
        },
        {
            "id": "clouds_networking",
            "name": "Cloud Systems & Internet Infrastructure",
            "branch_target": "IT_CLOUD",
            "description": "Managing servers, internet protocols, cloud computing platforms, and distributed systems."
        }
    ]

    WORK_PREFERENCES = [
        {"id": "software_vs_hardware", "label": "Software & Code vs Hardware & Physical Devices", "options": ["Pure Software", "Mostly Software", "Balanced", "Mostly Hardware", "Pure Hardware"]},
        {"id": "practical_vs_research", "label": "Hands-on Practical Building vs Theoretical Research", "options": ["Practical Building", "Balanced", "Theoretical & Scientific Research"]},
        {"id": "creative_vs_analytical", "label": "Creative UI/Design vs Deep Mathematical Logic", "options": ["Design & User Experience", "Balanced", "Mathematical & Analytical Logic"]}
    ]

    @classmethod
    def get_questionnaire_schema(cls) -> dict:
        """Returns categories and work style preference dimensions for the survey."""
        return {
            "categories": cls.INTEREST_CATEGORIES,
            "work_preferences": cls.WORK_PREFERENCES
        }

    @classmethod
    def process_and_save_profile(
        cls,
        student_id: int,
        ratings: dict,
        preferences: dict
    ) -> InterestProfile:
        """Saves student interest ratings (1 to 5) and computes normalized branch interest scores (0-100)."""
        clean_ratings = {}
        for cat in cls.INTEREST_CATEGORIES:
            cid = cat["id"]
            val = ratings.get(cid, 3)
            try:
                val_int = max(1, min(5, int(val)))
            except (ValueError, TypeError):
                val_int = 3
            clean_ratings[cid] = val_int

        # Generate summary notes
        top_interests = sorted(clean_ratings.items(), key=lambda x: x[1], reverse=True)[:3]
        top_names = []
        for tid, r in top_interests:
            match = next((c["name"] for c in cls.INTEREST_CATEGORIES if c["id"] == tid), tid)
            top_names.append(f"{match} ({r}/5)")
        summary = "Primary student interests: " + ", ".join(top_names)

        existing = InterestProfile.query.filter_by(student_id=student_id).first()
        if existing:
            existing.ratings_json = json.dumps(clean_ratings)
            existing.preferences_json = json.dumps(preferences)
            existing.summary_notes = summary
            profile = existing
        else:
            profile = InterestProfile(
                student_id=student_id,
                ratings_json=json.dumps(clean_ratings),
                preferences_json=json.dumps(preferences),
                summary_notes=summary
            )
            db.session.add(profile)

        db.session.commit()
        return profile

    @classmethod
    def compute_branch_interest_scores(cls, interest_profile: InterestProfile) -> dict:
        """Maps 1-5 ratings into 0-100 normalized interest scores for each of the 10 branches."""
        if not interest_profile:
            return {b: 50.0 for b in ["CSE", "ECE", "EEE", "MECH", "CIVIL", "CHEM", "AERO", "BME", "BIOTECH", "IT"]}

        ratings = interest_profile.get_ratings()

        def r_to_100(key, default=3):
            val = ratings.get(key, default)
            return ((val - 1) / 4.0) * 100.0

        scores = {
            "CSE": round((0.6 * r_to_100("software_coding") + 0.4 * r_to_100("ai_systems")), 1),
            "IT": round((0.5 * r_to_100("clouds_networking") + 0.5 * r_to_100("software_coding")), 1),
            "ECE": round((0.7 * r_to_100("circuits_chips") + 0.3 * r_to_100("energy_power")), 1),
            "EEE": round((0.7 * r_to_100("energy_power") + 0.3 * r_to_100("circuits_chips")), 1),
            "MECH": round((0.7 * r_to_100("machines_robotics") + 0.3 * r_to_100("structures_cities")), 1),
            "CIVIL": round((0.8 * r_to_100("structures_cities") + 0.2 * r_to_100("machines_robotics")), 1),
            "CHEM": round((0.85 * r_to_100("materials_chem") + 0.15 * r_to_100("biotech_healthcare")), 1),
            "AERO": round((0.6 * r_to_100("machines_robotics") + 0.4 * r_to_100("circuits_chips")), 1),
            "BME": round((0.6 * r_to_100("biotech_healthcare") + 0.4 * r_to_100("circuits_chips")), 1),
            "BIOTECH": round((0.85 * r_to_100("biotech_healthcare") + 0.15 * r_to_100("materials_chem")), 1)
        }
        return scores
