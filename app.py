from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
import bcrypt

app = Flask(__name__)

# SECRET KEY
app.secret_key = "secret123"

# UPLOAD FOLDER
UPLOAD_FOLDER = "static/uploads"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# DATABASE CONNECTION
def get_db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


# HOME
@app.route("/")
def home():
    return render_template("index.html")


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        bio = request.form.get("bio")
        file = request.files.get("image")

        # PASSWORD MATCH CHECK
        if password != confirm_password:
            flash("Passwords do not match!", "error")
            return redirect("/register")

        conn = get_db_connection()

        # DUPLICATE EMAIL CHECK
        existing_user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing_user:
            conn.close()
            flash("Email already exists!", "error")
            return redirect("/register")

        image = "default.png"

        hashed_password = bcrypt.hashpw(
            password.encode('utf-8'),
            bcrypt.gensalt()
        ).decode('utf-8')

        if file and file.filename != "":
            image = file.filename
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], image))

        conn.execute(
            """
            INSERT INTO users (name, email, password, bio, image)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, email, hashed_password, bio, image)
        )

        conn.commit()
        conn.close()

        flash("Account created successfully!", "success")
        return redirect("/login")

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and bcrypt.checkpw(
            password.encode('utf-8'),
            user["password"].encode('utf-8')
        ):
            session["user_id"] = user["id"]
            flash("Login Successful!", "success")
            return redirect("/portfolio")

        flash("Invalid Email or Password", "error")
        return redirect("/login")

    return render_template("login.html")


# PORTFOLIO
@app.route("/portfolio")
def portfolio():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    projects = conn.execute(
        "SELECT * FROM projects WHERE user_id = ?",
        (user_id,)
    ).fetchall()

    conn.close()

    return render_template("portfolio.html", user=user, projects=projects)


# CONTACT
@app.route("/contact")
def contact():
    return render_template("contact.html")


# ABOUT
@app.route("/about")
def about():
    return render_template("about.html")

# PUBLIC PORTFOLIO
@app.route("/user/<int:user_id>")
def public_portfolio(user_id):

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    projects = conn.execute(
        "SELECT * FROM projects WHERE user_id = ?",
        (user_id,)
    ).fetchall()

    conn.close()

    if not user:
        flash("User not found!", "error")
        return redirect("/")

    return render_template(
        "public_portfolio.html",
        user=user,
        projects=projects
    )
# ADD PROJECT
@app.route("/add_project", methods=["GET", "POST"])
def add_project():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    if request.method == "POST":

        title = request.form.get("title")
        description = request.form.get("description")
        github = request.form.get("github")
        live = request.form.get("live")
        file = request.files.get("image")

        image = "default_project.png"

        if file and file.filename != "":
            image = file.filename
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], image))

        conn.execute(
            """
            INSERT INTO projects
            (user_id, title, description, github, live, image)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, title, description, github, live, image)
        )

        conn.commit()
        conn.close()

        return redirect("/portfolio")

    conn.close()

    return render_template("add_project.html", user=user)


# DELETE PROJECT (SECURE)
@app.route("/delete_project/<int:project_id>")
def delete_project(project_id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    project = conn.execute(
        "SELECT * FROM projects WHERE id = ?",
        (project_id,)
    ).fetchone()

    if not project or project["user_id"] != session["user_id"]:
        conn.close()
        flash("Unauthorized action!", "error")
        return redirect("/portfolio")

    conn.execute(
        "DELETE FROM projects WHERE id = ?",
        (project_id,)
    )

    conn.commit()
    conn.close()

    flash("Project deleted successfully!", "success")
    return redirect("/portfolio")


# EDIT PROFILE (SECURE)
@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    if request.method == "POST":

        if user["id"] != session["user_id"]:
            flash("Unauthorized access!", "error")
            return redirect("/portfolio")

        name = request.form.get("name")
        bio = request.form.get("bio")
        image = user["image"]

        file = request.files.get("image")

        if file and file.filename != "":
            image = file.filename
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], image))

        conn.execute(
            """
            UPDATE users
            SET name = ?,
                bio = ?,
                image = ?
            WHERE id = ?
            """,
            (name, bio, image, user_id)
        )

        conn.commit()
        conn.close()

        return redirect("/portfolio")

    conn.close()

    return render_template("edit_profile.html", user=user)


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# RUN APP
if __name__ == "__main__":
  if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)