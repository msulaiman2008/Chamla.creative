"""Starter website. Run:  python app.py"""
import os
import secrets
import sqlite3
from contextlib import closing

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from jinja2 import DictLoader

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    DATABASE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "messages.db"),
    MAX_CONTENT_LENGTH=64 * 1024,
)

LAYOUT = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} | My Website</title>
<style>
  :root { --bg:#f3f6fb; --text:#14213d; --accent:#2747d9; --on-accent:#fff; color-scheme:light }
  @media (prefers-color-scheme:dark) {
    :root { --bg:#101728; --text:#e8edf8; --accent:#9db0ff; --on-accent:#101728; color-scheme:dark }
  }
  body { margin:0 auto; max-width:40rem; padding:1.5rem; background:var(--bg);
         color:var(--text); font:1.1rem/1.6 system-ui, sans-serif }
  nav { display:flex; gap:1.25rem; border-bottom:2px solid var(--accent); padding-bottom:.75rem }
  a { color:var(--accent) }
  [aria-current] { font-weight:700 }
  h1 { font-size:2.5rem; line-height:1.15 }
  input, textarea, button { font:inherit; width:100%; box-sizing:border-box;
                            padding:.6rem; margin-bottom:.75rem }
  button { background:var(--accent); color:var(--on-accent); border:0; cursor:pointer }
  .notice { border-left:4px solid var(--accent); padding-left:.75rem }
</style>
</head>
<body>
<nav>
{% for endpoint, label in [("home","Home"), ("about","About"), ("contact","Contact")] %}
  <a href="{{ url_for(endpoint) }}" {% if request.endpoint == endpoint %}aria-current="page"{% endif %}>{{ label }}</a>
{% endfor %}
</nav>
<h1>{{ title }}</h1>
{% for m in get_flashed_messages() %}<p class="notice" role="status">{{ m }}</p>{% endfor %}
{% block content %}<p>{{ text }}</p>{% endblock %}
</body>
</html>"""

CONTACT = """{% extends "layout.html" %}
{% block content %}
{% if error %}<p class="notice" role="alert">{{ error }}</p>{% endif %}
<form method="post">
  <input type="hidden" name="csrf_token" value="{{ token }}">
  <input name="name" aria-label="Your name" placeholder="Your name" maxlength="100" value="{{ name }}" required>
  <input name="email" type="email" aria-label="Your email" placeholder="Your email" maxlength="200" value="{{ email }}" required>
  <textarea name="message" rows="5" aria-label="Your message" placeholder="Your message" maxlength="2000" required>{{ message }}</textarea>
  <button>Send message</button>
</form>
{% endblock %}"""

app.jinja_loader = DictLoader({"layout.html": LAYOUT, "contact.html": CONTACT})


def db():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.execute(
        "CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, name TEXT, "
        "email TEXT, message TEXT, sent TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    return conn


@app.route("/")
def home():
    return render_template("layout.html", title="Welcome",
                           text="This is my website, built with Python and Flask.")


@app.route("/about")
def about():
    return render_template("layout.html", title="About",
                           text="Write a few lines about yourself or your project here.")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    data = {k: request.form.get(k, "").strip() for k in ("name", "email", "message")}
    error = None
    if request.method == "POST":
        token = session.get("csrf_token")
        sent = request.form.get("csrf_token", "")
        if not token or not secrets.compare_digest(token.encode(), sent.encode()):
            abort(400)
        if not all(data.values()) or "@" not in data["email"]:
            error = "Please fill in your name, a valid email and a message."
        elif len(data["name"]) > 100 or len(data["email"]) > 200 or len(data["message"]) > 2000:
            error = "That is too long. Please shorten it."
        else:
            with closing(db()) as conn, conn:
                conn.execute("INSERT INTO messages (name, email, message) VALUES (?, ?, ?)",
                             (data["name"], data["email"], data["message"]))
            flash("Thank you. Your message was saved.")
            return redirect(url_for("contact"))
    session.setdefault("csrf_token", secrets.token_hex(16))
    return render_template("contact.html", title="Contact", error=error,
                           token=session["csrf_token"], **data), 400 if error else 200


@app.errorhandler(404)
def not_found(_):
    return render_template("layout.html", title="Page not found",
                           text="Use the links above to find your way."), 404


@app.cli.command("messages")
def show_messages():
    """Print saved contact messages."""
    with closing(db()) as conn:
        for row in conn.execute("SELECT sent, name, email, message FROM messages"):
            print(" | ".join(row))


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
