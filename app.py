from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.utils import secure_filename
import sqlite3
import os
import bcrypt
import uuid
from dotenv import load_dotenv

app = Flask(__name__)
load_dotenv()

# SECRET KEY
app.secret_key = os.getenv("SECRET_KEY")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = True
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
# UPLOAD FOLDER
UPLOAD_FOLDER = "static/uploads"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# DATABASE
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

        # PASSWORD CHECK
        if password != confirm_password:

            flash(
                "Passwords do not match!",
                "error"
            )

            return redirect("/register")

        conn = get_db_connection()

        # EMAIL CHECK
        existing_user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing_user:

            conn.close()

            flash(
                "Email already exists!",
                "error"
            )

            return redirect("/register")

        # DEFAULT IMAGE
        image = "default.png"

        # HASH PASSWORD
        hashed_password = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        # IMAGE UPLOAD
        if file and file.filename != "":

            filename = secure_filename(file.filename)

            extension = (
                filename.rsplit(".", 1)[-1].lower()
                if "." in filename
                else ""
            )

            if extension not in ALLOWED_EXTENSIONS:

                conn.close()

                flash(
                    "Only PNG, JPG, JPEG, and WEBP images are allowed!",
                    "error"
                )

                return redirect("/register")

            unique_name = f"{uuid.uuid4()}.{extension}"

            image = unique_name

            filepath = os.path.join(
                app.config["UPLOAD_FOLDER"],
                image
            )

            file.save(filepath)

        # INSERT USER
        conn.execute(
            """
            INSERT INTO users
            (name, email, password, bio, image)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                name,
                email,
                hashed_password,
                bio,
                image
            )
        )

        conn.commit()
        conn.close()

        flash(
            "Account created successfully!",
            "success"
        )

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

            password.encode("utf-8"),

            user["password"].encode("utf-8")

        ):

            session["user_id"] = user["id"]

            session["name"] = user["name"]

            flash(
                "Login Successful!",
                "success"
            )

            return redirect("/dashboard")

        flash(
            "Invalid Email or Password",
            "error"
        )

        return redirect("/login")

    return render_template("login.html")


# DASHBOARD
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:

        return redirect("/login")

    conn = get_db_connection()

    # USER
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    # TOTAL PROJECTS
    total_projects = conn.execute(
        """
        SELECT COUNT(*)
        FROM projects
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()[0]

    # TOTAL MESSAGES
    total_messages = conn.execute(
        "SELECT COUNT(*) FROM messages"
    ).fetchone()[0]

    # TOTAL LIKES
    total_likes = conn.execute(
        """
        SELECT SUM(likes)
        FROM projects
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()[0]

    if total_likes is None:

        total_likes = 0

    conn.close()

    return render_template(

        "dashboard.html",

        user=user,

        total_projects=total_projects,

        total_messages=total_messages,

        total_likes=total_likes
    )


# PORTFOLIO
@app.route("/portfolio")
def portfolio():

    if "user_id" not in session:

        return redirect("/login")

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    projects = conn.execute(
        """
        SELECT *
        FROM projects
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "portfolio.html",
        user=user,
        projects=projects
    )


# CONTACT
@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":

        name = request.form.get("name")

        email = request.form.get("email")

        message = request.form.get("message")

        conn = get_db_connection()

        conn.execute("""

            INSERT INTO messages
            (name, email, message)

            VALUES (?, ?, ?)

        """, (

            name,
            email,
            message

        ))

        conn.commit()

        conn.close()

        flash(
            "Message sent successfully!",
            "success"
        )

        return redirect("/contact")

    return render_template("contact.html")


# ABOUT
@app.route("/about")
def about():

    return render_template("about.html")


# MESSAGES
@app.route("/messages")
def messages():

    if "user_id" not in session:

        return redirect("/login")

    conn = get_db_connection()

    msgs = conn.execute(
        """
        SELECT *
        FROM messages
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "messages.html",
        messages=msgs
    )


# DELETE MESSAGE
@app.route("/delete_message/<int:msg_id>")
def delete_message(msg_id):

    if "user_id" not in session:

        return redirect("/login")

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM messages WHERE id = ?",
        (msg_id,)
    )

    conn.commit()

    conn.close()

    flash(
        "Message deleted successfully!",
        "success"
    )

    return redirect("/messages")


# PUBLIC PORTFOLIO
@app.route("/user/<int:user_id>")
def public_portfolio(user_id):

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    projects = conn.execute(
        """
        SELECT *
        FROM projects
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchall()

    conn.close()

    if not user:

        flash(
            "User not found!",
            "error"
        )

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

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    if request.method == "POST":

        title = request.form.get("title")
        description = request.form.get("description")
        github = request.form.get("github")
        live = request.form.get("live")

        file = request.files.get("image")

        image = "default_project.png"

        # IMAGE UPLOAD
        if file and file.filename != "":

            filename = secure_filename(file.filename)

            extension = (
                filename.rsplit(".", 1)[-1].lower()
                if "." in filename
                else ""
            )

            if extension not in ALLOWED_EXTENSIONS:

                conn.close()

                flash(
                    "Only PNG, JPG, JPEG, and WEBP images are allowed!",
                    "error"
                )

                return redirect("/add_project")

            unique_name = f"{uuid.uuid4()}.{extension}"

            image = unique_name

            filepath = os.path.join(
                app.config["UPLOAD_FOLDER"],
                image
            )

            file.save(filepath)

        # INSERT PROJECT
        conn.execute(
            """
            INSERT INTO projects
            (
                user_id,
                title,
                description,
                github,
                live,
                image
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                title,
                description,
                github,
                live,
                image
            )
        )

        conn.commit()

        conn.close()

        flash(
            "Project Added Successfully!",
            "success"
        )

        return redirect("/portfolio")

    conn.close()

    return render_template(
        "add_project.html",
        user=user
    )


# LIKE PROJECT
@app.route("/like_project/<int:project_id>")
def like_project(project_id):

    conn = get_db_connection()

    conn.execute(
        """
        UPDATE projects
        SET likes = likes + 1
        WHERE id = ?
        """,
        (project_id,)
    )

    conn.commit()

    conn.close()

    return redirect("/portfolio")


# DELETE PROJECT
@app.route("/delete_project/<int:project_id>")
def delete_project(project_id):

    if "user_id" not in session:

        return redirect("/login")

    conn = get_db_connection()

    project = conn.execute(
        "SELECT * FROM projects WHERE id = ?",
        (project_id,)
    ).fetchone()

    # SECURITY CHECK
    if not project or project["user_id"] != session["user_id"]:

        conn.close()

        flash(
            "Unauthorized action!",
            "error"
        )

        return redirect("/portfolio")

    conn.execute(
        "DELETE FROM projects WHERE id = ?",
        (project_id,)
    )

    conn.commit()

    conn.close()

    flash(
        "Project deleted successfully!",
        "success"
    )

    return redirect("/portfolio")


# EDIT PROJECT

@app.route("/edit_project/<int:project_id>", methods=["GET", "POST"])
def edit_project(project_id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    project = conn.execute(
        "SELECT * FROM projects WHERE id = ?",
        (project_id,)
    ).fetchone()

    # SECURITY CHECK
    if not project or project["user_id"] != session["user_id"]:

        conn.close()

        flash(
            "Unauthorized access!",
            "error"
        )

        return redirect("/portfolio")

    # GET REQUEST
    if request.method == "GET":

        conn.close()

        return render_template(
            "edit_project.html",
            project=project
        )

    # POST REQUEST
    title = request.form.get("title")
    description = request.form.get("description")
    github = request.form.get("github")
    live = request.form.get("live")

    # Keep old image if no new image is uploaded
    image = project["image"]
    old_image = project["image"]

    file = request.files.get("image")

    # NEW IMAGE
    if file and file.filename != "":

        filename = secure_filename(file.filename)

        extension = (
            filename.rsplit(".", 1)[-1].lower()
            if "." in filename
            else ""
        )

        if extension not in ALLOWED_EXTENSIONS:

            conn.close()

            flash(
                "Only PNG, JPG, JPEG, and WEBP images are allowed!",
                "error"
            )

            return redirect(
                f"/edit_project/{project_id}"
            )

        unique_name = f"{uuid.uuid4()}.{extension}"

        image = unique_name

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            image
        )

        file.save(filepath)

    # UPDATE PROJECT
    conn.execute(
        """
        UPDATE projects
        SET
            title = ?,
            description = ?,
            github = ?,
            live = ?,
            image = ?
        WHERE id = ?
        """,
        (
            title,
            description,
            github,
            live,
            image,
            project_id
        )
    )

    conn.commit()

    # DELETE OLD IMAGE ONLY IF:
    # 1. A new image was uploaded
    # 2. There was an old image
    # 3. The old and new images are different
    # 4. No other project is using the old image
    if (
        file
        and file.filename != ""
        and old_image
        and old_image != image
    ):

        remaining_projects = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM projects
            WHERE image = ? AND id != ?
            """,
            (
                old_image,
                project_id
            )
        ).fetchone()

        if remaining_projects["count"] == 0:

            old_filepath = os.path.join(
                app.config["UPLOAD_FOLDER"],
                old_image
            )

            if os.path.exists(old_filepath):
                os.remove(old_filepath)

    conn.close()

    flash(
        "Project updated successfully!",
        "success"
    )

    return redirect("/portfolio")

# EDIT PROFILE

@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    if not user:
        conn.close()
        flash("User not found!", "error")
        return redirect("/login")

    # GET REQUEST
    if request.method == "GET":
        conn.close()
        return render_template(
            "edit_profile.html",
            user=user
        )

    # POST REQUEST
    name = request.form.get("name")
    bio = request.form.get("bio")

    image = user["image"]

    file = request.files.get("image")

    # NEW PROFILE IMAGE
    if file and file.filename != "":

        filename = secure_filename(file.filename)

        extension = (
            filename.rsplit(".", 1)[-1].lower()
            if "." in filename
            else ""
        )

        if extension not in ALLOWED_EXTENSIONS:

            conn.close()

            flash(
                "Only PNG, JPG, JPEG, and WEBP images are allowed!",
                "error"
            )

            return redirect("/edit_profile")

        unique_name = f"{uuid.uuid4()}.{extension}"

        image = unique_name

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            image
        )

        file.save(filepath)

    # UPDATE PROFILE
    conn.execute(
        """
        UPDATE users
        SET
            name = ?,
            bio = ?,
            image = ?
        WHERE id = ?
        """,
        (
            name,
            bio,
            image,
            session["user_id"]
        )
    )

    conn.commit()
    conn.close()

    flash(
        "Profile updated successfully!",
        "success"
    )

    return redirect("/dashboard")
# LOGOUT

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "Logged out successfully!",
        "success"
    )

    return redirect("/")


# 404 PAGE
@app.errorhandler(404)
def not_found(error):
    return "404 - Page Not Found", 404


# RUN APP
if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000
    )