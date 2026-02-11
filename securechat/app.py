from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
import sqlite3

app = Flask(__name__)
app.secret_key = "supersecretkey"

bcrypt = Bcrypt(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Database setup
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT
                )""")
    c.execute("""CREATE TABLE IF NOT EXISTS friends (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                friend_id INTEGER
                )""")
    c.execute("""CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER,
                receiver_id INTEGER,
                message TEXT
                )""")
    conn.commit()
    conn.close()

init_db()

class User(UserMixin):
    def __init__(self, id, username, password):
        self.id = id
        self.username = username
        self.password = password

@login_manager.user_loader
def load_user(user_id):
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    if user:
        return User(user[0], user[1], user[2])
    return None

@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = bcrypt.generate_password_hash(request.form["password"]).decode("utf-8")

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            flash("Account created!")
            return redirect(url_for("login"))
        except:
            flash("Username already exists.")
        conn.close()

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = c.fetchone()
        conn.close()

        if user and bcrypt.check_password_hash(user[2], password):
            login_user(User(user[0], user[1], user[2]))
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid credentials.")

    return render_template("login.html")

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    if request.method == "POST":
        friend_username = request.form["friend"]
        c.execute("SELECT id FROM users WHERE username = ?", (friend_username,))
        friend = c.fetchone()
        if friend:
            c.execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", (current_user.id, friend[0]))
            conn.commit()
            flash("Friend added!")
        else:
            flash("User not found.")

    c.execute("""SELECT users.username FROM users
                 JOIN friends ON users.id = friends.friend_id
                 WHERE friends.user_id = ?""", (current_user.id,))
    friends = c.fetchall()
    conn.close()

    return render_template("dashboard.html", friends=friends)

@app.route("/chat/<username>", methods=["GET", "POST"])
@login_required
def chat(username):
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT id FROM users WHERE username = ?", (username,))
    receiver = c.fetchone()

    if request.method == "POST":
        message = request.form["message"]
        c.execute("INSERT INTO messages (sender_id, receiver_id, message) VALUES (?, ?, ?)",
                  (current_user.id, receiver[0], message))
        conn.commit()

    c.execute("""SELECT messages.message, users.username
                 FROM messages
                 JOIN users ON messages.sender_id = users.id
                 WHERE (sender_id = ? AND receiver_id = ?)
                 OR (sender_id = ? AND receiver_id = ?)""",
              (current_user.id, receiver[0], receiver[0], current_user.id))
    messages = c.fetchall()
    conn.close()

    return render_template("chat.html", messages=messages, username=username)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
