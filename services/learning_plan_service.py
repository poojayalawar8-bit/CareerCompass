"""
CareerCompass Learning Plan Service
Provides structured 4-week actionable learning curricula, milestones, and progress tracking
for recommended engineering branches and career paths.
"""

import json
from datetime import datetime, timezone
from database.db import db
from database.models import LearningRoadmap, RoadmapProgress, ActivityLog

def utc_now():
    return datetime.now(timezone.utc)

class LearningPlanService:
    """Service for managing modular 4-week structured career readiness learning plans."""

    PLAN_TEMPLATES = {
        "CSE": {
            "title": "4-Week Software & AI Engineering Readiness Plan",
            "weeks": [
                {
                    "week": 1,
                    "title": "Week 1: Python & Algorithmic Fundamentals",
                    "milestones": [
                        "Configure Python 3 development environment & version control (Git)",
                        "Master data structures: lists, dictionaries, tuples, and sets",
                        "Solve 5 introductory algorithmic challenges on LeetCode / HackerRank"
                    ],
                    "resources": ["CS50 Introduction to Computer Science", "Automate the Boring Stuff with Python"]
                },
                {
                    "week": 2,
                    "title": "Week 2: Problem Solving & Object-Oriented Design",
                    "milestones": [
                        "Implement linear and binary search algorithms with Big-O complexity analysis",
                        "Build object-oriented modules with classes, encapsulation, and unit tests",
                        "Implement fundamental stack, queue, and recursion patterns"
                    ],
                    "resources": ["NeetCode Beginner DSA Roadmap", "Visualgo.net Interactive Visualizer"]
                },
                {
                    "week": 3,
                    "title": "Week 3: Machine Learning & Web Service Basics",
                    "milestones": [
                        "Understand client-server architecture, JSON APIs, and HTTP methods",
                        "Explore NumPy, Pandas, and Scikit-Learn data science pipelines",
                        "Train an introductory supervised classification model on a real dataset"
                    ],
                    "resources": ["Scikit-Learn Official User Guide", "Flask & FastAPI Microservices Guide"]
                },
                {
                    "week": 4,
                    "title": "Week 4: Mini Project & Technical Showcase",
                    "milestones": [
                        "Build an end-to-end full-stack or data-driven CLI / web application",
                        "Write clear documentation, test cases, and publish repository to GitHub",
                        "Conduct self-assessment review and prepare technical portfolio showcase"
                    ],
                    "resources": ["GitHub Guides: Open Source Best Practices", "The Missing Semester of Your CS Education (MIT)"]
                }
            ]
        },
        "ECE": {
            "title": "4-Week Embedded Systems & Electronics Readiness Plan",
            "weeks": [
                {
                    "week": 1,
                    "title": "Week 1: Circuit Foundations & Simulation",
                    "milestones": [
                        "Simulate basic DC/AC circuits on Tinkercad Circuits or Falstad",
                        "Verify Ohm's Law and Kirchhoff's Laws with resistors, capacitors, and diodes",
                        "Analyze RC charging and discharging waveforms"
                    ],
                    "resources": ["Falstad Circuit Simulator", "All About Circuits Vol I"]
                },
                {
                    "week": 2,
                    "title": "Week 2: Problem Solving & Microcontrollers",
                    "milestones": [
                        "Understand logic gates (AND, OR, NOT, XOR) and truth tables",
                        "Simulate an Arduino or ESP32 circuit on Wokwi.com",
                        "Write embedded C code controlling PWM timers and digital I/O"
                    ],
                    "resources": ["Wokwi ESP32/Arduino Online Simulator", "Arduino Getting Started Guide"]
                },
                {
                    "week": 3,
                    "title": "Week 3: Sensors, Communications & Signal Processing",
                    "milestones": [
                        "Interface ultrasonic, analog temperature, and light sensors",
                        "Learn Analog-to-Digital Conversion (ADC) sampling rates and resolution",
                        "Transmit serial telemetry packets over UART / I2C"
                    ],
                    "resources": ["SparkFun Electronics Tutorials", "NPTEL Digital Electronic Circuits"]
                },
                {
                    "week": 4,
                    "title": "Week 4: Mini Project & Embedded Prototype",
                    "milestones": [
                        "Design an automated smart monitor or alarm system in simulation",
                        "Export clean schematics and firmware repository",
                        "Complete reflection on hardware-firmware integration"
                    ],
                    "resources": ["Instructables Electronics", "Hackaday Hardware Projects"]
                }
            ]
        },
        "MECH": {
            "title": "4-Week Mechanical Engineering & CAD Readiness Plan",
            "weeks": [
                {
                    "week": 1,
                    "title": "Week 1: 3D CAD Modeling Fundamentals",
                    "milestones": [
                        "Set up Autodesk Fusion 360 or Onshape student license",
                        "Complete 2D parametric sketching and 3D extrusion exercises",
                        "Model a standard spur gear with geometric tolerances"
                    ],
                    "resources": ["Fusion 360 Official Tutorials", "LearnEngineering CAD Series"]
                },
                {
                    "week": 2,
                    "title": "Week 2: Kinematics & Applied Mechanics",
                    "milestones": [
                        "Construct Free Body Diagrams for static force balance",
                        "Simulate a 4-bar planar mechanism using kinematics tools",
                        "Calculate mechanical advantage and gear reduction ratios"
                    ],
                    "resources": ["MIT OCW Dynamics I", "PhET Interactive Physics"]
                },
                {
                    "week": 3,
                    "title": "Week 3: Thermodynamics & Materials Science",
                    "milestones": [
                        "Study the First & Second Laws of Thermodynamics and heat engines",
                        "Compare electric vehicle motor efficiency versus ICE powertrains",
                        "Simulate thermal heat dissipation across an aluminum cooling fin"
                    ],
                    "resources": ["SimScale CFD/FEA Academy", "NPTEL Applied Thermodynamics"]
                },
                {
                    "week": 4,
                    "title": "Week 4: Mini Project & Physical Prototype Design",
                    "milestones": [
                        "Design a functional robotic gripper or drone landing gear in CAD",
                        "Export fabrication drawings with bill of materials",
                        "Evaluate physical system design against software workflows"
                    ],
                    "resources": ["GrabCAD Showcase", "Engineering Toolbox"]
                }
            ]
        }
    }

    GENERIC_TEMPLATE = {
        "title": "4-Week Comprehensive Engineering Readiness Plan",
        "weeks": [
            {
                "week": 1,
                "title": "Week 1: Core Fundamentals & Mathematical Foundations",
                "milestones": [
                    "Explore key historical milestones and foundational discipline theories",
                    "Review essential calculus, linear algebra, and physics principles",
                    "Set up computational tools and notebooks for numerical modeling"
                ],
                "resources": ["MIT OpenCourseWare", "Khan Academy Advanced Sciences"]
            },
            {
                "week": 2,
                "title": "Week 2: Applied Problem Solving & Industrial Case Studies",
                "milestones": [
                    "Solve 5 benchmark domain scenarios with balance calculations",
                    "Inspect state-of-the-art simulation tools used by industry practitioners",
                    "Analyze case studies of infrastructure or technical devices"
                ],
                "resources": ["Engineering Toolbox", "Coursera Fundamentals"]
            },
            {
                "week": 3,
                "title": "Week 3: Applied Tools & Simulation Analysis",
                "milestones": [
                    "Configure and execute an open-source domain numerical simulation",
                    "Evaluate parameter variations and interpret convergence plots",
                    "Study modern industry safety and environmental design guidelines"
                ],
                "resources": ["NPTEL Engineering Portal", "ResearchGate Open Articles"]
            },
            {
                "week": 4,
                "title": "Week 4: Mini Project & Capstone Synthesis",
                "milestones": [
                    "Complete a comprehensive design brief or mini-project report",
                    "Analyze industry roles, day-in-the-life workflows, and future outlook",
                    "Document your learning portfolio and identify next certifications"
                ],
                "resources": ["IEEE / ASME Student Resources", "National Academy of Engineering"]
            }
        ]
    }

    @classmethod
    def create_roadmap_for_student(
        cls,
        report_id: int,
        student_id: int,
        branch_code: str
    ) -> LearningRoadmap:
        """Instantiates a structured LearningRoadmap and initializes milestone tracking items."""
        template = cls.PLAN_TEMPLATES.get(branch_code, cls.GENERIC_TEMPLATE)
        title = template["title"]
        weeks = template["weeks"]

        roadmap = LearningRoadmap(
            report_id=report_id,
            student_id=student_id,
            branch_code=branch_code,
            title=title,
            weekly_milestones_json=json.dumps(weeks)
        )
        db.session.add(roadmap)
        db.session.flush()

        # Initialize progress records for each milestone
        for w in weeks:
            for m_idx, m_text in enumerate(w["milestones"]):
                prog = RoadmapProgress(
                    roadmap_id=roadmap.id,
                    student_id=student_id,
                    week_number=w["week"],
                    milestone_index=m_idx,
                    is_completed=False,
                    notes=m_text
                )
                db.session.add(prog)

        ActivityLog.log(
            user_id=student_id,
            action="Roadmap Generated",
            details=f"Created {title} for {branch_code}"
        )

        db.session.commit()
        return roadmap

    @classmethod
    def toggle_milestone(cls, roadmap_id: int, student_id: int, week: int, milestone_idx: int) -> bool:
        """Toggles completion status for a specific learning plan milestone."""
        prog = RoadmapProgress.query.filter_by(
            roadmap_id=roadmap_id,
            student_id=student_id,
            week_number=week,
            milestone_index=milestone_idx
        ).first()

        if prog:
            prog.is_completed = not prog.is_completed
            db.session.commit()
            return prog.is_completed
        return False

# Legacy alias
RoadmapGenerator = LearningPlanService
