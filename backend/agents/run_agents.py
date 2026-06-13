# agents/run_agents.py
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.database import SessionLocal
from agents.orchestrator import run_orchestrator

def main():
    print("=" * 50)
    print("DevPulse Agent Runner")
    print("=" * 50)
    db = SessionLocal()
    try:
        result = run_orchestrator(db)
        print(f"\nCompleted: {result}")
    finally:
        db.close()

if __name__ == "__main__":
    main()