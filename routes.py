from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from models import CheckIn, Cycle, KeyResult, Objective

bp = Blueprint("main", __name__)


def _parse_date(value, field_label):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValueError(f"{field_label} must be a valid date (YYYY-MM-DD).")


def _parse_float(value, field_label):
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_label} must be a number.")


def _parse_int_in_range(value, field_label, lo, hi):
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_label} must be a whole number.")
    if not (lo <= n <= hi):
        raise ValueError(f"{field_label} must be between {lo} and {hi}.")
    return n


# ---------------------------------------------------------------- dashboard
@bp.route("/")
def index():
    cycles = Cycle.query.order_by(Cycle.start_date.desc()).all()
    return render_template("index.html", cycles=cycles)


# ------------------------------------------------------------------ cycles
@bp.route("/cycles/new", methods=["GET", "POST"])
def new_cycle():
    if request.method == "POST":
        try:
            name = request.form["name"].strip()
            if not name:
                raise ValueError("Cycle name is required.")
            start_date = _parse_date(request.form["start_date"], "Start date")
            end_date = _parse_date(request.form["end_date"], "End date")
            if end_date < start_date:
                raise ValueError("End date must be on or after the start date.")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("cycle_form.html", form=request.form)

        cycle = Cycle(name=name, start_date=start_date, end_date=end_date)
        db.session.add(cycle)
        db.session.commit()
        flash(f'Cycle "{cycle.name}" created.', "success")
        return redirect(url_for("main.cycle_detail", cycle_id=cycle.id))

    return render_template("cycle_form.html", form={})


@bp.route("/cycles/<int:cycle_id>")
def cycle_detail(cycle_id):
    cycle = Cycle.query.get_or_404(cycle_id)
    return render_template("cycle_detail.html", cycle=cycle)


@bp.route("/cycles/<int:cycle_id>/close", methods=["POST"])
def close_cycle(cycle_id):
    cycle = Cycle.query.get_or_404(cycle_id)
    cycle.is_closed = True
    db.session.commit()
    flash(f'Cycle "{cycle.name}" closed.', "success")
    return redirect(url_for("main.cycle_detail", cycle_id=cycle.id))


@bp.route("/cycles/<int:cycle_id>/reopen", methods=["POST"])
def reopen_cycle(cycle_id):
    cycle = Cycle.query.get_or_404(cycle_id)
    cycle.is_closed = False
    db.session.commit()
    flash(f'Cycle "{cycle.name}" reopened.', "success")
    return redirect(url_for("main.cycle_detail", cycle_id=cycle.id))


@bp.route("/cycles/<int:cycle_id>/delete", methods=["POST"])
def delete_cycle(cycle_id):
    cycle = Cycle.query.get_or_404(cycle_id)
    db.session.delete(cycle)
    db.session.commit()
    flash(f'Cycle "{cycle.name}" deleted.', "success")
    return redirect(url_for("main.index"))


# -------------------------------------------------------------- objectives
@bp.route("/cycles/<int:cycle_id>/objectives/new", methods=["GET", "POST"])
def new_objective(cycle_id):
    cycle = Cycle.query.get_or_404(cycle_id)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("Objective title is required.", "danger")
            return render_template("objective_form.html", cycle=cycle, objective=None, values=request.form)

        objective = Objective(
            cycle_id=cycle.id,
            title=title,
            description=request.form.get("description", "").strip(),
            owner=request.form.get("owner", "").strip(),
        )
        db.session.add(objective)
        db.session.commit()
        flash(f'Objective "{objective.title}" created.', "success")
        return redirect(url_for("main.objective_detail", objective_id=objective.id))

    return render_template("objective_form.html", cycle=cycle, objective=None, values={})


@bp.route("/objectives/<int:objective_id>")
def objective_detail(objective_id):
    objective = Objective.query.get_or_404(objective_id)
    return render_template("objective_detail.html", objective=objective)


@bp.route("/objectives/<int:objective_id>/edit", methods=["GET", "POST"])
def edit_objective(objective_id):
    objective = Objective.query.get_or_404(objective_id)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("Objective title is required.", "danger")
            return render_template("objective_form.html", cycle=objective.cycle, objective=objective, values=request.form)

        objective.title = title
        objective.description = request.form.get("description", "").strip()
        objective.owner = request.form.get("owner", "").strip()
        db.session.commit()
        flash(f'Objective "{objective.title}" updated.', "success")
        return redirect(url_for("main.objective_detail", objective_id=objective.id))

    values = {"title": objective.title, "description": objective.description or "", "owner": objective.owner or ""}
    return render_template("objective_form.html", cycle=objective.cycle, objective=objective, values=values)


@bp.route("/objectives/<int:objective_id>/delete", methods=["POST"])
def delete_objective(objective_id):
    objective = Objective.query.get_or_404(objective_id)
    cycle_id = objective.cycle_id
    db.session.delete(objective)
    db.session.commit()
    flash(f'Objective "{objective.title}" deleted.', "success")
    return redirect(url_for("main.cycle_detail", cycle_id=cycle_id))


# ------------------------------------------------------------- key results
@bp.route("/objectives/<int:objective_id>/key_results/new", methods=["GET", "POST"])
def new_key_result(objective_id):
    objective = Objective.query.get_or_404(objective_id)
    if request.method == "POST":
        try:
            description = request.form.get("description", "").strip()
            if not description:
                raise ValueError("Key result description is required.")
            start_value = _parse_float(request.form.get("start_value", "0"), "Start value")
            target_value = _parse_float(request.form.get("target_value"), "Target value")
            current_value = _parse_float(request.form.get("current_value", request.form.get("start_value", "0")), "Current value")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("key_result_form.html", objective=objective, key_result=None, values=request.form)

        kr = KeyResult(
            objective_id=objective.id,
            description=description,
            unit=request.form.get("unit", "").strip(),
            start_value=start_value,
            target_value=target_value,
            current_value=current_value,
        )
        db.session.add(kr)
        db.session.commit()
        flash("Key result added.", "success")
        return redirect(url_for("main.objective_detail", objective_id=objective.id))

    return render_template("key_result_form.html", objective=objective, key_result=None, values={})


@bp.route("/key_results/<int:kr_id>")
def key_result_detail(kr_id):
    kr = KeyResult.query.get_or_404(kr_id)
    return render_template("key_result_detail.html", kr=kr)


@bp.route("/key_results/<int:kr_id>/edit", methods=["GET", "POST"])
def edit_key_result(kr_id):
    kr = KeyResult.query.get_or_404(kr_id)
    if request.method == "POST":
        try:
            description = request.form.get("description", "").strip()
            if not description:
                raise ValueError("Key result description is required.")
            start_value = _parse_float(request.form.get("start_value"), "Start value")
            target_value = _parse_float(request.form.get("target_value"), "Target value")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("key_result_form.html", objective=kr.objective, key_result=kr, values=request.form)

        kr.description = description
        kr.unit = request.form.get("unit", "").strip()
        kr.start_value = start_value
        kr.target_value = target_value
        db.session.commit()
        flash("Key result updated.", "success")
        return redirect(url_for("main.objective_detail", objective_id=kr.objective_id))

    values = {
        "description": kr.description,
        "unit": kr.unit or "",
        "start_value": kr.start_value,
        "target_value": kr.target_value,
        "current_value": kr.current_value,
    }
    return render_template("key_result_form.html", objective=kr.objective, key_result=kr, values=values)


@bp.route("/key_results/<int:kr_id>/delete", methods=["POST"])
def delete_key_result(kr_id):
    kr = KeyResult.query.get_or_404(kr_id)
    objective_id = kr.objective_id
    db.session.delete(kr)
    db.session.commit()
    flash("Key result deleted.", "success")
    return redirect(url_for("main.objective_detail", objective_id=objective_id))


# ----------------------------------------------------------------- checkins
@bp.route("/key_results/<int:kr_id>/checkins", methods=["POST"])
def add_checkin(kr_id):
    kr = KeyResult.query.get_or_404(kr_id)
    try:
        value = _parse_float(request.form.get("value"), "Current value")
        confidence = _parse_int_in_range(request.form.get("confidence"), "Confidence", 1, 10)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("main.key_result_detail", kr_id=kr.id))

    checkin = CheckIn(
        key_result_id=kr.id,
        value=value,
        confidence=confidence,
        note=request.form.get("note", "").strip(),
    )
    kr.current_value = value
    db.session.add(checkin)
    db.session.commit()
    flash("Check-in recorded.", "success")
    return redirect(url_for("main.key_result_detail", kr_id=kr.id))
