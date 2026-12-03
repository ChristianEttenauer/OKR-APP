from extensions import db
from models import CheckIn, Cycle, KeyResult, Objective


def create_cycle(client):
    return client.post(
        "/cycles/new",
        data={"name": "Q3 2026", "start_date": "2026-07-01", "end_date": "2026-09-30"},
        follow_redirects=True,
    )


def test_index_empty(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"No cycles yet" in resp.data


def test_create_cycle(client, app):
    resp = create_cycle(client)
    assert resp.status_code == 200
    with app.app_context():
        assert Cycle.query.count() == 1


def test_create_cycle_rejects_end_before_start(client, app):
    resp = client.post(
        "/cycles/new",
        data={"name": "Bad cycle", "start_date": "2026-09-30", "end_date": "2026-07-01"},
        follow_redirects=True,
    )
    assert b"End date must be on or after the start date" in resp.data
    with app.app_context():
        assert Cycle.query.count() == 0


def test_full_okr_flow(client, app):
    create_cycle(client)
    with app.app_context():
        cycle = Cycle.query.first()
        cycle_id = cycle.id

    resp = client.post(
        f"/cycles/{cycle_id}/objectives/new",
        data={"title": "Delight customers", "description": "Make the product great", "owner": "Christian"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        objective = Objective.query.first()
        objective_id = objective.id

    resp = client.post(
        f"/objectives/{objective_id}/key_results/new",
        data={
            "description": "Increase NPS",
            "unit": "pts",
            "start_value": "30",
            "target_value": "50",
            "current_value": "30",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        kr = KeyResult.query.first()
        kr_id = kr.id
        assert kr.progress_percent == 0.0
        assert kr.status == "Not Started"

    resp = client.post(
        f"/key_results/{kr_id}/checkins",
        data={"value": "40", "confidence": "8", "note": "Great quarter so far"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        kr = db.session.get(KeyResult, kr_id)
        assert kr.current_value == 40
        assert kr.progress_percent == 50.0
        assert kr.status == "On Track"
        assert CheckIn.query.count() == 1

        objective = db.session.get(Objective, objective_id)
        assert objective.progress_percent == 50.0

        cycle = db.session.get(Cycle, cycle_id)
        assert cycle.progress_percent == 50.0


def test_checkin_rejects_out_of_range_confidence(client, app):
    create_cycle(client)
    with app.app_context():
        cycle_id = Cycle.query.first().id

    client.post(
        f"/cycles/{cycle_id}/objectives/new",
        data={"title": "Objective", "description": "", "owner": ""},
        follow_redirects=True,
    )
    with app.app_context():
        objective_id = Objective.query.first().id

    client.post(
        f"/objectives/{objective_id}/key_results/new",
        data={"description": "KR", "unit": "", "start_value": "0", "target_value": "10", "current_value": "0"},
        follow_redirects=True,
    )
    with app.app_context():
        kr_id = KeyResult.query.first().id

    resp = client.post(
        f"/key_results/{kr_id}/checkins",
        data={"value": "5", "confidence": "99", "note": ""},
        follow_redirects=True,
    )
    assert b"Confidence must be between 1 and 10" in resp.data
    with app.app_context():
        assert CheckIn.query.count() == 0


def test_delete_cycle_cascades(client, app):
    create_cycle(client)
    with app.app_context():
        cycle_id = Cycle.query.first().id

    client.post(
        f"/cycles/{cycle_id}/objectives/new",
        data={"title": "Objective", "description": "", "owner": ""},
        follow_redirects=True,
    )
    with app.app_context():
        objective_id = Objective.query.first().id

    client.post(f"/objectives/{objective_id}/key_results/new",
                data={"description": "KR", "unit": "", "start_value": "0", "target_value": "10", "current_value": "0"},
                follow_redirects=True)

    client.post(f"/cycles/{cycle_id}/delete", follow_redirects=True)
    with app.app_context():
        assert Cycle.query.count() == 0
        assert Objective.query.count() == 0
        assert KeyResult.query.count() == 0
