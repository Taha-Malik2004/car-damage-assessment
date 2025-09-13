import os
import sqlite3
import time
from os.path import join, dirname, realpath
from flask import (
    Flask, request, redirect, url_for, send_from_directory,
    render_template, flash, session
)
from werkzeug.utils import secure_filename

# import your pipeline function
from pipeline.pipeline import pipe

# ---------- Config ----------
BASE_DIR = dirname(realpath(__file__))
UPLOAD_FOLDER = join(BASE_DIR, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = 'replace-with-a-secure-random-key'  # change for production
app.config['MAX_CONTENT_LENGTH'] = 12 * 1024 * 1024  # 12 MB max upload

# ---------- Helpers ----------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_user(username, vehicle_number, phone):
    """Return the user row or None. Row layout: (id, username, vehicle_number, phone, role)"""
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND vehicle_number=? AND phone=?",
              (username, vehicle_number, phone))
    user = c.fetchone()
    conn.close()
    return user

# ---------- Routes ----------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        vehicle_number = request.form.get("vehicle_number", "").strip()
        phone = request.form.get("phone", "").strip()

        if not (username and vehicle_number and phone):
            flash("Please fill all fields.")
            return render_template("login.html")

        user = get_user(username, vehicle_number, phone)
        if user:
            # user is tuple: (id, username, vehicle_number, phone, role)
            session["user"] = {
                "id": user[0],
                "username": user[1],
                "vehicle_number": user[2],
                "phone": user[3],
                "role": user[4]
            }
            flash("✅ Entered details are valid")

            if user[4] == "admin":
                return redirect(url_for("admin_dashboard"))
            else:
                return redirect(url_for("home"))

        flash("❌ Invalid details. Please try again.")
    return render_template("login.html")


@app.route("/home")
def home():
    if "user" not in session:
        return redirect(url_for("login"))
    # You can pass session user to template if you want to personalize UI
    return render_template("index.html", user=session.get("user"))


@app.route("/assessment", methods=["POST"])
def upload_and_classify():
    # ensure logged in
    if "user" not in session:
        flash("Please log in first.")
        return redirect(url_for("login"))

    # check file in request
    if 'file' not in request.files:
        flash("No file part. Please upload an image.")
        return redirect(url_for("home"))

    file = request.files['file']
    if not file or file.filename == "":
        flash("No file selected.")
        return redirect(url_for("home"))

    if not allowed_file(file.filename):
        flash("Invalid file type. Allowed: png, jpg, jpeg, gif")
        return redirect(url_for("home"))

    # save with timestamp to avoid caching/overwrites
    safe_name = secure_filename(file.filename)
    name, ext = os.path.splitext(safe_name)
    timestamp = int(time.time() * 1000)
    filename = f"{name}_{timestamp}{ext}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    try:
        file.save(filepath)
    except Exception as e:
        app.logger.exception("Could not save uploaded file")
        flash("Error saving file. Check server logs.")
        return redirect(url_for("home"))

    # call pipeline
    try:
        result = pipe(filepath)
    except Exception as e:
        app.logger.exception("Pipeline error")
        flash("Error while processing the image. Check server logs.")
        return redirect(url_for("home"))

    # render results page (results.html uses url_for('uploaded_file', filename=...))
    return render_template("results.html", result=result, filename=filename)


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded images from the uploads folder."""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=False)


@app.route("/admin")
def admin_dashboard():
    if "user" not in session or session["user"].get("role") != "admin":
        flash("Access denied! Admins only.")
        return redirect(url_for("login"))

    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT id, username, vehicle_number, phone, role FROM users")
    users = c.fetchall()
    conn.close()
    return render_template("admin.html", users=users)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))


# ---------- Run ----------
if __name__ == "__main__":
    # debug=True is fine for local dev; set to False for production.
    app.run(debug=True, use_reloader=True)
