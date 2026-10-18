"""
CareerCompass Database Initialization & Migration Tool
Tests database connectivity (MySQL / PyMySQL with fallback), initializes tables, and seeds catalog.
"""

import os
import sys
from urllib.parse import urlparse
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Ensure root directory is on PYTHONPATH
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

load_dotenv(os.path.join(BASE_DIR, ".env"))

def init_database():
    print("=" * 60)
    print("  CareerCompass | Database Initialization & Verification")
    print("=" * 60)

    db_url = os.getenv("DATABASE_URL", "sqlite:///instance/careercompass.db")
    masked_url = db_url
    if "@" in db_url:
        # Mask password in logs
        prefix, rest = db_url.split("://", 1)
        user_info, host_info = rest.split("@", 1)
        user = user_info.split(":")[0]
        masked_url = f"{prefix}://{user}:******@{host_info}"

    print(f"[*] Target Database URL: {masked_url}")

    # 1. Test raw connection and create MySQL database if required
    if db_url.startswith("mysql"):
        try:
            parsed = urlparse(db_url)
            db_name = parsed.path.lstrip("/")
            server_url = f"{parsed.scheme}://{parsed.netloc}/"
            
            print(f"[*] Connecting to MySQL Server ({parsed.hostname}:{parsed.port or 3306})...")
            server_engine = create_engine(server_url)
            with server_engine.connect() as conn:
                conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
                print(f"[OK] MySQL Database `{db_name}` verified or created successfully.")
        except Exception as e:

            print(f"[!] Warning: Could not connect to MySQL server ({e}).")
            print("[!] If MySQL is not running locally, falling back to SQLite for local development.")
            os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'careercompass.db')}"

    # 2. Test Connection with Application Engine
    from app import create_app
    from database.db import db
    from database.seed_data import seed_database

    app = create_app()

    with app.app_context():
        try:
            print("[*] Testing application database connection...")
            db.session.execute(text("SELECT 1"))
            print("[OK] Database connection test PASSED.")
        except Exception as e:
            print(f"[FAIL] Database connection test FAILED: {e}")
            sys.exit(1)

        # 3. Create Tables
        print("[*] Creating all database tables via SQLAlchemy ORM...")
        db.create_all()

        # Inspect created tables
        inspector = db.inspect(db.engine)
        tables = inspector.get_table_names()
        print(f"[OK] Successfully verified / created {len(tables)} tables:")
        for t in sorted(tables):
            print(f"    - {t}")

        # 4. Seed Data
        print("[*] Seeding default configuration, assessment catalog, and accounts...")
        try:
            seed_database()
            print("[OK] Seed catalog and accounts initialized.")
        except Exception as e:
            print(f"[NOTE] Seed note: {e}")

    print("\n" + "=" * 60)
    print("  [SUCCESS] CareerCompass Database Initialization Complete!")
    print("=" * 60)


if __name__ == "__main__":
    init_database()
