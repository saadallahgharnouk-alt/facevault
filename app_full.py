"""Canonical FaceVault development Flask app. Use the dedicated fictional database."""
from datetime import date, datetime, time, timedelta, timezone
from functools import wraps
from pathlib import Path
from threading import Lock, Thread
import json
import os
import secrets

import click
from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import selectinload

from facevault_attendance import (
    AttendanceError, WORK_ZONE, attendance_summary, attendance_trend, local_today, period_bounds,
    record_attendance, scoped_events,
)
from facevault_api import reports
from facevault_services import attendance
from facevault_chat import ASSISTANT_NAME, answer_question, conversation_messages
from facevault_data import Account, AttendanceEvent, Employee, RecognitionAttempt, db
from facevault_demo import seed_showcase
from facevault_rag import PolicyUnavailable, build_index, ollama_answer, ollama_chat, policy_answer
from facevault_vision import VisionError, closest_face, extract_faces, validated_encoding


def create_app(test_config=None, *, warm_policy=False):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("FACEVAULT_DEV_SECRET") or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI="sqlite:///facevault_development_only.db",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        EXTRACT_FACES=extract_faces,
        POLICY_EMBEDDINGS=os.getenv("FACEVAULT_EMBEDDINGS", "offline"),
        POLICY_GENERATOR=os.getenv("FACEVAULT_GENERATOR", "extractive"),
        OLLAMA_MODEL=os.getenv("FACEVAULT_OLLAMA_MODEL", "qwen2.5:1.5b"),
    )
    if test_config:
        if not test_config.get("TESTING") or test_config.get("SQLALCHEMY_DATABASE_URI") != "sqlite:///:memory:":
            raise ValueError("Test configuration requires an in-memory SQLite database.")
        app.config.update(test_config)
    if not app.testing:
        Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    app.register_blueprint(reports)

    @app.after_request
    def protect_response(response):
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        if request.path.startswith("/api/"):
            app.logger.info(json.dumps({"event": "api_response", "route": request.endpoint,
                                        "status": response.status_code}))
        return response
    policy_index_lock = Lock()

    def get_policy_index():
        with policy_index_lock:
            if "policy_index" not in app.extensions:
                app.extensions["policy_index"] = build_index(
                    embedding_mode=app.config["POLICY_EMBEDDINGS"]
                )
            return app.extensions["policy_index"]

    def warm_policy_index():
        try:
            get_policy_index()
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            app.logger.warning("Policy warm-up failed (%s). The assistant can retry on demand.",
                               type(error).__name__)

    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")

    with app.app_context():
        event.listen(db.engine, "connect", enable_foreign_keys)

    login_manager = LoginManager(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(Account, int(user_id)) if user_id.isdecimal() else None

    def fail(message, status):
        if request.path.startswith("/api/"):
            return jsonify(error=message), status
        return render_template("dev_panel.html", title="FaceVault", error=message), status

    @login_manager.unauthorized_handler
    def signed_out():
        if request.path.startswith("/api/"):
            return fail("Sign in first.", 401)
        return redirect(url_for("login"))

    def admin_required(view):
        @wraps(view)
        @login_required
        def decorated(*args, **kwargs):
            if current_user.role != "admin":
                return fail("Administrator access required.", 403)
            return view(*args, **kwargs)
        return decorated

    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    app.jinja_env.globals.update(csrf_token=csrf_token, assistant_name=ASSISTANT_NAME)

    @app.before_request
    def verify_csrf():
        # The professional layout still uses Flask static assets. Legacy media stays private.
        if request.endpoint == "static":
            filename = request.view_args.get("filename", "")
            if filename not in {
                "facevault_dev.js", "facevault_workspace.css", "cyberpunk_command_bg.png", "gaming_window_pattern.png",
                "images/face_detection_icon.png", "images/hero_background.png", "images/upload_illustration.png",
            }:
                abort(404)
        if request.method == "POST":
            if request.path.startswith("/api/") and not current_user.is_authenticated:
                return signed_out()
            token = request.headers.get("X-CSRF-Token") or request.form.get("csrf", "")
            if not session.get("csrf") or not secrets.compare_digest(
                session["csrf"].encode("utf-8"), token.encode("utf-8")
            ):
                return fail("Refresh the page and try again.", 400)

    @app.errorhandler(413)
    def body_limit(_):
        return fail("The request exceeds the 8 MB limit.", 413)

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        app.logger.error("Development database operation failed (%s)", type(error).__name__)
        return fail("Database operation failed. Initialize the development database if needed.", 503)

    @app.errorhandler(attendance.InvalidData)
    def invalid_data(error):
        return fail(str(error), 400)

    @app.errorhandler(AttendanceError)
    def attendance_error(error):
        return fail(str(error), error.status)

    @app.errorhandler(VisionError)
    def vision_error(error):
        return fail(str(error), 422)

    def image_faces():
        image = request.files.get("photo")
        if image is None or not image.filename:
            raise VisionError("Choose an image.")
        try:
            return app.config["EXTRACT_FACES"](image.stream)
        except VisionError:
            raise
        except (ImportError, RuntimeError) as error:
            app.logger.error("Vision inference failed (%s)", type(error).__name__)
            raise AttendanceError("The local recognition runtime could not process the image.", 503) from error

    def gallery(employee_number=None):
        query = select(Employee.number, Employee.encoding).order_by(Employee.number)
        if employee_number is not None:
            query = query.where(Employee.number == employee_number)
        return [(number, descriptor) for number, descriptor in db.session.execute(query) if descriptor is not None]

    def employee_param(value):
        if not value:
            return None
        if not value.isascii() or not value.isdecimal() or len(value) > 9 or int(value) < 1:
            raise AttendanceError("Enter a positive employee number with at most nine digits.")
        return int(value)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("index"))
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if not 1 <= len(username) <= 80 or not 1 <= len(password) <= 128:
                return fail("Enter a valid username and password.", 400)
            account = db.session.scalar(select(Account).where(Account.username == username))
            if not account or not account.check_password(password):
                return render_template("dev_login.html", error="Invalid login."), 401
            session.clear()
            login_user(account)
            return redirect(url_for("index"), code=303)
        return render_template("dev_login.html")

    @app.post("/logout")
    @login_required
    def logout():
        logout_user()
        session.clear()
        return redirect(url_for("login"), code=303)

    @app.get("/")
    @login_required
    def index():
        return redirect(url_for("admin" if current_user.role == "admin" else "capture"))

    @app.get("/admin")
    @admin_required
    def admin():
        today = local_today()
        day_start, day_end = period_bounds(today, "day")
        month_start, month_end = period_bounds(today, "month")
        daily = scoped_events(current_user, day_start, day_end)
        monthly = scoped_events(current_user, month_start, month_end)
        trend = attendance_trend(current_user, today)
        peak = max(1, max(day["check_ins"] + day["check_outs"] for day in trend))
        sample_window = scoped_events(current_user, min(month_start, trend[0]["date"]), month_end)
        has_sample_data = db.session.scalar(
            sample_window.with_only_columns(AttendanceEvent.id)
            .where(AttendanceEvent.origin.in_(("seed", "demo"))).limit(1)
        ) is not None
        events = db.session.execute(
            daily.options(selectinload(AttendanceEvent.employee))
            .order_by(AttendanceEvent.occurred_at.desc(), AttendanceEvent.id.desc()).limit(7)
        ).scalars().all()
        return render_template(
            "dev_admin.html", today=today, daily=attendance_summary(daily),
            monthly=attendance_summary(monthly), trend=trend, peak=peak,
            events=events, attempts=RecognitionAttempt.query.count(), has_sample_data=has_sample_data,
        )

    @app.route("/register", methods=["GET", "POST"])
    @admin_required
    def register():
        if request.method == "GET":
            return render_template("dev_register.html")
        number = employee_param(request.form.get("employee_number"))
        if number is None:
            return fail("Employee number is required.", 400)
        employee = db.session.get(Employee, number)
        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if employee is None and (not 1 <= len(name) <= 100 or not 1 <= len(username) <= 80
                                 or not 12 <= len(password) <= 128):
            return fail("New employee needs a name, username and password of at least 12 characters.", 400)
        faces = image_faces()
        if len(faces) != 1:
            raise VisionError("Enrollment requires exactly one detected face.")
        descriptor, _ = faces[0]
        if employee is None:
            employee = Employee(number=number, name=name)
            account = Account(username=username, role="employee", employee=employee)
            account.set_password(password)
            db.session.add(account)
        employee.encoding = validated_encoding(descriptor).tolist()
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return fail("An employee number or username is already in use.", 409)
        flash("Enrollment saved. The source photo was discarded.", "success")
        return redirect(url_for("register"), code=303)

    @app.route("/upload", methods=["GET", "POST"])
    @admin_required
    def upload():
        if request.method == "GET":
            return render_template("dev_upload.html")
        faces = image_faces()
        references = gallery() if faces else []
        results = []
        for descriptor, (top, right, bottom, left) in faces:
            match = closest_face(descriptor, references)
            results.append({
                "employee_number": match[0] if match else None, "distance": match[1] if match else None,
                "box": [top, right, bottom, left],
            })
        db.session.add(RecognitionAttempt(
            account_id=current_user.id, detected_faces=len(results),
            matched_faces=sum(face["employee_number"] is not None for face in results),
        ))
        db.session.commit()
        return render_template(
            "dev_upload.html", results=results, no_reference=bool(faces) and not references
        )

    @app.get("/capture")
    @login_required
    def capture():
        return render_template("dev_capture.html")

    @app.route("/api/attendance", methods=["GET", "POST"])
    @login_required
    def api_attendance():
        if request.method == "POST":
            kind = request.form.get("kind")
            if kind not in {"check-in", "check-out"}:
                raise AttendanceError("Choose check-in or check-out.")
            faces = image_faces()
            if len(faces) != 1:
                raise VisionError("Attendance requires exactly one detected face.")
            subject = None if current_user.role == "admin" else current_user.employee_number
            match = closest_face(faces[0][0], gallery(subject))
            if match is None:
                raise VisionError("The face could not be verified.")
            number, _ = match
            return jsonify(event=record_attendance(number, kind).to_dict()), 201
        try:
            raw_day = request.args.get("date")
            day = date.fromisoformat(raw_day) if raw_day else local_today()
            start, end = period_bounds(day, request.args.get("period", "day"))
        except (ValueError, OverflowError) as error:
            if isinstance(error, AttendanceError):
                raise
            raise AttendanceError("Use a valid YYYY-MM-DD date.") from error
        number = employee_param(request.args.get("employee"))
        query = scoped_events(current_user, start, end, number)
        rows = db.session.execute(query.order_by(AttendanceEvent.occurred_at.desc()).limit(101)).scalars().all()
        return jsonify(
            start=start.isoformat(), end_exclusive=end.isoformat(), summary=attendance_summary(query),
            events=[row.to_dict() for row in rows[:100]], truncated=len(rows) > 100,
        )

    @app.get("/chat")
    @login_required
    def chat():
        return render_template("dev_chat.html")

    @app.post("/api/chat")
    @login_required
    def api_chat():
        data = request.get_json(silent=True)
        question = data.get("question") if isinstance(data, dict) else None
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
            return fail("Enter a message between 1 and 500 characters.", 400)
        history = data.get("history", [])
        if not isinstance(history, list) or len(history) > 6 or any(
            not isinstance(turn, dict)
            or turn.get("role") not in ("user", "assistant")
            or not isinstance(turn.get("content"), str)
            or not 1 <= len(turn["content"].strip()) <= 1200
            for turn in history
        ):
            return fail("Conversation history is invalid. Start a new chat and try again.", 400)

        def ask_general(text):
            model = app.config["OLLAMA_MODEL"]
            if not model:
                raise PolicyUnavailable("Configure a local Ollama model for general chat.")
            turns = [{"role": turn["role"], "content": turn["content"]} for turn in history]
            return {"mode": "general", "answer": ollama_chat(conversation_messages(text, turns), model),
                    "generator": "local-llm", "sources": []}

        def ask_policy(text):
            try:
                index = get_policy_index()
                generate = None
                if app.config["POLICY_GENERATOR"] == "ollama":
                    model = app.config["OLLAMA_MODEL"]
                    if not model:
                        raise PolicyUnavailable("Set the local Ollama model name.")

                    def generate(messages):
                        return ollama_answer(messages, model)
                elif app.config["POLICY_GENERATOR"] != "extractive":
                    raise PolicyUnavailable("Use the extractive or ollama generator.")
                return policy_answer(index, text, generate)
            except PolicyUnavailable:
                raise
            except (ImportError, OSError, RuntimeError, ValueError) as error:
                app.logger.warning("Policy dependencies or model unavailable (%s)", type(error).__name__)
                raise PolicyUnavailable("Install the RAG dependencies or enable cached embeddings.") from error

        try:
            return jsonify(answer_question(question.strip(), current_user, local_today(), ask_policy, ask_general))
        except PolicyUnavailable as error:
            return fail(str(error), 503)

    @app.get("/health")
    def health():
        return jsonify(status="alive")

    @app.template_filter("workspace_time")
    def workspace_time(when):
        return when.replace(tzinfo=timezone.utc).astimezone(WORK_ZONE).strftime("%H:%M")

    @app.cli.command("seed-showcase")
    def seed_showcase_command():
        """Add two weeks of explicitly fictional attendance to the development database."""
        db.create_all()
        count = seed_showcase(local_today())
        click.echo(f"Added {count} fictional attendance events. Existing entries were retained.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Initialize only the development DB and add fictional accounts and events."""
        db.create_all()
        if db.session.scalar(select(Account.id).limit(1)) is not None:
            click.echo("Development database already initialized. No rows changed.")
            return
        password = os.getenv("FACEVAULT_DEMO_PASSWORD") or click.prompt("Choose a fictional demo password (12+ characters)",
                                hide_input=True, confirmation_prompt=True)
        if not 12 <= len(password) <= 128:
            raise click.ClickException("Use 12 to 128 characters.")
        admin = Account(username="demo-admin", role="admin")
        admin.set_password(password)
        db.session.add(admin)
        today = local_today()
        for number, name, minute in [(104, "Casey Example", 0), (105, "Morgan Example", 10)]:
            employee = Employee(number=number, name=name)
            account = Account(username=f"demo-{number}", role="employee", employee=employee)
            account.set_password(password)
            db.session.add(account)
            for offset in (0, 1, 7):
                day = today - timedelta(days=offset)
                when = datetime.combine(day, time(9, minute), WORK_ZONE)
                db.session.add(AttendanceEvent(
                    employee=employee, work_date=day, kind="check-in", late=minute > 0, origin="seed",
                    occurred_at=when.astimezone(timezone.utc).replace(tzinfo=None),
                ))
                if offset:
                    when = datetime.combine(day, time(17), WORK_ZONE)
                    db.session.add(AttendanceEvent(
                        employee=employee, work_date=day, kind="check-out", late=False, origin="seed",
                        occurred_at=when.astimezone(timezone.utc).replace(tzinfo=None),
                    ))
        db.session.commit()
        click.echo("Initialized the development database with fictional accounts and events.")

    if warm_policy and app.config["POLICY_EMBEDDINGS"] == "minilm":
        Thread(target=warm_policy_index, name="policy-warmup", daemon=True).start()
    return app


app = create_app(warm_policy=__name__ == "__main__")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
