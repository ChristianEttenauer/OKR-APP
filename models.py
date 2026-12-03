from datetime import datetime

from extensions import db


class Cycle(db.Model):
    """A time-boxed OKR cycle, e.g. a quarter."""

    __tablename__ = "cycles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_closed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    objectives = db.relationship(
        "Objective",
        backref="cycle",
        cascade="all, delete-orphan",
        order_by="Objective.created_at",
    )

    @property
    def progress_percent(self):
        objs = self.objectives
        if not objs:
            return 0.0
        return round(sum(o.progress_percent for o in objs) / len(objs), 1)


class Objective(db.Model):
    """A qualitative goal within a cycle."""

    __tablename__ = "objectives"

    id = db.Column(db.Integer, primary_key=True)
    cycle_id = db.Column(db.Integer, db.ForeignKey("cycles.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    owner = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    key_results = db.relationship(
        "KeyResult",
        backref="objective",
        cascade="all, delete-orphan",
        order_by="KeyResult.created_at",
    )

    @property
    def progress_percent(self):
        krs = self.key_results
        if not krs:
            return 0.0
        return round(sum(kr.progress_percent for kr in krs) / len(krs), 1)

    @property
    def status(self):
        p = self.progress_percent
        if not self.key_results:
            return "Not Started"
        if p >= 100:
            return "Completed"
        confidences = [kr.latest_confidence for kr in self.key_results if kr.latest_confidence is not None]
        if confidences:
            avg_conf = sum(confidences) / len(confidences)
            if avg_conf >= 7:
                return "On Track"
            if avg_conf >= 4:
                return "At Risk"
            return "Behind"
        return "On Track" if p > 0 else "Not Started"


class KeyResult(db.Model):
    """A measurable outcome that supports an Objective."""

    __tablename__ = "key_results"

    id = db.Column(db.Integer, primary_key=True)
    objective_id = db.Column(db.Integer, db.ForeignKey("objectives.id"), nullable=False)
    description = db.Column(db.String(300), nullable=False)
    unit = db.Column(db.String(30), default="")
    start_value = db.Column(db.Float, default=0.0, nullable=False)
    target_value = db.Column(db.Float, nullable=False)
    current_value = db.Column(db.Float, default=0.0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    checkins = db.relationship(
        "CheckIn",
        backref="key_result",
        cascade="all, delete-orphan",
        order_by="CheckIn.created_at.desc()",
    )

    @property
    def progress_percent(self):
        span = self.target_value - self.start_value
        if span == 0:
            return 100.0 if self.current_value >= self.target_value else 0.0
        pct = (self.current_value - self.start_value) / span * 100
        return round(max(0.0, min(100.0, pct)), 1)

    @property
    def latest_confidence(self):
        return self.checkins[0].confidence if self.checkins else None

    @property
    def status(self):
        p = self.progress_percent
        if p >= 100:
            return "Completed"
        conf = self.latest_confidence
        if conf is not None:
            if conf >= 7:
                return "On Track"
            if conf >= 4:
                return "At Risk"
            return "Behind"
        return "On Track" if p > 0 else "Not Started"


class CheckIn(db.Model):
    """A point-in-time progress update against a Key Result."""

    __tablename__ = "checkins"

    id = db.Column(db.Integer, primary_key=True)
    key_result_id = db.Column(db.Integer, db.ForeignKey("key_results.id"), nullable=False)
    value = db.Column(db.Float, nullable=False)
    confidence = db.Column(db.Integer, nullable=False)  # 1 (off track) - 10 (highly confident)
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
