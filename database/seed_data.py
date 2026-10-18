import json
import bcrypt
from datetime import datetime, timezone
from database.db import db
from database.models import (
    User, StudentProfile, AcademicRecord, AptitudeQuestion,
    EngineeringBranch, CSESpecialization, SystemConfig, ConsentRecord
)

def hash_pw(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def seed_database():
    """Populates the database with initial catalog, questions, weights, and secure accounts."""
    
    # 1. System Config (Default Weights)
    if not SystemConfig.query.filter_by(key="scoring_weights").first():
        weights = {
            "academic": 0.25,
            "aptitude": 0.30,
            "domain": 0.25,
            "interest": 0.20
        }
        db.session.add(SystemConfig(
            key="scoring_weights",
            value_json=json.dumps(weights),
            updated_by="system_init"
        ))
        
    if not SystemConfig.query.filter_by(key="assessment_settings").first():
        settings = {
            "adaptive_test_length": 10,
            "domain_test_length": 11,
            "allow_retakes": True,
            "retake_cooldown_hours": 24
        }
        db.session.add(SystemConfig(
            key="assessment_settings",
            value_json=json.dumps(settings),
            updated_by="system_init"
        ))

    # 2. Main Engineering Branches (10 Branches)
    branches_data = [
        {
            "code": "CSE",
            "name": "Computer Science and Engineering",
            "category": "Computing & IT",
            "description": "Focuses on computation, algorithms, software design, programming paradigms, and modern computer systems architecture.",
            "core_subjects": ["Data Structures & Algorithms", "Operating Systems", "Computer Architecture", "Database Systems", "Theory of Computation"],
            "skills": ["Python / C++ / Java", "Algorithmic Problem Solving", "Software Architecture", "Debugging", "Git Version Control"],
            "project_ideas": ["Distributed Key-Value Store", "Search Engine Indexer", "Multi-threaded Web Server", "Personal Portfolio API"],
            "career_roles": ["Software Development Engineer (SDE)", "Systems Architect", "Backend Engineer", "Full Stack Developer"],
            "resources": ["CS50: Introduction to Computer Science", "MIT OpenCourseWare 6.006", "TeachYourselfCS.com"]
        },
        {
            "code": "ECE",
            "name": "Electronics and Communication Engineering",
            "category": "Circuits & Signal Processing",
            "description": "Deals with electronic devices, microprocessors, signal transmission, wireless communication, and embedded hardware systems.",
            "core_subjects": ["Digital Signal Processing", "Microcontrollers & Embedded Systems", "Analog Circuits", "Electromagnetic Fields", "VLSI Design"],
            "skills": ["Verilog / VHDL", "MATLAB & Simulink", "PCB Design (KiCAD)", "C/Embedded C", "Circuit Simulation (SPICE)"],
            "project_ideas": ["Smart IoT Weather Station", "FPGA Digital Clock", "ECG Signal Filtering System", "Bluetooth Audio Transceiver"],
            "career_roles": ["Embedded Systems Engineer", "VLSI Verification Engineer", "RF Engineer", "Telecommunications Specialist"],
            "resources": ["All About Circuits Guide", "MIT OCW 6.002 Circuits and Electronics", "NPTEL Digital Circuits"]
        },
        {
            "code": "EEE",
            "name": "Electrical and Electronics Engineering",
            "category": "Power & Energy",
            "description": "Covers high-voltage electrical power generation, renewable energy systems, electrical machines, control theory, and industrial drives.",
            "core_subjects": ["Power Systems Analysis", "Electric Machines", "Control Systems Engineering", "Power Electronics", "Renewable Energy Tech"],
            "skills": ["Power Flow Simulation (ETAP)", "MATLAB Control Systems", "PLC Programming", "High Voltage Safety", "Circuit Analysis"],
            "project_ideas": ["Solar Maximum Power Point Tracker (MPPT)", "EV Battery Management System (BMS)", "Smart Grid Inverter Simulation"],
            "career_roles": ["Power Systems Engineer", "EV Powertrain Engineer", "Control Systems Specialist", "Renewable Energy Consultant"],
            "resources": ["IEEE Power & Energy Society Student Hub", "NPTEL Electrical Machines", "Coursera Power Electronics"]
        },
        {
            "code": "MECH",
            "name": "Mechanical Engineering",
            "category": "Physical Systems & Design",
            "description": "Encompasses the design, thermal analysis, manufacturing, kinematic motion, and robotics of physical machinery and mechanical systems.",
            "core_subjects": ["Engineering Thermodynamics", "Fluid Mechanics", "Strength of Materials", "Kinematics & Dynamics of Machinery", "Heat Transfer"],
            "skills": ["3D CAD Modeling (SolidWorks/Fusion 360)", "FEA & CFD Analysis (ANSYS)", "Geometric Dimensioning (GD&T)", "CNC Machining", "Thermodynamic Calculations"],
            "project_ideas": ["Four-Bar Mechanism Kinematic Simulator", "High-Efficiency Drone Propeller Design", "Automated Robotic Gripper", "Thermal Heat Sink Optimization"],
            "career_roles": ["Mechanical Design Engineer", "Thermal/Fluids Analyst", "Robotics Hardware Engineer", "Automotive Specialist"],
            "resources": ["MIT OCW Dynamics and Control I", "SimScale CFD/FEA Academy", "LearnEngineering YouTube Series"]
        },
        {
            "code": "CIVIL",
            "name": "Civil Engineering",
            "category": "Infrastructure & Built Environment",
            "description": "Addresses the planning, structural design, geotechnical foundation, and construction management of bridges, buildings, transport, and water infrastructure.",
            "core_subjects": ["Structural Analysis", "Reinforced Concrete Design", "Geotechnical & Soil Mechanics", "Fluid Mechanics & Hydraulics", "Surveying & Geomatics"],
            "skills": ["Structural Modeling (STAAD.Pro / ETABS)", "AutoCAD Civil 3D", "GIS & Spatial Mapping", "Project Estimation (Primavera)", "Material Testing"],
            "project_ideas": ["Earthquake-Resistant Multi-Story Frame Analysis", "Sustainable Rainwater Harvesting System", "Smart Traffic Flow Optimization Study"],
            "career_roles": ["Structural Engineer", "Geotechnical Consultant", "Transportation Planner", "Construction Project Manager"],
            "resources": ["American Society of Civil Engineers (ASCE) Student Resources", "NPTEL Structural Analysis", "Coursera Construction Management"]
        },
        {
            "code": "CHEM",
            "name": "Chemical Engineering",
            "category": "Process & Molecular Engineering",
            "description": "Applies chemistry, physics, and mathematics to transform raw materials into chemical compounds, clean fuels, polymers, and advanced pharmaceuticals.",
            "core_subjects": ["Chemical Reaction Engineering", "Mass Transfer Operations", "Chemical Engineering Thermodynamics", "Heat Transfer Operations", "Process Dynamics & Control"],
            "skills": ["Aspen Plus / HYSYS Process Simulation", "Stoichiometry & Mass Balances", "Chemical Safety & HazOp", "Thermodynamic Modeling", "Lab Reactor Operation"],
            "project_ideas": ["Biodiesel Production Process Flowsheet", "Carbon Capture Packed Column Simulation", "Continuous Fermentation Bioreactor Model"],
            "career_roles": ["Process Design Engineer", "Petrochemical/Refinery Engineer", "Quality Control Specialist", "Environmental Safety Engineer"],
            "resources": ["LearnChemE (University of Colorado)", "AIChE Student Central", "NPTEL Chemical Reaction Engineering"]
        },
        {
            "code": "AERO",
            "name": "Aerospace Engineering",
            "category": "Flight & Propulsion",
            "description": "Focuses on the aerodynamic design, rocket/jet propulsion, orbital mechanics, avionics, and structural integrity of aircraft, spacecraft, and satellites.",
            "core_subjects": ["Aerodynamics & Compressible Flow", "Flight Mechanics", "Rocket & Jet Propulsion", "Aerospace Structures", "Orbital Mechanics"],
            "skills": ["Computational Fluid Dynamics (OpenFOAM / ANSYS Fluent)", "Aerodynamic Foil Design (XFLR5)", "MATLAB Orbit Propagation", "Lightweight Composites", "Flight Control"],
            "project_ideas": ["Supersonic Airfoil Drag Optimization", "Model Rocket Trajectory & Apogee Predictor", "CubeSat Passive Thermal Architecture"],
            "career_roles": ["Aerodynamics Engineer", "Propulsion Specialist", "Orbital Analyst", "Flight Control Engineer"],
            "resources": ["NASA Technical Reports Server", "MIT OCW Aerodynamics", "AIAA Student Member Resources"]
        },
        {
            "code": "BME",
            "name": "Biomedical Engineering",
            "category": "Healthcare & Life Sciences",
            "description": "Integrates engineering principles with biological and medical sciences to develop medical diagnostic devices, prosthetics, and biometric monitors.",
            "core_subjects": ["Biomedical Instrumentation", "Biomechanics & Prosthetics", "Biomaterials", "Physiological Modeling", "Medical Imaging Systems"],
            "skills": ["Biosignal Acquisition (Biopac/LabVIEW)", "Medical Image Processing (DICOM / OpenCV)", "Biocompatible Material Selection", "Microcontroller Interfacing", "Regulatory Compliance (FDA/CE)"],
            "project_ideas": ["Wearable Pulse Oximeter & Heart Rate Monitor", "Low-Cost 3D Printed Prosthetic Hand", "Automated Arrhythmia ECG Classifier"],
            "career_roles": ["Medical Device Engineer", "Clinical Systems Specialist", "Biomechanics Researcher", "Regulatory Affairs Specialist"],
            "resources": ["IEEE Engineering in Medicine and Biology (EMBS)", "PhysioNet Open Biosignal Database", "Coursera Bioengineering Basics"]
        },
        {
            "code": "BIOTECH",
            "name": "Biotechnology Engineering",
            "category": "Biological Systems",
            "description": "Utilizes cellular and biomolecular processes to develop cutting-edge technologies in pharmaceuticals, genetic engineering, agricultural yields, and green biofuels.",
            "core_subjects": ["Bioprocess Engineering", "Genetic Engineering & Recombinant DNA", "Immunology & Molecular Diagnostics", "Bioinformatics", "Enzyme Technology"],
            "skills": ["BLAST & Sequence Alignment", "Molecular Docking (PyMOL / AutoDock)", "Aseptic Culture Technique", "Statistical Genetics (R)", "Fermentation Monitoring"],
            "project_ideas": ["CRISPR Guide RNA Target Finder Script", "Enzymatic Plastic Degradation Optimization", "In Silico Drug Binding Affinity Screen"],
            "career_roles": ["Bioinformatics Analyst", "Bioprocess Development Scientist", "Quality Assurance Analyst (Pharma)", "Agricultural Biotech Specialist"],
            "resources": ["NCBI Education Portal", "Rosalind.info Bioinformatics Challenges", "NPTEL Bioprocess Engineering"]
        },
        {
            "code": "IT",
            "name": "Information Technology",
            "category": "Enterprise Systems & Networks",
            "description": "Concentrates on designing, deploying, and maintaining enterprise business software, cloud infrastructure, network protocols, databases, and IT governance.",
            "core_subjects": ["Database Administration & SQL", "Computer Networking Protocols", "Cloud Infrastructure (AWS/GCP)", "Information Security & Audit", "Web Application Architectures"],
            "skills": ["Linux System Administration", "SQL & Database Optimization", "Cloud Deployment (Docker/Terraform)", "Network Configuration (TCP/IP)", "RESTful API Integration"],
            "project_ideas": ["High-Availability Database Cluster", "Automated CI/CD Deployment Pipeline", "Company IT Inventory & Asset Portal"],
            "career_roles": ["IT Systems Administrator", "Cloud Operations Specialist", "Database Administrator (DBA)", "Enterprise Solutions Consultant"],
            "resources": ["AWS Skill Builder", "Linux Foundation Training", "Cisco Networking Academy"]
        }
    ]

    for b in branches_data:
        existing = EngineeringBranch.query.filter_by(code=b["code"]).first()
        if not existing:
            branch = EngineeringBranch(
                code=b["code"],
                name=b["name"],
                category=b["category"],
                description=b["description"],
                core_subjects_json=json.dumps(b["core_subjects"]),
                skills_json=json.dumps(b["skills"]),
                project_ideas_json=json.dumps(b["project_ideas"]),
                career_roles_json=json.dumps(b["career_roles"]),
                resources_json=json.dumps(b["resources"]),
                is_active=True
            )
            db.session.add(branch)

    # 3. CSE Specializations (11 Specializations)
    specializations_data = [
        {
            "code": "AIML",
            "name": "Artificial Intelligence and Machine Learning",
            "degree_type": "Specialization / Degree Track",
            "description": "Deep focus on statistical learning, neural networks, predictive modeling, reinforcement learning, and autonomous decision systems.",
            "core_subjects": ["Deep Learning Architectures", "Statistical Machine Learning", "Reinforcement Learning", "Ethics in AI", "Mathematical Foundations of ML"],
            "skills": ["PyTorch / TensorFlow", "Scikit-Learn", "Linear Algebra & Probability", "Feature Engineering", "MLOps & Model Serving"],
            "project_ideas": ["Custom CNN for Medical X-Ray Diagnostics", "Reinforcement Learning Gridworld Agent", "Automated Customer Churn Predictor"],
            "career_roles": ["Machine Learning Engineer", "AI Research Scientist", "MLOps Engineer", "Algorithm Developer"],
            "resources": ["Fast.ai Practical Deep Learning", "Andrew Ng Machine Learning Specialization", "Hugging Face Course"]
        },
        {
            "code": "DSA",
            "name": "Data Science and Analytics",
            "degree_type": "Specialization / Concentration",
            "description": "Combines computational statistics, big data processing pipelines, data visualization, and business intelligence to extract actionable insights.",
            "core_subjects": ["Applied Statistics & Hypothesis Testing", "Big Data Analytics (Spark/Hadoop)", "Data Mining & Wrangling", "Data Visualization", "Predictive Modeling"],
            "skills": ["Pandas & NumPy", "SQL & Query Optimization", "Tableau / PowerBI", "Statistical Inference", "Distributed Computing"],
            "project_ideas": ["End-to-End E-Commerce Customer Segmentation", "Real-Time Stock Trend Anomaly Dashboard", "Public Transit Delay Predictor"],
            "career_roles": ["Data Scientist", "Business Intelligence Analyst", "Data Engineer", "Quantitative Analyst"],
            "resources": ["StatQuest with Josh Starmer", "Kaggle Micro-Courses", "O'Reilly Python for Data Analysis"]
        },
        {
            "code": "CYBER",
            "name": "Cybersecurity and Information Assurance",
            "degree_type": "Specialization / Degree Track",
            "description": "Dedicated to network defense, penetration testing, cryptography, incident response, secure code auditing, and digital forensics.",
            "core_subjects": ["Applied Cryptography", "Network Security & Firewalls", "Ethical Hacking & Penetration Testing", "Digital Forensics", "Secure Software Development"],
            "skills": ["Wireshark & Packet Analysis", "Linux Hardening", "OWASP Vulnerability Assessment", "Python/Bash Scripting", "SIEM & Log Auditing"],
            "project_ideas": ["Vulnerability Scanner for Web Applications", "Custom Network Intrusion Detection Sniffer", "Secure Password Manager with AES Encryption"],
            "career_roles": ["Security Operations Analyst (SOC)", "Penetration Tester", "Information Security Consultant", "Cryptographic Engineer"],
            "resources": ["TryHackMe Learning Paths", "OWASP Top 10 Guides", "PortSwigger Web Security Academy"]
        },
        {
            "code": "SE",
            "name": "Software Engineering & Architecture",
            "degree_type": "Specialization / Concentration",
            "description": "Emphasizes large-scale software design patterns, agile methodologies, test-driven development, CI/CD automation, and microservices architecture.",
            "core_subjects": ["Software Design Patterns", "Agile & DevOps Engineering", "Software Quality Assurance & Testing", "Microservices & Distributed Systems", "Enterprise Architecture"],
            "skills": ["Clean Code & Refactoring", "Docker & Kubernetes Basics", "Unit & Integration Testing (PyTest/Jest)", "API Design (REST/GraphQL)", "System Architecture Modeling"],
            "project_ideas": ["Microservices-Based Task Orchestrator", "Automated CI/CD Pipeline with Static Code Analysis", "Event-Driven Notification Engine"],
            "career_roles": ["Software Architect", "Full Stack Tech Lead", "DevOps Engineer", "QA Automation Lead"],
            "resources": ["Refactoring.Guru Design Patterns", "Martin Fowler's Architecture Blog", "The Twelve-Factor App Guide"]
        },
        {
            "code": "CLOUD",
            "name": "Cloud Computing and Virtualization",
            "degree_type": "Specialization / Elective Track",
            "description": "Studies distributed cloud infrastructures, containerization, serverless architectures, multi-cloud networking, and scalable storage.",
            "core_subjects": ["Cloud Infrastructure & Virtualization", "Serverless Computing", "Cloud Storage & Database Scaling", "Infrastructure as Code (IaC)", "Cloud Security"],
            "skills": ["Terraform & CloudFormation", "AWS / Azure / GCP Fundamentals", "Docker Containerization", "Kubernetes Clustering", "Cost Optimization"],
            "project_ideas": ["Serverless PDF Processing Pipeline on AWS Lambda", "Multi-Region Disaster Recovery Cloud Setup", "Kubernetes Auto-Scaling Cluster Demo"],
            "career_roles": ["Cloud Solutions Architect", "Site Reliability Engineer (SRE)", "Cloud Infrastructure Engineer", "DevOps Specialist"],
            "resources": ["AWS Certified Solutions Architect Path", "Linux Academy Cloud Basics", "Google Cloud Skill Badges"]
        },
        {
            "code": "IOT",
            "name": "Internet of Things (IoT)",
            "degree_type": "Specialization / Elective Track",
            "description": "Bridges physical hardware sensors, microcontrollers, low-power wireless protocols (MQTT/CoAP), and cloud dashboards for smart automation.",
            "core_subjects": ["IoT Protocols & Sensor Networks", "Microcontroller Interfacing (ESP32/Arduino)", "Edge Computing", "IoT Security & Privacy", "Smart City Architectures"],
            "skills": ["Embedded C / MicroPython", "MQTT / CoAP Protocol Implementation", "Circuit Prototyping", "Sensor Calibration", "Edge ML Deployment"],
            "project_ideas": ["Smart Home Energy Monitor with Cloud Dashboard", "Automated Agricultural Soil Sensor Array", "Industrial Asset Vibration Monitor"],
            "career_roles": ["IoT Systems Architect", "Embedded Firmware Engineer", "Smart Hardware Developer", "Edge Solutions Specialist"],
            "resources": ["ESP32 Getting Started Official Docs", "Coursera IoT Specialization (UC San Diego)", "Hackster.io IoT Project Showcase"]
        },
        {
            "code": "NETWORKS",
            "name": "Computer Networks and Distributed Systems",
            "degree_type": "Specialization / Concentration",
            "description": "Investigates low-level data transmission, routing algorithms, software-defined networking (SDN), 5G networks, and distributed consensus.",
            "core_subjects": ["Advanced Computer Networks", "Software-Defined Networking (SDN)", "Network Routing & Switching", "High-Performance Computing", "Distributed Consensus"],
            "skills": ["Socket Programming in C/Python", "Cisco Packet Tracer / GNS3", "Wireshark Packet Analysis", "SDN Controllers (OpenFlow)", "Network Security Policies"],
            "project_ideas": ["Custom Software-Defined Router Simulation", "P2P File Transfer Protocol Implementation", "Network Latency & Bandwidth Monitor"],
            "career_roles": ["Network Architect", "Systems Infrastructure Engineer", "Telecommunications Network Engineer", "Network Reliability Engineer"],
            "resources": ["Computer Networking: A Top-Down Approach (Kurose & Ross)", "Cisco NetAcad", "Stanford CS144 Computer Networks"]
        },
        {
            "code": "BLOCKCHAIN",
            "name": "Blockchain Technology and Decentralized Systems",
            "degree_type": "Elective / Modern Concentration",
            "description": "Explores cryptographic hashing, consensus protocols (PoW/PoS), smart contracts, decentralized finance (DeFi), and zero-knowledge proofs.",
            "core_subjects": ["Cryptographic Hash Functions & Digital Signatures", "Consensus Algorithms", "Smart Contract Development", "Decentralized Applications (dApps)", "Decentralized Storage"],
            "skills": ["Solidity / Rust", "Web3.py / Ethers.js", "Cryptographic Primitives", "Smart Contract Auditing", "Truffle / Hardhat Framework"],
            "project_ideas": ["Decentralized Certificate Verification DApp", "ERC-20 Token & Staking Contract", "Supply Chain Tracking Smart Contract"],
            "career_roles": ["Blockchain Developer", "Smart Contract Auditor", "Decentralized Systems Architect", "Web3 Solutions Engineer"],
            "resources": ["CryptoZombies Interactive Solidity Tutorial", "Ethereum.org Developer Docs", "Coursera Blockchain Specialization"]
        },
        {
            "code": "CV",
            "name": "Computer Vision",
            "degree_type": "Advanced Specialization / Elective",
            "description": "Teaches visual feature extraction, image processing, object detection, 3D reconstruction, and generative imagery for robotics and surveillance.",
            "core_subjects": ["Image Processing Algorithms", "Convolutional Neural Networks", "Object Detection & Segmentation (YOLO/R-CNN)", "3D Computer Vision & SLAM", "Generative Vision Models"],
            "skills": ["OpenCV", "PyTorch Vision (torchvision)", "Camera Calibration", "Image Augmentation Techniques", "TensorRT Model Acceleration"],
            "project_ideas": ["Real-Time Face Mask & Distance Monitor", "Autonomous Vehicle Lane & Obstacle Tracker", "Gesture-Controlled Virtual Mouse"],
            "career_roles": ["Computer Vision Engineer", "Perception Scientist (Autonomous Driving)", "AR/VR Vision Specialist", "Medical Imaging AI Engineer"],
            "resources": ["Stanford CS231n: Deep Learning for Computer Vision", "PyImageSearch Tutorials", "OpenCV Official Guides"]
        },
        {
            "code": "NLP",
            "name": "Natural Language Processing",
            "degree_type": "Advanced Specialization / Elective",
            "description": "Focuses on text parsing, language modeling, transformer architectures, sentiment analysis, speech-to-text, and generative large language models.",
            "core_subjects": ["Computational Linguistics", "Transformer Architectures & Attention", "Sentiment Analysis & Text Classification", "Machine Translation", "Retrieval-Augmented Generation (RAG)"],
            "skills": ["Hugging Face Transformers", "NLTK & SpaCy", "Tokenization & Vector Embeddings", "Vector Databases (Faiss/Chroma)", "Prompt Engineering & Fine-Tuning"],
            "project_ideas": ["RAG-Powered Academic Research Assistant", "Multilingual Sentiment Analyzer for Reviews", "Automated Clinical Note Summarizer"],
            "career_roles": ["NLP Engineer", "Speech & Language Scientist", "LLM Application Engineer", "Conversational AI Developer"],
            "resources": ["Stanford CS224N: Natural Language Processing with Deep Learning", "Hugging Face NLP Course", "Jurafsky & Martin Speech and Language Processing"]
        },
        {
            "code": "ROBOTICS",
            "name": "Robotics and Intelligent Systems",
            "degree_type": "Interdisciplinary Specialization",
            "description": "Combines artificial intelligence, robot kinematics, sensor fusion, motion planning, and ROS (Robot Operating System) for automated systems.",
            "core_subjects": ["Robot Kinematics & Dynamics", "Robot Operating System (ROS)", "Autonomous Navigation & SLAM", "Sensor Fusion (Kalman Filtering)", "Reinforcement Learning in Robotics"],
            "skills": ["ROS 2 (Robot Operating System)", "Gazebo Physics Simulator", "C++ / Python for Robotics", "Control Theory Basics", "Kinematic Modeling"],
            "project_ideas": ["ROS 2 Autonomous Maze Navigation Robot", "Robotic Arm Inverse Kinematics Controller", "Obstacle Avoidance Drone in Gazebo"],
            "career_roles": ["Robotics Software Engineer", "Autonomous Navigation Specialist", "Automation Systems Engineer", "Robotic Perception Specialist"],
            "resources": ["ROS 2 Documentation & Tutorials", "ConstructSim ROS Academy", "MIT OCW Underactuated Robotics"]
        }
    ]

    for s in specializations_data:
        existing = CSESpecialization.query.filter_by(code=s["code"]).first()
        if not existing:
            spec = CSESpecialization(
                code=s["code"],
                name=s["name"],
                parent_branch_code="CSE",
                degree_type=s["degree_type"],
                description=s["description"],
                core_subjects_json=json.dumps(s["core_subjects"]),
                skills_json=json.dumps(s["skills"]),
                project_ideas_json=json.dumps(s["project_ideas"]),
                career_roles_json=json.dumps(s["career_roles"]),
                resources_json=json.dumps(s["resources"]),
                is_active=True
            )
            db.session.add(spec)

    # 4. Question Bank for Adaptive General Aptitude Assessment (Multi-difficulty, all 6 categories)
    questions_data = [
        # Numerical Reasoning
        {
            "category": "numerical",
            "difficulty": 1,
            "text": "A gear with 20 teeth drives a gear with 60 teeth. If the first gear rotates at 120 RPM, what is the rotational speed of the second gear?",
            "options": ["40 RPM", "360 RPM", "60 RPM", "240 RPM"],
            "correct": "40 RPM",
            "explanation": "Gear ratio = Teeth(drive) / Teeth(driven) = 20/60 = 1/3. Speed = 120 * (1/3) = 40 RPM."
        },
        {
            "category": "numerical",
            "difficulty": 2,
            "text": "If a server can process 240 requests per minute with a response time of 250ms per request across 4 parallel threads, what is the average thread utilization?",
            "options": ["25%", "50%", "75%", "100%"],
            "correct": "25%",
            "explanation": "Total active processing time per minute = 240 requests * 0.25 seconds = 60 thread-seconds. Total available thread time in 1 minute across 4 threads = 240 seconds. Utilization = 60 / 240 = 25%."
        },
        {
            "category": "numerical",
            "difficulty": 3,
            "text": "An electric capacitor circuit charges to 63.2% of its maximum voltage in 4 milliseconds (one time constant tau = RC). If R = 2 kOhms, what is the capacitance C?",
            "options": ["2 microFarads", "8 microFarads", "0.5 microFarads", "4 microFarads"],
            "correct": "2 microFarads",
            "explanation": "Time constant tau = R * C. 4 ms = 0.004 s. R = 2000 Ohms. C = 0.004 / 2000 = 2 * 10^-6 Farads = 2 microFarads."
        },

        # Logical Reasoning
        {
            "category": "logical",
            "difficulty": 1,
            "text": "All microcontrollers require a clock pulse. Device X is an integrated microcontroller. Therefore:",
            "options": ["Device X requires a clock pulse", "Device X operates without electricity", "All devices with clock pulses are microcontrollers", "Device X is an analog sensor"],
            "correct": "Device X requires a clock pulse",
            "explanation": "Standard deductive syllogism: If All A require B, and X is an A, then X requires B."
        },
        {
            "category": "logical",
            "difficulty": 2,
            "text": "In a communication protocol, if Packet P is acknowledged, then Packet Q is transmitted. If Packet R is lost, then Packet Q is never transmitted. Packet P was acknowledged. What can we deduce about Packet R?",
            "options": ["Packet R was not lost", "Packet R was lost", "Packet P was resent", "No conclusion can be made about Packet R"],
            "correct": "Packet R was not lost",
            "explanation": "P acknowledged implies Q is transmitted. We also know that if R was lost, Q is never transmitted (Contrapositive: If Q is transmitted, R was not lost). Since Q was transmitted, Packet R was not lost."
        },
        {
            "category": "logical",
            "difficulty": 3,
            "text": "Three autonomous rovers (Alpha, Beta, Gamma) report sensor flags. Statement 1: Exactly one rover tells the truth. Alpha says: 'Beta is lying.' Beta says: 'Gamma is lying.' Gamma says: 'Alpha and Beta are both lying.' Who is telling the truth?",
            "options": ["Beta", "Alpha", "Gamma", "None of them"],
            "correct": "Beta",
            "explanation": "If Beta tells the truth: Gamma is lying (true). Alpha is lying because Alpha said Beta is lying when Beta was truthful. Gamma said Alpha and Beta both lie, which is false since Beta is truthful. Thus exactly one (Beta) tells the truth, perfectly satisfying all conditions."
        },

        # Analytical Reasoning
        {
            "category": "analytical",
            "difficulty": 1,
            "text": "A software pipeline consists of stages: Linting -> Compilation -> Unit Tests -> Deployment. If Compilation fails, which stages are skipped?",
            "options": ["Unit Tests and Deployment", "Linting only", "Deployment only", "No stages are skipped"],
            "correct": "Unit Tests and Deployment",
            "explanation": "Sequential dependencies dictate that subsequent dependent stages cannot proceed once an upstream stage fails."
        },
        {
            "category": "analytical",
            "difficulty": 2,
            "text": "A network switch connects 5 nodes (A, B, C, D, E). A connects to B and C. D connects to C and E. If node C fails, which pair of nodes can no longer communicate?",
            "options": ["A and E", "A and B", "D and E", "All nodes lose communication"],
            "correct": "A and E",
            "explanation": "Node C is the articulation point bridging component {A, B} and component {D, E}. If C fails, any node in {A, B} cannot reach {D, E}."
        },
        {
            "category": "analytical",
            "difficulty": 3,
            "text": "Five microservices (Auth, Catalog, Cart, Payment, Inventory) communicate via RPC. Payment requires Auth and Cart. Cart requires Catalog. Inventory is queried only after Payment succeeds. If the Cart service latency spikes to 5000ms, which downstream service suffers direct timeout?",
            "options": ["Payment", "Catalog", "Auth", "Inventory"],
            "correct": "Payment",
            "explanation": "Payment relies directly on Cart. A latency surge in Cart directly blocks the Payment transaction."
        },

        # Pattern Recognition
        {
            "category": "pattern",
            "difficulty": 1,
            "text": "What is the next number in the computational sequence: 2, 4, 8, 16, 32, __?",
            "options": ["64", "48", "56", "128"],
            "correct": "64",
            "explanation": "Powers of 2: 2^1, 2^2, 2^3, 2^4, 2^5, 2^6 = 64."
        },
        {
            "category": "pattern",
            "difficulty": 2,
            "text": "Identify the next term in the sequence: 1, 3, 7, 15, 31, __?",
            "options": ["63", "62", "47", "59"],
            "correct": "63",
            "explanation": "The pattern is 2^n - 1 or each term is (previous * 2) + 1. 31 * 2 + 1 = 63."
        },
        {
            "category": "pattern",
            "difficulty": 3,
            "text": "Examine the matrix row transformations: [1, 2, 5], [2, 4, 17], [3, 6, 37]. What is the third element for row [4, 8, __]?",
            "options": ["65", "64", "63", "72"],
            "correct": "65",
            "explanation": "In each row [x, 2x, y], the relationship is y = (2x)^2 + 1: (2)^2+1=5; (4)^2+1=17; (6)^2+1=37. For row 4: (8)^2 + 1 = 65."
        },

        # Spatial Visualization
        {
            "category": "spatial",
            "difficulty": 1,
            "text": "If a 3D cube is sliced cleanly by a flat single planar cut across three adjacent corners, what 2D shape is the cross-section?",
            "options": ["A Triangle", "A Square", "A Circle", "A Pentagon"],
            "correct": "A Triangle",
            "explanation": "Slicing through three vertices meeting at a corner cuts across three intersecting faces, creating a triangle."
        },
        {
            "category": "spatial",
            "difficulty": 2,
            "text": "A robotic arm has 3 rotational joints: Base (Yaw), Shoulder (Pitch), and Elbow (Pitch). How many degrees of freedom (DoF) does this arm possess in positioning?",
            "options": ["3 DoF", "2 DoF", "6 DoF", "1 DoF"],
            "correct": "3 DoF",
            "explanation": "Each independent rotational joint adds one kinematic degree of freedom, resulting in 3 DoF."
        },
        {
            "category": "spatial",
            "difficulty": 3,
            "text": "Consider a regular tetrahedron (4 triangular faces). If you view it from directly above one of its apex vertices looking down at the opposite base, how many exterior boundary edges are visible in the 2D silhouette?",
            "options": ["3", "4", "6", "2"],
            "correct": "3",
            "explanation": "The 2D projection silhouette from directly above an apex looking at an equilateral base is an equilateral triangle, displaying 3 outer boundary edges."
        },

        # Problem Solving
        {
            "category": "problem_solving",
            "difficulty": 1,
            "text": "You need to sort 8 numbers. Algorithm A takes N^2 operations, while Algorithm B takes N * log2(N) operations. For N=8, how many operations does Algorithm B take?",
            "options": ["24 operations", "64 operations", "16 operations", "32 operations"],
            "correct": "24 operations",
            "explanation": "log2(8) = 3. Therefore N * log2(N) = 8 * 3 = 24 operations, compared to 8^2 = 64 operations for Algorithm A."
        },
        {
            "category": "problem_solving",
            "difficulty": 2,
            "text": "A reservoir fills via Pipe A in 6 hours and empties via Drain B in 10 hours. If both are opened simultaneously when empty, how many hours until the reservoir is completely full?",
            "options": ["15 hours", "12 hours", "8 hours", "16 hours"],
            "correct": "15 hours",
            "explanation": "Net filling rate = 1/6 - 1/10 = (5 - 3) / 30 = 2/30 = 1/15 per hour. Time to fill = 15 hours."
        },
        {
            "category": "problem_solving",
            "difficulty": 3,
            "text": "You have a binary search tree containing 1023 sorted items. In the worst-case scenario, what is the maximum number of node comparisons required to locate an element?",
            "options": ["10 comparisons", "1023 comparisons", "512 comparisons", "100 comparisons"],
            "correct": "10 comparisons",
            "explanation": "For a balanced binary search tree, height = log2(1023 + 1) = log2(1024) = 10. Maximum comparisons = 10."
        }
    ]

    for q in questions_data:
        existing = AptitudeQuestion.query.filter_by(question_text=q["text"]).first()
        if not existing:
            question = AptitudeQuestion(
                category=q["category"],
                difficulty=q["difficulty"],
                question_text=q["text"],
                options_json=json.dumps(q["options"]),
                correct_answer=q["correct"],
                explanation=q["explanation"],
                score_weight=1.0 * q["difficulty"],
                time_limit_sec=45 + (q["difficulty"] * 15),
                is_active=True
            )
            db.session.add(question)

    # 5. Default Admin and Test Accounts
    admin_user = User.query.filter_by(email="admin@edupath.local").first()
    if not admin_user:
        admin_user = User(
            email="admin@edupath.local",
            password_hash=hash_pw("AdminSecure#2026"),
            role="admin",
            is_active=True
        )
        db.session.add(admin_user)
        db.session.flush()

        # Admin consent record
        db.session.add(ConsentRecord(
            user_id=admin_user.id,
            consent_type="core_service",
            granted=True,
            ip_hash="localhost_seed"
        ))

    # Demo Student 1: CS & Math Enthusiast
    student1 = User.query.filter_by(email="student.cs@edupath.local").first()
    if not student1:
        student1 = User(
            email="student.cs@edupath.local",
            password_hash=hash_pw("StudentPass#2026"),
            role="student",
            is_active=True
        )
        db.session.add(student1)
        db.session.flush()

        db.session.add(StudentProfile(
            user_id=student1.id,
            display_name="Aarav Sharma",
            school_board="CBSE",
            completion_pct=100
        ))
        db.session.add(AcademicRecord(
            student_id=student1.id,
            board="CBSE",
            class10_percentage=94.5,
            class12_math=96.0,
            class12_physics=92.0,
            class12_chemistry=88.0,
            class12_biology=0.0,
            class12_cs=98.0,
            class12_overall=93.6,
            is_valid=True
        ))
        db.session.add(ConsentRecord(
            user_id=student1.id,
            consent_type="core_service",
            granted=True,
            ip_hash="seed_demo"
        ))

    # Commit all seed data
    db.session.commit()
    print("Database seeding completed successfully!")

if __name__ == "__main__":
    from app import create_app
    app = create_app()
    with app.app_context():
        seed_database()
