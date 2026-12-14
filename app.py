import base64
import hmac
import os
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, request, session, url_for
from flask_oauthlib.client import OAuth

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or "dev-secret-key-change-me"

# Hardcoded Basic Auth credentials for grade editing
BASIC_AUTH_USERNAME = "admin"
BASIC_AUTH_PASSWORD = "flask2025"

# In-memory storage for students
students = []
next_student_id = 1

# Google OAuth 2.0 configuration (flask-oauthlib)
oauth = OAuth(app)
google = oauth.remote_app(
    "google",
    consumer_key=os.getenv("GOOGLE_CLIENT_ID") or "MISSING_GOOGLE_CLIENT_ID",
    consumer_secret=os.getenv("GOOGLE_CLIENT_SECRET") or "MISSING_GOOGLE_CLIENT_SECRET",
    request_token_params={"scope": "email profile"},
    base_url="https://www.googleapis.com/oauth2/v1/",
    request_token_url=None,
    access_token_method="POST",
    access_token_url="https://oauth2.googleapis.com/token",
    authorize_url="https://accounts.google.com/o/oauth2/auth",
)


@google.tokengetter
def get_google_oauth_token():
    return session.get("google_token")


def _unauthorized_basic_response():
    response = jsonify({"error": "Unauthorized. Valid Basic Auth credentials required."})
    response.status_code = 401
    response.headers["WWW-Authenticate"] = 'Basic realm="Student Grades API"'
    return response


def requires_basic_auth(func):
    """Custom decorator validating HTTP Basic Authentication via Authorization header."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Basic "):
            return _unauthorized_basic_response()

        encoded_credentials = auth_header.split(" ", 1)[1].strip()
        try:
            decoded = base64.b64decode(encoded_credentials).decode("utf-8")
            username, password = decoded.split(":", 1)
        except (ValueError, UnicodeDecodeError):
            return _unauthorized_basic_response()

        valid_user = hmac.compare_digest(username, BASIC_AUTH_USERNAME)
        valid_pass = hmac.compare_digest(password, BASIC_AUTH_PASSWORD)
        if not (valid_user and valid_pass):
            return _unauthorized_basic_response()

        return func(*args, **kwargs)

    return wrapper


def _find_student(student_id):
    return next((student for student in students if student["id"] == student_id), None)


# --- CRUD Endpoints ---


@app.route("/students", methods=["GET"])
def get_students():
    if not students:
        return jsonify({"error": "No students found"}), 404
    return jsonify(students), 200


@app.route("/students/<int:student_id>", methods=["GET"])
def get_student(student_id):
    student = _find_student(student_id)
    if student is None:
        return jsonify({"error": "Student not found"}), 404
    return jsonify(student), 200


@app.route("/students", methods=["POST"])
def create_student():
    global next_student_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON payload"}), 400

    first_name = data.get("first_name")
    last_name = data.get("last_name")
    grade = data.get("grade")

    if not first_name or not last_name or grade is None:
        return (
            jsonify({"error": "Fields 'first_name', 'last_name', and 'grade' are required"}),
            400,
        )

    try:
        grade_value = float(grade)
    except (TypeError, ValueError):
        return jsonify({"error": "Field 'grade' must be a number"}), 400

    student = {
        "id": next_student_id,
        "first_name": str(first_name),
        "last_name": str(last_name),
        "grade": grade_value,
    }
    students.append(student)
    next_student_id += 1

    return jsonify({"id": student["id"], "message": "Created"}), 201


@app.route("/students/<int:student_id>", methods=["PUT"])
@requires_basic_auth
def update_student_grade(student_id):
    student = _find_student(student_id)
    if student is None:
        return jsonify({"error": "Student not found"}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "grade" not in data:
        return jsonify({"error": "Field 'grade' is required"}), 400

    try:
        grade_value = float(data["grade"])
    except (TypeError, ValueError):
        return jsonify({"error": "Field 'grade' must be a number"}), 400

    student["grade"] = grade_value
    return jsonify(student), 200


@app.route("/students/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):
    student = _find_student(student_id)
    if student is None:
        return jsonify({"error": "Student not found"}), 404

    students.remove(student)
    return jsonify({"id": student_id, "message": "Deleted"}), 200


# --- Google OAuth 2.0 Endpoints ---


@app.route("/login", methods=["GET"])
def login():
    return google.authorize(callback="https://localhost:5000/callback")


@app.route("/callback", methods=["GET"])
def oauth_callback():
    resp = google.authorized_response()
    if resp is None or resp.get("access_token") is None:
        error_reason = request.args.get("error_reason") or request.args.get("error", "unknown")
        error_description = request.args.get("error_description", "Access denied")
        return (
            jsonify(
                {
                    "error": "OAuth authorization failed",
                    "reason": error_reason,
                    "description": error_description,
                }
            ),
            401,
        )

    session["google_token"] = (resp["access_token"], "")
    return redirect(url_for("google_profile"))


@app.route("/google-profile", methods=["GET"])
def google_profile():
    if "google_token" not in session:
        return jsonify({"error": "Unauthorized. Please log in via /login."}), 401

    me = google.get("userinfo")
    if me.status != 200 or not isinstance(me.data, dict) or "email" not in me.data:
        session.pop("google_token", None)
        return jsonify({"error": "Failed to fetch Google user profile"}), 401

    return jsonify({"email": me.data["email"]}), 200


if __name__ == "__main__":
    app.run(host="localhost", port=5000, ssl_context="adhoc", debug=True)
