import os
import uuid
from flask import Blueprint, render_template, redirect, url_for, flash, session, request, g, send_file, current_app
from sqlalchemy import func
from . import db
from .models import User, Contestant, Criterion, Score, Event, Competition, AppSetting
from .forms import (
    LoginForm,
    AddJudgeForm,
    AddAdminForm,
    AddContestantForm,
    AddCriterionForm,
    AddEventForm,
    AddCompetitionForm,
    JudgeScoreForm,
    ResetDbForm,
    ResultsGroupingForm,
)
from .auth import load_current_user, login_required, role_required
from .utils import build_results_pdf, build_grouped_results_pdf, build_gender_results_pdf


bp = Blueprint("bp", __name__)


RESULTS_GROUPING_KEY = "group_results_by_level"


@bp.before_app_request
def load_user():
    g.user = load_current_user()


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()
        if not user or not user.check_password(form.password.data):
            flash("Invalid username or password.", "danger")
            return render_template("auth/login.html", form=form)
        session["user_id"] = user.id
        if user.role == "admin":
            return redirect(url_for("bp.admin_dashboard"))
        return redirect(url_for("bp.judge_dashboard"))
    return render_template("auth/login.html", form=form)


@bp.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("bp.index"))


@bp.route("/admin/dashboard")
@login_required
@role_required("admin")
def admin_dashboard():
    return render_template("admin/dashboard.html")


@bp.route("/admin/judges", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_judges():
    form = AddJudgeForm()
    judges = User.query.filter_by(role="judge").all()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data.strip()).first():
            flash("Username already exists.", "warning")
        else:
            judge = User(
                username=form.username.data.strip(),
                full_name=form.full_name.data.strip(),
                role="judge",
            )
            judge.set_password(form.password.data)
            db.session.add(judge)
            db.session.commit()
            flash("Judge account created.", "success")
        return redirect(url_for("bp.admin_judges"))
    return render_template("admin/judges.html", form=form, judges=judges)


@bp.route("/admin/judges/delete/<int:user_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_delete_judge(user_id):
    user = User.query.get_or_404(user_id)
    if user.role != "judge":
        flash("Only judge accounts can be deleted here.", "warning")
    else:
        db.session.delete(user)
        db.session.commit()
        flash("Judge deleted.", "success")
    return redirect(url_for("bp.admin_judges"))


@bp.route("/admin/accounts", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_accounts():
    form = AddAdminForm()
    admins = User.query.filter_by(role="admin").all()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data.strip()).first():
            flash("Username already exists.", "warning")
        else:
            admin = User(username=form.username.data.strip(), role="admin")
            admin.set_password(form.password.data)
            db.session.add(admin)
            db.session.commit()
            flash("Admin account created.", "success")
        return redirect(url_for("bp.admin_accounts"))
    return render_template("admin/accounts.html", form=form, admins=admins)


@bp.route("/admin/accounts/delete/<int:user_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_delete_admin(user_id):
    user = User.query.get_or_404(user_id)
    if user.is_main_admin:
        flash("Main admin account cannot be deleted.", "danger")
    else:
        db.session.delete(user)
        db.session.commit()
        flash("Admin deleted.", "success")
    return redirect(url_for("bp.admin_accounts"))


@bp.route("/admin/contestants", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_contestants():
    form = AddContestantForm()
    contestants = Contestant.query.order_by(Contestant.gender, Contestant.number).all()
    if form.validate_on_submit():
        photo = form.photo.data
        filename = _save_contestant_photo(photo)
        contestant = Contestant(
            name=form.name.data.strip(),
            number=form.number.data.strip(),
            gender=form.gender.data,
            photo_url=f"uploads/{filename}",
        )
        db.session.add(contestant)
        db.session.commit()
        flash("Contestant added.", "success")
        return redirect(url_for("bp.admin_contestants"))
    return render_template("admin/contestants.html", form=form, contestants=contestants)


@bp.route("/admin/contestants/delete/<int:contestant_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_delete_contestant(contestant_id):
    contestant = Contestant.query.get_or_404(contestant_id)
    db.session.delete(contestant)
    db.session.commit()
    flash("Contestant deleted.", "success")
    return redirect(url_for("bp.admin_contestants"))


@bp.route("/admin/criteria", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_criteria():
    form = AddCriterionForm()
    criteria = Criterion.query.order_by(Criterion.id).all()
    if form.validate_on_submit():
        current_total = db.session.query(func.coalesce(func.sum(Criterion.weight), 0)).scalar() or 0
        new_weight = form.weight.data or 0
        if current_total + new_weight > 100:
            flash("Total criteria weight cannot exceed 100%.", "warning")
            return redirect(url_for("bp.admin_criteria"))
        criterion = Criterion(
            name=form.name.data.strip(),
            weight=new_weight,
        )
        db.session.add(criterion)
        db.session.commit()
        flash("Criteria added.", "success")
        return redirect(url_for("bp.admin_criteria"))
    return render_template("admin/criteria.html", form=form, criteria=criteria)


@bp.route("/admin/criteria/activate/<int:criterion_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_activate_criterion(criterion_id):
    criterion = Criterion.query.get_or_404(criterion_id)
    active = Criterion.query.filter_by(is_active=True).first()
    if criterion.is_locked:
        flash("Cannot activate a locked criteria.", "warning")
    elif active and active.id != criterion_id:
        flash("Another criteria is already active. Lock it before activating a new one.", "warning")
    else:
        Criterion.query.update({Criterion.is_active: False})
        criterion.is_active = True
        db.session.commit()
        flash("Criteria activated.", "success")
    return redirect(url_for("bp.admin_criteria"))


@bp.route("/admin/criteria/lock/<int:criterion_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_lock_criterion(criterion_id):
    criterion = Criterion.query.get_or_404(criterion_id)
    judge_count = User.query.filter_by(role="judge").count()
    contestant_count = Contestant.query.count()
    if judge_count and contestant_count:
        expected_scores = judge_count * contestant_count
        actual_scores = Score.query.filter_by(criterion_id=criterion.id).count()
        if actual_scores < expected_scores:
            flash("Cannot lock criteria while some judges still have missing scores.", "warning")
            return redirect(url_for("bp.admin_criteria"))
    criterion.is_active = False
    criterion.is_locked = True
    db.session.commit()
    flash("Criteria locked.", "success")
    return redirect(url_for("bp.admin_criteria"))


@bp.route("/admin/criteria/delete/<int:criterion_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_delete_criterion(criterion_id):
    criterion = Criterion.query.get_or_404(criterion_id)
    db.session.delete(criterion)
    db.session.commit()
    flash("Criteria deleted.", "success")
    return redirect(url_for("bp.admin_criteria"))


@bp.route("/admin/competition", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_competition():
    event_form = AddEventForm(prefix="event")
    competition_form = AddCompetitionForm(prefix="competition")
    events = Event.query.order_by(Event.created_at.desc()).all()
    competition_form.event_id.choices = [(e.id, e.title) for e in events]
    competitions = Competition.query.order_by(Competition.id.desc()).all()

    if event_form.validate_on_submit() and event_form.submit.data:
        event = Event(title=event_form.title.data.strip())
        db.session.add(event)
        db.session.commit()
        flash("Event created.", "success")
        return redirect(url_for("bp.admin_competition"))

    if competition_form.validate_on_submit() and competition_form.submit.data:
        competition = Competition(
            title=competition_form.title.data.strip(),
            event_id=competition_form.event_id.data,
        )
        db.session.add(competition)
        db.session.commit()
        flash("Competition created.", "success")
        return redirect(url_for("bp.admin_competition"))

    return render_template(
        "admin/competition.html",
        event_form=event_form,
        competition_form=competition_form,
        events=events,
        competitions=competitions,
    )


@bp.route("/admin/event/close/<int:event_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_close_event(event_id):
    event = Event.query.get_or_404(event_id)
    event.is_closed = True
    db.session.commit()
    flash("Event closed and moved to history.", "success")
    return redirect(url_for("bp.admin_history"))


@bp.route("/admin/history")
@login_required
@role_required("admin")
def admin_history():
    events = Event.query.filter_by(is_closed=True).order_by(Event.created_at.desc()).all()
    return render_template("admin/history.html", events=events)


@bp.route("/admin/scores")
@login_required
@role_required("admin")
def admin_scores():
    criteria, results = _compute_results()
    grouping_enabled = _is_grouping_enabled()
    grouped_results = _split_results(results) if grouping_enabled else _split_by_gender(results)
    judge_breakdown = _compute_judge_breakdown(criteria, grouping_enabled)
    return render_template(
        "admin/scores.html",
        results=results,
        criteria=criteria,
        grouping_enabled=grouping_enabled,
        grouped_results=grouped_results,
        judge_breakdown=judge_breakdown,
    )


@bp.route("/admin/results")
@login_required
@role_required("admin")
def admin_results():
    criteria, results = _compute_results()
    grouping_enabled = _is_grouping_enabled()
    grouped_results = _split_results(results) if grouping_enabled else _split_by_gender(results)
    return render_template(
        "admin/results.html",
        results=results,
        criteria=criteria,
        grouping_enabled=grouping_enabled,
        grouped_results=grouped_results,
    )


@bp.route("/admin/results/pdf")
@login_required
@role_required("admin")
def admin_results_pdf():
    criteria, results = _compute_results()
    grouping_enabled = _is_grouping_enabled()
    if grouping_enabled:
        grouped_results = _split_results(results)
        pdf = build_grouped_results_pdf("MSEUF Elementary Results", criteria, grouped_results)
    else:
        grouped_results = _split_by_gender(results)
        pdf = build_gender_results_pdf("MSEUF Elementary Results", criteria, grouped_results)
    return send_file(pdf, download_name="results.pdf", as_attachment=True)


@bp.route("/admin/results/pdf/primary")
@login_required
@role_required("admin")
def admin_results_pdf_primary():
    criteria, results = _compute_results()
    grouped_results = _split_results(results)
    pdf = build_gender_results_pdf(
        "MSEUF Elementary Results - Primary",
        criteria,
        grouped_results.get("primary", {}),
    )
    return send_file(pdf, download_name="results_primary.pdf", as_attachment=True)


@bp.route("/admin/results/pdf/intermediate")
@login_required
@role_required("admin")
def admin_results_pdf_intermediate():
    criteria, results = _compute_results()
    grouped_results = _split_results(results)
    pdf = build_gender_results_pdf(
        "MSEUF Elementary Results - Intermediate",
        criteria,
        grouped_results.get("intermediate", {}),
    )
    return send_file(pdf, download_name="results_intermediate.pdf", as_attachment=True)


@bp.route("/admin/settings", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_settings():
    reset_form = ResetDbForm(prefix="reset")
    grouping_form = ResultsGroupingForm(prefix="grouping")
    if request.method == "GET":
        grouping_form.enable_grouping.data = _is_grouping_enabled()

    if reset_form.validate_on_submit() and reset_form.submit.data:
        _reset_database()
        flash("Database reset completed.", "success")
        return redirect(url_for("bp.admin_settings"))

    if grouping_form.validate_on_submit() and grouping_form.submit.data:
        _set_setting_value(
            RESULTS_GROUPING_KEY,
            "1" if grouping_form.enable_grouping.data else "0",
        )
        flash("Results grouping updated.", "success")
        return redirect(url_for("bp.admin_settings"))

    return render_template(
        "admin/settings.html",
        reset_form=reset_form,
        grouping_form=grouping_form,
    )


@bp.route("/judge/dashboard")
@login_required
@role_required("judge")
def judge_dashboard():
    female = Contestant.query.filter_by(gender="Female").order_by(Contestant.number).all()
    male = Contestant.query.filter_by(gender="Male").order_by(Contestant.number).all()
    criterion = Criterion.query.filter_by(is_active=True).first()
    form = JudgeScoreForm()
    form.criterion_id.data = str(criterion.id) if criterion else ""
    scored_ids = set()
    if criterion:
        scored = Score.query.filter_by(judge_id=g.user.id, criterion_id=criterion.id).all()
        scored_ids = {score.contestant_id for score in scored}
    return render_template(
        "judge/dashboard.html",
        female=female,
        male=male,
        criterion=criterion,
        form=form,
        scored_ids=scored_ids,
    )


@bp.route("/judge/score", methods=["POST"])
@login_required
@role_required("judge")
def judge_score():
    form = JudgeScoreForm()
    active = Criterion.query.filter_by(is_active=True).first()
    if not active:
        flash("No active criteria for scoring.", "warning")
        return redirect(url_for("bp.judge_dashboard"))

    if form.validate_on_submit():
        contestant_id = int(form.contestant_id.data)
        criterion_id = int(form.criterion_id.data)
        if criterion_id != active.id:
            flash("Criteria changed. Please reopen the modal.", "warning")
            return redirect(url_for("bp.judge_dashboard"))

        score = Score.query.filter_by(
            judge_id=g.user.id,
            contestant_id=contestant_id,
            criterion_id=criterion_id,
        ).first()
        if score:
            flash("You already submitted a score for this candidate.", "warning")
        else:
            score = Score(
                judge_id=g.user.id,
                contestant_id=contestant_id,
                criterion_id=criterion_id,
                value=form.value.data,
            )
            db.session.add(score)
            flash("Score submitted.", "success")
        if not score or score.id is None:
            db.session.commit()
    else:
        flash("Score must be between 0 and 10.", "danger")
    return redirect(url_for("bp.judge_dashboard"))


def _compute_results():
    criteria = Criterion.query.order_by(Criterion.id).all()
    score_rows = (
        db.session.query(
            Score.contestant_id,
            Score.criterion_id,
            func.coalesce(func.sum(Score.value), 0).label("total"),
            func.count(Score.id).label("count"),
        )
        .group_by(Score.contestant_id, Score.criterion_id)
        .all()
    )
    score_map = {}
    for row in score_rows:
        score_map[(row.contestant_id, row.criterion_id)] = {
            "sum": row.total,
            "count": row.count,
        }

    contestants = Contestant.query.order_by(Contestant.number).all()
    results = []
    for contestant in contestants:
        criteria_scores = []
        total = 0.0
        for criterion in criteria:
            info = score_map.get((contestant.id, criterion.id), {"sum": 0, "count": 0})
            raw_avg = info["sum"] / info["count"] if info["count"] else 0
            weighted = (raw_avg / 10) * criterion.weight if criterion.weight else 0
            criteria_scores.append({"raw": raw_avg, "weighted": weighted})
            total += weighted
        results.append(
            {
                "id": contestant.id,
                "number": contestant.number,
                "name": contestant.name,
                "gender": contestant.gender,
                "score": total,
                "criteria_scores": criteria_scores,
            }
        )

    results.sort(key=lambda item: item["score"], reverse=True)
    return criteria, results


def _parse_contestant_number(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _gender_key(value):
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized == "female":
            return "female"
        if normalized == "male":
            return "male"
    return "other"


def _split_results(results):
    grouped = {
        "primary": {"female": [], "male": [], "other": []},
        "intermediate": {"female": [], "male": [], "other": []},
        "other": {"female": [], "male": [], "other": []},
    }
    for row in results:
        number = _parse_contestant_number(row.get("number"))
        gender = _gender_key(row.get("gender"))
        if number in (1, 2, 3):
            group = "primary"
        elif number in (4, 5, 6):
            group = "intermediate"
        else:
            group = "other"

        grouped[group][gender].append(row)

    def _row_score(row):
        return row.get("score", row.get("total", 0))

    for group_key in grouped:
        for gender_key in grouped[group_key]:
            grouped[group_key][gender_key].sort(key=_row_score, reverse=True)

    return grouped


def _split_by_gender(results):
    grouped = {"female": [], "male": [], "other": []}
    for row in results:
        grouped[_gender_key(row.get("gender"))].append(row)

    def _row_score(row):
        return row.get("score", row.get("total", 0))

    for gender_key in grouped:
        grouped[gender_key].sort(key=_row_score, reverse=True)
    return grouped


def _compute_judge_breakdown(criteria, grouping_enabled):
    judges = (
        User.query.filter_by(role="judge")
        .order_by(User.full_name, User.username)
        .all()
    )
    contestants = Contestant.query.order_by(Contestant.number).all()
    if not judges or not contestants:
        return []

    judge_ids = [judge.id for judge in judges]
    score_rows = Score.query.filter(Score.judge_id.in_(judge_ids)).all()
    score_map = {
        (row.judge_id, row.contestant_id, row.criterion_id): row.value
        for row in score_rows
    }

    breakdown = []
    for judge in judges:
        rows = []
        for contestant in contestants:
            criteria_scores = []
            total = 0.0
            for criterion in criteria:
                raw = score_map.get((judge.id, contestant.id, criterion.id))
                if raw is None:
                    criteria_scores.append({"raw": None})
                    continue
                weighted = (raw / 10) * criterion.weight if criterion.weight else 0
                criteria_scores.append({"raw": raw, "weighted": weighted})
                total += weighted

            rows.append(
                {
                    "number": contestant.number,
                    "name": contestant.name,
                    "gender": contestant.gender,
                    "criteria_scores": criteria_scores,
                    "total": total,
                }
            )

        grouped_rows = _split_results(rows) if grouping_enabled else _split_by_gender(rows)
        breakdown.append({"judge": judge, "rows": rows, "grouped_rows": grouped_rows})

    return breakdown


def _get_setting_value(key, default=None):
    setting = AppSetting.query.filter_by(key=key).first()
    if setting is None:
        return default
    return setting.value


def _set_setting_value(key, value):
    setting = AppSetting.query.filter_by(key=key).first()
    if setting is None:
        setting = AppSetting(key=key, value=value)
    else:
        setting.value = value
    db.session.add(setting)
    db.session.commit()


def _is_grouping_enabled():
    return _get_setting_value(RESULTS_GROUPING_KEY, "0") == "1"


def _reset_database():
    main_admin = User.query.filter_by(is_main_admin=True).first()
    admin_snapshot = None
    if main_admin:
        admin_snapshot = {
            "username": main_admin.username,
            "password_hash": main_admin.password_hash,
            "role": main_admin.role,
            "is_main_admin": True,
        }
    db.drop_all()
    db.create_all()
    if admin_snapshot:
        restored = User(**admin_snapshot)
        db.session.add(restored)
        db.session.commit()
    else:
        default_admin = User(username="admin", role="admin", is_main_admin=True)
        default_admin.set_password("admin123")
        db.session.add(default_admin)
        db.session.commit()


def _save_contestant_photo(photo):
    _, ext = os.path.splitext(photo.filename)
    safe_name = f"{uuid.uuid4().hex}{ext.lower()}"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], safe_name)
    photo.save(path)
    return safe_name
