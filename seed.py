"""Populate the database with a sample OKR cycle for demo purposes.

Usage: python seed.py
"""
from datetime import date

from app import create_app
from extensions import db
from models import CheckIn, Cycle, KeyResult, Objective


def seed():
    app = create_app()
    with app.app_context():
        if Cycle.query.first():
            print("Database already has data; skipping seed.")
            return

        cycle = Cycle(name="Q3 2026", start_date=date(2026, 7, 1), end_date=date(2026, 9, 30))
        db.session.add(cycle)
        db.session.flush()

        objective = Objective(
            cycle_id=cycle.id,
            title="Delight our customers",
            description="Make the product experience fast, reliable, and a joy to use.",
            owner="Christian Ettenauer",
        )
        db.session.add(objective)
        db.session.flush()

        kr1 = KeyResult(
            objective_id=objective.id,
            description="Increase NPS score",
            unit="pts",
            start_value=30,
            target_value=50,
            current_value=38,
        )
        kr2 = KeyResult(
            objective_id=objective.id,
            description="Reduce median page load time",
            unit="sec",
            start_value=4.5,
            target_value=1.5,
            current_value=3.0,
        )
        db.session.add_all([kr1, kr2])
        db.session.flush()

        db.session.add_all(
            [
                CheckIn(key_result_id=kr1.id, value=38, confidence=7, note="Trending up after the new support flow."),
                CheckIn(key_result_id=kr2.id, value=3.0, confidence=6, note="CDN migration shipped, more to come."),
            ]
        )
        db.session.commit()
        print(f"Seeded cycle '{cycle.name}' with 1 objective and 2 key results.")


if __name__ == "__main__":
    seed()
