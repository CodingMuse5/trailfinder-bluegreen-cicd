import os

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, url_for

from trails import DIFFICULTIES, TRAILS

# Set by the deploy script, so we can always tell which copy (blue/green) is answering.
APP_VERSION = os.environ.get("APP_VERSION", "dev")
APP_COLOR = os.environ.get("APP_COLOR", "local")


def search_trails(query="", difficulty=""):
    query = query.strip().lower()
    results = []
    for trail in TRAILS:
        if difficulty and trail["difficulty"] != difficulty:
            continue
        haystack = f'{trail["name"]} {trail["region"]} {trail["description"]}'.lower()
        if query and query not in haystack:
            continue
        results.append(trail)
    return results


def validate_feedback(form):
    errors = {}
    if not form.get("name", "").strip():
        errors["name"] = "Please enter your name."
    email = form.get("email", "").strip()
    if "@" not in email or "." not in email.split("@")[-1]:
        errors["email"] = "Please enter a valid email address."
    if len(form.get("message", "").strip()) < 10:
        errors["message"] = "Message must be at least 10 characters."
    return errors


def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret")
    app.config["FEEDBACK"] = []

    @app.context_processor
    def inject_build_info():
        return {"app_version": APP_VERSION, "app_color": APP_COLOR}

    @app.after_request
    def add_build_headers(response):
        response.headers["X-App-Version"] = APP_VERSION
        response.headers["X-App-Color"] = APP_COLOR
        return response

    @app.get("/")
    def index():
        query = request.args.get("q", "")
        difficulty = request.args.get("difficulty", "")
        if difficulty not in DIFFICULTIES:
            difficulty = ""
        return render_template(
            "index.html",
            trails=search_trails(query, difficulty),
            query=query,
            difficulty=difficulty,
            difficulties=DIFFICULTIES,
        )

    @app.get("/trails/<slug>")
    def trail_detail(slug):
        trail = next((t for t in TRAILS if t["slug"] == slug), None)
        if trail is None:
            abort(404)
        return render_template("trail.html", trail=trail)

    @app.route("/feedback", methods=["GET", "POST"])
    def feedback():
        if request.method == "GET":
            return render_template("feedback.html", errors={}, form={})

        errors = validate_feedback(request.form)
        if errors:
            return render_template("feedback.html", errors=errors, form=request.form), 400

        app.config["FEEDBACK"].append(dict(request.form))
        flash(f'Thanks {request.form["name"].strip()}, your feedback was sent!')
        return redirect(url_for("feedback"))

    @app.get("/health")
    def health():
        return jsonify(status="ok", version=APP_VERSION, color=APP_COLOR)

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
