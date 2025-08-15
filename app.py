from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3, os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "supersecretkey"

DB_NAME = "blog.db"

# ---------- DB Setup ----------
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS posts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        content TEXT NOT NULL,
                        author TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS comments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        post_id INTEGER NOT NULL,
                        comment TEXT NOT NULL,
                        author TEXT NOT NULL)""")
    print("Database initialized.")

init_db()

# ---------- Auth ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])
        try:
            with sqlite3.connect(DB_NAME) as conn:
                conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            flash("Account created! Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username already exists!", "danger")
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        with sqlite3.connect(DB_NAME) as conn:
            user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user and check_password_hash(user[2], password):
            session["user"] = username
            flash("Login successful!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid credentials!", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

# ---------- Blog ----------
@app.route("/")
def home():
    with sqlite3.connect(DB_NAME) as conn:
        posts = conn.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
    return render_template("dashboard.html", posts=posts)

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    with sqlite3.connect(DB_NAME) as conn:
        posts = conn.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
    return render_template("dashboard.html", posts=posts)

@app.route("/post/<int:post_id>", methods=["GET", "POST"])
def view_post(post_id):
    with sqlite3.connect(DB_NAME) as conn:
        post = conn.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
        comments = conn.execute("SELECT * FROM comments WHERE post_id=?", (post_id,)).fetchall()

    if request.method == "POST" and "user" in session:
        comment = request.form["comment"]
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute("INSERT INTO comments (post_id, comment, author) VALUES (?, ?, ?)", (post_id, comment, session["user"]))
        return redirect(url_for("view_post", post_id=post_id))

    return render_template("post.html", post=post, comments=comments)

@app.route("/add", methods=["GET", "POST"])
def add_post():
    if "user" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute("INSERT INTO posts (title, content, author) VALUES (?, ?, ?)", (title, content, session["user"]))
        return redirect(url_for("dashboard"))
    return render_template("edit_post.html", action="Add")

@app.route("/edit/<int:post_id>", methods=["GET", "POST"])
def edit_post(post_id):
    if "user" not in session:
        return redirect(url_for("login"))
    with sqlite3.connect(DB_NAME) as conn:
        post = conn.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute("UPDATE posts SET title=?, content=? WHERE id=?", (title, content, post_id))
        return redirect(url_for("dashboard"))
    return render_template("edit_post.html", action="Edit", post=post)

@app.route("/delete/<int:post_id>")
def delete_post(post_id):
    if "user" not in session:
        return redirect(url_for("login"))
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM posts WHERE id=?", (post_id,))
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(debug=True)
